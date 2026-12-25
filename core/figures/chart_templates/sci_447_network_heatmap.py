import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.path import Path as MplPath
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
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(env_pal or env_custom)

    if recolor:
        pal = get_palette("auto")
        def _c(i):
            return pal[i % len(pal)]
        colors = {
            "crimson": _c(0),
            "blue": _c(1),
            "indigo": _c(2),
            "green_dark": _c(3),
            "lavender": _c(4),
            "green_light": _c(5),
            "teal": _c(6),
            "track_blue": _c(1),
            "rose": _c(0),
            "gray_arc": "#8A8E94",
            "gray_dark": "#4A4E54",
            "gray_mid": "#9EA4AC",
            "gray_light": "#D4D7DC",
            "gray_shade": "#B9BFC7",
            "bg_band": "#DDE1E6",
            "recolor": True,
        }
    else:
        colors = {
            "crimson": "#C02935",
            "rose": "#CC4B59",
            "blue": "#59B0D8",
            "indigo": "#5A529B",
            "lavender": "#8F7EB0",
            "green_dark": "#0A6D3C",
            "green_light": "#84C68C",
            "teal": "#24A3B0",
            "track_blue": "#2A7EB8",
            "gray_arc": "#96989C",
            "gray_dark": "#5C5D61",
            "gray_mid": "#A4A8AB",
            "gray_light": "#DBDBDE",
            "gray_shade": "#B4B6BA",
            "bg_band": "#DFE0E3",
            "recolor": False,
        }

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        # Ensure high contrast even if low values are near 0
        colors["cmap"] = cmap
    else:
        colors["cmap"] = LinearSegmentedColormap.from_list(
            "nature_enrich_red",
            [
                (0.00, "#FFFFFF"),
                (0.08, "#FCEAE8"),
                (0.24, "#F2B6AE"),
                (0.42, "#DE6866"),
                (0.68, "#C02935"),
                (1.00, "#7E0C16"),
            ],
        )
    return colors


def _draw_gene_arrow(ax, x0, x1, y, height=0.032, direction="right", facecolor="#000000", edgecolor="none", lw=0.6, zorder=4):
    head = min(abs(x1 - x0) * 0.34, 0.032)
    hh = height * 0.5
    if direction == "right":
        verts = [
            (x0, y - hh),
            (x1 - head, y - hh),
            (x1 - head, y - hh * 1.15),
            (x1, y),
            (x1 - head, y + hh * 1.15),
            (x1 - head, y + hh),
            (x0, y + hh),
            (x0, y - hh),
        ]
    else:
        verts = [
            (x1, y - hh),
            (x0 + head, y - hh),
            (x0 + head, y - hh * 1.15),
            (x0, y),
            (x0 + head, y + hh * 1.15),
            (x0 + head, y + hh),
            (x1, y + hh),
            (x1, y - hh),
        ]
    poly = patches.Polygon(verts, closed=True, facecolor=facecolor, edgecolor=edgecolor, linewidth=lw, zorder=zorder)
    ax.add_patch(poly)


def _draw_bezier_arc(ax, x0, x1, y0, height, color="#96989C", lw=1.3, arrow=False, zorder=3, alpha=0.95):
    xm = 0.5 * (x0 + x1)
    verts = [(x0, y0), (x0 + 0.18 * (x1 - x0), y0 + height), (x1 - 0.18 * (x1 - x0), y0 + height), (x1, y0)]
    codes = [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4]
    path = MplPath(verts, codes)
    patch = patches.PathPatch(path, facecolor="none", edgecolor=color, lw=lw, alpha=alpha, zorder=zorder, capstyle="round")
    ax.add_patch(patch)
    if arrow:
        # Small arrowhead tangent near endpoint
        dx = x1 - verts[2][0]
        dy = y0 - verts[2][1]
        norm = max(np.hypot(dx, dy), 1e-6)
        ux, uy = dx / norm, dy / norm
        ax.annotate(
            "",
            xy=(x1, y0),
            xytext=(x1 - ux * 0.015, y0 - uy * 0.015),
            arrowprops=dict(arrowstyle="-|>", color=color, lw=lw, mutation_scale=8, shrinkA=0, shrinkB=0),
            zorder=zorder + 0.2,
        )


