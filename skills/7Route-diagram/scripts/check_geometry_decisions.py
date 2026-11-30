#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Validate geometry decisions, declared complementary views and artifacts."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DECISION_REPORT = "reports/DRAWIO_REPORT.md"
FIGURE_PLAN = "reports/FIGURE_PLAN.md"
MANIFEST = "figures/manifest.json"
QA_REPORT = "reports/FIG_GEOMETRY_3D_QA.json"
MODEL_REPORT = "reports/ANALYSIS_MODELING_REPORT.md"

REQUIRED = ("id", "类型", "模型", "问题", "视图", "回答什么",
            "与谁互补", "不画会怎样", "比例", "claim", "决策")
GEOMETRY_PREFIXES = ("fig_geometry", "fig_model")
DECISION_HEADING = re.compile(r"^#{1,6}\s*几何(?:/机理)?图决策(?:\s|[（(]|$)")


def _issue(code: str, where: str, message: str, **extra) -> dict:
    out = {"code": code, "where": where, "message": message}
    out.update({k: v for k, v in extra.items() if v is not None})
    return out


def _split_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _read_table(root: Path) -> tuple[list[dict], str]:
    """Read the decision table without consuming subsequent report tables."""
    path = root / DECISION_REPORT
    if not path.is_file():
        return [], ""
    text = path.read_text(encoding="utf-8-sig")
    rows: list[dict] = []
    header: list[str] | None = None
    lines = text.splitlines()
    start = next((index for index, raw in enumerate(lines)
                  if DECISION_HEADING.match(raw.strip())), None)
    if start is not None:
        lines = lines[start + 1:]
    for raw in lines:
        line = raw.strip()
        if start is not None and re.match(r"^#{1,6}\s+", line):
            break
        if not line.startswith("|"):
            if header is not None:
                break
            continue
        cells = _split_row(line)
        if header is None:
            if "id" in cells and "决策" in cells:
                header = cells
            continue
        if all(set(cell) <= set("-: ") for cell in cells):
            continue
        if header and len(cells) < len(header):
            cells += [""] * (len(header) - len(cells))
        rows.append(dict(zip(header or [], cells)))
    return rows, text


