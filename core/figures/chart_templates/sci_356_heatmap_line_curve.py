import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle
from matplotlib.path import Path as MplPath
from matplotlib.ticker import AutoMinorLocator, MultipleLocator
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_gradient_rgba(
    n_x: int,
    n_y: int,
    cmap_name: str,
    use_recolor: bool,
) -> tuple[np.ndarray, float]:
    """Build soft feathered vertical-band gradient matching the reference."""
    # Normalized horizontal coordinate u in [0, 1] across gradient box x in [-0.10, 15.95]
    u = np.linspace(0.0, 1.0, n_x)
    v = np.linspace(0.0, 1.0, n_y)

    # Richer teal-blue stops matching the reference luminance under 'M, C, D'
    stop_u = np.array([0.00, 0.025, 0.06, 0.13, 0.22, 0.34, 0.48, 0.62, 0.73, 0.82, 0.90, 0.96, 1.00])
    if use_recolor and cmap_name:
        cmap = plt.get_cmap(cmap_name)
        stop_t = np.array([0.00, 0.40, 0.88, 0.99, 0.85, 0.67, 0.50, 0.33, 0.18, 0.07, 0.04, 0.01, 0.00])
        t_prof = np.interp(u, stop_u, stop_t)
        c_row = cmap(0.18 + 0.72 * (1.0 - t_prof))[:, :3]
        blend = np.clip(t_prof / 0.18, 0.0, 1.0)[:, None]
        rgb_row = blend * c_row + (1.0 - blend) * np.array([1.0, 1.0, 1.0])
        alpha_u = np.clip(np.interp(u, [0.00, 0.025, 0.93, 1.00], [0.0, 1.0, 0.95, 0.0]), 0.0, 1.0)
    else:
        stop_rgb = np.array(
            [
                [255, 255, 255],  # 0.00 white feather
                [188, 208, 226],  # 0.025
                [22, 82, 126],    # 0.06 #16527E
                [14, 68, 95],     # 0.13 #0E445F (deepest band)
                [24, 83, 130],    # 0.22 #185382
                [50, 102, 152],   # 0.34 #326698
                [88, 134, 174],   # 0.48 #5886AE (rich mid-blue behind M, C, D)
                [144, 176, 206],  # 0.62 #90B0CE
                [198, 218, 234],  # 0.73 #C6DAEA
                [238, 246, 252],  # 0.82 #EEF6FC
                [240, 247, 253],  # 0.90 #F0F7FD
                [249, 253, 254],  # 0.96
                [255, 255, 255],  # 1.00 white feather
            ],
            dtype=float,
        ) / 255.0
        rgb_row = np.column_stack([np.interp(u, stop_u, stop_rgb[:, c]) for c in range(3)])
        alpha_u = np.clip(np.interp(u, [0.00, 0.022, 0.93, 1.00], [0.0, 1.0, 1.0, 0.0]), 0.0, 1.0)

    # Soft vertical feather at top edge only
    alpha_v = np.clip(np.interp(v, [0.00, 0.015, 0.968, 1.00], [0.0, 1.0, 1.0, 0.0]), 0.0, 1.0)

    rgba = np.ones((n_y, n_x, 4), dtype=float)
    rgba[:, :, :3] = rgb_row[None, :, :]
    rgba[:, :, 3] = alpha_v[:, None] * alpha_u[None, :]

    # Compute perceived luminance at u=0.50 (x≈7.95, directly behind 'M, C, D')
    mid_rgb = rgb_row[int(0.50 * (n_x - 1))]
    mid_lum = float(0.299 * mid_rgb[0] + 0.587 * mid_rgb[1] + 0.114 * mid_rgb[2])
    return rgba, mid_lum


