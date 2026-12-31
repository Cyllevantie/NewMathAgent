"""Offline tests for evidence-preserving U1 retries. No external requests or live model keys."""
from __future__ import annotations

import json
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import httpx
import pymupdf
import pytest
from test_contract_flow import seed_intake
from test_orchestrator_engine import _pass_gate, _profile
from test_u2_review_recovery import batch, reply

from core.mcp_bridge.server import MCPBridgeContext
from core.mcp_bridge.tools import data_fact_tools as data
from core.mcp_bridge.tools import literature_tools as lit
from core.orchestrator.engine import OrchestratorEngine
from core.orchestrator.gates import MechanicalGateResult
from core.orchestrator.ledger import UnitLedger
from core.orchestrator.u1_progress import U1Progress
from core.runner.stream_parser import ParsedStreamEvent
from core.runner.zcode_runner import RepeatedToolLoop
from lib.gate.checks.u1_u2_checks import check_literature_ledger
from lib.gate.specs import spec_by_name, specs_for_step
from lib.validators.content_quality import task_contract_issues


@pytest.fixture
def ctx(tmp_path, monkeypatch):
    c = MCPBridgeContext(unit="U1", workspace_root=tmp_path)
    c.ws.ensure_dirs()
    monkeypatch.setattr(lit, "_resolve_aminer_key", lambda _: "")
    return c


def paper(doi="10.1000/one", title="Heat flow in a porous body"):
    return {"title": [title], "DOI": doi, "issued": {"date-parts": [[2023]]}}


def cross(*papers):
    return httpx.Response(200, json={"message": {"items": list(papers)}})


def test_concurrent_queries_reuse_one_response_and_isolate_caller_mutation(ctx):
    calls = []
    lock = threading.Lock()

    def source(request):
        with lock:
            calls.append(str(request.url))
        time.sleep(.04)
        return cross(paper())

    with httpx.Client(transport=httpx.MockTransport(source)) as http:
        def search(i):
            return lit.handle_search_papers(ctx, {"query": " HEAT  flow " if i else "heat flow", "limit": 1},
                                            http_client=http)
        with ThreadPoolExecutor(8) as pool:
            replies = list(pool.map(search, range(8)))
        assert len(calls) == 1 and sum(r["cached"] for r in replies) == 7
        assert sum(r["new_candidates"] for r in replies) == 1
        replies[0]["papers"][0]["title"] = "tamper"
        assert search(0)["papers"][0]["title"] == paper()["title"][0]
        lit.handle_search_papers(ctx, {"query": "heat flow", "limit": 1, "year_from": 2019}, http_client=http)
        assert len(calls) == 2


def test_fallback_is_decided_after_duplicate_and_retraction_filtering(ctx):
    calls = []

    def source(req):
        calls.append(req.url.host)
        if req.url.host == "api.crossref.org":
            return cross(paper(), paper("https://doi.org/10.1000/ONE"), paper("10.1000/gone", "Retracted: Gone"))
        assert req.url.host == "api.semanticscholar.org"
        return httpx.Response(200, json={"data": [
            {"title": "Gone", "externalIds": {"DOI": "10.1000/gone"}},
            {"title": "New", "externalIds": {"DOI": "10.1000/new"}},
        ]})

    with httpx.Client(transport=httpx.MockTransport(source)) as http:
        result = lit.handle_search_papers(ctx, {"query": "heat", "limit": 2}, http_client=http)
    assert len(calls) == 2
    assert [p["doi"] for p in result["papers"]] == ["10.1000/one", "10.1000/new"]


