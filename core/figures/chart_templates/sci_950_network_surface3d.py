# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb, to_hex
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


# ---------------------------------------------------------------------------
# Color helpers (exact original colors by default; full recolor hook support)
# ---------------------------------------------------------------------------
def _blend_with_white(color, weight):
    r, g, b = to_rgb(color)
    return to_hex((
        r * (1.0 - weight) + weight,
        g * (1.0 - weight) + weight,
        b * (1.0 - weight) + weight,
    ))


def _darken(color, factor):
    r, g, b = to_rgb(color)
    return to_hex((r * factor, g * factor, b * factor))


def _resolve_layer_colors():
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
        base = [to_hex(cmap(t)[:3]) for t in (0.18, 0.52, 0.84)]
        return {
            0: {"plane": _blend_with_white(base[0], 0.12), "node": _darken(base[0], 0.85), "edge": _darken(base[0], 0.78)},
            1: {"plane": _blend_with_white(base[1], 0.12), "node": _darken(base[1], 0.85), "edge": _darken(base[1], 0.78)},
            2: {"plane": _blend_with_white(base[2], 0.12), "node": _darken(base[2], 0.85), "edge": _darken(base[2], 0.78)},
        }
    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = (pal * 3)[:3]
        c0, c1, c2 = pal[0], pal[1], pal[2]
        return {
            0: {"plane": _blend_with_white(c0, 0.15), "node": _darken(c0, 0.88), "edge": _darken(c0, 0.80)},
            1: {"plane": _blend_with_white(c1, 0.15), "node": _darken(c1, 0.88), "edge": _darken(c1, 0.80)},
            2: {"plane": _blend_with_white(c2, 0.15), "node": _darken(c2, 0.88), "edge": _darken(c2, 0.80)},
        }
    # Original Nature publication palette (grassland, heathland, scrub)
    return {
        0: {"plane": "#7AB238", "node": "#508C06", "edge": "#4A8404"},  # 草地层
        1: {"plane": "#A55BF0", "node": "#8C2CE2", "edge": "#7A30C4"},  # 石楠层
        2: {"plane": "#FF9874", "node": "#F97240", "edge": "#EE7448"},  # 灌丛层
    }


# ---------------------------------------------------------------------------
# Exact isometric-parallel 3D -> 2D projection matching source 734x580 (AR=1.266)
# ---------------------------------------------------------------------------
AR = 734.0 / 580.0
W_CANVAS = AR
H_CANVAS = 1.0

# Top plane (layer 2: Scrub) corners in canvas coordinates (u, v), v upward
P00 = np.array([0.133 * W_CANVAS, (1.0 - 0.400) * H_CANVAS])  # left
P10 = np.array([0.572 * W_CANVAS, (1.0 - 0.548) * H_CANVAS])  # bottom
P01 = np.array([0.504 * W_CANVAS, (1.0 - 0.071) * H_CANVAS])  # top
VEC_S = P10 - P00
VEC_T = P01 - P00
P11 = P00 + VEC_S + VEC_T                                     # right

Z_OFF = {
    2: 0.000,   # top: 灌丛层
    1: -0.190,  # mid: 石楠层
    0: -0.380,  # bot: 草地层
}

LAYER_LABELS = {
    2: "灌丛层",
    1: "石楠层",
    0: "草地层",
}


def proj_pt(s, t, layer):
    """Map plane coordinates (s, t) on layer k -> canvas (u, v)."""
    p = P00 + s * VEC_S + t * VEC_T
    return np.array([p[0], p[1] + Z_OFF[layer]])


def fx_fy_to_st(fx, fy, layer):
    """Convert normalized source image fractions (fx, fy_topdown) on layer k to (s, t)."""
    u = fx * W_CANVAS
    v = (1.0 - fy) - Z_OFF[layer]
    d = np.array([u, v]) - P00
    mat = np.column_stack([VEC_S, VEC_T])
    st = np.linalg.solve(mat, d)
    return float(st[0]), float(st[1])


