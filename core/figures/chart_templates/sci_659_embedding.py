# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, Polygon, Wedge
from scipy.interpolate import splprep, splev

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


def _hex_to_rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def _tint(color, frac_white: float = 0.62) -> tuple:
    rgb = np.array(matplotlib.colors.to_rgb(color))
    return tuple(rgb * (1.0 - frac_white) + frac_white)


def _resolve_colors():
    """Return exact reference colors by default, or recolor cleanly when env overrides are set."""
    recolor_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    recolor_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact reference colors extracted from source image
    pie_colors = ["#1C00FF", "#FFA100", "#008300", "#8D0085"]
    region_colors = {
        "A": "#FF0000",
        "B": "#27A6DD",
        "D": "#875E3C",
        "C": "#1A1A1A",
    }
    region_text_colors = {
        "A": "#E60000",
        "B": "#27A6DD",
        "D": "#875E3C",
        "C": "#1A1A1A",
    }
    cloud_colors = {
        "A1": "#8AD9B3",
        "A4": "#E6B5D5",
        "A3": "#F4CAC8",
        "A2": "#E8BCE0",
        "B2": "#C8B8B2",
        "B3": "#C8D8A6",
        "B1": "#E4A8FF",
        "D1": "#9BD4EB",
        "D2": "#9CD4EA",
        "C1": "#FBC59E",
        "C2": "#F49B9B",
        "S11": "#67B04C",
    }

    if recolor_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            pal = (pal * ((8 // max(1, len(pal))) + 1))[:8]
        pie_colors = [pal[0], pal[1], pal[2], pal[3]]
        region_colors = {
            "A": pal[4 % len(pal)],
            "B": pal[5 % len(pal)],
            "D": pal[6 % len(pal)],
            "C": pal[7 % len(pal)],
        }
        region_text_colors = dict(region_colors)
        keys = ["A1", "A4", "A3", "A2", "B2", "B3", "B1", "D1", "D2", "C1", "C2", "S11"]
        for i, k in enumerate(keys):
            cloud_colors[k] = _tint(pal[i % len(pal)], 0.50 if k != "S11" else 0.15)
    elif recolor_cmap:
        cmap = plt.get_cmap(recolor_cmap)
        pie_colors = [matplotlib.colors.to_hex(cmap(v)) for v in (0.12, 0.38, 0.65, 0.90)]
        rvals = (0.08, 0.35, 0.62, 0.88)
        region_colors = {k: matplotlib.colors.to_hex(cmap(v)) for k, v in zip(("A", "B", "D", "C"), rvals)}
        region_text_colors = dict(region_colors)
        keys = ["A1", "A4", "A3", "A2", "B2", "B3", "B1", "D1", "D2", "C1", "C2", "S11"]
        for i, k in enumerate(keys):
            cloud_colors[k] = _tint(cmap(0.08 + 0.84 * i / (len(keys) - 1)), 0.46)

    return pie_colors, region_colors, region_text_colors, cloud_colors


def _smooth_closed(pts_fx_fy, ar: float, n: int = 360):
    arr = np.asarray(pts_fx_fy, dtype=float)
    x = arr[:, 0] * ar
    y = arr[:, 1]
    tck, _ = splprep([x, y], s=0.0, per=True, k=3)
    u = np.linspace(0.0, 1.0, n)
    xs, ys = splev(u, tck)
    return xs, ys


def _sample_cloud(rng, centers_covs_n, ar: float):
    xs, ys = [], []
    for (fx, fy, sx, sy, rot_deg, cnt) in centers_covs_n:
        pts = rng.normal(size=(cnt, 2))
        pts[:, 0] *= sx
        pts[:, 1] *= sy
        th = np.deg2rad(rot_deg)
        c, s = np.cos(th), np.sin(th)
        rx = pts[:, 0] * c - pts[:, 1] * s + fx * ar
        ry = pts[:, 0] * s + pts[:, 1] * c + fy
        xs.append(rx)
        ys.append(ry)
    return np.concatenate(xs), np.concatenate(ys)


def _draw_pie(ax, cx: float, cy: float, r: float, fracs, colors, startangle: float = 0.0, lw: float = 0.85, zorder: int = 10):
    total = float(sum(fracs))
    if total <= 0:
        return
    ang = startangle
    for f, col in zip(fracs, colors):
        if f <= 0.002:
            continue
        sweep = 360.0 * (f / total)
        w = Wedge(
            (cx, cy),
            r,
            ang,
            ang + sweep,
            facecolor=col,
            edgecolor="#111111",
            linewidth=lw,
            zorder=zorder,
        )
        ax.add_patch(w)
        ang += sweep


def build_figure():
    ar = 1029.0 / 780.0  # 1.3192 native reference aspect ratio
    pie_colors, region_colors, region_text_colors, cloud_colors = _resolve_colors()

    fig = plt.figure(figsize=(8.0 * ar, 8.0), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, ar)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("equal")
    ax.axis("off")

    # Tiny invisible corner anchors to lock exact figure aspect ratio under bbox_inches='tight'
    ax.scatter([0.004, ar - 0.004], [0.004, 0.996], s=1, color="#FFFFFF", alpha=0.01, zorder=0)

    rng = np.random.default_rng(20260401)

    # 1. Background UMAP point clouds matching each subcluster's spatial footprint
    cloud_specs = {
        "A1": [
            (0.250, 0.695, 0.072, 0.068, -22, 420),
            (0.285, 0.615, 0.055, 0.048, -10, 260),
            (0.195, 0.725, 0.036, 0.042, 18, 160),
        ],
        "A4": [
            (0.155, 0.595, 0.032, 0.045, 5, 190),
            (0.135, 0.635, 0.024, 0.028, 0, 90),
        ],
        "A3": [
            (0.165, 0.445, 0.050, 0.062, 24, 340),
            (0.112, 0.368, 0.030, 0.032, 28, 150),
            (0.205, 0.515, 0.035, 0.035, 10, 140),
        ],
        "A2": [
            (0.258, 0.418, 0.028, 0.035, 15, 130),
            (0.232, 0.460, 0.028, 0.025, 0, 90),
        ],
        "B2": [
            (0.415, 0.465, 0.052, 0.055, 22, 340),
            (0.375, 0.405, 0.042, 0.040, 18, 220),
        ],
        "B3": [
            (0.382, 0.235, 0.058, 0.038, 12, 280),
            (0.335, 0.245, 0.030, 0.028, -10, 120),
            (0.448, 0.270, 0.040, 0.034, 15, 160),
        ],
        "B1": [
            (0.555, 0.228, 0.066, 0.042, 6, 360),
            (0.495, 0.205, 0.042, 0.030, -8, 150),
            (0.605, 0.270, 0.032, 0.032, 35, 120),
        ],
        "D1": [
            (0.578, 0.515, 0.056, 0.068, -16, 410),
            (0.545, 0.575, 0.034, 0.034, 10, 160),
            (0.625, 0.450, 0.030, 0.032, 18, 140),
        ],
        "D2": [
            (0.506, 0.378, 0.034, 0.048, 10, 220),
            (0.535, 0.345, 0.024, 0.024, 0, 110),
        ],
        "C1": [
            (0.735, 0.550, 0.062, 0.072, -16, 440),
            (0.692, 0.618, 0.042, 0.038, 22, 190),
            (0.785, 0.495, 0.036, 0.044, -20, 180),
        ],
        "C2": [
            (0.688, 0.335, 0.054, 0.060, -24, 380),
            (0.652, 0.285, 0.032, 0.035, 12, 180),
            (0.742, 0.388, 0.034, 0.038, -28, 160),
        ],
    }

    # 2. Four smooth dashed region boundaries (defined first so clouds clip cleanly inside)
    contours = {
        "A": [
            (0.050, 0.322), (0.115, 0.324), (0.205, 0.340), (0.282, 0.380),
            (0.328, 0.460), (0.368, 0.545), (0.398, 0.635), (0.393, 0.722),
            (0.342, 0.790), (0.264, 0.826), (0.184, 0.800), (0.130, 0.732),
            (0.101, 0.640), (0.097, 0.535), (0.088, 0.440), (0.062, 0.365),
        ],
        "B": [
            (0.276, 0.242), (0.312, 0.194), (0.388, 0.158), (0.488, 0.143),
            (0.578, 0.155), (0.636, 0.194), (0.646, 0.242), (0.625, 0.304),
            (0.592, 0.352), (0.548, 0.330), (0.495, 0.288), (0.458, 0.326),
            (0.454, 0.405), (0.482, 0.480), (0.502, 0.545), (0.488, 0.570),
            (0.438, 0.548), (0.376, 0.508), (0.324, 0.452), (0.310, 0.392),
            (0.348, 0.358), (0.338, 0.320), (0.292, 0.282),
        ],
        "D": [
            (0.464, 0.358), (0.480, 0.306), (0.520, 0.298), (0.568, 0.336),
            (0.610, 0.388), (0.638, 0.442), (0.642, 0.510), (0.624, 0.585),
            (0.584, 0.634), (0.532, 0.620), (0.505, 0.562), (0.498, 0.490),
            (0.476, 0.425),
        ],
        "C": [
            (0.596, 0.352), (0.622, 0.258), (0.664, 0.220), (0.722, 0.240),
            (0.774, 0.312), (0.816, 0.415), (0.842, 0.505), (0.824, 0.585),
            (0.785, 0.656), (0.734, 0.692), (0.680, 0.672), (0.640, 0.624),
            (0.634, 0.560), (0.652, 0.485), (0.648, 0.424), (0.606, 0.382),
        ],
    }

    contour_xy = {}
    clip_polys = {}
    for rkey, pts in contours.items():
        xs, ys = _smooth_closed(pts, ar, n=420)
        contour_xy[rkey] = (xs, ys)
        poly = Polygon(np.column_stack([xs, ys]), closed=True, transform=ax.transData, visible=False)
        ax.add_patch(poly)
        clip_polys[rkey] = poly

    # Clip scatter points strictly inside each region's smooth dashed contour
    for k, spec in cloud_specs.items():
        px, py = _sample_cloud(rng, spec, ar)
        sc = ax.scatter(
            px,
            py,
            s=12,
            c=cloud_colors[k],
            alpha=0.40,
            edgecolors="none",
            rasterized=False,
            zorder=2,
        )
        sc.set_clip_path(clip_polys[k[0]])

    # Extra sparse bridge dots between B2/B3/B1 for authentic UMAP continuity
    bx, by = _sample_cloud(rng, [(0.455, 0.345, 0.032, 0.035, 15, 95), (0.435, 0.305, 0.030, 0.026, -15, 80)], ar)
    sc_bridge = ax.scatter(bx, by, s=11, c=cloud_colors["B2"], alpha=0.30, edgecolors="none", zorder=2)
    sc_bridge.set_clip_path(clip_polys["B"])

    for rkey, (xs, ys) in contour_xy.items():
        ax.plot(
            xs,
            ys,
            color=region_colors[rkey],
            linewidth=1.55,
            linestyle=(0, (2.4, 2.0)),
            solid_capstyle="round",
            dash_capstyle="round",
            zorder=5,
        )

    # 3. Subcluster pie charts (exact positions, radii, and proportions from reference)
    # Slice order CCW from 0 deg (3 o'clock): [基准态(B), 阶段 I(O), 阶段 II(G), 阶段 III(P)]
    pies = [
        # (label, fx, fy, radius, [B, O, G, P], startangle, label_fx, label_fy, label_ha, label_va)
        ("A1", 0.259, 0.675, 0.0631, [0.200, 0.170, 0.358, 0.272], 0.0, 0.285, 0.594, "center", "top"),
        ("A4", 0.138, 0.596, 0.0157, [0.000, 0.084, 0.328, 0.589], -18.0, 0.145, 0.566, "center", "top"),
        ("A3", 0.158, 0.433, 0.0324, [0.032, 0.180, 0.421, 0.366], -8.0, 0.146, 0.386, "center", "top"),
        ("A2", 0.263, 0.400, 0.0068, [0.000, 0.686, 0.255, 0.059], 0.0, 0.252, 0.415, "center", "bottom"),
        ("B2", 0.402, 0.419, 0.0427, [0.032, 0.447, 0.383, 0.138], -8.0, 0.398, 0.474, "center", "bottom"),
        ("B3", 0.395, 0.208, 0.0216, [0.173, 0.418, 0.177, 0.232], 0.0, 0.366, 0.234, "right", "bottom"),
        ("B1", 0.555, 0.234, 0.0463, [0.334, 0.262, 0.114, 0.290], 0.0, 0.555, 0.177, "center", "top"),
        ("D1", 0.578, 0.513, 0.0680, [0.414, 0.196, 0.172, 0.218], 0.0, 0.555, 0.594, "center", "bottom"),
        ("D2", 0.502, 0.372, 0.0198, [0.160, 0.136, 0.197, 0.507], 0.0, 0.502, 0.403, "center", "bottom"),
        ("C1", 0.726, 0.542, 0.0659, [0.515, 0.220, 0.100, 0.165], 0.0, 0.704, 0.620, "center", "bottom"),
        ("C2", 0.682, 0.321, 0.0536, [0.571, 0.260, 0.100, 0.070], 0.0, 0.682, 0.388, "center", "bottom"),
    ]

    for label, fx, fy, r, fracs, st_ang, lfx, lfy, ha, va in pies:
        _draw_pie(ax, fx * ar, fy, r, fracs, pie_colors, startangle=st_ang, lw=0.85, zorder=10)
        ax.text(
            lfx * ar,
            lfy,
            label,
            fontsize=11.0,
            color="#111111",
            ha=ha,
            va=va,
            zorder=15,
        )

    # Small isolated cluster S11 (ast11)
    s11_x, s11_y = 0.312 * ar, 0.326
    ax.add_patch(Circle((s11_x, s11_y), 0.0038, facecolor=cloud_colors["S11"], edgecolor="#111111", linewidth=0.95, zorder=10))
    ax.text(0.300 * ar, 0.326, "S11", fontsize=11.0, color="#111111", ha="right", va="center", zorder=15)

    # 4. Panel letter & UMAP coordinate arrows (top-left)
    ax.text(0.044 * ar, 0.935, "i", fontsize=18.5, fontweight="bold", color="#000000", ha="center", va="center", zorder=20)

    corner_x, corner_y = 0.083 * ar, 0.793
    ax.annotate(
        "",
        xy=(0.158 * ar, corner_y),
        xytext=(corner_x, corner_y),
        arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.45", color="#111111", lw=1.3),
        zorder=15,
    )
    ax.annotate(
        "",
        xy=(corner_x, 0.692),
        xytext=(corner_x, corner_y),
        arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.45", color="#111111", lw=1.3),
        zorder=15,
    )
    ax.text(0.120 * ar, corner_y + 0.011, "UMAP 2", fontsize=11.8, color="#111111", ha="center", va="bottom", zorder=15)
    ax.text(corner_x - 0.012, 0.742, "UMAP 1", fontsize=11.8, color="#111111", ha="right", va="center", rotation=90, zorder=15)

    # 5. Top title & fanning arrows to regional subtype labels
    ax.text(0.678 * ar, 0.902, "分区特征簇群类型", fontsize=12.5, color="#111111", ha="center", va="center", zorder=20)

    # Region labels & connector lines to their respective dashed contours
    region_labels = [
        ("A", "外周域", 0.380, 0.838, 0.328, 0.794),
        ("B", "内核域\nB区", 0.448, 0.712, 0.436, 0.550),
        ("D", "内核域\nD区", 0.656, 0.758, 0.592, 0.632),
        ("C", "内核域\nC区", 0.836, 0.768, 0.760, 0.680),
    ]
    for rkey, text, tfx, tfy, cfx, cfy in region_labels:
        ax.text(
            tfx * ar,
            tfy,
            text,
            fontsize=12.2,
            color=region_text_colors[rkey],
            ha="center",
            va="center",
            linespacing=1.18,
            zorder=20,
        )
        # Straight thin colored connector line from label to dashed boundary
        if rkey == "A":
            sx, sy = tfx - 0.015, tfy - 0.016
        elif rkey == "B":
            sx, sy = tfx - 0.002, tfy - 0.048
        elif rkey == "D":
            sx, sy = tfx - 0.018, tfy - 0.048
        else:
            sx, sy = tfx - 0.032, tfy - 0.044
        ax.plot(
            [sx * ar, cfx * ar],
            [sy, cfy],
            color=region_colors[rkey],
            linewidth=1.55,
            solid_capstyle="round",
            zorder=12,
        )

    # Black fanning arrows from top heading to each region label
    arrow_origin = (0.678 * ar, 0.880)
    arrow_targets = [
        (0.430 * ar, 0.832),
        (0.494 * ar, 0.742),
        (0.648 * ar, 0.806),
        (0.800 * ar, 0.808),
    ]
    for tgt in arrow_targets:
        arr = FancyArrowPatch(
            arrow_origin,
            tgt,
            arrowstyle="-|>,head_length=5.5,head_width=3.2",
            color="#111111",
            linewidth=1.3,
            zorder=18,
        )
        ax.add_patch(arr)

    # 6. Right-side annotation pointing to pie charts C1 and C2
    ax.text(
        0.916 * ar,
        0.566,
        "节点状态\n组成比例",
        fontsize=12.0,
        color="#111111",
        ha="center",
        va="center",
        linespacing=1.22,
        zorder=20,
    )
    for tgt in [(0.806 * ar, 0.548), (0.728 * ar, 0.354)]:
        arr = FancyArrowPatch(
            (0.870 * ar, 0.556),
            tgt,
            arrowstyle="-|>,head_length=5.5,head_width=3.2",
            color="#111111",
            linewidth=1.3,
            zorder=18,
        )
        ax.add_patch(arr)

    # 7. Bottom horizontal legend with large colored dots and vertical bar separators
    legend_items = [
        (0.214, "基准态", pie_colors[0]),
        (0.372, "阶段 I", pie_colors[1]),
        (0.499, "阶段 II", pie_colors[2]),
        (0.625, "阶段 III", pie_colors[3]),
    ]
    leg_y = 0.086
    leg_r = 0.0233
    for fx, label, col in legend_items:
        ax.add_patch(Circle((fx * ar, leg_y), leg_r, facecolor=col, edgecolor="none", zorder=15))
        ax.text((fx + 0.028) * ar, leg_y, label, fontsize=12.2, color="#111111", ha="left", va="center", zorder=15)

    for sep_fx in (0.336, 0.464, 0.590):
        ax.plot([sep_fx * ar, sep_fx * ar], [0.056, 0.116], color="#111111", linewidth=1.25, zorder=15)

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
