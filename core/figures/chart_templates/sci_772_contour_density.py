# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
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
    default_blue = "#2B3F9E"
    default_red = "#DF1E22"
    default_dots = "#C8C8CC"

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_colors = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c1 = matplotlib.colors.to_hex(cmap(0.20))
        c2 = matplotlib.colors.to_hex(cmap(0.80))
        c_dot = matplotlib.colors.to_hex(cmap(0.50))
        return c1, c2, c_dot, True

    if pal_name or custom_colors:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            c1 = matplotlib.colors.to_hex(pal[0])
            c2 = matplotlib.colors.to_hex(pal[1])
            c_dot = matplotlib.colors.to_hex(pal[2]) if len(pal) >= 3 else "#A8B0B8"
            return c1, c2, c_dot, True

    return default_blue, default_red, default_dots, False


def _sample_gmm(rng, components, n_total):
    """Sample 2D points from a list of (weight, mean, cov) tuples."""
    weights = np.array([c[0] for c in components], dtype=float)
    weights /= weights.sum()
    counts = rng.multinomial(n_total, weights)
    parts = []
    for (_, mean, cov), cnt in zip(components, counts):
        if cnt > 0:
            parts.append(rng.multivariate_normal(mean, cov, size=cnt))
    return np.vstack(parts)


def _cov(sx, sy, angle_deg=0.0):
    th = np.deg2rad(angle_deg)
    c, s = np.cos(th), np.sin(th)
    rot = np.array([[c, -s], [s, c]])
    diag = np.array([[sx * sx, 0.0], [0.0, sy * sy]])
    return rot @ diag @ rot.T


def _build_panels():
    """Return 3 panel definitions matching the spatial morphologies of the reference."""
    # Panel 1: 高稳态 (tilted SW-NE multi-modal cloud with small bottom red lobe & right blue wing)
    p1_ctrl = [
        (0.26, [-0.62, -0.48], _cov(0.30, 0.22, 32)),
        (0.11, [-1.05, -0.10], _cov(0.17, 0.22, -15)),
        (0.12, [-0.08, -0.78], _cov(0.24, 0.19, 10)),
        (0.22, [0.40, 0.72], _cov(0.27, 0.22, -22)),
        (0.15, [0.90, -0.04], _cov(0.25, 0.22, -10)),
        (0.08, [0.35, -0.05], _cov(0.20, 0.22, 25)),
        (0.06, [-0.15, 0.35], _cov(0.22, 0.18, 20)),
    ]
    p1_pert = [
        (0.24, [-0.64, -0.38], _cov(0.28, 0.23, 28)),
        (0.10, [-1.14, -0.26], _cov(0.18, 0.22, 18)),
        (0.18, [0.32, 0.62], _cov(0.26, 0.24, -18)),
        (0.16, [0.32, -0.26], _cov(0.22, 0.26, -15)),
        (0.10, [0.76, -0.14], _cov(0.20, 0.20, 5)),
        (0.10, [-0.36, 0.30], _cov(0.22, 0.19, 30)),
        (0.07, [-0.08, -0.82], _cov(0.24, 0.16, 5)),
        (0.05, [-0.30, -1.28], _cov(0.12, 0.10, 0)),  # small distinctive bottom loop
    ]

    # Panel 2: 过渡态 (broad wavy top with twin upper peaks, deep lower-left peak, right lobe)
    p2_ctrl = [
        (0.25, [-0.68, 0.56], _cov(0.28, 0.25, -18)),
        (0.21, [0.16, 0.54], _cov(0.28, 0.24, 15)),
        (0.26, [-0.58, -0.68], _cov(0.26, 0.30, -14)),
        (0.14, [0.92, 0.24], _cov(0.22, 0.21, -20)),
        (0.08, [-0.14, -0.84], _cov(0.22, 0.22, 20)),
        (0.06, [0.45, 0.12], _cov(0.20, 0.18, -10)),
    ]
    p2_pert = [
        (0.23, [-0.62, 0.58], _cov(0.29, 0.25, -12)),
        (0.22, [0.10, 0.56], _cov(0.28, 0.26, 12)),
        (0.24, [-0.52, -0.62], _cov(0.25, 0.30, -18)),
        (0.12, [0.88, 0.26], _cov(0.24, 0.22, -15)),
        (0.05, [1.28, 0.32], _cov(0.12, 0.11, 0)),     # subtle right tip
        (0.08, [-0.08, -0.22], _cov(0.22, 0.24, 10)),
        (0.06, [0.38, -0.48], _cov(0.14, 0.13, -10)),  # distinctive lower-right red lobe
    ]

    # Panel 3: 低稳态 (strong left blue ridge, central-upper-right peaks, dense bottom-right red hook)
    p3_ctrl = [
        (0.23, [-0.88, 0.24], _cov(0.22, 0.26, -8)),
        (0.23, [-0.84, -0.34], _cov(0.22, 0.26, 10)),
        (0.10, [-1.18, -0.10], _cov(0.18, 0.28, 5)),
        (0.16, [0.42, 0.66], _cov(0.24, 0.24, -12)),
        (0.15, [0.46, -0.06], _cov(0.23, 0.26, 12)),
        (0.07, [-0.14, 0.80], _cov(0.24, 0.17, 6)),
        (0.06, [-0.26, -0.52], _cov(0.24, 0.22, -15)),
    ]
    p3_pert = [
        (0.20, [-0.26, 0.08], _cov(0.24, 0.34, 6)),
        (0.17, [0.44, 0.62], _cov(0.23, 0.24, -10)),
        (0.18, [0.12, -0.78], _cov(0.26, 0.24, 12)),
        (0.17, [0.98, -0.60], _cov(0.18, 0.22, 16)),   # iconic bottom-right red hook
        (0.12, [0.90, 0.02], _cov(0.18, 0.26, -6)),
        (0.09, [-0.62, -0.26], _cov(0.20, 0.26, 8)),
        (0.07, [-0.18, 0.72], _cov(0.22, 0.18, -5)),
    ]

    return [
        ("高稳态", p1_ctrl, p1_pert, 0.29, 0.29, 0.032, 0.032),
        ("过渡态", p2_ctrl, p2_pert, 0.28, 0.29, 0.030, 0.030),
        ("低稳态", p3_ctrl, p3_pert, 0.28, 0.29, 0.032, 0.030),
    ]


