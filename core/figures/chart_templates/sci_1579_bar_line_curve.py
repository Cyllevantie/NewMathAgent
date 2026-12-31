"""Standalone 1:1 matplotlib replication of d09134 (Chinese-localized & domain-desensitized).

Layout: Nature-style multi-panel experimental timeline, response curves, and bar+scatter
statistical comparisons (panels a-j).
"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyArrowPatch, Circle, Arc, PathPatch
from matplotlib.path import Path as MplPath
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
    has_theme = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if has_theme:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        c_g2 = pal[0]
        c_g1_edge = pal[1]
        c_g1_fill = pal[2] if len(pal) > 2 else "#E8EEF5"
        c_bar1 = pal[1]
        c_bar2 = pal[0]
        c_line1 = pal[1]
        c_line2 = pal[0]
        c_drop = pal[0]
        bar_alpha = 0.52
        return {
            "themed": True,
            "g1_fill": c_g1_fill,
            "g1_edge": c_g1_edge,
            "g2_fill": c_g2,
            "g2_edge": "#1A1A1A",
            "bar1_fill": c_bar1,
            "bar2_fill": c_bar2,
            "bar_alpha": bar_alpha,
            "line1": c_line1,
            "line2": c_line2,
            "drop": c_drop,
            "rule": pal[1],
            "icon_accent": pal[0],
        }
    return {
        "themed": False,
        "g1_fill": "#FFFFFF",
        "g1_edge": "#1A1A1A",
        "g2_fill": "#F04240",
        "g2_edge": "#1A1A1A",
        "bar1_fill": "#CCCCCC",
        "bar2_fill": "#CCCCCC",
        "bar_alpha": 1.0,
        "line1": "#111111",
        "line2": "#111111",
        "drop": "#C6282B",
        "rule": "#222222",
        "icon_accent": "#222222",
    }


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))


def _tint_color(c, white_mix=0.55):
    try:
        r, g, b = _hex_to_rgb(c)
    except Exception:
        return c
    r = r * (1.0 - white_mix) + white_mix
    g = g * (1.0 - white_mix) + white_mix
    b = b * (1.0 - white_mix) + white_mix
    return (r, g, b)


def _draw_unit_icon(ax, cx, cy, scale=1.0, stroke="#1A1A1A", accent="#1A1A1A"):
    """Draw a minimal geometric test-unit schematic icon (domain-desensitized)."""
    lw = 1.05
    # Two top circular sensor pods (symmetric, matching compact silhouette)
    ear_dx = 0.0175 * scale
    ear_dy = 0.020 * scale
    ear_r = 0.0105 * scale
    for sgn in (-1, 1):
        ax.add_patch(
            Circle(
                (cx + sgn * ear_dx, cy + ear_dy),
                radius=ear_r,
                facecolor="#FFFFFF",
                edgecolor=stroke,
                linewidth=lw,
                zorder=5,
                transform=ax.transAxes,
            )
        )
        ax.add_patch(
            Circle(
                (cx + sgn * ear_dx, cy + ear_dy),
                radius=ear_r * 0.48,
                facecolor=_tint_color(accent, 0.72),
                edgecolor="none",
                zorder=5.5,
                transform=ax.transAxes,
            )
        )
    # Main rounded-teardrop chassis body
    body_pts = [
        (cx - 0.016 * scale, cy + 0.014 * scale),
        (cx, cy + 0.022 * scale),
        (cx + 0.016 * scale, cy + 0.014 * scale),
        (cx + 0.020 * scale, cy - 0.004 * scale),
        (cx + 0.010 * scale, cy - 0.022 * scale),
        (cx, cy - 0.026 * scale),
        (cx - 0.010 * scale, cy - 0.022 * scale),
        (cx - 0.020 * scale, cy - 0.004 * scale),
        (cx - 0.016 * scale, cy + 0.014 * scale),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.CURVE3,
    ]
    patch = PathPatch(
        MplPath(body_pts, codes),
        facecolor="#FFFFFF",
        edgecolor=stroke,
        linewidth=lw,
        zorder=6,
        transform=ax.transAxes,
    )
    ax.add_patch(patch)
    # Two small indicator dots (symmetric eyes/LEDs)
    for sgn in (-1, 1):
        ax.add_patch(
            Circle(
                (cx + sgn * 0.0075 * scale, cy - 0.001 * scale),
                radius=0.0022 * scale,
                facecolor=accent,
                edgecolor="none",
                zorder=7,
                transform=ax.transAxes,
            )
        )
    # Lower probe tip
    ax.add_patch(
        Circle(
            (cx, cy - 0.021 * scale),
            radius=0.0026 * scale,
            facecolor=stroke,
            edgecolor="none",
            zorder=7,
            transform=ax.transAxes,
        )
    )
    # Subtle side calibration ticks (3 per side)
    for sgn in (-1, 1):
        for ang, dy in ((0.18, -0.011), (0.0, -0.015), (-0.18, -0.019)):
            x0 = cx + sgn * 0.008 * scale
            y0 = cy + dy * scale
            x1 = cx + sgn * 0.022 * scale
            y1 = cy + (dy + ang * 0.012) * scale
            ax.plot(
                [x0, x1],
                [y0, y1],
                color=stroke,
                linewidth=0.75,
                zorder=6.5,
                transform=ax.transAxes,
            )


def _draw_droplet_icon(ax, cx, cy, scale=1.0, fill="#C6282B", stroke="#7A181A"):
    """Draw a sleek sampling droplet/probe icon."""
    pts = [
        (cx, cy + 0.036 * scale),
        (cx + 0.019 * scale, cy + 0.006 * scale),
        (cx + 0.017 * scale, cy - 0.020 * scale),
        (cx, cy - 0.026 * scale),
        (cx - 0.017 * scale, cy - 0.020 * scale),
        (cx - 0.019 * scale, cy + 0.006 * scale),
        (cx, cy + 0.036 * scale),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.CURVE3,
    ]
    ax.add_patch(
        PathPatch(
            MplPath(pts, codes),
            facecolor=fill,
            edgecolor=stroke,
            linewidth=0.6,
            zorder=6,
            transform=ax.transAxes,
        )
    )
    # Soft inner highlight
    ax.add_patch(
        Circle(
            (cx - 0.005 * scale, cy - 0.004 * scale),
            radius=0.0045 * scale,
            facecolor=_tint_color(fill, 0.55),
            edgecolor="none",
            zorder=6.5,
            transform=ax.transAxes,
        )
    )


def _beeswarm_x(values, center, max_half_w=0.28, y_span=1.0, marker_y_frac=0.075, seed=0):
    """Deterministic compact beeswarm horizontal offsets for scatter overlay."""
    vals = np.asarray(values, dtype=float)
    n = len(vals)
    if n == 0:
        return np.array([])
    order = np.argsort(vals)
    xs = np.zeros(n, dtype=float)
    y_tol = y_span * marker_y_frac
    step = 0.088
    placed = []  # (x_off, y_val)
    for idx in order:
        yv = vals[idx]
        # Candidate horizontal offsets sorted by closeness to center
        cands = [0.0]
        for k in range(1, 10):
            off = k * step
            if off > max_half_w + 1e-6:
                break
            cands.append(off if (k + seed + idx) % 2 == 0 else -off)
            cands.append(-off if (k + seed + idx) % 2 == 0 else off)
        chosen = 0.0
        best_score = 1e9
        for c in cands:
            conflict = False
            min_dist = 1e9
            for px, py in placed:
                dy = abs(yv - py) / max(y_tol, 1e-9)
                dx = abs(c - px) / max(step, 1e-9)
                if dy < 1.0 and dx < 0.92:
                    conflict = True
                d = (dy * dy + dx * dx) ** 0.5
                if d < min_dist:
                    min_dist = d
            if not conflict:
                chosen = c
                break
            if min_dist > -best_score:
                best_score = -min_dist
                chosen = c
        xs[idx] = center + np.clip(chosen, -max_half_w, max_half_w)
        placed.append((xs[idx] - center, yv))
    return xs


def _style_clean_axes(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["bottom"].set_color("#1A1A1A")
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=3.5,
        width=0.8,
        labelsize=8.0,
        colors="#1A1A1A",
        pad=3.0,
    )


def _plot_time_curve(
    ax,
    times,
    m1,
    sd1,
    m2,
    sd2,
    colors,
    ylim,
    yticks,
    xlim,
    xticks,
    ylabel=None,
    xlabel="时间 (min)",
    title=None,
    marker_size=6.8,
):
    _style_clean_axes(ax)
    # Dotted baseline at y = 0
    ax.plot(
        [0, max(times) + 2],
        [0, 0],
        color="#111111",
        linestyle=(0, (0.35, 2.2)),
        linewidth=2.0,
        dash_capstyle="round",
        solid_capstyle="round",
        zorder=1,
    )
    # Group 1 (baseline, white circle)
    ax.errorbar(
        times,
        m1,
        yerr=sd1,
        color=colors["line1"],
        linewidth=1.15,
        elinewidth=0.85,
        capsize=3.0,
        capthick=0.85,
        zorder=3,
        linestyle="-",
    )
    ax.scatter(
        times,
        m1,
        s=marker_size**2,
        facecolor=colors["g1_fill"],
        edgecolor=colors["g1_edge"],
        linewidth=0.95,
        zorder=4,
    )
    # Group 2 (composite, red circle)
    ax.errorbar(
        times,
        m2,
        yerr=sd2,
        color=colors["line2"],
        linewidth=1.15,
        elinewidth=0.85,
        capsize=3.0,
        capthick=0.85,
        zorder=3.2,
        linestyle="-",
    )
    ax.scatter(
        times,
        m2,
        s=marker_size**2,
        facecolor=colors["g2_fill"],
        edgecolor=colors["g2_edge"],
        linewidth=0.95,
        zorder=4.2,
    )
    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    ax.set_xticks(xticks)
    ax.set_yticks(yticks)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=8.5, labelpad=4.0, color="#1A1A1A")
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=8.5, labelpad=4.0, color="#1A1A1A")
    if title:
        ax.text(
            0.35,
            1.09,
            title,
            transform=ax.transAxes,
            ha="center",
            va="bottom",
            fontsize=8.6,
            color="#1A1A1A",
        )


def _plot_bar_scatter(
    ax,
    v1,
    v2,
    colors,
    ylim,
    yticks,
    pval_text,
    bracket_y,
    leg1_y,
    leg2_y,
    ylabel=None,
    xlabel=None,
    seed=1,
    bar_width=0.62,
    dot_size=28,
):
    _style_clean_axes(ax)
    v1 = np.asarray(v1, dtype=float)
    v2 = np.asarray(v2, dtype=float)
    m1, sd1 = float(np.mean(v1)), float(np.std(v1, ddof=1))
    m2, sd2 = float(np.mean(v2)), float(np.std(v2, ddof=1))

    x1, x2 = 0.0, 1.0
    b1_fc = _tint_color(colors["bar1_fill"], 0.42) if colors["themed"] else colors["bar1_fill"]
    b2_fc = _tint_color(colors["bar2_fill"], 0.42) if colors["themed"] else colors["bar2_fill"]

    ax.bar(
        [x1, x2],
        [m1, m2],
        width=bar_width,
        color=[b1_fc, b2_fc],
        edgecolor="#1A1A1A",
        linewidth=0.95,
        zorder=2,
    )
    # SD error bars (upper and lower, clamped at 0 for lower cap visualization)
    for xp, mv, sdv in ((x1, m1, sd1), (x2, m2, sd2)):
        lo = max(0.0, mv - sdv)
        hi = mv + sdv
        ax.plot([xp, xp], [lo, hi], color="#1A1A1A", linewidth=0.95, zorder=3)
        cap_w = 0.16
        ax.plot([xp - cap_w, xp + cap_w], [hi, hi], color="#1A1A1A", linewidth=0.95, zorder=3)
        if mv - sdv >= 0.02 * (ylim[1] - ylim[0]):
            ax.plot([xp - cap_w, xp + cap_w], [lo, lo], color="#1A1A1A", linewidth=0.95, zorder=3)

    yspan = ylim[1] - ylim[0]
    xs1 = _beeswarm_x(v1, x1, max_half_w=0.255, y_span=yspan, marker_y_frac=0.056, seed=seed)
    xs2 = _beeswarm_x(v2, x2, max_half_w=0.255, y_span=yspan, marker_y_frac=0.056, seed=seed + 7)
    ax.scatter(
        xs1,
        v1,
        s=dot_size,
        facecolor=colors["g1_fill"],
        edgecolor=colors["g1_edge"],
        linewidth=0.85,
        zorder=4,
    )
    ax.scatter(
        xs2,
        v2,
        s=dot_size,
        facecolor=colors["g2_fill"],
        edgecolor=colors["g2_edge"],
        linewidth=0.85,
        zorder=4.2,
    )

    # Significance bracket
    ax.plot(
        [x1, x1, x2, x2],
        [leg1_y, bracket_y, bracket_y, leg2_y],
        color="#222222",
        linewidth=0.7,
        solid_capstyle="projecting",
        zorder=1.5,
    )
    ax.text(
        0.5 * (x1 + x2),
        bracket_y + 0.025 * yspan,
        pval_text,
        ha="center",
        va="bottom",
        fontsize=7.8,
        color="#1A1A1A",
    )

    ax.set_xlim(-0.56, 1.56)
    ax.set_ylim(ylim)
    ax.set_yticks(yticks)
    ax.set_xticks([])
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=8.5, labelpad=3.5, color="#1A1A1A")
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=8.4, labelpad=7.0, color="#1A1A1A")


def _draw_panel_a(fig, colors):
    ax = fig.add_axes([0.012, 0.675, 0.478, 0.305])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Legend dots (top-center)
    leg_x = 0.415
    ax.add_patch(
        Circle(
            (leg_x, 0.875),
            radius=0.016,
            facecolor=colors["g1_fill"],
            edgecolor=colors["g1_edge"],
            linewidth=1.0,
            transform=ax.transAxes,
        )
    )
    ax.text(
        leg_x + 0.028,
        0.875,
        "基准组 (标准型)",
        fontsize=8.6,
        va="center",
        ha="left",
        color="#1A1A1A",
        transform=ax.transAxes,
    )
    ax.add_patch(
        Circle(
            (leg_x, 0.805),
            radius=0.016,
            facecolor=colors["g2_fill"],
            edgecolor=colors["g2_edge"],
            linewidth=1.0,
            transform=ax.transAxes,
        )
    )
    ax.text(
        leg_x + 0.028,
        0.805,
        "实验组 (复合型)",
        fontsize=8.6,
        va="center",
        ha="left",
        color="#1A1A1A",
        transform=ax.transAxes,
    )

    # Compact test-unit icon on left of timeline
    _draw_unit_icon(
        ax, 0.345, 0.680, scale=2.45, stroke="#1A1A1A", accent=colors["icon_accent"]
    )

    # Timeline arrow
    y_line = 0.605
    arrow = FancyArrowPatch(
        (0.420, y_line),
        (0.955, y_line),
        arrowstyle="-|>,head_length=5,head_width=2.8",
        color="#1A1A1A",
        linewidth=0.95,
        transform=ax.transAxes,
        zorder=3,
    )
    ax.add_patch(arrow)

    # Vertical ticks & labels on timeline
    x_d0, x_d7, x_d12, x_d14 = 0.460, 0.665, 0.840, 0.892
    for xp, lbl in ((x_d0, "第 0 天"), (x_d7, "第 7 天"), (x_d14, "第 14 天")):
        ax.plot([xp, xp], [y_line, y_line - 0.115], color="#1A1A1A", linewidth=0.85, transform=ax.transAxes)
        ax.text(
            xp,
            y_line + 0.032,
            lbl,
            fontsize=8.3,
            ha="center",
            va="bottom",
            color="#1A1A1A",
            transform=ax.transAxes,
        )

    # Sample collection tick (Day 12) going UP to droplet
    ax.plot([x_d12, x_d12], [y_line - 0.022, y_line + 0.095], color="#1A1A1A", linewidth=0.85, transform=ax.transAxes)
    ax.text(
        x_d12,
        y_line - 0.048,
        "第 12 天",
        fontsize=8.0,
        ha="center",
        va="top",
        color="#1A1A1A",
        transform=ax.transAxes,
    )
    _draw_droplet_icon(
        ax,
        x_d12,
        y_line + 0.130,
        scale=1.25,
        fill=colors["drop"],
        stroke="#5A1A1C" if not colors["themed"] else "#1A1A1A",
    )
    ax.text(
        x_d12,
        y_line + 0.215,
        "样本采集",
        fontsize=8.4,
        ha="center",
        va="bottom",
        color="#1A1A1A",
        transform=ax.transAxes,
    )

    # Table headers below timeline
    y_hdr = 0.425
    ax.text(0.205, y_hdr, "预处理通道:", fontsize=8.4, ha="center", va="center", color="#1A1A1A", transform=ax.transAxes)
    ax.text(x_d0, y_hdr, "触发剂 + 助剂:", fontsize=8.4, ha="center", va="center", color="#1A1A1A", transform=ax.transAxes)
    ax.text(x_d7, y_hdr, "触发剂 + 助剂:", fontsize=8.4, ha="center", va="center", color="#1A1A1A", transform=ax.transAxes)
    ax.text(x_d14, y_hdr, "触发剂\n主加载", fontsize=8.2, ha="center", va="center", linespacing=1.22, color="#1A1A1A", transform=ax.transAxes)

    rows = [
        ("通道 I (内部注入)", "助剂 A", "助剂 A"),
        ("通道 II (顶部输入)", "助剂 B", "助剂 B"),
        ("通道 III (表层施加)", "助剂 C", "助剂 C"),
    ]
    for i, (rname, a1, a2) in enumerate(rows):
        yr = 0.265 - i * 0.088
        ax.text(0.205, yr, rname, fontsize=8.3, ha="center", va="center", color="#1A1A1A", transform=ax.transAxes)
        ax.text(x_d0, yr, a1, fontsize=8.3, ha="center", va="center", color="#1A1A1A", transform=ax.transAxes)
        ax.text(x_d7, yr, a2, fontsize=8.3, ha="center", va="center", color="#1A1A1A", transform=ax.transAxes)


def _draw_panel_e(fig, colors):
    ax = fig.add_axes([0.008, 0.045, 0.165, 0.245])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    _draw_unit_icon(
        ax, 0.19, 0.72, scale=4.2, stroke="#1A1A1A", accent=colors["icon_accent"]
    )

    lx = 0.435
    ax.add_patch(
        Circle(
            (lx, 0.785),
            radius=0.036,
            facecolor=colors["g1_fill"],
            edgecolor=colors["g1_edge"],
            linewidth=1.0,
            transform=ax.transAxes,
        )
    )
    ax.text(
        lx + 0.068,
        0.785,
        "基准组\n(标准型)",
        fontsize=7.3,
        ha="left",
        va="center",
        linespacing=1.15,
        color="#1A1A1A",
        transform=ax.transAxes,
    )
    ax.add_patch(
        Circle(
            (lx, 0.615),
            radius=0.036,
            facecolor=colors["g2_fill"],
            edgecolor=colors["g2_edge"],
            linewidth=1.0,
            transform=ax.transAxes,
        )
    )
    ax.text(
        lx + 0.068,
        0.615,
        "实验组\n(复合型)",
        fontsize=7.3,
        ha="left",
        va="center",
        linespacing=1.15,
        color="#1A1A1A",
        transform=ax.transAxes,
    )

    # Timeline arrow
    y_line = 0.27
    arrow = FancyArrowPatch(
        (0.05, y_line),
        (0.84, y_line),
        arrowstyle="-|>,head_length=5,head_width=2.8",
        color="#1A1A1A",
        linewidth=0.95,
        transform=ax.transAxes,
    )
    ax.add_patch(arrow)

    x_t1, x_t0 = 0.44, 0.60
    ax.plot([x_t1, x_t1], [y_line, y_line + 0.14], color="#1A1A1A", linewidth=0.85, transform=ax.transAxes)
    ax.text(
        x_t1,
        y_line + 0.165,
        "预置 20 $\\mu$g 因子 A",
        fontsize=7.4,
        ha="center",
        va="bottom",
        color="#1A1A1A",
        transform=ax.transAxes,
    )
    ax.text(
        x_t1,
        y_line - 0.032,
        "第 1 天",
        fontsize=7.3,
        ha="center",
        va="top",
        color="#1A1A1A",
        transform=ax.transAxes,
    )

    ax.plot([x_t0, x_t0], [y_line, y_line - 0.14], color="#1A1A1A", linewidth=0.85, transform=ax.transAxes)
    ax.text(
        x_t0 + 0.015,
        y_line + 0.032,
        "第 0 天",
        fontsize=7.3,
        ha="center",
        va="bottom",
        color="#1A1A1A",
        transform=ax.transAxes,
    )
    ax.text(
        x_t0 - 0.05,
        y_line - 0.165,
        "施加 200 $\\mu$g 激励 B",
        fontsize=7.4,
        ha="center",
        va="top",
        color="#1A1A1A",
        transform=ax.transAxes,
    )


def _draw_section_header(fig, x0, x1, y_line, title, rule_color="#222222"):
    ax_bg = fig.axes[0] if fig.axes else None
    line = plt.Line2D(
        [x0, x1],
        [y_line, y_line],
        color=rule_color,
        linewidth=0.85,
        transform=fig.transFigure,
    )
    fig.add_artist(line)
    fig.text(
        0.5 * (x0 + x1),
        y_line + 0.010,
        title,
        ha="center",
        va="bottom",
        fontsize=9.2,
        color="#1A1A1A",
    )


def build_figure():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(11.0, 9.0), dpi=240, facecolor="#FFFFFF")

    # ── Panel labels (bold lowercase, Nature style) ──
    panel_labels = [
        ("a", 0.012, 0.968),
        ("b", 0.508, 0.968),
        ("c", 0.012, 0.625),
        ("d", 0.508, 0.625),
        ("e", 0.012, 0.278),
        ("f", 0.180, 0.278),
        ("g", 0.352, 0.278),
        ("h", 0.514, 0.278),
        ("i", 0.672, 0.278),
        ("j", 0.830, 0.278),
    ]
    for lbl, px, py in panel_labels:
        fig.text(
            px,
            py,
            lbl,
            fontsize=13.0,
            fontweight="bold",
            ha="left",
            va="top",
            color="#111111",
        )

    # ── Section dividers & headers (b, c, d) ──
    _draw_section_header(fig, 0.528, 0.985, 0.953, "通道 I 预处理", colors["rule"])
    _draw_section_header(fig, 0.032, 0.482, 0.610, "通道 II 预处理", colors["rule"])
    _draw_section_header(fig, 0.528, 0.985, 0.610, "通道 III 预处理", colors["rule"])

    # ── Panel a: Experimental timeline schematic ──
    _draw_panel_a(fig, colors)

    # ── Panel b: Channel I curves & bar+scatter ──
    ax_b1 = fig.add_axes([0.556, 0.708, 0.118, 0.195])
    _plot_time_curve(
        ax_b1,
        times=np.array([0, 15, 30, 45, 60]),
        m1=np.array([0.0, -2.45, -5.30, -6.15, -5.95]),
        sd1=np.array([0.0, 0.85, 0.90, 0.92, 1.32]),
        m2=np.array([0.0, 0.15, -0.05, -0.15, 0.12]),
        sd2=np.array([0.0, 0.62, 1.00, 0.95, 1.05]),
        colors=colors,
        ylim=(-8.0, 2.0),
        yticks=[-8, -6, -4, -2, 0, 2],
        xlim=(-2.5, 64.0),
        xticks=[0, 20, 40, 60],
        ylabel="$\\Delta$温度 (°C)",
        title="主载荷激励测试",
    )

    b2_g1 = np.array([4.5, 4.75, 5.05, 5.2, 5.4, 5.5, 5.65, 5.8, 5.9, 6.0, 6.1, 6.2, 6.3, 6.45, 6.6, 6.75, 6.9, 7.0, 7.15, 9.0])
    b2_g2 = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.1, 0.15, 0.2, 0.38, 0.5, 0.62, 1.5, 2.3, 3.2])
    ax_b2 = fig.add_axes([0.736, 0.708, 0.088, 0.195])
    _plot_bar_scatter(
        ax_b2,
        b2_g1,
        b2_g2,
        colors=colors,
        ylim=(0, 10.2),
        yticks=[0, 2, 4, 6, 8, 10],
        pval_text="<0.0001",
        bracket_y=9.95,
        leg1_y=9.35,
        leg2_y=3.80,
        ylabel="$|\\Delta_{\\mathrm{max}}$温度$|$ (°C)",
        seed=1,
    )

    b3_g1 = np.array([0.04, 0.055, 0.07, 0.085, 0.10, 0.115, 0.135, 0.15, 0.17, 0.185, 0.21, 0.24, 0.27, 0.31, 0.34, 0.39, 0.42, 0.50, 0.53, 0.72])
    b3_g2 = np.array([0.005, 0.01, 0.012, 0.018, 0.022, 0.028, 0.035, 0.042, 0.05, 0.06, 0.085, 0.10, 0.12, 0.16, 0.23, 0.32])
    ax_b3 = fig.add_axes([0.892, 0.708, 0.088, 0.195])
    _plot_bar_scatter(
        ax_b3,
        b3_g1,
        b3_g2,
        colors=colors,
        ylim=(0, 0.82),
        yticks=[0, 0.2, 0.4, 0.6, 0.8],
        pval_text="0.0010",
        bracket_y=0.79,
        leg1_y=0.75,
        leg2_y=0.38,
        ylabel="响应指标 R ($\\mu$g mL$^{-1}$)",
        seed=2,
    )

    # ── Panel c: Channel II curves & bar+scatter ──
    ax_c1 = fig.add_axes([0.058, 0.362, 0.118, 0.195])
    _plot_time_curve(
        ax_c1,
        times=np.array([0, 15, 30, 45, 60]),
        m1=np.array([0.0, -1.32, -3.40, -3.68, -3.22]),
        sd1=np.array([0.0, 0.22, 0.42, 0.50, 0.58]),
        m2=np.array([0.0, 0.38, -0.05, -0.10, 0.02]),
        sd2=np.array([0.0, 0.18, 0.34, 0.42, 0.38]),
        colors=colors,
        ylim=(-5.0, 1.0),
        yticks=[-5, -4, -3, -2, -1, 0, 1],
        xlim=(-2.5, 64.0),
        xticks=[0, 20, 40, 60],
        ylabel="$\\Delta$温度 (°C)",
        title="主载荷激励测试",
    )

    c2_g1 = np.array([0.0, 0.1, 0.4, 2.0, 2.25, 2.6, 2.9, 3.1, 3.3, 3.5, 3.7, 3.9, 4.1, 4.3, 4.5, 4.8, 5.0, 5.3, 5.6, 6.0, 6.3, 7.7])
    c2_g2 = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.05, 1.15, 4.05, 5.0])
    ax_c2 = fig.add_axes([0.236, 0.362, 0.088, 0.195])
    _plot_bar_scatter(
        ax_c2,
        c2_g1,
        c2_g2,
        colors=colors,
        ylim=(0, 10.2),
        yticks=[0, 2, 4, 6, 8, 10],
        pval_text="<0.0001",
        bracket_y=9.85,
        leg1_y=8.25,
        leg2_y=5.60,
        ylabel="$|\\Delta_{\\mathrm{max}}$温度$|$ (°C)",
        seed=3,
    )

    c3_g1 = np.array([0.004, 0.008, 0.010, 0.013, 0.016, 0.019, 0.022, 0.026, 0.029, 0.032, 0.038, 0.044, 0.052, 0.068, 0.095, 0.112, 0.285])
    c3_g2 = np.array([0.002, 0.005, 0.007, 0.009, 0.011, 0.013, 0.015, 0.018, 0.021, 0.024, 0.028, 0.038, 0.052])
    ax_c3 = fig.add_axes([0.392, 0.362, 0.088, 0.195])
    _plot_bar_scatter(
        ax_c3,
        c3_g1,
        c3_g2,
        colors=colors,
        ylim=(0, 0.41),
        yticks=[0, 0.1, 0.2, 0.3, 0.4],
        pval_text="0.0871",
        bracket_y=0.352,
        leg1_y=0.312,
        leg2_y=0.085,
        ylabel="响应指标 R ($\\mu$g mL$^{-1}$)",
        seed=4,
    )

    # ── Panel d: Channel III curves & bar+scatter ──
    ax_d1 = fig.add_axes([0.556, 0.362, 0.118, 0.195])
    _plot_time_curve(
        ax_d1,
        times=np.array([0, 15, 30, 45, 60, 75]),
        m1=np.array([0.0, -1.60, -4.40, -5.92, -5.90, -5.00]),
        sd1=np.array([0.0, 0.38, 0.55, 0.46, 0.48, 0.68]),
        m2=np.array([0.0, 0.88, -0.24, -1.15, -1.65, -1.50]),
        sd2=np.array([0.0, 0.18, 0.30, 0.35, 0.50, 0.48]),
        colors=colors,
        ylim=(-8.0, 2.0),
        yticks=[-8, -6, -4, -2, 0, 2],
        xlim=(-3.0, 82.0),
        xticks=[0, 20, 40, 60, 80],
        ylabel="$\\Delta$温度 (°C)",
        title="主载荷激励测试",
    )

    d2_g1 = np.array([3.1, 3.3, 3.45, 4.4, 4.65, 5.9, 6.2, 6.85, 7.15, 7.5, 7.8, 8.0, 8.68, 8.8])
    d2_g2 = np.array([0.0, 0.0, 0.0, 0.55, 1.0, 1.3, 1.4, 3.0, 3.1, 3.2, 3.5, 4.2])
    ax_d2 = fig.add_axes([0.736, 0.362, 0.088, 0.195])
    _plot_bar_scatter(
        ax_d2,
        d2_g1,
        d2_g2,
        colors=colors,
        ylim=(0, 10.2),
        yticks=[0, 2, 4, 6, 8, 10],
        pval_text="<0.0001",
        bracket_y=9.85,
        leg1_y=9.22,
        leg2_y=4.80,
        ylabel="$|\\Delta_{\\mathrm{max}}$温度$|$ (°C)",
        seed=5,
    )

    d3_g1 = np.array([0.008, 0.015, 0.022, 0.028, 0.035, 0.042, 0.050, 0.058, 0.068, 0.076, 0.112, 0.185, 0.255])
    d3_g2 = np.array([0.015, 0.055, 0.065, 0.078, 0.085, 0.115, 0.125, 0.135, 0.175, 0.220, 0.275, 0.315])
    ax_d3 = fig.add_axes([0.892, 0.362, 0.088, 0.195])
    _plot_bar_scatter(
        ax_d3,
        d3_g1,
        d3_g2,
        colors=colors,
        ylim=(0, 0.41),
        yticks=[0, 0.1, 0.2, 0.3, 0.4],
        pval_text="0.0367",
        bracket_y=0.375,
        leg1_y=0.295,
        leg2_y=0.352,
        ylabel="响应指标 R ($\\mu$g mL$^{-1}$)",
        seed=6,
    )

    # ── Panel e: Passive mode timeline schematic ──
    _draw_panel_e(fig, colors)

    # ── Panel f: Passive response curve ──
    ax_f = fig.add_axes([0.226, 0.056, 0.118, 0.192])
    _plot_time_curve(
        ax_f,
        times=np.array([0, 15, 30]),
        m1=np.array([0.0, -2.18, -1.34]),
        sd1=np.array([0.0, 0.10, 0.36]),
        m2=np.array([0.0, -1.94, -1.38]),
        sd2=np.array([0.0, 0.30, 0.22]),
        colors=colors,
        ylim=(-3.0, 0.15),
        yticks=[-3, -2, -1, 0],
        xlim=(-1.8, 32.0),
        xticks=[0, 10, 20, 30],
        ylabel="$\\Delta$温度 (°C)",
        xlabel="时间 (min)",
        title="被动激励 (P)",
        marker_size=6.8,
    )

    # ── Panel g: Passive mode bar+scatter ──
    g_g1 = np.array([2.02, 2.08, 2.12, 2.16, 2.20, 2.24, 2.28, 2.34, 2.40, 2.46])
    g_g2 = np.array([0.70, 1.08, 1.50, 1.62, 2.32, 2.48, 2.58, 3.08])
    ax_g = fig.add_axes([0.398, 0.056, 0.102, 0.192])
    _plot_bar_scatter(
        ax_g,
        g_g1,
        g_g2,
        colors=colors,
        ylim=(0, 4.1),
        yticks=[0, 1, 2, 3, 4],
        pval_text="0.3415",
        bracket_y=3.55,
        leg1_y=2.82,
        leg2_y=3.35,
        ylabel="$|\\Delta_{\\mathrm{max}}$温度$|$ (°C)",
        xlabel="被动激励 (P)",
        seed=7,
    )

    # ── Panel h: C48 bar+scatter ──
    h_g1 = np.array([0.70, 1.18, 1.75, 2.50, 2.65, 2.88, 3.00, 3.12, 3.48, 4.10])
    h_g2 = np.array([0.58, 0.72, 1.58, 2.20, 2.48, 2.58, 2.65, 2.72, 2.78, 2.82])
    ax_h = fig.add_axes([0.556, 0.056, 0.102, 0.192])
    _plot_bar_scatter(
        ax_h,
        h_g1,
        h_g2,
        colors=colors,
        ylim=(0, 5.1),
        yticks=[0, 1, 2, 3, 4, 5],
        pval_text="0.2920",
        bracket_y=4.48,
        leg1_y=4.32,
        leg2_y=3.20,
        xlabel="激励物 C48",
        seed=8,
    )

    # ── Panel i: H bar+scatter ──
    i_g1 = np.array([2.40, 2.82, 2.95, 3.05, 3.18, 3.30, 3.42, 3.55, 3.82, 3.92, 4.00, 4.08, 4.15, 4.30])
    i_g2 = np.array([1.55, 1.62, 1.68, 1.74, 1.80, 2.12, 2.25, 2.32, 2.40, 2.48, 4.50, 4.92, 5.02, 5.12, 5.42])
    ax_i = fig.add_axes([0.714, 0.056, 0.102, 0.192])
    _plot_bar_scatter(
        ax_i,
        i_g1,
        i_g2,
        colors=colors,
        ylim=(0, 6.1),
        yticks=[0, 2, 4, 6],
        pval_text="0.2008",
        bracket_y=5.82,
        leg1_y=4.72,
        leg2_y=5.65,
        xlabel="激励物 H",
        seed=9,
    )

    # ── Panel j: P bar+scatter ──
    j_g1 = np.array([2.45, 2.75, 3.00, 3.25, 3.45, 3.60, 3.72, 3.85, 3.95, 4.05, 4.15, 4.28, 4.40, 4.52, 4.65, 4.82, 5.00, 5.18, 5.42, 6.40])
    j_g2 = np.array([1.75, 1.92, 2.35, 2.45, 2.52, 2.58, 2.75, 4.00])
    ax_j = fig.add_axes([0.872, 0.056, 0.102, 0.192])
    _plot_bar_scatter(
        ax_j,
        j_g1,
        j_g2,
        colors=colors,
        ylim=(0, 8.1),
        yticks=[0, 2, 4, 6, 8],
        pval_text="0.0003",
        bracket_y=7.18,
        leg1_y=6.78,
        leg2_y=4.48,
        xlabel="激励物 P",
        seed=10,
    )

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.10, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()

