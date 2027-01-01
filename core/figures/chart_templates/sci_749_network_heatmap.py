# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import ListedColormap
from matplotlib.patches import FancyBboxPatch, Circle, Arc, FancyArrowPatch, Rectangle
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


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def _draw_node(ax, x, y, r, color, label, fontsize=10.5, text_color="white"):
    circ = Circle((x, y), r, facecolor=color, edgecolor="none", zorder=5)
    ax.add_patch(circ)
    ax.text(
        x, y, label,
        ha="center", va="center",
        fontsize=fontsize, color=text_color,
        fontweight="normal", zorder=6,
    )


def _draw_tbar_line(ax, p0, p1, offset_vec, r0, r1, color="#111111", lw=1.35, bar_len=0.032):
    p0 = np.asarray(p0, dtype=float)
    p1 = np.asarray(p1, dtype=float)
    d = p1 - p0
    L = np.hypot(d[0], d[1])
    u = d / L
    n = np.array([-u[1], u[0]])
    s = p0 + u * (r0 + 0.032) + n * offset_vec
    e = p1 - u * (r1 + 0.038) + n * offset_vec
    ax.plot([s[0], e[0]], [s[1], e[1]], color=color, lw=lw, solid_capstyle="butt", zorder=3)
    b0 = e - n * bar_len
    b1 = e + n * bar_len
    ax.plot([b0[0], b1[0]], [b0[1], b1[1]], color=color, lw=lw * 1.15, solid_capstyle="butt", zorder=4)


def _draw_self_loop(ax, cx, cy, r, angle_deg, loop_r=0.088, color="#111111", lw=1.35):
    """Draw a clean outward self-activation loop with arrowhead."""
    th = np.deg2rad(angle_deg)
    lx = cx + (r + loop_r * 0.85) * np.cos(th)
    ly = cy + (r + loop_r * 0.85) * np.sin(th)
    start_ang = angle_deg - 135
    end_ang = angle_deg + 135
    angs = np.linspace(np.deg2rad(start_ang), np.deg2rad(end_ang), 80)
    xs = lx + loop_r * np.cos(angs)
    ys = ly + loop_r * np.sin(angs)
    ax.plot(xs, ys, color=color, lw=lw, solid_capstyle="round", zorder=3)
    # Arrowhead at the end of the arc
    dx = xs[-1] - xs[-3]
    dy = ys[-1] - ys[-3]
    arrow = FancyArrowPatch(
        (xs[-4], ys[-4]), (xs[-1] + dx * 0.35, ys[-1] + dy * 0.35),
        arrowstyle="-|>,head_length=3.3,head_width=2.1",
        color=color, lw=0.0, mutation_scale=1.0, zorder=4,
    )
    ax.add_patch(arrow)


def _draw_truth_table(ax, inputs, col_labels, plus_color="#0099CC", header_text="输入"):
    nrows, ncols = inputs.shape
    ax.set_xlim(0, ncols)
    ax.set_ylim(0, nrows)
    ax.invert_yaxis()
    ax.axis("off")

    # Header titles
    ax.text(
        ncols / 2.0, -0.82 if nrows == 4 else -1.18, header_text,
        ha="center", va="bottom", fontsize=9.8, color="#111111",
    )
    for c, lbl in enumerate(col_labels):
        ax.text(
            c + 0.5, -0.18 if nrows == 4 else -0.22, lbl,
            ha="center", va="bottom", fontsize=9.4, color="#111111",
        )

    # Top and bottom black borders + thin gray internal row separators
    ax.plot([0, ncols], [0, 0], color="#222222", lw=0.95, clip_on=False)
    ax.plot([0, ncols], [nrows, nrows], color="#222222", lw=0.95, clip_on=False)
    for r in range(1, nrows):
        ax.plot([0.04, ncols - 0.04], [r, r], color="#8C8C8C", lw=0.65)

    for r in range(nrows):
        for c in range(ncols):
            val = inputs[r, c]
            if val == 1:
                ax.text(
                    c + 0.5, r + 0.5, "+",
                    ha="center", va="center",
                    fontsize=12.5, fontweight="bold", color=plus_color,
                )
            else:
                ax.text(
                    c + 0.5, r + 0.5, "–",
                    ha="center", va="center",
                    fontsize=11.5, fontweight="bold", color="#222222",
                )


