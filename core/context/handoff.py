"""Deterministic <=4 KB HANDOFF_PACKET.md generator for Level 3 warm session rollover."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Iterable

from core.contracts.schemas import DecisionsLedger, RepairTicket, utc_now_iso
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_bytes

MAX_HANDOFF_BYTES = 4 * 1024


def _sha256_short(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65_536), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


def _load_decisions(ws: WorkspacePaths) -> DecisionsLedger:
    if not ws.decisions_json.is_file():
        return DecisionsLedger()
    try:
        return DecisionsLedger.model_validate(json.loads(ws.decisions_json.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return DecisionsLedger()


def build_handoff_packet(
    ws: WorkspacePaths,
    *,
    unit: str,
    reason: str,
    completed_artifacts: Iterable[str] = (),
    scope_allowlist: Iterable[str] = (),
    diagnostics: Iterable[str] = (),
    repair_ticket: RepairTicket | None = None,
) -> str:
    """Render a deterministic <=4 KB Markdown handoff packet preserving verified state across session rollover."""
    artifact_lines: list[str] = []
    seen_artifacts: set[str] = set()
    ordered_artifacts: list[str] = []
    for raw_item in completed_artifacts:
        cleaned = str(raw_item).strip()
        if cleaned and cleaned not in seen_artifacts:
            seen_artifacts.add(cleaned)
            ordered_artifacts.append(cleaned)
    # Place verified existing files before missing paths while preserving priority order.
    ordered_artifacts.sort(key=lambda rel: (0 if (ws.work_dir / rel).is_file() else 1))
    for rel in ordered_artifacts:
        candidate = ws.work_dir / rel
        if candidate.is_file():
            artifact_lines.append(f"- `{rel}` (sha256: `{_sha256_short(candidate)}`)")
        else:
            artifact_lines.append(f"- `{rel}`")

    scope_lines = [f"- `{s}`" for s in sorted(set(str(x).strip() for x in scope_allowlist if str(x).strip()))]
    decisions = _load_decisions(ws)
    rejected_lines = [f"- [{e.unit}] {r}" for e in decisions.entries for r in e.rejected]
    accepted_lines = [f"- [{e.unit}] {a}" for e in decisions.entries for a in e.accepted]
    diag_lines = [f"- {str(d).strip()}" for d in diagnostics if str(d).strip()]

    parts = [
        f"# HANDOFF_PACKET ({unit.upper()})",
        f"- generated_at: {utc_now_iso()}",
        f"- rollover_reason: {reason.strip()}",
    ]
    if scope_lines:
        parts.append("## Active Scope Allowlist\n" + "\n".join(scope_lines[:16]))
    if artifact_lines:
        parts.append("## Verified Artifacts\n" + "\n".join(artifact_lines[:20]))
    if rejected_lines or accepted_lines:
        dec_parts: list[str] = []
        if rejected_lines:
            dec_parts.append("### Rejected (Do Not Reuse)\n" + "\n".join(rejected_lines[:10]))
        if accepted_lines:
            dec_parts.append("### Accepted\n" + "\n".join(accepted_lines[:10]))
        parts.append("## User Decisions\n" + "\n".join(dec_parts))
    if repair_ticket is not None:
        ticket_issues = [
            f"- [{i.severity}] {i.code} {i.location}: {i.description}"
            for i in repair_ticket.issues[:8]
        ]
        if len(repair_ticket.issues) > 8:
            ticket_issues.append(
                "- 其余 " + str(len(repair_ticket.issues) - 8) + " 项见评审票据：" +
                "、".join(i.code for i in repair_ticket.issues[8:])
            )
        issue_text = "\n".join(ticket_issues)
        parts.append(
            f"## Active Repair Ticket\n- id: `{repair_ticket.ticket_id}`\n"
            f"- summary: {repair_ticket.summary}\n"
            + (issue_text if issue_text else "")
        )
    if diag_lines:
        parts.append("## Failure Diagnostics\n" + "\n".join(diag_lines[:12]))

    rendered = "\n\n".join(parts).strip() + "\n"
    raw = rendered.encode("utf-8")
    if len(raw) <= MAX_HANDOFF_BYTES:
        return rendered

    # Truncate cleanly on a UTF-8 character boundary while reserving room for footer note.
    suffix = "\n\n_(truncated to 4 KB handoff budget)_\n"
    budget = MAX_HANDOFF_BYTES - len(suffix.encode("utf-8"))
    trimmed = raw[:budget].decode("utf-8", errors="ignore").rstrip()
    return trimmed + suffix


def save_handoff_packet(ws: WorkspacePaths, unit: str, markdown: str) -> Path:
    """Atomically write a unit's HANDOFF_PACKET.md under .workspace/_tmp/ and enforce the 4 KB limit."""
    raw = markdown.replace("\r\n", "\n").encode("utf-8")
    if len(raw) > MAX_HANDOFF_BYTES:
        raise ValueError(f"HANDOFF_PACKET exceeds {MAX_HANDOFF_BYTES} bytes ({len(raw)} bytes).")
    target = ws.tmp_dir / f"HANDOFF_PACKET_{unit.upper()}.md"
    # Write raw UTF-8 LF bytes so Windows CRLF translation cannot push files past the 4 KB ceiling.
    return atomic_write_bytes(target, raw)
