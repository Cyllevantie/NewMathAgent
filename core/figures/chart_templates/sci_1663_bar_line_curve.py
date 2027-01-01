import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC",
    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    has_override = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if has_override:
        pal = get_palette("auto")
        dot_main = pal[0]
        dot_alt = pal[1] if len(pal) > 1 else pal[0]
        ref_alt = pal[0]
        ref_main = pal[2] if len(pal) > 2 else "#7A7A80"
        return dot_main, dot_alt, ref_main, ref_alt
    return "#0909FE", "#6E455D", "#7C7C82", "#0909FE"


def _style_spines_ticks(ax_l, ax_r):
    for ax in (ax_l, ax_r):
        for spine in ax.spines.values():
            spine.set_linewidth(0.8)
            spine.set_color("#1A1A1A")
    ax_l.spines["top"].set_visible(True)
    ax_l.spines["right"].set_visible(False)
    ax_r.spines["top"].set_visible(False)
    ax_r.spines["left"].set_visible(False)
    ax_r.spines["bottom"].set_visible(False)
    ax_l.tick_params(
        axis="both", which="major", direction="out",
        length=3.6, width=0.8, pad=2.5, labelsize=8.6, colors="#1A1A1A",
    )
    ax_l.tick_params(axis="x", top=False)
    ax_l.tick_params(axis="y", right=False)
    ax_r.tick_params(
        axis="y", which="major", direction="out",
        length=3.6, width=0.8, pad=2.5, labelsize=8.6, colors="#1A1A1A",
    )


def _fmt_sci(coeff, exp):
    return rf"$P = {coeff} \times 10^{{{exp}}}$"


