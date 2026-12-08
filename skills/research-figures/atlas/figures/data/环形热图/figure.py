# -*- coding: utf-8 -*-
"""环形热图：对象沿圆周分组，指标作为同心环，每个环独立双向色阶。"""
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
from matplotlib.patches import Patch, Rectangle

from styles.typography import TYPOGRAPHY
from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D33"
NAME = "环形热图"
STYLE = {
    "figsize": (13.6, 12.6),
    "start_angle": 82.0,
    "span_angle": 322.0,
    "ring_palette": [
        ("指标 A", "#51448a"),
        ("指标 B", "#606766"),
        ("指标 C", "#4e9568"),
        ("指标 D", "#bd454c"),
        ("指标 E", "#7b54b9"),
        ("指标 F", "#3d719b"),
        ("指标 G", "#e58a50"),
        ("指标 H", "#5d6a67"),
    ],
    "group_palette": [
        "#a9d9e8", "#1f79b5", "#9ee48e", "#22a33a",
        "#f28a9e", "#f7ba67", "#c8b3d8", "#7b3db6",
    ],
    "polar_rect": [0.005, 0.025, 0.805, 0.950],
    "legend_rect": [0.372, 0.410, 0.295, 0.205],
    "cbar": {"left": 0.735, "top": 0.764, "width": 0.095,
             "height": 0.014, "gap": 0.035},
    "star_fraction": 0.82,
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


def _pale(color: str, amount: float = 0.84) -> tuple[float, float, float]:
    rgb = np.array(mpl.colors.to_rgb(color))
    return tuple(rgb + (1.0 - rgb) * amount)


def _trait_cmap(name: str, color: str, pale: str) -> mpl.colors.LinearSegmentedColormap:
    return mpl.colors.LinearSegmentedColormap.from_list(
        f"{name}_magnitude",
        [(0.00, color), (0.35, pale), (0.50, "#ffffff"),
         (0.65, pale), (1.00, color)],
    )


def _normalize_items(items, n_items: int) -> list[str]:
    labels = list(items) if items is not None else [f"{ctx.L('object_prefix')} {i + 1}" for i in range(n_items)]
    if len(labels) != n_items:
        raise ValueError("items must match values.shape[1]")
    return labels


def _normalize_rings(rings, n_rings: int):
    if rings is None:
        palette = STYLE["ring_palette"]
        specs = [(f"{ctx.L('metric_prefix')} {i + 1}", palette[i % len(palette)][1]) for i in range(n_rings)]
    else:
        specs = []
        for i, ring in enumerate(rings):
            if len(ring) == 2:
                name, color = ring
                pale = _pale(color)
            elif len(ring) == 3:
                name, color, pale = ring
            else:
                raise ValueError("each ring must be (name, color) or (name, color, pale)")
            specs.append((name, color, pale))
        if len(specs) != n_rings:
            raise ValueError("rings must match values.shape[0]")
    if len(specs) != n_rings:
        raise ValueError("rings must match values.shape[0]")
    out = []
    for spec in specs:
        if len(spec) == 2:
            name, color = spec
            out.append((name, color, _pale(color)))
        else:
            out.append(tuple(spec))
    return out


def _normalize_groups(groups, n_items: int):
    if groups is None:
        return [(ctx.L("all_objects"), STYLE["group_palette"][0], n_items)]
    out = []
    for idx, group in enumerate(groups):
        label, count = group[0], int(group[-1])
        color = group[1] if len(group) == 3 else STYLE["group_palette"][idx % len(STYLE["group_palette"])]
        out.append((label, color, count))
    if sum(count for _, _, count in out) != n_items:
        raise ValueError("group counts must sum to the number of items")
    return out


def _text_rotation(angle_deg: float) -> tuple[float, str]:
    normalized = angle_deg % 360
    if 90 < normalized < 270:
        return angle_deg + 90, "right"
    return angle_deg - 90, "left"


def _draw_group_ring(ax, theta, width, radius, height, group_colors):
    ax.bar(theta, height, width=width, bottom=radius, color=group_colors,
           edgecolor="white", linewidth=0.55, align="center")


def _draw_ring_cells(ax, theta, width, radius, height, values, cmap, norm):
    ax.bar(theta, np.full_like(theta, height), width=width, bottom=radius,
           color=cmap(norm(values)), edgecolor="white", linewidth=0.55,
           align="center")


def _draw_outer_labels(ax, theta, radius, start_angle, step_angle, labels):
    # 标签太多时逐条外圈文字会挤成一团，只保留分组图例。
    if len(labels) > 40:
        return
    for idx, angle in enumerate(theta):
        angle_deg = start_angle + (idx + 0.5) * step_angle
        rotation, ha = _text_rotation(angle_deg)
        ax.text(angle, radius, labels[idx], rotation=rotation,
                rotation_mode="anchor", ha=ha, va="center",
                fontsize=TYPOGRAPHY["serif"]["min_pt"], color="#111111")


def _draw_stars(ax, theta, values, ring_radii, ring_height, threshold):
    for ring_idx, item_idx in np.argwhere(np.abs(values) > threshold):
        radius = ring_radii[len(ring_radii) - 1 - int(ring_idx)] + ring_height * 0.50
        ax.text(theta[item_idx], radius, "*", ha="center", va="center",
                color="#f8f8f8", fontsize=TYPOGRAPHY["serif"]["body_pt"],
                fontweight="bold")


def _add_center_legend(fig, groups, title):
    left, bottom, width, height = STYLE["legend_rect"]
    ax = fig.add_axes([left, bottom, width, height])
    ax.set_zorder(4)
    ax.axis("off")
    typo = TYPOGRAPHY["serif"]
    ax.text(0.00, 1.02, title, fontsize=typo["panel_title_pt"],
            fontweight="bold", ha="left", va="bottom")
    handles = [Patch(facecolor=color, edgecolor="white", label=label)
               for label, color, _ in groups]
    size = min(typo["legend_pt"], typo["panel_title_pt"] - 0.15 * len(groups))
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.00, 0.98),
              frameon=False, fontsize=max(typo["min_pt"], size),
              handlelength=1.2, handleheight=1.2, borderaxespad=0,
              labelspacing=0.55)


