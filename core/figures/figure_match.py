"""Template and chart recipe scoring matcher for diagram selection."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_FIGURES_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class TemplateMatch:
    """Ranked HTML diagram template candidate with score and explanation reasons."""

    id: str
    title: str
    section: str
    file: str
    palettes: list[str]
    score: float
    reasons: list[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "section": self.section,
            "file": self.file,
            "palettes": self.palettes,
            "score": round(self.score, 2),
            "reasons": self.reasons,
        }


def load_templates(figures_dir: Path | None = None) -> list[dict[str, Any]]:
    """Load all diagram template descriptors from core/figures/templates.json."""
    base = figures_dir or _FIGURES_DIR
    path = base / "templates.json"
    if not path.is_file():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    rows = raw.get("templates") if isinstance(raw, dict) else raw
    return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []


def load_recipes(figures_dir: Path | None = None) -> list[dict[str, Any]]:
    """Load all academic chart recipes from core/figures/recipes.json."""
    base = figures_dir or _FIGURES_DIR
    path = base / "recipes.json"
    if not path.is_file():
        return []
    raw = json.loads(path.read_text(encoding="utf-8"))
    rows = raw.get("recipes") if isinstance(raw, dict) else raw
    return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []


def _split_terms(text: str) -> list[str]:
    return [tok.lower() for tok in re.findall(r"[a-z0-9_\-]+|[\u4e00-\u9fff]{2,}", text or "", re.IGNORECASE)]


def rank_templates(
    *,
    scene: str = "",
    section: str = "",
    keywords: str = "",
    top_k: int = 3,
    figures_dir: Path | None = None,
) -> list[TemplateMatch]:
    """Score HTML diagram templates by section, scene, and bilingual keyword overlap."""
    templates = load_templates(figures_dir)
    if not templates:
        return []

    raw_query = f"{scene} {section} {keywords}".strip().lower()
    query_terms = _split_terms(raw_query)
    sec_low = section.strip().lower()

    ranked: list[TemplateMatch] = []
    for tpl in templates:
        score = 1.0
        reasons: list[str] = []
        tpl_sec = str(tpl.get("section") or "").lower()
        tpl_title = str(tpl.get("title") or "")
        tpl_kws = [str(k).lower() for k in (tpl.get("keywords") or [])]

        if sec_low and (sec_low in tpl_sec or tpl_sec in sec_low):
            score += 4.0
            reasons.append(f"匹配章节类型 {tpl_sec}")

        matched_kws: list[str] = []
        for kw in tpl_kws:
            if kw and (kw in raw_query or any(t in kw or kw in t for t in query_terms)):
                score += 2.6
                matched_kws.append(kw)

        for term in query_terms:
            if term in tpl_title.lower() and term not in matched_kws:
                score += 1.8
                matched_kws.append(term)

        if matched_kws:
            reasons.append("命中关键词：" + "、".join(list(dict.fromkeys(matched_kws))[:5]))
        elif not reasons:
            reasons.append("通用建模流程图候选")

        ranked.append(
            TemplateMatch(
                id=str(tpl.get("id") or ""),
                title=tpl_title,
                section=tpl_sec,
                file=str(tpl.get("file") or ""),
                palettes=[str(p) for p in (tpl.get("palettes") or ["ink", "blue", "mist", "print"])],
                score=score,
                reasons=reasons,
            )
        )

    ranked.sort(key=lambda m: (-m.score, m.id))
    return ranked[: max(1, int(top_k))]
