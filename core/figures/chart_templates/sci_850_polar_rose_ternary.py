# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import Circle
import numpy as np
from scipy.stats import gaussian_kde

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


def _resolve_colors():
    has_disc = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_name:
        density_cmap = plt.get_cmap(cmap_name)
        c_top = density_cmap(0.18)
        c_left = density_cmap(0.58)
        c_right = density_cmap(0.86)
        curve_green = c_right
        curve_orange = c_left
        curve_blue = c_top
        dot_color = density_cmap(0.12)
        arrow_color = "#D62728"
        radial_gamma = 1.65
    elif has_disc:
        pal = get_palette("auto")
        if len(pal) < 5:
            pal = list(pal) + ["#2E5E8C", "#D97F3A", "#3D9A6B", "#7E57A6", "#B84A39"]
        c_top = pal[0]
        c_left = pal[1]
        c_right = pal[2]
        curve_green = pal[2]
        curve_orange = pal[1]
        curve_blue = pal[0]
        dot_color = pal[0]
        density_cmap = LinearSegmentedColormap.from_list(
            "recolor_density",
            [pal[0], "#B8C0C8", "#F1F1F1", pal[min(3, len(pal) - 1)], pal[min(4, len(pal) - 1)]],
        )
        arrow_color = pal[min(4, len(pal) - 1)]
        radial_gamma = 1.65
    else:
        # Exact colors matched to reference image and swatches
        c_top = "#A6B6FF"     # soft periwinkle blue (fades via #B6C0FC to white)
        c_left = "#FFCA93"    # soft warm peach-orange (fades via #FEDFBF to white)
        c_right = "#76DD72"   # soft vivid mint green (fades via #8BDE81/#B0EEAA/#D2EAD1)
        curve_green = "#0BA300"
        curve_orange = "#FA8732"
        curve_blue = "#3B7AF5"
        dot_color = "#3A547B"
        density_cmap = LinearSegmentedColormap.from_list(
            "polar_kde_ref",
            [
                (0.00, "#3A547B"),
                (0.20, "#496387"),
                (0.42, "#8092AB"),
                (0.58, "#C9CED2"),
                (0.69, "#EBEDED"),
                (0.80, "#F2C5A4"),
                (0.91, "#E28B5D"),
                (1.00, "#C9582D"),
            ],
        )
        arrow_color = "#E01A1A"
        radial_gamma = 2.05

    return {
        "sector_top": np.array(to_rgb(c_top)),
        "sector_left": np.array(to_rgb(c_left)),
        "sector_right": np.array(to_rgb(c_right)),
        "curve_green": curve_green,
        "curve_orange": curve_orange,
        "curve_blue": curve_blue,
        "dot_color": dot_color,
        "density_cmap": density_cmap,
        "arrow_color": arrow_color,
        "radial_gamma": radial_gamma,
    }


def _make_polar_bg(colors, n=420):
    xs = np.linspace(-1.0, 1.0, n)
    ys = np.linspace(-1.0, 1.0, n)
    xg, yg = np.meshgrid(xs, ys)
    r = np.hypot(xg, yg)
    theta = np.arctan2(yg, xg)

    # Three sector directions: 90 deg (top), 210 deg (bottom-left), 330 deg (bottom-right)
    a_top = np.deg2rad(90.0)
    a_left = np.deg2rad(210.0)
    a_right = np.deg2rad(330.0)

    w_top = np.maximum(0.0, np.cos(theta - a_top)) ** 1.35
    w_left = np.maximum(0.0, np.cos(theta - a_left)) ** 1.35
    w_right = np.maximum(0.0, np.cos(theta - a_right)) ** 1.35
    w_sum = w_top + w_left + w_right + 1e-12
    w_top /= w_sum
    w_left /= w_sum
    w_right /= w_sum

    rim_rgb = (
        w_top[..., None] * colors["sector_top"]
        + w_left[..., None] * colors["sector_left"]
        + w_right[..., None] * colors["sector_right"]
    )

    # Radial fade: pure white inside core, saturating smoothly toward outer edge
    t = np.clip((r - 0.16) / 0.84, 0.0, 1.0) ** colors["radial_gamma"]
    rgb = (1.0 - t[..., None]) * 1.0 + t[..., None] * rim_rgb
    alpha = np.where(r <= 1.0, 1.0, 0.0)
    rgba = np.dstack([np.clip(rgb, 0.0, 1.0), alpha])
    return rgba


