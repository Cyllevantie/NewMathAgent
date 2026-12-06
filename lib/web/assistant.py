"""Read-only global project assistant: compact snapshot, sandboxed file snippets, and whitelisted actions."""
from __future__ import annotations

import json
import math
import os
import re
from pathlib import Path

from lib.web.content_quality import ZONES, ZONE_NAMES, stage_zone

_FORBIDDEN_NAMES = {".env", "README.md", "AGENTS.md"}
_ALLOWED_EXTS = {".md", ".txt", ".json", ".tex", ".py", ".csv", ".log"}
_ALLOWED_DECISION_ACTIONS = {"dismiss", "local_fix", "disclose", "retry", "rollback", "extend"}

DEFAULT_CONTEXT_BUDGET_TOKENS = int(os.environ.get("ASSISTANT_CONTEXT_BUDGET_TOKENS", "16000") or 16000)
COMPACT_THRESHOLD_RATIO = 0.50
RECENT_TURNS_KEEP = 4
MAX_SUMMARY_CHARS = 1800


def estimate_tokens(text: str) -> int:
    """Lightweight token estimator for mixed CJK and ASCII text."""
    s = str(text or "")
    if not s:
        return 0
    cjk = sum(1 for ch in s if "\u4e00" <= ch <= "\u9fff" or "\u3000" <= ch <= "\u303f")
    other = len(s) - cjk
    return int(math.ceil(cjk * 1.0 + other / 3.5))


def _normalize_history(history: list | None) -> list[dict]:
    rows = []
    for h in (history or []):
        if isinstance(h, dict) and h.get("role") in {"user", "assistant"}:
            content = str(h.get("content") or "").strip()
            if content:
                rows.append({"role": h["role"], "content": content[:2000]})
    return rows


def _extractive_compact(turns: list[dict], prior_summary: str, max_chars: int = MAX_SUMMARY_CHARS) -> str:
    parts = []
    if prior_summary.strip():
        parts.append(f"[早期摘要]\n{prior_summary.strip()}")
    lines = []
    for t in turns:
        role_lbl = "用户" if t["role"] == "user" else "助手"
        snippet = re.sub(r"\s+", " ", t["content"]).strip()[:180]
        lines.append(f"- {role_lbl}: {snippet}")
    if lines:
        parts.append("[压缩对话]\n" + "\n".join(lines))
    merged = "\n".join(parts).strip()
    if len(merged) > max_chars:
        return merged[-max_chars:]
    return merged


