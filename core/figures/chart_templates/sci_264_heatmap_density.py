"""1:1 Replication of d00264 (Nat Nanotechnol | Micromagnetic simulation & profile curves)."""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_field_cmap() -> LinearSegmentedColormap:
    """Custom dark-purple -> blue -> cyan -> green -> yellow -> orange -> dark-crimson colormap."""
    stops = [
        (0.00, "#210E2A"),
        (0.11, "#2D174C"),
        (0.22, "#323B8C"),
        (0.32, "#246EC0"),
        (0.41, "#16A0A8"),
        (0.49, "#24BB6B"),
        (0.57, "#90CF18"),
        (0.66, "#E3A71C"),
        (0.76, "#CA4B14"),
        (0.87, "#8C1A08"),
        (0.95, "#681006"),
        (1.00, "#4F0A05"),
    ]
    return LinearSegmentedColormap.from_list("micromag_field", stops, N=512)


def _generate_micromag_image(
    cmap,
    width_px: int = 960,
    height_px: int = 320,
    mode: str = "f",
    seed: int = 42,
) -> np.ndarray:
    """Generate RGBA image for a 1.152 x 0.384 um micromagnetic array (16 x 32 dots)."""
    rng = np.random.default_rng(seed)

    lx = 1.152
    ly = 0.384
    pitch = 0.024
    x_arr0 = 0.192  # 8 * 0.024
    x_arr1 = 0.960  # 40 * 0.024
    x_mid = 0.576
    y_mid = 0.192

    xs = np.linspace(0.0, lx, width_px, endpoint=False) + (lx / (2 * width_px))
    ys = np.linspace(0.0, ly, height_px, endpoint=False) + (ly / (2 * height_px))
    X, Y = np.meshgrid(xs, ys)

    dx = np.abs(X - x_mid)
    dy = np.abs(Y - y_mid)

    # Distance outside the 32x16 array into the left/right mesas
    d_out = np.maximum(0.0, dx - (x_arr1 - x_mid))

    if mode == "f":
        # I_dc / I_th = 1.1: wide flat-top crimson/maroon core across most of the array
        core_x = 0.50 + 0.44 * np.exp(-((dx / 0.328) ** 4.2))
        mesa_decay = np.exp(-((d_out / 0.086) ** 1.38))
        env = np.where(d_out <= 0.0, core_x, 0.50 * mesa_decay)
        # Gentle vertical modulation: slightly darker in mid-height, slightly warmer near edges
        y_mod = 1.0 - 0.035 * np.exp(-((dy / 0.125) ** 2))
        y_mod = y_mod * (1.0 - 0.015 * (dy / (ly / 2.0)) ** 4)
        # Delicate smooth micromagnetic texture (no harsh blotches)
        n_coarse = gaussian_filter(rng.standard_normal((height_px, width_px)), sigma=(16, 20))
        n_coarse /= np.std(n_coarse) + 1e-9
        n_fine = gaussian_filter(rng.standard_normal((height_px, width_px)), sigma=(6.0, 8.0))
        n_fine /= np.std(n_fine) + 1e-9
        wave = (
            0.012 * np.cos(2.0 * np.pi * (X - x_mid) / 0.064 + 0.25 * np.sin(2.0 * np.pi * Y / 0.192))
            + 0.009 * np.cos(2.0 * np.pi * (Y - y_mid) / 0.096)
        )
        in_arr = np.exp(-((d_out / 0.016) ** 2))
        field = env * y_mod + in_arr * (0.016 * n_coarse + 0.009 * n_fine + wave)
        # Subtle bright yellow-green rim along the outermost 2 columns
        rim = np.exp(-(((dx - 0.365) / 0.026) ** 2))
        field -= 0.025 * rim
    else:
        # I_dc / I_th = 1.25: noticeably narrower crimson/maroon core, clean smooth gradient
        core_x = 0.44 + 0.49 * np.exp(-((dx / 0.262) ** 3.1))
        mesa_decay = np.exp(-((d_out / 0.090) ** 1.38))
        env = np.where(d_out <= 0.0, core_x, 0.44 * mesa_decay)
        y_mod = 1.0 - 0.028 * np.exp(-((dy / 0.115) ** 2))
        y_mod = y_mod * (1.0 - 0.018 * (dy / (ly / 2.0)) ** 4)
        n_coarse = gaussian_filter(rng.standard_normal((height_px, width_px)), sigma=(15, 18))
        n_coarse /= np.std(n_coarse) + 1e-9
        n_fine = gaussian_filter(rng.standard_normal((height_px, width_px)), sigma=(5.5, 7.5))
        n_fine /= np.std(n_fine) + 1e-9
        wave = (
            0.016 * np.cos(2.0 * np.pi * (X - x_mid) / 0.064 + 0.35 * np.cos(2.0 * np.pi * Y / 0.18))
            + 0.011 * np.sin(2.0 * np.pi * (Y - y_mid) / 0.092)
        )
        in_arr = np.exp(-((d_out / 0.016) ** 2))
        field = env * y_mod + in_arr * (0.020 * n_coarse + 0.011 * n_fine + wave)

    # Subtle interstitial modulation between dots for authentic antidot array appearance
    xc_all = x_arr0 + (np.arange(32) + 0.5) * pitch
    yc_all = (np.arange(16) + 0.5) * pitch
    inside_box = (X >= x_arr0) & (X <= x_arr1)
    ux = ((X - x_arr0) / pitch) - np.floor((X - x_arr0) / pitch) - 0.5
    uy = (Y / pitch) - np.floor(Y / pitch) - 0.5
    r_local = np.sqrt(ux**2 + uy**2)
    interst = np.where(inside_box, 0.024 * np.exp(-(((r_local - 0.52) / 0.16) ** 2)), 0.0)
    field = field + interst * (0.35 + 0.65 * np.clip(field, 0.0, 1.0))

    # Keep far mesa rich dark purple and core rich burnt crimson (avoid muddy black)
    field = np.clip(field, 0.020, 0.965)

    # Apply colormap
    rgba = cmap(field).copy()

    # Render crisp anti-aliased 16 x 32 nanodot array mask
    dot_radius = 0.0058
    aa_width = lx / width_px * 0.95
    ix = np.clip(np.round((X - x_arr0) / pitch - 0.5).astype(int), 0, 31)
    iy = np.clip(np.round(Y / pitch - 0.5).astype(int), 0, 15)
    dist_dot = np.sqrt((X - xc_all[ix]) ** 2 + (Y - yc_all[iy]) ** 2)
    dot_alpha = np.clip((dot_radius + aa_width * 0.5 - dist_dot) / aa_width, 0.0, 1.0)

    dot_rgb = np.array([0.075, 0.045, 0.095])
    halo_alpha = 0.18 * np.exp(-(((dist_dot - dot_radius - 0.0010) / 0.0014) ** 2)) * (1.0 - dot_alpha)
    rgba[:, :, :3] = rgba[:, :, :3] * (1.0 - halo_alpha[:, :, None]) + dot_rgb * halo_alpha[:, :, None]
    rgba[:, :, :3] = rgba[:, :, :3] * (1.0 - dot_alpha[:, :, None]) + dot_rgb * dot_alpha[:, :, None]
    rgba[:, :, 3] = 1.0
    return rgba


