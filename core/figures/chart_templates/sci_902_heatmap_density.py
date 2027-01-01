# -*- coding: utf-8 -*-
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


PARULA_STOPS = [
    "#3D26AC",
    "#443AD1",
    "#4850F3",
    "#3F66F2",
    "#2E81F9",
    "#2797EB",
    "#1DAADF",
    "#01B8C6",
    "#2AC2AB",
    "#47CB82",
    "#81CB58",
    "#BAC42F",
    "#EABB2F",
    "#FDC733",
    "#F5E128",
    "#FFFD15",
]


def _resolve_colormap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        cols = list(get_palette("auto"))
        if len(cols) >= 2:
            return LinearSegmentedColormap.from_list("nma_theme_field", cols, N=512)

    return LinearSegmentedColormap.from_list("nma_parula_exact", PARULA_STOPS, N=512)


def _generate_magnetic_field(n_grid: int = 32, extent: float = 11.45):
    rng = np.random.default_rng(20260902)
    edges = np.linspace(-extent, extent, n_grid + 1)
    centers = 0.5 * (edges[:-1] + edges[1:])
    X, Y = np.meshgrid(centers, centers)

    # Ring geometry centered near origin with slight asymmetry matching a scanned annular field
    dx = X - 0.12
    dy = Y - 0.18
    r = np.hypot(dx, dy)
    theta = np.arctan2(dy, dx)

    # Background decays smoothly from center cavity (~0.92 mT) toward outer corners (~0.32 mT)
    base_bg = 0.25 + 0.69 * np.exp(-(r / 10.6) ** 2.35)

    # Primary annular flux density band (slightly wider/brighter toward right)
    r_ring = 7.80 + 0.24 * np.cos(theta - 0.10) + 0.16 * np.sin(2.0 * theta - 0.35)
    sigma_r = 1.98 + 0.22 * np.cos(theta + 0.10)
    ring_env = np.exp(-0.5 * ((r - r_ring) / sigma_r) ** 2)

    # Azimuthal amplitude modulation calibrated to avoid flat clipping on right arc
    ring_amp = (
        1.58
        + 0.42 * np.cos(theta - 0.15)
        + 0.14 * np.cos(2.0 * theta - 0.10)
        + 0.18 * np.sin(theta + 0.20)
    )
    # Upper yellow-amber arc enhancement (theta ~ 95 deg -> ~2.95-3.15 mT)
    upper_arc = 0.90 * np.exp(-0.5 * (((theta - 1.66 + np.pi) % (2.0 * np.pi) - np.pi) / 0.58) ** 2)
    # Subtle cooler green bridge on upper-right transition (~48 deg -> ~2.55 mT)
    ur_dip = -0.30 * np.exp(-0.5 * (((theta - 0.90 + np.pi) % (2.0 * np.pi) - np.pi) / 0.28) ** 2)
    # Lower-left warm lobe enhancement (theta ~ -120 deg -> ~2.85-3.05 mT)
    lower_left_lobe = 0.88 * np.exp(-0.5 * (((theta + 2.04 + np.pi) % (2.0 * np.pi) - np.pi) / 0.34) ** 2)
    # Slight lower-center warmth (~-85 deg -> ~2.55 mT)
    lower_mid = 0.40 * np.exp(-0.5 * (((theta + 1.48 + np.pi) % (2.0 * np.pi) - np.pi) / 0.55) ** 2)

    ring_field = (ring_amp + upper_arc + ur_dip + lower_left_lobe + lower_mid) * ring_env

    # Compact right-side hotspot (x ~ 8.0, y ~ 0.35) surrounded by warm amber-orange crescent
    right_crescent = 0.55 * np.exp(-0.5 * (((X - 7.55) / 1.75) ** 2 + ((Y - 0.60) / 3.70) ** 2))
    right_peak = 0.90 * np.exp(-0.5 * (((X - 8.10) / 1.20) ** 2 + ((Y - 0.35) / 1.65) ** 2))
    # Upper-right amber shoulder connecting crescent smoothly upward (x ~ 6.1, y ~ 5.0)
    upper_right_shoulder = 0.72 * np.exp(-0.5 * (((X - 6.15) / 1.45) ** 2 + ((Y - 4.95) / 1.65) ** 2))
    # Lower-right amber taper (x ~ 6.6, y ~ -4.0)
    lower_right_tail = 0.44 * np.exp(-0.5 * (((X - 6.55) / 1.50) ** 2 + ((Y + 3.90) / 1.70) ** 2))

    # Localized secondary bump on lower-left arc
    ll_bump = 0.24 * np.exp(-0.5 * (((X + 3.25) / 1.65) ** 2 + ((Y + 6.45) / 1.30) ** 2))

    # Gentle sensor-like spatial variation
    raw_noise = rng.normal(0.0, 0.09, size=X.shape)
    smooth_noise = gaussian_filter(raw_noise, sigma=0.78, mode="nearest")

    B = (
        base_bg
        + ring_field
        + right_crescent
        + right_peak
        + upper_right_shoulder
        + lower_right_tail
        + ll_bump
        + smooth_noise
    )
    # Soft saturation near colorbar top to preserve gradient texture without flat yellow slab
    B = np.where(B > 3.55, 3.55 + 0.39 * np.tanh((B - 3.55) / 0.55), B)
    B = np.clip(B, 0.26, 3.94)
    return B, edges


