import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        if env_pal or env_custom:
            pal = get_palette("auto")
            template_col = pal[0] if len(pal) > 0 else "#E81C24"
            opt_col = pal[1] if len(pal) > 1 else "#111111"
        else:
            template_col = "#E81C24"
            opt_col = "#111111"
        return cmap, opt_col, template_col

    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) >= 3:
            cmap = LinearSegmentedColormap.from_list("custom_div", [pal[0], "#F5F5F5", pal[1]])
            return cmap, "#111111", pal[2]
        cmap = LinearSegmentedColormap.from_list("custom_div", [pal[0], "#F5F5F5", pal[-1]])
        return cmap, "#111111", "#E81C24"

    # Default exact RdBu-like diverging palette matching the reference swatches
    stops = [
        (0.00, "#67001F"),
        (0.14, "#8E1B32"),
        (0.24, "#B5363E"),
        (0.33, "#D96A5A"),
        (0.42, "#F2B295"),
        (0.49, "#F6EFEA"),
        (0.56, "#D0E5F0"),
        (0.68, "#7DB1D0"),
        (0.80, "#3E80B3"),
        (0.91, "#16508A"),
        (1.00, "#053061"),
    ]
    cmap = LinearSegmentedColormap.from_list("ref_rdbu", stops)
    return cmap, "#0A0A0C", "#F2151C"


