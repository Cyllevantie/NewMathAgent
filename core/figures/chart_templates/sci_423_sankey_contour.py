import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, PathPatch, Polygon
from matplotlib.path import Path as MplPath
from matplotlib.tri import Triangulation
import numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def build_default_cmap():
    """Recreate the Science Advances seismic velocity diverging colormap (400-4000 m/s)."""
    stops = [
        (0.00, "#760516"),
        (0.10, "#A91D2A"),
        (0.18, "#C6383C"),
        (0.26, "#DB8063"),
        (0.36, "#EABE8E"),
        (0.45, "#F6EED1"),
        (0.51, "#EEF4F5"),
        (0.62, "#A8DAF8"),
        (0.75, "#64B1F7"),
        (0.88, "#2958ED"),
        (1.00, "#130BC2"),
    ]
    return LinearSegmentedColormap.from_list("velocity_ref", stops, N=512)


def make_surface_interpolator():
    """Surface topography and 20 sensor node coordinates in [0, 100] x [0, 100] plot coordinates."""
    dots = np.array([
        [2.7, 80.5],
        [6.8, 79.8],
        [11.9, 79.1],
        [17.0, 74.8],
        [22.0, 71.3],
        [27.0, 69.5],
        [32.2, 63.2],
        [37.0, 55.8],
        [42.0, 48.5],
        [47.0, 40.5],
        [52.6, 30.0],
        [58.5, 22.3],
        [62.5, 29.8],
        [67.7, 39.6],
        [72.7, 48.0],
        [77.6, 55.8],
        [82.5, 61.3],
        [87.6, 64.8],
        [92.6, 66.6],
        [97.6, 67.7],
    ], dtype=float)
    ctrl_x = np.concatenate([[0.0], dots[:, 0], [100.0]])
    ctrl_y = np.concatenate([[80.0], dots[:, 1], [67.9]])
    interp = PchipInterpolator(ctrl_x, ctrl_y)
    return interp, dots


