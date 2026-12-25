# -*- coding: utf-8 -*-
"""3D scatter distribution with three orthogonal wall projections (Nature style).

Localized & domain-desensitized pure-code Matplotlib replication of d00613.
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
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
    """Return colors for (main_3d, wall_left_green, wall_right_red, wall_bottom_blue) and optional cmap."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or custom_env or cmap_env)

    if not recolor:
        return {
            "recolor": False,
            "main": "#141414",
            "wall_y": "#92B157",  # olive green (left back wall: T vs lapse rate)
            "wall_x": "#C1504E",  # brick red (right back wall: vapour vs lapse rate)
            "wall_z": "#315888",  # steel blue (bottom wall: vapour vs T)
            "cmap": None,
        }

    pal = get_palette("auto")
    if len(pal) < 4:
        pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
    cmap = plt.get_cmap(cmap_env) if cmap_env else None
    return {
        "recolor": True,
        "main": pal[3],
        "wall_y": pal[2],
        "wall_x": pal[0],
        "wall_z": pal[1],
        "cmap": cmap,
    }


def _generate_data(seed=4314):
    """Synthesize realistic discrete-temperature thermodynamic bands matching reference geometry."""
    rng = np.random.default_rng(seed)

    # Discrete temperature levels produce the characteristic crisp ribbons in 3D
    # and vertical stripes on the back-left projection wall (T vs lapse rate).
    # Denser spacing + mild ambient scatter keeps the bottom floor projection smooth
    # while preserving the crisp Nature-style curving black ribbons.
    t_levels = np.linspace(-23.0, 35.0, 18)
    # Point density peaks around moderate temperatures and tapers softly at both tails.
    counts = np.array([
        110, 170, 260, 370, 490, 620, 740, 820, 840,
        790, 700, 580, 450, 330, 220, 130, 70, 35,
    ])

    xs, ys, zs = [], [], []
    for t0, n in zip(t_levels, counts):
        # Clausius-Clapeyron-like baseline humidity scaling with temperature
        e_center = 0.16 + 0.018 * (t0 + 23.0) + 0.00052 * (t0 + 23.0) ** 2.12
        # Spread widens around intermediate temperatures and narrows near extremes
        spread = 0.15 + 0.48 * np.exp(-((t0 - 3.0) / 18.0) ** 2)
        e_raw = rng.normal(loc=e_center, scale=spread, size=n)

        # Keep bounds natural so the bottom shadow arches cleanly from L toward R
        e_min_t = max(0.04, 0.03 + 0.00032 * max(0.0, t0 + 17.0) ** 2)
        if t0 <= -16:
            e_min_t = max(e_min_t, 0.08 + 0.012 * (-16 - t0))
        e_max_t = min(3.65, 0.50 + 0.052 * (t0 + 23.0) + 0.00018 * (t0 + 23.0) ** 2)
        mask = (e_raw >= e_min_t) & (e_raw <= e_max_t)
        e_band = e_raw[mask]
        if e_band.size == 0:
            continue

        # Subtle within-band temperature jitter
        t_band = t0 + rng.normal(0.0, 0.42, size=e_band.size)

        # Tight, strongly concave-up moist-adiabatic lapse rate curve governed by vapour pressure
        z_base = 9.75 / (1.0 + 0.96 * e_band ** 1.05) + 0.05
        z_noise = rng.normal(0.0, 0.055 + 0.015 * (e_band / 3.5), size=e_band.size)
        z_band = z_base - 0.003 * (t_band - 5.0) + z_noise
        z_band = np.clip(z_band, 0.4, 9.72)

        xs.append(e_band)
        ys.append(t_band)
        zs.append(z_band)

    # Continuous ambient observations from the same physical manifold (softens floor cloud)
    n_amb = 1900
    t_amb = rng.normal(2.0, 13.0, size=n_amb)
    t_amb = np.clip(t_amb, -23.0, 34.0)
    e_amb_c = 0.16 + 0.018 * (t_amb + 23.0) + 0.00052 * np.maximum(0.0, t_amb + 23.0) ** 2.12
    e_amb_s = 0.14 + 0.45 * np.exp(-((t_amb - 3.0) / 18.0) ** 2)
    e_amb = np.clip(rng.normal(e_amb_c, e_amb_s), 0.04, 3.60)
    z_amb = 9.75 / (1.0 + 0.96 * e_amb ** 1.05) + 0.05 + rng.normal(0.0, 0.06, size=n_amb)
    z_amb = np.clip(z_amb, 0.4, 9.72)
    xs.append(e_amb)
    ys.append(t_amb)
    zs.append(z_amb)

    # Delicate sparse tail extending toward warm/high-vapour corner (right)
    n_tail = 85
    t_tail = rng.uniform(18.0, 36.5, size=n_tail)
    e_tail = 1.75 + 0.092 * (t_tail - 18.0) + rng.normal(0.0, 0.16, size=n_tail)
    e_tail = np.clip(e_tail, 1.5, 3.68)
    z_tail = 9.75 / (1.0 + 0.96 * e_tail ** 1.05) + 0.05 + rng.normal(0.0, 0.05, size=n_tail)
    xs.append(e_tail)
    ys.append(t_tail)
    zs.append(z_tail)

    return np.concatenate(xs), np.concatenate(ys), np.concatenate(zs)


