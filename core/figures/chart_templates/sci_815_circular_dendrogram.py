# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import Rectangle, Wedge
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


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def _tint(hex_color, factor=0.55):
    rgb = _hex_to_rgb(hex_color)
    mixed = rgb * (1.0 - factor) + np.ones(3) * factor
    return "#{:02X}{:02X}{:02X}".format(*(np.clip(mixed * 255, 0, 255).astype(int)))


def _shade(hex_color, factor=0.35):
    rgb = _hex_to_rgb(hex_color)
    mixed = rgb * (1.0 - factor)
    return "#{:02X}{:02X}{:02X}".format(*(np.clip(mixed * 255, 0, 255).astype(int)))


def _resolve_colors():
    has_palette = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()
                       or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_palette:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 3)[:6]
        c_red = pal[0]
        c_blue = pal[1]
        c_green = pal[2]
        c_purple = pal[3]
        c_scatter = _tint(pal[1], 0.35)
        c_dark_navy = _shade(pal[1], 0.35)
        c_sky_blue = _tint(pal[1], 0.25)
        c_pale_blue = _tint(pal[1], 0.58)
        c_gray_dark = "#565B60"
        c_gray_mid = "#9D969A"
        c_gray_light = "#E1E3E5"
        c_black = "#101010"
        c_wt = pal[4]
        c_tick_gray = "#6B6F73"
        c_bg_ring = _tint(pal[1], 0.80)
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)

        def _cm(v):
            r, g, b, _ = cmap(v)
            return "#{:02X}{:02X}{:02X}".format(int(r * 255), int(g * 255), int(b * 255))

        c_red = _cm(0.85)
        c_blue = _cm(0.25)
        c_green = _cm(0.55)
        c_purple = _cm(0.95)
        c_scatter = _cm(0.35)
        c_dark_navy = _cm(0.12)
        c_sky_blue = _cm(0.38)
        c_pale_blue = _cm(0.60)
        c_gray_dark = _cm(0.20)
        c_gray_mid = _cm(0.48)
        c_gray_light = _cm(0.76)
        c_black = "#101010"
        c_wt = _cm(0.08)
        c_tick_gray = "#6B6F73"
        c_bg_ring = _tint(c_gray_light, 0.3)
    else:
        c_red = "#AC2227"
        c_blue = "#1F71AF"
        c_green = "#268A46"
        c_purple = "#74406A"
        c_scatter = "#93C7E0"
        c_dark_navy = "#0D4A70"
        c_sky_blue = "#4D90C4"
        c_pale_blue = "#9BB7D9"
        c_gray_dark = "#595959"
        c_gray_mid = "#9D9D9D"
        c_gray_light = "#DCDFE2"
        c_black = "#101010"
        c_wt = "#101010"
        c_tick_gray = "#707070"
        c_bg_ring = c_gray_light

    return {
        "red": c_red,
        "blue": c_blue,
        "green": c_green,
        "purple": c_purple,
        "scatter": c_scatter,
        "navy": c_dark_navy,
        "sky": c_sky_blue,
        "pale_blue": c_pale_blue,
        "gray_dark": c_gray_dark,
        "gray_mid": c_gray_mid,
        "gray_light": c_gray_light,
        "bg_ring": c_bg_ring,
        "black": c_black,
        "wt": c_wt,
        "tick_gray": c_tick_gray,
        "blue_light": _tint(c_blue, 0.50),
        "green_light": _tint(c_green, 0.50),
        "purple_light": _tint(c_purple, 0.50),
    }


