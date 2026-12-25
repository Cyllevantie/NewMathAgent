import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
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


def _sample_flow_distribution(rng: np.random.Generator, tail_weight: float, tail_mu_x: float,
                              tail_sigma_x: float, n_total: int = 12000):
    n_core = int(n_total * (1.0 - tail_weight - 0.025))
    n_tail = int(n_total * tail_weight)
    n_far = n_total - n_core - n_tail

    core_x = rng.normal(0.320, 0.062, n_core)
    core_y = rng.normal(0.715, 0.052, n_core) + 0.05 * (core_x - 0.320)

    # Smooth rightward skew bridge + subpopulation tail
    tail_x = rng.normal(tail_mu_x, tail_sigma_x, n_tail)
    tail_y = rng.normal(0.720, 0.050, n_tail) + 0.08 * (tail_x - tail_mu_x)

    far_x = rng.normal(tail_mu_x + 0.145, 0.105, n_far)
    far_y = rng.normal(0.720, 0.060, n_far)

    x = np.concatenate([core_x, tail_x, far_x])
    y = np.concatenate([core_y, tail_y, far_y])

    mask = (x > 0.03) & (x < 0.97) & (y > 0.03) & (y < 0.97)
    return x[mask], y[mask]


def _draw_contour_panel(ax, x, y, title, gate_pct_text, c_text, cmap_obj, rng,
                        gate_rect=(0.455, 0.48, 0.51, 0.41)):
    bins = 128
    H, xedges, yedges = np.histogram2d(x, y, bins=bins, range=[[0.0, 1.0], [0.0, 1.0]])
    Z = gaussian_filter(H.T, sigma=2.0)
    Z_max = Z.max() if Z.max() > 0 else 1.0
    Z_norm = Z / Z_max

    xc = 0.5 * (xedges[:-1] + xedges[1:])
    yc = 0.5 * (yedges[:-1] + yedges[1:])
    X, Y = np.meshgrid(xc, yc)

    # Power-spaced levels mimicking classic FlowJo 5% density contours
    levels = np.array([0.010, 0.022, 0.040, 0.065, 0.10, 0.145, 0.20, 0.27,
                       0.35, 0.44, 0.54, 0.64, 0.74, 0.83, 0.91, 0.96])

    if cmap_obj is not None:
        fill_levels = np.concatenate([[0.005], levels, [1.05]])
        ax.contourf(X, Y, Z_norm, levels=fill_levels, cmap=cmap_obj, alpha=0.90, antialiased=True)
        ax.contour(X, Y, Z_norm, levels=levels, colors="#1F1F1F", linewidths=0.48, alpha=0.68)
    else:
        ax.contour(X, Y, Z_norm, levels=levels, colors="#202020", linewidths=0.58, antialiased=True)
        # Authentic dense charcoal inner core shading matching FlowJo contour output
        core_levels = np.array([0.28, 0.45, 0.62, 0.78, 0.92, 1.05])
        ax.contourf(X, Y, Z_norm, levels=core_levels,
                    colors=["#969696", "#747474", "#545454", "#383838", "#1F1F1F"], alpha=0.62)

    # Sparse outlier dots strictly outside the dense core
    ix = np.clip((x * (bins - 1)).astype(int), 0, bins - 1)
    iy = np.clip((y * (bins - 1)).astype(int), 0, bins - 1)
    pt_dens = Z_norm[iy, ix]
    outlier_mask = pt_dens < 0.042
    ox = x[outlier_mask]
    oy = y[outlier_mask]
    if len(ox) > 260:
        idx = rng.choice(len(ox), size=260, replace=False)
        ox, oy = ox[idx], oy[idx]
    dot_color = "#1A1A1A" if cmap_obj is None else cmap_obj(0.75)
    ax.scatter(ox, oy, s=1.25, c=dot_color, linewidths=0, alpha=0.80, zorder=3)

    # Rectangular gate box
    gx, gy, gw, gh = gate_rect
    rect = mpatches.Rectangle((gx, gy), gw, gh, fill=False, edgecolor="#141414",
                              linewidth=1.25, zorder=5)
    ax.add_patch(rect)

    # Gate percentage label inside lower region of gate (no 'medium' weight warning)
    ax.text(gx + gw * 0.46, gy - 0.115, gate_pct_text,
            ha="center", va="center", fontsize=16.0, fontweight="normal",
            color=c_text, zorder=6)

    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#111111")
        sp.set_linewidth(1.65)

    ax.set_title(title, fontsize=16.0, pad=9, color="#111111", fontweight="normal")


