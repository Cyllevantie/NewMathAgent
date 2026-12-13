"""Build and persist the 5-category Pin Anchors file shared with runtime compaction."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

from core.contracts.schemas import DecisionsLedger, DepGraph, PinAnchors, RepairTicket, utc_now_iso
from core.contracts.state_io import load_validated_json
from core.workspace.paths import WorkspacePaths

MAX_ITEMS_PER_GROUP = 12
MAX_ITEM_CHARS = 180


def _clip(text: str, limit: int = MAX_ITEM_CHARS) -> str:
    compact = " ".join(str(text or "").split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 3] + "..."


def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _short_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65_536), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


def _collect_task_contract_numbers(ws: WorkspacePaths) -> list[str]:
    items: list[str] = []
    project = _read_json(ws.project_json)
    cp = project.get("contest_profile") if isinstance(project.get("contest_profile"), dict) else {}
    if cp:
        items.append(
            _clip(
                f"contest={cp.get('contest_id','')} lang={cp.get('lang','')} "
                f"page_width_mm={cp.get('page_width_mm','')} page_limit={cp.get('page_limit','')} "
                f"ai_statement_mode={cp.get('ai_statement_mode','')} code_comment_lang={cp.get('code_comment_lang','')}"
            )
        )

    contract = _read_json(ws.task_contract_json)
    if contract:
        for key in ("title", "contest", "problem_count", "language", "page_limit", "page_width_mm"):
            if key in contract and contract[key] not in (None, ""):
                items.append(_clip(f"{key}={contract[key]}"))
        for key in ("constraints", "hard_constraints", "key_numbers", "parameters"):
            vals = contract.get(key)
            if isinstance(vals, list):
                for entry in vals[:6]:
                    items.append(_clip(str(entry)))
            elif isinstance(vals, dict):
                for k, v in list(vals.items())[:6]:
                    items.append(_clip(f"{k}={v}"))
    return items[:MAX_ITEMS_PER_GROUP]


def _collect_user_decisions(ws: WorkspacePaths) -> list[str]:
    ledger = load_validated_json(ws.decisions_json, DecisionsLedger, default_factory=DecisionsLedger)
    if not ledger.entries:
        return []

    items: list[str] = []
    # Prioritize rejected constraints first so compaction never revives vetoed methods.
    for entry in ledger.entries:
        for rej in entry.rejected:
            items.append(_clip(f"REJECTED [{entry.unit}]: {rej}"))
    for entry in ledger.entries:
        for acc in entry.accepted:
            items.append(_clip(f"ACCEPTED [{entry.unit}]: {acc}"))
    return items[:MAX_ITEMS_PER_GROUP]


def _collect_active_ticket(ws: WorkspacePaths, active_ticket: RepairTicket | None) -> list[str]:
    ticket = active_ticket
    if ticket is None:
        raw = _read_json(ws.tmp_dir / "active_ticket.json")
        if raw:
            try:
                ticket = RepairTicket.model_validate(raw)
            except ValueError:
                ticket = None
    if ticket is None:
        return []

    items = [
        _clip(
            f"ticket={ticket.ticket_id} target={ticket.target_unit} "
            f"round={ticket.round_index}/{ticket.max_rounds} summary={ticket.summary}"
        )
    ]
    if ticket.target_files:
        items.append(_clip("files=" + ", ".join(ticket.target_files[:6])))
    for issue in ticket.issues[:6]:
        items.append(_clip(f"[{issue.severity}] {issue.code} {issue.location}: {issue.description}"))
    return items[:MAX_ITEMS_PER_GROUP]


def _collect_scope_allowlist(ws: WorkspacePaths, scope_allowlist: list[str] | None) -> list[str]:
    paths = list(scope_allowlist or [])
    if not paths:
        raw = _read_json(ws.tmp_dir / "focus_scope.json")
        raw_paths = raw.get("allowlist") or raw.get("paths") or []
        if isinstance(raw_paths, list):
            paths = [str(p) for p in raw_paths if str(p).strip()]
    return [_clip(p) for p in paths[:MAX_ITEMS_PER_GROUP]]


def _collect_artifact_manifest_head(ws: WorkspacePaths) -> list[str]:
    items: list[str] = []
    key_files = [
        ("TASK_CONTRACT.json", ws.task_contract_json),
        ("LITERATURE_LEDGER.json", ws.literature_ledger_json),
        ("DERIVATION_LEDGER.md", ws.derivation_ledger_md),
        ("DATA_FREEZE.json", ws.data_freeze_json),
        ("results/registry.json", ws.results_registry_json),
        ("figures/registry.json", ws.figures_registry_json),
    ]
    for label, path in key_files:
        if path.is_file():
            items.append(f"{label} sha256={_short_sha256(path)}")

    raw_graph = _read_json(ws.dep_graph_json)
    if raw_graph:
        try:
            graph = DepGraph.model_validate(raw_graph)
            for node_id, node in sorted(graph.nodes.items()):
                if len(items) >= MAX_ITEMS_PER_GROUP:
                    break
                if node.hash:
                    lock_tag = " [locked]" if node.locked else ""
                    items.append(_clip(f"node:{node_id} sha256={node.hash[:12]}{lock_tag}"))
        except ValueError:
            pass
    return items[:MAX_ITEMS_PER_GROUP]


def build_pin_anchors(
    ws: WorkspacePaths,
    *,
    active_ticket: RepairTicket | None = None,
    scope_allowlist: list[str] | None = None,
) -> PinAnchors:
    """Collect the 5 non-compactable pin anchor categories from the workspace state."""
    return PinAnchors(
        updated_at=utc_now_iso(),
        task_contract_numbers=_collect_task_contract_numbers(ws),
        user_decisions_rejected=_collect_user_decisions(ws),
        active_repair_ticket=_collect_active_ticket(ws, active_ticket),
        current_scope_allowlist=_collect_scope_allowlist(ws, scope_allowlist),
        artifact_manifest_head=_collect_artifact_manifest_head(ws),
    )


def refresh_pin_anchors(
    ws: WorkspacePaths,
    *,
    active_ticket: RepairTicket | None = None,
    scope_allowlist: list[str] | None = None,
) -> Path:
    """Atomically write .workspace/pin_anchors.json and return its path."""
    anchors = build_pin_anchors(ws, active_ticket=active_ticket, scope_allowlist=scope_allowlist)
    target = ws.pin_anchors_json
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".json.tmp")
    tmp.write_text(
        json.dumps(anchors.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    os.replace(tmp, target)
    return target


def load_pin_anchors(ws: WorkspacePaths) -> PinAnchors:
    """Read .workspace/pin_anchors.json, returning an empty PinAnchors model if absent."""
    raw = _read_json(ws.pin_anchors_json)
    if not raw:
        return PinAnchors()
    return PinAnchors.model_validate(raw)
