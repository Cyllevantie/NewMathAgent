import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_default_cmaps():
    # Exact diverging wavefield colormap (navy -> blue -> light blue -> white -> light red -> red -> dark crimson)
    div_colors = [
        (0.00, "#000048"),
        (0.14, "#0000D6"),
        (0.26, "#0018FF"),
        (0.41, "#B8C4F5"),
        (0.50, "#FFFFFF"),
        (0.59, "#F9D0C8"),
        (0.74, "#F50000"),
        (0.86, "#C40000"),
        (1.00, "#6E0000"),
    ]
    cmap_field = LinearSegmentedColormap.from_list("wave_div_orig", div_colors, N=512)

    # Exact Inferno/Magma-like FFT intensity colormap matching sampled palette
    fft_colors = [
        (0.00, "#000004"),
        (0.14, "#160D32"),
        (0.30, "#411867"),
        (0.48, "#7D235C"),
        (0.62, "#AD2D47"),
        (0.78, "#EA8531"),
        (0.91, "#FBBF2D"),
        (1.00, "#FFFFB2"),
    ]
    cmap_fft = LinearSegmentedColormap.from_list("fft_inferno_orig", fft_colors, N=512)
    return cmap_field, cmap_fft


def _generate_wavefield(nx=800, ny=400):
    x = np.linspace(-15.0, 15.0, nx)
    y = np.linspace(-7.6, 7.6, ny)
    xx, yy = np.meshgrid(x, y)

    r_iso = np.sqrt(xx**2 + yy**2 + 0.08)

    # 1. Razor-thin elongated central crimson excitation slit (y ≈ 0, |x| < 1.9)
    slit_red = 1.15 * np.exp(-((xx / 1.85) ** 6)) * np.exp(-((yy / 0.16) ** 2))

    # 2. Tight dark-blue / royal-blue horizontal bands immediately above & below the red slit
    slit_blue = -0.82 * np.exp(-((np.abs(xx) / 2.25) ** 2.6)) * (
        np.exp(-(((yy - 0.31) / 0.16) ** 2)) + np.exp(-(((yy + 0.31) / 0.16) ** 2))
    )

    # 3. Sleek horizontal hyperbolic waveguide lobes propagating along ±x (predominantly flat along y=0)
    # Envelope is tightly confined vertically near y=0, widening only slightly as |x| grows
    y_sigma = 0.36 + 0.042 * np.abs(xx)
    env_lat_y = np.exp(-((yy / y_sigma) ** 2))
    env_lat_x = np.exp(-((np.abs(xx) - 1.2) / 5.4) ** 2) * (1.0 - np.exp(-((np.abs(xx) / 1.75) ** 3)))
    phase_lat = 1.48 * np.abs(xx) + 0.22 * (yy**2) / (0.65 + 0.35 * np.abs(xx)) - 0.35
    wave_lat = -0.58 * np.cos(phase_lat) * env_lat_y * env_lat_x

    # 4. Very delicate pale vertical periwinkle halo above and below the slit
    halo_v = -0.14 * np.exp(-((xx / 2.55) ** 2)) * np.exp(-(((np.abs(yy) - 1.35) / 1.95) ** 2))
    halo_v2 = -0.055 * np.exp(-((xx / 3.8) ** 2)) * np.exp(-((yy / 4.2) ** 2))

    # 5. Subtle faint crescent side-waves flanking the central axis (low amplitude ~0.04..0.09)
    ang = np.arctan2(np.abs(yy), np.abs(xx) + 0.15)
    crescent_env = np.exp(-((ang - 0.18) / 0.20) ** 2) * np.exp(-((r_iso - 5.2) / 4.6) ** 2)
    crescent = 0.085 * np.cos(1.38 * r_iso - 0.9) * crescent_env * (np.abs(xx) > 2.4)

    # 6. Whisper-faint outer circular pink/blue radiation ring around r ≈ 4.6
    ring_env = np.exp(-((r_iso - 4.7) / 1.05) ** 2)
    outer_ring = 0.042 * np.cos(1.22 * r_iso - 0.4) * ring_env

    # Additional extremely faint inner ring arc near r ≈ 2.6
    inner_ring = 0.032 * np.exp(-((r_iso - 2.65) / 0.65) ** 2) * (np.abs(yy) > 0.7)

    field = slit_red + slit_blue + wave_lat + halo_v + halo_v2 + crescent + outer_ring + inner_ring

    # Preserve crisp delicate white background with linear-like scaling and high-contrast crimson core
    field = np.clip(field / 1.02, -1.0, 1.0)

    # Two tiny crisp white singularity pinpoint nodes inside the central red slit
    dots = ((xx + 0.36) ** 2 + (yy / 0.65) ** 2 < 0.009) | ((xx - 0.36) ** 2 + (yy / 0.65) ** 2 < 0.009)
    field = np.where(dots, 0.0, field)

    # Clean pure white outer margins
    fade = np.exp(-np.maximum(0.0, (np.abs(xx) - 12.2) / 2.6) ** 2) * np.exp(
        -np.maximum(0.0, (np.abs(yy) - 5.8) / 1.6) ** 2
    )
    field = field * fade
    return x, y, field


