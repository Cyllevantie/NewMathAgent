"""Dedicated multi-vector physical/geometric mechanism figure engine (Python Matplotlib, XeLaTeX/TikZ, and Flat-2.5D SVG)."""

from __future__ import annotations

import re
import shutil
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Callable, Sequence

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, utc_now_iso
from core.figures.artist_session import (
    ARTIST_DISALLOWED_TOOLS,
    ArtistSessionDeps,
    model_id_has_strong_vision,
    model_id_supports_vision,
    resolve_artist_route_and_key,
    resolve_workspace_lang,
    route_has_strong_vision,
    route_supports_vision_image,
    run_persistent_artist_turn,
    score_candidate,
    stage_sandbox_files,
)
from core.figures.checker import contest_page_width, scan_pdf_cjk_leakage, scan_pdf_stray_numbers
from core.figures.color_context import resolve_effective_color_context
from core.figures.figure_history import (
    _FIGURES_MODULE_DIR,
    _append_run_ledger,
    _compose_contact_sheet,
    _gather_paper_context,
    _install_candidate_into_figures,
    _load_workspace_reference_texts,
    _parse_artist_output,
    _resolve_figure_python_script,
    _run_python_plot_file,
    _save_artist_state_snapshot,
    _save_studio_and_manifest,
    _strip_code_fence,
    _sync_artist_outputs_to_candidates,
    candidates_root,
    studio_root,
)
from core.figures.figure_match import get_chart_by_id, is_standalone_chart_script, rank_chart_catalog
from core.figures.html_export import check_pdf_geometry, export_html_to_pdf, find_headless_browser
from core.figures.iso_kit import load_matching_iso_audit
from core.figures.plan_contract import lookup_planned_template_id
from core.figures.policy import FIG_ID_RE
from core.figures.scene_renderer import export_scene_to_pdf
from core.figures.studio_prompts import (
    ArtistRoleSpec,
    build_mechanism_python_prompt,
    build_mechanism_svg25d_prompt,
    build_mechanism_tikz_prompt,
)
from core.figures.tikz_engine import export_tikz_to_pdf, find_xelatex
from core.figures.vision_client import (
    resolve_vision_config,
    review_image_with_vision,
    review_mechanism_physics_with_vision,
    score_figure_candidate_with_vision,
)
from core.runner.profile_router import resolve_figure_artist_route
from core.runner.provider_credentials import resolve_route_credential
from core.runner.zcode_runner import ZCodeRunner
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_json

# Backward-compatible re-exports for callers and tests importing session helpers from mechanism_studio.
_FIG_ID_RE = FIG_ID_RE
_score_candidate = score_candidate
_model_id_supports_vision = model_id_supports_vision
_model_id_has_strong_vision = model_id_has_strong_vision
_route_supports_vision_image = route_supports_vision_image
_route_has_strong_vision = route_has_strong_vision
_resolve_artist_route_and_key = resolve_artist_route_and_key
_resolve_workspace_lang = resolve_workspace_lang
_stage_sandbox_files = stage_sandbox_files

_SVG25D_CHART_IDS: frozenset[str] = frozenset(
    {
        "cylinder_field_cutaway",
        "cylinder_radial_pair",
        "sphere_quarter_cut",
        "hemisphere_shell_cut",
        "hollow_cylinder_cut",
        "torus_quarter_cut",
        "oblique_cylinder_cut",
        "conic_section_3d",
        "isometric_wireframe_structure",
        "wireframe_structure",
        "gradient_solid_structure",
        "radial_fv_pair",
        "sci_1716_mechanism_donut",
    }
)

_BARREN_MECHANISM_TEMPLATE_IDS: frozenset[str] = frozenset(
    {
        "free_body_diagram",
        "inclined_plane_forces",
        "block_forces",
        "pulley_system",
        "spring_mass",
        "suspension_equilibrium",
        "connected_bodies",
        "geometry_construction",
        "process_steps",
    }
)

_PURE_2D_CHART_IDS: frozenset[str] = _BARREN_MECHANISM_TEMPLATE_IDS | frozenset(
    {
        "radial_fv_strip",
        "radial_control_volumes",
        "concentric_layers_section",
        "polar_plot",
        "sector_region",
        "section_structure",
        "nozzle_section",
    }
)

_SVG25D_EXPLICIT_RE = re.compile(
    r"(2\.5\s*d|平面\s*3\s*d|扁平\s*(?:2\.5d|3d|立体)|等轴测|轴测|isometric|flat[\s-]*3d|svg25d)",
    re.IGNORECASE,
)

