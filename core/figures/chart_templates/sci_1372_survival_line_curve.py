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


def _resolve_colors():
    has_custom = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if has_custom:
        pal = get_palette("auto")
        if len(pal) >= 2:
            return pal[0], pal[1]
    # Exact colors probed from reference image d08915.png
    return "#2A72CE", "#F2140A"


def _make_swarm_data(rng, n, target_mean, target_ci, y_min=24.0, y_max=298.0, skew=0.72):
    """Generate smooth continuous right-skewed bounded score distribution (no bimodal gap)."""
    # Continuous mixture of overlapping gamma-like distribution + gentle upper tail
    shape = 2.0 if skew < 0.78 else 2.25
    scale = (target_mean - y_min) / shape * 0.95
    vals = y_min + rng.gamma(shape=shape, scale=scale, size=n)
    # Add smooth uniform upper tail samples to emulate the 200-300 scatter density
    n_upper = max(4, int(round(n * (0.06 if skew < 0.78 else 0.14))))
    vals[:n_upper] = rng.uniform(y_max * 0.52, y_max, size=n_upper)
    # Ensure exact peak dot matches reference silhouette near y_max
    vals[0] = y_max - rng.uniform(1.0, 5.0)
    # Replace extreme values softly inside [y_min, y_max]
    over = vals > y_max
    if np.any(over):
        vals[over] = rng.uniform(y_max * 0.45, y_max * 0.97, size=int(over.sum()))
    vals = np.clip(vals, y_min, y_max)
    # Multiplicative/additive nudge to hit target mean smoothly without clipping spikes
    for _ in range(10):
        diff = target_mean - float(vals.mean())
        if abs(diff) < 0.8:
            break
        mask = (vals > y_min + 6) & (vals < y_max - 6)
        vals[mask] = np.clip(vals[mask] + diff * 0.75, y_min, y_max)
    rng.shuffle(vals)
    mean_val = float(vals.mean())
    ci_half = 1.96 * float(vals.std(ddof=1)) / np.sqrt(n)
    ci_half = 0.45 * ci_half + 0.55 * target_ci
    return vals, mean_val, ci_half


def _beeswarm_offsets(ys, x_spread=0.33, y_bin=11.0):
    """Pure NumPy symmetric beeswarm horizontal jitter matching GraphPad Prism layout."""
    order = np.argsort(ys)
    xs = np.zeros_like(ys, dtype=float)
    placed_x = []
    placed_y = []

    rx = 0.060  # horizontal dot spacing calibrated to panel aspect
    ry = y_bin  # vertical dot spacing in score units

    for idx in order:
        y = ys[idx]
        cand_x = [0.0]
        step = 0.030
        for k in range(1, 14):
            cand_x.append(k * step)
            cand_x.append(-k * step)
        chosen = 0.0
        best_score = float("inf")
        for cx in cand_x:
            if abs(cx) > x_spread:
                continue
            collision = False
            for px, py in zip(placed_x, placed_y):
                if abs(y - py) < ry * 1.45:
                    dist = ((cx - px) / rx) ** 2 + ((y - py) / ry) ** 2
                    if dist < 1.0:
                        collision = True
                        break
            if not collision:
                chosen = cx
                break
            pen = sum(
                max(0.0, 1.0 - (((cx - px) / rx) ** 2 + ((y - py) / ry) ** 2))
                for px, py in zip(placed_x, placed_y)
                if abs(y - py) < ry * 1.45
            ) + 0.05 * abs(cx)
            if pen < best_score:
                best_score = pen
                chosen = cx
        xs[idx] = chosen
        placed_x.append(chosen)
        placed_y.append(y)
    return xs


def _style_prism_axes(ax, show_ylabel=True):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.5)
    ax.spines["bottom"].set_linewidth(1.5)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=4.8,
        width=1.4,
        color="#111111",
        labelsize=12.5,
        pad=5,
    )
    if show_ylabel:
        ax.set_ylabel("指标综合评分", fontsize=14, color="#111111", labelpad=6)


