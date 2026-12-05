import argparse
import json
import sys
from pathlib import Path

# 判据里全是中文。Windows 控制台默认 GBK，直接 print 会乱码；在真有问题时更糟 ——
# 调用方按 UTF-8 解就得到一串替换符，看不出到底哪一条不合规。与 lib/web/healthcheck.py 同一处置。
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

from lib.visualization.evidence import write_json

from .checks import CandidateRejected, report, require_compliant
from .core import configured_output_dir, load_manifest, package, resolve_submission_dir
from .support import build_support_archive


def main():
    parser = argparse.ArgumentParser(description="提交形状的交付包：打包 / 校验")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--output-dir", default=None,
                        help="**产物根**路径；不给则读 config/delivery.local.json（面板里设的那个），"
                             "再退到项目根下的 产物/。传空串 = 强制用默认。"
                             "提交件根是它下面的 提交作品/最新作品/（本 CLI 的操作对象）")
    sub = parser.add_subparsers(dest="action", required=True)
    pre = sub.add_parser("precheck", help="只读：按组列出早期预检问题（链条中途用）")
    pre.add_argument("--groups", default="",
                     help="manifest,items,required,checklist,figure_copy,appendix,physical3d")
    sub.add_parser("check", help="只读校验：提交件根白名单 + 清单对账")
    sub.add_parser("package", help="按清单打包出提交件")
    sub.add_parser("report", help="校验并把结果落盘 reports/DELIVERY_CHECK.json")
    sub.add_parser("smoke", help="在独立副本运行提交包声明的小算例，并记录实际结果")
    sub.add_parser("demo-probe", help="执行 ⑯ 声明的一次浏览器交互并保存实际观测")
    sub.add_parser("support", help="可选：按模板 profile 手工生成 APMCM 支撑材料压缩包")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if args.action == "demo-probe":
        from .browser_probe import record
        result = record(root, require_spec=True)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["status"] in {"PASS", "NOT_APPLICABLE"} else 1
    if args.action == "precheck":
        from .checks import precheck_groups
        groups = precheck_groups(root)
        wanted = {x.strip() for x in str(args.groups or "").split(",") if x.strip()}
        picked = {key: texts for key, texts in groups.items()
                  if not wanted or key in wanted}
        print(json.dumps(picked, ensure_ascii=False, indent=2))
        return 0 if not any(picked.values()) else 1
    if args.action == "support":
        try:
            result = build_support_archive(root)
        except ValueError as exc:
            print(json.dumps({"status": "FAIL", "issues": [str(exc)]},
                             ensure_ascii=False, indent=2))
            return 1
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    # 操作对象是**提交件根**（`<产物根>/提交作品/最新作品`），不是产物根 ——
    # 白名单判据只在那一层成立（见 core.py 顶部布局图）。产物根下还有 cache/、
    # 各阶段产物/、提交作品/ 三个目录，传产物根会一跑就 FAIL，报错还会告诉 agent
    # 把 `各阶段产物` 挪进 `其余文件/`（而这条命令就在 agent 的 recheck 里）——
    # 会把归档目录搬走。
    # 产物根默认**读面板配置**：硬编码 `<root>/产物` 会让面板一改路径、这条命令就查错
    # 目录并报假 FAIL（门禁把它交给 agent 当 recheck）。
    out_dir = configured_output_dir(root) if args.output_dir is None else args.output_dir
    out = resolve_submission_dir(root, out_dir)

    if args.action == "package":
        try:
            items = load_manifest(root)
            package(root, out, items,
                    validate_candidate=lambda candidate: require_compliant(root, candidate, items))
        except CandidateRejected as exc:
            print("候选包验收失败：")
            for issue in exc.issues:
                print("  ✗", issue)
            return 1
        except (OSError, ValueError) as exc:
            print(f"打包失败：{exc}")
            return 1
        print(f"已打包 → {out}")
        return 0


    smoke_result = None
    if args.action == "smoke":
        from .smoke import smoke
        smoke_result = smoke(out, python=sys.executable)
    result = report(root, out, smoke_result=smoke_result)
    if args.action in {"report", "smoke"}:
        write_json(root / "reports/DELIVERY_CHECK.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result["status"] != "PASS" or (args.action == "smoke" and result["smoke"]["status"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