def _draw_sig_bracket(ax, x1, x2, y_base, tick_h, text, fontsize=16.5, lw=1.55):
    ax.plot([x1, x1, x2, x2], [y_base, y_base + tick_h, y_base + tick_h, y_base],
            color="#111111", linewidth=lw, clip_on=False)
    ax.text(0.5 * (x1 + x2), y_base + tick_h - tick_h * 0.08, text,
            ha="center", va="bottom", fontsize=fontsize, fontweight="bold",
            color="#111111", clip_on=False)


def _style_classic_axes(ax, lw=1.65):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")
    ax.spines["left"].set_linewidth(lw)
    ax.spines["bottom"].set_linewidth(lw)
    ax.tick_params(axis="both", which="major", direction="out", length=5.0,
                   width=lw, colors="#111111", labelsize=13.5, pad=4)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    cmap_obj = plt.get_cmap(cmap_env) if cmap_env else None

    if recolor:
        pal = get_palette("auto")
        c_wt_bar = pal[1] if len(pal) > 1 else "#3C5488"
        c_wt_line = pal[1] if len(pal) > 1 else "#3C5488"
        c_ko_bar = pal[0]
        c_ko_line = pal[0]
        c_gate_txt = pal[2] if len(pal) > 2 else pal[0]
    else:
        c_wt_bar = "#343131"
        c_wt_line = "#111111"
        c_ko_bar = "#E9252B"
        c_ko_line = "#E41E24"
        c_gate_txt = "#26389B"

    # Match reference aspect ratio 1006 x 717 (1.403)
    fig = plt.figure(figsize=(10.06, 7.17), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Data (desensitized generic system metrics matching exact visual profile)
    # ------------------------------------------------------------------
    t_pts = np.array([0.0, 7.0, 11.0, 14.0])

    # Panel B: individual longitudinal response trajectories (n = 6 per group)
    wt_curves = np.array([
        [0.0, 84.0, 224.0, 306.0],
        [0.0, 80.0, 196.0, 422.0],
        [0.0, 74.0, 178.0, 366.0],
        [0.0, 69.0, 160.0, 326.0],
        [0.0, 58.0, 159.0, 255.0],
        [0.0, 76.0, 182.0, 435.0],
    ])
    ko_curves = np.array([
        [0.0, 36.0, 121.0, 176.0],
        [0.0, 35.0,  96.0, 164.0],
        [0.0, 31.0,  92.0, 160.0],
        [0.0, 33.0,  85.0, 159.0],
        [0.0, 29.0,  81.0, 156.0],
        [0.0, 27.0,  79.0, 151.0],
    ])

    wt_d14 = wt_curves[:, -1]
    ko_d14 = ko_curves[:, -1]
    wt_d14_mean, wt_d14_sem = wt_d14.mean(), wt_d14.std(ddof=1) / np.sqrt(len(wt_d14))
    ko_d14_mean, ko_d14_sem = ko_d14.mean(), ko_d14.std(ddof=1) / np.sqrt(len(ko_d14))

    # Panel D: gated high-response fraction at endpoint (n = 4 per group)
    wt_frac = np.array([10.5, 11.4, 11.7, 12.1])
    ko_frac = np.array([15.0, 17.1, 18.8, 21.1])
    wt_frac_mean, wt_frac_sem = wt_frac.mean(), wt_frac.std(ddof=1) / np.sqrt(len(wt_frac))
    ko_frac_mean, ko_frac_sem = ko_frac.mean(), ko_frac.std(ddof=1) / np.sqrt(len(ko_frac))

    # ------------------------------------------------------------------
    # Panel B (Top Row)
    # ------------------------------------------------------------------
    fig.text(0.032, 0.942, "B", fontsize=19.0, fontweight="bold", color="#111111", va="top")

    # B1: WT trajectory plot
    ax_b1 = fig.add_axes([0.132, 0.578, 0.255, 0.302])
    for row in wt_curves:
        ax_b1.plot(t_pts, row, color=c_wt_line, linewidth=1.80, solid_capstyle="round")
    ax_b1.set_xlim(0.0, 14.3)
    ax_b1.set_ylim(0.0, 505.0)
    ax_b1.set_xticks([0, 7, 14])
    ax_b1.set_yticks([0, 100, 200, 300, 400, 500])
    ax_b1.set_xlabel("时间 (d)", fontsize=15.0, labelpad=6, color="#111111")
    ax_b1.set_ylabel("等效体量 (mm³)", fontsize=15.0, labelpad=8, color="#111111")
    ax_b1.text(0.46, 0.87, "基准组 (A)", transform=ax_b1.transAxes,
               ha="center", va="center", fontsize=15.5, color="#111111")
    _style_classic_axes(ax_b1)

    # B2: KO trajectory plot
    ax_b2 = fig.add_axes([0.468, 0.578, 0.255, 0.302])
    for row in ko_curves:
        ax_b2.plot(t_pts, row, color=c_ko_line, linewidth=1.80, solid_capstyle="round")
    ax_b2.set_xlim(0.0, 14.3)
    ax_b2.set_ylim(0.0, 505.0)
    ax_b2.set_xticks([0, 7, 14])
    ax_b2.set_yticks([0, 100, 200, 300, 400, 500])
    ax_b2.set_xlabel("时间 (d)", fontsize=15.0, labelpad=6, color="#111111")
    ax_b2.text(0.48, 0.87, "调控组 (B)", transform=ax_b2.transAxes,
               ha="center", va="center", fontsize=15.5, color="#111111")
    _style_classic_axes(ax_b2)

    # B3: Day 14 summary bar chart
    ax_b3 = fig.add_axes([0.835, 0.578, 0.118, 0.302])
    bx = np.array([0.0, 1.0])
    ax_b3.bar(bx, [wt_d14_mean, ko_d14_mean], width=0.66,
              color=[c_wt_bar, c_ko_bar], edgecolor="#111111", linewidth=1.55, zorder=2)
    ax_b3.errorbar(bx, [wt_d14_mean, ko_d14_mean], yerr=[wt_d14_sem, ko_d14_sem],
                   fmt="none", ecolor="#111111", elinewidth=1.55, capsize=5.5, capthick=1.55, zorder=3)

    wt_jx = np.array([-0.19, 0.19, -0.06, 0.16, 0.0, -0.14])
    ko_jx = np.array([-0.18, 0.17, 0.04, -0.09, 0.13, -0.02])
    ax_b3.scatter(bx[0] + wt_jx, np.sort(wt_d14), s=36, marker="o",
                  color="#111111", edgecolors="#111111", linewidths=0.5, zorder=4)
    ax_b3.scatter(bx[1] + ko_jx, np.sort(ko_d14), s=34, marker="s",
                  color="#111111", edgecolors="#111111", linewidths=0.5, zorder=4)

    _draw_sig_bracket(ax_b3, 0.0, 1.0, 444.0, 22.0, "***", fontsize=16.0, lw=1.5)

    ax_b3.set_xlim(-0.62, 1.62)
    ax_b3.set_ylim(0.0, 505.0)
    ax_b3.set_xticks(bx)
    ax_b3.set_xticklabels(["基准", "调控"], fontsize=13.5)
    ax_b3.set_yticks([0, 100, 200, 300, 400, 500])
    ax_b3.set_ylabel("等效体量 (mm³)", fontsize=15.0, labelpad=6, color="#111111")
    ax_b3.set_title("第 14 天", fontsize=15.5, pad=11, color="#111111")
    _style_classic_axes(ax_b3)

    # ------------------------------------------------------------------
    # Panel D (Bottom Row)
    # ------------------------------------------------------------------
    fig.text(0.166, 0.452, "D", fontsize=19.0, fontweight="bold", color="#111111", va="top")

    rng = np.random.default_rng(2026)
    wt_fx, wt_fy = _sample_flow_distribution(rng, tail_weight=0.118, tail_mu_x=0.515, tail_sigma_x=0.095)
    ko_fx, ko_fy = _sample_flow_distribution(rng, tail_weight=0.220, tail_mu_x=0.562, tail_sigma_x=0.105)

    # Two square contour density boxes side by side
    y_bot, h_box, w_box = 0.112, 0.298, 0.205
    x_box1 = 0.218
    x_box2 = x_box1 + w_box + 0.011

    ax_d1 = fig.add_axes([x_box1, y_bot, w_box, h_box])
    _draw_contour_panel(ax_d1, wt_fx, wt_fy, "基准组 (A)", "10.2", c_gate_txt, cmap_obj, rng)

    ax_d2 = fig.add_axes([x_box2, y_bot, w_box, h_box])
    _draw_contour_panel(ax_d2, ko_fx, ko_fy, "调控组 (B)", "18.6", c_gate_txt, cmap_obj, rng)

    # FlowJo-style shared outer axes arrows (split by axis label, matching reference)
    ax_ov = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_ov.set_xlim(0.0, 1.0)
    ax_ov.set_ylim(0.0, 1.0)
    ax_ov.axis("off")

    # Vertical split arrow along left side of box 1
    vx = x_box1 - 0.019
    vy_mid = y_bot + h_box * 0.44
    ax_ov.plot([vx, vx], [y_bot + 0.004, vy_mid - 0.088], color="#111111", lw=1.85)
    ax_ov.text(vx, vy_mid, "特征信号 Y",
               rotation=90, ha="center", va="center", fontsize=14.8, color="#111111")
    ax_ov.annotate(
        "", xy=(vx, y_bot + h_box - 0.002),
        xytext=(vx, vy_mid + 0.088),
        arrowprops=dict(arrowstyle="-|>,head_width=0.38,head_length=0.58",
                        color="#111111", lw=1.85)
    )

    # Horizontal arrow along bottom spanning both boxes
    hy = y_bot - 0.036
    ax_ov.text(x_box1 + 0.072, hy, "特征信号 X",
               ha="center", va="center", fontsize=14.8, color="#111111")
    ax_ov.annotate(
        "", xy=(x_box2 + w_box - 0.002, hy),
        xytext=(x_box1 + 0.145, hy),
        arrowprops=dict(arrowstyle="-|>,head_width=0.38,head_length=0.58",
                        color="#111111", lw=1.85)
    )

    # D3: Bottom right summary bar chart
    ax_d3 = fig.add_axes([0.835, y_bot, 0.118, h_box])
    ax_d3.bar(bx, [wt_frac_mean, ko_frac_mean], width=0.66,
              color=[c_wt_bar, c_ko_bar], edgecolor="#111111", linewidth=1.55, zorder=2)
    ax_d3.errorbar(bx, [wt_frac_mean, ko_frac_mean], yerr=[wt_frac_sem, ko_frac_sem],
                   fmt="none", ecolor="#111111", elinewidth=1.55, capsize=5.5, capthick=1.55, zorder=3)

    wt_fjx = np.array([-0.19, -0.05, 0.08, 0.19])
    ko_fjx = np.array([0.0, 0.0, 0.0, 0.0])
    ax_d3.scatter(bx[0] + wt_fjx, wt_frac, s=36, marker="o",
                  color="#111111", edgecolors="#111111", linewidths=0.5, zorder=4)
    ax_d3.scatter(bx[1] + ko_fjx, ko_frac, s=34, marker="s",
                  color="#111111", edgecolors="#111111", linewidths=0.5, zorder=4)

    _draw_sig_bracket(ax_d3, 0.0, 1.0, 22.0, 1.05, "**", fontsize=16.0, lw=1.5)

    ax_d3.set_xlim(-0.62, 1.62)
    ax_d3.set_ylim(0.0, 25.4)
    ax_d3.set_xticks(bx)
    ax_d3.set_xticklabels(["基准", "调控"], fontsize=13.5)
    ax_d3.set_yticks([0, 5, 10, 15, 20, 25])
    ax_d3.set_ylabel("高值门控占比\n(% 筛选簇群中\n核心信号样本)",
                     fontsize=14.0, labelpad=8, linespacing=1.22, color="#111111")
    _style_classic_axes(ax_d3)

    # Invisible corner anchors to preserve exact 1006x717 canvas aspect under bbox_inches="tight"
    ax_ov.scatter([0.015, 0.985], [0.025, 0.975], s=0.1, alpha=0.0)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.04)
    plt.close(fig)


if __name__ == "__main__":
    main()
