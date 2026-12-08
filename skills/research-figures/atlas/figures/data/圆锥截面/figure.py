# -*- coding: utf-8 -*-
"""圆锥截面：双圆锥的二维投影，一个半透明斜面截出圆锥曲线。"""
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
from matplotlib.patches import Polygon

from styles.typography import TYPOGRAPHY

INDEX = "D91"
NAME = "圆锥截面"

# 本图全部样式常量；字体/字号共用 styles/typography.json（按 lang 选 zh/en 档）。
STYLE = {
    "figsize": (4.35, 5.65),
    "ink": "#1F2937",
    "curve": "#2F5F8F",
    "focus": "#C0504D",
    "guide": "#94A3B8",
    "plane_face": "#2F5F8F",
    "plane_alpha": 0.10,
    "plane_edge": "#94A3B8",
    "plane_width": 0.75,
    "outline_width": 1.15,
    "rim_width": 1.0,
    "hidden_width": 0.85,
    "hidden_dashes": (3.2, 2.3),
    "axis_width": 0.7,
    "axis_dashes": (4.5, 3.0),
    "section_width": 2.0,
    "apex_size": 2.8,
    "label_pt": 9.0,
    "view": {"elev_deg": 17.0, "azim_deg": 90.0},
    "cone": {"height": 1.0, "radius": 0.66, "samples": 361},
    "plane_pad": 0.30,
    "section_dir_deg": -66.0,
    "sections": {
        "ellipse": {"slope": 0.45, "z0": 0.46},
        "parabola": {"slope": 1.515, "z0": 0.55},
        "hyperbola": {"slope": 2.80, "z0": 0.40},
    },
    "limits": {"x": (-1.10, 1.10), "y": (-1.42, 1.46)},
    "label_cone": {"xy": (-0.42, -0.52), "text": "圆锥"},
    "label_section": {"xy": (0.66, -0.16), "text": "截面"},
}


def configure(lang: str = "zh") -> None:
    typo = TYPOGRAPHY.get(str(lang or "zh"), TYPOGRAPHY["zh"])
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "legend.fontsize": typo["legend_pt"],
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "axes.unicode_minus": False,
    })


def _project(points):
    """正交投影：返回屏幕 (u, v)，u 向右、v 向上。"""
    pts = np.asarray(points, float)
    phi = np.radians(STYLE["view"]["azim_deg"])
    theta = np.radians(STYLE["view"]["elev_deg"])
    right = np.array([-np.sin(phi), np.cos(phi), 0.0])
    up = np.array([-np.sin(theta) * np.cos(phi),
                   -np.sin(theta) * np.sin(phi),
                   np.cos(theta)])
    return np.column_stack([pts @ right, pts @ up])


def _angle_grid():
    n = STYLE["cone"]["samples"]
    return np.linspace(0.0, 2.0 * np.pi, n)


def _plot_runs(ax, xy, mask, **kwargs):
    """把布尔掩码切成连续段分别画，避免虚线穿过不该画的位置。"""
    idx = np.flatnonzero(mask)
    if idx.size == 0:
        return
    splits = np.flatnonzero(np.diff(idx) > 1)
    starts = np.r_[0, splits + 1]
    ends = np.r_[splits + 1, idx.size]
    for start, stop in zip(starts, ends):
        seg = idx[start:stop]
        ax.plot(xy[seg, 0], xy[seg, 1], **kwargs)


def _periodic_runs(mask):
    """周期序列上的连续 True 段；跨 0 与 2π 的段合并。"""
    n = mask.size
    if mask.all():
        return [np.arange(n)]
    if not mask.any():
        return []
    start = int(np.flatnonzero(~mask)[0])
    order = np.roll(np.arange(n), -start)
    rotated = mask[order]
    runs = []
    i = 0
    while i < n:
        if rotated[i]:
            j = i
            while j + 1 < n and rotated[j + 1]:
                j += 1
            runs.append(order[i:j + 1])
            i = j + 1
        else:
            i += 1
    return runs