@pytest.mark.parametrize("code", [401, 403, 429, 503, "timeout", "invalid"])
def test_outage_does_not_look_like_no_matches_or_invalid_doi(ctx, code):
    counts = Counter()

    def source(req):
        counts[req.url.host] += 1
        if code == "timeout":
            raise httpx.ReadTimeout("cannot read")
        if code == "invalid":
            return httpx.Response(200, text="no JSON")
        return httpx.Response(code, headers={"Retry-After": "120"})

    with httpx.Client(transport=httpx.MockTransport(source)) as http:
        for idx, term in enumerate(("one", "two", "three")):
            res = lit.handle_search_papers(ctx, {"query": term}, http_client=http)
            assert not res["ok"] and res["status"] == "unavailable" and len(res["source_errors"]) == 4
            # Later batches are short-circuited by the per-source cooldown without any HTTP call.
            assert res["cooldown_only"] is (idx > 0)
        verify = lit.handle_register_citation(ctx, {"cite_key": "a", "doi": "10.1000/one"}, http_client=http)
        assert not verify["verified"] and verify["status"] == "unavailable"
        if code == 429:
            assert verify["retry_after_s"] >= 119
    assert list(counts.values()) == [1, 1, 1, 1] and not ctx.ws.literature_ledger_json.is_file()


def test_service_recovers_after_cooldown_and_another_source_can_work(ctx, monkeypatch):
    from core.mcp_bridge import read_memo

    tick = [100.0]
    monkeypatch.setattr(read_memo, "time", type("Clock", (), {"monotonic": lambda: tick[0]}))
    calls = Counter()

    def source(req):
        calls[req.url.host] += 1
        if req.url.host == "api.crossref.org":
            return httpx.Response(429) if calls[req.url.host] == 1 else cross(paper())
        return httpx.Response(200, json={"data": [{"title": "Alternative"}]})

    with httpx.Client(transport=httpx.MockTransport(source)) as http:
        for term in ("a", "b"):
            res = lit.handle_search_papers(ctx, {"query": term, "limit": 1}, http_client=http)
            assert res["ok"] and res["status"] == "partial" and res["papers"][0]["title"] == "Alternative"
        assert calls["api.crossref.org"] == 1
        tick[0] += 65
        res = lit.handle_search_papers(ctx, {"query": "a", "limit": 1}, http_client=http)
        assert res["status"] == "ok" and res["papers"][0]["source"] == "crossref"
        assert calls["api.crossref.org"] == 2


def test_dblp_202_is_skipped_and_openalex_answers(ctx):
    calls = []

    def source(req):
        calls.append(req.url.host)
        if req.url.host == "dblp.org":
            return httpx.Response(202, text="<title>Making sure you are not a bot!</title>")
        if req.url.host == "api.openalex.org":
            return httpx.Response(200, json={"results": [{
                "display_name": "OpenAlex paper on heat flow", "publication_year": 2023,
                "doi": "https://doi.org/10.1000/oa", "is_retracted": False,
                "authorships": [{"author": {"display_name": "A. Author"}}],
                "primary_location": {"source": {"display_name": "Heat Journal"}},
            }]})
        if req.url.host == "api.crossref.org":
            return httpx.Response(503)
        return httpx.Response(429)

    with httpx.Client(transport=httpx.MockTransport(source)) as http:
        result = lit.handle_search_papers(ctx, {"query": "heat flow", "limit": 3}, http_client=http)
    assert result["ok"] and result["status"] == "partial"
    assert result["papers"][0]["source"] == "openalex"
    assert "dblp" not in result["source_errors"]  # bot-check 202 counts as skipped, not outage


def test_cooldown_only_batches_do_not_trip_the_u1_hard_stop(ctx):
    """One real timeout followed by cooldown-bounced batches must not block U1 (run_o 119s stop)."""
    monitor = U1Progress(ctx.ws)
    real_outage = {"ok": False, "status": "unavailable", "cooldown_only": False}
    bounced = {"ok": False, "status": "unavailable", "cooldown_only": True}
    tool_batch(monitor, "search_papers", [({"query": "q1"}, real_outage)])
    for i in range(5):
        tool_batch(monitor, "search_papers", [({"query": f"q{i+2}"}, bounced)])
    assert monitor.unresolved_literature()  # service outage is still surfaced in the handoff
    # A third batch backed by real HTTP failures still stops the turn.
    monitor2 = U1Progress(ctx.ws)
    with pytest.raises(RepeatedToolLoop):
        for i in range(3):
            tool_batch(monitor2, "search_papers", [({"query": f"x{i}"}, real_outage)])


