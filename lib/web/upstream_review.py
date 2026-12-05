"""Track ⑩ requests for independent review without changing a gate verdict."""
from __future__ import annotations

import hashlib
import json
import re
import uuid
from datetime import datetime, timezone
from html import escape
from pathlib import Path

try:
    from content_quality import _evidence
    import implementation_contract as impl
    from workflow_quality import atomic_json
except ImportError:
    from lib.web.content_quality import _evidence
    from lib.web import implementation_contract as impl
    from lib.web.workflow_quality import atomic_json

REVIEW_REL = "reports/UPSTREAM_REVIEW_REQUESTS.json"
_SCHEMA_VERSION = 1
_START = "<!-- upstream-review:begin -->"
_END = "<!-- upstream-review:end -->"


def _read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _ledger(root, source_digest):
    path = root / REVIEW_REL
    if path.is_file():
        value = _read(path)
        if (not isinstance(value, dict) or value.get("schema_version") != _SCHEMA_VERSION
                or not isinstance(value.get("requests"), dict)):
            raise ValueError(f"{REVIEW_REL} 格式不合法")
        if value.get("source_digest") == source_digest:
            if any(not isinstance(row, dict) for row in value["requests"].values()):
                raise ValueError(f"{REVIEW_REL} 有无效复核项")
            return value
    return {"schema_version": _SCHEMA_VERSION, "source_digest": source_digest, "requests": {}}


