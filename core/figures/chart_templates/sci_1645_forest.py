import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend_with_white(hex_color: str, alpha: float) -> tuple:
    rgb = np.array(mcolors.to_rgb(hex_color))
    return tuple(rgb * alpha + np.ones(3) * (1.0 - alpha))


def _build_style():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or custom_env or cmap_env)

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        accent_hi = mcolors.to_hex(cmap(0.85))
        accent_mid = mcolors.to_hex(cmap(0.50))
        strip_bg = _blend_with_white(accent_mid, 0.22)
        header_bg = _blend_with_white(accent_hi, 0.24)
        marker_edge = mcolors.to_hex(cmap(0.92))
        marker_face = _blend_with_white(accent_hi, 0.16)
        zero_color = mcolors.to_hex(cmap(0.88))
        bar_box_edge = mcolors.to_hex(cmap(0.82))
    elif pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) < 3:
            pal = (list(pal) * 3)[:3]
        c_hi = pal[0]
        c_mid = pal[1]
        c_lo = pal[2]
        cmap = mcolors.LinearSegmentedColormap.from_list(
            "custom_div",
            [_blend_with_white(c_lo, 0.55), c_lo, c_mid, c_hi],
            N=256,
        )
        strip_bg = _blend_with_white(c_mid, 0.22)
        header_bg = _blend_with_white(c_hi, 0.22)
        marker_edge = c_hi
        marker_face = _blend_with_white(c_hi, 0.18)
        zero_color = c_hi
        bar_box_edge = c_hi
    else:
        # Original Nature figure palette (strict 1:1)
        cmap = mcolors.LinearSegmentedColormap.from_list(
            "nature_coral",
            [
                (0.00, "#C9C8C7"),
                (0.14, "#CBC4C2"),
                (0.24, "#DFB8AE"),
                (0.42, "#F2917A"),
                (0.66, "#F76649"),
                (1.00, "#F60F09"),
            ],
            N=256,
        )
        strip_bg = "#DAD7D7"
        header_bg = "#DAD7D7"
        marker_edge = "#111111"
        marker_face = "#FFFFFF"
        zero_color = "#111111"
        bar_box_edge = "#111111"

    return {
        "recolor": recolor,
        "cmap": cmap,
        "strip_bg": strip_bg,
        "header_bg": header_bg,
        "marker_edge": marker_edge,
        "marker_face": marker_face,
        "zero_color": zero_color,
        "bar_box_edge": bar_box_edge,
    }