def _draw_axis(ax):
    height = STYLE["cone"]["height"]
    ends = _project([[0.0, 0.0, -height], [0.0, 0.0, height]])
    ax.plot(ends[:, 0], ends[:, 1], color=STYLE["guide"],
            linewidth=STYLE["axis_width"], dashes=STYLE["axis_dashes"],
            solid_capstyle="butt", zorder=1)


def _draw_cone(ax):
    height = STYLE["cone"]["height"]
    radius = STYLE["cone"]["radius"]
    k = radius / height
    phi = np.radians(STYLE["view"]["azim_deg"])
    theta = np.radians(STYLE["view"]["elev_deg"])
    angles = _angle_grid()

    top = np.column_stack([radius * np.cos(angles),
                           radius * np.sin(angles),
                           np.full_like(angles, height)])
    top_xy = _project(top)
    ax.plot(top_xy[:, 0], top_xy[:, 1], color=STYLE["ink"],
            linewidth=STYLE["rim_width"], solid_capstyle="round", zorder=3)

    # 轮廓母线：顶点到上下口的切点，切点由法向与视线垂直解出。
    gamma = np.arccos(np.clip(k * np.tan(theta), -1.0, 1.0))

    bottom = top.copy()
    bottom[:, 2] = -height
    bottom_xy = _project(bottom)
    # 下口可见段止于两条轮廓母线的切点，而不是椭圆左右端点。
    start = phi - (np.pi - gamma)
    visible = np.mod(angles - start, 2.0 * np.pi) <= 2.0 * np.pi - 2.0 * gamma
    _plot_runs(ax, bottom_xy, visible, color=STYLE["ink"],
               linewidth=STYLE["rim_width"], solid_capstyle="round", zorder=3)
    _plot_runs(ax, bottom_xy, ~visible, color=STYLE["guide"],
               linewidth=STYLE["hidden_width"], dashes=STYLE["hidden_dashes"],
               zorder=2.5)
    apex = np.array([0.0, 0.0])
    for sign in (-1.0, 1.0):
        a_top = phi + sign * gamma
        p_top = np.array([[radius * np.cos(a_top),
                           radius * np.sin(a_top), height]])
        a_bottom = phi + sign * (np.pi - gamma)
        p_bottom = np.array([[radius * np.cos(a_bottom),
                              radius * np.sin(a_bottom), -height]])
        for point in (p_top, p_bottom):
            xy = _project(point)[0]
            ax.plot([apex[0], xy[0]], [apex[1], xy[1]], color=STYLE["ink"],
                    linewidth=STYLE["outline_width"], solid_capstyle="round",
                    zorder=3)

    ax.plot([0.0], [0.0], marker="o", markersize=STYLE["apex_size"],
            color=STYLE["ink"], markeredgewidth=0.0, zorder=3.2)


