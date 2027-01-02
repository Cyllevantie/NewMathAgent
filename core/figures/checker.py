"""Streaming figure inspector combining 40ms geometric checks, AST anti-hardcoding, and vision caching."""

from __future__ import annotations

import json
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Sequence

import pymupdf

from core.contracts.schemas import FigureRecord, utc_now_iso
from core.figures.color_context import resolve_effective_color_context
from core.figures.html_export import audit_html_dom_and_norms, check_pdf_geometry
from core.figures.policy import (
    DEFAULT_PAGE_LIMIT,
    DEFAULT_PAGE_WIDTH_MM,
    MAX_CAPTION_EN_WORDS,
    MAX_CAPTION_ZH_AUDIT_CHARS,
    MAX_PAGE_LIMIT,
    MAX_ROADMAP_SHALLOW_ASPECT,
    MIN_CONTEST_PAGE_WIDTH_MM,
    MIN_DECLARED_FIGURE_WIDTH_MM,
    MIN_PAGE_LIMIT,
    MIN_ROADMAP_SHALLOW_HEIGHT_MM,
    MIN_ROADMAP_SHALLOW_WIDTH_MM,
    MIN_ROADMAP_SPARSE_BOXES,
    VALID_FIGURE_PLACEMENTS,
    read_figure_registry,
)
from core.figures.spec_figures import run_physical3d_qa
from core.figures.template_ast import PRIMITIVE_LABELS_ZH, detect_ast_primitives
from core.figures.vision_ledger import VisionLedger, sha256_file, vision_digest
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_json
from lib.visualization.ast_check import scan_hardcoded_numeric_arrays
from lib.visualization.quality import inspect_png, near_monochrome, read_pdf_figure_metadata
from lib.visualization.text_budget import scan_script_text_budget

_REGISTRY_IO_LOCK = threading.RLock()


@dataclass(frozen=True)
class FigureCheckResult:
    """Structured outcome of inspecting a single figure (exit_code: 0=pass, 1=issues, 2=unavailable/error)."""

    fig_id: str
    exit_code: int
    pdf_path: str
    png_path: str
    width_mm: float
    min_font_pt: float
    sha256: str
    cached: bool
    mechanical_passed: bool = False
    vision_exit_code: int = 2
    vision_status: str = "unavailable"
    issues: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.exit_code in (0, 1),
            "fig_id": self.fig_id,
            "exit_code": self.exit_code,
            "passed": self.exit_code == 0,
            "pdf_path": self.pdf_path,
            "png_path": self.png_path,
            "width_mm": self.width_mm,
            "min_font_pt": self.min_font_pt,
            "sha256": self.sha256,
            "cached": self.cached,
            "mechanical_passed": self.mechanical_passed,
            "vision_exit_code": self.vision_exit_code,
            "vision_status": self.vision_status,
            "issues": self.issues,
        }


def scan_script_for_hardcoded_arrays(src_path: Path) -> list[dict[str, Any]]:
    """AST-scan a Python figure script using the unified hardcoded-array checker shared with U4 gate."""
    return scan_hardcoded_numeric_arrays(src_path, require_data_load=False)


def contest_page_width(ws: WorkspacePaths) -> float:
    """Read print width from the locked contract, then the project profile."""
    for path in (ws.task_contract_json, ws.project_json):
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            profile = data.get("contest_profile") or {}
            width = profile.get("page_width_mm") or data.get("page_width_mm")
            if isinstance(width, (float, int)) and width > MIN_CONTEST_PAGE_WIDTH_MM:
                return float(width)
        except (OSError, ValueError):
            continue
    return DEFAULT_PAGE_WIDTH_MM


def contest_page_limit(ws: WorkspacePaths) -> int:
    """Read contest body page limit from the locked contract or project profile (defaults to 25)."""
    for path in (ws.task_contract_json, ws.project_json):
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            profile = data.get("contest_profile") or {}
            limit = profile.get("page_limit") or data.get("page_limit")
            if isinstance(limit, (int, float)) and MIN_PAGE_LIMIT <= int(limit) <= MAX_PAGE_LIMIT:
                return int(limit)
        except (OSError, ValueError):
            continue
    return DEFAULT_PAGE_LIMIT


_NUMBER_RE = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?|(?<![\w\d])\.\d+")
_SCI_NUMBER_RE = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?(?:[eE][+-]?\d+)?|(?<![\w\d])\.\d+")
_CJK_RE = re.compile(r"[\u4e00-\u9fff]+")


