"""Regression tests for defects found in the 2026-12-27 run_m capture logs."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from core.orchestrator.engine import OrchestratorEngine
from core.workspace.paths import WorkspacePaths
from lib.publication.prepare import _spans


def _u5_digest(ws: WorkspacePaths) -> dict:
    return json.loads(ws.unit_digest_json("U5").read_text(encoding="utf-8"))


def test_stopped_u5_digest_follows_cancel_and_unavailable_status(tmp_path: Path) -> None:
    ws = WorkspacePaths(tmp_path / "ws")
    ws.ensure_dirs("in_paper")
    ws.reports_dir.mkdir(parents=True, exist_ok=True)
    ws.unit_digest_json("U5").write_text(json.dumps({
        "schema_version": 1, "unit": "U5", "status": "passed", "updated_at": "2026-12-27T00:00:00Z",
        "artifact_paths": ["paper/main.pdf"], "notes": "原摘要结论",
    }, ensure_ascii=False), encoding="utf-8")
    engine = SimpleNamespace(ws=ws)

    OrchestratorEngine._sync_stopped_digest(engine, "U5", "cancelled", "用户停止")
    digest = _u5_digest(ws)
    assert digest["status"] == "cancelled"
    assert "原摘要结论" in digest["notes"] and "运行终止：cancelled" in digest["notes"]

    OrchestratorEngine._sync_stopped_digest(engine, "U5", "unavailable", "模型服务不可用")
    digest = _u5_digest(ws)
    assert digest["status"] == "unavailable"
    assert "运行终止：unavailable" in digest["notes"]

    # U1-U4 digests are checkpointed by normal paths and must not be rewritten here.
    ws.unit_digest_json("U4").write_text('{"unit":"U4","status":"passed"}', encoding="utf-8")
    OrchestratorEngine._sync_stopped_digest(engine, "U4", "cancelled", "stop")
    assert json.loads(ws.unit_digest_json("U4").read_text(encoding="utf-8"))["status"] == "passed"


class _FakePage:
    def __init__(self, texts: list[tuple[str, float]]) -> None:
        self._blocks = [
            (50, y, 500, y + 20, text, idx, 0)
            for idx, (text, y) in enumerate(texts)
        ]

    def get_text(self, _kind: str) -> list[tuple]:
        return list(self._blocks)


_CUMCM_STRUCTURE = {
    "enabled": ["title", "abstract", "restatement", "ai_statement", "appendix"],
    "page_kinds": {
        "abstract": ["title", "abstract"],
        "body": ["restatement"],
        "ai_statement": ["ai_statement"],
        "appendix": ["appendix"],
    },
}
_CUMCM_POLICY = {
    "kind_start_markers": {
        "abstract": ["摘要"], "body": ["一、"], "ai_statement": ["八、"], "appendix": ["附录"],
    },
    "counted_kinds": ["body", "references", "ai_statement"],
    "header_band_pt": 55,
}


def test_page_spans_classify_appendix_starting_on_its_own_page() -> None:
    pages = [
        _FakePage([("摘要", 80)]),
        _FakePage([("一、问题重述", 80)]),
        _FakePage([("八、AI工具使用声明", 80)]),
        _FakePage([("附录", 80)]),
    ]
    spans = _spans(pages, _CUMCM_STRUCTURE, _CUMCM_POLICY)
    assert [(s["kind"], s["first"], s["last"]) for s in spans] == [
        ("abstract", 1, 1), ("body", 2, 2), ("ai_statement", 3, 3), ("appendix", 4, 4),
    ]


def test_page_spans_reject_mid_page_appendix_heading() -> None:
    pages = [
        _FakePage([("摘要", 80)]),
        _FakePage([("一、问题重述", 80)]),
        _FakePage([("九、参考文献", 80), ("附录", 300)]),
    ]
    with pytest.raises(ValueError, match="附录"):
        _spans(pages, _CUMCM_STRUCTURE, _CUMCM_POLICY)


def test_delivery_blocks_unresolved_upstream_provenance_and_relaxed_core_results(tmp_path: Path) -> None:
    from lib.delivery.checks import _unresolved_risk_issues

    ws = WorkspacePaths(tmp_path / "ws")
    ws.ensure_dirs("in_paper")
    ws.reports_dir.mkdir(parents=True, exist_ok=True)
    ws.unit_digest_json("U5").write_text(json.dumps({
        "unit": "U5", "status": "passed",
        "open_risks": [
            "上游 provenance 冲突（超出 U5 权限）：DERIVATION_LEDGER.md 的 Q4/Q5 主路径仍为旧值，"
            "与 results/q4.json、DATA_FREEZE.json 及论文不一致；需编排器对 DERIVATION_LEDGER.md 发起上游 focus_patch。",
            "问题五表 4 是放松口径诊断表，不构成可执行策略；40.011 s 只是该放松弹位组的并集，"
            "严格共享航向约束下的取值需重新求解。",
            "正文仅保留 4 张主图以控制页数。",
        ],
    }, ensure_ascii=False), encoding="utf-8")
    issues = _unresolved_risk_issues(ws.work_dir)
    assert any("上游推导台账冲突" in issue for issue in issues)
    assert any("不可执行或放松口径" in issue for issue in issues)

    ws.unit_digest_json("U5").write_text(json.dumps({
        "unit": "U5", "status": "passed",
        "open_risks": ["正文仅保留 4 张主图以控制页数。"],
    }, ensure_ascii=False), encoding="utf-8")
    assert _unresolved_risk_issues(ws.work_dir) == []


def test_prompt_runtime_metadata_carries_workspace_id_for_capture_scoping(tmp_path: Path) -> None:
    from core.contracts.schemas import ModelProfile

    ws = WorkspacePaths(tmp_path / "ws_capture_scope")
    ws.ensure_dirs("in_paper")
    engine = OrchestratorEngine(ws, ModelProfile(), "test")
    prompt = engine._assemble_prompt("U2")
    assert "- workspace_id: ws_capture_scope" in prompt


def test_english_coverage_flags_vertical_table_rules(tmp_path: Path) -> None:
    from lib.paper_checks.coverage import coverage_issues

    ws = WorkspacePaths(tmp_path / "ws")
    ws.ensure_dirs("in_paper")
    section = ws.paper_sections_dir / "4_model.tex"
    section.parent.mkdir(parents=True, exist_ok=True)
    tex = r"@begin{tabular}{|l|l|}@toprule A & B @@ @midrule 1 & 2 @@ @bottomrule@end{tabular}"
    section.write_text(tex.replace("@", chr(92)) + "\n", encoding="utf-8")
    issues = coverage_issues(ws.work_dir, {"language": "en"})
    assert any("表格列格式含竖线" in issue for issue in issues), issues
