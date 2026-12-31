"""Standalone 1:1 pure-code replication of d09173 (4-panel large-sample scatter regression).

Chinese-localized and domain-desensitized. Zero external data dependencies.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC",
    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return (same_color, opp_color, diag_color) respecting theme env overrides."""
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = get_palette("auto")
        c_same = pal[0]
        c_opp = pal[1] if len(pal) > 1 else "#333333"
        c_diag = pal[2] if len(pal) > 2 else pal[0]
        return c_same, c_opp, c_diag
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(0.25), cmap(0.82), cmap(0.55)
    return "#F0ABA9", "#777676", "#C92A2A"


def _gen_kora_sub1(rng):
    """Panel 1: 验证集 A（子域 1）— tight symmetric wedge along y ≈ x, 99.97% same."""
    gap = 5.6
    # Dense core in Q1 and Q3
    def _half(n, sign, extra_tail_y=1.0):
        # Mixture of core and extended tail along diagonal
        n_core = int(n * 0.78)
        n_mid = int(n * 0.19)
        n_tail = n - n_core - n_mid

        r_c = rng.gamma(shape=2.1, scale=13.5, size=n_core) + gap
        s_c = np.exp(rng.normal(0.02, 0.25, size=n_core))
        s_c = np.clip(s_c, 0.50, 2.05)
        x_c = r_c * (1.0 / np.sqrt(s_c))
        y_c = r_c * np.sqrt(s_c)

        r_m = rng.gamma(shape=3.0, scale=17.5, size=n_mid) + 12.0
        s_m = np.exp(rng.normal(0.02, 0.26, size=n_mid))
        s_m = np.clip(s_m, 0.45, 2.15)
        x_m = r_m * (1.0 / np.sqrt(s_m))
        y_m = r_m * np.sqrt(s_m)

        # Sparse high-magnitude outliers
        r_t = rng.uniform(62.0, 162.0, size=n_tail)
        s_t = np.exp(rng.normal(0.05, 0.24, size=n_tail))
        x_t = r_t * (1.0 / np.sqrt(s_t))
        y_t = r_t * np.sqrt(s_t) * extra_tail_y

        x = np.concatenate([x_c, x_m, x_t])
        y = np.concatenate([y_c, y_m, y_t])
        # Apply significance gap and hard bounds
        mask = (x > gap) & (y > gap) & (x < 190.0) & (y < 205.0)
        return sign * x[mask], sign * y[mask]

    xp, yp = _half(4500, 1.0, extra_tail_y=1.0)
    xn, yn = _half(4500, -1.0, extra_tail_y=1.03)
    xs = np.concatenate([xp, xn])
    ys = np.concatenate([yp, yn])

    # Keep small crisp opposite-direction dots in Q2 and Q4
    xo_q2 = np.array([-19.5, -15.2, -12.8, -11.4, -9.8, -8.5, -14.1, -22.3, -16.8, -10.5])
    yo_q2 = np.array([14.2, 18.6, 11.4, 9.2, 15.8, 12.1, 16.5, 10.2, 13.7, 7.6])
    xo_q4 = np.array([10.5, 14.8, 17.6, 12.2])
    yo_q4 = np.array([-11.2, -13.5, -10.4, -9.1])
    xo = np.concatenate([xo_q2, xo_q4])
    yo = np.concatenate([yo_q2, yo_q4])
    return xs, ys, xo, yo


def _gen_kora_sub2(rng):
    """Panel 2: 验证集 A（子域 2）— steeper slope in Q1/Q3, 99.94% same."""
    gap = 5.4

    def _half(n, sign):
        n_core = int(n * 0.72)
        n_mid = int(n * 0.24)
        n_tail = n - n_core - n_mid

        r_c = rng.gamma(shape=2.0, scale=14.5, size=n_core) + gap
        # Steeper than y=x (median slope ~1.35)
        slope_c = np.exp(rng.normal(0.32, 0.36, size=n_core))
        slope_c = np.clip(slope_c, 0.45, 3.8)
        x_c = r_c * (1.0 / (slope_c ** 0.42))
        y_c = x_c * slope_c

        r_m = rng.gamma(shape=3.2, scale=21.0, size=n_mid) + 18.0
        slope_m = np.exp(rng.normal(0.42, 0.38, size=n_mid))
        slope_m = np.clip(slope_m, 0.48, 3.4)
        x_m = r_m * (1.0 / (slope_m ** 0.44))
        y_m = x_m * slope_m

        # Sparse high-y streaks extending up to ±200
        x_t = rng.uniform(45.0, 125.0, size=n_tail)
        y_t = x_t * rng.uniform(1.05, 2.35, size=n_tail) + rng.normal(0.0, 12.0, size=n_tail)

        x = np.concatenate([x_c, x_m, x_t])
        y = np.concatenate([y_c, y_m, y_t])
        mask = (x > gap) & (y > gap) & (x < 155.0) & (y < 206.0)
        return sign * x[mask], sign * y[mask]

    xp, yp = _half(5200, 1.0)
    xn, yn = _half(5200, -1.0)
    xs = np.concatenate([xp, xn])
    ys = np.concatenate([yp, yn])

    # Small compact clusters in Q2 and Q4
    xo_q2 = rng.normal(-12.5, 4.2, size=15)
    yo_q2 = rng.uniform(8.5, 23.0, size=15)
    xo_q2 = np.clip(xo_q2, -23.0, -6.5)
    # Two slight upper outliers matching reference
    xo_q2 = np.append(xo_q2, [-16.2, -14.8])
    yo_q2 = np.append(yo_q2, [34.5, 29.8])

    xo_q4 = rng.uniform(7.0, 23.0, size=9)
    yo_q4 = rng.uniform(-16.0, -11.0, size=9)
    xo = np.concatenate([xo_q2, xo_q4])
    yo = np.concatenate([yo_q2, yo_q4])
    return xs, ys, xo, yo


