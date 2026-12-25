"""1:1 replication of d00443 (Nature | 3D曲面与物理场 | 三维堆叠波纹曲面实验图)."""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.cm import ScalarMappable
from matplotlib.patches import Circle
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from mpl_toolkits.mplot3d.proj3d import proj_transform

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


def _resolve_colors():
    """Return colors/colormaps respecting NMA theme recolor env vars."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    recolor = bool(pal_env or custom_env or cmap_env)

    # Exact reference defaults
    pos_color = "#F44949"
    neg_color = "#545CE2"
    pos_edge = "#111111"
    neg_edge = "#111111"
    dash_color = "#0E0E0E"
    sphere_mid = "#7D9AB8"
    sphere_dark = "#4A627B"
    sphere_hi = "#DCE8F4"
    pane_back = "#EFF0F0"
    pane_side = "#EAEBEB"
    pane_floor = "#F2F3F3"

    cmap_v = mcolors.LinearSegmentedColormap.from_list(
        "ref_v", ["#F4F7FA", "#B9D7EC", "#4B8CC4", "#083D77"]
    )
    cmap_m = mcolors.LinearSegmentedColormap.from_list(
        "ref_m", ["#FFF5F2", "#F89378", "#DE3728", "#7A0D0E"]
    )
    cmap_p = mcolors.LinearSegmentedColormap.from_list(
        "ref_p", ["#FFFFFF", "#A8A9AD", "#4A4B4E", "#0C0C0E"]
    )

    if recolor:
        if pal_env or custom_env:
            pal = get_palette("auto")
            if len(pal) >= 2:
                pos_color = pal[0]
                neg_color = pal[1]
            if len(pal) >= 3:
                sphere_mid = pal[2]
                sphere_dark = mcolors.to_hex(
                    np.array(mcolors.to_rgb(pal[2])) * 0.65
                )
        if cmap_env:
            base_cmap = plt.get_cmap(cmap_env)
            if not (pal_env or custom_env):
                pos_color = mcolors.to_hex(base_cmap(0.86))
                neg_color = mcolors.to_hex(base_cmap(0.22))
                sphere_mid = mcolors.to_hex(base_cmap(0.55))
            cmap_v = base_cmap
            cmap_m = mcolors.LinearSegmentedColormap.from_list(
                "recolor_m",
                [base_cmap(0.08), base_cmap(0.45), base_cmap(0.75), base_cmap(0.95)],
            )
            cmap_p = mcolors.LinearSegmentedColormap.from_list(
                "recolor_p",
                ["#FFFFFF", base_cmap(0.35), base_cmap(0.68), base_cmap(0.98)],
            )
        else:
            cmap_v = mcolors.LinearSegmentedColormap.from_list(
                "recolor_v", ["#FFFFFF", neg_color, "#1A1A2E"]
            )
            cmap_m = mcolors.LinearSegmentedColormap.from_list(
                "recolor_m", ["#FFFFFF", pos_color, "#2D1215"]
            )
            cmap_p = mcolors.LinearSegmentedColormap.from_list(
                "recolor_p", ["#FFFFFF", sphere_mid, "#1B1B1E"]
            )
        # Subtle pane tint in recolor mode to strengthen contrast
        pane_back = mcolors.to_hex(
            0.86 * np.array([1.0, 1.0, 1.0]) + 0.14 * np.array(mcolors.to_rgb(neg_color))
        )
        pane_side = mcolors.to_hex(
            0.88 * np.array([1.0, 1.0, 1.0]) + 0.12 * np.array(mcolors.to_rgb(pos_color))
        )
        pane_floor = mcolors.to_hex(
            0.91 * np.array([1.0, 1.0, 1.0]) + 0.09 * np.array(mcolors.to_rgb(neg_color))
        )

    return {
        "pos_color": pos_color,
        "neg_color": neg_color,
        "pos_edge": pos_edge,
        "neg_edge": neg_edge,
        "dash_color": dash_color,
        "sphere_mid": sphere_mid,
        "sphere_dark": sphere_dark,
        "sphere_hi": sphere_hi,
        "pane_back": pane_back,
        "pane_side": pane_side,
        "pane_floor": pane_floor,
        "cmap_v": cmap_v,
        "cmap_m": cmap_m,
        "cmap_p": cmap_p,
    }


def _profile_z(q, d):
    """Smooth synthetic experimental profile z(q_y, delta) matching the reference."""
    # Center of the main peak drifts gently with detuning delta
    q0 = -0.05 + 0.03 * np.tanh(d + 0.25)

    # Smooth baseline crosses zero near delta = -1.18 (rear 3 slices stay all positive)
    base = (
        0.38 * np.exp(-((d + 1.85) / 0.68) ** 2)
        - 0.16 * (1.0 / (1.0 + np.exp(-2.3 * (d + 1.02))))
        + 0.06 * np.exp(-((d - 1.55) / 0.55) ** 2)
    )

    # Central bell-shaped lobe: tall positive (+0.78) at back, drops through zero near d=0.72, dips negative in front
    lobe_amp = (
        0.74 * (1.0 / (1.0 + np.exp(1.65 * (d - 0.56)))) * (1.0 + 0.16 * np.exp(-((d + 0.8) / 1.1) ** 2))
        - 0.36 * (1.0 / (1.0 + np.exp(-2.15 * (d - 0.90))))
    )
    sigma = 0.25 + 0.05 * np.exp(-((d + 0.25) / 0.95) ** 2)
    peak = lobe_amp * np.exp(-0.5 * ((q - q0) / sigma) ** 2)

    # Slight asymmetric experimental shoulder & subtle ripples (authentic measured texture)
    shoulder = 0.075 * np.exp(-0.5 * ((q - (q0 + 0.36)) / 0.20) ** 2) * np.exp(-((d + 0.95) / 1.25) ** 2)
    left_dip = -0.055 * np.exp(-0.5 * ((q + 0.42) / 0.22) ** 2) * np.exp(-((d - 0.55) / 1.0) ** 2)
    ripple = (
        0.018 * np.sin(4.1 * q + 1.2 * d + 0.3)
        + 0.012 * np.cos(7.3 * q - 1.9 * d)
        + 0.008 * np.sin(10.8 * q + 0.7 * d)
    )

    z = base + peak + shoulder + left_dip + ripple
    return np.clip(z, -0.52, 1.02)


def _draw_filled_segment(ax, q_seg, y_val, z_seg, color, edge_color, alpha, zorder):
    """Draw a vertical curtain polygon between z=0 and z_seg with top/bottom profile outline."""
    if len(q_seg) < 2:
        return
    verts = [(q_seg[0], y_val, 0.0)]
    verts.extend((qi, y_val, zi) for qi, zi in zip(q_seg, z_seg))
    verts.append((q_seg[-1], y_val, 0.0))

    poly = Poly3DCollection(
        [verts],
        facecolors=color,
        edgecolors="none",
        alpha=alpha,
        linewidths=0.0,
        zorder=zorder,
    )
    ax.add_collection3d(poly)

    ax.plot(
        q_seg,
        np.full_like(q_seg, y_val),
        z_seg,
        color=edge_color,
        linewidth=0.82,
        solid_capstyle="round",
        zorder=zorder + 0.2,
    )


def _plot_ribbon(ax, q, d_val, z, pos_color, neg_color, pos_edge, neg_edge, zorder):
    """Split a single curve at zero crossings and fill red (>0) and blue (<0) curtains."""
    y_val = -d_val  # Map delta to plot y so delta=-2 is back-left and delta=+2 is front-right

    # Refine zero crossings by linear interpolation for crisp transitions
    qs = [q[0]]
    zs = [z[0]]
    for i in range(len(q) - 1):
        z0, z1 = z[i], z[i + 1]
        if z0 * z1 < 0.0:
            t = -z0 / (z1 - z0)
            qs.append(q[i] + t * (q[i + 1] - q[i]))
            zs.append(0.0)
        qs.append(q[i + 1])
        zs.append(z1)
    qs = np.asarray(qs)
    zs = np.asarray(zs)

    # Walk contiguous sign segments
    start = 0
    while start < len(zs) - 1:
        seg_sign = 0
        for k in range(start, len(zs)):
            if abs(zs[k]) > 1e-9:
                seg_sign = 1 if zs[k] > 0 else -1
                break
        if seg_sign == 0:
            break
        end = start + 1
        while end < len(zs) - 1 and zs[end] * seg_sign >= -1e-12:
            if zs[end] == 0.0 and end > start:
                break
            end += 1
        if seg_sign > 0:
            _draw_filled_segment(
                ax, qs[start : end + 1], y_val, zs[start : end + 1],
                pos_color, pos_edge, alpha=0.80, zorder=zorder,
            )
        else:
            _draw_filled_segment(
                ax, qs[start : end + 1], y_val, zs[start : end + 1],
                neg_color, neg_edge, alpha=0.82, zorder=zorder,
            )
        start = end


def _project_to_fig(fig, ax, q_val, y_val, z_val):
    """Project a 3D data point (q, y, z) to 2D figure fraction coords."""
    x2, y2, _ = proj_transform(q_val, y_val, z_val, ax.get_proj())
    disp = ax.transData.transform((x2, y2))
    fx, fy = fig.transFigure.inverted().transform(disp)
    return float(fx), float(fy), disp


def _draw_glossy_sphere(fig, ax, q_val, d_val, z_val, colors, radius_px=6.8):
    """Draw a crisp shaded 3D-like sphere projected at exact 3D coordinates."""
    fig_x, fig_y, _ = _project_to_fig(fig, ax, q_val, -d_val, z_val)

    w_in, h_in = fig.get_size_inches()
    r_in = radius_px / 96.0
    rx = r_in / w_in
    ry = r_in / h_in

    from matplotlib.patches import Ellipse

    layers = [
        (0.0, 0.0, 1.00, colors["sphere_dark"], 1.0),
        (-0.08, 0.08, 0.88, colors["sphere_mid"], 1.0),
        (-0.22, 0.24, 0.56, colors["sphere_hi"], 0.88),
        (-0.30, 0.32, 0.24, "#FFFFFF", 0.92),
    ]
    for dx, dy, scale, col, al in layers:
        e = Ellipse(
            (fig_x + dx * rx, fig_y + dy * ry),
            width=2.0 * rx * scale,
            height=2.0 * ry * scale,
            facecolor=col,
            edgecolor="none",
            alpha=al,
            transform=fig.transFigure,
            zorder=80,
        )
        fig.patches.append(e)
    return fig_x, fig_y


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    colors = _resolve_colors()

    fig = plt.figure(figsize=(5.35, 5.58), facecolor="#FFFFFF")

    # Left vertical colorbars matching reference proportions
    cb_specs = [
        (0.095, 0.595, 0.025, 0.128, colors["cmap_v"], r"$V_{\mathrm{latt}}$"),
        (0.095, 0.355, 0.025, 0.128, colors["cmap_m"], r"$M_{\mathrm{R}}$"),
        (0.095, 0.160, 0.025, 0.128, colors["cmap_p"], "相位"),
    ]
    for left, bottom, width, height, cmap, label in cb_specs:
        cax = fig.add_axes([left, bottom, width, height])
        sm = ScalarMappable(norm=mcolors.Normalize(0.0, 1.0), cmap=cmap)
        sm.set_array([])
        cb = fig.colorbar(sm, cax=cax, orientation="vertical")
        cb.set_ticks([])
        cb.outline.set_edgecolor("#111111")
        cb.outline.set_linewidth(0.85)
        cax.text(
            1.45,
            0.50,
            label,
            transform=cax.transAxes,
            va="center",
            ha="left",
            fontsize=11.5,
            color="#111111",
        )

    # Main 3D axes — explicit painter's order so panes NEVER wash out ribbons
    ax = fig.add_axes([0.165, 0.055, 0.785, 0.885], projection="3d")
    ax.set_facecolor("none")
    ax.computed_zorder = False

    q_min, q_max = -1.0, 1.0
    y_min, y_max = -2.0, 2.0  # y = -delta, so y=+2 is delta=-2 (back), y=-2 is delta=+2 (front)
    z_min, z_max = -1.0, 1.0

    ax.set_xlim(q_min, q_max)
    ax.set_ylim(y_min, y_max)
    ax.set_zlim(z_min, z_max)
    ax.set_box_aspect((0.88, 2.52, 0.86))
    ax.view_init(elev=36, azim=-107)
    ax.set_proj_type("ortho")

    # Turn off default 3D frame/ticks so we draw exact Nature-style panes & spines
    ax.set_axis_off()

    # Soft translucent background panes STRICTLY BEHIND everything (zorder=-100)
    pane_defs = [
        (
            [(q_min, y_max, z_min), (q_max, y_max, z_min), (q_max, y_max, z_max), (q_min, y_max, z_max)],
            colors["pane_back"],
        ),
        (
            [(q_max, y_min, z_min), (q_max, y_max, z_min), (q_max, y_max, z_max), (q_max, y_min, z_max)],
            colors["pane_side"],
        ),
        (
            [(q_min, y_min, z_min), (q_max, y_min, z_min), (q_max, y_max, z_min), (q_min, y_max, z_min)],
            colors["pane_floor"],
        ),
    ]
    for verts, fc in pane_defs:
        p = Poly3DCollection(
            [verts], facecolors=fc, edgecolors="#E2E4E6", linewidths=0.35, alpha=0.88, zorder=-100
        )
        ax.add_collection3d(p)

    # Subtle internal back crease for crisp box depth
    ax.plot([q_max, q_max], [y_max, y_max], [z_min, z_max], color="#DADCDF", lw=0.45, zorder=-90)
    ax.plot([q_max, q_max], [y_min, y_max], [z_min, z_min], color="#DADCDF", lw=0.45, zorder=-90)

    # 15 stacked slices from back (delta = -1.78) to front (delta = +1.58)
    deltas = np.linspace(-1.78, 1.58, 15)
    q_grid = np.linspace(-0.98, 0.98, 220)

    for idx, d_val in enumerate(deltas):
        z_vals = _profile_z(q_grid, d_val)
        _plot_ribbon(
            ax, q_grid, d_val, z_vals,
            colors["pos_color"], colors["neg_color"],
            colors["pos_edge"], colors["neg_edge"],
            zorder=1.0 + idx * 1.2,
        )

    # Dashed black boundary curve (U-shaped nodal line at z=0 connecting D1 to D2 & left edge)
    t_left = np.linspace(0.0, 1.0, 90)
    d_left = 0.72 - 1.88 * t_left
    q_left = -0.96 * np.power(t_left, 0.54) - 0.04 * np.sin(np.pi * t_left)
    q_left = np.clip(q_left, -0.98, 0.0)

    t_right = np.linspace(0.0, 1.0, 90)
    d_right = 0.72 - 1.76 * t_right
    q_right = (
        0.54 * np.sin(np.pi * np.power(t_right, 0.68))
        + 0.66 * np.power(t_right, 1.35)
        - 0.14 * np.sin(2.0 * np.pi * t_right)
    )
    q_right = np.clip(q_right, 0.0, 0.85)

    d_curve = np.concatenate([d_left[::-1], d_right[1:]])
    q_curve = np.concatenate([q_left[::-1], q_right[1:]])
    z_curve = np.zeros_like(q_curve) + 0.02

    ax.plot(
        q_curve, -d_curve, z_curve,
        color=colors["dash_color"],
        linestyle=(0, (4.2, 2.5)),
        linewidth=2.0,
        zorder=45,
    )

    # Outer black axes lines (delta on left-bottom, q_y on front-bottom, z on right-front)
    ax.plot([q_min, q_min], [y_min, y_max], [z_min, z_min], color="#111111", lw=1.10, zorder=55)
    ax.plot([q_min, q_max], [y_min, y_min], [z_min, z_min], color="#111111", lw=1.10, zorder=55)
    ax.plot([q_max, q_max], [y_min, y_min], [z_min, z_max], color="#111111", lw=1.10, zorder=55)

    # Short crisp tick marks on all 3 axes
    for d_tick in [-2, -1, 0, 1]:
        yt = -d_tick
        ax.plot([q_min, q_min - 0.09], [yt, yt], [z_min, z_min], color="#111111", lw=1.0, zorder=55)

    for q_tick in [-1, 0, 1]:
        ax.plot([q_tick, q_tick], [y_min, y_min - 0.14], [z_min, z_min], color="#111111", lw=1.0, zorder=55)

    for z_tick in [-1, 0, 1]:
        ax.plot([q_max, q_max + 0.06], [y_min, y_min - 0.07], [z_tick, z_tick], color="#111111", lw=1.0, zorder=55)

    # Sync projection matrix before placing ALL text in 2D figure space (guarantees 0 false 3D overlaps!)
    fig.canvas.draw()

    # Delta tick labels
    for d_tick in [-2, -1, 0, 1]:
        fx, fy, _ = _project_to_fig(fig, ax, q_min - 0.18, -d_tick, z_min)
        fig.text(
            fx - 0.008, fy,
            f"{d_tick}".replace("-", "−"),
            ha="right", va="center", fontsize=11, color="#111111",
        )

    # q_y tick labels
    for q_tick in [-1, 0, 1]:
        fx, fy, _ = _project_to_fig(fig, ax, q_tick, y_min - 0.28, z_min)
        fig.text(
            fx, fy - 0.010,
            f"{q_tick}".replace("-", "−"),
            ha="center", va="top", fontsize=11, color="#111111",
        )

    # z tick labels
    for z_tick in [-1, 0, 1]:
        fx, fy, _ = _project_to_fig(fig, ax, q_max + 0.15, y_min - 0.12, z_tick)
        extra_x = 0.012 if z_tick == -1 else 0.009
        extra_y = 0.002 if z_tick == -1 else 0.0
        fig.text(
            fx + extra_x, fy + extra_y,
            f"{z_tick}".replace("-", "−"),
            ha="left", va="center", fontsize=11, color="#111111",
        )

    def _axis_angle_deg(p0, p1):
        _, _, d0 = _project_to_fig(fig, ax, *p0)
        _, _, d1 = _project_to_fig(fig, ax, *p1)
        return np.degrees(np.arctan2(d1[1] - d0[1], d1[0] - d0[0])), 0.5 * (d0 + d1)

    ang_d, mid_d = _axis_angle_deg((q_min, 0.5, z_min), (q_min, -1.5, z_min))
    if ang_d < -90:
        ang_d += 180
    elif ang_d > 90:
        ang_d -= 180
    rad_d = np.radians(ang_d)
    nx_d, ny_d = -np.sin(rad_d), np.cos(rad_d)
    if nx_d > 0:
        nx_d, ny_d = -nx_d, -ny_d
    ld_pos = fig.transFigure.inverted().transform((mid_d[0] + 66 * nx_d, mid_d[1] + 66 * ny_d))
    fig.text(
        ld_pos[0], ld_pos[1],
        r"失谐 $\delta\,(E_r)$",
        rotation=ang_d,
        ha="center", va="center",
        fontsize=11.0, color="#111111",
    )

    ang_q, mid_q = _axis_angle_deg((q_min, y_min, z_min), (q_max, y_min, z_min))
    if ang_q < -90:
        ang_q += 180
    elif ang_q > 90:
        ang_q -= 180
    rad_q = np.radians(ang_q)
    nx_q, ny_q = np.sin(rad_q), -np.cos(rad_q)
    lq_pos = fig.transFigure.inverted().transform((mid_q[0] + 74 * nx_q, mid_q[1] + 74 * ny_q))
    fig.text(
        lq_pos[0], lq_pos[1],
        r"动量 $q_y\,(k_0)$",
        rotation=ang_q,
        ha="center", va="center",
        fontsize=11.0, color="#111111",
    )

    # Glossy spheres D1 (front vertex of U-curve) and D2 (upper-right endpoint)
    d1_pt = (0.0, 0.72, 0.04)
    d2_pt = (float(q_right[-1]), float(d_right[-1]), 0.14)

    fx1, fy1 = _draw_glossy_sphere(fig, ax, *d1_pt, colors, radius_px=7.0)
    fx2, fy2 = _draw_glossy_sphere(fig, ax, *d2_pt, colors, radius_px=7.0)

    fig.text(fx1 + 0.025, fy1 - 0.020, r"$D_1$", fontsize=12.0, ha="left", va="center", color="#111111")
    fig.text(fx2 + 0.025, fy2 + 0.008, r"$D_2$", fontsize=12.0, ha="left", va="center", color="#111111")

    # Align title '实验观测' and panel label 'c' cleanly directly above back-top box edge
    ang_top, mid_top = _axis_angle_deg((q_min, y_max, z_max), (q_max, y_max, z_max))
    if ang_top < -90:
        ang_top += 180
    elif ang_top > 90:
        ang_top -= 180
    rad_top = np.radians(ang_top)
    nx_t, ny_t = -np.sin(rad_top), np.cos(rad_top)
    if ny_t < 0:
        nx_t, ny_t = -nx_t, -ny_t
    title_pos = fig.transFigure.inverted().transform((mid_top[0] + 19 * nx_t, mid_top[1] + 19 * ny_t))
    fig.text(
        title_pos[0], title_pos[1],
        "实验观测",
        fontsize=13.0, ha="center", va="center", rotation=ang_top, color="#111111",
    )

    c_fx, c_fy, _ = _project_to_fig(fig, ax, q_min, y_max, z_max)
    fig.text(
        c_fx - 0.048, c_fy + 0.052,
        "c", fontsize=16.5, fontweight="bold", ha="left", va="bottom", color="#000000",
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
