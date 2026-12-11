#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""列出所有交付图题 + manifest caption（只枚举，不判真伪）。

⑪ 首轮全量的机械抓手：把正文/附录里所有图宏的题注、以及
``figures/manifest.json`` 里的 caption/claim 一次性列全。它不判断
“题注和图上画的是不是同一个东西”——那是审查 agent 的活；它只保证
**附录图题这种最容易漏的面不会因为没扫到而漏报**。

用法（在仓库根跑）::

    python skills/11Cross-question-check/scripts/caption_inventory.py --root .

输出 JSON（stdout）::

    {
      "tex": [{"file": "...", "line": 26, "macro": "appfigure",
               "figure": "fig_q1_calibration", "caption": "图 A1：..."}],
      "manifest": [{"figure": "...", "caption": "...", "claim": "..."}],
      "warnings": ["..."]
    }
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# macro -> [(题注下标, 图文件下标), ...]，都是“必需参数”的 0-based 下标。
# 参数签名见 paper/_base/macros.tex：
#   \paperfigure[宽]{图}{题}{标签}                 -> (1,0)
#   \appfigure[宽]{图}{题}                         -> (1,0)
#   \paperfigurepair{图A}{题A}{标A}{图B}{题B}{标B} -> (1,0), (4,3)
#   \paperfigurepairw{宽A}{图A}{题A}{标A}{宽B}{图B}{题B}{标B} -> (2,1), (6,5)
#   \paperfigurestack{图A}{题A}{标A}{图B}{题B}{标B} -> (1,0), (4,3)
MACROS = {
    "paperfigure": ((1, 0),),
    "appfigure": ((1, 0),),
    "paperfigurepair": ((1, 0), (4, 3)),
    "paperfigurepairw": ((2, 1), (6, 5)),
    "paperfigurestack": ((1, 0), (4, 3)),
}
MACRO_LABELS = {
    "paperfigure": (2,),
    "appfigure": (),
    "paperfigurepair": (2, 5),
    "paperfigurepairw": (3, 7),
    "paperfigurestack": (2, 5),
}
# 同一位置可能先有一个可选参数 [宽]；只有 paperfigure/appfigure 有。
_OPTIONAL = {"paperfigure", "appfigure"}
_LABEL_RE = re.compile(r"\\label\{([^}]+)\}")
_ZH_FIGNO_RE = re.compile(r"^\s*(?:图|附图)\s*([A-Za-z]?\d+(?:\.\d+)?)\b")
_EN_FIGNO_RE = re.compile(r"^\s*(?:Figure|Fig\.?)\s*([A-Za-z]?\d+(?:\.\d+)?)\b", re.I)


def _read_braced(text: str, i: int) -> tuple[str, int]:
    """从 text[i] 起读一个平衡花括号组，返回 (内容, 结束后的下标)。"""
    n = len(text)
    while i < n and text[i].isspace():
        i += 1
    if i >= n or text[i] != "{":
        raise ValueError(f"期望 '{{'，实际 {text[i:i+20]!r}")
    depth = 0
    j = i
    while j < n:
        ch = text[j]
        if ch == "\\":
            j += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[i + 1:j], j + 1
        j += 1
    raise ValueError("花括号未闭合")


def _read_optional(text: str, i: int) -> tuple[str, int]:
    """读一个 [..] 可选参数；没有就原样返回。"""
    n = len(text)
    k = i
    while k < n and text[k].isspace():
        k += 1
    if k >= n or text[k] != "[":
        return "", i
    depth = 0
    j = k
    while j < n:
        ch = text[j]
        if ch == "\\":
            j += 2
            continue
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                return text[k + 1:j], j + 1
        j += 1
    raise ValueError("方括号未闭合")


def _in_comment(text: str, pos: int) -> bool:
    """pos 是否落在行注释里（看同一行前面有没有未转义的 %）。"""
    line_start = text.rfind("\n", 0, pos) + 1
    prefix = text[line_start:pos]
    escaped = False
    for ch in prefix:
        if escaped:
            escaped = False
            continue
        if ch == "\\":
            escaped = True
        elif ch == "%":
            return True
    return False


def _line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


def _clean(s: str) -> str:
    return " ".join(s.split())


def scan_tex(text: str) -> list[dict]:
    out: list[dict] = []
    for macro, pairs in MACROS.items():
        # \macro 后面不能紧跟字母，避免匹配到 \paperfigurepair 的前缀。
        pattern = re.compile(r"\\" + re.escape(macro) + r"(?![A-Za-z])")
        need = max(max(cap_i, fig_i) for cap_i, fig_i in pairs) + 1
        for m in pattern.finditer(text):
            if _in_comment(text, m.start()):
                continue
            pos = m.end()
            try:
                if macro in _OPTIONAL:
                    _, pos = _read_optional(text, pos)
                args: list[str] = []
                for _ in range(need):
                    arg, pos = _read_braced(text, pos)
                    args.append(arg)
            except ValueError:
                continue
            for caption_i, figure_i in pairs:
                out.append({
                    "file": "",  # 由调用方填
                    "line": _line_of(text, m.start()),
                    "macro": macro,
                    "figure": _clean(args[figure_i]),
                    "caption": _clean(args[caption_i]),
                })
    # 同一文件里按行号稳定排序；pair 的两个题注会在同一行，保持宏内顺序。
    out.sort(key=lambda x: (x["line"], x["macro"], x["caption"]))
    return out


