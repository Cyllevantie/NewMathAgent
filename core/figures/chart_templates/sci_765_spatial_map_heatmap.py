# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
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


def _build_cmaps():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_cust = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        base = plt.get_cmap(env_cmap)
        cm_a = LinearSegmentedColormap.from_list(
            "re_a", ["#FFFFFF", base(0.25), base(0.55), base(0.80), base(0.95)]
        )
        cm_b = LinearSegmentedColormap.from_list(
            "re_b", ["#FFFFFF", base(0.20), base(0.48), base(0.76), base(1.0)]
        )
        cm_c = LinearSegmentedColormap.from_list(
            "re_c", [base(0.85), base(0.55), "#FFFFFF", base(0.25), base(0.05)]
        )
        return cm_a, cm_b, cm_c

    if env_pal or env_cust:
        pal = get_palette("auto")
        c0 = pal[0]
        c1 = pal[1 % len(pal)]
        c2 = pal[2 % len(pal)]
        c3 = pal[3 % len(pal)]
        cm_a = LinearSegmentedColormap.from_list("pal_a", ["#FFFFFF", c0])
        cm_b = LinearSegmentedColormap.from_list("pal_b", ["#FFFFFF", c1])
        cm_c = LinearSegmentedColormap.from_list("pal_c", [c2, "#FFFFFF", c3])
        return cm_a, cm_b, cm_c

    # Original Nature Climate Change exact palette
    cm_a = LinearSegmentedColormap.from_list(
        "orig_a",
        [
            (0.00, "#FFFFFF"),
            (0.10, "#F5F9F5"),
            (0.27, "#E3EEE4"),
            (0.45, "#BBD8BE"),
            (0.64, "#85BD93"),
            (0.82, "#459063"),
            (1.00, "#247247"),
        ],
    )
    cm_b = LinearSegmentedColormap.from_list(
        "orig_b",
        [
            (0.00, "#FFFFFF"),
            (0.08, "#F4F8FC"),
            (0.20, "#DCEAF6"),
            (0.35, "#B5D2EA"),
            (0.52, "#79ACD4"),
            (0.68, "#4A8AC2"),
            (0.85, "#1E62A5"),
            (1.00, "#0C4888"),
        ],
    )
    cm_c = LinearSegmentedColormap.from_list(
        "orig_c",
        [
            (0.00, "#F4B949"),
            (0.20, "#F9CF7F"),
            (0.38, "#F9DBA2"),
            (0.55, "#FFFFFF"),
            (0.72, "#FFFFFF"),
            (0.85, "#DAD6E8"),
            (1.00, "#6E6295"),
        ],
    )
    return cm_a, cm_b, cm_c


