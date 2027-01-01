# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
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


def _mix_hex(hex_a, hex_b, t):
    """Linearly interpolate two #RRGGBB colors."""
    a = matplotlib.colors.to_rgb(hex_a)
    b = matplotlib.colors.to_rgb(hex_b)
    c = tuple(np.clip((1.0 - t) * x + t * y, 0.0, 1.0) for x, y in zip(a, b))
    return matplotlib.colors.to_hex(c)


def _get_theme_colors():
    recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if recolor:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        c_red_ring = pal[0]
        c_mag_ring = pal[1]
        c_blu_ring = pal[2]
        c_red_txt = _mix_hex(pal[0], "#111111", 0.15)
        c_mag_txt = _mix_hex(pal[1], "#111111", 0.10)
        c_blu_txt = _mix_hex(pal[2], "#111111", 0.15)
        c_red_node = _mix_hex(pal[0], "#FFFFFF", 0.25)
        c_mag_node = _mix_hex(pal[1], "#FFFFFF", 0.25)
        c_blu_node = _mix_hex(pal[2], "#FFFFFF", 0.25)
        c_yel_node = _mix_hex(pal[3], "#FFFFFF", 0.20)
        c_grn_node = _mix_hex(pal[4], "#FFFFFF", 0.20)
        c_bg_node = _mix_hex(pal[5], "#FFFFFF", 0.72)
        c_edge_dark = _mix_hex(pal[0], "#222222", 0.25)
        c_edge_mid = _mix_hex(pal[2], "#666666", 0.35)
        c_edge_light = _mix_hex(pal[1], "#AAAAAA", 0.45)
        c_node_border = _mix_hex(pal[5], "#333333", 0.35)
    else:
        c_red_ring = "#B80000"
        c_mag_ring = "#EB2CE2"
        c_blu_ring = "#0B16EE"
        c_red_txt = "#DC0000"
        c_mag_txt = "#EA2BE0"
        c_blu_txt = "#0A72C4"
        c_red_node = "#EC8E88"
        c_mag_node = "#F284DC"
        c_blu_node = "#7D92E6"
        c_yel_node = "#EEEE82"
        c_grn_node = "#8CD892"
        c_bg_node = "#F9F8FA"
        c_edge_dark = "#3F3E42"
        c_edge_mid = "#6F6D72"
        c_edge_light = "#9E9CA0"
        c_node_border = "#807D82"

    return {
        "red_ring": c_red_ring,
        "mag_ring": c_mag_ring,
        "blu_ring": c_blu_ring,
        "red_txt": c_red_txt,
        "mag_txt": c_mag_txt,
        "blu_txt": c_blu_txt,
        "R": c_red_node,
        "M": c_mag_node,
        "E": c_blu_node,
        "Y": c_yel_node,
        "G": c_grn_node,
        "W": c_bg_node,
        "edge_dark": c_edge_dark,
        "edge_mid": c_edge_mid,
        "edge_light": c_edge_light,
        "node_border": c_node_border,
        "recolor": recolor,
    }


