# -*- coding: utf-8 -*-
"""Replication of Cell Systems 3D response surface & density-likelihood composite plot (d00038)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import LogFormatterMathtext, LogLocator, NullFormatter
from scipy.interpolate import RectBivariateSpline

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_colormap, get_palette
except Exception:  # pragma: no cover
    get_palette = None
    get_colormap = None

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme() -> tuple[str, str, LinearSegmentedColormap | plt.Colormap]:
    """Return original Cell Systems line colors & green-lime-teal colormap by default,
    honoring NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP dynamically."""
    env_pal = os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    env_cmap = os.environ.get("NMA_FIG_CMAP")

    if env_pal and get_palette is not None:
        pal = list(get_palette("auto"))
        line_color = pal[0]
        dot_color = pal[min(1, len(pal) - 1)]
    else:
        line_color = "#1F77B4"
        dot_color = "#1F77B4"

    if env_cmap:
        if get_colormap is not None:
            try:
                cmap = get_colormap(env_cmap)
            except Exception:
                cmap = plt.get_cmap(env_cmap)
        else:
            cmap = plt.get_cmap(env_cmap)
    elif env_pal and get_palette is not None:
        pal = list(get_palette("auto"))
        stops = pal[: min(4, len(pal))]
        if len(stops) < 2:
            stops = [stops[0], "#F5E85B"]
        cmap = LinearSegmentedColormap.from_list("nma_dynamic_surf", stops, N=256)
    else:
        # Exact original Cell Systems viridis-like gradient sampled from lib1_11218_p04.png
        cmap = LinearSegmentedColormap.from_list(
            "cell_syst_surf",
            [
                (0.00, "#431D6E"),  # Deep indigo-violet bottom corner (x=8, y=5)
                (0.20, "#32698C"),  # Deep slate blue-teal
                (0.42, "#249F84"),  # Emerald teal
                (0.62, "#34AF7E"),  # Bright emerald green
                (0.78, "#89D44A"),  # Vivid lime green
                (0.92, "#D1E230"),  # Chartreuse lime-yellow
                (1.00, "#FBE823"),  # Luminous lemon-yellow ridge
            ],
            N=256,
        )

    return line_color, dot_color, cmap


def _density_profile(z: np.ndarray) -> np.ndarray:
    """Sharp narrow slightly left-skewed density peaking at z~0.03, height~3.16."""
    # Core sharp peak
    core = 2.62 * np.exp(-0.5 * ((z - 0.035) / 0.112) ** 2)
    # Slightly asymmetric heavier left tail / shoulder (matching original curve closely)
    left_sh = 0.56 * np.where(
        z < 0.02,
        np.exp(-0.5 * ((z - 0.02) / 0.34) ** 2),
        np.exp(-0.5 * ((z - 0.02) / 0.19) ** 2),
    )
    # Faint broad lower skirt reaching near 0 around [-1.5, +0.9]
    skirt = 0.14 * np.where(
        z < 0.0,
        np.exp(-0.5 * ((z + 0.25) / 0.48) ** 2),
        np.exp(-0.5 * ((z - 0.0) / 0.28) ** 2),
    )
    y = core + left_sh + skirt
    # Scale peak precisely to 3.16
    y *= 3.16 / np.max(y)
    # Smoothly vanish outside tails
    y *= np.where(z < -2.3, np.exp(-((z + 2.3) / 0.35) ** 2), 1.0)
    y *= np.where(z > 1.3, np.exp(-((z - 1.3) / 0.35) ** 2), 1.0)
    return y


def _likelihood_grid() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """4x4 log-scale sampling grid mimicking the original 3D log-likelihood surface."""
    xs = np.array([5.0, 6.0, 7.0, 8.0])
    ys = np.array([5.0, 6.0, 7.0, 8.0])
    # Rows correspond to y (post-selection), columns to x (initial)
    # At y=8 (high post-selection): flat luminous yellow ridge near -0.85..-0.95
    # At x=8, y=5 (high initial, low post-selection): steep indigo drop to -7.85
    Z = np.array(
        [
            [-4.65, -5.60, -6.70, -7.85],  # y = 10^5
            [-2.55, -2.75, -3.55, -4.35],  # y = 10^6
            [-1.35, -1.28, -1.55, -2.05],  # y = 10^7
            [-0.95, -0.88, -0.86, -0.88],  # y = 10^8
        ]
    )
    return xs, ys, Z


def build_figure() -> plt.Figure:
    line_color, dot_color, cmap = _resolve_theme()

    # Exact 2698 x 860 aspect ratio (3.137 : 1)
    fig = plt.figure(figsize=(13.49, 4.30), dpi=240, facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Left panel: 1D z-value probability density curve (wide ~1.25:1 box)
    # ------------------------------------------------------------------
    ax1 = fig.add_axes([0.046, 0.270, 0.226, 0.555], facecolor="#FFFFFF")
    z = np.linspace(-4.7, 5.1, 1000)
    dens = _density_profile(z)
    ax1.plot(z, dens, color=line_color, linewidth=1.45, solid_capstyle="round")

    ax1.set_xlim(-4.7, 5.1)
    ax1.set_ylim(0.0, 3.36)
    ax1.set_xticks([-4, -2, 0, 2, 4])
    ax1.set_yticks([0, 1, 2, 3])
    ax1.set_xlabel("$z$ 值", fontsize=13.0, labelpad=6, color="#1A1A1A")
    ax1.set_ylabel("概率密度", fontsize=13.0, labelpad=7, color="#1A1A1A")
    ax1.tick_params(axis="both", labelsize=11.5, width=0.9, length=3.8, color="#222222", colors="#1A1A1A")
    for sp in ax1.spines.values():
        sp.set_linewidth(0.95)
        sp.set_color("#222222")

    # ------------------------------------------------------------------
    # Middle panel: 3D log-likelihood response surface + 16 sampled nodes
    # ------------------------------------------------------------------
    ax2 = fig.add_axes([0.320, 0.115, 0.340, 0.785], projection="3d", facecolor="#FFFFFF")
    ax2.patch.set_facecolor("#FFFFFF")

    xs, ys, Z = _likelihood_grid()
    Xg, Yg = np.meshgrid(xs, ys)

    # Smooth high-resolution interpolation passing cleanly through the 4x4 grid nodes
    spline = RectBivariateSpline(ys, xs, Z, kx=2, ky=2, s=0.0)
    xf = np.linspace(5.0, 8.0, 64)
    yf = np.linspace(5.0, 8.0, 64)
    Xf, Yf = np.meshgrid(xf, yf)
    Zf = np.clip(spline(yf, xf), -8.0, -0.78)

    # Surface colored strictly by Z elevation matching original viridis-like span
    ax2.plot_surface(
        Xf,
        Yf,
        Zf,
        cmap=cmap,
        vmin=-7.9,
        vmax=-0.85,
        rstride=1,
        cstride=1,
        linewidth=0.0,
        antialiased=True,
        alpha=0.96,
        shade=False,
    )

    # Faint mesh grid contour lines over the surface for crisp depth perception
    ax2.plot_wireframe(
        Xf,
        Yf,
        Zf + 0.015,
        rstride=21,
        cstride=21,
        color="#FFFFFF",
        linewidth=0.35,
        alpha=0.22,
    )

    # 16 sampled observation vertices
    ax2.scatter(
        Xg.ravel(),
        Yg.ravel(),
        Z.ravel() + 0.08,
        s=15,
        color=dot_color,
        edgecolors="#0B3B66",
        linewidths=0.35,
        depthshade=False,
        zorder=10,
    )

    # Subtle light-gray panes & crisp gridlines matching Cell Systems aesthetic
    for axis in (ax2.xaxis, ax2.yaxis, ax2.zaxis):
        axis.pane.fill = True
        axis.pane.set_facecolor((0.97, 0.97, 0.975, 1.0))
        axis.pane.set_edgecolor("#D8DCDC")
        axis._axinfo["grid"]["color"] = (0.82, 0.84, 0.84, 0.85)
        axis._axinfo["grid"]["linewidth"] = 0.6
        axis._axinfo["axisline"]["color"] = "#333333"
        axis._axinfo["axisline"]["linewidth"] = 0.8

    ax2.set_xlim(4.85, 8.15)
    ax2.set_ylim(4.85, 8.15)
    ax2.set_zlim(-8.2, -0.45)

    ax2.set_xticks([5, 6, 7, 8])
    ax2.set_xticklabels([r"$10^5$", r"$10^6$", r"$10^7$", r"$10^8$"], fontsize=9.8)
    ax2.set_yticks([5, 6, 7, 8])
    ax2.set_yticklabels([r"$10^5$", r"$10^6$", r"$10^7$", r"$10^8$"], fontsize=9.8)
    ax2.set_zticks([-8, -6, -4, -2])
    ax2.set_zticklabels(["$-8$", "$-6$", "$-4$", "$-2$"], fontsize=9.8)

    ax2.tick_params(axis="x", pad=0.0, colors="#1A1A1A")
    ax2.tick_params(axis="y", pad=0.0, colors="#1A1A1A")
    ax2.tick_params(axis="z", pad=2.0, colors="#1A1A1A")

    ax2.set_xlabel("初始采样规模", fontsize=11.0, labelpad=14, color="#1A1A1A")
    ax2.set_ylabel("筛选后采样规模", fontsize=11.0, labelpad=17, color="#1A1A1A")
    ax2.set_zlabel("对数似然值", fontsize=11.0, labelpad=9, color="#1A1A1A")

    # Classic viewing angle matching original Cell Systems cube orientation
    ax2.view_init(elev=28, azim=-60)
    ax2.set_box_aspect((1.08, 1.08, 0.88))

    # ------------------------------------------------------------------
    # Right panel: Log-likelihood stability across parameter count (log x)
    # ------------------------------------------------------------------
    ax3 = fig.add_axes([0.742, 0.270, 0.226, 0.555], facecolor="#FFFFFF")
    nv = np.logspace(np.log10(2.8e3), np.log10(1.75e6), 240)
    log_nv = np.log10(nv)
    # Nearly flat near -0.92 up to ~10^5, then gently drooping to -1.16 at ~1.75x10^6
    ll = -0.92 - 0.015 * np.clip(log_nv - 3.45, 0.0, 1.65) - 0.21 * np.maximum(0.0, log_nv - 5.10) ** 1.12
    ax3.plot(nv, ll, color=line_color, linewidth=1.55, solid_capstyle="round")

    ax3.set_xscale("log")
    ax3.set_xlim(1.8e3, 2.5e6)
    ax3.set_ylim(-8.2, -0.45)

    ax3.xaxis.set_major_locator(LogLocator(base=10.0, subs=(1.0,), numticks=6))
    ax3.xaxis.set_major_formatter(LogFormatterMathtext(base=10.0))
    ax3.xaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12))
    ax3.xaxis.set_minor_formatter(NullFormatter())

    ax3.set_xticks([1e4, 1e5, 1e6])
    ax3.set_xticklabels([r"$10^4$", r"$10^5$", r"$10^6$"])
    ax3.set_yticks([-8, -6, -4, -2])

    ax3.set_xlabel("变量规模", fontsize=13.0, labelpad=6, color="#1A1A1A")
    ax3.set_ylabel("对数似然值", fontsize=13.0, labelpad=6, color="#1A1A1A")
    ax3.tick_params(axis="both", which="major", labelsize=11.5, width=0.9, length=3.8, colors="#1A1A1A")
    ax3.tick_params(axis="x", which="minor", length=2.0, width=0.7, colors="#444444")
    for sp in ax3.spines.values():
        sp.set_linewidth(0.95)
        sp.set_color("#222222")

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00038.png"
    )
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