def make_marker_poly(s, t, layer, shape, scale=1.0):
    """Create a 2D polygon projected flat onto the 3D plane for crisp Nature look."""
    cx, cy = proj_pt(s, t, layer)
    # Local basis scaled to visually match tilted markers on the plane
    if shape == "oval":
        ang = np.linspace(0, 2 * np.pi, 22, endpoint=False)
        ls = 0.021 * scale * np.cos(ang)
        lt = 0.023 * scale * np.sin(ang)
    elif shape == "pent":
        ang = np.linspace(0, 2 * np.pi, 5, endpoint=False) + np.pi / 2.0
        ls = 0.020 * scale * np.cos(ang)
        lt = 0.022 * scale * np.sin(ang)
    elif shape == "tri":
        ang = np.array([0.0, 2.0 * np.pi / 3.0, 4.0 * np.pi / 3.0]) + 0.55
        ls = 0.025 * scale * np.cos(ang)
        lt = 0.028 * scale * np.sin(ang)
    elif shape == "tri_big":
        # Elongated pointer-like triangle seen in scrub lower-right hub
        pts_st = np.array([[-0.032, -0.015], [0.034, -0.012], [0.012, 0.036]]) * scale
        ls, lt = pts_st[:, 0], pts_st[:, 1]
    elif shape == "diamond":
        ang = np.array([0.0, np.pi / 2.0, np.pi, 1.5 * np.pi]) + 0.15
        ls = 0.026 * scale * np.cos(ang)
        lt = 0.028 * scale * np.sin(ang)
    elif shape == "quad":
        pts_st = np.array([[-0.018, -0.012], [0.018, -0.008], [0.015, 0.014], [-0.016, 0.011]]) * scale
        ls, lt = pts_st[:, 0], pts_st[:, 1]
    else:
        ang = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        ls = 0.020 * scale * np.cos(ang)
        lt = 0.020 * scale * np.sin(ang)

    # Project local (ls, lt) offsets using plane vectors with subtle vertical lift for crisp readability
    verts = np.zeros((len(ls), 2))
    for i in range(len(ls)):
        offset = ls[i] * VEC_S + lt[i] * VEC_T
        verts[i, 0] = cx + offset[0]
        verts[i, 1] = cy + offset[1]
    return verts


