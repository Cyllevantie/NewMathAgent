"""Controlled multimodal message bus with optional round cap and 3 routing paths."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from core.contracts.schemas import BusMessage, utc_now_iso
from core.orchestrator.recovery import RecoveryDecision, choose_recovery_level
from core.orchestrator.session_registry import SessionRegistry
from core.runner.keepalive import post_mailbox_message
from core.workspace.paths import WorkspacePaths

MAX_ALLOWED_ROUNDS = 0


class RoundLimitExceededError(RuntimeError):
    """Raised only when an explicit positive max_rounds cap is exceeded."""


@dataclass(frozen=True)
class DeliveryRoute:
    """Resolved delivery action for a multimodal message."""

    channel: Literal["same_session_mcp", "running_mailbox", "resume_session"]
    message: BusMessage
    recovery: RecoveryDecision | None = None
    delta_prompt: str = ""
    mailbox_path: str = ""


class MessageBus:
    """Routes structured multimodal repair packages between orchestrator, gates, and worker agents."""

    def __init__(self, ws: WorkspacePaths, registry: SessionRegistry | None = None) -> None:
        self.ws = ws
        self.registry = registry or SessionRegistry(ws)
        self._log_file = ws.tmp_dir / "message_bus.jsonl"

    def _append_log(self, msg: BusMessage) -> None:
        self._log_file.parent.mkdir(parents=True, exist_ok=True)
        with self._log_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(msg.model_dump(mode="json"), ensure_ascii=False) + "\n")

    def history(self, *, recipient_agent: str | None = None, unit: str | None = None) -> list[BusMessage]:
        """Read logged multimodal messages optionally filtered by recipient or unit."""
        if not self._log_file.is_file():
            return []
        out: list[BusMessage] = []
        for line in self._log_file.read_text(encoding="utf-8", errors="replace").splitlines():
            s = line.strip()
            if not s:
                continue
            try:
                msg = BusMessage.model_validate_json(s)
            except ValueError:
                continue
            if recipient_agent and msg.recipient_agent != recipient_agent:
                continue
            if unit and msg.unit != unit:
                continue
            out.append(msg)
        return out

    def count_rounds(self, recipient_agent: str, artifact_key: str = "") -> int:
        """Count previous repair rounds dispatched to a recipient (optionally scoped to one artifact)."""
        count = 0
        for msg in self.history(recipient_agent=recipient_agent):
            if msg.kind in ("repair_ticket", "figure_feedback"):
                msg_art = str(msg.payload.get("repair_run_id") or msg.payload.get("artifact_path") or "")
                if not artifact_key or msg_art == artifact_key:
                    count += 1
        return count

    def dispatch(
        self,
        *,
        sender_agent: str,
        recipient_agent: str,
        unit: str,
        kind: Literal["repair_ticket", "figure_feedback", "user_intervention", "heartbeat", "status"],
        payload: dict[str, Any],
        attachments: list[str] | None = None,
        max_rounds: int = MAX_ALLOWED_ROUNDS,
        same_session: bool = False,
        running_task_id: str = "",
        engine_mode: str = "custom",
        rapid_refill: bool = False,
    ) -> DeliveryRoute:
        """Validate any explicit round cap, log the message, and select one of the 3 delivery channels."""
        bounded_max = max(0, int(max_rounds or 0))
        artifact_key = str(payload.get("repair_run_id") or payload.get("artifact_path") or "")
        prior_rounds = self.count_rounds(recipient_agent, artifact_key)
        next_round = prior_rounds + 1
        if kind in ("repair_ticket", "figure_feedback") and bounded_max > 0 and next_round > bounded_max:
            raise RoundLimitExceededError(
                f"Round cap reached for {recipient_agent} ({artifact_key or unit}): "
                f"round {next_round} exceeds max_rounds={bounded_max}."
            )

        msg = BusMessage(
            message_id=f"msg_{uuid.uuid4().hex[:10]}",
            sender_agent=sender_agent,
            recipient_agent=recipient_agent,
            unit=unit,
            kind=kind,
            payload=dict(payload),
            attachments=list(attachments or []),
            round_index=next_round,
            max_rounds=bounded_max,
            created_at=utc_now_iso(),
            consumed=same_session,
        )
        self._append_log(msg)

        # Path 1: Same active session via inline MCP image + JSON payload.
        if same_session:
            return DeliveryRoute(channel="same_session_mcp", message=msg)

        # Path 2: Target agent is actively executing a background wait loop -> deliver via mailbox.
        rec = self.registry.get(recipient_agent)
        if running_task_id or (rec is not None and rec.status == "running"):
            mb_target = running_task_id or recipient_agent
            mb_path = post_mailbox_message(
                self.ws.mailbox_dir,
                mb_target,
                {
                    "message_id": msg.message_id,
                    "from_agent": sender_agent,
                    "kind": kind,
                    "round": next_round,
                    "attachments": msg.attachments,
                    "payload": msg.payload,
                },
            )
            return DeliveryRoute(channel="running_mailbox", message=msg, mailbox_path=str(mb_path))

        # Path 3: Idle/completed session -> route through 3-tier recovery for targeted --resume or HANDOFF.
        decision = choose_recovery_level(rec, engine_mode=engine_mode, rapid_refill=rapid_refill)
        delta_prompt = format_repair_delta_prompt(msg)
        return DeliveryRoute(
            channel="resume_session",
            message=msg,
            recovery=decision,
            delta_prompt=delta_prompt,
        )


def format_repair_delta_prompt(msg: BusMessage) -> str:
    """Build a compact 1-2 KB multimodal repair delta prompt for targeted --resume wake-up."""
    lines = [
        f"[REPAIR_DISPATCH id={msg.message_id} round={msg.round_index}"
        + (f"/{msg.max_rounds}]" if msg.max_rounds > 0 else "]"),
        f"from: {msg.sender_agent} -> to: {msg.recipient_agent} ({msg.unit})",
    ]
    artifact = msg.payload.get("artifact_path")
    if artifact:
        lines.append(f"artifact: {artifact}")
    summary = msg.payload.get("summary")
    if summary:
        lines.append(f"summary: {summary}")
    if msg.attachments:
        lines.append("image_attachments (inspect with mcp_view_figure):")
        for att in msg.attachments[:6]:
            lines.append(f"  - {att}")
    issues = msg.payload.get("issues") or []
    if issues:
        lines.append("issues:")
        for iss in issues[:10]:
            if isinstance(iss, dict):
                lines.append(
                    f"  - [{iss.get('severity', 'major')}] {iss.get('code', '')} "
                    f"{iss.get('location', '')}: {iss.get('description', iss.get('fix', ''))}"
                )
                if iss.get("suggestion"):
                    lines.append("    建议核查：" + str(iss["suggestion"])[:300])
            else:
                lines.append(f"  - {iss}")
        if len(issues) > 10:
            lines.append("  - 其余问题（详见完整票据）：" + "、".join(
                str(i.get("code", "")) if isinstance(i, dict) else str(i)[:80] for i in issues[10:]
            ))
    if msg.unit == "U2" and msg.kind == "repair_ticket":
        lines.append(
            "复核要求：若改动、移动或重写任何 `eq:<scope>:<name>` 推导块，必须重新调用 "
            "mcp_verify_derivation（必要时 mcp_check_dimensions/mcp_check_property）由工具重写核验记录，"
            "禁止保留旧哈希或手填核验章。"
        )
        lines.append(
            "同步要求：同一缺陷常在账本、MODEL_PROBES、U2_DIGEST、shared_symbols 或 q*.md 的多个位置重复出现。"
            "按缺陷的语义在全部相关文件里检索并同步修正；只需优先改第一处，但必须通查其余位置，"
            "不得只改工单点名的那一处。评审建议若与账本/题面不一致，先用工具核实再采纳，不要盲从。"
        )
        lines.append(
            "假设重审要求：若连续返修仍存在物理矛盾、越界异常或依赖题面未给参数的高敏感结论，"
            "停止在旧建模路径上继续叠加补丁，先回查输入离散/保持口径、守恒律与初边值，"
            "并在 MODEL_PROBES.json 的 candidate_comparisons 中运行至少 2 组候选方案对照后再定案。"
        )
    lines.append("Fix only the reported issues within the allowed scope and re-verify.")
    return "\n".join(lines)
