import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.legend_handler import HandlerBase
from matplotlib.lines import Line2D
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["hatch.linewidth"] = 1.25


def _blend_with_white(color_hex: str, amount: float = 0.85) -> tuple:
    rgb = np.array(mcolors.to_rgb(color_hex))
    return tuple(rgb * (1.0 - amount) + np.ones(3) * amount)


def _darken(color_hex: str, factor: float = 0.72) -> tuple:
    rgb = np.array(mcolors.to_rgb(color_hex))
    return tuple(np.clip(rgb * factor, 0.0, 1.0))


def _is_recolor_mode() -> bool:
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )


def _get_colors():
    recolor = _is_recolor_mode()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor:
        pal = get_palette("auto")
        # Ensure at least 5 distinct colors even for short palettes
        while len(pal) < 5:
            pal = list(pal) + list(pal)
        c_orange = pal[0]
        c_green = pal[2]
        c_blue = pal[1]
        c_cat1 = pal[1]
        c_cat2 = pal[3]
        c_b_line = pal[0]
        c_no = "#E5E7EB"
        c_yes = "#4B5563"
    else:
        c_orange = "#EC952C"
        c_green = "#6FBC33"
        c_blue = "#1C35E0"
        c_cat1 = "#52B6E8"   # Bottom sub-track (sky blue)
        c_cat2 = "#009E74"   # Top sub-track (teal green)
        c_b_line = "#0018E8"
        c_no = "#E6E8EA"
        c_yes = "#4D5258"

    if cmap_env:
        cmap_b = plt.get_cmap(cmap_env)
    elif recolor:
        cmap_b = mcolors.LinearSegmentedColormap.from_list(
            "recolor_seq",
            [_blend_with_white(c_b_line, 0.72), c_b_line, _darken(c_b_line, 0.42)],
        )
    else:
        cmap_b = mcolors.LinearSegmentedColormap.from_list(
            "ref_blue_seq",
            ["#72C9FF", "#5098EE", "#315ECA", "#192AA4", "#0F177A"],
        )

    return {
        "c_a1": c_orange,
        "c_a2": c_green,
        "c_a3": c_blue,
        "c_b_line": c_b_line,
        "c_b_gray": "#A4ACB5",
        "cmap_b": cmap_b,
        "c_cat1": c_cat1,
        "c_cat2": c_cat2,
        "c_no": c_no,
        "c_yes": c_yes,
        "bg_cat1": _blend_with_white(c_cat1, 0.86),
        "bg_cat2": _blend_with_white(c_cat2, 0.87),
        "hat_cat1": _darken(c_cat1, 0.80),
        "hat_cat2": _darken(c_cat2, 0.72),
        "recolor": recolor,
    }


def _ols_with_ci(x: np.ndarray, y: np.ndarray, x_grid: np.ndarray, z: float = 1.96):
    n = len(x)
    x_mean = np.mean(x)
    y_mean = np.mean(y)
    sxx = np.sum((x - x_mean) ** 2)
    slope = np.sum((x - x_mean) * (y - y_mean)) / sxx
    intercept = y_mean - slope * x_mean
    y_hat = intercept + slope * x
    s_err = np.sqrt(np.sum((y - y_hat) ** 2) / (n - 2))
    y_grid = intercept + slope * x_grid
    se_fit = s_err * np.sqrt(1.0 / n + ((x_grid - x_mean) ** 2) / sxx)
    return y_grid, y_grid - z * se_fit, y_grid + z * se_fit


class _SingleSlashBoxHandler(HandlerBase):
    """Legend icon: white square with black border and single diagonal slash."""

    def create_artists(
        self, legend, orig_handle, xdescent, ydescent, width, height, fontsize, trans
    ):
        size = min(width, height) * 1.15
        cx = xdescent + (width - size) * 0.5
        cy = ydescent + (height - size) * 0.5
        rect = mpatches.Rectangle(
            (cx, cy),
            size,
            size,
            facecolor="#FFFFFF",
            edgecolor="#111111",
            linewidth=1.1,
            transform=trans,
        )
        line = Line2D(
            [cx, cx + size],
            [cy, cy + size],
            color="#111111",
            linewidth=1.35,
            transform=trans,
        )
        return [rect, line]