def scan_pdf_cjk_leakage(pdf_path: Path, *, limit: int = 6) -> list[str]:
    """Return distinct CJK text fragments embedded in a figure PDF (used to guard lang='en' papers)."""
    if not pdf_path.is_file():
        return []
    found: list[str] = []
    seen: set[str] = set()
    try:
        with pymupdf.open(str(pdf_path)) as doc:
            if len(doc) == 0:
                return []
            body = doc[0].get_text() or ""
    except Exception:
        return []
    for match in _CJK_RE.findall(body):
        tok = match.strip()
        if tok and tok not in seen:
            seen.add(tok)
            found.append(tok[:16])
            if len(found) >= limit:
                break
    return found


def scan_pdf_stray_numbers(pdf_path: Path, reference_texts: Sequence[str]) -> list[str]:
    """Identify numeric tokens printed inside a figure PDF that do not match workspace results/sources."""
    if not pdf_path.is_file() or not reference_texts:
        return []
    held: set[float] = set()
    for text in reference_texts:
        for tok in _SCI_NUMBER_RE.findall(str(text or "")):
            cleaned = tok.replace(",", "").strip(".")
            if not cleaned:
                continue
            try:
                held.add(float(cleaned))
            except ValueError:
                continue
    if not held:
        return []
    with pymupdf.open(str(pdf_path)) as doc:
        if len(doc) == 0:
            return []
        body = " ".join(doc[0].get_text().split())
    stray: list[str] = []
    for tok in sorted(set(_NUMBER_RE.findall(body))):
        cleaned = tok.replace(",", "")
        try:
            val = float(cleaned)
        except ValueError:
            continue
        decimals = len(cleaned.partition(".")[2])
        if not (decimals or val >= 20):
            continue
        tol = 0.5001 * (10 ** -decimals)
        matched = any(abs(x - val) <= tol or abs(100.0 * x - val) <= tol for x in held)
        if not matched:
            stray.append(tok)
    return stray[:12]


def check_caption_hygiene(caption: str, *, lang: str = "zh") -> list[dict[str, Any]]:
    """Audit figure caption conciseness: short noun-phrase naming without embedded figure numbering."""
    text = str(caption or "").strip()
    if not text:
        return []
    findings: list[dict[str, Any]] = []
    if re.match(r"^(图\s*\d+|Fig\.?\s*\d+|Figure\s*\d+)", text, re.IGNORECASE):
        findings.append(
            {
                "code": "caption_embeds_number",
                "severity": "info",
                "description": "图注不应自带“图 X / Fig. X”编号，交由 LaTeX 自动编号。",
            }
        )
    if lang.lower().startswith("zh"):
        if len(text) > MAX_CAPTION_ZH_AUDIT_CHARS:
            findings.append(
                {
                    "code": "caption_too_long",
                    "severity": "info",
                    "description": f"中文图注长度 {len(text)} 字超过建议上限（{MAX_CAPTION_ZH_AUDIT_CHARS} 字），请精炼为短名词短语并将解读移入正文。",
                }
            )
    else:
        cjk_hits = _CJK_RE.findall(text)
        if cjk_hits:
            samples = list(dict.fromkeys(h[:16] for h in cjk_hits))[:4]
            findings.append(
                {
                    "code": "cjk_in_en_caption",
                    "severity": "major",
                    "description": (
                        f"English-contest figure caption contains Chinese characters: {', '.join(samples)}. "
                        "Rewrite the caption in 100% academic English."
                    ),
                }
            )
        word_count = len(text.split())
        if word_count > MAX_CAPTION_EN_WORDS:
            findings.append(
                {
                    "code": "caption_too_long",
                    "severity": "info",
                    "description": f"English caption has {word_count} words (>{MAX_CAPTION_EN_WORDS}); keep captions concise and move interpretation into prose.",
                }
            )
    return findings


def _ensure_png_preview(pdf_path: Path, png_path: Path, dpi: int = 180) -> Path:
    png_path.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(str(pdf_path)) as doc:
        doc[0].get_pixmap(dpi=dpi).save(str(png_path))
    return png_path


def _lookup_planned_figure_meta(ws: WorkspacePaths, fig_id: str) -> dict[str, Any]:
    plan_path = ws.reports_dir / "FIGURE_PLAN.json"
    if not plan_path.is_file():
        return {}
    try:
        raw = json.loads(plan_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}
    for item in raw.get("figures") or ():
        if isinstance(item, dict) and str(item.get("fig_id") or "").strip() == fig_id:
            return item
    return {}