def test_empty_results_cached_but_distinct_from_outage(ctx):
    calls = []

    def empty(req):
        calls.append(req.url)
        return httpx.Response(200, json={"message": {"items": []}, "data": [], "results": [], "result": {"hits": {}}})

    with httpx.Client(transport=httpx.MockTransport(empty)) as http:
        for _ in range(3):
            result = lit.handle_search_papers(ctx, {"query": "empty"}, http_client=http)
            assert result["ok"] and result["status"] == "empty" and result["count"] == 0
    assert len(calls) == 4  # crossref, semantic_scholar, openalex, dblp


def test_same_doi_has_one_verification_and_one_stable_ledger_key(ctx):
    calls = []

    def source(req):
        calls.append(req.url)
        return httpx.Response(200, json={"message": paper()})

    with httpx.Client(transport=httpx.MockTransport(source)) as http:
        def register(key, doi, **extra):
            return lit.handle_register_citation(ctx, {"cite_key": key, "doi": doi, **extra}, http_client=http)

        first = register("key1", "10.1000/one", summary="keep")
        path = ctx.ws.literature_ledger_json
        before = path.read_bytes(), path.stat().st_mtime_ns
        again = register("key1", "doi: 10.1000/One")
        other = register("key2", "https://doi.org/10.1000/ONE")
        assert first["verified"] and again["cached"] and again["reused"] and other["reused"]
        assert again["entry"]["summary"] == "keep" and other["entry"]["cite_key"] == "key1"
        assert (path.read_bytes(), path.stat().st_mtime_ns) == before and len(calls) == 1
        changed = register("key1", "10.1000/one", summary="author correction")
        assert changed["entry"]["summary"] == "author correction" and not changed["reused"]
        assert len(calls) == 1 and changed["total_count"] == 1
    assert check_literature_ledger(ctx.ws.work_dir) == 0


@pytest.mark.parametrize("mode", ["wrong_doi", "unrelated", "empty_title", "withdrawn", "missing", "corrupt", "conflict"])
def test_invalid_citation_never_overwrites_ledger(ctx, mode):
    path = ctx.ws.literature_ledger_json
    path.write_text("broken" if mode == "corrupt" else '{"entries":[{"cite_key":"taken","title":"Other","doi":"10.1/other"}]}')
    before = path.read_bytes()
    calls = []

    def source(req):
        calls.append(req.url)
        if mode == "unrelated":
            return cross(paper())
        if mode == "missing":
            return httpx.Response(404)
        record = paper()
        if mode == "empty_title":
            record["title"] = []
        if mode == "withdrawn":
            record["title"] = ["Retracted: Heat"]
        return httpx.Response(200, json={"message": record})

    args = {"cite_key": "taken" if mode == "conflict" else "new"}
    if mode == "unrelated":
        args.update(query="Completely unrelated citation")
    else:
        args.update(doi="10.1000/wrong" if mode == "wrong_doi" else "10.1000/one")
    with httpx.Client(transport=httpx.MockTransport(source)) as http:
        for _ in range(2):
            result = lit.handle_register_citation(ctx, args, http_client=http)
            assert not result["ok"] and not result["verified"]
        assert len(calls) == 1 and path.read_bytes() == before


def test_page_find_and_pagination_share_one_bounded_fetch(ctx):
    calls = []

    def source(req):
        calls.append(req.url)
        return httpx.Response(200, text="a" * 250 + "MATCH" + "b" * 300 + "MATCH")

    with httpx.Client(transport=httpx.MockTransport(source)) as http:
        args = {"url": "https://example.org/article", "find": "match", "limit": 200}
        first = lit.handle_web_read(ctx, args, http_client=http)
        second = lit.handle_web_read(ctx, dict(args, offset=first["next_offset"]), http_client=http)
        last = lit.handle_web_read(ctx, dict(args, offset=second["next_offset"]), http_client=http)
        assert all("MATCH" in item["content"] for item in (first, second))
        assert second["offset"] > first["offset"] and not last["found"] and not last["has_more"]
        assert len(calls) == 1 and last["cached"]


def test_redirect_still_checks_destination(ctx):
    def source(req):
        assert req.url.host == "example.org"
        return httpx.Response(302, headers={"location": "http://127.0.0.1/"})

    with httpx.Client(transport=httpx.MockTransport(source), follow_redirects=True) as http:
        assert not lit.handle_web_read(ctx, {"url": "https://example.org/"}, http_client=http)["ok"]


