"""Replication of d08960 (Nature Energy): Strategy Violin-Box & Annual Grouped Boxplots."""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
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
plt.rcParams["hatch.linewidth"] = 0.58


def _make_ramp(base_hex: str, n: int = 5, light: float = 0.72, dark: float = 0.12) -> list[str]:
    """Generate a light-to-dark sequential hex ramp from a base color."""
    rgb = np.array(mcolors.to_rgb(base_hex))
    white = np.ones(3)
    black = np.zeros(3)
    colors = []
    for t in np.linspace(0.0, 1.0, n):
        if t < 0.65:
            w = light * (1.0 - t / 0.65)
            c = rgb * (1.0 - w) + white * w
        else:
            d = dark * ((t - 0.65) / 0.35)
            c = rgb * (1.0 - d) + black * d
        colors.append(mcolors.to_hex(np.clip(c, 0.0, 1.0)))
    return colors


def _resolve_colors() -> tuple[list[str], list[str], list[str], str, str]:
    """Return strategy colors, panel-c ramp, panel-d ramp, mean dot color, limit line color."""
    strat_default = ["#F6B17A", "#FE7C8F", "#FFCE33", "#49D8A3", "#B097FC"]
    c_default = ["#FDD4A8", "#FBB579", "#FE9951", "#F1782B", "#DC5C1B"]
    d_default = ["#A4CDE8", "#7DB6DB", "#559DCD", "#397FBC", "#23639F"]
    dot_default = "#8B0001"
    limit_default = "#EF7D88"

    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        strat = [mcolors.to_hex(cmap(v)) for v in np.linspace(0.12, 0.88, 5)]
        c_ramp = [mcolors.to_hex(cmap(v)) for v in np.linspace(0.15, 0.82, 5)]
        d_ramp = [mcolors.to_hex(cmap(v)) for v in np.linspace(0.85, 0.22, 5)]
        return strat, c_ramp, d_ramp, dot_default, strat[1]

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) < 5:
            pal = (list(pal) * 3)[:5]
        else:
            pal = list(pal)[:5]
        c_ramp = _make_ramp(pal[0], n=5, light=0.68, dark=0.18)
        d_ramp = _make_ramp(pal[1], n=5, light=0.68, dark=0.18)
        return pal, c_ramp, d_ramp, dot_default, pal[2]

    return strat_default, c_default, d_default, dot_default, limit_default


def _draw_custom_box(
    ax: plt.Axes,
    x: float,
    stats: tuple[float, float, float, float, float, float],
    width: float,
    facecolor: str,
    dot_color: str,
    hatch: str | None = None,
    edge_color: str = "#636363",
    hatch_color: str = "#555555",
    lw: float = 0.85,
    dot_size: float = 4.6,
    zorder: int = 3,
) -> None:
    """Draw a publication-style box from exact summary stats (q1, med, q3, wlo, whi, mean)."""
    q1, med, q3, wlo, whi, mean = stats
    hw = width * 0.5

    # Whiskers
    ax.plot([x, x], [wlo, q1], color=edge_color, lw=lw, zorder=zorder - 1)
    ax.plot([x, x], [q3, whi], color=edge_color, lw=lw, zorder=zorder - 1)
    # Caps
    cw = hw * 0.62
    ax.plot([x - cw, x + cw], [wlo, wlo], color=edge_color, lw=lw, zorder=zorder - 1)
    ax.plot([x - cw, x + cw], [whi, whi], color=edge_color, lw=lw, zorder=zorder - 1)

    # Box fill + optional hatch
    rect_h = max(q3 - q1, 1e-4)
    if hatch:
        fill_rect = mpatches.Rectangle(
            (x - hw, q1),
            width,
            rect_h,
            facecolor=facecolor,
            edgecolor="none",
            zorder=zorder,
        )
        ax.add_patch(fill_rect)
        hatch_rect = mpatches.Rectangle(
            (x - hw, q1),
            width,
            rect_h,
            facecolor="none",
            edgecolor=hatch_color,
            hatch=hatch,
            linewidth=0.0,
            zorder=zorder + 0.1,
        )
        ax.add_patch(hatch_rect)
        border_rect = mpatches.Rectangle(
            (x - hw, q1),
            width,
            rect_h,
            facecolor="none",
            edgecolor=edge_color,
            linewidth=lw,
            zorder=zorder + 0.2,
        )
        ax.add_patch(border_rect)
    else:
        rect = mpatches.Rectangle(
            (x - hw, q1),
            width,
            rect_h,
            facecolor=facecolor,
            edgecolor=edge_color,
            linewidth=lw,
            zorder=zorder,
        )
        ax.add_patch(rect)

    # Median line
    ax.plot([x - hw, x + hw], [med, med], color=edge_color, lw=lw * 1.45, zorder=zorder + 0.3)

    # Mean dot
    ax.plot(
        [x],
        [mean],
        marker="o",
        markersize=dot_size,
        color=dot_color,
        markeredgecolor=dot_color,
        markeredgewidth=0.3,
        linestyle="none",
        zorder=zorder + 0.6,
    )