def _gen_manhattan_data(rng):
    # Base background cloud across [0, 3.0] x [0, ~10]
    n_base = 2400
    x_base = rng.uniform(0.02, 2.98, n_base)
    y_base = rng.exponential(scale=1.35, size=n_base)
    y_base = np.clip(y_base, 0.0, 9.2)

    # Distinct vertical linkage peaks mimicking the reference Manhattan plot
    peak_specs = [
        (0.18, 0.035, 160, 4.8, 0.9),
        (0.32, 0.030, 140, 6.2, 1.4),
        (0.42, 0.022, 110, 7.6, 1.8),
        (0.55, 0.032, 130, 5.1, 1.1),
        (0.81, 0.020, 150, 7.9, 1.9),
        (0.95, 0.025, 120, 6.6, 1.3),
        (1.04, 0.018, 90, 8.8, 2.0),
        (1.25, 0.024, 110, 5.8, 1.2),
        (1.37, 0.018, 100, 6.8, 1.5),
        (1.48, 0.028, 150, 5.2, 1.0),
        (1.66, 0.020, 130, 6.9, 1.6),
        (1.83, 0.022, 120, 6.4, 1.3),
        (1.96, 0.018, 220, 10.6, 2.3),
        (2.04, 0.025, 240, 9.5, 2.1),
        (2.12, 0.022, 160, 7.3, 1.7),
        (2.35, 0.028, 130, 5.4, 1.2),
        (2.49, 0.025, 120, 6.5, 1.5),
        (2.63, 0.025, 110, 6.8, 1.5),
        (2.86, 0.028, 190, 8.9, 2.1),
        (2.94, 0.016, 100, 9.8, 1.8),
    ]
    xs = [x_base]
    ys = [y_base]
    for mu, sigma, cnt, ymax, scale in peak_specs:
        px = np.clip(rng.normal(mu, sigma, cnt), 0.02, 2.98)
        py = rng.uniform(0.2, ymax, cnt) * rng.beta(1.2, 1.0, cnt)
        # Add sparse high tail inside cluster
        hi_n = max(4, cnt // 12)
        py[:hi_n] = np.clip(ymax * rng.uniform(0.72, 1.15, hi_n), 0.0, 12.2)
        xs.append(px)
        ys.append(py)

    # Extra scattered points around threshold y in [9.5, 12.5]
    x_hi = np.array([0.81, 0.99, 1.05, 1.19, 1.49, 1.76, 1.96, 1.97, 1.98, 2.00, 2.02, 2.05, 2.07, 2.28, 2.52, 2.86, 2.89, 2.90, 2.95])
    y_hi = np.array([10.4, 10.6, 10.9, 10.2, 10.3, 10.1, 11.8, 11.2, 12.4, 11.0, 10.8, 11.5, 10.5, 11.2, 10.4, 11.8, 11.0, 10.5, 10.2])
    xs.append(x_hi)
    ys.append(y_hi)

    # Extra crisp vertical spire around x=1.98..2.02 and x=0.81/1.04/2.86 matching original
    for mu_s, cnt_s, yhi_s in [(0.81, 45, 9.6), (1.04, 35, 10.6), (1.98, 120, 11.9), (2.05, 80, 10.6), (2.87, 65, 10.8)]:
        xs.append(np.clip(rng.normal(mu_s, 0.011, cnt_s), 0.02, 2.98))
        ys.append(rng.uniform(0.3, yhi_s, cnt_s))

    x_all = np.concatenate(xs)
    y_all = np.concatenate(ys)
    # Keep background below 12.6 so the 5 highlighted hits stand out cleanly
    y_all = np.clip(y_all, 0.05, 12.6)

    hits = [
        (2.58, 15.25, "通道模块 M1", "right", (-0.08, 0.0)),
        (2.50, 12.75, "催化模块 M2", "right", (-0.08, 0.0)),
        (2.81, 15.45, "外排模块 M3", "left", (0.08, 0.0)),
        (2.89, 14.28, "主控位点 S1", "left", (0.08, 0.0)),
        (2.89, 12.78, "协同位点 S2", "left", (0.08, 0.0)),
    ]
    return x_all, y_all, hits


def _build_polar_tree(rng):
    """Build a realistic polar phylogenetic tree with exact clade blocks matching the 3 rings."""
    # Define 540 leaves indexed 0..N-1 arranged counter-clockwise around a slight gap at top/right
    # Angle range maps 0..N to degrees [0, 360) starting at 3 o'clock going CCW.
    n_leaves = 540
    # Cluster ids: 0=gray_light(C3), 1=gray_mid(C2), 2=gray_dark(C1),
    #              3=blue(C4), 4=sky(C5), 5=pale_blue(C6), 6=navy(C7)
    inner = np.zeros(n_leaves, dtype=int)
    mid_res = np.zeros(n_leaves, dtype=int)   # 0=none, 1=red
    outer = np.zeros(n_leaves, dtype=int)     # 0=none, 1=blue(K1), 2=green(K2), 3=purple(K3)
    gap_mask = np.zeros(n_leaves, dtype=bool)

    def _fill(a0, a1, c_id, prob_mid=0.0, prob_k=(0.0, 0.0, 0.0)):
        i0 = int(round(a0 / 360.0 * n_leaves)) % n_leaves
        i1 = int(round(a1 / 360.0 * n_leaves))
        idxs = [i % n_leaves for i in range(i0, i1)]
        for i in idxs:
            inner[i] = c_id
            if rng.random() < prob_mid:
                mid_res[i] = 1
                r = rng.random()
                if r < prob_k[0]:
                    outer[i] = 1
                elif r < prob_k[0] + prob_k[1]:
                    outer[i] = 2
                elif r < prob_k[0] + prob_k[1] + prob_k[2]:
                    outer[i] = 3

    def _gap(a0, a1):
        i0 = int(round(a0 / 360.0 * n_leaves))
        i1 = int(round(a1 / 360.0 * n_leaves))
        for i in range(i0, i1):
            gap_mask[i % n_leaves] = True

    # Exact angular layout matching reference panel c (0°=3 o'clock, CCW)
    _fill(0, 12, 3, prob_mid=0.35, prob_k=(0.15, 0.10, 0.15))
    _fill(12, 56, 3, prob_mid=0.98, prob_k=(0.0, 0.0, 0.98))   # Big solid blue/red/purple block (2 o'clock)
    _fill(56, 61, 2, prob_mid=0.20, prob_k=(0.0, 0.0, 0.0))
    _fill(61, 69, 6, prob_mid=0.10, prob_k=(0.0, 0.0, 0.0))
    _fill(69, 77, 5, prob_mid=0.18, prob_k=(0.0, 0.15, 0.10))
    _fill(77, 87, 3, prob_mid=0.62, prob_k=(0.0, 0.15, 0.70))  # Upper-right purple/red patch
    _fill(87, 94, 0, prob_mid=0.15, prob_k=(0.0, 0.25, 0.0))
    _fill(94, 107, 2, prob_mid=0.55, prob_k=(0.0, 0.05, 0.15))
    _fill(107, 118, 5, prob_mid=0.35, prob_k=(0.0, 0.10, 0.15))
    _fill(118, 134, 0, prob_mid=0.22, prob_k=(0.0, 0.0, 0.20))
    _fill(134, 152, 5, prob_mid=0.25, prob_k=(0.0, 0.0, 0.15))
    _fill(152, 165, 2, prob_mid=0.20, prob_k=(0.0, 0.0, 0.10))
    _fill(165, 178, 0, prob_mid=0.12, prob_k=(0.0, 0.0, 0.10))
    _fill(178, 198, 5, prob_mid=0.28, prob_k=(0.15, 0.0, 0.15))
    _fill(198, 210, 0, prob_mid=0.18, prob_k=(0.18, 0.0, 0.08))
    _fill(210, 224, 5, prob_mid=0.32, prob_k=(0.08, 0.0, 0.12))
    _fill(224, 238, 2, prob_mid=0.30, prob_k=(0.0, 0.0, 0.08))
    _fill(238, 248, 6, prob_mid=0.45, prob_k=(0.0, 0.0, 0.12))
    _fill(248, 263, 3, prob_mid=0.35, prob_k=(0.0, 0.0, 0.15))
    _fill(263, 272, 5, prob_mid=0.22, prob_k=(0.0, 0.0, 0.0))
    _fill(272, 286, 0, prob_mid=0.28, prob_k=(0.0, 0.18, 0.0))
    _fill(286, 304, 0, prob_mid=0.18, prob_k=(0.0, 0.08, 0.0))
    _fill(304, 326, 0, prob_mid=0.20, prob_k=(0.0, 0.0, 0.05))
    _fill(326, 344, 5, prob_mid=0.15, prob_k=(0.08, 0.0, 0.0))
    _fill(344, 360, 0, prob_mid=0.14, prob_k=(0.12, 0.10, 0.12))

    # Sprinkle crisp internal white/pale stripes inside blue block (matching ref)
    for k in range(int(12 / 360 * n_leaves), int(56 / 360 * n_leaves)):
        if rng.random() < 0.025:
            inner[k] = 0
            mid_res[k] = 0
            outer[k] = 0
    for k in range(int(275 / 360 * n_leaves), int(340 / 360 * n_leaves)):
        if rng.random() < 0.06:
            inner[k] = 5

    # Small clean gaps between major clades
    for g0, g1 in [(55.0, 56.2), (106.5, 107.6), (177.2, 178.4), (271.5, 272.6), (324.8, 326.0)]:
        _gap(g0, g1)

    angles_deg = np.linspace(0.0, 360.0, n_leaves, endpoint=False) + 0.3
    angles_rad = np.deg2rad(angles_deg)

    # Hierarchical clade breakpoints with open hollow interior & protruding spiky clades (like Nature Fig1c)
    clade_edges = [
        (0, 12, 0.44, 0.56),
        (12, 56, 0.42, 0.50),
        (56, 77, 0.40, 0.65),
        (77, 107, 0.39, 0.62),
        (107, 145, 0.41, 0.56),
        (145, 185, 0.42, 0.58),
        (185, 224, 0.40, 0.56),
        (224, 265, 0.39, 0.55),
        (265, 305, 0.42, 0.54),
        (305, 355, 0.25, 0.45),
    ]

    segments = []

    def _add_arc(r, th1, th2):
        if abs(th2 - th1) < 1e-4:
            return
        steps = max(4, int(abs(th2 - th1) * 28))
        ts = np.linspace(th1, th2, steps)
        pts = np.column_stack([r * np.cos(ts), r * np.sin(ts)])
        for j in range(len(pts) - 1):
            segments.append([pts[j], pts[j + 1]])

    def _add_radial(th, r1, r2):
        segments.append([[r1 * np.cos(th), r1 * np.sin(th)],
                         [r2 * np.cos(th), r2 * np.sin(th)]])

    def _subdivide(i_lo, i_hi, r_parent, r_max, depth=0):
        count = i_hi - i_lo
        if count <= 0:
            return r_parent, 0.0
        if count == 1:
            th = angles_rad[i_lo % n_leaves]
            r_leaf = min(0.67, max(r_parent + 0.015, r_max * rng.uniform(0.84, 1.03)))
            _add_radial(th, r_parent, r_leaf)
            return r_leaf, th

        if depth < 5 and count > 3:
            split_frac = rng.uniform(0.32, 0.68)
            mid = i_lo + max(1, min(count - 1, int(round(count * split_frac))))
        else:
            mid = i_lo + count // 2

        step = rng.uniform(0.012, 0.036) if depth < 3 else rng.uniform(0.008, 0.025)
        r_child = min(r_max - 0.008, r_parent + step)
        if depth == 0:
            r_child = min(r_max - 0.03, r_parent + rng.uniform(0.022, 0.052))

        _, th_l = _subdivide(i_lo, mid, r_child, r_max, depth + 1)
        _, th_r = _subdivide(mid, i_hi, r_child, r_max, depth + 1)
        if th_r < th_l:
            th_r += 2 * np.pi
        _add_arc(r_child, th_l, th_r)
        th_mid = 0.5 * (th_l + th_r)
        _add_radial(th_mid, r_parent, r_child)
        return r_child, th_mid

    # Crisp circular backbone around r=0.39 leaving a clean open hollow interior
    clade_anchors = []
    backbone_r = 0.39
    for a0, a1, r_start, r_end in clade_edges:
        i0 = int(round(a0 / 360.0 * n_leaves))
        i1 = int(round(a1 / 360.0 * n_leaves))
        _, th_c = _subdivide(i0, i1, r_start, r_end, depth=0)
        if abs(r_start - backbone_r) > 0.005:
            _add_radial(th_c, min(r_start, backbone_r), max(r_start, backbone_r))
        clade_anchors.append((th_c % (2 * np.pi), r_start))

    # Connect clade anchors cleanly along outer backbone arc (from 0° to ~315°)
    ths_sorted = sorted([t for t, _ in clade_anchors if t < np.deg2rad(320)])
    for j in range(len(ths_sorted) - 1):
        _add_arc(backbone_r, ths_sorted[j], ths_sorted[j + 1])

    # Organic rooting stem from near center dipping down-right into the lower-right clade
    root_pt = [0.02, -0.02]
    elbow1 = [0.16, -0.04]
    elbow2 = [0.27 * np.cos(np.deg2rad(336)), 0.27 * np.sin(np.deg2rad(336))]
    elbow3 = [backbone_r * np.cos(np.deg2rad(312)), backbone_r * np.sin(np.deg2rad(312))]
    segments.append([root_pt, elbow1])
    segments.append([elbow1, elbow2])
    segments.append([root_pt, [0.22 * np.cos(np.deg2rad(12)), 0.22 * np.sin(np.deg2rad(12))]])
    segments.append([[0.22 * np.cos(np.deg2rad(12)), 0.22 * np.sin(np.deg2rad(12))],
                     [backbone_r * np.cos(np.deg2rad(22)), backbone_r * np.sin(np.deg2rad(22))]])
    segments.append([[0.22 * np.cos(np.deg2rad(12)), 0.22 * np.sin(np.deg2rad(12))],
                     [backbone_r * np.cos(np.deg2rad(5)), backbone_r * np.sin(np.deg2rad(5))]])
    segments.append([elbow1, elbow3])
    _add_arc(0.27, np.deg2rad(316), np.deg2rad(352))

    return angles_deg, inner, mid_res, outer, gap_mask, segments


def main():
    rng = np.random.default_rng(202505)
    C = _resolve_colors()

    fig = plt.figure(figsize=(10.0, 10.08), facecolor="#FFFFFF")

    # Invisible full-figure anchor so bbox_inches="tight" locks the exact 1408:1419 aspect ratio
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    ax_anchor.set_xlim(0, 1)
    ax_anchor.set_ylim(0, 1)
    ax_anchor.axis("off")
    ax_anchor.scatter([0.002, 0.998], [0.002, 0.998], s=1, color="#FEFEFE", linewidths=0)

    # Panel labels (Nature lowercase bold)
    fig.text(0.012, 0.972, "a", fontsize=16, fontweight="bold", color=C["black"], va="top", ha="left")
    fig.text(0.502, 0.972, "b", fontsize=16, fontweight="bold", color=C["black"], va="top", ha="left")
    fig.text(0.012, 0.658, "c", fontsize=16, fontweight="bold", color=C["black"], va="top", ha="left")
    fig.text(0.625, 0.658, "d", fontsize=16, fontweight="bold", color=C["black"], va="top", ha="left")
    fig.text(0.625, 0.356, "e", fontsize=16, fontweight="bold", color=C["black"], va="top", ha="left")

    # ------------------------------------------------------------------
    # Panel a: Manhattan plot
    # ------------------------------------------------------------------
    ax_a = fig.add_axes([0.072, 0.748, 0.338, 0.218])
    x_all, y_all, hits = _gen_manhattan_data(rng)
    ax_a.scatter(x_all, y_all, s=4.5, color=C["scatter"], edgecolors="none", alpha=0.88, rasterized=False, zorder=2)
    ax_a.axhline(10.0, color=C["black"], linestyle="--", linewidth=1.15, zorder=3)

    for hx, hy, label, ha_align, (dx, dy) in hits:
        ax_a.scatter([hx], [hy], s=16, color=C["red"], edgecolors="none", zorder=5)
        ax_a.text(hx + dx, hy + dy, label, fontsize=7.6, color=C["black"],
                  ha=ha_align, va="center", clip_on=False, zorder=6)

    ax_a.set_xlim(-0.15, 3.15)
    ax_a.set_ylim(0.0, 16.0)
    ax_a.set_xticks([0, 1, 2, 3])
    ax_a.set_yticks([0, 5, 10, 15])
    ax_a.set_xlabel(r"参考序列位置 ($\times 10^6$)", fontsize=9.8, color=C["black"], labelpad=4)
    ax_a.set_ylabel(r"$-\log_{10}[P]$", fontsize=9.8, color=C["black"], labelpad=4)
    ax_a.tick_params(axis="both", labelsize=9.0, colors=C["black"], length=3.5, width=0.9)
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_linewidth(0.95)
    ax_a.spines["bottom"].set_linewidth(0.95)

    # ------------------------------------------------------------------
    # Panel b: Stacked 100% bar chart
    # ------------------------------------------------------------------
    ax_b = fig.add_axes([0.562, 0.748, 0.422, 0.218])
    b_labels = [
        "S01", "S02", "S03", "S04", "S05", "K1",
        "S07", "S08", "K2", "K3", "S11", "S12",
        "S13", "S14", "S15", "S16", "S17", "S18",
    ]
    b_counts = [1, 1, 6, 2, 1, 16, 10, 5, 12, 105, 1, 3, 1, 1, 1, 1, 1, 1]
    b_pct = [0.0, 0.0, 16.7, 0.0, 100.0, 85.0, 10.0, 40.0, 80.0, 93.3,
             0.0, 0.0, 0.0, 0.0, 100.0, 0.0, 100.0, 0.0]
    b_style = [
        "gray", "bold", "bold", "bold", "bold", "red",
        "bold", "bold", "red", "red", "gray", "gray",
        "gray", "gray", "gray", "gray", "gray", "gray",
    ]

    x_b = np.arange(len(b_labels))
    bar_w = 0.80
    ax_b.bar(x_b, b_pct, width=bar_w, color=C["red"], edgecolor=C["black"], linewidth=0.85, zorder=2)
    ax_b.bar(x_b, [100.0 - p for p in b_pct], bottom=b_pct, width=bar_w,
             color="#FFFFFF", edgecolor=C["black"], linewidth=0.85, zorder=2)

    for xi, cnt in zip(x_b, b_counts):
        ax_b.text(xi, 102.5, str(cnt), ha="center", va="bottom", fontsize=7.6, color=C["black"])

    ax_b.set_xlim(-0.65, len(b_labels) - 0.35)
    ax_b.set_ylim(0.0, 111.0)
    ax_b.set_xticks(x_b)
    ax_b.set_xticklabels(b_labels, rotation=45, ha="right", rotation_mode="anchor", fontsize=8.1)
    for tick_lbl, st in zip(ax_b.get_xticklabels(), b_style):
        if st == "red":
            tick_lbl.set_color(C["red"])
            tick_lbl.set_fontweight("bold")
        elif st == "bold":
            tick_lbl.set_color(C["black"])
            tick_lbl.set_fontweight("bold")
        else:
            tick_lbl.set_color(C["tick_gray"])
            tick_lbl.set_fontweight("normal")

    ax_b.set_yticks([0, 25, 50, 75, 100])
    ax_b.set_ylabel("异常占比 (%)", fontsize=9.8, color=C["black"], labelpad=4)
    ax_b.tick_params(axis="y", labelsize=9.0, colors=C["black"], length=3.5, width=0.9)
    ax_b.tick_params(axis="x", length=3.0, width=0.85, pad=2)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.95)
    ax_b.spines["bottom"].set_linewidth(0.95)

    # ------------------------------------------------------------------
    # Panel c: Circular dendrogram + 3 concentric metadata rings
    # ------------------------------------------------------------------
    ax_c = fig.add_axes([0.020, 0.095, 0.575, 0.570])
    ax_c.set_aspect("equal")
    ax_c.set_xlim(-1.05, 1.05)
    ax_c.set_ylim(-1.05, 1.05)
    ax_c.axis("off")

    angles_deg, inner, mid_res, outer, gap_mask, segments = _build_polar_tree(rng)

    # Draw crisp jet-black tree branches
    lc = LineCollection(segments, colors="#000000", linewidths=0.88, zorder=3)
    ax_c.add_collection(lc)

    # Color lookup maps for rings
    inner_cmap = {
        0: C["bg_ring"],
        1: C["gray_mid"],
        2: C["gray_dark"],
        3: C["blue"],
        4: C["sky"],
        5: C["pale_blue"],
        6: C["navy"],
    }
    outer_cmap = {
        1: C["blue"],
        2: C["green"],
        3: C["purple"],
    }

    dth = 360.0 / len(angles_deg)
    # Draw rings cleanly via wedges (batching consecutive same-color leaves keeps SVG light & razor crisp)
    def _draw_ring(values, r_in, r_out, cmap_dict):
        n = len(values)
        i = 0
        while i < n:
            val = values[i]
            if gap_mask[i] or val not in cmap_dict:
                i += 1
                continue
            j = i + 1
            while j < n and (not gap_mask[j]) and values[j] == val:
                j += 1
            th1 = angles_deg[i] - dth * 0.5
            th2 = angles_deg[j - 1] + dth * 0.5
            w = Wedge((0, 0), r_out, th1, th2, width=(r_out - r_in),
                      facecolor=cmap_dict[val], edgecolor="none", linewidth=0.0, zorder=2)
            ax_c.add_patch(w)
            i = j

    _draw_ring(inner, 0.725, 0.795, inner_cmap)
    _draw_ring(mid_res, 0.822, 0.888, {1: C["red"]})
    _draw_ring(outer, 0.916, 0.985, outer_cmap)

    # Scale bar at bottom-left of panel c
    sb_x0, sb_x1, sb_y = -0.84, -0.71, -0.945
    ax_c.plot([sb_x0, sb_x1], [sb_y, sb_y], color=C["black"], linewidth=1.35, zorder=5)
    ax_c.text(0.5 * (sb_x0 + sb_x1), sb_y + 0.025, "0.6", ha="center", va="bottom",
              fontsize=9.0, color=C["black"])
    ax_c.text(0.5 * (sb_x0 + sb_x1), sb_y - 0.032, "(~4,000 特征位点)", ha="center", va="top",
              fontsize=8.2, color=C["black"])

    # Dedicated legend axes cleanly below panel c
    ax_leg = fig.add_axes([0.025, 0.006, 0.570, 0.086])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")

    def _swatch(x, y, col, label, w=0.042, h=0.20):
        ax_leg.add_patch(Rectangle((x, y), w, h, facecolor=col, edgecolor="none"))
        ax_leg.text(x + w + 0.012, y + h * 0.5, label, fontsize=8.4, color=C["black"],
                    ha="left", va="center")

    # Col 1: Inner ring clusters
    ax_leg.text(0.015, 0.90, "簇群（内环）", fontsize=8.8, color=C["black"], ha="left", va="center")
    _swatch(0.015, 0.52, C["gray_dark"], "C1")
    _swatch(0.015, 0.27, C["gray_mid"], "C2")
    _swatch(0.015, 0.02, C["bg_ring"], "C3")

    _swatch(0.150, 0.52, C["blue"], "C4")
    _swatch(0.150, 0.27, C["sky"], "C5")
    _swatch(0.150, 0.02, C["pale_blue"], "C6")

    _swatch(0.285, 0.52, C["navy"], "C7")

    # Col 2: Middle ring status
    ax_leg.text(0.455, 0.90, "状态（中环）", fontsize=8.8, color=C["black"], ha="left", va="center")
    _swatch(0.455, 0.52, C["red"], "异常状态")

    # Col 3: Outer ring primary types
    ax_leg.text(0.755, 0.90, "主型（外环）", fontsize=8.8, color=C["black"], ha="left", va="center")
    _swatch(0.755, 0.52, C["blue"], "K1")
    _swatch(0.755, 0.27, C["green"], "K2")
    _swatch(0.755, 0.02, C["purple"], "K3")

    # ------------------------------------------------------------------
    # Panel d: Log2 bar chart (metric A)
    # ------------------------------------------------------------------
    ax_d = fig.add_axes([0.692, 0.438, 0.292, 0.205])
    de_labels = ["CTRL", "K1", "K2", "K3", "K1-C", "K2-C", "K3-C"]
    de_colors = [C["wt"], C["blue"], C["green"], C["purple"],
                 C["blue_light"], C["green_light"], C["purple_light"]]
    d_vals = [4, 512, 512, 512, 4, 4, 4]
    x_de = np.arange(len(de_labels))

    ax_d.bar(x_de, d_vals, width=0.80, color=de_colors, edgecolor="none", zorder=2)
    ax_d.axhline(32, color=C["black"], linestyle="--", linewidth=1.1, dashes=(5, 4), zorder=3)
    ax_d.text(len(de_labels) - 0.35, 24.5, "阈值线", ha="right", va="top",
              fontsize=8.4, color=C["black"])

    ax_d.set_yscale("log", base=2)
    ax_d.set_ylim(2, 680)
    ax_d.set_xlim(-0.55, len(de_labels) - 0.45)
    ax_d.set_yticks([2, 4, 8, 16, 32, 64, 128, 256, 512])
    ax_d.set_yticklabels(["2", "4", "8", "16", "32", "64", "128", "256", ">512"], fontsize=8.8)
    ax_d.set_xticks(x_de)
    ax_d.set_xticklabels(de_labels, rotation=45, ha="right", rotation_mode="anchor", fontsize=8.6)
    ax_d.set_ylabel(r"指标A 阈值 ($\mathrm{mg\,L^{-1}}$)", fontsize=9.6, color=C["black"], labelpad=4)
    ax_d.tick_params(axis="both", colors=C["black"], length=3.5, width=0.9)
    ax_d.tick_params(axis="y", which="minor", length=0)
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_linewidth(0.95)
    ax_d.spines["bottom"].set_linewidth(0.95)

    # ------------------------------------------------------------------
    # Panel e: Log2 bar chart (metric B)
    # ------------------------------------------------------------------
    ax_e = fig.add_axes([0.692, 0.135, 0.292, 0.205])
    e_vals = [2, 8, 8, 8, 2, 2, 2]
    ax_e.bar(x_de, e_vals, width=0.80, color=de_colors, edgecolor="none", zorder=2)
    ax_e.axhline(8, color=C["black"], linestyle="--", linewidth=1.1, dashes=(5, 4), zorder=3)
    ax_e.text(len(de_labels) - 0.35, 7.10, "阈值线", ha="right", va="top",
              fontsize=8.4, color=C["black"])

    ax_e.set_yscale("log", base=2)
    ax_e.set_ylim(1, 9.8)
    ax_e.set_xlim(-0.55, len(de_labels) - 0.45)
    ax_e.set_yticks([1, 2, 4, 8])
    ax_e.set_yticklabels(["1", "2", "4", "8"], fontsize=8.8)
    ax_e.set_xticks(x_de)
    ax_e.set_xticklabels(de_labels, rotation=45, ha="right", rotation_mode="anchor", fontsize=8.6)
    ax_e.set_ylabel(r"指标B 阈值 ($\mathrm{mg\,L^{-1}}$)", fontsize=9.6, color=C["black"], labelpad=4)
    ax_e.tick_params(axis="both", colors=C["black"], length=3.5, width=0.9)
    ax_e.tick_params(axis="y", which="minor", length=0)
    ax_e.spines["top"].set_visible(False)
    ax_e.spines["right"].set_visible(False)
    ax_e.spines["left"].set_linewidth(0.95)
    ax_e.spines["bottom"].set_linewidth(0.95)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