def tool_batch(monitor, name, calls):
    ids = []
    for i, (args, result) in enumerate(calls):
        ids.append(str(i))
        for item in ({"kind": "scheduled", "input": args, "toolCallId": str(i)},
                     {"kind": "result", "toolCallId": str(i),
                      "result": {"success": True, "content": json.dumps(result)}}):
            monitor.observe(ParsedStreamEvent(kind="tool", raw_type="tool.updated", tool_name=name,
                                               raw={"payload": item}))
    monitor.observe(ParsedStreamEvent(kind="tool", raw_type="tool.updated",
                                      raw={"payload": {"kind": "batch", "toolCallIds": ids}}))


def search(i, n=4):
    return ({"query": f"topic {i}"}, {"ok": True, "papers": [
        {"title": f"Heat {i} row {j}", "doi": f"10.1000/{i}_{j}"} for j in range(n)
    ]})


def verified(ws, count):
    ws.literature_ledger_json.write_text(json.dumps({"entries": [
        {"title": f"Title {i}", "cite_key": f"ref{i}", "verified": True, "lang": "en"}
        for i in range(count)]}))


def test_increasing_candidate_pool_without_verification_stops_with_bounded_handoff(ctx):
    monitor = U1Progress(ctx.ws)
    with pytest.raises(RepeatedToolLoop, match="16 次") as stopped:
        for i in range(8):
            tool_batch(monitor, "mcp__nma_u1__search_papers", [search(2*i), search(2*i+1)])
    assert not stopped.value.blocked
    handoff = monitor.candidates()
    assert "10.1000" in handoff and "尚未验真" in handoff and handoff.count("Heat ") <= 16


def test_intake_progress_avoids_false_positive_on_new_verified_work(ctx):
    monitor = U1Progress(ctx.ws)
    for i in range(10):
        verified(ctx.ws, i + 1)
        for j in range(3):
            tool_batch(monitor, "search_papers", [search(i * 3 + j)])
    with pytest.raises(RepeatedToolLoop):
        for i in range(8):
            tool_batch(monitor, "search_papers", [search(100 + i)])


def test_many_distinct_sheets_page_ranges_and_unrelated_files_are_not_loops(ctx):
    monitor = U1Progress(ctx.ws)
    for i in range(80):
        batch(monitor, "profile_data", path="rows.xlsx", sheet=f"Sheet{i}")
        batch(monitor, "profile_data", path="spec.pdf", page=i+1)
        batch(monitor, "Read", file_path="data.csv", offset=i*30)
        batch(monitor, "web_read", url="https://example.org", offset=i*4000)


@pytest.mark.parametrize("tool,args", [
    ("profile_data", {"path": "rows.xlsx", "sheet": "A"}),
    ("register_citation", {"doi": "10.1000/one"}),
    ("search_papers", {"query": "heat research"}),
    ("search_knowledge", {"keywords": "modelling"}),
    ("web_read", {"url": "https://example.org", "offset": 10}),
    ("Bash", {"command": "python -m lib.gate run --unit U1 --json"}),
])
def test_same_input_cannot_loop_by_changing_display_options(ctx, tool, args):
    monitor = U1Progress(ctx.ws)
    with pytest.raises(RepeatedToolLoop):
        for i in range(4):
            if tool == "profile_data":
                args["max_rows"] = i + 1
            if tool == "register_citation":
                args["cite_key"] = f"variant{i}"
            if tool == "search_papers":
                args["limit"] = 5 + i
            batch(monitor, tool, **args)


def test_repeated_checker_source_read_is_bounded_and_real_changes_reset(ctx):
    monitor = U1Progress(ctx.ws)
    for i in range(22):
        if not i % 6:
            ctx.ws.task_contract_json.write_text(json.dumps({"version": i}))
        batch(monitor, "Bash", command=f"read content_quality.py {i}")
    with pytest.raises(RepeatedToolLoop, match="content_quality"):
        for i in range(12):
            batch(monitor, "Bash", command=f"grep term{i} content_quality.py")


