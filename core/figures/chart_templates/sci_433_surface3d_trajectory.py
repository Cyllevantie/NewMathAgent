"""
d00433 — Nat Phys | 3D曲面与物理场 | 3D渐变色螺旋时空演化轨迹
Pure Matplotlib standalone 1:1 replication with desensitized Chinese labels.
"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.colorbar import ColorbarBase
from mpl_toolkits.mplot3d import proj3d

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


def _build_cmap():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if env_cmap:
        return plt.get_cmap(env_cmap)
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_cust = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if env_pal or env_cust:
        pal = get_palette("auto")
        return LinearSegmentedColormap.from_list("custom_pal", pal, N=256)

    # Exact Nature Physics black -> indigo -> blue -> cyan -> green -> yellow -> white
    stops = [
        (0.00, "#020206"),
        (0.08, "#05072A"),
        (0.16, "#091882"),
        (0.24, "#0C3BC0"),
        (0.32, "#0B7AC8"),
        (0.41, "#06B2AE"),
        (0.50, "#05C96A"),
        (0.59, "#11CE28"),
        (0.68, "#4EE408"),
        (0.77, "#C8F00A"),
        (0.86, "#FFF226"),
        (0.94, "#FFFBC8"),
        (1.00, "#FFFFFF"),
    ]
    return LinearSegmentedColormap.from_list("natphys_spiral", stops, N=512)


def _generate_spiral_trajectory(n_beads: int = 720):
    """Synthesize an organic, arc-length-uniform quasi-helical 3D trajectory."""
    # Oversample finely along time, then resample uniformly by normalized 3D arc length
    # so consecutive beads touch/kiss evenly like the experimental Nature Physics figure.
    n_fine = 4000
    t = np.linspace(0.0, 80.0, n_fine)

    # Smooth transition from compact early knot (t < 13) to wide orbiting regime
    w_orbit = 1.0 / (1.0 + np.exp(-(t - 14.5) / 1.9))

    # Cumulative phase: ~6.8 wide turns over t in [14, 80]
    omega_base = np.where(t < 13.5, 0.10 + 0.018 * t, 0.61 + 0.0020 * (t - 13.5))
    dt = np.diff(t, prepend=t[0])
    phase_raw = np.cumsum(omega_base * dt)
    theta = phase_raw + 0.28 * np.sin(0.50 * phase_raw + 0.4) + 0.14 * np.cos(1.15 * phase_raw) - 1.55

    # Barrel-shaped radius envelope: stays wide (~155-172 um) from t=20 to t=52,
    # then tapers cleanly above t=52 to ~80 um near t=75
    r_env = 166.0 / (1.0 + np.exp((t - 63.0) / 10.5)) + 58.0 * (1.0 - 1.0 / (1.0 + np.exp((t - 63.0) / 10.5)))
    # Slight dip around t=58-62 and organic quasi-elliptical lobes
    r_mod = (
        1.0
        + 0.11 * np.cos(2.0 * theta + 0.55)
        + 0.09 * np.sin(theta - 0.85)
        + 0.065 * np.sin(3.0 * theta + 1.2)
        + 0.045 * np.cos(0.42 * t + 0.5)
    )
    # Slight extra rounding / flattened front sweep
    r_orbit = r_env * r_mod

    # Drift center: centered early, shifting subtly toward back-right (-x, -y) aloft
    cx_orbit = -6.0 + 18.0 * np.sin(0.09 * t + 0.2) - 0.85 * np.maximum(t - 38.0, 0.0)
    cy_orbit = 10.0 + 20.0 * np.cos(0.075 * t + 0.4) - 0.90 * np.maximum(t - 40.0, 0.0)

    # Slight back-right wall clustering using mild asymmetric distortion
    x_orb = cx_orbit + r_orbit * np.cos(theta)
    y_orb = cy_orbit + 0.96 * r_orbit * np.sin(theta)

    # Compact meandering track at the bottom (t < 15 min) sweeping out toward back-right
    s = np.clip(t / 15.0, 0.0, 1.0)
    x_early = -25.0 + 62.0 * np.sin(2.5 * np.pi * s) * np.exp(-0.25 * s) - 55.0 * (s ** 1.3)
    y_early = 75.0 - 180.0 * (s ** 1.15) + 36.0 * np.sin(3.4 * np.pi * s) * (1.0 - 0.3 * s)

    x = (1.0 - w_orbit) * x_early + w_orbit * x_orb
    y = (1.0 - w_orbit) * y_early + w_orbit * y_orb

    # Top curl (t > 71): gracefully swings toward upper center-right and ends near (-45, -75, 80)
    t_end = np.clip((t - 71.0) / 9.0, 0.0, 1.0)
    x_tail = -45.0 + 78.0 * np.cos(np.pi * t_end * 0.95) * (1.0 - 0.72 * t_end)
    y_tail = -78.0 - 52.0 * np.sin(np.pi * t_end * 0.9) * (1.0 - 0.65 * t_end)
    w_end = t_end ** 1.7
    x = (1.0 - w_end) * x + w_end * x_tail
    y = (1.0 - w_end) * y + w_end * y_tail

    x = np.clip(x, -188.0, 188.0)
    y = np.clip(y, -188.0, 188.0)

    # Gentle organic vertical undulation so turns tilt realistically
    z = (
        t
        + 1.9 * w_orbit * np.sin(theta - 0.6) * (1.0 - 0.6 * t_end)
        + 0.7 * w_orbit * np.cos(2.0 * theta + 0.3) * (1.0 - 0.5 * t_end)
    )
    z = np.clip(z, 0.0, 80.0)

    # Resample uniformly in scaled 3D visual space (x, y in [-200,200], z scaled to match box aspect)
    sx = np.diff(x, prepend=x[0]) / 400.0
    sy = np.diff(y, prepend=y[0]) / 400.0
    sz = (np.diff(z, prepend=z[0]) / 82.0) * 1.28
    ds = np.sqrt(sx ** 2 + sy ** 2 + sz ** 2)
    s_cum = np.cumsum(ds)
    s_grid = np.linspace(0.0, s_cum[-1], n_beads)

    xr = np.interp(s_grid, s_cum, x)
    yr = np.interp(s_grid, s_cum, y)
    zr = np.interp(s_grid, s_cum, z)
    tr = np.interp(s_grid, s_cum, t)
    return xr, yr, zr, tr


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00433.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _build_cmap()
    norm = Normalize(vmin=0.0, vmax=80.0)

    # Match reference aspect ratio (548 x 660, ar = 0.8303)
    fig = plt.figure(figsize=(5.48, 6.60), dpi=240, facecolor="#FFFFFF")

    # Invisible full-bleed anchor so bbox_inches="tight" preserves exact aspect ratio
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    bg_ax.set_xlim(0, 1)
    bg_ax.set_ylim(0, 1)
    bg_ax.axis("off")
    bg_ax.patch.set_alpha(0.0)
    bg_ax.plot([0.002, 0.998], [0.002, 0.998], alpha=0.0, linewidth=0.1)

    # 3D Axes sized with clean Nature Physics margins matching reference
    ax = fig.add_axes([0.140, 0.210, 0.770, 0.695], projection="3d")
    ax.set_facecolor("none")
    ax.set_proj_type("ortho")
    ax.view_init(elev=24.5, azim=137.5)
    ax.set_box_aspect((1.0, 1.0, 1.28))

    lim = 200.0
    z_top = 82.0
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_zlim(0.0, z_top)

    # Completely disable default Matplotlib 3D panes, grid, lines, ticks, and labels
    ax.set_axis_off()
    ax.grid(False)
    ax.computed_zorder = False

    # Crisp thin black wireframe cube (3 back edges + 6 outer hexagon edges; no front vertical edge)
    edge_kw = dict(color="#111111", linewidth=0.95, solid_capstyle="round", zorder=1)
    back_edges = [
        ([lim, lim], [-lim, -lim], [0.0, z_top]),     # back vertical edge
        ([lim, lim], [-lim, lim], [0.0, 0.0]),        # back-left bottom edge
        ([lim, -lim], [-lim, -lim], [0.0, 0.0]),      # back-right bottom edge
    ]
    outer_edges = [
        ([lim, lim], [lim, lim], [0.0, z_top]),       # left vertical edge (Time axis)
        ([-lim, -lim], [-lim, -lim], [0.0, z_top]),   # right vertical edge
        ([lim, lim], [lim, -lim], [z_top, z_top]),    # top-left edge
        ([lim, -lim], [-lim, -lim], [z_top, z_top]),  # top-right edge
        ([lim, -lim], [lim, lim], [0.0, 0.0]),        # front-left bottom edge (x axis)
        ([-lim, -lim], [lim, -lim], [0.0, 0.0]),      # front-right bottom edge (y axis)
    ]
    for xs, ys, zs in back_edges + outer_edges:
        ax.plot(xs, ys, zs, **edge_kw)

    # Short crisp tick marks directly on the 3 reference edges (matching Nature Physics style)
    tick_kw = dict(color="#111111", linewidth=0.95, solid_capstyle="round", zorder=2)
    # Left vertical z-axis ticks pointing slightly inward along -y (matches reference ticks)
    for zv in (0, 20, 40, 60, 80):
        if zv > 0:
            ax.plot([lim, lim], [lim, lim - 18.0], [zv, zv], **tick_kw)
    # Front-left x-axis ticks pointing slightly inward along -y
    for xv in (0,):
        ax.plot([xv, xv], [lim, lim - 18.0], [0.0, 0.0], **tick_kw)
    # Front-right y-axis ticks pointing slightly inward along +x
    for yv in (0,):
        ax.plot([-lim, -lim + 18.0], [yv, yv], [0.0, 0.0], **tick_kw)

    # Build and plot the tightly beaded 3D spiral trajectory
    x, y, z, t_vals = _generate_spiral_trajectory(n_beads=690)
    colors = cmap(norm(t_vals))

    sc = ax.scatter(
        x,
        y,
        z,
        c=colors,
        s=36,
        edgecolors="#111111",
        linewidths=0.62,
        depthshade=False,
        marker="o",
        zorder=3,
    )
    sc.set_clip_on(False)

    # Force projection matrix update so proj3d maps 3D anchor points -> exact figure coordinates
    fig.canvas.draw()

    def _to_fig(x3, y3, z3):
        x2, y2, _ = proj3d.proj_transform(x3, y3, z3, ax.get_proj())
        disp = ax.transData.transform((x2, y2))
        return fig.transFigure.inverted().transform(disp)

    # Left vertical z-axis tick labels (0, 20, 40, 60, 80)
    for zv in (0, 20, 40, 60, 80):
        fx, fy = _to_fig(lim, lim, zv)
        fig.text(
            fx - 0.018,
            fy,
            f"{zv}",
            fontsize=13.0,
            color="#111111",
            ha="right",
            va="center",
        )

    # Vertical z-axis title centered to the left of the z ticks
    _, fy_mid = _to_fig(lim, lim, 40.0)
    fx_left, _ = _to_fig(lim, lim, 0.0)
    fig.text(
        fx_left - 0.118,
        fy_mid,
        "时间 (min)",
        fontsize=15.0,
        color="#111111",
        ha="center",
        va="center",
        rotation=90,
    )

    # Front-left x-axis tick labels (200, 0, -200) spaced cleanly away from corner
    x_label_specs = [
        (200.0, "200", -0.024, -0.016, "center", "top"),
        (0.0, "0", -0.026, -0.014, "right", "top"),
        (-200.0, "−200", -0.028, -0.016, "right", "top"),
    ]
    for xv, txt, dx, dy, ha, va in x_label_specs:
        fx, fy = _to_fig(xv, lim, 0.0)
        fig.text(fx + dx, fy + dy, txt, fontsize=13.0, color="#111111", ha=ha, va=va)

    # Front-right y-axis tick labels (200, 0, -200) spaced cleanly away from corner
    y_label_specs = [
        (200.0, "200", 0.030, -0.016, "left", "top"),
        (0.0, "0", 0.026, -0.014, "left", "top"),
        (-200.0, "−200", 0.018, -0.018, "center", "top"),
    ]
    for yv, txt, dx, dy, ha, va in y_label_specs:
        fx, fy = _to_fig(-lim, yv, 0.0)
        fig.text(fx + dx, fy + dy, txt, fontsize=13.0, color="#111111", ha=ha, va=va)

    # Horizontal x and y axis titles placed crisply beneath each axis
    fx_xm, fy_xm = _to_fig(0.0, lim, 0.0)
    fig.text(
        fx_xm - 0.095,
        fy_xm - 0.048,
        r"$x$ ($\mu$m)",
        fontsize=15.0,
        color="#111111",
        ha="center",
        va="top",
    )

    fx_ym, fy_ym = _to_fig(-lim, 0.0, 0.0)
    fig.text(
        fx_ym + 0.095,
        fy_ym - 0.048,
        r"$y$ ($\mu$m)",
        fontsize=15.0,
        color="#111111",
        ha="center",
        va="top",
    )

    # Panel label 'd' rendered on top of everything via fig.text
    fig.text(
        0.072,
        0.935,
        "d",
        fontsize=28,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
        fontfamily="DejaVu Sans",
    )

    # Horizontal colorbar at bottom matching reference proportions
    cax = fig.add_axes([0.240, 0.125, 0.545, 0.036])
    cb = ColorbarBase(cax, cmap=cmap, norm=norm, orientation="horizontal")
    cb.outline.set_edgecolor("#111111")
    cb.outline.set_linewidth(0.95)
    cb.set_ticks([0, 80])
    cb.set_ticklabels(["0", "80"])
    cb.ax.tick_params(
        axis="x",
        which="major",
        length=0,
        pad=6,
        labelsize=13.0,
        colors="#111111",
    )
    cax.text(
        0.5,
        -1.55,
        "时间 (min)",
        transform=cax.transAxes,
        ha="center",
        va="top",
        fontsize=15.0,
        color="#111111",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
