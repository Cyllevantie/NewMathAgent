# -*- coding: utf-8 -*-
"""
d00091: 多阶段指标百分位置信带演化曲线与个体变化率瀑布图复合面板
1:1 structural & visual replication of Nature Medicine Fig. 3 style.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
from matplotlib import colors as mcolors
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

# ------------------------------------------------------------------
# NewMathAgent palette hook (fallback-safe)
# ------------------------------------------------------------------
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    def get_palette(_name="auto"):
        return ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]


def _configure_fonts() -> None:
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans CJK SC",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["mathtext.fontset"] = "stix"
    plt.rcParams["axes.edgecolor"] = "#2C2E33"
    plt.rcParams["axes.linewidth"] = 0.75
    plt.rcParams["xtick.color"] = "#222428"
    plt.rcParams["ytick.color"] = "#222428"
    plt.rcParams["text.color"] = "#1A1C20"


def _blend_white(hex_color: str, weight: float) -> str:
    """Blend hex_color with white; weight=1 returns original color, 0 returns white."""
    rgb = np.array(mcolors.to_rgb(hex_color))
    mixed = rgb * weight + (1.0 - weight) * 1.0
    return mcolors.to_hex(np.clip(mixed, 0.0, 1.0))


def _resolve_colors() -> dict[str, str]:
    """Use exact original Nature Medicine HEX palette by default; react to NMA_FIG_* overrides."""
    has_override = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if has_override:
        pal = list(get_palette("auto"))
        primary = pal[0]
        accent = pal[1] if len(pal) > 1 else "#1DC5B6"
        return {
            "primary": primary,
            "band50": _blend_white(primary, 0.46),
            "band80": _blend_white(primary, 0.27),
            "band90": _blend_white(primary, 0.13),
            "accent": accent,
            "rule": "#AEB3BC",
            "zero": "#7B8089",
            "ink": "#1A1C20",
            "muted": "#3A3D44",
        }
    return {
        "primary": "#0B295B",
        "band50": "#8997B1",
        "band80": "#BCC3D3",
        "band90": "#E6EAED",
        "accent": "#1DC5B6",
        "rule": "#C0C3C8",
        "zero": "#6B7078",
        "ink": "#1A1C20",
        "muted": "#2D3036",
    }


def _generate_fan_data(target_end: float, seed: int):
    """Generate smooth realistic 26-period percentile ribbons matching Fig. 3 trajectory shape."""
    rng = np.random.default_rng(seed)
    t = np.linspace(0.0, 26.0, 27)  # 0..26 inclusive (weekly knots)
    # Silky smooth concave-to-linear decay matching Nature Medicine Fig. 3 trajectory
    u = t / 26.0
    shape = 0.28 * (1.0 - np.exp(-t / 6.8)) + 0.72 * u
    shape[0] = 0.0
    shape /= shape[-1]
    mean = target_end * shape
    # Very gentle empirical modulation without kink near step 1-3
    mean += np.r_[0.0, 0.11 * np.sin(t[1:] * 0.52) * np.exp(-t[1:] / 10.0)]
    mean[-1] = target_end

    # Expanding percentile half-widths
    s_grow = np.sqrt(np.maximum(t, 0.0) / 26.0)
    lin_grow = t / 26.0
    spread = 0.36 * s_grow + 0.64 * lin_grow
    spread[0] = 0.0

    # Slight downward skew in lower tail (identical to Fig. 3!)
    scale = abs(target_end) / 16.06
    w50_hi = 4.05 * spread * scale
    w50_lo = 4.30 * spread * scale
    w80_hi = 7.10 * spread * scale
    w80_lo = 7.65 * spread * scale
    w90_hi = 9.75 * spread * scale
    w90_lo = 10.40 * spread * scale

    # Gentle positive flare near step 1.2 for upper 90% and 80% ribbons
    flare = np.exp(-((t - 1.35) ** 2) / 1.95) * (t / (t + 0.45)) * (1.55 * scale)
    flare80 = np.exp(-((t - 1.25) ** 2) / 1.65) * (t / (t + 0.45)) * (0.78 * scale)

    # Slight empirical texture while strictly monotonic in quantile nesting
    jitter = np.r_[0.0, rng.normal(0.0, 0.03 * scale, size=26)]
    mean_s = mean + 0.25 * jitter

    lo90 = mean_s - w90_lo
    hi90 = mean_s + w90_hi + flare
    lo80 = mean_s - w80_lo
    hi80 = mean_s + w80_hi + flare80
    lo50 = mean_s - w50_lo
    hi50 = mean_s + w50_hi

    # Guarantee exact anchor at t=0
    for arr in (lo90, hi90, lo80, hi80, lo50, hi50, mean_s):
        arr[0] = 0.0
    return t, mean_s, (lo90, hi90), (lo80, hi80), (lo50, hi50)


def _generate_waterfall(n_total: int, n_neg: int, mean_target: float, std_bulk: float,
                        tail_neg_min: float, tail_pos_max: float, seed: int) -> np.ndarray:
    """Generate sorted individual change distribution with exact n_neg negative samples & crisp tails."""
    rng = np.random.default_rng(seed)
    n_pos = n_total - n_neg
    # Construct smooth quantile distribution + heavy left tail matching Nat Med Fig. 3
    p_neg = np.linspace(0.0005, 0.9995, n_neg)
    # Normal-like core plus sharp extreme left/right tail taper
    from scipy.stats import norm
    z_neg = norm.ppf(p_neg)
    vals_neg = mean_target + std_bulk * z_neg
    # Gently compress right side to stay strictly < 0 and stretch extreme left tail cleanly
    left_boost = -np.maximum(0.0, -z_neg - 1.55) ** 1.48 * (abs(tail_neg_min) * 0.145)
    vals_neg = vals_neg + left_boost
    # Anchor endpoints cleanly to match original waterfall extremes
    vals_neg = np.sort(vals_neg)
    # Scale negative branch cleanly between tail_neg_min and -0.05
    vals_neg = np.minimum(vals_neg, -0.04)
    # Rescale extreme left tail smoothly to hit exact tail_neg_min
    cur_min = vals_neg[0]
    if cur_min < -1e-6:
        mask_l = vals_neg < mean_target - 1.4 * std_bulk
        if mask_l.any():
            edge = mean_target - 1.4 * std_bulk
            ratio = (tail_neg_min - edge) / (vals_neg[0] - edge)
            vals_neg[mask_l] = edge + (vals_neg[mask_l] - edge) * ratio
    # Shift tiny amount to match desired negative mean closely while keeping right end <= -0.04
    vals_neg[-1] = -0.04
    # Smooth tiny positive tail (52 samples, rising sharply from 0.0 to tail_pos_max)
    u_pos = np.linspace(0.0, 1.0, n_pos)
    vals_pos = tail_pos_max * (u_pos ** 2.35) + rng.uniform(0.0, 0.05, size=n_pos)
    vals_pos = np.sort(vals_pos)
    vals_pos[0] = 0.0
    vals_pos[-1] = tail_pos_max
    return np.concatenate([vals_neg, vals_pos])


def _draw_panel_header(fig, x0: float, y_top: float, letter: str, title: str, subtitle: str | None = None):
    fig.text(
        x0, y_top, letter,
        fontsize=16.5, fontweight="bold", ha="left", va="top",
        fontfamily="Arial", color="#111214",
    )
    fig.text(
        x0 + 0.018, y_top - 0.001, title,
        fontsize=10.8, fontweight="normal", ha="left", va="top",
        color="#181A1E",
    )
    if subtitle:
        fig.text(
            x0 + 0.018, y_top - 0.023, subtitle,
            fontsize=9.2, fontweight="normal", ha="left", va="top",
            color="#35383E",
        )


def _draw_fan_panel(ax, fig, pos_tbl, colors: dict[str, str], target_end: float,
                    ylabel: str, table_rows: list[tuple[str, list[str]]], seed: int):
    t, mean, (lo90, hi90), (lo80, hi80), (lo50, hi50) = _generate_fan_data(target_end, seed)

    # Smooth curves slightly with cubic interpolation for silky publication ribbons
    from scipy.interpolate import make_interp_spline
    t_dense = np.linspace(0.0, 26.0, 261)
    def sm(y):
        return make_interp_spline(t, y, k=2)(t_dense)

    ax.fill_between(t_dense, sm(lo90), sm(hi90), color=colors["band90"], lw=0, zorder=1)
    ax.fill_between(t_dense, sm(lo80), sm(hi80), color=colors["band80"], lw=0, zorder=2)
    ax.fill_between(t_dense, sm(lo50), sm(hi50), color=colors["band50"], lw=0, zorder=3)
    ax.plot(t_dense, sm(mean), color=colors["primary"], lw=2.0, solid_capstyle="round", zorder=4)

    ax.set_xlim(-1.6, 27.6)
    ax.set_ylim(-27.8, 3.6)
    ax.set_xticks(np.arange(0, 27, 2))
    ax.set_yticks([-20, -10, 0])
    ax.tick_params(axis="both", labelsize=8.8, length=4.0, width=0.8, pad=4)
    ax.set_xlabel("演化周期 (步)", fontsize=9.6, labelpad=4.5, color=colors["ink"])
    ax.set_ylabel(ylabel, fontsize=9.6, labelpad=5.0, color=colors["ink"])

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.8)
    ax.spines["bottom"].set_linewidth(0.8)

    # Centered horizontal legend above plot (exact Nature Medicine style)
    handles = [
        Patch(facecolor="none", edgecolor="none", label="百分位区间"),
        Patch(facecolor=colors["band90"], edgecolor="none", label="中位 90%"),
        Patch(facecolor=colors["band80"], edgecolor="none", label="中位 80%"),
        Patch(facecolor=colors["band50"], edgecolor="none", label="中位 50%"),
        Line2D([0], [0], color=colors["primary"], lw=2.2, label="均值"),
    ]
    leg = ax.legend(
        handles=handles, loc="lower center", bbox_to_anchor=(0.47, 1.025),
        ncol=5, frameon=False, fontsize=8.5,
        handlelength=1.1, handleheight=0.98, handletextpad=0.38, columnspacing=1.05,
    )
    for i, txt in enumerate(leg.get_texts()):
        if i == 0:
            txt.set_fontsize(8.9)
            txt.set_color("#181A1E")

    # Minimalist bottom data table aligned strictly beneath the 0..26 even ticks!
    ax_tbl = fig.add_axes(pos_tbl)
    ax_tbl.set_xlim(-1.6, 27.6)
    ax_tbl.set_ylim(0.0, 4.7)
    ax_tbl.axis("off")

    ax_tbl.text(
        -0.5, 4.38, "样本规模与平均控制强度",
        fontsize=9.1, ha="left", va="bottom", color="#181A1E",
    )
    # Clean horizontal gap between row labels and tick-0 numbers column
    x_label = -1.75
    ticks = np.arange(0, 27, 2)
    y_rows = [3.42, 2.45, 1.48, 0.51]
    h_lines = [4.02, 2.96, 1.99, 1.02]

    for yh in h_lines:
        ax_tbl.plot([-10.8, 27.2], [yh, yh], color=colors["rule"], lw=0.70, clip_on=False)

    for r_idx, (r_name, vals) in enumerate(table_rows):
        yr = y_rows[r_idx]
        ax_tbl.text(x_label, yr, r_name, fontsize=8.0, ha="right", va="center", color=colors["muted"])
        for xk, v in zip(ticks, vals):
            ax_tbl.text(xk, yr, v, fontsize=7.65, ha="center", va="center", color=colors["ink"])


def _draw_waterfall_panel(ax, fig, pos_tbl, colors: dict[str, str], n_total: int, n_neg: int,
                          mean_target: float, std_bulk: float, tail_neg_min: float, tail_pos_max: float,
                          ylabel: str, ci_text: str, seed: int):
    vals = _generate_waterfall(n_total, n_neg, mean_target, std_bulk, tail_neg_min, tail_pos_max, seed)
    x = np.arange(n_total)

    # Zero dashed reference line
    ax.axhline(0.0, color=colors["zero"], ls=(0, (4, 3)), lw=0.85, zorder=2)

    # Clean filled waterfall areas (zero moiré banding, ultra-crisp Nature Medicine look!)
    neg_mask = x < n_neg
    pos_mask = x >= n_neg
    ax.fill_between(x[neg_mask], 0.0, vals[neg_mask], color=colors["primary"], lw=0, zorder=3, step="mid")
    ax.fill_between(x[pos_mask], 0.0, vals[pos_mask], color=colors["accent"], lw=0, zorder=4, step="mid")
    # Reinforce thin right-most positive tail slightly so the teal peak pops clearly at 240 dpi
    ax.plot(x[pos_mask], vals[pos_mask], color=colors["accent"], lw=0.85, zorder=5)

    # Vertical dashed divider at exact sign flip index n_neg
    ax.plot([n_neg, n_neg], [-44.0, 10.5], color="#23252A", ls=(0, (4.5, 4.0)), lw=1.0, zorder=6)

    ax.set_xlim(0, n_total + 120)
    ax.set_ylim(-45.0, 11.5)
    ax.set_xticks([0, 1824, 3649, 5473, 7298])
    ax.set_xticklabels(["0", "1,824", "3,649", "5,473", "7,298"])
    ax.set_yticks([-40, -30, -20, -10, 0, 10])
    ax.tick_params(axis="both", labelsize=8.8, length=4.0, width=0.8, pad=4)
    ax.set_xlabel("样本序号 (按指标变化排序)", fontsize=9.6, labelpad=4.5, color=colors["ink"])
    ax.set_ylabel(ylabel, fontsize=9.6, labelpad=5.0, color=colors["ink"])

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.8)
    ax.spines["bottom"].set_linewidth(0.8)

    # Centered 2-item swatch legend above waterfall
    handles = [
        Patch(facecolor=colors["accent"], edgecolor="none", label="正向增长或持平"),
        Patch(facecolor=colors["primary"], edgecolor="none", label="负向下降"),
    ]
    ax.legend(
        handles=handles, loc="lower center", bbox_to_anchor=(0.48, 1.025),
        ncol=2, frameon=False, fontsize=8.6,
        handlelength=1.1, handleheight=0.98, handletextpad=0.45, columnspacing=1.6,
    )

    # Minimalist summary statistics table directly underneath x-axis
    ax_tbl = fig.add_axes(pos_tbl)
    ax_tbl.set_xlim(0.0, 1.0)
    ax_tbl.set_ylim(0.0, 2.5)
    ax_tbl.axis("off")

    ax_tbl.text(0.0, 2.02, "个体均值变化统计摘要", fontsize=9.1, ha="left", va="bottom", color="#181A1E")
    ax_tbl.plot([0.0, 1.0], [1.20, 1.20], color=colors["rule"], lw=0.80)
    ax_tbl.plot([0.0, 1.0], [0.22, 0.22], color=colors["rule"], lw=0.70)

    cols = [
        (0.08, "$N$", "7,297"),
        (0.27, "均值变化", f"−{abs(mean_target):.2f}"),
        (0.58, "95% CI", ci_text),
        (0.89, "$P$ 值", "$P < 0.001$"),
    ]
    for cx, hdr, val in cols:
        ax_tbl.text(cx, 1.56, hdr, fontsize=8.4, ha="center", va="center", color=colors["muted"])
        ax_tbl.text(cx, 0.72, val, fontsize=8.45, ha="center", va="center", color=colors["ink"])


def main() -> None:
    _configure_fonts()
    colors = _resolve_colors()

    # Exact aspect ratio match to 2165 x 1655 (ar = 1.3082)
    fig = plt.figure(figsize=(13.6, 10.4), facecolor="#FFFFFF")

    # Shared table rows matching original even-week density (desensitized terminology)
    table_rows = [
        ("策略 A (样本量)", [
            "8,108", "7,993", "7,942", "7,879", "7,798", "7,722", "7,654",
            "7,581", "7,517", "7,455", "7,383", "7,312", "7,221", "7,122",
        ]),
        ("策略 A (均值强度)", [
            "2.5", "2.9", "4.8", "5.0", "5.2", "5.4", "6.0",
            "6.5", "7.6", "7.9", "8.5", "8.8", "9.3", "9.5",
        ]),
        ("策略 B (样本量)", [
            "19", "17", "18", "18", "30", "43", "52",
            "62", "72", "79", "86", "102", "105", "119",
        ]),
        ("策略 B (均值强度)", [
            "0.4", "0.4", "0.6", "0.7", "0.5", "0.5", "0.6",
            "0.6", "0.6", "0.7", "0.8", "0.8", "0.8", "0.8",
        ]),
    ]

    # Exact 2x2 axes geometry closely matching Nature Medicine Fig. 3 vertical richness
    # Row 1 (panels a & c)
    _draw_panel_header(
        fig, 0.012, 0.990, "a",
        "26周期绝对指标变化轨迹",
        "第26周期有效收敛样本：7,245/7,297 (99.3%)",
    )
    ax_a = fig.add_axes([0.138, 0.674, 0.362, 0.236])
    _draw_fan_panel(
        ax_a, fig, [0.138, 0.514, 0.362, 0.112], colors,
        target_end=-16.06, ylabel="指标变化量 (单位)",
        table_rows=table_rows, seed=2026,
    )

    _draw_panel_header(
        fig, 0.534, 0.990, "c",
        "第26周期绝对指标变化分布",
    )
    ax_c = fig.add_axes([0.580, 0.674, 0.402, 0.236])
    _draw_waterfall_panel(
        ax_c, fig, [0.580, 0.536, 0.402, 0.088], colors,
        n_total=7297, n_neg=7245, mean_target=-16.06, std_bulk=5.55,
        tail_neg_min=-41.5, tail_pos_max=10.2,
        ylabel="指标变化量 (单位)", ci_text="−16.21 至 −15.91", seed=3031,
    )

    # Row 2 (panels b & d)
    _draw_panel_header(
        fig, 0.012, 0.484, "b",
        "26周期相对变化率轨迹",
        "第26周期有效收敛样本：7,245/7,297 (99.3%)",
    )
    ax_b = fig.add_axes([0.138, 0.172, 0.362, 0.236])
    _draw_fan_panel(
        ax_b, fig, [0.138, 0.012, 0.362, 0.112], colors,
        target_end=-15.54, ylabel="相对变化率 (%)",
        table_rows=table_rows, seed=4042,
    )

    _draw_panel_header(
        fig, 0.534, 0.484, "d",
        "第26周期相对变化率分布",
    )
    ax_d = fig.add_axes([0.580, 0.172, 0.402, 0.236])
    _draw_waterfall_panel(
        ax_d, fig, [0.580, 0.034, 0.402, 0.088], colors,
        n_total=7297, n_neg=7245, mean_target=-15.54, std_bulk=4.95,
        tail_neg_min=-34.5, tail_pos_max=9.0,
        ylabel="相对变化率 (%)", ci_text="−15.68 至 −15.40", seed=5053,
    )

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