def compact_history(
    history: list[dict],
    summary: str = "",
    *,
    call_llm=None,
    max_summary_chars: int = MAX_SUMMARY_CHARS,
) -> tuple[str, list[dict], bool]:
    """Compress older conversation turns into a concise summary while keeping recent turns."""
    turns = _normalize_history(history)
    if not turns:
        return str(summary or "")[:max_summary_chars], [], False
    split_at = len(turns) - RECENT_TURNS_KEEP if len(turns) > RECENT_TURNS_KEEP else max(1, len(turns) // 2)
    older = turns[:split_at]
    recent = turns[split_at:]
    prior = str(summary or "").strip()

    if call_llm is not None:
        turns_text = "\n".join(
            f"{'用户' if t['role'] == 'user' else '助手'}: {t['content'][:500]}"
            for t in older
        )
        compact_prompt = (
            "请把以下「全局项目助手」的早期对话压缩成一份简洁中文记忆摘要（不超过 500 字），\n"
            "必须保留：已确认的结论、涉及的阶段 ID（如 Z1-Z5 / mathproof / cross / verify）、\n"
            "阻塞项/仲裁结果及待执行的受控动作。不要输出寒暄或格式套话。\n\n"
            + (f"此前摘要：\n{prior}\n\n" if prior else "")
            + f"待压缩对话：\n{turns_text}"
        )
        try:
            res = str(call_llm(compact_prompt) or "").strip()
            if res:
                return res[:max_summary_chars], recent, True
        except Exception:  # noqa: BLE001
            pass

    return _extractive_compact(older, prior, max_chars=max_summary_chars), recent, True


def read_project_snippet(root: Path | str, rel_path: str, max_chars: int = 3200) -> str | None:
    """Safely read a bounded text excerpt inside project root; blocks .env, README.md, and traversal."""
    root = Path(root).resolve()
    rel = str(rel_path or "").strip().replace("\\", "/")
    if not rel or rel.startswith("/") or ".." in rel.split("/"):
        return None
    target = (root / rel).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        return None
    if target.name in _FORBIDDEN_NAMES or target.name.startswith(".env"):
        return None
    if not target.is_file() or target.suffix.lower() not in _ALLOWED_EXTS:
        return None
    raw = target.read_bytes()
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


def build_project_snapshot(root: Path | str, state_dict: dict, board_dict: dict) -> dict:
    """Build a compact global project overview for the assistant drawer."""
    root = Path(root).resolve()
    stages_map = state_dict.get("stages") or {}
    zones = []
    for zid, label, sids in ZONES:
        done = sum(1 for s in sids if str(stages_map.get(s, "")).startswith("done"))
        zones.append({
            "id": zid,
            "label": label,
            "stages": {s: stages_map.get(s, "idle") for s in sids},
            "done": done,
            "total": len(sids),
            "complete": done == len(sids),
        })

    pending = state_dict.get("pending")
    pending_summary = None
    if isinstance(pending, dict):
        pending_summary = {
            "stage": pending.get("stage"),
            "zone": pending.get("zone") or stage_zone(pending.get("stage")),
            "kind": pending.get("kind"),
            "status": pending.get("status"),
            "reason": pending.get("reason"),
            "recommended": pending.get("recommended"),
            "hold_for_user": bool(pending.get("hold_for_user")),
            "prior_gate_miss": bool(pending.get("prior_gate_miss")),
            "prior_gate_miss_target": pending.get("prior_gate_miss_target"),
            "actions": list(pending.get("actions") or []),
            "issues_count": len(pending.get("issues") or []),
            "issues_preview": [
                {
                    "id": i.get("id"),
                    "category": i.get("category"),
                    "severity": i.get("severity"),
                    "evidence": str(i.get("evidence") or "")[:180],
                }
                for i in (pending.get("issues") or [])[:5]
                if isinstance(i, dict)
            ],
            "arbitration": pending.get("arbitration"),
        }

    claims_summary = []
    claims_path = root / "reports" / "CLAIMS.json"
    if claims_path.is_file():
        try:
            cdata = json.loads(claims_path.read_text(encoding="utf-8-sig"))
            rows = cdata.get("claims") if isinstance(cdata, dict) else cdata
            if isinstance(rows, list):
                for row in rows[:12]:
                    if isinstance(row, dict):
                        claims_summary.append({
                            "id": row.get("id"),
                            "status": row.get("status"),
                            "statement": str(row.get("statement") or row.get("text") or "")[:120],
                        })
        except (OSError, UnicodeError, ValueError):
            pass

    report_files = []
    if (root / "reports").is_dir():
        report_files = sorted(
            f"reports/{p.name}"
            for p in (root / "reports").iterdir()
            if p.is_file() and p.suffix.lower() in {".md", ".json"}
        )[:30]
    figure_files = []
    if (root / "figures").is_dir():
        figure_files = sorted(
            f"figures/{p.name}"
            for p in (root / "figures").iterdir()
            if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".svg", ".pdf"}
        )[:20]

    cols = (board_dict or {}).get("columns") or {}
    return {
        "running": bool(state_dict.get("running")),
        "cur": state_dict.get("cur"),
        "autopilot": bool(state_dict.get("autopilot")),
        "run_completed": bool(state_dict.get("run_completed")),
        "progress": state_dict.get("progress") or {},
        "zones": zones,
        "pending": pending_summary,
        "board_counts": (board_dict or {}).get("counts") or {},
        "blocked_cards": [
            {"id": c.get("id"), "stage": c.get("stage_id"), "summary": c.get("summary")}
            for c in (cols.get("blocked") or [])[:8]
            if isinstance(c, dict)
        ],
        "arbitrations": list((board_dict or {}).get("arbitrations") or [])[-5:],
        "claims_summary": claims_summary,
        "report_files": report_files,
        "figure_files": figure_files,
    }


