# -*- coding: utf-8 -*-
r"""Markdown 里的裸 LaTeX 命令检查（缺 `$$` / `$` 包围）。

判据：代码块、行内代码、`$$…$$`、`$…$` 之外的正文里出现 `\frac` 一类命令即为违规。
散文里裸露的 LaTeX 命令在 xelatex 下不会渲染成公式，读者看到的是反斜杠字面量。

用法：`python -m lib.gate.checks.md_formula_wrap --root .` 或 `... <file.md> ...`
退出码：0 = 通过；1 = 发现裸 LaTeX（逐行给行号）；2 = 没有可查文件 / 文件读不了。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from ._scan import walk

#: 公式里常见、正文里不该裸露的 LaTeX 命令。
BARE_LATEX = re.compile(
    r"\\(tag|sqrt|hat|frac|tfrac|dot|ddot|begin\{(?:aligned|cases|bmatrix|pmatrix|equation)"
    r"|cdot|pm|mp|in|exists|forall|big|cap|cup|vec|widehat|widetilde|left|right"
    r"|sum|prod|int|partial|nabla|infty|leq|geq|neq|approx)\b"
)

DEFAULT_PATTERNS = ("reports/**/*.md", "paper/**/*.md")


def _blank(match):
    """Keep the line count of a removed block so reported line numbers stay true."""
    return "\n" * match.group(0).count("\n")


def bare_latex_lines(text):
    """Return (line number, line) for prose lines still holding a LaTeX command."""
    cleaned = re.sub(r"```[\s\S]*?```", _blank, text.replace("\r\n", "\n"))
    cleaned = re.sub(r"`[^`\n]+`", "", cleaned)
    cleaned = re.sub(r"\$\$[\s\S]*?\$\$", _blank, cleaned)
    cleaned = re.sub(r"\\\[[\s\S]*?\\\]", _blank, cleaned)
    cleaned = re.sub(r"\\\([\s\S]*?\\\)", _blank, cleaned)
    cleaned = re.sub(r"\$[^\n$]+\$", "", cleaned)
    return [(number, line.strip()[:100])
            for number, line in enumerate(cleaned.split("\n"), 1)
            if BARE_LATEX.search(line)]


def check(paths):
    """Return ({path: [(line, text)]}, unreadable) for files with bare LaTeX."""
    found, unreadable = {}, []
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            unreadable.append(f"{path}：{exc}")
            continue
        hits = bare_latex_lines(text)
        if hits:
            found[path] = hits
    return found, unreadable


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Markdown 裸 LaTeX 检查")
    ap.add_argument("files", nargs="*", help="要查的 .md 文件（给 --root 时可省略）")
    ap.add_argument("--root", default=".", help="项目根；不给 files 时按默认扫描面找")
    args = ap.parse_args(argv)
    if args.files:
        paths = [Path(item) for item in args.files]
    else:
        paths = walk(args.root, DEFAULT_PATTERNS, {".md"})
    if not paths:
        print("跳过：没有可查的 Markdown（扫描面 reports/ paper/）")
        return 2
    found, unreadable = check(paths)
    if unreadable:
        print("读不了（这些文件没查，不能算通过）：")
        for line in unreadable:
            print("  ✗ " + line)
    if not found:
        if unreadable:
            return 2
        print(f"裸 LaTeX 检查通过（查了 {len(paths)} 份 Markdown）")
        return 0
    total = sum(len(hits) for hits in found.values())
    print(f"发现 {total} 处裸 LaTeX（缺 $ 包围）：")
    for path, hits in found.items():
        print(f"  {path}")
        for number, line in hits[:10]:
            print(f"    L{number}: {line}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
