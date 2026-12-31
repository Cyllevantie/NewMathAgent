# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import FancyBboxPatch
import numpy as np
from scipy.ndimage import gaussian_filter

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


def _darken(hex_color, factor=0.62):
    r, g, b = to_rgb(hex_color)
    return (max(0.0, r * factor), max(0.0, g * factor), max(0.0, b * factor))


def _lighten(hex_color, factor=0.58):
    r, g, b = to_rgb(hex_color)
    return (r + (1.0 - r) * factor, g + (1.0 - g) * factor, b + (1.0 - b) * factor)


def _resolve_colors():
    use_palette = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_palette:
        pal = get_palette("auto")
        if len(pal) < 5:
            pal = list(pal) + ["#3B82F6", "#F97316", "#10B981", "#8B5CF6", "#EC4899"]
        c0, c1, c2, c3, c4 = pal[0], pal[1], pal[2], pal[3], pal[4]
        colors = {
            "bee_dots": [c0, c1, c2],
            "bee_lines": [_darken(c0, 0.55), _darken(c1, 0.65), _darken(c2, 0.62)],
            "bar_ens_body": _lighten(c2, 0.45),
            "bar_ens_cap": _darken(c2, 0.68),
            "bar_dd_body": _lighten(c3, 0.35),
            "bar_dd_cap": _darken(c3, 0.58),
            "bar_base_body": _lighten(c0, 0.55),
            "bar_base_cap": _darken(c0, 0.52),
            "hist_fill": c1,
            "hist_med": _darken(c1, 0.72),
            "strip_fill": _lighten(c1, 0.32),
            "box_edge": c4,
            "out_fill": _lighten(c4, 0.42),
            "out_edge": _darken(c4, 0.62),
            "pos_col": c4,
            "neg_col": c2,
            "arrow_col": "#7F858D",
            "text_dark": "#1A1A1A",
            "panel_tag": "#111111",
        }
        if cmap_env:
            div_cmap = plt.get_cmap(cmap_env)
        else:
            div_cmap = LinearSegmentedColormap.from_list(
                "custom_div", [_darken(c2, 0.72), "#FFFFFF", _darken(c4, 0.78)]
            )
    else:
        colors = {
            "bee_dots": ["#7E8287", "#F79F74", "#6DC27D"],
            "bee_lines": ["#1F1F1F", "#E96E24", "#18A04A"],
            "bar_ens_body": "#C5E1C5",
            "bar_ens_cap": "#2CA64B",
            "bar_dd_body": "#97B097",
            "bar_dd_cap": "#1A6D34",
            "bar_base_body": "#B8B8B8",
            "bar_base_cap": "#262626",
            "hist_fill": "#F79248",
            "hist_med": "#EE681A",
            "strip_fill": "#F8A57B",
            "box_edge": "#8F9FD2",
            "out_fill": "#A8AEDE",
            "out_edge": "#5A639A",
            "pos_col": "#B8297A",
            "neg_col": "#3D7F38",
            "arrow_col": "#8D8D8D",
            "text_dark": "#1A1A1A",
            "panel_tag": "#111111",
        }
        if cmap_env:
            div_cmap = plt.get_cmap(cmap_env)
        else:
            # Green (negative / inhibitory) -> White -> Magenta (positive / excitatory)
            div_cmap = LinearSegmentedColormap.from_list(
                "nat_mg",
                [
                    (0.0, "#145A1B"),
                    (0.28, "#4B8646"),
                    (0.5, "#FFFFFF"),
                    (0.72, "#C34C8D"),
                    (1.0, "#9E0F63"),
                ],
            )
    return colors, div_cmap


def _density_jitter_points(rng, vals, center_x, max_spread=0.22):
    vals = np.clip(vals, 0.09, 0.90)
    edges = np.linspace(0.08, 0.92, 19)
    hist, _ = np.histogram(vals, bins=edges)
    hist_s = gaussian_filter(hist.astype(float), sigma=1.1)
    max_h = max(hist_s.max(), 1.0)
    xs = np.empty_like(vals)
    for i, v in enumerate(vals):
        b = int(np.searchsorted(edges, v, side="right") - 1)
        b = max(0, min(b, len(hist_s) - 1))
        w = max_spread * (0.28 + 0.72 * (hist_s[b] / max_h))
        # Triangular-like spread looks closer to packed beeswarm than pure uniform
        xs[i] = center_x + rng.triangular(-w, 0.0, w)
    return xs, vals


