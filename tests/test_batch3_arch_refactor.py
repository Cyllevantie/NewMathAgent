"""Batch 3 Track B3-3 regression tests: probe unification, backup retention, dead code, TeX & workspace IO."""

from __future__ import annotations

import ast
import hashlib
import json
import os
import shutil
import threading
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.routes import model_config
from api.services import model_probe_service, updater_service
from api.services.env_store import write_secrets
from api.services.provider_credentials import CredentialScopeError, save_provider_credential
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, ProviderConfig, VisionConfig
from core.orchestrator.engine import OrchestratorEngine
from core.runner.profile_router import save_model_profile
from lib.gate.checks import u4_checks, u5_checks
from lib.utils import tex as tex_utils
from lib.utils import workspace_io
from lib.validators import (
    caption_inventory,
    check_skeleton,
    mcm_structure_checks,
    package_integration,
    prose_lint,
)
from lib.visualization import evidence

REPO = Path(__file__).resolve().parents[1]


def _make_app_paths(tmp_path: Path) -> AppPaths:
    repo = AppPaths.default()
    paths = AppPaths(root=tmp_path / "app")
    paths.config_dir.mkdir(parents=True, exist_ok=True)
    paths.workspaces_dir.mkdir(parents=True, exist_ok=True)
    if repo.model_profile_example_file.is_file():
        shutil.copy2(repo.model_profile_example_file, paths.model_profile_example_file)
    if repo.builtin_provider_config.is_file():
        paths.builtin_provider_config.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(repo.builtin_provider_config, paths.builtin_provider_config)
    profile = ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="anthropic-messages",
            base_url="https://api.example.com/v1",
            model_id="claude-sonnet-5",
        )
    )
    save_model_profile(profile, paths)
    save_provider_credential(paths, profile.provider.api_type, profile.provider.base_url, "sk-primary-1111")
    return paths


class _SpyCoordinator:
    def __init__(self, *, reject: bool = False) -> None:
        self.reject = reject
        self.begun: list[tuple[str, str]] = []
        self.ended: list[dict[str, Any]] = []

    def begin_operation(self, project_id: str, kind: str, **kwargs: Any) -> Any:
        if self.reject:
            raise RuntimeError("busy with exclusive op")
        self.begun.append((project_id, kind))
        return SimpleNamespace(
            op_id="op_probe_1",
            cancel_event=threading.Event(),
            register_pid=lambda _pid: None,
            unregister_pid=lambda _pid: None,
        )

    def end_operation(self, op: Any, *, ok: bool = True, cancelled: bool = False, emit_sse: bool = False) -> None:
        self.ended.append({"op_id": op.op_id, "ok": ok, "cancelled": cancelled, "emit_sse": emit_sse})


# ---------------------------------------------------------------------------
# 1. Shared model_probe_service behavior & try...finally cleanup
# ---------------------------------------------------------------------------


