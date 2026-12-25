#!/usr/bin/env python3
"""多区域资源储量分布对比小提琴面板（1:1 复刻 Sci Adv 风格）。"""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch
from matplotlib.ticker import FixedLocator, FuncFormatter
import numpy as np
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    get_palette = None

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_blend(hex_a, hex_b, t):
    a = np.array(mcolors.to_rgb(hex_a))
    b = np.array(mcolors.to_rgb(hex_b))
    return mcolors.to_hex(np.clip((1.0 - t) * a + t * b, 0.0, 1.0))


def _resolve_colors():
    """默认精确还原原图炭灰/雾霾蓝/暖焦糖科研色系；环境变量存在时切换 NewMathAgent 实时色板。"""
    use_env = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_env and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            c_top, c_sub, c_base = pal[0], pal[1], pal[2]
            return {
                "top": {
                    "fill": _hex_blend(c_top, "#FFFFFF", 0.25),
                    "edge": _hex_blend(c_top, "#000000", 0.28),
                    "line": _hex_blend(c_top, "#000000", 0.15),
                    "dot": c_top,
                    "dot_edge": "#FFFFFF",
                    "pts": _hex_blend(c_top, "#000000", 0.10),
                },
                "sub": {
                    "fill": _hex_blend(c_sub, "#FFFFFF", 0.25),
                    "edge": _hex_blend(c_sub, "#000000", 0.25),
                    "line": c_sub,
                    "dot": c_sub,
                    "dot_edge": "#1A1D20",
                    "pts": _hex_blend(c_sub, "#000000", 0.08),
                },
                "base": {
                    "fill": _hex_blend(c_base, "#FFFFFF", 0.22),
                    "edge": _hex_blend(c_base, "#000000", 0.28),
                    "line": c_base,
                    "dot": c_base,
                    "dot_edge": "#1A1D20",
                    "pts": _hex_blend(c_base, "#000000", 0.10),
                },
            }

    # Exact palette sampled from original Science Advances Fig. 1 (bright & crisp)
    return {
        "top": {  # Charcoal gray (表层库)
            "fill": "#767C80",
            "edge": "#383C40",
            "line": "#2F3235",
            "dot": "#0E1012",
            "dot_edge": "#FFFFFF",
            "pts": "#282B2E",
        },
        "sub": {  # Crisp sky blue (深层库)
            "fill": "#7CC1E3",
            "edge": "#4387AA",
            "line": "#54A9D4",
            "dot": "#19C0F0",
            "dot_edge": "#1A2329",
            "pts": "#3D8AB2",
        },
        "base": {  # Warm caramel orange (基质库)
            "fill": "#EC9D5B",
            "edge": "#B36529",
            "line": "#D46E22",
            "dot": "#F48A28",
            "dot_edge": "#1E1916",
            "pts": "#C96118",
        },
    }


def _sample_mixture(rng, specs):
    """specs: list of (weight, mu, sigma) in log10 space."""
    weights = np.array([s[0] for s in specs], dtype=float)
    weights /= weights.sum()
    n_total = int(sum(s[3] for s in specs)) if len(specs[0]) > 3 else 40
    parts = []
    for w, mu, sig in [(s[0], s[1], s[2]) for s in specs]:
        cnt = max(2, int(round(w / sum(x[0] for x in specs) * n_total)))
        parts.append(rng.normal(mu, sig, size=cnt))
    arr = np.concatenate(parts)
    return arr[:n_total] if len(arr) >= n_total else arr


