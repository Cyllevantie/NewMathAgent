# -*- coding: utf-8 -*-
"""1:1 replication of d00562: dual-panel multi-region multi-interval metric heatmap table."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Localized & domain-desensitized labels
GROUPS = [
    ("15–19", ["总指", "峰值", "底载", "顶载", "其他", "耦合"]),
    ("20–24", ["总指", "峰值", "底载", "顶载", "其他", "耦合"]),
    ("25–29", ["总指", "峰值", "底载", "顶载", "其他", "耦合"]),
    ("30–34", ["总指", "峰值", "底载", "顶载", "耗损", "其他", "耦合"]),
    ("35–39", ["总指", "峰值", "底载", "顶载", "耗损", "其他", "耦合"]),
]

REGIONS = [
    "全球",
    "安第斯拉美",
    "澳大拉西亚",
    "加勒比地区",
    "中亚",
    "中欧",
    "拉美中部",
    "撒哈拉以南中非",
    "东亚",
    "东欧",
    "撒哈拉以南东非",
    "高收入亚太",
    "高收入北美",
    "北非与中东",
    "大洋洲",
    "南亚",
    "东南亚",
    "拉美南部",
    "撒哈拉以南南非",
    "热带拉美",
    "西欧",
    "撒哈拉以南西非",
]

# Panel A matrix (22 rows x 32 cols)
DATA_A = np.array([
    [-0.08, 0.06, -0.42, -0.29, 1.39, 0.16, -0.06, 0.07, -0.55, -0.36, 1.00, 0.25, -0.05, 0.26, -0.72, -0.27, 0.83, 0.28, -0.08, 0.38, -0.88, -0.22, 0.22, 0.79, 0.30, -0.02, 0.33, -0.74, -0.27, 0.10, 0.91, 0.31],
    [0.22, 0.43, -0.04, -0.01, 1.28, 0.84, 0.23, 0.60, -0.06, -0.01, 0.75, 0.94, 0.24, 0.73, -0.05, 0.00, 0.57, 1.04, 0.23, 0.78, -0.02, 0.00, 0.56, 0.48, 1.15, 0.23, 0.81, 0.00, 0.00, 0.46, 0.45, 1.27],
    [-0.14, 1.09, -0.25, -0.02, 0.09, 0.70, -0.08, 1.16, -0.30, -0.14, 0.25, 0.69, -0.02, 1.17, -0.38, -0.20, 0.59, 0.70, 0.02, 1.11, -0.48, -0.18, 0.65, 0.82, 0.69, 0.09, 1.04, -0.47, -0.16, 0.38, 0.87, 0.62],
    [-0.08, 0.32, -0.08, 0.00, -0.26, 0.52, -0.08, 0.42, -0.09, 0.00, -0.11, 0.57, 0.11, 0.51, -0.10, 0.00, 0.41, 0.57, 0.16, 0.55, -0.08, 0.00, 0.25, 0.50, 0.62, 0.16, 0.57, -0.09, 0.00, 0.25, 0.51, 0.64],
    [0.17, 0.14, -0.07, 0.00, 1.57, 0.59, 0.26, 0.26, -0.02, 0.00, 1.41, 0.63, 0.18, 0.35, -0.01, 0.00, 1.20, 0.66, 0.11, 0.37, -0.04, 0.00, 0.28, 1.03, 0.75, 0.09, 0.41, -0.04, 0.00, 0.19, 0.88, 0.81],
    [0.38, 0.18, -0.05, 0.01, 4.22, 0.55, 0.32, 0.27, -0.09, 0.04, 3.37, 0.60, 0.03, 0.34, -0.11, 0.03, 3.50, 0.59, -0.06, 0.39, -0.13, 0.02, 0.31, 2.05, 0.58, -0.01, 0.44, -0.10, 0.02, 0.23, 4.02, 0.54],
    [0.22, 0.39, -0.03, -0.04, 1.40, 0.69, 0.22, 0.44, 0.02, -0.03, 0.61, 0.60, 0.19, 0.48, 0.05, -0.01, 0.37, 0.56, 0.18, 0.51, 0.05, 0.00, 0.33, 0.30, 0.51, 0.15, 0.51, 0.03, 0.00, 0.29, 0.26, 0.49],
    [0.08, 0.07, -0.06, 0.00, 0.88, 0.18, -0.04, 0.10, -0.07, 0.00, 0.00, 0.20, 0.01, 0.13, -0.06, 0.00, 0.11, 0.22, 0.06, 0.15, -0.05, 0.00, 0.14, 0.24, 0.27, 0.01, 0.16, -0.05, 0.00, 0.11, 0.04, 0.35],
    [0.18, 0.34, -0.02, 0.01, 3.12, 0.28, 0.08, 0.47, -0.34, -0.02, 1.54, 0.24, -0.13, 0.51, -1.11, -0.14, 1.09, 0.25, -0.27, 0.53, -1.79, -0.30, 0.32, 1.04, 0.23, -0.24, 0.63, -1.64, -0.32, 0.11, 1.11, 0.20],
    [0.23, 0.14, 0.11, 0.01, 4.40, 0.46, 0.20, 0.23, 0.00, 0.01, 3.06, 0.43, 0.07, 0.30, -0.18, 0.00, 2.66, 0.37, -0.01, 0.34, -0.24, 0.01, -0.26, 2.22, 0.32, -0.03, 0.36, -0.17, 0.01, -0.28, 1.97, 0.25],
    [0.22, 0.09, 0.04, 0.00, 2.53, 0.14, 0.24, 0.18, 0.02, 0.00, 1.24, 0.14, 0.25, 0.25, -0.02, 0.00, 0.96, 0.17, 0.16, 0.26, -0.04, 0.01, 0.22, 0.62, 0.24, 0.13, 0.28, -0.03, 0.00, 0.17, 0.54, 0.30],
    [0.01, 0.18, -0.25, -0.02, 0.71, 0.37, 0.06, 0.22, -0.30, -0.03, 0.65, 0.48, 0.06, 0.32, -0.36, -0.05, 0.60, 0.47, 0.10, 0.31, -0.35, -0.01, 0.29, 0.62, 0.48, 0.05, 0.27, -0.42, -0.06, 0.36, 0.60, 0.48],
    [0.92, 1.04, -0.40, 1.71, 2.24, 0.40, 0.55, 1.37, -0.56, 1.27, 1.62, 0.48, 0.25, 1.64, -0.50, 1.02, 1.09, 0.55, 0.18, 1.81, -0.37, 0.70, 0.63, 0.80, 0.58, 0.26, 1.98, -0.38, 0.56, 0.37, 1.09, 0.63],
    [-0.05, 0.14, -0.24, -0.12, 1.95, 0.53, 0.04, 0.23, -0.28, -0.12, 1.42, 0.55, 0.19, 0.30, -0.24, -0.07, 1.19, 0.58, 0.20, 0.36, -0.23, -0.01, 0.55, 1.05, 0.61, 0.16, 0.38, -0.24, 0.02, 0.40, 0.95, 0.66],
    [0.06, 0.14, 0.02, 0.00, 0.51, 0.17, 0.08, 0.20, 0.02, 0.00, 0.34, 0.13, 0.09, 0.19, 0.03, 0.00, 0.27, 0.13, 0.07, 0.17, 0.01, 0.01, 0.19, 0.25, 0.17, 0.09, 0.17, 0.02, 0.01, 0.21, 0.31, 0.18],
    [-0.44, 0.08, -0.97, 0.01, 0.53, 0.55, -0.34, 0.14, -1.45, 0.01, 0.62, 0.60, -0.08, 0.19, -1.59, 0.01, 0.74, 0.61, 0.03, 0.22, -1.60, 0.01, 0.58, 0.79, 0.60, 0.06, 0.21, -1.41, 0.00, 0.39, 0.83, 0.61],
    [0.13, 0.21, 0.02, 0.07, 0.87, 0.30, 0.12, 0.36, -0.04, 0.06, 0.56, 0.30, 0.14, 0.46, -0.07, 0.05, 0.51, 0.29, 0.15, 0.48, -0.08, 0.04, 0.47, 0.52, 0.27, 0.14, 0.50, -0.08, 0.04, 0.31, 0.53, 0.28],
    [0.23, 0.35, -0.06, -0.01, 0.60, 0.68, 0.21, 0.57, -0.03, -0.01, 0.43, 0.70, 0.16, 0.69, -0.01, -0.01, 0.29, 0.74, 0.14, 0.72, -0.01, 0.00, 0.57, 0.25, 0.78, 0.15, 0.72, -0.02, 0.00, 0.36, 0.26, 0.82],
    [0.29, 0.17, 0.11, -0.03, 1.61, 0.03, 0.24, 0.27, 0.04, -0.03, 0.85, -0.17, 0.18, 0.32, -0.07, -0.01, 0.59, -0.42, 0.15, 0.33, -0.14, -0.01, 0.23, 0.56, -0.40, 0.12, 0.31, -0.18, -0.01, 0.18, 0.56, -0.33],
    [0.18, 0.36, 0.28, -0.01, -0.37, 0.50, -0.05, 0.51, 0.13, -0.03, -0.55, 0.49, -0.24, 0.65, 0.03, -0.04, -0.58, 0.44, -0.23, 0.69, 0.01, -0.03, 0.37, -0.55, 0.39, -0.15, 0.71, -0.01, -0.02, 0.32, -0.48, 0.34],
    [-0.03, 0.23, -0.24, 0.19, 0.48, 0.43, -0.05, 0.32, -0.32, 0.18, 0.39, 0.36, -0.05, 0.35, -0.34, 0.14, 0.38, 0.35, -0.04, 0.35, -0.35, 0.13, 0.51, 0.40, 0.34, -0.03, 0.33, -0.34, 0.08, 0.27, 0.40, 0.31],
    [0.26, 0.07, 0.20, -0.01, 1.21, 0.41, 0.19, 0.10, 0.08, -0.03, 0.69, 0.55, 0.17, 0.10, -0.02, -0.04, 0.58, 0.62, 0.17, 0.05, -0.04, -0.02, 0.21, 0.58, 0.70, 0.16, -0.01, -0.04, 0.02, 0.18, 0.61, 0.75],
], dtype=float)

# Panel B matrix (22 rows x 32 cols)
DATA_B = np.array([
    [-0.12, 0.06, -0.41, -0.29, 1.17, -0.18, -0.12, 0.06, -0.56, -0.36, 0.96, 0.03, -0.12, 0.26, -0.72, -0.27, 0.82, 0.12, -0.17, 0.38, -0.87, -0.21, 0.17, 0.78, 0.14, -0.11, 0.33, -0.73, -0.27, 0.10, 0.90, 0.13],
    [0.21, 0.43, -0.04, -0.01, 1.16, 0.21, 0.23, 0.60, -0.05, 0.02, 0.77, 0.50, 0.24, 0.73, -0.03, 0.01, 0.59, 0.78, 0.24, 0.78, 0.00, 0.01, 0.45, 0.52, 0.98, 0.23, 0.83, 0.02, 0.02, 0.45, 0.48, 1.06],
    [-0.16, 1.09, -0.26, -0.02, 0.08, 0.63, -0.12, 1.16, -0.29, -0.13, 0.19, 0.66, -0.10, 1.25, -0.39, -0.20, 0.55, 0.54, -0.08, 1.13, -0.49, -0.18, 0.45, 0.77, 0.59, -0.03, 1.05, -0.48, -0.16, 0.40, 0.82, 0.50],
    [-0.07, 0.32, -0.08, 0.00, -0.14, 0.26, -0.04, 0.42, -0.10, 0.00, 0.04, 0.42, 0.10, 0.47, -0.10, 0.01, 0.41, 0.52, 0.15, 0.50, -0.08, 0.00, 0.23, 0.49, 0.55, 0.15, 0.57, -0.09, -0.01, 0.23, 0.52, 0.47],
    [0.14, 0.14, -0.06, 0.01, 1.45, -0.09, 0.24, 0.26, -0.02, 0.00, 1.44, 0.01, 0.17, 0.39, -0.01, 0.00, 1.24, 0.33, 0.10, 0.40, -0.03, 0.01, 0.21, 1.05, 0.52, 0.08, 0.41, -0.03, 0.00, 0.18, 0.95, 0.48],
    [0.30, 0.18, -0.05, 0.01, 3.57, 0.07, 0.25, 0.27, -0.09, 0.05, 2.90, 0.36, 0.00, 0.34, -0.10, 0.04, 2.12, 0.28, -0.08, 0.39, -0.11, 0.03, 0.28, -0.03, 0.34, -0.03, 0.48, -0.09, 0.04, 0.24, 1.28, 0.35],
    [0.20, 0.39, -0.02, -0.04, 1.02, 0.18, 0.22, 0.44, 0.03, -0.02, 0.58, 0.27, 0.20, 0.46, 0.05, 0.00, 0.38, 0.27, 0.18, 0.51, 0.05, 0.00, 0.26, 0.31, 0.24, 0.14, 0.49, 0.03, 0.00, 0.28, 0.26, 0.24],
    [0.09, 0.07, -0.03, 0.03, 0.76, -0.33, 0.01, 0.10, -0.04, 0.03, 0.15, -0.05, 0.04, 0.10, -0.03, 0.03, 0.18, 0.01, 0.08, 0.15, -0.02, 0.03, 0.12, 0.30, -0.07, 0.03, 0.19, -0.02, 0.02, 0.12, 0.10, 0.08],
    [0.14, 0.34, -0.01, 0.01, 1.74, -0.31, 0.08, 0.47, -0.32, -0.01, 1.52, -0.07, -0.21, 0.52, -1.08, -0.12, 1.12, 0.02, -0.42, 0.51, -1.77, -0.29, 0.25, 1.06, -0.06, -0.40, 0.65, -1.62, -0.31, 0.14, 1.12, -0.09],
    [0.19, 0.14, 0.12, 0.01, 1.66, -0.11, 0.17, 0.23, 0.01, 0.02, 2.32, 0.22, 0.04, 0.32, -0.17, 0.01, 2.18, 0.20, -0.04, 0.34, -0.23, 0.02, -0.18, 1.96, 0.31, -0.02, 0.38, -0.15, 0.02, -0.27, 1.73, 0.19],
    [0.20, 0.09, 0.06, 0.02, 1.83, -0.32, 0.23, 0.18, 0.05, 0.03, 1.19, -0.09, 0.24, 0.27, 0.01, 0.03, 0.97, -0.06, 0.17, 0.27, -0.01, 0.03, 0.20, 0.65, 0.07, 0.13, 0.27, -0.01, 0.02, 0.17, 0.56, 0.06],
    [-0.06, 0.18, -0.24, -0.01, 0.50, -0.03, 0.00, 0.22, -0.29, -0.01, 0.56, 0.28, -0.01, 0.32, -0.35, -0.03, 0.53, 0.33, 0.03, 0.30, -0.34, 0.01, 0.23, 0.57, 0.35, -0.04, 0.27, -0.41, -0.05, 0.37, 0.54, 0.37],
    [0.80, 1.05, -0.42, 1.70, 2.15, 0.34, 0.45, 1.26, -0.59, 1.16, 1.53, 0.43, 0.16, 1.61, -0.52, 1.00, 1.01, 0.50, 0.11, 1.80, -0.38, 0.69, 0.58, 0.75, 0.57, 0.19, 1.97, -0.39, 0.55, 0.39, 1.02, 0.63],
    [-0.06, 0.14, -0.23, -0.11, 1.47, 0.25, 0.02, 0.23, -0.28, -0.11, 1.38, 0.45, 0.15, 0.29, -0.23, -0.06, 1.19, 0.50, 0.16, 0.39, -0.23, -0.01, 0.41, 1.05, 0.49, 0.13, 0.40, -0.23, 0.02, 0.39, 0.96, 0.53],
    [0.11, 0.14, 0.02, 0.00, 0.77, 0.21, 0.10, 0.20, 0.04, 0.00, 0.43, 0.15, 0.09, 0.17, 0.03, 0.01, 0.32, 0.17, 0.07, 0.16, 0.00, 0.01, 0.18, 0.26, 0.24, 0.08, 0.18, 0.02, 0.00, 0.21, 0.32, 0.19],
    [-0.49, 0.08, -0.95, 0.03, 0.52, 0.43, -0.44, 0.14, -1.43, 0.04, 0.65, 0.56, -0.20, 0.21, -1.56, 0.02, 0.77, 0.56, -0.09, 0.23, -1.53, 0.03, 0.48, 0.82, 0.57, -0.06, 0.22, -1.39, 0.02, 0.40, 0.85, 0.60],
    [0.15, 0.21, 0.03, 0.09, 0.80, 0.16, 0.15, 0.36, -0.03, 0.08, 0.62, 0.24, 0.15, 0.48, -0.05, 0.07, 0.55, 0.23, 0.15, 0.49, -0.06, 0.05, 0.32, 0.55, 0.18, 0.14, 0.49, -0.06, 0.05, 0.30, 0.57, 0.27],
    [0.22, 0.35, -0.05, -0.01, 0.62, 0.64, 0.21, 0.57, -0.03, -0.01, 0.46, 0.73, 0.16, 0.65, -0.01, 0.00, 0.30, 0.78, 0.14, 0.70, -0.01, 0.00, 0.44, 0.26, 0.72, 0.14, 0.68, -0.01, 0.00, 0.37, 0.27, 0.70],
    [0.21, 0.17, 0.11, -0.03, 1.05, -0.76, 0.15, 0.27, 0.04, -0.02, 0.58, -0.93, 0.05, 0.32, -0.07, -0.01, 0.35, -1.47, 0.01, 0.31, -0.16, -0.02, 0.20, 0.35, -1.54, -0.02, 0.28, -0.21, -0.04, 0.14, 0.35, -1.20],
    [0.21, 0.36, 0.28, -0.01, -0.09, 0.47, -0.01, 0.51, 0.14, -0.03, -0.43, 0.48, -0.18, 0.52, 0.04, -0.04, -0.54, 0.42, -0.22, 0.63, 0.02, -0.02, 0.35, -0.53, 0.38, -0.16, 0.73, 0.00, -0.01, 0.32, -0.45, 0.29],
    [-0.06, 0.23, -0.24, 0.18, 0.39, 0.23, -0.09, 0.32, -0.31, 0.18, 0.34, 0.22, -0.09, 0.34, -0.34, 0.14, 0.35, 0.25, -0.09, 0.34, -0.36, 0.13, 0.31, 0.37, 0.24, -0.08, 0.34, -0.34, 0.08, 0.27, 0.38, 0.19],
    [0.28, 0.07, 0.22, -0.01, 1.01, 0.31, 0.20, 0.10, 0.09, -0.02, 0.72, 0.53, 0.17, 0.12, 0.00, -0.02, 0.61, 0.66, 0.17, 0.08, -0.02, 0.00, 0.18, 0.62, 0.72, 0.15, 0.01, -0.03, 0.03, 0.19, 0.62, 0.73],
], dtype=float)


def _lerp_rgb(c1, c2, t):
    t = float(np.clip(t, 0.0, 1.0))
    return tuple((1.0 - t) * a + t * b for a, b in zip(c1, c2))


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _luminance(rgb):
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def _build_color_fn():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    recolor = bool(cmap_env or pal_env or cust_env)

    if recolor:
        if cmap_env:
            cm = plt.get_cmap(cmap_env)
        else:
            pal = get_palette("auto")
            cm = LinearSegmentedColormap.from_list("custom_div", [pal[1], "#FFFFFF", pal[0]])
        norm = Normalize(vmin=-1.8, vmax=2.2)

        def cell_color(v):
            rgba = cm(np.clip(norm(v), 0.0, 1.0))
            return rgba[:3]

        leg_colors = [cm(0.88)[:3], cm(0.12)[:3], cm(0.45)[:3]]
        return cell_color, leg_colors, True

    # Exact 1:1 original color logic:
    # - 0.00 -> pure white
    # - 0 < v < 1.0 -> gentle warm pale ivory/blush/rose (matching #EAEAEA, #D3CDCD, #D0AAAB, #B99A98)
    # - v >= 1.0 -> vivid crimson red (#E3000B -> #C00008 for extreme values)
    # - -1.0 < v < 0 -> gentle pale lime/olive-sage (matching #9AAE76, #798C5E)
    # - v <= -1.0 -> vivid deep green (#1A9C2C -> #008032)
    c_white = _hex_to_rgb("#FFFFFF")
    c_pos_lo = _hex_to_rgb("#FCF4F2")
    c_pos_mid = _hex_to_rgb("#EED0CE")
    c_pos_hi = _hex_to_rgb("#CF9593")
    c_red_lo = _hex_to_rgb("#EA040B")
    c_red_hi = _hex_to_rgb("#CC0006")

    c_neg_lo = _hex_to_rgb("#F4F7DE")
    c_neg_mid = _hex_to_rgb("#C4DC6E")
    c_neg_hi = _hex_to_rgb("#93B640")
    c_grn_lo = _hex_to_rgb("#26A830")
    c_grn_hi = _hex_to_rgb("#0A8C2A")

    def cell_color(v):
        if abs(v) < 1e-9:
            return c_white
        if v >= 1.0:
            t = min((v - 1.0) / 3.4, 1.0)
            return _lerp_rgb(c_red_lo, c_red_hi, t)
        if v > 0.0:
            if v < 0.5:
                return _lerp_rgb(c_pos_lo, c_pos_mid, v / 0.5)
            return _lerp_rgb(c_pos_mid, c_pos_hi, (v - 0.5) / 0.5)
        if v <= -1.0:
            t = min((-v - 1.0) / 0.85, 1.0)
            return _lerp_rgb(c_grn_lo, c_grn_hi, t)
        av = -v
        if av < 0.5:
            return _lerp_rgb(c_neg_lo, c_neg_mid, av / 0.5)
        return _lerp_rgb(c_neg_mid, c_neg_hi, (av - 0.5) / 0.5)

    leg_colors = [_hex_to_rgb("#E3000B"), _hex_to_rgb("#008536"), c_white]
    return cell_color, leg_colors, False


def _draw_panel(ax, panel_label, data, y_bottom, y_top, x_left, label_w, data_w, cell_color, recolor):
    n_rows = len(REGIONS)
    total_rows = n_rows + 2  # group header + sub-col header + 22 data rows
    row_h = (y_top - y_bottom) / total_rows
    n_cols = data.shape[1]
    col_w = data_w / n_cols
    x_data = x_left + label_w
    x_right = x_data + data_w

    # Panel label (A / B) at upper-left corner
    ax.text(
        x_left - 0.003,
        y_top - 0.001,
        panel_label,
        fontsize=18.5,
        fontweight="bold",
        color="#000000",
        ha="right",
        va="bottom",
        family="DejaVu Sans",
    )

    # White background for full header and label column
    ax.add_patch(Rectangle((x_left, y_bottom), label_w + data_w, y_top - y_bottom,
                           facecolor="#FFFFFF", edgecolor="none", zorder=1))

    # Colored data cells + values
    y_data_top = y_top - 2 * row_h
    for r in range(n_rows):
        yc = y_data_top - (r + 1) * row_h
        # Row label (left-aligned with padding)
        ax.text(
            x_left + 0.004,
            yc + row_h * 0.5,
            REGIONS[r],
            fontsize=8.1,
            fontweight="bold",
            color="#000000",
            ha="left",
            va="center",
            zorder=4,
        )
        for c in range(n_cols):
            val = float(data[r, c])
            fc = cell_color(val)
            xc = x_data + c * col_w
            ax.add_patch(Rectangle((xc, yc), col_w, row_h,
                                   facecolor=fc, edgecolor="none", zorder=2))
            if recolor:
                tc = "#FFFFFF" if _luminance(fc) < 0.48 else "#111111"
            else:
                tc = "#000000"
            ax.text(
                xc + col_w * 0.5,
                yc + row_h * 0.5,
                f"{val:.2f}",
                fontsize=7.3,
                fontweight="bold",
                color=tc,
                ha="center",
                va="center",
                zorder=4,
            )

    # Group headers & sub-column headers
    col_cursor = 0
    group_boundaries = [0]
    y_grp = y_top - row_h
    y_sub = y_top - 2 * row_h
    for grp_name, sub_cols in GROUPS:
        span = len(sub_cols)
        xg = x_data + col_cursor * col_w
        wg = span * col_w
        ax.text(
            xg + wg * 0.5,
            y_grp + row_h * 0.5,
            grp_name,
            fontsize=9.4,
            fontweight="bold",
            color="#000000",
            ha="center",
            va="center",
            zorder=4,
        )
        for j, sname in enumerate(sub_cols):
            xs = x_data + (col_cursor + j) * col_w
            ax.text(
                xs + col_w * 0.5,
                y_sub + row_h * 0.5,
                sname,
                fontsize=7.7,
                fontweight="bold",
                color="#000000",
                ha="center",
                va="center",
                zorder=4,
            )
        col_cursor += span
        group_boundaries.append(col_cursor)

    # Grid lines
    # Horizontal thin lines between data rows
    for r in range(1, n_rows):
        yr = y_data_top - r * row_h
        ax.plot([x_left, x_right], [yr, yr], color="#222222", lw=0.55, zorder=5, solid_capstyle="butt")

    # Horizontal divider between group header and sub-header (starts at data columns)
    ax.plot([x_data, x_right], [y_grp, y_grp], color="#000000", lw=0.85, zorder=5, solid_capstyle="butt")
    # Horizontal divider between sub-header and first data row
    ax.plot([x_left, x_right], [y_sub, y_sub], color="#000000", lw=1.05, zorder=5, solid_capstyle="butt")

    # Vertical thin lines inside each group
    grp_set = set(group_boundaries)
    for c in range(1, n_cols):
        xc = x_data + c * col_w
        if c in grp_set:
            ax.plot([xc, xc], [y_bottom, y_top], color="#000000", lw=1.05, zorder=6, solid_capstyle="butt")
        else:
            ax.plot([xc, xc], [y_bottom, y_grp], color="#222222", lw=0.55, zorder=5, solid_capstyle="butt")

    # Vertical divider between row labels and data columns
    ax.plot([x_data, x_data], [y_bottom, y_top], color="#000000", lw=1.05, zorder=6, solid_capstyle="butt")

    # Crisp outer border around the table
    ax.add_patch(Rectangle((x_left, y_bottom), label_w + data_w, y_top - y_bottom,
                           facecolor="none", edgecolor="#000000", lw=1.2, zorder=7))


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cell_color, leg_colors, recolor = _build_color_fn()

    # Exact aspect ratio match to reference (3321 / 2111 = 1.5732)
    fig = plt.figure(figsize=(15.73, 10.0), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_axis_off()

    x_left = 0.020
    label_w = 0.094
    data_w = 0.880  # ends at 0.994

    # Panel A (top) and Panel B (bottom)
    _draw_panel(ax, "A", DATA_A, y_bottom=0.520, y_top=0.985,
                x_left=x_left, label_w=label_w, data_w=data_w,
                cell_color=cell_color, recolor=recolor)

    _draw_panel(ax, "B", DATA_B, y_bottom=0.036, y_top=0.501,
                x_left=x_left, label_w=label_w, data_w=data_w,
                cell_color=cell_color, recolor=recolor)

    # Bottom-left legend (3 swatch boxes matching reference style)
    leg_items = [
        (leg_colors[0], "变化率 > 0"),
        (leg_colors[1], "变化率 < 0"),
        (leg_colors[2], "变化率 = 0"),
    ]
    lx = x_left
    ly = 0.008
    bw = 0.031
    bh = 0.019
    for fc, txt in leg_items:
        ax.add_patch(Rectangle((lx, ly), bw, bh,
                               facecolor=fc, edgecolor="#000000", lw=1.0, zorder=5))
        ax.text(
            lx + bw + 0.006,
            ly + bh * 0.5,
            txt,
            fontsize=9.6,
            fontweight="bold",
            color="#000000",
            ha="left",
            va="center",
            zorder=5,
        )
        lx += bw + 0.072

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