def _draw_swarm_panel(ax, ys_a, mean_a, ci_a, ys_b, mean_b, ci_b,
                      col_a, col_b, title, xlabels, counts, p_text,
                      show_ylabel=True):
    xa = 0.0 + _beeswarm_offsets(ys_a, x_spread=0.33, y_bin=11.0)
    xb = 1.0 + _beeswarm_offsets(ys_b, x_spread=0.33, y_bin=11.0)

    # Scatter dots (slightly bolder size matching reference)
    ax.scatter(xa, ys_a, s=20, c=col_a, edgecolors="none", alpha=0.93, zorder=2, rasterized=False)
    ax.scatter(xb, ys_b, s=20, c=col_b, edgecolors="none", alpha=0.93, zorder=2, rasterized=False)

    # Mean + 95% CI bars (Prism style: wide solid bar for mean, narrower T-caps for CI)
    for x0, m, ci in ((0.0, mean_a, ci_a), (1.0, mean_b, ci_b)):
        ax.plot([x0 - 0.28, x0 + 0.28], [m, m], color="#0D0D0D", lw=2.3, solid_capstyle="butt", zorder=4)
        ax.plot([x0, x0], [m - ci, m + ci], color="#0D0D0D", lw=2.0, zorder=4)
        ax.plot([x0 - 0.145, x0 + 0.145], [m - ci, m - ci], color="#0D0D0D", lw=2.0, solid_capstyle="butt", zorder=4)
        ax.plot([x0 - 0.145, x0 + 0.145], [m + ci, m + ci], color="#0D0D0D", lw=2.0, solid_capstyle="butt", zorder=4)

    # Significance bracket
    by = 328.0
    bh = 14.0
    ax.plot([0.0, 0.0, 1.0, 1.0], [by - bh, by, by, by - bh], color="#111111", lw=1.25, zorder=3)
    ax.text(0.5, by + 11.0, p_text, ha="center", va="bottom", fontsize=11.6, color="#111111")

    # Group counts above x-axis baseline
    ax.text(0.0, -36.0, str(counts[0]), ha="center", va="bottom", fontsize=12.5, color="#111111")
    ax.text(1.0, -36.0, str(counts[1]), ha="center", va="bottom", fontsize=12.5, color="#111111")

    # Limits and ticks
    ax.set_xlim(-0.62, 1.62)
    ax.set_ylim(-50, 408)
    ax.set_xticks([0.0, 1.0])
    ax.set_xticklabels(xlabels, fontsize=13.0, color="#111111")
    ax.set_yticks([0, 100, 200, 300, 400])
    ax.set_title(title, fontsize=13.5, color="#111111", pad=11, linespacing=1.18)
    _style_prism_axes(ax, show_ylabel=show_ylabel)


