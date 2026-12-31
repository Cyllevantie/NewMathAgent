"""Dedicated dual-vector physical/geometric mechanism figure engine (Python Matplotlib + XeLaTeX/TikZ)."""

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
from core.figures.checker import (
    contest_page_width,
    scan_pdf_stray_numbers,
    scan_script_for_hardcoded_arrays,
)
from core.figures.color_context import EffectiveColorContext, resolve_effective_color_context
from core.figures.figure_history import (
    _FIG_ID_RE,
    _FIGURES_MODULE_DIR,
    _append_run_ledger,
    _compose_contact_sheet,
    _gather_paper_context,
    _install_candidate_into_figures,
    _load_studio_state,
    _load_workspace_reference_texts,
    _parse_artist_output,
    _resolve_figure_python_script,
    _run_python_plot_file,
    _save_artist_state_snapshot,
    _save_studio_and_manifest,
    _score_candidate,
    _strip_code_fence,
    _sync_artist_outputs_to_candidates,
    candidates_root,
    studio_root,
)
from core.figures.figure_match import (
    get_chart_by_id,
    is_standalone_chart_script,
    load_templates,
    rank_chart_catalog,
)
from core.figures.html_export import check_pdf_geometry, export_html_to_pdf
from core.figures.palette_engine import render_icons_catalog_markdown
from core.figures.plan_contract import _extract_recipe_code_for_bundle, lookup_planned_template_id
from core.figures.scene_renderer import export_scene_to_pdf
from core.figures.studio_prompts import (
    PRINTPAGE_SCRIPT,
    PRINTPLOT_SCRIPT,
    PRINTTIKZ_SCRIPT,
    ArtistRoleSpec,
    build_mechanism_python_prompt,
    build_mechanism_tikz_prompt,
)
from core.figures.template_ast import build_flow_template_skeleton
from core.figures.tikz_engine import export_tikz_to_pdf, find_xelatex
from core.figures.vision_client import (
    resolve_vision_config,
    review_image_with_vision,
    score_figure_candidate_with_vision,
)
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


def _model_id_supports_vision(model_id: str) -> bool:
    mid = str(model_id or "").strip().lower()
    if not mid:
        return True
    if any(tok in mid for tok in ("-vl", "vl-", "vision", "pixtral", "4o", "claude", "gemini", "gpt-5", "gpt-4.1")):
        return True
    if any(hint in mid for hint in _TEXT_ONLY_MODEL_HINTS):
        return False
    return True


def _model_id_has_strong_vision(model_id: str) -> bool:
    if not _model_id_supports_vision(model_id):
        return False
    mid = str(model_id or "").strip().lower()
    if any(hint in mid for hint in _WEAK_VISION_MODEL_HINTS):
        return False
    return True


def _route_supports_vision_image(route: Any) -> bool:
    caps = getattr(route, "capabilities", None)
    if caps is not None and not bool(getattr(caps, "supports_image", True)):
        return False
    prov = getattr(route, "provider", None)
    return _model_id_supports_vision(str(getattr(prov, "model_id", "") or ""))


def _route_has_strong_vision(route: Any) -> bool:
    if not _route_supports_vision_image(route):
        return False
    prov = getattr(route, "provider", None)
    return _model_id_has_strong_vision(str(getattr(prov, "model_id", "") or ""))


