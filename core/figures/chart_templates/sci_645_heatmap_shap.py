# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle
import numpy as np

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


def _resolve_colors_and_cmap():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        bar_color = cmap(0.28)
        return cmap, bar_color

    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) >= 3:
            stops = pal[: min(5, len(pal))]
        elif len(pal) == 2:
            stops = [pal[0], pal[1]]
        else:
            stops = ["#FDD73F", "#F4A968", "#D76B83", "#A5498E", "#613D99"]
        cmap = LinearSegmentedColormap.from_list("custom_shap", stops, N=256)
        bar_color = pal[0]
        return cmap, bar_color

    # Exact reference colormap: bright yellow -> peach/orange -> coral/rose -> magenta -> deep purple
    default_stops = [
        (0.00, "#FCD43B"),
        (0.22, "#F3A96A"),
        (0.45, "#DB6F84"),
        (0.72, "#A64693"),
        (1.00, "#623D9A"),
    ]
    cmap = LinearSegmentedColormap.from_list("ref_shap", default_stops, N=256)
    bar_color = "#3E3E40"
    return cmap, bar_color


def _compact_beeswarm_y(x_vals, row_y, rng, bin_width=0.14, max_half_h=0.31, tight_std=0.025):
    """Compact symmetric vertical stacking matching reference SHAP beeswarm density."""
    n = len(x_vals)
    y_out = np.full(n, float(row_y), dtype=float)
    if n == 0:
        return y_out

    edges = np.arange(x_vals.min() - bin_width, x_vals.max() + 2 * bin_width, bin_width)
    bin_idx = np.digitize(x_vals, edges) - 1
    counts = {}
    for b in bin_idx:
        counts[b] = counts.get(b, 0) + 1
    max_c = max(counts.values()) if counts else 1

    # Allocate points symmetrically within each x-bin
    bin_members = {}
    for idx, b in enumerate(bin_idx):
        bin_members.setdefault(b, []).append(idx)

    for b, members in bin_members.items():
        m = len(members)
        if m <= 3:
            spread = min(0.02 * (m - 1), 0.04)
            offsets = np.linspace(-spread, spread, m) if m > 1 else np.array([0.0])
            offsets += rng.normal(0.0, tight_std * 0.35, size=m)
        else:
            frac = min(1.0, (m / max(10.0, max_c)) ** 0.72)
            half_h = max(0.04, max_half_h * frac)
            offsets = np.linspace(-half_h, half_h, m)
            offsets += rng.normal(0.0, tight_std * 0.4, size=m)
            offsets = np.clip(offsets, -max_half_h, max_half_h)
        rng.shuffle(offsets)
        for idx, off in zip(members, offsets):
            y_out[idx] = row_y + off

    return y_out