def _draw_panel_a(ax, colors):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Left method descriptions
    ax.text(0.01, 0.72, "链路模型：", fontsize=8.8, fontweight="bold", color="#1A1A1A", va="center", ha="left")
    _draw_gene_arrow(ax, 0.21, 0.258, 0.72, height=0.042, direction="right", facecolor=colors["crimson"])
    ax.text(0.01, 0.625, "基于远端连接关系的", fontsize=7.6, color="#2C2C2C", va="center", ha="left")
    ax.text(0.01, 0.555, "节点优先级排序", fontsize=7.6, color="#2C2C2C", va="center", ha="left")

    ax.text(0.01, 0.35, "特征模型：", fontsize=8.8, fontweight="bold", color="#1A1A1A", va="center", ha="left")
    _draw_gene_arrow(ax, 0.21, 0.258, 0.35, height=0.042, direction="right", facecolor=colors["blue"])
    ax.text(0.01, 0.255, "基于节点属性与", fontsize=7.6, color="#2C2C2C", va="center", ha="left")
    ax.text(0.01, 0.185, "拓扑路径的排序", fontsize=7.6, color="#2C2C2C", va="center", ha="left")

    # Two horizontal baseline tracks
    y_top = 0.635
    y_bot = 0.32
    x_l, x_r = 0.37, 0.94
    ax.plot([x_l, x_r], [y_top, y_top], color="#1F1F1F", lw=1.0, zorder=2)
    ax.plot([x_l, x_r], [y_bot, y_bot], color="#1F1F1F", lw=1.0, zorder=2)

    # Top row target nodes (arrows)
    _draw_gene_arrow(ax, 0.425, 0.495, y_top, height=0.038, direction="right", facecolor=colors["crimson"])
    _draw_gene_arrow(ax, 0.615, 0.675, y_top, height=0.038, direction="left", facecolor="#1A1A1A")
    _draw_gene_arrow(ax, 0.815, 0.865, y_top, height=0.038, direction="right", facecolor="#1A1A1A")

    # Top row regulatory circles & tiny dots
    dots_x = [0.39, 0.402, 0.412, 0.505, 0.517, 0.530, 0.542, 0.688, 0.700, 0.713, 0.725, 0.737, 0.749]
    ax.scatter(dots_x, [y_top] * len(dots_x), s=4.5, color="#1A1A1A", zorder=4)

    elems = [
        (0.556, 56),
        (0.583, 26),
        (0.602, 32),
        (0.768, 20),
        (0.793, 40),
        (0.840, 58),
        (0.892, 92),  # key trigger site
    ]
    for ex, es in elems:
        ax.scatter([ex], [y_top], s=es, facecolor="#9EA1A6", edgecolor="#1A1A1A", linewidth=0.9, zorder=5)

    # Downward black wedge marker for key trigger
    wedge = patches.Polygon(
        [(0.880, 0.945), (0.904, 0.945), (0.892, 0.710)],
        closed=True,
        facecolor="#1A1A1A",
        edgecolor="#1A1A1A",
        lw=0.6,
        zorder=6,
    )
    ax.add_patch(wedge)
    ax.text(0.916, 0.855, "关键触发点", fontsize=7.6, color="#1A1A1A", va="center", ha="left")

    # Smooth curved arcs linking key trigger to nodes/elements
    _draw_bezier_arc(ax, 0.892, 0.462, y_top + 0.025, 0.30, color=colors["crimson"], lw=1.45, arrow=True, zorder=4)
    _draw_bezier_arc(ax, 0.892, 0.556, y_top + 0.025, 0.21, color=colors["gray_arc"], lw=1.15, arrow=False, zorder=3.5)
    _draw_bezier_arc(ax, 0.892, 0.840, y_top + 0.032, 0.13, color=colors["crimson"], lw=1.2, arrow=True, zorder=4)
    _draw_bezier_arc(ax, 0.892, 0.865, y_top + 0.028, 0.085, color=colors["crimson"], lw=1.0, arrow=False, zorder=3.8)
    _draw_bezier_arc(ax, 0.556, 0.462, y_top + 0.020, 0.11, color=colors["crimson"], lw=1.05, arrow=True, zorder=4)

    # Bottom row target nodes (arrows)
    _draw_gene_arrow(ax, 0.425, 0.495, y_bot, height=0.038, direction="right", facecolor=colors["blue"])
    _draw_gene_arrow(ax, 0.615, 0.675, y_bot, height=0.038, direction="left", facecolor=colors["blue"])
    _draw_gene_arrow(ax, 0.815, 0.865, y_bot, height=0.038, direction="right", facecolor="#1A1A1A")

    # Dashed intersection box enclosing Node 1 across both rows
    box = patches.Rectangle(
        (0.415, 0.24),
        0.095,
        0.47,
        fill=False,
        edgecolor=colors["indigo"],
        linestyle=(0, (3.2, 2.2)),
        linewidth=1.2,
        zorder=6,
    )
    ax.add_patch(box)
    ax.annotate(
        "",
        xy=(0.462, 0.11),
        xytext=(0.462, 0.24),
        arrowprops=dict(arrowstyle="-|>", color=colors["indigo"], lw=1.0, mutation_scale=8, shrinkA=0, shrinkB=0),
        zorder=6,
    )
    ax.text(0.462, 0.045, r"链路模型 $\cap$ 特征模型", fontsize=8.0, color="#1A1A1A", ha="center", va="center")

    # Mini legend at bottom right of panel a
    ax.scatter([0.665], [0.145], s=55, facecolor="#9EA1A6", edgecolor="#1A1A1A", lw=0.85, zorder=5)
    ax.text(0.695, 0.145, "调控节点", fontsize=7.6, color="#1A1A1A", va="center", ha="left")
    _draw_gene_arrow(ax, 0.812, 0.865, 0.145, height=0.034, direction="right", facecolor="#1A1A1A")
    ax.text(0.880, 0.145, "目标节点", fontsize=7.6, color="#1A1A1A", va="center", ha="left")


