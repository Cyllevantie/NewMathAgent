# -*- coding: utf-8 -*-
"""
Template d00202: 原位紫外吸收二维光谱热图 (In-situ UV-Vis absorption 2D contour heatmap)
Standalone 1:1 Matplotlib replication with Chinese localization and theme recolor hook.
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FixedLocator
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colormap():
    """Return original sampled spectrum cmap, or theme cmap when env hooks are set."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if env_cmap:
        return plt.get_cmap(env_cmap)

    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) >= 2:
            return LinearSegmentedColormap.from_list("theme_seq", pal, N=256)

    stops = [
        (0.00, "#000696"),
        (0.08, "#0014ab"),
        (0.14, "#0158bc"),
        (0.20, "#01a9d6"),
        (0.25, "#01d6de"),
        (0.32, "#00f9be"),
        (0.40, "#00ff66"),
        (0.50, "#05ff05"),
        (0.60, "#6cff00"),
        (0.70, "#d0ff01"),
        (0.80, "#ffc801"),
        (0.90, "#ff6900"),
        (1.00, "#ff0800"),
    ]
    return LinearSegmentedColormap.from_list("insitu_uv_jet", stops, N=512)


def build_absorption_field(nx=240, ny=240):
    """Synthesize smooth 2D in-situ UV absorption field matching reference morphology."""
    wl = np.linspace(265.0, 400.0, nx)
    cy = np.linspace(0.0, 1.0, ny)
    WL, CY = np.meshgrid(wl, cy)
    U = (WL - 265.0) / 135.0
    V = CY

    def gauss2d(u0, v0, su, sv, amp, rho=0.0):
        du = (U - u0) / su
        dv = (V - v0) / sv
        denom = max(1e-6, 1.0 - rho * rho)
        return amp * np.exp(-0.5 * (du * du - 2.0 * rho * du * dv + dv * dv) / denom)

    Z = np.zeros_like(U, dtype=float)

    # 1. Intense orange-red main absorption peak (top-left, Charge peak)
    Z += gauss2d(0.114, 0.916, 0.049, 0.044, 0.98, rho=-0.10)
    Z += gauss2d(0.122, 0.900, 0.072, 0.076, 0.36, rho=0.06)

    # 2. Elongated vertical green-cyan plume descending into middle Charge region
    Z += gauss2d(0.132, 0.780, 0.056, 0.116, 0.54, rho=0.06)
    Z += gauss2d(0.134, 0.678, 0.050, 0.056, 0.42, rho=-0.05)
    # Soft bottom rim of plume
    Z += gauss2d(0.136, 0.622, 0.056, 0.038, 0.16, rho=0.0)

    # 3. Horizontal cyan shoulder extending rightward across arrow (~315-320 nm)
    Z += gauss2d(0.258, 0.876, 0.108, 0.074, 0.54, rho=0.14)
    Z += gauss2d(0.352, 0.888, 0.072, 0.064, 0.44, rho=0.10)
    Z += gauss2d(0.292, 0.805, 0.098, 0.082, 0.28, rho=0.20)
    Z += gauss2d(0.388, 0.805, 0.058, 0.066, 0.16, rho=0.10)

    # 4. Left-edge faint cobalt-blue trail spanning Discharge -> early Charge
    Z += gauss2d(0.125, 0.495, 0.054, 0.118, 0.19, rho=-0.05)
    Z += gauss2d(0.128, 0.310, 0.058, 0.105, 0.085, rho=-0.06)
    Z += gauss2d(0.085, 0.120, 0.048, 0.075, 0.042, rho=0.12)
    # Slight narrow band around u=0.19 in lower Discharge
    Z += gauss2d(0.195, 0.445, 0.046, 0.095, 0.072, rho=-0.08)

    # 5. Organic subtle blue background patches matching contour bands in reference
    Z += gauss2d(0.840, 0.785, 0.135, 0.110, 0.105, rho=0.10)
    Z += gauss2d(0.885, 0.655, 0.105, 0.085, 0.095, rho=-0.20)
    Z += gauss2d(0.680, 0.625, 0.115, 0.072, 0.095, rho=0.05)
    Z += gauss2d(0.562, 0.692, 0.036, 0.036, 0.115, rho=0.0)
    Z += gauss2d(0.475, 0.635, 0.065, 0.062, 0.095, rho=-0.15)
    Z += gauss2d(0.865, 0.945, 0.145, 0.058, 0.090, rho=0.0)
    Z += gauss2d(0.545, 0.925, 0.085, 0.060, 0.075, rho=-0.10)
    Z += gauss2d(0.955, 0.425, 0.065, 0.100, 0.095, rho=0.05)
    Z += gauss2d(0.545, 0.415, 0.075, 0.070, 0.075, rho=0.10)
    Z += gauss2d(0.440, 0.165, 0.060, 0.105, 0.070, rho=0.0)
    Z += gauss2d(0.755, 0.465, 0.090, 0.090, 0.070, rho=-0.10)
    Z += gauss2d(0.320, 0.560, 0.062, 0.058, 0.070, rho=0.10)

    # Low-amplitude wavy baseline across the spectrum
    rng = np.random.default_rng(20202)
    noise_coarse = rng.normal(0.0, 1.0, (ny, nx))
    noise_smooth = gaussian_filter(noise_coarse, sigma=(10.5, 11.5))
    noise_smooth = noise_smooth / (np.std(noise_smooth) + 1e-9)

    noise_mid = gaussian_filter(rng.normal(0.0, 1.0, (ny, nx)), sigma=(5.2, 5.8))
    noise_mid = noise_mid / (np.std(noise_mid) + 1e-9)

    bg = 0.088 + 0.030 * noise_smooth + 0.014 * noise_mid
    # Subtle broad dark-blue depressions matching reference bottom-right and mid-right
    bg -= gauss2d(0.725, 0.135, 0.095, 0.085, 0.082, rho=-0.05)
    bg -= gauss2d(0.525, 0.160, 0.065, 0.095, 0.045, rho=0.10)
    bg -= gauss2d(0.895, 0.125, 0.075, 0.105, 0.048, rho=0.0)
    bg -= gauss2d(0.585, 0.525, 0.060, 0.070, 0.042, rho=0.05)
    bg -= gauss2d(0.390, 0.405, 0.045, 0.065, 0.038, rho=-0.10)
    bg -= gauss2d(0.670, 0.890, 0.055, 0.085, 0.048, rho=0.0)

    # Steep drop near the far-left edge (wavelength ~265-268 nm)
    left_edge_fade = np.clip((U - 0.005) / 0.052, 0.0, 1.0)
    left_edge_fade = 0.18 + 0.82 * (left_edge_fade ** 0.72)

    # Suppress baseline gently near bottom edge
    bottom_fade = np.clip(0.55 + 0.45 * (V / 0.10), 0.55, 1.0)

    Z_total = (Z + np.maximum(bg, 0.0)) * left_edge_fade * bottom_fade

    # Final tiny smoothing so contour lines look organic and smooth
    Z_total = gaussian_filter(Z_total, sigma=(1.2, 1.2))
    # Slight fine edge modulation so peak color stays vivid orange-red (~1.86)
    Z_total = np.clip(Z_total, 0.0, 2.04)
    return wl, cy, Z_total


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00202.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = resolve_colormap()
    wl, cy, Z = build_absorption_field()

    # Exact aspect ratio matching reference image (916 x 823, ar = 1.113)
    fig = plt.figure(figsize=(7.328, 6.584), facecolor="#FFFFFF")

    # Main square axes matching reference layout
    # Reference plot box: left=0.163, right=0.808, bottom=0.181, top=0.899 (square in pixels)
    ax = fig.add_axes([0.163, 0.181, 0.645, 0.718])

    vmin, vmax = 0.0, 2.08
    levels = np.linspace(vmin, vmax, 36)
    ax.contourf(wl, cy, Z, levels=levels, cmap=cmap, vmin=vmin, vmax=vmax, antialiased=True)
    # Crisp underlying image fallback to prevent white anti-aliasing seams between contour bands
    ax.imshow(
        Z,
        extent=[wl[0], wl[-1], cy[0], cy[-1]],
        origin="lower",
        aspect="auto",
        cmap=cmap,
        vmin=vmin,
        vmax=vmax,
        interpolation="bilinear",
        zorder=0,
    )

    ax.set_xlim(265.0, 400.0)
    ax.set_ylim(0.0, 1.0)

    # Ticks: bottom only, major at 300/350/400, minor at 275/325/375
    ax.xaxis.set_major_locator(FixedLocator([300, 350, 400]))
    ax.xaxis.set_minor_locator(FixedLocator([275, 325, 375]))
    ax.set_xticklabels(["300", "350", "400"], fontsize=17, color="#000000")
    ax.tick_params(
        axis="x",
        which="major",
        bottom=True,
        top=False,
        direction="out",
        length=7.0,
        width=1.4,
        pad=7,
        colors="#000000",
    )
    ax.tick_params(
        axis="x",
        which="minor",
        bottom=True,
        top=False,
        direction="out",
        length=4.5,
        width=1.2,
        colors="#000000",
    )
    ax.tick_params(axis="y", left=False, right=False, labelleft=False, labelright=False)

    ax.set_xlabel("波长 (nm)", fontsize=18.5, labelpad=10, color="#000000")

    # Full crisp black frame
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(1.5)
        spine.set_color("#000000")

    # White upward arrows & vertical process labels (Discharge -> Charge)
    arrow_x = 316.5
    # Discharge (bottom half)
    ax.annotate(
        "",
        xy=(arrow_x, 0.515),
        xytext=(arrow_x, 0.028),
        arrowprops=dict(
            arrowstyle="-|>,head_width=0.34,head_length=0.58",
            color="#FFFFFF",
            lw=1.05,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=5,
    )
    ax.text(
        arrow_x + 4.8,
        0.270,
        "放 电 过 程",
        color="#FFFFFF",
        fontsize=15.5,
        rotation=90,
        ha="center",
        va="center",
        zorder=6,
    )

    # Charge (top half)
    ax.annotate(
        "",
        xy=(arrow_x, 0.972),
        xytext=(arrow_x, 0.525),
        arrowprops=dict(
            arrowstyle="-|>,head_width=0.34,head_length=0.58",
            color="#FFFFFF",
            lw=1.05,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=5,
    )
    ax.text(
        arrow_x + 4.8,
        0.748,
        "充 电 过 程",
        color="#FFFFFF",
        fontsize=15.5,
        rotation=90,
        ha="center",
        va="center",
        zorder=6,
    )

    # Condition annotation inside top-right corner
    ax.text(
        0.960,
        0.918,
        "体系 3Al + 5Ch",
        transform=ax.transAxes,
        color="#FFFFFF",
        fontsize=16.5,
        ha="right",
        va="center",
        zorder=6,
    )

    # Custom colorbar matching exact reference position and borderless clean style
    # Reference CB frac: left=0.889, right=0.922, bottom=0.442, top=0.752
    cax = fig.add_axes([0.888, 0.442, 0.034, 0.310])
    grad = np.linspace(0.0, 1.0, 512).reshape(-1, 1)
    cax.imshow(
        grad,
        extent=[0.0, 1.0, vmin, vmax],
        origin="lower",
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
    )
    cax.set_xticks([])
    cax.set_yticks([])
    for spine in cax.spines.values():
        spine.set_visible(False)

    # Colorbar labels tightly aligned with reference
    cb_cx = 0.888 + 0.034 / 2.0
    fig.text(cb_cx, 0.812, "吸光度", fontsize=17, ha="center", va="bottom", color="#000000")
    fig.text(cb_cx, 0.763, "2.08", fontsize=16.5, ha="center", va="bottom", color="#000000")
    fig.text(cb_cx, 0.426, "0.00", fontsize=16.5, ha="center", va="top", color="#000000")

    # Top-left bold panel label
    fig.text(0.046, 0.942, "G", fontsize=29, fontweight="bold", ha="left", va="top", color="#000000")

    # Use explicit figure size edges so exact aspect ratio (1.113) is preserved
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
