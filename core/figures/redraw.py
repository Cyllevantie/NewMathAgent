"""Preview and adopt one figure with a source-bound render receipt and separate review results."""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import threading
import time
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, Callable, Sequence
from urllib.parse import urlencode

import pymupdf

from core.runner.runtime_config import runtime_python
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile
from core.figures.checker import FigureCheckResult, contest_page_width, inspect_figure, update_figure_registry
from core.figures.custody import SandboxRedrawHandle, adopt_sandbox_figure, start_figure_sandbox
from core.figures.figure_match import load_templates
from core.figures.html_export import export_html_to_pdf
from core.figures.vision_client import make_vision_callback
from core.figures.vision_ledger import sha256_file
from core.orchestrator.errors import UnitCancelledError
from core.patch.versions import VersionStore
from core.runner.profile_router import resolve_unit_route
from core.runner.provider_credentials import resolve_route_credential
from core.runner.subprocess_utils import run_cancellable_subprocess
from core.runner.zcode_runner import TEXT_ONLY_DISALLOWED_TOOLS, ZCodeRunner
from core.workspace.paths import WorkspacePaths
from lib.utils.env_file import sanitized_subprocess_env


def _digest(path: Path | None) -> str:
    return sha256_file(path) if path and path.is_file() else ""


def _plot_structure(code: str) -> str:
    """Compare calculations, data references and output locations while allowing presentation edits."""
    labels = {"set_title": 0, "set_xlabel": 0, "set_ylabel": 0, "set_zlabel": 0, "suptitle": 0,
              "annotate": 0, "text": 2, "insert_text": 1, "title": 0, "xlabel": 0, "ylabel": 0}
    styles = {"fontsize", "fontweight", "color", "label", "linewidth", "linestyle", "marker", "loc",
              "markersize", "alpha", "size", "rotation", "ha", "va", "fontstyle", "zorder"}
    tree = ast.parse(code)
    for call in ast.walk(tree):
        if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Attribute):
            continue
        pos = labels.get(call.func.attr, -1)
        if 0 <= pos < len(call.args) and isinstance(call.args[pos], ast.Constant):
            call.args[pos] = ast.Constant(value="label")
        for kw in call.keywords:
            if kw.arg in styles and isinstance(kw.value, ast.Constant):
                kw.value = ast.Constant(value="style")
    return ast.dump(tree)


def _strip_code_fence(raw: str) -> str:
    """Strip a wrapping Markdown code fence without truncating trailing code or breaking nested fences."""
    text = str(raw or "").strip()
    if not text:
        return ""
    lines = text.splitlines()
    if len(lines) == 1:
        inline_match = re.match(r"^(`{3,}|~{3,})(?:[A-Za-z0-9_+-]+\s+)?(.*?)\1$", text)
        return inline_match.group(2).strip() if inline_match else text
    open_match = re.match(r"^(`{3,}|~{3,})([^\n]*)$", lines[0].strip())
    if not open_match:
        return text
    fence_token = open_match.group(1)
    fence_char = fence_token[0]
    fence_len = len(fence_token)
    fence_line_re = re.compile(rf"^\s*{re.escape(fence_char)}{{{fence_len},}}")
    close_re = re.compile(rf"^\s*{re.escape(fence_char)}{{{fence_len},}}\s*$")
    if close_re.match(lines[-1]):
        return "\n".join(lines[1:-1]).strip()
    fence_indices = [idx for idx in range(1, len(lines)) if fence_line_re.match(lines[idx])]
    # An odd number of fence lines after the opener means the last matching closing line closes the outer block.
    # An even number means inner nested fences are balanced pairs with no outer closing fence.
    if fence_indices and len(fence_indices) % 2 == 1 and close_re.match(lines[fence_indices[-1]]):
        return "\n".join(lines[1 : fence_indices[-1]]).strip()
    return "\n".join(lines[1:]).strip()


