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


def _resolve_colors():
    use_recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if use_recolor:
        pal = list(get_palette("auto"))
        if len(pal) < 5:
            pal = (pal * 5)[:5]
        return {
            "low": pal[0],
            "int": pal[1],
            "high": pal[2],
            "event": pal[3],
            "cens": pal[4],
        }
    return {
        "low": "#4B56A6",
        "int": "#EBA91A",
        "high": "#C41E2B",
        "event": "#E02124",
        "cens": "#8E8E8E",
    }


def _kaplan_meier(times, events):
    """Exact Kaplan-Meier estimator returning step curve coordinates and censor points."""
    times = np.asarray(times, dtype=float)
    events = np.asarray(events, dtype=int)
    order = np.argsort(times, kind="mergesort")
    times = times[order]
    events = events[order]

    uniq = np.unique(times)
    n_at_risk = len(times)
    s_curr = 1.0
    xs = [0.0]
    ys = [1.0]
    cx = []
    cy = []

    for t in uniq:
        mask = times == t
        d = int(events[mask].sum())
        c = int(mask.sum()) - d
        if d > 0:
            xs.append(t)
            ys.append(s_curr)
            s_curr = s_curr * (1.0 - d / n_at_risk)
            xs.append(t)
            ys.append(s_curr)
        if c > 0:
            cx.extend([t] * c)
            cy.extend([s_curr] * c)
        n_at_risk -= (d + c)

    max_x = max(12.6, float(times.max()) + 0.05)
    xs.append(max_x)
    ys.append(s_curr)
    return np.array(xs), np.array(ys), np.array(cx), np.array(cy)


def _at_risk_counts(times, ticks):
    times = np.asarray(times, dtype=float)
    return [int(np.sum(times >= tk - 1e-9)) for tk in ticks]


