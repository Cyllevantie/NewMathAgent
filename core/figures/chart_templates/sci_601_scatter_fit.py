import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _mix_with_white(hex_color, weight):
    """Blend hex_color with pure white; weight in [0, 1] is fraction of color kept."""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    rr = int(round(255 * (1.0 - weight) + r * weight))
    gg = int(round(255 * (1.0 - weight) + g * weight))
    bb = int(round(255 * (1.0 - weight) + b * weight))
    return f"#{rr:02X}{gg:02X}{bb:02X}"


def _resolve_colors():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
        if cmap_env:
            cmap = plt.get_cmap(cmap_env)
            c_high = matplotlib.colors.to_hex(cmap(0.18))
            c_low = matplotlib.colors.to_hex(cmap(0.80))
        else:
            c_high = pal[0]
            c_low = pal[1] if len(pal) > 1 else pal[-1]
        bg_high = _mix_with_white(c_high, 0.14)
        bg_low = _mix_with_white(c_low, 0.10)
        ci_alpha = 0.24
    elif cmap_env:
        cmap = plt.get_cmap(cmap_env)
        c_high = matplotlib.colors.to_hex(cmap(0.18))
        c_low = matplotlib.colors.to_hex(cmap(0.80))
        bg_high = _mix_with_white(c_high, 0.14)
        bg_low = _mix_with_white(c_low, 0.10)
        ci_alpha = 0.24
    else:
        # Exact colors sampled from reference image
        c_high = "#FC0905"
        c_low = "#0433FF"
        bg_high = "#FFE7E3"
        bg_low = "#F5FDFF"
        ci_alpha = 0.19

    return c_high, c_low, bg_high, bg_low, ci_alpha


def _kaplan_meier(times, events):
    """Compute KM survival curve and Greenwood 95% CI (log-log or plain normal)."""
    times = np.asarray(times, dtype=float)
    events = np.asarray(events, dtype=int)
    order = np.argsort(times)
    times = times[order]
    events = events[order]

    uniq_t = np.unique(times)
    n_total = len(times)
    t_out = [0.0]
    s_out = [1.0]
    lo_out = [1.0]
    hi_out = [1.0]

    s = 1.0
    gw_sum = 0.0
    for t in uniq_t:
        at_risk = np.sum(times >= t)
        d = np.sum((times == t) & (events == 1))
        if d > 0:
            s *= (1.0 - d / at_risk)
            if at_risk > d:
                gw_sum += d / (at_risk * (at_risk - d))
            se = s * np.sqrt(gw_sum)
            if s > 0 and gw_sum > 0:
                # Classic linear Greenwood 95% CI clamped to [0, 1] (matches R survminer plain)
                lo = max(0.0, s - 1.96 * se)
                hi = min(1.0, s + 1.96 * se)
            else:
                lo, hi = s, s
            t_out.append(float(t))
            s_out.append(float(s))
            lo_out.append(float(lo))
            hi_out.append(float(hi))

    max_t = float(times.max())
    if t_out[-1] < max_t:
        t_out.append(max_t)
        s_out.append(s_out[-1])
        lo_out.append(lo_out[-1])
        hi_out.append(hi_out[-1])

    # Censor points and their survival probabilities
    censor_t = times[events == 0]
    censor_s = np.interp(censor_t, t_out, s_out)
    # Use step-post value for censoring markers
    t_arr = np.asarray(t_out)
    s_arr = np.asarray(s_out)
    idx = np.searchsorted(t_arr, censor_t, side="right") - 1
    idx = np.clip(idx, 0, len(s_arr) - 1)
    censor_s = s_arr[idx]

    return (
        np.asarray(t_out),
        np.asarray(s_out),
        np.asarray(lo_out),
        np.asarray(hi_out),
        censor_t,
        censor_s,
    )