# Desensitized & Chinese-localized multi-dimensional social-factor survey dataset
# Order of items inside each group is top-to-bottom as displayed in the reference figure.
GROUPS = [
    {
        "strip": "组别甲",
        "items": [
            ("65岁以上 (424)", 4.10, 2.50, 5.70),
            ("45-64岁 (588)", 4.80, 3.30, 6.25),
            ("30-44岁 (291)", 9.65, 6.75, 12.60),
            ("18-29岁 (157)", 16.90, 11.30, 22.50),
        ],
        "diff_label": "最年轻组 与 最年长组 (甲)",
        "diff": 0.128,
        "diff_lo": 0.085,
        "diff_hi": 0.171,
        "diff_text": "0.13",
    },
    {
        "strip": "组别乙",
        "items": [
            ("65岁以上 (410)", 7.70, 5.45, 9.95),
            ("45-64岁 (623)", 5.60, 4.10, 7.10),
            ("30-44岁 (392)", 3.95, 2.20, 5.70),
            ("18-29岁 (302)", 6.45, 3.85, 9.05),
        ],
        "diff_label": "最年轻组 与 最年长组 (乙)",
        "diff": -0.013,
        "diff_lo": -0.048,
        "diff_hi": 0.022,
        "diff_text": "-0.01",
    },
    {
        "strip": "受教育程度",
        "items": [
            ("研究生 (447)", 2.00, 0.95, 3.05),
            ("四年制本科 (715)", 4.30, 3.05, 5.55),
            ("两年制专科 (341)", 7.35, 4.90, 9.80),
            ("部分高校 (736)", 7.55, 5.90, 9.20),
            ("高中毕业 (874)", 8.35, 6.70, 10.00),
            ("高中以下 (114)", 17.10, 10.30, 23.90),
        ],
        "diff_label": "高中以下 与 研究生",
        "diff": 0.151,
        "diff_lo": 0.109,
        "diff_hi": 0.193,
        "diff_text": "0.15",
    },
    {
        "strip": "家庭收入\n(分位)",
        "items": [
            ("81-100% (618)", 4.30, 3.00, 5.60),
            ("61-80% (525)", 7.40, 5.45, 9.30),
            ("41-60% (791)", 6.25, 4.65, 7.80),
            ("21-40% (620)", 7.30, 5.30, 9.25),
            ("0-20% (392)", 10.95, 8.05, 13.85),
        ],
        "diff_label": "最低收入 与 最高收入",
        "diff": 0.066,
        "diff_lo": 0.034,
        "diff_hi": 0.099,
        "diff_text": "0.07",
    },
    {
        "strip": "常规活动\n参与频率",
        "items": [
            ("每周 (656)", 9.25, 7.40, 11.10),
            ("每月 (187)", 10.00, 6.30, 13.70),
            ("每年 (315)", 8.95, 6.15, 11.70),
            ("很少 (712)", 4.35, 3.00, 5.70),
            ("从不 (1,299)", 5.30, 4.20, 6.45),
        ],
        "diff_label": "每周参与 与 从不参与",
        "diff": 0.039,
        "diff_lo": 0.016,
        "diff_hi": 0.062,
        "diff_text": "0.04",
    },
    {
        "strip": "价值取向",
        "items": [
            ("极度开放 (457)", 2.90, 1.50, 4.30),
            ("偏开放 (579)", 2.95, 1.70, 4.20),
            ("中立 (887)", 6.40, 4.90, 7.85),
            ("偏审慎 (667)", 7.10, 5.40, 8.75),
            ("极度审慎 (453)", 10.75, 8.40, 13.10),
            ("不确定 (181)", 12.10, 7.70, 16.50),
        ],
        "diff_label": "极度审慎 与 极度开放",
        "diff": 0.078,
        "diff_lo": 0.047,
        "diff_hi": 0.110,
        "diff_text": "0.08",
    },
    {
        "strip": "群体归属",
        "items": [
            ("阵营甲 (1,405)", 3.90, 3.00, 4.85),
            ("独立组 (478)", 7.00, 5.10, 8.95),
            ("阵营乙 (1,275)", 8.65, 7.30, 10.00),
            ("不确定 (65)", 10.90, 3.90, 17.90),
        ],
        "diff_label": "阵营乙 与 阵营甲",
        "diff": 0.048,
        "diff_lo": 0.029,
        "diff_hi": 0.067,
        "diff_text": "0.05",
    },
    {
        "strip": "方案选择",
        "items": [
            ("方案甲 (1,473)", 2.75, 2.00, 3.45),
            ("方案乙 (1,284)", 8.30, 7.00, 9.60),
            ("未参与 (397)", 9.25, 6.95, 11.55),
        ],
        "diff_label": "方案乙 与 方案甲",
        "diff": 0.056,
        "diff_lo": 0.038,
        "diff_hi": 0.074,
        "diff_text": "0.06",
    },
    {
        "strip": "信息怀疑\n倾向",
        "items": [
            ("81-100% (528)", 11.00, 8.70, 13.35),
            ("61-80% (748)", 5.30, 3.90, 6.75),
            ("41-60% (552)", 8.60, 6.40, 10.80),
            ("21-40% (645)", 6.70, 5.05, 8.35),
            ("0-20% (737)", 2.50, 1.50, 3.50),
        ],
        "diff_label": "最高倾向 与 最低倾向",
        "diff": 0.085,
        "diff_lo": 0.057,
        "diff_hi": 0.113,
        "diff_text": "0.09",
    },
]


def _bar_color(val: float, style: dict) -> tuple:
    # Normalize bar value to [0, 1] across observed range [2.0, 17.1]
    t = np.clip((val - 2.0) / (17.1 - 2.0), 0.0, 1.0)
    return style["cmap"](t)


