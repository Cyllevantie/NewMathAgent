# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import (
    Ellipse,
    FancyArrowPatch,
    PathPatch,
    Polygon,
    Rectangle,
)
from matplotlib.path import Path as MplPath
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


def _resolve_colors():
    """Return exact reference palette by default; swap cleanly under env overrides."""
    has_palette = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_palette:
        pal = get_palette("auto")
        opto_blue = pal[0]
        opto_light = mcolors.to_hex(
            np.clip(0.55 * np.array(mcolors.to_rgb(opto_blue)) + 0.45, 0.0, 1.0)
        )
        ctrl_gray = pal[2] if len(pal) > 2 else "#64748B"
        median_red = pal[1] if len(pal) > 1 else "#D946EF"
        probe_edge = pal[3] if len(pal) > 3 else "#1F2937"
    else:
        opto_blue = "#2E6BFA"
        opto_light = "#89ACFC"
        ctrl_gray = "#7D7D7D"
        median_red = "#EC1C24"
        probe_edge = "#1F2937"

    if cmap_env:
        hm_cmap = plt.get_cmap(cmap_env)
    elif has_palette:
        # Derive a visibly distinct continuous colormap for recolor verification
        pal = get_palette("auto")
        c0 = "#0B1020"
        c1 = pal[2] if len(pal) > 2 else pal[0]
        c2 = pal[0]
        c3 = pal[1] if len(pal) > 1 else "#38BDF8"
        c4 = "#FEF9C3"
        hm_cmap = mcolors.LinearSegmentedColormap.from_list(
            "rf_recolor", [c0, c1, c2, c3, c4], N=256
        )
    else:
        hm_cmap = mcolors.LinearSegmentedColormap.from_list(
            "rf_magma_exact",
            [
                (0.00, "#020209"),
                (0.14, "#181030"),
                (0.30, "#4B2362"),
                (0.48, "#8A366E"),
                (0.67, "#CB4F5E"),
                (0.84, "#F5935E"),
                (1.00, "#FCEBA8"),
            ],
            N=256,
        )

    return {
        "opto": opto_blue,
        "opto_light": opto_light,
        "ctrl": ctrl_gray,
        "red": median_red,
        "probe_edge": probe_edge,
        "cmap": hm_cmap,
    }


