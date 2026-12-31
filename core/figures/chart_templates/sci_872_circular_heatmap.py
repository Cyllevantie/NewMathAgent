# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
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


def _make_random_walk_to_target(rng, start, end, n_steps=320, noise_scale=0.11, bias_pts=None):
    """Generate a smooth Brownian-bridge-like diffusion trajectory from start to end."""
    t = np.linspace(0.0, 1.0, n_steps)
    # Build piecewise anchor curve if intermediate waypoints are given
    if bias_pts is not None:
        pts = np.vstack([start, bias_pts, end])
        seg_t = np.linspace(0.0, 1.0, len(pts))
        base_x = np.interp(t, seg_t, pts[:, 0])
        base_y = np.interp(t, seg_t, pts[:, 1])
    else:
        base_x = start[0] + (end[0] - start[0]) * t
        base_y = start[1] + (end[1] - start[1]) * t

    # Brownian bridge noise pinned at endpoints
    wx = np.cumsum(rng.normal(0.0, noise_scale, n_steps))
    wy = np.cumsum(rng.normal(0.0, noise_scale, n_steps))
    wx -= wx[0] + (wx[-1] - wx[0]) * t
    wy -= wy[0] + (wy[-1] - wy[0]) * t

    # Slightly increase diffusion wobble in the middle region
    env = 0.35 + 0.65 * np.sin(np.pi * t) ** 0.55
    x = base_x + wx * env
    y = base_y + wy * env
    # Keep final jump straight-ish like late-step denoising collapse
    x[-1], y[-1] = end[0], end[1]
    return x, y


def _make_straight_bridge(rng, start, end, mid_pt=None, n_steps=60, jitter=0.015):
    """Generate a nearly straight quotient-space trajectory with subtle stochasticity."""
    t = np.linspace(0.0, 1.0, n_steps)
    if mid_pt is not None:
        pts = np.vstack([start, mid_pt, end])
        seg_t = np.array([0.0, 0.30, 1.0])
        bx = np.interp(t, seg_t, pts[:, 0])
        by = np.interp(t, seg_t, pts[:, 1])
    else:
        bx = start[0] + (end[0] - start[0]) * t
        by = start[1] + (end[1] - start[1]) * t

    wx = np.cumsum(rng.normal(0.0, jitter, n_steps))
    wy = np.cumsum(rng.normal(0.0, jitter, n_steps))
    wx -= wx[0] + (wx[-1] - wx[0]) * t
    wy -= wy[0] + (wy[-1] - wy[0]) * t
    x = bx + wx
    y = by + wy
    x[0], y[0] = start[0], start[1]
    x[-1], y[-1] = end[0], end[1]
    return x, y


def _sample_annulus_conv(rng, n_samples=1650, r_in=2.0, r_out=4.0):
    """Sample ring points matching conventional equivariant diffusion output."""
    theta = rng.uniform(0.0, 2.0 * np.pi, n_samples)
    # Mildly denser toward inner-middle annulus, well spread across [2, 4]
    u = rng.uniform(0.0, 1.0, n_samples)
    r = r_in + (r_out - r_in) * (u ** 0.80)
    r += rng.normal(0.0, 0.085, n_samples)
    # Add a small fraction of slightly farther radial outliers
    out_mask = rng.random(n_samples) < 0.04
    r[out_mask] += rng.normal(0.0, 0.20, out_mask.sum())
    r = np.clip(r, 1.80, 4.28)
    return r * np.cos(theta), r * np.sin(theta)


def _sample_annulus_quotient(rng, n_samples=1650, r_in=2.0, r_out=4.0):
    """Sample ring points matching quotient-space diffusion output."""
    theta = rng.uniform(0.0, 2.0 * np.pi, n_samples)
    u = rng.uniform(0.0, 1.0, n_samples)
    r = r_in * (r_out / r_in) ** (u ** 0.95)
    r += rng.normal(0.0, 0.075, n_samples)
    out_mask = rng.random(n_samples) < 0.025
    r[out_mask] += rng.normal(0.0, 0.16, out_mask.sum())
    r = np.clip(r, 1.84, 4.24)
    return r * np.cos(theta), r * np.sin(theta)