def _make_filter(rng, size=5, mode="normal"):
    if mode == "dark_green":
        arr = -np.abs(rng.normal(0.72, 0.16, (size, size)))
        arr[0, 0] = -0.35
        arr[0, -1] = -0.45
        arr[-1, 0] = -0.55
        return np.clip(arr, -1.0, 1.0)
    # Mix of oriented wave, center-surround, and smooth random blobs
    kind = rng.choice(["wave", "blob", "smooth"])
    yy, xx = np.mgrid[-1:1:size * 1j, -1:1:size * 1j]
    if kind == "wave":
        ang = rng.uniform(0, np.pi)
        freq = rng.uniform(1.6, 3.0)
        phase = rng.uniform(0, 2 * np.pi)
        proj = xx * np.cos(ang) + yy * np.sin(ang)
        arr = np.sin(freq * proj + phase) * rng.uniform(0.65, 1.05)
        arr += rng.normal(0, 0.22, (size, size))
    elif kind == "blob":
        cx, cy = rng.uniform(-0.55, 0.55), rng.uniform(-0.55, 0.55)
        sx, sy = rng.uniform(0.35, 0.75), rng.uniform(0.35, 0.75)
        sign = rng.choice([-1.0, 1.0])
        arr = sign * np.exp(-(((xx - cx) ** 2) / (2 * sx ** 2) + ((yy - cy) ** 2) / (2 * sy ** 2)))
        arr += rng.normal(0, 0.28, (size, size))
    else:
        arr = gaussian_filter(rng.normal(0, 1.0, (size, size)), sigma=rng.uniform(0.35, 0.85))
    arr = arr / (np.max(np.abs(arr)) + 1e-6)
    scale = rng.uniform(0.55, 1.0)
    return np.clip(arr * scale, -1.0, 1.0)


def _make_readout(rng, variant=0, size=28):
    yy, xx = np.mgrid[0:size, 0:size]
    bg = gaussian_filter(rng.normal(0, 0.045, (size, size)), sigma=0.7)
    arr = bg.copy()
    if variant == 0:
        # Magenta dominant upper-left-center blob + slight negative flank
        blob = np.exp(-(((xx - 10.5) ** 2) / 11.0 + ((yy - 6.5) ** 2) / 12.0))
        flank = -0.35 * np.exp(-(((xx - 16.5) ** 2) / 16.0 + ((yy - 10.5) ** 2) / 18.0))
        arr += 0.92 * blob + flank
        arr += 0.14 * np.exp(-(((xx - 9.0) ** 2) / 36.0 + ((yy - 13.0) ** 2) / 42.0))
    elif variant == 1:
        # Elongated dark green vertical blob on left-center
        blob = -0.95 * np.exp(-(((xx - 6.5) ** 2) / 9.5 + ((yy - 12.5) ** 2) / 34.0))
        flank = 0.22 * np.exp(-(((xx - 12.5) ** 2) / 22.0 + ((yy - 14.0) ** 2) / 45.0))
        arr += blob + flank
    else:
        # Adjacent green & magenta lobes near lower-left
        g_lobe = -0.96 * np.exp(-(((xx - 6.2) ** 2) / 8.0 + ((yy - 11.5) ** 2) / 24.0))
        m_lobe = 0.68 * np.exp(-(((xx - 2.6) ** 2) / 6.0 + ((yy - 10.5) ** 2) / 20.0))
        halo = 0.20 * np.exp(-(((xx - 11.5) ** 2) / 28.0 + ((yy - 13.5) ** 2) / 38.0))
        arr += g_lobe + m_lobe + halo
    return np.clip(arr, -1.0, 1.0)


