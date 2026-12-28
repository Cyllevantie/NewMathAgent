"""Four-section static-prefix / dynamic-tail prompt assembler for KV prompt-cache stability."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from core.context.digest import MAX_DIGEST_BYTES, serialize_u2_digest
from core.contracts.schemas import DecisionsLedger, RepairTicket
from core.workspace.paths import WorkspacePaths
from lib.utils.safe_walk import walk_files

MAX_SNAPSHOT_FILES = 160
MAX_SNAPSHOT_CHARS = 12_000

DEFAULT_STATIC_CONSTITUTION = (
    "Your current directory is work/. Resolve work/ paths from here without repeating the prefix.\nRead original uploads from ../产物/原始数据/. Never edit them.\n"
    "Hard invariants:\n"
    "1. Never write files outside the workspace directory or modify 产物/原始数据/.\n"
    "2. Never fabricate measurements, citations, equations, or test results.\n"
    "3. Keep generated code comments in the contest template's required language.\n"
    "4. Respect FOCUS_PATCH_SCOPE when present and never modify locked upstream artifacts.\n"
    "5. Edit one file at a time: read, edit, then re-read before the next edit to the same file. "
    "Never batch several Edit/Write calls for one file in a single tool round.\n"
    "6. All relative tool paths are resolved against work/ (cwd): read/write reports as reports/..., "
    "paper as paper/..., code as code/..., results as results/..., raw uploads as ../产物/原始数据/... "
    "(never write work/reports or work/paper, which creates work/work/...).\n"
    "7. Grep uses JavaScript regular expressions: use [\\u4e00-\\u9fff] (not \\x{4e00}) and do not use (?i) inline flags "
    "(use Bash grep -inE for case-insensitive searches).\n"
    "8. Never call Read without offset/limit on JSON/CSV files larger than 200 KB; inspect keys or summary stats "
    "via a short python -c script or Grep first.\n"
)


@dataclass(frozen=True)
class AssembledPrompt:
    """Prompt split into an invariant static prefix and a per-turn dynamic tail."""

    static_prefix: str
    dynamic_tail: str
    full_prompt: str
    snapshot_file_count: int
    snapshot_truncated: bool


def build_workspace_snapshot(
    ws: WorkspacePaths,
    *,
    max_files: int = MAX_SNAPSHOT_FILES,
    max_chars: int = MAX_SNAPSHOT_CHARS,
) -> tuple[str, int, bool]:
    """Build a deterministic alphabetically sorted file index (path + byte size) bounded by file and char limits."""
    entries: list[tuple[str, int]] = []
    scan_roots = [ws.deliverable_raw_data_dir, ws.work_dir]
    for base in scan_roots:
        if not base.is_dir():
            continue
        for file_path, _ in walk_files(base):
            try:
                safe = ws.ensure_within_dir(file_path, base)
                rel = safe.relative_to(ws.root).as_posix()
                size = safe.stat().st_size
            except (OSError, ValueError):
                continue
            entries.append((rel, size))

    entries.sort(key=lambda pair: pair[0])
    truncated = len(entries) > max_files
    selected = entries[:max_files]

    lines: list[str] = ["[STATIC_WS_SNAPSHOT]"]
    used_chars = len(lines[0]) + 1
    included = 0
    for rel, size in selected:
        line = f"- {rel} ({size} B)"
        if used_chars + len(line) + 1 > max_chars:
            truncated = True
            break
        lines.append(line)
        used_chars += len(line) + 1
        included += 1

    if truncated:
        lines.append(f"... ({len(entries) - included} additional files omitted; inspect selectively)")
    return "\n".join(lines), included, truncated


def _format_dynamic_tail(
    *,
    unit: str,
    task_instruction: str = "",
    digest_summary: dict[str, Any] | None = None,
    handoff_markdown: str = "",
    focus_patch_scope: list[str] | None = None,
    repair_ticket: RepairTicket | None = None,
    decisions: DecisionsLedger | None = None,
    runtime_metadata: dict[str, Any] | None = None,
) -> str:
    sections: list[str] = ["[DYNAMIC_HANDOFF_TAIL]", f"active_unit: {unit}"]

    if task_instruction.strip():
        sections.append("## Task Instruction\n" + task_instruction.strip())

    if focus_patch_scope:
        scope_lines = "\n".join(f"- {p}" for p in focus_patch_scope)
        sections.append("## FOCUS_PATCH_SCOPE (Write Allowlist)\n" + scope_lines)

    if decisions and decisions.entries:
        rej_lines: list[str] = []
        acc_lines: list[str] = []
        for entry in decisions.entries:
            rej_lines.extend(f"- [{entry.unit}] {r}" for r in entry.rejected)
            acc_lines.extend(f"- [{entry.unit}] {a}" for a in entry.accepted)
        choice_limit = None if unit in ("U2", "U3") else 12
        block_parts: list[str] = []
        if rej_lines:
            block_parts.append("Rejected (never reuse):\n" + "\n".join(rej_lines[:choice_limit]))
        if acc_lines:
            block_parts.append("Accepted:\n" + "\n".join(acc_lines[:choice_limit]))
        if block_parts:
            sections.append("## User Decisions\n" + "\n".join(block_parts))

    if repair_ticket is not None:
        # Never drop findings: the first 10 get full descriptions, any remaining items are listed
        # with compact descriptions so a judge finding cannot silently disappear from repair.
        shown = repair_ticket.issues
        issue_lines = [
            f"- [{i.severity}] {i.code} ({i.location}): {i.description}"
            + (f" 建议核查：{i.suggestion[:300]}" if i.suggestion else "")
            for i in shown[:10]
        ]
        for i in shown[10:]:
            issue_lines.append(
                f"- [{i.severity}] {i.code} ({i.location}): {i.description[:240]}"
            )
        ticket_block = (
            f"ticket_id: {repair_ticket.ticket_id} (repair round {repair_ticket.round_index})\n"
            f"summary: {repair_ticket.summary}\n"
            f"target_files: {', '.join(repair_ticket.target_files)}\n"
            + ("\n".join(issue_lines) if issue_lines else "")
        )
        if unit == "U2":
            ticket_block += (
                "\n\nDerivation ledger rule: if this repair edits, moves or rewrites any "
                "`eq:<scope>:<name>` block, re-run mcp_verify_derivation for every affected id "
                "(plus mcp_check_dimensions/mcp_check_property when applicable) so the tool rewrites "
                "the verification receipt. Never keep a stale hash or hand-write the receipt."
                "\n\nSync rule: the same defect often appears in the ledger, MODEL_PROBES, U2_DIGEST, "
                "shared_symbols and q*.md at several places. Search every related file by the defect's "
                "meaning and fix all occurrences; do not fix only the ticket's named location. Verify a "
                "judge suggestion against the ledger and probe tooling before adopting it."
                "\n\nAssumption re-examination rule: if a physical contradiction, domain overshoot, or "
                "unprovided-parameter sensitivity persists across repair rounds, stop stacking extra "
                "constraints or patches onto the initial formulation. Re-audit raw input discretization/"
                "hold, conservation balance, signs, and initial conditions, and record >=2 candidate "
                "formulations side by side in MODEL_PROBES.json before finalizing."
            )
        sections.append("## Active Repair Ticket\n" + ticket_block.strip())

    if digest_summary:
        import json

        if unit == "U3":
            serialized = serialize_u2_digest(digest_summary)
        else:
            serialized = json.dumps(digest_summary, ensure_ascii=False, separators=(",", ":"))
            if len(serialized.encode("utf-8")) > MAX_DIGEST_BYTES:
                serialized = json.dumps({"truncated": True, "instruction": "Read the preceding unit digest in reports/."})
        sections.append(
            "## Upstream Digest\n```json\n"
            + serialized
            + "\n```"
        )

    if handoff_markdown.strip():
        sections.append("## Handoff Packet\n" + handoff_markdown.strip()[:4096])

    # Volatile runtime metadata (driver PID, timestamps, run IDs) always sits at the very end.
    if runtime_metadata:
        meta_lines = [f"- {k}: {v}" for k, v in sorted(runtime_metadata.items())]
        sections.append("## Runtime Metadata\n" + "\n".join(meta_lines))

    return "\n\n".join(sections)


def assemble_unit_prompt(
    ws: WorkspacePaths,
    *,
    unit: str,
    unit_skill_text: str,
    constitution_text: str = DEFAULT_STATIC_CONSTITUTION,
    contest_guide_text: str = "",
    task_instruction: str = "",
    digest_summary: dict[str, Any] | None = None,
    handoff_markdown: str = "",
    focus_patch_scope: list[str] | None = None,
    repair_ticket: RepairTicket | None = None,
    decisions: DecisionsLedger | None = None,
    runtime_metadata: dict[str, Any] | None = None,
    max_snapshot_files: int = MAX_SNAPSHOT_FILES,
    max_snapshot_chars: int = MAX_SNAPSHOT_CHARS,
) -> AssembledPrompt:
    """Assemble the 4-section prompt keeping all volatile fields strictly in the tail."""
    snapshot_block, file_count, truncated = build_workspace_snapshot(
        ws, max_files=max_snapshot_files, max_chars=max_snapshot_chars
    )
    static_parts = [
        "[STATIC_CONSTITUTION]\n" + constitution_text.strip(),
        "[STATIC_UNIT_SKILL]\n" + unit_skill_text.strip(),
    ]
    if contest_guide_text.strip():
        static_parts.append("[STATIC_CONTEST_GUIDE]\n" + contest_guide_text.strip())
    static_parts.append(snapshot_block)
    static_prefix = "\n\n".join(static_parts)

    dynamic_tail = _format_dynamic_tail(
        unit=unit,
        task_instruction=task_instruction,
        digest_summary=digest_summary,
        handoff_markdown=handoff_markdown,
        focus_patch_scope=focus_patch_scope,
        repair_ticket=repair_ticket,
        decisions=decisions,
        runtime_metadata=runtime_metadata,
    )
    return AssembledPrompt(
        static_prefix=static_prefix,
        dynamic_tail=dynamic_tail,
        full_prompt=f"{static_prefix}\n\n{dynamic_tail}\n",
        snapshot_file_count=file_count,
        snapshot_truncated=truncated,
    )


def prefixes_match(first: AssembledPrompt, second: AssembledPrompt) -> bool:
    """Return True when two assembled prompts have byte-identical static prefixes."""
    return first.static_prefix.encode("utf-8") == second.static_prefix.encode("utf-8")
