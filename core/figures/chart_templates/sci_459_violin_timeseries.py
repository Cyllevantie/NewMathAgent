import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=float)


def _rgb_to_hex(rgb):
    rgb = np.clip(rgb, 0.0, 1.0)
    return "#{:02X}{:02X}{:02X}".format(int(rgb[0] * 255), int(rgb[1] * 255), int(rgb[2] * 255))


def _mix_hex(h, target, frac):
    return _rgb_to_hex(_hex_to_rgb(h) * (1.0 - frac) + np.array(target) * frac)


def _get_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = get_palette("auto")
        c1 = pal[0]
        c2 = pal[2] if len(pal) > 2 else (pal[1] if len(pal) > 1 else "#3C5488")
        c1_dark = _mix_hex(c1, [0.0, 0.0, 0.0], 0.25)
        c2_dark = _mix_hex(c2, [0.0, 0.0, 0.0], 0.22)
        c1_fill = _mix_hex(c1, [1.0, 1.0, 1.0], 0.72)
        c2_fill = _mix_hex(c2, [1.0, 1.0, 1.0], 0.72)
        if cmap_name:
            cm = plt.get_cmap(cmap_name)
            v_cmap = cm
            hist_color = _rgb_to_hex(cm(0.28)[:3])
            gray_diff = _rgb_to_hex(cm(0.60)[:3])
            violin_tint = cm(0.82)[:3]
        else:
            v_cmap = None
            hist_color = _mix_hex(c1, [0.0, 0.0, 0.0], 0.45)
            gray_diff = "#7A7D82"
            violin_tint = None
    elif cmap_name:
        cm = plt.get_cmap(cmap_name)
        c1 = _rgb_to_hex(cm(0.22)[:3])
        c2 = _rgb_to_hex(cm(0.76)[:3])
        c1_dark = _mix_hex(c1, [0.0, 0.0, 0.0], 0.22)
        c2_dark = _mix_hex(c2, [0.0, 0.0, 0.0], 0.22)
        c1_fill = _mix_hex(c1, [1.0, 1.0, 1.0], 0.72)
        c2_fill = _mix_hex(c2, [1.0, 1.0, 1.0], 0.72)
        v_cmap = cm
        hist_color = _rgb_to_hex(cm(0.45)[:3])
        gray_diff = "#7A7D82"
        violin_tint = cm(0.62)[:3]
    else:
        c1 = "#0095B2"
        c2 = "#E10071"
        c1_dark = "#006A7F"
        c2_dark = "#CA0065"
        c1_fill = "#BEE3EB"
        c2_fill = "#F5BDD9"
        v_cmap = None
        hist_color = "#000000"
        gray_diff = "#8F9297"
        violin_tint = None

    return {
        "c1": c1,
        "c2": c2,
        "c1_dark": c1_dark,
        "c2_dark": c2_dark,
        "c1_fill": c1_fill,
        "c2_fill": c2_fill,
        "v_cmap": v_cmap,
        "hist": hist_color,
        "diff_line": gray_diff,
        "violin_tint": violin_tint,
        "bracket": "#94969B",
        "connector": "#4A4A4D",
    }