def _draw_heatmap_table(ax, cax, data, col_labels, cmap, vmin, vmax,
                        cb_ticks, cb_tick_labels, sci_text, header_text="输出",
                        cb_label="输出 (a.u.)"):
    nrows, ncols = data.shape
    im = ax.imshow(
        data, cmap=cmap, vmin=vmin, vmax=vmax,
        aspect="auto", interpolation="nearest",
    )
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_edgecolor("#444444")
        spine.set_linewidth(0.75)

    # Internal grid lines
    for r in range(1, nrows):
        ax.axhline(r - 0.5, color="#666666", lw=0.55)
    for c in range(1, ncols):
        ax.axvline(c - 0.5, color="#666666", lw=0.55)

    # Headers
    ax.text(
        (ncols - 1) / 2.0, -0.5 - (0.82 if nrows == 4 else 1.18), header_text,
        ha="center", va="bottom", fontsize=9.8, color="#111111", clip_on=False,
    )
    for c, lbl in enumerate(col_labels):
        ax.text(
            c, -0.5 - (0.18 if nrows == 4 else 0.22), lbl,
            ha="center", va="bottom", fontsize=9.4, color="#111111", clip_on=False,
        )

    # Colorbar
    cbar = plt.colorbar(im, cax=cax)
    cbar.set_ticks(cb_ticks)
    cbar.set_ticklabels(cb_tick_labels)
    cbar.ax.tick_params(labelsize=8.2, length=2.2, pad=2.0, width=0.7)
    cbar.outline.set_linewidth(0.6)
    cbar.outline.set_edgecolor("#444444")
    cax.text(
        0.5, 1.055 if nrows == 4 else 1.045, sci_text,
        transform=cax.transAxes, ha="center", va="bottom",
        fontsize=8.3, color="#111111",
    )
    cbar.set_label(cb_label, fontsize=8.8, labelpad=3.5, color="#111111")


