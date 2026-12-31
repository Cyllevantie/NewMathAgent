# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib.legend_handler import HandlerBase
from matplotlib.lines import Line2D
import numpy as np
from scipy.stats import gaussian_kde, pearsonr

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


def _darken(color, factor=0.72):
    r, g, b = mcolors.to_rgb(color)
    return (max(0.0, r * factor), max(0.0, g * factor), max(0.0, b * factor))


def _resolve_colors():
    has_override = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if has_override:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = (pal * 3)[:3]
        c_a, c_b, c_c = pal[0], pal[1], pal[2]
        return {
            "a_fill": c_a,
            "a_edge": _darken(c_a, 0.65),
            "b_fill": c_b,
            "b_edge": _darken(c_b, 0.65),
            "c_fill": c_c,
            "c_edge": _darken(c_c, 0.72),
        }
    return {
        "a_fill": "#A5878D",
        "a_edge": "#76545B",
        "b_fill": "#6E8D9C",
        "b_edge": "#3F6778",
        "c_fill": "#CDB9A3",
        "c_edge": "#A99177",
    }


def _compute_loess_band(x, y, frac=0.35, n_grid=120, ci_scale=1.96):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    xg = np.linspace(x.min(), x.max(), n_grid)
    yg = np.empty(n_grid)
    se = np.empty(n_grid)
    span = max(3, int(np.ceil(frac * len(x))))
    for i, x0 in enumerate(xg):
        d = np.abs(x - x0)
        h = np.sort(d)[min(span - 1, len(x) - 1)]
        if h <= 0:
            h = 1.0
        u = np.clip(d / h, 0.0, 1.0)
        w = (1.0 - u ** 3) ** 3
        sw = w.sum()
        if sw <= 1e-12:
            yg[i] = np.mean(y)
            se[i] = np.std(y) / np.sqrt(len(y))
            continue
        X = np.column_stack([np.ones_like(x), x - x0])
        WX = X * w[:, None]
        XtWX = WX.T @ X
        XtWy = WX.T @ y
        try:
            beta = np.linalg.solve(XtWX + np.diag([1e-9, 1e-9]), XtWy)
            cov_base = np.linalg.inv(XtWX + np.diag([1e-9, 1e-9]))
        except np.linalg.LinAlgError:
            beta = np.array([np.sum(w * y) / sw, 0.0])
            cov_base = np.array([[1.0 / sw, 0.0], [0.0, 0.0]])
        yg[i] = beta[0]
        yhat = X @ beta
        resid = y - yhat
        neff = max(4.0, (sw ** 2) / max(np.sum(w ** 2), 1e-12))
        s2 = np.sum(w * (resid ** 2)) / max(neff - 2.0, 1.0)
        # Local variance of weighted linear estimator at x0
        h0 = (cov_base @ (WX.T @ (WX @ cov_base)))[0, 0]
        se[i] = np.sqrt(max(s2 * h0, 1e-10))
    return xg, yg, yg - ci_scale * se, yg + ci_scale * se


class _BoxplotLegendHandler(HandlerBase):
    def __init__(self, edgecolor, **kwargs):
        super().__init__(**kwargs)
        self.edgecolor = edgecolor

    def create_artists(self, legend, orig_handle, xdescent, ydescent, width, height, fontsize, trans):
        cx = xdescent + width * 0.5
        cy = ydescent + height * 0.5
        bw = width * 0.62
        bh = height * 0.48
        y_top = cy + height * 0.42
        y_bot = cy - height * 0.42
        w_up = Line2D([cx, cx], [cy + bh * 0.5, y_top], color=self.edgecolor, lw=1.0, transform=trans)
        w_lo = Line2D([cx, cx], [y_bot, cy - bh * 0.5], color=self.edgecolor, lw=1.0, transform=trans)
        box = mpatches.Rectangle(
            (cx - bw * 0.5, cy - bh * 0.5),
            bw,
            bh,
            facecolor="#FFFFFF",
            edgecolor=self.edgecolor,
            lw=1.0,
            transform=trans,
        )
        med = Line2D([cx - bw * 0.5, cx + bw * 0.5], [cy, cy], color=self.edgecolor, lw=1.45, transform=trans)
        return [w_up, w_lo, box, med]


