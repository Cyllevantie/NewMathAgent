"""Single fail-closed detector for unreplaced template placeholders.

Any angle-bracket token whose inner text starts with a letter/CJK character or a
range heading (e.g. ``<3-5 evidence-linked ...>``, ``<4-6 paragraphs ...>``) —
including multiline template guidance blocks and tokens referencing LaTeX macros
such as ``\\ResultValue`` or ``\\TeamNumber`` — is detected as an unreplaced
placeholder, while normal LaTeX math comparisons (``$x < 5$``), generic C++
types (``vector<int>``), tabular colspecs (``<{...}``), and URLs
(``<https://...>``) are never matched.
"""

from __future__ import annotations

import re
from pathlib import Path

from lib.utils.tex import strip_tex_comment

PLACEHOLDER_RE = re.compile(
    r"(?<![A-Za-z0-9_)])"
    r"<"
    r"(?!https?://|ftp://|mailto:)"
    r"(?:[A-Za-z\u4e00-\u9fff](?:->|-(?!>)|\\(?:[A-Za-z]+|[_#%&])|\n(?!\s*\n)|[^-<>$\\{}\n]){1,360}"
    r"|\d+\s*[-–]\s*\d+\s+[A-Za-z\u4e00-\u9fff](?:->|-(?!>)|\\(?:[A-Za-z]+|[_#%&])|\n(?!\s*\n)|[^-<>$\\{}\n]){0,360})"
    r"(?<!-)>"
)


def find_placeholders(text: str) -> list[tuple[int, str]]:
    """Return ``(1-based line number, token)`` for every placeholder in ``text``."""
    out: list[tuple[int, str]] = []
    for match in PLACEHOLDER_RE.finditer(str(text or "")):
        line = text.count("\n", 0, match.start()) + 1
        out.append((line, match.group(0)))
    return out


def has_placeholder(text: str) -> bool:
    return bool(PLACEHOLDER_RE.search(str(text or "")))


def scan_files(paths: list[Path], root: Path | None = None) -> list[tuple[str, int, str]]:
    """Scan .tex files (comments stripped) and return ``(rel_path, line, token)``."""
    hits: list[tuple[str, int, str]] = []
    for path in paths:
        try:
            raw = path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        body = "\n".join(strip_tex_comment(line) for line in raw.splitlines())
        rel = path.relative_to(root).as_posix() if root is not None else path.as_posix()
        for line, token in find_placeholders(body):
            hits.append((rel, line, token))
    return hits