def _resolve_artist_route_and_key(
    profile: ModelProfile,
    app_paths: AppPaths,
    artist_id: str,
    api_key: str,
    runner: ZCodeRunner,
    ws: WorkspacePaths | None = None,
) -> tuple[Any, str]:
    eff_slot = artist_id if re.fullmatch(r"artist_[1-4]", str(artist_id or "")) else "artist_1"
    route = resolve_figure_artist_route(
        profile,
        eff_slot,
        engine_mode=runner.engine_mode,
        builtin_path=app_paths.builtin_provider_config,
    )
    resolved_key = resolve_route_credential(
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


def _stage_sandbox_files(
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
        "width_mm": width_mm,
        "palette_id": color_ctx.palette_id,
        "custom_colors": list(color_ctx.raw_colors),
        "alpha_pct": color_ctx.alpha_pct,
        "cmap_id": color_ctx.cmap_id,
        "custom_cmap_stops": list(color_ctx.cmap_stops),
        "config_dir": str(color_ctx.config_dir.resolve()) if color_ctx.config_dir else "",
        "work_dir": str(ws.work_dir.resolve()),
        "repo_root": str(_FIGURES_MODULE_DIR.parents[1].resolve()),
        "max_aspect_ratio": 1.15 if kind == "experiment" else 1.08,
        "min_drawings": 16,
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


def _run_persistent_artist_turn(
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
    min_drawings: int | None = None,
    max_blank_bottom: float | None = None,
    max_repair_rounds: int = 2,
    resume_session_id: str = "",
    cancel_event: threading.Event | None = None,
) -> dict[str, Any]:
    """Run or resume a persistent ZCode artist session with mechanical X-Ray audit & blind-artist vision assist."""
    runner = ZCodeRunner(app_paths=app_paths)
    route, resolved_key = _resolve_artist_route_and_key(profile, app_paths, artist_id, api_key, runner, ws=ws)
    hdir.mkdir(parents=True, exist_ok=True)
    extra_env = color_ctx.to_env_dict()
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
        )
    if getattr(turn, "cancelled", False):
        raise RuntimeError("绘图任务已取消。")

    session_id = str(turn.session_id or resume_session_id or "").strip()
    last_err = ""
    best_geom: dict[str, Any] = {}
    best_dom: dict[str, Any] = {}
    ast_issues: list[dict[str, Any]] = []
    stray_nums: list[str] = []
    out_kind = render_engine if render_engine in ("python", "tikz") else "html"
    scene_obj: dict[str, Any] | None = None
    vision_assisted = False

    pic_html = wdir / "picture.html"
    plot_py = wdir / "plot.py"
    diag_tex = wdir / "diagram.tex"
    pic_pdf = wdir / "picture.pdf"
    pic_png = wdir / "picture.png"
    out_scene = wdir / "figure.scene.json"
    backup_dir = wdir / ".best_backup"
    best_snapshot_rank: tuple[int, float] | None = None
    best_snapshot_meta: dict[str, Any] | None = None
    _BACKUP_FILES = ("picture.html", "plot.py", "diagram.tex", "picture.pdf", "picture.png", "picture.svg", "plan.md", "caption.tex")

    def _save_best_backup(rank: tuple[int, float], meta: dict[str, Any]) -> None:
        nonlocal best_snapshot_rank, best_snapshot_meta
        if best_snapshot_rank is not None and rank <= best_snapshot_rank:
            return
        best_snapshot_rank = rank
        best_snapshot_meta = meta
        backup_dir.mkdir(parents=True, exist_ok=True)
        for fn in _BACKUP_FILES:
            src_f = wdir / fn
            if src_f.is_file():
                shutil.copy2(src_f, backup_dir / fn)

    def _restore_best_backup() -> None:
        if not backup_dir.is_dir():
            return
        for fn in _BACKUP_FILES:
            bk_f = backup_dir / fn
            if bk_f.is_file():
                shutil.copy2(bk_f, wdir / fn)

    def _cleanup_best_backup() -> None:
        if backup_dir.is_dir():
            shutil.rmtree(backup_dir, ignore_errors=True)

    for repair_round in range(max_repair_rounds + 1):
        if render_engine == "python":
            if not plot_py.is_file() and turn.response_text.strip():
                code = _strip_code_fence(turn.response_text)
                if "import " in code and ("matplotlib" in code or "figkit" in code or "plot_utils" in code):
                    plot_py.write_text(code, encoding="utf-8")
        elif render_engine == "tikz":
            if not diag_tex.is_file() and turn.response_text.strip():
                code = _strip_code_fence(turn.response_text)
                if r"\begin{tikzpicture}" in code or r"\documentclass" in code:
                    diag_tex.write_text(code, encoding="utf-8")
        else:
            if not pic_html.is_file() and turn.response_text.strip():
                try:
                    parsed_kind, payload = _parse_artist_output(turn.response_text, artist_id)
                    if parsed_kind == "html":
                        pic_html.write_text(str(payload), encoding="utf-8")
                        out_kind = "html"
                    else:
                        out_kind = "scene"
                        scene_obj = payload
                        exp = export_scene_to_pdf(
                            scene_obj,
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
                            best_geom = check_pdf_geometry(pic_pdf, expected_width_mm=width_mm)
                            stray_nums = scan_pdf_stray_numbers(pic_pdf, ref_texts) if ref_texts else []
                            return {
                                "kind": "scene",
                                "scene": scene_obj,
                                "geom": best_geom,
                                "dom_audit": {},
                                "ast_issues": [],
                                "stray_numbers": stray_nums,
                                "session_id": session_id,
                                "model_id": route.provider.model_id,
                                "error": "",
                            }
                except Exception as exc:
                    last_err = str(exc)

        repair_reasons: list[str] = []
        if render_engine == "tikz" and diag_tex.is_file():
            out_kind = "tikz"
            tk_res = export_tikz_to_pdf(
                diag_tex,
                pic_pdf,
                width_mm=width_mm,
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
                best_geom = check_pdf_geometry(pic_pdf, expected_width_mm=width_mm)
                stray_nums = scan_pdf_stray_numbers(pic_pdf, ref_texts) if ref_texts else []
                for b in [i for i in (best_geom.get("issues") or []) if i.get("severity", "major") != "info"][:5]:
                    repair_reasons.append(f"- [{b.get('code')}] {b.get('description')}")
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
                _run_python_plot_file(plot_py, out_pdf=pic_pdf, out_png=pic_png, color_ctx=color_ctx, work_dir=ws.work_dir)
                if need_run
                else (True, "")
            )
            if ok_run and pic_pdf.is_file():
                best_geom = check_pdf_geometry(pic_pdf, expected_width_mm=width_mm)
                ast_issues = [] if kind == "mechanism" else scan_script_for_hardcoded_arrays(plot_py)
                stray_nums = scan_pdf_stray_numbers(pic_pdf, ref_texts) if ref_texts else []
                for b in [i for i in (best_geom.get("issues") or []) if i.get("severity", "major") != "info"][:5]:
                    repair_reasons.append(f"- [{b.get('code')}] {b.get('description')}")
                for a in ast_issues[:4]:
                    repair_reasons.append(f"- [{a.get('code')}] {a.get('description')}")
            else:
                repair_reasons.append(f"- [script_error] {run_err}")
        elif pic_html.is_file():
            out_kind = "html"
            exp = export_html_to_pdf(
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
                best_geom = check_pdf_geometry(pic_pdf, expected_width_mm=width_mm)
                best_dom = exp.dom_audit or {}
                stray_nums = scan_pdf_stray_numbers(pic_pdf, ref_texts) if ref_texts else []
                combined = list(best_geom.get("issues") or []) + list(best_dom.get("issues") or [])
                for b in [i for i in combined if i.get("severity", "major") != "info"][:6]:
                    repair_reasons.append(f"- [{b.get('code')}] {b.get('description')}")
                min_draw = int(min_drawings) if min_drawings is not None else 16
                max_blank = float(max_blank_bottom) if max_blank_bottom is not None else 0.22
                drawings = int(best_geom.get("drawing_count") or 0)
                if drawings < min_draw:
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

        if pic_pdf.is_file() and best_geom:
            cur_score, _ = _score_candidate(
                best_geom,
                best_dom,
                stray_nums,
                ast_issues=ast_issues,
                is_html_art=(out_kind == "html"),
                is_python_plot=(out_kind == "python"),
            )
            cur_blocking = len([i for i in (list(best_geom.get("issues") or []) + list(best_dom.get("issues") or []) + list(ast_issues)) if i.get("severity", "major") != "info"])
            _save_best_backup(
                (-cur_blocking, cur_score),
                {
                    "kind": out_kind,
                    "geom": best_geom,
                    "dom_audit": best_dom,
                    "ast_issues": list(ast_issues),
                    "stray_numbers": list(stray_nums),
                },
            )

        v_cfg = resolve_vision_config(app_paths, ws=ws)
        need_visual_audit = not _route_has_strong_vision(route)
        if (
            not repair_reasons
            and not vision_assisted
            and need_visual_audit
            and pic_png.is_file()
            and repair_round < max_repair_rounds
            and v_cfg is not None
            and _model_id_supports_vision(v_cfg.model_id)
        ):
            vision_assisted = True
            v_code, v_issues = review_image_with_vision(
                pic_png,
                {"fig_id": artist_id, "track": "matplotlib" if out_kind == "python" else ("tikz" if out_kind == "tikz" else "html_katex"), "width_mm": width_mm},
                mode="figure",
                app_paths=app_paths,
                ws=ws,
            )
            if v_code == 1:
                for vi in v_issues:
                    if str(vi.get("severity") or "major") != "info":
                        loc = f" @ {vi.get('location')}" if vi.get("location") else ""
                        hint = f" (Fix: {vi.get('fix_hint')})" if vi.get("fix_hint") else ""
                        repair_reasons.append(f"- [visual:{vi.get('code')}]{loc}: {vi.get('description')}{hint}")

        if not repair_reasons:
            _cleanup_best_backup()
            return {
                "kind": out_kind,
                "scene": scene_obj,
                "geom": best_geom,
                "dom_audit": best_dom,
                "ast_issues": ast_issues,
                "stray_numbers": stray_nums,
                "session_id": session_id,
                "model_id": route.provider.model_id,
                "error": "",
            }

        last_err = "\n".join(repair_reasons)
        if repair_round >= max_repair_rounds or not session_id:
            break
        if repair_round >= 1 and (time.monotonic() - session_start) > 1140.0:
            break

        cmd = (
            "python printtikz.py diagram.tex"
            if render_engine == "tikz"
            else ("python printplot.py plot.py" if render_engine == "python" else "python printpage.py picture.html")
        )
        delta = (
            "The draft did not yet pass our quality gate. Fix ALL issues below, run "
            f"`{cmd}` until STATUS: PASS, and confirm in <=3 lines:\n{last_err}\n"
            f"Keep print width {width_mm:.1f}mm, single page, readable text, zero overlaps/clipping."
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
            )
        except Exception as repair_exc:
            if cancel_event is not None and cancel_event.is_set():
                _cleanup_best_backup()
                raise RuntimeError("绘图任务已取消。") from repair_exc
            last_err = f"{last_err}\n- [repair_timeout] {repair_exc}"
            break
        if getattr(turn, "cancelled", False):
            _cleanup_best_backup()
            raise RuntimeError("绘图任务已取消。")

    if best_snapshot_meta is not None:
        cur_ok = pic_pdf.is_file() and bool(best_geom)
        cur_rank: tuple[int, float] | None = None
        if cur_ok:
            cur_score, _ = _score_candidate(
                best_geom,
                best_dom,
                stray_nums,
                ast_issues=ast_issues,
                is_html_art=(out_kind == "html"),
                is_python_plot=(out_kind == "python"),
            )
            cur_blocking = len([i for i in (list(best_geom.get("issues") or []) + list(best_dom.get("issues") or []) + list(ast_issues)) if i.get("severity", "major") != "info"])
            cur_rank = (-cur_blocking, cur_score)
        if not cur_ok or (best_snapshot_rank is not None and (cur_rank is None or best_snapshot_rank > cur_rank)):
            _restore_best_backup()
            out_kind = str(best_snapshot_meta["kind"])
            best_geom = best_snapshot_meta["geom"]
            best_dom = best_snapshot_meta["dom_audit"]
            ast_issues = best_snapshot_meta["ast_issues"]
            stray_nums = best_snapshot_meta["stray_numbers"]
    _cleanup_best_backup()

    return {
        "kind": out_kind,
        "scene": scene_obj,
        "geom": best_geom,
        "dom_audit": best_dom,
        "ast_issues": ast_issues,
        "stray_numbers": stray_nums,
        "session_id": session_id,
        "model_id": route.provider.model_id,
        "error": last_err,
    }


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
    req_eng = str(render_engine or "auto").strip().lower()
    r_py = ArtistRoleSpec(
        "artist_1",
        "Python 物理机理精绘",
        "mechanism_python",
        "Draw a publication-grade vector physical/geometric mechanism schematic using standalone Matplotlib (multi-layer geometry, cutaway/cross-section, vivid inward/outward flux arrows, clean whitespace+leader labels with zero white-box cutouts, NO bottom equation wall).",
    )
    r_tikz = ArtistRoleSpec(
        "artist_2",
        "XeLaTeX / TikZ 矢量机理图",
        "mechanism_tikz",
        "Draw a razor-sharp XeLaTeX/TikZ vector mechanism schematic fusing multi-layer physical geometry, vivid flux arrows, crisp sans/Hei annotations, and inline TeX math (NO bulky bottom formula-wall box).",
    )
    role_engines: dict[str, str] = {}
    if req_eng == "python" or (req_eng == "auto" and not has_xelatex) or (req_eng == "auto" and artist_count == 1):
        role_engines[r_py.artist_id] = "python"
        active_roles = [r_py]
    elif req_eng == "tikz":
        r_tikz_only = ArtistRoleSpec("artist_1", r_tikz.title, r_tikz.emphasis, r_tikz.guidance)
        role_engines[r_tikz_only.artist_id] = "tikz"
        active_roles = [r_tikz_only]
    else:
        role_engines[r_py.artist_id] = "python"
        role_engines[r_tikz.artist_id] = "tikz"
        active_roles = [r_py, r_tikz]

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
                                run_dom_audit=False,
                            )
                        if not exp.ok or not out_pdf.is_file():
                            last_err = exp.error or "PDF export failed"
                            repair_feedback = f"Export error: {last_err}"
                            continue
                        best_dom = exp.dom_audit or {}
                    best_geom = check_pdf_geometry(out_pdf, expected_width_mm=eff_width)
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
            is_html_art=(out_kind == "html"),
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