# Tightly interlocking mechanical/electromagnetic assemblies default to crisp 2D orthographic cross-sections
# (Python + TikZ) unless the user explicitly asks for 2.5D/isometric rendering.
_INTERLOCKING_2D_MECHANISM_RE = re.compile(
    r"(抱轨|磁悬浮|磁浮|悬浮架|悬浮系统|轨道梁|电磁铁|磁路|气隙|空气弹簧|转向架|悬架|车体|"
    r"齿轮箱?|变速箱|连杆|曲柄|凸轮|轴承|活塞|阀门|机械臂|传动机构|减振器|阻尼器|"
    r"maglev|bogie|guideway|track\s*beam|air\s*spring|air\s*gap|electromagnet|magnetic\s*circuit|"
    r"suspension|gearbox|linkage|crank|piston|valve|robotic\s*arm|actuator)",
    re.IGNORECASE,
)

_SVG25D_TOPIC_RE = re.compile(
    r"(三维|立体|3\s*d|剖切|切面|圆柱|球体|圆锥|圆筒|定日镜|太阳锥|吸收塔|集热器|光锥|光线追踪|镜场|光路|"
    r"多层|分层|膜|渗流|多孔介质|海浪|涌浪|风暴|洪涝|堤坝|大气|海洋|地形|建筑|城市|基站|无人机|风电|光伏|"
    r"反应釜|电池|热湿|传热传质|收缩|边界层|空间耦合|控制体|"
    r"cutaway|heliostat|solar\s*cone|receiver\s*tower|ray[\s-]*trac|cylinder|sphere|multilayer|multi[\s-]*layer|"
    r"porous|storm|flood|coastal|levee|atmosphere|terrain|building|drone|uav|turbine|photovoltaic|battery|"
    r"reactor|heat[\s-]*moisture|shrinkage|volumetric|spatial\s+coupling)",
    re.IGNORECASE,
)


def prefers_svg25d_mechanism(
    *,
    topic: str,
    caption: str = "",
    section: str = "",
    matched_chart_id: str = "",
) -> bool:
    """Return True when a mechanism figure strongly benefits from Flat-3D (2.5D isometric) visualization."""
    text = f"{topic} {caption} {section}".strip()
    cid = str(matched_chart_id or "").strip().lower()
    if _SVG25D_EXPLICIT_RE.search(text):
        return True
    if _INTERLOCKING_2D_MECHANISM_RE.search(text):
        return False
    if cid in _SVG25D_CHART_IDS:
        return True
    if _SVG25D_TOPIC_RE.search(text):
        return True
    if cid in _PURE_2D_CHART_IDS:
        return False
    return False


def choose_mechanism_engine_pair(
    *,
    topic: str,
    caption: str = "",
    section: str = "",
    matched_chart_id: str = "",
    render_engine: str = "auto",
    has_xelatex: bool = True,
    has_browser: bool = True,
    artist_count: int | None = None,
) -> tuple[list[ArtistRoleSpec], dict[str, str]]:
    """Select at most 2 complementary mechanism engines from the 3-engine pool (python / tikz / svg25d)."""
    req_eng = str(render_engine or "auto").strip().lower()
    r_py = ArtistRoleSpec(
        "artist_1",
        "Python 物理机理精绘",
        "mechanism_python",
        "Draw a publication-grade vector physical/geometric mechanism schematic using standalone Matplotlib "
        "(multi-layer geometry, cutaway/cross-section, vivid inward/outward flux arrows, clean whitespace+leader labels with zero white-box cutouts, NO bottom equation wall).",
    )
    r_tikz = ArtistRoleSpec(
        "artist_2",
        "XeLaTeX / TikZ 矢量机理图",
        "mechanism_tikz",
        "Draw a razor-sharp XeLaTeX/TikZ vector mechanism schematic fusing multi-layer physical geometry, vivid flux arrows, crisp sans/Hei annotations, and inline TeX math (NO bulky bottom formula-wall box).",
    )
    r_svg25d = ArtistRoleSpec(
        "artist_2",
        "扁平 2.5D 矢量机理图",
        "mechanism_svg25d",
        "Draw a Nature/BioRender-caliber Flat-3D (2.5D matte isometric HTML+SVG+KaTeX) vector mechanism schematic "
        "with 3-face palette-linked matte shading, consistent perspective, verified physical directions/occlusion, and flat-editable Workbench labels.",
    )

    if req_eng in ("svg25d", "html_25d", "2.5d", "flat3d"):
        if has_browser:
            only = ArtistRoleSpec("artist_1", r_svg25d.title, r_svg25d.emphasis, r_svg25d.guidance)
            return [only], {only.artist_id: "svg25d"}
        return [r_py], {r_py.artist_id: "python"}
    if req_eng == "python":
        return [r_py], {r_py.artist_id: "python"}
    if req_eng == "tikz":
        only = ArtistRoleSpec("artist_1", r_tikz.title, r_tikz.emphasis, r_tikz.guidance)
        return [only], {only.artist_id: "tikz"}

    want_25d = has_browser and prefers_svg25d_mechanism(
        topic=topic,
        caption=caption,
        section=section,
        matched_chart_id=matched_chart_id,
    )
    if artist_count == 1:
        if want_25d:
            only = ArtistRoleSpec("artist_1", r_svg25d.title, r_svg25d.emphasis, r_svg25d.guidance)
            return [only], {only.artist_id: "svg25d"}
        return [r_py], {r_py.artist_id: "python"}

    if want_25d:
        return [r_py, r_svg25d], {r_py.artist_id: "python", r_svg25d.artist_id: "svg25d"}
    if has_xelatex:
        return [r_py, r_tikz], {r_py.artist_id: "python", r_tikz.artist_id: "tikz"}
    if has_browser:
        return [r_py, r_svg25d], {r_py.artist_id: "python", r_svg25d.artist_id: "svg25d"}
    return [r_py], {r_py.artist_id: "python"}