def _build_nodes():
    """Return list of (id, x_norm, y_norm, slice_codes) matching 1:1 silhouette."""
    # slice_codes: string of letters among R (red/salmon), M (magenta/pink),
    # E (blue/energy), Y (yellow), G (green), W (white/unassigned)
    return [
        # --- Upper unassigned ridge ---
        ("U01", 0.325, 0.865, "W"),
        ("U02", 0.392, 0.885, "W"),
        ("U03", 0.470, 0.908, "W"),
        ("U04", 0.548, 0.908, "W"),
        ("U05", 0.668, 0.918, "W"),
        ("U06", 0.606, 0.875, "W"),
        ("U07", 0.680, 0.865, "W"),
        ("U08", 0.506, 0.858, "W"),
        ("U09", 0.568, 0.838, "W"),
        ("U10", 0.630, 0.818, "W"),
        ("U11", 0.695, 0.805, "W"),
        ("U12", 0.796, 0.782, "W"),
        ("U13", 0.228, 0.804, "W"),
        ("U14", 0.285, 0.804, "W"),
        ("U15", 0.432, 0.822, "W"),
        ("U16", 0.468, 0.802, "W"),
        ("U17", 0.568, 0.792, "W"),
        ("U18", 0.618, 0.778, "W"),
        ("U19", 0.535, 0.754, "W"),
        ("U20", 0.605, 0.742, "W"),
        ("U21", 0.672, 0.734, "W"),
        ("U22", 0.706, 0.754, "W"),
        # --- Left unassigned periphery ---
        ("U23", 0.236, 0.654, "W"),
        ("U24", 0.132, 0.618, "W"),
        ("U25", 0.175, 0.618, "W"),
        ("U26", 0.105, 0.568, "W"),
        ("U27", 0.095, 0.502, "W"),
        ("U28", 0.075, 0.448, "W"),
        ("U29", 0.116, 0.440, "W"),
        # --- Red module (Resource-limited Response) ---
        ("R01", 0.320, 0.736, "R"),
        ("R02", 0.382, 0.762, "R"),
        ("R03", 0.452, 0.776, "R"),
        ("R04", 0.454, 0.720, "W"),
        ("R05", 0.490, 0.710, "R"),
        ("R06", 0.365, 0.704, "R"),
        ("R07", 0.318, 0.678, "W"),
        ("R08", 0.412, 0.694, "W"),
        ("R09", 0.345, 0.648, "R"),
        ("R10", 0.296, 0.634, "R"),
        ("R11", 0.376, 0.634, "R"),
        ("R12", 0.335, 0.596, "R"),
        ("R13", 0.422, 0.662, "RW"),
        ("R14", 0.444, 0.608, "W"),
        ("R15", 0.490, 0.648, "RM"),
        ("R16", 0.398, 0.578, "ERGY"),
        ("R17", 0.448, 0.590, "RMGY"),
        ("R18", 0.490, 0.598, "RM"),
        ("R19", 0.482, 0.562, "RMY"),
        ("R20", 0.442, 0.542, "RE"),
        # --- Blue module (Base Conversion / Core Energy) ---
        ("E01", 0.228, 0.514, "EGY"),
        ("E02", 0.270, 0.504, "EGY"),
        ("E03", 0.320, 0.500, "ER"),
        ("E04", 0.360, 0.508, "ER"),
        ("E05", 0.172, 0.448, "E"),
        ("E06", 0.244, 0.456, "E"),
        ("E07", 0.298, 0.460, "ER"),
        ("E08", 0.388, 0.452, "E"),
        ("E09", 0.194, 0.422, "EGY"),
        ("E10", 0.258, 0.400, "EGY"),
        ("E11", 0.322, 0.415, "EGY"),
        ("E12", 0.420, 0.410, "E"),
        ("E13", 0.142, 0.388, "W"),
        ("E14", 0.095, 0.398, "W"),
        ("E15", 0.376, 0.370, "EYM"),
        ("E16", 0.244, 0.325, "E"),
        ("E17", 0.296, 0.328, "E"),
        ("E18", 0.348, 0.312, "W"),
        ("E19", 0.398, 0.344, "W"),
        ("E20", 0.160, 0.295, "W"),
        ("E21", 0.232, 0.240, "E"),
        ("E22", 0.180, 0.246, "W"),
        ("E23", 0.196, 0.200, "W"),
        ("E24", 0.338, 0.275, "W"),
        # --- Bottom unassigned periphery ---
        ("B01", 0.332, 0.162, "W"),
        ("B02", 0.376, 0.204, "W"),
        ("B03", 0.428, 0.244, "W"),
        ("B04", 0.436, 0.276, "W"),
        ("B05", 0.472, 0.188, "W"),
        ("B06", 0.496, 0.230, "W"),
        ("B07", 0.568, 0.228, "W"),
        ("B08", 0.635, 0.172, "W"),
        ("B09", 0.648, 0.224, "W"),
        ("B10", 0.710, 0.234, "W"),
        ("B11", 0.748, 0.202, "W"),
        ("B12", 0.742, 0.308, "W"),
        ("B13", 0.854, 0.304, "W"),
        # --- Magenta module (Dynamic Migration & Diffusion) ---
        ("M01", 0.585, 0.674, "W"),
        ("M02", 0.665, 0.668, "YM"),
        ("M03", 0.710, 0.678, "YM"),
        ("M04", 0.755, 0.668, "W"),
        ("M05", 0.545, 0.626, "ME"),
        ("M06", 0.605, 0.628, "MW"),
        ("M07", 0.650, 0.618, "MY"),
        ("M08", 0.725, 0.616, "M"),
        ("M09", 0.772, 0.610, "M"),
        ("M10", 0.540, 0.580, "MR"),
        ("M11", 0.592, 0.584, "W"),
        ("M12", 0.642, 0.580, "W"),
        ("M13", 0.692, 0.578, "W"),
        ("M14", 0.736, 0.574, "W"),
        ("M15", 0.570, 0.548, "W"),
        ("M16", 0.520, 0.530, "ME"),
        ("M17", 0.628, 0.530, "MGY"),
        ("M18", 0.668, 0.524, "M"),
        ("M19", 0.718, 0.538, "W"),
        ("M20", 0.745, 0.504, "M"),
        ("M21", 0.505, 0.486, "MRY"),
        ("M22", 0.448, 0.480, "W"),
        ("M23", 0.595, 0.484, "MY"),
        ("M24", 0.650, 0.476, "MGY"),
        ("M25", 0.722, 0.454, "M"),
        ("M26", 0.768, 0.450, "MY"),
        ("M27", 0.525, 0.444, "M"),
        ("M28", 0.580, 0.444, "M"),
        ("M29", 0.660, 0.415, "M"),
        ("M30", 0.722, 0.414, "M"),
        ("M31", 0.765, 0.404, "M"),
        ("M32", 0.506, 0.398, "W"),
        ("M33", 0.568, 0.382, "M"),
        ("M34", 0.640, 0.398, "W"),
        ("M35", 0.678, 0.374, "W"),
        ("M36", 0.726, 0.376, "W"),
        ("M37", 0.600, 0.352, "W"),
        ("M38", 0.670, 0.312, "M"),
        # --- Far-right unassigned periphery ---
        ("F01", 0.802, 0.674, "W"),
        ("F02", 0.862, 0.650, "W"),
        ("F03", 0.892, 0.612, "W"),
        ("F04", 0.818, 0.542, "W"),
        ("F05", 0.856, 0.514, "W"),
        ("F06", 0.808, 0.468, "W"),
        ("F07", 0.868, 0.422, "W"),
        ("F08", 0.840, 0.374, "W"),
    ]


