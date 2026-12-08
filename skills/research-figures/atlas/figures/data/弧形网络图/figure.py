# -*- coding: utf-8 -*-
"""弧形网络图：节点沿半圆弧排布，弧内连线按相关方向着色，节点大小随节点度变化。"""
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
from matplotlib.legend import Legend
from matplotlib.lines import Line2D
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch

from atlas_runtime import studio
from styles.typography import TYPOGRAPHY

ctx = studio.context(SKILL)

INDEX = "D80"
NAME = "弧形网络图"
STYLE = {
    "figsize": (8.0, 4.4),
    "start_angle": 200.0,
    "end_angle": -20.0,
    "node_radius": 1.0,
    "label_radius": 1.150,
    "positive_color": "#BE123C",
    "negative_color": "#0F766E",
    "node_color": "#1D4ED8",
    "node_edge": "#FFFFFF",
    "node_edge_width": 0.9,
    "guide_color": "#E2E8F0",
    "guide_width": 0.9,
    "ink": "#1F2937",
    "size_base": 20.0,
    "size_per_degree": 22.0,
    "line_base": 0.55,
    "line_per_r": 1.15,
    "line_alpha": 0.82,
    "bow": 0.78,
    "degree_ticks": [0, 2, 4, 6, 8],
    "label_pt": 7.5,
    "legend_title_pt": 8.5,
    "legend_pt": 8.0,
    "axes_rect": [0.0, 0.0, 0.72, 1.0],
    "xlim": (-1.34, 1.34),
    "ylim": (-0.56, 1.38),
    "legend_sign_xy": (1.015, 0.90),
    "legend_degree_xy": (1.015, 0.52),
}


def configure():
    typo = studio._typo(ctx)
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
        "axes.titlesize": typo["panel_title_pt"],
        "axes.linewidth": 0.8,
        "legend.frameon": False,
    })


def _polar(theta_deg, radius):
    theta = np.deg2rad(theta_deg)
    return np.array([radius * np.cos(theta), radius * np.sin(theta)])


def _degrees(nodes, edges):
    degree = {label: 0 for label in nodes}
    for source, target, _ in edges:
        degree[source] += 1
        degree[target] += 1
    return degree


def _validate(nodes, edges):
    if not nodes:
        raise ValueError("nodes 不能为空")
    if len(set(nodes)) != len(nodes):
        raise ValueError("节点标签必须唯一")
    labels = set(nodes)
    if not edges:
        raise ValueError("edges 不能为空")
    for source, target, value in edges:
        if source not in labels or target not in labels:
            raise ValueError(f"边的端点不在节点里：{source!r} -> {target!r}")
        if source == target:
            raise ValueError("不支持自环")
        value = float(value)
        if not -1.0 <= value <= 1.0:
            raise ValueError("相关系数必须落在 [-1, 1]")
        if abs(value) < 1e-9:
            raise ValueError("相关系数不能为 0")


def _edge_patch(p0, p1, bow, color, width, alpha):
    """二次贝塞尔曲线向圆心收；弯曲量随弦长缩放，短边不会卷成钩。"""
    mid = 0.5 * (p0 + p1)
    chord = float(np.linalg.norm(p1 - p0))
    control = mid * max(0.0, 1.0 - bow * chord / 2.0)
    path = MplPath(
        [p0, control, p1],
        [MplPath.MOVETO, MplPath.CURVE3, MplPath.CURVE3],
    )
    return PathPatch(path, facecolor="none", edgecolor=color,
                     linewidth=width, alpha=alpha, zorder=2)


def _label_style(theta_deg):
    """标签沿半径向外；超过 90° 的朝向翻转半圈，避免倒字。"""
    rotation = theta_deg % 360.0
    if 90.0 < rotation <= 270.0:
        rotation -= 180.0
        ha = "right"
    else:
        ha = "left"
    return rotation, ha


def _draw_legend(ax, nodes, edges):
    degree = _degrees(nodes, edges)
    top = max(degree.values())
    ticks = [tick for tick in STYLE["degree_ticks"] if tick <= top]
    if top > ticks[-1]:
        ticks = ticks[:-1] + [top]
    handles = []
    for tick in ticks:
        size = STYLE["size_base"] + STYLE["size_per_degree"] * tick
        handles.append(Line2D(
            [], [], linestyle="none", marker="o", markersize=np.sqrt(size),
            markerfacecolor=STYLE["node_color"], markeredgecolor=STYLE["node_edge"],
            markeredgewidth=0.7, label=str(tick)))
    degree_legend = ax.legend(
        handles=handles, title=ctx.L("node_degree"),
        loc="upper left", bbox_to_anchor=STYLE["legend_degree_xy"],
        frameon=False, borderaxespad=0.0, handlelength=1.0,
        handletextpad=0.9, labelspacing=0.62,
        fontsize=STYLE["legend_pt"], title_fontsize=STYLE["legend_title_pt"])
    ax.add_artist(degree_legend)

    positive = Line2D([], [], color=STYLE["positive_color"], linewidth=1.9,
                      solid_capstyle="round", label=ctx.L("positive_correlation"))
    negative = Line2D([], [], color=STYLE["negative_color"], linewidth=1.9,
                      solid_capstyle="round", label=ctx.L("negative_correlation"))
    ax.legend(
        handles=[positive, negative], title=ctx.L("rank_correlation"),
        loc="upper left", bbox_to_anchor=STYLE["legend_sign_xy"],
        frameon=False, borderaxespad=0.0, handlelength=1.9,
        handletextpad=0.8, labelspacing=0.55,
        fontsize=STYLE["legend_pt"], title_fontsize=STYLE["legend_title_pt"])


