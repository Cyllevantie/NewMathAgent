import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgb, to_hex
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, PathPatch, Polygon
from matplotlib.path import Path as MplPath
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend(c1, c2, t):
    r1, g1, b1 = to_rgb(c1)
    r2, g2, b2 = to_rgb(c2)
    return (r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t)


def _get_colors():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    is_recolor = bool(env_pal or env_cmap)

    if not is_recolor:
        surf_cmap = LinearSegmentedColormap.from_list(
            "paraboloid_glass",
            [
                (0.00, "#3D77A8"),
                (0.16, "#5C91BC"),
                (0.35, "#8AB4D3"),
                (0.55, "#BBD6E9"),
                (0.76, "#E3F2FA"),
                (0.90, "#CBE2F1"),
                (1.00, "#99C2DF"),
            ],
        )
        return {
            "is_recolor": False,
            "surf_cmap": surf_cmap,
            "pb_text": "#EF4136",
            "phi_text": "#BE1E2D",
            "panel_letter": "#000000",
            "title_blue": "#005FA7",
            "dark_blue": "#004F91",
            "ring_front": "#4F95C9",
            "ring_back": "#7EB4DB",
            "dash_vert": "#8EC2E2",
            "dash_plane": "#92C6E5",
            "rim_edge": "#26323C",
            "sphere_dark": "#1E5F9B",
            "sphere_mid": "#4E98CE",
            "sphere_hi": "#B7E0F9",
        }

    pal = get_palette("auto")
    if len(pal) < 4:
        pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
    c0, c1, c2, c3 = pal[0], pal[1], pal[2], pal[3]

    if env_cmap:
        base_cmap = plt.get_cmap(env_cmap)
    else:
        base_cmap = LinearSegmentedColormap.from_list(
            "recolor_surf",
            [_blend(c3, "#000000", 0.2), c3, c1, _blend(c1, "#FFFFFF", 0.45), c2],
        )

    return {
        "is_recolor": True,
        "surf_cmap": base_cmap,
        "pb_text": c0,
        "phi_text": to_hex(_blend(c0, "#200000", 0.25)),
        "panel_letter": "#111111",
        "title_blue": c3,
        "dark_blue": to_hex(_blend(c3, "#000000", 0.2)),
        "ring_front": c1,
        "ring_back": to_hex(_blend(c1, "#FFFFFF", 0.32)),
        "dash_vert": to_hex(_blend(c1, "#FFFFFF", 0.38)),
        "dash_plane": to_hex(_blend(c1, "#FFFFFF", 0.40)),
        "rim_edge": to_hex(_blend(c3, "#000000", 0.45)),
        "sphere_dark": to_hex(_blend(c0, "#000000", 0.28)),
        "sphere_mid": c0,
        "sphere_hi": to_hex(_blend(c0, "#FFFFFF", 0.65)),
    }


def _paraboloid_outline(xc, y_top, R_base, y_rim, b_rim, n_side=240, n_bot=240):
    """Build closed silhouette polygon for a tilted inverted paraboloid."""
    k = (y_top - y_rim) / (R_base ** 2)
    # Left silhouette ascending from (-R_base, y_rim) to apex (0, y_top)
    x_left = np.linspace(-R_base, 0.0, n_side)
    y_left = y_top - k * (x_left ** 2)
    # Right silhouette descending from apex (0, y_top) to (+R_base, y_rim)
    x_right = np.linspace(0.0, R_base, n_side)[1:]
    y_right = y_top - k * (x_right ** 2)
    # Bottom front elliptic rim arc from +R_base (theta=0) through -pi/2 to -R_base (-pi)
    ang = np.linspace(0.0, -np.pi, n_bot)[1:-1]
    x_bot = R_base * np.cos(ang)
    y_bot = y_rim + b_rim * np.sin(ang)

    xs = xc + np.concatenate([x_left, x_right, x_bot])
    ys = np.concatenate([y_left, y_right, y_bot])
    return np.column_stack([xs, ys]), k


