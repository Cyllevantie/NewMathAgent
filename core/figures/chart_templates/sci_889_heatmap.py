# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon, Rectangle, FancyArrowPatch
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


def _build_colors():
    """Return exact reference palette unless recolor env vars are set."""
    recolor_discrete = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    recolor_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor_discrete:
        pal = list(get_palette("auto"))
        while len(pal) < 16:
            pal = pal + list(get_palette("auto"))

        def _p(idx):
            return pal[idx % len(pal)]

        colors = {
            "treat": {
                0: _p(0),
                1: _p(1),
                2: _p(2),
                3: _p(3),
            },
            "site": {
                0: _p(4),
                1: _p(5),
                2: _p(6),
                3: _p(7),
            },
            "cna": {
                "hdel": _p(8),
                "loh": _p(9),
            },
            "mut": {
                "a": _p(10),
                "b": _p(11),
                "c": _p(12),
            },
            "seg": {
                "loh": _p(9),
                "loh_dark": _p(0),
                "hdel": _p(8),
                "amp": _p(5),
                "hamp": _p(12),
            },
            "group": {
                0: _p(3),
                1: _p(8),
            },
            "group_text": {
                0: _p(3),
                1: _p(8),
            },
            "arrow_solid": _p(8),
            "arrow_brown": _p(3),
            "arrow_blue": _p(9),
            "purity_low": "#F7F8FA",
            "purity_high": _p(6),
        }
    else:
        colors = {
            "treat": {
                0: "#805D76",  # 方案甲
                1: "#A05248",  # 方案乙
                2: "#6E6A4E",  # 无干预
                3: "#CEB17E",  # 联合方案
            },
            "site": {
                0: "#EF5D5A",  # 区域1
                1: "#DF9E1E",  # 区域2
                2: "#CF60AD",  # 区域3
                3: "#52B79B",  # 区域4
            },
            "cna": {
                "hdel": "#14193D",  # 深度缺失
                "loh": "#1668B2",   # 单侧流失
            },
            "mut": {
                "a": "#217464",  # A类偏移
                "b": "#EF5D5A",  # B类偏移
                "c": "#E47E19",  # C类偏移
            },
            "seg": {
                "loh": "#B6D2E7",
                "loh_dark": "#9BBAD6",
                "hdel": "#1668B2",
                "amp": "#F4C187",
                "hamp": "#EC7B1A",
            },
            "group": {
                0: "#BEA17F",
                1: "#5D547E",
            },
            "group_text": {
                0: "#8C4D14",
                1: "#161E7A",
            },
            "arrow_solid": "#35455E",
            "arrow_brown": "#8C4D14",
            "arrow_blue": "#1B44A8",
            "purity_low": "#FFFFFF",
            "purity_high": "#7E57A6",
        }

    if recolor_cmap:
        purity_cmap = plt.get_cmap(recolor_cmap)
    else:
        purity_cmap = LinearSegmentedColormap.from_list(
            "purity_purple",
            [colors["purity_low"], "#D4C5E2", colors["purity_high"]],
        )
    colors["purity_cmap"] = purity_cmap
    return colors


