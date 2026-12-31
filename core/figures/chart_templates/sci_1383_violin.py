import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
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


def _make_sample(rng, n, components, target_mean, target_sd, lo, hi):
    """Draw a realistic mixture sample adjusted to exact target mean & s.d."""
    parts = []
    for weight, loc, scale in components:
        cnt = max(1, int(round(n * weight)))
        parts.append(rng.normal(loc=loc, scale=scale, size=cnt))
    vals = np.concatenate(parts)
    # Keep values smoothly inside realistic measurement bounds before exact calibration
    vals = vals[(vals >= lo) & (vals <= hi)]
    for _ in range(8):
        cur_m = np.mean(vals)
        cur_s = np.std(vals, ddof=1)
        vals = (vals - cur_m) / cur_s * target_sd + target_mean
        vals = np.clip(vals, lo, hi)
    # One final exact affine correction if no boundary hit alters mean/sd appreciably
    cur_m = np.mean(vals)
    cur_s = np.std(vals, ddof=1)
    vals = np.clip((vals - cur_m) / cur_s * target_sd + target_mean, lo, hi)
    return vals


def _resolve_colors(means):
    """Return 6 violin colors and histogram color, honoring theme recolor env vars."""
    default_violin_hex = [
        "#ABC4F0",  # 31.2 (lightest)
        "#8CA8E5",  # 46.2
        "#6E96DB",  # 52.1
        "#4F7FD1",  # 58.6 (deepest)
        "#6690D6",  # 53.3
        "#8CADE5",  # 47.4
    ]
    default_hist_hex = "#DEDEDE"

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_cols = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        m_arr = np.asarray(means, dtype=float)
        norm = (m_arr - m_arr.min()) / max(m_arr.max() - m_arr.min(), 1e-6)
        v_colors = [cmap(0.22 + 0.68 * float(t)) for t in norm]
        h_color = "#D8DADF"
        return v_colors, h_color

    if pal_name or custom_cols:
        pal = list(get_palette("auto"))
        if len(pal) >= 6:
            v_colors = pal[:6]
        else:
            cmap = LinearSegmentedColormap.from_list("nma_dyn", pal)
            m_arr = np.asarray(means, dtype=float)
            norm = (m_arr - m_arr.min()) / max(m_arr.max() - m_arr.min(), 1e-6)
            v_colors = [cmap(0.15 + 0.80 * float(t)) for t in norm]
        h_color = "#D6D8DC"
        return v_colors, h_color

    return default_violin_hex, default_hist_hex