def build_network():
    """
    Build a faithful 3-layer multiplex ecological network mirroring the source figure:
      - Layer 2 (Scrub / 灌丛层)
      - Layer 1 (Heathland / 石楠层)
      - Layer 0 (Grassland / 草地层)
    Shared multiplex node IDs guarantee strictly vertical dashed inter-layer links.
    """
    # Format: node_id -> (fx_ref, fy_ref_on_scrub_layer, shape, scale, layers_present)
    # Using reference (fx, fy) on layer 2 (Scrub), shifted automatically down by 0.190 / 0.380.
    nodes = {}

    def add_shared(nid, fx, fy, shape, scale, layers):
        s, t = fx_fy_to_st(fx, fy, 2)
        nodes[nid] = (s, t, shape, scale, tuple(sorted(layers)))

    def add_layer_only(nid, fx, fy, shape, scale, layer):
        s, t = fx_fy_to_st(fx, fy, layer)
        nodes[nid] = (s, t, shape, scale, (layer,))

    # ---------------- Shared multiplex anchors (strict vertical dashed links) ----------------
    add_shared("m_left_hub",   0.348, 0.377, "oval",    1.10, [0, 1, 2])
    add_shared("m_left_up",    0.343, 0.330, "pent",    0.92, [0, 1, 2])
    add_shared("m_l_mid1",     0.398, 0.289, "pent",    0.90, [1, 2])
    add_shared("m_l_mid2",     0.409, 0.394, "pent",    0.92, [0, 1, 2])
    add_shared("m_l_bot",      0.422, 0.440, "oval",    0.95, [0, 1])
    add_shared("m_hub_top",    0.443, 0.320, "oval",    1.12, [0, 1, 2])
    add_shared("m_hub_tc",     0.456, 0.362, "pent",    0.92, [0, 1, 2])
    add_shared("m_hub_low",    0.440, 0.415, "oval",    1.05, [0, 1, 2])
    add_shared("m_c_top",      0.483, 0.366, "pent",    0.92, [0, 1, 2])
    add_shared("m_c_main",     0.500, 0.415, "oval",    1.12, [0, 1, 2])
    add_shared("m_c_sub",      0.520, 0.398, "pent",    0.88, [0, 1, 2])
    add_shared("m_c_upper",    0.517, 0.332, "pent",    0.90, [0, 1])
    add_shared("m_c_right",    0.562, 0.354, "oval",    1.08, [0, 1, 2])
    add_shared("m_c_rbot",     0.542, 0.392, "pent",    0.88, [0, 1, 2])
    add_shared("m_c_bot",      0.490, 0.454, "pent",    0.88, [0, 1])
    add_shared("m_c_bot2",     0.515, 0.448, "pent",    0.88, [1, 2])
    add_shared("m_far_oval",   0.728, 0.367, "oval",    1.05, [0, 2])  # straight Scrub <-> Grass!
    add_shared("m_bot_mid",    0.503, 0.422, "oval",    0.90, [0, 1])
    add_shared("m_top_back",   0.376, 0.360, "pent",    0.88, [0, 1])

    # ---------------- Scrub-only nodes (Layer 2) ----------------
    add_layer_only("s_ur_tri", 0.640, 0.181, "tri",     1.02, 2)
    add_layer_only("s_ur_dia", 0.642, 0.214, "diamond", 1.02, 2)
    add_layer_only("s_ur_ova", 0.668, 0.237, "oval",    1.02, 2)
    add_layer_only("s_fl1",    0.299, 0.365, "pent",    0.90, 2)
    add_layer_only("s_fl2",    0.363, 0.338, "pent",    0.86, 2)
    add_layer_only("s_u1",     0.497, 0.318, "pent",    0.90, 2)
    add_layer_only("s_r1",     0.610, 0.348, "pent",    0.92, 2)
    add_layer_only("s_r2",     0.541, 0.436, "pent",    0.92, 2)
    add_layer_only("s_r_tri",  0.562, 0.425, "tri_big", 1.25, 2)
    add_layer_only("s_b1",     0.464, 0.453, "pent",    0.88, 2)
    add_layer_only("s_b2",     0.487, 0.456, "pent",    0.88, 2)
    add_layer_only("s_b3",     0.517, 0.454, "pent",    0.88, 2)
    add_layer_only("s_m_dia",  0.713, 0.391, "quad",    0.95, 2)
    add_layer_only("s_fr_p",   0.745, 0.273, "pent",    0.92, 2)
    add_layer_only("s_fr_o",   0.748, 0.292, "oval",    1.02, 2)
    add_layer_only("s_t_mid",  0.471, 0.330, "pent",    0.88, 2)

    # ---------------- Heathland-only nodes (Layer 1) ----------------
    add_layer_only("h_fl1",    0.275, 0.568, "pent",    0.92, 1)
    add_layer_only("h_fl2",    0.279, 0.588, "pent",    0.90, 1)
    add_layer_only("h_fl3",    0.302, 0.605, "pent",    0.90, 1)
    add_layer_only("h_fl4",    0.340, 0.518, "pent",    0.92, 1)
    add_layer_only("h_fl5",    0.371, 0.494, "pent",    0.92, 1)
    add_layer_only("h_bl1",    0.398, 0.640, "oval",    1.02, 1)
    add_layer_only("h_bl2",    0.422, 0.600, "pent",    0.90, 1)
    add_layer_only("h_t1",     0.415, 0.458, "pent",    0.92, 1)
    add_layer_only("h_t2",     0.458, 0.464, "pent",    0.92, 1)
    add_layer_only("h_t3",     0.483, 0.476, "pent",    0.90, 1)
    add_layer_only("h_t4",     0.476, 0.506, "pent",    0.90, 1)
    add_layer_only("h_t5",     0.520, 0.508, "pent",    0.90, 1)
    add_layer_only("h_t6",     0.562, 0.530, "tri",     0.96, 1)
    # Right sub-cluster on Heathland (triangles, diamonds, ovals)
    add_layer_only("h_ur_tri", 0.640, 0.562, "tri",     1.00, 1)
    add_layer_only("h_ur_dia", 0.642, 0.588, "diamond", 1.00, 1)
    add_layer_only("h_ur_ova", 0.668, 0.598, "oval",    1.00, 1)
    add_layer_only("h_r1",     0.530, 0.556, "tri",     0.98, 1)
    add_layer_only("h_r2",     0.562, 0.558, "tri",     0.98, 1)
    add_layer_only("h_r3",     0.546, 0.580, "tri",     0.98, 1)
    add_layer_only("h_r4",     0.589, 0.568, "diamond", 1.02, 1)
    add_layer_only("h_r5",     0.608, 0.578, "quad",    0.85, 1)
    add_layer_only("h_r6",     0.616, 0.596, "tri",     0.96, 1)
    add_layer_only("h_r7",     0.629, 0.626, "diamond", 1.02, 1)
    add_layer_only("h_r8",     0.665, 0.600, "oval",    1.02, 1)
    add_layer_only("h_r9",     0.680, 0.622, "diamond", 1.00, 1)
    add_layer_only("h_r10",    0.665, 0.654, "oval",    1.02, 1)
    add_layer_only("h_r11",    0.720, 0.642, "tri",     0.96, 1)
    add_layer_only("h_r12",    0.675, 0.568, "diamond", 1.00, 1)
    add_layer_only("h_r13",    0.692, 0.578, "diamond", 0.98, 1)

    # ---------------- Grassland-only nodes (Layer 0) ----------------
    add_layer_only("g_fl0",    0.292, 0.688, "oval",    1.02, 0)
    add_layer_only("g_fl1",    0.291, 0.793, "pent",    0.92, 0)
    add_layer_only("g_fl2",    0.344, 0.778, "oval",    1.00, 0)
    add_layer_only("g_fl3",    0.371, 0.822, "oval",    1.05, 0)
    add_layer_only("g_fl4",    0.380, 0.785, "oval",    0.98, 0)
    add_layer_only("g_fl5",    0.409, 0.775, "pent",    0.90, 0)
    add_layer_only("g_fl6",    0.382, 0.750, "pent",    0.90, 0)
    add_layer_only("g_t1",     0.373, 0.654, "oval",    1.00, 0)
    add_layer_only("g_t2",     0.402, 0.642, "oval",    1.00, 0)
    add_layer_only("g_t3",     0.422, 0.658, "pent",    0.90, 0)
    add_layer_only("g_t4",     0.443, 0.648, "pent",    0.90, 0)
    add_layer_only("g_t5",     0.470, 0.664, "pent",    0.92, 0)
    add_layer_only("g_t6",     0.493, 0.668, "pent",    0.90, 0)
    add_layer_only("g_t7",     0.506, 0.684, "pent",    0.90, 0)
    add_layer_only("g_t8",     0.520, 0.708, "pent",    0.92, 0)
    add_layer_only("g_r1",     0.616, 0.696, "pent",    0.92, 0)
    add_layer_only("g_b1",     0.489, 0.793, "oval",    1.02, 0)
    add_layer_only("g_b2",     0.435, 0.742, "pent",    0.88, 0)
    add_layer_only("g_b3",     0.465, 0.735, "pent",    0.90, 0)
    add_layer_only("g_b4",     0.355, 0.732, "pent",    0.90, 0)
    add_layer_only("g_b5",     0.340, 0.705, "oval",    0.96, 0)
    add_layer_only("g_b6",     0.442, 0.715, "oval",    1.02, 0)
    add_layer_only("g_fr_q1",  0.737, 0.723, "quad",    0.95, 0)
    add_layer_only("g_fr_q2",  0.774, 0.738, "quad",    0.95, 0)

    # ---------------- Intra-layer edges ----------------
    edges = {2: [], 1: [], 0: []}

    # Layer 2 (Scrub)
    edges[2] = [
        ("m_left_hub", "s_fl1"), ("m_left_hub", "m_left_up"), ("m_left_hub", "s_fl2"),
        ("m_left_hub", "m_l_mid2"), ("m_left_hub", "m_hub_top"),
        ("m_l_mid1", "m_hub_top"), ("m_hub_top", "m_hub_tc"), ("m_hub_top", "s_u1"),
        ("m_hub_top", "s_t_mid"), ("m_hub_tc", "m_c_top"), ("m_hub_tc", "m_hub_low"),
        ("m_hub_low", "m_l_mid2"), ("m_hub_low", "m_c_main"), ("m_hub_low", "s_b1"),
        ("m_c_top", "m_c_right"), ("m_c_top", "m_c_main"), ("m_c_right", "s_r1"),
        ("m_c_right", "m_c_sub"), ("m_c_right", "m_c_rbot"),
        ("m_c_main", "m_c_sub"), ("m_c_main", "m_c_rbot"), ("m_c_main", "s_r2"),
        ("m_c_main", "s_r_tri"), ("m_c_main", "s_b1"), ("m_c_main", "s_b2"),
        ("m_c_main", "m_c_bot2"), ("m_c_main", "s_b3"), ("m_c_rbot", "m_c_bot2"),
        ("m_c_main", "m_hub_tc"), ("s_u1", "m_c_right"), ("m_c_top", "s_t_mid"),
        ("s_ur_tri", "s_ur_dia"), ("s_ur_dia", "s_ur_ova"),
        ("m_far_oval", "s_m_dia"),
        ("s_fr_p", "s_fr_o"),
    ]

    # Layer 1 (Heathland)
    edges[1] = [
        ("m_left_hub", "h_fl1"), ("m_left_hub", "h_fl2"), ("m_left_hub", "h_fl3"),
        ("m_left_hub", "m_left_up"), ("m_left_hub", "h_fl4"), ("m_left_hub", "m_hub_top"),
        ("m_left_hub", "m_l_mid2"), ("m_left_hub", "h_bl2"),
        ("m_l_mid1", "m_hub_top"), ("h_fl5", "m_hub_top"), ("h_t1", "m_hub_top"),
        ("h_t2", "m_hub_top"), ("h_t3", "m_hub_top"), ("h_t4", "m_hub_top"),
        ("m_hub_top", "m_c_upper"), ("m_hub_top", "m_c_top"), ("m_hub_top", "m_hub_tc"),
        ("m_hub_top", "h_t5"),
        ("m_l_mid2", "h_bl1"), ("m_l_mid2", "m_hub_low"), ("m_l_mid2", "m_l_bot"),
        ("m_hub_tc", "m_c_main"), ("m_hub_tc", "m_hub_low"), ("m_hub_low", "m_c_main"),
        ("m_c_top", "m_c_right"), ("m_c_top", "m_c_main"), ("m_c_right", "h_t6"),
        ("m_c_right", "m_c_rbot"), ("m_c_main", "m_c_bot"), ("m_c_main", "m_c_bot2"),
        ("m_c_main", "m_bot_mid"), ("m_c_main", "m_c_sub"), ("m_top_back", "m_left_hub"),
        # Right sub-cluster links
        ("h_r1", "h_r4"), ("h_r2", "h_r4"), ("h_r3", "h_r4"),
        ("h_r4", "h_r5"), ("h_r4", "h_r6"), ("h_r4", "h_ur_dia"),
        ("h_ur_tri", "h_ur_dia"), ("h_ur_dia", "h_r12"), ("h_ur_dia", "h_ur_ova"),
        ("h_ur_dia", "h_r8"), ("h_ur_dia", "h_r6"),
        ("h_r6", "h_r7"), ("h_r7", "h_r8"), ("h_r8", "h_r9"),
        ("h_r8", "h_r10"), ("h_r9", "h_r11"), ("h_r12", "h_r13"),
        ("h_r13", "h_ur_ova"), ("h_ur_ova", "h_r8"), ("h_r7", "h_r10"),
        ("m_c_right", "h_r1"), ("m_c_right", "h_r2"),
    ]

    # Layer 0 (Grassland)
    edges[0] = [
        ("m_hub_top", "g_t1"), ("m_hub_top", "g_t2"), ("m_hub_top", "g_t3"),
        ("m_hub_top", "g_t4"), ("m_hub_top", "g_t5"), ("m_hub_top", "g_t6"),
        ("m_hub_top", "g_t7"), ("m_hub_top", "g_t8"), ("m_hub_top", "m_c_upper"),
        ("m_hub_top", "m_c_right"), ("m_hub_top", "g_b6"), ("m_hub_top", "m_hub_tc"),
        ("m_hub_top", "m_hub_low"), ("m_hub_top", "g_b5"), ("m_hub_top", "g_fl0"),
        ("m_left_hub", "g_fl1"), ("m_left_hub", "g_fl2"), ("m_left_hub", "g_b4"),
        ("m_left_hub", "m_left_up"), ("m_left_hub", "m_top_back"),
        ("m_left_hub", "g_b5"), ("m_left_hub", "m_hub_top"),
        ("g_fl2", "g_fl4"), ("g_fl4", "g_fl3"), ("g_fl4", "g_fl5"), ("g_fl4", "g_fl6"),
        ("g_fl6", "m_hub_low"), ("m_hub_low", "g_b2"), ("m_hub_low", "m_l_bot"),
        ("m_hub_low", "m_l_mid2"), ("m_l_mid2", "g_fl5"), ("m_l_mid2", "g_fl2"),
        ("g_b2", "m_c_main"), ("g_b3", "m_c_main"), ("g_b3", "m_hub_top"),
        ("m_c_main", "m_c_sub"), ("m_c_main", "m_c_rbot"), ("m_c_main", "m_bot_mid"),
        ("m_c_main", "g_b1"), ("m_c_main", "m_c_bot"), ("m_c_right", "g_r1"),
        ("m_c_right", "m_c_top"), ("m_c_top", "m_c_main"), ("m_c_top", "m_hub_top"),
        ("m_c_rbot", "m_c_bot"), ("m_bot_mid", "g_b1"), ("m_c_bot", "g_b1"),
        ("g_r1", "m_c_main"), ("g_b6", "m_l_mid2"),
        # Isolated bottom-right 3-node cluster
        ("m_far_oval", "g_fr_q1"), ("m_far_oval", "g_fr_q2"),
    ]

    return nodes, edges