def _make_group_records(rng, target_counts, event_times, p5_range, p5_bias_fn=None):
    """
    Construct exact individual records (time, event, p5) matching:
    - exact number-at-risk counts at [0, 2, 4, 6, 8, 10, 12]
    - exact specified event times for KM step curve fidelity
    """
    ticks = [0, 2, 4, 6, 8, 10, 12]
    n_total = target_counts[0]
    event_times = sorted(float(t) for t in event_times)
    assert len(event_times) <= n_total

    # Bin boundaries: [0,2), [2,4), [4,6), [6,8), [8,10), [10,12), [12, 13.0]
    events_in_bin = [0] * 7
    for et in event_times:
        if et >= 12.0:
            events_in_bin[6] += 1
        else:
            events_in_bin[int(et // 2)] += 1

    censor_times = []
    for b in range(6):
        drop_total = target_counts[b] - target_counts[b + 1]
        n_cens = drop_total - events_in_bin[b]
        if n_cens < 0:
            raise ValueError(f"Negative censors in bin {b}: drop={drop_total}, ev={events_in_bin[b]}")
        lo = ticks[b] + 0.12
        hi = ticks[b + 1] - 0.08
        if b == 5:
            # Spread nicely across [10, 12)
            c_ts = np.sort(rng.uniform(lo, hi, size=n_cens))
        else:
            c_ts = np.sort(rng.uniform(lo, hi, size=n_cens))
        censor_times.extend(c_ts.tolist())

    rem_cens = target_counts[6] - events_in_bin[6]
    if rem_cens > 0:
        censor_times.extend(np.sort(rng.uniform(12.05, 12.85, size=rem_cens)).tolist())

    times = np.array(event_times + censor_times, dtype=float)
    events = np.array([1] * len(event_times) + [0] * len(censor_times), dtype=int)

    lo_p, hi_p = p5_range
    if p5_bias_fn is not None:
        p5 = np.array([p5_bias_fn(t, e, rng) for t, e in zip(times, events)], dtype=float)
    else:
        p5 = rng.uniform(lo_p, hi_p, size=len(times))
    p5 = np.clip(p5, lo_p, hi_p)
    return times, events, p5


def _generate_cohort_a(seed=2561):
    """Row 1: n = 206 (Low=97, Int=82, High=27)."""
    rng = np.random.default_rng(seed)

    # Low risk: 97 -> 95 -> 94 -> 91 -> 80 -> 49 -> 27
    # Very high survival (>0.90 throughout)
    low_ev = [1.25, 6.45, 8.20, 9.75, 10.65, 10.85]
    def low_p5(t, e, r):
        if e == 1 and t < 5.0:
            return r.uniform(0.905, 0.965)
        u = r.beta(2.6, 1.15)
        return 0.902 + 0.095 * u

    # Int risk: 82 -> 77 -> 76 -> 64 -> 46 -> 27 -> 9
    # Drops gently to ~0.94 at t=2, ~0.83 at t=6.5, ~0.81 at t=12
    int_ev = [
        0.95, 1.22, 1.38, 1.56, 3.72,
        5.12, 5.45, 5.65, 5.82, 6.18, 6.38, 6.52,
        8.28
    ]
    def int_p5(t, e, r):
        if e == 1 and t < 4.5:
            return r.uniform(0.55, 0.895)
        if t < 5.0:
            return r.uniform(0.70, 0.895)
        u = r.beta(2.2, 1.45)
        return 0.505 + 0.392 * u

    # High risk: 27 -> 19 -> 15 -> 12 -> 11 -> 9 -> 7
    # Rapid early drop to ~0.475 at t=5.6, flat thereafter
    high_ev = [
        0.92, 1.14, 1.26, 1.34, 1.42, 1.50, 1.72, 1.88,
        2.32, 2.55, 3.55, 4.18,
        4.75, 5.58
    ]
    def high_p5(t, e, r):
        if e == 1 and t < 3.0:
            return r.uniform(0.06, 0.495)
        u = r.beta(1.5, 1.6)
        return 0.09 + 0.405 * u

    t_low, e_low, p_low = _make_group_records(rng, [97, 95, 94, 91, 80, 49, 27], low_ev, (0.902, 0.997), low_p5)
    t_int, e_int, p_int = _make_group_records(rng, [82, 77, 76, 64, 46, 27, 9], int_ev, (0.505, 0.898), int_p5)
    t_high, e_high, p_high = _make_group_records(rng, [27, 19, 15, 12, 11, 9, 7], high_ev, (0.06, 0.496), high_p5)

    # Slight visual adjustments matching reference panel c outliers (a couple censored low-p5 points)
    cens_low_idx = np.where((e_int == 0) & (t_int > 6.0))[0]
    if len(cens_low_idx) >= 3:
        p_int[cens_low_idx[0]] = 0.54
        p_int[cens_low_idx[1]] = 0.57
    cens_high_idx = np.where((e_high == 0) & (t_high > 6.0))[0]
    if len(cens_high_idx) >= 2:
        p_high[cens_high_idx[0]] = 0.14
        p_high[cens_high_idx[1]] = 0.20

    # Two late high-probability events near x=10.5..11.0 like reference panel c
    ev_low_late = np.where((e_low == 1) & (t_low > 9.0))[0]
    for idx in ev_low_late[:2]:
        p_low[idx] = rng.uniform(0.94, 0.99)

    return {
        "low": (t_low, e_low, p_low),
        "int": (t_int, e_int, p_int),
        "high": (t_high, e_high, p_high),
    }


def _generate_cohort_b(seed=2562):
    """Row 2: n = 99 (Low=8, Int=48, High=43)."""
    rng = np.random.default_rng(seed)

    # Low risk: 8 -> 8 -> 7 -> 6 -> 5 -> 4 -> 0
    low_ev = [2.52, 10.58, 11.88]
    def low_p5(t, e, r):
        return r.uniform(0.905, 0.985)

    # Int risk: 48 -> 44 -> 41 -> 33 -> 29 -> 17 -> 8
    int_ev = [
        1.25, 1.48, 2.52, 2.92,
        4.15, 4.48, 4.78, 5.28, 5.75,
        11.05
    ]
    def int_p5(t, e, r):
        if e == 1 and t < 5.0:
            return r.uniform(0.54, 0.895)
        u = r.beta(1.85, 1.65)
        return 0.506 + 0.388 * u

    # High risk: 43 -> 27 -> 22 -> 18 -> 11 -> 10 -> 6
    high_ev = [
        0.38, 0.52, 0.65, 0.78, 0.88, 0.96, 1.05, 1.18, 1.32, 1.48, 1.65, 1.82,
        2.08, 2.28, 2.55, 2.95, 3.35,
        4.15, 4.78, 5.18,
        10.72, 12.12
    ]
    def high_p5(t, e, r):
        if e == 1 and t < 2.2:
            if r.random() < 0.62:
                return r.uniform(0.002, 0.085)
            return r.uniform(0.085, 0.42)
        if e == 0 and t > 6.0 and r.random() < 0.35:
            return r.uniform(0.005, 0.14)
        return r.uniform(0.015, 0.495)

    t_low, e_low, p_low = _make_group_records(rng, [8, 8, 7, 6, 5, 4, 0], low_ev, (0.905, 0.988), low_p5)
    t_int, e_int, p_int = _make_group_records(rng, [48, 44, 41, 33, 29, 17, 8], int_ev, (0.505, 0.896), int_p5)
    t_high, e_high, p_high = _make_group_records(rng, [43, 27, 22, 18, 11, 10, 6], high_ev, (0.002, 0.496), high_p5)

    # One early high-risk censored point near x=0.65, y=0.56 like reference panel d
    c_int = np.where((e_int == 0) & (t_int < 2.0))[0]
    if len(c_int) > 0:
        p_int[c_int[0]] = 0.56

    return {
        "low": (t_low, e_low, p_low),
        "int": (t_int, e_int, p_int),
        "high": (t_high, e_high, p_high),
    }


def _baseline_curve_family(t_grid, p5_vals, group, rng):
    """
    Generate smooth monotonic individual predicted survival curves S_i(t) passing
    strictly through S_i(5) = p5_i, matching the Weibull/Cox shapes in panels a & b.
    """
    curves = []
    # Base cumulative hazard shape H0(t) normalized so H0(5) = 1.0
    for p5 in p5_vals:
        p5_c = float(np.clip(p5, 0.001, 0.999))
        target_h5 = -np.log(p5_c)

        if group == "low":
            k = rng.uniform(1.10, 1.55)
            tau = rng.uniform(3.2, 5.5)
            raw = 1.0 - np.exp(-((t_grid / tau) ** k))
            # Mild linear drift beyond t=5 so curves stay flat near top
            drift = 0.04 * (t_grid / 10.0)
            shape = raw + drift
        elif group == "int":
            k = rng.uniform(1.35, 1.95)
            tau = rng.uniform(1.9, 3.6)
            raw = 1.0 - np.exp(-((t_grid / tau) ** k))
            drift = rng.uniform(0.06, 0.22) * np.maximum(0.0, t_grid - 1.5) / 8.5
            shape = raw + drift
        else:
            # High risk: sharp steep drop between t=0.4 and t=2.8, flattening afterwards
            k = rng.uniform(1.85, 2.75)
            tau = rng.uniform(1.05, 1.95)
            raw = 1.0 - np.exp(-((t_grid / tau) ** k))
            drift = rng.uniform(0.04, 0.19) * np.maximum(0.0, t_grid - 2.0) / 8.0
            shape = raw + drift

        h5_val = float(np.interp(5.0, t_grid, shape))
        h = shape * (target_h5 / max(h5_val, 1e-9))
        s = np.exp(-h)
        s[0] = 1.0
        curves.append(np.clip(s, 0.0, 1.0))
    return curves


def _style_axes(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.tick_params(
        axis="both",
        which="major",
        direction="in",
        length=3.8,
        width=0.8,
        color="#222222",
        labelsize=9.2,
        pad=4.0,
    )


def _draw_row(
    fig,
    cohort,
    colors,
    row_top,
    row_height,
    letters,
    row_title,
    stats_lines,
    p_text,
    seed,
    is_bottom=False,
):
    rng = np.random.default_rng(seed)
    t_grid = np.linspace(0.0, 10.0, 160)
    ticks = [0, 2, 4, 6, 8, 10, 12]

    y0 = row_top - row_height
    y1 = row_top

    # Exact horizontal positions giving generous room for rotated labels, direct labels & y-labels
    ax_a = fig.add_axes([0.105, y0, 0.188, row_height])
    ax_c = fig.add_axes([0.422, y0, 0.232, row_height])
    ax_e = fig.add_axes([0.768, y0, 0.212, row_height])

    # Far-left rotated cohort label + vertical divider line
    y_mid = (y0 + y1) / 2.0
    fig.text(
        0.023,
        y_mid,
        row_title,
        rotation=90,
        va="center",
        ha="center",
        fontsize=10.5,
        color="#1A1A1A",
        linespacing=1.35,
    )
    divider_line = plt.Line2D(
        [0.052, 0.052],
        [y0 - 0.012, y1 + 0.012],
        transform=fig.transFigure,
        color="#222222",
        linewidth=0.85,
    )
    fig.add_artist(divider_line)

    # Panel letters (bold, top-left aligned like Nature Genetics)
    letter_y = y1 + 0.030
    fig.text(0.010, letter_y, letters[0], fontsize=15.0, fontweight="bold", va="center", ha="left", color="#111111")
    fig.text(0.362, letter_y, letters[1], fontsize=15.0, fontweight="bold", va="center", ha="left", color="#111111")
    fig.text(0.718, letter_y, letters[2], fontsize=15.0, fontweight="bold", va="center", ha="left", color="#111111")

    # ── Panel a / b: Predicted survival probability curves ──
    _style_axes(ax_a)
    for grp, alpha, lw in [("high", 0.56, 0.90), ("int", 0.56, 0.85), ("low", 0.50, 0.85)]:
        _, _, p5_vals = cohort[grp]
        curves = _baseline_curve_family(t_grid, p5_vals, grp, rng)
        for s in curves:
            ax_a.plot(t_grid, s, color=colors[grp], alpha=alpha, linewidth=lw, rasterized=False)

    ax_a.axhline(0.9, color="#111111", linestyle=(0, (4.2, 3.0)), linewidth=1.15, zorder=5)
    ax_a.axhline(0.5, color="#111111", linestyle=(0, (4.2, 3.0)), linewidth=1.15, zorder=5)
    ax_a.axvline(5.0, color="#111111", linestyle=(0, (4.2, 3.0)), linewidth=1.20, zorder=5)
    ax_a.text(5.0, 1.035, "5 年", ha="center", va="bottom", fontsize=9.8, fontweight="bold", color="#111111", clip_on=False)

    # Direct group labels to right of x=10
    ax_a.text(10.35, 0.942, "低风险", color=colors["low"], fontsize=9.5, va="center", ha="left", clip_on=False)
    ax_a.text(10.35, 0.725, "中风险", color=colors["int"], fontsize=9.5, va="center", ha="left", clip_on=False)
    ax_a.text(10.35, 0.305, "高风险", color=colors["high"], fontsize=9.5, va="center", ha="left", clip_on=False)

    ax_a.set_xlim(0.0, 10.0)
    ax_a.set_ylim(0.0, 1.0)
    ax_a.set_xticks([0, 2, 4, 6, 8, 10])
    ax_a.set_xticklabels(["0", "2", "4", "6", "8", "10"])
    ax_a.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_a.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1"])
    ax_a.set_xlabel("时间 (年)", fontsize=10.0, labelpad=4.5, color="#1A1A1A")
    ax_a.set_ylabel("预测存续概率", fontsize=10.0, labelpad=5.5, color="#1A1A1A")

    # Stats block below panel a / b
    stats_y_top = y0 - 0.068
    fig.text(
        0.130,
        stats_y_top,
        "\n".join(stats_lines),
        ha="left",
        va="top",
        fontsize=9.2,
        color="#1A1A1A",
        linespacing=1.42,
    )

    # ── Panel c / d: Calibration scatter (Predicted 5-year vs Observed) ──
    _style_axes(ax_c)
    all_t = np.concatenate([cohort[g][0] for g in ("low", "int", "high")])
    all_e = np.concatenate([cohort[g][1] for g in ("low", "int", "high")])
    all_p = np.concatenate([cohort[g][2] for g in ("low", "int", "high")])

    c_mask = all_e == 0
    e_mask = all_e == 1
    ax_c.scatter(all_t[c_mask], all_p[c_mask], s=14, c=colors["cens"], alpha=0.88, edgecolors="none", zorder=3)
    ax_c.scatter(all_t[e_mask], all_p[e_mask], s=15, c=colors["event"], alpha=0.92, edgecolors="none", zorder=4)

    ax_c.axhline(0.9, color="#111111", linestyle=(0, (4.2, 3.0)), linewidth=1.15, zorder=5)
    ax_c.axhline(0.5, color="#111111", linestyle=(0, (4.2, 3.0)), linewidth=1.15, zorder=5)

    # Adjacent vertical risk-stratum color bar right next to panel c/d
    bar_x = 0.422 + 0.232 + 0.004
    bar_w = 0.015
    seg_specs = [
        (0.0, 0.5, colors["high"]),
        (0.5, 0.9, colors["int"]),
        (0.9, 1.0, colors["low"]),
    ]
    for s0, s1, col in seg_specs:
        rect = mpatches.Rectangle(
            (bar_x, y0 + row_height * s0),
            bar_w,
            row_height * (s1 - s0),
            transform=fig.transFigure,
            facecolor=col,
            edgecolor="none",
            clip_on=False,
        )
        fig.add_artist(rect)

    ax_c.set_xlim(0.0, 12.6)
    ax_c.set_ylim(0.0, 1.0)
    ax_c.set_xticks(ticks)
    ax_c.set_xticklabels([str(x) for x in ticks])
    ax_c.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_c.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1"])
    ax_c.set_xlabel("观测存续时长 (年)", fontsize=10.0, labelpad=4.5, color="#1A1A1A")
    ax_c.set_ylabel("预测 5 年存续概率", fontsize=10.0, labelpad=5.5, color="#1A1A1A")

    # Legend below panel c / d (positioned cleanly left-aligned, borderless solid dots)
    leg_handles = [
        plt.Line2D(
            [0], [0], marker="o", color="none",
            markerfacecolor=colors["cens"], markeredgecolor="none",
            markersize=5.6, label="右删失",
        ),
        plt.Line2D(
            [0], [0], marker="o", color="none",
            markerfacecolor=colors["event"], markeredgecolor="none",
            markersize=5.6, label="失效事件",
        ),
    ]
    ax_c.legend(
        handles=leg_handles,
        loc="upper left",
        bbox_to_anchor=(0.01, -0.205),
        frameon=False,
        fontsize=9.3,
        handletextpad=0.35,
        labelspacing=0.45,
        borderaxespad=0.0,
    )

    # ── Panel e / f: Observed Kaplan-Meier survival curves + Number-at-risk table ──
    _style_axes(ax_e)
    km_order = [("high", 0.365 if not is_bottom else 0.355), ("int", 0.725 if not is_bottom else 0.705), ("low", 0.960 if not is_bottom else 0.935)]
    label_pos = {
        "low": (11.95, 1.015 if not is_bottom else 0.945, "right", "bottom" if not is_bottom else "center"),
        "int": (11.95 if not is_bottom else 10.25, 0.725 if not is_bottom else 0.700, "right", "center"),
        "high": (11.95 if not is_bottom else 10.35, 0.395 if not is_bottom else 0.350, "right", "center"),
    }
    label_cn = {"low": "低风险", "int": "中风险", "high": "高风险"}

    for grp, _ in km_order:
        ts, es, _ = cohort[grp]
        xs, ys, cx, cy = _kaplan_meier(ts, es)
        ax_e.plot(xs, ys, color=colors[grp], linewidth=1.35, zorder=3)
        if len(cx) > 0:
            ax_e.vlines(cx, cy - 0.016, cy + 0.016, color=colors[grp], linewidth=1.0, zorder=4)
        lx, ly, ha_mode, va_mode = label_pos[grp]
        ax_e.text(lx, ly, label_cn[grp], color=colors[grp], fontsize=9.5, va=va_mode, ha=ha_mode, clip_on=False)

    ax_e.text(0.45, 0.085, p_text, fontsize=9.5, color="#1A1A1A", ha="left", va="center")

    ax_e.set_xlim(0.0, 12.6)
    ax_e.set_ylim(0.0, 1.0)
    ax_e.set_xticks(ticks)
    ax_e.set_xticklabels([str(x) for x in ticks])
    ax_e.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_e.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1"])
    ax_e.set_xlabel("时间 (年)", fontsize=10.0, labelpad=4.5, color="#1A1A1A")
    ax_e.set_ylabel("观测存续率", fontsize=10.0, labelpad=5.5, color="#1A1A1A")

    # Number-at-risk table aligned cleanly to panel e/f x-axis ticks
    table_y0 = y0 - 0.072
    row_dy = 0.025
    row_keys = [("low", "低风险"), ("int", "中风险"), ("high", "高风险")]

    # Compute exact figure x for each tick mark on ax_e
    ax_e_x0 = 0.768
    ax_e_w = 0.212
    x_lim_max = 12.6
    div_x = ax_e_x0 - 0.012

    # Thin vertical divider between risk labels and counts
    fig.add_artist(
        plt.Line2D(
            [div_x, div_x],
            [table_y0 - 2.38 * row_dy, table_y0 + 0.42 * row_dy],
            transform=fig.transFigure,
            color="#222222",
            linewidth=0.75,
        )
    )

    for r_idx, (grp, cn_label) in enumerate(row_keys):
        ry = table_y0 - r_idx * row_dy
        col = colors[grp]
        fig.text(div_x - 0.008, ry, cn_label, color=col, fontsize=8.9, ha="right", va="center")
        counts = _at_risk_counts(cohort[grp][0], ticks)
        for tk, cnt in zip(ticks, counts):
            tx = ax_e_x0 + (tk / x_lim_max) * ax_e_w
            fig.text(tx, ry, str(cnt), color=col, fontsize=8.8, ha="center", va="center")


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    cohort_a = _generate_cohort_a(seed=2561)
    cohort_b = _generate_cohort_b(seed=2562)

    # Exact aspect ratio 1.755 matching 2166x1234 reference
    fig = plt.figure(figsize=(14.0, 7.98), facecolor="#FFFFFF")

    _draw_row(
        fig=fig,
        cohort=cohort_a,
        colors=colors,
        row_top=0.922,
        row_height=0.282,
        letters=("a", "c", "e"),
        row_title="基准组中等裕度工况\n（模式 M0 与完整重构，n = 206）",
        stats_lines=[
            "一致性指数: 0.80 ± 0.07",
            "AUROC: 0.85 ± 0.04",
            "综合布里尔分: 0.08 ± 0.01",
        ],
        p_text=r"$P = 4.65 \times 10^{-10}$",
        seed=901,
        is_bottom=False,
    )

    _draw_row(
        fig=fig,
        cohort=cohort_b,
        colors=colors,
        row_top=0.436,
        row_height=0.280,
        letters=("b", "d", "f"),
        row_title="严苛组低裕度工况\n（模式 M+ 或部分重构，n = 99）",
        stats_lines=[
            "一致性指数: 0.73 ± 0.09",
            "AUROC: 0.81 ± 0.06",
            "综合布里尔分: 0.19 ± 0.01",
        ],
        p_text=r"$P = 5.04 \times 10^{-4}$",
        seed=902,
        is_bottom=True,
    )

    # Explicit canvas anchor points so tight bbox keeps the exact 1.755 aspect ratio
    fig.add_artist(
        plt.Line2D([0.004, 0.996], [0.004, 0.004], transform=fig.transFigure, color="none")
    )
    fig.add_artist(
        plt.Line2D([0.004, 0.996], [0.996, 0.996], transform=fig.transFigure, color="none")
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
