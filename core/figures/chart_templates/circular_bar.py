# -*- coding: utf-8 -*-
"""环形条形图：数十分组排成密环，每组同色，条端带误差须，外圈为两级标签。"""
from __future__ import annotations

import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[3]
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from styles.typography import TYPOGRAPHY

INDEX = "D74"
NAME = "环形条形图"
STYLE = {
    "figsize": (6.9, 6.9),
    "axes_rect": [0.105, 0.105, 0.790, 0.790],
    "inner_radius": 0.84,
    "r_max": 1.0,
    "r_axis_pad": 1.0,
    "top_gap_deg": 22.0,
    "group_gap_deg": 7.5,
    "bar_fill": 0.66,
    "max_bar_width_deg": 7.0,
    "group_colors": [
        "#2F5F8F", "#3E7CB1", "#2F8F8A", "#5FB49C",
        "#8FBF6A", "#D2A24C", "#B56576",
    ],
    "bar_edge": "white",
    "bar_edge_width": 0.5,
    "grid_color": "#E2E8F0",
    "grid_width": 0.55,
    "grid_dashes": (3.0, 4.0),
    "axis_color": "#94A3B8",
    "axis_width": 0.7,
    "tick_label_color": "#475569",
    "tick_label_pt": 6.3,
    "label_color": "#1F2937",
    "label_pt": 6.6,
    "group_label_color": "#111827",
    "group_label_pt": 7.3,
    "whisker_color": "#1F2937",
    "whisker_width": 0.55,
    "whisker_cap_deg": 0.8,
    "label_radius_pad": 0.05,
    "group_label_lead_deg": 2.8,
    "group_radius_pad": 0.16,
    "r_tick_step": 0.2,
}


def configure(lang: str = "zh") -> None:
    typo = TYPOGRAPHY.get(str(lang or "zh"), TYPOGRAPHY["zh"])
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "legend.fontsize": typo["legend_pt"],
        "axes.linewidth": STYLE["axis_width"],
    })


def _prepare(groups, r_max):
    if not groups:
        raise ValueError("groups must contain at least one group")
    counts = []
    for group in groups:
        items = group.get("items") or []
        if not items:
            raise ValueError(f"group {group.get('label', '')!r} needs at least one item")
        for item in items:
            value = float(item["value"])
            if not 0.0 <= value <= r_max:
                raise ValueError("item values must lie in [0, r_max]")
            err = float(item.get("err", 0.0))
            if err < 0.0:
                raise ValueError("item err must be non-negative")
            if not str(item.get("label", "")).strip():
                raise ValueError("every item needs a label")
        counts.append(len(items))
    return counts


def _layout(counts, top_gap_deg, group_gap_deg, bar_fill):
    """从正上方留白开始顺时针排布；返回条中心角、条宽和每组的起止/中心角。"""
    total = sum(counts)
    gap = np.deg2rad(group_gap_deg)
    top = np.deg2rad(top_gap_deg)
    unit = (2.0 * np.pi - top - gap * (len(counts) - 1)) / total
    width = min(unit * bar_fill, np.deg2rad(STYLE["max_bar_width_deg"]))
    theta = np.pi / 2.0 - top / 2.0
    centers = []
    spans = []
    for index, count in enumerate(counts):
        start = theta
        for _ in range(count):
            centers.append(theta - unit / 2.0)
            theta -= unit
        spans.append(((start + theta) / 2.0, start, theta))
        if index < len(counts) - 1:
            theta -= gap
    return np.asarray(centers), width, spans


def _label_rotation(theta):
    """标签沿半径朝外；左半圈翻转 180°，避免文字倒置。"""
    degree = np.degrees(theta) % 360.0
    cosine = np.cos(theta)
    if abs(cosine) < 1e-9:
        return 90.0, "left" if np.sin(theta) > 0 else "right"
    if cosine > 0.0:
        return degree, "left"
    return degree - 180.0, "right"


