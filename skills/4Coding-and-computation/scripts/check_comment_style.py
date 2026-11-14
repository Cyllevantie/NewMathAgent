#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""④ 代码注释风格检查：禁止装饰性横幅/分隔线。

默认查 `code/**/*.py`；加 `--include-skills` 时也查 `skills/**/*.py`（两边都不查
`_tmp/`、`code/outputs/`、`__pycache__`）。判据是“注释是不是用重复标点画框”，
不是“注释多不多”：

  # --------------------------------------------------------------------------- #
  # 数据质量
  # --------------------------------------------------------------------------- #

这种横幅会让代码显得花哨、也浪费上下文；普通的一两行解释不受影响。

`--strict` 额外禁止历史复盘式注释：带 `20xx-xx` 日期、`事故/旧版/以前/
曾经` 的历史复盘。长背景放 docs/，代码里只留一句可执行的警告。
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
import tokenize
from pathlib import Path

# 3 个以上同一种标点开头的注释行：--- / === / *** / ___ / ### / ~~~。
# 末尾允许带标题文字（`# ----- 数据质量 -----`），也允许整行只有标点。
_BANNER_RE = re.compile(r"^\s*#\s*([-=*_#~])\1{2,}")
# 行尾也是同一种标点（允许中间夹标题）—— 覆盖 `# --- title ---`。
_BANNER_TAIL_RE = re.compile(r"([-=*_#~])\1{2,}\s*$")
# C 风格块注释的横幅（本项目主要是 Python，但交付脚本偶尔有 .py 内的块注释）。
_BLOCK_BANNER_RE = re.compile(r"^\s*(?:/\*\*?|\*)\s*([-=*_#~])\1{2,}")
# 历史复盘：日期戳或版本对比。只用于 --strict。
_NARRATIVE_RE = re.compile(
    r"(?<![\w-])(?:19|20)\d{2}\s*[-年/.]|事故|旧版|以前|曾经")


def _comment_tokens(text: str):
    """Yield ``(line, comment)`` for real comments; docstrings are strings."""
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type == tokenize.COMMENT:
                yield tok.start[0], tok.string
    except (tokenize.TokenError, IndentationError):
        return


def _excluded(path: Path, root: Path) -> bool:
    rel = path.relative_to(root).as_posix()
    return (rel.startswith("code/outputs/") or "/__pycache__/" in ("/" + rel)
            or rel.endswith(".pyc"))


def find_issues(root: Path, files: list[str] | None = None, strict: bool = False,
                include_skills: bool = False) -> list[dict]:
    root = Path(root).resolve()
    code = root / "code"
    issues: list[dict] = []
    if files:
        paths = []
        for raw in files:
            p = Path(raw)
            p = p if p.is_absolute() else root / p
            if p.is_file() and p.suffix == ".py":
                paths.append(p.resolve())
    else:
        paths = sorted(code.rglob("*.py")) if code.is_dir() else []
        skills = root / "skills"
        if include_skills and skills.is_dir():
            paths += sorted(skills.rglob("*.py"))
        if not paths:
            return issues
    for path in paths:
        if not path.is_relative_to(root) or _excluded(path, root):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for i, comment in _comment_tokens(text):
            stripped = comment.strip()
            if not stripped:
                continue
            is_banner = bool(_BANNER_RE.match(comment) or _BLOCK_BANNER_RE.match(comment))
            # `# ----- 标题 -----`：开头和结尾都是 3+ 同种标点。单独用 tail 判会误伤
            # `# 结果保存在 results/ ----` 这种正文；必须同时有开头横幅。
            if not is_banner and _BANNER_TAIL_RE.search(stripped):
                head = stripped.lstrip("#").strip()
                is_banner = bool(re.match(r"^[-=*_#~]{3,}", head))
            if is_banner:
                issues.append({"file": path.relative_to(root).as_posix(),
                               "line": i,
                               "kind": "banner",
                               "text": stripped[:160]})
            elif strict and _NARRATIVE_RE.search(stripped):
                issues.append({"file": path.relative_to(root).as_posix(),
                               "line": i,
                               "kind": "narrative",
                               "text": stripped[:160]})
    return issues


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--json", action="store_true", help="输出 JSON（默认人读）")
    ap.add_argument("--files", nargs="*", default=None,
                    help="只查这些文件（相对 root）；省略 = 整个 code/")
    ap.add_argument("--strict", action="store_true",
                    help="同时禁止日期/事故/旧版式历史复盘注释")
    ap.add_argument("--include-skills", action="store_true",
                    help="同时扫描 skills/**/*.py（技能脚本也用同一套注释风格）")
    args = ap.parse_args()
    root = args.root.resolve()
    issues = find_issues(root, args.files or None, strict=args.strict,
                         include_skills=args.include_skills)
    result = {"schema_version": 1, "root": str(root),
              "status": "PASS" if not issues else "FAIL",
              "issues": issues}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        if issues:
            kinds = {it.get("kind", "banner") for it in issues}
            what = "装饰性注释横幅" if kinds == {"banner"} else "注释风格问题（横幅/历史复盘）"
            print(f"FAIL: {len(issues)} 处{what}")
            for it in issues[:80]:
                print(f"  {it['file']}:{it['line']}: {it['text']}")
            if len(issues) > 80:
                print(f"  ... 还有 {len(issues) - 80} 处")
        else:
            print("PASS: 未发现装饰性注释横幅" + ("或历史复盘注释" if args.strict else ""))
    return 0 if not issues else 1


if __name__ == "__main__":
    sys.exit(main())
