"""On-demand read-only arbitrator for cross-zone disputes and round-cap halts."""
from __future__ import annotations

import json
import os
import re
from datetime import datetime
from pathlib import Path

from lib.validators.content_quality import (
    ZONE_NAMES,
    ZONE_OF,
    is_cross_zone_backward,
    stage_zone,
)

VERDICTS = {"DISMISS_FALSE_POSITIVE", "LOCAL_REPAIR", "ESCALATE_HUMAN"}
LOG_REL = "reports/ARBITRATION_LOG.json"

_FORBIDDEN_FILES = {".env", "README.md", "AGENTS.md"}


def should_arbitrate(pending: dict | None) -> bool:
    """Return True when a halt should trigger on-demand read-only arbitration."""
    if not isinstance(pending, dict):
        return False
    reason = str(pending.get("reason") or "")
    if reason == "prior_gate_miss_requires_human" or pending.get("prior_gate_miss"):
        return True
    if pending.get("hold_for_user") and (
        pending.get("prior_gate_miss_target")
        or str(pending.get("stage") or "") in {"mathproof", "cross", "rubric", "verify", "figreview"}
    ):
        return True
    if "已达上限" in reason or "fix_rounds" in reason or "fix_unresolved" in reason:
        return True
    return False


def _safe_excerpt(path: Path, max_chars: int = 1800) -> str:
    if path.name in _FORBIDDEN_FILES or not path.is_file():
        return ""
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "gbk", "cp936"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        text = raw.decode("utf-8", errors="replace")
    text = text.strip()
    if len(text) > max_chars:
        return text[:max_chars] + "\n...[truncated]"
    return text


def load_arbitration_log(root: Path | str) -> list[dict]:
    """Read arbitration log safely; return empty list if missing or malformed."""
    path = Path(root) / LOG_REL
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, ValueError):
        return []
    if isinstance(data, dict) and isinstance(data.get("entries"), list):
        return [row for row in data["entries"] if isinstance(row, dict)]
    if isinstance(data, list):
        return [row for row in data if isinstance(row, dict)]
    return []


def _save_arbitration_log(root: Path | str, entries: list[dict]) -> None:
    path = Path(root) / LOG_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".json.tmp.{os.getpid()}")
    payload = {"schema_version": 1, "entries": entries[-50:]}
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def append_arbitration_note(root: Path | str, stage_id: str, action: str, note: str = "") -> None:
    """Append a human/autopilot resolution note to the arbitration log."""
    entries = load_arbitration_log(root)
    entries.append({
        "at": datetime.now().isoformat(timespec="seconds"),
        "stage": str(stage_id or ""),
        "zone": stage_zone(stage_id) or "",
        "verdict": f"ACTION:{action}",
        "rationale": str(note or f"执行动作 {action}"),
        "is_redline": False,
        "local_target": None,
        "repair_hint": "",
    })
    _save_arbitration_log(root, entries)


def build_arbitration_packet(root: Path | str, pending: dict) -> dict:
    """Collect a bounded read-only evidence packet comparing upstream frozen facts vs downstream halt."""
    root = Path(root).resolve()
    sid = str(pending.get("stage") or "")
    issues = [i for i in (pending.get("issues") or []) if isinstance(i, dict)][:8]
    upstream_verdicts = {}
    reports_dir = root / "reports"
    if reports_dir.is_dir():
        for vp in sorted(reports_dir.glob("*.verdict.json")):
            try:
                vd = json.loads(vp.read_text(encoding="utf-8-sig"))
                if isinstance(vd, dict):
                    upstream_verdicts[vp.name] = {
                        "stage": vd.get("stage"),
                        "status": vd.get("status"),
                        "reason": vd.get("reason"),
                        "issues_count": len(vd.get("issues") or []),
                    }
            except (OSError, UnicodeError, ValueError):
                continue

    evidence_files = {}
    for rel in (
        "reports/TASK_CONTRACT.json",
        "reports/IMPLEMENTATION_AUDIT.json",
        "reports/CLAIMS.json",
        "results/registry.json",
        "reports/ROBUSTNESS_REPORT.md",
        "reports/FIGURE_REVIEW_REPORT.md",
    ):
        excerpt = _safe_excerpt(root / rel, max_chars=1400)
        if excerpt:
            evidence_files[rel] = excerpt

    return {
        "stage": sid,
        "zone": stage_zone(sid),
        "zone_name": ZONE_NAMES.get(stage_zone(sid) or "", ""),
        "reason": str(pending.get("reason") or ""),
        "prior_gate_miss_target": pending.get("prior_gate_miss_target"),
        "prior_gate_miss_zone": pending.get("prior_gate_miss_zone"),
        "issues": issues,
        "upstream_verdicts": upstream_verdicts,
        "evidence_files": evidence_files,
    }


