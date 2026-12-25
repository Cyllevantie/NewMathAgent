import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = get_palette("auto")
        c_event = pal[0]
        c_stable = pal[1] if len(pal) > 1 else "#2A4B9B"
        return c_event, c_stable, c_stable
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return cmap(0.18), cmap(0.82), cmap(0.78)
    # Exact colors matching the reference figure
    return "#F40000", "#0028FF", "#2850F8"


def compute_km_log_ci(event_times, censor_times, z=1.959963984540054):
    """Pure NumPy Kaplan-Meier estimator with Greenwood log-scale 95% CI."""
    all_t = sorted(set(list(event_times) + list(censor_times)))
    ev_counts = {}
    ce_counts = {}
    for t in event_times:
        ev_counts[t] = ev_counts.get(t, 0) + 1
    for t in censor_times:
        ce_counts[t] = ce_counts.get(t, 0) + 1

    n_at_risk = len(event_times) + len(censor_times)
    surv = 1.0
    gw_sum = 0.0

    t_out = [0.0]
    s_out = [1.0]
    lo_out = [1.0]
    hi_out = [1.0]

    for t in all_t:
        d = ev_counts.get(t, 0)
        c = ce_counts.get(t, 0)
        if d > 0:
            surv *= (n_at_risk - d) / n_at_risk
            if n_at_risk > d:
                gw_sum += d / (n_at_risk * (n_at_risk - d))
            if surv > 0.0:
                se_log = np.sqrt(gw_sum)
                lo = max(0.0, surv * np.exp(-z * se_log))
                hi = min(1.0, surv * np.exp(z * se_log))
            else:
                lo = 0.0
                hi = 0.0
            t_out.append(float(t))
            s_out.append(float(surv))
            lo_out.append(float(lo))
            hi_out.append(float(hi))
        n_at_risk -= d + c

    return np.array(t_out), np.array(s_out), np.array(lo_out), np.array(hi_out)


