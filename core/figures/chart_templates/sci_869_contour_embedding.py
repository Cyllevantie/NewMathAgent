# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrow
from scipy.ndimage import gaussian_filter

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


def _sample_rotated_gauss(rng, n, cx, cy, sx, sy, angle_deg=0.0):
    pts = rng.normal(size=(n, 2))
    pts[:, 0] *= sx
    pts[:, 1] *= sy
    if angle_deg != 0.0:
        th = np.deg2rad(angle_deg)
        c, s = np.cos(th), np.sin(th)
        rx = c * pts[:, 0] - s * pts[:, 1]
        ry = s * pts[:, 0] + c * pts[:, 1]
        pts[:, 0], pts[:, 1] = rx, ry
    pts[:, 0] += cx
    pts[:, 1] += cy
    return pts


def _sample_curved_ribbon(rng, n, ctrl_pts, width_start, width_end, seed_jitter=0.0):
    """Sample points smoothly along a polyline/bezier curve defined by control points."""
    ctrl = np.asarray(ctrl_pts, dtype=float)
    segs = np.diff(ctrl, axis=0)
    lens = np.linalg.norm(segs, axis=1)
    cum = np.concatenate([[0.0], np.cumsum(lens)])
    total = cum[-1]
    t = rng.uniform(0.0, 1.0, size=n)
    # Slight power bias so ends don't look abruptly cut
    s = t * total
    idx = np.clip(np.searchsorted(cum, s, side="right") - 1, 0, len(lens) - 1)
    local_t = (s - cum[idx]) / np.maximum(lens[idx], 1e-8)
    base = ctrl[idx] + local_t[:, None] * segs[idx]
    tang = segs[idx] / np.maximum(lens[idx][:, None], 1e-8)
    norm = np.column_stack([-tang[:, 1], tang[:, 0]])
    w = width_start + (width_end - width_start) * t
    perp = rng.normal(0.0, 1.0, size=n) * w
    along = rng.normal(0.0, 1.0, size=n) * (w * 0.45 + seed_jitter)
    return base + norm * perp[:, None] + tang * along[:, None]


def _color_variants(hex_color, rng, n, dark_shift=0.14, light_shift=0.14):
    """Create natural per-point shading variations around a base RGB color."""
    rgb = np.array(mcolors.to_rgb(hex_color), dtype=float)
    v = rng.normal(0.0, 0.55, size=(n, 1))
    v = np.clip(v, -1.0, 1.0)
    out = np.empty((n, 3), dtype=float)
    neg = v < 0
    pos = ~neg
    out[neg[:, 0]] = rgb * (1.0 + v[neg[:, 0]] * dark_shift * 1.4)
    out[pos[:, 0]] = rgb + (1.0 - rgb) * (v[pos[:, 0]] * light_shift * 1.2)
    return np.clip(out, 0.0, 1.0)


