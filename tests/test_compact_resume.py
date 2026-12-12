"""Exercise compaction across isolated CLI processes with local provider replies."""

import json
from pathlib import Path

from test_zcode_runtime_smoke import _MockAnthropicServer, _anthropic_sse_text, _anthropic_sse_tool_use

from core.contracts.schemas import ModelProfile, ProviderConfig, ProxyConfig
from core.runner.profile_router import resolve_unit_route
from core.runner.zcode_runner import ZCodeRunner
from core.workspace.paths import WorkspacePaths


def test_session_backup_folder_matches_runtime(tmp_path: Path) -> None:
    """Keep generated session names readable and custom names distinct."""
    paths = WorkspacePaths(tmp_path)
    assert paths.compact_shadow_for_session("sess_a-1") == paths.compact_shadow_dir / "sess_a-1"
    expected = "id_c14cddc033f64b9dea80ea675cf280a015e672516090a5626781153dc68fea11"
    assert paths.compact_shadow_for_session("a/b") == paths.compact_shadow_dir / expected
    assert paths.compact_shadow_for_session("a b") != paths.compact_shadow_for_session("a/b")


def test_follow_up_cuts_preserve_backups_and_replay_cards(tmp_path: Path) -> None:
    """Keep each instruction and backup across two long turns and a final reload."""
    work = tmp_path / "work"
    work.mkdir()
    paths = WorkspacePaths(tmp_path)
    shadow = paths.compact_shadow_dir
    recent = 3
    reads = 7
    prompt = "Read this batch with the current constraints."

    def respond(step: int, _body: dict) -> bytes:
        batch, offset = divmod(step - 1, reads + 1)
        if 0 <= batch < 2 and offset < reads:
            name = f"sample_{batch}_{offset}"
            path = work / f"{name}.txt"
            path.write_text(f"{name}\n" + f"{name} 12.34 56.78\n" * 460, encoding="utf-8")
            return _anthropic_sse_tool_use(
                f"call_{batch}_{offset}", "Read", {"file_path": str(path)}, msg_id=f"msg_{step}",
            )
        return _anthropic_sse_text("done", msg_id=f"msg_{step}")

    with _MockAnthropicServer(respond) as server:
        profile = ModelProfile(
            provider=ProviderConfig(id="mock", api_type="anthropic-messages",
                                    model_id="claude-sonnet-4-5", base_url=server.base_url),
            proxy=ProxyConfig(mode="direct"),
        )
        profile.compact.live_cut_min_tokens = 12_000
        runner = ZCodeRunner(env={})
        route = resolve_unit_route(profile, "U4", shadow_dir=str(shadow))
        options = dict(work_dir=work, route=route, proxy=profile.proxy, api_key="local", timeout_s=45)
        first = runner.run_turn(prompt="Keep instruction ALPHA.", **options)
        assert not first.failed and first.session_id
        backups: dict[Path, bytes] = {}
        for batch in range(3):
            before = len(server.requests)
            turn = runner.resume_turn(
                session_id=first.session_id, home_dir=first.home_dir,
                delta_prompt=prompt if batch < 2 else "Finish.", **options,
            )
            assert not turn.failed and turn.session_id == first.session_id
            requests = server.requests[before:]
            assert len(requests) == (reads + 1 if batch < 2 else 1)
            start = json.dumps(requests[0]["messages"])
            last = json.dumps(requests[-1]["messages"])
            assert "ALPHA" in last and prompt in last
            for file, data in backups.items():
                assert file.read_bytes() == data
                assert file.name in start
            cuts = [e.compact_payload for e in turn.events if e.compact_kind == "live_cut"]
            if batch < 2:
                assert any(any(key.startswith(f"call_{batch}_") for key in c["clearedToolCallIds"]) for c in cuts)
                for i in range(reads - recent, reads):
                    assert last.count(f"sample_{batch}_{i} 12.34") >= 450
            for cut in cuts:
                file = Path(cut["shadowFile"])
                assert file.parent == paths.compact_shadow_for_session(first.session_id)
                assert file not in backups and file.name in last
                backups[file] = file.read_bytes()
                assert cut["tokensSaved"] > 0 and json.loads(backups[file])["messages"]
        assert set(shadow.rglob("cut_*.json")) == set(backups)