def _generate_fft_left(nkx=240, nky=420):
    kx = np.linspace(-1.0, 1.0, nkx)
    ky = np.linspace(-2.0, 2.0, nky)
    kxx, kyy = np.meshgrid(kx, ky)

    # Open hyperbolic dispersion branch matching original waist & asymptote slope
    k_curve = np.sqrt(0.24**2 + (0.372 * kyy) ** 2)
    dist = np.abs(np.abs(kxx) - k_curve)

    # Slightly thicker fiery orange-yellow arms peaked around |ky| = 0.60..1.18
    width = 0.105 + 0.036 * np.abs(kyy)
    ridge = np.exp(-((dist / width) ** 2))
    broad_halo = 0.42 * np.exp(-((dist / (width * 2.4)) ** 2))

    # Dark horizontal pinch at ky = 0; vibrant shoulders extending smoothly toward top/bottom edges
    env_ky = (1.0 - 0.88 * np.exp(-((kyy / 0.29) ** 2))) * (
        0.28 + 0.85 * np.exp(-(((np.abs(kyy) - 0.88) / 0.68) ** 2))
    )
    # Soft purple inner glow between the hyperbolic arms
    inner_haze = (
        0.26
        * np.exp(-((np.abs(kxx) / 0.32) ** 2))
        * np.exp(-(((np.abs(kyy) - 0.58) / 0.68) ** 2))
        * (1.0 - 0.78 * np.exp(-((kyy / 0.18) ** 2)))
    )

    spec = (ridge * 1.12 + broad_halo) * env_ky + inner_haze
    spec *= 1.0 - 0.52 * np.exp(-((kyy / 0.085) ** 2))
    spec = np.clip(spec / np.max(spec), 0.0, 1.0) ** 0.88

    ky_line_pos = np.linspace(0.08, 2.0, 160)
    kx_line_pos = np.sqrt(0.24**2 + (0.372 * ky_line_pos) ** 2)
    return kx, ky, spec, kx_line_pos, ky_line_pos


