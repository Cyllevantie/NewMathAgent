# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import PathPatch, FancyArrowPatch, Circle, Ellipse, Rectangle
from matplotlib.path import Path as MplPath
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


def _resolve_colors():
    """Return exact original colors by default; dynamically recolor when env overrides are set."""
    use_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    default_clusters = {
        "decay": "#5B328E",       # deep purple (top-left)
        "sync": "#4E0B34",        # very dark plum/maroon (top)
        "cycle": "#EC6B1E",       # bright orange (upper-right)
        "hier": "#DD2622",        # vivid red (upper-right inner)
        "iface": "#48B27D",       # mint green (right upper)
        "stream": "#3FA17B",      # seafoam teal-green (right mid)
        "skeleton": "#3BA3E0",    # sky blue (right lower-mid)
        "sense": "#E4C422",       # golden yellow (lower-right)
        "boundary": "#9B9619",    # olive-gold (bottom-right)
        "packet": "#239B94",      # teal (bottom-center)
        "lowproto": "#246B9F",    # steel blue (bottom-left edge)
        "capture": "#B781BC",     # soft lilac (lower-left inner)
        "fold": "#9BC025",        # lime yellow-green (left lower)
        "parallel": "#7AA81F",    # olive green (left)
        "balance": "#66BC2E",     # bright leaf green (left upper)
        "scale": "#47B242",       # medium green (upper-left mid)
        "repair": "#CE2C96",      # magenta pink (upper-left)
        # Inner bridge clusters (unlabeled core)
        "core_peri": "#A0B2D1",
        "core_sky": "#58AFE0",
        "core_orange": "#EC6D21",
        "core_orchid": "#C88AC8",
        "core_lime": "#96C235",
    }

    default_accent = {
        "pos": "#E6C722",         # yellow positive
        "neg": "#1C4094",         # deep navy negative
        "ed_neg": "#56AEE0",      # sky blue ED-
        "ed_pos": "#C142A5",      # orchid magenta ED+
        "ring_blue": "#3B82B6",
        "ring_yellow": "#E5C624",
        "ring_red": "#C82820",
        "trace_blue": "#2D5F91",
        "trace_red": "#BA2E2E",
        "trace_green": "#3E7C40",
        "trace_gray": "#505050",
    }

    if not use_pal and not cmap_name:
        return default_clusters, default_accent

    keys = list(default_clusters.keys())
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        vals = np.linspace(0.08, 0.92, len(keys))
        clusters = {k: matplotlib.colors.to_hex(cmap(v)) for k, v in zip(keys, vals)}
        accent = {
            "pos": matplotlib.colors.to_hex(cmap(0.85)),
            "neg": matplotlib.colors.to_hex(cmap(0.15)),
            "ed_neg": matplotlib.colors.to_hex(cmap(0.28)),
            "ed_pos": matplotlib.colors.to_hex(cmap(0.75)),
            "ring_blue": matplotlib.colors.to_hex(cmap(0.22)),
            "ring_yellow": matplotlib.colors.to_hex(cmap(0.80)),
            "ring_red": matplotlib.colors.to_hex(cmap(0.55)),
            "trace_blue": matplotlib.colors.to_hex(cmap(0.20)),
            "trace_red": matplotlib.colors.to_hex(cmap(0.65)),
            "trace_green": matplotlib.colors.to_hex(cmap(0.42)),
            "trace_gray": matplotlib.colors.to_hex(cmap(0.88)),
        }
        return clusters, accent

    pal = list(get_palette("auto"))
    if len(pal) < 4:
        pal = default_accent.values()
    pal = list(pal)
    clusters = {k: pal[i % len(pal)] for i, k in enumerate(keys)}
    accent = {
        "pos": pal[1 % len(pal)],
        "neg": pal[0 % len(pal)],
        "ed_neg": pal[2 % len(pal)],
        "ed_pos": pal[3 % len(pal)],
        "ring_blue": pal[0 % len(pal)],
        "ring_yellow": pal[1 % len(pal)],
        "ring_red": pal[2 % len(pal)],
        "trace_blue": pal[0 % len(pal)],
        "trace_red": pal[2 % len(pal)],
        "trace_green": pal[3 % len(pal)],
        "trace_gray": pal[4 % len(pal)],
    }
    return clusters, accent


