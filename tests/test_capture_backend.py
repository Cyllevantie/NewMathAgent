"""Small, offline reproductions of the two December combined capture runs."""
from __future__ import annotations

import hashlib
import json
import zipfile
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from test_orchestrator_engine import _profile
from test_pipeline_continuity import CROSS, TRACK, chain
from test_studio_api import _make_app
from test_u2_review_recovery import reply

from core.figures.vision_client import VisionEndpointConfig, review_image_with_vision
from core.mcp_bridge.server import MCPBridgeContext, build_zcode_mcp_entry
from core.mcp_bridge.tools import latex_build_tools as tex
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.ledger import UnitLedger
from core.runner.stream_parser import ParsedStreamEvent
from core.runner.zcode_runner import clone_session_home
from core.workspace.paths import WorkspacePaths
from lib.gate.checks.u4_checks import check_latex_includes
from lib.gate.checks.u5_checks import check_references
from lib.utils.safe_walk import windows_long_path
from lib.validators import check_citations as citations


def test_deep_artifact_is_not_omitted_and_failed_copy_preserves_previous_snapshot(tmp_path, monkeypatch):
    src = tmp_path / "home"
    dest = tmp_path / "turn_checkpoints" / "U2" / "turn_001_abcdef"
    rel = Path(".zcode/cli/artifacts") / ("sess_" + "x" * 76) / ("call_" + "i" * 108 + "_tool-result.json")
    assert len(str(dest / rel)) > 260
    artifact = Path(windows_long_path(src / rel))
    artifact.parent.mkdir(parents=True)
    artifact.write_bytes(b"complete")
    artifact.with_suffix(".lock").write_bytes(b"temporary")
    assert clone_session_home(src, dest) == dest
    stored = Path(windows_long_path(dest / rel))
    assert stored.read_bytes() == b"complete" and not stored.with_suffix(".lock").exists()
    with pytest.raises(ValueError):
        clone_session_home(src, tmp_path)

    rename = Path.replace
    def reject_commit(self, target):
        if self.name.startswith(".clone_"):
            raise OSError("cannot publish")
        return rename(self, target)
    with monkeypatch.context() as m:
        m.setattr(Path, "replace", reject_commit)
        with pytest.raises(OSError, match="cannot publish"):
            clone_session_home(src, dest)
    assert stored.read_bytes() == b"complete"

    def fail(*args, **kw):
        raise OSError("missing evidence")
    monkeypatch.setattr("shutil.copytree", fail)
    with pytest.raises(OSError):
        clone_session_home(src, dest)
    assert stored.read_bytes() == b"complete"


def test_frozen_digest_preserved_and_old_stale_signature_recovers_from_u3(chain):
    path = chain.ws.unit_digest_json("U3")
    raw = b'{"custom":"keep me",  "unit":"U3"}\r\n'
    def sign(_):
        path.write_bytes(raw)
        chain.ws.data_freeze_json.write_text(json.dumps({
            "source_hash": {"reports/U3_DIGEST.json": hashlib.sha256(raw).hexdigest()},
        }))
    chain.hooks["U3:robustness"] = sign
    assert chain.run()[-1].status == "passed"
    assert path.read_bytes() == raw and chain.calls["U3"] == 1
    # A legacy release saved the new hash of a rewritten digest in the checkpoint.
    path.write_bytes(raw.replace(b"  ", b" "))
    from core.orchestrator.checkpoints import output_hash
    UnitLedger(chain.ws).update("U3", output_hash=output_hash(chain.ws, "U3"))
    direct = chain.engine().run_unit("U5", confirm_mode="auto", force=True)
    assert direct.status == "failed" and "U3_DIGEST" in direct.message
    assert not direct.repair_rounds and chain.calls["U5"] == 1
    resumed = chain.run("U5")
    assert resumed[0].unit == "U3" and resumed[-1].status == "passed"
    assert path.read_bytes() == raw and chain.calls["U1"] == chain.calls["U2"] == 1


def test_prompt_only_upgrade_preserves_approved_upstream_but_not_changed_uploads(chain, monkeypatch):
    path = chain.ws.deliverable_raw_data_dir / "source.csv"
    path.write_text("data")
    assert chain.run()[-1].status == "passed"
    old = OrchestratorEngine._load_skill_text
    monkeypatch.setattr(OrchestratorEngine, "_load_skill_text",
                        lambda self, unit: old(self, unit) + (" revised" if unit == "U1" else ""))
    assert chain.run("U4")[0].unit == "U4"
    assert chain.calls["U1"] == 1
    path.write_text("changed")
    assert chain.run("U4", "manual")[0].unit == "U1"
    assert chain.calls["U1"] == 2


