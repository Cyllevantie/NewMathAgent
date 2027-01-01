"""Pure JSON verdict extraction, track parsing, status merging, and ticket conversion for AI judges."""

from __future__ import annotations

import json
import re
from typing import Any

from core.contracts.schemas import RepairIssue, RepairTicket
from core.orchestrator.ledger import JudgeIssue, JudgeVerdict, JudgeVerdictStatus
from core.runner.zcode_runner import TurnResult


def _extract_json_block(text: str) -> dict[str, Any] | None:
    """Reject incomplete, nested or ambiguous positive verdicts, including duplicated fields."""
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate verdict field")
            result[key] = value
        return result

    if not text or text.lstrip().startswith("["):
        return None
    decoder = json.JSONDecoder(object_pairs_hook=unique)

    def scan(source: str) -> dict[str, Any] | None:
        verdicts = []
        last_obj = None
        idx = source.find("{")
        while idx >= 0:
            try:
                obj, end = decoder.raw_decode(source, idx)
            except ValueError:
                # Never descend into a malformed outer object or reuse a preceding example.
                return None
            last_obj = obj
            if "status" in obj:
                verdicts.append(obj)
            idx = source.find("{", end)
            if idx < 0 and source[end:].strip() not in ("", "```"):
                return None
        if len(verdicts) > 1 and str(last_obj.get("status", "")).strip().upper() not in ("FAIL", "VERIFIED_FAILURE"):
            return None
        return last_obj

    # Raw scan first: it preserves multi-object semantics (an earlier fenced PASS followed
    # by a trailing raw FAIL must stay a failure, and duplicated positive verdicts reject).
    found = scan(text)
    if found is not None:
        return found
    # Judge prose legitimately cites TeX braces and {{SECRET_*}} placeholders, which break a
    # raw scan from the first brace. Fall back to fenced blocks so a valid verdict still parses.
    for match in re.finditer(r"```(?:json)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE):
        block = match.group(1).strip()
        if not block.startswith("{"):
            continue
        found = scan(block)
        if found is not None:
            return found
    return None


def _parse_track_verdict(track_name: str, turn: TurnResult) -> tuple[JudgeVerdictStatus, list[JudgeIssue], str]:
    """Parse one judge track turn into (verdict_status, issues, summary)."""
    if (turn.failed or turn.cancelled or turn.timed_out or turn.repeated_tool_loop
            or turn.tool_blocked or turn.rapid_refill or turn.exit_code != 0):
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

    raw_status = str(data.get("status") or "UNVERIFIED").strip().upper()
    issues: list[JudgeIssue] = []
    findings = data.get("issues", [])
    if not isinstance(findings, list):
        return "unavailable", [], f"{track_name} 的 issues 必须是数组，需重新评审。"
    for item in findings:
        description = (item.get("description") or item.get("message")) if isinstance(item, dict) else None
        if not isinstance(description, str) or not description.strip():
            return "unavailable", [], f"{track_name} 的问题缺少具体描述，需重新评审。"
        sev = str(item.get("severity") or "major").lower()
        if sev not in ("blocker", "major", "minor", "advisory"):
            sev = "major"
        issues.append(
            JudgeIssue(
                code=str(item.get("code") or f"{track_name}_issue"),
                location=str(item.get("location") or ""),
                severity=sev,  # type: ignore[arg-type]
                description=description.strip(),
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


_U2_LOCKED_DOC_MARKERS = (
    "MODEL_DESIGN.md",
    "DERIVATION_LEDGER.md",
    "DERIVATION_INDEX.json",
    "MODEL_PROBES.json",
    "U2_DIGEST.json",
    "TASK_CONTRACT.json",
    "reports/models/",
)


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
        # Only an unavailable reviewer is excluded (a timed-out reviewer is not evidence of a
        # defect). Findings from pass/advisory tracks are real minor/advisory observations and
        # must reach repair when another track fails, or they silently survive into delivery.
        findings = [i for i in findings if i.track == "upstream_guard"
                    or verdict.track_statuses.get(i.track) != "unavailable"]
        findings.sort(key=lambda i: ("blocker", "major", "minor", "advisory").index(i.severity))
        if verdict.status == "unavailable":
            summary = "仅处理已完成评审确认的缺陷。未完成的评审由编排器在修订后重新执行。"
    summary_text = summary or f"{verdict.gate_name} reported {len(findings)} issue(s)."
    if target_unit == "U3" and any(
        any(marker in (i.location or "") for marker in _U2_LOCKED_DOC_MARKERS)
        for i in findings
    ):
        summary_text += (
            "（注意：U1/U2 上游文档受 upstream_guard 锁定，严禁写入或修改；"
            "仅在 U3 自身产物 code/、results/、reports/U3_DIGEST.json、reports/CONSTRAINT_AUDIT.json "
            "中修正或记录口径差异说明。）"
        )
    return RepairTicket(
        ticket_id=f"tkt_{verdict.gate_name}_r{verdict.round_index}",
        source_unit=verdict.gate_name,
        target_unit=target_unit,
        target_session_id=target_session_id,
        target_files=list(target_files or []),
        summary=summary_text,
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
        max_rounds=0,
    )