def _arbitration_prompt(packet: dict) -> str:
    return (
        "你是数学建模流水线的只读跨域仲裁器（Arbitrator）。\n"
        "严格禁止修改任何文件。你只能根据下方提供的上游冻结证据与当前门禁质疑，"
        "判断该质疑属于以下哪一种，并输出**严格 JSON**（不要输出多余解释）：\n"
        "1. DISMISS_FALSE_POSITIVE：上游冻结证据已明确认证或事实源正确，当前下游门禁误判/越界。\n"
        "2. LOCAL_REPAIR：上游事实源正确，仅论文表述/引用/版式在本域（或相邻修复位 fix）可定点修正；\n"
        "   - 若在 Z4(cross/rubric) 或 Z5(verify 纯文字小修)，local_target 可填 \"fix\"；\n"
        "   - 若在 Z5(verify 版式/交付) 可填 \"format\"；若在 Z3(mathproof) 可填 \"write\"。\n"
        "   - 绝不允许填 Z1/Z2 的跨前域目标（如 code/analysis/drawio）。\n"
        "3. ESCALATE_HUMAN：上游冻结事实源本身存在真硬伤或无法判定。\n"
        "   - 若属合规红线/数据造假/物理矛盾，设 is_redline=true；\n"
        "   - 若仅影响局部解释且可诚实披露降级继续，设 is_redline=false。\n\n"
        "输出 JSON Schema：\n"
        '{"verdict": "DISMISS_FALSE_POSITIVE|LOCAL_REPAIR|ESCALATE_HUMAN", '
        '"is_redline": false, '
        '"local_target": "fix|format|write|null", '
        '"repair_hint": "给本域修复的具体要求（可为空）", '
        '"rationale": "一句中文裁决理由"}\n\n'
        f"仲裁数据包：\n{json.dumps(packet, ensure_ascii=False, indent=2)}"
    )


def _extract_json_obj(raw: str) -> dict | None:
    raw = str(raw or "").strip()
    if not raw:
        return None
    try:
        obj = json.loads(raw)
        return obj if isinstance(obj, dict) else None
    except ValueError:
        pass
    m = re.search(r"\{[\s\S]*\}", raw)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
        return obj if isinstance(obj, dict) else None
    except ValueError:
        return None


def parse_arbitration_response(raw_text: str, stage_id: str) -> dict:
    """Validate LLM arbitration JSON; enforce zone-boundary safety."""
    obj = _extract_json_obj(raw_text)
    if not isinstance(obj, dict):
        return {
            "verdict": "ESCALATE_HUMAN",
            "is_redline": True,
            "local_target": None,
            "repair_hint": "",
            "rationale": "仲裁响应非有效 JSON，已保守转交人工。",
        }
    verdict = str(obj.get("verdict") or "").strip().upper()
    if verdict not in VERDICTS:
        return {
            "verdict": "ESCALATE_HUMAN",
            "is_redline": True,
            "local_target": None,
            "repair_hint": "",
            "rationale": f"仲裁 verdict={verdict!r} 非法，已保守转交人工。",
        }
    is_redline = bool(obj.get("is_redline"))
    local_target = obj.get("local_target")
    if local_target is not None:
        local_target = str(local_target).strip()
        if not local_target or local_target.lower() == "null":
            local_target = None
    rationale = str(obj.get("rationale") or "").strip() or f"仲裁裁决：{verdict}"
    repair_hint = str(obj.get("repair_hint") or "").strip()

    if verdict == "LOCAL_REPAIR":
        allowed_same_or_adj = (
            local_target in ZONE_OF
            and not is_cross_zone_backward(stage_id, local_target, allow_verify_to_fix=True)
            and local_target in {"fix", "format", "write", "drawio"}
        )
        if not allowed_same_or_adj:
            return {
                "verdict": "ESCALATE_HUMAN",
                "is_redline": True,
                "local_target": None,
                "repair_hint": "",
                "rationale": (
                    f"仲裁建议的修复目标 {local_target!r} 越出 {stage_zone(stage_id) or stage_id} "
                    f"域边界，已拒绝跨域回退并转人工。"
                ),
            }
    return {
        "verdict": verdict,
        "is_redline": is_redline,
        "local_target": local_target if verdict == "LOCAL_REPAIR" else None,
        "repair_hint": repair_hint if verdict == "LOCAL_REPAIR" else "",
        "rationale": rationale,
    }


def run_arbitration(root: Path | str, pending: dict, *, call_llm=None) -> dict:
    """Run read-only arbitration on a pending halt and persist the decision log."""
    root = Path(root).resolve()
    sid = str((pending or {}).get("stage") or "")
    packet = build_arbitration_packet(root, pending or {})
    if call_llm is None:
        result = {
            "verdict": "ESCALATE_HUMAN",
            "is_redline": True,
            "local_target": None,
            "repair_hint": "",
            "rationale": "未提供只读仲裁调用器，已转交人工确认。",
        }
    else:
        try:
            raw = call_llm(_arbitration_prompt(packet))
            result = parse_arbitration_response(raw, sid)
        except Exception as exc:  # noqa: BLE001
            result = {
                "verdict": "ESCALATE_HUMAN",
                "is_redline": True,
                "local_target": None,
                "repair_hint": "",
                "rationale": f"只读仲裁调用失败（{type(exc).__name__}: {exc}），已转交人工。",
            }

    record = {
        "at": datetime.now().isoformat(timespec="seconds"),
        "stage": sid,
        "zone": stage_zone(sid) or "",
        "reason": str((pending or {}).get("reason") or ""),
        **result,
    }
    entries = load_arbitration_log(root)
    entries.append(record)
    _save_arbitration_log(root, entries)
    return record
