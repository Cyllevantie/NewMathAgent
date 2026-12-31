import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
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


def _resolve_group_colors():
    default_colors = ["#F1CB4E", "#CD6D6A", "#6D96C4", "#A8C970"]
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if pal:
            return [pal[i % len(pal)] for i in range(4)]
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return [cmap(v) for v in (0.15, 0.38, 0.62, 0.85)]
    return default_colors


def _sample_mixture(rng, components, n=320, y_min=None, y_max=None):
    weights = np.array([c[0] for c in components], dtype=float)
    weights /= weights.sum()
    counts = rng.multinomial(n, weights)
    parts = [rng.normal(mu, sd, size=cnt) for (_, mu, sd), cnt in zip(components, counts) if cnt > 0]
    vals = np.concatenate(parts)
    if y_min is not None:
        vals = np.maximum(vals, y_min)
    if y_max is not None:
        vals = np.minimum(vals, y_max)
    return vals


def _draw_violin(ax, x_pos, data, color, bw_adjust=1.0, max_hw=0.43, edge_color="#2B2B2B",
                 lw=0.95, y_clip_lo=None, y_clip_hi=None, dot_override=None, bar_override=None):
    lo = float(np.min(data)) if y_clip_lo is None else y_clip_lo
    hi = float(np.max(data)) if y_clip_hi is None else y_clip_hi
    kde = gaussian_kde(data)
    kde.set_bandwidth(bw_method=kde.factor * bw_adjust)
    ys = np.linspace(lo, hi, 260)
    dens = kde(ys)
    # Taper tips smoothly to zero at exact trimmed extremes
    edge_taper = np.ones_like(ys)
    n_tap = 8
    edge_taper[:n_tap] = np.linspace(0.0, 1.0, n_tap)
    edge_taper[-n_tap:] = np.linspace(1.0, 0.0, n_tap)
    dens = dens * edge_taper
    if hi > 4.0:
        # Reduce the influence of rare high values in the long upper tails.
        dens *= 0.18 + 0.82 / (1 + np.exp(2.8 * (ys - 2.0)))
    if dens.max() > 0:
        half_w = dens / dens.max() * max_hw
    else:
        half_w = np.zeros_like(ys)

    ax.fill_betweenx(
        ys,
        x_pos - half_w,
        x_pos + half_w,
        facecolor=color,
        edgecolor=edge_color,
        linewidth=lw,
        zorder=3,
    )

    if dot_override is not None and bar_override is not None:
        center = dot_override
        b_lo, b_hi = bar_override
    else:
        center = float(np.mean(data))
        sd = float(np.std(data))
        b_lo, b_hi = center - sd, center + sd

    ax.plot([x_pos, x_pos], [b_lo, b_hi], color="#141414", linewidth=1.25, solid_capstyle="round", zorder=4)
    ax.scatter([x_pos], [center], s=68, facecolor="#141414", edgecolor="#141414", linewidths=0.4, zorder=5)


