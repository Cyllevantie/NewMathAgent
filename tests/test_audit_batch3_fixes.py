"""Regression tests for Batch 3 audit fixes (P1-22..P1-26, P2-13..P2-14)."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi import HTTPException

from api.services import (
    model_cards_service,
    model_discovery,
    model_probe_service,
    profile_transaction,
    provider_credentials as api_creds,
    studio_service,
    team_number_service,
    updater_service,
)
from api.services.run_coordinator import RunCoordinator
from api.services.sse_hub import SSEHub
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, ProviderConfig, VisionConfig
from core.figures.studio_prompts import PRINTPLOT_SCRIPT
from core.figures.vision_client import resolve_secondary_vision_config, resolve_vision_config
from core.figures.workbench_service import _figure_preview_url
from core.orchestrator.lifecycle import _collect_engine_secrets, _redact_engine_secrets
from core.patch.discussion_agent import DISCUSSION_TURN_TIMEOUT_S, DiscussionRequest, DiscussionSubAgent
from core.patch.versions import VersionStore
from core.workspace.manager import WorkspaceManager
from core.runner.provider_credentials import (
    API_KEY_NAME,
    API_SCOPE_NAME,
    VISION_API_KEY_NAME,
    VISION_API_SCOPE_NAME,
    VISION_SECONDARY_API_KEY_NAME,
    VISION_SECONDARY_API_SCOPE_NAME,
    resolve_route_credential,
    route_env_var_names,
)
from core.runner.provider_scope import provider_credential_scope
from core.runner.zcode_runner import TurnResult
from core.workspace.paths import WorkspacePaths
from lib.utils.env_file import parse_env_file, sanitized_subprocess_env


# ---------------------------------------------------------------------------
# P1-22: Model discovery redaction
# ---------------------------------------------------------------------------
def test_p1_22_model_discovery_redacts_echoed_secrets(monkeypatch: pytest.MonkeyPatch) -> None:
    secret = "sk-live-secret-echo-9876543210"
    snippet = model_discovery._redact_error_snippet(
        f'Incorrect API key provided: {secret}. Header Authorization: Bearer sk-another-secret-token-xyz',
        secret,
    )
    assert secret not in snippet
    assert "sk-another-secret-token-xyz" not in snippet
    assert "<REDACTED>" in snippet

    class _Resp:
        status_code = 401
        text = f'{{"error": {{"message": "Invalid key {secret} and Bearer sk-extra-key-123456"}}}}'

        def json(self) -> dict[str, Any]:
            return {}

    class _Client:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

        def __enter__(self) -> "_Client":
            return self

        def __exit__(self, *args: Any) -> bool:
            return False

        def get(self, *args: Any, **kwargs: Any) -> _Resp:
            return _Resp()

    monkeypatch.setattr(model_discovery.httpx, "Client", _Client)
    res = model_discovery.discover_models(
        base_url="https://api.example.com/v1",
        api_type="openai-chat-completions",
        api_key=secret,
    )
    assert not res.ok
    assert secret not in res.error
    assert "sk-extra-key-123456" not in res.error
    assert "<REDACTED>" in res.error


# ---------------------------------------------------------------------------
# P1-22: Vision scope binding, legacy invalidation, and workspace isolation
# ---------------------------------------------------------------------------
def test_p1_22_vision_scope_binding_and_workspace_isolation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for var in (
        "VISION_DISABLE",
        "VISION_API_KEY",
        "NMA_VISION_API_KEY_SCOPE",
        "VISION_API_BASE",
        "VISION_MODEL",
        "VISION_API_TYPE",
        "VISION_SECONDARY_API_KEY",
        "NMA_VISION_SECONDARY_API_KEY_SCOPE",
        "VISION_SECONDARY_API_BASE",
        "VISION_SECONDARY_MODEL",
        "VISION_SECONDARY_API_TYPE",
        "ZCODE_API_KEY",
        "NMA_ZCODE_API_KEY_SCOPE",
    ):
        monkeypatch.delenv(var, raising=False)

    paths = AppPaths(root=tmp_path / "app")
    paths.config_dir.mkdir(parents=True, exist_ok=True)

    primary = ProviderConfig(
        id="primary",
        api_type="anthropic-messages",
        base_url="https://primary.example",
        model_id="claude-sonnet-5",
    )
    prof_a = ModelProfile(
        provider=primary,
        vision=VisionConfig(
            enabled=True,
            use_primary_provider=False,
            api_type="openai-chat-completions",
            base_url="https://vision-a.example/v1",
            model_id="vision-a",
            secondary_api_type="openai-chat-completions",
            secondary_base_url="https://vision-sec-a.example/v1",
            secondary_model_id="vision-sec-a",
        ),
    )
    profile_transaction.save_profile_transaction(
        paths,
        prof_a,
        api_key="sk-primary-key-111111",
        extra_secrets={
            VISION_API_KEY_NAME: "sk-vision-a-222222",
            VISION_SECONDARY_API_KEY_NAME: "sk-vision-sec-a-333333",
        },
    )

    env_vals = parse_env_file(paths.env_file)
    assert env_vals[VISION_API_SCOPE_NAME] == provider_credential_scope(
        "openai-chat-completions", "https://vision-a.example/v1"
    )
    assert env_vals[VISION_SECONDARY_API_SCOPE_NAME] == provider_credential_scope(
        "openai-chat-completions", "https://vision-sec-a.example/v1"
    )

    cfg_a = resolve_vision_config(paths, profile=prof_a)
    assert cfg_a is not None and cfg_a.api_key == "sk-vision-a-222222"

    # Switching vision base_url without entering a new key must NOT send vision-a's key to vision-b.
    prof_b = prof_a.model_copy(deep=True)
    prof_b.vision.base_url = "https://vision-b.example/v1"
    profile_transaction.save_profile_transaction(paths, prof_b)
    assert resolve_vision_config(paths, profile=prof_b) is None

    # Primary-provider mode must NOT fall back to an unrelated VISION_API_KEY when primary key is missing.
    paths2 = AppPaths(root=tmp_path / "app2")
    paths2.config_dir.mkdir(parents=True, exist_ok=True)
    paths2.env_file.write_text(f"{VISION_API_KEY_NAME}=sk-stale-unscoped-vision-key\n", encoding="utf-8")
    prof_prim_vis = ModelProfile(
        provider=primary,
        vision=VisionConfig(enabled=True, use_primary_provider=True),
    )
    assert resolve_vision_config(paths2, profile=prof_prim_vis) is None

    # Workspace override must NOT read unscoped global VISION_API_KEY / VISION_SECONDARY_API_KEY.
    paths2.env_file.write_text(
        f"{VISION_API_KEY_NAME}=sk-global-unscoped-111111\n"
        f"{VISION_SECONDARY_API_KEY_NAME}=sk-global-sec-unscoped-222222\n",
        encoding="utf-8",
    )
    ws = WorkspacePaths(tmp_path / "ws_isolated")
    ws.ensure_dirs()
    ws_prof = ModelProfile(
        provider=primary,
        vision=VisionConfig(
            enabled=True,
            use_primary_provider=False,
            api_type="openai-chat-completions",
            base_url="https://ws-vision.example/v1",
            model_id="ws-vis-model",
            secondary_api_type="openai-chat-completions",
            secondary_base_url="https://ws-vision-sec.example/v1",
            secondary_model_id="ws-vis-sec-model",
        ),
    )
    ws.model_profile_json.write_text(ws_prof.model_dump_json(indent=2), encoding="utf-8")
    assert resolve_vision_config(paths2, ws=ws, profile=ws_prof) is None
    assert resolve_secondary_vision_config(paths2, ws=ws, profile=ws_prof) is None


# ---------------------------------------------------------------------------
# P1-22: Plot subprocess env scrubbing (helper + standalone PRINTPLOT_SCRIPT)
# ---------------------------------------------------------------------------
def test_p1_22_plot_subprocess_env_scrubs_all_secrets(tmp_path: Path) -> None:
    dirty = {
        "PATH": os.environ.get("PATH", ""),
        "NMA_WORK_DIR": str(tmp_path),
        "NMA_FIG_OUT_PDF": str(tmp_path / "fig.pdf"),
        "ZCODE_API_KEY": "sk-zcode-secret",
        "ZCODE_U4_API_KEY": "sk-u4-secret",
        "NMA_CARD_ALPHA_API_KEY": "sk-card-secret",
        "VISION_SECONDARY_API_KEY": "sk-vis-sec-secret",
        "OPENAI_API_KEY": "sk-openai-secret",
        "ANTHROPIC_API_KEY": "sk-anthropic-secret",
        "AMINER_API_KEY": "sk-aminer-secret",
        "GITHUB_TOKEN": "ghp_secret_token_123456",
        "CUSTOM_SECRET": "top-secret-val",
    }
    clean = sanitized_subprocess_env(dirty)
    assert clean["NMA_WORK_DIR"] == str(tmp_path)
    assert clean["NMA_FIG_OUT_PDF"] == str(tmp_path / "fig.pdf")
    for leaked in (
        "ZCODE_API_KEY",
        "ZCODE_U4_API_KEY",
        "NMA_CARD_ALPHA_API_KEY",
        "VISION_SECONDARY_API_KEY",
        "OPENAI_API_KEY",
        "ANTHROPIC_API_KEY",
        "AMINER_API_KEY",
        "GITHUB_TOKEN",
        "CUSTOM_SECRET",
    ):
        assert leaked not in clean

    # Real standalone PRINTPLOT_SCRIPT child-process check.
    sandbox = tmp_path / "sandbox"
    sandbox.mkdir()
    (sandbox / "printplot.py").write_text(PRINTPLOT_SCRIPT, encoding="utf-8")
    dump_path = sandbox / "env_dump.json"
    (sandbox / "plot.py").write_text(
        f"import json, os, pathlib\n"
        f"pathlib.Path({str(dump_path)!r}).write_text(json.dumps(dict(os.environ)), encoding='utf-8')\n"
        f"out = os.environ.get('NMA_FIG_OUT_PDF')\n"
        f"if out: pathlib.Path(out).write_bytes(b'%PDF-1.4\\n')\n",
        encoding="utf-8",
    )
    run_env = os.environ.copy()
    repo_root = str(Path(__file__).resolve().parents[1])
    run_env.update(
        {
            "PYTHONPATH": repo_root,
            "OPENAI_API_KEY": "sk-openai-leaked-test",
            "ZCODE_U4_API_KEY": "sk-u4-leaked-test",
            "NMA_CARD_TEST_API_KEY": "sk-card-leaked-test",
            "VISION_SECONDARY_API_KEY": "sk-vis-sec-leaked-test",
            "AMINER_API_KEY": "sk-aminer-leaked-test",
        }
    )
    subprocess.run(
        [sys.executable, str(sandbox / "printplot.py"), "plot.py"],
        cwd=str(sandbox),
        env=run_env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert dump_path.is_file()
    child_env = json.loads(dump_path.read_text(encoding="utf-8"))
    for secret_var in (
        "OPENAI_API_KEY",
        "ZCODE_U4_API_KEY",
        "NMA_CARD_TEST_API_KEY",
        "VISION_SECONDARY_API_KEY",
        "AMINER_API_KEY",
    ):
        assert secret_var not in child_env


# ---------------------------------------------------------------------------
# P1-22 & P1-24: Lifecycle MCP secrets + Discussion timeout, boundary & redaction
# ---------------------------------------------------------------------------
def test_p1_22_and_p1_24_mcp_secrets_and_discussion_hardening(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = AppPaths(root=tmp_path / "app")
    paths.config_dir.mkdir(parents=True, exist_ok=True)
    ws = WorkspacePaths(tmp_path / "ws_disc")
    ws.ensure_dirs()

    aminer_secret = "aminer-secret-token-987654321"
    mcp_secret = "mcp-custom-secret-123456789"
    chat_secret = "sk-chat-secret-key-555555555"

    paths.env_file.write_text(
        f"AMINER_API_KEY={aminer_secret}\n"
        f"{API_KEY_NAME}={chat_secret}\n"
        f"{API_SCOPE_NAME}={provider_credential_scope('anthropic-messages', 'https://primary.example')}\n",
        encoding="utf-8",
    )
    (paths.config_dir / "mcp_servers.json").write_text(
        json.dumps(
            {
                "servers": [
                    {
                        "name": "custom_ext",
                        "env": {"CUSTOM_API_KEY": mcp_secret},
                        "headers": {"Authorization": f"Bearer {mcp_secret}"},
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    profile = ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="anthropic-messages",
            base_url="https://primary.example",
            model_id="claude-sonnet-5",
        )
    )
    dummy_engine = SimpleNamespace(ws=ws, profile=profile, api_key=chat_secret, app_paths=paths)
    collected = _collect_engine_secrets(dummy_engine)
    assert aminer_secret in collected
    assert mcp_secret in collected
    assert chat_secret in collected
    redacted = _redact_engine_secrets(
        dummy_engine, f"err aminer={aminer_secret} mcp={mcp_secret} chat={chat_secret}"
    )
    assert aminer_secret not in redacted
    assert mcp_secret not in redacted
    assert chat_secret not in redacted

    # DiscussionSubAgent: bounded timeout, absolute workspace boundary, and history/live-event redaction.
    assert 0 < DISCUSSION_TURN_TIMEOUT_S <= 900.0
    captured: dict[str, Any] = {}

    class _FakeRunner:
        engine_mode = "custom"

        def run_turn(self, **kwargs: Any) -> TurnResult:
            captured.update(kwargs)
            on_event = kwargs.get("on_event")
            if callable(on_event):
                on_event(
                    SimpleNamespace(
                        kind="tool_error",
                        tool_name="Read",
                        text=f"tool failed with {chat_secret} and {mcp_secret}",
                        raw={"arguments": f"Authorization: Bearer {aminer_secret}"},
                    )
                )
            return TurnResult(
                exit_code=0,
                response_text=f"Reply mentioning {chat_secret} and {aminer_secret}",
                session_id="sess-1",
                home_dir=ws.root,
                engine_mode="custom",
                elapsed_s=0.1,
                error_message="",
            )

        def resume_turn(self, **kwargs: Any) -> TurnResult:
            return self.run_turn(**kwargs)

    agent = DiscussionSubAgent(ws, profile, chat_secret, app_paths=paths, runner=_FakeRunner())  # type: ignore[arg-type]
    reply = agent.chat(DiscussionRequest(message="帮我检查一下模型结果"))
    assert captured.get("timeout_s") == DISCUSSION_TURN_TIMEOUT_S
    prompt_text = str(captured.get("prompt") or "")
    assert ws.work_dir.resolve().as_posix() in prompt_text
    assert chat_secret not in reply.reply
    assert aminer_secret not in reply.reply

    hist_text = ws.chat_history_jsonl.read_text(encoding="utf-8")
    assert chat_secret not in hist_text
    assert aminer_secret not in hist_text
    assert mcp_secret not in hist_text


# ---------------------------------------------------------------------------
# P1-23: Vision primary probe priority & Artist inheriting custom U4 (no 409)
# ---------------------------------------------------------------------------
def test_p1_23_vision_primary_probe_priority_and_artist_u4_status(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for var in ("ZCODE_API_KEY", "NMA_ZCODE_API_KEY_SCOPE", "ZCODE_U4_API_KEY", "NMA_ZCODE_U4_API_KEY_SCOPE", "VISION_API_KEY", "NMA_VISION_API_KEY_SCOPE"):
        monkeypatch.delenv(var, raising=False)

    paths = AppPaths(root=tmp_path / "app")
    paths.config_dir.mkdir(parents=True, exist_ok=True)
    primary = ProviderConfig(
        id="primary",
        api_type="anthropic-messages",
        base_url="https://primary.example",
        model_id="claude-sonnet-5",
    )
    u4_prov = ProviderConfig(
        id="u4",
        api_type="openai-chat-completions",
        base_url="https://u4-custom.example/v1",
        model_id="u4-coder",
    )
    profile = ModelProfile(
        provider=primary,
        unit_model_overrides={"U4": u4_prov},
        vision=VisionConfig(enabled=True, use_primary_provider=True),
    )

    u4_key_name, u4_scope_name = route_env_var_names("U4")
    paths.env_file.write_text(
        "\n".join(
            [
                f"{API_KEY_NAME}=sk-primary-real-111111",
                f"{API_SCOPE_NAME}={provider_credential_scope('anthropic-messages', 'https://primary.example')}",
                f"{u4_key_name}=sk-u4-custom-222222",
                f"{u4_scope_name}={provider_credential_scope('openai-chat-completions', 'https://u4-custom.example/v1')}",
                f"{VISION_API_KEY_NAME}=sk-stale-vision-999999",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    # Vision primary mode must resolve primary key, NOT stale VISION_API_KEY.
    vis_probe_key = model_probe_service.resolve_profile_probe_credential(
        paths,
        profile,
        api_type="anthropic-messages",
        base_url="https://primary.example",
        route_slot="vision",
    )
    assert vis_probe_key == "sk-primary-real-111111"

    # Artist inheriting custom U4 in global Settings (ws_env=None) must resolve U4 key without 409.
    artist_probe_key = model_probe_service.resolve_profile_probe_credential(
        paths,
        profile,
        api_type="openai-chat-completions",
        base_url="https://u4-custom.example/v1",
        route_slot="artist_1",
    )
    assert artist_probe_key == "sk-u4-custom-222222"

    # Route credentials status reflects artist U4 inheritance AND vision/visionSecondary entries.
    statuses = api_creds.read_route_credentials_status(paths, profile)
    assert statuses["artist_1"]["effective_bound"] is True
    assert statuses["artist_1"]["inherits_u4_key"] is True
    assert statuses["artist_1"]["api_key_bound"] is False
    assert "vision" in statuses
    assert statuses["vision"]["effective_bound"] is True
    assert statuses["vision"]["effective_source"] == "primary"
    assert "visionSecondary" in statuses


# ---------------------------------------------------------------------------
# P1-24: Undo v1 vs v2 relative path normalization
# ---------------------------------------------------------------------------
def test_p1_24_versions_v1_v2_path_normalization_blocks_stale_undo(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws_undo")
    ws.ensure_dirs()
    fig_pdf = ws.figures_dir / "fig_1.pdf"
    fig_pdf.write_bytes(b"%PDF-v0")

    store = VersionStore(ws)
    # Create v1 snapshot (stores rel_path = "figures/fig_1.pdf")
    store.create_snapshot("v1-redraw", ["figures/fig_1.pdf"], label="v1 redraw")
    fig_pdf.write_bytes(b"%PDF-v1")

    # Create v2 focus_patch snapshot touching the SAME file as "work/figures/fig_1.pdf"
    store.begin_patch("v2-focus", label="v2 focus", metadata={"unit": "U4"})
    fig_pdf.write_bytes(b"%PDF-v2-newer")
    store.finish_patch("v2-focus")

    # Attempting to undo older v1 snapshot MUST detect the newer v2 snapshot and block!
    res = store.undo_patch("v1-redraw")
    assert res.ok is False
    assert fig_pdf.read_bytes() == b"%PDF-v2-newer"


# ---------------------------------------------------------------------------
# P1-24: RunCoordinator atomic locking for figure_regenerate and /team-number
# ---------------------------------------------------------------------------
def test_p1_24_coordinator_blocks_concurrent_figure_regen_and_team_number(tmp_path: Path) -> None:
    paths = AppPaths(root=tmp_path / "app_coord")
    paths.config_dir.mkdir(parents=True, exist_ok=True)
    paths.workspaces_dir.mkdir(parents=True, exist_ok=True)
    ws = WorkspacePaths(paths.workspaces_dir / "proj1")
    ws.ensure_dirs()
    coord = RunCoordinator(WorkspaceManager(paths), SSEHub())

    # Exclusive op active -> non-exclusive figure_regenerate with reject_if_exclusive MUST fail atomically.
    focus_op = coord.begin_operation("proj1", "focus_patch", exclusive=True, emit_sse=False)
    try:
        with pytest.raises(RuntimeError):
            coord.begin_operation(
                "proj1",
                "figure_regenerate",
                exclusive=False,
                emit_sse=False,
                reject_if_running=True,
                reject_if_exclusive=True,
                include_figure_ops=False,
            )

        # team-number routed through coordinator MUST also fail with 409 while op active.
        with pytest.raises(HTTPException) as team_exc:
            team_number_service.sync_team_number_to_paper(
                ws, None, "proj1", "202612345", coordinator=coord
            )
        assert team_exc.value.status_code == 409
    finally:
        coord.end_operation(focus_op, emit_sse=False)

    # team-number (exclusive + reject_if_any_operation) MUST reject while figure_regenerate is active.
    regen_op = coord.begin_operation(
        "proj1",
        "figure_regenerate",
        exclusive=False,
        emit_sse=False,
        reject_if_running=True,
        reject_if_exclusive=True,
        include_figure_ops=False,
    )
    try:
        with pytest.raises(HTTPException) as team_exc2:
            team_number_service.sync_team_number_to_paper(
                ws, None, "proj1", "202612345", coordinator=coord
            )
        assert team_exc2.value.status_code == 409
    finally:
        coord.end_operation(regen_op, emit_sse=False)


# ---------------------------------------------------------------------------
# P1-25: Non-git ZIP updater records real SHA & local-ahead repo not flagged
# ---------------------------------------------------------------------------
def test_p1_25_updater_zip_sha_and_local_ahead_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    expected_sha = "a1b2c3d4e5f60718293a4b5c6d7e8f9012345678"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.comment = expected_sha.encode("utf-8")
        zf.writestr("NewMathAgent-main/README.md", "hello")
    zip_bytes = buf.getvalue()

    class _ZipResp:
        status_code = 200
        content = zip_bytes

    class _ZipClient:
        def __enter__(self) -> "_ZipClient":
            return self

        def __exit__(self, *args: Any) -> bool:
            return False

        def get(self, url: str) -> _ZipResp:
            return _ZipResp()

    monkeypatch.setattr(updater_service, "_git_bin", lambda: None)
    monkeypatch.setattr(updater_service, "_build_httpx_client", lambda proxy, timeout_s=120.0: _ZipClient())
    monkeypatch.setattr(
        updater_service,
        "_fetch_github_latest_commit",
        lambda owner, repo, branch, proxy, ref="": (expected_sha, "release commit"),
    )

    staging = tmp_path / "staging"
    staging.mkdir()
    src_dir, sha, commit_msg = updater_service._clone_branch_to_staging(
        "https://github.com/owner/repo.git", "owner", "repo", "main", staging, None
    )
    assert src_dir.is_dir()
    assert sha == expected_sha
    assert commit_msg == "release commit"

    # Local git repo ahead of remote_sha when falling back to GitHub API must report has_update=False.
    paths = AppPaths(root=tmp_path / "app_upd")
    paths.config_dir.mkdir(parents=True, exist_ok=True)
    remote_sha = "1111111111111111111111111111111111111111"
    local_sha = "2222222222222222222222222222222222222222"

    monkeypatch.setattr(
        updater_service,
        "_detect_local_repo_info",
        lambda p: {
            "is_git_repo": True,
            "branch": "main",
            "owner": "owner",
            "repo": "repo",
            "repo_slug": "owner/repo",
            "local_sha": local_sha,
            "local_short_sha": local_sha[:7],
            "local_date": "",
            "local_message": "local commit",
            "remote_url": "https://github.com/owner/repo.git",
        },
    )
    monkeypatch.setattr(updater_service, "_check_via_git", lambda *a, **kw: (_ for _ in ()).throw(RuntimeError("net err")))
    monkeypatch.setattr(
        updater_service,
        "_check_via_github_api",
        lambda *a, **kw: {
            "has_update": True,
            "remote_sha": remote_sha,
            "remote_short_sha": remote_sha[:7],
            "behind_count": 10,
            "commits": [{"sha": remote_sha[:7], "message": "old"}],
        },
    )
    monkeypatch.setattr(updater_service, "_git_bin", lambda: "git")

    def _fake_git(args: list[str], cwd: Path, **kw: Any) -> subprocess.CompletedProcess[str]:
        if args[:2] == ["merge-base", "--is-ancestor"]:
            return subprocess.CompletedProcess(args, 0, "", "")
        if args[:2] == ["rev-list", "--count"]:
            return subprocess.CompletedProcess(args, 0, "3\n", "")
        return subprocess.CompletedProcess(args, 1, "", "")

    monkeypatch.setattr(updater_service, "_run_git", _fake_git)
    updater_service._CHECK_CACHE.clear()
    res = updater_service.check_for_updates(paths, force=True)
    assert res["has_update"] is False
    assert res["behind_count"] == 0
    assert res["ahead_count"] == 3


# ---------------------------------------------------------------------------
# P2-13: Deleting a model card migrates workspace keys & reports workspace usage
# ---------------------------------------------------------------------------
def test_p2_13_delete_model_card_migrates_workspace_keys(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for var in (
        "VISION_DISABLE",
        "VISION_API_BASE",
        "VISION_MODEL",
        "VISION_API_TYPE",
        "ZCODE_U3_API_KEY",
        "NMA_ZCODE_U3_API_KEY_SCOPE",
        "VISION_API_KEY",
        "NMA_VISION_API_KEY_SCOPE",
    ):
        monkeypatch.delenv(var, raising=False)

    paths = AppPaths(root=tmp_path / "app")
    paths.config_dir.mkdir(parents=True, exist_ok=True)
    paths.workspaces_dir.mkdir(parents=True, exist_ok=True)

    card_key = "sk-card-shared-ws-secret-777777"
    created = model_cards_service.create_model_card(
        paths,
        name="Shared WS Card",
        api_type="openai-chat-completions",
        base_url="https://card-ws.example/v1",
        model_id="card-model-x",
        api_key=card_key,
    )
    card_id = (created.get("card") or created)["id"]

    ws = WorkspacePaths(paths.workspaces_dir / "ws_bound")
    ws.ensure_dirs()
    ws_prof = ModelProfile(
        provider=ProviderConfig(
            id="primary",
            api_type="anthropic-messages",
            base_url="https://primary.example",
            model_id="claude-sonnet-5",
        ),
        unit_model_overrides={
            "U3": ProviderConfig(
                id="u3",
                api_type="openai-chat-completions",
                base_url="https://card-ws.example/v1",
                model_id="card-model-x",
            )
        },
        vision=VisionConfig(
            enabled=True,
            use_primary_provider=False,
            api_type="openai-chat-completions",
            base_url="https://card-ws.example/v1",
            model_id="card-model-x",
        ),
        slot_card_ids={"U3": card_id, "vision": card_id},
    )
    ws.model_profile_json.write_text(ws_prof.model_dump_json(indent=2), encoding="utf-8")

    global_prof = ModelProfile(provider=ws_prof.provider)
    listing = model_cards_service.list_cards_payload(paths, global_prof)
    matched = [c for c in listing["cards"] if c["id"] == card_id][0]
    assert any("ws_bound" in s for s in matched["usedBySlots"])
    assert any("ws_bound" in s for s in matched["usedByWorkspaces"])

    # Deleting the card must migrate keys into ws/.workspace/.env before deleting card secret!
    model_cards_service.delete_model_card(paths, card_id)
    updated_ws_prof = ModelProfile.model_validate_json(ws.model_profile_json.read_text(encoding="utf-8"))
    assert "U3" not in updated_ws_prof.slot_card_ids
    assert "vision" not in updated_ws_prof.slot_card_ids

    # Workspace still resolves both U3 and Vision cleanly after card deletion!
    u3_resolved = resolve_route_credential(
        paths,
        updated_ws_prof,
        "openai-chat-completions",
        "https://card-ws.example/v1",
        route_slot="U3",
        ws_env_file=ws.env_file,
    )
    assert u3_resolved == card_key
    vis_resolved = resolve_vision_config(paths, ws=ws, profile=updated_ws_prof)
    assert vis_resolved is not None and vis_resolved.api_key == card_key


# ---------------------------------------------------------------------------
# P2-14: Text-preview whitelist alignment & workbench preview_url parity
# ---------------------------------------------------------------------------
def test_p2_14_text_preview_exts_and_preview_url_parity(tmp_path: Path) -> None:
    for ext in (".log", ".xml", ".html", ".css", ".js", ".ts", ".tsx", ".jsonl"):
        assert ext in studio_service.READABLE_TEXT_EXTS

    ws = WorkspacePaths(tmp_path / "ws_prev")
    ws.ensure_dirs()
    pdf = ws.figures_dir / "fig_demo.pdf"
    png = ws.figures_dir / "fig_demo.png"
    svg = ws.figures_dir / "fig_demo.svg"
    pdf.write_bytes(b"%PDF-1.4\n%%EOF\n")
    png.write_bytes(b"\x89PNG\r\n\x1a\n1234")
    svg.write_text("<svg xmlns='http://www.w3.org/2000/svg'/>", encoding="utf-8")

    wb_url = _figure_preview_url(ws, "proj_x", pdf, png, svg)
    st_pdf = pdf.stat()
    st_png = png.stat()
    expected_v = f"{st_pdf.st_mtime_ns:x}-{st_pdf.st_size:x}-{st_pdf.st_ino:x}.{st_png.st_mtime_ns:x}-{st_png.st_size:x}-{st_png.st_ino:x}"
    assert "path=work%2Ffigures%2Ffig_demo.pdf" in wb_url
    assert f"v={expected_v}" in wb_url


def test_p1_22_workflow_redo_uses_primary_not_u4_explicit_key() -> None:
    src = (Path(__file__).resolve().parents[1] / "api" / "services" / "workflow_service.py").read_text(encoding="utf-8")
    # Ensure unified_regen no longer passes U4's credential as primary explicit_key into regenerate_single_figure_version.
    idx = src.index("def _execute_figure_redo_op")
    block = src[idx : idx + 2500]
    assert 'read_profile_slot_credential(self.app_paths, profile, "U4"' not in block
    assert "read_profile_credential" in block

