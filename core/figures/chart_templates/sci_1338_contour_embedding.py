# -*- coding: utf-8 -*-
"""1:1 publication-grade matplotlib replication of d08880 (Cell-style UMAP cluster map).

Chinese-localized & domain-desensitized standalone pure-code script.
Dependencies: standard library + numpy + scipy + matplotlib only.
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.path import Path as MplPath
from scipy.interpolate import splprep, splev

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend_hex(hex_a: str, hex_b: str, t: float) -> str:
    ra, ga, ba = mcolors.to_rgb(hex_a)
    rb, gb, bb = mcolors.to_rgb(hex_b)
    r = ra + (rb - ra) * t
    g = ga + (gb - ga) * t
    b = ba + (bb - ba) * t
    return mcolors.to_hex((np.clip(r, 0, 1), np.clip(g, 0, 1), np.clip(b, 0, 1)))


def _resolve_colors():
    """Return dict mapping cluster key -> (dot_hex, contour_hex, label_hex)."""
    default_colors = {
        "c1": ("#ED1E24", "#E61E25", "#E21B22"),  # red (top-left)
        "c2": ("#EF4B4C", "#EA3B3D", "#E62E31"),  # coral red (upper-mid-left)
        "r1": ("#F7ADAE", "#F3987F", "#F29076"),  # peach-pink (top-mid)
        "r2": ("#A785BD", "#6E5FA8", "#6B5CA6"),  # soft violet / slate purple (top-right)
        "m1": ("#46BA63", "#38AE64", "#44B56C"),  # green (mid-right)
        "k1": ("#33489E", "#1378C0", "#1378C0"),  # indigo / cobalt (mid-lower-left)
        "c3": ("#6A51A2", "#6A3E99", "#6F64B0"),  # purple (bottom-mid-left)
        "d0": ("#F5A44E", "#F59322", "#F59322"),  # warm orange (center-lower)
        "m2": ("#619CD4", "#1278C0", "#1278C0"),  # sky blue / cobalt (lower-right)
    }

    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if not has_pal and not cmap_name:
        return default_colors

    order = ["c1", "d0", "m1", "m2", "r1", "c3", "k1", "c2", "r2"]
    if has_pal:
        pal = list(get_palette("auto"))
        if not pal:
            return default_colors
        resolved = {}
        n_pal = len(pal)
        for i, k in enumerate(order):
            base = pal[i % n_pal]
            if i >= n_pal:
                base = _blend_hex(base, "#FFFFFF" if i % 2 == 0 else "#222222", 0.25)
            contour = _blend_hex(base, "#1A1A1A", 0.14) if k in ("r1", "r2") else base
            dot = _blend_hex(base, "#FFFFFF", 0.22) if k in ("r1", "r2") else base
            resolved[k] = (dot, contour, contour)
        return resolved

    cmap = plt.get_cmap(cmap_name)
    resolved = {}
    for i, k in enumerate(order):
        c = mcolors.to_hex(cmap(0.08 + 0.84 * i / (len(order) - 1)))
        dot = _blend_hex(c, "#FFFFFF", 0.20) if k in ("r1", "r2") else c
        contour = _blend_hex(c, "#1A1A1A", 0.15) if k in ("r1", "r2") else c
        resolved[k] = (dot, contour, contour)
    return resolved


def _smooth_closed_curve(ctrl_pts: np.ndarray, n_samples: int = 240, smooth: float = 0.0):
    pts = np.asarray(ctrl_pts, dtype=float)
    x, y = pts[:, 0], pts[:, 1]
    tck, _ = splprep([x, y], s=smooth, per=True, k=3)
    u = np.linspace(0, 1, n_samples, endpoint=False)
    xs, ys = splev(u, tck)
    xs = np.append(xs, xs[0])
    ys = np.append(ys, ys[0])
    return xs, ys


def _sample_inside_lobes(rng: np.random.Generator, lobes, mask_curve=None, quantize=0.0):
    """Sample dense, organic UMAP points from a list of (cx, cy, sx, sy, theta_deg, n)."""
    xs_all, ys_all = [], []
    for cx, cy, sx, sy, theta_deg, n in lobes:
        th = np.deg2rad(theta_deg)
        ct, st = np.cos(th), np.sin(th)
        u = rng.normal(0.0, 1.0, size=n)
        v = rng.normal(0.0, 1.0, size=n)
        # Mild flattening for realistic dense-core / crisp-edge UMAP manifold feel
        r = np.hypot(u, v)
        scale = np.where(r > 1.75, 1.75 + (r - 1.75) * 0.35, r) / np.maximum(r, 1e-6)
        u *= scale
        v *= scale
        x = cx + (u * sx) * ct - (v * sy) * st
        y = cy + (u * sx) * st + (v * sy) * ct
        xs_all.append(x)
        ys_all.append(y)
    xs = np.concatenate(xs_all)
    ys = np.concatenate(ys_all)

    if mask_curve is not None:
        mx, my = mask_curve
        poly = MplPath(np.column_stack([mx, my]))
        inside = poly.contains_points(np.column_stack([xs, ys]))
        xs, ys = xs[inside], ys[inside]

    if quantize > 0:
        xs = np.round(xs / quantize) * quantize
        ys = np.round(ys / quantize) * quantize
    return xs, ys


def _sample_band_points(rng: np.random.Generator, p0, p1, n, spread=0.008):
    t = rng.uniform(0.0, 1.0, size=n)
    x = p0[0] + (p1[0] - p0[0]) * t + rng.normal(0.0, spread, size=n)
    y = p0[1] + (p1[1] - p0[1]) * t + rng.normal(0.0, spread, size=n)
    return x, y


def build_figure(out_png: Path) -> None:
    rng = np.random.default_rng(20260401)
    colors = _resolve_colors()

    # Reference image is 847 x 896 (AR = 0.945).
    fig = plt.figure(figsize=(7.0, 7.405), facecolor="#FFFFFF")
    ax = fig.add_axes([0.192, 0.107, 0.754, 0.705], facecolor="#FFFFFF")

    # Coordinate box [0, 1] x [0, 1] directly maps to reference normalized frame
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)

    # Spines & ticks matching reference exact geometry
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(1.55)

    x_major = [0.049, 0.363, 0.677]
    x_minor = [0.128, 0.206, 0.284, 0.441, 0.520, 0.599, 0.755, 0.834, 0.913]
    y_major = [0.058, 0.318, 0.578, 0.838]
    y_minor = [0.126, 0.190, 0.254, 0.382, 0.450, 0.514, 0.642, 0.710, 0.775, 0.903]

    ax.set_xticks(x_major)
    ax.set_xticks(x_minor, minor=True)
    ax.set_yticks(y_major)
    ax.set_yticks(y_minor, minor=True)
    ax.set_xticklabels([])
    ax.set_yticklabels([])
    ax.tick_params(axis="both", which="major", direction="out", length=8.2, width=1.45, colors="#111111", top=False, right=False)
    ax.tick_params(axis="both", which="minor", direction="out", length=4.2, width=1.25, colors="#111111", top=False, right=False)

    # ------------------------------------------------------------------
    # Organic closed contour control points traced from reference image
    # ------------------------------------------------------------------
    contours_ctrl = {
        "c1": [
            (0.042, 0.582), (0.068, 0.668), (0.148, 0.712), (0.240, 0.688),
            (0.292, 0.616), (0.298, 0.528), (0.242, 0.462), (0.148, 0.452),
            (0.072, 0.495),
        ],
        "c2": [
            (0.322, 0.778), (0.382, 0.808), (0.465, 0.774), (0.535, 0.702),
            (0.542, 0.648), (0.482, 0.622), (0.402, 0.648), (0.332, 0.708),
        ],
        "r1": [
            (0.498, 0.835), (0.538, 0.892), (0.602, 0.888), (0.638, 0.822),
            (0.635, 0.738), (0.592, 0.695), (0.535, 0.708), (0.502, 0.772),
        ],
        "r2": [
            (0.596, 0.754), (0.645, 0.785), (0.718, 0.785), (0.758, 0.754),
            (0.745, 0.716), (0.682, 0.706), (0.618, 0.718),
        ],
        "m1": [
            (0.422, 0.595), (0.498, 0.642), (0.558, 0.678), (0.625, 0.672),
            (0.715, 0.632), (0.792, 0.608), (0.848, 0.565), (0.862, 0.512),
            (0.818, 0.482), (0.715, 0.478), (0.595, 0.484), (0.478, 0.508),
            (0.418, 0.548),
        ],
        "k1": [
            (0.246, 0.365), (0.282, 0.436), (0.342, 0.468), (0.388, 0.438),
            (0.390, 0.368), (0.340, 0.312), (0.275, 0.308), (0.244, 0.334),
        ],
        "c3": [
            (0.268, 0.252), (0.332, 0.318), (0.415, 0.310), (0.498, 0.245),
            (0.578, 0.162), (0.585, 0.092), (0.512, 0.072), (0.398, 0.108),
            (0.302, 0.168),
        ],
        "d0": [
            (0.412, 0.502), (0.438, 0.558), (0.498, 0.522), (0.578, 0.490),
            (0.628, 0.456), (0.596, 0.408), (0.538, 0.372), (0.548, 0.308),
            (0.596, 0.250), (0.584, 0.198), (0.518, 0.208), (0.462, 0.278),
            (0.426, 0.362), (0.404, 0.435),
        ],
        "m2": [
            (0.538, 0.376), (0.596, 0.436), (0.675, 0.454), (0.742, 0.422),
            (0.764, 0.362), (0.722, 0.298), (0.642, 0.276), (0.572, 0.298),
            (0.532, 0.338),
        ],
    }

    contours = {k: _smooth_closed_curve(v, n_samples=260, smooth=0.0) for k, v in contours_ctrl.items()}

    # ------------------------------------------------------------------
    # Dense organic UMAP scatter point clouds (matched to reference lobes)
    # ------------------------------------------------------------------
    cluster_lobes = {
        "c1": [
            (0.145, 0.598, 0.044, 0.042, 10, 3200),
            (0.186, 0.625, 0.032, 0.030, -15, 1900),
            (0.118, 0.558, 0.030, 0.032, 20, 1500),
            (0.165, 0.542, 0.032, 0.025, 0, 1300),
            (0.198, 0.585, 0.020, 0.028, 5, 700),
            (0.142, 0.638, 0.025, 0.018, 0, 650),
            (0.105, 0.595, 0.016, 0.022, 0, 450),
        ],
        "c2": [
            (0.415, 0.728, 0.042, 0.028, -28, 2200),
            (0.455, 0.688, 0.036, 0.025, -35, 1700),
            (0.368, 0.752, 0.026, 0.018, -12, 950),
            (0.495, 0.662, 0.024, 0.016, -20, 650),
        ],
        "r1": [
            (0.562, 0.808, 0.034, 0.038, 12, 1900),
            (0.588, 0.838, 0.024, 0.024, -10, 1000),
            (0.542, 0.780, 0.024, 0.022, 0, 750),
            (0.592, 0.750, 0.020, 0.022, -15, 520),
        ],
        "r2": [
            (0.678, 0.744, 0.038, 0.018, -6, 1100),
            (0.642, 0.738, 0.020, 0.015, 8, 420),
            (0.715, 0.748, 0.020, 0.013, -5, 360),
        ],
        "m1": [
            (0.668, 0.558, 0.078, 0.036, -8, 2800),
            (0.578, 0.572, 0.058, 0.036, 12, 1900),
            (0.586, 0.632, 0.028, 0.018, 22, 720),
            (0.775, 0.540, 0.046, 0.028, -18, 1650),
            (0.818, 0.518, 0.022, 0.016, -15, 580),
            (0.505, 0.552, 0.038, 0.022, 15, 760),
            (0.662, 0.518, 0.052, 0.020, -4, 880),
            (0.458, 0.562, 0.020, 0.014, 10, 260),
        ],
        "k1": [
            (0.312, 0.375, 0.028, 0.032, -25, 1150),
            (0.335, 0.422, 0.022, 0.022, 20, 620),
            (0.282, 0.342, 0.018, 0.018, 10, 420),
            (0.352, 0.358, 0.016, 0.016, 0, 220),
        ],
        "c3": [
            (0.388, 0.195, 0.058, 0.032, -18, 2200),
            (0.322, 0.228, 0.034, 0.028, 18, 1150),
            (0.478, 0.145, 0.048, 0.028, -28, 1600),
            (0.548, 0.118, 0.026, 0.018, -12, 650),
            (0.398, 0.268, 0.030, 0.018, 12, 480),
        ],
        "d0": [
            (0.482, 0.415, 0.040, 0.030, 12, 1350),
            (0.528, 0.448, 0.038, 0.022, 18, 920),
            (0.492, 0.348, 0.032, 0.038, -8, 1150),
            (0.528, 0.285, 0.034, 0.034, -22, 1200),
            (0.562, 0.238, 0.022, 0.020, -25, 520),
            (0.445, 0.492, 0.022, 0.028, 10, 320),
        ],
        "m2": [
            (0.662, 0.354, 0.050, 0.034, -8, 2200),
            (0.616, 0.376, 0.034, 0.022, 15, 900),
            (0.708, 0.348, 0.026, 0.020, -10, 720),
            (0.638, 0.314, 0.034, 0.018, 8, 680),
        ],
    }

    # Sparse organic edge scatter & inter-cluster bridges for authentic Cell UMAP look
    extras = {
        "c1": [
            _sample_band_points(rng, (0.21, 0.59), (0.31, 0.595), 75, spread=0.018),
            _sample_band_points(rng, (0.14, 0.48), (0.21, 0.465), 40, spread=0.014),
        ],
        "c2": [
            _sample_band_points(rng, (0.38, 0.64), (0.40, 0.56), 65, spread=0.014),
            _sample_band_points(rng, (0.41, 0.61), (0.49, 0.61), 45, spread=0.015),
        ],
        "r1": [
            _sample_band_points(rng, (0.55, 0.72), (0.48, 0.60), 65, spread=0.018),
            _sample_band_points(rng, (0.61, 0.74), (0.64, 0.72), 45, spread=0.012),
        ],
        "r2": [
            _sample_band_points(rng, (0.61, 0.73), (0.58, 0.67), 30, spread=0.014),
        ],
        "m1": [
            _sample_band_points(rng, (0.44, 0.56), (0.39, 0.56), 35, spread=0.012),
            (rng.uniform(0.49, 0.82, 95), rng.uniform(0.49, 0.63, 95)),
        ],
        "k1": [
            _sample_band_points(rng, (0.33, 0.46), (0.38, 0.52), 40, spread=0.014),
            _sample_band_points(rng, (0.32, 0.31), (0.37, 0.28), 35, spread=0.016),
        ],
        "c3": [
            _sample_band_points(rng, (0.39, 0.28), (0.44, 0.32), 45, spread=0.018),
            _sample_band_points(rng, (0.49, 0.19), (0.54, 0.23), 30, spread=0.015),
        ],
        "d0": [
            _sample_band_points(rng, (0.46, 0.47), (0.58, 0.48), 55, spread=0.014),
            _sample_band_points(rng, (0.54, 0.36), (0.62, 0.35), 40, spread=0.014),
        ],
        "m2": [
            _sample_band_points(rng, (0.56, 0.36), (0.62, 0.36), 45, spread=0.014),
        ],
    }

    # Draw dense clusters in bottom-to-top z-order matching reference occlusion
    draw_order = ["c1", "c3", "k1", "m2", "d0", "m1", "r1", "c2", "r2"]
    for idx, k in enumerate(draw_order):
        dot_col = colors[k][0]
        xs, ys = _sample_inside_lobes(rng, cluster_lobes[k], mask_curve=contours[k], quantize=0.0028)
        ax.scatter(xs, ys, s=2.4, c=dot_col, marker="s", linewidths=0, edgecolors="none", alpha=0.96, zorder=2 + idx * 0.1, rasterized=True)
        for ex, ey in extras[k]:
            ax.scatter(ex, ey, s=2.2, c=dot_col, marker="s", linewidths=0, edgecolors="none", alpha=0.90, zorder=2.5 + idx * 0.1, rasterized=True)

    # Sparse cross-cluster mixed pixels matching original center-mix & m1 speckle
    mix_pairs = [
        ("c1", (0.52, 0.80), (0.50, 0.62), 28),
        ("d0", (0.58, 0.72), (0.30, 0.42), 22),
        ("k1", (0.44, 0.56), (0.51, 0.58), 18),
        ("c2", (0.41, 0.51), (0.52, 0.59), 26),
        ("r2", (0.42, 0.54), (0.53, 0.60), 20),
        ("r1", (0.41, 0.50), (0.55, 0.61), 24),
        ("m2", (0.48, 0.58), (0.32, 0.40), 20),
    ]
    for k, xlim, ylim, count in mix_pairs:
        mx = rng.uniform(xlim[0], xlim[1], size=count)
        my = rng.uniform(ylim[0], ylim[1], size=count)
        ax.scatter(mx, my, s=2.6, c=colors[k][0], marker="s", linewidths=0, edgecolors="none", alpha=0.92, zorder=4.2, rasterized=True)

    # ------------------------------------------------------------------
    # Smooth dashed contours wrapping every cluster
    # ------------------------------------------------------------------
    for k in ["c1", "c2", "r1", "r2", "m1", "k1", "c3", "d0", "m2"]:
        cx, cy = contours[k]
        ax.plot(
            cx,
            cy,
            color=colors[k][1],
            linewidth=1.55,
            linestyle=(0, (2.7, 2.0)),
            solid_capstyle="round",
            dash_capstyle="round",
            zorder=8,
        )

    # ------------------------------------------------------------------
    # Desensitized Chinese labels positioned cleanly without overlap
    # ------------------------------------------------------------------
    labels = [
        ("c1", 0.042, 0.742, "簇群 C1", 19.5, "bold", "left", "bottom"),
        ("c2", 0.236, 0.828, "簇群 C2", 19.5, "bold", "left", "bottom"),
        ("r1", 0.592, 0.908, "稳态域 R1$^{+}$", 14.8, "semibold", "center", "bottom"),
        ("r2", 0.828, 0.808, "稳态域 R2$^{+}$", 14.2, "semibold", "center", "bottom"),
        ("m1", 0.862, 0.652, "核心簇 M1$^{+}$\n信号单元", 13.8, "semibold", "center", "bottom"),
        ("k1", 0.122, 0.340, "响应簇 K1", 13.6, "semibold", "center", "center"),
        ("c3", 0.155, 0.205, "簇群 C3", 16.5, "semibold", "center", "center"),
        ("d0", 0.736, 0.140, "双基态 D0\n协同单元", 14.2, "semibold", "center", "center"),
        ("m2", 0.880, 0.365, "核心簇 M2\n信号单元", 13.8, "semibold", "center", "center"),
    ]
    for k, lx, ly, text, fs, fw, ha, va in labels:
        ax.text(
            lx,
            ly,
            text,
            color=colors[k][2],
            fontsize=fs,
            fontweight=fw,
            ha=ha,
            va=va,
            linespacing=1.18,
            zorder=10,
            clip_on=False,
        )

    # Panel letter, title, and corner-aligned axis labels matching reference
    fig.text(
        0.048,
        0.912,
        "A",
        fontsize=28,
        fontweight="bold",
        color="#111111",
        ha="left",
        va="top",
    )
    ax.text(
        0.50,
        1.032,
        "系统特征簇群分布",
        fontsize=22,
        fontweight="medium",
        color="#111111",
        ha="center",
        va="bottom",
        transform=ax.transAxes,
        clip_on=False,
    )
    ax.text(
        0.005,
        -0.062,
        "UMAP1",
        fontsize=17,
        fontweight="normal",
        color="#111111",
        ha="left",
        va="top",
        transform=ax.transAxes,
        clip_on=False,
    )
    ax.text(
        -0.068,
        0.005,
        "UMAP2",
        fontsize=17,
        fontweight="normal",
        color="#111111",
        ha="right",
        va="bottom",
        rotation=90,
        transform=ax.transAxes,
        clip_on=False,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d08880.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