@pytest.mark.parametrize("outage", [True, False])
def test_repeated_no_match_or_outage_is_not_mistaken_for_progress(ctx, outage):
    monitor = U1Progress(ctx.ws)
    with pytest.raises(RepeatedToolLoop) as stopped:
        for i in range(6):
            result = {"ok": not outage, "papers": [], "status": "unavailable" if outage else "empty"}
            tool_batch(monitor, "search_papers", [({"query": f"variant {i}"}, result)])
    assert stopped.value.blocked is outage
    assert i == (2 if outage else 5)


def run(ws, execute, gate=_pass_gate, **options):
    return OrchestratorEngine(ws, _profile(), "offline", turn_executor=execute,
                              gate_runner=gate).run_unit("U1", **options)


def artifacts(ws):
    ws.task_contract_json.write_text('{"problems":[{"id":"Q1"}]}')
    ws.intake_report_md.write_text("Existing report")
    ws.unit_digest_json("U1").write_text('{"notes":"complete"}')
    verified(ws, 10)


@pytest.mark.parametrize("outcome", ["ready", "blocked", "cancelled", "missing", "loop", "unconfirmed"])
def test_closure_delivers_prior_candidates_and_requires_gate_and_confirmation(ctx, outcome):
    calls = Counter()
    ws = ctx.ws
    artifacts(ws)

    def turn(**k):
        calls["model"] += 1
        if calls["model"] == 1 or outcome == "loop":
            return reply(ws, failed=True, repeated_tool_loop=True, tool_blocked=outcome == "blocked",
                         loop_handoff="candidate 10.1000/example", error_message="repeat")
        assert not k["resume_session_id"]
        assert "candidate 10.1000/example" in k["prompt"] and "已有 10 篇" in k["prompt"]
        if outcome == "missing":
            ws.intake_report_md.write_bytes(b"")
        return reply(ws, "done" if outcome == "unconfirmed" else "U1_READY", cancelled=outcome == "cancelled")

    def gate(*a, **k):
        calls["gate"] += 1
        return _pass_gate(*a, **k)

    result = run(ws, turn, gate)
    assert calls["model"] == (1 if outcome == "blocked" else 2)
    if outcome == "ready":
        assert result.status == "paused_confirm" and calls["gate"] == 1
    else:
        assert result.status == {"blocked": "unavailable", "cancelled": "cancelled"}.get(outcome, "failed")
        assert not calls["gate"] and not UnitLedger(ws).get("U1").output_hash


@pytest.mark.parametrize("change", ["none", "raw", "profile", "force", "instruction"])
def test_unavailable_gate_retry_respects_input_hash_and_review_files(ctx, change):
    ws = ctx.ws
    calls = Counter()

    def turn(**kw):
        calls["model"] += 1
        artifacts(ws)
        return reply(ws)

    def gate(*a, **kw):
        calls["gate"] += 1
        if calls["gate"] == 1:
            return MechanicalGateResult("U1", False, "unavailable", True, ["busy"])
        return _pass_gate(*a, **kw)

    assert run(ws, turn, gate).status == "unavailable"
    if change == "raw":
        (ws.deliverable_raw_data_dir / "new.csv").write_text("a\n1\n")
    elif change == "profile":
        (ws.reports_dir / "DATA_PROFILE.json").write_text("{}")
    result = run(ws, turn, gate, force=change == "force", task_instruction="recheck" if change == "instruction" else "")
    assert result.status == "paused_confirm", result.message
    assert calls["gate"] == 2 and calls["model"] == (1 if change == "none" else 2)


def test_no_progress_preserves_errors_and_retry_budget_across_restarts(ctx):
    ws = ctx.ws
    artifacts(ws)
    calls = Counter()

    def turn(**kw):
        calls["model"] += 1
        if calls["model"] > 1:
            assert "data_profile" in kw["prompt"]
        return reply(ws)

    def gate(*a, **kw):
        calls["gate"] += 1
        return MechanicalGateResult("U1", False, "fail", False, rows=[
            {"name": "data_profile", "five_state": "fail", "reason": "missing input"}])

    for i in range(1, 5):
        result = run(ws, turn, gate)
        assert result.status == "failed" and result.repair_rounds == i and "data_profile" in result.message
        assert calls == {"model": i + 1, "gate": i}
    assert "未改变" in result.message
    assert calls["model"] == 5 and not UnitLedger(ws).get("U1").output_hash


