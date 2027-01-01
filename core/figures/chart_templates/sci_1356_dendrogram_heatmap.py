import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, Polygon, Rectangle
import numpy as np
from scipy.stats import gaussian_kde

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


def _load_theme():
    is_recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact reference-inspired palette (swatches: #E87481, #3578AD, #9D9D9E, #515559, etc.)
    default = {
        "gray": "#9EA0A3",
        "gray_dark": "#6E7074",
        "gray_light": "#E6E6E6",
        "teal": "#5B9E9A",
        "navy": "#265E9B",
        "rose": "#DE8F94",
        "crimson": "#E0526D",
        "green": "#328C4D",
        "brown": "#B58954",
        "orange": "#E65C2E",
        "silver": "#B5B7BA",
        "total": "#88725D",
        "band1": "#ECECEC",
        "band2": "#DFE9E6",
        "band3": "#DBDEF1",
        "band4": "#F3E1E3",
        "hm_cmap": LinearSegmentedColormap.from_list(
            "ref_rose", ["#FFFFFF", "#FADDE0", "#F09CA5", "#E25A6A", "#CC2F44"]
        ),
        "recolor": False,
    }

    if not is_recolor and not cmap_env:
        return default

    pal = list(get_palette("auto")) if is_recolor else []
    while len(pal) < 8:
        pal.extend(pal or ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4", "#91D1C2", "#DC0000"])

    def _tint(hex_c, alpha=0.18):
        r, g, b, _ = to_rgba(hex_c)
        return (1 - alpha + alpha * r, 1 - alpha + alpha * g, 1 - alpha + alpha * b, 1.0)

    if cmap_env:
        hm_cmap = plt.get_cmap(cmap_env)
    else:
        hm_cmap = LinearSegmentedColormap.from_list("pal_hm", ["#FFFFFF", _tint(pal[0], 0.35), pal[0], pal[3]])

    return {
        "gray": pal[5],
        "gray_dark": pal[3],
        "gray_light": _tint(pal[5], 0.25),
        "teal": pal[1],
        "navy": pal[3],
        "rose": pal[4],
        "crimson": pal[0],
        "green": pal[2],
        "brown": pal[6],
        "orange": pal[0],
        "silver": pal[5],
        "total": pal[7],
        "band1": _tint(pal[5], 0.22),
        "band2": _tint(pal[2], 0.22),
        "band3": _tint(pal[3], 0.20),
        "band4": _tint(pal[0], 0.20),
        "hm_cmap": hm_cmap,
        "recolor": True,
    }


def _draw_test_module_icon(ax, cx=0.5, cy=0.58, scale=1.0, body_color="#D0D1D3"):
    """Minimalist geometric test-chamber / benchmark unit silhouette (domain-desensitized)."""
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    # Shadow base
    ax.add_patch(Ellipse((cx, cy - 0.19 * scale), 0.56 * scale, 0.08 * scale,
                         facecolor="#E5E6E8", edgecolor="none", zorder=0))
    # Outer housing (rounded capsule)
    body = Ellipse((cx - 0.04 * scale, cy), 0.54 * scale, 0.38 * scale,
                   facecolor=body_color, edgecolor="#1F1F1F", linewidth=1.25, zorder=2)
    ax.add_patch(body)
    # Front sensor dome
    dome = Ellipse((cx + 0.21 * scale, cy - 0.02 * scale), 0.20 * scale, 0.22 * scale,
                   facecolor="#EAEBEC", edgecolor="#1F1F1F", linewidth=1.15, zorder=3)
    ax.add_patch(dome)
    # Top antenna / probe tabs
    ax.add_patch(Circle((cx + 0.12 * scale, cy + 0.16 * scale), 0.055 * scale,
                        facecolor="#C8C9CC", edgecolor="#1F1F1F", linewidth=1.0, zorder=1))
    ax.add_patch(Circle((cx + 0.20 * scale, cy + 0.14 * scale), 0.048 * scale,
                        facecolor="#DFE0E2", edgecolor="#1F1F1F", linewidth=1.0, zorder=4))
    # Lens / port indicator
    ax.add_patch(Circle((cx + 0.25 * scale, cy + 0.01 * scale), 0.025 * scale,
                        facecolor="#1F1F1F", edgecolor="none", zorder=5))
    ax.add_patch(Circle((cx + 0.30 * scale, cy - 0.04 * scale), 0.022 * scale,
                        facecolor="#5C6066", edgecolor="#1F1F1F", linewidth=0.7, zorder=5))
    # Subtle rear lead wire
    t = np.linspace(0, 1, 40)
    wx = (cx - 0.31 * scale) - 0.18 * scale * t
    wy = (cy - 0.08 * scale) + 0.09 * scale * np.sin(t * np.pi * 1.4)
    ax.plot(wx, wy, color="#2D2D2D", lw=1.15, solid_capstyle="round", zorder=1)
    # Side meter ticks on housing
    for dx in (-0.16, -0.08, 0.0):
        ax.plot([cx + dx * scale, cx + dx * scale], [cy - 0.04 * scale, cy + 0.06 * scale],
                color="#4B4D50", lw=0.9, zorder=3)
    ax.text(cx, 0.12, "基准工况", ha="center", va="center", fontsize=8.0,
            fontweight="bold", color="#222222")


def _peak_trace(x, mu, sigma, height=1.0, tail=0.0):
    base = np.exp(-0.5 * ((x - mu) / sigma) ** 2)
    skew = np.where(x > mu, np.exp(-(x - mu) / (sigma * 2.3)) * tail, 0.0)
    y = (base + skew)
    y = y / y.max() * height
    return y


def _build_panel_a(fig, th):
    fig.text(0.014, 0.985, "A", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")

    fig.text(0.018, 0.962, "输入信号:", fontsize=8.4, fontweight="bold", color=th["gray"], va="center")
    fig.text(0.018, 0.896, "输出信号:", fontsize=8.4, fontweight="bold", color=th["teal"], va="center")

    cols = [
        {
            "x0": 0.094, "w": 0.122, "xlim": (5.60, 7.25), "xticks": [6, 7],
            "top_mu": 6.82, "top_s": 0.032, "bot_mu": 6.66, "bot_s": 0.030,
            "top_lbl": "通道 S1-$\\alpha$\n(特征值: 373.27)",
            "bot_lbl": "通道 P1-$\\alpha$\n(特征值: 371.26)",
            "cap": "模组 C-15897\n标准单元",
            "show_rt": True,
        },
        {
            "x0": 0.278, "w": 0.122, "xlim": (6.35, 7.90), "xticks": [6.5, 7.5],
            "top_mu": 7.72, "top_s": 0.030, "bot_mu": 6.95, "bot_s": 0.032,
            "top_lbl": "通道 S2-$\\beta$\n(特征值: 373.27)",
            "bot_lbl": "通道 P2-$\\beta$\n(特征值: 371.26)",
            "cap": "模组 P-D13\n扩展单元",
            "show_rt": False,
        },
        {
            "x0": 0.464, "w": 0.122, "xlim": (4.72, 6.45), "xticks": [5, 6],
            "top_mu": 5.38, "top_s": 0.028, "bot_mu": 6.32, "bot_s": 0.030,
            "top_lbl": "通道 S3-$\\gamma$\n(特征值: 387.25)",
            "bot_lbl": "通道 P3-$\\gamma$\n(特征值: 369.24)",
            "cap": "模组 E-70\n配置 $\\gamma$ 型算子",
            "show_rt": False,
        },
    ]

    for c in cols:
        x = np.linspace(c["xlim"][0], c["xlim"][1], 360)
        # Top trace (Input)
        ax_t = fig.add_axes([c["x0"], 0.903, c["w"], 0.043])
        y_t = _peak_trace(x, c["top_mu"], c["top_s"], 0.92, tail=0.14) + 0.02
        ax_t.plot(x, y_t, color=th["gray"], lw=1.35)
        ax_t.set_xlim(c["xlim"])
        ax_t.set_ylim(0, 1.12)
        ax_t.axis("off")
        fig.text(c["x0"] - 0.012, 0.939, c["top_lbl"], fontsize=6.6, fontweight="bold",
                 color="#1B1B1B", ha="left", va="center", linespacing=1.20)

        # Bottom trace (Output)
        ax_b = fig.add_axes([c["x0"], 0.846, c["w"], 0.043])
        y_b = _peak_trace(x, c["bot_mu"], c["bot_s"], 0.92, tail=0.10) + 0.02
        ax_b.plot(x, y_b, color=th["teal"], lw=1.35)
        ax_b.set_xlim(c["xlim"])
        ax_b.set_ylim(0, 1.12)
        for sp in ("top", "right", "left"):
            ax_b.spines[sp].set_visible(False)
        ax_b.spines["bottom"].set_linewidth(1.0)
        ax_b.spines["bottom"].set_color("#222222")
        ax_b.set_yticks([])
        ax_b.set_xticks(c["xticks"])
        ax_b.set_xticklabels([str(t) for t in c["xticks"]], fontsize=7.4, fontweight="bold")
        ax_b.tick_params(axis="x", length=3, width=1.0, pad=2)
        fig.text(c["x0"] - 0.012, 0.881, c["bot_lbl"], fontsize=6.6, fontweight="bold",
                 color="#1B1B1B", ha="left", va="center", linespacing=1.20)

        if c["show_rt"]:
            fig.text(c["x0"] - 0.012, 0.840, "时刻: min", fontsize=7.5, fontweight="bold",
                     color="#1B1B1B", ha="right", va="top")
            fig.text(c["x0"] - 0.012, 0.818, "单元:", fontsize=7.6, fontweight="bold",
                     color="#1B1B1B", ha="right", va="top")

        fig.text(c["x0"] + c["w"] * 0.45, 0.819, c["cap"], fontsize=7.6, fontweight="bold",
                 color="#1B1B1B", ha="center", va="top", linespacing=1.28)


def _build_panel_c(fig, th, rng):
    fig.text(0.618, 0.985, "C", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")

    ax_ico = fig.add_axes([0.625, 0.922, 0.088, 0.062])
    _draw_test_module_icon(ax_ico, body_color="#D0D1D3")

    # Timeline
    ax_tl = fig.add_axes([0.718, 0.920, 0.268, 0.066])
    ax_tl.set_xlim(-1.8, 21.8)
    ax_tl.set_ylim(-1.15, 1.35)
    ax_tl.axis("off")
    ax_tl.annotate("", xy=(20.3, 0.25), xytext=(0, 0.25),
                   arrowprops=dict(arrowstyle="->", lw=1.2, color="#1B1B1B"))
    ax_tl.text(20.6, 0.25, "周期", fontsize=7.8, fontweight="bold", va="center", ha="left")
    for xv, lbl in [(0, "0"), (10, "10"), (17, "17")]:
        ax_tl.plot([xv, xv], [0.16, 0.34], color="#1B1B1B", lw=1.0)
        ax_tl.text(xv, -0.02, lbl, fontsize=7.0, fontweight="bold", ha="center", va="top")
    ax_tl.annotate("参数注入", xy=(0, 0.36), xytext=(0, 0.98),
                   ha="center", va="bottom", fontsize=6.8, fontweight="bold",
                   arrowprops=dict(arrowstyle="->", lw=0.85, color="#1B1B1B"))
    ax_tl.annotate("状态采样", xy=(17, 0.36), xytext=(17, 0.98),
                   ha="center", va="bottom", fontsize=6.8, fontweight="bold",
                   arrowprops=dict(arrowstyle="->", lw=0.85, color="#1B1B1B"))
    ax_tl.add_patch(Rectangle((0, -0.46), 10.0, 0.16, facecolor=th["gray"], alpha=0.55, edgecolor="none"))
    ax_tl.add_patch(Rectangle((10.0, -0.46), 7.0, 0.16, facecolor=th["teal"], alpha=0.72, edgecolor="none"))
    ax_tl.text(3.8, -0.62, "常规配置", fontsize=6.4, fontweight="bold", color=th["gray_dark"], ha="center", va="top")
    ax_tl.text(9.0, -0.62, "或", fontsize=6.3, fontweight="bold", color="#222222", ha="center", va="top")
    ax_tl.text(15.4, -0.62, "强化 +0.3% S1", fontsize=6.4, fontweight="bold", color=th["teal"], ha="center", va="top")

    # Two bar+dot subplots
    specs = [
        {"rect": [0.735, 0.831, 0.088, 0.083], "ylabel": "出端响应\n(对数)", "vals_hi": [5.95, 5.88, 6.02, 5.91, 5.98], "brk": 6.8},
        {"rect": [0.892, 0.831, 0.088, 0.083], "ylabel": "主路响应\n(对数)", "vals_hi": [4.62, 4.88, 4.71, 4.95, 4.55], "brk": 6.8},
    ]
    for sp in specs:
        ax = fig.add_axes(sp["rect"])
        hi = np.array(sp["vals_hi"])
        lo = np.zeros(5)
        ax.bar([0, 1], [0.02, hi.mean()], width=0.66, facecolor="#FFFFFF",
               edgecolor="#1B1B1B", linewidth=1.05, zorder=2)
        ax.errorbar([1], [hi.mean()], yerr=[hi.std(ddof=1) / np.sqrt(len(hi))],
                    fmt="none", ecolor="#1B1B1B", elinewidth=1.0, capsize=3.2, zorder=3)
        jx0 = rng.uniform(-0.18, 0.18, size=5)
        jx1 = rng.uniform(-0.18, 0.18, size=5)
        ax.scatter(jx0, lo + 0.05, s=26, facecolor=th["gray"], edgecolor="#1B1B1B", linewidth=0.75, zorder=4)
        ax.scatter(1 + jx1, hi, s=26, facecolor=th["teal"], edgecolor="#1B1B1B", linewidth=0.75, zorder=4)
        ax.plot([0, 1], [sp["brk"], sp["brk"]], color="#1B1B1B", lw=0.95)
        ax.text(0.5, sp["brk"] + 0.12, "***", ha="center", va="bottom", fontsize=9.5, fontweight="bold")
        ax.set_ylim(-0.15, 8.1)
        ax.set_yticks([0, 2, 4, 6, 8])
        ax.set_yticklabels(["0", "2", "4", "6", "8"], fontsize=6.8, fontweight="bold")
        ax.set_xlim(-0.55, 1.55)
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["常规", "强化"], fontsize=7.6, fontweight="bold", rotation=28,
                           ha="right", rotation_mode="anchor")
        for tick, col in zip(ax.get_xticklabels(), [th["gray_dark"], th["teal"]]):
            tick.set_color(col)
        ax.set_ylabel(sp["ylabel"], fontsize=7.0, fontweight="bold", labelpad=3, linespacing=1.12)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(1.0)
        ax.spines["bottom"].set_linewidth(1.0)
        ax.tick_params(length=2.8, width=0.9, pad=2)


def _draw_subtree(ax, leaves_x, y_top, y_base, color, rng, depth=0):
    """Recursively draw crisp rectangular phylogenetic-style dendrogram branches."""
    n = len(leaves_x)
    if n == 1:
        ax.plot([leaves_x[0], leaves_x[0]], [y_top, y_base], color=color, lw=1.15, solid_capstyle="butt")
        return leaves_x[0]
    if n == 2:
        x1, x2 = leaves_x[0], leaves_x[1]
        ax.plot([x1, x1, x2, x2], [y_base, y_top, y_top, y_base], color=color, lw=1.15)
        return 0.5 * (x1 + x2)
    split = int(np.clip(round(n * rng.uniform(0.32, 0.68)), 1, n - 1))
    h1 = y_base + (y_top - y_base) * rng.uniform(0.35, 0.85)
    h2 = y_base + (y_top - y_base) * rng.uniform(0.35, 0.85)
    # Keep deeper nodes nicely tiered
    if depth == 0:
        h1 = max(h1, y_base + (y_top - y_base) * 0.55)
        h2 = max(h2, y_base + (y_top - y_base) * 0.50)
    cx1 = _draw_subtree(ax, leaves_x[:split], h1, y_base, color, rng, depth + 1)
    cx2 = _draw_subtree(ax, leaves_x[split:], h2, y_base, color, rng, depth + 1)
    ax.plot([cx1, cx1, cx2, cx2], [h1, y_top, y_top, h2], color=color, lw=1.15)
    return 0.5 * (cx1 + cx2)


def _build_panel_b(fig, th, rng):
    fig.text(0.014, 0.793, "B", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")

    clades = [
        ("簇群 A", 21, th["teal"], 0.76),
        ("簇群 B", 4, th["silver"], 0.34),
        ("簇群 C", 3, th["navy"], 0.30),
        ("簇群 D", 4, th["brown"], 0.34),
        ("簇群 E", 5, th["orange"], 0.54),
        ("簇群 F", 21, th["rose"], 0.66),
        ("簇群 G", 2, th["green"], 0.16),
    ]
    total_n = sum(c[1] for c in clades)
    xs = np.linspace(0.6, total_n - 0.6, total_n)

    ax = fig.add_axes([0.025, 0.680, 0.960, 0.105])
    ax.set_xlim(-0.3, total_n + 0.3)
    ax.set_ylim(0.0, 1.03)
    ax.axis("off")

    idx = 0
    roots = []
    for name, count, col, height in clades:
        cx = _draw_subtree(ax, xs[idx:idx + count], height, 0.02, col, rng)
        roots.append((cx, height, col, name))
        idx += count

    # Connect colored clades with black backbone (matching original asymmetric topology)
    def join(x1, y1, x2, y2, ytop):
        ax.plot([x1, x1, x2, x2], [y1, ytop, ytop, y2], color="#111111", lw=1.2)
        return 0.5 * (x1 + x2), ytop

    # Clade B + C
    x_bc, y_bc = join(roots[1][0], roots[1][1], roots[2][0], roots[2][1], 0.44)
    # Clade A + (B, C)
    x_abc, y_abc = join(roots[0][0], roots[0][1], x_bc, y_bc, 0.90)
    # Clade D + E
    x_de, y_de = join(roots[3][0], roots[3][1], roots[4][0], roots[4][1], 0.72)
    # Clade F + G
    x_fg, y_fg = join(roots[5][0], roots[5][1], roots[6][0], roots[6][1], 0.76)
    # (D,E) + (F,G)
    x_defg, y_defg = join(x_de, y_de, x_fg, y_fg, 0.86)
    # Master root
    join(x_abc, y_abc, x_defg, y_defg, 0.98)

    # 4-row bubble/dot matrix below leaves (i, ii, iii, iv)
    ax_m = fig.add_axes([0.025, 0.635, 0.960, 0.045])
    ax_m.set_xlim(-0.3, total_n + 0.3)
    ax_m.set_ylim(-0.6, 3.6)
    ax_m.axis("off")

    for r_i, lbl in enumerate(["iv", "iii", "ii", "i"]):
        fig.text(0.017, 0.635 + (r_i + 0.5) / 4.0 * 0.045, lbl,
                 fontsize=7.3, fontweight="bold", ha="center", va="center", color="#222222")
        # Baseline tiny dots across all leaves
        ax_m.scatter(xs, np.full(total_n, r_i), s=3.2, facecolor="#5C5F63", edgecolor="none", alpha=0.65, zorder=2)

    # Highlighted bubbles mirroring original sparse pattern
    bubbles = [
        # (leaf_idx, row_0to3_bottom_to_top, size)
        (0, 2, 26), (1, 2, 18), (5, 2, 42), (7, 2, 28), (9, 2, 52), (10, 2, 34),
        (12, 2, 44), (13, 2, 22), (16, 2, 16), (19, 2, 24), (20, 2, 40), (22, 2, 68),
        (24, 2, 22), (25, 2, 18),
        (12, 1, 28), (20, 1, 22), (22, 1, 30),
        (2, 0, 18), (6, 0, 32), (18, 0, 24), (24, 0, 56), (26, 0, 48), (27, 0, 18),
        (33, 3, 26), (36, 3, 22), (48, 3, 20), (54, 3, 24),
        (52, 2, 26), (42, 0, 22),
    ]
    for li, ri, sz in bubbles:
        if li < total_n:
            ax_m.scatter([xs[li]], [ri], s=sz, facecolor=th["teal"], alpha=0.88,
                         edgecolor="#2D4A48", linewidth=0.45, zorder=3)

    # Legend bar below matrix
    leg_ax = fig.add_axes([0.025, 0.610, 0.960, 0.022])
    leg_ax.set_xlim(0, 1)
    leg_ax.set_ylim(0, 1)
    leg_ax.axis("off")
    leg_ax.scatter([0.012], [0.5], s=58, facecolor=th["teal"], edgecolor="#2D4A48", linewidth=0.5)
    leg_ax.text(0.028, 0.5, "100%", fontsize=7.6, fontweight="bold", va="center", ha="left", color="#1B1B1B")

    lx_positions = np.linspace(0.115, 0.875, len(clades))
    for lx, (name, _, col, _) in zip(lx_positions, clades):
        leg_ax.plot([lx, lx + 0.016], [0.5, 0.5], color=col, lw=2.0)
        leg_ax.text(lx + 0.022, 0.5, name, fontsize=7.6, fontweight="bold", va="center", ha="left", color="#1B1B1B")


def _build_panel_d(fig, th):
    fig.text(0.014, 0.596, "D", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")

    rows = [
        "节点 B-319",
        "节点 P-D13",
        "节点 P-D26 (编号 24821)",
        "节点 P-D25 (编号 24845)",
        "节点 P-203 (编号 24904)",
        "节点 B-V8482",
        "节点 B-X1B",
        "节点 P-G19448",
        "节点 P-J18315",
        "节点 P-M43184",
    ]
    cols = ["指标 M1", "指标 M2", "指标 M3"]
    data = np.array([
        [33.5, 5.2, 46.8],
        [27.2, 3.8, 30.5],
        [31.8, 2.5, 6.2],
        [28.4, 2.1, 4.9],
        [33.0, 2.4, 5.4],
        [0.8, 0.2, 0.3],
        [0.4, 0.1, 0.2],
        [0.5, 0.2, 0.1],
        [0.2, 0.1, 0.2],
        [0.3, 0.1, 0.1],
    ])

    ax = fig.add_axes([0.264, 0.432, 0.098, 0.145])
    im = ax.imshow(data, cmap=th["hm_cmap"], vmin=0, vmax=48, aspect="auto", interpolation="nearest")
    ax.set_yticks(np.arange(len(rows)))
    ax.set_yticklabels(rows, fontsize=7.1, fontweight="bold", color="#1B1B1B")
    # Highlight row 2 in green (mirrors Parabacteroides sp. D13)
    ax.get_yticklabels()[1].set_color(th["green"])
    ax.set_xticks(np.arange(len(cols)))
    ax.set_xticklabels(cols, fontsize=6.6, fontweight="bold", rotation=46, ha="right", rotation_mode="anchor")
    ax.tick_params(length=0, pad=4)

    # Subtle internal cell grid
    ax.set_xticks(np.arange(-0.5, 3, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, 10, 1), minor=True)
    ax.grid(which="minor", color="#EEEEEE", linestyle="-", linewidth=0.55)
    ax.tick_params(which="minor", bottom=False, left=False)
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#111111")
        sp.set_linewidth(1.15)

    cax = fig.add_axes([0.370, 0.432, 0.011, 0.145])
    cb = fig.colorbar(im, cax=cax, ticks=[0, 20, 40])
    cb.ax.tick_params(labelsize=7.0, length=2.5, width=0.8, pad=2)
    for t in cb.ax.get_yticklabels():
        t.set_fontweight("bold")
    cb.outline.set_linewidth(0.95)
    cb.outline.set_edgecolor("#111111")
    fig.text(0.375, 0.583, "%", fontsize=8.0, fontweight="bold", ha="center", va="bottom", color="#111111")


def _build_panel_e(fig, th, rng):
    fig.text(0.422, 0.596, "E", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")

    ax_ico = fig.add_axes([0.430, 0.542, 0.086, 0.056])
    _draw_test_module_icon(ax_ico, body_color="#D0D1D3")

    # Timeline
    ax_tl = fig.add_axes([0.528, 0.541, 0.305, 0.059])
    ax_tl.set_xlim(-9.2, 21.8)
    ax_tl.set_ylim(-1.15, 1.35)
    ax_tl.axis("off")
    ax_tl.annotate("", xy=(20.2, 0.25), xytext=(-7.5, 0.25),
                   arrowprops=dict(arrowstyle="->", lw=1.2, color="#1B1B1B"))
    ax_tl.text(20.5, 0.25, "周期", fontsize=7.8, fontweight="bold", va="center", ha="left")
    for xv, lbl in [(-7, "-7"), (0, "0"), (10, "10"), (17, "17")]:
        ax_tl.plot([xv, xv], [0.16, 0.34], color="#1B1B1B", lw=1.0)
        ax_tl.text(xv, -0.02, lbl, fontsize=7.0, fontweight="bold", ha="center", va="top")
    for xv, txt in [(-7, "采样"), (0, "参数注入"), (17, "采样")]:
        ax_tl.annotate(txt, xy=(xv, 0.36), xytext=(xv, 0.96),
                       ha="center", va="bottom", fontsize=6.7, fontweight="bold",
                       arrowprops=dict(arrowstyle="->", lw=0.85, color="#1B1B1B"))
    ax_tl.add_patch(Rectangle((-7, -0.46), 7.0, 0.16, facecolor=th["gray"], alpha=0.55, edgecolor="none"))
    ax_tl.add_patch(Rectangle((0, -0.46), 17.0, 0.16, facecolor=th["teal"], alpha=0.72, edgecolor="none"))
    ax_tl.text(-3.5, -0.62, "常规配置", fontsize=6.6, fontweight="bold", color=th["gray_dark"], ha="center", va="top")
    ax_tl.text(8.8, -0.62, "强化配置 +0.1% 各组输入", fontsize=6.5, fontweight="bold", color=th["teal"], ha="center", va="top")

    bar_colors = [th["gray"], th["teal"], th["navy"]]
    lbls = ["M1", "M2", "M3", "M1", "M2", "M3"]

    sub_specs = [
        {
            "rect": [0.515, 0.445, 0.195, 0.080],
            "tag": "i).",
            "ylabel": "出端响应强度",
            "ylim": (-12000, 830000),
            "yticks": [0, 200000, 400000, 600000, 800000],
            "ytick_lbls": ["0", "20万", "40万", "60万", "80万"],
            "pts": [
                np.zeros(5), np.zeros(5), np.zeros(5),
                np.array([295000, 355000, 405000, 455000, 465000]),
                np.zeros(5),
                np.array([465000, 505000, 520000, 540000, 660000]),
            ],
            "brk_y": 715000, "stars": "**",
        },
        {
            "rect": [0.790, 0.445, 0.195, 0.080],
            "tag": "ii).",
            "ylabel": "主路响应强度",
            "ylim": (-1200, 83000),
            "yticks": [0, 20000, 40000, 60000, 80000],
            "ytick_lbls": ["0", "2万", "4万", "6万", "8万"],
            "pts": [
                np.zeros(5), np.zeros(5), np.zeros(5),
                np.array([17500, 20800, 23500, 29500, 31500]),
                np.zeros(5),
                np.array([42000, 49000, 54000, 61000, 68000]),
            ],
            "brk_y": 71500, "stars": "***",
        },
    ]

    for sp in sub_specs:
        ax = fig.add_axes(sp["rect"])
        means = [p.mean() for p in sp["pts"]]
        sems = [p.std(ddof=1) / np.sqrt(len(p)) if p.std() > 0 else 0 for p in sp["pts"]]
        x_pos = np.arange(6)
        ax.bar(x_pos, means, width=0.62, facecolor="#FFFFFF", edgecolor="#1B1B1B", linewidth=1.05, zorder=2)
        for i, (p, s) in enumerate(zip(sp["pts"], sems)):
            if s > 0:
                ax.errorbar([i], [means[i]], yerr=[s], fmt="none", ecolor="#1B1B1B",
                            elinewidth=1.0, capsize=3.0, zorder=3)
            jx = rng.uniform(-0.18, 0.18, size=len(p))
            ax.scatter(i + jx, p, s=24, facecolor=bar_colors[i % 3], edgecolor="#1B1B1B",
                       linewidth=0.72, zorder=4)

        ax.plot([3, 5], [sp["brk_y"], sp["brk_y"]], color="#1B1B1B", lw=0.95)
        ax.text(4, sp["brk_y"] + sp["ylim"][1] * 0.015, sp["stars"],
                ha="center", va="bottom", fontsize=9.2, fontweight="bold")
        ax.set_ylim(sp["ylim"])
        ax.set_yticks(sp["yticks"])
        ax.set_yticklabels(sp["ytick_lbls"], fontsize=6.6, fontweight="bold")
        ax.set_xlim(-0.55, 5.55)
        ax.set_xticks(x_pos)
        ax.set_xticklabels(lbls, fontsize=7.0, fontweight="bold", rotation=32, ha="right", rotation_mode="anchor")
        for i, tick in enumerate(ax.get_xticklabels()):
            tick.set_color(bar_colors[i % 3])
        ax.set_ylabel(sp["ylabel"], fontsize=7.0, fontweight="bold", labelpad=3)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(1.0)
        ax.spines["bottom"].set_linewidth(1.0)
        ax.tick_params(length=2.8, width=0.9, pad=2)

        fig.text(sp["rect"][0] - 0.058, sp["rect"][1] + sp["rect"][3] - 0.002, sp["tag"],
                 fontsize=8.2, fontweight="bold", color="#1B1B1B", va="bottom", ha="left")
        # Group sub-labels cleanly centered below the first 3 and last 3 bars
        x_mid1 = sp["rect"][0] + sp["rect"][2] * (1.5 / 6.0)
        x_mid2 = sp["rect"][0] + sp["rect"][2] * (4.5 / 6.0)
        fig.text(x_mid1, 0.415, "配置前", fontsize=6.8, fontweight="bold", color="#222222", ha="center")
        fig.text(x_mid2, 0.415, "配置后", fontsize=6.8, fontweight="bold", color="#222222", ha="center")


def _build_panel_f(fig, th, rng):
    fig.text(0.014, 0.398, "F", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")

    items = [
        ("033", 8, "r"), ("096", 9, "r"), ("124", 11, "r"), ("194", 8, "r"),
        ("009", 20, "r"), ("132", 30, "r"), ("043-1", 31, "r"), ("B-1", 29, "b"),
        ("125", 16, "r"), ("160", 16, "r"), ("148", 30, "r"), ("B-2", 32, "b"),
        ("032", 76, "r"), ("G-1", 40, "g"), ("165", 55, "r"), ("B-3", 70, "b"),
        ("043-2", 70, "r"), ("B-4", 63, "b"), ("102", 49, "r"), ("B-5", 68, "b"),
        ("B-6", 11, "b"), ("B-7", 94, "b"), ("B-8", 83, "b"), ("B-9", 93, "b"),
        ("B-10", 88, "b"),
    ]
    cmap_cls = {"r": th["crimson"], "b": th["navy"], "g": th["green"]}
    n = len(items)
    x = np.arange(n)

    # Top bar chart: Prevalence (%)
    ax_bar = fig.add_axes([0.088, 0.328, 0.770, 0.052])
    heights = [it[1] for it in items]
    cols = [cmap_cls[it[2]] for it in items]
    ax_bar.bar(x, heights, width=0.72, color=cols, edgecolor="none", zorder=2)
    ax_bar.set_xlim(-0.6, n - 0.4)
    ax_bar.set_ylim(0, 105)
    ax_bar.set_yticks([0, 50, 100])
    ax_bar.set_yticklabels(["0", "50", "100"], fontsize=7.0, fontweight="bold")
    ax_bar.set_xticks([])
    ax_bar.set_ylabel("覆盖率\n(%)", fontsize=7.4, fontweight="bold", labelpad=5, linespacing=1.12)
    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    ax_bar.spines["left"].set_linewidth(1.0)
    ax_bar.spines["bottom"].set_linewidth(0.9)
    ax_bar.tick_params(axis="y", length=2.8, width=0.9, pad=2)

    # Bottom ridgeline / vertical density profiles
    ax_den = fig.add_axes([0.088, 0.262, 0.770, 0.056])
    y_grid = np.linspace(0, 2.85, 160)
    for i, (name, prev, cls) in enumerate(items):
        col = cmap_cls[cls]
        if prev < 20:
            samples = np.abs(rng.normal(0.18, 0.16, size=140))
        elif i >= n - 4:
            samples = np.concatenate([
                rng.normal(0.75, 0.28, size=50),
                rng.normal(1.85, 0.32, size=90),
            ])
        elif i >= n - 9:
            samples = np.concatenate([
                rng.normal(0.55, 0.25, size=70),
                rng.normal(1.42, 0.38, size=70),
            ])
        else:
            samples = np.abs(rng.normal(0.45 + 0.008 * prev, 0.32 + 0.004 * prev, size=140))
        samples = np.clip(samples, 0.02, 2.75)
        kde = gaussian_kde(samples, bw_method=0.38)
        d = kde(y_grid)
        d = d / (d.max() + 1e-9) * 0.74
        ax_den.fill_betweenx(y_grid, i - 0.16, i - 0.16 + d, color=col, alpha=0.18, edgecolor="none", zorder=2)
        ax_den.plot(i - 0.16 + d, y_grid, color=col, lw=0.95, zorder=3)
        ax_den.plot([i - 0.16, i - 0.16], [0, 2.45], color="#D6D8DC", lw=0.55, zorder=1)

    ax_den.set_xlim(-0.6, n - 0.4)
    ax_den.set_ylim(-0.05, 2.85)
    ax_den.set_yticks([0, 1, 2])
    ax_den.set_yticklabels(["0", "1", "2"], fontsize=7.0, fontweight="bold")
    ax_den.set_xticks(x)
    ax_den.set_xticklabels([it[0] for it in items], fontsize=6.4, fontweight="bold",
                           rotation=38, ha="right", rotation_mode="anchor")
    ax_den.set_ylabel("对数幅值\n$\\log_{10}(x+1)$", fontsize=6.9, fontweight="bold", labelpad=4, linespacing=1.12)
    ax_den.spines["top"].set_visible(False)
    ax_den.spines["right"].set_visible(False)
    ax_den.spines["left"].set_linewidth(1.0)
    ax_den.spines["bottom"].set_linewidth(0.9)
    ax_den.tick_params(length=2.6, width=0.85, pad=2)
    fig.text(0.056, 0.254, "模块", fontsize=7.2, fontweight="bold", color="#1B1B1B", ha="right", va="top")

    # Right legend for operator classes
    leg_items = [
        (th["crimson"], "$\\alpha/\\beta$ 型算子"),
        (th["navy"], "$\\beta$ 转换算子"),
        (th["green"], "$\\gamma$ 转换算子"),
    ]
    for k, (col, lbl) in enumerate(leg_items):
        yy = 0.348 - k * 0.036
        fig.add_artist(Rectangle((0.870, yy - 0.008), 0.014, 0.018,
                                 facecolor=col, edgecolor="none", transform=fig.transFigure))
        fig.text(0.890, yy, lbl, fontsize=7.8, fontweight="bold", va="center", ha="left", color="#1B1B1B")


def _build_panel_g(fig, th, rng):
    fig.text(0.014, 0.214, "G", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")

    labels = ["通路 S0", "通路 S1", "通路 S2", "通路 S3"]
    colors = [th["gray"], th["teal"], th["navy"], th["rose"]]

    # Synthetic heavy-tailed positive distributions mimicking reference
    s0 = np.concatenate([rng.uniform(40, 1950, 32), rng.uniform(2200, 9800, 14)])
    s1 = np.concatenate([rng.exponential(380, 40), rng.uniform(700, 1780, 8)])
    s2 = np.concatenate([rng.exponential(190, 42), rng.uniform(550, 1420, 6)])
    s3 = np.clip(rng.exponential(105, 48), 5, 470)
    data = [s0, s1, s2, s3]
    means = [d.mean() for d in data]

    ax_top = fig.add_axes([0.105, 0.163, 0.175, 0.042])
    ax_bot = fig.add_axes([0.105, 0.072, 0.175, 0.086])

    x_pos = np.arange(4)
    for ax in (ax_top, ax_bot):
        ax.bar(x_pos, means, width=0.58, facecolor=colors, alpha=0.55,
               edgecolor="#1B1B1B", linewidth=0.95, zorder=2)
        for i, (d, col) in enumerate(zip(data, colors)):
            jx = rng.uniform(-0.18, 0.18, size=len(d))
            ax.scatter(i + jx, d, s=18, facecolor=col, edgecolor="#1B1B1B",
                       linewidth=0.55, alpha=0.92, zorder=3)
        ax.set_xlim(-0.55, 3.55)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(1.0)

    ax_top.set_ylim(2000, 10800)
    ax_top.set_yticks([4000, 6000, 8000, 10000])
    ax_top.set_yticklabels(["4000", "6000", "8000", "10000"], fontsize=6.6, fontweight="bold")
    ax_top.set_xticks([])
    ax_top.spines["bottom"].set_visible(False)
    ax_top.tick_params(axis="y", length=2.6, width=0.85, pad=2)

    ax_bot.set_ylim(0, 2050)
    ax_bot.set_yticks([0, 500, 1000, 1500, 2000])
    ax_bot.set_yticklabels(["0", "500", "1000", "1500", "2000"], fontsize=6.6, fontweight="bold")
    ax_bot.set_xticks(x_pos)
    ax_bot.set_xticklabels(labels, fontsize=7.2, fontweight="bold", rotation=32, ha="right", rotation_mode="anchor")
    for tick, col in zip(ax_bot.get_xticklabels(), colors):
        tick.set_color(col)
    ax_bot.spines["bottom"].set_linewidth(1.0)
    ax_bot.tick_params(length=2.6, width=0.85, pad=2)

    # Diagonal break marks
    d_brk = 0.032
    kw = dict(transform=ax_top.transAxes, color="#111111", clip_on=False, lw=1.1)
    ax_top.plot((-d_brk, +d_brk), (-0.06, +0.06), **kw)
    kw_b = dict(transform=ax_bot.transAxes, color="#111111", clip_on=False, lw=1.1)
    ax_bot.plot((-d_brk, +d_brk), (1 - 0.03, 1 + 0.03), **kw_b)

    fig.text(0.036, 0.138, "末端量值 (a.u.)", fontsize=8.0, fontweight="bold",
             rotation=90, va="center", ha="center", color="#1B1B1B")


def _build_panel_h(fig, th, rng):
    fig.text(0.352, 0.214, "H", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")

    ax = fig.add_axes([0.415, 0.072, 0.568, 0.133])

    bands = [
        (0, 4, th["band1"], "未耦合组"),
        (4, 8, th["band2"], "耦合组 A"),
        (8, 12, th["band3"], "耦合组 B"),
        (12, 16, th["band4"], "综合组"),
    ]
    for x0, x1, bcol, title in bands:
        ax.axvspan(x0 - 0.5, x1 - 0.5, facecolor=bcol, edgecolor="none", zorder=0)
        ax.text(0.5 * (x0 + x1 - 1), 192, title, ha="center", va="top",
                fontsize=7.0, fontweight="bold", color="#222222")

    labels = [
        "S0", "S1", "S2", "S3",
        "A-S0", "A-S1", "A-S2", "A-S3",
        "B-S0", "B-S1", "B-S2", "B-S3",
        "C-S0", "C-S1", "C-S2", "C-S3",
        "总计",
    ]
    base_cols = [th["gray"], th["teal"], th["navy"], th["rose"]]
    colors = base_cols * 4 + [th["total"]]

    # Realistic multi-band distribution amplitudes matching reference H
    scales = [
        1, 4, 3, 18,
        14, 5, 6, 28,
        10, 5, 6, 24,
        16, 6, 7, 46,
        66,
    ]
    data = []
    for idx, sc in enumerate(scales):
        if idx == 0:
            vals = rng.uniform(0.2, 2.8, 36)
        elif idx == 16:
            vals = np.clip(rng.gamma(3.4, sc / 3.4, 48), 10, 174)
        elif idx == 15:
            vals = np.clip(rng.gamma(2.1, sc / 2.1, 44), 2, 114)
        else:
            vals = np.clip(rng.gamma(1.6, sc / 1.6, 38), 0.2, sc * 2.95)
        data.append(vals)

    x_pos = np.arange(17)
    means = [d.mean() for d in data]
    ax.bar(x_pos, means, width=0.66, facecolor=colors, alpha=0.58,
           edgecolor="#1B1B1B", linewidth=0.9, zorder=2)

    for i, (d, col) in enumerate(zip(data, colors)):
        jx = rng.uniform(-0.20, 0.20, size=len(d))
        ax.scatter(i + jx, d, s=16, facecolor=col, edgecolor="#1B1B1B",
                   linewidth=0.52, alpha=0.92, zorder=3)

    ax.set_xlim(-0.6, 16.6)
    ax.set_ylim(0, 200)
    ax.set_yticks([0, 50, 100, 150, 200])
    ax.set_yticklabels(["0", "50", "100", "150", "200"], fontsize=6.8, fontweight="bold")
    ax.set_xticks(x_pos)
    ax.set_xticklabels(labels, fontsize=6.5, fontweight="bold", rotation=36, ha="right", rotation_mode="anchor")
    for tick, col in zip(ax.get_xticklabels(), colors):
        tick.set_color(col)
    ax.set_ylabel("主路量值 (a.u.)", fontsize=8.0, fontweight="bold", labelpad=5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["bottom"].set_linewidth(1.0)
    ax.tick_params(length=2.6, width=0.85, pad=2)


def main():
    rng = np.random.default_rng(20261226)
    th = _load_theme()

    # Exact aspect ratio matching 2972 x 4024 (AR = 0.73857)
    fig = plt.figure(figsize=(10.34, 14.0), facecolor="#FFFFFF")

    _build_panel_a(fig, th)
    _build_panel_c(fig, th, rng)
    _build_panel_b(fig, th, rng)
    _build_panel_d(fig, th)
    _build_panel_e(fig, th, rng)
    _build_panel_f(fig, th, rng)
    _build_panel_g(fig, th, rng)
    _build_panel_h(fig, th, rng)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    # Fixed canvas dimensions preserve exact 1:1 AR without clipping any panel margins
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