def _draw_shaded_sphere(ax, cx, cy, rx, ry, colors, zorder=20):
    """Draw a smooth 3D shaded sphere inside an axis with slight aspect scaling."""
    n = 140
    xg = np.linspace(-1.0, 1.0, n)
    yg = np.linspace(-1.0, 1.0, n)
    XX, YY = np.meshgrid(xg, yg)
    rr = XX ** 2 + YY ** 2
    inside = rr <= 1.0
    ZZ = np.sqrt(np.clip(1.0 - rr, 0.0, 1.0))

    # Light source upper-left-front
    lx, ly, lz = -0.35, 0.45, 0.82
    lnorm = np.sqrt(lx ** 2 + ly ** 2 + lz ** 2)
    lx, ly, lz = lx / lnorm, ly / lnorm, lz / lnorm
    diff = np.clip(XX * lx + YY * ly + ZZ * lz, 0.0, 1.0)
    spec = np.power(np.clip(ZZ * 0.88 - XX * 0.25 + YY * 0.35, 0.0, 1.0), 10.0)

    c_dark = np.array(to_rgb(colors["sphere_dark"]))
    c_mid = np.array(to_rgb(colors["sphere_mid"]))
    c_hi = np.array(to_rgb(colors["sphere_hi"]))

    rgb = (
        c_dark[None, None, :] * (1.0 - diff[..., None]) * 0.75
        + c_mid[None, None, :] * (0.25 + 0.75 * diff[..., None])
    )
    rgb = rgb * (1.0 - 0.75 * spec[..., None]) + c_hi[None, None, :] * (0.75 * spec[..., None])
    rgb = np.clip(rgb, 0.0, 1.0)

    rgba = np.zeros((n, n, 4), dtype=float)
    rgba[..., :3] = rgb
    rgba[..., 3] = np.where(inside, 1.0, 0.0)

    clip_patch = Ellipse((cx, cy), width=2.0 * rx, height=2.0 * ry, facecolor="none", edgecolor="none")
    ax.add_patch(clip_patch)
    im = ax.imshow(
        rgba,
        origin="lower",
        extent=[cx - rx, cx + rx, cy - ry, cy + ry],
        aspect="auto",
        interpolation="bilinear",
        zorder=zorder,
    )
    im.set_clip_path(clip_patch)

    rim = Ellipse(
        (cx, cy),
        width=2.0 * rx,
        height=2.0 * ry,
        facecolor="none",
        edgecolor=colors["sphere_dark"],
        linewidth=0.75,
        zorder=zorder + 1,
    )
    ax.add_patch(rim)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    colors = _get_colors()

    # Exact reference aspect ratio: 730 x 688 -> AR = 1.061
    fig = plt.figure(figsize=(7.30, 6.88), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_axis_off()
    fig.patch.set_facecolor("#FFFFFF")
    # Invisible corner anchors to preserve exact outer whitespace margins under bbox_inches="tight"
    ax.plot([0.002, 0.998], [0.002, 0.998], linestyle="none", marker=".", markersize=0.5, color="#FFFFFF")

    # Core geometric parameters (aligned to reference measurements)
    xc = 0.528
    y_top = 0.783
    R_base = 0.258
    y_rim = 0.422
    b_rim = 0.124

    outline_xy, k_parab = _paraboloid_outline(xc, y_top, R_base, y_rim, b_rim)
    dome_patch = Polygon(outline_xy, closed=True, facecolor="none", edgecolor="none", zorder=3)
    ax.add_patch(dome_patch)

    # Bottom projection plane center & concentric ellipses
    y_plane = 0.178
    plane_aspect = 0.515  # b / a on Q=1 plane
    radii = [0.096, 0.162, 0.228]

    # Surface contour ellipses positioned so left/right tips kiss the paraboloid silhouette
    ring_specs = [
        (radii[0], 0.724, 0.032),
        (radii[1], 0.635, 0.056),
        (radii[2], 0.494, 0.096),
    ]

    # 1. Back halves of dashed vertical projection lines & back arcs of surface rings
    theta_back = np.linspace(0.0, np.pi, 200)
    theta_front = np.linspace(np.pi, 2.0 * np.pi, 200)

    # Back halves of contour rings (behind the translucent glass dome)
    for r, yc_r, b_r in ring_specs:
        ax.plot(
            xc + r * np.cos(theta_back),
            yc_r + b_r * np.sin(theta_back),
            color=colors["ring_back"],
            linewidth=1.15,
            alpha=0.72,
            zorder=2,
        )

    # 2. Vertical dashed projection lines from left/right tangents of all 3 rings down to plane
    for r, yc_r, _b_r in ring_specs:
        for side in (-1.0, 1.0):
            x_line = xc + side * r
            ax.plot(
                [x_line, x_line],
                [y_plane, yc_r],
                color=colors["dash_vert"],
                linewidth=1.15,
                linestyle=(0, (6, 4.5)),
                zorder=5,
                alpha=0.88,
            )

    # 3. Bottom Q=1 concentric dashed ellipses
    theta_full = np.linspace(0.0, 2.0 * np.pi, 360)
    for r in radii:
        ax.plot(
            xc + r * np.cos(theta_full),
            y_plane + (r * plane_aspect) * np.sin(theta_full),
            color=colors["dash_plane"],
            linewidth=1.15,
            linestyle=(0, (6, 4.5)),
            zorder=4,
            alpha=0.92,
        )

    # 4. Translucent glass-shaded paraboloid surface
    nx, ny = 480, 480
    x_min, x_max = xc - R_base - 0.01, xc + R_base + 0.01
    y_min, y_max = y_rim - b_rim - 0.01, y_top + 0.01
    gx = np.linspace(x_min, x_max, nx)
    gy = np.linspace(y_min, y_max, ny)
    GX, GY = np.meshgrid(gx, gy)

    # Normalized horizontal position u in [-1, 1] relative to local paraboloid half-width
    dy_apex = np.maximum(y_top - GY, 1e-4)
    w_sil = np.sqrt(dy_apex / k_parab)
    w_local = np.minimum(w_sil, R_base)
    u = np.clip((GX - xc) / np.maximum(w_local, 1e-4), -1.0, 1.0)

    # Height normalization v in [0, 1] (0 bottom, 1 apex)
    v = np.clip((GY - (y_rim - b_rim)) / (y_top - (y_rim - b_rim)), 0.0, 1.0)

    # Smooth lighting profile matching the Nature glass shading:
    # dark blue on left edge, silky bright highlight near u=+0.45, slightly cooler far right
    shade_t = 0.50 + 0.50 * u
    # Subtle dome lightness gradient (brighter toward top apex)
    if not colors["is_recolor"]:
        shade_t = np.clip(0.86 * shade_t + 0.22 * (v ** 0.85) - 0.05, 0.0, 1.0)
        rgba = colors["surf_cmap"](shade_t)
        # Subtle mid-height translucent veil matching reference layered highlight
        front_band = np.clip((GY - 0.30) / 0.14, 0.0, 1.0) * np.clip((0.50 - GY) / 0.08, 0.0, 1.0)
        # Slight crisp soft-tint variation right at the lower contour band
        step_band = np.where(GY > 0.455, 0.04, 0.0)
        rgba[..., :3] = np.clip(rgba[..., :3] * (1.0 - step_band[..., None]) + np.array([0.88, 0.94, 0.98]) * step_band[..., None], 0.0, 1.0)
        rgba[..., :3] = np.clip(rgba[..., :3] * (1.0 - 0.06 * front_band[..., None]) + np.array([0.92, 0.96, 1.00]) * (0.06 * front_band[..., None]), 0.0, 1.0)
        # Alpha slightly translucent so back ring arcs softly hint through
        rgba[..., 3] = 0.88
    else:
        shade_t = np.clip(0.85 * shade_t + 0.20 * v, 0.05, 0.95)
        rgba = colors["surf_cmap"](shade_t)
        rgba[..., 3] = 0.90

    im = ax.imshow(
        rgba,
        origin="lower",
        extent=[x_min, x_max, y_min, y_max],
        aspect="auto",
        interpolation="bilinear",
        zorder=6,
    )
    im.set_clip_path(dome_patch)

    # 5. Subtle internal sheen along back contour arcs visible through glass
    for r, yc_r, b_r in ring_specs:
        ax.plot(
            xc + r * np.cos(theta_back),
            yc_r + b_r * np.sin(theta_back),
            color=colors["ring_front"],
            linewidth=0.95,
            alpha=0.52,
            zorder=7,
        )

    # 6. Front solid arcs of the 3 concentric contour rings
    for r, yc_r, b_r in ring_specs:
        ax.plot(
            xc + r * np.cos(theta_front),
            yc_r + b_r * np.sin(theta_front),
            color=colors["ring_front"],
            linewidth=1.35,
            zorder=9,
        )

    # 7. Paraboloid crisp silhouette outline
    outline_edge = Polygon(
        outline_xy,
        closed=True,
        facecolor="none",
        edgecolor=colors["rim_edge"],
        linewidth=0.90,
        zorder=10,
    )
    ax.add_patch(outline_edge)

    # 8. Slight vertical dashed lines inside the glass (upper segment above base rim)
    for r, yc_r, _b_r in ring_specs:
        for side in (-1.0, 1.0):
            x_line = xc + side * r
            # Compute bottom rim y at this x
            y_rim_at_x = y_rim - b_rim * np.sqrt(max(1.0 - (r / R_base) ** 2, 0.0))
            ax.plot(
                [x_line, x_line],
                [y_rim_at_x, yc_r],
                color=colors["dash_vert"],
                linewidth=0.95,
                linestyle=(0, (5.5, 4.5)),
                alpha=0.55,
                zorder=8,
            )

    # 9. Radial double-headed arrows on bottom Q=1 plane
    # 14 evenly spaced azimuth angles (horizontal at 0°/180°, symmetric flanking pair around 90°/270°)
    n_angles = 14
    angles = np.linspace(0.0, 2.0 * np.pi, n_angles, endpoint=False)
    for ang in angles:
        ca, sa = np.cos(ang), np.sin(ang)
        for r in radii:
            r_in = r - 0.023
            r_out = r + 0.023
            p1 = (xc + r_in * ca, y_plane + (r_in * plane_aspect) * sa)
            p2 = (xc + r_out * ca, y_plane + (r_out * plane_aspect) * sa)
            arrow = FancyArrowPatch(
                p1,
                p2,
                arrowstyle="<|-|>,head_length=2.4,head_width=1.25",
                color=colors["dark_blue"],
                linewidth=0.95,
                mutation_scale=1.0,
                shrinkA=0.0,
                shrinkB=0.0,
                zorder=11,
            )
            ax.add_patch(arrow)

    # 10. Blue 3D singularity sphere at the paraboloid apex
    _draw_shaded_sphere(ax, cx=xc, cy=0.777, rx=0.0175, ry=0.0185, colors=colors, zorder=15)

    # 11. 3D coordinate axes triad (ω, k_x, k_y) on the right
    ox, oy = 0.806, 0.525
    # ω axis (straight up)
    ax.add_patch(
        FancyArrowPatch(
            (ox, oy), (ox, oy + 0.095),
            arrowstyle="-|>,head_length=5.0,head_width=3.0",
            color=colors["dark_blue"], linewidth=1.35,
            mutation_scale=1.15, shrinkA=0.0, shrinkB=0.0, zorder=14,
        )
    )
    # k_y axis (up-right diagonal)
    ax.add_patch(
        FancyArrowPatch(
            (ox, oy), (ox + 0.068, oy + 0.068),
            arrowstyle="-|>,head_length=5.0,head_width=3.0",
            color=colors["dark_blue"], linewidth=1.35,
            mutation_scale=1.15, shrinkA=0.0, shrinkB=0.0, zorder=14,
        )
    )
    # k_x axis (down-right shallow)
    ax.add_patch(
        FancyArrowPatch(
            (ox, oy), (ox + 0.095, oy - 0.036),
            arrowstyle="-|>,head_length=5.0,head_width=3.0",
            color=colors["dark_blue"], linewidth=1.35,
            mutation_scale=1.15, shrinkA=0.0, shrinkB=0.0, zorder=14,
        )
    )

    ax.text(ox, oy + 0.114, r"$\omega$", color=colors["dark_blue"], fontsize=16.5, ha="center", va="center", zorder=15)
    ax.text(ox + 0.081, oy + 0.081, r"$k_y$", color=colors["dark_blue"], fontsize=16.5, ha="left", va="center", zorder=15)
    ax.text(ox + 0.102, oy - 0.043, r"$k_x$", color=colors["dark_blue"], fontsize=16.5, ha="left", va="center", zorder=15)

    # 12. Localized Chinese titles & annotations
    ax.text(0.342, 0.920, "几何相位", color=colors["pb_text"], fontsize=17.5, ha="center", va="center")
    ax.text(0.835, 0.922, r"$\phi \approx \pm 2\theta$", color=colors["phi_text"], fontsize=18.5, ha="center", va="center")
    ax.text(0.066, 0.850, "c", color=colors["panel_letter"], fontsize=19, fontweight="bold", ha="center", va="center")
    ax.text(0.110, 0.802, "动量空间\n拓扑分布", color=colors["title_blue"], fontsize=17.5, ha="left", va="center", linespacing=1.22)
    ax.text(0.616, 0.776, "拓扑奇点", color=colors["title_blue"], fontsize=17.5, ha="left", va="center")
    ax.text(0.844, 0.172, r"$Q = 1$", color=colors["dark_blue"], fontsize=16.5, ha="center", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
