"""Locate TeX review lines in extracted physical PDF pages without trusting old page numbers."""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import pymupdf

from lib.visualization.evidence import path_in


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold().replace("−", "-")
    return re.sub(r"[^\w=+\-<>≤≥∑∫]|_", "", text)


def _source(line: str) -> str:
    line = re.split(r"(?<!\\)%", line, maxsplit=1)[0]
    line = re.sub(r"\\(?:begin|end|label|eqref|ref|ResultValue|cite)\{[^{}]*\}", " ", line)
    for name, value in {"eta": "η", "Delta": "Δ", "alpha": "α", "beta": "β", "sum": "∑",
                        "le": "≤", "ge": "≥", "int": "∫", "pi": "π", "lambda": "λ"}.items():
        line = re.sub(r"\\" + name + r"\b", value, line)
    return _normalize(re.sub(r"\\[a-zA-Z]+", "", line))


def _hits(text: str, pages: list[str]) -> list[int]:
    if len(text) < 3:
        return []
    width = min(9, len(text))
    # Only use fragments that identify a single page. Common scientific terms and
    # recurring headers must not independently establish the claimed location.
    scores: dict[int, set[int]] = {}
    for i in range(len(text) - width + 1):
        fragment = text[i:i + width]
        found = [n for n, page in enumerate(pages, 1) if fragment in page]
        if len(found) == 1:
            scores.setdefault(found[0], set()).update(range(i, i + width))
    if not scores:
        return []
    # A phrase spanning a page break can also occur intact in the abstract.
    # Rank contiguous runs by the number of distinct source characters covered.
    runs: list[list[int]] = []
    for n in sorted(scores):
        if not runs or n != runs[-1][-1] + 1:
            runs.append([])
        runs[-1].append(n)
    ranked = sorted(((len(set().union(*(scores[n] for n in run))), run) for run in runs), reverse=True)
    covered, strongest = ranked[0]
    if covered < min(len(text), max(9, len(text) // 5)) or (
        len(ranked) > 1 and ranked[1][0] * 2 >= covered
    ):
        return []
    return strongest


def locate_formula_pages(root: Path, hints: list[dict]) -> dict[tuple[str, int], list[int]]:
    """Require a physical match, or bracketing context for a standalone display."""
    with pymupdf.open(path_in(root, "paper/main.pdf")) as doc:
        pages = [_normalize(page.get_text()) for page in doc]
    files = {}
    locations = {}
    for hint in hints:
        file, number = hint["file"], hint["line"]
        if file not in files:
            files[file] = path_in(root, file).read_text(encoding="utf-8-sig").splitlines()
        lines = files[file]
        if not 1 <= number <= len(lines):
            raise ValueError(f"公式行号越界 {file}:{number}")
        line = _source(lines[number - 1])
        matches = _hits(line, pages)
        if not matches:
            before = _hits(_source(" ".join(lines[max(0, number - 5):number - 1])), pages)
            after = _hits(_source(" ".join(lines[number:number + 4])), pages)
            if before and after and before[-1] == after[0]:
                matches = [before[-1]]
        locations[file, number] = matches
    return locations
