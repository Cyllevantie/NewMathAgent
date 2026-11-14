# -*- coding: utf-8 -*-
"""检查 `fig_roadmap` 的渲染器是否在 DRAWIO_REPORT.md 里留痕。

为什么需要它：DrawIO 是可选工具；缺失时 ⑦ 允许 matplotlib 兜底。问题是“兜底”
会换一套版式/字体，换台机器看起来就像流程图画错了。判据不要求必须用 DrawIO，
只要求报告里明确写出 `renderer: drawio` 或 `renderer: matplotlib`（以及兜底原因）。

用法：
    python skills/7Route-diagram/scripts/check_renderer.py --root .
    python skills/7Route-diagram/scripts/check_renderer.py --root . --json
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def issues(root: Path) -> list[str]:
    root = Path(root)
    drawio = root / "figures" / "fig_roadmap.drawio"
    pdf = root / "figures" / "fig_roadmap.pdf"
    if not drawio.is_file() and not pdf.is_file():
        return []                       # 没有路线图时由别的检查负责，不在这里重复报
    report = root / "reports" / "DRAWIO_REPORT.md"
    if not report.is_file():
        return ["缺 reports/DRAWIO_REPORT.md，无法确认 fig_roadmap 的渲染器"]
    text = report.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    marker = re.compile(r"^\s*(?:>\s*)?(?:[-*]\s*)?(?:\*\*)?(?:renderer|渲染器)(?:\*\*)?\s*[:：]",
                        re.I)
    # The value must belong to the marker line (or the line immediately after
    # it).  Searching the whole report for "matplotlib" lets a report pass just
    # because an unrelated note mentions it.
    blocks = []
    for i, line in enumerate(lines):
        if marker.match(line):
            blocks.append(" ".join(lines[i:i + 2]))
    if not blocks:
        return [
            "reports/DRAWIO_REPORT.md 没有记录 fig_roadmap 的 renderer。"
            "在「导出与自检记录」写 `renderer: drawio` 或 `renderer: matplotlib`；"
            "走 matplotlib 时同时写清原因与生成脚本。"
        ]
    if not any(re.search(r"drawio|draw\.io|matplotlib", block, re.I) for block in blocks):
        return [
            "reports/DRAWIO_REPORT.md 的 renderer 行没有写明实际渲染器（drawio / matplotlib）。"
            "在「导出与自检记录」写 `renderer: drawio` 或 `renderer: matplotlib`；"
            "走 matplotlib 时同时写清原因与生成脚本。"
        ]
    return []


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    found = issues(Path(a.root).resolve())
    if a.json:
        print(json.dumps({"issues": found}, ensure_ascii=False, indent=2))
    else:
        print("\n".join(found) if found else "PASS renderer provenance")
    return 0 if not found else 1


if __name__ == "__main__":
    raise SystemExit(main())