def _timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def evidence_versions(root):
    path = Path(root) / impl.CONTRACT_REL
    if not path.is_file():
        return {}
    code = impl.code_fingerprint(root)
    if not code or not (Path(root) / "code").is_dir():
        return {}
    return {"code_fingerprint": code, "contract_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def _nonempty(value, limit):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise ValueError("复核请求字段为空或过长")
    return value.strip()


def register(root, source_digest, candidates):
    """Keep accepted requests across rollback to ⑤. The current verdict stays separate."""
    root = Path(root).resolve()
    if not candidates:
        return []
    if not isinstance(candidates, list):
        return ["upstream_review_requests 必须为数组"]
    versions = evidence_versions(root)
    contract = _read(root / impl.CONTRACT_REL) if versions else {}
    index = {row["id"] for row in contract.get("entries", [])
             if isinstance(row, dict) and isinstance(row.get("id"), str)}
    if not versions or not index:
        return ["上游复核请求缺少当前可核对的代码或实现契约"]
    ledger = _ledger(root, source_digest)
    requests = ledger["requests"]
    issues = []
    changed = False
    for candidate in candidates:
        try:
            contract_id = _nonempty(candidate["contract_id"], 64)
            if contract_id not in index:
                raise ValueError(f"契约无此项：{contract_id}")
            reason = _nonempty(candidate["reason"], 1500)
            anchor = candidate["evidence"]
            rel = Path(_nonempty(anchor["file"], 500))
            if rel.is_absolute() or ".." in rel.parts:
                raise ValueError("证据位置须为工作区相对路径")
            evidence = {"file": rel.as_posix(), "quote": _nonempty(anchor["quote"], 2000)}
            _evidence(root, [evidence])
            key = hashlib.sha256(json.dumps([contract_id, evidence, reason], ensure_ascii=False,
                                            sort_keys=True).encode("utf-8")).hexdigest()[:16]
            if key not in requests:
                requests[key] = {"id": key, "contract_id": contract_id, "reason": reason,
                                 "evidence": evidence, "opened_at": _timestamp(),
                                 "opened_against": versions, "status": "open"}
                changed = True
        except (AttributeError, KeyError, OSError, TypeError, ValueError) as exc:
            issues.append(f"跳过无法核对的上游复核请求：{exc}")
    if changed:
        atomic_json(root / REVIEW_REL, ledger)
    return issues


def apply_audit(root, source_digest):
    """Accept explicit ⑤ dispositions proven against a current independent audit entry."""
    root = Path(root).resolve()
    if not (root / REVIEW_REL).is_file() or not (root / impl.AUDIT_REL).is_file():
        return []
    ledger = _ledger(root, source_digest)
    requests = ledger["requests"]
    raw = (root / impl.AUDIT_REL).read_bytes()
    audit = json.loads(raw.decode("utf-8-sig"))
    dispositions = audit.get("upstream_review_dispositions")
    if not dispositions or not requests:
        return []
    if not isinstance(dispositions, dict):
        return ["upstream_review_dispositions 必须按复核请求 ID 登记"]
    versions = evidence_versions(root)
    if (not versions or audit.get("code_fingerprint") != versions["code_fingerprint"]
            or impl.structural_issues(root, "audit")):
        return ["⑤ 的认证缺失、过期或不完整，保留待复核请求"]
    if evidence_versions(root) != versions or (root / impl.AUDIT_REL).read_bytes() != raw:
        return ["⑤ 核对时证据版本发生变化，保留待复核请求"]
    problems = []
    changed = False
    for key, response in dispositions.items():
        if key not in requests:
            continue
        try:
            if any(response.get(name) != value for name, value in versions.items()):
                raise ValueError("处置没有绑定当前代码指纹和契约哈希")
            status = response.get("status")
            conclusion = _nonempty(response.get("conclusion"), 2000)
            request = requests[key]
            if status not in {"acknowledged", "closed"}:
                raise ValueError("⑤ 处置只能确认接手或结案")
            if status == "acknowledged" and request.get("status") == "closed" and (
                    (request.get("review") or {}).get("versions") == versions):
                continue
            entry = audit["entries"][request["contract_id"]]
            review = {"stage": "audit", "versions": versions, "conclusion": conclusion,
                      "audit_sha256": hashlib.sha256(raw).hexdigest()}
            if status == "closed":
                if entry.get("verdict") not in {"PASS", "FAIL"}:
                    raise ValueError("独立复核仍未验证，不能结案")
                review.update({"verdict": entry["verdict"], "probe": entry["independent_probe"],
                               "evidence": entry["evidence"]})
            old_review = {name: value for name, value in (request.get("review") or {}).items() if name != "at"}
            if status != request.get("status") or review != old_review:
                request.update(status=status, review={**review, "at": _timestamp()})
                changed = True
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            problems.append(f"⑤ 复核请求 {key} 保持待处理：{exc}")
    if changed:
        atomic_json(root / REVIEW_REL, ledger)
    return problems


def current_requests(root, source_digest):
    root = Path(root)
    requests = list(_ledger(root, source_digest)["requests"].values())
    versions = evidence_versions(root) if any(row.get("status") != "open" for row in requests) else {}
    current = []
    for row in requests:
        if row.get("status") in {"acknowledged", "closed"} and (
                not versions or (row.get("review") or {}).get("versions") != versions):
            row = dict(row, status="UNVERIFIED")
        current.append(row)
    return current


def write_verify_report(path, text):
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        temporary.write_text(text, encoding="utf-8")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def verify_report_text(text, requests):
    """Refresh the non-routing section. Its text does not encode a gate verdict."""
    start = text.find(_START)
    end = text.find(_END, start + len(_START)) if start != -1 else -1
    if end != -1:
        text = text[:start].rstrip() + "\n" + text[end + len(_END):].lstrip("\n")
    unresolved = [row for row in requests if row.get("status") != "closed"]
    if not unresolved:
        return text
    lines = [_START, "## 上游复核待办", "",
             "以下请求交 ⑤ 独立复核，续跑依据仍是各阶段正式裁决。", ""]
    for row in unresolved:
        if not row.get("id"):
            lines.append(f"- {escape(' '.join(row.get('reason', '').split()))}")
            continue
        status = {"acknowledged": "已接手", "UNVERIFIED": "证据版本已变，待复核"}.get(row["status"], "待复核")
        safe = lambda value: escape(" ".join(str(value).split()))
        lines.append(f"- `{safe(row['id'])}` · `{safe(row['contract_id'])}` · {status}。"
                     f"{safe(row['evidence']['file'])}。{safe(row['reason'])}")
    before, _, last = text.rstrip().rpartition("\n")
    footer = re.fullmatch(r"(?:#{1,6}\s+)?(?:(?:(?:整题|总体|最终|本阶段)(?:门禁)?(?:裁决|结论)"
                          r"|Overall verdict)\s*[:：]\s*)?(?:PASS|FAIL|REVISE|NEEDS_FIX|UNVERIFIED)",
                          last.strip(), flags=re.I)
    block = "\n".join((*lines, "", _END))
    parts = (before.rstrip(), block, last) if footer else (text.rstrip(), block)
    return "\n\n".join(part for part in parts if part) + "\n"