def _build_cohort_data():
    """Construct exact synthetic time-to-event data matching reference curves & risk table."""
    # High group: n = 30
    # Risk counts at t=[1, 2, 3, 4, 5, 6, 7, 8]: [28, 17, 15, 13, 11, 8, 1, 0]
    high_events = np.array([
        0.50, 0.96,                                                 # 2 before t=1 -> 28 at risk
        1.04, 1.13, 1.32, 1.39, 1.46, 1.54, 1.63, 1.72, 1.75, 1.82, 1.89,  # 11 in [1,2) -> 17 at risk
        2.47, 2.61,                                                 # 2 in [2,3) -> 15 at risk
        3.03, 3.07,                                                 # 2 in [3,4) -> 13 at risk
        4.05, 4.90,                                                 # 2 in [4,5) -> 11 at risk
    ])
    high_censors = np.array([
        5.09, 5.56, 5.65,                                           # 3 in [5,6) -> 8 at risk
        6.10, 6.32, 6.53, 6.76, 6.84, 6.96, 6.99,                  # 7 in [6,7) -> 1 at risk
        7.12,                                                       # 1 at >=7 -> 0 at t=8
    ])
    t_high = np.concatenate([high_events, high_censors])
    e_high = np.concatenate([np.ones(len(high_events), dtype=int), np.zeros(len(high_censors), dtype=int)])

    # Low group: n = 101
    # Risk counts at t=[1, 2, 3, 4, 5, 6, 7, 8]: [99, 90, 86, 75, 66, 32, 8, 0]
    low_events = np.array([
        0.72, 0.89,                                                 # 2 in (0,1) -> 99 at risk (S=0.980)
        1.02, 1.07, 1.11, 1.14, 1.18, 1.22, 1.52, 1.89, 1.97,      # 9 in [1,2) -> 90 at risk (S=0.891)
        2.12, 2.25, 2.67, 2.84,                                     # 4 in [2,3) -> 86 at risk (S=0.851)
        3.16, 3.23, 3.26, 3.31, 3.36, 3.45, 3.55, 3.60, 3.74, 3.92, # 10 events in [3,4)
        4.15, 4.24, 4.35, 4.41, 4.62, 4.74, 4.82, 4.91, 4.97,      # 9 events in [4,5) -> 66 at risk (S=0.662)
        6.33, 6.36,                                                 # 2 events near 6.35 -> S=0.600 exact
    ])
    # Censors so at-risk counts match [99, 90, 86, 75, 66, 32, 8, 0]
    # Before t=4: 101 - 2 - 9 - 4 - 10 = 76 -> need 1 censor in [3,4) to make 75 at risk at t=4
    low_censors = np.concatenate([
        np.array([3.82]),                                           # 1 in [3,4) -> 75 at t=4
        # In [5,6): 66 - 32 = 34 censors
        np.array([
            5.01, 5.04, 5.06, 5.09, 5.12, 5.15, 5.17, 5.20, 5.22, 5.25,
            5.28, 5.31, 5.34, 5.38, 5.42, 5.46, 5.50, 5.55, 5.59, 5.63,
            5.67, 5.71, 5.74, 5.77, 5.80, 5.83, 5.86, 5.89, 5.92, 5.94,
            5.96, 5.97, 5.98, 5.99,
        ]),
        # In [6,7): 32 - 2 events - 8 = 22 censors
        np.array([
            6.02, 6.05, 6.08, 6.10, 6.13, 6.15, 6.18, 6.20, 6.23, 6.26,
            6.29, 6.40, 6.45, 6.49, 6.53, 6.58, 6.62, 6.68, 6.73, 6.78,
            6.84, 6.92,
        ]),
        # At >=7: 8 censors up to 7.65
        np.array([7.08, 7.18, 7.25, 7.31, 7.42, 7.49, 7.56, 7.64]),
    ])
    t_low = np.concatenate([low_events, low_censors])
    e_low = np.concatenate([np.ones(len(low_events), dtype=int), np.zeros(len(low_censors), dtype=int)])

    return t_high, e_high, t_low, e_low


