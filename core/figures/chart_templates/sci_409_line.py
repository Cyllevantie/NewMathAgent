import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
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
    """Return exact reference palette by default, or recolor when env hook is set."""
    recolor_on = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor_on or cmap_name:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            pal = (pal * 3)[:8]
        cm = plt.get_cmap(cmap_name) if cmap_name else None
        if recolor_on:
            bar_colors = {
                "B": pal[0],
                "O": pal[1],
                "T": pal[2],
            }
            trial_colors = {
                "l": pal[3],
                "d": pal[4],
            }
            arm_colors = {
                "l": pal[5],
                "d": pal[6],
            }
            feat_colors = {
                "Y": pal[7],
                "N": pal[0],
            }
            ev_colors = {
                "r": pal[1],
                "k": "#1D242B",
                "y": pal[5],
                "g": pal[2],
            }
            arrow_color = pal[3]
        else:
            bar_colors = {
                "B": matplotlib.colors.to_hex(cm(0.22)),
                "O": matplotlib.colors.to_hex(cm(0.78)),
                "T": matplotlib.colors.to_hex(cm(0.50)),
            }
            trial_colors = {
                "l": matplotlib.colors.to_hex(cm(0.32)),
                "d": matplotlib.colors.to_hex(cm(0.10)),
            }
            arm_colors = {
                "l": matplotlib.colors.to_hex(cm(0.68)),
                "d": matplotlib.colors.to_hex(cm(0.42)),
            }
            feat_colors = {
                "Y": matplotlib.colors.to_hex(cm(0.88)),
                "N": matplotlib.colors.to_hex(cm(0.18)),
            }
            ev_colors = {
                "r": matplotlib.colors.to_hex(cm(0.92)),
                "k": "#231F20",
                "y": matplotlib.colors.to_hex(cm(0.98)),
                "g": matplotlib.colors.to_hex(cm(0.58)),
            }
            arrow_color = matplotlib.colors.to_hex(cm(0.28))
    else:
        bar_colors = {
            "B": "#9BC1DD",
            "O": "#FDC684",
            "T": "#90D2C4",
        }
        trial_colors = {
            "l": "#6AADD6",
            "d": "#203468",
        }
        arm_colors = {
            "l": "#B4D88A",
            "d": "#09675F",
        }
        feat_colors = {
            "Y": "#F69174",
            "N": "#993720",
        }
        ev_colors = {
            "r": "#ED2627",
            "k": "#231F20",
            "y": "#F5EB18",
            "g": "#148241",
        }
        arrow_color = "#1A76BD"

    return bar_colors, trial_colors, arm_colors, feat_colors, ev_colors, arrow_color