def _scan_labels(text: str) -> list[str]:
    labels: list[str] = []
    for m in _LABEL_RE.finditer(text):
        if not _in_comment(text, m.start()):
            lbl = _clean(m.group(1))
            if lbl:
                labels.append(lbl)
    for macro, idx_tuple in MACRO_LABELS.items():
        if not idx_tuple:
            continue
        pattern = re.compile(r"\\" + re.escape(macro) + r"(?![A-Za-z])")
        need = max(idx_tuple) + 1
        for m in pattern.finditer(text):
            if _in_comment(text, m.start()):
                continue
            pos = m.end()
            try:
                if macro in _OPTIONAL:
                    _, pos = _read_optional(text, pos)
                args: list[str] = []
                for _ in range(need):
                    arg, pos = _read_braced(text, pos)
                    args.append(arg)
            except ValueError:
                continue
            for idx in idx_tuple:
                lbl = _clean(args[idx])
                if lbl:
                    labels.append(f"fig:{lbl}" if not lbl.startswith("fig:") else lbl)
    return labels


def build(root: Path) -> dict:
    tex: list[dict] = []
    warnings: list[str] = []
    duplicates: list[dict] = []
    labels_by_scope: dict[str, dict[str, list[str]]] = {"body": {}, "appendix": {}}
    for rel_dir in ("paper/sections", "paper/blocks",
                    "paper_appendix/sections", "paper_appendix/blocks"):
        base = root / rel_dir
        if not base.is_dir():
            continue
        scope = "appendix" if rel_dir.startswith("paper_appendix/") else "body"
        for path in sorted(base.glob("*.tex")):
            try:
                body = path.read_text(encoding="utf-8")
            except (OSError, UnicodeError) as exc:
                warnings.append(f"读不了 {path}: {exc}")
                continue
            rel_file = path.relative_to(root).as_posix()
            for item in scan_tex(body):
                item["file"] = rel_file
                tex.append(item)
            for lbl in _scan_labels(body):
                labels_by_scope[scope].setdefault(lbl, []).append(rel_file)
    manifest: list[dict] = []
    mpath = root / "figures/manifest.json"
    try:
        data = json.loads(mpath.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, ValueError) as exc:
        warnings.append(f"读不了 figures/manifest.json: {exc}")
        data = {}
    figs = data.get("figures") if isinstance(data, dict) else None
    if isinstance(figs, dict):
        for name, meta in figs.items():
            if not isinstance(meta, dict):
                meta = {}
            manifest.append({
                "figure": str(name),
                "caption": _clean(str(meta.get("caption") or "")),
                "claim": _clean(str(meta.get("claim") or "")),
            })
        manifest.sort(key=lambda x: x["figure"])
    # 只报“tex 用了但 manifest 没有”和“manifest 有但 tex 没引用”的机械差异，
    # 不判断题注内容——那是审查者的活。
    tex_figs = {x["figure"] for x in tex if x["figure"]}
    man_figs = {x["figure"] for x in manifest}
    for name in sorted(tex_figs - man_figs):
        warnings.append(f"tex 引用了 {name}，但 figures/manifest.json 里没有")
    for name in sorted(man_figs - tex_figs):
        warnings.append(f"figures/manifest.json 有 {name}，但正文/附录没有图宏引用")
    figno_hits: dict[str, list[dict]] = {}
    for item in tex:
        cap = item.get("caption") or ""
        m = _ZH_FIGNO_RE.match(cap) or _EN_FIGNO_RE.match(cap)
        if m:
            num = m.group(1).upper()
            figno_hits.setdefault(num, []).append(item)
    for num, items in sorted(figno_hits.items()):
        if len(items) >= 2:
            locs = ", ".join(f"{x['file']}:{x['line']}" for x in items)
            duplicates.append({"kind": "figure_number", "key": num, "count": len(items), "locations": locs})
            warnings.append(f"显式图号重复：图 {num} 出现 {len(items)} 次（{locs}）")
    for scope, mapping in labels_by_scope.items():
        for lbl, files in sorted(mapping.items()):
            if len(files) >= 2:
                locs = ", ".join(files)
                duplicates.append({"kind": "label", "scope": scope, "key": lbl, "count": len(files), "locations": locs})
                warnings.append(f"重复 \\label（{scope}）：{lbl} 出现 {len(files)} 次（{locs}）")
    return {"tex": tex, "manifest": manifest, "duplicates": duplicates, "warnings": warnings}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="列出所有交付图题与 manifest caption")
    ap.add_argument("--root", default=".", help="仓库根（默认当前目录）")
    ap.add_argument("--pretty", action="store_true", help="缩进输出")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    try:
        data = build(root)
    except Exception as exc:  # noqa: BLE001 - CLI 要给出可读错误而不是 traceback
        print(f"caption_inventory: {exc}", file=sys.stderr)
        return 2
    json.dump(data, sys.stdout, ensure_ascii=False,
              indent=2 if args.pretty else None)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
