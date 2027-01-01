import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Polygon, Circle
import matplotlib.ticker as mticker
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.stats import gaussian_kde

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
plt.rcParams["axes.linewidth"] = 0.75
plt.rcParams["xtick.major.width"] = 0.75
plt.rcParams["ytick.major.width"] = 0.75
plt.rcParams["xtick.minor.width"] = 0.55
plt.rcParams["ytick.minor.width"] = 0.55
plt.rcParams["xtick.major.size"] = 2.6
plt.rcParams["ytick.major.size"] = 2.6
plt.rcParams["xtick.minor.size"] = 1.6
plt.rcParams["ytick.minor.size"] = 1.6
plt.rcParams["xtick.direction"] = "out"
plt.rcParams["ytick.direction"] = "out"


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))


def _tint(hex_color, amount=0.72):
    r, g, b = _hex_to_rgb(hex_color)
    return (
        r + (1.0 - r) * amount,
        g + (1.0 - g) * amount,
        b + (1.0 - b) * amount,
    )


def _darken(hex_color, factor=0.72):
    r, g, b = _hex_to_rgb(hex_color)
    return (r * factor, g * factor, b * factor)


def _resolve_colors():
    is_recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        or os.environ.get("NMA_FIG_CMAP", "").strip()
    )
    if not is_recolor:
        return {
            "recolor": False,
            "ctrl": "#161616",
            "ctrl_fill": "#BDBDBD",
            "amber": "#D68B0C",
            "amber_fill": "#F5DEB3",
            "amber_bar_fill": "#F7E8CE",
            "mock": "#999795",
            "mock_fill": "#DCDAD8",
            "red": "#C02022",
            "red_dark": "#841811",
            "red_fill": "#E8B5B5",
            "blue": "#2C2F86",
            "blue_dark": "#23246F",
            "blue_fill": "#BFC3E2",
            "volc_gray": "#A0A0A0",
            "bar_ctrl_fill": "#BCBCBE",
            "ax_bg": "#FFFFFF",
        }
    pal = list(get_palette("auto"))
    if len(pal) < 5:
        pal = (pal * 5)[:5]
    c0, c1, c2, c3, c4 = pal[0], pal[1], pal[2], pal[3], pal[4]
    return {
        "recolor": True,
        "ctrl": c0,
        "ctrl_fill": _tint(c0, 0.55),
        "amber": c1,
        "amber_fill": _tint(c1, 0.45),
        "amber_bar_fill": _tint(c1, 0.58),
        "mock": c4,
        "mock_fill": _tint(c4, 0.62),
        "red": c2,
        "red_dark": _darken(c2, 0.72),
        "red_fill": _tint(c2, 0.55),
        "blue": c3,
        "blue_dark": _darken(c3, 0.72),
        "blue_fill": _tint(c3, 0.55),
        "volc_gray": _tint(c4, 0.30),
        "bar_ctrl_fill": _tint(c0, 0.52),
        "ax_bg": _tint(c1, 0.90),
    }


def _clean_ax(ax, bg="#FFFFFF", top=False, right=False):
    ax.set_facecolor(bg)
    ax.spines["top"].set_visible(top)
    ax.spines["right"].set_visible(right)
    ax.spines["left"].set_linewidth(0.75)
    ax.spines["bottom"].set_linewidth(0.75)
    if top:
        ax.spines["top"].set_linewidth(0.75)
    if right:
        ax.spines["right"].set_linewidth(0.75)


def _add_panel_letter(fig, x, y, letter):
    fig.text(
        x,
        y,
        letter,
        fontsize=10.5,
        fontweight="bold",
        color="#111111",
        ha="left",
        va="top",
    )


def _draw_pvalue(ax, x1, x2, y, text, h=0.0, fs=6.2, lw=0.68):
    if h > 0:
        ax.plot([x1, x1, x2, x2], [y - h, y, y, y - h], color="#1A1A1A", lw=lw, clip_on=False)
    else:
        ax.plot([x1, x2], [y, y], color="#1A1A1A", lw=lw, clip_on=False)
    ax.text(
        (x1 + x2) / 2.0,
        y + (abs(ax.get_ylim()[1] - ax.get_ylim()[0]) * 0.022),
        text,
        ha="center",
        va="bottom",
        fontsize=fs,
        color="#111111",
        clip_on=False,
    )


def _flow_contour(ax, x, y, color, levels=8, grid_res=70, xlim=(0, 1), ylim=(0, 1), lw=0.65, scatter_n=60, rng=None, show_outliers=True):
    gx = np.linspace(xlim[0], xlim[1], grid_res)
    gy = np.linspace(ylim[0], ylim[1], grid_res)
    X, Y = np.meshgrid(gx, gy)
    H, _, _ = np.histogram2d(x, y, bins=grid_res, range=[[xlim[0], xlim[1]], [ylim[0], ylim[1]]])
    H = gaussian_filter(H.T, sigma=1.35)
    hmax = H.max()
    if hmax > 0:
        lvls = np.linspace(hmax * 0.08, hmax * 0.92, levels)
        ax.contour(X, Y, H, levels=lvls, colors=[color], linewidths=lw, zorder=3)
    if show_outliers and scatter_n > 0:
        if rng is None:
            idx = np.arange(min(scatter_n, len(x)))
        else:
            idx = rng.choice(len(x), size=min(scatter_n, len(x)), replace=False)
        ax.scatter(x[idx], y[idx], s=1.0, c=color, alpha=0.55, linewidths=0, zorder=2, rasterized=False)


def _kde_curve(samples, grid, bw=0.22):
    kde = gaussian_kde(samples, bw_method=bw)
    vals = kde(grid)
    if vals.max() > 0:
        vals = vals / vals.max() * 98.0
    return vals


def _km_curve(times, events, t_max=90.0):
    t_grid = np.array([0.0])
    s_grid = np.array([100.0])
    censor_t = []
    censor_s = []
    n_at_risk = len(times)
    surv = 100.0
    order = np.argsort(times)
    times = np.asarray(times)[order]
    events = np.asarray(events)[order]
    i = 0
    while i < len(times):
        t_cur = times[i]
        d = 0
        c = 0
        while i < len(times) and times[i] == t_cur:
            if events[i] == 1:
                d += 1
            else:
                c += 1
            i += 1
        if d > 0:
            t_grid = np.append(t_grid, [t_cur, t_cur])
            new_surv = surv * (1.0 - d / n_at_risk)
            s_grid = np.append(s_grid, [surv, new_surv])
            surv = new_surv
        if c > 0:
            censor_t.append(t_cur)
            censor_s.append(surv)
        n_at_risk -= (d + c)
    if t_grid[-1] < t_max and surv > 0:
        t_grid = np.append(t_grid, t_max)
        s_grid = np.append(s_grid, surv)
    return t_grid, s_grid, censor_t, censor_s