def _generate_data(seed=42):
    rng = np.random.default_rng(seed)
    xs, ys, zs, iters = [], [], [], []

    def add_group(x, y, z, t):
        # NOTE: at elev=-18, azim=-135:
        #   screen-left edge  = y (+80 left -> -60 front)
        #   screen-right edge = x (-60 front -> +80 right)
        xs.append(x)
        ys.append(y)
        zs.append(z)
        iters.append(t)

    # 1. Early sparse vertical descent trail from template (iter 0 - 1.5k)
    n_trail = 36
    z_trail = rng.uniform(210, 380, n_trail)
    spread = 7.0 + (390.0 - z_trail) * 0.14
    x_trail = rng.normal(-2, spread * 0.85, n_trail)
    y_trail = rng.normal(2, spread * 0.85, n_trail)
    t_trail = np.clip((395 - z_trail) * 6.5 + rng.normal(0, 200, n_trail), 0, 2200)
    add_group(x_trail, y_trail, z_trail, t_trail)

    # 2. Broad central deep-crimson pyramid / mountain (iter 0.8k - 6.0k, z ~ 98 - 205)
    n_cone = 2100
    u = rng.beta(1.7, 1.25, n_cone)
    z_cone = 98.0 + (1.0 - u) * 105.0 + rng.normal(0, 4.0, n_cone)
    r_scale = 8.0 + u * 40.0
    ang = rng.uniform(0, 2 * np.pi, n_cone)
    rad = np.sqrt(rng.uniform(0, 1, n_cone)) * r_scale
    x_cone = 4.0 + rad * np.cos(ang) + rng.normal(0, 4.0, n_cone)
    y_cone = 6.0 + rad * np.sin(ang) + rng.normal(0, 4.0, n_cone)
    t_cone = np.clip(900 + u * 3500 + rng.normal(0, 550, n_cone), 200, 5600)
    add_group(x_cone, y_cone, z_cone, t_cone)

    # Tight dense crimson apex cap around z=152-200
    n_cap = 600
    z_cap = rng.normal(168, 15, n_cap)
    x_cap = rng.normal(2, 13, n_cap)
    y_cap = rng.normal(6, 13, n_cap)
    t_cap = rng.uniform(300, 2500, n_cap)
    add_group(x_cap, y_cap, z_cap, t_cap)

    # 3. Broad dark-crimson horizontal skirt & right-back wing (kept clearly behind/above blue clusters)
    n_skirt = 950
    ang_s = rng.uniform(0, 2 * np.pi, n_skirt)
    rad_s = rng.uniform(16, 60, n_skirt)
    x_skirt = 8.0 + rad_s * np.cos(ang_s) + rng.normal(0, 4.5, n_skirt)
    y_skirt = 10.0 + rad_s * np.sin(ang_s) + rng.normal(0, 4.5, n_skirt)
    z_skirt = 114.0 - 0.14 * rad_s + rng.normal(0, 9.0, n_skirt)
    t_skirt = rng.uniform(1200, 5400, n_skirt)
    add_group(x_skirt, y_skirt, z_skirt, t_skirt)

    # Right crimson lobe peeking behind right blue cluster
    n_rw = 280
    add_group(
        rng.normal(42, 13, n_rw),
        rng.normal(2, 12, n_rw),
        rng.normal(110, 9, n_rw),
        rng.uniform(1400, 4500, n_rw),
    )

    # Far-left sparse crimson dots
    n_ls = 22
    add_group(
        rng.normal(-14, 12, n_ls),
        rng.normal(52, 10, n_ls),
        rng.uniform(100, 145, n_ls),
        rng.uniform(800, 4200, n_ls),
    )

    # Helper for dense clusters (in camera coordinates: y increases LEFT, x increases RIGHT)
    def add_cluster(cx, cy, cz, sx, sy, sz, n_total, theta=0.0, t_min=26000, t_max=35000):
        pts = rng.normal(0, 1, (n_total, 3))
        norms = np.linalg.norm(pts, axis=1, keepdims=True)
        radii = rng.uniform(0.05, 1.0, (n_total, 1)) ** 0.45
        pts = pts / np.maximum(norms, 1e-6) * radii

        ct, st = np.cos(theta), np.sin(theta)
        lx = pts[:, 0] * sx
        ly = pts[:, 1] * sy
        lz = pts[:, 2] * sz

        rx = lx * ct - ly * st + cx
        ry = lx * st + ly * ct + cy
        rz = lz + cz

        radial = radii.ravel()
        t_val = t_max - (radial ** 1.35) * (t_max - t_min) * 0.65 + rng.normal(0, 1900, n_total)
        t_val = np.clip(t_val, t_min, t_max)
        add_group(rx, ry, rz, t_val)

    # 4. Thin coral / peach / off-white transition rim tucked slightly behind/under blue clusters
    add_cluster(-10, -16, 48, 43, 31, 16, 620, theta=-0.22, t_min=10500, t_max=20500)
    add_cluster(30, -12, 76, 30, 20, 10, 380, theta=0.35, t_min=10000, t_max=21000)

    # 5. Four distinct dense deep-blue optimized clusters (iter 26k - 35k) popping cleanly in front
    # 5a. Main huge front-center oval cluster (forward & bold deep navy)
    add_cluster(-14, -24, 52, 43, 32, 18, 4600, theta=-0.22, t_min=26500, t_max=35000)
    add_cluster(-16, -26, 51, 30, 21, 13, 2000, theta=-0.22, t_min=30800, t_max=35000)

    # 5b. Upper-left large rounded blue cluster
    add_cluster(-16, 36, 80, 26, 30, 19, 2500, theta=-0.20, t_min=26500, t_max=35000)
    add_cluster(-16, 38, 81, 17, 19, 13, 1000, theta=-0.20, t_min=30800, t_max=35000)

    # 5c. Far-left smaller pinched lobe clusters
    add_cluster(-28, 58, 58, 14, 15, 11, 720, theta=0.15, t_min=27500, t_max=35000)
    add_cluster(-34, 65, 70, 10, 11, 9, 340, theta=0.0, t_min=28500, t_max=35000)
    add_cluster(-40, 48, 54, 9, 10, 9, 280, theta=0.0, t_min=28500, t_max=35000)

    # 5d. Right elongated flat disc cluster (clearly elevated & forward beside upper-left cluster)
    add_cluster(30, -18, 82, 29, 20, 10, 2200, theta=0.35, t_min=26500, t_max=35000)
    add_cluster(30, -18, 83, 20, 13, 6, 850, theta=0.35, t_min=30800, t_max=35000)

    x_all = np.concatenate(xs)
    y_all = np.concatenate(ys)
    z_all = np.concatenate(zs)
    t_all = np.concatenate(iters)

    # Keep points cleanly inside axis box
    mask = (
        (x_all >= -68) & (x_all <= 88) &
        (y_all >= -68) & (y_all <= 88) &
        (z_all >= 22) & (z_all <= 395)
    )
    x_all, y_all, z_all, t_all = x_all[mask], y_all[mask], z_all[mask], t_all[mask]

    # Separate early crimson/coral points and late blue points for crisp foreground depth
    # (6. Optimized candidate diamonds (◆) positioned along front rim, lower-left, and right gap)
    opt_pts = np.array([
        # Lower front edge below main cluster (closest to camera)
        [-48, -32, 31],
        [-42, -40, 32],
        [-36, -46, 33],
        [-28, -50, 34],
        [-20, -46, 31],
        [-12, -52, 32],
        [-2, -48, 34],
        [8, -46, 35],
        # Isolated low front-left diamonds
        [-58, 6, 26],
        [-52, -8, 30],
        # Inside main cluster
        [-20, -24, 48],
        [-4, 10, 68],
        # Right gap & edge between main and right clusters
        [14, -28, 61],
        [18, -42, 58],
        [26, -46, 56],
        [32, -44, 60],
        [36, -34, 58],
        [42, -32, 62],
        [46, -40, 64],
        [52, -32, 65],
        [46, -20, 69],
    ], dtype=float)

    # 7. Reference template marker (+) near top center
    tmpl_pt = np.array([-3.0, 2.0, 386.0])

    return x_all, y_all, z_all, t_all, opt_pts, tmpl_pt