def _run_persistent_artist_turn(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """Backward-compatible facade delegating to ``artist_session.run_persistent_artist_turn``.

    Forwards current module-level collaborator bindings so legacy monkeypatches against
    ``core.figures.mechanism_studio`` keep working transparently.
    """
    deps = ArtistSessionDeps(
        runner_cls=ZCodeRunner,
        resolve_route_and_key=(
            _resolve_artist_route_and_key
            if _resolve_artist_route_and_key is not resolve_artist_route_and_key
            else None
        ),
        resolve_figure_artist_route=resolve_figure_artist_route,
        resolve_route_credential=resolve_route_credential,
        resolve_vision_config=resolve_vision_config,
        model_id_supports_vision=_model_id_supports_vision,
        route_has_strong_vision=_route_has_strong_vision,
        export_html_to_pdf=export_html_to_pdf,
        export_tikz_to_pdf=export_tikz_to_pdf,
        export_scene_to_pdf=export_scene_to_pdf,
        check_pdf_geometry=check_pdf_geometry,
        review_mechanism_physics_with_vision=review_mechanism_physics_with_vision,
        review_image_with_vision=review_image_with_vision,
    )
    return run_persistent_artist_turn(*args, _deps=deps, **kwargs)


def run_mechanism_parallel(
    ws: WorkspacePaths,
    *,
    app_paths: AppPaths,
    fig_id: str,
    topic: str,
    section: str = "model_formulation",
    caption: str = "",
    context_text: str = "",
    palette_id: str | None = None,
    custom_colors: Sequence[str] | None = None,
    alpha_pct: float | None = None,
    cmap_id: str | None = None,
    custom_cmap_stops: Sequence[str] | None = None,
    width_mm: float | None = None,
    reference_template_id: str | None = None,
    render_engine: str = "auto",
    artist_count: int | None = None,
    existing_script_path: Path | None = None,
    profile: ModelProfile | None = None,
    api_key: str = "",
    artist_executor: Callable[[ArtistRoleSpec, str, Path], str] | None = None,
    cancel_event: threading.Event | None = None,
    max_repair_rounds: int = 2,
) -> dict[str, Any]:
    """Run dual-vector physical/geometric mechanism drafting (Python Matplotlib + XeLaTeX/TikZ) and select the best candidate."""
    if not _FIG_ID_RE.fullmatch(fig_id):
        raise ValueError(f"Invalid fig_id: {fig_id!r}")

    eff_width = float(width_mm or contest_page_width(ws))
    ws_lang = _resolve_workspace_lang(ws)
    color_ctx = resolve_effective_color_context(
        palette_id=palette_id,
        custom_colors=list(custom_colors) if custom_colors else None,
        alpha_pct=alpha_pct,
        cmap_id=cmap_id,
        custom_cmap_stops=custom_cmap_stops,
        ws=ws,
        fig_id=fig_id,
        app_paths=app_paths,
        respect_env=True,
    )

    has_xelatex = find_xelatex() is not None
    has_browser = find_headless_browser(app_paths) is not None

    ref_id = str(reference_template_id or "").strip()
    matched_chart_recipe: dict[str, Any] | None = None
    matched_chart_script_path: Path | None = None
    planned_cid = ref_id or lookup_planned_template_id(ws, fig_id)
    if planned_cid and planned_cid.lower() not in ("custom", "bespoke", "none"):
        planned_ch = get_chart_by_id(planned_cid)
        if planned_ch and is_standalone_chart_script(planned_ch):
            matched_chart_recipe = {**planned_ch, "standalone_matplotlib": True}
    if matched_chart_recipe is None:
        cat_matches = rank_chart_catalog(
            family="物理机理",
            keywords=f"{topic} {caption} {section}",
            top_k=3,
        )
        if cat_matches:
            matched_chart_recipe = next((c for c in cat_matches if c.get("standalone_matplotlib")), cat_matches[0])
    if matched_chart_recipe:
        script_rel = str(matched_chart_recipe.get("script_file") or "").strip()
        if script_rel and matched_chart_recipe.get("standalone_matplotlib", False):
            cand_script = (_FIGURES_MODULE_DIR / script_rel).resolve()
            allowed_root = (_FIGURES_MODULE_DIR / "chart_templates").resolve()
            if allowed_root in cand_script.parents and cand_script.is_file():
                matched_chart_script_path = cand_script
    if existing_script_path is None:
        existing_script_path = _resolve_figure_python_script(ws, fig_id)

    active_roles, role_engines = choose_mechanism_engine_pair(
        topic=topic,
        caption=caption,
        section=section,
        matched_chart_id=str((matched_chart_recipe or {}).get("id") or planned_cid or ""),
        render_engine=render_engine,
        has_xelatex=has_xelatex,
        has_browser=has_browser,
        artist_count=artist_count,
    )

    eff_context = _gather_paper_context(ws, topic, context_text)
    ref_texts = _load_workspace_reference_texts(ws)
    if eff_context and eff_context not in ref_texts:
        ref_texts = [eff_context, *ref_texts]

    sroot = studio_root(ws, fig_id)
    croot = candidates_root(ws, fig_id)
    sroot.mkdir(parents=True, exist_ok=True)
    croot.mkdir(parents=True, exist_ok=True)

    def _run_one(idx: int, role: ArtistRoleSpec) -> dict[str, Any]:
        t0 = time.monotonic()
        s_adir = sroot / role.artist_id
        c_adir = croot / role.artist_id
        hdir = s_adir / "home"
        s_adir.mkdir(parents=True, exist_ok=True)
        c_adir.mkdir(parents=True, exist_ok=True)

        slot_engine = role_engines.get(role.artist_id, "python")
        staged_flags = _stage_sandbox_files(
            s_adir,
            ws=ws,
            context_text=eff_context,
            ref_texts=ref_texts,
            width_mm=eff_width,
            color_ctx=color_ctx,
            kind="mechanism",
            chart_template_script=matched_chart_script_path if slot_engine == "python" else None,
            existing_script_path=existing_script_path if slot_engine == "python" else None,
            include_svg25d_guide=(slot_engine == "svg25d"),
        )

        supports_vision = True
        model_id_label = ""
        if profile is not None and artist_executor is None:
            try:
                tmp_route = resolve_figure_artist_route(profile, role.artist_id, builtin_path=app_paths.builtin_provider_config)
                supports_vision = _route_supports_vision_image(tmp_route)
                model_id_label = tmp_route.provider.model_id
            except Exception:
                supports_vision = True

        def _make_prompt(repair_fb: str = "") -> str:
            if slot_engine == "tikz":
                return build_mechanism_tikz_prompt(
                    topic=topic,
                    section=section,
                    caption=caption or topic,
                    context_text=eff_context,
                    width_mm=eff_width,
                    color_ctx=color_ctx,
                    supports_vision=supports_vision,
                    repair_feedback=repair_fb,
                    lang=ws_lang,
                )
            if slot_engine == "svg25d":
                return build_mechanism_svg25d_prompt(
                    topic=topic,
                    section=section,
                    caption=caption or topic,
                    context_text=eff_context,
                    width_mm=eff_width,
                    color_ctx=color_ctx,
                    has_svg25d_guide=staged_flags["has_svg25d_guide"],
                    has_iso_kit=staged_flags.get("has_iso_kit", False),
                    supports_vision=supports_vision,
                    repair_feedback=repair_fb,
                    lang=ws_lang,
                )
            return build_mechanism_python_prompt(
                topic=topic,
                section=section,
                caption=caption or topic,
                context_text=eff_context,
                width_mm=eff_width,
                color_ctx=color_ctx,
                has_chart_template_ref=staged_flags["has_chart_template_ref"],
                matched_chart_recipe=matched_chart_recipe,
                supports_vision=supports_vision,
                repair_feedback=repair_fb,
                lang=ws_lang,
            )

        out_pdf = s_adir / "picture.pdf"
        out_png = s_adir / "picture.png"
        out_html = s_adir / "picture.html"
        out_scene = s_adir / "figure.scene.json"

        last_err = ""
        best_geom: dict[str, Any] = {}
        best_dom: dict[str, Any] = {}
        ast_issues: list[dict[str, Any]] = []
        scene_obj: dict[str, Any] | None = None
        stray_nums: list[str] = []
        out_kind = slot_engine
        session_id = ""

        if artist_executor is not None:
            repair_feedback = ""
            for _attempt in range(max_repair_rounds + 1):
                prompt = _make_prompt(repair_fb=repair_feedback)
                try:
                    raw = artist_executor(role, prompt, s_adir)
                    if slot_engine == "python" and not (raw.strip().startswith("{") or "<html" in raw.lower() or "<svg" in raw.lower()):
                        code = _strip_code_fence(raw)
                        (s_adir / "plot.py").write_text(code, encoding="utf-8")
                        ok_run, err_run = _run_python_plot_file(
                            s_adir / "plot.py",
                            out_pdf=out_pdf,
                            out_png=out_png,
                            color_ctx=color_ctx,
                            work_dir=ws.work_dir,
                        )
                        if not ok_run or not out_pdf.is_file():
                            last_err = err_run or "Python mechanism script failed"
                            repair_feedback = last_err
                            continue
                        out_kind = "python"
                    else:
                        out_kind, payload = _parse_artist_output(raw, f"{fig_id}:{role.artist_id}")
                        if out_kind == "scene":
                            scene_obj = payload
                            exp = export_scene_to_pdf(
                                scene_obj,
                                out_pdf,
                                title=topic,
                                width_mm=eff_width,
                                palette_id=color_ctx.palette_id,
                                custom_colors=list(color_ctx.raw_colors),
                                alpha_pct=color_ctx.alpha_pct,
                                cmap_id=color_ctx.cmap_id,
                                custom_cmap_stops=list(color_ctx.cmap_stops),
                                config_dir=color_ctx.config_dir,
                                save_scene_path=out_scene,
                                save_html_path=out_html,
                                dpi=220,
                            )
                        else:
                            out_html.write_text(str(payload), encoding="utf-8")
                            out_scene.unlink(missing_ok=True)
                            if slot_engine == "svg25d":
                                out_kind = "svg25d"
                            exp = export_html_to_pdf(
                                out_html,
                                out_pdf,
                                width_mm=eff_width,
                                height_mm=None,
                                palette=color_ctx.palette_id,
                                custom_colors=list(color_ctx.raw_colors),
                                alpha_pct=color_ctx.alpha_pct,
                                cmap_id=color_ctx.cmap_id,
                                custom_cmap_stops=list(color_ctx.cmap_stops),
                                config_dir=color_ctx.config_dir,
                                out_png=out_png,
                                dpi=220,
                                preserve_html_height=True,
                                run_dom_audit=(slot_engine == "svg25d"),
                            )
                        if not exp.ok or not out_pdf.is_file():
                            last_err = exp.error or "PDF export failed"
                            repair_feedback = f"Export error: {last_err}"
                            continue
                        best_dom = dict(exp.dom_audit or {})
                        if slot_engine == "svg25d":
                            iso_issues = load_matching_iso_audit(out_html)
                            if iso_issues:
                                best_dom["issues"] = list(best_dom.get("issues") or []) + iso_issues
                                if any(i.get("severity", "major") != "info" for i in iso_issues):
                                    best_dom["ok"] = False
                    best_geom = check_pdf_geometry(out_pdf, expected_width_mm=eff_width)
                    if ws_lang.startswith("en"):
                        cjk_hits = scan_pdf_cjk_leakage(out_pdf)
                        if cjk_hits:
                            geom_issues = list(best_geom.get("issues") or [])
                            geom_issues.insert(
                                0,
                                {
                                    "code": "cjk_in_en_figure",
                                    "severity": "blocker",
                                    "description": (
                                        f"English-contest mechanism figure contains Chinese characters: {', '.join(cjk_hits[:4])}. "
                                        "Replace ALL Chinese text with 100% academic English."
                                    ),
                                },
                            )
                            best_geom["issues"] = geom_issues
                    stray_nums = scan_pdf_stray_numbers(out_pdf, ref_texts) if ref_texts else []
                    blocking = [i for i in (best_geom.get("issues") or []) if i.get("severity", "major") != "info"]
                    if not blocking:
                        last_err = ""
                        break
                    repair_feedback = "; ".join(f"[{i.get('code')}] {i.get('description')}" for i in blocking[:5])
                except Exception as exc:
                    last_err = str(exc)
                    repair_feedback = f"Previous attempt error: {last_err}"
        else:
            if profile is None:
                raise ValueError("Missing ModelProfile for mechanism figure runner.")
            try:
                res = _run_persistent_artist_turn(
                    artist_id=role.artist_id,
                    prompt=_make_prompt(),
                    wdir=s_adir,
                    hdir=hdir,
                    ws=ws,
                    ref_texts=ref_texts,
                    width_mm=eff_width,
                    color_ctx=color_ctx,
                    render_engine=slot_engine,
                    kind="mechanism",
                    profile=profile,
                    app_paths=app_paths,
                    api_key=api_key,
                    topic=topic,
                    paper_excerpt=eff_context[:2400],
                    min_drawings=20 if slot_engine == "svg25d" else None,
                    max_repair_rounds=max_repair_rounds,
                    cancel_event=cancel_event,
                )
                out_kind = str(res["kind"])
                scene_obj = res["scene"]
                best_geom = res["geom"]
                best_dom = res["dom_audit"]
                ast_issues = res["ast_issues"]
                stray_nums = res["stray_numbers"]
                session_id = str(res["session_id"])
                model_id_label = str(res["model_id"] or model_id_label)
                last_err = str(res["error"])
            except Exception as exc:
                last_err = str(exc)

        elapsed = round(time.monotonic() - t0, 1)
        if not out_pdf.is_file():
            _append_run_ledger(sroot, [utc_now_iso(), "draw:mechanism", role.artist_id, model_id_label, -1, False, elapsed, last_err])
            return {
                "artist_id": role.artist_id,
                "artist_title": role.title,
                "emphasis": role.emphasis,
                "ok": False,
                "error": last_err or "Failed to render mechanism candidate.",
                "score": -1.0,
                "mechanical_passed": False,
                "min_font_pt": 0.0,
                "drawing_count": 0,
                "model_id": model_id_label,
                "render_engine": out_kind,
                "pdf_path": "",
                "png_path": "",
                "html_path": "",
                "scene_path": "",
                "notes": [last_err] if last_err else [],
            }

        score, notes = _score_candidate(
            best_geom,
            best_dom,
            stray_nums,
            ast_issues=ast_issues,
            scene_node_count=len((scene_obj or {}).get("nodes") or []),
            is_html_art=(out_kind in ("html", "svg25d")),
            is_python_plot=(out_kind == "python"),
        )
        state_num = _save_artist_state_snapshot(s_adir, mode="draw:mechanism", score=score, note=role.title)
        _sync_artist_outputs_to_candidates(s_adir, c_adir, color_ctx=color_ctx)

        all_issues = list(best_geom.get("issues") or []) + list(best_dom.get("issues") or []) + list(ast_issues)
        mech_ok = not any(i.get("severity", "major") != "info" for i in all_issues)
        cand_info = {
            "artist_id": role.artist_id,
            "artist_title": role.title,
            "emphasis": role.emphasis,
            "ok": True,
            "error": "",
            "score": score,
            "mechanical_passed": mech_ok,
            "min_font_pt": float(best_geom.get("min_font_pt") or 0.0),
            "drawing_count": int(best_geom.get("drawing_count") or 0),
            "width_mm": float(best_geom.get("width_mm") or eff_width),
            "height_mm": float(best_geom.get("height_mm") or 0.0),
            "model_id": model_id_label,
            "template_id": str((matched_chart_recipe or {}).get("id") or ""),
            "render_engine": out_kind,
            "state_num": state_num,
            "session_id": session_id,
            "issues": all_issues,
            "stray_numbers": stray_nums,
            "notes": notes,
            "pdf_path": (c_adir / "figure.pdf").relative_to(ws.root).as_posix(),
            "png_path": (c_adir / "figure.png").relative_to(ws.root).as_posix() if (c_adir / "figure.png").is_file() else "",
            "html_path": (c_adir / "figure.html").relative_to(ws.root).as_posix() if (c_adir / "figure.html").is_file() else "",
            "scene_path": (c_adir / "figure.scene.json").relative_to(ws.root).as_posix() if (c_adir / "figure.scene.json").is_file() else "",
            "generated_at": utc_now_iso(),
        }
        atomic_write_json(s_adir / "meta.json", cand_info)
        atomic_write_json(c_adir / "candidate.json", cand_info)
        _append_run_ledger(sroot, [utc_now_iso(), "draw:mechanism", role.artist_id, model_id_label, score, mech_ok, elapsed, "; ".join(notes)])
        return cand_info

    def _run_one_staggered(idx: int, role: ArtistRoleSpec) -> dict[str, Any]:
        if artist_executor is None and idx > 0 and len(active_roles) > 1:
            delay = min(4.0, 2.0 * idx)
            if cancel_event is not None:
                cancel_event.wait(delay)
            else:
                time.sleep(delay)
        return _run_one(idx, role)

    results: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=min(2, max(1, len(active_roles)))) as pool:
        futs = [pool.submit(_run_one_staggered, idx, role) for idx, role in enumerate(active_roles)]
        for fut in as_completed(futs):
            results.append(fut.result())

    if artist_executor is None and len([r for r in results if r.get("ok")]) >= 2 and resolve_vision_config(app_paths, ws=ws) is not None:
        ok_res = [r for r in results if r.get("ok")]

        def _score_vis(cand: dict[str, Any]) -> tuple[str, dict[str, Any]]:
            p_png = sroot / str(cand["artist_id"]) / "picture.png"
            v = score_figure_candidate_with_vision(
                p_png,
                topic=topic,
                kind="mechanism",
                render_engine=str(cand.get("render_engine") or "python"),
                paper_excerpt=eff_context[:1800],
                app_paths=app_paths,
                ws=ws,
            )
            return str(cand["artist_id"]), v

        with ThreadPoolExecutor(max_workers=2) as vpool:
            vis_map = dict(vpool.map(_score_vis, ok_res))
        for cand in ok_res:
            vr = vis_map.get(str(cand["artist_id"])) or {}
            if vr.get("available"):
                mech_sc = float(cand.get("score") or 0.0)
                vis_sc = float(vr.get("visual_score") or 0.0)
                cand["mechanical_score"] = mech_sc
                cand["visual_score"] = vis_sc
                cand["vision_passed"] = bool(vr.get("passed"))
                cand["score"] = round(0.55 * min(110.0, mech_sc) + 0.45 * vis_sc, 2)
                if vr.get("hard_defects"):
                    cand["notes"] = list(cand.get("notes") or []) + [f"视觉硬伤: {d}" for d in vr["hard_defects"][:2]]
                    cand["mechanical_passed"] = False
                elif vr.get("notes"):
                    cand["notes"] = list(cand.get("notes") or []) + [f"视觉评语: {vr['notes'][0]}"]
                atomic_write_json(sroot / str(cand["artist_id"]) / "meta.json", cand)
                atomic_write_json(croot / str(cand["artist_id"]) / "candidate.json", cand)

    merged_results = sorted(results, key=lambda r: str(r.get("artist_id") or ""))
    valid_all = [r for r in merged_results if r.get("ok")]
    usable = [r for r in valid_all if r.get("mechanical_passed") or float(r.get("score") or 0.0) >= 35.0]
    if usable and len(usable) < len(valid_all):
        usable_ids = {r["artist_id"] for r in usable}
        for r in merged_results:
            if r.get("ok") and r["artist_id"] not in usable_ids:
                r["ok"] = False
                r["rejected_broken"] = True
                r["error"] = r.get("error") or "质检未通过（存在裁剪/重叠或严重版式缺陷，已自动过滤）"
                c_broken = croot / str(r["artist_id"])
                if c_broken.is_dir():
                    shutil.rmtree(c_broken, ignore_errors=True)
    valid = usable or valid_all

    if not valid:
        studio_state = {
            "schema_version": 2,
            "fig_id": fig_id,
            "kind": "mechanism",
            "topic": topic,
            "section": section,
            "caption": caption or topic,
            "palette_id": color_ctx.palette_id,
            "cmap_id": color_ctx.cmap_id,
            "color_ctx": color_ctx.to_dict(),
            "width_mm": eff_width,
            "reference_template_id": ref_id,
            "selected_candidate": "",
            "candidates": merged_results,
            "updated_at": utc_now_iso(),
        }
        _save_studio_and_manifest(ws, fig_id, studio_state)
        return {"ok": False, "fig_id": fig_id, "error": "机理图画手未能生成有效矢量图件。", "candidates": merged_results}

    def _aid_tie_order(cand: dict[str, Any]) -> int:
        m = re.search(r"(\d+)$", str(cand.get("artist_id") or ""))
        return -int(m.group(1)) if m else -99

    winner = max(valid, key=lambda r: (1 if r["mechanical_passed"] else 0, float(r.get("score") or 0.0), _aid_tie_order(r)))
    sheet_path = _compose_contact_sheet(
        [(r["artist_id"], r.get("artist_title") or r["artist_id"], sroot / r["artist_id"] / "picture.png") for r in valid],
        sroot / "shown" / "sheet.png",
    )

    studio_state = {
        "schema_version": 2,
        "fig_id": fig_id,
        "kind": "mechanism",
        "topic": topic,
        "section": section,
        "caption": caption or topic,
        "palette_id": color_ctx.palette_id,
        "cmap_id": color_ctx.cmap_id,
        "color_ctx": color_ctx.to_dict(),
        "width_mm": eff_width,
        "reference_template_id": ref_id,
        "selected_candidate": winner["artist_id"],
        "candidates": merged_results,
        "sheet_path": sheet_path.relative_to(ws.root).as_posix() if sheet_path else "",
        "updated_at": utc_now_iso(),
    }
    _save_studio_and_manifest(ws, fig_id, studio_state)

    installed = _install_candidate_into_figures(
        ws,
        fig_id=fig_id,
        artist_dir=sroot / winner["artist_id"],
        cand_meta=winner,
        all_candidates=valid,
        caption=caption or topic,
        title=topic,
        color_ctx=color_ctx,
        width_mm=eff_width,
        reference_template_id=str(winner.get("template_id") or ref_id),
        kind="mechanism",
        create_snapshot=False,
    )
    return {
        "ok": True,
        "fig_id": fig_id,
        "kind": "mechanism",
        "selected_candidate": winner["artist_id"],
        "selected_title": winner["artist_title"],
        "reference_template_id": ref_id,
        "palette_id": color_ctx.palette_id,
        "cmap_id": color_ctx.cmap_id,
        "candidates": merged_results,
        "check": installed["check"],
    }


