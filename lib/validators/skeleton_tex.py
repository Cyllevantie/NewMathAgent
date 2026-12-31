"""Pure LaTeX comment, heading, prose, and table parsing helpers shared by skeleton checks."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

TEMPLATES_REL = "templates"
PAPER_SECTIONS_REL = "paper/sections"
BLOCKS_REL = "paper/blocks"

HEADING_RE = re.compile(r"\\(section|subsection|subsubsection)\*?\{")
LEVELS = {"section": 1, "subsection": 2, "subsubsection": 3}

_TABLE_BEGIN_RE = re.compile(r"\\begin\{(longtable|tabular|tblr|longtblr|talltblr)\}(?:\s*\[[^\]]*\])?")
_TABLE_END_RE = re.compile(r"\\end\{(longtable|tabular|tblr|longtblr|talltblr)\}")
THREELINE_RE = re.compile(r"\\(threelinetable|notedtable)\b")
TABLE_NUM_RE = re.compile(r"表\s*\d+")
SECTION_SPLIT_RE = re.compile(r"\\(?:sub)*section\*?\{")


def collect_paper_tex_files(
    root: Path | str,
    *,
    include_appendix: bool = False,
    exclude_names: Iterable[str] = (),
    main_before_blocks: bool = False,
) -> list[Path]:
    """Collect paper section, block, main, and optional appendix .tex files in deterministic order."""
    base = Path(root)
    files: list[Path] = []
    sec_dir = base / PAPER_SECTIONS_REL
    if sec_dir.is_dir():
        files.extend(sorted(sec_dir.glob("*.tex")))
    main_tex = base / "paper" / "main.tex"
    blocks_dir = base / BLOCKS_REL
    if main_before_blocks:
        if main_tex.is_file():
            files.append(main_tex)
        if blocks_dir.is_dir():
            files.extend(sorted(blocks_dir.glob("*.tex")))
    else:
        if blocks_dir.is_dir():
            files.extend(sorted(blocks_dir.glob("*.tex")))
        if main_tex.is_file():
            files.append(main_tex)
    excluded = set(exclude_names)
    if excluded:
        files = [p for p in files if p.name not in excluded]
    return files


def _strip_comment(line: str) -> str:
    """Remove unescaped LaTeX line comments starting at `%`."""
    out, i = [], 0
    while i < len(line):
        if line[i] == "%" and (i == 0 or line[i - 1] != "\\"):
            break
        out.append(line[i])
        i += 1
    return "".join(out)


def _prose_len(text: str) -> int:
    """Count non-whitespace characters after stripping comments and LaTeX macros."""
    text = "\n".join(_strip_comment(line) for line in text.splitlines())
    text = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?(\{[^{}]*\})*", "", text)
    return len(re.sub(r"[\s${}\\]", "", text))


def _balanced(text: str, start: int) -> str:
    """Extract brace-balanced text starting immediately after an opening `{`."""
    depth, i, out = 1, start, []
    while i < len(text):
        ch = text[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return "".join(out)
        out.append(ch)
        i += 1
    return "".join(out)


def headings_of(path: Path) -> list[tuple[int, str]]:
    """Return ordered `(level, title)` pairs for section headings in one .tex file."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    text = "\n".join(_strip_comment(line) for line in text.splitlines())
    out, pos = [], 0
    while True:
        m = HEADING_RE.search(text, pos)
        if not m:
            break
        title = _balanced(text, m.end()).strip()
        out.append((LEVELS[m.group(1)], re.sub(r"\s+", " ", title)))
        pos = m.end()
    return out


