# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle
from matplotlib.ticker import MultipleLocator
import numpy as np
from scipy.ndimage import gaussian_filter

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


def _resolve_colormap_and_accents():
    """Return continuous colormap plus accent colors supporting recolor env vars."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    default_stops = [
        (0.00, "#EF931A"),
        (0.14, "#F5BE1B"),
        (0.24, "#EAE028"),
        (0.36, "#B9D22F"),
        (0.50, "#6EBC32"),
        (0.64, "#5FB278"),
        (0.76, "#4AAFC0"),
        (0.88, "#349AD6"),
        (1.00, "#2D8CD1"),
    ]

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        acc_edge = cmap(0.92)
        peak_fill = cmap(0.25)
        peak_edge = cmap(0.02)
        return cmap, acc_edge, peak_fill, peak_edge

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            colors = pal[: min(len(pal), 7)]
        else:
            colors = [pal[0], "#F5F5F5", pal[-1]]
        cmap = LinearSegmentedColormap.from_list("nma_recolor_div", colors, N=256)
        acc_edge = pal[0]
        peak_fill = pal[min(2, len(pal) - 1)]
        peak_edge = pal[min(1, len(pal) - 1)]
        return cmap, acc_edge, peak_fill, peak_edge

    cmap = LinearSegmentedColormap.from_list("ref_tomography", default_stops, N=256)
    return cmap, "#1E5AA8", "#FFE600", "#E0261F"


def _add_gauss(field, X, Y, cx, cy, sx, sy, amp, angle_deg=0.0):
    """Add an oriented 2D Gaussian anomaly."""
    dx = X - cx
    dy = Y - cy
    if angle_deg != 0.0:
        th = np.deg2rad(angle_deg)
        ct, st = np.cos(th), np.sin(th)
        rx = ct * dx + st * dy
        ry = -st * dx + ct * dy
    else:
        rx, ry = dx, dy
    field += amp * np.exp(-0.5 * ((rx / sx) ** 2 + (ry / sy) ** 2))


def _build_velocity_field(x, y):
    """Synthesize a smooth 2D relative perturbation field matching reference geometry."""
    X, Y = np.meshgrid(x, y)
    rng = np.random.default_rng(858)

    # Gentle background stratification (~0.0 to +0.5% overall greenish tone)
    F = (
        0.18
        + 0.14 * np.cos(2.0 * np.pi * Y / 680.0)
        - 0.10 * np.exp(-((Y - 300.0) / 110.0) ** 2)
        + 0.16 * np.exp(-((Y - 760.0) / 90.0) ** 2)
    )

    # 1. Shallow low-velocity cap (0-40 km, west of trench x~2020)
    shallow_mask = 1.0 / (1.0 + np.exp((X - 1960.0) / 60.0))
    shallow_depth = np.exp(-((Y - 15.0) / 18.0) ** 2)
    F += -3.20 * shallow_mask * shallow_depth

    # Slight gap right near x=1140 peak and x=1700
    _add_gauss(F, X, Y, 1140, 12, 52, 16, 0.70)
    _add_gauss(F, X, Y, 240, 15, 130, 17, -0.45)
    _add_gauss(F, X, Y, 1520, 16, 180, 18, -0.55)

    # 2. Sub-lithospheric cool green-teal layer (40-75 km)
    _add_gauss(F, X, Y, 580, 58, 340, 26, 0.85)
    _add_gauss(F, X, Y, 1300, 58, 220, 24, 0.65)
    _add_gauss(F, X, Y, 100, 55, 140, 22, 0.90)

    # 3. Strong upper-mantle low-velocity orange anomalies (80-185 km)
    low_blobs = [
        (175, 128, 135, 36, -2.95, 0.0),
        (510, 122, 115, 34, -0.95, 0.0),
        (885, 132, 95, 38, -2.95, -5.0),
        (985, 128, 62, 30, -1.75, 8.0),
        (1455, 132, 125, 42, -3.15, -4.0),
        (1605, 108, 68, 26, -1.90, -12.0),
        # Mid-depth yellow-orange extensions
        (955, 242, 150, 28, -1.45, 0.0),
        (760, 220, 85, 26, -0.65, 0.0),
        (1495, 382, 62, 42, -2.35, -10.0),
        (1145, 350, 58, 25, -1.30, -8.0),
        (1060, 362, 95, 24, -0.95, 0.0),
        # Right of slab: prominent orange vertical corridor (x~2050-2220, y~100-390)
        (2145, 148, 82, 48, -2.55, 10.0),
        (2210, 118, 65, 32, -2.20, -10.0),
        (2135, 268, 72, 62, -2.75, 6.0),
        (2145, 368, 68, 42, -2.05, -8.0),
        (2065, 315, 48, 45, -1.45, 12.0),
        # Prominent orange anomaly inside MTZ (x~1460, y~585)
        (1465, 585, 72, 62, -2.85, -5.0),
        (1430, 535, 55, 38, -1.65, 8.0),
        (1535, 610, 48, 40, -1.35, 0.0),
        # Subtle warm stripes in mid-lower mantle
        (1320, 845, 140, 42, -0.95, 0.0),
        (1590, 775, 95, 48, -0.85, 0.0),
        (1655, 835, 120, 38, -0.80, 0.0),
        (2110, 840, 170, 35, -0.65, 0.0),
        (2440, 365, 85, 40, -0.85, 0.0),
        (2530, 505, 85, 42, -0.75, 0.0),
        (1100, 915, 125, 32, -0.45, 0.0),
        (2560, 855, 95, 35, -0.55, 0.0),
    ]
    for cx, cy, sx, sy, amp, ang in low_blobs:
        _add_gauss(F, X, Y, cx, cy, sx, sy, amp, ang)

    # 4. Prominent subducting slab dipping from trench (2020, 75) down-left to (1580, 495)
    slab_nodes = [
        (2050, 72, 72, 27, 2.35, -24.0),
        (1975, 110, 62, 27, 2.15, -32.0),
        (1900, 172, 54, 29, 2.10, -38.0),
        (1820, 240, 50, 32, 2.25, -40.0),
        (1755, 312, 52, 34, 2.45, -36.0),
        (1685, 396, 56, 36, 2.05, -32.0),
        (1615, 468, 58, 36, 1.40, -26.0),
        (1560, 505, 46, 32, 0.75, -18.0),
    ]
    for cx, cy, sx, sy, amp, ang in slab_nodes:
        _add_gauss(F, X, Y, cx, cy, sx, sy, amp, ang)

    # 5. Stagnant high-velocity slab in MTZ (x~420-1360, y~585-645)
    high_blobs = [
        (610, 610, 165, 30, 1.45, 0.0),
        (985, 618, 195, 32, 1.85, 2.0),
        (1240, 598, 115, 34, 1.95, -6.0),
        (1275, 520, 56, 30, 1.15, -12.0),
        # Lower mantle horizontal blue bands (725-775 km)
        (455, 748, 160, 28, 1.55, 0.0),
        (785, 750, 200, 32, 2.10, 0.0),
        (1005, 752, 105, 26, 1.35, 0.0),
        (1940, 746, 155, 30, 1.55, 0.0),
        (2250, 742, 210, 32, 2.05, 0.0),
        (2535, 738, 155, 34, 2.10, -4.0),
        # Secondary left/mid cyan-green cool features
        (345, 240, 175, 34, 1.15, -2.0),
        (185, 228, 110, 32, 0.85, 0.0),
        (105, 480, 110, 48, 0.90, 0.0),
        (315, 495, 125, 42, 0.72, 0.0),
        (1145, 195, 115, 30, 1.05, 0.0),
        (1340, 325, 95, 38, 0.85, 0.0),
        (1320, 230, 82, 30, 0.80, 0.0),
        (2385, 235, 125, 38, 0.95, 0.0),
        (2595, 255, 115, 42, 1.15, 0.0),
        (2320, 565, 110, 48, 0.95, 0.0),
        (2580, 618, 120, 40, 1.25, 0.0),
        (1820, 618, 110, 36, 1.10, 0.0),
        (1960, 588, 95, 35, 0.85, 0.0),
        (340, 895, 145, 35, 0.55, 0.0),
        (1870, 888, 135, 36, 0.65, 0.0),
        (2305, 912, 145, 38, 0.55, 0.0),
        (170, 965, 165, 32, 0.45, 0.0),
    ]
    for cx, cy, sx, sy, amp, ang in high_blobs:
        _add_gauss(F, X, Y, cx, cy, sx, sy, amp, ang)

    # Subtle anisotropic low-amplitude tomographic texture (horizontally elongated)
    noise_raw = rng.standard_normal(F.shape)
    noise_mid = gaussian_filter(noise_raw, sigma=(4.5, 14.0))
    noise_mid = noise_mid / (np.std(noise_mid) + 1e-8) * 0.24
    noise_fine = gaussian_filter(rng.standard_normal(F.shape), sigma=(2.2, 6.0))
    noise_fine = noise_fine / (np.std(noise_fine) + 1e-8) * 0.09
    F = F + noise_mid + noise_fine

    # Final soft tomographic smoothing preserving sharp shallow cap transition
    F_deep = gaussian_filter(F, sigma=(3.0, 4.5))
    blend = np.clip((Y - 45.0) / 35.0, 0.0, 1.0)
    F = (1.0 - blend) * gaussian_filter(F, sigma=(1.2, 2.8)) + blend * F_deep

    return np.clip(F, -3.0, 3.0)


def _generate_event_points():
    """Generate shallow and dipping event clusters matching the reference scatter."""
    rng = np.random.default_rng(20260858)
    pts_x, pts_y = [], []

    # Isolated shallow background points
    bg_pts = [
        (42, 25), (140, 18), (156, 17), (450, 19), (572, 14),
        (948, 22), (1088, 36), (1736, 19), (1772, 16), (2225, 16), (2242, 22),
    ]
    for bx, by in bg_pts:
        pts_x.append(bx)
        pts_y.append(by)

    # Shallow dense trench cluster (x~1800-2220, y~8-36)
    xs_sh = rng.uniform(1805, 2205, 85)
    ys_sh = 11.0 + np.abs(rng.normal(0.0, 10.5, 85))
    mask_sh = xs_sh < 1980
    ys_sh[mask_sh] += rng.uniform(0.0, 12.0, int(mask_sh.sum()))
    pts_x.extend(xs_sh)
    pts_y.extend(np.clip(ys_sh, 7.0, 44.0))

    # Dense dipping Wadati-Benioff band along top edge of slab
    t = rng.uniform(0.0, 1.0, 118) ** 0.88
    cx = 2015.0 - 255.0 * t + 18.0 * np.sin(np.pi * t)
    cy = 24.0 + 215.0 * t
    perp_std = 11.0 + 10.0 * t
    pts_x.extend(cx + rng.normal(0.0, perp_std * 1.15, len(t)))
    pts_y.extend(cy + rng.normal(0.0, perp_std * 0.72, len(t)))

    # A couple deeper edge dots along slab surface
    pts_x.extend([1742, 1768, 1785, 1805, 1818, 1852])
    pts_y.extend([250, 240, 225, 212, 224, 188])

    return np.asarray(pts_x), np.asarray(pts_y)


def _draw_figure(out_png: Path):
    cmap, acc_edge, peak_fill, peak_edge = _resolve_colormap_and_accents()

    # Exact aspect ratio 1695 x 803 (AR = 2.1108)
    fig = plt.figure(figsize=(10.554, 5.0), dpi=240, facecolor="#FFFFFF")

    # Invisible corner anchors to prevent bbox_inches="tight" from shifting aspect ratio
    fig.add_artist(
        Rectangle((0.0, 0.0), 0.001, 0.001, transform=fig.transFigure,
                  facecolor="#FFFFFF", edgecolor="none", zorder=-10)
    )
    fig.add_artist(
        Rectangle((0.999, 0.999), 0.001, 0.001, transform=fig.transFigure,
                  facecolor="#FFFFFF", edgecolor="none", zorder=-10)
    )

    # Axes geometry matched precisely to reference image
    ax = fig.add_axes([0.116, 0.145, 0.757, 0.678])
    cax = fig.add_axes([0.886, 0.145, 0.0155, 0.678])

    # Build continuous field
    nx, ny = 540, 240
    x = np.linspace(0.0, 2700.0, nx)
    y = np.linspace(0.0, 1000.0, ny)
    field = _build_velocity_field(x, y)

    im = ax.imshow(
        field,
        extent=[0.0, 2700.0, 1000.0, 0.0],
        origin="upper",
        aspect="auto",
        cmap=cmap,
        vmin=-3.0,
        vmax=3.0,
        interpolation="bicubic",
        zorder=1,
    )

    # Two horizontal dashed discontinuity interfaces (410 km and 660 km)
    xd = np.linspace(0.0, 2700.0, 600)
    y410 = (
        410.0
        + 17.0 * np.exp(-((xd - 1150.0) / 105.0) ** 2)
        - 4.5 * np.exp(-((xd - 1315.0) / 55.0) ** 2)
    )
    y660 = (
        660.0
        + 40.0 * np.exp(-((xd - 1110.0) / 235.0) ** 2)
        - 5.0 * np.exp(-((xd - 1510.0) / 70.0) ** 2)
    )
    ax.plot(xd, y410, color="#111111", linestyle=(0, (4.2, 2.5)), linewidth=0.95, zorder=3)
    ax.plot(xd, y660, color="#111111", linestyle=(0, (4.2, 2.5)), linewidth=0.95, zorder=3)

    # White dotted anomaly outline (around x=840-1220, y=325-372)
    cx_poly = np.array([
        840, 862, 910, 965, 1030, 1085, 1138, 1185, 1218, 1214,
        1178, 1122, 1055, 985, 915, 860, 840,
    ], dtype=float)
    cy_poly = np.array([
        355, 344, 344, 349, 346, 336, 322, 330, 352, 366,
        373, 374, 371, 368, 369, 365, 355,
    ], dtype=float)
    ax.plot(cx_poly, cy_poly, color="#FFFFFF", linestyle=(0, (1.8, 1.4)), linewidth=0.95, zorder=4)

    # Thin white arrow pointing to the dotted contour
    arr = FancyArrowPatch(
        (824, 422), (898, 373),
        arrowstyle="-|>", mutation_scale=7.5,
        color="#FFFFFF", linewidth=0.85, zorder=5,
    )
    ax.add_patch(arr)

    # White circular event markers with dark edges
    pts_x, pts_y = _generate_event_points()
    ax.scatter(
        pts_x, pts_y,
        s=15.0, facecolor="#FFFFFF", edgecolor="#222222",
        linewidth=0.55, zorder=6, clip_on=True,
    )

    # Surface station inverted triangles (blue outline, white fill)
    station_xs = [6, 680, 1350, 2020, 2694]
    ax.scatter(
        station_xs, np.full(len(station_xs), 10.0),
        marker="v", s=46.0, facecolor="#FFFFFF",
        edgecolor=acc_edge, linewidth=1.45, zorder=7, clip_on=False,
    )

    # Iconic surface peak marker (truncated cone + drifting plume dots) above y=0
    cone = Polygon(
        [(1100, 0), (1180, 0), (1151, -50), (1129, -50)],
        closed=True, facecolor=peak_fill, edgecolor=peak_edge,
        linewidth=1.15, clip_on=False, zorder=8,
    )
    ax.add_patch(cone)
    plume = [
        (1147, -62, 22.0),
        (1162, -71, 13.0),
        (1176, -78, 9.5),
        (1188, -83, 6.5),
    ]
    for px, py, ps in plume:
        ax.scatter(
            [px], [py], s=ps, facecolor=peak_fill, edgecolor=peak_edge,
            linewidth=0.85, clip_on=False, zorder=8,
        )

    # In-plot & top-axis Chinese-localized, desensitized annotations
    ax.text(
        1012, -28, "主源区",
        ha="center", va="bottom", fontsize=10.8, fontweight="bold",
        color="#111111", clip_on=False, zorder=9,
    )
    ax.text(
        2330, -82, "特征组分 (%)",
        ha="center", va="bottom", fontsize=11.5, color="#111111",
        clip_on=False, zorder=9,
    )
    ax.text(
        30, 535, "过渡带",
        ha="left", va="center", fontsize=11.5, fontweight="bold",
        color="#FFFFFF", zorder=6,
    )
    ax.text(
        815, 456, "高扰动相区?",
        ha="center", va="center", fontsize=10.5, fontweight="bold",
        color="#FFFFFF", zorder=6,
    )
    ax.text(
        822, 608, "滞留高速带",
        ha="center", va="center", fontsize=10.5, fontweight="bold",
        color="#FFFFFF", zorder=6,
    )

    # Axes limits, ticks, labels, and crisp frame
    ax.set_xlim(0.0, 2700.0)
    ax.set_ylim(1000.0, 0.0)
    ax.set_xticks(np.arange(0, 2601, 200))
    ax.xaxis.set_minor_locator(MultipleLocator(100))
    ax.set_yticks(np.arange(0, 1001, 200))
    ax.yaxis.set_minor_locator(MultipleLocator(100))
    ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=0.95, labelsize=10.8, pad=4)
    ax.tick_params(axis="both", which="minor", direction="out", length=2.4, width=0.75)

    ax.set_xlabel("水平距离 (km)", fontsize=12.2, labelpad=7, color="#111111")
    ax.set_ylabel("深度 (km)", fontsize=12.2, labelpad=8, color="#111111")

    for spine in ax.spines.values():
        spine.set_linewidth(1.0)
        spine.set_color("#111111")

    # Colorbar matched precisely in height, ticks, and placement
    cb = fig.colorbar(im, cax=cax)
    cb.set_ticks(np.arange(-3, 4, 1))
    cb.ax.tick_params(direction="out", length=3.5, width=0.9, labelsize=10.8, pad=4)
    cb.outline.set_linewidth(0.95)
    cb.outline.set_edgecolor("#111111")
    cb.set_label(r"相对扰动 $\Delta V$ (%)", fontsize=11.8, labelpad=8, color="#111111")

    # Panel badge "B" top-left outside the main axes
    fig.text(
        0.071, 0.870, "B",
        ha="center", va="center", fontsize=12.8, fontweight="bold", color="#111111",
        bbox=dict(boxstyle="square,pad=0.14", facecolor="#FFFFFF", edgecolor="#111111", linewidth=1.0),
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    _draw_figure(out_png)


if __name__ == "__main__":
    main()