def is_vision_disabled_for_workspace(
    ws: WorkspacePaths,
    app_paths: Any | None = None,
    *,
    config_dir: Path | None = None,
) -> bool:
    """Return True when the effective workspace/global ModelProfile explicitly sets vision.enabled=False."""
    from core.contracts.schemas import ModelProfile

    ws_prof = getattr(ws, "model_profile_json", None)
    global_prof = getattr(app_paths, "model_profile_file", None) if app_paths is not None else None
    cfg_prof = (Path(config_dir) / "model_profile.json") if config_dir is not None else None
    candidates: list[Path] = []
    for cand in (ws_prof, global_prof, cfg_prof):
        if isinstance(cand, Path) and cand not in candidates:
            candidates.append(cand)
    for candidate in candidates:
        if candidate.is_file():
            try:
                profile = ModelProfile.model_validate_json(candidate.read_text(encoding="utf-8-sig"))
                return not bool(profile.vision.enabled)
            except (OSError, ValueError):
                continue
    return False


def update_figure_registry(
    ws: WorkspacePaths,
    result: FigureCheckResult,
    *,
    pdf_path: Path,
    src_path: Path | None,
    track: str,
    title: str = "",
    caption: str = "",
    template_id: str = "",
    palette: str = "",
    placement: str = "",
    manual_reviewed: bool | None = None,
) -> None:
    """Merge measured fields with existing author metadata, keeping workspace-relative paths."""
    with _REGISTRY_IO_LOCK:
        reg_path = ws.figures_registry_json
        data, figures = read_figure_registry(reg_path)
        old = figures.get(result.fig_id, {})
        planned = _lookup_planned_figure_meta(ws, result.fig_id)

        def relative(path: Path) -> str:
            return path.resolve().relative_to(ws.root.resolve()).as_posix()

        eff_caption = str(caption or old.get("caption") or planned.get("caption_draft") or "").strip()
        old_title = str(old.get("title") or "").strip()
        planned_title = str(planned.get("title") or "").strip()
        eff_title = (
            str(title or "").strip()
            or (old_title if old_title and old_title != result.fig_id else "")
            or (planned_title if planned_title and planned_title != result.fig_id else "")
            or eff_caption
            or result.fig_id
        )
        eff_section = str(old.get("section") or planned.get("section") or "").strip()
        raw_placement = str(placement or old.get("placement") or planned.get("placement") or "").strip().lower()
        eff_placement = raw_placement if raw_placement in VALID_FIGURE_PLACEMENTS else ""

        valid_track = track or old.get("track") or "matplotlib"
        if manual_reviewed is None:
            if result.vision_exit_code == 1 or result.vision_status in ("failed", "cached_fail"):
                eff_manual_reviewed = False
            else:
                eff_manual_reviewed = bool(old.get("manual_reviewed", False))
        else:
            eff_manual_reviewed = bool(manual_reviewed)

        rec = FigureRecord(
            fig_id=result.fig_id, track=valid_track, title=eff_title,
            caption=eff_caption, section=eff_section, placement=eff_placement,
            template_id=template_id or old.get("template_id", ""), palette=palette or old.get("palette", ""),
            src_path=relative(src_path) if src_path else old.get("src_path", ""),
            pdf_path=relative(pdf_path), png_path=relative(pdf_path.with_suffix(".png")),
            width_mm=result.width_mm, min_font_pt=result.min_font_pt,
            vision_exit_code=result.vision_exit_code, vision_sha256=result.sha256,
            status="failed" if result.exit_code == 1 else "approved" if result.vision_exit_code == 0 else "checked",
            updated_at=utc_now_iso(),
        )
        figures[result.fig_id] = {**old, **rec.model_dump(mode="json"), "vision_status": result.vision_status,
                                  "manual_reviewed": eff_manual_reviewed, "mechanical_passed": result.mechanical_passed}
        atomic_write_json(reg_path, data)


