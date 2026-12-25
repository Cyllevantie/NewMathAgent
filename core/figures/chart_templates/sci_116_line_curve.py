"""1:1 Publication-grade replication of Joule Fig. 1 (d00116).

技术创新扩散 Logistic S 曲线、阶段增长率演化与饱和阈值机理复合图。
Supports real-time NewMathAgent theme switching via NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from scipy.special import expit

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

# Chinese typography & crisp vector rendering
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors() -> dict[str, str]:
    """Default to exact colors sampled from the Joule Fig. 1; switch when NMA env vars are set."""
    has_override = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if has_override:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        return {
            "formative": pal[4] if len(pal) > 4 else "#b8aa96",
            "accel": pal[1],
            "steady_orange": pal[0],
            "steady_gold": pal[2],
            "steady_red": pal[3],
            "slowdown": pal[5],
            "formative_fill": "#d8d0c7",
            "ink": "#1a1a1a",
            "axis": "#1a1a1a",
            "grid": "#e6e4e1",
        }
    return {
        "formative": "#ad946b",      # olive-tan formative phase
        "accel": "#22899b",          # deep teal initial acceleration
        "steady_orange": "#e5763a",  # warm Joule orange (steady growth / 2 pulses)
        "steady_gold": "#e2a836",    # warm amber-gold (steady, 1 pulse)
        "steady_red": "#b62d47",     # deep crimson (steady, >2 pulses)
        "slowdown": "#6d8490",       # slate blue-gray slowdown phase
        "formative_fill": "#d8d0c7", # muted warm gray below zero in panel C
        "ink": "#18181b",
        "axis": "#18181b",
        "grid": "#e7e5e4",
    }


def make_diffusion_curves(t: np.ndarray):
    """Synthesize exact visual geometry of Joule Fig. 1 panels A and B."""
    # Early noise only in formative phase (before takeoff)
    rng = np.random.default_rng(2025)

    # Phase boundaries matching original proportions
    t_takeoff = 1.65
    t_fip = 2.85
    t_steady_end = 8.95

    # Ideal full logistic curve (dash-dot, black)
    k_ideal = 1.48
    t0_ideal = 3.92
    y_ideal = expit(k_ideal * (t - t0_ideal))
    dy_ideal = np.gradient(y_ideal, t)

    # Early logistic fit interpreting first inflection point as immediate stagnation (dotted)
    k_early = 2.38
    t0_early = 2.85
    L_early = 0.255
    y_early = L_early * expit(k_early * (t - t0_early))
    dy_early = np.gradient(y_early, t)

    # Multi-pulse growth rate curve (smooth combination of 3 asymmetric growth pulses)
    # Pulse 1 centered right at t_fip so the early slope seamlessly matches y_early!
    p1 = 0.345 * np.exp(-0.5 * ((t - t_fip) / 0.56) ** 2)
    p2 = 0.655 * np.exp(-0.5 * ((t - 5.95) / 0.62) ** 2)
    p3 = 0.440 * np.exp(-0.5 * ((t - 8.05) / 0.48) ** 2)
    # Smooth baseline bridge between pulses so rate stays positive
    dy_pulse = p1 + p2 + p3 + 0.025 * np.exp(-0.5 * ((t - 4.4) / 0.72) ** 2)

    # Subtle realistic formative jitter before takeoff
    jitter = np.zeros_like(t)
    mask_form = t < t_takeoff
    raw_j = 0.015 * np.sin(13.0 * t[mask_form]) + 0.012 * rng.normal(0, 1, size=mask_form.sum())
    # Smoothly damp jitter toward takeoff
    damp = np.clip((t_takeoff - t[mask_form]) / 0.9, 0.0, 1.0)
    jitter[mask_form] = raw_j * damp
    dy_pulse_plot = np.maximum(0.0, dy_pulse + jitter)

    # Force exact height match at t_fip between y_early, y_ideal, and y_pulse
    idx_fip = int(np.argmin(np.abs(t - t_fip)))
    # Integrate multi-pulse rate and normalize ceiling to L = 1.0
    y_pulse_raw = np.cumsum(dy_pulse) * (t[1] - t[0])
    y_pulse = y_pulse_raw / y_pulse_raw[-1]

    # Rescale y_early and y_ideal slightly around early region so all 3 intersect cleanly at (t_fip, y_fip)
    y_fip_val = float(y_pulse[idx_fip])
    # Rebuild early logistic to touch y_fip_val with matching half-height
    L_early_adj = y_fip_val * 2.0
    y_early = L_early_adj * expit(2.55 * (t - t_fip))
    dy_early = np.gradient(y_early, t)

    # Scale ideal logistic peak cleanly for panel B aesthetic
    k_ideal = 1.72
    t0_ideal = 3.92
    y_ideal = expit(k_ideal * (t - t0_ideal))
    dy_ideal = np.gradient(y_ideal, t)

    # Ensure panel B curve y-values match scale directly (use derivative of y_pulse)
    dy_pulse_exact = np.gradient(y_pulse, t)
    dy_pulse_exact_j = np.maximum(0.0, dy_pulse_exact + jitter * 0.48)

    # Shift y_ideal slightly to smoothly blend near t_fip visually like original
    y_ideal_blend = expit(1.72 * (t - 3.92))
    # Recompute matching tangent anchor at t_fip
    idx_to = int(np.argmin(np.abs(t - t_takeoff)))
    y_to_val = float(y_pulse[idx_to])

    # Average "cruising speed" during steady growth phase
    mask_steady = (t >= t_fip) & (t <= t_steady_end)
    v_cruise = float(np.mean(dy_pulse_exact[mask_steady]))

    # Smooth formative/accel/steady/slowdown piecewise segments for panel A & B
    dy_ideal_plot = np.gradient(y_ideal_blend, t)
    # Rescale panel B ideal so peak is ~2.1x pulse2 peak, matching original Joule ratio
    scale_ideal_b = 1.0
    # Actually match exact visual ratio:
    # peak of dy_ideal_plot ~ 0.43, peak of dy_pulse_exact ~ 0.25 -> rescale panel B slightly
    return {
        "t": t,
        "t_takeoff": t_takeoff,
        "t_fip": t_fip,
        "t_steady_end": t_steady_end,
        "y_pulse": y_pulse,
        "y_early": y_early,
        "y_ideal": y_ideal_blend,
        "y_to": y_to_val,
        "y_fip": y_fip_val,
        "dy_pulse": dy_pulse_exact,
        "dy_pulse_j": dy_pulse_exact_j,
        "dy_early": dy_early,
        "dy_ideal": dy_ideal_plot * scale_ideal_b,
        "v_cruise": v_cruise,
    }


def make_panel_c_data(spec: dict):
    """Synthesize realistic multi-phase stacked trajectories for 6 technology domains."""
    yrs = np.linspace(spec["x0"], spec["x1"], 120)
    u = np.clip((yrs - spec["x0"]) / (spec["x1"] - spec["x0"]), 0.0, 1.0)
    rng = np.random.default_rng(spec["seed"])

    # Formative phase (below zero): grows then peaks then shrinks as systems mature
    peak_pos = spec["f_peak"]
    form_env = np.exp(-0.5 * ((u - peak_pos) / spec["f_w"]) ** 2)
    form = spec["f_amp"] * form_env * np.clip((u - spec["f_start"]) / 0.16, 0.0, 1.0)
    # Keep tail slightly present near end
    form = np.maximum(form, spec["f_tail"] * np.clip((u - spec["f_start"]) / 0.2, 0.0, 1.0))
    # Subtle step smoothness
    form = np.convolve(form, np.ones(3) / 3.0, mode="same")

    # Positive phases (initial accel, steady 1 pulse, steady 2 pulses, steady >2 pulses)
    def grow(start, width, amp):
        g = amp * expit((u - start) / width) * np.clip((u - (start - 0.12)) / 0.12, 0.0, 1.0)
        return np.maximum(0.0, g)

    accel = grow(spec["a_s"], spec["a_w"], spec["a_amp"])
    # Optional slight dip at very end for mature domains (like Solar/Mobiles)
    if spec.get("a_dip", 0.0) > 0:
        accel *= (1.0 - spec["a_dip"] * np.exp(-0.5 * ((u - 0.96) / 0.08) ** 2))
    s1 = grow(spec["s1_s"], spec["s1_w"], spec["s1_amp"])
    s2 = grow(spec["s2_s"], spec["s2_w"], spec["s2_amp"])
    s3 = grow(spec["s3_s"], spec["s3_w"], spec["s3_amp"])

    # Add gentle discrete-like ripple matching empirical sample counts
    def ripple(arr, scale):
        r = scale * np.cumsum(rng.normal(0, 0.28, size=len(arr)))
        r -= np.linspace(r[0], r[-1], len(arr))
        return np.maximum(0.0, arr + r * (arr > 1.5))

    return yrs, -form, ripple(s3, 0.55), ripple(s2, 0.7), ripple(s1, 0.8), ripple(accel, 0.9)


def draw_arrow_axes(ax, x_max: float, y_max: float, color: str):
    """Draw clean L-shaped axes with crisp arrowheads matching Joule Fig. 1."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])

    # Axes lines with arrowheads
    ax.annotate(
        "", xy=(x_max, 0), xytext=(0, 0),
        arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.30", color=color, lw=1.45, shrinkA=0, shrinkB=0),
        clip_on=False, zorder=5,
    )
    ax.annotate(
        "", xy=(0, y_max), xytext=(0, 0),
        arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.30", color=color, lw=1.45, shrinkA=0, shrinkB=0),
        clip_on=False, zorder=5,
    )


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    c = resolve_colors()

    t = np.linspace(0.28, 10.65, 900)
    d = make_diffusion_curves(t)
    t_to = d["t_takeoff"]
    t_fip = d["t_fip"]
    t_se = d["t_steady_end"]

    # Match original portrait aspect ratio (2925x3097, ar=0.944)
    fig = plt.figure(figsize=(10.2, 10.8), facecolor="#FFFFFF")
    gs = GridSpec(
        3, 6, figure=fig,
        height_ratios=[1.12, 1.38, 0.62],
        hspace=0.20, wspace=0.075,
        left=0.082, right=0.975, top=0.955, bottom=0.052,
    )

    # =========================================================================
    # Panel A: Cumulative diffusion S-curve
    # =========================================================================
    axA = fig.add_subplot(gs[0, :])
    axA.set_facecolor("#FFFFFF")
    axA.set_xlim(0.0, 11.2)
    axA.set_ylim(-0.04, 1.24)
    draw_arrow_axes(axA, 11.15, 1.18, c["axis"])

    # Faint vertical phase dividers spanning top to bottom
    for xv in (t_to, t_fip, t_se):
        axA.plot([xv, xv], [0.0, 1.22], color="#e5e3e0", lw=1.0, zorder=0)

    # Ideal logistic (dash-dot black)
    axA.plot(t[t >= 0.4], d["y_ideal"][t >= 0.4], color="#222222", ls=(0, (5, 2.5, 1.2, 2.5)), lw=1.4, zorder=2)
    # Early logistic stagnation fit (dotted black)
    axA.plot(t[t >= 0.4], d["y_early"][t >= 0.4], color="#222222", ls=(0, (1.1, 2.1)), lw=1.55, zorder=2)

    # Multi-pulse growth curve colored by phase!
    m1 = (t >= 0.4) & (t <= t_to)
    m2 = (t >= t_to) & (t <= t_fip)
    m3 = (t >= t_fip) & (t <= t_se)
    m4 = t >= t_se
    axA.plot(t[m1], d["y_pulse"][m1], color=c["formative"], lw=2.0, zorder=3)
    axA.plot(t[m2], d["y_pulse"][m2], color=c["accel"], lw=2.1, zorder=3)
    axA.plot(t[m3], d["y_pulse"][m3], color=c["steady_orange"], lw=2.25, zorder=3)
    axA.plot(t[m4], d["y_pulse"][m4], color=c["slowdown"], lw=2.0, zorder=3)

    # Key markers: takeoff star & first inflection point solid circle
    axA.scatter([t_to], [d["y_to"]], marker="*", s=165, facecolor="#FFFFFF", edgecolor="#18181b", linewidth=1.25, zorder=6)
    axA.scatter([t_fip], [d["y_fip"]], marker="o", s=62, facecolor="#18181b", edgecolor="#18181b", zorder=6)

    # Top phase bracket bars (matching Joule Fig. 1 exactly)
    by = 1.21
    brackets = [
        (0.32, t_to - 0.06, c["formative"], "孕育期"),
        (t_to + 0.06, t_fip - 0.06, c["accel"], "初始加速期"),
        (t_fip + 0.06, t_se - 0.06, c["steady_orange"], "稳定增长期"),
        (t_se + 0.06, 10.65, c["slowdown"], "趋缓期"),
    ]
    for x0, x1, col, label in brackets:
        axA.plot([x0, x1], [by, by], color=col, lw=1.65, clip_on=False)
        axA.plot([x0, x0], [by - 0.022, by + 0.022], color=col, lw=1.45, clip_on=False)
        axA.plot([x1, x1], [by - 0.022, by + 0.022], color=col, lw=1.45, clip_on=False)
        axA.text((x0 + x1) * 0.5, by - 0.032, label, color=col, fontsize=11.0,
                 fontweight="normal", ha="center", va="top", clip_on=False)

    # Panel A annotations
    axA.text(t_to - 0.14, d["y_to"] + 0.065, "起飞点", fontsize=10.5, ha="right", va="bottom", color=c["ink"])
    axA.text(t_fip + 0.18, d["y_fip"] - 0.015, "首个拐点", fontsize=10.5, ha="left", va="top", color=c["ink"])

    axA.text(4.15, 0.99, "理想 Logistic S 曲线\n（基于早期数据外推假设上限）",
             fontsize=10.0, fontstyle="italic", color="#222222", ha="center", va="bottom", linespacing=1.35)
    axA.text(7.55, 0.50, "多脉冲增长轨迹\n反映驱动力与政策壁垒\n动态博弈过程",
             fontsize=10.2, fontstyle="italic", color=c["steady_orange"], ha="center", va="center", linespacing=1.38)
    axA.text(10.02, 1.03, "最终饱和上限，$L$", fontsize=10.4, color=c["ink"], ha="center", va="bottom")
    axA.text(10.02, 0.14, "早期拟合曲线将首个拐点\n误判为停滞信号",
             fontsize=9.6, fontstyle="italic", color="#222222", ha="center", va="center", linespacing=1.35)

    axA.set_ylabel("技术部署规模", fontsize=11.5, fontweight="normal", color=c["ink"], labelpad=10)
    axA.text(5.55, -0.055, "时间", fontsize=11.0, color=c["ink"], ha="center", va="top")

    # =========================================================================
    # Panel B: Growth rate / annual additions (derivative of panel A)
    # =========================================================================
    axB = fig.add_subplot(gs[1, :])
    axB.set_facecolor("#FFFFFF")
    # Rescale B curves to clean visual height
    max_b = max(float(np.max(d["dy_ideal"])), float(np.max(d["dy_pulse_j"]))) * 1.12
    axB.set_xlim(0.0, 11.2)
    axB.set_ylim(-0.012, max_b)
    draw_arrow_axes(axB, 11.15, max_b * 0.97, c["axis"])

    for xv in (t_to, t_fip, t_se):
        axB.plot([xv, xv], [0.0, max_b * 0.95], color="#e5e3e0", lw=1.0, zorder=0)

    # Ideal rate bell curve (dash-dot)
    axB.plot(t[t >= 0.4], d["dy_ideal"][t >= 0.4], color="#222222", ls=(0, (5, 2.5, 1.2, 2.5)), lw=1.4, zorder=2)
    # Early stagnation bell curve (dotted)
    # Scale early derivative slightly so it smoothly meets pulse peak at t_fip
    dy_early_match = d["dy_early"] * (float(d["dy_pulse"][int(np.argmin(np.abs(t - t_fip)))]) / float(np.max(d["dy_early"])))
    axB.plot(t[t >= 0.4], dy_early_match[t >= 0.4], color="#222222", ls=(0, (1.1, 2.1)), lw=1.55, zorder=2)

    # Multi-pulse growth rate curve colored by phase
    axB.plot(t[m1], d["dy_pulse_j"][m1], color=c["formative"], lw=1.9, zorder=3)
    axB.plot(t[m2], d["dy_pulse_j"][m2], color=c["accel"], lw=2.1, zorder=3)
    axB.plot(t[m3], d["dy_pulse_j"][m3], color=c["steady_orange"], lw=2.25, zorder=3)
    axB.plot(t[m4], d["dy_pulse_j"][m4], color=c["slowdown"], lw=2.0, zorder=3)

    # Average cruising speed dashed line during steady growth phase
    axB.plot([t_fip, t_se], [d["v_cruise"], d["v_cruise"]],
             color=c["steady_orange"], ls=(0, (5, 3.2)), lw=1.65, zorder=2)

    # Markers at takeoff and first inflection point
    idx_to = int(np.argmin(np.abs(t - t_to)))
    idx_fip = int(np.argmin(np.abs(t - t_fip)))
    dy_to = float(d["dy_pulse"][idx_to])
    dy_fip = float(d["dy_pulse"][idx_fip])
    axB.scatter([t_to], [dy_to], marker="*", s=165, facecolor="#FFFFFF", edgecolor="#18181b", linewidth=1.25, zorder=6)
    axB.scatter([t_fip], [dy_fip], marker="o", s=62, facecolor="#18181b", edgecolor="#18181b", zorder=6)

    # Peak indices for subsequent pulses
    mask_p2 = (t > 5.0) & (t < 7.0)
    idx_p2 = int(np.argmax(d["dy_pulse"] * mask_p2))
    mask_p3 = (t > 7.2) & (t < 8.8)
    idx_p3 = int(np.argmax(d["dy_pulse"] * mask_p3))

    # Panel B annotations with crisp leader lines
    axB.text(2.18, max_b * 0.85, "理想 Logistic 曲线假设\n加速期较长且随后骤降",
             fontsize=10.0, fontstyle="italic", color="#222222", ha="center", va="center", linespacing=1.35)
    axB.annotate("首个拐点处峰值\n增长率，$G_{\\mathrm{fip}}$",
                 xy=(t_fip - 0.08, dy_fip + 0.008), xytext=(1.75, dy_fip + max_b * 0.14),
                 fontsize=9.9, color=c["ink"], ha="center", va="center", linespacing=1.3,
                 arrowprops=dict(arrowstyle="-", color="#444444", lw=0.9))

    axB.annotate("", xy=(t[idx_p2], d["dy_pulse"][idx_p2] + 0.008), xytext=(6.25, max_b * 0.64),
                 arrowprops=dict(arrowstyle="-", color="#444444", lw=0.85))
    axB.annotate("", xy=(t[idx_p3], d["dy_pulse"][idx_p3] + 0.008), xytext=(7.68, max_b * 0.64),
                 arrowprops=dict(arrowstyle="-", color="#444444", lw=0.85))
    axB.text(7.00, max_b * 0.70, "后续脉冲阶段的增长率\n可显著高于首个拐点",
             fontsize=10.0, fontstyle="italic", color=c["steady_orange"], ha="center", va="center", linespacing=1.35)

    axB.text(10.12, d["v_cruise"] - max_b * 0.035,
             "稳定增长期平均增速\n“巡航速度”通常低于 $G_{\\mathrm{fip}}$",
             fontsize=9.6, fontstyle="italic", color=c["steady_orange"], ha="center", va="center", linespacing=1.35)

    axB.set_ylabel("年度新增规模", fontsize=11.5, fontweight="normal", color=c["ink"], labelpad=10)
    axB.text(5.55, -max_b * 0.048, "时间", fontsize=11.0, color=c["ink"], ha="center", va="top")

    # =========================================================================
    # Panel C: 6 small-multiple stacked phase distribution panels
    # =========================================================================
    specs = [
        dict(title="分布式光伏", x0=1982, x1=2025, ticks=[2000, 2020], seed=11,
             t_to=2011, t_fip=2024.5, f_start=0.05, f_peak=0.72, f_w=0.22, f_amp=165, f_tail=42,
             a_s=0.78, a_w=0.09, a_amp=58, a_dip=0.18, s1_s=0.83, s1_w=0.08, s1_amp=34, s2_s=0.88, s2_w=0.07, s2_amp=36, s3_s=0.95, s3_w=0.06, s3_amp=6),
        dict(title="陆上风电", x0=1978, x1=2025, ticks=[1980, 2000, 2020], seed=12,
             t_to=1999, t_fip=2022, f_start=0.08, f_peak=0.80, f_w=0.26, f_amp=102, f_tail=18,
             a_s=0.68, a_w=0.11, a_amp=16, a_dip=0.12, s1_s=0.76, s1_w=0.09, s1_amp=14, s2_s=0.84, s2_w=0.08, s2_amp=22, s3_s=0.93, s3_w=0.07, s3_amp=7),
        dict(title="核能发电", x0=1956, x1=2025, ticks=[1960, 1980, 2000, 2020], seed=13,
             t_to=1971, t_fip=1978, f_start=0.02, f_peak=0.20, f_w=0.14, f_amp=18, f_tail=3,
             a_s=0.22, a_w=0.08, a_amp=6, a_dip=0.1, s1_s=0.30, s1_w=0.09, s1_amp=10, s2_s=0.36, s2_w=0.09, s2_amp=11, s3_s=0.45, s3_w=0.10, s3_amp=12),
        dict(title="联合循环燃气", x0=1954, x1=2025, ticks=[1960, 1980, 2000, 2020], seed=14,
             t_to=1972, t_fip=1984, f_start=0.06, f_peak=0.58, f_w=0.24, f_amp=34, f_tail=4,
             a_s=0.54, a_w=0.11, a_amp=13, a_dip=0.05, s1_s=0.66, s1_w=0.10, s1_amp=17, s2_s=0.72, s2_w=0.10, s2_amp=15, s3_s=0.80, s3_w=0.09, s3_amp=9),
        dict(title="高速网络节点", x0=1986, x1=2025, ticks=[1990, 2000, 2010, 2020], seed=15,
             t_to=1996, t_fip=2012.5, f_start=0.05, f_peak=0.34, f_w=0.26, f_amp=176, f_tail=22,
             a_s=0.45, a_w=0.14, a_amp=56, a_dip=0.22, s1_s=0.54, s1_w=0.13, s1_amp=58, s2_s=0.62, s2_w=0.12, s2_amp=66, s3_s=0.74, s3_w=0.11, s3_amp=30),
        dict(title="移动通信终端", x0=1978, x1=2025, ticks=[1980, 2000, 2020], seed=16,
             t_to=1997, t_fip=2010.5, f_start=0.05, f_peak=0.44, f_w=0.16, f_amp=155, f_tail=24,
             a_s=0.48, a_w=0.11, a_amp=22, a_dip=0.45, s1_s=0.52, s1_w=0.10, s1_amp=66, s2_s=0.58, s2_w=0.11, s2_amp=52, s3_s=0.70, s3_w=0.12, s3_amp=44),
    ]

    for idx, sp in enumerate(specs):
        ax = fig.add_subplot(gs[2, idx])
        ax.set_facecolor("#FFFFFF")
        yrs, form, s3, s2, s1, accel = make_panel_c_data(sp)

        ax.axhline(0, color="#c8c5c0", lw=0.8, zorder=1)
        ax.grid(axis="y", color=c["grid"], lw=0.7, zorder=0)

        # Below-zero formative area
        ax.fill_between(yrs, form, 0, color=c["formative_fill"], lw=0, zorder=2)

        # Positive stacked phase areas
        b1 = s3
        b2 = b1 + s2
        b3 = b2 + s1
        b4 = b3 + accel
        ax.fill_between(yrs, 0, b1, color=c["steady_red"], lw=0, zorder=3)
        ax.fill_between(yrs, b1, b2, color=c["steady_orange"], lw=0, zorder=3)
        ax.fill_between(yrs, b2, b3, color=c["steady_gold"], lw=0, zorder=3)
        ax.fill_between(yrs, b3, b4, color=c["accel"], lw=0, zorder=3)

        # Vertical reference lines (global takeoff dotted, 1st inflection dashed)
        ax.axvline(sp["t_to"], color="#3f3f46", ls=(0, (1.4, 2.2)), lw=1.25, zorder=4)
        ax.axvline(sp["t_fip"], color="#3f3f46", ls=(0, (4.5, 3.0)), lw=1.25, zorder=4)

        ax.set_xlim(sp["x0"], sp["x1"])
        ax.set_ylim(-185, 215)
        ax.set_xticks(sp["ticks"])
        ax.tick_params(axis="x", labelsize=8.4, length=3.0, pad=2.5, colors=c["ink"])
        ax.set_title(sp["title"], fontsize=10.3, fontweight="bold", color=c["ink"], pad=5)

        for side in ("top", "right", "bottom", "left"):
            ax.spines[side].set_color("#27272a")
            ax.spines[side].set_linewidth(0.85)

        if idx == 0:
            ax.set_yticks([-100, 0, 100, 200])
            ax.tick_params(axis="y", labelsize=8.8, length=3.0, pad=2.5, colors=c["ink"])
            ax.set_ylabel("处于各阶段\n样本数量", fontsize=10.2, color=c["ink"], labelpad=6)
            # In-panel legend labels matching original Joule Fig. 1C
            ax.text(1983.5, 196, "全局起飞点", fontsize=8.3, color="#27272a", va="top", ha="left",
                    bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.8, alpha=0.82), zorder=5)
            ax.text(1983.5, 118, "初始加速", fontsize=8.5, fontweight="bold", color=c["accel"], va="center", ha="left",
                    bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.8, alpha=0.82), zorder=5)
            ax.text(1983.5, -138, "孕育期", fontsize=8.5, fontweight="bold", color="#78716c", va="center", ha="left",
                    bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.8, alpha=0.82), zorder=5)
        else:
            ax.set_yticks([-100, 0, 100, 200])
            ax.set_yticklabels([])
            ax.tick_params(axis="y", length=0)

        if idx == 1:
            ax.text(1982, 74, "稳态：单脉冲", fontsize=8.2, fontweight="bold", color=c["steady_gold"], va="center", ha="left",
                    bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.8, alpha=0.85), zorder=5)
            ax.text(1982, -138, "稳态：双脉冲", fontsize=8.2, fontweight="bold", color=c["steady_orange"], va="center", ha="left",
                    bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.8, alpha=0.85), zorder=5)
            ax.annotate("", xy=(2019, 18), xytext=(2012, -118),
                        arrowprops=dict(arrowstyle="-", color="#3f3f46", lw=0.8), zorder=5)
        if idx == 2:
            ax.text(1960, 74, "稳态：>2 脉冲", fontsize=8.2, fontweight="bold", color=c["steady_red"], va="center", ha="left",
                    bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.8, alpha=0.86), zorder=5)
            ax.text(1982, -68, "全局首个拐点", fontsize=8.1, color="#27272a", va="top", ha="left",
                    bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.8, alpha=0.86), zorder=5)

    fig.text(0.525, 0.014, "年份", fontsize=10.8, color=c["ink"], ha="center", va="center")

    # Crisp panel labels A, B, C aligned left
    fig.text(0.022, 0.958, "A", fontsize=16.5, fontweight="bold", color=c["ink"], va="top", ha="left")
    fig.text(0.022, 0.630, "B", fontsize=16.5, fontweight="bold", color=c["ink"], va="top", ha="left")
    fig.text(0.022, 0.236, "C", fontsize=16.5, fontweight="bold", color=c["ink"], va="top", ha="left")

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
