# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.cm import ScalarMappable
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


def _build_cmap_and_legend_color():
    """Return continuous colormap, legend circle color, and recolor flag."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_cust = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        return cmap, "#9E9E9E", True

    if env_pal or env_cust:
        pal = get_palette("auto")
        if pal and len(pal) >= 2:
            c_mid1 = pal[0]
            c_mid2 = pal[min(1, len(pal) - 1)]
            c_dark = pal[min(2, len(pal) - 1)]
            cmap = mcolors.LinearSegmentedColormap.from_list(
                "custom_dotplot",
                [(0.0, "#F7F9FB"), (0.30, c_mid1), (0.68, c_mid2), (1.0, c_dark)],
            )
            return cmap, "#9E9E9E", True

    # Source-faithful warm-white -> salmon -> crimson -> deep burgundy ramp
    cmap = mcolors.LinearSegmentedColormap.from_list(
        "cell_reds",
        [
            (0.00, "#FAF6F5"),
            (0.18, "#F2DFD9"),
            (0.36, "#E6A391"),
            (0.58, "#DF5642"),
            (0.78, "#CC1F1F"),
            (1.00, "#760207"),
        ],
    )
    return cmap, "#A8A8A8", False


def _pct_to_size(pct):
    """Map group fraction (%) to scatter area (pt^2) matching source visual scale."""
    return np.power(np.clip((np.asarray(pct, dtype=float) - 14.0) / 62.0, 0.05, 1.35), 1.55) * 96.0 + 3.0


def _build_top_data():
    rows = [
        "初始稳态簇 A",
        "辅助稳态簇 B",
        "分化倾向簇 C",
        "过渡阶段 A1-A3",
        "过渡阶段 A3-A4",
        "中间态簇 In",
        "进阶态簇 B",
        "前置重组期",
        "细线状态期",
        "偶合状态期",
        "浓缩峰值期",
        "双稳/次级期",
        "圆形阶段 1-3",
        "圆形阶段 4-6",
        "圆形阶段 7-8",
        "延展阶段 9-10",
        "延展阶段 11-13",
        "延展阶段 14-16",
    ]
    cols = (
        [f"稳态{i:02d}" for i in range(1, 7)]
        + [f"跃迁{i:02d}" for i in range(7, 14)]
        + [f"耦合{i:02d}" for i in range(14, 18)]
        + [f"峰值{i:02d}" for i in range(18, 25)]
        + [f"周期{i:02d}" for i in range(25, 32)]
        + [f"延展{i:02d}" for i in range(32, 42)]
    )

    # (row_idx, col_idx, fraction_pct, mean_response)
    entries = [
        # Row 0: 初始稳态簇 A
        (0, 0, 78, 1.35), (0, 1, 74, 1.05), (0, 2, 62, 1.25), (0, 3, 48, 1.10),
        (0, 4, 24, 0.08), (0, 7, 50, 0.90), (0, 8, 35, 0.65), (0, 10, 75, 1.15),
        (0, 12, 22, 0.05), (0, 13, 30, 0.35), (0, 14, 42, 0.72), (0, 27, 42, 0.15),
        (0, 30, 44, 0.12), (0, 34, 30, 0.08),
        # Row 1: 辅助稳态簇 B
        (1, 0, 36, 0.72), (1, 1, 72, 1.08), (1, 2, 45, 1.15), (1, 3, 46, 1.05),
        (1, 4, 46, 0.95), (1, 7, 48, 0.85), (1, 8, 32, 0.75), (1, 10, 70, 0.95),
        (1, 13, 30, 0.25), (1, 14, 36, 0.62), (1, 17, 34, 0.12), (1, 18, 22, 0.10),
        (1, 19, 22, 0.25), (1, 21, 32, 0.30), (1, 27, 38, 0.25), (1, 30, 36, 0.12),
        (1, 34, 24, 0.10),
        # Row 2: 分化倾向簇 C
        (2, 1, 74, 1.25), (2, 2, 68, 1.15), (2, 3, 66, 1.10), (2, 4, 72, 1.32),
        (2, 5, 60, 1.18), (2, 7, 55, 0.92), (2, 8, 22, 0.20), (2, 10, 72, 1.10),
        (2, 13, 30, 0.35), (2, 14, 34, 0.32), (2, 17, 30, 0.18), (2, 18, 34, 0.12),
        (2, 19, 24, 0.22), (2, 27, 36, 0.20), (2, 30, 32, 0.25), (2, 34, 34, 0.12),
        # Row 3: 过渡阶段 A1-A3
        (3, 1, 76, 0.85), (3, 2, 42, 0.72), (3, 3, 36, 0.65), (3, 5, 32, 0.38),
        (3, 6, 72, 1.20), (3, 7, 66, 1.00), (3, 8, 40, 1.02), (3, 9, 22, 0.20),
        (3, 10, 76, 1.12), (3, 12, 70, 0.85), (3, 13, 34, 0.55), (3, 14, 38, 0.48),
        (3, 17, 30, 0.12), (3, 23, 22, 0.20), (3, 27, 36, 0.18), (3, 30, 32, 0.18),
        (3, 34, 34, 0.12),
        # Row 4: 过渡阶段 A3-A4
        (4, 1, 78, 0.45), (4, 2, 24, 0.35), (4, 6, 74, 1.22), (4, 7, 54, 0.90),
        (4, 8, 45, 1.08), (4, 9, 36, 0.95), (4, 10, 78, 1.22), (4, 11, 22, 0.40),
        (4, 12, 28, 0.42), (4, 13, 46, 0.75), (4, 14, 62, 0.88), (4, 17, 34, 0.15),
        (4, 23, 34, 0.18), (4, 27, 36, 0.18), (4, 30, 30, 0.20), (4, 34, 34, 0.12),
        # Row 5: 中间态簇 In
        (5, 1, 48, 0.28), (5, 5, 22, 0.25), (5, 6, 52, 0.85), (5, 7, 50, 0.82),
        (5, 8, 48, 1.05), (5, 9, 36, 0.92), (5, 10, 80, 1.28), (5, 11, 46, 1.25),
        (5, 13, 46, 0.78), (5, 14, 56, 0.82), (5, 17, 42, 0.18), (5, 18, 38, 0.22),
        (5, 23, 34, 0.18), (5, 27, 36, 0.18), (5, 30, 30, 0.20), (5, 34, 34, 0.10),
        # Row 6: 进阶态簇 B
        (6, 1, 30, 0.12), (6, 6, 44, 0.85), (6, 7, 34, 0.65), (6, 8, 32, 0.82),
        (6, 9, 32, 0.88), (6, 10, 74, 1.20), (6, 11, 46, 1.28), (6, 12, 34, 0.18),
        (6, 13, 36, 0.45), (6, 14, 52, 0.78), (6, 17, 30, 0.25), (6, 19, 32, 0.22),
        (6, 23, 34, 0.22), (6, 27, 36, 0.18), (6, 30, 32, 0.18), (6, 34, 34, 0.12),
        # Row 7: 前置重组期
        (7, 6, 28, 0.15), (7, 7, 22, 0.18), (7, 8, 28, 0.35), (7, 9, 30, 0.42),
        (7, 10, 70, 1.25), (7, 12, 70, 1.20), (7, 13, 62, 1.18), (7, 14, 68, 1.25),
        (7, 17, 44, 0.32), (7, 18, 34, 0.20), (7, 19, 38, 0.55), (7, 23, 32, 0.12),
        (7, 27, 38, 0.20), (7, 30, 32, 0.20), (7, 34, 20, 0.15),
        # Row 8: 细线状态期
        (8, 8, 26, 0.35), (8, 10, 34, 0.30), (8, 14, 48, 1.15), (8, 15, 24, 0.45),
        (8, 17, 42, 0.35), (8, 18, 34, 0.25), (8, 19, 38, 0.65), (8, 22, 22, 0.12),
        (8, 23, 36, 0.18), (8, 27, 38, 0.22), (8, 30, 32, 0.20),
        # Row 9: 偶合状态期
        (9, 10, 26, 0.15), (9, 16, 38, 1.15), (9, 17, 44, 0.68), (9, 18, 34, 0.38),
        (9, 19, 38, 0.62), (9, 23, 38, 0.22), (9, 27, 40, 0.28), (9, 30, 32, 0.22),
        (9, 33, 22, 0.12),
        # Row 10: 浓缩峰值期
        (10, 10, 64, 0.45), (10, 13, 58, 1.18), (10, 14, 22, 0.12), (10, 15, 36, 1.05),
        (10, 17, 86, 1.25), (10, 18, 74, 1.32), (10, 19, 74, 1.25), (10, 20, 36, 1.02),
        (10, 21, 36, 1.08), (10, 22, 34, 0.20), (10, 23, 44, 0.35), (10, 27, 42, 0.25),
        (10, 30, 30, 0.20), (10, 33, 50, 0.55),
        # Row 11: 双稳/次级期
        (11, 10, 30, 0.22), (11, 15, 34, 0.45), (11, 17, 80, 0.85), (11, 18, 44, 0.65),
        (11, 19, 48, 0.45), (11, 21, 48, 1.18), (11, 22, 74, 1.22), (11, 23, 76, 1.30),
        (11, 27, 46, 0.32), (11, 30, 32, 0.22), (11, 32, 24, 0.30), (11, 33, 52, 0.42),
        (11, 35, 22, 0.15),
        # Row 12: 圆形阶段 1-3
        (12, 15, 20, 0.05), (12, 17, 36, 0.15), (12, 19, 28, 0.25), (12, 22, 70, 0.80),
        (12, 23, 76, 1.22), (12, 24, 72, 1.22), (12, 25, 72, 1.20), (12, 26, 54, 0.82),
        (12, 27, 72, 1.15), (12, 29, 46, 0.80), (12, 30, 48, 0.88), (12, 33, 34, 0.42),
        (12, 36, 24, 0.12), (12, 37, 24, 0.10), (12, 38, 32, 0.32), (12, 39, 20, 0.10),
        (12, 40, 22, 0.25),
        # Row 13: 圆形阶段 4-6
        (13, 22, 22, 0.10), (13, 23, 42, 0.22), (13, 24, 74, 1.22), (13, 25, 74, 1.22),
        (13, 26, 74, 1.18), (13, 27, 74, 1.18), (13, 28, 62, 1.15), (13, 29, 64, 1.18),
        (13, 30, 70, 1.25), (13, 31, 46, 0.85), (13, 32, 36, 0.72), (13, 33, 52, 0.78),
        (13, 34, 34, 0.45), (13, 36, 26, 0.25), (13, 37, 34, 0.35), (13, 38, 36, 0.65),
        (13, 39, 34, 0.42), (13, 40, 30, 0.30),
        # Row 14: 圆形阶段 7-8
        (14, 21, 20, 0.10), (14, 23, 32, 0.20), (14, 24, 34, 0.18), (14, 25, 64, 0.85),
        (14, 26, 66, 0.90), (14, 27, 50, 0.82), (14, 28, 68, 1.15), (14, 29, 56, 0.85),
        (14, 30, 32, 0.12), (14, 31, 60, 1.02), (14, 32, 60, 1.05), (14, 33, 72, 1.12),
        (14, 34, 58, 0.95), (14, 35, 62, 1.18), (14, 36, 62, 1.20), (14, 37, 50, 0.95),
        (14, 38, 48, 0.78), (14, 39, 48, 0.68), (14, 40, 30, 0.20),
        # Row 15: 延展阶段 9-10
        (15, 17, 30, 0.08), (15, 25, 22, 0.18), (15, 26, 48, 0.48), (15, 28, 66, 1.18),
        (15, 29, 52, 0.45), (15, 31, 62, 1.08), (15, 32, 64, 1.18), (15, 33, 70, 1.22),
        (15, 34, 66, 1.20), (15, 35, 64, 1.22), (15, 36, 62, 1.22), (15, 37, 60, 1.20),
        (15, 38, 52, 0.90), (15, 39, 52, 0.85), (15, 40, 24, 0.20),
        # Row 16: 延展阶段 11-13
        (16, 24, 22, 0.15), (16, 25, 20, 0.12), (16, 32, 40, 0.65), (16, 33, 38, 0.42),
        (16, 35, 62, 1.22), (16, 36, 70, 1.25), (16, 37, 74, 1.28), (16, 38, 64, 1.05),
        (16, 39, 64, 1.12), (16, 40, 34, 0.72),
        # Row 17: 延展阶段 14-16
        (17, 33, 30, 0.30), (17, 36, 66, 1.25), (17, 37, 72, 1.28), (17, 38, 32, 0.55),
        (17, 39, 58, 1.08), (17, 40, 28, 1.38),
    ]
    return rows, cols, entries


def _build_bottom_data():
    rows = [
        "支撑簇 A",
        "调控簇 B",
        "响应簇 C",
        "传输簇 D",
        "边界簇 E",
        "通道簇 F",
        "外围簇 G",
        "交互簇 H",
    ]
    cols = (
        [f"支构{i:02d}" for i in range(1, 5)]
        + [f"调控{i:02d}" for i in range(5, 11)]
        + [f"响应{i:02d}" for i in range(11, 16)]
        + [f"传输{i:02d}" for i in range(16, 21)]
        + [f"边界{i:02d}" for i in range(21, 26)]
        + [f"通道{i:02d}" for i in range(26, 34)]
        + [f"外围{i:02d}" for i in range(34, 41)]
        + [f"交互{i:02d}" for i in range(41, 45)]
    )

    entries = [
        # Row 0: 支撑簇 A
        (0, 0, 78, 1.22), (0, 1, 78, 1.25), (0, 2, 78, 1.28), (0, 3, 72, 1.20),
        (0, 4, 20, 0.08), (0, 5, 30, 0.18), (0, 20, 32, 0.12), (0, 22, 24, 0.08),
        (0, 23, 22, 0.08), (0, 30, 34, 0.15), (0, 31, 30, 0.12), (0, 33, 32, 0.12),
        # Row 1: 调控簇 B
        (1, 3, 32, 0.25), (1, 4, 74, 1.25), (1, 5, 74, 1.18), (1, 6, 60, 1.15),
        (1, 7, 60, 1.18), (1, 8, 64, 1.20), (1, 9, 36, 1.10), (1, 20, 34, 0.22),
        (1, 34, 22, 0.15), (1, 35, 36, 0.65),
        # Row 2: 响应簇 C
        (2, 3, 28, 0.15), (2, 4, 24, 0.18), (2, 5, 34, 0.45), (2, 10, 78, 1.25),
        (2, 11, 60, 1.18), (2, 12, 76, 1.25), (2, 13, 36, 1.15), (2, 14, 36, 1.12),
        (2, 16, 22, 0.12), (2, 17, 24, 0.12), (2, 20, 32, 0.18), (2, 28, 36, 0.55),
        (2, 35, 70, 1.22), (2, 40, 38, 0.28),
        # Row 3: 传输簇 D
        (3, 3, 22, 0.12), (3, 5, 48, 0.60), (3, 8, 32, 0.85), (3, 9, 20, 0.12),
        (3, 15, 78, 1.22), (3, 16, 76, 1.22), (3, 17, 74, 1.22), (3, 18, 72, 1.18),
        (3, 19, 60, 1.20), (3, 20, 76, 1.22), (3, 21, 38, 0.42), (3, 22, 38, 0.52),
        (3, 23, 24, 0.40), (3, 29, 46, 0.30), (3, 30, 38, 0.20), (3, 32, 48, 0.32),
        (3, 34, 38, 1.10), (3, 35, 34, 0.40), (3, 36, 30, 0.20), (3, 37, 20, 0.10),
        (3, 40, 28, 0.15),
        # Row 4: 边界簇 E
        (4, 2, 20, 0.10), (4, 3, 34, 0.15), (4, 5, 58, 0.58), (4, 9, 32, 0.92),
        (4, 15, 66, 0.90), (4, 16, 58, 0.72), (4, 17, 58, 0.68), (4, 18, 54, 0.78),
        (4, 20, 48, 0.55), (4, 21, 74, 1.15), (4, 22, 74, 1.20), (4, 23, 76, 1.22),
        (4, 24, 62, 1.18), (4, 29, 48, 0.45), (4, 30, 46, 0.25), (4, 32, 52, 0.42),
        (4, 34, 48, 1.15), (4, 35, 32, 0.15), (4, 36, 28, 0.22), (4, 37, 20, 0.10),
        (4, 40, 20, 0.10),
        # Row 5: 通道簇 F
        (5, 0, 66, 1.18), (5, 20, 62, 0.95), (5, 25, 74, 1.22), (5, 26, 62, 1.20),
        (5, 27, 62, 1.18), (5, 28, 62, 1.12), (5, 29, 74, 1.18), (5, 30, 62, 1.15),
        (5, 31, 50, 1.12), (5, 32, 74, 1.20), (5, 36, 32, 0.45), (5, 41, 66, 0.98),
        # Row 6: 外围簇 G
        (6, 4, 22, 0.12), (6, 5, 20, 0.10), (6, 9, 22, 0.12), (6, 15, 30, 0.18),
        (6, 16, 30, 0.18), (6, 18, 32, 0.25), (6, 20, 30, 0.28), (6, 21, 54, 0.55),
        (6, 22, 36, 0.30), (6, 24, 48, 1.10), (6, 29, 70, 1.12), (6, 30, 62, 1.10),
        (6, 31, 48, 1.12), (6, 32, 78, 1.20), (6, 33, 70, 1.15), (6, 34, 48, 1.15),
        (6, 35, 62, 1.18), (6, 36, 62, 1.20), (6, 37, 62, 1.18), (6, 38, 62, 1.18),
        (6, 39, 62, 1.18), (6, 41, 38, 0.55),
        # Row 7: 交互簇 H
        (7, 12, 24, 0.25), (7, 24, 36, 0.85), (7, 28, 34, 0.50), (7, 30, 30, 0.22),
        (7, 32, 32, 0.25), (7, 35, 32, 0.25), (7, 40, 74, 1.22), (7, 41, 64, 1.20),
        (7, 42, 62, 1.20), (7, 43, 62, 1.22),
    ]
    return rows, cols, entries


def _draw_dot_panel(ax, rows, cols, entries, cmap, norm, title=None, size_scale=1.0):
    n_rows = len(rows)
    n_cols = len(cols)

    arr = np.asarray(entries, dtype=float)
    r_idx = arr[:, 0]
    c_idx = arr[:, 1]
    pct = arr[:, 2]
    val = arr[:, 3]

    ax.scatter(
        c_idx,
        r_idx,
        s=_pct_to_size(pct) * size_scale,
        c=val,
        cmap=cmap,
        norm=norm,
        edgecolors="#1F1F1F",
        linewidths=0.65,
        zorder=3,
    )

    ax.set_xlim(-0.75, n_cols - 0.25)
    ax.set_ylim(n_rows - 0.15, -0.85)

    ax.set_xticks(np.arange(n_cols))
    ax.set_xticklabels(cols, rotation=90, ha="center", va="top", fontsize=7.6, color="#111111")
    ax.set_yticks(np.arange(n_rows))
    ax.set_yticklabels(rows, ha="right", va="center", fontsize=8.4, color="#111111")

    ax.tick_params(axis="both", which="major", direction="out", length=3.8, width=1.15, color="#111111", pad=3.5)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(1.25)

    if title:
        ax.set_title(title, loc="left", fontsize=12.5, fontweight="normal", color="#111111", pad=8)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, legend_gray, _ = _build_cmap_and_legend_color()
    norm = mcolors.Normalize(vmin=0.0, vmax=1.5)

    # Exact aspect ratio matching source (2945 x 1706, AR = 1.7263)
    fig = plt.figure(figsize=(12.0, 6.952), dpi=240, facecolor="#FFFFFF")

    # Invisible full-canvas anchor to lock aspect ratio under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.plot([0.001, 0.999], [0.001, 0.999], alpha=0.0, linewidth=0.0)

    # Panel positions tuned 1:1 to source geometry (same column pitch ~0.0168 fig-width)
    ax_top = fig.add_axes([0.165, 0.468, 0.690, 0.487])
    ax_bot = fig.add_axes([0.134, 0.095, 0.740, 0.250])

    top_rows, top_cols, top_entries = _build_top_data()
    bot_rows, bot_cols, bot_entries = _build_bottom_data()

    _draw_dot_panel(ax_top, top_rows, top_cols, top_entries, cmap, norm, title=None, size_scale=1.0)
    _draw_dot_panel(ax_bot, bot_rows, bot_cols, bot_entries, cmap, norm, title="其他簇群特征指标", size_scale=1.18)

    # Upper right legend: group fraction (%)
    ax_sleg = fig.add_axes([0.865, 0.690, 0.125, 0.220], frameon=False)
    ax_sleg.set_xlim(0.0, 1.0)
    ax_sleg.set_ylim(0.0, 1.0)
    ax_sleg.set_xticks([])
    ax_sleg.set_yticks([])

    ax_sleg.text(
        0.48, 0.98, "组内样本占比\n(%)",
        ha="center", va="top", fontsize=10.8, color="#111111", linespacing=1.15,
    )

    legend_levels = [
        (74, ">70", 0.57),
        (60, "60", 0.44),
        (50, "50", 0.32),
        (40, "40", 0.20),
        (30, "30", 0.09),
    ]
    for pct, label, yy in legend_levels:
        ax_sleg.scatter(
            [0.37], [yy],
            s=_pct_to_size(pct),
            facecolor=legend_gray,
            edgecolors="#1F1F1F",
            linewidths=0.75,
            zorder=3,
        )
        ax_sleg.plot([0.425, 0.465], [yy, yy], color="#111111", linewidth=1.0, zorder=2)
        ax_sleg.text(0.49, yy, label, ha="left", va="center", fontsize=10.3, color="#111111")

    # Lower right legend: mean response colorbar (frameless bar with right ticks)
    ax_cleg_title = fig.add_axes([0.865, 0.600, 0.125, 0.055], frameon=False)
    ax_cleg_title.set_xlim(0.0, 1.0)
    ax_cleg_title.set_ylim(0.0, 1.0)
    ax_cleg_title.set_xticks([])
    ax_cleg_title.set_yticks([])
    ax_cleg_title.text(
        0.48, 0.45, "组内平均响应",
        ha="center", va="center", fontsize=10.8, color="#111111",
    )

    cax = fig.add_axes([0.896, 0.415, 0.017, 0.180])
    sm = ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical")
    cb.outline.set_visible(False)
    cb.set_ticks([0.0, 0.5, 1.0, 1.5])
    cb.set_ticklabels(["0.0", "0.5", "1.0", "1.5"])
    cb.ax.tick_params(axis="y", direction="out", length=3.5, width=1.0, color="#111111", labelsize=10.5, pad=3.5)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
