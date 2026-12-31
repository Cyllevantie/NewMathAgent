# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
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


def _build_cmap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        colors = get_palette("auto")
        if len(colors) >= 2:
            return LinearSegmentedColormap.from_list("custom_theme", colors, N=256)
    # 1:1 diverging blue-white-red colormap matching the reference RdBu_r colorbar
    stops = [
        (0.00, "#053B7A"),
        (0.14, "#1E63A8"),
        (0.28, "#4C96C5"),
        (0.41, "#A3C5D7"),
        (0.51, "#F2F1F0"),
        (0.62, "#FAC9B1"),
        (0.74, "#F2A586"),
        (0.84, "#DF7A5E"),
        (0.92, "#B7362D"),
        (1.00, "#6E0B1A"),
    ]
    return LinearSegmentedColormap.from_list("sc_rdbu_r", stops, N=256)


def _synth_panel_top(nx=158, ny=76, seed=7131):
    """Synthesize B_parallel = 8.0 T phase diagram (R_xx in Ohm, range [7, 170])."""
    rng = np.random.default_rng(seed)
    x = np.linspace(-0.801, -0.544, nx)
    y = np.linspace(140.5, 147.0, ny)
    X, Y = np.meshgrid(x, y)

    # Subtle background gradient (pale salmon ~116-123 Ohm)
    R = 119.0 + 3.2 * (X + 0.67) / 0.13 - 2.0 * np.exp(-((X + 0.77) / 0.06) ** 2 - ((Y - 144.8) / 2.2) ** 2)
    R += 1.6 * np.exp(-((Y - 140.5) / 1.4) ** 2) * (1.0 - 0.5 * ((X + 0.72) / 0.10).clip(-1, 1))
    # Slight softening toward upper edge away from the ridge
    R -= 2.2 * np.exp(-((X + 0.68) / 0.09) ** 2 - ((Y - 146.4) / 0.9) ** 2)

    # Sharp diagonal ridge / boundary line: n_ridge(D)
    # Passes near (-0.630, 141.6), (-0.606, 143.0), (-0.582, 145.0), (-0.556, 147.0)
    x_ridge = -0.605 + 0.0121 * (Y - 143.0) - 0.008 * np.exp(-((Y - 140.8) / 1.2) ** 2)
    dx_r = X - x_ridge

    # Resistive ridge right of the boundary, strengthening toward upper right
    ridge_amp = 10.5 + 16.5 * np.clip((Y - 141.2) / 5.5, 0.0, 1.0) ** 1.25
    # Taper bottom tail slightly near D=140.5
    ridge_amp *= 0.35 + 0.65 * (1.0 / (1.0 + np.exp(-(Y - 141.2) / 0.45)))
    # Asymmetric profile: sharp rise on left, gentler decay to right
    ridge_left = np.exp(-((dx_r / 0.0045) ** 2))
    ridge_right = np.exp(-((np.maximum(dx_r, 0.0) / 0.022) ** 1.35))
    ridge = ridge_amp * np.where(dx_r < 0, ridge_left, ridge_right)
    # Extra localized darkening along top-right tip of the ridge
    ridge += 8.0 * np.exp(-((dx_r - 0.004) / 0.011) ** 2 - ((Y - 146.6) / 1.1) ** 2)
    R += ridge

    # Triangular blue superconducting wedge left of the ridge
    # Top edge: gentle upward curve from (-0.745, 144.4) to (-0.582, 145.35)
    t_top = np.clip((X + 0.745) / 0.163, -0.2, 1.2)
    y_top = 144.4 + 0.95 * t_top + 0.18 * np.sin(np.pi * np.clip(t_top, 0.0, 1.0))

    # Bottom edge: from (-0.745, 143.3) sloping down-right to (-0.630, 141.8)
    t_bot = np.clip((X + 0.745) / 0.118, -0.2, 1.2)
    y_bot = 143.3 - 1.55 * t_bot + 0.16 * np.sin(np.pi * np.clip(t_bot, 0.0, 1.0))

    # Smooth signed-like envelope inside the wedge
    env_top = 1.0 / (1.0 + np.exp((Y - y_top) / 0.30))
    env_bot = 1.0 / (1.0 + np.exp((y_bot - Y) / 0.36))
    env_left = 1.0 / (1.0 + np.exp((-0.736 - X) / 0.017))
    # Sharp truncation at the diagonal ridge
    env_right = 1.0 / (1.0 + np.exp((dx_r + 0.0022) / 0.0028))

    wedge = env_top * env_bot * env_left * env_right

    # Faint white halo extending slightly left and down-left of the blue core
    halo_top = 1.0 / (1.0 + np.exp((Y - (y_top + 0.25)) / 0.42))
    halo_bot = 1.0 / (1.0 + np.exp(((y_bot - 0.32) - Y) / 0.50))
    halo_left = 1.0 / (1.0 + np.exp((-0.752 - X) / 0.020))
    halo_right = 1.0 / (1.0 + np.exp((dx_r + 0.001) / 0.0032))
    halo = halo_top * halo_bot * halo_left * halo_right

    # Core blue intensity: medium sky-steel blue (~44-58 Ohm), deepest near (-0.635, 143.9)
    core_profile = 0.68 + 0.36 * np.exp(-((X + 0.632) / 0.055) ** 2 - ((Y - 143.85) / 1.15) ** 2)
    # Soft dip depth so top panel stays light-to-medium blue
    dip = 16.0 * halo + 56.0 * wedge * core_profile
    R = R - dip

    # Subtle lower-boundary faint pale trough extending toward (-0.78, 143.8)
    R -= 4.5 * np.exp(-((X + 0.765) / 0.032) ** 2 - ((Y - 144.0) / 0.85) ** 2)

    # Fine-grain experimental scan noise + slight line-like texture
    noise = rng.normal(0.0, 1.9, size=R.shape)
    row_noise = rng.normal(0.0, 0.55, size=(ny, 1))
    R = gaussian_filter(R, sigma=(0.35, 0.35)) + noise + row_noise
    return x, y, np.clip(R, 7.0, 170.0)


