# -*- coding: utf-8 -*-
"""1:1 standalone matplotlib replication of d00554 (UMAP scatter with zoomed inset)."""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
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


def _sample_poly_organic(rng, verts, n_target, density_centers=None, hole_centers=None, edge_sigma=0.0045):
    """Sample dense organic UMAP points inside a polygon with subtle clumping and micropores."""
    verts = np.asarray(verts, dtype=float)
    path = MplPath(verts)
    xmin, ymin = verts.min(axis=0)
    xmax, ymax = verts.max(axis=0)

    pts = []
    batch = max(n_target * 3, 4000)
    while sum(len(p) for p in pts) < n_target:
        cand = np.column_stack([
            rng.uniform(xmin, xmax, batch),
            rng.uniform(ymin, ymax, batch),
        ])
        mask = path.contains_points(cand)
        cand = cand[mask]
        if len(cand) == 0:
            continue

        keep_prob = np.full(len(cand), 0.72)
        if density_centers:
            for cx, cy, sx, sy, w in density_centers:
                d2 = ((cand[:, 0] - cx) / sx) ** 2 + ((cand[:, 1] - cy) / sy) ** 2
                keep_prob += w * np.exp(-0.5 * d2)
        if hole_centers:
            for hx, hy, r, strength in hole_centers:
                d2 = ((cand[:, 0] - hx) / r) ** 2 + ((cand[:, 1] - hy) / r) ** 2
                keep_prob *= (1.0 - strength * np.exp(-0.5 * d2))

        keep_prob = np.clip(keep_prob, 0.0, 1.0)
        cand = cand[rng.random(len(cand)) < keep_prob]
        if len(cand) > 0:
            if edge_sigma > 0:
                cand = cand + rng.normal(0.0, edge_sigma, cand.shape)
            pts.append(cand)

    return np.vstack(pts)[:n_target]


def _sample_filament(rng, ctrl_pts, n_pts, spread_x, spread_y=None):
    """Sample organic points along a piecewise polyline filament."""
    ctrl = np.asarray(ctrl_pts, dtype=float)
    if spread_y is None:
        spread_y = spread_x
    segs = np.diff(ctrl, axis=0)
    lens = np.linalg.norm(segs, axis=1)
    cum = np.concatenate([[0.0], np.cumsum(lens)])
    total = cum[-1]
    t = rng.uniform(0.0, total, n_pts)
    idx = np.clip(np.searchsorted(cum, t, side="right") - 1, 0, len(segs) - 1)
    local_u = (t - cum[idx]) / np.maximum(lens[idx], 1e-9)
    base = ctrl[idx] + segs[idx] * local_u[:, None]
    noise = np.column_stack([
        rng.normal(0.0, spread_x, n_pts),
        rng.normal(0.0, spread_y, n_pts),
    ])
    return base + noise


