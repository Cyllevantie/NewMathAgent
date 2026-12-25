# -*- coding: utf-8 -*-
"""
Replication of Nature Materials dispersion heatmap (d00338).
Orthogonal polarization simulated dispersion 2D heatmap with schematic inset.
"""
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


def _build_default_cmap():
    """Exact perceptual match to reference dispersion bands on white background."""
    stops = [
        (0.00, "#FFFFFF"),
        (0.05, "#FAFAFE"),
        (0.12, "#E4E4F8"),
        (0.24, "#685ED0"),
        (0.35, "#3238C8"),
        (0.47, "#6E26A8"),
        (0.57, "#D02A42"),
        (0.66, "#F0181C"),
        (0.76, "#FF6400"),
        (0.86, "#FFD000"),
        (1.00, "#FFF200"),
    ]
    return LinearSegmentedColormap.from_list("natmat_dispersion", stops, N=512)


def _generate_dispersion_field(theta_deg, energy_ev):
    """Synthesize 4 resonant dispersion modes with realistic cavity curvature."""
    TT, EE = np.meshgrid(theta_deg, energy_ev)
    sin2 = np.sin(np.deg2rad(TT)) ** 2

    # Mode center energies at normal incidence (eV), effective indices, widths
    # Nonlinearly spaced lower-branch modes matching the reference positions
    modes = [
        (1.2452, 5.45, 0.00205, 0.00148, 0.99),
        (1.2646, 5.25, 0.00215, 0.00156, 1.00),
        (1.2916, 5.05, 0.00225, 0.00165, 1.00),
        (1.3252, 4.88, 0.00235, 0.00172, 1.00),
    ]

    field = np.zeros_like(TT, dtype=float)
    for e0, n_eff, gamma_lor, sigma_gau, amp in modes:
        e_res = e0 / np.sqrt(1.0 - sin2 / (n_eff ** 2))
        delta = EE - e_res
        # Voigt-like blend: crisp core with subtle Lorentzian blue-lavender halo
        lor = 1.0 / (1.0 + (delta / gamma_lor) ** 2)
        gau = np.exp(-0.5 * (delta / sigma_gau) ** 2)
        profile = amp * (0.32 * lor + 0.68 * gau)
        field = np.maximum(field, profile)

    field = np.clip(field, 0.0, 1.0)
    # Smoothly taper upper tail well below the inset bottom edge (no hard seam)
    fade = np.clip((1.342 - EE) / 0.008, 0.0, 1.0)
    fade = fade * fade * (3.0 - 2.0 * fade)
    field *= fade
    return field