def _section_geometry(section):
    """按截面类型返回平面四角与各段交线（均为屏幕坐标）。"""
    height = STYLE["cone"]["height"]
    radius = STYLE["cone"]["radius"]
    k = radius / height
    spec = STYLE["sections"].get(section) or STYLE["sections"]["ellipse"]
    slope = spec["slope"]
    direction = np.radians(STYLE["section_dir_deg"])
    a = slope * np.cos(direction)
    b = slope * np.sin(direction)
    z0 = spec["z0"] * height
    angles = _angle_grid()
    cos_a = np.cos(angles)
    sin_a = np.sin(angles)
    wave = a * cos_a + b * sin_a

    world_segments = []

    den_top = 1.0 - k * wave
    with np.errstate(divide="ignore", invalid="ignore"):
        t_top = z0 / (height * den_top)
    mask_top = (den_top > 1e-6) & (t_top >= -1e-9) & (t_top <= 1.0 + 1e-9)
    for run in _periodic_runs(mask_top):
        t = t_top[run]
        pts = np.column_stack([radius * t * cos_a[run],
                               radius * t * sin_a[run],
                               height * t])
        world_segments.append(pts)

    den_bottom = 1.0 + k * wave
    with np.errstate(divide="ignore", invalid="ignore"):
        t_bottom = -z0 / (height * den_bottom)
    mask_bottom = ((den_bottom < -1e-6) & (t_bottom >= -1e-9)
                   & (t_bottom <= 1.0 + 1e-9))
    for run in _periodic_runs(mask_bottom):
        t = t_bottom[run]
        pts = np.column_stack([radius * t * cos_a[run],
                               radius * t * sin_a[run],
                               -height * t])
        world_segments.append(pts)

    if not world_segments:
        world_segments = [np.array([[0.0, 0.0, z0]])]

    all_world = np.vstack(world_segments)

    # 平面内正交基：e1 水平、e2 沿斜面上升方向，保证陡斜面也不会撑出画布。
    normal = np.array([-a, -b, 1.0]) / np.sqrt(1.0 + a * a + b * b)
    e1 = np.array([b, -a, 0.0])
    length = np.linalg.norm(e1)
    e1 = np.array([1.0, 0.0, 0.0]) if length < 1e-9 else e1 / length
    e2 = np.cross(normal, e1)
    if e2[2] < 0.0:
        e2 = -e2

    center = np.array([0.0, 0.0, z0])
    rel = all_world - center
    p = rel @ e1
    q = rel @ e2
    pad = STYLE["plane_pad"]
    p_half = max(np.abs(p).max() + (p.max() - p.min()) * pad, 0.66)
    q_half = max(np.abs(q).max() + (q.max() - q.min()) * pad, 0.56)

    signs = [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)]
    corners = np.array([center + sp * p_half * e1 + sq * q_half * e2
                        for sp, sq in signs])
    plane_xy = _project(corners)

    segments_xy = [_project(seg) for seg in world_segments]
    return plane_xy, segments_xy


def _draw_labels(ax, section_segments):
    label = STYLE["label_cone"]
    ax.text(label["xy"][0], label["xy"][1], label["text"],
            fontsize=STYLE["label_pt"], color=STYLE["ink"],
            ha="right", va="center", zorder=6)

    label = STYLE["label_section"]
    ax.text(label["xy"][0], label["xy"][1], label["text"],
            fontsize=STYLE["label_pt"], color=STYLE["focus"],
            ha="left", va="center", zorder=6)

    if section_segments:
        pts = np.vstack(section_segments)
        anchor = np.array(label["xy"], float)
        d = np.hypot(pts[:, 0] - anchor[0], pts[:, 1] - anchor[1])
        target = pts[int(np.argmin(d))]
        start = anchor + 0.06 * (target - anchor)
        stop = anchor + 0.97 * (target - anchor)
        ax.plot([start[0], stop[0]], [start[1], stop[1]],
                color=STYLE["focus"], linewidth=0.7,
                solid_capstyle="round", zorder=5.5)


def draw(ax, data):
    section = str(data.get("section", "ellipse")).strip().lower()
    if not hasattr(ax, "set_xlim"):
        ax = ax.add_axes([0.0, 0.0, 1.0, 1.0])
    plane_xy, section_xy = _section_geometry(section)

    _draw_axis(ax)

    ax.add_patch(Polygon(plane_xy, closed=True,
                         facecolor=STYLE["plane_face"],
                         alpha=STYLE["plane_alpha"], edgecolor="none",
                         zorder=2))
    border = np.vstack([plane_xy, plane_xy[:1]])
    ax.plot(border[:, 0], border[:, 1], color=STYLE["plane_edge"],
            linewidth=STYLE["plane_width"], zorder=2.2)

    _draw_cone(ax)

    for xy in section_xy:
        ax.plot(xy[:, 0], xy[:, 1], color=STYLE["focus"],
                linewidth=STYLE["section_width"], solid_capstyle="round",
                zorder=4)

    _draw_labels(ax, section_xy)

    ax.set_xlim(*STYLE["limits"]["x"])
    ax.set_ylim(*STYLE["limits"]["y"])
    ax.set_aspect("equal", adjustable="box")
    ax.set_axis_off()
    return ax


def demo_data():
    return {"section": "ellipse"}


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    draw(ax, demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
