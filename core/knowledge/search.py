"""Zero-dependency BM25 and metadata search over structured Markdown knowledge cards."""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from core.contracts.app_paths import AppPaths

_EN_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9_\-\.]*", re.IGNORECASE)
_CJK_SPAN_RE = re.compile(r"[\u4e00-\u9fff]+")


@dataclass(frozen=True)
class KnowledgeCard:
    """Metadata entry for one knowledge card in knowledge/INDEX.json."""

    id: str
    category: str
    title: str
    summary: str
    file: str
    tags: tuple[str, ...]
    contest: tuple[str, ...]
    problem_type: tuple[str, ...]
    size_bytes: int = 0


@dataclass(frozen=True)
class KnowledgeSearchResult:
    """Ranked knowledge card search match with score, matched terms, and file path."""

    card: KnowledgeCard
    score: float
    matched_terms: list[str]
    excerpt: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.card.id,
            "category": self.card.category,
            "title": self.card.title,
            "summary": self.card.summary,
            "file": self.card.file,
            "tags": list(self.card.tags),
            "score": round(self.score, 4),
            "matched_terms": self.matched_terms,
            "excerpt": self.excerpt,
        }


def tokenize_bilingual(text: str) -> list[str]:
    """Tokenize mixed Chinese and English text into lowercase words and CJK unigrams/bigrams."""
    tokens: list[str] = []
    for match in _EN_TOKEN_RE.findall(text.lower()):
        if len(match) >= 2 or match.isdigit():
            tokens.append(match)
    for span in _CJK_SPAN_RE.findall(text):
        for ch in span:
            tokens.append(ch)
        for idx in range(len(span) - 1):
            tokens.append(span[idx : idx + 2])
    return tokens


def load_knowledge_index(knowledge_dir: Path | None = None) -> list[KnowledgeCard]:
    """Load all structured card entries from knowledge/INDEX.json."""
    root = (knowledge_dir or AppPaths.default().knowledge_dir).resolve()
    index_file = root / "INDEX.json"
    if not index_file.is_file():
        return []
    raw = json.loads(index_file.read_text(encoding="utf-8"))
    entries = raw.get("cards") if isinstance(raw, dict) else raw
    if not isinstance(entries, list):
        return []
    cards: list[KnowledgeCard] = []
    for item in entries:
        if not isinstance(item, dict):
            continue
        cards.append(
            KnowledgeCard(
                id=str(item.get("id") or ""),
                category=str(item.get("category") or ""),
                title=str(item.get("title") or ""),
                summary=str(item.get("summary") or ""),
                file=str(item.get("file") or ""),
                tags=tuple(str(t) for t in item.get("tags") or []),
                contest=tuple(str(c).lower() for c in item.get("contest") or []),
                problem_type=tuple(str(p).lower() for p in item.get("problem_type") or []),
                size_bytes=int(item.get("size_bytes") or 0),
            )
        )
    return cards


def search_knowledge(
    *,
    keywords: str = "",
    problem_type: str = "",
    contest: str = "",
    category: str = "",
    top_k: int = 3,
    include_excerpt: bool = True,
    knowledge_dir: Path | None = None,
) -> list[KnowledgeSearchResult]:
    """Rank local knowledge cards using BM25 over title/tags/summary/body plus metadata boosts."""
    root = (knowledge_dir or AppPaths.default().knowledge_dir).resolve()
    cards = load_knowledge_index(root)
    if not cards:
        return []

    query_parts = [keywords, problem_type, contest, category]
    query_tokens = tokenize_bilingual(" ".join(p for p in query_parts if p))
    if not query_tokens:
        return [KnowledgeSearchResult(card=c, score=1.0, matched_terms=[]) for c in cards[:top_k]]

    docs_tokens: list[list[str]] = []
    card_bodies: list[str] = []
    for card in cards:
        body = ""
        card_path = root / card.file
        if card_path.is_file():
            try:
                body = card_path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                body = ""
        card_bodies.append(body)
        # Weight title, tags, and summary higher by repeating them in the indexed token bag.
        weighted_text = " ".join(
            [
                card.title,
                card.title,
                " ".join(card.tags),
                " ".join(card.tags),
                card.summary,
                " ".join(card.problem_type),
                " ".join(card.contest),
                body[:2400],
            ]
        )
        docs_tokens.append(tokenize_bilingual(weighted_text))

    n_docs = len(docs_tokens)
    avg_dl = sum(len(d) for d in docs_tokens) / max(1, n_docs)
    df: Counter[str] = Counter()
    for doc in docs_tokens:
        for term in set(doc):
            df[term] += 1

    k1 = 1.5
    b = 0.75
    wanted_pt = problem_type.strip().lower()
    wanted_contest = contest.strip().lower()
    wanted_cat = category.strip().lower()
    unique_q = list(dict.fromkeys(query_tokens))

    scored: list[KnowledgeSearchResult] = []
    for idx, card in enumerate(cards):
        tf = Counter(docs_tokens[idx])
        dl = max(1, len(docs_tokens[idx]))
        score = 0.0
        matched: list[str] = []

        for term in unique_q:
            freq = tf.get(term, 0)
            if freq <= 0:
                continue
            matched.append(term)
            doc_freq = df.get(term, 0)
            idf = math.log(1.0 + (n_docs - doc_freq + 0.5) / (doc_freq + 0.5))
            denom = freq + k1 * (1.0 - b + b * dl / avg_dl)
            score += idf * ((freq * (k1 + 1.0)) / denom)

        if wanted_pt and any(wanted_pt in pt or pt in wanted_pt for pt in card.problem_type):
            score += 3.5
        if wanted_contest and any(wanted_contest in c or c in wanted_contest for c in card.contest):
            score += 3.5
        if wanted_cat and card.category.lower() == wanted_cat:
            score += 2.0

        if score > 0.0:
            excerpt = ""
            if include_excerpt and card_bodies[idx]:
                lines = [ln.strip() for ln in card_bodies[idx].splitlines() if ln.strip() and not ln.startswith("#")]
                excerpt = " ".join(lines[:4])[:320]
            scored.append(
                KnowledgeSearchResult(
                    card=card,
                    score=score,
                    matched_terms=matched[:12],
                    excerpt=excerpt,
                )
            )

    scored.sort(key=lambda item: (-item.score, item.card.id))
    return scored[: max(1, int(top_k))]
