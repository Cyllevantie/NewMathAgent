import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Ellipse, PathPatch, Polygon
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


def _resolve_colors():
    recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if recolor:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F"]
        return {
            "odd": pal[0],
            "even": pal[1],
            "highlight_txt": pal[3] if pal[3].lower() != pal[0].lower() else "#C0392B",
            "badge_fill": "#E6E6E6",
            "icon_green": pal[2],
            "icon_green_light": pal[1],
            "icon_edge": "#1E2A2A",
            "drop_orange": pal[4] if len(pal) > 4 else pal[1],
            "drop_edge": "#4A3219",
            "thresh": "#222222",
        }
    return {
        "odd": "#7570B3",
        "even": "#DA5F01",
        "highlight_txt": "#ED1C24",
        "badge_fill": "#E6E6E6",
        "icon_green": "#45AB42",
        "icon_green_light": "#7FD36E",
        "icon_edge": "#1B3B1A",
        "drop_orange": "#F28C28",
        "drop_edge": "#7A4008",
        "thresh": "#1A1A1A",
    }


# 13 segment intervals matching the reference Manhattan layout (seg 11 is narrow unlabeled gap)
SEGMENTS = [
    ("1", 0.0000, 0.2178, 0),
    ("2", 0.2178, 0.2929, 1),
    ("3", 0.2929, 0.4340, 0),
    ("4", 0.4340, 0.5276, 1),
    ("5", 0.5276, 0.5982, 0),
    ("6", 0.5982, 0.6534, 1),
    ("7", 0.6534, 0.7423, 0),
    ("8", 0.7423, 0.7929, 1),
    ("9", 0.7929, 0.8512, 0),
    ("10", 0.8512, 0.8972, 1),
    ("", 0.8972, 0.9110, 0),
    ("12", 0.9110, 0.9310, 1),
    ("尾段", 0.9310, 1.0000, 0),
]

TICK_POS = [0.116, 0.256, 0.372, 0.486, 0.568, 0.635, 0.696, 0.766, 0.826, 0.872, 0.922, 0.980]
TICK_LABELS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "12", "尾段"]