def _draw_organic_unit(ax, cx, cy, scale=0.024, angle=0.0, facecolor="#9E9E9E",
                       edgecolor="none", linestyle="-", lw=0.8, core_color="#595959",
                       insert_color=None, alpha=1.0, dashed_empty=False, zorder=3):
    """Draw a stylized irregular star-like node/unit icon matching the top panel."""
    # 7-lobed concave organic polygon in unit coords
    base_angles = np.linspace(0, 2 * np.pi, 14, endpoint=False) + angle
    radii = np.array([1.28, 0.56, 0.96, 0.52, 1.34, 0.58, 0.92, 0.50, 1.18, 0.55, 0.98, 0.52, 1.12, 0.54])
    xs = cx + scale * radii * np.cos(base_angles)
    ys = cy + scale * radii * np.sin(base_angles)

    # Build smooth curved closed path using quadratic Bezier control points
    verts = []
    codes = []
    n = len(xs)
    start_x = 0.5 * (xs[-1] + xs[0])
    start_y = 0.5 * (ys[-1] + ys[0])
    verts.append((start_x, start_y))
    codes.append(MplPath.MOVETO)
    for i in range(n):
        nx = xs[(i + 1) % n]
        ny = ys[(i + 1) % n]
        mx = 0.5 * (xs[i] + nx)
        my = 0.5 * (ys[i] + ny)
        verts.append((xs[i], ys[i]))
        codes.append(MplPath.CURVE3)
        verts.append((mx, my))
        codes.append(MplPath.CURVE3)
    verts.append((start_x, start_y))
    codes.append(MplPath.CLOSEPOLY)

    if dashed_empty:
        patch = PathPatch(
            MplPath(verts, codes),
            facecolor="#FFFFFF",
            edgecolor="#9A9A9A",
            linewidth=0.95,
            linestyle=(0, (2.2, 2.0)),
            alpha=0.9,
            zorder=zorder,
        )
        ax.add_patch(patch)
        core = Ellipse(
            (cx, cy), width=scale * 0.62, height=scale * 0.44, angle=np.degrees(angle) + 18,
            facecolor="#FFFCE6", edgecolor=insert_color, linewidth=0.95,
            linestyle=(0, (1.8, 1.5)), alpha=0.95, zorder=zorder + 1,
        )
        ax.add_patch(core)
        return

    patch = PathPatch(
        MplPath(verts, codes),
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        linestyle=linestyle,
        alpha=alpha,
        zorder=zorder,
    )
    ax.add_patch(patch)

    core_fc = insert_color if insert_color is not None else core_color
    core_ec = "#333333" if insert_color is not None else "none"
    core = Ellipse(
        (cx, cy),
        width=scale * 0.60,
        height=scale * 0.40,
        angle=np.degrees(angle) + 22,
        facecolor=core_fc,
        edgecolor=core_ec,
        linewidth=0.45 if insert_color is not None else 0.0,
        zorder=zorder + 1,
    )
    ax.add_patch(core)


def _draw_feature_ring(ax, cx, cy, r, accent_color, lw=2.3, angle_deg=30):
    """Draw a small ring icon representing a library module vector."""
    outer = Circle((cx, cy), r, facecolor="#FFFFFF", edgecolor="#7A7A7A", linewidth=0.75, zorder=4)
    ax.add_patch(outer)
    rad = np.radians(angle_deg)
    # Thick colored arc segment along outer rim
    theta = np.linspace(rad - 0.8, rad + 0.8, 30)
    ax.plot(cx + r * 0.94 * np.cos(theta), cy + r * 0.94 * np.sin(theta),
            color=accent_color, lw=lw, solid_capstyle="butt", zorder=5)