def _edit_source(
    src: Path,
    instruction: str,
    profile: ModelProfile,
    app_paths: AppPaths,
    api_key: str,
    *,
    ws_env_file: Path | None = None,
    cancel_event: threading.Event | None = None,
    on_process_start: Callable[[int], None] | None = None,
    on_process_exit: Callable[[int], None] | None = None,
) -> None:
    """Request a single source revision without giving the model any file or execution tools."""
    if cancel_event is not None and cancel_event.is_set():
        raise UnitCancelledError("图件重绘已取消")
    if not api_key:
        raise ValueError("未配置 U4 模型，文字修改尚未应用。可清空文字要求，仅换模板或重绘脚本。")
    before = src.read_text(encoding="utf-8-sig")
    prompt = (
        "U4 single figure editing. Return ONLY the full revised source text, without fences or explanation. "
        "Keep the same data sources, output filenames, calculations and dependencies. "
        "Do not invent numbers. Change only visible presentation in response to this instruction. "
        "For Python, change only literal labels, styles and their scalar parameters. "
        "For HTML, preserve scripts and local assets. No tools.\n"
        f"Instruction: {instruction}\nSource file: {src.name}\n{before}"
    )
    runner = ZCodeRunner(app_paths=app_paths)
    route = resolve_unit_route(profile, "U4", engine_mode=runner.engine_mode,
                               builtin_path=app_paths.builtin_provider_config)
    api_key = resolve_route_credential(
        app_paths, profile, route.provider.api_type, route.provider.base_url,
        explicit_key=api_key, route_slot="U4", ws_env_file=ws_env_file,
    )
    if not api_key:
        raise ValueError("U4 的 API Key 未绑定到当前 provider endpoint。")
    with TemporaryDirectory(dir=src.parent, prefix="edit_") as tmp:
        turn = runner.run_turn(
            prompt=prompt, work_dir=Path(tmp) / "work", home_dir=Path(tmp) / "session",
            route=route, api_key=api_key, proxy=profile.proxy, timeout_s=120,
            disallowed_tools=TEXT_ONLY_DISALLOWED_TOOLS,
            cancel_event=cancel_event,
            on_process_start=on_process_start,
            on_process_exit=on_process_exit,
        )
    if getattr(turn, "cancelled", False) or (cancel_event is not None and cancel_event.is_set()):
        raise UnitCancelledError("图件重绘已取消")
    if turn.failed or turn.exit_code != 0:
        raise ValueError("U4 未能完成文字修改，请检查模型配置后重试。")
    text = _strip_code_fence(turn.response_text)
    if not text or text == before.strip():
        raise ValueError("U4 未返回改动后的源码，保留原图。")
    if src.suffix == ".py":
        if _plot_structure(text) != _plot_structure(before):
            raise ValueError("文字修改超出了已有标签与样式的范围，未执行绘图脚本。")
    elif re.findall(r"<script\b.*?</script>", text, re.I | re.S) != re.findall(r"<script\b.*?</script>", before, re.I | re.S):
        raise ValueError("文字修改涉及脚本，未生成预览。")
    src.write_text(text + "\n", encoding="utf-8")