def _resolve_colors():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_discrete = bool(pal_env or custom_env)

    if recolor_discrete:
        pal = get_palette("auto")
        if len(pal) < 6:
            pal = (pal * 6)[:6]
        conv_traj = [pal[0], pal[2], pal[4]]
        quot_traj = [pal[1], pal[3], pal[5]]
        conv_scat = pal[0]
        quot_scat = pal[1]
    else:
        conv_traj = ["#9BE89B", "#89CFE8", "#F4A582"]
        quot_traj = ["#3A8C42", "#2B8AE8", "#BC6A35"]
        conv_scat = "#E59F28"
        quot_scat = "#2C8A37"

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        cmap_alpha = 0.88
    elif recolor_discrete:
        cmap = LinearSegmentedColormap.from_list(
            "theme_annulus", ["#FFFFFF", pal[0], pal[1]]
        )
        cmap_alpha = 0.80
    else:
        cmap = plt.get_cmap("Greys")
        cmap_alpha = 0.78

    return conv_traj, quot_traj, conv_scat, quot_scat, cmap, cmap_alpha


def main():
    rng = np.random.default_rng(20260154)
    conv_traj, quot_traj, conv_scat, quot_scat, annulus_cmap, cmap_alpha = _resolve_colors()

    # Precompute annulus density field: 1 / (2 * pi * r) gives ~0.0796 at r=2, ~0.0398 at r=4
    n_grid = 500
    gx = np.linspace(-4.2, 4.2, n_grid)
    gy = np.linspace(-4.2, 4.2, n_grid)
    XX, YY = np.meshgrid(gx, gy)
    RR = np.hypot(XX, YY)
    r_in, r_out = 2.0, 4.0
    ZZ = np.where((RR >= r_in) & (RR <= r_out), 1.0 / (2.0 * np.pi * RR), np.nan)
    vmin, vmax = 0.0, 1.0 / (4.0 * np.pi)

    # Exact target aspect ratio: 978 / 307 = 3.1857
    fig = plt.figure(figsize=(13.5, 4.24), facecolor="#FFFFFF")
    # 3 equal square panels with their individual colorbars positioned tightly
    axes_rects = [
        [0.036, 0.110, 0.256, 0.800],
        [0.371, 0.110, 0.256, 0.800],
        [0.706, 0.110, 0.256, 0.800],
    ]
    cbar_rects = [
        [0.305, 0.140, 0.012, 0.742],
        [0.640, 0.140, 0.012, 0.742],
        [0.971, 0.140, 0.012, 0.742],
    ]

    titles = ["轨迹对比", "常规等变扩散", "商空间扩散"]
    c_ticks = [0.00, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07]

    # ---------- Panel 1: Trajectory Comparison ----------
    ax0 = fig.add_axes(axes_rects[0], facecolor="#FFFFFF")
    im0 = ax0.imshow(
        ZZ,
        extent=[gx[0], gx[-1], gy[0], gy[-1]],
        origin="lower",
        cmap=annulus_cmap,
        vmin=vmin,
        vmax=vmax,
        alpha=cmap_alpha,
        interpolation="bilinear",
        zorder=1,
    )

    # 3 pairs of trajectories matching reference layout
    # Pair 1: green
    g_conv_x, g_conv_y = _make_random_walk_to_target(
        rng,
        start=np.array([-0.05, -0.05]),
        end=np.array([-2.50, -2.50]),
        n_steps=380,
        noise_scale=0.055,
        bias_pts=np.array([[-0.65, -0.55], [-1.30, -1.20], [-0.45, -1.95], [-1.65, -2.20]]),
    )
    g_quot_x, g_quot_y = _make_straight_bridge(
        rng,
        start=np.array([-0.36, 0.09]),
        end=np.array([-3.26, 1.72]),
        mid_pt=np.array([-0.98, 0.52]),
        n_steps=60,
        jitter=0.012,
    )
    ax0.plot(g_conv_x, g_conv_y, color=conv_traj[0], lw=1.05, alpha=0.90, zorder=3)
    ax0.scatter([g_conv_x[-1]], [g_conv_y[-1]], s=24, marker="s", color=conv_traj[0],
                edgecolors="none", zorder=5)
    ax0.plot(g_quot_x, g_quot_y, color=quot_traj[0], lw=1.15, ls=(0, (5, 3)), alpha=0.94, zorder=4)
    ax0.scatter([-0.98], [0.52], s=22, marker="o", color=quot_traj[0], edgecolors="none", zorder=5)
    ax0.scatter([g_quot_x[-1]], [g_quot_y[-1]], s=24, marker="s", color=quot_traj[0],
                edgecolors="none", zorder=5)

    # Pair 2: blue
    b_conv_x, b_conv_y = _make_random_walk_to_target(
        rng,
        start=np.array([-0.08, -0.06]),
        end=np.array([-2.38, -2.06]),
        n_steps=340,
        noise_scale=0.055,
        bias_pts=np.array([[-0.85, -0.35], [-1.25, -0.60], [-1.05, -1.05], [-1.72, -1.25]]),
    )
    # Final crisp segment to endpoint
    b_conv_x = np.concatenate([b_conv_x[:-18], np.linspace(b_conv_x[-18], -2.38, 18)])
    b_conv_y = np.concatenate([b_conv_y[:-18], np.linspace(b_conv_y[-18], -2.06, 18)])

    b_quot_x, b_quot_y = _make_straight_bridge(
        rng,
        start=np.array([-0.06, -0.06]),
        end=np.array([-1.68, -1.56]),
        mid_pt=np.array([-1.20, -1.10]),
        n_steps=50,
        jitter=0.010,
    )
    ax0.plot(b_conv_x, b_conv_y, color=conv_traj[1], lw=1.05, alpha=0.92, zorder=3)
    ax0.scatter([b_conv_x[-1]], [b_conv_y[-1]], s=24, marker="s", color=conv_traj[1],
                edgecolors="none", zorder=5)
    ax0.plot(b_quot_x, b_quot_y, color=quot_traj[1], lw=1.15, ls=(0, (5, 3)), alpha=0.94, zorder=4)
    ax0.scatter([-1.20], [-1.10], s=20, marker="s", color=quot_traj[1], edgecolors="none", zorder=5)
    ax0.scatter([b_quot_x[-1]], [b_quot_y[-1]], s=24, marker="s", color=quot_traj[1],
                edgecolors="none", zorder=5)

    # Pair 3: salmon / sienna
    o_conv_x, o_conv_y = _make_random_walk_to_target(
        rng,
        start=np.array([0.05, 0.05]),
        end=np.array([0.96, -2.86]),
        n_steps=420,
        noise_scale=0.058,
        bias_pts=np.array([[0.22, 0.65], [0.42, 0.12], [0.15, -0.95], [0.22, -1.95], [0.68, -2.35]]),
    )
    o_quot_x, o_quot_y = _make_straight_bridge(
        rng,
        start=np.array([-0.38, 0.09]),
        end=np.array([-3.38, 0.92]),
        mid_pt=np.array([-1.65, 0.45]),
        n_steps=60,
        jitter=0.008,
    )
    ax0.plot(o_conv_x, o_conv_y, color=conv_traj[2], lw=1.05, alpha=0.90, zorder=3)
    ax0.scatter([o_conv_x[-1]], [o_conv_y[-1]], s=24, marker="s", color=conv_traj[2],
                edgecolors="none", zorder=5)
    ax0.plot(o_quot_x, o_quot_y, color=quot_traj[2], lw=1.15, ls=(0, (5, 3)), alpha=0.92, zorder=4)
    ax0.scatter([-0.38], [0.09], s=18, marker="o", color=quot_traj[2], edgecolors="none", zorder=5)
    ax0.scatter([o_quot_x[-1]], [o_quot_y[-1]], s=26, marker="o", color=quot_traj[2],
                edgecolors="none", zorder=5)

    ax0.set_xlim(-4.5, 4.5)
    ax0.set_ylim(-4.5, 4.5)
    ax0.set_xticks(np.arange(-4, 5, 1))
    ax0.set_yticks(np.arange(-4, 5, 1))

    leg_handles = [
        Line2D([0], [0], color=conv_traj[0], lw=1.2, ls="-", label="常规等变扩散"),
        Line2D([0], [0], color=quot_traj[0], lw=1.2, ls=(0, (5, 3)), label="商空间扩散"),
        Line2D([0], [0], color=conv_traj[1], lw=1.2, ls="-", label="常规等变扩散"),
        Line2D([0], [0], color=quot_traj[1], lw=1.2, ls=(0, (5, 3)), label="商空间扩散"),
        Line2D([0], [0], color=conv_traj[2], lw=1.2, ls="-", label="常规等变扩散"),
        Line2D([0], [0], color=quot_traj[2], lw=1.2, ls=(0, (5, 3)), label="商空间扩散"),
    ]
    ax0.legend(
        handles=leg_handles,
        loc="upper right",
        bbox_to_anchor=(0.985, 0.985),
        fontsize=8.2,
        frameon=True,
        facecolor="#FFFFFF",
        framealpha=0.88,
        edgecolor="#CCCCCC",
        handlelength=1.8,
        handletextpad=0.6,
        labelspacing=0.35,
        borderpad=0.42,
    )

    # ---------- Panel 2: Conventional Equivariant Diffusion ----------
    ax1 = fig.add_axes(axes_rects[1], facecolor="#FFFFFF")
    im1 = ax1.imshow(
        ZZ,
        extent=[gx[0], gx[-1], gy[0], gy[-1]],
        origin="lower",
        cmap=annulus_cmap,
        vmin=vmin,
        vmax=vmax,
        alpha=cmap_alpha,
        interpolation="bilinear",
        zorder=1,
    )
    sx1, sy1 = _sample_annulus_conv(rng, n_samples=1650, r_in=r_in, r_out=r_out)
    ax1.scatter(sx1, sy1, s=6.5, color=conv_scat, alpha=0.66, edgecolors="none",
                label="生成样本", zorder=3)
    ax1.set_xlim(-4.75, 4.75)
    ax1.set_ylim(-4.75, 4.75)
    ax1.set_xticks(np.arange(-4, 5, 2))
    ax1.set_yticks(np.arange(-4, 5, 2))
    ax1.legend(
        loc="upper right",
        bbox_to_anchor=(0.98, 0.98),
        fontsize=9.8,
        markerscale=1.4,
        frameon=True,
        facecolor="#FFFFFF",
        framealpha=0.88,
        edgecolor="#CCCCCC",
        handletextpad=0.4,
        borderpad=0.38,
    )

    # ---------- Panel 3: Quotient-space Diffusion ----------
    ax2 = fig.add_axes(axes_rects[2], facecolor="#FFFFFF")
    im2 = ax2.imshow(
        ZZ,
        extent=[gx[0], gx[-1], gy[0], gy[-1]],
        origin="lower",
        cmap=annulus_cmap,
        vmin=vmin,
        vmax=vmax,
        alpha=cmap_alpha,
        interpolation="bilinear",
        zorder=1,
    )
    sx2, sy2 = _sample_annulus_quotient(rng, n_samples=1650, r_in=r_in, r_out=r_out)
    ax2.scatter(sx2, sy2, s=6.5, color=quot_scat, alpha=0.66, edgecolors="none",
                label="生成样本", zorder=3)
    ax2.set_xlim(-4.75, 4.75)
    ax2.set_ylim(-4.75, 4.75)
    ax2.set_xticks(np.arange(-4, 5, 2))
    ax2.set_yticks(np.arange(-4, 5, 2))
    ax2.legend(
        loc="upper right",
        bbox_to_anchor=(0.98, 0.98),
        fontsize=9.8,
        markerscale=1.4,
        frameon=True,
        facecolor="#FFFFFF",
        framealpha=0.88,
        edgecolor="#CCCCCC",
        handletextpad=0.4,
        borderpad=0.38,
    )

    # Shared axis styling + colorbars
    for ax, im, c_rect, title in zip((ax0, ax1, ax2), (im0, im1, im2), cbar_rects, titles):
        ax.set_axisbelow(True)
        ax.set_aspect("equal", adjustable="box")
        ax.set_title(title, fontsize=14.0, pad=6.5, color="#111111", fontweight="normal")
        ax.set_xlabel("x", fontsize=12.5, labelpad=2.5, color="#222222")
        ax.set_ylabel("y", fontsize=12.5, labelpad=2.5, color="#222222")
        ax.tick_params(axis="both", which="major", labelsize=7.2, length=2.8, width=0.65,
                       pad=2.5, color="#444444", labelcolor="#333333")
        ax.grid(True, color="#E6E6E6", linewidth=0.5, zorder=0)
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_color("#4D4D4D")
            sp.set_linewidth(0.75)

        cax = fig.add_axes(c_rect)
        cb = fig.colorbar(im, cax=cax)
        cb.set_ticks(c_ticks)
        cb.set_ticklabels([f"{t:.2f}" for t in c_ticks])
        cb.ax.tick_params(labelsize=6.5, length=2.4, width=0.55, pad=2.0,
                          color="#444444", labelcolor="#333333")
        cb.outline.set_edgecolor("#4D4D4D")
        cb.outline.set_linewidth(0.6)

    # Invisible corner anchors to lock aspect ratio under bbox_inches="tight"
    fig.text(0.001, 0.001, ".", color="#FFFFFF", fontsize=1, alpha=0.01)
    fig.text(0.999, 0.999, ".", color="#FFFFFF", fontsize=1, alpha=0.01)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
