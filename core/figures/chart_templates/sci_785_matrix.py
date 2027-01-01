# -*- coding: utf-8 -*-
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
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _sample_cmap_hex(cmap_name, n):
    cmap = plt.get_cmap(cmap_name)
    pts = np.linspace(0.08, 0.92, max(n, 1))
    return [mcolors.to_hex(cmap(p)) for p in pts]


def _build_recolor_list(n):
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if cmap_env:
        return _sample_cmap_hex(cmap_env, n), True
    if pal_env or cust_env:
        base = list(get_palette("auto"))
        if not base:
            return None, False
        if len(base) >= n:
            return [mcolors.to_hex(c) for c in base[:n]], True
        # Smoothly expand via LinearSegmentedColormap so all n categories are distinct
        seg = mcolors.LinearSegmentedColormap.from_list("nma_exp", base)
        return [mcolors.to_hex(seg(i / max(n - 1, 1))) for i in range(n)], True
    return None, False


def _tint_hex(hex_color, factor=0.82):
    r, g, b = mcolors.to_rgb(hex_color)
    r = 1.0 - (1.0 - r) * (1.0 - factor)
    g = 1.0 - (1.0 - g) * (1.0 - factor)
    b = 1.0 - (1.0 - b) * (1.0 - factor)
    return mcolors.to_hex((r, g, b))


