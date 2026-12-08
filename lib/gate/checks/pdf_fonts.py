# -*- coding: utf-8 -*-
r"""检查 PDF 里的字体是否真的嵌入了（竞赛提交的硬要求）。

为什么需要：出图与排版两头都可能引用系统字体，屏幕上没问题，换一台机器打开就成了
替身字形或方框 —— 而它只在评审那台机器上暴露。判据来自 PDF 自身：PyMuPDF 给的
ext 为 n/a 即「没嵌入」。

判据边界（诚实写死）：
  · Type3 字体按字形描边存放，ext 也常报 n/a，**不算违规**（只提示）；
  · 只查 `paper/`、`paper_appendix/`、`产物/` 下的 PDF；别处的 PDF 不是交付件。

用法：`python -m lib.gate.checks.pdf_fonts --root .`
退出码：0 = 全部嵌入；1 = 有未嵌入字体；2 = 没有可查 PDF；3 = 缺 PyMuPDF。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from ._scan import walk

DEFAULT_PATTERNS = ("paper/**/*.pdf", "paper_appendix/**/*.pdf", "产物/**/*.pdf")


def embedded_fonts(doc):
    """Return (offenders, type3) where offenders are non-embedded non-Type3 font names."""
    offenders, type3 = {}, {}
    for pno in range(doc.page_count):
        for info in doc.get_page_fonts(pno, full=True):
            xref, ext, ftype, basefont, name, *_ = (list(info) + [None] * 6)[:6]
            label = basefont or name or "?"
            if str(ftype) == "Type3":
                type3.setdefault(label, pno + 1)
                continue
            if str(ext) == "n/a":
                offenders.setdefault(label, pno + 1)
    return offenders, type3


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="PDF 字体嵌入检查")
    ap.add_argument("files", nargs="*", help="要查的 PDF（给 --root 时可省略）")
    ap.add_argument("--root", default=".", help="项目根；不给 files 时按默认扫描面找")
    args = ap.parse_args(argv)
    try:
        import pymupdf
    except ImportError:
        try:
            import fitz as pymupdf
        except ImportError:
            print("[CHECK_UNAVAILABLE] 缺 PyMuPDF：装 requirements.txt 里的 PyMuPDF 后重跑")
            return 3
    paths = ([Path(item) for item in args.files] if args.files
             else walk(args.root, DEFAULT_PATTERNS, {".pdf"}))
    if not paths:
        print("跳过：没有可查的 PDF（扫描面 paper/ paper_appendix/ 产物/）")
        return 2
    bad, checked, notes = 0, 0, []
    for path in paths:
        try:
            doc = pymupdf.open(str(path))
        except Exception as exc:                      # noqa: BLE001 —— 坏 PDF 是结论，不是崩溃
            print(f"✗ {path}：打不开（{exc.__class__.__name__}: {exc}）")
            bad += 1
            continue
        try:
            offenders, type3 = embedded_fonts(doc)
        finally:
            doc.close()
        checked += 1
        if offenders:
            bad += 1
            print(f"✗ {path}：{len(offenders)} 个字体未嵌入")
            for label, pno in sorted(offenders.items()):
                print(f"    第 {pno} 页 {label}")
        else:
            print(f"✓ {path}")
        if type3:
            notes.append(f"{path}：Type3 字体 {len(type3)} 个（按字形存放，不判违规）")
    for note in notes:
        print("  · " + note)
    if bad:
        print(f"\n{checked} 份 PDF 里 {bad} 份有未嵌入字体。修法：出图时设 pdf.fonttype=42"
              "（TrueType 嵌入），排版时不要引用未安装字体；改完重跑。")
        return 1
    print(f"\n字体嵌入检查通过（{checked} 份 PDF）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