def _gen_dense_trajectory(seed, n_steps=2600):
    rng = np.random.default_rng(seed)
    x, y = 0.5, 0.5
    ang = rng.uniform(0, 2 * np.pi)
    xs = np.empty(n_steps)
    ys = np.empty(n_steps)
    for i in range(n_steps):
        if rng.random() < 0.055:
            ang += rng.uniform(-1.7, 1.7)
        else:
            ang += rng.normal(0.0, 0.20)
        step = rng.uniform(0.020, 0.036)
        nx = x + step * np.cos(ang)
        ny = y + step * np.sin(ang)
        if nx < 0.032 or nx > 0.968:
            ang = np.pi - ang + rng.normal(0.0, 0.32)
            nx = np.clip(nx, 0.032, 0.968)
        if ny < 0.032 or ny > 0.968:
            ang = -ang + rng.normal(0.0, 0.32)
            ny = np.clip(ny, 0.032, 0.968)
        x, y = nx, ny
        xs[i] = x
        ys[i] = y
    w_t = np.linspace(0, 4 * 8, 560)
    side = np.floor(w_t) % 4
    frac = w_t - np.floor(w_t)
    jitter = rng.normal(0.0, 0.015, size=w_t.shape)
    wx = np.where(side == 0, frac, np.where(side == 1, 0.955 + jitter, np.where(side == 2, 1 - frac, 0.045 + jitter)))
    wy = np.where(side == 0, 0.045 + jitter, np.where(side == 1, frac, np.where(side == 2, 0.955 + jitter, 1 - frac)))
    wx = np.clip(wx, 0.025, 0.975)
    wy = np.clip(wy, 0.025, 0.975)
    return xs, ys, wx, wy


def _gen_wall_trajectory(seed, n_laps=22):
    rng = np.random.default_rng(seed)
    pts_x, pts_y = [], []
    for _ in range(n_laps):
        k = 60
        for s in range(4):
            t = np.linspace(0.03, 0.97, k)
            off = rng.uniform(0.018, 0.058) + rng.normal(0, 0.008, k)
            off = np.clip(off, 0.015, 0.075)
            # Corner rounding
            corner_boost = 0.02 * np.exp(-((t - 0.03) / 0.07) ** 2) + 0.02 * np.exp(-((t - 0.97) / 0.07) ** 2)
            if s == 0:
                px = t
                py = off + corner_boost * rng.uniform(0.2, 1.0)
            elif s == 1:
                px = 1.0 - (off + corner_boost * rng.uniform(0.2, 1.0))
                py = t
            elif s == 2:
                px = 1.0 - t
                py = 1.0 - (off + corner_boost * rng.uniform(0.2, 1.0))
            else:
                px = off + corner_boost * rng.uniform(0.2, 1.0)
                py = 1.0 - t
            pts_x.append(px)
            pts_y.append(py)
    return np.concatenate(pts_x), np.concatenate(pts_y)


def _draw_bezier_connector(fig, p0, p1, c1, c2, color, lw=1.25):
    verts = [p0, c1, c2, p1]
    codes = [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4]
    path = MplPath(verts, codes)
    patch = mpatches.PathPatch(
        path,
        facecolor="none",
        edgecolor=color,
        lw=lw,
        linestyle=(0, (3.2, 1.8)),
        transform=fig.transFigure,
        clip_on=False,
        zorder=8,
    )
    fig.add_artist(patch)


