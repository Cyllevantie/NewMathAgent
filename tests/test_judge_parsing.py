"""Strict judge-verdict extraction: fenced JSON beats prose braces; ambiguity still fails closed."""

from __future__ import annotations

from core.orchestrator.judge_parsing import _extract_json_block


def test_fenced_verdict_after_tex_braces_and_placeholders_is_parsed() -> None:
    text = (
        "Audit note: every metric is emitted via \\ResultValue{Q1:cost} and the "
        "q1_objective_cny tokens are placeholders.\n\n"
        '```json\n{"status": "PASS", "summary": "ok", "issues": []}\n```\n'
    )
    verdict = _extract_json_block(text)
    assert verdict is not None
    assert verdict["status"] == "PASS"


def test_malformed_prose_brace_does_not_shadow_a_valid_fence() -> None:
    text = 'prose {not json} then\n```json\n{"status": "ADVISORY", "issues": []}\n```'
    verdict = _extract_json_block(text)
    assert verdict is not None
    assert verdict["status"] == "ADVISORY"


def test_duplicate_verdict_fields_are_rejected() -> None:
    text = '```json\n{"status": "PASS", "status": "FAIL"}\n```'
    assert _extract_json_block(text) is None


def test_duplicate_positive_verdicts_are_rejected() -> None:
    text = '```json\n{"status": "PASS"}\n{"status": "PASS"}\n```'
    assert _extract_json_block(text) is None


def test_truncated_json_fence_is_rejected() -> None:
    text = '```json\n{"status": "PASS", "issues": [\n```'
    assert _extract_json_block(text) is None
