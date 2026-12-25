# -*- coding: utf-8 -*-
"""d00172: 多面板分组特征激活强度与占比气泡热图综合矩阵 (1:1 复刻)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib import cm  # noqa: F401
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_cmaps():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or custom_env or cmap_env)

    if not recolor:
        cmap_gex = mcolors.LinearSegmentedColormap.from_list(
            "gex_orig",
            ["#FFFFFF", "#E4E8EE", "#ADC0D4", "#6689AC", "#295175", "#1C3B59"],
        )
        cmap_fc = mcolors.LinearSegmentedColormap.from_list(
            "fc_orig",
            [
                (0.00, "#153B66"),
                (0.22, "#327FC0"),
                (0.38, "#6BB2DF"),
                (0.50, "#F6F6F2"),
                (0.62, "#F6CD42"),
                (0.76, "#F08E21"),
                (0.90, "#CF3E24"),
                (1.00, "#7A1612"),
            ],
        )
        cmap_adt = mcolors.LinearSegmentedColormap.from_list(
            "adt_orig",
            ["#FFFFFF", "#EADBD8", "#CB9A92", "#B05B50", "#89352E", "#5C1E1C"],
        )
        legend_fill = "#DCD8DF"
    else:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        if cmap_env:
            cmap_fc = plt.get_cmap(cmap_env)
            cmap_gex = mcolors.LinearSegmentedColormap.from_list(
                "gex_recolor",
                ["#FFFFFF", cmap_fc(0.25), cmap_fc(0.55), cmap_fc(0.85)],
            )
            cmap_adt = mcolors.LinearSegmentedColormap.from_list(
                "adt_recolor",
                ["#FFFFFF", pal[2], pal[0], pal[3]],
            )
        else:
            cmap_gex = mcolors.LinearSegmentedColormap.from_list(
                "gex_recolor", ["#FFFFFF", pal[1], pal[0]]
            )
            cmap_fc = mcolors.LinearSegmentedColormap.from_list(
                "fc_recolor", [pal[1], "#F8F8F8", pal[0]]
            )
            cmap_adt = mcolors.LinearSegmentedColormap.from_list(
                "adt_recolor", ["#FFFFFF", pal[3], pal[2]]
            )
        legend_fill = mcolors.to_hex(
            np.array(mcolors.to_rgb(pal[0])) * 0.28 + np.array([0.72, 0.72, 0.72])
        )
    return cmap_gex, cmap_fc, cmap_adt, legend_fill


def _unpack(rows):
    """rows: list of list of (pct, val) -> (sizes, vals)."""
    n_r = len(rows)
    n_c = len(rows[0])
    sizes = np.zeros((n_r, n_c), dtype=float)
    vals = np.zeros((n_r, n_c), dtype=float)
    for i, r in enumerate(rows):
        for j, (p, v) in enumerate(r):
            sizes[i, j] = p
            vals[i, j] = v
    return sizes, vals


# ------------------------------------------------------------------
# 十二面板合成观测数据（严格对应原图 12 面板布局与数值分布）
# ------------------------------------------------------------------
COLS_4 = ["域1", "域2", "域3", "域4"]
COLS_5 = ["域1", "域2", "域3", "域4", "域5"]

# Panel a: 24 × 4 (GEX dot plot)
A_LABELS = [f"特征A{i:02d}" for i in range(1, 25)]
A_GROUPS = [("域1", 0, 9), ("域2", 10, 17), ("域3", 18, 20), ("域4", 21, 23)]
A_SIZES, A_VALS = _unpack([
    [(82, 1.8), (58, 1.4), (58, 1.3), (68, 1.4)],
    [(45, 1.2), (24, 0.9), (26, 0.8), (22, 0.7)],
    [(42, 1.0), (14, 0.5), (12, 0.4), (10, 0.4)],
    [(86, 1.8), (66, 1.4), (72, 1.5), (68, 1.3)],
    [(38, 1.0), (18, 0.7), (16, 0.6), (14, 0.5)],
    [(36, 1.0), (8, 0.4), (6, 0.3), (6, 0.3)],
    [(32, 0.9), (12, 0.5), (10, 0.4), (10, 0.4)],
    [(52, 1.1), (32, 0.8), (28, 0.7), (32, 0.8)],
    [(30, 0.9), (6, 0.3), (6, 0.3), (6, 0.3)],
    [(54, 1.1), (26, 0.7), (24, 0.7), (22, 0.6)],
    [(24, 0.6), (52, 1.1), (34, 0.8), (34, 0.8)],
    [(16, 0.4), (44, 1.1), (20, 0.6), (22, 0.6)],
    [(20, 0.5), (50, 1.2), (24, 0.7), (22, 0.6)],
    [(22, 0.5), (48, 1.1), (28, 0.7), (26, 0.7)],
    [(26, 0.6), (44, 1.0), (22, 0.6), (20, 0.5)],
    [(12, 0.4), (40, 1.0), (18, 0.5), (20, 0.6)],
    [(14, 0.4), (46, 1.1), (24, 0.6), (22, 0.6)],
    [(12, 0.3), (38, 1.0), (18, 0.5), (16, 0.5)],
    [(38, 0.9), (30, 0.8), (58, 1.3), (36, 0.9)],
    [(8, 0.3), (12, 0.4), (44, 1.1), (26, 0.7)],
    [(38, 0.9), (42, 1.0), (80, 1.6), (76, 1.5)],
    [(52, 1.1), (64, 1.3), (62, 1.3), (82, 1.6)],
    [(14, 0.4), (16, 0.4), (36, 0.9), (48, 1.1)],
    [(6, 0.2), (8, 0.3), (22, 0.7), (32, 0.9)],
])

# Panels b & c: 11 × 4
BC_LABELS = [f"通道A{i:02d}" for i in range(1, 12)]
B_FC = np.array([
    [1.7, -1.3, -1.4, -0.7],
    [1.9, 0.2, -1.5, -1.1],
    [1.1, 0.2, -0.7, -0.9],
    [0.4, 0.9, -0.6, -1.3],
    [0.9, 0.8, -1.3, -1.3],
    [0.2, 1.2, -0.9, -1.2],
    [-0.3, 0.9, -0.8, -0.3],
    [-1.3, 0.2, 1.1, 0.1],
    [-2.0, -0.5, 1.1, 1.2],
    [-1.7, -1.2, 0.8, 0.6],
    [-1.4, -1.3, 0.8, 0.7],
])
C_SIZES, C_VALS = _unpack([
    [(80, 2.6), (52, 2.1), (42, 1.9), (46, 2.1)],
    [(64, 2.4), (36, 1.7), (16, 1.2), (16, 1.3)],
    [(44, 1.8), (28, 1.5), (14, 1.1), (10, 0.9)],
    [(58, 2.1), (62, 2.3), (38, 1.7), (26, 1.4)],
    [(62, 2.4), (58, 2.2), (24, 1.5), (22, 1.5)],
    [(52, 2.0), (62, 2.3), (26, 1.4), (24, 1.3)],
    [(46, 1.8), (52, 2.0), (22, 1.3), (28, 1.5)],
    [(14, 1.1), (32, 1.5), (46, 1.9), (32, 1.5)],
    [(8, 0.7), (14, 1.0), (42, 1.8), (44, 1.8)],
    [(48, 2.0), (54, 2.2), (76, 2.5), (72, 2.4)],
    [(42, 1.8), (44, 1.9), (64, 2.2), (60, 2.1)],
])

# Panel d: 23 × 5 (GEX dot plot)
D_LABELS = [f"特征B{i:02d}" for i in range(1, 24)]
D_GROUPS = [("域1", 0, 7), ("域2", 8, 16), ("域3", 17, 19), ("域5", 20, 22)]
D_SIZES, D_VALS = _unpack([
    [(48, 1.2), (22, 0.7), (18, 0.6), (14, 0.5), (16, 0.6)],
    [(44, 1.1), (20, 0.6), (14, 0.5), (12, 0.5), (14, 0.5)],
    [(52, 1.2), (26, 0.7), (24, 0.7), (26, 0.7), (22, 0.6)],
    [(38, 1.0), (14, 0.5), (12, 0.4), (10, 0.4), (12, 0.4)],
    [(46, 1.1), (22, 0.6), (18, 0.5), (16, 0.5), (18, 0.6)],
    [(64, 1.4), (42, 1.0), (40, 1.0), (44, 1.0), (42, 1.0)],
    [(32, 0.9), (10, 0.4), (8, 0.3), (8, 0.3), (8, 0.3)],
    [(38, 1.0), (8, 0.3), (6, 0.3), (6, 0.3), (6, 0.3)],
    [(10, 0.3), (38, 1.0), (18, 0.6), (18, 0.6), (22, 0.6)],
    [(14, 0.4), (48, 1.2), (24, 0.7), (22, 0.6), (26, 0.7)],
    [(8, 0.3), (44, 1.1), (18, 0.6), (20, 0.6), (22, 0.6)],
    [(6, 0.2), (34, 0.9), (12, 0.4), (12, 0.4), (14, 0.5)],
    [(12, 0.4), (42, 1.1), (22, 0.6), (20, 0.6), (22, 0.6)],
    [(10, 0.3), (44, 1.1), (20, 0.6), (22, 0.6), (26, 0.7)],
    [(6, 0.2), (22, 0.7), (10, 0.4), (8, 0.3), (10, 0.4)],
    [(14, 0.4), (52, 1.2), (28, 0.7), (32, 0.8), (38, 0.9)],
    [(12, 0.4), (48, 1.1), (22, 0.6), (24, 0.7), (28, 0.7)],
    [(8, 0.3), (18, 0.6), (38, 1.0), (24, 0.7), (20, 0.6)],
    [(24, 0.7), (46, 1.1), (72, 1.5), (66, 1.4), (62, 1.3)],
    [(16, 0.5), (26, 0.7), (52, 1.2), (44, 1.1), (36, 0.9)],
    [(6, 0.2), (22, 0.6), (24, 0.7), (32, 0.8), (44, 1.1)],
    [(12, 0.4), (24, 0.7), (26, 0.7), (30, 0.8), (46, 1.1)],
    [(16, 0.5), (28, 0.8), (32, 0.8), (36, 0.9), (52, 1.2)],
])

# Panels e & f: 11 × 5
EF_LABELS = [f"通道B{i:02d}" for i in range(1, 12)]
E_FC = np.array([
    [-0.9, 0.4, 0.6, 0.2, -0.7],
    [0.6, 0.9, -0.3, -1.1, -1.2],
    [1.7, 0.4, -0.9, -1.2, -1.3],
    [1.5, 0.6, -0.7, -1.0, -1.1],
    [1.8, -0.3, -1.2, -1.2, -1.3],
    [1.1, -0.9, -0.7, -0.6, -0.5],
    [-1.4, -0.6, 0.8, 0.6, 0.4],
    [-1.3, -0.3, 0.8, 1.2, 1.5],
    [-1.0, 0.2, 0.4, 0.6, 0.7],
    [-1.8, 0.2, 1.3, 1.1, 1.1],
    [-1.4, 0.1, 0.8, 0.7, 0.6],
])
F_SIZES, F_VALS = _unpack([
    [(38, 1.7), (64, 2.3), (72, 2.5), (62, 2.3), (44, 1.9)],
    [(24, 1.5), (34, 1.8), (18, 1.2), (10, 0.9), (10, 0.9)],
    [(72, 2.5), (48, 2.0), (24, 1.5), (20, 1.3), (18, 1.2)],
    [(74, 2.6), (52, 2.1), (26, 1.5), (22, 1.4), (20, 1.3)],
    [(68, 2.5), (32, 1.7), (16, 1.2), (14, 1.1), (12, 1.0)],
    [(56, 2.1), (26, 1.5), (32, 1.6), (34, 1.7), (36, 1.7)],
    [(28, 1.4), (44, 1.8), (64, 2.3), (62, 2.2), (56, 2.1)],
    [(8, 0.6), (26, 1.4), (48, 1.9), (58, 2.2), (66, 2.4)],
    [(18, 1.1), (36, 1.5), (42, 1.7), (46, 1.8), (48, 1.8)],
    [(12, 0.9), (28, 1.4), (46, 1.8), (44, 1.7), (42, 1.7)],
    [(14, 0.9), (32, 1.4), (44, 1.7), (42, 1.6), (40, 1.6)],
])

# Panel g: 15 × 5 (GEX dot plot)
G_LABELS = [f"特征C{i:02d}" for i in range(1, 16)]
G_GROUPS = [("域1", 0, 8), ("域2", 9, 14)]
G_SIZES, G_VALS = _unpack([
    [(88, 1.9), (54, 1.3), (44, 1.1), (42, 1.1), (56, 1.3)],
    [(42, 1.1), (22, 0.7), (18, 0.6), (16, 0.5), (20, 0.6)],
    [(38, 1.0), (18, 0.6), (16, 0.5), (14, 0.5), (16, 0.5)],
    [(34, 0.9), (16, 0.5), (12, 0.4), (10, 0.4), (12, 0.4)],
    [(44, 1.1), (24, 0.7), (22, 0.6), (20, 0.6), (22, 0.6)],
    [(46, 1.1), (22, 0.6), (18, 0.5), (16, 0.5), (18, 0.5)],
    [(52, 1.2), (26, 0.7), (24, 0.7), (20, 0.6), (24, 0.6)],
    [(58, 1.3), (36, 0.9), (26, 0.7), (24, 0.7), (28, 0.7)],
    [(64, 1.4), (44, 1.0), (36, 0.9), (32, 0.8), (38, 0.9)],
    [(8, 0.3), (28, 0.8), (12, 0.4), (10, 0.4), (10, 0.4)],
    [(10, 0.3), (32, 0.9), (14, 0.5), (12, 0.4), (12, 0.4)],
    [(12, 0.4), (36, 0.9), (16, 0.5), (14, 0.5), (14, 0.5)],
    [(8, 0.3), (26, 0.7), (10, 0.4), (8, 0.3), (10, 0.4)],
    [(10, 0.3), (30, 0.8), (14, 0.4), (12, 0.4), (12, 0.4)],
    [(8, 0.3), (24, 0.7), (10, 0.4), (8, 0.3), (8, 0.3)],
])

# Panels h & i: 10 × 5
HI_LABELS = [f"通道C{i:02d}" for i in range(1, 11)]
H_FC = np.array([
    [0.9, -0.3, -0.4, -0.8, -1.3],
    [1.7, 1.1, -0.9, -1.2, -1.2],
    [1.5, -0.1, -0.3, -0.6, -0.7],
    [0.2, 0.7, 0.1, -0.2, -0.6],
    [-0.2, 0.9, 0.3, -0.3, -0.7],
    [-0.3, 1.5, 0.6, -0.3, -0.9],
    [-0.4, 1.2, 0.4, -0.5, -1.0],
    [-0.2, 1.6, 0.5, -0.7, -1.1],
    [0.8, 1.4, 0.3, -0.4, -0.8],
    [0.6, 1.1, 0.2, 0.1, 0.5],
])
I_SIZES, I_VALS = _unpack([
    [(62, 2.2), (32, 1.5), (22, 1.2), (16, 1.0), (14, 0.9)],
    [(68, 2.3), (42, 1.7), (16, 1.0), (12, 0.9), (12, 0.9)],
    [(78, 2.5), (48, 1.8), (38, 1.6), (30, 1.4), (28, 1.4)],
    [(20, 1.1), (32, 1.4), (20, 1.1), (16, 1.0), (12, 0.9)],
    [(14, 0.9), (28, 1.3), (18, 1.0), (14, 0.9), (10, 0.8)],
    [(16, 1.0), (42, 1.6), (28, 1.3), (20, 1.1), (14, 0.9)],
    [(14, 0.9), (38, 1.5), (26, 1.3), (18, 1.0), (12, 0.8)],
    [(12, 0.9), (44, 1.6), (24, 1.2), (14, 0.9), (10, 0.8)],
    [(24, 1.2), (38, 1.5), (20, 1.1), (14, 0.9), (10, 0.8)],
    [(22, 1.2), (36, 1.5), (20, 1.1), (18, 1.0), (24, 1.2)],
])

# Panel j: 25 × 5 (GEX dot plot)
J_LABELS = [f"特征D{i:02d}" for i in range(1, 26)]
J_GROUPS = [("域1", 0, 9), ("域2", 10, 18), ("域4", 19, 21), ("域5", 22, 24)]
J_SIZES, J_VALS = _unpack([
    [(48, 1.2), (24, 0.7), (22, 0.6), (24, 0.7), (22, 0.6)],
    [(52, 1.2), (28, 0.8), (24, 0.7), (26, 0.7), (24, 0.7)],
    [(56, 1.3), (32, 0.8), (28, 0.7), (26, 0.7), (30, 0.8)],
    [(44, 1.1), (22, 0.6), (20, 0.6), (22, 0.6), (24, 0.7)],
    [(42, 1.0), (20, 0.6), (18, 0.5), (18, 0.5), (16, 0.5)],
    [(50, 1.2), (26, 0.7), (22, 0.6), (24, 0.7), (20, 0.6)],
    [(66, 1.4), (42, 1.0), (36, 0.9), (38, 0.9), (34, 0.9)],
    [(58, 1.3), (26, 0.7), (20, 0.6), (18, 0.5), (18, 0.5)],
    [(54, 1.2), (22, 0.6), (16, 0.5), (14, 0.5), (14, 0.4)],
    [(42, 1.0), (18, 0.5), (14, 0.5), (12, 0.4), (12, 0.4)],
    [(38, 0.9), (64, 1.4), (42, 1.0), (44, 1.0), (62, 1.3)],
    [(24, 0.7), (56, 1.3), (32, 0.8), (34, 0.9), (36, 0.9)],
    [(26, 0.7), (62, 1.3), (36, 0.9), (34, 0.9), (38, 0.9)],
    [(14, 0.5), (48, 1.1), (20, 0.6), (18, 0.5), (20, 0.6)],
    [(16, 0.5), (52, 1.2), (24, 0.7), (22, 0.6), (24, 0.7)],
    [(12, 0.4), (44, 1.1), (18, 0.5), (16, 0.5), (18, 0.5)],
    [(10, 0.4), (46, 1.1), (16, 0.5), (14, 0.5), (16, 0.5)],
    [(62, 1.4), (86, 1.8), (52, 1.2), (48, 1.1), (56, 1.3)],
    [(18, 0.6), (78, 1.8), (28, 0.8), (24, 0.7), (26, 0.7)],
    [(12, 0.4), (20, 0.6), (26, 0.7), (46, 1.2), (16, 0.5)],
    [(14, 0.5), (22, 0.6), (28, 0.8), (54, 1.3), (18, 0.6)],
    [(16, 0.5), (24, 0.7), (32, 0.8), (74, 1.7), (22, 0.6)],
    [(20, 0.6), (22, 0.6), (22, 0.6), (26, 0.7), (58, 1.4)],
    [(12, 0.4), (16, 0.5), (18, 0.5), (20, 0.6), (44, 1.1)],
    [(10, 0.4), (14, 0.5), (16, 0.5), (18, 0.5), (40, 1.0)],
])

# Panels k & l: 11 × 5
KL_LABELS = [f"通道D{i:02d}" for i in range(1, 12)]
K_FC = np.array([
    [1.6, -1.6, 0.4, 0.6, 0.5],
    [1.5, -1.7, 0.6, 0.7, 0.6],
    [1.3, -1.9, 0.1, 0.3, 1.2],
    [-1.8, -0.7, 0.2, 0.4, 1.5],
    [1.2, -0.6, -0.5, -0.4, -0.1],
    [-0.9, 1.4, -0.8, -0.7, -0.8],
    [-1.3, 1.6, -0.7, -0.6, -0.5],
    [-1.4, 0.9, -0.8, -0.6, -0.4],
    [-0.8, 0.2, 0.4, 0.5, 1.1],
    [-0.9, 0.3, 0.2, 0.3, 0.8],
    [-0.7, -1.3, 0.5, 0.4, 0.7],
])
L_SIZES, L_VALS = _unpack([
    [(76, 2.7), (28, 1.6), (54, 2.3), (64, 2.5), (62, 2.4)],
    [(74, 2.7), (26, 1.5), (56, 2.3), (62, 2.4), (58, 2.3)],
    [(68, 2.6), (22, 1.4), (44, 2.0), (48, 2.1), (66, 2.5)],
    [(16, 1.1), (36, 1.7), (52, 2.1), (56, 2.2), (76, 2.7)],
    [(58, 2.3), (32, 1.6), (28, 1.5), (30, 1.5), (36, 1.7)],
    [(24, 1.3), (78, 2.6), (34, 1.6), (36, 1.7), (38, 1.7)],
    [(14, 1.0), (62, 2.3), (22, 1.3), (24, 1.3), (26, 1.4)],
    [(12, 0.9), (44, 1.8), (18, 1.2), (20, 1.2), (24, 1.3)],
    [(22, 1.3), (36, 1.7), (38, 1.8), (42, 1.9), (66, 2.4)],
    [(20, 1.2), (38, 1.7), (36, 1.7), (40, 1.8), (64, 2.4)],
    [(18, 1.2), (22, 1.3), (38, 1.7), (42, 1.8), (62, 2.3)],
])


def _style_axis_spines(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.65)
    ax.spines["bottom"].set_linewidth(0.65)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.tick_params(
        axis="both", which="both", length=2.5, width=0.65,
        color="#222222", pad=2.5, labelsize=6.5,
    )


def _draw_dot_panel(
    fig, rect, sizes, vals, row_labels, col_labels, cmap, vmin, vmax,
    title=None, groups=None, cbar_label="", cbar_ticks=None,
    size_title="", legend_x=None, legend_y_top=None, legend_fill="#DCD8DF",
    max_s=128.0,
):
    ax = fig.add_axes(rect)
    n_r, n_c = sizes.shape
    xs, ys = np.meshgrid(np.arange(n_c), np.arange(n_r))
    # Linear area scaling matching Nature Immunology dot plot proportions
    sc_sizes = np.clip(sizes, 4.0, 100.0) / 100.0 * max_s
    ax.scatter(
        xs.ravel(), ys.ravel(),
        s=sc_sizes.ravel(),
        c=vals.ravel(),
        cmap=cmap, vmin=vmin, vmax=vmax,
        edgecolors="#222222", linewidths=0.52,
        clip_on=False, zorder=3,
    )
    ax.set_xlim(-0.58, n_c - 0.42)
    ax.set_ylim(n_r - 0.45, -0.55)
    ax.set_xticks(np.arange(n_c))
    ax.set_xticklabels(col_labels, rotation=90, fontsize=6.5, color="#1A1A1A")
    ax.set_yticks(np.arange(n_r))
    ax.set_yticklabels(row_labels, fontsize=6.3, color="#1A1A1A")
    _style_axis_spines(ax)

    if title:
        ax.set_title(title, fontsize=8.2, fontweight="normal", pad=5.5, color="#111111")

    # Right-side grouping brackets (panels a, d, g, j)
    if groups:
        x_b = n_c - 0.20
        for g_name, r0, r1 in groups:
            ax.plot(
                [x_b, x_b], [r0 - 0.30, r1 + 0.30],
                color="#444444", linewidth=0.65, clip_on=False,
            )
            ax.text(
                x_b + 0.22, (r0 + r1) / 2.0, g_name,
                va="center", ha="left", fontsize=6.2, color="#222222",
                clip_on=False,
            )

    # Vertical colorbar + 2x2 bubble size legend placed cleanly to the right
    if legend_x is not None and legend_y_top is not None:
        cb_w, cb_h = 0.0082, 0.068
        cax = fig.add_axes([legend_x, legend_y_top - cb_h, cb_w, cb_h])
        norm = mcolors.Normalize(vmin=vmin, vmax=vmax)
        sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
        cb = fig.colorbar(sm, cax=cax, orientation="vertical")
        cb.outline.set_linewidth(0.55)
        cb.outline.set_edgecolor("#222222")
        if cbar_ticks is not None:
            cb.set_ticks(cbar_ticks)
        cb.ax.tick_params(labelsize=6.0, length=2.0, width=0.55, pad=2.0)
        cb.ax.set_ylabel(cbar_label, fontsize=6.3, labelpad=3.0, color="#1A1A1A")
        cb.ax.yaxis.set_label_position("left")

        # 2×2 size legend rendered in figure coordinates so circles stay perfectly round
        cx = legend_x + 0.004
        y_title = legend_y_top - cb_h - 0.022
        fig.text(
            cx, y_title, size_title,
            ha="center", va="top", fontsize=6.0, linespacing=1.18, color="#1A1A1A",
        )
        fig_w, fig_h = fig.get_size_inches()
        # Convert scatter area (pt^2) to exact figure-width radius
        def _rad_x(pct):
            r_pt = np.sqrt((pct / 100.0 * max_s) / np.pi)
            return (r_pt / 72.0) / fig_w

        # Two rows: (20, 40) above, (60, 80) below
        dx_pair = 0.0130
        y_r1 = y_title - 0.044
        y_r2 = y_r1 - 0.036
        items = [
            (20, cx - dx_pair, y_r1),
            (40, cx + dx_pair, y_r1),
            (60, cx - dx_pair, y_r2),
            (80, cx + dx_pair, y_r2),
        ]
        leg_ax = fig.add_axes([0, 0, 1, 1], frameon=False, zorder=5)
        leg_ax.set_xlim(0, 1)
        leg_ax.set_ylim(0, 1)
        leg_ax.axis("off")
        for pct, px, py in items:
            rx = _rad_x(pct)
            ry = rx * (fig_w / fig_h)
            leg_ax.scatter(
                [px], [py], s=pct / 100.0 * max_s,
                facecolor=legend_fill, edgecolor="#222222", linewidths=0.52,
                zorder=6,
            )
            leg_ax.text(
                px, py + ry + 0.0048, f"{pct}",
                ha="center", va="bottom", fontsize=5.8, color="#1A1A1A", zorder=7,
            )

    return ax


def _draw_heatmap_panel(
    fig, rect, data, row_labels, col_labels, cmap, vmin=-2.0, vmax=2.0,
    cbar_label="对数倍变", cbar_ticks=(-2, -1, 0, 1, 2), legend_x=None,
):
    ax = fig.add_axes(rect)
    n_r, n_c = data.shape
    ax.imshow(
        data, cmap=cmap, vmin=vmin, vmax=vmax,
        aspect="auto", interpolation="nearest",
    )
    # Crisp white cell borders matching Nature Immunology heatmaps
    ax.set_xticks(np.arange(-0.5, n_c, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, n_r, 1), minor=True)
    ax.grid(which="minor", color="#FFFFFF", linestyle="-", linewidth=1.15)
    ax.tick_params(which="minor", bottom=False, left=False)

    ax.set_xticks(np.arange(n_c))
    ax.set_xticklabels(col_labels, rotation=90, fontsize=6.5, color="#1A1A1A")
    ax.set_yticks(np.arange(n_r))
    ax.set_yticklabels(row_labels, fontsize=6.3, color="#1A1A1A")
    _style_axis_spines(ax)

    if legend_x is not None:
        cb_w, cb_h = 0.0082, 0.072
        y_mid = rect[1] + rect[3] * 0.50
        cax = fig.add_axes([legend_x, y_mid - cb_h / 2.0, cb_w, cb_h])
        norm = mcolors.Normalize(vmin=vmin, vmax=vmax)
        sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
        cb = fig.colorbar(sm, cax=cax, orientation="vertical")
        cb.outline.set_linewidth(0.55)
        cb.outline.set_edgecolor("#222222")
        cb.set_ticks(list(cbar_ticks))
        cb.ax.tick_params(labelsize=6.0, length=2.0, width=0.55, pad=2.0)
        cb.ax.set_ylabel(cbar_label, fontsize=6.3, labelpad=2.5, color="#1A1A1A")
        cb.ax.yaxis.set_label_position("left")

    return ax


def build_figure():
    cmap_gex, cmap_fc, cmap_adt, legend_fill = _build_cmaps()

    # Exact aspect ratio 2151 / 2204 = 0.976
    fig = plt.figure(figsize=(10.5, 10.76), facecolor="#FFFFFF")

    # Panel letter positions (bold lowercase Nature style)
    panel_tags = [
        ("a", 0.008, 0.968), ("b", 0.256, 0.968), ("c", 0.256, 0.746),
        ("d", 0.494, 0.968), ("e", 0.748, 0.968), ("f", 0.748, 0.746),
        ("g", 0.008, 0.478), ("h", 0.256, 0.478), ("i", 0.256, 0.262),
        ("j", 0.494, 0.478), ("k", 0.748, 0.478), ("l", 0.748, 0.262),
    ]
    for tag, px, py in panel_tags:
        fig.text(
            px, py, tag,
            fontsize=11.0, fontweight="bold", ha="left", va="center", color="#111111",
        )

    # Top-left macro-group: 模块 A（驻留态） — panels a, b, c
    _draw_dot_panel(
        fig, [0.068, 0.562, 0.068, 0.384],
        A_SIZES, A_VALS, A_LABELS, COLS_4, cmap_gex, 0.0, 2.0,
        title="模块 A（驻留态）", groups=A_GROUPS,
        cbar_label="平均激活强度", cbar_ticks=[0, 1, 2],
        size_title="激活占比\n(%)",
        legend_x=0.205, legend_y_top=0.922, legend_fill=legend_fill, max_s=135.0,
    )
    _draw_heatmap_panel(
        fig, [0.312, 0.778, 0.068, 0.168],
        B_FC, BC_LABELS, COLS_4, cmap_fc, vmin=-2.0, vmax=2.0,
        cbar_label="对数倍变", cbar_ticks=(-2, -1, 0, 1, 2), legend_x=0.418,
    )
    _draw_dot_panel(
        fig, [0.312, 0.562, 0.068, 0.168],
        C_SIZES, C_VALS, BC_LABELS, COLS_4, cmap_adt, 0.0, 3.0,
        cbar_label="平均表征值", cbar_ticks=[0, 1, 2, 3],
        size_title="阳性表征\n占比 (%)",
        legend_x=0.422, legend_y_top=0.728, legend_fill=legend_fill, max_s=128.0,
    )

    # Top-right macro-group: 模块 B（响应态） — panels d, e, f
    _draw_dot_panel(
        fig, [0.556, 0.562, 0.085, 0.384],
        D_SIZES, D_VALS, D_LABELS, COLS_5, cmap_gex, 0.0, 2.0,
        title="模块 B（响应态）", groups=D_GROUPS,
        cbar_label="平均激活强度", cbar_ticks=[0, 1, 2],
        size_title="激活占比\n(%)",
        legend_x=0.708, legend_y_top=0.922, legend_fill=legend_fill, max_s=135.0,
    )
    _draw_heatmap_panel(
        fig, [0.806, 0.778, 0.084, 0.168],
        E_FC, EF_LABELS, COLS_5, cmap_fc, vmin=-2.0, vmax=2.0,
        cbar_label="对数倍变", cbar_ticks=(-2, -1, 0, 1, 2), legend_x=0.928,
    )
    _draw_dot_panel(
        fig, [0.806, 0.562, 0.084, 0.168],
        F_SIZES, F_VALS, EF_LABELS, COLS_5, cmap_adt, 0.0, 3.0,
        cbar_label="平均表征值", cbar_ticks=[0, 1, 2, 3],
        size_title="阳性表征\n占比 (%)",
        legend_x=0.932, legend_y_top=0.728, legend_fill=legend_fill, max_s=128.0,
    )

    # Bottom-left macro-group: 模块 C（输出态） — panels g, h, i
    _draw_dot_panel(
        fig, [0.068, 0.214, 0.085, 0.242],
        G_SIZES, G_VALS, G_LABELS, COLS_5, cmap_gex, 0.0, 2.0,
        title="模块 C（输出态）", groups=G_GROUPS,
        cbar_label="平均激活强度", cbar_ticks=[0, 1, 2],
        size_title="激活占比\n(%)",
        legend_x=0.212, legend_y_top=0.432, legend_fill=legend_fill, max_s=135.0,
    )
    _draw_heatmap_panel(
        fig, [0.312, 0.296, 0.084, 0.160],
        H_FC, HI_LABELS, COLS_5, cmap_fc, vmin=-2.0, vmax=2.0,
        cbar_label="对数倍变", cbar_ticks=(-2, -1, 0, 1, 2), legend_x=0.434,
    )
    _draw_dot_panel(
        fig, [0.312, 0.082, 0.084, 0.160],
        I_SIZES, I_VALS, HI_LABELS, COLS_5, cmap_adt, 0.0, 3.0,
        cbar_label="平均表征值", cbar_ticks=[0, 1, 2, 3],
        size_title="阳性表征\n占比 (%)",
        legend_x=0.438, legend_y_top=0.240, legend_fill=legend_fill, max_s=128.0,
    )

    # Bottom-right macro-group: 模块 D（调节态） — panels j, k, l
    _draw_dot_panel(
        fig, [0.556, 0.056, 0.085, 0.400],
        J_SIZES, J_VALS, J_LABELS, COLS_5, cmap_gex, 0.0, 2.0,
        title="模块 D（调节态）", groups=J_GROUPS,
        cbar_label="平均激活强度", cbar_ticks=[0, 1, 2],
        size_title="激活占比\n(%)",
        legend_x=0.708, legend_y_top=0.432, legend_fill=legend_fill, max_s=135.0,
    )
    _draw_heatmap_panel(
        fig, [0.806, 0.288, 0.084, 0.168],
        K_FC, KL_LABELS, COLS_5, cmap_fc, vmin=-2.0, vmax=2.0,
        cbar_label="对数倍变", cbar_ticks=(-2, -1, 0, 1, 2), legend_x=0.928,
    )
    _draw_dot_panel(
        fig, [0.806, 0.072, 0.084, 0.168],
        L_SIZES, L_VALS, KL_LABELS, COLS_5, cmap_adt, 0.0, 3.0,
        cbar_label="平均表征值", cbar_ticks=[0, 1, 2, 3],
        size_title="阳性表征\n占比 (%)",
        legend_x=0.932, legend_y_top=0.238, legend_fill=legend_fill, max_s=128.0,
    )

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
