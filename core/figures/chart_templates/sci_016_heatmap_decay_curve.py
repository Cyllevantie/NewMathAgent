import os
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.optimize import curve_fit
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.ticker import LogLocator, NullFormatter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette
except Exception:
    get_palette = None

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    use_env = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    default_primary = "#37629F"
    default_dot = "#8E9196"
    default_edge = "#B4B8BF"
    if use_env and get_palette is not None:
        pal = get_palette("auto")
        if isinstance(pal, (list, tuple)) and len(pal) >= 1:
            primary = pal[0]
            dot_color = pal[1] if len(pal) >= 2 else "#7E8082"
            return primary, dot_color, dot_color
    return default_primary, default_dot, default_edge


def decay_model(x, a, x0, b, c):
    return a * np.power(x + x0, -b) + c


def build_glow_rgba(ax, x_curve, logy_curve, x_lim, logy_lim, hex_color):
    """Build a soft feathered Gaussian halo around the decay curve in (x, log10(y)) space."""
    nx, ny = 600, 520
    xs = np.linspace(x_lim[0], x_lim[1], nx)
    ys = np.linspace(logy_lim[0], logy_lim[1], ny)

    # Distance field from the curve in normalized data coordinates
    mask = np.zeros((ny, nx), dtype=np.float64)
    # Sample densely along the curve and stamp a slightly thicker band where curve is steep
    y_interp = np.interp(xs, x_curve, logy_curve)
    valid = (xs >= x_curve[0]) & (xs <= x_curve[-1])

    x_span = x_lim[1] - x_lim[0]
    y_span = logy_lim[1] - logy_lim[0]
    dy_dx = np.gradient(y_interp, xs)

    for ix in np.where(valid)[0]:
        yc = y_interp[ix]
        # Vertical half-width in log10(y) units: slightly broader in flat tail, soft vertically on steep drop
        slope_mag = abs(dy_dx[ix]) * (x_span / y_span)
        half_w = 0.105 + 0.018 * np.clip(slope_mag, 0.0, 3.0)
        iy = np.where(np.abs(ys - yc) <= half_w)[0]
        if iy.size > 0:
            # Soft vertical profile inside the band before Gaussian blur
            dist = (ys[iy] - yc) / half_w
            mask[iy, ix] = np.maximum(mask[iy, ix], np.exp(-0.9 * dist * dist))

    # Taper gently so the halo hugs the curve and softly embraces the top dot
    glow = gaussian_filter(mask, sigma=(23.0, 18.0), mode="constant", cval=0.0)
    if glow.max() > 0:
        glow = glow / glow.max()

    # Smooth outer feather (#E6EAF0) to denser inner tint (#C7D0E0)
    alpha = np.power(np.clip(glow, 0.0, 1.0), 1.08) * 0.44
    top_fade = np.clip((logy_lim[1] - ys) / 0.08, 0.0, 1.0)[:, None]
    alpha *= top_fade

    rgb = mpl.colors.to_rgb(hex_color)
    rgba = np.zeros((ny, nx, 4), dtype=np.float64)
    rgba[..., 0] = rgb[0]
    rgba[..., 1] = rgb[1]
    rgba[..., 2] = rgb[2]
    rgba[..., 3] = alpha

    ax.imshow(
        rgba,
        origin="lower",
        extent=[x_lim[0], x_lim[1], logy_lim[0], logy_lim[1]],
        aspect="auto",
        interpolation="bilinear",
        zorder=1,
        transform=ax.transData,
    )