def _generate_data():
    """Generate deterministic synthetic dataset matching Nature Neurosci Fig. 2 structure."""
    rng = np.random.default_rng(20260717)

    # Spatial and temporal grids for heatmaps (panel b)
    n_y = 23  # spatial bins from -65° to +65°
    n_t = 32  # time bins from -0.075 s to +0.275 s
    y_deg = np.linspace(-65.0, 65.0, n_y)
    t_sec = np.linspace(-0.075, 0.275, n_t)
    TT, YY = np.meshgrid(t_sec, y_deg)

    def make_rf(amp, t0=0.118, st_pre=0.028, st_post=0.044, sy=12.2, noise_std=0.022):
        # Slightly asymmetric temporal envelope (faster rise, slower tail)
        st = np.where(TT < t0, st_pre, st_post)
        env_t = np.exp(-0.5 * ((TT - t0) / st) ** 2)
        env_y = np.exp(-0.5 * (YY / sy) ** 2)
        rf = amp * env_t * env_y
        # Secondary vertical spread near peak time mirroring reference RF maps
        streak = amp * 0.22 * np.exp(-0.5 * ((TT - (t0 + 0.008)) / 0.032) ** 2) * np.exp(
            -0.5 * (YY / 32.0) ** 2
        )
        noise = rng.normal(0.0, noise_std, size=rf.shape)
        col_jit = rng.normal(0.0, 0.014, size=(1, n_t))
        return np.clip(rf + streak + noise + col_jit, 0.0, 1.0)

    # Row 0: A1 (strong suppression), Row 1: A2 (partial), Row 2: B1 (partial)
    rf_maps = [
        (
            make_rf(1.00, t0=0.116, st_pre=0.028, st_post=0.043, sy=11.6, noise_std=0.022),
            make_rf(0.11, t0=0.120, st_pre=0.030, st_post=0.042, sy=13.0, noise_std=0.018),
        ),
        (
            make_rf(0.99, t0=0.120, st_pre=0.029, st_post=0.045, sy=12.4, noise_std=0.024),
            make_rf(0.54, t0=0.118, st_pre=0.029, st_post=0.042, sy=12.8, noise_std=0.022),
        ),
        (
            make_rf(1.00, t0=0.118, st_pre=0.028, st_post=0.044, sy=12.2, noise_std=0.023),
            make_rf(0.49, t0=0.117, st_pre=0.030, st_post=0.041, sy=12.8, noise_std=0.022),
        ),
    ]

    # Spatial profiles at peak time (panel c): 9 bins from -40° to +40°
    x_prof = np.linspace(-40.0, 40.0, 9)
    profiles = [
        # (ctrl_mean, ctrl_sem, opto_mean, opto_sem)
        (
            np.array([0.09, 0.11, 0.24, 0.56, 1.00, 0.55, 0.25, 0.10, 0.05]),
            np.array([0.02, 0.02, 0.03, 0.03, 0.01, 0.03, 0.03, 0.02, 0.02]),
            np.array([0.09, 0.08, 0.09, 0.16, 0.09, 0.10, 0.07, 0.02, 0.06]),
            np.array([0.025, 0.025, 0.025, 0.030, 0.025, 0.025, 0.025, 0.020, 0.020]),
        ),
        (
            np.array([0.11, 0.14, 0.30, 0.65, 1.00, 0.66, 0.34, 0.12, 0.16]),
            np.array([0.025, 0.025, 0.030, 0.030, 0.01, 0.030, 0.030, 0.025, 0.025]),
            np.array([0.03, 0.08, 0.18, 0.30, 0.38, 0.26, 0.14, 0.01, -0.02]),
            np.array([0.025, 0.025, 0.030, 0.035, 0.038, 0.032, 0.028, 0.025, 0.022]),
        ),
        (
            np.array([0.05, 0.14, 0.29, 0.65, 1.00, 0.64, 0.33, 0.12, 0.04]),
            np.array([0.020, 0.025, 0.030, 0.032, 0.01, 0.032, 0.030, 0.022, 0.020]),
            np.array([0.11, 0.09, 0.18, 0.34, 0.41, 0.22, 0.05, 0.05, 0.04]),
            np.array([0.025, 0.025, 0.028, 0.032, 0.035, 0.030, 0.025, 0.022, 0.022]),
        ),
    ]

    # Scatter data (panel d): Control vs Opto peak responses (Δ/s)
    # Row 0: A1 (n=106), Row 1: A2 (n=95), Row 2: B1 (n=101)
    def gen_scatter(n, mean_x, slope, noise_y, outliers=None):
        x = np.clip(rng.gamma(shape=2.6, scale=mean_x / 2.6, size=n) + 0.6, 0.5, 18.8)
        y = slope * x + rng.normal(0.0, noise_y, size=n)
        if outliers is not None:
            for ox, oy in outliers:
                x[rng.integers(0, n)] = ox
                y[rng.integers(0, n)] = oy
        return x, np.clip(y, -5.2, 16.5)

    x1, y1 = gen_scatter(106, 4.1, 0.05, 1.15)
    # Add a few high-control points near y=0..9 mirroring reference
    x1[-5:] = np.array([14.2, 17.6, 13.8, 13.5, 9.6])
    y1[-5:] = np.array([8.8, 3.3, -4.1, 2.9, 1.1])

    x2, y2 = gen_scatter(95, 4.0, 0.35, 1.55)
    x2[-5:] = np.array([13.5, 15.8, 11.4, 14.5, 10.2])
    y2[-5:] = np.array([8.4, 9.6, 7.2, 2.9, -2.1])

    x3, y3 = gen_scatter(101, 4.0, 0.33, 1.50)
    x3[-5:] = np.array([16.5, 15.2, 13.4, 14.2, 10.8])
    y3[-5:] = np.array([10.5, 9.8, 8.7, 5.2, 6.9])

    scatters = [(x1, y1), (x2, y2), (x3, y3)]

    # Histogram of magnitude of suppression (%) (panel e)
    # Bin edges from -25% to 125% (12 bins of 12.5% each)
    bin_edges = np.linspace(-25.0, 125.0, 13)
    # (significant/core count, total count including lighter outer tail), median %
    # Visually matched closely to reference panel e
    hists = [
        (
            np.array([0, 0, 0, 3, 2, 5, 11, 14, 11, 16, 15, 14], dtype=float),
            np.array([0, 0, 0, 3, 2, 5, 15, 16, 12, 16, 15, 15], dtype=float),
            95.0,
        ),
        (
            np.array([4, 3, 4, 3, 5, 14, 4, 5, 10, 6, 4, 4], dtype=float),
            np.array([12, 3, 4, 3, 5, 15, 4, 5, 13, 11, 4, 16], dtype=float),
            67.0,
        ),
        (
            np.array([2, 3, 4, 5, 8, 12, 8, 13, 9, 4, 2, 2], dtype=float),
            np.array([8, 3, 4, 5, 8, 15, 8, 15, 13, 7, 3, 8], dtype=float),
            68.0,
        ),
    ]

    meta = [
        {"code": "A1", "n": 106},
        {"code": "A2", "n": 95},
        {"code": "B1", "n": 101},
    ]

    return y_deg, t_sec, rf_maps, x_prof, profiles, scatters, bin_edges, hists, meta