_VISUAL_PRIM_GROUP: dict[str, str] = {
    "contour_field": "field_2d",
    "heatmap_matrix": "field_2d",
    "violin": "dist_shape",
    "boxplot": "dist_shape",
    "raincloud": "dist_shape",
    "ridgeline": "dist_shape",
    "histogram_kde": "dist_shape",
    "grouped_bar": "bar_family",
    "stacked_bar": "bar_family",
    "barh": "bar_family",
    "waterfall": "bar_family",
    "scatter": "scatter_family",
    "scatter_reg": "scatter_family",
    "hexbin": "scatter_family",
    "errorbar": "uncertainty",
    "ci_band": "uncertainty",
    "forest_ci": "uncertainty",
    "world_map": "world_map",
    "surface3d": "surface3d",
    "twinx_dual_axis": "twinx_dual_axis",
    "inset_zoom": "inset_zoom",
    "polar_radar": "polar_radar",
    "quiver_stream": "quiver_stream",
    "dendrogram": "dendrogram",
    "sig_bracket": "sig_bracket",
    "survival_km": "survival_km",
    "roc_auc": "roc_auc",
    "sankey_flow": "sankey_flow",
    "gantt_timeline": "gantt_timeline",
    "network_graph": "network_graph",
    "broken_axis": "broken_axis",
    "pie_donut": "pie_donut",
    "step_curve": "step_curve",
}