def _add_trait_colorbars(fig, cmaps, names, norm, vmax):
    cfg = STYLE["cbar"]
    n_rings = len(cmaps)
    gap = min(cfg["gap"], 0.30 / max(1, n_rings))
    height = min(cfg["height"], gap * 0.42)
    left, top = cfg["left"], cfg["top"]
    gradient = np.linspace(-vmax, vmax, 300).reshape(1, -1)
    fig.patches.append(Rectangle(
        (left - 0.010, top - (n_rings - 1) * gap - 0.010),
        0.245, (n_rings - 1) * gap + height + 0.030,
        transform=fig.transFigure, facecolor="white", edgecolor="none", zorder=2))
    ticks = [-vmax, 0.0, vmax]
    labels = [f"{v:.0f}" if float(v).is_integer() else f"{v:.1f}" for v in ticks]
    for idx, (cmap, name) in enumerate(zip(cmaps, names)):
        bottom = top - idx * gap
        cax = fig.add_axes([left, bottom, cfg["width"], height])
        cax.set_zorder(3)
        cax.imshow(gradient, aspect="auto", cmap=cmap, norm=norm,
                   extent=(-vmax, vmax, 0, 1))
        cax.axvline(0, color="#333333", lw=0.8, ls=(0, (3, 2)))
        cax.set_yticks([])
        cax.set_xticks(ticks)
        cax.set_xticklabels(labels, fontsize=TYPOGRAPHY["serif"]["tick_pt"])
        cax.tick_params(axis="x", length=0, pad=1)
        for spine in cax.spines.values():
            spine.set_color("#111111")
            spine.set_linewidth(0.8)
        fig.text(left + cfg["width"] + 0.014, bottom + height / 2, name,
                 va="center", ha="left", fontsize=TYPOGRAPHY["serif"]["body_pt"],
                 zorder=3)


