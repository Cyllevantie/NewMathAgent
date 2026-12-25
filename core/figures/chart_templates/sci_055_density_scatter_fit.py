# -*- coding: utf-8 -*-
"""1:1 replication of dual-panel ternary scatter diagram (d00055, Nat Water Fig4 style).

All domain labels are generalized to concise Chinese mathematical/systems modeling terms.
Supports live theme recoloring via NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

from core.figures.plot_utils import get_palette  # noqa: E402

try:
    from core.figures.plot_utils import get_colormap  # type: ignore  # noqa: E402
except Exception:  # pragma: no cover
    get_colormap = None

# Original Nat Water deep plum -> indigo -> blue -> cyan-teal -> mint gradient
_ORIG_CMAP_STOPS = [
    (0.00, "#0D0810"),
    (0.14, "#331C39"),
    (0.28, "#443D69"),
    (0.44, "#266696"),
    (0.58, "#0094B2"),
    (0.73, "#00B8B2"),
    (0.87, "#8FD7BF"),
    (1.00, "#D9F5DE"),
]

_ORIG_PALETTE = [
    "#18889A",
    "#6AA39F",
    "#393A52",
    "#717376",
    "#A1A6A6",
    "#C0C3C2",
    "#DCDDDD",
    "#EFEFEF",
]

SQRT3 = float(np.sqrt(3.0))
H_TRI = SQRT3 / 2.0


def _setup_rc() -> None:
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans CJK SC",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors_and_cmap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
    else:
        pal = _ORIG_PALETTE

    if cmap_env:
        if get_colormap is not None:
            try:
                cmap = get_colormap(cmap_env)
            except Exception:
                cmap = plt.get_cmap(cmap_env)
        else:
            cmap = plt.get_cmap(cmap_env)
    elif pal_env or custom_env:
        stops = pal[: min(5, len(pal))]
        if len(stops) < 2:
            stops = [pal[0], "#FFFFFF"]
        cmap = LinearSegmentedColormap.from_list("nma_ternary_pal", stops, N=256)
    else:
        cmap = LinearSegmentedColormap.from_list(
            "nat_water_ternary", _ORIG_CMAP_STOPS, N=256
        )

    return pal, cmap


def tern_to_xy(p: np.ndarray, e: np.ndarray, o: np.ndarray):
    """Map ternary percentages (p=top, e=bottom-right, o=bottom-left), sum=100, to (x, y)."""
    total = p + e + o
    pn = p / total
    en = e / total
    x = en + 0.5 * pn
    y = H_TRI * pn
    return x, y


def _clip_simplex(p: np.ndarray, e: np.ndarray, o: np.ndarray, min_val: float = 0.0):
    p = np.clip(p, min_val, 100.0)
    e = np.clip(e, min_val, 100.0)
    o = np.clip(o, min_val, 100.0)
    s = p + e + o
    return 100.0 * p / s, 100.0 * e / s, 100.0 * o / s


def _generate_panel_a_data(rng: np.random.Generator):
    """Continuous steady-state regime: dense high-P upper-right cluster with dark/teal/mint layering."""
    ps, es, os_, lats, sizes = [], [], [], [], []

    # 1) High-latitude pale mint cluster near P=51..66, O=2..14
    n1 = 36
    p1 = rng.normal(56.8, 4.6, n1)
    o1 = np.abs(rng.normal(6.5, 4.0, n1)) + 1.2
    e1 = 100.0 - p1 - o1
    lat1 = rng.uniform(64.6, 68.4, n1)
    sz1 = rng.choice([2.0, 2.7, 3.4, 4.1, 4.8], size=n1, p=[0.14, 0.26, 0.28, 0.22, 0.10])
    ps.append(p1); es.append(e1); os_.append(o1); lats.append(lat1); sizes.append(sz1)

    # 2) Low-latitude dark plum/indigo cluster around P=44..55, O=4..22
    n2 = 64
    p2 = rng.normal(49.5, 4.0, n2)
    o2 = np.abs(rng.normal(10.8, 6.0, n2)) + 1.2
    e2 = 100.0 - p2 - o2
    lat2 = rng.uniform(55.45, 59.8, n2)
    sz2 = rng.choice([1.3, 1.9, 2.7, 3.4, 4.2], size=n2, p=[0.22, 0.26, 0.24, 0.18, 0.10])
    ps.append(p2); es.append(e2); os_.append(o2); lats.append(lat2); sizes.append(sz2)

    # 3) Mid-latitude cyan/teal band spanning P=34..56, O=1..18
    n3 = 58
    p3 = rng.normal(42.5, 6.0, n3)
    o3 = np.abs(rng.normal(7.0, 5.2, n3)) + 0.8
    e3 = 100.0 - p3 - o3
    lat3 = rng.uniform(59.8, 64.6, n3)
    sz3 = rng.choice([1.6, 2.3, 3.0, 3.8, 4.5], size=n3, p=[0.16, 0.24, 0.26, 0.22, 0.12])
    ps.append(p3); es.append(e3); os_.append(o3); lats.append(lat3); sizes.append(sz3)

    # 4) Scattered points matching visual silhouette near left/bottom/lower-right edges
    p4 = np.array([59.2, 74.2, 42.3, 39.8, 34.0, 35.1, 29.2, 31.1, 23.6, 18.6, 20.1, 16.0, 0.0, 62.5, 46.8, 53.0, 41.0, 38.2, 36.1, 33.4, 48.0, 45.2, 51.4, 44.1])
    o4 = np.array([40.8, 17.5, 37.1, 34.6, 30.8, 37.2, 19.6, 4.8, 11.7, 23.8, 4.4, 6.9, 15.0, 16.8, 28.4, 21.5, 25.2, 22.1, 18.0, 14.5, 24.0, 26.8, 23.0, 19.8])
    e4 = 100.0 - p4 - o4
    lat4 = np.array([62.8, 61.5, 61.2, 61.9, 57.5, 60.8, 62.5, 65.2, 62.2, 64.9, 63.1, 63.3, 63.8, 65.5, 58.6, 56.2, 59.0, 60.5, 61.4, 63.6, 56.8, 57.9, 58.1, 59.4])
    sz4 = np.array([2.5, 1.4, 2.3, 1.8, 1.4, 1.5, 1.6, 2.9, 1.6, 2.7, 2.0, 2.8, 4.2, 2.6, 1.9, 1.5, 2.0, 2.2, 2.1, 2.4, 1.6, 1.8, 2.0, 1.9])
    ps.append(p4); es.append(e4); os_.append(o4); lats.append(lat4); sizes.append(sz4)

    p, e, o = _clip_simplex(np.concatenate(ps), np.concatenate(es), np.concatenate(os_))
    lat = np.clip(np.concatenate(lats), 55.45, 68.44)
    sz = np.concatenate(sizes)
    return p, e, o, lat, sz


def _generate_panel_b_data(rng: np.random.Generator):
    """Segmented discrete regime: stretched vertically along the right edge by gradient parameter."""
    ps, es, os_, lats, sizes = [], [], [], [], []

    # 1) High-latitude pale mint cluster stays high: P=45..70, O=1..14
    n1 = 38
    p1 = rng.normal(53.0, 5.4, n1)
    o1 = np.abs(rng.normal(6.5, 4.0, n1)) + 0.8
    e1 = 100.0 - p1 - o1
    lat1 = rng.uniform(64.6, 68.4, n1)
    sz1 = rng.choice([2.0, 2.7, 3.4, 4.1, 4.8], size=n1, p=[0.14, 0.24, 0.28, 0.24, 0.10])
    ps.append(p1); es.append(e1); os_.append(o1); lats.append(lat1); sizes.append(sz1)

    # 2) Mid-latitude cyan/blue band shifted down: P=26..47, O=2..22
    n2 = 42
    p2 = rng.normal(35.0, 6.2, n2)
    o2 = np.abs(rng.normal(10.0, 6.4, n2)) + 1.0
    e2 = 100.0 - p2 - o2
    lat2 = rng.uniform(59.6, 64.4, n2)
    sz2 = rng.choice([1.6, 2.3, 3.0, 3.7, 4.4], size=n2, p=[0.18, 0.24, 0.26, 0.20, 0.12])
    ps.append(p2); es.append(e2); os_.append(o2); lats.append(lat2); sizes.append(sz2)

    # 3) Low-latitude dark plum/indigo cluster shifted low: P=13..31, O=1..30
    n3 = 58
    p3 = rng.normal(22.0, 4.8, n3)
    o3 = np.abs(rng.normal(12.8, 7.8, n3)) + 0.8
    e3 = 100.0 - p3 - o3
    lat3 = rng.uniform(55.45, 59.5, n3)
    sz3 = rng.choice([1.3, 2.0, 2.7, 3.4, 4.1], size=n3, p=[0.22, 0.26, 0.24, 0.18, 0.10])
    ps.append(p3); es.append(e3); os_.append(o3); lats.append(lat3); sizes.append(sz3)

    # 4) Notable outliers matching original silhouette
    p4 = np.array([71.2, 69.5, 65.0, 58.2, 55.1, 50.0, 46.5, 30.8, 29.0, 22.0, 18.6, 15.1, 16.0, 8.8, 11.4, 0.0, 58.0, 31.2, 26.8, 20.5])
    o4 = np.array([28.8, 10.5, 10.8, 23.0, 21.8, 19.0, 21.0, 39.2, 33.4, 36.2, 35.6, 43.2, 4.0, 36.5, 10.2, 11.8, 14.2, 25.0, 29.5, 22.0])
    e4 = 100.0 - p4 - o4
    lat4 = np.array([66.8, 66.2, 65.8, 64.0, 62.6, 63.1, 61.8, 61.0, 62.2, 60.4, 57.5, 56.2, 57.0, 58.8, 59.0, 59.6, 64.9, 60.8, 59.2, 56.8])
    sz4 = np.array([1.7, 3.8, 4.3, 2.5, 2.8, 2.5, 2.4, 1.5, 2.1, 2.0, 2.0, 1.1, 2.9, 1.6, 3.4, 3.6, 3.0, 2.0, 2.2, 2.6])
    ps.append(p4); es.append(e4); os_.append(o4); lats.append(lat4); sizes.append(sz4)

    p, e, o = _clip_simplex(np.concatenate(ps), np.concatenate(es), np.concatenate(os_))
    lat = np.clip(np.concatenate(lats), 55.45, 68.44)
    sz = np.concatenate(sizes)
    return p, e, o, lat, sz


def _size_to_area(sz: np.ndarray) -> np.ndarray:
    """Convert log10(size) in [1, 5] to Matplotlib scatter marker area (pt^2)."""
    return 2.0 + 2.85 * (sz ** 2.22)


def _draw_ternary_panel(
    ax: plt.Axes,
    p: np.ndarray,
    e: np.ndarray,
    o: np.ndarray,
    lat: np.ndarray,
    sz: np.ndarray,
    cmap,
    norm: mpl.colors.Normalize,
) -> None:
    ax.set_aspect("equal")
    ax.axis("off")

    tri_xy = np.array([[0.0, 0.0], [1.0, 0.0], [0.5, H_TRI]])
    ax.add_patch(
        Polygon(tri_xy, closed=True, facecolor="#FFFFFF", edgecolor="none", zorder=0)
    )

    # Minor gridlines (every 2 units)
    minor_color = "#CFD3D4"
    minor_lw = 0.42
    for v in range(2, 100, 2):
        if v % 10 == 0:
            continue
        x0, y0 = tern_to_xy(v, 0.0, 100.0 - v)
        x1, y1 = tern_to_xy(v, 100.0 - v, 0.0)
        ax.plot([x0, x1], [y0, y1], color=minor_color, lw=minor_lw, zorder=1)
        x0, y0 = tern_to_xy(0.0, v, 100.0 - v)
        x1, y1 = tern_to_xy(100.0 - v, v, 0.0)
        ax.plot([x0, x1], [y0, y1], color=minor_color, lw=minor_lw, zorder=1)
        x0, y0 = tern_to_xy(0.0, 100.0 - v, v)
        x1, y1 = tern_to_xy(100.0 - v, 0.0, v)
        ax.plot([x0, x1], [y0, y1], color=minor_color, lw=minor_lw, zorder=1)

    # Major gridlines (every 10 units)
    major_color = "#919697"
    major_lw = 0.72
    for v in range(10, 100, 10):
        x0, y0 = tern_to_xy(v, 0.0, 100.0 - v)
        x1, y1 = tern_to_xy(v, 100.0 - v, 0.0)
        ax.plot([x0, x1], [y0, y1], color=major_color, lw=major_lw, zorder=2)
        x0, y0 = tern_to_xy(0.0, v, 100.0 - v)
        x1, y1 = tern_to_xy(100.0 - v, v, 0.0)
        ax.plot([x0, x1], [y0, y1], color=major_color, lw=major_lw, zorder=2)
        x0, y0 = tern_to_xy(0.0, 100.0 - v, v)
        x1, y1 = tern_to_xy(100.0 - v, 0.0, v)
        ax.plot([x0, x1], [y0, y1], color=major_color, lw=major_lw, zorder=2)

    # Crisp triangle border
    ax.add_patch(
        Polygon(
            tri_xy,
            closed=True,
            facecolor="none",
            edgecolor="#404447",
            lw=0.88,
            zorder=3,
        )
    )

    # Ticks & tick labels along all 3 sides
    t_len = 0.016
    tick_color = "#34383C"
    tick_fs = 8.4
    for v in range(0, 101, 10):
        # Left edge: Periodic (P), ticks horizontal to left
        xl, yl = tern_to_xy(v, 0.0, 100.0 - v)
        ax.plot([xl, xl - t_len], [yl, yl], color=tick_color, lw=0.78, zorder=3)
        ax.text(
            xl - t_len - 0.013,
            yl,
            f"{v}",
            ha="right",
            va="center",
            fontsize=tick_fs,
            color="#1E2024",
        )

        # Right edge: Equilibrium (E), ticks angled up-right (+60 deg, parallel to left edge)
        xr, yr = tern_to_xy(100.0 - v, v, 0.0)
        dx_r = t_len * 0.5
        dy_r = t_len * H_TRI
        ax.plot([xr, xr + dx_r], [yr, yr + dy_r], color=tick_color, lw=0.78, zorder=3)
        ax.text(
            xr + (t_len + 0.013) * 0.5,
            yr + (t_len + 0.013) * H_TRI,
            f"{v}",
            ha="left",
            va="center",
            rotation=60,
            rotation_mode="anchor",
            fontsize=tick_fs,
            color="#1E2024",
        )

        # Bottom edge: Opportunistic (O), ticks straight down
        xb, yb = tern_to_xy(0.0, 100.0 - v, v)
        ax.plot([xb, xb], [yb, yb - t_len], color=tick_color, lw=0.78, zorder=3)
        ax.text(
            xb,
            yb - t_len - 0.015,
            f"{v}",
            ha="center",
            va="top",
            fontsize=tick_fs,
            color="#1E2024",
        )

    # Vertex labels
    ax.text(
        0.5,
        H_TRI + 0.062,
        "周期主导",
        ha="center",
        va="bottom",
        fontsize=10.4,
        color="#181A1E",
    )
    ax.text(
        -0.082,
        0.0,
        "随机主导",
        ha="right",
        va="center",
        fontsize=10.4,
        color="#181A1E",
    )
    ax.text(
        1.082,
        0.0,
        "均衡主导",
        ha="left",
        va="center",
        fontsize=10.4,
        color="#181A1E",
    )

    # Directional arrows and axis titles (matching original Nat Water style)
    arrow_kw = dict(
        arrowstyle="-|>,head_length=0.55,head_width=0.28",
        lw=1.7,
        color="#111316",
        shrinkA=0,
        shrinkB=0,
    )

    # Left arrow pointing UP-RIGHT along left edge
    p_a0 = tern_to_xy(15.0, 0.0, 85.0)
    p_a1 = tern_to_xy(90.0, 0.0, 10.0)
    off_l_x, off_l_y = -0.114, 0.054
    ax.annotate(
        "",
        xy=(p_a1[0] + off_l_x, p_a1[1] + off_l_y),
        xytext=(p_a0[0] + off_l_x, p_a0[1] + off_l_y),
        arrowprops=arrow_kw,
    )
    mid_l = tern_to_xy(52.5, 0.0, 47.5)
    ax.text(
        mid_l[0] + off_l_x - 0.032,
        mid_l[1] + off_l_y + 0.019,
        "峰值响应度",
        ha="center",
        va="center",
        rotation=60,
        fontsize=10.4,
        color="#181A1E",
    )

    # Right arrow pointing DOWN-RIGHT along right edge
    p_b0 = tern_to_xy(90.0, 10.0, 0.0)
    p_b1 = tern_to_xy(15.0, 85.0, 0.0)
    off_r_x, off_r_y = 0.114, 0.054
    ax.annotate(
        "",
        xy=(p_b1[0] + off_r_x, p_b1[1] + off_r_y),
        xytext=(p_b0[0] + off_r_x, p_b0[1] + off_r_y),
        arrowprops=arrow_kw,
    )
    mid_r = tern_to_xy(52.5, 47.5, 0.0)
    ax.text(
        mid_r[0] + off_r_x + 0.032,
        mid_r[1] + off_r_y + 0.019,
        "基线稳定性",
        ha="center",
        va="center",
        rotation=-60,
        fontsize=10.4,
        color="#181A1E",
    )

    # Bottom arrow pointing LEFT along bottom edge
    p_c0 = tern_to_xy(0.0, 15.0, 85.0)
    p_c1 = tern_to_xy(0.0, 85.0, 15.0)
    off_b_y = -0.095
    ax.annotate(
        "",
        xy=(p_c0[0], p_c0[1] + off_b_y),
        xytext=(p_c1[0], p_c1[1] + off_b_y),
        arrowprops=arrow_kw,
    )
    ax.text(
        0.5,
        off_b_y - 0.042,
        "瞬态波动率",
        ha="center",
        va="top",
        fontsize=10.4,
        color="#181A1E",
    )

    # Plot scatter points (largest underneath so smaller points remain sharp & readable)
    xs, ys = tern_to_xy(p, e, o)
    areas = _size_to_area(sz)
    order = np.argsort(-areas)
    ax.scatter(
        xs[order],
        ys[order],
        s=areas[order],
        c=lat[order],
        cmap=cmap,
        norm=norm,
        edgecolors="#121417",
        linewidths=0.38,
        alpha=0.95,
        zorder=5,
        clip_on=False,
    )

    ax.set_xlim(-0.20, 1.20)
    ax.set_ylim(-0.175, H_TRI + 0.11)


def main() -> None:
    _setup_rc()
    _, cmap = _resolve_colors_and_cmap()
    norm = mpl.colors.Normalize(vmin=55.45, vmax=68.44)

    rng = np.random.default_rng(202604)
    pa, ea, oa, lata, sza = _generate_panel_a_data(rng)
    pb, eb, ob, latb, szb = _generate_panel_b_data(rng)

    # Exact aspect matching 1507x2071 (ar=0.7277)
    fig = plt.figure(figsize=(8.0, 10.6), facecolor="#FFFFFF")

    ax_a = fig.add_axes([0.115, 0.514, 0.825, 0.468])
    ax_b = fig.add_axes([0.115, 0.008, 0.825, 0.468])

    _draw_ternary_panel(ax_a, pa, ea, oa, lata, sza, cmap, norm)
    _draw_ternary_panel(ax_b, pb, eb, ob, latb, szb, cmap, norm)

    # Panel letters & left rotated regime labels
    fig.text(0.008, 0.988, "a", fontsize=15.5, fontweight="bold", ha="left", va="top", color="#111315")
    fig.text(0.008, 0.478, "b", fontsize=15.5, fontweight="bold", ha="left", va="top", color="#111315")

    fig.text(
        0.018,
        0.772,
        "连续稳态工况",
        rotation=90,
        ha="center",
        va="center",
        fontsize=11.0,
        color="#181A1E",
    )
    fig.text(
        0.018,
        0.268,
        "分段离散工况",
        rotation=90,
        ha="center",
        va="center",
        fontsize=11.0,
        color="#181A1E",
    )

    # Size legend in upper-left space of panel b (matches original layout)
    leg_ax = fig.add_axes([0.045, 0.355, 0.210, 0.145])
    leg_ax.axis("off")
    leg_ax.set_xlim(0.0, 1.0)
    leg_ax.set_ylim(0.0, 1.0)
    leg_ax.text(
        0.49,
        0.92,
        r"$\log_{10}$(系统规模)",
        ha="center",
        va="center",
        fontsize=9.8,
        color="#181A1E",
    )
    size_levels = [1, 2, 3, 4, 5]
    y_positions = np.linspace(0.71, 0.09, 5)
    for lvl, yy in zip(size_levels, y_positions):
        leg_ax.scatter(
            [0.37],
            [yy],
            s=_size_to_area(np.array([float(lvl)])),
            facecolors="none",
            edgecolors="#1B1E23",
            linewidths=0.75,
        )
        leg_ax.text(0.51, yy, str(lvl), ha="left", va="center", fontsize=9.2, color="#181A1E")

    # Vertical colorbar legend in upper-right space of panel b
    cax = fig.add_axes([0.785, 0.402, 0.049, 0.088])
    sm = mpl.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical")
    cb.outline.set_edgecolor("#1D2024")
    cb.outline.set_linewidth(0.75)
    cb.set_ticks([55.45, 68.44])
    cb.set_ticklabels(["55.45", "68.44"])
    cb.ax.tick_params(labelsize=8.8, length=0, pad=4, colors="#181A1E")
    cax.text(
        0.50,
        1.15,
        r"空间梯度指标 ($\theta$)",
        transform=cax.transAxes,
        ha="center",
        va="bottom",
        fontsize=9.6,
        color="#181A1E",
    )

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00055.png"
    )
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
