# -*- coding: utf-8 -*-
"""1:1 replication of d00127: 双特征空间分布映射与流形降维联图 (Nature style)."""
import os
import sys
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import Rectangle

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def build_colormaps():
    """Return (spatial_cmap, umap_cmap) respecting NMA_FIG_* overrides."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP"))

    if has_pal and get_palette is not None:
        pal = get_palette("auto")
        hi = pal[0]
        mid = tuple(0.55 * a + 0.45 * b for a, b in zip(to_rgb("#FFFFFF"), to_rgb(hi)))
        spatial_cmap = LinearSegmentedColormap.from_list(
            "nma_spatial", ["#FFFFFF", mid, hi], N=256
        )
    else:
        spatial_cmap = LinearSegmentedColormap.from_list(
            "orig_spatial",
            ["#FFFFFF", "#ECEBF2", "#C9C5DA", "#8C86A7", "#5A4790", "#3D2970"],
            N=256,
        )

    if has_cmap:
        cname = os.environ["NMA_FIG_CMAP"].strip()
        try:
            umap_cmap = plt.get_cmap(cname)
        except Exception:
            umap_cmap = get_colormap() if get_colormap is not None else plt.get_cmap("viridis")
    else:
        umap_cmap = LinearSegmentedColormap.from_list(
            "orig_umap",
            ["#3D1D5C", "#463570", "#2C6B8E", "#299582", "#69C05E", "#A6D645", "#F5E72E"],
            N=256,
        )
    return spatial_cmap, umap_cmap


def generate_spatial_cloud(seed=17, n_target=1220):
    """Generate organic tilted capsule-shaped spatial sampling coordinates."""
    rng = np.random.default_rng(seed)
    pts = []
    # Rejection sampling with slight jitter to mimic spatial capture spots
    while len(pts) < n_target:
        u = rng.uniform(-1.06, 1.06)
        v = rng.uniform(-0.48, 0.48)
        # Taper slightly at lower-left (u<0), fuller at upper-right (u>0) like Nature original
        taper = 0.88 + 0.22 * np.clip((u + 0.5) / 1.4, 0.0, 1.0)
        half_w = 0.34 * taper * np.sqrt(max(0.0, 1.0 - (u / 1.03) ** 4))
        half_w *= 1.0 + 0.07 * np.sin(2.9 * u + 0.4)
        center_v = 0.04 * np.sin(2.0 * u) - 0.02 * (u ** 2)
        if abs(v - center_v) <= half_w:
            if rng.random() < 0.88 + 0.12 * np.cos(8 * u) * np.sin(9 * v):
                pts.append((u, v))
    pts = np.array(pts)
    # Rotate by +46 degrees to match original diagonal layout
    theta = np.deg2rad(46.0)
    rot = np.array([[np.cos(theta), -np.sin(theta)], [np.sin(theta), np.cos(theta)]])
    xy = pts @ rot.T
    return xy[:, 0], xy[:, 1], pts[:, 0], pts[:, 1]


def generate_umap_manifold(seed=29, n_main=9800, n_island=110):
    """Generate the distinctive dense winged/eared manifold shape with a small remote tail."""
    rng = np.random.default_rng(seed)
    pts = []
    while len(pts) < n_main:
        x = rng.uniform(0.05, 0.72)
        y = rng.uniform(0.03, 0.90)
        # Left upper slender horn/ear tilted slightly outward
        t_ear = np.clip((y - 0.42) / 0.40, 0.0, 1.0)
        x_ear = 0.20 - 0.065 * t_ear
        w_ear = 0.078 * (1.0 - 0.65 * t_ear)
        ear_l = (0.38 <= y <= 0.83) and (abs(x - x_ear) < w_ear)
        # Broad left-to-center main wing body
        body_l = ((x - 0.28) ** 2 / 0.038 + (y - 0.36) ** 2 / 0.055) < 1.0
        body_c = ((x - 0.41) ** 2 / 0.036 + (y - 0.38) ** 2 / 0.048) < 1.0
        # Lower-right rounded lobe (bright corner in feature F1)
        lobe_r = ((x - 0.55) ** 2 / 0.015 + (y - 0.16) ** 2 / 0.025) < 1.0
        # Upper-right slender spine/spike reaching (0.65, 0.84)
        t_spike = np.clip((y - 0.45) / 0.39, 0.0, 1.0)
        x_spike = 0.49 + 0.15 * t_spike
        w_spike = 0.058 * (1.0 - 0.82 * t_spike)
        spike = (0.44 <= y <= 0.86) and (abs(x - x_spike) < w_spike)
        # Smooth V/U saddle notch between left ear and right spike
        notch_floor = 0.46 + 1.55 * ((x - 0.34) ** 2)
        in_notch = (0.20 < x < 0.49) and (y > notch_floor)
        if (ear_l or body_l or body_c or lobe_r or spike) and not in_notch:
            # Slight concave lower bay on bottom-left
            if x < 0.26 and y < 0.14 + 0.25 * (0.26 - x):
                continue
            pts.append((x, y))
    pts = np.array(pts)
    ux, uy = pts[:, 0], pts[:, 1]

    # Small isolated slender tail cluster on far right
    t = rng.uniform(0.0, 1.0, n_island)
    ix = 0.85 + 0.105 * t + rng.normal(0, 0.0035, n_island)
    iy = 0.56 - 0.085 * t + rng.normal(0, 0.0035, n_island)

    return np.concatenate([ux, ix]), np.concatenate([uy, iy])


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "out.png"
    )
    spatial_cmap, umap_cmap = build_colormaps()

    # Exact aspect ratio 724:426 = 1.70
    fig = plt.figure(figsize=(7.24, 4.26), facecolor="#FFFFFF")
    # Transparent full-canvas axes just to preserve exact bounding rectangle and place panel letter
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    bg_ax.set_xlim(0, 1)
    bg_ax.set_ylim(0, 1)
    bg_ax.axis("off")

    # Bold Nature-style panel letter
    bg_ax.text(0.042, 0.885, "d", fontsize=22, fontweight="bold", color="#141414", va="center", ha="left")

    # Synthetic spatial & manifold point clouds
    sx, sy, su, sv = generate_spatial_cloud(seed=17, n_target=1220)
    ux, uy = generate_umap_manifold(seed=29, n_main=9800, n_island=110)
    rng = np.random.default_rng(101)

    # Feature F1 (left): localized patch along LEFT FLANK (sv > 0 after +46 deg rotation!)
    sp_a = np.exp(-((su + 0.28) ** 2 / 0.068 + (sv - 0.17) ** 2 / 0.028))
    sp_a = np.clip(sp_a * (0.35 + 0.85 * rng.random(len(su))), 0, 1)
    sp_a = np.where(sp_a > 0.22, 0.18 + 0.82 * (sp_a - 0.16) / 0.84, sp_a * 0.22)
    sp_a += np.where(rng.random(len(su)) < 0.012, rng.uniform(0.32, 0.72, len(su)), 0.0)
    sp_a = np.clip(sp_a, 0.0, 1.0)

    um_a = 0.96 * np.exp(-((ux - 0.555) ** 2 / 0.0038 + (uy - 0.135) ** 2 / 0.011))
    um_a += 0.36 * np.exp(-((ux - 0.90) ** 2 / 0.003 + (uy - 0.51) ** 2 / 0.003))
    um_a = np.clip(um_a + rng.normal(0.02, 0.032, len(ux)), 0.0, 1.0)

    # Feature F2 (right): broad scattered expression across spatial cloud + rich UMAP belly & upper ear
    patch_b = (
        0.78 * np.exp(-((su + 0.18) ** 2 / 0.15 + (sv + 0.02) ** 2 / 0.11))
        + 0.65 * np.exp(-((su - 0.34) ** 2 / 0.16 + (sv - 0.02) ** 2 / 0.12))
        + 0.45 * np.exp(-((su + 0.58) ** 2 / 0.06 + (sv + 0.12) ** 2 / 0.06))
    )
    sp_b = np.clip(patch_b * rng.uniform(0.0, 1.40, len(su)) ** 1.15, 0, 1)
    sp_b = np.where(rng.random(len(su)) < 0.36, sp_b * 0.16, sp_b)
    sp_b += np.where(rng.random(len(su)) < 0.07, rng.uniform(0.42, 0.95, len(su)), 0.0)
    sp_b = np.clip(sp_b, 0.0, 1.0)

    um_b = (
        0.92 * np.exp(-((ux - 0.38) ** 2 / 0.018 + (uy - 0.23) ** 2 / 0.028))
        + 0.80 * np.exp(-((ux - 0.15) ** 2 / 0.0032 + (uy - 0.63) ** 2 / 0.006))
        + 0.60 * np.exp(-((ux - 0.54) ** 2 / 0.0085 + (uy - 0.20) ** 2 / 0.022))
    )
    um_b = np.clip(um_b * rng.uniform(0.60, 1.15, len(ux)) + rng.normal(0.02, 0.04, len(ux)), 0.0, 1.0)

    # ---- Left Spatial Panel (feature F1) ----
    ax_sp1 = fig.add_axes([0.115, 0.040, 0.385, 0.765])
    ord_a = np.argsort(sp_a)
    ax_sp1.scatter(
        sx[ord_a], sy[ord_a],
        c=sp_a[ord_a], cmap=spatial_cmap, vmin=0.0, vmax=1.0,
        s=11.8, edgecolors="#484852", linewidths=0.28, rasterized=False,
    )
    ax_sp1.set_aspect("equal", adjustable="box")
    ax_sp1.set_xlim(-0.88, 0.88)
    ax_sp1.set_ylim(-0.92, 0.92)
    ax_sp1.axis("off")

    # ---- Right Spatial Panel (feature F2) ----
    ax_sp2 = fig.add_axes([0.562, 0.040, 0.385, 0.765])
    ord_b = np.argsort(sp_b)
    ax_sp2.scatter(
        sx[ord_b], sy[ord_b],
        c=sp_b[ord_b], cmap=spatial_cmap, vmin=0.0, vmax=1.0,
        s=11.8, edgecolors="#484852", linewidths=0.28, rasterized=False,
    )
    ax_sp2.set_aspect("equal", adjustable="box")
    ax_sp2.set_xlim(-0.88, 0.88)
    ax_sp2.set_ylim(-0.92, 0.92)
    ax_sp2.axis("off")

    # ---- Left UMAP Inset (feature F1) ----
    ax_um1 = fig.add_axes([0.042, 0.502, 0.168, 0.238])
    ax_um1.set_facecolor("#FFFFFF")
    ord_ua = np.argsort(um_a)
    ax_um1.scatter(
        ux[ord_ua], uy[ord_ua],
        c=um_a[ord_ua], cmap=umap_cmap, vmin=0.0, vmax=1.0,
        s=0.65, linewidths=0, alpha=0.98, rasterized=False,
    )
    ax_um1.set_xlim(0.0, 1.0)
    ax_um1.set_ylim(0.0, 1.0)
    ax_um1.set_xticks([])
    ax_um1.set_yticks([])
    for sp in ax_um1.spines.values():
        sp.set_edgecolor("#1E1E1E")
        sp.set_linewidth(1.0)

    # ---- Right UMAP Inset (feature F2) ----
    ax_um2 = fig.add_axes([0.498, 0.502, 0.168, 0.238])
    ax_um2.set_facecolor("#FFFFFF")
    ord_ub = np.argsort(um_b)
    ax_um2.scatter(
        ux[ord_ub], uy[ord_ub],
        c=um_b[ord_ub], cmap=umap_cmap, vmin=0.0, vmax=1.0,
        s=0.65, linewidths=0, alpha=0.98, rasterized=False,
    )
    ax_um2.set_xlim(0.0, 1.0)
    ax_um2.set_ylim(0.0, 1.0)
    ax_um2.set_xticks([])
    ax_um2.set_yticks([])
    for sp in ax_um2.spines.values():
        sp.set_edgecolor("#1E1E1E")
        sp.set_linewidth(1.0)

    # ---- Feature Titles ----
    bg_ax.text(0.285, 0.798, "特征 $F_1$", fontsize=16, color="#141414", ha="center", va="bottom", fontweight="bold")
    bg_ax.text(0.742, 0.798, "特征 $F_2$", fontsize=16, color="#141414", ha="center", va="bottom", fontweight="bold")

    # ---- Shared Stacked Dual Colorbars (Center Bottom) ----
    cb_x, cb_w, cb_h = 0.436, 0.088, 0.052
    grad = np.linspace(0, 1, 256).reshape(1, -1)

    ax_cb_sp = fig.add_axes([cb_x, 0.176, cb_w, cb_h])
    ax_cb_sp.imshow(grad, aspect="auto", cmap=spatial_cmap, vmin=0, vmax=1)
    ax_cb_sp.set_xticks([])
    ax_cb_sp.set_yticks([])
    for sp in ax_cb_sp.spines.values():
        sp.set_edgecolor("#1E1E1E")
        sp.set_linewidth(0.95)

    ax_cb_um = fig.add_axes([cb_x, 0.114, cb_w, cb_h])
    ax_cb_um.imshow(grad, aspect="auto", cmap=umap_cmap, vmin=0, vmax=1)
    ax_cb_um.set_xticks([])
    ax_cb_um.set_yticks([])
    for sp in ax_cb_um.spines.values():
        sp.set_edgecolor("#1E1E1E")
        sp.set_linewidth(0.95)

    bg_ax.text(cb_x + cb_w / 2.0, 0.242, "空间分布", fontsize=12.5, color="#141414", ha="center", va="bottom")
    bg_ax.text(cb_x + cb_w / 2.0, 0.098, "流形降维", fontsize=12.5, color="#141414", ha="center", va="top")

    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
