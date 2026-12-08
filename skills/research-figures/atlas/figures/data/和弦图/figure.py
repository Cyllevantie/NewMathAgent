# -*- coding: utf-8 -*-
"""和弦图：节点沿圆周排布，弧宽按权重分配，连线在圆内编织成带。"""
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
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch, Wedge

from atlas_runtime import studio
ctx = studio.context(SKILL)

from styles.typography import TYPOGRAPHY

INDEX = "D32"
NAME = "和弦图"
STYLE = {
    "figsize": (10.6, 10.6),
    "start_angle": 124.0,
    "gap_deg": 0.92,
    "sector_radius": 1.000,
    "sector_width": 0.115,
    "sector_edge": "#3a3a3a",
    "inner_radius": 0.885,
    "inner_width": 0.006,
    "ribbon_radius": 0.805,
    "label_radius": 1.145,
    "title": "和弦图",
    "node_palette": [
        "#edeaf5", "#c6c0dc", "#8176b0", "#6b248b", "#6a4209", "#9d5c08",
        "#d3ba73", "#ead99f", "#efe7cf", "#f4f5f4", "#bce7df", "#7dd2c4",
        "#4fb9ac", "#2a948c", "#006d64", "#007160", "#063f38", "#7f1d8d",
        "#a65dad", "#b58ac0", "#d6c5df", "#eadcf0", "#f2f2f2", "#e5f0dd",
        "#a4cf95", "#49a65a", "#18823a", "#006f38",
    ],
}


def configure():
    typo = TYPOGRAPHY["serif"]
    mpl.rcParams.update({
        "font.family": [typo["font"]] + list(typo.get("fallback") or []),
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "legend.fontsize": typo["legend_pt"],
        "axes.titlesize": typo["panel_title_pt"],
        "axes.linewidth": 0.8,
    })


def _polar_to_xy(theta_deg, radius):
    theta = np.deg2rad(theta_deg)
    return np.array([radius * np.cos(theta), radius * np.sin(theta)])


def _lighten(color: str, amount: float = 0.35):
    rgb = np.array(mpl.colors.to_rgb(color))
    return tuple(rgb + (1.0 - rgb) * amount)


def _text_rotation(theta_deg):
    rotation = (theta_deg - 90.0 + 180.0) % 360.0 - 180.0
    if rotation > 90.0:
        return rotation - 180.0, "right"
    if rotation < -90.0:
        return rotation + 180.0, "right"
    return rotation, "left"


def _layout(nodes, start_angle, gap):
    total_gap = gap * len(nodes)
    total_weight = sum(node[1] for node in nodes)
    if total_weight <= 0:
        raise ValueError("node weights must sum to a positive value")
    current = start_angle
    out = {}
    for label, weight, _ in nodes:
        arc = (360.0 - total_gap) * weight / total_weight
        start, end = current, current - arc
        out[label] = {"start": start, "end": end,
                      "mid": (start + end) / 2.0, "arc": arc}
        current = end - gap
    return out


def _ribbon_patch(start_angle, end_angle, width, color,
                  radius=None, alpha=0.26, zorder=2):
    radius = STYLE["ribbon_radius"] if radius is None else radius
    width = min(max(width, 0.20), 8.0)
    s1, s2 = start_angle - width / 2, start_angle + width / 2
    e1, e2 = end_angle + width / 2, end_angle - width / 2

    p0, p1 = _polar_to_xy(s1, radius), _polar_to_xy(e1, radius)
    p2, p3 = _polar_to_xy(e2, radius), _polar_to_xy(s2, radius)
    c0 = _polar_to_xy(s1, radius * 0.20)
    c1 = _polar_to_xy(e1, radius * 0.20)
    c2 = _polar_to_xy(e2, radius * 0.20)
    c3 = _polar_to_xy(s2, radius * 0.20)

    vertices = [p0, c0, c1, p1, p2, c2, c3, p3, p0]
    codes = [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
             MplPath.LINETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
             MplPath.CLOSEPOLY]
    return PathPatch(MplPath(vertices, codes), facecolor=color,
                     edgecolor="none", alpha=alpha, zorder=zorder)


def _draw_sectors(ax, layout, nodes):
    ax.add_patch(Wedge((0, 0), 1.075, 0, 360, width=0.105,
                       facecolor="#eeeeee", edgecolor="none",
                       alpha=0.85, zorder=0))
    for label, _, color in nodes:
        item = layout[label]
        ax.add_patch(Wedge((0, 0), STYLE["sector_radius"],
                           theta1=item["end"], theta2=item["start"],
                           width=STYLE["sector_width"], facecolor=color,
                           edgecolor=STYLE["sector_edge"], linewidth=0.38,
                           zorder=5))
        ax.add_patch(Wedge((0, 0), STYLE["inner_radius"],
                           theta1=item["end"], theta2=item["start"],
                           width=STYLE["inner_width"], facecolor="#e8e8e8",
                           edgecolor="none", zorder=5))