def _resolve_colors(base_colors):
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    keys = list(base_colors.keys())

    if env_pal or env_custom:
        pal = get_palette("auto")
        if pal:
            if len(pal) >= len(keys):
                return {k: pal[i] for i, k in enumerate(keys)}
            # Interpolate smoothly across palette so every cluster stays distinct
            cmap = mcolors.LinearSegmentedColormap.from_list("nma_dyn", pal, N=256)
            return {k: mcolors.to_hex(cmap(i / max(1, len(keys) - 1))) for i, k in enumerate(keys)}
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        return {k: mcolors.to_hex(cmap(0.06 + 0.88 * (i / max(1, len(keys) - 1)))) for i, k in enumerate(keys)}
    return dict(base_colors)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Exact reference aspect ratio: 770 x 868 (AR = 0.8871)
    fig_w, fig_h = 7.70, 8.68
    x_max, y_max = 100.0, 100.0 * (fig_h / fig_w)  # 112.727

    rng = np.random.default_rng(42)

    # Faithful vibrant reference palette sampled from lib1_00782_p02_s03.png
    base_colors = {
        "main": "#9F6A74",       # rich dusty mauve-rose (left giant island)
        "main_dark": "#87535D",  # deeper dusty rose mottling
        "main_pale": "#C49BA2",  # soft dusty rose rim mist
        "nk": "#176B2A",         # deep forest green
        "tcyto": "#3DC174",      # vibrant emerald mint
        "bcell": "#2495C6",      # rich ocean cyan-blue
        "th": "#71C457",         # spring lime-green
        "treg": "#BEDB4A",       # bright chartreuse-yellow-green
        "plasma": "#4ACBE2",     # clear sky aqua
        "m2": "#B783D4",         # soft orchid lavender
        "m1": "#A166C2",         # richer violet-purple
        "mono": "#79526D",       # deep muted plum-taupe
        "dc": "#445A88",         # slate denim blue
        "caf": "#F8C80E",        # vivid golden yellow
        "smc": "#F6B014",        # rich amber gold
        "ec": "#F07E1E",         # vibrant tangerine orange
        "neutro": "#07CEEC",     # electric turquoise cyan
    }
    colors = _resolve_colors(base_colors)
    is_recolored = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        or os.environ.get("NMA_FIG_CMAP", "").strip()
    )

    # --- Build organic cluster point clouds (data coords: x in [0,100], y in [0,112.73]) ---
    # Each entry: (key, points, alpha, size, dark_shift, light_shift, include_in_hull)
    layers = []

    # 1. Left giant island ("主体簇") - lush velvety multi-lobe body + curved upper-left ear + upper-right arm
    main_body = np.vstack([
        _sample_rotated_gauss(rng, 22000, 31.2, 47.8, 7.6, 10.0, angle_deg=-16),
        _sample_rotated_gauss(rng, 11500, 24.8, 44.5, 4.8, 7.2, angle_deg=14),
        _sample_rotated_gauss(rng, 10500, 38.2, 44.5, 5.6, 6.8, angle_deg=24),
        _sample_rotated_gauss(rng, 9000, 30.8, 36.8, 5.5, 4.8, angle_deg=-10),
        _sample_rotated_gauss(rng, 6000, 44.5, 48.0, 3.8, 4.8, angle_deg=30),
        _sample_rotated_gauss(rng, 5200, 30.5, 57.5, 5.6, 4.4, angle_deg=-26),
    ])
    # Curved left ear / horn wrapping up to (27, 82) with crisp inner notch
    main_ear = _sample_curved_ribbon(
        rng, 11000,
        [(26.2, 57.0), (22.6, 66.8), (24.4, 76.2), (29.2, 81.8), (33.0, 81.2)],
        width_start=4.1, width_end=2.2,
    )
    # Upper-right bridge/arm pointing toward B cell
    main_arm = _sample_curved_ribbon(
        rng, 8200,
        [(36.2, 65.5), (41.2, 69.8), (47.2, 73.6), (51.5, 75.0)],
        width_start=3.1, width_end=1.8,
    )
    # Richer interior cores for authentic velvety Cell-level mottling
    main_cores = np.vstack([
        _sample_rotated_gauss(rng, 6200, 24.6, 46.8, 3.6, 5.6, angle_deg=8),
        _sample_rotated_gauss(rng, 5600, 34.5, 53.0, 3.8, 4.0, angle_deg=-22),
        _sample_rotated_gauss(rng, 4600, 39.2, 41.2, 3.8, 3.6, angle_deg=18),
        _sample_rotated_gauss(rng, 3200, 28.0, 78.2, 2.8, 2.4, angle_deg=20),
        _sample_rotated_gauss(rng, 2400, 47.6, 73.4, 2.4, 1.6, angle_deg=22),
    ])
    # Sparse outer rose mist + detached lower-right faint island
    main_mist = np.vstack([
        _sample_rotated_gauss(rng, 2600, 35.0, 57.5, 10.2, 13.0, angle_deg=-15),
        _sample_rotated_gauss(rng, 1600, 46.5, 67.0, 6.2, 8.0, angle_deg=25),
        _sample_rotated_gauss(rng, 1100, 46.0, 29.8, 2.9, 1.5, angle_deg=-10),
        _sample_rotated_gauss(rng, 520, 19.5, 48.0, 2.2, 5.2, angle_deg=10),
    ])
    layers.append(("main", np.vstack([main_body, main_ear, main_arm]), 0.44, 2.85, 0.16, 0.12, True))
    layers.append(("main_dark", main_cores, 0.36, 2.55, 0.22, 0.06, True))
    layers.append(("main_pale", main_mist, 0.20, 1.45, 0.06, 0.18, False))

    # 2. Right island clusters (lush saturated cores with soft powdery rims)
    # NK ("极值态") - tight deep forest green top-left knob
    pts_nk = np.vstack([
        _sample_rotated_gauss(rng, 4200, 64.8, 92.2, 1.8, 1.9, angle_deg=15),
        _sample_rotated_gauss(rng, 2800, 66.8, 91.5, 2.3, 2.1, angle_deg=-10),
    ])
    layers.append(("nk", pts_nk, 0.50, 2.80, 0.26, 0.10, True))

    # Tcyto ("响应簇1") - sweeping bright emerald arch
    pts_tcyto = np.vstack([
        _sample_curved_ribbon(
            rng, 12500,
            [(68.0, 92.8), (74.0, 91.5), (78.0, 86.0), (76.2, 77.5), (70.5, 70.5)],
            width_start=3.4, width_end=3.0,
        ),
        _sample_rotated_gauss(rng, 5200, 72.5, 84.5, 4.0, 5.4, angle_deg=-25),
    ])
    layers.append(("tcyto", pts_tcyto, 0.44, 2.80, 0.16, 0.12, True))

    # B cell ("簇B") - upper-left shoulder cyan-blue
    pts_b = np.vstack([
        _sample_rotated_gauss(rng, 6000, 62.8, 76.2, 2.6, 3.1, angle_deg=18),
        _sample_rotated_gauss(rng, 4800, 67.2, 72.2, 2.8, 4.0, angle_deg=-15),
        _sample_rotated_gauss(rng, 1400, 62.5, 67.0, 3.3, 4.2, angle_deg=10),
    ])
    layers.append(("bcell", pts_b, 0.44, 2.75, 0.18, 0.14, True))

    # Th ("协同簇") - spring lime-green transition
    pts_th = np.vstack([
        _sample_rotated_gauss(rng, 7800, 79.8, 72.0, 4.0, 5.2, angle_deg=-15),
        _sample_rotated_gauss(rng, 4200, 75.5, 68.0, 3.4, 4.0, angle_deg=20),
    ])
    layers.append(("th", pts_th, 0.42, 2.75, 0.14, 0.12, True))

    # Treg ("调控簇") - outer right lime-yellow-green lobe
    pts_treg = np.vstack([
        _sample_rotated_gauss(rng, 7600, 86.2, 71.2, 3.4, 4.6, angle_deg=-18),
        _sample_rotated_gauss(rng, 3400, 82.8, 76.5, 2.8, 3.2, angle_deg=25),
        _sample_rotated_gauss(rng, 2200, 85.0, 65.5, 2.6, 2.8, angle_deg=10),
    ])
    layers.append(("treg", pts_treg, 0.42, 2.75, 0.12, 0.12, True))

    # Plasma ("析出簇") - compact left aqua tongue
    pts_plasma = np.vstack([
        _sample_rotated_gauss(rng, 4800, 56.2, 58.2, 1.8, 2.5, angle_deg=-12),
        _sample_rotated_gauss(rng, 1800, 57.6, 56.2, 1.9, 2.1, angle_deg=10),
    ])
    layers.append(("plasma", pts_plasma, 0.46, 2.75, 0.12, 0.16, True))

    # M2 ("过渡簇2") - central soft orchid-lavender
    pts_m2 = np.vstack([
        _sample_rotated_gauss(rng, 9200, 67.2, 59.8, 4.2, 4.4, angle_deg=22),
        _sample_rotated_gauss(rng, 4200, 71.2, 57.2, 3.4, 3.6, angle_deg=-20),
    ])
    layers.append(("m2", pts_m2, 0.42, 2.75, 0.14, 0.15, True))

    # M1 ("过渡簇1") - slightly deeper purple-lavender lower-left of M2
    pts_m1 = np.vstack([
        _sample_rotated_gauss(rng, 6000, 61.8, 54.0, 2.9, 3.2, angle_deg=18),
        _sample_rotated_gauss(rng, 2800, 65.2, 53.0, 2.6, 2.5, angle_deg=-12),
    ])
    layers.append(("m1", pts_m1, 0.42, 2.75, 0.18, 0.12, True))

    # Monocyte ("汇聚簇") - muted plum-taupe mottled bridge
    pts_mono = np.vstack([
        _sample_rotated_gauss(rng, 6800, 64.8, 48.0, 3.0, 2.8, angle_deg=-10),
        _sample_rotated_gauss(rng, 4000, 68.5, 48.5, 2.5, 2.5, angle_deg=25),
    ])
    layers.append(("mono", pts_mono, 0.46, 2.75, 0.22, 0.10, True))

    # DC ("传感簇") - compact slate blue-grey left lobe
    pts_dc = np.vstack([
        _sample_rotated_gauss(rng, 4000, 54.8, 41.8, 2.1, 1.7, angle_deg=-15),
        _sample_rotated_gauss(rng, 1600, 56.5, 40.2, 1.7, 1.6, angle_deg=15),
    ])
    layers.append(("dc", pts_dc, 0.48, 2.75, 0.22, 0.14, True))

    # CAF ("支撑簇") - large vivid golden-yellow core
    pts_caf = np.vstack([
        _sample_rotated_gauss(rng, 14500, 72.0, 41.2, 5.1, 5.8, angle_deg=-16),
        _sample_rotated_gauss(rng, 7000, 66.8, 36.2, 3.6, 4.2, angle_deg=12),
        _sample_rotated_gauss(rng, 4800, 76.2, 48.5, 3.5, 3.8, angle_deg=28),
    ])
    layers.append(("caf", pts_caf, 0.46, 2.85, 0.10, 0.12, True))

    # SMC ("基质簇") - amber-gold base beneath CAF
    pts_smc = np.vstack([
        _sample_rotated_gauss(rng, 7600, 75.5, 33.8, 5.0, 2.7, angle_deg=-8),
        _sample_rotated_gauss(rng, 4000, 82.0, 32.8, 3.4, 2.5, angle_deg=15),
    ])
    layers.append(("smc", pts_smc, 0.46, 2.85, 0.12, 0.12, True))

    # EC ("外缘簇") - large tangerine-orange right lobe
    pts_ec = np.vstack([
        _sample_rotated_gauss(rng, 14500, 86.2, 43.2, 4.5, 7.2, angle_deg=-10),
        _sample_rotated_gauss(rng, 7000, 86.8, 53.0, 3.9, 3.6, angle_deg=22),
        _sample_rotated_gauss(rng, 6000, 86.5, 33.8, 3.8, 3.4, angle_deg=-25),
        _sample_rotated_gauss(rng, 3600, 80.5, 48.0, 3.4, 4.2, angle_deg=12),
    ])
    layers.append(("ec", pts_ec, 0.46, 2.85, 0.12, 0.12, True))

    # Neutrophil ("游离簇") - long bright cyan teardrop peninsula + sweeping wispy spray
    pts_neutro_core = np.vstack([
        _sample_curved_ribbon(
            rng, 12500,
            [(68.8, 28.0), (68.0, 20.0), (68.2, 12.2), (69.2, 8.8)],
            width_start=2.7, width_end=2.2,
        ),
        _sample_rotated_gauss(rng, 5200, 68.2, 12.8, 2.8, 3.6, angle_deg=-8),
    ])
    pts_neutro_spray = np.vstack([
        _sample_curved_ribbon(
            rng, 3200,
            [(71.5, 13.5), (76.2, 19.5), (81.5, 25.8), (85.2, 30.2)],
            width_start=2.2, width_end=1.4,
        ),
        _sample_rotated_gauss(rng, 680, 58.2, 27.5, 2.5, 4.2, angle_deg=15),
    ])
    layers.append(("neutro", pts_neutro_core, 0.48, 2.85, 0.12, 0.14, True))
    layers.append(("neutro", pts_neutro_spray, 0.22, 1.45, 0.05, 0.22, False))

    # Subtle ambient sparse dots around island gaps for natural UMAP realism
    ambient_pts = np.vstack([
        _sample_rotated_gauss(rng, 640, 52.0, 74.0, 6.0, 4.5, angle_deg=10),
        _sample_rotated_gauss(rng, 520, 59.0, 30.5, 3.5, 4.5, angle_deg=-10),
    ])
    layers.append(("bcell", ambient_pts[:320], 0.16, 1.35, 0.08, 0.24, False))
    layers.append(("main_pale", ambient_pts[320:], 0.15, 1.35, 0.05, 0.20, False))

    # --- Compute smooth outer double-contour hulls from dense core points ---
    hull_pts = np.vstack([p for _, p, _, _, _, _, inc in layers if inc])
    nx, ny = 280, 316
    H, xedges, yedges = np.histogram2d(
        hull_pts[:, 0], hull_pts[:, 1],
        bins=[nx, ny], range=[[0.0, x_max], [0.0, y_max]],
    )
    H_smooth = gaussian_filter(H.T, sigma=2.7)
    cx_grid = 0.5 * (xedges[:-1] + xedges[1:])
    cy_grid = 0.5 * (yedges[:-1] + yedges[1:])
    peak = float(H_smooth.max())

    # --- Setup figure & axes with exact AR lock ---
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, x_max)
    ax.set_ylim(0.0, y_max)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    # Tiny near-invisible corner anchors to lock exact aspect ratio under bbox_inches="tight"
    ax.plot([0.2, x_max - 0.2], [0.2, y_max - 0.2], linestyle="none", marker=".", markersize=0.6,
            color="#FEFEFE", alpha=0.05, zorder=0)

    # Outer double thin contour rings (warm taupe-beige in original, slightly tinted if recolored)
    contour_colors = ["#A49B8B", "#C5BEB0"] if not is_recolored else ["#7D8690", "#AEB7C0"]
    ax.contour(
        cx_grid, cy_grid, H_smooth,
        levels=[peak * 0.036, peak * 0.064],
        colors=contour_colors,
        linewidths=[1.05, 0.78],
        alpha=0.88,
        zorder=1,
    )

    # Collect and shuffle all points so adjacent clusters blend smoothly instead of hard stacking
    all_xy = []
    all_rgba = []
    all_s = []
    for key, pts, alpha, size, d_shift, l_shift, _ in layers:
        rgb = _color_variants(colors[key], rng, len(pts), dark_shift=d_shift, light_shift=l_shift)
        rgba = np.column_stack([rgb, np.full(len(pts), alpha, dtype=float)])
        all_xy.append(pts)
        all_rgba.append(rgba)
        all_s.append(np.full(len(pts), size, dtype=float))

    xy_cat = np.vstack(all_xy)
    rgba_cat = np.vstack(all_rgba)
    s_cat = np.concatenate(all_s)

    # Keep faint mist beneath dense points, shuffle the dense core layers smoothly
    perm = rng.permutation(len(xy_cat))
    xy_cat = xy_cat[perm]
    rgba_cat = rgba_cat[perm]
    s_cat = s_cat[perm]

    ax.scatter(
        xy_cat[:, 0], xy_cat[:, 1],
        s=s_cat,
        c=rgba_cat,
        edgecolors="none",
        linewidths=0.0,
        rasterized=True,
        zorder=2,
    )

    # --- Panel letter "C" ---
    fig_text_kw = dict(va="center", ha="center", color="#080808", zorder=10)
    ax.text(7.8, 104.2, "C", fontsize=44, fontweight="bold", **fig_text_kw)

    # --- Desensitized Chinese cluster labels ---
    halo = [pe.withStroke(linewidth=1.9, foreground=(1.0, 1.0, 1.0, 0.42))]
    label_specs = [
        (31.2, 48.0, "主体簇", 13.5, "bold"),
        (61.5, 93.0, "极值态", 11.5, "bold"),
        (75.2, 87.2, "响应簇1", 11.2, "bold"),
        (62.2, 76.2, "簇B", 11.8, "bold"),
        (79.6, 70.6, "协同簇", 11.5, "bold"),
        (91.0, 73.4, "调控簇", 11.5, "bold"),
        (52.2, 61.5, "析出簇", 11.2, "bold"),
        (67.8, 61.2, "过渡簇2", 11.2, "bold"),
        (60.5, 53.8, "过渡簇1", 11.2, "bold"),
        (61.4, 47.6, "汇聚簇", 11.2, "bold"),
        (57.2, 39.0, "传感簇", 11.2, "bold"),
        (76.4, 42.2, "支撑簇", 11.5, "bold"),
        (75.8, 33.4, "基质簇", 11.5, "bold"),
        (89.6, 43.2, "外缘簇", 11.5, "bold"),
        (60.2, 17.5, "游离簇", 11.8, "bold"),
    ]
    for lx, ly, txt, fs, fw in label_specs:
        ax.text(
            lx, ly, txt,
            fontsize=fs, fontweight=fw,
            color="#101010",
            ha="center", va="center",
            path_effects=halo,
            zorder=8,
        )

    # --- Bottom-left mini L-shaped axes arrows ---
    ox, oy = 19.6, 15.8
    arrow_len_x, arrow_len_y = 11.6, 13.8
    ax.add_patch(FancyArrow(
        ox, oy, arrow_len_x, 0.0,
        width=0.35, head_width=2.8, head_length=3.0,
        length_includes_head=True,
        facecolor="#111111", edgecolor="#111111", linewidth=0.2, zorder=6,
    ))
    ax.add_patch(FancyArrow(
        ox, oy, 0.0, arrow_len_y,
        width=0.35, head_width=2.8, head_length=3.0,
        length_includes_head=True,
        facecolor="#111111", edgecolor="#111111", linewidth=0.2, zorder=6,
    ))
    ax.text(ox + 4.7, oy - 2.3, "嵌入维1", fontsize=11.5, color="#151515", ha="center", va="center", zorder=6)
    ax.text(ox - 2.2, oy + 5.6, "嵌入维2", fontsize=11.5, color="#151515", ha="center", va="center", rotation=90, zorder=6)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
