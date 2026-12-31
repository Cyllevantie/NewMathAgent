# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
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


def _resolve_colors():
    """Return exact original palette or recolored palette when env overrides are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cus_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or cus_env:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            pal = (pal * 4)[:8]
        return {
            "fwd": pal[0],
            "rev": pal[1],
            "mix": pal[2],
            "busco_single": pal[1],
            "busco_dup": pal[0],
            "busco_frag": pal[3],
            "busco_miss": pal[2],
            "acc_1": pal[2],
            "acc_2": pal[1],
            "acc_3": pal[0],
            "radar_a": pal[3],
            "radar_b": pal[2],
            "radar_c": pal[0],
        }
    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        return {
            "fwd": cm(0.15),
            "rev": cm(0.75),
            "mix": cm(0.45),
            "busco_single": cm(0.82),
            "busco_dup": cm(0.60),
            "busco_frag": cm(0.38),
            "busco_miss": cm(0.14),
            "acc_1": cm(0.28),
            "acc_2": cm(0.74),
            "acc_3": cm(0.10),
            "radar_a": cm(0.80),
            "radar_b": cm(0.22),
            "radar_c": cm(0.55),
        }

    return {
        "fwd": "#6A2C91",
        "rev": "#4BA3D8",
        "mix": "#8F4796",
        "busco_single": "#A6D0EA",
        "busco_dup": "#62B2E4",
        "busco_frag": "#F2DF99",
        "busco_miss": "#DC6158",
        "acc_1": "#E27D76",
        "acc_2": "#90BDE3",
        "acc_3": "#914040",
        "radar_a": "#D8A45D",
        "radar_b": "#BE8694",
        "radar_c": "#8EA8C9",
    }


# Relative lengths of the 12 reference partitions (区10, 11, 12, 1..9)
_REF_LEN_DEFAULT = np.array([1.05, 0.92, 0.88, 1.38, 1.24, 1.12, 0.98, 0.92, 0.86, 0.82, 0.78, 0.74])
_REF_NAMES_DEFAULT = ["区10", "区11", "区12", "区1", "区2", "区3", "区4", "区5", "区6", "区7", "区8", "区9"]
_REF_LEN_CHR1 = np.array([1.38, 1.24, 1.12, 0.98, 0.92, 0.86, 0.82, 0.78, 0.74, 1.05, 0.92, 0.88])
_REF_NAMES_CHR1 = ["区1", "区2", "区3", "区4", "区5", "区6", "区7", "区8", "区9", "区10", "区11", "区12"]


def _bounds(lengths):
    edges = np.concatenate([[0.0], np.cumsum(lengths)])
    mids = 0.5 * (edges[:-1] + edges[1:])
    return edges, mids, float(edges[-1])


def _diag_seg(x0, x1, y0, y1, rng, n=36, jitter=0.015):
    t = np.linspace(0.0, 1.0, n)
    xs = x0 + t * (x1 - x0) + rng.normal(0.0, jitter, n)
    ys = y0 + t * (y1 - y0) + rng.normal(0.0, jitter, n)
    return xs, ys


def _scatter_cell(x0, x1, y0, y1, rng, n=35, bias=0.0):
    xs = rng.uniform(x0, x1, n)
    if bias != 0.0:
        t = (xs - x0) / max(x1 - x0, 1e-6)
        ys_lin = y0 + (t if bias > 0 else (1.0 - t)) * (y1 - y0)
        ys = np.clip(ys_lin + rng.normal(0.0, 0.24 * (y1 - y0), n), y0, y1)
    else:
        ys = rng.uniform(y0, y1, n)
    return xs, ys


def _add_grid_and_ticks(ax, x_edges, x_mids, x_names, y_edges, y_mids, y_names,
                        show_x=False, show_row_label=None):
    xmax = float(x_edges[-1])
    ymax = float(y_edges[-1])
    ax.set_xlim(0.0, xmax)
    ax.set_ylim(0.0, ymax)

    for xe in x_edges[1:-1]:
        ax.plot([xe, xe], [0.0, ymax], ls=":", color="#4A4A4A", lw=0.45, zorder=1)
    for ye in y_edges[1:-1]:
        ax.plot([0.0, xmax], [ye, ye], ls=":", color="#4A4A4A", lw=0.45, zorder=1)

    for sp in ax.spines.values():
        sp.set_color("#2A2A2A")
        sp.set_linewidth(0.55)

    ax.set_xticks(x_mids)
    if show_x:
        ax.set_xticklabels(x_names, rotation=54, ha="right", va="top",
                           rotation_mode="anchor", fontsize=6.1, color="#1A1A1A")
        ax.tick_params(axis="x", length=1.8, width=0.5, pad=1.0)
    else:
        ax.set_xticklabels([])
        ax.tick_params(axis="x", length=0)

    ax.yaxis.tick_right()
    ax.set_yticks(y_mids)
    ax.set_yticklabels(y_names, fontsize=6.4, color="#1A1A1A")
    ax.tick_params(axis="y", length=0, pad=2.0)

    if show_row_label is not None:
        ax.text(-0.04, 0.5, show_row_label, transform=ax.transAxes,
                ha="right", va="center", fontsize=8.8, color="#1A1A1A")


def _plot_dot_panel(ax, row, col, colors, rng):
    """Draw synteny dot-plot panel (row 0..3, col 0..2)."""
    if col == 1 and row == 1:
        x_names, x_len = _REF_NAMES_CHR1, _REF_LEN_CHR1
    else:
        x_names, x_len = _REF_NAMES_DEFAULT, _REF_LEN_DEFAULT
    x_edges, x_mids, xmax = _bounds(x_len)

    fwd_x, fwd_y = [], []
    rev_x, rev_y = [], []
    mix_x, mix_y = [], []

    def add_fwd(a, b, c, d, n=42, j=0.015):
        xs, ys = _diag_seg(a, b, c, d, rng, n=n, jitter=j)
        fwd_x.append(xs); fwd_y.append(ys)

    def add_rev(a, b, c, d, n=28, j=0.02):
        xs, ys = _diag_seg(a, b, c, d, rng, n=n, jitter=j)
        rev_x.append(xs); rev_y.append(ys)

    def add_scat(a, b, c, d, color_list, n=32, bias=0.0):
        xs, ys = _scatter_cell(a, b, c, d, rng, n=n, bias=bias)
        color_list[0].append(xs); color_list[1].append(ys)

    row_labels = ["分群1", "分群2", "分群3", "分群4"]
    r_lbl = row_labels[row] if col == 0 else None

    if col == 0:
        # 方法A: near-perfect collinearity across 12 clusters
        y_len = _REF_LEN_DEFAULT.copy()
        y_edges, y_mids, ymax = _bounds(y_len)
        y_names = [f"簇{i}" for i in range(1, 13)]

        if row == 0:
            add_fwd(0.0, xmax, 0.0, ymax, n=520, j=0.018)
            add_scat(x_edges[4], x_edges[5], y_edges[4], y_edges[5], (rev_x, rev_y), n=6)
            add_scat(x_edges[8], x_edges[9], y_edges[8], y_edges[9], (rev_x, rev_y), n=5)
            add_scat(0.2, xmax - 0.2, 0.2, ymax - 0.2, (rev_x, rev_y), n=28)
        elif row == 1:
            add_fwd(0.0, x_edges[3], 0.0, y_edges[3], n=160, j=0.018)
            # Small swap/inversion near 区1–区2
            add_fwd(x_edges[3], x_edges[4], y_edges[3] + 0.12, y_edges[4], n=45, j=0.018)
            add_rev(x_edges[3] + 0.5, x_edges[4] + 0.1, y_edges[4] + 0.35, y_edges[3] + 0.85, n=32, j=0.018)
            add_fwd(x_edges[4] + 0.18, x_edges[5], y_edges[4] - 0.18, y_edges[5], n=48, j=0.018)
            add_fwd(x_edges[5], x_edges[10], y_edges[5], y_edges[10], n=230, j=0.018)
            add_fwd(x_edges[10] + 0.08, xmax, y_edges[10] + 0.05, ymax, n=78, j=0.018)
            add_rev(x_edges[10] - 0.1, x_edges[10] + 0.25, y_edges[10] + 0.25, y_edges[10] - 0.05, n=18, j=0.02)
            add_scat(0.5, xmax - 0.5, 0.5, ymax - 0.5, (rev_x, rev_y), n=26)
        elif row == 2:
            # Inverted ticks in 区10-11, 区12-1, 区4, clean diagonal elsewhere
            add_rev(x_edges[0] + 0.1, x_edges[1] - 0.1, y_edges[0] + 0.15, y_edges[1] - 0.05, n=26, j=0.018)
            add_fwd(x_edges[0], x_edges[2], y_edges[0], y_edges[2], n=92, j=0.018)
            add_rev(x_edges[2] + 0.12, x_edges[3] - 0.1, y_edges[2] + 0.1, y_edges[3] - 0.05, n=24, j=0.018)
            add_fwd(x_edges[2], x_edges[7], y_edges[2], y_edges[7], n=240, j=0.018)
            add_rev(x_edges[6] + 0.12, x_edges[7] - 0.1, y_edges[6] + 0.55, y_edges[7] + 0.12, n=22, j=0.02)
            add_fwd(x_edges[7], xmax, y_edges[7], ymax, n=210, j=0.018)
            add_scat(x_edges[7], x_edges[11], y_edges[6], y_edges[7], (rev_x, rev_y), n=16)
            add_scat(0.4, xmax - 0.4, 0.4, ymax - 0.4, (rev_x, rev_y), n=18)
        else:
            add_fwd(0.0, x_edges[7], 0.0, y_edges[7], n=340, j=0.018)
            add_fwd(x_edges[7] + 0.04, x_edges[8] - 0.04, y_edges[7] + 0.15, y_edges[8] + 0.1, n=42, j=0.02)
            add_fwd(x_edges[8] + 0.02, x_edges[10], y_edges[8] - 0.25, y_edges[10] - 0.05, n=85, j=0.02)
            add_rev(x_edges[9] + 0.12, x_edges[10] + 0.12, y_edges[10] + 0.28, y_edges[10] + 0.1, n=24, j=0.02)
            add_fwd(x_edges[10] + 0.08, xmax, y_edges[10] + 0.06, ymax, n=76, j=0.02)
            add_scat(x_edges[2], x_edges[11], y_edges[1], y_edges[11], (mix_x, mix_y), n=22)

        _add_grid_and_ticks(ax, x_edges, x_mids, x_names, y_edges, y_mids, y_names,
                            show_x=True, show_row_label=r_lbl)

    elif col == 1:
        # 方法B: moderate to heavy fragmentation & orientation swaps
        if row == 0:
            y_len = np.array([1.22, 1.15, 1.02, 0.95, 0.88, 0.92, 1.05, 1.08, 1.10, 0.86])
            y_edges, y_mids, ymax = _bounds(y_len)
            y_names = [f"簇{i}" for i in range(1, 11)]
            # Sparse broken diagonals
            segs = [
                (0, 1, 0, 1), (1, 2, 1, 2), (2, 3, 2, 3), (3, 4, 3, 4),
                (4, 5, 4, 5), (5, 6, 6, 7), (7, 8, 5, 6), (8, 9, 7, 8),
                (9, 10, 8, 9), (10, 11, 9, 10),
            ]
            for ix0, ix1, iy0, iy1 in segs:
                if (ix0 + iy0) % 4 == 2:
                    add_rev(x_edges[ix0] + 0.08, x_edges[ix1] - 0.08, y_edges[iy1] - 0.08, y_edges[iy0] + 0.08, n=26, j=0.04)
                else:
                    add_fwd(x_edges[ix0] + 0.08, x_edges[ix1] - 0.08, y_edges[iy0] + 0.08, y_edges[iy1] - 0.08, n=32, j=0.04)
            # Scattered fragments mirroring source panel
            add_scat(x_edges[5], x_edges[6], y_edges[6], y_edges[8], (fwd_x, fwd_y), n=34, bias=-0.8)
            add_scat(x_edges[6], x_edges[7], y_edges[4], y_edges[6], (rev_x, rev_y), n=26, bias=0.6)
            add_scat(x_edges[9], x_edges[10], y_edges[6], y_edges[7], (rev_x, rev_y), n=22, bias=-0.6)
            add_scat(x_edges[0], x_edges[2], y_edges[0], y_edges[2], (rev_x, rev_y), n=24, bias=0.7)
            add_scat(x_edges[4], x_edges[8], y_edges[4], y_edges[8], (mix_x, mix_y), n=28)
            _add_grid_and_ticks(ax, x_edges, x_mids, x_names, y_edges, y_mids, y_names, show_x=True)

        elif row == 1:
            y_len = np.array([1.28, 1.18, 1.04, 1.48, 0.92, 0.86, 0.96, 1.05, 1.12])
            y_edges, y_mids, ymax = _bounds(y_len)
            y_names = [f"簇{i}" for i in range(1, 10)]
            blocks = [
                (0, 1, 3, 4, -0.8), (1, 3, 4, 6, 0.7), (3, 4, 3, 4, -0.5),
                (5, 6, 2, 4, -0.7), (6, 7, 1, 3, 0.6), (7, 8, 6, 7, 0.9),
                (8, 9, 8, 9, 0.9), (9, 10, 0, 2, -0.8), (10, 11, 1, 3, 0.8),
                (11, 12, 2, 4, 0.85),
            ]
            for ix0, ix1, iy0, iy1, b in blocks:
                if b > 0:
                    add_fwd(x_edges[ix0] + 0.08, x_edges[ix1] - 0.08,
                            y_edges[iy0] + 0.08, y_edges[iy1] - 0.08, n=26, j=0.045)
                else:
                    add_rev(x_edges[ix0] + 0.08, x_edges[ix1] - 0.08,
                            y_edges[iy1] - 0.08, y_edges[iy0] + 0.08, n=22, j=0.045)
                add_scat(x_edges[ix0], x_edges[ix1], y_edges[iy0], y_edges[iy1], (rev_x, rev_y), n=12, bias=b)
            add_scat(x_edges[0], x_edges[11], y_edges[0], y_edges[9], (mix_x, mix_y), n=55)
            add_scat(x_edges[2], x_edges[10], y_edges[1], y_edges[8], (fwd_x, fwd_y), n=38)
            _add_grid_and_ticks(ax, x_edges, x_mids, x_names, y_edges, y_mids, y_names, show_x=True)

        elif row == 2:
            # Giant 簇1 + small 簇2, 簇3 + packed 簇4–10 band at top
            y_len = np.array([7.2, 1.05, 0.95, 0.55])
            y_edges, y_mids, ymax = _bounds(y_len)
            y_names = ["簇1", "簇2", "簇3", "簇4–10"]
            # Shaded thin grey band at very top representing packed minor clusters
            ax.add_patch(mpatches.Rectangle((0.0, y_edges[3] + 0.15), xmax, y_len[3] - 0.15,
                                            facecolor="#D6D6D8", edgecolor="none", zorder=0))
            for k in np.linspace(y_edges[3] + 0.08, ymax - 0.04, 5):
                ax.plot([0.0, xmax], [k, k], ls=":", color="#4A4A4A", lw=0.4, zorder=1)
            # Scattered inverted/forward ribbons inside huge 簇1
            ribbons = [
                (0.2, 1.0, 2.2, 1.8), (1.0, 2.0, 1.3, 0.9), (2.0, 2.9, 0.6, 0.2),
                (3.0, 4.1, 6.2, 5.5), (4.0, 5.2, 4.4, 3.8), (5.2, 6.4, 3.5, 2.9),
                (6.4, 7.6, 2.5, 1.8), (7.6, 8.9, 6.6, 5.7), (8.9, 10.2, 4.8, 3.6),
                (10.2, 11.4, 2.9, 1.8),
            ]
            for a, b, c, d in ribbons:
                add_rev(a, b, c, d, n=32, j=0.06)
                add_fwd(a + 0.1, b - 0.08, c - 0.2, d + 0.18, n=22, j=0.05)
            add_scat(0.2, xmax - 0.2, 0.2, y_edges[1] - 0.2, (mix_x, mix_y), n=95)
            add_scat(0.2, xmax - 0.2, 0.3, y_edges[1] - 0.2, (rev_x, rev_y), n=85)
            add_scat(0.3, xmax - 0.3, y_edges[1], y_edges[3], (fwd_x, fwd_y), n=48)
            _add_grid_and_ticks(ax, x_edges, x_mids, x_names, y_edges, y_mids, y_names, show_x=True)

        else:
            # Row 4: tall 簇2 diagonal at left, 簇3-4 segments
            y_len = np.array([1.2, 5.2, 2.1, 1.4, 0.6])
            y_edges, y_mids, ymax = _bounds(y_len)
            y_names = ["簇1", "簇2", "簇3", "簇4", "簇5–7"]
            add_fwd(x_edges[0] + 0.1, x_edges[1] - 0.1, y_edges[0] + 0.08, y_edges[1] - 0.08, n=30, j=0.03)
            add_fwd(x_edges[1] + 0.05, x_edges[2] + 0.15, y_edges[1] + 0.1, y_edges[2] - 0.15, n=95, j=0.035)
            add_fwd(x_edges[2] + 0.35, x_edges[3] + 0.15, y_edges[2] + 0.08, y_edges[3] - 0.12, n=52, j=0.035)
            add_fwd(x_edges[3] + 0.55, x_edges[4] + 0.25, y_edges[3] + 0.06, y_edges[4] - 0.08, n=36, j=0.03)
            add_scat(x_edges[5], x_edges[8], y_edges[2], y_edges[4], (mix_x, mix_y), n=36)
            add_scat(x_edges[10], x_edges[11], y_edges[2], y_edges[4], (fwd_x, fwd_y), n=22)
            add_scat(x_edges[0], x_edges[4], y_edges[0], y_edges[2], (rev_x, rev_y), n=18)
            _add_grid_and_ticks(ax, x_edges, x_mids, x_names, y_edges, y_mids, y_names, show_x=True)

    else:
        # 方法C: staircase blocks + cross-cluster scatter
        if row == 0:
            y_len = np.array([1.2, 2.3, 0.9, 0.45, 0.85, 1.55, 1.4])
            y_edges, y_mids, ymax = _bounds(y_len)
            y_names = [f"簇{i}" for i in range(1, 8)]
            add_fwd(x_edges[0] + 0.08, x_edges[1] - 0.05, y_edges[1] + 0.1, y_edges[2] - 0.4, n=42, j=0.04)
            add_rev(x_edges[1] + 0.06, x_edges[2] - 0.05, y_edges[2] - 0.2, y_edges[1] + 0.15, n=28, j=0.04)
            add_fwd(x_edges[3] + 0.08, x_edges[5] - 0.08, y_edges[2] + 0.05, y_edges[4] + 0.1, n=50, j=0.045)
            add_fwd(x_edges[5] + 0.1, x_edges[7] - 0.1, y_edges[4] + 0.1, y_edges[5] + 0.2, n=55, j=0.05)
            add_scat(x_edges[2], x_edges[5], y_edges[0], y_edges[1], (rev_x, rev_y), n=42)
            add_scat(x_edges[2], x_edges[4], y_edges[5], y_edges[7], (fwd_x, fwd_y), n=38)
            add_scat(x_edges[6], x_edges[11], y_edges[0], y_edges[1], (rev_x, rev_y), n=50)
            add_scat(x_edges[8], x_edges[12], y_edges[4], y_edges[6], (rev_x, rev_y), n=46)
            add_scat(x_edges[5], x_edges[8], y_edges[5], y_edges[7], (fwd_x, fwd_y), n=40)
            _add_grid_and_ticks(ax, x_edges, x_mids, x_names, y_edges, y_mids, y_names, show_x=True)

        elif row == 1:
            y_len = np.array([1.15, 0.95, 1.35, 1.25, 0.42, 1.65, 1.05, 0.85, 0.95])
            y_edges, y_mids, ymax = _bounds(y_len)
            y_names = [f"簇{i}" for i in range(1, 10)]
            for ix in range(9):
                iy = ix
                if ix < 9:
                    add_scat(x_edges[ix], x_edges[min(ix + 1, 11)], y_edges[iy], y_edges[iy + 1],
                             (rev_x, rev_y), n=22, bias=0.65)
            add_fwd(x_edges[2] + 0.05, x_edges[6] - 0.1, y_edges[1] + 0.1, y_edges[4] - 0.1, n=95, j=0.05)
            add_fwd(x_edges[7] + 0.05, x_edges[11] - 0.1, y_edges[4] + 0.1, y_edges[8] - 0.1, n=90, j=0.05)
            add_scat(x_edges[5], x_edges[9], y_edges[3], y_edges[6], (mix_x, mix_y), n=65)
            add_scat(x_edges[0], x_edges[11], y_edges[0], y_edges[9], (rev_x, rev_y), n=72)
            _add_grid_and_ticks(ax, x_edges, x_mids, x_names, y_edges, y_mids, y_names, show_x=True)

        elif row == 2:
            y_len = np.array([0.8, 1.8, 1.5, 1.5, 1.2, 1.1, 1.1])
            y_edges, y_mids, ymax = _bounds(y_len)
            y_names = ["簇1–2", "簇3", "簇4", "簇5", "簇6", "簇7", "簇8"]
            add_scat(x_edges[0], x_edges[1], y_edges[5], y_edges[7], (fwd_x, fwd_y), n=38, bias=0.8)
            add_scat(x_edges[1], x_edges[2], y_edges[4], y_edges[5], (rev_x, rev_y), n=24, bias=-0.7)
            add_scat(x_edges[5], x_edges[7], y_edges[0], y_edges[2], (rev_x, rev_y), n=72, bias=0.4)
            add_scat(x_edges[5], x_edges[7], y_edges[0], y_edges[2], (fwd_x, fwd_y), n=45, bias=0.7)
            add_scat(x_edges[7], x_edges[9], y_edges[1], y_edges[3], (rev_x, rev_y), n=68, bias=0.6)
            add_scat(x_edges[9], x_edges[11], y_edges[2], y_edges[4], (fwd_x, fwd_y), n=82, bias=0.75)
            add_scat(x_edges[0], x_edges[11], y_edges[0], y_edges[7], (mix_x, mix_y), n=48)
            _add_grid_and_ticks(ax, x_edges, x_mids, x_names, y_edges, y_mids, y_names, show_x=True)

        else:
            # Row 4: crisp staircase square scatter blocks
            y_len = np.array([1.25, 1.95, 1.85, 2.0, 1.05, 1.25])
            y_edges, y_mids, ymax = _bounds(y_len)
            y_names = [f"簇{i}" for i in range(1, 7)]
            stair = [
                (1, 3, 0, 1), (3, 4, 1, 2), (4, 5, 2, 3),
                (6, 8, 3, 4), (7, 9, 4, 5), (10, 12, 5, 6),
            ]
            for ix0, ix1, iy0, iy1 in stair:
                add_scat(x_edges[ix0], x_edges[ix1], y_edges[iy0], y_edges[iy1], (rev_x, rev_y), n=55, bias=0.35)
                add_scat(x_edges[ix0], x_edges[ix1], y_edges[iy0], y_edges[iy1], (fwd_x, fwd_y), n=38, bias=0.7)
            add_scat(x_edges[0], x_edges[11], y_edges[0], y_edges[6], (mix_x, mix_y), n=26)
            _add_grid_and_ticks(ax, x_edges, x_mids, x_names, y_edges, y_mids, y_names, show_x=True)

    # Plot dots (reverse first, then forward/mix on top for crisp purple diagonals)
    if rev_x:
        ax.scatter(np.concatenate(rev_x), np.concatenate(rev_y),
                   s=1.6, c=[colors["rev"]], edgecolors="none", alpha=0.88, rasterized=True, zorder=2)
    if mix_x:
        ax.scatter(np.concatenate(mix_x), np.concatenate(mix_y),
                   s=1.6, c=[colors["mix"]], edgecolors="none", alpha=0.80, rasterized=True, zorder=3)
    if fwd_x:
        ax.scatter(np.concatenate(fwd_x), np.concatenate(fwd_y),
                   s=1.7, c=[colors["fwd"]], edgecolors="none", alpha=0.92, rasterized=True, zorder=4)


def _plot_panel_b(ax, colors):
    """Stacked completeness bar chart."""
    data = {
        "single": np.array([89.5, 84.0, 83.0, 83.5,  39.5, 72.0, 41.0, 12.5,  21.0, 26.0, 19.5, 20.5]),
        "dup":    np.array([6.5,  10.5, 14.0, 9.5,   2.0,  4.0,  44.0, 1.0,   21.0, 52.0, 19.5, 29.5]),
        "frag":   np.array([0.5,  0.5,  0.5,  0.5,   1.5,  1.0,  1.0,  1.0,   1.0,  1.0,  1.0,  1.0]),
        "miss":   np.array([3.5,  5.0,  2.5,  6.5,   57.0, 23.0, 14.0, 85.5,  57.0, 21.0, 60.0, 50.0]),
    }
    xs = np.array([
        0.0, 0.72, 1.44, 2.16,
        3.40, 4.12, 4.84, 5.56,
        6.80, 7.52, 8.24, 8.96,
    ])
    bw = 0.72
    bottom = np.zeros_like(xs)
    layers = [
        ("single", colors["busco_single"], "单副本完整率"),
        ("dup", colors["busco_dup"], "多副本完整率"),
        ("frag", colors["busco_frag"], "碎片化率"),
        ("miss", colors["busco_miss"], "缺失率"),
    ]
    handles = []
    for key, col, label in layers:
        vals = data[key]
        ax.bar(xs, vals, width=bw, bottom=bottom, color=col,
               edgecolor="#222222", linewidth=0.55, zorder=2)
        bottom = bottom + vals
        handles.append(mpatches.Patch(facecolor=col, edgecolor="none", label=label))

    ax.set_ylim(0, 106)
    ax.set_xlim(-0.8, 9.8)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_ylabel("百分比 (%)", fontsize=9.0, labelpad=4)
    ax.set_xticks([1.08, 4.48, 7.88])
    ax.set_xticklabels(["方法A", "方法B", "方法C"], fontsize=8.8)
    ax.tick_params(axis="both", labelsize=8.2, length=3.0, width=0.6)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color("#222222")
        ax.spines[sp].set_linewidth(0.7)

    ax.set_title("完整性评估结果", fontsize=9.2, pad=36, color="#1A1A1A")
    ax.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.48, 1.01),
              ncol=2, frameon=False, fontsize=7.8, columnspacing=1.4,
              handlelength=1.1, handleheight=0.95, handletextpad=0.5, labelspacing=0.35)


def _plot_panel_c(ax, colors):
    """Grouped bar chart with twin right y-axis."""
    methods = ["方法A", "方法B", "方法C"]
    x = np.arange(3, dtype=float)
    w = 0.25

    val_ser = np.array([2.3, 26.2, 38.0])
    val_iuadd = np.array([4.8, 45.0, 43.5])
    val_smr = np.array([0.95e6, 4.30e6, 3.80e6])

    b1 = ax.bar(x - w, val_ser, width=w, color=colors["acc_1"],
                edgecolor="#222222", linewidth=0.55, label="切换误差", zorder=2)
    b2 = ax.bar(x, val_iuadd, width=w, color=colors["acc_2"],
                edgecolor="#222222", linewidth=0.55, label="错配占比", zorder=2)

    ax2 = ax.twinx()
    b3 = ax2.bar(x + w, val_smr, width=w, color=colors["acc_3"],
                 edgecolor="#222222", linewidth=0.55, label="距离偏差", zorder=2)

    ax.set_ylim(0, 50)
    ax.set_yticks([0, 10, 20, 30, 40, 50])
    ax.set_ylabel("百分比 (%)", fontsize=9.0, labelpad=4)
    ax.set_xlim(-0.58, 2.58)
    ax.set_xticks(x)
    ax.set_xticklabels(methods, rotation=42, ha="right", fontsize=8.4)
    ax.tick_params(axis="both", labelsize=8.2, length=3.0, width=0.6)

    ax2.set_ylim(0, 5.0e6)
    ax2.set_yticks([0, 1e6, 2e6, 3e6, 4e6, 5e6])
    ax2.set_yticklabels(["0", "1", "2", "3", "4", "5"], fontsize=8.2)
    ax2.set_ylabel("距离差异", fontsize=9.0, rotation=270, labelpad=14)
    ax2.tick_params(axis="y", length=3.0, width=0.6)
    ax2.text(1.10, 1.035, r"$\times 10^6$", transform=ax2.transAxes,
             fontsize=7.3, ha="center", va="bottom", color="#1A1A1A")

    for sp in ("top",):
        ax.spines[sp].set_visible(False)
        ax2.spines[sp].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax2.spines["left"].set_visible(False)
    ax.spines["left"].set_color("#222222")
    ax.spines["left"].set_linewidth(0.7)
    ax.spines["bottom"].set_color("#222222")
    ax.spines["bottom"].set_linewidth(0.7)
    ax2.spines["right"].set_color("#222222")
    ax2.spines["right"].set_linewidth(0.7)

    ax.set_title("特征序列准确率", fontsize=9.2, pad=36, color="#1A1A1A")
    handles = [
        mpatches.Patch(facecolor=colors["acc_1"], edgecolor="#222222", linewidth=0.5, label="切换误差"),
        mpatches.Patch(facecolor=colors["acc_2"], edgecolor="#222222", linewidth=0.5, label="错配占比"),
        mpatches.Patch(facecolor=colors["acc_3"], edgecolor="#222222", linewidth=0.5, label="距离偏差"),
    ]
    ax.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.46, 1.09),
              ncol=3, frameon=False, fontsize=7.4, columnspacing=0.75,
              handlelength=0.9, handleheight=0.9, handletextpad=0.3)


def _plot_panel_d(ax, colors):
    """Circular radar chart comparing 3 methods across 3 normalized error metrics."""
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_xlim(-1.46, 1.46)
    ax.set_ylim(-1.32, 1.38)

    angles = np.deg2rad([90.0, 210.0, 330.0])  # top, bottom-left, bottom-right
    max_vals = np.array([0.50, 0.0088, 0.67])

    # Concentric grid circles + outer crisp ring
    theta_c = np.linspace(0, 2 * np.pi, 240)
    for frac in (0.2, 0.4, 0.6, 0.8):
        ax.plot(frac * np.cos(theta_c), frac * np.sin(theta_c),
                color="#D2D2D5", lw=0.65, zorder=1)
    ax.plot(np.cos(theta_c), np.sin(theta_c), color="#3A3A3A", lw=0.85, zorder=2)

    # Radial spokes
    for ang in angles:
        ax.plot([0.0, np.cos(ang)], [0.0, np.sin(ang)], color="#C8C8CC", lw=0.65, zorder=1)

    # Axis labels (pushed cleanly outside the outer ring)
    ax.text(0.0, 1.13, "缺失率", ha="center", va="bottom", fontsize=9.0, color="#1A1A1A")
    ax.text(-1.14, -0.66, "千位点失配数", ha="center", va="top", rotation=-60,
            fontsize=8.5, color="#1A1A1A")
    ax.text(1.15, -0.66, "失配率", ha="center", va="top", rotation=60,
            fontsize=8.5, color="#1A1A1A")

    series = [
        ("方法A", np.array([0.04, 0.0022, 0.093]), colors["radar_a"], 4),
        ("方法B", np.array([0.46, 0.0082, 0.63]),  colors["radar_b"], 3),
        ("方法C", np.array([0.32, 0.0030, 0.60]),  colors["radar_c"], 3),
    ]
    for name, vals, col, z in series:
        r = vals / max_vals
        xs = r * np.cos(angles)
        ys = r * np.sin(angles)
        ax.fill(xs, ys, facecolor=col, alpha=0.22, edgecolor=col, linewidth=1.2, zorder=z)
        ax.scatter(xs, ys, s=11, c=[col], edgecolors="#FFFFFF", linewidths=0.35, zorder=z + 2)

    # Value callouts positioned cleanly beside each vertex (no overlap with ring labels)
    ax.text(0.04, 0.90, "0.46", fontsize=7.5, ha="left", va="center", color="#1A1A1A", zorder=10)
    ax.text(0.04, 0.62, "0.32", fontsize=7.5, ha="left", va="center", color="#1A1A1A", zorder=10)
    ax.text(0.04, 0.14, "0.04", fontsize=7.5, ha="left", va="center", color="#1A1A1A", zorder=10)

    ax.text(-0.80, -0.36, "0.0082", fontsize=7.3, ha="center", va="bottom", color="#1A1A1A", zorder=10)
    ax.text(-0.28, -0.28, "0.0030", fontsize=7.3, ha="center", va="top", color="#1A1A1A", zorder=10)
    ax.text(-0.20, -0.05, "0.0022", fontsize=7.3, ha="center", va="bottom", color="#1A1A1A", zorder=10)

    ax.text(0.76, -0.56, "0.63", fontsize=7.4, ha="center", va="top", color="#1A1A1A", zorder=10)
    ax.text(0.71, -0.34, "0.60", fontsize=7.4, ha="center", va="bottom", color="#1A1A1A", zorder=10)
    ax.text(0.16, -0.17, "0.093", fontsize=7.3, ha="left", va="center", color="#1A1A1A", zorder=10)

    # Legend at top right
    handles = [
        Line2D([0], [0], color=colors["radar_a"], lw=1.4, marker="o", markersize=3.2, label="方法A"),
        Line2D([0], [0], color=colors["radar_b"], lw=1.4, marker="o", markersize=3.2, label="方法B"),
        Line2D([0], [0], color=colors["radar_c"], lw=1.4, marker="o", markersize=3.2, label="方法C"),
    ]
    ax.legend(handles=handles, loc="upper right", bbox_to_anchor=(1.08, 1.03),
              frameon=False, fontsize=7.8, handlelength=1.4, handletextpad=0.5, labelspacing=0.4)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    rng = np.random.default_rng(42)

    # Original dimensions: 2169 x 2674 -> AR = 0.8111
    fig = plt.figure(figsize=(10.0, 12.33), facecolor="#FFFFFF")

    # Panel a: 4 rows x 3 cols dot plots
    col_lefts = [0.068, 0.382, 0.696]
    col_w = 0.258
    row_bottoms = [0.842, 0.673, 0.504, 0.335]
    row_h = 0.143

    for r in range(4):
        for c in range(3):
            ax = fig.add_axes([col_lefts[c], row_bottoms[r], col_w, row_h])
            _plot_dot_panel(ax, r, c, colors, rng)

    # Column labels below row 4 (well clear of panel b/c titles)
    col_names = ["方法A", "方法B", "方法C"]
    for c, cname in enumerate(col_names):
        fig.text(col_lefts[c] + 0.5 * col_w, 0.296, cname,
                 ha="center", va="top", fontsize=9.8, color="#1A1A1A")

    # Bottom row panels b, c, d
    ax_b = fig.add_axes([0.065, 0.044, 0.295, 0.160])
    _plot_panel_b(ax_b, colors)

    ax_c = fig.add_axes([0.440, 0.044, 0.175, 0.160])
    _plot_panel_c(ax_c, colors)

    ax_d = fig.add_axes([0.678, 0.022, 0.298, 0.218])
    _plot_panel_d(ax_d, colors)

    # Panel letters a, b, c, d
    fig.text(0.012, 0.992, "a", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.012, 0.262, "b", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.398, 0.262, "c", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.672, 0.262, "d", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#000000")

    # Invisible corner anchors to preserve exact 2169x2674 aspect ratio with bbox_inches="tight"
    fig.text(0.002, 0.002, " ", fontsize=1, alpha=0.0)
    fig.text(0.998, 0.998, " ", fontsize=1, alpha=0.0)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
