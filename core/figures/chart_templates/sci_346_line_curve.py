import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle
from matplotlib.ticker import LogLocator
import matplotlib.colors as mcolors
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend_with_white(color, alpha=0.22):
    rgb = np.array(mcolors.to_rgb(color))
    return tuple(alpha * rgb + (1.0 - alpha) * np.array([1.0, 1.0, 1.0]))


def _draw_bundle_schematic(
    ax_inset,
    orientation="vertical",
    angle_color="#2BA5DF",
    fiber_color="#B7B8B8",
    sphere_face="#E9E9E9",
    sphere_edge="#9E9E9E",
    angle_label=r"$\alpha_y$",
    angle_deg=92.0,
    n_fibers=15,
    n_spheres=11,
    recolor=False,
):
    """Draw a 3D-like curved fiber bundle with equatorial spheres and angle annotation."""
    ax_inset.set_aspect("equal")
    ax_inset.axis("off")

    # Local coordinates centered at (0, 0), bundle aligned vertically first
    L = 1.00          # half-length from equator to pole
    W = 0.62          # half-width of outer fiber at equator
    cap_half = 0.085  # half-width of pole convergence cap
    sphere_r = 0.145
    row_half = 0.72   # half-span of equatorial sphere centers

    def rot(x, y):
        if orientation == "vertical":
            return x, y
        # Rotate -90 deg (top pole -> right pole)
        return y, -x

    # 1. Curved fibers connecting top and bottom pole caps
    t = np.linspace(-1.0, 1.0, 80)
    u_vals = np.linspace(-1.0, 1.0, n_fibers)
    for u in u_vals:
        # Smooth bowed profile from pole cap to equatorial width
        bow = np.cos(t * np.pi / 2.0) ** 0.88
        fx = u * (cap_half + (W - cap_half) * bow)
        # Slightly shorten outer fibers vertically to match rounded pole tips
        fy = L * t * (1.0 - 0.025 * (u ** 2))
        rx, ry = rot(fx, fy)
        ax_inset.plot(rx, ry, color=fiber_color, lw=0.85, solid_capstyle="round", zorder=2)

    # Subtle pole cap rims so converging ends look neat
    cap_x = np.linspace(-cap_half, cap_half, 10)
    for sgn in (1.0, -1.0):
        rx, ry = rot(cap_x, np.full_like(cap_x, sgn * L * 0.995))
        ax_inset.plot(rx, ry, color=fiber_color, lw=0.75, zorder=2)

    # 2. Equatorial overlapping spheres (back-to-front ordering toward center)
    idx = np.arange(n_spheres)
    mid = (n_spheres - 1) / 2.0
    rel = (idx - mid) / mid  # -1..1
    # Sort from edges inward so center sphere is drawn on top
    order = np.argsort(-np.abs(rel))
    for i in order:
        r_rel = rel[i]
        # Slight cosine spacing so ends cluster smoothly like a 3D ring edge-on
        sx = row_half * np.sin(r_rel * np.pi / 2.0)
        sy = 0.0
        # Very slight perspective sizing toward center
        sr = sphere_r * (1.0 - 0.08 * abs(r_rel))
        rx, ry = rot(sx, sy)
        z = 4 + (1.0 - abs(r_rel)) * 6.0
        circ = Circle(
            (rx, ry),
            radius=sr,
            facecolor=sphere_face,
            edgecolor=sphere_edge,
            linewidth=0.65,
            zorder=z,
        )
        ax_inset.add_patch(circ)

    # 3. Angle lines, double-headed arc, and label
    half_ang = np.deg2rad(angle_deg / 2.0)
    vertex_y = L + 0.16
    ray_len = 0.62

    # Compute two rays emanating downward from the pole vertex
    for side in (-1.0, 1.0):
        dx = side * np.sin(half_ang)
        dy = -np.cos(half_ang)
        # Small overshoot past the vertex for vertical X-cross style, crisp vertex for horizontal
        overshoot = 0.075 if orientation == "vertical" else 0.0
        p0 = (0.0 - overshoot * dx, vertex_y - overshoot * dy)
        p1 = (0.0 + ray_len * dx, vertex_y + ray_len * dy)
        rx0, ry0 = rot(p0[0], p0[1])
        rx1, ry1 = rot(p1[0], p1[1])
        ax_inset.plot([rx0, rx1], [ry0, ry1], color=angle_color, lw=1.15, solid_capstyle="round", zorder=12)

    # Curved double-headed arc inside the angle
    arc_r = 0.36 if orientation == "vertical" else 0.44
    p_start = (arc_r * np.sin(-half_ang), vertex_y - arc_r * np.cos(half_ang))
    p_end = (arc_r * np.sin(half_ang), vertex_y - arc_r * np.cos(half_ang))
    rsx, rsy = rot(p_start[0], p_start[1])
    rex, rey = rot(p_end[0], p_end[1])
    rad_val = 0.28 if orientation == "vertical" else 0.24
    arrow = FancyArrowPatch(
        (rsx, rsy),
        (rex, rey),
        connectionstyle=f"arc3,rad={rad_val}",
        arrowstyle="<|-|>,head_length=2.8,head_width=1.7",
        color=angle_color,
        lw=1.0,
        mutation_scale=1.0,
        zorder=13,
    )
    ax_inset.add_patch(arrow)

    # Angle label placement
    if orientation == "vertical":
        lx, ly = 0.30, vertex_y - 0.14
        ax_inset.text(
            lx,
            ly,
            angle_label,
            color=angle_color,
            fontsize=13,
            ha="left",
            va="center",
            zorder=15,
        )
        ax_inset.set_xlim(-0.98, 0.98)
        ax_inset.set_ylim(-1.10, 1.38)
    else:
        lx, ly = vertex_y + 0.12, 0.0
        ax_inset.text(
            lx,
            ly,
            angle_label,
            color=angle_color,
            fontsize=13,
            ha="left",
            va="center",
            zorder=15,
        )
        ax_inset.set_xlim(-1.08, 1.56)
        ax_inset.set_ylim(-0.96, 0.96)


