"""Pure JSON verdict extraction, track parsing, status merging, and ticket conversion for AI judges."""

from __future__ import annotations

import json
import re
from typing import Any

from core.contracts.schemas import RepairIssue, RepairTicket
from core.orchestrator.ledger import JudgeIssue, JudgeVerdict, JudgeVerdictStatus
from core.runner.zcode_runner import TurnResult


def _extract_json_block(text: str) -> dict[str, Any] | None:
    """Extract the last JSON object embedded in a judge response (fenced or raw)."""
    if not text:
        return None
    fenced = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.S)
    for candidate in reversed(fenced):
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except ValueError:
            continue
    decoder = json.JSONDecoder()
    last_obj: dict[str, Any] | None = None
    idx = text.find("{")
    while idx >= 0:
        try:
            obj, end = decoder.raw_decode(text, idx)
            if isinstance(obj, dict):
                last_obj = obj
            idx = text.find("{", end)
        except ValueError:
            idx = text.find("{", idx + 1)
    return last_obj


def _parse_track_verdict(track_name: str, turn: TurnResult) -> tuple[JudgeVerdictStatus, list[JudgeIssue], str]:
    """Parse one judge track turn into (verdict_status, issues, summary)."""
    if turn.failed or turn.cancelled or turn.timed_out or turn.repeated_tool_loop or turn.exit_code != 0:
        return (
            "unavailable",
            [
                JudgeIssue(
                    code=f"{track_name}_runtime_error",
                    severity="blocker",
                    description=turn.error_message or f"Judge track {track_name} failed to complete.",
                    track=track_name,
                )
            ],
            turn.error_message or "judge runtime failure",
        )
    data = _extract_json_block(turn.response_text)
    if data is None:
        return (
            "unavailable",
            [
                JudgeIssue(
                    code=f"{track_name}_unparseable_verdict",
                    severity="blocker",
                    description="Judge did not return a structured JSON verdict object.",
                    track=track_name,
                )
            ],
            "unparseable judge output",
        )

    raw_status = str(data.get("status") or "UNVERIFIED").upper()
    issues: list[JudgeIssue] = []
    for item in data.get("issues") or []:
        if not isinstance(item, dict):
            continue
        sev = str(item.get("severity") or "major").lower()
        if sev not in ("blocker", "major", "minor", "advisory"):
            sev = "major"
        issues.append(
            JudgeIssue(
                code=str(item.get("code") or f"{track_name}_issue"),
                location=str(item.get("location") or ""),
                severity=sev,  # type: ignore[arg-type]
                description=str(item.get("description") or item.get("message") or "").strip() or "unspecified defect",
                suggestion=str(item.get("suggestion") or ""),
                track=track_name,
            )
        )
    summary = str(data.get("summary") or "")
    if raw_status == "PASS":
        return "pass", issues, summary
    if raw_status == "ADVISORY":
        return "advisory", issues, summary
    if raw_status in ("FAIL", "VERIFIED_FAILURE"):
        return "verified_failure", issues, summary
    return "unavailable", issues, summary or f"unexpected judge status {raw_status}"


def _merge_track_statuses(statuses: list[str]) -> str:
    """Combine parallel judge track outcomes using strict precedence: unavailable > failure > advisory > pass."""
    if any(s == "unavailable" for s in statuses):
        return "unavailable"
    if any(s == "verified_failure" for s in statuses):
        return "verified_failure"
    if any(s == "advisory" for s in statuses):
        return "advisory"
    return "pass"


def verdict_to_repair_ticket(
    verdict: JudgeVerdict,
    *,
    target_unit: str,
    target_files: list[str] | None = None,
    target_session_id: str = "",
) -> RepairTicket:
    """Convert a failed AI judge verdict into a structured RepairTicket for warm repair."""
    findings = verdict.issues
    summary = verdict.summary
    if verdict.track_statuses:
        # A timed-out reviewer is not evidence of a mathematical defect.
        findings = [i for i in findings if i.track == "upstream_guard"
                    or verdict.track_statuses.get(i.track) == "verified_failure"]
        findings.sort(key=lambda i: ("blocker", "major", "minor", "advisory").index(i.severity))
        if verdict.status == "unavailable":
            summary = "仅处理已完成评审确认的缺陷。未完成的评审由编排器在修订后重新执行。"
    return RepairTicket(
        ticket_id=f"tkt_{verdict.gate_name}_r{verdict.round_index}",
        source_unit=verdict.gate_name,
        target_unit=target_unit,
        target_session_id=target_session_id,
        target_files=list(target_files or []),
        summary=summary or f"{verdict.gate_name} reported {len(findings)} issue(s).",
        issues=[
            RepairIssue(
                code=i.code,
                location=i.location,
                severity=i.severity,
                description=i.description,
                suggestion=i.suggestion,
            )
            for i in findings
        ],
        round_index=verdict.round_index,
        max_rounds=3,
    )