def _render_python(
    ws: WorkspacePaths,
    handle: SandboxRedrawHandle,
    palette: str,
    instruction: str,
    *,
    custom_colors: Sequence[str] | None = None,
    alpha_pct: float = 0.0,
    cancel_event: threading.Event | None = None,
    on_process_start: Callable[[int], None] | None = None,
    on_process_exit: Callable[[int], None] | None = None,
) -> None:
    """Run with scratch outputs and local copies of the solver data and contract."""
    if cancel_event is not None and cancel_event.is_set():
        raise UnitCancelledError("图件重绘已取消")
    sdir = handle.sandbox_dir
    for name in ("results", "reports"):
        data = ws.work_dir / name
        if data.is_dir():
            shutil.copytree(data, sdir / name)
    (sdir / "figures").mkdir()
    env = sanitized_subprocess_env(
        extra={
            "PYTHONUTF8": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "MPLBACKEND": "Agg",
            "NMA_FIG_OUT_PDF": str(handle.sandbox_pdf),
            "NMA_FIG_OUT_PNG": str(handle.sandbox_png),
            "NMA_FIG_PALETTE": palette,
            "NMA_FIG_PALETTE_ALPHA": f"{float(alpha_pct):g}",
            "NMA_FIG_INSTRUCTION": instruction,
            "PYTHONPATH": os.pathsep.join([str(Path(__file__).resolve().parents[2]), os.environ.get("PYTHONPATH", "")]),
        }
    )
    cleaned_custom = [str(c).strip() for c in (custom_colors or ()) if str(c).strip()]
    if cleaned_custom:
        env["NMA_FIG_CUSTOM_COLORS"] = json.dumps(cleaned_custom)
    else:
        env.pop("NMA_FIG_CUSTOM_COLORS", None)
    returncode, stdout_text, stderr_text = run_cancellable_subprocess(
        [runtime_python(), str(handle.sandbox_src)],
        cwd=sdir,
        env=env,
        timeout_s=90.0,
        cancel_event=cancel_event,
        on_process_start=on_process_start,
        on_process_exit=on_process_exit,
        cancel_message="图件重绘已取消",
    )
    if returncode:
        raise ValueError((stderr_text or stdout_text or "绘图脚本执行失败")[-600:])
    nested_pdf = sdir / "figures" / handle.sandbox_pdf.name
    if not handle.sandbox_pdf.exists() and nested_pdf.is_file():
        shutil.copy2(nested_pdf, handle.sandbox_pdf)


def _pixels(pdf: Path) -> bytes:
    with pymupdf.open(pdf) as doc:
        return doc[0].get_pixmap(dpi=130).digest


