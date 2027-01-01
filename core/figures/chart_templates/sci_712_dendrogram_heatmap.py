# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import numpy as np
from scipy.cluster.hierarchy import dendrogram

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


def _resolve_styles():
    """Return (cmap_heat, cmap_hex, dendro_color, arrow_face, arrow_edge)."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    # Exact default reference diverging colormap (deep blue -> white -> salmon -> deep crimson)
    ref_heat_colors = [
        (0.00, "#022E63"),
        (0.14, "#156499"),
        (0.28, "#60A6CE"),
        (0.42, "#C8E1EC"),
        (0.50, "#F5F5F5"),
        (0.58, "#FADCCF"),
        (0.72, "#EA936B"),
        (0.84, "#C64538"),
        (0.93, "#8C1830"),
        (1.00, "#49061D"),
    ]
    cmap_heat = mcolors.LinearSegmentedColormap.from_list("ref_div", ref_heat_colors, N=256)
    cmap_hex = plt.get_cmap("viridis")
    dendro_color = "#2C7BB6"
    arrow_face = "#262626"
    arrow_edge = "#000000"

    if env_cmap:
        cmap_heat = plt.get_cmap(env_cmap)
        cmap_hex = plt.get_cmap(env_cmap)
        dendro_color = mcolors.to_hex(cmap_heat(0.85))
        arrow_face = mcolors.to_hex(cmap_heat(0.20))
    elif env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) >= 3:
            cmap_heat = mcolors.LinearSegmentedColormap.from_list(
                "pal_div", [pal[0], "#F5F5F5", pal[1]], N=256
            )
            cmap_hex = mcolors.LinearSegmentedColormap.from_list(
                "pal_seq", [pal[0], pal[min(2, len(pal) - 1)], pal[1]], N=256
            )
            dendro_color = pal[0]
            arrow_face = pal[1]
        elif len(pal) >= 2:
            cmap_heat = mcolors.LinearSegmentedColormap.from_list(
                "pal_div", [pal[0], "#F5F5F5", pal[1]], N=256
            )
            cmap_hex = mcolors.LinearSegmentedColormap.from_list(
                "pal_seq", [pal[0], pal[1]], N=256
            )
            dendro_color = pal[0]
            arrow_face = pal[1]

    return cmap_heat, cmap_hex, dendro_color, arrow_face, arrow_edge


def _build_heatmap_data(rng):
    """Synthesize 14 x N matrix matching the block & streak structure of the reference figure."""
    seg_names = [
        "A1", "A2", "A3",
        "B1", "B2", "B3", "B4",
        "C1", "C2",
        "D1", "D2", "D3", "D4",
        "E1", "E2", "E3",
        "F1", "F2", "X",
    ]
    seg_widths = [
        98, 68, 58,
        88, 62, 60, 58,
        92, 66,
        46, 39, 40, 40,
        25, 25, 19,
        28, 36, 52,
    ]
    row_labels = [
        "工况A", "工况B", "工况C", "工况D", "工况E", "工况F",
        "亚型T", "亚型B", "节点C", "节点M", "簇群R", "簇群B",
        "模式1", "模式2",
    ]

    bounds = np.cumsum([0] + seg_widths)
    total_cols = int(bounds[-1])
    n_rows = len(row_labels)
    mat = np.zeros((n_rows, total_cols), dtype=float)

    def _seg(name):
        i = seg_names.index(name)
        return bounds[i], bounds[i + 1]

    def _add_seg(r, name, val, noise=0.025, grad=0.0, frac=(0.0, 1.0)):
        a, b = _seg(name)
        s = a + int(round((b - a) * frac[0]))
        e = a + int(round((b - a) * frac[1]))
        if e <= s:
            return
        w = e - s
        base = np.full(w, val, dtype=float)
        if grad != 0.0:
            base += np.linspace(-grad, grad, w)
        # Smooth vertical streak texture along genomic coordinate
        raw = rng.normal(0.0, noise, w)
        if w >= 5:
            ker = np.array([0.15, 0.22, 0.26, 0.22, 0.15])
            smooth = np.convolve(raw, ker, mode="same")
        else:
            smooth = raw
        mat[r, s:e] = base + smooth + rng.normal(0.0, noise * 0.45, w)

    # Subtle baseline noise across all cells
    mat += rng.normal(0.0, 0.012, size=mat.shape)

    # Row 0 (LUCA -> 工况A)
    _add_seg(0, "A1", -0.09, 0.04, grad=0.07)
    _add_seg(0, "A2", -0.03, 0.03)
    _add_seg(0, "A3", 0.13, 0.04, grad=-0.04)
    _add_seg(0, "B1", -0.22, 0.05, grad=0.06)
    _add_seg(0, "B2", 0.02, 0.025)
    _add_seg(0, "B3", -0.05, 0.03)
    _add_seg(0, "B4", 0.14, 0.04, grad=0.03)
    _add_seg(0, "C1", -0.08, 0.035)
    _add_seg(0, "C2", 0.06, 0.03)
    _add_seg(0, "D1", -0.04, 0.03)
    _add_seg(0, "D2", -0.05, 0.04)
    _add_seg(0, "D3", -0.06, 0.03)
    _add_seg(0, "D4", -0.28, 0.05, grad=0.04)
    _add_seg(0, "E1", 0.05, 0.03)
    _add_seg(0, "E2", 0.03, 0.025)
    _add_seg(0, "E3", 0.11, 0.035)
    _add_seg(0, "F1", 0.11, 0.04)
    _add_seg(0, "F2", 0.25, 0.045, grad=-0.02)
    _add_seg(0, "X", -0.14, 0.03)

    # Row 1 (MAM -> 工况B)
    _add_seg(1, "A1", -0.08, 0.035, grad=0.05)
    _add_seg(1, "A2", -0.12, 0.05, grad=-0.04)
    _add_seg(1, "A3", 0.13, 0.04, grad=-0.05)
    _add_seg(1, "B1", -0.29, 0.045, grad=0.04)
    _add_seg(1, "B2", -0.10, 0.03)
    _add_seg(1, "B3", -0.10, 0.03)
    _add_seg(1, "B4", 0.19, 0.045, grad=-0.04)
    _add_seg(1, "C1", -0.11, 0.035, grad=0.03)
    _add_seg(1, "C2", 0.08, 0.03)
    _add_seg(1, "D1", -0.20, 0.04, grad=0.05)
    _add_seg(1, "D2", -0.16, 0.05, grad=0.07)
    _add_seg(1, "D3", -0.02, 0.02)
    _add_seg(1, "D4", -0.05, 0.03)
    _add_seg(1, "E1", 0.13, 0.04, grad=0.04)
    _add_seg(1, "E2", 0.02, 0.02)
    _add_seg(1, "E3", 0.10, 0.03)
    _add_seg(1, "F1", 0.13, 0.035)
    _add_seg(1, "F2", 0.24, 0.04)
    _add_seg(1, "X", -0.17, 0.035)

    # Row 2 (GLIO -> 工况C)
    _add_seg(2, "A1", -0.03, 0.025)
    _add_seg(2, "A2", 0.15, 0.02, grad=-0.02)
    _add_seg(2, "A3", 0.15, 0.025, grad=-0.02)
    _add_seg(2, "B1", -0.11, 0.03, frac=(0.0, 0.26))
    _add_seg(2, "B1", 0.13, 0.02, frac=(0.56, 1.0))
    _add_seg(2, "B2", 0.09, 0.025, frac=(0.0, 0.30))
    _add_seg(2, "B2", -0.11, 0.02, frac=(0.74, 0.88))
    _add_seg(2, "B2", 0.13, 0.02, frac=(0.88, 1.0))
    _add_seg(2, "B3", -0.01, 0.015)
    _add_seg(2, "B4", 0.02, 0.02)
    _add_seg(2, "C1", 0.12, 0.025, frac=(0.76, 0.90))
    _add_seg(2, "C2", 0.26, 0.02, grad=0.03)
    _add_seg(2, "D1", 0.01, 0.015)
    _add_seg(2, "D2", -0.22, 0.04, frac=(0.0, 0.20))
    _add_seg(2, "D2", 0.12, 0.025, frac=(0.24, 1.0))
    _add_seg(2, "D3", -0.02, 0.02)
    _add_seg(2, "D4", -0.11, 0.025)
    _add_seg(2, "E1", 0.09, 0.025)
    _add_seg(2, "E2", 0.03, 0.02)
    _add_seg(2, "E3", 0.08, 0.02)
    _add_seg(2, "F1", 0.04, 0.025)
    _add_seg(2, "F2", 0.07, 0.03, frac=(0.0, 0.48))
    _add_seg(2, "F2", -0.11, 0.025, frac=(0.48, 0.62))
    _add_seg(2, "X", -0.02, 0.02)

    # Row 3 (CCA -> 工况D)
    _add_seg(3, "A1", 0.06, 0.035, frac=(0.0, 0.45))
    _add_seg(3, "A2", 0.03, 0.025)
    _add_seg(3, "A3", 0.13, 0.04)
    _add_seg(3, "B1", -0.21, 0.04, grad=0.03)
    _add_seg(3, "B2", -0.20, 0.04)
    _add_seg(3, "B3", 0.08, 0.04, grad=-0.04)
    _add_seg(3, "B4", 0.09, 0.045)
    _add_seg(3, "C1", 0.07, 0.04)
    _add_seg(3, "C1", 0.25, 0.03, frac=(0.39, 0.46))
    _add_seg(3, "C2", 0.01, 0.02)
    _add_seg(3, "D1", 0.04, 0.025)
    _add_seg(3, "D2", -0.23, 0.04, frac=(0.0, 0.16))
    _add_seg(3, "D3", 0.14, 0.035)
    _add_seg(3, "D4", -0.02, 0.02)
    _add_seg(3, "E1", 0.08, 0.035)
    _add_seg(3, "E2", 0.02, 0.02)
    _add_seg(3, "E3", 0.06, 0.03)
    _add_seg(3, "F1", 0.16, 0.04)
    _add_seg(3, "F2", 0.14, 0.045)
    _add_seg(3, "X", -0.06, 0.03)

    # Row 4 (PANC -> 工况E)
    _add_seg(4, "A1", -0.03, 0.025)
    _add_seg(4, "A2", 0.11, 0.04, grad=-0.04)
    _add_seg(4, "A3", 0.04, 0.03)
    _add_seg(4, "B1", -0.06, 0.03)
    _add_seg(4, "B2", -0.04, 0.025)
    _add_seg(4, "B3", 0.14, 0.04)
    _add_seg(4, "B4", 0.17, 0.045, grad=-0.03)
    _add_seg(4, "C1", -0.01, 0.02)
    _add_seg(4, "C2", -0.14, 0.03)
    _add_seg(4, "D1", -0.13, 0.03)
    _add_seg(4, "D2", -0.17, 0.04, grad=0.05)
    _add_seg(4, "D3", -0.05, 0.025)
    _add_seg(4, "D4", -0.12, 0.03)
    _add_seg(4, "E1", 0.04, 0.03)
    _add_seg(4, "E2", 0.04, 0.025)
    _add_seg(4, "E3", 0.03, 0.02)
    _add_seg(4, "F1", 0.25, 0.045)
    _add_seg(4, "F2", 0.21, 0.04)
    _add_seg(4, "X", -0.13, 0.035)

    # Row 5 (OSA -> 工况F)
    _add_seg(5, "A1", -0.22, 0.045, grad=0.07)
    _add_seg(5, "A2", -0.07, 0.035)
    _add_seg(5, "A3", 0.09, 0.035)
    _add_seg(5, "B1", -0.15, 0.045)
    _add_seg(5, "B2", -0.06, 0.035)
    _add_seg(5, "B3", 0.05, 0.035)
    _add_seg(5, "B4", 0.14, 0.04)
    _add_seg(5, "C1", 0.12, 0.035, frac=(0.0, 0.45))
    _add_seg(5, "C1", -0.09, 0.03, frac=(0.45, 1.0))
    _add_seg(5, "C2", 0.03, 0.025)
    _add_seg(5, "D1", -0.13, 0.04, grad=-0.04)
    _add_seg(5, "D2", -0.32, 0.05, frac=(0.0, 0.22))
    _add_seg(5, "D2", -0.14, 0.035, frac=(0.22, 1.0))
    _add_seg(5, "D3", -0.08, 0.03)
    _add_seg(5, "D4", -0.10, 0.035)
    _add_seg(5, "E1", 0.05, 0.03)
    _add_seg(5, "E2", 0.02, 0.025)
    _add_seg(5, "E3", 0.07, 0.03)
    _add_seg(5, "F1", 0.19, 0.04)
    _add_seg(5, "F2", 0.28, 0.045, grad=0.08)
    _add_seg(5, "X", -0.08, 0.03)

    # Row 6 (LYM_T -> 亚型T) — prominent deep crimson F2 block
    _add_seg(6, "A1", -0.06, 0.035, frac=(0.0, 0.50))
    _add_seg(6, "A1", 0.07, 0.035, frac=(0.50, 1.0))
    _add_seg(6, "A2", -0.05, 0.03, frac=(0.0, 0.55))
    _add_seg(6, "A2", 0.11, 0.04, frac=(0.65, 1.0))
    _add_seg(6, "A3", 0.03, 0.025)
    _add_seg(6, "B1", -0.07, 0.03)
    _add_seg(6, "B2", -0.02, 0.025)
    _add_seg(6, "B3", 0.09, 0.035)
    _add_seg(6, "B4", 0.03, 0.025)
    _add_seg(6, "C1", -0.07, 0.03, frac=(0.0, 0.50))
    _add_seg(6, "C2", -0.06, 0.03)
    _add_seg(6, "D1", -0.04, 0.025)
    _add_seg(6, "D2", -0.21, 0.04, frac=(0.0, 0.16))
    _add_seg(6, "D3", -0.02, 0.02)
    _add_seg(6, "D4", -0.03, 0.02)
    _add_seg(6, "E1", 0.02, 0.025)
    _add_seg(6, "E2", 0.25, 0.05, frac=(0.74, 1.0))
    _add_seg(6, "E3", 0.05, 0.025)
    _add_seg(6, "F1", 0.10, 0.035)
    _add_seg(6, "F2", 0.43, 0.04, grad=0.05)
    _add_seg(6, "X", 0.04, 0.03)

    # Row 7 (LYM_B -> 亚型B)
    _add_seg(7, "A3", 0.07, 0.03, grad=0.04)
    _add_seg(7, "B2", -0.05, 0.03, grad=-0.03)
    _add_seg(7, "B3", 0.06, 0.03)
    _add_seg(7, "C1", 0.04, 0.025)
    _add_seg(7, "D2", -0.24, 0.04, frac=(0.0, 0.14))
    _add_seg(7, "F2", 0.06, 0.03)
    _add_seg(7, "X", 0.09, 0.035, grad=0.03)

    # Row 8 (cMCT -> 节点C)
    _add_seg(8, "A1", -0.03, 0.02)
    _add_seg(8, "B1", -0.04, 0.025)
    _add_seg(8, "C1", -0.04, 0.025)
    _add_seg(8, "D2", -0.07, 0.03, frac=(0.0, 0.2))
    _add_seg(8, "F2", 0.05, 0.02)

    # Row 9 (MEN -> 节点M) — faint solid peach wash across B1-B2
    _add_seg(9, "B1", 0.055, 0.012)
    _add_seg(9, "B2", 0.052, 0.012)
    _add_seg(9, "X", 0.025, 0.015, frac=(0.1, 0.4))

    # Row 10 (CRC -> 簇群R) — faint peach A1, distinct peach F1
    _add_seg(10, "A1", 0.05, 0.015)
    _add_seg(10, "F1", 0.09, 0.02)

    # Row 11 (BCC -> 簇群B)
    _add_seg(11, "A1", 0.05, 0.025, grad=0.03)
    _add_seg(11, "A2", 0.07, 0.025)
    _add_seg(11, "B1", -0.05, 0.02)
    _add_seg(11, "B3", 0.08, 0.03)
    _add_seg(11, "B4", 0.09, 0.03)
    _add_seg(11, "C1", 0.06, 0.025)
    _add_seg(11, "C2", 0.07, 0.025)
    _add_seg(11, "D2", -0.19, 0.035, frac=(0.0, 0.16))
    _add_seg(11, "D3", -0.06, 0.025)
    _add_seg(11, "D4", -0.09, 0.03)
    _add_seg(11, "F1", 0.08, 0.025)
    _add_seg(11, "F2", 0.21, 0.035)
    _add_seg(11, "X", -0.06, 0.025)

    # Row 12 (oSCC -> 模式1)
    _add_seg(12, "A1", -0.09, 0.03)
    _add_seg(12, "A2", -0.03, 0.02)
    _add_seg(12, "A3", 0.11, 0.035, frac=(0.0, 0.35))
    _add_seg(12, "B1", -0.06, 0.025)
    _add_seg(12, "B2", -0.05, 0.02)
    _add_seg(12, "B4", 0.05, 0.025)
    _add_seg(12, "C2", 0.07, 0.025)
    _add_seg(12, "D1", -0.05, 0.025)
    _add_seg(12, "D2", -0.27, 0.04, frac=(0.0, 0.18))
    _add_seg(12, "D2", -0.08, 0.03, frac=(0.18, 1.0))
    _add_seg(12, "D3", -0.08, 0.025)
    _add_seg(12, "D4", -0.13, 0.03)
    _add_seg(12, "F1", 0.07, 0.025)
    _add_seg(12, "F2", 0.27, 0.04, grad=0.04)
    _add_seg(12, "X", -0.08, 0.025)

    # Row 13 (cSCC -> 模式2)
    _add_seg(13, "A1", -0.07, 0.03, grad=-0.04)
    _add_seg(13, "A2", 0.03, 0.02)
    _add_seg(13, "A3", 0.06, 0.025)
    _add_seg(13, "B1", -0.04, 0.02)
    _add_seg(13, "B2", -0.05, 0.02)
    _add_seg(13, "B4", 0.04, 0.025)
    _add_seg(13, "C2", 0.06, 0.025)
    _add_seg(13, "D1", -0.04, 0.02)
    _add_seg(13, "D2", -0.22, 0.04, frac=(0.0, 0.16))
    _add_seg(13, "D2", -0.06, 0.025, frac=(0.16, 1.0))
    _add_seg(13, "D3", -0.06, 0.025)
    _add_seg(13, "D4", -0.11, 0.03)
    _add_seg(13, "F1", 0.07, 0.025)
    _add_seg(13, "F2", 0.26, 0.04, grad=0.04)
    _add_seg(13, "X", -0.07, 0.025)

    # Sharpen vertical chromosome-boundary contrast subtly and clip
    mat = np.clip(mat, -0.5, 0.5)
    return mat, row_labels, seg_names, bounds


def _build_reference_linkage():
    """Exact valid linkage matrix matching the hierarchical tree topology in Panel A.

    Leaves are ordered top-to-bottom as [0..13], corresponding to dendrogram leaf ids [13..0].
    """
    # Map top-to-bottom visual index i (0=top, 13=bottom) to leaf id = 13 - i
    # Merges bottom-up in strictly increasing distance order
    # Cluster ids 14..26:
    L = lambda r: 13 - r  # row index -> leaf id
    Z = np.array([
        [L(9),  L(10), 0.16, 2],   # 14: (9, 10)
        [L(8),  14,    0.20, 3],   # 15: (8, (9,10))
        [L(12), L(13), 0.34, 2],   # 16: (12, 13)
        [L(11), 16,    0.46, 3],   # 17: (11, (12,13))
        [L(7),  15,    0.48, 4],   # 18: (7, (8,(9,10)))
        [18,    17,    0.66, 7],   # 19: (7..10, 11..13)
        [L(3),  L(4),  0.68, 2],   # 20: (3, 4)
        [L(6),  19,    0.72, 8],   # 21: (6, 7..13)
        [L(5),  21,    0.77, 9],   # 22: (5, 6..13)
        [L(0),  L(1),  0.80, 2],   # 23: (0, 1)
        [20,    22,    0.85, 11],  # 24: ((3,4), 5..13)
        [L(2),  24,    0.90, 12],  # 25: (2, 3..13)
        [23,    25,    0.98, 14],  # 26: ((0,1), 2..13)
    ], dtype=float)
    return Z


def _build_hexbin_data(rng):
    """Synthesize classic L-shaped tradeoff scatter matching Panel B hexbin counts."""
    xs = []
    ys = []

    # High-density origin core (peaks ~80 in the (0,0) bin)
    xs.append(np.zeros(72))
    ys.append(np.zeros(72))
    xs.append(rng.exponential(2.6, 150))
    ys.append(rng.exponential(2.4, 150))

    # Moderate density along the upper-left corner
    xs.append(rng.exponential(8.0, 115))
    ys.append(rng.exponential(5.5, 115))

    # Horizontal arm along low Y (high X up to ~55)
    hx = rng.uniform(5, 56, 85)
    hy = np.abs(rng.normal(3.5, 4.5, 85))
    xs.append(hx)
    ys.append(hy)

    # Vertical arm along low X (high Y up to ~80)
    vx = np.abs(rng.normal(2.2, 3.0, 68))
    vy = rng.uniform(8, 76, 68)
    xs.append(vx)
    ys.append(vy)

    # Sparse inner-elbow points
    xs.append(np.array([15, 18, 22, 24, 19, 10, 11, 8, 6, 14, 28, 34, 41, 48, 52]))
    ys.append(np.array([16, 22, 14, 23, 12, 28, 35, 42, 62, 69, 9, 11, 7, 10, 14]))

    # Distinct far outliers matching reference positions
    out_x = np.array([66, 69, 76, 88, 108, 118, 13, 4, 0, 3, 0])
    out_y = np.array([12, 16, 2, 2, 6, 2, 70, 83, 88, 185, 224])
    xs.append(out_x)
    ys.append(out_y)

    x = np.clip(np.concatenate(xs), 0, 120)
    y = np.clip(np.concatenate(ys), 0, 228)
    return x, y


def _add_curved_double_arrow(ax, face_color, edge_color):
    """Draw a smooth symmetric double-headed curved arrow in isotropic screen aspect."""
    fig = ax.figure
    fw, fh = fig.get_size_inches()
    bbox = ax.get_position()
    aw = bbox.width * fw
    ah = bbox.height * fh

    # Work in inches inside the axes (0..aw, 0..ah) so the circular arc & arrowheads are never skewed
    cx = 0.78 * aw
    cy = 0.25 * ah
    r_mid = 0.48 * min(aw, ah)
    half_w = 0.032 * min(aw, ah)

    # Start near bottom-left pointing downward, end near top-right pointing rightward
    th_start = np.deg2rad(176)
    th_end = np.deg2rad(84)

    head_len = 0.23
    head_half_w = 0.088 * min(aw, ah)

    th_shaft_start = th_start - head_len
    th_shaft_end = th_end + head_len

    thetas_out = np.linspace(th_shaft_start, th_shaft_end, 48)
    thetas_in = thetas_out[::-1]

    r_out = r_mid + half_w
    r_in = r_mid - half_w

    def _to_axes(x_in, y_in):
        return (x_in / aw, y_in / ah)

    pts = []
    # Start arrowhead tip (pointing along +theta, i.e., nearly straight down)
    pts.append(_to_axes(cx + r_mid * np.cos(th_start), cy + r_mid * np.sin(th_start)))
    pts.append(_to_axes(cx + (r_mid + head_half_w) * np.cos(th_shaft_start),
                        cy + (r_mid + head_half_w) * np.sin(th_shaft_start)))
    for th in thetas_out:
        pts.append(_to_axes(cx + r_out * np.cos(th), cy + r_out * np.sin(th)))
    pts.append(_to_axes(cx + (r_mid + head_half_w) * np.cos(th_shaft_end),
                        cy + (r_mid + head_half_w) * np.sin(th_shaft_end)))
    # End arrowhead tip (pointing along -theta, i.e., nearly straight right)
    pts.append(_to_axes(cx + r_mid * np.cos(th_end), cy + r_mid * np.sin(th_end)))
    pts.append(_to_axes(cx + (r_mid - head_half_w) * np.cos(th_shaft_end),
                        cy + (r_mid - head_half_w) * np.sin(th_shaft_end)))
    for th in thetas_in:
        pts.append(_to_axes(cx + r_in * np.cos(th), cy + r_in * np.sin(th)))
    pts.append(_to_axes(cx + (r_mid - head_half_w) * np.cos(th_shaft_start),
                        cy + (r_mid - head_half_w) * np.sin(th_shaft_start)))

    poly = mpatches.Polygon(
        pts,
        closed=True,
        transform=ax.transAxes,
        facecolor=face_color,
        edgecolor=edge_color,
        linewidth=1.5,
        joinstyle="miter",
        zorder=5,
    )
    ax.add_patch(poly)


def main():
    rng = np.random.default_rng(42)
    cmap_heat, cmap_hex, dendro_color, arrow_face, arrow_edge = _resolve_styles()

    mat, row_labels, seg_names, bounds = _build_heatmap_data(rng)
    Z = _build_reference_linkage()
    hx, hy = _build_hexbin_data(rng)

    # Target exact reference aspect ratio: 800 / 337 = 2.3739
    fig = plt.figure(figsize=(11.87, 5.0), facecolor="#FFFFFF")

    # Invisible corner anchors to lock saved bbox aspect ratio accurately
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    # Manual precise axes geometry matching Science Fig 2 layout
    # [left, bottom, width, height] in figure coordinates
    ax_heat = fig.add_axes([0.072, 0.175, 0.542, 0.695])
    ax_dend = fig.add_axes([0.614, 0.175, 0.078, 0.695])
    ax_cbara = fig.add_axes([0.162, 0.048, 0.402, 0.046])

    ax_hex = fig.add_axes([0.752, 0.175, 0.224, 0.695])
    ax_cbarb = fig.add_axes([0.794, 0.048, 0.182, 0.046])

    # ---- Panel A: Heatmap ----
    im = ax_heat.imshow(
        mat,
        aspect="auto",
        interpolation="nearest",
        cmap=cmap_heat,
        vmin=-0.5,
        vmax=0.5,
        extent=[0, bounds[-1], len(row_labels), 0],
    )

    # Crisp dark vertical segment separators
    for b in bounds[1:-1]:
        ax_heat.axvline(b, color="#3A3A3A", linewidth=0.95, zorder=3)

    # Subtle horizontal row guides (very faint white lines matching Science crispness)
    for r in range(1, len(row_labels)):
        ax_heat.axhline(r, color="#FFFFFF", linewidth=0.25, alpha=0.45, zorder=2)

    # Top segment ticks & labels
    centers = 0.5 * (bounds[:-1] + bounds[1:])
    ax_heat.set_xticks(centers)
    ax_heat.set_xticklabels(seg_names, fontsize=8.5, color="#111111")
    ax_heat.xaxis.tick_top()
    ax_heat.xaxis.set_label_position("top")
    ax_heat.tick_params(axis="x", which="major", length=2.8, width=0.8, pad=2.5, direction="out", top=True, bottom=False)
    ax_heat.set_xlabel("特征序列坐标（1 单位区间）", fontsize=9.8, fontweight="bold", labelpad=6, color="#111111")

    # Left row labels
    ax_heat.set_yticks(np.arange(len(row_labels)) + 0.5)
    ax_heat.set_yticklabels(row_labels, fontsize=8.8, color="#111111")
    ax_heat.tick_params(axis="y", which="major", length=0, pad=5)
    ax_heat.set_ylabel("工况类别", fontsize=10.0, fontweight="bold", labelpad=7, color="#111111")

    for sp in ax_heat.spines.values():
        sp.set_visible(True)
        sp.set_color("#333333")
        sp.set_linewidth(0.85)

    # ---- Panel A: Dendrogram (right) ----
    dendrogram(
        Z,
        orientation="right",
        ax=ax_dend,
        no_labels=True,
        color_threshold=0.0,
        above_threshold_color=dendro_color,
        link_color_func=lambda k: dendro_color,
    )
    # Match y-limits exactly to row centers (14 leaves plotted at y = 5, 15, ..., 135)
    ax_dend.set_ylim(0, 140)
    ax_dend.set_xlim(0, 1.03)
    for line in ax_dend.get_children():
        if isinstance(line, matplotlib.collections.LineCollection):
            line.set_linewidth(1.15)
    ax_dend.axis("off")

    # ---- Panel A: Colorbar ----
    cbar_a = fig.colorbar(im, cax=ax_cbara, orientation="horizontal")
    cbar_a.set_ticks([-0.5, -0.25, 0.0, 0.25, 0.5])
    cbar_a.set_ticklabels(["-0.5", "-0.25", "0", "+0.25", "+0.5"])
    cbar_a.ax.xaxis.set_ticks_position("top")
    cbar_a.ax.tick_params(axis="x", labelsize=8.8, length=2.8, width=0.8, pad=2.5, direction="out", top=True, bottom=False)
    cbar_a.outline.set_edgecolor("#222222")
    cbar_a.outline.set_linewidth(0.85)
    fig.text(
        0.151, 0.071, "幅值波动\n占比指数",
        ha="right", va="center", fontsize=8.8, fontweight="bold", color="#111111", linespacing=1.18
    )

    # ---- Panel B: Hexbin ----
    hb = ax_hex.hexbin(
        hx,
        hy,
        gridsize=(30, 26),
        extent=[0, 120, 0, 230],
        mincnt=1,
        cmap=cmap_hex,
        vmin=1,
        vmax=80,
        linewidths=0.1,
        edgecolors="none",
        zorder=2,
    )
    ax_hex.set_xlim(-5, 123)
    ax_hex.set_ylim(235, -10)  # Inverted Y axis: 0 at top, 230 at bottom

    ax_hex.set_xticks([0, 20, 40, 60, 80, 100, 120])
    ax_hex.xaxis.tick_top()
    ax_hex.xaxis.set_label_position("top")
    ax_hex.tick_params(axis="x", labelsize=8.4, length=2.8, width=0.8, pad=2.5, direction="out", top=True, bottom=False)
    ax_hex.set_xlabel("幅值变动频次", fontsize=9.8, fontweight="bold", labelpad=6, color="#111111")

    ax_hex.set_yticks([0, 50, 100, 150, 200])
    ax_hex.tick_params(axis="y", labelsize=8.4, length=2.8, width=0.8, pad=3.5, direction="out")
    ax_hex.set_ylabel("复现扰动频次", fontsize=9.8, fontweight="bold", labelpad=5, color="#111111")

    for sp in ax_hex.spines.values():
        sp.set_visible(True)
        sp.set_color("#333333")
        sp.set_linewidth(0.85)

    _add_curved_double_arrow(ax_hex, arrow_face, arrow_edge)

    # ---- Panel B: Colorbar ----
    cbar_b = fig.colorbar(hb, cax=ax_cbarb, orientation="horizontal")
    cbar_b.set_ticks([10, 20, 30, 40, 50, 60, 70, 80])
    cbar_b.set_ticklabels(["10", "20", "30", "40", "50", "60", "70", "80"])
    cbar_b.ax.xaxis.set_ticks_position("top")
    cbar_b.ax.tick_params(axis="x", labelsize=8.0, length=2.5, width=0.75, pad=2.2, direction="out", top=True, bottom=False)
    cbar_b.outline.set_edgecolor("#222222")
    cbar_b.outline.set_linewidth(0.85)
    fig.text(
        0.783, 0.071, "样本\n数量",
        ha="right", va="center", fontsize=8.8, fontweight="bold", color="#111111", linespacing=1.18
    )

    # ---- Panel labels A and B ----
    fig.text(0.018, 0.945, "A", fontsize=13.5, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.715, 0.945, "B", fontsize=13.5, fontweight="bold", color="#111111", va="top", ha="left")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