def main():
    rng = np.random.default_rng(202604)
    colors, div_cmap = _resolve_colors()

    fig = plt.figure(figsize=(11.0, 7.515), facecolor="#FFFFFF")

    # Invisible corner anchors to stabilize tight bounding-box aspect ratio
    fig.text(0.002, 0.002, ".", color="#FFFFFF", fontsize=1)
    fig.text(0.998, 0.998, ".", color="#FFFFFF", fontsize=1)

    # =========================================================================
    # 1. Top-Left Panel: Beeswarm / Jittered Distribution Plot
    # =========================================================================
    ax_bee = fig.add_axes([0.082, 0.562, 0.215, 0.336])
    ax_bee.set_facecolor("#FFFFFF")

    n_pts = 186
    g0 = np.concatenate([
        rng.normal(0.49, 0.14, int(n_pts * 0.85)),
        rng.uniform(0.11, 0.85, n_pts - int(n_pts * 0.85)),
    ])
    g1 = np.concatenate([
        rng.normal(0.56, 0.135, int(n_pts * 0.86)),
        rng.uniform(0.16, 0.89, n_pts - int(n_pts * 0.86)),
    ])
    g2 = np.concatenate([
        rng.normal(0.60, 0.13, int(n_pts * 0.86)),
        rng.uniform(0.22, 0.88, n_pts - int(n_pts * 0.86)),
    ])
    # Ensure one clean low outlier in compact models for the annotation arrow
    g1[0] = 0.185

    groups = [g0, g1, g2]
    meds = [0.48, 0.555, 0.595]

    for idx, vals in enumerate(groups):
        xs, ys = _density_jitter_points(rng, vals, center_x=idx, max_spread=0.22)
        if idx == 1:
            xs[0] = 1.01
            ys[0] = 0.185
        ax_bee.scatter(
            xs, ys,
            s=9.5,
            c=colors["bee_dots"][idx],
            alpha=0.54,
            edgecolors="none",
            zorder=2,
            rasterized=False,
        )
        # Bold horizontal median bar
        ax_bee.plot(
            [idx - 0.24, idx + 0.24],
            [meds[idx], meds[idx]],
            color=colors["bee_lines"][idx],
            lw=2.5,
            solid_capstyle="butt",
            zorder=4,
        )

    # Significance brackets with clean center asterisks
    br_y = 0.99
    ax_bee.plot([0.0, 0.0, 0.96, 0.96], [0.87, br_y, br_y, 0.89], color="#1A1A1A", lw=1.25, clip_on=False)
    ax_bee.text(
        0.48, br_y, "*",
        ha="center", va="center", fontsize=12.5, color="#1A1A1A",
        bbox=dict(boxstyle="square,pad=0.14", fc="#FFFFFF", ec="none"),
        zorder=5,
    )
    ax_bee.plot([1.04, 1.04, 2.0, 2.0], [0.91, br_y, br_y, 0.90], color="#1A1A1A", lw=1.25, clip_on=False)
    ax_bee.text(
        1.52, br_y, "*",
        ha="center", va="center", fontsize=12.5, color="#1A1A1A",
        bbox=dict(boxstyle="square,pad=0.14", fc="#FFFFFF", ec="none"),
        zorder=5,
    )

    # Curved pointer arrow to single orange dot
    ax_bee.annotate(
        "单个通道",
        xy=(1.02, 0.172),
        xytext=(1.32, 0.125),
        fontsize=10.5,
        color=colors["text_dark"],
        va="center",
        ha="left",
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.42,head_width=0.22",
            connectionstyle="arc3,rad=-0.28",
            color="#888888",
            lw=1.15,
            shrinkA=2,
            shrinkB=2,
        ),
    )

    ax_bee.set_xlim(-0.55, 2.52)
    ax_bee.set_ylim(0.06, 0.96)
    ax_bee.set_yticks([0.1, 0.3, 0.5, 0.7, 0.9])
    ax_bee.set_yticklabels(["0.1", "0.3", "0.5", "0.7", "0.9"], fontsize=10.5, color=colors["text_dark"])
    ax_bee.set_xticks([0, 1, 2])
    ax_bee.set_xticklabels(["稳健基线\n模型", "精简模型", "集成模型"], fontsize=10.2, color=colors["text_dark"])
    ax_bee.tick_params(axis="x", length=0, pad=5)
    ax_bee.tick_params(axis="y", length=4.5, width=0.8, color="#555555", pad=4)

    for sp in ("top", "right", "bottom"):
        ax_bee.spines[sp].set_visible(False)
    ax_bee.spines["left"].set_color("#555555")
    ax_bee.spines["left"].set_linewidth(0.8)
    ax_bee.spines["left"].set_bounds(0.09, 0.94)

    # =========================================================================
    # 2. Top-Middle Panel: Log-Scale Model Parameter Bar Chart
    # =========================================================================
    fig.text(0.326, 0.916, "f", fontsize=14.5, fontweight="bold", color=colors["panel_tag"], ha="left", va="center")

    ax_bar = fig.add_axes([0.402, 0.562, 0.324, 0.338])
    ax_bar.set_facecolor("#FFFFFF")

    model_labels = [
        "集成方案（本文）",
        "时序网络-S",
        "深层卷积-19",
        "可分离网络",
        "搜索网络",
        "残差网络-50",
        "多支残差-V2",
        "数据驱动集成",
        "稳健残差-50",
        "密集网络-169",
        "轻量网络",
        "经典卷积网络",
        "数据驱动网络",
    ]
    params = np.array([
        6.0e7,   # Ensemble (ours)
        1.05e7,  # CORnet-S
        8.6e6,   # VGG19
        6.9e6,   # Xception
        5.8e6,   # NASNet
        4.4e6,   # ResNet50
        3.2e6,   # IncptnResNetV2
        2.7e6,   # Data-driven ensemble
        2.2e6,   # RN50-robust
        1.25e6,  # DenseNet169
        9.4e5,   # MobileNet
        8.3e5,   # AlexNet
        1.45e5,  # Data-driven DNN
    ])

    xs_bar = np.arange(len(params))
    bar_w = 0.80

    ax_bar.set_yscale("log")
    for i, val in enumerate(params):
        if i == 0:
            bc, cc = colors["bar_ens_body"], colors["bar_ens_cap"]
        elif i in (7, 12):
            bc, cc = colors["bar_dd_body"], colors["bar_dd_cap"]
        else:
            bc, cc = colors["bar_base_body"], colors["bar_base_cap"]
        ax_bar.bar(i, val, width=bar_w, color=bc, edgecolor="none", zorder=2)
        # Thin top cap in log space (constant visual thickness)
        cap_bottom = val * 0.84
        ax_bar.bar(i, val - cap_bottom, bottom=cap_bottom, width=bar_w, color=cc, edgecolor="none", zorder=3)

    # Crisp white horizontal grid lines crossing over bars
    for gv in (1e4, 1e5, 1e6, 1e7, 1e8):
        ax_bar.axhline(gv, color="#FFFFFF", lw=0.95, zorder=4)

    # Dashed reference lines and reduction arrows matching exact ratios (60M -> 12k = 5000x, 6M -> 12k = 500x)
    y_top = 6.0e7
    y_mid = 6.0e6
    y_bot = 1.2e4
    ax_bar.plot([0.42, 14.85], [y_top, y_top], color="#1A1A1A", ls="--", lw=0.95, zorder=5)
    ax_bar.plot([4.42, 13.75], [y_mid, y_mid], color="#1A1A1A", ls="--", lw=0.95, zorder=5)
    ax_bar.plot([12.48, 15.15], [y_bot, y_bot], color="#1A1A1A", ls="--", lw=0.95, zorder=5)

    # Outer arrow: 5,000x smaller
    ax_bar.annotate(
        "", xy=(14.45, y_bot), xytext=(14.45, y_top),
        arrowprops=dict(arrowstyle="-|>,head_length=0.52,head_width=0.28", color="#111111", lw=1.0, shrinkA=0, shrinkB=0),
        zorder=6,
    )
    ax_bar.text(
        14.45, np.sqrt(y_top * y_mid) * 0.92,
        "缩小\n5,000倍",
        ha="center", va="center", fontsize=8.8, color=colors["text_dark"],
        bbox=dict(boxstyle="square,pad=0.14", fc="#FFFFFF", ec="none"),
        zorder=7,
    )

    # Inner arrow: 500x smaller
    ax_bar.annotate(
        "", xy=(13.28, y_bot), xytext=(13.28, y_mid),
        arrowprops=dict(arrowstyle="-|>,head_length=0.52,head_width=0.28", color="#111111", lw=1.0, shrinkA=0, shrinkB=0),
        zorder=6,
    )
    ax_bar.text(
        13.28, np.sqrt(y_mid * 9.0e5) * 0.56,
        "缩小\n500倍",
        ha="center", va="center", fontsize=8.8, color=colors["text_dark"],
        bbox=dict(boxstyle="square,pad=0.14", fc="#FFFFFF", ec="none"),
        zorder=7,
    )

    ax_bar.set_xlim(-0.80, 15.60)
    ax_bar.set_ylim(1.0e3, 1.05e8)
    ax_bar.set_yticks([1e3, 1e4, 1e5, 1e6, 1e7, 1e8])
    ax_bar.set_yticklabels(["1,000", "10,000", "100,000", "100万", "1,000万", "1亿"], fontsize=9.8, color=colors["text_dark"])
    ax_bar.set_ylabel("参数数量", fontsize=11.0, color=colors["text_dark"], labelpad=4)
    ax_bar.set_xticks(xs_bar)
    ax_bar.set_xticklabels(model_labels, rotation=90, ha="center", va="top", fontsize=7.6, color=colors["text_dark"])
    ax_bar.tick_params(axis="x", length=0, pad=3)
    ax_bar.tick_params(axis="y", which="both", length=0, pad=5)

    for sp in ("top", "right", "bottom"):
        ax_bar.spines[sp].set_visible(False)
    ax_bar.spines["left"].set_color("#555555")
    ax_bar.spines["left"].set_linewidth(0.8)

    # =========================================================================
    # 3. Top-Right Panel: Filter Count Histogram + Compact Model Profile
    # =========================================================================
    ax_hist = fig.add_axes([0.790, 0.720, 0.165, 0.175])
    ax_hist.set_facecolor("#FFFFFF")

    # Bimodal/peaked histogram around median 164 with a small far-right bar near 290
    filt_counts = np.concatenate([
        rng.normal(164, 17, 136),
        rng.normal(152, 26, 48),
        rng.uniform(285, 294, 1),
    ])
    filt_counts = np.clip(filt_counts, 86, 296)
    med_val = 164

    bins = np.arange(45, 315, 10)
    ax_hist.hist(filt_counts, bins=bins, color=colors["hist_fill"], edgecolor="none", alpha=0.95, zorder=2)
    ax_hist.axvline(med_val, color=colors["hist_med"], lw=1.7, zorder=4)
    ax_hist.text(
        186, 53.5,
        "中位数 = 164\n个卷积核",
        fontsize=9.0,
        color=colors["hist_med"],
        ha="left",
        va="top",
        fontweight="normal",
        zorder=5,
    )

    ax_hist.set_xlim(35, 315)
    ax_hist.set_ylim(0, 56)
    ax_hist.set_yticks([0, 40])
    ax_hist.set_yticklabels(["0", "40"], fontsize=9.8, color=colors["text_dark"])
    ax_hist.set_xticks([50, 150, 300])
    ax_hist.set_xticklabels(["50", "150", "300"], fontsize=9.8, color=colors["text_dark"])
    ax_hist.set_ylabel("通道数量", fontsize=10.2, color=colors["text_dark"], labelpad=3)
    ax_hist.set_xlabel("卷积核数量", fontsize=10.2, color=colors["text_dark"], labelpad=2)
    ax_hist.tick_params(axis="both", length=3.8, width=0.8, color="#555555", pad=2.5)

    for sp in ("top", "right"):
        ax_hist.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_hist.spines[sp].set_color("#555555")
        ax_hist.spines[sp].set_linewidth(0.8)

    # Bottom strip: Compact models (one per channel)
    ax_strip = fig.add_axes([0.758, 0.562, 0.190, 0.095])
    ax_strip.set_facecolor("#FFFFFF")
    n_models = 185
    heights = 0.80 + 0.12 * rng.random(n_models) + 0.14 * (rng.random(n_models) > 0.86)
    ax_strip.bar(np.arange(n_models), heights, width=1.02, color=colors["strip_fill"], edgecolor="none")
    ax_strip.set_xlim(-2, n_models + 2)
    ax_strip.set_ylim(0, 1.15)
    ax_strip.axis("off")

    fig.text(
        0.853, 0.526,
        "精简模型\n（每通道一个）",
        ha="center", va="center", fontsize=10.2, color=colors["text_dark"], linespacing=1.22,
    )

    # =========================================================================
    # 4. Bottom Panel: Convolutional Filters & Spatial Readout Schematic
    # =========================================================================
    # Physical box size = 10.40 in × 2.48 in -> xlim=(0, 104.0), ylim=(0, 24.8)
    # 1 data unit == 0.1 inch in both X and Y => exact square heatmaps
    ax_net = fig.add_axes([0.025, 0.042, 0.945, 0.340])
    ax_net.set_facecolor("#FFFFFF")
    ax_net.set_xlim(0, 104.0)
    ax_net.set_ylim(0, 24.8)
    ax_net.set_aspect("equal")
    ax_net.axis("off")

    box_y0 = 3.2
    box_h = 16.4
    s_f = 2.90
    gap = 0.25
    pad = 0.45

    def _draw_frame(x0, w, title, caption):
        rect = patches.Rectangle(
            (x0, box_y0), w, box_h,
            linewidth=2.1, edgecolor=colors["box_edge"], facecolor="#FFFFFF", zorder=1,
        )
        ax_net.add_patch(rect)
        ax_net.text(
            x0 + w / 2.0, box_y0 + box_h + 0.65, title,
            ha="center", va="bottom", fontsize=11.0, color=colors["text_dark"], linespacing=1.12,
        )
        ax_net.text(
            x0 + w / 2.0, box_y0 - 0.95, caption,
            ha="center", va="top", fontsize=10.3, color=colors["text_dark"],
        )

    def _draw_arrow(x_start, x_end, y=None, lw=1.8, hw=0.32, hl=0.45):
        if y is None:
            y = box_y0 + box_h / 2.0
        ax_net.annotate(
            "", xy=(x_end, y), xytext=(x_start, y),
            arrowprops=dict(
                arrowstyle=f"-|>,head_length={hl},head_width={hw}",
                color=colors["arrow_col"],
                lw=lw,
                shrinkA=0,
                shrinkB=0,
            ),
            zorder=3,
        )

    # Layer 2: 7 cols × 5 rows, 34 filters (bottom-right slot empty)
    x_l2 = 2.0
    w_l2 = 7 * s_f + 6 * gap + 2 * pad
    _draw_frame(x_l2, w_l2, "第 2 层", "5 × 5 卷积核，步长 = 2")
    for r in range(5):
        for c in range(7):
            if r == 4 and c == 6:
                continue
            mode = "dark_green" if (r == 4 and c == 1) else "normal"
            filt = _make_filter(rng, size=5, mode=mode)
            fx = x_l2 + pad + c * (s_f + gap)
            fy = box_y0 + box_h - pad - (r + 1) * s_f - r * gap
            ax_net.imshow(
                filt, cmap=div_cmap, vmin=-1.0, vmax=1.0,
                extent=(fx, fx + s_f, fy, fy + s_f),
                interpolation="nearest", zorder=2,
            )

    _draw_arrow(x_l2 + w_l2 + 1.0, x_l2 + w_l2 + 3.8, lw=1.8)

    # Layer 3: 4 cols × 5 rows, ragged right: [4, 4, 3, 3, 3]
    x_l3 = x_l2 + w_l2 + 5.0
    w_l3 = 4 * s_f + 3 * gap + 2 * pad
    _draw_frame(x_l3, w_l3, "第 3 层", "5 × 5 卷积核，步长 = 2")
    l3_counts = [4, 4, 3, 3, 3]
    for r, cnt in enumerate(l3_counts):
        for c in range(cnt):
            filt = _make_filter(rng, size=5, mode="normal")
            fx = x_l3 + pad + c * (s_f + gap)
            fy = box_y0 + box_h - pad - (r + 1) * s_f - r * gap
            ax_net.imshow(
                filt, cmap=div_cmap, vmin=-1.0, vmax=1.0,
                extent=(fx, fx + s_f, fy, fy + s_f),
                interpolation="nearest", zorder=2,
            )

    _draw_arrow(x_l3 + w_l3 + 1.0, x_l3 + w_l3 + 3.8, lw=1.8)

    # Layer 4: 1 col × 3 rows
    x_l4 = x_l3 + w_l3 + 5.0
    w_l4 = 5.4
    s_l4 = 3.15
    _draw_frame(x_l4, w_l4, "第 4 层", "5 × 5 卷积核")
    ys_3 = [box_y0 + 11.4, box_y0 + 6.65, box_y0 + 1.9]
    for fy in ys_3:
        filt = _make_filter(rng, size=5, mode="normal")
        fx = x_l4 + (w_l4 - s_l4) / 2.0
        ax_net.imshow(
            filt, cmap=div_cmap, vmin=-1.0, vmax=1.0,
            extent=(fx, fx + s_l4, fy, fy + s_l4),
            interpolation="nearest", zorder=2,
        )

    _draw_arrow(x_l4 + w_l4 + 1.0, x_l4 + w_l4 + 3.8, lw=1.8)

    # Layer 5: 1 col × 3 rows
    x_l5 = x_l4 + w_l4 + 5.0
    w_l5 = 5.4
    _draw_frame(x_l5, w_l5, "第 5 层", "5 × 5 卷积核")
    for fy in ys_3:
        filt = _make_filter(rng, size=5, mode="normal")
        fx = x_l5 + (w_l5 - s_l4) / 2.0
        ax_net.imshow(
            filt, cmap=div_cmap, vmin=-1.0, vmax=1.0,
            extent=(fx, fx + s_l4, fy, fy + s_l4),
            interpolation="nearest", zorder=2,
        )

    _draw_arrow(x_l5 + w_l5 + 1.0, x_l5 + w_l5 + 3.8, lw=1.8)

    # Spatial readout: 1 col × 3 rows of 28 × 28 maps
    x_ro = x_l5 + w_l5 + 5.0
    w_ro = 6.2
    s_ro = 4.95
    ro_gap = 0.35
    ro_pad = 0.45
    _draw_frame(x_ro, w_ro, "空间\n读出", "28 × 28 读出图")
    for idx in range(3):
        rmap = _make_readout(rng, variant=idx, size=28)
        fx = x_ro + (w_ro - s_ro) / 2.0
        fy = box_y0 + box_h - ro_pad - (idx + 1) * s_ro - idx * ro_gap
        ax_net.imshow(
            rmap, cmap=div_cmap, vmin=-1.0, vmax=1.0,
            extent=(fx, fx + s_ro, fy, fy + s_ro),
            interpolation="bilinear", zorder=2,
        )

    # Legend for positive / negative weights right of readout box
    leg_x = x_ro + w_ro + 1.1
    ax_net.plot([leg_x, leg_x + 1.35], [box_y0 + 14.3, box_y0 + 14.3], color=colors["pos_col"], lw=2.0)
    ax_net.text(leg_x + 1.75, box_y0 + 14.3, "正向权重", va="center", ha="left", fontsize=10.2, color=colors["text_dark"])
    ax_net.plot([leg_x, leg_x + 1.35], [box_y0 + 12.1, box_y0 + 12.1], color=colors["neg_col"], lw=2.0)
    ax_net.text(leg_x + 1.75, box_y0 + 12.1, "负向权重", va="center", ha="left", fontsize=10.2, color=colors["text_dark"])

    # Thick arrow to predicted output square
    _draw_arrow(x_ro + w_ro + 1.1, x_ro + w_ro + 5.7, y=box_y0 + box_h / 2.0, lw=2.6, hw=0.40, hl=0.55)

    out_s = 2.35
    out_x = x_ro + w_ro + 6.4
    out_y = box_y0 + box_h / 2.0 - out_s / 2.0
    out_rect = FancyBboxPatch(
        (out_x, out_y), out_s, out_s,
        boxstyle="square,pad=0.0",
        linewidth=1.6,
        edgecolor=colors["out_edge"],
        facecolor=colors["out_fill"],
        zorder=3,
    )
    ax_net.add_patch(out_rect)
    ax_net.text(
        out_x + out_s / 2.0, out_y - 0.85,
        "预测响应",
        ha="center", va="top", fontsize=10.5, color=colors["text_dark"],
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