def _synth_panel_bottom(nx=158, ny=76, seed=7132):
    """Synthesize B_parallel = 8.835 T phase diagram (R_xx in Ohm, range [7, 170])."""
    rng = np.random.default_rng(seed)
    x = np.linspace(-0.852, -0.592, nx)
    y = np.linspace(136.5, 143.0, ny)
    X, Y = np.meshgrid(x, y)

    # Background warm salmon (~119-124 Ohm)
    R = 120.5 + 2.8 * (X + 0.72) / 0.13
    R -= 2.0 * np.exp(-((X + 0.80) / 0.055) ** 2 - ((Y - 141.3) / 1.2) ** 2)
    R += 1.5 * np.exp(-((X + 0.62) / 0.045) ** 2 - ((Y - 137.8) / 1.5) ** 2)

    # Diagonal resistive boundary line (shifted left by ~0.05, down by ~4.0)
    # Passes near (-0.688, 137.4), (-0.665, 138.3), (-0.642, 139.5), (-0.627, 140.6), (-0.608, 142.0)
    x_ridge = (
        -0.634
        + 0.0128 * (Y - 140.0)
        - 0.016 * np.exp(-((Y - 137.2) / 1.55) ** 2)
        - 0.004 * np.exp(-((Y - 139.0) / 0.9) ** 2)
    )
    dx_r = X - x_ridge

    # Slightly softer salmon ridge along right boundary, peaking around D=139.5-141.5
    ridge_amp = 9.0 + 7.5 * np.exp(-((Y - 140.2) / 2.2) ** 2)
    ridge_amp *= 0.45 + 0.55 * (1.0 / (1.0 + np.exp(-(Y - 137.5) / 0.55)))
    # Upper continuation fades slightly around D=142.5
    ridge_amp += 3.5 * np.exp(-((Y - 142.2) / 1.1) ** 2)
    ridge_left = np.exp(-((dx_r / 0.0038) ** 2))
    ridge_right = np.exp(-((np.maximum(dx_r, 0.0) / 0.022) ** 1.35))
    ridge = ridge_amp * np.where(dx_r < 0, ridge_left, ridge_right)
    R += ridge

    # Large, deep blue triangular SC4 wedge
    # Top edge: broad, nearly flat around D=141.15 from x=-0.805 to x=-0.63
    t_top = np.clip((X + 0.805) / 0.175, -0.2, 1.2)
    y_top = 141.12 + 0.18 * np.sin(np.pi * np.clip(t_top, 0.0, 1.0)) - 0.18 * (t_top ** 2)

    # Bottom-left edge: crisp straight-ish slope from (-0.805, 140.65) down to (-0.692, 137.35)
    t_bot = np.clip((X + 0.805) / 0.113, -0.2, 1.2)
    y_bot = 140.68 - 3.30 * t_bot + 0.08 * np.sin(np.pi * np.clip(t_bot, 0.0, 1.0))

    # Sharp transitions matching the crisp experimental boundary (slight pixel stair-stepping)
    env_top = 1.0 / (1.0 + np.exp((Y - y_top) / 0.22))
    env_bot = 1.0 / (1.0 + np.exp((y_bot - Y) / 0.20))
    env_left = 1.0 / (1.0 + np.exp((-0.799 - X) / 0.010))
    env_right = 1.0 / (1.0 + np.exp((dx_r + 0.0020) / 0.0018))

    wedge = env_top * env_bot * env_left * env_right

    # Thin crisp white rim just outside the blue wedge
    halo_top = 1.0 / (1.0 + np.exp((Y - (y_top + 0.18)) / 0.28))
    halo_bot = 1.0 / (1.0 + np.exp(((y_bot - 0.18) - Y) / 0.24))
    halo_left = 1.0 / (1.0 + np.exp((-0.809 - X) / 0.011))
    halo_right = 1.0 / (1.0 + np.exp((dx_r + 0.0002) / 0.0020))
    halo = halo_top * halo_bot * halo_left * halo_right

    # Deep cobalt/navy core strongest near (-0.675, 139.8) and stretching left
    core_x = np.clip((X + 0.795) / 0.145, 0.0, 1.0)
    core_y = np.exp(-((Y - 139.75) / 1.55) ** 2)
    core_profile = 0.70 + 0.34 * (core_x ** 0.75) * (0.55 + 0.45 * core_y)
    # Extra deep blue pocket near right-upper center
    core_profile += 0.14 * np.exp(-((X + 0.675) / 0.045) ** 2 - ((Y - 139.85) / 0.95) ** 2)

    dip = 15.0 * halo + 97.0 * wedge * core_profile
    R = R - dip

    # Subtle noise
    noise = rng.normal(0.0, 1.75, size=R.shape)
    row_noise = rng.normal(0.0, 0.48, size=(ny, 1))
    R = gaussian_filter(R, sigma=(0.28, 0.28)) + noise + row_noise
    return x, y, np.clip(R, 7.0, 170.0)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _build_cmap()

    # Exact reference aspect ratio 833 / 752 = 1.1077
    fig = plt.figure(figsize=(6.65, 6.00), facecolor="#FFFFFF")

    # Invisible corner anchors to lock saved bbox aspect ratio to exact 1.108
    fig.add_artist(plt.Text(0.002, 0.002, " ", fontsize=1, alpha=0.0))
    fig.add_artist(plt.Text(0.998, 0.998, " ", fontsize=1, alpha=0.0))

    # Panel geometry matched closely to reference
    left = 0.185
    width = 0.750
    height = 0.295
    bottom_lo = 0.172
    bottom_hi = 0.556

    ax1 = fig.add_axes([left, bottom_hi, width, height])
    ax2 = fig.add_axes([left, bottom_lo, width, height])

    x1, y1, z1 = _synth_panel_top()
    x2, y2, z2 = _synth_panel_bottom()

    im1 = ax1.imshow(
        z1,
        origin="lower",
        extent=[x1[0], x1[-1], y1[0], y1[-1]],
        aspect="auto",
        cmap=cmap,
        vmin=7.0,
        vmax=170.0,
        interpolation="nearest",
    )
    ax2.imshow(
        z2,
        origin="lower",
        extent=[x2[0], x2[-1], y2[0], y2[-1]],
        aspect="auto",
        cmap=cmap,
        vmin=7.0,
        vmax=170.0,
        interpolation="nearest",
    )

    # Configure axes, ticks, spines
    for ax in (ax1, ax2):
        for spine in ax.spines.values():
            spine.set_linewidth(0.85)
            spine.set_color("#1A1A1A")
        ax.tick_params(
            axis="both",
            which="major",
            direction="out",
            length=4.2,
            width=0.85,
            color="#1A1A1A",
            labelsize=11.0,
            pad=5.5,
            top=False,
            right=False,
        )

    ax1.set_xlim(-0.801, -0.544)
    ax1.set_ylim(140.5, 147.0)
    ax1.set_xticks([-0.8, -0.7, -0.6])
    ax1.set_xticklabels(["−0.8", "−0.7", "−0.6"])
    ax1.set_yticks([141, 146])

    ax2.set_xlim(-0.852, -0.592)
    ax2.set_ylim(136.5, 143.0)
    ax2.set_xticks([-0.8, -0.7, -0.6])
    ax2.set_xticklabels(["−0.8", "−0.7", "−0.6"])
    ax2.set_yticks([137, 142])

    # In-panel annotations (Chinese localized & clean physics symbols)
    ax1.text(
        0.025, 0.915,
        r"$B_{\parallel} = 8.0\ \mathrm{T}$",
        transform=ax1.transAxes,
        ha="left", va="top",
        fontsize=11.2, color="#141414",
    )
    ax1.text(
        0.848, 0.255,
        "SC4 超导态",
        transform=ax1.transAxes,
        ha="center", va="center",
        fontsize=10.6, color="#141414",
    )

    ax2.text(
        0.025, 0.085,
        r"$B_{\parallel} = 8.835\ \mathrm{T}$",
        transform=ax2.transAxes,
        ha="left", va="bottom",
        fontsize=11.2, color="#141414",
    )
    ax2.text(
        0.848, 0.255,
        "SC4 超导态",
        transform=ax2.transAxes,
        ha="center", va="center",
        fontsize=10.6, color="#141414",
    )

    # Shared Y label and bottom X label
    fig.text(
        0.068, 0.514,
        r"位移场 $D/\varepsilon_0\ (\mathrm{mV\ nm^{-1}})$",
        rotation=90,
        ha="center", va="center",
        fontsize=11.8, color="#141414",
    )
    ax2.set_xlabel(
        r"载流子浓度 $n\ (10^{12}\ \mathrm{cm^{-2}})$",
        fontsize=11.8,
        labelpad=9.0,
        color="#141414",
    )

    # Panel label (top-left, bold Nature style)
    fig.text(0.052, 0.935, "e", fontsize=19.0, fontweight="bold", ha="left", va="top", color="#000000")

    # Compact horizontal colorbar top-right aligned with heatmap right edge
    cax = fig.add_axes([left + width - 0.130, 0.878, 0.130, 0.036])
    cbar = fig.colorbar(im1, cax=cax, orientation="horizontal")
    cbar.outline.set_linewidth(0.85)
    cbar.outline.set_edgecolor("#1A1A1A")
    cax.set_xticks([])
    cax.set_yticks([])

    fig.text(
        left + width - 0.143, 0.896,
        r"电阻 $R_{xx}\ (\Omega)$",
        ha="right", va="center",
        fontsize=11.0, color="#141414",
    )
    fig.text(
        left + width - 0.130, 0.927,
        "7",
        ha="center", va="bottom",
        fontsize=11.0, color="#141414",
    )
    fig.text(
        left + width, 0.927,
        "170",
        ha="center", va="bottom",
        fontsize=11.0, color="#141414",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