def _build_interface_curve(dip_centers: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Construct smooth dashed interface energy curve with 4 sharp CSL dips."""
    # Backbone anchor points extracted from reference pixel geometry:
    # x = (x_px - 118.0) / 20.68, y = (611.5 - y_px) / 61.69
    xk = np.array([0.70, 2.50, 5.56, 7.93, 10.40, 13.50, 16.50, 18.80, 20.20, 21.60, 24.80, 26.80, 31.20, 35.40, 39.80, 42.30, 45.20, 45.90])
    yk = np.array([-0.55, 0.25, 1.61, 2.58, 3.55, 4.78, 5.88, 6.46, 6.65, 6.72, 6.89, 6.96, 7.16, 7.26, 7.46, 7.42, 7.56, 7.58])

    interp = PchipInterpolator(xk, yk)
    x = np.linspace(0.72, 45.85, 1600)
    y = interp(x)

    # Subtract crisp Gaussian dips centered at the 4 CSL angles
    dip_depths = np.array([0.48, 0.46, 0.48, 0.48])
    dip_sigmas = np.array([0.52, 0.50, 0.52, 0.52])
    for xc, depth, sig in zip(dip_centers, dip_depths, dip_sigmas):
        y -= depth * np.exp(-0.5 * ((x - xc) / sig) ** 2)

    return x, y


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    use_recolor = bool(pal_env or cust_env or cmap_env)

    if pal_env or cust_env:
        pal = get_palette("auto")
        color_diamond = pal[0]
        color_square = pal[1 % len(pal)]
        color_arrow = pal[2 % len(pal)]
    else:
        color_diamond = "#F41215"
        color_square = "#012060"
        color_arrow = "#79206E"

    color_curve = "#1A1A1A"
    color_ink = "#111111"

    fig, ax = plt.subplots(figsize=(7.5, 5.22), facecolor="#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.105, right=0.958, bottom=0.15, top=0.88)

    # Axis limits matched precisely to reference tick geometry
    ax.set_xlim(-0.34, 46.40)
    ax.set_ylim(-0.54, 8.33)

    # 1. Soft vertical blue gradient band on the left (x ≈ -0.08 to 15.85)
    grad_rgba, mid_lum = _build_gradient_rgba(420, 220, cmap_env, use_recolor=bool(cmap_env))
    ax.imshow(
        grad_rgba,
        extent=[-0.08, 15.85, -0.46, 8.14],
        origin="lower",
        aspect="auto",
        interpolation="bilinear",
        zorder=1,
    )

    # 2. Dashed interface energy curve with 4 CSL dips
    csl_angles_plot = np.array([22.65, 28.42, 37.18, 43.82])
    csl_angles_label = ["22.62", "28.07", "36.87", "43.60"]
    x_curve, y_curve = _build_interface_curve(csl_angles_plot)
    ax.plot(
        x_curve,
        y_curve,
        color=color_curve,
        linestyle=(0, (3.2, 2.0)),
        linewidth=0.95,
        zorder=3,
    )

    # 3. Four tall red diamonds (custom elongated diamond path)
    diamond_xy = np.array(
        [
            [5.56, 1.61],
            [7.93, 2.58],
            [10.40, 3.55],
            [20.20, 6.65],
        ]
    )
    diamond_verts = [(0.0, 1.0), (0.68, 0.0), (0.0, -1.0), (-0.68, 0.0), (0.0, 1.0)]
    diamond_marker = MplPath(diamond_verts)
    ax.scatter(
        diamond_xy[:, 0],
        diamond_xy[:, 1],
        s=345,
        marker=diamond_marker,
        facecolor=color_diamond,
        edgecolor=color_diamond,
        linewidths=0.6,
        zorder=5,
    )

    # 4. Four dark blue tall rectangles sitting snugly above the dips
    square_y_centers = np.array([6.82, 7.06, 7.26, 7.46])
    rect_w, rect_h = 0.96, 0.46
    for xc, yc in zip(csl_angles_plot, square_y_centers):
        rect = Rectangle(
            (xc - rect_w / 2.0, yc - rect_h / 2.0),
            rect_w,
            rect_h,
            facecolor=color_square,
            edgecolor=color_square,
            linewidth=0.5,
            zorder=5,
        )
        ax.add_patch(rect)

    # 5. Four purple upward arrows & theta labels
    arrow_y_bottom = np.array([5.72, 5.93, 6.18, 6.34])
    arrow_y_top = np.array([6.48, 6.68, 6.94, 7.12])
    theta_labels = [r"$\theta_1$", r"$\theta_2$", r"$\theta_3$", r"$\theta_4$"]
    for i, (xc, yb, yt, tlab) in enumerate(zip(csl_angles_plot, arrow_y_bottom, arrow_y_top, theta_labels)):
        ax.annotate(
            "",
            xy=(xc, yt),
            xytext=(xc, yb),
            arrowprops=dict(
                arrowstyle="-|>,head_length=0.45,head_width=0.22",
                color=color_arrow,
                lw=1.7,
                shrinkA=0,
                shrinkB=0,
            ),
            zorder=4,
        )
        ax.text(
            xc,
            yb - 0.14,
            tlab,
            ha="center",
            va="top",
            fontsize=11.5,
            color=color_ink,
            zorder=5,
        )

    # 6. Bottom double-headed arrows & regime labels
    y_arr = 0.10

    def _add_double_arrow(x0: float, x1: float, yc: float, shaft_h: float, head_w: float, head_len: float, fc: str, ec: str, lw: float) -> None:
        verts = [
            (x0, yc),
            (x0 + head_len, yc + head_w),
            (x0 + head_len, yc + shaft_h),
            (x1 - head_len, yc + shaft_h),
            (x1 - head_len, yc + head_w),
            (x1, yc),
            (x1 - head_len, yc - head_w),
            (x1 - head_len, yc - shaft_h),
            (x0 + head_len, yc - shaft_h),
            (x0 + head_len, yc - head_w),
        ]
        poly = Polygon(verts, closed=True, facecolor=fc, edgecolor=ec, linewidth=lw, zorder=4)
        ax.add_patch(poly)

    _add_double_arrow(0.80, 15.10, y_arr, shaft_h=0.075, head_w=0.22, head_len=1.65, fc="#FFFFFF", ec=color_ink, lw=0.85)
    _add_double_arrow(15.35, 45.00, y_arr, shaft_h=0.055, head_w=0.19, head_len=1.55, fc=color_ink, ec=color_ink, lw=0.6)

    ax.text(
        7.95,
        y_arr + 0.34,
        "M, C, D",
        ha="center",
        va="bottom",
        fontsize=11.0,
        color="#FFFFFF" if mid_lum < 0.72 else "#111111",
        zorder=5,
    )
    ax.text(
        30.15,
        y_arr + 0.34,
        "M, C",
        ha="center",
        va="bottom",
        fontsize=11.0,
        color=color_ink,
        zorder=5,
    )

    # 7. CSL inset table (lower right, generous spacing above M, C)
    tx0, tx1 = 22.85, 42.65
    ty0, ty_mid, ty1 = 1.15, 2.04, 2.93
    col_edges = np.linspace(tx0, tx1, 5)

    # Clean white background rectangle for table
    ax.add_patch(
        Rectangle(
            (tx0, ty0),
            tx1 - tx0,
            ty1 - ty0,
            facecolor="#FFFFFF",
            edgecolor=color_ink,
            linewidth=0.85,
            zorder=4,
        )
    )
    # Horizontal inner line
    ax.plot([tx0, tx1], [ty_mid, ty_mid], color=color_ink, linewidth=0.85, zorder=5)
    # Vertical inner lines
    for cx in col_edges[1:-1]:
        ax.plot([cx, cx], [ty0, ty1], color=color_ink, linewidth=0.85, zorder=5)

    # Table header above box
    ax.text(
        0.5 * (tx0 + tx1),
        ty1 + 0.14,
        "CSL 特征角",
        ha="center",
        va="bottom",
        fontsize=11.0,
        color=color_ink,
        zorder=5,
    )
    # Cell texts
    for i in range(4):
        cx = 0.5 * (col_edges[i] + col_edges[i + 1])
        ax.text(
            cx,
            0.5 * (ty_mid + ty1),
            theta_labels[i],
            ha="center",
            va="center",
            fontsize=11.5,
            color=color_ink,
            zorder=5,
        )
        ax.text(
            cx,
            0.5 * (ty0 + ty_mid),
            csl_angles_label[i],
            ha="center",
            va="center",
            fontsize=10.5,
            color=color_ink,
            zorder=5,
        )

    # 8. Axes styling, spines, ticks, labels
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.9)
    ax.spines["bottom"].set_linewidth(0.9)
    ax.spines["left"].set_color(color_ink)
    ax.spines["bottom"].set_color(color_ink)

    ax.xaxis.set_major_locator(MultipleLocator(5))
    ax.xaxis.set_minor_locator(AutoMinorLocator(5))
    ax.yaxis.set_major_locator(MultipleLocator(1))
    ax.yaxis.set_minor_locator(AutoMinorLocator(5))
    ax.set_yticklabels([])

    ax.tick_params(axis="x", which="major", direction="out", length=4.5, width=0.85, labelsize=10.5, pad=4, color=color_ink)
    ax.tick_params(axis="x", which="minor", direction="out", length=2.4, width=0.65, color=color_ink)
    ax.tick_params(axis="y", which="major", direction="out", length=4.5, width=0.85, color=color_ink)
    ax.tick_params(axis="y", which="minor", direction="out", length=2.4, width=0.65, color=color_ink)

    ax.set_xlabel("扭转角 (°)", fontsize=12.0, labelpad=7, color=color_ink)
    ax.set_ylabel("界面能 (a.u.)", fontsize=12.0, labelpad=9, color=color_ink)

    # Panel label 'a' in classic Nature bold sans-serif
    fig.text(
        0.042,
        0.928,
        "a",
        fontsize=14.5,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