def main():
    primary_color, dot_color, edge_color = resolve_colors()

    # Synthesize realistic device impedance decay data matching original visual layout
    x_data = np.array([
        0.00, 0.25, 0.50, 0.75, 1.00, 1.25, 1.50, 1.75,
        2.00, 2.50, 3.00, 3.50, 4.00, 4.50, 5.00,
    ])
    y_data = np.array([
        870.0, 142.0, 65.0, 52.0, 45.0, 39.0, 34.5, 30.0,
        34.0, 26.5, 23.0, 26.2, 20.5, 19.2, 21.5,
    ])

    # Fit smooth decay curve in log space for faithful weighting across 2 decades
    def log_model(x, a, x0, b, c):
        return np.log10(np.maximum(decay_model(x, a, x0, b, c), 1e-6))

    popt, _ = curve_fit(
        log_model,
        x_data,
        np.log10(y_data),
        p0=[26.0, 0.04, 0.95, 16.0],
        bounds=([5.0, 0.005, 0.4, 5.0], [200.0, 0.3, 2.2, 30.0]),
        maxfev=10000,
    )

    x_lim = (-0.16, 5.18)
    y_lim = (1.0, 1550.0)
    logy_lim = (np.log10(y_lim[0]), np.log10(y_lim[1]))

    fig = plt.figure(figsize=(5.35, 4.94), dpi=240, facecolor="#FFFFFF")
    # Leave generous top-left space for panel label 'b' and crisp margins
    ax = fig.add_axes([0.215, 0.165, 0.725, 0.675])
    ax.set_facecolor("#FFFFFF")

    # Curve coordinates (start slightly after x=0 just like the reference dashed fit)
    x_curve = np.linspace(0.055, 5.04, 400)
    y_curve = decay_model(x_curve, *popt)

    # 1. Soft Gaussian glow band (rendered in log10-y image coordinates)
    ax.set_yscale("log")
    ax.set_xlim(*x_lim)
    ax.set_ylim(*y_lim)

    # Use an overlaid transparent axes with linear log10-y limits for exact pixel-smooth imshow glow
    ax_glow = fig.add_axes(ax.get_position(), frameon=False, zorder=1)
    ax_glow.set_xlim(*x_lim)
    ax_glow.set_ylim(*logy_lim)
    ax_glow.set_xticks([])
    ax_glow.set_yticks([])

    x_glow_curve = np.linspace(0.00, 5.04, 500)
    y_glow_curve = np.log10(np.clip(decay_model(x_glow_curve, *popt), 1.0, 2000.0))
    build_glow_rgba(ax_glow, x_glow_curve, y_glow_curve, x_lim, logy_lim, primary_color)

    # Ensure main axes sits cleanly on top with transparent facecolor
    ax.patch.set_alpha(0.0)
    ax.set_zorder(2)

    # 2. Smooth muted-gray circular scatter points (no harsh white ring)
    ax.scatter(
        x_data,
        y_data,
        s=78,
        color=dot_color,
        edgecolors="none",
        alpha=0.94,
        zorder=3,
    )

    # 3. Steel-blue dashed fitted decay curve
    ax.plot(
        x_curve,
        y_curve,
        color=primary_color,
        linestyle=(0, (4.3, 2.5)),
        linewidth=2.25,
        solid_capstyle="butt",
        dash_capstyle="butt",
        zorder=4,
    )

    # 4. Equation annotations & downward arrows pointing to x=1 and x=3
    text_color = "#1A1D21"
    ax.text(
        1.0, 6.45,
        r"$\dfrac{N}{d} = \dfrac{60}{3\,\mathrm{mm}}$",
        ha="center", va="center",
        fontsize=15.0,
        color=text_color,
        zorder=5,
    )
    ax.text(
        3.0, 6.45,
        r"$\dfrac{N}{d} = \dfrac{180}{9\,\mathrm{mm}}$",
        ha="center", va="center",
        fontsize=15.0,
        color=text_color,
        zorder=5,
    )

    arrow_kw = dict(
        arrowstyle="-|>,head_length=0.50,head_width=0.25",
        color=primary_color,
        lw=1.95,
        shrinkA=0,
        shrinkB=0,
    )
    ax.annotate("", xy=(1.0, 1.02), xytext=(1.0, 2.68), arrowprops=arrow_kw, zorder=5)
    ax.annotate("", xy=(3.0, 1.02), xytext=(3.0, 2.68), arrowprops=arrow_kw, zorder=5)

    # 5. Clean Nature Electronics axes styling
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.05)
    ax.spines["bottom"].set_linewidth(1.05)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")

    ax.set_xticks([0, 1, 2, 3, 4, 5])
    ax.set_xticklabels(["0", "1", "2", "3", "4", "5"], fontsize=13.5, color="#1A1A1A")
    ax.set_yticks([1e0, 1e1, 1e2, 1e3])
    ax.set_yticklabels([r"$10^0$", r"$10^1$", r"$10^2$", r"$10^3$"], fontsize=14.0, color="#1A1A1A")

    ax.yaxis.set_major_locator(LogLocator(base=10.0, subs=(1.0,), numticks=6))
    ax.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10), numticks=10))
    ax.yaxis.set_minor_formatter(NullFormatter())

    ax.tick_params(axis="x", which="major", direction="out", length=4.8, width=1.0, pad=5, colors="#222222")
    ax.tick_params(axis="y", which="major", direction="out", length=4.8, width=1.0, pad=5, colors="#222222")
    ax.tick_params(axis="y", which="minor", direction="out", length=2.8, width=0.85, colors="#222222")

    ax.set_xlabel("沉积时间 (min)", fontsize=14.5, color="#1A1A1A", labelpad=8)
    ax.set_ylabel(r"1 kHz 阻抗 $Z$ (k$\Omega$)", fontsize=14.5, color="#1A1A1A", labelpad=8)

    # Panel label 'b' matching original bold sans-serif style
    fig.text(0.065, 0.905, "b", fontsize=25.5, fontweight="bold", color="#000000", ha="left", va="center")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    out_dir = os.path.dirname(os.path.abspath(out_path))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    # Save exact figure canvas to preserve precise 1.083 aspect ratio
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.18, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