def _draw_violin_group(ax, x_pos, ys, x_offsets, markers, fill_c, edge_c, violin_tint=None,
                       gray_span=(0.0, 6.0), gray_bw=0.46, boot_bw=0.48, max_hw_gray=0.31, max_hw_boot=0.25):
    ys = np.asarray(ys, dtype=float)
    mean_y = float(np.mean(ys))

    # 1. Outer soft multi-layer gray data density violin
    y_grid = np.linspace(gray_span[0], gray_span[1], 240)
    kde = gaussian_kde(ys, bw_method=gray_bw)
    dens = kde(y_grid)
    dens = dens / (dens.max() + 1e-12)

    base_gray = np.array([0.82, 0.83, 0.84]) if violin_tint is None else (np.array(violin_tint) * 0.55 + 0.45)
    layers = [
        (1.00, 0.24),
        (0.76, 0.34),
        (0.54, 0.44),
        (0.32, 0.54),
    ]
    for scale, alpha in layers:
        hw = dens * max_hw_gray * scale
        ax.fill_betweenx(
            y_grid,
            x_pos - hw,
            x_pos + hw,
            facecolor=base_gray,
            edgecolor="none",
            alpha=alpha,
            zorder=1,
        )

    # 2. Vertical range stem inside violin
    ax.plot([x_pos, x_pos], [ys.min() - 0.15, ys.max() + 0.15], color=edge_c, lw=1.6, zorder=2.5)

    # 3. Foreground hollow colored KDE outline (compact mean-focused distribution)
    rng = np.random.default_rng(int(abs(x_pos * 1000 + mean_y * 100)))
    boot_means = rng.choice(ys, size=(2000, len(ys)), replace=True).mean(axis=1)
    b_low = max(ys.min() - 0.25, boot_means.min() - 0.65)
    b_high = min(ys.max() + 0.25, boot_means.max() + 0.65)
    b_grid = np.linspace(b_low, b_high, 200)
    bkde = gaussian_kde(boot_means, bw_method=boot_bw)
    bdens = bkde(b_grid)
    bdens = bdens / (bdens.max() + 1e-12)
    # Taper softly to zero at exact endpoints
    taper = np.sin(np.linspace(0, np.pi, len(b_grid))) ** 0.45
    hw_b = bdens * max_hw_boot * taper

    ax.plot(x_pos - hw_b, b_grid, color=edge_c, lw=1.95, solid_capstyle="round", zorder=3)
    ax.plot(x_pos + hw_b, b_grid, color=edge_c, lw=1.95, solid_capstyle="round", zorder=3)

    # 4. Individual scatter markers (squares & circles with crisp black edges)
    for dx, yv, mk in zip(x_offsets, ys, markers):
        sz = 62 if mk == "s" else 70
        ax.scatter(
            [x_pos + dx],
            [yv],
            s=sz,
            marker=mk,
            facecolor=fill_c,
            edgecolor="#000000",
            linewidths=1.45,
            zorder=5,
        )

    return mean_y


def _draw_perm_histogram(ax, x_spine, y_zero, diff_val, bin_edges_down, widths, hist_c, diff_line_c, bracket_c):
    # Right-aligned vertical spine spanning 0 to 4 downward
    ax.plot([x_spine, x_spine], [y_zero, y_zero - 4.0], color="#111111", lw=1.25, zorder=4)
    # Rightward tick marks at 0, 2, 4 (extended clear of histogram bars)
    for dv, lbl in [(0.0, "0"), (2.0, ""), (4.0, "4")]:
        ty = y_zero - dv
        ax.plot([x_spine, x_spine + 0.235], [ty, ty], color="#111111", lw=1.2, zorder=2.5)
        if lbl:
            ax.text(x_spine + 0.295, ty, lbl, va="center", ha="left", fontsize=11.5, color="#111111")

    # Stepped black horizontal histogram extending rightward from x_spine downward from y_zero
    for i in range(len(widths)):
        y_top = y_zero - bin_edges_down[i]
        y_bot = y_zero - bin_edges_down[i + 1]
        h = y_top - y_bot
        rect = mpatches.Rectangle(
            (x_spine, y_bot),
            widths[i],
            h + 0.004,
            facecolor=hist_c,
            edgecolor="none",
            zorder=3.5,
        )
        ax.add_patch(rect)

    # Gray dashed horizontal line aligned at observed difference
    y_diff = y_zero - diff_val
    ax.plot([x_spine - 0.02, x_spine + 0.245], [y_diff, y_diff],
            color=diff_line_c, lw=1.75, linestyle=(0, (2.2, 1.8)), zorder=4.5)

    # Significance label above histogram
    ax.text(x_spine + 0.14, 8.75, "不显著", ha="center", va="center", fontsize=11.5, color="#111111")