def _build_panels():
    rows_ad = [
        # Row a
        [
            {
                "ylabel": "总质量 (方式A, kg)",
                "ylim": (66.5, 92.5),
                "lticks": [68, 76, 84, 92],
                "rticks": [-10, -5, 0, 5, 10],
                "ref": 78.8,
                "y": [68.2, 69.9, 70.6, 72.4, 73.1, 74.0, 75.0, 75.8, 76.4, 77.3,
                      78.2, 79.1, 80.1, 80.9, 81.9, 83.2, 84.5, 85.9, 87.3, 91.2],
                "stats": [r"$\beta = 4.24\ \mathrm{kg}$", _fmt_sci(7, -780), r"$n = 39{,}081$"],
            },
            {
                "ylabel": "分量A (方式A, kg)",
                "ylim": (19.4, 30.8),
                "lticks": [20, 24, 28],
                "rticks": [-20, -10, 0, 10, 20],
                "ref": 25.2,
                "y": [20.0, 21.1, 21.9, 22.3, 23.0, 23.6, 24.0, 24.3, 24.9, 25.4,
                      25.9, 26.4, 26.8, 27.3, 27.8, 28.2, 28.5, 29.0, 29.5, 30.0],
                "stats": [r"$\beta = 3.30\ \mathrm{kg}$", _fmt_sci(2, -826), r"$n = 32{,}929$"],
            },
            {
                "ylabel": "分量A (方式B, kg)",
                "ylim": (17.5, 31.2),
                "lticks": [18, 21, 24, 27, 30],
                "rticks": [-20, -10, 0, 10, 20],
                "ref": 24.8,
                "y": [18.2, 19.6, 20.5, 21.3, 22.0, 22.6, 23.2, 23.8, 24.4, 25.0,
                      25.5, 26.0, 26.5, 27.0, 27.5, 28.0, 28.5, 29.0, 29.6, 30.4],
                "stats": [r"$\beta = 3.48\ \mathrm{kg}$", _fmt_sci(3, -11883), r"$n = 401{,}417$"],
            },
            {
                "ylabel": "分区比值A (方式A)",
                "ylim": (0.425, 0.765),
                "lticks": [0.5, 0.6, 0.7],
                "rticks": [-20, -10, 0, 10, 20],
                "ref": 0.59,
                "y": [0.44, 0.47, 0.49, 0.51, 0.53, 0.545, 0.558, 0.57, 0.582, 0.595,
                      0.605, 0.616, 0.626, 0.638, 0.65, 0.662, 0.676, 0.692, 0.71, 0.75],
                "stats": [r"$\beta = 0.08$ 单位", _fmt_sci(8, -1523), r"$n = 32{,}953$"],
            },
            {
                "ylabel": "深层比值B (方式C)",
                "ylim": (0.305, 0.615),
                "lticks": [0.4, 0.5, 0.6],
                "rticks": [-30, -20, -10, 0, 10, 20, 30],
                "ref": 0.46,
                "y": [0.32, 0.345, 0.365, 0.382, 0.398, 0.412, 0.425, 0.438, 0.45, 0.463,
                      0.475, 0.487, 0.498, 0.512, 0.525, 0.538, 0.552, 0.568, 0.585, 0.602],
                "stats": [r"$\beta = 0.08$ 单位", _fmt_sci(3, -1549), r"$n = 56{,}078$"],
            },
        ],
        # Row b
        [
            {
                "ylabel": "主区占比 (方式C, %)",
                "ylim": (3.2, 10.6),
                "lticks": [4, 6, 8, 10],
                "rticks": [-25, 0, 25, 50, 75],
                "ref": 5.8,
                "y": [3.8, 3.9, 4.1, 4.25, 4.45, 4.65, 4.85, 5.05, 5.25, 5.45,
                      5.65, 5.9, 6.15, 6.45, 6.8, 7.15, 7.6, 8.15, 8.8, 10.0],
                "stats": [r"$\beta = 1.75\%$", _fmt_sci(6, -1132), r"$n = 55{,}304$"],
            },
            {
                "ylabel": r"响应指标$\alpha$ ($\mathrm{U\ L^{-1}}$)",
                "ylim": (19.2, 30.8),
                "lticks": [20, 24, 28],
                "rticks": [-10, 0, 10, 20, 30],
                "ref": 23.8,
                "y": [19.9, 20.1, 20.4, 20.7, 21.0, 21.4, 21.8, 22.2, 22.6, 23.0,
                      23.5, 24.0, 24.5, 25.1, 25.7, 26.4, 27.1, 27.9, 28.9, 30.2],
                "stats": [r"$\beta = 3.11\ \mathrm{U\ L^{-1}}$", _fmt_sci(4, -4213), r"$n = 409{,}264$"],
            },
            {
                "ylabel": r"响应指标$\alpha'$ ($\mathrm{U\ L^{-1}}$)",
                "ylim": (25.1, 29.3),
                "lticks": [26, 27, 28, 29],
                "rticks": [-4, 0, 4, 8],
                "ref": 26.3,
                "y": [26.85, 25.72, 25.55, 25.50, 25.45, 25.32, 25.50, 25.42, 25.52, 25.50,
                      25.50, 25.62, 25.88, 26.15, 26.40, 26.62, 26.82, 27.20, 27.75, 29.02],
                "stats": [r"$\beta = 0.59\ \mathrm{U\ L^{-1}}$", _fmt_sci(3, -260), r"$n = 407{,}942$"],
            },
            {
                "ylabel": "副区体积 (方式C, L)",
                "ylim": (0.585, 0.745),
                "lticks": [0.60, 0.65, 0.70],
                "rticks": [-10, -5, 0, 5, 10],
                "ref": 0.67,
                "y": [0.595, 0.602, 0.610, 0.620, 0.625, 0.635, 0.642, 0.648, 0.652, 0.660,
                      0.668, 0.676, 0.675, 0.684, 0.692, 0.695, 0.698, 0.703, 0.713, 0.735],
                "stats": [r"$\beta = 0.03\ \mathrm{L}$", _fmt_sci(7, -548), r"$n = 56{,}078$"],
            },
            {
                "ylabel": "副区占比 (方式C, %)",
                "ylim": (8.85, 9.95),
                "lticks": [9.0, 9.4, 9.8],
                "rticks": [-3, 0, 3],
                "ref": 9.41,
                "y": [8.98, 8.92, 9.08, 9.15, 9.12, 9.26, 9.26, 9.31, 9.35, 9.40,
                      9.45, 9.52, 9.50, 9.56, 9.60, 9.54, 9.75, 9.77, 9.73, 9.88],
                "stats": [r"$\beta = 0.27\%$", _fmt_sci(1, -343), r"$n = 56{,}077$"],
            },
        ],
        # Row c
        [
            {
                "ylabel": "等级评分 S1",
                "ylim": (0.66, 1.56),
                "lticks": [0.8, 1.0, 1.2, 1.4],
                "rticks": [-40, -20, 0, 20],
                "ref": 1.16,
                "y": [0.71, 0.87, 0.90, 0.91, 1.05, 1.15, 1.13, 1.06, 1.12, 1.16,
                      1.18, 1.15, 1.17, 1.32, 1.28, 1.35, 1.36, 1.44, 1.47, 1.52],
                "stats": [r"$\beta = 0.22$ 分", _fmt_sci(3, -49), r"$n = 3{,}517$"],
            },
            {
                "ylabel": "等级评分 S2",
                "ylim": (0.18, 0.71),
                "lticks": [0.2, 0.3, 0.4, 0.5, 0.6, 0.7],
                "rticks": [-30, 0, 30, 60],
                "ref": 0.43,
                "y": [0.22, 0.28, 0.32, 0.39, 0.36, 0.39, 0.40, 0.37, 0.40, 0.38,
                      0.43, 0.41, 0.49, 0.55, 0.47, 0.57, 0.59, 0.59, 0.61, 0.68],
                "stats": [r"$\beta = 0.12$ 分", _fmt_sci(5, -31), r"$n = 3{,}512$"],
            },
            {
                "ylabel": "等级评分 S3",
                "ylim": (0.15, 0.59),
                "lticks": [0.2, 0.3, 0.4, 0.5],
                "rticks": [-50, -25, 0, 25, 50],
                "ref": 0.34,
                "y": [0.18, 0.21, 0.21, 0.28, 0.26, 0.25, 0.28, 0.25, 0.29, 0.30,
                      0.35, 0.36, 0.33, 0.42, 0.46, 0.40, 0.50, 0.49, 0.56, 0.45],
                "stats": [r"$\beta = 0.11$ 分", _fmt_sci(7, -32), r"$n = 3{,}458$"],
            },
            {
                "ylabel": "综合活跃评分",
                "ylim": (0.95, 3.35),
                "lticks": [1.0, 1.5, 2.0, 2.5, 3.0],
                "rticks": [-50, -25, 0, 25],
                "ref": 2.28,
                "y": [1.12, 1.52, 1.62, 1.80, 2.10, 2.20, 2.26, 2.15, 2.15, 2.21,
                      2.50, 2.40, 2.20, 2.70, 2.55, 2.86, 2.75, 2.92, 3.02, 3.18],
                "stats": [r"$\beta = 0.44$ 分", _fmt_sci(2, -51), r"$n = 3{,}456$"],
            },
            {
                "ylabel": "等级评分 S4",
                "ylim": (0.19, 0.84),
                "lticks": [0.2, 0.4, 0.6, 0.8],
                "rticks": [-50, -25, 0, 25, 50],
                "ref": 0.47,
                "y": [0.22, 0.30, 0.33, 0.35, 0.29, 0.34, 0.35, 0.36, 0.40, 0.43,
                      0.36, 0.49, 0.50, 0.48, 0.38, 0.55, 0.53, 0.51, 0.65, 0.80],
                "stats": [r"$\beta = 0.14$ 分", _fmt_sci(2, -25), r"$n = 3{,}517$"],
            },
        ],
        # Row d
        [
            {
                "ylabel": r"基线信号强度 ($\mathrm{pU\ L^{-1}}$)",
                "ylim": (34.0, 114.0),
                "lticks": [40, 60, 80, 100],
                "rticks": [-25, 0, 25, 50],
                "ref": 66.0,
                "y": [50.0, 41.0, 54.0, 52.0, 43.0, 58.0, 56.0, 59.0, 57.0, 61.0,
                      65.0, 72.0, 70.0, 68.0, 72.0, 80.0, 88.0, 95.0, 97.0, 108.0],
                "stats": [r"$\beta = 16.08\ \mathrm{pU\ L^{-1}}$", _fmt_sci(6, -32), r"$n = 5{,}300$"],
            },
            {
                "ylabel": "累计漂移率 (%)",
                "ylim": (5.28, 5.81),
                "lticks": [5.3, 5.4, 5.5, 5.6, 5.7],
                "rticks": [-2, 0, 2, 4, 6],
                "ref": 5.45,
                "y": [5.31, 5.32, 5.335, 5.35, 5.365, 5.38, 5.395, 5.41, 5.425, 5.44,
                      5.455, 5.475, 5.495, 5.515, 5.54, 5.57, 5.60, 5.64, 5.69, 5.78],
                "stats": [r"$\beta = 0.11\%$", _fmt_sci(5, -2754), r"$n = 389{,}944$"],
            },
            {
                "ylabel": "峰值压力 (mmHg)",
                "ylim": (133.8, 140.2),
                "lticks": [134, 136, 138, 140],
                "rticks": [-2, 0, 2],
                "ref": 137.1,
                "y": [134.1, 134.2, 134.3, 134.9, 135.4, 135.7, 136.0, 136.2, 136.5, 136.7,
                      137.0, 137.2, 137.5, 137.7, 138.0, 138.3, 138.6, 138.9, 139.3, 139.8],
                "stats": [r"$\beta = 1.33\ \mathrm{mmHg}$", _fmt_sci(7, -634), r"$n = 409{,}030$"],
            },
            {
                "ylabel": "基值压力 (mmHg)",
                "ylim": (80.1, 84.7),
                "lticks": [81, 82, 83, 84],
                "rticks": [-2, -1, 0, 1, 2],
                "ref": 82.5,
                "y": [80.4, 80.7, 81.1, 81.3, 81.5, 81.75, 81.95, 82.15, 82.35, 82.55,
                      82.75, 82.95, 83.1, 83.25, 83.4, 83.55, 83.7, 83.9, 84.1, 84.3],
                "stats": [r"$\beta = 1.13\ \mathrm{mmHg}$", _fmt_sci(3, -1455), r"$n = 409{,}032$"],
            },
            {
                "ylabel": r"波动指标 R ($\mathrm{mg\ L^{-1}}$)",
                "ylim": (1.50, 3.88),
                "lticks": [2.0, 2.5, 3.0, 3.5],
                "rticks": [-40, -20, 0, 20, 40],
                "ref": 2.68,
                "y": [1.62, 1.72, 1.92, 2.04, 2.16, 2.26, 2.34, 2.42, 2.50, 2.58,
                      2.66, 2.74, 2.82, 2.90, 2.98, 3.08, 3.20, 3.35, 3.52, 3.74],
                "stats": [r"$\beta = 0.58\ \mathrm{mg\ L^{-1}}$", _fmt_sci(5, -1183), r"$n = 408{,}966$"],
            },
        ],
    ]

    row_e = [
        {
            "ylabel": "事件 E1 发生率 (%)",
            "ylim": (0.1, 22.8),
            "lticks": [5, 10, 15, 20],
            "or_ticks": [0.1, 0.5, 1.0, 2.0, 3.0, 4.0],
            "ref": 6.23,
            "y": [1.1, 1.4, 1.7, 2.1, 2.4, 2.8, 3.1, 3.4, 3.8, 4.2,
                  4.9, 5.7, 6.3, 7.1, 8.1, 9.2, 10.5, 12.0, 13.8, 17.6],
            "stats": ["风险比/SD = 2.05", _fmt_sci(2, -2320), r"$n = 390{,}054$", "事件数 = 24,305"],
        },
        {
            "ylabel": "事件 E2 发生率 (%)",
            "ylim": (0.6, 8.4),
            "lticks": [2, 4, 6, 8],
            "or_ticks": [0.5, 1.0, 1.5, 2.0],
            "ref": 3.70,
            "y": [1.36, 1.48, 1.75, 2.12, 2.28, 2.64, 2.60, 3.15, 3.04, 3.40,
                  4.18, 3.84, 4.12, 4.82, 5.10, 4.86, 5.82, 6.32, 6.62, 7.45],
            "stats": ["风险比/SD = 1.42", _fmt_sci(3, -342), r"$n = 399{,}218$", "事件数 = 14,781"],
        },
        {
            "ylabel": "事件 E3 发生率 (%)",
            "ylim": (0.3, 4.65),
            "lticks": [1, 2, 3, 4],
            "or_ticks": [0.5, 1.0, 1.5, 2.0],
            "ref": 1.78,
            "y": [0.65, 0.72, 0.91, 0.98, 0.96, 0.91, 1.16, 1.26, 1.48, 1.58,
                  1.62, 1.65, 1.86, 2.04, 2.38, 2.49, 2.47, 2.87, 2.97, 4.11],
            "stats": ["风险比/SD = 1.63", _fmt_sci(8, -335), r"$n = 408{,}843$", "事件数 = 7,262"],
        },
        {
            "ylabel": "事件 E4 发生率 (%)",
            "ylim": (0.08, 1.03),
            "lticks": [0.25, 0.50, 0.75, 1.00],
            "or_ticks": [0.5, 1.0, 1.5, 2.0],
            "ref": 0.46,
            "y": [0.30, 0.30, 0.34, 0.30, 0.32, 0.35, 0.29, 0.41, 0.41, 0.37,
                  0.43, 0.46, 0.41, 0.56, 0.57, 0.59, 0.51, 0.79, 0.74, 0.88],
            "stats": ["风险比/SD = 1.22", _fmt_sci(4, -16), r"$n = 408{,}948$", "事件数 = 1,884"],
        },
    ]
    return rows_ad, row_e


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    dot_main, dot_alt, ref_main, ref_alt = _resolve_colors()
    rows_ad, row_e = _build_panels()
    x_vals = np.linspace(5.0, 100.0, 20)

    # Target aspect ratio 2168 / 2008 = 1.0797
    fig = plt.figure(figsize=(14.0, 12.96), facecolor="#FFFFFF")

    left_margin = 0.052
    right_margin = 0.030
    usable_w = 1.0 - left_margin - right_margin  # 0.918

    # Vertical grid: 5 rows
    panel_h = 0.148
    gap_y = 0.049
    bottom_base = 0.042
    row_bottoms = [bottom_base + (4 - r) * (panel_h + gap_y) for r in range(5)]
    row_labels = ["a", "b", "c", "d", "e"]

    # Horizontal grid: 5 columns (rows a-d)
    w5 = 0.124
    gap_x5 = (usable_w - 5 * w5) / 4.0

    # Horizontal grid: 4 columns (row e)
    w4 = 0.166
    gap_x4 = (usable_w - 4 * w4) / 3.0

    # Rows a - d
    for r_idx, row_specs in enumerate(rows_ad):
        yb = row_bottoms[r_idx]
        fig.text(
            0.006, yb + panel_h + 0.009, row_labels[r_idx],
            fontsize=17.0, fontweight="bold", color="#111111",
            ha="left", va="bottom",
        )
        for c_idx, spec in enumerate(row_specs):
            xl = left_margin + c_idx * (w5 + gap_x5)
            ax = fig.add_axes([xl, yb, w5, panel_h], facecolor="#FFFFFF")
            ax_r = ax.twinx()

            ref = spec["ref"]
            ax.axhline(ref, color=ref_main, linestyle=(0, (4, 3)), linewidth=1.05, zorder=2)
            ax.scatter(
                x_vals, spec["y"], s=104, color=dot_main,
                edgecolors="none", zorder=4, clip_on=False,
            )

            yl0, yl1 = spec["ylim"]
            ax.set_xlim(0.0, 105.0)
            ax.set_ylim(yl0, yl1)
            ax.set_xticks([25, 50, 75, 100])
            ax.set_yticks(spec["lticks"])
            ax.set_xlabel("综合比值分位数", fontsize=9.3, labelpad=3.2, color="#1A1A1A")
            ax.set_ylabel(spec["ylabel"], fontsize=9.2, labelpad=3.0, color="#1A1A1A")

            # Right axis: exact relative difference (%)
            ax_r.set_ylim(100.0 * (yl0 - ref) / ref, 100.0 * (yl1 - ref) / ref)
            ax_r.set_yticks(spec["rticks"])
            ax_r.set_ylabel("相对均值差异 (%)", fontsize=9.0, labelpad=3.0, color="#1A1A1A")

            _style_spines_ticks(ax, ax_r)

            stats_txt = "\n".join(spec["stats"])
            ax.text(
                0.045, 0.955, stats_txt,
                transform=ax.transAxes,
                ha="left", va="top",
                fontsize=8.6, linespacing=1.34, color="#111111",
                zorder=6,
            )

    # Row e
    yb_e = row_bottoms[4]
    fig.text(
        0.006, yb_e + panel_h + 0.009, row_labels[4],
        fontsize=17.0, fontweight="bold", color="#111111",
        ha="left", va="bottom",
    )
    for c_idx, spec in enumerate(row_e):
        xl = left_margin + c_idx * (w4 + gap_x4)
        ax = fig.add_axes([xl, yb_e, w4, panel_h], facecolor="#FFFFFF")
        ax_r = ax.twinx()

        ref = spec["ref"]
        ax.axhline(ref, color=ref_alt, linestyle=(0, (4, 3)), linewidth=1.15, zorder=2)
        ax.scatter(
            x_vals, spec["y"], s=98, color=dot_alt,
            edgecolors="none", zorder=4, clip_on=False,
        )

        yl0, yl1 = spec["ylim"]
        ax.set_xlim(0.0, 105.0)
        ax.set_ylim(yl0, yl1)
        ax.set_xticks([25, 50, 75, 100])
        ax.set_yticks(spec["lticks"])
        if c_idx == 3:
            ax.set_yticklabels([f"{t:.2f}" for t in spec["lticks"]])
        ax.set_xlabel("综合比值分位数", fontsize=9.3, labelpad=3.2, color="#1A1A1A")
        ax.set_ylabel(spec["ylabel"], fontsize=9.2, labelpad=3.0, color="#1A1A1A")

        # Right axis: exact odds ratio mapping relative to mean incidence p0 = ref / 100
        p0 = ref / 100.0
        odds0 = p0 / (1.0 - p0)
        or_ticks = spec["or_ticks"]
        or_pos = [(o * odds0) / (1.0 + o * odds0) * 100.0 for o in or_ticks]
        ax_r.set_ylim(yl0, yl1)
        ax_r.set_yticks(or_pos)
        ax_r.set_yticklabels([f"{o:.1f}" for o in or_ticks])
        ax_r.set_ylabel("优势比 (OR)", fontsize=9.0, labelpad=3.2, color="#1A1A1A")

        _style_spines_ticks(ax, ax_r)

        stats_txt = "\n".join(spec["stats"])
        ax.text(
            0.045, 0.955, stats_txt,
            transform=ax.transAxes,
            ha="left", va="top",
            fontsize=8.6, linespacing=1.34, color="#111111",
            zorder=6,
        )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