def _draw_panel_a(fig, colors):
    """Draw schematic network topology and interleaved trial timing diagram."""
    fig_w, fig_h = fig.get_size_inches()
    ax_w_frac, ax_h_frac = 0.166, 0.92
    ax = fig.add_axes([0.008, 0.018, ax_w_frac, ax_h_frac])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Data-coordinate aspect ratio factor so Ellipses render as true circles
    y_per_x = (ax_w_frac * fig_w) / (ax_h_frac * fig_h)

    def add_true_circle(cx, cy, diam_x, color, zorder=4):
        ax.add_patch(
            Ellipse(
                (cx, cy),
                width=diam_x,
                height=diam_x * y_per_x,
                facecolor=color,
                edgecolor="none",
                zorder=zorder,
            )
        )

    # Top title: "抑制" (blue) + "源端网络" (black)
    ax.text(0.09, 0.955, "抑制", color=colors["opto"], fontsize=10.5, ha="left", va="center")
    ax.text(0.35, 0.955, "源端网络", color="#111111", fontsize=10.5, ha="left", va="center")
    ax.text(0.09, 0.916, "模块配置", color="#111111", fontsize=10.0, ha="left", va="center")

    # Config text (desensitized)
    ax.text(0.06, 0.860, "通道 K-12", color="#1A1A1A", fontsize=8.6, style="italic", ha="left", va="center")
    ax.text(0.06, 0.829, "× 驱动 S-02", color="#1A1A1A", fontsize=8.6, style="italic", ha="left", va="center")
    ax.text(0.06, 0.798, "闭环触发", color="#1A1A1A", fontsize=8.6, style="italic", ha="left", va="center")

    # Outer domain boundary (smooth right-side contour enclosing schematic)
    verts = [
        (0.07, 0.45),
        (0.03, 0.56),
        (0.08, 0.72),
        (0.38, 0.82),
        (0.75, 0.88),
        (0.95, 0.87),
        (0.96, 0.72),
        (0.97, 0.54),
        (0.94, 0.40),
        (0.78, 0.37),
        (0.54, 0.38),
        (0.28, 0.39),
        (0.07, 0.45),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CLOSEPOLY,
    ]
    ax.add_patch(
        PathPatch(
            MplPath(verts, codes),
            facecolor="none",
            edgecolor="#B0B0B0",
            linewidth=1.8,
            zorder=1,
        )
    )

    # Target recording patch (upper right gray polygon)
    ax.add_patch(
        Polygon(
            [(0.83, 0.70), (0.93, 0.69), (0.92, 0.58), (0.82, 0.59)],
            closed=True,
            facecolor="#D4D6DC",
            edgecolor="#2B2B2B",
            linewidth=1.0,
            zorder=2,
        )
    )

    # Probe icon pointing into the target patch
    ax.add_patch(
        Polygon(
            [(0.61, 0.690), (0.65, 0.710), (0.83, 0.648), (0.815, 0.630)],
            closed=True,
            facecolor="#E5E7ED",
            edgecolor="#222222",
            linewidth=0.9,
            zorder=4,
        )
    )
    ax.plot([0.822, 0.880], [0.640, 0.620], color="#222222", linewidth=1.1, zorder=5)
    for frac in (0.35, 0.55, 0.72):
        px = 0.65 + frac * (0.83 - 0.65)
        py = 0.710 + frac * (0.648 - 0.710)
        ax.plot([px, px - 0.015], [py, py - 0.020], color="#222222", linewidth=0.55, zorder=5)

    ax.text(0.67, 0.770, "记录前端", color="#111111", fontsize=8.3, ha="center", va="center")
    ax.text(0.67, 0.738, "空间响应", color="#111111", fontsize=8.3, ha="center", va="center")

    # Source network sub-regions (bottom gray patches)
    ax.add_patch(
        Polygon(
            [
                (0.27, 0.43),
                (0.25, 0.50),
                (0.32, 0.58),
                (0.47, 0.61),
                (0.55, 0.54),
                (0.59, 0.46),
                (0.50, 0.41),
            ],
            closed=True,
            facecolor="#9FA4AD",
            edgecolor="#222222",
            linewidth=1.0,
            zorder=2,
        )
    )
    ax.add_patch(
        Polygon(
            [(0.52, 0.56), (0.63, 0.61), (0.71, 0.57), (0.68, 0.50), (0.58, 0.50)],
            closed=True,
            facecolor="#9FA4AD",
            edgecolor="#222222",
            linewidth=1.0,
            zorder=2,
        )
    )

    # True circular perturbation blue sites
    add_true_circle(0.365, 0.505, 0.135, colors["opto"], zorder=4)
    add_true_circle(0.495, 0.465, 0.135, colors["opto"], zorder=4)
    add_true_circle(0.630, 0.553, 0.112, colors["opto"], zorder=4)

    # Curved black projection arrows kept cleanly inside the outer silhouette
    ax.add_patch(
        FancyArrowPatch(
            (0.355, 0.532),
            (0.790, 0.688),
            connectionstyle="arc3,rad=-0.16",
            arrowstyle="-|>,head_length=4.5,head_width=2.8",
            color="#111111",
            linewidth=1.55,
            zorder=5,
        )
    )
    ax.add_patch(
        FancyArrowPatch(
            (0.675, 0.522),
            (0.855, 0.598),
            connectionstyle="arc3,rad=0.14",
            arrowstyle="-|>,head_length=4.5,head_width=2.8",
            color="#111111",
            linewidth=1.55,
            zorder=5,
        )
    )
    ax.add_patch(
        FancyArrowPatch(
            (0.415, 0.518),
            (0.575, 0.552),
            connectionstyle="arc3,rad=-0.16",
            arrowstyle="-|>,head_length=3.5,head_width=2.2",
            color="#111111",
            linewidth=1.15,
            zorder=5,
        )
    )

    # Sub-region labels
    ax.text(0.125, 0.532, "双通道", color="#111111", fontsize=8.0, ha="center", va="center")
    ax.text(0.125, 0.497, "A1", color=colors["opto"], fontsize=8.6, ha="center", va="center")
    ax.text(0.34, 0.376, "主区", color="#111111", fontsize=8.2, ha="center", va="center")
    ax.text(0.72, 0.382, "单通道", color="#111111", fontsize=8.0, ha="center", va="center")
    ax.text(0.72, 0.347, "A2", color=colors["opto"], fontsize=8.6, ha="center", va="center")
    ax.text(0.83, 0.525, "级联", color=colors["opto"], fontsize=8.0, ha="center", va="center")
    ax.text(0.83, 0.490, "B1", color=colors["opto"], fontsize=8.4, ha="center", va="center")

    # Legend dot (true circle)
    add_true_circle(0.14, 0.300, 0.130, colors["opto"], zorder=4)
    ax.text(0.245, 0.300, "抑制位点", color=colors["opto"], fontsize=9.0, ha="left", va="center")

    # Bottom timing diagram: Control trial vs Opto trial (lifted for generous bottom margin)
    ax.text(0.05, 0.228, "对照工况", color=colors["ctrl"], fontsize=9.0, ha="left", va="center")
    ax.text(0.05, 0.188, "脉冲", color="#111111", fontsize=8.0, ha="left", va="center")

    def draw_pulse_train(y_base, height=0.026):
        xs = [0.22]
        ys = [y_base]
        x = 0.26
        for _ in range(10):
            xs.extend([x, x, x + 0.022, x + 0.022, x + 0.056])
            ys.extend([y_base, y_base + height, y_base + height, y_base, y_base])
            x += 0.056
        xs.append(0.92)
        ys.append(y_base)
        ax.plot(xs, ys, color="#111111", linewidth=1.05, solid_capstyle="butt")

    draw_pulse_train(0.176)

    # Interleaved double curved arrow
    ax.add_patch(
        FancyArrowPatch(
            (0.095, 0.168),
            (0.095, 0.114),
            connectionstyle="arc3,rad=0.45",
            arrowstyle="<|-|>,head_length=3.0,head_width=2.0",
            color="#333333",
            linewidth=1.0,
        )
    )
    ax.text(0.175, 0.141, "交替", color="#111111", fontsize=8.6, ha="left", va="center")

    # Opto trial
    ax.text(0.05, 0.104, "抑制工况", color=colors["opto"], fontsize=9.0, ha="left", va="center")
    ax.text(0.05, 0.068, "调控", color=colors["opto"], fontsize=8.0, ha="left", va="center")
    ax.plot(
        [0.22, 0.26, 0.295, 0.81, 0.845, 0.92],
        [0.056, 0.056, 0.083, 0.083, 0.056, 0.056],
        color=colors["opto"],
        linewidth=1.1,
    )
    ax.text(0.55, 0.068, "持续 5 s", color=colors["opto"], fontsize=7.8, ha="center", va="center")

    ax.text(0.05, 0.032, "脉冲", color="#111111", fontsize=8.0, ha="left", va="center")
    draw_pulse_train(0.020)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    y_deg, t_sec, rf_maps, x_prof, profiles, scatters, bin_edges, hists, meta = _generate_data()

    # Exact aspect ratio 2110 x 1154 = 1.8284
    fig = plt.figure(figsize=(10.55, 5.77), facecolor="#FFFFFF")

    # Lock full canvas bounding box under bbox_inches="tight"
    fig.add_artist(
        Rectangle(
            (0.0, 0.0),
            1.0,
            1.0,
            transform=fig.transFigure,
            facecolor="none",
            edgecolor="#FFFFFF",
            linewidth=0.3,
        )
    )

    # Panel letters a–e
    panel_letters = [
        ("a", 0.008),
        ("b", 0.178),
        ("c", 0.512),
        ("d", 0.701),
        ("e", 0.868),
    ]
    for label, x_pos in panel_letters:
        fig.text(x_pos, 0.963, label, fontsize=13.5, fontweight="bold", color="#0A0A0A", ha="left", va="center")

    # Panel a: schematic & timing diagram
    _draw_panel_a(fig, colors)

    # Layout constants for 3 rows across panels b, c, d, e
    row_bottoms = [0.642, 0.372, 0.102]
    row_h = 0.206

    # Column geometry (generous left margin on panel b so y-label never touches -40°)
    b_left_x, b_right_x, b_w = 0.242, 0.380, 0.123
    c_x, c_w = 0.550, 0.130
    d_x, d_w = 0.737, 0.113  # square: 0.113*10.55 ≈ 1.192 in vs 0.206*5.77 ≈ 1.189 in
    e_x, e_w = 0.876, 0.082

    # Super-titles / column headers
    fig.text((b_left_x + b_right_x + b_w) / 2.0, 0.950, "前端空间响应图", fontsize=10.5, color="#111111", ha="center", va="center")
    fig.text(b_left_x + b_w / 2.0, 0.902, "对照", fontsize=9.8, color=colors["ctrl"], ha="center", va="center")
    fig.text(b_right_x + b_w / 2.0, 0.902, "抑制", fontsize=9.8, color=colors["opto"], ha="center", va="center")

    fig.text(c_x + c_w / 2.0, 0.935, "峰值时刻\n空间轮廓", fontsize=10.0, color="#111111", ha="center", va="center", linespacing=1.18)
    fig.text(d_x + d_w / 2.0, 0.935, "前端节点\n峰值响应", fontsize=10.0, color="#111111", ha="center", va="center", linespacing=1.18)
    fig.text(e_x + e_w / 2.0 + 0.008, 0.935, "抑制幅度\n分布", fontsize=10.0, color="#111111", ha="center", va="center", linespacing=1.18)

    # Colorbar above top-left heatmap
    cax = fig.add_axes([b_left_x, 0.858, b_w * 0.82, 0.015])
    cb_grad = np.linspace(0, 1, 256).reshape(1, -1)
    cax.imshow(cb_grad, aspect="auto", cmap=colors["cmap"], vmin=0, vmax=1)
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_visible(False)
    fig.text(b_left_x - 0.004, 0.865, "0", fontsize=8.2, color="#111111", ha="right", va="center")
    fig.text(b_left_x + b_w * 0.82 + 0.004, 0.869, "最大值\nΔ/s", fontsize=7.6, color="#111111", ha="left", va="center", linespacing=1.05)

    # Shared Y-axis label for panel b (pushed well clear of -40° ticks)
    fig.text(0.188, (row_bottoms[0] + row_h + row_bottoms[2]) / 2.0, "刺激位置（按峰值对齐）", fontsize=9.8, color="#111111", rotation=90, ha="center", va="center")

    # Shared bottom labels for panels c, d, e
    fig.text(c_x + c_w / 2.0, 0.036, "刺激位置\n（按峰值对齐）", fontsize=9.2, color="#111111", ha="center", va="center", linespacing=1.18)
    fig.text(d_x + d_w / 2.0, 0.052, "对照", fontsize=9.5, color=colors["ctrl"], ha="center", va="center")

    # Loop over 3 conditions (rows)
    for r in range(3):
        yb = row_bottoms[r]
        info = meta[r]

        # ---- Panel b: Left (Control) & Right (Opto) Heatmaps ----
        for col_idx, x0 in enumerate((b_left_x, b_right_x)):
            ax_hm = fig.add_axes([x0, yb, b_w, row_h])
            ax_hm.imshow(
                rf_maps[r][col_idx],
                aspect="auto",
                origin="upper",
                extent=[t_sec[0], t_sec[-1], y_deg[-1], y_deg[0]],
                cmap=colors["cmap"],
                vmin=0.0,
                vmax=1.0,
                interpolation="nearest",
            )
            ax_hm.set_yticks([-40, 0, 40])
            if col_idx == 0:
                ax_hm.set_yticklabels(["−40°", "0°", "40°"], fontsize=8.4, color="#111111")
                ax_hm.tick_params(axis="y", length=3.5, width=0.8, pad=2.5)
            else:
                ax_hm.set_yticklabels([])
                ax_hm.tick_params(axis="y", length=0)

            ax_hm.set_xticks([])
            for sp in ax_hm.spines.values():
                sp.set_visible(False)

            # White top-left condition badge & bottom-left sample size on Opto heatmap
            if col_idx == 1:
                badge = Rectangle(
                    (0.0, 0.80),
                    0.40,
                    0.20,
                    transform=ax_hm.transAxes,
                    facecolor="#FFFFFF",
                    edgecolor="none",
                    zorder=5,
                )
                ax_hm.add_patch(badge)
                ax_hm.text(
                    0.04,
                    0.90,
                    info["code"],
                    transform=ax_hm.transAxes,
                    color=colors["opto"],
                    fontsize=9.6,
                    fontweight="bold",
                    ha="left",
                    va="center",
                    zorder=6,
                )
                ax_hm.text(
                    0.05,
                    0.11,
                    f"$n = {info['n']}$",
                    transform=ax_hm.transAxes,
                    color="#FFFFFF",
                    fontsize=8.6,
                    ha="left",
                    va="center",
                    zorder=6,
                )

            # Stimulus step waveform below each heatmap
            ax_st = fig.add_axes([x0, yb - 0.025, b_w, 0.015])
            ax_st.plot(
                [t_sec[0], 0.0, 0.0, 0.14, 0.14, t_sec[-1]],
                [0.0, 0.0, 1.0, 1.0, 0.0, 0.0],
                color="#111111",
                linewidth=0.95,
            )
            ax_st.set_xlim(t_sec[0], t_sec[-1])
            ax_st.set_ylim(-0.1, 1.25)
            ax_st.set_yticks([])
            for name in ("top", "right", "left", "bottom"):
                ax_st.spines[name].set_visible(False)

            if r == 2:
                ax_st.set_xticks([0.0, 0.1, 0.2])
                ax_st.set_xticklabels(["0", "0.1", "0.2 (s)"], fontsize=8.4, color="#111111")
                ax_st.tick_params(axis="x", length=3.0, width=0.8, pad=2.0)
            else:
                ax_st.set_xticks([])

        # ---- Panel c: Spatial profile at peak time ----
        ax_p = fig.add_axes([c_x, yb, c_w, row_h])
        c_mean, c_sem, o_mean, o_sem = profiles[r]

        ax_p.fill_between(x_prof, c_mean - c_sem, c_mean + c_sem, color=colors["ctrl"], alpha=0.26, linewidth=0)
        ax_p.plot(x_prof, c_mean, color=colors["ctrl"], linewidth=2.05, zorder=3)

        ax_p.fill_between(x_prof, o_mean - o_sem, o_mean + o_sem, color=colors["opto_light"], alpha=0.48, linewidth=0)
        ax_p.plot(x_prof, o_mean, color=colors["opto"], linewidth=2.05, zorder=4)

        ax_p.set_xlim(-42, 42)
        ax_p.set_ylim(-0.06, 1.12)
        ax_p.set_yticks([0.0, 0.5, 1.0])
        ax_p.set_yticklabels(["0", "", "1"], fontsize=8.4, color="#111111")
        ax_p.set_xticks([-40, -20, 0, 20, 40])
        if r == 2:
            ax_p.set_xticklabels(["−40°", "", "0°", "", "40°"], fontsize=8.4, color="#111111")
        else:
            ax_p.set_xticklabels([])
        ax_p.tick_params(axis="both", length=3.2, width=0.8, pad=2.5)
        ax_p.spines["top"].set_visible(False)
        ax_p.spines["right"].set_visible(False)
        ax_p.spines["left"].set_linewidth(0.85)
        ax_p.spines["bottom"].set_linewidth(0.85)

        if r == 0:
            ax_p.set_ylabel("归一化 Δ/s", fontsize=9.0, color="#111111", labelpad=3)
            ax_p.text(-22, 0.94, "对照", color=colors["ctrl"], fontsize=8.8, ha="center", va="center")
            ax_p.text(30, 0.48, "A1\n抑制", color=colors["opto"], fontsize=8.6, ha="center", va="center", linespacing=1.15)
        elif r == 1:
            ax_p.text(30, 0.52, "A2\n抑制", color=colors["opto"], fontsize=8.6, ha="center", va="center", linespacing=1.15)
        else:
            ax_p.text(30, 0.52, "B1\n抑制", color=colors["opto"], fontsize=8.6, ha="center", va="center", linespacing=1.15)

        # ---- Panel d: Scatter Control vs Opto peak responses ----
        ax_s = fig.add_axes([d_x, yb, d_w, row_h])
        sx, sy = scatters[r]
        ax_s.plot([-6, 21], [-6, 21], color="#D6D8DF", linewidth=1.6, zorder=1)
        ax_s.scatter(
            sx,
            sy,
            s=28,
            facecolor="#111118",
            edgecolor="none",
            alpha=0.22,
            zorder=2,
            rasterized=False,
        )
        ax_s.set_xlim(-6, 21)
        ax_s.set_ylim(-6, 21)
        ax_s.set_xticks([0, 10, 20])
        ax_s.set_yticks([0, 10, 20])
        if r == 0:
            ax_s.set_yticklabels(["0", "10", "20"], fontsize=8.4, color="#111111")
            ax_s.set_xticklabels(["0", "10", "20"], fontsize=8.4, color="#111111")
            ax_s.text(0.06, 0.90, "对照", transform=ax_s.transAxes, color=colors["ctrl"], fontsize=8.4, ha="left", va="center")
            ax_s.text(0.06, 0.76, "vs", transform=ax_s.transAxes, color="#111111", fontsize=8.2, ha="left", va="center")
            ax_s.text(0.24, 0.76, "抑制", transform=ax_s.transAxes, color=colors["opto"], fontsize=8.4, ha="left", va="center")
            fig.text(d_x - 0.036, yb + row_h * 0.50, "抑制", color=colors["opto"], fontsize=8.8, rotation=90, ha="center", va="center")
            fig.text(d_x - 0.034, yb + row_h * 0.85, "Δ/s", color="#111111", fontsize=7.6, ha="center", va="center")
            fig.text(d_x + d_w * 0.86, yb - 0.044, "Δ/s", color="#111111", fontsize=7.6, ha="center", va="center")
        else:
            ax_s.set_yticklabels(["0", "10", "20"], fontsize=8.4, color="#111111")
            ax_s.set_xticklabels([])

        ax_s.tick_params(axis="both", length=3.2, width=0.8, pad=2.5)
        ax_s.spines["top"].set_visible(False)
        ax_s.spines["right"].set_visible(False)
        ax_s.spines["left"].set_linewidth(0.85)
        ax_s.spines["bottom"].set_linewidth(0.85)

        # ---- Panel e: Horizontal left-extending histogram ----
        ax_h = fig.add_axes([e_x, yb, e_w, row_h])
        core_cnt, total_cnt, med_val = hists[r]
        centers = 0.5 * (bin_edges[:-1] + bin_edges[1:])
        bh = bin_edges[1] - bin_edges[0]

        # Plot total in lighter blue behind core count in solid blue, extending left from 0
        ax_h.barh(centers, -total_cnt, height=bh, left=0.0, color=colors["opto_light"], edgecolor="none", zorder=2)
        ax_h.barh(centers, -core_cnt, height=bh, left=0.0, color=colors["opto"], edgecolor="none", zorder=3)

        # 0% dashed reference line
        ax_h.axhline(0.0, color="#7D7D7D", linestyle="--", linewidth=1.0, zorder=4)
        if r == 0:
            ax_h.text(-13.5, -14.0, "对照", color=colors["ctrl"], fontsize=8.4, ha="center", va="center")

        # Red triangle indicating median reduction near right spine
        ax_h.plot(
            [-1.8],
            [med_val],
            marker=">",
            markersize=7.8,
            color=colors["red"],
            markeredgecolor="none",
            zorder=5,
        )

        ax_h.set_xlim(-19.0, 0.0)
        ax_h.set_ylim(128.0, -28.0)  # inverted: 0% near top, 100% near bottom
        ax_h.yaxis.tick_right()
        ax_h.set_yticks([0.0, 50.0, 100.0])
        ax_h.set_yticklabels(["0%", "50%", "100%"], fontsize=8.4, color="#111111")
        ax_h.set_xticks([])
        ax_h.tick_params(axis="y", length=3.2, width=0.8, pad=2.5)
        ax_h.spines["top"].set_visible(False)
        ax_h.spines["left"].set_visible(False)
        ax_h.spines["bottom"].set_visible(False)
        ax_h.spines["right"].set_linewidth(0.85)

        if r == 2:
            # 10-unit horizontal scale bar below bottom histogram
            ax_h.plot([-14.0, -4.0], [139.0, 139.0], color="#111111", linewidth=1.1, clip_on=False)
            ax_h.text(-9.0, 154.0, "10 个单元", fontsize=8.6, color="#111111", ha="center", va="center", clip_on=False)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
