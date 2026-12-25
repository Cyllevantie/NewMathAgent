"""1:1 replication of d00519 (Nature-style UMAP panels + 76-leaf circular dendrogram).

Chinese-localized & domain-desensitized standalone pure-code Matplotlib script.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.font_manager import FontProperties
from matplotlib.patches import PathPatch
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# Color palette & theme recolor hook
# ---------------------------------------------------------------------------
DEFAULT_GROUP_COLORS = [
    "#1F77B4",  # 0: B 簇群
    "#FF7F0E",  # 1: A1 簇群
    "#2CA02C",  # 2: A2 簇群
    "#D62728",  # 3: 通道簇群
    "#9467BD",  # 4: 表层簇群
    "#8C564B",  # 5: 固有簇群
    "#E377C2",  # 6: 介质簇群
    "#BCBD22",  # 7: 支撑簇群
]

GROUP_NAMES = [
    "B 簇群",
    "A1 簇群",
    "A2 簇群",
    "通道簇群",
    "表层簇群",
    "固有簇群",
    "介质簇群",
    "支撑簇群",
]

DEFAULT_DOMAIN_COLORS = [
    "#D94E52", "#2C6B67", "#9CC9E0", "#D9D68A", "#B8A528", "#7E7A89",
    "#D4B5BA", "#1F5C59", "#E07D4F", "#6F3F63", "#2A6FA6", "#58A64E",
    "#E6B229", "#A12D40", "#4A8782", "#EC7F68", "#83548C", "#3A88CC",
    "#B07E0E", "#C94444", "#1EA69D", "#5E6E7E", "#D69B1A", "#8B60CC",
    "#2FA664", "#CC5A19", "#C5BEB0", "#2C4C6B",
]


def _resolve_colors():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cus_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if pal_env or cus_env:
        raw_pal = list(get_palette("auto"))
        if len(raw_pal) == 0:
            raw_pal = DEFAULT_GROUP_COLORS
        group_colors = [raw_pal[i % len(raw_pal)] for i in range(8)]
        if cmap_env:
            cm = plt.get_cmap(cmap_env)
            domain_colors = [matplotlib.colors.to_hex(cm(t)) for t in np.linspace(0.05, 0.95, 28)]
        else:
            cm = matplotlib.colors.LinearSegmentedColormap.from_list("pal_ext", raw_pal)
            domain_colors = [matplotlib.colors.to_hex(cm(t)) for t in np.linspace(0.03, 0.97, 28)]
    elif cmap_env:
        cm = plt.get_cmap(cmap_env)
        group_colors = [matplotlib.colors.to_hex(cm(t)) for t in np.linspace(0.08, 0.92, 8)]
        domain_colors = [matplotlib.colors.to_hex(cm(t)) for t in np.linspace(0.03, 0.97, 28)]
    else:
        group_colors = list(DEFAULT_GROUP_COLORS)
        domain_colors = list(DEFAULT_DOMAIN_COLORS)
    return group_colors, domain_colors


# ---------------------------------------------------------------------------
# Synthetic manifold point cloud matching reference UMAP geometry
# ---------------------------------------------------------------------------
def _make_lobe(rng, n, cx, cy, sx, sy, angle_deg, bend=0.0, taper=0.0):
    # Rejection-sample within tight radius for crisp Nature UMAP island edges
    u = np.empty(0)
    v = np.empty(0)
    while len(u) < n:
        batch = max(256, int((n - len(u)) * 1.35))
        ub = rng.normal(0.0, 0.85, batch)
        vb = rng.normal(0.0, 0.85, batch)
        keep = np.hypot(ub, vb) < 1.85
        u = np.concatenate([u, ub[keep]])
        v = np.concatenate([v, vb[keep]])
    u = u[:n]
    v = v[:n]
    x = u * sx
    y = v * sy * (1.0 + taper * np.clip(u, -1.4, 1.4)) + bend * (u ** 2 - 0.35)
    th = np.deg2rad(angle_deg)
    ca, sa = np.cos(th), np.sin(th)
    xr = cx + ca * x - sa * y
    yr = cy + sa * x + ca * y
    return xr, yr


def _generate_manifold_data(seed=42):
    rng = np.random.default_rng(seed)

    # Specs: (group_idx, n_pts, cx, cy, sx, sy, angle_deg, bend, taper)
    # Tight crisp islands mirroring reference negative space & silhouette 1:1
    specs = [
        # --- 0: B 簇群 (Blue) — crisp vertical oval on far left ---
        (0, 3400, -0.87, 0.13, 0.046, 0.105, 16, 0.015, 0.12),
        (0, 1500, -0.82, 0.24, 0.036, 0.062, -16, 0.01, -0.10),
        (0, 900, -0.84, 0.02, 0.032, 0.046, 25, -0.008, 0.08),
        (0, 500, -0.56, 0.72, 0.026, 0.042, 28, 0.0, 0.0),

        # --- 1: A1 簇群 (Orange) — bold compact rounded fan at upper-center ---
        (1, 6800, -0.21, 0.42, 0.098, 0.112, -14, -0.025, 0.14),
        (1, 3000, -0.12, 0.32, 0.068, 0.078, 22, 0.018, -0.12),
        (1, 1800, -0.27, 0.54, 0.056, 0.070, 34, -0.015, 0.06),
        (1, 1000, -0.06, 0.44, 0.042, 0.056, -26, 0.01, -0.08),

        # --- 2: A2 簇群 (Green) — tight kidney hugging lower-left of Orange ---
        (2, 4200, -0.40, 0.21, 0.056, 0.098, 26, 0.025, -0.14),
        (2, 2200, -0.48, 0.31, 0.042, 0.060, 42, 0.015, 0.10),
        (2, 1600, -0.32, 0.12, 0.042, 0.056, -20, -0.01, 0.12),

        # --- 3: 通道簇群 (Red) — lower-left bean, bottom splinter, central drop ---
        (3, 5600, -0.68, -0.48, 0.064, 0.112, 15, 0.028, 0.14),
        (3, 2400, -0.62, -0.39, 0.044, 0.068, -14, -0.015, -0.08),
        (3, 1200, -0.55, -0.84, 0.020, 0.058, -26, 0.008, -0.22),
        (3, 2800, 0.04, 0.03, 0.044, 0.092, -8, 0.02, 0.16),
        (3, 1100, 0.08, -0.07, 0.032, 0.056, 20, -0.012, -0.10),
        (3, 550, -0.17, -0.24, 0.022, 0.038, -32, 0.0, 0.0),

        # --- 4: 表层簇群 (Purple) — slender organic wisps & arches with clean white bays ---
        (4, 3400, -0.64, 0.50, 0.064, 0.078, -38, 0.025, 0.10),
        (4, 2400, -0.57, 0.76, 0.042, 0.072, 22, -0.018, 0.14),
        (4, 1900, -0.37, 0.70, 0.054, 0.060, -22, 0.02, -0.08),
        (4, 1100, -0.14, 0.74, 0.036, 0.068, 18, 0.016, 0.10),
        (4, 1200, 0.25, 0.71, 0.036, 0.068, -28, -0.02, -0.12),
        (4, 2600, -0.39, -0.12, 0.046, 0.092, -10, 0.016, -0.10),
        (4, 3400, -0.40, -0.40, 0.048, 0.112, 10, -0.024, 0.14),
        (4, 2200, -0.47, -0.58, 0.036, 0.078, -24, 0.016, -0.12),
        (4, 2200, -0.20, -0.50, 0.052, 0.074, 28, -0.02, 0.08),
        (4, 1600, -0.06, -0.31, 0.042, 0.064, -18, 0.016, -0.08),
        (4, 1000, 0.18, 0.12, 0.034, 0.062, -32, 0.012, 0.08),
        (4, 750, -0.71, 0.30, 0.038, 0.052, 32, -0.012, 0.10),
        (4, 1000, -0.60, -0.05, 0.036, 0.058, -28, 0.015, -0.08),
        (4, 650, -0.26, -0.66, 0.032, 0.052, 38, 0.012, 0.05),
        (4, 650, 0.43, 0.25, 0.028, 0.048, -18, 0.008, -0.10),

        # --- 5: 固有簇群 (Brown) — crisp slender ridge tucked along inner edge ---
        (5, 1600, -0.18, 0.11, 0.034, 0.072, 18, 0.014, 0.10),
        (5, 1100, -0.04, 0.21, 0.030, 0.054, -22, -0.01, -0.08),
        (5, 750, -0.27, 0.01, 0.026, 0.046, 28, 0.008, 0.0),
        (5, 650, -0.75, -0.11, 0.024, 0.044, 14, 0.008, -0.10),
        (5, 450, 0.05, 0.50, 0.025, 0.034, -30, 0.0, 0.0),

        # --- 6: 介质簇群 (Pink) — sharp vivid butterfly on right + detached wing ---
        (6, 5800, 0.58, -0.29, 0.098, 0.102, -16, 0.022, 0.12),
        (6, 2600, 0.45, -0.11, 0.048, 0.080, 24, -0.018, -0.14),
        (6, 2900, 0.65, -0.05, 0.054, 0.080, -28, 0.018, 0.12),
        (6, 2000, 0.47, -0.44, 0.050, 0.064, 34, 0.012, -0.10),
        (6, 2100, 0.72, -0.44, 0.046, 0.068, -36, -0.018, 0.16),
        (6, 1500, 0.86, -0.17, 0.034, 0.072, 36, 0.015, -0.16),
        (6, 750, 0.92, -0.25, 0.028, 0.036, -20, 0.0, 0.0),

        # --- 7: 支撑簇群 (Olive) — bold crisp angled pear at bottom-center ---
        (7, 5600, 0.07, -0.62, 0.082, 0.120, -18, -0.024, 0.15),
        (7, 2600, 0.16, -0.46, 0.054, 0.082, 26, 0.016, -0.10),
        (7, 2000, -0.02, -0.75, 0.056, 0.064, 32, 0.012, -0.12),
        (7, 1200, -0.08, -0.52, 0.038, 0.058, -32, 0.008, 0.08),
    ]

    xs, ys, groups, domains = [], [], [], []
    n_dom = 28

    for idx_s, (g, n, cx, cy, sx, sy, ang, bend, taper) in enumerate(specs):
        lx, ly = _make_lobe(rng, n, cx, cy, sx, sy, ang, bend, taper)
        # Bold distinct swirling tissue-domain patches (matching reference Tissue plot)
        sub_k = rng.integers(3, 6)
        sub_doms = rng.choice(n_dom, size=sub_k, replace=False)
        sub_cx = cx + rng.normal(0.0, sx * 0.58, sub_k)
        sub_cy = cy + rng.normal(0.0, sy * 0.58, sub_k)
        dists = (lx[:, None] - sub_cx[None, :]) ** 2 + (ly[:, None] - sub_cy[None, :]) ** 2
        noise = rng.normal(0.0, 0.0005 + 0.018 * (sx * sy), dists.shape)
        chosen = sub_doms[np.argmin(dists + noise, axis=1)]
        # Keep only delicate organic mixing along patch seams
        mix_mask = rng.random(n) < 0.06
        chosen[mix_mask] = rng.choice(sub_doms, size=mix_mask.sum())
        rim_mask = rng.random(n) < 0.02
        chosen[rim_mask] = (idx_s * 5 + rng.integers(0, n_dom, size=rim_mask.sum())) % n_dom

        xs.append(lx)
        ys.append(ly)
        groups.append(np.full(n, g, dtype=int))
        domains.append(chosen.astype(int))

    x = np.concatenate(xs)
    y = np.concatenate(ys)
    g = np.concatenate(groups)
    d = np.concatenate(domains)

    # Shuffle draw order so overlapping borders look velvety rather than hard-layered
    order = rng.permutation(len(x))
    return x[order], y[order], g[order], d[order]


# ---------------------------------------------------------------------------
# 76-leaf circular hierarchical dendrogram definition (domain-desensitized)
# ---------------------------------------------------------------------------
# Ordered CLOCKWISE starting just below 3 o'clock (-8 deg), matching reference 1:1
# Tuple: (label, group_idx)
LEAVES = [
    # Red (通道簇群, 5)
    ("E03_通道_V1", 3),
    ("E05_流径_L1", 3),
    ("E04_汇流_A1", 3),
    ("E01_主干_F3", 3),
    ("E02_支流_C4", 3),
    # Olive (支撑簇群, 21)
    ("S17_强耦_T2", 7),
    ("S18_阵耦_M1", 7),
    ("S03_基架_L1", 7),
    ("S01_基架_P16", 7),
    ("S02_基架_C7", 7),
    ("S04_基架_C9", 7),
    ("S07_基架_T21", 7),
    ("S08_基架_P5", 7),
    ("S10_基架_M5", 7),
    ("S06_基架_A5B", 7),
    ("S09_基架_C5", 7),
    ("S21_暗态_D1", 7),
    ("S19_辅态_C14", 7),
    ("S20_导态_C19", 7),
    ("S05_基架_D1", 7),
    ("S11_基架_I2", 7),
    ("S12_基架_M11", 7),
    ("S13_周态_C36", 7),
    ("S14_环态_R1", 7),
    ("S15_环态_A2", 7),
    ("S16_环态_F5", 7),
    # Pink (介质簇群, 15)
    ("M13_初噪_M8", 6),
    ("M14_微噪_C2", 6),
    ("M11_稳态_P1", 6),
    ("M12_稳态_M1X", 6),
    ("M05_单模_C14", 6),
    ("M06_单模_F3A", 6),
    ("M07_稳态_F1", 6),
    ("M10_稳态_C5L", 6),
    ("M08_稳态_N3", 6),
    ("M09_稳态_F2", 6),
    ("M15_峰态_C3", 6),
    ("M04_偏态_L4", 6),
    ("M03_检态_L3", 6),
    ("M01_检态_C9A", 6),
    ("M02_检态_C1C", 6),
    # Brown (固有簇群, 8)
    ("I03_高阈_G1", 5),
    ("I04_高阈_H1A", 5),
    ("I01_高阈_C1", 5),
    ("I02_高阈_S2", 5),
    ("I07_低阈_C6", 5),
    ("I05_低阈_S1", 5),
    ("I06_低阈_N2", 5),
    ("I09_交态_I1", 5),
    # A1 (Orange, 8) / A2 (Green, 6) / I08 (Brown, 1) — exact interleaving
    ("A1_01_初态_S4", 1),
    ("A1_02_初态_C7", 1),
    ("A2_01_初态_C7", 2),
    ("A1_03_初态_N1", 1),
    ("A1_04_导态_I6", 1),
    ("A1_08_控态_F3", 1),
    ("A2_02_效态_G1", 2),
    ("A2_05_端态_G2", 2),
    ("A2_06_联态_S10", 2),
    ("A1_05_记态_L1", 1),
    ("A1_07_效态_G1", 1),
    ("I08_固核_K1", 5),
    ("A2_04_驻态_H1A", 2),
    ("A1_06_驻态_A1", 1),
    ("A2_03_驻态_I1", 2),
    # Blue (B 簇群, 12)
    ("B10_扩态_M67", 0),
    ("B11_稳发_H2", 0),
    ("B12_稳发_A2", 0),
    ("B09_中核_R13", 0),
    ("B02_初态_T1A", 0),
    ("B04_记态_C27", 0),
    ("B07_记态_H1A", 0),
    ("B03_初态_N2", 0),
    ("B05_记态_N2", 0),
    ("B08_非典_F5", 0),
    ("B01_初态_H1", 0),
    ("B06_记态_I1", 0),
]


def _build_subtree(indices, depth_lo, depth_hi, rng):
    """Build a crisp asymmetric binary tree over contiguous leaf indices.

    Returns (angle_rad, radius, list_of_arc_and_stem_segments).
    """
    n = len(indices)
    if n == 1:
        return indices[0], 1.0, []
    if n == 2:
        lo_2 = max(0.84, min(0.95, depth_lo))
        hi_2 = max(lo_2 + 0.005, min(0.965, depth_hi))
        r_m = float(rng.uniform(lo_2, hi_2))
        return 0.5 * (indices[0] + indices[1]), r_m, [
            ("arc", r_m, indices[0], indices[1]),
            ("stem", indices[0], r_m, 1.0),
            ("stem", indices[1], r_m, 1.0),
        ]
    # Split slightly asymmetrically for organic phylogenetic look
    if n <= 4:
        k = n // 2
    else:
        lo = max(2, int(round(0.28 * n)))
        hi = min(n - 2, int(round(0.72 * n)))
        k = int(rng.integers(lo, hi + 1))
    # Subtree max merge height sits slightly below current node height
    d_lo = min(0.92, depth_lo)
    d_hi = max(d_lo + 0.01, min(0.95, depth_hi))
    r_m = float(d_lo + (d_hi - d_lo) * rng.uniform(0.08, 0.30))
    span_l = (indices[k - 1] - indices[0]) / max(1.0, indices[-1] - indices[0])
    span_r = (indices[-1] - indices[k]) / max(1.0, indices[-1] - indices[0])
    lo_l = min(0.94, r_m + (1.0 - r_m) * (0.16 + 0.48 * (1.0 - span_l)))
    lo_r = min(0.94, r_m + (1.0 - r_m) * (0.16 + 0.48 * (1.0 - span_r)))
    hi_l = max(lo_l + 0.01, min(0.965, lo_l + 0.09))
    hi_r = max(lo_r + 0.01, min(0.965, lo_r + 0.09))
    al, rl, seg_l = _build_subtree(indices[:k], lo_l, hi_l, rng)
    ar, rr, seg_r = _build_subtree(indices[k:], lo_r, hi_r, rng)
    segs = seg_l + seg_r + [
        ("arc", r_m, al, ar),
        ("stem", al, r_m, rl),
        ("stem", ar, r_m, rr),
    ]
    return 0.5 * (al + ar), r_m, segs


def _draw_polar_dendrogram(ax, group_colors):
    """Draw the 76-leaf circular dendrogram closely matching reference topology."""
    n = len(LEAVES)
    assert n == 76
    # Clockwise angles in degrees: leave a subtle gap around 3 o'clock (0 deg)
    # E03 at -8.5 deg, B06 at +9.5 deg -> total span 342 deg
    angles_deg = np.linspace(-8.5, -350.5, n)
    angles_rad = np.deg2rad(angles_deg)

    def idx_to_rad(f_idx):
        return float(np.interp(f_idx, np.arange(n), angles_rad))

    rng = np.random.default_rng(2025)

    # Exact biological/structural clade slices matching reference silhouette:
    # E: [0..5), S: [5..26), M: [26..41), I: [41..49), T+I08: [49..64), B: [64..76)
    a_E, r_E, s_E = _build_subtree(list(range(0, 5)), 0.72, 0.80, rng)
    a_S1, r_S1, s_S1 = _build_subtree(list(range(5, 7)), 0.80, 0.88, rng)
    a_S2, r_S2, s_S2 = _build_subtree(list(range(7, 26)), 0.68, 0.76, rng)
    r_S = 0.635
    a_S = 0.5 * (a_S1 + a_S2)
    s_S = s_S1 + s_S2 + [
        ("arc", r_S, a_S1, a_S2),
        ("stem", a_S1, r_S, r_S1),
        ("stem", a_S2, r_S, r_S2),
    ]
    # Join E + S (bottom-right clade)
    r_ES = 0.555
    a_ES = 0.5 * (a_E + a_S)
    s_ES = s_E + s_S + [
        ("arc", r_ES, a_E, a_S),
        ("stem", a_E, r_ES, r_E),
        ("stem", a_S, r_ES, r_S),
    ]

    # M (bottom-left clade)
    a_M1, r_M1, s_M1 = _build_subtree(list(range(26, 36)), 0.70, 0.78, rng)
    a_M2, r_M2, s_M2 = _build_subtree(list(range(36, 41)), 0.73, 0.81, rng)
    r_M = 0.625
    a_M = 0.5 * (a_M1 + a_M2)
    s_M = s_M1 + s_M2 + [
        ("arc", r_M, a_M1, a_M2),
        ("stem", a_M1, r_M, r_M1),
        ("stem", a_M2, r_M, r_M2),
    ]

    # I (left-upper clade)
    a_I, r_I, s_I = _build_subtree(list(range(41, 49)), 0.68, 0.76, rng)

    # T + I08 (top clade)
    a_T1, r_T1, s_T1 = _build_subtree(list(range(49, 60)), 0.70, 0.77, rng)
    a_T2, r_T2, s_T2 = _build_subtree(list(range(60, 64)), 0.75, 0.83, rng)
    r_T = 0.645
    a_T = 0.5 * (a_T1 + a_T2)
    s_T = s_T1 + s_T2 + [
        ("arc", r_T, a_T1, a_T2),
        ("stem", a_T1, r_T, r_T1),
        ("stem", a_T2, r_T, r_T2),
    ]

    # B (upper-right clade)
    a_B, r_B, s_B = _build_subtree(list(range(64, 76)), 0.66, 0.74, rng)

    # Deep sweeping inner arcs echoing the reference silhouette around "Non-epithelial subsets (76)"
    r_IT = 0.565
    a_IT = 0.5 * (a_I + a_T)
    s_IT = s_I + s_T + [
        ("arc", r_IT, a_I, a_T),
        ("stem", a_I, r_IT, r_I),
        ("stem", a_T, r_IT, r_T),
    ]

    r_ITB = 0.455
    a_ITB = 0.5 * (a_IT + a_B)
    s_ITB = s_IT + s_B + [
        ("arc", r_ITB, a_IT, a_B),
        ("stem", a_IT, r_ITB, r_IT),
        ("stem", a_B, r_ITB, r_B),
    ]

    r_MITB = 0.375
    a_MITB = 0.5 * (a_M + a_ITB)
    s_MITB = s_M + s_ITB + [
        ("arc", r_MITB, a_M, a_ITB),
        ("stem", a_M, r_MITB, r_M),
        ("stem", a_ITB, r_MITB, r_ITB),
    ]

    # Connect root (E+S) with (M+I+T+B) via a clean sweeping bottom-left/right arc
    r_root = 0.335
    all_segs = s_ES + s_MITB + [
        ("arc", r_root, a_ES, a_MITB),
        ("stem", a_ES, r_root, r_ES),
        ("stem", a_MITB, r_root, r_MITB),
    ]

    # Render arcs and stems in crisp publication black
    for seg in all_segs:
        if seg[0] == "arc":
            _, r_arc, i0, i1 = seg
            th0, th1 = idx_to_rad(i0), idx_to_rad(i1)
            steps = max(12, int(abs(th1 - th0) * 60))
            ths = np.linspace(th0, th1, steps)
            lw = 1.25 if r_arc < 0.60 else 1.05
            ax.plot(r_arc * np.cos(ths), r_arc * np.sin(ths),
                    color="#111111", lw=lw, solid_capstyle="butt", zorder=2)
        else:
            _, i_pos, r0, r1 = seg
            th = idx_to_rad(i_pos)
            lw = 1.20 if r0 < 0.60 else 1.00
            ax.plot([r0 * np.cos(th), r1 * np.cos(th)],
                    [r0 * np.sin(th), r1 * np.sin(th)],
                    color="#111111", lw=lw, solid_capstyle="butt", zorder=2)

    # Exact pt -> data unit conversion for crisp radial TextPath leaf labels
    fig = ax.figure
    ax_h_pt = ax.get_position().height * fig.get_size_inches()[1] * 72.0
    lim = 1.82
    pt_to_data = (2.0 * lim) / ax_h_pt
    label_pt = 7.6
    _installed = {f.name: f.fname for f in matplotlib.font_manager.fontManager.ttflist}
    _cjk_fname = next((_installed[n] for n in ("Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans") if n in _installed), None)
    fp_leaf = FontProperties(fname=_cjk_fname, size=label_pt) if _cjk_fname else FontProperties(family=["Microsoft YaHei", "DejaVu Sans"], size=label_pt)

    # Outer leaf ticks slightly extending to r = 1.02
    for i, (label, grp) in enumerate(LEAVES):
        th = angles_rad[i]
        deg = angles_deg[i]
        ax.plot([0.995 * np.cos(th), 1.018 * np.cos(th)],
                [0.995 * np.sin(th), 1.018 * np.sin(th)],
                color="#111111", lw=0.95, zorder=3)

        # Normalize angle to (-180, 180] for clean outward reading direction
        deg_norm = ((deg + 180.0) % 360.0) - 180.0
        r_txt = 1.045
        tx = r_txt * np.cos(th)
        ty = r_txt * np.sin(th)
        tp = TextPath((0.0, 0.0), label, size=label_pt, prop=fp_leaf)
        ext = tp.get_extents()
        y_mid = 0.5 * (ext.y0 + ext.y1)
        if -90.0 <= deg_norm <= 90.0:
            rot = deg_norm
            x_anchor = ext.x0
        else:
            rot = deg_norm + 180.0
            x_anchor = ext.x1
        tf = (
            Affine2D()
            .translate(-x_anchor, -y_mid)
            .scale(pt_to_data)
            .rotate_deg(rot)
            .translate(tx, ty)
            + ax.transData
        )
        patch = PathPatch(
            tp,
            transform=tf,
            facecolor=group_colors[grp],
            edgecolor="none",
            linewidth=0.0,
            zorder=4,
        )
        ax.add_patch(patch)

    # Center annotation inside the clean white cavity
    ax.text(
        0.0, 0.0, "非表层子簇\n(76)",
        color="#111111",
        fontsize=10.4,
        fontweight="normal",
        ha="center", va="center",
        linespacing=1.35,
        zorder=5,
    )

    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")


def main():
    group_colors, domain_colors = _resolve_colors()
    x, y, g, d = _generate_manifold_data(seed=42)

    # Exact aspect ratio of reference: 1582 x 1106 -> AR = 1.4304
    fig = plt.figure(figsize=(11.44, 8.00), facecolor="#FFFFFF")

    # Invisible full-canvas anchor to lock aspect ratio closely even with bbox_inches="tight"
    ax_bg = fig.add_axes([0.005, 0.005, 0.990, 0.990], frameon=False)
    ax_bg.set_xticks([])
    ax_bg.set_yticks([])
    ax_bg.plot([0.0, 1.0], [0.0, 1.0], alpha=0.0)
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)

    # --- Panel b: Top UMAP (采样域) ---
    ax_top = fig.add_axes([0.032, 0.505, 0.285, 0.398])
    c_dom = np.array(domain_colors)[d]
    ax_top.scatter(x, y, s=0.55, c=c_dom, alpha=0.70, edgecolors="none", rasterized=True)
    ax_top.set_xlim(-1.02, 1.04)
    ax_top.set_ylim(-0.96, 0.94)
    ax_top.set_aspect("equal", adjustable="box")
    ax_top.axis("off")
    fig.text(0.174, 0.908, "采样域", fontsize=11.0, ha="center", va="center", color="#111111")

    # --- Panel b: Bottom UMAP (簇群类别) ---
    ax_bot = fig.add_axes([0.032, 0.055, 0.285, 0.398])
    c_grp = np.array(group_colors)[g]
    ax_bot.scatter(x, y, s=0.55, c=c_grp, alpha=0.70, edgecolors="none", rasterized=True)
    ax_bot.set_xlim(-1.02, 1.04)
    ax_bot.set_ylim(-0.96, 0.94)
    ax_bot.set_aspect("equal", adjustable="box")
    ax_bot.axis("off")
    fig.text(0.174, 0.460, "簇群类别", fontsize=11.0, ha="center", va="center", color="#111111")

    # Legend positioned cleanly between bottom UMAP and circular tree
    handles = [
        Line2D([0], [0], marker="o", color="none", label=GROUP_NAMES[i],
               markerfacecolor=group_colors[i], markeredgecolor="none", markersize=7.4)
        for i in range(len(GROUP_NAMES))
    ]
    ax_bot.legend(
        handles=handles,
        loc="center left",
        bbox_to_anchor=(0.96, 0.48),
        frameon=False,
        fontsize=9.4,
        handletextpad=0.45,
        labelspacing=0.68,
        borderaxespad=0.0,
    )

    # --- Panel d: Circular phylogenetic dendrogram (76 leaves) ---
    box_h = 0.905
    box_w = box_h / (11.44 / 8.00)
    cx_fig, cy_fig = 0.673, 0.506
    ax_tree = fig.add_axes([cx_fig - box_w / 2.0, cy_fig - box_h / 2.0, box_w, box_h])
    _draw_polar_dendrogram(ax_tree, group_colors)

    # Panel tags matching reference uppercase/lowercase bold style
    fig.text(0.042, 0.935, "b", fontsize=15.0, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.382, 0.935, "d", fontsize=15.0, fontweight="bold", ha="left", va="top", color="#000000")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