def _generate_profile_data(seed: int = 123):
    """Synthesize normalized intensity profile data and smooth fits for panel h."""
    rng = np.random.default_rng(seed)

    y_smooth = np.linspace(0.115, 1.365, 300)
    y_pts = np.linspace(0.125, 1.355, 52)

    # Smooth model curves tuned to match the reference shapes precisely
    def f_110(y):
        return np.exp(-((np.abs(y - 0.775) / 0.535) ** 3.05))

    def f_140(y):
        return np.exp(-((np.abs(y - 0.752) / 0.440) ** 2.30))

    def f_172(y):
        return np.exp(-((np.abs(y - 0.745) / 0.372) ** 2.15))

    # Build experimental-like scatter points with slight realistic local fluctuations
    p_110 = f_110(y_pts) + rng.normal(0.0, 0.022, size=y_pts.size)
    # Add mild realistic dips/shoulders seen in the reference (e.g., dip near y=0.98, shoulder near y=1.08)
    p_110 += 0.055 * np.exp(-(((y_pts - 0.14) / 0.06) ** 2))
    p_110 += 0.048 * np.exp(-(((y_pts - 0.40) / 0.09) ** 2))
    p_110 -= 0.075 * np.exp(-(((y_pts - 0.96) / 0.055) ** 2))
    p_110 += 0.065 * np.exp(-(((y_pts - 1.10) / 0.055) ** 2))
    p_110 += 0.060 * np.exp(-(((y_pts - 1.34) / 0.06) ** 2))

    p_140 = f_140(y_pts) + rng.normal(0.0, 0.022, size=y_pts.size)
    p_140 += 0.048 * np.exp(-(((y_pts - 0.14) / 0.06) ** 2))
    p_140 += 0.062 * np.exp(-(((y_pts - 0.50) / 0.065) ** 2))
    p_140 -= 0.042 * np.exp(-(((y_pts - 0.92) / 0.06) ** 2))
    p_140 += 0.042 * np.exp(-(((y_pts - 1.34) / 0.06) ** 2))

    p_172 = f_172(y_pts) + rng.normal(0.0, 0.022, size=y_pts.size)
    p_172 += 0.045 * np.exp(-(((y_pts - 0.14) / 0.06) ** 2))
    p_172 -= 0.052 * np.exp(-(((y_pts - 0.65) / 0.045) ** 2))
    p_172 -= 0.042 * np.exp(-(((y_pts - 1.07) / 0.045) ** 2))
    p_172 += 0.048 * np.exp(-(((y_pts - 1.34) / 0.06) ** 2))

    # Normalize each dataset so peak equals 1.00 cleanly
    c_110 = f_110(y_smooth)
    c_140 = f_140(y_smooth)
    c_172 = f_172(y_smooth)

    p_110 = np.clip(p_110, 0.04, 1.00)
    p_140 = np.clip(p_140, 0.04, 1.00)
    p_172 = np.clip(p_172, 0.04, 1.00)

    # Slight horizontal jitter so overlapping points stay organic
    y_110 = y_pts + rng.normal(0.0, 0.004, size=y_pts.size)
    y_140 = y_pts + rng.normal(0.0, 0.004, size=y_pts.size)
    y_172 = y_pts + rng.normal(0.0, 0.004, size=y_pts.size)

    return y_smooth, (c_110, c_140, c_172), (y_110, p_110), (y_140, p_140), (y_172, p_172)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00264.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Theme / recolor hook support
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_palette = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
    else:
        cmap = _build_field_cmap()

    if env_palette or env_custom:
        pal = get_palette("auto")
        curve_colors = [pal[0], pal[1], pal[2]]
    else:
        curve_colors = ["#080808", "#F01414", "#1122F2"]

    # Match reference aspect ratio 873 x 1388 (ar = 0.6290)
    fig = plt.figure(figsize=(5.032, 8.000), facecolor="#FFFFFF")

    # Invisible full-bleed anchor so bbox_inches="tight" preserves the exact 0.629 aspect ratio
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    bg_ax.set_xticks([])
    bg_ax.set_yticks([])
    bg_ax.patch.set_alpha(0.0)
    bg_ax.text(0.005, 0.995, " ", fontsize=1, alpha=0.0)
    bg_ax.text(0.995, 0.005, " ", fontsize=1, alpha=0.0)

    # Exact layout coordinates mapped from the 873 x 1388 reference
    ax_f = fig.add_axes([0.130, 0.738, 0.801, 0.170])
    ax_g = fig.add_axes([0.130, 0.520, 0.801, 0.170])
    ax_h = fig.add_axes([0.171, 0.102, 0.705, 0.358])

    # Top centered title above panel f
    fig.text(
        0.530,
        0.955,
        "微磁仿真",
        ha="center",
        va="center",
        fontsize=12.5,
        color="#111111",
    )
    fig.text(
        0.530,
        0.925,
        r"$N = 512\ (16 \times 32)$",
        ha="center",
        va="center",
        fontsize=12.0,
        color="#111111",
    )

    # Panel letters (bold lowercase, generous breathing room left of arrow tips)
    fig.text(0.068, 0.922, "f", fontsize=15.5, fontweight="bold", ha="center", va="center", color="#000000")
    fig.text(0.068, 0.692, "g", fontsize=15.5, fontweight="bold", ha="center", va="center", color="#000000")
    fig.text(0.075, 0.464, "h", fontsize=15.5, fontweight="bold", ha="center", va="center", color="#000000")

    text_stroke = [pe.withStroke(linewidth=2.0, foreground=(0.0, 0.0, 0.0, 0.55))]

    # Panels f and g: micromagnetic field heatmaps
    for ax, mode, label_str, seed, show_mesa in [
        (ax_f, "f", r"$I_{\mathrm{dc}}/I_{\mathrm{th}} = 1.1$", 42, True),
        (ax_g, "g", r"$I_{\mathrm{dc}}/I_{\mathrm{th}} = 1.25$", 77, False),
    ]:
        rgba = _generate_micromag_image(cmap, width_px=960, height_px=320, mode=mode, seed=seed)
        ax.imshow(rgba, origin="lower", extent=[0.0, 1.152, 0.0, 0.384], aspect="auto", interpolation="bilinear")
        ax.set_xlim(0.0, 1.152)
        ax.set_ylim(0.0, 0.384)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)

        ax.text(
            0.576,
            0.308,
            label_str,
            ha="center",
            va="center",
            fontsize=11.0,
            color="#FFFFFF",
            path_effects=text_stroke,
        )
        if show_mesa:
            ax.text(0.094, 0.192, "台面", ha="center", va="center", fontsize=10.5, color="#FFFFFF")
            ax.text(1.058, 0.192, "台面", ha="center", va="center", fontsize=10.5, color="#FFFFFF")

    # Double-headed dimension arrows using solid triangular arrowheads
    arrow_kw = dict(
        arrowstyle="<|-|>,head_length=0.52,head_width=0.22",
        color="#000000",
        lw=1.35,
        mutation_scale=11,
        shrinkA=0,
        shrinkB=0,
    )

    # Vertical arrow left of panel f
    fig.add_artist(
        matplotlib.patches.FancyArrowPatch(
            (0.111, 0.738),
            (0.111, 0.908),
            transform=fig.transFigure,
            **arrow_kw,
        )
    )
    fig.text(0.078, 0.823, r"$0.384\ \mu\mathrm{m}$", rotation=90, ha="center", va="center", fontsize=11.5, color="#000000")

    # Vertical arrow left of panel g
    fig.add_artist(
        matplotlib.patches.FancyArrowPatch(
            (0.111, 0.520),
            (0.111, 0.690),
            transform=fig.transFigure,
            **arrow_kw,
        )
    )
    fig.text(0.078, 0.605, r"$0.384\ \mu\mathrm{m}$", rotation=90, ha="center", va="center", fontsize=11.5, color="#000000")

    # Horizontal arrow below panel g
    fig.add_artist(
        matplotlib.patches.FancyArrowPatch(
            (0.130, 0.506),
            (0.931, 0.506),
            transform=fig.transFigure,
            **arrow_kw,
        )
    )
    fig.text(0.530, 0.483, r"$1.152\ \mu\mathrm{m}$", ha="center", va="center", fontsize=11.5, color="#000000")

    # Panel h: normalized intensity profile curves + scatter data
    y_smooth, (c_110, c_140, c_172), (y_110, p_110), (y_140, p_140), (y_172, p_172) = _generate_profile_data(seed=123)

    datasets = [
        (y_110, p_110, c_110, curve_colors[0], "1.1", 3),
        (y_140, p_140, c_140, curve_colors[1], "1.4", 4),
        (y_172, p_172, c_172, curve_colors[2], "1.72", 5),
    ]

    for y_p, p_val, c_val, col, _, zord in datasets:
        ax_h.plot(y_smooth, c_val, color=col, lw=2.3, zorder=zord, solid_capstyle="round")
        ax_h.scatter(y_p, p_val, s=36, color=col, edgecolors="none", zorder=zord + 1)

    ax_h.set_xlim(0.09, 1.365)
    ax_h.set_ylim(0.0, 1.038)
    ax_h.set_xticks([0.1, 0.4, 0.7, 1.0, 1.3])
    ax_h.set_xticklabels(["0.1", "0.4", "0.7", "1", "1.3"], fontsize=10.5, color="#111111")
    ax_h.set_yticks([])
    ax_h.tick_params(axis="x", which="major", direction="in", length=4.5, width=0.95, pad=6, top=False)
    for sp in ax_h.spines.values():
        sp.set_visible(True)
        sp.set_color("#111111")
        sp.set_linewidth(0.95)

    ax_h.set_xlabel(r"$y$ 距离 ($\mu\mathrm{m}$)", fontsize=11.8, labelpad=7, color="#111111")
    ax_h.set_ylabel("归一化散射计数", fontsize=11.8, labelpad=9, color="#111111")

    # Clean frameless colored-text legend inside bottom center of panel h
    ax_h.text(0.50, 0.33, r"$I_{\mathrm{dc}}/I_{\mathrm{th}}$", transform=ax_h.transAxes, ha="center", va="center", fontsize=11.6, color="#111111")
    leg_entries = [
        (0.245, curve_colors[0], "1.1"),
        (0.170, curve_colors[1], "1.4"),
        (0.095, curve_colors[2], "1.72"),
    ]
    for y_pos, col, txt in leg_entries:
        ax_h.scatter([0.460], [y_pos], s=38, color=col, edgecolors="none", transform=ax_h.transAxes, zorder=10)
        ax_h.text(0.496, y_pos, txt, transform=ax_h.transAxes, ha="left", va="center", fontsize=11.5, color=col)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
