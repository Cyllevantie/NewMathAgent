# -*- coding: utf-8 -*-
"""Build a claim -> metric -> evidence -> figure -> verification matrix.

This is a report, not a gate: missing links stay visible instead of failing the
run.  The matrix is useful only when the contract links a metric claim to the
paper claim ids (``claim_ids``) and independent checks (``verification``);
without those links it prints "未链接" rows so the gap is obvious.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from .common import read_json

CONTRACT_REL = "reports/PROBLEM_CONTRACT.json"
CLAIMS_REL = "reports/CLAIMS.json"
MAP_REL = "reports/figure_map.json"
MANIFEST_REL = "figures/DATA_MANIFEST.json"
VALIDATION_REL = "results/validation.json"


def _optional(root: Path, rel: str) -> dict:
    path = root / rel
    if not path.is_file():
        return {}
    try:
        data = read_json(root, rel)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _text(value, limit: int = 90) -> str:
    text = " ".join(str(value or "").split())
    if len(text) > limit:
        text = text[:limit - 1] + "…"
    return text or "—"


def _cell(value) -> str:
    return _text(value).replace("|", "\\|")


def _metric_display(metrics: dict, metric_id: str) -> str:
    item = metrics.get(metric_id) if isinstance(metrics, dict) else None
    if not isinstance(item, dict):
        return "—"
    return str(item.get("display") or item.get("value") or "—")


def _evidence_text(refs) -> str:
    parts = []
    for ref in refs or []:
        if not isinstance(ref, dict):
            continue
        bundle = str(ref.get("bundle") or "")
        structure = str(ref.get("structure") or "")
        if bundle:
            parts.append(bundle + (f" ({structure})" if structure else ""))
    return "; ".join(dict.fromkeys(parts)) or "—"


def _panel_text(panels: list[dict]) -> str:
    return "; ".join(
        f"{item['figure_id']}/{item['panel_id']} ({item['atlas']})"
        for item in panels) or "—"


def _verification_text(checks: dict, ids) -> str:
    parts = []
    for check_id in ids or []:
        item = checks.get(str(check_id))
        if not isinstance(item, dict):
            parts.append(f"{check_id}: 缺失")
        else:
            parts.append(f"{check_id}: {'PASS' if item.get('passed') else 'FAIL'}")
    return "; ".join(parts) or "—"


def build(root: str | Path) -> dict:
    root = Path(root).resolve()
    contract = _optional(root, CONTRACT_REL)
    parameters = []
    for entry in contract.get("parameters") or []:
        if not isinstance(entry, dict):
            continue
        used_by = entry.get("used_by") or []
        if isinstance(used_by, str):
            used_by = [used_by]
        parameters.append({
            "id": str(entry.get("id") or "—"),
            "value": _text(entry.get("value")),
            "unit": _text(entry.get("unit")),
            "used_by": ", ".join(str(item) for item in used_by) or "—",
            "source": _text(entry.get("source")),
        })
    claims_doc = _optional(root, CLAIMS_REL)
    map_doc = _optional(root, MAP_REL)
    manifest = _optional(root, MANIFEST_REL)
    registry_rel = str(contract.get("registry") or "results/registry.json")
    registry = _optional(root, registry_rel)
    validation = _optional(root, VALIDATION_REL)

    claims = {
        str(item.get("claim_id")): item
        for item in (claims_doc.get("claims") or [])
        if isinstance(item, dict) and item.get("claim_id")
    }
    panels_by_claim: dict[str, list[dict]] = {}
    for figure in map_doc.get("figures") or []:
        if not isinstance(figure, dict):
            continue
        fid = str(figure.get("figure_id") or "")
        for panel in figure.get("panels") or []:
            if not isinstance(panel, dict):
                continue
            claim_id = str(panel.get("claim_id") or "")
            if claim_id:
                panels_by_claim.setdefault(claim_id, []).append({
                    "figure_id": fid,
                    "panel_id": str(panel.get("panel_id") or ""),
                    "atlas": str(panel.get("atlas") or ""),
                })
    metrics = registry.get("metrics") if isinstance(registry.get("metrics"), dict) else {}
    checks = {
        str(item.get("id")): item
        for item in (validation.get("checks") or [])
        if isinstance(item, dict) and item.get("id")
    }

    rows = []
    hard_issues: list[str] = []
    soft_issues: list[str] = []
    linked_claims: set[str] = set()
    linked_checks: set[str] = set()
    for index, entry in enumerate(contract.get("claims") or []):
        if not isinstance(entry, dict):
            continue
        eid = str(entry.get("id") or f"claims[{index}]")
        metric_id = str(entry.get("metric") or "")
        if metric_id not in metrics:
            hard_issues.append(f"{eid}: registry 没有指标 {metric_id or '（空）'}")
        claim_ids = entry.get("claim_ids") or []
        if isinstance(claim_ids, str):
            claim_ids = [claim_ids]
        if not claim_ids:
            hard_issues.append(f"{eid}: 未链接 CLAIMS.json claim（claim_ids 为空）")
        for claim_id in claim_ids:
            if claim_id not in claims:
                hard_issues.append(f"{eid}: claim_ids 里的 {claim_id} 不在 CLAIMS.json")
            else:
                linked_claims.add(str(claim_id))
        verification = entry.get("verification") or []
        if isinstance(verification, str):
            verification = [verification]
        if not verification:
            hard_issues.append(f"{eid}: 没有独立核验 check（verification 为空）")
        for check_id in verification:
            if str(check_id) not in checks:
                hard_issues.append(f"{eid}: verification {check_id} 不在 validation.json")
            else:
                linked_checks.add(str(check_id))
        evidence = []
        for claim_id in claim_ids:
            claim = claims.get(claim_id)
            if isinstance(claim, dict):
                evidence.extend(claim.get("evidence_refs") or [])
        panels = []
        for claim_id in claim_ids:
            panels.extend(panels_by_claim.get(str(claim_id), []))
        bound = entry.get("bound") if isinstance(entry.get("bound"), dict) else {}
        rows.append({
            "contract_id": eid,
            "metric": metric_id,
            "value": _metric_display(metrics, metric_id),
            "bound": str(bound.get("kind") or "—"),
            "claim_ids": ", ".join(str(x) for x in claim_ids) or "—",
            "evidence": _evidence_text(evidence),
            "panels": _panel_text(panels),
            "verification": _verification_text(checks, verification),
        })
        for claim_id in claim_ids:
            if claim_id in claims and not panels_by_claim.get(str(claim_id)):
                soft_issues.append(f"claim {claim_id}: 没有 figure_map 面板（可能由表或不入图的证据承载）")

    unlinked_claims = [
        {
            "claim_id": claim_id,
            "statement": _text(claim.get("statement")),
            "evidence": _evidence_text(claim.get("evidence_refs")),
            "panels": _panel_text(panels_by_claim.get(claim_id, [])),
        }
        for claim_id, claim in claims.items() if claim_id not in linked_claims
    ]
    unlinked_checks = [
        {
            "check_id": check_id,
            "status": "PASS" if check.get("passed") else "FAIL",
            "evidence": _text(check.get("evidence")),
        }
        for check_id, check in checks.items() if check_id not in linked_checks
    ]
    return {
        "rows": rows,
        "unlinked_claims": unlinked_claims,
        "unlinked_checks": unlinked_checks,
        "parameters": parameters,
        "hard_issues": hard_issues,
        "soft_issues": soft_issues,
        "issues": hard_issues + soft_issues,
        "manifest_bundles": sorted((manifest.get("figures") or {}).keys())
        if isinstance(manifest.get("figures"), dict) else [],
    }


def render_markdown(data: dict) -> str:
    lines = ["# 证据—核验矩阵", "", "## 指标—主张—证据", ""]
    lines += ["| 契约 claim | 指标 | 值 | 界类型 | 论文 claim | 证据 bundle | 图/面板 | 独立核验 |",
              "|---|---|---|---|---|---|---|---|"]
    for row in data["rows"]:
        lines.append("| " + " | ".join(_cell(row[key]) for key in (
            "contract_id", "metric", "value", "bound", "claim_ids",
            "evidence", "panels", "verification")) + " |")
    lines += ["", "## 未被契约引用的 claim", ""]
    if data["unlinked_claims"]:
        lines += ["| claim | 陈述 | 证据 bundle | 图/面板 |", "|---|---|---|---|"]
        for row in data["unlinked_claims"]:
            lines.append("| " + " | ".join(_cell(row[key]) for key in (
                "claim_id", "statement", "evidence", "panels")) + " |")
    else:
        lines.append("无。")
    lines += ["", "## 未被引用的核验", ""]
    if data["unlinked_checks"]:
        lines += ["| check | 状态 | 证据 |", "|---|---|---|"]
        for row in data["unlinked_checks"]:
            lines.append("| " + " | ".join(_cell(row[key]) for key in (
                "check_id", "status", "evidence")) + " |")
    else:
        lines.append("无。")
    lines += ["", "## 共享参数", ""]
    if data["parameters"]:
        lines += ["| 参数 | 值 | 单位 | 用于 | 来源 |", "|---|---|---|---|---|"]
        for row in data["parameters"]:
            lines.append("| " + " | ".join(_cell(row[key]) for key in (
                "id", "value", "unit", "used_by", "source")) + " |")
    else:
        lines.append("无。")
    lines += ["", "## 缺链接", ""]
    if data["hard_issues"] or data["soft_issues"]:
        lines += [f"- [hard] {_text(issue, 160)}" for issue in data["hard_issues"]]
        lines += [f"- [soft] {_text(issue, 160)}" for issue in data["soft_issues"]]
    else:
        lines.append("无。")
    return "\n".join(lines) + "\n"


def write_csv(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["contract_claim", "metric", "value", "bound_kind",
                         "paper_claim", "evidence_bundle", "figure_panel",
                         "verification"])
        for row in data["rows"]:
            writer.writerow([row[key] for key in (
                "contract_id", "metric", "value", "bound", "claim_ids",
                "evidence", "panels", "verification")])


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--out", default="reports/EVIDENCE_MATRIX.md")
    parser.add_argument("--csv", default="")
    parser.add_argument("--strict", action="store_true",
                        help="有 hard 缺口时返回非零；soft 缺口只报告")
    args = parser.parse_args(argv)
    root = Path(args.root)
    data = build(root)
    out = root / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_markdown(data), encoding="utf-8")
    if args.csv:
        write_csv(root / args.csv, data)
    print(f"evidence matrix: {out} ({len(data['rows'])} rows, "
          f"{len(data['hard_issues'])} hard gaps, "
          f"{len(data['soft_issues'])} soft gaps)")
    return 1 if args.strict and data["hard_issues"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
