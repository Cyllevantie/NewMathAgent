"""1:1 Publication-Grade Replication of High-Density Dot Matrix + Linked Annotation Panel.

Original layout reference: Nature Cell Biology style multi-group dot plot
with top bracketed feature groups, left highlight boxes, horizontal sample-size
bar chart, vertical stage brackets with arrows, source annotations, and dual legends.
All labels are desensitized to generic engineering / systems modeling terminology.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.colorbar as mcolorbar
from matplotlib.colors import LinearSegmentedColormap, Normalize
import numpy as np

# Ensure NewMathAgent root is importable for live theme recoloring hook
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path:
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_colormap, get_palette
except Exception:
    def get_palette(name: str = "auto", **_kw):
        return ("#008EFF", "#F27E72", "#C62126", "#6D0D12", "#888888", "#1F2937")

    def get_colormap(name: str | None = None, **_kw):
        return plt.get_cmap("Reds")


# -----------------------------------------------------------------------------
# Typography & global publication styling
# -----------------------------------------------------------------------------
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# -----------------------------------------------------------------------------
# Theme resolution: exact original colors by default, live NMA recoloring on env
# -----------------------------------------------------------------------------
def _resolve_theme():
    orig_cmap = LinearSegmentedColormap.from_list(
        "orig_crimson_seq",
        [
            (0.00, "#FFF5F0"),
            (0.10, "#FDDED0"),
            (0.22, "#FBC1A9"),
            (0.35, "#F79D80"),
            (0.48, "#F47A5C"),
            (0.60, "#F1563F"),
            (0.72, "#E33028"),
            (0.84, "#C62126"),
            (0.92, "#A41E22"),
            (1.00, "#6D0D12"),
        ],
        N=256,
    )

    has_pal_env = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    has_cmap_env = bool(os.environ.get("NMA_FIG_CMAP"))

    if has_pal_env:
        pal = get_palette("auto")
        highlight_blue = pal[0]
        bar_fill = pal[1] if len(pal) > 1 else pal[0]
    else:
        highlight_blue = "#008EFF"
        bar_fill = "#F27E72"

    if has_cmap_env:
        cmap = get_colormap()
    else:
        cmap = orig_cmap

    return cmap, bar_fill, highlight_blue


# -----------------------------------------------------------------------------
# Exact 10 x 15 synthetic dataset matching original visual rhythm & density
# -----------------------------------------------------------------------------
ROW_LABELS = [
    "基准态 S1",
    "初发态 S2",
    "参照态 R1",
    "参照态 R2",
    "目标态 T1",
    "前驱工况 A1",
    "过渡工况 A2",
    "中阶工况 B1",
    "亚稳工况 C1",
    "终稳工况 D1",
]

COL_LABELS = [
    "幅值 F1", "频偏 F2", "模态 F3",
    "增益 F4", "阻尼 F5", "相角 F6", "耦合 F7",
    "脉冲 F8",
    "熵值 F9",
    "谐波 F10", "带宽 F11", "峭度 F12", "偏度 F13", "余量 F14",
    "稳态 F15",
]

# Top bracket definitions: (start_col, end_col, label)
TOP_GROUPS = [
    (0, 2, "初始域"),
    (3, 6, "前驱域 A"),
    (7, 7, "阶 B"),
    (8, 8, "阶 C"),
    (9, 13, "亚稳域"),
    (14, 14, "终态"),
]

# Dot fraction (%) encoding circle area: shape (10, 15)
FRAC = np.array([
    # F1   F2   F3   F4   F5   F6   F7   F8   F9  F10  F11  F12  F13  F14  F15
    [ 90,  94,  88,   0,   8,  20,  14,  28,  70,   4,   2,   3,   5,   0,   2],  # S1
    [ 86,  98,  24,  10,  10,  26,  64,  16,  86,   3,   0,   5,   0,   0,   5],  # S2
    [ 38,  36,  12,  74,  26,  42,  88,  22,  90,  18,   6,  20,   2,   1,  44],  # R1
    [ 46,  58,  20,  88,  42,  72,  70,   1,  86,   8,  10,  10,   6,   4,  18],  # R2
    [  7,  12,  14,  48,  14,  18,  38,   2,  42,  22,  22,  18,  14,   4,  54],  # T1
    [ 28,   6,   6,  66,  44,  78,  92,  86,  92,  42,   2,  48,   3,   1,  16],  # A1
    [ 20,   1,   2,  18,   3,   8,  16,  84,  28,  18,   2,  10,   4,   1,   2],  # A2
    [  2,   2,   2,  32,  20,  38,  42,  10,  50,  54,  40,  22,  12,   6,  22],  # B1
    [  1,   1,   2,   6,   1,   2,   2,   1,   8,  36,  44,  20,  34,  14,  50],  # C1
    [  1,   1,   2,   5,   2,   4,   3,   2,  18,  58,  54,  42,  34,  18,  94],  # D1
], dtype=float)

# Normalized intensity encoding color (0.0 to 2.0): shape (10, 15)
INTENSITY = np.array([
    # F1    F2    F3    F4    F5    F6    F7    F8    F9   F10   F11   F12   F13   F14   F15
    [1.24, 1.95, 1.46, 0.00, 0.12, 0.14, 0.12, 0.16, 0.70, 0.10, 0.10, 0.10, 0.10, 0.00, 0.10],  # S1
    [1.40, 1.99, 0.18, 0.12, 0.12, 0.14, 0.64, 0.16, 1.14, 0.10, 0.00, 0.10, 0.00, 0.00, 0.10],  # S2
    [0.34, 0.42, 0.12, 1.02, 0.18, 0.36, 1.56, 0.18, 1.26, 0.12, 0.10, 0.14, 0.10, 0.10, 0.50],  # R1
    [0.48, 0.78, 0.14, 1.14, 0.22, 0.66, 0.74, 0.10, 1.40, 0.12, 0.12, 0.14, 0.10, 0.10, 0.14],  # R2
    [0.10, 0.12, 0.14, 0.80, 0.12, 0.14, 0.66, 0.10, 0.42, 0.16, 0.14, 0.16, 0.14, 0.10, 0.82],  # T1
    [0.20, 0.12, 0.10, 0.60, 0.30, 0.98, 1.68, 1.80, 1.46, 0.24, 0.10, 0.32, 0.10, 0.10, 0.14],  # A1
    [0.28, 0.10, 0.10, 0.18, 0.10, 0.12, 0.18, 1.94, 0.36, 0.20, 0.10, 0.12, 0.10, 0.10, 0.10],  # A2
    [0.10, 0.10, 0.10, 0.24, 0.14, 0.38, 0.46, 0.10, 0.74, 0.56, 0.42, 0.16, 0.14, 0.10, 0.16],  # B1
    [0.10, 0.10, 0.10, 0.10, 0.10, 0.10, 0.10, 0.10, 0.12, 0.46, 0.74, 0.24, 0.48, 0.12, 1.18],  # C1
    [0.10, 0.10, 0.10, 0.10, 0.10, 0.10, 0.10, 0.10, 0.16, 0.88, 0.92, 0.62, 0.40, 0.18, 1.99],  # D1
], dtype=float)

# Sample size counts for the linked right-hand bar chart
POP_SIZES = np.array([88, 36, 1380, 165, 28, 5200, 5600, 14500, 2100, 1350], dtype=float)
POP_LABELS = ["88", "36", "1.4k", "165", "28", "5.2k", "5.6k", "14.5k", "2.1k", "1.4k"]


def _frac_to_size_pt2(frac: np.ndarray | float) -> np.ndarray | float:
    """Map percentage fraction (0..100) to scatter marker area in pt^2."""
    return np.asarray(frac, dtype=float) * 2.55


def build_figure() -> plt.Figure:
    cmap, bar_fill, highlight_blue = _resolve_theme()
    norm = Normalize(vmin=0.0, vmax=2.0)

    # Exact aspect ratio 1567 / 720 = 2.1764
    fig = plt.figure(figsize=(10.88, 5.0), dpi=240, facecolor="#FFFFFF")

    # Tight, high-impact matrix footprint matching original visual scale
    mat_left, mat_bot, mat_w, mat_h = 0.248, 0.238, 0.422, 0.602
    mat_right = mat_left + mat_w
    mat_top = mat_bot + mat_h

    ax_mat = fig.add_axes([mat_left, mat_bot, mat_w, mat_h])
    ax_mat.set_facecolor("#FFFFFF")

    n_rows, n_cols = FRAC.shape
    xs, ys = np.meshgrid(np.arange(n_cols), np.arange(n_rows))

    mask = FRAC > 0.0
    sizes = _frac_to_size_pt2(FRAC[mask])
    colors = cmap(norm(INTENSITY[mask]))

    ax_mat.scatter(
        xs[mask],
        ys[mask],
        s=sizes,
        c=colors,
        edgecolors="#161616",
        linewidths=0.78,
        zorder=3,
    )

    # Match exact outer frame padding of original matrix
    ax_mat.set_xlim(-0.76, n_cols - 1 + 0.76)
    ax_mat.set_ylim(n_rows - 1 + 0.96, -0.96)

    ax_mat.set_xticks(np.arange(n_cols))
    ax_mat.set_xticklabels(COL_LABELS, rotation=90, fontsize=9.8, color="#111111")
    ax_mat.set_yticks(np.arange(n_rows))
    ax_mat.set_yticklabels(ROW_LABELS, fontsize=10.1, color="#111111")

    ax_mat.tick_params(
        axis="x", which="major", direction="out", length=5.0, width=0.95,
        color="#1A1A1A", pad=4.5, bottom=True, top=False,
    )
    ax_mat.tick_params(
        axis="y", which="major", direction="out", length=5.0, width=0.95,
        color="#1A1A1A", pad=5.5, left=True, right=False,
    )

    for spine in ("top", "bottom", "left", "right"):
        ax_mat.spines[spine].set_visible(True)
        ax_mat.spines[spine].set_color("#1A1A1A")
        ax_mat.spines[spine].set_linewidth(0.95)

    # Draw once so coordinate conversion is exact
    fig.canvas.draw()

    # -------------------------------------------------------------------------
    # Right-linked horizontal bar chart (Sample size)
    # -------------------------------------------------------------------------
    bar_left = mat_right + 0.006
    bar_w = 0.056
    ax_bar = fig.add_axes([bar_left, mat_bot, bar_w, mat_h])
    ax_bar.set_facecolor("none")

    y_pos = np.arange(n_rows)
    ax_bar.barh(
        y_pos,
        POP_SIZES,
        height=0.60,
        color=bar_fill,
        edgecolor="#111111",
        linewidth=1.3,
        align="center",
        zorder=3,
    )
    ax_bar.set_ylim(ax_mat.get_ylim())
    ax_bar.set_xlim(0, 14500 * 1.15)
    ax_bar.axis("off")

    for i, (val, lbl) in enumerate(zip(POP_SIZES, POP_LABELS)):
        # Small offset keeping text cleanly separated from bar border
        x_txt = max(val, 220) + 950
        ax_bar.text(
            x_txt,
            i,
            lbl,
            ha="left",
            va="center",
            fontsize=9.6,
            color="#111111",
        )

    # -------------------------------------------------------------------------
    # Full-figure overlay axis for brackets, highlight boxes, titles & annotations
    # -------------------------------------------------------------------------
    ax_ov = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False, zorder=5)
    ax_ov.set_xlim(0.0, 1.0)
    ax_ov.set_ylim(0.0, 1.0)
    ax_ov.set_xticks([])
    ax_ov.set_yticks([])

    def data_x_to_fig(dx: float) -> float:
        x0, x1 = ax_mat.get_xlim()
        return mat_left + (dx - x0) / (x1 - x0) * mat_w

    def data_y_to_fig(dy: float) -> float:
        y_bot, y_top = ax_mat.get_ylim()  # inverted: y_bot=9.96, y_top=-0.96
        return mat_bot + (y_bot - dy) / (y_bot - y_top) * mat_h

    # Panel letter & main title (top-left, crisp original hierarchy)
    ax_ov.text(
        0.042, 0.903, "i",
        ha="center", va="center",
        fontsize=20.5, fontweight="bold", color="#000000",
    )
    ax_ov.text(
        0.150, 0.901, "多阶段工况响应",
        ha="center", va="center",
        fontsize=12.4, color="#111111",
    )

    # Top feature-group brackets
    bracket_y = mat_top + 0.024
    bracket_h = 0.017
    for c0, c1, glabel in TOP_GROUPS:
        xl = data_x_to_fig(c0 - 0.30)
        xr = data_x_to_fig(c1 + 0.30)
        ax_ov.plot(
            [xl, xl, xr, xr],
            [bracket_y - bracket_h, bracket_y, bracket_y, bracket_y - bracket_h],
            color="#1F1F1F",
            lw=0.95,
            solid_capstyle="butt",
        )
        g_fs = 9.1 if c0 == c1 and c0 in (7, 8) else 9.6
        ax_ov.text(
            0.5 * (xl + xr), bracket_y + 0.012, glabel,
            ha="center", va="bottom",
            fontsize=g_fs, color="#111111",
        )

    # Left highlight boxes: black box (rows 2–3) & blue box (row 4)
    # Snugly wraps row labels + matrix rows with clean left margin
    box_x0 = 0.132
    box_x1 = mat_right - 0.0004

    y_r2_top = data_y_to_fig(1.48)
    y_r3_bot = data_y_to_fig(3.50)
    y_r4_top = data_y_to_fig(3.57)
    y_r4_bot = data_y_to_fig(4.48)

    ref_rect = mpatches.Rectangle(
        (box_x0, y_r3_bot),
        box_x1 - box_x0,
        y_r2_top - y_r3_bot,
        facecolor="none",
        edgecolor="#111111",
        linewidth=1.2,
        zorder=6,
    )
    ax_ov.add_patch(ref_rect)
    ax_ov.text(
        box_x0 - 0.012, 0.5 * (y_r2_top + y_r3_bot), "参考基准",
        ha="right", va="center",
        fontsize=10.6, color="#111111",
    )

    blue_rect = mpatches.Rectangle(
        (box_x0, y_r4_bot),
        box_x1 - box_x0,
        y_r4_top - y_r4_bot,
        facecolor="none",
        edgecolor=highlight_blue,
        linewidth=1.5,
        zorder=6,
    )
    ax_ov.add_patch(blue_rect)
    ax_ov.text(
        box_x0 - 0.012, 0.5 * (y_r4_top + y_r4_bot), "目标工况",
        ha="right", va="center",
        fontsize=10.6, color=highlight_blue,
    )

    # Right column headers (generous clean spacing matching original)
    hdr_y = mat_top + 0.025
    ax_ov.text(0.708, hdr_y, "样本量", ha="center", va="bottom", fontsize=11.4, color="#111111")
    ax_ov.text(0.812, hdr_y, "周期阶段", ha="center", va="bottom", fontsize=11.4, color="#111111")
    ax_ov.text(0.918, hdr_y, "来源分组", ha="center", va="bottom", fontsize=11.4, color="#111111")

    # Right-hand vertical brackets + arrow + stage text (ample gap right of 14.5k)
    bx = 0.774
    arm = 0.014
    arrow_x1 = 0.854
    bracket_specs = [
        (data_y_to_fig(2.43), data_y_to_fig(-0.32), "12–19"),
        (data_y_to_fig(3.48), data_y_to_fig(2.58),  "4–6"),
        (data_y_to_fig(4.48), data_y_to_fig(3.58),  "5–13"),
        (data_y_to_fig(9.48), data_y_to_fig(4.62),  "12–19"),
    ]
    for yb, yt, stage_txt in bracket_specs:
        ax_ov.plot(
            [bx - arm, bx, bx, bx - arm],
            [yb, yb, yt, yt],
            color="#111111",
            lw=1.2,
            solid_capstyle="butt",
        )
        ym = 0.5 * (yb + yt)
        ax_ov.annotate(
            "",
            xy=(arrow_x1, ym),
            xytext=(bx, ym),
            arrowprops=dict(
                arrowstyle="-|>", color="#111111", lw=1.1,
                mutation_scale=11, shrinkA=0, shrinkB=0,
            ),
        )
        ax_ov.text(
            0.5 * (bx + arrow_x1) - 0.002,
            ym + 0.012,
            stage_txt,
            ha="center",
            va="bottom",
            fontsize=9.7,
            color="#111111",
        )

    # Right-hand source group text descriptions
    src_x = 0.863
    ax_ov.text(
        src_x, 0.5 * (data_y_to_fig(2.43) + data_y_to_fig(-0.32)),
        "主系统台架\n(初阶 + 早期)",
        ha="left", va="center", fontsize=9.7, linespacing=1.35, color="#111111",
    )
    ax_ov.text(
        src_x, 0.5 * (data_y_to_fig(4.48) + data_y_to_fig(2.58)),
        "子回路 A\n子回路 B\n(本研究)",
        ha="left", va="center", fontsize=9.7, linespacing=1.25, color="#111111",
    )
    ax_ov.text(
        src_x, 0.5 * (data_y_to_fig(9.48) + data_y_to_fig(4.62)),
        "主系统台架\n(后期稳态)",
        ha="left", va="center", fontsize=9.7, linespacing=1.35, color="#111111",
    )

    # -------------------------------------------------------------------------
    # Bottom-right dual legends: horizontally aligned bottom baselines
    # -------------------------------------------------------------------------
    # Legend 1: Fraction dot-size
    leg1_cx = 0.772
    ax_ov.text(
        leg1_cx, 0.194,
        "组内样本\n特征占比",
        ha="center", va="center", fontsize=10.8, linespacing=1.2, color="#111111",
    )

    ax_leg_sz = fig.add_axes([0.703, 0.095, 0.138, 0.056], frameon=False)
    ax_leg_sz.set_xlim(0.55, 5.50)
    ax_leg_sz.set_ylim(-0.75, 0.55)
    ax_leg_sz.set_xticks([])
    ax_leg_sz.set_yticks([])

    frac_levels = [20, 40, 60, 80, 100]
    lx_pos = [1.0, 1.84, 2.77, 3.80, 4.94]
    ax_leg_sz.scatter(
        lx_pos,
        [0.10] * 5,
        s=[_frac_to_size_pt2(f) for f in frac_levels],
        color="#8A8A8A",
        edgecolors="#161616",
        linewidths=0.78,
        clip_on=False,
    )
    for xp, fl in zip(lx_pos, frac_levels):
        ax_leg_sz.text(
            xp, -0.47, f"{fl}",
            ha="center", va="top", fontsize=9.4, color="#111111",
        )

    # Legend 2: Continuous colorbar for normalized mean intensity
    cb_left, cb_bot, cb_w, cb_h = 0.862, 0.112, 0.112, 0.036
    ax_ov.text(
        cb_left + 0.5 * cb_w, 0.194,
        "对数归一化\n平均强度",
        ha="center", va="center", fontsize=10.8, linespacing=1.2, color="#111111",
    )
    ax_cb = fig.add_axes([cb_left, cb_bot, cb_w, cb_h])
    cb = mcolorbar.ColorbarBase(ax_cb, cmap=cmap, norm=norm, orientation="horizontal")
    cb.set_ticks([0, 1, 2])
    cb.set_ticklabels(["0", "1", "2"])
    cb.ax.tick_params(labelsize=9.6, length=0, pad=5, colors="#111111")
    for sp in cb.ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#1A1A1A")
        sp.set_linewidth(0.95)

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "pilot_d03.png"
    )
    out_file = Path(out_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(str(out_file), dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