def main():
    # Detect theme/recolor mode
    has_palette_env = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    has_cmap_env = bool(os.environ.get("NMA_FIG_CMAP"))
    recolor_mode = has_palette_env or has_cmap_env

    if recolor_mode:
        if has_palette_env:
            pal = list(get_palette("auto"))
        else:
            cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
            pal = [mcolors.to_hex(cmap(v)) for v in (0.15, 0.72, 0.45, 0.85)]
        blue_line = pal[0]
        blue_face = pal[0]
        grey_line = pal[1]
        grey_face = pal[1]
        header_face = _blend_with_white(pal[0], alpha=0.22)
        alpha_y_color = pal[0]
        alpha_z_color = pal[1]
        sphere_face_y = _blend_with_white(pal[0], alpha=0.14)
        sphere_face_z = _blend_with_white(pal[1], alpha=0.14)
        fiber_color_y = _blend_with_white(pal[0], alpha=0.45)
        fiber_color_z = _blend_with_white(pal[1], alpha=0.45)
    else:
        # Exact colors faithful to the reference image & swatches
        blue_line = "#1EA0DC"
        blue_face = "#32A9E0"
        grey_line = "#8E9092"
        grey_face = "#9E9E9E"
        header_face = "#E7E7E7"
        alpha_y_color = "#2AA6DF"
        alpha_z_color = "#5E6062"
        sphere_face_y = "#ECECEC"
        sphere_face_z = "#ECECEC"
        fiber_color_y = "#B7B8B8"
        fiber_color_z = "#B7B8B8"

    edge_dark = "#2D2D2D"

    # Data digitized 1:1 from reference figure
    x_vals = np.array([1.0, 5.0, 10.0, 50.0, 100.0, 500.0, 1000.0])
    y_upper = np.array([100.0, 101.8, 104.5, 118.8, 121.8, 130.6, 135.8])  # alpha_y
    y_lower = np.array([90.0, 86.8, 83.2, 59.5, 45.8, 21.0, 13.0])        # alpha_z

    # Figure geometry matching reference 520x542 (ar = 0.959)
    fig = plt.figure(figsize=(5.2, 5.42), dpi=240, facecolor="#FFFFFF")

    # Main plot axes (nearly square)
    left, bottom, width, height = 0.305, 0.255, 0.610, 0.592
    ax = fig.add_axes([left, bottom, width, height], facecolor="#FFFFFF")

    # Header rectangle box ("角度") aligned strictly above the plot box
    header_gap = 0.015
    header_h = 0.078
    ax_hdr = fig.add_axes([left, bottom + height + header_gap, width, header_h])
    ax_hdr.set_xlim(0, 1)
    ax_hdr.set_ylim(0, 1)
    ax_hdr.axis("off")
    hdr_rect = Rectangle(
        (0.0, 0.0),
        1.0,
        1.0,
        facecolor=header_face,
        edgecolor=edge_dark,
        linewidth=1.0,
        clip_on=False,
    )
    ax_hdr.add_patch(hdr_rect)
    ax_hdr.text(
        0.5,
        0.48,
        "角度",
        fontsize=14.5,
        fontweight="normal",
        color="#1A1A1A",
        ha="center",
        va="center",
    )

    # Panel letter 'd' at top-left
    fig.text(
        0.045,
        bottom + height + header_gap + header_h * 0.42,
        "d",
        fontsize=24,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="center",
    )

    # Plot curves with dark-outlined circular markers (unclipped at x=1 and x=1000)
    ax.plot(
        x_vals,
        y_upper,
        color=blue_line,
        linewidth=1.9,
        linestyle="-",
        marker="o",
        markersize=6.2,
        markerfacecolor=blue_face,
        markeredgecolor=edge_dark,
        markeredgewidth=0.75,
        clip_on=False,
        zorder=8,
    )
    ax.plot(
        x_vals,
        y_lower,
        color=grey_line,
        linewidth=1.9,
        linestyle="-",
        marker="o",
        markersize=6.2,
        markerfacecolor=grey_face,
        markeredgecolor=edge_dark,
        markeredgewidth=0.75,
        clip_on=False,
        zorder=7,
    )

    # Scales, limits, ticks
    ax.set_xscale("log")
    ax.set_xlim(1.0, 1000.0)
    ax.set_ylim(0.0, 140.0)

    ax.set_xticks([1.0, 10.0, 100.0, 1000.0])
    ax.set_xticklabels([r"$10^0$", r"$10^1$", r"$10^2$", r"$10^3$"], fontsize=13, color="#1A1A1A")
    ax.xaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10), numticks=10))
    ax.xaxis.set_minor_formatter(plt.NullFormatter())

    ax.set_yticks([0, 40, 80, 120])
    ax.set_yticklabels(["0", "40", "80", "120"], fontsize=13, color="#1A1A1A")

    ax.tick_params(
        axis="x",
        which="major",
        direction="in",
        length=5.5,
        width=0.95,
        pad=7,
        top=False,
        bottom=True,
        colors=edge_dark,
    )
    ax.tick_params(
        axis="x",
        which="minor",
        direction="in",
        length=3.2,
        width=0.8,
        top=False,
        bottom=True,
        colors=edge_dark,
    )
    ax.tick_params(
        axis="y",
        which="major",
        direction="in",
        length=5.5,
        width=0.95,
        pad=7,
        left=True,
        right=False,
        colors=edge_dark,
    )

    for spine in ax.spines.values():
        spine.set_color(edge_dark)
        spine.set_linewidth(1.0)

    # Axis labels (desensitized Chinese terminology)
    ax.set_ylabel("极向张角\n(°)", fontsize=14, color="#1A1A1A", labelpad=10, linespacing=1.25)
    ax.set_xlabel(
        "压缩系数,\n" + r"$k$ (pN $\mu$m$^{-1}$)",
        fontsize=14,
        color="#1A1A1A",
        labelpad=10,
        linespacing=1.25,
    )

    # Inset schematic 1: upper-right vertical bundle (alpha_y)
    ins_y_rect = [
        left + 0.515 * width,
        bottom + 0.375 * height,
        0.475 * width,
        0.465 * height,
    ]
    ax_ins_y = fig.add_axes(ins_y_rect, facecolor="none", zorder=5)
    _draw_bundle_schematic(
        ax_ins_y,
        orientation="vertical",
        angle_color=alpha_y_color,
        fiber_color=fiber_color_y,
        sphere_face=sphere_face_y,
        sphere_edge=("#7A7A7A" if recolor_mode else "#9E9E9E"),
        angle_label=r"$\alpha_y$",
        angle_deg=96.0,
        n_fibers=15,
        n_spheres=11,
        recolor=recolor_mode,
    )

    # Inset schematic 2: lower-left horizontal bundle (alpha_z)
    ins_z_rect = [
        left + 0.045 * width,
        bottom + 0.078 * height,
        0.485 * width,
        0.315 * height,
    ]
    ax_ins_z = fig.add_axes(ins_z_rect, facecolor="none", zorder=5)
    _draw_bundle_schematic(
        ax_ins_z,
        orientation="horizontal",
        angle_color=alpha_z_color,
        fiber_color=fiber_color_z,
        sphere_face=sphere_face_z,
        sphere_edge=("#7A7A7A" if recolor_mode else "#9E9E9E"),
        angle_label=r"$\alpha_z$",
        angle_deg=44.0,
        n_fibers=13,
        n_spheres=11,
        recolor=recolor_mode,
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