def _draw_panel_b(fig, c):
    """Draw Panel B: multi-layer categorical annotation matrix + right legends."""
    # Heatmap bounding box in figure coordinates
    ax = fig.add_axes([0.088, 0.135, 0.225, 0.795])
    n_rows = 28
    n_cols = 7
    ax.set_xlim(0, n_cols)
    ax.set_ylim(0, n_rows)
    ax.invert_yaxis()
    ax.set_axis_off()

    # Sample order for Panel B
    col_labels = ["组A_S1", "组A_S2a", "组A_S2b", "组A_S3", "组B_S1", "组B_S2a", "组B_S2b"]

    row_labels = [
        "干预策略", "采样部位", "纯度指标",
        "特征A01", "特征A02", "特征A03", "特征A04", "特征A05",
        "特征A06", "特征A07", "特征A08", "特征A09", "特征A10", "特征A11",
        "特征B01", "特征B02", "特征B03", "特征B04", "特征B05",
        "特征B06", "特征B07", "特征B08", "特征B09", "特征B10",
        "特征B11", "特征B12", "特征B13", "特征B14",
    ]

    # Row 0: Treatment
    treat_vals = [0, 1, 1, 2, 3, 1, 1]
    # Row 1: Biopsy site
    site_vals = [0, 1, 1, 2, 3, 3, 3]
    # Row 2: Purity (0..1)
    purity_vals = [0.92, 0.89, 0.81, 0.62, 0.78, 0.89, 0.86]

    # Rows 3..13: Structure state (CNA)
    # 0=empty, 1=loh, 2=hdel
    cna_matrix = [
        [1, 1, 1, 1, 1, 1, 1],  # A01 (NOTCH1)
        [0, 0, 0, 0, 1, 1, 1],  # A02 (SMARCA4)
        [0, 0, 0, 0, 1, 1, 1],  # A03 (KMT2B)
        [1, 1, 1, 1, 1, 1, 1],  # A04 (KMT2A)
        [1, 1, 1, 1, 1, 1, 1],  # A05 (CCND1)
        [0, 0, 0, 0, 1, 1, 1],  # A06 (ERCC2)
        [1, 1, 1, 1, 1, 1, 1],  # A07 (TP53)
        [2, 2, 2, 2, 2, 2, 2],  # A08 (CDKN2B)
        [2, 2, 2, 2, 2, 2, 2],  # A09 (C9orf53)
        [2, 2, 2, 2, 2, 2, 2],  # A10 (CDKN2B-AS1)
        [2, 2, 2, 2, 2, 2, 2],  # A11 (CDKN2A)
    ]

    # Rows 14..27: Shift type (Mutation)
    # "a"=teal, "b"=coral, "c"=orange, "cc"=split orange/orange, "ab"=split teal/coral, ""=empty
    mut_matrix = [
        ["a", "a", "a", "a", "a", "a", "a"],           # B01 (NRAS)
        ["a", "a", "a", "a", "",  "a", "a"],           # B02 (CACNA1A)
        ["a", "a", "a", "a", "a", "a", "a"],           # B03 (NSD1)
        ["cc", "cc", "cc", "cc", "cc", "cc", "cc"],    # B04 (NF1)
        ["a", "a", "a", "a", "a", "a", "a"],           # B05 (PIK3CB)
        ["a", "a", "a", "a", "a", "a", "a"],           # B06 (PIK3CA)
        ["a", "a", "a", "a", "a", "a", "a"],           # B07 (CDK12)
        ["a", "a", "a", "a", "a", "a", "a"],           # B08 (PTCH1)
        ["a", "a", "a", "a", "a", "a", "a"],           # B09 (ASXL2)
        ["ab", "ab", "ab", "ab", "ab", "ab", "ab"],    # B10 (SMARCA4)
        ["a", "a", "a", "a", "a", "a", "a"],           # B11 (KMT2D)
        ["a", "a", "a", "a", "a", "a", "a"],           # B12 (ZNF750)
        ["",  "",  "",  "",  "",  "",  "a"],           # B13 (PIK3CG)
        ["",  "",  "",  "",  "",  "",  "a"],           # B14 (MACF1)
    ]

    pad = 0.045  # white grid gap around each cell
    cw = 1.0 - 2 * pad
    ch = 1.0 - 2 * pad

    def _fill_rect(r, col, facecolor, edgecolor="none", lw=0.0):
        ax.add_patch(
            Rectangle(
                (col + pad, r + pad), cw, ch,
                facecolor=facecolor, edgecolor=edgecolor, linewidth=lw
            )
        )

    def _fill_split(r, col, c_ul, c_lr):
        x0, x1 = col + pad, col + 1.0 - pad
        y0, y1 = r + pad, r + 1.0 - pad
        diag_gap = 0.055
        # Upper-left triangle (since y is inverted: smaller y is top!)
        tri_ul = Polygon(
            [(x0, y0), (x1 - diag_gap, y0), (x0, y1 - diag_gap)],
            closed=True, facecolor=c_ul, edgecolor="none",
        )
        # Lower-right triangle
        tri_lr = Polygon(
            [(x1, y1), (x0 + diag_gap, y1), (x1, y0 + diag_gap)],
            closed=True, facecolor=c_lr, edgecolor="none",
        )
        ax.add_patch(tri_ul)
        ax.add_patch(tri_lr)

    # Draw row 0: Treatment
    for col, v in enumerate(treat_vals):
        _fill_rect(0, col, c["treat"][v])
    # Draw row 1: Biopsy site
    for col, v in enumerate(site_vals):
        _fill_rect(1, col, c["site"][v])
    # Draw row 2: Purity
    for col, v in enumerate(purity_vals):
        fc = c["purity_cmap"](v)
        # Subtle pinkish tint on col 3 only in reference default mode
        if col == 3 and not os.environ.get("NMA_FIG_CMAP", "").strip() and not os.environ.get("NMA_FIG_PALETTE", "").strip() and not os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip():
            fc = "#C684CB"
        _fill_rect(2, col, fc)

    # Draw rows 3..13: CNA
    for idx, row_vals in enumerate(cna_matrix):
        r = 3 + idx
        for col, v in enumerate(row_vals):
            if v == 1:
                _fill_rect(r, col, c["cna"]["loh"])
            elif v == 2:
                _fill_rect(r, col, c["cna"]["hdel"])

    # Draw rows 14..27: Mutation
    for idx, row_vals in enumerate(mut_matrix):
        r = 14 + idx
        for col, v in enumerate(row_vals):
            if v == "a":
                _fill_rect(r, col, c["mut"]["a"])
            elif v == "b":
                _fill_rect(r, col, c["mut"]["b"])
            elif v == "c":
                _fill_rect(r, col, c["mut"]["c"])
            elif v == "cc":
                _fill_split(r, col, c["mut"]["c"], c["mut"]["c"])
            elif v == "ab":
                _fill_split(r, col, c["mut"]["a"], c["mut"]["b"])

    # Row labels on left
    for r, label in enumerate(row_labels):
        style = "italic" if r >= 3 else "normal"
        ax.text(
            -0.08, r + 0.5, label,
            ha="right", va="center", fontsize=9.6, style=style, color="#1A1D21",
        )

    # Column labels at bottom (rotated 90°)
    for col, label in enumerate(col_labels):
        ax.text(
            col + 0.5, n_rows + 0.35, label,
            ha="center", va="top", rotation=90, fontsize=9.6, color="#1A1D21",
        )

    # Panel B Legends (placed in figure coordinates to match exact alignment)
    lax = fig.add_axes([0.320, 0.135, 0.140, 0.795])
    lax.set_xlim(0, 1)
    lax.set_ylim(0, 1)
    lax.set_axis_off()

    def _draw_legend_block(y_top, title, items, step=0.031, box_w=0.185, box_h=0.018):
        lax.text(0.0, y_top, title, fontsize=9.8, fontweight="normal", va="center", ha="left", color="#1A1D21")
        y = y_top - 0.031
        for color, lbl in items:
            lax.add_patch(
                Rectangle(
                    (0.0, y - box_h / 2), box_w, box_h,
                    facecolor=color, edgecolor="none"
                )
            )
            lax.text(box_w + 0.065, y, lbl, fontsize=9.2, va="center", ha="left", color="#1A1D21")
            y -= step

    _draw_legend_block(
        0.955, "干预策略",
        [
            (c["treat"][0], "方案甲"),
            (c["treat"][1], "方案乙"),
            (c["treat"][2], "无干预"),
            (c["treat"][3], "联合方案"),
        ],
    )
    _draw_legend_block(
        0.785, "采样部位",
        [
            (c["site"][0], "区域1"),
            (c["site"][1], "区域2"),
            (c["site"][2], "区域3"),
            (c["site"][3], "区域4"),
        ],
    )
    _draw_legend_block(
        0.610, "结构状态",
        [
            (c["cna"]["hdel"], "深度缺失"),
            (c["cna"]["loh"], "单侧流失"),
        ],
    )
    _draw_legend_block(
        0.495, "偏移类型",
        [
            (c["mut"]["a"], "A类偏移"),
            (c["mut"]["b"], "B类偏移"),
            (c["mut"]["c"], "C类偏移"),
        ],
    )

    # Purity horizontal colorbar inside legend axis
    lax.text(0.0, 0.285, "纯度", fontsize=9.8, fontweight="normal", va="center", ha="left", color="#1A1D21")
    cb_ax = fig.add_axes([0.321, 0.322, 0.044, 0.018])
    grad = np.linspace(0, 1, 256).reshape(1, -1)
    cb_ax.imshow(grad, aspect="auto", cmap=c["purity_cmap"], extent=[0, 1, 0, 1])
    cb_ax.set_yticks([])
    cb_ax.set_xticks([0, 0.5, 1])
    cb_ax.set_xticklabels(["0", "0.5", "1"], fontsize=8.8, color="#1A1D21")
    cb_ax.tick_params(axis="x", length=0, pad=2.5)
    for sp in cb_ax.spines.values():
        sp.set_visible(False)

    # Panel label B
    fig.text(0.022, 0.948, "B", fontsize=17, fontweight="bold", ha="left", va="center", color="#000000")


