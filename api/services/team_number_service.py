"""Update an existing workspace team number and optionally sync it into LaTeX and deliverables."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from api.services.figure_paper_sync import _republish_deliverables, _run_xelatex


def clean_team_number(raw: str | None) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "", str(raw or "").strip())[:32]


def sync_team_number_to_paper(ws: Any, manager: Any, project_id: str, team_number: str | None) -> dict[str, Any]:
    """Persist team_number on project.json; if provided and paper exists, rebuild macros, recompile and republish."""
    clean = clean_team_number(team_number)
    meta = manager.update_workspace_meta(project_id, team_number=clean)
    work = Path(ws.work_dir)
    paper = Path(ws.paper_dir)
    structure_path = paper / "structure.json"
    if not clean:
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
            "note": f"已保存队号 {clean}；论文尚未生成，后续 U5 排版会自动写入。",
        }

    from core.orchestrator.run_lock import inspect_run_lock
    lock = inspect_run_lock(ws)
    if lock.locked and not lock.stale:
        return {
            "workspace": meta.model_dump(mode="json"),
            "team_number": clean,
            "paper_synced": False,
            "note": f"已保存队号 {clean}；当前工作区正在运行，阶段结束后再同步到 PDF。",
        }

    from lib.paper_structure import assemble
    try:
        existing_structure = json.loads(structure_path.read_text(encoding="utf-8-sig"))
        tpl = str(existing_structure.get("template") or "") or None
    except (OSError, ValueError):
        tpl = None
    assemble(work, template=tpl, out_dir=paper)

    # Keep an existing manifest body item filename in sync with the new team number.
    from lib.delivery import core as delivery_core
    from lib.visualization.evidence import write_json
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

    ok, err = _run_xelatex(paper)
    if not ok:
        return {
            "workspace": meta.model_dump(mode="json"),
            "team_number": clean,
            "paper_synced": False,
            "note": f"队号 {clean} 已写入 LaTeX，但论文重编译失败：{err}",
        }
    notes = _republish_deliverables(ws)
    note = f"队号 {clean} 已写入论文抬头与页眉，重编译并刷新交付 PDF 完成。"
    if notes:
        note += " " + " ".join(notes)
    return {
        "workspace": manager.get_workspace(project_id).model_dump(mode="json"),
        "team_number": clean,
        "paper_synced": True,
        "pdf_name": delivery_core.body_pdf_name(work),
        "note": note,
    }