@pytest.mark.parametrize("manual", [True, False])
def test_partial_review_uses_only_confirmed_ticket_and_rechecks_all_tracks(chain, manual):
    called = Counter()
    original = chain.execute

    def run(**kw):
        role = kw.get("track_name", kw["role_key"])
        called[role] += 1
        if role == TRACK and called[role] == 1:
            return reply(chain.ws, json.dumps({"status": "FAIL", "issues": [
                {"code": "Q2_DENSITY_FALSE_BOUND", "description": "Unsupported upper bound", "severity": "major"}
            ]}))
        if role == CROSS and called[role] == 1:
            return reply(chain.ws, '{"status":"FAIL","issues":[]}')
        if role == "primary" and called[role] == 2:
            assert "Q2_DENSITY_FALSE_BOUND" in kw["prompt"] and "未列出可返修" not in kw["prompt"]
            (chain.ws.paper_dir / "main.tex").write_text("revised")
            return reply(chain.ws)
        return original(**kw)
    chain.execute = run
    result = chain.run("U5", "manual" if manual else "auto")[-1]
    if manual:
        assert result.status == "unavailable" and called["primary"] == 1
    else:
        assert result.status == "passed" and result.repair_rounds == 1, result.message
        assert called[TRACK] == called[CROSS] == 2


def test_judge_progress_visible_in_log_and_published_without_double_count(tmp_path):
    ws = WorkspacePaths(tmp_path)
    ws.ensure_dirs()
    published = []

    class Runner:
        engine_mode = "custom"
        def run_turn(self, **kwargs):
            handle = kwargs["on_event"]
            handle(ParsedStreamEvent("heartbeat", "startup", elapsed_s=60))
            handle(ParsedStreamEvent("model_step", "session.updated", session_id="s", usage={"input_tokens": 420}))
            return reply(ws, '{"status":"PASS","issues":[]}')

    engine = OrchestratorEngine(ws, _profile(), "offline", runner=Runner(),
                                event_publisher=lambda pid, kind, entry: published.append((kind, entry)))
    status, _, _ = engine.judges._run_readonly_track(
        unit="U2", role_key="U2:judge", track_name="proof_counterexample", prompt="Review.")
    assert status == "pass"
    events = engine.run_log.read()[0]
    assert [e["tag"] for e in events] == ["heartbeat", "model_step"]
    assert [e for kind, e in published if kind == "log"] == events
    assert all("proof_counterexample" in e["message"] for e in events)
    assert len(engine.telemetry.read_all()) == 1


def test_single_readonly_request_failure_retries_only_failed_track(chain):
    original = chain.execute
    failures = []
    def run(**kw):
        if kw.get("track_name") == "proof_counterexample" and not failures:
            failures.append(1)
            return reply(chain.ws, failed=True, error_message="Model request failed.")
        return original(**kw)
    chain.execute = run
    result = chain.run("U2")[-1]
    assert result.status == "passed", result.message
    assert failures == [1] and chain.calls["proof_counterexample"] == 1
    assert chain.calls["task_mechanism"] == chain.calls["cross_question_symbols"] == chain.calls["U2"] == 1


def test_pdf_preview_is_draft_until_accepted_and_archive_returns_bytes(tmp_path):
    app, _ = _make_app(tmp_path)
    with TestClient(app) as client:
        pid = client.post("/api/workspaces", data={"name": "Capture", "contest": "cumcm"},
        files=[("files", ("problem.txt", b"Problem statement", "text/plain"))]).json()["workspace"]["project_id"]
        ws = app.state.workspace_manager.workspace_paths(pid)
        url = f"/api/workspaces/{pid}"
        with zipfile.ZipFile(ws.deliverable_raw_data_dir / "input.zip", "w") as z:
            z.writestr("dir/图片.png", b"raw image bytes")
        result = client.get(url + "/documents/raw", params={"path": "产物/原始数据/input.zip", "entry": "dir/图片.png"})
        assert result.status_code == 200 and result.content == b"raw image bytes"
        assert result.headers["content-type"] == "image/png"
        assert "inline; filename*=utf-8''" in result.headers["content-disposition"]
        (ws.deliverable_paper_dir / "result.pdf").write_bytes(b"draft")
        for status in ("failed", "unavailable", "cancelled", "passed"):
            UnitLedger(ws).update("U5", status=status)
            doc = next(d for d in client.get(url + "/documents").json()["documents"] if d["name"] == "result.pdf")
            art = client.get(url + "/artifacts").json()["grouped"]["论文"][0]
            assert doc["is_final"] == art["is_final"] == (status == "passed")
            assert ("草稿" in doc["kind"]) == (status != "passed")


