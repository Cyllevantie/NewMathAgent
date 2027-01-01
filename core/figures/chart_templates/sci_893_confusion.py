# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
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
    pal_env = (
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if cmap_env:
        return plt.get_cmap(cmap_env)
    if pal_env:
        cols = get_palette("auto")
        return LinearSegmentedColormap.from_list("custom_theme", cols, N=256)
    return LinearSegmentedColormap.from_list(
        "ref_inferno",
        [
            (0.00, "#020105"),
            (0.12, "#1A0B3B"),
            (0.24, "#3A0F62"),
            (0.36, "#6B1A6B"),
            (0.48, "#A93554"),
            (0.60, "#D35238"),
            (0.72, "#EB8D1F"),
            (0.86, "#F7C844"),
            (1.00, "#F3EF88"),
        ],
        N=256,
    )


def _build_data():
    y_labels = [
        # Block 1 (21 rows)
        "源A_亚型P",
        "源A_亚型B",
        "源B_主簇H",
        "源B_主簇K",
        "源B_主簇b",
        "源B_主簇l",
        "源B_主簇m",
        "源B_主簇y",
        "源B_主簇p",
        "源C_分泌态",
        "源D_簇1_A",
        "源D_簇1_L",
        "源E_前体态",
        "源F_状态P1",
        "源F_状态P2",
        "源F_状态P3",
        "源F_状态P4",
        "源F_状态P5",
        "源G_分支C1",
        "源G_分支C2",
        "源G_分支P",
        # Block 2 (13 rows)
        "源A_高敏a",
        "源A_高敏b",
        "源B_响应S",
        "源B_响应a",
        "源B_响应m",
        "源C_稳态R",
        "源D_簇2_A",
        "源D_簇2_M",
        "源E_成熟态",
        "源F_状态S1",
        "源F_状态S2",
        "源F_状态S3",
        "源G_响应H",
        # Block 3 (10 rows)
        "源A_基态a",
        "源A_基态b",
        "源B_基态",
        "源C_基态",
        "源D_基态",
        "源D_基态复合",
        "源E_基态",
        "源F_协同1",
        "源F_协同2",
        "源G_基态",
    ]

    x_labels = [
        # Block 1 (16 cols)
        "源A_亚型P",
        "源A_亚型B",
        "源B_主簇H",
        "源B_主簇K",
        "源B_主簇b",
        "源B_主簇l",
        "源B_主簇m",
        "源B_主簇y",
        "源B_主簇p",
        "源D_簇1_A",
        "源D_簇1_L",
        "源F_状态P1",
        "源F_状态P2",
        "源F_状态P3",
        "源F_状态P4",
        "源F_状态P5",
        # Block 2 (10 cols)
        "源A_高敏a",
        "源A_高敏b",
        "源B_响应S",
        "源B_响应a",
        "源B_响应m",
        "源D_簇2_A",
        "源D_簇2_M",
        "源F_状态S1",
        "源F_状态S2",
        "源F_状态S3",
        # Block 3 (7 cols)
        "源A_基态a",
        "源A_基态b",
        "源B_基态",
        "源D_基态",
        "源D_基态复合",
        "源F_协同1",
        "源F_协同2",
    ]

    n_rows, n_cols = len(y_labels), len(x_labels)
    mat = np.zeros((n_rows, n_cols), dtype=float)

    # Low ambient baseline noise inside blocks for authentic texture
    rng = np.random.default_rng(893)
    mat[:21, :16] = rng.uniform(0.02, 0.16, size=(21, 16))
    mat[21:34, 16:26] = rng.uniform(0.04, 0.24, size=(13, 10))
    mat[34:, 26:] = rng.uniform(0.08, 0.28, size=(10, 7))
    # Suppress a few dark pockets in Block 1 to match the reference
    mat[:21, :16] *= rng.choice([0.15, 0.75, 1.0], size=(21, 16), p=[0.45, 0.30, 0.25])

    # Explicit structural values transcribed from the reference heatmap
    block1_overrides = {
        0: {0: 0.99, 6: 0.93, 10: 0.56, 13: 0.72, 14: 0.22, 1: 0.02, 4: 0.05},
        1: {1: 0.95, 4: 0.67, 10: 0.24, 13: 0.26, 14: 0.16, 0: 0.02, 6: 0.08},
        2: {2: 0.98, 1: 0.68, 4: 0.12, 10: 0.24, 13: 0.24, 14: 0.19, 11: 0.14},
        3: {3: 0.99, 0: 0.58, 1: 0.62, 4: 0.10, 6: 0.18, 9: 0.18, 10: 0.44, 13: 0.12, 14: 0.68},
        4: {4: 0.98, 1: 0.76, 6: 0.14, 10: 0.44, 13: 0.26, 14: 0.22},
        5: {5: 0.99, 0: 0.52, 1: 0.58, 4: 0.10, 6: 0.16, 10: 0.60, 11: 0.42, 13: 0.72, 14: 0.24},
        6: {6: 0.99, 0: 0.49, 1: 0.44, 4: 0.10, 7: 0.18, 9: 0.22, 10: 0.56, 11: 0.26, 13: 0.74, 14: 0.26},
        7: {7: 0.99, 0: 0.20, 1: 0.55, 4: 0.34, 6: 0.20, 9: 0.26, 10: 0.48, 11: 0.22, 13: 0.42, 14: 0.22},
        8: {8: 0.99, 0: 0.46, 1: 0.48, 4: 0.20, 6: 0.16, 9: 0.32, 10: 0.62, 11: 0.22, 13: 0.40, 14: 0.28, 15: 0.26},
        9: {1: 0.48, 4: 0.85, 6: 0.14, 9: 0.99, 10: 0.64, 11: 0.20, 13: 0.42, 14: 0.28},
        10: {9: 0.99, 0: 0.36, 1: 0.38, 4: 0.82, 6: 0.22, 10: 0.48, 12: 0.36, 13: 0.44, 14: 0.40},
        11: {10: 0.99, 1: 0.46, 4: 0.74, 6: 0.22, 11: 0.40, 13: 0.36, 14: 0.20},
        12: {1: 0.46, 4: 0.68, 6: 0.24, 9: 0.52, 10: 0.58, 11: 0.38, 13: 0.28, 14: 0.24},
        13: {11: 0.99, 1: 0.52, 4: 0.86, 6: 0.16, 9: 0.78, 10: 0.42, 12: 0.26, 13: 0.28},
        14: {12: 0.99, 1: 0.48, 4: 0.92, 6: 0.22, 9: 0.72, 10: 0.44, 13: 0.16},
        15: {13: 0.99, 0: 0.30, 1: 0.62, 4: 0.20, 6: 0.74, 9: 0.44, 10: 0.66, 14: 0.18},
        16: {14: 0.99, 0: 0.76, 1: 0.32, 3: 0.24, 4: 0.16, 6: 0.58, 9: 0.36, 10: 0.64},
        17: {15: 0.99, 0: 0.32, 1: 0.30, 3: 0.20, 4: 0.18, 8: 0.76, 9: 0.56, 10: 0.62},
        18: {1: 0.95, 3: 0.24, 4: 0.42, 6: 0.22, 9: 0.60, 10: 0.36, 11: 0.32, 12: 0.35, 13: 0.36, 14: 0.18},
        19: {0: 0.42, 1: 0.52, 4: 0.65, 6: 0.22, 9: 0.48, 10: 0.46, 12: 0.24, 13: 0.62, 14: 0.32},
        20: {1: 0.85, 4: 0.74, 6: 0.24, 9: 0.54, 10: 0.46, 11: 0.30, 12: 0.38, 13: 0.52, 14: 0.28},
    }
    for r, cols in block1_overrides.items():
        for c, v in cols.items():
            mat[r, c] = v

    block2_overrides = {
        21: {16: 0.99, 17: 0.08, 18: 0.74, 22: 0.95, 24: 0.26, 25: 0.20},
        22: {17: 0.99, 16: 0.10, 19: 0.22, 20: 0.58, 22: 0.80, 23: 0.24, 25: 0.26},
        23: {18: 0.99, 16: 0.68, 17: 0.44, 20: 0.38, 21: 0.26, 22: 0.72, 24: 0.46, 25: 0.38},
        24: {19: 0.99, 17: 0.78, 20: 0.82, 21: 0.48, 22: 0.74, 23: 0.36, 24: 0.54, 25: 0.16},
        25: {20: 0.99, 17: 0.68, 18: 0.28, 19: 0.36, 21: 0.52, 22: 0.68, 23: 0.36, 24: 0.42},
        26: {17: 0.82, 18: 0.18, 19: 0.46, 20: 0.60, 21: 0.72, 22: 0.62, 23: 0.42, 24: 0.38},
        27: {21: 0.99, 17: 0.78, 19: 0.24, 20: 0.76, 22: 0.44, 23: 0.40, 24: 0.34},
        28: {22: 0.99, 17: 0.76, 19: 0.26, 20: 0.62, 21: 0.32, 23: 0.28, 24: 0.30},
        29: {17: 0.78, 19: 0.36, 20: 0.58, 21: 0.38, 22: 0.78, 23: 0.28, 24: 0.24},
        30: {23: 0.99, 17: 0.78, 18: 0.28, 19: 0.28, 20: 0.38, 21: 0.34, 22: 0.78, 24: 0.28},
        31: {24: 0.99, 17: 0.84, 18: 0.26, 19: 0.28, 20: 0.42, 21: 0.36, 22: 0.72, 23: 0.24},
        32: {25: 0.99, 16: 0.56, 17: 0.62, 18: 0.58, 19: 0.36, 20: 0.28, 21: 0.26, 22: 0.62, 23: 0.28},
        33: {17: 0.80, 18: 0.28, 19: 0.48, 20: 0.62, 21: 0.56, 22: 0.78, 23: 0.42, 24: 0.34},
    }
    for r, cols in block2_overrides.items():
        for c, v in cols.items():
            mat[r, c] = v

    block3_overrides = {
        34: {26: 0.99, 27: 0.06, 28: 0.44, 29: 0.46, 30: 0.26, 31: 0.24, 32: 0.94},
        35: {27: 0.99, 28: 0.52, 29: 0.62, 30: 0.46, 31: 0.22, 32: 0.86},
        36: {28: 0.99, 29: 0.80, 30: 0.48, 31: 0.54, 32: 0.80},
        37: {28: 0.94, 29: 0.78, 30: 0.42, 31: 0.62, 32: 0.78},
        38: {29: 0.99, 28: 0.96, 30: 0.56, 31: 0.94, 32: 0.40},
        39: {30: 0.99, 28: 0.95, 29: 0.96, 31: 0.72, 32: 0.36},
        40: {28: 0.98, 29: 0.96, 30: 0.56, 31: 0.58, 32: 0.32},
        41: {31: 0.99, 28: 0.92, 29: 0.74, 30: 0.48, 32: 0.44},
        42: {32: 0.99, 28: 0.80, 29: 0.72, 30: 0.42, 31: 0.24},
        43: {27: 0.22, 28: 0.82, 29: 0.72, 30: 0.58, 31: 0.34, 32: 0.24},
    }
    for r, cols in block3_overrides.items():
        for c, v in cols.items():
            mat[r, c] = v

    # Subtle realistic off-block leakage spots matching the reference
    off_block = [
        (0, 29, 0.08),
        (5, 29, 0.07),
        (7, 29, 0.14),
        (8, 16, 0.18),
        (8, 29, 0.18),
        (11, 29, 0.07),
        (12, 29, 0.08),
        (13, 29, 0.09),
        (16, 29, 0.07),
        (18, 29, 0.10),
        (19, 29, 0.12),
        (20, 29, 0.14),
        (26, 1, 0.05),
        (29, 1, 0.04),
        (36, 1, 0.05),
        (43, 1, 0.08),
    ]
    for r, c, v in off_block:
        mat[r, c] = v

    return np.clip(mat, 0.0, 1.0), y_labels, x_labels


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    mat, y_labels, x_labels = _build_data()
    cmap = _build_cmap()

    # Exact reference aspect ratio: 2244 / 2369 = 0.9472
    fig = plt.figure(figsize=(9.5, 10.03), dpi=240, facecolor="#FFFFFF")

    # Precise axes placement matching the reference visual density & whitespace
    ax = fig.add_axes([0.212, 0.192, 0.676, 0.782])
    cax = fig.add_axes([0.905, 0.192, 0.038, 0.782])

    im = ax.imshow(
        mat,
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        aspect="auto",
        interpolation="nearest",
    )

    ax.set_yticks(np.arange(len(y_labels)))
    ax.set_yticklabels(y_labels, fontsize=10.8, fontweight="bold", color="#000000")
    ax.set_xticks(np.arange(len(x_labels)))
    ax.set_xticklabels(
        x_labels,
        fontsize=10.8,
        fontweight="bold",
        color="#000000",
        rotation=90,
        va="top",
        ha="center",
    )
    ax.tick_params(axis="both", which="major", length=5.5, width=1.6, color="#000000", pad=4)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(1.8)
        spine.set_edgecolor("#000000")

    # Colorbar matching reference proportions and styling
    cb = fig.colorbar(im, cax=cax)
    cb.set_ticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    cb.set_ticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"])
    cb.ax.tick_params(labelsize=14.5, width=1.6, length=4.5, color="#000000", pad=5)
    for lbl in cb.ax.get_yticklabels():
        lbl.set_fontweight("bold")
        lbl.set_color("#000000")
    cb.outline.set_linewidth(1.8)
    cb.outline.set_edgecolor("#000000")

    # Outer group indicator bars & bold axis titles matching the reference
    fig.add_artist(
        plt.Line2D([0.062, 0.062], [0.206, 0.960], transform=fig.transFigure, color="#000000", linewidth=2.5)
    )
    fig.text(
        0.033,
        0.583,
        "原始系统状态标签",
        rotation=90,
        va="center",
        ha="center",
        fontsize=16.5,
        fontweight="bold",
        color="#000000",
    )

    fig.add_artist(
        plt.Line2D([0.224, 0.876], [0.068, 0.068], transform=fig.transFigure, color="#000000", linewidth=2.5)
    )
    fig.text(
        0.550,
        0.034,
        "自动分类器迁移标签",
        va="center",
        ha="center",
        fontsize=16.5,
        fontweight="bold",
        color="#000000",
    )

    # Invisible corner anchors to lock exact figure aspect ratio under bbox_inches='tight'
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.0)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.0)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