def _generate_panel_data(rng, panel_idx):
    """合成具有真实物理/空间分布形态与长尾/双峰特征的三组 7 区间对数储量样本。"""
    # Return dict: key -> list of 7 arrays (in log10 space)
    data = {"top": [], "sub": [], "base": []}

    if panel_idx == 0:  # 0°-10° 分区
        # 表层库 (top) - gray
        cfg_top = [
            [(0.55, 0.42, 0.55), (0.30, 1.38, 0.34), (0.15, -1.15, 0.45)],  # 0-5
            [(0.70, 1.24, 0.32), (0.20, 1.72, 0.24), (0.10, -0.65, 0.42)],  # 5-10
            [(0.75, 1.66, 0.28), (0.25, 2.02, 0.24)],                       # 10-15
            [(0.78, 1.88, 0.22), (0.22, 1.38, 0.20)],                       # 15-20
            [(0.68, 1.82, 0.24), (0.32, 1.18, 0.28)],                       # 20-25
            [(0.75, 1.74, 0.28), (0.25, 0.92, 0.28)],                       # 25-30
            [(0.82, 2.05, 0.14), (0.18, 1.82, 0.16)],                       # 30-40
        ]
        n_top = [62, 52, 46, 32, 34, 24, 16]

        # 深层库 (sub) - blue
        cfg_sub = [
            [(0.50, -0.18, 0.52), (0.30, 0.72, 0.36), (0.20, -1.95, 0.48)], # 0-5
            [(0.65, 0.58, 0.36), (0.20, 1.12, 0.25), (0.15, -1.92, 0.26)],  # 5-10
            [(0.80, 1.00, 0.28), (0.20, 0.48, 0.24)],                       # 10-15
            [(0.75, 1.24, 0.22), (0.25, 0.76, 0.22)],                       # 15-20
            [(0.62, 1.02, 0.26), (0.38, 0.38, 0.30)],                       # 20-25
            [(0.78, 1.38, 0.25), (0.22, 0.98, 0.20)],                       # 25-30
            [(0.75, 1.98, 0.18), (0.25, 1.68, 0.15)],                       # 30-40
        ]
        n_sub = [58, 48, 42, 30, 32, 22, 14]

        # 基质库 (base) - caramel
        cfg_base = [
            [(0.65, 2.24, 0.36), (0.35, 2.66, 0.28)],                       # 0-5
            [(0.68, 2.38, 0.28), (0.32, 1.88, 0.32)],                       # 5-10
            [(0.72, 2.58, 0.22), (0.28, 2.15, 0.26)],                       # 10-15
            [(0.80, 2.74, 0.14), (0.20, 2.28, 0.16)],                       # 15-20
            [(0.76, 2.56, 0.16), (0.24, 2.18, 0.18)],                       # 20-25
            [(0.72, 2.62, 0.26), (0.28, 2.26, 0.22)],                       # 25-30
            [(0.70, 2.66, 0.36), (0.30, 2.08, 0.24)],                       # 30-40
        ]
        n_base = [54, 46, 42, 28, 30, 22, 18]

    elif panel_idx == 1:  # 10°-20° 分区
        cfg_top = [
            [(0.65, 0.56, 0.38), (0.20, 1.05, 0.28), (0.15, -0.58, 0.42)],  # 0-5
            [(0.72, 0.88, 0.30), (0.18, 1.44, 0.26), (0.10, -0.45, 0.38)],  # 5-10
            [(0.62, 1.38, 0.40), (0.25, 2.05, 0.38), (0.13, -0.35, 0.32)],  # 10-15
            [(0.72, 1.44, 0.34), (0.20, 2.08, 0.32), (0.08, 0.22, 0.28)],   # 15-20
            [(0.78, 1.48, 0.26), (0.22, 2.04, 0.26)],                       # 20-25
            [(0.76, 1.62, 0.34), (0.24, 2.28, 0.28)],                       # 25-30
            [(0.84, 2.06, 0.16), (0.16, 2.38, 0.15)],                       # 30-40
        ]
        n_top = [58, 52, 54, 46, 42, 34, 16]

        cfg_sub = [
            [(0.68, 0.32, 0.36), (0.22, 0.88, 0.24), (0.10, -0.45, 0.28)],  # 0-5
            [(0.75, 0.62, 0.30), (0.25, 1.12, 0.24)],                       # 5-10
            [(0.72, 1.24, 0.34), (0.28, 1.72, 0.28)],                       # 10-15
            [(0.75, 1.14, 0.30), (0.25, 1.62, 0.28)],                       # 15-20
            [(0.80, 1.18, 0.26), (0.20, 1.68, 0.24)],                       # 20-25
            [(0.78, 1.28, 0.26), (0.22, 1.82, 0.26)],                       # 25-30
            [(0.82, 1.94, 0.12), (0.18, 2.18, 0.10)],                       # 30-40
        ]
        n_sub = [54, 46, 48, 42, 38, 30, 15]

        cfg_base = [
            [(0.60, 2.12, 0.42), (0.40, 2.52, 0.36)],                       # 0-5
            [(0.65, 2.10, 0.38), (0.35, 2.56, 0.30)],                       # 5-10
            [(0.52, 1.84, 0.56), (0.30, 2.68, 0.46), (0.18, 1.12, 0.36)],   # 10-15 (tall!)
            [(0.58, 2.12, 0.48), (0.30, 2.78, 0.42), (0.12, 1.48, 0.28)],   # 15-20
            [(0.65, 2.48, 0.36), (0.35, 2.86, 0.32)],                       # 20-25
            [(0.62, 2.42, 0.44), (0.38, 2.72, 0.34)],                       # 25-30
            [(0.85, 2.48, 0.12), (0.15, 2.62, 0.08)],                       # 30-40
        ]
        n_base = [50, 44, 52, 44, 42, 32, 14]

    else:  # 20°-30° 分区
        cfg_top = [
            [(0.56, 0.32, 0.52), (0.24, 1.02, 0.34), (0.20, -1.32, 0.46)],  # 0-5
            [(0.68, 1.02, 0.42), (0.20, 1.65, 0.32), (0.12, -1.08, 0.45)],  # 5-10
            [(0.72, 1.24, 0.38), (0.18, 1.86, 0.28), (0.10, -1.12, 0.40)],  # 10-15
            [(0.76, 1.38, 0.34), (0.24, 1.88, 0.28)],                       # 15-20
            [(0.74, 1.56, 0.32), (0.26, 2.12, 0.26)],                       # 20-25
            [(0.55, 1.44, 0.22), (0.45, 2.04, 0.20)],                       # 25-30 (bimodal)
            [(0.80, 1.82, 0.12), (0.20, 2.02, 0.10)],                       # 30-40
        ]
        n_top = [66, 56, 52, 44, 38, 22, 14]

        cfg_sub = [
            [(0.54, 0.02, 0.48), (0.28, 0.80, 0.32), (0.18, -1.15, 0.38)],  # 0-5
            [(0.70, 0.72, 0.34), (0.22, 1.28, 0.25), (0.08, -0.42, 0.30)],  # 5-10
            [(0.74, 0.90, 0.30), (0.26, 1.42, 0.24)],                       # 10-15
            [(0.78, 1.06, 0.28), (0.22, 1.54, 0.22)],                       # 15-20
            [(0.72, 1.06, 0.32), (0.28, 1.62, 0.26)],                       # 20-25
            [(0.78, 1.18, 0.16), (0.22, 1.48, 0.14)],                       # 25-30
            [(0.82, 1.36, 0.14), (0.18, 1.16, 0.12)],                       # 30-40
        ]
        n_sub = [60, 50, 46, 38, 34, 16, 12]

        cfg_base = [
            [(0.75, 2.38, 0.24), (0.25, 2.06, 0.22)],                       # 0-5
            [(0.65, 2.32, 0.36), (0.35, 1.98, 0.44)],                       # 5-10
            [(0.72, 2.18, 0.32), (0.28, 2.66, 0.28)],                       # 10-15
            [(0.68, 2.48, 0.38), (0.32, 1.96, 0.30)],                       # 15-20
            [(0.72, 2.28, 0.28), (0.28, 2.74, 0.26)],                       # 20-25
            [(0.85, 2.76, 0.08), (0.15, 2.68, 0.06)],                       # 25-30 (compact)
            [(0.88, 2.22, 0.06), (0.12, 2.30, 0.05)],                       # 30-40 (compact)
        ]
        n_base = [52, 48, 46, 40, 34, 10, 8]

    for key, cfgs, counts in [("top", cfg_top, n_top), ("sub", cfg_sub, n_sub), ("base", cfg_base, n_base)]:
        for spec, n in zip(cfgs, counts):
            s_with_n = [(w, mu, sig, n) for (w, mu, sig) in spec]
            vals = _sample_mixture(rng, s_with_n)
            # Clip strictly within plausible physical range so tails float above x-axis
            vals = np.clip(vals, -3.18, 3.84)
            data[key].append(vals)

    return data