# Each panel specification:
# title, yticks, yticklabels, ylim, bw_adjust, list of 4 group dicts
PANELS = [
    {
        "title": r"系统内异质性 (不显著)",
        "yticks": [-2, 0, 2, 4],
        "yticklabels": ["-2", "0", "2", "4"],
        "ylim": (-3.0, 4.35),
        "bw": 0.92,
        "groups": [
            {"comps": [(0.48, -0.65, 0.55), (0.38, 1.05, 0.58), (0.14, 0.15, 0.72)], "lo": -2.15, "hi": 3.05, "dot": 0.06, "bar": (-0.85, 0.98)},
            {"comps": [(0.44, -0.58, 0.58), (0.36, 0.95, 0.62), (0.20, 0.20, 0.75)], "lo": -2.05, "hi": 3.00, "dot": 0.10, "bar": (-0.86, 1.02)},
            {"comps": [(0.52, -0.78, 0.50), (0.26, 0.25, 0.56), (0.18, 1.25, 0.60), (0.04, 2.55, 0.30)], "lo": -2.05, "hi": 3.20, "dot": -0.18, "bar": (-1.00, 0.74)},
            {"comps": [(0.45, -0.50, 0.58), (0.35, 0.65, 0.62), (0.14, 1.55, 0.55), (0.06, 2.75, 0.35)], "lo": -2.15, "hi": 3.65, "dot": 0.12, "bar": (-0.84, 1.12)},
        ],
    },
    {
        "title": r"信号 $\gamma$ 评分 (*)",
        "yticks": [0, 3, 6],
        "yticklabels": ["0", "3", "6"],
        "ylim": (-2.9, 8.65),
        "bw": 0.78,
        "groups": [
            {"comps": [(0.62, -0.55, 0.40), (0.26, 0.45, 0.52), (0.12, 1.55, 0.55)], "lo": -1.55, "hi": 3.05, "dot": -0.18, "bar": (-0.85, 0.52)},
            {"comps": [(0.56, -0.52, 0.42), (0.30, 0.52, 0.58), (0.11, 1.65, 0.52), (0.03, 2.65, 0.30)], "lo": -1.55, "hi": 3.55, "dot": -0.02, "bar": (-0.82, 0.78)},
            {"comps": [(0.52, -0.55, 0.44), (0.30, 0.45, 0.62), (0.12, 1.75, 0.58), (0.04, 3.25, 0.42), (0.02, 4.75, 0.32)], "lo": -1.55, "hi": 5.55, "dot": -0.02, "bar": (-0.86, 0.80)},
            {"comps": [(0.48, -0.35, 0.48), (0.28, 0.65, 0.68), (0.13, 1.85, 0.62), (0.05, 3.30, 0.48), (0.03, 5.10, 0.45), (0.03, 7.15, 0.30)], "lo": -1.65, "hi": 7.85, "dot": 0.22, "bar": (-0.75, 1.15)},
        ],
    },
    {
        "title": r"结构失衡评分 (不显著)",
        "yticks": [-2, 0, 2],
        "yticklabels": ["-2", "0", "2"],
        "ylim": (-3.45, 3.55),
        "bw": 0.90,
        "groups": [
            {"comps": [(0.44, -0.68, 0.58), (0.42, 0.78, 0.58), (0.14, 0.15, 0.70)], "lo": -2.55, "hi": 3.05, "dot": 0.18, "bar": (-0.95, 1.05)},
            {"comps": [(0.46, -0.55, 0.62), (0.40, 0.62, 0.58), (0.14, 0.05, 0.75)], "lo": -2.65, "hi": 2.75, "dot": 0.00, "bar": (-0.98, 0.95)},
            {"comps": [(0.48, -0.45, 0.62), (0.38, 0.55, 0.58), (0.14, 1.35, 0.55)], "lo": -2.65, "hi": 3.00, "dot": -0.04, "bar": (-1.00, 0.92)},
            {"comps": [(0.50, -0.72, 0.56), (0.38, 0.62, 0.60), (0.12, 1.45, 0.52)], "lo": -2.65, "hi": 3.10, "dot": -0.14, "bar": (-1.02, 0.85)},
        ],
    },
    {
        "title": r"复合指数评分 (**)",
        "yticks": [-2.5, 0.0, 2.5, 5.0, 7.5],
        "yticklabels": ["-2.5", "0.0", "2.5", "5.0", "7.5"],
        "ylim": (-3.05, 8.25),
        "bw": 0.78,
        "groups": [
            {"comps": [(0.66, -0.68, 0.44), (0.24, 0.45, 0.58), (0.10, 1.65, 0.50)], "lo": -2.05, "hi": 3.05, "dot": -0.28, "bar": (-1.02, 0.48)},
            {"comps": [(0.60, -0.58, 0.48), (0.26, 0.62, 0.64), (0.10, 1.85, 0.56), (0.04, 3.10, 0.42)], "lo": -2.05, "hi": 4.10, "dot": -0.08, "bar": (-0.98, 0.78)},
            {"comps": [(0.58, -0.55, 0.50), (0.26, 0.68, 0.65), (0.10, 2.00, 0.60), (0.04, 3.35, 0.42), (0.02, 4.45, 0.30)], "lo": -2.05, "hi": 5.05, "dot": -0.08, "bar": (-0.96, 0.82)},
            {"comps": [(0.50, -0.45, 0.55), (0.28, 0.75, 0.72), (0.12, 2.05, 0.65), (0.04, 3.85, 0.48), (0.03, 5.85, 0.45), (0.03, 7.15, 0.32)], "lo": -2.15, "hi": 8.05, "dot": 0.25, "bar": (-0.85, 1.32)},
        ],
    },
    {
        "title": r"稳定性指数 (不显著)",
        "yticks": [0, 5, 10],
        "yticklabels": ["0", "5", "10"],
        "ylim": (-3.55, 10.15),
        "bw": 0.72,
        "groups": [
            {"comps": [(0.68, -0.25, 0.48), (0.25, 0.75, 0.55), (0.07, 1.95, 0.42)], "lo": -1.75, "hi": 2.85, "dot": -0.15, "bar": (-0.82, 0.58)},
            {"comps": [(0.62, -0.25, 0.52), (0.24, 0.85, 0.62), (0.06, 2.35, 0.60), (0.02, 4.30, 0.55), (0.02, 6.20, 0.45), (0.04, 8.20, 0.40)], "lo": -1.95, "hi": 9.75, "dot": 0.02, "bar": (-0.88, 0.74)},
            {"comps": [(0.66, -0.20, 0.48), (0.26, 0.80, 0.55), (0.08, 1.95, 0.40)], "lo": -1.85, "hi": 2.90, "dot": -0.05, "bar": (-0.82, 0.62)},
            {"comps": [(0.64, -0.22, 0.50), (0.24, 0.78, 0.58), (0.07, 2.15, 0.58), (0.03, 3.85, 0.45), (0.02, 5.15, 0.32)], "lo": -1.95, "hi": 6.00, "dot": 0.00, "bar": (-0.82, 0.76)},
        ],
    },
    {
        "title": r"聚集结构评分 (*)",
        "yticks": [0.0, 2.5, 5.0, 7.5],
        "yticklabels": ["0.0", "2.5", "5.0", "7.5"],
        "ylim": (-2.4, 8.55),
        "bw": 0.68,
        "groups": [
            {"comps": [(0.64, -0.42, 0.38), (0.24, 0.52, 0.52), (0.09, 1.65, 0.48), (0.03, 2.65, 0.28)], "lo": -1.55, "hi": 3.25, "dot": -0.18, "bar": (-0.82, 0.48)},
            {"comps": [(0.60, -0.38, 0.40), (0.24, 0.58, 0.55), (0.10, 1.85, 0.52), (0.04, 3.25, 0.45), (0.02, 4.55, 0.30)], "lo": -1.55, "hi": 5.30, "dot": -0.10, "bar": (-0.82, 0.62)},
            {"comps": [(0.56, -0.35, 0.42), (0.26, 0.62, 0.58), (0.10, 1.95, 0.55), (0.04, 3.65, 0.52), (0.02, 5.60, 0.45), (0.02, 7.45, 0.35)], "lo": -1.55, "hi": 8.20, "dot": 0.00, "bar": (-0.86, 0.82)},
            {"comps": [(0.54, -0.30, 0.44), (0.26, 0.65, 0.56), (0.10, 1.90, 0.48), (0.06, 3.25, 0.38), (0.04, 4.55, 0.32)], "lo": -1.55, "hi": 5.40, "dot": 0.16, "bar": (-0.78, 1.02)},
        ],
    },
    {
        "title": r"局部扰动载荷 (*)",
        "yticks": [0.0, 2.5, 5.0],
        "yticklabels": ["0.0", "2.5", "5.0"],
        "ylim": (-2.45, 7.15),
        "bw": 0.64,
        "groups": [
            {"comps": [(0.58, -0.42, 0.34), (0.22, 0.72, 0.48), (0.10, 2.15, 0.45), (0.05, 3.70, 0.42), (0.05, 5.55, 0.36)], "lo": -1.45, "hi": 6.45, "dot": 0.22, "bar": (-0.68, 1.32)},
            {"comps": [(0.62, -0.40, 0.36), (0.22, 0.68, 0.50), (0.08, 2.05, 0.45), (0.04, 3.65, 0.42), (0.04, 5.45, 0.35)], "lo": -1.45, "hi": 6.35, "dot": 0.15, "bar": (-0.68, 1.15)},
            {"comps": [(0.72, -0.45, 0.32), (0.18, 0.55, 0.46), (0.06, 1.85, 0.44), (0.04, 3.55, 0.38)], "lo": -1.45, "hi": 4.55, "dot": -0.15, "bar": (-0.72, 0.62)},
            {"comps": [(0.66, -0.42, 0.34), (0.20, 0.65, 0.48), (0.08, 2.15, 0.44), (0.04, 3.65, 0.38), (0.02, 4.95, 0.28)], "lo": -1.45, "hi": 5.55, "dot": 0.02, "bar": (-0.68, 0.92)},
        ],
    },
    {
        "title": r"介质耦合评分 (**)",
        "yticks": [-2.5, 0.0, 2.5, 5.0, 7.5],
        "yticklabels": ["-2.5", "0.0", "2.5", "5.0", "7.5"],
        "ylim": (-2.55, 9.9),
        "bw": 0.66,
        "groups": [
            {"comps": [(0.60, -0.45, 0.38), (0.26, 0.65, 0.55), (0.10, 1.95, 0.52), (0.04, 3.35, 0.38)], "lo": -1.85, "hi": 4.15, "dot": 0.05, "bar": (-0.78, 0.92)},
            {"comps": [(0.54, -0.48, 0.42), (0.24, 0.72, 0.58), (0.11, 2.35, 0.48), (0.05, 4.30, 0.45), (0.03, 6.45, 0.42), (0.03, 8.35, 0.36)], "lo": -1.85, "hi": 9.35, "dot": 0.22, "bar": (-0.78, 1.28)},
            {"comps": [(0.72, -0.52, 0.36), (0.18, 0.52, 0.48), (0.06, 1.95, 0.48), (0.04, 3.75, 0.38)], "lo": -1.85, "hi": 4.65, "dot": -0.20, "bar": (-0.86, 0.52)},
            {"comps": [(0.64, -0.42, 0.38), (0.20, 0.68, 0.52), (0.06, 2.15, 0.42), (0.04, 3.60, 0.36), (0.03, 5.10, 0.34), (0.03, 6.80, 0.34)], "lo": -1.85, "hi": 7.75, "dot": 0.06, "bar": (-0.76, 0.96)},
        ],
    },
    {
        "title": r"总体扰动负荷 (*)",
        "yticks": [-2, 0, 2, 4, 6],
        "yticklabels": ["-2", "0", "2", "4", "6"],
        "ylim": (-2.45, 6.25),
        "bw": 0.68,
        "groups": [
            {"comps": [(0.56, -0.62, 0.40), (0.26, 0.72, 0.58), (0.10, 2.15, 0.48), (0.05, 3.65, 0.42), (0.03, 5.05, 0.30)], "lo": -1.85, "hi": 5.75, "dot": 0.16, "bar": (-0.78, 1.18)},
            {"comps": [(0.60, -0.52, 0.42), (0.22, 0.68, 0.56), (0.08, 2.15, 0.48), (0.06, 3.92, 0.36), (0.04, 5.15, 0.30)], "lo": -1.85, "hi": 5.70, "dot": 0.15, "bar": (-0.78, 1.22)},
            {"comps": [(0.70, -0.62, 0.36), (0.18, 0.48, 0.48), (0.07, 1.85, 0.48), (0.05, 3.45, 0.38)], "lo": -1.85, "hi": 4.35, "dot": -0.20, "bar": (-0.86, 0.60)},
            {"comps": [(0.62, -0.55, 0.40), (0.22, 0.62, 0.56), (0.08, 1.95, 0.48), (0.05, 3.35, 0.40), (0.03, 4.75, 0.32)], "lo": -1.85, "hi": 5.45, "dot": 0.00, "bar": (-0.80, 0.96)},
        ],
    },
    {
        "title": r"通道扩展指数 (**)",
        "yticks": [-2.5, 0.0, 2.5, 5.0],
        "yticklabels": ["-2.5", "0.0", "2.5", "5.0"],
        "ylim": (-3.0, 6.75),
        "bw": 0.72,
        "groups": [
            {"comps": [(0.52, -0.35, 0.52), (0.28, 0.85, 0.60), (0.12, 2.15, 0.55), (0.05, 3.55, 0.45), (0.03, 4.95, 0.32)], "lo": -1.95, "hi": 5.60, "dot": 0.32, "bar": (-0.82, 1.42)},
            {"comps": [(0.58, -0.45, 0.48), (0.26, 0.72, 0.60), (0.10, 2.05, 0.52), (0.04, 3.55, 0.42), (0.02, 4.85, 0.32)], "lo": -1.95, "hi": 5.45, "dot": 0.12, "bar": (-0.86, 1.06)},
            {"comps": [(0.60, -0.48, 0.45), (0.24, 0.70, 0.55), (0.08, 2.00, 0.50), (0.05, 3.65, 0.45), (0.03, 5.55, 0.38)], "lo": -1.95, "hi": 6.45, "dot": -0.10, "bar": (-0.90, 0.82)},
            {"comps": [(0.58, -0.42, 0.44), (0.24, 0.75, 0.52), (0.10, 1.75, 0.46), (0.05, 3.15, 0.40), (0.03, 4.45, 0.30)], "lo": -1.95, "hi": 5.05, "dot": -0.12, "bar": (-0.90, 0.86)},
        ],
    },
]