def _build_umap_data(seed=42):
    rng = np.random.default_rng(seed)

    # 1. Main dense manifold body (including sloping upper-left shoreline through zoom box)
    main_poly = [
        (0.522, 0.296), (0.528, 0.324), (0.548, 0.348), (0.576, 0.371),
        (0.606, 0.382), (0.640, 0.386), (0.678, 0.391), (0.710, 0.415),
        (0.735, 0.455), (0.750, 0.460), (0.770, 0.440), (0.778, 0.395),
        (0.790, 0.365), (0.806, 0.352), (0.794, 0.326), (0.776, 0.305),
        (0.785, 0.268), (0.786, 0.228), (0.768, 0.195), (0.742, 0.172),
        (0.708, 0.158), (0.668, 0.148), (0.630, 0.152), (0.592, 0.156),
        (0.562, 0.176), (0.542, 0.210), (0.528, 0.252),
    ]
    main_holes = [
        (0.558, 0.246, 0.011, 0.65),
        (0.625, 0.205, 0.010, 0.60),
        (0.718, 0.240, 0.012, 0.65),
        (0.758, 0.275, 0.009, 0.55),
        (0.692, 0.335, 0.008, 0.55),
        (0.742, 0.355, 0.008, 0.55),
        (0.650, 0.280, 0.007, 0.50),
        (0.595, 0.310, 0.004, 0.72),
        (0.632, 0.338, 0.004, 0.68),
        (0.556, 0.328, 0.004, 0.65),
        (0.608, 0.355, 0.004, 0.60),
    ]
    main_dens = [
        (0.620, 0.335, 0.055, 0.040, 0.35),
        (0.675, 0.235, 0.050, 0.055, 0.30),
        (0.735, 0.365, 0.035, 0.045, 0.25),
    ]
    pts_main = _sample_poly_organic(rng, main_poly, 6800, main_dens, main_holes, edge_sigma=0.0022)

    # Extra sharp sloping interior density for zoom box so zoomed view looks ultra-authentic
    zoom_poly = [
        (0.520, 0.300), (0.523, 0.326), (0.539, 0.346), (0.558, 0.366),
        (0.584, 0.382), (0.620, 0.388), (0.665, 0.391), (0.682, 0.392),
        (0.682, 0.296), (0.520, 0.296),
    ]
    zoom_holes = [
        (0.545, 0.315, 0.0040, 0.70),
        (0.582, 0.332, 0.0032, 0.65),
        (0.618, 0.348, 0.0035, 0.68),
        (0.640, 0.318, 0.0030, 0.60),
        (0.568, 0.358, 0.0028, 0.58),
    ]
    pts_zoom_fill = _sample_poly_organic(rng, zoom_poly, 2400, hole_centers=zoom_holes, edge_sigma=0.0012)

    # 2. Upper vertical chimney / neck / crown
    chimney_poly = [
        (0.715, 0.415), (0.736, 0.448), (0.742, 0.495), (0.748, 0.538),
        (0.746, 0.582), (0.732, 0.618), (0.718, 0.642), (0.732, 0.656),
        (0.752, 0.652), (0.766, 0.626), (0.778, 0.594), (0.794, 0.598),
        (0.812, 0.620), (0.818, 0.608), (0.806, 0.566), (0.792, 0.520),
        (0.776, 0.468), (0.768, 0.425),
    ]
    chimney_holes = [
        (0.778, 0.565, 0.011, 0.85),
        (0.746, 0.628, 0.009, 0.72),
    ]
    pts_chimney = _sample_poly_organic(rng, chimney_poly, 1050, hole_centers=chimney_holes, edge_sigma=0.0018)

    # 3. Right detached oval lobe
    right_poly = [
        (0.812, 0.305), (0.848, 0.312), (0.888, 0.295), (0.916, 0.258),
        (0.922, 0.205), (0.908, 0.152), (0.876, 0.105), (0.838, 0.072),
        (0.802, 0.076), (0.785, 0.108), (0.788, 0.152), (0.796, 0.198),
        (0.792, 0.246), (0.795, 0.285),
    ]
    right_holes = [
        (0.838, 0.215, 0.009, 0.55),
        (0.872, 0.165, 0.010, 0.58),
        (0.818, 0.125, 0.008, 0.55),
        (0.865, 0.260, 0.008, 0.50),
    ]
    right_dens = [
        (0.868, 0.205, 0.032, 0.055, 0.38),
        (0.818, 0.105, 0.024, 0.030, 0.30),
    ]
    pts_right = _sample_poly_organic(rng, right_poly, 1950, right_dens, right_holes, edge_sigma=0.0020)

    # 4. Bottom-left lacy cluster lobe
    bl_poly = [
        (0.478, 0.236), (0.512, 0.244), (0.538, 0.228), (0.548, 0.196),
        (0.536, 0.164), (0.520, 0.132), (0.498, 0.095), (0.478, 0.072),
        (0.448, 0.080), (0.428, 0.106), (0.426, 0.138), (0.446, 0.168),
        (0.460, 0.205),
    ]
    bl_holes = [
        (0.488, 0.188, 0.012, 0.85),
        (0.462, 0.128, 0.011, 0.78),
        (0.508, 0.145, 0.009, 0.72),
        (0.478, 0.104, 0.008, 0.65),
    ]
    pts_bl = _sample_poly_organic(rng, bl_poly, 720, hole_centers=bl_holes, edge_sigma=0.0020)

    # Sparse connector bridge between main body and right lobe & bottom-left lobe
    pts_bridge_r = _sample_filament(rng, [(0.755, 0.260), (0.790, 0.245), (0.806, 0.225)], 140, 0.008, 0.012)
    pts_bridge_r2 = _sample_filament(rng, [(0.768, 0.215), (0.792, 0.195)], 70, 0.006, 0.008)
    pts_bridge_bl = _sample_filament(rng, [(0.525, 0.210), (0.555, 0.195), (0.585, 0.180)], 110, 0.009, 0.012)
    pts_bridge_b = _sample_filament(rng, [(0.520, 0.160), (0.555, 0.168), (0.595, 0.175)], 85, 0.009, 0.008)

    # 5. Detached left-mid streak
    pts_left_twig = np.vstack([
        _sample_filament(rng, [(0.088, 0.305), (0.102, 0.318), (0.118, 0.348), (0.142, 0.386)], 160, 0.0038, 0.0040),
        _sample_filament(rng, [(0.098, 0.295), (0.115, 0.292), (0.112, 0.318)], 45, 0.0032, 0.0032),
    ])

    # 6. Top thin curved strip and comma cluster
    pts_top_arc = _sample_filament(
        rng,
        [(0.396, 0.822), (0.418, 0.808), (0.452, 0.802), (0.492, 0.798), (0.524, 0.790)],
        130, 0.0030, 0.0026,
    )
    pts_top_comma = np.vstack([
        _sample_filament(rng, [(0.526, 0.768), (0.542, 0.778), (0.555, 0.792)], 60, 0.0032, 0.0036),
        _sample_filament(rng, [(0.555, 0.792), (0.544, 0.760), (0.538, 0.728), (0.530, 0.706)], 95, 0.0040, 0.0038),
    ])

    # 7. Tiny isolated cluster just beneath inset
    pts_tiny = np.vstack([
        rng.normal([0.386, 0.454], [0.0045, 0.0032], (14, 2)),
        rng.normal([0.410, 0.448], [0.0020, 0.0018], (5, 2)),
    ])

    # 8. Sparse scattered edge stray points around main cloud
    pts_stray = np.vstack([
        rng.normal([0.655, 0.125], [0.032, 0.015], (25, 2)),
        rng.normal([0.742, 0.155], [0.018, 0.012], (20, 2)),
        rng.normal([0.505, 0.258], [0.014, 0.010], (16, 2)),
        rng.normal([0.815, 0.095], [0.016, 0.012], (18, 2)),
    ])

    pts_gray = np.vstack([
        pts_main, pts_zoom_fill, pts_chimney, pts_right, pts_bl,
        pts_bridge_r, pts_bridge_r2, pts_bridge_bl, pts_bridge_b,
        pts_left_twig, pts_top_arc, pts_top_comma, pts_tiny, pts_stray,
    ])

    # Light gray ("未标注") points: scattered sparsely across main cloud, chimney, right/bottom-left lobes,
    # plus 2 specifically positioned inside the zoom box just like reference
    na_fixed = np.array([
        [0.618, 0.332],
        [0.648, 0.339],
    ])
    na_idx = rng.choice(len(pts_main), size=36, replace=False)
    na_idx_r = rng.choice(len(pts_right), size=10, replace=False)
    na_idx_c = rng.choice(len(pts_chimney), size=10, replace=False)
    na_idx_bl = rng.choice(len(pts_bl), size=9, replace=False)
    pts_na = np.vstack([
        pts_main[na_idx],
        pts_right[na_idx_r],
        pts_chimney[na_idx_c],
        pts_bl[na_idx_bl],
        na_fixed,
    ])

    # Bright red ("对照样本") points: exact positions matching reference (2 inside zoom box + 1 lower main cloud)
    pts_red = np.array([
        [0.571, 0.322],
        [0.653, 0.344],
        [0.666, 0.212],
    ])

    return pts_gray, pts_na, pts_red


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Theme / recolor hook
    use_theme = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    use_cmap = bool(os.environ.get("NMA_FIG_CMAP"))
    if use_theme:
        pal = get_palette("auto")
        c_main = pal[1] if len(pal) > 1 else pal[0]
        c_target = pal[0]
        c_na = pal[2] if len(pal) > 2 else "#B8B8B8"
    elif use_cmap:
        cm = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        c_main = cm(0.28)
        c_target = cm(0.88)
        c_na = cm(0.62)
    else:
        c_main = "#595959"
        c_target = "#FD0100"
        c_na = "#D6D6D6"

    c_frame = "#221E1E"

    # Match reference image aspect ratio (528 x 588 -> AR = 0.898)
    fig = plt.figure(figsize=(5.28, 5.88), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Invisible full-canvas anchor keeps aspect ratio intact with bbox_inches="tight"
    ax.add_patch(mpatches.Rectangle((0.0, 0.0), 1.0, 1.0, facecolor="none", edgecolor="none"))

    pts_gray, pts_na, pts_red = _build_umap_data(seed=42)

    # Main scatter layer
    ax.scatter(pts_gray[:, 0], pts_gray[:, 1], s=4.8, c=[c_main], edgecolors="none", alpha=1.0, rasterized=False, zorder=2)
    ax.scatter(pts_na[:, 0], pts_na[:, 1], s=6.8, c=[c_na], edgecolors="none", alpha=1.0, zorder=3)
    ax.scatter(pts_red[:, 0], pts_red[:, 1], s=10.5, c=[c_target], edgecolors="none", alpha=1.0, zorder=4)

    # Zoom box (main plot) and Inset box (exact isotropic 2.52x magnification)
    zx0, zx1 = 0.520, 0.680
    zy0, zy1 = 0.298, 0.398
    zoom_scale = 2.52
    ix0, iy0 = 0.077, 0.488
    iw = (zx1 - zx0) * zoom_scale
    ih = (zy1 - zy0) * zoom_scale
    ix1, iy1 = ix0 + iw, iy0 + ih

    # Solid zoom rectangle on main cloud
    ax.add_patch(mpatches.Rectangle(
        (zx0, zy0), zx1 - zx0, zy1 - zy0,
        facecolor="none", edgecolor=c_frame, linewidth=1.6, zorder=6,
    ))

    # Dashed connector lines between inset and zoom box
    dash_cfg = (0, (5.5, 4.2))
    ax.plot([ix1, zx1], [iy1, zy1], color=c_frame, linewidth=2.2, linestyle=dash_cfg, zorder=5)
    ax.plot([ix0, zx0], [iy0, zy0], color=c_frame, linewidth=2.2, linestyle=dash_cfg, zorder=5)

    # Zoomed inset axes mapped isotropically to [zx0, zx1] x [zy0, zy1]
    ax_in = fig.add_axes([ix0, iy0, iw, ih], facecolor="#FFFFFF")
    ax_in.set_xlim(zx0, zx1)
    ax_in.set_ylim(zy0, zy1)
    ax_in.set_xticks([])
    ax_in.set_yticks([])
    for sp in ax_in.spines.values():
        sp.set_visible(False)

    # Filter points inside zoom window with tiny padding for clean clipping
    pad_x, pad_y = 0.008, 0.008
    m_g = (pts_gray[:, 0] >= zx0 - pad_x) & (pts_gray[:, 0] <= zx1 + pad_x) & (pts_gray[:, 1] >= zy0 - pad_y) & (pts_gray[:, 1] <= zy1 + pad_y)
    m_n = (pts_na[:, 0] >= zx0 - pad_x) & (pts_na[:, 0] <= zx1 + pad_x) & (pts_na[:, 1] >= zy0 - pad_y) & (pts_na[:, 1] <= zy1 + pad_y)
    m_r = (pts_red[:, 0] >= zx0 - pad_x) & (pts_red[:, 0] <= zx1 + pad_x) & (pts_red[:, 1] >= zy0 - pad_y) & (pts_red[:, 1] <= zy1 + pad_y)

    s_scale = zoom_scale ** 2
    ax_in.scatter(pts_gray[m_g, 0], pts_gray[m_g, 1], s=4.8 * s_scale * 1.15, c=[c_main], edgecolors="none", alpha=1.0, zorder=2)
    ax_in.scatter(pts_na[m_n, 0], pts_na[m_n, 1], s=6.8 * s_scale * 1.35, c=[c_na], edgecolors="none", alpha=1.0, zorder=3)
    ax_in.scatter(pts_red[m_r, 0], pts_red[m_r, 1], s=10.5 * s_scale * 0.95, c=[c_target], edgecolors="none", alpha=1.0, zorder=4)

    # Transparent overlay axes above ax_in so inset border & arrows always draw on top
    ax_over = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_over.set_xlim(0.0, 1.0)
    ax_over.set_ylim(0.0, 1.0)
    ax_over.axis("off")

    # Thick dashed border drawn over inset edge in main figure coordinates
    ax_over.add_patch(mpatches.Rectangle(
        (ix0, iy0), iw, ih,
        facecolor="none", edgecolor=c_frame, linewidth=2.4,
        linestyle=(0, (6.0, 3.8)), zorder=8,
    ))

    # Crisp black arrows pointing to the two zoomed red target dots
    def _data_to_fig(px, py):
        fx = ix0 + (px - zx0) / (zx1 - zx0) * iw
        fy = iy0 + (py - zy0) / (zy1 - zy0) * ih
        return fx, fy

    for rx, ry, dx_tail, dy_tail in [
        (0.571, 0.322, 0.072, -0.072),
        (0.653, 0.344, 0.056, -0.056),
    ]:
        tx, ty = _data_to_fig(rx, ry)
        ax_over.annotate(
            "",
            xy=(tx + 0.011, ty - 0.011),
            xytext=(tx + dx_tail, ty + dy_tail),
            arrowprops=dict(
                arrowstyle="-|>,head_length=0.55,head_width=0.35",
                color="#000000",
                lw=2.6,
                shrinkA=0,
                shrinkB=0,
            ),
            zorder=10,
        )

    # Panel label & Chinese domain-desensitized title
    ax.text(0.080, 0.916, "c", fontsize=25, fontweight="bold", color="#000000", va="center", ha="left", zorder=10)
    ax.text(0.500, 0.916, "状态归属", fontsize=17.5, fontweight="normal", color="#111111", va="center", ha="center", zorder=10)

    # Clean bottom-left legend (no frame)
    legend_handles = [
        Line2D([0], [0], marker="o", linestyle="none", markersize=11.0,
               markerfacecolor=c_main, markeredgecolor="none", label="主态群"),
        Line2D([0], [0], marker="o", linestyle="none", markersize=11.0,
               markerfacecolor=c_target, markeredgecolor="none", label="对照样本"),
        Line2D([0], [0], marker="o", linestyle="none", markersize=11.0,
               markerfacecolor=c_na, markeredgecolor="none", label="未标注"),
    ]
    leg = ax.legend(
        handles=legend_handles,
        loc="lower left",
        bbox_to_anchor=(0.055, 0.060),
        frameon=False,
        handletextpad=0.65,
        labelspacing=0.62,
        fontsize=14.0,
    )
    for txt in leg.get_texts():
        txt.set_color("#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