def draw_plane(ax, layer, facecolor, alpha, edge_lw=1.55, z_fill=1, z_edge=2):
    corners = np.array([
        proj_pt(0.0, 0.0, layer),
        proj_pt(1.0, 0.0, layer),
        proj_pt(1.0, 1.0, layer),
        proj_pt(0.0, 1.0, layer),
    ])
    poly_fill = Polygon(corners, closed=True, facecolor=facecolor, edgecolor="none", alpha=alpha, zorder=z_fill)
    poly_edge = Polygon(corners, closed=True, facecolor="none", edgecolor="#101010", linewidth=edge_lw,
                        joinstyle="miter", zorder=z_edge)
    ax.add_patch(poly_fill)
    ax.add_patch(poly_edge)


def draw_network_layer(ax, layer, nodes, edges, colors, z_edge, z_node):
    ec = colors[layer]["edge"]
    nc = colors[layer]["node"]
    # Draw intra-layer edges
    for u, v in edges[layer]:
        if u not in nodes or v not in nodes:
            continue
        su, tu, _, _, lu = nodes[u]
        sv, tv, _, _, lv = nodes[v]
        if layer not in lu or layer not in lv:
            continue
        p1 = proj_pt(su, tu, layer)
        p2 = proj_pt(sv, tv, layer)
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]],
                color=ec, linewidth=1.22, alpha=0.88, solid_capstyle="round", zorder=z_edge)

    # Draw node polygons projected onto plane
    for nid, (s, t, shape, scale, layers) in nodes.items():
        if layer not in layers:
            continue
        verts = make_marker_poly(s, t, layer, shape, scale)
        patch = Polygon(
            verts, closed=True, facecolor=nc, edgecolor="#111111",
            linewidth=0.92, joinstyle="round", zorder=z_node
        )
        ax.add_patch(patch)