def _sample_mixture(rng, components):
    """Sample 2D points from a list of (n, (mx, my), cov_matrix_or_std_angle)."""
    pts = []
    for comp in components:
        n, mean, sx, sy, ang_deg = comp
        ang = np.deg2rad(ang_deg)
        ca, sa = np.cos(ang), np.sin(ang)
        raw = rng.normal(0.0, 1.0, size=(n, 2))
        raw[:, 0] *= sx
        raw[:, 1] *= sy
        x = raw[:, 0] * ca - raw[:, 1] * sa + mean[0]
        y = raw[:, 0] * sa + raw[:, 1] * ca + mean[1]
        pts.append(np.column_stack([x, y]))
    arr = np.vstack(pts)
    # Softly clip points within polar disk radius 0.90
    rr = np.hypot(arr[:, 0], arr[:, 1])
    keep = rr < 0.86
    return arr[keep]


def _draw_ternary_panel(ax, bg_rgba, pts, colors, bw_factor=0.38, contour_min=0.11,
                        cyan_pt=(0.29, 0.16), yellow_pts=None):
    ax.set_xlim(-1.28, 1.28)
    ax.set_ylim(-1.28, 1.28)
    ax.set_aspect("equal")
    ax.axis("off")

    # Background polar gradient disk
    im = ax.imshow(
        bg_rgba,
        extent=(-1.0, 1.0, -1.0, 1.0),
        origin="lower",
        interpolation="bilinear",
        zorder=0,
    )
    clip_circ = Circle((0.0, 0.0), 1.0, transform=ax.transData)
    im.set_clip_path(clip_circ)

    # Outer scatter dots (gives crisp discrete rim of dark slate-blue dots)
    ax.scatter(
        pts[:, 0],
        pts[:, 1],
        s=19,
        color=colors["dot_color"],
        edgecolors="none",
        linewidths=0.0,
        alpha=0.98,
        zorder=2,
        rasterized=True,
    )

    # Smooth 2D KDE filled contours clipped tightly inside the low-density envelope
    kde = gaussian_kde(pts.T, bw_method=bw_factor)
    grid_n = 150
    gx = np.linspace(-0.92, 0.92, grid_n)
    gy = np.linspace(-0.92, 0.92, grid_n)
    xx, yy = np.meshgrid(gx, gy)
    zz = kde(np.vstack([xx.ravel(), yy.ravel()])).reshape(grid_n, grid_n)
    zmax = float(zz.max())
    if zmax > 0:
        zz_norm = zz / zmax
        levels = np.linspace(contour_min, 1.001, 28)
        cf = ax.contourf(
            xx,
            yy,
            zz_norm,
            levels=levels,
            cmap=colors["density_cmap"],
            vmin=0.0,
            vmax=1.0,
            antialiased=True,
            zorder=3,
        )
        # Clip contours to unit disk just in case
        for coll in cf.collections if hasattr(cf, "collections") else [cf]:
            coll.set_clip_path(clip_circ)

    # Three radial axes (90, 210, 330 deg) drawn ON TOP of cloud, matching reference
    tick_radii = (0.37, 0.74)
    tick_half = 0.044
    for deg in (90.0, 210.0, 330.0):
        ang = np.deg2rad(deg)
        dx, dy = np.cos(ang), np.sin(ang)
        px, py = -dy, dx  # perpendicular unit vector
        ax.plot([0.0, 1.0 * dx], [0.0, 1.0 * dy], color="#1A1A1A", lw=1.05, zorder=4, solid_capstyle="butt")
        for tr in tick_radii:
            cx, cy = tr * dx, tr * dy
            ax.plot(
                [cx - tick_half * px, cx + tick_half * px],
                [cy - tick_half * py, cy + tick_half * py],
                color="#1A1A1A",
                lw=1.05,
                zorder=4,
                solid_capstyle="butt",
            )

    # Axis labels (desensitized & localized)
    # Top axis label sits horizontally just right of the vertical axis near the upper rim
    ax.text(
        0.06,
        0.95,
        "通道 A",
        fontsize=10.2,
        color="#1A1A1A",
        ha="left",
        va="center",
        zorder=6,
    )
    # Bottom-left tangent label placed cleanly outside the rim
    ang_bl = np.deg2rad(210.0)
    ax.text(
        1.145 * np.cos(ang_bl),
        1.145 * np.sin(ang_bl),
        "通道 B",
        fontsize=10.2,
        color="#1A1A1A",
        ha="center",
        va="center",
        rotation=-60.0,
        rotation_mode="anchor",
        zorder=6,
    )
    # Bottom-right tangent label placed cleanly outside the rim
    ang_br = np.deg2rad(330.0)
    ax.text(
        1.145 * np.cos(ang_br),
        1.145 * np.sin(ang_br),
        "通道 C",
        fontsize=10.2,
        color="#1A1A1A",
        ha="center",
        va="center",
        rotation=60.0,
        rotation_mode="anchor",
        zorder=6,
    )

    # Reference cyan marker (consistent across all three polar plots)
    if cyan_pt is not None:
        ax.scatter(
            [cyan_pt[0]],
            [cyan_pt[1]],
            s=36,
            color="#00EEFF",
            edgecolors="none",
            zorder=5,
        )

    # Highlight yellow markers with black outline (bottom polar plot only)
    if yellow_pts:
        yx = [p[0] for p in yellow_pts]
        yy = [p[1] for p in yellow_pts]
        ax.scatter(
            yx,
            yy,
            s=52,
            color="#FFE600",
            edgecolors="#111111",
            linewidths=1.05,
            zorder=6,
        )


