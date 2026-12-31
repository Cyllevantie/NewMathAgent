# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import FancyArrowPatch, Polygon
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme():
    """Return heatmap cmap, bar color, sphere tint RGB, and plane line color."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact original palette extracted from source image (brighter white center, vivid orange & clean blue)
    orig_stops = [
        (0.00, "#241E72"),
        (0.16, "#5860F5"),
        (0.32, "#8EB8F2"),
        (0.42, "#CFE8F2"),
        (0.48, "#F8FCFC"),
        (0.52, "#FFFFFF"),
        (0.57, "#FFF3DC"),
        (0.66, "#F3DAB5"),
        (0.76, "#F2A864"),
        (0.88, "#EE7030"),
        (1.00, "#BE2A04"),
    ]
    orig_cmap = mcolors.LinearSegmentedColormap.from_list("orig_div", orig_stops, N=256)
    bar_color = "#1B2CE6"
    sphere_base = (0.17, 0.17, 0.18)
    plane_tint = "#FFFFFF"

    has_discrete = bool(env_pal or env_custom)
    has_cmap = bool(env_cmap)

    if has_cmap:
        cmap = plt.get_cmap(env_cmap)
        bar_color = mcolors.to_hex(cmap(0.12))
        sphere_base = tuple(float(c) for c in cmap(0.80)[:3])
        if has_discrete:
            pal = get_palette("auto")
            if len(pal) >= 1:
                bar_color = pal[0]
            if len(pal) >= 2:
                sphere_base = mcolors.to_rgb(pal[1])
    elif has_discrete:
        pal = get_palette("auto")
        c_neg = pal[0]
        c_pos = pal[1] if len(pal) > 1 else pal[0]
        c_mid = "#FAFBF9"
        c_neg_dark = tuple(max(0.0, v * 0.55) for v in mcolors.to_rgb(c_neg))
        c_pos_dark = tuple(max(0.0, v * 0.65) for v in mcolors.to_rgb(c_pos))
        cmap = mcolors.LinearSegmentedColormap.from_list(
            "pal_div",
            [
                (0.00, c_neg_dark),
                (0.24, c_neg),
                (0.48, c_mid),
                (0.76, c_pos),
                (1.00, c_pos_dark),
            ],
            N=256,
        )
        bar_color = c_neg
        sphere_base = mcolors.to_rgb(c_pos)
    else:
        cmap = orig_cmap

    return cmap, bar_color, sphere_base, plane_tint


def _make_sphere_rgba(size=240, base_rgb=(0.19, 0.19, 0.20)):
    """Render a smooth shaded glossy 3D sphere as an RGBA array."""
    lin = np.linspace(-1.0, 1.0, size)
    xx, yy = np.meshgrid(lin, lin[::-1])
    r2 = xx * xx + yy * yy
    mask = r2 <= 1.0

    zz = np.zeros_like(r2)
    zz[mask] = np.sqrt(np.clip(1.0 - r2[mask], 0.0, 1.0))

    # Light direction (upper-right-front)
    lx, ly, lz = 0.42, 0.52, 0.74
    lnorm = np.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / lnorm, ly / lnorm, lz / lnorm

    ndotl = np.clip(xx * lx + yy * ly + zz * lz, 0.0, 1.0)
    # Half vector for Blinn-Phong specular (view = (0, 0, 1))
    hx, hy, hz = lx, ly, lz + 1.0
    hnorm = np.sqrt(hx * hx + hy * hy + hz * hz)
    ndoth = np.clip((xx * hx + yy * hy + zz * hz) / hnorm, 0.0, 1.0)

    ambient = 0.36
    diffuse = 0.90 * ndotl
    spec_broad = 0.32 * (ndoth ** 6)
    spec_tight = 0.56 * (ndoth ** 22)
    rim = 0.14 * np.power(1.0 - np.clip(zz, 0.0, 1.0), 2.5) * np.clip(-yy + 0.35, 0.0, 1.0)

    base = np.array(base_rgb, dtype=float)
    rgba = np.zeros((size, size, 4), dtype=float)
    for c in range(3):
        val = base[c] * (ambient + diffuse + rim) + spec_broad + spec_tight
        rgba[..., c] = np.clip(val, 0.0, 1.0)

    # Soft anti-aliased edge
    rr = np.sqrt(r2)
    alpha = np.clip((1.0 - rr) / 0.025, 0.0, 1.0)
    rgba[..., 3] = alpha
    return rgba


def _draw_axis_arrow(ax, x0, y0, x1, y1, lw=1.45, color="#111111", zorder=2, head_scale=11.0):
    arr = FancyArrowPatch(
        (x0, y0),
        (x1, y1),
        arrowstyle="-|>",
        mutation_scale=head_scale,
        linewidth=lw,
        color=color,
        shrinkA=0,
        shrinkB=0,
        zorder=zorder,
    )
    ax.add_patch(arr)


def _draw_panel_a_left(ax, plane_tint="#FFFFFF"):
    ax.set_xlim(-1.12, 1.12)
    ax.set_ylim(-0.88, 1.02)
    ax.axis("off")

    # Background 3D tripod axes emanating from behind the plane center
    _draw_axis_arrow(ax, 0.0, 0.0, 0.0, 0.80, lw=1.55, zorder=1, head_scale=11.5)
    _draw_axis_arrow(ax, 0.0, 0.0, -0.78, -0.45, lw=1.55, zorder=1, head_scale=11.5)
    _draw_axis_arrow(ax, 0.0, 0.0, 0.78, -0.45, lw=1.55, zorder=1, head_scale=11.5)

    # Tilted parallelogram (low-d subspace plane)
    p00 = np.array([-0.68, -0.01])  # left
    p10 = np.array([0.04, -0.50])   # bottom
    p11 = np.array([0.67, -0.01])   # right
    p01 = np.array([-0.03, 0.41])   # top

    poly = Polygon(
        [p00, p10, p11, p01],
        closed=True,
        facecolor=plane_tint,
        edgecolor="#222222",
        linewidth=0.75,
        zorder=3,
    )
    ax.add_patch(poly)

    # Fine wireframe grid inside the plane
    n_grid = 24
    ts = np.linspace(0.0, 1.0, n_grid + 1)
    for t in ts[1:-1]:
        a1 = (1 - t) * p00 + t * p10
        b1 = (1 - t) * p01 + t * p11
        ax.plot([a1[0], b1[0]], [a1[1], b1[1]], color="#3A3A3A", lw=0.45, zorder=4)

        a2 = (1 - t) * p00 + t * p01
        b2 = (1 - t) * p10 + t * p11
        ax.plot([a2[0], b2[0]], [a2[1], b2[1]], color="#3A3A3A", lw=0.45, zorder=4)

    # Curved pointer arrow & label
    pointer = FancyArrowPatch(
        (0.41, 0.41),
        (0.11, 0.17),
        connectionstyle="arc3,rad=0.22",
        arrowstyle="-|>",
        mutation_scale=11.0,
        linewidth=1.4,
        color="#111111",
        zorder=6,
    )
    ax.add_patch(pointer)
    ax.text(
        0.35, 0.46, "低维\n特征空间",
        fontsize=11.2, color="#111111", ha="left", va="bottom", linespacing=1.18, zorder=6,
    )

    # Axis labels
    ax.text(0.0, 0.85, "维度 3", fontsize=11.4, color="#111111", ha="center", va="bottom")
    ax.text(-0.80, -0.49, "维度 1", fontsize=11.4, color="#111111", ha="center", va="top")
    ax.text(0.80, -0.49, "维度 2", fontsize=11.4, color="#111111", ha="center", va="top")


def _draw_panel_a_right(ax, sphere_base=(0.19, 0.19, 0.20)):
    ax.set_xlim(-1.12, 1.12)
    ax.set_ylim(-0.88, 1.02)
    ax.axis("off")

    # 3D tripod axes meeting visibly at origin
    _draw_axis_arrow(ax, 0.0, -0.02, 0.0, 0.80, lw=1.55, zorder=2, head_scale=11.5)
    _draw_axis_arrow(ax, 0.0, -0.02, -0.78, -0.46, lw=1.55, zorder=2, head_scale=11.5)
    _draw_axis_arrow(ax, 0.0, -0.02, 0.78, -0.46, lw=1.55, zorder=2, head_scale=11.5)

    sphere_rgba = _make_sphere_rgba(size=240, base_rgb=sphere_base)

    # 7 spheres placed around the 3D tripod matching the source composition
    spheres = [
        (0.00, 0.20, 0.155, 5),     # on vertical axis above origin
        (0.40, 0.40, 0.155, 4),     # floating upper right
        (-0.57, -0.08, 0.155, 4),   # far left above axis 1
        (-0.22, -0.29, 0.155, 5),   # mid-left below axis 1
        (-0.37, -0.46, 0.155, 6),   # bottom-left near tip of axis 1
        (0.21, -0.17, 0.155, 5),    # mid-right near axis 2
        (0.57, -0.14, 0.155, 5),    # far right above axis 2
    ]
    for cx, cy, rad, zord in spheres:
        ax.imshow(
            sphere_rgba,
            extent=[cx - rad, cx + rad, cy - rad, cy + rad],
            zorder=zord,
            interpolation="bilinear",
            aspect="auto",
        )

    # Axis labels
    ax.text(0.0, 0.85, "维度 3", fontsize=11.4, color="#111111", ha="center", va="bottom")
    ax.text(-0.80, -0.49, "维度 1", fontsize=11.4, color="#111111", ha="center", va="top")
    ax.text(0.80, -0.49, "维度 2", fontsize=11.4, color="#111111", ha="center", va="top")


def _synth_region_data(rng, n_rows, n_cols=36, region="AM"):
    """Synthesize realistic response matrix (n_rows x 36) and column mean vector."""
    mat = rng.normal(0.0, 0.12, size=(n_rows, n_cols))

    # Row-wise subtle baseline modulation
    row_mod = rng.normal(0.0, 0.045, size=(n_rows, 1))
    mat += row_mod

    # Column group index slices (6 groups x 6 instances = 36 columns)
    g1 = slice(0, 6)    # 已知甲类模式
    g2 = slice(6, 12)   # 未知甲类模式
    g3 = slice(12, 18)  # 已知乙类模式
    g4 = slice(18, 24)  # 未知乙类模式
    g5 = slice(24, 30)  # 已知背景对象
    g6 = slice(30, 36)  # 未知背景对象

    y_frac = np.linspace(0.0, 1.0, n_rows)[:, None]

    if region == "AM":
        # Progressive selectivity toward bottom with clean white upper area
        mat[:, g1] += rng.normal(0.01, 0.15, size=(n_rows, 6)) * (0.4 + 0.7 * y_frac)
        mat[:, g2] += (0.03 + 0.72 * np.power(y_frac, 1.35)) + rng.normal(0.0, 0.21, (n_rows, 6))
        mat[:, g3] += (0.01 + 0.34 * np.power(y_frac, 1.50)) + rng.normal(0.0, 0.19, (n_rows, 6))
        mat[:, g4] += (0.01 + 0.90 * np.power(y_frac, 1.70)) + rng.normal(0.0, 0.20, (n_rows, 6))
        mat[:, g5] += (-0.01 - 0.10 * y_frac) + rng.normal(0.0, 0.11, (n_rows, 6))
        mat[:, g6] += (-0.01 - 0.10 * y_frac) + rng.normal(0.0, 0.11, (n_rows, 6))

        # Sparse high-contrast speckles in upper portion
        upper_mask = rng.random((45, n_cols)) < 0.09
        mat[:45][upper_mask] += rng.choice([-0.58, 0.62], size=int(upper_mask.sum()))

        # Distinct horizontal outlier row around row 102 (matching original)
        row_idx = 101
        alt = rng.choice([-0.92, -0.68, 0.52, 0.85], size=n_cols, p=[0.38, 0.25, 0.17, 0.20])
        mat[row_idx, :] = alt

        # Bottom band suppression for object groups (rows 142..150)
        mat[141:, 24:36] = -0.64 + rng.normal(0.0, 0.15, size=(n_rows - 141, 12))
        mat[141:, 6:24] += 0.20

        # Column summary bars closely matching AM
        means = np.array([
            0.00, 0.02, -0.01, 0.00, 0.01, 0.03,
            0.07, 0.08, 0.09, 0.10, 0.07, 0.06,
            0.03, 0.06, 0.07, 0.04, 0.09, 0.08,
            0.12, 0.16, 0.18, 0.15, 0.19, 0.12,
            -0.06, -0.05, -0.06, -0.07, -0.05, -0.06,
            -0.06, -0.05, -0.05, -0.04, -0.05, -0.05,
        ])

    elif region == "PR":
        mat[:, g1] += rng.normal(0.00, 0.16, size=(n_rows, 6))
        mat[:, g2] += (0.03 + 0.42 * np.power(y_frac, 1.25)) + rng.normal(0.0, 0.24, (n_rows, 6))
        mat[:, g3] += (0.01 + 0.28 * np.power(y_frac, 1.55)) + rng.normal(0.0, 0.22, (n_rows, 6))
        mat[:, g4] += (0.01 + 0.72 * np.power(y_frac, 2.15)) + rng.normal(0.0, 0.24, (n_rows, 6))
        mat[:, g5] += (-0.02 - 0.12 * y_frac) + rng.normal(0.0, 0.13, (n_rows, 6))
        mat[:, g6] += (-0.02 - 0.12 * y_frac) + rng.normal(0.0, 0.13, (n_rows, 6))

        # Sparse high-contrast speckles in top rows
        top_mask = rng.random((22, n_cols)) < 0.20
        mat[:22][top_mask] += rng.choice([-0.72, 0.68], size=int(top_mask.sum()))
        # Subtle dark blue strip around row 10
        mat[9, :18] = rng.choice([-0.86, -0.35, 0.12], size=18, p=[0.45, 0.35, 0.20])
        # Bottom edge blue speckles in object columns
        mat[-5:, 24:36] = -0.45 + rng.normal(0.0, 0.20, size=(5, 12))
        mat[-4:, 12:24] += 0.34

        means = np.array([
            0.00, 0.01, -0.01, 0.00, 0.01, 0.02,
            0.06, 0.08, 0.10, 0.09, 0.08, 0.06,
            0.01, 0.02, 0.02, 0.07, 0.05, 0.04,
            0.03, 0.08, 0.08, 0.09, 0.07, 0.05,
            -0.06, -0.06, -0.05, -0.04, -0.04, -0.05,
            -0.05, -0.04, -0.04, -0.05, -0.05, -0.05,
        ])

    else:  # TP
        mat[:, g1] += rng.normal(0.03, 0.18, size=(n_rows, 6)) * (0.4 + 0.7 * y_frac)
        mat[:, g2] += (0.04 + 0.64 * np.power(y_frac, 1.15)) + rng.normal(0.0, 0.23, (n_rows, 6))
        mat[:, g3] += (0.02 + 0.52 * np.power(y_frac, 1.10)) + rng.normal(0.0, 0.22, (n_rows, 6))
        mat[:, g4] += (0.03 + 0.66 * np.power(y_frac, 1.25)) + rng.normal(0.0, 0.23, (n_rows, 6))
        mat[:, g5] += (-0.02 - 0.24 * np.power(y_frac, 1.40)) + rng.normal(0.0, 0.15, (n_rows, 6))
        mat[:, g6] += (-0.02 - 0.22 * np.power(y_frac, 1.40)) + rng.normal(0.0, 0.15, (n_rows, 6))

        # Horizontal striping / band texture characteristic of dense row stack
        stripes = rng.normal(0.0, 0.12, size=(n_rows, 1))
        mat[:, 6:24] += stripes
        # Stronger top-band speckles
        top_mask = rng.random((55, n_cols)) < 0.11
        mat[:55][top_mask] += rng.choice([-0.58, 0.60], size=int(top_mask.sum()))
        # Stronger blue-indigo bottom rows in object columns
        mat[-18:, 24:36] -= 0.20

        means = np.array([
            0.04, 0.05, 0.01, 0.00, 0.03, 0.13,
            0.14, 0.12, 0.09, 0.15, 0.13, 0.12,
            0.10, 0.14, 0.12, 0.13, 0.21, 0.15,
            0.14, 0.16, 0.14, 0.15, 0.14, 0.13,
            -0.09, -0.09, -0.08, -0.09, -0.08, -0.08,
            -0.10, -0.09, -0.08, -0.08, -0.08, -0.09,
        ])

    # Enhance sparse crisp cell-like contrast matching Nature heatmap
    spike_mask = rng.random(mat.shape) < 0.075
    mat[spike_mask] *= 1.40
    mat = np.clip(mat, -0.98, 0.98)
    return mat, means


def main():
    rng = np.random.default_rng(20261226)
    cmap, bar_color, sphere_base, plane_tint = _resolve_theme()

    # Exact aspect ratio 1063 / 1216 = 0.8742
    fig = plt.figure(figsize=(8.6, 9.838), facecolor="#FFFFFF")

    # Invisible corner anchors to preserve exact bounding-box aspect ratio
    fig.text(0.0, 0.0, ".", color="#FFFFFF", alpha=0.0, fontsize=1)
    fig.text(1.0, 1.0, ".", color="#FFFFFF", alpha=0.0, fontsize=1)

    # Panel letters
    fig.text(0.042, 0.962, "a", fontsize=17, fontweight="bold", color="#000000", ha="left", va="top")
    fig.text(0.042, 0.666, "c", fontsize=17, fontweight="bold", color="#000000", ha="left", va="top")

    # Top row: 3D conceptual diagrams
    ax_a1 = fig.add_axes([0.115, 0.682, 0.405, 0.295])
    _draw_panel_a_left(ax_a1, plane_tint=plane_tint)

    ax_a2 = fig.add_axes([0.545, 0.682, 0.405, 0.295])
    _draw_panel_a_right(ax_a2, sphere_base=sphere_base)

    # Bottom row: three aligned heatmaps + summary barplots
    # Upright vertical CJK labels ensure zero AABB overlap and high legibility
    categories = [
        "\n".join("已知甲类模式"),
        "\n".join("未知甲类模式"),
        "\n".join("已知乙类模式"),
        "\n".join("未知乙类模式"),
        "\n".join("已知背景对象"),
        "\n".join("未知背景对象"),
    ]
    cat_centers = np.array([2.5, 8.5, 14.5, 20.5, 26.5, 32.5])

    specs = [
        {
            "key": "AM",
            "title": "区域 A",
            "n_rows": 150,
            "yticks": [50, 100, 150],
            "ylabel": "单元编号",
            "bar_ylim": (-0.24, 0.26),
            "bar_yticks": [-0.2, 0.0, 0.2],
            "bar_ytick_labels": ["−0.2", "0", "0.2"],
            "x0": 0.180,
        },
        {
            "key": "PR",
            "title": "区域 P",
            "n_rows": 175,
            "yticks": [50, 100, 150],
            "ylabel": None,
            "bar_ylim": (-0.125, 0.135),
            "bar_yticks": [-0.1, 0.0, 0.1],
            "bar_ytick_labels": ["−0.1", "0", "0.1"],
            "x0": 0.460,
        },
        {
            "key": "TP",
            "title": "区域 T",
            "n_rows": 268,
            "yticks": [50, 100, 150, 200, 250],
            "ylabel": None,
            "bar_ylim": (-0.24, 0.26),
            "bar_yticks": [-0.2, 0.0, 0.2],
            "bar_ytick_labels": ["−0.2", "0", "0.2"],
            "x0": 0.740,
        },
    ]

    col_w = 0.214
    hm_bottom = 0.205
    hm_h = 0.432
    bar_bottom = 0.138
    bar_h = 0.058

    for sp in specs:
        mat, means = _synth_region_data(rng, sp["n_rows"], n_cols=36, region=sp["key"])

        # Heatmap axis
        ax_hm = fig.add_axes([sp["x0"], hm_bottom, col_w, hm_h])
        ax_hm.imshow(
            mat,
            aspect="auto",
            interpolation="nearest",
            cmap=cmap,
            vmin=-0.95,
            vmax=0.95,
            extent=[-0.5, 35.5, sp["n_rows"] + 0.5, 0.5],
        )
        ax_hm.set_title(sp["title"], fontsize=12.0, color="#111111", pad=7)
        ax_hm.set_yticks(sp["yticks"])
        ax_hm.set_yticklabels([str(v) for v in sp["yticks"]], fontsize=10.5, color="#111111")
        ax_hm.set_xticks([])
        if sp["ylabel"]:
            ax_hm.set_ylabel(sp["ylabel"], fontsize=11.5, color="#111111", labelpad=5)

        ax_hm.spines["top"].set_visible(False)
        ax_hm.spines["right"].set_visible(False)
        ax_hm.spines["left"].set_linewidth(1.35)
        ax_hm.spines["bottom"].set_linewidth(1.35)
        ax_hm.spines["left"].set_color("#111111")
        ax_hm.spines["bottom"].set_color("#111111")
        ax_hm.tick_params(axis="y", length=3.8, width=1.15, color="#111111", pad=3)

        # Barplot axis directly below heatmap
        ax_bar = fig.add_axes([sp["x0"], bar_bottom, col_w, bar_h])
        xs = np.arange(36)
        ax_bar.bar(xs, means, width=0.72, color=bar_color, edgecolor="none", zorder=3)
        ax_bar.axhline(0.0, color="#666666", lw=0.65, zorder=2)
        ax_bar.set_xlim(-0.5, 35.5)
        ax_bar.set_ylim(*sp["bar_ylim"])
        ax_bar.set_yticks(sp["bar_yticks"])
        ax_bar.set_yticklabels(sp["bar_ytick_labels"], fontsize=10.2, color="#111111")
        ax_bar.set_xticks(cat_centers)
        ax_bar.set_xticklabels(
            categories,
            rotation=0,
            ha="center",
            va="top",
            fontsize=9.4,
            linespacing=1.10,
            color="#111111",
        )

        ax_bar.spines["top"].set_visible(False)
        ax_bar.spines["right"].set_visible(False)
        ax_bar.spines["bottom"].set_visible(False)
        ax_bar.spines["left"].set_linewidth(1.35)
        ax_bar.spines["left"].set_color("#111111")
        ax_bar.tick_params(axis="y", length=3.2, width=1.05, color="#111111", pad=3)
        ax_bar.tick_params(axis="x", length=0, pad=5)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
