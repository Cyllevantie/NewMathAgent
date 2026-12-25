# -*- coding: utf-8 -*-
"""d00572: 多工况响应热图与环形分类分布图（1:1 复刻，中文化与领域脱敏版）"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_hex
from matplotlib.patches import (
    Circle,
    FancyArrowPatch,
    FancyBboxPatch,
    Polygon,
    Rectangle,
    Wedge,
)
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _is_recolor_mode() -> bool:
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )


def _cmap_override() -> str:
    return os.environ.get("NMA_FIG_CMAP", "").strip()


def _resolve_colors(default_colors: list[str], n: int | None = None) -> list[str]:
    if not _is_recolor_mode():
        return default_colors
    pal = list(get_palette("auto"))
    if not pal:
        return default_colors
    target_n = n if n is not None else len(default_colors)
    out = []
    for i in range(target_n):
        base = pal[i % len(pal)]
        # Slight deterministic shade modulation when cycling so adjacent wedges separate cleanly
        if i >= len(pal):
            rgb = np.array(matplotlib.colors.to_rgb(base))
            shift = 0.14 * ((i // len(pal)) % 3 - 0.8)
            rgb = np.clip(rgb * (1.0 - max(0, shift)) + (1.0 if shift < 0 else 0.0) * abs(shift), 0, 1)
            out.append(to_hex(rgb))
        else:
            out.append(base)
    return out


def _build_panel_a_cmap():
    override = _cmap_override()
    if override:
        return plt.get_cmap(override)
    return LinearSegmentedColormap.from_list(
        "panel_a_blue",
        ["#FFFFFF", "#ECEBF6", "#C8C5E4", "#8988C6", "#4E5BA9", "#34479C"],
    )


def _build_panel_c_cmap():
    override = _cmap_override()
    if override:
        return plt.get_cmap(override)
    return LinearSegmentedColormap.from_list(
        "panel_c_growth",
        ["#0D0914", "#2E154F", "#62266C", "#A12A64", "#D64C41", "#F48420", "#F9CC35", "#FDF9B4"],
    )


def _draw_factor_icon(ax, cx: float, cy: float, s: float = 1.0, stroke: str = "#111111"):
    """Draw abstract dual-ring schematic factor icon (hex + pentagon + handles)."""
    r1 = 0.095 * s
    ang1 = np.deg2rad(np.arange(6) * 60 + 30)
    h1 = np.column_stack([cx - 0.055 * s + r1 * np.cos(ang1), cy - 0.03 * s + r1 * np.sin(ang1)])
    ax.add_patch(Polygon(h1, closed=True, fill=False, edgecolor=stroke, lw=1.35))
    # Attached smaller pentagon
    r2 = 0.072 * s
    px = cx + 0.095 * s
    py = cy + 0.055 * s
    ang2 = np.deg2rad(np.arange(5) * 72 - 18)
    h2 = np.column_stack([px + r2 * np.cos(ang2), py + r2 * np.sin(ang2)])
    ax.add_patch(Polygon(h2, closed=True, fill=False, edgecolor=stroke, lw=1.35))
    # Connecting link & outer stems
    ax.plot([h1[0, 0], h2[2, 0]], [h1[0, 1], h2[2, 1]], color=stroke, lw=1.35)
    ax.plot([h1[3, 0], h1[3, 0] - 0.065 * s], [h1[3, 1], h1[3, 1] - 0.04 * s], color=stroke, lw=1.35)
    ax.plot([h2[0, 0], h2[0, 0] + 0.05 * s], [h2[0, 1], h2[0, 1] + 0.055 * s], color=stroke, lw=1.35)
    ax.add_patch(Circle((h1[4, 0] - 0.01 * s, h1[4, 1] - 0.05 * s), 0.012 * s, fc=stroke, ec=stroke))
    ax.add_patch(Circle((h2[1, 0] + 0.01 * s, h2[1, 1] + 0.04 * s), 0.012 * s, fc=stroke, ec=stroke))


def _draw_layered_column_icon(ax, cx: float, cy: float, w: float = 0.09, h: float = 0.62):
    """Abstract multi-layer stratified system column + sampling tube."""
    # Layered trapezoid/column
    colors = ["#4F81BD", "#70AD46", "#D9C358", "#B57B48", "#8F6A9A", "#5A8A7E", "#C89A54", "#6B7C93"]
    if _is_recolor_mode():
        colors = _resolve_colors(colors, len(colors))
    n = 12
    ys = np.linspace(cy - h * 0.48, cy + h * 0.44, n + 1)
    for i in range(n):
        frac0 = i / n
        frac1 = (i + 1) / n
        x0 = cx - w * (0.65 - 0.35 * frac0)
        x1 = cx + w * (0.65 - 0.35 * frac0)
        x2 = cx + w * (0.65 - 0.35 * frac1)
        x3 = cx - w * (0.65 - 0.35 * frac1)
        poly = Polygon([[x0, ys[i]], [x1, ys[i]], [x2, ys[i + 1]], [x3, ys[i + 1]]],
                       closed=True, fc=colors[i % len(colors)], ec="#333333", lw=0.45)
        ax.add_patch(poly)
    # Small sampling vial beside column
    vx = cx + w * 0.92
    vw = w * 0.36
    vy0 = cy - h * 0.44
    vh = h * 0.72
    ax.add_patch(FancyBboxPatch((vx, vy0), vw, vh,
                                boxstyle="round,pad=0.002,rounding_size=0.015",
                                fc="#E8EEF6", ec="#333333", lw=0.9))
    ax.add_patch(Rectangle((vx + 0.002, vy0 + 0.004), vw - 0.004, vh * 0.56,
                           fc="#9EB9DA", ec="none"))
    ax.plot([vx - 0.004, vx + vw + 0.004], [vy0 + vh, vy0 + vh], color="#333333", lw=1.4)


def _draw_spectrum_icon(ax, x0: float, y0: float, w: float, h: float):
    """Draw clean spectral peak readout icon."""
    ax.plot([x0, x0, x0 + w], [y0 + h, y0, y0], color="#111111", lw=1.35)
    peaks = [
        (0.08, 0.22), (0.14, 0.14), (0.21, 0.52), (0.29, 0.18),
        (0.37, 0.32), (0.42, 0.88), (0.46, 0.19), (0.55, 0.42),
        (0.63, 0.15), (0.71, 0.62), (0.78, 0.26), (0.86, 0.38),
        (0.92, 0.16),
    ]
    for px, ph in peaks:
        ax.plot([x0 + px * w, x0 + px * w], [y0, y0 + ph * h], color="#111111", lw=1.2)


def _draw_panel_a_schematic(fig):
    ax = fig.add_axes([0.046, 0.920, 0.425, 0.068])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Dashed frame
    rect = Rectangle((0.008, 0.04), 0.984, 0.92, fill=False,
                     edgecolor="#6E6E6E", lw=1.05, linestyle=(0, (6, 4)))
    ax.add_patch(rect)

    # Left: input factor icon
    _draw_factor_icon(ax, 0.105, 0.62, s=0.88)
    ax.text(0.115, 0.22, "22 类输入因子", ha="center", va="center", fontsize=8.1, color="#1A1A1A")

    # Arrow 1
    ax.annotate("", xy=(0.305, 0.56), xytext=(0.205, 0.56),
                arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.28", color="#111111", lw=1.35))

    # Middle: layered column
    _draw_layered_column_icon(ax, 0.375, 0.52, w=0.068, h=0.72)
    ax.text(0.552, 0.52, "29 个基准\n系统工况", ha="center", va="center", fontsize=8.0, color="#1A1A1A", linespacing=1.22)

    # Arrow 2
    ax.annotate("", xy=(0.715, 0.56), xytext=(0.640, 0.56),
                arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.28", color="#111111", lw=1.35))

    # Right: spectrum plot
    _draw_spectrum_icon(ax, 0.735, 0.31, 0.22, 0.54)
    ax.text(0.845, 0.17, "频谱响应检测", ha="center", va="center", fontsize=8.0, color="#1A1A1A")


def _draw_panel_a_legend(fig):
    """Legend for transformation arrow and 3 node state colors right of schematic A."""
    ax = fig.add_axes([0.478, 0.920, 0.115, 0.068])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    default_dot_colors = ["#ED2225", "#29ABE2", "#E6B422"]
    dot_colors = _resolve_colors(default_dot_colors, 3)

    # Curved transformation arrow
    arr = FancyArrowPatch((0.10, 0.84), (0.23, 0.68),
                          connectionstyle="arc3,rad=0.45",
                          arrowstyle="-|>,head_length=3.5,head_width=2.2",
                          color="#111111", lw=1.2)
    ax.add_patch(arr)
    ax.text(0.28, 0.78, "拓扑转换", ha="left", va="center", fontsize=8.0, color="#1A1A1A")

    labels = ["耦合型", "基础型", "修饰型"]
    ys = [0.51, 0.32, 0.13]
    for c, lbl, yy in zip(dot_colors, labels, ys):
        ax.add_patch(Circle((0.14, yy), 0.048, fc=c, ec="none"))
        ax.text(0.28, yy, lbl, ha="left", va="center", fontsize=8.0, color="#1A1A1A")


def _generate_panel_a_data(rng: np.random.Generator) -> np.ndarray:
    """22 rows x 27 columns (25 numbered conditions + '-' + baseline), values in [0, 1].
    Higher values = darker blue = % remaining at 48h (bottom of colorbar).
    Lower values = white = completely transformed / depleted.
    """
    n_rows, n_cols = 22, 27
    mat = rng.uniform(0.0, 0.14, size=(n_rows, n_cols))

    # Row-specific patterns mimicking reference heatmap closely
    # cols: 0..24 are 1..20,24,26,27,28,29; col 25 is '-'; col 26 is baseline
    mat[:, 25] = np.nan  # thin blank separator before baseline

    # Dark blue retention signatures matching reference visual density
    row_profiles = {
        0:  [(1,0.55),(2,0.50),(6,0.45),(10,0.45),(11,0.72),(14,0.88),(16,0.55),(23,0.48),(26,0.92)],
        1:  [(1,0.62),(3,0.65),(4,0.58),(10,0.75),(12,0.62),(16,0.58),(17,0.42),(23,0.80),(24,0.65),(26,0.95)],
        2:  [(0,0.88),(1,0.72),(3,0.48),(10,0.85),(12,0.78),(16,0.82),(17,0.70),(23,0.85),(24,0.75),(26,0.95)],
        3:  [(2,0.42),(10,0.70),(16,0.60),(23,0.68),(24,0.60),(26,0.90)],
        4:  [(1,0.78),(2,0.88),(3,0.90),(4,0.85),(5,0.82),(6,0.88),(7,0.42),(9,0.55),(10,0.40),(11,0.78),(12,0.80),(14,0.92),(15,0.85),(17,0.78),(19,0.68),(20,0.75),(21,0.60),(23,0.88),(24,0.72),(26,0.95)],
        5:  [(0,0.28),(1,0.58),(8,0.85),(9,0.75),(10,0.72),(11,0.68),(12,0.88),(15,0.88),(16,0.45),(17,0.88),(24,0.55),(26,0.92)],
        6:  [(0,0.88),(1,0.88),(2,0.92),(8,0.88),(9,0.58),(10,0.65),(11,0.62),(15,0.85),(17,0.85),(21,0.45),(24,0.78),(26,0.92)],
        7:  [(0,0.75),(2,0.82),(3,0.78),(4,0.85),(5,0.88),(6,0.90),(7,0.88),(8,0.85),(9,0.88),(10,0.75),(11,0.68),(12,0.65),(13,0.72),(15,0.80),(16,0.40),(17,0.78),(21,0.65),(22,0.72),(23,0.75),(24,0.85),(26,0.95)],
        8:  [(0,0.78),(1,0.85),(2,0.68),(9,0.82),(10,0.88),(11,0.75),(12,0.80),(14,0.90),(16,0.45),(17,0.72),(21,0.50),(24,0.70),(26,0.92)],
        9:  [(0,0.88),(1,0.88),(2,0.90),(3,0.90),(4,0.85),(5,0.82),(6,0.88),(7,0.88),(8,0.88),(9,0.85),(10,0.75),(11,0.88),(12,0.78),(13,0.88),(14,0.85),(15,0.80),(17,0.88),(18,0.72),(19,0.82),(20,0.78),(21,0.88),(22,0.80),(23,0.88),(24,0.85),(26,0.96)],
        # Group C (rows 10, 11, 12)
        10: [(0,0.22),(1,0.30),(10,0.25),(14,0.40),(16,0.52),(26,0.88)],
        11: [(1,0.58),(2,0.78),(4,0.88),(6,0.68),(7,0.60),(9,0.88),(10,0.55),(11,0.72),(12,0.75),(13,0.80),(16,0.88),(20,0.85),(22,0.75),(24,0.80),(26,0.95)],
        12: [(0,0.65),(1,0.78),(2,0.80),(3,0.82),(4,0.88),(5,0.85),(6,0.88),(7,0.85),(8,0.88),(9,0.85),(10,0.72),(11,0.70),(12,0.82),(13,0.78),(14,0.88),(15,0.82),(16,0.88),(17,0.82),(18,0.80),(19,0.78),(20,0.82),(21,0.88),(22,0.85),(23,0.88),(24,0.90),(26,0.95)],
        # Group D (rows 13, 14)
        13: [(0,0.18),(10,0.25),(14,0.35),(26,0.90)],
        14: [(4,0.82),(9,0.78),(10,0.75),(13,0.70),(15,0.75),(17,0.65),(20,0.72),(23,0.85),(26,0.95)],
        # Group E (rows 15, 16, 17)
        15: [(1,0.25),(11,0.32),(16,0.28),(26,0.90)],
        16: [(0,0.20),(8,0.35),(9,0.55),(10,0.68),(13,0.48),(16,0.58),(26,0.92)],
        17: [(3,0.42),(4,0.55),(7,0.82),(9,0.85),(10,0.80),(11,0.48),(12,0.58),(13,0.75),(14,0.68),(15,0.72),(16,0.45),(19,0.60),(21,0.85),(22,0.90),(23,0.88),(24,0.50),(26,0.95)],
        # Group F (rows 18, 19)
        18: [(1,0.18),(10,0.25),(17,0.22),(26,0.88)],
        19: [(1,0.45),(3,0.28),(10,0.48),(11,0.52),(14,0.58),(16,0.38),(21,0.35),(23,0.42),(26,0.92)],
        # Group G (rows 20, 21)
        20: [(0,0.16),(11,0.28),(17,0.20),(26,0.88)],
        21: [(0,0.68),(2,0.45),(3,0.62),(4,0.70),(8,0.50),(10,0.48),(11,0.72),(12,0.88),(13,0.68),(14,0.75),(15,0.58),(16,0.80),(17,0.62),(19,0.50),(20,0.60),(21,0.82),(22,0.68),(23,0.55),(24,0.48),(26,0.94)],
    }
    for r, items in row_profiles.items():
        for c, val in items:
            mat[r, c] = np.clip(val + rng.uniform(-0.08, 0.08), 0.0, 1.0)
    return mat


def _draw_panel_a(fig, rng: np.random.Generator):
    _draw_panel_a_schematic(fig)
    _draw_panel_a_legend(fig)

    # Panel A heatmap
    mat = _generate_panel_a_data(rng)
    cmap_a = _build_panel_a_cmap()

    # Exact row y-centers (top-to-bottom) with crisp small gaps between transformation groups
    row_labels = [
        "通道 α01", "复合项 β02", "稳态项 γ03", "边界项 δ04",
        "基准 M01", "调制 M02", "核心 M03", "聚合 M04", "偏移 M05", "派生 M06",
        "链式 C1", "过渡 C2", "终态 C3",
        "链式 D1", "终态 D2",
        "链式 E1", "过渡 E2", "终态 E3",
        "链式 F1", "终态 F2",
        "链式 G1", "终态 G2",
    ]
    # Type codes: 0=coupled (red), 1=base (cyan), 2=modified (gold)
    row_types = [
        0, 2, 2, 2,
        1, 1, 1, 1, 1, 1,
        0, 0, 1,
        0, 1,
        0, 0, 1,
        0, 1,
        0, 1,
    ]
    default_dot_colors = ["#ED2225", "#29ABE2", "#E6B422"]
    dot_colors = _resolve_colors(default_dot_colors, 3)

    # Compute grouped vertical positions inside [0, 1]
    gap_after = {9: 0.28, 12: 0.28, 14: 0.28, 17: 0.28, 19: 0.28}
    y_bot = []
    cur = 0.0
    for r in range(21, -1, -1):
        y_bot.append((r, cur))
        cur += 1.0 + gap_after.get(r - 1, 0.0)
    total_h = cur
    y_map = {r: yb for r, yb in y_bot}

    # Main heatmap axis
    ax = fig.add_axes([0.152, 0.628, 0.422, 0.256])
    ax.set_xlim(0, 27)
    ax.set_ylim(0, total_h)
    ax.set_facecolor("#FFFFFF")

    # Draw each cell (so horizontal group gaps are crisp white bands)
    for r in range(22):
        yb = y_map[r]
        for c in range(27):
            val = mat[r, c]
            if np.isnan(val):
                continue
            color = cmap_a(val)
            ax.add_patch(Rectangle((c, yb), 1.0, 1.0, fc=color, ec="none"))

    # Crisp group boundary boxes (outer border around main block + each sub-group)
    groups = [(0, 9), (10, 12), (13, 14), (15, 17), (18, 19), (20, 21)]
    for r_start, r_end in groups:
        yb = y_map[r_end]
        gh = (y_map[r_start] + 1.0) - yb
        ax.add_patch(Rectangle((0, yb), 25.0, gh, fill=False, ec="#666666", lw=0.75))
        ax.add_patch(Rectangle((25.22, yb), 1.78, gh, fill=False, ec="#666666", lw=0.75))
        # Also light vertical line separating baseline col
    # Hide spines, draw custom ticks
    for sp in ax.spines.values():
        sp.set_visible(False)

    col_labels = [
        "1", "2", "3", "4", "5", "6", "7", "8", "9", "10",
        "11", "12", "13", "14", "15", "16", "17", "18", "19", "20",
        "24", "26", "27", "28", "29", "-", "基线",
    ]
    x_centers = [c + 0.5 for c in range(25)] + [25.12, 26.12]
    ax.xaxis.tick_top()
    ax.set_xticks(x_centers)
    ax.set_xticklabels(col_labels, fontsize=6.4, color="#1A1A1A")
    ax.tick_params(axis="x", which="both", length=0, pad=2.5)
    ax.set_yticks([])

    # Top header above column labels
    fig.text(0.352, 0.899, "MV 工况编号", ha="center", va="bottom", fontsize=8.3, fontweight="bold", color="#1A1A1A")

    # Overlay axis on the left for vertical label, curved arrows, row labels, and dots
    ax_l = fig.add_axes([0.008, 0.628, 0.144, 0.256])
    ax_l.set_xlim(0, 1)
    ax_l.set_ylim(0, total_h)
    ax_l.axis("off")

    ax_l.text(0.08, total_h * 0.50, "输入因子：", rotation=90, ha="center", va="center",
              fontsize=8.4, fontweight="bold", color="#1A1A1A")

    for r in range(22):
        yc = y_map[r] + 0.5
        ax_l.text(0.895, yc, row_labels[r], ha="right", va="center", fontsize=7.2, color="#1A1A1A")
        # Colored circle indicator (scaled properly via aspect)
        ax_l.scatter([0.955], [yc], s=28, color=dot_colors[row_types[r]], edgecolors="none", zorder=4, clip_on=False)

    # Curved transformation arrows on the left of linked groups
    def _link(r_from: int, r_to: int, x_anchor: float, rad: float = 0.58):
        y1 = y_map[r_from] + 0.5
        y2 = y_map[r_to] + 0.5
        arr = FancyArrowPatch((x_anchor, y1), (x_anchor + 0.03, y2),
                              connectionstyle=f"arc3,rad={rad}",
                              arrowstyle="-|>,head_length=3.0,head_width=1.8",
                              color="#222222", lw=0.85)
        ax_l.add_patch(arr)

    _link(10, 11, 0.45, 0.52)
    _link(10, 12, 0.41, 0.50)
    _link(11, 12, 0.47, 0.55)
    _link(13, 14, 0.45, 0.55)
    _link(15, 16, 0.45, 0.52)
    _link(15, 17, 0.41, 0.50)
    _link(16, 17, 0.47, 0.55)
    _link(18, 19, 0.45, 0.55)
    _link(20, 21, 0.45, 0.55)

    # Colorbar for Panel A (inverted: 0% white top, 100% dark blue bottom)
    cax = fig.add_axes([0.594, 0.918, 0.017, 0.070])
    grad = np.linspace(0, 1, 256).reshape(256, 1)
    cax.imshow(grad, aspect="auto", cmap=cmap_a, vmin=0, vmax=1, origin="upper")
    cax.set_xticks([])
    cax.set_yticks([0, 255])
    cax.set_yticklabels(["0%", "100%"], fontsize=7.5, color="#1A1A1A")
    cax.yaxis.tick_right()
    cax.tick_params(axis="y", length=0, pad=2.5)
    for sp in cax.spines.values():
        sp.set_edgecolor("#444444")
        sp.set_linewidth(0.7)
    fig.text(0.628, 0.953, "48h 留存率 (%)", rotation=-90, ha="left", va="center",
             fontsize=7.2, color="#1A1A1A")


def _draw_panel_b(fig):
    """Panel B: 27-category circular rose chart (Coxcomb / polar bar)."""
    # Exact categories clockwise starting slightly right of 12 o'clock
    items = [
        ("花型谱",   0.58, "#5B73B7"),
        ("主簇 II",  0.74, "#F07F3A"),
        ("谐波簇",   0.64, "#8E9094"),
        ("副簇 IV",  0.54, "#F2C94C"),
        ("基准簇",   0.70, "#689FDB"),
        ("高频簇",   0.85, "#70AD46"),
        ("双峰簇",   0.82, "#264478"),
        ("复合簇",   0.66, "#8E4427"),
        ("深谱簇",   0.60, "#646464"),
        ("强振簇",   0.80, "#99752B"),
        ("边缘簇",   0.52, "#436930"),
        ("曲谱簇",   0.37, "#2B5B84"),
        ("带通簇",   0.58, "#367CC1"),
        ("脉冲簇",   0.54, "#F1975B"),
        ("稳态簇",   0.46, "#A9A9A9"),
        ("核心指标组", 0.98, "#F9D04B"),
        ("桥接簇",   0.48, "#6EA5DB"),
        ("多阶簇",   0.64, "#8CC167"),
        ("外围簇",   0.50, "#5D9BD4"),
        ("其他组",   0.74, "#D16328"),
        ("低阶项",   0.40, "#A5A5A5"),
        ("辅助簇",   0.50, "#8C852B"),
        ("对称簇",   0.72, "#2670B8"),
        ("调节项",   0.60, "#5B9BD5"),
        ("缓冲簇",   0.68, "#82A0D4"),
        ("周期簇",   0.62, "#F3B083"),
        ("基础项",   0.45, "#A4B7D6"),
    ]
    labels = [x[0] for x in items]
    radii = [x[1] for x in items]
    def_colors = [x[2] for x in items]
    colors = _resolve_colors(def_colors, len(def_colors))

    # Avoid biological hint word in label 0
    labels[0] = "峰簇 I"

    ax = fig.add_axes([0.622, 0.620, 0.372, 0.322])
    ax.set_xlim(-1.28, 1.28)
    ax.set_ylim(-1.28, 1.28)
    ax.set_aspect("equal")
    ax.axis("off")

    n = len(items)
    d_theta = 360.0 / n
    gap = 3.0  # degrees white gap between wedges
    r_inner = 0.08
    start_deg = 89.0  # clockwise from just right of top

    for i, (lbl, r_val, col) in enumerate(zip(labels, radii, colors)):
        th_hi = start_deg - i * d_theta - gap * 0.5
        th_lo = start_deg - (i + 1) * d_theta + gap * 0.5
        w = Wedge((0, 0), r_val, th_lo, th_hi, width=r_val - r_inner,
                  fc=col, ec="none", zorder=2)
        ax.add_patch(w)

        th_mid = 0.5 * (th_lo + th_hi)
        th_rad = np.deg2rad(th_mid)
        lr = r_val + 0.068
        lx = lr * np.cos(th_rad)
        ly = lr * np.sin(th_rad)

        # Normalize angle to [0, 360) for upright radial label reading
        ang_norm = th_mid % 360.0
        if 90.0 < ang_norm < 270.0:
            rot = ang_norm + 180.0
            ha = "right"
        else:
            rot = ang_norm
            ha = "left"

        # Slightly darker text if wedge color is very bright yellow
        tcol = "#C89B00" if col.upper() in ("#F9D04B", "#F2C94C") else col
        ax.text(lx, ly, lbl, rotation=rot, rotation_mode="anchor",
                ha=ha, va="center", fontsize=6.4, fontweight="bold",
                color=tcol, linespacing=0.95)


def _draw_panel_c_schematic(fig):
    ax = fig.add_axes([0.135, 0.520, 0.365, 0.074])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    rect = Rectangle((0.008, 0.04), 0.984, 0.92, fill=False,
                     edgecolor="#6E6E6E", lw=1.05, linestyle=(0, (6, 4)))
    ax.add_patch(rect)

    # Left: abstract factor icon
    _draw_factor_icon(ax, 0.125, 0.64, s=0.88)
    ax.text(0.13, 0.24, "161 项输入\n指标因子", ha="center", va="center",
            fontsize=7.8, color="#1A1A1A", linespacing=1.15)

    ax.annotate("", xy=(0.32, 0.58), xytext=(0.23, 0.58),
                arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.28", color="#111111", lw=1.3))

    # Middle: abstract node cluster icons (no biological shapes)
    node_defs = [
        ("circle", 0.39, 0.65, 0.042, "#5E8CC2"),
        ("diamond", 0.46, 0.74, 0.046, "#D87BA1"),
        ("square", 0.52, 0.62, 0.045, "#74A85B"),
        ("circle", 0.43, 0.49, 0.036, "#A67BC4"),
        ("capsule", 0.50, 0.47, 0.048, "#6BB2BF"),
    ]
    pal_nodes = _resolve_colors([d[4] for d in node_defs], len(node_defs))
    for (kind, nx, ny, nr, _), col in zip(node_defs, pal_nodes):
        if kind == "circle":
            ax.add_patch(Circle((nx, ny), nr, fc=col, ec="#333333", lw=0.7))
        elif kind == "square":
            ax.add_patch(FancyBboxPatch((nx - nr, ny - nr * 0.65), nr * 2, nr * 1.3,
                                        boxstyle="round,pad=0.002,rounding_size=0.012",
                                        fc=col, ec="#333333", lw=0.7))
        elif kind == "diamond":
            pts = [[nx, ny + nr], [nx + nr * 0.9, ny], [nx, ny - nr], [nx - nr * 0.9, ny]]
            ax.add_patch(Polygon(pts, closed=True, fc=col, ec="#333333", lw=0.7))
        else:
            ax.add_patch(FancyBboxPatch((nx - nr, ny - nr * 0.45), nr * 2, nr * 0.9,
                                        boxstyle="round,pad=0.002,rounding_size=0.02",
                                        fc=col, ec="#333333", lw=0.7))
    ax.text(0.465, 0.23, "26 个独立单元\n单通道测试", ha="center", va="center",
            fontsize=7.8, color="#1A1A1A", linespacing=1.15)

    ax.annotate("", xy=(0.68, 0.58), xytext=(0.59, 0.58),
                arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.28", color="#111111", lw=1.3))

    # Right: S-curve response plot
    gx0, gy0, gw, gh = 0.71, 0.32, 0.22, 0.52
    ax.plot([gx0, gx0, gx0 + gw], [gy0 + gh, gy0, gy0], color="#111111", lw=1.35)
    t = np.linspace(0, 1, 80)
    sc = 1.0 / (1.0 + np.exp(-10 * (t - 0.52)))
    sc_col = _resolve_colors(["#D94330"], 1)[0]
    ax.plot(gx0 + t * gw, gy0 + 0.04 * gh + 0.88 * gh * sc, color=sc_col, lw=1.8)
    ax.text(0.82, 0.17, "响应曲线", ha="center", va="center", fontsize=7.8, color="#1A1A1A")


def _generate_panel_c_data(rng: np.random.Generator, row_heights: list[int]) -> np.ndarray:
    """161 x 26 heatmap: predominantly pale yellow (~0.88-0.98) with realistic
    dark/magenta/orange horizontal inhibition stripes matching the reference figure."""
    total_rows = sum(row_heights)
    n_cols = 26
    mat = rng.uniform(0.83, 0.99, size=(total_rows, n_cols))

    # Per-category baseline probability of strong inhibition rows
    stripe_density = [
        0.35, 0.25, 0.20, 0.30, 0.26, 0.34, 0.30, 0.45,  # 0..7
        0.48, 0.30, 0.22, 0.14, 0.22, 0.32, 0.30, 0.07,  # 8..15 (15 = core indicator, sparse!)
        0.18, 0.22, 0.38, 0.20, 0.42, 0.32, 0.20,        # 16..22
    ]

    r_idx = 0
    for cat_i, h in enumerate(row_heights):
        p = stripe_density[cat_i]
        for local_r in range(h):
            roll = rng.random()
            if roll < p * 0.55:
                # Strong broad inhibition row across many columns
                row_vals = rng.uniform(0.0, 0.52, size=n_cols)
                # Sparse resistant columns
                keep = rng.random(n_cols) < 0.22
                row_vals[keep] = rng.uniform(0.62, 0.95, size=keep.sum())
                # Some deeply suppressed cells near 0
                zero_mask = rng.random(n_cols) < 0.42
                row_vals[zero_mask] = rng.uniform(0.0, 0.12, size=zero_mask.sum())
                mat[r_idx] = row_vals
            elif roll < p:
                # Partial/moderate inhibition row
                mask = rng.random(n_cols) < 0.48
                mat[r_idx, mask] = rng.uniform(0.15, 0.72, size=mask.sum())
            else:
                # Mostly high response with a few sporadic orange dips
                dip = rng.random(n_cols) < 0.10
                mat[r_idx, dip] = rng.uniform(0.45, 0.78, size=dip.sum())
            # Slight column-specific sensitivity (col 1 & col 25 slightly more sensitive)
            if rng.random() < 0.16:
                mat[r_idx, 1] *= rng.uniform(0.0, 0.65)
            if rng.random() < 0.18:
                mat[r_idx, 25] *= rng.uniform(0.0, 0.72)
            r_idx += 1

    # Add a couple of iconic solid black rows inside strong-vibration cluster (cat 8) and multi-order (cat 13)
    cat_starts = np.cumsum([0] + row_heights)
    for ci, off in [(8, 4), (13, 3), (20, 2)]:
        rr = cat_starts[ci] + off
        mat[rr] = np.clip(rng.uniform(0.0, 0.12, size=n_cols), 0, 1)
        mat[rr, rng.random(n_cols) < 0.15] = rng.uniform(0.25, 0.55)

    return np.clip(mat, 0.0, 1.0)


def _draw_panel_c(fig, rng: np.random.Generator):
    _draw_panel_c_schematic(fig)

    categories = [
        ("主簇 II", 6), ("谐波簇", 5), ("副簇 IV", 3), ("基准簇", 9),
        ("高频簇", 8), ("双峰簇", 7), ("复合簇", 4), ("深谱簇", 5),
        ("强振簇", 10), ("边缘簇", 8), ("脉冲簇", 5), ("稳态簇", 8),
        ("桥接簇", 6), ("多阶簇", 7), ("其他组", 9), ("核心指标组", 22),
        ("低阶项", 4), ("辅助簇", 3), ("对称簇", 9), ("调节项", 6),
        ("缓冲簇", 7), ("周期簇", 6), ("基础项", 4),
    ]
    cat_names = [c[0] for c in categories]
    row_heights = [c[1] for c in categories]
    total_rows = sum(row_heights)

    mat = _generate_panel_c_data(rng, row_heights)
    cmap_c = _build_panel_c_cmap()

    ax = fig.add_axes([0.106, 0.012, 0.456, 0.422])
    ax.imshow(mat, aspect="auto", cmap=cmap_c, vmin=0, vmax=1, interpolation="nearest")

    # Horizontal category dividing lines
    cum = np.cumsum(row_heights)
    for y_sep in cum[:-1]:
        ax.axhline(y_sep - 0.5, color="#3A3A3A", lw=0.65)

    # Outer border
    for sp in ax.spines.values():
        sp.set_edgecolor("#444444")
        sp.set_linewidth(0.75)

    # Y category labels centered in each band
    starts = np.concatenate([[0], cum[:-1]])
    y_mids = starts + np.array(row_heights) * 0.5 - 0.5
    ax.set_yticks(y_mids)
    ax.set_yticklabels(cat_names, fontsize=6.7, color="#1A1A1A")
    ax.tick_params(axis="y", length=0, pad=4.0)

    # 26 column labels on top
    col_names = [
        "A-01", "A-01*", "A-02", "A-03", "A-04", "A-05",
        "B-01", "B-02", "B-03", "B-04", "B-05",
        "C-01", "C-02", "C-03", "C-04", "C-05", "C-06", "C-07", "C-08", "C-09", "C-10", "C-11",
        "D-01", "D-02", "D-03", "D-04",
    ]
    ax.xaxis.tick_top()
    ax.set_xticks(np.arange(26))
    ax.set_xticklabels(col_names, rotation=90, ha="center", va="bottom",
                       fontsize=6.3, color="#1A1A1A", style="italic")
    ax.tick_params(axis="x", length=2.2, width=0.6, pad=2.0)

    # Group bracket labels above rotated column ticks
    group_defs = [
        ("集群 A", 0, 5),
        ("集群 B", 6, 10),
        ("集群 C", 11, 21),
        ("集群 D", 22, 25),
    ]
    ax_b = fig.add_axes([0.106, 0.474, 0.456, 0.028])
    ax_b.set_xlim(-0.5, 25.5)
    ax_b.set_ylim(0, 1)
    ax_b.axis("off")
    for gname, c0, c1 in group_defs:
        xm = 0.5 * (c0 + c1)
        ax_b.plot([c0 - 0.35, c1 + 0.35], [0.22, 0.22], color="#222222", lw=0.95)
        ax_b.text(xm, 0.36, gname, ha="center", va="bottom", fontsize=7.6, color="#1A1A1A")

    # Colorbar for Panel C (100% pale yellow top, 0% black bottom)
    cax = fig.add_axes([0.594, 0.436, 0.017, 0.098])
    grad = np.linspace(1, 0, 256).reshape(256, 1)
    cax.imshow(grad, aspect="auto", cmap=cmap_c, vmin=0, vmax=1, origin="upper")
    cax.set_xticks([])
    cax.set_yticks([0, 255])
    cax.set_yticklabels(["100%", "0%"], fontsize=7.5, color="#1A1A1A")
    cax.yaxis.tick_right()
    cax.tick_params(axis="y", length=0, pad=2.5)
    for sp in cax.spines.values():
        sp.set_edgecolor("#444444")
        sp.set_linewidth(0.7)
    fig.text(0.625, 0.485, "响应幅度 (%)", rotation=-90, ha="left", va="center",
             fontsize=7.3, color="#1A1A1A")


def _draw_panel_d(fig):
    """Panel D: Subset rose chart with counts + histogram with translucent connecting wedge."""
    # Rose chart data clockwise from top
    d_items = [
        ("强振簇",   8, 0.96, "#99752B"),
        ("曲谱簇",   2, 0.54, "#436930"),
        ("深谱簇",   3, 0.65, "#646464"),
        ("高频簇",   4, 0.76, "#70AD46"),
        ("双峰簇",   2, 0.56, "#264478"),
        ("基准簇",   2, 0.56, "#689FDB"),
        ("谐波簇",   2, 0.56, "#8E9094"),
        ("带通簇",   2, 0.56, "#90ABD8"),
        ("脉冲簇",   3, 0.66, "#F1975B"),
        ("稳态簇",   1, 0.39, "#A9A9A9"),
        ("桥接簇",   1, 0.50, "#6EA5DB"),
        ("多阶簇群", 3, 0.68, "#8CC167"),
        ("对称簇",   7, 0.90, "#2670B8"),
        ("缓冲簇",   5, 0.78, "#82A0D4"),
        ("周期簇",   3, 0.66, "#F3B083"),
        ("其他组",   3, 0.68, "#D16328"),
    ]
    def_colors = [x[3] for x in d_items]
    colors = _resolve_colors(def_colors, len(def_colors))
    accent_orange = _resolve_colors(["#F49342"], 1)[0]
    rgb_acc = np.array(matplotlib.colors.to_rgb(accent_orange))
    shade_color = tuple(rgb_acc * 0.25 + np.array([1.0, 1.0, 1.0]) * 0.75)

    # Background translucent connecting wedge (behind rose labels & histogram)
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=0)
    ax_bg.set_xlim(0, 1)
    ax_bg.set_ylim(0, 1)
    ax_bg.axis("off")

    # Polygon connecting histogram x>=2 range [0.660..0.945] up into the D rose
    fan_pts = [
        (0.660, 0.118),
        (0.942, 0.118),
        (0.928, 0.382),
        (0.710, 0.382),
    ]
    ax_bg.add_patch(Polygon(fan_pts, closed=True, fc=shade_color, ec="none", alpha=0.52, zorder=0))

    # Histogram axis
    ax_h = fig.add_axes([0.642, 0.115, 0.305, 0.195], zorder=2)
    ax_h.set_facecolor("none")

    counts = np.array([
        82, 21,  # x = 0, 1 (black)
        10, 6, 4, 5, 3, 2, 5, 2, 2, 1, 3, 3, 1, 2, 3, 3, 1, 2, 1, 1, 0, 2, 2, 0, 1, 1
    ])
    xs = np.arange(len(counts))
    bar_colors = ["#0B0B0B", "#0B0B0B"] + [accent_orange] * (len(counts) - 2)
    ax_h.bar(xs, counts, width=0.88, color=bar_colors, edgecolor="none", zorder=3)

    ax_h.set_xlim(-0.8, 28.0)
    ax_h.set_ylim(0, 100)
    ax_h.set_xticks([0, 6, 12, 18, 24])
    ax_h.set_yticks([0, 20, 40, 60, 80, 100])
    ax_h.set_xlabel("受抑单元数\n(响应度 < 50%)", fontsize=8.0, color="#1A1A1A", labelpad=4)
    ax_h.set_ylabel("指标数量", fontsize=8.0, color="#1A1A1A", labelpad=4)
    ax_h.tick_params(axis="both", labelsize=7.5, color="#222222", length=3.0)
    ax_h.spines["top"].set_visible(False)
    ax_h.spines["right"].set_visible(False)
    ax_h.spines["left"].set_color("#222222")
    ax_h.spines["bottom"].set_color("#222222")
    ax_h.spines["left"].set_linewidth(0.85)
    ax_h.spines["bottom"].set_linewidth(0.85)

    # Panel D Rose chart (above histogram)
    ax_r = fig.add_axes([0.635, 0.312, 0.352, 0.278], zorder=3)
    ax_r.set_xlim(-1.32, 1.32)
    ax_r.set_ylim(-1.32, 1.32)
    ax_r.set_aspect("equal")
    ax_r.axis("off")

    n = len(d_items)
    # Use wider angular widths for larger counts, matching reference visual weighting
    weights = np.array([max(1.55, item[1] ** 0.56) for item in d_items])
    d_thetas = 360.0 * weights / weights.sum()
    gap = 2.8
    r_inner = 0.11
    cur_ang = 85.0

    for (lbl, cnt, r_val, _), dth, col in zip(d_items, d_thetas, colors):
        th_hi = cur_ang - gap * 0.5
        th_lo = cur_ang - dth + gap * 0.5
        cur_ang -= dth

        ax_r.add_patch(Wedge((0, 0), r_val, th_lo, th_hi, width=r_val - r_inner,
                             fc=col, ec="none", zorder=2))

        th_mid = 0.5 * (th_lo + th_hi)
        th_rad = np.deg2rad(th_mid)

        # Integer count inside wedge
        cr = r_inner + (r_val - r_inner) * 0.58
        ax_r.text(cr * np.cos(th_rad), cr * np.sin(th_rad), str(cnt),
                  ha="center", va="center", fontsize=6.6, color="#1A1A1A",
                  fontweight="normal", zorder=4)

        # Radial label outside wedge
        lr = r_val + 0.068
        lx = lr * np.cos(th_rad)
        ly = lr * np.sin(th_rad)
        ang_norm = th_mid % 360.0
        if 90.0 < ang_norm < 270.0:
            rot = ang_norm + 180.0
            ha = "right"
        else:
            rot = ang_norm
            ha = "left"
        ax_r.text(lx, ly, lbl, rotation=rot, rotation_mode="anchor",
                  ha=ha, va="center", fontsize=6.6, fontweight="bold", color=col)


def build_figure() -> plt.Figure:
    rng = np.random.default_rng(572)
    fig = plt.figure(figsize=(10.2, 11.96), facecolor="#FFFFFF")

    _draw_panel_a(fig, rng)
    _draw_panel_b(fig)
    _draw_panel_c(fig, rng)
    _draw_panel_d(fig)

    # Panel letters (bold sans-serif matching Cell style)
    panel_marks = [
        ("A", 0.012, 0.986),
        ("B", 0.652, 0.986),
        ("C", 0.012, 0.598),
        ("D", 0.652, 0.598),
    ]
    for letter, px, py in panel_marks:
        fig.text(px, py, letter, ha="left", va="top",
                 fontsize=13.5, fontweight="bold", color="#111111")

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00572.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