# Each row: (sample_id, trial, arm, feat_c, group, length_months, end_state, events)
# end_state: "+" = 事件终止, ">" = 持续追踪
# events: list of (type, month) where type in {"r": 恶化, "k": 稳定, "y": 部分改善, "g": 完全改善}
DATA = [
    ("124", "l", "l", "N", "O", 4.2, "+", [("k", 2.7)]),
    ("162", "l", "l", "N", "O", 5.2, "+", [("r", 2.0), ("r", 2.9)]),
    ("166", "l", "l", "Y", "O", 9.1, ">", [("k", 2.4), ("k", 3.4), ("r", 4.6)]),
    ("149", "l", "l", "Y", "O", 10.5, "+", [("r", 2.1), ("r", 3.1), ("r", 4.3), ("r", 5.8)]),
    ("143", "l", "l", "Y", "O", 21.2, "+", [("r", 2.4), ("k", 3.5), ("k", 4.6), ("y", 7.3), ("k", 9.7), ("k", 12.6), ("r", 14.4)]),
    ("157", "l", "l", "N", "O", 27.5, "+", [("r", 1.8), ("r", 2.6), ("k", 3.6), ("y", 5.6), ("y", 7.8), ("y", 9.6), ("y", 11.5), ("r", 14.4)]),
    ("160", "l", "l", "Y", "O", 30.1, ">", [("r", 2.1)]),
    ("130", "l", "l", "Y", "O", 45.1, ">", [("k", 3.5), ("k", 6.0)]),
    ("38",  "l", "d", "Y", "O", 48.4, ">", [
        ("k", 3.6), ("k", 5.1), ("k", 6.3), ("k", 8.2), ("k", 9.8),
        ("k", 11.2), ("k", 13.0), ("k", 14.9), ("k", 17.0),
        ("y", 18.6), ("y", 21.2), ("y", 22.0), ("y", 25.4), ("r", 28.9),
    ]),
    ("0",   "d", "l", "Y", "O", 66.3, "+", [
        ("r", 1.7), ("r", 3.2), ("r", 4.7), ("r", 6.1),
        ("k", 9.0), ("k", 11.4), ("r", 14.9),
    ]),
    ("31",  "l", "l", "Y", "O", 70.4, ">", [
        ("k", 1.8), ("k", 3.4), ("k", 4.8), ("k", 6.4), ("k", 8.7),
        ("k", 10.2), ("k", 11.9), ("k", 12.9), ("k", 16.9), ("k", 19.1),
        ("k", 20.9), ("k", 23.0), ("k", 24.9), ("y", 27.5), ("k", 30.5),
        ("y", 33.5), ("k", 37.0), ("y", 39.8), ("k", 42.9), ("k", 45.9),
        ("k", 48.9), ("y", 52.1), ("k", 55.0), ("k", 58.0), ("k", 62.3),
        ("k", 65.4), ("k", 70.2),
    ]),
    ("44",  "l", "d", "N", "B", 1.5, "+", [("r", 1.2)]),
    ("115", "l", "d", "N", "B", 1.5, "+", [("r", 0.9)]),
    ("125", "l", "l", "Y", "B", 2.6, "+", [("r", 2.2)]),
    ("128", "l", "l", "Y", "B", 2.7, "+", [("r", 2.1)]),
    ("150", "l", "l", "Y", "B", 3.6, "+", [("r", 2.2)]),
    ("151", "l", "l", "Y", "B", 4.4, "+", [("r", 1.6)]),
    ("36",  "l", "d", "N", "B", 4.6, "+", [("r", 2.2), ("r", 3.6)]),
    ("119", "l", "l", "Y", "B", 5.5, "+", [("r", 2.5)]),
    ("137", "l", "l", "N", "B", 5.9, "+", [("r", 2.5)]),
    ("126", "l", "l", "Y", "B", 6.1, "+", [("r", 1.2)]),
    ("139", "l", "l", "Y", "B", 7.4, "+", [("r", 2.7), ("r", 5.5)]),
    ("19",  "l", "l", "Y", "B", 9.2, "+", [("r", 2.7), ("r", 3.7), ("r", 4.6), ("r", 5.5), ("r", 6.4)]),
    ("129", "l", "l", "Y", "B", 13.2, "+", [("r", 1.0)]),
    ("29",  "l", "l", "Y", "B", 14.4, "+", [("r", 1.8), ("r", 2.8), ("r", 3.8), ("r", 5.0), ("r", 7.7)]),
    ("121", "l", "l", "N", "T", 15.3, "+", [("k", 1.8), ("k", 3.6), ("k", 5.5)]),
    ("122", "l", "l", "N", "B", 16.6, "+", [("r", 1.7), ("r", 2.7), ("r", 3.7)]),
    ("163", "l", "l", "Y", "T", 21.8, ">", [("k", 2.6), ("r", 3.6), ("r", 4.4), ("r", 6.8)]),
    ("152", "l", "l", "Y", "T", 35.1, ">", [("g", 2.9)]),
    ("141", "l", "l", "Y", "B", 39.9, "+", [("k", 1.9), ("k", 4.2), ("r", 6.3)]),
    ("135", "l", "l", "Y", "B", 41.0, "+", [("r", 0.6)]),
    ("145", "l", "l", "Y", "B", 41.8, ">", [("k", 2.3), ("k", 4.1), ("k", 6.1), ("k", 8.0), ("k", 10.0), ("y", 11.9)]),
    ("146", "l", "l", "Y", "B", 42.0, ">", [
        ("r", 3.7), ("r", 4.7), ("r", 5.7),
        ("k", 7.7), ("k", 9.6), ("k", 11.4), ("k", 14.4), ("k", 16.6), ("k", 18.6),
        ("r", 20.6), ("r", 22.4), ("r", 24.6), ("r", 25.8),
    ]),
    ("69",  "l", "d", "Y", "T", 61.9, ">", [
        ("k", 1.9), ("r", 3.8), ("r", 5.1),
        ("y", 6.7), ("y", 8.6), ("y", 10.6), ("y", 12.7), ("y", 14.7),
        ("y", 16.4), ("y", 18.1), ("y", 19.6), ("y", 21.1), ("y", 22.7),
        ("y", 24.4), ("y", 26.2), ("y", 27.7), ("y", 29.4), ("y", 31.1),
    ]),
]


