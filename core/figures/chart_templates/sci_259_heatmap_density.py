import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon, Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_colormap():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if env_cmap:
        return plt.get_cmap(env_cmap)

    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) >= 3:
            return LinearSegmentedColormap.from_list(
                "theme_div", [pal[1], "#E8E3E0", pal[0]], N=512
            )
        return LinearSegmentedColormap.from_list(
            "theme_div", [pal[0], "#E8E3E0", pal[-1]], N=512
        )

    stops = [
        (0.00, "#000538"),
        (0.08, "#021B52"),
        (0.18, "#084878"),
        (0.29, "#327EA6"),
        (0.40, "#97BCCE"),
        (0.50, "#ECE6E2"),
        (0.60, "#E2B596"),
        (0.71, "#BF7241"),
        (0.82, "#923909"),
        (0.92, "#631201"),
        (1.00, "#380200"),
    ]
    return LinearSegmentedColormap.from_list("dop_phase", stops, N=1024)


def _get_border_colors():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) >= 3:
            return [pal[2], pal[1], pal[0]]
        return [pal[0], pal[-1], pal[0]]
    return ["#B6B6B6", "#E6A0DE", "#72146E"]


def _generate_data():
    rng = np.random.default_rng(202604)
    grid_n = 16
    # Phase standard deviations (in radians) for weak, moderate, and strong modulation
    map_sigmas = [0.012 * np.pi, 0.155 * np.pi, 0.455 * np.pi]
    # Generate 2D phase maps modulo 2*pi centered at pi
    maps = []
    for sig in map_sigmas:
        raw = np.pi + rng.normal(0.0, sig, size=(grid_n, grid_n))
        maps.append(np.mod(raw, 2.0 * np.pi))
    return maps


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _build_colormap()
    border_colors = _get_border_colors()
    phase_maps = _generate_data()

    fig = plt.figure(figsize=(8.36, 5.35), facecolor="#FFFFFF")

    # Panel geometry matching native reference aspect (836 x 535, square 2D phase maps)
    w_map = 0.251
    gap_x = 0.007
    h_map = w_map * (8.36 / 5.35)  # exact square in figure display coordinates
    x_starts = [0.184, 0.184 + w_map + gap_x, 0.184 + 2 * (w_map + gap_x)]
    y_map_bot = 0.076

    y_gauss_bot = y_map_bot + h_map + 0.012
    h_gauss = 0.348

    # Shared phase x-range spans slightly beyond [0, 2*pi] so wide tails visibly wrap modulo 2*pi
    x_min, x_max = -0.46 * np.pi, 2.46 * np.pi
    xs = np.linspace(x_min, x_max, 1800)
    # Precompute 1D wrapped colormap strip for seamless gradient shading
    phase_norm = np.mod(xs, 2.0 * np.pi) / (2.0 * np.pi)
    grad_rgba = cmap(phase_norm)[np.newaxis, :, :]  # shape (1, N, 4)

    # Gaussian curve parameters (sigma, peak_amp, clip_max, fwhm_y_frac, dash_lw)
    gauss_specs = [
        (0.023 * np.pi, 1.18, 1.00, 0.54, 1.3),
        (0.195 * np.pi, 1.00, 1.00, 0.52, 1.0),
        (0.550 * np.pi, 0.77, 1.00, 0.44, 1.0),
    ]

    for i in range(3):
        x0 = x_starts[i]
        sig, amp, clip_max, dash_y_frac, dash_lw = gauss_specs[i]

        # Upper panel: phase distribution curve with modulo-2pi gradient fill
        ax_g = fig.add_axes([x0, y_gauss_bot, w_map, h_gauss], facecolor="#FFFFFF")
        ys = np.minimum(clip_max, amp * np.exp(-0.5 * ((xs - np.pi) / sig) ** 2))
        peak_val = float(np.max(ys))

        # Construct closed polygon for clipping gradient fill under the curve
        verts = np.vstack([[xs[0], 0.0], np.column_stack([xs, ys]), [xs[-1], 0.0]])
        clip_poly = Polygon(verts, closed=True, facecolor="none", edgecolor="none")
        ax_g.add_patch(clip_poly)

        im_fill = ax_g.imshow(
            grad_rgba,
            extent=[x_min, x_max, 0.0, 1.04],
            origin="lower",
            aspect="auto",
            interpolation="nearest",
            zorder=1,
        )
        im_fill.set_clip_path(clip_poly)

        # Distribution outline curve
        ax_g.plot(xs, ys, color="#111111", linewidth=0.95, zorder=3)

        # Center dotted vertical line at pi
        ax_g.plot([np.pi, np.pi], [0.0, peak_val], color="#222222", linestyle=(0, (1.2, 1.4)), linewidth=0.65, zorder=4)

        # Horizontal dashed width indicator intersecting the Gaussian flanks
        y_dash = dash_y_frac * peak_val
        ratio = min(0.9999, y_dash / amp)
        dx = sig * np.sqrt(-2.0 * np.log(ratio))
        if i == 0:
            ax_g.plot([np.pi - dx, np.pi + dx], [y_dash, y_dash], color="#111111", linestyle="-", linewidth=dash_lw, zorder=5)
        else:
            ax_g.plot(
                [np.pi - dx, np.pi + dx],
                [y_dash, y_dash],
                color="#111111",
                linestyle=(0, (3.2, 2.2)),
                linewidth=0.85,
                zorder=5,
            )

        ax_g.set_xlim(x_min, x_max)
        ax_g.set_ylim(0.0, 1.03)
        ax_g.axis("off")

        # Lower panel: 16x16 2D phase map
        ax_m = fig.add_axes([x0, y_map_bot, w_map, h_map], facecolor="#FFFFFF")
        ax_m.imshow(
            phase_maps[i],
            cmap=cmap,
            vmin=0.0,
            vmax=2.0 * np.pi,
            origin="lower",
            aspect="equal",
            interpolation="nearest",
        )
        ax_m.set_xticks([])
        ax_m.set_yticks([])
        for sp in ax_m.spines.values():
            sp.set_visible(False)

        # Colored thick dashed border around each phase map
        border = Rectangle(
            (0.0, 0.0),
            1.0,
            1.0,
            transform=ax_m.transAxes,
            fill=False,
            edgecolor=border_colors[i],
            linewidth=2.3,
            linestyle=(0, (4.2, 1.9)),
            clip_on=False,
            zorder=10,
        )
        ax_m.add_patch(border)

    # Vertical colorbar on the left (spanning 0 to 2*pi)
    cb_ax = fig.add_axes([0.136, y_map_bot + 0.004, 0.011, 0.704])
    cb_grad = np.linspace(0.0, 2.0 * np.pi, 512)[:, np.newaxis]
    cb_ax.imshow(
        cb_grad,
        cmap=cmap,
        vmin=0.0,
        vmax=2.0 * np.pi,
        origin="lower",
        aspect="auto",
        extent=[0, 1, 0, 2.0 * np.pi],
    )
    cb_ax.set_xticks([])
    cb_ax.set_yticks([0.0, np.pi, 2.0 * np.pi])
    cb_ax.set_yticklabels(["0", r"$\pi$", r"$2\pi$"], fontsize=17.5, color="#000000")
    cb_ax.tick_params(axis="y", direction="in", length=3.0, width=0.8, pad=8, left=False, right=True, labelleft=True, labelright=False)
    for sp in cb_ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#111111")
        sp.set_linewidth(1.0)

    # Panel label and centered title (Chinese localized, zero biomedical terminology)
    fig.text(0.047, 0.896, "a", fontsize=22.5, fontweight="bold", ha="left", va="center", color="#000000")
    title_x = 0.5 * (x_starts[0] + x_starts[-1] + w_map)
    fig.text(title_x, 0.896, "偏振度调制", fontsize=19.5, ha="center", va="center", color="#000000")

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
