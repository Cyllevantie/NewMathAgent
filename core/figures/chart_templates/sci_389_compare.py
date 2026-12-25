# -*- coding: utf-8 -*-
"""d00389: Nature composite multi-panel screening statistics figure (1:1 replication)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Ellipse, Rectangle, Polygon
from matplotlib.legend_handler import HandlerPatch
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return exact reference colors by default; switch via NMA_FIG_PALETTE/CMAP hooks."""
    use_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()
                   or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if use_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 5:
            pal = (pal * 3)[:5]
        c_mag = pal[0]
        c_teal = pal[1]
        c_slate = pal[2]
        c_dark = pal[3]
        c_bg_ref = pal[4]
    else:
        c_mag = "#A03474"
        c_teal = "#4A7D93"
        c_slate = "#9AB3BE"
        c_dark = "#413444"
        c_bg_ref = "#D9D8D9"
    cmap = plt.get_cmap(cmap_name) if cmap_name else None
    return c_mag, c_teal, c_slate, c_dark, c_bg_ref, cmap, use_pal


class _SplitSquarePatch(mpatches.Rectangle):
    """Marker class for a diagonally split two-tone legend square."""


class _SplitSquareHandler(HandlerPatch):
    def __init__(self, color_tl, color_br, **kwargs):
        super().__init__(**kwargs)
        self.color_tl = color_tl
        self.color_br = color_br

    def create_artists(self, legend, orig_handle, xdescent, ydescent,
                       width, height, fontsize, trans):
        # Match height nicely to a square centered in legend box
        s = min(width, height) * 1.15
        x0 = xdescent + (width - s) * 0.5
        y0 = ydescent + (height - s) * 0.5
        tri_tl = Polygon([[x0, y0], [x0, y0 + s], [x0 + s, y0 + s]],
                         closed=True, facecolor=self.color_tl, edgecolor="none",
                         transform=trans)
        tri_br = Polygon([[x0, y0], [x0 + s, y0], [x0 + s, y0 + s]],
                         closed=True, facecolor=self.color_br, edgecolor="none",
                         transform=trans)
        return [tri_tl, tri_br]