def sanitize_actions(raw_actions: list | None, pending: dict | None) -> list[dict]:
    """Filter suggested assistant actions to the strict safe whitelist."""
    if not isinstance(raw_actions, list):
        return []
    safe = []
    pend_sid = str((pending or {}).get("stage") or "")
    for item in raw_actions[:5]:
        if not isinstance(item, dict):
            continue
        atype = str(item.get("type") or "").strip()
        label = str(item.get("label") or "").strip()[:48]
        if atype == "open_board":
            safe.append({"type": "open_board", "label": label or "打开门禁看板"})
        elif atype == "open_file":
            rel = str(item.get("path") or "").strip().replace("\\", "/")
            if rel and ".." not in rel.split("/") and not rel.startswith("/") and Path(rel).name not in _FORBIDDEN_NAMES:
                safe.append({"type": "open_file", "path": rel, "label": label or f"查看 {Path(rel).name}"})
        elif atype == "arbitrate":
            if pending:
                safe.append({"type": "arbitrate", "label": label or "运行只读仲裁"})
        elif atype == "redo":
            stg = str(item.get("stage") or "").strip()
            if stg:
                safe.append({"type": "redo", "stage": stg, "label": label or f"从 {stg} 重跑"})
        elif atype == "decision":
            act = str(item.get("action") or "").strip()
            if act not in _ALLOWED_DECISION_ACTIONS or not pending:
                continue
            tgt = item.get("stage")
            tgt_s = str(tgt).strip() if tgt else None
            # 禁止小助手在建议动作里自动把后序域退回 Z1/Z2，除非标注需人工确认的重跑
            if act == "rollback" and tgt_s and pend_sid:
                src_z = stage_zone(pend_sid)
                tgt_z = stage_zone(tgt_s)
                if src_z and tgt_z and src_z != tgt_z:
                    continue
            safe.append({
                "type": "decision",
                "action": act,
                "stage": tgt_s,
                "note": str(item.get("note") or "")[:300],
                "label": label or f"执行 {act}",
            })
    return safe


def _extract_actions(reply: str) -> tuple[str, list]:
    m = re.search(r"```json-actions\s*([\s\S]*?)```", reply)
    if not m:
        return reply.strip(), []
    clean_text = (reply[:m.start()] + reply[m.end():]).strip()
    try:
        parsed = json.loads(m.group(1).strip())
    except ValueError:
        return clean_text, []
    return clean_text, (parsed if isinstance(parsed, list) else [])


def _build_prompt(
    snapshot: dict,
    snippets: dict,
    cur_summary: str,
    cur_history: list[dict],
    msg: str,
) -> str:
    hist_rows = [
        f"{h['role']}: {h['content'][:800]}"
        for h in cur_history
    ]
    return (
        "你是 NewMathAgent 的「全局项目助手」（只读诊断 + 受控动作顾问）。\n"
        "纪律：绝对不要修改任何文件；不要建议跨域自动回退 Z1/Z2；\n"
        "请用简洁中文回答用户问题，给出清晰判断与依据。\n"
        "如有可执行的下一步安全动作，可在回复末尾附一段 ```json-actions ... ``` 数组（最多 4 项），\n"
        "仅允许以下类型：\n"
        '- {"type":"open_board","label":"打开门禁看板"}\n'
        '- {"type":"open_file","path":"reports/xxx.md","label":"查看报告"}\n'
        '- {"type":"arbitrate","label":"运行只读仲裁"}\n'
        '- {"type":"decision","action":"dismiss|local_fix|disclose|retry|extend","stage":"fix","note":"...","label":"..."}\n\n'
        f"五类阶段域：{json.dumps(ZONE_NAMES, ensure_ascii=False)}\n"
        f"项目实时快照：\n{json.dumps(snapshot, ensure_ascii=False, indent=2)}\n\n"
        + (f"相关文件节选：\n{json.dumps(snippets, ensure_ascii=False, indent=2)}\n\n" if snippets else "")
        + (f"压缩对话记忆：\n{cur_summary}\n\n" if cur_summary else "")
        + (f"近期对话：\n" + "\n".join(hist_rows) + "\n\n" if hist_rows else "")
        + f"用户提问：{msg}"
    )