def items_of(path: Path) -> list[str]:
    """Return comment-stripped `\\item` segments from one .tex file."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    text = "\n".join(_strip_comment(line) for line in text.splitlines())
    heads = [m.start() for m in re.finditer(r"\\item\b", text)]
    return [
        re.sub(r"\s+", " ", text[a:b]).strip()
        for a, b in zip(heads, heads[1:] + [len(text)])
    ]


def _table_blocks(text: str) -> list[tuple[str, str, int, int]]:
    """Extract `(colspec, body, start, end)` tuples for all `longtable`/`tabular` environments."""
    out, pos = [], 0
    while True:
        m = _TABLE_BEGIN_RE.search(text, pos)
        if not m:
            return out
        i = m.end()
        while i < len(text) and text[i] in " \t\r\n":
            i += 1
        if i < len(text) and text[i] == "{":
            raw_opts = _balanced(text, i + 1)
            if m.group(1) in {"tblr", "longtblr", "talltblr"}:
                cm = re.search(r"colspec\s*=\s*\{", raw_opts)
                if cm:
                    bpos = raw_opts.index("{", cm.start())
                    spec = _balanced(raw_opts, bpos + 1)
                else:
                    spec = raw_opts.split(",", 1)[0].strip() or "l"
            else:
                spec = raw_opts
            body_start = i + len(raw_opts) + 2
        else:
            spec = "l"
            body_start = m.end()
        end = re.compile(r"\\end\{" + m.group(1) + r"\}").search(text, body_start)
        if not end:
            return out
        body = text[body_start:end.start()]
        body = re.sub(r"\\begin\{[^}]*\}.*?\\end\{[^}]*\}", "", body, flags=re.S)
        body = body.replace(r"\&", "\x00")
        for rule in (
            r"\endfirsthead",
            r"\endhead",
            r"\endfoot",
            r"\endlastfoot",
            r"\toprule",
            r"\midrule",
            r"\bottomrule",
            r"\addlinespace",
        ):
            body = body.replace(rule, "")
        out.append((spec, body, m.start(), end.end()))
        pos = end.end()


def _cell_text(cell: str) -> str:
    """Return visible text inside one table cell after removing LaTeX formatting macros."""
    out = re.sub(r"\\[a-zA-Z]+\*?", "", cell)
    return re.sub(r"\s+", "", out).strip("{}").strip()


def _table_rows(body: str) -> list[list[str]]:
    """Split outer cells and rows while preserving line breaks inside makecell and similar groups."""
    rows: list[list[str]] = []
    cells: list[str] = []
    start = depth = pos = 0
    while pos < len(body):
        token = body[pos]
        if depth == 0 and (token == "&" or body.startswith(r"\\", pos)):
            cells.append(body[start:pos].strip())
            if token == "&":
                pos += 1
            else:
                if len(cells) > 1:
                    rows.append(cells)
                cells = []
                pos += 2
            start = pos
            continue
        if token == "\\" and pos + 1 < len(body) and body[pos + 1] in "\\{}&%":
            pos += 2
            continue
        if token == "{":
            depth += 1
        elif token == "}":
            depth = max(0, depth - 1)
        pos += 1
    cells.append(body[start:].strip())
    if len(cells) > 1:
        rows.append(cells)
    return [[cell.replace("\x00", r"\&") for cell in row] for row in rows]


def _column_count(spec: str) -> int:
    """Count data columns while skipping column arguments and S/Q/X options."""
    n = i = 0
    while i < len(spec):
        ch = spec[i]
        if ch in "lcrXpmbLCRSQ":
            n += 1
        if ch in "{[":
            depth, closing = 1, "}" if ch == "{" else "]"
            while depth and i + 1 < len(spec):
                i += 1
                depth += (spec[i] == ch) - (spec[i] == closing)
        i += 1
    return n


def _prose_chars(text: str) -> str:
    """Extract Chinese prose characters after stripping LaTeX commands, options, and math delimiters."""
    t = re.sub(r"\\[A-Za-z@]+\*?", " ", text)
    t = re.sub(r"\[[^\]]*\]", " ", t)
    t = re.sub(r"[{}$&_^~]", " ", t)
    t = re.sub(r"\d+(?:\.\d+)?", " ", t)
    return "".join(re.findall(r"[\u4e00-\u9fff][\u4e00-\u9fff，。；：、（）《》…—·]*", t))


def _three_line_units(text: str) -> list[dict]:
    """Read standard and annotated three-line table wrappers."""
    out = []
    for m in THREELINE_RE.finditer(text):
        i = m.end()
        groups = []
        uses_notes = m[1] == "notedtable"
        for _ in range(6 if uses_notes else 5):
            while i < len(text) and text[i] in " \t\r\n":
                i += 1
            if i >= len(text) or text[i] != "{":
                break
            g = _balanced(text, i + 1)
            groups.append(g)
            i += len(g) + 2
        col = 2 if uses_notes else 1
        if len(groups) >= (6 if uses_notes else 4):
            rows = _table_rows(groups[col + 1]) + _table_rows(groups[col + 2])
            out.append({"start": m.start(), "end": i, "specs": [groups[col].strip()], "rows": [len(rows)]})
    return out


def _table_units(text: str) -> list[dict]:
    """List table floats, `\\threelinetable` calls, and bare tabulars in document order."""
    masked, units = list(text), []
    for m in re.finditer(r"\\begin\{table\*?\}(?:\[[^\]]*\])?[\s\S]*?\\end\{table\*?\}", text):
        specs, rows = [], []
        for spec, body, _, _ in _table_blocks(m.group(0)):
            specs.append(spec)
            rows.append(len([r for r in _table_rows(body) if len(r) > 1]))
        units.append({"start": m.start(), "end": m.end(), "specs": specs, "rows": rows})
        for i in range(m.start(), m.end()):
            masked[i] = " "
    for u in _three_line_units(text):
        units.append(u)
        for i in range(u["start"], min(u["end"], len(masked))):
            masked[i] = " "
    holey = "".join(masked)
    for spec, body, a, b in _table_blocks(holey):
        units.append(
            {
                "start": a,
                "end": b,
                "specs": [spec],
                "rows": [len([r for r in _table_rows(body) if len(r) > 1])],
            }
        )
    return sorted(units, key=lambda u: u["start"])


def _norm_spec(spec: str) -> str:
    """Normalize equivalent LaTeX column specs by stripping `@{}` and expanding `*{k}{...}`."""
    s = re.sub(r"\s+", "", spec)
    s = s.replace("@{}", "")
    while True:
        m = re.search(r"\*\{(\d+)\}\{([^{}]*)\}", s)
        if not m:
            return s
        s = s[: m.start()] + m.group(2) * int(m.group(1)) + s[m.end() :]


def _table_num(blk: str) -> str:
    """Extract normalized table label (e.g. `表1`) from a table snippet."""
    m = TABLE_NUM_RE.search(blk)
    return m.group(0).replace(" ", "") if m else "（无表号）"