def _gen_aries(rng):
    """Panel 3: 验证集 B — wide x [-200, 200], compact y [-50, 50], 98.8% same."""
    gx, gy = 5.5, 7.6

    def _half(n, sign, long_tail=False):
        n_core = int(n * 0.72)
        n_mid = int(n * 0.24)
        n_tail = n - n_core - n_mid

        x_c = rng.gamma(shape=2.2, scale=14.0, size=n_core) + gx
        y_c = 7.6 + 0.56 * (x_c - gx) + rng.normal(0.0, 4.6, size=n_core)
        y_c = np.minimum(y_c, 36.0 + rng.normal(0.0, 3.2, size=n_core))

        x_m = rng.gamma(shape=3.1, scale=19.0, size=n_mid) + 18.0
        # Saturating curve in y around 36-44
        y_base = 40.0 * (1.0 - np.exp(-x_m / 44.0))
        y_m = y_base + rng.normal(0.0, 5.8, size=n_mid)

        # Far horizontal outliers
        hi_x = 196.0 if long_tail else 178.0
        x_t = rng.uniform(75.0, hi_x, size=n_tail)
        y_t = rng.uniform(22.0, 44.0, size=n_tail) - 0.04 * (x_t - 90.0)
        if long_tail:
            # Mirror the distinctive low-y horizontal dots on the left of Q3
            x_extra = rng.uniform(100.0, 185.0, size=24)
            y_extra = rng.uniform(24.0, 39.0, size=24)
            x_t = np.concatenate([x_t, x_extra])
            y_t = np.concatenate([y_t, y_extra])

        x = np.concatenate([x_c, x_m, x_t])
        y = np.concatenate([y_c, y_m, y_t])
        # Smooth upper envelope matching reference
        upper = 14.0 + 0.65 * x
        mask = (x > gx) & (y > gy) & (x < 200.0) & (y < 47.0) & (y < upper + 12.0)
        return sign * x[mask], sign * y[mask]

    xp, yp = _half(3400, 1.0, long_tail=False)
    xn, yn = _half(3400, -1.0, long_tail=True)
    xs = np.concatenate([xp, xn])
    ys = np.concatenate([yp, yn])

    # Opposite-direction plumes in Q2 and Q4 (1.2% visible!)
    def _opp_plume(n, sign_x, sign_y):
        x = rng.gamma(shape=1.7, scale=12.5, size=n) + 6.5
        y = 7.6 + 0.44 * (x - 6.5) + rng.normal(0.0, 3.6, size=n)
        # Add sparse far diagonal dots
        x_far = rng.uniform(35.0, 74.0, size=14)
        y_far = 0.48 * x_far + rng.normal(2.5, 4.5, size=14)
        x = np.concatenate([x, x_far])
        y = np.concatenate([y, y_far])
        mask = (x > 6.0) & (y > 7.6) & (y < 41.0) & (x < 85.0)
        return sign_x * x[mask], sign_y * y[mask]

    xo2, yo2 = _opp_plume(110, -1.0, 1.0)
    xo4, yo4 = _opp_plume(105, 1.0, -1.0)
    # Two extra far Q4 dots matching reference
    xo4 = np.append(xo4, [90.5, 146.0])
    yo4 = np.append(yo4, [-32.8, -34.2])
    xo = np.concatenate([xo2, xo4])
    yo = np.concatenate([yo2, yo4])
    return xs, ys, xo, yo


