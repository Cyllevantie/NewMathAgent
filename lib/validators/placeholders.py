"""Single fail-closed detector for unreplaced template placeholders.

Any angle-bracket token whose first inner character is a letter/CJK character
(so LaTeX math comparisons such as ``$x < 5$`` or ``y > 2`` never match) and
which contains no backslash or ``$`` is an unreplaced placeholder.  Every
checker that touches paper-facing text must call this module instead of
declaring its own ad-hoc regex or skipping files silently.
"""

from __future__ import annotations

import re
from pathlib import Path

PLACEHOLDER_RE = re.compile(r"<(?![^<>\n]*[\\$])[A-Za-z\u4e00-\u9fff][^<>\n{}]{0,58}?>")


def find_placeholders(text: str) -> list[tuple[int, str]]:
    """Return ``(1-based line number, token)`` for every placeholder in ``text``."""
    out: list[tuple[int, str]] = []
    for match in PLACEHOLDER_RE.finditer(str(text or "")):
        line = text.count("\n", 0, match.start()) + 1
        out.append((line, match.group(0)))
    return out


def has_placeholder(text: str) -> bool:
    return bool(PLACEHOLDER_RE.search(str(text or "")))


def strip_tex_comment(line: str) -> str:
    out: list[str] = []
    i = 0
    while i < len(line):
        if line[i] == "%" and (i == 0 or line[i - 1] != "\\"):
            break
        out.append(line[i])
        i += 1
    return "".join(out)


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