def draw(ax, groups, *, r_max=None, top_gap_deg=None, group_gap_deg=None,
         bar_fill=None, label_radius_pad=None, show_labels=True,
         show_group_labels=True, group_colors=None, color_map=None):
    """绘制环形条形图。

    每个分组是 ``{"label": ..., "color": ..., "items": [{"label": ..., "value": ..., "err": ...}]}``；
    ``value`` 落在 0 到 ``r_max`` 之间，``err`` 可选、非负。未给 ``color`` 的分组按
    ``STYLE["group_colors"]`` 循环取色。
    """
    r_max = float(r_max if r_max is not None else STYLE["r_max"])
    top_gap = float(top_gap_deg if top_gap_deg is not None else STYLE["top_gap_deg"])
    group_gap = float(group_gap_deg if group_gap_deg is not None
                      else STYLE["group_gap_deg"])
    fill = float(bar_fill if bar_fill is not None else STYLE["bar_fill"])
    pad = float(label_radius_pad if label_radius_pad is not None
                else STYLE["label_radius_pad"])
    counts = _prepare(groups, r_max)

    inner = STYLE["inner_radius"]
    outer = inner + r_max
    ax.set_theta_zero_location("E")
    ax.set_ylim(0.0, outer * STYLE["r_axis_pad"])
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_facecolor("white")

    centers, width, spans = _layout(counts, top_gap, group_gap, fill)

    # 同心参考圈只做浅色虚线，视觉主体留给条形与误差须。
    circle_theta = np.linspace(0.0, 2.0 * np.pi, 721)
    step = STYLE["r_tick_step"]
    ticks = np.arange(step, r_max + 1e-9, step)
    for value in ticks:
        ax.plot(circle_theta, np.full(circle_theta.size, inner + value),
                color=STYLE["grid_color"], linewidth=STYLE["grid_width"],
                linestyle=(0, STYLE["grid_dashes"]), zorder=0)

    palette = list(group_colors or STYLE["group_colors"])
    cmap = dict(color_map or {})
    colors = []
    values = []
    errors = []
    labels = []
    for index, group in enumerate(groups):
        color = (group.get("color") or cmap.get(str(group.get("label")))
                 or palette[index % len(palette)])
        for item in group["items"]:
            colors.append(color)
            values.append(float(item["value"]))
            errors.append(float(item.get("err", 0.0)))
            labels.append(str(item["label"]))
    values = np.asarray(values)
    errors = np.asarray(errors)

    ax.bar(centers, values, width=width, bottom=inner, color=colors,
           edgecolor=STYLE["bar_edge"], linewidth=STYLE["bar_edge_width"],
           align="center", zorder=3)

    # 每条柱顶加一根带端帽的误差须，长度对应 err。
    cap = np.deg2rad(STYLE["whisker_cap_deg"])
    for angle, value, err in zip(centers, values, errors):
        if err <= 0.0:
            continue
        low = inner + max(value - 0.02, 0.0)
        high = inner + min(value + err, r_max)
        ax.plot([angle, angle], [low, high], color=STYLE["whisker_color"],
                linewidth=STYLE["whisker_width"], solid_capstyle="butt", zorder=4)
        ax.plot([angle - cap, angle + cap], [high, high],
                color=STYLE["whisker_color"], linewidth=STYLE["whisker_width"],
                solid_capstyle="butt", zorder=4)

    # 顶部留白里的径向刻度：内圈 0，外圈 r_max，数字水平排在轴线左侧。
    axis_angle = np.pi / 2.0
    ax.plot([axis_angle, axis_angle], [inner, outer],
            color=STYLE["axis_color"], linewidth=STYLE["axis_width"], zorder=2)
    for value in np.arange(0.0, r_max + 1e-9, step):
        ax.annotate(f"{value:g}", xy=(axis_angle, inner + value),
                    xytext=(-3.0, 0.0), textcoords="offset points",
                    ha="right", va="center",
                    color=STYLE["tick_label_color"],
                    fontsize=STYLE["tick_label_pt"], zorder=6)

    if show_labels:
        label_radius = outer + pad
        for angle, text in zip(centers, labels):
            rotation, align = _label_rotation(angle)
            ax.text(angle, label_radius, text, rotation=rotation,
                    rotation_mode="anchor", ha=align, va="center",
                    color=STYLE["label_color"], fontsize=STYLE["label_pt"],
                    clip_on=False, zorder=5)

    if show_group_labels:
        # 组名放在每组起始角外侧，作为该组标签块的第一行，不占用单独的环。
        group_radius = outer + STYLE["group_radius_pad"]
        lead = np.deg2rad(STYLE["group_label_lead_deg"])
        for span, group in zip(spans, groups):
            text = str(group.get("label", "")).strip()
            if not text:
                continue
            angle = span[1] + lead
            rotation, align = _label_rotation(angle)
            ax.text(angle, group_radius, text, rotation=rotation,
                    rotation_mode="anchor", ha=align, va="center",
                    color=STYLE["group_label_color"],
                    fontsize=STYLE["group_label_pt"], fontweight="bold",
                    clip_on=False, zorder=6)

    return ax


    # 示例：预测精度 / 稳健性 / 运行效率 / 工程成本 / 可解释性 / 维护成本 / 部署风险；条目：准确率 / 精确率 …
