# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.patches import Circle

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


def _quad_bezier(p0, p1, curvature, n_pts=24):
    dx = p1[0] - p0[0]
    dy = p1[1] - p0[1]
    dist = np.hypot(dx, dy)
    if dist < 1e-6:
        return np.array([p0, p1])
    nx, ny = -dy / dist, dx / dist
    mx, my = (p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5
    ctrl = (mx + curvature * dist * nx, my + curvature * dist * ny)
    t = np.linspace(0.0, 1.0, n_pts)[:, None]
    p0a = np.asarray(p0)[None, :]
    p1a = np.asarray(p1)[None, :]
    ca = np.asarray(ctrl)[None, :]
    return (1.0 - t) ** 2 * p0a + 2.0 * (1.0 - t) * t * ca + t ** 2 * p1a


def _build_network():
    """Return node list and edge index pairs replicating the 1:1 spatial layout."""
    # Each entry: (x, y, radius, group_key)
    groups_data = {
        "top_sky": [
            (0.558, 0.858, 0.0068),
            (0.585, 0.862, 0.0085),
            (0.602, 0.848, 0.0072),
            (0.622, 0.875, 0.0058),
            (0.570, 0.832, 0.0095),
            (0.592, 0.834, 0.0068),
            (0.601, 0.822, 0.0070),
            (0.618, 0.850, 0.0060),
        ],
        "core_blue": [
            (0.517, 0.850, 0.0175),
            (0.533, 0.818, 0.0168),
            (0.506, 0.811, 0.0185),
            (0.564, 0.808, 0.0168),
            (0.585, 0.802, 0.0168),
            (0.493, 0.779, 0.0178),
            (0.525, 0.775, 0.0178),
            (0.555, 0.768, 0.0178),
            (0.580, 0.769, 0.0175),
            (0.464, 0.749, 0.0175),
            (0.500, 0.733, 0.0175),
            (0.543, 0.732, 0.0178),
            (0.453, 0.703, 0.0168),
            (0.497, 0.696, 0.0168),
        ],
        "blue_gray_cap": [
            (0.614, 0.799, 0.0165),
        ],
        "dir_lime": [
            (0.625, 0.710, 0.0160),
            (0.672, 0.722, 0.0160),
            (0.701, 0.738, 0.0168),
            (0.692, 0.693, 0.0118),
            (0.720, 0.699, 0.0115),
            (0.641, 0.662, 0.0118),
            (0.673, 0.654, 0.0110),
            (0.704, 0.662, 0.0115),
            (0.729, 0.674, 0.0088),
            (0.755, 0.667, 0.0078),
            (0.721, 0.614, 0.0068),
        ],
        "mint_left": [
            (0.233, 0.690, 0.0165),
            (0.295, 0.684, 0.0122),
            (0.273, 0.666, 0.0078),
            (0.271, 0.651, 0.0076),
            (0.268, 0.633, 0.0078),
            (0.235, 0.622, 0.0080),
            (0.214, 0.634, 0.0070),
            (0.246, 0.598, 0.0078),
        ],
        "cyan_mid": [
            (0.384, 0.705, 0.0118),
            (0.340, 0.674, 0.0102),
            (0.371, 0.663, 0.0118),
            (0.415, 0.679, 0.0155),
            (0.312, 0.642, 0.0118),
            (0.346, 0.643, 0.0115),
            (0.380, 0.627, 0.0128),
            (0.422, 0.647, 0.0108),
            (0.433, 0.635, 0.0078),
            (0.342, 0.594, 0.0158),
        ],
        "cache_pink": [
            (0.592, 0.610, 0.0115),
            (0.644, 0.602, 0.0125),
            (0.615, 0.576, 0.0115),
            (0.593, 0.569, 0.0068),
        ],
        "cache_peri": [
            (0.654, 0.566, 0.0065),
            (0.677, 0.574, 0.0060),
            (0.664, 0.553, 0.0060),
            (0.645, 0.533, 0.0060),
            (0.604, 0.555, 0.0060),
        ],
        "decode_orange": [
            (0.240, 0.506, 0.0158),
            (0.273, 0.491, 0.0158),
            (0.219, 0.470, 0.0168),
            (0.251, 0.453, 0.0168),
            (0.285, 0.458, 0.0165),
            (0.207, 0.431, 0.0160),
            (0.236, 0.415, 0.0168),
            (0.268, 0.402, 0.0168),
            (0.223, 0.391, 0.0158),
        ],
        "stress_purple": [
            (0.312, 0.525, 0.0168),
            (0.358, 0.522, 0.0168),
            (0.399, 0.517, 0.0168),
            (0.326, 0.492, 0.0168),
            (0.356, 0.476, 0.0168),
            (0.397, 0.472, 0.0168),
            (0.335, 0.440, 0.0165),
            (0.369, 0.437, 0.0168),
            (0.406, 0.422, 0.0160),
            (0.371, 0.390, 0.0165),
            (0.400, 0.388, 0.0158),
        ],
        "asm_emerald": [
            (0.475, 0.456, 0.0165),
            (0.469, 0.415, 0.0160),
            (0.501, 0.407, 0.0160),
            (0.538, 0.424, 0.0128),
            (0.453, 0.376, 0.0152),
            (0.488, 0.366, 0.0158),
            (0.536, 0.373, 0.0088),
            (0.394, 0.348, 0.0160),
            (0.442, 0.347, 0.0160),
            (0.490, 0.345, 0.0158),
        ],
        "asm_lime_sub": [
            (0.528, 0.343, 0.0138),
            (0.527, 0.309, 0.0072),
            (0.564, 0.317, 0.0078),
        ],
        "trans_ice": [
            (0.719, 0.561, 0.0062),
            (0.779, 0.561, 0.0068),
            (0.752, 0.525, 0.0110),
            (0.808, 0.534, 0.0118),
        ],
        "trans_gray": [
            (0.710, 0.456, 0.0160),
            (0.757, 0.459, 0.0162),
            (0.793, 0.453, 0.0152),
        ],
        "trans_mauve": [
            (0.835, 0.454, 0.0150),
            (0.806, 0.405, 0.0158),
        ],
        "trans_rose": [
            (0.720, 0.400, 0.0158),
            (0.766, 0.391, 0.0158),
            (0.674, 0.388, 0.0158),
            (0.640, 0.371, 0.0158),
            (0.692, 0.351, 0.0160),
            (0.733, 0.352, 0.0158),
            (0.594, 0.340, 0.0158),
            (0.629, 0.324, 0.0158),
            (0.663, 0.327, 0.0158),
            (0.638, 0.299, 0.0158),
            (0.694, 0.305, 0.0138),
        ],
        "flow_gray": [
            (0.281, 0.214, 0.0158),
            (0.312, 0.193, 0.0158),
            (0.259, 0.163, 0.0158),
            (0.282, 0.123, 0.0158),
            (0.319, 0.145, 0.0158),
            (0.354, 0.151, 0.0158),
            (0.270, 0.086, 0.0158),
            (0.304, 0.085, 0.0158),
            (0.341, 0.105, 0.0158),
            (0.374, 0.072, 0.0158),
        ],
        "sig_red": [
            (0.422, 0.278, 0.0168),
            (0.415, 0.213, 0.0160),
            (0.453, 0.214, 0.0160),
            (0.489, 0.220, 0.0160),
            (0.525, 0.207, 0.0160),
            (0.349, 0.181, 0.0160),
            (0.386, 0.171, 0.0160),
            (0.421, 0.152, 0.0160),
            (0.458, 0.172, 0.0160),
            (0.493, 0.175, 0.0160),
        ],
        "sig_coral": [
            (0.573, 0.208, 0.0108),
            (0.597, 0.183, 0.0078),
            (0.562, 0.165, 0.0068),
        ],
        "proc_yellow": [
            (0.537, 0.158, 0.0158),
            (0.588, 0.145, 0.0158),
            (0.467, 0.123, 0.0158),
            (0.502, 0.122, 0.0158),
            (0.542, 0.119, 0.0158),
            (0.478, 0.071, 0.0158),
            (0.508, 0.059, 0.0108),
            (0.547, 0.068, 0.0098),
        ],
        "proc_lav": [
            (0.415, 0.105, 0.0062),
            (0.408, 0.083, 0.0108),
            (0.432, 0.071, 0.0070),
        ],
        "micro_steel": [
            (0.711, 0.200, 0.0128),
            (0.751, 0.187, 0.0118),
            (0.689, 0.166, 0.0088),
            (0.728, 0.153, 0.0118),
            (0.761, 0.144, 0.0090),
        ],
    }

    nodes = []
    group_indices = {}
    for gname, pts in groups_data.items():
        idxs = []
        for x, y, r in pts:
            idxs.append(len(nodes))
            nodes.append((x, y, r, gname))
        group_indices[gname] = idxs

    rng = np.random.default_rng(42)
    edges = []  # (i, j, width, alpha, curvature)

    def _connect_within(gnames, max_dist, p_keep=0.82, w_range=(0.7, 2.2), curv_range=(0.08, 0.28), a_range=(0.45, 0.72)):
        pool = []
        for g in gnames:
            pool.extend(group_indices[g])
        for a_idx in range(len(pool)):
            i = pool[a_idx]
            xi, yi = nodes[i][0], nodes[i][1]
            for b_idx in range(a_idx + 1, len(pool)):
                j = pool[b_idx]
                xj, yj = nodes[j][0], nodes[j][1]
                d = np.hypot(xi - xj, yi - yj)
                if d <= max_dist and rng.random() < p_keep:
                    sign = -1.0 if rng.random() < 0.5 else 1.0
                    curv = sign * rng.uniform(*curv_range)
                    w = rng.uniform(*w_range)
                    alpha = rng.uniform(*a_range)
                    edges.append((i, j, w, alpha, curv))

    def _connect_between(g1, g2, max_dist, max_edges=12, w_range=(0.8, 1.8), curv_range=(0.08, 0.26), a_range=(0.48, 0.72)):
        candidates = []
        for i in group_indices[g1]:
            xi, yi = nodes[i][0], nodes[i][1]
            for j in group_indices[g2]:
                xj, yj = nodes[j][0], nodes[j][1]
                d = np.hypot(xi - xj, yi - yj)
                if d <= max_dist:
                    candidates.append((d, i, j))
        candidates.sort(key=lambda t: t[0])
        for _, i, j in candidates[:max_edges]:
            sign = -1.0 if rng.random() < 0.5 else 1.0
            curv = sign * rng.uniform(*curv_range)
            w = rng.uniform(*w_range)
            alpha = rng.uniform(*a_range)
            edges.append((i, j, w, alpha, curv))

    # Dense intra-community bundles matching reference density and lush curved ribbons
    _connect_within(["top_sky"], 0.072, p_keep=0.88, w_range=(0.8, 1.6), curv_range=(0.10, 0.28), a_range=(0.55, 0.78))
    _connect_within(["core_blue", "blue_gray_cap"], 0.150, p_keep=0.92, w_range=(1.6, 3.6), curv_range=(0.12, 0.32), a_range=(0.55, 0.78))
    _connect_within(["dir_lime"], 0.112, p_keep=0.85, w_range=(1.1, 2.6), curv_range=(0.12, 0.28), a_range=(0.55, 0.78))
    _connect_within(["mint_left"], 0.095, p_keep=0.88, w_range=(1.1, 2.5), curv_range=(0.12, 0.30), a_range=(0.55, 0.78))
    _connect_within(["cyan_mid"], 0.112, p_keep=0.90, w_range=(1.3, 3.0), curv_range=(0.12, 0.30), a_range=(0.55, 0.78))
    _connect_within(["cache_pink", "cache_peri"], 0.074, p_keep=0.86, w_range=(0.8, 1.7), curv_range=(0.10, 0.28), a_range=(0.55, 0.78))
    _connect_within(["decode_orange"], 0.108, p_keep=0.90, w_range=(1.4, 3.2), curv_range=(0.12, 0.30), a_range=(0.55, 0.78))
    _connect_within(["stress_purple"], 0.122, p_keep=0.90, w_range=(1.4, 3.3), curv_range=(0.12, 0.30), a_range=(0.55, 0.78))
    _connect_within(["asm_emerald", "asm_lime_sub"], 0.110, p_keep=0.86, w_range=(1.2, 2.8), curv_range=(0.12, 0.28), a_range=(0.55, 0.78))
    _connect_within(["trans_ice"], 0.096, p_keep=0.85, w_range=(0.9, 1.9), curv_range=(0.12, 0.28), a_range=(0.55, 0.78))
    _connect_within(["trans_gray", "trans_mauve"], 0.116, p_keep=0.86, w_range=(1.2, 2.6), curv_range=(0.12, 0.28), a_range=(0.55, 0.78))
    _connect_within(["trans_rose"], 0.116, p_keep=0.88, w_range=(1.2, 2.9), curv_range=(0.12, 0.30), a_range=(0.55, 0.78))
    _connect_within(["flow_gray"], 0.112, p_keep=0.90, w_range=(1.4, 3.3), curv_range=(0.12, 0.30), a_range=(0.55, 0.78))
    _connect_within(["sig_red"], 0.138, p_keep=0.90, w_range=(1.5, 3.5), curv_range=(0.12, 0.30), a_range=(0.55, 0.78))
    _connect_within(["sig_coral"], 0.070, p_keep=0.98, w_range=(1.0, 1.9), curv_range=(0.12, 0.26), a_range=(0.55, 0.78))
    _connect_within(["proc_yellow"], 0.118, p_keep=0.88, w_range=(1.2, 2.8), curv_range=(0.12, 0.28), a_range=(0.55, 0.78))
    _connect_within(["proc_lav"], 0.052, p_keep=0.98, w_range=(0.8, 1.4), curv_range=(0.12, 0.24), a_range=(0.55, 0.78))
    _connect_within(["micro_steel"], 0.090, p_keep=0.90, w_range=(1.4, 2.8), curv_range=(0.10, 0.22), a_range=(0.55, 0.78))

    # Inter-community bridge edges matching reference topology
    _connect_between("top_sky", "core_blue", 0.095, max_edges=6, w_range=(0.9, 1.6), a_range=(0.55, 0.78))
    _connect_between("core_blue", "cyan_mid", 0.118, max_edges=12, w_range=(1.4, 2.9), a_range=(0.55, 0.78))
    _connect_between("mint_left", "cyan_mid", 0.108, max_edges=12, w_range=(1.2, 2.6), a_range=(0.55, 0.78))
    _connect_between("cyan_mid", "stress_purple", 0.090, max_edges=2, w_range=(1.0, 1.5), a_range=(0.55, 0.78))
    _connect_between("decode_orange", "stress_purple", 0.112, max_edges=16, w_range=(1.4, 2.9), a_range=(0.55, 0.78))
    _connect_between("stress_purple", "asm_emerald", 0.118, max_edges=16, w_range=(1.4, 2.9), a_range=(0.55, 0.78))
    _connect_between("dir_lime", "trans_ice", 0.075, max_edges=2, w_range=(1.0, 1.5), a_range=(0.55, 0.78))
    _connect_between("trans_ice", "trans_gray", 0.112, max_edges=7, w_range=(1.0, 2.1), a_range=(0.55, 0.78))
    _connect_between("trans_ice", "trans_mauve", 0.125, max_edges=5, w_range=(1.0, 1.9), a_range=(0.55, 0.78))
    _connect_between("trans_gray", "trans_rose", 0.108, max_edges=12, w_range=(1.2, 2.6), a_range=(0.55, 0.78))
    _connect_between("trans_mauve", "trans_rose", 0.108, max_edges=7, w_range=(1.2, 2.4), a_range=(0.55, 0.78))
    _connect_between("asm_emerald", "trans_rose", 0.095, max_edges=2, w_range=(0.9, 1.4), a_range=(0.55, 0.78))
    _connect_between("flow_gray", "sig_red", 0.118, max_edges=16, w_range=(1.4, 3.0), a_range=(0.55, 0.78))
    _connect_between("sig_red", "proc_yellow", 0.128, max_edges=16, w_range=(1.4, 3.0), a_range=(0.55, 0.78))
    _connect_between("sig_red", "sig_coral", 0.088, max_edges=5, w_range=(1.0, 1.8), a_range=(0.55, 0.78))
    _connect_between("flow_gray", "proc_yellow", 0.155, max_edges=5, w_range=(1.0, 1.8), a_range=(0.55, 0.78))
    _connect_between("flow_gray", "proc_lav", 0.095, max_edges=6, w_range=(0.9, 1.6), a_range=(0.55, 0.78))
    _connect_between("proc_yellow", "proc_lav", 0.095, max_edges=6, w_range=(0.9, 1.6), a_range=(0.55, 0.78))

    # Explicit vertical bridge fan from purple/emerald down to top red node and into bottom red cluster
    red_top = group_indices["sig_red"][0]
    for idx in [group_indices["stress_purple"][9], group_indices["stress_purple"][10], group_indices["asm_emerald"][7]]:
        edges.append((idx, red_top, 2.1, 0.70, float(rng.uniform(-0.14, 0.14))))
    for ridx in group_indices["sig_red"][1:7]:
        edges.append((red_top, ridx, 2.1, 0.70, float(rng.uniform(-0.22, 0.22))))

    return nodes, edges


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Exact reference community colors
    base_colors = {
        "top_sky": "#9CD1F0",
        "core_blue": "#0078B8",
        "blue_gray_cap": "#6990A3",
        "dir_lime": "#9FD653",
        "mint_left": "#CBF0CD",
        "cyan_mid": "#5ED1C8",
        "cache_pink": "#FBC2E1",
        "cache_peri": "#B6D4F5",
        "decode_orange": "#FF7A00",
        "stress_purple": "#9E4DA3",
        "asm_emerald": "#15B14B",
        "asm_lime_sub": "#B4DE68",
        "trans_ice": "#D3E0EC",
        "trans_gray": "#E1E1E1",
        "trans_mauve": "#9B85A9",
        "trans_rose": "#FF74A8",
        "flow_gray": "#949494",
        "sig_red": "#FF1010",
        "sig_coral": "#FF8B6A",
        "proc_yellow": "#FFF200",
        "proc_lav": "#D7A6E2",
        "micro_steel": "#59A3CB",
    }
    edge_color = "#7D56A6"
    node_edge_color = "#1B5E86"

    # Respect theme recolor environment variables
    has_discrete = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP"))
    keys = list(base_colors.keys())
    if has_discrete:
        pal = get_palette("auto")
        colors = {k: pal[i % len(pal)] for i, k in enumerate(keys)}
        edge_color = pal[len(pal) // 2 % len(pal)]
        node_edge_color = pal[0]
    elif has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        vals = np.linspace(0.08, 0.92, len(keys))
        colors = {k: cmap(v) for k, v in zip(keys, vals)}
        edge_color = cmap(0.42)
        node_edge_color = cmap(0.15)
    else:
        colors = base_colors

    nodes, edges = _build_network()

    fig = plt.figure(figsize=(6.8, 6.8), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("equal")
    ax.axis("off")

    # White corner anchors so bbox_inches="tight" preserves the exact 1:1 square aspect ratio
    ax.scatter([0.004, 0.996], [0.004, 0.996], s=1, color="#FFFFFF", edgecolors="none", zorder=0)

    # Curved network edges underneath nodes
    segments = []
    lws = []
    rgba_list = []
    edge_rgb = matplotlib.colors.to_rgb(edge_color)
    for i, j, w, alpha, curv in edges:
        p0 = (nodes[i][0], nodes[i][1])
        p1 = (nodes[j][0], nodes[j][1])
        segments.append(_quad_bezier(p0, p1, curv, n_pts=22))
        lws.append(w)
        rgba_list.append((edge_rgb[0], edge_rgb[1], edge_rgb[2], alpha))

    lc = LineCollection(segments, linewidths=lws, colors=rgba_list, capstyle="round", zorder=1)
    ax.add_collection(lc)

    # Nodes with distinct steel-blue circular borders
    patches = []
    facecolors = []
    for x, y, r, gname in nodes:
        patches.append(Circle((x, y), r))
        facecolors.append(colors[gname])
    pc = PatchCollection(
        patches,
        facecolors=facecolors,
        edgecolors=node_edge_color,
        linewidths=1.35,
        zorder=3,
    )
    ax.add_collection(pc)

    # Panel identifier
    ax.text(
        0.044, 0.954, "f",
        fontsize=20, fontweight="bold", color="#000000",
        ha="left", va="top", zorder=5,
    )

    # Domain-desensitized Chinese community labels positioned cleanly around each cluster
    labels = [
        (0.558, 0.892, "基础能量循环", "center", "bottom"),
        (0.428, 0.766, "核心循环通路", "right", "center"),
        (0.735, 0.754, "方向调控信号", "center", "bottom"),
        (0.162, 0.562, "资源模式\n重配置", "center", "center"),
        (0.526, 0.626, "内部缓存\n负载扰动", "center", "center"),
        (0.480, 0.514, "系统扰动\n稳态响应", "center", "center"),
        (0.115, 0.452, "指令序列\n译码输出", "center", "center"),
        (0.616, 0.468, "核心模块\n装配生成", "center", "center"),
        (0.898, 0.502, "结构单元\n跨层输运", "center", "center"),
        (0.240, 0.254, "数据流传输", "center", "center"),
        (0.585, 0.254, "信号动态演化", "center", "center"),
        (0.678, 0.072, "序列编码加工", "center", "center"),
        (0.844, 0.166, "微信号\n定向调控", "center", "center"),
    ]
    for lx, ly, txt, ha, va in labels:
        ax.text(
            lx, ly, txt,
            fontsize=12.0,
            color="#000000",
            ha=ha,
            va=va,
            linespacing=1.18,
            zorder=6,
        )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
