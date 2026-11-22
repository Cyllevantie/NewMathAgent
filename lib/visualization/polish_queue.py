"""Validate non-blocking figure polish requests without changing gate policy."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

REL = "reports/FIGURE_POLISH_QUEUE.json"


def check(root):
    """Check the queue schema and known figures; never execute its requests."""
    root = Path(root)
    path = root / REL
    if not path.is_file():
        return {"status": "NOT_APPLICABLE", "issues": [], "reason": "no_polish_queue"}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        return {"status": "FAIL", "issues": [f"{REL}: {exc}"]}
    if not isinstance(data, dict) or type(data.get("schema_version")) is not int or data.get("schema_version") != 1:
        return {"status": "FAIL", "issues": ["polish queue.schema_version 必须是 1"]}
    issues = []
    if data.get("generated_by") != "8Figure-gate":
        issues.append("polish queue.generated_by 必须是 8Figure-gate")
    figures = data.get("figures")
    if not isinstance(figures, dict):
        return {"status": "FAIL", "issues": issues + ["polish queue.figures 必须是对象"]}
    known = set()
    for rel in ("reports/figure_map.json", "figures/manifest.json"):
        try:
            inventory = json.loads((root / rel).read_text(encoding="utf-8-sig"))
            if not isinstance(inventory, dict):
                continue
            rows = inventory.get("figures", {})
            if not isinstance(rows, (dict, list)):
                continue
            known.update(rows if isinstance(rows, dict) else
                         [r.get("figure_id") for r in rows if isinstance(r, dict)])
        except (OSError, ValueError, TypeError):
            pass
    seen = set()
    for fid, requests in figures.items():
        if not isinstance(fid, str) or not fid or (known and fid not in known):
            issues.append(f"polish queue 图标识未知：{fid}")
        if not isinstance(requests, list):
            issues.append(f"polish queue {fid} 必须是请求数组")
            continue
        for item in requests:
            if not isinstance(item, dict):
                issues.append(f"polish queue {fid} 请求必须是对象")
                continue
            ident = item.get("id")
            if not isinstance(ident, str) or not ident.strip() or ident in seen:
                issues.append(f"polish queue {fid} 缺少唯一 id")
            else:
                seen.add(ident)
            if (item.get("category") != "diagram" or not isinstance(item.get("severity"), str)
                    or item["severity"] not in {"soft", "info"}):
                issues.append(f"polish queue {fid} 只接收 diagram 的 soft/info 优化")
            for field in ("evidence", "fix", "recheck"):
                if not isinstance(item.get(field), str) or not item[field].strip():
                    issues.append(f"polish queue {fid}/{ident} 缺 {field}")
    status = "FAIL" if issues else ("UNVERIFIED" if figures and not known else "PASS")
    return {"status": status, "issues": issues,
            "counts": {"figures": len(figures), "requests": len(seen)},
            "reason": ("figure_inventory_missing; " if figures and not known else "")
                      + "schema_only; does_not_schedule_or_execute_polish"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    result = check(args.root)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result["status"] == "FAIL")


if __name__ == "__main__":
    raise SystemExit(main())