def _darken_hex(hex_color, factor=0.45):
    r, g, b = mcolors.to_rgb(hex_color)
    return mcolors.to_hex((r * factor, g * factor, b * factor))


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Exact reference aspect ratio: 3397 / 2424 = 1.4014
    fig = plt.figure(figsize=(14.014, 10.0), facecolor="#FFFFFF")

    # Invisible full-canvas anchor to lock aspect ratio under bbox_inches="tight"
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.set_xticks([])
    ax_bg.set_yticks([])
    ax_bg.plot([0.002, 0.998], [0.002, 0.998], color="#FFFFFF", linewidth=0.1, alpha=1.0)

    # ------------------------------------------------------------------
    # Desensitized & Chinese-localized categories and reference palette
    # ------------------------------------------------------------------
    cat_labels = ["类型A", "类型B", "类型C", "其他"]
    cat_colors_ref = {
        "类型A": "#DA0018",
        "类型B": "#2C69A8",
        "类型C": "#40A339",
        "其他": "#853692",
    }

    chan_labels = ["通道R1", "通道R2"]
    chan_colors_ref = {
        "通道R1": "#43B5F4",
        "通道R2": "#992BAE",
    }

    site_labels = ["位点12", "位点13", "位点61"]
    site_colors_ref = {
        "位点12": "#FEC26C",
        "位点13": "#FD997F",
        "位点61": "#AE9994",
    }

    src_labels = ["在线流", "离线块"]
    src_colors_ref = {
        "在线流": "#8AD3F4",
        "离线块": "#EF78A2",
    }

    stage_labels = ["终末阶段", "基线阶段"]
    stage_colors_ref = {
        "终末阶段": "#F8D2CF",
        "基线阶段": "#CCF4DC",
    }

    mod_labels = [f"模块{i}" for i in range(1, 17)]
    mod_colors_ref = {
        "模块1": "#7DCBBB",
        "模块2": "#D9F3AA",
        "模块3": "#DAD6B9",
        "模块4": "#BE9DB8",
        "模块5": "#F16C65",
        "模块6": "#978EA3",
        "模块7": "#A2A395",
        "模块8": "#EEAB50",
        "模块9": "#AFD357",
        "模块10": "#D6CAA4",
        "模块11": "#EBC5DA",
        "模块12": "#CEC9CF",
        "模块13": "#B27BB5",
        "模块14": "#B7AAB4",
        "模块15": "#D1E99F",
        "模块16": "#FEEC5C",
    }

    evt_labels = ["单点型", "一级型", "二级型", "三级型", "拼接型", "增益型", "缺失型", "终止型"]
    evt_colors_ref = {
        "单点型": "#57B993",
        "一级型": "#F97850",
        "二级型": "#7B8DBF",
        "三级型": "#DF72B6",
        "拼接型": "#98D343",
        "增益型": "#FED325",
        "缺失型": "#DDB883",
        "终止型": "#A4A4A4",
    }

    cell_dark_ref = "#363739"
    bar_yes_ref = "#7F939E"
    bar_no_ref = "#EAEAEA"

    # Optional recolor override when NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP is set
    recolor_list, is_recolor = _build_recolor_list(16)
    if is_recolor and recolor_list:
        cat_colors = {k: recolor_list[i % len(recolor_list)] for i, k in enumerate(cat_labels)}
        chan_colors = {k: recolor_list[(i + 2) % len(recolor_list)] for i, k in enumerate(chan_labels)}
        site_colors = {k: recolor_list[(i + 4) % len(recolor_list)] for i, k in enumerate(site_labels)}
        src_colors = {k: recolor_list[(i + 6) % len(recolor_list)] for i, k in enumerate(src_labels)}
        stage_colors = {k: _tint_hex(recolor_list[(i + 8) % len(recolor_list)], 0.35) for i, k in enumerate(stage_labels)}
        mod_colors = {k: recolor_list[i % len(recolor_list)] for i, k in enumerate(mod_labels)}
        evt_colors = {k: recolor_list[(i * 2 + 1) % len(recolor_list)] for i, k in enumerate(evt_labels)}
        cell_dark = _darken_hex(recolor_list[0], 0.55)
        bar_yes = recolor_list[0]
        bar_no = _tint_hex(recolor_list[1], 0.58)
    else:
        cat_colors = cat_colors_ref
        chan_colors = chan_colors_ref
        site_colors = site_colors_ref
        src_colors = src_colors_ref
        stage_colors = stage_colors_ref
        mod_colors = mod_colors_ref
        evt_colors = evt_colors_ref
        cell_dark = cell_dark_ref
        bar_yes = bar_yes_ref
        bar_no = bar_no_ref

    # ------------------------------------------------------------------
    # Exact 34 columns (features) and 21 rows (18 top + 3 bottom)
    # ------------------------------------------------------------------
    col_names = [
        "M1(A01)", "M1(A02)", "M1(增益)",
        "M2(B01)", "M2-S1(融合)", "M2(B02)", "M2(B03)", "M2(B04)", "M2(B05)",
        "M2(B06)", "M2(B07)", "M2(B08)",
        "M3(C01)",
        "M4(D01)", "M4(D02)", "M4(D03)", "M4(D04)", "M4(D05)",
        "M5(E01)", "M6(F01)", "M7(G01)",
        "M8(H01)", "M8(H02)",
        "M9(I01)", "M9(I02)",
        "M10(拼接)", "M11(增益)", "M12(J01)", "M13(K01)", "M14(增益)", "M15(增益)",
        "M2(B09)", "M9(I03)", "M16(缺失)",
    ]

    col_mod = [
        "模块1", "模块1", "模块1",
        "模块2", "模块2", "模块2", "模块2", "模块2", "模块2", "模块2", "模块2", "模块2",
        "模块3",
        "模块4", "模块4", "模块4", "模块4", "模块4",
        "模块5", "模块6", "模块7",
        "模块8", "模块8",
        "模块9", "模块9",
        "模块10", "模块11", "模块12", "模块13", "模块14", "模块15",
        "模块2", "模块9", "模块16",
    ]

    col_evt = [
        "单点型", "单点型", "增益型",
        "一级型", "二级型", "二级型", "三级型", "三级型", "三级型", "三级型", "三级型", "三级型",
        "单点型",
        "单点型", "单点型", "单点型", "单点型", "单点型",
        "单点型", "单点型", "终止型",
        "单点型", "终止型",
        "单点型", "单点型",
        "拼接型", "增益型", "单点型", "单点型", "增益型", "增益型",
        "三级型", "单点型", "缺失型",
    ]

    # Row metadata (1-indexed 1..21)
    row_cat = (
        ["类型A"] * 5
        + ["类型B"] * 9
        + ["类型C"] * 3
        + ["其他"] * 1
        + ["类型A"] * 1
        + ["其他"] * 2
    )
    row_chan = (
        ["通道R1"] * 12
        + ["通道R2"] * 6
        + ["通道R1"] * 1
        + ["通道R2"] * 2
    )
    row_site = [
        "位点12", "位点12", "位点12", "位点12", "位点12", "位点12",  # 1-6
        "位点13",                                                    # 7
        "位点12", "位点12", "位点12", "位点12", "位点12",            # 8-12
        "位点61", "位点61", "位点61", "位点61",                      # 13-16
        "位点12",                                                    # 17
        "位点13",                                                    # 18
        "位点12", "位点12",                                          # 19-20
        "位点13",                                                    # 21
    ]
    row_src = [
        "在线流", "在线流", "在线流", "离线块", "在线流", "在线流",  # 1-6
        "在线流", "在线流", "在线流", "在线流", "在线流", "在线流",  # 7-12
        "离线块",                                                    # 13
        "在线流", "在线流", "在线流", "离线块", "在线流",            # 14-18
        "离线块", "在线流", "在线流",                                # 19-21
    ]
    row_stage = ["终末阶段"] * 18 + ["基线阶段"] * 3

    # Active cells (0-based row, 0-based col) matching the reference 1:1
    n_rows, n_cols = 21, 34
    mat = np.zeros((n_rows, n_cols), dtype=int)
    active = {
        0: [6, 20, 21],                                 # row 1
        1: [18],                                        # row 2
        2: [2],                                         # row 3
        3: [1, 28],                                     # row 4
        4: [2],                                         # row 5
        5: [3, 8, 9, 11, 12, 13, 14, 17, 25],           # row 6
        6: [19, 22],                                    # row 7
        7: [2, 7],                                      # row 8
        8: [0],                                         # row 9
        9: [15],                                        # row 10
        10: [29],                                       # row 11
        11: [26],                                       # row 12
        12: [4, 11, 14, 16],                            # row 13
        13: [14],                                       # row 14
        14: [23],                                       # row 15
        15: [5, 10],                                    # row 16
        16: [27, 30],                                   # row 17
        17: [24, 25, 32],                               # row 18
        18: [31],                                       # row 19
        19: [33],                                       # row 20
        20: [32, 33],                                   # row 21
    }
    for r, cols in active.items():
        for c in cols:
            mat[r, c] = 1

    # ------------------------------------------------------------------
    # Exact layout coordinates derived from reference pixels (3397 x 2424)
    # ------------------------------------------------------------------
    mx0, mx1 = 0.1657, 0.7642
    mw = mx1 - mx0

    # Top block (18 rows) and bottom block (3 rows)
    y_top_hi, y_top_lo = 0.9002, 0.3527
    h_top = y_top_hi - y_top_lo
    y_bot_hi, y_bot_lo = 0.3424, 0.2517
    h_bot = y_bot_hi - y_bot_lo

    # Top annotation strips (模块, 事件型)
    y_mod_lo, y_mod_hi = 0.9328, 0.9579
    y_evt_lo, y_evt_hi = 0.9055, 0.9311

    # Left annotation strips (5 strips)
    left_strips = [
        ("类别", row_cat, cat_colors, 0.0659, 0.0842),
        ("主通道", row_chan, chan_colors, 0.0854, 0.1033),
        ("节点位点", row_site, site_colors, 0.1051, 0.1228),
        ("采集来源", row_src, src_colors, 0.1245, 0.1425),
        ("采样阶段", row_stage, stage_colors, 0.1437, 0.1619),
    ]

    def _draw_matrix_block(rect, data_slice, row_nums, show_xticks=False):
        ax = fig.add_axes(rect)
        nr, nc = data_slice.shape
        ax.set_xlim(0, nc)
        ax.set_ylim(0, nr)
        ax.set_facecolor("#FFFFFF")

        # Subtle vertical column dividers
        for c in range(1, nc):
            ax.axvline(c, color="#E9ECEF", linewidth=0.55, zorder=1)
        # Active dark cells
        for r in range(nr):
            for c in range(nc):
                if data_slice[r, c] == 1:
                    y_pos = nr - 1 - r
                    ax.add_patch(
                        Rectangle(
                            (c, y_pos), 1.0, 1.0,
                            facecolor=cell_dark, edgecolor="#FFFFFF", linewidth=0.9, zorder=3
                        )
                    )

        # Row number labels on right side
        ax.yaxis.tick_right()
        ax.set_yticks(np.arange(nr) + 0.5)
        ax.set_yticklabels([str(i) for i in row_nums[::-1]], fontsize=12.5, color="#1A1A1A")
        ax.tick_params(axis="y", length=0, pad=7)

        if show_xticks:
            ax.set_xticks(np.arange(nc) + 0.5)
            ax.set_xticklabels(col_names, rotation=90, ha="center", va="top", fontsize=11.0, color="#1A1A1A")
            ax.tick_params(axis="x", length=0, pad=5)
        else:
            ax.set_xticks([])

        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_color("#222222")
            spine.set_linewidth(1.1)
        return ax

    _draw_matrix_block([mx0, y_top_lo, mw, h_top], mat[:18, :], list(range(1, 19)), show_xticks=False)
    _draw_matrix_block([mx0, y_bot_lo, mw, h_bot], mat[18:, :], list(range(19, 22)), show_xticks=True)

    # Draw top annotation strips
    def _draw_h_strip(rect, vals, color_map, label_text):
        ax = fig.add_axes(rect)
        nc = len(vals)
        ax.set_xlim(0, nc)
        ax.set_ylim(0, 1)
        for i, v in enumerate(vals):
            ax.add_patch(Rectangle((i, 0), 1.0, 1.0, facecolor=color_map[v], edgecolor="none"))
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.text(nc + 0.35, 0.5, label_text, ha="left", va="center", fontsize=12.6, color="#1A1A1A")

    _draw_h_strip([mx0, y_mod_lo, mw, y_mod_hi - y_mod_lo], col_mod, mod_colors, "模块")
    _draw_h_strip([mx0, y_evt_lo, mw, y_evt_hi - y_evt_lo], col_evt, evt_colors, "事件型")

    # Draw 5 left vertical annotation strips (split top 18 / bottom 3)
    def _draw_v_strip(rect, vals, color_map, label_text=None):
        ax = fig.add_axes(rect)
        nr = len(vals)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, nr)
        for i, v in enumerate(vals):
            y_pos = nr - 1 - i
            ax.add_patch(Rectangle((0, y_pos), 1.0, 1.0, facecolor=color_map[v], edgecolor="none"))
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
        if label_text is not None:
            ax.text(0.5, -0.18, label_text, rotation=90, ha="center", va="top", fontsize=12.4, color="#1A1A1A")

    for label_text, rvals, cmap, sx0, sx1 in left_strips:
        sw = sx1 - sx0
        _draw_v_strip([sx0, y_top_lo, sw, h_top], rvals[:18], cmap, label_text=None)
        _draw_v_strip([sx0, y_bot_lo, sw, h_bot], rvals[18:], cmap, label_text=label_text)

    # ------------------------------------------------------------------
    # Right-side structured legends (2 columns, matching reference)
    # ------------------------------------------------------------------
    ax_leg = fig.add_axes([0.806, 0.355, 0.190, 0.605], frameon=False)
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.set_xticks([])
    ax_leg.set_yticks([])

    def _draw_legend_group(ax, x, y_top, title, items, cmap, dy=0.041, sw=0.092, sh=0.036):
        ax.text(x, y_top, title, fontsize=12.2, fontweight="bold", ha="left", va="top", color="#1A1A1A")
        yc = y_top - 0.039
        for name in items:
            ax.add_patch(
                Rectangle(
                    (x, yc - sh), sw, sh,
                    facecolor=cmap[name], edgecolor="none", transform=ax.transData
                )
            )
            ax.text(x + sw + 0.034, yc - sh * 0.5, name, fontsize=11.5, ha="left", va="center", color="#1A1A1A")
            yc -= dy
        return yc

    # Column 1 (left legend column)
    y_c1 = 0.99
    y_c1 = _draw_legend_group(ax_leg, 0.04, y_c1, "类别", cat_labels, cat_colors, dy=0.039, sh=0.034) - 0.030
    y_c1 = _draw_legend_group(ax_leg, 0.04, y_c1, "主通道", chan_labels, chan_colors, dy=0.039, sh=0.034) - 0.030
    y_c1 = _draw_legend_group(ax_leg, 0.04, y_c1, "节点位点", site_labels, site_colors, dy=0.039, sh=0.034) - 0.030
    y_c1 = _draw_legend_group(ax_leg, 0.04, y_c1, "采集来源", src_labels, src_colors, dy=0.039, sh=0.034) - 0.030
    _draw_legend_group(ax_leg, 0.04, y_c1, "采样阶段", stage_labels, stage_colors, dy=0.039, sh=0.034)

    # Column 2 (right legend column)
    y_c2 = 0.99
    y_c2 = _draw_legend_group(ax_leg, 0.51, y_c2, "模块", mod_labels, mod_colors, dy=0.0348, sh=0.0305) - 0.022
    _draw_legend_group(ax_leg, 0.51, y_c2, "事件型", evt_labels, evt_colors, dy=0.0348, sh=0.0305)

    # ------------------------------------------------------------------
    # Bottom-right stacked bar chart: 终末阶段变更
    # ------------------------------------------------------------------
    bar_cats = ["总计", "类型A", "类型B", "类型C", "其他"]
    bar_yes_vals = np.array([18, 5, 9, 3, 1], dtype=float)
    bar_no_vals = np.array([23, 12, 6, 2, 3], dtype=float)

    ax_bar = fig.add_axes([0.854, 0.118, 0.118, 0.174])
    xb = np.arange(len(bar_cats))
    bw = 0.80
    b1 = ax_bar.bar(xb, bar_yes_vals, width=bw, color=bar_yes, edgecolor="none", label="是")
    b2 = ax_bar.bar(xb, bar_no_vals, bottom=bar_yes_vals, width=bw, color=bar_no, edgecolor="none", label="否")

    ax_bar.set_xlim(-0.58, len(bar_cats) - 0.42)
    ax_bar.set_ylim(0, 43)
    ax_bar.set_yticks([0, 10, 20, 30, 40])
    ax_bar.set_yticklabels(["0", "10", "20", "30", "40"], fontsize=10.8, color="#1A1A1A")
    ax_bar.set_xticks(xb)
    ax_bar.set_xticklabels(bar_cats, rotation=90, ha="center", va="top", fontsize=10.8, color="#1A1A1A")
    ax_bar.set_ylabel("样本数量", fontsize=12.6, color="#1A1A1A", labelpad=5)
    ax_bar.tick_params(axis="both", direction="out", length=3.8, width=0.95, color="#222222", pad=3)

    for sp in ax_bar.spines.values():
        sp.set_visible(True)
        sp.set_color("#222222")
        sp.set_linewidth(1.0)

    # Title and inline legend above bar chart
    ax_bar.text(
        0.5, 1.24, "终末阶段变更", transform=ax_bar.transAxes,
        ha="center", va="bottom", fontsize=12.4, color="#1A1A1A"
    )
    ax_bar.legend(
        handles=[b1, b2],
        labels=["是", "否"],
        loc="lower center",
        bbox_to_anchor=(0.48, 1.005),
        ncol=2,
        frameon=False,
        fontsize=11.4,
        handlelength=1.0,
        handleheight=1.0,
        handletextpad=0.38,
        columnspacing=1.15,
    )

    # ------------------------------------------------------------------
    # Panel labels (A, B) and bottom timeline phase labels
    # ------------------------------------------------------------------
    fig.text(0.022, 0.960, "A", fontsize=16.5, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.022, 0.062, "B", fontsize=16.5, fontweight="bold", ha="left", va="top", color="#000000")

    fig.text(0.140, 0.056, "基线期", fontsize=12.8, ha="center", va="top", color="#3A3A3A")
    fig.text(0.366, 0.056, "8个月", fontsize=12.8, ha="center", va="top", color="#3A3A3A")
    fig.text(0.592, 0.056, "12个月", fontsize=12.8, ha="center", va="top", color="#3A3A3A")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