def _draw_inset_schematic(ax, block_color="#DCB88E"):
    """Draw the faded-slab + central gap + block schematic inside top of axes."""
    # Coordinates in data space (theta_a deg, energy eV)
    y_bot = 1.3435
    y_top = 1.3735
    x_left_outer = -20.5
    x_left_inner = -5.45
    x_right_inner = -4.55
    x_right_outer = 10.5

    # Horizontal grayscale gradient for the two semi-infinite slabs
    n_grad = 128
    # Left slab: fades from white (left) to medium-dark gray (right near gap)
    grad_l = np.linspace(1.0, 0.67, n_grad)[np.newaxis, :]
    ax.imshow(
        grad_l,
        extent=[x_left_outer, x_left_inner, y_bot, y_top],
        origin="lower",
        aspect="auto",
        cmap="gray",
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
        zorder=4,
    )
    # Right slab: darker near gap, fades smoothly to white (right)
    grad_r = np.linspace(0.67, 1.0, n_grad)[np.newaxis, :]
    ax.imshow(
        grad_r,
        extent=[x_right_inner, x_right_outer, y_bot, y_top],
        origin="lower",
        aspect="auto",
        cmap="gray",
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
        zorder=4,
    )

    # Top and bottom slab outline strokes that fade toward outer edges
    n_seg = 60
    x_l_pts = np.linspace(x_left_outer, x_left_inner, n_seg + 1)
    x_r_pts = np.linspace(x_right_inner, x_right_outer, n_seg + 1)
    for i in range(n_seg):
        frac_l = (i + 0.5) / n_seg
        alpha_l = float(np.clip((frac_l - 0.02) / 0.25, 0.0, 1.0))
        shade_l = 0.08 + 0.82 * (1.0 - alpha_l)
        col_l = (shade_l, shade_l, shade_l)
        ax.plot([x_l_pts[i], x_l_pts[i + 1]], [y_top, y_top], color=col_l, lw=1.15, zorder=5, solid_capstyle="butt")
        ax.plot([x_l_pts[i], x_l_pts[i + 1]], [y_bot, y_bot], color=col_l, lw=1.15, zorder=5, solid_capstyle="butt")

        frac_r = 1.0 - (i + 0.5) / n_seg
        alpha_r = float(np.clip((frac_r - 0.02) / 0.25, 0.0, 1.0))
        shade_r = 0.08 + 0.82 * (1.0 - alpha_r)
        col_r = (shade_r, shade_r, shade_r)
        ax.plot([x_r_pts[i], x_r_pts[i + 1]], [y_top, y_top], color=col_r, lw=1.15, zorder=5, solid_capstyle="butt")
        ax.plot([x_r_pts[i], x_r_pts[i + 1]], [y_bot, y_bot], color=col_r, lw=1.15, zorder=5, solid_capstyle="butt")

    # Inner vertical slot edges facing the gap
    ax.plot([x_left_inner, x_left_inner], [y_bot, y_top], color="#111111", lw=1.25, zorder=5)
    ax.plot([x_right_inner, x_right_inner], [y_bot, y_top], color="#111111", lw=1.25, zorder=5)

    # White slot mask behind central block stubs
    rect_slot = Rectangle(
        (x_left_inner, y_bot - 0.0005),
        x_right_inner - x_left_inner,
        (y_top - y_bot) + 0.001,
        facecolor="#FFFFFF",
        edgecolor="none",
        zorder=4.5,
    )
    ax.add_patch(rect_slot)

    # Central tan/beige rectangular block seated inside the slot
    block_w = 2.45
    block_xc = 0.5 * (x_left_inner + x_right_inner)
    block_y0 = y_bot + 0.0050
    block_h = (y_top - y_bot) - 0.0100
    rect_block = Rectangle(
        (block_xc - 0.5 * block_w, block_y0),
        block_w,
        block_h,
        facecolor=block_color,
        edgecolor="#111111",
        linewidth=1.35,
        zorder=6,
    )
    ax.add_patch(rect_block)

    # Double-headed vertical arrow and angle symbol theta_a to the right of the right slab
    x_arrow = 13.7
    ax.annotate(
        "",
        xy=(x_arrow, y_top + 0.001),
        xytext=(x_arrow, y_bot - 0.001),
        arrowprops=dict(
            arrowstyle="<|-|>",
            color="#111111",
            lw=1.1,
            mutation_scale=9.5,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=6,
    )
    ax.text(
        x_arrow + 1.55,
        0.5 * (y_bot + y_top),
        r"$\theta_a$",
        fontsize=11.5,
        color="#111111",
        va="center",
        ha="left",
        zorder=6,
    )


def build_figure():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    recolor_mode = bool(env_cmap or env_pal or env_custom)

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
    elif env_pal or env_custom:
        pal = get_palette("auto")
        stops = [(0.0, "#FFFFFF"), (0.28, pal[0]), (0.62, pal[1 % len(pal)]), (1.0, pal[2 % len(pal)])]
        cmap = LinearSegmentedColormap.from_list("recolor_disp", stops, N=512)
    else:
        cmap = _build_default_cmap()

    if env_pal or env_custom:
        pal = get_palette("auto")
        block_color = pal[min(1, len(pal) - 1)]
    else:
        block_color = "#DCB88E"

    # Match reference image aspect ratio 593 x 604 (ar = 0.982)
    fig = plt.figure(figsize=(4.45, 4.53), facecolor="#FFFFFF")
    # Axes positioned to mirror reference margins and nearly square plot frame
    ax = fig.add_axes([0.248, 0.195, 0.692, 0.680])
    ax.set_facecolor("#FFFFFF")

    theta = np.linspace(-25.0, 25.0, 500)
    energy = np.linspace(1.238, 1.380, 560)
    Z = _generate_dispersion_field(theta, energy)

    ax.imshow(
        Z,
        extent=[-25.0, 25.0, 1.238, 1.380],
        origin="lower",
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
        zorder=2,
    )

    # Smooth taper already clears the upper inset region cleanly in default mode;
    # keep alpha clean with no hard horizontal seam.
    if not recolor_mode:
        pass

    _draw_inset_schematic(ax, block_color=block_color)

    # Axis limits, ticks, and spines
    ax.set_xlim(-25.0, 25.0)
    ax.set_ylim(1.238, 1.380)

    ax.set_xticks([-20, 0, 20])
    ax.set_xticklabels(["−20", "0", "20"], fontsize=12.5, color="#111111")
    ax.set_yticks([1.24, 1.28, 1.32, 1.36])
    ax.set_yticklabels(["1.24", "1.28", "1.32", "1.36"], fontsize=12.5, color="#111111")

    ax.tick_params(axis="both", which="major", direction="out", length=6.0, width=0.85, color="#222222", pad=5.5)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(0.85)
        spine.set_color("#222222")

    # Localized axis labels
    ax.set_xlabel(r"$\theta_a\ (^\circ)$", fontsize=14.0, color="#111111", labelpad=8.0)
    ax.set_ylabel("能量 (eV)", fontsize=14.0, color="#111111", labelpad=9.0)

    # Panel label 'd' aligned with left spine above plot box
    ax.text(
        0.0,
        1.032,
        "d",
        transform=ax.transAxes,
        fontsize=19.0,
        fontweight="bold",
        color="#000000",
        va="bottom",
        ha="left",
    )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