def _make_panel_a(ax, colors, rng):
    # Group 2 (Green): X in [0.00, 0.45], negative slope
    x2 = np.clip(rng.beta(2.0, 5.2, size=1150) * 0.48, 0.001, 0.448)
    y2 = 2642.0 - 418.0 * x2 + rng.normal(0, 82, size=len(x2))

    # Group 1 (Orange): X in [0.27, 0.67], gentle negative slope
    x1 = np.clip(rng.normal(0.445, 0.068, size=1250), 0.270, 0.668)
    y1 = 2672.0 - 182.0 * x1 + rng.normal(0, 88, size=len(x1))

    # Group 3 (Blue): X in [0.185, 0.68], positive slope
    x3 = np.clip(rng.normal(0.435, 0.078, size=1300), 0.188, 0.680)
    y3 = 2440.0 + 345.0 * x3 + rng.normal(0, 86, size=len(x3))

    # Background style: clean minimal ggplot-like grid
    ax.set_facecolor("#FFFFFF")
    ax.grid(True, which="major", color="#E6E6E6", linewidth=0.75, zorder=0)
    ax.grid(True, which="minor", color="#F2F2F2", linewidth=0.45, zorder=0)
    ax.set_axisbelow(True)

    # Scatter layers (subtle transparency so regressions pop cleanly)
    ax.scatter(x2, y2, s=8, color=colors["c_a2"], alpha=0.22, edgecolors="none", rasterized=True, zorder=2)
    ax.scatter(x1, y1, s=8, color=colors["c_a1"], alpha=0.20, edgecolors="none", rasterized=True, zorder=3)
    ax.scatter(x3, y3, s=8, color=colors["c_a3"], alpha=0.22, edgecolors="none", rasterized=True, zorder=4)

    # OLS fits and 95% CI ribbons
    for x, y, col, x_min, x_max, zord in [
        (x2, y2, colors["c_a2"], 0.00, 0.448, 6),
        (x1, y1, colors["c_a1"], 0.270, 0.668, 7),
        (x3, y3, colors["c_a3"], 0.188, 0.680, 8),
    ]:
        xg = np.linspace(x_min, x_max, 120)
        yg, ylo, yhi = _ols_with_ci(x, y, xg, z=1.96)
        ax.fill_between(xg, ylo, yhi, color="#7F7F7F", alpha=0.24, edgecolor="none", zorder=zord - 0.5)
        ax.plot(xg, yg, color=col, linewidth=1.85, zorder=zord)

    ax.set_xlim(-0.025, 0.715)
    ax.set_ylim(2315, 2945)
    ax.set_xticks([0.0, 0.2, 0.4, 0.6])
    ax.set_yticks([2400, 2500, 2600, 2700, 2800, 2900])
    ax.xaxis.set_minor_locator(plt.FixedLocator([0.1, 0.3, 0.5, 0.7]))
    ax.yaxis.set_minor_locator(plt.FixedLocator([2350, 2450, 2550, 2650, 2750, 2850]))

    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(axis="both", which="both", length=0, labelsize=9.5, colors="#2A2A2A", pad=5)

    ax.set_xlabel("组分占比", fontsize=11.5, color="#1A1A1A", labelpad=7)
    ax.set_ylabel("关键异常事件计数", fontsize=11.5, color="#1A1A1A", labelpad=7)

    # Top horizontal legend matching original compact style
    handles = [
        Line2D([0], [0], color=colors["c_a1"], lw=1.7, marker="o", markersize=2.8, label="组分甲"),
        Line2D([0], [0], color=colors["c_a2"], lw=1.7, marker="o", markersize=2.8, label="组分乙"),
        Line2D([0], [0], color=colors["c_a3"], lw=1.7, marker="o", markersize=2.8, label="组分丙"),
    ]
    ax.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.50, 1.035),
        ncol=3,
        frameon=False,
        handlelength=0.85,
        handletextpad=0.38,
        columnspacing=0.95,
        fontsize=10.5,
    )