PANEL = {"axes": "ax", "projection": "polar", "role": "comparison"}


def demo_data():
    data = {
        "groups": [
            {
                "label": "预测精度",
                "items": [
                    {"label": "准确率", "value": 0.93, "err": 0.03},
                    {"label": "精确率", "value": 0.86, "err": 0.04},
                    {"label": "召回率", "value": 0.79, "err": 0.03},
                    {"label": "F1 值", "value": 0.82, "err": 0.02},
                    {"label": "AUC", "value": 0.90, "err": 0.02},
                    {"label": "平衡准确率", "value": 0.77, "err": 0.04},
                    {"label": "对数损失", "value": 0.61, "err": 0.05},
                ],
            },
            {
                "label": "稳健性",
                "items": [
                    {"label": "抗噪性", "value": 0.72, "err": 0.04},
                    {"label": "泛化性", "value": 0.69, "err": 0.03},
                    {"label": "收敛性", "value": 0.84, "err": 0.02},
                    {"label": "复现性", "value": 0.76, "err": 0.03},
                    {"label": "稳定性", "value": 0.71, "err": 0.04},
                ],
            },
            {
                "label": "运行效率",
                "items": [
                    {"label": "训练耗时", "value": 0.58, "err": 0.05},
                    {"label": "推理延迟", "value": 0.47, "err": 0.04},
                    {"label": "内存占用", "value": 0.62, "err": 0.03},
                    {"label": "吞吐量", "value": 0.74, "err": 0.03},
                    {"label": "能耗", "value": 0.53, "err": 0.05},
                    {"label": "并行效率", "value": 0.66, "err": 0.04},
                ],
            },
            {
                "label": "工程成本",
                "items": [
                    {"label": "数据需求", "value": 0.67, "err": 0.04},
                    {"label": "标注成本", "value": 0.45, "err": 0.05},
                    {"label": "调参难度", "value": 0.57, "err": 0.04},
                    {"label": "部署难度", "value": 0.39, "err": 0.05},
                ],
            },
            {
                "label": "可解释性",
                "items": [
                    {"label": "特征重要度", "value": 0.81, "err": 0.03},
                    {"label": "局部解释", "value": 0.73, "err": 0.04},
                    {"label": "全局解释", "value": 0.68, "err": 0.04},
                    {"label": "反事实", "value": 0.52, "err": 0.05},
                    {"label": "置信度", "value": 0.76, "err": 0.03},
                ],
            },
            {
                "label": "维护成本",
                "items": [
                    {"label": "监控开销", "value": 0.43, "err": 0.04},
                    {"label": "更新频率", "value": 0.55, "err": 0.05},
                    {"label": "兼容性", "value": 0.71, "err": 0.03},
                    {"label": "文档完整度", "value": 0.64, "err": 0.04},
                ],
            },
            {
                "label": "部署风险",
                "items": [
                    {"label": "硬件依赖", "value": 0.49, "err": 0.05},
                    {"label": "安全风险", "value": 0.36, "err": 0.04},
                    {"label": "合规风险", "value": 0.42, "err": 0.04},
                    {"label": "故障恢复", "value": 0.58, "err": 0.05},
                ],
            },
        ]
    }
    for gi, group in enumerate(data["groups"], 1):
        group["label"] = f"组 {gi}"
    counter = 0
    for group in data["groups"]:
        for item in group["items"]:
            counter += 1
            item["label"] = f"指标 {counter:02d}"
    return data


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes(STYLE["axes_rect"], projection="polar")
    draw(ax, demo_data()["groups"])
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight", pad_inches=0.06,
                facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