def _gen_gtex(rng):
    """Panel 4: 验证集 C — square [-60, 60] axes, ceiling/floor bands, 95.4% same."""
    gap = 3.8

    # Q1: broader cloud with several subtle vertical bands extending up to y ~ 50
    x1_c = rng.gamma(shape=2.1, scale=5.8, size=2400) + gap
    y1_c = rng.gamma(shape=2.2, scale=6.2, size=2400) + gap
    mask1_c = (x1_c < 34.0) & (y1_c < 38.0)
    x1_c, y1_c = x1_c[mask1_c], y1_c[mask1_c]

    # Subtle vertical band ridges in Q1 reaching y=48-51
    band_centers = [6.0, 10.2, 14.8, 19.8, 25.0]
    xb_list, yb_list = [], []
    for bc in band_centers:
        nb = 95
        xb_list.append(rng.normal(bc, 1.8, size=nb))
        yb_list.append(rng.uniform(4.2, rng.uniform(36.0, 50.5), size=nb))
    x1_b = np.concatenate(xb_list)
    y1_b = np.concatenate(yb_list)

    # Sparse right-side tail extending to x ~ 57
    x1_t = rng.uniform(22.0, 56.5, size=180)
    y1_t = rng.uniform(8.0, 50.0, size=180) * (0.45 + 0.55 * np.clip(x1_t / 45.0, 0, 1))
    m1_t = (y1_t > gap) & (y1_t < 51.0)

    x1 = np.concatenate([x1_c, x1_b, x1_t[m1_t]])
    y1 = np.concatenate([y1_c, y1_b, y1_t[m1_t]])
    m1 = (x1 > gap) & (y1 > gap) & (x1 < 58.0) & (y1 < 52.0)
    x1, y1 = x1[m1], y1[m1]

    # Q3: notably narrower horizontally (-24..-4) and taller vertically (-46..-4)
    x3_c = -(rng.gamma(shape=2.0, scale=4.2, size=1800) + gap)
    y3_c = -(rng.gamma(shape=2.1, scale=7.2, size=1800) + gap)
    m3 = (x3_c > -25.0) & (y3_c > -46.0)
    x3_c, y3_c = x3_c[m3], y3_c[m3]

    # Slight vertical streaks in Q3
    x3_b = -np.concatenate([rng.normal(bc, 1.5, size=90) for bc in [6.8, 11.4, 16.0]])
    y3_b = -rng.uniform(4.2, 44.5, size=x3_b.size)
    # Few deep outliers matching reference
    x3_out = np.array([-27.2, -5.2, -16.4, -22.8, -11.5])
    y3_out = np.array([-54.2, -49.5, -44.8, -42.1, -46.2])
    x3 = np.concatenate([x3_c, x3_b, x3_out])
    y3 = np.concatenate([y3_c, y3_b, y3_out])
    m3_all = (x3 < -gap) & (y3 < -gap) & (x3 > -29.0) & (y3 > -56.0)
    x3, y3 = x3[m3_all], y3[m3_all]

    xs = np.concatenate([x1, x3])
    ys = np.concatenate([y1, y3])

    # Opposite-direction blocks in Q2 and Q4 (4.6%!)
    xo2_c = -rng.uniform(4.0, 12.8, size=105)
    yo2_c = rng.uniform(4.0, 12.5, size=105)
    xo2_t = -rng.uniform(4.0, 19.5, size=32)
    yo2_t = rng.uniform(4.0, 21.5, size=32)
    xo2_o = np.array([-27.2, -25.1, -22.8, -7.2, -6.5, -18.2, -20.5, -12.4, -15.8, -19.2])
    yo2_o = np.array([13.8, 13.9, 13.5, 30.8, 25.4, 14.2, 14.0, 23.2, 13.4, 15.1])

    xo4_c = rng.uniform(4.0, 14.2, size=92)
    yo4_c = -rng.uniform(4.0, 9.8, size=92)
    xo4_t = rng.uniform(12.0, 36.8, size=22)
    yo4_t = -(4.8 + 0.36 * (xo4_t - 4.0) + rng.normal(0.0, 2.0, size=22))
    yo4_t = np.clip(yo4_t, -20.5, -4.5)

    xo = np.concatenate([xo2_c, xo2_t, xo2_o, xo4_c, xo4_t])
    yo = np.concatenate([yo2_c, yo2_t, yo2_o, yo4_c, yo4_t])
    return xs, ys, xo, yo