def _draw_labels(ax, layout, nodes):
    for idx, (label, _, _) in enumerate(nodes):
        item = layout[label]
        rotation, ha = _text_rotation(item["mid"])
        typo = TYPOGRAPHY["serif"]
        radius = STYLE["label_radius"]
        if item["arc"] < 7.0:
            radius += (idx % 3) * 0.045
        size = typo["body_pt"] if item["arc"] > 7.0 else typo["small_pt"]
        ax.text(*_polar_to_xy(item["mid"], radius), label,
                rotation=rotation, rotation_mode="anchor", ha=ha, va="center",
                fontsize=size, color="#090909", zorder=8)


def draw(fig, nodes, links, *, title=None, start_angle=None, gap=None,
         seed=9817):
    if not nodes:
        raise ValueError("nodes must contain at least one entry")
    if not links:
        raise ValueError("links must contain at least one entry")
    labels = [node[0] for node in nodes]
    if len(set(labels)) != len(labels):
        raise ValueError("node labels must be unique")
    for node in nodes:
        if len(node) not in (2, 3):
            raise ValueError("each node must be (label, weight) or (label, weight, color)")
    nodes = [(node[0], float(node[1]),
              node[2] if len(node) == 3 else STYLE["node_palette"][i % len(STYLE["node_palette"])])
             for i, node in enumerate(nodes)]
    node_set = set(labels)
    for source, target, weight in links:
        if source not in node_set or target not in node_set:
            raise ValueError(f"link endpoint not in nodes: {source!r} -> {target!r}")
        if source == target:
            raise ValueError("self-links are not supported")
        if float(weight) <= 0:
            raise ValueError("link weights must be positive")

    start = STYLE["start_angle"] if start_angle is None else float(start_angle)
    gap_deg = STYLE["gap_deg"] if gap is None else float(gap)
    layout = _layout(nodes, start, gap_deg)
    color_lookup = {label: color for label, _, color in nodes}

    weights = np.array([float(weight) for _, _, weight in links], float)
    scale = 1.0 / max(1e-6, float(np.median(weights)))
    flows = [(source, target, float(weight)) for source, target, weight in links]

    ax = fig.add_subplot(111)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_xlim(-1.38, 1.38)
    ax.set_ylim(-1.34, 1.39)
    if title is None:
        title = ctx.L("chord_diagram")
    if title:
        ax.text(0.0, 1.315, title, ha="center", va="bottom",
                fontsize=TYPOGRAPHY["serif"]["display_pt"])

    sorted_flows = sorted(flows, key=lambda item: item[2])
    angle_rng = np.random.default_rng(seed)
    for source, target, weight in sorted_flows:
        s_arc = layout[source]["arc"]
        t_arc = layout[target]["arc"]
        s_mid = layout[source]["mid"] + angle_rng.uniform(-0.34 * s_arc, 0.34 * s_arc)
        t_mid = layout[target]["mid"] + angle_rng.uniform(-0.34 * t_arc, 0.34 * t_arc)
        scaled = weight * scale
        alpha = 0.07 if scaled < 1.1 else 0.12
        ribbon_width = 0.22 + 0.32 * scaled
        if scaled >= 3.5:
            alpha = 0.25
            ribbon_width = 0.48 + 0.70 * scaled
        patch = _ribbon_patch(
            s_mid, t_mid, ribbon_width,
            _lighten(color_lookup[source], amount=0.18),
            alpha=alpha, zorder=1 if scaled < 3.5 else 3)
        ax.add_patch(patch)

    _draw_sectors(ax, layout, nodes)
    _draw_labels(ax, layout, nodes)
    return ax


def demo_data():
    rng = np.random.default_rng(20260629)
    n_nodes = 26
    labels = [f"模块 {chr(65 + i)}" for i in range(n_nodes)]
    weights = [3.0, 2.5, 2.1, 1.7, 1.4, 5.2, 4.4, 1.0, 1.2, 0.9, 0.8, 1.0,
               1.1, 0.9, 1.0, 4.4, 1.1, 0.8, 0.8, 0.8, 0.8, 1.0, 2.4, 1.4,
               1.8, 1.5]
    nodes = [(labels[i], weights[i], STYLE["node_palette"][i])
             for i in range(n_nodes)]

    links = []
    hubs = [0, 1, 2, 5, 6, 15, 22, 24]
    for _ in range(12):
        source, target = rng.choice(hubs, 2, replace=False)
        links.append((labels[int(source)], labels[int(target)],
                      float(rng.uniform(4.0, 11.0))))
    high = [i for i, w in enumerate(weights) if w > 1.0]
    for _ in range(64):
        source = int(rng.integers(0, n_nodes))
        target = int(rng.choice(high)) if rng.random() < 0.55 else int(rng.integers(0, n_nodes))
        if source == target:
            continue
        weight = float(rng.gamma(1.35, 0.75) + 0.25)
        links.append((labels[source], labels[target], min(weight, 3.4)))
    return nodes, links


def main():
    configure()
    nodes, links = demo_data()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, nodes, links)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)


if __name__ == "__main__":
    main()