def _make_data():
    # 7 schemes (top to bottom) x 46 sub-regions across 7 macro-regions
    # Macro groups: 9 + 7 + 4 + 8 + 10 + 6 + 2 = 46
    groups = [
        ("北部与中部大区", 0, 9),
        ("南部大区", 9, 16),
        ("西北大区", 16, 20),
        ("中南大区", 20, 28),
        ("东部大区", 28, 38),
        ("东南大区", 38, 44),
        ("极区", 44, 46),
    ]
    col_labels = (
        [f"A{i:02d}" for i in range(1, 10)]
        + [f"B{i:02d}" for i in range(1, 8)]
        + [f"C{i:02d}" for i in range(1, 5)]
        + [f"D{i:02d}" for i in range(1, 9)]
        + [f"E{i:02d}" for i in range(1, 11)]
        + [f"F{i:02d}" for i in range(1, 7)]
        + [f"G{i:02d}" for i in range(1, 3)]
    )

    # Panel a: 置信比指标 (range 1..12)
    mat_a = np.array([
        # 0..8 (A01..A09)  9..15 (B01..B07)  16..19 (C)  20..27 (D01..D08)  28..37 (E01..E10)  38..43 (F01..F06)  44..45 (G)
        [3.2, 3.6, 3.1, 2.0, 1.5, 3.2, 5.2, 11.4, 9.8,   6.0, 6.2, 6.9, 6.0, 6.3, 4.9, 4.2,   2.1, 2.6, 2.7, 4.3,   4.4, 7.2, 5.6, 5.4, 4.8, 5.5, 6.0, 8.8,   2.5, 1.6, 1.5, 1.5, 3.1, 3.3, 3.8, 4.2, 5.8, 7.0,   9.6, 8.4, 5.0, 8.6, 5.6, 4.5,   2.0, 1.4],
        [3.1, 3.8, 2.8, 3.0, 2.1, 3.0, 4.2,  9.2, 9.4,   7.4, 7.2, 6.8, 7.4, 6.1, 5.4, 4.5,   2.5, 3.1, 3.4, 5.1,   5.3, 7.9, 6.4, 6.2, 5.5, 6.1, 6.6, 9.4,   3.0, 1.9, 1.8, 1.9, 3.6, 3.8, 4.2, 4.7, 6.6, 8.0,   9.4, 9.6, 5.5, 9.9, 6.1, 4.8,   2.1, 1.5],
        [2.3, 3.4, 3.2, 2.2, 1.6, 3.6, 5.4, 11.6,10.2,   6.6, 6.4, 6.6, 6.1, 9.8, 5.9, 4.5,   2.0, 2.4, 3.0, 5.0,   5.0, 7.5, 6.0, 5.8, 5.3, 5.9, 6.5,11.4,   2.6, 1.7, 1.6, 1.7, 3.2, 3.5, 5.1, 4.6, 7.0, 8.5,  11.4, 9.8, 5.6, 9.4, 6.0, 4.9,   1.9, 1.4],
        [2.1, 4.0, 3.6, 1.6, 1.3, 2.6, 3.1,  8.6, 8.1,   6.5, 5.5, 7.1, 5.9, 4.6, 3.5, 3.4,   1.6, 2.1, 2.4, 4.0,   4.4, 7.0, 5.4, 5.0, 4.6, 5.2, 5.7, 8.5,   2.0, 1.4, 1.3, 1.4, 2.2, 2.6, 2.8, 3.3, 5.1, 6.6,   9.1,10.8, 7.1, 8.5, 5.8, 4.4,   1.6, 1.3],
        [1.7, 3.1, 2.9, 1.5, 1.3, 2.5, 3.6,  9.8, 8.6,   6.4, 6.0, 8.8, 6.0, 4.7, 3.7, 3.4,   1.6, 2.1, 2.4, 4.1,   4.5, 7.3, 5.6, 5.2, 4.7, 5.4, 6.0, 9.0,   2.0, 1.4, 1.3, 1.4, 2.2, 2.6, 3.7, 3.5, 5.5, 7.1,  10.4,11.6, 6.6, 8.1, 5.9, 4.5,   1.6, 1.3],
        [1.6, 2.6, 2.2, 1.4, 1.2, 2.0, 2.6,  9.6, 8.6,   4.1, 4.5, 4.1, 3.5, 3.1, 2.6, 2.4,   1.4, 1.6, 1.9, 3.1,   3.0, 5.4, 4.0, 3.8, 3.5, 4.0, 4.4, 6.6,   1.6, 1.3, 1.2, 1.3, 1.7, 2.1, 2.6, 2.8, 4.4, 6.9,   7.9, 7.4, 4.4, 6.9, 4.0, 3.1,   1.4, 1.2],
        [1.2, 2.0, 1.9, 1.1, 1.0, 1.5, 2.0,  2.6, 2.5,   2.5, 2.4, 2.5, 2.1, 2.0, 1.9, 1.9,   1.1, 1.2, 1.3, 2.1,   2.0, 3.1, 2.4, 2.2, 2.0, 2.4, 2.5, 3.0,   1.4, 1.1, 1.1, 1.1, 1.2, 1.5, 1.6, 1.9, 2.5, 3.1,   3.4, 3.0, 2.4, 3.1, 2.1, 2.0,   1.2, 1.1],
    ], dtype=float)

    # Panel b: 校正后离散度 (range 0.1..1.7)
    mat_b = np.array([
        [1.64,1.58,1.64,0.34,0.30,0.30,0.24,0.18,0.15,  0.46,0.50,0.40,0.56,0.32,0.36,0.42,  1.64,0.82,1.12,0.50,  1.02,0.30,0.34,0.30,0.34,0.34,0.30,0.20,  1.64,1.26,1.20,1.60,0.84,0.78,1.44,0.50,0.62,0.56,  0.24,0.24,0.34,0.34,0.30,0.20,  1.36,1.58],
        [1.48,1.08,1.38,0.20,0.16,0.20,0.18,0.15,0.12,  0.30,0.30,0.26,0.36,0.24,0.25,0.28,  1.20,0.46,0.70,0.30,  0.66,0.20,0.24,0.20,0.24,0.24,0.20,0.15,  1.48,0.96,0.92,1.32,0.50,0.48,1.08,0.32,0.38,0.35,  0.16,0.15,0.24,0.24,0.20,0.15,  1.08,1.42],
        [1.54,1.00,1.34,0.24,0.18,0.22,0.18,0.14,0.12,  0.34,0.35,0.30,0.40,0.20,0.26,0.30,  1.24,0.50,0.74,0.32,  0.70,0.20,0.24,0.20,0.24,0.24,0.20,0.14,  1.50,0.96,0.90,1.30,0.54,0.50,1.02,0.35,0.40,0.36,  0.15,0.15,0.24,0.25,0.20,0.15,  1.12,1.54],
        [1.60,1.38,1.54,0.70,0.74,0.44,0.34,0.24,0.20,  0.46,0.50,0.40,0.56,0.34,0.40,0.44,  1.58,0.76,1.08,0.48,  0.98,0.30,0.34,0.30,0.34,0.34,0.30,0.20,  1.62,1.24,1.18,1.58,0.82,0.76,1.44,0.50,0.60,0.54,  0.24,0.22,0.34,0.34,0.30,0.20,  1.34,1.58],
        [1.58,1.36,1.48,0.64,0.68,0.42,0.32,0.23,0.19,  0.44,0.48,0.36,0.54,0.32,0.38,0.42,  1.54,0.74,1.02,0.46,  0.94,0.28,0.32,0.28,0.32,0.32,0.28,0.19,  1.58,1.18,1.12,1.54,0.78,0.72,1.34,0.48,0.58,0.52,  0.22,0.20,0.32,0.32,0.28,0.19,  1.28,1.52],
        [1.60,1.48,1.58,0.74,0.78,0.48,0.38,0.26,0.22,  0.60,0.64,0.54,0.70,0.44,0.54,0.58,  1.64,0.86,1.20,0.64,  1.14,0.38,0.44,0.38,0.44,0.44,0.38,0.25,  1.64,1.30,1.24,1.62,0.94,0.88,1.50,0.64,0.74,0.68,  0.30,0.26,0.44,0.44,0.38,0.25,  1.40,1.62],
        [1.62,1.58,1.62,1.48,1.54,1.02,0.72,0.50,0.40,  0.90,1.00,0.90,1.58,0.72,0.82,0.86,  1.66,1.12,1.58,0.86,  1.44,0.64,0.70,0.64,0.70,0.70,0.64,0.44,  1.66,1.54,1.54,1.66,1.24,1.20,1.64,0.94,1.04,0.98,  0.50,0.46,0.74,0.74,0.64,0.44,  1.56,1.66],
    ], dtype=float)

    # Panel c: 校正后覆盖率 (%) (range 70..100, mostly ~88-93 white, specific amber cells ~78-82)
    mat_c = np.full((7, 46), 90.0, dtype=float)
    amber_cells = [
        (0, 3, 79.5), (0, 28, 79.0), (0, 37, 79.2), (0, 42, 79.0), (0, 43, 79.0),
        (1, 0, 78.8), (1, 1, 78.2), (1, 2, 79.4), (1, 4, 80.5), (1, 5, 80.2), (1, 6, 79.5),
        (1, 14, 79.4), (1, 15, 79.2), (1, 20, 80.5), (1, 21, 80.2),
        (1, 28, 80.0), (1, 29, 80.0), (1, 30, 80.2), (1, 31, 80.0), (1, 32, 81.2),
        (1, 35, 79.4), (1, 36, 79.5), (1, 37, 80.0), (1, 42, 79.2), (1, 43, 79.2),
        (2, 4, 80.2), (2, 6, 81.0), (2, 14, 79.4), (2, 15, 79.2), (2, 19, 79.5), (2, 20, 80.0),
        (2, 22, 81.2), (2, 28, 81.0), (2, 30, 80.2), (2, 31, 80.2), (2, 35, 81.0),
        (3, 4, 80.2), (3, 5, 80.5), (3, 14, 79.5), (3, 15, 79.2),
        (3, 28, 80.5), (3, 32, 81.2), (3, 34, 81.0), (3, 35, 80.2), (3, 42, 80.0), (3, 43, 80.0),
        (4, 0, 79.4), (4, 3, 80.2), (4, 4, 79.5), (4, 14, 79.4), (4, 15, 79.2),
        (4, 20, 81.0), (4, 28, 81.2), (4, 30, 80.5), (4, 31, 81.0), (4, 34, 80.2),
        (4, 41, 80.2), (4, 42, 80.2), (4, 43, 80.0),
        (5, 1, 79.4), (5, 6, 81.2), (5, 8, 81.0), (5, 19, 80.5), (5, 20, 80.2),
        (5, 21, 81.0), (5, 28, 81.2), (5, 34, 80.2),
        (6, 3, 79.4), (6, 29, 80.2), (6, 30, 80.2),
    ]
    for r, c, v in amber_cells:
        mat_c[r, c] = v - 2.6

    # Cell border highlights: list of (row, col, color, lw)
    boxes_a = (
        [(0, c, "#222222", 1.0) for c in (7, 41)]
        + [(0, c, "#7F7F7F", 0.85) for c in (0, 3, 6, 8, 10, 12, 13, 19, 22, 34, 38, 42)]
        + [(1, c, "#222222", 1.0) for c in (41, 7, 13)]
        + [(1, c, "#7F7F7F", 0.85) for c in (3, 8, 12, 19, 20, 27, 34, 38)]
        + [(2, c, "#222222", 1.0) for c in (1, 3, 5, 6, 7, 8, 9, 13, 14, 20, 22, 24, 27, 29, 34, 36, 37, 38, 39, 41, 42, 43, 15)]
        + [(2, c, "#7F7F7F", 0.85) for c in (4, 11, 12, 16, 19, 21, 25, 33, 35)]
        + [(3, c, "#222222", 1.0) for c in (11, 39)]
        + [(3, c, "#7F7F7F", 0.85) for c in (7, 8, 12, 13, 41)]
        + [(4, c, "#222222", 1.0) for c in (0, 2, 7, 8, 11, 12, 38, 39, 40, 28, 32, 34)]
        + [(4, c, "#7F7F7F", 0.85) for c in (13, 21, 27, 36, 41, 1, 5)]
        + [(5, c, "#222222", 1.0) for c in (1, 30)]
        + [(5, c, "#7F7F7F", 0.85) for c in (7, 33, 35, 36)]
        + [(6, c, "#222222", 1.0) for c in (31,)]
        + [(6, c, "#7F7F7F", 0.85) for c in (30,)]
    )

    boxes_b = (
        [(0, c, "#7F7F7F", 0.85) for c in (0, 2)]
        + [(1, c, "#222222", 0.95) for c in (3, 4, 5, 6, 7, 8, 10, 11, 13, 14, 15, 17, 19, 21, 22, 23, 24, 25, 26, 27, 30, 32, 33, 35, 36, 39, 40, 41)]
        + [(1, c, "#7F7F7F", 0.80) for c in (9, 12, 29, 31, 34, 37, 38, 42, 43)]
        + [(2, c, "#222222", 0.95) for c in (3, 4, 5, 6, 7, 8, 13, 14, 17, 19, 21, 23, 24)]
        + [(2, c, "#7F7F7F", 0.80) for c in (10, 11, 15, 22, 25, 26, 27, 30, 32, 33, 35, 36, 37, 39, 40, 41, 45)]
        + [(3, c, "#7F7F7F", 0.85) for c in (0, 2)]
        + [(4, c, "#222222", 0.95) for c in (0, 2, 25, 39, 41)]
        + [(4, c, "#7F7F7F", 0.80) for c in (10, 12, 17, 21, 22, 24, 28, 29, 32, 33, 35, 36, 37, 40, 42, 45)]
    )

    boxes_c = (
        [(0, c, "#222222", 0.95) for c in (0, 2, 4, 5, 7, 8, 10, 14, 16, 17, 18, 21, 24, 26, 31, 33)]
        + [(0, c, "#7F7F7F", 0.80) for c in (1, 12, 13, 22, 29, 30, 32, 34, 35, 36)]
        + [(1, c, "#222222", 0.95) for c in (10, 12, 13, 18, 38)]
        + [(1, c, "#7F7F7F", 0.80) for c in (17, 24, 26, 39, 40, 41, 44)]
        + [(2, c, "#222222", 0.95) for c in (0, 1, 2, 11, 16, 17, 18, 26, 36, 40, 41, 44)]
        + [(2, c, "#7F7F7F", 0.80) for c in (12, 24, 27, 38, 39, 43)]
        + [(3, c, "#222222", 0.95) for c in (31,)]
        + [(3, c, "#7F7F7F", 0.80) for c in (10, 13, 17, 24, 25, 40, 41)]
        + [(4, c, "#222222", 0.95) for c in (5, 8, 15, 17, 18, 21, 26, 39)]
        + [(4, c, "#7F7F7F", 0.80) for c in (12, 22, 29, 32, 42)]
        + [(5, c, "#222222", 0.95) for c in (12, 25, 32, 33)]
        + [(5, c, "#7F7F7F", 0.80) for c in (0, 1, 4, 11, 14, 27, 39, 42, 43)]
        + [(6, c, "#7F7F7F", 0.85) for c in (4, 12)]
    )

    ylabels_a = [
        "分区方案 (6.46) [优:3, 次:12]",
        "域内分区方案 (6.98) [优:3, 次:8]",
        "分区＋基准 (7.30) [优:23, 次:9]",
        "大区方案 (6.20) [优:2, 次:5]",
        "大区＋基准 (6.50) [优:12, 次:7]",
        "基准序列 (5.77) [优:2, 次:4]",
        "原始先验 (4.86) [优:1, 次:1]",
    ]
    ylabels_b = [
        "分区方案 (0.81) [优:0, 次:2]",
        "域内分区方案 (0.60) [优:28, 次:9]",
        "分区＋基准 (0.67) [优:13, 次:17]",
        "大区方案 (0.81) [优:0, 次:2]",
        "大区＋基准 (0.70) [优:5, 次:16]",
        "基准序列 (0.91) [优:0, 次:0]",
        "原始先验 (1.36) [优:0, 次:0]",
    ]
    ylabels_c = [
        "分区方案 (91) [优:16, 次:10]",
        "域内分区方案 (88) [优:5, 次:7]",
        "分区＋基准 (91) [优:12, 次:6]",
        "大区方案 (91) [优:1, 次:7]",
        "大区＋基准 (90) [优:8, 次:5]",
        "基准序列 (91) [优:4, 次:9]",
        "原始先验 (93) [优:0, 次:2]",
    ]

    return (
        groups,
        col_labels,
        (mat_a, mat_b, mat_c),
        (boxes_a, boxes_b, boxes_c),
        (ylabels_a, ylabels_b, ylabels_c),
    )


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cm_a, cm_b, cm_c = _build_cmaps()
    groups, col_labels, mats, boxes_list, ylabels_list = _make_data()

    # Exact aspect ratio matching 2165x1742 (AR=1.2428)
    fig = plt.figure(figsize=(12.428, 10.0), facecolor="#FFFFFF")

    # Invisible full-bleed anchor to prevent bbox_inches='tight' from altering AR
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.plot([0.002, 0.998], [0.002, 0.998], alpha=0.001, color="#FFFFFF")
    ax_anchor.set_xlim(0, 1)
    ax_anchor.set_ylim(0, 1)

    panel_specs = [
        {
            "tag": "a",
            "rect": [0.242, 0.808, 0.742, 0.165],
            "cax_rect": [0.428, 0.729, 0.370, 0.016],
            "vmin": 1.0,
            "vmax": 12.0,
            "ticks": [2, 4, 6, 8, 10, 12],
            "clabel": "置信比指标",
            "cmap": cm_a,
            "tag_y": 0.992,
            "ylab_y": 0.890,
        },
        {
            "tag": "b",
            "rect": [0.242, 0.468, 0.742, 0.165],
            "cax_rect": [0.428, 0.389, 0.370, 0.016],
            "vmin": 0.1,
            "vmax": 1.7,
            "ticks": [0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6],
            "clabel": "校正后离散度",
            "cmap": cm_b,
            "tag_y": 0.652,
            "ylab_y": 0.550,
        },
        {
            "tag": "c",
            "rect": [0.242, 0.128, 0.742, 0.165],
            "cax_rect": [0.428, 0.049, 0.370, 0.016],
            "vmin": 70.0,
            "vmax": 100.0,
            "ticks": [70, 75, 80, 85, 90, 95, 100],
            "clabel": "校正后覆盖率 (%)",
            "cmap": cm_c,
            "tag_y": 0.312,
            "ylab_y": 0.210,
        },
    ]

    dividers = [9, 16, 20, 28, 38, 44]

    for idx, spec in enumerate(panel_specs):
        ax = fig.add_axes(spec["rect"])
        im = ax.imshow(
            mats[idx],
            cmap=spec["cmap"],
            vmin=spec["vmin"],
            vmax=spec["vmax"],
            aspect="auto",
            interpolation="nearest",
        )

        # Dashed macro-region dividers
        for d in dividers:
            ax.axvline(d - 0.5, color="#7A7A7A", linestyle=(0, (4, 3)), linewidth=0.95, zorder=3)

        # Cell highlight borders (draw grey first, then dark black on top)
        for r, c, col, lw in sorted(boxes_list[idx], key=lambda item: (item[2] == "#222222")):
            rect = Rectangle(
                (c - 0.5, r - 0.5),
                1.0,
                1.0,
                fill=False,
                edgecolor=col,
                linewidth=lw,
                zorder=4 if col == "#222222" else 3.5,
            )
            ax.add_patch(rect)

        # Spines
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_color("#2A2A2A")
            sp.set_linewidth(0.85)

        # Y ticks & labels
        ax.set_yticks(np.arange(7))
        ax.set_yticklabels(ylabels_list[idx], fontsize=10.0, color="#1A1A1A")
        ax.tick_params(axis="y", length=4, width=0.8, color="#2A2A2A", pad=5)

        # X ticks & labels
        ax.set_xticks(np.arange(46))
        ax.set_xticklabels(col_labels, rotation=90, ha="center", va="top", fontsize=9.0, color="#1A1A1A")
        ax.tick_params(axis="x", length=3.5, width=0.75, color="#2A2A2A", pad=3)

        # Macro-region headers above top spine
        for name, start, end in groups:
            center = (start + end - 1) / 2.0
            ax.text(
                center,
                -0.78,
                name,
                ha="center",
                va="bottom",
                fontsize=10.2,
                color="#1A1A1A",
                clip_on=False,
            )

        # Panel letter & rotated y-axis title
        fig.text(
            0.008,
            spec["tag_y"],
            spec["tag"],
            fontsize=15.0,
            fontweight="bold",
            ha="left",
            va="top",
            color="#111111",
        )
        fig.text(
            0.018,
            spec["ylab_y"],
            "评估方案",
            fontsize=11.5,
            ha="center",
            va="center",
            rotation=90,
            color="#1A1A1A",
        )

        # Horizontal colorbar centered below heatmap
        cax = fig.add_axes(spec["cax_rect"])
        cb = fig.colorbar(im, cax=cax, orientation="horizontal")
        cb.set_ticks(spec["ticks"])
        cb.ax.tick_params(labelsize=8.8, length=3.5, width=0.75, color="#2A2A2A", pad=3)
        cb.outline.set_edgecolor("#2A2A2A")
        cb.outline.set_linewidth(0.8)
        cb.set_label(spec["clabel"], fontsize=10.6, labelpad=4, color="#1A1A1A")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
