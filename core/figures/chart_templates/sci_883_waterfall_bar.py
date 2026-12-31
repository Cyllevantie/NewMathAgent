# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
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
    """Return default reference palette or theme-recolored palette when env vars are set."""
    has_discrete_override = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_discrete_override:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal = pal + pal
        return {
            "wt": pal[0],
            "grp_a": pal[1],
            "grp_b": pal[2],
            "yes": pal[3],
            "no": pal[4],
            "l1": pal[5],
            "l2": pal[6],
            "l3": pal[7],
            "l4": pal[2],
        }
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        vals = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.12, 0.90, 9)]
        return {
            "wt": vals[1],
            "grp_a": vals[5],
            "grp_b": vals[3],
            "yes": vals[6],
            "no": vals[8],
            "l1": vals[7],
            "l2": vals[0],
            "l3": vals[4],
            "l4": vals[2],
        }
    return {
        "wt": "#9BC1DD",
        "grp_a": "#FDC684",
        "grp_b": "#8DD1C0",
        "yes": "#F69174",
        "no": "#993720",
        "l1": "#ED2627",
        "l2": "#1A1A1A",
        "l3": "#F5EB18",
        "l4": "#148241",
    }


def main():
    # (sample_id, pct_change, group_key, flag_c_yes, resp_level)
    records = [
        ("36", 100.0, "wt", False, "l1"),
        ("149", 72.0, "grp_a", True, "l1"),
        ("151", 64.0, "wt", True, "l1"),
        ("125", 64.0, "wt", True, "l1"),
        ("162", 62.5, "grp_a", True, "l1"),
        ("137", 58.0, "wt", False, "l1"),
        ("19", 46.0, "wt", True, "l1"),
        ("119", 40.0, "wt", False, "l1"),
        ("150", 32.0, "wt", True, "l1"),
        ("160", 31.0, "grp_a", True, "l1"),
        ("129", 30.0, "wt", False, "l1"),
        ("135", 26.0, "wt", True, "l1"),
        ("139", 24.0, "wt", True, "l1"),
        ("122", 8.0, "wt", False, "l1"),
        ("124", 5.0, "grp_a", False, "l2"),
        ("29", 4.0, "wt", True, "l1"),
        ("121", 4.0, "grp_b", False, "l2"),
        ("166", 3.0, "grp_a", True, "l2"),
        ("163", 0.0, "wt", True, "l2"),
        ("130", -9.0, "grp_a", True, "l2"),
        ("128", -18.0, "wt", True, "l1"),
        ("141", -20.0, "wt", True, "l2"),
        ("0", -24.0, "grp_a", True, "l2"),
        ("146", -24.0, "wt", True, "l2"),
        ("145", -34.0, "wt", True, "l3"),
        ("31", -43.0, "grp_a", True, "l3"),
        ("38", -49.0, "grp_a", True, "l3"),
        ("143", -79.0, "grp_a", True, "l3"),
        ("69", -86.0, "grp_b", True, "l3"),
        ("157", -100.0, "grp_a", False, "l3"),
        ("152", -100.0, "grp_b", True, "l4"),
    ]

    colors = _resolve_colors()
    n = len(records)
    x = np.arange(n, dtype=float)
    vals = np.array([r[1] for r in records], dtype=float)
    bar_colors = [colors[r[2]] for r in records]
    ids = [r[0] for r in records]
    flag_c = [r[3] for r in records]
    resps = [r[4] for r in records]

    # Exact reference aspect ratio: 904 x 653 (AR = 1.384)
    fig = plt.figure(figsize=(9.04, 6.53), facecolor="#FFFFFF")

    # Full-canvas overlay axes for panel label, legends, and aspect anchors
    ax_ov = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False, zorder=10)
    ax_ov.set_xlim(0.0, 1.0)
    ax_ov.set_ylim(0.0, 1.0)
    ax_ov.set_xticks([])
    ax_ov.set_yticks([])
    # Tiny white anchors to lock aspect ratio under bbox_inches="tight"
    ax_ov.plot([0.002, 0.998], [0.002, 0.998], linestyle="none", marker=".", markersize=0.5, color="#FEFEFE")

    # Main waterfall axes
    left, bottom, width, height = 0.254, 0.208, 0.695, 0.575
    xlim = (-1.1, 32.05)
    ax = fig.add_axes([left, bottom, width, height], facecolor="#FFFFFF", zorder=2)

    # Dashed reference line at -30% behind/across bars (matches original zorder)
    ax.axhline(-30.0, color="#1A1A1A", linestyle=(0, (6.0, 4.5)), linewidth=1.35, zorder=1)

    # Waterfall bars
    ax.bar(
        x,
        vals,
        width=0.90,
        color=bar_colors,
        edgecolor="#1A1A1A",
        linewidth=0.85,
        zorder=3,
    )
    # Zero baseline segment for sample with 0.0 change so edge stays crisp
    for xi, vi in zip(x, vals):
        if vi == 0.0:
            ax.plot([xi - 0.45, xi + 0.45], [0.0, 0.0], color="#1A1A1A", linewidth=0.95, zorder=4)

    ax.set_xlim(*xlim)
    ax.set_ylim(-110.0, 110.0)
    ax.set_yticks([-100, -50, 0, 50, 100])
    ax.set_yticklabels(["−100", "−50", "0", "50", "100"], fontsize=13.0, color="#1A1A1A")
    ax.set_xticks([])
    ax.tick_params(axis="y", length=6.5, width=0.95, color="#1A1A1A", pad=6)

    for spine_name in ("top", "right"):
        ax.spines[spine_name].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["bottom"].set_color("#1A1A1A")

    ax.set_ylabel("相对基线变化率 (%)", fontsize=13.5, color="#1A1A1A", labelpad=10)

    # Annotation axes directly beneath the x-spine sharing xlim
    ax_an = fig.add_axes([left, 0.118, width, 0.088], frameon=False, zorder=3)
    ax_an.set_xlim(*xlim)
    ax_an.set_ylim(0.0, 2.0)
    ax_an.set_xticks([])
    ax_an.set_yticks([])

    # Row 1: Indicator C shift (square markers)
    y_row1 = 1.44
    sq_w = 0.62
    sq_h = 0.48
    for xi, is_yes in zip(x, flag_c):
        fc = colors["yes"] if is_yes else colors["no"]
        rect = Rectangle(
            (xi - sq_w / 2.0, y_row1 - sq_h / 2.0),
            sq_w,
            sq_h,
            facecolor=fc,
            edgecolor="#1A1A1A",
            linewidth=0.75,
            zorder=4,
        )
        ax_an.add_patch(rect)

    # Row 2: Best overall response (distinct colored shapes)
    y_row2 = 0.56
    marker_map = {
        "l1": ("^", colors["l1"], 88),
        "l2": ("o", colors["l2"], 76),
        "l3": ("s", colors["l3"], 80),
        "l4": ("D", colors["l4"], 66),
    }
    for xi, lv in zip(x, resps):
        mk, fc, sz = marker_map[lv]
        ax_an.scatter([xi], [y_row2], marker=mk, s=sz, c=[fc], edgecolors="none", zorder=4)

    # Row 3: Sample IDs (rotated 90 degrees beneath response row)
    for xi, sid in zip(x, ids):
        ax_an.text(
            xi,
            0.04,
            sid,
            rotation=90,
            ha="center",
            va="top",
            fontsize=11.0,
            color="#1A1A1A",
            clip_on=False,
        )

    # Left labels for the three annotation rows (aligned right of y-spine)
    ax_an.text(-1.55, y_row1, "指标 C 偏移", ha="right", va="center", fontsize=11.5, color="#1A1A1A", clip_on=False)
    ax_an.text(-1.55, y_row2, "最优综合响应", ha="right", va="center", fontsize=11.5, color="#1A1A1A", clip_on=False)
    ax_an.text(-1.55, -0.34, "样本编号", ha="right", va="center", fontsize=11.5, color="#1A1A1A", clip_on=False)

    # Panel label 'h' (top left, bold sans-serif matching Nature style)
    ax_ov.text(0.125, 0.922, "h", fontsize=22, fontweight="bold", color="#1A1A1A", ha="left", va="center")

    # Right-side stacked legends (exact Nature placement above shorter right bars)
    lx = 0.660
    sw, sh = 0.0175, 0.0245  # Legend square width & height in figure coords (matches square visually)

    # Legend 1: Sample group
    ax_ov.text(lx, 0.858, "样本分组", fontsize=12.0, color="#1A1A1A", ha="left", va="center")
    grp_items = [
        (colors["wt"], "A 与 B 基准型"),
        (colors["grp_a"], "特征 A 偏移"),
        (colors["grp_b"], "特征 B 偏移"),
    ]
    for idx, (col, lbl) in enumerate(grp_items):
        yy = 0.815 - idx * 0.042
        ax_ov.add_patch(Rectangle((lx, yy - sh / 2.0), sw, sh, facecolor=col, edgecolor="#1A1A1A", linewidth=0.75))
        ax_ov.text(lx + sw + 0.009, yy, lbl, fontsize=11.5, color="#1A1A1A", ha="left", va="center")

    # Legend 2: Indicator C shift
    ax_ov.text(lx, 0.678, "指标 C 偏移", fontsize=12.0, color="#1A1A1A", ha="left", va="center")
    flag_items = [
        (lx + 0.005, colors["yes"], "是"),
        (lx + 0.095, colors["no"], "否"),
    ]
    for xx, col, lbl in flag_items:
        yy = 0.635
        ax_ov.add_patch(Rectangle((xx, yy - sh / 2.0), sw, sh, facecolor=col, edgecolor="#1A1A1A", linewidth=0.75))
        ax_ov.text(xx + sw + 0.009, yy, lbl, fontsize=11.5, color="#1A1A1A", ha="left", va="center")

    # Legend 3: Overall response level
    ax_ov.text(lx, 0.580, "综合响应等级", fontsize=12.0, color="#1A1A1A", ha="left", va="center")
    resp_items = [
        (lx + 0.006, "^", colors["l1"], 88, "超限"),
        (lx + 0.082, "o", colors["l2"], 76, "平稳"),
        (lx + 0.158, "s", colors["l3"], 80, "改善"),
        (lx + 0.234, "D", colors["l4"], 66, "达标"),
    ]
    for xx, mk, col, sz, lbl in resp_items:
        yy = 0.535
        ax_ov.scatter([xx], [yy], marker=mk, s=sz, c=[col], edgecolors="none", zorder=12)
        ax_ov.text(xx + 0.015, yy, lbl, fontsize=11.2, color="#1A1A1A", ha="left", va="center")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