class _ScatterSmoothLegendHandler(HandlerBase):
    def __init__(self, fill_color, edge_color, **kwargs):
        super().__init__(**kwargs)
        self.fill_color = fill_color
        self.edge_color = edge_color

    def create_artists(self, legend, orig_handle, xdescent, ydescent, width, height, fontsize, trans):
        cx = xdescent + width * 0.5
        cy = ydescent + height * 0.5
        bg = mpatches.Rectangle(
            (xdescent + width * 0.08, ydescent - height * 0.05),
            width * 0.84,
            height * 1.10,
            facecolor=self.fill_color,
            edgecolor="none",
            alpha=0.35,
            transform=trans,
        )
        ln = Line2D([xdescent + width * 0.08, xdescent + width * 0.92], [cy, cy], color=self.edge_color, lw=1.25, transform=trans)
        pt = Line2D([cx], [cy], marker="o", markersize=4.6, markerfacecolor=self.edge_color, markeredgecolor=self.edge_color, lw=0, transform=trans)
        return [bg, ln, pt]


def _style_box_axes(ax, tick_size=7.4):
    ax.set_facecolor("#FFFFFF")
    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_visible(True)
        ax.spines[sp].set_color("#333333")
        ax.spines[sp].set_linewidth(0.75)
    ax.tick_params(axis="both", which="major", direction="out", length=3.0, width=0.7, labelsize=tick_size, colors="#1A1A1A", pad=2.5)
    ax.grid(False)


def _sample_decile_a(rng, d, n=1200):
    # Progressive shift from right-skewed lower core (decile 1) to upper-heavy distribution (decile 10)
    idx = d - 1  # 0..9
    if idx < 7:
        t = idx / 6.0
        w_low = 0.72 - 0.14 * t
        w_mid = 0.22 + 0.10 * t
        w_hi = 1.0 - w_low - w_mid
        mu_l = 0.48 + 0.34 * t
        sd_l = 0.28 + 0.04 * t
        mu_m = 1.08 + 0.28 * t
        sd_m = 0.28
        mu_h = 1.62 + 0.16 * t
        sd_h = 0.22
        parts = [
            rng.normal(mu_l, sd_l, int(n * w_low)),
            rng.normal(mu_m, sd_m, int(n * w_mid)),
            rng.normal(mu_h, sd_h, n - int(n * w_low) - int(n * w_mid)),
        ]
    elif idx == 7:
        parts = [
            rng.normal(0.72, 0.30, int(n * 0.40)),
            rng.normal(1.18, 0.30, int(n * 0.36)),
            rng.normal(1.74, 0.18, n - int(n * 0.40) - int(n * 0.36)),
        ]
    elif idx == 8:
        parts = [
            rng.normal(0.68, 0.28, int(n * 0.23)),
            rng.normal(1.22, 0.30, int(n * 0.42)),
            rng.normal(1.78, 0.15, n - int(n * 0.23) - int(n * 0.42)),
        ]
    else:
        parts = [
            rng.normal(0.74, 0.30, int(n * 0.17)),
            rng.normal(1.28, 0.27, int(n * 0.31)),
            rng.normal(1.82, 0.12, n - int(n * 0.17) - int(n * 0.31)),
        ]
    vals = np.concatenate(parts)
    vals = vals[(vals >= -0.02) & (vals <= 2.02)]
    if len(vals) < 100:
        vals = np.clip(np.concatenate(parts), 0.0, 2.0)
    return vals