def ask_assistant(
    root: Path | str,
    message: str,
    history: list | None,
    state_dict: dict,
    board_dict: dict,
    *,
    summary: str = "",
    context_budget_tokens: int | None = None,
    focus_files: list[str] | None = None,
    call_llm=None,
) -> dict:
    """Answer user questions about global project status with read-only context, 50% auto-compaction, and safe action cards."""
    root = Path(root).resolve()
    msg = str(message or "").strip()
    cur_summary = str(summary or "").strip()
    cur_history = _normalize_history(history)
    budget = max(400, int(context_budget_tokens or DEFAULT_CONTEXT_BUDGET_TOKENS))
    snapshot = build_project_snapshot(root, state_dict, board_dict)
    if not msg:
        return {
            "ok": False,
            "reply": "请输入问题。",
            "actions": [],
            "snapshot": snapshot,
            "compacted": False,
            "summary": cur_summary,
            "history": cur_history,
            "context": {
                "used_tokens": 0,
                "budget_tokens": budget,
                "ratio": 0.0,
                "threshold": COMPACT_THRESHOLD_RATIO,
                "compacted": False,
            },
        }

    snippets = {}
    for rel in (focus_files or [])[:4]:
        txt = read_project_snippet(root, rel)
        if txt:
            snippets[rel] = txt
    # 若当前卡在黄灯，自动附带当前阶段报告的节选（只读）
    pend = state_dict.get("pending")
    if isinstance(pend, dict) and pend.get("report"):
        rep = str(pend["report"])
        rep_rel = rep if rep.startswith("paper") else f"reports/{rep}"
        if rep_rel not in snippets:
            txt = read_project_snippet(root, rep_rel, max_chars=2000)
            if txt:
                snippets[rep_rel] = txt

    prompt = _build_prompt(snapshot, snippets, cur_summary, cur_history, msg)
    used_tokens = estimate_tokens(prompt)
    compacted = False

    # 上下文超过一半（50%）时自动压缩早期对话与冗余片段，防止输出截断或上下文爆满
    if used_tokens / budget > COMPACT_THRESHOLD_RATIO:
        if cur_history:
            cur_summary, cur_history, _ = compact_history(cur_history, cur_summary, call_llm=call_llm)
            compacted = True
            prompt = _build_prompt(snapshot, snippets, cur_summary, cur_history, msg)
            used_tokens = estimate_tokens(prompt)
        if used_tokens / budget > COMPACT_THRESHOLD_RATIO and snippets:
            snippets = {k: (v[:900] + "\n...[compacted]") if len(v) > 900 else v for k, v in snippets.items()}
            compacted = True
            prompt = _build_prompt(snapshot, snippets, cur_summary, cur_history, msg)
            used_tokens = estimate_tokens(prompt)
        if used_tokens / budget > COMPACT_THRESHOLD_RATIO and len(cur_summary) > 1000:
            cur_summary = cur_summary[-1000:]
            compacted = True
            prompt = _build_prompt(snapshot, snippets, cur_summary, cur_history, msg)
            used_tokens = estimate_tokens(prompt)

    ctx_info = {
        "used_tokens": used_tokens,
        "budget_tokens": budget,
        "ratio": round(used_tokens / budget, 3),
        "threshold": COMPACT_THRESHOLD_RATIO,
        "compacted": compacted,
    }

    if call_llm is None:
        return {
            "ok": False,
            "reply": "只读模型调用器未就绪，请检查模型配置。",
            "actions": [],
            "snapshot": snapshot,
            "compacted": compacted,
            "summary": cur_summary,
            "history": cur_history,
            "context": ctx_info,
        }
    try:
        raw = call_llm(prompt)
    except Exception as exc:  # noqa: BLE001
        return {
            "ok": False,
            "reply": f"项目助手暂时无法调用模型：{exc}",
            "actions": [{"type": "open_board", "label": "打开门禁看板"}],
            "snapshot": snapshot,
            "compacted": compacted,
            "summary": cur_summary,
            "history": cur_history,
            "context": ctx_info,
        }

    reply_text, raw_actions = _extract_actions(raw)
    reply_final = reply_text or "已生成诊断结果。"
    actions = sanitize_actions(raw_actions, pend if isinstance(pend, dict) else None)
    next_history = list(cur_history) + [
        {"role": "user", "content": msg},
        {"role": "assistant", "content": reply_final},
    ]
    return {
        "ok": True,
        "reply": reply_final,
        "actions": actions,
        "snapshot": snapshot,
        "compacted": compacted,
        "summary": cur_summary,
        "history": next_history,
        "context": ctx_info,
    }
