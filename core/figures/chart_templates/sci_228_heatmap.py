import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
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


def _build_colormap():
    """Return exact reference ARPES colormap, or env-override cmap when recoloring."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)

    stops = [
        (0.00, "#333399"),
        (0.08, "#2C4AB0"),
        (0.16, "#0C80E7"),
        (0.25, "#0BCF63"),
        (0.35, "#6DE279"),
        (0.45, "#CBF58D"),
        (0.54, "#EBE38C"),
        (0.62, "#B29368"),
        (0.70, "#8C5E52"),
        (0.79, "#A8857C"),
        (0.87, "#C1A9A2"),
        (0.94, "#DCCECA"),
        (1.00, "#F8F5F4"),
    ]
    return mcolors.LinearSegmentedColormap.from_list("arpes_dispersion", stops, N=512)


def _get_arrow_colors():
    """Return reference red/green arrow colors, or palette colors when recoloring."""
    pal_env = (
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if pal_env:
        pal = get_palette("auto")
        return pal[0], pal[1] if len(pal) > 1 else pal[0]
    return "#FF0000", "#00D600"


def _synthesize_dispersion_spectrum(nx=192, ny=168, seed=20250228):
    """Synthesize a high-fidelity 2D energy-momentum dispersion spectrum heatmap."""
    rng = np.random.default_rng(seed)
    kx = np.linspace(-0.350, -0.260, nx)
    en = np.linspace(-0.035, 0.030, ny)
    KX, EN = np.meshgrid(kx, en)

    # Rotate coordinates around the bright dispersion ridge center
    cx, cy = -0.3068, -0.0040
    theta = np.deg2rad(-35.5)
    cos_t, sin_t = np.cos(theta), np.sin(theta)
    dx = (KX - cx) / 0.090  # normalize to box width
    dy = (EN - cy) / 0.065  # normalize to box height
    # Scale dy by plot aspect ratio (height/width ~ 0.695/0.595 = 1.168) for isotropic tilt
    dy_iso = dy * 1.168
    u = dx * cos_t + dy_iso * sin_t   # along ridge
    v = -dx * sin_t + dy_iso * cos_t  # perpendicular to ridge

    # Slight asymmetry: narrower upper-left nose near (-0.313, 0.000), tapered lower-right tail
    width_v = 0.0165 + 0.0075 * np.clip(u + 0.055, 0.0, 0.13) / 0.13
    ridge_main = np.exp(-0.5 * (u / 0.062) ** 2 - 0.5 * (v / width_v) ** 2)

    # Fine multi-lobe structure along the ridge to match authentic ARPES peak texture
    lobes = (
        0.62 * np.exp(-((KX + 0.3116) / 0.0019) ** 2 - ((EN + 0.0008) / 0.0017) ** 2)
        + 0.94 * np.exp(-((KX + 0.3092) / 0.0022) ** 2 - ((EN + 0.0029) / 0.0017) ** 2)
        + 1.08 * np.exp(-((KX + 0.3065) / 0.0025) ** 2 - ((EN + 0.0052) / 0.0017) ** 2)
        + 0.95 * np.exp(-((KX + 0.3037) / 0.0024) ** 2 - ((EN + 0.0067) / 0.0015) ** 2)
        + 0.45 * np.exp(-((KX + 0.3008) / 0.0021) ** 2 - ((EN + 0.0073) / 0.0014) ** 2)
    )
    peak = 0.50 * ridge_main + 0.68 * lobes

    # Sharp cutoff near the upper Fermi-level side so the peak doesn't bleed far above E = 0
    fermi_cut = 1.0 / (1.0 + np.exp((EN - 0.0006) / 0.0010))
    peak *= (0.14 + 0.86 * fermi_cut)

    # Add realistic pixel-level mottled grain inside the bright core
    fine_noise = gaussian_filter(rng.normal(0.0, 1.0, (ny, nx)), sigma=0.70)
    fine_noise = (fine_noise - fine_noise.mean()) / (fine_noise.std() + 1e-9)
    raw_grain = rng.normal(0.0, 1.0, (ny, nx))
    peak_textured = peak * (1.0 + 0.17 * fine_noise + 0.09 * raw_grain)

    # Add a few tiny bright white-gray hotspots inside the ridge core
    hot_mask = (peak > 0.60).astype(float)
    hotspots = hot_mask * np.clip(rng.normal(0.0, 0.24, (ny, nx)), -0.18, 0.36)
    peak_textured += hotspots

    # Broad subtle diffuse background wedge in the lower-left quadrant (inelastic scattering tail)
    upper_edge = -0.004 + 0.54 * (KX + 0.308)
    mask_below = 1.0 / (1.0 + np.exp((EN - upper_edge) / 0.0048))
    mask_left = 1.0 / (1.0 + np.exp((KX + 0.301) / 0.0042))
    radial = np.exp(-0.5 * ((KX + 0.318) / 0.024) ** 2 - 0.5 * ((EN + 0.017) / 0.017) ** 2)
    corner_tail = np.exp(-0.5 * ((KX + 0.346) / 0.027) ** 2 - 0.5 * ((EN + 0.032) / 0.017) ** 2)
    diffuse = mask_below * mask_left * (0.034 * radial + 0.038 * corner_tail)

    # Tight blue-cyan halo around the main dispersion peak
    halo = 0.22 * np.exp(-0.5 * (u / 0.080) ** 2 - 0.5 * (v / 0.032) ** 2)
    halo *= (0.16 + 0.84 * fermi_cut)

    # Very subtle right-side smudge near (-0.296, -0.003)
    smudge = 0.045 * np.exp(-((KX + 0.2962) / 0.0028) ** 2 - ((EN + 0.0032) / 0.0024) ** 2)

    # Subtle speckled detector shot noise concentrated inside the diffuse lower-left region
    speckle_prob = np.clip(mask_below * mask_left * (0.09 + 0.26 * radial + 0.22 * corner_tail), 0.0, 0.70)
    speckle = (rng.random((ny, nx)) < speckle_prob) * rng.uniform(0.016, 0.068, (ny, nx))
    # Clean deep indigo floor noise across entire map
    bg_noise = np.clip(rng.normal(0.0, 0.0045, (ny, nx)), 0.0, 0.016)

    Z = peak_textured + halo + diffuse + smudge + speckle + bg_noise

    # Gentle normalization so core reaches ~0.95-1.00 (white/warm gray) while background stays ~0.00-0.02
    Z = np.clip(Z, 0.0, None)
    p_high = np.percentile(Z[Z > 0.35], 97.5) if np.any(Z > 0.35) else 1.0
    Z = np.clip(Z / (p_high * 1.01), 0.0, 1.0)
    # Slightly lift the mid-lower cyan/green skirt transition so the color bands match vividly
    Z_out = np.where(Z < 0.032, Z * 0.65, Z)
    return kx, en, np.clip(Z_out, 0.0, 1.0)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _build_colormap()
    red_arrow, green_arrow = _get_arrow_colors()
    kx, en, Z = _synthesize_dispersion_spectrum()

    # Reference dimensions: 626 x 645 (aspect ratio ~ 0.971)
    fig = plt.figure(figsize=(6.06, 5.95), facecolor="#FFFFFF")

    # Main dispersion plot axis matching reference proportions
    ax = fig.add_axes([0.295, 0.155, 0.585, 0.682])
    ax.imshow(
        Z,
        origin="lower",
        extent=[-0.350, -0.260, -0.035, 0.030],
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="nearest",
    )

    ax.set_xlim(-0.350, -0.260)
    ax.set_ylim(-0.035, 0.030)

    # Exact tick locations and proper typographic minus signs
    ax.set_xticks([-0.34, -0.32, -0.30, -0.28, -0.26])
    ax.set_xticklabels(["−0.34", "−0.32", "−0.30", "−0.28", "−0.26"], fontsize=13.5, color="#111111")
    ax.set_yticks([-0.02, 0.0, 0.02])
    ax.set_yticklabels(["−0.02", "0", "0.02"], fontsize=13.5, color="#111111")

    ax.tick_params(axis="both", which="major", direction="out", length=5.2, width=0.9, pad=6, color="#111111")
    ax.tick_params(axis="x", top=False)
    ax.tick_params(axis="y", right=False)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(0.9)
        spine.set_color("#1A1A1A")

    # Axis labels
    ax.set_xlabel(r"$k_x\ (\mathrm{\AA}^{-1})$", fontsize=14.5, color="#111111", labelpad=8)
    ax.set_ylabel(r"$E - E_{\mathrm{F}}\ (\mathrm{eV})$", fontsize=14.5, color="#111111", labelpad=7)

    # Reference top wavevector label positioned slightly right of the green arrow
    fig.text(0.642, 0.868, r"$k_x\ (\mathrm{\AA}^{-1})$", ha="center", va="bottom", fontsize=14.0, color="#111111")

    # Panel label 'c' at top-left aligned with top spine
    fig.text(0.060, 0.848, "c", ha="left", va="top", fontsize=18.5, fontweight="bold", color="#000000")

    # Red horizontal indicator arrow at E - E_F = 0
    ax.annotate(
        "",
        xy=(-0.3305, 0.0),
        xytext=(-0.350, 0.0),
        arrowprops=dict(
            arrowstyle="-|>",
            color=red_arrow,
            lw=1.45,
            mutation_scale=11.5,
            shrinkA=0.0,
            shrinkB=0.0,
        ),
        zorder=5,
    )

    # Green vertical indicator arrow at k_x = -0.3132
    ax.annotate(
        "",
        xy=(-0.3132, 0.0178),
        xytext=(-0.3132, 0.030),
        arrowprops=dict(
            arrowstyle="-|>",
            color=green_arrow,
            lw=1.45,
            mutation_scale=11.5,
            shrinkA=0.0,
            shrinkB=0.0,
        ),
        zorder=5,
    )

    # Standalone vertical colorbar in lower-left margin with Chinese Min/Max labels
    cax = fig.add_axes([0.106, 0.132, 0.048, 0.104])
    grad = np.linspace(0.0, 1.0, 256).reshape(-1, 1)
    cax.imshow(
        grad,
        origin="lower",
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        extent=[0.0, 1.0, 0.0, 1.0],
        interpolation="bilinear",
    )
    cax.set_xticks([])
    cax.set_yticks([])
    for spine in cax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(0.85)
        spine.set_color("#231F20")

    # Max/Min labels centered cleanly above and below colorbar with ample clearance from −0.02
    fig.text(0.130, 0.246, "最大值", ha="center", va="bottom", fontsize=10.8, color="#111111")
    fig.text(0.130, 0.120, "最小值", ha="center", va="top", fontsize=10.8, color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
