# -*- coding: utf-8 -*-
"""Preview one director figure at its planned size without registering it."""
from __future__ import annotations

import argparse
import io
import json
import math
import re
import sys
from pathlib import Path

RESEARCH = Path(__file__).resolve().parents[1]
PROJECT = RESEARCH.parents[1]
DPI = 110


def _read(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"{path.name}: 顶层必须是 JSON object")
    return data


def _trial_path(directory: Path, name: str) -> Path:
    path = directory / name
    if path.resolve().parent != directory:
        raise ValueError("候选路径必须在当前图的 tmp 目录内")
    return path


def _candidate_plan(spec: dict, plan: dict, path: Path) -> tuple[list[dict], dict]:
    from director import build_panel_plan, check_panel_plan

    draft = _read(path)
    if draft.keys() - {"layout", "panel_order"}:
        raise ValueError("候选只接受 layout 和 panel_order；面板与绑定沿用 spec")
    layout = draft.get("layout")
    if not isinstance(layout, dict) or not layout.get("mode"):
        raise ValueError("候选缺少 layout.mode；使用 panel_plan 的版式")
    by_id = {panel["panel_id"]: panel for panel in spec["panels"]}
    order = draft.get("panel_order", list(by_id))
    if (not isinstance(order, list) or not order
            or not all(isinstance(panel_id, str) for panel_id in order)
            or len(order) != len(by_id) or set(order) != set(by_id)):
        raise ValueError("panel_order 必须恰好包含现有的每个面板一次")
    panels = [by_id[panel_id] for panel_id in order]
    if layout["mode"] == "single" and len(panels) > 1:
        raise ValueError("single 版式仅适合单面板")
    figure = {**spec, "panels": panels, "layout": layout,
              "width_mm": plan["width_mm"], "height_mm": plan["height_mm"]}
    figure_map = {"figures": [figure]}
    try:
        candidate = build_panel_plan.build({}, figure_map)
    except (IndexError, TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"候选版式不成立：{exc}") from exc
    issues = check_panel_plan.check(figure_map, candidate)["issues"]
    if issues:
        raise ValueError("候选版式不成立：" + "；".join(issues))
    trial = candidate["figures"][0]
    for panel in trial["panels"]:
        rect = panel["rect_mm"]
        if len(rect) != 4 or not all(math.isfinite(value) for value in rect):
            raise ValueError(f"候选面板 {panel['panel_id']} 缺少有效的位置")
    return panels, trial


def _placed_scale(root: Path, width: float, height: float,
                  placed_width_mm: float | None) -> float:
    if placed_width_mm is None:
        return 1.0
    if (isinstance(placed_width_mm, bool)
            or not math.isfinite(placed_width_mm) or placed_width_mm <= 0):
        raise ValueError("置入预览宽度必须是有限正数")
    from director.page import assert_fit

    scale = placed_width_mm / width
    assert_fit(placed_width_mm, height * scale, root=root)
    return scale


def preview(root: Path, figure_id: str, *, candidate: str | None = None,
            placed_width_mm: float | None = None,
            layout_out: Path | None = None) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", figure_id):
        raise ValueError("图 ID 只能包含字母、数字、下划线和连字符")
    if candidate is not None and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", candidate):
        raise ValueError("候选名只能包含字母、数字、下划线和连字符")
    spec = _read(root / "figures" / "spec" / f"{figure_id}.json")
    plans = _read(root / "reports" / "panel_plan.json")["figures"]
    plan = next((row for row in plans if row["figure_id"] == figure_id), None)
    if plan is None or spec["figure_id"] != figure_id:
        raise ValueError("面板计划缺少这张图，请先重建 spec 和 panel_plan")

    for path in (RESEARCH, RESEARCH / "atlas", PROJECT, RESEARCH / "data-figures" / "scripts"):
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))
    from resolve_context import paper_width_issue, saved_context

    width, height = plan["width_mm"], plan["height_mm"]
    paper_context = saved_context(root)
    if paper_context.get("width_mm"):
        issue = paper_width_issue(paper_context, width, "panel_plan.width_mm")
        if issue:
            raise ValueError(issue)
    if not all(math.isfinite(value) and value > 0 for value in (width, height)):
        raise ValueError("panel_plan 的画布宽高必须为有限正数")
    scale = _placed_scale(root, width, height, placed_width_mm)
    directory = root.resolve() / "tmp" / "figures" / figure_id
    stem = "preview" if candidate is None else f"cand_{candidate}"
    output = _trial_path(directory, f"{stem}.png")

    if candidate is None:
        specs = spec["panels"]
    else:
        specs, plan = _candidate_plan(spec, plan, _trial_path(directory, f"{stem}.json"))
    placements = {row["panel_id"]: row for row in plan["panels"]}
    panels = []
    for panel in specs:
        row = placements.get(panel["panel_id"])
        if not row or row["atlas"] != panel["atlas"] or len(row["rect_mm"]) != 4:
            raise ValueError(f"面板 {panel['panel_id']} 的位置已过期，请重建 panel_plan")
        panels.append({**panel, "rect_mm": row["rect_mm"]})
    if len(panels) != len(placements):
        raise ValueError("spec 与 panel_plan 的面板集合不一致，请重新生成")

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from atlas_runtime import studio
    from director.render_figure import measure_layout_text
    from director.render_panels import render_bound

    ctx = studio.context(root)
    with studio.style(ctx, width_mm=width):
        fig = studio.canvas(ctx, width_mm=width, height_mm=height, constrained=False)
        try:
            render_bound(fig, panels, root=root, project_root=PROJECT,
                         width_mm=width, height_mm=height, ctx=ctx)
            if layout_out is not None:
                layout_text = measure_layout_text(fig)
                layout_payload = {
                    "schema_version": 1,
                    "ok": True,
                    "figure_id": figure_id,
                    "image": str(output),
                    "registered": False,
                    "width_mm": width,
                    "height_mm": height,
                    "outside_text_count": sum(1 for row in layout_text if row["outside"]),
                    "layout_text": layout_text,
                }
                layout_out.parent.mkdir(parents=True, exist_ok=True)
                layout_out.write_text(
                    json.dumps(layout_payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
            output.parent.mkdir(parents=True, exist_ok=True)
            if scale == 1.0:
                fig.savefig(output, dpi=DPI)
            else:
                # 保留原图画法，按同一检查 DPI 显示缩放后的图面。
                from PIL import Image

                image = io.BytesIO()
                fig.savefig(image, format="png", dpi=DPI * scale)
                image.seek(0)
                with Image.open(image) as placed:
                    placed.save(output, dpi=(DPI, DPI))
        finally:
            plt.close(fig)
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--figure", required=True)
    parser.add_argument("--candidate", help="读取 tmp/figures/<图ID>/cand_<候选名>.json")
    parser.add_argument("--placed-width-mm", type=float,
                        help="按预计置入宽度预览，实际排印以编译件为准")
    parser.add_argument("--layout-out", type=Path, default=None,
                        help="可选：写入文本包围盒遥测 JSON")
    args = parser.parse_args()
    try:
        print(preview(args.root, args.figure, candidate=args.candidate,
                      placed_width_mm=args.placed_width_mm,
                      layout_out=args.layout_out))
    except (OSError, KeyError, TypeError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"{args.figure} 小样失败：{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
