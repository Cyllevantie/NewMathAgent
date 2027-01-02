"""Update an existing workspace team number and optionally sync it into LaTeX and deliverables."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from api.services.figure_paper_sync import (
    _rebind_receipts,
    republish_deliverables as _republish_deliverables,
    run_xelatex as _run_xelatex,
    workspace_sync_lock,
)
from lib.paper_profile import normalize_template_id
from lib.utils.atomic_write import atomic_copy_file, atomic_write_text


def clean_team_number(raw: str | None) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "", str(raw or "").strip())[:32]


def _sync_apmcm_ai_pdf_and_manifest(
    work: Path,
    paper: Path,
    *,
    delivery_core: Any,
    previous_team: str,
    new_team: str,
    old_problem: str,
    old_team_in_struct: str,
    old_ai_name: str,
    template_hint: str,
) -> None:
    """Rename APMCM AI PDF to match updated team_number and atomically sync SUBMISSION_MANIFEST.json."""
    try:
        updated_structure = json.loads((paper / "structure.json").read_text(encoding="utf-8-sig"))
        if not isinstance(updated_structure, dict):
            updated_structure = {}
    except (OSError, ValueError):
        updated_structure = {}

    norm_tpl = normalize_template_id(updated_structure.get("template") or template_hint)
    new_problem = str(updated_structure.get("problem_chosen") or old_problem or "").strip()
    is_apmcm = norm_tpl == "apmcm"

    target_ai_name = ""
    old_ai_names: set[str] = set()
    if is_apmcm:
        target_ai_name = delivery_core.ai_pdf_name(work)
        if new_team and new_problem and new_team not in target_ai_name:
            target_ai_name = f"{new_problem}{new_team}ai.pdf"
        for cand in (
            old_ai_name,
            f"{old_problem}{previous_team}ai.pdf" if (old_problem and previous_team) else "",
            f"{new_problem}{previous_team}ai.pdf" if (new_problem and previous_team) else "",
            f"{old_problem}{old_team_in_struct}ai.pdf" if (old_problem and old_team_in_struct) else "",
            delivery_core.AI_TOOLS_PDF_EN,
        ):
            if cand and cand != target_ai_name:
                old_ai_names.add(cand)

    manifest_path = work / delivery_core.MANIFEST_REL
    spec: dict[str, Any] | None = None
    if manifest_path.is_file():
        try:
            loaded = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
            if isinstance(loaded, dict):
                spec = loaded
        except (OSError, ValueError):
            spec = None

    if is_apmcm and target_ai_name:
        ai_tools_dir = paper / "ai_tools"
        if isinstance(spec, dict) and isinstance(spec.get("items"), list):
            for item in spec["items"]:
                if not isinstance(item, dict):
                    continue
                src_str = str(item.get("source") or "").replace("\\", "/")
                if src_str.startswith("paper/ai_tools/") and src_str.endswith(".pdf"):
                    name = Path(src_str).name
                    if name and name != target_ai_name:
                        old_ai_names.add(name)
        target_ai_path = ai_tools_dir / target_ai_name
        if ai_tools_dir.is_dir() and not target_ai_path.is_file():
            old_pdf_path: Path | None = None
            for cand_name in sorted(old_ai_names):
                cand_path = ai_tools_dir / cand_name
                if cand_path.is_file() and cand_path.resolve() != target_ai_path.resolve():
                    old_pdf_path = cand_path
                    break
            if old_pdf_path is None:
                ai_pdfs = sorted(
                    p for p in ai_tools_dir.glob("*.pdf")
                    if p.name != target_ai_name
                    and (p.name.lower().endswith("ai.pdf") or p.name == delivery_core.AI_TOOLS_PDF_EN)
                )
                if len(ai_pdfs) == 1:
                    old_pdf_path = ai_pdfs[0]
            if old_pdf_path is not None and old_pdf_path.is_file():
                atomic_copy_file(old_pdf_path, target_ai_path)
                old_pdf_path.unlink(missing_ok=True)
                old_ai_names.add(old_pdf_path.name)

    if isinstance(spec, dict) and isinstance(spec.get("items"), list):
        target_body_name = delivery_core.body_pdf_name(work)
        changed_manifest = False
        for item in spec["items"]:
            if not isinstance(item, dict):
                continue
            raw_src = str(item.get("source") or "").replace("\\", "/")
            raw_path = str(item.get("path") or "")
            resolved_src = raw_src or delivery_core.resolve_source(work, raw_path)
            if resolved_src == "paper/main.pdf" and raw_path != target_body_name:
                item["path"] = target_body_name
                changed_manifest = True
            elif is_apmcm and target_ai_name and (
                (raw_src.startswith("paper/ai_tools/") and raw_src.endswith(".pdf"))
                or raw_path in old_ai_names
                or raw_path == delivery_core.AI_TOOLS_PDF_EN
                or raw_path.lower().endswith("ai.pdf")
            ):
                new_src = f"paper/ai_tools/{target_ai_name}"
                if item.get("path") != target_ai_name:
                    item["path"] = target_ai_name
                    changed_manifest = True
                if raw_src != new_src and (raw_src or (paper / "ai_tools" / target_ai_name).is_file()):
                    item["source"] = new_src
                    changed_manifest = True
        if changed_manifest:
            atomic_write_text(
                manifest_path,
                json.dumps(spec, ensure_ascii=False, indent=2) + "\n",
            )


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
            if not isinstance(existing_structure, dict):
                existing_structure = {}
        except (OSError, ValueError):
            existing_structure = {}
        tpl = str(existing_structure.get("template") or "") or None
        old_problem = str(existing_structure.get("problem_chosen") or "").strip()
        old_team_in_struct = clean_team_number(existing_structure.get("team_number") or "")
        old_ai_name = delivery_core.ai_pdf_name(work)

        assemble(work, template=tpl, out_dir=paper)

        main_pdf = paper / "main.pdf"
        old_hash = hashlib.sha256(main_pdf.read_bytes()).hexdigest() if main_pdf.is_file() else ""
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

        _sync_apmcm_ai_pdf_and_manifest(
            work,
            paper,
            delivery_core=delivery_core,
            previous_team=previous_team,
            new_team=clean,
            old_problem=old_problem,
            old_team_in_struct=old_team_in_struct,
            old_ai_name=old_ai_name,
            template_hint=tpl or "",
        )
        new_hash = hashlib.sha256(main_pdf.read_bytes()).hexdigest() if main_pdf.is_file() else ""
        notes: list[str] = []
        if new_hash and new_hash != old_hash:
            notes.extend(_rebind_receipts(ws, old_hash, new_hash))
        notes.extend(_republish_deliverables(ws))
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