def build_figure():
    cmap, opt_col, tmpl_col = _resolve_colors()
    x_all, y_all, z_all, t_all, opt_pts, tmpl_pt = _generate_data(seed=42)

    # Match reference aspect ratio 973/1128 = 0.863
    fig = plt.figure(figsize=(6.48, 7.51), facecolor="#FFFFFF")
    ax = fig.add_axes([0.03, 0.06, 0.76, 0.87], projection="3d", facecolor="#FFFFFF")

    # Configure transparent panes with clean light-gray gridlines
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.set_pane_color((1.0, 1.0, 1.0, 0.0))
        axis.pane.set_edgecolor((0.72, 0.72, 0.72, 0.40))
        axis.pane.set_linewidth(0.50)
        axis._axinfo["grid"]["color"] = (0.58, 0.58, 0.58, 0.40)
        axis._axinfo["grid"]["linewidth"] = 0.46
        axis._axinfo["axisline"]["color"] = (0.28, 0.28, 0.28, 0.80)
        axis._axinfo["axisline"]["linewidth"] = 0.60

    # Keep top x/y axis border faint gray; draw crisp dark bottom front edges manually below
    ax.xaxis._axinfo["axisline"]["color"] = (0.65, 0.65, 0.65, 0.45)
    ax.yaxis._axinfo["axisline"]["color"] = (0.65, 0.65, 0.65, 0.45)

    x_lo, x_hi = -70, 92
    y_lo, y_hi = -70, 92
    z_lo, z_hi = 20, 405
    ax.set_xlim(x_lo, x_hi)
    ax.set_ylim(y_lo, y_hi)
    ax.set_zlim(z_lo, z_hi)

    # Tall prism aspect + slightly upward-looking perspective matching reference geometry
    ax.set_box_aspect((1.0, 1.0, 2.22), zoom=1.18)
    ax.set_proj_type("persp", focal_length=0.52)
    ax.view_init(elev=-18, azim=-135)

    # Crisp bottom front edges matching reference frame
    ax.plot([x_lo, x_lo], [y_lo, y_hi], [z_lo, z_lo], color="#333333", lw=0.65, zorder=1)
    ax.plot([x_lo, x_hi], [y_lo, y_lo], [z_lo, z_lo], color="#333333", lw=0.65, zorder=1)

    # Scatter ALL main points in ONE Path3DCollection so Matplotlib depth-sorts correctly,
    # keeping early crimson pyramid above and dense deep-blue clusters crisp in front!
    norm = Normalize(vmin=0, vmax=35000)
    # Give latest deep-blue points slightly larger size & rich opacity
    pt_sizes = np.where(t_all >= 21000, 10.8, np.where(t_all >= 10000, 7.8, 8.8))
    colors = cmap(norm(t_all))
    colors[:, 3] = np.where(t_all >= 21000, 0.90, np.where(t_all >= 10000, 0.78, 0.85))
    ax.scatter(
        x_all, y_all, z_all,
        c=colors,
        s=pt_sizes,
        edgecolors="none",
        depthshade=False,
        zorder=3,
    )

    # Template marker (+) at top
    ax.scatter(
        [tmpl_pt[0]], [tmpl_pt[1]], [tmpl_pt[2]],
        marker="+",
        s=205,
        c=[tmpl_col],
        linewidths=2.6,
        depthshade=False,
        zorder=10,
    )

    # Optimized candidate markers (◆)
    ax.scatter(
        opt_pts[:, 0], opt_pts[:, 1], opt_pts[:, 2],
        marker="D",
        s=23,
        c=[opt_col],
        edgecolors=opt_col,
        linewidths=0.25,
        depthshade=False,
        zorder=9,
    )

    # Keep gridlines for x/y ticks, hide auto top x/y tick labels so they don't hit the legend
    xy_ticks = [-60, -40, -20, 0, 20, 40, 60, 80]
    ax.set_xticks(xy_ticks)
    ax.set_yticks(xy_ticks)
    ax.set_zticks([50, 100, 150, 200, 250, 300, 350, 400])
    ax.set_xticklabels([])
    ax.set_yticklabels([])
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.tick_params(axis="x", length=0, pad=0)
    ax.tick_params(axis="y", length=0, pad=0)
    ax.tick_params(axis="z", which="major", labelsize=9.2, pad=4, colors="#1A1A1A", length=0)

    # Draw crisp bottom tick labels directly underneath the bottom front-left & front-right edges
    for tv in xy_ticks:
        ax.text(
            x_lo - 11, tv, z_lo - 6, str(tv),
            fontsize=8.2, color="#1A1A1A",
            ha="center", va="top",
        )
        ax.text(
            tv, y_lo - 11, z_lo - 6, str(tv),
            fontsize=8.2, color="#1A1A1A",
            ha="center", va="top",
        )

    ax.set_zlabel("目标指标均值", fontsize=11.5, color="#111111", labelpad=11)

    # Clean bottom horizontal axis labels with zero overlap
    fig.text(0.245, 0.048, "潜空间维度 1", fontsize=11.6, color="#111111", ha="center", va="center")
    fig.text(0.605, 0.048, "潜空间维度 2", fontsize=11.6, color="#111111", ha="center", va="center")

    # Panel label 'b'
    fig.text(0.032, 0.935, "b", fontsize=18.5, fontweight="bold", color="#000000", ha="left", va="center")

    # Top horizontal legend
    legend_handles = [
        Line2D(
            [0], [0],
            marker="D",
            color="none",
            markerfacecolor=opt_col,
            markeredgecolor=opt_col,
            markersize=8.2,
            label="优化候选样本",
        ),
        Line2D(
            [0], [0],
            marker="+",
            color="none",
            markeredgecolor=tmpl_col,
            markeredgewidth=2.5,
            markersize=9.8,
            label="基准模板",
        ),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.080, 0.952),
        ncol=2,
        frameon=False,
        fontsize=11.5,
        handletextpad=0.35,
        columnspacing=1.2,
    )

    # Right colorbar
    cax = fig.add_axes([0.805, 0.055, 0.052, 0.835])
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical")
    cb.set_ticks([0, 5000, 10000, 15000, 20000, 25000, 30000, 35000])
    cb.set_ticklabels(["0", "5k", "10k", "15k", "20k", "25k", "30k", "35k"])
    cb.ax.tick_params(labelsize=9.4, length=3.2, width=0.8, pad=4, colors="#111111")
    cb.outline.set_linewidth(0.85)
    cb.outline.set_edgecolor("#111111")
    cb.set_label("优化迭代次数", fontsize=11.5, color="#111111", rotation=270, labelpad=19)

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
