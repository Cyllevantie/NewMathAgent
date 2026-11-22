"""Validate optional claim event declarations and explicit grouped evidence sets."""
from __future__ import annotations

import math
import re


EVENT_STATES = {"occurred", "not_observed", "initially_satisfied"}
EVIDENCE_STATUSES = {"sufficient", "insufficient", "unverified"}
_BUNDLE = re.compile(r"(?:derived/)?[A-Za-z0-9_-]+")


def _number(value) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def event_issues(claim: dict) -> list[str]:
    """Check an opt-in event block without inferring continuous-time facts."""
    if "event" not in claim:
        return []
    event = claim["event"]
    if not isinstance(event, dict):
        return ["event 必须是对象"]
    issues = []
    allowed_keys = {"schema_version", "event_state", "evidence_status", "threshold",
                    "direction", "strict", "unit", "time_unit", "window", "evidence_refs"}
    if set(event) - allowed_keys:
        issues.append(f"event 含未知字段 {sorted(set(event) - allowed_keys)}")
    if claim.get("claim_type") != "threshold_event":
        issues.append("event 只用于 threshold_event claim")
    if type(event.get("schema_version")) is not int or event["schema_version"] != 1:
        issues.append("event.schema_version 必须为 1")
    state = event.get("event_state")
    status = event.get("evidence_status")
    if state is not None and (not isinstance(state, str) or state not in EVENT_STATES):
        issues.append("event.event_state 必须为 occurred/not_observed/initially_satisfied 或 null")
    if not isinstance(status, str) or status not in EVIDENCE_STATUSES:
        issues.append("event.evidence_status 必须为 sufficient/insufficient/unverified")
    if status == "sufficient" and state is None:
        issues.append("充分事件证据必须声明 event_state")
    if not _number(event.get("threshold")):
        issues.append("event.threshold 必须是有限数值")
    if not isinstance(event.get("direction"), str) or event["direction"] not in {"above", "below"}:
        issues.append("event.direction 必须为 above/below")
    if type(event.get("strict")) is not bool:
        issues.append("event.strict 必须为布尔值")
    for key in ("unit", "time_unit"):
        if not isinstance(event.get(key), str) or not event[key].strip():
            issues.append(f"event.{key} 必须明确声明单位，无量纲用 1")
    window = event.get("window")
    if (not isinstance(window, dict) or not _number(window.get("start"))
            or not _number(window.get("end")) or window["end"] <= window["start"]):
        issues.append("event.window 必须有有限且严格递增的 start/end")
    elif set(window) != {"start", "end"}:
        issues.append("event.window 只接受 start/end")
    allowed = {str(ref.get("bundle")) for ref in claim.get("evidence_refs") or []
               if isinstance(ref, dict)}
    refs = event.get("evidence_refs")
    if not isinstance(refs, list) or not refs:
        issues.append("event.evidence_refs 必须列出 bundle/time/value")
    else:
        seen = set()
        for index, ref in enumerate(refs):
            if not isinstance(ref, dict):
                issues.append(f"event.evidence_refs[{index}] 必须为对象")
                continue
            if set(ref) != {"bundle", "time", "value"}:
                issues.append(f"event.evidence_refs[{index}] 只接受 bundle/time/value")
            bundle = ref.get("bundle")
            if (not isinstance(bundle, str) or not _BUNDLE.fullmatch(bundle)
                    or bundle not in allowed):
                issues.append(f"event.evidence_refs[{index}].bundle 必须在 claim 证据引用内")
            for key in ("time", "value"):
                if not isinstance(ref.get(key), str) or not ref[key].strip():
                    issues.append(f"event.evidence_refs[{index}].{key} 必须是字段名")
            key = tuple(str(ref.get(name)) for name in ("bundle", "time", "value"))
            if key in seen:
                issues.append("event.evidence_refs 不得重复")
            seen.add(key)
    return issues


def evidence_set_issues(claim: dict) -> list[str]:
    """Permit explicit grouped concatenation while keeping row identities."""
    if "evidence_sets" not in claim:
        return []
    sets = claim["evidence_sets"]
    refs = claim.get("evidence_refs") or []
    if not isinstance(sets, list) or not sets:
        return ["evidence_sets 必须是非空数组"]
    issues = []
    for index, item in enumerate(sets):
        tag = f"evidence_sets[{index}]"
        if not isinstance(item, dict):
            issues.append(f"{tag} 必须是对象")
            continue
        if set(item) != {"schema_version", "mode", "refs", "sample_id"}:
            issues.append(f"{tag} 只接受 schema_version/mode/refs/sample_id")
        if type(item.get("schema_version")) is not int or item["schema_version"] != 1:
            issues.append(f"{tag}.schema_version 必须为 1")
        if item.get("mode") != "concat_grouped":
            issues.append(f"{tag}.mode 必须为 concat_grouped")
        indices = item.get("refs")
        if (not isinstance(indices, list) or len(indices) < 2
                or any(type(i) is not int or i < 0 or i >= len(refs) for i in indices)
                or len(indices) != len(set(indices))):
            issues.append(f"{tag}.refs 必须引用至少两个不同 evidence_refs 下标")
        if not isinstance(item.get("sample_id"), str) or not item["sample_id"].strip():
            issues.append(f"{tag}.sample_id 必须明确样本身份字段")
    return issues
