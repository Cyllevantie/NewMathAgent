"""Bounded 240-second wait helper and file mailbox for prompt-cache keepalive."""

from __future__ import annotations

import json
import logging
import os
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from core.contracts.schemas import utc_now_iso
from core.runner.awake_clock import AwakeClock
from core.runner.task_registry import TaskRegistry

logger = logging.getLogger(__name__)

MAX_WAIT_SECONDS = 240
MAX_KEEPALIVES = 10
_WINDOWS_LOCK_RETRY_DELAYS = (0.02, 0.05, 0.1)


@dataclass(frozen=True)
class WaitTaskResult:
    """Compact heartbeat or completion payload returned to the model session."""

    task_id: str
    status: str
    exit_code: int | None
    elapsed_s: float
    keepalive_seq: int
    max_keepalives: int
    checkpoint: dict[str, Any] | None
    tail: str
    mailbox: list[dict[str, Any]] = field(default_factory=list)
    checkpoint_advanced: bool = False

    def to_compact_dict(self) -> dict[str, Any]:
        """Serialize into a compact payload suitable for low-token keepalive replies."""
        return {
            "task_id": self.task_id,
            "status": self.status,
            "exit_code": self.exit_code,
            "elapsed_s": round(self.elapsed_s, 2),
            "keepalive_seq": self.keepalive_seq,
            "max_keepalives": self.max_keepalives,
            "checkpoint": self.checkpoint,
            "checkpoint_advanced": self.checkpoint_advanced,
            "tail": self.tail[-1200:] if self.tail else "",
            "mailbox": self.mailbox,
        }


def _mailbox_file(mailbox_dir: Path, task_id: str) -> Path:
    safe_id = "".join(ch for ch in task_id if ch.isalnum() or ch in ("_", "-"))
    if not safe_id:
        raise ValueError(f"Invalid task_id for mailbox: {task_id!r}")
    return mailbox_dir.resolve() / f"{safe_id}.jsonl"


def post_mailbox_message(mailbox_dir: Path, task_id: str, message: dict[str, Any]) -> Path:
    """Append one JSON message to a running task's mailbox without interrupting the process."""
    mailbox_dir.mkdir(parents=True, exist_ok=True)
    target = _mailbox_file(mailbox_dir, task_id)
    envelope = {"timestamp": utc_now_iso(), **message}
    line = json.dumps(envelope, ensure_ascii=False) + "\n"
    for attempt in range(len(_WINDOWS_LOCK_RETRY_DELAYS) + 1):
        try:
            with target.open("a", encoding="utf-8") as fh:
                fh.write(line)
            return target
        except PermissionError:
            if attempt >= len(_WINDOWS_LOCK_RETRY_DELAYS):
                raise
            time.sleep(_WINDOWS_LOCK_RETRY_DELAYS[attempt])
    return target


def consume_mailbox(mailbox_dir: Path, task_id: str) -> list[dict[str, Any]]:
    """Atomically drain and return all pending mailbox messages for a task."""
    target = _mailbox_file(mailbox_dir, task_id)
    if not target.is_file():
        return []
    drain_path = target.with_name(
        f"{target.stem}.draining.{os.getpid()}.{time.time_ns()}.{uuid.uuid4().hex[:8]}.jsonl"
    )
    drained = False
    for attempt in range(len(_WINDOWS_LOCK_RETRY_DELAYS) + 1):
        try:
            os.replace(target, drain_path)
            drained = True
            break
        except FileNotFoundError:
            return []
        except PermissionError:
            if attempt < len(_WINDOWS_LOCK_RETRY_DELAYS):
                time.sleep(_WINDOWS_LOCK_RETRY_DELAYS[attempt])
            else:
                logger.warning(
                    "Mailbox %s remained locked after %d retries; deferring drain.",
                    target.name,
                    len(_WINDOWS_LOCK_RETRY_DELAYS),
                )
                return []
    if not drained:
        return []
    messages: list[dict[str, Any]] = []
    try:
        for line in drain_path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            try:
                obj = json.loads(stripped)
            except ValueError:
                continue
            if isinstance(obj, dict):
                messages.append(obj)
    finally:
        try:
            drain_path.unlink(missing_ok=True)
        except OSError:
            pass
    return messages


def wait_for_task(
    registry: TaskRegistry,
    task_id: str,
    *,
    timeout_s: float = MAX_WAIT_SECONDS,
    max_keepalives: int = MAX_KEEPALIVES,
    poll_interval_s: float = 0.25,
    mailbox_dir: Path | None = None,
    wake_on_mailbox: bool = True,
) -> WaitTaskResult:
    """Wait up to 240 awake seconds for a background task, returning a compact heartbeat on timeout."""
    bounded_timeout = min(max(0.05, float(timeout_s)), float(MAX_WAIT_SECONDS))
    bounded_max_ka = max(1, min(int(max_keepalives), MAX_KEEPALIVES))
    clock = AwakeClock()

    while True:
        rec = registry.poll_task(task_id)
        if rec.status != "running":
            inbox = consume_mailbox(mailbox_dir, task_id) if mailbox_dir else []
            return WaitTaskResult(
                task_id=task_id,
                status=rec.status,
                exit_code=rec.exit_code,
                elapsed_s=clock.elapsed(),
                keepalive_seq=rec.keepalive_seq,
                max_keepalives=bounded_max_ka,
                checkpoint=registry.read_checkpoint(task_id),
                tail=registry.read_tail(task_id, lines=20),
                mailbox=inbox,
            )

        if mailbox_dir and wake_on_mailbox:
            inbox = consume_mailbox(mailbox_dir, task_id)
            if inbox:
                checkpoint = registry.read_checkpoint(task_id)
                rec = registry.heartbeat(task_id, checkpoint, limit=bounded_max_ka, timeout=False)
                return WaitTaskResult(
                    task_id=task_id,
                    status=rec.status,
                    exit_code=rec.exit_code,
                    elapsed_s=clock.elapsed(),
                    keepalive_seq=rec.keepalive_seq,
                    max_keepalives=bounded_max_ka,
                    checkpoint=checkpoint,
                    checkpoint_advanced=rec.last_progress_seq == rec.keepalive_seq and rec.status == "running",
                    tail=registry.read_tail(task_id, lines=20),
                    mailbox=inbox,
                )

        if clock.elapsed() >= bounded_timeout:
            checkpoint = registry.read_checkpoint(task_id)
            rec = registry.heartbeat(task_id, checkpoint, limit=bounded_max_ka, timeout=True)
            inbox = consume_mailbox(mailbox_dir, task_id) if mailbox_dir else []
            return WaitTaskResult(
                task_id=task_id,
                status=rec.status,
                exit_code=rec.exit_code,
                elapsed_s=clock.elapsed(),
                keepalive_seq=rec.keepalive_seq,
                max_keepalives=bounded_max_ka,
                checkpoint=checkpoint,
                checkpoint_advanced=rec.last_progress_seq == rec.keepalive_seq and rec.status == "running",
                tail=registry.read_tail(task_id, lines=20),
                mailbox=inbox,
            )

        remaining = bounded_timeout - clock.elapsed()
        time.sleep(min(max(0.02, poll_interval_s), max(0.02, remaining)))