def _style_panel(ax, title, xs, ys, xo, yo, pct_same, pct_opp,
                 xlim, ylim, xticks, yticks, c_same, c_opp, c_diag,
                 pt_size=6.5, opp_size=9.5, diag_lw=1.75):
    # Same-direction scatter (underneath reference lines)
    ax.scatter(
        xs, ys, s=pt_size, c=c_same, alpha=0.76,
        edgecolors="none", zorder=2, rasterized=False,
    )
    # Opposite-direction scatter (on top of pink cloud so small counts stay crisp)
    ax.scatter(
        xo, yo, s=opp_size, c=c_opp, alpha=0.88,
        edgecolors="none", zorder=3.5, rasterized=False,
    )

    # Diagonal dashed reference line y = x drawn OVER scatter clouds like Nature original
    lo = max(xlim[0], ylim[0]) - 2.0
    hi = min(xlim[1], ylim[1]) + 2.0
    ax.plot(
        [lo, hi], [lo, hi],
        linestyle=(0, (6.5, 3.8)),
        color=c_diag,
        linewidth=diag_lw,
        zorder=4.5,
        solid_capstyle="butt",
    )

    # Thick solid black zero axes on top
    ax.axhline(0, color="#000000", linewidth=2.0, zorder=5)
    ax.axvline(0, color="#000000", linewidth=2.0, zorder=5)

    # Legend handles matching large solid circles in reference
    h_same = plt.Line2D(
        [], [], marker="o", linestyle="None",
        markersize=7.6, markerfacecolor=c_same, markeredgecolor="none",
        label=f"同向一致 {pct_same}",
    )
    h_opp = plt.Line2D(
        [], [], marker="o", linestyle="None",
        markersize=7.6, markerfacecolor=c_opp, markeredgecolor="none",
        label=f"反向偏离 {pct_opp}",
    )
    ax.legend(
        handles=[h_same, h_opp],
        loc="upper left",
        bbox_to_anchor=(0.005, 0.992),
        frameon=False,
        fontsize=10.3,
        handletextpad=0.32,
        borderpad=0.25,
        labelspacing=0.40,
        handlelength=1.1,
    )

    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    ax.set_xticks(xticks)
    ax.set_yticks(yticks)
    ax.tick_params(axis="both", which="major", direction="out", length=5.2, width=0.85,
                   labelsize=10.8, pad=4.5, top=False, right=False)

    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_visible(True)
        ax.spines[sp].set_color("#1A1A1A")
        ax.spines[sp].set_linewidth(0.85)

    ax.set_title(title, loc="left", fontsize=13.2, fontweight="normal", color="#111111", pad=6.5)
    ax.set_xlabel("基准集中的 $t$ 值", fontsize=12.4, color="#111111", labelpad=4.5)
    ax.set_ylabel("对应验证集中的 $t$ 值", fontsize=12.4, color="#111111", labelpad=4.5)


def build_figure():
    rng = np.random.default_rng(20250917)
    c_same, c_opp, c_diag = _resolve_colors()

    # Exact aspect ratio target: 1526 x 1238 (AR = 1.233)
    fig, axes = plt.subplots(2, 2, figsize=(10.2, 8.27), facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.075, right=0.985, bottom=0.068, top=0.955,
                        wspace=0.275, hspace=0.295)

    panels = [
        (
            axes[0, 0],
            "验证集 A（子域 1）",
            _gen_kora_sub1(rng),
            "99.97%", "0.03%",
            (-226, 218), (-226, 222),
            [-200, -100, 0, 100, 200],
            [-200, -100, 0, 100, 200],
            6.5, 11.0,
        ),
        (
            axes[0, 1],
            "验证集 A（子域 2）",
            _gen_kora_sub2(rng),
            "99.94%", "0.06%",
            (-216, 218), (-216, 222),
            [-200, -100, 0, 100, 200],
            [-200, -100, 0, 100, 200],
            6.5, 11.0,
        ),
        (
            axes[1, 0],
            "验证集 B",
            _gen_aries(rng),
            "98.8%", "1.2%",
            (-222, 214), (-54, 54),
            [-200, -100, 0, 100, 200],
            [-50, -25, 0, 25, 50],
            6.2, 9.8,
        ),
        (
            axes[1, 1],
            "验证集 C",
            _gen_gtex(rng),
            "95.4%", "4.6%",
            (-60, 62), (-60, 64),
            [-60, -30, 0, 30, 60],
            [-60, -30, 0, 30, 60],
            6.2, 9.5,
        ),
    ]

    for ax, title, (xs, ys, xo, yo), p_same, p_opp, xlim, ylim, xticks, yticks, ps, os_ in panels:
        _style_panel(
            ax, title, xs, ys, xo, yo, p_same, p_opp,
            xlim, ylim, xticks, yticks, c_same, c_opp, c_diag,
            pt_size=ps, opp_size=os_,
        )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