def draw_interlayer_links(ax, nodes, z_base):
    """Draw crisp vertical dashed links between matching multiplex nodes."""
    for nid, (s, t, shape, scale, layers) in nodes.items():
        if len(layers) < 2:
            continue
        p_lo = proj_pt(s, t, layers[0])
        p_hi = proj_pt(s, t, layers[-1])
        ax.plot(
            [p_lo[0], p_hi[0]], [p_lo[1], p_hi[1]],
            color="#1A1A1A", linewidth=0.92, linestyle=(0, (3.0, 2.2)),
            alpha=0.80, zorder=z_base
        )

    # Extra vertical dashed links connecting Scrub upper-right trio to Heathland right sub-cluster
    for s_id, h_id in (("s_ur_tri", "h_ur_tri"), ("s_ur_dia", "h_ur_dia"), ("s_ur_ova", "h_ur_ova")):
        if s_id in nodes and h_id in nodes:
            ss, ts, _, _, _ = nodes[s_id]
            sh, th, _, _, _ = nodes[h_id]
            p_hi = proj_pt(ss, ts, 2)
            p_lo = proj_pt(sh, th, 1)
            ax.plot(
                [p_lo[0], p_hi[0]], [p_lo[1], p_hi[1]],
                color="#1A1A1A", linewidth=0.92, linestyle=(0, (3.0, 2.2)),
                alpha=0.80, zorder=z_base
            )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_layer_colors()
    nodes, edges = build_network()

    fig = plt.figure(figsize=(7.34, 5.80), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, W_CANVAS)
    ax.set_ylim(0.0, H_CANVAS)
    ax.set_aspect("equal")
    ax.axis("off")

    # Invisible corner anchors to lock exact AR=1.266 under bbox_inches="tight"
    ax.scatter([0.002, W_CANVAS - 0.002], [0.002, H_CANVAS - 0.002], s=0.2, alpha=0.0, edgecolors="none")

    # Painter's algorithm bottom -> middle -> top with translucent planes
    # Layer 0: Grassland (bottom)
    draw_plane(ax, 0, colors[0]["plane"], alpha=0.47, edge_lw=1.50, z_fill=1, z_edge=2)
    draw_network_layer(ax, 0, nodes, edges, colors, z_edge=3, z_node=4)

    # Layer 1: Heathland (middle)
    draw_plane(ax, 1, colors[1]["plane"], alpha=0.40, edge_lw=1.50, z_fill=5, z_edge=6)
    draw_network_layer(ax, 1, nodes, edges, colors, z_edge=7, z_node=8)

    # Layer 2: Scrub (top)
    draw_plane(ax, 2, colors[2]["plane"], alpha=0.41, edge_lw=1.50, z_fill=9, z_edge=10)

    # Vertical dashed inter-layer lines pass crisply through translucent planes, beneath Scrub nodes
    draw_interlayer_links(ax, nodes, z_base=11)

    # Scrub intra-layer network sits cleanly on top of the top plane & dashed line endpoints
    draw_network_layer(ax, 2, nodes, edges, colors, z_edge=12, z_node=13)

    # Subtle crisp outer frame pass so front corners remain super sharp over translucent fills
    for lyr, ze in ((0, 2.2), (1, 6.2), (2, 10.2)):
        draw_plane(ax, lyr, "none", alpha=0.0, edge_lw=1.40, z_fill=ze - 0.1, z_edge=ze)

    # Top-left bold panel label "d"
    ax.text(
        0.052 * W_CANVAS, (1.0 - 0.118) * H_CANVAS, "d",
        fontsize=22, fontweight="bold", color="#000000",
        ha="left", va="center", fontfamily="DejaVu Sans", zorder=20
    )

    # Left layer labels aligned cleanly beside each lower-left plane edge
    label_positions = {
        2: (0.048 * W_CANVAS, (1.0 - 0.438) * H_CANVAS),
        1: (0.048 * W_CANVAS, (1.0 - 0.630) * H_CANVAS),
        0: (0.048 * W_CANVAS, (1.0 - 0.822) * H_CANVAS),
    }
    for lyr, (lx, ly) in label_positions.items():
        ax.text(
            lx, ly, LAYER_LABELS[lyr],
            fontsize=14.8, fontweight="normal", color="#111111",
            ha="left", va="center", zorder=20
        )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