def main():
    recolor_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    recolor_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal = pal + pal
        c_x1, c_x2, c_x3, c_x4 = pal[0], pal[1], pal[2], pal[3]
        c_y1, c_y2, c_y3 = pal[4], pal[5], pal[6]
        c_plus = pal[0]
        c_b_blue, c_b_green, c_b_red = pal[0], pal[1], pal[2]
        c_b_black = "#141414"
        c_d_left, c_d_right = pal[1], pal[4]
        # Build recolored RGB channels for panel C
        rgb_b = _hex_to_rgb(pal[0])
        rgb_g = _hex_to_rgb(pal[1])
        rgb_r = _hex_to_rgb(pal[2])
    else:
        c_x1 = "#5A8694"
        c_x2 = "#9AB862"
        c_x3 = "#1E6049"
        c_x4 = "#3A82AD"
        c_y1 = "#9C3325"
        c_y2 = "#E69F45"
        c_y3 = "#A36B93"
        c_plus = "#0099CC"
        c_b_blue = "#1F207A"
        c_b_green = "#4EA818"
        c_b_red = "#F50A0A"
        c_b_black = "#000000"
        c_d_left = "#F7A600"
        c_d_right = "#C06350"
        rgb_b = rgb_g = rgb_r = None

    if recolor_cmap:
        hm_cmap = plt.get_cmap(recolor_cmap)
    elif recolor_pal:
        hm_cmap = plt.get_cmap("magma")
    else:
        hm_cmap = plt.get_cmap("YlGnBu")

    # Match reference image aspect ratio 1800 x 1481 (AR = 1.2154)
    fig = plt.figure(figsize=(10.0, 8.2278), facecolor="#FFFFFF")

    # Invisible corner anchors so bbox_inches="tight" preserves exact aspect ratio
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    ax_anchor.set_xlim(0, 1)
    ax_anchor.set_ylim(0, 1)
    ax_anchor.axis("off")
    ax_anchor.scatter([0.0005, 0.9995], [0.0005, 0.9995], s=1.0, color="#FFFFFF", alpha=0.01)

    # Panel labels (A-G)
    label_kw = dict(fontsize=13.0, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.010, 0.985, "A", **label_kw)
    fig.text(0.320, 0.985, "B", **label_kw)
    fig.text(0.635, 0.985, "C", **label_kw)
    fig.text(0.010, 0.642, "D", **label_kw)
    fig.text(0.478, 0.642, "E", **label_kw)
    fig.text(0.010, 0.322, "F", **label_kw)
    fig.text(0.478, 0.322, "G", **label_kw)

    # =========================================================================
    # Panel A: Winner-take-all network diagram
    # =========================================================================
    ax_a = fig.add_axes([0.025, 0.665, 0.285, 0.315])
    ax_a.set_xlim(0.0, 1.25)
    ax_a.set_ylim(0.0, 1.15)
    ax_a.set_aspect("equal")
    ax_a.axis("off")

    p_x1 = (0.31, 0.99)
    p_x2 = (0.94, 0.99)
    p_y3 = (0.625, 0.77)
    p_y1 = (0.31, 0.56)
    p_y2 = (0.94, 0.56)
    r_in = 0.088
    r_out = 0.102

    # Vertical connectors X1->Y1, X2->Y2
    ax_a.plot([p_x1[0], p_x1[0]], [p_x1[1] - r_in - 0.02, p_y1[1] + r_out + 0.02], color="#111111", lw=1.35, zorder=2)
    ax_a.text(p_x1[0] - 0.05, 0.78, "1", ha="right", va="center", fontsize=10.0, color="#111111")
    ax_a.plot([p_x2[0], p_x2[0]], [p_x2[1] - r_in - 0.02, p_y2[1] + r_out + 0.02], color="#111111", lw=1.35, zorder=2)
    ax_a.text(p_x2[0] + 0.05, 0.78, "1", ha="left", va="center", fontsize=10.0, color="#111111")

    # Mutual inhibition pairs
    for a_pt, b_pt, ra, rb in [
        (p_y1, p_y3, r_out, r_out),
        (p_y2, p_y3, r_out, r_out),
        (p_y1, p_y2, r_out, r_out),
    ]:
        _draw_tbar_line(ax_a, a_pt, b_pt, 0.023, ra, rb)
        _draw_tbar_line(ax_a, b_pt, a_pt, 0.023, rb, ra)

    # Self-activation loops
    _draw_self_loop(ax_a, p_y3[0], p_y3[1], r_out, angle_deg=90, loop_r=0.068)
    _draw_self_loop(ax_a, p_y1[0], p_y1[1], r_out, angle_deg=180, loop_r=0.068)
    _draw_self_loop(ax_a, p_y2[0], p_y2[1], r_out, angle_deg=0, loop_r=0.068)

    # Nodes
    _draw_node(ax_a, p_x1[0], p_x1[1], r_in, c_x1, "$X_1$", fontsize=11.0)
    _draw_node(ax_a, p_x2[0], p_x2[1], r_in, c_x2, "$X_2$", fontsize=11.0)
    _draw_node(ax_a, p_y3[0], p_y3[1], r_out, c_y3, "$Y_3$", fontsize=11.5)
    _draw_node(ax_a, p_y1[0], p_y1[1], r_out, c_y1, "$Y_1$", fontsize=11.5)
    _draw_node(ax_a, p_y2[0], p_y2[1], r_out, c_y2, "$Y_2$", fontsize=11.5)

    # Vertical lines into dashed box
    ax_a.plot([p_y1[0], p_y1[0]], [p_y1[1] - r_out - 0.015, 0.34], color="#111111", lw=1.15, zorder=2)
    ax_a.plot([p_y2[0], p_y2[0]], [p_y2[1] - r_out - 0.015, 0.34], color="#111111", lw=1.15, zorder=2)

    wta_box = FancyBboxPatch(
        (0.145, 0.165), 0.96, 0.175,
        boxstyle="round,pad=0.0,rounding_size=0.06",
        facecolor="none", edgecolor="#222222",
        linestyle=(0, (4.0, 2.5)), linewidth=1.2, zorder=3,
    )
    ax_a.add_patch(wta_box)
    ax_a.text(0.625, 0.252, "赢者通吃模块", ha="center", va="center", fontsize=10.2, fontweight="bold", color="#111111")

    ax_a.plot([0.625, 0.625], [0.165, 0.105], color="#111111", lw=1.15, zorder=2)
    ax_a.text(0.625, 0.055, "输出", ha="center", va="center", fontsize=10.0, color="#111111")

    # =========================================================================
    # Panel B: Theoretical 2D decision boundary (8x8)
    # =========================================================================
    # 0: Blue (Y3), 1: Green (Y2), 2: Red (Y1), 3: Black (Tie)
    grid_b = np.array([
        [0, 0, 0, 0, 2, 2, 2, 2],  # y = 0
        [0, 0, 0, 0, 2, 2, 2, 2],  # y = 0.1
        [0, 0, 0, 0, 2, 2, 2, 2],  # y = 0.2
        [0, 0, 0, 3, 2, 2, 2, 2],  # y = 0.4
        [1, 1, 1, 1, 3, 2, 2, 2],  # y = 0.8
        [1, 1, 1, 1, 1, 3, 2, 2],  # y = 1.6
        [1, 1, 1, 1, 1, 1, 3, 2],  # y = 3.2
        [1, 1, 1, 1, 1, 1, 1, 3],  # y = 6.4
    ], dtype=int)
    cmap_b = ListedColormap([c_b_blue, c_b_green, c_b_red, c_b_black])

    ax_b = fig.add_axes([0.392, 0.728, 0.212, 0.258])
    ax_b.imshow(grid_b, cmap=cmap_b, origin="lower", vmin=-0.5, vmax=3.5, interpolation="nearest", aspect="equal")
    ticks_b = ["0", "0.1", "0.2", "0.4", "0.8", "1.6", "3.2", "6.4"]
    ax_b.set_xticks(np.arange(8))
    ax_b.set_xticklabels(ticks_b, fontsize=9.2, rotation=45, ha="right", rotation_mode="anchor")
    ax_b.set_yticks(np.arange(8))
    ax_b.set_yticklabels(ticks_b, fontsize=9.2, rotation=45, ha="right", va="center", rotation_mode="anchor")
    ax_b.tick_params(length=3.5, width=0.9, pad=3.5)
    for spine in ax_b.spines.values():
        spine.set_linewidth(0.8)
        spine.set_edgecolor("#222222")
    ax_b.set_xlabel("$X_1$ 输入速率 (单位/s)", fontsize=9.8, labelpad=2.0)
    ax_b.set_ylabel("$X_2$ 输入速率 (单位/s)", fontsize=9.8, labelpad=1.0)

    # =========================================================================
    # Panel C: Experimental 2D response heatmap (6x6 RGB)
    # =========================================================================
    hex_c = [
        ["#182078", "#281E78", "#401A70", "#9C0A46", "#D00534", "#E8020A"],  # y = 0
        ["#1D327A", "#282A7A", "#481878", "#A80D58", "#D8082E", "#EE0404"],  # y = 20
        ["#1F6A7E", "#1F4A7C", "#481E80", "#B40B48", "#E40E1C", "#F20A04"],  # y = 40
        ["#32986A", "#2D8878", "#456E78", "#D43E28", "#E8280E", "#F42404"],  # y = 80
        ["#54AA44", "#56AC48", "#6E9C32", "#B27E1E", "#E24E06", "#F43E04"],  # y = 160
        ["#6AB83C", "#6BB83E", "#7CB832", "#9AB02C", "#DA780E", "#EC5804"],  # y = 320
    ]
    img_c = np.zeros((6, 6, 3), dtype=float)
    for r in range(6):
        for c in range(6):
            base = _hex_to_rgb(hex_c[r][c])
            if recolor_pal:
                # Re-express original (R=Y1, G=Y2, B=Y3) weights onto the new palette
                w_r, w_g, w_b = base[0], base[1], base[2]
                w_sum = max(w_r + w_g + w_b, 1e-6)
                mixed = (w_r * rgb_r + w_g * rgb_g + w_b * rgb_b) / w_sum
                img_c[r, c] = np.clip(mixed * 1.12, 0.0, 1.0)
            else:
                img_c[r, c] = base

    ax_c = fig.add_axes([0.712, 0.728, 0.212, 0.258])
    ax_c.imshow(img_c, origin="lower", interpolation="nearest", aspect="equal")
    # Crisp white theoretical decision boundary lines
    ax_c.plot([-0.5, 2.5], [2.5, 2.5], color="#FFFFFF", lw=1.9, zorder=4)
    ax_c.plot([2.5, 2.5], [-0.5, 2.5], color="#FFFFFF", lw=1.9, zorder=4)
    ax_c.plot([2.5, 5.5], [2.5, 5.5], color="#FFFFFF", lw=1.9, zorder=4)
    ticks_c = ["0", "20", "40", "80", "160", "320"]
    ax_c.set_xticks(np.arange(6))
    ax_c.set_xticklabels(ticks_c, fontsize=9.2, rotation=45, ha="right", rotation_mode="anchor")
    ax_c.set_yticks(np.arange(6))
    ax_c.set_yticklabels(ticks_c, fontsize=9.2, rotation=45, ha="right", va="center", rotation_mode="anchor")
    ax_c.tick_params(length=3.5, width=0.9, pad=3.5)
    for spine in ax_c.spines.values():
        spine.set_linewidth(0.8)
        spine.set_edgecolor("#222222")
    ax_c.set_xlabel("$X_1$ 输入配置 (a.u.)", fontsize=9.8, labelpad=2.0)
    ax_c.set_ylabel("$X_2$ 输入配置 (a.u.)", fontsize=9.8, labelpad=1.0)

    # =========================================================================
    # Panel D: Dual-axis scaling curve
    # =========================================================================
    ax_d = fig.add_axes([0.098, 0.405, 0.268, 0.212])
    ax_d2 = ax_d.twinx()

    sizes = np.array([2, 3, 4, 5, 6, 7, 8, 9])
    delta_wl = np.array([1.028, 0.692, 0.520, 0.415, 0.345, 0.295, 0.258, 0.230])
    n_terms = np.array([210, 505, 880, 1325, 1850, 2435, 3075, 3745])

    ax_d.plot(sizes, delta_wl, color=c_d_left, lw=2.3, marker="o", markersize=5.4, zorder=4)
    ax_d2.plot(sizes, n_terms, color=c_d_right, lw=2.3, marker="o", markersize=5.4, zorder=3)

    ax_d.set_xlim(1.72, 9.28)
    ax_d.set_ylim(0.0, 1.075)
    ax_d.set_xticks(sizes)
    ax_d.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_d.tick_params(axis="x", labelsize=9.2, length=3.5, width=0.9)
    ax_d.tick_params(axis="y", labelsize=9.2, length=3.5, width=0.9, colors="#111111")
    ax_d.set_xlabel("比较器规模", fontsize=10.2, fontweight="bold", labelpad=4.0)
    ax_d.set_ylabel("Δ(胜出, 落败) (a.u.)", fontsize=10.0, fontweight="bold", color=c_d_left, labelpad=4.0)
    ax_d.text(0.0, 1.025, "1e-5", transform=ax_d.transAxes, ha="left", va="bottom", fontsize=8.8, color="#111111")

    ax_d2.set_ylim(0, 3920)
    ax_d2.set_yticks([0, 1000, 2000, 3000])
    ax_d2.tick_params(axis="y", labelsize=9.2, length=3.5, width=0.9, colors="#111111")
    ax_d2.set_ylabel("耦合交互项数", fontsize=10.0, fontweight="bold", color=c_d_right, labelpad=6.0)

    ax_d.spines["top"].set_visible(False)
    ax_d2.spines["top"].set_visible(False)
    for sp in ("bottom", "left"):
        ax_d.spines[sp].set_linewidth(0.9)
        ax_d.spines[sp].set_edgecolor("#222222")
    ax_d2.spines["right"].set_linewidth(0.9)
    ax_d2.spines["right"].set_edgecolor("#222222")
    ax_d2.spines["left"].set_visible(False)
    ax_d2.spines["bottom"].set_visible(False)

    # =========================================================================
    # Panel E: 2-input classifier
    # =========================================================================
    ax_en = fig.add_axes([0.488, 0.355, 0.270, 0.275])
    ax_en.set_xlim(0.0, 1.35)
    ax_en.set_ylim(0.0, 1.25)
    ax_en.set_aspect("equal")
    ax_en.axis("off")

    ax_en.text(0.675, 1.19, "双输入分类器", ha="center", va="center", fontsize=10.0, color="#111111")

    ex1, ex2 = (0.45, 0.96), (0.87, 0.96)
    ey1, ey2, ey3 = (0.24, 0.56), (0.66, 0.56), (1.08, 0.56)
    r_es, r_eb = 0.080, 0.112

    # Edges with exact weight labels
    e_edges = [
        (ex1, ey1, "0.6", (0.26, 0.79)),
        (ex1, ey3, "0.4", (0.525, 0.76)),
        (ex2, ey2, "0.6", (0.745, 0.875)),
        (ex2, ey3, "0.4", (1.05, 0.83)),
    ]
    for p0, p1, wtxt, lp in e_edges:
        ax_en.plot([p0[0], p1[0]], [p0[1], p1[1]], color="#222222", lw=0.95, zorder=2)
        ax_en.text(lp[0], lp[1], wtxt, ha="center", va="center", fontsize=9.2, color="#111111")

    _draw_node(ax_en, ex1[0], ex1[1], r_es, c_x1, "$X_1$", fontsize=9.8)
    _draw_node(ax_en, ex2[0], ex2[1], r_es, c_x2, "$X_2$", fontsize=9.8)
    _draw_node(ax_en, ey1[0], ey1[1], r_eb, c_y1, "$Y_1$", fontsize=11.0)
    _draw_node(ax_en, ey2[0], ey2[1], r_eb, c_y2, "$Y_2$", fontsize=11.0)
    _draw_node(ax_en, ey3[0], ey3[1], r_eb, c_y3, "$Y_3$", fontsize=11.0)

    for px, eq in [(ey1[0], "0.6$X_1$"), (ey2[0], "0.6$X_2$"), (ey3[0], "0.4$X_1$+0.4$X_2$")]:
        ax_en.plot([px, px], [0.43, 0.28], color="#222222", lw=0.85, zorder=2)
        ax_en.text(px, 0.21, eq, ha="center", va="center", fontsize=9.2, color="#111111")

    ax_en.text(0.675, 0.045, "320 个状态量，2563 个 ODE 项", ha="center", va="center",
               fontsize=9.2, style="italic", color="#222222")

    # Panel E truth table & heatmap
    in_e = np.array([[0, 0], [1, 0], [0, 1], [1, 1]], dtype=int)
    hm_e = np.array([
        [0.05, 0.05, 0.05],
        [4.20, 0.05, 0.05],
        [0.05, 4.20, 0.05],
        [0.05, 0.05, 7.00],
    ])
    ax_ei = fig.add_axes([0.758, 0.422, 0.055, 0.138])
    ax_eh = fig.add_axes([0.819, 0.422, 0.085, 0.138])
    ax_ec = fig.add_axes([0.920, 0.422, 0.011, 0.112])
    _draw_truth_table(ax_ei, in_e, ["$X_1$", "$X_2$"], plus_color=c_plus)
    _draw_heatmap_table(
        ax_eh, ax_ec, hm_e, ["$Y_1$", "$Y_2$", "$Y_3$"],
        cmap=hm_cmap, vmin=0.0, vmax=7.0,
        cb_ticks=[0, 2, 4, 6], cb_tick_labels=["0", "2", "4", "6"],
        sci_text="1e-6",
    )

    # =========================================================================
    # Panel F: Y1 = (X1 OR X3) AND NOT X2
    # =========================================================================
    ax_fn = fig.add_axes([0.012, 0.010, 0.242, 0.285])
    ax_fn.set_xlim(0.0, 1.15)
    ax_fn.set_ylim(0.0, 1.28)
    ax_fn.set_aspect("equal")
    ax_fn.axis("off")

    ax_fn.text(0.575, 1.20, "$Y_1$ = ($X_1$ 或 $X_3$) 且 非 $X_2$", ha="center", va="center",
               fontsize=9.6, color="#111111")

    fx1, fx2, fx3 = (0.28, 0.92), (0.58, 0.92), (0.88, 0.92)
    fy1, fy2 = (0.37, 0.49), (0.79, 0.49)
    r_fs, r_fb = 0.072, 0.118

    f_edges = [
        (fx1, fy1, "1", (0.25, 0.72)),
        (fx2, fy2, "4", (0.57, 0.76)),
        (fx3, fy1, "1", (0.86, 0.73)),
    ]
    for p0, p1, wtxt, lp in f_edges:
        ax_fn.plot([p0[0], p1[0]], [p0[1], p1[1]], color="#222222", lw=0.95, zorder=2)
        ax_fn.text(lp[0], lp[1], wtxt, ha="center", va="center", fontsize=9.2, color="#111111")

    _draw_node(ax_fn, fx1[0], fx1[1], r_fs, c_x1, "$X_1$", fontsize=9.6)
    _draw_node(ax_fn, fx2[0], fx2[1], r_fs, c_x2, "$X_2$", fontsize=9.6)
    _draw_node(ax_fn, fx3[0], fx3[1], r_fs, c_x3, "$X_3$", fontsize=9.6)
    _draw_node(ax_fn, fy1[0], fy1[1], r_fb, c_y1, "$Y_1$", fontsize=11.0)
    _draw_node(ax_fn, fy2[0], fy2[1], r_fb, c_y2, "$Y_2$", fontsize=11.0)

    for px, eq in [(fy1[0], "$X_1$+$X_3$"), (fy2[0], "4$X_2$")]:
        ax_fn.plot([px, px], [0.35, 0.22], color="#222222", lw=0.85, zorder=2)
        ax_fn.text(px, 0.16, eq, ha="center", va="center", fontsize=9.2, color="#111111")

    ax_fn.text(0.575, 0.035, "307 个状态量，2502 个 ODE 项", ha="center", va="center",
               fontsize=9.1, style="italic", color="#222222")

    in_f = np.array([
        [0, 0, 0],
        [0, 0, 1],
        [0, 1, 0],
        [1, 0, 0],
        [0, 1, 1],
        [1, 0, 1],
        [1, 1, 0],
        [1, 1, 1],
    ], dtype=int)
    hm_f = np.array([
        [0.03, 0.03],
        [0.65, 0.03],
        [0.03, 1.38],
        [0.65, 0.03],
        [0.03, 1.36],
        [1.38, 0.03],
        [0.03, 1.36],
        [0.03, 1.24],
    ])
    ax_fi = fig.add_axes([0.252, 0.025, 0.068, 0.240])
    ax_fh = fig.add_axes([0.326, 0.025, 0.056, 0.240])
    ax_fc = fig.add_axes([0.398, 0.025, 0.011, 0.185])
    _draw_truth_table(ax_fi, in_f, ["$X_1$", "$X_2$", "$X_3$"], plus_color=c_plus)
    _draw_heatmap_table(
        ax_fh, ax_fc, hm_f, ["$Y_1$", "$Y_2$"],
        cmap=hm_cmap, vmin=0.0, vmax=1.42,
        cb_ticks=[0.00, 0.25, 0.50, 0.75, 1.00, 1.25],
        cb_tick_labels=["0.00", "0.25", "0.50", "0.75", "1.00", "1.25"],
        sci_text="1e-5",
    )

    # =========================================================================
    # Panel G: Y1 = Any 2 Out of 3 (with "hidden" unit)
    # =========================================================================
    ax_gn = fig.add_axes([0.486, 0.010, 0.272, 0.285])
    ax_gn.set_xlim(0.0, 1.32)
    ax_gn.set_ylim(0.0, 1.28)
    ax_gn.set_aspect("equal")
    ax_gn.axis("off")

    ax_gn.text(0.56, 1.20, "$Y_1$ = 三中取二", ha="center", va="center",
               fontsize=9.8, color="#111111")

    gx1, gx2, gx3, gx4 = (0.16, 0.92), (0.45, 0.92), (0.76, 0.92), (1.07, 0.92)
    gy1, gy2 = (0.41, 0.49), (0.77, 0.49)
    r_gs, r_gb = 0.070, 0.116

    g_edges = [
        (gx1, gy1, "2", (0.17, 0.72)),
        (gx2, gy1, "2", (0.355, 0.76)),
        (gx3, gy1, "2", (0.58, 0.78)),
        (gx4, gy2, "3", (0.87, 0.76)),
    ]
    for p0, p1, wtxt, lp in g_edges:
        ax_gn.plot([p0[0], p1[0]], [p0[1], p1[1]], color="#222222", lw=0.95, zorder=2)
        ax_gn.text(lp[0], lp[1], wtxt, ha="center", va="center", fontsize=9.2, color="#111111")

    _draw_node(ax_gn, gx1[0], gx1[1], r_gs, c_x1, "$X_1$", fontsize=9.6)
    _draw_node(ax_gn, gx2[0], gx2[1], r_gs, c_x2, "$X_2$", fontsize=9.6)
    _draw_node(ax_gn, gx3[0], gx3[1], r_gs, c_x3, "$X_3$", fontsize=9.6)
    _draw_node(ax_gn, gx4[0], gx4[1], r_gs, c_x4, "$X_4$", fontsize=9.6)
    _draw_node(ax_gn, gy1[0], gy1[1], r_gb, c_y1, "$Y_1$", fontsize=11.0)
    _draw_node(ax_gn, gy2[0], gy2[1], r_gb, c_y2, "$Y_2$", fontsize=11.0)

    # "hidden" unit annotation with curved arrow
    ax_gn.text(1.07, 1.168, "“隐藏”单元", ha="center", va="center", fontsize=9.2, color="#111111")
    arr_h = FancyArrowPatch(
        (1.095, 1.105), (1.09, 1.00),
        connectionstyle="arc3,rad=-0.28",
        arrowstyle="-|>,head_length=3.6,head_width=2.3",
        color="#111111", lw=1.0, zorder=4,
    )
    ax_gn.add_patch(arr_h)

    for px, eq in [(gy1[0], "2$X_1$+2$X_2$+2$X_3$"), (gy2[0], "3$X_4$")]:
        ax_gn.plot([px, px], [0.35, 0.22], color="#222222", lw=0.85, zorder=2)
        ax_gn.text(px, 0.16, eq, ha="center", va="center", fontsize=9.0, color="#111111")

    ax_gn.text(0.58, 0.035, "184 个状态量，1460 个 ODE 项", ha="center", va="center",
               fontsize=9.1, style="italic", color="#222222")

    hm_g = np.array([
        [0.05, 0.90],
        [0.05, 0.22],
        [0.05, 0.22],
        [0.05, 0.22],
        [1.56, 0.05],
        [1.56, 0.05],
        [1.56, 0.05],
        [2.34, 0.05],
    ])
    ax_gi = fig.add_axes([0.760, 0.025, 0.068, 0.240])
    ax_gh = fig.add_axes([0.834, 0.025, 0.056, 0.240])
    ax_gc = fig.add_axes([0.906, 0.025, 0.011, 0.185])
    _draw_truth_table(ax_gi, in_f, ["$X_1$", "$X_2$", "$X_3$"], plus_color=c_plus)
    _draw_heatmap_table(
        ax_gh, ax_gc, hm_g, ["$Y_1$", "$Y_2$"],
        cmap=hm_cmap, vmin=0.0, vmax=2.40,
        cb_ticks=[0.0, 0.5, 1.0, 1.5, 2.0],
        cb_tick_labels=["0.0", "0.5", "1.0", "1.5", "2.0"],
        sci_text="1e-5",
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