def _make_panel_b(ax, cax, colors, rng):
    # Right-skewed x distribution resembling total contiguous run length
    n_core = 620
    n_mid = 240
    n_tail = 42
    x_core = np.clip(rng.gamma(1.15, 22.0, size=n_core), 0.2, 160)
    x_mid = np.clip(rng.exponential(110.0, size=n_mid) + 15.0, 10, 460)
    x_tail = np.concatenate([
        rng.uniform(220, 620, size=n_tail - 5),
        np.array([452, 575, 678, 745, 998]),
    ])
    x = np.concatenate([x_core, x_mid, x_tail])

    # Strong positive trend with heteroscedastic spread at lower x
    noise_scale = np.where(x < 120, 82.0, np.where(x < 350, 68.0, 52.0))
    y = 2575.0 + 0.905 * x + rng.normal(0, 1, size=len(x)) * noise_scale
    # Add a slight upward tail of gray/high points near x=0..300
    n_extra_gray = 38
    xg_pts = np.concatenate([rng.uniform(2, 60, size=24), rng.uniform(60, 320, size=13), np.array([1000.0])])
    yg_pts = 2780.0 + 0.65 * xg_pts + rng.normal(0, 55, size=len(xg_pts))
    yg_pts[-1] = 3425.0

    # Continuous value for Panel B colormap (组分丙)
    val = 0.25 + 0.00028 * (y - 2450) + rng.normal(0, 0.11, size=len(x))
    val = np.clip(val, 0.16, 0.68)
    # Mask ~5% of colored points to gray
    is_gray = rng.random(len(x)) < 0.055

    ax.set_facecolor("#FFFFFF")
    ax.grid(True, which="major", color="#E6E6E6", linewidth=0.75, zorder=0)
    ax.grid(True, which="minor", color="#F2F2F2", linewidth=0.45, zorder=0)
    ax.set_axisbelow(True)

    # Gray missing-category points
    ax.scatter(
        np.concatenate([x[is_gray], xg_pts]),
        np.concatenate([y[is_gray], yg_pts]),
        s=7.5,
        color=colors["c_b_gray"],
        alpha=0.75,
        edgecolors="none",
        rasterized=True,
        zorder=2,
    )

    # Colored points
    sc = ax.scatter(
        x[~is_gray],
        y[~is_gray],
        c=val[~is_gray],
        cmap=colors["cmap_b"],
        vmin=0.16,
        vmax=0.68,
        s=7.5,
        alpha=0.82,
        edgecolors="none",
        rasterized=True,
        zorder=3,
    )

    # Fit line & CI using all points
    x_all = np.concatenate([x, xg_pts])
    y_all = np.concatenate([y, yg_pts])
    x_grid = np.linspace(0, 1000, 160)
    y_grid, y_lo, y_hi = _ols_with_ci(x_all, y_all, x_grid, z=1.96)
    ax.fill_between(x_grid, y_lo, y_hi, color="#7F7F7F", alpha=0.28, edgecolor="none", zorder=4)
    ax.plot(x_grid, y_grid, color=colors["c_b_line"], linewidth=1.65, zorder=5)

    ax.set_xlim(-30, 1030)
    ax.set_ylim(2310, 3530)
    ax.set_xticks([0, 250, 500, 750, 1000])
    ax.set_yticks([2400, 2700, 3000, 3300])
    ax.xaxis.set_minor_locator(plt.FixedLocator([125, 375, 625, 875]))
    ax.yaxis.set_minor_locator(plt.FixedLocator([2550, 2850, 3150, 3450]))

    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(axis="both", which="both", length=0, labelsize=9.5, colors="#2A2A2A", pad=5)

    ax.set_xlabel("累计连续区间长度 (单位)", fontsize=11.5, color="#1A1A1A", labelpad=7)
    ax.set_ylabel("关键异常事件计数", fontsize=11.5, color="#1A1A1A", labelpad=7)

    # Colorbar with clean white tick notches like reference
    cb = plt.colorbar(sc, cax=cax)
    cb.outline.set_visible(False)
    cb.set_ticks([0.2, 0.3, 0.4, 0.5, 0.6])
    cb.ax.tick_params(labelsize=9.5, length=2.8, width=0.8, color="#FFFFFF", colors="#222222", pad=4)
    cb.ax.set_title("组分丙", fontsize=10.5, color="#1A1A1A", pad=7, loc="center")