def test_shared_probe_service_success_failure_cancel_and_finally_cleanup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _make_app_paths(tmp_path)
    profile = ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="anthropic-messages",
            base_url="https://api.example.com/v1",
            model_id="claude-sonnet-5",
        )
    )

    # A. Success with card-detail mode vs config mode.
    class _OkRunner:
        engine_mode = "custom"

        def __init__(self, **_kw: Any) -> None:
            pass

        def run_turn(self, **kw: Any) -> Any:
            assert kw["route"].provider.model_id == "probe-model"
            return SimpleNamespace(failed=False, exit_code=0, response_text="OK", cancelled=False)

    monkeypatch.setattr("core.runner.zcode_runner.ZCodeRunner", _OkRunner)

    coord_ok = _SpyCoordinator()
    res_cfg = model_probe_service.run_connectivity_probe(
        paths=paths,
        base_profile=profile,
        base_url="https://api.example.com/v1",
        api_type="anthropic-messages",
        model_id="probe-model",
        api_key="sk-test",
        coordinator=coord_ok,
        include_detail=False,
        include_error_code=True,
    )
    assert res_cfg == {"ok": True, "model_id": "probe-model", "error": ""}
    assert coord_ok.ended == [{"op_id": "op_probe_1", "ok": True, "cancelled": False, "emit_sse": False}]

    res_card = model_probe_service.run_connectivity_probe(
        paths=paths,
        base_profile=profile,
        base_url="https://api.example.com/v1",
        api_type="anthropic-messages",
        model_id="probe-model",
        api_key="sk-test",
        coordinator=coord_ok,
        include_detail=True,
        include_error_code=False,
    )
    assert res_card["ok"] is True
    assert res_card["detail"] == ""
    assert res_card["scope"] == model_probe_service.CONNECTIVITY_PROBE_SCOPE

    # B. Cancelled/failed turn records cancelled=True & surfaces sanitized detail.
    class _CancelRunner:
        engine_mode = "custom"

        def __init__(self, **_kw: Any) -> None:
            pass

        def run_turn(self, **_kw: Any) -> Any:
            return SimpleNamespace(
                failed=True,
                exit_code=1,
                response_text="",
                cancelled=True,
                error_message="401 invalid token\nsecond line",
            )

    monkeypatch.setattr("core.runner.zcode_runner.ZCodeRunner", _CancelRunner)
    coord_cancel = _SpyCoordinator()
    res_fail = model_probe_service.run_connectivity_probe(
        paths=paths,
        base_profile=profile,
        base_url="https://api.example.com/v1",
        api_type="anthropic-messages",
        model_id="probe-model",
        api_key="sk-test",
        coordinator=coord_cancel,
        include_detail=True,
        include_error_code=False,
    )
    assert res_fail["ok"] is False
    assert "401 invalid token" in res_fail["detail"]
    assert coord_cancel.ended == [{"op_id": "op_probe_1", "ok": False, "cancelled": True, "emit_sse": False}]

    # C. RuntimeError returns error_code without leaking exception class name; finally still runs.
    class _RuntimeBoom:
        def __init__(self, **_kw: Any) -> None:
            raise RuntimeError("secret internal message")

    monkeypatch.setattr("core.runner.zcode_runner.ZCodeRunner", _RuntimeBoom)
    coord_boom = _SpyCoordinator()
    res_err = model_probe_service.run_connectivity_probe(
        paths=paths,
        base_profile=profile,
        base_url="https://api.example.com/v1",
        api_type="anthropic-messages",
        model_id="probe-model",
        api_key="sk-test",
        coordinator=coord_boom,
        include_detail=False,
        include_error_code=True,
    )
    assert res_err["ok"] is False
    assert res_err["error_code"] == "model_test_start_failed"
    assert "RuntimeError" not in res_err["error"]
    assert len(coord_boom.ended) == 1 and coord_boom.ended[0]["ok"] is False

    # D. Unexpected TypeError propagates AND still cleans up coordinator op in finally!
    class _TypeBoom:
        def __init__(self, **_kw: Any) -> None:
            raise TypeError("unexpected internal bug")

    monkeypatch.setattr("core.runner.zcode_runner.ZCodeRunner", _TypeBoom)
    coord_type = _SpyCoordinator()
    with pytest.raises(TypeError, match="unexpected internal bug"):
        model_probe_service.run_connectivity_probe(
            paths=paths,
            base_profile=profile,
            base_url="https://api.example.com/v1",
            api_type="anthropic-messages",
            model_id="probe-model",
            api_key="sk-test",
            coordinator=coord_type,
        )
    assert coord_type.ended == [{"op_id": "op_probe_1", "ok": False, "cancelled": False, "emit_sse": False}]

    # E. Coordinator rejection maps to ProbeConflictError (and HTTP 409 via routes).
    coord_busy = _SpyCoordinator(reject=True)
    with pytest.raises(model_probe_service.ProbeConflictError, match="busy"):
        model_probe_service.run_connectivity_probe(
            paths=paths,
            base_profile=profile,
            base_url="https://api.example.com/v1",
            api_type="anthropic-messages",
            model_id="probe-model",
            api_key="sk-test",
            coordinator=coord_busy,
        )


