# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Polygon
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


def _build_cmap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            return LinearSegmentedColormap.from_list("custom_q_cmap", pal[:5], N=256)
    # Reference exact gradient: bright red (low q) -> crimson-magenta -> purple -> royal blue-violet (high q)
    stops = [
        (0.00, "#FF050D"),
        (0.22, "#E70320"),
        (0.45, "#CB0476"),
        (0.72, "#8D05BA"),
        (1.00, "#2505E3"),
    ]
    return LinearSegmentedColormap.from_list("ref_q_cmap", stops, N=256)


def _rounded_rect_xy(x0, y0, w, h, r_inch, fig_w, fig_h, n_arc=24):
    """Build true circular-arc rounded rectangle vertices in normalized [0,1] figure coordinates."""
    rx = r_inch / fig_w
    ry = r_inch / fig_h
    corners = [
        (x0 + w - rx, y0 + h - ry, 0.0, 0.5 * np.pi),
        (x0 + rx,     y0 + h - ry, 0.5 * np.pi, np.pi),
        (x0 + rx,     y0 + ry,     np.pi, 1.5 * np.pi),
        (x0 + w - rx, y0 + ry,     1.5 * np.pi, 2.0 * np.pi),
    ]
    pts = []
    for cx, cy, a0, a1 in corners:
        ang = np.linspace(a0, a1, n_arc)
        pts.extend(zip(cx + rx * np.cos(ang), cy + ry * np.sin(ang)))
    return np.asarray(pts)


