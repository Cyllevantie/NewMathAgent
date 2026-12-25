"""1:1 publication-grade replica of Nat Aging composite figure d00449.

Left (b): Diverging enrichment bar chart with bracketed paired entries.
Right (c): Two stacked clustered interaction networks with multi-membership pie nodes.
"""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Wedge
import matplotlib.colors as mcolors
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
    """Return default Nature Aging palette or recolored theme palette when env hooks are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or cust_env or cmap_env)

    if not recolor:
        return {
            "dec_bar": "#8DA9D1",
            "inc_bar": "#9E0101",
            "dec_title_b": "#88A5CE",
            "dec_title_c": "#1668B2",
            "inc_title": "#9E0101",
            "edge": "#5A5D62",
            "node_edge": "#696C70",
            "groups": {
                "pink": "#F583E6",
                "cyan": "#6EE6F5",
                "green": "#9BE59B",
                "yellow": "#FBEA75",
                "salmon": "#F78D8E",
                "purple": "#8D8BF5",
                "white": "#FFFFFF",
            },
            "label_colors": {
                "pink": "#DE79D2",
                "cyan": "#6ED0DF",
                "green": "#7BC97B",
                "yellow": "#E0BA2E",
                "salmon": "#E27D7D",
                "purple": "#7E7BE2",
            },
        }

    # Theme recolor mode: ensure strong perceptual shift across bars, titles, and clusters.
    if pal_env or cust_env:
        pal = [mcolors.to_hex(c) for c in get_palette("auto")]
    else:
        cm = plt.get_cmap(cmap_env)
        pal = [mcolors.to_hex(cm(v)) for v in np.linspace(0.10, 0.90, 8)]

    while len(pal) < 8:
        pal = pal + pal

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        g_vals = [mcolors.to_hex(cm(v)) for v in np.linspace(0.08, 0.92, 6)]
        neutral_tint = mcolors.to_hex(
            tuple(0.82 + 0.18 * ch for ch in mcolors.to_rgb(cm(0.35)))
        )
    else:
        g_vals = pal[2:8]
        neutral_tint = mcolors.to_hex(
            tuple(0.85 + 0.15 * ch for ch in mcolors.to_rgb(pal[0]))
        )

    def _darken(hx, factor=0.80):
        r, g, b = mcolors.to_rgb(hx)
        return mcolors.to_hex((r * factor, g * factor, b * factor))

    keys = ["pink", "cyan", "green", "yellow", "salmon", "purple"]
    groups = {k: g_vals[i] for i, k in enumerate(keys)}
    groups["white"] = neutral_tint
    label_colors = {k: _darken(g_vals[i], 0.78) for i, k in enumerate(keys)}

    return {
        "dec_bar": pal[1],
        "inc_bar": pal[3] if len(pal) > 3 else pal[0],
        "dec_title_b": _darken(pal[1], 0.85),
        "dec_title_c": _darken(pal[1], 0.75),
        "inc_title": _darken(pal[3] if len(pal) > 3 else pal[0], 0.88),
        "edge": "#4B525A",
        "node_edge": "#555D66",
        "groups": groups,
        "label_colors": label_colors,
    }


def _relax_nodes(nodes, r, iters=38, target_factor=1.86, pull=0.045):
    """Light overlap relaxation that preserves cluster topology while avoiding severe overlap."""
    pts = np.array([[n[0], n[1]] for n in nodes], dtype=float)
    anchors = pts.copy()
    min_dist = r * target_factor
    n = len(pts)
    for _ in range(iters):
        disp = np.zeros_like(pts)
        for i in range(n):
            diff = pts[i] - pts
            dist = np.hypot(diff[:, 0], diff[:, 1])
            mask = (dist > 1e-6) & (dist < min_dist)
            if np.any(mask):
                push = ((min_dist - dist[mask]) / dist[mask]) * 0.42
                disp[i] += np.sum(diff[mask] * push[:, None], axis=0)
        pts += disp + (anchors - pts) * pull
    return [(float(pts[i, 0]), float(pts[i, 1]), nodes[i][2]) for i in range(n)]


def _draw_network(ax, nodes, r, colors, max_edge_dist=0.31, max_deg=7, cross_dist=0.36):
    """Draw edges and single/multi-slice pie nodes inside an equal-aspect axes."""
    pts = np.array([[n[0], n[1]] for n in nodes], dtype=float)
    n = len(nodes)

    # Build dense organic interaction mesh with distance threshold + cross-cluster bridges.
    edge_pairs = set()
    degrees = np.zeros(n, dtype=int)
    dist_mat = np.hypot(pts[:, None, 0] - pts[None, :, 0], pts[:, None, 1] - pts[None, :, 1])
    candidates = []
    for i in range(n):
        for j in range(i + 1, n):
            d = dist_mat[i, j]
            same_group = bool(set(nodes[i][2]) & set(nodes[j][2]))
            thr = max_edge_dist if same_group else cross_dist
            if d < thr:
                # Favor inner edges and shared-membership boundary links.
                weight = d * (0.90 if same_group else 1.04)
                candidates.append((weight, i, j, same_group))
    candidates.sort(key=lambda t: t[0])

    for _, i, j, same_group in candidates:
        if degrees[i] < max_deg and degrees[j] < max_deg:
            edge_pairs.add((i, j))
            degrees[i] += 1
            degrees[j] += 1
        elif (not same_group) and degrees[i] < max_deg + 2 and degrees[j] < max_deg + 2:
            if dist_mat[i, j] < cross_dist * 0.68:
                edge_pairs.add((i, j))
                degrees[i] += 1
                degrees[j] += 1

    # Ensure every node connects to its nearest neighbor.
    for i in range(n):
        order = np.argsort(dist_mat[i])
        for j in order[1:3]:
            a, b = (i, int(j)) if i < j else (int(j), i)
            if (a, b) not in edge_pairs and dist_mat[i, j] < cross_dist * 1.15:
                edge_pairs.add((a, b))

    # Draw edges underneath nodes.
    edge_col = colors["edge"]
    for i, j in edge_pairs:
        ax.plot(
            [pts[i, 0], pts[j, 0]],
            [pts[i, 1], pts[j, 1]],
            color=edge_col,
            linewidth=0.72,
            alpha=0.72,
            solid_capstyle="round",
            zorder=1,
        )

    # Draw single-color or multi-slice pie nodes.
    node_edge = colors["node_edge"]
    gmap = colors["groups"]
    for i, (x, y, grp_list) in enumerate(nodes):
        k = len(grp_list)
        if k == 1:
            ax.add_patch(
                Circle(
                    (x, y),
                    r,
                    facecolor=gmap[grp_list[0]],
                    edgecolor=node_edge,
                    linewidth=0.62,
                    zorder=3 + i * 0.001,
                )
            )
        else:
            step = 360.0 / k
            start = 90.0
            for idx, gk in enumerate(grp_list):
                th1 = start + idx * step
                th2 = th1 + step
                ax.add_patch(
                    Wedge(
                        (x, y),
                        r,
                        th1,
                        th2,
                        facecolor=gmap[gk],
                        edgecolor="none",
                        zorder=3 + i * 0.001,
                    )
                )
            ax.add_patch(
                Circle(
                    (x, y),
                    r,
                    facecolor="none",
                    edgecolor=node_edge,
                    linewidth=0.62,
                    zorder=3.5 + i * 0.001,
                )
            )


def _upper_network_nodes():
    """Curated node positions & multi-group memberships matching Panel c (upper)."""
    raw = [
        # Pink cluster (top-left-center)
        (-0.34, 0.72, ["pink"]),
        (-0.24, 0.76, ["pink"]),
        (-0.15, 0.69, ["pink"]),
        (-0.27, 0.60, ["pink"]),
        (-0.17, 0.56, ["pink"]),
        (-0.40, 0.59, ["pink"]),
        (-0.30, 0.45, ["pink"]),
        (-0.21, 0.41, ["pink", "white"]),
        (-0.14, 0.49, ["pink", "cyan"]),
        # Cyan cluster (upper-left, several multi-slice nodes)
        (-0.52, 0.55, ["cyan"]),
        (-0.45, 0.46, ["cyan", "pink"]),
        (-0.39, 0.36, ["cyan", "pink", "white"]),
        (-0.49, 0.33, ["cyan", "white"]),
        (-0.35, 0.25, ["cyan", "salmon", "green"]),
        (-0.27, 0.31, ["pink", "cyan", "white"]),
        # White cluster (mid-left core)
        (-0.50, 0.19, ["white"]),
        (-0.40, 0.14, ["white"]),
        (-0.29, 0.17, ["white"]),
        (-0.18, 0.24, ["white"]),
        (-0.08, 0.34, ["white"]),
        (0.01, 0.41, ["white"]),
        (-0.55, 0.04, ["white"]),
        (-0.45, -0.02, ["white"]),
        (-0.33, 0.02, ["white"]),
        (-0.21, 0.06, ["white"]),
        (-0.09, 0.15, ["white"]),
        (0.03, 0.20, ["white"]),
        (-0.41, -0.16, ["white"]),
        (-0.26, -0.10, ["white"]),
        (-0.11, -0.02, ["white"]),
        # Green cluster (upper-right)
        (0.24, 0.67, ["green"]),
        (0.37, 0.72, ["green"]),
        (0.14, 0.58, ["green"]),
        (0.28, 0.54, ["green"]),
        (0.41, 0.56, ["green"]),
        (0.15, 0.42, ["green"]),
        (0.29, 0.39, ["green"]),
        (0.44, 0.42, ["green"]),
        (0.20, 0.26, ["green"]),
        (0.35, 0.24, ["green"]),
        (0.49, 0.27, ["green"]),
        (0.29, 0.11, ["green", "white"]),
        # Yellow cluster (lower-left)
        (-0.48, -0.29, ["yellow"]),
        (-0.34, -0.28, ["yellow"]),
        (-0.50, -0.44, ["yellow"]),
        (-0.36, -0.43, ["yellow"]),
        (-0.22, -0.35, ["yellow", "salmon"]),
        (-0.46, -0.58, ["yellow"]),
        (-0.31, -0.59, ["yellow", "salmon"]),
        (-0.17, -0.51, ["yellow", "salmon"]),
        # Salmon cluster (bottom-center dense hub)
        (-0.07, -0.26, ["salmon"]),
        (0.05, -0.22, ["salmon"]),
        (0.18, -0.25, ["salmon"]),
        (-0.04, -0.40, ["salmon"]),
        (0.09, -0.36, ["salmon"]),
        (0.23, -0.38, ["salmon"]),
        (-0.09, -0.55, ["salmon"]),
        (0.04, -0.51, ["salmon"]),
        (0.18, -0.52, ["salmon"]),
        (0.31, -0.47, ["salmon", "yellow"]),
        (-0.03, -0.68, ["salmon"]),
        (0.11, -0.64, ["salmon"]),
        (0.24, -0.66, ["salmon", "purple"]),
        (0.34, -0.59, ["salmon", "yellow"]),
        # Purple cluster (lower-right)
        (0.44, -0.05, ["purple"]),
        (0.57, -0.07, ["purple"]),
        (0.39, -0.19, ["purple", "green"]),
        (0.52, -0.21, ["purple"]),
        (0.66, -0.18, ["purple"]),
        (0.47, -0.35, ["purple", "green"]),
        (0.61, -0.34, ["purple"]),
        (0.42, -0.49, ["purple", "salmon"]),
        (0.57, -0.47, ["purple", "salmon", "green"]),
    ]
    return raw


def _lower_network_nodes():
    """Curated node positions & multi-group memberships matching Panel c (lower)."""
    raw = [
        # White cluster (left crescent)
        (-0.49, 0.34, ["white"]),
        (-0.36, 0.39, ["white"]),
        (-0.56, 0.21, ["white"]),
        (-0.42, 0.22, ["white"]),
        (-0.27, 0.24, ["white"]),
        (-0.62, 0.06, ["white"]),
        (-0.48, 0.07, ["white"]),
        (-0.33, 0.09, ["white"]),
        (-0.67, -0.10, ["white"]),
        (-0.52, -0.09, ["white"]),
        (-0.38, -0.07, ["white"]),
        (-0.60, -0.26, ["white"]),
        (-0.44, -0.25, ["white"]),
        (-0.57, -0.43, ["white"]),
        (-0.42, -0.42, ["white"]),
        (-0.46, -0.59, ["white"]),
        # Purple cluster (top-center)
        (-0.18, 0.56, ["purple"]),
        (-0.04, 0.59, ["purple"]),
        (0.09, 0.53, ["purple"]),
        (-0.12, 0.41, ["purple", "green"]),
        (0.03, 0.39, ["purple"]),
        (-0.15, 0.26, ["purple", "green"]),
        (0.01, 0.24, ["white", "purple"]),
        # Pink cluster (upper-right)
        (0.28, 0.49, ["pink"]),
        (0.41, 0.44, ["pink"]),
        (0.29, 0.32, ["pink"]),
        (0.45, 0.29, ["pink"]),
        # Yellow cluster (mid-right)
        (0.18, 0.14, ["yellow"]),
        (0.32, 0.16, ["yellow"]),
        (0.47, 0.12, ["yellow"]),
        (0.26, -0.02, ["yellow"]),
        (0.40, -0.04, ["yellow"]),
        (0.55, -0.06, ["yellow"]),
        # Salmon cluster (bottom-left-center)
        (-0.24, -0.03, ["salmon"]),
        (-0.09, -0.02, ["salmon"]),
        (-0.27, -0.19, ["salmon"]),
        (-0.12, -0.17, ["salmon"]),
        (0.02, -0.15, ["salmon", "green"]),
        (-0.28, -0.35, ["salmon"]),
        (-0.14, -0.33, ["salmon"]),
        (0.01, -0.31, ["salmon", "green"]),
        (-0.26, -0.51, ["salmon"]),
        (-0.11, -0.49, ["salmon"]),
        (0.03, -0.47, ["salmon", "green"]),
        (-0.16, -0.64, ["salmon"]),
        # Green cluster (bottom-right)
        (0.16, -0.22, ["green"]),
        (0.30, -0.20, ["green"]),
        (0.44, -0.22, ["green"]),
        (0.18, -0.38, ["green"]),
        (0.33, -0.36, ["green"]),
        (0.47, -0.39, ["green"]),
        (0.15, -0.55, ["green"]),
        (0.30, -0.54, ["green"]),
        (0.43, -0.56, ["green"]),
        (0.22, -0.69, ["green"]),
    ]
    return raw


def build_figure(out_png: Path):
    colors = _resolve_colors()

    # Exact aspect ratio matching reference 1042x922 (ar = 1.13).
    fig = plt.figure(figsize=(8.6, 7.6), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panel labels & global headers
    # ------------------------------------------------------------------
    fig.text(0.056, 0.930, "b", fontsize=20, fontweight="bold", ha="left", va="center", color="#000000")
    fig.text(0.525, 0.930, "c", fontsize=20, fontweight="bold", ha="left", va="center", color="#000000")

    fig.text(0.342, 0.894, "基础常规输出分布", fontsize=13.5, ha="center", va="center", color="#000000")
    fig.text(
        0.342,
        0.858,
        r"工况$\mathregular{^{M}}$ 对比 对照组",
        fontsize=13.0,
        ha="center",
        va="center",
        color="#000000",
    )

    fig.text(0.750, 0.894, "基础常规输出分布", fontsize=13.5, ha="center", va="center", color="#000000")

    # ------------------------------------------------------------------
    # Panel b: Diverging enrichment bar chart
    # ------------------------------------------------------------------
    ax_b = fig.add_axes([0.184, 0.215, 0.316, 0.545], facecolor="none")

    # 12 rows from top (y=11) to bottom (y=0): (label, value, count, side)
    # side: "dec" (left, blue) or "inc" (right, crimson)
    rows = [
        ("环路转换过程", -1.18, 2, "dec"),
        ("欠载响应扩张", -1.32, 2, "dec"),
        ("补偿调节路径", -1.35, 2, "dec"),
        ("通道 S17 信号", -1.52, 4, "dec"),
        ("结构解耦模块", 2.25, 5, "inc"),
        ("界面耦合信号", 2.82, 7, "inc"),
        ("网络僵化趋势", 2.92, 4, "inc"),
        ("级联响应激活", 4.58, 5, "inc"),
        ("", -2.55, 3, "dec"),  # bracket group 1 top
        ("", 7.18, 5, "inc"),   # bracket group 1 bottom
        ("", -3.02, 5, "dec"),  # bracket group 2 top
        ("", 7.78, 9, "inc"),   # bracket group 2 bottom
    ]

    bar_h = 0.82
    n_rows = len(rows)
    for idx, (label, val, cnt, side) in enumerate(rows):
        y = n_rows - 1 - idx
        c = colors["dec_bar"] if side == "dec" else colors["inc_bar"]
        ax_b.barh(y, val, height=bar_h, color=c, edgecolor="none", zorder=2)

        # Bold count annotations: right of x=0 for decreased bars, right of bar end for increased bars
        if side == "dec":
            ax_b.text(0.42, y, str(cnt), fontsize=11.0, fontweight="bold", ha="left", va="center", color="#000000")
        else:
            ax_b.text(val + 0.42, y, str(cnt), fontsize=11.0, fontweight="bold", ha="left", va="center", color="#000000")

        # Single-row labels (rows 0..7)
        if label:
            ax_b.text(
                -5.65,
                y,
                label,
                fontsize=11.5,
                ha="right",
                va="center",
                color="#111111",
                clip_on=False,
            )

    # Vertical central divider line at x = 0
    ax_b.plot([0, 0], [-0.55, n_rows - 0.15], color="#222222", linewidth=0.95, zorder=4)

    # Two square brackets '[' grouping paired rows (8,9) and (10,11)
    def _draw_bracket(y_top, y_bot, x_right=-4.42, x_left=-5.02, text_lines=("", "")):
        ax_b.plot(
            [x_right, x_left, x_left, x_right],
            [y_top, y_top, y_bot, y_bot],
            color="#222222",
            linewidth=0.9,
            clip_on=False,
            zorder=4,
        )
        ymid = 0.5 * (y_top + y_bot)
        ax_b.text(
            -5.65,
            ymid + 0.48,
            text_lines[0],
            fontsize=11.5,
            ha="right",
            va="center",
            color="#111111",
            clip_on=False,
        )
        ax_b.text(
            -5.65,
            ymid - 0.48,
            text_lines[1],
            fontsize=11.5,
            ha="right",
            va="center",
            color="#111111",
            clip_on=False,
        )

    _draw_bracket(3.40, 1.60, x_right=-4.38, x_left=-4.95, text_lines=("异常级联", "动态响应"))
    _draw_bracket(1.40, -0.40, x_right=-4.38, x_left=-4.95, text_lines=("局部节点", "耦合锚定"))

    # Decreased / Increased directional headers & arrows above the bar chart
    ax_b.text(-4.65, 12.82, "下调", fontsize=12.8, ha="center", va="center", color=colors["dec_title_b"], clip_on=False)
    ax_b.text(4.65, 12.82, "上调", fontsize=12.8, ha="center", va="center", color=colors["inc_title"], clip_on=False)
    ax_b.annotate(
        "",
        xy=(-8.9, 12.08),
        xytext=(-0.75, 12.08),
        arrowprops=dict(arrowstyle="-|>", color="#000000", lw=1.7, mutation_scale=13),
        annotation_clip=False,
    )
    ax_b.annotate(
        "",
        xy=(8.9, 12.08),
        xytext=(0.75, 12.08),
        arrowprops=dict(arrowstyle="-|>", color="#000000", lw=1.7, mutation_scale=13),
        annotation_clip=False,
    )

    # Axes styling for Panel b
    ax_b.set_xlim(-10, 10)
    ax_b.set_ylim(-0.55, 11.75)
    ax_b.set_xticks([-10, -5, 0, 5, 10])
    ax_b.set_xticklabels(["10", "5", "0", "5", "10"], fontsize=11.5, color="#111111")
    ax_b.set_yticks([])
    ax_b.tick_params(axis="x", direction="out", length=6.5, width=0.95, pad=6, color="#222222")
    ax_b.set_xlabel(r"$-\log P$ 值", fontsize=12.5, labelpad=10, color="#111111")

    for sp in ("top", "right", "left"):
        ax_b.spines[sp].set_visible(False)
    ax_b.spines["bottom"].set_linewidth(0.95)
    ax_b.spines["bottom"].set_color("#222222")

    # ------------------------------------------------------------------
    # Panel c (Upper): Increase network
    # ------------------------------------------------------------------
    ax_c1 = fig.add_axes([0.515, 0.452, 0.460, 0.398], facecolor="none")
    ax_c1.set_aspect("equal", adjustable="box")
    ax_c1.set_xlim(-1.26, 1.38)
    ax_c1.set_ylim(-1.12, 1.20)
    ax_c1.axis("off")

    ax_c1.text(
        0.04,
        1.11,
        r"工况$\mathregular{^{M}}$ 基态上调",
        fontsize=12.0,
        ha="center",
        va="center",
        color=colors["inc_title"],
    )

    r_up = 0.074
    nodes_up = _relax_nodes(_upper_network_nodes(), r_up, iters=36, target_factor=1.80, pull=0.08)
    _draw_network(ax_c1, nodes_up, r_up, colors, max_edge_dist=0.30, max_deg=7, cross_dist=0.35)

    lc = colors["label_colors"]
    ax_c1.text(0.02, 0.94, "核心模块封装", fontsize=10.4, ha="center", va="center", color=lc["pink"])
    ax_c1.text(-0.94, 0.38, "特征信号\n呈递", fontsize=10.2, ha="center", va="center", color=lc["cyan"], linespacing=1.18)
    ax_c1.text(1.03, 0.39, "序列分解调控", fontsize=10.2, ha="center", va="center", color=lc["green"])
    ax_c1.text(-0.90, -0.36, "节点迁移\n协同", fontsize=10.2, ha="center", va="center", color=lc["yellow"], linespacing=1.18)
    ax_c1.text(-0.14, -0.94, "拓扑架构\n组织", fontsize=10.2, ha="center", va="center", color=lc["salmon"], linespacing=1.18)
    ax_c1.text(0.76, -0.78, "异常状态\n恢复", fontsize=10.2, ha="center", va="center", color=lc["purple"], linespacing=1.18)

    # ------------------------------------------------------------------
    # Panel c (Lower): Decrease network
    # ------------------------------------------------------------------
    ax_c2 = fig.add_axes([0.515, 0.032, 0.460, 0.382], facecolor="none")
    ax_c2.set_aspect("equal", adjustable="box")
    ax_c2.set_xlim(-1.26, 1.38)
    ax_c2.set_ylim(-1.08, 1.06)
    ax_c2.axis("off")

    ax_c2.text(
        0.04,
        0.94,
        r"工况$\mathregular{^{M}}$ 基态下调",
        fontsize=12.0,
        ha="center",
        va="center",
        color=colors["dec_title_c"],
    )

    r_lo = 0.075
    nodes_lo = _relax_nodes(_lower_network_nodes(), r_lo, iters=36, target_factor=1.80, pull=0.08)
    _draw_network(ax_c2, nodes_lo, r_lo, colors, max_edge_dist=0.31, max_deg=7, cross_dist=0.35)

    ax_c2.text(-0.68, 0.64, "稳态压力\n响应", fontsize=10.2, ha="center", va="center", color=lc["purple"], linespacing=1.18)
    ax_c2.text(0.76, 0.64, "复合单元\n装配", fontsize=10.2, ha="center", va="center", color=lc["pink"], linespacing=1.18)
    ax_c2.text(0.95, -0.06, "稳态调节\n瞬态\n阶段", fontsize=10.2, ha="center", va="center", color=lc["yellow"], linespacing=1.18)
    ax_c2.text(-0.46, -0.87, "拓扑架构\n组织", fontsize=10.2, ha="center", va="center", color=lc["salmon"], linespacing=1.18)
    ax_c2.text(0.36, -0.92, "界面耦合锚定", fontsize=10.2, ha="center", va="center", color=lc["green"])

    out_png.parent.mkdir(parents=True, exist_ok=True)
    # Use small pad_inches to preserve clean margins and 1.13 aspect ratio.
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
