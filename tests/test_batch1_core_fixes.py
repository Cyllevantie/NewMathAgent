"""Regression tests for Batch 1 Track 3 (P0-1, C1, C4, C5, C6, C7, C8, C9, C10)."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import threading
import time
from collections import Counter
from pathlib import Path
from typing import Any
from unittest.mock import create_autospec

import httpx
import pytest

from core.contracts.schemas import ModelProfile, ProviderConfig
from core.mcp_bridge.server import MCPBridgeContext
from core.mcp_bridge.tools import bg_task_tools
from core.mcp_bridge.tools.literature_tools import handle_register_citation
from core.mcp_bridge.tools.math_verify_tools import (
    _parse_math,
    _parse_unit_dim,
    handle_check_dimensions,
    handle_check_property,
    handle_verify_derivation,
)
from core.orchestrator.dep_graph import DepGraphManager, default_problem_dep_graph
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.gates import (
    MechanicalGateResult,
    READ_ONLY_DISALLOWED_TOOLS,
    is_transient_model_request_failure,
)
from core.orchestrator.upstream_guard import UpstreamGuard
from core.runner.awake_clock import AwakeClock
from core.runner.profile_router import resolve_unit_route
from core.runner.task_registry import TaskRegistry
from core.runner.zcode_runner import TurnResult, ZCodeRunner
from core.workspace.citation_versions import (
    intake_digest,
    is_verified_append,
    publish_verified_append,
    rollback_verified_append,
)
from core.workspace.paths import WorkspacePaths
from runtime import launch


def _profile() -> ModelProfile:
    return ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="anthropic-messages",
            base_url="https://api.example.com",
            model_id="claude-sonnet-5",
            context_window=500_000,
        )
    )


def _pass_gate(ws: WorkspacePaths, unit: str, **kw: Any) -> MechanicalGateResult:
    return MechanicalGateResult(unit=unit, passed=True, verdict_state="pass", halt_repair=False)


# ---------------------------------------------------------------------------
# P0-1: math_verify_tools arbitrary code execution prevention
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "payload",
    [
        "__import__('os').system('echo pwned')",
        "().__class__.__base__.__subclasses__()",
        "open('x')",
        "eval('1')",
        "exec('import os')",
        "(lambda x: x)(1)",
        "[x for x in range(3)]",
        "sin.__globals__",
        "x[0]",
        "getattr(x, '__class__')",
    ],
)
def test_p0_1_parse_math_rejects_code_execution_payloads(payload: str) -> None:
    with pytest.raises(ValueError):
        _parse_math(payload, ["x"])


@pytest.mark.parametrize(
    "payload",
    [
        "__import__('os').system('echo pwned')",
        "().__class__.__base__.__subclasses__()",
        "open('x')",
        "eval('1')",
        "kg.__class__",
        "(lambda x: x)(1)",
    ],
)
def test_p0_1_parse_unit_dim_rejects_code_execution_payloads(payload: str) -> None:
    with pytest.raises(ValueError):
        _parse_unit_dim(payload)


def test_p0_1_handlers_return_safe_error_and_preserve_legit_math(tmp_path: Path) -> None:
    ctx = MCPBridgeContext(unit="U2", workspace_root=tmp_path / "ws_math")
    ctx.ws.ensure_dirs()

    bad = handle_verify_derivation(
        ctx,
        {"lhs": "__import__('os').system('echo pwned')", "rhs": "0", "vars": ["x"]},
    )
    assert bad["ok"] is False and bad["verified"] is False

    bad_dim = handle_check_dimensions(
        ctx,
        {"expr": "x", "unit_map": {"x": "__import__('os').system('id')"}},
    )
    assert bad_dim["verified"] is False

    bad_prop = handle_check_property(
        ctx,
        {"expr": "().__class__.__base__.__subclasses__()", "property": "positive", "bounds": {"x": [0, 1]}},
    )
    assert bad_prop["ok"] is False and bad_prop["verified"] is False

    # Legitimate expressions with implicit multiplication, ^ power, and SymPy functions still work.
    ok_deriv = handle_verify_derivation(
        ctx,
        {"lhs": "x^3 + 2x + sin(x)", "rhs": "3*x^2 + 2 + cos(x)", "vars": ["x"], "mode": "derivative", "wrt": "x"},
    )
    assert ok_deriv["ok"] is True and ok_deriv["verified"] is True

    ok_dim = handle_check_dimensions(
        ctx,
        {"expr": "m*v^2/2", "unit_map": {"m": "kg", "v": "m/s"}, "expected_unit": "J"},
    )
    assert ok_dim["ok"] is True and ok_dim["verified"] is True


# ---------------------------------------------------------------------------
# C1: Windows launcher proxy bypass, candidate dep probe, package.json guard, scripts
# ---------------------------------------------------------------------------


def test_c1_probe_json_bypasses_system_proxy(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: dict[str, Any] = {}

    class _FakeResp:
        status = 200

        def read(self) -> bytes:
            return b'{"status":"alive"}'

        def __enter__(self) -> "_FakeResp":
            return self

        def __exit__(self, *args: Any) -> None:
            return None

    class _FakeOpener:
        def open(self, url: str, timeout: float = 1.5) -> _FakeResp:
            captured["url"] = url
            captured["timeout"] = timeout
            return _FakeResp()

    def fake_build_opener(*handlers: Any) -> _FakeOpener:
        captured["handlers"] = handlers
        return _FakeOpener()

    monkeypatch.setattr(launch.urllib.request, "build_opener", fake_build_opener)
    data = launch._probe_json("http://127.0.0.1:8000/api/health/live", timeout=2.0)
    assert data == {"status": "alive"}
    assert captured["url"] == "http://127.0.0.1:8000/api/health/live"
    assert captured["timeout"] == 2.0
    assert len(captured["handlers"]) == 1
    assert isinstance(captured["handlers"][0], launch.urllib.request.ProxyHandler)
    assert captured["handlers"][0].proxies == {}


def test_c1_discover_project_python_skips_broken_env_and_picks_valid(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app_root = tmp_path / "app"
    (app_root / "config").mkdir(parents=True)
    broken_py = tmp_path / "base_env" / "python.exe"
    broken_py.parent.mkdir(parents=True)
    broken_py.write_text("", encoding="utf-8")

    good_env = tmp_path / "good_env"
    good_py = good_env / "python.exe"
    good_py.parent.mkdir(parents=True)
    good_py.write_text("", encoding="utf-8")

    (app_root / "config" / "runtime_settings.json").write_text(
        json.dumps({"python": str(broken_py)}), encoding="utf-8"
    )
    monkeypatch.setattr(launch, "APP_ROOT", app_root)
    monkeypatch.delenv("CONDA_PREFIX", raising=False)
    monkeypatch.setattr(launch, "_conda_env_roots", lambda: [good_env])

    probed: list[Path] = []

    def fake_has_deps(exe: Path, *, timeout_s: float = 5.0) -> bool:
        probed.append(exe)
        return exe == good_py.resolve()

    monkeypatch.setattr(launch, "_python_has_runtime_deps", fake_has_deps)
    picked = launch._discover_project_python()
    assert picked == good_py.resolve()
    assert probed == [broken_py.resolve(), good_py.resolve()]


def test_c1_ensure_web_dist_handles_corrupt_package_json(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    web_dir = tmp_path / "web"
    web_dir.mkdir(parents=True)
    (web_dir / "package.json").write_text("{corrupt json", encoding="utf-8")
    monkeypatch.setattr(
        launch,
        "_find_web_package_manager",
        lambda: ("pnpm", ["pnpm", "install"], ["pnpm", "run", "build"]),
    )
    ok, msg = launch._ensure_web_dist(tmp_path)
    assert ok is False
    assert "package.json" in msg


def test_c1_launcher_scripts_support_conda_registry_skip_windowsapps_and_py3() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    bat = (repo_root / "run.bat").read_text(encoding="utf-8")
    ps1 = (repo_root / "run.ps1").read_text(encoding="utf-8")

    assert ".conda\\environments.txt" in bat
    assert "WindowsApps\\python" in bat
    assert "miniforge3" in bat and "mambaforge" in bat

    assert ".conda\\environments.txt" in ps1
    assert "WindowsApps\\python*.exe" in ps1
    assert "Get-Command py" in ps1
    assert "'-3'" in ps1


# ---------------------------------------------------------------------------
# C4: Shared transient model request failure matcher in gates & lifecycle
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "msg,expected",
    [
        ("Model request failed.", True),
        ("Model request failed: unexpected EOF", True),
        ("connection lost mid-reply while reading stream", True),
        ("Provider returned empty reply", True),
        ("Emitted 'error' event on Socket instance", True),
        ("HTTP 502 bad gateway", False),
        ("judge crashed.", False),
        ("", False),
    ],
)
def test_c4_transient_model_request_failure_matcher(msg: str, expected: bool) -> None:
    assert is_transient_model_request_failure(msg) is expected


def test_c4_gates_retries_detailed_transient_request_failure_and_lifecycle_allows_repair(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_c4")
    ws.ensure_dirs()
    (ws.reports_dir / "DERIVATION_LEDGER.md").write_text("## eq:1\n", encoding="utf-8")
    (ws.reports_dir / "DERIVATION_INDEX.json").write_text('{"equations":{}}', encoding="utf-8")

    # 1. Judge retries a detailed "Model request failed: connection lost mid-reply" message.
    calls = Counter()

    def retry_turn(**kw: Any) -> TurnResult:
        track = kw.get("track_name", "primary")
        calls[track] += 1
        if track == "task_mechanism" and calls[track] == 1:
            return TurnResult(
                1, "s", ws.tmp_dir, "custom", "", 0.1,
                failed=True, error_message="Model request failed: connection lost mid-reply",
            )
        return TurnResult(0, "s", ws.tmp_dir, "custom", '{"status":"PASS","issues":[]}', 0.1)

    engine = OrchestratorEngine(ws, _profile(), "k", turn_executor=retry_turn, gate_runner=_pass_gate)
    verdict = engine.judges.run_u2_judge()
    assert verdict.status == "pass"
    assert calls["task_mechanism"] == 2

    # 2. If retry also fails with transient message while another track found a confirmed defect,
    #    lifecycle auto mode proceeds to repair instead of halting as interrupted.
    ws2 = WorkspacePaths(tmp_path / "ws_c4_lc")
    ws2.ensure_dirs()
    (ws2.reports_dir / "DERIVATION_LEDGER.md").write_text("## eq:1\nv1\n", encoding="utf-8")
    (ws2.reports_dir / "DERIVATION_INDEX.json").write_text('{"equations":{}}', encoding="utf-8")
    (ws2.reports_dir / "MODEL_DESIGN.md").write_text("# v1\n", encoding="utf-8")

    round_state = {"primary": 0}

    def lifecycle_turn(**kw: Any) -> TurnResult:
        track = kw.get("track_name", "primary")
        if track == "primary":
            round_state["primary"] += 1
            (ws2.reports_dir / "MODEL_DESIGN.md").write_text(f"# v{round_state['primary']}\n", encoding="utf-8")
            return TurnResult(0, "s_p", ws2.tmp_dir, "custom", "ok", 0.1)
        if round_state["primary"] == 1:
            if track == "proof_counterexample":
                return TurnResult(
                    0, "s_j", ws2.tmp_dir, "custom",
                    json.dumps({
                        "status": "FAIL",
                        "summary": "missing bound",
                        "issues": [{"code": "MISS_BND", "severity": "major", "location": "MODEL_DESIGN.md:1", "description": "add bound"}],
                    }),
                    0.1,
                )
            if track == "task_mechanism":
                return TurnResult(
                    1, "s_j2", ws2.tmp_dir, "custom", "", 0.1,
                    failed=True, error_message="Emitted 'error' event on Socket instance",
                )
        return TurnResult(0, "s_j3", ws2.tmp_dir, "custom", '{"status":"PASS","issues":[]}', 0.1)

    engine2 = OrchestratorEngine(ws2, _profile(), "k", turn_executor=lifecycle_turn, gate_runner=_pass_gate)
    res = engine2.run_unit("U2", confirm_mode="auto")
    assert res.status == "passed", res.message
    assert res.repair_rounds == 1


# ---------------------------------------------------------------------------
# C5: effort_override="none" does not crash EffortResolution validation
# ---------------------------------------------------------------------------


def test_c5_effort_override_none_normalizes_cleanly() -> None:
    profile = ModelProfile(
        provider=ProviderConfig(
            id="gpt",
            api_type="openai-responses",
            base_url="https://api.example.com",
            model_id="gpt-5.4",
        )
    )
    route = resolve_unit_route(profile, "U2", role="judge", effort_override="none")
    assert route.effort.configured == "disabled"
    assert route.effort.effective == "disabled"


# ---------------------------------------------------------------------------
# C6: U5:formula_review resume_turn preserves disallowed_tools
# ---------------------------------------------------------------------------


def test_c6_formula_review_resume_turn_preserves_disallowed_tools(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_c6")
    ws.ensure_dirs()
    home = ws.tmp_dir / "fr_home"
    home.mkdir(parents=True, exist_ok=True)

    runner = create_autospec(ZCodeRunner, instance=True)
    runner.engine_mode = "custom"
    runner.run_turn.return_value = TurnResult(
        1, "sess_fr", home, "custom", "", 0.1,
        failed=True, error_message="Model request failed.",
    )
    runner.resume_turn.return_value = TurnResult(
        0, "sess_fr", home, "custom", "ok", 0.1,
    )

    engine = OrchestratorEngine(ws, _profile(), "test-key", runner=runner)
    turn = engine._execute_turn(
        unit="U5",
        role_key="U5:formula_review",
        prompt="check formulas",
        agent_id="u5_formula_review",
    )
    assert not turn.failed
    runner.run_turn.assert_called_once()
    runner.resume_turn.assert_called_once()

    expected_disallowed = (
        *READ_ONLY_DISALLOWED_TOOLS,
        "mcp_nma_U5_compile_tex",
        "mcp_nma_U5_register_citation",
        "mcp_nma_U5_view_figure",
    )
    assert runner.run_turn.call_args.kwargs["disallowed_tools"] == expected_disallowed
    assert runner.resume_turn.call_args.kwargs["disallowed_tools"] == expected_disallowed


# ---------------------------------------------------------------------------
# C7: U5 citation append chain, rollback consistency, and U5 existing cite_key non-overwrite
# ---------------------------------------------------------------------------


def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def test_c7_citation_chain_resume_and_guard_rollback(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_c7")
    ws.ensure_dirs()

    base_ledger = {
        "schema_version": 1,
        "entries": [{"cite_key": "k0", "title": "Base", "verified": True, "retracted": False}],
    }
    ws.literature_ledger_json.write_text(json.dumps(base_ledger, indent=2) + "\n", encoding="utf-8")
    s0_bytes = ws.literature_ledger_json.read_bytes()
    s0_sha = _sha256_bytes(s0_bytes)

    # First U5 append: S0 -> S1.
    ledger1 = {
        "schema_version": 1,
        "entries": [*base_ledger["entries"], {"cite_key": "k1", "title": "Add1", "verified": True, "retracted": False}],
    }
    publish_verified_append(ws, ledger1)
    s1_bytes = ws.literature_ledger_json.read_bytes()
    s1_sha = _sha256_bytes(s1_bytes)
    assert is_verified_append(ws, s0_sha, s1_bytes)

    # Simulate U5 resume where UpstreamGuard snapshots S1, then U5 appends S2.
    guard = UpstreamGuard(ws)
    snap_s1 = guard.prepare_unit("U5", protected_work_paths=["reports/LITERATURE_LEDGER.json"])

    ledger2 = {
        "schema_version": 1,
        "entries": [*ledger1["entries"], {"cite_key": "k2", "title": "Add2", "verified": True, "retracted": False}],
    }
    publish_verified_append(ws, ledger2)
    s2_bytes = ws.literature_ledger_json.read_bytes()
    s2_sha = _sha256_bytes(s2_bytes)

    assert is_verified_append(ws, s0_sha, s2_bytes)
    assert is_verified_append(ws, s1_sha, s2_bytes)
    assert is_verified_append(ws, s1_sha, s2_sha)
    assert intake_digest(ws, hashlib.sha256(s2_bytes).digest()) == hashlib.sha256(s0_bytes).digest()
    assert guard.verify_and_restore(snap_s1).ok is True

    # Manual tamper on top of S2 -> UpstreamGuard restores S1 AND trims receipt back to S1.
    ws.literature_ledger_json.write_text('{"entries":[]}', encoding="utf-8")
    report = guard.verify_and_restore(snap_s1)
    assert report.ok is False
    assert ws.literature_ledger_json.read_bytes() == s1_bytes
    assert is_verified_append(ws, s0_sha, s1_bytes)
    assert intake_digest(ws, hashlib.sha256(s1_bytes).digest()) == hashlib.sha256(s0_bytes).digest()

    # Rolling back to original S0 removes the receipt cleanly.
    rollback_verified_append(ws, s0_sha)
    assert not (ws.meta_dir / "u5_citation_append.json").exists()


def test_c7_u5_register_existing_cite_key_reuses_without_mutating_ledger(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_c7_u5")
    ws.ensure_dirs()
    ctx_u1 = MCPBridgeContext(unit="U1", workspace_root=ws.root)
    ctx_u5 = MCPBridgeContext(unit="U5", workspace_root=ws.root)

    def mock_crossref(req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "message": {
                    "title": ["Heat Transfer Dynamics"],
                    "author": [{"given": "Ada", "family": "Lovelace"}],
                    "issued": {"date-parts": [[2025]]},
                    "container-title": ["Applied Math"],
                    "DOI": "10.1000/heat.2025",
                }
            },
        )

    with httpx.Client(transport=httpx.MockTransport(mock_crossref)) as client:
        r1 = handle_register_citation(
            ctx_u1,
            {"cite_key": "lovelace2025", "doi": "10.1000/heat.2025", "summary": "U1 summary"},
            http_client=client,
        )
        assert r1["ok"] and r1["verified"]
        before_bytes = ws.literature_ledger_json.read_bytes()

        guard = UpstreamGuard(ws)
        snap = guard.prepare_unit("U5", protected_work_paths=["reports/LITERATURE_LEDGER.json"])

        # U5 calls register_citation on an existing cite_key with a different summary:
        # must return reused=True without modifying LITERATURE_LEDGER.json.
        r5 = handle_register_citation(
            ctx_u5,
            {"cite_key": "lovelace2025", "doi": "10.1000/heat.2025", "summary": "U5 attempted edit"},
            http_client=client,
        )
        assert r5["ok"] is True and r5["reused"] is True
        assert r5["entry"]["summary"] == "U1 summary"
        assert ws.literature_ledger_json.read_bytes() == before_bytes
        assert guard.verify_and_restore(snap).ok is True


# ---------------------------------------------------------------------------
# C8: dep_graph.py shared:* topological ordering
# ---------------------------------------------------------------------------


def test_c8_dep_graph_orders_shared_nodes_by_owning_unit(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_c8")
    ws.ensure_dirs()
    mgr = DepGraphManager(ws)
    mgr.save(default_problem_dep_graph(problem_count=2))

    dirty, locked = mgr.dirty_subgraph(["shared:contract"])
    assert locked == []
    # U1 shared -> U2 shared -> U2 models -> U3 shared:preprocess -> U3 code -> U4 fig -> U5 tex -> tex:abstract
    assert dirty.index("shared:contract") < dirty.index("shared:literature")
    assert dirty.index("shared:literature") < dirty.index("shared:assumptions")
    assert dirty.index("shared:symbols") < dirty.index("model:q1")
    assert dirty.index("model:q2") < dirty.index("shared:preprocess")
    assert dirty.index("shared:preprocess") < dirty.index("code:q1")
    assert dirty.index("code:q2") < dirty.index("fig:q1_main")
    assert dirty.index("fig:q2_main") < dirty.index("tex:q1")
    assert dirty.index("tex:q2") < dirty.index("tex:abstract")


# ---------------------------------------------------------------------------
# C9: AwakeClock Windows unbiased time, symmetric jump sleep skip, thread safety
# ---------------------------------------------------------------------------


def test_c9_awake_clock_symmetric_jump_skipped_and_thread_safe() -> None:
    wall_t = [1000.0]
    mono_t = [500.0]
    clock = AwakeClock(sleep_gap_s=10.0, wall_fn=lambda: wall_t[0], mono_fn=lambda: mono_t[0])

    wall_t[0] += 4.0
    mono_t[0] += 4.0
    assert abs(clock.elapsed() - 4.0) < 1e-6

    # Both wall and monotonic jump symmetrically by 120s (> sleep_gap_s * 4 = 40s) across sleep.
    wall_t[0] += 120.0
    mono_t[0] += 120.0
    assert abs(clock.elapsed() - 4.0) < 1e-6
    assert abs(clock.sleep_skipped() - 120.0) < 1e-6

    # Concurrent sampling across threads must remain monotonic without raising.
    real_clock = AwakeClock()
    errors: list[Exception] = []

    def worker() -> None:
        try:
            prev = 0.0
            for _ in range(50):
                cur = real_clock.elapsed()
                assert cur >= prev
                prev = cur
                _ = real_clock.sleep_skipped()
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []


# ---------------------------------------------------------------------------
# C10: TaskRegistry & bg_task_tools concurrency safety
# ---------------------------------------------------------------------------


def test_c10_task_registry_concurrent_starts_do_not_drop_records(tmp_path: Path) -> None:
    registry = TaskRegistry(tmp_path / "bg_tasks")
    started: list[str] = []
    errors: list[Exception] = []
    lock = threading.Lock()
    barrier = threading.Barrier(4)

    def spawn(idx: int) -> None:
        try:
            barrier.wait()
            rec = registry.start_task(
                [sys.executable, "-c", "import time; time.sleep(0.2)"],
                cwd=tmp_path,
                label=f"worker_{idx}",
            )
            with lock:
                started.append(rec.task_id)
        except Exception as exc:
            with lock:
                errors.append(exc)

    threads = [threading.Thread(target=spawn, args=(i,)) for i in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    try:
        assert errors == []
        assert len(started) == 4
        listed_ids = {rec.task_id for rec in registry.list_tasks()}
        assert set(started).issubset(listed_ids)
    finally:
        registry.kill_all_running()


def test_c10_bg_task_tools_registry_for_is_thread_safe(tmp_path: Path) -> None:
    ws_root = tmp_path / "ws_c10"
    ctx = MCPBridgeContext(unit="U3", workspace_root=ws_root)
    ctx.ws.ensure_dirs()

    results: list[TaskRegistry] = []
    barrier = threading.Barrier(6)
    lock = threading.Lock()

    def get_reg() -> None:
        barrier.wait()
        reg = bg_task_tools._registry_for(ctx)
        with lock:
            results.append(reg)

    threads = [threading.Thread(target=get_reg) for _ in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(results) == 6
    assert all(r is results[0] for r in results)
