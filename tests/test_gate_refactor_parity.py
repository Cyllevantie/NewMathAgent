"""Behavior-locking parity tests for check_skeleton and orchestrator judge parsing."""

from __future__ import annotations

from pathlib import Path

from core.orchestrator.gates import (
    _extract_json_block,
    _merge_track_statuses,
    _parse_track_verdict,
    verdict_to_repair_ticket,
)
from core.orchestrator.ledger import JudgeIssue, JudgeVerdict
from core.runner.zcode_runner import TurnResult
from lib.validators import check_skeleton as sk


def _seed_sample_paper(root: Path) -> Path:
    sec = root / "paper" / "sections"
    blocks = root / "paper" / "blocks"
    sec.mkdir(parents=True, exist_ok=True)
    blocks.mkdir(parents=True, exist_ok=True)

    (blocks / "abstract.tex").write_text(
        r"\abstractcn{本文提出联合优化模型，仿真中无失败记录，但主要局限在于样本量不足。}" + "\n",
        encoding="utf-8",
    )
    (sec / "1_restatement.tex").write_text(
        "\\section{问题重述}\n"
        "数据包含空白模板与描述符表，以及直角引号「示例」和解释（主档）。\n",
        encoding="utf-8",
    )
    (sec / "4_symbols.tex").write_text(
        "\\section{符号说明}\n"
        "\\begin{longtable}{ll}\n"
        "\\textbf{符号} & \\textbf{含义} \\\\\n"
        "$\\rho$ & 密度（kg/m$^3$） \\\\\n"
        "\\end{longtable}\n",
        encoding="utf-8",
    )
    (sec / "5_problem1.tex").write_text(
        "\\section{模型建立与求解}\n"
        "\\paragraph{总结标签}\n\n"
        "\\textbf{结果汇总。}正文出现登记表与软判据，同时使用判合规和入口门槛。\n"
        "\\begin{tabular}{cc}\n"
        "A & \\begin{tabular}{c}1\\\\2\\end{tabular} \\\\\n"
        "\\end{tabular}\n"
        "\\begin{table}\\begin{tabular}{cc}a&b\\\\1&2\\\\\\end{tabular}\\end{table}\n"
        "\\begin{table}\\begin{tabular}{cc}c&d\\\\3&4\\\\\\end{tabular}\\end{table}\n",
        encoding="utf-8",
    )
    return root


def test_check_skeleton_rules_produce_exact_expected_diagnostics(tmp_path: Path) -> None:
    root = _seed_sample_paper(tmp_path / "paper_ws")

    wording = sk._wording_problems(root)
    assert len(wording) == 2
    assert "直角引号" in wording[0]
    assert "解释型括号" in wording[1]

    abs_probs = sk._abstract_limit_problems(root)
    assert len(abs_probs) == 1
    assert "主要局限" in abs_probs[0] and "样本量不足" in abs_probs[0]
    assert "「失败」" not in abs_probs[0]

    impl_probs = sk._implementation_word_problems(root)
    assert len(impl_probs) == 1 and "[登记表]" in impl_probs[0]

    meta_probs = sk._meta_word_problems(root)
    assert len(meta_probs) == 1 and "[软判据]" in meta_probs[0] and "[门槛]" not in meta_probs[0]

    jargon_probs = sk._jargon_phrase_problems(root)
    assert len(jargon_probs) == 1 and "[判合规]" in jargon_probs[0]

    attach_probs = sk._attachment_word_problems(root)
    assert len(attach_probs) == 1 and "[空白模板]" in attach_probs[0] and "[描述符表]" in attach_probs[0]

    sym_probs = sk._symbols_problems(root)
    assert len(sym_probs) == 1 and "2 列" in sym_probs[0]

    topic_probs = sk._topic_label_problems(root)
    assert len(topic_probs) == 1
    assert not any("\\paragraph" in item for item in topic_probs)
    assert any("段首标签以句号收尾" in item for item in topic_probs)

    nested_probs = sk._nested_cell_problems(root)
    assert len(nested_probs) == 1 and "第二层 tabular" in nested_probs[0]

    pair_probs = sk._table_pairing_problems(root)
    assert len(pair_probs) == 1 and "列结构与行数完全相同" in pair_probs[0]


def test_judge_parsing_helpers_preserve_exact_semantics(tmp_path: Path) -> None:
    fenced = 'Analysis...\n```json\n{"status": "FAIL", "summary": "bad eq", "issues": [{"code": "E1", "severity": "blocker", "description": "sign error"}]}\n```'
    assert _extract_json_block(fenced)["status"] == "FAIL"
    assert _extract_json_block('prefix {"a": 1} middle {"status": "PASS"}')['status'] == "PASS"

    turn_ok = TurnResult(0, "s1", tmp_path, "custom", fenced, 0.1)
    status, issues, summary = _parse_track_verdict("proof", turn_ok)
    assert status == "verified_failure" and summary == "bad eq" and len(issues) == 1 and issues[0].code == "E1"

    turn_err = TurnResult(1, "s1", tmp_path, "custom", "", 0.1, failed=True, error_message="boom")
    err_status, err_issues, _ = _parse_track_verdict("proof", turn_err)
    assert err_status == "unavailable" and err_issues[0].code == "proof_runtime_error"

    assert _merge_track_statuses(["pass", "advisory"]) == "advisory"
    assert _merge_track_statuses(["pass", "verified_failure", "advisory"]) == "verified_failure"
    assert _merge_track_statuses(["verified_failure", "unavailable"]) == "unavailable"

    verdict = JudgeVerdict(
        gate_name="u2_gate1",
        unit="U2",
        status="verified_failure",
        subject_digest="abc",
        summary="bad eq",
        issues=[JudgeIssue(code="E1", severity="blocker", description="sign error", track="proof")],
        round_index=2,
    )
    ticket = verdict_to_repair_ticket(verdict, target_unit="U2")
    assert ticket.ticket_id == "tkt_u2_gate1_r2"
    assert len(ticket.issues) == 1 and ticket.issues[0].code == "E1"
