# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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


def _resolve_colors():
    """Return 3 colors (bottom dark, middle mid, top light/warm)."""
    default_colors = ["#218D8B", "#75B4B7", "#F3BE7F"]
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            return [pal[0], pal[1], pal[2]]
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [cmap(0.18), cmap(0.52), cmap(0.84)]
    return default_colors


def _contrast_text_color(color):
    """Choose crisp white ink (matching reference) or dark ink for very pale recolors."""
    rgb = matplotlib.colors.to_rgb(color)
    lum = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    return "#FFFFFF" if lum < 0.86 else "#222222"


def build_figure():
    # Domain-desensitized cluster counts: (label, group, low, mid, high)
    # Totals match the descending bar profile of the reference chart (28 categories).
    records = [
        ("A-R1 调控态", "A", 3780, 7920, 4820),
        ("B-M7 稳态型", "B", 1620, 2710, 8680),
        ("B-G1 早期型", "B", 1660, 2320, 8860),
        ("B-H2 耗散态", "B", 1180, 1680, 8540),
        ("A-N0 初始态", "A", 2060, 8440, 420),
        ("B-E4 终末型", "B", 640, 560, 9560),
        ("A-L6 响应型", "A", 2080, 5070, 2260),
        ("B-C3 驻留态", "B", 840, 1120, 6940),
        ("A-P2 缓冲型", "A", 1740, 5360, 810),
        ("B-N0 初始态", "B", 1040, 3360, 1590),
        ("A-T1 稳态型", "A", 940, 4060, 390),
        ("B-G2 效应态", "B", 590, 910, 3660),
        ("A-R2 基线态", "A", 940, 3210, 510),
        ("A-L1 辅助型", "A", 1040, 2710, 810),
        ("B-S5 热应激", "B", 440, 790, 2760),
        ("B-K1 活跃型", "B", 440, 510, 2790),
        ("A-E4 终末型", "A", 440, 460, 2490),
        ("B-C4 迁移型", "B", 390, 460, 2240),
        ("B-Q7 分化型", "B", 540, 1060, 1190),
        ("A-G2 效应态", "A", 640, 1010, 1040),
        ("A-V3 触发型", "A", 390, 1610, 540),
        ("A-K2 低敏态", "A", 590, 1060, 790),
        ("A-X3 协同型", "A", 540, 760, 890),
        ("B-J8 类敏态", "B", 290, 210, 1290),
        ("A-I9 引导型", "A", 110, 110, 1020),
        ("B-I9 引导型", "B", 200, 110, 690),
        ("B-F1 维持态", "B", 150, 100, 590),
        ("A-X5 前驱态", "A", 100, 60, 490),
    ]

    labels = [r[0] for r in records]
    low = np.array([r[2] for r in records], dtype=float)
    mid = np.array([r[3] for r in records], dtype=float)
    high = np.array([r[4] for r in records], dtype=float)
    x = np.arange(len(records))

    c_low, c_mid, c_high = _resolve_colors()
    pie_txt_low = _contrast_text_color(c_low)
    pie_txt_mid = _contrast_text_color(c_mid)
    pie_txt_high = _contrast_text_color(c_high)

    # Match reference aspect ratio (873 x 786, AR=1.111)
    fig_w, fig_h = 8.73, 7.86
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Invisible full-canvas anchor so bbox_inches="tight" preserves the exact AR
    ax_lock = fig.add_axes([0.001, 0.001, 0.998, 0.998], zorder=-10)
    ax_lock.set_xlim(0, 1)
    ax_lock.set_ylim(0, 1)
    ax_lock.plot([0.0, 1.0], [0.0, 1.0], linestyle="none", marker=".", markersize=0.6, color="#FFFFFF")
    ax_lock.axis("off")

    # Main stacked bar axes
    ax_pos = [0.145, 0.255, 0.815, 0.680]
    ax = fig.add_axes(ax_pos, facecolor="#FFFFFF")

    bar_w = 0.80
    ax.bar(x, low, width=bar_w, color=c_low, edgecolor="none", linewidth=0, zorder=2)
    ax.bar(x, mid, width=bar_w, bottom=low, color=c_mid, edgecolor="none", linewidth=0, zorder=2)
    ax.bar(x, high, width=bar_w, bottom=low + mid, color=c_high, edgecolor="none", linewidth=0, zorder=2)

    ax.set_xlim(-0.65, len(records) - 0.35)
    ax.set_ylim(0, 17000)
    ax.set_yticks([0, 5000, 10000, 15000])
    ax.set_yticklabels(["0", "5000", "10000", "15000"], fontsize=12.5, color="#1F1F1F")
    ax.set_ylabel("样本数量", fontsize=15.0, fontweight="bold", color="#1A1A1A", labelpad=10)

    ax.set_xticks(x)
    ax.set_xticklabels(
        labels,
        rotation=90,
        ha="right",
        va="center",
        rotation_mode="anchor",
        fontsize=8.2,
        color="#242424",
    )

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#222222")
    ax.spines["left"].set_linewidth(1.1)
    ax.spines["bottom"].set_color("#222222")
    ax.spines["bottom"].set_linewidth(1.1)
    ax.tick_params(axis="y", direction="out", length=4.5, width=1.0, color="#222222", pad=6)
    ax.tick_params(axis="x", direction="out", length=3.2, width=0.9, color="#222222", pad=3)

    # Helper to place a perfectly circular pie chart in main-axes fractional coordinates
    ax_left, ax_bottom, ax_w, ax_h = ax_pos
    pie_d_in = 2.16  # diameter in inches
    pie_w_fig = pie_d_in / fig_w
    pie_h_fig = pie_d_in / fig_h

    def add_inset_pie(cx_frac, cy_frac, values, colors, txt_colors, pct_labels, title_str, explode):
        cx_fig = ax_left + cx_frac * ax_w
        cy_fig = ax_bottom + cy_frac * ax_h
        pax = fig.add_axes(
            [cx_fig - pie_w_fig / 2.0, cy_fig - pie_h_fig / 2.0, pie_w_fig, pie_h_fig],
            facecolor="none",
        )
        pax.set_aspect("equal")
        wedges, _ = pax.pie(
            values,
            colors=colors,
            startangle=90,
            counterclock=False,
            explode=explode,
            radius=0.96,
            wedgeprops=dict(edgecolor="#FFFFFF", linewidth=1.6),
        )
        # Place percentage labels cleanly at tailored radii matching the reference
        for w, txt, tc in zip(wedges, pct_labels, txt_colors):
            ang = 0.5 * (w.theta1 + w.theta2)
            rad = np.deg2rad(ang)
            cx_w, cy_w = w.center
            r_frac = 0.62 if int(txt.rstrip("%")) <= 15 else 0.56
            tx = cx_w + r_frac * w.r * np.cos(rad)
            ty = cy_w + r_frac * w.r * np.sin(rad)
            pax.text(
                tx,
                ty,
                txt,
                ha="center",
                va="center",
                fontsize=12.5,
                fontweight="normal",
                color=tc,
            )
        pax.set_xlim(-1.12, 1.12)
        pax.set_ylim(-1.12, 1.12)
        # Group title neatly centered below the pie
        pax.text(
            0.0,
            -1.12,
            title_str,
            ha="center",
            va="top",
            fontsize=13.5,
            color="#1E1E1E",
        )
        pax.axis("off")

    # Left pie: Group B composition (mid=21%, low=10%, high=69%)
    add_inset_pie(
        cx_frac=0.478,
        cy_frac=0.730,
        values=[21, 10, 69],
        colors=[c_mid, c_low, c_high],
        txt_colors=[pie_txt_mid, pie_txt_low, pie_txt_high],
        pct_labels=["21%", "10%", "69%"],
        title_str="B类群单元",
        explode=(0.032, 0.042, 0.022),
    )

    # Right pie: Group A composition (mid=61%, low=19%, high=20%)
    add_inset_pie(
        cx_frac=0.805,
        cy_frac=0.730,
        values=[61, 19, 20],
        colors=[c_mid, c_low, c_high],
        txt_colors=[pie_txt_mid, pie_txt_low, pie_txt_high],
        pct_labels=["61%", "19%", "20%"],
        title_str="A类群单元",
        explode=(0.025, 0.042, 0.025),
    )

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
