"""Persistent ZCode figure-artist session runner, sandbox staging, artifact backup, and quality ranking."""

from __future__ import annotations

import inspect
import re
import shutil
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Sequence

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile
from core.figures.checker import scan_pdf_cjk_leakage, scan_pdf_stray_numbers, scan_script_for_hardcoded_arrays
from core.figures.color_context import EffectiveColorContext
from core.figures.figure_history import (
    _FIGURES_MODULE_DIR,
    _parse_artist_output,
    _run_python_plot_file,
    _score_candidate,
    _strip_code_fence,
    score_candidate,
)
from core.figures.figure_match import load_templates
from core.figures.html_export import check_pdf_geometry, export_html_to_pdf
from core.figures.iso_kit import load_matching_iso_audit
from core.figures.palette_engine import render_icons_catalog_markdown
from core.figures.plan_contract import _extract_recipe_code_for_bundle
from core.figures.scene_renderer import export_scene_to_pdf
from core.figures.studio_prompts import (
    PRINTPAGE_SCRIPT,
    PRINTPLOT_SCRIPT,
    PRINTTIKZ_SCRIPT,
    load_svg25d_craft_guide,
)
from core.figures.template_ast import build_flow_template_skeleton
from core.figures.tikz_engine import export_tikz_to_pdf
from core.figures.vision_client import (
    resolve_vision_config,
    review_image_with_vision,
    review_mechanism_physics_with_vision,
)
from core.figures.vision_ledger import sha256_file
from core.runner.profile_router import resolve_figure_artist_route
from core.runner.provider_credentials import resolve_route_credential
from core.runner.zcode_runner import DEFAULT_DISALLOWED_TOOLS, ZCodeRunner
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_json

ARTIST_DISALLOWED_TOOLS: tuple[str, ...] = (
    *DEFAULT_DISALLOWED_TOOLS,
    "WebFetch",
    "WebSearch",
    "Task",
    "Agent",
    "Skill",
    "TaskStop",
    "TodoRead",
    "TodoWrite",
    "ListSessions",
    "ReadSession",
    "CreateSession",
    "ForkSession",
    "SendToSession",
    "WaitSessions",
    "InterruptSession",
    "RenameSession",
    "ListModels",
)

_TEXT_ONLY_MODEL_HINTS: tuple[str, ...] = (
    "deepseek-coder",
    "qwen-coder",
    "qwen2.5-coder",
    "qwen3-coder",
    "codestral",
    "starcoder",
    "glm-4-flash",
    "o1-mini",
    "o3-mini",
)

_WEAK_VISION_MODEL_HINTS: tuple[str, ...] = (
    "deepseek-flash",
    "deepseek-chat",
    "deepseek-reasoner",
    "deepseek-v3",
    "deepseek-r1",
)

BACKUP_ARTIFACT_FILES: tuple[str, ...] = (
    "picture.html",
    "build_svg.py",
    "iso_audit.json",
    "vision_audit.json",
    "plot.py",
    "diagram.tex",
    "picture.pdf",
    "picture.png",
    "picture.svg",
    "plan.md",
    "caption.tex",
)


def model_id_supports_vision(model_id: str) -> bool:
    """Return False when a model ID is known to be text/code-only."""
    mid = str(model_id or "").strip().lower()
    if not mid:
        return True
    if any(tok in mid for tok in ("-vl", "vl-", "vision", "pixtral", "4o", "claude", "gemini", "gpt-5", "gpt-4.1")):
        return True
    if any(hint in mid for hint in _TEXT_ONLY_MODEL_HINTS):
        return False
    return True


def model_id_has_strong_vision(model_id: str) -> bool:
    """Return True when a model ID has reliable built-in multimodal visual inspection."""
    if not model_id_supports_vision(model_id):
        return False
    mid = str(model_id or "").strip().lower()
    if any(hint in mid for hint in _WEAK_VISION_MODEL_HINTS):
        return False
    return True


def route_supports_vision_image(route: Any) -> bool:
    """Return True when a resolved route supports image inputs."""
    caps = getattr(route, "capabilities", None)
    if caps is not None and not bool(getattr(caps, "supports_image", True)):
        return False
    prov = getattr(route, "provider", None)
    return model_id_supports_vision(str(getattr(prov, "model_id", "") or ""))


def route_has_strong_vision(route: Any) -> bool:
    """Return True when a resolved route has strong native vision capabilities."""
    if not route_supports_vision_image(route):
        return False
    prov = getattr(route, "provider", None)
    return model_id_has_strong_vision(str(getattr(prov, "model_id", "") or ""))


def resolve_artist_route_and_key(
    profile: ModelProfile,
    app_paths: AppPaths,
    artist_id: str,
    api_key: str,
    runner: ZCodeRunner,
    ws: WorkspacePaths | None = None,
    *,
    route_resolver: Callable[..., Any] | None = None,
    credential_resolver: Callable[..., str] | None = None,
) -> tuple[Any, str]:
    """Resolve the model route and API credential for a figure artist slot."""
    eff_slot = artist_id if re.fullmatch(r"artist_[1-4]", str(artist_id or "")) else "artist_1"
    r_fn = route_resolver or resolve_figure_artist_route
    c_fn = credential_resolver or resolve_route_credential
    route = r_fn(
        profile,
        eff_slot,
        engine_mode=runner.engine_mode,
        builtin_path=app_paths.builtin_provider_config,
    )
    resolved_key = c_fn(
        app_paths,
        profile,
        route.provider.api_type,
        route.provider.base_url,
        explicit_key=api_key,
        route_slot=eff_slot,
        ws_env_file=ws.env_file if ws is not None else None,
    )
    if not resolved_key:
        raise ValueError(f"未配置 {eff_slot} / U4 模型 API Key，无法启动画手。")
    return route, resolved_key