def draw_stealth_arrow(ax, x_start, y_center, color, length=1.55, head_len=1.00, half_h=0.37, lw=1.05):
    """Draw a crisp horizontal stealth arrow matching Nature swimmer plot style."""
    x_tip = x_start + length
    x_base = x_tip - head_len
    x_notch = x_base + head_len * 0.28
    # Stem
    ax.plot([x_start, x_notch], [y_center, y_center], color=color, lw=lw, solid_capstyle="butt", zorder=5)
    # Arrowhead polygon (concave back)
    verts = [
        (x_tip, y_center),
        (x_base, y_center - half_h),
        (x_notch, y_center),
        (x_base, y_center + half_h),
    ]
    poly = mpatches.Polygon(verts, closed=True, facecolor=color, edgecolor="none", zorder=6)
    ax.add_patch(poly)


def draw_legend_arrow(fig, x, y, color, width_fig=0.014, height_fig=0.010):
    """Draw a compact stealth arrow glyph inside the figure legend."""
    x_tip = x + width_fig
    x_base = x_tip - width_fig * 0.62
    x_notch = x_base + width_fig * 0.16
    line = Line2D([x, x_notch], [y, y], color=color, lw=1.0, transform=fig.transFigure, clip_on=False)
    fig.add_artist(line)
    verts = [
        (x_tip, y),
        (x_base, y - height_fig * 0.50),
        (x_notch, y),
        (x_base, y + height_fig * 0.50),
    ]
    poly = mpatches.Polygon(verts, closed=True, facecolor=color, edgecolor="none", transform=fig.transFigure, clip_on=False)
    fig.add_artist(poly)


