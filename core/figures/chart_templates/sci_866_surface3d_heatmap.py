# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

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


def _build_colormap_and_accent():
    """Return (cmap, arrow_color, recolored_flag)."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        accent = get_palette("auto")[0] if (pal_env or custom_env) else "#D62728"
        return cmap, accent, True

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) < 3:
            pal = list(pal) + ["#2E86AB", "#F6AE2D", "#D1495B"]
        cmap = mcolors.LinearSegmentedColormap.from_list("nma_recolor", pal[:6], N=256)
        return cmap, pal[0], True

    # Default 1:1 Nature reference palette: viridis slightly softened onto white
    # matching swatches #6E7E9F, #389891, #68C493, #A0DA76, #DBE761
    base = plt.get_cmap("viridis")
    xs = np.linspace(0.0, 1.0, 256)
    rgba = base(xs)
    blend = 0.10
    rgba[:, :3] = rgba[:, :3] * (1.0 - blend) + 1.0 * blend
    cmap = mcolors.ListedColormap(rgba, name="nature_soft_viridis")
    return cmap, "#E00610", False


def _surface_energy(X, Y, z_level):
    """Smooth linear formation energy field E(x, y, z) spanning [-0.88, 2.58] eV."""
    return 1.08 - 0.50 * X - 0.26 * Y - 0.20 * (z_level - 1.0)


def _draw_arrowhead_3d(ax, x0, y0, z_base, z_tip, radius, color, alpha, zorder):
    """Draw a clean 3D conical arrowhead along +z."""
    n_seg = 24
    theta = np.linspace(0, 2.0 * np.pi, n_seg, endpoint=False)
    xs = x0 + radius * np.cos(theta)
    ys = y0 + radius * np.sin(theta)
    apex = [x0, y0, z_tip]
    faces = []
    for i in range(n_seg):
        j = (i + 1) % n_seg
        faces.append([[xs[i], ys[i], z_base], [xs[j], ys[j], z_base], apex])
    cone = Poly3DCollection(
        faces,
        facecolor=color,
        edgecolor="none",
        alpha=alpha,
        zorder=zorder,
    )
    ax.add_collection3d(cone)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00866.png"))
    )

    cmap, arrow_color, is_recolored = _build_colormap_and_accent()
    vmin, vmax = -0.88, 2.58
    norm = mcolors.Normalize(vmin=vmin, vmax=vmax)

    # Exact reference aspect ratio: 798 x 692 -> AR = 1.153
    fig = plt.figure(figsize=(7.98, 6.92), facecolor="#FFFFFF")

    # Invisible full-figure overlay to lock exact aspect ratio with bbox_inches="tight"
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    bg_ax.set_xlim(0, 1)
    bg_ax.set_ylim(0, 1)
    bg_ax.set_xticks([])
    bg_ax.set_yticks([])
    bg_ax.plot([0.002, 0.998], [0.002, 0.998], alpha=0.0, linewidth=0.1)

    # Bold top-left panel label matching Nature style
    bg_ax.text(
        0.042,
        0.905,
        "c",
        fontsize=20,
        fontweight="bold",
        color="#111111",
        ha="left",
        va="center",
        family="DejaVu Sans",
    )

    # Main 3D axes positioned to match reference framing & generous whitespace
    ax = fig.add_axes([0.055, 0.105, 0.715, 0.835], projection="3d", computed_zorder=False)
    ax.set_facecolor("none")

    # Box geometry & viewpoint matching reference image
    ax.set_xlim(-2.06, 2.06)
    ax.set_ylim(-2.06, 2.06)
    ax.set_zlim(0.55, 6.45)
    ax.set_box_aspect((1.0, 1.0, 1.62))
    ax.view_init(elev=23.5, azim=-62.5)

    # Pane fills & subtle edges matching #ECECEC / #BBBEBD swatches
    pane_rgba = (0.945, 0.945, 0.945, 0.88)
    edge_rgba = (0.73, 0.74, 0.74, 0.9)
    grid_rgba = (0.83, 0.83, 0.83, 0.65)
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.set_pane_color(pane_rgba)
        axis.pane.set_edgecolor(edge_rgba)
        axis.pane.set_linewidth(0.7)
        axis.line.set_color("#4A4A4A")
        axis.line.set_linewidth(0.85)
        axis._axinfo["grid"]["color"] = grid_rgba
        axis._axinfo["grid"]["linewidth"] = 0.55
        axis._axinfo["tick"]["inward_factor"] = 0.0
        axis._axinfo["tick"]["outward_factor"] = 0.25

    # Grid & 6 parallel energy surfaces at z = 1, 2, 3, 4, 5, 6
    n_grid = 22
    gx = np.linspace(-2.0, 2.0, n_grid)
    gy = np.linspace(-2.0, 2.0, n_grid)
    X, Y = np.meshgrid(gx, gy)

    # Arrow base coordinates on the bottom plane (shifted toward front-right)
    ax0, ay0 = 0.95, -0.35

    # Draw bottom marker cross lines on z = 1 first (partially beneath/around arrow base)
    z_levels = [1, 2, 3, 4, 5, 6]
    surf_alpha = 0.86

    for idx, z_val in enumerate(z_levels):
        Z = np.full_like(X, float(z_val))
        E = _surface_energy(X, Y, float(z_val))
        # Subtle cell-level edge shading to reproduce crisp 21x21 mesh grid look
        face_colors = cmap(norm(E))
        face_colors[..., 3] = surf_alpha
        ax.plot_surface(
            X,
            Y,
            Z,
            facecolors=face_colors,
            rstride=1,
            cstride=1,
            linewidth=0.28,
            edgecolor=(0.20, 0.22, 0.25, 0.22),
            shade=False,
            antialiased=True,
            zorder=10 + idx * 10,
        )

        # Base gray cross marker on z = 1
        if z_val == 1:
            half = 0.36
            ax.plot(
                [ax0 - half, ax0 + half],
                [ay0, ay0],
                [1.01, 1.01],
                color="#5C5459",
                linewidth=2.8,
                solid_capstyle="butt",
                zorder=13,
            )
            ax.plot(
                [ax0, ax0],
                [ay0 - half, ay0 + half],
                [1.01, 1.01],
                color="#5C5459",
                linewidth=2.8,
                solid_capstyle="butt",
                zorder=13,
            )

        # Layered vertical red arrow segment from z_val to z_val + 1
        if z_val < 6:
            z_next = float(z_val + 1)
            if z_val < 3:
                seg_color = arrow_color
                seg_alpha = 0.96
                seg_lw = 3.0
                seg_zorder = 15 + idx * 10
            elif z_val == 3:
                # Transition segment appearing partly occluded behind plane 4
                seg_color = arrow_color if is_recolored else "#A0363C"
                seg_alpha = 0.62
                seg_lw = 2.8
                seg_zorder = 15 + idx * 10
            else:
                # Upper segments seen dimly through translucent planes 4-6
                seg_color = arrow_color if is_recolored else "#7C3650"
                seg_alpha = 0.45
                seg_lw = 2.7
                seg_zorder = 15 + idx * 10
            ax.plot(
                [ax0, ax0],
                [ay0, ay0],
                [float(z_val), z_next],
                color=seg_color,
                linewidth=seg_lw,
                alpha=seg_alpha,
                solid_capstyle="butt",
                zorder=seg_zorder,
            )

    # Subtle bright red overlay on the lower front shaft (z=1 -> z=2.95) matching crisp foreground look
    ax.plot(
        [ax0, ax0],
        [ay0, ay0],
        [1.0, 2.95],
        color=arrow_color,
        linewidth=2.8,
        alpha=0.98,
        solid_capstyle="butt",
        zorder=70,
    )
    # Continuous muted upper shaft & arrowhead faintly visible through upper planes
    upper_color = arrow_color if is_recolored else "#7E324D"
    ax.plot(
        [ax0, ax0],
        [ay0, ay0],
        [2.95, 5.72],
        color=upper_color,
        linewidth=2.6,
        alpha=0.42,
        solid_capstyle="butt",
        zorder=71,
    )
    _draw_arrowhead_3d(
        ax,
        ax0,
        ay0,
        z_base=5.62,
        z_tip=6.12,
        radius=0.145,
        color=upper_color,
        alpha=0.58,
        zorder=72,
    )

    # Ticks & domain-desensitized Chinese axis labels (generous padding avoids 3D bbox overlap)
    ax.set_xticks([-2, -1, 0, 1, 2])
    ax.set_yticks([-2, -1, 0, 1, 2])
    ax.set_zticks([1, 2, 3, 4, 5, 6])

    ax.tick_params(axis="x", labelsize=12.0, pad=0.0, colors="#111111")
    ax.tick_params(axis="y", labelsize=12.0, pad=0.0, colors="#111111")
    ax.tick_params(axis="z", labelsize=12.0, pad=4.5, colors="#111111")

    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.set_zlabel("特征域尺寸", fontsize=13.5, labelpad=8.5, color="#111111")

    # Place angled axis labels on bg_ax cleanly outside tick bounding boxes (zero overlap)
    # Match exact slopes of x-axis (-18 deg) and y-axis (+58 deg)
    bg_ax.text(
        0.312,
        0.070,
        r"势差 $\mu_{\mathrm{A}}-\mu_{\mathrm{A}0}$ (eV)",
        fontsize=12.2,
        color="#111111",
        ha="center",
        va="center",
        rotation=-18,
        rotation_mode="anchor",
    )
    bg_ax.text(
        0.710,
        0.128,
        r"势差 $\mu_{\mathrm{B}}-\mu_{\mathrm{B}0}$ (eV)",
        fontsize=11.8,
        color="#111111",
        ha="center",
        va="center",
        rotation=60,
        rotation_mode="anchor",
    )

    # Right-side vertical colorbar matching reference proportions & ticks
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cax = fig.add_axes([0.785, 0.200, 0.028, 0.615])
    cbar = fig.colorbar(sm, cax=cax, ticks=[-0.6, 0.0, 0.6, 1.2, 1.8, 2.4])
    cbar.ax.set_yticklabels(["−0.6", "0", "0.6", "1.2", "1.8", "2.4"])
    cbar.ax.tick_params(labelsize=13.0, length=3.8, width=0.85, pad=6.0, colors="#111111")
    cbar.outline.set_linewidth(0.85)
    cbar.outline.set_edgecolor("#222222")
    cbar.set_label("形成能 (eV)", fontsize=14.5, labelpad=11.0, color="#111111")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