def _build_beeswarm(rng):
    """Generate realistic log2 scores and tapered beeswarm x-offsets matching reference."""
    cutoff_exp = 3.40

    # High group: 30 red circles tightly packed between 2^3.55 and 2^7.05
    y_high_exp = np.array([
        3.56, 3.60, 3.64, 3.68, 3.72, 3.76, 3.80, 3.85, 3.90, 3.96,
        4.04, 4.14, 4.24, 4.38, 4.52, 4.66, 4.82, 4.98, 5.14, 5.32,
        5.48, 5.64, 5.80, 5.96, 6.10, 6.26, 6.42, 6.58, 6.74, 6.95,
    ])
    y_high_exp = np.clip(y_high_exp + rng.uniform(-0.07, 0.07, size=len(y_high_exp)), cutoff_exp + 0.20, 7.10)
    x_high = np.zeros(len(y_high_exp))
    for i, ye in enumerate(y_high_exp):
        dist = (ye - cutoff_exp) / (7.05 - cutoff_exp)
        half_w = 0.23 * (1.0 - 0.35 * (dist ** 1.35))
        if i % 3 == 0:
            x_high[i] = rng.uniform(-half_w * 0.28, half_w * 0.28)
        else:
            side = -1.0 if (i % 2 == 0) else 1.0
            x_high[i] = side * rng.uniform(0.05, half_w)

    # Low group: 101 blue squares forming dense inverted-teardrop funnel from 2^3.22 down to 2^-7.0
    n_low = 101
    u = np.linspace(0.0, 1.0, n_low)
    y_low_exp = 3.22 - 10.15 * (u ** 1.92)
    y_low_exp = np.clip(y_low_exp + rng.uniform(-0.12, 0.12, size=n_low), -7.05, cutoff_exp - 0.20)

    x_low = np.zeros(n_low)
    for i, ye in enumerate(y_low_exp):
        frac = (ye - (-7.1)) / (cutoff_exp - (-7.1))
        half_w = 0.032 + 0.215 * (frac ** 1.55)
        val = rng.triangular(-half_w, 0.0, half_w)
        if frac > 0.60:
            val = rng.uniform(-half_w, half_w)
        x_low[i] = val

    return cutoff_exp, x_high, 2.0 ** y_high_exp, x_low, 2.0 ** y_low_exp


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_high, c_low, bg_high, bg_low, ci_alpha = _resolve_colors()
    rng = np.random.default_rng(202504)

    # Exact aspect ratio matching reference image (1106 x 852, AR = 1.2981)
    fig = plt.figure(figsize=(7.60, 5.854), dpi=240, facecolor="#FFFFFF")

    # Invisible corner anchors to guarantee exact aspect ratio after bbox_inches="tight"
    fig.patches.extend([
        mpatches.Rectangle((0.0, 0.0), 1.0, 1.0, transform=fig.transFigure,
                           facecolor="none", edgecolor="none", linewidth=0.0)
    ])

    # Panel A (Left): Threshold scatter / beeswarm on log2 scale
    ax_sc = fig.add_axes([0.168, 0.248, 0.168, 0.550])
    # Panel B (Right): Kaplan-Meier survival curve with Greenwood 95% CI
    ax_km = fig.add_axes([0.456, 0.270, 0.482, 0.528])

    # ---------------- Left Panel: Beeswarm Threshold ----------------
    cutoff_exp, x_high, y_high, x_low, y_low = _build_beeswarm(rng)
    cutoff_val = 2.0 ** cutoff_exp

    # Background shaded regions
    ax_sc.axhspan(cutoff_val, 2.0 ** 10, facecolor=bg_high, edgecolor="none", zorder=0)
    ax_sc.axhspan(2.0 ** -10, cutoff_val, facecolor=bg_low, edgecolor="none", zorder=0)

    # Plot scatter points (bold densely packed markers matching reference)
    ax_sc.scatter(x_low, y_low, s=38, marker="s", color=c_low, edgecolors="none",
                  alpha=0.96, zorder=3, rasterized=False)
    ax_sc.scatter(x_high, y_high, s=42, marker="o", color=c_high,
                  edgecolors="#C80704" if c_high == "#FC0905" else c_high,
                  linewidths=0.35, alpha=0.96, zorder=4, rasterized=False)

    # Cutoff dashed line
    ax_sc.axhline(cutoff_val, color="#000000", linestyle=(0, (3.2, 2.8)), linewidth=1.8, zorder=5)

    # Region labels inside panel (placed safely away from dots to guarantee zero overlap)
    ax_sc.text(-0.43, 2.0 ** 8.55, "高值组", color="#111111", fontsize=13.5,
               ha="left", va="center", zorder=6)
    ax_sc.text(-0.43, 2.0 ** -8.35, "低值组", color="#111111", fontsize=13.5,
               ha="left", va="center", zorder=6)

    ax_sc.set_yscale("log", base=2)
    ax_sc.set_ylim(2.0 ** -10, 2.0 ** 10)
    ax_sc.set_xlim(-0.48, 0.48)
    ax_sc.set_yticks([2.0 ** -10, 2.0 ** -5, 2.0 ** 0, 2.0 ** 5, 2.0 ** 10])
    ax_sc.set_yticklabels([r"$2^{-10}$", r"$2^{-5}$", r"$2^{0}$", r"$2^{5}$", r"$2^{10}$"], fontsize=12.0)
    ax_sc.set_xticks([0.0])
    ax_sc.set_xticklabels(["指标 M"], fontsize=13.5)
    ax_sc.set_ylabel("指标 M 综合评分", fontsize=14.8, labelpad=6)

    ax_sc.tick_params(axis="y", which="major", direction="out", length=6.0, width=2.0, color="#000000", pad=4)
    ax_sc.tick_params(axis="y", which="minor", length=0)
    ax_sc.tick_params(axis="x", which="major", direction="out", length=6.0, width=2.0, color="#000000", pad=6)

    ax_sc.spines["left"].set_linewidth(2.0)
    ax_sc.spines["left"].set_color("#000000")
    ax_sc.spines["bottom"].set_linewidth(2.0)
    ax_sc.spines["bottom"].set_color("#000000")
    ax_sc.spines["right"].set_linewidth(0.8)
    ax_sc.spines["right"].set_color("#D0D0D0")
    ax_sc.spines["top"].set_linewidth(0.8)
    ax_sc.spines["top"].set_color("#D0D0D0")

    # ---------------- Right Panel: Kaplan-Meier Curve ----------------
    t_high, e_high, t_low, e_low = _build_cohort_data()
    th, sh, loh, hih, ch_t, ch_s = _kaplan_meier(t_high, e_high)
    tl, sl, lol, hil, cl_t, cl_s = _kaplan_meier(t_low, e_low)

    # Confidence bands (step-post)
    ax_km.fill_between(tl, lol, hil, step="post", facecolor=c_low, alpha=ci_alpha, edgecolor="none", zorder=1)
    ax_km.fill_between(th, loh, hih, step="post", facecolor=c_high, alpha=ci_alpha, edgecolor="none", zorder=2)

    # Survival step curves
    ax_km.step(tl, sl, where="post", color=c_low, linewidth=2.5, zorder=4, label="低值组 (n = 101)")
    ax_km.step(th, sh, where="post", color=c_high, linewidth=2.5, zorder=5, label="高值组 (n = 30)")

    # Censoring vertical tick marks
    ax_km.plot(cl_t, cl_s, linestyle="none", marker="|", color=c_low, markersize=9.0, markeredgewidth=1.5, zorder=6)
    ax_km.plot(ch_t, ch_s, linestyle="none", marker="|", color=c_high, markersize=9.0, markeredgewidth=1.5, zorder=7)

    # Axis limits & ticks
    ax_km.set_xlim(-0.18, 8.15)
    ax_km.set_ylim(0.22, 1.02)
    ax_km.set_xticks([1, 2, 3, 4, 5, 6, 7, 8])
    ax_km.set_xticklabels(["1", "2", "3", "4", "5", "6", "7", "8"], fontsize=13.5)
    ax_km.set_yticks([0.4, 0.6, 0.8, 1.0])
    ax_km.set_yticklabels(["0.4", "0.6", "0.8", "1.0"], fontsize=13.5)
    ax_km.set_xlabel("运行时间 (年)", fontsize=14.8, labelpad=6)
    ax_km.set_ylabel("存续概率", fontsize=14.8, labelpad=8)

    ax_km.tick_params(axis="both", which="major", direction="out", length=6.5, width=2.1, color="#000000", pad=5)
    ax_km.spines["left"].set_linewidth(2.2)
    ax_km.spines["left"].set_color("#000000")
    ax_km.spines["bottom"].set_linewidth(2.2)
    ax_km.spines["bottom"].set_color("#000000")
    ax_km.spines["top"].set_visible(False)
    ax_km.spines["right"].set_visible(False)

    # Legend (high first, then low, matching reference)
    handles, labels = ax_km.get_legend_handles_labels()
    leg = ax_km.legend(
        handles[::-1],
        labels[::-1],
        loc="upper right",
        bbox_to_anchor=(0.99, 0.99),
        frameon=False,
        fontsize=13.5,
        handlelength=0.85,
        handletextpad=0.45,
        labelspacing=0.48,
    )
    for line in leg.get_lines():
        line.set_linewidth(2.8)

    # Log-rank P value annotation
    ax_km.text(0.025, 0.04, "对数秩检验 P < 0.001", transform=ax_km.transAxes,
               fontsize=12.8, color="#111111", ha="left", va="bottom", zorder=8)

    # ---------------- Risk Table Below Right Panel ----------------
    time_points = [1, 2, 3, 4, 5, 6, 7, 8]
    risk_high = [int(np.sum(t_high >= tp)) for tp in time_points]
    risk_low = [int(np.sum(t_low >= tp)) for tp in time_points]

    y_row_high = 0.125
    y_row_low = 0.068

    fig.text(0.415, y_row_high, "高值组", color=c_high, fontsize=13.2, ha="right", va="center")
    fig.text(0.415, y_row_low, "低值组", color=c_low, fontsize=13.2, ha="right", va="center")

    for tp, rh, rl in zip(time_points, risk_high, risk_low):
        x_disp, _ = ax_km.transData.transform((tp, 0.0))
        x_fig, _ = fig.transFigure.inverted().transform((x_disp, 0.0))
        fig.text(x_fig, y_row_high, str(rh), color=c_high, fontsize=13.2, ha="center", va="center")
        fig.text(x_fig, y_row_low, str(rl), color=c_low, fontsize=13.2, ha="center", va="center")

    # ---------------- Titles & Panel Letter ----------------
    fig.text(0.036, 0.922, "M", fontsize=26.0, fontweight="bold", color="#000000", ha="left", va="center")
    fig.text(0.505, 0.858, "系统存续概率：特征指标 M 高值组 vs 低值组", fontsize=16.0,
             color="#000000", ha="center", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.04)
    plt.close(fig)


if __name__ == "__main__":
    main()