def resolve_workspace_lang(ws: WorkspacePaths) -> str:
    """Resolve active paper language ('zh' or 'en') via unified contest identity."""
    from lib.paper_profile import resolve_contest_identity

    _, lang = resolve_contest_identity(ws.work_dir, project_json=ws.project_json, default_lang="zh")
    return lang


def stage_sandbox_files(
    wdir: Path,
    *,
    ws: WorkspacePaths,
    context_text: str,
    ref_texts: Sequence[str],
    width_mm: float,
    color_ctx: EffectiveColorContext,
    kind: str,
    template_id: str = "",
    chart_template_script: Path | None = None,
    existing_script_path: Path | None = None,
    current_png_path: Path | None = None,
    current_html_path: Path | None = None,
    include_icons_guide: bool = False,
    include_svg25d_guide: bool = False,
) -> dict[str, bool]:
    """Populate a persistent artist working folder with paper context, audit helpers, and optional templates."""
    paper_dir = wdir / "paper"
    paper_dir.mkdir(parents=True, exist_ok=True)
    (paper_dir / "context.md").write_text(context_text, encoding="utf-8")
    if ref_texts:
        (paper_dir / "ref_numbers.txt").write_text("\n\n".join(ref_texts)[:200_000], encoding="utf-8")
    atomic_write_json(
        paper_dir / "workspace_paths.json",
        {
            "workspace_root": str(ws.root.resolve()),
            "work_dir": str(ws.work_dir.resolve()),
            "results_dir": str(ws.results_dir.resolve()),
            "reports_dir": str(ws.reports_dir.resolve()),
            "figures_dir": str(ws.figures_dir.resolve()),
            "paper_dir": str(ws.paper_dir.resolve()),
            "data_freeze": str((ws.reports_dir / "DATA_FREEZE.json").resolve()),
        },
    )

    (wdir / "printpage.py").write_text(PRINTPAGE_SCRIPT, encoding="utf-8")
    (wdir / "printplot.py").write_text(PRINTPLOT_SCRIPT, encoding="utf-8")
    (wdir / "printtikz.py").write_text(PRINTTIKZ_SCRIPT, encoding="utf-8")

    cfg_payload = {
        "kind": kind,
        "lang": resolve_workspace_lang(ws),
        "width_mm": width_mm,
        "palette_id": color_ctx.palette_id,
        "custom_colors": list(color_ctx.raw_colors),
        "alpha_pct": color_ctx.alpha_pct,
        "cmap_id": color_ctx.cmap_id,
        "custom_cmap_stops": list(color_ctx.cmap_stops),
        "config_dir": str(color_ctx.config_dir.resolve()) if color_ctx.config_dir else "",
        "ws_root": str(ws.root.resolve()),
        "work_dir": str(ws.work_dir.resolve()),
        "repo_root": str(_FIGURES_MODULE_DIR.parents[1].resolve()),
        "max_aspect_ratio": 1.15 if kind == "experiment" else 1.08,
        "min_drawings": 20 if include_svg25d_guide else 16,
        "max_blank_bottom_ratio": 0.22,
    }
    atomic_write_json(wdir / "printpage_cfg.json", cfg_payload)

    flags = {
        "has_template_base": False,
        "has_template_skeleton": False,
        "has_chart_template_ref": False,
        "has_base_script": False,
        "has_current_png": False,
        "has_current_html": False,
        "has_icons_guide": False,
        "has_svg25d_guide": False,
        "has_iso_kit": False,
    }
    if template_id:
        tpl_html = _FIGURES_MODULE_DIR / "html_templates" / f"{template_id}.html"
        if tpl_html.is_file():
            raw_tpl = tpl_html.read_text(encoding="utf-8", errors="replace")
            shutil.copy2(tpl_html, wdir / "template_base.html")
            flags["has_template_base"] = True
            if len(raw_tpl.encode("utf-8")) > 24_000:
                tpl_meta = next((t for t in load_templates() if str(t.get("id") or "") == template_id), {"id": template_id})
                (wdir / "template_skeleton.md").write_text(
                    build_flow_template_skeleton(raw_tpl, tpl_meta),
                    encoding="utf-8",
                )
                flags["has_template_skeleton"] = True
    if include_icons_guide:
        (wdir / "ICONS_GUIDE.md").write_text(render_icons_catalog_markdown(), encoding="utf-8")
        flags["has_icons_guide"] = True
    if include_svg25d_guide:
        guide_txt = load_svg25d_craft_guide()
        if guide_txt:
            (wdir / "SVG_25D_CRAFT_GUIDE.md").write_text(guide_txt, encoding="utf-8")
            flags["has_svg25d_guide"] = True
        iso_kit_src = _FIGURES_MODULE_DIR / "iso_kit.py"
        if iso_kit_src.is_file():
            shutil.copy2(iso_kit_src, wdir / "iso_kit.py")
            flags["has_iso_kit"] = True
    if chart_template_script and chart_template_script.is_file():
        raw_chart_code = chart_template_script.read_text(encoding="utf-8-sig", errors="replace")
        if len(raw_chart_code) > 10_000:
            compact_code, _ = _extract_recipe_code_for_bundle(
                raw_chart_code,
                max_chars=14_000,
                staged_work_path="chart_template_ref.py",
            )
            (wdir / "chart_template_ref.py").write_text(compact_code, encoding="utf-8")
        else:
            shutil.copy2(chart_template_script, wdir / "chart_template_ref.py")
        flags["has_chart_template_ref"] = True
    if existing_script_path and existing_script_path.is_file():
        shutil.copy2(existing_script_path, wdir / "base_draft.py")
        flags["has_base_script"] = True
    if current_png_path and current_png_path.is_file():
        shutil.copy2(current_png_path, wdir / "current_before.png")
        flags["has_current_png"] = True
    if current_html_path and current_html_path.is_file():
        shutil.copy2(current_html_path, wdir / "current_source.html")
        flags["has_current_html"] = True
    return flags