def test_probe_service_vision_three_tier_fallback_and_dead_helper_removed(tmp_path: Path) -> None:
    assert not hasattr(model_config, "_scoped_profile_key")

    paths = _make_app_paths(tmp_path)
    write_secrets({"VISION_API_KEY": "sk-global-vis"}, paths)
    ws_env = tmp_path / "ws.env"
    ws_env.write_text("VISION_API_KEY=sk-ws-vis\n", encoding="utf-8")

    profile = ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="anthropic-messages",
            base_url="https://api.example.com/v1",
            model_id="claude-sonnet-5",
        ),
        vision=VisionConfig(
            enabled=True,
            use_primary_provider=False,
            api_type="openai-chat-completions",
            base_url="https://vision.example.com/v1",
            model_id="vis-1",
            secondary_api_type="openai-chat-completions",
            secondary_base_url="https://vision.example.com/v1",
            secondary_model_id="vis-2",
        ),
    )

    # Tier 1: workspace .env wins when present.
    assert (
        model_probe_service.resolve_profile_probe_credential(
            paths,
            profile,
            api_type="openai-chat-completions",
            base_url="https://VISION.EXAMPLE.COM:443/v1/",
            route_slot="vision",
            ws_env=ws_env,
        )
        == "sk-ws-vis"
    )
    # Tier 3: without workspace .env or card, falls back to global .env.
    assert (
        model_probe_service.resolve_profile_probe_credential(
            paths,
            profile,
            api_type="openai-chat-completions",
            base_url="https://vision.example.com/v1",
            route_slot="vision",
            ws_env=None,
        )
        == "sk-global-vis"
    )
    # Secondary vision sharing primary vision endpoint falls back to VISION_API_KEY.
    assert (
        model_probe_service.resolve_profile_probe_credential(
            paths,
            profile,
            api_type="openai-chat-completions",
            base_url="https://vision.example.com/v1",
            route_slot="visionSecondary",
            ws_env=None,
        )
        == "sk-global-vis"
    )
    # Mismatched URL fails closed with CredentialScopeError.
    with pytest.raises(CredentialScopeError):
        model_probe_service.resolve_profile_probe_credential(
            paths,
            profile,
            api_type="openai-chat-completions",
            base_url="https://evil.example.com/v1",
            route_slot="visionSecondary",
            ws_env=None,
        )
    # Invalid remote plain-HTTP URL fails with InvalidProviderUrlError.
    with pytest.raises(model_probe_service.InvalidProviderUrlError):
        model_probe_service.resolve_card_probe_credential(
            paths,
            card_id="",
            api_type="openai-chat-completions",
            base_url="http://remote.example.com/v1",
            api_key="sk-x",
        )


def test_probe_routes_return_409_when_coordinator_rejects(tmp_path: Path) -> None:
    paths = _make_app_paths(tmp_path)
    app = create_app(paths)
    # Acquire global exclusive op so model_test begin_operation fails with RuntimeError -> HTTP 409.
    g_op, active = app.state.run_coordinator.begin_global_exclusive_operation("system_update", emit_sse=False)
    assert g_op is not None and active == []
    try:
        with TestClient(app) as client:
            r1 = client.post(
                "/api/model_config/test",
                json={
                    "baseUrl": "https://api.example.com/v1",
                    "apiType": "anthropic-messages",
                    "modelId": "claude-sonnet-5",
                    "apiKey": "sk-direct",
                },
            )
            assert r1.status_code == 409
            r2 = client.post(
                "/api/model_cards/test",
                json={
                    "baseUrl": "https://api.example.com/v1",
                    "apiType": "anthropic-messages",
                    "modelId": "claude-sonnet-5",
                    "apiKey": "sk-direct",
                },
            )
            assert r2.status_code == 409
    finally:
        app.state.run_coordinator.end_operation(g_op, ok=True, emit_sse=False)


# ---------------------------------------------------------------------------
# 2. Updater backup retention capping at keep=3
# ---------------------------------------------------------------------------


