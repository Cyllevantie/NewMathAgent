"""Regression tests for Batch 2 Track B2-2 Backend API & Services P2 fixes."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

import pymupdf
import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.services import figure_paper_sync, model_cards_service, team_number_service
from api.services.env_store import read_secret_with_origin
from api.services.provider_credentials import save_provider_credential
from api.services.run_coordinator import ActiveRun, RunCoordinator
from api.services.sse_hub import SSEHub
from core.context.live_thinking import LiveThinkingStore
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ModelProfile, ProviderConfig
from core.orchestrator.ledger import UnitLedger
from core.orchestrator.run_lock import WorkspaceRunLock
from core.patch.discussion_agent import DiscussionTurnReply
from core.runner.profile_router import save_model_profile
from core.runner.provider_credentials import card_env_var_names
from core.workspace.manager import UploadedFile, WorkspaceManager
from core.workspace.paths import WorkspacePaths


def _make_paths(tmp_path: Path, *, with_key: bool = True) -> AppPaths:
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
    if with_key:
        save_provider_credential(paths, profile.provider.api_type, profile.provider.base_url, "sk-primary-bound-1111")
    return paths


def _make_pdf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open() as doc:
        doc.new_page(width=400, height=200).insert_text((36, 60), text, fontsize=11)
        doc.save(path)


# ---------------------------------------------------------------------------
# 1. RunCoordinator: corrupt bg_tasks/registry.json must not block cancel/shutdown
# ---------------------------------------------------------------------------


def test_b2_1_corrupt_bg_task_registry_does_not_block_cancel_or_shutdown(tmp_path: Path) -> None:
    paths = _make_paths(tmp_path)
    wm = WorkspaceManager(paths)
    hub = SSEHub()
    coord = RunCoordinator(wm, hub)

    meta = wm.create_workspace(
        name="Corrupt BG Registry",
        contest="mcm",
        uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"Problem")],
    )
    ws = wm.workspace_paths(meta.project_id)
    bg_dir = ws.tmp_dir / "bg_tasks"
    bg_dir.mkdir(parents=True, exist_ok=True)
    (bg_dir / "registry.json").write_text("{corrupt-json", encoding="utf-8")

    ws_lock = WorkspaceRunLock(ws, unit="U3")
    ws_lock.acquire()
    cancel_evt = threading.Event()
    stopped = threading.Event()

    def _worker() -> None:
        cancel_evt.wait(timeout=5.0)
        stopped.set()

    worker = threading.Thread(target=_worker, daemon=True)
    active = ActiveRun(
        project_id=meta.project_id,
        run_id=ws_lock.run_id,
        start_unit="U3",
        cancel_event=cancel_evt,
        lock=ws_lock,
        thread=worker,
    )
    coord.register_run(active)
    worker.start()

    # Direct terminate_active_run must not raise despite corrupt bg_tasks/registry.json.
    killed = coord.terminate_active_run(active)
    assert isinstance(killed, list)
    assert cancel_evt.is_set()
    assert stopped.wait(timeout=3.0)

    # shutdown_all must also succeed cleanly and release the lock even with a corrupt registry.
    stopped_projects: list[str] = []
    coord.shutdown_all(on_run_stopped=stopped_projects.append, timeout_s=3.0)
    assert stopped_projects == [meta.project_id]
    assert not ws.run_lock_file.exists()


# ---------------------------------------------------------------------------
# 2. Model Cards: transactional rollback, legacy migration without .corrupt spam,
#    and CorruptStateFileError -> HTTP 500 (not 400)
# ---------------------------------------------------------------------------


def test_b2_2_update_and_delete_model_card_rollback_on_second_write_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _make_paths(tmp_path)
    created = model_cards_service.create_model_card(
        paths,
        name="Card One",
        api_type="openai-chat-completions",
        base_url="https://one.example.com/v1",
        model_id="model-v1",
        api_key="sk-card-one-1111",
    )
    card_id = created["card"]["id"]
    kn, sn = card_env_var_names(card_id)

    orig_cards_bytes = paths.model_cards_file.read_bytes()
    orig_env_bytes = paths.env_file.read_bytes()

    # A. update_model_card: write_secrets succeeds, then save_model_cards_store raises OSError -> both roll back!
    def _boom_save(*_args: Any, **_kwargs: Any) -> None:
        raise OSError("simulated disk full during save_model_cards_store")

    monkeypatch.setattr(model_cards_service, "save_model_cards_store", _boom_save)
    with pytest.raises(OSError, match="disk full"):
        model_cards_service.update_model_card(
            paths,
            card_id,
            name="Card One Updated",
            api_type="openai-chat-completions",
            base_url="https://two.example.com/v1",
            model_id="model-v2",
            api_key="sk-card-two-2222",
        )

    assert paths.model_cards_file.read_bytes() == orig_cards_bytes
    assert paths.env_file.read_bytes() == orig_env_bytes
    key_after, scope_after = read_secret_with_origin(kn, sn, paths)
    assert key_after == "sk-card-one-1111"
    assert "one.example.com" in scope_after

    # Restore save_model_cards_store and simulate delete_secrets failing during delete_model_card -> both roll back!
    monkeypatch.undo()

    def _boom_delete(*_args: Any, **_kwargs: Any) -> None:
        raise OSError("simulated permission denied during delete_secrets")

    monkeypatch.setattr(model_cards_service, "delete_secrets", _boom_delete)
    with pytest.raises(OSError, match="permission denied"):
        model_cards_service.delete_model_card(paths, card_id)

    assert paths.model_cards_file.read_bytes() == orig_cards_bytes
    assert paths.env_file.read_bytes() == orig_env_bytes
    store_after = model_cards_service.load_model_cards_store(paths)
    assert [c.id for c in store_after.cards] == [card_id]


def test_b2_2_legacy_image_gen_cards_migrated_without_corrupt_backup_spam(tmp_path: Path) -> None:
    paths = _make_paths(tmp_path)
    model_cards_service.create_model_card(
        paths,
        name="Keep Me",
        api_type="anthropic-messages",
        base_url="https://keep.example.com/v1",
        model_id="claude-sonnet-5",
        api_key="sk-keep-1111",
    )
    raw = json.loads(paths.model_cards_file.read_text(encoding="utf-8"))
    raw["cards"].extend(
        [
            {
                "id": "card_old_oai_img",
                "name": "Legacy OpenAI Image",
                "cardKind": "image_gen",
                "apiType": "openai-images",
                "baseUrl": "https://legacy.example.com/v1",
                "modelId": "gpt-image-1",
            },
            {
                "id": "card_old_gem_img",
                "name": "Legacy Gemini Image",
                "cardKind": "general",
                "apiType": "google-gemini-image",
                "baseUrl": "https://legacy.example.com/v1",
                "modelId": "gemini-image-2",
            },
        ]
    )
    paths.model_cards_file.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")

    # Repeated loads must strip legacy image_gen cards without creating ANY .corrupt.* backup files.
    for _ in range(3):
        store = model_cards_service.load_model_cards_store(paths)
        assert [c.name for c in store.cards] == ["Keep Me"]

    corrupt_backups = list(paths.config_dir.glob("model_cards.json.corrupt.*"))
    assert corrupt_backups == []


def test_b2_2_corrupt_model_cards_routes_return_500_corrupt_error_not_400(tmp_path: Path) -> None:
    paths = _make_paths(tmp_path)
    paths.model_cards_file.write_text('{"schemaVersion": 1, "cards": [broken', encoding="utf-8")

    app = create_app(paths)
    with TestClient(app) as client:
        r_get = client.get("/api/model_cards")
        assert r_get.status_code == 500
        assert r_get.json()["detail"]["code"] == "corrupt_state_file"
        assert r_get.json()["detail"]["degraded"] is True

        r_post = client.post(
            "/api/model_cards",
            json={
                "name": "New Card",
                "apiType": "anthropic-messages",
                "baseUrl": "https://api.example.com/v1",
                "modelId": "claude-sonnet-5",
                "apiKey": "sk-new-1111",
            },
        )
        assert r_post.status_code == 500
        assert r_post.json()["detail"]["code"] == "corrupt_state_file"

        r_put = client.put(
            "/api/model_cards/card_missing",
            json={
                "name": "Updated Card",
                "apiType": "anthropic-messages",
                "baseUrl": "https://api.example.com/v1",
                "modelId": "claude-sonnet-5",
                "apiKey": "sk-upd-1111",
            },
        )
        assert r_put.status_code == 500
        assert r_put.json()["detail"]["code"] == "corrupt_state_file"

        r_del = client.delete("/api/model_cards/card_missing")
        assert r_del.status_code == 500
        assert r_del.json()["detail"]["code"] == "corrupt_state_file"

        r_disc = client.post(
            "/api/model_cards/discover",
            json={
                "cardId": "card_missing",
                "apiType": "anthropic-messages",
                "baseUrl": "https://api.example.com/v1",
            },
        )
        assert r_disc.status_code == 500
        assert r_disc.json()["detail"]["code"] == "corrupt_state_file"

        r_test = client.post(
            "/api/model_cards/test",
            json={
                "cardId": "card_missing",
                "apiType": "anthropic-messages",
                "baseUrl": "https://api.example.com/v1",
                "modelId": "claude-sonnet-5",
            },
        )
        assert r_test.status_code == 500
        assert r_test.json()["detail"]["code"] == "corrupt_state_file"


# ---------------------------------------------------------------------------
# 3. figure_paper_sync: generator timeout/OSError rollback, env sanitization,
#    and ensure_within_dir destination validation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("exc_factory", [
    lambda: subprocess.TimeoutExpired(cmd=["python", "gen_fig_a.py"], timeout=120),
    lambda: OSError("cannot spawn python"),
])
def test_b2_3_generator_timeout_and_oserror_restore_backups(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, exc_factory
) -> None:
    ws = WorkspacePaths(tmp_path / "ws_gen_err")
    ws.ensure_dirs()
    (ws.paper_dir / "figures").mkdir(parents=True, exist_ok=True)
    (ws.paper_dir / "sections").mkdir(parents=True, exist_ok=True)
    _make_pdf(ws.figures_dir / "fig_a.pdf", "new upstream")
    dst = ws.paper_dir / "figures" / "fig_a.pdf"
    _make_pdf(dst, "original paper fig")
    original_bytes = dst.read_bytes()
    (ws.paper_dir / "figures" / "gen_fig_a.py").write_text("print('hi')\n", encoding="utf-8")
    (ws.paper_dir / "sections" / "s1.tex").write_text(r"\paperfigure{fig_a}{Cap}{lbl}", encoding="utf-8")

    def _failing_run(*_args: Any, **_kwargs: Any) -> Any:
        # Simulate generator corrupting dst before timing out / failing.
        dst.write_bytes(b"PARTIAL-CORRUPT-WRITE")
        raise exc_factory()

    monkeypatch.setattr(figure_paper_sync.subprocess, "run", _failing_run)

    res = figure_paper_sync.sync_figure_to_paper(ws, "fig_a")
    assert res["paper_synced"] is False
    assert "已回滚" in res["note"]
    assert dst.read_bytes() == original_bytes


def test_b2_3_generator_env_sanitized_and_utf8_agg_set(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws = WorkspacePaths(tmp_path / "ws_gen_env")
    ws.ensure_dirs()
    (ws.paper_dir / "figures").mkdir(parents=True, exist_ok=True)
    (ws.paper_dir / "sections").mkdir(parents=True, exist_ok=True)
    _make_pdf(ws.figures_dir / "fig_env.pdf", "upstream")
    dst = ws.paper_dir / "figures" / "fig_env.pdf"
    _make_pdf(dst, "old")

    env_dump_path = ws.paper_dir / "figures" / "observed_env.json"
    (ws.paper_dir / "figures" / "gen_fig_env.py").write_text(
        "\n".join(
            [
                "import json, os, shutil",
                "from pathlib import Path",
                "here = Path(__file__).resolve().parent",
                "Path(here / 'observed_env.json').write_text(json.dumps(dict(os.environ)), encoding='utf-8')",
                "shutil.copy2(here.parent.parent / 'figures' / 'fig_env.pdf', here / 'fig_env.pdf')",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    (ws.paper_dir / "sections" / "s1.tex").write_text(r"\paperfigure{fig_env}{Cap}{lbl}", encoding="utf-8")

    monkeypatch.setenv("OPENAI_API_KEY", "sk-openai-secret")
    monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", "anth-token-secret")
    monkeypatch.setenv("ZCODE_API_KEY", "sk-zcode-secret")
    monkeypatch.setenv("NMA_CARD_ABC_API_KEY", "sk-card-secret")
    monkeypatch.setenv("MY_CUSTOM_ACCESS_TOKEN", "tok-secret")

    def _fake_compile(paper_dir: Path) -> tuple[bool, str]:
        _make_pdf(paper_dir / "main.pdf", "compiled")
        return True, ""

    monkeypatch.setattr(figure_paper_sync, "_run_xelatex", _fake_compile)
    monkeypatch.setattr(figure_paper_sync, "_republish_deliverables", lambda _ws: [])

    res = figure_paper_sync.sync_figure_to_paper(ws, "fig_env")
    assert res["paper_synced"] is True
    observed = json.loads(env_dump_path.read_text(encoding="utf-8"))
    for forbidden in (
        "OPENAI_API_KEY",
        "ANTHROPIC_AUTH_TOKEN",
        "ZCODE_API_KEY",
        "NMA_CARD_ABC_API_KEY",
        "MY_CUSTOM_ACCESS_TOKEN",
    ):
        assert forbidden not in observed
    assert observed.get("PYTHONUTF8") == "1"
    assert observed.get("MPLBACKEND") == "Agg"


def test_b2_3_path_traversal_include_rejected_via_ensure_within_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws = WorkspacePaths(tmp_path / "ws_traversal")
    ws.ensure_dirs()
    (ws.paper_dir / "figures").mkdir(parents=True, exist_ok=True)
    _make_pdf(ws.figures_dir / "fig_safe.pdf", "new version")
    safe_dst = ws.paper_dir / "figures" / "fig_safe.pdf"
    _make_pdf(safe_dst, "old version")
    orig_safe_bytes = safe_dst.read_bytes()
    escaped_target = ws.work_dir / "escaped_fig.pdf"

    # First include is valid, second escapes paper/figures/ -> must fail closed AND roll back first!
    monkeypatch.setattr(
        figure_paper_sync,
        "match_paper_includes",
        lambda _ws, _fid: ["fig_safe.pdf", "../../escaped_fig.pdf"],
    )

    res = figure_paper_sync.sync_figure_to_paper(ws, "fig_safe")
    assert res["paper_synced"] is False
    assert "越界" in res["note"]
    assert not escaped_target.exists()
    assert safe_dst.read_bytes() == orig_safe_bytes


# ---------------------------------------------------------------------------
# 4. team_number_service: clearing team_number recompiles + backup/restore main.pdf
# ---------------------------------------------------------------------------


def test_b2_4_clearing_team_number_triggers_assemble_and_recompile(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mgr = WorkspaceManager(AppPaths(root=tmp_path))
    meta = mgr.create_workspace(
        name="Clear Team Test",
        contest="mcm",
        uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"Problem A")],
        team_number="6543210",
    )
    ws = mgr.workspace_paths(meta.project_id)
    ws.paper_dir.mkdir(parents=True, exist_ok=True)
    (ws.paper_dir / "main.tex").write_text(r"\newcommand{\TeamNumber}{6543210}", encoding="utf-8")
    (ws.paper_dir / "structure.json").write_text(
        json.dumps({"template": "mcm", "team_number": "6543210", "submission": {"paper_name": "{team}.pdf"}}),
        encoding="utf-8",
    )
    _make_pdf(ws.paper_dir / "main.pdf", "old pdf with 6543210")

    calls = {"assemble": 0, "xelatex": 0, "republish": 0}

    def _fake_assemble(root: Path, template: str | None = None, out_dir: Path | None = None) -> dict[str, Any]:
        calls["assemble"] += 1
        target = Path(out_dir or (root / "paper"))
        (target / "main.tex").write_text(r"\newcommand{\TeamNumber}{0000000}", encoding="utf-8")
        st = {"template": "mcm", "team_number": "0000000", "submission": {"paper_name": "{team}.pdf"}}
        (target / "structure.json").write_text(json.dumps(st), encoding="utf-8")
        return st

    def _fake_xelatex(paper_dir: Path) -> tuple[bool, str]:
        calls["xelatex"] += 1
        _make_pdf(paper_dir / "main.pdf", "recompiled pdf with 0000000")
        return True, ""

    def _fake_republish(_ws: Any) -> list[str]:
        calls["republish"] += 1
        return []

    monkeypatch.setattr("lib.paper_structure.assemble", _fake_assemble)
    monkeypatch.setattr(team_number_service, "_run_xelatex", _fake_xelatex)
    monkeypatch.setattr(team_number_service, "_republish_deliverables", _fake_republish)

    # Clearing non-empty -> empty MUST trigger assemble + xelatex + republish!
    res = team_number_service.sync_team_number_to_paper(ws, mgr, meta.project_id, "")
    assert res["paper_synced"] is True
    assert res["team_number"] == ""
    assert mgr.get_workspace(meta.project_id).team_number == ""
    assert calls == {"assemble": 1, "xelatex": 1, "republish": 1}

    # Saving empty again when already empty must NOT recompile unnecessarily.
    res2 = team_number_service.sync_team_number_to_paper(ws, mgr, meta.project_id, "")
    assert res2["paper_synced"] is False
    assert calls == {"assemble": 1, "xelatex": 1, "republish": 1}


def test_b2_4_failed_recompile_restores_existing_main_pdf(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mgr = WorkspaceManager(AppPaths(root=tmp_path))
    meta = mgr.create_workspace(
        name="Backup PDF Test",
        contest="mcm",
        uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"Problem A")],
        team_number="1111111",
    )
    ws = mgr.workspace_paths(meta.project_id)
    ws.paper_dir.mkdir(parents=True, exist_ok=True)
    (ws.paper_dir / "main.tex").write_text(r"\newcommand{\TeamNumber}{1111111}", encoding="utf-8")
    (ws.paper_dir / "structure.json").write_text(
        json.dumps({"template": "mcm", "team_number": "1111111", "submission": {"paper_name": "{team}.pdf"}}),
        encoding="utf-8",
    )
    main_pdf = ws.paper_dir / "main.pdf"
    _make_pdf(main_pdf, "precious working pdf")
    original_pdf_bytes = main_pdf.read_bytes()

    monkeypatch.setattr("lib.paper_structure.assemble", lambda *_a, **_kw: {})

    def _wiping_xelatex(paper_dir: Path) -> tuple[bool, str]:
        # Simulate xelatex truncating/wiping main.pdf on failure.
        (paper_dir / "main.pdf").unlink(missing_ok=True)
        return False, "XeLaTeX failed"

    monkeypatch.setattr(team_number_service, "_run_xelatex", _wiping_xelatex)

    res = team_number_service.sync_team_number_to_paper(ws, mgr, meta.project_id, "2222222")
    assert res["paper_synced"] is False
    assert main_pdf.is_file()
    assert main_pdf.read_bytes() == original_pdf_bytes
    assert not (ws.paper_dir / ".main.pdf.sync-backup").exists()


# ---------------------------------------------------------------------------
# 5. discussion_service: failed reply resumes confirm countdown if paused here
# ---------------------------------------------------------------------------


def test_b2_5_failed_discussion_reply_resumes_paused_confirm_countdown(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _make_paths(tmp_path)
    app = create_app(paths)
    app.state.run_coordinator.confirm_timeout_s = 30.0

    import api.services.workflow_hooks as wh

    class _FailingReplyAgent:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

        def chat(self, req: Any, **_kwargs: Any) -> DiscussionTurnReply:
            return DiscussionTurnReply(
                ok=False,
                epoch_id="ep_fail",
                action="discuss",
                reply="",
                error="upstream model error",
            )

    monkeypatch.setattr(wh, "DiscussionSubAgent", _FailingReplyAgent)

    with TestClient(app) as client:
        pid = client.post(
            "/api/workspaces",
            data={"name": "Disc Fail Resume", "contest": "mcm"},
            files=[("files", ("problem.txt", b"Problem", "text/plain"))],
        ).json()["workspace"]["project_id"]

        # Case A: countdown was running -> paused by chat -> reply.ok is False -> MUST resume!
        app.state.run_coordinator.start_confirm_countdown(pid, "U1", on_expire=lambda _p, _u: None)
        r_fail = client.post(f"/api/workspaces/{pid}/chat", json={"message": "解释模型"})
        assert r_fail.status_code == 200
        body = r_fail.json()
        assert body["accepted"] is False
        assert body["countdown"]["state"] == "running"
        assert body["countdown"]["reason"] == "discussion_failed"

        # Case B: countdown was ALREADY manually paused before chat -> failed reply must NOT unpause it.
        app.state.run_coordinator.pause_confirm_countdown(pid, reason="manual_pause")
        r_fail2 = client.post(f"/api/workspaces/{pid}/chat", json={"message": "再问一次"})
        assert r_fail2.status_code == 200
        assert r_fail2.json()["countdown"]["state"] == "paused"
        assert r_fail2.json()["countdown"]["reason"] == "manual_pause"


# ---------------------------------------------------------------------------
# 6. api/app.py: lifespan clears LiveThinkingStore publisher only if still ours
# ---------------------------------------------------------------------------


def test_b2_6_lifespan_clears_own_live_thinking_publisher_without_clobbering_newer_app(tmp_path: Path) -> None:
    paths1 = _make_paths(tmp_path / "p1")
    paths2 = _make_paths(tmp_path / "p2")

    app1 = create_app(paths1)
    assert LiveThinkingStore._publisher is app1.state.live_thinking_publisher
    with TestClient(app1):
        assert LiveThinkingStore._publisher is app1.state.live_thinking_publisher
    # Exiting lifespan clears the publisher cleanly.
    assert LiveThinkingStore._publisher is None

    # Overlapping apps: app1 shutdown must NOT clobber app2's newer publisher.
    app_a = create_app(paths1)
    with TestClient(app_a):
        app_b = create_app(paths2)
        assert LiveThinkingStore._publisher is app_b.state.live_thinking_publisher
    # app_a's lifespan ended, but app_b's publisher must remain intact.
    assert LiveThinkingStore._publisher is app_b.state.live_thinking_publisher

    # Exiting app_b's lifespan clears it back to None.
    with TestClient(app_b):
        assert LiveThinkingStore._publisher is app_b.state.live_thinking_publisher
    assert LiveThinkingStore._publisher is None


# ---------------------------------------------------------------------------
# 7. SSEHub: trailing telemetry frame delivered after burst + cleanup on close
# ---------------------------------------------------------------------------


def test_b2_7_sse_hub_delivers_trailing_telemetry_frame_and_cleans_up_on_close() -> None:
    async def _exercise() -> tuple[list[str], int, list[str], int]:
        hub = SSEHub(coalesce_interval_s=0.05)
        gen = hub.subscribe("proj_trail", heartbeat_s=5.0)
        first_task = asyncio.create_task(gen.__anext__())
        await asyncio.sleep(0.02)

        # Burst 10 telemetry frames inside the 50ms window.
        for idx in range(10):
            hub.publish("proj_trail", "telemetry", {"step": idx})

        f_lead = await asyncio.wait_for(first_task, timeout=2.0)
        # Trailing frame (step 9) must be flushed automatically after the 50ms window!
        f_trail = await asyncio.wait_for(gen.__anext__(), timeout=2.0)
        coalesced = hub.coalesced_count

        # Streaming live_thinking burst immediately superseded by terminal active=False must NOT flush stale stream!
        for idx in range(5):
            hub.publish(
                "proj_trail",
                "live_thinking",
                {"channel": "U2", "snapshot": {"active": True, "phase": "stream", "text": f"chunk-{idx}"}},
            )
        hub.publish(
            "proj_trail",
            "live_thinking",
            {"channel": "U2", "snapshot": {"active": False, "phase": "idle", "text": ""}},
        )
        lt1 = await asyncio.wait_for(gen.__anext__(), timeout=2.0)
        lt2 = await asyncio.wait_for(gen.__anext__(), timeout=2.0)
        # Wait past the coalesce window and verify no stale streaming chunk arrives.
        with pytest.raises(asyncio.TimeoutError):
            await asyncio.wait_for(gen.__anext__(), timeout=0.12)

        # Queue another trailing event, then close_all() and verify timers & pending buffers are cleaned up.
        hub.publish("proj_trail", "telemetry", {"step": 100})
        hub.publish("proj_trail", "telemetry", {"step": 101})
        hub.close_all()
        remaining_timers = len(hub._trailing_timers) + len(hub._pending_coalesced)
        await gen.aclose()
        return [f_lead, f_trail], coalesced, [lt1, lt2], remaining_timers

    telemetry_frames, coalesced, lt_frames, remaining_timers = asyncio.run(_exercise())
    assert '"step": 0' in telemetry_frames[0]
    assert '"step": 9' in telemetry_frames[1]
    assert coalesced == 9
    assert '"text": "chunk-0"' in lt_frames[0]
    assert '"active": false' in lt_frames[1]
    assert remaining_timers == 0


# ---------------------------------------------------------------------------
# 8. workflow_service: confirm_unit reads meta.u1_confirm_mode + start_run
#    pre-validates credentials synchronously
# ---------------------------------------------------------------------------


def test_b2_8_confirm_unit_uses_workspace_meta_u1_confirm_mode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from core.orchestrator import checkpoints

    paths = _make_paths(tmp_path)
    app = create_app(paths)
    svc = app.state.workflow_service

    with TestClient(app) as client:
        for expected_mode in ("auto", "manual"):
            pid = client.post(
                "/api/workspaces",
                data={"name": f"Confirm Mode {expected_mode}", "contest": "mcm", "u1_confirm_mode": expected_mode},
                files=[("files", ("problem.txt", b"Problem", "text/plain"))],
            ).json()["workspace"]["project_id"]
            ws = app.state.workspace_manager.workspace_paths(pid)
            eng = svc._make_engine(pid, require_credentials=False)
            in_hash = eng._compute_input_hash("U1", None)
            out_hash = checkpoints.output_hash(ws, "U1")
            UnitLedger(ws).update(
                "U1",
                status="paused_confirm",
                input_hash=in_hash,
                confirmation_input_hash=in_hash,
                output_hash=out_hash,
            )

            started_calls: list[tuple[str, dict[str, Any]]] = []
            monkeypatch.setattr(
                svc, "start_run", lambda p, payload: started_calls.append((p, dict(payload))) or {"accepted": True}
            )

            r_confirm = client.post(f"/api/workspaces/{pid}/confirm", json={"unit": "U1", "approved": True})
            assert r_confirm.status_code == 200, r_confirm.text
            assert started_calls == [(pid, {"start_unit": "U2", "u1_confirm_mode": expected_mode})]


def test_b2_8_start_run_prevalidates_start_unit_credentials_synchronously(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Ensure host environment keys cannot mask missing .env credentials during this test.
    for key in ("ZCODE_API_KEY", "NMA_ZCODE_API_KEY_SCOPE", "ZCODE_U1_API_KEY", "NMA_ZCODE_U1_API_KEY_SCOPE"):
        monkeypatch.delenv(key, raising=False)

    paths = _make_paths(tmp_path, with_key=False)
    app = create_app(paths)

    with TestClient(app) as client:
        pid = client.post(
            "/api/workspaces",
            data={"name": "Missing Cred Run", "contest": "mcm"},
            files=[("files", ("problem.txt", b"Problem", "text/plain"))],
        ).json()["workspace"]["project_id"]
        ws = app.state.workspace_manager.workspace_paths(pid)

        r_run = client.post(f"/api/workspaces/{pid}/run", json={"start_unit": "U1"})
        assert r_run.status_code == 409
        assert not ws.run_lock_file.exists()
        assert UnitLedger(ws).load().units == {}


# ---------------------------------------------------------------------------
# 9. workspaces.py: POST /api/workspaces rejects non-multipart cleanly
# ---------------------------------------------------------------------------


def test_b2_9_post_workspaces_rejects_non_multipart_cleanly_without_json_branch(tmp_path: Path) -> None:
    paths = _make_paths(tmp_path)
    app = create_app(paths)
    with TestClient(app) as client:
        r_json = client.post("/api/workspaces", json={"name": "JSON WS", "contest": "mcm"})
        assert r_json.status_code == 400
        assert "必须上传题目附件" in r_json.json()["detail"]["message"]

        # Malformed JSON body must also get the clean upload-required 400 rather than a JSON parse error.
        r_bad_json = client.post(
            "/api/workspaces",
            content=b"{not valid json",
            headers={"content-type": "application/json"},
        )
        assert r_bad_json.status_code == 400
        assert "必须上传题目附件" in r_bad_json.json()["detail"]["message"]

        # Valid multipart form with uploaded file still succeeds cleanly.
        r_ok = client.post(
            "/api/workspaces",
            data={"name": "Multipart WS", "contest": "mcm", "u1_confirm_mode": "auto"},
            files=[("files", ("problem.txt", b"Problem statement", "text/plain"))],
        )
        assert r_ok.status_code == 200, r_ok.text
        assert r_ok.json()["workspace"]["u1_confirm_mode"] == "auto"
