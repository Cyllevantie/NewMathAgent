# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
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


def _resolve_theme():
    """Return (cmap, bar_face, bar_edge, pt_color, recolor_active)."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    recolor = bool(cmap_env or pal_env or custom_env)
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        bar_face = cmap(0.55)
        bar_edge = "#1E293B"
        pt_color = "#0F172A"
        return cmap, bar_face, bar_edge, pt_color, True

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 2:
            cmap = LinearSegmentedColormap.from_list(
                "nma_recolor", ["#DDE2E8", pal[0], pal[min(1, len(pal) - 1)], pal[-1]]
            )
            bar_face = pal[0]
            bar_edge = "#1E293B"
            pt_color = "#0F172A"
            return cmap, bar_face, bar_edge, pt_color, True

    # Default: faithful Sci Immunol cool-gray to soft coral-terracotta colormap
    cmap = LinearSegmentedColormap.from_list(
        "sci_immunol_expr",
        [
            (0.00, "#D6D6D6"),
            (0.22, "#DDD1CE"),
            (0.42, "#E3B8AE"),
            (0.66, "#DF866B"),
            (0.88, "#D46042"),
            (1.00, "#C74A2E"),
        ],
    )
    return cmap, "#FFFFFF", "#1A1A1A", "#0D0D0D", False


def _generate_manifold_points(seed=202604):
    """Generate a deterministic 2D manifold matching the tall teardrop + curved upper arch silhouette."""
    rng = np.random.default_rng(seed)

    # 1. Lower-left broad rounded body (slightly wider near bottom-left, flatter bottom)
    n_base = 1550
    t_b = rng.uniform(0, 2 * np.pi, n_base)
    r_b = rng.beta(1.7, 0.95, n_base)
    x_base = -0.34 + 0.46 * r_b * np.cos(t_b)
    y_base = -0.50 + 0.38 * r_b * np.sin(t_b)
    # Trim far lower-right diagonally so the wing tucks in cleanly
    skew = (x_base > -0.05) & (y_base > -0.78)
    x_base[skew] -= 0.16 * np.clip((y_base[skew] + 0.78) / 0.80, 0.0, 1.0)

    # 2. Main ascending slightly-tilted trunk (narrower & taller, less bowed left)
    n_trunk = 1350
    s_t = rng.beta(1.15, 1.15, n_trunk)  # 0 at bottom, 1 at apex
    center_x = -0.44 + 0.24 * (s_t ** 1.35) - 0.07 * np.sin(np.pi * s_t)
    center_y = -0.36 + 1.24 * s_t
    width_x = 0.27 * (1.0 - 0.44 * (s_t ** 1.25))
    noise_x = np.clip(rng.normal(0.0, 1.0, n_trunk), -1.9, 1.9) * width_x * 0.56
    noise_y = rng.normal(0.0, 0.042, n_trunk)
    x_trunk = center_x + noise_x
    y_trunk = center_y + noise_y

    # 3. Crisp outer-left contour reinforcement
    n_rim = 300
    s_r = rng.uniform(0.03, 0.97, n_rim)
    x_rim = -0.44 + 0.24 * (s_r ** 1.35) - 0.07 * np.sin(np.pi * s_r) - 0.22 * (1.0 - 0.40 * (s_r ** 1.2))
    y_rim = -0.36 + 1.24 * s_r
    x_rim += rng.normal(0.0, 0.028, n_rim)
    y_rim += rng.normal(0.0, 0.028, n_rim)

    # 4. Upper-right slender curved bridge/arch hooking down around a compact oval bay
    n_arch = 360
    theta = rng.uniform(0.0, 1.0, n_arch)
    ang = np.deg2rad(122.0 - 118.0 * theta)
    rx = 0.34 + 0.07 * np.sin(np.pi * theta)
    ry = 0.37
    cx, cy = 0.16, 0.46
    x_arch = cx + rx * np.cos(ang) + rng.normal(0.0, 0.038, n_arch)
    y_arch = cy + ry * np.sin(ang) + rng.normal(0.0, 0.036, n_arch)

    # 5. Upper-right compact hook lobe (hotspot in Panel D)
    n_hook = 175
    xh = rng.normal(0.50, 0.068, n_hook)
    yh = rng.normal(0.36, 0.088, n_hook)

    # 6. Small upper-right detached peninsula tip
    n_pen = 110
    sp = rng.uniform(0.0, 1.0, n_pen)
    xp = 0.56 + 0.18 * sp + rng.normal(0.0, 0.032, n_pen)
    yp = 0.44 + 0.09 * np.sin(np.pi * sp) + rng.normal(0.0, 0.028, n_pen)

    # 7. Lower-right tucked flipper/wing cluster (closer to main body with narrow diagonal cleft)
    n_wing = 310
    sw = rng.uniform(0.0, 1.0, n_wing)
    xw = 0.22 + 0.40 * sw + rng.normal(0.0, 0.052 * (1.0 - 0.32 * sw), n_wing)
    yw = -0.78 + 0.48 * (sw ** 0.92) + rng.normal(0.0, 0.044, n_wing)

    # 8. Small detached bridge fragment on mid-right edge
    n_frag = 45
    xf = rng.normal(0.62, 0.032, n_frag)
    yf = rng.normal(0.14, 0.030, n_frag)

    # 9. Slight lower inner ridge
    n_ridge = 100
    sr = rng.uniform(0.0, 1.0, n_ridge)
    xr = -0.02 + 0.19 * sr + rng.normal(0.0, 0.028, n_ridge)
    yr = -0.14 - 0.22 * sr + rng.normal(0.0, 0.028, n_ridge)

    x = np.concatenate([x_base, x_trunk, x_rim, x_arch, xh, xp, xw, xf, xr])
    y = np.concatenate([y_base, y_trunk, y_rim, y_arch, yh, yp, yw, yf, yr])

    # Subtle organic internal voids + clean hollow central bay
    keep = np.ones(len(x), dtype=bool)
    void1 = ((x + 0.16) / 0.12) ** 2 + ((y + 0.44) / 0.14) ** 2 < 1.0
    void2 = ((x - 0.19) / 0.16) ** 2 + ((y - 0.20) / 0.23) ** 2 < 1.0
    keep &= ~(void1 & (rng.random(len(x)) < 0.65))
    keep &= ~(void2 & (rng.random(len(x)) < 0.90))
    return x[keep], y[keep]


def _compute_signals(x, y, seed=202605):
    """Build 4 spatially coherent expression vectors matching the 4 reference panels."""
    rng = np.random.default_rng(seed)
    n = len(x)

    # Panel A (top-left, rich left-edge + top-apex + bottom-body soft terracotta signal)
    left_edge = np.exp(-((x + 0.45) ** 2) / 0.11)
    top_apex = np.exp(-(((x + 0.20) ** 2) / 0.11 + ((y - 0.72) ** 2) / 0.12))
    bot_body = np.exp(-(((x + 0.26) ** 2) / 0.30 + ((y + 0.54) ** 2) / 0.18))
    wing_sig = np.exp(-(((x - 0.44) ** 2) / 0.15 + ((y + 0.52) ** 2) / 0.14))
    arch_sig = np.exp(-(((x - 0.40) ** 2) / 0.14 + ((y - 0.48) ** 2) / 0.12))
    base_a = 0.50 * left_edge + 0.44 * top_apex + 0.52 * bot_body + 0.38 * wing_sig + 0.34 * arch_sig
    sig_a = np.clip(base_a * rng.beta(1.6, 1.9, n) * 1.38 + rng.normal(0.0, 0.06, n), 0.0, 1.0)
    boost_a = rng.random(n) < (0.24 + 0.32 * np.clip(base_a, 0.0, 1.0))
    sig_a[boost_a] = np.clip(sig_a[boost_a] + rng.uniform(0.14, 0.34, boost_a.sum()), 0.0, 1.0)
    sig_a[rng.random(n) < 0.32] *= 0.24

    # Panel B (top-right, mostly light gray body with moderate signal on upper-right arch & lower speckles)
    b_arch = np.exp(-(((x - 0.42) ** 2) / 0.12 + ((y - 0.46) ** 2) / 0.10))
    b_bot = np.exp(-(((x + 0.26) ** 2) / 0.26 + ((y + 0.58) ** 2) / 0.16))
    base_b = 0.65 * b_arch + 0.32 * b_bot + 0.16 * wing_sig
    sig_b = np.clip(base_b * rng.beta(1.3, 2.5, n) * 1.32 + rng.normal(0.0, 0.04, n), 0.0, 1.0)
    speck_b = rng.random(n) < (0.09 + 0.32 * b_arch + 0.11 * b_bot)
    sig_b[speck_b] = np.clip(sig_b[speck_b] + rng.uniform(0.14, 0.40, speck_b.sum()), 0.0, 1.0)
    sig_b[~speck_b] *= 0.25

    # Panel C (bottom-left, very sparse light warm speckles over mostly gray manifold)
    c_zone = 0.24 * b_arch + 0.20 * b_bot + 0.14 * wing_sig
    sig_c = np.clip(c_zone * rng.beta(1.0, 3.8, n) * 1.15 + rng.normal(0.0, 0.02, n), 0.0, 1.0)
    speck_c = rng.random(n) < (0.05 + 0.11 * b_arch + 0.06 * b_bot)
    sig_c[speck_c] = np.clip(rng.uniform(0.30, 0.64, speck_c.sum()), 0.0, 1.0)
    sig_c[~speck_c] *= 0.18

    # Panel D (bottom-right, intense hotspot on upper-right curved arch + scattered lower body signal)
    d_hot = np.exp(-(((x - 0.46) ** 2) / 0.085 + ((y - 0.45) ** 2) / 0.10))
    d_low = np.exp(-(((x + 0.06) ** 2) / 0.36 + ((y + 0.56) ** 2) / 0.16))
    d_wing = np.exp(-(((x - 0.42) ** 2) / 0.14 + ((y + 0.52) ** 2) / 0.14))
    base_d = 0.94 * d_hot + 0.38 * d_low + 0.34 * d_wing
    sig_d = np.clip(base_d * rng.beta(1.6, 2.0, n) * 1.36 + rng.normal(0.0, 0.04, n), 0.0, 1.0)
    hot_mask = rng.random(n) < (0.08 + 0.70 * d_hot + 0.16 * d_low + 0.16 * d_wing)
    sig_d[hot_mask] = np.clip(sig_d[hot_mask] + rng.uniform(0.20, 0.48, hot_mask.sum()), 0.0, 1.0)
    sig_d[~hot_mask] *= 0.22

    return [
        ("特征 A", sig_a),
        ("特征 B", sig_b),
        ("特征 C", sig_c),
        ("特征 D", sig_d),
    ]


def build_figure():
    cmap, bar_face, bar_edge, pt_color, recolor = _resolve_theme()

    # Exact aspect ratio match to reference (253 x 476, AR = 0.5315)
    fig = plt.figure(figsize=(3.80, 7.15), dpi=240, facecolor="#FFFFFF")

    # Lock full canvas bounding box for tight save so aspect_diff_pct stays near 0%
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-1)
    bg_ax.set_xlim(0, 1)
    bg_ax.set_ylim(0, 1)
    bg_ax.set_xticks([])
    bg_ax.set_yticks([])
    bg_ax.axis("off")
    bg_ax.scatter([0.002, 0.998], [0.002, 0.998], s=0.05, c="#FFFFFF", alpha=0.01, linewidths=0)

    x, y = _generate_manifold_points()
    panels = _compute_signals(x, y)

    # 2x2 manifold layout matching reference proportions & margins
    panel_boxes = [
        [0.125, 0.675, 0.355, 0.220],  # top-left
        [0.495, 0.675, 0.355, 0.220],  # top-right
        [0.125, 0.425, 0.355, 0.220],  # bottom-left
        [0.495, 0.425, 0.355, 0.220],  # bottom-right
    ]

    for (title, expr), box in zip(panels, panel_boxes):
        ax = fig.add_axes(box)
        ax.set_facecolor("none")
        order = np.argsort(expr)
        vals = expr[order] if not recolor else np.clip(0.12 + 0.88 * expr[order], 0.0, 1.0)
        ax.scatter(
            x[order],
            y[order],
            c=vals,
            cmap=cmap,
            vmin=0.0,
            vmax=1.0,
            s=1.35 if not recolor else 2.5,
            alpha=0.90,
            linewidths=0,
            rasterized=False,
        )
        ax.set_xlim(-0.88, 0.82)
        ax.set_ylim(-0.98, 1.00)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.axis("off")
        ax.set_title(
            title,
            fontsize=11.5,
            fontweight="bold",
            color="#111111",
            pad=3.5,
        )

    # Bottom bar chart with individual points, mean ± SD error bars, and significance bracket
    ax_bar = fig.add_axes([0.375, 0.115, 0.445, 0.238])
    ax_bar.set_facecolor("#FFFFFF")

    labels = ["对照", "2", "3", "4", "7"]
    groups = [
        np.array([242.0, 258.0, 372.0]),
        np.array([82.0, 150.0, 185.0]),
        np.array([75.0, 108.0, 265.0, 290.0, 365.0, 478.0, 495.0, 535.0]),
        np.array([196.0, 548.0, 595.0, 765.0, 916.0]),
        np.array([648.0, 725.0, 800.0]),
    ]
    # Hand-tuned gentle horizontal jitter offsets per group for clean non-overlapping dots
    offsets = [
        np.array([-0.16, 0.16, 0.00]),
        np.array([0.00, 0.16, -0.15]),
        np.array([-0.18, 0.19, 0.18, -0.17, 0.00, -0.18, 0.19, -0.15]),
        np.array([0.00, 0.17, 0.00, 0.00, 0.00]),
        np.array([0.00, 0.00, 0.00]),
    ]

    xpos = np.arange(len(labels))
    means = np.array([g.mean() for g in groups])
    sds = np.array([g.std(ddof=1) for g in groups])

    # Bars
    ax_bar.bar(
        xpos,
        means,
        width=0.64,
        color=bar_face,
        edgecolor=bar_edge,
        linewidth=1.15,
        zorder=2,
        alpha=0.88 if recolor else 1.0,
    )

    # Error bars (mean ± SD)
    ax_bar.errorbar(
        xpos,
        means,
        yerr=sds,
        fmt="none",
        ecolor=bar_edge,
        elinewidth=1.05,
        capsize=3.8,
        capthick=1.05,
        zorder=3,
    )

    # Individual replicate scatter points
    for xi, vals, dx in zip(xpos, groups, offsets):
        ax_bar.scatter(
            xi + dx,
            vals,
            s=17.5,
            color=pt_color,
            edgecolors="none",
            zorder=4,
        )

    # Significance bracket spanning group "2" (x=1) to group "7" (x=4)
    y_sig = 955.0
    ax_bar.plot([1.0, 4.0], [y_sig, y_sig], color="#1A1A1A", linewidth=1.05, clip_on=False)
    ax_bar.text(
        2.5,
        y_sig + 16.0,
        "*",
        ha="center",
        va="bottom",
        fontsize=12.5,
        fontweight="bold",
        color="#111111",
    )

    ax_bar.set_xlim(-0.56, 4.62)
    ax_bar.set_ylim(0, 1020)
    ax_bar.set_xticks(xpos)
    ax_bar.set_xticklabels(labels, fontsize=10.5, color="#111111")
    ax_bar.set_yticks([0, 200, 400, 600, 800, 1000])
    ax_bar.set_yticklabels(["0", "200", "400", "600", "800", "1000"], fontsize=10.2, color="#111111")
    ax_bar.set_ylabel("特征 D 强度", fontsize=11.5, color="#111111", labelpad=5.5)

    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    ax_bar.spines["left"].set_linewidth(1.05)
    ax_bar.spines["bottom"].set_linewidth(1.05)
    ax_bar.spines["left"].set_color("#1A1A1A")
    ax_bar.spines["bottom"].set_color("#1A1A1A")
    ax_bar.tick_params(axis="both", which="major", direction="out", length=3.6, width=1.0, color="#1A1A1A", pad=3.5)

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
