"""Update an existing workspace team number and optionally sync it into LaTeX and deliverables."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from api.services.figure_paper_sync import (
    republish_deliverables as _republish_deliverables,
    run_xelatex as _run_xelatex,
    workspace_sync_lock,
)


def clean_team_number(raw: str | None) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "", str(raw or "").strip())[:32]


def sync_team_number_to_paper(
    ws: Any,
    manager: Any,
    project_id: str,
    team_number: str | None,
    *,
    coordinator: Any = None,
) -> dict[str, Any]:
    """Persist team_number on project.json; if paper exists and changed (set or cleared), rebuild macros, recompile and republish."""
    if coordinator is not None:
        try:
            with coordinator.operation(
                project_id,
                "team_number",
                exclusive=True,
                emit_sse=False,
                reject_if_running=True,
                reject_if_exclusive=True,
                reject_if_any_operation=True,
            ):
                return _sync_team_number_to_paper_impl(ws, manager, project_id, team_number)
        except RuntimeError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
    return _sync_team_number_to_paper_impl(ws, manager, project_id, team_number)


def _sync_team_number_to_paper_impl(
    ws: Any,
    manager: Any,
    project_id: str,
    team_number: str | None,
) -> dict[str, Any]:
    try:
        prev_meta = manager.get_workspace(project_id)
        previous_team = clean_team_number(getattr(prev_meta, "team_number", ""))
    except Exception:
        previous_team = ""
    clean = clean_team_number(team_number)
    meta = manager.update_workspace_meta(project_id, team_number=clean)
    work = Path(ws.work_dir)
    paper = Path(ws.paper_dir)
    structure_path = paper / "structure.json"
    if not clean and not previous_team:
        return {
            "workspace": meta.model_dump(mode="json"),
            "team_number": clean,
            "paper_synced": False,
            "note": "已保存队号设置（留空）。",
        }
    if not structure_path.is_file() or not (paper / "main.tex").is_file():
        return {
            "workspace": meta.model_dump(mode="json"),
            "team_number": clean,
            "paper_synced": False,
            "note": (
                f"已保存队号 {clean}；论文尚未生成，后续 U5 排版会自动写入。"
                if clean
                else "已清空队号设置；论文尚未生成，后续 U5 排版将使用默认占位。"
            ),
        }

    from core.orchestrator.run_lock import inspect_run_lock
    from lib.delivery import core as delivery_core
    from lib.paper_structure import assemble
    from lib.utils.workspace_io import write_json

    with workspace_sync_lock(ws):
        lock = inspect_run_lock(ws)
        if lock.locked and not lock.stale:
            return {
                "workspace": meta.model_dump(mode="json"),
                "team_number": clean,
                "paper_synced": False,
                "note": (
                    f"已保存队号 {clean}；当前工作区正在运行，阶段结束后再同步到 PDF。"
                    if clean
                    else "已清空队号设置；当前工作区正在运行，阶段结束后再同步到 PDF。"
                ),
            }
        try:
            existing_structure = json.loads(structure_path.read_text(encoding="utf-8-sig"))
            tpl = str(existing_structure.get("template") or "") or None
        except (OSError, ValueError):
            tpl = None
        assemble(work, template=tpl, out_dir=paper)

        # Keep an existing manifest body item filename in sync with the new team number.
        manifest_path = work / delivery_core.MANIFEST_REL
        if manifest_path.is_file():
            try:
                spec = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
                items = spec.get("items") if isinstance(spec, dict) else None
                if isinstance(items, list):
                    target_name = delivery_core.body_pdf_name(work)
                    changed_manifest = False
                    for item in items:
                        if not isinstance(item, dict):
                            continue
                        src = str(item.get("source") or delivery_core.resolve_source(work, str(item.get("path") or "")))
                        if src == "paper/main.pdf" and item.get("path") != target_name:
                            item["path"] = target_name
                            changed_manifest = True
                    if changed_manifest:
                        write_json(manifest_path, spec)
            except (OSError, ValueError):
                pass

        main_pdf = paper / "main.pdf"
        pdf_backup = paper / ".main.pdf.sync-backup"
        if main_pdf.is_file():
            shutil.copy2(main_pdf, pdf_backup)
        try:
            ok, err = _run_xelatex(paper)
            if not ok:
                if pdf_backup.is_file():
                    try:
                        shutil.copy2(pdf_backup, main_pdf)
                    except OSError:
                        pass
                return {
                    "workspace": meta.model_dump(mode="json"),
                    "team_number": clean,
                    "paper_synced": False,
                    "note": (
                        f"队号 {clean} 已写入 LaTeX，但论文重编译失败（已保留原有 PDF）：{err}"
                        if clean
                        else f"已清空队号并更新 LaTeX，但论文重编译失败（已保留原有 PDF）：{err}"
                    ),
                }
        except Exception:
            if pdf_backup.is_file():
                try:
                    shutil.copy2(pdf_backup, main_pdf)
                except OSError:
                    pass
            raise
        finally:
            pdf_backup.unlink(missing_ok=True)
        notes = _republish_deliverables(ws)
    note = (
        f"队号 {clean} 已写入论文抬头与页眉，重编译并刷新交付 PDF 完成。"
        if clean
        else "已清空队号并恢复默认论文抬头，重编译并刷新交付 PDF 完成。"
    )
    if notes:
        note += " " + " ".join(notes)
    return {
        "workspace": manager.get_workspace(project_id).model_dump(mode="json"),
        "team_number": clean,
        "paper_synced": True,
        "pdf_name": delivery_core.body_pdf_name(work),
        "note": note,
    }