def _build_edges(nodes, ar=1.218):
    """Build deterministic realistic multi-scale network topology edges."""
    rng = np.random.default_rng(202604)
    idx = {n[0]: i for i, n in enumerate(nodes)}
    coords = np.array([[n[1] * ar, n[2]] for n in nodes])
    n_nodes = len(nodes)

    edges = {}

    def add_edge(a, b, w):
        if a == b:
            return
        ia, ib = (idx[a], idx[b]) if isinstance(a, str) else (a, b)
        if ia > ib:
            ia, ib = ib, ia
        prev = edges.get((ia, ib), 0.0)
        if w > prev:
            edges[(ia, ib)] = float(w)

    # 1. Core dense hubs matching reference image hubs
    hub_groups = [
        # Upper secretory/bridge backbone
        (["U01", "U02", "U03", "U04", "U06", "U08", "U09", "U15", "U16", "U17", "U19", "R04", "R08", "M01"], 0.62, 1.05),
        # Right upper backbone
        (["U04", "U05", "U06", "U07", "U09", "U10", "U11", "U17", "U18", "U20", "U21", "U22"], 0.48, 0.85),
        # Red cluster internal dense mesh
        (["R01", "R02", "R03", "R04", "R05", "R06", "R07", "R08", "R09", "R10", "R11", "R12", "R13", "R14", "R15", "R16", "R17", "R18", "R19", "R20"], 0.44, 1.25),
        # Blue energy core dense mesh
        (["E01", "E02", "E03", "E04", "E05", "E06", "E07", "E08", "E09", "E10", "E11", "E12", "E15", "E16", "E17", "E18", "E21", "R16", "R17", "R20"], 0.46, 1.35),
        # Magenta core dense ECM-like hub
        (["M05", "M06", "M07", "M10", "M11", "M12", "M13", "M15", "M16", "M17", "M18", "M19", "M20", "M21", "M23", "M24", "M25", "M26", "M27", "M28", "M29", "M30", "M31", "M32", "M33", "M34", "M35", "M36", "M37"], 0.36, 1.25),
        # Red-Magenta bridge
        (["R05", "R08", "R13", "R15", "R17", "R18", "R19", "R20", "M01", "M05", "M06", "M10", "M15", "M16", "M17", "M21", "M23"], 0.42, 1.15),
        # Red-Blue-Magenta central nexus
        (["R16", "R17", "R18", "R19", "R20", "E03", "E04", "E07", "E11", "E15", "M16", "M21", "M22", "M23", "M27", "M32"], 0.40, 1.05),
        # Bottom bridge
        (["E17", "E18", "E19", "E24", "B01", "B02", "B03", "B04", "B05", "B06", "B07", "B08", "B09", "B10", "B11", "B12", "M37", "M38"], 0.32, 0.85),
        # Far right bridge
        (["M04", "M08", "M09", "M14", "M19", "M20", "M25", "M26", "M30", "M31", "F01", "F02", "F03", "F04", "F05", "F06", "F07", "F08"], 0.34, 0.90),
    ]

    for grp, p_conn, max_w in hub_groups:
        for i in range(len(grp)):
            for j in range(i + 1, len(grp)):
                a, b = grp[i], grp[j]
                d = float(np.linalg.norm(coords[idx[a]] - coords[idx[b]]))
                dist_factor = np.exp(-d / 0.19)
                if rng.random() < p_conn * (0.22 + 0.88 * dist_factor):
                    w = 0.45 + rng.random() * (max_w - 0.45) * (0.45 + 0.55 * dist_factor)
                    add_edge(a, b, w)

    # 2. Ensure every node connects to its nearest 2-4 neighbors
    for i in range(n_nodes):
        dists = np.linalg.norm(coords - coords[i], axis=1)
        dists[i] = 999.0
        k = 2 if nodes[i][0][0] in ("U", "B", "F") else 4
        nn = np.argsort(dists)[:k]
        for j in nn:
            if dists[j] < 0.24:
                add_edge(i, int(j), 0.55 + rng.random() * 0.70)

    # 3. Specific crisp landmark long edges matching original visual feel
    landmarks = [
        ("U13", "U23", 1.15), ("U13", "U14", 0.90), ("U14", "R01", 0.85),
        ("U23", "R01", 0.90), ("U23", "R10", 0.75), ("U25", "E05", 0.65),
        ("U24", "U26", 0.80), ("U27", "U28", 0.75), ("U28", "U29", 0.95),
        ("U29", "E05", 0.95), ("U29", "E09", 0.80), ("U11", "U12", 0.70),
        ("U03", "R02", 0.75), ("U03", "R03", 0.90), ("U08", "U09", 1.00),
        ("U19", "M05", 0.85), ("U20", "M01", 0.75), ("U21", "U22", 0.80),
        ("U21", "M02", 0.75), ("U22", "M03", 0.70), ("E09", "E16", 1.25),
        ("E09", "E10", 1.35), ("E10", "E11", 1.30), ("E01", "E02", 1.25),
        ("E02", "E07", 1.20), ("E07", "E11", 1.15), ("E16", "E21", 1.20),
        ("E17", "E21", 1.00), ("E20", "E22", 0.65), ("E22", "E23", 0.80),
        ("E21", "E23", 0.90), ("E21", "E24", 0.85), ("E24", "B01", 0.95),
        ("B01", "B02", 0.85), ("B02", "B03", 0.75), ("B05", "B06", 0.70),
        ("B06", "M32", 0.75), ("B07", "B08", 0.75), ("B08", "B09", 0.90),
        ("B09", "B10", 0.70), ("B10", "B11", 0.65), ("B12", "B13", 0.75),
        ("M38", "B12", 0.85), ("M38", "M37", 0.85), ("M17", "M18", 1.35),
        ("M18", "M24", 1.35), ("M24", "M25", 1.30), ("M25", "M30", 1.25),
        ("M20", "M25", 1.25), ("M20", "M30", 1.10), ("M19", "M20", 1.10),
        ("M08", "M09", 0.95), ("M09", "F01", 0.80), ("F01", "F02", 0.85),
        ("F02", "F03", 0.75), ("F03", "F04", 0.70), ("F04", "F05", 0.75),
        ("F06", "F07", 0.70), ("F07", "F08", 0.75), ("M31", "F08", 0.70),
        ("R01", "R06", 1.10), ("R02", "R06", 1.05), ("R06", "R13", 1.15),
        ("R08", "R13", 1.10), ("R13", "R15", 1.10), ("R15", "R17", 1.15),
        ("R16", "R17", 1.15), ("R17", "M21", 1.10), ("R19", "M21", 1.05),
        ("M21", "M27", 1.05), ("M21", "M23", 1.15), ("M23", "M24", 1.20),
    ]
    for a, b, w in landmarks:
        add_edge(a, b, w)

    # 4. Sparse random cross-links to recreate authentic long translucent hairlines
    for _ in range(95):
        ia = int(rng.integers(0, n_nodes))
        ib = int(rng.integers(0, n_nodes))
        if ia != ib:
            d = float(np.linalg.norm(coords[ia] - coords[ib]))
            if 0.08 < d < 0.36:
                add_edge(ia, ib, 0.38 + rng.random() * 0.48)

    return [(ia, ib, w) for (ia, ib), w in edges.items()]


