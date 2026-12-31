# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, Rectangle
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates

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


def _build_colormap():
    """Return exact reference diverging colormap, respecting env recolor overrides."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if env_cmap:
        return plt.get_cmap(env_cmap)
    if env_pal or env_custom:
        pal = get_palette("auto")
        c_low = pal[0]
        c_high = pal[1] if len(pal) > 1 else "#D95F02"
        if c_low.lower() == c_high.lower():
            c_high = "#D95F02"
        return LinearSegmentedColormap.from_list(
            "domain_recolor",
            [c_low, "#F8F8F8", c_high],
            N=512,
        )
    return LinearSegmentedColormap.from_list(
        "phase_diff_ref",
        [
            (0.00, "#3D509D"),
            (0.14, "#455AA2"),
            (0.28, "#6271AE"),
            (0.41, "#A8ACCD"),
            (0.47, "#DCD7E2"),
            (0.50, "#FBF9FA"),
            (0.53, "#EED1D3"),
            (0.59, "#DA858C"),
            (0.72, "#E1565C"),
            (0.86, "#E3353F"),
            (1.00, "#C91628"),
        ],
        N=512,
    )


def _generate_domain_field(n=640, seed=42):
    """Generate a realistic labyrinthine circular phase-difference map (mrad)."""
    rng = np.random.default_rng(seed)

    # Spectral bandpass field matching organic variable-width domain morphology
    kx = np.fft.fftfreq(n, d=2.0 / n) * 2.0 * np.pi
    ky = np.fft.fftfreq(n, d=2.0 / n) * 2.0 * np.pi
    KX, KY = np.meshgrid(kx, ky)
    K = np.sqrt(KX ** 2 + KY ** 2)

    # Primary labyrinthine band tuned to match original domain density (~9-11 across diameter)
    k0 = 2.0 * np.pi / 0.275
    spec_main = np.exp(-0.5 * ((K - k0) / (0.36 * k0)) ** 2)
    spec_sub = 0.20 * np.exp(-0.5 * ((K - 0.56 * k0) / (0.30 * k0)) ** 2)
    spec_fine = 0.34 * np.exp(-0.5 * ((K - 1.48 * k0) / (0.40 * k0)) ** 2)
    envelope = spec_main + spec_sub + spec_fine
    envelope[0, 0] = 0.0

    white = rng.standard_normal((n, n))
    raw = np.fft.ifft2(np.fft.fft2(white) * envelope).real

    # Smooth gentle coordinate warping so domains stay rounded and organic (no sharp hooks)
    wx = gaussian_filter(rng.standard_normal((n, n)), sigma=n * 0.068, mode="wrap")
    wy = gaussian_filter(rng.standard_normal((n, n)), sigma=n * 0.068, mode="wrap")
    wx = wx / (np.std(wx) + 1e-12) * (n * 0.011)
    wy = wy / (np.std(wy) + 1e-12) * (n * 0.011)

    yy, xx = np.meshgrid(np.arange(n, dtype=float), np.arange(n, dtype=float), indexing="ij")
    warped = map_coordinates(raw, [yy + wy, xx + wx], order=3, mode="wrap")

    # Gentle regional bias so red dominates slightly (~54/46) with natural blue clusters
    regional = gaussian_filter(rng.standard_normal((n, n)), sigma=n * 0.14, mode="reflect")
    regional = regional / (np.std(regional) + 1e-12)

    warped = (warped - np.mean(warped)) / (np.std(warped) + 1e-12)
    field = warped + 0.24 * regional + 0.11

    # Smoothing for rounded serpentine lobes and islands matching reference morphology
    field = gaussian_filter(field, sigma=2.1, mode="reflect")
    field = field / (np.std(field) + 1e-12) + 0.11

    # Approximate signed-distance scaling near zero for uniform-width crisp white domain walls
    gy, gx = np.gradient(field)
    gmag = np.sqrt(gx ** 2 + gy ** 2)
    gscale = float(np.percentile(gmag, 60)) + 1e-12
    sd_like = field / (np.maximum(gmag / gscale, 0.38))

    core = np.tanh(4.6 * sd_like)

    # Multi-scale intra-domain mottling resembling scanning-probe phase contrast
    mottle_med = gaussian_filter(rng.standard_normal((n, n)), sigma=7.0, mode="reflect")
    mottle_med /= np.std(mottle_med) + 1e-12
    mottle_fine = gaussian_filter(rng.standard_normal((n, n)), sigma=2.0, mode="reflect")
    mottle_fine /= np.std(mottle_fine) + 1e-12
    mottle = 0.085 * mottle_med + 0.055 * mottle_fine

    amp_pos = 69.5
    amp_neg = 65.0
    amp = np.where(core >= 0.0, amp_pos, amp_neg)
    phase = core * amp * (1.0 + mottle)

    phase = np.clip(phase, -79.5, 79.5)
    return phase


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Reference aspect ratio: 970 x 766 -> AR = 1.2663
    fig_w, fig_h = 9.70, 7.66
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Invisible full-figure anchor frame to lock exact aspect ratio under bbox_inches="tight"
    anchor = Rectangle(
        (0.0, 0.0), 1.0, 1.0,
        transform=fig.transFigure,
        facecolor="none",
        edgecolor="#FFFFFF",
        linewidth=0.2,
        zorder=-10,
    )
    fig.add_artist(anchor)

    # Main circular map axes positioned to match reference geometry exactly
    circ_h = 0.906
    circ_w = circ_h * (fig_h / fig_w)
    circ_left = 0.118
    circ_bottom = 0.055
    ax = fig.add_axes([circ_left, circ_bottom, circ_w, circ_h])
    ax.set_aspect("equal")
    ax.set_xlim(-1.01, 1.01)
    ax.set_ylim(-1.01, 1.01)
    ax.axis("off")

    phase = _generate_domain_field(n=720, seed=17)
    cmap = _build_colormap()

    # Slight soft outer vignette only on outermost 1% of disk radius to stay crisp
    im = ax.imshow(
        phase,
        extent=(-1.0, 1.0, -1.0, 1.0),
        origin="lower",
        cmap=cmap,
        vmin=-80.0,
        vmax=80.0,
        interpolation="bilinear",
    )

    clip_circle = Circle((0.0, 0.0), 1.0, transform=ax.transData)
    im.set_clip_path(clip_circle)

    # Colorbar positioned strictly to the right of the circular disk
    cb_left = 0.840
    cb_bottom = 0.220
    cb_width = 0.018
    cb_height = 0.560
    cax = fig.add_axes([cb_left, cb_bottom, cb_width, cb_height])
    cbar = fig.colorbar(im, cax=cax, orientation="vertical")
    cbar.set_ticks([-80, 0, 80])
    cbar.set_ticklabels(["−80", "0", "80"])
    cbar.ax.tick_params(
        which="major",
        direction="out",
        length=5.0,
        width=0.95,
        pad=5.5,
        labelsize=18.5,
        colors="#1A1A1A",
    )
    cbar.outline.set_edgecolor("#222222")
    cbar.outline.set_linewidth(1.0)
    cbar.set_label(
        r"相位差 $\phi_{\mathrm{L}} - \phi_{\mathrm{R}}$ (mrad)",
        fontsize=19.5,
        color="#1A1A1A",
        rotation=270,
        labelpad=18.0,
    )

    # Scale bar at bottom right (500 nm)
    sb_left = 0.708
    sb_width = 0.108
    sb_bottom = 0.114
    sb_height = 0.0125
    sb_rect = Rectangle(
        (sb_left, sb_bottom),
        sb_width,
        sb_height,
        transform=fig.transFigure,
        facecolor="#1C1C1C",
        edgecolor="none",
        zorder=5,
    )
    fig.add_artist(sb_rect)
    fig.text(
        sb_left + sb_width * 0.5,
        0.090,
        "500 nm",
        ha="center",
        va="top",
        fontsize=19.0,
        color="#1C1C1C",
        fontweight="normal",
    )

    # Panel label 'a' at top left
    fig.text(
        0.042,
        0.946,
        "a",
        ha="left",
        va="top",
        fontsize=28.0,
        fontweight="bold",
        color="#111111",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