def _make_panel_c(ax, colors, rng):
    # Track lengths (Mb) matching 22 horizontal tracks
    lengths = [
        249, 243, 198, 191, 181, 171, 159, 146, 141, 136, 135,
        134, 115, 107, 103, 90, 81, 78, 59, 63, 48, 51,
    ]

    # Major white gaps per track (centromere / unmapped bands)
    gaps = {
        0: [(121, 143), (120.2, 120.7), (143.5, 144.0), (14.5, 15.1), (105, 105.5)],
        1: [(90.0, 95.3), (89.1, 89.6), (132.0, 132.6)],
        2: [(90.8, 93.7)],
        3: [(49.5, 51.3)],
        4: [(46.7, 50.6)],
        5: [(58.7, 61.9), (62.5, 63.1)],
        6: [(58.1, 61.0), (61.5, 62.0)],
        7: [(43.8, 46.2)],
        8: [(44.2, 66.2), (39.5, 40.3), (66.8, 67.6)],
        9: [(38.8, 42.3), (47.0, 47.6)],
        10: [(50.2, 54.4), (54.8, 55.3)],
        11: [(34.9, 37.9)],
        12: [(16.5, 18.2), (0, 0.2)],
        13: [(17.2, 19.3)],
        14: [(17.8, 20.4)],
        15: [(34.8, 46.4), (32.4, 33.1), (33.5, 34.3)],
        16: [(22.1, 24.4)],
        17: [(15.8, 18.8)],
        18: [(24.6, 27.6)],
        19: [(26.1, 31.8), (28.0, 28.4)],
        20: [(11.0, 13.7), (14.0, 14.4), (14.8, 15.2)],
        21: [(13.1, 16.5)],
    }

    # Hatched desert boxes: (track_idx, half ["top" or "bottom"], x_start, x_end)
    deserts = [
        (0, "top", 108.5, 118.8),
        (1, "top", 98.5, 108.8),
        (1, "top", 148.0, 158.3),
        (2, "top", 77.0, 90.5),
        (2, "top", 93.8, 104.8),
        (2, "top", 130.5, 143.5),
        (2, "bottom", 76.8, 90.5),
        (4, "top", 59.0, 69.5),
        (4, "bottom", 83.0, 94.3),
        (6, "top", 81.8, 98.3),
        (6, "bottom", 106.8, 128.3),
        (7, "top", 52.3, 65.5),
        (7, "bottom", 108.2, 121.6),
        (9, "top", 96.2, 106.8),
        (11, "top", 78.8, 93.8),
        (12, "top", 52.2, 63.0),
        (13, "top", 53.5, 64.5),
        (13, "top", 76.2, 90.5),
        (17, "bottom", 32.3, 46.2),
    ]

    bar_h = 0.72
    half_h = bar_h / 2.0

    # Collect rectangles per style for fast rendering
    bg_top_patches = []
    bg_bot_patches = []
    mid_top_patches = []
    mid_bot_patches = []
    enr_top_patches = []
    enr_bot_patches = []
    gap_patches = []
    border_patches = []

    for idx, length in enumerate(lengths):
        yc = 21 - idx  # Track 1 at top (y=21), Track 22 at bottom (y=0)
        y_bot = yc - half_h
        y_mid = yc

        # Pale full-length backgrounds for top and bottom halves
        bg_top_patches.append(mpatches.Rectangle((0, y_mid), length, half_h))
        bg_bot_patches.append(mpatches.Rectangle((0, y_bot), length, half_h))

        # Subtle medium-density texture stripes (~1 Mb bins)
        n_bins = int(length)
        for b in range(n_bins):
            if rng.random() < 0.34:
                w = rng.uniform(0.35, 0.95)
                mid_top_patches.append(mpatches.Rectangle((b, y_mid), min(w, length - b), half_h))
            if rng.random() < 0.38:
                w = rng.uniform(0.35, 0.95)
                mid_bot_patches.append(mpatches.Rectangle((b, y_bot), min(w, length - b), half_h))

        # Enriched vertical bars (>mu + 2 sigma)
        n_enr_top = max(3, int(round(length * 0.085)))
        n_enr_bot = max(4, int(round(length * 0.115)))
        pos_top = rng.uniform(1.0, length - 2.0, size=n_enr_top)
        pos_bot = rng.uniform(1.0, length - 2.0, size=n_enr_bot)
        for p in pos_top:
            w = rng.uniform(0.32, 0.78)
            enr_top_patches.append(mpatches.Rectangle((p, y_mid), w, half_h))
        for p in pos_bot:
            w = rng.uniform(0.35, 0.95)
            enr_bot_patches.append(mpatches.Rectangle((p, y_bot), w, half_h))

        # White gap overlays (interrupting bins & enriched bars cleanly)
        for gs, ge in gaps.get(idx, []):
            gap_patches.append(mpatches.Rectangle((gs, y_bot), ge - gs, bar_h))

        # Thin random vertical sub-gaps inside long tracks matching original visual texture
        n_micro_gaps = max(0, int(length // 65))
        for _ in range(n_micro_gaps):
            mg = rng.uniform(12, length - 12)
            gap_patches.append(mpatches.Rectangle((mg, y_bot), rng.uniform(0.22, 0.45), bar_h))

        # Crisp outer border rectangle
        border_patches.append(mpatches.Rectangle((0, y_bot), length, bar_h))

    ax.add_collection(PatchCollection(bg_top_patches, facecolor=colors["bg_cat2"], edgecolor="none", zorder=1))
    ax.add_collection(PatchCollection(bg_bot_patches, facecolor=colors["bg_cat1"], edgecolor="none", zorder=1))
    ax.add_collection(PatchCollection(mid_top_patches, facecolor=colors["c_cat2"], alpha=0.06, edgecolor="none", zorder=2))
    ax.add_collection(PatchCollection(mid_bot_patches, facecolor=colors["c_cat1"], alpha=0.07, edgecolor="none", zorder=2))
    ax.add_collection(PatchCollection(enr_top_patches, facecolor=colors["c_cat2"], alpha=0.98, edgecolor="none", zorder=3))
    ax.add_collection(PatchCollection(enr_bot_patches, facecolor=colors["c_cat1"], alpha=0.98, edgecolor="none", zorder=3))
    ax.add_collection(PatchCollection(gap_patches, facecolor="#FFFFFF", edgecolor="none", zorder=4))

    # Re-apply subtle white midline divider inside gaps isn't needed; add outer borders on top
    ax.add_collection(
        PatchCollection(
            border_patches,
            facecolor="none",
            edgecolor="#222222",
            linewidth=0.72,
            zorder=5,
        )
    )

    # Hatched desert boxes
    for track_idx, half, xs, xe in deserts:
        yc = 21 - track_idx
        yb = yc if half == "top" else yc - half_h
        fcol = colors["hat_cat2"] if half == "top" else colors["hat_cat1"]
        rect = mpatches.Rectangle(
            (xs, yb),
            xe - xs,
            half_h,
            facecolor=fcol,
            edgecolor="#111111",
            linewidth=1.25,
            hatch="////",
            zorder=6,
        )
        ax.add_patch(rect)

    # Slight horizontal gap inside track 3 hatched box matching reference white centromere notch
    ax.add_patch(mpatches.Rectangle((90.6, 19 - half_h), 3.1, bar_h, facecolor="#FFFFFF", edgecolor="none", zorder=7))
    # Restore outer track 3 border across the gap
    ax.add_patch(mpatches.Rectangle((0, 19 - half_h), lengths[2], bar_h, facecolor="none", edgecolor="#222222", linewidth=0.72, zorder=8))

    ax.set_xlim(0, 252)
    ax.set_ylim(-0.78, 21.65)
    ax.set_yticks(list(range(22)))
    ax.set_yticklabels([f"轨道 {22 - i}" for i in range(22)], fontsize=10.0, color="#1A1A1A")
    ax.set_xticks([0, 50, 100, 150, 200, 250])
    ax.set_xticklabels(["0", "50", "100", "150", "200", "250"], fontsize=10.0, color="#1A1A1A")
    ax.set_xlabel("序列位置 (Mb)", fontsize=12.5, color="#1A1A1A", labelpad=4)

    for sp in ("top", "right", "left", "bottom"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=5)
    ax.tick_params(axis="x", length=3.2, width=0.8, color="#444444", pad=3)

    # Three stacked legends cleanly situated in the right whitespace of Panel C
    leg1_handles = [
        mpatches.Patch(facecolor=colors["c_cat1"], edgecolor="none", label="类别 I"),
        mpatches.Patch(facecolor=colors["c_cat2"], edgecolor="none", label="类别 II"),
    ]
    leg1 = ax.legend(
        handles=leg1_handles,
        title="特征来源",
        loc="upper left",
        bbox_to_anchor=(0.752, 0.440),
        frameon=False,
        handlelength=1.18,
        handleheight=1.18,
        handletextpad=0.68,
        labelspacing=0.52,
        fontsize=11.0,
        title_fontsize=12.8,
        alignment="left",
    )
    leg1._legend_box.align = "left"
    ax.add_artist(leg1)

    leg2_handles = [
        mpatches.Patch(facecolor=colors["c_no"], edgecolor="none", label="否"),
        mpatches.Patch(facecolor=colors["c_yes"], edgecolor="none", label="是"),
    ]
    leg2 = ax.legend(
        handles=leg2_handles,
        title=r"显著富集 (>$\mu$+2$\sigma$)",
        loc="upper left",
        bbox_to_anchor=(0.752, 0.262),
        frameon=False,
        handlelength=1.18,
        handleheight=1.18,
        handletextpad=0.68,
        labelspacing=0.52,
        fontsize=11.0,
        title_fontsize=12.8,
        alignment="left",
    )
    leg2._legend_box.align = "left"
    ax.add_artist(leg2)

    dummy_desert = mpatches.Rectangle((0, 0), 1, 1, label="稀疏区")
    leg3 = ax.legend(
        handles=[dummy_desert],
        labels=["稀疏区"],
        handler_map={mpatches.Rectangle: _SingleSlashBoxHandler()},
        loc="upper left",
        bbox_to_anchor=(0.752, 0.082),
        frameon=False,
        handlelength=1.28,
        handleheight=1.28,
        handletextpad=0.72,
        fontsize=11.2,
    )
    leg3._legend_box.align = "left"


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20260417)
    colors = _get_colors()

    # Exact target aspect ratio: 3375 / 3169 = 1.065
    fig = plt.figure(figsize=(11.2, 10.52), facecolor="#FFFFFF")

    # Manual precise axes matching original layout proportions
    ax_a = fig.add_axes([0.078, 0.614, 0.422, 0.314])
    ax_b = fig.add_axes([0.600, 0.614, 0.316, 0.314])
    cax_b = fig.add_axes([0.930, 0.722, 0.017, 0.116])
    ax_c = fig.add_axes([0.056, 0.056, 0.922, 0.486])

    _make_panel_a(ax_a, colors, rng)
    _make_panel_b(ax_b, cax_b, colors, rng)
    _make_panel_c(ax_c, colors, rng)

    # Panel tags A, B, C
    fig.text(0.014, 0.976, "A", fontsize=17, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.532, 0.976, "B", fontsize=17, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.014, 0.568, "C", fontsize=17, fontweight="bold", color="#111111", va="top", ha="left")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
