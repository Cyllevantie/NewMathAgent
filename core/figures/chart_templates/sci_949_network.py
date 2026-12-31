# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PatchCollection
from matplotlib.colors import to_hex, to_rgba
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Polygon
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


def _mix_hex(c1: str, c2: str, t: float) -> str:
    a = np.array(to_rgba(c1)[:3])
    b = np.array(to_rgba(c2)[:3])
    return to_hex(np.clip(a * (1.0 - t) + b * t, 0.0, 1.0))


def _resolve_colors():
    """Return palette dict; faithful grayscale by default, vivid theme when recolor env vars are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_on = bool(pal_env or custom_env or cmap_env)

    if not recolor_on:
        return {
            "recolor": False,
            "node_dark": "#858585",
            "node_dark_alt": "#8D8D8D",
            "node_light": "#EBEBEB",
            "node_edge": "#121212",
            "node_light_edge": "#262626",
            "node_text": "#0A0A0A",
            "edge_shared": "#080808",
            "edge_other": "#CFCFCF",
            "legend_sys_a": "#E60000",
            "legend_sys_b": "#0000EE",
            "legend_shared": "#080808",
            "legend_other": "#CFCFCF",
            "module_colors": None,
        }

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        cols = [to_hex(cm(v)) for v in (0.18, 0.36, 0.56, 0.74, 0.88)]
    else:
        raw = get_palette("auto")
        cols = list(raw) if len(raw) >= 5 else (list(raw) * 5)[:5]

    return {
        "recolor": True,
        "node_dark": _mix_hex(cols[0], "#FFFFFF", 0.15),
        "node_dark_alt": _mix_hex(cols[1], "#FFFFFF", 0.18),
        "node_light": _mix_hex(cols[3], "#FFFFFF", 0.65),
        "node_edge": _mix_hex(cols[0], "#000000", 0.45),
        "node_light_edge": _mix_hex(cols[2], "#000000", 0.30),
        "node_text": "#0B0B0B",
        "edge_shared": _mix_hex(cols[0], "#000000", 0.35),
        "edge_other": _mix_hex(cols[1], "#FFFFFF", 0.52),
        "legend_sys_a": cols[0],
        "legend_sys_b": cols[1],
        "legend_shared": _mix_hex(cols[0], "#000000", 0.35),
        "legend_other": _mix_hex(cols[1], "#FFFFFF", 0.52),
        "module_colors": [_mix_hex(c, "#FFFFFF", 0.22) for c in cols[:5]],
    }


def _relax_positions(pos: np.ndarray, min_dist: float = 0.098, n_iter: int = 80) -> np.ndarray:
    """Gentle deterministic repulsion to guarantee zero overlapping nodes or labels."""
    p = pos.copy().astype(float)
    orig = pos.copy().astype(float)
    n = len(p)
    for _ in range(n_iter):
        disp = np.zeros_like(p)
        for i in range(n):
            diff = p[i] - p
            dist = np.hypot(diff[:, 0], diff[:, 1])
            mask = (dist > 1e-6) & (dist < min_dist)
            if np.any(mask):
                push = (min_dist - dist[mask]) / min_dist * 0.38
                unit = diff[mask] / dist[mask, None]
                disp[i] += np.sum(unit * push[:, None], axis=0)
        # Mild anchor toward original coordinate to preserve exact topology silhouette
        disp += 0.08 * (orig - p)
        p += disp
    return p


def _build_arrow_geometry(pos, edges, r_start, r_end, head_len, head_half_w):
    """Build line shafts and triangular arrowhead polygons stopping cleanly at target borders."""
    shafts = []
    heads = []
    for u, v in edges:
        if u == v:
            continue
        p0 = pos[u]
        p1 = pos[v]
        dv = p1 - p0
        d = float(np.hypot(dv[0], dv[1]))
        if d <= r_start + r_end + head_len * 0.5:
            continue
        unit = dv / d
        perp = np.array([-unit[1], unit[0]])
        start = p0 + unit * r_start
        tip = p1 - unit * r_end
        base = tip - unit * head_len
        shafts.append([start, base])
        heads.append(Polygon([tip, base + perp * head_half_w, base - perp * head_half_w], closed=True))
    return shafts, heads


def _build_graph():
    """Construct 79-node desensitized directed topology matching the source figure."""
    # (code, x, y, is_light, module_id)
    # Neutral domain-free codes: A01..E15 across 5 functional subsystems.
    raw_nodes = [
        # Top outer arc & upper band
        ("A01", -0.78, 0.72, False, 0),  # 0: top-left major hub
        ("A02", -0.63, 0.76, False, 0),  # 1
        ("A03", -0.53, 0.83, True, 0),   # 2: light
        ("A04", -0.27, 0.80, False, 0),  # 3
        ("A05", -0.14, 0.80, False, 0),  # 4
        ("A06", 0.07, 0.76, False, 0),   # 5
        ("A07", 0.20, 0.69, False, 0),   # 6
        ("A08", 0.39, 0.70, False, 0),   # 7
        ("A09", 0.62, 0.66, False, 0),   # 8
        # Upper interior
        ("A10", -0.82, 0.61, False, 0),  # 9
        ("A11", -0.81, 0.51, False, 0),  # 10
        ("A12", -0.58, 0.59, False, 0),  # 11
        ("A13", -0.24, 0.57, True, 1),   # 12: light
        ("A14", -0.11, 0.62, False, 1),  # 13
        ("A15", -0.02, 0.52, False, 1),  # 14
        ("A16", 0.12, 0.52, False, 1),   # 15
        ("B01", 0.26, 0.58, False, 1),   # 16
        ("B02", 0.49, 0.61, False, 1),   # 17: upper-right hub
        ("B03", 0.63, 0.54, False, 1),   # 18: upper-right hub
        ("B04", 0.74, 0.46, False, 1),   # 19
        # Mid-upper
        ("B05", -0.90, 0.40, False, 1),  # 20
        ("B06", -0.73, 0.37, False, 1),  # 21
        ("B07", -0.40, 0.45, True, 1),   # 22: light
        ("B08", 0.36, 0.48, False, 1),   # 23
        ("B09", 0.42, 0.37, True, 1),    # 24: light
        ("B10", 0.77, 0.34, False, 1),   # 25
        # Middle band
        ("B11", -0.88, 0.20, False, 2),  # 26
        ("B12", -0.52, 0.25, False, 2),  # 27
        ("B13", -0.35, 0.27, False, 2),  # 28
        ("B14", -0.09, 0.31, False, 2),  # 29: central relay hub
        ("B15", 0.30, 0.23, False, 2),   # 30: right-interior hub
        ("B16", 0.48, 0.25, False, 2),   # 31
        ("C01", 0.64, 0.25, False, 2),   # 32
        # Mid-lower
        ("C02", -0.92, 0.01, False, 2),  # 33
        ("C03", -0.79, 0.06, False, 2),  # 34
        ("C04", -0.65, 0.13, False, 2),  # 35: left major hub
        ("C05", 0.56, 0.12, False, 2),   # 36: right major hub
        ("C06", 0.70, 0.11, False, 2),   # 37
        ("C07", -0.76, -0.06, True, 2),  # 38: light
        ("C08", -0.66, -0.15, False, 2), # 39
        ("C09", -0.42, -0.09, False, 2), # 40
        ("C10", 0.56, -0.04, False, 2),  # 41
        ("C11", 0.70, -0.04, True, 2),   # 42: light
        ("C12", 0.77, -0.18, False, 2),  # 43
        # Lower-mid
        ("C13", -0.87, -0.22, False, 3), # 44
        ("C14", -0.77, -0.28, False, 3), # 45
        ("C15", -0.57, -0.27, False, 3), # 46: lower-left major hub
        ("C16", 0.31, -0.13, True, 3),   # 47: light
        ("D01", 0.43, -0.24, False, 3),  # 48: right-lower hub
        ("D02", 0.62, -0.27, False, 3),  # 49
        ("D03", 0.69, -0.34, False, 3),  # 50
        ("D04", 0.77, -0.41, False, 3),  # 51
        # Lower band
        ("D05", -0.84, -0.38, True, 3),  # 52: light
        ("D06", -0.78, -0.51, False, 3), # 53
        ("D07", -0.48, -0.44, False, 3), # 54
        ("D08", -0.67, -0.53, False, 3), # 55
        ("D09", 0.21, -0.43, False, 3),  # 56
        ("D10", 0.73, -0.50, False, 3),  # 57
        ("D11", 0.61, -0.56, False, 3),  # 58
        ("D12", 0.51, -0.59, False, 3),  # 59
        ("D13", 0.44, -0.66, False, 3),  # 60
        # Bottom band
        ("D14", -0.80, -0.65, False, 4), # 61
        ("D15", -0.63, -0.65, False, 4), # 62
        ("D16", -0.49, -0.64, False, 4), # 63
        ("E01", -0.29, -0.56, False, 4), # 64
        ("E02", 0.01, -0.54, False, 4),  # 65
        ("E03", 0.27, -0.62, False, 4),  # 66
        ("E04", 0.35, -0.69, False, 4),  # 67
        ("E05", -0.51, -0.76, False, 4), # 68
        ("E06", -0.39, -0.76, False, 4), # 69
        ("E07", -0.11, -0.66, False, 4), # 70
        ("E08", 0.05, -0.70, False, 4),  # 71: bottom sunburst hub
        ("E09", 0.18, -0.72, False, 4),  # 72
        ("E10", 0.42, -0.79, False, 4),  # 73
        ("E11", -0.26, -0.78, False, 4), # 74
        ("E12", -0.35, -0.85, False, 4), # 75
        ("E13", -0.19, -0.84, False, 4), # 76
        ("E14", -0.09, -0.78, False, 4), # 77
        ("E15", 0.11, -0.84, False, 4),  # 78
    ]

    labels = [r[0] for r in raw_nodes]
    pos = np.array([[r[1], r[2]] for r in raw_nodes], dtype=float)
    is_light = np.array([r[3] for r in raw_nodes], dtype=bool)
    modules = np.array([r[4] for r in raw_nodes], dtype=int)

    pos = _relax_positions(pos, min_dist=0.106, n_iter=90)

    rng = np.random.default_rng(20260401)
    n = len(raw_nodes)

    # Structured "Shared" black directed edges matching the source's hub & sunburst features
    shared_set = set()
    def add_shared(u, v):
        if u != v:
            shared_set.add((u, v))

    # Hub 0 (top-left, like AIB)
    for v in (3, 5, 13, 15, 27, 28, 35, 40, 46, 54, 61, 68, 9, 10, 21):
        add_shared(0, v)
    for u in (1, 10, 11, 14, 15, 21, 35, 46):
        add_shared(u, 0)

    # Hub 35 (left-mid-upper, like AVE)
    for v in (46, 45, 27, 28, 30, 36, 40, 54, 61, 63, 71, 72, 13, 15, 29):
        add_shared(35, v)
    for u in (0, 21, 26, 27, 33, 34, 39, 44):
        add_shared(u, 35)

    # Hub 46 (left-mid-lower, like AVB)
    for v in (35, 27, 29, 30, 40, 54, 61, 62, 68, 69, 71, 72, 78, 15, 36):
        add_shared(46, v)
    for u in (35, 39, 45, 55, 61, 63, 68):
        add_shared(u, 46)

    # Bottom sunburst hub 71 (like RIB) - strong dense incoming ring
    for u in (65, 70, 72, 66, 67, 59, 48, 30, 29, 35, 46, 64, 63, 78, 77, 56):
        add_shared(u, 71)
    for v in (72, 66, 48, 35, 46, 61):
        add_shared(71, v)

    # Upper band relay mesh
    upper_edges = [
        (3, 4), (4, 5), (5, 6), (6, 7), (7, 17), (4, 13), (5, 13), (13, 14),
        (14, 15), (15, 16), (16, 7), (13, 15), (14, 29), (15, 29), (15, 17),
        (15, 23), (17, 18), (18, 19), (18, 25), (17, 30), (17, 36), (18, 31),
        (18, 32), (18, 36), (19, 14), (19, 15), (19, 23), (11, 13), (11, 28),
        (10, 14), (10, 21), (20, 26), (26, 33), (26, 34), (26, 44), (26, 61),
        (44, 61), (3, 13), (3, 27), (4, 14), (5, 15), (6, 15), (7, 23),
        (17, 23), (17, 25), (18, 23), (18, 28), (18, 29), (18, 30), (19, 31),
        (19, 36), (15, 18), (15, 19), (13, 35), (13, 46), (14, 40), (14, 30),
    ]
    for u, v in upper_edges:
        add_shared(u, v)

    # Right & mid-interior cross mesh
    mid_right_edges = [
        (29, 30), (29, 31), (29, 36), (29, 41), (29, 48), (29, 59), (29, 67),
        (30, 31), (30, 32), (30, 36), (30, 41), (30, 48), (30, 59), (30, 67),
        (30, 72), (30, 73), (31, 32), (31, 36), (31, 41), (31, 48), (31, 56),
        (32, 36), (32, 41), (32, 43), (32, 50), (36, 37), (36, 41), (36, 43),
        (36, 48), (36, 49), (36, 51), (36, 59), (36, 67), (36, 73), (37, 43),
        (41, 43), (41, 49), (41, 51), (41, 57), (41, 59), (48, 49), (48, 56),
        (48, 59), (48, 66), (48, 67), (48, 72), (48, 73), (48, 61), (48, 62),
        (56, 59), (56, 66), (56, 67), (56, 72), (56, 73), (57, 58), (57, 59),
        (58, 59), (59, 60), (59, 66), (59, 67), (59, 72), (59, 73), (59, 61),
        (59, 62), (66, 67), (66, 72), (66, 73), (67, 73), (72, 73), (72, 78),
        (72, 61), (72, 62), (72, 68), (72, 69), (68, 69), (69, 74), (69, 75),
        (76, 75), (76, 74), (76, 77), (76, 70), (70, 78), (64, 61), (64, 62),
        (64, 68), (64, 69), (62, 61), (63, 61), (63, 68), (63, 69), (55, 61),
        (55, 62), (54, 61), (54, 62), (54, 68), (54, 69), (45, 55), (45, 61),
        (45, 62), (40, 61), (40, 62), (40, 68), (40, 72), (40, 78), (40, 30),
        (40, 36), (40, 48), (27, 46), (27, 40), (27, 30), (27, 36), (27, 29),
        (28, 30), (28, 35), (28, 46), (28, 40), (28, 29), (28, 13), (28, 15),
        (25, 18), (25, 31), (25, 32), (25, 36), (25, 43), (25, 57),
    ]
    for u, v in mid_right_edges:
        add_shared(u, v)

    # Extra connections to outer dark nodes so every dark node participates visibly
    outer_extra = [
        (0, 1), (1, 3), (1, 11), (1, 13), (3, 14), (4, 15), (5, 16), (6, 16),
        (6, 17), (7, 16), (7, 18), (7, 8), (8, 17), (8, 18), (8, 19), (9, 10),
        (9, 11), (10, 20), (11, 27), (16, 18), (16, 23), (16, 29), (16, 30),
        (20, 21), (21, 27), (21, 35), (21, 40), (23, 25), (23, 31), (23, 36),
        (25, 37), (25, 50), (33, 26), (33, 44), (34, 45), (34, 40), (37, 41),
        (37, 49), (37, 50), (43, 49), (43, 50), (43, 51), (43, 57), (44, 45),
        (45, 53), (45, 54), (49, 50), (49, 51), (50, 51), (50, 57), (51, 57),
        (53, 55), (53, 61), (53, 62), (55, 62), (55, 63), (57, 60), (57, 67),
        (58, 60), (58, 66), (58, 73), (60, 67), (60, 73), (64, 56), (64, 65),
        (64, 66), (64, 70), (65, 66), (65, 70), (65, 72), (65, 56), (70, 72),
        (70, 77), (74, 75), (74, 77), (75, 68), (77, 78), (78, 72), (78, 65),
        (61, 69), (62, 68), (62, 70), (63, 70), (63, 74), (1, 17), (1, 29),
        (3, 35), (4, 36), (5, 46), (6, 30), (7, 36), (8, 36), (17, 46),
        (17, 54), (17, 61), (18, 40), (18, 46), (18, 54), (18, 71), (19, 40),
        (30, 46), (30, 54), (30, 61), (30, 62), (30, 68), (31, 40), (31, 46),
        (31, 54), (31, 61), (31, 64), (31, 71), (32, 46), (32, 65), (36, 40),
        (36, 46), (36, 54), (36, 61), (36, 64), (36, 65), (36, 71), (41, 46),
        (41, 64), (41, 65), (41, 71), (48, 35), (48, 46), (48, 54), (48, 64),
        (48, 65), (48, 40), (48, 27), (48, 28), (56, 35), (56, 40), (56, 46),
        (56, 29), (56, 30), (56, 27), (59, 29), (59, 30), (59, 35), (59, 46),
        (59, 40), (66, 29), (66, 35), (66, 40), (66, 46), (67, 29), (67, 35),
        (67, 40), (67, 46), (72, 29), (72, 14), (72, 15), (72, 27), (73, 15),
        (73, 29), (73, 35), (73, 46),
    ]
    for u, v in outer_extra:
        add_shared(u, v)

    # Extra long chords across the interior for authentic central weave
    dark_idx = [i for i in range(n) if not is_light[i]]
    attempts = 0
    while len(shared_set) < 330 and attempts < 1400:
        attempts += 1
        u = int(rng.choice(dark_idx))
        v = int(rng.choice(dark_idx))
        if u == v or (u, v) in shared_set or (v, u) in shared_set:
            continue
        dist = float(np.hypot(*(pos[u] - pos[v])))
        if 0.42 < dist < 1.52:
            add_shared(u, v)

    # Dense background "Other" light gray directed edges (including halos around light nodes)
    other_set = set()
    light_idx = [i for i in range(n) if is_light[i]]
    for li in light_idx:
        # Give light nodes subtle radial fans of gray edges like SIB/AVL/PVD/FLP/AVH in original
        n_fan = int(rng.integers(18, 28))
        nbrs = rng.choice(n, size=n_fan, replace=False)
        for nb in nbrs:
            nb = int(nb)
            if nb == li or (li, nb) in shared_set:
                continue
            if rng.random() < 0.55:
                other_set.add((li, nb))
            else:
                other_set.add((nb, li))

    while len(other_set) < 1050:
        u = int(rng.integers(0, n))
        v = int(rng.integers(0, n))
        if u == v or (u, v) in shared_set or (u, v) in other_set:
            continue
        dist = float(np.hypot(*(pos[u] - pos[v])))
        if dist < 1.65 or rng.random() < 0.35:
            other_set.add((u, v))

    return labels, pos, is_light, modules, list(shared_set), list(other_set)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    labels, pos, is_light, modules, shared_edges, other_edges = _build_graph()

    # Exact aspect ratio close to source 824x818 (AR=1.007)
    fig = plt.figure(figsize=(6.80, 6.75), facecolor="#FFFFFF")
    # Lock exact bounding box aspect ratio under bbox_inches="tight"
    fig.add_artist(plt.Rectangle((0.002, 0.002), 0.996, 0.996, transform=fig.transFigure,
                                 fill=False, edgecolor="#FFFFFF", linewidth=0.2, zorder=-10))

    ax = fig.add_axes([0.020, 0.100, 0.960, 0.800])
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(-1.04, 1.04)
    ax.set_ylim(-0.96, 0.95)
    ax.set_aspect("equal", adjustable="box")
    ax.set_axis_off()

    node_r = 0.044

    # Layer 1: Background "Other" light gray directed edges
    other_shafts, other_heads = _build_arrow_geometry(
        pos, other_edges, r_start=node_r * 0.95, r_end=node_r + 0.002,
        head_len=0.025, head_half_w=0.010,
    )
    if other_shafts:
        ax.add_collection(LineCollection(
            other_shafts, colors=colors["edge_other"], linewidths=0.48,
            alpha=0.80, zorder=1, capstyle="butt",
        ))
    if other_heads:
        ax.add_collection(PatchCollection(
            other_heads, facecolor=colors["edge_other"], edgecolor="none",
            alpha=0.80, zorder=1,
        ))

    # Layer 2: Foreground "Shared" bold black directed edges
    shared_shafts, shared_heads = _build_arrow_geometry(
        pos, shared_edges, r_start=node_r * 0.96, r_end=node_r + 0.001,
        head_len=0.039, head_half_w=0.0165,
    )
    if shared_shafts:
        ax.add_collection(LineCollection(
            shared_shafts, colors=colors["edge_shared"], linewidths=1.18,
            alpha=0.95, zorder=2, capstyle="butt",
        ))
    if shared_heads:
        ax.add_collection(PatchCollection(
            shared_heads, facecolor=colors["edge_shared"], edgecolor="none",
            alpha=0.98, zorder=3,
        ))

    # Layer 3: Nodes and crisp centered labels
    for i, (lab, (x, y), light, mod) in enumerate(zip(labels, pos, is_light, modules)):
        if light:
            fc = colors["node_light"]
            ec = colors["node_light_edge"]
            lw = 0.95
        elif colors["recolor"] and colors["module_colors"] is not None:
            fc = colors["module_colors"][int(mod) % len(colors["module_colors"])]
            ec = colors["node_edge"]
            lw = 1.05
        else:
            fc = colors["node_dark"] if (i % 3 != 0) else colors["node_dark_alt"]
            ec = colors["node_edge"]
            lw = 1.05

        circ = Circle((x, y), radius=node_r, facecolor=fc, edgecolor=ec, linewidth=lw, zorder=4)
        ax.add_patch(circ)
        ax.text(
            x, y - 0.001, lab,
            ha="center", va="center",
            fontsize=5.8, fontweight="bold",
            color=colors["node_text"], zorder=5,
        )

    # Legend in bottom-right pocket matching original layout
    legend_handles = [
        Line2D([0], [0], color=colors["legend_sys_a"], lw=1.6, label="系统 A 特有"),
        Line2D([0], [0], color=colors["legend_sys_b"], lw=1.6, label="系统 B 特有"),
        Line2D([0], [0], color=colors["legend_shared"], lw=1.6, label="共享连接"),
        Line2D([0], [0], color=colors["legend_other"], lw=1.2, label="其他连接"),
    ]
    leg = ax.legend(
        handles=legend_handles,
        title="连接类型",
        loc="lower right",
        bbox_to_anchor=(0.985, 0.012),
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#CCCCCC",
        framealpha=0.96,
        fontsize=8.0,
        title_fontsize=8.8,
        handlelength=1.8,
        handletextpad=0.6,
        labelspacing=0.38,
        borderpad=0.55,
    )
    leg.get_frame().set_linewidth(0.8)
    leg.set_zorder(10)

    # Title and bottom subtitle matching original vertical balance
    fig.text(0.49, 0.942, "共享连接网络", ha="center", va="center", fontsize=13.5, color="#111111")
    fig.text(0.49, 0.048, "系统 A 特有连接", ha="center", va="center", fontsize=12.5, color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