def test_data_version_and_sample_size_coalesce_across_parallel_readers(ctx, monkeypatch):
    import pandas as pd

    src = ctx.ws.deliverable_raw_data_dir / "data.csv"
    src.write_text("value,label\n1,A\n,missing\n3,B\n4,C\n5,D\n")
    original = pd.read_csv
    calls = []

    def count(*a, **k):
        calls.append(k["nrows"])
        time.sleep(.02)
        return original(*a, **k)

    monkeypatch.setattr(pd, "read_csv", count)
    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(lambda n: data.handle_profile_data(ctx, {
            "path": ("../" if n % 2 else "") + "产物/原始数据/data.csv", "max_rows": n,
        }), [1, 2, 3, 4, 5, 6]))
    assert len(calls) == 1 and sum(r["cached"] for r in results) == 5
    assert [len(r["sample_rows"]) for r in results] == [1, 2, 3, 4, 5, 5]
    assert results[0]["columns"][0]["median"] == 3.5 and results[0]["columns"][0]["missing"] == 1
    src.write_text("value,label\n7,New\n")
    latest = data.handle_profile_data(ctx, {"path": str(src)})
    assert latest["rows"] == 1 and latest["columns"][0]["min"] == 7 and len(calls) == 2


@pytest.mark.parametrize("suffix", [".csv", ".parquet"])
def test_flags_sampling_and_can_request_exact_values(ctx, monkeypatch, suffix):
    monkeypatch.setattr(data, "_TABLE_LIMIT", 3)
    src = ctx.ws.deliverable_raw_data_dir / ("large" + suffix)
    if suffix == ".parquet":
        pytest.importorskip("pyarrow")
        import pandas as pd
        pd.DataFrame({"v": [1, 2, 3, 9000, 10000]}).to_parquet(src)
    else:
        src.write_text("v\n1\n2\n3\n9000\n10000\n")
    sample = data.handle_profile_data(ctx, {"path": str(src)})
    assert sample["sampled"] and sample["rows"] == (5 if suffix == ".parquet" else None)
    assert sample["rows_profiled"] == 3 and sample["columns"][0]["max"] == 3 and sample["warning"]
    full = data.handle_profile_data(ctx, {"path": str(src), "full_scan": True})
    assert not full["sampled"] and full["rows"] == 5 and full["columns"][0]["max"] == 10000
    assert data.handle_profile_data(ctx, {"path": str(src), "full_scan": True})["cached"]


def test_sheet_specific_cache_and_read_error_recovery(ctx):
    import pandas as pd
    pytest.importorskip("openpyxl")
    src = ctx.ws.deliverable_raw_data_dir / "measurements.xlsx"
    with pd.ExcelWriter(src, engine="openpyxl") as writer:
        pd.DataFrame({"a": [1, 2, 3]}).to_excel(writer, sheet_name="A", index=False)
        pd.DataFrame({"a": [9]}).to_excel(writer, sheet_name="B", index=False)

    def profile(name):
        return data.handle_profile_data(ctx, {"path": str(src), "sheet": name})

    assert profile("A")["rows"] == 3
    assert profile("B")["rows"] == 1 and profile("B")["cached"]
    assert not profile("C")["ok"] and profile("C")["cached"]


def test_chinese_encoding_nonfinite_numbers_and_bounded_preview(ctx):
    src = ctx.ws.deliverable_raw_data_dir / "sample.tsv"
    src.write_bytes(("编号\t注释\n1\t" + "文" * 1000 + "\ninf\t值\n").encode("gbk"))
    result = data.handle_profile_data(ctx, {"path": str(src)})
    assert result["ok"] and result["encoding"] == "gb18030"
    assert result["columns"][0]["nonfinite"] and result["columns"][0]["max"] is None
    assert len(result["sample_rows"][0]["注释"]) <= 128
    json.dumps(result, allow_nan=False)


