"""Build and persist the 5-category Pin Anchors file shared with runtime compaction."""

from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, Any

from core.contracts.schemas import DecisionsLedger, DepGraph, PinAnchors, RepairTicket, utc_now_iso
from core.contracts.state_io import load_validated_json
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_json

if TYPE_CHECKING:
    from core.runner.profile_router import ResolvedUnitRoute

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
        data = json.loads(path.read_text(encoding="utf-8-sig"))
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
    contract = _read_json(ws.task_contract_json)
    if not cp and isinstance(contract.get("contest_profile"), dict):
        cp = contract["contest_profile"]
    if cp:
        items.append(
            _clip(
                f"contest={cp.get('contest_id','')} lang={cp.get('lang','')} "
                f"page_width_mm={cp.get('page_width_mm','')} page_limit={cp.get('page_limit','')} "
                f"ai_statement_mode={cp.get('ai_statement_mode','')} code_comment_lang={cp.get('code_comment_lang','')}"
            )
        )

    if contract:
        problems = contract.get("problems")
        if isinstance(problems, list):
            ids = [str(q["id"]) for q in problems if isinstance(q, dict) and q.get("id")]
            if ids:
                items.append(_clip("problems=" + ",".join(ids)))
        for key in ("hard_constraints", "key_numbers", "requirements", "parameters", "constraints"):
            vals = contract.get(key)
            if isinstance(vals, list):
                for entry in vals[:6]:
                    if key == "requirements" and isinstance(entry, dict):
                        # Preserve document roles and page limits even with long source quotes.
                        doc = entry.get("paper_document")
                        if isinstance(doc, dict):
                            items.append(_clip(f"{entry.get('id')} paper_document={doc}"))
                            continue
                    items.append(_clip(str(entry)))
            elif isinstance(vals, dict):
                for k, v in list(vals.items())[:6]:
                    items.append(_clip(f"{k}={v}"))
        for key in ("title", "contest", "problem_count", "language", "page_limit", "page_width_mm"):
            if key in contract and contract[key] not in (None, ""):
                items.append(_clip(f"{key}={contract[key]}"))
    return items[:MAX_ITEMS_PER_GROUP]


def _collect_user_decisions(ws: WorkspacePaths) -> list[str]:
    ledger = load_validated_json(ws.decisions_json, DecisionsLedger, default_factory=DecisionsLedger)
    if not ledger.entries:
        return []

    items: list[str] = []
    # The ledger appends entries. Keep both sides of recent decisions before older ones.
    for entry in reversed(ledger.entries):
        for index in range(max(len(entry.rejected), len(entry.accepted))):
            for label, values in (("REJECTED", entry.rejected), ("ACCEPTED", entry.accepted)):
                if index < len(values):
                    line = _clip(f"{label} [{entry.unit}] {entry.id}: {values[index]}")
                    if line not in items:
                        items.append(line)
                    if len(items) == MAX_ITEMS_PER_GROUP:
                        return items
    return items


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
            f"round={ticket.round_index} summary={ticket.summary}"
        )
    ]
    if ticket.target_files:
        items.append(_clip("files=" + ", ".join(ticket.target_files[:6])))
    # Pin anchors are a short pointer (12-item cap); list every issue code compactly so
    # truncating details never hides the remaining findings from the prompt.
    for issue in ticket.issues[:6]:
        items.append(_clip(f"[{issue.severity}] {issue.code} {issue.location}: {issue.description}"))
    if len(ticket.issues) > 6:
        items.append(_clip("other_codes=" + ",".join(i.code for i in ticket.issues[6:])))
    return items[:MAX_ITEMS_PER_GROUP]


def _collect_scope_allowlist(ws: WorkspacePaths, scope_allowlist: list[str] | None) -> list[str]:
    paths = list(scope_allowlist or [])
    if scope_allowlist is None:
        raw = _read_json(ws.tmp_dir / "focus_scope.json")
        raw_paths = raw.get("allowlist") or raw.get("paths") or []
        if isinstance(raw_paths, list):
            paths = [str(p) for p in raw_paths if str(p).strip()]
    return [_clip(p) for p in paths[:MAX_ITEMS_PER_GROUP]]


