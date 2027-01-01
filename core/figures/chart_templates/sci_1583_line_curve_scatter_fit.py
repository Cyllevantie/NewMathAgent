# -*- coding: utf-8 -*-
"""
d09138: 多模型误差累积曲线与散点图 (分布对比与统计)
1:1 pure matplotlib replication, Chinese-localized & domain-desensitized.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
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
    """Return palette dict for curves, inset bars, swatches, and scatter cmap."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    recolor = bool(pal_env or custom_env)
    if recolor:
        pal = list(get_palette("auto"))
        if len(pal) < 7:
            pal = (pal * ((7 // max(1, len(pal))) + 1))[:7]
        curves = {
            "m1": pal[0],
            "m1_x5": pal[1],
            "m2": pal[2],
            "m2_x5": pal[3],
            "m3": pal[4],
            "m3_x5": pal[5],
            "base": pal[6],
        }
        bar_colors = {
            "accept": pal[0],
            "inacc": "#E0E0E0",
            "severe": pal[1],
        }
        if cmap_env:
            cmap = plt.get_cmap(cmap_env)
        else:
            cmap_list = pal[:5] if len(pal) >= 5 else pal
            cmap = mcolors.LinearSegmentedColormap.from_list("nma_recolor", cmap_list)
    else:
        curves = {
            "m1": "#9CC4CC",     # soft slate-cyan (dashed)
            "m1_x5": "#446CE4",  # royal blue (solid)
            "m2": "#FCC4CC",     # pastel pink (dashed)
            "m2_x5": "#FC04FC",  # vivid magenta (solid)
            "m3": "#FCD404",     # bright yellow (dashed)
            "m3_x5": "#FCA404",  # vivid orange (solid)
            "base": "#B42424",   # firebrick crimson (solid)
        }
        bar_colors = {
            "accept": "#343434",
            "inacc": "#CCCCCC",
            "severe": "#646464",
        }
        cmap = plt.get_cmap(cmap_env) if cmap_env else plt.get_cmap("viridis")

    return curves, bar_colors, cmap


def _style_ggplot_bw(ax):
    """Mimic ggplot2 theme_light / theme_bw styling cleanly."""
    ax.set_facecolor("#FFFFFF")
    for spine in ax.spines.values():
        spine.set_edgecolor("#BDBDBD")
        spine.set_linewidth(0.95)
    ax.grid(True, which="major", color="#EBEBEB", linewidth=0.8, zorder=0)
    ax.grid(True, which="minor", color="#F5F5F5", linewidth=0.5, zorder=0)
    ax.tick_params(
        axis="both",
        which="major",
        colors="#4D4D4D",
        labelsize=10.5,
        length=3.5,
        width=0.8,
        pad=4,
    )
    ax.tick_params(axis="both", which="minor", length=0)
    ax.set_axisbelow(True)


def _gen_monotone_curve(x_knots, y_knots, n_pts=220, noise_scale=0.0, rng=None, y_min=0.0, y_max=None):
    """Interpolate anchors monotonically and optionally add small realistic step jitter."""
    x_dense = np.linspace(x_knots[0], x_knots[-1], n_pts)
    y_dense = np.interp(x_dense, x_knots, y_knots)
    if noise_scale > 0.0 and rng is not None:
        # Smooth random perturbation that keeps exact endpoints and monotonicity
        raw = rng.normal(0.0, noise_scale, size=n_pts)
        kernel = np.array([0.15, 0.25, 0.35, 0.25, 0.15])
        smooth = np.convolve(raw, kernel, mode="same")
        # Taper perturbation to 0 at flat start and exact endpoints
        taper = np.clip((y_dense - y_min) / max(1e-6, (y_knots[-1] - y_min) * 0.12), 0.0, 1.0)
        taper_end = np.linspace(1.0, 0.0, n_pts)
        taper_end = np.clip(taper_end * 10.0, 0.0, 1.0)
        y_dense = y_dense + smooth * taper * taper_end
        y_dense = np.maximum.accumulate(np.clip(y_dense, y_min, y_max if y_max is not None else np.inf))
        y_dense[0] = y_knots[0]
        if y_max is not None and abs(y_knots[-1] - y_max) < 1e-6:
            y_dense[-1] = y_max
    return x_dense, y_dense


def _build_panel_a_data(rng):
    x_k = np.array([0.0, 0.04, 0.08, 0.12, 0.16, 0.20, 0.24, 0.28, 0.32, 0.36, 0.40, 0.44, 0.48, 0.52, 0.56, 0.60])
    specs = {
        "m3_x5": np.array([0, 0, 6, 17, 30, 48, 66, 86, 112, 146, 180, 224, 262, 315, 380, 453]),
        "m2_x5": np.array([0, 0, 5, 14, 24, 38, 56, 78, 102, 134, 168, 212, 256, 308, 368, 435]),
        "m3":    np.array([0, 0, 4, 15, 25, 42, 60, 82, 106, 138, 172, 214, 254, 304, 364, 432]),
        "m2":    np.array([0, 0, 4, 13, 22, 36, 52, 74, 96, 126, 158, 198, 242, 294, 354, 415]),
        "m1_x5": np.array([0, 0, 3, 10, 18, 29, 44, 60, 78, 98, 124, 156, 188, 226, 282, 348]),
        "m1":    np.array([0, 0, 3, 9, 16, 26, 40, 56, 72, 92, 114, 144, 176, 212, 262, 320]),
        "base":  np.array([0, 0, 2, 7, 15, 28, 43, 60, 76, 94, 116, 142, 172, 206, 258, 303]),
    }
    out = {}
    for key, y_k in specs.items():
        out[key] = _gen_monotone_curve(x_k, y_k, n_pts=240, noise_scale=3.2, rng=rng, y_min=0.0, y_max=470.0)
    return out


def _build_panel_b_data(rng):
    """Generate ~315 scatter points matching the exact triangular density and viridis gradient."""
    # Group 1: Main top-heavy cloud across TM-score 0.39..0.98, error 0.35..0.60
    n1 = 165
    x1 = rng.beta(1.9, 1.3, size=n1) * 0.59 + 0.39
    y1 = 0.60 - np.abs(rng.normal(0.0, 0.115, size=n1))
    y1 = np.clip(y1, 0.30, 0.60)
    # Identity correlates positively with x1, with noise
    c1 = 16.0 + 48.0 * np.clip((x1 - 0.39) / 0.59, 0.0, 1.0) + rng.normal(0.0, 15.0, size=n1)

    # Group 2: Mid-range scattered points (x 0.40..0.95, y 0.21..0.48)
    n2 = 95
    x2 = rng.uniform(0.40, 0.96, size=n2)
    y2 = rng.uniform(0.22, 0.48, size=n2)
    # Remove empty lower-left corner (x < 0.58 and y < 0.28)
    keep = ~((x2 < 0.57) & (y2 < 0.28))
    x2, y2 = x2[keep], y2[keep]
    c2 = 18.0 + 50.0 * np.clip((x2 - 0.40) / 0.58, 0.0, 1.0) + rng.normal(0.0, 17.0, size=len(x2))

    # Group 3: High TM-score tail reaching very low error (x 0.85..0.99, y 0.05..0.38)
    n3 = 52
    x3 = np.clip(rng.normal(0.925, 0.036, size=n3), 0.78, 0.99)
    y3 = rng.uniform(0.05, 0.38, size=n3)
    c3 = 72.0 + 25.0 * (1.0 - y3 / 0.45) + rng.normal(0.0, 12.0, size=n3)

    # Group 4: Small set of bright yellow high-identity outliers in upper-middle
    n4 = 12
    x4 = rng.uniform(0.40, 0.76, size=n4)
    y4 = rng.uniform(0.32, 0.60, size=n4)
    c4 = rng.uniform(86.0, 99.0, size=n4)

    x = np.concatenate([x1, x2, x3, x4])
    y = np.concatenate([y1, y2, y3, y4])
    c = np.clip(np.concatenate([c1, c2, c3, c4]), 10.0, 100.0)
    return x, y, c


def _build_panel_cde_data(rng):
    x_k = np.array([0.00, 0.06, 0.12, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.88, 0.95, 1.00])

    # Panel C: Crimson base curve is distinctly lowest; others grouped above
    c_specs = {
        "m3_x5": np.array([0, 0, 7, 13, 21, 30, 39, 53, 67, 84, 94, 99, 100]),
        "m2_x5": np.array([0, 0, 6, 12, 19, 27, 37, 49, 64, 80, 92, 99, 100]),
        "m3":    np.array([0, 0, 6, 12, 20, 29, 39, 51, 66, 82, 93, 99, 100]),
        "m2":    np.array([0, 0, 5, 10, 17, 25, 34, 46, 61, 78, 91, 98, 100]),
        "m1_x5": np.array([0, 0, 4, 10, 16, 22, 30, 42, 56, 75, 90, 98, 100]),
        "m1":    np.array([0, 0, 4, 9, 15, 21, 28, 39, 53, 71, 88, 97, 100]),
        "base":  np.array([0, 0, 1, 2, 7, 15, 25, 37, 49, 61, 73, 89, 100]),
    }

    # Panel D: Flat until ~0.2, then all rise steadily; crimson diverges low past 0.55
    d_specs = {
        "m3_x5": np.array([0, 0, 0, 2, 8, 19, 31, 44, 59, 75, 87, 96, 100]),
        "m2_x5": np.array([0, 0, 0, 2, 9, 20, 31, 43, 57, 73, 86, 95, 100]),
        "m3":    np.array([0, 0, 0, 2, 7, 17, 28, 41, 56, 72, 84, 94, 100]),
        "m2":    np.array([0, 0, 0, 1, 6, 16, 27, 39, 54, 70, 82, 93, 100]),
        "m1_x5": np.array([0, 0, 0, 1, 4, 10, 22, 36, 52, 70, 85, 96, 100]),
        "m1":    np.array([0, 0, 0, 1, 3, 9, 20, 33, 49, 67, 82, 94, 100]),
        "base":  np.array([0, 0, 0, 2, 9, 16, 24, 34, 46, 61, 76, 90, 100]),
    }

    # Panel E: Strongly concave up; crimson starts slightly above others in [0.3, 0.7]
    e_specs = {
        "m3_x5": np.array([0, 0, 0, 0.5, 2, 6, 11, 21, 36, 56, 79, 95, 100]),
        "m2_x5": np.array([0, 0, 0, 1, 3, 7, 14, 27, 43, 62, 83, 96, 100]),
        "m3":    np.array([0, 0, 0, 0.5, 2, 5, 10, 20, 34, 54, 77, 94, 100]),
        "m2":    np.array([0, 0, 0, 0.5, 2, 5, 9, 18, 32, 52, 76, 93, 100]),
        "m1_x5": np.array([0, 0, 0, 0, 1, 2, 6, 12, 24, 44, 70, 92, 100]),
        "m1":    np.array([0, 0, 0, 0, 1, 2, 7, 14, 28, 49, 73, 92, 100]),
        "base":  np.array([0, 0, 0, 1, 4, 9, 16, 25, 36, 48, 66, 86, 100]),
    }

    panels = {}
    for pname, specs in (("C", c_specs), ("D", d_specs), ("E", e_specs)):
        pd = {}
        for key, y_k in specs.items():
            pd[key] = _gen_monotone_curve(x_k, y_k, n_pts=200, noise_scale=1.1, rng=rng, y_min=0.0, y_max=100.0)
        panels[pname] = pd
    return panels


def _plot_curves(ax, data_dict, colors, lw_scale=1.0):
    order = [
        ("m1",    "--", 1.85, 2),
        ("m2",    "--", 1.85, 3),
        ("m3",    "--", 1.85, 4),
        ("base",  "-",  2.20, 5),
        ("m1_x5", "-",  2.15, 6),
        ("m2_x5", "-",  2.15, 7),
        ("m3_x5", "-",  2.25, 8),
    ]
    for key, ls, lw, z in order:
        x, y = data_dict[key]
        ax.plot(
            x,
            y,
            color=colors[key],
            linestyle=ls,
            linewidth=lw * lw_scale,
            solid_capstyle="round",
            dash_capstyle="round",
            zorder=z,
        )


def main():
    rng = np.random.default_rng(4209138)
    curves, bar_colors, cmap = _resolve_colors()

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Exact aspect ratio matching 2973x2358 (AR = 1.261)
    fig = plt.figure(figsize=(12.6, 10.0), facecolor="#FFFFFF")

    # Precise manual panel axes coordinates
    ax_a = fig.add_axes([0.068, 0.400, 0.427, 0.556])
    ax_b = fig.add_axes([0.576, 0.400, 0.326, 0.556])
    cax  = fig.add_axes([0.916, 0.590, 0.015, 0.145])

    ax_c = fig.add_axes([0.068, 0.072, 0.256, 0.250])
    ax_d = fig.add_axes([0.396, 0.072, 0.256, 0.250])
    ax_e = fig.add_axes([0.724, 0.072, 0.256, 0.250])

    # ── Panel A ──────────────────────────────────────────────────────────────
    _style_ggplot_bw(ax_a)
    data_a = _build_panel_a_data(rng)
    _plot_curves(ax_a, data_a, curves, lw_scale=1.05)

    ax_a.set_xlim(-0.025, 0.625)
    ax_a.set_ylim(-18, 472)
    ax_a.set_xticks([0.0, 0.2, 0.4, 0.6])
    ax_a.set_xticks([0.1, 0.3, 0.5], minor=True)
    ax_a.set_yticks([0, 100, 200, 300, 400])
    ax_a.set_yticks([50, 150, 250, 350, 450], minor=True)
    ax_a.set_xlabel("归一化误差平方和", fontsize=14.5, fontweight="bold", color="#111111", labelpad=7)
    ax_a.set_ylabel("测试样本数", fontsize=14.5, fontweight="bold", color="#111111", labelpad=8)

    # Custom top legend inside Panel A (no frame, matches reference layout)
    y_r1 = 0.942
    y_r2 = 0.897
    y_r3 = 0.835
    ax_a.text(0.030, y_r1, "联合框架", transform=ax_a.transAxes, fontsize=12.5,
              fontweight="bold", va="center", ha="left", color="#111111", zorder=12)

    leg_items_r1 = [
        (0.212, "m1",    "--", "M1"),
        (0.415, "m2",    "--", "M2"),
        (0.625, "m3",    "--", "M3"),
    ]
    leg_items_r2 = [
        (0.212, "m1_x5", "-",  "M1(x5)"),
        (0.415, "m2_x5", "-",  "M2(x5)"),
        (0.625, "m3_x5", "-",  "M3(x5)"),
    ]
    for x0, key, ls, lbl in leg_items_r1:
        ax_a.plot([x0, x0 + 0.038], [y_r1, y_r1], transform=ax_a.transAxes,
                  color=curves[key], linestyle=ls, linewidth=2.3, zorder=12, clip_on=False)
        ax_a.text(x0 + 0.048, y_r1, lbl, transform=ax_a.transAxes,
                  fontsize=12.0, va="center", ha="left", color="#111111", zorder=12)
    for x0, key, ls, lbl in leg_items_r2:
        ax_a.plot([x0, x0 + 0.038], [y_r2, y_r2], transform=ax_a.transAxes,
                  color=curves[key], linestyle=ls, linewidth=2.5, zorder=12, clip_on=False)
        ax_a.text(x0 + 0.048, y_r2, lbl, transform=ax_a.transAxes,
                  fontsize=12.0, va="center", ha="left", color="#111111", zorder=12)

    # Row 3: baseline label with short crimson solid bar right next to it
    ax_a.text(0.030, y_r3, "模态基准分析", transform=ax_a.transAxes, fontsize=12.5,
              fontweight="bold", va="center", ha="left", color="#111111", zorder=12)
    ax_a.plot([0.280, 0.318], [y_r3, y_r3], transform=ax_a.transAxes,
              color=curves["base"], linestyle="-", linewidth=2.6, zorder=12)

    # Inset stacked bar chart inside Panel A
    ax_in = ax_a.inset_axes([0.112, 0.278, 0.295, 0.388], zorder=10)
    ax_in.set_facecolor("#FFFFFF")
    for side in ("top", "right"):
        ax_in.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax_in.spines[side].set_edgecolor("#CCCCCC")
        ax_in.spines[side].set_linewidth(0.8)

    bar_x = np.arange(4)
    bw = 0.86
    acc = np.array([53, 60, 58, 74], dtype=float)
    ina = np.array([15, 11, 19, 18], dtype=float)
    sev = np.array([32, 29, 23, 8], dtype=float)

    ax_in.bar(bar_x, acc, width=bw, color=bar_colors["accept"], edgecolor="none", zorder=3)
    ax_in.bar(bar_x, ina, width=bw, bottom=acc, color=bar_colors["inacc"], edgecolor="none", zorder=3)
    ax_in.bar(bar_x, sev, width=bw, bottom=acc + ina, color=bar_colors["severe"], edgecolor="none", zorder=3)

    # Two-color comparison swatch bar under each stacked bar
    pairs = [
        (curves["m1_x5"], curves["base"]),
        (curves["base"],  curves["m1_x5"]),
        (curves["m3_x5"], curves["base"]),
        (curves["base"],  curves["m3_x5"]),
    ]
    sw_h = 8.2
    sw_y = -11.2
    for i, (cl, cr) in enumerate(pairs):
        ax_in.add_patch(Rectangle((i - bw / 2, sw_y), bw / 2, sw_h, facecolor=cl,
                                  edgecolor="none", clip_on=False, zorder=4))
        ax_in.add_patch(Rectangle((i, sw_y), bw / 2, sw_h, facecolor=cr,
                                  edgecolor="none", clip_on=False, zorder=4))

    ax_in.set_xlim(-0.56, 3.56)
    ax_in.set_ylim(-12.5, 102)
    ax_in.set_xticks([])
    ax_in.set_yticks([0, 25, 50, 75, 100])
    ax_in.tick_params(axis="y", labelsize=8.5, colors="#4D4D4D", length=2.5, width=0.7, pad=3)
    ax_in.set_ylabel("样本数", fontsize=11.0, color="#111111", labelpad=3)
    ax_in.set_title("前 100 个 样本", fontsize=12.0, fontweight="bold", color="#111111", pad=6)

    # Clean callout ticks & labels on right side of inset
    callouts = [
        (96.0, "严重偏差"),
        (83.0, "较大偏差"),
        (37.0, "可接受"),
    ]
    for cy, clbl in callouts:
        ax_in.plot([3.46, 3.84], [cy, cy], color="#222222", linewidth=0.95, clip_on=False, zorder=6)
        ax_in.text(3.96, cy, clbl, va="center", ha="left", fontsize=10.5,
                   color="#111111", clip_on=False, zorder=6)

    # ── Panel B ──────────────────────────────────────────────────────────────
    _style_ggplot_bw(ax_b)
    bx, by, bc = _build_panel_b_data(rng)
    sc = ax_b.scatter(
        bx, by, c=bc, cmap=cmap, vmin=10, vmax=100,
        s=22, alpha=0.96, edgecolors="none", zorder=4
    )
    ax_b.set_xlim(0.365, 1.015)
    ax_b.set_ylim(0.032, 0.618)
    ax_b.set_xticks([0.4, 0.6, 0.8, 1.0])
    ax_b.set_xticks([0.5, 0.7, 0.9], minor=True)
    ax_b.set_yticks([0.2, 0.4, 0.6])
    ax_b.set_yticks([0.1, 0.3, 0.5], minor=True)
    ax_b.set_xlabel("结构匹配分", fontsize=14.5, fontweight="bold", color="#111111", labelpad=7)
    ax_b.set_ylabel("归一化误差平方和", fontsize=14.5, fontweight="bold", color="#111111", labelpad=8)

    # Compact colorbar on right of Panel B
    cb = fig.colorbar(sc, cax=cax)
    cb.outline.set_visible(False)
    cb.set_ticks([25, 50, 75])
    cb.ax.tick_params(labelsize=9.8, colors="#333333", length=2.5, width=0.7, pad=3)
    cax.set_title("特征一致性\n(%)", fontsize=10.2, color="#111111", loc="left", pad=8)

    # ── Panels C, D, E ───────────────────────────────────────────────────────
    cde_data = _build_panel_cde_data(rng)
    for ax, label in ((ax_c, "C"), (ax_d, "D"), (ax_e, "E")):
        _style_ggplot_bw(ax)
        _plot_curves(ax, cde_data[label], curves, lw_scale=0.98)
        ax.set_xlim(-0.045, 1.045)
        ax.set_ylim(-4.5, 104.5)
        ax.set_xticks([0.00, 0.25, 0.50, 0.75, 1.00])
        ax.set_xticks([0.125, 0.375, 0.625, 0.875], minor=True)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.set_yticks([12.5, 37.5, 62.5, 87.5], minor=True)
        ax.set_xlabel("归一化误差平方和", fontsize=13.5, fontweight="bold", color="#111111", labelpad=6)
        ax.set_ylabel("测试样本占比 (%)", fontsize=13.5, fontweight="bold", color="#111111", labelpad=6)

    # ── Panel Letters (A–E) ──────────────────────────────────────────────────
    panel_labels = [
        (0.010, 0.972, "A"),
        (0.514, 0.972, "B"),
        (0.010, 0.311, "C"),
        (0.338, 0.311, "D"),
        (0.666, 0.311, "E"),
    ]
    for lx, ly, ch in panel_labels:
        fig.text(lx, ly, ch, fontsize=18.5, fontweight="bold", color="#111111",
                 ha="left", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