def _draw_selectivity_panel(ax, colors):
    x = np.linspace(0.0, 1.0, 300)
    # Three sigmoid response curves matching reference geometry
    y_green = 0.045 + 0.875 / (1.0 + np.exp(-15.5 * (x - 0.35)))
    y_orange = 0.032 + 0.875 / (1.0 + np.exp(-14.0 * (x - 0.85)))
    y_blue = 0.020 + 0.875 / (1.0 + np.exp(-13.8 * (x - 1.06)))

    ax.plot(x, y_blue, color=colors["curve_blue"], lw=2.6, solid_capstyle="round", zorder=2)
    ax.plot(x, y_orange, color=colors["curve_orange"], lw=2.6, solid_capstyle="round", zorder=3)
    ax.plot(x, y_green, color=colors["curve_green"], lw=2.6, solid_capstyle="round", zorder=4)

    # Double-headed vertical selectivity gap arrow
    x_arr = 0.74
    y_top = 0.045 + 0.875 / (1.0 + np.exp(-15.5 * (x_arr - 0.35))) - 0.022
    y_bot = 0.032 + 0.875 / (1.0 + np.exp(-14.0 * (x_arr - 0.85))) + 0.052
    ax.annotate(
        "",
        xy=(x_arr, y_top),
        xytext=(x_arr, y_bot),
        arrowprops=dict(
            arrowstyle="<->,head_width=0.22,head_length=0.35",
            color=colors["arrow_color"],
            lw=1.35,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=5,
    )

    ax.set_xlim(-0.03, 1.02)
    ax.set_ylim(-0.01, 0.99)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#222222")
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_color("#222222")
    ax.spines["bottom"].set_linewidth(0.95)

    ax.set_xlabel("输入强度", fontsize=11.0, labelpad=6, color="#1A1A1A")
    ax.set_ylabel("响应信号", fontsize=11.0, labelpad=6, color="#1A1A1A")
    ax.set_title("选择性分布", fontsize=11.8, pad=10, color="#1A1A1A")


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    rng = np.random.default_rng(202604)

    # Exact reference aspect ratio: 597 / 1874 = 0.31857
    fig = plt.figure(figsize=(3.60, 11.30), facecolor="#FFFFFF")

    # Invisible full-canvas white anchor points lock exact aspect ratio under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False, zorder=-10)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.axis("off")
    ax_anchor.scatter([0.002, 0.998], [0.002, 0.998], s=0.2, c="#FFFFFF", edgecolors="none")

    # Top panel label aligned closely above y-axis label
    fig.text(0.165, 0.968, "c", fontsize=15.0, fontweight="bold", color="#111111", ha="left", va="top")

    # Top selectivity curve panel
    ax_top = fig.add_axes([0.23, 0.822, 0.58, 0.112])
    _draw_selectivity_panel(ax_top, colors)

    # Shared polar background gradient disk
    bg_rgba = _make_polar_bg(colors, n=420)

    # Synthetic density clouds matching the 3 reference distributions
    # Panel 1 (top polar plot): compact cluster centered slightly right-up of origin
    pts1 = _sample_mixture(
        rng,
        [
            (1100, (0.09, 0.03), 0.085, 0.055, 18),
            (650, (0.06, 0.00), 0.12, 0.10, -10),
            (320, (0.20, 0.09), 0.095, 0.075, 25),
            (280, (0.02, -0.14), 0.085, 0.085, 10),
            (160, (-0.08, 0.05), 0.075, 0.085, -20),
        ],
    )

    # Panel 2 (middle polar plot): sharp peak at origin, broad fan into bottom-right / right sector
    pts2 = _sample_mixture(
        rng,
        [
            (950, (0.02, 0.02), 0.042, 0.052, 5),
            (580, (0.14, 0.04), 0.12, 0.10, 20),
            (460, (0.14, 0.22), 0.09, 0.095, -10),
            (480, (0.31, -0.02), 0.12, 0.13, -15),
            (240, (0.42, -0.16), 0.11, 0.09, -30),
            (180, (0.10, -0.22), 0.10, 0.10, 15),
            (70, (-0.18, -0.11), 0.07, 0.04, 30),
        ],
    )

    # Panel 3 (bottom polar plot): broad diagonally elongated cloud spanning lower-left to right
    pts3 = _sample_mixture(
        rng,
        [
            (1050, (0.08, 0.04), 0.15, 0.082, 16),
            (620, (-0.14, -0.08), 0.13, 0.08, 22),
            (580, (0.28, 0.10), 0.14, 0.095, 18),
            (320, (0.38, -0.06), 0.12, 0.10, -10),
            (200, (-0.31, -0.16), 0.085, 0.055, 28),
            (160, (0.10, 0.21), 0.10, 0.08, 10),
            (110, (0.48, 0.14), 0.09, 0.07, 30),
        ],
    )

    # Three equally sized square polar axes stacked vertically (matching reference AR=0.319)
    w_f = 0.86
    h_f = w_f * (3.60 / 11.30)
    left_f = 0.5 * (1.0 - w_f)
    centers_y = (0.668, 0.421, 0.171)

    ax_p1 = fig.add_axes([left_f, centers_y[0] - 0.5 * h_f, w_f, h_f])
    _draw_ternary_panel(
        ax_p1, bg_rgba, pts1, colors, bw_factor=0.42, contour_min=0.14, cyan_pt=(0.29, 0.16)
    )

    ax_p2 = fig.add_axes([left_f, centers_y[1] - 0.5 * h_f, w_f, h_f])
    _draw_ternary_panel(
        ax_p2, bg_rgba, pts2, colors, bw_factor=0.28, contour_min=0.11, cyan_pt=(0.29, 0.16)
    )

    ax_p3 = fig.add_axes([left_f, centers_y[2] - 0.5 * h_f, w_f, h_f])
    _draw_ternary_panel(
        ax_p3,
        bg_rgba,
        pts3,
        colors,
        bw_factor=0.42,
        contour_min=0.14,
        cyan_pt=(0.29, 0.16),
        yellow_pts=[(-0.18, -0.05), (-0.04, -0.08), (0.06, 0.04)],
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