def redraw_figure(
    ws: WorkspacePaths,
    app_paths: AppPaths,
    project_id: str,
    payload: dict[str, Any],
    profile: ModelProfile,
    api_key: str,
    *,
    cancel_event: threading.Event | None = None,
    on_process_start: Callable[[int], None] | None = None,
    on_process_exit: Callable[[int], None] | None = None,
) -> dict[str, Any]:
    """Render a new sandbox preview or adopt an unchanged preview with verified provenance."""
    fid = str(payload["fig_id"]).strip()
    if not re.fullmatch(r"[\w-]+", fid):
        raise ValueError("图件 ID 不合法。")
    registry = ws.figures_registry_json
    figures: Any = {}
    if registry.is_file():
        raw_reg = json.loads(registry.read_text(encoding="utf-8-sig"))
        figures = raw_reg.get("figures", {}) if isinstance(raw_reg, dict) else (raw_reg if isinstance(raw_reg, list) else {})
    if isinstance(figures, list):
        figures = {str(entry["fig_id"]): entry for entry in figures if isinstance(entry, dict) and entry.get("fig_id")}
    elif not isinstance(figures, dict):
        figures = {}
    rec = figures.get(fid, {})

    def artifact(name: str) -> Path:
        return ws.ensure_within_work(name.replace("\\", "/").removeprefix("work/"))

    orig_pdf = artifact(rec.get("pdf_path") or f"figures/{fid}.pdf")
    orig_src = artifact(rec["src_path"]) if rec.get("src_path") else next(
        (p for stem in (fid, f"gen_{fid}") for ext in (".html", ".py")
         if (p := ws.figures_dir / (stem + ext)).is_file()), None)
    width = float(rec.get("width_mm") or contest_page_width(ws))
    original = [_digest(orig_pdf), _digest(orig_src)]
    if payload.get("adopt"):
        sandbox = ws.ensure_within_dir(payload.get("sandbox_dir") or "", ws.sandbox_dir)
        receipt_path = sandbox / "preview.json"
        if sandbox.parent != ws.sandbox_dir.resolve() or not receipt_path.is_file():
            raise ValueError("请先生成有效的单图预览。")
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        if receipt["fig_id"] != fid or receipt["original"] != original:
            raise ValueError("原图或源码已变化，请重新预览。")
        src = ws.ensure_within_dir(receipt["source"], sandbox)
        pdf = sandbox / orig_pdf.name
        png = pdf.with_suffix(".png")
        if not all(p.is_file() for p in (src, pdf, png)) or receipt["hashes"] != [_digest(src), _digest(pdf), _digest(png)]:
            raise ValueError("预览文件已变化，请重新生成。")
        target_src = orig_src if orig_src and orig_src.suffix == src.suffix else ws.figures_dir / src.name
        handle = SandboxRedrawHandle(fid, sandbox, src, pdf, png, target_src, orig_pdf, orig_pdf.with_suffix(".png"))
        check = FigureCheckResult(**receipt["review"])
        manual = check.exit_code == 2 and bool(payload.get("manual_reviewed"))
        if not check.mechanical_passed or check.exit_code == 1 or (check.exit_code != 0 and not manual):
            raise ValueError("质检未通过或缺少人工复核，未采用新图。")
        caption = str(payload.get("caption") or rec.get("caption") or receipt["caption"]).strip()
        if not caption:
            raise ValueError("请填写图注后再采用。")

        def register() -> None:
            update_figure_registry(ws, check, pdf_path=orig_pdf, src_path=target_src, track=receipt["track"],
                                   caption=caption, template_id=receipt["template_id"],
                                   palette=receipt["palette"], manual_reviewed=manual)

        snap_paths = [
            p.relative_to(ws.work_dir).as_posix()
            for p in (orig_pdf, orig_pdf.with_suffix(".png"), target_src, ws.figures_registry_json)
            if p is not None and ws.work_dir.resolve() in p.resolve().parents
        ]
        patch_id = f"fig_{fid}_{int(time.time() * 1000)}"
        VersionStore(ws).create_snapshot(
            patch_id,
            snap_paths,
            label=f"使用模板「{receipt['template_id']}」重绘「{fid}」" if receipt.get("template_id") else f"重绘「{fid}」",
            metadata={
                "kind": "figure_redraw",
                "unit": "U4",
                "fig_id": fid,
                "source_file": orig_pdf.with_suffix(".png").relative_to(ws.work_dir).as_posix(),
                "before_tpl_id": str(rec.get("template_id") or ""),
                "before_palette": str(rec.get("palette") or ""),
                "after_tpl_id": str(receipt.get("template_id") or ""),
                "after_palette": str(receipt.get("palette") or ""),
                "before_caption": str(rec.get("caption") or ""),
                "after_caption": caption,
            },
        )
        from core.figures.figure_history import (
            _figure_state_lock,
            ensure_initial_history_snapshot,
            record_workbench_history_version,
        )

        with _figure_state_lock(ws, fid):
            try:
                ensure_initial_history_snapshot(ws, fid, app_paths=app_paths)
            except Exception:
                pass
            adopted = adopt_sandbox_figure(ws, handle, register=register)
            sandbox_scene = sandbox / f"{fid}.scene.json"
            if sandbox_scene.is_file():
                shutil.copy2(sandbox_scene, ws.figures_dir / f"{fid}.scene.json")
            try:
                record_workbench_history_version(
                    ws,
                    fid,
                    title=caption or fid,
                    palette_id=str(receipt.get("palette") or ""),
                    summary=f"模板重绘" if receipt.get("template_id") else "单图重绘",
                    app_paths=app_paths,
                )
            except Exception:
                pass
        return {"accepted": True, "adopted": adopted, "patch_id": patch_id}

    template = str(payload.get("template_id") or "").strip()
    palette = str(payload.get("palette") or rec.get("palette") or "blue").strip()
    custom_colors_raw = payload.get("custom_colors")
    custom_colors = [str(c) for c in custom_colors_raw] if isinstance(custom_colors_raw, list) and custom_colors_raw else None
    alpha_pct = float(payload.get("alpha_pct") or 0.0)
    instruction = str(payload.get("instruction") or "").strip()
    if not palette or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", palette):
        raise ValueError("请选择有效配色。")
    if template:
        desc = next((item for item in load_templates() if item["id"] == template), None)
        if not desc:
            raise ValueError("未找到所选图件模板。")
    elif not orig_src or not orig_src.is_file() or orig_src.suffix not in (".html", ".py"):
        raise ValueError("没有可重绘的 HTML 或 Python 源码，请先选择模板。")
    handle = start_figure_sandbox(ws, fig_id=fid, src_path=orig_src, pdf_path=orig_pdf)
    sandbox = handle.sandbox_dir
    if template:
        src = sandbox / f"{fid}.html"
        shutil.copy2(Path(__file__).parent / "html_templates" / f"{template}.html", src)
        tpl_scene_src = Path(__file__).parent / "scenes" / f"{template}.scene.json"
        if tpl_scene_src.is_file():
            shutil.copy2(tpl_scene_src, sandbox / f"{fid}.scene.json")
        handle = replace(handle, sandbox_src=src)
    else:
        src = handle.sandbox_src
    assert src is not None
    if instruction:
        _edit_source(
            src,
            instruction,
            profile,
            app_paths,
            api_key,
            ws_env_file=ws.env_file,
            cancel_event=cancel_event,
            on_process_start=on_process_start,
            on_process_exit=on_process_exit,
        )
    html = src.suffix == ".html"
    track = "html_katex" if html else (rec.get("track") or "matplotlib")
    mode = ("html_template" if template else "html_source") if html else "python_script"
    pdf, png = handle.sandbox_pdf, handle.sandbox_png
    if html:
        result = export_html_to_pdf(
            src,
            pdf,
            width_mm=width,
            height_mm=None,
            palette=palette,
            custom_colors=custom_colors,
            alpha_pct=alpha_pct,
            out_png=png,
            preserve_html_height=True,
        )
        if not result.ok:
            raise ValueError(result.error or "HTML 渲染失败。")
    else:
        _render_python(
            ws,
            handle,
            palette,
            instruction,
            custom_colors=custom_colors,
            alpha_pct=alpha_pct,
            cancel_event=cancel_event,
            on_process_start=on_process_start,
            on_process_exit=on_process_exit,
        )
    if not pdf.is_file():
        raise ValueError("脚本未生成指定的新 PDF，请检查输出路径。")
    if orig_pdf.is_file() and _pixels(orig_pdf) == _pixels(pdf):
        raise ValueError("渲染结果与原图一致，未生成可替换的新图。")

    check = inspect_figure(ws, fig_id=fid, pdf_path=pdf, src_path=src, track=track, expected_width_mm=width,
                           vision_fn=make_vision_callback(app_paths=app_paths, ws=ws), update_registry=False)
    caption = rec.get("caption") or (desc["title"] if template else "")
    receipt = {"fig_id": fid, "source": src.name, "original": original, "track": track, "template_id": template,
               "palette": palette, "caption": caption, "review": vars(check),
               "hashes": [_digest(src), _digest(pdf), _digest(png)]}
    (sandbox / "preview.json").write_text(json.dumps(receipt, ensure_ascii=False), encoding="utf-8")

    def preview(path: Path) -> str:
        if not path.is_file():
            return ""
        query = urlencode({"path": path.relative_to(ws.root).as_posix()})
        return f"/api/workspaces/{project_id}/figures/preview?{query}"

    before = handle.original_png if handle.original_png.is_file() else handle.original_pdf
    return {**handle.to_dict(), "accepted": check.exit_code != 1 and check.mechanical_passed, "mode": mode,
            "error": "质检发现问题，无法采用。" if check.exit_code == 1 else "",
            "before_preview_url": preview(before), "after_preview_url": preview(png), "caption": caption,
            "check_result": check.to_dict(), "template_id": template, "palette": palette}