def _synthesize_shap_data():
    rng = np.random.default_rng(20260411)

    # Bottom (0) to Top (9)
    features = [
        "特征类别：辅助项",
        "特征类别：主效应",
        "全局特征占比",
        "特征类别：核心簇",
        "间隔区段计数",
        "首端区段特征占比",
        "末端区段特征占比",
        "分段切分比例",
        "序列有效长度",
        "内外域信号分布比",
    ]

    # Exact bar lengths matching reference (0.0 .. 0.6)
    bar_vals = np.array([0.004, 0.011, 0.016, 0.046, 0.088, 0.158, 0.278, 0.432, 0.502, 0.578])

    data = []

    # 0: 特征类别：辅助项 (very tight pill at 0, mostly yellow, tiny purple speck on right)
    n0 = 260
    x0 = np.concatenate([
        rng.normal(-0.02, 0.035, n0 - 8),
        rng.uniform(0.04, 0.14, 8),
    ])
    c0 = np.concatenate([
        rng.uniform(0.00, 0.08, n0 - 8),
        rng.uniform(0.85, 1.00, 8),
    ])
    data.append((x0, c0, 0.14, 0.28))

    # 1: 特征类别：主效应 (very tight pill at 0, mostly yellow, thin purple edge on right)
    n1 = 260
    x1 = np.concatenate([
        rng.normal(-0.03, 0.04, n1 - 14),
        rng.uniform(0.02, 0.09, 14),
    ])
    c1 = np.concatenate([
        rng.uniform(0.00, 0.08, n1 - 14),
        rng.uniform(0.82, 1.00, 14),
    ])
    data.append((x1, c1, 0.14, 0.29))

    # 2: 全局特征占比 (tight rose/coral/orange pill near 0 + one isolated peach outlier at ~0.88)
    n2 = 240
    x2 = np.concatenate([
        rng.normal(0.01, 0.06, n2 - 1),
        np.array([0.88]),
    ])
    c2 = np.concatenate([
        np.clip(rng.normal(0.45, 0.14, n2 - 1), 0.15, 0.80),
        np.array([0.22]),
    ])
    data.append((x2, c2, 0.14, 0.27))

    # 3: 特征类别：核心簇 (binary: majority yellow pill at 0 with short right tail; sparse purple outliers left)
    n3_maj = 280
    x3_maj = np.concatenate([
        rng.normal(0.01, 0.055, n3_maj - 28),
        rng.uniform(0.05, 0.56, 28),
    ])
    c3_maj = rng.uniform(0.00, 0.06, n3_maj)
    x3_min = np.array([-4.42, -4.18, -3.40, -3.22, -3.02, -2.85, -2.72, -2.56, -2.50, -2.10])
    x3_min += rng.normal(0.0, 0.015, size=len(x3_min))
    c3_min = rng.uniform(0.88, 1.00, size=len(x3_min))
    x3 = np.concatenate([x3_maj, x3_min])
    c3 = np.concatenate([c3_maj, c3_min])
    data.append((x3, c3, 0.16, 0.30))

    # 4: 间隔区段计数 (almost all golden yellow, left stretch to -0.68, bulge around 0)
    n4 = 240
    x4 = np.concatenate([
        rng.uniform(-0.68, -0.05, 65),
        rng.normal(0.01, 0.08, n4 - 65),
    ])
    c4 = np.clip(rng.normal(0.05, 0.04, n4), 0.0, 0.20)
    data.append((x4, c4, 0.16, 0.29))

    # 5: 首端区段特征占比 (peach bulge around -0.2..0.15, purple tail extending to +1.35 + outlier +1.76)
    n5 = 250
    x5_core = rng.normal(-0.08, 0.11, 145)
    c5_core = np.clip(0.32 + 0.35 * (x5_core + 0.25) + rng.normal(0, 0.08, 145), 0.10, 0.55)
    x5_tail = rng.uniform(0.08, 1.38, 104)
    c5_tail = np.clip(0.55 + 0.38 * (x5_tail / 1.38) + rng.normal(0, 0.05, 104), 0.45, 0.98)
    x5 = np.concatenate([x5_core, x5_tail, np.array([1.76])])
    c5 = np.concatenate([c5_core, c5_tail, np.array([0.88])])
    data.append((x5, c5, 0.16, 0.27))

    # 6: 末端区段特征占比 (orange-yellow band from -2.50 to 0.0, coral/magenta bulge at 0..0.38)
    n6 = 260
    x6_neg = np.concatenate([
        np.linspace(-2.48, -0.05, 130),
        rng.uniform(-2.1, -0.05, 30),
    ])
    c6_neg = np.clip(0.20 + 0.34 * ((x6_neg + 2.48) / 2.48) + rng.normal(0, 0.035, len(x6_neg)), 0.12, 0.58)
    x6_pos = rng.normal(0.10, 0.11, 100)
    x6_pos = np.clip(x6_pos, -0.15, 0.42)
    c6_pos = np.clip(0.50 + 0.26 * (x6_pos / 0.42) + rng.normal(0, 0.06, 100), 0.34, 0.85)
    x6 = np.concatenate([x6_neg, x6_pos])
    c6 = np.concatenate([c6_neg, c6_pos])
    data.append((x6, c6, 0.18, 0.13))

    # 7: 分段切分比例 (REVERSED! deep purple left -1.96..0, golden yellow right 0..1.62)
    n7 = 260
    x7_neg = np.concatenate([
        np.linspace(-1.95, -0.08, 65),
        rng.uniform(-1.70, -0.05, 35),
    ])
    c7_neg = np.clip(0.96 - 0.12 * ((x7_neg + 1.95) / 1.95) + rng.normal(0, 0.04, len(x7_neg)), 0.74, 1.0)
    x7_pos = np.concatenate([
        np.linspace(0.00, 1.62, 110),
        rng.uniform(0.05, 1.35, 50),
    ])
    c7_pos = np.clip(0.02 + 0.06 * (1.0 - x7_pos / 1.62) + rng.normal(0, 0.02, len(x7_pos)), 0.0, 0.15)
    x7 = np.concatenate([x7_neg, x7_pos])
    c7 = np.concatenate([c7_neg, c7_pos])
    data.append((x7, c7, 0.20, 0.065))

    # 8: 序列有效长度 (smooth band -1.32 to +2.10, coral/peach -> rose -> magenta -> purple)
    n8 = 280
    x8 = np.concatenate([
        np.linspace(-1.32, 2.08, 180),
        rng.uniform(-1.10, 1.95, 100),
    ])
    x8 += rng.normal(0.0, 0.035, size=len(x8))
    x8 = np.clip(x8, -1.35, 2.12)
    c8 = np.clip(0.28 + 0.66 * ((x8 + 1.35) / 3.47) + rng.normal(0, 0.035, len(x8)), 0.16, 0.98)
    data.append((x8, c8, 0.20, 0.060))

    # 9: 内外域信号分布比 (wide smooth band -4.18 to +1.42, peach/coral -> rose -> magenta -> purple)
    n9 = 320
    x9 = np.concatenate([
        np.linspace(-4.18, 1.42, 210),
        rng.uniform(-3.80, 1.35, 110),
    ])
    x9 += rng.normal(0.0, 0.04, size=len(x9))
    x9 = np.clip(x9, -4.22, 1.45)
    c9 = np.clip(0.26 + 0.72 * ((x9 + 4.22) / 5.67) + rng.normal(0, 0.035, len(x9)), 0.16, 0.98)
    data.append((x9, c9, 0.20, 0.055))

    return features, bar_vals, data, rng