def main():
    rng = np.random.default_rng(20260892)

    labels = ["基准态", "+0.5", "+1.0", "+1.25", "+1.66", "+2.5"]
    specs = [
        # (target_mean, target_sd, lo, hi, mixture [(w, loc, scale), ...])
        (31.2, 10.5, 11.5, 60.5, [(0.62, 27.5, 5.8), (0.28, 39.0, 6.2), (0.10, 19.0, 4.0)]),
        (46.2, 14.1, 19.5, 81.5, [(0.56, 42.5, 7.8), (0.28, 56.5, 9.5), (0.16, 30.5, 6.5)]),
        (52.1, 17.2, 20.5, 94.5, [(0.50, 47.0, 9.5), (0.30, 64.5, 12.0), (0.20, 33.5, 7.5)]),
        (58.6, 16.9, 28.5, 99.6, [(0.48, 56.0, 10.5), (0.30, 72.5, 11.5), (0.22, 41.5, 7.5)]),
        (53.3, 16.2, 21.5, 98.5, [(0.52, 49.0, 9.0), (0.28, 66.5, 12.0), (0.20, 34.5, 7.0)]),
        (47.4, 13.6, 16.5, 82.5, [(0.56, 44.0, 7.8), (0.28, 57.5, 9.5), (0.16, 31.0, 6.5)]),
    ]

    sample_sizes = [320, 360, 380, 400, 370, 340]
    samples = []
    for n, (t_mean, t_sd, lo, hi, comps) in zip(sample_sizes, specs):
        samples.append(_make_sample(rng, n, comps, t_mean, t_sd, lo, hi))

    means = [float(np.mean(s)) for s in samples]
    sds = [float(np.std(s, ddof=1)) for s in samples]
    v_colors, hist_color = _resolve_colors(means)

    # Exact figure size calibrated so tight-saved output matches reference 1171x635 (AR=1.844)
    fig, ax = plt.subplots(figsize=(11.71, 6.72), dpi=100)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.152, right=0.956, top=0.905, bottom=0.175)

    # Visual geometry constants
    bin_width = 1.65
    bins = np.arange(0.0, 100.0 + bin_width, bin_width)
    hist_max_scale = 0.30   # slim balanced left histogram
    violin_gap = 0.024      # subtle white gap between histogram baseline and violin edge
    err_offset = 0.095      # white mean dot & ±1 s.d. bar offset inside violin
    text_offset = 0.056     # text offset right of mean dot

    # Compute KDE curves first so we can calibrate common scale neatly
    y_eval_base = np.linspace(0.0, 100.0, 700)
    kdes = []
    for idx, s in enumerate(samples):
        kde = gaussian_kde(s, bw_method="scott")
        # Evaluate slightly beyond sample range for graceful teardrop tails, clipped to [0, 100]
        lo_tail = max(0.0, float(s.min()) - 6.2)
        hi_tail = min(100.0, float(s.max()) + 5.8)
        if idx in (2, 3, 4):
            hi_tail = 100.0
        mask = (y_eval_base >= lo_tail) & (y_eval_base <= hi_tail)
        y_grid = y_eval_base[mask]
        dens = kde(y_grid)
        # Smoothly taper tails to zero at interior boundaries; keep top=100 clipped for groups 2/3/4
        dens_out = dens.copy()
        if lo_tail > 0.0:
            taper_n = min(38, len(dens_out) // 4)
            if taper_n > 1:
                dens_out[:taper_n] *= np.linspace(0.0, 1.0, taper_n) ** 1.75
        if hi_tail < 100.0:
            taper_n = min(34, len(dens_out) // 4)
            if taper_n > 1:
                dens_out[-taper_n:] *= np.linspace(1.0, 0.0, taper_n) ** 1.75
        kdes.append((y_grid, dens_out))

    # Normalize so the widest violin (G0) reaches ~0.52 x-units
    max_peak = max(float(d.max()) for _, d in kdes)
    kde_scale = 0.52 / max_peak if max_peak > 0 else 12.4

    # Normalize histograms by a shared max count for visual consistency across groups
    hist_list = []
    global_max_cnt = 0
    for s in samples:
        counts, edges = np.histogram(s, bins=bins)
        hist_list.append((counts, edges))
        global_max_cnt = max(global_max_cnt, int(counts.max()))

    for idx, (s, (counts, edges), (y_grid, dens)) in enumerate(zip(samples, hist_list, kdes)):
        x0 = float(idx)
        mu = specs[idx][0]
        sd = specs[idx][1]
        v_col = v_colors[idx]

        # 1) Left-side horizontal histogram bars (right-aligned at x0)
        nz = counts > 0
        bar_heights = np.diff(edges)[nz]
        bar_bottoms = edges[:-1][nz]
        bar_widths = (counts[nz] / float(global_max_cnt)) * hist_max_scale
        ax.barh(
            y=bar_bottoms,
            width=bar_widths,
            height=bar_heights,
            left=x0 - bar_widths,
            align="edge",
            color=hist_color,
            edgecolor=hist_color,
            linewidth=0.3,
            zorder=2,
        )

        # 2) Right-side half-violin KDE polygon (flat left edge at x0 + violin_gap)
        x_left = x0 + violin_gap
        widths = dens * kde_scale
        ax.fill_betweenx(
            y_grid,
            x_left,
            x_left + widths,
            color=v_col,
            linewidth=0.0,
            zorder=3,
        )

        # 3) White ±1 s.d. vertical bar & white mean dot inside violin
        x_err = x0 + err_offset
        ax.plot(
            [x_err, x_err],
            [max(0.0, mu - sd), min(100.0, mu + sd)],
            color="#FFFFFF",
            linewidth=1.7,
            solid_capstyle="round",
            zorder=5,
        )
        ax.scatter(
            [x_err],
            [mu],
            s=95,
            color="#FFFFFF",
            edgecolors="none",
            zorder=6,
        )

        # 4) White numeric mean annotation with crisp delicate outline (matches Nature Materials style)
        txt = ax.text(
            x_err + text_offset,
            mu,
            f"{mu:.1f}",
            color="#FFFFFF",
            fontsize=13.5,
            fontweight="medium",
            va="center",
            ha="left",
            zorder=7,
        )
        txt.set_path_effects([pe.withStroke(linewidth=1.05, foreground="#3B4657")])

    # Axes limits, ticks, and styling
    ax.set_xlim(-0.50, 5.50)
    ax.set_ylim(0.0, 100.0)
    ax.set_xticks(np.arange(len(labels)))
    ax.set_xticklabels(labels, fontsize=14.5, color="#111111")
    ax.set_yticks([20, 40, 60, 80, 100])
    ax.set_yticklabels(["20", "40", "60", "80", "100"], fontsize=14.5, color="#111111")

    ax.tick_params(axis="x", which="major", direction="in", length=6.5, width=1.0, pad=8, top=False, bottom=True)
    ax.tick_params(axis="y", which="major", direction="in", length=6.5, width=1.0, pad=8, left=True, right=False)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#1A1A1A")
        spine.set_linewidth(1.0)

    # Desensitized Chinese axis labels
    ax.set_xlabel("调控剂添加量 (nl)", fontsize=17.5, color="#111111", labelpad=11)
    ax.set_ylabel("单单元输出效率 (%)", fontsize=17.5, color="#111111", labelpad=10)

    # Panel identifier (ii) at top-left outside plot frame, level with y=100 tick
    fig.text(0.052, 0.892, "(ii)", fontsize=16.5, color="#111111", va="center", ha="left")

    # Top-left frameless legend matching original layout
    legend_handles = [
        Line2D(
            [0],
            [0],
            marker="s",
            color="none",
            markerfacecolor=hist_color,
            markeredgecolor=hist_color,
            markersize=6.8,
            label="单样本观测分布",
        ),
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor="#111111",
            markeredgecolor="none",
            markersize=7.2,
            label="均值",
        ),
        Line2D(
            [0],
            [0],
            marker="|",
            color="none",
            markerfacecolor="#111111",
            markeredgecolor="#111111",
            markeredgewidth=2.0,
            markersize=10.5,
            label="均值 ± 1 标准差",
        ),
    ]
    ax.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.010, 0.985),
        frameon=False,
        fontsize=14.0,
        handletextpad=0.35,
        labelspacing=0.38,
        borderpad=0.25,
        handlelength=1.1,
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.16, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