def main():
    rng = np.random.default_rng(20261226)
    C = _resolve_colors()
    bg = C["ax_bg"]

    fig = plt.figure(figsize=(11.71, 10.0), facecolor="#FFFFFF" if not C["recolor"] else _tint(C["ctrl"], 0.94))

    # =========================================================================
    # PANEL a: Dual Flow Contour Plots with slanted gates
    # =========================================================================
    _add_panel_letter(fig, 0.006, 0.992, "a")
    fig.text(0.168, 0.985, "模块M19", ha="center", va="top", fontsize=7.6, color="#111111")
    fig.add_artist(plt.Line2D([0.056, 0.280], [0.967, 0.967], color="#1A1A1A", lw=0.75))

    gate_pts = np.array([[0.30, 0.05], [0.59, 0.05], [0.89, 0.96], [0.60, 0.96]])

    ax_a1 = fig.add_axes([0.056, 0.840, 0.106, 0.106])
    _clean_ax(ax_a1, bg=bg, top=True, right=True)
    x_a1 = rng.normal(0.50, 0.048, 2200)
    y_a1 = rng.normal(0.20, 0.055, 2200)
    x_a1_lo = rng.normal(0.32, 0.04, 42)
    y_a1_lo = rng.normal(0.16, 0.045, 42)
    ax_a1.add_patch(Polygon(gate_pts, closed=True, facecolor=_tint(C["ctrl"], 0.88), edgecolor="#1A1A1A", lw=0.8, zorder=1))
    _flow_contour(ax_a1, np.r_[x_a1, x_a1_lo], np.r_[y_a1, y_a1_lo], C["ctrl"], levels=10, grid_res=65, scatter_n=35, rng=rng)
    ax_a1.set_xlim(0.0, 1.0)
    ax_a1.set_ylim(0.0, 1.0)
    ax_a1.set_title("基准组", fontsize=7.4, pad=3.2, color="#111111")
    ax_a1.set_xticks([0.28, 0.62, 0.90])
    ax_a1.set_xticklabels([r"$10^3$", r"$10^4$", r"$10^5$"], fontsize=6.2)
    ax_a1.set_yticks([0.20, 0.50, 0.80])
    ax_a1.set_yticklabels([r"$10^3$", r"$10^4$", r"$10^5$"], fontsize=6.2)
    ax_a1.set_ylabel("侧向散射信号", fontsize=7.4, labelpad=2.5)
    ax_a1.text(0.45, 0.84, "1.9%", fontsize=6.6, ha="center", va="center", color="#111111")
    ax_a1.text(0.75, 0.84, "98.1%", fontsize=6.6, ha="center", va="center", color="#111111")

    ax_a2 = fig.add_axes([0.174, 0.840, 0.106, 0.106])
    _clean_ax(ax_a2, bg=bg, top=True, right=True)
    x_a2_lo = rng.normal(0.32, 0.068, 1400)
    y_a2_lo = rng.normal(0.21, 0.068, 1400)
    x_a2_hi = rng.normal(0.50, 0.050, 820)
    y_a2_hi = rng.normal(0.22, 0.058, 820)
    ax_a2.add_patch(Polygon(gate_pts, closed=True, facecolor=_tint(C["amber"], 0.84), edgecolor="#1A1A1A", lw=0.8, zorder=1))
    _flow_contour(ax_a2, np.r_[x_a2_lo, x_a2_hi], np.r_[y_a2_lo, y_a2_hi], C["amber"], levels=10, grid_res=65, scatter_n=55, rng=rng)
    ax_a2.set_xlim(0.0, 1.0)
    ax_a2.set_ylim(0.0, 1.0)
    ax_a2.set_title("阻断组", fontsize=7.4, pad=3.2, color="#111111")
    ax_a2.set_xticks([0.28, 0.62, 0.90])
    ax_a2.set_xticklabels([r"$10^3$", r"$10^4$", r"$10^5$"], fontsize=6.2)
    ax_a2.set_yticks([0.20, 0.50, 0.80])
    ax_a2.set_yticklabels([])
    ax_a2.text(0.41, 0.84, "62.9%", fontsize=6.6, ha="center", va="center", color="#111111")
    ax_a2.text(0.75, 0.84, "37.1%", fontsize=6.6, ha="center", va="center", color="#111111")
    fig.text(0.168, 0.805, "因子F1信号强度", ha="center", va="top", fontsize=7.4, color="#111111")

    # =========================================================================
    # PANEL b: Paired dot-line comparison
    # =========================================================================
    _add_panel_letter(fig, 0.305, 0.992, "b")
    ax_b = fig.add_axes([0.365, 0.840, 0.080, 0.114])
    _clean_ax(ax_b, bg=bg)
    y_b_ctrl = np.array([70.0, 54.0, 49.5, 47.0, 35.0, 34.5])
    y_b_ko = np.array([61.5, 45.0, 42.5, 37.0, 35.0, 24.5])
    for yc, yk in zip(y_b_ctrl, y_b_ko):
        ax_b.plot([0, 1], [yc, yk], color="#1A1A1A", lw=0.75, zorder=2)
    ax_b.scatter(np.zeros(len(y_b_ctrl)), y_b_ctrl, s=22, color=C["ctrl"], zorder=3, edgecolors="none")
    ax_b.scatter(np.ones(len(y_b_ko)), y_b_ko, s=22, color=C["amber"], zorder=3, edgecolors="none")
    ax_b.set_xlim(-0.42, 1.42)
    ax_b.set_ylim(0, 82)
    ax_b.set_xticks([0, 1])
    ax_b.set_xticklabels(["基准组", "阻断组"], fontsize=6.8)
    ax_b.set_yticks([0, 20, 40, 60, 80])
    ax_b.tick_params(axis="y", labelsize=6.5)
    ax_b.set_ylabel("目标单元占比 (%)", fontsize=7.2, labelpad=2.5)
    _draw_pvalue(ax_b, 0, 1, 78, r"$P = 0.0198$", h=0, fs=6.5)

    # =========================================================================
    # PANEL c: 4 Overlaid Flow Histograms (Memory vs Exhaustion -> 稳态 vs 衰减)
    # =========================================================================
    _add_panel_letter(fig, 0.476, 0.992, "c")
    fig.text(0.675, 0.985, "稳态相关指标", ha="center", va="top", fontsize=7.6, color="#111111")
    fig.add_artist(plt.Line2D([0.506, 0.844], [0.967, 0.967], color="#1A1A1A", lw=0.75))
    fig.text(0.928, 0.985, "衰减相关指标", ha="center", va="top", fontsize=7.6, color="#111111")
    fig.add_artist(plt.Line2D([0.874, 0.982], [0.967, 0.967], color="#1A1A1A", lw=0.75))

    c_specs = [
        ("指标L1", [0.506, 0.840, 0.102, 0.102], (0.0, 1.0), [0.52, 0.82], [r"$10^4$", r"$10^5$"],
         np.r_[rng.normal(0.65, 0.055, 1600), rng.normal(0.55, 0.07, 300)],
         np.r_[rng.normal(0.35, 0.055, 1300), rng.normal(0.49, 0.075, 600)], 0.25),
        ("指标R7", [0.624, 0.840, 0.102, 0.102], (0.0, 1.0), [0.56, 0.86], [r"$10^4$", r"$10^5$"],
         np.r_[rng.normal(0.58, 0.065, 1800)],
         np.r_[rng.normal(0.45, 0.072, 1800)], 0.25),
        ("指标C1", [0.742, 0.840, 0.102, 0.102], (0.0, 1.0), [0.54, 0.84], [r"$10^4$", r"$10^5$"],
         np.r_[rng.normal(0.42, 0.048, 1200), rng.normal(0.56, 0.072, 700)],
         np.r_[rng.normal(0.39, 0.045, 1500), rng.normal(0.53, 0.075, 300)], 0.25),
        ("指标M39", [0.874, 0.840, 0.106, 0.102], (0.0, 1.0), [0.10, 0.35, 0.62], [r"$-10^4$", "0", r"$10^4$"],
         np.r_[rng.normal(0.36, 0.055, 1500), rng.normal(0.52, 0.08, 300)],
         np.r_[rng.normal(0.35, 0.05, 900), rng.normal(0.68, 0.075, 1100)], 0.24),
    ]
    gx = np.linspace(0, 1, 220)
    for idx, (xlabel, rect, xlim, xticks, xlbls, s_ctrl, s_ko, bw) in enumerate(c_specs):
        ax = fig.add_axes(rect)
        _clean_ax(ax, bg=bg)
        yc = _kde_curve(s_ctrl, gx, bw=bw)
        yk = _kde_curve(s_ko, gx, bw=bw)
        ax.fill_between(gx, 0, yc, color=C["ctrl_fill"], alpha=0.58, zorder=1)
        ax.plot(gx, yc, color=C["ctrl"], lw=0.95, zorder=3)
        ax.fill_between(gx, 0, yk, color=C["amber_fill"], alpha=0.55, zorder=2)
        ax.plot(gx, yk, color=C["amber"], lw=0.95, zorder=4)
        ax.set_xlim(*xlim)
        ax.set_ylim(0, 108)
        ax.set_xticks(xticks)
        ax.set_xticklabels(xlbls, fontsize=6.2)
        ax.set_yticks([0, 20, 40, 60, 80, 100])
        if idx in (0, 3):
            ax.tick_params(axis="y", labelsize=6.2)
        else:
            ax.set_yticklabels([])
        ax.set_xlabel(xlabel, fontsize=7.0, labelpad=2.5)

    # =========================================================================
    # PANEL d: Broken-Axis Volcano Plot (broken Y at 20, broken X at 5..6.8)
    # =========================================================================
    _add_panel_letter(fig, 0.006, 0.775, "d")
    fig.text(0.148, 0.768, "阻断组", ha="right", va="top", fontsize=7.3, fontweight="bold", color=C["amber"])
    fig.text(0.153, 0.768, "对比 基准组", ha="left", va="top", fontsize=7.3, color="#111111")

    # Volcano synthetic data (reproducible, matching dense funnel + upper hits)
    n_bg = 1350
    vx_left = -np.abs(rng.exponential(0.65, n_bg // 2)) - 0.05
    vx_right = np.abs(rng.exponential(0.75, n_bg // 2)) + 0.05
    vx = np.r_[vx_left, vx_right]
    vx = np.clip(vx, -4.6, 5.1)
    vy = 0.35 + (np.abs(vx) ** 1.45) * rng.uniform(1.0, 2.7, len(vx)) + rng.exponential(1.2, len(vx))
    vy = np.clip(vy, 0.1, 19.3)
    # Make volcano gray points clearly below threshold or small |FC|
    sig_mask = (vy > 1.35) & (np.abs(vx) > 0.95)
    # Put extra gray cloud near bottom middle
    vx_mid = rng.normal(0.1, 0.9, 550)
    vy_mid = rng.uniform(0.1, 4.2, 550) * (1.0 - 0.25 * np.exp(-vx_mid ** 2))
    vx = np.r_[vx, vx_mid]
    vy = np.r_[vy, vy_mid]
    col_volc = np.where((vy > 1.35) & (np.abs(vx) > 0.95), C["amber"], matplotlib.colors.to_hex(C["volc_gray"]))
    # Highlighted labeled points (lower block) — desensitized neutral feature codes
    down_pts = [
        (-4.55, 14.3, "P01", -0.25, 0.95, "left"),
        (-3.60, 12.1, "J02", -1.20, 1.0, "left"),
        (-2.85, 11.4, "R07", -1.95, -1.3, "left"),
        (-2.55, 11.7, "K03", 0.55, -0.35, "left"),
        (-2.10, 8.2,  "S12", -0.25, -0.80, "left"),
        (-2.35, 6.9,  "C07", -2.35, 0.25, "left"),
        (-2.05, 5.5,  "C28", -2.65, 0.35, "left"),
        (-1.60, 4.5,  "T01", -3.10, -0.25, "left"),
        (-1.35, 3.2,  "B02", -3.35, -0.35, "left"),
        (-1.12, 2.0,  "R02", -3.55, -0.45, "left"),
    ]
    up_pts = [
        (1.90, 15.8, "B40", -1.55, -0.60, "left"),
        (2.45, 14.1, "H69", 0.65, 0.45, "left"),
        (2.05, 11.2, "J01", -0.15, 0.80, "left"),
        (2.15, 9.5,  "T03", -1.45, -0.15, "left"),
        (2.40, 7.6,  "C04", 0.55, -0.25, "left"),
        (2.25, 5.8,  "G01", -1.35, 0.55, "left"),
        (3.15, 5.4,  "N41", 0.35, 0.15, "left"),
        (2.60, 4.0,  "E02", 0.30, -0.15, "left"),
        (2.35, 2.5,  "T02", 0.35, -0.05, "left"),
        (4.15, 1.85, "L03", 0.25, 2.95, "left"),
        (3.85, 1.55, "J09", -0.2, -0.75, "left"),
    ]
    # Upper block hits (y in 20..125)
    upper_hits = [
        (-0.85, 30.0, "G04\nG07\nG08", -1.85, 14.0, "right"),
        (2.85, 55.0,  "D24", -1.55, 8.0, "left"),
        (3.12, 46.0,  "", 0, 0, "left"),
        (4.70, 52.0,  "N42", 0.45, -1.0, "left"),
        (5.45, 82.0,  "F05", 0.55, -2.0, "left"),
        (5.98, 96.0,  "F06", 0.45, -1.5, "left"),
    ]
    upper_gray_x = rng.uniform(-1.3, 4.2, 18)
    upper_gray_y = rng.uniform(20.5, 42.0, 18)
    upper_amb_x = np.array([-0.85, 2.85, 3.12, 4.70, 5.45, 5.98, 2.55, 3.35, 3.65, 2.95, 2.25, 3.80])
    upper_amb_y = np.array([30.0, 55.0, 46.0, 52.0, 82.0, 96.0, 38.0, 29.0, 25.0, 23.0, 22.0, 34.0])

    # Create 4 sub-axes for broken X (at 5.0 -> 7.0) and broken Y (at 20 -> 20)
    # Wait: in orig, right X strip only shows 5..10; F05/F06 sit right inside right X strip!
    d_x0, d_w_l, d_gap_x, d_w_r = 0.056, 0.200, 0.008, 0.032
    d_y0, d_h_b, d_gap_y, d_h_t = 0.478, 0.133, 0.008, 0.130

    ax_d_tl = fig.add_axes([d_x0, d_y0 + d_h_b + d_gap_y, d_w_l, d_h_t])
    ax_d_tr = fig.add_axes([d_x0 + d_w_l + d_gap_x, d_y0 + d_h_b + d_gap_y, d_w_r, d_h_t])
    ax_d_bl = fig.add_axes([d_x0, d_y0, d_w_l, d_h_b])
    ax_d_br = fig.add_axes([d_x0 + d_w_l + d_gap_x, d_y0, d_w_r, d_h_b])

    for a in (ax_d_tl, ax_d_tr, ax_d_bl, ax_d_br):
        a.set_facecolor(bg)
        a.spines["top"].set_visible(False)
        a.spines["right"].set_visible(False)
        a.spines["left"].set_linewidth(0.75)
        a.spines["bottom"].set_linewidth(0.75)
    ax_d_tl.spines["bottom"].set_visible(False)
    ax_d_tl.set_xticks([])
    ax_d_tr.spines["left"].set_visible(False)
    ax_d_tr.spines["bottom"].set_visible(False)
    ax_d_tr.set_xticks([])
    ax_d_tr.set_yticks([])
    ax_d_br.spines["left"].set_visible(False)
    ax_d_br.set_yticks([])

    # Plot lower-left
    ax_d_bl.scatter(vx, vy, s=4.0, c=col_volc, alpha=0.82, linewidths=0, zorder=2)
    ax_d_bl.axvline(-0.45, color="#1A1A1A", ls=":", lw=0.95, zorder=3)
    ax_d_bl.axvline(0.45, color="#1A1A1A", ls=":", lw=0.95, zorder=3)
    ax_d_bl.axhline(1.30, color="#1A1A1A", ls=":", lw=0.95, zorder=3)
    ax_d_br.axhline(1.30, color="#1A1A1A", ls=":", lw=0.95, zorder=3)
    ax_d_tl.axvline(-0.45, color="#1A1A1A", ls=":", lw=0.95, zorder=3)
    ax_d_tl.axvline(0.45, color="#1A1A1A", ls=":", lw=0.95, zorder=3)

    # Plot upper-left (remap upper_amb_x <= 5.0)
    ax_d_tl.scatter(upper_gray_x, upper_gray_y, s=5.0, color=C["volc_gray"], alpha=0.85, linewidths=0, zorder=2)
    m_ul = upper_amb_x <= 4.95
    ax_d_tl.scatter(upper_amb_x[m_ul], upper_amb_y[m_ul], s=14.0, c=C["amber"], edgecolors=_darken(C["amber"], 0.8), linewidths=0.35, zorder=4)
    # Upper-right (x in [5.0, 10.5]) — shift F05/F06 nicely inside
    ax_d_tr.scatter([5.45, 6.95], [82.0, 96.0], s=16.0, c=C["amber"], edgecolors=_darken(C["amber"], 0.8), linewidths=0.35, zorder=4)
    ax_d_tr.text(6.05, 80.5, "F05", fontsize=5.8, style="italic", color="#111111", va="center", ha="left", clip_on=False)
    ax_d_tr.text(7.55, 95.5, "F06", fontsize=5.8, style="italic", color="#111111", va="center", ha="left", clip_on=False)

    # Key labeled lower hits with leader lines
    for px, py, lbl, dx, dy, ha in down_pts + up_pts:
        ax_d_bl.scatter([px], [py], s=13.0, c=C["amber"], edgecolors=_darken(C["amber"], 0.82), linewidths=0.35, zorder=5)
        ax_d_bl.annotate(
            lbl,
            xy=(px, py),
            xytext=(px + dx, py + dy),
            fontsize=5.6,
            style="italic",
            color="#111111",
            ha=ha,
            va="center",
            arrowprops=dict(arrowstyle="-", color="#222222", lw=0.50, shrinkA=1, shrinkB=2),
            zorder=6,
            clip_on=False,
        )
    # Upper-left labels
    ax_d_tl.annotate("G04\nG07\nG08", xy=(-0.85, 30.0), xytext=(-1.65, 33.0),
                     fontsize=5.5, style="italic", ha="right", va="center", color="#111111",
                     arrowprops=dict(arrowstyle="-", color="#222222", lw=0.50, shrinkA=1, shrinkB=2), zorder=6)
    ax_d_tl.annotate("D24", xy=(2.85, 55.0), xytext=(1.95, 58.0),
                     fontsize=5.6, style="italic", ha="right", va="center", color="#111111",
                     arrowprops=dict(arrowstyle="-", color="#222222", lw=0.50, shrinkA=1, shrinkB=2), zorder=6)
    ax_d_tl.text(4.92, 51.0, "N42", fontsize=5.6, style="italic", color="#111111", ha="left", va="center", clip_on=False)

    # Top counts inside upper-left
    ax_d_tl.text(-2.7, 114, "721 个指标", fontsize=6.4, color="#111111", ha="center", va="top")
    ax_d_tl.text(2.4, 114, "910 个指标", fontsize=6.4, color="#111111", ha="center", va="top")

    ax_d_bl.set_xlim(-5.0, 5.0)
    ax_d_bl.set_ylim(0, 19.5)
    ax_d_tl.set_xlim(-5.0, 5.0)
    ax_d_tl.set_ylim(20, 122)
    ax_d_tr.set_xlim(5.0, 10.6)
    ax_d_tr.set_ylim(20, 122)
    ax_d_br.set_xlim(5.0, 10.6)
    ax_d_br.set_ylim(0, 19.5)

    ax_d_bl.set_xticks([-5, 0, 5])
    ax_d_bl.set_xticklabels(["-5", "0", "5"], fontsize=6.4)
    ax_d_br.set_xticks([10])
    ax_d_br.set_xticklabels(["10"], fontsize=6.4)
    ax_d_bl.set_yticks([0, 5, 10, 15])
    ax_d_bl.tick_params(axis="y", labelsize=6.4)
    ax_d_tl.set_yticks([20, 50, 100])
    ax_d_tl.tick_params(axis="y", labelsize=6.4)

    # Axis break ticks
    fig.add_artist(plt.Line2D([d_x0 - 0.004, d_x0 + 0.004], [d_y0 + d_h_b - 0.001, d_y0 + d_h_b + 0.003], color="#1A1A1A", lw=0.85))
    fig.add_artist(plt.Line2D([d_x0 - 0.004, d_x0 + 0.004], [d_y0 + d_h_b + d_gap_y - 0.003, d_y0 + d_h_b + d_gap_y + 0.001], color="#1A1A1A", lw=0.85))
    bx_l = d_x0 + d_w_l
    bx_r = d_x0 + d_w_l + d_gap_x
    fig.add_artist(plt.Line2D([bx_l - 0.002, bx_l + 0.002], [d_y0 - 0.005, d_y0 + 0.005], color="#1A1A1A", lw=0.85))
    fig.add_artist(plt.Line2D([bx_r - 0.002, bx_r + 0.002], [d_y0 - 0.005, d_y0 + 0.005], color="#1A1A1A", lw=0.85))

    fig.text(0.015, 0.585, r"$-\log_{10}(P_{\mathrm{adj}})$", rotation=90, ha="center", va="center", fontsize=7.5, color="#111111")
    fig.text(0.165, 0.455, r"$\log_2(\mathrm{FC})$", ha="center", va="top", fontsize=7.4, color="#111111")

    # Directional arrows beneath panel d
    fig.text(0.105, 0.419, "阻断组中下调", ha="center", va="top", fontsize=6.4, color="#111111")
    fig.add_artist(patches.FancyArrowPatch((0.152, 0.426), (0.056, 0.426), arrowstyle="-|>", mutation_scale=7.5, lw=0.8, color="#111111"))
    fig.text(0.220, 0.419, "阻断组中上调", ha="center", va="top", fontsize=6.4, color="#111111")
    fig.add_artist(patches.FancyArrowPatch((0.172, 0.426), (0.268, 0.426), arrowstyle="-|>", mutation_scale=7.5, lw=0.8, color="#111111"))

    # =========================================================================
    # PANEL e: Two stacked paired line plots (Naive-like & Exhausted-like)
    # =========================================================================
    _add_panel_letter(fig, 0.318, 0.775, "e")
    e_specs = [
        ([0.378, 0.628, 0.074, 0.115], "初始态特征", [1.13, 1.11, 1.03], [0.89, 0.85, 0.81], (0.7, 1.3), [0.7, 0.9, 1.1, 1.3], r"$P = 0.0461$", 1.24),
        ([0.378, 0.456, 0.074, 0.115], "衰减态特征", [0.64, 0.64, 0.60], [0.79, 0.78, 0.77], (0.5, 0.9), [0.5, 0.6, 0.7, 0.8, 0.9], r"$P = 0.0223$", 0.85),
    ]
    for rect, title, y1, y2, ylim, yticks, ptxt, py in e_specs:
        ax = fig.add_axes(rect)
        _clean_ax(ax, bg=bg)
        for a, b in zip(y1, y2):
            ax.plot([0, 1], [a, b], color="#1A1A1A", lw=0.85, zorder=2)
        ax.scatter(np.zeros(len(y1)), y1, s=20, color=C["ctrl"], zorder=3, edgecolors="none")
        ax.scatter(np.ones(len(y2)), y2, s=20, color=C["amber"], zorder=3, edgecolors="none")
        ax.set_xlim(-0.42, 1.42)
        ax.set_ylim(*ylim)
        ax.set_yticks(yticks)
        ax.tick_params(axis="y", labelsize=6.3)
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["基准组", "阻断组"], fontsize=6.6)
        ax.set_title(title, fontsize=7.4, pad=5.0, color="#111111")
        ax.set_ylabel("富集评分", fontsize=7.2, labelpad=2.5)
        _draw_pvalue(ax, 0, 1, py, ptxt, h=0, fs=6.2)

    # =========================================================================
    # PANEL f: Two stacked bar + dot plots (输出A & 输出B)
    # =========================================================================
    _add_panel_letter(fig, 0.464, 0.775, "f")
    f_specs = [
        ([0.536, 0.628, 0.068, 0.115], [20600, 22400, 25600], [11600, 12800, 14400],
         (0, 30500), [0, 10000, 20000, 30000], ["0", "10,000", "20,000", "30,000"], "输出A (pg/mL)", r"$P = 0.0092$", 28800),
        ([0.536, 0.456, 0.068, 0.115], [7000, 7900, 9100], [1100, 1750, 3400],
         (0, 10200), [0, 2000, 4000, 6000, 8000, 10000], ["0", "2,000", "4,000", "6,000", "8,000", "10,000"], "输出B (pg/mL)", r"$P = 0.0045$", 9600),
    ]
    for rect, vc, vk, ylim, yticks, ylbls, ylabel, ptxt, py in f_specs:
        ax = fig.add_axes(rect)
        _clean_ax(ax, bg=bg)
        mc, sc = np.mean(vc), np.std(vc, ddof=1)
        mk, sk = np.mean(vk), np.std(vk, ddof=1)
        ax.bar([0], [mc], width=0.66, facecolor=C["bar_ctrl_fill"], edgecolor=C["ctrl"], lw=0.85, zorder=2)
        ax.bar([1], [mk], width=0.66, facecolor=C["amber_bar_fill"], edgecolor=C["amber"], lw=0.85, zorder=2)
        ax.errorbar([0], [mc], yerr=[sc], fmt="none", ecolor="#1A1A1A", elinewidth=0.85, capsize=2.8, capthick=0.85, zorder=4)
        ax.errorbar([1], [mk], yerr=[sk], fmt="none", ecolor=C["amber"], elinewidth=0.85, capsize=2.8, capthick=0.85, zorder=4)
        ax.scatter(np.array([-0.10, 0.02, 0.11]), vc, s=8.5, color=C["ctrl"], zorder=5, edgecolors="none")
        ax.scatter(np.array([0.90, 1.02, 1.11]), vk, s=8.5, color=C["amber"], zorder=5, edgecolors="none")
        ax.set_xlim(-0.55, 1.55)
        ax.set_ylim(*ylim)
        ax.set_yticks(yticks)
        ax.set_yticklabels(ylbls, fontsize=6.0)
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["基准组", "阻断组"], fontsize=6.6)
        ax.set_ylabel(ylabel, fontsize=7.0, labelpad=2.0)
        _draw_pvalue(ax, 0, 1, py, ptxt, h=0, fs=6.2)

    # =========================================================================
    # PANEL g: Schematic (top) + KM Survival Curve (bottom)
    # =========================================================================
    _add_panel_letter(fig, 0.650, 0.775, "g")

    # Top vector schematic — clean industrial test unit / reactor icon (no animal!)
    ax_gs = fig.add_axes([0.660, 0.661, 0.255, 0.103])
    ax_gs.set_xlim(0, 10)
    ax_gs.set_ylim(0, 4.2)
    ax_gs.axis("off")
    # Stylized test chamber module outline
    ax_gs.add_patch(FancyBboxPatch((0.55, 1.45), 1.95, 1.25, boxstyle="round,pad=0.06,rounding_size=0.22",
                                   facecolor="#FFFFFF" if not C["recolor"] else _tint(C["ctrl"], 0.88),
                                   edgecolor="#333333", lw=1.0))
    # Internal schematic nodes & links
    ax_gs.plot([0.90, 1.52, 2.15], [2.15, 1.82, 2.20], color="#444444", lw=0.75)
    for nx, ny, nc in [(0.90, 2.15, C["ctrl"]), (1.52, 1.82, C["amber"]), (2.15, 2.20, C["ctrl"])]:
        ax_gs.add_patch(Circle((nx, ny), 0.13, facecolor=nc, edgecolor="#222222", lw=0.55, zorder=4))
    # Base stand & antenna ticks
    ax_gs.plot([1.05, 2.00], [1.22, 1.22], color="#333333", lw=1.0)
    ax_gs.plot([1.22, 1.22], [1.22, 1.45], color="#333333", lw=0.9)
    ax_gs.plot([1.83, 1.83], [1.22, 1.45], color="#333333", lw=0.9)
    ax_gs.plot([0.85, 0.65], [2.75, 3.05], color="#333333", lw=0.8)
    ax_gs.add_patch(Circle((0.63, 3.08), 0.08, facecolor=C["amber"], edgecolor="#222222", lw=0.5))
    ax_gs.text(1.52, 0.78, "系统S1", ha="center", va="center", fontsize=7.0, color="#111111")

    # Timeline arrow
    ax_gs.annotate("", xy=(8.0, 2.05), xytext=(2.85, 2.05),
                   arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.1, mutation_scale=9))
    ax_gs.plot([3.65, 3.65], [1.80, 2.30], color="#111111", lw=1.0)
    ax_gs.plot([5.95, 5.95], [1.80, 2.30], color="#111111", lw=1.0)
    ax_gs.text(3.65, 2.52, r"$1 \times 10^6$" + "\n负载N6", ha="center", va="bottom", fontsize=6.6, color="#111111", linespacing=1.2)
    ax_gs.text(3.65, 1.56, "第 −5 天", ha="center", va="top", fontsize=6.6, color="#111111")
    ax_gs.text(5.95, 2.52, r"$2 \times 10^6$" + "\n模块M19", ha="center", va="bottom", fontsize=6.6, color="#111111", linespacing=1.2)
    ax_gs.text(5.95, 1.56, "第 0 天", ha="center", va="top", fontsize=6.6, color="#111111")

    # Bottom KM curve
    ax_g = fig.add_axes([0.708, 0.482, 0.192, 0.168])
    _clean_ax(ax_g, bg=bg)
    t_mock = [19, 21, 21, 21, 22, 22, 22, 22]
    e_mock = [1, 1, 1, 1, 1, 1, 1, 1]
    t_ctrl = [38, 47, 49, 51, 62, 63, 66, 71, 90]
    e_ctrl = [1, 1, 0, 0, 1, 1, 1, 1, 0]
    t_ko = [26, 41, 42, 43, 44, 45, 46, 47, 49]
    e_ko = [1, 1, 1, 1, 1, 1, 1, 1, 1]

    for times, events, col, lbl in [
        (t_mock, e_mock, C["mock"], "空白组 (n = 8)"),
        (t_ctrl, e_ctrl, C["ctrl"], "基准组 (n = 9)"),
        (t_ko, e_ko, C["amber"], "阻断组 (n = 9)"),
    ]:
        tg, sg, ct, cs = _km_curve(times, events, t_max=90.0)
        ax_g.plot(tg, sg, color=col, lw=1.15, label=lbl, zorder=3)
        for tx, sy in zip(ct, cs):
            ax_g.plot([tx, tx], [sy - 1.8, sy + 2.8], color=col, lw=0.9, zorder=4)

    ax_g.set_xlim(0, 92)
    ax_g.set_ylim(0, 108)
    ax_g.set_xticks([0, 10, 20, 30, 40, 50, 60, 70, 80, 90])
    ax_g.set_xticklabels(["0", "10", "20", "30", "40", "50", "60", "70", "80", "90"], fontsize=6.1)
    ax_g.set_yticks([0, 20, 40, 60, 80, 100])
    ax_g.tick_params(axis="y", labelsize=6.2)
    ax_g.set_xlabel("运行时间 (天)", fontsize=7.2, labelpad=2.5)
    ax_g.set_ylabel("系统存续概率 (%)", fontsize=7.2, labelpad=2.5)
    ax_g.legend(loc="upper left", bbox_to_anchor=(0.86, 0.99), frameon=False, fontsize=6.5, handlelength=1.15, handletextpad=0.45, labelspacing=0.65)
    # Bracket + p-value between KO and Ctrl
    ax_g.plot([68.5, 70.5, 70.5, 68.5], [16, 16, 38, 38], color="#1A1A1A", lw=0.65)
    ax_g.text(72.0, 27, r"$P < 0.0001$", fontsize=6.2, va="center", ha="left", color="#111111")

    # =========================================================================
    # PANEL h: 3 Stacked Offset Histogram Plots
    # =========================================================================
    _add_panel_letter(fig, 0.006, 0.362, "h")
    hx = np.linspace(0, 1, 220)
    # Plot h1: F1增强
    ax_h1 = fig.add_axes([0.044, 0.252, 0.072, 0.088])
    _clean_ax(ax_h1, bg=bg)
    ax_h1.spines["left"].set_visible(False)
    ax_h1.set_yticks([])
    curves_h1 = [
        (2.0, _kde_curve(rng.normal(0.36, 0.04, 1500), hx, 0.22), C["mock"], C["mock_fill"], 0.45),
        (1.0, _kde_curve(rng.normal(0.45, 0.045, 1500), hx, 0.22), C["ctrl"], C["ctrl_fill"], 0.45),
        (0.0, _kde_curve(rng.normal(0.55, 0.065, 1500), hx, 0.24), C["blue"], C["blue_fill"], 0.55),
    ]
    for off, yv, ec, fc, al in curves_h1:
        yn = yv / 100.0 * 1.15
        ax_h1.fill_between(hx, off, off + yn, color=fc, alpha=al, zorder=4 - off)
        ax_h1.plot(hx, off + yn, color=ec, lw=0.95, zorder=5 - off)
        ax_h1.axhline(off, color="#444444", lw=0.55, zorder=1)
    ax_h1.set_xlim(0.05, 0.95)
    ax_h1.set_ylim(-0.08, 3.25)
    ax_h1.set_xticks([0.36, 0.62, 0.84])
    ax_h1.set_xticklabels([r"$10^3$", r"$10^4$", r"$10^5$"], fontsize=6.0)
    ax_h1.set_title("F1增强", fontsize=7.0, pad=3.0)
    ax_h1.set_xlabel("F1信号", fontsize=6.8, labelpad=2.0)
    ax_h1.text(0.54, 2.38, "F1参考", fontsize=5.8, color=C["mock"], ha="left", va="center")

    # Plot h2: C1增强
    ax_h2 = fig.add_axes([0.132, 0.252, 0.072, 0.088])
    _clean_ax(ax_h2, bg=bg)
    ax_h2.spines["left"].set_visible(False)
    ax_h2.set_yticks([])
    curves_h2 = [
        (2.0, _kde_curve(rng.normal(0.32, 0.035, 1500), hx, 0.22), C["mock"], C["mock_fill"], 0.45),
        (1.0, _kde_curve(rng.normal(0.45, 0.04, 1500), hx, 0.22), C["ctrl"], C["ctrl_fill"], 0.45),
        (0.0, _kde_curve(rng.normal(0.68, 0.068, 1500), hx, 0.24), C["red"], C["red_fill"], 0.55),
    ]
    for off, yv, ec, fc, al in curves_h2:
        yn = yv / 100.0 * 1.15
        ax_h2.fill_between(hx, off, off + yn, color=fc, alpha=al, zorder=4 - off)
        ax_h2.plot(hx, off + yn, color=ec, lw=0.95, zorder=5 - off)
        ax_h2.axhline(off, color="#444444", lw=0.55, zorder=1)
    ax_h2.set_xlim(0.05, 0.95)
    ax_h2.set_ylim(-0.08, 3.25)
    ax_h2.set_xticks([0.36, 0.62, 0.84])
    ax_h2.set_xticklabels([r"$10^3$", r"$10^4$", r"$10^5$"], fontsize=6.0)
    ax_h2.set_title("C1增强", fontsize=7.0, pad=3.0)
    ax_h2.set_xlabel("C1信号", fontsize=6.8, labelpad=2.0)
    ax_h2.text(0.55, 2.38, "C1参考", fontsize=5.8, color=C["mock"], ha="left", va="center")

    # Plot h3: 响应R (4 stacked lanes)
    ax_h3 = fig.add_axes([0.220, 0.252, 0.072, 0.088])
    _clean_ax(ax_h3, bg=bg)
    ax_h3.spines["left"].set_visible(False)
    ax_h3.set_yticks([])
    curves_h3 = [
        (3.0, _kde_curve(rng.normal(0.24, 0.04, 1500), hx, 0.22), C["mock"], C["mock_fill"], 0.40),
        (2.0, _kde_curve(np.r_[rng.normal(0.26, 0.06, 500), rng.normal(0.47, 0.095, 1400)], hx, 0.26), C["ctrl"], C["ctrl_fill"], 0.50),
        (1.0, _kde_curve(np.r_[rng.normal(0.26, 0.06, 400), rng.normal(0.50, 0.095, 1500)], hx, 0.26), C["red"], C["red_fill"], 0.48),
        (0.0, _kde_curve(np.r_[rng.normal(0.26, 0.06, 350), rng.normal(0.54, 0.095, 1550)], hx, 0.26), C["blue"], C["blue_fill"], 0.48),
    ]
    for off, yv, ec, fc, al in curves_h3:
        yn = yv / 100.0 * 1.15
        ax_h3.fill_between(hx, off, off + yn, color=fc, alpha=al, zorder=5 - off)
        ax_h3.plot(hx, off + yn, color=ec, lw=0.95, zorder=6 - off)
        ax_h3.axhline(off, color="#444444", lw=0.55, zorder=1)
    ax_h3.set_xlim(0.05, 0.95)
    ax_h3.set_ylim(-0.08, 4.35)
    ax_h3.set_xticks([0.36, 0.62, 0.84])
    ax_h3.set_xticklabels([r"$10^3$", r"$10^4$", r"$10^5$"], fontsize=6.0)
    ax_h3.set_title("响应R", fontsize=7.0, pad=3.0)
    ax_h3.set_xlabel("响应R", fontsize=6.8, labelpad=2.0)
    ax_h3.text(0.84, 3.60, "空白组", fontsize=5.8, color=C["mock"], ha="right", va="center")

    # =========================================================================
    # PANEL i: 2 Line plots with downward load arrows (批次 1, 批次 2)
    # =========================================================================
    _add_panel_letter(fig, 0.305, 0.362, "i")
    i_specs = [
        ([0.358, 0.252, 0.105, 0.098], "批次 1",
         [1.5, 4, 34, 155], [1.5, 3, 18, 52], [1.5, 8, 95, 305], 385, [0, 100, 200, 300]),
        ([0.494, 0.252, 0.105, 0.098], "批次 2",
         [1.5, 3, 14, 38], [1.5, 2, 7, 17], [1.5, 4, 22, 104], 150, [0, 40, 80, 120]),
    ]
    for rect, title, y_t, y_c, y_f, ymax, yticks in i_specs:
        ax = fig.add_axes(rect)
        _clean_ax(ax, bg=bg)
        xs = np.array([0, 1, 2, 3])
        ax.plot(xs, y_t, "-o", color=C["ctrl"], lw=1.1, ms=3.5, label="对照T", zorder=3)
        ax.plot(xs, y_c, "-o", color=C["red"], lw=1.1, ms=3.5, label="C1增强", zorder=4)
        ax.plot(xs, y_f, "-o", color=C["blue"], lw=1.1, ms=3.5, label="F1增强", zorder=5)
        ax.set_xlim(-0.25, 3.25)
        ax.set_ylim(-ymax * 0.03, ymax)
        ax.set_xticks([0, 1, 2, 3])
        ax.tick_params(axis="x", labelsize=6.3)
        ax.set_yticks(yticks)
        ax.tick_params(axis="y", labelsize=6.3)
        ax.set_xlabel("负载轮次", fontsize=7.0, labelpad=2.0)
        ax.set_ylabel(r"目标单元 ($\times 10^6$)", fontsize=6.9, labelpad=2.0)
        ax.set_title(title, fontsize=7.4, pad=11.0)
        # Top bar + 3 downward arrows for 负载N6
        ay_top = ymax * 0.86
        ay_bot = ymax * 0.56
        ax.plot([0, 2], [ay_top, ay_top], color="#1A1A1A", lw=0.75)
        ax.text(1.0, ay_top + ymax * 0.04, "负载N6", ha="center", va="bottom", fontsize=6.1, color="#111111")
        for xarr in (0, 1, 2):
            ax.annotate("", xy=(xarr, ay_bot), xytext=(xarr, ay_top - ymax * 0.03),
                        arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=0.75, mutation_scale=7))
    # Shared legend under panel i
    handles_3 = [
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=C["ctrl"], markersize=4.8, label="对照T"),
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=C["red"], markersize=4.8, label="C1增强"),
        plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=C["blue"], markersize=4.8, label="F1增强"),
    ]
    fig.legend(handles=handles_3, loc="center", bbox_to_anchor=(0.480, 0.214), ncol=3, frameon=False, fontsize=6.8, handletextpad=0.35, columnspacing=0.9)

    # =========================================================================
    # PANEL j: 2 Grouped bar + dot plots (指标E1 & 指标T2)
    # =========================================================================
    _add_panel_letter(fig, 0.630, 0.362, "j")
    j_specs = [
        ([0.678, 0.252, 0.132, 0.098], "指标E1",
         [[1.0, 1.0, 1.0], [1.05, 1.25, 1.48], [1.72, 1.75, 1.98]],
         [[1.0, 1.0, 1.0], [1.20, 1.45, 1.95], [1.95, 2.25, 2.55]],
         (0, 3.05), [0, 1, 2, 3],
         [(-0.28, 0.28, 2.40, r"$P = 0.0191$"), (0.72, 1.28, 2.82, r"$P = 0.0497$")]),
        ([0.848, 0.252, 0.132, 0.098], "指标T2",
         [[1.0, 1.0, 1.0], [1.35, 1.48, 1.60], [0.88, 1.00, 1.15]],
         [[1.0, 1.0, 1.0], [1.62, 1.85, 2.15], [0.45, 0.54, 0.72]],
         (0, 2.65), [0.0, 0.5, 1.0, 1.5, 2.0, 2.5],
         [(0.72, 1.00, 2.30, r"$P = 0.0848$"), (0.72, 1.28, 2.58, r"$P = 0.0504$")]),
    ]
    w_bar = 0.24
    offsets = [-0.28, 0.0, 0.28]
    for rect, title, grp1, grp2, ylim, yticks, pvals in j_specs:
        ax = fig.add_axes(rect)
        _clean_ax(ax, bg=bg)
        for gi, grp in enumerate((grp1, grp2)):
            for ci, (vals, ec, fc) in enumerate(zip(grp, [C["ctrl"], C["red"], C["blue"]],
                                                     [C["bar_ctrl_fill"], C["red_fill"], C["blue_fill"]])):
                m = np.mean(vals)
                sd = np.std(vals, ddof=1)
                xp = gi + offsets[ci]
                ax.bar([xp], [m], width=w_bar, facecolor=fc, edgecolor=ec, lw=0.82, zorder=2)
                if sd > 0:
                    ax.errorbar([xp], [m], yerr=[sd], fmt="none", ecolor=ec, elinewidth=0.75, capsize=2.2, capthick=0.75, zorder=4)
                jx = xp + np.array([-0.04, 0.0, 0.04])
                ax.scatter(jx, vals, s=7.0, color=ec, zorder=5, edgecolors="none")
        for x1, x2, py, pt in pvals:
            _draw_pvalue(ax, x1, x2, py, pt, h=0, fs=5.8)
        ax.set_xlim(-0.55, 1.55)
        ax.set_ylim(*ylim)
        ax.set_yticks(yticks)
        ax.tick_params(axis="y", labelsize=6.2)
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["激励前", "第3轮"], fontsize=6.6)
        ax.set_title(title, fontsize=7.4, pad=6.0)
        ax.set_ylabel("归一化均值", fontsize=6.9, labelpad=2.0)
    fig.legend(handles=handles_3, loc="center", bbox_to_anchor=(0.828, 0.214), ncol=3, frameon=False, fontsize=6.8, handletextpad=0.35, columnspacing=0.9)

    # =========================================================================
    # PANEL k: 2x3 Flow Contour Quadrant Plots
    # =========================================================================
    _add_panel_letter(fig, 0.006, 0.198, "k")
    k_cols = ["对照T", "C1增强", "F1增强"]
    k_colors = [C["ctrl"], C["red_dark"], C["blue_dark"]]
    k_data = [
        # Row 0: 激励前 (q2=TL, q1=TR, q3=BL, q4=BR)
        [
            ("28.3", "52.8", "13.3", "5.53", (0.50, 0.72), 0.11, 0.11, (0.33, 0.68), 0.09, 0.10),
            ("23.5", "59.2", "11.5", "5.81", (0.52, 0.74), 0.11, 0.11, (0.34, 0.68), 0.09, 0.10),
            ("17.5", "77.2", "3.09", "2.25", (0.56, 0.79), 0.10, 0.09, (0.38, 0.75), 0.08, 0.08),
        ],
        # Row 1: 第3轮
        [
            ("31.7", "13.4", "46.6", "8.35", (0.34, 0.56), 0.09, 0.13, (0.32, 0.30), 0.09, 0.11),
            ("24.4", "10.9", "44.0", "20.7", (0.35, 0.55), 0.09, 0.13, (0.34, 0.28), 0.10, 0.11),
            ("19.7", "48.4", "12.8", "19.2", (0.48, 0.69), 0.10, 0.12, (0.36, 0.38), 0.09, 0.12),
        ],
    ]
    kw, kh = 0.072, 0.068
    k_xs = [0.056, 0.134, 0.212]
    k_ys = [0.118, 0.044]
    for r in range(2):
        for c in range(3):
            ax = fig.add_axes([k_xs[c], k_ys[r], kw, kh])
            _clean_ax(ax, bg=bg, top=True, right=True)
            tl, tr, bl, br, m1, sx1, sy1, m2, sx2, sy2 = k_data[r][c]
            x1 = rng.normal(m1[0], sx1, 1300)
            y1 = rng.normal(m1[1], sy1, 1300)
            x2 = rng.normal(m2[0], sx2, 950)
            y2 = rng.normal(m2[1], sy2, 950)
            _flow_contour(ax, np.r_[x1, x2], np.r_[y1, y2], k_colors[c], levels=16, grid_res=68, lw=0.64, scatter_n=180, rng=rng)
            ax.axvline(0.45, color="#222222", lw=0.60, zorder=4)
            ax.axhline(0.50, color="#222222", lw=0.60, zorder=4)
            ax.text(0.05, 0.94, tl, fontsize=5.8, va="top", ha="left", color="#111111")
            ax.text(0.95, 0.94, tr, fontsize=5.8, va="top", ha="right", color="#111111")
            ax.text(0.05, 0.05, bl, fontsize=5.8, va="bottom", ha="left", color="#111111")
            ax.text(0.95, 0.05, br, fontsize=5.8, va="bottom", ha="right", color="#111111")
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.set_xticks([0.22, 0.52, 0.82])
            ax.set_yticks([0.20, 0.52, 0.82])
            if c == 0:
                ax.set_yticklabels([r"$10^3$", r"$10^4$", r"$10^5$"], fontsize=5.8)
            else:
                ax.set_yticklabels([])
            if r == 1:
                ax.set_xticklabels([r"$10^3$", r"$10^4$", r"$10^5$"], fontsize=5.8)
            else:
                ax.set_xticklabels([])
            if r == 0:
                ax.set_title(k_cols[c], fontsize=6.9, pad=2.8, color="#111111")
    fig.text(0.017, 0.152, "激励前", rotation=90, ha="center", va="center", fontsize=6.7, color="#111111")
    fig.text(0.017, 0.078, "第3轮", rotation=90, ha="center", va="center", fontsize=6.7, color="#111111")
    fig.text(0.030, 0.115, "指标L1", rotation=90, ha="center", va="center", fontsize=6.8, color="#111111")
    fig.text(0.170, 0.021, "指标R7", ha="center", va="top", fontsize=7.0, color="#111111")

    # =========================================================================
    # PANEL l: 2 Bar + dot plots (输出A & 输出B)
    # =========================================================================
    _add_panel_letter(fig, 0.305, 0.198, "l")
    l_specs = [
        ([0.360, 0.056, 0.095, 0.118], [[8, 12, 16], [150, 210, 305], [880, 995, 1140]],
         (0, 1550), [0, 500, 1000, 1500], ["0", "500", "1,000", "1,500"], "输出A (pg/mL)",
         [(0, 1, 1240, r"$P = 0.0141$"), (0, 2, 1450, r"$P < 0.0001$")]),
        ([0.502, 0.056, 0.095, 0.118], [[2100, 2500, 2900], [15600, 20800, 25800], [4900, 6200, 7300]],
         (0, 31000), [0, 10000, 20000, 30000], ["0", "10,000", "20,000", "30,000"], "输出B (pg/mL)",
         [(0, 1, 28600, r"$P = 0.0003$")]),
    ]
    for rect, grps, ylim, yticks, ylbls, ylabel, pvals in l_specs:
        ax = fig.add_axes(rect)
        _clean_ax(ax, bg=bg)
        for ci, (vals, ec, fc) in enumerate(zip(grps, [C["ctrl"], C["red"], C["blue"]],
                                                 [C["bar_ctrl_fill"], C["red_fill"], C["blue_fill"]])):
            m = np.mean(vals)
            sd = np.std(vals, ddof=1)
            ax.bar([ci], [m], width=0.58, facecolor=fc, edgecolor=ec, lw=0.82, zorder=2)
            ax.errorbar([ci], [m], yerr=[sd], fmt="none", ecolor=ec, elinewidth=0.8, capsize=2.6, capthick=0.8, zorder=4)
            ax.scatter(ci + np.array([-0.10, 0.0, 0.10]), vals, s=7.5, color=ec, zorder=5, edgecolors="none")
        for x1, x2, py, pt in pvals:
            _draw_pvalue(ax, x1, x2, py, pt, h=0, fs=6.0)
        ax.set_xlim(-0.55, 2.55)
        ax.set_ylim(*ylim)
        ax.set_yticks(yticks)
        ax.set_yticklabels(ylbls, fontsize=6.1)
        ax.set_xticks([])
        ax.set_ylabel(ylabel, fontsize=6.9, labelpad=2.0)
    fig.legend(handles=handles_3, loc="center", bbox_to_anchor=(0.480, 0.021), ncol=3, frameon=False, fontsize=6.8, handletextpad=0.35, columnspacing=0.9)

    # =========================================================================
    # PANEL m: Dynamic Trace Line Plot (消耗速率 vs 时间)
    # =========================================================================
    _add_panel_letter(fig, 0.630, 0.198, "m")
    ax_m = fig.add_axes([0.678, 0.056, 0.148, 0.118])
    _clean_ax(ax_m, bg=bg)
    t_m = np.array([0, 6.5, 13, 19.5, 26.5, 33, 39.5, 46, 52.5, 59.5, 66, 72.5])
    # Curves with error ribbons (mean, sem)
    m_ctrl = np.array([82, 76, 71, 48, 46, 44, 130, 126, 120, 12, 12, 11])
    e_ctrl = np.array([9, 8, 8, 8, 7, 7, 16, 15, 14, 3, 3, 3])
    m_red = np.array([159, 152, 146, 141, 136, 134, 294, 290, 286, 22, 22, 20])
    e_red = np.array([12, 11, 11, 18, 22, 21, 16, 16, 18, 4, 4, 4])
    m_blue = np.array([128, 122, 116, 68, 66, 65, 316, 304, 290, 16, 16, 15])
    e_blue = np.array([10, 10, 10, 12, 12, 11, 22, 21, 22, 3, 3, 3])

    for yy, ee, col, fc in [(m_ctrl, e_ctrl, C["ctrl"], C["ctrl_fill"]),
                             (m_red, e_red, C["red"], C["red_fill"]),
                             (m_blue, e_blue, C["blue"], C["blue_fill"])]:
        ax_m.fill_between(t_m, yy - ee, yy + ee, color=fc, alpha=0.45, linewidth=0, zorder=2)
        ax_m.plot(t_m, yy, "-o", color=col, lw=1.1, ms=2.4, zorder=4)

    for xv, txt in [(19.5, "干扰A"), (39.5, "激励B"), (59.5, "阻断C")]:
        ax_m.axvline(xv, color="#1A1A1A", ls="--", lw=0.85, zorder=3)
        ax_m.text(xv, 358, txt, ha="center", va="bottom", fontsize=6.2, color="#111111", clip_on=False)

    ax_m.set_xlim(0, 76)
    ax_m.set_ylim(0, 350)
    ax_m.set_xticks([0, 20, 40, 60])
    ax_m.tick_params(axis="x", labelsize=6.2)
    ax_m.set_yticks([0, 50, 100, 150, 200, 250, 300, 350])
    ax_m.tick_params(axis="y", labelsize=6.0)
    ax_m.set_xlabel("时间 (min)", fontsize=6.9, labelpad=2.0)
    ax_m.set_ylabel("消耗速率 (pmol/min)", fontsize=6.8, labelpad=2.0)

    # =========================================================================
    # PANEL n: Grouped Bar + dot plot (批次 1, 批次 2)
    # =========================================================================
    _add_panel_letter(fig, 0.840, 0.198, "n")
    ax_n = fig.add_axes([0.880, 0.056, 0.104, 0.118])
    _clean_ax(ax_n, bg=bg)
    n_g1 = [[66, 86, 100], [58, 70, 82], [116, 146, 168]]
    n_g2 = [[45, 49, 52], [140, 146, 150], [156, 164, 174]]
    for gi, grp in enumerate((n_g1, n_g2)):
        for ci, (vals, ec, fc) in enumerate(zip(grp, [C["ctrl"], C["red"], C["blue"]],
                                                 [C["bar_ctrl_fill"], C["red_fill"], C["blue_fill"]])):
            m = np.mean(vals)
            sd = np.std(vals, ddof=1)
            xp = gi + offsets[ci]
            ax_n.bar([xp], [m], width=w_bar, facecolor=fc, edgecolor=ec, lw=0.82, zorder=2)
            ax_n.errorbar([xp], [m], yerr=[sd], fmt="none", ecolor=ec, elinewidth=0.75, capsize=2.0, capthick=0.75, zorder=4)
            ax_n.scatter(xp + np.array([-0.04, 0.0, 0.04]), vals, s=6.5, color=ec, zorder=5, edgecolors="none")
    _draw_pvalue(ax_n, -0.28, 0.28, 182, r"$P = 0.0114$", h=0, fs=5.8)
    _draw_pvalue(ax_n, 0.72, 1.00, 182, r"$P < 0.0001$", h=0, fs=5.5)
    _draw_pvalue(ax_n, 0.72, 1.28, 206, r"$P < 0.0001$", h=0, fs=5.5)

    ax_n.set_xlim(-0.55, 1.55)
    ax_n.set_ylim(0, 212)
    ax_n.set_yticks([0, 50, 100, 150, 200])
    ax_n.tick_params(axis="y", labelsize=6.1)
    ax_n.set_xticks([0, 1])
    ax_n.set_xticklabels(["批次 1", "批次 2"], fontsize=6.5)
    ax_n.set_ylabel("消耗速率 (pmol/min)", fontsize=6.7, labelpad=2.0)
    fig.legend(handles=handles_3, loc="center", bbox_to_anchor=(0.922, 0.021), ncol=3, frameon=False, fontsize=6.5, handletextpad=0.3, columnspacing=0.6)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == "__main__":
    main()
