# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.colors import LightSource
from matplotlib.collections import LineCollection
from mpl_toolkits.mplot3d import proj3d
import numpy as np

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


def _resolve_cmap_and_arrow_color():
    """Return (colormap, arrow_color) respecting recolor environment hooks."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        arrow_color = "#F0DC38"
        if env_pal or env_custom:
            pal = get_palette("auto")
            if len(pal) >= 2:
                arrow_color = pal[-1]
        return cmap, arrow_color

    if env_pal or env_custom:
        pal = get_palette("auto")
        stops = pal[: min(len(pal), 7)] if len(pal) >= 2 else ["#214970", "#F2F4F5", "#B45347"]
        cmap = LinearSegmentedColormap.from_list("nma_custom_q", stops, N=256)
        arrow_color = pal[2] if len(pal) >= 3 else "#F0DC38"
        return cmap, arrow_color

    # Exact source-matched diverging blue-white-crimson palette for committor q in [0, 1]
    colors = [
        (0.00, "#053061"),
        (0.16, "#154B82"),
        (0.32, "#4080B8"),
        (0.45, "#B7D0DF"),
        (0.50, "#ECECEC"),
        (0.56, "#DFC4B8"),
        (0.68, "#CD7E64"),
        (0.82, "#B4473A"),
        (0.93, "#811A24"),
        (1.00, "#5B0717"),
    ]
    cmap = LinearSegmentedColormap.from_list("source_rdbu_q", colors, N=256)
    return cmap, "#ECE138"


def _surface_model(nu=160, nv=140):
    """Build a smooth 3D double-well free-energy landscape with committor field q."""
    u = np.linspace(0.0, 1.0, nu)
    v = np.linspace(0.0, 1.0, nv)
    U, V = np.meshgrid(u, v)

    # Organic slight curvature along x so left edge stands nearly vertical
    X = -1.0 + 2.0 * U + 0.04 * (1.0 - U) * V
    Y = -1.0 + 2.0 * V

    # Smooth double-well free-energy landscape with crisp rounded bottom & right lip
    ridge_peak = 1.56 * np.exp(-((U - 0.0) / 0.48) ** 2 - ((V - 1.0) / 0.60) ** 2)
    left_wall = 0.26 * (V ** 1.1) * ((1.0 - U) ** 1.3)
    basin_b = -1.16 * np.exp(-((U - 0.26) / 0.36) ** 2 - ((V - 0.06) / 0.45) ** 2)
    basin_a = -0.30 * np.exp(-((U - 0.66) / 0.38) ** 2 - ((V - 0.62) / 0.38) ** 2)
    right_sweep = 0.78 * (U ** 1.65) * ((1.0 - V) ** 1.45)
    back_right = 0.46 * (U ** 1.25) * (V ** 1.25)
    front_mid_lift = 0.30 * (U ** 1.4) * np.exp(-((V - 0.32) / 0.40) ** 2)

    Z = (
        0.10
        + ridge_peak
        + left_wall
        + basin_b
        + basin_a
        + right_sweep
        + back_right
        + front_mid_lift
    )

    # Committor field q(U, V) in [0, 1]:
    # - Back-left peak (U=0, V=1) ~ 0.46 (grey-white)
    # - Basin A (upper-right) ~ 0.00..0.10 (deep blue)
    # - Basin B (lower-left/front) ~ 0.85..1.00 (rich red -> deep burgundy floor)
    # - Front-right lip (U=1.0, V=0.0) ~ 0.34..0.44 (pale blue-white)
    s = 1.06 * (1.0 - U) - 0.88 * V + 0.08
    saddle_bend = 0.44 * np.exp(-((U - 0.50) / 0.36) ** 2 - ((V - 0.16) / 0.32) ** 2)
    peak_pin = -0.14 * np.exp(-((U - 0.0) / 0.34) ** 2 - ((V - 1.0) / 0.34) ** 2)
    lip_cool = -0.36 * (U ** 1.85) * ((1.0 - V) ** 1.75)
    b_boost = 0.38 * np.exp(-((U - 0.24) / 0.36) ** 2 - ((V - 0.08) / 0.36) ** 2)
    a_boost = -0.32 * np.exp(-((U - 0.72) / 0.38) ** 2 - ((V - 0.72) / 0.40) ** 2)

    raw = s + saddle_bend + peak_pin + lip_cool + b_boost + a_boost
    q = 1.0 / (1.0 + np.exp(-3.25 * raw))
    q = (q - q.min()) / (q.max() - q.min())
    q = np.clip(q, 0.0, 1.0)

    return X, Y, Z, q


def _cubic_bezier(pts, n=80):
    """Evaluate a cubic Bezier curve defined by 4 control points (N=4, 2)."""
    t = np.linspace(0.0, 1.0, n)[:, None]
    p0, p1, p2, p3 = [np.asarray(p, dtype=float) for p in pts]
    curve = (
        ((1 - t) ** 3) * p0
        + 3 * ((1 - t) ** 2) * t * p1
        + 3 * (1 - t) * (t ** 2) * p2
        + (t ** 3) * p3
    )
    return curve


def _draw_gradient_arrow(ax, ctrl_pts, base_color, lw=3.0, head_size=13.0,
                         alpha_start=0.22, alpha_end=0.98, z=10):
    """Draw a smooth Bezier trajectory with fading tail and crisp arrowhead."""
    curve = _cubic_bezier(ctrl_pts, n=90)
    # Stop line slightly before tip so arrowhead overlaps seamlessly
    body = curve[:-3]
    pts = body.reshape(-1, 1, 2)
    segs = np.concatenate([pts[:-1], pts[1:]], axis=1)

    rgb = np.array(matplotlib.colors.to_rgb(base_color))
    # Slightly warmer/muted at tail, vibrant yellow at head
    tail_rgb = 0.65 * rgb + 0.35 * np.array([0.82, 0.74, 0.48])
    n_seg = len(segs)
    alphas = np.linspace(alpha_start, alpha_end, n_seg)
    colors = np.zeros((n_seg, 4))
    for i in range(n_seg):
        frac = i / max(n_seg - 1, 1)
        c = (1.0 - frac) * tail_rgb + frac * rgb
        colors[i, :3] = c
        colors[i, 3] = alphas[i]

    lc = LineCollection(segs, colors=colors, linewidths=lw, capstyle="round",
                        joinstyle="round", zorder=z)
    ax.add_collection(lc)

    # Subtle crisp arrowhead at curve end
    p_tail = curve[-7]
    p_tip = curve[-1]
    arrow = patches.FancyArrowPatch(
        tuple(p_tail),
        tuple(p_tip),
        arrowstyle="-|>,head_length=0.58,head_width=0.34",
        mutation_scale=head_size * 1.35,
        color=(*rgb, alpha_end),
        linewidth=0.0,
        zorder=z + 1,
        shrinkA=0,
        shrinkB=0,
    )
    ax.add_patch(arrow)


def _draw_surface_arrows(ax_ov, arrow_color):
    """Draw 6 curved sampling trajectories descending into Basin B or entering Basin A."""
    # Coordinates in normalized figure space [0, 1] x [0, 1] flush on the 3D surface
    arrows = [
        # 1. Upper-left ridge -> down-left into Basin B flank
        ([(0.340, 0.542), (0.292, 0.535), (0.275, 0.482), (0.272, 0.418)], 2.6, 10.5, 0.34, 0.96),
        # 2. Mid-left saddle -> S-curve down-left into Basin B
        ([(0.365, 0.478), (0.316, 0.460), (0.334, 0.385), (0.292, 0.328)], 2.8, 11.0, 0.36, 0.97),
        # 3. Center saddle -> deep S-curve down into Basin B floor
        ([(0.415, 0.418), (0.358, 0.380), (0.402, 0.292), (0.342, 0.244)], 2.8, 11.0, 0.38, 0.98),
        # 4. Right-front flank -> gentle S-curve down-left staying inside Basin B red slope
        ([(0.456, 0.402), (0.426, 0.356), (0.462, 0.320), (0.392, 0.262)], 2.8, 11.0, 0.36, 0.97),
        # 5. Upper saddle -> swooping right & slightly up into Basin A blue valley
        ([(0.362, 0.518), (0.412, 0.556), (0.440, 0.408), (0.506, 0.448)], 2.9, 11.5, 0.40, 0.99),
        # 6. Lower-right pale lip -> curling up-left inside pale-blue/white lip
        ([(0.522, 0.418), (0.554, 0.432), (0.562, 0.472), (0.522, 0.474)], 2.7, 10.5, 0.46, 0.98),
    ]
    for ctrl, lw, hs, a0, a1 in arrows:
        _draw_gradient_arrow(
            ax_ov, ctrl, arrow_color, lw=lw, head_size=hs,
            alpha_start=a0, alpha_end=a1, z=10
        )


def build_figure(out_png: Path):
    cmap, arrow_color = _resolve_cmap_and_arrow_color()

    # Exact target aspect ratio: 479 x 423 (AR = 1.1324)
    fig = plt.figure(figsize=(4.79, 4.23), facecolor="#FFFFFF")

    # 3D axes shifted left so left edge aligns at x~0.235 and all 6 arrows sit inside surface
    ax = fig.add_axes([0.055, 0.09, 0.735, 0.74], projection="3d", facecolor="none")
    ax.set_proj_type("ortho")

    X, Y, Z, q = _surface_model(nu=170, nv=150)

    # Gentle directional shading keeping colors luminous (avoid crushing dark red/blue to black)
    ls = LightSource(azdeg=295, altdeg=52)
    face_rgb = cmap(q)[:, :, :3]
    intens = ls.hillshade(Z, vert_exag=0.30)
    shade_factor = 0.84 + 0.24 * intens
    shaded = np.clip(face_rgb * shade_factor[:, :, None], 0.0, 1.0)
    fc_quad = 0.25 * (shaded[:-1, :-1] + shaded[1:, :-1] + shaded[:-1, 1:] + shaded[1:, 1:])
    facecolors = np.ones((fc_quad.shape[0], fc_quad.shape[1], 4))
    facecolors[:, :, :3] = fc_quad

    surf = ax.plot_surface(
        X, Y, Z,
        facecolors=facecolors,
        rstride=1, cstride=1,
        linewidth=0.0,
        edgecolor="none",
        antialiased=False,
        shade=False,
    )
    surf.set_rasterized(True)

    # Match exact sculptural viewing angle: nearly straight-on vertical left edge with slight tilt
    ax.view_init(elev=22, azim=-89)
    ax.set_xlim(-1.05, 1.08)
    ax.set_ylim(-1.05, 1.05)
    ax.set_zlim(-1.15, 2.05)
    ax.set_box_aspect((1.12, 1.05, 1.25))
    ax.set_axis_off()

    # Overlay axes spanning exact figure [0, 1] x [0, 1] for crisp labels, arrows & border lock
    ax_ov = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="none")
    ax_ov.set_xlim(0.0, 1.0)
    ax_ov.set_ylim(0.0, 1.0)
    ax_ov.set_axis_off()

    # Invisible near-white perimeter frame to lock exact aspect ratio under bbox_inches="tight"
    border_lock = patches.Rectangle(
        (0.002, 0.002), 0.996, 0.996,
        fill=False, edgecolor="#FEFEFE", linewidth=0.5, zorder=0
    )
    ax_ov.add_patch(border_lock)

    # Draw the 6 smooth yellow curved sampling trajectories on the surface
    _draw_surface_arrows(ax_ov, arrow_color)

    # Panel label 'd' (bold sans-serif, top-left)
    ax_ov.text(
        0.082, 0.916, "d",
        fontsize=19.0, fontweight="bold", color="#000000",
        ha="left", va="top", zorder=20
    )

    # Localized Chinese title (weight='normal' avoids font-weight fallback warning)
    ax_ov.text(
        0.432, 0.870, "采样策略",
        fontsize=14.0, fontweight="normal", color="#111111",
        ha="center", va="center", zorder=20
    )

    # Annotations positioned cleanly with generous whitespace around surface edges
    ax_ov.text(
        0.232, 0.768, r"$q \approx 0.5$",
        fontsize=12.8, color="#111111",
        ha="center", va="center", zorder=20
    )
    ax_ov.text(
        0.678, 0.618, "势阱 A",
        fontsize=12.8, color="#111111",
        ha="center", va="center", zorder=20
    )
    ax_ov.text(
        0.356, 0.145, "势阱 B",
        fontsize=12.8, color="#111111",
        ha="center", va="center", zorder=20
    )

    # Narrow vertical colorbar on the right with ticks 0 and 1 and label q above
    cax = fig.add_axes([0.818, 0.365, 0.032, 0.228])
    sm = plt.cm.ScalarMappable(norm=Normalize(vmin=0.0, vmax=1.0), cmap=cmap)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical")
    cb.set_ticks([0.0, 1.0])
    cb.set_ticklabels(["0", "1"])
    cb.ax.tick_params(axis="y", direction="out", length=4.5, width=0.9, pad=5, labelsize=12.2, colors="#111111")
    for sp in cb.ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#111111")
        sp.set_linewidth(0.9)
    cb.outline.set_edgecolor("#111111")
    cb.outline.set_linewidth(0.9)

    ax_ov.text(
        0.834, 0.632, r"$q$",
        fontsize=13.5, color="#111111",
        ha="center", va="center", zorder=20
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