def _generate_panel_points(rng, panel="top"):
    xs_odd, ys_odd = [], []
    xs_even, ys_even = [], []

    total_bg = 38000 if panel == "top" else 34000
    for _, x0, x1, parity in SEGMENTS:
        w = x1 - x0
        n = max(240, int(total_bg * w))
        x = rng.uniform(x0, x1, size=n)

        # Smooth exponential -log10(P) distribution (organic wavy Manhattan skyline, no shelf)
        y = -np.log10(np.clip(rng.uniform(0.0, 1.0, size=n), 1e-6, 1.0))
        if panel == "bottom":
            y = y * 0.91

        # Extra dense floor for solid Cell-style base band (y in 0..1.75) tapering smoothly upward
        n_floor = int(n * 0.38)
        x_fl = rng.uniform(x0, x1, size=n_floor)
        y_fl = rng.uniform(0.0, 1.72, size=n_floor)
        n_taper = int(n * 0.22)
        x_tp = rng.uniform(x0, x1, size=n_taper)
        y_tp = 1.15 + rng.exponential(scale=0.38 if panel == "top" else 0.34, size=n_taper)

        x_all = np.concatenate([x_fl, x_tp, x])
        y_all = np.concatenate([y_fl, y_tp, y])
        keep = y_all <= (4.25 if panel == "top" else 3.85)
        x_all = x_all[keep]
        y_all = y_all[keep]

        if parity == 0:
            xs_odd.append(x_all)
            ys_odd.append(y_all)
        else:
            xs_even.append(x_all)
            ys_even.append(y_all)

    def _seg_bounds(xc):
        for _, x0, x1, _ in SEGMENTS:
            if x0 <= xc <= x1:
                return x0, x1
        return 0.0, 1.0

    def add_cluster(xc, y_lo, y_hi, count, x_std, parity):
        x0, x1 = _seg_bounds(xc)
        xc_arr = np.clip(rng.normal(xc, x_std, size=count), x0 + 0.001, x1 - 0.001)
        # Tapered vertical profile (denser toward bottom, sparser at peak)
        u = rng.beta(1.0, 1.7, size=count)
        yc_arr = y_lo + u * (y_hi - y_lo)
        if parity == 0:
            xs_odd.append(xc_arr)
            ys_odd.append(yc_arr)
        else:
            xs_even.append(xc_arr)
            ys_even.append(yc_arr)

    def add_pts(pts, parity):
        px = np.array([p[0] for p in pts], dtype=float)
        py = np.array([p[1] for p in pts], dtype=float)
        if parity == 0:
            xs_odd.append(px)
            ys_odd.append(py)
        else:
            xs_even.append(px)
            ys_even.append(py)

    if panel == "top":
        # Upper panel realistic towers & key loci
        add_cluster(0.11, 2.3, 3.55, 22, 0.012, 0)
        add_cluster(0.195, 2.5, 4.10, 12, 0.008, 0)
        add_cluster(0.256, 2.2, 3.45, 16, 0.014, 1)
        add_cluster(0.350, 2.4, 3.70, 24, 0.011, 0)
        add_cluster(0.415, 2.5, 4.20, 22, 0.007, 0)
        add_cluster(0.450, 2.5, 4.38, 28, 0.009, 1)
        add_cluster(0.482, 2.6, 4.65, 36, 0.012, 1)
        add_cluster(0.515, 2.3, 3.85, 16, 0.008, 1)
        add_cluster(0.565, 2.3, 3.90, 14, 0.012, 0)
        add_cluster(0.602, 2.5, 3.92, 22, 0.006, 1)
        add_cluster(0.625, 2.5, 4.62, 32, 0.010, 1)
        add_cluster(0.646, 2.4, 4.05, 18, 0.006, 1)
        add_cluster(0.680, 2.5, 4.60, 20, 0.008, 0)
        add_cluster(0.768, 2.3, 3.85, 18, 0.010, 1)
        add_cluster(0.818, 2.3, 4.10, 16, 0.011, 0)
        add_cluster(0.870, 2.4, 4.28, 22, 0.010, 1)
        add_cluster(0.918, 2.2, 3.45, 12, 0.005, 1)
        add_cluster(0.955, 2.4, 4.45, 18, 0.012, 0)

        # Signature outlier / annotated target dots
        add_pts([
            (0.068, 4.12), (0.128, 3.82), (0.160, 3.74), (0.197, 4.35), (0.205, 4.05),
            (0.320, 4.26), (0.348, 3.48), (0.376, 3.86), (0.398, 3.88), (0.418, 4.15),
            (0.546, 3.95), (0.580, 4.20), (0.592, 3.86),
            (0.680, 5.75), (0.686, 4.45), (0.695, 4.02), (0.715, 4.10),
            (0.735, 3.82), (0.808, 3.72), (0.835, 4.35),
            (0.951, 5.82), (0.976, 3.98), (0.985, 3.66),
        ], 0)
        add_pts([
            (0.228, 3.42), (0.246, 3.88), (0.268, 4.08),
            (0.448, 4.42), (0.453, 4.55), (0.478, 4.68), (0.483, 4.01), (0.492, 3.89), (0.518, 4.41),
            (0.600, 3.86), (0.616, 4.52), (0.625, 4.66), (0.638, 4.08), (0.648, 4.34),
            (0.752, 4.15), (0.766, 3.62), (0.785, 3.45),
            (0.865, 4.34), (0.870, 3.56), (0.888, 4.28),
            (0.916, 3.12), (0.922, 3.58),
        ], 1)
    else:
        # Lower panel sparser overall, distinct peaks matching reference
        add_cluster(0.11, 2.1, 3.35, 16, 0.015, 0)
        add_cluster(0.252, 2.2, 3.65, 18, 0.013, 1)
        add_cluster(0.335, 2.2, 3.40, 16, 0.011, 0)
        add_cluster(0.405, 2.2, 3.60, 14, 0.012, 0)
        add_cluster(0.450, 2.3, 3.50, 20, 0.010, 1)
        add_cluster(0.495, 2.3, 3.75, 22, 0.012, 1)
        add_cluster(0.562, 2.1, 3.18, 12, 0.012, 0)
        add_cluster(0.602, 2.2, 3.35, 16, 0.006, 1)
        add_cluster(0.642, 2.4, 4.35, 26, 0.008, 1)
        add_cluster(0.684, 2.2, 3.52, 18, 0.009, 0)
        add_cluster(0.718, 2.2, 3.42, 16, 0.008, 0)
        add_cluster(0.768, 2.2, 3.40, 14, 0.011, 1)
        add_cluster(0.830, 2.2, 3.35, 14, 0.010, 0)
        add_cluster(0.876, 2.3, 3.92, 22, 0.010, 1)
        add_cluster(0.918, 2.1, 3.25, 10, 0.005, 1)
        add_cluster(0.960, 2.3, 3.85, 16, 0.013, 0)

        add_pts([
            (0.085, 3.88), (0.106, 4.04), (0.125, 4.20), (0.145, 3.68), (0.180, 3.95),
            (0.305, 3.72), (0.330, 3.26), (0.342, 3.82), (0.382, 4.18), (0.398, 3.90),
            (0.680, 3.48), (0.718, 3.32), (0.734, 3.68),
            (0.812, 3.96), (0.835, 3.52), (0.946, 4.38), (0.965, 3.92), (0.985, 3.62),
        ], 0)
        add_pts([
            (0.228, 4.30), (0.249, 4.65), (0.268, 3.95), (0.281, 3.62),
            (0.445, 3.45), (0.482, 3.88), (0.506, 3.78), (0.525, 4.10),
            (0.600, 3.22), (0.635, 4.12), (0.648, 4.55), (0.653, 5.65), (0.651, 4.82),
            (0.768, 3.52), (0.790, 4.06),
            (0.858, 3.82), (0.875, 3.92), (0.885, 4.35), (0.896, 3.32),
            (0.916, 3.12),
        ], 1)

    return (
        np.concatenate(xs_odd),
        np.concatenate(ys_odd),
        np.concatenate(xs_even),
        np.concatenate(ys_even),
    )


