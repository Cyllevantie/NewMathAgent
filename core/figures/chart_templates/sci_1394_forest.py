import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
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


def _resolve_theme():
    """Return theme dict: exact Nature B&W by default, palette-recolored when requested."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    is_recolor = bool(pal_env or custom_env or cmap_env)

    if not is_recolor:
        return {
            "is_recolor": False,
            "rule": "#000000",
            "text": "#000000",
            "header_text": "#000000",
            "header_bg": None,
            "zebra_bg": None,
            "panel_label": "#000000",
            "ref_line": "#999999",
            "axis": "#000000",
            "group_colors": ["#000000", "#000000", "#000000", "#000000"],
        }

    if pal_env or custom_env:
        base = list(get_palette("auto"))
    else:
        cmap = plt.get_cmap(cmap_env)
        base = [matplotlib.colors.to_hex(cmap(v)) for v in (0.18, 0.42, 0.66, 0.85)]

    while len(base) < 4:
        base = base + base

    return {
        "is_recolor": True,
        "rule": base[0],
        "text": "#1C2430",
        "header_text": "#FFFFFF",
        "header_bg": base[0],
        "zebra_bg": base[1],
        "panel_label": base[0],
        "ref_line": base[1],
        "axis": base[0],
        "group_colors": base[:4],
    }


def _draw_panel(
    ax,
    *,
    panel_label,
    y_label,
    y_top_rule,
    y_header,
    y_mid_rule,
    y_bot_rule,
    row_ys,
    headers,
    header_xs,
    header_aligns,
    rows,
    forest_xlim,
    forest_x0,
    forest_x1,
    ref_val,
    ticks,
    tick_labels,
    xlabel,
    theme,
    is_panel_c=False,
    col_xs=None,
    fs_header=8.7,
    fs_body=8.5,
    fs_tick=8.2,
    fs_xlabel=8.4,
    fs_panel=12.5,
    x_left=0.7,
    x_right=99.3,
):
    x_scale = (forest_x1 - forest_x0) / (forest_xlim[1] - forest_xlim[0])

    def map_x(val):
        return forest_x0 + (val - forest_xlim[0]) * x_scale

    # Optional recolor background shading (kept strictly absent in default B&W mode)
    if theme["is_recolor"]:
        ax.add_patch(
            Rectangle(
                (x_left, y_mid_rule),
                x_right - x_left,
                y_top_rule - y_mid_rule,
                facecolor=theme["header_bg"],
                edgecolor="none",
                alpha=0.88,
                zorder=0.2,
            )
        )
        # Subtle alternating group/row tint for strong palette visibility
        for idx, ry in enumerate(row_ys):
            if idx % 2 == 1:
                half_h = (row_ys[0] - row_ys[1]) * 0.5 if len(row_ys) > 1 else 1.3
                ax.add_patch(
                    Rectangle(
                        (x_left, ry - half_h),
                        x_right - x_left,
                        half_h * 2.0,
                        facecolor=theme["zebra_bg"],
                        edgecolor="none",
                        alpha=0.22,
                        zorder=0.1,
                    )
                )

    # Panel letter (a, b, c)
    ax.text(
        x_left,
        y_label,
        panel_label,
        fontsize=fs_panel,
        fontweight="bold",
        color=theme["panel_label"],
        va="center",
        ha="left",
    )

    # Top and mid horizontal rules
    ax.plot([x_left, x_right], [y_top_rule, y_top_rule], color=theme["rule"], lw=1.05, solid_capstyle="butt", zorder=2)
    ax.plot([x_left, x_right], [y_mid_rule, y_mid_rule], color=theme["rule"], lw=0.85, solid_capstyle="butt", zorder=2)

    # Bottom horizontal rule broken around forest x-axis
    gap_pad = 0.75
    ax.plot([x_left, forest_x0 - gap_pad], [y_bot_rule, y_bot_rule], color=theme["rule"], lw=0.95, solid_capstyle="butt", zorder=2)
    ax.plot([forest_x1 + gap_pad, x_right], [y_bot_rule, y_bot_rule], color=theme["rule"], lw=0.95, solid_capstyle="butt", zorder=2)

    # Column headers
    for text, hx, ha in zip(headers, header_xs, header_aligns):
        ax.text(
            hx,
            y_header,
            text,
            fontsize=fs_header,
            fontweight="normal",
            color=theme["header_text"],
            va="center",
            ha=ha,
            zorder=3,
        )

    # Vertical dotted null/reference line inside forest panel
    x_ref = map_x(ref_val)
    ax.plot(
        [x_ref, x_ref],
        [y_bot_rule + 0.15, y_mid_rule - 0.15],
        color=theme["ref_line"],
        lw=0.85,
        linestyle=(0, (1.2, 2.2)),
        zorder=1,
    )

    # Data rows & forest points/errorbars
    group_colors = theme["group_colors"]
    for row, ry in zip(rows, row_ys):
        grp_idx = row["group_idx"]
        c_pt = group_colors[grp_idx % len(group_colors)]

        if row["exposure"]:
            ax.text(
                col_xs["exposure"],
                ry,
                row["exposure"],
                fontsize=fs_body,
                color=theme["text"],
                va="center",
                ha="left",
                zorder=3,
            )

        ax.text(
            col_xs["outcome"],
            ry,
            row["outcome"],
            fontsize=fs_body,
            color=theme["text"],
            va="center",
            ha="left",
            zorder=3,
        )

        ax.text(
            col_xs["n"],
            ry,
            row["n"],
            fontsize=fs_body,
            color=theme["text"],
            va="center",
            ha="left",
            zorder=3,
        )

        # Forest CI bar & point
        est_x = map_x(row["est"])
        lo_raw, hi_raw = row["ci"]
        clipped_left = lo_raw < forest_xlim[0]
        clipped_right = hi_raw > forest_xlim[1]
        lo_x = map_x(max(lo_raw, forest_xlim[0]))
        hi_x = map_x(min(hi_raw, forest_xlim[1]))

        if clipped_left:
            ax.annotate(
                "",
                xy=(lo_x - 0.12, ry),
                xytext=(hi_x, ry),
                arrowprops=dict(arrowstyle="-|>", color=c_pt, lw=1.1, mutation_scale=7.5, shrinkA=0, shrinkB=0),
                zorder=3,
            )
        elif clipped_right:
            ax.annotate(
                "",
                xy=(hi_x + 0.12, ry),
                xytext=(lo_x, ry),
                arrowprops=dict(arrowstyle="-|>", color=c_pt, lw=1.1, mutation_scale=7.5, shrinkA=0, shrinkB=0),
                zorder=3,
            )
        else:
            ax.plot([lo_x, hi_x], [ry, ry], color=c_pt, lw=1.15, solid_capstyle="butt", zorder=3)

        ax.scatter(
            [est_x],
            [ry],
            s=22 if not theme["is_recolor"] else 28,
            color=c_pt,
            edgecolors=c_pt,
            linewidths=0.4,
            zorder=4,
        )

        ax.text(
            col_xs["est"],
            ry,
            row["est_text"],
            fontsize=fs_body,
            color=theme["text"],
            va="center",
            ha="left",
            zorder=3,
        )

        if not is_panel_c and row.get("unit"):
            ax.text(
                col_xs["unit"],
                ry,
                row["unit"],
                fontsize=fs_body,
                color=theme["text"],
                va="center",
                ha="left",
                zorder=3,
            )

        ax.text(
            col_xs["p"],
            ry,
            row["p"],
            fontsize=fs_body,
            color=theme["text"],
            va="center",
            ha="left",
            zorder=3,
        )

        ax.text(
            col_xs["freq"],
            ry,
            row["freq"],
            fontsize=fs_body,
            color=theme["text"],
            va="center",
            ha="left",
            zorder=3,
        )

    # Embedded forest x-axis aligned on the bottom rule
    ax.plot([forest_x0, forest_x1], [y_bot_rule, y_bot_rule], color=theme["axis"], lw=0.95, solid_capstyle="butt", zorder=2)
    tick_len = 0.95
    for tv, tl in zip(ticks, tick_labels):
        tx = map_x(tv)
        ax.plot([tx, tx], [y_bot_rule, y_bot_rule - tick_len], color=theme["axis"], lw=0.9, solid_capstyle="butt", zorder=2)
        ax.text(
            tx,
            y_bot_rule - tick_len - 1.35,
            tl,
            fontsize=fs_tick,
            color=theme["text"],
            va="center",
            ha="center",
            zorder=3,
        )

    ax.text(
        0.5 * (forest_x0 + forest_x1),
        y_bot_rule - tick_len - 3.85,
        xlabel,
        fontsize=fs_xlabel,
        color=theme["text"],
        va="center",
        ha="center",
        zorder=3,
    )


def build_figure(out_png):
    theme = _resolve_theme()

    # Exact aspect ratio matching reference image (2127 x 1433, AR = 1.4843)
    fig = plt.figure(figsize=(10.635, 7.165), facecolor="#FFFFFF")
    ax = fig.add_axes([0.006, 0.008, 0.988, 0.984], facecolor="#FFFFFF")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    # Panel a data (standardized beta scale ~ SD: 18.5 kPa, 9.8 kPa, 3950 nW m^-2)
    rows_a = [
        {"group_idx": 0, "exposure": "配置 M1：参数 A1（衰减型）", "outcome": "峰值响应压力", "n": "658,975/21,263/197", "est": 0.061, "ci": (0.050, 0.072), "est_text": "1.13 (0.92 至 1.33)", "unit": "kPa", "p": r"$1.3 \times 10^{-26}$", "freq": "3.16"},
        {"group_idx": 0, "exposure": "", "outcome": "基线稳态压力", "n": "658,545/21,248/197", "est": 0.060, "ci": (0.048, 0.072), "est_text": "0.59 (0.47 至 0.71)", "unit": "kPa", "p": r"$1.1 \times 10^{-21}$", "freq": "3.16"},
        {"group_idx": 0, "exposure": "", "outcome": "瞬态信号 A", "n": "77,021/2,554/18", "est": 0.048, "ci": (0.013, 0.083), "est_text": "188.84 (50.98 至 326.71)", "unit": r"$\mathrm{nW\ m^{-2}}$", "p": "0.0073", "freq": "3.23"},
        {"group_idx": 1, "exposure": "配置 M1：参数 A2（衰减型）", "outcome": "峰值响应压力", "n": "667,895/1,034/1", "est": 0.135, "ci": (0.084, 0.185), "est_text": "2.49 (1.55 至 3.42)", "unit": "kPa", "p": r"$1.9 \times 10^{-7}$", "freq": "0.15"},
        {"group_idx": 1, "exposure": "", "outcome": "基线稳态压力", "n": "667,445/1,039/1", "est": 0.132, "ci": (0.076, 0.187), "est_text": "1.29 (0.74 至 1.83)", "unit": "kPa", "p": r"$3.5 \times 10^{-6}$", "freq": "0.16"},
        {"group_idx": 1, "exposure": "", "outcome": "综合信号 B", "n": "76,300/121/0", "est": 0.268, "ci": (0.105, 0.431), "est_text": "1,058.14 (415.17 至 1,701.10)", "unit": r"$\mathrm{nW\ m^{-2}}$", "p": "0.0013", "freq": "0.16"},
        {"group_idx": 2, "exposure": "配置 M1：参数 B1（增强型）", "outcome": "峰值响应压力", "n": "674,628/4,610/8", "est": -0.051, "ci": (-0.075, -0.028), "est_text": r"$-$0.95 ($-$1.39 至 $-$0.51)", "unit": "kPa", "p": r"$2.8 \times 10^{-5}$", "freq": "0.68"},
        {"group_idx": 2, "exposure": "", "outcome": "基线稳态压力", "n": "674,194/4,599/8", "est": -0.057, "ci": (-0.084, -0.031), "est_text": r"$-$0.56 ($-$0.82 至 $-$0.30)", "unit": "kPa", "p": r"$2.0 \times 10^{-5}$", "freq": "0.68"},
        {"group_idx": 2, "exposure": "", "outcome": "综合信号 B", "n": "78,258/531/0", "est": -0.046, "ci": (-0.122, 0.030), "est_text": r"$-$182.65 ($-$483.00 至 117.71)", "unit": r"$\mathrm{nW\ m^{-2}}$", "p": "0.233", "freq": "0.67"},
        {"group_idx": 3, "exposure": "配置 M1：截断工况，占比 < 1%", "outcome": "峰值响应压力", "n": "680,142/558/0", "est": 0.100, "ci": (0.031, 0.170), "est_text": "1.85 (0.57 至 3.14)", "unit": "kPa", "p": "0.0047", "freq": "0.08"},
        {"group_idx": 3, "exposure": "", "outcome": "基线稳态压力", "n": "679,696/559/0", "est": 0.064, "ci": (-0.011, 0.141), "est_text": r"0.63 ($-$0.11 至 1.38)", "unit": "kPa", "p": "0.097", "freq": "0.08"},
        {"group_idx": 3, "exposure": "", "outcome": "综合信号 B", "n": "78,195/85/0", "est": 0.207, "ci": (0.017, 0.397), "est_text": "818.95 (68.04 至 1,569.86)", "unit": r"$\mathrm{nW\ m^{-2}}$", "p": "0.033", "freq": "0.11"},
    ]

    # Panel b data (standardized beta scale [-0.2, 0.2])
    rows_b = [
        {"group_idx": 0, "exposure": "配置 M1：衰减型集合，占比 < 1%", "outcome": "峰值响应压力", "n": "307,842/10,886/89", "est": 0.067, "ci": (0.051, 0.082), "est_text": "1.24 (0.95 至 1.52)", "unit": "kPa", "p": r"$3.9 \times 10^{-17}$", "freq": "3.44"},
        {"group_idx": 0, "exposure": "", "outcome": "基线稳态压力", "n": "307,689/10,886/89", "est": 0.071, "ci": (0.055, 0.089), "est_text": "0.70 (0.54 至 0.87)", "unit": "kPa", "p": r"$2.5 \times 10^{-16}$", "freq": "3.44"},
        {"group_idx": 0, "exposure": "", "outcome": "综合信号 B", "n": "45,287/1,631/10", "est": 0.055, "ci": (0.011, 0.099), "est_text": "165.07 (34.38 至 295.76)", "unit": r"$\mathrm{nW\ m^{-2}}$", "p": "0.013", "freq": "3.49"},
        {"group_idx": 1, "exposure": "配置 M1：增强型集合，占比 < 1%", "outcome": "峰值响应压力", "n": "316,004/2,287/5", "est": -0.045, "ci": (-0.079, -0.011), "est_text": r"$-$0.83 ($-$1.46 至 $-$0.21)", "unit": "kPa", "p": "0.0089", "freq": "0.72"},
        {"group_idx": 1, "exposure": "", "outcome": "基线稳态压力", "n": "315,858/2,280/5", "est": -0.056, "ci": (-0.094, -0.019), "est_text": r"$-$0.55 ($-$0.92 至 $-$0.19)", "unit": "kPa", "p": "0.0031", "freq": "0.72"},
        {"group_idx": 1, "exposure": "", "outcome": "综合信号 B", "n": "46,091/323/0", "est": -0.102, "ci": (-0.212, -0.004), "est_text": r"$-$298.12 ($-$584.22 至 $-$12.03)", "unit": r"$\mathrm{nW\ m^{-2}}$", "p": "0.041", "freq": "0.69"},
    ]

    # Panel c data (OR scale [0.7, 1.3])
    rows_c = [
        {"group_idx": 0, "exposure": "配置 M1：衰减型集合，占比 < 1%", "outcome": "系统失效事件", "n": "异常: 44,853/1,510/13   对照: 219,175/7,236/61", "est": 1.07, "ci": (1.01, 1.14), "est_text": "1.07 (1.01 至 1.14)", "p": "0.034", "freq": "3.23"},
        {"group_idx": 1, "exposure": "配置 M1：增强型集合，占比 < 1%", "outcome": "系统失效事件", "n": "异常: 46,066/309/1   对照: 224,773/1,695/4", "est": 0.91, "ci": (0.79, 1.04), "est_text": "0.91 (0.79 至 1.04)", "p": "0.154", "freq": "0.74"},
    ]

    col_xs_ab = {
        "exposure": 0.9,
        "outcome": 23.0,
        "n": 36.6,
        "est": 63.3,
        "unit": 81.8,
        "p": 87.2,
        "freq": 94.3,
    }
    headers_ab = [
        "扰动因子",
        "响应指标",
        "样本量 (基准/混合/变异)",
        r"$\beta$ (95% 置信区间)",
        "单位",
        r"$P$",
        "占比 (%)",
    ]
    header_xs_ab = [0.9, 23.0, 36.6, 63.3, 81.8, 87.2, 94.3]
    header_aligns_ab = ["left"] * 7

    col_xs_c = {
        "exposure": 0.9,
        "outcome": 23.0,
        "n": 36.6,
        "est": 74.6,
        "p": 87.2,
        "freq": 94.3,
    }
    headers_c = [
        "扰动因子",
        "响应指标",
        "样本量 (基准/混合/变异)",
        "OR (95% 置信区间)",
        r"$P$",
        "占比 (%)",
    ]
    header_xs_c = [0.9, 23.0, 36.6, 74.6, 87.2, 94.3]
    header_aligns_c = ["left"] * 6

    # Panel a layout
    _draw_panel(
        ax,
        panel_label="a",
        y_label=97.6,
        y_top_rule=95.3,
        y_header=93.4,
        y_mid_rule=91.5,
        y_bot_rule=59.2,
        row_ys=np.linspace(89.3, 61.3, len(rows_a)),
        headers=headers_ab,
        header_xs=header_xs_ab,
        header_aligns=header_aligns_ab,
        rows=rows_a,
        forest_xlim=(-0.5, 0.5),
        forest_x0=50.5,
        forest_x1=61.4,
        ref_val=0.0,
        ticks=[-0.5, 0.0, 0.5],
        tick_labels=[r"$-$0.5", "0", "0.5"],
        xlabel=r"$\beta$ 标准化效应 (单阶)",
        theme=theme,
        col_xs=col_xs_ab,
    )

    # Panel b layout
    _draw_panel(
        ax,
        panel_label="b",
        y_label=51.1,
        y_top_rule=48.8,
        y_header=46.9,
        y_mid_rule=45.0,
        y_bot_rule=27.5,
        row_ys=np.linspace(42.7, 29.8, len(rows_b)),
        headers=headers_ab,
        header_xs=header_xs_ab,
        header_aligns=header_aligns_ab,
        rows=rows_b,
        forest_xlim=(-0.2, 0.2),
        forest_x0=50.5,
        forest_x1=61.4,
        ref_val=0.0,
        ticks=[-0.2, 0.0, 0.2],
        tick_labels=[r"$-$0.2", "0", "0.2"],
        xlabel=r"$\beta$ 标准化效应 (单阶)",
        theme=theme,
        col_xs=col_xs_ab,
    )

    # Panel c layout
    _draw_panel(
        ax,
        panel_label="c",
        y_label=19.4,
        y_top_rule=17.1,
        y_header=15.2,
        y_mid_rule=13.3,
        y_bot_rule=5.9,
        row_ys=np.array([10.9, 8.2]),
        headers=headers_c,
        header_xs=header_xs_c,
        header_aligns=header_aligns_c,
        rows=rows_c,
        forest_xlim=(0.7, 1.3),
        forest_x0=64.0,
        forest_x1=72.8,
        ref_val=1.0,
        ticks=[0.7, 1.0, 1.3],
        tick_labels=["0.7", "1.0", "1.3"],
        xlabel="OR (单阶)",
        theme=theme,
        is_panel_c=True,
        col_xs=col_xs_c,
    )

    out_path = Path(out_png)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out)