def _make_tsne_data(seed=42):
    """Synthesize t-SNE coordinates matching panel d cluster topology and point counts."""
    rng = np.random.default_rng(seed)

    # Background cloud (~2400 soft overlapping points)
    clouds = [
        # (cx, cy, sx, sy, angle_deg, n)
        (0.47, 0.49, 0.14, 0.12, -12, 620),   # main central dense core
        (0.68, 0.45, 0.12, 0.09, 10, 420),    # right main wing
        (0.30, 0.36, 0.10, 0.09, 30, 320),    # lower-left bridge to center
        (0.44, 0.25, 0.11, 0.07, -15, 220),   # bottom-mid bridge
        (0.56, 0.16, 0.07, 0.045, 5, 95),     # bottom-center tail lobe
        (0.75, 0.36, 0.08, 0.07, 25, 160),    # lower-right lobe
        (0.84, 0.44, 0.06, 0.05, 0, 90),      # far-right tip
        (0.16, 0.58, 0.065, 0.055, -20, 100), # left mid lobe
        (0.52, 0.87, 0.065, 0.045, 10, 160),  # isolated top cluster
        (0.33, 0.62, 0.07, 0.05, 15, 95),     # upper-left shoulder
        (0.67, 0.58, 0.06, 0.045, -10, 75),   # upper-right shoulder
        (0.155, 0.135, 0.032, 0.055, 18, 70), # background under ellipse
        (0.24, 0.18, 0.045, 0.04, 15, 45),    # small bridge next to ellipse
    ]
    bg_parts = []
    for cx, cy, sx, sy, ang, n in clouds:
        pts = rng.normal(0.0, 1.0, size=(n, 2))
        pts[:, 0] *= sx
        pts[:, 1] *= sy
        th = np.deg2rad(ang)
        rot = np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
        pts = pts @ rot.T + np.array([cx, cy])
        bg_parts.append(pts)
    bg = np.vstack(bg_parts)

    # Extra sparse halo points for realistic Nature t-SNE texture
    halo_idx = rng.choice(len(bg), size=220, replace=False)
    halo = bg[halo_idx] + rng.normal(0.0, 0.028, size=(220, 2))
    bg = np.vstack([bg, halo])
    bg[:, 0] = np.clip(bg[:, 0], 0.03, 0.96)
    bg[:, 1] = np.clip(bg[:, 1], 0.03, 0.96)

    # Hits (32 teal dots)
    hits_ellipse = np.array([
        [0.145, 0.215], [0.152, 0.202], [0.138, 0.194], [0.149, 0.186],
        [0.141, 0.175], [0.157, 0.171], [0.135, 0.165], [0.148, 0.160],
        [0.162, 0.156], [0.140, 0.149], [0.154, 0.146], [0.133, 0.138],
        [0.168, 0.139], [0.147, 0.129], [0.138, 0.118], [0.155, 0.115],
        [0.144, 0.105], [0.160, 0.102], [0.150, 0.092], [0.163, 0.088],
    ])
    hits_scatter = np.array([
        [0.466, 0.858], [0.517, 0.869],  # top cluster (2)
        [0.232, 0.440],                  # left-center
        [0.478, 0.398], [0.498, 0.415],  # center-mid pair
        [0.596, 0.376],                  # center-right
        [0.402, 0.278],                  # lower-mid
        [0.258, 0.168], [0.319, 0.179],  # lower-left outside ellipse
        [0.678, 0.228], [0.832, 0.272],  # lower-right pair
        [0.575, 0.118],                  # bottom-center
    ])
    hits = np.vstack([hits_ellipse, hits_scatter])  # 32 total

    # Binders (26 dark plum dots)
    binders_left = np.array([
        [0.056, 0.495], [0.068, 0.486], [0.075, 0.480],
    ])
    binders_ellipse = np.array([
        [0.142, 0.164], [0.150, 0.152], [0.158, 0.147], [0.166, 0.133],
        [0.142, 0.125], [0.151, 0.120], [0.160, 0.117], [0.168, 0.112],
        [0.145, 0.108], [0.153, 0.104], [0.162, 0.098], [0.170, 0.095],
        [0.148, 0.090], [0.156, 0.086], [0.165, 0.083], [0.172, 0.079],
        [0.151, 0.074], [0.160, 0.071], [0.169, 0.069], [0.156, 0.062],
        [0.165, 0.060], [0.173, 0.058], [0.161, 0.052],
    ])
    binders = np.vstack([binders_left, binders_ellipse])  # 26 total

    return bg, hits, binders


def _draw_matrix_block(ax, rows, col_map, x0, y_top, cell_w, cell_h, row_gap,
                       title, title_y, lw=1.05):
    """Draw a row-separated binary/categorical profile strip matrix."""
    n_cols = len(rows[0][1])
    total_w = n_cols * cell_w
    ax.text(x0 + total_w * 0.5, title_y, title,
            ha="center", va="bottom", fontsize=9.8, color="#111111")

    for r_idx, (row_label, vals) in enumerate(rows):
        y0 = y_top - (r_idx + 1) * cell_h - r_idx * row_gap
        # Row label on the left
        ax.text(x0 - 0.16, y0 + cell_h * 0.5, row_label,
                ha="right", va="center", fontsize=9.0, color="#111111")
        # Individual cells
        for c_idx, v in enumerate(vals):
            fc = col_map.get(v, "#FFFFFF")
            rect = Rectangle((x0 + c_idx * cell_w, y0), cell_w, cell_h,
                             facecolor=fc, edgecolor="#111111", linewidth=lw)
            ax.add_patch(rect)