def main():
    bar_colors, trial_colors, arm_colors, feat_colors, ev_colors, arrow_color = _resolve_colors()

    fig_w, fig_h = 11.23, 8.117  # 1348x974 => ar = 1.3835
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Invisible corner anchors to guarantee exact aspect ratio under bbox_inches="tight"
    fig.text(0.008, 0.990, " ", fontsize=1)
    fig.text(0.992, 0.010, " ", fontsize=1)

    n_rows = len(DATA)
    y_top, y_bot = -0.70, n_rows - 0.30
    y_span = y_bot - y_top

    ax_bot = 0.278
    ax_h = 0.642
    ax_main_left = 0.155
    ax_main_w = 0.775

    ax = fig.add_axes([ax_main_left, ax_bot, ax_main_w, ax_h])
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(-1.42, 74.0)
    ax.set_ylim(y_bot, y_top)

    # Spines: only left (divider) and bottom (x-axis)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#231F20")
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_color("#231F20")
    ax.spines["bottom"].set_linewidth(0.85)

    xticks = np.arange(0, 73, 6)
    ax.set_xticks(xticks)
    ax.set_xticklabels([str(int(t)) for t in xticks], fontsize=10.5, color="#1A1A1A")
    ax.tick_params(axis="x", which="major", length=4.0, width=0.85, color="#231F20", pad=4.2)
    ax.set_yticks([])

    ax.set_xlabel("基线后时间（月）", fontsize=11.0, color="#1A1A1A", labelpad=9.0)

    # Aligned metadata axes on the left (zero gap issue, exact y-alignment)
    ax_meta_left = 0.056
    ax_meta_w = 0.095
    ax_meta = fig.add_axes([ax_meta_left, ax_bot, ax_meta_w, ax_h])
    ax_meta.set_facecolor("none")
    ax_meta.set_xlim(0.0, 1.0)
    ax_meta.set_ylim(y_bot, y_top)
    ax_meta.axis("off")

    # Compute square size in ax_meta data coordinates so patches are exact squares
    row_h_in = (fig_h * ax_h) / y_span
    sq_frac = 0.69
    sq_h_data = sq_frac
    sq_side_in = sq_h_data * row_h_in
    sq_w_data = sq_side_in / (fig_w * ax_meta_w)

    col_centers = [0.51, 0.69, 0.87]

    bar_h = 0.78
    for i, (sid, tr, ar, fc, grp, length, end_state, events) in enumerate(DATA):
        # Horizontal swimmer bar
        rect = mpatches.Rectangle(
            (0.0, i - bar_h / 2.0),
            length,
            bar_h,
            facecolor=bar_colors[grp],
            edgecolor="#231F20",
            linewidth=0.72,
            zorder=2,
        )
        ax.add_patch(rect)

        # Response event markers inside bar
        for etype, emonth in events:
            if etype == "r":
                ax.plot(emonth, i, marker="^", markersize=6.1, markerfacecolor=ev_colors["r"],
                        markeredgecolor="none", linestyle="none", zorder=4)
            elif etype == "k":
                ax.plot(emonth, i, marker="o", markersize=5.2, markerfacecolor=ev_colors["k"],
                        markeredgecolor="none", linestyle="none", zorder=4)
            elif etype == "y":
                ax.plot(emonth, i, marker="s", markersize=5.0, markerfacecolor=ev_colors["y"],
                        markeredgecolor="none", linestyle="none", zorder=4)
            elif etype == "g":
                ax.plot(emonth, i, marker="D", markersize=5.8, markerfacecolor=ev_colors["g"],
                        markeredgecolor="none", linestyle="none", zorder=4)

        # End state marker
        if end_state == "+":
            ax.plot(length, i, marker="+", markersize=8.2, markeredgewidth=1.30,
                    color="#1A1A1A", linestyle="none", zorder=6)
        else:
            draw_stealth_arrow(ax, length + 0.08, i, arrow_color, length=1.55, head_len=1.00, half_h=0.37, lw=1.08)

        # Left sample ID label
        ax_meta.text(0.40, i, sid, ha="right", va="center", fontsize=9.5, color="#1A1A1A")

        # 3 metadata square cells
        for cx, cell_color in zip(col_centers, [trial_colors[tr], arm_colors[ar], feat_colors[fc]]):
            sq = mpatches.Rectangle(
                (cx - sq_w_data / 2.0, i - sq_h_data / 2.0),
                sq_w_data,
                sq_h_data,
                facecolor=cell_color,
                edgecolor="#231F20",
                linewidth=0.66,
                zorder=3,
            )
            ax_meta.add_patch(sq)

    # Vertical panel axis title (leftmost)
    fig.text(0.050, ax_bot + ax_h * 0.50, "入组样本", rotation=90,
             ha="center", va="center", fontsize=11.0, color="#1A1A1A")

    # Panel letter 'b'
    fig.text(0.043, 0.928, "b", ha="left", va="center", fontsize=17.5, fontweight="bold", color="#1A1A1A")

    # Vertical column labels below metadata columns
    col_x_fig = [
        ax_meta_left + ax_meta_w * 0.30,
        ax_meta_left + ax_meta_w * col_centers[0],
        ax_meta_left + ax_meta_w * col_centers[1],
        ax_meta_left + ax_meta_w * col_centers[2],
    ]
    col_labels = ["样本编号", "试验批次", "运行模式", "特征 C 标记"]
    for xf, lbl in zip(col_x_fig, col_labels):
        fig.text(xf, ax_bot - 0.015, lbl, rotation=90, ha="center", va="top",
                 fontsize=9.2, color="#1A1A1A")

    # Bottom 5-section legend
    leg_y_title = 0.160
    leg_y_rows = [0.125, 0.094, 0.063]
    sw_w = 0.0138
    sw_h = sw_w * (fig_w / fig_h)

    def add_swatch_item(x, y, color, text):
        rect = mpatches.Rectangle(
            (x, y - sw_h / 2.0), sw_w, sw_h,
            facecolor=color, edgecolor="#231F20", linewidth=0.72,
            transform=fig.transFigure, clip_on=False,
        )
        fig.add_artist(rect)
        fig.text(x + sw_w + 0.0065, y, text, ha="left", va="center", fontsize=10.2, color="#1A1A1A")

    # 1. 样本分组
    x1 = 0.166
    fig.text(x1, leg_y_title, "样本分组", ha="left", va="center", fontsize=10.5, color="#1A1A1A")
    add_swatch_item(x1, leg_y_rows[0], bar_colors["B"], "A 与 B 基准型")
    add_swatch_item(x1, leg_y_rows[1], bar_colors["O"], "特征 A 变异型")
    add_swatch_item(x1, leg_y_rows[2], bar_colors["T"], "特征 B 变异型")

    # 2. 试验批次
    x2 = 0.348
    fig.text(x2, leg_y_title, "试验批次", ha="left", va="center", fontsize=10.5, color="#1A1A1A")
    add_swatch_item(x2, leg_y_rows[0], trial_colors["l"], "批次 I（ST-01）")
    add_swatch_item(x2, leg_y_rows[1], trial_colors["d"], "批次 II（ST-02）")

    # 3. 运行模式
    x3 = 0.510
    fig.text(x3, leg_y_title, "运行模式", ha="left", va="center", fontsize=10.5, color="#1A1A1A")
    add_swatch_item(x3, leg_y_rows[0], arm_colors["l"], "联合模式")
    add_swatch_item(x3, leg_y_rows[1], arm_colors["d"], "顺序模式")

    # 4. 特征 C 标记
    x4 = 0.630
    fig.text(x4, leg_y_title, "特征 C 标记", ha="left", va="center", fontsize=10.5, color="#1A1A1A")
    add_swatch_item(x4, leg_y_rows[0], feat_colors["Y"], "是")
    add_swatch_item(x4, leg_y_rows[1], feat_colors["N"], "否")

    # 5. 综合响应与终态
    x5a = 0.742
    x5b = 0.848
    fig.text(x5a, leg_y_title, "综合响应与终态", ha="left", va="center", fontsize=10.5, color="#1A1A1A")

    # Left sub-column: red triangle, black circle, yellow square
    m_x = x5a + 0.006
    fig.add_artist(Line2D([m_x], [leg_y_rows[0]], marker="^", markersize=6.6, markerfacecolor=ev_colors["r"],
                          markeredgecolor="none", linestyle="none", transform=fig.transFigure))
    fig.text(m_x + 0.012, leg_y_rows[0], "状态恶化", ha="left", va="center", fontsize=10.2, color="#1A1A1A")

    fig.add_artist(Line2D([m_x], [leg_y_rows[1]], marker="o", markersize=6.0, markerfacecolor=ev_colors["k"],
                          markeredgecolor="none", linestyle="none", transform=fig.transFigure))
    fig.text(m_x + 0.012, leg_y_rows[1], "状态稳定", ha="left", va="center", fontsize=10.2, color="#1A1A1A")

    fig.add_artist(Line2D([m_x], [leg_y_rows[2]], marker="s", markersize=5.8, markerfacecolor=ev_colors["y"],
                          markeredgecolor="none", linestyle="none", transform=fig.transFigure))
    fig.text(m_x + 0.012, leg_y_rows[2], "部分改善", ha="left", va="center", fontsize=10.2, color="#1A1A1A")

    # Right sub-column: green diamond, black plus, blue ongoing arrow
    m_x2 = x5b + 0.006
    fig.add_artist(Line2D([m_x2], [leg_y_rows[0]], marker="D", markersize=6.4, markerfacecolor=ev_colors["g"],
                          markeredgecolor="none", linestyle="none", transform=fig.transFigure))
    fig.text(m_x2 + 0.013, leg_y_rows[0], "完全改善", ha="left", va="center", fontsize=10.2, color="#1A1A1A")

    fig.add_artist(Line2D([m_x2], [leg_y_rows[1]], marker="+", markersize=8.2, markeredgewidth=1.35,
                          color="#1A1A1A", linestyle="none", transform=fig.transFigure))
    fig.text(m_x2 + 0.013, leg_y_rows[1], "事件终止", ha="left", va="center", fontsize=10.2, color="#1A1A1A")

    draw_legend_arrow(fig, x5b - 0.002, leg_y_rows[2], arrow_color, width_fig=0.0155, height_fig=0.012)
    fig.text(m_x2 + 0.013, leg_y_rows[2], "持续追踪", ha="left", va="center", fontsize=10.2, color="#1A1A1A")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