def _read_chains(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for match in re.finditer(r"^chain\s+([A-Za-z0-9_\-]+)\s*:\s*(.+)$",
                             text, re.MULTILINE):
        out[match.group(1)] = match.group(2).strip()
    return out


def _read_plan(root: Path) -> dict[str, dict]:
    path = root / FIGURE_PLAN
    if not path.is_file():
        return {}
    rows: dict[str, dict] = {}
    header: list[str] | None = None
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            continue
        cells = _split_row(line)
        if header is None:
            if "id" in cells and "放置" in cells:
                header = cells
            continue
        if all(set(cell) <= set("-: ") for cell in cells):
            continue
        if len(cells) < len(header or []):
            cells += [""] * (len(header or []) - len(cells))
        if cells and cells[0]:
            rows[cells[0]] = dict(zip(header or [], cells))
    return rows


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _decision(row: dict) -> tuple[str, str]:
    raw = str(row.get("决策") or "").strip()
    if raw == "draw" or raw.startswith("draw:"):
        return "draw", ""
    if raw.startswith("merge:"):
        return "merge", raw.split(":", 1)[1].strip()
    if raw.startswith("skip:"):
        return "skip", raw.split(":", 1)[1].strip()
    return "unknown", raw


def _normalise(text: str) -> str:
    return re.sub(r"[\s，。；、：:,.!?！？（）()]+", "", str(text or ""))


def _is_geometry(fid: str) -> bool:
    return str(fid).startswith(GEOMETRY_PREFIXES)


def _qa_part(fid: str) -> str:
    for prefix in GEOMETRY_PREFIXES:
        if str(fid).startswith(prefix + "_"):
            return str(fid)[len(prefix) + 1:]
    return str(fid).rsplit("_", 1)[-1]


def _model_requests(root: Path) -> list[str]:
    """Collect explicit geometry/method figure requests from the model report."""
    path = root / MODEL_REPORT
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8-sig")
    return [line.strip() for line in text.splitlines()
            if re.search(r"图[：:]", line)
            and re.search(r"示意|概念图|映射|控制体|网格|几何|截面|剖面", line)]


def _has_geometry_outputs(root: Path) -> bool:
    """Use declared figures and artifacts to determine whether a table is needed."""
    figures = _read_json(root / MANIFEST).get("figures") or {}
    if isinstance(figures, dict):
        for fid, entry in figures.items():
            if _is_geometry(str(fid)):
                return True
            if isinstance(entry, dict) and any(
                    str(entry.get(key) or "").lower() in
                    {"geometry", "mechanism", "physical3d"}
                    for key in ("type", "kind", "figure_type")):
                return True
    folder = root / "figures"
    if folder.is_dir() and any(
            _is_geometry(path.stem) and path.suffix.lower() in {".pdf", ".png", ".svg"}
            for path in folder.iterdir() if path.is_file()):
        return True
    paths = list((folder / "spec").glob("*.json"))
    paths.append(root / "reports" / "figure_map.json")
    for path in paths:
        doc = _read_json(path)
        entries = doc.get("figures") if "figures" in doc else [doc]
        for figure in entries if isinstance(entries, list) else []:
            if not isinstance(figure, dict):
                continue
            for panel in figure.get("panels") or []:
                if not isinstance(panel, dict):
                    continue
                synth = panel.get("synth")
                ir = synth.get("ir") if isinstance(synth, dict) else {}
                mark = ir.get("mark") if isinstance(ir, dict) else {}
                if (panel.get("atlas") == "custom:scene"
                        or panel.get("role") == "mechanism"
                        or isinstance(mark, dict) and mark.get("type") == "schematic"):
                    return True
    return False


def _requires_complement(row: dict, pattern: str, *, ambiguity: bool = False) -> bool:
    """Honor positive complementary-view declarations, including scoped negation."""
    text = str(row.get("与谁互补") or "")
    if ambiguity:
        text += "；" + str(row.get("不画会怎样") or "")
    for clause in re.split(r"[，,；;。]", text):
        if re.search(r"无需|无须|不需要|不必|不依赖|不要求|无关|不配对|不互补|无歧义", clause):
            continue
        if (re.search(pattern, clause)
                and re.search(r"与|配对|互补|配合|结合|搭配|需要|补充", clause)):
            return True
        if ambiguity and re.search(r"(?:投影|空间|遮挡)(?:存在|有)歧义", clause):
            return True
    return False


def check(root: str | Path) -> dict:
    root = Path(root)
    issues: list[dict] = []
    advisories: list[dict] = []
    counts: dict = {"rows": 0, "figures": 0, "draw": 0, "merge": 0, "skip": 0}

    rows, text = _read_table(root)
    requests = _model_requests(root)
    if not rows:
        required = (requests or _has_geometry_outputs(root)
                    or any(DECISION_HEADING.match(line.strip())
                           for line in text.splitlines()))
        if not required:
            advisories.append(_issue(
                "geometry_table_absent", DECISION_REPORT,
                "没有几何/机理图决策表；本题没有几何图时可以不写.",
            ))
            return {"checker": "geometry_decisions", "issues": issues,
                    "advisories": advisories, "counts": counts,
                    "issue_count": 0, "ok": True}
        issues.append(_issue(
            "geometry_table_missing", DECISION_REPORT,
            "有几何/机理任务、产物或决策标题，但没有决策表；补齐实际视图与取舍.",
        ))
        return {"checker": "geometry_decisions", "issues": issues,
                "advisories": advisories, "counts": counts,
                "issue_count": len(issues), "ok": False}

    plan = _read_plan(root)
    manifest = (_read_json(root / MANIFEST).get("figures") or {})
    qa = _read_json(root / QA_REPORT)
    qa_parts = qa.get("parts") or {}
    chains = _read_chains(text)

    groups: dict[str, list[dict]] = {}
    for row in rows:
        where = f"{DECISION_REPORT} / {row.get('id', '?')} / {row.get('视图', '?')}"
        for key in REQUIRED:
            if not str(row.get(key) or "").strip():
                issues.append(_issue(
                    "geometry_field_missing", where,
                    f"`{key}` 为空；决策表必须写清回答什么、和谁互补、不画会怎样.",
                ))
        fid = str(row.get("id") or "").strip()
        if fid:
            groups.setdefault(fid, []).append(row)
        counts["rows"] += 1

    counts["figures"] = len(groups)

    for fid, group in groups.items():
        where = f"{DECISION_REPORT} / {fid}"
        chain = chains.get(fid, "")
        drawn = [row for row in group if _decision(row)[0] == "draw"]
        if len(drawn) > 1 and not chain:
            issues.append(_issue(
                "geometry_chain_missing", where,
                "多视图图没有 `chain`；必须写一句“整体→截面→…”说明为什么这些视图在一起.",
            ))
        answered: dict[str, str] = {}
        for row in group:
            answer = _normalise(str(row.get("回答什么") or ""))
            if answer and _decision(row)[0] == "draw":
                if answer in answered:
                    issues.append(_issue(
                        "geometry_duplicate_answer", f"{where} / {row.get('视图', '?')}",
                        f"与 {answered[answer]!r} 回答同一个问题；删掉一个或合并视图.",
                    ))
                answered[answer] = str(row.get("视图") or "?")
            decision, target = _decision(row)
            view = str(row.get("视图") or "?")
            if decision == "draw":
                counts["draw"] += 1
                if fid not in plan:
                    issues.append(_issue(
                        "geometry_draw_not_in_plan", f"{where} / {view}",
                        f"draw 的图 {fid!r} 不在 FIGURE_PLAN.md；先登记再做图.",
                    ))
                if _is_geometry(fid):
                    entry = manifest.get(fid) or {}
                    if not entry:
                        issues.append(_issue(
                            "geometry_manifest_missing", f"{where} / {view}",
                            f"{fid!r} 没有登记到 figures/manifest.json.",
                        ))
                    else:
                        artifacts = entry.get("artifacts") or []
                        missing = [p for p in artifacts
                                   if not (root / str(p)).is_file()]
                        if not artifacts:
                            issues.append(_issue(
                                "geometry_artifacts_missing", f"{where} / {view}",
                                f"{fid!r} 的 manifest 没写 artifacts.",
                            ))
                        elif missing:
                            issues.append(_issue(
                                "geometry_artifact_file_missing", f"{where} / {view}",
                                f"{fid!r} 登记的产物不存在：{'、'.join(map(str, missing[:3]))}.",
                            ))
                        part = qa_parts.get(_qa_part(fid)) or {}
                        report = part.get("report") if isinstance(part, dict) else None
                        if not isinstance(report, dict) or not report.get("ok"):
                            issues.append(_issue(
                                "geometry_qa_missing", f"{where} / {view}",
                                f"{fid!r} 缺少通过 qa_physical3d 的 QA 记录（{QA_REPORT}）.",
                            ))
            elif decision == "merge":
                counts["merge"] += 1
                if not target:
                    issues.append(_issue(
                        "geometry_merge_target_missing", f"{where} / {view}",
                        "merge 必须写 `merge:<figure_id>`.",
                    ))
                else:
                    target_row = plan.get(target)
                    if not target_row:
                        issues.append(_issue(
                            "geometry_merge_target_unknown", f"{where} / {view}",
                            f"merge 目标 {target!r} 不在 FIGURE_PLAN.md.",
                        ))
                    elif str(target_row.get("放置") or "").strip() != "body":
                        issues.append(_issue(
                            "geometry_merge_target_not_body", f"{where} / {view}",
                            f"merge 目标 {target!r} 不在正文；几何图不能只落附录.",
                        ))
            elif decision == "skip":
                counts["skip"] += 1
                if len(target) < 8:
                    issues.append(_issue(
                        "geometry_skip_reason_short", f"{where} / {view}",
                        "skip 必须写清不画的代价（至少 8 个字），不能只写“不画”.",
                    ))
            else:
                issues.append(_issue(
                    "geometry_decision_invalid", f"{where} / {view}",
                    f"决策 {row.get('决策')!r} 不是 draw / merge:<id> / skip:<reason>.",
                ))

        geometry_drawn = [row for row in drawn
                          if str(row.get("类型") or "").lower() == "geometry"
                          or "几何" in str(row.get("类型") or "")]
        views = " ".join(str(row.get("视图") or "") for row in geometry_drawn)
        has_overall = bool(re.search(r"3[dD]|三维|整体", views))
        has_section = ("截面" in views) or ("剖面" in views)
        needs_section = any(_requires_complement(row, r"截面|剖面", ambiguity=True)
                            for row in geometry_drawn)
        needs_overall = any(_requires_complement(row, r"3[dD]|三维|整体")
                            for row in geometry_drawn)
        if has_overall and needs_section and not has_section:
            issues.append(_issue(
                "geometry_view_incomplete", where,
                "声明整体视图需要截面/剖面互补，但没有实际绘制相应视图.",
            ))
        if has_section and needs_overall and not has_overall:
            issues.append(_issue(
                "geometry_view_incomplete", where,
                "声明截面/剖面需要整体视图定位，但没有实际绘制相应视图.",
            ))

    # A model may legitimately need several geometry figures (overall view,
    # local boundary, parameterisation); only answer the same question twice.
    geometry_by_model: dict[str, dict[str, set[str]]] = {}
    for fid, group in groups.items():
        for row in group:
            if str(row.get("类型") or "").strip() != "geometry":
                continue
            decision, _ = _decision(row)
            answer = _normalise(str(row.get("回答什么") or ""))
            model = str(row.get("模型") or "").strip()
            if decision == "draw" and model and answer:
                geometry_by_model.setdefault(model, {}).setdefault(fid, set()).add(answer)
    for model, by_figure in geometry_by_model.items():
        if len(by_figure) <= 1:
            continue
        owners: dict[str, str] = {}
        for fid, answers in sorted(by_figure.items()):
            for answer in sorted(answers):
                owner = owners.get(answer)
                if owner and owner != fid:
                    issues.append(_issue(
                        "geometry_model_duplicate", DECISION_REPORT,
                        f"模型 {model!r} 的 {owner!r} 与 {fid!r} 回答同一个问题："
                        f"{answer[:48]!r}；同模型可以多张，但同一个问题只画一张.",
                    ))
                else:
                    owners[answer] = fid

    if requests:
        haystack = text + " " + " ".join(chains.values())
        for line in requests:
            keys = [key for key in ("映射", "材料坐标", "控制体", "网格")
                    if key in line]
            if keys and not any(key in haystack for key in keys):
                issues.append(_issue(
                    "geometry_report_request_unmapped", MODEL_REPORT,
                    f"建模报告的图请求没有对应决策：{line[:80]}",
                ))

    return {
        "checker": "geometry_decisions",
        "issues": issues,
        "advisories": advisories,
        "counts": counts,
        "issue_count": len(issues),
        "ok": not issues,
    }


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)
    result = check(Path(args.root))
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    if not args.json:
        print(f"几何决策检查：{'PASS' if result['ok'] else 'FAIL'}")
        for item in result["issues"]:
            print(f"  FAIL {item['where']}: {item['message']}")
    else:
        print(text)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
