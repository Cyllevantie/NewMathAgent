# -*- coding: utf-8 -*-
r"""把中文正文里误用的 ASCII 直引号成对规范成中文弯引号。

为什么需要：中文论文正文写成 ASCII 直引号时，xelatex 竞赛模板（Times New Roman 主字体）
下渲染成两个一样的竖引号，而不是中文全角弯引号。正文里逐处手改容易漏，所以在编译前统一规范。

安全设计（只碰中文正文，绝不动代码/数学/命令）：
  1. 先挖出并用占位符保护：lstlisting/verbatim/minted 环境、行内 \verb、
     数学 $$…$$ / $…$ / \[…\] / \(…\)、\url{}/\href{} 的第一参数。
  2. 只转「CJK 上下文」的直引号：紧邻一侧是中文字符（含全角标点）才算。
     纯英文里的引号与代码里的字符串一律不动。
  3. 同一自然段（空行分隔）内按出现顺序成对：奇数次 → 左引号，偶数次 → 右引号。
  4. 还原占位符。

用法：`python -m lib.gate.checks.cjk_quotes --root . --write` 或 `... <file.tex> ...`
退出码：0 = 通过（无直引号）；1 = 有直引号（dry-run 时只报告）；2 = 没有可查文件 / 文件读不了。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from ._scan import walk

_CJK = (
    "\u4e00-\u9fff"      # CJK 统一表意
    "\u3400-\u4dbf"      # 扩展 A
    "\uff00-\uffef"      # 全角符号（含全角标点）
    "\u3000-\u303f"      # CJK 标点（。，、等）
)
_CJK_RE = re.compile(f"[{_CJK}]")

#: 需要整体保护、内部引号不碰的区域（按保护优先级分组：先代码/URL，再 % 注释，再数学环境）。
_VERBATIM_ENV_NAMES = (
    r"lstlisting\*?|verbatim\*?|minted\*?|Verbatim\*?|BVerbatim\*?|LVerbatim\*?|"
    r"alltt\*?|tcblisting\*?|filecontents\*?"
)
_VERBATIM_BEGIN_RE = re.compile(r"\\begin\{(" + _VERBATIM_ENV_NAMES + r")\}")
_LINE_COMMENT_PREFIX_RE = re.compile(r"(?<!\\)(?:\\\\)*%")
_VERBATIM_PROTECT_PATTERNS = (
    re.compile(r"\\begin\{(" + _VERBATIM_ENV_NAMES + r")\}.*?\\end\{\1\}", re.S),
    re.compile(r"\\verb\*?(.).*?\1"),
    re.compile(r"\\(?:url|href)\{[^}]*\}"),
)
# Unescaped `%` comment (even number of preceding backslashes, so `\%` stays prose while `\\%` starts a comment).
_COMMENT_PROTECT_RE = re.compile(r"((?:^|[^\\])(?:\\\\)*)(%[^\r\n]*)", re.M)
_MATH_PROTECT_PATTERNS = (
    re.compile(r"\$\$.*?\$\$", re.S),
    re.compile(r"(?<!\\)\$.*?(?<!\\)\$", re.S),
    re.compile(r"\\\[.*?\\\]", re.S),
    re.compile(r"\\\(.*?\\\)", re.S),
)
_PROTECT_PATTERNS = _VERBATIM_PROTECT_PATTERNS + _MATH_PROTECT_PATTERNS

_PLACEHOLDER = "\x00MHQP{}\x00"
_DOC_PLACEHOLDER = "\x00MHQV{}\x00"
DEFAULT_PATTERNS = ("paper/**/*.tex",)
#: 排版层的稳定外壳（排版层独占，U5 写作不许碰）—— 扫进来再 --write 就是越权改模板。
#: 判据来自 `check_skeleton.py:1962` 的正文面：paper/sections、paper/blocks。
SKIP_PARTS = {"_base", "base"}
SKIP_NAMES = {"main.tex", "paper-structure.tex"}


def body_files(paths, root=None):
    """Drop template shells; keep only typeset body .tex files."""
    kept = []
    root = Path(root).resolve() if root else None
    for path in paths:
        if path.name in SKIP_NAMES:
            continue
        try:
            parts = path.resolve().relative_to(root).parts if root else path.parts
        except ValueError:
            parts = path.parts
        if any(part in SKIP_PARTS for part in parts):
            continue
        kept.append(path)
    return kept


def _protect(text):
    """Replace protected spans with placeholders; return (masked, restore list)."""
    store = []

    def repl(match):
        store.append(match.group(0))
        return _PLACEHOLDER.format(len(store) - 1)

    def repl_comment(match):
        store.append(match.group(2))
        return match.group(1) + _PLACEHOLDER.format(len(store) - 1)

    for pattern in _VERBATIM_PROTECT_PATTERNS:
        text = pattern.sub(repl, text)
    text = _COMMENT_PROTECT_RE.sub(repl_comment, text)
    for pattern in _MATH_PROTECT_PATTERNS:
        text = pattern.sub(repl, text)
    return text, store


def _protect_verbatim_envs(text):
    """Mask multiline verbatim/code environments across the whole document before blank-line splitting."""
    store = []
    out = []
    cursor = 0
    for match in _VERBATIM_BEGIN_RE.finditer(text):
        if match.start() < cursor:
            continue
        line_start = text.rfind("\n", 0, match.start()) + 1
        if _LINE_COMMENT_PREFIX_RE.search(text[line_start:match.start()]):
            continue
        end_tag = f"\\end{{{match.group(1)}}}"
        end_pos = text.find(end_tag, match.end())
        if end_pos == -1:
            continue
        block_end = end_pos + len(end_tag)
        out.append(text[cursor:match.start()])
        store.append(text[match.start():block_end])
        out.append(_DOC_PLACEHOLDER.format(len(store) - 1))
        cursor = block_end
    out.append(text[cursor:])
    return "".join(out), store


def _restore_with(text, store, template):
    for index in range(len(store) - 1, -1, -1):
        text = text.replace(template.format(index), store[index])
    return text


def _restore(text, store):
    return _restore_with(text, store, _PLACEHOLDER)


def normalize_text(text):
    """Return (new text, changed count) for one paragraph."""
    masked, store = _protect(text)
    chars = list(masked)
    total = len(chars)
    changed = 0
    opened = False
    for index, char in enumerate(chars):
        if char != '"':
            continue
        left = chars[index - 1] if index > 0 else ""
        right = chars[index + 1] if index + 1 < total else ""
        if not (_CJK_RE.match(left) or _CJK_RE.match(right)):
            continue
        if not opened:
            chars[index] = "\u201c"
            opened = True
        else:
            chars[index] = "\u201d"
            opened = False
        changed += 1
    return _restore("".join(chars), store), changed


def normalize_document(text):
    """Protect verbatim blocks document-wide, then normalize paragraph by paragraph."""
    masked_doc, doc_store = _protect_verbatim_envs(text)
    parts = re.split(r"(\n\s*\n)", masked_doc)
    out, total = [], 0
    for part in parts:
        if not part.strip():
            out.append(part)
            continue
        new, count = normalize_text(part)
        out.append(new)
        total += count
    return _restore_with("".join(out), doc_store, _DOC_PLACEHOLDER), total


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="中文直引号规范成弯引号")
    ap.add_argument("files", nargs="*", help="要处理的 .tex（给 --root 时可省略）")
    ap.add_argument("--root", default=".", help="项目根；不给 files 时按默认扫描面找")
    ap.add_argument("--dry-run", action="store_true", help="只报告，不改写")
    ap.add_argument("--write", action="store_true", help="原地改写")
    args = ap.parse_args(argv)
    if args.write and args.dry_run:
        print("不能同时给 --dry-run 与 --write")
        return 2
    paths = ([Path(item) for item in args.files] if args.files
             else walk(args.root, DEFAULT_PATTERNS, {".tex"}))
    paths = body_files(paths, args.root)
    if not paths:
        print("跳过：没有可查的 .tex（扫描面 paper/；已跳过 _base/base 与 main.tex）")
        return 2
    grand = 0
    unreadable = []
    for path in paths:
        try:
            before = path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError as exc:
            unreadable.append(f"{path}：{exc}")
            continue
        after, count = normalize_document(before)
        grand += count
        if count and args.write:
            path.write_text(after, encoding="utf-8", newline="")
        tag = "已改写" if (count and args.write) else ("待改写" if count else "无需改")
        print(f"{path}: {count} 处直引号 -> 弯引号（{tag}）")
    print(f"总计 {grand} 处")
    if unreadable:
        print("读不了（这些文件没查，不能算通过）：")
        for line in unreadable:
            print("  ✗ " + line)
    if grand and not args.write:
        print("要落盘加 --write；本检查的判据是「零处直引号」，所以这里按未通过计。")
        return 1
    if unreadable:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
