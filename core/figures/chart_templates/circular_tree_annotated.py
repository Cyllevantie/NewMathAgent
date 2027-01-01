# -*- coding: utf-8 -*-
"""环形树 + 注释环：叶节点沿圆周排布的径向树，外圈两条注释轨（长度条 + 数值色块）。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Rectangle, Wedge

from core.figures.plot_utils import get_colormap, get_palette

CMAP = get_colormap()
PALETTE = get_palette("auto")

# ----------------------------------------------------------------------------
# 全局样式
# ----------------------------------------------------------------------------
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "PingFang SC", "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 10.0
plt.rcParams["axes.labelsize"] = 10.0
plt.rcParams["xtick.labelsize"] = 9.0
plt.rcParams["ytick.labelsize"] = 9.0
plt.rcParams["legend.fontsize"] = 9.0
plt.rcParams["legend.frameon"] = False
plt.rcParams["figure.facecolor"] = "#FFFFFF"
plt.rcParams["axes.facecolor"] = "#FFFFFF"
plt.rcParams["savefig.facecolor"] = "#FFFFFF"

STYLE = {
    "figsize": (11.8, 9.9),
    "start_angle": 90.0,
    "clade_palette": [
        "#1D4ED8", "#0F766E", "#60A5FA", "#475569",
        "#6D28D9", "#B45309", "#BE123C",
    ],
    "tree": {
        "root_radius": 0.200,
        "clade_radius": 0.405,
        "subclade_radius": 0.605,
        "group_radius": 0.795,
        "leaf_radius": 1.000,
        "root_width": 1.05,
        "clade_width": 0.95,
        "subclade_width": 0.80,
        "group_width": 0.65,
        "leaf_width": 0.52,
        "tint_alpha": 0.095,
        "tint_depth": 0.860,
    },
    "bar_ring": {
        "base": 1.080,
        "height_min": 0.025,
        "height_span": 0.190,
        "width_ratio": 0.46,
        "edge_width": 0.10,
    },
    "value_ring": {
        "base": 1.350,
        "height": 0.090,
        "width_ratio": 0.80,
        "edge_width": 0.24,
        "vmin": 0.0,
        "vmax": 0.6,
        "cmap_from": 0.50,
        "cmap_to": 1.00,
        "missing_color": "#CBD5E1",
    },
    "guides": {
        "color": "#D9E0E8",
        "width": 0.60,
        "radii": [1.040, 1.315, 1.465],
    },
    "label_radius": 1.570,
    "ink": "#1F2937",
    "muted": "#64748B",
    "axes_rect": [0.004, 0.012, 0.688, 0.976],
    "xlim": 1.660,
    "legend_rect": [0.708, 0.605, 0.282, 0.330],
    "cbar_rect": [0.750, 0.410, 0.040, 0.165],
    "missing_rect": [0.750, 0.352, 0.026, 0.020],
    "note_y": 0.305,
    "node_marker_size": 2.6,
}


# ----------------------------------------------------------------------------
# 层次结构构造
# ----------------------------------------------------------------------------
def _balanced(total: int, parts: int) -> list[int]:
    base, rem = divmod(int(total), int(parts))
    return [base + (1 if i < rem else 0) for i in range(parts)]


def _hierarchy(counts: list[int]) -> list[dict]:
    clades = []
    cursor = 0
    for count in counts:
        n_sub = 3 if count >= 14 else 2
        subs = []
        offset = cursor
        for size in _balanced(count, n_sub):
            n_groups = max(1, min(size // 2, int(round(size / 3.0))))
            groups = []
            group_offset = offset
            for group_size in _balanced(size, n_groups):
                groups.append((group_offset, group_offset + group_size))
                group_offset += group_size
            subs.append({"lo": offset, "hi": offset + size, "groups": groups})
            offset += size
        clades.append({"lo": cursor, "hi": cursor + count, "subs": subs})
        cursor += count
    return clades


# ----------------------------------------------------------------------------
# 几何辅助
# ----------------------------------------------------------------------------
def _tint(color: str, amount: float) -> tuple[float, float, float]:
    rgb = np.array(mpl.colors.to_rgb(color))
    return tuple(rgb + (1.0 - rgb) * amount)


def _angle(pos: float, n_leaves: int, start_deg: float) -> float:
    return start_deg - 360.0 * pos / n_leaves


def _xy(pos: float, radius: float, n_leaves: int, start_deg: float):
    ang = np.deg2rad(_angle(pos, n_leaves, start_deg))
    return radius * np.cos(ang), radius * np.sin(ang)


def _arc(ax, p1, p2, radius, color, width, n_leaves, start_deg):
    pos = np.linspace(p1, p2, 48)
    ang = np.deg2rad(_angle(pos, n_leaves, start_deg))
    ax.plot(radius * np.cos(ang), radius * np.sin(ang), color=color,
            lw=width, solid_capstyle="round", zorder=3)


def _radial(ax, pos, r1, r2, color, width, n_leaves, start_deg):
    x1, y1 = _xy(pos, r1, n_leaves, start_deg)
    x2, y2 = _xy(pos, r2, n_leaves, start_deg)
    ax.plot([x1, x2], [y1, y2], color=color, lw=width,
            solid_capstyle="round", zorder=3)


def _cell(ax, pos, base, height, half_width, facecolor, n_leaves,
          start_deg, edge_width):
    ang = _angle(pos, n_leaves, start_deg)
    ax.add_patch(Wedge(
        (0.0, 0.0), base + height, ang - half_width, ang + half_width,
        width=height, facecolor=facecolor, edgecolor="white",
        linewidth=edge_width, zorder=4))


def _tangent_rotation(angle_deg: float) -> float:
    tangent = angle_deg + 90.0
    return (tangent + 90.0) % 180.0 - 90.0


# ----------------------------------------------------------------------------
# 绘制
# ----------------------------------------------------------------------------
def _draw_tree(ax, clades, colors, n_leaves, start_deg, tree):
    for clade_idx, clade in enumerate(clades):
        color = colors[clade_idx]
        p_clade = 0.5 * (clade["lo"] + clade["hi"])
        _radial(ax, p_clade, tree["root_radius"], tree["clade_radius"],
                color, tree["root_width"], n_leaves, start_deg)
        for sub in clade["subs"]:
            p_sub = 0.5 * (sub["lo"] + sub["hi"])
            _arc(ax, p_clade, p_sub, tree["clade_radius"], color,
                 tree["clade_width"], n_leaves, start_deg)
            _radial(ax, p_sub, tree["clade_radius"], tree["subclade_radius"],
                    color, tree["subclade_width"], n_leaves, start_deg)
            for lo, hi in sub["groups"]:
                p_group = 0.5 * (lo + hi)
                _arc(ax, p_sub, p_group, tree["subclade_radius"], color,
                     tree["subclade_width"] * 0.92, n_leaves, start_deg)
                _radial(ax, p_group, tree["subclade_radius"],
                        tree["group_radius"], color, tree["group_width"],
                        n_leaves, start_deg)
                for leaf in range(lo, hi):
                    p_leaf = leaf + 0.5
                    _arc(ax, p_group, p_leaf, tree["group_radius"], color,
                         tree["group_width"] * 0.85, n_leaves, start_deg)
                    _radial(ax, p_leaf, tree["group_radius"],
                            tree["leaf_radius"], color, tree["leaf_width"],
                            n_leaves, start_deg)
        x, y = _xy(p_clade, tree["clade_radius"], n_leaves, start_deg)
        ax.plot(x, y, marker="o", markersize=STYLE["node_marker_size"],
                markerfacecolor=color, markeredgecolor="white",
                markeredgewidth=0.45, zorder=5)


def _draw_rings(ax, data, colors, n_leaves, start_deg, cmap, norm):
    bar_cfg = STYLE["bar_ring"]
    val_cfg = STYLE["value_ring"]
    cell_half = 180.0 / n_leaves
    bar_half = cell_half * bar_cfg["width_ratio"]
    val_half = cell_half * val_cfg["width_ratio"]

    for leaf in range(n_leaves):
        color = colors[data["clade_of_leaf"][leaf]]
        height = bar_cfg["height_min"] + bar_cfg["height_span"] * data["abundance"][leaf]
        _cell(ax, leaf + 0.5, bar_cfg["base"], height, bar_half,
              color, n_leaves, start_deg, bar_cfg["edge_width"])

        value = data["proportion"][leaf]
        face = val_cfg["missing_color"] if np.isnan(value) else cmap(norm(value))
        _cell(ax, leaf + 0.5, val_cfg["base"], val_cfg["height"], val_half,
              face, n_leaves, start_deg, val_cfg["edge_width"])


def _draw_labels(ax, clades, names, n_leaves, start_deg):
    for clade, name in zip(clades, names):
        p_clade = 0.5 * (clade["lo"] + clade["hi"])
        angle_deg = _angle(p_clade, n_leaves, start_deg)
        x, y = _xy(p_clade, STYLE["label_radius"], n_leaves, start_deg)
        ax.text(x, y, name, ha="center", va="center",
                rotation=_tangent_rotation(angle_deg),
                rotation_mode="anchor", color=STYLE["ink"],
                fontsize=10.0)


def _draw_legend(fig, names, colors):
    lax = fig.add_axes(STYLE["legend_rect"])
    lax.set_axis_off()
    lax.text(0.0, 1.025, "分类单元", transform=lax.transAxes,
             ha="left", va="bottom", fontsize=10.5,
             fontweight="bold", color=STYLE["ink"])
    handles = [
        Line2D([0], [0], color=color, lw=1.6, marker="o", markersize=4.6,
               markerfacecolor=color, markeredgecolor="white",
               markeredgewidth=0.5)
        for color in colors
    ]
    lax.legend(handles, names, loc="upper left", bbox_to_anchor=(0.0, 0.995),
               frameon=False, fontsize=9.0, handlelength=1.5,
               handletextpad=0.65, labelspacing=0.62, borderaxespad=0.0)


def _draw_colorbar(fig, cmap):
    cfg = STYLE["value_ring"]
    left, bottom, width, height = STYLE["cbar_rect"]
    cax = fig.add_axes([left, bottom, width, height])
    cax.imshow(np.linspace(0.0, 1.0, 256).reshape(-1, 1), origin="lower",
               aspect="auto", cmap=cmap,
               extent=(0.0, 1.0, cfg["vmin"], cfg["vmax"]))
    cax.set_xticks([])
    cax.set_yticks([cfg["vmin"], 0.2, 0.4, cfg["vmax"]])
    cax.set_yticklabels(["0.0", "0.2", "0.4", "0.6"])
    cax.yaxis.tick_right()
    cax.tick_params(axis="y", length=0, pad=3,
                    labelsize=9.0, colors=STYLE["ink"])
    for spine in cax.spines.values():
        spine.set_color("#B6C0CC")
        spine.set_linewidth(0.6)
    fig.text(left, bottom + height + 0.013, "检出率",
             ha="left", va="bottom", fontsize=10.0,
             color=STYLE["ink"])
    fig.patches.append(Rectangle(
        STYLE["missing_rect"][:2], STYLE["missing_rect"][2],
        STYLE["missing_rect"][3], transform=fig.transFigure,
        facecolor=cfg["missing_color"], edgecolor="none", zorder=4))
    fig.text(left + STYLE["missing_rect"][2] + 0.010,
             STYLE["missing_rect"][1] + STYLE["missing_rect"][3] / 2,
             "未检出", ha="left", va="center",
             fontsize=9.0, color=STYLE["ink"])
    fig.text(left, STYLE["note_y"], "条长 = 丰度",
             ha="left", va="center", fontsize=8.5,
             color=STYLE["muted"])


def draw(fig, data, *, start_angle=None, value_range=None):
    counts = [int(v) for v in data["leaf_counts"]]
    names = [str(v) for v in data["clade_names"]]
    if len(names) != len(counts):
        raise ValueError("clade_names 与 leaf_counts 必须等长")
    colors = data.get("colors") or STYLE["clade_palette"][:len(counts)]
    colors = list(colors)[:len(counts)]
    if len(colors) != len(counts):
        raise ValueError("colors 必须与类群数量一致")
    if any(count < 2 for count in counts):
        raise ValueError("每个类群至少需要 2 个叶节点")

    n_leaves = sum(counts)
    abundance = np.asarray(data["abundance"], float)
    proportion = np.array([np.nan if v is None else float(v)
                           for v in data["proportion"]], float)
    if abundance.size != n_leaves or proportion.size != n_leaves:
        raise ValueError("abundance 与 proportion 的长度必须等于叶节点总数")

    clade_of_leaf = np.repeat(np.arange(len(counts)), counts)
    start_deg = float(start_angle if start_angle is not None else STYLE["start_angle"])

    vmin, vmax = value_range or (STYLE["value_ring"]["vmin"],
                                 STYLE["value_ring"]["vmax"])
    base_cmap = CMAP
    cmap = mpl.colors.LinearSegmentedColormap.from_list(
        "detect_scale",
        base_cmap(np.linspace(STYLE["value_ring"]["cmap_from"],
                              STYLE["value_ring"]["cmap_to"], 256)))
    norm = mpl.colors.Normalize(vmin=vmin, vmax=vmax)

    clades = _hierarchy(counts)
    tree = STYLE["tree"]

    ax = fig.add_axes(STYLE["axes_rect"])
    ax.set_xlim(-STYLE["xlim"], STYLE["xlim"])
    ax.set_ylim(-STYLE["xlim"], STYLE["xlim"])
    ax.set_aspect("equal")
    ax.set_axis_off()

    for clade_idx, clade in enumerate(clades):
        theta1 = _angle(clade["hi"], n_leaves, start_deg)
        theta2 = _angle(clade["lo"], n_leaves, start_deg)
        ax.add_patch(Wedge(
            (0.0, 0.0), 1.005, min(theta1, theta2), max(theta1, theta2),
            width=1.005 - tree["root_radius"],
            facecolor=_tint(colors[clade_idx], tree["tint_depth"]),
            edgecolor="none", zorder=0))

    ax.add_patch(Circle((0.0, 0.0), tree["root_radius"], fill=False,
                        edgecolor="#94A3B8", linewidth=0.7, zorder=2))
    for radius in STYLE["guides"]["radii"]:
        ax.add_patch(Circle((0.0, 0.0), radius, fill=False,
                            edgecolor=STYLE["guides"]["color"],
                            linewidth=STYLE["guides"]["width"], zorder=2))

    _draw_tree(ax, clades, colors, n_leaves, start_deg, tree)

    ring_data = {
        "clade_of_leaf": clade_of_leaf,
        "abundance": abundance,
        "proportion": proportion,
    }
    _draw_rings(ax, ring_data, colors, n_leaves, start_deg, cmap, norm)
    _draw_labels(ax, clades, names, n_leaves, start_deg)
    _draw_legend(fig, names, colors)
    _draw_colorbar(fig, cmap)
    return ax


# ----------------------------------------------------------------------------
# 演示数据
# ----------------------------------------------------------------------------
def demo_data():
    rng = np.random.default_rng(42)
    counts = [18, 17, 15, 8, 14, 13, 11]
    names = [f"类群 {letter}" for letter in "ABCDEFG"]
    n_leaves = sum(counts)

    pos = np.arange(n_leaves, dtype=float)
    abundance = (0.56
                 + 0.28 * np.sin(pos * 0.231 + 0.4)
                 + 0.16 * np.sin(pos * 0.071 + 1.7)
                 + rng.normal(0.0, 0.085, n_leaves))
    abundance = np.clip(abundance, 0.08, 1.00)

    clade_offset = np.repeat([0.10, -0.05, 0.04, 0.13, -0.03, 0.06, -0.07],
                             counts)
    proportion = (0.14 + 0.34 * abundance + clade_offset
                  + rng.normal(0.0, 0.032, n_leaves))
    proportion = np.clip(proportion, 0.02, 0.60)

    missing = rng.choice(n_leaves, size=9, replace=False)
    proportion_out = [round(float(v), 3) for v in proportion]
    for idx in missing:
        proportion_out[int(idx)] = None

    return {
        "clade_names": names,
        "leaf_counts": counts,
        "abundance": [round(float(v), 3) for v in abundance],
        "proportion": proportion_out,
    }


# ----------------------------------------------------------------------------
# 入口
# ----------------------------------------------------------------------------
def main():
    cid = "circular_tree_annotated"
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png")
    )

    fig = plt.figure(figsize=STYLE["figsize"], facecolor="#FFFFFF")
    draw(fig, demo_data())
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