def run_parallel_artists(
    ws: WorkspacePaths,
    *,
    app_paths: AppPaths,
    fig_id: str,
    topic: str,
    section: str = "model_formulation",
    caption: str = "",
    context_text: str = "",
    palette_id: str | None = None,
    custom_colors: Sequence[str] | None = None,
    alpha_pct: float | None = None,
    cmap_id: str | None = None,
    custom_cmap_stops: Sequence[str] | None = None,
    width_mm: float | None = None,
    reference_template_id: str | None = None,
    kind: str = "mechanism",
    render_engine: str = "auto",
    artist_count: int | None = None,
    existing_script_path: Path | None = None,
    profile: ModelProfile | None = None,
    api_key: str = "",
    artist_executor: Callable[[ArtistRoleSpec, str, Path], str] | None = None,
    cancel_event: threading.Event | None = None,
    max_repair_rounds: int = 2,
    **_unused: Any,
) -> dict[str, Any]:
    """Compatibility entry point delegating strictly to dual-vector mechanism drafting."""
    eff_kind = str(kind or "mechanism").strip().lower()
    if eff_kind != "mechanism":
        return {
            "ok": False,
            "fig_id": fig_id,
            "error": (
                f"mcp_paperdraw_parallel 仅用于物理/几何机理图 (kind='mechanism')；"
                f"总路线图/流程图请直接改写预取 HTML 模板并调用 mcp_render_html_figure，数据图请直接编写 Matplotlib 脚本。"
            ),
        }
    return run_mechanism_parallel(
        ws,
        app_paths=app_paths,
        fig_id=fig_id,
        topic=topic,
        section=section,
        caption=caption,
        context_text=context_text,
        palette_id=palette_id,
        custom_colors=custom_colors,
        alpha_pct=alpha_pct,
        cmap_id=cmap_id,
        custom_cmap_stops=custom_cmap_stops,
        width_mm=width_mm,
        reference_template_id=reference_template_id,
        render_engine=render_engine,
        artist_count=artist_count,
        existing_script_path=existing_script_path,
        profile=profile,
        api_key=api_key,
        artist_executor=artist_executor,
        cancel_event=cancel_event,
        max_repair_rounds=max_repair_rounds,
    )
