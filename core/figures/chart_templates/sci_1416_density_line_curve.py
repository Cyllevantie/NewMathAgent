# -*- coding: utf-8 -*-
"""1:1 pure-code matplotlib replication of d08961 (Chinese-localized & domain-desensitized)."""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Polygon, Circle, FancyArrowPatch, Rectangle
from matplotlib.transforms import Affine2D
import numpy as np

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


def _resolve_colors():
    """Return default reference palette or theme-recolored palette when env vars are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or custom_env or cmap_env)

    if not recolor:
        return dict(
            recolor=False,
            hist_bar="#5E5E5E",
            box_colors=["#F9DFD4", "#F49E82", "#F05E43", "#D62828", "#9B1C1C"],
            b_high="#E62424",
            b_low="#1F1FE2",
            b_mid="#B6B3B4",
            b_line="#080808",
            b_dash_high="#E62E2E",
            b_dash_low="#2030E8",
            c_100="#1F8A96",
            c_95="#E0533C",
            c_80="#F2B142",
            c_fill="#DFDFDF",
            d_dots="#B0B0B0",
            d_line="#080808",
            d_vline="#2030E8",
            e_wall="#6F6D6E",
            e_pin="#585457",
            e_body="#DAD8D9",
            e_sq_cyan="#6BD4E8",
            e_sq_yellow="#F3D26B",
            e_sq_coral="#EA6B66",
            e_sq_blue="#3F6AA8",
            e_sq_orange="#F29B59",
            e_sq_grey="#B0AEB0",
            e_sq_dark="#9E3B3B",
            e_pkt_blue="#4B72A8",
            e_pkt_blue_d="#335380",
            e_pkt_blue_l="#7298CC",
            e_pkt_org="#F29857",
            e_pkt_org_d="#D17433",
            e_pkt_org_l="#FAB782",
            e_ring="#E02424",
            e_arrow="#222222",
            e_text="#1A1A1A",
        )

    pal = get_palette("auto")
    if len(pal) < 6:
        pal = (list(pal) * 3)[:8]
    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        box_colors = [matplotlib.colors.to_hex(cm(v)) for v in (0.15, 0.33, 0.52, 0.72, 0.90)]
        hist_bar = matplotlib.colors.to_hex(cm(0.60))
        b_high = matplotlib.colors.to_hex(cm(0.85))
        b_low = matplotlib.colors.to_hex(cm(0.18))
        c_100 = matplotlib.colors.to_hex(cm(0.20))
        c_95 = matplotlib.colors.to_hex(cm(0.55))
        c_80 = matplotlib.colors.to_hex(cm(0.85))
        d_line = matplotlib.colors.to_hex(cm(0.75))
        d_vline = matplotlib.colors.to_hex(cm(0.22))
        e_body = matplotlib.colors.to_hex(cm(0.12))
        e_wall = matplotlib.colors.to_hex(cm(0.72))
    else:
        box_colors = [pal[i % len(pal)] for i in (4, 3, 2, 1, 0)]
        hist_bar = pal[0]
        b_high = pal[0]
        b_low = pal[1]
        c_100 = pal[1]
        c_95 = pal[0]
        c_80 = pal[2]
        d_line = pal[0]
        d_vline = pal[1]
        e_body = matplotlib.colors.to_hex(
            0.78 * np.array([1.0, 1.0, 1.0]) + 0.22 * np.array(matplotlib.colors.to_rgb(pal[1]))
        )
        e_wall = pal[3]

    c_fill = matplotlib.colors.to_hex(
        0.72 * np.array([1.0, 1.0, 1.0]) + 0.28 * np.array(matplotlib.colors.to_rgb(c_100))
    )
    return dict(
        recolor=True,
        hist_bar=hist_bar,
        box_colors=box_colors,
        b_high=b_high,
        b_low=b_low,
        b_mid=matplotlib.colors.to_hex(
            0.62 * np.array([1.0, 1.0, 1.0]) + 0.38 * np.array(matplotlib.colors.to_rgb(pal[2]))
        ),
        b_line="#080808" if not cmap_env else d_line,
        b_dash_high=b_high,
        b_dash_low=b_low,
        c_100=c_100,
        c_95=c_95,
        c_80=c_80,
        c_fill=c_fill,
        d_dots=matplotlib.colors.to_hex(
            0.55 * np.array([1.0, 1.0, 1.0]) + 0.45 * np.array(matplotlib.colors.to_rgb(pal[1]))
        ),
        d_line=d_line,
        d_vline=d_vline,
        e_wall=e_wall,
        e_pin=e_wall,
        e_body=e_body,
        e_sq_cyan=pal[1],
        e_sq_yellow=pal[2],
        e_sq_coral=pal[0],
        e_sq_blue=pal[3],
        e_sq_orange=pal[4],
        e_sq_grey=pal[5],
        e_sq_dark=pal[0],
        e_pkt_blue=pal[1],
        e_pkt_blue_d=e_wall,
        e_pkt_blue_l=pal[4],
        e_pkt_org=pal[0],
        e_pkt_org_d=pal[2],
        e_pkt_org_l=pal[3],
        e_ring=pal[0],
        e_arrow="#222222",
        e_text="#1A1A1A",
    )


def _draw_capsule(ax, cx, cy, length, radius, angle_deg, squares, col, highlight=None, x_marks=()):
    """Draw a rounded capsule node with perimeter pins and an internal square array."""
    tf = Affine2D().rotate_deg(angle_deg).translate(cx, cy) + ax.transData
    half_l = max(length * 0.5 - radius, 0.05)

    # Perimeter short pins around the capsule pill
    n_side = 5
    xs_top = np.linspace(-half_l, half_l, n_side)
    pin_len = radius * 0.24
    for px in xs_top:
        ax.plot([px, px], [radius * 0.92, radius + pin_len], color=col["e_pin"], lw=1.45,
                solid_capstyle="round", transform=tf, zorder=2)
        ax.plot([px, px], [-radius * 0.92, -radius - pin_len], color=col["e_pin"], lw=1.45,
                solid_capstyle="round", transform=tf, zorder=2)
    for ang in np.linspace(-0.72 * np.pi, 0.72 * np.pi, 5):
        # Right cap
        x0 = half_l + radius * 0.93 * np.cos(ang)
        y0 = radius * 0.93 * np.sin(ang)
        x1 = half_l + (radius + pin_len) * np.cos(ang)
        y1 = (radius + pin_len) * np.sin(ang)
        ax.plot([x0, x1], [y0, y1], color=col["e_pin"], lw=1.45,
                solid_capstyle="round", transform=tf, zorder=2)
        # Left cap
        x0l = -half_l - radius * 0.93 * np.cos(ang)
        x1l = -half_l - (radius + pin_len) * np.cos(ang)
        ax.plot([x0l, x1l], [y0, y1], color=col["e_pin"], lw=1.45,
                solid_capstyle="round", transform=tf, zorder=2)

    # Main pill body
    pill = FancyBboxPatch(
        (-half_l - radius * 0.95, -radius * 0.95),
        2.0 * (half_l + radius * 0.95),
        1.90 * radius,
        boxstyle=f"round,pad=0,rounding_size={radius * 0.95}",
        facecolor=col["e_body"],
        edgecolor=col["e_wall"],
        linewidth=2.3,
        transform=tf,
        zorder=3,
    )
    ax.add_patch(pill)

    # Internal array of squares
    n_sq = len(squares)
    sq_sz = radius * 0.48
    gap = sq_sz * 0.24
    total_w = n_sq * sq_sz + (n_sq - 1) * gap
    x_start = -total_w * 0.5
    sq_centers = []
    for i, sq_c in enumerate(squares):
        sx = x_start + i * (sq_sz + gap)
        sy = -sq_sz * 0.5
        rect = Rectangle(
            (sx, sy), sq_sz, sq_sz,
            facecolor=sq_c, edgecolor="#2B2B2B", linewidth=0.8,
            transform=tf, zorder=4,
        )
        ax.add_patch(rect)
        sq_centers.append((sx + sq_sz * 0.5, 0.0))

        if i in x_marks:
            pad = sq_sz * 0.06
            ax.plot([sx - pad, sx + sq_sz + pad], [sy - pad, sy + sq_sz + pad],
                    color=col["e_ring"], lw=2.0, transform=tf, zorder=6)
            ax.plot([sx - pad, sx + sq_sz + pad], [sy + sq_sz + pad, sy - pad],
                    color=col["e_ring"], lw=2.0, transform=tf, zorder=6)

        if highlight is not None and i in highlight:
            ring = Circle(
                (sx + sq_sz * 0.5, 0.0), sq_sz * 0.80,
                facecolor="none", edgecolor=col["e_ring"], linewidth=2.2,
                transform=tf, zorder=7,
            )
            ax.add_patch(ring)

    # Return world coords of square centers for connecting arrows
    rot = np.radians(angle_deg)
    ca, sa = np.cos(rot), np.sin(rot)
    world_centers = [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in sq_centers]
    return world_centers


def _draw_packet(ax, cx, cy, scale, angle_deg, c_main, c_dark, c_light):
    """Draw a stylized faceted geometric signal packet with tiny tripod connector pins."""
    tf = Affine2D().rotate_deg(angle_deg).translate(cx, cy) + ax.transData
    r = scale

    # Base stalk and small tripod legs pointing toward -y in local coords
    ax.plot([0, 0], [-r * 0.85, -r * 1.48], color="#262626", lw=1.4, transform=tf, zorder=4)
    ax.plot([-r * 0.24, r * 0.24], [-r * 1.05, -r * 1.05], color="#262626", lw=1.2, transform=tf, zorder=4)
    ax.plot([-r * 0.20, -r * 0.52], [-r * 1.38, -r * 1.80], color="#262626", lw=1.1, transform=tf, zorder=4)
    ax.plot([r * 0.20, r * 0.52], [-r * 1.38, -r * 1.80], color="#262626", lw=1.1, transform=tf, zorder=4)
    ax.plot([-r * 0.10, -r * 0.24], [-r * 1.45, -r * 1.86], color="#262626", lw=1.0, transform=tf, zorder=4)
    ax.plot([r * 0.10, r * 0.24], [-r * 1.45, -r * 1.86], color="#262626", lw=1.0, transform=tf, zorder=4)

    # Hexagonal faceted head
    angles = np.radians([90, 150, 210, 270, 330, 30])
    pts = np.column_stack([r * 0.86 * np.cos(angles), r * 0.96 * np.sin(angles)])
    head = Polygon(pts, closed=True, facecolor=c_main, edgecolor="#222222", lw=0.9, transform=tf, zorder=5)
    ax.add_patch(head)

    # Subtle internal facets for 3D geometric feel
    top_f = Polygon([pts[0], pts[1], (0, r * 0.15), pts[5]], closed=True,
                    facecolor=c_light, edgecolor="#222222", lw=0.45, alpha=0.85, transform=tf, zorder=5.1)
    bot_f = Polygon([pts[2], pts[3], pts[4], (0, -r * 0.12)], closed=True,
                    facecolor=c_dark, edgecolor="#222222", lw=0.45, alpha=0.85, transform=tf, zorder=5.1)
    mid_f = Polygon([pts[1], pts[2], (0, -r * 0.12), (0, r * 0.15)], closed=True,
                    facecolor=c_main, edgecolor="#222222", lw=0.4, transform=tf, zorder=5.1)
    ax.add_patch(top_f)
    ax.add_patch(bot_f)
    ax.add_patch(mid_f)


def _dashed_curve_arrow(ax, p0, p1, rad=0.22, color="#222222", lw=1.15, ls=(0, (3.2, 2.2)),
                        head_scale=9, zorder=6):
    arr = FancyArrowPatch(
        p0, p1,
        connectionstyle=f"arc3,rad={rad}",
        arrowstyle="-|>",
        mutation_scale=head_scale,
        linestyle=ls,
        linewidth=lw,
        color=color,
        zorder=zorder,
    )
    ax.add_patch(arr)


def main():
    rng = np.random.default_rng(20260401)
    col = _resolve_colors()

    fig = plt.figure(figsize=(14.0, 6.52), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # PANEL a: Histogram (top) + Horizontal Boxplots (bottom)
    # ------------------------------------------------------------------
    ax_a1 = fig.add_axes([0.105, 0.762, 0.205, 0.198])
    ax_a2 = fig.add_axes([0.105, 0.592, 0.205, 0.152])

    # Log10-spaced histogram replicating the skewed distribution peaking around 15-22
    edges_log = np.linspace(np.log10(4.8), np.log10(130000), 56)
    centers_log = 0.5 * (edges_log[:-1] + edges_log[1:])
    # Skewed log-normal shape with sharp rise above 5 and realistic jaggedness near peak
    heights = np.zeros_like(centers_log)
    for i, c in enumerate(centers_log):
        if c < 0.70:
            heights[i] = 0
        elif c < 1.26:
            t = (c - 0.70) / (1.26 - 0.70)
            heights[i] = 1.72e6 * (t ** 0.75)
        else:
            heights[i] = 1.75e6 * np.exp(-0.5 * ((c - 1.26) / 0.58) ** 1.38)
    # Crisp realistic fluctuations matching the reference histogram bins
    heights[0] = 3.8e5
    heights[1] = 5.4e5
    heights[2] = 7.4e5
    heights[3] = 1.48e6
    heights[4] = 1.42e6
    heights[5] = 1.72e6
    heights[6] = 1.80e6
    heights[7] = 1.40e6
    heights[8] = 1.15e6
    heights[9] = 1.19e6
    heights[10] = 9.9e5
    heights[11] = 8.4e5
    heights[12] = 7.6e5
    heights[13] = 6.7e5
    heights[14] = 5.7e5
    heights[15] = 4.6e5
    heights[16] = 3.9e5
    heights[17] = 3.2e5
    heights[18] = 2.6e5
    heights[19] = 2.1e5
    heights[20] = 1.6e5
    heights[21] = 1.25e5
    heights[22] = 9.5e4
    heights[23] = 7.2e4
    heights[24] = 5.2e4
    heights[25] = 3.6e4
    heights[26] = 2.5e4
    heights[27] = 1.7e4
    heights[28] = 1.1e4
    heights[29] = 7.5e3
    heights[30:] *= 0.25

    bar_w = np.diff(edges_log)
    ax_a1.bar(edges_log[:-1], heights, width=bar_w, align="edge",
              color=col["hist_bar"], edgecolor=col["hist_bar"], linewidth=0.35)
    ax_a1.set_xlim(np.log10(4.2), np.log10(135000))
    ax_a1.set_ylim(0, 1.88e6)
    ax_a1.set_yticks([0, 500000, 1000000, 1500000])
    ax_a1.set_yticklabels(["0", "500,000", "1,000,000", "1,500,000"], fontsize=7.6)
    xticks_a = [5, 10, 20, 100, 1000, 10000, 100000]
    ax_a1.set_xticks([np.log10(v) for v in xticks_a])
    ax_a1.set_xticklabels([])
    ax_a1.tick_params(axis="x", length=3, width=0.8)
    ax_a1.tick_params(axis="y", length=3, width=0.8, pad=3)
    ax_a1.set_ylabel("单元集数量", fontsize=8.8, labelpad=6)
    for sp in ("top", "right", "bottom", "left"):
        ax_a1.spines[sp].set_linewidth(0.85)
        ax_a1.spines[sp].set_color("#222222")

    # Bottom boxplot stats: (whislo, q1, med, q3, whishi)
    box_stats = [
        (5, 14, 21, 36, 155),       # 0-10
        (6, 20, 34, 62, 520),       # 11-50
        (8, 27, 50, 98, 1250),      # 51-100
        (11, 37, 74, 175, 2900),    # 101-1000
        (22, 130, 370, 1050, 24000) # >1,000
    ]
    box_labels = ["0–10", "11–50", "51–100", "101–1,000", ">1,000"]
    for i, (wlo, q1, med, q3, whi) in enumerate(box_stats):
        y = i + 1
        h = 0.56
        # Whiskers
        ax_a2.plot([np.log10(wlo), np.log10(q1)], [y, y], color="#333333", lw=0.95, zorder=1)
        ax_a2.plot([np.log10(q3), np.log10(whi)], [y, y], color="#333333", lw=0.95, zorder=1)
        # Box
        rect = Rectangle(
            (np.log10(q1), y - h * 0.5),
            np.log10(q3) - np.log10(q1),
            h,
            facecolor=col["box_colors"][i],
            edgecolor="#2A2A2A",
            linewidth=0.85,
            zorder=2,
        )
        ax_a2.add_patch(rect)
        # Median bar
        ax_a2.plot([np.log10(med), np.log10(med)], [y - h * 0.5, y + h * 0.5],
                   color="#111111", lw=1.9, zorder=3)

    ax_a2.set_xlim(np.log10(4.2), np.log10(135000))
    ax_a2.set_ylim(0.35, 5.65)
    ax_a2.set_yticks([1, 2, 3, 4, 5])
    ax_a2.set_yticklabels(box_labels, fontsize=7.6)
    ax_a2.set_xticks([np.log10(v) for v in xticks_a])
    ax_a2.set_xticklabels(["5", "10", "20", "100", "1,000", "10,000", "100,000"], fontsize=7.3)
    ax_a2.tick_params(axis="both", length=3, width=0.8, pad=2.5)
    ax_a2.set_xlabel("单元集规模（单元数量）", fontsize=8.8, labelpad=4.5)
    fig.text(0.036, 0.668, "集合内单元\n最大覆盖\n深度", ha="center", va="center",
             fontsize=8.2, linespacing=1.22, color="#1A1A1A")
    for sp in ("top", "right", "bottom", "left"):
        ax_a2.spines[sp].set_linewidth(0.85)
        ax_a2.spines[sp].set_color("#222222")

    # ------------------------------------------------------------------
    # PANEL b: Relative coverage vs Rank (log10)
    # ------------------------------------------------------------------
    ax_b = fig.add_axes([0.062, 0.088, 0.248, 0.392])

    # Generate discrete integer-rank curves for ~160 sets
    xs_all, ys_all = [], []
    # Keep discrete bands visible for rank 1..15
    for s in range(165):
        # Mix of small, medium, and large sets
        max_r = int(10 ** rng.uniform(1.15, 2.92))
        mid_r = 10 ** rng.normal(1.22, 0.30)
        slope = rng.uniform(1.35, 2.85)
        # Rank 1 near 100%
        ranks = np.unique(np.concatenate([
            np.arange(1, min(18, max_r + 1)),
            np.unique(np.geomspace(min(18, max_r), max_r, min(40, max(5, max_r - 17))).astype(int))
        ]))
        vals = 1.0 / (1.0 + (np.maximum(ranks - 1, 0) / mid_r) ** slope)
        # Add realistic vertical spread matching reference image
        jitter = rng.normal(0, 0.075, size=len(ranks))
        vals = np.clip(vals + jitter * np.sqrt(np.maximum(vals * (1 - vals), 0.02)), 0.002, 1.0)
        if ranks[0] == 1 and rng.random() < 0.72:
            vals[0] = rng.uniform(0.95, 1.0)
        xs_all.append(ranks)
        ys_all.append(vals)

    # Extra high-rank rare tail matching dense blue cloud from rank 15..850
    r_rare = 10 ** rng.uniform(1.15, 2.92, size=1800)
    y_rare = np.clip(rng.beta(1.5, 4.0, size=1800) * 0.056, 0.002, 0.049)
    # Extra grey scatter near transition zone (rank 8..220, y=0.05..0.48)
    r_mid = 10 ** rng.uniform(0.95, 2.38, size=1200)
    y_mid = np.clip(0.49 * np.exp(-1.15 * (np.log10(r_mid) - 0.90)) + rng.normal(0, 0.085, 1200), 0.051, 0.498)
    # Extra red points in rank 2..45, y=0.50..0.99
    r_hi_int = np.clip(np.round(10 ** rng.uniform(0.25, 1.65, size=900)), 2, 55)
    y_hi = np.clip(0.98 - 0.29 * np.log10(r_hi_int) + rng.normal(0, 0.13, size=900), 0.502, 0.998)

    xs_pts = np.concatenate(xs_all)
    ys_pts = np.concatenate(ys_all)

    mask_hi = ys_pts >= 0.50
    mask_lo = ys_pts <= 0.05
    mask_md = (~mask_hi) & (~mask_lo)

    ax_b.scatter(np.concatenate([xs_pts[mask_md], r_mid]),
                 np.concatenate([ys_pts[mask_md], y_mid]),
                 s=11, color=col["b_mid"], alpha=0.16, linewidths=0.0, rasterized=True, zorder=2)
    ax_b.scatter(np.concatenate([xs_pts[mask_lo], r_rare]),
                 np.concatenate([ys_pts[mask_lo], y_rare]),
                 s=11, color=col["b_low"], alpha=0.15, linewidths=0.0, rasterized=True, zorder=3)
    ax_b.scatter(np.concatenate([xs_pts[mask_hi], r_hi_int]),
                 np.concatenate([ys_pts[mask_hi], y_hi]),
                 s=11, color=col["b_high"], alpha=0.14, linewidths=0.0, rasterized=True, zorder=4)

    # Smooth bold black median curve matching reference
    rk = np.geomspace(1.0, 1000.0, 220)
    lk = np.log10(rk)
    # Piecewise smooth anchor interpolation for exact visual fidelity
    anc_x = np.log10([1, 1.5, 2, 3, 5, 8, 12, 18, 28, 42, 60, 100, 180, 400, 1000])
    anc_y = np.array([1.00, 0.93, 0.88, 0.81, 0.71, 0.61, 0.51, 0.39, 0.21, 0.075, 0.032, 0.012, 0.004, 0.002, 0.001])
    med_y = np.interp(lk, anc_x, anc_y)
    # Mild Gaussian smoothing in log space
    ker = np.exp(-0.5 * (np.linspace(-2, 2, 9)) ** 2)
    ker /= ker.sum()
    med_s = np.convolve(np.pad(med_y, 4, mode="edge"), ker, mode="valid")
    med_s[0] = 1.0
    ax_b.plot(rk, med_s, color=col["b_line"], lw=2.8, zorder=6)

    # Threshold dashed lines
    ax_b.axhline(0.50, color=col["b_dash_high"], linestyle=(0, (5, 3)), lw=1.35, zorder=5)
    ax_b.axhline(0.05, color=col["b_dash_low"], linestyle=(0, (5, 3)), lw=1.35, zorder=5)

    # Callout annotations
    ax_b.annotate(
        "高频单元",
        xy=(22, 0.72), xytext=(46, 0.86),
        color=col["b_dash_high"], fontsize=8.8, fontweight="medium",
        arrowprops=dict(arrowstyle="-|>", color=col["b_dash_high"], lw=1.25, mutation_scale=10),
        va="center", zorder=8,
    )
    ax_b.annotate(
        "稀有单元",
        xy=(310, 0.062), xytext=(150, 0.215),
        color=col["b_dash_low"], fontsize=8.8, fontweight="medium",
        arrowprops=dict(arrowstyle="-|>", color=col["b_dash_low"], lw=1.25, mutation_scale=10),
        va="center", zorder=8,
    )

    ax_b.set_xscale("log")
    ax_b.set_xlim(0.95, 1150)
    ax_b.set_ylim(-0.02, 1.02)
    ax_b.set_xticks([1, 10, 100, 1000])
    ax_b.set_xticklabels(["1", "10", "100", "1,000"], fontsize=7.8)
    ax_b.set_yticks([0.0, 0.05, 0.25, 0.50, 0.75, 1.0])
    ax_b.set_yticklabels(["0%", "5%", "25%", "50%", "75%", "100%"], fontsize=7.6)
    ax_b.tick_params(axis="both", length=3, width=0.8, pad=2.5)
    ax_b.set_xlabel(r"单元集内秩次 ($\log_{10}$)", fontsize=8.8, labelpad=4.5)
    ax_b.set_ylabel("单元集内相对覆盖度", fontsize=8.8, labelpad=5)
    for sp in ("top", "right", "bottom", "left"):
        ax_b.spines[sp].set_linewidth(0.85)
        ax_b.spines[sp].set_color("#222222")

    # ------------------------------------------------------------------
    # PANEL c: Percentage of singletons vs Spacer set size
    # ------------------------------------------------------------------
    ax_c = fig.add_axes([0.390, 0.712, 0.194, 0.218])
    xc = np.linspace(5, 200, 160)
    y100 = 66.5 + 11.8 * np.exp(-(xc - 5) / 14.5) + 0.008 * (xc - 5)
    y95 = 52.8 + 23.0 * np.exp(-(xc - 5) / 17.5) + 0.006 * (xc - 5)
    y80 = 31.0 + 43.2 * np.exp(-(xc - 5) / 29.0) - 0.004 * (xc - 5)
    y80 = np.clip(y80, 29.5, 100)

    ax_c.fill_between(xc, y80, y100, color=col["c_fill"], alpha=0.85, zorder=1)
    ax_c.plot(xc, y100, color=col["c_100"], lw=1.75, label="100%", zorder=3)
    ax_c.plot(xc, y95, color=col["c_95"], lw=1.75, label="95%", zorder=3)
    ax_c.plot(xc, y80, color=col["c_80"], lw=1.75, label="80%", zorder=3)

    ax_c.set_xlim(3.5, 202)
    ax_c.set_ylim(-2, 104)
    ax_c.set_xticks([5, 50, 100, 150, 200])
    ax_c.set_xticklabels(["5", "50", "100", "150", "200"], fontsize=7.6)
    ax_c.set_yticks([0, 25, 50, 75, 100])
    ax_c.set_yticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=7.6)
    ax_c.tick_params(axis="both", length=3, width=0.8, pad=2.5)
    ax_c.set_xlabel("单元集规模（单元数量）", fontsize=8.8, labelpad=4.5)
    ax_c.set_ylabel("孤立单元占比", fontsize=8.8, labelpad=5)
    for sp in ("top", "right", "bottom", "left"):
        ax_c.spines[sp].set_linewidth(0.85)
        ax_c.spines[sp].set_color("#222222")

    # Legend row cleanly positioned above panel c
    leg_y = 0.953
    fig.text(0.398, leg_y, "聚类相似度：", fontsize=8.6, va="center", ha="left", color="#1A1A1A")
    for lx, lcol, ltxt in [
        (0.476, col["c_100"], "100%"),
        (0.530, col["c_95"], "95%"),
        (0.578, col["c_80"], "80%"),
    ]:
        fig.lines.append(matplotlib.lines.Line2D(
            [lx, lx + 0.011], [leg_y, leg_y], transform=fig.transFigure,
            color=lcol, lw=2.0, solid_capstyle="round"
        ))
        fig.text(lx + 0.015, leg_y, ltxt, fontsize=8.3, va="center", ha="left", color="#1A1A1A")

    # Right-side bracket arrows & annotations for panel c (in figure coordinates)
    ax_c_pos = ax_c.get_position()
    def _cy_to_fig(val_pct):
        return ax_c_pos.y0 + ax_c_pos.height * (val_pct + 2.0) / 106.0

    arrow_x = ax_c_pos.x1 + 0.008
    text_x = arrow_x + 0.009
    y_top, y_mid1, y_mid2, y_bot = _cy_to_fig(101), _cy_to_fig(68.2), _cy_to_fig(31.2), _cy_to_fig(-1)

    for ya, yb, label_txt in [
        (y_mid1 + 0.003, y_top, "非孤立单元"),
        (y_mid2 + 0.003, y_mid1 - 0.002, "与其他单元相关：\n变异或噪声？"),
        (y_bot, y_mid2 - 0.002, "与其他单元无关：\n稀有单元？"),
    ]:
        arr = FancyArrowPatch(
            (arrow_x, ya), (arrow_x, yb),
            transform=fig.transFigure,
            arrowstyle="<->", mutation_scale=7.5, lw=1.05, color="#1A1A1A",
        )
        fig.patches.append(arr)
        fig.text(text_x, 0.5 * (ya + yb), label_txt, fontsize=7.9, va="center", ha="left",
                 linespacing=1.22, color="#1A1A1A")

    # ------------------------------------------------------------------
    # PANEL d: 2x3 small multiples (All samples vs Single site)
    # ------------------------------------------------------------------
    col_lefts = [0.398, 0.506, 0.614]
    d_w, d_h = 0.060, 0.156
    row_bots = [0.366, 0.088]
    col_titles = ["全部单元", "高频单元", "孤立单元"]

    x_int = np.arange(1, 11)
    # Mean curves for 2 rows x 3 cols: (top-all, top-common, top-single; bot-all, bot-common, bot-single)
    curves_d = [
        [
            np.array([92, 4.8, 1.8, 1.0, 0.6, 0.4, 0.3, 0.2, 0.2, 0.2]),
            np.array([48, 15.0, 8.2, 6.2, 5.2, 4.5, 4.2, 4.0, 4.8, 25.5]),
            np.array([96, 1.8, 0.5, 0.2, 0.1, 0.1, 0.0, 0.0, 0.0, 0.0]),
        ],
        [
            np.array([80, 2.5, 0.6, 0.3, 0.1, 0.1, 0.1, 0.2, 0.6, 4.2]),
            np.array([0.4, 0.2, 0.2, 0.2, 0.2, 0.3, 0.3, 0.5, 1.8, 92.0]),
            np.array([90, 1.6, 0.4, 0.2, 0.1, 0.0, 0.0, 0.0, 0.0, 0.0]),
        ],
    ]

    for r_idx in range(2):
        for c_idx in range(3):
            ax_d = fig.add_axes([col_lefts[c_idx], row_bots[r_idx], d_w, d_h])
            mean_y = curves_d[r_idx][c_idx]

            # Synthesize scattered dots matching each panel's authentic distribution
            xs_d, ys_d = [], []
            for xi, my in zip(x_int, mean_y):
                if c_idx == 1 and r_idx == 0:
                    # Common spacers (All samples): wide vertical spread at every sample count
                    n_p = 45 if xi in (1, 10) else 28
                    pts = rng.uniform(0, 100, size=n_p)
                    if xi == 10:
                        pts = np.concatenate([rng.uniform(80, 100, 18), rng.uniform(0, 12, 22), pts[:20]])
                    elif xi == 1:
                        pts = np.concatenate([rng.uniform(0, 10, 15), rng.uniform(85, 100, 15), pts[:20]])
                    else:
                        pts = np.concatenate([rng.uniform(0, 6, 18), pts * rng.uniform(0.35, 0.95)])
                elif c_idx == 1 and r_idx == 1:
                    # Common spacers (Single site): mostly near 0 except huge spike near 100 at x=10
                    if xi == 10:
                        pts = np.concatenate([rng.uniform(82, 100, 52), rng.uniform(20, 82, 24), rng.uniform(0, 10, 14)])
                    else:
                        pts = np.concatenate([np.abs(rng.normal(0, 1.4, 34)), rng.uniform(2, 35, 6)])
                        if xi >= 7:
                            pts = np.concatenate([pts, rng.uniform(5, 65, 6)])
                else:
                    # All & Singleton spacers: tightly packed near 85-100 at x=1, sharply down near 0 afterwards
                    if xi == 1:
                        pts = np.clip(rng.normal(my, 8.5, size=55), 40, 100)
                    elif xi == 2:
                        pts = np.clip(np.abs(rng.normal(my, 5.2, size=40)), 0, 38)
                    elif r_idx == 1 and c_idx == 0 and xi == 10:
                        pts = np.concatenate([np.abs(rng.normal(1.2, 1.5, 25)), rng.uniform(3, 24, 14)])
                    else:
                        pts = np.clip(np.abs(rng.normal(my, 2.2, size=32)), 0, 18)
                xs_d.append(np.full(len(pts), xi) + rng.normal(0, 0.025 * xi, size=len(pts)))
                ys_d.append(np.clip(pts, 0, 100))

            ax_d.scatter(np.concatenate(xs_d), np.concatenate(ys_d),
                         s=10, color=col["d_dots"], alpha=0.22, linewidths=0.0, rasterized=True, zorder=1)
            ax_d.axvline(1.55, color=col["d_vline"], linestyle=(0, (3.2, 2.4)), lw=1.25, zorder=2)
            ax_d.plot(x_int, mean_y, color=col["d_line"], lw=2.3, zorder=3)

            ax_d.set_xscale("log")
            ax_d.set_xlim(0.84, 11.4)
            ax_d.set_ylim(-3, 104)
            ax_d.set_xticks([1, 3, 10])
            ax_d.set_xticklabels(["1", "3", "10"], fontsize=7.4)
            ax_d.set_yticks([0, 25, 50, 75, 100])
            ax_d.set_yticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=7.2)
            ax_d.tick_params(axis="both", length=2.6, width=0.75, pad=2.0)
            ax_d.set_xlabel("样本数量", fontsize=7.8, labelpad=2.5)
            ax_d.set_ylabel("集合内\n单元占比", fontsize=7.3, labelpad=2.2, linespacing=1.12)
            if r_idx == 0:
                ax_d.set_title(col_titles[c_idx], fontsize=8.8, pad=4.5, color="#1A1A1A")
            for sp in ("top", "right", "bottom", "left"):
                ax_d.spines[sp].set_linewidth(0.82)
                ax_d.spines[sp].set_color("#222222")

    # Group labels with curved dashed arrows between row 1 and row 2 of panel d
    fig.text(0.354, 0.295, "全部样本", fontsize=8.4, va="center", ha="left", color="#1A1A1A")
    arr_all = FancyArrowPatch(
        (0.412, 0.295), (0.436, 0.324),
        transform=fig.transFigure,
        connectionstyle="arc3,rad=0.35",
        arrowstyle="-|>", mutation_scale=8, lw=1.0,
        linestyle=(0, (2.6, 1.8)), color="#222222",
    )
    fig.patches.append(arr_all)

    fig.text(0.354, 0.264, "单节点或单采样点内部", fontsize=8.4, va="center", ha="left", color="#1A1A1A")
    arr_ind = FancyArrowPatch(
        (0.494, 0.264), (0.532, 0.242),
        transform=fig.transFigure,
        connectionstyle="arc3,rad=-0.28",
        arrowstyle="-|>", mutation_scale=8, lw=1.0,
        linestyle=(0, (2.6, 1.8)), color="#222222",
    )
    fig.patches.append(arr_ind)

    # ------------------------------------------------------------------
    # PANEL e: Conceptual mechanism schematic (inch-equal coordinates)
    # ------------------------------------------------------------------
    e_left, e_bot, e_w_frac, e_h_frac = 0.724, 0.025, 0.268, 0.945
    W_in = e_w_frac * 14.0
    H_in = e_h_frac * 6.52
    ax_e = fig.add_axes([e_left, e_bot, e_w_frac, e_h_frac])
    ax_e.set_xlim(0, W_in)
    ax_e.set_ylim(0, H_in)
    ax_e.set_aspect("equal")
    ax_e.axis("off")

    # Helper to place elements in [0..1] normalized coordinates of panel e
    def px(u, v):
        return (u * W_in, v * H_in)

    # 1. Top-left capsule: baseline array
    sq_c1 = [col["e_sq_cyan"], col["e_sq_yellow"], col["e_sq_coral"]]
    wc1 = _draw_capsule(ax_e, *px(0.30, 0.88), length=1.16, radius=0.245, angle_deg=14, squares=sq_c1, col=col)
    ax_e.text(*px(0.31, 0.968), "单元阵列", ha="center", va="center", fontsize=8.4, color=col["e_text"])
    ax_e.text(*px(0.068, 0.910), "单个\n单元", ha="center", va="center", fontsize=8.0, linespacing=1.12, color=col["e_text"])
    # Bracket parallel to the tilted 3-square array
    rot1 = np.radians(14)
    nx1, ny1 = -np.sin(rot1), np.cos(rot1)
    tx1, ty1 = np.cos(rot1), np.sin(rot1)
    b_off = 0.095
    bl = (wc1[0][0] - 0.075 * tx1 + b_off * nx1, wc1[0][1] - 0.075 * ty1 + b_off * ny1)
    br = (wc1[2][0] + 0.075 * tx1 + b_off * nx1, wc1[2][1] + 0.075 * ty1 + b_off * ny1)
    bm = (0.5 * (bl[0] + br[0]), 0.5 * (bl[1] + br[1]))
    ax_e.plot([bl[0], br[0]], [bl[1], br[1]], color="#222222", lw=0.95, zorder=7)
    ax_e.plot([bl[0], bl[0] - 0.025 * nx1], [bl[1], bl[1] - 0.025 * ny1], color="#222222", lw=0.95, zorder=7)
    ax_e.plot([br[0], br[0] - 0.025 * nx1], [br[1], br[1] - 0.025 * ny1], color="#222222", lw=0.95, zorder=7)
    ax_e.plot([bm[0], px(0.30, 0.946)[0]], [bm[1], px(0.30, 0.946)[1]], color="#222222", lw=0.95, zorder=7)
    # Curved arrow to individual square
    _dashed_curve_arrow(ax_e, px(0.108, 0.870), (wc1[0][0] - 0.03, wc1[0][1] - 0.055),
                        rad=0.28, ls="-", lw=0.95, head_scale=7.5)

    # 2. Top-right capsule: receiving multiple input packets
    sq_c2 = [col["e_sq_cyan"], col["e_sq_yellow"], col["e_sq_coral"],
             col["e_sq_blue"], col["e_sq_grey"], col["e_sq_dark"], col["e_sq_orange"]]
    wc2 = _draw_capsule(ax_e, *px(0.77, 0.860), length=1.38, radius=0.25, angle_deg=-34, squares=sq_c2, col=col)
    _draw_packet(ax_e, *px(0.67, 0.952), scale=0.14, angle_deg=148,
                 c_main=col["e_pkt_org"], c_dark=col["e_pkt_org_d"], c_light=col["e_pkt_org_l"])
    _draw_packet(ax_e, *px(0.60, 0.840), scale=0.14, angle_deg=24,
                 c_main=col["e_pkt_blue"], c_dark=col["e_pkt_blue_d"], c_light=col["e_pkt_blue_l"])
    _draw_packet(ax_e, *px(0.935, 0.770), scale=0.14, angle_deg=128,
                 c_main=col["e_pkt_org"], c_dark=col["e_pkt_org_d"], c_light=col["e_pkt_org_l"])
    _dashed_curve_arrow(ax_e, px(0.875, 0.775), (wc2[-1][0] + 0.02, wc2[-1][1] - 0.045),
                        rad=0.20, lw=1.0, head_scale=7.5)

    # Upper narrative text
    ax_e.text(*px(0.51, 0.735),
              "面对不同外部输入信号，\n系统会捕获新的特征单元\n（初始在群体中较为稀有）",
              ha="center", va="center", fontsize=8.3, linespacing=1.28, color=col["e_text"])

    # 3. Middle-left capsule (blue packet acquisition)
    sq_c3 = [col["e_sq_cyan"], col["e_sq_yellow"], col["e_sq_coral"],
             col["e_sq_blue"], col["e_sq_grey"], col["e_sq_blue"], col["e_sq_dark"]]
    wc3 = _draw_capsule(ax_e, *px(0.24, 0.60), length=1.36, radius=0.25, angle_deg=-35, squares=sq_c3, col=col)
    _draw_packet(ax_e, *px(0.11, 0.61), scale=0.145, angle_deg=-40,
                 c_main=col["e_pkt_blue"], c_dark=col["e_pkt_blue_d"], c_light=col["e_pkt_blue_l"])
    _dashed_curve_arrow(ax_e, px(0.32, 0.64), (wc3[4][0] + 0.02, wc3[4][1] + 0.04),
                        rad=-0.25, lw=1.0, head_scale=7.5)

    # 4. Middle-right capsule (orange packet acquisition)
    sq_c4 = [col["e_sq_cyan"], col["e_sq_yellow"], col["e_sq_coral"],
             col["e_sq_blue"], col["e_sq_grey"], col["e_sq_orange"]]
    wc4 = _draw_capsule(ax_e, *px(0.75, 0.565), length=1.30, radius=0.25, angle_deg=32, squares=sq_c4, col=col)
    _draw_packet(ax_e, *px(0.61, 0.515), scale=0.145, angle_deg=-35,
                 c_main=col["e_pkt_org"], c_dark=col["e_pkt_org_d"], c_light=col["e_pkt_org_l"])
    _dashed_curve_arrow(ax_e, px(0.68, 0.53), (wc4[-1][0] - 0.02, wc4[-1][1] - 0.04),
                        rad=0.25, lw=1.0, head_scale=7.5)

    # Time vertical dashed arrow
    _dashed_curve_arrow(ax_e, px(0.18, 0.50), px(0.18, 0.375),
                        rad=0.0, color="#222222", lw=1.25, ls=(0, (3.2, 2.2)), head_scale=9.5)
    ax_e.text(*px(0.125, 0.438), "时间", rotation=90, ha="center", va="center",
              fontsize=8.3, color=col["e_text"])

    # Middle narrative text
    ax_e.text(*px(0.51, 0.445),
              "持续暴露于多源\n外部输入与强扰动",
              ha="center", va="center", fontsize=8.4, linespacing=1.28, color=col["e_text"])

    # 5. Bottom area: 3 capsules + 3 blue local packets
    # Three blue packets in center-left of bottom area
    _draw_packet(ax_e, *px(0.32, 0.31), scale=0.138, angle_deg=-25,
                 c_main=col["e_pkt_blue"], c_dark=col["e_pkt_blue_d"], c_light=col["e_pkt_blue_l"])
    _draw_packet(ax_e, *px(0.51, 0.275), scale=0.138, angle_deg=15,
                 c_main=col["e_pkt_blue"], c_dark=col["e_pkt_blue_d"], c_light=col["e_pkt_blue_l"])
    _draw_packet(ax_e, *px(0.38, 0.225), scale=0.138, angle_deg=105,
                 c_main=col["e_pkt_blue"], c_dark=col["e_pkt_blue_d"], c_light=col["e_pkt_blue_l"])

    # Bottom-left capsule (positive selection)
    sq_c5 = [col["e_sq_cyan"], col["e_sq_yellow"], col["e_sq_coral"],
             col["e_sq_blue"], col["e_sq_grey"], col["e_sq_blue"]]
    wc5 = _draw_capsule(ax_e, *px(0.24, 0.205), length=1.24, radius=0.23, angle_deg=-35,
                        squares=sq_c5, col=col, highlight={3})
    _dashed_curve_arrow(ax_e, (wc5[3][0] - 0.04, wc5[3][1] - 0.06), px(0.20, 0.125),
                        rad=0.28, lw=1.05, head_scale=7.5)

    # Bottom-upper-right capsule (matching blue packet)
    sq_c6 = [col["e_sq_cyan"], col["e_sq_yellow"], col["e_sq_coral"],
             col["e_sq_blue"], col["e_sq_grey"], col["e_sq_dark"]]
    _draw_capsule(ax_e, *px(0.79, 0.320), length=1.22, radius=0.225, angle_deg=-34,
                  squares=sq_c6, col=col, highlight={3})

    # Bottom-lower-right capsule (rare spacers lost to drift)
    sq_c7 = [col["e_sq_cyan"], col["e_sq_yellow"], col["e_sq_coral"],
             col["e_sq_blue"], col["e_sq_grey"], col["e_sq_orange"]]
    wc7 = _draw_capsule(ax_e, *px(0.72, 0.168), length=1.22, radius=0.225, angle_deg=30,
                        squares=sq_c7, col=col, highlight={5}, x_marks=(3, 4))
    _dashed_curve_arrow(ax_e, (wc7[4][0] + 0.02, wc7[4][1] - 0.06), px(0.79, 0.112),
                        rad=-0.20, lw=1.05, head_scale=7.5)

    # Bottom captions
    ax_e.text(*px(0.23, 0.055),
              "匹配本地输入的有效单元\n会被正向选择并成为高频单元",
              ha="center", va="center", fontsize=8.0, linespacing=1.25, color=col["e_text"])
    ax_e.text(*px(0.77, 0.055),
              "未匹配本地输入的稀有单元\n可能因随机漂变而丢失",
              ha="center", va="center", fontsize=8.0, linespacing=1.25, color=col["e_text"])

    # ------------------------------------------------------------------
    # Panel letters (a, b, c, d, e)
    # ------------------------------------------------------------------
    panel_labels = [
        (0.008, 0.962, "a"),
        (0.008, 0.488, "b"),
        (0.340, 0.962, "c"),
        (0.340, 0.562, "d"),
        (0.708, 0.962, "e"),
    ]
    for lx, ly, txt in panel_labels:
        fig.text(lx, ly, txt, fontsize=13.5, fontweight="bold", va="center", ha="left", color="#000000")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