def compute_turn_rank(
    geom: dict[str, Any],
    dom: dict[str, Any],
    ast_list: Sequence[dict[str, Any]],
    stray_list: list[str],
    vis_blocking: int,
    kind_tag: str,
) -> tuple[int, int, float]:
    """Rank an artist repair round: fewest total blockers, fewest vision blockers, highest mechanical score."""
    score_val, _ = score_candidate(
        geom,
        dom,
        stray_list,
        ast_issues=ast_list,
        is_html_art=(kind_tag in ("html", "svg25d")),
        is_python_plot=(kind_tag == "python"),
    )
    mech_blocking = len(
        [
            i
            for i in (list(geom.get("issues") or []) + list(dom.get("issues") or []) + list(ast_list))
            if i.get("severity", "major") != "info"
        ]
    )
    return (-(mech_blocking + vis_blocking), -vis_blocking, score_val)


class ArtistArtifactBackup:
    """Manages best-round artifact snapshots inside ``<wdir>/.best_backup`` for lossless rollback."""

    def __init__(self, wdir: Path, files: Sequence[str] = BACKUP_ARTIFACT_FILES) -> None:
        self.wdir = wdir
        self.backup_dir = wdir / ".best_backup"
        self.files = tuple(files)
        self.best_rank: tuple[int, int, float] | None = None
        self.best_meta: dict[str, Any] | None = None

    def maybe_save(self, rank: tuple[int, int, float], meta: dict[str, Any]) -> bool:
        """Snapshot current working artifacts when ``rank`` strictly improves on the stored best."""
        if self.best_rank is not None and rank <= self.best_rank:
            return False
        self.best_rank = rank
        self.best_meta = meta
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        for fn in self.files:
            src_f = self.wdir / fn
            if src_f.is_file():
                shutil.copy2(src_f, self.backup_dir / fn)
        return True

    def restore(self) -> None:
        """Restore the best saved snapshot back into ``wdir``."""
        if not self.backup_dir.is_dir():
            return
        for fn in self.files:
            bk_f = self.backup_dir / fn
            if bk_f.is_file():
                shutil.copy2(bk_f, self.wdir / fn)

    def cleanup(self) -> None:
        """Delete the temporary backup directory."""
        if self.backup_dir.is_dir():
            shutil.rmtree(self.backup_dir, ignore_errors=True)


def _filter_process_hook_kwargs(
    fn: Any,
    on_process_start: Callable[[int], None] | None,
    on_process_exit: Callable[[int], None] | None,
) -> dict[str, Any]:
    if on_process_start is None and on_process_exit is None:
        return {}
    hooks: dict[str, Any] = {}
    try:
        params = inspect.signature(fn).parameters
        has_var_kw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())
        if on_process_start is not None and (has_var_kw or "on_process_start" in params):
            hooks["on_process_start"] = on_process_start
        if on_process_exit is not None and (has_var_kw or "on_process_exit" in params):
            hooks["on_process_exit"] = on_process_exit
    except (TypeError, ValueError):
        if on_process_start is not None:
            hooks["on_process_start"] = on_process_start
        if on_process_exit is not None:
            hooks["on_process_exit"] = on_process_exit
    return hooks