def _draw_pie_node(ax, cx, cy, r, slice_codes, colors, zorder=3):
    n = len(slice_codes)
    if n == 1:
        fill = colors[slice_codes[0]]
        circ = mpatches.Circle(
            (cx, cy), r,
            facecolor=fill,
            edgecolor=colors["node_border"],
            linewidth=0.95,
            zorder=zorder,
        )
        ax.add_patch(circ)
    else:
        step = 360.0 / n
        start = 90.0
        for code in slice_codes:
            wedge = mpatches.Wedge(
                (cx, cy), r,
                theta1=start, theta2=start + step,
                facecolor=colors[code],
                edgecolor=colors["node_border"],
                linewidth=0.50,
                zorder=zorder,
            )
            ax.add_patch(wedge)
            start += step
        ring = mpatches.Circle(
            (cx, cy), r,
            facecolor="none",
            edgecolor=colors["node_border"],
            linewidth=0.95,
            zorder=zorder + 0.1,
        )
        ax.add_patch(ring)


def _bboxes_overlap(b1, b2, pad_x=2.5, pad_y=1.5):
    return not (
        b1.x1 + pad_x < b2.x0
        or b2.x1 + pad_x < b1.x0
        or b1.y1 + pad_y < b2.y0
        or b2.y1 + pad_y < b1.y0
    )