def draw(fig, nodes, edges, *, title=None):
    _validate(nodes, edges)
    nodes = [str(label) for label in nodes]
    edges = [(str(source), str(target), float(value))
             for source, target, value in edges]
    degree = _degrees(nodes, edges)

    ax = fig.add_axes(STYLE["axes_rect"])
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_xlim(*STYLE["xlim"])
    ax.set_ylim(*STYLE["ylim"])
    if title:
        ax.set_title(title, color=STYLE["ink"], pad=6.0)

    angles = np.linspace(STYLE["start_angle"], STYLE["end_angle"], len(nodes))
    positions = {label: _polar(angle, STYLE["node_radius"])
                 for label, angle in zip(nodes, angles)}

    # 淡淡的弧线只标出排布位置，不抢连线的视觉层级。
    guide = np.linspace(STYLE["start_angle"], STYLE["end_angle"], 361)
    guide_xy = np.array([_polar(angle, STYLE["node_radius"]) for angle in guide])
    ax.plot(guide_xy[:, 0], guide_xy[:, 1], color=STYLE["guide_color"],
            linewidth=STYLE["guide_width"], zorder=0, solid_capstyle="round")

    for source, target, value in sorted(edges, key=lambda item: abs(item[2])):
        color = (STYLE["positive_color"] if value > 0
                 else STYLE["negative_color"])
        width = STYLE["line_base"] + STYLE["line_per_r"] * abs(value)
        ax.add_patch(_edge_patch(positions[source], positions[target],
                                 STYLE["bow"], color, width,
                                 STYLE["line_alpha"]))

    sizes = [STYLE["size_base"] + STYLE["size_per_degree"] * degree[label]
             for label in nodes]
    ax.scatter([positions[label][0] for label in nodes],
               [positions[label][1] for label in nodes],
               s=sizes, c=STYLE["node_color"], edgecolors=STYLE["node_edge"],
               linewidths=STYLE["node_edge_width"], zorder=4)

    for label, angle in zip(nodes, angles):
        rotation, ha = _label_style(angle)
        ax.text(*_polar(angle, STYLE["label_radius"]), label,
                rotation=rotation, rotation_mode="anchor", ha=ha, va="center",
                fontsize=STYLE["label_pt"], color=STYLE["ink"], zorder=5)

    _draw_legend(ax, nodes, edges)
    return ax


def _synthetic_edges(labels, count, seed, hubs, max_degree=8):
    rng = np.random.default_rng(seed)
    total = len(labels)
    degree = np.zeros(total, int)
    weight = np.ones(total)
    weight[list(hubs)] = 3.2
    weight = weight / weight.sum()
    used = set()
    out = []
    guard = 0
    while len(out) < count and guard < 6000:
        guard += 1
        source, target = rng.choice(total, 2, replace=False, p=weight)
        source, target = int(source), int(target)
        if degree[source] >= max_degree or degree[target] >= max_degree:
            continue
        key = (min(source, target), max(source, target))
        if key in used:
            continue
        used.add(key)
        sign = 1.0 if rng.random() < 0.56 else -1.0
        value = round(float(sign * rng.uniform(0.30, 0.88)), 2)
        out.append((labels[source], labels[target], value))
        degree[source] += 1
        degree[target] += 1
    # 孤立节点会破坏“节点度”图例的含义，补一条连到度最小的节点上。
    for index in np.flatnonzero(degree == 0):
        candidates = np.where(np.arange(total) == index,
                              np.iinfo(np.int64).max, degree)
        partner = int(np.argmin(candidates))
        if degree[partner] < max_degree:
            value = round(float(rng.uniform(0.30, 0.70)), 2)
            out.append((labels[index], labels[partner], value))
            degree[index] += 1
            degree[partner] += 1
    return out


def demo_data():
    # 示例：温度 / 压力 / 流量 / 液位 / 转速 / 负荷 / 浓度 / 湿度 …
    nodes = [f"节点 {i}" for i in range(1, 25)]
    edges = _synthetic_edges(nodes, count=48, seed=20261112,
                             hubs=(0, 2, 6, 18))
    return nodes, edges


def main():
    configure()
    nodes, edges = demo_data()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = draw(fig, nodes, edges)
    legends = [child for child in ax.get_children()
               if isinstance(child, Legend)]
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight", pad_inches=0.04,
                bbox_extra_artists=legends)
    plt.close(fig)


if __name__ == "__main__":
    main()
