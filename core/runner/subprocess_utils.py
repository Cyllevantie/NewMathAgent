"""Pipe-deadlock-free cancellable subprocess execution helper."""

from __future__ import annotations

import os
import subprocess
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from core.orchestrator.errors import UnitCancelledError
from core.runner.task_registry import register_owned_process_group, terminate_pid_tree


def run_cancellable_subprocess(
    cmd: Sequence[str],
    *,
    cwd: Path | str,
    env: Mapping[str, str],
    timeout_s: float,
    cancel_event: threading.Event | None = None,
    on_process_start: Callable[[int], None] | None = None,
    on_process_exit: Callable[[int], None] | None = None,
    cancel_message: str = "操作已取消",
) -> tuple[int, str, str]:
    """Run a child process while continuously draining stdout/stderr to avoid pipe deadlocks.

    A lightweight watcher thread monitors ``cancel_event`` and ``timeout_s`` and terminates the
    process tree via ``terminate_pid_tree`` while the caller blocks in ``proc.communicate()``.
    """
    popen_kwargs: dict[str, object] = {
        "cwd": str(cwd),
        "env": dict(env),
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
    }
    if os.name == "nt":
        popen_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        popen_kwargs["start_new_session"] = True

    proc = subprocess.Popen(list(cmd), **popen_kwargs)  # type: ignore[call-overload]
    if os.name != "nt":
        register_owned_process_group(proc.pid)
    if on_process_start is not None:
        on_process_start(int(proc.pid))

    done = threading.Event()
    state = {"cancelled": False, "timed_out": False}
    deadline = time.monotonic() + max(0.1, float(timeout_s))

    def _watch() -> None:
        while not done.wait(0.05):
            if cancel_event is not None and cancel_event.is_set():
                state["cancelled"] = True
                terminate_pid_tree(proc.pid)
                return
            if time.monotonic() >= deadline:
                state["timed_out"] = True
                terminate_pid_tree(proc.pid)
                return

    watcher = threading.Thread(target=_watch, name=f"subproc-watch-{proc.pid}", daemon=True)
    watcher.start()
    try:
        stdout_text, stderr_text = proc.communicate()
    finally:
        done.set()
        watcher.join(timeout=1.0)
        if on_process_exit is not None:
            on_process_exit(int(proc.pid))

    if state["cancelled"] or (cancel_event is not None and cancel_event.is_set()):
        raise UnitCancelledError(cancel_message)
    if state["timed_out"]:
        raise subprocess.TimeoutExpired(list(cmd), timeout_s, output=stdout_text, stderr=stderr_text)
    return int(proc.returncode or 0), stdout_text or "", stderr_text or ""