def main():
    cmap = _resolve_colormap()
    B, edges = _generate_magnetic_field(n_grid=32, extent=11.45)

    # Match reference aspect ratio (841 x 693 -> AR = 1.2136)
    fig = plt.figure(figsize=(6.40, 5.274), dpi=240, facecolor="#FFFFFF")

    # Invisible corner anchors to preserve exact canvas aspect ratio under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False, zorder=-10)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.scatter([0.004, 0.996], [0.004, 0.996], s=0.3, color="#FEFEFE", linewidths=0)

    # Main square field heatmap axes matching reference geometry
    ax = fig.add_axes([0.212, 0.242, 0.562, 0.682])
    im = ax.imshow(
        B,
        origin="lower",
        extent=[edges[0], edges[-1], edges[0], edges[-1]],
        cmap=cmap,
        vmin=0.25,
        vmax=3.95,
        interpolation="nearest",
        aspect="auto",
    )

    ax.set_xlim(edges[0], edges[-1])
    ax.set_ylim(edges[0], edges[-1])
    ax.xaxis.set_major_locator(FixedLocator([-10, 0, 10]))
    ax.yaxis.set_major_locator(FixedLocator([-10, -5, 0, 5, 10]))
    ax.set_xticklabels(["-10", "0", "10"], fontsize=14.5, color="#1F1F1F")
    ax.set_yticklabels(["-10", "-5", "0", "5", "10"], fontsize=14.5, color="#1F1F1F")
    ax.tick_params(axis="both", which="major", length=0, pad=8)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#3D3D3F")
        spine.set_linewidth(0.85)

    ax.set_xlabel("横向位置 $x$ (mm)", fontsize=17.0, labelpad=12, color="#141414")
    ax.set_ylabel("纵向位置 $y$ (mm)", fontsize=17.0, labelpad=11, color="#141414")

    # Colorbar placed flush beside the main field map
    cax = fig.add_axes([0.789, 0.242, 0.032, 0.682])
    cbar = fig.colorbar(im, cax=cax)
    cb_ticks = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5]
    cbar.set_ticks(cb_ticks)
    cbar.set_ticklabels(["0.5", "1", "1.5", "2", "2.5", "3", "3.5"])
    cax.tick_params(
        axis="y",
        which="major",
        direction="in",
        length=3.2,
        width=0.75,
        color="#3D3D3F",
        pad=6,
        labelsize=14.5,
        right=True,
        left=False,
        labelright=True,
        labelleft=False,
    )
    for lbl in cax.get_yticklabels():
        lbl.set_color("#1F1F1F")
    for spine in cax.spines.values():
        spine.set_visible(True)
        spine.set_color("#3D3D3F")
        spine.set_linewidth(0.85)

    cbar.set_label("磁感应强度 $B$ (mT)", fontsize=15.0, labelpad=10, color="#141414")

    # Panel identifier matching reference top-left placement
    fig.text(
        0.044,
        0.946,
        "E",
        fontsize=28,
        fontweight="bold",
        color="#050505",
        ha="left",
        va="top",
        fontfamily=["DejaVu Sans", "Microsoft YaHei"],
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
