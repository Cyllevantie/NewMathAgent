# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np
from scipy.stats import gaussian_kde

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


def _log_transform(y):
    return np.log10(np.maximum(y, 0.0) + 1.0)


def _synthesize_group_samples(n, q25, med, q75, target_mean, vmax, seed, shoulder=None):
    """Build deterministic integer-like counts matching exact quartiles, mean, and max."""
    rng = np.random.default_rng(seed)
    n_q = max(int(round(n / 4.0)), 8)

    # Lower quarter: [0, q25]
    if q25 == 0:
        seg1 = np.zeros(n_q, dtype=float)
    else:
        u1 = rng.beta(1.5, 1.3, size=n_q)
        seg1 = np.round(u1 * q25)
        seg1[0] = 0.0
        seg1[-1] = float(q25)

    # Second quarter: [q25, med]
    u2 = rng.beta(1.2, 1.2, size=n_q)
    seg2 = np.round(q25 + u2 * max(med - q25, 0.0))
    seg2[0] = float(q25)
    seg2[-1] = float(med)

    # Third quarter: [med, q75]
    u3 = rng.beta(1.15, 1.4, size=n_q)
    seg3 = np.round(med + u3 * max(q75 - med, 0.0))
    seg3[0] = float(med)
    seg3[-1] = float(q75)

    # Upper quarter: [q75, vmax] (right-skewed in log space)
    lo_t = _log_transform(q75)
    hi_t = _log_transform(vmax)
    u4 = rng.beta(1.25, 2.75, size=n_q)
    t4 = lo_t + u4 * (hi_t - lo_t)
    if shoulder is not None:
        s_val, s_frac = shoulder
        m = max(1, int(round(n_q * s_frac)))
        s_t = _log_transform(s_val)
        t4[:m] = np.clip(s_t + rng.normal(0.0, 0.14, size=m), lo_t, hi_t)
    seg4 = np.power(10.0, t4) - 1.0
    seg4 = np.clip(seg4, float(q75), float(vmax))
    seg4[0] = float(q75)
    seg4[-1] = float(vmax)

    # Calibrate interior of upper quarter to hit target_mean closely
    data = np.concatenate([seg1, seg2, seg3, seg4])
    fixed_sum = seg1.sum() + seg2.sum() + seg3.sum() + seg4[0] + seg4[-1]
    desired_interior_sum = target_mean * len(data) - fixed_sum
    interior = seg4[1:-1]
    if len(interior) > 2 and desired_interior_sum > 0:
        cur_base = float(q75) * len(interior)
        cur_excess = np.maximum(interior - q75, 1e-6).sum()
        ratio = max(desired_interior_sum - cur_base, 1.0) / cur_excess
        # Exponentiate weights gently in log-space if ratio != 1 to stay inside [q75, vmax]
        span = np.maximum(vmax - q75, 1.0)
        norm = np.clip((interior - q75) / span, 1e-4, 1.0 - 1e-4)
        lo_p, hi_p = 0.05, 18.0
        for _ in range(32):
            mid_p = 0.5 * (lo_p + hi_p)
            cand = q75 + span * np.power(norm, mid_p)
            if cand.sum() > desired_interior_sum:
                lo_p = mid_p
            else:
                hi_p = mid_p
        seg4[1:-1] = q75 + span * np.power(norm, 0.5 * (lo_p + hi_p))

    return np.concatenate([seg1, seg2, seg3, seg4])


def _kde_profile(samples, vmax, bw_adjust=0.38, n_grid=260):
    t_samples = _log_transform(samples)
    t_min = 0.0
    t_max = _log_transform(vmax)
    kde = gaussian_kde(t_samples)
    kde.set_bandwidth(bw_method=kde.factor * bw_adjust)
    t_grid = np.linspace(t_min, t_max, n_grid)
    density = kde(t_grid)
    density = density / np.max(density) if np.max(density) > 0 else density
    return t_grid, density