def main():
    ar = 1642.0 / 1348.0  # 1.21810089
    fig = plt.figure(figsize=(10.0, 10.0 / ar), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, ar)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("equal")
    ax.axis("off")

    # Invisible near-white corner anchors to lock aspect ratio strictly under tight bbox
    ax.scatter([0.002, ar - 0.002], [0.002, 0.998], s=1.0, color="#FEFEFE", zorder=0)

    colors = _get_theme_colors()
    nodes = _build_nodes()
    edges = _build_edges(nodes, ar=ar)
    node_r = 0.0155

    # 1. Draw network edges (subtle layered gray / theme-tinted lines)
    for ia, ib, w in edges:
        x0, y0 = nodes[ia][1] * ar, nodes[ia][2]
        x1, y1 = nodes[ib][1] * ar, nodes[ib][2]
        if w >= 1.02:
            col = colors["edge_dark"]
            alpha = 0.78 if not colors["recolor"] else 0.80
            lw = 1.45 + 0.50 * (w - 1.0)
        elif w >= 0.72:
            col = colors["edge_mid"]
            alpha = 0.64 if not colors["recolor"] else 0.68
            lw = 1.00 + 0.35 * (w - 0.72)
        else:
            col = colors["edge_light"]
            alpha = 0.52 if not colors["recolor"] else 0.58
            lw = 0.74
        ax.plot([x0, x1], [y0, y1], color=col, linewidth=lw, alpha=alpha, solid_capstyle="round", zorder=1)

    # 2. Draw nodes (white, solid cluster color, or multi-slice pie charts)
    for _, xn, yn, scodes in nodes:
        _draw_pie_node(ax, xn * ar, yn, node_r, scodes, colors, zorder=3)

    # 3. Draw the 3 overlapping module circles/ellipses (native thick rings, no fill)
    ring_red = mpatches.Circle(
        (0.405 * ar, 0.690), radius=0.165,
        facecolor="none", edgecolor=colors["red_ring"], linewidth=4.0, zorder=4
    )
    ring_mag = mpatches.Circle(
        (0.650 * ar, 0.505), radius=0.206,
        facecolor="none", edgecolor=colors["mag_ring"], linewidth=4.0, zorder=4
    )
    ring_blu = mpatches.Ellipse(
        (0.270 * ar, 0.386), width=0.368 * ar, height=0.352,
        facecolor="none", edgecolor=colors["blu_ring"], linewidth=4.0, zorder=4
    )
    ax.add_patch(ring_red)
    ax.add_patch(ring_mag)
    ax.add_patch(ring_blu)

    # 4. Panel label & 3 bold module titles (Chinese-localized & domain-desensitized)
    fixed_texts = []
    t_panel = ax.text(
        0.036 * ar, 0.942, "B",
        fontsize=27, fontweight="bold", color="#111111",
        ha="left", va="top", zorder=6
    )
    t_red = ax.text(
        0.122 * ar, 0.940, "资源受限\n响应模块",
        fontsize=23.5, fontweight="bold", color=colors["red_txt"],
        ha="left", va="top", linespacing=1.18, zorder=6
    )
    t_mag = ax.text(
        0.742 * ar, 0.940, "动态迁移\n与扩散",
        fontsize=23.5, fontweight="bold", color=colors["mag_txt"],
        ha="left", va="top", linespacing=1.18, zorder=6
    )
    t_blu = ax.text(
        0.078 * ar, 0.052, "基础转换\n核心供能",
        fontsize=23.5, fontweight="bold", color=colors["blu_txt"],
        ha="left", va="bottom", linespacing=1.18, zorder=6
    )
    fixed_texts.extend([t_panel, t_red, t_mag, t_blu])

    # 5. Zero-overlap smart placement for node code labels
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    occupied = [t.get_window_extent(renderer) for t in fixed_texts]

    # Candidate relative offsets around each node circle (first matches original top-right style)
    offsets = [
        (0.014, 0.011, "left", "bottom"),
        (0.016, -0.002, "left", "center"),
        (0.014, -0.012, "left", "top"),
        (-0.014, 0.011, "right", "bottom"),
        (-0.016, -0.002, "right", "center"),
        (-0.014, -0.012, "right", "top"),
        (0.0, 0.017, "center", "bottom"),
        (0.0, -0.017, "center", "top"),
        (0.024, 0.019, "left", "bottom"),
        (0.024, -0.019, "left", "top"),
        (-0.024, 0.019, "right", "bottom"),
        (-0.024, -0.019, "right", "top"),
        (0.0, 0.028, "center", "bottom"),
        (0.0, -0.028, "center", "top"),
    ]

    # Prioritize placing dense interior labels first for best fidelity
    order = sorted(
        range(len(nodes)),
        key=lambda i: (0 if nodes[i][0][0] in ("R", "E", "M") else 1, i),
    )
    label_color = "#18181B" if not colors["recolor"] else _mix_hex(colors["red_txt"], "#18181B", 0.72)

    for i in order:
        nid, xn, yn, _ = nodes[i]
        cx, cy = xn * ar, yn
        placed_txt = None
        for dx, dy, ha, va in offsets:
            tx = np.clip(cx + dx, 0.015, ar - 0.015)
            ty = np.clip(cy + dy, 0.018, 0.982)
            txt = ax.text(
                tx, ty, nid,
                fontsize=6.0, fontweight="normal", color=label_color,
                ha=ha, va=va, zorder=5,
            )
            bb = txt.get_window_extent(renderer)
            if not any(_bboxes_overlap(bb, ob, pad_x=2.5, pad_y=1.6) for ob in occupied):
                occupied.append(bb)
                placed_txt = txt
                break
            txt.remove()
        if placed_txt is None:
            # Final fallback: try expanding radial ring cleanly without overlapping
            found = False
            for rad in (0.036, 0.046, 0.056):
                for ang in np.linspace(0, 2 * np.pi, 16, endpoint=False):
                    tx = np.clip(cx + rad * np.cos(ang), 0.018, ar - 0.018)
                    ty = np.clip(cy + rad * np.sin(ang), 0.020, 0.980)
                    ha = "left" if np.cos(ang) >= 0 else "right"
                    va = "bottom" if np.sin(ang) >= 0 else "top"
                    txt = ax.text(
                        tx, ty, nid,
                        fontsize=5.6, fontweight="normal", color=label_color,
                        ha=ha, va=va, zorder=5,
                    )
                    bb = txt.get_window_extent(renderer)
                    if not any(_bboxes_overlap(bb, ob, pad_x=2.5, pad_y=1.6) for ob in occupied):
                        occupied.append(bb)
                        found = True
                        break
                    txt.remove()
                if found:
                    break

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