def _draw_km_panel(ax, col_low, col_high):
    # Low group (blue, n=83): starts 100%, gradual decline to ~48.5% at t=57..82
    low_t = np.array([
        0, 2.5, 4.5, 6.2, 8.0, 10.0, 12.2, 14.5, 16.5, 18.8,
        21.0, 23.5, 27.0, 31.0, 34.5, 37.5, 41.5, 45.5, 49.5, 53.5,
        57.5, 82.5
    ], dtype=float)
    low_s = np.array([
        100.0, 96.8, 94.2, 91.2, 88.6, 86.0, 83.4, 80.8, 78.0, 75.0,
        72.6, 70.6, 68.6, 66.0, 63.6, 61.4, 58.8, 56.2, 53.2, 50.6,
        48.5, 48.5
    ], dtype=float)
    # Upward censored ticks matching density of original
    low_cens_t = np.array([
        3.2, 6.5, 7.6, 11.2, 12.8, 13.7, 15.3, 17.4, 20.1, 25.4,
        28.2, 31.8, 35.6, 39.2, 42.8, 46.8, 48.2, 50.4, 52.0, 55.2,
        58.0, 75.6, 76.8, 78.4, 80.0, 81.2, 82.4
    ], dtype=float)

    # High group (red, n=84): sharper early decline to ~26.5% at t=68..82
    high_t = np.array([
        0, 2.0, 3.2, 4.5, 5.8, 7.2, 8.8, 10.5, 11.8, 13.2,
        14.6, 16.0, 17.5, 19.2, 20.8, 22.5, 24.0, 26.2, 29.0, 32.0,
        35.5, 39.5, 44.0, 48.5, 53.0, 68.0, 82.5
    ], dtype=float)
    high_s = np.array([
        100.0, 96.8, 93.2, 89.6, 86.2, 83.0, 80.0, 76.8, 73.2, 69.2,
        65.2, 61.5, 57.8, 54.0, 50.6, 47.0, 43.2, 40.2, 37.8, 35.6,
        33.4, 31.4, 29.6, 28.4, 27.6, 26.5, 26.5
    ], dtype=float)
    high_cens_t = np.array([
        2.6, 3.9, 5.2, 6.5, 7.9, 9.6, 11.0, 12.6, 14.0, 15.4,
        17.0, 18.6, 20.2, 21.8, 23.2, 25.0, 30.8, 33.8, 37.6, 43.0,
        46.6, 48.0, 50.2, 51.8, 54.6, 56.2, 58.0, 76.2, 77.8, 79.4,
        80.6, 82.0
    ], dtype=float)

    def _step_eval(ts, ss, q):
        idx = np.searchsorted(ts, q, side="right") - 1
        idx = np.clip(idx, 0, len(ss) - 1)
        return ss[idx]

    # Plot step curves
    ax.step(low_t, low_s, where="post", color=col_low, lw=2.3, zorder=3)
    ax.step(high_t, high_s, where="post", color=col_high, lw=2.3, zorder=3)

    # Upward censoring ticks
    tick_h = 4.6
    for ct in low_cens_t:
        sy = _step_eval(low_t, low_s, ct)
        ax.plot([ct, ct], [sy, sy + tick_h], color=col_low, lw=1.75, solid_capstyle="butt", zorder=4)
    for ct in high_cens_t:
        sy = _step_eval(high_t, high_s, ct)
        ax.plot([ct, ct], [sy, sy + tick_h], color=col_high, lw=1.75, solid_capstyle="butt", zorder=4)

    # End sample size annotations
    ax.text(85.0, 57.5, "(83)", color=col_low, fontsize=13.0, va="center", ha="left")
    ax.text(85.0, 38.5, "(84)", color=col_high, fontsize=13.0, va="center", ha="left")

    # Custom Prism-style legend with upward tick in the middle of horizontal swatch
    leg_x0, leg_x1 = 27.0, 40.5
    leg_xm = 0.5 * (leg_x0 + leg_x1)
    y_top, y_bot = 92.5, 81.5
    ax.plot([leg_x0, leg_x1], [y_top, y_top], color=col_low, lw=2.3, solid_capstyle="butt", zorder=5)
    ax.plot([leg_xm, leg_xm], [y_top, y_top + 4.8], color=col_low, lw=1.9, solid_capstyle="butt", zorder=5)
    ax.text(leg_x1 + 3.0, y_top + 0.5, "指标低值组", fontsize=12.5, color="#111111", va="center", ha="left")

    ax.plot([leg_x0, leg_x1], [y_bot, y_bot], color=col_high, lw=2.3, solid_capstyle="butt", zorder=5)
    ax.plot([leg_xm, leg_xm], [y_bot, y_bot + 4.8], color=col_high, lw=1.9, solid_capstyle="butt", zorder=5)
    ax.text(leg_x1 + 3.0, y_bot + 0.5, "指标高值组", fontsize=12.5, color="#111111", va="center", ha="left")

    # Bottom-left statistical summary
    ax.text(5.2, 15.0, "$P$ = 0.001", fontsize=12.0, color="#111111", va="bottom", ha="left")
    ax.text(5.2, 4.5, "风险比 = 1.89 (1.27–2.82)", fontsize=11.6, color="#111111", va="bottom", ha="left")

    ax.set_xlim(0, 102)
    ax.set_ylim(-2, 106)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_xlabel("时间 (周期)", fontsize=14, color="#111111", labelpad=6)
    ax.set_ylabel("存续比例 (%)", fontsize=14, color="#111111", labelpad=6)
    ax.set_title("验证队列 1", fontsize=13.5, color="#111111", pad=11)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.5)
    ax.spines["bottom"].set_linewidth(1.5)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=4.8,
        width=1.4,
        color="#111111",
        labelsize=12.5,
        pad=5,
    )


