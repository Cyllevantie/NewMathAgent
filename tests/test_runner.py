"""Tests for AwakeClock, TaskRegistry, keepalive mailbox, and real ZCodeRunner 2-turn --resume."""

from __future__ import annotations

import json
import sys
import threading
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from typing import Any, Callable

from loopback import local_http_server

from core.contracts.schemas import ModelProfile, ProviderConfig, ProxyConfig
from core.runner.awake_clock import AwakeClock
from core.runner.keepalive import post_mailbox_message, wait_for_task
from core.runner.profile_router import resolve_unit_route
from core.runner.task_registry import TaskRegistry
from core.runner.zcode_runner import ZCodeRunner, detect_zcode_runtime


def test_awake_clock_excludes_os_sleep_drift() -> None:
    """Verify AwakeClock discards large wall-vs-monotonic drift caused by host sleep."""
    wall_t = [1000.0]
    mono_t = [100.0]
    clock = AwakeClock(sleep_gap_s=10.0, wall_fn=lambda: wall_t[0], mono_fn=lambda: mono_t[0])

    wall_t[0] += 5.0
    mono_t[0] += 5.0
    assert abs(clock.elapsed() - 5.0) < 1e-6

    # Simulate 600s of OS sleep where wall advances 602s while monotonic advances 2s.
    wall_t[0] += 602.0
    mono_t[0] += 2.0
    assert abs(clock.elapsed() - 7.0) < 1e-6
    assert abs(clock.sleep_skipped() - 600.0) < 1e-6


def test_detect_zcode_runtime_prefers_embedded_custom_bundle() -> None:
    """Verify default runtime detection picks embedded runtime/zcode-custom/zcode-nma.cjs."""
    det = detect_zcode_runtime(env={})
    assert det.engine_mode == "custom"
    assert det.source == "embedded:zcode-nma.cjs"
    assert det.builtin_provider_config is not None
    assert det.builtin_provider_config.is_file()


def test_task_registry_and_keepalive_mailbox_lifecycle(tmp_path: Path) -> None:
    """Verify background execution, checkpoint read, mailbox wake-up, stall limit, and PID kill."""
    registry = TaskRegistry(tmp_path / "bg_tasks")
    mailbox_dir = tmp_path / "mailbox"

    # 1. Fast completing task with checkpoint write.
    fast_script = (
        "import json, os, pathlib; "
        "pathlib.Path(os.environ['NMA_CHECKPOINT_FILE']).write_text(json.dumps({'iter': 10, 'done': True})); "
        "print('solver_ok=42')"
    )
    fast = registry.start_task([sys.executable, "-c", fast_script], cwd=tmp_path, label="fast")
    res_fast = wait_for_task(registry, fast.task_id, timeout_s=10.0, mailbox_dir=mailbox_dir)
    assert res_fast.status == "completed"
    assert res_fast.exit_code == 0
    assert "solver_ok=42" in res_fast.tail
    assert res_fast.checkpoint == {"iter": 10, "done": True}

    # 2. Long-running task: heartbeat timeout, mailbox wake-up, stall cap, and clean PID-tree kill.
    slow = registry.start_task(
        [sys.executable, "-c", "import time; print('working', flush=True); time.sleep(30)"],
        cwd=tmp_path,
        label="slow",
    )
    try:
        hb1 = wait_for_task(
            registry, slow.task_id, timeout_s=0.15, max_keepalives=3, poll_interval_s=0.05, mailbox_dir=mailbox_dir
        )
        assert hb1.status == "running"
        assert hb1.keepalive_seq == 1

        post_mailbox_message(mailbox_dir, slow.task_id, {"from": "user", "text": "report progress"})
        hb2 = wait_for_task(
            registry, slow.task_id, timeout_s=5.0, max_keepalives=3, poll_interval_s=0.05, mailbox_dir=mailbox_dir
        )
        assert hb2.status == "running"
        assert hb2.keepalive_seq == 2
        assert len(hb2.mailbox) == 1
        assert hb2.mailbox[0]["text"] == "report progress"

        hb3 = wait_for_task(
            registry, slow.task_id, timeout_s=0.15, max_keepalives=3, poll_interval_s=0.05, mailbox_dir=mailbox_dir
        )
        assert hb3.status == "stalled"
        assert hb3.keepalive_seq == 3
    finally:
        killed = registry.kill_task(slow.task_id)
        assert killed.status == "killed"