def _draw_condition_badge(fig, cx, cy, r_fig_x, colors, perturbed=False):
    """Draw a clean, domain-desensitized vector sensor-vane badge in figure coords."""
    fig_w, fig_h = fig.get_size_inches()
    aspect = fig_w / fig_h
    ax_b = fig.add_axes([cx - r_fig_x * 1.45, cy - r_fig_x * aspect * 1.45,
                         r_fig_x * 2.9, r_fig_x * aspect * 2.9])
    ax_b.set_xlim(-1.45, 1.45)
    ax_b.set_ylim(-1.45, 1.45)
    ax_b.set_aspect("equal")
    ax_b.axis("off")

    # Background circle
    bg = Circle((0.0, 0.0), 1.02, facecolor=colors["badge_fill"], edgecolor="none", zorder=1)
    ax_b.add_patch(bg)

    # Stylized streamlined green foil/vane (intact baseline vs. loaded/perturbed)
    verts = [
        (-0.82, -0.34),  # start tail
        (-0.48, 0.25),   # upper curve ctrl 1
        (0.28, 0.62),    # upper curve ctrl 2
        (0.78, 0.14),    # right tip
        (0.42, -0.45),   # lower curve ctrl 1
        (-0.26, -0.60),  # lower curve ctrl 2
        (-0.82, -0.34),  # back to start
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
    ]
    vane_path = MplPath(verts, codes)
    ax_b.add_patch(PathPatch(
        vane_path,
        facecolor=colors["icon_green"],
        edgecolor=colors["icon_edge"],
        linewidth=1.55,
        zorder=3,
    ))

    # Subtle glossy upper sheen inside the foil
    sheen_verts = [
        (-0.56, -0.05),
        (-0.24, 0.28),
        (0.25, 0.44),
        (0.60, 0.15),
        (0.18, 0.22),
        (-0.25, 0.08),
        (-0.56, -0.05),
    ]
    sheen_codes = [
        MplPath.MOVETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
    ]
    ax_b.add_patch(PathPatch(
        MplPath(sheen_verts, sheen_codes),
        facecolor=colors["icon_green_light"],
        edgecolor="none",
        alpha=0.55,
        zorder=4,
    ))

    # Central crisp spine / rib line
    ax_b.plot([-0.80, 0.72], [-0.30, 0.13], color=colors["icon_edge"], lw=1.35, zorder=5)

    # Fine secondary gauge ribs on lower/upper vane
    if not perturbed:
        for (x0, y0, x1, y1) in [
            (-0.42, -0.18, -0.16, 0.15),
            (-0.10, -0.09, 0.16, 0.24),
            (0.22, 0.00, 0.44, 0.22),
            (-0.34, -0.16, -0.08, -0.40),
            (0.02, -0.06, 0.28, -0.28),
        ]:
            ax_b.plot([x0, x1], [y0, y1], color=colors["icon_edge"], lw=0.75, alpha=0.65, zorder=5)
    else:
        # Additional perturbed grid ribs
        for (x0, y0, x1, y1) in [
            (-0.46, -0.19, -0.22, 0.16),
            (-0.16, -0.10, 0.10, 0.26),
            (0.16, -0.02, 0.40, 0.24),
            (-0.38, -0.17, -0.10, -0.42),
            (-0.04, -0.08, 0.24, -0.32),
            (0.26, 0.01, 0.50, -0.18),
        ]:
            ax_b.plot([x0, x1], [y0, y1], color=colors["icon_edge"], lw=0.75, alpha=0.65, zorder=5)

        # Tiny pale wear/notch marks on the foil (representing perturbed state)
        for (nx, ny, rx, ry) in [
            (-0.10, 0.20, 0.10, 0.08),
            (-0.34, -0.22, 0.08, 0.06),
            (0.22, -0.14, 0.08, 0.06),
        ]:
            ax_b.add_patch(Ellipse(
                (nx, ny), rx * 1.9, ry * 1.7,
                facecolor=colors["badge_fill"], edgecolor=colors["icon_edge"],
                linewidth=0.65, zorder=6,
            ))

        # Orange impulse droplet hovering above-right
        drop_verts = [
            (0.18, 1.06),   # top point
            (0.32, 0.78),
            (0.36, 0.54),
            (0.18, 0.50),   # bottom center
            (0.00, 0.54),
            (0.04, 0.78),
            (0.18, 1.06),
        ]
        drop_codes = [
            MplPath.MOVETO,
            MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
            MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        ]
        ax_b.add_patch(PathPatch(
            MplPath(drop_verts, drop_codes),
            facecolor=colors["drop_orange"],
            edgecolor=colors["drop_edge"],
            linewidth=1.15,
            zorder=8,
        ))
        ax_b.add_patch(Ellipse(
            (0.12, 0.67), 0.07, 0.13, angle=-12,
            facecolor="#FFE3C2", edgecolor="none", alpha=0.85, zorder=9,
        ))

        # Small segmented load-probe bar drifting along top-left rim (desensitized geometric counterpart)
        for idx, px in enumerate(np.linspace(-1.26, -0.32, 7)):
            py = 0.66 + 0.05 * np.sin(idx * 0.9)
            r = 0.115 if idx in (1, 2, 3, 4, 5) else 0.095
            ax_b.add_patch(Ellipse(
                (px, py), r * 1.9, r * 1.7,
                facecolor=colors["icon_green_light"] if idx % 2 == 0 else colors["icon_green"],
                edgecolor=colors["icon_edge"], linewidth=0.75, zorder=7 + (idx % 2),
            ))
        # Tiny indicator dot on probe head
        ax_b.add_patch(Polygon(
            [(-0.22, 0.65), (-0.11, 0.70), (-0.13, 0.58)],
            closed=True, facecolor=colors["icon_edge"], edgecolor="none", zorder=9,
        ))


