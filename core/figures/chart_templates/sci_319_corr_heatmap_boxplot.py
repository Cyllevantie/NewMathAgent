import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FixedLocator, FixedFormatter, FuncFormatter
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _is_palette_active() -> bool:
    return bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())


def _get_cmap_override():
    name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if name:
        return plt.get_cmap(name)
    return None


def _build_default_cmaps():
    corr_cmap = LinearSegmentedColormap.from_list(
        "corr_slate_navy",
        [
            (0.00, "#E8EBEE"),
            (0.45, "#8290A0"),
            (0.70, "#3D4E63"),
            (0.88, "#1A2B40"),
            (1.00, "#0A1728"),
        ],
    )
    scatter_cmap = LinearSegmentedColormap.from_list(
        "density_ylorrd",
        [
            (0.00, "#FFFBA8"),
            (0.18, "#FCE770"),
            (0.42, "#F6A43C"),
            (0.66, "#E35920"),
            (0.86, "#C41818"),
            (1.00, "#960000"),
        ],
    )
    return corr_cmap, scatter_cmap


def _add_panel_label(fig, x, y, text):
    fig.text(x, y, text, fontsize=15.5, fontweight="bold", ha="left", va="top", color="#111111")


def _clean_spines(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.spines["left"].set_linewidth(0.9)
    ax.spines["bottom"].set_linewidth(0.9)
    ax.tick_params(axis="both", which="major", colors="#111111", width=0.9, length=4.0, labelsize=9.5)


def main():
    rng = np.random.default_rng(20260319)

    palette_active = _is_palette_active()
    cmap_override = _get_cmap_override()
    pal = list(get_palette("auto")) if palette_active else []
    while palette_active and len(pal) < 6:
        pal.extend(pal)

    default_corr_cmap, default_scatter_cmap = _build_default_cmaps()

    corr_cmap = cmap_override if cmap_override is not None else (
        LinearSegmentedColormap.from_list("pal_corr", ["#F2F2F2", pal[1], pal[0]]) if palette_active else default_corr_cmap
    )
    scatter_cmap = cmap_override if cmap_override is not None else default_scatter_cmap

    hist_b_color = pal[0] if palette_active else "#BDBDBD"
    hist_b_edge = "#555555" if not palette_active else "#333333"
    hist_c_color = pal[1] if palette_active else "#BDBDBD"
    hist_c_edge = "#555555" if not palette_active else "#333333"

    bar_high_color = pal[0] if palette_active else "#1F1F1F"
    bar_low_color = pal[2] if palette_active else "#BEBEBE"

    box_colors = pal[:4] if palette_active else ["#1B2C47", "#1B7D63", "#F0BE4F", "#E35B2B"]

    # Canvas matching reference aspect ratio: 2938 x 1932 (ar = 1.5207)
    fig = plt.figure(figsize=(12.17, 8.0), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panel A: Lower-triangular Pearson correlation heatmap
    # ------------------------------------------------------------------
    ax_a = fig.add_axes([0.056, 0.556, 0.242, 0.358])
    exp_labels = [f"实验 {i}" for i in range(1, 8)]
    corr = np.full((7, 7), np.nan)
    vals = [
        [1.00],
        [0.94, 1.00],
        [0.91, 0.86, 1.00],
        [0.89, 0.83, 0.96, 1.00],
        [0.90, 0.86, 0.96, 0.97, 1.00],
        [0.87, 0.82, 0.94, 0.96, 0.95, 1.00],
        [0.92, 0.88, 0.97, 0.95, 0.95, 0.94, 1.00],
    ]
    for r_idx, row in enumerate(vals):
        for c_idx, v in enumerate(row):
            corr[r_idx, c_idx] = v

    # Draw cell rectangles manually for razor-sharp borders matching Cell style
    norm = matplotlib.colors.Normalize(vmin=0.50, vmax=1.00)
    for r_idx in range(7):
        for c_idx in range(r_idx + 1):
            v = corr[r_idx, c_idx]
            fc = corr_cmap(norm(v))
            rect = patches.Rectangle(
                (c_idx - 0.5, r_idx - 0.5),
                1.0,
                1.0,
                facecolor=fc,
                edgecolor="#1A1A1A",
                linewidth=0.8,
            )
            ax_a.add_patch(rect)
            # Determine readable text color based on luminance
            lum = 0.299 * fc[0] + 0.587 * fc[1] + 0.114 * fc[2]
            tc = "#FFFFFF" if lum < 0.58 else "#111111"
            txt = "1" if abs(v - 1.0) < 1e-6 else f"{v:.2f}"
            ax_a.text(c_idx, r_idx, txt, ha="center", va="center", color=tc, fontsize=8.8)

    # Diagonal column labels right above each diagonal cell
    for c_idx in range(7):
        ax_a.text(
            c_idx,
            c_idx - 0.62,
            exp_labels[c_idx],
            ha="center",
            va="bottom",
            rotation=90,
            fontsize=9.8,
            color="#111111",
        )

    ax_a.set_xlim(-0.55, 6.55)
    ax_a.set_ylim(6.55, -0.55)
    ax_a.set_aspect("equal")
    ax_a.set_yticks(range(7))
    ax_a.set_yticklabels(exp_labels, fontsize=9.8, color="#111111")
    ax_a.set_xticks([])
    ax_a.tick_params(axis="y", length=0, pad=5)
    for sp in ax_a.spines.values():
        sp.set_visible(False)

    # Inset colorbar in upper-right empty space of Panel A
    cax_a = fig.add_axes([0.236, 0.728, 0.010, 0.118])
    sm = matplotlib.cm.ScalarMappable(cmap=corr_cmap, norm=norm)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax_a, ticks=[0.50, 0.75, 1.00])
    cb.ax.set_yticklabels(["0.50", "0.75", "1.00"], fontsize=9.8, color="#111111")
    cb.outline.set_linewidth(0.85)
    cb.outline.set_edgecolor("#111111")
    cb.ax.tick_params(width=0.85, length=3.2, pad=2.5)
    fig.text(0.242, 0.896, "皮尔逊\n相关系数", ha="center", va="center", fontsize=10.8, color="#111111", linespacing=1.18)

    # ------------------------------------------------------------------
    # Panel B: Histogram of Log2 relative deviation (left-skewed peak)
    # ------------------------------------------------------------------
    ax_b = fig.add_axes([0.415, 0.612, 0.218, 0.298])
    n_main = 18800
    n_tail = 3400
    main_vals = rng.normal(0.03, 0.42, n_main)
    # Distinct left skew tail from -4.5 to -0.5 matching original
    tail_vals = -np.abs(rng.normal(0.0, 1.55, n_tail)) - 0.55
    tail_vals = tail_vals[tail_vals > -4.8]
    # Small right wing
    rwing_vals = rng.normal(0.8, 0.75, 700)
    data_b = np.concatenate([main_vals, tail_vals, rwing_vals])
    data_b = data_b[(data_b >= -5.0) & (data_b <= 5.0)]

    bins_b = np.linspace(-5.0, 5.0, 51)
    counts_b, edges_b = np.histogram(data_b, bins=bins_b)
    # Scale gently so peak matches ~3,380 cleanly
    scale_b = 3380.0 / max(counts_b.max(), 1)
    counts_b_scaled = counts_b * scale_b
    ax_b.bar(
        edges_b[:-1],
        counts_b_scaled,
        width=np.diff(edges_b),
        align="edge",
        color=hist_b_color,
        edgecolor=hist_b_edge,
        linewidth=0.42,
    )

    ax_b.axvline(-1.0, ymin=0.0, ymax=0.92, color="#333333", linestyle="--", linewidth=0.8)
    ax_b.axvline(1.0, ymin=0.0, ymax=0.92, color="#333333", linestyle="--", linewidth=0.8)
    ax_b.text(0.0, 4080, "96%", ha="center", va="bottom", fontsize=10.5, color="#111111")

    ax_b.set_xlim(-5.25, 5.25)
    ax_b.set_ylim(0, 4150)
    ax_b.set_xticks([-5.0, -2.5, 0.0, 2.5, 5.0])
    ax_b.set_xticklabels(["-5.0", "-2.5", "0.0", "2.5", "5.0"], rotation=45, ha="right", rotation_mode="anchor")
    ax_b.set_yticks([0, 1000, 2000, 3000, 4000])
    ax_b.yaxis.set_major_formatter(FuncFormatter(lambda x, pos: f"{int(x):,}"))
    ax_b.set_xlabel("Log2 相对偏差", fontsize=10.8, labelpad=7, color="#111111")
    ax_b.set_ylabel("测点数量", fontsize=10.8, labelpad=7, color="#111111")
    _clean_spines(ax_b)
    ax_b.tick_params(axis="x", labelsize=9.5, pad=3)
    ax_b.tick_params(axis="y", labelsize=9.5, pad=4)

    # ------------------------------------------------------------------
    # Panel C: Log-x histogram of site occupancy (%)
    # ------------------------------------------------------------------
    ax_c = fig.add_axes([0.742, 0.612, 0.236, 0.298])
    # Mixture in log10 space giving a broad rounded plateau around 0.005-0.01%, median 0.0081%, right tail to >10%
    c_main1 = rng.normal(-2.34, 0.48, 4200)
    c_main2 = rng.normal(-1.90, 0.46, 3800)
    c_tail = rng.normal(-0.98, 0.86, 2041)
    c_log = np.concatenate([c_main1, c_main2, c_tail])
    c_log = np.clip(c_log, -3.98, 1.38)
    bins_c = np.linspace(-4.0, 1.45, 44)
    counts_c, edges_c = np.histogram(c_log, bins=bins_c)
    counts_c_scaled = counts_c * (695.0 / max(counts_c.max(), 1))

    ax_c.bar(
        10 ** edges_c[:-1],
        counts_c_scaled,
        width=10 ** edges_c[1:] - 10 ** edges_c[:-1],
        align="edge",
        color=hist_c_color,
        edgecolor=hist_c_edge,
        linewidth=0.42,
    )
    ax_c.set_xscale("log")
    ax_c.set_xlim(6.5e-5, 28.0)
    ax_c.set_ylim(0, 820)

    # Vertical dashed lines for median and mean
    ax_c.plot([0.0081, 0.0081], [0, 725], color="#222222", linestyle="--", linewidth=0.85)
    ax_c.text(0.0081, 745, "中位数 = 0.0081%", ha="center", va="bottom", fontsize=10.5, color="#111111")

    ax_c.plot([0.059, 0.059], [0, 525], color="#222222", linestyle="--", linewidth=0.85)
    ax_c.text(0.068, 548, "均值 = 0.059%", ha="left", va="bottom", fontsize=10.5, color="#111111")

    ax_c.xaxis.set_major_locator(FixedLocator([0.0001, 0.001, 0.01, 0.1, 1.0, 10.0]))
    ax_c.xaxis.set_major_formatter(FixedFormatter(["0.0001", "0.001", "0.01", "0.1", "1", ">10"]))
    ax_c.xaxis.set_minor_locator(FixedLocator([]))
    ax_c.set_xticklabels(["0.0001", "0.001", "0.01", "0.1", "1", ">10"], rotation=45, ha="right", rotation_mode="anchor")
    ax_c.set_yticks([0, 200, 400, 600, 800])
    ax_c.set_xlabel("特征占用率 (%)", fontsize=10.8, labelpad=7, color="#111111")
    ax_c.set_ylabel("测点数量", fontsize=10.8, labelpad=7, color="#111111")
    _clean_spines(ax_c)
    ax_c.tick_params(axis="x", labelsize=9.5, pad=3)
    ax_c.tick_params(axis="y", labelsize=9.5, pad=4)

    # ------------------------------------------------------------------
    # Panel D: Three-tier broken y-axis stacked bar chart
    # ------------------------------------------------------------------
    d_left, d_width = 0.095, 0.162
    d_h_bot, d_h_mid, d_h_top = 0.098, 0.098, 0.098
    d_gap = 0.013
    d_y0 = 0.118

    ax_d_bot = fig.add_axes([d_left, d_y0, d_width, d_h_bot])
    ax_d_mid = fig.add_axes([d_left, d_y0 + d_h_bot + d_gap, d_width, d_h_mid], sharex=ax_d_bot)
    ax_d_top = fig.add_axes([d_left, d_y0 + d_h_bot + d_h_mid + 2 * d_gap, d_width, d_h_top], sharex=ax_d_bot)

    x_pos = np.array([0, 1, 2])
    cats_d = ["基准工况", "模态A", "模态B"]
    high_vals = np.array([308000, 8050, 34])
    low_vals = np.array([54000, 1650, 306])
    bar_w = 0.62

    for ax_d in (ax_d_bot, ax_d_mid, ax_d_top):
        ax_d.bar(x_pos, high_vals, width=bar_w, color=bar_high_color, edgecolor="none", zorder=2)
        ax_d.bar(x_pos, low_vals, bottom=high_vals, width=bar_w, color=bar_low_color, edgecolor="none", zorder=2)
        ax_d.spines["top"].set_visible(False)
        ax_d.spines["right"].set_visible(False)
        ax_d.spines["left"].set_color("#222222")
        ax_d.spines["left"].set_linewidth(0.9)
        ax_d.tick_params(axis="y", labelsize=9.5, width=0.9, length=4.0, color="#111111", pad=4)
        ax_d.yaxis.set_major_formatter(FuncFormatter(lambda x, pos: f"{int(x):,}"))
        ax_d.set_xlim(-0.55, 2.95)

    ax_d_top.set_ylim(240000, 410000)
    ax_d_top.set_yticks([300000, 400000])
    ax_d_top.spines["bottom"].set_visible(False)
    ax_d_top.tick_params(axis="x", which="both", bottom=False, labelbottom=False)

    ax_d_mid.set_ylim(4700, 11300)
    ax_d_mid.set_yticks([5000, 7500, 10000])
    ax_d_mid.spines["bottom"].set_visible(False)
    ax_d_mid.tick_params(axis="x", which="both", bottom=False, labelbottom=False)

    ax_d_bot.set_ylim(0, 480)
    ax_d_bot.set_yticks([0, 200, 400])
    ax_d_bot.spines["bottom"].set_color("#222222")
    ax_d_bot.spines["bottom"].set_linewidth(0.9)
    ax_d_bot.set_xticks(x_pos)
    ax_d_bot.set_xticklabels(cats_d, rotation=45, ha="right", rotation_mode="anchor", fontsize=10.2, color="#111111")
    ax_d_bot.tick_params(axis="x", width=0.9, length=4.0, pad=3)

    # Diagonal break tick marks on left spine
    def _draw_break_marks(ax_upper, ax_lower):
        dx = 0.032
        dy = 0.035
        ax_upper.plot([-dx, dx], [-dy, dy], transform=ax_upper.transAxes, color="#111111", lw=0.9, clip_on=False)
        ax_lower.plot([-dx, dx], [1 - dy, 1 + dy], transform=ax_lower.transAxes, color="#111111", lw=0.9, clip_on=False)

    _draw_break_marks(ax_d_top, ax_d_mid)
    _draw_break_marks(ax_d_mid, ax_d_bot)

    # Right brackets indicating Low-confidence percentage on each bar
    def _draw_bracket(ax_d, x_bar, y0, y1, label):
        xb = x_bar + bar_w / 2.0 + 0.06
        tick_len = 0.09
        ax_d.plot([xb, xb + tick_len, xb + tick_len, xb], [y0, y0, y1, y1], color="#666666", lw=0.85, clip_on=False)
        ax_d.text(xb + tick_len + 0.06, 0.5 * (y0 + y1), label, ha="left", va="center", fontsize=9.8, color="#111111", clip_on=False)

    _draw_bracket(ax_d_top, 0, 308000, 362000, "15%")
    _draw_bracket(ax_d_mid, 1, 8050, 9700, "17%")
    _draw_bracket(ax_d_bot, 2, 34, 340, "90%")

    # Shared y-axis title centered on the three sub-axes
    fig.text(0.025, d_y0 + 0.5 * (d_h_bot + d_h_mid + d_h_top + 2 * d_gap), "识别序列数量",
             rotation=90, ha="center", va="center", fontsize=10.8, color="#111111")

    # Legend box in empty upper-right area of Panel D
    leg_handles = [
        patches.Patch(facecolor=bar_low_color, edgecolor="none", label="低"),
        patches.Patch(facecolor=bar_high_color, edgecolor="none", label="高"),
    ]
    leg = ax_d_top.legend(
        handles=leg_handles,
        title="识别置信度",
        loc="upper left",
        bbox_to_anchor=(0.71, 1.00),
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#555555",
        fontsize=10.0,
        title_fontsize=10.0,
        handlelength=1.1,
        handletextpad=0.5,
        labelspacing=0.35,
        borderpad=0.5,
    )
    leg.get_frame().set_linewidth(0.8)
    leg.get_frame().set_boxstyle("round,pad=0.35,rounding_size=0.18")
    leg._legend_box.align = "left"

    # ------------------------------------------------------------------
    # Panel E: Log-x density scatter plot with linear regression line
    # ------------------------------------------------------------------
    ax_e = fig.add_axes([0.440, 0.118, 0.194, 0.298])
    n_pts = 10041
    logx = rng.normal(-1.95, 0.62, n_pts)
    # Add mild tail toward higher occupancy matching original cloud
    tail_idx = rng.choice(n_pts, size=1250, replace=False)
    logx[tail_idx] += rng.uniform(0.55, 2.35, size=1250)
    logx = np.clip(logx, -3.95, 1.72)

    # Construct y correlated with logx so Pearson r == 0.70 with a broader outer yellow halo
    z_x = (logx - logx.mean()) / logx.std()
    eps = rng.normal(0.0, 1.0, n_pts)
    halo_idx = rng.choice(n_pts, size=1100, replace=False)
    eps[halo_idx] *= 1.85
    eps -= np.dot(eps, z_x) / np.dot(z_x, z_x) * z_x
    eps = (eps - eps.mean()) / eps.std()
    target_r = 0.70
    z_y = target_r * z_x + np.sqrt(1.0 - target_r ** 2) * eps
    # Match y mean/spread to original: regression slope ~0.95, at x=0.01 (logx=-2) y~-0.95
    y_e = 0.95 * (logx + 2.0) - 0.95 + (z_y - target_r * z_x) * (0.95 * logx.std() / target_r)
    y_e = np.clip(y_e, -5.2, 5.1)

    # Fast 2D histogram Gaussian-smoothed density coloring
    xbins = np.linspace(-4.2, 2.0, 95)
    ybins = np.linspace(-5.5, 5.5, 95)
    H, _, _ = np.histogram2d(logx, y_e, bins=[xbins, ybins])
    H_smooth = gaussian_filter(H, sigma=2.1)
    xi = np.clip(np.searchsorted(xbins, logx) - 1, 0, len(xbins) - 2)
    yi = np.clip(np.searchsorted(ybins, y_e) - 1, 0, len(ybins) - 2)
    dens = H_smooth[xi, yi]
    order = np.argsort(dens)

    ax_e.scatter(
        10 ** logx[order],
        y_e[order],
        c=dens[order],
        cmap=scatter_cmap,
        s=5.8,
        alpha=0.92,
        edgecolors="none",
        rasterized=True,
    )

    # Linear fit line in log10(x) space matching reference dashed line
    m, b = np.polyfit(logx, y_e, 1)
    lx_line = np.array([-4.4, 1.95])
    ax_e.plot(10 ** lx_line, m * lx_line + b, color="#222222", linestyle="--", linewidth=0.95, dashes=(5, 4), zorder=5)

    ax_e.set_xscale("log")
    ax_e.set_xlim(4.0e-5, 110.0)
    ax_e.set_ylim(-5.6, 5.6)
    ax_e.xaxis.set_major_locator(FixedLocator([0.0001, 0.001, 0.01, 0.1, 1.0, 10.0]))
    ax_e.xaxis.set_major_formatter(FixedFormatter(["0.0001", "0.001", "0.01", "0.1", "1", "10"]))
    ax_e.xaxis.set_minor_locator(FixedLocator([]))
    ax_e.set_xticklabels(["0.0001", "0.001", "0.01", "0.1", "1", "10"], rotation=45, ha="right", rotation_mode="anchor")
    ax_e.set_yticks([-5.0, -2.5, 0.0, 2.5, 5.0])
    ax_e.set_yticklabels(["-5.0", "-2.5", "0.0", "2.5", "5.0"])
    ax_e.set_xlabel("特征占用率 (%)", fontsize=10.8, labelpad=7, color="#111111")
    ax_e.set_ylabel("系统丰度校正后\n归一化响应强度 (ACI)", fontsize=10.2, labelpad=6, color="#111111", linespacing=1.2)
    ax_e.text(0.50, 0.96, "n = 10,041; r = 0.70", transform=ax_e.transAxes,
              ha="center", va="top", fontsize=10.0, color="#111111")
    _clean_spines(ax_e)
    ax_e.tick_params(axis="x", labelsize=9.5, pad=3)
    ax_e.tick_params(axis="y", labelsize=9.5, pad=4)

    # ------------------------------------------------------------------
    # Panel F: Log-y boxplot across 4 modes
    # ------------------------------------------------------------------
    ax_f = fig.add_axes([0.785, 0.118, 0.168, 0.298])
    cats_f = ["模态B", "模态C", "模态A", "模态D"]
    stats = [
        dict(label="模态B", whislo=0.00030, q1=0.0022, med=0.0056, q3=0.018, whishi=0.24),
        dict(label="模态C", whislo=0.0032, q1=0.014, med=0.021, q3=0.048, whishi=0.30),
        dict(label="模态A", whislo=1.50, q1=12.0, med=28.5, q3=47.0, whishi=95.0),
        dict(label="模态D", whislo=1.60, q1=18.0, med=46.5, q3=83.0, whishi=96.0),
    ]

    bp = ax_f.bxp(
        stats,
        positions=[0, 1, 2, 3],
        widths=0.66,
        showfliers=False,
        patch_artist=True,
        showcaps=False,
        boxprops=dict(edgecolor="#1A1A1A", linewidth=1.0),
        whiskerprops=dict(color="#1A1A1A", linewidth=1.0),
        medianprops=dict(color="#111111", linewidth=1.5),
    )
    for patch, fc in zip(bp["boxes"], box_colors):
        patch.set_facecolor(fc)

    ax_f.set_yscale("log")
    ax_f.set_ylim(5.5e-5, 160.0)
    ax_f.set_xlim(-0.65, 3.65)
    ax_f.yaxis.set_major_locator(FixedLocator([0.0001, 0.001, 0.01, 0.1, 1.0, 10.0, 100.0]))
    ax_f.yaxis.set_major_formatter(FixedFormatter(["0.0001", "0.001", "0.01", "0.1", "1", "10", "100"]))
    ax_f.yaxis.set_minor_locator(FixedLocator([]))
    ax_f.set_xticks([0, 1, 2, 3])
    ax_f.set_xticklabels(cats_f, rotation=45, ha="right", rotation_mode="anchor", fontsize=10.2, color="#111111")
    ax_f.set_ylabel("特征占用率 (%)", fontsize=10.8, labelpad=7, color="#111111")
    _clean_spines(ax_f)
    ax_f.tick_params(axis="x", labelsize=10.0, pad=3)
    ax_f.tick_params(axis="y", labelsize=9.5, pad=4)

    # ------------------------------------------------------------------
    # Panel labels A–F
    # ------------------------------------------------------------------
    _add_panel_label(fig, 0.006, 0.985, "A")
    _add_panel_label(fig, 0.340, 0.985, "B")
    _add_panel_label(fig, 0.678, 0.985, "C")
    _add_panel_label(fig, 0.006, 0.480, "D")
    _add_panel_label(fig, 0.340, 0.480, "E")
    _add_panel_label(fig, 0.678, 0.480, "F")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