def _draw_half_violin(
    ax: plt.Axes,
    x_base: float,
    samples: np.ndarray,
    max_width: float,
    color: str,
    y_clip: tuple[float, float],
    bw_method: float | str = 0.28,
    alpha: float = 0.94,
    zorder: int = 2,
) -> None:
    """Draw a right-facing half KDE violin anchored at x_base."""
    kde = gaussian_kde(samples, bw_method=bw_method)
    ys = np.linspace(y_clip[0], y_clip[1], 320)
    dens = kde(ys)
    # Trim very tiny numerical tails cleanly
    thresh = dens.max() * 0.008
    valid = dens >= thresh
    if np.any(valid):
        i0 = max(0, int(np.argmax(valid)) - 1)
        i1 = min(len(ys) - 1, len(ys) - 1 - int(np.argmax(valid[::-1])) + 1)
        ys = ys[i0 : i1 + 1]
        dens = dens[i0 : i1 + 1]
    dens_scaled = dens / max(dens.max(), 1e-9) * max_width
    ax.fill_betweenx(
        ys,
        x_base,
        x_base + dens_scaled,
        facecolor=color,
        edgecolor="none",
        alpha=alpha,
        zorder=zorder,
    )


def _style_axes(ax: plt.Axes) -> None:
    """Apply clean Nature-style left/bottom axes styling."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#2B2B2B")
    ax.spines["bottom"].set_color("#2B2B2B")
    ax.spines["left"].set_linewidth(0.8)
    ax.spines["bottom"].set_linewidth(0.8)
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=4.5,
        width=0.8,
        colors="#2B2B2B",
        labelsize=9.5,
        pad=4,
    )
    ax.set_facecolor("#FFFFFF")


def _synthesize_panel_a(rng: np.random.Generator) -> list[np.ndarray]:
    """Synthetic skewed load-shedding samples matching panel a distributions."""
    # 0: Iter-OPF — concentrated near 0.02-0.06 with thin tail to ~0.53
    s0 = np.concatenate([
        rng.gamma(1.6, 0.024, 380),
        rng.uniform(0.10, 0.52, 22),
    ])
    # 1: w/o thermal — very low, max ~0.20
    s1 = np.concatenate([
        rng.gamma(1.5, 0.020, 420),
        rng.uniform(0.08, 0.19, 18),
    ])
    # 2: w/o segment — peak near 0.03, tail to ~0.33
    s2 = np.concatenate([
        rng.gamma(1.5, 0.023, 400),
        rng.uniform(0.09, 0.32, 20),
    ])
    # 3: w/o derating — peak near 0.03, slender tail to ~0.53
    s3 = np.concatenate([
        rng.gamma(1.5, 0.024, 390),
        rng.uniform(0.10, 0.52, 20),
    ])
    # 4: SC-OPF — wide bimodal/skewed distribution around 0.41-0.84, mean ~0.68
    s4 = np.concatenate([
        rng.normal(0.73, 0.048, 220),
        rng.normal(0.64, 0.052, 130),
        rng.uniform(0.42, 0.57, 45),
    ])
    return [
        np.clip(s0, 0.0, 0.535),
        np.clip(s1, 0.0, 0.198),
        np.clip(s2, 0.0, 0.332),
        np.clip(s3, 0.0, 0.535),
        np.clip(s4, 0.405, 0.855),
    ]


def _synthesize_panel_b(rng: np.random.Generator) -> list[np.ndarray]:
    """Synthetic line-temperature samples matching panel b tails and peaks."""
    caps = [90.0, 133.0, 121.0, 90.0, 107.0]
    out = []
    for cap in caps:
        core = rng.normal(48.3, 6.8, 420)
        low_tail = rng.uniform(22.0, 38.0, 35)
        n_high = 26 if cap < 95 else (42 if cap > 125 else 34)
        high_tail = np.linspace(62.0, cap - 1.5, n_high) + rng.normal(0.0, 1.8, n_high)
        s = np.concatenate([core, low_tail, high_tail])
        out.append(np.clip(s, 19.0, cap))
    return out


def build_figure() -> plt.Figure:
    """Create and return the replicated 2x2 matplotlib figure."""
    rng = np.random.default_rng(20261226)
    strat_colors, c_ramp, d_ramp, dot_color, limit_color = _resolve_colors()

    fig, axes = plt.subplots(
        2,
        2,
        figsize=(11.0, 6.09),
        dpi=240,
        facecolor="#FFFFFF",
    )
    fig.subplots_adjust(
        left=0.068,
        right=0.985,
        top=0.945,
        bottom=0.095,
        wspace=0.185,
        hspace=0.56,
    )

    strat_labels = ["迭代优化", "无热约束", "无分段", "无降额", "安全约束"]
    x_pos = np.arange(5, dtype=float)

    # ------------------------------------------------------------------
    # Panel a: Load shedding (%) across optimization strategies
    # ------------------------------------------------------------------
    ax_a = axes[0, 0]
    _style_axes(ax_a)
    samples_a = _synthesize_panel_a(rng)
    stats_a = [
        (0.015, 0.044, 0.072, 0.0, 0.205, 0.05),
        (0.008, 0.032, 0.058, 0.0, 0.155, 0.03),
        (0.012, 0.038, 0.068, 0.0, 0.175, 0.04),
        (0.012, 0.044, 0.072, 0.0, 0.200, 0.05),
        (0.625, 0.692, 0.745, 0.445, 0.855, 0.68),
    ]
    means_a_txt = ["0.05", "0.03", "0.04", "0.05", "0.68"]
    annot_a_pos = [
        (0 - 0.16, 0.315),
        (1 - 0.16, 0.255),
        (2 - 0.16, 0.285),
        (3 - 0.16, 0.315),
        (4 - 0.25, 0.545),
    ]
    a_widths = [0.24, 0.23, 0.24, 0.23, 0.27]
    a_bws = [0.26, 0.28, 0.28, 0.26, 0.34]
    a_clips = [(0.0, 0.54), (0.0, 0.205), (0.0, 0.34), (0.0, 0.54), (0.40, 0.86)]

    for i in range(5):
        bx = x_pos[i] - 0.04
        vx = x_pos[i] + 0.10
        _draw_half_violin(
            ax_a,
            vx,
            samples_a[i],
            max_width=a_widths[i],
            color=strat_colors[i],
            y_clip=a_clips[i],
            bw_method=a_bws[i],
            alpha=0.92,
        )
        _draw_custom_box(
            ax_a,
            bx,
            stats_a[i],
            width=0.22,
            facecolor=strat_colors[i],
            dot_color=dot_color,
            edge_color="#666666",
            lw=0.82,
            dot_size=5.8,
        )
        tx, ty = annot_a_pos[i]
        my = stats_a[i][5]
        if i < 4:
            ax_a.annotate(
                f"均值:\n{means_a_txt[i]}",
                xy=(bx, my),
                xytext=(tx, ty),
                ha="center",
                va="center",
                fontsize=8.6,
                color="#1E1E1E",
                linespacing=1.18,
                arrowprops=dict(arrowstyle="-", color="#3A3A3A", lw=0.75, shrinkA=2, shrinkB=5),
                zorder=6,
            )
        else:
            ax_a.text(
                tx,
                ty,
                f"均值:\n{means_a_txt[i]}",
                ha="center",
                va="center",
                fontsize=8.6,
                color="#1E1E1E",
                linespacing=1.18,
                zorder=6,
            )

    ax_a.set_xlim(-0.55, 4.55)
    ax_a.set_ylim(0.0, 0.89)
    ax_a.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8])
    ax_a.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8"])
    ax_a.set_xticks(x_pos)
    ax_a.set_xticklabels(strat_labels, rotation=40, ha="right", rotation_mode="anchor", fontsize=9.2)
    ax_a.set_ylabel("负荷削减率 (%)", fontsize=10.5, color="#1A1A1A", labelpad=7)

    # ------------------------------------------------------------------
    # Panel b: Line temperature (°C) across optimization strategies
    # ------------------------------------------------------------------
    ax_b = axes[0, 1]
    _style_axes(ax_b)
    samples_b = _synthesize_panel_b(rng)
    stats_b = [
        (43.5, 48.0, 52.8, 25.5, 70.5, 48.32),
        (43.6, 48.1, 52.9, 25.8, 70.5, 48.33),
        (43.4, 48.0, 53.0, 25.5, 70.5, 48.35),
        (43.6, 48.1, 52.9, 25.8, 70.5, 48.33),
        (43.8, 48.4, 53.2, 25.8, 70.8, 48.55),
    ]
    means_b_txt = ["48.32", "48.33", "48.35", "48.33", "48.55"]
    b_clips = [(20.0, 91.0), (20.0, 134.0), (20.0, 122.0), (20.0, 91.0), (20.0, 108.0)]

    ax_b.axhline(
        90.0,
        color=limit_color,
        linestyle=(0, (5.5, 3.2)),
        linewidth=1.25,
        zorder=1,
    )
    ax_b.text(
        -0.46,
        93.0,
        "热稳定限值",
        ha="left",
        va="bottom",
        fontsize=9.2,
        color="#1E1E1E",
        zorder=5,
    )

    for i in range(5):
        bx = x_pos[i] - 0.04
        vx = x_pos[i] + 0.10
        _draw_half_violin(
            ax_b,
            vx,
            samples_b[i],
            max_width=0.28,
            color=strat_colors[i],
            y_clip=b_clips[i],
            bw_method=0.30,
            alpha=0.92,
        )
        _draw_custom_box(
            ax_b,
            bx,
            stats_b[i],
            width=0.22,
            facecolor=strat_colors[i],
            dot_color=dot_color,
            edge_color="#666666",
            lw=0.82,
            dot_size=5.8,
        )
        ax_b.annotate(
            f"均值:\n{means_b_txt[i]}",
            xy=(bx, stats_b[i][5]),
            xytext=(x_pos[i] - 0.28, 33.5),
            ha="center",
            va="center",
            fontsize=8.2,
            color="#1E1E1E",
            linespacing=1.18,
            arrowprops=dict(arrowstyle="-", color="#3A3A3A", lw=0.72, shrinkA=3, shrinkB=5),
            zorder=6,
        )

    ax_b.set_xlim(-0.55, 4.55)
    ax_b.set_ylim(16.0, 138.0)
    ax_b.set_yticks([20, 40, 60, 80, 100, 120])
    ax_b.set_xticks(x_pos)
    ax_b.set_xticklabels(strat_labels, rotation=40, ha="right", rotation_mode="anchor", fontsize=9.2)
    ax_b.set_ylabel("线路温度 (°C)", fontsize=10.5, color="#1A1A1A", labelpad=7)

    # ------------------------------------------------------------------
    # Panel c: Annual load shedding by Growth Rate (GR 1%, 2%, 3%)
    # ------------------------------------------------------------------
    ax_c = axes[1, 0]
    _style_axes(ax_c)
    years = ["2026", "2027", "2028", "2029", "2030"]
    hatches = ["..", "xx", "//"]
    offsets = [-0.24, 0.0, 0.24]

    stats_c = [
        # 2026
        [(0.0, 0.0, 0.001, 0.0, 0.004, 0.012), (0.0, 0.0, 0.001, 0.0, 0.004, 0.015), (0.0, 0.0, 0.001, 0.0, 0.004, 0.018)],
        # 2027
        [(0.006, 0.025, 0.036, 0.0, 0.082, 0.028), (0.012, 0.036, 0.062, 0.0, 0.132, 0.046), (0.016, 0.045, 0.095, 0.0, 0.172, 0.058)],
        # 2028
        [(0.004, 0.042, 0.186, 0.0, 0.405, 0.100), (0.010, 0.095, 0.232, 0.0, 0.568, 0.132), (0.015, 0.140, 0.275, 0.0, 0.602, 0.160)],
        # 2029
        [(0.005, 0.045, 0.082, 0.0, 0.182, 0.052), (0.042, 0.095, 0.148, 0.0, 0.242, 0.102), (0.105, 0.155, 0.205, 0.0, 0.300, 0.156)],
        # 2030
        [(0.005, 0.068, 0.125, 0.0, 0.312, 0.078), (0.075, 0.152, 0.202, 0.0, 0.382, 0.145), (0.152, 0.225, 0.275, 0.0, 0.450, 0.215)],
    ]

    for yi in range(5):
        for si in range(3):
            _draw_custom_box(
                ax_c,
                x_pos[yi] + offsets[si],
                stats_c[yi][si],
                width=0.20,
                facecolor=c_ramp[yi],
                dot_color=dot_color,
                hatch=hatches[si],
                edge_color="#616161",
                hatch_color="#525252",
                lw=0.78,
                dot_size=4.2,
            )

    legend_c_handles = [
        mpatches.Patch(facecolor="#D3D3D3", edgecolor="#616161", hatch=h, linewidth=0.75, label=lbl)
        for h, lbl in zip(hatches, ["增长率 1%", "增长率 2%", "增长率 3%"])
    ]
    ax_c.legend(
        handles=legend_c_handles,
        loc="lower center",
        bbox_to_anchor=(0.5, 1.03),
        ncol=3,
        frameon=False,
        fontsize=9.2,
        handlelength=1.7,
        handleheight=0.95,
        columnspacing=1.5,
        handletextpad=0.55,
    )

    ax_c.set_xlim(-0.62, 4.62)
    ax_c.set_ylim(0.0, 0.65)
    ax_c.set_yticks([0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6])
    ax_c.set_yticklabels(["0", "0.1", "0.2", "0.3", "0.4", "0.5", "0.6"])
    ax_c.set_xticks(x_pos)
    ax_c.set_xticklabels(years, fontsize=9.5)
    ax_c.set_xlabel("年份", fontsize=10.5, color="#1A1A1A", labelpad=6)
    ax_c.set_ylabel("负荷削减率 (%)", fontsize=10.5, color="#1A1A1A", labelpad=7)

    # ------------------------------------------------------------------
    # Panel d: Annual load shedding by State of Charge (SoC 0%, 50%, 100%)
    # ------------------------------------------------------------------
    ax_d = axes[1, 1]
    _style_axes(ax_d)

    stats_d = [
        # 2026
        [(0.322, 0.358, 0.398, 0.235, 0.498, 0.358), (0.0, 0.0, 0.001, 0.0, 0.004, 0.012), (0.0, 0.0, 0.001, 0.0, 0.004, 0.010)],
        # 2027
        [(0.380, 0.422, 0.458, 0.328, 0.562, 0.415), (0.0, 0.012, 0.042, 0.0, 0.112, 0.025), (0.0, 0.008, 0.025, 0.0, 0.072, 0.022)],
        # 2028
        [(0.342, 0.468, 0.572, 0.148, 0.788, 0.465), (0.005, 0.055, 0.200, 0.0, 0.405, 0.105), (0.005, 0.048, 0.182, 0.0, 0.400, 0.095)],
        # 2029
        [(0.412, 0.475, 0.512, 0.285, 0.635, 0.452), (0.005, 0.042, 0.088, 0.0, 0.192, 0.055), (0.005, 0.032, 0.072, 0.0, 0.180, 0.048)],
        # 2030
        [(0.440, 0.495, 0.542, 0.352, 0.612, 0.482), (0.005, 0.078, 0.132, 0.0, 0.320, 0.082), (0.005, 0.068, 0.120, 0.0, 0.282, 0.072)],
    ]

    for yi in range(5):
        for si in range(3):
            _draw_custom_box(
                ax_d,
                x_pos[yi] + offsets[si],
                stats_d[yi][si],
                width=0.20,
                facecolor=d_ramp[yi],
                dot_color=dot_color,
                hatch=hatches[si],
                edge_color="#595959",
                hatch_color="#404040",
                lw=0.78,
                dot_size=4.2,
            )

    legend_d_handles = [
        mpatches.Patch(facecolor="#D3D3D3", edgecolor="#616161", hatch=h, linewidth=0.75, label=lbl)
        for h, lbl in zip(hatches, ["荷电状态 0%", "荷电状态 50%", "荷电状态 100%"])
    ]
    ax_d.legend(
        handles=legend_d_handles,
        loc="lower center",
        bbox_to_anchor=(0.5, 1.03),
        ncol=3,
        frameon=False,
        fontsize=9.2,
        handlelength=1.7,
        handleheight=0.95,
        columnspacing=1.5,
        handletextpad=0.55,
    )

    ax_d.set_xlim(-0.62, 4.62)
    ax_d.set_ylim(0.0, 0.85)
    ax_d.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8])
    ax_d.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8"])
    ax_d.set_xticks(x_pos)
    ax_d.set_xticklabels(years, fontsize=9.5)
    ax_d.set_xlabel("年份", fontsize=10.5, color="#1A1A1A", labelpad=6)
    ax_d.set_ylabel("负荷削减率 (%)", fontsize=10.5, color="#1A1A1A", labelpad=7)

    # ------------------------------------------------------------------
    # Panel labels (a, b, c, d) in Nature bold lowercase style
    # ------------------------------------------------------------------
    panel_meta = [
        (ax_a, "a", -0.155, 1.025),
        (ax_b, "b", -0.155, 1.025),
        (ax_c, "c", -0.155, 1.055),
        (ax_d, "d", -0.155, 1.055),
    ]
    for ax, label, lx, ly in panel_meta:
        ax.text(
            lx,
            ly,
            label,
            transform=ax.transAxes,
            fontsize=15.5,
            fontweight="bold",
            color="#000000",
            va="bottom",
            ha="left",
        )

    return fig


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