def _sample_blob(rng, center, n, sx, sy, angle_deg=0.0, bend=0.0, skew=0.0):
    """Generate an organic cluster point cloud around center with optional crescent bend."""
    u = rng.normal(0.0, 1.0, n)
    v = rng.normal(0.0, 1.0, n)
    # Slight heavy-tail truncation to avoid isolated stray outliers
    r = np.hypot(u, v)
    keep = r > 2.35
    u[keep] *= 1.85 / r[keep]
    v[keep] *= 1.85 / r[keep]
    x = u * sx
    y = v * sy + bend * (u ** 2 - 0.7) * sy + skew * u * sy
    th = np.radians(angle_deg)
    xr = x * np.cos(th) - y * np.sin(th) + center[0]
    yr = x * np.sin(th) + y * np.cos(th) + center[1]
    return xr, yr


def main():
    rng = np.random.default_rng(755)
    clusters_c, accent_c = _resolve_colors()

    fig = plt.figure(figsize=(10.0, 10.0), facecolor="#FFFFFF")

    # Full-canvas overlay axes in exact normalized coordinates [0, 1] x [0, 1]
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("equal")
    ax.axis("off")

    # Tiny invisible corner anchors to lock exact 1:1 AR under bbox_inches="tight"
    ax.plot([0.002, 0.998], [0.002, 0.998], color="#FFFFFF", alpha=0.004, lw=0.5)

    # =========================================================================
    # BAND 1 (TOP): Workflow Pipeline + Quantitative Interaction Scatter
    # =========================================================================
    ax.text(
        0.50, 0.972, "298 组全局筛选与 222 个基准扰动样本",
        ha="center", va="center", fontsize=16.5, fontweight="bold", color="#111111",
    )

    # Left label: query units
    ax.text(0.036, 0.858, "基准扰动\n样本单元", ha="center", va="center",
            fontsize=9.2, color="#222222", linespacing=1.25)

    # 3 query units cluster
    _draw_organic_unit(ax, 0.116, 0.880, scale=0.020, angle=0.3, facecolor="#949494", core_color="#4E4E4E")
    _draw_organic_unit(ax, 0.095, 0.838, scale=0.021, angle=1.4, facecolor="#9E9E9E", core_color="#535353")
    _draw_organic_unit(ax, 0.140, 0.838, scale=0.019, angle=2.5, facecolor="#8C8C8C", core_color="#4A4A4A")

    # Arrow 1
    ax.add_patch(FancyArrowPatch((0.168, 0.848), (0.214, 0.848),
                                 arrowstyle="-|>,head_length=4.8,head_width=2.8",
                                 color="#222222", lw=1.05))

    # Library rings above arrow 1
    ax.text(0.188, 0.935, "标准特征库\n批量注入", ha="center", va="center",
            fontsize=9.0, color="#222222", linespacing=1.20)
    _draw_feature_ring(ax, 0.187, 0.896, 0.0125, accent_c["ring_blue"], lw=2.3, angle_deg=110)
    _draw_feature_ring(ax, 0.171, 0.875, 0.0125, accent_c["ring_yellow"], lw=2.3, angle_deg=210)
    _draw_feature_ring(ax, 0.203, 0.875, 0.0125, accent_c["ring_red"], lw=2.3, angle_deg=25)

    # Double perturbation pool bracket
    ax.text(0.360, 0.942, "双因子联合池", ha="center", va="center", fontsize=9.3, color="#222222")
    ax.plot([0.232, 0.232, 0.488, 0.488], [0.916, 0.923, 0.923, 0.916], color="#666666", lw=0.75)

    # T0 group
    ax.text(0.278, 0.903, "T0", ha="center", va="center", fontsize=9.4, color="#222222")
    _draw_organic_unit(ax, 0.278, 0.873, scale=0.020, angle=0.5, facecolor="#9A9A9A",
                       insert_color=accent_c["ring_red"])
    _draw_organic_unit(ax, 0.256, 0.830, scale=0.021, angle=1.8, facecolor="#A2A2A2",
                       insert_color=accent_c["ring_yellow"])
    _draw_organic_unit(ax, 0.302, 0.832, scale=0.019, angle=2.9, facecolor="#8E8E8E",
                       insert_color=accent_c["ring_blue"])

    # Arrow 2 (T0 -> End)
    ax.add_patch(FancyArrowPatch((0.335, 0.848), (0.378, 0.848),
                                 arrowstyle="-|>,head_length=4.8,head_width=2.8",
                                 color="#222222", lw=1.05))

    # End group
    ax.text(0.440, 0.903, "终点", ha="center", va="center", fontsize=9.4, color="#222222")
    _draw_organic_unit(ax, 0.440, 0.873, scale=0.020, angle=0.5, facecolor="#9A9A9A",
                       insert_color=accent_c["ring_red"])
    _draw_organic_unit(ax, 0.417, 0.830, scale=0.021, angle=1.8, facecolor="#FFFFFF",
                       insert_color=accent_c["ring_yellow"], dashed_empty=True)
    _draw_organic_unit(ax, 0.464, 0.832, scale=0.019, angle=2.9, facecolor="#8E8E8E",
                       insert_color=accent_c["ring_blue"])

    # Arrow 3 (End -> Abundance trace)
    ax.add_patch(FancyArrowPatch((0.496, 0.848), (0.535, 0.848),
                                 arrowstyle="-|>,head_length=4.8,head_width=2.8",
                                 color="#222222", lw=1.05))

    # Abundance chromatogram trace box
    ax.text(0.614, 0.916, "通道丰度\nT0 与终点对比", ha="center", va="center",
            fontsize=9.1, color="#222222", linespacing=1.22)
    box_x, box_y, box_w, box_h = 0.550, 0.808, 0.128, 0.076
    ax.add_patch(Rectangle((box_x, box_y), box_w, box_h,
                           facecolor="#FAFAFA", edgecolor="#C2C2C2", lw=0.85, zorder=2))
    tx = np.linspace(0.0, 1.0, 420)
    trace_specs = [
        (accent_c["trace_blue"], [0.05, 0.18, 0.36, 0.55, 0.72, 0.90], [0.78, 0.82, 0.68, 0.88, 0.74, 0.60]),
        (accent_c["trace_red"], [0.10, 0.28, 0.46, 0.64, 0.82, 0.95], [0.85, 0.72, 0.82, 0.76, 0.88, 0.62]),
        (accent_c["trace_green"], [0.14, 0.32, 0.50, 0.68, 0.86], [0.64, 0.76, 0.86, 0.68, 0.79]),
        (accent_c["trace_gray"], [0.22, 0.41, 0.60, 0.77], [0.58, 0.72, 0.65, 0.81]),
    ]
    for col, centers, amps in trace_specs:
        y_sig = np.zeros_like(tx)
        for c, a in zip(centers, amps):
            y_sig += a * np.exp(-0.5 * ((tx - c) / 0.014) ** 2)
        y_sig = np.clip(y_sig, 0.0, 0.92)
        ax.plot(box_x + 0.004 + tx * (box_w - 0.008),
                box_y + 0.004 + y_sig * (box_h - 0.010),
                color=col, lw=0.82, alpha=0.92, zorder=3)

    # Arrow 4 (Trace -> Scatter)
    ax.text(0.726, 0.882, "归一化与\n综合评分", ha="center", va="center",
            fontsize=8.9, color="#222222", linespacing=1.20)
    ax.add_patch(FancyArrowPatch((0.696, 0.848), (0.752, 0.848),
                                 arrowstyle="-|>,head_length=4.8,head_width=2.8",
                                 color="#222222", lw=1.05))
    ax.text(0.726, 0.822, "CI 得分", ha="center", va="center", fontsize=9.1, color="#222222")

    # Top-right quantitative interaction scatter plot
    ax_qgi = fig.add_axes([0.826, 0.792, 0.148, 0.128])
    ax_qgi.set_facecolor("#FFFFFF")
    ax_qgi.spines["top"].set_visible(False)
    ax_qgi.spines["right"].set_visible(False)
    ax_qgi.spines["left"].set_color("#333333")
    ax_qgi.spines["bottom"].set_color("#333333")
    ax_qgi.spines["left"].set_linewidth(0.9)
    ax_qgi.spines["bottom"].set_linewidth(0.9)
    ax_qgi.set_xticks([])
    ax_qgi.set_yticks([])

    ax_qgi.plot([0.08, 0.92], [0.08, 0.92], color="#BCBCBC", lw=0.9, zorder=1)
    # Positive (above diagonal)
    xp = rng.uniform(0.14, 0.82, 34)
    dp = rng.uniform(0.06, 0.34, 34)
    yp = np.clip(xp + dp, 0.12, 0.94)
    sp = 10.0 + (yp - xp) * 140.0
    ax_qgi.scatter(xp, yp, s=sp, color=accent_c["pos"], edgecolors="#9E850D", linewidths=0.35, zorder=3)

    # Negative (below diagonal)
    xn = rng.uniform(0.22, 0.92, 32)
    dn = rng.uniform(0.07, 0.36, 32)
    yn = np.clip(xn - dn, 0.08, 0.88)
    sn = 10.0 + (xn - yn) * 135.0
    ax_qgi.scatter(xn, yn, s=sn, color=accent_c["neg"], edgecolors="#10275E", linewidths=0.35, zorder=3)

    ax_qgi.set_xlim(0.0, 1.0)
    ax_qgi.set_ylim(0.0, 1.0)
    ax_qgi.set_ylabel("双因子响应度", fontsize=8.8, color="#222222", labelpad=4)
    ax_qgi.set_xlabel("单因子响应度\n（基准对照）", fontsize=8.6, color="#222222", labelpad=4)
    ax_qgi.set_title("定量协同效应评估矩阵", fontsize=9.0, color="#222222", pad=6)

    # Clean compact legend in lower right corner of top scatter
    leg_handles = [
        plt.Line2D([0], [0], marker="o", color="w", label="负向协同",
                   markerfacecolor=accent_c["neg"], markersize=5.2),
        plt.Line2D([0], [0], marker="o", color="w", label="正向协同",
                   markerfacecolor=accent_c["pos"], markersize=5.2),
    ]
    ax_qgi.legend(handles=leg_handles, loc="lower right", frameon=False,
                  fontsize=7.3, handletextpad=0.2, borderaxespad=0.15, labelspacing=0.22)

    # =========================================================================
    # BAND 2 (MIDDLE): Dense Similarity Network (~3,800 nodes) inside Circle
    # =========================================================================
    ax.text(
        0.50, 0.720, "基准耦合特征相似性网络（约 3,800 节点）",
        ha="center", va="center", fontsize=15.8, fontweight="bold", color="#111111",
    )

    net_cx, net_cy, net_r = 0.494, 0.496, 0.184
    dashed_circle = Circle(
        (net_cx, net_cy), net_r,
        facecolor="#FFFFFF", edgecolor="#7E7E7E",
        linewidth=0.85, linestyle=(0, (1.6, 1.8)), zorder=1,
    )
    ax.add_patch(dashed_circle)

    # Define 22 cohesive organic sub-clusters mimicking the Cell network galaxy (~3,800 dots)
    # (color_key, (dx, dy), n_pts, sx, sy, angle_deg, bend, skew, point_size)
    cluster_defs = [
        # Outer ring clusters
        ("decay",    (-0.028,  0.095), 220, 0.015, 0.024,  18,  0.12,  0.05, 3.0),
        ("sync",     ( 0.018,  0.112), 270, 0.017, 0.032,  -8, -0.06,  0.08, 3.0),
        ("cycle",    ( 0.082,  0.072), 210, 0.020, 0.017,  30,  0.15, -0.05, 3.0),
        ("hier",     ( 0.095,  0.044), 195, 0.018, 0.017, -20, -0.10,  0.04, 3.0),
        ("iface",    ( 0.130,  0.034), 115, 0.013, 0.012,  10,  0.00,  0.00, 3.1),
        ("stream",   ( 0.122,  0.005), 110, 0.012, 0.011, -15,  0.05,  0.00, 3.1),
        ("skeleton", ( 0.074, -0.022), 185, 0.017, 0.018,  25, -0.12,  0.06, 3.0),
        ("sense",    ( 0.076, -0.068), 210, 0.016, 0.022, -22,  0.10, -0.05, 3.0),
        ("boundary", ( 0.038, -0.124), 115, 0.013, 0.011,  18,  0.00,  0.04, 3.1),
        ("packet",   ( 0.015, -0.095), 255, 0.021, 0.019,  35,  0.08,  0.05, 3.0),
        ("lowproto", (-0.018, -0.118), 160, 0.017, 0.014,  28, -0.10,  0.06, 3.0),
        ("capture",  (-0.008, -0.030), 220, 0.019, 0.017,  12,  0.05, -0.04, 2.9),
        ("fold",     (-0.098, -0.036), 310, 0.024, 0.024, -18,  0.10,  0.05, 3.0),
        ("parallel", (-0.128, -0.002), 180, 0.016, 0.017,  15, -0.06,  0.00, 3.0),
        ("balance",  (-0.115,  0.035), 240, 0.023, 0.017,  24,  0.14,  0.04, 3.0),
        ("scale",    (-0.082,  0.056), 145, 0.015, 0.013, -12,  0.00,  0.00, 3.0),
        ("repair",   (-0.070,  0.088), 215, 0.020, 0.017,  22, -0.14, -0.05, 3.0),
        # Inner unlabeled core lobes (create authentic high-density center)
        ("core_peri",   ( 0.004,  0.042), 190, 0.018, 0.018,  10,  0.00,  0.00, 2.8),
        ("core_sky",    ( 0.044,  0.018), 165, 0.017, 0.018, -28,  0.06,  0.04, 2.8),
        ("core_orange", ( 0.030, -0.038), 140, 0.014, 0.013,  18,  0.00,  0.00, 2.9),
        ("core_orchid", (-0.025,  0.002), 130, 0.015, 0.013,  -8,  0.05,  0.00, 2.8),
        ("core_lime",   (-0.095,  0.010), 120, 0.016, 0.012,  35,  0.00,  0.00, 2.8),
    ]

    cluster_centers = {}
    for key, (dx, dy), n_pts, sx, sy, ang, bend, skew, psz in cluster_defs:
        cx_i = net_cx + dx
        cy_i = net_cy + dy
        cluster_centers[key] = (cx_i, cy_i)
        px, py = _sample_blob(rng, (cx_i, cy_i), n_pts, sx, sy, ang, bend, skew)
        # Keep strictly inside the dashed boundary circle
        dist = np.hypot(px - net_cx, py - net_cy)
        outside = dist > (net_r - 0.008)
        if np.any(outside):
            scale_in = (net_r - 0.008) / dist[outside]
            px[outside] = net_cx + (px[outside] - net_cx) * scale_in
            py[outside] = net_cy + (py[outside] - net_cy) * scale_in
        ax.scatter(px, py, s=psz, color=clusters_c[key], edgecolors="none", alpha=0.92, zorder=3)

    # Light subtle intra-core halo scatter around dashed edge to soften organic texture
    halo_th = rng.uniform(0, 2 * np.pi, 110)
    halo_r = rng.normal(0.065, 0.035, 110)
    hx = net_cx + halo_r * np.cos(halo_th)
    hy = net_cy + halo_r * np.sin(halo_th)
    ax.scatter(hx, hy, s=1.8, color=clusters_c["core_peri"], edgecolors="none", alpha=0.45, zorder=2)

    # 17 external desensitized labels with clean thin leader lines (zero overlap)
    # Format: (cluster_key, label_text, (tx, ty), ha, va, anchor_offset)
    label_specs = [
        # Left side (top to bottom)
        ("decay",    "缓冲衰减与冗余回收",    (0.415, 0.678), "right", "center", (-0.005,  0.008)),
        ("repair",   "状态校验与容错修复",    (0.372, 0.642), "right", "center", (-0.010,  0.004)),
        ("scale",    "规模弹性扩容",          (0.330, 0.598), "right", "center", (-0.010,  0.004)),
        ("balance",  "资源调度均衡",          (0.312, 0.556), "right", "center", (-0.012,  0.002)),
        ("parallel", "高耗能运算与并行",      (0.296, 0.510), "right", "center", (-0.010,  0.000)),
        ("fold",     "格式归一化与\n状态折叠", (0.304, 0.448), "right", "center", (-0.014, -0.002)),
        ("capture",  "外围捕获与\n端到端接入", (0.340, 0.378), "right", "center", (-0.014, -0.006)),
        ("lowproto", "低层协议与\n载荷封装",   (0.422, 0.318), "center", "top",   (-0.004, -0.008)),
        # Bottom
        ("packet",   "微包路由转发",          (0.506, 0.306), "center", "top",   ( 0.002, -0.012)),
        ("boundary", "核心边界\n信道传输",    (0.598, 0.320), "center", "top",   ( 0.004, -0.008)),
        # Right side (bottom to top)
        ("sense",    "负载感知与\n分级缓存分拣", (0.648, 0.382), "left", "center", ( 0.010, -0.006)),
        ("skeleton", "骨架耦合、黏附\n与动态迁移", (0.678, 0.448), "left", "center", ( 0.010, -0.004)),
        ("stream",   "序列流预处理",          (0.684, 0.508), "left", "center", ( 0.010,  0.000)),
        ("iface",    "接口协议封装",          (0.676, 0.556), "left", "center", ( 0.010,  0.002)),
        ("hier",     "指令映射与\n层级编排",   (0.654, 0.606), "left", "center", ( 0.012,  0.004)),
        ("cycle",    "周期调度演进",          (0.616, 0.650), "left", "center", ( 0.010,  0.006)),
        ("sync",     "核心同步与拓扑动态",    (0.530, 0.680), "left", "center", ( 0.004,  0.014)),
    ]

    for key, text, (tx, ty), ha, va, (ox, oy) in label_specs:
        cx_i, cy_i = cluster_centers[key]
        tx_target = cx_i + ox
        ty_target = cy_i + oy
        # Leader line start just outside the text edge
        lx = tx + (0.006 if ha == "right" else (-0.006 if ha == "left" else 0.0))
        ly = ty + (0.005 if va == "top" else 0.0)
        ax.plot([lx, tx_target], [ly, ty_target], color="#787878", lw=0.65, alpha=0.85, zorder=2)
        ax.text(tx, ty, text, ha=ha, va=va, fontsize=8.8, color="#262626", linespacing=1.18, zorder=5)

    # =========================================================================
    # BAND 3 (BOTTOM): Hidden Dependency Scatter Plots & Curved Arc Diagrams
    # =========================================================================
    ax.text(
        0.50, 0.252, "基准耦合网络揭示系统级隐藏依赖关系",
        ha="center", va="center", fontsize=15.6, fontweight="bold", color="#111111",
    )

    def _draw_ed_scatter(rect, title_txt, pair_txt, ylabel_txt, xlabel_txt,
                         dot_color, edge_color, positive=False):
        sax = fig.add_axes(rect)
        sax.set_facecolor("#FFFFFF")
        sax.spines["top"].set_visible(False)
        sax.spines["right"].set_visible(False)
        sax.spines["left"].set_visible(False)
        sax.spines["bottom"].set_visible(False)
        sax.set_xticks([])
        sax.set_yticks([])
        sax.set_xlim(0.0, 1.0)
        sax.set_ylim(0.0, 1.0)

        # Draw crisp L-shaped axes with arrowheads
        sax.annotate("", xy=(0.0, 1.0), xytext=(0.0, 0.0),
                     arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.28",
                                     color="#222222", lw=0.95), annotation_clip=False)
        sax.annotate("", xy=(1.0, 0.0), xytext=(0.0, 0.0),
                     arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.28",
                                     color="#222222", lw=0.95), annotation_clip=False)

        x = np.linspace(0.18, 0.78, 30) + rng.normal(0.0, 0.032, 30)
        x = np.clip(x, 0.14, 0.84)
        if positive:
            y = 0.14 + 0.80 * x + rng.normal(0.0, 0.095, 30)
            lx_line = np.array([0.06, 0.90])
            ly_line = np.array([0.08, 0.88])
        else:
            y = 0.88 - 0.82 * x + rng.normal(0.0, 0.095, 30)
            lx_line = np.array([0.08, 0.88])
            ly_line = np.array([0.87, 0.07])
        y = np.clip(y, 0.14, 0.88)

        sax.plot(lx_line, ly_line, color="#222222", linestyle=(0, (1.8, 1.6)), lw=1.05, zorder=2)
        sax.scatter(x, y, s=56, color=dot_color, edgecolors=edge_color, linewidths=0.45,
                    alpha=0.88, zorder=3)

        sax.set_ylabel(ylabel_txt, fontsize=9.2, color="#222222", labelpad=5)
        sax.set_xlabel(xlabel_txt, fontsize=9.2, color="#222222", labelpad=5)

        # Inline bottom legend
        leg = [plt.Line2D([0], [0], marker="o", color="w", label="观测样本",
                          markerfacecolor=dot_color, markeredgecolor=edge_color,
                          markeredgewidth=0.4, markersize=6.0)]
        leg_x = 0.92 if positive else 0.72
        sax.legend(handles=leg, loc="lower right", bbox_to_anchor=(leg_x, 0.01),
                   frameon=False, fontsize=8.0, handletextpad=0.2, borderaxespad=0.1)

        # Title + double-arrow node-pair header above the scatter
        cx_fig = rect[0] + rect[2] * 0.50
        y_top = rect[1] + rect[3]
        ax.text(cx_fig, y_top + 0.036, title_txt, ha="center", va="center",
                fontsize=9.3, color="#1F1F1F")
        ax.annotate("", xy=(rect[0] + rect[2], y_top + 0.019),
                    xytext=(rect[0], y_top + 0.019),
                    arrowprops=dict(arrowstyle="<->", color="#444444", lw=0.75,
                                    shrinkA=0, shrinkB=0))
        ax.text(cx_fig, y_top + 0.008, pair_txt, ha="center", va="center",
                fontsize=8.9, color="#262626")

    # Left scatter (Negative ED)
    _draw_ed_scatter(
        [0.056, 0.030, 0.200, 0.160],
        "负向状态依赖（ED）", "节点对 A-B",
        "节点 B 活性指标", "节点 A 响应度",
        accent_c["ed_neg"], "#357FA8", positive=False,
    )

    # Right scatter (Positive ED)
    _draw_ed_scatter(
        [0.585, 0.030, 0.200, 0.160],
        "正向状态依赖（ED）", "节点对 C-D",
        "节点 D 活性指标", "节点 C 响应度",
        accent_c["ed_pos"], "#8F2A7A", positive=True,
    )

    # Helper for curved arc node-pair diagrams
    def _draw_arc_diagram(cx, cy, n_left, n_right, top_color, bot_color,
                          top_label, bot_title, bot_sub):
        r_node = 0.025
        lx, rx = cx - 0.052, cx + 0.052
        # Top curved arc (upward)
        top_arc = FancyArrowPatch(
            (lx + 0.004, cy + r_node - 0.004), (rx - 0.004, cy + r_node - 0.004),
            connectionstyle="arc3,rad=-0.52",
            arrowstyle="-", color=top_color, lw=3.2, capstyle="round", zorder=2,
        )
        ax.add_patch(top_arc)
        # Bottom curved arc (downward)
        bot_arc = FancyArrowPatch(
            (lx + 0.004, cy - r_node + 0.004), (rx - 0.004, cy - r_node + 0.004),
            connectionstyle="arc3,rad=0.52",
            arrowstyle="-", color=bot_color, lw=3.2, capstyle="round", zorder=2,
        )
        ax.add_patch(bot_arc)

        # Nodes
        for nx, txt in ((lx, n_left), (rx, n_right)):
            ax.add_patch(Circle((nx, cy), r_node, facecolor="#EAEAEA",
                                edgecolor="#DCDCDC", lw=0.7, zorder=4))
            ax.text(nx, cy, txt, ha="center", va="center",
                    fontsize=12.5, fontweight="bold", color="#222222", zorder=5)

        ax.text(cx, cy + 0.056, top_label, ha="center", va="center",
                fontsize=9.1, fontweight="bold", color="#1A1A1A")
        ax.text(cx, cy - 0.055, bot_title, ha="center", va="center",
                fontsize=9.1, fontweight="bold", color="#1A1A1A")
        ax.text(cx, cy - 0.075, bot_sub, ha="center", va="center",
                fontsize=8.6, color="#2C2C2C")

    _draw_arc_diagram(
        0.372, 0.114, "A", "B",
        accent_c["ed_neg"], accent_c["pos"],
        "负向依赖 (ED)", "正向耦合 (+CI)", "如：协同补偿效应",
    )

    _draw_arc_diagram(
        0.892, 0.114, "C", "D",
        accent_c["ed_pos"], accent_c["neg"],
        "正向依赖 (ED)", "负向耦合 (-CI)", "如：双重失效风险",
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
