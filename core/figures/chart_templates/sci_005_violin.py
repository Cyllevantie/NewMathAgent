"""1:1 Replicated Scientific Figure: d00005
Multi-cohort system degradation response feature program distribution & reliability grid.
Style faithfully replicated from Cell multi-row cohort progression / violin / survival matrix.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
from scipy.stats import gaussian_kde
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors() -> dict[str, object]:
    """Return original Cell-inspired palette by default, or live NewMathAgent theme when env var is set."""
    use_env_palette = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_env_palette:
        pal = get_palette("auto")
        while len(pal) < 6:
            pal = list(pal) + list(pal)
        return {
            "prog_a": pal[0],
            "prog_b": pal[1],
            "viol4": [pal[4] if len(pal) > 4 else "#E6EEF5", pal[3], pal[0], pal[2]],
            "viol3": [pal[4] if len(pal) > 4 else "#E6EEF5", pal[1], pal[0]],
            "km_high": pal[0],
            "km_low": pal[1],
            "ref_line": pal[2],
            "icon_accent": pal[0],
            "icon_wave": pal[1],
            "icon_blobs": [pal[1], pal[2], pal[0]],
            "divider": "#111111",
            "card_edge": "#555555",
        }
    return {
        "prog_a": "#D6683C",       # warm terracotta orange (Cohort A)
        "prog_b": "#B56F7A",       # dusty mauve-rose (Cohort B)
        "viol4": ["#F6F3BB", "#F2C94C", "#CC2E2B", "#8D5268"],  # cream, gold, crimson, plum
        "viol3": ["#FAF6C2", "#F5862A", "#DC1414"],             # cream, bright orange, vivid red
        "km_high": "#B01E22",      # deep crimson (high response)
        "km_low": "#1F5D88",       # steel blue (low response)
        "ref_line": "#2B80A8",     # muted cyan-blue dotted baseline
        "icon_accent": "#A83533",  # sampled primary crimson
        "icon_wave": "#2B80A8",
        "icon_blobs": ["#CE806B", "#5B8FB9", "#A83533"],
        "divider": "#111111",
        "card_edge": "#66696C",
    }


def _draw_device_icon(ax: plt.Axes, cx: float, cy: float, color: str, scale: float = 1.0) -> None:
    """Draw a minimal crisp engineering sensor/chassis silhouette inside schematic card."""
    s = scale
    ax.add_patch(FancyBboxPatch((cx - 0.011 * s, cy - 0.020 * s), 0.022 * s, 0.005 * s,
                                boxstyle="round,pad=0.0004,rounding_size=0.001",
                                facecolor="#8A8A89", edgecolor="#222222", lw=0.7))
    ax.add_patch(FancyBboxPatch((cx - 0.0085 * s, cy - 0.014 * s), 0.017 * s, 0.023 * s,
                                boxstyle="round,pad=0.0008,rounding_size=0.003",
                                facecolor="#D9D5D5", edgecolor="#222222", lw=0.75))
    ax.add_patch(mpatches.Ellipse((cx, cy - 0.0025 * s), 0.0095 * s, 0.0125 * s,
                                  facecolor=color, edgecolor="none", alpha=0.92))
    ax.add_patch(mpatches.Circle((cx, cy + 0.0145 * s), 0.0054 * s,
                                 facecolor="#8A8A89", edgecolor="#222222", lw=0.65))
    ax.add_patch(mpatches.Circle((cx, cy + 0.0145 * s), 0.0022 * s,
                                 facecolor=color, edgecolor="none"))


def _draw_header_banner(fig: plt.Figure, colors: dict[str, object]) -> None:
    """Panel A: tight top schematic workflow banner matching original Cell proportions."""
    ax = fig.add_axes([0.0, 0.892, 1.0, 0.105])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 0.105)
    ax.axis("off")

    fig.text(0.012, 0.985, "A", fontsize=14.5, fontweight="bold", va="center", ha="left", color="#111111")
    ax.text(0.50, 0.088, "跨工况系统退化响应特征程序分析框架",
            fontsize=15.0, fontweight="bold", ha="center", va="center", color="#111111")

    card_specs = [
        (0.016, 0.222, "退化工况", "宏观时序响应", "wave1"),
        (0.265, 0.222, "退化与失效", "细粒度状态采样", "wave2"),
        (0.514, 0.222, "退化工况", "多维特征谱", "blobs"),
        (0.763, 0.222, "失效可靠度", "无故障运行曲线", "mini_km"),
    ]
    cy0, ch = 0.008, 0.056

    arrow_xs = [c[0] + c[1] * 0.5 for c in card_specs]
    ax.plot([arrow_xs[0], arrow_xs[-1]], [0.075, 0.075], color="#111111", lw=1.35)
    ax.plot([0.50, 0.50], [0.080, 0.075], color="#111111", lw=1.35)
    for ax_x in arrow_xs:
        ax.add_patch(FancyArrowPatch((ax_x, 0.075), (ax_x, cy0 + ch + 0.001),
                                     arrowstyle="-|>,head_length=4.5,head_width=2.8",
                                     color="#111111", lw=1.3, mutation_scale=1.0))

    for x0, w, title_main, title_sub, icon_kind in card_specs:
        card = FancyBboxPatch((x0, cy0), w, ch,
                              boxstyle="round,pad=0.0,rounding_size=0.009",
                              facecolor="#FFFFFF", edgecolor=colors["card_edge"], lw=1.35)
        ax.add_patch(card)

        _draw_device_icon(ax, x0 + 0.021, cy0 + ch * 0.50, str(colors["icon_accent"]), scale=0.92)

        tx = x0 + w * 0.47
        if icon_kind == "mini_km":
            tx = x0 + w * 0.43
        ax.text(tx, cy0 + ch * 0.62, title_main,
                fontsize=11.8, fontweight="bold", ha="center", va="center", color="#111111")
        ax.text(tx, cy0 + ch * 0.27, title_sub,
                fontsize=8.6, ha="center", va="center", color="#222222")

        rx = x0 + w - 0.036
        ry = cy0 + ch * 0.34
        if icon_kind == "wave1":
            xs = np.linspace(rx - 0.023, rx + 0.023, 60)
            ys = ry + 0.0046 * np.sin((xs - rx) * 260)
            ax.plot(xs, ys, color=colors["icon_wave"], lw=1.35)
            ax.plot([rx - 0.023, rx + 0.024], [ry - 0.009, ry - 0.009], color="#222222", lw=0.85)
            ax.plot([rx + 0.008, rx + 0.008], [ry - 0.009, ry - 0.002], color="#222222", lw=0.85)
            ax.annotate("", xy=(rx + 0.025, ry - 0.002), xytext=(rx + 0.008, ry - 0.002),
                        arrowprops=dict(arrowstyle="->", color="#222222", lw=0.85))
        elif icon_kind == "wave2":
            xs = np.linspace(rx - 0.023, rx + 0.023, 60)
            ys1 = ry + 0.009 + 0.0033 * np.sin((xs - rx) * 270)
            ys2 = ry + 0.001 + 0.0033 * np.sin((xs - rx) * 270 + 1.1)
            ax.plot(xs, ys1, color=colors["icon_wave"], lw=1.25)
            ax.plot(xs, ys2, color=colors["icon_accent"], lw=1.1, alpha=0.88)
            ax.plot([rx - 0.023, rx + 0.024], [ry - 0.009, ry - 0.009], color="#222222", lw=0.85)
        elif icon_kind == "blobs":
            blob_colors = list(colors["icon_blobs"])
            centers = [(rx - 0.011, ry + 0.011), (rx + 0.011, ry + 0.013), (rx + 0.001, ry - 0.005)]
            for idx, (bx, by) in enumerate(centers):
                ang = np.linspace(0, 2 * np.pi, 40)
                rr = 0.0072 + 0.0016 * np.sin(3 * ang + idx * 1.4) + 0.0009 * np.cos(5 * ang)
                poly = Polygon(np.column_stack([bx + rr * np.cos(ang), by + rr * 1.25 * np.sin(ang)]),
                               closed=True, facecolor=blob_colors[idx % len(blob_colors)],
                               edgecolor="#222222", lw=0.6, alpha=0.94)
                ax.add_patch(poly)
        elif icon_kind == "mini_km":
            mx0, mx1 = x0 + w - 0.056, x0 + w - 0.011
            my0, my1 = cy0 + 0.008, cy0 + ch - 0.008
            ax.plot([mx0, mx0, mx1], [my1, my0, my0], color="#111111", lw=1.05)
            sx = np.linspace(mx0, mx1, 8)
            y_hi = my0 + (my1 - my0) * np.array([0.96, 0.85, 0.72, 0.62, 0.56, 0.45, 0.38, 0.34])
            y_lo = my0 + (my1 - my0) * np.array([0.95, 0.68, 0.45, 0.30, 0.22, 0.14, 0.10, 0.08])
            ax.step(sx, y_hi, where="post", color=colors["km_low"], lw=1.45)
            ax.step(sx, y_lo, where="post", color=colors["km_high"], lw=1.45)


def _draw_progression(
    fig: plt.Figure,
    rect: list[float],
    letter: str,
    letter_x: float,
    title_top_y: float,
    cfg: dict[str, object],
    colors: dict[str, object],
) -> None:
    ax = fig.add_axes(rect)
    ax.set_facecolor("#FFFFFF")
    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_visible(True)
        ax.spines[sp].set_color("#111111")
        ax.spines[sp].set_linewidth(1.15)

    stages = ["N", "C0", "C1", "C2", "C3", "C4"]
    x_all = np.arange(len(stages))
    x_a = x_all[1:]

    y_a, err_a, n_a = np.array(cfg["ya"]), np.array(cfg["ea"]), np.array(cfg["na"])
    y_b, err_b, n_b = np.array(cfg["yb"]), np.array(cfg["eb"]), np.array(cfg["nb"])

    s_a = 24.0 + n_a * 2.5
    s_b = 24.0 + n_b * 2.5

    c_a = colors["prog_a"]
    c_b = colors["prog_b"]

    ax.errorbar(x_a, y_a, yerr=err_a, color=c_a, lw=2.0, capsize=2.6, capthick=1.15, zorder=3)
    ax.scatter(x_a, y_a, s=s_a, color=c_a, edgecolor=c_a, zorder=4)

    ax.errorbar(x_all, y_b, yerr=err_b, color=c_b, lw=2.0, capsize=2.6, capthick=1.15, zorder=2, alpha=0.92)
    ax.scatter(x_all, y_b, s=s_b, color=c_b, edgecolor=c_b, zorder=3, alpha=0.92)

    ax.set_xticks(x_all)
    ax.set_xticklabels(stages, rotation=38, ha="right", fontsize=8.4, color="#111111")
    ax.set_xlim(-0.58, 5.48)
    ax.set_ylim(cfg["ylim"])
    ax.set_yticks(cfg["yticks"])
    ax.tick_params(axis="y", labelsize=8.0, length=3.0, pad=2.5, colors="#111111", width=1.0)
    ax.tick_params(axis="x", length=3.0, pad=1.5, colors="#111111", width=1.0)
    ax.set_ylabel("特征响应指数", fontsize=9.4, labelpad=3, color="#111111")

    py_top = cfg["pval_pos"] == "top"
    p_y1, p_y2 = (0.86, 0.72) if py_top else (0.24, 0.10)
    ax.text(0.05, p_y1, str(cfg["pa"]), transform=ax.transAxes, fontsize=8.0, color=c_a, fontweight="bold")
    ax.text(0.05, p_y2, str(cfg["pb"]), transform=ax.transAxes, fontsize=8.0, color=c_b, fontweight="bold")

    cx = rect[0] + rect[2] * 0.5
    fig.text(letter_x, title_top_y + 0.004, letter, fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(cx, title_top_y, "退化工况演化趋势", fontsize=9.8, fontweight="bold", ha="center", va="center", color="#111111")
    fig.text(cx, title_top_y - 0.0125, "宏观时序特征谱", fontsize=8.8, ha="center", va="center", color="#111111")
    fig.text(cx, title_top_y - 0.0235, "队列甲 (N = 78 台)", fontsize=7.6, ha="center", va="center", color=c_a, fontweight="bold")
    fig.text(cx, title_top_y - 0.0325, "队列乙 (N = 143 台)", fontsize=7.6, ha="center", va="center", color=c_b, fontweight="bold")

    ly = rect[1] - 0.029
    fig.text(rect[0] + 0.005, ly, "样本量", fontsize=8.5, fontweight="bold", ha="left", va="center", color="#111111")
    leg_ax = fig.add_axes([rect[0] + 0.055, ly - 0.008, 0.118, 0.016])
    leg_ax.set_xlim(0, 1)
    leg_ax.set_ylim(0, 1)
    leg_ax.axis("off")
    leg_ax.scatter([0.16], [0.5], s=24 + 10 * 2.5, color="#111111")
    leg_ax.text(0.29, 0.5, "10", fontsize=8.0, fontweight="bold", va="center", ha="left", color="#111111")
    leg_ax.scatter([0.65], [0.5], s=24 + 50 * 2.5, color="#111111")
    leg_ax.text(0.81, 0.5, "50", fontsize=8.0, fontweight="bold", va="center", ha="left", color="#111111")


def _draw_bracket(ax: plt.Axes, x1: float, x2: float, y: float, h: float, label: str) -> None:
    ax.plot([x1, x1, x2, x2], [y - h, y, y, y - h], color="#111111", lw=1.1, clip_on=False)
    fs = 6.5 if "N.S" in label else 8.0
    va_pad = h * 0.08
    ax.text((x1 + x2) * 0.5, y + va_pad, label, ha="center", va="bottom",
            fontsize=fs, fontweight="bold" if "*" in label else "normal", color="#111111")


def _draw_violin_panel(
    fig: plt.Figure,
    rect: list[float],
    letter: str,
    letter_x: float,
    title_top_y: float,
    data_list: list[np.ndarray],
    labels: list[str],
    vcolors: list[str],
    ylim: tuple[float, float],
    yticks: list[float],
    header_l1: str,
    header_l2: str,
    sub_l1: str,
    sub_l2: str | None,
    brackets: list[tuple[int, int, float, str]],
    ref_color: str,
    width_scale: float = 0.41,
    cut_to_data: bool = False,
) -> None:
    ax = fig.add_axes(rect)
    ax.set_facecolor("#FFFFFF")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")
    ax.spines["left"].set_linewidth(1.15)
    ax.spines["bottom"].set_linewidth(1.15)

    n = len(data_list)
    positions = np.arange(1, n + 1)

    for i, vals in enumerate(data_list):
        pos = positions[i]
        v_min, v_max = float(np.min(vals)), float(np.max(vals))
        kde = gaussian_kde(vals, bw_method=0.40 if cut_to_data else 0.30)
        if cut_to_data:
            grid = np.linspace(v_min, v_max, 120)
        else:
            pad = (v_max - v_min) * 0.08
            grid = np.linspace(max(v_min - pad, ylim[0] - 0.02), min(v_max + pad, ylim[1]), 140)
        dens = kde(grid)
        dens = dens / (dens.max() + 1e-12) * width_scale
        ax.fill_betweenx(grid, pos - dens, pos + dens, facecolor=vcolors[i % len(vcolors)],
                         edgecolor="#111111", linewidth=1.1, zorder=2)

        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        iqr = q3 - q1
        w_lo = max(v_min, q1 - 1.5 * iqr)
        w_hi = min(v_max, q3 + 1.5 * iqr)
        ax.plot([pos, pos], [w_lo, w_hi], color="#111111", lw=1.0, zorder=3)
        bw = 0.095 if n == 4 else 0.115
        box_fc = "#FFFFFF" if not cut_to_data else vcolors[i % len(vcolors)]
        box_alpha = 0.85 if not cut_to_data else 0.30
        ax.add_patch(mpatches.Rectangle((pos - bw, q1), bw * 2, q3 - q1,
                                        facecolor=box_fc, alpha=box_alpha,
                                        edgecolor="#111111", linewidth=1.1, zorder=4))
        ax.add_patch(mpatches.Rectangle((pos - bw, q1), bw * 2, q3 - q1,
                                        facecolor="none", edgecolor="#111111", linewidth=1.1, zorder=4))
        ax.plot([pos - bw, pos + bw], [med, med], color="#111111", lw=1.7, zorder=5)

    # Dotted blue median reference line from Group 1
    med0 = float(np.median(data_list[0]))
    ax.plot([0.52, n + 0.48], [med0, med0], linestyle=(0, (2.2, 1.6)), color=ref_color, lw=1.25, zorder=6)

    # Significance brackets
    yr = ylim[1] - ylim[0]
    for i1, i2, y_frac, lbl in brackets:
        _draw_bracket(ax, positions[i1], positions[i2], ylim[0] + yr * y_frac, yr * 0.020, lbl)

    ax.set_xticks(positions)
    ax.set_xticklabels(labels, rotation=40, ha="right", fontsize=8.3, color="#111111")
    ax.set_xlim(0.42, n + 0.58)
    ax.set_ylim(ylim)
    ax.set_yticks(yticks)
    ax.tick_params(axis="y", labelsize=8.0, length=3.0, pad=2.4, colors="#111111", width=1.0)
    ax.tick_params(axis="x", length=2.8, pad=1.2, colors="#111111", width=1.0)
    ax.set_ylabel("特征响应指数", fontsize=9.1, labelpad=2.5, color="#111111")

    cx = rect[0] + rect[2] * 0.5
    fig.text(letter_x, title_top_y + 0.004, letter, fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(cx, title_top_y, header_l1, fontsize=9.6, fontweight="bold", ha="center", va="center", color="#111111")
    fig.text(cx, title_top_y - 0.0125, header_l2, fontsize=8.6, ha="center", va="center", color="#111111")
    if sub_l2:
        fig.text(cx, title_top_y - 0.0235, sub_l1, fontsize=7.0, ha="center", va="center", color="#222222")
        fig.text(cx, title_top_y - 0.0325, sub_l2, fontsize=7.0, ha="center", va="center", color="#222222")
    else:
        fig.text(cx, title_top_y - 0.0265, sub_l1, fontsize=7.3, ha="center", va="center", color="#222222")


def _simulate_km(rng: np.random.Generator, n: int, scale: float, shape: float = 1.25, cens_rate: float = 0.42):
    """Generate realistic Kaplan-Meier step curve + censor ticks + exact median crossing."""
    t_event = rng.weibull(shape, size=n) * scale
    t_cens = rng.uniform(0.18 * scale, 2.3 * scale, size=n)
    t_cens = np.where(rng.random(n) < cens_rate, t_cens, 4200.0)
    times = np.minimum(t_event, t_cens)
    events = (t_event <= t_cens).astype(int)
    times = np.clip(times, 8.0, 3800.0)

    order = np.argsort(times)
    times, events = times[order], events[order]

    uniq_t = np.unique(times)
    surv_t = [0.0]
    surv_p = [1.0]
    cens_t = []
    cens_p = []
    at_risk = n
    cur_s = 1.0
    for ut in uniq_t:
        mask = times == ut
        d_i = int(np.sum(events[mask]))
        c_i = int(np.sum(1 - events[mask]))
        if d_i > 0:
            cur_s *= (1.0 - d_i / at_risk)
            surv_t.append(float(ut))
            surv_p.append(cur_s)
        if c_i > 0:
            cens_t.append(float(ut))
            cens_p.append(cur_s)
        at_risk -= (d_i + c_i)

    med_t = None
    for idx in range(1, len(surv_p)):
        if surv_p[idx] <= 0.50:
            med_t = surv_t[idx]
            break
    return np.array(surv_t), np.array(surv_p), np.array(cens_t), np.array(cens_p), med_t


def _draw_survival_panel(
    fig: plt.Figure,
    rect: list[float],
    letter: str,
    letter_x: float,
    title_top_y: float,
    rng: np.random.Generator,
    scale_high: float,
    scale_low: float,
    shape_high: float,
    shape_low: float,
    p_text: str,
    colors: dict[str, object],
) -> None:
    ax = fig.add_axes(rect)
    ax.set_facecolor("#FFFFFF")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")
    ax.spines["left"].set_linewidth(1.15)
    ax.spines["bottom"].set_linewidth(1.15)

    c_hi = colors["km_high"]
    c_lo = colors["km_low"]

    th, sh, cth, csh, med_h = _simulate_km(rng, 185, scale_high, shape=shape_high, cens_rate=0.44)
    tl, sl, ctl, csl, med_l = _simulate_km(rng, 186, scale_low, shape=shape_low, cens_rate=0.48)

    ax.step(th, sh, where="post", color=c_hi, lw=2.3, zorder=3)
    ax.step(tl, sl, where="post", color=c_lo, lw=2.3, zorder=2)

    if len(cth) > 0:
        ax.vlines(cth[::2], csh[::2] - 0.032, csh[::2] + 0.032, color=c_hi, lw=1.0, zorder=4)
    if len(ctl) > 0:
        ax.vlines(ctl[::2], csl[::2] - 0.032, csl[::2] + 0.032, color=c_lo, lw=1.0, zorder=4)

    meds = [m for m in (med_h, med_l) if m is not None and m <= 3600]
    if meds:
        max_m = max(meds)
        ax.plot([0, max_m], [0.50, 0.50], linestyle=(0, (3.2, 2.4)), color="#111111", lw=1.25, zorder=1)
        for m in meds:
            ax.plot([m, m], [0.0, 0.50], linestyle=(0, (3.2, 2.4)), color="#111111", lw=1.25, zorder=1)

    ax.text(0.97, 0.88, "高响应组", transform=ax.transAxes, fontsize=7.8,
            color=c_hi, ha="right", va="center", fontweight="bold")
    ax.text(0.97, 0.76, "低响应组", transform=ax.transAxes, fontsize=7.8,
            color=c_lo, ha="right", va="center", fontweight="bold")
    ax.text(0.05, 0.11, p_text, transform=ax.transAxes, fontsize=8.3,
            color="#111111", ha="left", va="center")

    ax.set_xlim(-60, 4100)
    ax.set_ylim(-0.02, 1.05)
    ax.set_xticks([0, 1000, 2000, 3000, 4000])
    ax.set_xticklabels(["0", "1000", "2000", "3000", "4000"], fontsize=7.8, color="#111111")
    ax.set_yticks([0.00, 0.25, 0.50, 0.75, 1.00])
    ax.set_yticklabels(["0.00", "0.25", "0.50", "0.75", "1.00"], fontsize=7.8, color="#111111")
    ax.tick_params(length=3.0, pad=2.0, colors="#111111", width=1.0)
    ax.set_xlabel("运行时间 (小时)", fontsize=8.8, labelpad=2.0, color="#111111")
    ax.set_ylabel("无故障运行率", fontsize=9.1, labelpad=2.2, color="#111111")

    cx = rect[0] + rect[2] * 0.5
    fig.text(letter_x, title_top_y + 0.004, letter, fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(cx, title_top_y, "大规模队列设备", fontsize=9.6, fontweight="bold", ha="center", va="center", color="#111111")
    fig.text(cx, title_top_y - 0.0125, "可靠度运行曲线", fontsize=9.0, fontweight="bold", ha="center", va="center", color="#111111")
    fig.text(cx, title_top_y - 0.0265, "(N = 371 台设备)", fontsize=7.4, ha="center", va="center", color="#222222")


def _generate_violin_samples(rng: np.random.Generator, means: list[float], stds: list[float],
                             sizes: list[int]) -> list[np.ndarray]:
    return [rng.normal(m, s, size=n) for m, s, n in zip(means, stds, sizes)]


def build_figure() -> plt.Figure:
    colors = _resolve_colors()
    rng = np.random.default_rng(20250408)

    # Exact original aspect ratio: 3375 / 4154 = 0.81247
    fig = plt.figure(figsize=(10.4, 12.8), facecolor="#FFFFFF")

    _draw_header_banner(fig, colors)

    rows = [
        {
            "y_div": 0.892,
            "sec_title": "持续上升型退化特征程序",
            "sec_sub": "(状态演化、负载增强与协同响应；参见图例组 A–D)",
            "letters": ("B", "C", "D", "E"),
            "y0": 0.703,
            "prog": {
                "ya": [0.024, 0.036, 0.033, 0.043, 0.056],
                "ea": [0.008, 0.011, 0.012, 0.015, 0.022],
                "na": [24, 22, 16, 12, 8],
                "yb": [0.024, 0.023, 0.031, 0.036, 0.041, 0.068],
                "eb": [0.013, 0.009, 0.011, 0.012, 0.014, 0.020],
                "nb": [26, 22, 34, 24, 18, 28],
                "ylim": (0.000, 0.098),
                "yticks": [0.000, 0.025, 0.050, 0.075],
                "pa": r"$p = 2.6\times10^{-5}$",
                "pb": r"$p = 1.9\times10^{-10}$",
                "pval_pos": "top",
            },
            "v4_means": [0.058, 0.074, 0.092, 0.116],
            "v4_stds": [0.031, 0.038, 0.042, 0.048],
            "v4_ylim": (-0.05, 0.34),
            "v4_yticks": [0.0, 0.1, 0.2, 0.3],
            "v4_brk": [(0, 1, 0.72, "***"), (0, 2, 0.81, "***"), (0, 3, 0.91, "***")],
            "v3_means": [0.245, 0.270, 0.335],
            "v3_stds": [0.045, 0.046, 0.048],
            "v3_ylim": (0.12, 0.50),
            "v3_yticks": [0.2, 0.3, 0.4],
            "v3_brk": [(0, 1, 0.81, "N.S."), (0, 2, 0.92, "**")],
            "km": (1520.0, 3480.0, 1.18, 1.18, r"$p < 0.0001$"),
        },
        {
            "y_div": 0.669,
            "sec_title": "高位维持型上调特征程序",
            "sec_sub": "(耦合交互与稳态偏移响应；参见图例组 E–H)",
            "letters": ("F", "G", "H", "I"),
            "y0": 0.480,
            "prog": {
                "ya": [-0.001, 0.015, 0.017, 0.022, 0.034],
                "ea": [0.011, 0.010, 0.012, 0.014, 0.026],
                "na": [24, 22, 16, 12, 8],
                "yb": [-0.012, -0.008, 0.001, 0.003, 0.004, 0.035],
                "eb": [0.011, 0.012, 0.013, 0.015, 0.018, 0.025],
                "nb": [26, 22, 34, 24, 18, 28],
                "ylim": (-0.035, 0.070),
                "yticks": [-0.025, 0.000, 0.025, 0.050],
                "pa": r"$p = 1.5\times10^{-6}$",
                "pb": r"$p = 4.2\times10^{-13}$",
                "pval_pos": "top",
            },
            "v4_means": [-0.010, 0.018, 0.050, 0.026],
            "v4_stds": [0.045, 0.052, 0.068, 0.058],
            "v4_ylim": (-0.18, 0.45),
            "v4_yticks": [-0.2, 0.0, 0.2, 0.4],
            "v4_brk": [(0, 1, 0.72, "***"), (0, 2, 0.81, "***"), (0, 3, 0.91, "***")],
            "v3_means": [0.055, 0.125, 0.140],
            "v3_stds": [0.078, 0.062, 0.072],
            "v3_ylim": (-0.17, 0.42),
            "v3_yticks": [-0.1, 0.0, 0.1, 0.2, 0.3],
            "v3_brk": [(0, 1, 0.81, "*"), (0, 2, 0.92, "N.S.")],
            "km": (1820.0, 2750.0, 1.15, 1.28, r"$p = 0.028$"),
        },
        {
            "y_div": 0.446,
            "sec_title": "持续下降型退化特征程序",
            "sec_sub": "(核心功能衰减与能效退化；参见图例组 I–L)",
            "letters": ("J", "K", "L", "M"),
            "y0": 0.257,
            "prog": {
                "ya": [0.252, 0.250, 0.236, 0.208, 0.182],
                "ea": [0.021, 0.015, 0.018, 0.026, 0.036],
                "na": [24, 22, 16, 12, 8],
                "yb": [0.264, 0.232, 0.228, 0.206, 0.168, 0.135],
                "eb": [0.032, 0.025, 0.022, 0.028, 0.042, 0.058],
                "nb": [26, 22, 34, 24, 18, 28],
                "ylim": (0.06, 0.315),
                "yticks": [0.10, 0.15, 0.20, 0.25, 0.30],
                "pa": r"$p = 1.7\times10^{-6}$",
                "pb": r"$p = 5.9\times10^{-18}$",
                "pval_pos": "bottom",
            },
            "v4_means": [0.290, 0.222, 0.252, 0.132],
            "v4_stds": [0.062, 0.058, 0.082, 0.062],
            "v4_ylim": (-0.06, 0.62),
            "v4_yticks": [0.0, 0.2, 0.4, 0.6],
            "v4_brk": [(0, 1, 0.72, "***"), (0, 2, 0.81, "***"), (0, 3, 0.91, "***")],
            "v3_means": [1.22, 1.28, 0.48],
            "v3_stds": [0.19, 0.12, 0.24],
            "v3_ylim": (-0.05, 1.92),
            "v3_yticks": [0.0, 0.5, 1.0, 1.5],
            "v3_brk": [(0, 1, 0.82, "N.S."), (0, 2, 0.92, "***")],
            "km": (3350.0, 1420.0, 1.22, 1.15, r"$p < 0.0001$"),
        },
        {
            "y_div": 0.223,
            "sec_title": "低位维持型下调特征程序",
            "sec_sub": "(基础输出与鲁棒裕度响应；参见图例组 M–P)",
            "letters": ("N", "O", "P", "Q"),
            "y0": 0.042,
            "prog": {
                "ya": [0.145, 0.144, 0.144, 0.138, 0.141],
                "ea": [0.015, 0.011, 0.010, 0.018, 0.016],
                "na": [24, 22, 16, 12, 8],
                "yb": [0.151, 0.146, 0.143, 0.128, 0.114, 0.127],
                "eb": [0.018, 0.016, 0.020, 0.018, 0.018, 0.025],
                "nb": [26, 22, 34, 24, 18, 28],
                "ylim": (0.088, 0.175),
                "yticks": [0.09, 0.11, 0.13, 0.15, 0.17],
                "pa": "p = N.S.",
                "pb": r"$p = 1.8\times10^{-7}$",
                "pval_pos": "bottom",
            },
            "v4_means": [0.128, 0.129, 0.131, 0.112],
            "v4_stds": [0.044, 0.048, 0.052, 0.054],
            "v4_ylim": (-0.09, 0.42),
            "v4_yticks": [0.0, 0.1, 0.2, 0.3, 0.4],
            "v4_brk": [(0, 1, 0.72, "N.S."), (0, 2, 0.81, "***"), (0, 3, 0.91, "***")],
            "v3_means": [0.39, 0.38, 0.19],
            "v3_stds": [0.12, 0.085, 0.14],
            "v3_ylim": (-0.14, 0.92),
            "v3_yticks": [0.0, 0.2, 0.4, 0.6, 0.8],
            "v3_brk": [(0, 1, 0.81, "N.S."), (0, 2, 0.92, "**")],
            "km": (3050.0, 1580.0, 1.24, 1.15, r"$p = 0.00012$"),
        },
    ]

    ax_h = 0.094
    for r in rows:
        y_div = r["y_div"]
        fig.lines.append(
            matplotlib.lines.Line2D([0.012, 0.988], [y_div, y_div],
                                    transform=fig.transFigure, color=colors["divider"], lw=1.6)
        )
        fig.text(0.50, y_div - 0.0145, r["sec_title"], fontsize=14.0, fontweight="bold",
                 ha="center", va="center", color="#111111")
        fig.text(0.50, y_div - 0.0295, r["sec_sub"], fontsize=9.2,
                 ha="center", va="center", color="#222222")

        y0 = r["y0"]
        title_top_y = y0 + ax_h + 0.0415
        let_b, let_c, let_d, let_e = r["letters"]

        _draw_progression(fig, [0.086, y0, 0.165, ax_h], let_b, 0.013, title_top_y, r["prog"], colors)

        v4_data = _generate_violin_samples(rng, r["v4_means"], r["v4_stds"], [420, 420, 420, 420])
        _draw_violin_panel(
            fig, [0.336, y0, 0.146, ax_h], let_c, 0.270, title_top_y,
            v4_data, ["正常", "轻度", "重度", "失效"], list(colors["viol4"]),
            r["v4_ylim"], r["v4_yticks"],
            "退化至失效演进", "细粒度状态采样",
            "数据集丙 (N = 12 组,", "58,717 采样状态点)",
            r["v4_brk"], str(colors["ref_line"]),
            width_scale=0.41, cut_to_data=False,
        )

        v3_data = _generate_violin_samples(rng, r["v3_means"], r["v3_stds"], [90, 90, 90])
        _draw_violin_panel(
            fig, [0.566, y0, 0.154, ax_h], let_d, 0.502, title_top_y,
            v3_data, ["对照组", "中度", "重度"], list(colors["viol3"]),
            r["v3_ylim"], r["v3_yticks"],
            "退化与重度工况", "多维特征谱响应",
            "数据集丁 (N = 45 台)", None,
            r["v3_brk"], str(colors["ref_line"]),
            width_scale=0.45, cut_to_data=True,
        )

        sc_hi, sc_lo, sh_hi, sh_lo, p_txt = r["km"]
        _draw_survival_panel(
            fig, [0.808, y0, 0.174, ax_h], let_e, 0.738, title_top_y,
            rng, sc_hi, sc_lo, sh_hi, sh_lo, p_txt, colors,
        )

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00005.png")
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