def _build_panel_specs():
    # (interval_label, n_total, high_dict, low_dict)
    pre_specs = [
        (
            "[3,4)",
            43,
            dict(mean=7.88, q25=1, med=2, q75=4, vmax=215, seed=101, bw=0.92, shoulder=(20, 0.18),
                 tx=-0.055, ty=0.11, ha="right"),
            dict(mean=6.33, q25=0, med=2, q75=5, vmax=155, seed=102, bw=1.08, shoulder=(18, 0.16),
                 tx=0.055, ty=0.09, ha="left"),
        ),
        (
            "[4,5)",
            152,
            dict(mean=10.78, q25=1, med=3, q75=8, vmax=150, seed=103, bw=0.88, shoulder=(32, 0.18),
                 tx=-0.055, ty=0.10, ha="right"),
            dict(mean=6.64, q25=1, med=3, q75=6.6, vmax=140, seed=104, bw=0.90, shoulder=(24, 0.18),
                 tx=0.055, ty=0.08, ha="left"),
        ),
        (
            "[5,6)",
            169,
            dict(mean=25.84, q25=2, med=5, q75=15, vmax=1000, seed=105, bw=0.82, shoulder=(35, 0.22),
                 tx=-0.06, ty=0.09, ha="right"),
            dict(mean=11.44, q25=2, med=5, q75=11, vmax=205, seed=106, bw=0.86, shoulder=(32, 0.22),
                 tx=0.075, ty=0.06, ha="left"),
        ),
        (
            "[6,7]",
            65,
            dict(mean=20.77, q25=4, med=6, q75=16.5, vmax=250, seed=107, bw=0.88, shoulder=(28, 0.20),
                 tx=-0.065, ty=0.10, ha="right"),
            dict(mean=9.49, q25=2, med=6, q75=11.5, vmax=58, seed=108, bw=0.94, shoulder=(28, 0.28),
                 tx=0.065, ty=0.09, ha="left"),
        ),
    ]

    post_specs = [
        (
            "[3,4)",
            38,
            dict(mean=7.68, q25=0, med=2, q75=3, vmax=215, seed=201, bw=1.10, shoulder=(18, 0.14),
                 tx=-0.055, ty=0.11, ha="right"),
            dict(mean=6.61, q25=0, med=1, q75=3, vmax=155, seed=202, bw=1.12, shoulder=(16, 0.16),
                 tx=0.06, ty=0.09, ha="left"),
        ),
        (
            "[4,5)",
            101,
            dict(mean=12.47, q25=1, med=3, q75=8.2, vmax=152, seed=203, bw=0.90, shoulder=(32, 0.18),
                 tx=-0.06, ty=0.10, ha="right"),
            dict(mean=5.68, q25=1, med=2, q75=5.2, vmax=140, seed=204, bw=0.92, shoulder=(22, 0.16),
                 tx=0.06, ty=0.09, ha="left"),
        ),
        (
            "[5,6)",
            150,
            dict(mean=16.79, q25=2, med=5, q75=13.5, vmax=380, seed=205, bw=0.86, shoulder=(30, 0.20),
                 tx=-0.065, ty=0.09, ha="right"),
            dict(mean=12.13, q25=2, med=5, q75=11.0, vmax=142, seed=206, bw=0.86, shoulder=(28, 0.20),
                 tx=0.075, ty=0.06, ha="left"),
        ),
        (
            "[6,7]",
            127,
            dict(mean=21.25, q25=3, med=7, q75=18, vmax=340, seed=207, bw=0.84, shoulder=(35, 0.22),
                 tx=-0.07, ty=0.09, ha="right"),
            dict(mean=11.11, q25=2.5, med=5, q75=12.5, vmax=98, seed=208, bw=0.88, shoulder=(30, 0.25),
                 tx=0.08, ty=0.07, ha="left"),
        ),
    ]
    return pre_specs, post_specs


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    _use_custom = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if _use_custom:
        _pal = get_palette("auto")
        color_high = _pal[0]
        color_low = _pal[1] if len(_pal) > 1 else _pal[0]
    else:
        color_high = "#FD3737"
        color_low = "#6B8AE6"

    pre_specs, post_specs = _build_panel_specs()

    # Exact target aspect ratio matching reference image 1533x621 (AR=2.469)
    fig, axes = plt.subplots(
        1, 2, figsize=(10.2, 4.13), sharey=True,
        gridspec_kw={"wspace": 0.038, "left": 0.074, "right": 0.988, "bottom": 0.176, "top": 0.854},
    )
    fig.patch.set_facecolor("#FFFFFF")

    y_ticks_raw = np.array([0, 1, 3, 10, 30, 100, 300, 1000], dtype=float)
    y_ticks_pos = _log_transform(y_ticks_raw)
    y_tick_labels = ["0", "1", "3", "10", "30", "100", "300", "1,000"]

    pair_offset = 0.198
    half_width = 0.160

    panel_titles = ["申诉前评分", "申诉后评分"]
    all_specs = [pre_specs, post_specs]

    for ax, title, specs in zip(axes, panel_titles, all_specs):
        ax.set_facecolor("#FFFFFF")
        xticks = np.arange(len(specs), dtype=float)
        xlabels = []

        for i, (label, n_val, spec_h, spec_l) in enumerate(specs):
            xlabels.append(f"{label}\n$n$ = {n_val}")

            for side_sign, spec, color in ((-1.0, spec_h, color_high), (1.0, spec_l, color_low)):
                cx = i + side_sign * pair_offset
                samples = _synthesize_group_samples(
                    n=n_val,
                    q25=spec["q25"],
                    med=spec["med"],
                    q75=spec["q75"],
                    target_mean=spec["mean"],
                    vmax=spec["vmax"],
                    seed=spec["seed"],
                    shoulder=spec["shoulder"],
                )
                t_grid, density = _kde_profile(samples, vmax=spec["vmax"], bw_adjust=spec["bw"])
                w = density * half_width
                ax.fill_betweenx(
                    t_grid, cx - w, cx + w,
                    facecolor=color, edgecolor="none", alpha=1.0, zorder=2,
                )

                # IQR bar (solid black line)
                t_q25 = _log_transform(spec["q25"])
                t_q75 = _log_transform(spec["q75"])
                ax.plot(
                    [cx, cx], [t_q25, t_q75],
                    color="#000000", linewidth=2.3, solid_capstyle="butt", zorder=4,
                )

                # Median (white dot with black edge)
                t_med = _log_transform(spec["med"])
                ax.plot(
                    cx, t_med,
                    marker="o", markersize=3.8, markerfacecolor="#FFFFFF",
                    markeredgecolor="#000000", markeredgewidth=1.0, linestyle="none", zorder=5,
                )

                # Mean (colored diamond with black edge)
                t_mean = _log_transform(spec["mean"])
                ax.plot(
                    cx, t_mean,
                    marker="D", markersize=4.6, markerfacecolor=color,
                    markeredgecolor="#000000", markeredgewidth=0.9, linestyle="none", zorder=6,
                )

                # Mean numeric label placed cleanly outside the pair
                ax.text(
                    cx + spec["tx"], t_mean + spec["ty"],
                    f"{spec['mean']:.2f}",
                    fontsize=8.9, color="#111111",
                    ha=spec["ha"], va="center", zorder=7,
                )

        ax.set_title(title, fontsize=12.2, color="#111111", pad=8)
        ax.set_xticks(xticks)
        ax.set_xticklabels(xlabels, fontsize=10.3, color="#111111", linespacing=1.22)
        ax.set_xlabel("评审评分区间", fontsize=11.6, color="#111111", labelpad=7)
        ax.set_xlim(-0.56, 3.56)

        ax.set_yticks(y_ticks_pos)
        ax.set_ylim(-0.045, 3.13)
        ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=0.8, color="#111111")
        ax.tick_params(axis="y", pad=4)
        ax.tick_params(axis="x", pad=4)

        for spine in ("top", "right", "bottom", "left"):
            ax.spines[spine].set_visible(True)
            ax.spines[spine].set_color("#111111")
            ax.spines[spine].set_linewidth(0.8)

    axes[0].set_yticklabels(y_tick_labels, fontsize=10.4, color="#111111")
    axes[0].set_ylabel("单篇引用次数（对数刻度）", fontsize=11.6, color="#111111", labelpad=5)
    axes[1].tick_params(axis="y", labelleft=False)

    legend_handles = [
        Patch(facecolor=color_high, edgecolor="none", label="高分排名"),
        Patch(facecolor=color_low, edgecolor="none", label="低分排名"),
        Line2D([0], [0], color="#000000", linewidth=1.8, linestyle="-", label="四分位距"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#FFFFFF",
               markeredgecolor="#000000", markeredgewidth=1.0, markersize=4.8, label="中位数"),
        Line2D([0], [0], marker="D", color="none", markerfacecolor="#888888",
               markeredgecolor="#000000", markeredgewidth=0.95, markersize=5.4, label="均值"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.515, 0.992),
        ncol=5,
        frameon=False,
        fontsize=10.8,
        handlelength=1.0,
        handleheight=0.95,
        handletextpad=0.45,
        columnspacing=1.55,
    )

    # Invisible full-canvas corner anchors to keep bbox_inches="tight" aspect ratio locked to 10.2x4.13
    fig.text(0.001, 0.001, " ", fontsize=1, alpha=0.0)
    fig.text(0.999, 0.999, " ", fontsize=1, alpha=0.0)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