def build_figure():
    cmap, bar_color = _resolve_colors_and_cmap()
    features, bar_vals, data, rng = _synthesize_shap_data()

    # Exact reference aspect ratio: 1783 / 1151 = 1.549
    fig = plt.figure(figsize=(9.30, 6.00), facecolor="#FFFFFF")

    # Invisible full-canvas anchor to lock bbox_inches="tight" aspect ratio exactly
    anchor = Rectangle(
        (0.002, 0.002),
        0.996,
        0.996,
        transform=fig.transFigure,
        fill=False,
        edgecolor="#FFFFFF",
        linewidth=0.6,
        zorder=-10,
    )
    fig.patches.append(anchor)

    # Panel positions carefully matched to reference layout
    # Left beeswarm axes
    ax_l = fig.add_axes([0.415, 0.215, 0.330, 0.585])
    # Right mean |SHAP| bar axes
    ax_r = fig.add_axes([0.828, 0.215, 0.112, 0.585])

    ax_l.set_facecolor("#FFFFFF")
    ax_r.set_facecolor("#FFFFFF")

    ink = "#1E1E20"

    # Zero vertical reference line on left panel
    ax_l.axvline(0.0, color=ink, linewidth=1.65, zorder=1)

    # Plot beeswarm points
    norm = Normalize(vmin=0.0, vmax=1.0)
    for row_idx, (x_vals, c_vals, bw, max_hh) in enumerate(data):
        # Sort slightly by color variation so gradient transitions look smooth and rich
        order = rng.permutation(len(x_vals))
        xv = x_vals[order]
        cv = c_vals[order]
        yv = _compact_beeswarm_y(xv, row_idx, rng, bin_width=bw, max_half_h=max_hh)
        ax_l.scatter(
            xv,
            yv,
            c=cv,
            cmap=cmap,
            norm=norm,
            s=46,
            alpha=0.72,
            edgecolors="none",
            linewidths=0.0,
            zorder=3,
        )

    # Left axes styling
    ax_l.set_xlim(-5.30, 5.30)
    ax_l.set_ylim(-0.62, 9.65)
    ax_l.set_xticks([-5.0, -2.5, 0.0, 2.5, 5.0])
    ax_l.set_xticklabels(["−5.0", "−2.5", "0.0", "2.5", "5.0"], fontsize=14.0, color=ink)
    ax_l.set_yticks(np.arange(len(features)))
    ax_l.set_yticklabels(features, fontsize=14.5, color=ink)
    ax_l.tick_params(axis="y", length=0, pad=10)
    ax_l.tick_params(axis="x", length=5.5, width=1.15, direction="out", color=ink, pad=6)

    for sp in ("top", "right", "left"):
        ax_l.spines[sp].set_visible(False)
    ax_l.spines["bottom"].set_color(ink)
    ax_l.spines["bottom"].set_linewidth(1.15)
    ax_l.spines["bottom"].set_bounds(-5.30, 5.30)

    ax_l.set_xlabel("SHAP 值\n（对模型输出的影响）", fontsize=14.5, color=ink, labelpad=10, linespacing=1.25)

    # Embedded horizontal colorbar in bottom-right empty space of left panel
    cax = fig.add_axes([0.654, 0.258, 0.084, 0.044])
    grad = np.linspace(0.0, 1.0, 256).reshape(1, -1)
    cax.imshow(grad, aspect="auto", cmap=cmap, norm=norm, origin="lower")
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_visible(True)
        sp.set_color(ink)
        sp.set_linewidth(1.1)

    cax.text(
        0.5,
        1.25,
        "特征\n数值",
        transform=cax.transAxes,
        ha="center",
        va="bottom",
        fontsize=12.5,
        color=ink,
        linespacing=1.15,
    )
    cax.text(
        0.0,
        -0.25,
        "低",
        transform=cax.transAxes,
        ha="center",
        va="top",
        fontsize=12.5,
        color=ink,
    )
    cax.text(
        1.0,
        -0.25,
        "高",
        transform=cax.transAxes,
        ha="center",
        va="top",
        fontsize=12.5,
        color=ink,
    )

    # Right bar chart panel
    y_pos = np.arange(len(features))
    ax_r.barh(y_pos, bar_vals, height=0.56, color=bar_color, edgecolor="none", zorder=2)

    ax_r.set_xlim(-0.032, 0.615)
    ax_r.set_ylim(-0.62, 9.65)
    ax_r.set_xticks([0.0, 0.3, 0.6])
    ax_r.set_xticklabels(["0.0", "0.3", "0.6"], fontsize=14.0, color=ink)
    ax_r.set_yticks([])
    ax_r.tick_params(axis="x", length=5.5, width=1.15, direction="out", color=ink, pad=6)

    for sp in ("top", "right"):
        ax_r.spines[sp].set_visible(False)
    ax_r.spines["left"].set_color(ink)
    ax_r.spines["left"].set_linewidth(1.15)
    ax_r.spines["bottom"].set_color(ink)
    ax_r.spines["bottom"].set_linewidth(1.15)

    ax_r.set_xlabel("平均\nSHAP 值", fontsize=14.5, color=ink, labelpad=10, linespacing=1.25)

    # Outer figure labels matching reference typography & placement
    fig.text(
        0.040,
        0.905,
        "G",
        fontsize=20.0,
        fontweight="bold",
        color=ink,
        ha="left",
        va="center",
    )
    fig.text(
        0.505,
        0.890,
        "与系统响应关联的特征\nSHAP 重要性评估",
        fontsize=18.5,
        color=ink,
        ha="center",
        va="center",
        linespacing=1.28,
    )
    fig.text(
        0.132,
        0.508,
        "特征变量",
        fontsize=15.0,
        color=ink,
        ha="center",
        va="center",
        rotation=90,
    )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.0)
    plt.close(fig)


if __name__ == "__main__":
    main()