def _sample_decile_b(rng, d, n=1200):
    # Strongly bottom-heavy with upper outlier tail in deciles 1..4, rising to upper-peaked in decile 10
    idx = d - 1
    if idx == 0:
        parts = [
            rng.normal(0.28, 0.10, int(n * 0.62)),
            rng.normal(0.56, 0.17, int(n * 0.24)),
            rng.normal(0.95, 0.22, int(n * 0.08)),
            rng.uniform(1.25, 2.00, n - int(n * 0.62) - int(n * 0.24) - int(n * 0.08)),
        ]
    elif idx == 1:
        parts = [
            rng.normal(0.32, 0.12, int(n * 0.50)),
            rng.normal(0.62, 0.20, int(n * 0.31)),
            rng.normal(1.06, 0.22, int(n * 0.13)),
            rng.uniform(1.42, 2.00, n - int(n * 0.50) - int(n * 0.31) - int(n * 0.13)),
        ]
    elif idx == 2:
        parts = [
            rng.normal(0.38, 0.15, int(n * 0.39)),
            rng.normal(0.70, 0.23, int(n * 0.39)),
            rng.normal(1.18, 0.23, int(n * 0.17)),
            rng.uniform(1.56, 2.00, n - int(n * 0.39) - int(n * 0.39) - int(n * 0.17)),
        ]
    elif idx == 3:
        parts = [
            rng.normal(0.45, 0.18, int(n * 0.32)),
            rng.normal(0.77, 0.24, int(n * 0.42)),
            rng.normal(1.24, 0.24, int(n * 0.22)),
            rng.uniform(1.68, 2.00, n - int(n * 0.32) - int(n * 0.42) - int(n * 0.22)),
        ]
    elif idx < 8:
        t = (idx - 4) / 3.0
        parts = [
            rng.normal(0.56 + 0.16 * t, 0.25, int(n * (0.28 - 0.10 * t))),
            rng.normal(0.95 + 0.26 * t, 0.28, int(n * 0.46)),
            rng.normal(1.42 + 0.24 * t, 0.24, n - int(n * (0.28 - 0.10 * t)) - int(n * 0.46)),
        ]
    elif idx == 8:
        parts = [
            rng.normal(0.84, 0.29, int(n * 0.28)),
            rng.normal(1.24, 0.27, int(n * 0.40)),
            rng.normal(1.73, 0.18, n - int(n * 0.28) - int(n * 0.40)),
        ]
    else:
        parts = [
            rng.normal(0.88, 0.28, int(n * 0.22)),
            rng.normal(1.28, 0.26, int(n * 0.36)),
            rng.normal(1.79, 0.14, n - int(n * 0.22) - int(n * 0.36)),
        ]
    vals = np.concatenate(parts)
    vals = vals[(vals >= -0.02) & (vals <= 2.02)]
    return vals


