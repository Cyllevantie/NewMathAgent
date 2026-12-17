"""Tests for local structured knowledge base cards, INDEX.json, and BM25 search."""

from __future__ import annotations

from core.contracts.app_paths import AppPaths
from core.knowledge.search import load_knowledge_index, search_knowledge


def test_knowledge_index_completeness_and_card_size_budget() -> None:
    """Verify all structured cards exist on disk and stay within the 6 KB card size budget."""
    paths = AppPaths.default()
    cards = load_knowledge_index(paths.knowledge_dir)
    assert len(cards) >= 22

    categories = {c.category for c in cards}
    assert categories == {"problem_types", "methods", "contests", "pitfalls", "writing"}

    for card in cards:
        p = paths.knowledge_dir / card.file
        assert p.is_file(), f"Missing card file: {card.file}"
        assert 3 * 1024 <= card.size_bytes <= 6 * 1024
        assert card.size_bytes == len(p.read_bytes().replace(b"\r\n", b"\n"))


def test_bilingual_bm25_and_metadata_search_ranking() -> None:
    """Verify Chinese and English queries rank the expected top knowledge cards."""
    r_mo = search_knowledge(keywords="多目标优化 调度 帕累托", problem_type="optimization", top_k=3)
    assert r_mo
    assert any(res.card.id == "m_nsga2" for res in r_mo[:2])

    r_surv = search_knowledge(keywords="survival analysis Cox censored", top_k=3)
    assert r_surv
    assert r_surv[0].card.id == "m_survival"

    r_cumcm = search_knowledge(keywords="摘要 版心", contest="cumcm", top_k=3)
    assert r_cumcm
    assert r_cumcm[0].card.id == "c_cumcm"

    r_tex = search_knowledge(keywords="LaTeX 缺字 WinError", top_k=3)
    assert r_tex
    assert r_tex[0].card.id == "p_latex"