def _sse_text(
    text: str,
    *,
    input_tokens: int,
    output_tokens: int = 20,
    cache_read_tokens: int = 0,
    cache_write_tokens: int = 0,
    msg_id: str = "msg_1",
) -> bytes:
    events = [
        (
            "message_start",
            {
                "type": "message_start",
                "message": {
                    "id": msg_id,
                    "type": "message",
                    "role": "assistant",
                    "model": "claude-sonnet-4-5",
                    "content": [],
                    "stop_reason": None,
                    "stop_sequence": None,
                    "usage": {
                        "input_tokens": input_tokens,
                        "cache_creation_input_tokens": cache_write_tokens,
                        "cache_read_input_tokens": cache_read_tokens,
                        "output_tokens": 1,
                    },
                },
            },
        ),
        ("content_block_start", {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}}),
        ("content_block_delta", {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": text}}),
        ("content_block_stop", {"type": "content_block_stop", "index": 0}),
        (
            "message_delta",
            {
                "type": "message_delta",
                "delta": {"stop_reason": "end_turn", "stop_sequence": None},
                "usage": {"output_tokens": output_tokens},
            },
        ),
        ("message_stop", {"type": "message_stop"}),
    ]
    return "".join(f"event: {ev}\ndata: {json.dumps(data)}\n\n" for ev, data in events).encode("utf-8")


class _LocalMockRelay:
    def __init__(self, handler: Callable[[int, dict[str, Any]], bytes]) -> None:
        self.handler = handler
        self.requests: list[dict[str, Any]] = []
        self._lock = threading.Lock()
        outer = self

        class _H(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802
                n = int(self.headers.get("Content-Length", "0"))
                body = json.loads(self.rfile.read(n).decode("utf-8"))
                with outer._lock:
                    idx = len(outer.requests)
                    outer.requests.append(body)
                data = outer.handler(idx, body)
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                return

        self._srv = local_http_server(_H)
        self.base_url = f"http://127.0.0.1:{self._srv.server_address[1]}/v1"
        self._thread = threading.Thread(target=self._srv.serve_forever, daemon=True)

    def __enter__(self) -> _LocalMockRelay:
        self._thread.start()
        return self

    def __exit__(self, *args: object) -> None:
        self._srv.shutdown()
        self._srv.server_close()


def test_zcode_runner_two_turn_resume_real_process(tmp_path: Path) -> None:
    """Run two real turns with --resume against embedded zcode-nma.cjs and verify session continuity."""
    def responder(step: int, _body: dict[str, Any]) -> bytes:
        if step == 0:
            return _sse_text(
                "Turn 1 acknowledged.",
                input_tokens=5_000,
                cache_write_tokens=4_500,
                cache_read_tokens=0,
                msg_id="msg_t1",
            )
        return _sse_text(
            "Turn 2 resumed cleanly.",
            input_tokens=5_400,
            cache_read_tokens=4_800,
            cache_write_tokens=100,
            msg_id="msg_t2",
        )

    work_dir = tmp_path / "ws" / "work"
    work_dir.mkdir(parents=True)
    home_dir = tmp_path / "ws" / ".workspace" / "_tmp" / "zcode_home" / "run_resume_test"

    with _LocalMockRelay(responder) as relay:
        profile = ModelProfile(
            provider=ProviderConfig(
                id="mock-relay",
                api_type="anthropic-messages",
                base_url=relay.base_url,
                model_id="claude-sonnet-4-5",
            ),
            proxy=ProxyConfig(mode="direct"),
        )
        runner = ZCodeRunner()
        route = resolve_unit_route(profile, "U1", engine_mode=runner.engine_mode)

        turn1 = runner.run_turn(
            prompt="Remember code ALPHA_991.",
            work_dir=work_dir,
            route=route,
            api_key="sk-local-test",
            home_dir=home_dir,
            proxy=profile.proxy,
            timeout_s=45.0,
        )
        assert turn1.exit_code == 0, turn1.stderr_tail
        assert turn1.session_id
        assert not list(home_dir.rglob("provider_config.json"))
        assert "Turn 1 acknowledged." in turn1.response_text

        turn2 = runner.resume_turn(
            session_id=turn1.session_id,
            delta_prompt="Repeat the code from turn 1.",
            work_dir=work_dir,
            route=route,
            api_key="sk-local-test",
            home_dir=turn1.home_dir,
            proxy=profile.proxy,
            timeout_s=45.0,
        )
        assert turn2.exit_code == 0, turn2.stderr_tail
        assert turn2.session_id == turn1.session_id
        assert "Turn 2 resumed cleanly." in turn2.response_text
        assert len(relay.requests) == 2
        # Turn 2 must carry the prior conversation turn from SQLite session history.
        second_payload = json.dumps(relay.requests[1])
        assert "ALPHA_991" in second_payload
        step_events = [e for e in turn2.events if e.kind in ("model_step", "result") and e.usage]
        assert step_events
        assert any(e.cache_reported and e.usage.get("cache_read_tokens", 0) > 0 for e in step_events)


def test_full_u2_prompt_survives_windows_command_limit(tmp_path: Path) -> None:
    from core.context.prompt_builder import assemble_unit_prompt
    from core.workspace.paths import WorkspacePaths

    ws = WorkspacePaths(tmp_path / "ws")
    ws.ensure_dirs()
    digest = {"unit": "U2", "notes": "开头约束🚚" + "long record " * 12288 + "末尾否决理由"}
    prompt = assemble_unit_prompt(ws, unit="U3", unit_skill_text="solver " * 400, digest_summary=digest)
    assert len(prompt.full_prompt) > 128 * 1024
    with _LocalMockRelay(lambda *_: _sse_text("OK", input_tokens=10000)) as relay:
        profile = ModelProfile(provider=ProviderConfig(
            id="mock-relay", api_type="anthropic-messages", base_url=relay.base_url, model_id="claude-sonnet-4-5",
        ), proxy=ProxyConfig(mode="direct"))
        runner = ZCodeRunner()
        route = resolve_unit_route(profile, "U3", engine_mode=runner.engine_mode)
        turn = runner.run_turn(prompt=prompt.full_prompt, work_dir=ws.work_dir, route=route,
                               api_key="sk-local-test", home_dir=tmp_path / "home",
                               proxy=profile.proxy, timeout_s=45.0)
        assert turn.exit_code == 0, turn.stderr_tail
        messages = relay.requests[0]["messages"]
        text = "\n".join(part["text"] for m in messages if m["role"] == "user"
                         for part in m["content"] if isinstance(part, dict) and part.get("type") == "text")
        assert json.loads(text.split("## Upstream Digest", 1)[1].splitlines()[2]) == digest


def test_provider_temp_cleanup_failure_does_not_mask_turn_result(tmp_path: Path, monkeypatch) -> None:
    """Windows can keep turn_pins.json locked after CLI exit; cleanup must not lose the result or credentials."""
    import tempfile
    from types import SimpleNamespace

    from core.runner import zcode_runner
    from core.runner.zcode_runner import TurnResult

    created: list[Path] = []
    cleanup_flags: list[bool] = []

    class LockedTemporaryDirectory:
        def __init__(self, prefix: str, ignore_cleanup_errors: bool = False) -> None:
            self.name = tempfile.mkdtemp(prefix=prefix)
            self.ignore_cleanup_errors = ignore_cleanup_errors
            created.append(Path(self.name))
            p = Path(self.name)
            (p / "provider_config.json").write_text('{"apiKey":"secret"}', encoding="utf-8")
            (p / "turn_pins.json").write_text("{}", encoding="utf-8")
            (p / "prompt.txt").write_text("prompt", encoding="utf-8")

        def cleanup(self) -> None:
            cleanup_flags.append(self.ignore_cleanup_errors)
            if not self.ignore_cleanup_errors:
                raise PermissionError("turn_pins.json")

    monkeypatch.setattr(zcode_runner.tempfile, "TemporaryDirectory", LockedTemporaryDirectory)
    monkeypatch.setattr(
        zcode_runner, "materialize_isolated_home",
        lambda *args, **kwargs: SimpleNamespace(provider_config_path=Path(kwargs["provider_dir"]) / "provider_config.json"),
    )
    sentinel = TurnResult(
        exit_code=0, session_id="sess", home_dir=tmp_path / "home", engine_mode="custom",
        response_text="ok", elapsed_s=1.0,
    )
    runner = object.__new__(ZCodeRunner)
    runner.detection = SimpleNamespace(builtin_provider_config=None, engine_mode="custom")
    runner._run_cli = lambda **kwargs: sentinel

    result = ZCodeRunner._execute(
        runner, prompt="p", work_dir=tmp_path / "work", route=None, api_key="sk-test",
        home_dir=tmp_path / "home", session_id=None, mcp_servers=None, disallowed_tools=None,
        proxy=None, timeout_s=1.0, on_event=None, extra_env=None,
    )

    assert result is sentinel
    assert cleanup_flags == [True]
    assert created and not created[0].exists()