def _draw_single_violin(ax, x_pos, vals, fill_color, edge_color, max_half_w=0.165):
    q1, med, q3 = np.percentile(vals, [25, 50, 75])
    iqr = q3 - q1
    w_lo = max(vals.min(), q1 - 1.5 * iqr)
    w_hi = min(vals.max(), q3 + 1.5 * iqr)
    outliers = vals[(vals < w_lo) | (vals > w_hi)]

    kde = gaussian_kde(vals, bw_method=0.22)
    y_min = max(-0.24, vals.min() - 0.16)
    y_max = min(2.26, vals.max() + 0.18)
    y_grid = np.linspace(y_min, y_max, 180)
    dens = kde(y_grid)
    dens = dens / max(dens.max(), 1e-12) * max_half_w

    ax.fill_betweenx(
        y_grid,
        x_pos - dens,
        x_pos + dens,
        facecolor=fill_color,
        edgecolor=edge_color,
        linewidth=0.72,
        alpha=0.92,
        zorder=2,
    )
    # Whiskers
    ax.plot([x_pos, x_pos], [w_lo, q1], color=edge_color, lw=0.9, zorder=3)
    ax.plot([x_pos, x_pos], [q3, w_hi], color=edge_color, lw=0.9, zorder=3)
    # Box
    bw = 0.088
    box = mpatches.Rectangle(
        (x_pos - bw * 0.5, q1),
        bw,
        iqr,
        facecolor="#FFFFFF",
        edgecolor=edge_color,
        linewidth=0.92,
        zorder=4,
    )
    ax.add_patch(box)
    # Median line
    ax.plot([x_pos - bw * 0.5, x_pos + bw * 0.5], [med, med], color=edge_color, lw=1.65, zorder=5)
    # Outlier dots (subsample lightly if huge so crisp circles match publication look)
    if len(outliers) > 0:
        if len(outliers) > 36:
            outliers = np.sort(outliers)[np.linspace(0, len(outliers) - 1, 36).astype(int)]
        ax.scatter(
            np.full(len(outliers), x_pos),
            outliers,
            s=7.5,
            facecolor=edge_color,
            edgecolor=edge_color,
            linewidths=0.25,
            alpha=0.88,
            zorder=4,
        )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20260748)
    cols = _resolve_colors()

    fig = plt.figure(figsize=(13.95, 9.0), facecolor="#FFFFFF")

    # Invisible corner anchors so bbox_inches="tight" preserves the exact 1.55 aspect ratio
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_anchor.set_axis_off()
    ax_anchor.set_xlim(0, 1)
    ax_anchor.set_ylim(0, 1)
    ax_anchor.plot([0.002, 0.998], [0.002, 0.998], linestyle="none", marker=".", markersize=0.6, color="#FEFEFE")

    # ------------------------------------------------------------------
    # Top row: Panels a, b, c, d, e (grouped bar charts across deciles)
    # ------------------------------------------------------------------
    deciles = np.arange(1, 11)
    bar_w = 0.40

    top_specs = [
        (
            "a",
            "半稳态失效样本 (%)",
            np.array([12.9, 14.5, 12.5, 13.4, 11.0, 8.7, 9.7, 8.1, 7.6, 3.6]),
            np.array([21.4, 15.0, 13.7, 12.2, 9.8, 8.7, 7.0, 3.2, 3.3, 2.4]),
            [0, 5, 10, 15, 20],
            (-0.75, 22.8),
        ),
        (
            "b",
            "全稳态失效样本 (%)",
            np.array([15.2, 15.0, 13.7, 12.2, 11.5, 10.0, 8.6, 7.1, 5.7, 2.0]),
            np.array([17.3, 15.1, 13.1, 11.7, 11.2, 9.1, 7.2, 5.8, 4.9, 2.5]),
            [0, 5, 10, 15],
            (-0.60, 18.2),
        ),
        (
            "c",
            "核心关键节点 (%)",
            np.array([17.6, 14.0, 14.6, 14.3, 14.3, 11.0, 9.3, 7.0, 0.8, 0.1]),
            np.array([34.4, 14.6, 10.1, 9.9, 8.3, 8.0, 5.6, 4.9, 1.6, 0.8]),
            [0, 10, 20, 30],
            (-1.25, 36.4),
        ),
        (
            "d",
            "冗余非关键节点 (%)",
            np.array([2.4, 2.8, 3.1, 4.4, 5.4, 6.4, 10.8, 13.9, 23.6, 40.0]),
            np.array([3.4, 3.0, 3.3, 4.4, 4.6, 7.7, 11.3, 8.8, 13.0, 23.8]),
            [0, 10, 20, 30, 40],
            (-1.45, 42.2),
        ),
        (
            "e",
            "低敏边缘节点 (%)",
            np.array([0.0, 0.0, 0.0, 0.0, 0.1, 0.5, 1.1, 2.4, 34.5, 99.6]),
            np.array([0.0, 0.0, 0.0, 0.8, 2.3, 9.6, 19.6, 15.1, 1.9, 0.0]),
            [0, 30, 60, 90],
            (-3.4, 106.0),
        ),
    ]

    x_left_all = 0.048
    x_right_all = 0.922
    top_y0 = 0.735
    top_h = 0.223
    gap_top = 0.042
    w_top = (x_right_all - x_left_all - 4 * gap_top) / 5.0

    for idx, (label, ylabel, vals_a, vals_b, yticks, ylim) in enumerate(top_specs):
        ax_x0 = x_left_all + idx * (w_top + gap_top)
        ax = fig.add_axes([ax_x0, top_y0, w_top, top_h])
        _style_box_axes(ax, tick_size=7.4)
        ax.bar(
            deciles - bar_w * 0.5,
            vals_a,
            width=bar_w,
            color=cols["a_fill"],
            edgecolor=cols["a_edge"],
            linewidth=0.45,
            zorder=2,
        )
        ax.bar(
            deciles + bar_w * 0.5,
            vals_b,
            width=bar_w,
            color=cols["b_fill"],
            edgecolor=cols["b_edge"],
            linewidth=0.45,
            zorder=2,
        )
        ax.set_xlim(0.25, 10.75)
        ax.set_xticks(deciles)
        ax.set_xticklabels([str(d) for d in deciles], fontsize=7.2)
        ax.set_ylim(*ylim)
        ax.set_yticks(yticks)
        ax.set_yticklabels([str(y) for y in yticks], fontsize=7.2)
        ax.set_xlabel("十分位组", fontsize=8.4, labelpad=3.2, color="#1A1A1A")
        ax.set_ylabel(ylabel, fontsize=8.4, labelpad=3.5, color="#1A1A1A")
        fig.text(ax_x0 - 0.032, top_y0 + top_h + 0.011, label, fontsize=13.5, fontweight="bold", ha="left", va="bottom", color="#111111")

    # Legend for top row (placed to the right of panel e)
    top_handles = [
        mpatches.Patch(facecolor=cols["a_fill"], edgecolor=cols["a_edge"], linewidth=0.65, label="模型A"),
        mpatches.Patch(facecolor=cols["b_fill"], edgecolor=cols["b_edge"], linewidth=0.65, label="模型B"),
    ]
    leg_top = fig.legend(
        handles=top_handles,
        title="评分模型",
        loc="center left",
        bbox_to_anchor=(x_right_all + 0.008, top_y0 + top_h * 0.50),
        frameon=False,
        fontsize=7.8,
        title_fontsize=8.2,
        handlelength=1.45,
        handleheight=1.45,
        labelspacing=0.65,
        handletextpad=0.55,
    )
    leg_top._legend_box.align = "left"

    # ------------------------------------------------------------------
    # Middle row: Panel f (paired violins with embedded white boxplots)
    # ------------------------------------------------------------------
    mid_y0 = 0.358
    mid_h = 0.298
    ax_f = fig.add_axes([x_left_all, mid_y0, x_right_all - x_left_all, mid_h])
    _style_box_axes(ax_f, tick_size=7.6)

    for d in deciles:
        va = _sample_decile_a(rng, d)
        vb = _sample_decile_b(rng, d)
        _draw_single_violin(ax_f, d - 0.195, va, cols["a_fill"], cols["a_edge"], max_half_w=0.162)
        _draw_single_violin(ax_f, d + 0.195, vb, cols["b_fill"], cols["b_edge"], max_half_w=0.162)

    ax_f.set_xlim(0.40, 10.60)
    ax_f.set_xticks(deciles)
    ax_f.set_xticklabels([str(d) for d in deciles], fontsize=7.6)
    ax_f.set_ylim(-0.31, 2.38)
    ax_f.set_yticks([0.0, 0.5, 1.0, 1.5, 2.0])
    ax_f.set_yticklabels(["0.0", "0.5", "1.0", "1.5", "2.0"], fontsize=7.6)
    ax_f.set_xlabel("十分位组", fontsize=8.8, labelpad=4.0, color="#1A1A1A")
    ax_f.set_ylabel("约束偏移指标", fontsize=8.8, labelpad=5.0, color="#1A1A1A")
    fig.text(x_left_all - 0.032, mid_y0 + mid_h + 0.011, "f", fontsize=13.5, fontweight="bold", ha="left", va="bottom", color="#111111")

    f_proxy_a = mpatches.Patch(label="模型A")
    f_proxy_b = mpatches.Patch(label="模型B")
    leg_f = fig.legend(
        handles=[f_proxy_a, f_proxy_b],
        handler_map={
            f_proxy_a: _BoxplotLegendHandler(cols["a_edge"]),
            f_proxy_b: _BoxplotLegendHandler(cols["b_edge"]),
        },
        title="评分模型",
        loc="center left",
        bbox_to_anchor=(x_right_all + 0.008, mid_y0 + mid_h * 0.50),
        frameon=False,
        fontsize=7.8,
        title_fontsize=8.2,
        handlelength=1.45,
        handleheight=1.65,
        labelspacing=0.65,
        handletextpad=0.55,
    )
    leg_f._legend_box.align = "left"

    # ------------------------------------------------------------------
    # Bottom row: Panels g and h (scatter + LOESS smooth + CI ribbon)
    # ------------------------------------------------------------------
    bot_y0 = 0.056
    bot_h = 0.228
    g_w = 0.386
    h_x0 = 0.538
    h_w = x_right_all - h_x0

    pct = np.arange(1, 101, dtype=float)
    t = pct / 100.0

    # Panel g data
    g_a_base = 0.145 + 0.23 * t + 0.135 * (t ** 2.4)
    g_b_base = 0.120 + 0.25 * t + 0.125 * (t ** 2.6)
    g_c_base = 0.070 + 0.27 * t + 0.39 * (t ** 4.2)

    g_a_y = np.clip(g_a_base + rng.normal(0.0, 0.032 + 0.018 * t, size=100), 0.05, 0.88)
    g_b_y = np.clip(g_b_base + rng.normal(0.0, 0.028 + 0.016 * t, size=100), 0.05, 0.88)
    g_c_y = np.clip(g_c_base + rng.normal(0.0, 0.026 + 0.040 * (t ** 2.0), size=100), 0.04, 0.89)

    # Panel h data
    h_a_base = 0.96 + 0.72 * t + 0.45 * (t ** 2.2)
    h_b_base = 1.18 - 0.82 * t + 1.92 * (t ** 1.85) - 0.06 * np.sin(np.pi * t)
    h_c_base = 0.76 + 1.90 * t - 0.58 * (t ** 1.9)

    h_a_y = np.clip(h_a_base + rng.normal(0.0, 0.095 + 0.055 * t, size=100), 0.62, 2.58)
    h_b_y = np.clip(h_b_base + rng.normal(0.0, 0.110 + 0.055 * t, size=100), 0.62, 2.58)
    h_c_y = np.clip(h_c_base + rng.normal(0.0, 0.165 + 0.095 * t, size=100), 0.60, 2.55)

    bot_configs = [
        (
            "g",
            x_left_all,
            g_w,
            "单位长度正向漂移",
            [0.25, 0.50, 0.75],
            ["0.25", "0.50", "0.75"],
            (0.015, 0.905),
            [
                ("模型A", g_a_y, cols["a_fill"], cols["a_edge"]),
                ("模型B", g_b_y, cols["b_fill"], cols["b_edge"]),
                ("基准C", g_c_y, cols["c_fill"], cols["c_edge"]),
            ],
            [0.90, 0.93, 0.95],
        ),
        (
            "h",
            h_x0,
            h_w,
            "单位长度负向漂移",
            [1.0, 1.5, 2.0, 2.5],
            ["1.0", "1.5", "2.0", "2.5"],
            (0.54, 2.66),
            [
                ("模型A", h_a_y, cols["a_fill"], cols["a_edge"]),
                ("模型B", h_b_y, cols["b_fill"], cols["b_edge"]),
                ("基准D", h_c_y, cols["c_fill"], cols["c_edge"]),
            ],
            [0.94, 0.88, 0.85],
        ),
    ]

    for label, ax_x0, ax_w, ylabel, yticks, yticklabels, ylim, series_list, r_hints in bot_configs:
        ax = fig.add_axes([ax_x0, bot_y0, ax_w, bot_h])
        _style_box_axes(ax, tick_size=7.6)

        leg_proxies = []
        leg_handlers = {}
        stat_lines = []

        for s_name, y_vals, c_fill, c_edge in series_list:
            ax.scatter(
                pct,
                y_vals,
                s=22,
                facecolor=c_fill,
                edgecolor=c_edge,
                linewidths=0.45,
                alpha=0.58,
                zorder=2,
            )
            xg, yg, y_lo, y_hi = _compute_loess_band(pct, y_vals, frac=0.38, n_grid=120, ci_scale=1.96)
            ax.fill_between(xg, y_lo, y_hi, color=c_fill, alpha=0.32, linewidth=0, zorder=3)
            ax.plot(xg, yg, color=c_edge, lw=2.05, zorder=4)

            r_val, _ = pearsonr(pct, y_vals)
            stat_lines.append((c_edge, r_val))

            prx = mpatches.Patch(label=s_name)
            leg_proxies.append(prx)
            leg_handlers[prx] = _ScatterSmoothLegendHandler(c_fill, c_edge)

        # Top-left correlation annotation (exact Nature Genetics style)
        y_span = ylim[1] - ylim[0]
        for k, (c_edge, r_val) in enumerate(stat_lines):
            yy = ylim[1] - (0.075 + k * 0.088) * y_span
            ax.plot([2.0, 5.2], [yy, yy], color=c_edge, lw=1.45, zorder=6)
            r_disp = f"{r_val:.2f}".rstrip("0").rstrip(".") if f"{r_val:.2f}".endswith("0") else f"{r_val:.2f}"
            ax.text(
                6.8,
                yy,
                f"$R = {r_disp},\\ P < 2.2 \\times 10^{{-16}}$",
                fontsize=7.3,
                color="#1A1A1A",
                va="center",
                ha="left",
                zorder=6,
            )

        ax.set_xlim(-3.0, 103.5)
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.set_xticklabels(["0", "25%", "50%", "75%", "100%"], fontsize=7.6)
        ax.set_ylim(*ylim)
        ax.set_yticks(yticks)
        ax.set_yticklabels(yticklabels, fontsize=7.6)
        ax.set_xlabel("百分位", fontsize=8.8, labelpad=4.0, color="#1A1A1A")
        ax.set_ylabel(ylabel, fontsize=8.8, labelpad=5.0, color="#1A1A1A")
        fig.text(ax_x0 - 0.032, bot_y0 + bot_h + 0.011, label, fontsize=13.5, fontweight="bold", ha="left", va="bottom", color="#111111")

        leg = fig.legend(
            handles=leg_proxies,
            handler_map=leg_handlers,
            title="评分模型",
            loc="center left",
            bbox_to_anchor=(ax_x0 + ax_w + 0.008, bot_y0 + bot_h * 0.50),
            frameon=False,
            fontsize=7.8,
            title_fontsize=8.2,
            handlelength=1.45,
            handleheight=1.55,
            labelspacing=0.65,
            handletextpad=0.55,
        )
        leg._legend_box.align = "left"

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