def test_invalid_json_short_failure_cache_invalidation_and_bounded_text(ctx):
    src = ctx.ws.deliverable_raw_data_dir / "bad.json"
    src.write_text("{")
    initial = data.handle_profile_data(ctx, {"path": str(src)})
    assert not initial["ok"] and not initial["cached"]
    assert data.handle_profile_data(ctx, {"path": str(src)})["cached"]
    src.write_text(json.dumps(["s" * 30000, "end"]))
    valid = data.handle_profile_data(ctx, {"path": str(src)})
    assert valid["ok"] and valid["truncated"] and valid["length"] == 2
    text = src.with_suffix(".txt")
    text.write_text("x" * 80000)
    head = data.handle_profile_data(ctx, {"path": str(text)})
    assert len(head["head_lines"][0]) <= 480


def test_pdf_is_profiled_page_by_page_and_blank_pages_never_guessed(ctx):
    src = ctx.ws.deliverable_raw_data_dir / "source.pdf"
    with pymupdf.open() as doc:
        doc.new_page().insert_text((72, 90), "First requirement.")
        doc.new_page().insert_text((72, 90), "Next requirement.")
        doc.new_page()
        doc.save(src)

    def inspect(page):
        return data.handle_profile_data(ctx, {"path": str(src), "page": page})

    assert "First" in inspect(1)["text"] and inspect(1)["cached"]
    second = inspect(2)
    assert "Next" in second["text"] and not second["cached"] and second["next_page"] == 3
    assert inspect(3)["needs_ocr"] and not inspect(4)["ok"]


def test_repeated_pdf_anchors_extract_once_without_skipping_individual_matches(ctx, monkeypatch):
    ws = ctx.ws
    raw = ws.deliverable_raw_data_dir / "problem.pdf"
    with pymupdf.open() as pdf:
        pdf.new_page().insert_text((72, 90), "Energy balance and mass conservation.")
        pdf.save(raw)
    seed_intake(ws, {}, raw.name, "Energy balance")
    contract = json.loads(ws.task_contract_json.read_text(encoding="utf8"))
    row = contract["requirements"][0]
    contract["requirements"] = [dict(row, id=f"R{i}") for i in range(20)]
    ws.task_contract_json.write_text(json.dumps(contract))
    original = pymupdf.open
    calls = []

    def opened(*a, **kw):
        calls.append(a[0])
        return original(*a, **kw)

    monkeypatch.setattr(pymupdf, "open", opened)
    assert task_contract_issues(ws.work_dir) == [] and len(calls) == 1
    contract["requirements"][18]["source"] = dict(row["source"], quote="not in the problem")
    ws.task_contract_json.write_text(json.dumps(contract))
    issues = task_contract_issues(ws.work_dir)
    assert len(calls) == 2 and len(issues) == 1 and "R18" in issues[0]
    assert sum(s.name in ("task_contract_issues", "check_contract") for s in specs_for_step("U1")) == 1
    assert spec_by_name("check_contract", "U1").invocable


@pytest.mark.parametrize("defect", ["duplicate", "unverified", "retracted", "empty", "unreadable"])
def test_literature_gate_rejects_invalid_records_without_network(ctx, defect):
    row = {"cite_key": "one", "title": "Title", "doi": "10.1000/abc", "verified": True}
    entries = [row]
    if defect == "duplicate":
        entries.append(dict(row, cite_key="two", doi="https://doi.org/10.1000/ABC"))
    if defect == "unverified":
        row["verified"] = False
    if defect == "retracted":
        row["retracted"] = True
    if defect == "empty":
        entries.clear()
    ctx.ws.literature_ledger_json.write_text("broken" if defect == "unreadable" else json.dumps({"entries": entries}))
    assert check_literature_ledger(ctx.ws.work_dir) == 1


def test_parallel_synonyms_do_not_race_source_cooldown(ctx):
    calls = Counter()

    def blocked(req):
        calls[req.url.host] += 1
        time.sleep(.025)
        return httpx.Response(429)

    with httpx.Client(transport=httpx.MockTransport(blocked)) as client, ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda i: lit.handle_search_papers(ctx, {"query": f"topic {i}"},
                                                                  http_client=client), range(8)))
    assert all(row["status"] == "unavailable" for row in results)
    assert len(calls) == 4 and list(calls.values()) == [1, 1, 1, 1]