def build_figure(out_png: Path):
    col_low, col_high = _resolve_colors()
    rng = np.random.default_rng(20260401)

    # Exact reference aspect ratio: 2678 x 939 (AR = 2.852)
    fig = plt.figure(figsize=(13.39, 4.695), facecolor="#FFFFFF")

    # Panel geometry matching probed normalized spine coordinates of d08915.png
    y_bot = 0.295
    h_ax = 0.505
    w_sw = 0.114

    ax_c = fig.add_axes([0.091, y_bot, w_sw, h_ax])
    ax_d1 = fig.add_axes([0.280, y_bot, w_sw, h_ax])
    ax_d2 = fig.add_axes([0.436, y_bot, w_sw, h_ax])
    ax_d3 = fig.add_axes([0.589, y_bot, w_sw, h_ax])
    ax_e = fig.add_axes([0.781, y_bot, 0.176, h_ax])

    # Generate smooth continuous datasets matching reference counts, means, and 95% CIs
    c_a = _make_swarm_data(rng, 96, target_mean=106.0, target_ci=12.5, y_max=278.0, skew=0.70)
    c_b = _make_swarm_data(rng, 71, target_mean=132.0, target_ci=17.5, y_max=298.0, skew=0.84)
    _draw_swarm_panel(
        ax_c, *c_a, *c_b, col_low, col_high,
        title="系统层级",
        xlabels=["I/II级", "III/IV级"],
        counts=(96, 71),
        p_text="$P$ = 0.0186",
        show_ylabel=True,
    )

    d1_a = _make_swarm_data(rng, 51, target_mean=94.0, target_ci=15.0, y_max=242.0, skew=0.68)
    d1_b = _make_swarm_data(rng, 115, target_mean=128.0, target_ci=14.0, y_max=298.0, skew=0.82)
    _draw_swarm_panel(
        ax_d1, *d1_a, *d1_b, col_low, col_high,
        title="响应等级",
        xlabels=["低", "高"],
        counts=(51, 115),
        p_text="$P$ = 0.0031",
        show_ylabel=True,
    )

    d2_a = _make_swarm_data(rng, 47, target_mean=96.0, target_ci=16.5, y_max=255.0, skew=0.68)
    d2_b = _make_swarm_data(rng, 116, target_mean=126.0, target_ci=13.5, y_max=298.0, skew=0.82)
    _draw_swarm_panel(
        ax_d2, *d2_a, *d2_b, col_low, col_high,
        title="扩散范围",
        xlabels=["1/2档", "3/4档"],
        counts=(47, 116),
        p_text="$P$ = 0.0146",
        show_ylabel=False,
    )

    d3_a = _make_swarm_data(rng, 48, target_mean=98.0, target_ci=16.0, y_max=255.0, skew=0.68)
    d3_b = _make_swarm_data(rng, 115, target_mean=125.0, target_ci=13.5, y_max=298.0, skew=0.82)
    _draw_swarm_panel(
        ax_d3, *d3_a, *d3_b, col_low, col_high,
        title="跨节点\n传导",
        xlabels=["否", "是"],
        counts=(48, 115),
        p_text="$P$ = 0.0244",
        show_ylabel=False,
    )

    _draw_km_panel(ax_e, col_low, col_high)

    # Panel letters C, D, E, F
    fig.text(0.024, 0.912, "C", fontsize=20, fontweight="bold", color="#000000", ha="left", va="center")
    fig.text(0.214, 0.912, "D", fontsize=20, fontweight="bold", color="#000000", ha="left", va="center")
    fig.text(0.713, 0.912, "E", fontsize=20, fontweight="bold", color="#000000", ha="left", va="center")
    fig.text(0.024, 0.080, "F", fontsize=20, fontweight="bold", color="#000000", ha="left", va="center")

    # Bottom row F column headers matching the reference crop
    for x_pos, label in (
        (0.165, "高等级"),
        (0.391, "低等级"),
        (0.619, "节点层级 (1–3)"),
        (0.846, "节点层级 (0)"),
    ):
        fig.text(x_pos, 0.080, label, fontsize=14.0, color="#111111", ha="center", va="center")

    # Keep exact figure bounding box so aspect ratio stays 1:1 with reference (2.852)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    build_figure(out_path)