def _draw_comparison_bracket(ax, x_center, y_top, y_bot, c_top_txt, c_bot_txt, bracket_c):
    half_w = 0.42
    ax.plot([x_center - half_w, x_center - half_w], [y_bot, y_top], color=bracket_c, lw=1.8, clip_on=False)
    ax.plot([x_center + half_w, x_center + half_w], [y_bot, y_top], color=bracket_c, lw=1.8, clip_on=False)

    ax.text(x_center, y_top - 0.55, "干预组\n通道 B", ha="center", va="top",
            fontsize=11.2, color=c_top_txt, linespacing=1.18)
    # Centered minus bar
    y_mid = (y_top + y_bot) * 0.5
    ax.plot([x_center - 0.09, x_center + 0.09], [y_mid, y_mid], color=bracket_c, lw=1.6, clip_on=False)
    ax.text(x_center, y_bot + 0.45, "对照组\n通道 A", ha="center", va="bottom",
            fontsize=11.2, color=c_bot_txt, linespacing=1.18)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    pal = _get_colors()
    c1, c2 = pal["c1"], pal["c2"]
    c1_dark, c2_dark = pal["c1_dark"], pal["c2_dark"]
    c1_fill, c2_fill = pal["c1_fill"], pal["c2_fill"]

    fig = plt.figure(figsize=(11.96, 5.21), facecolor="#FFFFFF")

    # =========================================================================
    # Panel g: Normalized Speed Time Series with Confidence Bands & Box Insets
    # =========================================================================
    ax_g = fig.add_axes([0.118, 0.253, 0.285, 0.599])
    x = np.arange(8, dtype=float)
    y_ctrl = np.array([1.00, 2.48, 3.18, 3.31, 3.29, 3.61, 3.63, 4.00])
    s_ctrl = np.array([0.00, 0.52, 0.65, 0.75, 0.71, 0.78, 0.82, 0.84])

    y_int = np.array([1.00, 1.85, 3.38, 2.93, 3.10, 2.71, 3.13, 3.65])
    s_int = np.array([0.00, 0.30, 0.36, 0.16, 0.25, 0.14, 0.32, 0.42])

    # Confidence bands (no edges)
    ax_g.fill_between(x, y_ctrl - s_ctrl, y_ctrl + s_ctrl, color=c1_fill, alpha=0.88, edgecolor="none", zorder=1)
    ax_g.fill_between(x, y_int - s_int, y_int + s_int, color=c2_fill, alpha=0.72, edgecolor="none", zorder=1.5)
    # Re-tint overlapping area softly for authentic layered blend
    ax_g.fill_between(x, np.maximum(y_ctrl - s_ctrl, y_int - s_int),
                      np.minimum(y_ctrl + s_ctrl, y_int + s_int),
                      color=_mix_hex(c1_fill, _hex_to_rgb(c2_fill), 0.48), alpha=0.55, edgecolor="none", zorder=1.8)

    # Lines and circular markers
    ax_g.plot(x, y_ctrl, color=c1, lw=3.0, marker="o", ms=6.6,
              markerfacecolor=c1, markeredgecolor=c1, zorder=3)
    ax_g.plot(x, y_int, color=c2, lw=3.0, marker="o", ms=6.6,
              markerfacecolor=c2, markeredgecolor=c2, zorder=3.5)

    ax_g.set_xlim(-0.40, 7.38)
    ax_g.set_ylim(0.88, 5.08)
    ax_g.set_yticks([1.0, 2.0, 3.0, 4.0, 5.0])
    ax_g.set_yticklabels(["1.0", "2.0", "3.0", "4.0", "5.0"], fontsize=11.5, color="#111111")
    ax_g.set_xticks(x)
    ax_g.set_xticklabels(["基线", "1", "2", "3", "4", "5", "6", "7"], fontsize=11.5, color="#111111")
    ax_g.set_ylabel("归一化速率", fontsize=12.5, labelpad=8, color="#111111")

    ax_g.spines["top"].set_visible(False)
    ax_g.spines["right"].set_visible(False)
    ax_g.spines["bottom"].set_visible(True)
    ax_g.spines["bottom"].set_bounds(-0.35, 7.05)
    ax_g.spines["bottom"].set_linewidth(1.15)
    ax_g.spines["bottom"].set_color("#111111")
    ax_g.spines["left"].set_bounds(1.0, 5.0)
    ax_g.spines["left"].set_linewidth(1.15)
    ax_g.spines["left"].set_color("#111111")
    ax_g.tick_params(axis="y", length=5.5, width=1.15, color="#111111", pad=5)
    ax_g.tick_params(axis="x", length=5.5, width=1.15, color="#111111", pad=5)

    # Horizontal bar under 1..7 and phase label
    bar_y = 0.25
    ax_g.plot([0.82, 7.22], [bar_y, bar_y], color="#111111", lw=1.25, clip_on=False)
    ax_g.text(4.02, -0.02, "持续加载阶段", ha="center", va="top", fontsize=11.8, color="#111111", clip_on=False)

    # Inset trajectory square boxes (exact pixel-square aspect: w * 11.96/5.21 = h)
    sq_w = 0.060
    sq_h = sq_w * (11.96 / 5.21)

    # Top-left pair (dense crisscrossing exploratory trajectories)
    tl_y = 0.742
    tl_x1 = 0.130
    tl_x2 = tl_x1 + sq_w + 0.0055
    for bx, bcol, seed in [(tl_x1, c1, 41), (tl_x2, c2, 73)]:
        ax_ins = fig.add_axes([bx, tl_y, sq_w, sq_h])
        xs_t, ys_t, wx_t, wy_t = _gen_dense_trajectory(seed, n_steps=2600)
        ax_ins.plot(xs_t, ys_t, color=bcol, lw=1.10, alpha=0.95)
        ax_ins.plot(wx_t, wy_t, color=bcol, lw=1.80, alpha=0.95)
        ax_ins.set_xlim(0.0, 1.0)
        ax_ins.set_ylim(0.0, 1.0)
        ax_ins.axis("off")

    # Dashed baseline bar below top-left boxes + S-curve connector down to Saline dot
    line_y_tl = tl_y - 0.011
    fig.add_artist(plt.Line2D([tl_x1, tl_x2 + sq_w], [line_y_tl, line_y_tl],
                              color=pal["connector"], lw=1.35, linestyle=(0, (3.2, 1.8)),
                              transform=fig.transFigure))
    p_tl_start = (tl_x1 + sq_w * 0.92, line_y_tl)
    disp_p0 = ax_g.transData.transform((0.0, 1.32))
    p_tl_end = tuple(fig.transFigure.inverted().transform(disp_p0))
    _draw_bezier_connector(
        fig,
        p_tl_start,
        p_tl_end,
        (p_tl_start[0] - 0.005, line_y_tl - 0.075),
        (p_tl_end[0] - 0.004, p_tl_end[1] + 0.25),
        pal["connector"],
        lw=1.3,
    )

    # Bottom-right pair (hollow wall-hugging trajectories)
    br_y = 0.282
    br_x1 = 0.268
    br_x2 = br_x1 + sq_w + 0.0055
    for bx, bcol, seed in [(br_x1, c1, 107), (br_x2, c2, 211)]:
        ax_ins = fig.add_axes([bx, br_y, sq_w, sq_h])
        wx_t, wy_t = _gen_wall_trajectory(seed, n_laps=26)
        ax_ins.plot(wx_t, wy_t, color=bcol, lw=1.45, alpha=0.92)
        ax_ins.set_xlim(0.0, 1.0)
        ax_ins.set_ylim(0.0, 1.0)
        ax_ins.axis("off")

    # Dashed baseline bar above bottom-right boxes + S-curve connector up to day 7 lower band
    line_y_br = br_y + sq_h + 0.011
    fig.add_artist(plt.Line2D([br_x1, br_x2 + sq_w], [line_y_br, line_y_br],
                              color=pal["connector"], lw=1.35, linestyle=(0, (3.2, 1.8)),
                              transform=fig.transFigure))
    p_br_start = (br_x1 + sq_w * 1.15, line_y_br)
    disp_p7 = ax_g.transData.transform((7.0, 3.08))
    p_br_end = tuple(fig.transFigure.inverted().transform(disp_p7))
    _draw_bezier_connector(
        fig,
        p_br_start,
        p_br_end,
        (p_br_start[0] + 0.005, line_y_br + 0.070),
        (p_br_end[0] + 0.002, p_br_end[1] - 0.055),
        pal["connector"],
        lw=1.3,
    )

    # =========================================================================
    # Shared vertical geometry for Panels h & i (exact scale alignment)
    # =========================================================================
    y_bot_hi = -8.8
    y_top_hi = 11.8
    # Align y=0 at ~0.411 and y=10 at ~0.785 -> 0.0374 per unit
    h_frac = (y_top_hi - y_bot_hi) * 0.0374
    b_frac = 0.411 - (0.0 - y_bot_hi) * 0.0374

    # =========================================================================
    # Panel h: 初始响应阶段 (Initial response / Hyperlocomotion)
    # =========================================================================
    ax_h = fig.add_axes([0.493, b_frac, 0.232, h_frac])
    ax_h.set_xlim(-0.08, 2.08)
    ax_h.set_ylim(y_bot_hi, y_top_hi)

    ys_h_ctrl = [0.95, 1.40, 1.68, 2.15, 3.22, 4.50]
    xo_h_ctrl = [-0.08, 0.10, -0.01, -0.10, 0.01, 0.01]
    mk_h_ctrl = ["s", "s", "s", "o", "o", "s"]

    ys_h_int = [0.78, 0.85, 1.56, 1.98, 2.10, 2.52]
    xo_h_int = [-0.08, 0.09, 0.00, -0.10, 0.10, 0.00]
    mk_h_int = ["o", "s", "s", "s", "o", "o"]

    m_h_ctrl = _draw_violin_group(
        ax_h, 0.30, ys_h_ctrl, xo_h_ctrl, mk_h_ctrl, c1, c1_dark,
        violin_tint=pal["violin_tint"], gray_span=(-0.4, 6.2), gray_bw=0.50, boot_bw=0.52,
        max_hw_gray=0.25, max_hw_boot=0.23,
    )
    m_h_int = _draw_violin_group(
        ax_h, 0.90, ys_h_int, xo_h_int, mk_h_int, c2, c2_dark,
        violin_tint=pal["violin_tint"], gray_span=(-0.2, 3.8), gray_bw=0.46, boot_bw=0.48,
        max_hw_gray=0.25, max_hw_boot=0.23,
    )

    x_spine_h = 1.42
    # Mean horizontal dashed lines extending to difference axis
    ax_h.plot([0.12, x_spine_h - 0.03], [m_h_ctrl, m_h_ctrl], color=c1_dark, lw=1.7,
              linestyle=(0, (2.2, 1.8)), zorder=2.2)
    ax_h.plot([0.74, x_spine_h - 0.03], [m_h_int, m_h_int], color=c2_dark, lw=1.7,
              linestyle=(0, (2.2, 1.8)), zorder=2.2)

    # Stepped black permutation histogram starting flat at 0 downward to ~1.55
    bins_h = np.linspace(0.0, 1.60, 13)
    widths_h = np.array([0.205, 0.192, 0.175, 0.155, 0.132, 0.110, 0.088, 0.068, 0.048, 0.032, 0.018, 0.008])
    _draw_perm_histogram(ax_h, x_spine_h, m_h_ctrl, m_h_ctrl - m_h_int, bins_h, widths_h,
                         pal["hist"], pal["diff_line"], pal["bracket"])

    _draw_comparison_bracket(ax_h, x_spine_h + 0.18, -3.0, -8.55, c2_dark, c1_dark, pal["bracket"])

    ax_h.set_yticks([0, 5, 10])
    ax_h.set_yticklabels(["0", "5", "10"], fontsize=11.5, color="#111111")
    ax_h.set_xticks([])
    ax_h.set_ylabel("归一化速率", fontsize=12.5, labelpad=8, color="#111111")
    ax_h.spines["top"].set_visible(False)
    ax_h.spines["right"].set_visible(False)
    ax_h.spines["bottom"].set_visible(False)
    ax_h.spines["left"].set_bounds(0, 10)
    ax_h.spines["left"].set_linewidth(1.15)
    ax_h.spines["left"].set_color("#111111")
    ax_h.tick_params(axis="y", length=5.5, width=1.15, color="#111111", pad=5)
    ax_h.text(0.86, 11.45, "初始响应阶段", ha="center", va="bottom", fontsize=12.8, color="#111111")

    # =========================================================================
    # Panel i: 强化响应阶段 (Sensitization)
    # =========================================================================
    ax_i = fig.add_axes([0.742, b_frac, 0.232, h_frac])
    ax_i.set_xlim(-0.08, 2.08)
    ax_i.set_ylim(y_bot_hi, y_top_hi)

    ys_i_ctrl = [1.98, 2.75, 3.18, 3.22, 5.65, 7.25]
    xo_i_ctrl = [0.00, 0.00, 0.10, -0.10, 0.00, 0.00]
    mk_i_ctrl = ["s", "s", "o", "s", "o", "s"]

    ys_i_int = [2.55, 2.65, 3.60, 3.98, 4.30, 4.55]
    xo_i_int = [0.07, -0.07, 0.00, 0.11, -0.09, 0.00]
    mk_i_int = ["s", "s", "o", "s", "o", "o"]

    m_i_ctrl = _draw_violin_group(
        ax_i, 0.30, ys_i_ctrl, xo_i_ctrl, mk_i_ctrl, c1, c1_dark,
        violin_tint=pal["violin_tint"], gray_span=(-0.1, 10.2), gray_bw=0.45, boot_bw=0.48,
        max_hw_gray=0.25, max_hw_boot=0.24,
    )
    m_i_int = _draw_violin_group(
        ax_i, 0.90, ys_i_int, xo_i_int, mk_i_int, c2, c2_dark,
        violin_tint=pal["violin_tint"], gray_span=(1.5, 5.8), gray_bw=0.46, boot_bw=0.48,
        max_hw_gray=0.25, max_hw_boot=0.24,
    )

    x_spine_i = 1.42
    ax_i.plot([0.10, x_spine_i - 0.03], [m_i_ctrl, m_i_ctrl], color=c1_dark, lw=1.7,
              linestyle=(0, (2.2, 1.8)), zorder=2.2)
    ax_i.plot([0.74, x_spine_i - 0.03], [m_i_int, m_i_int], color=c2_dark, lw=1.7,
              linestyle=(0, (2.2, 1.8)), zorder=2.2)

    bins_i = np.linspace(0.0, 2.25, 16)
    widths_i = np.array([0.205, 0.192, 0.180, 0.164, 0.148, 0.132, 0.116, 0.100,
                         0.085, 0.070, 0.056, 0.044, 0.032, 0.020, 0.010])
    _draw_perm_histogram(ax_i, x_spine_i, m_i_ctrl, m_i_ctrl - m_i_int, bins_i, widths_i,
                         pal["hist"], pal["diff_line"], pal["bracket"])

    _draw_comparison_bracket(ax_i, x_spine_i + 0.18, -3.0, -8.55, c2_dark, c1_dark, pal["bracket"])

    ax_i.set_yticks([])
    ax_i.set_xticks([])
    for sp in ("top", "right", "bottom", "left"):
        ax_i.spines[sp].set_visible(False)
    ax_i.text(0.86, 11.45, "强化响应阶段", ha="center", va="bottom", fontsize=12.8, color="#111111")

    # =========================================================================
    # Panel letters (Nature bold lowercase)
    # =========================================================================
    fig.text(0.042, 0.892, "g", fontsize=19, fontweight="bold", color="#000000", ha="left", va="bottom")
    fig.text(0.415, 0.892, "h", fontsize=19, fontweight="bold", color="#000000", ha="left", va="bottom")
    fig.text(0.732, 0.892, "i", fontsize=19, fontweight="bold", color="#000000", ha="left", va="bottom")

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