def check_template_fidelity(
    ws: WorkspacePaths,
    *,
    fig_id: str,
    src_path: Path | None,
    track: str = "",
    template_id: str = "",
    planned_meta: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Enforce read-before-draft and AST visual-primitive fidelity when a scientific chart template was staged."""
    if src_path is None or not src_path.is_file() or src_path.suffix.lower() != ".py":
        return []
    track_low = str(track or "").strip().lower()
    if track_low not in ("", "matplotlib", "data_chart", "data"):
        return []
    if "studios/" in src_path.as_posix().lower():
        return []
    meta = planned_meta or {}
    if str(meta.get("kind") or "").strip().lower() in ("mechanism", "first_figure", "flowchart"):
        return []
    if str(meta.get("track") or "").strip().lower() == "mechanism":
        return []

    eff_cid = str(template_id or "").strip()
    if not eff_cid or eff_cid.lower() in ("custom", "bespoke", "none") or eff_cid.lower().startswith("flow-"):
        eff_cid = str(meta.get("matched_chart_id") or "").strip()
    if not eff_cid or eff_cid.lower() in ("custom", "bespoke", "none") or eff_cid.lower().startswith("flow-"):
        return []

    staged_tpl = ws.figures_dir / "_template_refs" / f"{eff_cid}.py"
    if not staged_tpl.is_file():
        return []

    issues: list[dict[str, Any]] = []
    # Gate 1: Verify U4 actually called read_template/fetch on this figure's staged scientific template.
    ledger_path = ws.figures_dir / "_template_refs" / ".read_ledger.json"
    read_ok = False
    if ledger_path.is_file():
        try:
            raw_ledger = json.loads(ledger_path.read_text(encoding="utf-8-sig"))
            if isinstance(raw_ledger, dict):
                read_charts = {str(x) for x in (raw_ledger.get("read_charts") or [])}
                by_fig = raw_ledger.get("by_fig_id") or {}
                fig_reads = {str(x) for x in (by_fig.get(fig_id) or [])} if isinstance(by_fig, dict) else set()
                if eff_cid in read_charts or eff_cid in fig_reads:
                    read_ok = True
        except (OSError, ValueError):
            read_ok = False
    if not read_ok:
        issues.append(
            {
                "code": "template_not_read",
                "severity": "major",
                "description": (
                    f"尚未读取本图预取的科研模板 `{eff_cid}`！"
                    f"画图前必须先调用 `mcp_pick_figure_template(mode='read_template', fig_id='{fig_id}')`"
                    f"（或 `chart_id='{eff_cid}'`）完整阅读模板源码与视觉编码并登记已读，严禁绕开模板裸写默认素图。"
                ),
            }
        )

    # Gate 2: AST visual-primitive fidelity check against the staged template.
    try:
        tpl_code = staged_tpl.read_text(encoding="utf-8-sig", errors="replace")
        gen_code = src_path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return issues

    tpl_prims = detect_ast_primitives(tpl_code)
    gen_prims = detect_ast_primitives(gen_code)
    tpl_groups = {_VISUAL_PRIM_GROUP[p] for p in tpl_prims if p in _VISUAL_PRIM_GROUP}
    gen_groups = {_VISUAL_PRIM_GROUP[p] for p in gen_prims if p in _VISUAL_PRIM_GROUP}
    if not tpl_groups:
        return issues

    matched_groups = tpl_groups & gen_groups
    missing_zh = list(
        dict.fromkeys(
            PRIMITIVE_LABELS_ZH.get(p, p)
            for p in tpl_prims
            if p in _VISUAL_PRIM_GROUP and _VISUAL_PRIM_GROUP[p] not in gen_groups
        )
    )
    is_large_excerpt = bool(meta.get("excerpt_recommended")) or int(meta.get("effective_panel_count") or 1) >= 5

    if len(matched_groups) == 0:
        issues.append(
            {
                "code": "template_visual_drift",
                "severity": "major",
                "description": (
                    f"脚本 `{src_path.name}` 未继承所匹配科研模板 `{eff_cid}` 的任何核心视觉编码"
                    f"（模板核心图元：{'、'.join(missing_zh[:6])}），已退化为通用素图。"
                    f"请按 `mcp_pick_figure_template(mode='read_template', fig_id='{fig_id}')` 的视觉编码重构该图，"
                    "或先检索并 read_template 切换至真正契合本题的模板。"
                ),
            }
        )
    elif not is_large_excerpt and len(tpl_groups) >= 3 and len(matched_groups) < 2:
        issues.append(
            {
                "code": "template_visual_drift",
                "severity": "major",
                "description": (
                    f"脚本 `{src_path.name}` 仅保留了科研模板 `{eff_cid}` 的单一基础图层，遗失了多项顶刊复合视觉编码"
                    f"（缺失：{'、'.join(missing_zh[:5])}）。请补充模板标志性视觉层次（如误差/散点/显著性/内嵌窗/分布等），"
                    "或切换并读取更契合本题数据形态的模板。"
                ),
            }
        )
    elif not is_large_excerpt and len(tpl_groups) == 2 and len(matched_groups) < 2:
        issues.append(
            {
                "code": "template_visual_drift_advisory",
                "severity": "info",
                "description": (
                    f"脚本 `{src_path.name}` 尚未复用模板 `{eff_cid}` 的第二项复合视觉编码（{'、'.join(missing_zh[:4])}），"
                    "如本题数据支持建议补充以提升顶刊视觉丰富度。"
                ),
            }
        )
    return issues


def inspect_figure(
    ws: WorkspacePaths,
    *,
    fig_id: str,
    pdf_path: Path,
    src_path: Path | None = None,
    track: str = "",
    expected_width_mm: float | None = None,
    vision_fn: Callable[[Path, dict[str, Any]], tuple[int, list[dict[str, Any]]]] | None = None,
    update_registry: bool = True,
    require_vision: bool = True,
    vision_disabled: bool = False,
    preserve_vision_status: bool = False,
    manual_reviewed: bool | None = None,
    override_vision_status: str | None = None,
    title: str = "",
    caption: str = "",
    template_id: str = "",
    placement: str = "",
    lang: str = "",
    palette: str = "",
    custom_colors: Sequence[str] | None = None,
    alpha_pct: float | None = None,
    cmap_id: str | None = None,
    custom_cmap_stops: Sequence[str] | None = None,
    config_dir: Path | None = None,
    app_paths: Any | None = None,
    dom_audit: dict[str, Any] | None = None,
) -> FigureCheckResult:
    """Run mechanical geometry/font/AST checks and optional vision review with SHA256 ledger caching."""
    pdf_resolved = pdf_path.resolve()
    if not pdf_resolved.is_file():
        return FigureCheckResult(
            fig_id=fig_id,
            exit_code=2,
            pdf_path=str(pdf_path),
            png_path="",
            width_mm=0.0,
            min_font_pt=0.0,
            sha256="",
            cached=False,
            issues=[{"code": "missing_pdf", "severity": "blocker", "description": f"PDF not found: {pdf_path}"}],
        )

    pdf_meta = read_pdf_figure_metadata(pdf_resolved)
    declared_width = pdf_meta.get("placed_width_mm")
    width_mm = (
        float(expected_width_mm)
        if expected_width_mm is not None and expected_width_mm > 0
        else float(declared_width)
        if isinstance(declared_width, (int, float)) and declared_width > MIN_DECLARED_FIGURE_WIDTH_MM
        else contest_page_width(ws)
    )
    png_path = _ensure_png_preview(pdf_resolved, pdf_resolved.with_suffix(".png"))
    digest = sha256_file(pdf_resolved)

    ledger = VisionLedger(ws.figures_dir / "vision_ledger.json")
    geom = check_pdf_geometry(pdf_resolved, expected_width_mm=width_mm)
    issues: list[dict[str, Any]] = list(geom.get("issues") or [])

    # Live-canvas occlusion checks embedded by save_academic_figure.
    for layout_msg in pdf_meta.get("layout_issues") or []:
        if str(layout_msg).strip():
            issues.append(
                {
                    "code": "layout_occlusion",
                    "severity": "major",
                    "description": str(layout_msg).strip(),
                }
            )

    # Bitmap quality audit (blank canvas, degenerate size, clipped/asymmetric border bands).
    png_errors, png_warnings = inspect_png(
        png_path,
        settings={"quality": {"minimum_width_px": 360, "minimum_height_px": 160, "maximum_dark_border_ratio": 0.35}},
        figure_id=fig_id,
    )
    for err in png_errors:
        issues.append({"code": "bitmap_quality_error", "severity": "major", "description": str(err)})
    for warn in png_warnings:
        issues.append({"code": "bitmap_quality_advisory", "severity": "info", "description": str(warn)})

    # Continuous-field washout audit (catches PowerNorm / pale-yellow field flattening across >62% of plot ink)
    planned_meta = _lookup_planned_figure_meta(ws, fig_id)
    is_web_photo = (
        str(track).strip().lower() == "web_photo"
        or str(planned_meta.get("track") or "").strip().lower() == "web_photo"
    )
    is_field_like = (
        not is_web_photo
        and (
            str(planned_meta.get("matched_chart_family") or "") == "空间与3D场"
            or str(planned_meta.get("matched_chart_scope") or "") == "cmap"
            or any(k in f"{fig_id} {src_path or ''}".lower() for k in ("field", "contour", "heatmap", "surface", "phase"))
        )
    )
    if is_field_like and png_path.is_file():
        try:
            mono_ratio, modal_rgb = near_monochrome(png_path)
            if mono_ratio >= 0.78:
                issues.append(
                    {
                        "code": "field_washout",
                        "severity": "major",
                        "description": (
                            f"连续场色阶严重冲白/单色化（主色 RGB{modal_rgb} 占比 {mono_ratio:.0%} ≥ 78%），"
                            "请改用感知均匀色带（parula/viridis/mako）与线性/合理分位色阶并增加等高线级数与 clabel 标注。"
                        ),
                    }
                )
            elif mono_ratio >= 0.62:
                issues.append(
                    {
                        "code": "field_washout_advisory",
                        "severity": "info",
                        "description": (
                            f"连续场主色 RGB{modal_rgb} 占比偏高（{mono_ratio:.0%}），建议检查色阶拉伸与等高线密度。"
                        ),
                    }
                )
        except Exception:
            pass

    old_entry: dict[str, Any] = {}
    try:
        _, _reg_figs = read_figure_registry(ws.figures_registry_json)
        _raw_old = _reg_figs.get(fig_id)
        if isinstance(_raw_old, dict):
            old_entry = _raw_old
    except Exception:
        old_entry = {}

    is_mechanism = (
        str(track).strip().lower() == "mechanism"
        or str(planned_meta.get("kind") or "").strip().lower() == "mechanism"
        or str(planned_meta.get("track") or "").strip().lower() == "mechanism"
        or str(old_entry.get("studio_kind") or "").strip().lower() == "mechanism"
        or (not str(track).strip() and str(old_entry.get("track") or "").strip().lower() == "mechanism")
    )
    eff_track = track
    if (
        not str(eff_track).strip()
        and is_mechanism
        and not str(old_entry.get("track") or "").strip()
        and (src_path is None or src_path.suffix.lower() not in (".tex", ".html", ".htm"))
    ):
        eff_track = "mechanism"

    if src_path is not None and src_path.is_file():
        issues.extend(scan_script_text_budget(src_path))
        if not is_mechanism and not is_web_photo:
            issues.extend(scan_script_for_hardcoded_arrays(src_path))
        issues.extend(
            check_template_fidelity(
                ws,
                fig_id=fig_id,
                src_path=src_path,
                track=("mechanism" if is_mechanism else eff_track),
                template_id=template_id,
                planned_meta=planned_meta,
            )
        )
        if src_path.suffix.lower() in (".html", ".htm"):
            if dom_audit is not None:
                dom_res = dom_audit
            else:
                eff_palette_raw = str(palette or planned_meta.get("palette_id") or "").strip()
                if eff_palette_raw.lower() == "native":
                    dom_res = audit_html_dom_and_norms(
                        src_path,
                        width_mm=width_mm,
                        height_mm=None,
                        palette="native",
                        preserve_html_height=True,
                        config_dir=config_dir,
                        app_paths=app_paths,
                    )
                else:
                    color_ctx = resolve_effective_color_context(
                        palette_id=eff_palette_raw or None,
                        custom_colors=custom_colors,
                        alpha_pct=alpha_pct,
                        cmap_id=cmap_id,
                        custom_cmap_stops=custom_cmap_stops,
                        ws=ws,
                        fig_id=fig_id,
                        config_dir=config_dir,
                        app_paths=app_paths,
                        respect_env=True,
                    )
                    dom_res = audit_html_dom_and_norms(
                        src_path,
                        width_mm=width_mm,
                        height_mm=None,
                        palette=color_ctx.palette_id,
                        custom_colors=list(color_ctx.raw_colors) if color_ctx.raw_colors else None,
                        alpha_pct=color_ctx.alpha_pct,
                        cmap_id=color_ctx.cmap_id,
                        custom_cmap_stops=list(color_ctx.cmap_stops) if color_ctx.cmap_stops else None,
                        preserve_html_height=True,
                        config_dir=color_ctx.config_dir,
                        app_paths=app_paths,
                    )
            for ditem in dom_res.get("issues") or []:
                if isinstance(ditem, dict) and ditem.get("code"):
                    issues.append(ditem)
            pdf_h_mm = float(geom.get("height_mm") or dom_res.get("height_mm") or 0.0)
            if (
                "roadmap" in fig_id.lower()
                and width_mm >= MIN_ROADMAP_SHALLOW_WIDTH_MM
                and 0.0 < pdf_h_mm < MIN_ROADMAP_SHALLOW_HEIGHT_MM
                and (width_mm / max(1.0, pdf_h_mm)) > MAX_ROADMAP_SHALLOW_ASPECT
            ):
                issues.append(
                    {
                        "code": "roadmap_too_shallow",
                        "severity": "major",
                        "description": (
                            f"总技术路线图 `{fig_id}` 高度仅 {pdf_h_mm:.1f}mm（宽 {width_mm:.1f}mm，宽高比 "
                            f"{width_mm / pdf_h_mm:.2f}），低于 {MIN_ROADMAP_SHALLOW_HEIGHT_MM:g}mm 硬底线。请将印高保底扩展至 ≥80mm（不设上限），"
                            "全图保底 ≥10 个独立内容框且每个核心问题/阶段至少拆出 2–3 个递进子框。"
                        ),
                    }
                )
            box_cnt = int(dom_res.get("content_box_count") or 0)
            if "roadmap" in fig_id.lower() and 0 < box_cnt < MIN_ROADMAP_SPARSE_BOXES:
                issues.append(
                    {
                        "code": "roadmap_too_sparse",
                        "severity": "info",
                        "description": (
                            f"总技术路线图 `{fig_id}` 仅检测到 {box_cnt} 个独立内容框（建议全图保底 ≥10 框、"
                            "每问至少拆出 2–3 个递进子框，不设上限），避免把整篇思路压成寥寥几个大框。"
                        ),
                    }
                )

    eff_lang = str(lang or "").strip().lower()
    if not eff_lang:
        try:
            from lib.paper_profile import resolve_contest_identity

            _, eff_lang = resolve_contest_identity(ws.work_dir, project_json=ws.project_json, default_lang="zh")
        except Exception:
            eff_lang = "zh"

    if eff_lang.startswith("en"):
        cjk_tokens = scan_pdf_cjk_leakage(pdf_resolved)
        if cjk_tokens:
            issues.append(
                {
                    "code": "cjk_in_en_figure",
                    "severity": "major",
                    "description": (
                        f"英文赛题图件 `{fig_id}` ({pdf_resolved.name}) 检测到中文字符残留: "
                        f"{', '.join(cjk_tokens[:4])}。请将全部图内标签、坐标轴、图例与注释改为纯英文后重绘。"
                    ),
                }
            )

    if caption:
        issues.extend(check_caption_hygiene(caption, lang=eff_lang))

    if track == "physical3d":
        issues.extend(run_physical3d_qa(pdf_resolved, png_path=png_path, placed_width_mm=width_mm))

    mechanical_passed = not any(i.get("severity", "major") != "info" for i in issues)
    cached = False
    vision_code = 2
    vision_status = "unavailable" if require_vision else "not_requested"
    if vision_fn is not None:
        # Cache visual findings only. Source bindings and print geometry can change independently.
        metadata = {"fig_id": fig_id, "width_mm": width_mm, "track": eff_track}
        review_digest = vision_digest(png_path, vision_fn, "figure", metadata)
        entry = ledger.lookup(review_digest)
        if (entry and entry.get("reviewer") == "vision" and entry.get("vision_checked")
                and entry.get("exit_code") in (0, 1)):
            cached = True
            vision_code, findings = entry["exit_code"], entry["issues"]
        else:
            vision_code, findings = vision_fn(
                png_path,
                {**metadata, "geom": geom},
            )
            if vision_code in (0, 1):
                ledger.record(digest=review_digest, fig_id=fig_id, exit_code=vision_code, issues=findings,
                              reviewer="vision", vision_checked=True)
        issues.extend(findings)
        if vision_code in (0, 1):
            labels = ("cached_pass", "cached_fail") if cached else ("passed", "failed")
            vision_status = labels[vision_code]
        else:
            vision_status = "unavailable"
    elif override_vision_status is not None and str(override_vision_status).strip():
        norm_ov = str(override_vision_status).strip().lower()
        vision_status = norm_ov
        if norm_ov in ("passed", "cached_pass"):
            vision_code = 0
        elif norm_ov in ("failed", "cached_fail"):
            vision_code = 1
        else:
            vision_code = 2
    elif vision_disabled:
        vision_status = "disabled"
        vision_code = 2
    elif preserve_vision_status:
        old_vs = str(old_entry.get("vision_status") or "").strip().lower()
        old_manual = old_entry.get("manual_reviewed") is True
        if old_vs in ("passed", "cached_pass", "disabled"):
            vision_status = old_vs
            if old_vs in ("passed", "cached_pass"):
                old_vc = old_entry.get("vision_exit_code")
                vision_code = int(old_vc) if old_vc in (0, 1, 2) else 0
            else:
                vision_code = 2
        elif old_manual:
            if old_vs and old_vs not in ("failed", "cached_fail"):
                vision_status = old_vs
                old_vc = old_entry.get("vision_exit_code")
                if old_vc in (0, 2):
                    vision_code = int(old_vc)
    if not mechanical_passed or vision_code == 1:
        exit_code = 1
    elif vision_code == 2 and vision_status != "disabled" and (require_vision or vision_fn is not None):
        exit_code = 2
    else:
        exit_code = 0
    result = FigureCheckResult(
        fig_id=fig_id, exit_code=exit_code, pdf_path=str(pdf_resolved), png_path=str(png_path),
        width_mm=width_mm, min_font_pt=float(geom.get("min_font_pt") or 0.0), sha256=digest,
        cached=cached, mechanical_passed=mechanical_passed, vision_exit_code=vision_code,
        vision_status=vision_status, issues=issues,
    )
    if update_registry:
        update_figure_registry(
            ws,
            result,
            pdf_path=pdf_resolved,
            src_path=src_path,
            track=eff_track,
            title=title,
            caption=caption,
            template_id=template_id,
            palette=palette,
            placement=placement,
            manual_reviewed=manual_reviewed,
        )
    return result


def backfill_unregistered_figures(ws: WorkspacePaths) -> list[str]:
    """Mechanically register any generated work/figures/*.pdf missing from registry.json so no figure is orphaned."""
    if not ws.figures_dir.is_dir():
        return []
    _, figs = read_figure_registry(ws.figures_registry_json)
    existing: set[str] = set(figs.keys())
    vision_disabled = is_vision_disabled_for_workspace(ws)

    registered_now: list[str] = []
    for pdf in sorted(ws.figures_dir.glob("*.pdf")):
        fid = pdf.stem
        if not fid or fid.startswith("_") or fid in existing:
            continue
        planned = _lookup_planned_figure_meta(ws, fid)
        stem = fid[4:] if fid.startswith("fig_") else fid
        src: Path | None = None
        is_planned_mech = (
            str(planned.get("kind") or "").strip().lower() == "mechanism"
            or str(planned.get("track") or "").strip().lower() == "mechanism"
        )
        py_track = "mechanism" if is_planned_mech else "matplotlib"
        track = str(planned.get("track") or py_track)
        for cand, trk in (
            (ws.figures_dir / f"gen_{fid}.py", py_track),
            (ws.figures_dir / f"gen_{stem}.py", py_track),
            (ws.figures_dir / f"{fid}.py", py_track),
            (ws.figures_dir / f"{fid}.tex", "tikz"),
            (ws.figures_dir / f"{fid}.html", "html_katex"),
        ):
            if cand.is_file():
                src = cand
                track = trk
                break
        inspect_figure(
            ws,
            fig_id=fid,
            pdf_path=pdf,
            src_path=src,
            track=track,
            vision_fn=None,
            require_vision=False,
            vision_disabled=vision_disabled,
            update_registry=True,
            title=str(planned.get("title") or ""),
            caption=str(planned.get("caption_draft") or ""),
            template_id=str(planned.get("matched_chart_id") or planned.get("reference_template_id") or ""),
            placement=str(planned.get("placement") or ""),
        )
        registered_now.append(fid)
    return registered_now
