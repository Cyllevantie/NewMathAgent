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

`--strict` 额外禁止历史复盘式注释（日期戳与版本追溯语）。长背景放文档，代码里只留一句可执行的警告。

注释语言随模板：`--language auto`（默认）读 `runtime/effective_profile.json`；
英文模板的注释/docstring 出现中文即报 ``language`` 问题。
"""
from __future__ import annotations

import argparse
import ast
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
# 历史复盘：完整日期戳（YYYY-MM-DD / YYYY/MM/DD / YYYY.MM.DD / YYYY年M月D日）或版本追溯语。只用于 --strict。
_NARRATIVE_RE = re.compile(
    r"(?<![\w-])(?:19|20)\d{2}(?:[-/.]\d{1,2}[-/.]\d{1,2}|年\d{1,2}月\d{1,2}日)(?![\w-])"
    r"|\u4e8b\u6545|\u65e7\u7248|\u4ee5\u524d|\u66fe\u7ecf"
)
_CJK_RE = re.compile(r"[㐀-䶿一-鿿]")
# 只抓真正的流程/工单/待办噪声（区分大小写抓 U1–U5，避免误伤控制变量 u1/u2；不误伤算法术语如“第一阶段/迭代步骤/临时缓存”）。
_PROCESS_RE = re.compile(
    r"(?<![A-Za-z0-9_])U[1-5](?![A-Za-z0-9_])"
    r"|(?:本次(?:修复|修改|新增|改动|更新|调整|提交))"
    r"|(?:待办|修复(?:问题|bug|BUG|缺陷|报错)|临时(?:绕过|补丁|方案|修复|跳过|写死|测试))"
    r"|\b(?:TODO|FIXME|XXX|HACK)\b"
)
_CODING_COOKIE_RE = re.compile(r"^#.*coding[:=]\s*[-\w.]+", re.I)


def _language(root: Path, requested: str = "auto") -> str:
    """Resolve ``auto`` from task contract or active paper profile; unknown roots stay Chinese."""
    if requested in {"zh", "en"}:
        return requested
    from lib.paper_profile import normalize_template_id

    root_path = Path(root)
    candidates = (
        root_path / "reports" / "TASK_CONTRACT.json",
        root_path / "runtime" / "effective_profile.json",
        root_path / "paper" / "structure.json",
        root_path / ".workspace" / "project.json",
        root_path.parent / ".workspace" / "project.json",
    )
    for cand in candidates:
        try:
            data = json.loads(cand.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError, TypeError):
            continue
        if not isinstance(data, dict):
            continue
        profile = data.get("contest_profile") if isinstance(data.get("contest_profile"), dict) else data
        language = str(
            profile.get("code_comment_lang") or profile.get("language") or profile.get("lang") or ""
        ).strip().lower()
        if language in {"zh", "en"}:
            return language
        raw_template = str(
            profile.get("template") or profile.get("contest_id") or data.get("template") or ""
        ).strip()
        norm_tpl = normalize_template_id(raw_template)
        if norm_tpl in {"mcm", "apmcm"}:
            return "en"
        if norm_tpl == "cumcm":
            return "zh"
    return "zh"


def _docstring_tokens(text: str):
    """Yield ``(line, docstring)`` for module/class/function docstrings."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef,
                                 ast.AsyncFunctionDef)):
            continue
        body = getattr(node, "body", None) or []
        if not body:
            continue
        first = body[0]
        if (isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)):
            yield first.lineno, first.value.value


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
                include_skills: bool = False, language: str = "auto") -> list[dict]:
    root = Path(root).resolve()
    code = root / "code"
    language = _language(root, language)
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
            text = path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        try:
            tree = ast.parse(text)
        except (SyntaxError, ValueError):
            tree = None
        if tree is not None:
            rel = path.relative_to(root).as_posix()
            first_stmt = tree.body[0] if tree.body else None
            if (isinstance(first_stmt, ast.Expr) and isinstance(first_stmt.value, ast.Constant)
                    and isinstance(first_stmt.value.value, str)):
                issues.append({
                    "file": rel,
                    "line": first_stmt.lineno,
                    "kind": "leading_header",
                    "text": "文件开头不得写模块 docstring/头注释，请直接从 import 开始",
                })
            first_code_line = None
            for tok_type, _tok_str, (_srow, _scol), (_erow, _ecol), _line in tokenize.generate_tokens(
                io.StringIO(text).readline
            ):
                if tok_type in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE,
                                tokenize.ENCODING, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER):
                    continue
                first_code_line = _srow
                break
            if first_code_line is None:
                first_code_line = 0
            for i, comment in _comment_tokens(text):
                if i < first_code_line:
                    c_stripped = comment.strip()
                    if i == 1 and c_stripped.startswith("#!"):
                        continue
                    if i <= 2 and _CODING_COOKIE_RE.match(c_stripped):
                        continue
                    issues.append({
                        "file": rel,
                        "line": i,
                        "kind": "leading_comment",
                        "text": c_stripped[:160],
                    })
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
            elif _PROCESS_RE.search(stripped):
                issues.append({"file": path.relative_to(root).as_posix(),
                               "line": i,
                               "kind": "process_comment",
                               "text": stripped[:160]})
            elif strict and _NARRATIVE_RE.search(stripped):
                issues.append({"file": path.relative_to(root).as_posix(),
                               "line": i,
                               "kind": "narrative",
                               "text": stripped[:160]})
            if language == "en" and _CJK_RE.search(stripped):
                issues.append({"file": path.relative_to(root).as_posix(),
                               "line": i,
                               "kind": "language",
                               "text": stripped[:160]})
        if tree is not None:
            for node in ast.walk(tree):
                if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    body = getattr(node, "body", None) or []
                    if not body:
                        continue
                    first = body[0]
                    if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                            and isinstance(first.value.value, str)):
                        doc = " ".join(first.value.value.split())
                        processes = sorted({m.group(0) for m in _PROCESS_RE.finditer(doc)})
                        if processes:
                            issues.append({
                                "file": path.relative_to(root).as_posix(),
                                "line": first.lineno,
                                "kind": "process_comment",
                                "text": doc[:140],
                            })
        if language == "en":
            for i, docstring in _docstring_tokens(text):
                if not _CJK_RE.search(docstring):
                    continue
                issues.append({"file": path.relative_to(root).as_posix(),
                               "line": i,
                               "kind": "language",
                               "text": " ".join(docstring.split())[:160]})
    return issues


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--json", action="store_true", help="输出 JSON（默认人读）")
    ap.add_argument("--files", nargs="*", default=None,
                    help="只查这些文件（相对 root）；省略 = 整个 code/")
    ap.add_argument("--strict", action="store_true",
                    help="同时禁止日期与历史复盘式注释")
    ap.add_argument("--include-skills", action="store_true",
                    help="同时扫描 skills/**/*.py（技能脚本也用同一套注释风格）")
    ap.add_argument("--language", choices=("auto", "zh", "en"), default="auto",
                    help="注释语言；auto 读 runtime/effective_profile.json（默认）")
    args = ap.parse_args()
    root = args.root.resolve()
    issues = find_issues(root, args.files or None, strict=args.strict,
                         include_skills=args.include_skills,
                         language=args.language)
    result = {"schema_version": 1, "root": str(root),
              "status": "PASS" if not issues else "FAIL",
              "issues": issues}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        if issues:
            kinds = {it.get("kind", "banner") for it in issues}
            if kinds == {"banner"}:
                what = "装饰性注释横幅"
            elif kinds == {"language"}:
                what = "非英文注释/docstring"
            else:
                what = "注释风格问题（横幅/历史复盘/语言）"
            print(f"FAIL: {len(issues)} 处{what}")
            for it in issues[:80]:
                print(f"  {it['file']}:{it['line']}: {it['text']}")
            if len(issues) > 80:
                print(f"  ... 还有 {len(issues) - 80} 处")
        else:
            print("PASS: 未发现装饰性注释横幅"
                  + ("或历史复盘注释" if args.strict else "")
                  + ("或非英文注释" if args.language == "en" else ""))
    return 0 if not issues else 1


if __name__ == "__main__":
    sys.exit(main())