def _draw_panel_b(ax, colors):
    # (x, y, xerr, yerr, color)
    pts = [
        (0.16, 4.10, 0.015, 0.16, colors["lavender"]),
        (0.24, 2.66, 0.012, 0.09, colors["teal"]),
        (0.62, 2.55, 0.055, 0.09, colors["crimson"]),
        (0.96, 1.00, 0.010, 0.04, colors["green_dark"]),
    ]
    for x, y, xe, ye, col in pts:
        ax.errorbar(
            x, y, xerr=xe, yerr=ye,
            fmt="o", markersize=6.2, color=col, ecolor=col,
            elinewidth=1.35, capsize=0, zorder=4,
            markeredgecolor=col, markeredgewidth=0.6,
        )

    ax.set_xlim(-0.07, 1.06)
    ax.set_ylim(0.75, 5.20)
    ax.set_xticks([0.00, 0.25, 0.50, 0.75, 1.00])
    ax.set_yticks([1, 2, 3, 4, 5])
    ax.set_xticklabels(["0.00", "0.25", "0.50", "0.75", "1.00"], fontsize=7.6)
    ax.set_yticklabels(["1", "2", "3", "4", "5"], fontsize=7.6)
    ax.set_xlabel("关联至目标节点的触发点-指标\n配对占比 ($n = 48{,}305$)", fontsize=8.0, labelpad=4)
    ax.set_ylabel("候选与对照触发点\n关联目标的富集倍数", fontsize=8.0, labelpad=4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.tick_params(direction="out", length=3.2, width=0.8)


def _draw_panel_c(ax, colors):
    # (label, x, y, xerr, yerr, color)
    items = [
        (r"链路模型 $\cap$ 特征模型", 0.205, 0.79, 0.028, 0.052, colors["indigo"]),
        ("链路模型", 0.432, 0.58, 0.032, 0.042, colors["rose"]),
        ("特征模型", 0.225, 0.34, 0.045, 0.038, colors["blue"]),
        ("基线模型C (2021)", 0.232, 0.52, 0.026, 0.050, colors["lavender"]),
        ("参考模型D", 0.352, 0.44, 0.025, 0.042, colors["green_dark"]),
        (r"参考模型D $\cap$ 特征模型", 0.185, 0.69, 0.024, 0.050, colors["green_light"]),
    ]

    handles = []
    for label, x, y, xe, ye, col in items:
        ax.errorbar(
            x, y, xerr=xe, yerr=ye,
            fmt="o", markersize=5.8, color=col, ecolor=col,
            elinewidth=1.25, capsize=0, zorder=4,
        )
        h = plt.Line2D([0], [0], marker="o", color="w", label=label,
                       markerfacecolor=col, markersize=6.4, markeredgewidth=0)
        handles.append(h)

    ax.set_xlim(-0.04, 1.04)
    ax.set_ylim(-0.04, 1.04)
    ax.set_xticks([0.00, 0.25, 0.50, 0.75, 1.00])
    ax.set_yticks([0.00, 0.25, 0.50, 0.75, 1.00])
    ax.set_xticklabels(["0.00", "0.25", "0.50", "0.75", "1.00"], fontsize=7.6)
    ax.set_yticklabels(["0.00", "0.25", "0.50", "0.75", "1.00"], fontsize=7.6)
    ax.set_xlabel("基准连接对召回率\n($n = 569$)", fontsize=8.0, labelpad=4)
    ax.set_ylabel("基准连接对精确率", fontsize=8.0, labelpad=4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.tick_params(direction="out", length=3.2, width=0.8)

    leg = ax.legend(
        handles=handles,
        title="预测模型",
        loc="upper left",
        bbox_to_anchor=(0.56, 0.99),
        frameon=False,
        fontsize=6.9,
        title_fontsize=7.6,
        handletextpad=0.35,
        labelspacing=0.38,
        borderaxespad=0.0,
    )
    leg._legend_box.align = "left"


def _build_heatmap_matrix():
    rng = np.random.default_rng(447)
    n_rows = 232
    n_cols = 44
    mat = np.zeros((n_rows, n_cols), dtype=float)

    # Subtle background sparse enrichment
    bg_mask = rng.random((n_rows, n_cols)) < 0.16
    mat[bg_mask] = rng.uniform(0.6, 2.8, size=bg_mask.sum())

    # Top row thin horizontal stripe across most columns (context 1 & 2)
    mat[0:3, 5:44] += rng.uniform(2.5, 8.2, size=(3, 39))
    mat[2:5, 2:44] *= 0.45

    # Vertical strong columns in unshaded mid-left band (cols 11..15)
    for c, base in [(11, 8.0), (12, 9.8), (13, 10.6), (14, 7.6), (15, 5.2)]:
        row_profile = rng.uniform(0.35, 1.25, size=n_rows)
        # Stronger in mid/upper-mid and lower-mid
        row_profile[25:210] += 0.25
        vals = base * row_profile + rng.normal(0, 1.4, size=n_rows)
        # Create crisp horizontal white gaps
        gap = rng.random(n_rows) < 0.11
        vals[gap] = rng.uniform(0, 0.8, size=gap.sum())
        mat[:, c] = np.clip(vals, 0, 15.5)

    # 1. Dominant tall block: Group A (cols 5..11) x Partition 4 (rows 28..162)
    block_a = rng.normal(11.6, 2.1, size=(134, 6))
    # Add slightly brighter vertical streaks
    block_a[:, 1:4] += 1.4
    row_mod = rng.uniform(0.76, 1.15, size=(134, 1))
    mat[28:162, 5:11] = np.clip(block_a * row_mod, 2.0, 15.8)
    # Faint tail below block A
    mat[162:174, 5:11] = np.clip(rng.uniform(0.5, 5.5, size=(12, 6)), 0, 15.0)
    # Very sparse left cols 0..4
    mat[:, 0:5] = 0.0
    for r in [3, 45, 78, 105, 118, 132, 160, 175, 198]:
        mat[r:r+1, 2:5] = rng.uniform(2.5, 9.5, size=(1, 3))
    mat[0:3, 0:5] = rng.uniform(0.0, 2.5, size=(3, 5))

    # 2. Compact strong block: Group B (cols 18..21) x Partition 5 (rows 152..169)
    # Background stripes in cols 16..22
    for c in range(16, 23):
        vals = rng.uniform(0.2, 6.2, size=n_rows)
        vals[rng.random(n_rows) < 0.35] = 0.0
        vals[28:150] *= 0.85
        vals[165:228] *= 1.15
        mat[:, c] = np.clip(vals, 0, 13.0)
    mat[152:169, 18:21] = np.clip(rng.normal(12.0, 1.8, size=(17, 3)), 5.0, 15.8)
    mat[156:164, 19:20] = np.clip(mat[156:164, 19:20] + 1.8, 0, 16.0)

    # 3. Group C (cols 23..35): moderate alternating vertical bands + sharp horizontal bar at Partition 8
    for c in range(23, 36):
        strength = 7.4 if c in (23, 24, 25, 29, 30, 31, 32, 33) else 4.2
        vals = rng.normal(strength, 3.1, size=n_rows)
        mask_low = rng.random(n_rows) < 0.28
        vals[mask_low] = rng.uniform(0.0, 1.4, size=mask_low.sum())
        mat[:, c] = np.clip(vals, 0, 13.8)
    # Crisp horizontal red enrichment bar inside black box (rows 185..192, cols 23..35)
    mat[185:192, 23:35] = np.clip(rng.normal(11.4, 2.0, size=(7, 12)), 4.5, 15.6)

    # 4. Group D (cols 36..42): medium block at Partition 9 (rows 194..211)
    for c in range(36, 42):
        vals = rng.normal(4.8, 2.6, size=n_rows)
        vals[rng.random(n_rows) < 0.35] = rng.uniform(0.0, 0.9, size=np.sum(np.zeros(1))) if False else 0.0
        # Keep realistic gaps
        gaps = rng.random(n_rows) < 0.32
        vals[gaps] = rng.uniform(0.0, 0.9, size=gaps.sum())
        mat[:, c] = np.clip(vals, 0, 12.5)
    mat[194:211, 38:42] = np.clip(rng.normal(11.5, 2.1, size=(17, 4)), 4.5, 15.8)

    # 5. Group E (cols 42..44): tall narrow bar at bottom-right (rows 212..230)
    for c in range(42, 44):
        vals = rng.uniform(0.0, 4.8, size=n_rows)
        vals[rng.random(n_rows) < 0.45] = 0.0
        mat[:, c] = vals
    mat[212:230, 42:44] = np.clip(rng.normal(11.2, 2.2, size=(18, 2)), 4.0, 15.6)

    # Add a few crisp row-wise white separators mimicking tissue boundaries
    for rb in [3, 8, 28, 152, 169, 178, 185, 194, 212, 224]:
        mat[rb, :] *= 0.25

    # Small scattered high-enrichment spots in lower rows across cols 11..41
    hot_r = rng.integers(170, 230, size=65)
    hot_c = rng.integers(11, 42, size=65)
    mat[hot_r, hot_c] = np.clip(mat[hot_r, hot_c] + rng.uniform(3.0, 6.5, size=65), 0, 15.8)

    return np.clip(mat, 0, 16.0)


def _draw_panel_d(fig, ax, colors):
    mat = _build_heatmap_matrix()
    n_rows, n_cols = mat.shape

    im = ax.imshow(
        mat,
        aspect="auto",
        cmap=colors["cmap"],
        vmin=0.0,
        vmax=16.0,
        interpolation="nearest",
        origin="upper",
    )

    # 5 iconic thick black highlight boxes matching Nature layout
    boxes = [
        (4.5, 27.5, 6.0, 134.0),    # Group A x Partition 4
        (17.5, 151.5, 3.0, 17.0),   # Group B x Partition 5
        (22.5, 184.5, 12.0, 7.0),   # Group C x Partition 8
        (37.5, 193.5, 4.0, 17.0),   # Group D x Partition 9
        (41.5, 211.5, 2.0, 18.0),   # Group E x Partition 10/11
    ]
    for bx, by, bw, bh in boxes:
        rect = patches.Rectangle((bx, by), bw, bh, fill=False, edgecolor="#111111", linewidth=1.25, zorder=5)
        ax.add_patch(rect)

    # Clean thin frame
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.spines["top"].set_visible(True)
    ax.spines["top"].set_linewidth(0.7)
    ax.spines["top"].set_color("#3A3A3A")
    ax.spines["bottom"].set_visible(True)
    ax.spines["bottom"].set_linewidth(0.7)
    ax.spines["bottom"].set_color("#3A3A3A")

    ax.set_yticks([])

    # Column labels (44 sanitized concise metric codes)
    col_labels = [
        "M01", "M02", "M03", "M04", "M05",
        "A01", "A02", "A03", "A04", "A05", "A06",
        "M06", "M07", "M08", "M09", "M10",
        "B01", "B02", "B03", "B04", "B05", "B06", "B07",
        "C01", "C02", "C03", "C04", "C05", "C06", "C07", "C08", "C09", "C10", "C11", "C12", "C13",
        "M11", "M12",
        "D01", "D02", "D03", "D04",
        "E01", "E02",
    ]
    ax.set_xticks(np.arange(n_cols))
    ax.set_xticklabels(col_labels, rotation=90, fontsize=5.1, color="#1A1A1A", va="top", ha="center")
    ax.tick_params(axis="x", length=0, pad=2.0)

    # Alternating shaded strips under rotated column labels + diagonal group names
    pos = ax.get_position()
    ax_lbl = fig.add_axes([pos.x0, pos.y0 - 0.045, pos.width, 0.045], zorder=2)
    ax_lbl.set_xlim(-0.5, n_cols - 0.5)
    ax_lbl.set_ylim(0.0, 1.0)
    ax_lbl.axis("off")

    shaded_groups = [
        (4.5, 10.5, "A组指标"),
        (15.5, 22.5, "B组指标"),
        (22.5, 35.5, "C组指标"),
        (37.5, 41.5, "D组指标"),
        (41.5, 43.5, "E组指标"),
    ]
    # Use alternating shade tones so adjacent B/C and D/E clearly read as distinct groups
    shade_cols = [colors["gray_mid"], colors["gray_shade"], colors["gray_mid"], colors["gray_shade"], colors["gray_mid"]]
    for idx, (gx0, gx1, gname) in enumerate(shaded_groups):
        rect = patches.Rectangle((gx0, 0.24), gx1 - gx0, 0.76, facecolor=shade_cols[idx], edgecolor="none", alpha=0.88, zorder=1)
        ax_lbl.add_patch(rect)
        cx = 0.5 * (gx0 + gx1)
        ax_lbl.text(
            cx + 0.25, 0.14, gname,
            fontsize=6.9, color="#1A1A1A", rotation=32,
            ha="right", va="top",
        )
    # Draw rotated column codes cleanly above the shaded boxes
    ax.set_xticklabels([])
    for ci, cl in enumerate(col_labels):
        ax_lbl.text(ci, 0.94, cl, rotation=90, fontsize=5.1, color="#161616", ha="center", va="top", zorder=3)

    # Right-side partition annotation strip
    ax_row = fig.add_axes([pos.x1 + 0.004, pos.y0, 0.014, pos.height])
    ax_row.set_xlim(0, 1)
    ax_row.set_ylim(n_rows - 0.5, -0.5)
    ax_row.axis("off")

    partitions = [
        (0, 3, "分区1", colors["gray_mid"], -1.5),
        (3, 8, "分区2", colors["gray_dark"], 5.5),
        (8, 28, "分区3", colors["gray_dark"], 18.0),
        (28, 152, "分区4", colors["gray_mid"], 90.0),
        (152, 169, "分区5", colors["gray_dark"], 160.5),
        (169, 178, "分区6", colors["gray_mid"], 173.5),
        (178, 185, "分区7", colors["gray_dark"], 181.5),
        (185, 194, "分区8", colors["gray_mid"], 189.5),
        (194, 212, "分区9", colors["gray_dark"], 203.0),
        (212, 224, "分区10", colors["gray_mid"], 218.0),
        (224, 232, "分区11", colors["gray_dark"], 228.0),
    ]
    # Alternate slightly better between Partition 2 & 3
    partitions[1] = (3, 8, "分区2", "#7C7E82", 6.2)
    for y0, y1, name, col, ty in partitions:
        ax_row.add_patch(patches.Rectangle((0, y0 - 0.5), 1.0, y1 - y0, facecolor=col, edgecolor="none"))
    ax_row.text(0.5, -4.5, "分区", fontsize=7.6, color="#1A1A1A", ha="center", va="bottom", clip_on=False)

    # Space labels so zero overlap
    label_ys = [-1.0, 7.2, 19.5, 90.0, 160.5, 171.5, 181.5, 191.0, 203.0, 218.0, 229.0]
    for (y0, y1, name, col, _), ly in zip(partitions, label_ys):
        if name in ("分区1", "分区2"):
            ax_row.plot([1.0, 1.32], [0.5 * (y0 + y1), ly], color="#555555", lw=0.5, clip_on=False)
            ax_row.text(1.42, ly, name, fontsize=6.5, color="#1A1A1A", va="center", ha="left", clip_on=False)
        else:
            ax_row.text(1.30, ly, name, fontsize=6.7, color="#1A1A1A", va="center", ha="left", clip_on=False)

    # Colorbar at bottom right below partition strip (clean separation from E02)
    cax = fig.add_axes([pos.x1 + 0.010, pos.y0 - 0.098, 0.015, 0.065])
    cbar = fig.colorbar(im, cax=cax)
    cbar.set_ticks([0, 5, 10, 15])
    cbar.ax.tick_params(labelsize=6.8, length=2.2, width=0.65, pad=2.0)
    cbar.outline.set_linewidth(0.65)
    cbar.outline.set_edgecolor("#444444")
    cax.set_title("富集度", fontsize=7.2, color="#1A1A1A", pad=4.0, loc="left")


def _peak_profile(x, peaks, baseline=0.0, noise=0.0, rng=None):
    y = np.full_like(x, baseline, dtype=float)
    for pos, height, width in peaks:
        y += height * np.exp(-0.5 * ((x - pos) / width) ** 2)
    if noise > 0 and rng is not None:
        n = rng.exponential(noise, size=x.size)
        y += n * 0.75
    return y


def _draw_track_arc(ax, x0, x1, y0, height, color="#96989C", lw=1.15, marker_size=1.8, zorder=4):
    # Parabolic/cubic bezier arc with tiny square endpoint ticks
    verts = [
        (x0, y0),
        (x0 + 0.14 * (x1 - x0), y0 + height),
        (x1 - 0.14 * (x1 - x0), y0 + height),
        (x1, y0),
    ]
    codes = [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4]
    path = MplPath(verts, codes)
    ax.add_patch(patches.PathPatch(path, facecolor="none", edgecolor=color, lw=lw, zorder=zorder, alpha=0.92))
    ax.plot([x0, x1], [y0, y0], linestyle="none", marker="s", markersize=marker_size,
            markerfacecolor=color, markeredgecolor=color, zorder=zorder + 0.5)


def _draw_panel_e(fig, colors):
    x_min, x_max = 0.772, 1.066
    x_grid = np.linspace(x_min, x_max, 1400)
    trigger_x = 0.863

    left = 0.175
    width = 0.795

    # Coordinate ruler + module schematic axis at top of panel e
    ax_top = fig.add_axes([left, 0.386, width, 0.056])
    ax_top.set_xlim(x_min, x_max)
    ax_top.set_ylim(0.0, 1.0)
    ax_top.axis("off")

    # Ruler line and ticks pointing down
    ax_top.plot([0.78, 1.062], [0.68, 0.68], color="#303030", lw=0.75)
    for xt, lab in [(0.80, "0.80 M"), (0.85, "0.85 M"), (0.90, "0.90 M"),
                    (0.95, "0.95 M"), (1.00, "1.00 M"), (1.05, "1.05 M")]:
        ax_top.plot([xt, xt], [0.68, 0.56], color="#303030", lw=0.75)
        ax_top.text(xt, 0.76, lab, fontsize=7.6, color="#1A1A1A", ha="center", va="bottom")

    # Trigger marker & label
    wedge = patches.Polygon(
        [(trigger_x - 0.0023, 0.40), (trigger_x + 0.0023, 0.40), (trigger_x, 0.06)],
        closed=True, facecolor="#1A1A1A", edgecolor="#1A1A1A", lw=0.5, zorder=5,
    )
    ax_top.add_patch(wedge)
    ax_top.text(trigger_x - 0.0038, 0.25, "节点P12\n置信度 = 0.50", fontsize=7.3,
                color="#1A1A1A", ha="right", va="center", linespacing=1.18)

    # Row label on far left
    ax_top.text(x_min - 0.012, 0.22, "结构轨道", fontsize=7.9, color="#1A1A1A", ha="right", va="center")

    # Module A (black blocks, left-pointing chevrons)
    y_mod = 0.22
    ax_top.plot([0.892, 0.964], [y_mod, y_mod], color="#111111", lw=0.95)
    for bx, bw in [(0.892, 0.0032), (0.902, 0.0011), (0.908, 0.0008), (0.916, 0.0012),
                   (0.922, 0.0010), (0.937, 0.0010), (0.946, 0.0008), (0.952, 0.0009),
                   (0.954, 0.0012), (0.956, 0.0016), (0.959, 0.0052)]:
        ax_top.add_patch(patches.Rectangle((bx, y_mod - 0.12), bw, 0.24, facecolor="#111111", edgecolor="none"))
    for cx in [0.900, 0.912, 0.926, 0.933, 0.942, 0.950]:
        ax_top.plot([cx + 0.0012, cx, cx + 0.0012], [y_mod - 0.055, y_mod, y_mod + 0.055], color="#111111", lw=0.55)
    ax_top.text(0.889, y_mod, "模块A", fontsize=7.7, fontweight="bold", color="#111111", ha="right", va="center")

    # Module B (gray blocks, right-pointing chevrons)
    ax_top.plot([0.992, 1.008], [y_mod, y_mod], color="#6C6E72", lw=0.95)
    for bx, bw in [(0.992, 0.0009), (0.997, 0.0010), (0.999, 0.0012), (1.002, 0.0016), (1.006, 0.0020)]:
        ax_top.add_patch(patches.Rectangle((bx, y_mod - 0.12), bw, 0.24, facecolor="#6C6E72", edgecolor="none"))
    for cx in [0.995, 1.004]:
        ax_top.plot([cx - 0.0010, cx, cx - 0.0010], [y_mod - 0.055, y_mod, y_mod + 0.055], color="#6C6E72", lw=0.55)
    ax_top.text(0.989, y_mod, "模块B", fontsize=7.4, color="#555659", ha="right", va="center")

    # Module C (gray blocks, right-pointing chevrons)
    ax_top.plot([1.048, 1.060], [y_mod, y_mod], color="#6C6E72", lw=0.95)
    for bx, bw in [(1.048, 0.0010), (1.057, 0.0008), (1.059, 0.0014)]:
        ax_top.add_patch(patches.Rectangle((bx, y_mod - 0.12), bw, 0.24, facecolor="#6C6E72", edgecolor="none"))
    for cx in [1.052, 1.055]:
        ax_top.plot([cx - 0.0010, cx, cx - 0.0010], [y_mod - 0.055, y_mod, y_mod + 0.055], color="#6C6E72", lw=0.55)
    ax_top.text(1.045, y_mod, "模块C", fontsize=7.4, color="#555659", ha="right", va="center")

    # Continuous vertical gray highlight stripe across all 6 tracks (drawn behind tracks)
    fig_bg_ax = fig.add_axes([left, 0.025, width, 0.354], zorder=0)
    fig_bg_ax.set_xlim(x_min, x_max)
    fig_bg_ax.set_ylim(0, 1)
    fig_bg_ax.axis("off")
    fig_bg_ax.axvspan(trigger_x - 0.0015, trigger_x + 0.0015, color=colors["bg_band"], alpha=0.92, zorder=0)

    rng = np.random.default_rng(771)

    track_specs = [
        {
            "name": "多能态\n前体通道",
            "ylim": (0, 29),
            "yticks": [0, 10, 20],
            "peaks": [(0.842, 11.5, 0.00038), (0.856, 12.2, 0.00035), (0.858, 10.5, 0.00035),
                      (0.863, 21.5, 0.00036), (0.892, 24.0, 0.00040), (0.922, 4.2, 0.00042), (0.978, 2.5, 0.00050)],
            "baseline": 0.12,
            "noise": 0.05,
            "arcs": [
                (0.863, 0.892, 22.0, 15.0, colors["crimson"], 1.35),
                (0.842, 0.892, 12.5, 22.0, colors["gray_arc"], 1.05),
                (0.856, 0.892, 13.0, 20.5, colors["gray_arc"], 0.95),
                (0.858, 0.892, 11.5, 19.5, colors["gray_arc"], 0.95),
                (0.863, 0.892, 19.0, 13.5, colors["gray_arc"], 0.95),
                (0.892, 0.922, 22.5, 12.5, colors["gray_arc"], 1.05),
            ],
            "inline_labels": True,
        },
        {
            "name": "基准通道K",
            "ylim": (0, 29),
            "yticks": [0, 10, 20],
            "peaks": [(0.842, 9.8, 0.00035), (0.856, 10.4, 0.00034), (0.858, 8.8, 0.00034),
                      (0.863, 5.2, 0.00038), (0.892, 21.5, 0.00040), (0.922, 3.0, 0.00040)],
            "baseline": 0.10,
            "noise": 0.04,
            "arcs": [
                (0.774, 0.992, 1.5, 2.8, colors["gray_arc"], 0.95),
                (0.842, 0.892, 10.5, 19.5, colors["gray_arc"], 1.05),
                (0.856, 0.892, 11.0, 18.0, colors["gray_arc"], 0.95),
                (0.858, 0.892, 9.5, 17.5, colors["gray_arc"], 0.95),
                (0.863, 0.892, 6.0, 21.0, colors["gray_arc"], 1.05),
                (0.878, 0.892, 2.2, 22.0, colors["gray_arc"], 0.95),
                (0.888, 0.892, 5.2, 16.0, colors["gray_arc"], 0.9),
                (0.892, 0.922, 21.0, 11.0, colors["gray_arc"], 1.05),
                (0.892, 0.992, 2.0, 3.5, colors["gray_arc"], 0.9),
            ],
            "inline_labels": False,
        },
        {
            "name": "激活态\n通道T",
            "ylim": (0, 21),
            "yticks": [0, 5, 10, 15],
            "peaks": [(0.824, 1.8, 0.00045), (0.892, 19.2, 0.00038), (0.902, 2.4, 0.00040),
                      (0.922, 4.6, 0.00042), (0.979, 2.2, 0.00048)],
            "baseline": 0.10,
            "noise": 0.04,
            "arcs": [
                (0.892, 0.922, 2.2, 18.5, colors["gray_arc"], 1.05),
                (0.922, 0.992, 2.0, 13.5, colors["gray_arc"], 0.95),
                (0.935, 0.992, 2.0, 15.5, colors["gray_arc"], 0.95),
                (0.962, 0.992, 2.0, 12.0, colors["gray_arc"], 0.95),
                (0.974, 0.992, 2.0, 16.5, colors["gray_arc"], 1.0),
            ],
            "inline_labels": False,
        },
        {
            "name": "稳态\n通道B",
            "ylim": (0, 16),
            "yticks": [0, 5, 10],
            "peaks": [(0.824, 6.2, 0.00040), (0.892, 1.8, 0.00042), (0.922, 7.6, 0.00042), (0.978, 1.2, 0.00050)],
            "baseline": 0.08,
            "noise": 0.03,
            "arcs": [
                (0.892, 0.922, 2.2, 15.2, colors["gray_arc"], 1.05),
            ],
            "inline_labels": False,
        },
        {
            "name": "常规通道\nM (正向)",
            "ylim": (0, 21),
            "yticks": [0, 5, 10, 15],
            "peaks": [(0.785, 3.8, 0.00040), (0.892, 16.5, 0.00038), (0.922, 2.2, 0.00045),
                      (0.978, 2.6, 0.00046), (0.985, 1.8, 0.00048)],
            "baseline": 0.08,
            "noise": 0.03,
            "arcs": [],
            "inline_labels": False,
        },
        {
            "name": "外周缓冲\n通道",
            "ylim": (0, 2.2),
            "yticks": [0, 0.5, 1.0, 1.5],
            "peaks": [(0.863, 0.25, 0.00048), (0.892, 1.85, 0.00042), (0.922, 0.42, 0.00045),
                      (0.976, 0.45, 0.00046), (0.984, 0.40, 0.00048), (0.992, 0.42, 0.00052)],
            "baseline": 0.04,
            "noise": 0.085,
            "arcs": [
                (0.892, 0.895, 1.15, 0.85, colors["gray_arc"], 0.9),
                (0.976, 0.992, 0.58, 1.75, colors["gray_arc"], 0.95),
                (0.984, 0.992, 0.58, 1.45, colors["gray_arc"], 0.9),
            ],
            "inline_labels": False,
        },
    ]

    top_y = 0.326
    track_h = 0.045
    gap_y = 0.0145

    for idx, spec in enumerate(track_specs):
        by = top_y - idx * (track_h + gap_y)
        ax = fig.add_axes([left, by, width, track_h], facecolor="none", zorder=2)
        ax.set_xlim(x_min, x_max)
        ax.set_ylim(spec["ylim"])

        y_vals = _peak_profile(x_grid, spec["peaks"], baseline=spec["baseline"], noise=spec["noise"], rng=rng)
        ax.fill_between(x_grid, 0, y_vals, color=colors["track_blue"], alpha=0.88, linewidth=0, zorder=3)
        ax.plot(x_grid, y_vals, color=colors["track_blue"], lw=0.65, zorder=3.5)

        # Draw arcs extending cleanly into the headroom above each track
        for x0, x1, y0, h, col, lw in spec["arcs"]:
            _draw_track_arc(ax, x0, x1, y0, h, color=col, lw=lw, marker_size=1.8, zorder=4)
            # Enable clipping off for arcs that arch slightly above ylim
        for p in ax.patches:
            p.set_clip_on(False)
        for l in ax.lines[1:]:
            l.set_clip_on(False)

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["bottom"].set_visible(False)
        ax.spines["left"].set_linewidth(0.75)
        ax.spines["left"].set_color("#2B2B2B")
        ax.spines["left"].set_bounds(spec["yticks"][0], spec["yticks"][-1])

        ax.set_xticks([])
        ax.set_yticks(spec["yticks"])
        yt_labels = [str(v) if isinstance(v, int) or v != 0 else "0" for v in spec["yticks"]]
        if spec["ylim"][1] < 3:
            yt_labels = ["0", "0.5", "1.0", "1.5"]
        ax.set_yticklabels(yt_labels, fontsize=6.6, color="#1A1A1A")
        ax.tick_params(axis="y", length=3.0, width=0.7, pad=2.2)

        # Left track title
        ax.text(-0.048, 0.45, spec["name"], transform=ax.transAxes,
                fontsize=7.6, color="#1A1A1A", ha="right", va="center", linespacing=1.18)

        if spec["inline_labels"]:
            ax.text(0.008, 0.90, "链路模型预测", transform=ax.transAxes,
                    fontsize=7.2, color=colors["gray_arc"], ha="left", va="center")
            ax.text(0.008, 0.48, "信号强度", transform=ax.transAxes,
                    fontsize=7.2, color=colors["track_blue"], ha="left", va="center")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()

    # Exact aspect ratio match to reference (2163 x 1779, ar = 1.216)
    fig = plt.figure(figsize=(12.16, 10.0), facecolor="#FFFFFF")

    # Panel a (top-left schematic)
    ax_a = fig.add_axes([0.015, 0.785, 0.425, 0.185])
    _draw_panel_a(ax_a, colors)

    # Panel b (middle-left scatter)
    ax_b = fig.add_axes([0.072, 0.568, 0.145, 0.175])
    _draw_panel_b(ax_b, colors)

    # Panel c (middle-center scatter + legend)
    ax_c = fig.add_axes([0.285, 0.568, 0.145, 0.175])
    _draw_panel_c(ax_c, colors)

    # Panel d (top-right enrichment heatmap + strips)
    ax_d = fig.add_axes([0.525, 0.592, 0.395, 0.365])
    _draw_panel_d(fig, ax_d, colors)

    # Panel e (bottom multi-track signal & chromatin loop arcs)
    _draw_panel_e(fig, colors)

    # Bold lowercase Nature panel letters
    letter_kw = dict(fontsize=12.0, fontweight="bold", color="#111111", ha="left", va="top")
    fig.text(0.010, 0.985, "a", **letter_kw)
    fig.text(0.010, 0.768, "b", **letter_kw)
    fig.text(0.228, 0.768, "c", **letter_kw)
    fig.text(0.515, 0.985, "d", **letter_kw)
    fig.text(0.010, 0.452, "e", **letter_kw)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
