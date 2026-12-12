import argparse
import json
import sys
from pathlib import Path
from .checks import bind_map, inspect, render_pdf_pages
from lib.visualization.evidence import write_json

# Windows 默认 GBK 控制台下，`check` 的 JSON 含「①」这类字符会在 print 时抛
# UnicodeEncodeError —— 恰好把“检查结果”变成一行 traceback。与 healthcheck /
# check_skeleton 用同一条兜底：只在 stdout 可重配时切 UTF-8。
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def main():
    parser = argparse.ArgumentParser(description="Page-budget and formula-presentation preflight")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("check", help="Read-only; suitable for final verification")
    sub.add_parser("prepare", help="Bind the compiled PDF to the active contest page policy")
    sub.add_parser("report", help="Writing stage: save reports/PUBLICATION_CHECK.json")
    mapping = sub.add_parser("map", help="Bind explicitly checked physical page ranges to current PDF")
    mapping.add_argument("spec", type=Path)
    render = sub.add_parser("render-pages", help="Render PDF pages to PNG via PyMuPDF")
    render.add_argument("pdf", type=Path)
    render.add_argument("out_dir", type=Path, nargs="?", default=Path("_tmp/pdf-pages"))
    render.add_argument("--dpi", type=int, default=160)
    render.add_argument("--prefix", type=str, default="page")
    render.add_argument("--pages", type=str, default=None, help="1-based page spec, e.g. 1,3-5")
    args = parser.parse_args()
    if args.action == "prepare":
        from .prepare import prepare
        try:
            prepare(args.root)
        except ValueError as exc:
            print(str(exc))
            return 1
        return 0
    if args.action == "map":
        bind_map(args.root, args.spec)
        return 0
    if args.action == "render-pages":
        pdf_path = args.pdf if args.pdf.is_absolute() else (args.root / args.pdf)
        out_dir = args.out_dir if args.out_dir.is_absolute() else (args.root / args.out_dir)
        info = render_pdf_pages(
            pdf_path,
            out_dir,
            dpi=args.dpi,
            prefix=args.prefix,
            pages=args.pages,
        )
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return 0
    result = inspect(args.root)
    if args.action == "report":
        write_json(args.root / "reports/PUBLICATION_CHECK.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result["status"] != "PASS"


if __name__ == "__main__":
    raise SystemExit(main())