def velocity_field(x, y, surf_fn):
    """Smooth subsurface seismic velocity field (m/s) reproducing the reference cross-section."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    ys = surf_fn(np.clip(x, 0.0, 100.0))
    depth = np.maximum(0.0, ys - y)

    # Regolith thickness profile along the ridge-valley-ridge transect.
    # Thicker on the left ridge (~13.5 units), pinching out toward the stream,
    # thinner along the right ridge (~5.5-9.5 units).
    left_thick = 13.5 * np.exp(-((np.maximum(0.0, x)) / 62.0) ** 2.2)
    left_dip = 2.6 * np.exp(-((x - 43.2) / 6.8) ** 2)
    right_thick = 5.2 + 4.8 * np.exp(-((x - 79.0) / 9.0) ** 2)
    blend = 0.5 * (1.0 + np.tanh((x - 58.0) / 4.2))
    h_reg = (1.0 - blend) * (left_thick + left_dip) + blend * right_thick

    # Sharply suppress the surface low-velocity layer right inside the stream trough
    valley_mask = 1.0 - 0.94 * np.exp(-(np.abs(x - 58.2) / 9.4) ** 3.2)
    h_eff = np.maximum(0.45, h_reg * valley_mask)

    # Rich vertical gradient through regolith (~480 -> ~1300 -> ~2250 m/s)
    d_norm = depth / h_eff
    v_shallow = 480.0 + 1900.0 * (1.0 - np.exp(-0.56 * (d_norm ** 1.32)))

    # Gentler increase through deeper fractured bedrock (~2250 -> ~2850 m/s)
    v_deep_add = 460.0 * (1.0 - np.exp(-0.048 * np.maximum(0.0, depth - 0.9 * h_eff)))

    # Broad subtle velocity variations matching left & right flanks
    right_lobe = 240.0 * np.exp(-((x - 82.0) / 14.5) ** 2 - ((y - 16.0) / 22.0) ** 2)
    right_low = -160.0 * np.exp(-((x - 99.0) / 11.0) ** 2 - ((y - 14.0) / 22.0) ** 2)
    left_low = -210.0 * np.exp(-((x - 24.0) / 16.0) ** 2 - ((y - 25.0) / 11.0) ** 2)
    left_bot_blue = 260.0 * np.exp(-((x - 8.0) / 22.0) ** 2 - ((y - 5.0) / 18.0) ** 2)

    # Deep high-velocity fresh bedrock dome beneath the valley bottom
    dx_dome = (x - 58.6) / 16.0
    dy_dome = (y - 1.5) / 18.8
    r_dome = np.sqrt(dx_dome ** 2 + dy_dome ** 2)
    v_dome = 1780.0 * np.exp(-(r_dome ** 2.6))

    # Slight velocity boost directly under the stream channel so water bed is pale-blue/white
    stream_boost = 980.0 * np.exp(-(np.abs(x - 58.2) / 9.2) ** 2.8) * np.exp(-(depth / 12.0) ** 1.5)

    v = v_shallow + v_deep_add + right_lobe + right_low + left_low + left_bot_blue + v_dome + stream_boost
    return np.clip(v, 400.0, 4000.0)


def build_subsurface_mesh(surf_fn, seed=42):
    """Build a crisp unstructured triangular mesh clipped strictly beneath the surface."""
    rng = np.random.default_rng(seed)

    # Hex-like jittered interior points
    dx, dy = 2.65, 2.85
    pts = []
    ys_grid = np.arange(0.0, 82.0, dy)
    for row_idx, y0 in enumerate(ys_grid):
        offset = 0.5 * dx if (row_idx % 2 == 1) else 0.0
        xs_grid = np.arange(0.0, 100.5, dx) + offset
        for x0 in xs_grid:
            if x0 <= 0.6 or x0 >= 99.4 or y0 <= 0.6:
                continue
            xj = x0 + rng.uniform(-0.78, 0.78)
            yj = y0 + rng.uniform(-0.78, 0.78)
            if 0.4 < xj < 99.6 and 0.4 < yj < surf_fn(xj) - 0.9:
                pts.append([xj, yj])

    # Boundary points along top surface, bottom, left, right
    xs_top = np.linspace(0.0, 100.0, 56)
    for x0 in xs_top:
        pts.append([x0, float(surf_fn(x0))])

    xs_bot = np.linspace(0.0, 100.0, 40)
    for x0 in xs_bot:
        pts.append([x0, 0.0])

    ys_left = np.linspace(2.0, float(surf_fn(0.0)) - 2.0, 28)
    for y0 in ys_left:
        pts.append([0.0, y0])

    ys_right = np.linspace(2.0, float(surf_fn(100.0)) - 2.0, 24)
    for y0 in ys_right:
        pts.append([100.0, y0])

    pts = np.asarray(pts, dtype=float)
    tri = Triangulation(pts[:, 0], pts[:, 1])

    # Mask triangles whose centroid is above the topography line
    xc = pts[tri.triangles, 0].mean(axis=1)
    yc = pts[tri.triangles, 1].mean(axis=1)
    mask = yc > surf_fn(np.clip(xc, 0.0, 100.0)) - 0.08
    tri.set_mask(mask)

    return tri, xc, yc


def tapered_arrow_polygon(centerline_pts, half_widths, head_len=6.2, head_half_w=5.0, n_samples=120):
    """Build a smooth closed polygon for a curved tapered arrow with a crisp head."""
    cl = np.asarray(centerline_pts, dtype=float)
    hw_ctrl = np.asarray(half_widths, dtype=float)

    diffs = np.diff(cl, axis=0)
    seg_len = np.hypot(diffs[:, 0], diffs[:, 1])
    s = np.concatenate([[0.0], np.cumsum(seg_len)])
    s_norm = s / s[-1]

    cs_x = CubicSpline(s_norm, cl[:, 0])
    cs_y = CubicSpline(s_norm, cl[:, 1])
    cs_w = PchipInterpolator(s_norm, hw_ctrl)

    total_len = s[-1]
    u_body_end = max(0.05, 1.0 - head_len / total_len)
    u = np.linspace(0.0, u_body_end, n_samples)

    bx = cs_x(u)
    by = cs_y(u)
    bw = cs_w(u)

    dx = cs_x(u, 1)
    dy = cs_y(u, 1)
    mag = np.hypot(dx, dy)
    nx = -dy / mag
    ny = dx / mag

    upper = np.column_stack([bx + nx * bw, by + ny * bw])
    lower = np.column_stack([bx - nx * bw, by - ny * bw])[::-1]

    # Arrowhead geometry aligned with end tangent
    tx_e = cs_x(u_body_end, 1)
    ty_e = cs_y(u_body_end, 1)
    tm = np.hypot(tx_e, ty_e)
    tx_e, ty_e = tx_e / tm, ty_e / tm
    nx_e, ny_e = -ty_e, tx_e

    base_x, base_y = float(cs_x(u_body_end)), float(cs_y(u_body_end))
    tip_x = float(cs_x(1.0))
    tip_y = float(cs_y(1.0))

    head_upper = np.array([[base_x + nx_e * head_half_w, base_y + ny_e * head_half_w]])
    head_tip = np.array([[tip_x, tip_y]])
    head_lower = np.array([[base_x - nx_e * head_half_w, base_y - ny_e * head_half_w]])

    return np.vstack([upper, head_upper, head_tip, head_lower, lower])


def rounded_ribbon_polygon(centerline_pts, half_widths, n_samples=90, n_cap=16):
    """Build a smooth closed ribbon polygon with a rounded tail cap."""
    cl = np.asarray(centerline_pts, dtype=float)
    hw_ctrl = np.asarray(half_widths, dtype=float)

    diffs = np.diff(cl, axis=0)
    seg_len = np.hypot(diffs[:, 0], diffs[:, 1])
    s = np.concatenate([[0.0], np.cumsum(seg_len)])
    s_norm = s / s[-1]

    cs_x = CubicSpline(s_norm, cl[:, 0])
    cs_y = CubicSpline(s_norm, cl[:, 1])
    cs_w = PchipInterpolator(s_norm, hw_ctrl)

    u = np.linspace(0.0, 1.0, n_samples)
    bx, by, bw = cs_x(u), cs_y(u), cs_w(u)
    dx, dy = cs_x(u, 1), cs_y(u, 1)
    mag = np.hypot(dx, dy)
    nx, ny = -dy / mag, dx / mag

    upper = np.column_stack([bx + nx * bw, by + ny * bw])
    lower = np.column_stack([bx - nx * bw, by - ny * bw])[::-1]

    # Rounded start cap
    tx0, ty0 = dx[0] / mag[0], dy[0] / mag[0]
    nx0, ny0 = -ty0, tx0
    ang = np.linspace(-np.pi / 2, np.pi / 2, n_cap)
    cap_x = bx[0] + bw[0] * (np.sin(ang) * nx0 - np.cos(ang) * tx0) * 1.15
    cap_y = by[0] + bw[0] * (np.sin(ang) * ny0 - np.cos(ang) * ty0) * 1.15
    cap = np.column_stack([cap_x, cap_y])

    return np.vstack([upper, lower, cap])


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = (os.environ.get("NMA_FIG_PALETTE", "") + os.environ.get("NMA_FIG_CUSTOM_COLORS", "")).strip()

    cmap = plt.get_cmap(cmap_env) if cmap_env else build_default_cmap()
    if pal_env:
        pal = get_palette("auto")
        shallow_arrow_color = pal[1 % len(pal)]
        deep_arrow_color = pal[0 % len(pal)]
        stream_text_color = pal[3 % len(pal)]
        water_color = pal[2 % len(pal)]
    else:
        shallow_arrow_color = "#7BC9F5"
        deep_arrow_color = "#CD4528"
        stream_text_color = "#3A7297"
        water_color = "#B7DCF8"

    fig = plt.figure(figsize=(7.98, 5.66), facecolor="#FFFFFF")

    # Main cross-section axes matching exact original box aspect (~2.17:1)
    ax = fig.add_axes([0.073, 0.268, 0.854, 0.548])
    ax.set_xlim(0.0, 100.0)
    ax.set_ylim(0.0, 100.0)
    ax.set_facecolor("#FFFFFF")
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#1A1A1A")
        spine.set_linewidth(0.95)

    surf_fn, dots = make_surface_interpolator()

    # 1. Stream water body in the central V-valley (drawn behind arrows & surface dots)
    water_y = 29.8
    xs_w = np.linspace(51.0, 63.0, 120)
    ys_w = surf_fn(xs_w)
    in_water = ys_w <= water_y + 0.05
    xw = xs_w[in_water]
    yw = ys_w[in_water]
    water_poly = np.vstack([[xw[0], water_y], np.column_stack([xw, yw]), [xw[-1], water_y]])
    ax.add_patch(Polygon(water_poly, closed=True, facecolor=water_color, edgecolor="none", zorder=1))

    # 2. Triangulated subsurface velocity field
    tri, xc, yc = build_subsurface_mesh(surf_fn, seed=17)
    rng = np.random.default_rng(2026)
    v_tri = velocity_field(xc, yc, surf_fn) + rng.normal(0.0, 32.0, size=xc.shape)
    v_tri = np.clip(v_tri, 400.0, 4000.0)

    tpc = ax.tripcolor(
        tri,
        facecolors=v_tri,
        cmap=cmap,
        vmin=400.0,
        vmax=4000.0,
        shading="flat",
        edgecolors="face",
        linewidth=0.35,
        antialiased=True,
        zorder=2,
    )

    # 3. Clean smooth black contour lines for layer boundaries (regolith & fresh bedrock)
    gx = np.linspace(0.0, 100.0, 360)
    gy = np.linspace(0.0, 82.0, 260)
    GX, GY = np.meshgrid(gx, gy)
    VG = velocity_field(GX, GY, surf_fn)
    VG = np.where(GY <= surf_fn(GX), VG, np.nan)

    # Subtle lower/regolith contour (~1180 m/s) and deep fresh-bedrock contour (~3100 m/s)
    # Match exact smooth appearance of the two main black curves in the reference
    ax.contour(GX, GY, VG, levels=[1250.0], colors=["#111111"], linewidths=1.15, zorder=4)
    ax.contour(GX, GY, VG, levels=[3110.0], colors=["#111111"], linewidths=1.15, zorder=4)

    # 4. Crisp black surface topography line & 20 sensor node dots
    xs_line = np.linspace(0.0, 100.0, 500)
    ys_line = surf_fn(xs_line)
    ax.plot(xs_line, ys_line, color="#111111", linewidth=1.1, zorder=5)
    ax.scatter(dots[:, 0], dots[:, 1], s=18, color="#0D0D0D", edgecolors="none", zorder=6)

    # 5. Stylized shallow blue flow arrow (left hillslope -> stream)
    blue_cl = [
        [10.3, 72.5],
        [18.2, 65.2],
        [29.5, 54.7],
        [41.5, 44.2],
        [50.2, 36.2],
        [56.2, 30.8],
    ]
    blue_hw = [0.22, 0.95, 1.38, 1.58, 1.65, 1.72]
    blue_poly = tapered_arrow_polygon(blue_cl, blue_hw, head_len=6.6, head_half_w=5.0)
    ax.add_patch(Polygon(blue_poly, closed=True, facecolor=shallow_arrow_color, edgecolor="none", zorder=7))

    # 6. Stylized deep double-branched burnt orange-red flow arrow (fractured bedrock -> stream)
    upper_br_cl = [
        [12.0, 34.4],
        [18.5, 30.0],
        [28.0, 26.8],
        [39.0, 26.1],
        [49.5, 27.6],
    ]
    upper_br_hw = [2.45, 1.75, 1.15, 0.88, 0.78]
    upper_br_poly = rounded_ribbon_polygon(upper_br_cl, upper_br_hw)
    ax.add_patch(Polygon(upper_br_poly, closed=True, facecolor=deep_arrow_color, edgecolor="none", zorder=7))

    lower_br_cl = [
        [14.4, 12.8],
        [24.2, 15.8],
        [34.5, 19.9],
        [44.0, 24.4],
        [51.0, 27.8],
    ]
    lower_br_hw = [2.40, 1.75, 1.25, 0.92, 0.78]
    lower_br_poly = rounded_ribbon_polygon(lower_br_cl, lower_br_hw)
    ax.add_patch(Polygon(lower_br_poly, closed=True, facecolor=deep_arrow_color, edgecolor="none", zorder=7))

    # Combined stem and arrowhead converging at the valley bottom
    stem_cl = [
        [44.0, 25.8],
        [50.0, 27.6],
        [54.8, 28.8],
        [59.2, 29.8],
    ]
    stem_hw = [0.65, 1.05, 1.28, 1.38]
    stem_poly = tapered_arrow_polygon(stem_cl, stem_hw, head_len=5.5, head_half_w=4.0)
    ax.add_patch(Polygon(stem_poly, closed=True, facecolor=deep_arrow_color, edgecolor="none", zorder=7))

    # 7. Numbered solid black circular badges ① and ②
    for bx, by, num in [(4.8, 75.0, "1"), (4.8, 16.5, "2")]:
        # Compensate ellipse for axes aspect (~2.17:1) so badges are perfect circles
        ax.plot(bx, by, marker="o", markersize=12.5, color="#0B0B0B", zorder=9, clip_on=False)
        ax.text(
            bx, by, num,
            color="#FFFFFF", fontsize=8.0, fontweight="bold",
            ha="center", va="center", zorder=10,
        )

    # 8. Localized text labels (clean hierarchy, zero overlap)
    ax.text(
        20.5, 62.5, "风化层",
        color="#0B0B0B", fontsize=15.0, fontweight="bold",
        ha="center", va="center", zorder=10,
    )
    ax.text(
        18.8, 21.8, "裂隙\n基岩",
        color="#0B0B0B", fontsize=13.5, fontweight="bold",
        ha="center", va="center", linespacing=1.18, zorder=10,
    )
    ax.text(
        60.2, 48.2, "溪流径流",
        color=stream_text_color, fontsize=14.5, fontweight="bold",
        ha="center", va="center", zorder=10,
    )
    ax.text(
        58.5, 10.6, "新鲜\n基岩",
        color="#FFFFFF", fontsize=14.0, fontweight="bold",
        ha="center", va="center", linespacing=1.12, zorder=10,
    )

    # 9. Horizontal colorbar aligned strictly with main plot box
    cax = fig.add_axes([0.073, 0.168, 0.854, 0.047])
    cbar = fig.colorbar(tpc, cax=cax, orientation="horizontal")
    cbar.set_ticks([400, 1300, 2200, 3100, 4000])
    cbar.set_ticklabels(["400", "1300", "2200", "3100", "4000"])
    cax.tick_params(axis="x", which="major", direction="out", length=3.8, width=0.85, pad=4.0, labelsize=11.0, colors="#1A1A1A")
    cbar.outline.set_edgecolor("#1A1A1A")
    cbar.outline.set_linewidth(0.85)
    cax.set_xlabel("波速 (m s$^{-1}$)", fontsize=13.5, fontweight="bold", labelpad=7.0, color="#111111")

    # 10. Panel label "D" at top-left matching original position
    fig.text(0.076, 0.868, "D", fontsize=16.5, fontweight="bold", color="#0B0B0B", ha="left", va="bottom")

    # Keep outer aspect ratio tight and exact to 798x566 (1.41)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
