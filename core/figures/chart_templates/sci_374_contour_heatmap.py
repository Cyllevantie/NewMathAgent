import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, BoundaryNorm
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon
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
    """Slightly softened CFD rainbow colormap matching the reference contour evolution."""
    stops = [
        (0.00, "#243BC2"),
        (0.11, "#3358D4"),
        (0.24, "#3A88DA"),
        (0.37, "#3ACBB8"),
        (0.50, "#4BD658"),
        (0.64, "#9AD638"),
        (0.76, "#D9C32E"),
        (0.87, "#E2832E"),
        (1.00, "#D63737"),
    ]
    return LinearSegmentedColormap.from_list("cfd_rainbow", stops, N=256)


def _domain_mask(X, Y):
    """T-shaped / stepped inlet chamber mask matching reference geometry.
    Body: x in [0, 1], y in [0, 0.59]; top central step: x in [0.24, 0.76], y in [0.59, 0.655].
    """
    in_body = (X >= 0.0) & (X <= 1.0) & (Y >= 0.0) & (Y <= 0.59)
    in_neck = (X >= 0.24) & (X <= 0.76) & (Y >= 0.59) & (Y <= 0.655)
    return in_body | in_neck


def _build_field(X, Y, t_idx):
    """Construct smooth synthetic diffusion scalar fields for 0 s, 1 s, and 2 s."""
    xc = X - 0.5
    axc = np.abs(xc)
    r_edge = axc / 0.5  # 0 at center, 1 at side walls

    if t_idx == 0:
        # 0 s: wide flat-topped crimson dome filling the entire upper neck & broad center
        # (y > 0.26, |x-0.5| < 0.30), tight U-shaped orange/amber/lime/green bands below,
        # steep blue/cyan gradient only near the upper-left and upper-right walls
        dist_x = np.maximum(0.0, axc - 0.16) / 0.34
        # Smooth flat-bottomed wide bowl rising upward as Y increases
        core_y = np.clip((Y - 0.16) / 0.42, 0.0, 1.0)
        # Central broad red region dropping gently from y=0.26 down to y=0.0
        v_profile = 0.50 + 0.52 * (1.0 - np.exp(-((Y / 0.23) ** 1.35)))
        # Side roll-off strong near top corners, softer near bottom edge
        side_strength = 0.24 + 0.72 * (core_y ** 0.78)
        side_drop = side_strength * (dist_x ** 1.65)
        field = v_profile - side_drop
        # Reinforce broad uniform crimson interior across the raised inlet & central chamber
        neck_box = np.exp(-((axc / 0.29) ** 4.2) - ((np.abs(Y - 0.52) / 0.28) ** 3.2))
        field = np.maximum(field, 0.945 * neck_box + 0.04)
        # Subtle upward green/lime flare at bottom center
        bot_warm = 0.08 * np.exp(-((Y / 0.12) ** 1.6)) * (1.0 - 0.4 * r_edge ** 2)
        field = field + bot_warm
        # Tiny semicircular contour indentation right at the very top center
        field = field - 0.09 * np.exp(-((axc / 0.068) ** 2) - ((np.abs(Y - 0.655) / 0.060) ** 2))
        return np.clip(field, 0.10, 0.985)

    elif t_idx == 1:
        # 1 s: top inlet depleted (blue dip at center top + blue upper corners),
        # cyan-teal wavy middle band, bright green to yellow-green bottom
        base = 0.66 - 0.56 * ((Y / 0.655) ** 1.06)
        wave = 0.058 * np.cos(np.pi * r_edge * 1.15) * np.exp(-(((Y - 0.26) / 0.22) ** 2))
        lobes = 0.085 * np.exp(-(((axc - 0.25) / 0.13) ** 2) - (((Y - 0.42) / 0.13) ** 2))
        corners = 0.22 * np.exp(-(((axc - 0.50) / 0.18) ** 2) - (((Y - 0.57) / 0.14) ** 2))
        inlet_dip = 0.19 * np.exp(-((axc / 0.16) ** 2) - (((Y - 0.64) / 0.11) ** 2))
        bot_arch = 0.055 * (1.0 - r_edge ** 2.2) * np.exp(-((Y / 0.24) ** 2))
        field = base + wave + lobes - corners - inlet_dip + bot_arch
        return np.clip(field, 0.06, 0.72)

    else:
        # 2 s: top inlet uniformly blue, smooth layered blue -> cyan -> green -> lime
        base = 0.63 - 0.59 * ((Y / 0.655) ** 1.08)
        upper_dip = 0.048 * (1.0 - r_edge ** 2.0) * np.exp(-(((Y - 0.42) / 0.17) ** 2))
        corners = 0.13 * np.exp(-(((axc - 0.50) / 0.19) ** 2) - (((Y - 0.56) / 0.13) ** 2))
        inlet_dip = 0.09 * np.exp(-((axc / 0.25) ** 2) - (((Y - 0.64) / 0.10) ** 2))
        bot_arch = 0.035 * (1.0 - r_edge ** 2.0) * np.exp(-((Y / 0.18) ** 2))
        field = base - upper_dip - corners - inlet_dip + bot_arch
        return np.clip(field, 0.04, 0.68)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    is_recolor = bool(pal_env or custom_env)

    if is_recolor:
        pal = get_palette("auto")
        color_tangent = pal[0]
        color_high = pal[1] if len(pal) > 1 else "#1A1A1A"
        color_low = pal[2] if len(pal) > 2 else "#1A1A1A"
        color_dots_edge = pal[3] if len(pal) > 3 else "#222222"
        color_shade = pal[4] if len(pal) > 4 else "#D4D5D4"
        shade_alpha = 0.30
    else:
        color_tangent = "#F51414"
        color_high = "#111111"
        color_low = "#111111"
        color_dots_edge = "#333333"
        color_shade = "#DCDDDD"
        shade_alpha = 0.62

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    else:
        cmap = _build_default_cmap()

    # Exact aspect ratio matching reference 842x800 (ar = 1.0525)
    fig = plt.figure(figsize=(6.315, 6.0), facecolor="#FFFFFF")

    # Main upper plot axes
    ax = fig.add_axes([0.095, 0.292, 0.816, 0.552])
    ax.set_xlim(0.0, 60.0)
    ax.set_ylim(0.0, 1.0)

    # Full box spines, ticks on top only
    for side in ("top", "right", "bottom", "left"):
        ax.spines[side].set_visible(True)
        ax.spines[side].set_color("#111111")
        ax.spines[side].set_linewidth(0.95)
        ax.spines[side].set_zorder(10)

    ax.xaxis.set_ticks_position("top")
    ax.xaxis.set_label_position("top")
    ax.set_xticks([0, 20, 40, 60])
    ax.set_xticklabels(["0", "20", "40", "60"], fontsize=11.5, color="#111111")
    ax.tick_params(axis="x", which="major", top=True, bottom=False, direction="out",
                   length=4.8, width=0.9, pad=4.5, colors="#111111")
    ax.set_yticks([])
    ax.tick_params(axis="y", left=False, right=False)

    ax.set_xlabel("时间 (s)", fontsize=12.0, labelpad=8.5, color="#111111")
    ax.set_ylabel(r"浓度差, $\Delta c_{\mathrm{c}}$ (a.u.)", fontsize=12.0,
                  labelpad=8.5, color="#111111")

    # Generate curves
    x_dense = np.linspace(0.0, 60.0, 400)
    y_high = 1.075 * (1.0 - np.exp(-((x_dense / 11.2) ** 0.84)))
    y_low = 0.53 * (1.0 - np.exp(-((x_dense / 24.5) ** 0.78)))

    # Experimental-style open-circle series with tiny realistic micro-variation
    x_pts = np.linspace(0.0, 59.6, 108)
    rng = np.random.default_rng(42)
    y_pts = 1.08 * (1.0 - np.exp(-((x_pts / 27.5) ** 0.88)))
    jitter = rng.normal(0.0, 0.0022, size=x_pts.shape)
    jitter[0] = 0.0
    jitter[-1] -= 0.008  # subtle final-point dip visible in reference
    y_pts = np.clip(y_pts + jitter, 0.0, 0.99)

    # Shaded left strip (0 to 4.8 s) placed above black curves & below red/circles
    # for the exact dimmed-curve visual layering of the reference
    ax.axvspan(0.0, 4.8, color=color_shade, alpha=shade_alpha, lw=0, zorder=3)

    # High f dashed curve
    ax.plot(x_dense, y_high, color=color_high, lw=1.45,
            linestyle=(0, (5.5, 3.2)), zorder=2)

    # Low f dash-dot curve
    ax.plot(x_dense, y_low, color=color_low, lw=1.45,
            linestyle=(0, (6.0, 2.5, 1.3, 2.5)), zorder=2)

    # Open circle data points (overlapping crisp white circles)
    ax.scatter(x_pts, y_pts, s=34, facecolor="#FFFFFF", edgecolor=color_dots_edge,
               linewidths=0.58, zorder=4, clip_on=False)

    # Initial slope red dashed tangent line from (0, 0) stopping cleanly inside top spine
    slope = 1.0 / 20.6
    y_top_tan = 0.985
    x_tan = np.array([0.0, y_top_tan / slope])
    y_tan = np.array([0.0, y_top_tan])
    ax.plot(x_tan, y_tan, color=color_tangent, lw=2.15,
            linestyle=(0, (5.0, 3.0)), zorder=5)

    # Small dashed right-triangle slope indicator
    tx0, tx1 = 11.9, 15.3
    ty0, ty1 = slope * tx0, slope * tx1
    ax.plot([tx0, tx1, tx1], [ty0, ty0, ty1], color=color_tangent,
            lw=1.0, linestyle=(0, (2.8, 1.8)), zorder=5)

    # Text annotations inside main plot
    ax.text(35.0, 0.895, r"高 $\tilde{f}$", fontsize=12.0, color="#111111",
            ha="center", va="center", zorder=6)
    ax.text(54.2, 0.545, r"低 $\tilde{f}$", fontsize=12.0, color="#111111",
            ha="center", va="center", zorder=6)
    ax.text(16.1, 0.71, r"$\partial c_{\mathrm{c}}/\partial t\,|\,t = 0$",
            fontsize=11.2, color="#111111", ha="left", va="center", zorder=6)
    ax.text(32.5, 0.145,
            r"$\tilde{f} = k\left(v/s \times \partial c_{\mathrm{c}}/\partial t\,|\,t = 0\right)$",
            fontsize=12.2, color="#111111", ha="center", va="center", zorder=6)

    # Top-left panel letter "f"
    fig.text(0.048, 0.922, "f", fontsize=15.0, fontweight="bold",
             color="#111111", ha="left", va="center")

    # Dashed connector lines from early-time region to bottom contour panels
    conn_left = Line2D([0.095, 0.095], [0.274, 0.220],
                       transform=fig.transFigure, color="#111111",
                       lw=1.25, linestyle=(0, (4.2, 2.8)))
    conn_right = Line2D([0.175, 0.858], [0.277, 0.222],
                        transform=fig.transFigure, color="#111111",
                        lw=1.25, linestyle=(0, (4.2, 2.8)))
    fig.add_artist(conn_left)
    fig.add_artist(conn_right)

    # Bottom 3 contour evolution panels: 0 s, 1 s, 2 s
    nx, ny = 240, 165
    xg = np.linspace(0.0, 1.0, nx)
    yg = np.linspace(0.0, 0.655, ny)
    X, Y = np.meshgrid(xg, yg)
    mask = _domain_mask(X, Y)

    panel_specs = [
        (0.075, "0 s", 0),
        (0.347, "1 s", 1),
        (0.616, "2 s", 2),
    ]
    panel_w = 0.252
    panel_h = 0.148
    panel_y0 = 0.068

    levels = np.linspace(0.0, 1.0, 13)  # 12 crisp discrete bands
    line_levels = np.linspace(0.08, 0.92, 11)
    norm = BoundaryNorm(levels, ncolors=cmap.N, clip=True)

    for x0, lbl, idx in panel_specs:
        axc = fig.add_axes([x0, panel_y0, panel_w, panel_h])
        axc.set_xlim(0.0, 1.0)
        axc.set_ylim(0.0, 0.655)
        axc.set_axis_off()

        Z = _build_field(X, Y, idx)
        Z_masked = np.ma.masked_where(~mask, Z)

        axc.contourf(X, Y, Z_masked, levels=levels, cmap=cmap, norm=norm, antialiased=True)
        axc.contour(X, Y, Z_masked, levels=line_levels, colors="#FFFFFF",
                    linewidths=0.58, alpha=0.88)

        # Clean crisp white shoulder cutout masks (guarantees razor-sharp corners)
        left_cut = Polygon([(0.0, 0.59), (0.24, 0.59), (0.24, 0.67), (0.0, 0.67)],
                           closed=True, facecolor="#FFFFFF", edgecolor="none", zorder=5)
        right_cut = Polygon([(0.76, 0.59), (1.0, 0.59), (1.0, 0.67), (0.76, 0.67)],
                            closed=True, facecolor="#FFFFFF", edgecolor="none", zorder=5)
        axc.add_patch(left_cut)
        axc.add_patch(right_cut)

        # Time stamp inside bottom-right of each contour panel
        axc.text(0.84, 0.105, lbl, fontsize=11.0, color="#111111",
                 ha="center", va="center", zorder=6)

    # Discrete vertical colorbar to the right of the 2 s panel
    cax = fig.add_axes([0.892, 0.088, 0.020, 0.114])
    grad = np.linspace(0.0, 1.0, 256).reshape(-1, 1)
    cax.imshow(grad, aspect="auto", origin="lower", cmap=cmap, norm=norm,
               extent=[0, 1, 0, 1])
    cax.set_xticks([])
    cax.set_yticks([])
    # Draw subtle horizontal separators matching discrete contour bands
    for lv in np.linspace(0.0, 1.0, 13)[1:-1]:
        cax.axhline(lv, color="#222222", lw=0.45, alpha=0.55)
    for side in ("top", "right", "bottom", "left"):
        cax.spines[side].set_visible(True)
        cax.spines[side].set_color("#222222")
        cax.spines[side].set_linewidth(0.7)

    fig.text(0.902, 0.219, "最大", fontsize=11.5, color="#111111",
             ha="center", va="center")
    fig.text(0.902, 0.068, "0", fontsize=11.5, color="#111111",
             ha="center", va="center")
    fig.text(0.935, 0.145, r"$f$", fontsize=12.5, color="#111111",
             ha="center", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