def draw(fig, values, items=None, *, rings=None, groups=None,
         start_angle=None, span_angle=None, value_range=None,
         star_threshold=None, legend_title=None):
    if legend_title is None:
        legend_title = ctx.L("group")
    values = np.asarray(values, float)
    if values.ndim != 2:
        raise ValueError("values must be a 2D (rings, items) array")
    n_rings, n_items = values.shape
    labels = _normalize_items(items, n_items)
    ring_specs = _normalize_rings(rings, n_rings)
    group_specs = _normalize_groups(groups, n_items)

    start = float(start_angle if start_angle is not None else STYLE["start_angle"])
    span = float(span_angle if span_angle is not None else STYLE["span_angle"])
    step = span / n_items
    theta = np.deg2rad(start + (np.arange(n_items) + 0.5) * step)
    width = np.deg2rad(step * 0.96)

    if value_range is None:
        vmax = float(np.nanmax(np.abs(values)))
    else:
        vmax = float(max(abs(value_range[0]), abs(value_range[1])))
    vmax = max(vmax, 1e-6)
    if star_threshold is None:
        star_threshold = STYLE["star_fraction"] * vmax
    norm = mpl.colors.Normalize(vmin=-vmax, vmax=vmax)
    cmaps = [_trait_cmap(name, color, pale) for name, color, pale in ring_specs]

    ax = fig.add_axes(STYLE["polar_rect"], projection="polar")
    ax.set_theta_zero_location("E")
    ax.set_theta_direction(1)
    ax.set_axis_off()
    ax.set_facecolor("white")

    group_radius = 1.25
    group_height = 0.110
    ring_gap = 0.012
    heatmap_radius = 1.50
    ring_height = 0.115
    ring_radii = [heatmap_radius + i * (ring_height + ring_gap)
                  for i in range(n_rings)]
    outer_radius = ring_radii[-1] + ring_height
    ax.set_ylim(0, outer_radius + 0.70)

    group_colors = []
    for _, color, count in group_specs:
        group_colors.extend([color] * count)
    _draw_group_ring(ax, theta, width, group_radius, group_height, group_colors)

    for ring_idx, cmap in enumerate(cmaps):
        radius = ring_radii[n_rings - 1 - ring_idx]
        _draw_ring_cells(ax, theta, width, radius, ring_height,
                         values[ring_idx], cmap, norm)

    for radius in [group_radius, group_radius + group_height,
                   heatmap_radius - 0.075, outer_radius]:
        angles = np.linspace(np.deg2rad(start), np.deg2rad(start + span), 700)
        ax.plot(angles, np.full_like(angles, radius), color="white",
                lw=1.0, zorder=5)

    _draw_stars(ax, theta, values, ring_radii, ring_height, star_threshold)
    _draw_outer_labels(ax, theta, outer_radius + 0.265, start, step, labels)
    _add_center_legend(fig, group_specs, legend_title)
    _add_trait_colorbars(fig, cmaps, [name for name, _, _ in ring_specs], norm, vmax)
    return ax


def demo_data():
    rng = np.random.default_rng(20260629)
    groups = [
        ("组 A（对象 1-10）", "#a9d9e8", 10),
        ("组 B（对象 11-20）", "#1f79b5", 10),
        ("组 C（对象 21-30）", "#9ee48e", 10),
        ("组 D（对象 31-40）", "#22a33a", 10),
        ("组 E（对象 41-52）", "#f28a9e", 12),
        ("组 F（对象 53-64）", "#f7ba67", 12),
        ("组 G（对象 65-78）", "#c8b3d8", 14),
        ("组 H（对象 79-92）", "#7b3db6", 14),
    ]
    n_items = sum(count for _, _, count in groups)
    n_rings = len(STYLE["ring_palette"])
    theta = np.linspace(0, 2 * np.pi, n_items, endpoint=False)
    offsets = np.repeat(np.linspace(-0.85, 0.95, len(groups)),
                        [count for _, _, count in groups])
    values = np.zeros((n_rings, n_items), dtype=float)
    for ring_idx in range(n_rings):
        phase = ring_idx * 0.72
        wave = 1.35 * np.sin(theta * (1.0 + ring_idx % 3) + phase)
        wave += 0.95 * np.cos(theta * (2.3 + ring_idx / 6.0) - phase * 0.6)
        values[ring_idx] = wave + offsets * (0.65 - ring_idx * 0.035)
        values[ring_idx] += rng.normal(0, 1.25, n_items)
    strong_cells = [(0, 4, 4.7), (1, 15, -4.5), (2, 21, 4.3), (3, 31, -4.7),
                    (4, 39, 4.5), (5, 53, -4.4), (6, 66, 4.2), (7, 74, -4.6),
                    (2, 84, 4.7), (3, 88, -4.3)]
    for ring_idx, item_idx, value in strong_cells:
        values[ring_idx, item_idx] = value
    values = np.clip(values * 1.16, -5, 5)
    items = [f"{ctx.L('object_prefix')} {i + 1}" for i in range(n_items)]
    rings = [(name, color) for name, color in STYLE["ring_palette"][:n_rings]]
    return values, items, rings, groups


def main():
    configure()
    values, items, rings, groups = demo_data()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, values, items, rings=rings, groups=groups)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


if __name__ == "__main__":
    main()