def extract_fallback_source_from_response(
    response_text: str,
    *,
    artist_id: str,
    render_engine: str,
    wdir: Path,
    width_mm: float,
    color_ctx: EffectiveColorContext,
    ref_texts: Sequence[str],
    export_scene_fn: Callable[..., Any] | None = None,
    check_geom_fn: Callable[..., dict[str, Any]] | None = None,
    lang: str = "zh",
) -> tuple[str | None, dict[str, Any] | None, str]:
    """Fallback code extraction when an artist replies with inline code instead of writing disk files.

    Returns ``(updated_out_kind, immediate_scene_payload_or_None, parse_error)``.
    """
    text = str(response_text or "").strip()
    if not text:
        return None, None, ""
    plot_py = wdir / "plot.py"
    diag_tex = wdir / "diagram.tex"
    pic_html = wdir / "picture.html"
    pic_pdf = wdir / "picture.pdf"
    out_scene = wdir / "figure.scene.json"

    if render_engine == "python":
        if not plot_py.is_file():
            code = _strip_code_fence(text)
            if "import " in code and ("matplotlib" in code or "figkit" in code or "plot_utils" in code):
                plot_py.write_text(code, encoding="utf-8")
        return None, None, ""

    if render_engine == "tikz":
        if not diag_tex.is_file():
            code = _strip_code_fence(text)
            if r"\begin{tikzpicture}" in code or r"\documentclass" in code:
                diag_tex.write_text(code, encoding="utf-8")
        return None, None, ""

    if not pic_html.is_file():
        try:
            parsed_kind, payload = _parse_artist_output(text, artist_id)
            if parsed_kind == "html":
                pic_html.write_text(str(payload), encoding="utf-8")
                return ("svg25d" if render_engine == "svg25d" else "html"), None, ""
            exp_scene = export_scene_fn or export_scene_to_pdf
            geom_fn = check_geom_fn or check_pdf_geometry
            exp = exp_scene(
                payload,
                pic_pdf,
                title=artist_id,
                width_mm=width_mm,
                palette_id=color_ctx.palette_id,
                custom_colors=list(color_ctx.raw_colors),
                alpha_pct=color_ctx.alpha_pct,
                cmap_id=color_ctx.cmap_id,
                custom_cmap_stops=list(color_ctx.cmap_stops),
                config_dir=color_ctx.config_dir,
                save_scene_path=out_scene,
                save_html_path=pic_html,
                dpi=220,
            )
            if exp.ok and pic_pdf.is_file():
                best_geom = dict(geom_fn(pic_pdf, expected_width_mm=width_mm) or {})
                if str(lang or "zh").strip().lower().startswith("en"):
                    cjk_hits = scan_pdf_cjk_leakage(pic_pdf)
                    if cjk_hits:
                        g_iss = list(best_geom.get("issues") or [])
                        g_iss.insert(
                            0,
                            {
                                "code": "cjk_in_en_figure",
                                "severity": "blocker",
                                "description": (
                                    f"English-contest figure contains Chinese characters: {', '.join(cjk_hits[:4])}. "
                                    "Replace ALL Chinese text with 100% academic English."
                                ),
                            },
                        )
                        best_geom["issues"] = g_iss
                        best_geom["ok"] = False
                stray_nums = scan_pdf_stray_numbers(pic_pdf, ref_texts) if ref_texts else []
                mech_passed = bool(best_geom.get("ok", True)) and not any(
                    i.get("severity", "major") != "info" for i in (best_geom.get("issues") or [])
                )
                return (
                    "scene",
                    {
                        "kind": "scene",
                        "scene": payload,
                        "geom": best_geom,
                        "dom_audit": {},
                        "ast_issues": [],
                        "stray_numbers": stray_nums,
                        "mechanical_passed": mech_passed,
                        "error": "",
                    },
                    "",
                )
            return "scene", None, ""
        except Exception as exc:
            return None, None, str(exc)
    return None, None, ""


def _build_repair_delta_prompt(
    *,
    render_engine: str,
    out_kind: str,
    last_err: str,
    width_mm: float,
    need_physics_audit: bool,
    cur_vision_blocking: int,
) -> str:
    cmd = (
        "python printtikz.py diagram.tex"
        if render_engine == "tikz"
        else ("python printplot.py plot.py" if render_engine == "python" else "python printpage.py picture.html")
    )
    if need_physics_audit and cur_vision_blocking > 0:
        if out_kind == "svg25d":
            physics_note = (
                "\nFor 2.5D physical/occlusion fixes: verify bottom-to-top `<g>` z-elevation order (supporting parts drawn BEFORE overhanging upper bodies), "
                'move intricate micro-details into panel (b) `<svg data-edit="illustration">`, ensure closed flux loops circulate consistently, '
                "and remove any >=3-line side/bottom formula stack."
            )
        else:
            physics_note = (
                "\nFor physical mechanism fixes: ensure closed flux/circulation loops have consistent arrow directions across both the main view and zoomed insets, "
                "action-reaction force arrows match their text labels, and replace any >=3-line formula stack or numeric x-y data curve with a pure geometric/physical sub-view."
            )
    else:
        physics_note = ""
    lang_note = (
        "\nLANGUAGE LOCK: This is an English contest paper; replace EVERY Chinese character in all labels, headers, legends, and caption.tex with crisp academic English."
        if "cjk_in_en_figure" in last_err
        else ""
    )
    return (
        "The draft did not yet pass our quality gate. Fix ALL issues below, run "
        f"`{cmd}` until STATUS: PASS, and confirm in <=3 lines:\n{last_err}\n"
        f"Keep print width {width_mm:.1f}mm, single page, readable text, zero overlaps/clipping.{physics_note}{lang_note}"
    )


@dataclass(frozen=True)
class ArtistSessionDeps:
    """Optional collaborator overrides for ``run_persistent_artist_turn`` (defaults to module globals)."""

    runner_cls: Any = None
    resolve_route_and_key: Any = None
    resolve_figure_artist_route: Any = None
    resolve_route_credential: Any = None
    resolve_vision_config: Any = None
    model_id_supports_vision: Any = None
    route_has_strong_vision: Any = None
    export_html_to_pdf: Any = None
    export_tikz_to_pdf: Any = None
    export_scene_to_pdf: Any = None
    check_pdf_geometry: Any = None
    review_mechanism_physics_with_vision: Any = None
    review_image_with_vision: Any = None