def _kde_grid(pts, grid_x, grid_y, bw_factor):
    kde = gaussian_kde(pts.T, bw_method=bw_factor)
    coords = np.vstack([grid_x.ravel(), grid_y.ravel()])
    z = kde(coords).reshape(grid_x.shape)
    return z / z.max()


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_ctrl, c_pert, c_dot, recolored = _resolve_colors()
    rng = np.random.default_rng(20250772)

    # Exact aspect ratio matching reference 504 x 281 (AR = 1.7936)
    fig = plt.figure(figsize=(7.2, 4.014), facecolor="#FFFFFF")

    # Invisible full-canvas anchor axes to lock bbox_inches="tight" aspect ratio
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.scatter([0.002, 0.998], [0.002, 0.998], s=0.2, c="#FEFEFE", linewidths=0, zorder=0)

    # Bold panel label 'i' matching top-left position of the reference
    fig.text(0.075, 0.835, "i", fontsize=25, fontweight="bold", color="#000000", ha="left", va="center")

    # Centered top legend with thick horizontal swatches
    legend_handles = [
        Line2D([0], [0], color=c_ctrl, lw=3.2, solid_capstyle="butt", label="对照组"),
        Line2D([0], [0], color=c_pert, lw=3.2, solid_capstyle="butt", label="扰动组"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.455, 0.815),
        ncol=2,
        frameon=False,
        handlelength=1.0,
        handletextpad=0.55,
        columnspacing=3.0,
        fontsize=14.0,
        labelcolor="#111111",
    )

    panels = _build_panels()
    grid_lin = np.linspace(-1.95, 1.95, 180)
    gx, gy = np.meshgrid(grid_lin, grid_lin)

    # Three panel positions across the canvas with clean white separation
    panel_rects = [
        [0.055, 0.205, 0.285, 0.540],
        [0.352, 0.205, 0.290, 0.540],
        [0.652, 0.205, 0.285, 0.540],
    ]

    n_samples = 4500
    n_scatter = 1800
    n_levels = 12

    for (label, comp_ctrl, comp_pert, bw_ctrl, bw_pert, lo_ctrl, lo_pert), rect in zip(panels, panel_rects):
        ax = fig.add_axes(rect, facecolor="none")
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlim(-1.90, 1.90)
        ax.set_ylim(-1.72, 1.56)
        ax.axis("off")

        pts_ctrl = _sample_gmm(rng, comp_ctrl, n_samples)
        pts_pert = _sample_gmm(rng, comp_pert, n_samples)

        # Delicate faint background stipple dots inside contour footprint
        idx_c = rng.choice(n_samples, size=n_scatter // 2, replace=False)
        idx_p = rng.choice(n_samples, size=n_scatter // 2, replace=False)
        if recolored:
            ax.scatter(
                pts_ctrl[idx_c, 0], pts_ctrl[idx_c, 1],
                s=2.4, c=c_ctrl, alpha=0.22, linewidths=0, edgecolors="none", zorder=1,
            )
            ax.scatter(
                pts_pert[idx_p, 0], pts_pert[idx_p, 1],
                s=2.4, c=c_pert, alpha=0.22, linewidths=0, edgecolors="none", zorder=1,
            )
        else:
            bg_pts = np.vstack([pts_ctrl[idx_c], pts_pert[idx_p]])
            ax.scatter(
                bg_pts[:, 0], bg_pts[:, 1],
                s=1.9, c=c_dot, alpha=0.36, linewidths=0, edgecolors="none", zorder=1,
            )

        z_ctrl = _kde_grid(pts_ctrl, gx, gy, bw_ctrl)
        z_pert = _kde_grid(pts_pert, gx, gy, bw_pert)

        # Soft filled undertone only in theme recolor mode so recolor diff is unmistakably vivid
        if recolored:
            ax.contourf(gx, gy, z_pert, levels=np.linspace(lo_pert, 0.96, n_levels), colors=[c_pert], alpha=0.055, zorder=2)
            ax.contourf(gx, gy, z_ctrl, levels=np.linspace(lo_ctrl, 0.96, n_levels), colors=[c_ctrl], alpha=0.055, zorder=2)

        lv_pert = np.linspace(lo_pert, 0.94, n_levels)
        lv_ctrl = np.linspace(lo_ctrl, 0.94, n_levels)

        lw_val = 1.20 if recolored else 1.10
        ax.contour(gx, gy, z_pert, levels=lv_pert, colors=[c_pert], linewidths=lw_val, zorder=3)
        ax.contour(gx, gy, z_ctrl, levels=lv_ctrl, colors=[c_ctrl], linewidths=lw_val, zorder=4)

        # Centered label beneath each density plot
        xc = rect[0] + rect[2] * 0.5
        fig.text(xc, 0.165, label, fontsize=15.0, color="#111111", ha="center", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