def build_figure(out_png: Path):
    colors = _resolve_colors()
    x, y, z = _generate_data()

    x_min, x_max = 0.0, 3.85
    y_min, y_max = -30.0, 42.0
    z_min, z_max = 0.0, 10.4

    fig = plt.figure(figsize=(4.45, 4.16), facecolor="#FFFFFF")
    ax = fig.add_subplot(111, projection="3d", facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.07, right=0.97, bottom=0.10, top=0.96)

    # Orthogonal projection gives crisp parallel cube edges matching Nature style
    ax.set_proj_type("ortho")
    ax.set_box_aspect((1.0, 1.0, 0.96))
    ax.view_init(elev=30, azim=-45)

    # Transparent clean white panes, no grid, no default pane shading
    ax.grid(False)
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.set_pane_color((1.0, 1.0, 1.0, 0.0))
        axis._axinfo["grid"]["color"] = (1.0, 1.0, 1.0, 0.0)
        axis.line.set_color((0.0, 0.0, 0.0, 1.0))
        axis.line.set_linewidth(1.15)

    # Draw the 9 visible open-front cube edges crisply in black
    edge_kw = dict(color="#0F0F0F", linewidth=1.2, solid_capstyle="round", zorder=1)
    # Bottom diamond
    ax.plot([x_min, x_max], [y_min, y_min], [z_min, z_min], **edge_kw)
    ax.plot([x_max, x_max], [y_min, y_max], [z_min, z_min], **edge_kw)
    ax.plot([x_max, x_min], [y_max, y_max], [z_min, z_min], **edge_kw)
    ax.plot([x_min, x_min], [y_max, y_min], [z_min, z_min], **edge_kw)
    # Top back edges
    ax.plot([x_min, x_min], [y_min, y_max], [z_max, z_max], **edge_kw)
    ax.plot([x_min, x_max], [y_max, y_max], [z_max, z_max], **edge_kw)
    # Three vertical edges (left, back-center, right)
    ax.plot([x_min, x_min], [y_min, y_min], [z_min, z_max], **edge_kw)
    ax.plot([x_min, x_min], [y_max, y_max], [z_min, z_max], **edge_kw)
    ax.plot([x_max, x_max], [y_max, y_max], [z_min, z_max], **edge_kw)

    # Wall projections (plotted first so main 3D cloud sits visually on top)
    # 1. Bottom floor projection (z = z_min): Water vapour vs Temperature (blue)
    ax.scatter(
        x, y, np.full_like(z, z_min + 0.01),
        s=0.65, c=colors["wall_z"], alpha=0.28 if not colors["recolor"] else 0.72,
        linewidths=0, depthshade=False, rasterized=False, zorder=2,
    )
    # 2. Left back wall projection (x = x_min): Temperature vs Lapse rate (olive green)
    ax.scatter(
        np.full_like(x, x_min + 0.01), y, z,
        s=0.70, c=colors["wall_y"], alpha=0.45 if not colors["recolor"] else 0.76,
        linewidths=0, depthshade=False, rasterized=False, zorder=2,
    )
    # 3. Right back wall projection (y = y_max): Water vapour vs Lapse rate (brick red)
    ax.scatter(
        x, np.full_like(y, y_max - 0.01), z,
        s=0.65, c=colors["wall_x"], alpha=0.58 if not colors["recolor"] else 0.80,
        linewidths=0, depthshade=False, rasterized=False, zorder=2,
    )

    # Main 3D scatter cloud
    if colors["recolor"] and colors["cmap"] is not None:
        norm_z = (z - z.min()) / max(1e-6, z.max() - z.min())
        main_c = colors["cmap"](norm_z)
        main_alpha = 0.88
    else:
        main_c = colors["main"]
        main_alpha = 0.78

    ax.scatter(
        x, y, z,
        s=0.78, c=main_c, alpha=main_alpha,
        linewidths=0, depthshade=False, rasterized=False, zorder=4,
    )

    # Axis limits, ticks, and clean Chinese labels
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)
    ax.set_zlim(z_min, z_max)

    ax.set_xticks([1, 2, 3])
    ax.set_yticks([-20, 0, 20, 40])
    ax.set_zticks([0, 2, 4, 6, 8])

    ax.tick_params(axis="x", which="major", pad=0.5, length=0, labelsize=10.5, colors="#111111")
    ax.tick_params(axis="y", which="major", pad=1.0, length=0, labelsize=10.5, colors="#111111")
    ax.tick_params(axis="z", which="major", pad=2.0, length=0, labelsize=10.5, colors="#111111")

    ax.set_xlabel("水汽分压\n(hPa)", fontsize=11.0, color="#111111", labelpad=16.5)
    ax.set_ylabel("温度\n(°C)", fontsize=11.0, color="#111111", labelpad=15.0)
    ax.set_zlabel("温度递减率\n(°C/km)", fontsize=11.0, color="#111111", labelpad=12.0)

    # Ensure z-axis is placed cleanly on the front-left edge matching reference
    ax.zaxis._axinfo["juggled"] = (1, 2, 0)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