@pytest.mark.parametrize("api_type", ["openai-chat-completions", "anthropic-messages"])
@pytest.mark.parametrize("recover", [True, False])
def test_truncated_vision_retries_once_with_more_room(tmp_path, api_type, recover):
    png = tmp_path / "profiles.png"
    Image.new("RGB", (20, 20)).save(png)
    budgets = []
    def respond(request):
        budgets.append(json.loads(request.content)["max_tokens"])
        done = recover and len(budgets) == 2
        text = '{"verdict":"pass","issues":[]}'
        if api_type == "anthropic-messages":
            data = {"content": [{"type": "text", "text": text}], "stop_reason": "end_turn" if done else "max_tokens"}
        else:
            data = {"choices": [{"message": {"content": text}, "finish_reason": "stop" if done else "length"}]}
        return httpx.Response(200, json=data)
    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        cfg = VisionEndpointConfig(api_type, "https://example.invalid", "mock", "local")
        result, findings = review_image_with_vision(png, config=cfg, http_client=client)
    assert result == (0 if recover else 2)
    assert recover or findings[0]["code"] == "vision_truncated"
    assert budgets == [2048, 3600]
    assert build_zcode_mcp_entry(unit="U5", workspace_root=tmp_path)["nma_u5"]["timeoutMs"] > 360000


@pytest.mark.parametrize("clears", [True, False])
def test_tex_reruns_until_references_resolve_or_fail_before_packaging(chain, monkeypatch, clears):
    ws = chain.ws
    calls = []
    (ws.paper_dir / "main.tex").write_text("draft")
    def compile_fake(*args, **kwargs):
        calls.append(1)
        (ws.paper_dir / "main.pdf").write_bytes(b"p" * len(calls))
        text = "" if clears and len(calls) == 2 else "LaTeX Warning: Citation 'ref1' on page 2 undefined on input line 7."
        (ws.paper_dir / "main.log").write_text(text)
        return SimpleNamespace(returncode=0, stdout=text, stderr="")
    with monkeypatch.context() as m:
        m.setattr(tex.shutil, "which", lambda name: name)
        m.setattr(tex.subprocess, "run", compile_fake)
        out = tex.handle_compile_tex(MCPBridgeContext(unit="U5", workspace_root=ws.root),
                                     {"runs": 1, "precompile_fix": False})
    assert out["ok"] is clears and out["runs_completed"] == (2 if clears else 3)
    assert check_references(ws.work_dir) == (0 if clears else 1)
    if not clears:
        assert out["unresolved_references"] == ["ref1"]
        result = chain.run("U5")[-1]
        assert result.status == "failed" and "ref1" in result.message
        assert not chain.calls["package"]


def test_crossref_name_order_unicode_tex_escape_and_blocking_negative(tmp_path, monkeypatch, capsys):
    assert citations.author_match("Fan Guo, Hui Pen. Title", "Guo")
    assert citations.author_match("S. Ben Nasrallah, P. Perre. Drying", "Nasrallah")
    assert citations.author_match("Aleksandar Čučaković, Other. Paper", "Cucakovic")
    assert not citations.author_match("A. Moore, J. Smith. Title", "Smith")
    assert citations.title_match("干燥特性及动力学模型", "郭平胜. 干燥特性及动力学模型[J]. 2014.")
    assert citations.extract_doi(r"doi: 10.1142/9789812771957\_0087.") == "10.1142/9789812771957_0087"
    paper = tmp_path / "paper"
    paper.mkdir()
    (paper / "references.tex").write_text(r"\bibitem{broken} Author. Title. DOI: 10.1234/404.\end{thebibliography}")
    monkeypatch.setattr(citations, "check_doi", lambda *args: ("NOT_FOUND", "10.1234/404", "404"))
    assert citations.main(["--root", str(tmp_path)]) == 1
    assert "broken NOT_FOUND" in capsys.readouterr().out


def test_unregistered_roadmap_fails_includes(tmp_path):
    figs = tmp_path / "figures"
    figs.mkdir()
    (figs / "fig_roadmap.pdf").write_bytes(b"pdf")
    (figs / "latex_includes.tex").write_text(r"\includegraphics{figures/fig_roadmap.pdf}")
    assert check_latex_includes(tmp_path) == 1
    (figs / "registry.json").write_text(json.dumps({"figures": {"fig_roadmap": {
        "pdf_path": "work/figures/fig_roadmap.pdf", "caption": "roadmap"}}}))
    assert check_latex_includes(tmp_path) == 0
