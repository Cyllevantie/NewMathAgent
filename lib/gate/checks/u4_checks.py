"""Deterministic mechanical checks for U4 (3-track figures, PDF quality, and LaTeX includes)."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from lib.paper_profile import resolve_contest_identity
from lib.utils.tex import extract_macro_args, iter_figure_macro_calls
from lib.visualization.quality import read_pdf_figure_metadata
from lib.visualization.text_budget import scan_script_text_budget

# Math typesetting fonts (KaTeX + matplotlib mathtext / TeX families).
_MATH_FONT_PREFIXES = (
    "KaTeX_", "STIX", "CMMI", "CMR", "CMSY", "CMEX", "MSBM", "MSAM", "EUFM", "RSFS",
    "LMMath", "LMRoman", "LMROMAN", "LatinModernMath", "NewComputerModernMath",
    "XITSMath", "AsanaMath", "Asana", "TeXGyre", "DejaVuMath", "CambriaMath",
    "Symbol", "MTMI", "MTSY", "MTEX",
)
_MATH_FONT_PREFIXES_LOWER = tuple(prefix.lower() for prefix in _MATH_FONT_PREFIXES)


def _is_math_font(font_name: str) -> bool:
    """Return True when `font_name` (with optional PyMuPDF `ABCDEF+` subset tag) is a math font."""
    raw = str(font_name or "")
    font_base = raw.split("+", 1)[1] if "+" in raw else raw
    return font_base.lower().startswith(_MATH_FONT_PREFIXES_LOWER)

_PT_PER_MM = 72.0 / 25.4
_ZERO_WIDTH_RE = re.compile(r"[\u200b\u200c\u200d\ufeff]+")
_INCLUDEGRAPHICS_RE = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}")
_CJK_RE = re.compile(r"[\u4e00-\u9fff]+")
_NON_DATA_PLAN_KINDS = frozenset({
    "first_figure",
    "conceptual_flow",
    "flowchart",
    "diagram",
    "architecture",
    "roadmap",
    "framework",
    "mechanism",
    "schematic",
    "physical_mechanism",
    "geometry_schematic",
    "tikz_mechanism",
    "physical3d",
    "physical_3d",
    "3d_physical",
    "web_photo",
    "background_photo",
    "background_visual",
    "scene_photo",
})
_NON_DATA_PLAN_TRACKS = frozenset({
    "html_katex",
    "html",
    "diagram",
    "flowchart",
    "architecture",
    "conceptual_flow",
    "mechanism",
    "tikz",
    "physical_mechanism",
    "physical3d",
    "physical_3d",
    "3d_physical",
    "web_photo",
    "background_photo",
    "background_visual",
    "scene_photo",
})
_NON_DATA_PLAN_FAMILIES = frozenset({
    "conceptual_flow",
    "flowchart",
    "diagram",
    "roadmap",
    "architecture",
    "workflow",
    "framework",
    "流程图",
    "技术路线",
    "物理机理",
    "physical_mechanism",
    "mechanism",
    "geometry_schematic",
    "schematic",
    "physics_mechanism",
    "physical3d",
    "physical_3d",
    "3d_physical",
    "web_photo",
    "background_photo",
    "background_visual",
    "scene_photo",
})


def _read_json(path: Path) -> Any:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def _emit(check: str, status: str, issues: list[str], advisories: list[str] | None = None, **extra: Any) -> int:
    payload = {
        "check": check,
        "status": status,
        "issues": issues,
        "advisories": advisories or [],
        **extra,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if status in ("PASS", "ADVISORY", "NOT_APPLICABLE"):
        return 0
    if status in ("NEEDS_INPUT", "UNVERIFIED"):
        return 2
    return 1


def _workspace_lang(root: Path) -> str:
    """Resolve active contest language ('zh' or 'en') from workspace contract/profile."""
    _, lang = resolve_contest_identity(root, default_lang="zh")
    return lang


def _extract_cjk_samples(text: str, limit: int = 4) -> list[str]:
    """Extract up to `limit` unique CJK spans for concise diagnostic reporting."""
    found: list[str] = []
    seen: set[str] = set()
    for match in _CJK_RE.findall(str(text or "")):
        tok = match.strip()
        if tok and tok not in seen:
            seen.add(tok)
            found.append(tok[:16])
            if len(found) >= limit:
                break
    return found


def _planned_figures(root: Path) -> list[dict[str, Any]]:
    """Load planned figure specs from reports/FIGURE_PLAN.json when present."""
    raw = _read_json(root / "reports" / "FIGURE_PLAN.json")
    if not isinstance(raw, dict):
        return []
    figs = raw.get("figures")
    return [item for item in figs if isinstance(item, dict) and str(item.get("fig_id") or "").strip()] if isinstance(figs, list) else []


def _skipped_plan_fig_ids(root: Path) -> set[str]:
    """Return planned fig_ids explicitly skipped with a non-empty reason in FIGURE_PLAN.json."""
    raw = _read_json(root / "reports" / "FIGURE_PLAN.json")
    if not isinstance(raw, dict):
        return set()
    skipped: set[str] = set()
    for item in raw.get("skipped_with_reason") or []:
        if not isinstance(item, dict):
            continue
        fid = str(item.get("fig_id") or "").strip()
        reason = str(item.get("reason") or "").strip()
        if fid and reason:
            skipped.add(fid)
    for item in raw.get("figures") or []:
        if not isinstance(item, dict):
            continue
        fid = str(item.get("fig_id") or "").strip()
        status = str(item.get("status") or "").strip().lower()
        reason = str(item.get("reason") or item.get("skip_reason") or "").strip()
        if fid and status == "skipped" and reason:
            skipped.add(fid)
    return skipped


def _is_planned_data_figure(item: dict[str, Any]) -> bool:
    """Return True when a FIGURE_PLAN entry represents a quantitative matplotlib data figure."""
    if str(item.get("status") or "").strip().lower() == "skipped" and str(
        item.get("reason") or item.get("skip_reason") or ""
    ).strip():
        return False
    fid = str(item.get("fig_id") or "").strip().lower()
    kind = str(item.get("kind") or "").strip().lower()
    track = str(item.get("track") or "").strip().lower()
    fam = str(item.get("family") or "").strip().lower()
    if kind in _NON_DATA_PLAN_KINDS or track in _NON_DATA_PLAN_TRACKS or fam in _NON_DATA_PLAN_FAMILIES:
        return False
    if not kind and not track and ("roadmap" in fid or "mechanism" in fid):
        return False
    return True


def _required_plan_fig_ids(plan_figs: list[dict[str, Any]], skipped_ids: set[str] | None = None) -> list[str]:
    """Return P1 / core planned figure IDs that MUST be generated and registered before passing U4."""
    if not plan_figs:
        return []
    skip_set = skipped_ids or set()
    has_priority_tags = any(str(f.get("priority") or "").strip() for f in plan_figs)
    required: list[str] = []
    for f in plan_figs:
        fid = str(f.get("fig_id") or "").strip()
        if not fid or fid in skip_set:
            continue
        if str(f.get("status") or "").strip().lower() == "skipped" and str(
            f.get("reason") or f.get("skip_reason") or ""
        ).strip():
            continue
        prio = str(f.get("priority") or "").strip().upper()
        kind = str(f.get("kind") or "").strip().lower()
        fam = str(f.get("family") or "").strip().lower()
        placement = str(f.get("placement") or "main").strip().lower()
        is_core = (
            prio == "P1"
            or kind in ("first_figure", "mechanism")
            or fam in ("physical_mechanism", "物理机理")
            or (not prio and fam == "conceptual_flow")
            or (not has_priority_tags and placement != "appendix")
        )
        if is_core and fid not in required:
            required.append(fid)
    return required


def _page_width_mm(root: Path) -> float:
    contract = _read_json(root / "reports" / "TASK_CONTRACT.json")
    if isinstance(contract, dict):
        profile = contract.get("contest_profile")
        if isinstance(profile, dict) and isinstance(profile.get("page_width_mm"), (int, float)):
            return float(profile["page_width_mm"])
    return 160.0


def _registry_entries(root: Path) -> list[dict[str, Any]]:
    reg = _read_json(root / "figures" / "registry.json")
    if not isinstance(reg, dict):
        return []
    figs = reg.get("figures")
    if isinstance(figs, list):
        entries = [x for x in figs if isinstance(x, dict)]
    elif isinstance(figs, dict):
        entries = [v for v in figs.values() if isinstance(v, dict)]
    else:
        return []
    # Registry URLs are relative to the workspace. Gates receive its work/ subdirectory.
    for entry in entries:
        for key in ("src_path", "pdf_path", "png_path"):
            if isinstance(entry.get(key), str):
                entry[key] = entry[key].replace("\\", "/").removeprefix("work/")
    return entries


def _scan_hardcoded_arrays(src_path: Path) -> list[str]:
    from lib.visualization.ast_check import scan_hardcoded_numeric_arrays

    return [str(item.get("description") or "") for item in scan_hardcoded_numeric_arrays(src_path, require_data_load=True)]


def check_qa_physical3d(root: Path) -> int:
    """Run physical 3D figure QA in-process when 3D figures are present in figures/registry.json."""
    entries = [e for e in _registry_entries(root) if e.get("track") == "physical3d"]
    if not entries:
        return _emit("qa_physical3d", "NOT_APPLICABLE", [])

    try:
        from lib.validators.physical3d import qa_physical3d
    except ImportError as exc:
        return _emit("qa_physical3d", "UNVERIFIED", [f"[CHECK_UNAVAILABLE] 缺少 physical3d 检查依赖: {exc}"])

    placed_w = _page_width_mm(root)
    issues: list[str] = []
    for entry in entries:
        pdf_rel = str(entry.get("pdf_path") or "")
        pdf_path = root / pdf_rel
        if not pdf_rel or not pdf_path.is_file():
            issues.append(f"3D 图 `{entry.get('fig_id')}` 缺少 PDF: {pdf_rel}")
            continue
        if qa_physical3d.fitz is None:
            issues.append(f"[CHECK_UNAVAILABLE] 缺少 pymupdf 依赖，无法检查 3D 图 `{entry.get('fig_id')}` PDF")
            continue
        try:
            rep = qa_physical3d.check_pdf(pdf_path, None, None, placed_width_mm=placed_w)
        except Exception as exc:
            issues.append(f"3D 图 `{entry.get('fig_id')}` QA 执行异常: {exc}")
            continue
        if not rep.get("ok"):
            errs = rep.get("errors") or ["PDF 几何质检未通过"]
            joined = "; ".join(str(e) for e in errs[:3])
            if "[CHECK_UNAVAILABLE]" in joined:
                issues.append(
                    f"[CHECK_UNAVAILABLE] 3D 图 `{entry.get('fig_id')}`: "
                    f"{joined.replace('[CHECK_UNAVAILABLE]', '').strip()}"
                )
            else:
                issues.append(f"3D 图 `{entry.get('fig_id')}` QA 未通过: {joined}")
    deterministic_fails = [x for x in issues if "[CHECK_UNAVAILABLE]" not in x]
    if deterministic_fails:
        return _emit("qa_physical3d", "FAIL", issues)
    if any("[CHECK_UNAVAILABLE]" in x for x in issues):
        return _emit("qa_physical3d", "UNVERIFIED", issues)
    return _emit("qa_physical3d", "PASS", issues)


def _is_mechanism_entry(entry: dict[str, Any], plan_by_id: dict[str, dict[str, Any]]) -> bool:
    """Return True when a registry entry is a mechanism/schematic diagram rather than a data figure."""
    if str(entry.get("studio_kind") or "").strip().lower() in ("mechanism", "schematic", "physical_mechanism"):
        return True
    if str(entry.get("kind") or "").strip().lower() in ("mechanism", "schematic", "physical_mechanism"):
        return True
    fid = str(entry.get("fig_id") or "").strip()
    plan_item = plan_by_id.get(fid)
    if plan_item is not None:
        p_kind = str(plan_item.get("kind") or "").strip().lower()
        p_track = str(plan_item.get("track") or "").strip().lower()
        p_fam = str(plan_item.get("family") or "").strip().lower()
        if p_kind in ("mechanism", "schematic", "physical_mechanism", "geometry_schematic", "tikz_mechanism"):
            return True
        if p_track in ("mechanism", "tikz", "physical_mechanism"):
            return True
        if p_fam in ("mechanism", "schematic", "physical_mechanism", "geometry_schematic", "physics_mechanism", "物理机理"):
            return True
    return False


def check_figure_sources(root: Path) -> int:
    """Verify matplotlib figure scripts bind to results/DATA_FREEZE without hardcoded numeric arrays."""
    plan_figs = _planned_figures(root)
    plan_by_id = {
        str(f.get("fig_id") or "").strip(): f
        for f in plan_figs
        if str(f.get("fig_id") or "").strip()
    }
    entries = [
        e for e in _registry_entries(root)
        if e.get("track") == "matplotlib" and not _is_mechanism_entry(e, plan_by_id)
    ]
    if not entries:
        skipped_ids = _skipped_plan_fig_ids(root)
        planned_data = [
            str(f.get("fig_id") or "").strip()
            for f in plan_figs
            if _is_planned_data_figure(f) and str(f.get("fig_id") or "").strip() not in skipped_ids
        ]
        if planned_data:
            return _emit(
                "figure_sources_check",
                "FAIL",
                [
                    f"FIGURE_PLAN.json 规划了 {len(planned_data)} 张数据图 ({', '.join(planned_data[:6])})，"
                    "但 figures/registry.json 中没有任何已登记的 matplotlib 数据图"
                ],
            )
        return _emit("figure_sources_check", "NOT_APPLICABLE", [])

    issues: list[str] = []
    for entry in entries:
        src_rel = str(entry.get("src_path") or "")
        if not src_rel:
            issues.append(f"数据图 `{entry.get('fig_id')}` 缺少 src_path 绘图源码登记")
            continue
        src_path = root / src_rel
        if not src_path.is_file():
            issues.append(f"数据图 `{entry.get('fig_id')}` 源码不存在: {src_rel}")
            continue
        issues.extend(_scan_hardcoded_arrays(src_path))
    return _emit("figure_sources_check", "PASS" if not issues else "FAIL", issues)


def check_figure_text_budget(root: Path) -> int:
    """Verify matplotlib/mechanism figure scripts do not embed multi-sentence prose inside plot canvases."""
    seen: dict[Path, str] = {}
    for entry in _registry_entries(root):
        if entry.get("track") not in ("matplotlib", "physical3d", "mechanism", ""):
            continue
        src_rel = str(entry.get("src_path") or "")
        if src_rel and src_rel.endswith(".py"):
            p = (root / src_rel).resolve()
            if p.is_file():
                seen[p] = str(entry.get("fig_id") or p.stem)

    fig_dir = root / "figures"
    if fig_dir.is_dir():
        for py_file in sorted(fig_dir.glob("gen_*.py")):
            seen.setdefault(py_file.resolve(), py_file.stem)

    if not seen:
        return _emit("figure_text_budget", "NOT_APPLICABLE", [])

    issues: list[str] = []
    for src_path in sorted(seen):
        for finding in scan_script_text_budget(src_path):
            issues.append(str(finding.get("description") or finding))
    return _emit("figure_text_budget", "PASS" if not issues else "FAIL", issues, checked=len(seen))


def _inspect_pdf_geometry(
    pdf_path: Path,
    placed_width_mm: float,
    check_overlap: bool,
    *,
    lang: str = "zh",
) -> list[str]:
    try:
        import numpy as np
        import pymupdf
    except ImportError:
        return ["[CHECK_UNAVAILABLE] 缺少 pymupdf/numpy 依赖"]

    issues: list[str] = []
    meta = read_pdf_figure_metadata(pdf_path)
    for layout_msg in meta.get("layout_issues") or []:
        if str(layout_msg).strip():
            issues.append(f"{pdf_path.name} 画布遮挡: {str(layout_msg).strip()}")

    check_cjk = str(lang or "zh").strip().lower().startswith("en")
    cjk_samples: list[str] = []
    cjk_seen: set[str] = set()

    with pymupdf.open(pdf_path) as doc:
        if len(doc) == 0:
            return [f"{pdf_path.name} 为空 PDF"]
        is_html_diagram = str((doc.metadata or {}).get("subject") or "").startswith("nma:width_mm=")
        min_allowed_pt = 6.5 if is_html_diagram else 8.0
        page = doc[0]
        rect = page.rect
        if rect.width <= 1 or rect.height <= 1:
            return [f"{pdf_path.name} 页面尺寸异常: {rect.width}x{rect.height}"]

        # Fast 72-DPI raster check to reject completely blank or uniform-color renders.
        pix = page.get_pixmap(dpi=72, alpha=False)
        samples = np.frombuffer(pix.samples, dtype=np.uint8)
        if samples.size == 0 or int(samples.max()) - int(samples.min()) < 3:
            issues.append(f"{pdf_path.name} 页面渲染为空白或纯色")

        scale = (placed_width_mm * _PT_PER_MM) / rect.width if rect.width > 0 else 1.0
        boxes: list[tuple[float, float, float, float, str]] = []
        min_pt: float | None = None
        min_math_script_pt: float | None = None
        text_dict = page.get_text("dict")
        for block in text_dict.get("blocks", []):
            if block.get("type") != 0:
                continue
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    # Strip zero-width layout spaces emitted by math typesetting engines.
                    txt = _ZERO_WIDTH_RE.sub("", str(span.get("text") or "")).strip()
                    if not txt:
                        continue
                    if check_cjk and len(cjk_samples) < 4:
                        for tok in _extract_cjk_samples(txt, limit=4):
                            if tok not in cjk_seen:
                                cjk_seen.add(tok)
                                cjk_samples.append(tok)
                                if len(cjk_samples) >= 4:
                                    break
                    size_pt = float(span.get("size") or 0.0) * scale
                    font_name = str(span.get("font") or "")
                    is_math_font = _is_math_font(font_name)
                    is_math_script = is_math_font and len(txt) <= 12 and size_pt < min_allowed_pt
                    if size_pt > 0.1:
                        if is_math_script:
                            min_math_script_pt = size_pt if min_math_script_pt is None else min(min_math_script_pt, size_pt)
                        else:
                            min_pt = size_pt if min_pt is None else min(min_pt, size_pt)
                    x0, y0, x1, y1 = span.get("bbox", (0, 0, 0, 0))
                    if x0 < -2 or y0 < -2 or x1 > rect.width + 2 or y1 > rect.height + 2:
                        issues.append(f"{pdf_path.name} 文字 `{txt[:20]}` 越出画布边界")
                    # Ignore single-glyph arrows and math spans in pairwise text overlap checks.
                    if len(txt) >= 2 and not is_math_font:
                        boxes.append((x0, y0, x1, y1, txt))

        if cjk_samples:
            issues.append(
                f"{pdf_path.name} 英文赛题图件含中文字符残留: {', '.join(cjk_samples)}（请全部改为英文标注后重绘）"
            )
        if min_pt is not None and min_pt < min_allowed_pt:
            issues.append(
                f"{pdf_path.name} 最小印刷字号 {min_pt:.2f}pt < {min_allowed_pt:.1f}pt (按版心宽 {placed_width_mm:.1f}mm 折算)"
            )
        if min_math_script_pt is not None and min_math_script_pt < 5.5:
            issues.append(
                f"{pdf_path.name} 数学上下标印刷字号 {min_math_script_pt:.2f}pt < 5.5pt (按版心宽 {placed_width_mm:.1f}mm 折算)"
            )

        if check_overlap:
            overlaps = 0
            for i in range(len(boxes)):
                ax0, ay0, ax1, ay1, atxt = boxes[i]
                area_a = max(1e-3, (ax1 - ax0) * (ay1 - ay0))
                for j in range(i + 1, len(boxes)):
                    bx0, by0, bx1, by1, btxt = boxes[j]
                    ix = min(ax1, bx1) - max(ax0, bx0)
                    iy = min(ay1, by1) - max(ay0, by0)
                    if ix <= 2.0 or iy <= 2.0:
                        continue
                    inter = ix * iy
                    area_b = max(1e-3, (bx1 - bx0) * (by1 - by0))
                    if inter / min(area_a, area_b) > 0.22:
                        overlaps += 1
                        if overlaps <= 3:
                            issues.append(f"{pdf_path.name} 文字重叠: `{atxt[:16]}` vs `{btxt[:16]}`")
    return issues


def check_html_pdf(root: Path) -> int:
    """Validate HTML-track figure PDFs for clipping and text overlap."""
    entries = [e for e in _registry_entries(root) if e.get("track") == "html_katex"]
    if not entries:
        return _emit("html_pdf_check", "NOT_APPLICABLE", [])

    width_mm = _page_width_mm(root)
    lang = _workspace_lang(root)
    issues: list[str] = []
    for entry in entries:
        pdf_rel = str(entry.get("pdf_path") or "")
        pdf_path = root / pdf_rel
        if not pdf_rel or not pdf_path.is_file():
            issues.append(f"HTML 图 `{entry.get('fig_id')}` 缺少 PDF: {pdf_rel}")
            continue
        placed = float(entry.get("width_mm") or width_mm)
        issues.extend(_inspect_pdf_geometry(pdf_path, placed, check_overlap=True, lang=lang))

    if any("[CHECK_UNAVAILABLE]" in x for x in issues):
        return _emit("html_pdf_check", "UNVERIFIED", issues)
    return _emit("html_pdf_check", "PASS" if not issues else "FAIL", issues)


def pending_figure_reviews(root: Path) -> list[str]:
    """List requested reviews that did not finish; 'disabled'/'passed'/'cached_pass' and manual acceptance are never pending."""
    return [
        str(row.get("fig_id") or row.get("pdf_path") or "unknown") for row in _registry_entries(root)
        if str(row.get("vision_status") or "").strip().lower() in ("unavailable", "not_requested")
        and row.get("manual_reviewed") is not True
        and row.get("mechanical_passed") is not False
    ]


def check_figure_pdf_quality(root: Path) -> int:
    """Verify every figure PDF meets printed >=8pt typography, language, plan coverage, and boundary rules."""
    fig_dir = root / "figures"
    if not fig_dir.is_dir():
        return _emit("figure_pdf_quality_check", "NEEDS_INPUT", ["缺少 figures/ 目录"])
    pdfs = sorted(fig_dir.glob("*.pdf"))
    if not pdfs:
        return _emit("figure_pdf_quality_check", "NEEDS_INPUT", ["figures/ 目录下无任何 PDF 图件"])

    width_mm = _page_width_mm(root)
    lang = _workspace_lang(root)
    width_by_name: dict[str, float] = {}
    issues: list[str] = []
    entries = _registry_entries(root)
    present_registered_ids: set[str] = set()
    for entry in entries:
        fid = str(entry.get("fig_id") or "").strip()
        rel = str(entry.get("pdf_path") or "")
        if rel and entry.get("width_mm"):
            width_by_name[Path(rel).name] = float(entry["width_mm"])
        if rel and (root / rel).is_file():
            if fid:
                present_registered_ids.add(fid)
            present_registered_ids.add(Path(rel).stem)
        if str(entry.get("vision_status") or "").strip().lower() in ("failed", "cached_fail"):
            issues.append(f"{entry.get('fig_id') or rel} 视觉检查未通过，请按已有结论修图后复核。")
        elif entry.get("mechanical_passed") is False:
            issues.append(f"{entry.get('fig_id') or rel} 单图机检未通过，请修正后重新核验。")

    required_ids = _required_plan_fig_ids(_planned_figures(root), _skipped_plan_fig_ids(root))
    if required_ids:
        missing_ids = [fid for fid in required_ids if fid not in present_registered_ids]
        if missing_ids:
            issues.append(
                f"FIGURE_PLAN.json 规划的核心(P1)图件缺失未生成 ({len(missing_ids)}/{len(required_ids)}): "
                + ", ".join(missing_ids[:8])
            )

    for pdf_path in pdfs:
        meta_w = read_pdf_figure_metadata(pdf_path).get("placed_width_mm")
        placed = (
            float(meta_w)
            if isinstance(meta_w, (int, float)) and meta_w > 20
            else width_by_name.get(pdf_path.name, width_mm)
        )
        issues.extend(_inspect_pdf_geometry(pdf_path, placed, check_overlap=True, lang=lang))

    pending = pending_figure_reviews(root)
    if pending:
        issues.append("[CHECK_UNAVAILABLE] 尚待视觉核验或人工复核：" + "、".join(pending))
    deterministic_fails = [x for x in issues if "[CHECK_UNAVAILABLE]" not in x]
    if deterministic_fails:
        return _emit("figure_pdf_quality_check", "FAIL", issues, checked=len(pdfs))
    if any("[CHECK_UNAVAILABLE]" in x for x in issues):
        return _emit("figure_pdf_quality_check", "UNVERIFIED", issues, checked=len(pdfs))
    return _emit("figure_pdf_quality_check", "PASS", issues, checked=len(pdfs))


def _extract_latex_figure_refs(text: str) -> list[str]:
    """Extract figure paths from \\includegraphics, \\paperfigure*, \\appfigure, and pair/stack macros."""
    refs: list[str] = []
    for call in extract_macro_args(
        text,
        ("includegraphics", "paperfigure", "paperfigurehere", "appfigure"),
        1,
        allow_optional=True,
        skip_comments=True,
    ):
        ref = call.args[0].strip()
        if ref:
            refs.append(ref)
    for item in iter_figure_macro_calls(text, include_appendix=True, skip_comments=True):
        if item.macro in ("paperfigurepair", "paperfigurestack", "paperfigurepairw"):
            ref = item.file.strip()
            if ref:
                refs.append(ref)
    return refs


def check_latex_includes(root: Path) -> int:
    """Verify figures/latex_includes.tex and figures/registry.json reference existing figure files."""
    inc_path = root / "figures" / "latex_includes.tex"
    entries = _registry_entries(root)
    if not inc_path.is_file() and not entries:
        return _emit("latex_includes", "NEEDS_INPUT", ["缺少 figures/latex_includes.tex 与 figures/registry.json"])

    lang = _workspace_lang(root)
    issues: list[str] = []
    if not inc_path.is_file():
        issues.append("缺少 figures/latex_includes.tex（U4 必须输出图件引入清单供 U5 嵌入论文）")
    else:
        text = inc_path.read_text(encoding="utf-8-sig", errors="replace")
        registered = {(root / row[key]).resolve() for row in entries for key in ("pdf_path", "png_path")
                      if isinstance(row.get(key), str) and row[key]}
        refs = _extract_latex_figure_refs(text)
        if not refs:
            issues.append("figures/latex_includes.tex 未包含任何 \\paperfigure / \\appfigure / \\includegraphics 图件引用")
        for ref in refs:
            cand = ref.strip()
            found = next((path.resolve()
                          for base in (root, root / "figures", root / "paper", root / "paper" / "figures")
                          for path in (base / cand, base / f"{cand}.pdf", base / f"{cand}.png")
                          if path.is_file()), None)
            if found is None:
                issues.append(f"latex_includes.tex 引用的图件不存在: {cand}")
            elif found not in registered:
                issues.append(f"latex_includes.tex 引用的图件未在 figures/registry.json 登记: {cand}")

    for entry in entries:
        pdf_rel = str(entry.get("pdf_path") or "")
        if pdf_rel and not (root / pdf_rel).is_file():
            issues.append(f"registry.json 图件 `{entry.get('fig_id')}` 文件缺失: {pdf_rel}")
        caption = str(entry.get("caption") or "").strip()
        if not caption:
            issues.append(f"registry.json 图件 `{entry.get('fig_id')}` 缺少 caption")
        elif lang == "en":
            cjk = _extract_cjk_samples(caption)
            if cjk:
                issues.append(
                    f"registry.json 英文赛题图件 `{entry.get('fig_id')}` 的 caption 含中文字符残留: {', '.join(cjk)}"
                )

    return _emit("latex_includes", "PASS" if not issues else "FAIL", issues)


_HANDLERS = {
    "qa_physical3d": check_qa_physical3d,
    "figure_sources_check": check_figure_sources,
    "figure_text_budget": check_figure_text_budget,
    "html_pdf_check": check_html_pdf,
    "figure_pdf_quality_check": check_figure_pdf_quality,
    "latex_includes": check_latex_includes,
}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="U4 deterministic gate checks")
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--check", required=True, choices=sorted(_HANDLERS))
    args = ap.parse_args(argv)
    return _HANDLERS[args.check](args.root.resolve())


if __name__ == "__main__":
    raise SystemExit(main())
