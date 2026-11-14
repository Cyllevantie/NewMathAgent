# -*- coding: utf-8 -*-
"""Build grammar/layouts.json: panel-count based stitch layouts.

Rect format: [x, y, w, h], normalized to the content box, origin top-left.
Gaps are already included in the rects; slots never overlap.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "grammar" / "layouts.json"
GAP = 0.04


def _r(value: float) -> float:
    return round(value, 4)


def _columns(n: int, gap: float = GAP) -> list[list[float]]:
    width = (1 - gap * (n - 1)) / n
    return [[_r(i * (width + gap)), 0.0, _r(width), 1.0] for i in range(n)]


def _rows(n: int, gap: float = GAP) -> list[list[float]]:
    height = (1 - gap * (n - 1)) / n
    return [[0.0, _r(i * (height + gap)), 1.0, _r(height)] for i in range(n)]


def _grid(rows: int, cols: int, gap: float = GAP) -> list[list[float]]:
    width = (1 - gap * (cols - 1)) / cols
    height = (1 - gap * (rows - 1)) / rows
    return [
        [_r(c * (width + gap)), _r(r * (height + gap)), _r(width), _r(height)]
        for r in range(rows)
        for c in range(cols)
    ]


def _split_h(left_frac: float, gap: float = GAP) -> list[list[float]]:
    left_w = left_frac - gap / 2
    right_x = left_frac + gap / 2
    return [[0.0, 0.0, _r(left_w), 1.0],
            [_r(right_x), 0.0, _r(1 - right_x), 1.0]]


def _split_v(top_frac: float, gap: float = GAP) -> list[list[float]]:
    top_h = top_frac - gap / 2
    bottom_y = top_frac + gap / 2
    return [[0.0, 0.0, 1.0, _r(top_h)],
            [0.0, _r(bottom_y), 1.0, _r(1 - bottom_y)]]


def _left_solo_stack(solo_frac: float, n: int, gap: float = GAP) -> list[list[float]]:
    solo_w = solo_frac - gap / 2
    stack_x = solo_frac + gap / 2
    stack_w = 1 - stack_x
    height = (1 - gap * (n - 1)) / n
    slots = [[0.0, 0.0, _r(solo_w), 1.0]]
    slots += [[_r(stack_x), _r(i * (height + gap)), _r(stack_w), _r(height)]
              for i in range(n)]
    return slots


def _right_solo_stack(solo_frac: float, n: int, gap: float = GAP) -> list[list[float]]:
    solo_w = solo_frac - gap / 2
    solo_x = 1 - solo_w
    stack_w = solo_x - gap
    height = (1 - gap * (n - 1)) / n
    slots = [[0.0, _r(i * (height + gap)), _r(stack_w), _r(height)]
             for i in range(n)]
    slots.append([_r(solo_x), 0.0, _r(solo_w), 1.0])
    return slots


def _top_band_stack(top_frac: float, n: int, gap: float = GAP) -> list[list[float]]:
    band_h = top_frac - gap / 2
    bottom_y = top_frac + gap / 2
    bottom_h = 1 - bottom_y
    width = (1 - gap * (n - 1)) / n
    slots = [[0.0, 0.0, 1.0, _r(band_h)]]
    slots += [[_r(i * (width + gap)), _r(bottom_y), _r(width), _r(bottom_h)]
              for i in range(n)]
    return slots


def _bottom_band_stack(bottom_frac: float, n: int, gap: float = GAP) -> list[list[float]]:
    band_h = bottom_frac - gap / 2
    top_h = 1 - bottom_frac - gap / 2
    width = (1 - gap * (n - 1)) / n
    slots = [[_r(i * (width + gap)), 0.0, _r(width), _r(top_h)]
             for i in range(n)]
    slots.append([0.0, _r(1 - band_h), 1.0, _r(band_h)])
    return slots


def _slot(slot_id: str, rect: list[float], kind: str,
          weights: list[str], size_class: str = "compact") -> dict:
    return {
        "id": slot_id,
        "rect": rect,
        "kind": kind,
        "weights": weights,
        "size_class": size_class,
    }


ALL = ["heavy", "medium", "light"]
LM = ["light", "medium"]
L = ["light"]


def _layout(layout_id: str, label: str, panel_count: int, orientation: str,
            slots: list[dict], max_heavy: int, equal_weight: bool,
            requires: list[str], notes: list[str],
            canvas: dict | None = None,
            band_min_aspect: float | None = None) -> dict:
    return {
        "id": layout_id,
        "label": label,
        "panel_count": panel_count,
        "orientation": orientation,
        "canvas_mm": canvas or {"width": 160, "height": 120},
        "slots": slots,
        "constraints": {
            "max_heavy": max_heavy,
            "equal_weight": equal_weight,
            "requires": requires,
            "band_min_aspect": band_min_aspect,
            "notes": notes,
        },
    }


def build() -> dict:
    layouts = [
        _layout(
            "S2_h", "左右 2 拼（等宽）", 2, "horizontal",
            [_slot("left", _split_h(0.5)[0], "equal", LM, "standard"),
             _slot("right", _split_h(0.5)[1], "equal", LM, "standard")],
            0, True, [],
            ["两张都轻/中；有重图改用 S2_h_hero", "左右并排对 aspect 最宽容"],
            canvas={"width": 160, "height": 90},
        ),
        _layout(
            "S2_h_hero", "左主右辅 2 拼", 2, "horizontal",
            [_slot("left", _split_h(0.62)[0], "hero", ALL, "standard"),
             _slot("right", _split_h(0.62)[1], "support", LM, "standard")],
            1, False, [],
            ["左图 60%，右图 36%；重图只放左槽", "镜像用 S2_h_hero_right"],
            canvas={"width": 160, "height": 90},
        ),
        _layout(
            "S2_h_hero_right", "左辅右主 2 拼", 2, "horizontal",
            [_slot("left", _split_h(0.38)[0], "support", LM, "standard"),
             _slot("right", _split_h(0.38)[1], "hero", ALL, "standard")],
            1, False, [],
            ["左图 36%，右图 60%；重图只放右槽"],
            canvas={"width": 160, "height": 90},
        ),
        _layout(
            "S2_v", "上下 2 拼（等宽）", 2, "vertical",
            [_slot("top", _split_v(0.5)[0], "equal", LM, "standard"),
             _slot("bottom", _split_v(0.5)[1], "equal", LM, "standard")],
            0, True, ["all_flat"],
            ["只允许两张都 flat；两个 square/tall 上下拼会被压扁",
             "一扁一方的组合改用 S2_band_top / S2_band_bottom 或左右"],
        ),
        _layout(
            "S2_band_top", "上横带 + 下主图", 2, "vertical",
            [_slot("band", _top_band_stack(0.34, 1)[0], "band", LM, "standard"),
             _slot("main", _top_band_stack(0.34, 1)[1], "hero", ALL, "standard")],
            1, False, ["band_flat"],
            ["上带 32%，下主图 64%；上带必须是 flat（宽高比 ≥1.8）",
             "适合 D90/D93 这类横条 + 一张主图；D53 可放但会留白，优先 S2_v"],
            band_min_aspect=1.8,
        ),
        _layout(
            "S2_band_bottom", "上主图 + 下横带", 2, "vertical",
            [_slot("main", _bottom_band_stack(0.34, 1)[0], "hero", ALL, "standard"),
             _slot("band", _bottom_band_stack(0.34, 1)[1], "band", LM, "standard")],
            1, False, ["band_flat"],
            ["下带 32%，上主图 64%；下带必须是 flat（宽高比 ≥1.8）",
             "适合主图 + 很扁的残差/说明条带；D53 可放但会留白"],
            band_min_aspect=1.8,
        ),
        _layout(
            "S3_1p2", "左 1 + 右 2", 3, "horizontal",
            [_slot("left", _left_solo_stack(0.58, 2)[0], "solo", ALL, "standard"),
             _slot("right_top", _left_solo_stack(0.58, 2)[1], "stack", LM, "compact"),
             _slot("right_bottom", _left_solo_stack(0.58, 2)[2], "stack", LM, "compact")],
            1, False, [],
            ["重图/带颜色/3D 单独放左槽", "右两格只放轻/中图"],
        ),
        _layout(
            "S3_2p1", "左 2 + 右 1", 3, "horizontal",
            [_slot("left_top", _right_solo_stack(0.58, 2)[0], "stack", LM, "compact"),
             _slot("left_bottom", _right_solo_stack(0.58, 2)[1], "stack", LM, "compact"),
             _slot("right", _right_solo_stack(0.58, 2)[2], "solo", ALL, "standard")],
            1, False, [],
            ["重图/带颜色/3D 单独放右槽", "左两格只放轻/中图"],
        ),
        _layout(
            "S3_1over2", "上 1 + 下 2", 3, "vertical",
            [_slot("top", _top_band_stack(0.34, 2)[0], "band", LM, "standard"),
             _slot("bottom_left", _top_band_stack(0.34, 2)[1], "grid", LM, "compact"),
             _slot("bottom_right", _top_band_stack(0.34, 2)[2], "grid", LM, "compact")],
            0, False, ["band_flat"],
            ["上带 32%，下两格 64%；上带必须是 flat（宽高比 ≥1.8）",
             "上带放 D90/D93 这类横条；D53 可放但会留白，先看覆盖率"],
            band_min_aspect=1.8,
        ),
        _layout(
            "S3_2over1", "上 2 + 下 1", 3, "vertical",
            [_slot("top_left", _bottom_band_stack(0.34, 2)[0], "grid", LM, "compact"),
             _slot("top_right", _bottom_band_stack(0.34, 2)[1], "grid", LM, "compact"),
             _slot("bottom", _bottom_band_stack(0.34, 2)[2], "band", LM, "standard")],
            0, False, ["band_flat"],
            ["下带 32%，上两格 64%；下带必须是 flat（宽高比 ≥1.8）",
             "上两格不要放重图；D53 可放但会留白"],
            band_min_aspect=1.8,
        ),
        _layout(
            "S3_h3", "1×3 等分", 3, "horizontal",
            [_slot("left", _columns(3)[0], "column", LM, "compact"),
             _slot("middle", _columns(3)[1], "column", LM, "compact"),
             _slot("right", _columns(3)[2], "column", LM, "compact")],
            0, True, [],
            ["三张等权；每格约 49 mm 宽", "flat 图不要放 1×3，改用 S3_v3 或 S3_1over2"],
            canvas={"width": 160, "height": 70},
        ),
        _layout(
            "S3_v3", "3 行等分", 3, "vertical",
            [_slot("top", _rows(3)[0], "row", L, "compact"),
             _slot("middle", _rows(3)[1], "row", L, "compact"),
             _slot("bottom", _rows(3)[2], "row", L, "compact")],
            0, True, ["all_flat"],
            ["三张扁平图纵向排；每行约 37 mm 高", "适合横向条形/时间条/说明条"],
        ),
        _layout(
            "S4_grid", "2×2 四宫格", 4, "grid",
            [_slot("top_left", _grid(2, 2)[0], "grid", LM, "compact"),
             _slot("top_right", _grid(2, 2)[1], "grid", LM, "compact"),
             _slot("bottom_left", _grid(2, 2)[2], "grid", LM, "compact"),
             _slot("bottom_right", _grid(2, 2)[3], "grid", LM, "compact")],
            0, True, [],
            ["四张都轻/中；禁止 heavy（场图/热力图/3D/密集网络）",
             "四格同等重要时才用；有 hero 改 3 拼"],
        ),
        _layout(
            "S4_stack", "4 行等分", 4, "vertical",
            [_slot("row1", _rows(4)[0], "row", L, "compact"),
             _slot("row2", _rows(4)[1], "row", L, "compact"),
             _slot("row3", _rows(4)[2], "row", L, "compact"),
             _slot("row4", _rows(4)[3], "row", L, "compact")],
            0, True, ["all_flat"],
            ["四张扁平图纵向排；每行约 26 mm 高", "适合龙卷风/条形/残差条等扁图"],
        ),
        _layout(
            "S4_1p3", "左 1 + 右 3", 4, "horizontal",
            [_slot("left", _left_solo_stack(0.58, 3)[0], "solo", LM, "standard"),
             _slot("right_top", _left_solo_stack(0.58, 3)[1], "stack", L, "compact"),
             _slot("right_middle", _left_solo_stack(0.58, 3)[2], "stack", L, "compact"),
             _slot("right_bottom", _left_solo_stack(0.58, 3)[3], "stack", L, "compact")],
            0, False, [],
            ["左图 56%，右侧三格各约 37 mm 高", "只允许轻/中图；右侧只放轻图"],
        ),
        _layout(
            "S5_3over2", "上 3 下 2", 5, "grid",
            [_slot("top1", [0.0, 0.0, _r((1 - 2 * GAP) / 3), _r(0.32)], "row", L, "compact"),
             _slot("top2", [_r((1 - 2 * GAP) / 3 + GAP), 0.0,
                            _r((1 - 2 * GAP) / 3), _r(0.32)], "row", L, "compact"),
             _slot("top3", [_r(2 * ((1 - 2 * GAP) / 3 + GAP)), 0.0,
                            _r((1 - 2 * GAP) / 3), _r(0.32)], "row", L, "compact"),
             _slot("bottom1", [0.0, _r(0.36), _r((1 - GAP) / 2), _r(0.60)], "row", L, "compact"),
             _slot("bottom2", [_r((1 - GAP) / 2 + GAP), _r(0.36),
                              _r((1 - GAP) / 2), _r(0.60)], "row", L, "compact")],
            0, True, [],
            ["5 拼只在 4 拼放不下时用；只收轻图", "上 3 下 2；画布 160×110"],
            canvas={"width": 160, "height": 110},
        ),
        _layout(
            "S5_2over3", "上 2 下 3", 5, "grid",
            [_slot("top1", [0.0, 0.0, _r((1 - GAP) / 2), _r(0.36)], "row", L, "compact"),
             _slot("top2", [_r((1 - GAP) / 2 + GAP), 0.0,
                            _r((1 - GAP) / 2), _r(0.36)], "row", L, "compact"),
             _slot("bottom1", [0.0, _r(0.40), _r((1 - 2 * GAP) / 3), _r(0.60)], "row", L, "compact"),
             _slot("bottom2", [_r((1 - 2 * GAP) / 3 + GAP), _r(0.40),
                              _r((1 - 2 * GAP) / 3), _r(0.60)], "row", L, "compact"),
             _slot("bottom3", [_r(2 * ((1 - 2 * GAP) / 3 + GAP)), _r(0.40),
                              _r((1 - 2 * GAP) / 3), _r(0.60)], "row", L, "compact")],
            0, True, [],
            ["5 拼只在 4 拼放不下时用；只收轻图", "上 2 下 3；画布 160×110"],
            canvas={"width": 160, "height": 110},
        ),
        _layout(
            "S6_grid_3x2", "3 列 × 2 行", 6, "grid",
            [_slot("top1", _grid(2, 3)[0], "grid", L, "compact"),
             _slot("top2", _grid(2, 3)[1], "grid", L, "compact"),
             _slot("top3", _grid(2, 3)[2], "grid", L, "compact"),
             _slot("bottom1", _grid(2, 3)[3], "grid", L, "compact"),
             _slot("bottom2", _grid(2, 3)[4], "grid", L, "compact"),
             _slot("bottom3", _grid(2, 3)[5], "grid", L, "compact")],
            0, True, [],
            ["6 拼只在 5 拼仍放不下时用；只收轻图",
             "上下行同列同视角；画布 160×100；每格约 49×46 mm"],
            canvas={"width": 160, "height": 100},
        ),
    ]
    return {
        "schema_version": 1,
        "notes": [
            "rect = [x, y, w, h]，归一化到 content box，原点左上；rect 已包含槽间空隙，互不重叠。",
            "size_class: standard / compact；compact 用于 2×2、1×3、4 行等密集版式。",
            "max_heavy=0 表示该版式禁止任何 heavy 图；max_heavy=1 表示最多一张。",
            "每个 layout 的 canvas_mm 可覆盖顶层默认；S2_h 用 160×90，S3_h3 用 160×70。",
            "requires: all_flat = 所有面板 aspect 必须 flat；band_flat = band 槽的面板必须 flat。",
            "custom 版式不在此文件里；在 composition plan 里写 layout: custom，并手工过同样的尺寸/重量规则。",
        ],
        "canvas_mm": {"width": 160, "height": 120, "gap": GAP},
        "layouts": layouts,
    }


def main() -> int:
    data = build()
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(f"wrote {OUT} layouts={len(data['layouts'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