def build_figure() -> plt.Figure:
    style = _build_style()

    # Exact aspect ratio close to reference 1706x1572 (AR=1.085)
    fig = plt.figure(figsize=(10.85, 10.0), facecolor="#FFFFFF")

    # Manual layout in figure coordinates for razor-sharp Nature alignment
    left_label_w = 0.138  # space for y-tick labels outside left strip
    strip_x = 0.145
    strip_w = 0.084
    col_a_x = strip_x + strip_w
    col_a_w = 0.365
    gap_ab = 0.036
    col_b_x = col_a_x + col_a_w + gap_ab
    col_b_w = 0.352

    top_header_h = 0.049
    top_y = 0.962  # top edge of column header strips
    bottom_y = 0.058  # bottom edge of last row

    # Row heights proportional to (n_bars + padding) so bar thickness is uniform
    pad_units = 0.85
    row_units = [len(g["items"]) + pad_units for g in GROUPS]
    n_rows = len(GROUPS)
    row_gap = 0.0115
    avail_h = (top_y - top_header_h) - bottom_y - row_gap * (n_rows - 1)
    total_units = sum(row_units)
    row_heights = [avail_h * (u / total_units) for u in row_units]

    # Top panel labels 'a' and 'b'
    fig.text(
        0.012,
        0.976,
        "a",
        fontsize=14,
        fontweight="bold",
        va="center",
        ha="left",
        color="#111111",
    )
    fig.text(
        col_b_x,
        0.976,
        "b",
        fontsize=14,
        fontweight="bold",
        va="center",
        ha="left",
        color="#111111",
    )

    # Column header strips (flush with Row 1 top edge)
    hdr_y0 = top_y - top_header_h
    hdr_a = Rectangle(
        (col_a_x, hdr_y0),
        col_a_w,
        top_header_h,
        transform=fig.transFigure,
        facecolor=style["header_bg"],
        edgecolor="#111111",
        linewidth=0.85,
        zorder=3,
    )
    fig.patches.append(hdr_a)
    fig.text(
        col_a_x + col_a_w / 2.0,
        hdr_y0 + top_header_h / 2.0,
        "认可目标观点的受访者占比",
        fontsize=10.5,
        va="center",
        ha="center",
        color="#111111",
        zorder=4,
    )

    hdr_b = Rectangle(
        (col_b_x, hdr_y0),
        col_b_w,
        top_header_h,
        transform=fig.transFigure,
        facecolor=style["header_bg"],
        edgecolor="#111111",
        linewidth=0.85,
        zorder=3,
    )
    fig.patches.append(hdr_b)
    fig.text(
        col_b_x + col_b_w / 2.0,
        hdr_y0 + top_header_h / 2.0,
        "以下组别间的差异...",
        fontsize=10.5,
        va="center",
        ha="center",
        color="#111111",
        zorder=4,
    )

    # Draw rows top to bottom
    curr_top = hdr_y0
    for idx, (grp, rh) in enumerate(zip(GROUPS, row_heights)):
        y0 = curr_top - rh
        items = grp["items"]
        n_items = len(items)
        is_last = idx == n_rows - 1

        # 1) Left grey facet strip box (attached flush to column a axis)
        strip_rect = Rectangle(
            (strip_x, y0),
            strip_w,
            rh,
            transform=fig.transFigure,
            facecolor=style["strip_bg"],
            edgecolor="#111111",
            linewidth=0.85,
            zorder=2,
        )
        fig.patches.append(strip_rect)
        fig.text(
            strip_x + strip_w / 2.0,
            y0 + rh / 2.0,
            grp["strip"],
            fontsize=9.3,
            va="center",
            ha="center",
            color="#111111",
            linespacing=1.18,
            zorder=4,
        )

        # 2) Column a: horizontal bar plot with black capped error bars
        ax_a = fig.add_axes([col_a_x, y0, col_a_w, rh])
        ax_a.set_facecolor("#FFFFFF")

        # Put first item at top, last item at bottom
        y_pos = np.arange(n_items)[::-1]
        vals = np.array([it[1] for it in items])
        los = np.array([it[2] for it in items])
        his = np.array([it[3] for it in items])
        colors = [_bar_color(v, style) for v in vals]

        ax_a.barh(
            y_pos,
            vals,
            height=0.72,
            color=colors,
            edgecolor="none",
            zorder=2,
        )
        xerr = np.vstack([vals - los, his - vals])
        ax_a.errorbar(
            vals,
            y_pos,
            xerr=xerr,
            fmt="none",
            ecolor="#111111",
            elinewidth=1.45,
            capsize=2.2,
            capthick=1.1,
            zorder=4,
        )

        ax_a.set_xlim(0.0, 25.0)
        ax_a.set_ylim(-0.5 - (pad_units - 0.15) * 0.5, (n_items - 0.5) + (pad_units - 0.15) * 0.5)
        for sp in ax_a.spines.values():
            sp.set_edgecolor("#111111")
            sp.set_linewidth(0.85)

        ax_a.set_yticks([])
        # Draw outward y-ticks and right-aligned category labels to the left of the grey strip
        for k, (lbl, _v, _lo, _hi) in enumerate(items):
            yk = y_pos[k]
            # Convert data y to figure y for pixel-perfect alignment with strip outer left edge
            fig_y = y0 + rh * ((yk - ax_a.get_ylim()[0]) / (ax_a.get_ylim()[1] - ax_a.get_ylim()[0]))
            fig.lines.append(
                plt.Line2D(
                    [strip_x - 0.0055, strip_x],
                    [fig_y, fig_y],
                    transform=fig.transFigure,
                    color="#111111",
                    linewidth=0.85,
                    zorder=5,
                )
            )
            fig.text(
                strip_x - 0.010,
                fig_y,
                lbl,
                fontsize=9.0,
                va="center",
                ha="right",
                color="#111111",
            )

        if is_last:
            ax_a.set_xticks([0, 5, 10, 15, 20, 25])
            ax_a.set_xticklabels(["0", "5", "10", "15", "20", "25"], fontsize=9.8, color="#111111")
            ax_a.tick_params(axis="x", direction="out", length=4.5, width=0.85, pad=4)
            ax_a.set_xlabel("受访者占比 (%)", fontsize=10.5, labelpad=6, color="#111111")
        else:
            ax_a.set_xticks([])

        # 3) Column b: forest error-bar difference panel
        ax_b = fig.add_axes([col_b_x, y0, col_b_w, rh])
        ax_b.set_facecolor("#FFFFFF")
        ax_b.set_xlim(-0.06, 0.26)
        ax_b.set_ylim(0.0, 1.0)

        for sp in ax_b.spines.values():
            sp.set_edgecolor("#111111")
            sp.set_linewidth(0.85)

        ax_b.set_yticks([])

        # Dashed vertical zero reference line (stops below comparison title text)
        ax_b.plot(
            [0.0, 0.0],
            [0.0, 0.62],
            color=style["zero_color"],
            linewidth=1.55,
            linestyle=(0, (4.2, 4.2)),
            zorder=2,
        )

        # Comparison label at top-left inside panel
        ax_b.text(
            0.022,
            0.78,
            grp["diff_label"],
            transform=ax_b.transAxes,
            fontsize=9.7,
            va="center",
            ha="left",
            color="#111111",
            zorder=4,
        )

        # Horizontal confidence interval without end caps + circular point estimate
        ym = 0.36
        d = grp["diff"]
        d_lo = grp["diff_lo"]
        d_hi = grp["diff_hi"]
        ax_b.plot(
            [d_lo, d_hi],
            [ym, ym],
            color=style["marker_edge"],
            linewidth=1.55,
            solid_capstyle="butt",
            zorder=3,
        )
        ax_b.scatter(
            [d],
            [ym],
            s=68,
            facecolor=style["marker_face"],
            edgecolor=style["marker_edge"],
            linewidth=1.4,
            zorder=5,
        )

        # Boxed value annotation just to the right of upper CI end
        ax_b.text(
            d_hi + 0.011,
            ym,
            grp["diff_text"],
            fontsize=9.5,
            va="center",
            ha="left",
            color="#111111",
            bbox=dict(
                boxstyle="square,pad=0.30",
                facecolor="#FFFFFF",
                edgecolor=style["bar_box_edge"],
                linewidth=0.85,
            ),
            zorder=6,
        )

        if is_last:
            ax_b.set_xticks([0.0, 0.1, 0.2])
            ax_b.set_xticklabels(["0", "0.1", "0.2"], fontsize=9.8, color="#111111")
            ax_b.tick_params(axis="x", direction="out", length=4.5, width=0.85, pad=4)
            ax_b.set_xlabel("预测边际", fontsize=10.5, labelpad=6, color="#111111")
        else:
            ax_b.set_xticks([])

        curr_top = y0 - row_gap

    return fig


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    # Save with exact figure bounds + small margin so saved aspect ratio matches 1.085 tightly
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