def run_persistent_artist_turn(
    *,
    artist_id: str,
    prompt: str,
    wdir: Path,
    hdir: Path,
    ws: WorkspacePaths,
    ref_texts: list[str],
    width_mm: float,
    color_ctx: EffectiveColorContext,
    render_engine: str,
    kind: str,
    profile: ModelProfile,
    app_paths: AppPaths,
    api_key: str,
    topic: str = "",
    paper_excerpt: str = "",
    min_drawings: int | None = None,
    max_blank_bottom: float | None = None,
    max_repair_rounds: int = 2,
    resume_session_id: str = "",
    cancel_event: threading.Event | None = None,
    on_process_start: Callable[[int], None] | None = None,
    on_process_exit: Callable[[int], None] | None = None,
    _deps: ArtistSessionDeps | None = None,
) -> dict[str, Any]:
    """Run or resume a persistent ZCode artist session with mechanical X-Ray audit & blind-artist vision assist."""
    deps = _deps or ArtistSessionDeps()
    runner_cls = deps.runner_cls or ZCodeRunner
    resolve_vcfg_fn = deps.resolve_vision_config or resolve_vision_config
    model_vis_fn = deps.model_id_supports_vision or model_id_supports_vision
    strong_vis_fn = deps.route_has_strong_vision or route_has_strong_vision
    html_export_fn = deps.export_html_to_pdf or export_html_to_pdf
    tikz_export_fn = deps.export_tikz_to_pdf or export_tikz_to_pdf
    scene_export_fn = deps.export_scene_to_pdf or export_scene_to_pdf
    geom_check_fn = deps.check_pdf_geometry or check_pdf_geometry
    phys_vision_fn = deps.review_mechanism_physics_with_vision or review_mechanism_physics_with_vision
    img_vision_fn = deps.review_image_with_vision or review_image_with_vision

    runner = runner_cls(app_paths=app_paths)
    if deps.resolve_route_and_key is not None:
        route, resolved_key = deps.resolve_route_and_key(profile, app_paths, artist_id, api_key, runner, ws=ws)
    else:
        route, resolved_key = resolve_artist_route_and_key(
            profile,
            app_paths,
            artist_id,
            api_key,
            runner,
            ws=ws,
            route_resolver=deps.resolve_figure_artist_route,
            credential_resolver=deps.resolve_route_credential,
        )

    hdir.mkdir(parents=True, exist_ok=True)
    # Enrich printpage_cfg.json with app_root / topic / draft_vision_assist for two-step --draft clay pre-inspection.
    cfg_file = wdir / "printpage_cfg.json"
    if cfg_file.is_file():
        try:
            import json as _json

            cfg_data = _json.loads(cfg_file.read_text(encoding="utf-8"))
            if isinstance(cfg_data, dict):
                cfg_data["app_root"] = str(app_paths.root.resolve())
                cfg_data["ws_root"] = str(ws.root.resolve())
                if topic:
                    cfg_data["topic"] = topic
                cfg_data["draft_vision_assist"] = bool(
                    kind == "mechanism" and render_engine == "svg25d" and not strong_vis_fn(route)
                )
                atomic_write_json(cfg_file, cfg_data)
        except Exception:
            pass
    extra_env = color_ctx.to_env_dict()
    ws_lang = resolve_workspace_lang(ws)
    session_start = time.monotonic()

    if resume_session_id:
        turn = runner.resume_turn(
            session_id=resume_session_id,
            delta_prompt=prompt,
            work_dir=wdir,
            home_dir=hdir,
            route=route,
            api_key=resolved_key,
            proxy=profile.proxy,
            extra_env=extra_env,
            timeout_s=1200,
            disallowed_tools=ARTIST_DISALLOWED_TOOLS,
            cancel_event=cancel_event,
            **_filter_process_hook_kwargs(runner.resume_turn, on_process_start, on_process_exit),
        )
    else:
        turn = runner.run_turn(
            prompt=prompt,
            work_dir=wdir,
            home_dir=hdir,
            route=route,
            api_key=resolved_key,
            proxy=profile.proxy,
            extra_env=extra_env,
            timeout_s=1200,
            disallowed_tools=ARTIST_DISALLOWED_TOOLS,
            cancel_event=cancel_event,
            **_filter_process_hook_kwargs(runner.run_turn, on_process_start, on_process_exit),
        )
    if getattr(turn, "cancelled", False):
        raise RuntimeError("绘图任务已取消。")

    session_id = str(turn.session_id or resume_session_id or "").strip()
    last_err = ""
    best_geom: dict[str, Any] = {}
    best_dom: dict[str, Any] = {}
    ast_issues: list[dict[str, Any]] = []
    stray_nums: list[str] = []
    out_kind = render_engine if render_engine in ("python", "tikz", "svg25d") else "html"
    scene_obj: dict[str, Any] | None = None
    vision_audit_runs = 0
    last_vision_issues: list[dict[str, Any]] = []
    last_vision_blocking = 0
    prev_vision_blocking = 0
    last_round_ok = False

    pic_html = wdir / "picture.html"
    plot_py = wdir / "plot.py"
    diag_tex = wdir / "diagram.tex"
    pic_pdf = wdir / "picture.pdf"
    pic_png = wdir / "picture.png"
    backup = ArtistArtifactBackup(wdir)

    for repair_round in range(max_repair_rounds + 1):
        round_ok = False
        best_geom = {}
        best_dom = {}
        ast_issues = []
        stray_nums = []

        extracted_kind, immediate_scene, extract_err = extract_fallback_source_from_response(
            turn.response_text,
            artist_id=artist_id,
            render_engine=render_engine,
            wdir=wdir,
            width_mm=width_mm,
            color_ctx=color_ctx,
            ref_texts=ref_texts,
            export_scene_fn=scene_export_fn,
            check_geom_fn=geom_check_fn,
            lang=ws_lang,
        )
        if extracted_kind is not None:
            out_kind = extracted_kind
        if immediate_scene is not None:
            scene_payload = dict(immediate_scene)
            if ws_lang.startswith("en") and pic_pdf.is_file():
                s_geom = dict(scene_payload.get("geom") or {})
                s_issues = list(s_geom.get("issues") or [])
                if not any(isinstance(i, dict) and i.get("code") == "cjk_in_en_figure" for i in s_issues):
                    cjk_hits = scan_pdf_cjk_leakage(pic_pdf)
                    if cjk_hits:
                        s_issues.insert(
                            0,
                            {
                                "code": "cjk_in_en_figure",
                                "severity": "blocker",
                                "description": (
                                    f"English-contest figure contains Chinese characters: {', '.join(cjk_hits[:4])}. "
                                    "Replace ALL Chinese text with 100% academic English."
                                ),
                            },
                        )
                        s_geom["issues"] = s_issues
                        s_geom["ok"] = False
                        scene_payload["geom"] = s_geom
                        scene_payload["mechanical_passed"] = False
            backup.cleanup()
            return {
                **scene_payload,
                "session_id": session_id,
                "model_id": route.provider.model_id,
            }
        if extract_err:
            last_err = extract_err

        repair_reasons: list[str] = []
        if render_engine == "tikz" and diag_tex.is_file():
            out_kind = "tikz"
            tk_res = tikz_export_fn(
                diag_tex,
                pic_pdf,
                width_mm=width_mm,
                lang=resolve_workspace_lang(ws),
                palette=color_ctx.palette_id,
                custom_colors=list(color_ctx.raw_colors),
                alpha_pct=color_ctx.alpha_pct,
                cmap_id=color_ctx.cmap_id,
                custom_cmap_stops=list(color_ctx.cmap_stops),
                config_dir=color_ctx.config_dir,
                out_png=pic_png,
                dpi=220,
            )
            if tk_res.ok and pic_pdf.is_file():
                round_ok = True
                best_geom = geom_check_fn(pic_pdf, expected_width_mm=width_mm)
                if ws_lang.startswith("en"):
                    cjk_hits = scan_pdf_cjk_leakage(pic_pdf)
                    if cjk_hits:
                        g_iss = list(best_geom.get("issues") or [])
                        g_iss.insert(
                            0,
                            {
                                "code": "cjk_in_en_figure",
                                "severity": "blocker",
                                "description": (
                                    f"English-contest figure contains Chinese characters: {', '.join(cjk_hits[:4])}. "
                                    "Replace ALL Chinese text with 100% academic English."
                                ),
                            },
                        )
                        best_geom["issues"] = g_iss
                        best_geom["ok"] = False
                stray_nums = scan_pdf_stray_numbers(pic_pdf, ref_texts) if ref_texts else []
                for b in [i for i in (best_geom.get("issues") or []) if i.get("severity", "major") != "info"][:5]:
                    repair_reasons.append(f"- [{b.get('code')}] {b.get('description')}")
                if kind == "mechanism" and min_drawings is not None:
                    drawings = int(best_geom.get("drawing_count") or 0)
                    if drawings < int(min_drawings):
                        repair_reasons.append(
                            f"- [oversimplified_mechanism] Only {drawings} vector drawings (<{int(min_drawings)}); "
                            "preserve full domain engineering cross-sections, structural sub-parts, and zoomed detail / inset quantitative mini-plot rather than bare rectangles."
                        )
            else:
                repair_reasons.append(f"- [tikz_error] {tk_res.error}")
        elif render_engine == "python" and plot_py.is_file():
            out_kind = "python"
            need_run = (
                not pic_pdf.is_file()
                or not pic_png.is_file()
                or plot_py.stat().st_mtime_ns > pic_pdf.stat().st_mtime_ns
            )
            ok_run, run_err = (
                _run_python_plot_file(
                    plot_py,
                    out_pdf=pic_pdf,
                    out_png=pic_png,
                    color_ctx=color_ctx,
                    work_dir=ws.work_dir,
                    cwd=wdir,
                )
                if need_run
                else (True, "")
            )
            if ok_run and pic_pdf.is_file():
                round_ok = True
                best_geom = geom_check_fn(pic_pdf, expected_width_mm=width_mm)
                if ws_lang.startswith("en"):
                    cjk_hits = scan_pdf_cjk_leakage(pic_pdf)
                    if cjk_hits:
                        g_iss = list(best_geom.get("issues") or [])
                        g_iss.insert(
                            0,
                            {
                                "code": "cjk_in_en_figure",
                                "severity": "blocker",
                                "description": (
                                    f"English-contest figure contains Chinese characters: {', '.join(cjk_hits[:4])}. "
                                    "Replace ALL Chinese text with 100% academic English."
                                ),
                            },
                        )
                        best_geom["issues"] = g_iss
                        best_geom["ok"] = False
                ast_issues = [] if kind == "mechanism" else scan_script_for_hardcoded_arrays(plot_py)
                stray_nums = scan_pdf_stray_numbers(pic_pdf, ref_texts) if ref_texts else []
                for b in [i for i in (best_geom.get("issues") or []) if i.get("severity", "major") != "info"][:5]:
                    repair_reasons.append(f"- [{b.get('code')}] {b.get('description')}")
                for a in ast_issues[:4]:
                    repair_reasons.append(f"- [{a.get('code')}] {a.get('description')}")
                if kind == "mechanism" and min_drawings is not None:
                    drawings = int(best_geom.get("drawing_count") or 0)
                    if drawings < int(min_drawings):
                        repair_reasons.append(
                            f"- [oversimplified_mechanism] Only {drawings} vector drawings (<{int(min_drawings)}); "
                            "preserve full domain engineering cross-sections, structural sub-parts, and zoomed detail / inset quantitative mini-plot rather than bare rectangles."
                        )
            else:
                repair_reasons.append(f"- [script_error] {run_err}")
        elif pic_html.is_file():
            out_kind = "svg25d" if render_engine == "svg25d" else "html"
            exp = html_export_fn(
                pic_html,
                pic_pdf,
                width_mm=width_mm,
                height_mm=None,
                palette=color_ctx.palette_id,
                custom_colors=list(color_ctx.raw_colors),
                alpha_pct=color_ctx.alpha_pct,
                cmap_id=color_ctx.cmap_id,
                custom_cmap_stops=list(color_ctx.cmap_stops),
                config_dir=color_ctx.config_dir,
                out_png=pic_png,
                dpi=220,
                preserve_html_height=True,
                run_dom_audit=True,
                max_aspect_ratio=1.15 if kind == "experiment" else 1.08,
                diagram_role_order=True,
            )
            if exp.ok and pic_pdf.is_file():
                round_ok = True
                best_geom = geom_check_fn(pic_pdf, expected_width_mm=width_mm)
                if ws_lang.startswith("en"):
                    cjk_hits = scan_pdf_cjk_leakage(pic_pdf)
                    if cjk_hits:
                        g_iss = list(best_geom.get("issues") or [])
                        g_iss.insert(
                            0,
                            {
                                "code": "cjk_in_en_figure",
                                "severity": "blocker",
                                "description": (
                                    f"English-contest figure contains Chinese characters: {', '.join(cjk_hits[:4])}. "
                                    "Replace ALL Chinese text with 100% academic English."
                                ),
                            },
                        )
                        best_geom["issues"] = g_iss
                        best_geom["ok"] = False
                best_dom = dict(exp.dom_audit or {})
                iso_issues = load_matching_iso_audit(pic_html) if out_kind == "svg25d" else []
                try:
                    if out_kind == "svg25d" and 'class="fig draft-clay"' in pic_html.read_text(encoding="utf-8", errors="replace"):
                        iso_issues = [
                            {
                                "code": "draft_mode_left_on",
                                "severity": "blocker",
                                "description": (
                                    "picture.html is still in clay draft mode (class='fig draft-clay'); "
                                    "re-run 'python build_svg.py' without --draft to render final colors and labels."
                                ),
                            },
                            *iso_issues,
                        ]
                except OSError:
                    pass
                if iso_issues:
                    merged_dom_issues = list(best_dom.get("issues") or [])
                    merged_dom_issues.extend(iso_issues)
                    best_dom["issues"] = merged_dom_issues
                    if any(i.get("severity", "major") != "info" for i in iso_issues):
                        best_dom["ok"] = False
                stray_nums = scan_pdf_stray_numbers(pic_pdf, ref_texts) if ref_texts else []
                combined = list(best_geom.get("issues") or []) + list(best_dom.get("issues") or [])
                for b in [i for i in combined if i.get("severity", "major") != "info"][:6]:
                    repair_reasons.append(f"- [{b.get('code')}] {b.get('description')}")
                min_draw = int(min_drawings) if min_drawings is not None else (20 if out_kind == "svg25d" else 16)
                max_blank = float(max_blank_bottom) if max_blank_bottom is not None else 0.22
                drawings = int(best_geom.get("drawing_count") or 0)
                if drawings < min_draw:
                    if out_kind == "svg25d":
                        repair_reasons.append(
                            f"- [low_graphic_richness] Only {drawings} vector drawings (<{min_draw}); build concrete 2.5D isometric structures, cutaways, gradients, and directional arrows per SVG_25D_CRAFT_GUIDE.md."
                        )
                    else:
                        repair_reasons.append(
                            f"- [low_graphic_richness] Only {drawings} vector drawings (<{min_draw}); pair boxes with ICONS_GUIDE.md icons or concise inline <svg> micro-diagrams."
                        )
                blank_bottom = float(best_geom.get("blank_bottom_ratio") or 0.0)
                rec_h = float(best_geom.get("recommended_height_mm") or 104.0)
                if blank_bottom > max_blank:
                    repair_reasons.append(
                        f"- [excess_bottom_whitespace] Bottom {blank_bottom * 100:.1f}% is empty (limit {max_blank * 100:.0f}%); tighten height to ~{rec_h:.1f}mm."
                    )
            else:
                repair_reasons.append(f"- [export_error] {exp.error or 'HTML PDF export failed'}")
        else:
            detail = (getattr(turn, "error_message", "") or getattr(turn, "stderr_tail", "") or "").strip()
            repair_reasons.append(detail[:240] or "Target source file was not written.")

        if (
            repair_round == 0
            and getattr(turn, "timed_out", False)
            and not (pic_html.is_file() or plot_py.is_file() or diag_tex.is_file())
        ):
            last_err = "\n".join(repair_reasons)
            break

        v_cfg = resolve_vcfg_fn(app_paths, ws=ws)
        vision_available = v_cfg is not None and model_vis_fn(v_cfg.model_id)
        need_physics_audit = kind == "mechanism"
        need_visual_audit = need_physics_audit or (not strong_vis_fn(route))
        max_vision_audits = (max_repair_rounds + 1) if need_physics_audit else 1
        cur_vision_issues: list[dict[str, Any]] = []
        cur_vision_blocking = 0
        if (
            not repair_reasons
            and round_ok
            and need_visual_audit
            and vision_available
            and pic_png.is_file()
            and vision_audit_runs < max_vision_audits
            and (repair_round < max_repair_rounds or need_physics_audit)
        ):
            vision_audit_runs += 1
            if kind == "mechanism":
                v_code, v_issues = phys_vision_fn(
                    pic_png,
                    topic=topic or artist_id,
                    paper_excerpt=paper_excerpt,
                    render_engine=out_kind,
                    width_mm=width_mm,
                    app_paths=app_paths,
                    ws=ws,
                )
            else:
                v_code, v_issues = img_vision_fn(
                    pic_png,
                    {
                        "fig_id": artist_id,
                        "track": "matplotlib" if out_kind == "python" else ("tikz" if out_kind == "tikz" else "html_katex"),
                        "width_mm": width_mm,
                    },
                    mode="figure",
                    app_paths=app_paths,
                    ws=ws,
                )
            cur_vision_issues = list(v_issues or [])
            if v_code in (0, 1) and pic_pdf.is_file():
                try:
                    atomic_write_json(
                        wdir / "vision_audit.json",
                        {
                            "vision_exit_code": int(v_code),
                            "vision_status": "passed" if v_code == 0 else "failed",
                            "pdf_sha256": sha256_file(pic_pdf),
                        },
                    )
                except Exception:
                    pass
            if v_code == 1:
                tag = "physics" if kind == "mechanism" else "visual"
                for vi in cur_vision_issues:
                    if str(vi.get("severity") or "major") != "info":
                        cur_vision_blocking += 1
                        loc = f" @ {vi.get('location')}" if vi.get("location") else ""
                        hint = f" (Fix: {vi.get('fix_hint')})" if vi.get("fix_hint") else ""
                        repair_reasons.append(f"- [{tag}:{vi.get('code')}]{loc}: {vi.get('description')}{hint}")
            prev_vision_blocking = cur_vision_blocking
        elif need_physics_audit and vision_available:
            cur_vision_blocking = max(1, prev_vision_blocking)
        last_vision_issues = cur_vision_issues
        last_vision_blocking = cur_vision_blocking
        last_round_ok = round_ok

        if round_ok and pic_pdf.is_file() and best_geom:
            backup.maybe_save(
                compute_turn_rank(best_geom, best_dom, ast_issues, stray_nums, cur_vision_blocking, out_kind),
                {
                    "kind": out_kind,
                    "geom": best_geom,
                    "dom_audit": best_dom,
                    "ast_issues": list(ast_issues),
                    "stray_numbers": list(stray_nums),
                    "vision_issues": list(cur_vision_issues),
                    "vision_blocking": cur_vision_blocking,
                },
            )

        if not repair_reasons:
            backup.cleanup()
            return {
                "kind": out_kind,
                "scene": scene_obj,
                "geom": best_geom,
                "dom_audit": best_dom,
                "ast_issues": ast_issues,
                "stray_numbers": stray_nums,
                "vision_issues": last_vision_issues,
                "session_id": session_id,
                "model_id": route.provider.model_id,
                "error": "",
            }

        last_err = "\n".join(repair_reasons)
        if repair_round >= max_repair_rounds or not session_id:
            break
        if repair_round >= 1 and (time.monotonic() - session_start) > 1140.0:
            break

        delta = _build_repair_delta_prompt(
            render_engine=render_engine,
            out_kind=out_kind,
            last_err=last_err,
            width_mm=width_mm,
            need_physics_audit=need_physics_audit,
            cur_vision_blocking=cur_vision_blocking,
        )
        try:
            turn = runner.resume_turn(
                session_id=session_id,
                delta_prompt=delta,
                work_dir=wdir,
                home_dir=hdir,
                route=route,
                api_key=resolved_key,
                proxy=profile.proxy,
                extra_env=extra_env,
                timeout_s=300,
                disallowed_tools=ARTIST_DISALLOWED_TOOLS,
                cancel_event=cancel_event,
                **_filter_process_hook_kwargs(runner.resume_turn, on_process_start, on_process_exit),
            )
        except Exception as repair_exc:
            if cancel_event is not None and cancel_event.is_set():
                backup.cleanup()
                raise RuntimeError("绘图任务已取消。") from repair_exc
            last_round_ok = False
            last_err = f"{last_err}\n- [repair_timeout] {repair_exc}"
            break
        if getattr(turn, "cancelled", False):
            backup.cleanup()
            raise RuntimeError("绘图任务已取消。")

    if backup.best_meta is not None:
        cur_ok = last_round_ok and pic_pdf.is_file() and bool(best_geom)
        cur_rank: tuple[int, int, float] | None = None
        if cur_ok:
            cur_rank = compute_turn_rank(
                best_geom,
                best_dom,
                ast_issues,
                stray_nums,
                last_vision_blocking,
                out_kind,
            )
        if not cur_ok or (backup.best_rank is not None and (cur_rank is None or backup.best_rank > cur_rank)):
            backup.restore()
            out_kind = str(backup.best_meta["kind"])
            best_geom = backup.best_meta["geom"]
            best_dom = backup.best_meta["dom_audit"]
            ast_issues = backup.best_meta["ast_issues"]
            stray_nums = backup.best_meta["stray_numbers"]
            last_vision_issues = list(backup.best_meta.get("vision_issues") or [])
    backup.cleanup()

    return {
        "kind": out_kind,
        "scene": scene_obj,
        "geom": best_geom,
        "dom_audit": best_dom,
        "ast_issues": ast_issues,
        "stray_numbers": stray_nums,
        "vision_issues": last_vision_issues,
        "session_id": session_id,
        "model_id": route.provider.model_id,
        "error": last_err,
    }


# Backward-compatible private aliases
_model_id_supports_vision = model_id_supports_vision
_model_id_has_strong_vision = model_id_has_strong_vision
_route_supports_vision_image = route_supports_vision_image
_route_has_strong_vision = route_has_strong_vision
_resolve_artist_route_and_key = resolve_artist_route_and_key
_resolve_workspace_lang = resolve_workspace_lang
_stage_sandbox_files = stage_sandbox_files
_run_persistent_artist_turn = run_persistent_artist_turn