def _generate_fft_right(nkx=240, nky=420):
    kx = np.linspace(-1.0, 1.0, nkx)
    ky = np.linspace(-2.0, 2.0, nky)
    kxx, kyy = np.meshgrid(kx, ky)

    # Nearly vertical canalized dispersion lines with subtle waist bend near |ky| = 0
    k_curve = 0.288 - 0.018 * (np.abs(kyy) / 2.0) ** 1.2 + 0.030 * np.exp(-(((np.abs(kyy) - 0.22) / 0.22) ** 2))
    dist = np.abs(np.abs(kxx) - k_curve)

    # Wide glowing warm orange-magenta vertical band filling the interior between the two cyan curves
    width = 0.16 + 0.06 * (np.abs(kyy) / 2.0)
    ridge = np.exp(-((dist / width) ** 2))
    # Fill the region |kx| < 0.34 for |ky| > 0.45 with rich orange-red/purple energy (exact 1:1 match!)
    interior_band = (
        0.72
        * np.exp(-((np.abs(kxx) / 0.42) ** 2.4))
        * (0.58 + 0.42 * np.exp(-(((np.abs(kyy) - 1.35) / 0.95) ** 2)))
    )
    outer_halo = 0.28 * np.exp(-((np.abs(kxx) / 0.68) ** 2))

    # Crisp dark elliptical cavity right around (0, 0)
    cavity = 1.0 - 0.99 * np.exp(-((kxx / 0.33) ** 2 + (kyy / 0.38) ** 2) ** 1.55)
    # Warm glow persists vibrantly all the way to the top/bottom edges
    env_ky = 0.68 + 0.36 * np.exp(-(((np.abs(kyy) - 1.15) / 0.72) ** 2))

    # Bright golden-yellow caustic hotspots clinging to the cyan dashed lines
    hotspot = 0.46 * np.exp(-((dist / 0.075) ** 2)) * np.exp(-(((np.abs(kyy) - 0.96) / 0.56) ** 2))

    spec = (ridge * 0.92 + interior_band + outer_halo) * cavity * env_ky + hotspot * cavity
    spec = np.clip(spec / np.max(spec), 0.0, 1.0) ** 0.82

    ky_line_pos = np.linspace(0.08, 2.0, 160)
    kx_line_pos = 0.288 - 0.018 * (ky_line_pos / 2.0) ** 1.2 + 0.030 * np.exp(-(((ky_line_pos - 0.22) / 0.22) ** 2))
    return kx, ky, spec, kx_line_pos, ky_line_pos


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    cmap_field_default, cmap_fft_default = _build_default_cmaps()

    if cmap_env:
        cmap_fft = plt.get_cmap(cmap_env)
        cmap_field = plt.get_cmap(cmap_env)
    else:
        cmap_fft = cmap_fft_default
        cmap_field = cmap_field_default

    if pal_env or custom_env:
        pal = get_palette("auto")
        dash_color = pal[0]
    else:
        dash_color = "#25A2DB"

    # Match exact original aspect ratio 804 x 441 (ar = 1.823)
    fig = plt.figure(figsize=(8.04, 4.41), facecolor="#FFFFFF")

    # Invisible full-bleed canvas anchor so bbox_inches="tight" preserves exact 1.823 aspect ratio
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-1)
    bg_ax.set_xlim(0, 1)
    bg_ax.set_ylim(0, 1)
    bg_ax.axis("off")

    # Exact measured normalized coordinates (origin at bottom-left)
    panel_y0 = 0.352
    panel_h = 0.480

    # Three panels: left FFT, center real-space wavefield, right FFT
    ax_left = fig.add_axes([0.101, panel_y0, 0.132, panel_h])
    ax_mid = fig.add_axes([0.270, panel_y0, 0.519, panel_h])
    ax_right = fig.add_axes([0.820, panel_y0, 0.131, panel_h])

    # Colorbar axes
    cb_y0 = 0.204
    cb_h = 0.062
    ax_cb_left = fig.add_axes([0.208, cb_y0, 0.308, cb_h])
    ax_cb_right = fig.add_axes([0.590, cb_y0, 0.307, cb_h])

    # --- Plot Center Real-Space Wavefield ---
    x, y, field = _generate_wavefield()
    ax_mid.imshow(
        field,
        extent=[x[0], x[-1], y[0], y[-1]],
        origin="lower",
        cmap=cmap_field,
        vmin=-1.0,
        vmax=1.0,
        aspect="auto",
        interpolation="bilinear",
    )
    ax_mid.set_xticks([])
    ax_mid.set_yticks([])
    for sp in ax_mid.spines.values():
        sp.set_edgecolor("#111111")
        sp.set_linewidth(0.85)
    # Bottom-right black scale bar inside center panel
    ax_mid.add_patch(
        Rectangle((0.835, 0.065), 0.125, 0.045, transform=ax_mid.transAxes, facecolor="#050505", edgecolor="none", zorder=5)
    )

    # --- Plot Left FFT Panel (Hyperbolic Dispersion) ---
    kx_l, ky_l, spec_l, kxl_p, kyl_p = _generate_fft_left()
    ax_left.imshow(
        spec_l,
        extent=[kx_l[0], kx_l[-1], ky_l[0], ky_l[-1]],
        origin="lower",
        cmap=cmap_fft,
        vmin=0.0,
        vmax=1.0,
        aspect="auto",
        interpolation="bilinear",
    )
    # Four symmetric dashed hyperbolic branches
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            ax_left.plot(
                sx * kxl_p,
                sy * kyl_p,
                color=dash_color,
                linestyle=(0, (3.0, 1.7)),
                linewidth=2.4,
                solid_capstyle="butt",
                zorder=4,
            )
    ax_left.set_xlim(-1.0, 1.0)
    ax_left.set_ylim(-2.0, 2.0)
    ax_left.set_xticks([])
    ax_left.set_yticks([])
    for sp in ax_left.spines.values():
        sp.set_edgecolor("#111111")
        sp.set_linewidth(0.85)
    # Bottom-right white scale bar inside left FFT panel
    ax_left.add_patch(
        Rectangle((0.695, 0.055), 0.265, 0.042, transform=ax_left.transAxes, facecolor="#FFFFFF", edgecolor="none", zorder=5)
    )

    # --- Plot Right FFT Panel (Canalized Dispersion) ---
    kx_r, ky_r, spec_r, kxr_p, kyr_p = _generate_fft_right()
    ax_right.imshow(
        spec_r,
        extent=[kx_r[0], kx_r[-1], ky_r[0], ky_r[-1]],
        origin="lower",
        cmap=cmap_fft,
        vmin=0.0,
        vmax=1.0,
        aspect="auto",
        interpolation="bilinear",
    )
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            ax_right.plot(
                sx * kxr_p,
                sy * kyr_p,
                color=dash_color,
                linestyle=(0, (3.0, 1.7)),
                linewidth=2.4,
                solid_capstyle="butt",
                zorder=4,
            )
    ax_right.set_xlim(-1.0, 1.0)
    ax_right.set_ylim(-2.0, 2.0)
    ax_right.set_xticks([])
    ax_right.set_yticks([])
    for sp in ax_right.spines.values():
        sp.set_edgecolor("#111111")
        sp.set_linewidth(0.85)
    # Bottom-right white scale bar inside right FFT panel
    ax_right.add_patch(
        Rectangle((0.695, 0.055), 0.265, 0.042, transform=ax_right.transAxes, facecolor="#FFFFFF", edgecolor="none", zorder=5)
    )

    # --- L-shaped k_x / k_y Arrow Axes beside Left FFT Panel ---
    origin_x, origin_y = 0.084, 0.328
    # Horizontal k_x arrow
    fig.add_artist(
        matplotlib.patches.FancyArrowPatch(
            (origin_x - 0.001, origin_y),
            (0.207, origin_y),
            transform=fig.transFigure,
            arrowstyle="-|>,head_length=5.8,head_width=3.6",
            color="#0A0A0A",
            linewidth=2.0,
            mutation_scale=1.25,
            zorder=10,
        )
    )
    # Vertical k_y arrow
    fig.add_artist(
        matplotlib.patches.FancyArrowPatch(
            (origin_x, origin_y - 0.001),
            (origin_x, 0.548),
            transform=fig.transFigure,
            arrowstyle="-|>,head_length=5.8,head_width=3.6",
            color="#0A0A0A",
            linewidth=2.0,
            mutation_scale=1.25,
            zorder=10,
        )
    )
    fig.text(0.145, 0.268, r"$k_x$", ha="center", va="center", fontsize=15.5, color="#0A0A0A")
    fig.text(0.053, 0.440, r"$k_y$", ha="center", va="center", fontsize=15.5, color="#0A0A0A")

    # --- Colorbars (Horizontal gradients with crisp black frame) ---
    grad_div = np.linspace(-1.0, 1.0, 512).reshape(1, -1)
    ax_cb_left.imshow(grad_div, extent=[-1, 1, 0, 1], origin="lower", cmap=cmap_field, vmin=-1, vmax=1, aspect="auto")
    ax_cb_left.set_xticks([])
    ax_cb_left.set_yticks([])
    for sp in ax_cb_left.spines.values():
        sp.set_edgecolor("#111111")
        sp.set_linewidth(0.85)

    grad_fft = np.linspace(0.0, 1.0, 512).reshape(1, -1)
    ax_cb_right.imshow(grad_fft, extent=[0, 1, 0, 1], origin="lower", cmap=cmap_fft, vmin=0, vmax=1, aspect="auto")
    ax_cb_right.set_xticks([])
    ax_cb_right.set_yticks([])
    for sp in ax_cb_right.spines.values():
        sp.set_edgecolor("#111111")
        sp.set_linewidth(0.85)

    # Colorbar tick values and Chinese labels
    fig.text(0.208, 0.156, "−1", ha="center", va="center", fontsize=13.0, color="#111111")
    fig.text(0.516, 0.156, "+1", ha="center", va="center", fontsize=13.0, color="#111111")
    fig.text(0.362, 0.125, r"波场实部 $\mathrm{Re}(E_z)$", ha="center", va="center", fontsize=12.5, color="#111111")

    fig.text(0.590, 0.156, "0", ha="center", va="center", fontsize=13.0, color="#111111")
    fig.text(0.897, 0.156, "1", ha="center", va="center", fontsize=13.0, color="#111111")
    fig.text(0.743, 0.125, r"频谱强度 $|\mathrm{FFT}|^2$", ha="center", va="center", fontsize=12.5, color="#111111")

    # --- Top Titles (Chinese + de-identified) ---
    fig.text(
        0.530,
        0.895,
        r"二维波动干涉场分布（$\lambda = 4{,}600\ \mathrm{nm}$）",
        ha="center",
        va="center",
        fontsize=14.0,
        color="#111111",
    )
    fig.text(0.167, 0.868, "双曲动量谱", ha="center", va="center", fontsize=10.0, color="#222222")
    fig.text(0.885, 0.868, "准直动量谱", ha="center", va="center", fontsize=10.0, color="#222222")

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