_STAGE_ARTIFACTS = {
    "U1": ("reports/DATA_PROFILE.json", "reports/INTAKE_REPORT.md"),
    "U2": ("reports/DERIVATION_INDEX.json", "reports/MODEL_SKELETON.json"),
    "U3": ("reports/CONSTRAINT_AUDIT.json", "reports/COMPUTE_RECEIPTS.json", "reports/CLAIMS.json"),
    "U4": ("reports/FIGURE_MANIFEST.json", "reports/CLAIMS.json"),
    "U5": ("reports/RECEIPT_LEDGER.json", "reports/SUBMISSION_MANIFEST.json", "paper/page-map.json"),
}


def _collect_artifact_manifest_head(ws: WorkspacePaths, unit: str = "") -> list[str]:
    items: list[str] = []
    key_files = [
        ("TASK_CONTRACT.json", ws.task_contract_json),
        ("LITERATURE_LEDGER.json", ws.literature_ledger_json),
        ("DERIVATION_LEDGER.md", ws.derivation_ledger_md),
        ("DATA_FREEZE.json", ws.data_freeze_json),
        ("results/registry.json", ws.results_registry_json),
        ("figures/registry.json", ws.figures_registry_json),
    ]
    if unit in _STAGE_ARTIFACTS:
        key_files.extend((name, ws.work_dir / name) for name in _STAGE_ARTIFACTS[unit])
        if unit != "U1":
            digest = ws.unit_digest_json(f"U{int(unit[1]) - 1}")
            key_files.append((digest.name, digest))
    for label, path in key_files:
        if path.is_file() and path.resolve().is_relative_to(ws.work_dir.resolve()):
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
    unit: str = "",
) -> PinAnchors:
    """Collect the 5 non-compactable pin anchor categories from the workspace state."""
    return PinAnchors(
        updated_at=utc_now_iso(),
        task_contract_numbers=_collect_task_contract_numbers(ws),
        user_decisions_rejected=_collect_user_decisions(ws),
        active_repair_ticket=_collect_active_ticket(ws, active_ticket),
        current_scope_allowlist=_collect_scope_allowlist(ws, scope_allowlist),
        artifact_manifest_head=_collect_artifact_manifest_head(ws, unit),
    )


def bind_turn_anchors(
    route: ResolvedUnitRoute, ws: WorkspacePaths, *,
    active_ticket: RepairTicket | None = None, scope_allowlist: list[str] | None = None,
) -> ResolvedUnitRoute:
    """Bind immutable input for this CLI invocation. Shared UI refreshes cannot erase it."""
    if route.engine_mode != "custom" or not route.compact.enabled or route.compact.mode == "off":
        return route
    pins = build_pin_anchors(ws, active_ticket=active_ticket, scope_allowlist=scope_allowlist or [], unit=route.unit)
    # Keep full paths in the private runtime copy. Never present a clipped prefix
    # as the name of a file that the agent is permitted to modify.
    pins.current_scope_allowlist = list(dict.fromkeys(scope_allowlist or []))
    if active_ticket is None:
        pins.active_repair_ticket = []  # Do not inherit another turn's temporary ticket.
    return replace(route, pin_snapshot=pins.model_dump_json())


def refresh_pin_anchors(
    ws: WorkspacePaths,
    *,
    active_ticket: RepairTicket | None = None,
    scope_allowlist: list[str] | None = None,
) -> Path:
    """Atomically write .workspace/pin_anchors.json and return its path."""
    anchors = build_pin_anchors(ws, active_ticket=active_ticket, scope_allowlist=scope_allowlist)
    target = ws.pin_anchors_json
    return atomic_write_json(target, anchors.model_dump(mode="json"))


def load_pin_anchors(ws: WorkspacePaths) -> PinAnchors:
    """Read .workspace/pin_anchors.json, returning an empty PinAnchors model if absent."""
    raw = _read_json(ws.pin_anchors_json)
    if not raw:
        return PinAnchors()
    return PinAnchors.model_validate(raw)