def _style_manhattan_axis(ax, colors):
    ax.set_xlim(-0.024, 1.015)
    ax.set_ylim(0.0, 6.0)
    ax.set_yticks([0, 1, 2, 3, 4, 5, 6])
    ax.set_yticklabels(["0", "1", "2", "3", "4", "5", "6"], fontsize=13.0, color="#111111")
    ax.set_xticks(TICK_POS)
    ax.set_xticklabels(TICK_LABELS, fontsize=10.2, color="#111111")
    ax.tick_params(axis="y", length=5.5, width=1.0, direction="out", pad=4, color="#222222")
    ax.tick_params(axis="x", length=5.5, width=1.0, direction="out", pad=4, color="#222222")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_linewidth(1.0)
    ax.spines["bottom"].set_color("#222222")
    ax.spines["bottom"].set_bounds(0.0, 1.00)

    ax.set_ylabel(r"$-\log_{10}(P)$", fontsize=17.0, labelpad=6, color="#111111")
    ax.set_xlabel("区段编号", fontsize=16.5, labelpad=5, color="#111111")

    # Sparse dashed significance threshold at y = 3 extending cleanly across
    ax.plot(
        [-0.024, 1.028], [3.0, 3.0],
        linestyle=(0, (6.5, 6.0)),
        linewidth=1.1,
        color=colors["thresh"],
        clip_on=False,
        zorder=4,
    )