def _draw_kde_violin(ax, x_pos, log_vals, style, rng, max_width=0.41, zorder_base=3, draw_points=True):
    """在 log10(y) 空间绘制优雅半透明小提琴、抖动散点与高对比中位圆点。"""
    y_min = log_vals.min()
    y_max = log_vals.max()
    spread = max(y_max - y_min, 0.16)

    if len(log_vals) >= 12 and spread >= 0.22:
        pad = 0.16 * spread
        y_grid = np.linspace(max(-3.40, y_min - pad), min(4.10, y_max + pad), 160)
        try:
            kde = gaussian_kde(log_vals, bw_method=0.42)
            dens = kde(y_grid)
        except Exception:
            dens = np.exp(-0.5 * ((y_grid - np.median(log_vals)) / 0.18) ** 2)
        dmax = dens.max()
        half_w = (dens / dmax) * max_width if dmax > 0 else np.zeros_like(y_grid)
        # Smoothly close ends
        half_w[0] = 0.0
        half_w[-1] = 0.0
        y_plot = 10.0 ** y_grid
        ax.fill_betweenx(
            y_plot,
            x_pos - half_w,
            x_pos + half_w,
            facecolor=style["fill"],
            edgecolor=style["edge"],
            linewidth=0.64,
            alpha=0.55,
            zorder=zorder_base,
        )
    else:
        # Compact diamond/capsule violin for small-n age classes
        y_med = float(np.median(log_vals))
        hw_y = max(0.08, 0.52 * spread)
        y_grid = np.linspace(y_med - hw_y, y_med + hw_y, 80)
        profile = np.cos(((y_grid - y_med) / hw_y) * (np.pi / 2.0)) ** 1.4
        half_w = profile * (max_width * 0.62)
        y_plot = 10.0 ** y_grid
        ax.fill_betweenx(
            y_plot,
            x_pos - half_w,
            x_pos + half_w,
            facecolor=style["fill"],
            edgecolor=style["edge"],
            linewidth=0.65,
            alpha=0.56,
            zorder=zorder_base,
        )

    # Jittered raw data points inside the violin silhouette
    if draw_points:
        n_pts = len(log_vals)
        jitter = rng.normal(0.0, max_width * 0.23, size=n_pts)
        jitter = np.clip(jitter, -max_width * 0.60, max_width * 0.60)
        # Keep points denser near center
        ax.scatter(
            x_pos + jitter,
            10.0 ** log_vals,
            s=4.5,
            color=style["pts"],
            alpha=0.40,
            edgecolors="none",
            linewidths=0.0,
            zorder=zorder_base + 0.5,
        )

    # Crisp median circle marker
    med_y = 10.0 ** float(np.median(log_vals))
    ax.scatter(
        [x_pos],
        [med_y],
        s=25,
        facecolor=style["dot"],
        edgecolor=style["dot_edge"],
        linewidths=0.78,
        zorder=zorder_base + 4.0,
    )


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    colors = _resolve_colors()
    rng = np.random.default_rng(20260412)

    fig, axes = plt.subplots(
        1, 3, figsize=(9.6, 5.4), sharey=True,
        gridspec_kw={"wspace": 0.085, "left": 0.095, "right": 0.985, "bottom": 0.145, "top": 0.855},
    )
    fig.patch.set_facecolor("#FFFFFF")

    age_labels = ["0–5", "5–10", "10–15", "15–20", "20–25", "25–30", "30–40"]
    panel_titles = ["0°–10° 分区", "10°–20° 分区", "20°–30° 分区"]

    # Steady-state baseline reference lines (log10 values closely matching original)
    ref_levels = {
        "base": 10.0 ** 2.40,  # ~251 (caramel)
        "top":  10.0 ** 1.98,  # ~95  (charcoal)
        "sub":  10.0 ** 1.06,  # ~11.5 (misty blue)
    }

    draw_order = [
        ("sub", 2.0),
        ("top", 3.0),
        ("base", 4.0),
    ]

    for idx, ax in enumerate(axes):
        ax.set_facecolor("#FFFFFF")
        panel_data = _generate_panel_data(rng, idx)

        # Horizontal steady-state dashed baselines across full panel width
        for key in ("base", "top", "sub"):
            ax.axhline(
                ref_levels[key],
                color=colors[key]["line"],
                linestyle=(0, (3.8, 2.2)),
                linewidth=1.08,
                alpha=0.92,
                zorder=1.5,
            )

        # Stacked translucent violins + jitter points + median dots
        for i in range(len(age_labels)):
            for key, z_base in draw_order:
                _draw_kde_violin(
                    ax,
                    x_pos=float(i),
                    log_vals=panel_data[key][i],
                    style=colors[key],
                    rng=rng,
                    max_width=0.41,
                    zorder_base=z_base,
                    draw_points=True,
                )

        # Log y-axis styling with crisp numeric labels (0.01, 1, 10,000)
        ax.set_yscale("log")
        ax.set_ylim(10.0 ** (-3.68), 10.0 ** 4.45)
        ax.yaxis.set_major_locator(FixedLocator([0.01, 1.0, 10000.0]))
        ax.yaxis.set_major_formatter(FuncFormatter(
            lambda v, _: "10,000" if v >= 1000 else ("1" if v >= 0.5 else "0.01")
        ))
        ax.yaxis.set_minor_locator(plt.NullLocator())
        if idx == 0:
            ax.tick_params(axis="y", which="major", labelsize=9.8, colors="#18181B")
            ax.set_ylabel(r"资源储量 ($\mathrm{Mg\ ha^{-1}}$)", fontsize=11.0, color="#18181B", labelpad=6)
        else:
            ax.tick_params(axis="y", which="both", labelleft=False)

        # X-axis styling
        ax.set_xlim(-0.56, 6.56)
        ax.set_xticks(range(len(age_labels)))
        ax.set_xticklabels(age_labels, rotation=46, ha="right", rotation_mode="anchor", fontsize=9.4, color="#18181B")

        # Minimal Sci Adv spines (left & bottom only)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#27272A")
        ax.spines["left"].set_linewidth(0.85)
        ax.spines["bottom"].set_color("#27272A")
        ax.spines["bottom"].set_linewidth(0.85)
        ax.tick_params(axis="both", which="major", length=3.5, width=0.8, color="#27272A", pad=3)

        # Panel title neatly centered inside top area
        ax.text(
            0.5, 0.962, panel_titles[idx],
            transform=ax.transAxes,
            ha="center", va="top",
            fontsize=10.4, fontweight="normal", color="#18181B",
        )

    # Shared centered X label
    fig.text(0.54, 0.032, "周期区间（年）", ha="center", va="center", fontsize=11.0, color="#18181B")

    # Top boxed dual-group legend matching original exactly
    leg_left, leg_bottom, leg_w, leg_h = 0.238, 0.878, 0.622, 0.098
    leg_box = FancyBboxPatch(
        (leg_left, leg_bottom), leg_w, leg_h,
        boxstyle="square,pad=0",
        transform=fig.transFigure,
        facecolor="#FFFFFF",
        edgecolor="#27272A",
        linewidth=0.85,
        zorder=10,
    )
    fig.add_artist(leg_box)

    # Group titles inside legend box
    fig.text(leg_left + 0.158, leg_bottom + 0.068, "规划配置储量", ha="center", va="center", fontsize=10.4, color="#18181B", zorder=11)
    fig.text(leg_left + 0.472, leg_bottom + 0.068, "基准稳态储量", ha="center", va="center", fontsize=10.4, color="#18181B", zorder=11)

    # Swatch + dot entries (left group)
    left_entries = [
        ("top", "表层库", leg_left + 0.025),
        ("sub", "深层库", leg_left + 0.125),
        ("base", "基质库", leg_left + 0.225),
    ]
    for key, label, x0 in left_entries:
        yc = leg_bottom + 0.028
        sw_w, sw_h = 0.021, 0.029
        rect = plt.Rectangle(
            (x0, yc - sw_h / 2.0), sw_w, sw_h,
            transform=fig.transFigure,
            facecolor=colors[key]["fill"],
            edgecolor=colors[key]["edge"],
            linewidth=0.8,
            alpha=0.76,
            zorder=11,
        )
        fig.add_artist(rect)
        dot_line = Line2D(
            [x0 + sw_w / 2.0], [yc],
            transform=fig.transFigure,
            marker="o", markersize=3.8,
            markerfacecolor=colors[key]["dot"],
            markeredgecolor=colors[key]["dot_edge"],
            markeredgewidth=0.45,
            linestyle="none",
            zorder=12,
        )
        fig.add_artist(dot_line)
        fig.text(x0 + sw_w + 0.007, yc, label, ha="left", va="center", fontsize=9.9, color="#18181B", zorder=11)

    # Dashed line entries (right group)
    right_entries = [
        ("top", "表层库", leg_left + 0.342),
        ("sub", "深层库", leg_left + 0.440),
        ("base", "基质库", leg_left + 0.538),
    ]
    for key, label, x0 in right_entries:
        yc = leg_bottom + 0.028
        ln_w = 0.026
        seg_line = Line2D(
            [x0, x0 + ln_w], [yc, yc],
            transform=fig.transFigure,
            color=colors[key]["line"],
            linestyle=(0, (3.2, 1.8)),
            linewidth=1.3,
            zorder=11,
        )
        fig.add_artist(seg_line)
        fig.text(x0 + ln_w + 0.006, yc, label, ha="left", va="center", fontsize=9.9, color="#18181B", zorder=11)

    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.06)
    plt.close(fig)


if __name__ == "__main__":
    main()