def _build_network(rng):
    """Reconstruct exact multi-cluster topology and visual density matching the reference figure."""
    nodes = []  # (x, y, size_val, q_val, group)

    def add(x, y, s, q, grp):
        nodes.append((float(x), float(y), float(s), float(q), grp))

    # --- 1. Highlighted upper-right dense cluster (inside rounded box) ---
    # Core anchor nodes matching key visual landmarks (large blue-violet, large red bottom-right, bridge down-left)
    hr_core = [
        (0.616, 0.483, 215, 0.045, "hr"),  # prominent blue-violet node on left
        (0.602, 0.432, 235, 0.008, "hr"),  # large red bridge node below-left
        (0.625, 0.453, 200, 0.009, "hr"),  # large red node right of bridge
        (0.646, 0.474, 175, 0.014, "hr"),  # crimson node
        (0.714, 0.464, 215, 0.009, "hr"),  # large red node bottom-right
        (0.663, 0.517, 130, 0.044, "hr"),  # inner blue-violet node
        (0.681, 0.502, 135, 0.036, "hr"),  # inner purple node
        (0.692, 0.488, 125, 0.044, "hr"),  # small-mid blue-violet node
        (0.654, 0.548, 120, 0.012, "hr"),
        (0.667, 0.558, 105, 0.018, "hr"),
        (0.681, 0.544, 115, 0.032, "hr"),
        (0.706, 0.583, 100, 0.039, "hr"),  # top-right purple-blue node
        (0.716, 0.531, 125, 0.016, "hr"),  # rightmost red node
        (0.625, 0.540, 120, 0.017, "hr"),
        (0.638, 0.562, 105, 0.022, "hr"),
        (0.648, 0.585, 110, 0.019, "hr"),
        (0.674, 0.584, 100, 0.028, "hr"),
        (0.693, 0.560, 110, 0.010, "hr"),
    ]
    for item in hr_core:
        add(*item)

    # Dense surrounding nodes in upper-right cluster
    for _ in range(22):
        ang = rng.uniform(0, 2 * np.pi)
        rad = rng.triangular(0.006, 0.026, 0.044)
        x = 0.664 + rad * np.cos(ang) * 0.95
        y = 0.517 + rad * np.sin(ang) * 1.15
        s = rng.uniform(62, 138)
        q = rng.choice([0.008, 0.011, 0.015, 0.019, 0.024, 0.029, 0.035, 0.043],
                       p=[0.20, 0.18, 0.18, 0.15, 0.10, 0.09, 0.06, 0.04])
        add(x, y, s, q, "hr")

    # Upper sub-cluster inside the rounded box (linked down to dense cluster)
    hr_top = [
        (0.562, 0.750, 165, 0.010, "hr_top"),
        (0.585, 0.768, 120, 0.022, "hr_top"),
        (0.606, 0.733, 62,  0.019, "hr_top"),
        (0.629, 0.742, 65,  0.023, "hr_top"),
        (0.634, 0.684, 72,  0.011, "hr_top"),
    ]
    for item in hr_top:
        add(*item)

    # --- 2. Central-bottom main hub cluster ---
    hub_nodes = [
        (0.518, 0.278, 185, 0.009, "hub"),
        (0.493, 0.272, 175, 0.008, "hub"),
        (0.502, 0.242, 195, 0.007, "hub"),
        (0.531, 0.294, 155, 0.018, "hub"),
        (0.553, 0.295, 190, 0.019, "hub"),
        (0.532, 0.326, 175, 0.018, "hub"),
        (0.546, 0.312, 120, 0.016, "hub"),
        (0.483, 0.228, 145, 0.009, "hub"),
        (0.494, 0.258, 125, 0.010, "hub"),
        (0.516, 0.298, 130, 0.011, "hub"),
        (0.471, 0.294, 118, 0.016, "hub"),
        (0.466, 0.318, 135, 0.017, "hub"),
        (0.441, 0.340, 145, 0.018, "hub"),
        (0.476, 0.260, 115, 0.012, "hub"),
    ]
    for item in hub_nodes:
        add(*item)

    # --- 3. Lower-left diagonal cluster ---
    ll_nodes = [
        (0.405, 0.194, 135, 0.009, "ll"),
        (0.422, 0.214, 155, 0.008, "ll"),
        (0.448, 0.222, 125, 0.009, "ll"),
        (0.453, 0.246, 120, 0.011, "ll"),
        (0.436, 0.242, 108, 0.012, "ll"),
        (0.424, 0.158, 95,  0.010, "ll"),
        (0.408, 0.156, 82,  0.014, "ll"),
        (0.382, 0.186, 88,  0.017, "ll"),
        (0.466, 0.200, 96,  0.029, "ll"),
        (0.477, 0.145, 88,  0.032, "ll"),
        (0.498, 0.142, 102, 0.026, "ll"),
    ]
    for item in ll_nodes:
        add(*item)

    # --- 4. Bottom-center extension sub-cluster ---
    bot_nodes = [
        (0.533, 0.186, 138, 0.008, "bot"),
        (0.526, 0.152, 95,  0.016, "bot"),
        (0.542, 0.122, 105, 0.019, "bot"),
        (0.562, 0.128, 125, 0.010, "bot"),
        (0.579, 0.124, 130, 0.009, "bot"),
        (0.576, 0.174, 142, 0.008, "bot"),
        (0.560, 0.100, 86,  0.034, "bot"),
        (0.534, 0.080, 74,  0.044, "bot"),
        (0.584, 0.082, 78,  0.042, "bot"),
        (0.624, 0.140, 122, 0.019, "bot"),
    ]
    for item in bot_nodes:
        add(*item)

    # --- 5. Lower-right hub wing ---
    lr_nodes = [
        (0.589, 0.282, 128, 0.009, "lr"),
        (0.606, 0.278, 118, 0.010, "lr"),
        (0.617, 0.264, 115, 0.009, "lr"),
        (0.638, 0.286, 110, 0.008, "lr"),
        (0.602, 0.244, 88,  0.028, "lr"),
        (0.634, 0.236, 118, 0.008, "lr"),
        (0.649, 0.256, 75,  0.041, "lr"),
        (0.672, 0.236, 78,  0.038, "lr"),
        (0.678, 0.198, 92,  0.016, "lr"),
        (0.684, 0.142, 120, 0.020, "lr"),
    ]
    for item in lr_nodes:
        add(*item)

    # --- 6. Middle-left cluster ---
    ml_nodes = [
        (0.415, 0.422, 102, 0.026, "ml"),
        (0.396, 0.456, 86,  0.027, "ml"),
        (0.412, 0.478, 78,  0.032, "ml"),
        (0.445, 0.484, 72,  0.030, "ml"),
        (0.432, 0.416, 78,  0.043, "ml"),
        (0.468, 0.416, 112, 0.018, "ml"),
        (0.416, 0.362, 115, 0.011, "ml"),
        (0.390, 0.494, 70,  0.033, "ml"),
        (0.360, 0.436, 88,  0.009, "ml"),
        (0.338, 0.422, 74,  0.018, "ml"),
        (0.376, 0.402, 82,  0.029, "ml"),
    ]
    for item in ml_nodes:
        add(*item)

    # --- 7. Upper-left compact cluster ---
    ul_nodes = [
        (0.436, 0.642, 95,  0.010, "ul"),
        (0.456, 0.644, 112, 0.008, "ul"),
        (0.446, 0.620, 90,  0.012, "ul"),
        (0.466, 0.618, 95,  0.009, "ul"),
        (0.470, 0.666, 140, 0.045, "ul"),  # prominent blue-violet node
        (0.484, 0.630, 80,  0.040, "ul"),
        (0.494, 0.654, 76,  0.009, "ul"),
        (0.432, 0.674, 80,  0.024, "ul"),
        (0.448, 0.684, 65,  0.022, "ul"),
        (0.454, 0.664, 68,  0.027, "ul"),
        (0.450, 0.580, 95,  0.010, "ul"),
    ]
    for item in ul_nodes:
        add(*item)

    # --- 8. Top arc of small isolated nodes ---
    top_iso = [
        (0.408, 0.758, 128, 0.010),
        (0.434, 0.768, 95,  0.011),
        (0.466, 0.790, 68,  0.022),
        (0.488, 0.754, 72,  0.044),
        (0.511, 0.794, 52,  0.019),
        (0.546, 0.796, 62,  0.018),
        (0.525, 0.732, 82,  0.018),
        (0.538, 0.700, 64,  0.022),
        (0.360, 0.718, 72,  0.026),
    ]
    for x, y, s, q in top_iso:
        add(x, y, s, q, "iso")

    # --- 9. Far-left scattered nodes + 2 tiny motifs ---
    # Tiny 3-node triangle upper-left
    tri_idx_start = len(nodes)
    tri = [
        (0.352, 0.664, 74, 0.025),
        (0.346, 0.630, 88, 0.008),
        (0.368, 0.640, 72, 0.029),
    ]
    for x, y, s, q in tri:
        add(x, y, s, q, "tri")

    # Tiny 3-node blue/gray cluster
    pair_idx_start = len(nodes)
    pair = [
        (0.305, 0.576, 68, 0.029),
        (0.319, 0.556, 72, 0.041),
        (0.300, 0.546, 66, 0.032),
    ]
    for x, y, s, q in pair:
        add(x, y, s, q, "pair")

    # Tiny 4-node star lower-left
    star_idx_start = len(nodes)
    star = [
        (0.340, 0.278, 78, 0.022),
        (0.324, 0.256, 74, 0.027),
        (0.350, 0.246, 70, 0.026),
        (0.338, 0.228, 66, 0.023),
    ]
    for x, y, s, q in star:
        add(x, y, s, q, "star")

    left_iso = [
        (0.268, 0.464, 148, 0.009),
        (0.296, 0.434, 118, 0.020),
        (0.278, 0.376, 128, 0.026),
        (0.299, 0.360, 120, 0.022),
        (0.278, 0.514, 78,  0.011),
        (0.316, 0.494, 74,  0.026),
        (0.313, 0.654, 72,  0.027),
        (0.358, 0.558, 92,  0.045),
        (0.374, 0.326, 86,  0.022),
        (0.398, 0.310, 92,  0.019),
        (0.323, 0.166, 88,  0.032),
    ]
    for x, y, s, q in left_iso:
        add(x, y, s, q, "iso")

    # --- 10. Far-right small crooked chain ---
    rchain_start = len(nodes)
    rchain = [
        (0.768, 0.376, 66, 0.020),
        (0.760, 0.338, 72, 0.018),
        (0.758, 0.300, 80, 0.009),
        (0.728, 0.284, 70, 0.029),
        (0.727, 0.246, 66, 0.027),
    ]
    for x, y, s, q in rchain:
        add(x, y, s, q, "rchain")
    add(0.727, 0.214, 68, 0.024, "iso")

    # Convert to arrays
    xs = np.array([n[0] for n in nodes])
    ys = np.array([n[1] for n in nodes])
    sizes = np.array([n[2] for n in nodes])
    qvals = np.array([n[3] for n in nodes])
    grps = [n[4] for n in nodes]
    n = len(nodes)

    edges = []  # (i, j, width)
    edge_set = set()

    def add_edge(i, j, w=1.4):
        if i == j:
            return
        a, b = (i, j) if i < j else (j, i)
        if (a, b) not in edge_set:
            edge_set.add((a, b))
            edges.append((a, b, w))

    # Connect nodes within same dense group based on proximity
    grp_thresholds = {
        "hr": (0.058, 3.6),
        "hr_top": (0.064, 2.6),
        "hub": (0.075, 3.8),
        "ll": (0.062, 2.9),
        "bot": (0.076, 2.8),
        "lr": (0.066, 3.0),
        "ml": (0.078, 2.7),
        "ul": (0.060, 2.9),
    }
    for g, (thresh, max_w) in grp_thresholds.items():
        idxs = [i for i, gg in enumerate(grps) if gg == g]
        for a_pos, i in enumerate(idxs):
            dists = []
            for j in idxs:
                if i == j:
                    continue
                d = np.hypot((xs[i] - xs[j]) * 1.462, ys[i] - ys[j])
                if d < thresh * 1.462:
                    dists.append((d, j))
            dists.sort()
            k_max = 7 if g in ("hr", "hub") else 4
            for d, j in dists[:k_max]:
                w = np.clip(max_w * (1.20 - d / (thresh * 1.6)), 1.35, max_w)
                add_edge(i, j, w)

    # Tiny motif edges
    for i in range(tri_idx_start, tri_idx_start + 3):
        for j in range(i + 1, tri_idx_start + 3):
            add_edge(i, j, 1.8)
    for i in range(pair_idx_start, pair_idx_start + 3):
        for j in range(i + 1, pair_idx_start + 3):
            add_edge(i, j, 1.7)
    for j in range(star_idx_start + 1, star_idx_start + 4):
        add_edge(star_idx_start, j, 1.7)
    # Right chain edges
    for i in range(rchain_start, rchain_start + 4):
        add_edge(i, i + 1, 1.6)

    # Cross-cluster bridges matching the reference figure
    hr_idxs = [i for i, g in enumerate(grps) if g == "hr"]
    hr_top_idxs = [i for i, g in enumerate(grps) if g == "hr_top"]
    hub_idxs = [i for i, g in enumerate(grps) if g == "hub"]
    ll_idxs = [i for i, g in enumerate(grps) if g == "ll"]
    bot_idxs = [i for i, g in enumerate(grps) if g == "bot"]
    lr_idxs = [i for i, g in enumerate(grps) if g == "lr"]
    ml_idxs = [i for i, g in enumerate(grps) if g == "ml"]
    ul_idxs = [i for i, g in enumerate(grps) if g == "ul"]

    # Highlighted cluster down to central hub (distinct thick gray bridge)
    add_edge(hr_idxs[1], hub_idxs[4], 3.1)
    add_edge(hr_idxs[1], hub_idxs[5], 2.7)
    add_edge(hr_idxs[2], hub_idxs[4], 2.3)
    add_edge(hr_idxs[0], hub_idxs[4], 2.0)

    # Upper sub-cluster inside box down to main highlighted cluster
    add_edge(hr_top_idxs[4], hr_idxs[9], 2.2)
    add_edge(hr_top_idxs[4], hr_idxs[15], 2.0)
    add_edge(hr_top_idxs[2], hr_idxs[15], 1.6)
    add_edge(hr_top_idxs[2], hr_top_idxs[3], 1.9)
    add_edge(hr_top_idxs[2], hr_top_idxs[4], 1.8)
    add_edge(hr_top_idxs[3], hr_top_idxs[4], 1.8)

    # Hub to lower-left
    add_edge(hub_idxs[2], ll_idxs[2], 2.7)
    add_edge(hub_idxs[7], ll_idxs[3], 2.5)
    add_edge(hub_idxs[7], ll_idxs[4], 2.1)
    add_edge(hub_idxs[7], ll_idxs[8], 2.2)
    add_edge(ll_idxs[2], ll_idxs[8], 2.2)
    add_edge(ll_idxs[8], ll_idxs[9], 1.9)
    add_edge(ll_idxs[9], ll_idxs[10], 1.8)

    # Hub to bottom cluster
    add_edge(hub_idxs[2], bot_idxs[0], 2.6)
    add_edge(hub_idxs[0], bot_idxs[0], 2.3)
    add_edge(hub_idxs[2], bot_idxs[1], 1.9)
    add_edge(hub_idxs[0], bot_idxs[5], 2.2)
    add_edge(hub_idxs[2], bot_idxs[5], 2.0)
    add_edge(bot_idxs[0], bot_idxs[5], 2.4)
    add_edge(bot_idxs[5], bot_idxs[4], 2.1)
    add_edge(bot_idxs[0], bot_idxs[2], 1.9)
    add_edge(bot_idxs[1], bot_idxs[7], 1.9)
    add_edge(bot_idxs[2], bot_idxs[7], 1.8)
    add_edge(bot_idxs[3], bot_idxs[8], 1.8)
    add_edge(bot_idxs[4], bot_idxs[8], 1.8)

    # Hub to lower-right wing
    add_edge(hub_idxs[4], lr_idxs[0], 2.6)
    add_edge(hub_idxs[0], lr_idxs[0], 2.4)
    add_edge(hub_idxs[0], lr_idxs[1], 2.0)
    add_edge(lr_idxs[0], lr_idxs[4], 1.9)
    add_edge(lr_idxs[3], lr_idxs[5], 2.0)
    add_edge(lr_idxs[5], lr_idxs[8], 1.9)
    add_edge(lr_idxs[6], lr_idxs[7], 1.7)
    add_edge(lr_idxs[7], lr_idxs[8], 1.8)

    # Hub to middle-left cluster
    add_edge(hub_idxs[11], ml_idxs[5], 2.3)
    add_edge(hub_idxs[12], ml_idxs[6], 2.5)
    add_edge(hub_idxs[12], ml_idxs[0], 1.9)
    add_edge(ml_idxs[5], ml_idxs[0], 2.0)
    add_edge(ml_idxs[5], ml_idxs[4], 1.9)
    add_edge(ml_idxs[0], ml_idxs[8], 2.2)
    add_edge(ml_idxs[8], ml_idxs[9], 2.0)
    add_edge(ml_idxs[8], ml_idxs[10], 1.9)
    add_edge(ml_idxs[10], ml_idxs[6], 1.9)

    # Middle-left up to upper-left cluster
    add_edge(ml_idxs[2], ul_idxs[10], 1.9)
    add_edge(ml_idxs[3], ul_idxs[10], 2.1)
    add_edge(ul_idxs[10], ul_idxs[2], 2.2)
    add_edge(ul_idxs[10], ul_idxs[3], 2.0)

    # Slight link from middle-left pair to hub area
    add_edge(ml_idxs[6], hub_idxs[10], 1.9)

    return xs, ys, sizes, qvals, edges


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    fig_w, fig_h = 10.73, 7.34
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Invisible corner anchors to preserve exact 1073x734 aspect ratio under bbox_inches="tight"
    ax.plot([0.002, 0.998], [0.002, 0.998], marker=".", markersize=0.4,
            linestyle="none", color="#FFFFFF", zorder=0)

    rng = np.random.default_rng(853)
    cmap = _build_cmap()
    norm = Normalize(vmin=0.005, vmax=0.048)

    xs, ys, sizes, qvals, edges = _build_network(rng)

    # --- Edges ---
    segments = [[(xs[i], ys[i]), (xs[j], ys[j])] for i, j, _ in edges]
    widths = [w for _, _, w in edges]
    lc = LineCollection(segments, colors="#A8A7AB", linewidths=widths,
                        alpha=0.88, capstyle="round", zorder=1)
    ax.add_collection(lc)

    # --- Nodes ---
    # Map feature counts [50..240] to scatter area (pts^2) matching reference circles
    node_areas = (sizes / 100.0) * 218.0
    node_colors = cmap(norm(qvals))
    ax.scatter(xs, ys, s=node_areas, c=node_colors, edgecolors="#181818",
               linewidths=0.95, zorder=2)

    # --- Panel label & titles ---
    ax.text(0.062, 0.896, "A", fontsize=38, fontweight="bold",
            color="#0A0A0A", ha="center", va="center")
    ax.text(0.255, 0.903, "系统功能过程网络聚类", fontsize=23, fontweight="normal",
            color="#0A0A0A", ha="left", va="center")
    ax.text(0.255, 0.848, "低响应组显著上调项", fontsize=14.5,
            color="#202020", ha="left", va="center")

    # --- Size legend ---
    ax.text(0.174, 0.742, "特征数量", fontsize=14.5, color="#141414",
            ha="center", va="center")
    leg_sizes = [100, 200]
    leg_ys = [0.684, 0.629]
    for sv, ly in zip(leg_sizes, leg_ys):
        ax.scatter([0.158], [ly], s=(sv / 100.0) * 218.0, c="#F1F1F3",
                   edgecolors="#1C1C1C", linewidths=1.0, zorder=3)
        ax.text(0.191, ly, str(sv), fontsize=13.5, color="#141414",
                ha="left", va="center")

    # --- Colorbar legend (manual vertical gradient bar matching exact ticks) ---
    ax.text(0.174, 0.556, "校正 q 值", fontsize=14.5, color="#141414",
            ha="center", va="center")
    cb_x0, cb_x1 = 0.151, 0.193
    cb_y0, cb_y1 = 0.285, 0.518
    grad = np.linspace(norm.vmin, norm.vmax, 256).reshape(256, 1)
    ax.imshow(grad, origin="lower", aspect="auto", cmap=cmap, norm=norm,
              extent=[cb_x0, cb_x1, cb_y0, cb_y1], zorder=2, interpolation="bilinear")
    # Internal short white tick marks on left and right edges (clusterProfiler style)
    for tv in (0.01, 0.02, 0.03, 0.04):
        ty = cb_y0 + (tv - norm.vmin) / (norm.vmax - norm.vmin) * (cb_y1 - cb_y0)
        ax.plot([cb_x0, cb_x0 + 0.006], [ty, ty], color="#FFFFFF", linewidth=1.0, zorder=3)
        ax.plot([cb_x1 - 0.006, cb_x1], [ty, ty], color="#FFFFFF", linewidth=1.0, zorder=3)
        ax.text(cb_x1 + 0.010, ty, f"{tv:.2f}", fontsize=13.0, color="#141414",
                ha="left", va="center")

    # --- Rounded rectangle highlighting the target cluster ---
    box_x0, box_y0, box_w, box_h = 0.545, 0.404, 0.307, 0.408
    rrect_xy = _rounded_rect_xy(box_x0, box_y0, box_w, box_h, r_inch=0.58,
                                fig_w=fig_w, fig_h=fig_h, n_arc=24)
    rrect = Polygon(rrect_xy, closed=True, facecolor="none",
                    edgecolor="#1F2E49", linewidth=2.1, zorder=4)
    ax.add_patch(rrect)

    # Cluster annotation text inside upper-right of the rounded box
    ax.text(0.744, 0.700, "核心耦合与\n高层传导特征\n关联簇群",
            fontsize=15.0, color="#141414", ha="center", va="center",
            linespacing=1.42, zorder=5)

    # --- Horizontal arrow & "前 25 项" label ---
    ax.annotate("", xy=(0.955, 0.676), xytext=(box_x0 + box_w, 0.676),
                arrowprops=dict(arrowstyle="-|>,head_length=0.72,head_width=0.42",
                                color="#1A1A1A", lw=1.7, shrinkA=0, shrinkB=0),
                zorder=5)
    ax.text(0.900, 0.710, "前 25 项", fontsize=14.0, color="#141414",
            ha="center", va="center", zorder=5)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