def build_figure(out_png: Path):
    c_mag, c_teal, c_slate, c_dark, c_bg_ref, cmap, use_pal = _resolve_colors()

    # Calibrated so tight-cropped output matches reference aspect ratio 741x1720 = 0.4308
    fig = plt.figure(figsize=(5.72, 12.05), facecolor="#FFFFFF")

    # Panel letter labels (aligned on the left column)
    panel_labels = [
        ("c", 0.088, 0.960),
        ("d", 0.088, 0.680),
        ("e", 0.088, 0.430),
        ("f", 0.088, 0.228),
    ]
    for ch, px, py in panel_labels:
        fig.text(px, py, ch, fontsize=15.5, fontweight="bold",
                 ha="center", va="center", color="#000000")

    # ------------------------------------------------------------------
    # Panel c: Grouped bar chart (系统耦合等级)
    # ------------------------------------------------------------------
    ax_c = fig.add_axes([0.210, 0.762, 0.680, 0.194])
    cats = ["强耦合", "弱耦合", "无耦合", "未知"]
    hits_pos = np.array([22, 20, 12, 6])   # magenta (> 0)
    hits_zero = np.array([4, 7, 16, 3])    # teal (= 0)

    x = np.arange(len(cats))
    bw = 0.31
    gap = 0.045
    ax_c.bar(x - (bw + gap) * 0.5, hits_zero, width=bw, color=c_teal,
             edgecolor="none", label="命中指标 = 0", zorder=3)
    ax_c.bar(x + (bw + gap) * 0.5, hits_pos, width=bw, color=c_mag,
             edgecolor="none", label="命中指标 > 0", zorder=3)

    # Significance horizontal lines (matching reference exact geometry)
    x_strong_mag = 0 + (bw + gap) * 0.5
    x_weak_mag = 1 + (bw + gap) * 0.5
    x_non_mid = 2.0
    x_unk_mid = 3.0

    ax_c.plot([x_strong_mag, x_non_mid], [22.45, 22.45], color="#111111", lw=0.95, zorder=4)
    ax_c.text(x_non_mid + 0.13, 22.45, "0.001974", va="center", ha="left",
              fontsize=8.6, color="#111111")

    ax_c.plot([x_weak_mag, x_non_mid], [20.90, 20.90], color="#111111", lw=0.95, zorder=4)
    ax_c.text(x_non_mid + 0.13, 20.90, "0.028764", va="center", ha="left",
              fontsize=8.6, color="#111111")

    ax_c.plot([x_non_mid + 0.02, x_unk_mid + 0.02], [17.15, 17.15],
              color="#111111", lw=0.95, zorder=4)
    ax_c.text((x_non_mid + x_unk_mid) * 0.5 + 0.02, 17.65, "0.269064",
              va="bottom", ha="center", fontsize=8.6, color="#111111")

    ax_c.set_title("系统耦合等级", fontsize=10.5, pad=6, color="#111111")
    ax_c.set_xticks(x)
    ax_c.set_xticklabels(cats, fontsize=9.8, color="#111111")
    ax_c.set_yticks([0, 5, 10, 15, 20])
    ax_c.set_yticklabels(["0", "5", "10", "15", "20"], fontsize=9.8, color="#111111")
    ax_c.set_xlim(-0.55, 3.55)
    ax_c.set_ylim(0, 23.8)
    ax_c.tick_params(axis="both", length=4.2, width=0.9, color="#111111", pad=5)
    for sp in ax_c.spines.values():
        sp.set_visible(True)
        sp.set_color("#111111")
        sp.set_linewidth(0.95)

    # Legend below panel c (magenta left, teal right)
    leg_c_handles = [
        Rectangle((0, 0), 1, 1, facecolor=c_mag, edgecolor="none"),
        Rectangle((0, 0), 1, 1, facecolor=c_teal, edgecolor="none"),
    ]
    ax_c.legend(leg_c_handles, ["命中指标 > 0", "命中指标 = 0"],
                loc="upper center", bbox_to_anchor=(0.48, -0.145),
                ncol=2, frameon=False, fontsize=9.8,
                handlelength=1.1, handleheight=1.1, columnspacing=1.3,
                handletextpad=0.55)

    # ------------------------------------------------------------------
    # Panel d: t-SNE embedding scatter with ellipse highlight
    # ------------------------------------------------------------------
    ax_d = fig.add_axes([0.210, 0.445, 0.680, 0.238])
    bg, hits, binders = _make_tsne_data(seed=2025)

    # Background cloud: neutral light grays in default mode; subtle cmap in recolor mode
    if cmap is not None:
        dist = np.hypot(bg[:, 0] - 0.50, bg[:, 1] - 0.48)
        dnorm = np.clip(dist / (dist.max() + 1e-6), 0.15, 0.90)
        ax_d.scatter(bg[:, 0], bg[:, 1], s=48, c=dnorm, cmap=cmap,
                     alpha=0.52, linewidths=0, zorder=1)
    elif use_pal:
        ax_d.scatter(bg[:, 0], bg[:, 1], s=48, color=c_bg_ref,
                     alpha=0.45, linewidths=0, zorder=1)
    else:
        rng_c = np.random.default_rng(7)
        shade_vals = rng_c.uniform(0.81, 0.89, size=len(bg))
        bg_cols = np.column_stack([shade_vals, shade_vals, shade_vals + 0.004,
                                   np.full(len(bg), 0.62)])
        ax_d.scatter(bg[:, 0], bg[:, 1], s=50, c=bg_cols,
                     linewidths=0, zorder=1)

    # Highlighted subsets (teal Hits, dark plum Binders)
    ax_d.scatter(hits[:, 0], hits[:, 1], s=34, color=c_teal,
                 alpha=0.95, linewidths=0, zorder=3, label="命中态 (32)")
    ax_d.scatter(binders[:, 0], binders[:, 1], s=28, color=c_dark,
                 alpha=0.95, linewidths=0, zorder=4, label="结合态 (26)")

    # Magenta encircling ellipse around lower-left cluster
    ell = Ellipse(xy=(0.150, 0.140), width=0.142, height=0.235, angle=18,
                  facecolor="none", edgecolor=c_mag, linewidth=2.1, zorder=5)
    ax_d.add_patch(ell)

    # Legend inside upper-left
    leg_d = ax_d.legend(
        handles=[
            plt.Line2D([0], [0], marker="o", color="none",
                       markerfacecolor=c_dark, markeredgewidth=0,
                       markersize=7.5, label="结合态 (26)"),
            plt.Line2D([0], [0], marker="o", color="none",
                       markerfacecolor=c_teal, markeredgewidth=0,
                       markersize=7.5, label="命中态 (32)"),
        ],
        loc="upper left", bbox_to_anchor=(0.01, 0.985),
        frameon=False, fontsize=9.8, handletextpad=0.35, labelspacing=0.45,
        borderaxespad=0.2
    )
    for t in leg_d.get_texts():
        t.set_color("#111111")

    ax_d.text(0.87, 0.035, "$t$-SNE1", fontsize=10.2, ha="right", va="bottom",
              color="#111111", transform=ax_d.transAxes)
    ax_d.text(0.965, 0.10, "$t$-SNE2", fontsize=10.2, ha="right", va="bottom",
              rotation=90, color="#111111", transform=ax_d.transAxes)

    ax_d.set_xlim(0.0, 1.0)
    ax_d.set_ylim(0.0, 1.0)
    ax_d.set_xticks([])
    ax_d.set_yticks([])
    for sp in ax_d.spines.values():
        sp.set_visible(True)
        sp.set_color("#111111")
        sp.set_linewidth(0.95)

    # ------------------------------------------------------------------
    # Panel e: Log2 half-life / decay period bar chart grouped by module
    # ------------------------------------------------------------------
    ax_e = fig.add_axes([0.300, 0.268, 0.568, 0.118])

    # (group_name, [(sub_label, num_label, log2_height, color), ...])
    groups = [
        ("模块 A", [
            ("基准",    "1", 4.63, c_teal),
            ("变体1",   "2", 3.30, c_mag),
        ]),
        ("模块 B", [
            ("变体1",   "1", 4.54, c_slate),
            ("基准",    "2", 4.26, c_teal),
            ("变体2",   "3", 4.25, c_slate),
            ("变体3",   "4", 3.60, c_mag),
            ("复合3/2", "5", 3.38, c_dark),
            ("变体4",   "6", 3.32, c_mag),
            ("变体5",   "7", 3.04, c_mag),
        ]),
        ("模块 C", [
            ("基准",    "1", 3.62, c_teal),
            ("变体1",   "2", 2.24, c_mag),
        ]),
        ("模块 D", [
            ("基准",    "1", 1.72, c_teal),
            ("变体1",   "2", 1.50, c_mag),
        ]),
    ]

    bar_x = []
    bar_h = []
    bar_c = []
    bar_sub = []
    bar_num = []
    group_centers = []
    sep_xs = []

    cursor = 0.0
    bw_e = 0.78
    step = 0.90
    group_gap = 0.58

    for gi, (gname, items) in enumerate(groups):
        xs_g = []
        for sub_lbl, num_lbl, h_exp, col in items:
            bar_x.append(cursor)
            bar_h.append(2.0 ** h_exp)
            bar_c.append(col)
            bar_sub.append(sub_lbl)
            bar_num.append(num_lbl)
            xs_g.append(cursor)
            cursor += step
        group_centers.append((gname, np.mean(xs_g)))
        if gi < len(groups) - 1:
            sep_xs.append(cursor - step + bw_e * 0.5 + (group_gap + step - bw_e) * 0.5)
            cursor += group_gap

    ax_e.bar(bar_x, bar_h, width=bw_e, color=bar_c, edgecolor="none", zorder=3)
    ax_e.set_yscale("log", base=2)

    # Vertical labels above bars and numeric index labels inside bar bottom
    for bx, bh, sub_lbl, num_lbl in zip(bar_x, bar_h, bar_sub, bar_num):
        ax_e.text(bx, bh * 1.18, sub_lbl, rotation=90, ha="center", va="bottom",
                  fontsize=8.3, color="#111111")
        ax_e.text(bx, 1.16, num_lbl, ha="center", va="bottom",
                  fontsize=8.0, color="#FFFFFF", fontweight="normal", zorder=4)

    # Dashed gray dividers between groups
    sep_color = "#969297" if not use_pal else "#888888"
    for sx in sep_xs:
        ax_e.plot([sx, sx], [1.0, 2.0 ** 6.1], linestyle=(0, (3.2, 2.6)),
                  color=sep_color, linewidth=1.25, zorder=2, clip_on=False)

    ax_e.set_ylim(1.0, 64.0)
    ax_e.set_xlim(bar_x[0] - 0.72, bar_x[-1] + 0.72)
    ax_e.set_yticks([1, 4, 16, 64])
    ax_e.set_yticklabels([r"$2^0$", r"$2^2$", r"$2^4$", r"$2^6$"],
                         fontsize=9.6, color="#111111")
    ax_e.set_ylabel("衰减周期 (h)", fontsize=10.0, color="#111111", labelpad=5)

    ax_e.set_xticks([c for _, c in group_centers])
    ax_e.set_xticklabels([g for g, _ in group_centers], fontsize=9.2, color="#111111")
    ax_e.tick_params(axis="y", length=4.0, width=0.9, color="#111111", pad=4)
    ax_e.tick_params(axis="x", length=4.0, width=0.9, color="#111111", pad=4)

    ax_e.spines["top"].set_visible(False)
    ax_e.spines["right"].set_visible(False)
    ax_e.spines["left"].set_color("#111111")
    ax_e.spines["bottom"].set_color("#111111")
    ax_e.spines["left"].set_linewidth(0.95)
    ax_e.spines["bottom"].set_linewidth(0.95)

    # Legend above right side of panel e (magenta square + split triangle square)
    h_hyper = Rectangle((0, 0), 1, 1, facecolor=c_mag, edgecolor="none")
    h_other = _SplitSquarePatch((0, 0), 1, 1)
    ax_e.legend(
        [h_hyper, h_other], ["高活态", "其他"],
        handler_map={_SplitSquarePatch: _SplitSquareHandler(c_slate, c_dark)},
        loc="upper right", bbox_to_anchor=(1.06, 1.38),
        frameon=False, fontsize=9.8, handlelength=1.15, handleheight=1.15,
        labelspacing=0.45, handletextpad=0.55
    )

    # ------------------------------------------------------------------
    # Panel f: Differentiated response profile matrices
    # ------------------------------------------------------------------
    ax_f = fig.add_axes([0.115, 0.025, 0.805, 0.210])
    ax_f.set_xlim(0.0, 10.6)
    ax_f.set_ylim(0.0, 4.35)
    ax_f.axis("off")

    ax_f.text(5.25, 4.02, "差异化响应谱型", ha="center", va="bottom",
              fontsize=10.3, color="#111111")

    # Color code dictionary: 0 white, 1 magenta, 2 light slate, 3 teal
    col_map = {
        0: "#FFFFFF",
        1: c_mag,
        2: c_slate,
        3: c_teal,
    }

    cw = 0.62
    ch = 0.45
    rgap = 0.21

    # Left block: 模块 B (JD = 1.0), 8 cols x 5 rows
    rows_b = [
        ("1,2,5", [0, 0, 0, 0, 0, 0, 0, 0]),
        ("3",     [0, 0, 2, 2, 0, 0, 0, 0]),
        ("4",     [0, 0, 0, 0, 1, 1, 1, 1]),
        ("6",     [1, 0, 0, 0, 0, 0, 0, 0]),
        ("7",     [0, 1, 0, 0, 0, 0, 0, 0]),
    ]
    _draw_matrix_block(ax_f, rows_b, col_map, x0=0.72, y_top=3.62,
                       cell_w=cw, cell_h=ch, row_gap=rgap,
                       title="模块 B (JD = 1.0)", title_y=3.70, lw=1.05)

    # Top-right block: 模块 C (JD = 0.96), 6 cols x 2 rows
    rows_c = [
        ("1", [0, 3, 3, 0, 0, 0]),
        ("2", [0, 0, 1, 1, 1, 1]),
    ]
    _draw_matrix_block(ax_f, rows_c, col_map, x0=6.45, y_top=3.62,
                       cell_w=cw, cell_h=ch, row_gap=rgap,
                       title="模块 C (JD = 0.96)", title_y=3.70, lw=1.05)

    # Bottom-right block: 模块 D (JD = 0.80), 6 cols x 2 rows
    rows_d = [
        ("1", [0, 3, 3, 0, 3, 0]),
        ("2", [0, 1, 0, 1, 0, 1]),
    ]
    _draw_matrix_block(ax_f, rows_d, col_map, x0=6.45, y_top=1.55,
                       cell_w=cw, cell_h=ch, row_gap=rgap,
                       title="模块 D (JD = 0.80)", title_y=1.63, lw=1.05)

    # Bottom horizontal arrow + label (化合物 -> 候选条件)
    ax_f.annotate("", xy=(5.12, 0.14), xytext=(3.95, 0.14),
                  arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.28",
                                  color="#111111", lw=1.05))
    ax_f.text(5.22, 0.14, "候选条件", ha="left", va="center",
              fontsize=9.8, color="#111111")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = (Path(sys.argv[1]) if len(sys.argv) > 1
               else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png")))
    build_figure(out_png)


if __name__ == "__main__":
    main()
