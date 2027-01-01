# -*- coding: utf-8 -*-
"""1:1 replication of d00285 (multi-feature boxplot + sina strip + bubble dotplot)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.legend_handler import HandlerBase
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


class _MiniBoxHandler(HandlerBase):
    """Draw a miniature boxplot icon matching the main panel styling."""

    def __init__(self, facecolor, edgecolor="#1F1F1F", **kwargs):
        super().__init__(**kwargs)
        self.facecolor = facecolor
        self.edgecolor = edgecolor

    def create_artists(self, legend, orig_handle, xdescent, ydescent, width, height, fontsize, trans):
        cx = xdescent + width * 0.5
        box_w = min(width * 0.48, 8.0)
        box_h = height * 0.52
        by = ydescent + (height - box_h) * 0.5
        top_w = Line2D([cx, cx], [by + box_h, ydescent + height * 0.96],
                       color=self.edgecolor, lw=0.85, transform=trans)
        bot_w = Line2D([cx, cx], [ydescent + height * 0.04, by],
                       color=self.edgecolor, lw=0.85, transform=trans)
        rect = Rectangle((cx - box_w * 0.5, by), box_w, box_h,
                         facecolor=self.facecolor, edgecolor=self.edgecolor,
                         lw=0.85, transform=trans)
        med = Line2D([cx - box_w * 0.5, cx + box_w * 0.5], [by + box_h * 0.5, by + box_h * 0.5],
                     color=self.edgecolor, lw=1.35, transform=trans)
        return [top_w, bot_w, rect, med]


def _resolve_colors():
    """Return default reference swatches, or themed colors when env hooks are set."""
    use_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if use_pal:
        pal = get_palette("auto")
        if len(pal) >= 4:
            # Select distinct entries from the active palette so recoloring is clearly visible
            c_ctrl, c_trt = pal[2], pal[3]
        elif len(pal) >= 2:
            c_ctrl, c_trt = pal[1], pal[0]
        else:
            c_ctrl, c_trt = pal[0], pal[0]
        b_ctrl, b_trt = c_ctrl, c_trt
        return c_ctrl, c_trt, b_ctrl, b_trt, True
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_ctrl = cmap(0.25)
        c_trt = cmap(0.75)
        return c_ctrl, c_trt, c_ctrl, c_trt, True
    # Exact reference swatches
    return "#4398AC", "#C34A39", "#74B8C8", "#D96657", False


def _sample_zero_inflated(rng, n_total, p_zero, q1, med, q3, upper_cap, max_val):
    """Synthesize zero-inflated continuous samples closely matching target quartiles."""
    n_zero = int(round(n_total * p_zero))
    n_pos = max(12, n_total - n_zero)

    # Determine quantile anchors on the positive portion
    def _pos_q(global_p):
        if global_p <= p_zero:
            return 0.0
        return (global_p - p_zero) / max(1e-6, 1.0 - p_zero)

    if q1 > 0.0:
        # Essentially non-zero unimodal/skewed distribution
        vals = rng.normal(loc=med, scale=max(0.25, (q3 - q1) / 1.349), size=n_total)
        # Skew upper tail gently if needed
        hi_mask = vals > q3
        vals[hi_mask] = q3 + (vals[hi_mask] - q3) * ((max_val - q3) / max(0.4, 2.2 * (q3 - q1)))
        vals = np.clip(vals, 0.0, max_val)
        # Inject exact zero fraction if any
        if n_zero > 0:
            vals[:n_zero] = 0.0
        return vals

    # Zero-inflated positive distribution built piecewise via smooth continuous mapping
    u = rng.uniform(0.0, 1.0, size=n_pos)
    pos = np.empty(n_pos, dtype=float)
    pq_med = _pos_q(0.50)
    pq_q3 = max(pq_med + 0.04, _pos_q(0.75))

    if med > 0.0 and pq_med > 0.05:
        m1 = u <= pq_med
        m2 = (u > pq_med) & (u <= pq_q3)
        m3 = u > pq_q3
        pos[m1] = np.clip(rng.beta(1.5, 1.15, size=m1.sum()) * med, 0.05, med)
        pos[m2] = med + (u[m2] - pq_med) / max(1e-6, pq_q3 - pq_med) * (q3 - med)
        tail_u = (u[m3] - pq_q3) / max(1e-6, 1.0 - pq_q3)
        # Smooth monotonic upper tail up to max_val (no clustering spike at upper_cap)
        pos[m3] = q3 + np.power(tail_u, 1.25) * max(0.35, max_val - q3)
    else:
        # Both Q1 and median at 0; anchor Q3 smoothly
        m1 = u <= pq_q3
        m2 = u > pq_q3
        top_q3 = max(0.32, q3)
        pos[m1] = np.power(u[m1] / max(1e-6, pq_q3), 0.72) * top_q3
        tail_u = (u[m2] - pq_q3) / max(1e-6, 1.0 - pq_q3)
        pos[m2] = top_q3 + np.power(tail_u, 1.48) * max(0.35, max_val - top_q3)

    pos = np.clip(pos + rng.normal(0.0, 0.035, size=n_pos), 0.03, max_val)

    zeros = np.zeros(n_zero, dtype=float)
    return np.concatenate([zeros, pos])


def _sina_jitter(rng, vals, center_x, max_half_w=0.092):
    """Compute smooth, spindle-shaped horizontal offsets without histogram banding."""
    pos_mask = vals > 0.04
    y_pos = vals[pos_mask]
    if len(y_pos) == 0:
        return np.array([]), np.array([])
    # Smooth density profile via linear interpolation over bin centers
    y_max = max(y_pos.max(), 0.5)
    grid = np.linspace(0.0, y_max, 24)
    counts, edges = np.histogram(y_pos, bins=grid)
    centers = 0.5 * (edges[:-1] + edges[1:])
    # 3-tap box smoothing to eliminate visible step bands
    kernel = np.array([0.25, 0.5, 0.25])
    counts_s = np.convolve(np.pad(counts.astype(float), 1, mode="edge"), kernel, mode="valid")
    dens = np.interp(y_pos, centers, counts_s)
    dens_norm = np.power(np.clip(dens / max(1.0, counts_s.max()), 0.0, 1.0), 0.60)
    half_w = max_half_w * (0.14 + 0.86 * dens_norm)
    x_jit = center_x + rng.uniform(-1.0, 1.0, size=len(y_pos)) * half_w
    return x_jit, y_pos


def _draw_box(ax, cx, box_w, q1, med, q3, whisk_lo, whisk_hi, facecolor, edgecolor="#1A1A1A"):
    """Draw a publication-grade boxplot directly from summary statistics."""
    # Whiskers (subtle narrow caps matching reference style)
    if whisk_hi > q3:
        ax.plot([cx, cx], [q3, whisk_hi], color=edgecolor, lw=0.78, zorder=2)
        ax.plot([cx - box_w * 0.14, cx + box_w * 0.14], [whisk_hi, whisk_hi],
                color=edgecolor, lw=0.75, zorder=2)
    if whisk_lo < q1:
        ax.plot([cx, cx], [whisk_lo, q1], color=edgecolor, lw=0.78, zorder=2)
        ax.plot([cx - box_w * 0.14, cx + box_w * 0.14], [whisk_lo, whisk_lo],
                color=edgecolor, lw=0.75, zorder=2)

    # Box body (when Q3 == Q1, draw flat thick baseline like IL32/IL7R)
    if q3 - q1 > 1e-3:
        rect = Rectangle((cx - box_w * 0.5, q1), box_w, q3 - q1,
                         facecolor=facecolor, edgecolor=edgecolor, lw=0.82, zorder=3)
        ax.add_patch(rect)
    ax.plot([cx - box_w * 0.5, cx + box_w * 0.5], [med, med],
            color=edgecolor, lw=1.7, solid_capstyle="butt", zorder=4)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_ctrl, c_trt, b_ctrl, b_trt, is_themed = _resolve_colors()
    rng = np.random.default_rng(20250285)

    # 16 desensitized system feature names
    features = [
        "指标 A1", "指标 A2", "指标 A3", "核心 B1",
        "核心 B2", "耦合 C1", "状态 C2", "门控 D1",
        "门控 D2", "缓冲 E1", "缓冲 E2", "链路 F1",
        "链路 F2", "链路 F3", "链路 F4", "链路 F5",
    ]

    pvals = [
        r"$P = 1.5 \times 10^{-22}$",
        r"$P = 1.4 \times 10^{-3}$",
        r"$P = 4.5 \times 10^{-8}$",
        r"$P = 1.2 \times 10^{-51}$",
        r"$P = 6.8 \times 10^{-154}$",
        r"$P = 8.2 \times 10^{-132}$",
        r"$P = 2.7 \times 10^{-13}$",
        r"$P = 2.7 \times 10^{-168}$",
        r"$P = 5.1 \times 10^{-84}$",
        r"$P = 6.5 \times 10^{-119}$",
        r"$P = 3.7 \times 10^{-68}$",
        r"$P = 1.8 \times 10^{-2}$",
        r"$P = 8.1 \times 10^{-22}$",
        r"$P = 4.7 \times 10^{-9}$",
        r"$P = 6.2 \times 10^{-19}$",
        r"$P = 1.3 \times 10^{-8}$",
    ]

    # Exact visual stats: (q1, med, q3, whisk_lo, whisk_hi, max_dot, p_zero, n_pts, pct_active)
    ctrl_stats = [
        (0.00, 0.00, 0.62, 0.00, 1.55, 2.25, 0.56, 1300, 38),
        (0.00, 0.00, 0.56, 0.00, 1.40, 2.30, 0.62, 1150, 32),
        (0.00, 0.44, 0.76, 0.00, 1.85, 2.35, 0.44, 1500, 48),
        (1.68, 2.60, 3.35, 0.00, 4.95, 5.15, 0.03, 2100, 74),
        (0.00, 0.69, 2.13, 0.00, 4.25, 4.55, 0.34, 1900, 55),
        (0.00, 0.00, 0.69, 0.00, 1.72, 2.60, 0.52, 1350, 42),
        (0.00, 0.00, 0.57, 0.00, 1.42, 2.05, 0.60, 1150, 35),
        (0.00, 0.00, 0.00, 0.00, 0.00, 2.05, 0.84, 900, 16),
        (0.00, 0.00, 0.00, 0.00, 0.00, 2.60, 0.86, 850, 14),
        (0.00, 0.72, 1.12, 0.00, 2.45, 2.85, 0.36, 1650, 56),
        (0.00, 0.52, 0.94, 0.00, 2.28, 2.55, 0.45, 1450, 46),
        (0.00, 0.00, 0.74, 0.00, 1.85, 2.20, 0.52, 1250, 42),
        (0.00, 0.78, 1.25, 0.00, 2.85, 3.10, 0.36, 1700, 55),
        (0.00, 0.00, 0.48, 0.00, 1.22, 1.95, 0.66, 1000, 28),
        (0.00, 0.00, 0.49, 0.00, 1.22, 2.05, 0.68, 980, 26),
        (0.00, 0.52, 0.94, 0.00, 2.30, 2.65, 0.44, 1450, 48),
    ]

    trt_stats = [
        (0.00, 0.00, 0.84, 0.00, 1.95, 2.45, 0.50, 1380, 43),
        (0.00, 0.00, 0.64, 0.00, 1.60, 2.40, 0.58, 1200, 36),
        (0.00, 0.50, 0.90, 0.00, 2.00, 2.45, 0.40, 1580, 52),
        (2.38, 2.88, 3.34, 0.95, 4.75, 4.95, 0.02, 2150, 82),
        (0.80, 1.80, 2.48, 0.00, 4.50, 4.75, 0.19, 2000, 68),
        (0.00, 0.62, 1.04, 0.00, 2.55, 3.05, 0.45, 1500, 48),
        (0.00, 0.00, 0.66, 0.00, 1.65, 2.25, 0.55, 1220, 38),
        (0.00, 0.00, 0.54, 0.00, 1.35, 2.45, 0.68, 1080, 28),
        (0.00, 0.00, 0.00, 0.00, 0.00, 2.40, 0.82, 920, 18),
        (0.50, 1.00, 1.35, 0.00, 2.60, 2.95, 0.25, 1750, 62),
        (0.00, 0.75, 1.18, 0.00, 2.50, 2.75, 0.38, 1580, 52),
        (0.00, 0.45, 0.82, 0.00, 2.02, 2.35, 0.46, 1320, 46),
        (0.42, 0.80, 1.36, 0.00, 2.62, 2.88, 0.30, 1750, 58),
        (0.00, 0.00, 0.58, 0.00, 1.44, 2.15, 0.62, 1080, 30),
        (0.00, 0.00, 0.62, 0.00, 1.54, 2.35, 0.60, 1100, 30),
        (0.00, 0.62, 1.04, 0.00, 2.45, 2.90, 0.40, 1520, 52),
    ]

    # Exact aspect ratio target: 1650 / 815 = 2.0245
    fig = plt.figure(figsize=(10.6, 5.23), facecolor="#FFFFFF")
    gs = GridSpec(
        2, 1,
        height_ratios=[4.35, 1.12],
        hspace=0.055,
        left=0.158, right=0.828,
        top=0.895, bottom=0.138,
    )
    ax_top = fig.add_subplot(gs[0])
    ax_bot = fig.add_subplot(gs[1], sharex=ax_top)

    n_feat = len(features)
    offset = 0.195
    box_w = 0.345
    bubble_scale = 3.15

    # Horizontal gridlines (upper panel)
    for y_g in [0, 2, 4, 6, 8]:
        ax_top.axhline(y_g, color="#EBEBEB", lw=0.75, zorder=0)

    # Horizontal guide lines (lower panel)
    for y_g in [0, 1]:
        ax_bot.axhline(y_g, color="#F0F0F0", lw=0.75, zorder=0)

    # Vertical dashed dividers across both panels
    for i in range(n_feat - 1):
        xv = i + 0.5
        ax_top.axvline(xv, color="#B5B4B3", lw=0.8, ls=(0, (4.5, 4.0)), zorder=1)
        ax_bot.axvline(xv, color="#B5B4B3", lw=0.8, ls=(0, (4.5, 4.0)), zorder=1)

    # Draw boxplots, jittered sample points, and rotated P-value labels
    for i in range(n_feat):
        # Control (left, teal)
        q1, med, q3, wlo, whi, mval, pz, npts, pct_c = ctrl_stats[i]
        cx_c = i - offset
        _draw_box(ax_top, cx_c, box_w, q1, med, q3, wlo, whi, facecolor=c_ctrl, edgecolor="#1F1F1F")
        vals_c = _sample_zero_inflated(rng, int(npts * 1.45), pz, q1, med, q3, whi, mval)
        xj_c, yj_c = _sina_jitter(rng, vals_c, cx_c, max_half_w=0.088)
        ax_top.scatter(xj_c, yj_c, s=0.52, c="#0F0F0F", alpha=0.48, edgecolors="none",
                       rasterized=True, zorder=5)

        # Treatment (right, coral-red)
        q1, med, q3, wlo, whi, mval, pz, npts, pct_t = trt_stats[i]
        cx_t = i + offset
        _draw_box(ax_top, cx_t, box_w, q1, med, q3, wlo, whi, facecolor=c_trt, edgecolor="#1F1F1F")
        vals_t = _sample_zero_inflated(rng, int(npts * 1.45), pz, q1, med, q3, whi, mval)
        xj_t, yj_t = _sina_jitter(rng, vals_t, cx_t, max_half_w=0.088)
        ax_top.scatter(xj_t, yj_t, s=0.52, c="#0F0F0F", alpha=0.48, edgecolors="none",
                       rasterized=True, zorder=5)

        # P-value annotation rotated 90 degrees centered above each feature
        ax_top.text(
            i, 7.52, pvals[i],
            rotation=90, ha="center", va="center",
            fontsize=8.0, color="#1A1A1A",
        )

        # Bubble dotplot in lower panel
        s_ctrl = pct_c * bubble_scale
        s_trt = pct_t * bubble_scale
        ax_bot.scatter(i, 0, s=s_ctrl, facecolor=b_ctrl, edgecolor="#2B2B2B",
                       lw=0.62, alpha=0.90 if not is_themed else 0.88, zorder=3)
        ax_bot.scatter(i, 1, s=s_trt, facecolor=b_trt, edgecolor="#2B2B2B",
                       lw=0.62, alpha=0.90 if not is_themed else 0.88, zorder=3)

    # Configure axes bounds and styling
    ax_top.set_xlim(-0.62, n_feat - 0.38)
    ax_top.set_ylim(-0.22, 8.75)
    ax_top.set_yticks([0, 2, 4, 6, 8])
    ax_top.set_yticklabels(["0", "2", "4", "6", "8"], fontsize=8.8, color="#1A1A1A")
    ax_top.set_ylabel("单样本归一化响应值", fontsize=10.5, color="#111111", labelpad=24)
    ax_top.tick_params(axis="x", which="both", bottom=False, labelbottom=False)
    ax_top.tick_params(axis="y", which="both", left=False, pad=5)
    for sp in ax_top.spines.values():
        sp.set_visible(False)

    ax_bot.set_ylim(-0.62, 1.62)
    ax_bot.set_yticks([0, 1])
    ax_bot.set_yticklabels([r"基准组 $\mathrm{S}_0$", r"扰动组 $\mathrm{S}_1$"],
                           fontsize=8.3, color="#1A1A1A")
    ax_bot.set_ylabel("组别", fontsize=10.0, color="#111111", labelpad=9)
    ax_bot.set_xticks(np.arange(n_feat))
    ax_bot.set_xticklabels(features, rotation=38, ha="right", rotation_mode="anchor",
                           fontsize=8.2, color="#111111")
    ax_bot.tick_params(axis="y", which="both", left=False, pad=4)
    ax_bot.tick_params(axis="x", which="both", bottom=False, pad=3)
    for sp in ax_bot.spines.values():
        sp.set_visible(False)

    # Panel label 'g' at top-left matching reference
    fig.text(0.052, 0.892, "g", fontsize=16.5, fontweight="bold", color="#000000",
             va="top", ha="left")

    # Right legend 1: Boxplot group legend
    h_ctrl = Rectangle((0, 0), 1, 1, facecolor=c_ctrl, edgecolor="#1F1F1F")
    h_trt = Rectangle((0, 0), 1, 1, facecolor=c_trt, edgecolor="#1F1F1F")
    leg_top = ax_top.legend(
        [h_ctrl, h_trt],
        [r"基准组 $\mathrm{S}_0$", r"扰动组 $\mathrm{S}_1$"],
        title="组别",
        title_fontsize=10.2,
        fontsize=8.6,
        loc="center left",
        bbox_to_anchor=(1.028, 0.50),
        frameon=False,
        handlelength=1.25,
        handleheight=1.55,
        handletextpad=0.65,
        labelspacing=0.65,
        borderaxespad=0.0,
        handler_map={
            h_ctrl: _MiniBoxHandler(c_ctrl, "#1F1F1F"),
            h_trt: _MiniBoxHandler(c_trt, "#1F1F1F"),
        },
    )
    leg_top._legend_box.align = "left"

    # Right legend 2: Bubble size legend
    size_vals = [25, 50, 75]
    size_handles = [
        ax_bot.scatter([], [], s=v * bubble_scale, facecolor="#000000", edgecolor="#000000", lw=0.5)
        for v in size_vals
    ]
    leg_bot = ax_bot.legend(
        size_handles,
        [str(v) for v in size_vals],
        title="激活样本占比 (%)",
        title_fontsize=9.2,
        fontsize=8.5,
        loc="center left",
        bbox_to_anchor=(1.028, 0.44),
        frameon=False,
        handletextpad=0.78,
        labelspacing=0.68,
        borderaxespad=0.0,
        scatterpoints=1,
    )
    leg_bot._legend_box.align = "left"

    # Subtle themed title accent only when NMA_FIG_CMAP/PALETTE is active (invisible in default)
    if is_themed:
        ax_top.axhline(8.72, color=c_ctrl, lw=1.2, alpha=0.35, zorder=0)

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF", pad_inches=0.06)
    plt.close(fig)
    print(f"Saved: {out_png}")


if __name__ == "__main__":
    main()