def _add_label(ax, text, xy, xytext, color, fontsize=11.0, ha="center", va="center", arrow_start=None):
    ax.text(
        xytext[0], xytext[1], text,
        ha=ha, va=va,
        fontsize=fontsize,
        fontweight="bold",
        color=color,
        linespacing=1.10,
        clip_on=False,
        zorder=10,
    )
    if arrow_start is None:
        # Compute clean offset from text center toward target dot so arrow starts right outside text
        dx = xy[0] - xytext[0]
        dy = xy[1] - xytext[1]
        lines = text.count("\n") + 1
        sx = xytext[0] + np.sign(dx) * min(abs(dx) * 0.35, 0.038)
        sy = xytext[1] - (0.34 * lines if dy < -0.5 else 0.0)
        arrow_start = (sx, sy)
    ax.annotate(
        "",
        xy=xy,
        xytext=arrow_start,
        annotation_clip=False,
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.45,head_width=0.26",
            color="#000000",
            lw=0.95,
            shrinkA=1.0,
            shrinkB=4.5,
        ),
        zorder=9,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    rng = np.random.default_rng(20260550)

    # Exact aspect ratio tuned so rendered content box closely matches 927 x 1085 (AR = 0.8544)
    fig = plt.figure(figsize=(7.05, 7.80), facecolor="#FFFFFF")

    # Panel B letter (top-left)
    fig.text(0.068, 0.905, "B", fontsize=28.5, fontweight="bold", color="#000000", ha="left", va="bottom")

    # Upper and lower Manhattan panels (wider box to match reference AR precisely)
    ax_top = fig.add_axes([0.145, 0.562, 0.752, 0.292])
    ax_bot = fig.add_axes([0.145, 0.118, 0.752, 0.292])

    # Plot scatter points
    x_odd_t, y_odd_t, x_even_t, y_even_t = _generate_panel_points(rng, "top")
    ax_top.scatter(x_odd_t, y_odd_t, s=5.8, c=colors["odd"], linewidths=0, marker="o", zorder=2, rasterized=True)
    ax_top.scatter(x_even_t, y_even_t, s=5.8, c=colors["even"], linewidths=0, marker="o", zorder=2.5, rasterized=True)
    _style_manhattan_axis(ax_top, colors)

    x_odd_b, y_odd_b, x_even_b, y_even_b = _generate_panel_points(rng, "bottom")
    ax_bot.scatter(x_odd_b, y_odd_b, s=5.8, c=colors["odd"], linewidths=0, marker="o", zorder=2, rasterized=True)
    ax_bot.scatter(x_even_b, y_even_b, s=5.8, c=colors["even"], linewidths=0, marker="o", zorder=2.5, rasterized=True)
    _style_manhattan_axis(ax_bot, colors)

    # Desensitized condition titles (inside upper-left corner of each panel region)
    fig.text(0.163, 0.866, "特征信号", fontsize=16.0, color="#111111", ha="left", va="bottom")
    fig.text(0.163, 0.822, "通道 163.12", fontsize=15.5, color="#111111", ha="left", va="bottom")
    _draw_condition_badge(fig, cx=0.365, cy=0.884, r_fig_x=0.042, colors=colors, perturbed=False)

    fig.text(0.163, 0.422, "特征信号", fontsize=16.0, color="#111111", ha="left", va="bottom")
    fig.text(0.163, 0.378, "通道 163.12", fontsize=15.5, color="#111111", ha="left", va="bottom")
    _draw_condition_badge(fig, cx=0.365, cy=0.440, r_fig_x=0.042, colors=colors, perturbed=True)

    # Upper panel annotations (zero overlap, crisp Cell-style arrow spacing)
    _add_label(ax_top, "节点 E1", xy=(0.348, 3.50), xytext=(0.205, 4.55), color="#000000", arrow_start=(0.245, 4.28))
    _add_label(ax_top, "关键 B2", xy=(0.418, 4.18), xytext=(0.378, 5.42), color=colors["highlight_txt"], arrow_start=(0.392, 5.12))
    _add_label(ax_top, "节点 Q1", xy=(0.450, 4.44), xytext=(0.505, 6.24), color="#000000", arrow_start=(0.495, 5.94))
    _add_label(ax_top, "关键 U1", xy=(0.600, 3.88), xytext=(0.606, 5.38), color=colors["highlight_txt"], arrow_start=(0.604, 5.08))
    _add_label(ax_top, "节点 P1\n节点 P2", xy=(0.684, 5.76), xytext=(0.838, 6.24), color="#000000", arrow_start=(0.768, 6.18))
    _add_label(ax_top, "关键 G3\n关键 G4", xy=(0.868, 3.58), xytext=(0.742, 4.46), color=colors["highlight_txt"], arrow_start=(0.808, 4.16))
    _add_label(ax_top, "节点 D1", xy=(0.916, 3.16), xytext=(0.955, 4.78), color="#000000", arrow_start=(0.945, 4.48))

    # Lower panel annotations (generous separation between every label and arrow)
    _add_label(ax_bot, "节点 M1\n节点 M2", xy=(0.332, 3.28), xytext=(0.350, 5.20), color="#000000", arrow_start=(0.344, 4.66))
    _add_label(ax_bot, "节点 Q1", xy=(0.445, 3.48), xytext=(0.478, 4.14), color="#000000", arrow_start=(0.463, 3.86))
    _add_label(ax_bot, "关键 U1", xy=(0.600, 3.24), xytext=(0.590, 5.05), color=colors["highlight_txt"], arrow_start=(0.593, 4.75))
    _add_label(ax_bot, "节点 P1\n节点 P2", xy=(0.682, 3.50), xytext=(0.772, 5.42), color="#000000", arrow_start=(0.742, 4.90))
    _add_label(ax_bot, "节点 M3", xy=(0.719, 3.34), xytext=(0.816, 4.02), color="#000000", arrow_start=(0.768, 3.74))
    _add_label(ax_bot, "关键 G3\n关键 G4", xy=(0.875, 3.94), xytext=(0.975, 5.50), color=colors["highlight_txt"], arrow_start=(0.940, 4.96))
    _add_label(ax_bot, "节点 D1", xy=(0.916, 3.14), xytext=(0.975, 4.02), color="#000000", arrow_start=(0.952, 3.72))

    # Save with exact fixed canvas size (subtle white padding matches reference image edges)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