def count_at_risk(event_times, censor_times, time_points):
    all_t = np.array(list(event_times) + list(censor_times), dtype=float)
    return [int(np.sum(all_t >= tp)) for tp in time_points]


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_event, c_stable, c_tick = resolve_colors()

    # Exact event/censor times reconstructed from reference KM steps & risk table
    # Group 1 (异常组): n = 15, all 15 events; at risk at [0,1,2,3,4,5] = [15,7,1,0,0,0]
    event_times_g1 = [
        0.27, 0.34, 0.39, 0.50, 0.53,
        0.64, 0.68, 0.96, 1.02, 1.08,
        1.27, 1.44, 1.46, 1.56, 2.12,
    ]
    censor_times_g1 = []

    # Group 2 (稳定组): n = 13, 0 events, 13 censored; at risk at [0,1,2,3,4,5] = [13,11,10,10,10,4]
    event_times_g2 = []
    censor_times_g2 = [
        0.75, 0.96, 1.99,
        4.13, 4.42, 4.47, 4.50, 4.57, 4.62,
        5.01, 5.08, 5.15, 5.39,
    ]

    t1, s1, lo1, hi1 = compute_km_log_ci(event_times_g1, censor_times_g1)
    # Build extended step arrays so the shaded band ends cleanly right at the final drop
    # (just like ggplot2/survminer step ribbon).
    t1_band = t1.copy()
    lo1_band = lo1.copy()
    hi1_band = hi1.copy()

    # Reference figure aspect ratio: 989 / 878 = 1.1264
    fig = plt.figure(figsize=(6.80, 6.04), facecolor="#FFFFFF")
    ax = fig.add_axes([0.235, 0.255, 0.720, 0.560])
    ax.set_facecolor("#FFFFFF")

    # 95% confidence band (step-post) for Group 1
    # Mask the zero-width terminal point by repeating up to t=2.12 using previous step values
    ax.fill_between(
        t1_band,
        lo1_band,
        hi1_band,
        step="post",
        color=c_event,
        alpha=0.22,
        linewidth=0,
        zorder=1,
    )

    # Group 1 KM curve (异常组)
    ax.step(t1, s1, where="post", color=c_event, linewidth=2.6, zorder=3)

    # Group 2 KM curve (稳定组)
    t2_line = np.array([0.0, max(censor_times_g2)])
    s2_line = np.array([1.0, 1.0])
    ax.step(t2_line, s2_line, where="post", color=c_stable, linewidth=2.6, zorder=4)

    # Censored tick marks (+) for Group 2
    ax.scatter(
        censor_times_g2,
        np.ones(len(censor_times_g2)),
        marker="+",
        s=92,
        linewidths=1.45,
        color=c_tick,
        zorder=5,
    )

    # Axes limits, ticks, and spines
    ax.set_xlim(-0.10, 5.50)
    ax.set_ylim(-0.025, 1.045)

    time_ticks = [0, 1, 2, 3, 4, 5]
    ax.set_xticks(time_ticks)
    ax.set_xticklabels([str(x) for x in time_ticks], fontsize=15.0, color="#111111")

    y_ticks = [0.00, 0.25, 0.50, 0.75, 1.00]
    ax.set_yticks(y_ticks)
    ax.set_yticklabels([f"{y:.2f}" for y in y_ticks], fontsize=15.0, color="#111111")

    ax.tick_params(axis="both", which="major", direction="out", length=5.5, width=1.6, pad=5, color="#000000")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.6)
    ax.spines["bottom"].set_linewidth(1.6)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")

    # Axis labels (desensitized & localized to Chinese)
    ax.set_ylabel("存续概率", fontsize=17.5, color="#111111", labelpad=8)
    ax.set_xlabel("时间（年）", fontsize=17.0, color="#111111", labelpad=3)

    # Legend (matching reference style: compact horizontal line handles, no border)
    legend_handles = [
        Line2D([0], [0], color=c_event, lw=2.8, label="异常组"),
        Line2D([0], [0], color=c_stable, lw=2.8, label="稳定组"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="center left",
        bbox_to_anchor=(0.565, 0.335),
        frameon=False,
        fontsize=14.5,
        handlelength=0.95,
        handletextpad=0.6,
        labelspacing=0.65,
    )

    # Log-rank P value text below legend
    ax.text(
        0.585,
        0.175,
        "对数秩 $P < 0.001$",
        transform=ax.transAxes,
        fontsize=13.5,
        color="#111111",
        ha="left",
        va="center",
    )

    # Risk table aligned under x-ticks (well below xlabel to guarantee zero overlap)
    risk_g1 = count_at_risk(event_times_g1, censor_times_g1, time_ticks)
    risk_g2 = count_at_risk(event_times_g2, censor_times_g2, time_ticks)

    trans_risk = ax.get_xaxis_transform()
    y_row1 = -0.285
    y_row2 = -0.405

    # Row labels placed right next to x=0 column matching reference spacing
    ax.text(-0.24, y_row1, "异常组", transform=trans_risk, fontsize=15.0, color=c_event, ha="right", va="center")
    ax.text(-0.24, y_row2, "稳定组", transform=trans_risk, fontsize=15.0, color=c_stable, ha="right", va="center")

    for tp, r1, r2 in zip(time_ticks, risk_g1, risk_g2):
        ax.text(tp, y_row1, str(r1), transform=trans_risk, fontsize=15.5, color=c_event, ha="center", va="center")
        ax.text(tp, y_row2, str(r2), transform=trans_risk, fontsize=15.5, color=c_stable, ha="center", va="center")

    # Title and panel letter C
    fig.text(
        0.555,
        0.865,
        "存续率分析：双工况队列稳定性对比",
        fontsize=18.0,
        color="#111111",
        ha="center",
        va="center",
    )
    fig.text(
        0.045,
        0.945,
        "C",
        fontsize=27.0,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