def test_updater_backup_retention_caps_at_three_and_handles_oserror(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert updater_service.MAX_UPDATE_BACKUPS == 3
    backup_root = tmp_path / ".nma_update_backups"
    backup_root.mkdir()

    names = [
        "20260101_000001",
        "20260101_000002",
        "20260101_000003",
        "20260101_000004",
        "20260101_000005",
        "20260101_000006",
    ]
    for idx, name in enumerate(names):
        d = backup_root / name
        d.mkdir()
        (d / ".env").write_text(f"SECRET={name}\n", encoding="utf-8")
        ts = 1_700_000_000 + idx * 10
        os.utime(d, (ts, ts))

    removed = updater_service._prune_old_update_backups(backup_root, keep=3)
    assert sorted(p.name for p in removed) == ["20260101_000001", "20260101_000002", "20260101_000003"]
    remaining = sorted(p.name for p in backup_root.iterdir() if p.is_dir())
    assert remaining == ["20260101_000004", "20260101_000005", "20260101_000006"]

    # Protected directory is retained even if its mtime is oldest.
    protected = backup_root / "20260101_000000"
    protected.mkdir()
    os.utime(protected, (1_600_000_000, 1_600_000_000))
    updater_service._prune_old_update_backups(backup_root, keep=3, protect=protected)
    remaining_after_protect = sorted(p.name for p in backup_root.iterdir() if p.is_dir())
    assert remaining_after_protect == ["20260101_000000", "20260101_000005", "20260101_000006"]

    # Windows PermissionError on one stale directory must NOT fail pruning of other stale dirs.
    for extra in ("20260101_000007", "20260101_000008"):
        d = backup_root / extra
        d.mkdir()
        ts = 1_800_000_000 + int(extra[-1]) * 10
        os.utime(d, (ts, ts))

    real_rmtree = updater_service.shutil.rmtree
    locked_target = backup_root / "20260101_000000"

    def _flaky_rmtree(path: Any, *args: Any, **kwargs: Any) -> None:
        if Path(path) == locked_target:
            raise PermissionError("simulated Windows lock")
        real_rmtree(path, *args, **kwargs)

    monkeypatch.setattr(updater_service.shutil, "rmtree", _flaky_rmtree)
    removed2 = updater_service._prune_old_update_backups(backup_root, keep=3)
    assert [p.name for p in removed2] == ["20260101_000005"]
    assert locked_target.is_dir()
    assert not (backup_root / "20260101_000005").exists()


def test_apply_update_prunes_old_backups_automatically(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _make_app_paths(tmp_path)
    backup_root = paths.root / ".nma_update_backups"
    backup_root.mkdir(parents=True, exist_ok=True)
    for idx in range(1, 5):
        old_dir = backup_root / f"20250101_00000{idx}"
        old_dir.mkdir()
        (old_dir / ".env").write_text("ZCODE_API_KEY=old\n", encoding="utf-8")
        ts = 1_700_000_000 + idx * 10
        os.utime(old_dir, (ts, ts))

    def _fake_clone(_url: str, _owner: str, _repo: str, _branch: str, staging_root: Path, _proxy: Any):
        repo_dir = staging_root / "repo"
        for rel in updater_service.REQUIRED_REPO_SENTINELS:
            p = repo_dir / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("# sentinel\n", encoding="utf-8")
        return repo_dir, "abcdef1234567", "mock update"

    monkeypatch.setattr(
        updater_service,
        "_detect_local_repo_info",
        lambda _p: {
            "is_git_repo": False,
            "branch": "V3.0-zcode",
            "remote_url": updater_service.DEFAULT_REPO_URL,
            "owner": "Cyllevantie",
            "repo": "NewMathAgent",
            "repo_slug": "Cyllevantie/NewMathAgent",
            "local_sha": "0000000",
            "local_short_sha": "0000000",
            "local_date": "",
            "local_message": "",
        },
    )
    monkeypatch.setattr(updater_service, "_clone_branch_to_staging", _fake_clone)

    res = updater_service.apply_update(paths, coordinator=None, rebuild_web=False)
    assert res["ok"] is True
    kept_dirs = sorted(p.name for p in backup_root.iterdir() if p.is_dir())
    assert len(kept_dirs) == updater_service.MAX_UPDATE_BACKUPS
    assert Path(res["backup_dir"]).name in kept_dirs
    assert "20250101_000001" not in kept_dirs
    assert "20250101_000002" not in kept_dirs


# ---------------------------------------------------------------------------
# 3. Dead code removal in engine.py, u4_checks.py, u5_checks.py
# ---------------------------------------------------------------------------


def test_dead_code_removed_while_active_gate_handlers_preserved(tmp_path: Path) -> None:
    assert not hasattr(OrchestratorEngine, "_contest_profile_for_skill")

    for dead_sym in (
        "_REPO_ROOT",
        "_DATA_LOAD_HINTS",
        "_ALLOWED_LITERAL_VAR_HINTS",
        "_ALLOWED_LITERAL_CALLS",
        "_ALLOWED_LITERAL_KWARGS",
        "_subprocess_env",
    ):
        assert not hasattr(u4_checks, dead_sym), f"Dead symbol {dead_sym} still present in u4_checks"

    assert not hasattr(u5_checks, "_REPO_ROOT")

    # Active gate checks remain functional with unchanged exit codes.
    empty = tmp_path / "empty_work"
    empty.mkdir()
    assert u4_checks.check_figure_sources(empty) == 0  # NOT_APPLICABLE
    assert u4_checks.check_figure_pdf_quality(empty) == 2  # NEEDS_INPUT
    assert u5_checks.check_defensive_writing(empty) == 2  # NEEDS_INPUT


# ---------------------------------------------------------------------------
# 4. lib.utils.tex unified macro/comment/brace parsing & validator callers
# ---------------------------------------------------------------------------


def test_lib_utils_tex_comments_braces_macros_and_figure_calls() -> None:
    # Comment stripping with even/odd backslash parity.
    assert tex_utils.strip_tex_comment(r"95\% kept % dropped") == r"95\% kept "
    assert tex_utils.strip_tex_comment(r"row end \\% dropped") == r"row end \\"
    assert tex_utils.strip_tex_comment(r"triple \\\% kept % dropped") == r"triple \\\% kept "
    assert tex_utils.strip_tex_comment(r"quad \\\\% dropped") == r"quad \\\\"

    # Comment position detection.
    line = r"50\% \paperfigure{a}{b}{c} \\% \paperfigure{ghost}{g}{g}"
    assert tex_utils.is_in_tex_comment(line, line.index(r"\paperfigure{a}")) is False
    assert tex_utils.is_in_tex_comment(line, line.index(r"\paperfigure{ghost}")) is True

    # Balanced braces with escaped \{, \}, and line break \\}.
    content, end_pos = tex_utils.extract_balanced_braces(r"Set $\{x_1, x_2\}$ end\\}tail", 0)
    assert content == r"Set $\{x_1, x_2\}$ end\\"
    assert end_pos == len(r"Set $\{x_1, x_2\}$ end\\}")

    # extract_macro_args with comments, multiline breaks, and optional trailing arg.
    sample = (
        "% \\custommac{ignored}{arg}\n"
        "\\custommac[opt]\n"
        "  % comment between opt and arg1\n"
        "  {first \\{braced\\} 50\\%}\n"
        "  {second % inline comment with stray }\n"
        "   part}\n"
    )
    calls = tex_utils.extract_macro_args(sample, "custommac", 3, allow_optional=True, min_args=2)
    assert len(calls) == 1
    assert calls[0].optional == "opt"
    assert calls[0].args[0] == r"first \{braced\} 50\%"
    assert "second" in calls[0].args[1] and "part" in calls[0].args[1]
    assert "stray" not in calls[0].args[1]

    # iter_figure_macro_calls across all macro variants.
    doc = (
        "% \\paperfigure{commented_out}{Ignore}{ignore}\n"
        "row end \\\\% \\paperfigure{also_commented}{Ignore2}{ignore2}\n"
        "\\paperfigure[0.85\\textwidth]\n"
        "  % comment between args\n"
        "  {fig_roadmap}\n"
        "  {Workflow \\{A,B\\} at 50\\%}\n"
        "  {fig_roadmap}\n"
        "\\paperfigurehere[0.9\\textwidth]{fig_here}{Here caption}{fig_here}\n"
        "\\appfigure[0.8\\textwidth]{fig_app_cn}{CUMCM 2-arg caption}\n"
        "\\subsection*{Next Section}\n"
        "\\appfigure{fig_app_en}{EN 3-arg caption}{fig_app_en}\n"
        "\\paperfigurepair{fig_l}{Left}{lbl_l}{fig_r}{Right}{lbl_r}\n"
        "\\paperfigurestack{fig_t}{Top}{lbl_t}{fig_b}{Bottom}{lbl_b}\n"
        "\\paperfigurepairw{0.45\\textwidth}{fig_w1}{W1}{lbl_w1}{0.52\\textwidth}{fig_w2}{W2}{lbl_w2}\n"
    )
    items = list(tex_utils.iter_figure_macro_calls(doc, include_appendix=True))
    assert [it.file for it in items] == [
        "fig_roadmap",
        "fig_here",
        "fig_app_cn",
        "fig_app_en",
        "fig_l",
        "fig_r",
        "fig_t",
        "fig_b",
        "fig_w1",
        "fig_w2",
    ]
    assert items[0].width == r"0.85\textwidth"
    assert items[0].caption == r"Workflow \{A,B\} at 50\%"
    assert items[2].macro == "appfigure" and items[2].label == ""
    assert items[3].macro == "appfigure" and items[3].label == "fig_app_en"
    assert items[4].group == "paperfigurepair" and items[4].width == r"0.49\textwidth"
    assert items[6].group == "paperfigurestack" and items[6].width == r"0.85\textwidth"
    assert items[8].group == "paperfigurepairw" and items[8].width == r"0.45\textwidth"
    assert items[9].width == r"0.52\textwidth"

    # Migrated validators agree with canonical parser.
    skel_figs = check_skeleton._paperfigures(doc)
    assert [f["file"] for f in skel_figs] == [
        "fig_roadmap", "fig_here", "fig_l", "fig_r", "fig_t", "fig_b", "fig_w1", "fig_w2"
    ]
    inv_items = caption_inventory.scan_tex(doc)
    assert {it["figure"] for it in inv_items} == {it.file for it in items}
    inv_labels = caption_inventory._scan_labels(doc)
    assert "fig:fig_roadmap" in inv_labels and "fig:fig_app_en" in inv_labels and "fig:lbl_w2" in inv_labels

    # mcm_structure_checks & package_integration use canonical helpers cleanly.
    cleaned_mcm = mcm_structure_checks._strip_comments(
        "% \\section{Commented}\n\\section{Model \\{1\\} at 50\\%} \\\\% trailing\n"
    )
    heads = mcm_structure_checks.parse_headings_ordered(cleaned_mcm)
    assert len(heads) == 1 and heads[0]["title"] == r"Model \{1\} at 50\%"
    bodies = package_integration.extract_empheq_bodies(r"\corebox{a = b \\} rest")
    assert len(bodies) == 1 and bodies[0][1] == r"a = b \\"


def test_prose_lint_figure_rules_uses_canonical_parser(tmp_path: Path) -> None:
    sec = tmp_path / "paper" / "sections" / "5_problem1.tex"
    sec.parent.mkdir(parents=True)
    sec.write_text(
        "\\paperfigure[0.8\\textwidth]\n"
        "  % comment between args\n"
        "  {fig_multi}\n"
        "  {Multiline caption}\n"
        "  {fig_multi}\n"
        "如图~\\ref{fig:fig_multi}所示，指标提升 12.5\\%。\n",
        encoding="utf-8",
    )
    advisories: list[str] = []
    prose_lint._figure_rules(tmp_path, [sec], advisories)
    assert not any("fig_multi" in a for a in advisories), advisories


# ---------------------------------------------------------------------------
# 5. lib.utils.workspace_io & backward-compatible re-exports from evidence.py
# ---------------------------------------------------------------------------


def test_workspace_io_primitives_and_evidence_reexports(tmp_path: Path) -> None:
    # Backward-compatible identity re-exports from lib.visualization.evidence.
    assert evidence.path_in is workspace_io.path_in
    assert evidence.sha is workspace_io.sha
    assert evidence.write_json is workspace_io.write_json

    # path_in bounds resolution inside project root.
    inside = workspace_io.path_in(tmp_path, "reports/DATA.json")
    assert inside == (tmp_path / "reports" / "DATA.json").resolve()
    with pytest.raises(ValueError, match="Path escapes project"):
        workspace_io.path_in(tmp_path, "../outside.json")

    # write_json is atomic (no leftover .tmp), UTF-8 formatted, and readable via read_json / read_text / sha.
    payload = {"name": "中文指标", "value": 42}
    workspace_io.write_json(inside, payload)
    assert not list(inside.parent.glob("*.tmp"))
    assert workspace_io.read_json(inside) == payload
    assert "中文指标" in workspace_io.read_text(inside)
    assert workspace_io.sha(inside) == hashlib.sha256(inside.read_bytes()).hexdigest()

    # UTF-8 BOM reading works cleanly in read_json & read_text.
    bom_file = tmp_path / "bom.json"
    bom_file.write_bytes(b"\xef\xbb\xbf" + json.dumps({"ok": True}).encode("utf-8"))
    assert workspace_io.read_json(bom_file) == {"ok": True}
    assert workspace_io.read_text(bom_file).startswith("{")


def test_non_delivery_lib_callers_decoupled_from_visualization_evidence_io() -> None:
    """Non-delivery modules in publication/, result_contract/, validators/ must import IO helpers from workspace_io."""
    moved = {"path_in", "sha", "write_json"}
    offenders: list[str] = []
    for folder in ("lib/publication", "lib/result_contract", "lib/validators"):
        for py_file in sorted((REPO / folder).rglob("*.py")):
            tree = ast.parse(py_file.read_text(encoding="utf-8-sig"), filename=str(py_file))
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module == "lib.visualization.evidence":
                    bad = [alias.name for alias in node.names if alias.name in moved]
                    if bad:
                        rel = py_file.relative_to(REPO).as_posix()
                        offenders.append(f"{rel}:{node.lineno} imports {bad} from lib.visualization.evidence")
    assert offenders == [], "Unmigrated workspace_io imports:\n" + "\n".join(offenders)