def test_failed_queries_and_registration_cannot_silently_finish(ctx):
    monitor = U1Progress(ctx.ws)
    assert not monitor.unresolved_literature()
    tool_batch(monitor, "search_papers", [({"query": "topic"}, {"ok": False, "status": "unavailable"})])
    assert "不可用" in monitor.unresolved_literature()
    with pytest.raises(RepeatedToolLoop, match="验真不可用") as caught:
        for i in range(3):
            tool_batch(monitor, "register_citation", [({"doi": f"10.1234/{i}"}, {"status": "unavailable"})])
    assert caught.value.blocked
    verified(ctx.ws, 1)
    assert not monitor.unresolved_literature()


def test_enough_registered_candidates_do_not_enable_unbounded_expansion(ctx):
    monitor = U1Progress(ctx.ws)
    with pytest.raises(RepeatedToolLoop, match="12 篇"):
        for i in range(10):
            verified(ctx.ws, i + 12)
            tool_batch(monitor, "search_papers", [search(i)])


def test_dynamic_shell_table_rescans_bounded_without_blocking_distinct_partitions(ctx):
    monitor = U1Progress(ctx.ws)
    for i in range(80):
        batch(monitor, "Bash", command=f"df = pd.read_csv('data.csv', skiprows={i*1000}, nrows=1000)")
    with pytest.raises(RepeatedToolLoop, match="同一数据表"):
        for i in range(10):
            batch(monitor, "Bash", command=f"print(pd.read_csv('data.csv').shape, {i})")


def test_local_knowledge_changes_invalidate_results(ctx, monkeypatch):
    from core.contracts.app_paths import AppPaths
    ctx.app_paths = AppPaths(root=ctx.ws.root)
    root = ctx.app_paths.knowledge_dir
    root.mkdir()
    (root / "INDEX.json").write_text(json.dumps([{"id": "a", "file": "card.md", "title": "heat"}]))
    (root / "card.md").write_text("heat flux")
    args = {"keywords": "heat"}
    assert not data.handle_search_knowledge(ctx, args)["cached"]
    assert data.handle_search_knowledge(ctx, args)["cached"]
    (root / "card.md").write_text("heat transfer revised")
    refreshed = data.handle_search_knowledge(ctx, args)
    assert not refreshed["cached"] and "revised" in refreshed["cards"][0]["excerpt"]


@pytest.mark.slow
def test_real_cli_profile_loop_stops_once_then_rechecks_gate(ctx):
    from test_runner import _LocalMockRelay, _sse_text
    from test_zcode_runtime_smoke import _anthropic_sse_tool_use

    ws = ctx.ws
    artifacts(ws)
    (ws.deliverable_raw_data_dir / "rows.csv").write_text("x,y\n1,2\n3,4\n")
    checks = []
    received = []

    def respond(i, body):
        content = str(body.get("messages") or [])
        if "U1_READY" in content or i >= 7:
            return _sse_text("U1_READY", input_tokens=100)
        tools = [tool["name"] for tool in body.get("tools", []) if "profile_data" in tool["name"]]
        if not tools:
            return _sse_text("no tool", input_tokens=100)
        received.append(content)
        return _anthropic_sse_tool_use(f"call_{i}", tools[0],
                                       {"path": "../产物/原始数据/rows.csv", "max_rows": i % 5 + 1}, msg_id=f"m_{i}")

    def gate(*a, **kw):
        checks.append("gate")
        return _pass_gate(*a, **kw)

    with _LocalMockRelay(respond) as relay:
        profile = _profile()
        profile.provider.base_url = relay.base_url
        profile.proxy.mode = "direct"
        engine = OrchestratorEngine(ws, profile, "local", gate_runner=gate)
        out = engine.run_unit("U1")
        assert out.status == "paused_confirm" and checks == ["gate"], out.message
        assert 4 <= len(received) <= 5 and len(relay.requests) == len(received) + 1
        assert "U1_READY" in str(relay.requests[-1]["messages"])
        assert any("cached" in request and "true" in request for request in received)