def _draw_panel_c(fig, c):
    """Draw Panel C: 7-sample multi-segment genome/track profile with arrows and bottom bar."""
    ax = fig.add_axes([0.468, 0.085, 0.505, 0.855])
    ax.set_xlim(0, 1.0)
    ax.set_ylim(0, 1.0)
    ax.set_axis_off()

    # Exact column order matching reference Panel C!
    col_labels = ["组A_S1", "组B_S1", "组A_S2a", "组A_S2b", "组B_S2a", "组B_S2b", "组A_S3"]
    col_groups = [0, 1, 0, 0, 1, 1, 0]

    # Approximate relative lengths for segments 1..22 (mirroring visual heights in reference)
    seg_heights = np.array([
        249, 243, 198, 190, 182, 171, 159, 145, 138, 134, 135,
        133, 114, 107, 102, 90, 83, 80, 59, 64, 47, 51
    ], dtype=float)
    # Slightly lift smallest segments for crisp visual match
    seg_heights = np.maximum(seg_heights, 52.0)

    total_top = 0.915
    total_bottom = 0.175
    avail_h = total_top - total_bottom
    gap = 0.0045
    scale = (avail_h - gap * (len(seg_heights) - 1)) / seg_heights.sum()

    # Compute y positions (top, bottom) for segments 1..22
    seg_y = {}
    y_cur = total_top
    for idx, h_raw in enumerate(seg_heights, start=1):
        h = h_raw * scale
        seg_y[idx] = (y_cur - h, y_cur)  # (y0, y1)
        y_cur -= (h + gap)

    # Column x positions
    col_w = 0.068
    col_xs = [0.092 + i * 0.123 for i in range(7)]

    # Draw segment boxes per column
    # Fill specs: list of (frac_y0, frac_y1, color_key) where 0=bottom, 1=top
    loh_all = {4, 6, 9, 11, 15, 16, 17, 18, 19, 20, 21, 22}
    for ci, x0 in enumerate(col_xs):
        # Column title at top
        ax.text(
            x0 + col_w / 2, total_top + 0.022, col_labels[ci],
            ha="center", va="bottom", fontsize=8.5, color="#1A1D21",
        )
        for seg_idx in range(1, 23):
            y0, y1 = seg_y[seg_idx]
            h = y1 - y0
            # Segment index label immediately to left of column
            ax.text(
                x0 - 0.007, (y0 + y1) / 2, str(seg_idx),
                ha="right", va="center", fontsize=7.4, color="#2B2E34",
            )
            # Outer white rectangle with subtle gray border
            ax.add_patch(
                Rectangle(
                    (x0, y0), col_w, h,
                    facecolor="#FFFFFF", edgecolor="#8F949C", linewidth=0.55, zorder=2
                )
            )

            # Segment-specific fills mirroring reference image closely
            if seg_idx in loh_all:
                fc = c["seg"]["loh"]
                if seg_idx in (16, 18, 19) and ci == 5:
                    fc = c["seg"]["loh_dark"]
                elif seg_idx == 18 and ci == 4:
                    fc = c["seg"]["loh_dark"]

                if seg_idx == 9:
                    # Mostly LOH with thin pale stripe near lower middle
                    ax.add_patch(Rectangle((x0, y0), col_w, h * 0.96, facecolor=fc, edgecolor="none", zorder=2.5))
                    ax.add_patch(Rectangle((x0, y0 + h * 0.44), col_w, h * 0.055, facecolor="#E8EEF3", edgecolor="none", zorder=2.6))
                elif seg_idx == 4 and ci == 2:
                    ax.add_patch(Rectangle((x0, y0), col_w, h, facecolor=fc, edgecolor="none", zorder=2.5))
                    ax.add_patch(Rectangle((x0, y0 + h * 0.62), col_w, h * 0.045, facecolor="#E8EEF3", edgecolor="none", zorder=2.6))
                elif seg_idx == 11 and ci == 0:
                    ax.add_patch(Rectangle((x0, y0), col_w, h, facecolor=fc, edgecolor="none", zorder=2.5))
                    ax.add_patch(Rectangle((x0, y0 + h * 0.34), col_w, h * 0.045, facecolor="#E8EEF3", edgecolor="none", zorder=2.6))
                elif seg_idx == 15:
                    ax.add_patch(Rectangle((x0, y0), col_w, h * 0.78, facecolor=fc, edgecolor="none", zorder=2.5))
                elif seg_idx == 17:
                    ax.add_patch(Rectangle((x0, y0), col_w, h * 0.68, facecolor=fc, edgecolor="none", zorder=2.5))
                elif seg_idx == 21:
                    ax.add_patch(Rectangle((x0, y0), col_w, h * 0.72, facecolor=fc, edgecolor="none", zorder=2.5))
                elif seg_idx == 22:
                    ax.add_patch(Rectangle((x0, y0), col_w, h * 0.76, facecolor=fc, edgecolor="none", zorder=2.5))
                else:
                    ax.add_patch(Rectangle((x0, y0), col_w, h, facecolor=fc, edgecolor="none", zorder=2.5))

                # Redraw crisp border on top of fill
                ax.add_patch(
                    Rectangle(
                        (x0, y0), col_w, h,
                        facecolor="none", edgecolor="#8F949C", linewidth=0.55, zorder=3
                    )
                )
            elif seg_idx == 7 and ci == 1:
                # Faint inner box in reference
                ax.add_patch(
                    Rectangle(
                        (x0, y0 + h * 0.14), col_w, h * 0.56,
                        facecolor="none", edgecolor="#C2C6CC", linewidth=0.45, zorder=2.5
                    )
                )

    # Arrows on left pointing to column 0
    arrow_specs = [
        (1,  "solid",  c["arrow_solid"]),
        (4,  "solid",  c["arrow_solid"]),
        (6,  "solid",  c["arrow_solid"]),
        (9,  "solid",  c["arrow_solid"]),
        (11, "dotted", c["arrow_brown"]),
        (15, "solid",  c["arrow_solid"]),
        (16, "dotted", c["arrow_blue"]),
        (17, "solid",  c["arrow_solid"]),
        (18, "solid",  c["arrow_solid"]),
        (19, "dotted", c["arrow_blue"]),
        (21, "solid",  c["arrow_solid"]),
        (22, "solid",  c["arrow_solid"]),
    ]
    for seg_idx, style, col_hex in arrow_specs:
        y0, y1 = seg_y[seg_idx]
        ym = (y0 + y1) / 2
        if style == "solid":
            ax.add_patch(
                FancyArrowPatch(
                    (0.008, ym), (0.072, ym),
                    arrowstyle="-|>,head_length=5.5,head_width=4.2",
                    linewidth=1.55, color=col_hex, zorder=4
                )
            )
        else:
            # Dotted shaft with crisp triangular head
            ax.plot([0.008, 0.056], [ym, ym], linestyle=(0, (1.2, 2.0)), linewidth=1.6, color=col_hex, zorder=4)
            ax.add_patch(
                FancyArrowPatch(
                    (0.052, ym), (0.072, ym),
                    arrowstyle="-|>,head_length=5.5,head_width=4.4",
                    linewidth=0.8, color=col_hex, zorder=4
                )
            )

    # Top-right legend for Panel C
    leg_x = 0.908
    leg_y = 0.925
    leg_items = [
        (c["seg"]["loh"],  "单侧流失"),
        (c["seg"]["hdel"], "深度缺失"),
        (c["seg"]["amp"],  "轻度扩增"),
        (c["seg"]["hamp"], "高度扩增"),
    ]
    for i, (color_hex, lbl) in enumerate(leg_items):
        yy = leg_y - i * 0.034
        ax.add_patch(
            Rectangle(
                (leg_x, yy - 0.007), 0.030, 0.014,
                facecolor=color_hex, edgecolor="none"
            )
        )
        ax.text(
            leg_x + 0.037, yy, lbl,
            fontsize=7.8, va="center", ha="left", color="#1A1D21",
        )

    # Bottom continuous group bar spanning columns 0..6
    bar_y = 0.098
    bar_h = 0.056
    edges = [col_xs[0] - 0.008]
    for i in range(6):
        edges.append((col_xs[i] + col_w + col_xs[i + 1]) / 2)
    edges.append(col_xs[-1] + col_w + 0.024)

    for ci in range(7):
        ax.add_patch(
            Rectangle(
                (edges[ci], bar_y), edges[ci + 1] - edges[ci], bar_h,
                facecolor=c["group"][col_groups[ci]], edgecolor="none"
            )
        )

    # Group labels beneath bar
    ax.text(edges[0] + 0.004, bar_y - 0.032, "类型甲", fontsize=10.5, ha="left", va="center", color=c["group_text"][0])
    ax.text(edges[0] + 0.004, bar_y - 0.068, "类型乙", fontsize=10.5, ha="left", va="center", color=c["group_text"][1])

    # Panel label C
    fig.text(0.460, 0.948, "C", fontsize=17, fontweight="bold", ha="left", va="center", color="#000000")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Reference image aspect ratio: 3462 / 1933 = 1.790998
    fig = plt.figure(figsize=(14.328, 8.0), facecolor="#FFFFFF")

    # Invisible corner anchors to lock exact figure bounding box & aspect ratio with bbox_inches="tight"
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    bg_ax.set_xlim(0, 1)
    bg_ax.set_ylim(0, 1)
    bg_ax.set_axis_off()
    bg_ax.add_patch(Rectangle((0.0, 0.0), 0.001, 0.001, facecolor="#FFFFFF", edgecolor="none"))
    bg_ax.add_patch(Rectangle((0.999, 0.999), 0.001, 0.001, facecolor="#FFFFFF", edgecolor="none"))

    colors = _build_colors()
    _draw_panel_b(fig, colors)
    _draw_panel_c(fig, colors)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
