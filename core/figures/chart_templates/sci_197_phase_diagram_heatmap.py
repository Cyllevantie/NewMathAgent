import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_cmap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        cols = get_palette("auto")
        if len(cols) >= 3:
            return mcolors.LinearSegmentedColormap.from_list("nma_theme_seq", cols[:6], N=256)
    stops = [
        (0.00, "#FEFEFD"),
        (0.10, "#F1D1D1"),
        (0.20, "#E4A4A4"),
        (0.30, "#D67877"),
        (0.40, "#C8494A"),
        (0.50, "#BC2322"),
        (0.60, "#972420"),
        (0.70, "#75231D"),
        (0.80, "#50201C"),
        (0.90, "#2B1B1C"),
        (1.00, "#171417"),
    ]
    return mcolors.LinearSegmentedColormap.from_list("kitaev_crimson", stops, N=512)


def _generate_phase_map(nx: int = 50, ny: int = 50) -> np.ndarray:
    rng = np.random.default_rng(12473)
    alphas = (np.arange(nx) + 0.5) * (1000.0 / nx)  # 10, 30, ..., 990
    cs = (np.arange(ny) + 0.5) * (5000.0 / ny)      # 50, 150, ..., 4950
    AA, CC = np.meshgrid(alphas, cs)

    Z = np.zeros((ny, nx), dtype=float)

    # Smooth background ramp in the left low-alpha region (alpha < ~215)
    # Silky smooth horizontal progression matching the original
    left_ramp = np.clip(0.015 + 0.25 * (AA / 215.0) ** 1.18, 0.0, 0.28)
    # Subtle vertical lightening toward high C for alpha < 215
    left_ramp *= np.clip(1.06 - 0.14 * (CC / 5000.0), 0.90, 1.06)

    # Diagonal boundary curve for lower-right cutoff (C_cut)
    c_cut = np.interp(
        AA,
        [0, 120, 220, 320, 420, 520, 620, 720, 820, 920, 1000],
        [40, 65, 130, 225, 340, 465, 595, 735, 895, 1095, 1265],
    )

    # Smooth diagonal fan rising toward c_cut in the lower-left (alpha < 440, C < 1150)
    # No sharp rectangular cutoff at alpha=240 or 340!
    dist_to_cut = np.maximum(CC - c_cut, 0.0)
    fan_decay = np.exp(-(dist_to_cut / (240.0 + 0.65 * np.maximum(AA - 140.0, 0.0))) ** 1.35)
    fan_x = np.clip((AA - 45.0) / 360.0, 0.0, 1.0) ** 1.15
    Z = np.clip(left_ramp + 0.42 * fan_decay * fan_x, 0.0, 0.72)

    # Crisp U-shaped crimson-to-maroon tongue in the middle region
    # Left boundary: vertical at alpha ~ 218 for C >= 2250, curving right down to (300, 950)
    left_edge = np.where(
        CC >= 2250.0,
        218.0,
        218.0 + 92.0 * np.clip((2250.0 - CC) / 1300.0, 0.0, 1.0) ** 2.2,
    )
    # Right boundary of the crimson tongue: stair-stepped rise from (375, 950) to (505, 2250), then ~498-510
    right_edge = np.where(
        CC >= 2250.0,
        498.0 + 12.0 * np.clip((4900.0 - CC) / 2650.0, 0.0, 1.0),
        375.0 + 135.0 * np.clip((CC - 950.0) / 1300.0, 0.0, 1.0) ** 0.74,
    )
    in_tongue = (CC >= 950.0) & (AA >= left_edge) & (AA <= right_edge)
    tongue_frac = np.clip((AA - left_edge) / np.maximum(right_edge - left_edge, 1.0), 0.0, 1.0)
    # Smooth gradient from bright crimson (~0.49) at left edge to dark maroon (~0.69) at right edge
    tongue_val = 0.488 + 0.195 * (tongue_frac ** 0.90) + 0.025 * np.clip((2200.0 - CC) / 1300.0, 0.0, 1.0)
    Z[in_tongue] = tongue_val[in_tongue]

    # Upper plateau boundary: sharper maroon nose near alpha=565 up to C=2850, flat ~2450 elsewhere
    nose = 410.0 * np.exp(-((AA - 565.0) / 42.0) ** 2)
    c_plat = 2450.0 + nose + 65.0 * np.clip((AA - 820.0) / 180.0, 0.0, 1.0)

    # Dark upper-right plateau (C >= c_plat for AA >= 520, plus soft step band at AA in [498, 520] for C >= 2450)
    in_charcoal_band = (AA >= 498.0) & (AA < 528.0) & (CC >= 2250.0)
    Z[in_charcoal_band] = 0.855 + 0.035 * np.clip((AA[in_charcoal_band] - 498.0) / 30.0, 0.0, 1.0)

    in_plateau = (AA >= 528.0) & (CC >= c_plat)
    plat_x = np.clip((AA - 528.0) / 420.0, 0.0, 1.0)
    plat_y = np.clip((CC - c_plat) / 2200.0, 0.0, 1.0)
    Z[in_plateau] = 0.888 + 0.042 * (plat_x[in_plateau] ** 0.65) + 0.018 * plat_y[in_plateau]

    # Diagonal narrow transition seam right outside the lower-right edge of the tongue
    in_seam = (CC >= 950.0) & (CC < 2350.0) & (AA > right_edge) & (AA <= right_edge + 24.0)
    Z[in_seam] = 0.84 + 0.04 * np.clip((AA[in_seam] - right_edge[in_seam]) / 24.0, 0.0, 1.0)

    # Middle-right warm dark maroon shelf between diagonal wedge and plateau
    in_shelf = (AA > right_edge) & (~in_tongue) & (~in_charcoal_band) & (~in_seam) & (CC < c_plat) & (CC >= c_cut)
    shelf_val = (
        0.735
        + 0.042 * np.clip((CC - c_cut) / 1600.0, 0.0, 1.0)
        + 0.030 * np.clip((AA - 520.0) / 480.0, 0.0, 1.0)
    )
    Z[in_shelf] = shelf_val[in_shelf]

    # Smooth diagonal dark charcoal trough / wedge rising from (280, 220) to (980, 1550)
    ridge_center = np.interp(
        AA,
        [180, 300, 420, 560, 720, 860, 1000],
        [120, 245, 420, 640, 920, 1270, 1620],
    )
    in_main_wedge = (CC >= c_cut) & (AA >= 250.0) & (CC <= ridge_center + 140.0)
    # Only deepen to charcoal above the red ribbon (dist_to_cut > 90)
    wedge_t = np.exp(-((CC - (c_cut + 155.0)) / (115.0 + 0.08 * AA)) ** 2)
    wedge_strength = 0.22 * np.clip((AA - 240.0) / 220.0, 0.0, 1.0)
    # Limit wedge strength inside low-left region to keep smooth fan transition
    Z[in_main_wedge] = np.clip(
        Z[in_main_wedge] + wedge_strength[in_main_wedge] * wedge_t[in_main_wedge],
        0.0,
        0.92,
    )

    # Dark charcoal sliver in the far right above the red ribbon (alpha >= 710)
    in_sliver = in_shelf & (AA >= 710.0) & (CC >= c_cut + 120.0) & (CC <= ridge_center + 130.0)
    sliver_val = 0.855 + 0.075 * np.clip((AA[in_sliver] - 710.0) / 270.0, 0.0, 1.0)
    Z[in_sliver] = np.maximum(Z[in_sliver], sliver_val)

    # Small crimson step right below the tongue bottom-right corner (alpha=410..480, C=700..1150)
    step_red = np.exp(-((AA - 432.0) / 36.0) ** 2 - ((CC - 940.0) / 185.0) ** 2)
    blend_zone = (CC >= c_cut + 90.0) & (CC < 1200.0) & (AA >= 380.0) & (AA <= 500.0)
    Z[blend_zone] = Z[blend_zone] * (1.0 - 0.38 * step_red[blend_zone]) + 0.49 * (0.38 * step_red[blend_zone])

    # Crisp thin bright crimson ribbon directly along c_cut for alpha >= 160
    in_ribbon = (CC >= c_cut) & (CC < c_cut + 150.0) & (AA >= 160.0)
    rib_frac = np.clip((CC[in_ribbon] - c_cut[in_ribbon]) / 150.0, 0.0, 1.0)
    rib_weight = np.clip((AA[in_ribbon] - 160.0) / 140.0, 0.0, 1.0)
    rib_target = 0.49 + 0.25 * rib_frac
    Z[in_ribbon] = Z[in_ribbon] * (1.0 - rib_weight) + rib_target * rib_weight

    # Below c_cut: mostly pure white with sparse scattered numerical speckles fading away
    below = CC < c_cut
    Z[below] = 0.0
    dist_below = c_cut - CC
    prob = np.where(
        AA >= 180.0,
        0.65 * np.exp(-dist_below / 200.0) + 0.065 * np.exp(-dist_below / 620.0),
        0.0,
    )
    mask_speck = below & (AA >= 180.0) & (rng.random((ny, nx)) < prob)
    speck_val = rng.uniform(0.08, 0.48, size=(ny, nx)) * np.exp(-dist_below / 780.0)
    near_band = mask_speck & (dist_below < 130.0)
    speck_val[near_band] = rng.uniform(0.26, 0.58, size=near_band.sum())
    Z[mask_speck] = speck_val[mask_speck]

    Z = np.clip(Z, 0.0, 0.96)

    # Outer empty white margin columns/rows matching the reference grid boundary
    Z[:, 0] = 0.0   # alpha in [0, 20)
    Z[0, :] = 0.0   # C in [0, 100)
    Z[1:, 1] = np.clip(0.025 + 0.015 * np.clip((cs[1:] - 100.0) / 4000.0, 0.0, 1.0), 0.0, 0.05)
    return Z


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    Z = _generate_phase_map(nx=50, ny=50)
    cmap = _build_cmap()

    # Reference figure aspect ratio: 833 x 912 (0.9134)
    fig = plt.figure(figsize=(6.0, 6.57), facecolor="#FFFFFF")

    # Explicit normalized axes matching reference box proportions closely
    # Main heatmap is ~1:1 square
    ax = fig.add_axes([0.220, 0.142, 0.725, 0.662])
    cax = fig.add_axes([0.220, 0.822, 0.725, 0.034])

    # Display with crisp square pixels (interpolation="nearest")
    im = ax.imshow(
        Z,
        origin="lower",
        extent=[0.0, 1000.0, 0.0, 5000.0],
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=0.975,
        interpolation="nearest",
        rasterized=False,
    )

    # White upward triangle marker in upper-right dark plateau
    ax.plot(
        836.0,
        4165.0,
        marker="^",
        markersize=9.5,
        markerfacecolor="#FFFFFF",
        markeredgecolor="#FFFFFF",
        markeredgewidth=0.6,
        linestyle="None",
        zorder=5,
    )

    # Axis limits, ticks, and localized Chinese labels
    ax.set_xlim(0.0, 1000.0)
    ax.set_ylim(0.0, 5000.0)

    ax.set_xticks([0, 200, 400, 600, 800])
    ax.set_xticklabels(["0", "200", "400", "600", "800"], fontsize=12.5, color="#000000")
    ax.set_yticks([0, 1000, 2000, 3000, 4000])
    ax.set_yticklabels(["0", "1,000", "2,000", "3,000", "4,000"], fontsize=12.5, color="#000000")

    ax.tick_params(axis="both", which="major", direction="out", length=6, width=0.9, pad=7, color="#000000")
    ax.tick_params(axis="x", top=False, labeltop=False)
    ax.tick_params(axis="y", right=False, labelright=False)

    ax.set_xlabel(r"扭转率 $\alpha$ ($\mathrm{m}^{-1}$)", fontsize=14, labelpad=11, color="#000000")
    ax.set_ylabel(r"耦合强度 $C$ ($\mathrm{m}^{-1}$)", fontsize=14, labelpad=10, color="#000000")

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(0.9)
        spine.set_color("#000000")

    # Top horizontal colorbar
    cbar = fig.colorbar(im, cax=cax, orientation="horizontal")
    cbar.outline.set_linewidth(0.9)
    cbar.outline.set_edgecolor("#000000")
    cax.xaxis.set_ticks_position("top")
    cax.xaxis.set_label_position("top")
    cbar_ticks = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
    cbar_labels = ["0", "0.1", "0.2", "0.3", "0.4", "0.5", "0.6", "0.7", "0.8", "0.9"]
    cbar.set_ticks(cbar_ticks)
    cbar.set_ticklabels(cbar_labels)
    cax.tick_params(axis="x", which="major", direction="out", length=5.5, width=0.9, pad=5, labelsize=12, colors="#000000")
    cax.set_xlabel(r"Kitaev 和 ($\mathcal{C}$)", fontsize=14, labelpad=10, color="#000000")

    # Panel label 'b'
    fig.text(0.052, 0.942, "b", fontsize=21, fontweight="bold", ha="left", va="top", color="#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