def main():
    rng = np.random.default_rng(20261226)
    colors = _resolve_group_colors()
    panel_bg = "#EEEEEE"
    border_col = "#2E2E2E"
    border_lw = 0.95
    strip_h = 31/174

    fig, axes = plt.subplots(5, 2, figsize=(7.15, 12.74), facecolor="#FFFFFF")
    fig.subplots_adjust(left=118/715, right=659/715, top=1-149/1274, bottom=85/1274, hspace=42.5/174, wspace=47/247)

    for idx, spec in enumerate(PANELS):
        r, c = divmod(idx, 2)
        ax = axes[r, c]
        ax.set_facecolor("#FFFFFF" if idx in (0, 2, 4) else panel_bg)

        for g_idx, g in enumerate(spec["groups"]):
            data = _sample_mixture(rng, g["comps"], n=480, y_min=g["lo"], y_max=g["hi"])
            _draw_violin(
                ax,
                g_idx,
                data,
                colors[g_idx],
                bw_adjust=spec["bw"],
                max_hw=0.454,
                edge_color=border_col,
                lw=0.9,
                y_clip_lo=g["lo"],
                y_clip_hi=g["hi"],
                dot_override=g["dot"],
                bar_override=g["bar"],
            )

        ax.set_xlim(-0.62, 3.62)
        ax.set_ylim(*spec["ylim"])
        ax.set_yticks(spec["yticks"])
        ax.set_yticklabels(spec["yticklabels"], fontsize=8.8, color="#262626")
        ax.tick_params(axis="y", length=3.0, width=0.85, color=border_col, pad=3.0)

        if r == 4:
            ax.set_xticks([0, 1, 2, 3])
            ax.set_xticklabels(["I", "II", "III", "IV"], fontsize=16.5, color="#1A1A1A")
            ax.tick_params(axis="x", length=3.5, width=0.9, color=border_col, pad=4.0)
        else:
            ax.set_xticks([])
            ax.tick_params(axis="x", length=0)

        for side, spine in ax.spines.items():
            spine.set_visible(side == "left" or (side == "bottom" and r == 4))
            spine.set_edgecolor(border_col)
            spine.set_linewidth(border_lw)

        # Strip header box flush on top of each facet panel
        strip = Rectangle(
            (0.0, 1.0),
            1.0,
            strip_h,
            transform=ax.transAxes,
            facecolor="#FFFFFF",
            edgecolor=border_col,
            linewidth=border_lw,
            clip_on=False,
            zorder=6,
        )
        ax.add_patch(strip)
        ax.text(
            0.5,
            1.0 + strip_h * 0.48,
            spec["title"],
            transform=ax.transAxes,
            ha="center",
            va="center",
            fontsize=11.4,
            color="#1A1A1A",
            clip_on=False,
            zorder=7,
        )

    # Panel label J (top-left) and main title
    fig.text(0.074, 0.943, "J", fontsize=40, fontweight="bold", color="#000000", ha="left", va="center")
    fig.text(0.545, 0.93, "多维状态特征分布", fontsize=20.5, color="#141414", ha="center", va="center")

    # Shared vertical Y-axis label
    fig.text(
        0.104,
        0.485,
        "标准化特征值",
        fontsize=20.5,
        color="#1A1A1A",
        ha="center",
        va="center",
        rotation=90,
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.add_artist(Rectangle((0, 0), 1, 1, transform=fig.transFigure, fill=False, linewidth=0))
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
