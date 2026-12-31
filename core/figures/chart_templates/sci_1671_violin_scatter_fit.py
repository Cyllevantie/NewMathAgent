import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.lines import Line2D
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


def resolve_colors():
    """Return plot colors supporting default 1:1 fidelity and theme recolor mode."""
    recolor_env = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        c_gray = mcolors.to_hex(cmap(0.20))
        c_orange = mcolors.to_hex(cmap(0.80))
        c_teal = mcolors.to_hex(cmap(0.50))
        return c_gray, c_orange, c_teal, 0.72, 0.72

    if recolor_env:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = (pal + ["#3C5488", "#E64B35", "#00A087"])[:3]
        return pal[0], pal[1], pal[2], 0.72, 0.72

    # Exact reference colors (default mode)
    return "#7F7F7F", "#F79A1E", "#009E9B", 0.0, 0.0


def _half_widths_at(y_vals, y_grid, half_w):
    return np.interp(y_vals, y_grid, half_w)


def _beeswarm_offsets(y_vals, max_half_w_fn, x_step=0.056, y_tol=0.048, y_span=100.0):
    """Deterministic symmetric beeswarm offsets keeping points neat inside a violin or bar."""
    y_arr = np.asarray(y_vals, dtype=float)
    order = np.argsort(y_arr)
    offsets = np.zeros_like(y_arr)
    placed = []  # (y_norm, x_off)

    for idx in order:
        y = y_arr[idx]
        yn = y / max(y_span, 1e-6)
        hw = float(max_half_w_fn(y))
        limit = max(hw * 0.78, 0.0)

        # Candidate positions: 0, +s, -s, +2s, -2s, ...
        candidates = [0.0]
        k = 1
        while k * x_step <= limit + x_step * 0.6:
            candidates.append(k * x_step)
            candidates.append(-k * x_step)
            k += 1

        chosen = 0.0
        found = False
        for c in candidates:
            if abs(c) > limit + 1e-6 and abs(c) > 0.0:
                continue
            ok = True
            for py, px in placed:
                dy = (yn - py) / y_tol
                dx = (c - px) / x_step
                if dy * dy + dx * dx < 0.96:
                    ok = False
                    break
            if ok:
                chosen = c
                found = True
                break

        if not found:
            # Pick candidate with largest minimum distance inside limit
            best_score = -1.0
            for c in candidates:
                if abs(c) > max(limit, 0.015):
                    continue
                if not placed:
                    chosen = c
                    break
                dmin = min(
                    ((yn - py) / y_tol) ** 2 + ((c - px) / x_step) ** 2
                    for py, px in placed
                )
                if dmin > best_score:
                    best_score = dmin
                    chosen = c

        offsets[idx] = chosen
        placed.append((yn, chosen))

    return offsets


def draw_prism_violin(
    ax,
    center_x,
    values,
    dot_color,
    fill_alpha=0.0,
    width=0.33,
    bw_method=0.45,
    dot_size=26,
    y_span=80.0,
    x_step=0.068,
    y_tol=0.042,
):
    """Draw a GraphPad Prism-style truncated violin with median/quartile lines and beeswarm points."""
    vals = np.asarray(values, dtype=float)
    vmin, vmax = float(np.min(vals)), float(np.max(vals))
    q1, med, q3 = np.percentile(vals, [25, 50, 75])

    y_grid = np.linspace(vmin, vmax, 240)
    kde = gaussian_kde(vals, bw_method=bw_method)
    dens = kde(y_grid)
    dens_max = float(np.max(dens))
    if dens_max <= 0:
        dens = np.ones_like(y_grid)
        dens_max = 1.0
    half_w = (dens / dens_max) * width

    # Build closed polygon with slightly flat top/bottom caps like Prism truncated violins
    xs_left = center_x - half_w
    xs_right = center_x + half_w[::-1]
    ys_poly = np.concatenate([y_grid, y_grid[::-1]])
    xs_poly = np.concatenate([xs_left, xs_right])

    if fill_alpha > 0:
        face_col = mcolors.to_rgba(dot_color, alpha=fill_alpha)
    else:
        face_col = "#FFFFFF"

    ax.fill(
        xs_poly,
        ys_poly,
        facecolor=face_col,
        edgecolor="#000000",
        linewidth=1.15,
        zorder=2,
        clip_on=False,
    )

    # Quartile lines (dashed, clipped to violin width)
    for q_val in (q1, q3):
        hw_q = float(_half_widths_at(q_val, y_grid, half_w))
        if hw_q > 0.01:
            ax.plot(
                [center_x - hw_q * 0.96, center_x + hw_q * 0.96],
                [q_val, q_val],
                color="#000000",
                linewidth=0.95,
                linestyle=(0, (2.2, 1.5)),
                zorder=3,
            )

    # Median line (solid, clipped to violin width)
    hw_m = float(_half_widths_at(med, y_grid, half_w))
    if hw_m > 0.01:
        ax.plot(
            [center_x - hw_m * 0.98, center_x + hw_m * 0.98],
            [med, med],
            color="#000000",
            linewidth=1.25,
            zorder=3.2,
        )

    # Beeswarm scatter points inside the violin
    def hw_fn(y):
        return float(_half_widths_at(y, y_grid, half_w))

    x_offs = _beeswarm_offsets(
        vals,
        max_half_w_fn=hw_fn,
        x_step=x_step,
        y_tol=y_tol,
        y_span=y_span,
    )
    ax.scatter(
        center_x + x_offs,
        vals,
        s=dot_size,
        facecolor=dot_color,
        edgecolor="#111111",
        linewidth=0.80,
        zorder=4,
        clip_on=False,
    )


def draw_bar_scatter(
    ax,
    center_x,
    values,
    dot_color,
    fill_alpha=0.0,
    bar_width=0.58,
    dot_size=26,
    y_span=15.0,
    x_step=0.088,
    y_tol=0.044,
):
    """Draw a mean +/- SD bar plot with overlaid beeswarm individual data points."""
    vals = np.asarray(values, dtype=float)
    mean = float(np.mean(vals))
    sd = float(np.std(vals, ddof=1))

    if fill_alpha > 0:
        face_col = mcolors.to_rgba(dot_color, alpha=fill_alpha)
    else:
        face_col = "#FFFFFF"

    ax.bar(
        center_x,
        mean,
        width=bar_width,
        facecolor=face_col,
        edgecolor="#000000",
        linewidth=1.15,
        zorder=2,
    )

    # Mean +/- SD error bar (clipped cleanly at 0 on lower side if needed)
    err_low = min(sd, mean)
    err_high = sd
    cap_w = bar_width * 0.28
    ax.plot(
        [center_x, center_x],
        [mean - err_low, mean + err_high],
        color="#000000",
        linewidth=1.05,
        zorder=3,
    )
    ax.plot(
        [center_x - cap_w, center_x + cap_w],
        [mean + err_high, mean + err_high],
        color="#000000",
        linewidth=1.05,
        zorder=3,
    )
    if err_low > 1e-6:
        ax.plot(
            [center_x - cap_w, center_x + cap_w],
            [mean - err_low, mean - err_low],
            color="#000000",
            linewidth=1.05,
            zorder=3,
        )

    # Beeswarm scatter inside bar width
    def hw_fn(_y):
        return bar_width * 0.44

    x_offs = _beeswarm_offsets(
        vals,
        max_half_w_fn=hw_fn,
        x_step=x_step,
        y_tol=y_tol,
        y_span=y_span,
    )
    ax.scatter(
        center_x + x_offs,
        vals,
        s=dot_size,
        facecolor=dot_color,
        edgecolor="#111111",
        linewidth=0.80,
        zorder=4,
        clip_on=False,
    )


def draw_sig(ax, x1, x2, y, label, y_span, is_text=False):
    """Draw a simple horizontal significance bracket with centered label."""
    ax.plot([x1, x2], [y, y], color="#000000", linewidth=1.1, zorder=5, clip_on=False)
    xm = 0.5 * (x1 + x2)
    if is_text:
        ax.text(
            xm,
            y + 0.025 * y_span,
            label,
            ha="center",
            va="bottom",
            fontsize=11.5,
            fontweight="normal",
            color="#000000",
            clip_on=False,
        )
    else:
        ax.text(
            xm,
            y + 0.002 * y_span,
            label,
            ha="center",
            va="bottom",
            fontsize=14.5,
            fontweight="bold",
            color="#000000",
            clip_on=False,
        )


def style_axes(ax, ylim, yticks, xticks, xlabels, ylabel):
    """Apply clean publication-grade Prism/Immunity axes styling."""
    ax.set_ylim(*ylim)
    ax.set_yticks(yticks)
    ax.set_xticks(xticks)
    ax.set_xticklabels(xlabels, fontsize=11.2, color="#000000")
    ax.set_ylabel(ylabel, fontsize=11.8, color="#000000", labelpad=4)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.2)
    ax.spines["bottom"].set_linewidth(1.2)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")

    ax.tick_params(
        axis="y",
        which="major",
        direction="out",
        length=4.5,
        width=1.15,
        labelsize=10.8,
        colors="#000000",
        pad=3.5,
    )
    ax.tick_params(
        axis="x",
        which="major",
        direction="out",
        length=4.5,
        width=1.15,
        colors="#000000",
        pad=4.0,
    )
    ax.set_facecolor("#FFFFFF")


def add_top_legend(ax, color1, label1, color2, label2, y_anchor=1.06):
    handles = [
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=color1,
            markeredgecolor="#111111",
            markeredgewidth=0.80,
            markersize=6.4,
            label=label1,
        ),
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=color2,
            markeredgecolor="#111111",
            markeredgewidth=0.80,
            markersize=6.4,
            label=label2,
        ),
    ]
    ax.legend(
        handles=handles,
        loc="lower left",
        bbox_to_anchor=(-0.02, y_anchor),
        frameon=False,
        fontsize=10.8,
        handletextpad=0.35,
        labelspacing=0.40,
        borderpad=0.0,
        borderaxespad=0.0,
    )


def add_panel_label(ax, letter, dx=-0.38, dy=1.22):
    ax.text(
        dx,
        dy,
        letter,
        transform=ax.transAxes,
        fontsize=16.5,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="bottom",
        clip_on=False,
    )


def main():
    c_gray, c_orange, c_teal, v_alpha, b_alpha = resolve_colors()

    # Figure size matched to reference aspect ratio 2897x1856 (AR=1.561)
    fig, axes = plt.subplots(2, 4, figsize=(11.75, 8.38), facecolor="#FFFFFF")
    fig.subplots_adjust(
        left=0.068,
        right=0.985,
        top=0.865,
        bottom=0.065,
        wspace=0.45,
        hspace=0.52,
    )

    # ------------------------------------------------------------------
    # Panel A: 同侧通道 (Ipsilateral)
    # ------------------------------------------------------------------
    ax = axes[0, 0]
    a_d0 = [3, 15, 21, 23, 24, 27, 29, 31]
    a_d7 = [25, 31, 45, 48, 49, 59, 66]
    draw_prism_violin(
        ax, 0.0, a_d0, c_gray, fill_alpha=v_alpha, width=0.34, bw_method=0.42, dot_size=30, y_span=80.0, x_step=0.095, y_tol=0.046
    )
    draw_prism_violin(
        ax, 1.0, a_d7, c_orange, fill_alpha=v_alpha, width=0.34, bw_method=0.42, dot_size=30, y_span=80.0, x_step=0.095, y_tol=0.046
    )
    draw_sig(ax, 0.0, 1.0, 71.0, "**", 80.0)
    ax.set_xlim(-0.75, 1.75)
    style_axes(
        ax,
        ylim=(0, 82),
        yticks=[0, 20, 40, 60, 80],
        xticks=[0.0, 1.0],
        xlabels=["T0(R)", "T7(R)"],
        ylabel="脉冲计数 (0~20 min)",
    )
    ax.set_title("同侧通道", fontsize=12.5, color="#000000", pad=14)
    add_panel_label(ax, "A", dx=-0.38, dy=1.16)

    # ------------------------------------------------------------------
    # Panel B: 对侧通道 (Contralateral)
    # ------------------------------------------------------------------
    ax = axes[0, 1]
    b_d0 = [7, 19, 25, 26, 26.5, 28, 29.5, 36]
    b_d7 = [13, 18.5, 20, 21, 39.5, 41.5, 45, 46]
    draw_prism_violin(
        ax, 0.0, b_d0, c_gray, fill_alpha=v_alpha, width=0.34, bw_method=0.40, dot_size=30, y_span=80.0, x_step=0.095, y_tol=0.046
    )
    draw_prism_violin(
        ax, 1.0, b_d7, c_teal, fill_alpha=v_alpha, width=0.34, bw_method=0.36, dot_size=30, y_span=80.0, x_step=0.095, y_tol=0.046
    )
    draw_sig(ax, 0.0, 1.0, 55.5, "ns", 80.0, is_text=True)
    ax.set_xlim(-0.75, 1.75)
    style_axes(
        ax,
        ylim=(0, 82),
        yticks=[0, 20, 40, 60, 80],
        xticks=[0.0, 1.0],
        xlabels=["T0(R)", "T7(L)"],
        ylabel="脉冲计数 (0~20 min)",
    )
    ax.set_title("对侧通道", fontsize=12.5, color="#000000", pad=14)
    add_panel_label(ax, "B", dx=-0.38, dy=1.16)

    # ------------------------------------------------------------------
    # Panel C: 基准组 vs 屏蔽组A (0~20 min)
    # ------------------------------------------------------------------
    ax = axes[0, 2]
    c_wt_0 = [1, 2, 27, 29, 32, 34, 36, 38, 42, 46, 54, 62]
    c_wt_7 = [13, 40, 44, 45, 47, 51, 56, 63, 71, 72, 74, 77]
    c_ko_0 = [13, 14, 15, 16, 18, 20, 38, 47, 49, 50, 50]
    c_ko_7 = [31, 31, 32, 43, 45, 46, 76, 86, 91, 92, 132]

    xs_c = [0.0, 0.85, 2.15, 3.00]
    for x, vals, col, bw in [
        (xs_c[0], c_wt_0, c_gray, 0.44),
        (xs_c[1], c_wt_7, c_orange, 0.44),
        (xs_c[2], c_ko_0, c_gray, 0.40),
        (xs_c[3], c_ko_7, c_orange, 0.40),
    ]:
        draw_prism_violin(
            ax, x, vals, col, fill_alpha=v_alpha, width=0.36, bw_method=bw, dot_size=26, y_span=150.0, x_step=0.11, y_tol=0.043
        )
    draw_sig(ax, xs_c[0], xs_c[1], 92.0, "**", 150.0)
    draw_sig(ax, xs_c[2], xs_c[3], 141.0, "**", 150.0)
    ax.set_xlim(-0.65, 3.65)
    style_axes(
        ax,
        ylim=(0, 154),
        yticks=[0, 50, 100, 150],
        xticks=[0.425, 2.575],
        xlabels=["基准组", "屏蔽组A"],
        ylabel="脉冲计数 (0~20 min)",
    )
    add_top_legend(ax, c_gray, "工况A(T0)", c_orange, "工况A(T7)", y_anchor=1.06)
    add_panel_label(ax, "C", dx=-0.38, dy=1.16)

    # ------------------------------------------------------------------
    # Panel D: 响应单元数 (x10^4), 基准组 vs 屏蔽组A
    # ------------------------------------------------------------------
    ax = axes[0, 3]
    d_wt_0 = [0.35, 0.45, 0.50, 0.65, 0.70, 0.85, 0.90, 1.40, 1.80, 1.90, 2.00, 2.10]
    d_wt_7 = [3.3, 3.6, 3.9, 4.2, 4.5, 4.9, 5.0, 5.1, 5.8, 8.7, 8.8, 10.7]
    d_ko_0 = [0.90, 1.10, 1.20, 1.25, 1.35, 1.60, 1.90, 2.10, 2.30, 2.40, 3.60]
    d_ko_7 = [2.3, 2.6, 2.9, 3.0, 3.1, 3.2, 4.0, 4.1, 5.9, 6.2, 6.9, 6.95]

    xs_d = [0.0, 0.85, 2.15, 3.00]
    for x, vals, col in [
        (xs_d[0], d_wt_0, c_gray),
        (xs_d[1], d_wt_7, c_orange),
        (xs_d[2], d_ko_0, c_gray),
        (xs_d[3], d_ko_7, c_orange),
    ]:
        draw_bar_scatter(
            ax, x, vals, col, fill_alpha=b_alpha, bar_width=0.58, dot_size=26, y_span=15.0, x_step=0.14, y_tol=0.043
        )
    draw_sig(ax, xs_d[0], xs_d[1], 12.1, "****", 15.0)
    draw_sig(ax, xs_d[2], xs_d[3], 10.2, "****", 15.0)
    ax.set_xlim(-0.62, 3.62)
    style_axes(
        ax,
        ylim=(0, 15.3),
        yticks=[0, 5, 10, 15],
        xticks=[0.425, 2.575],
        xlabels=["基准组", "屏蔽组A"],
        ylabel="响应单元数 ($\\times 10^4$)",
    )
    add_top_legend(ax, c_gray, "工况B(T0)/A(T7)", c_orange, "工况A(T0)/A(T7)", y_anchor=1.06)
    add_panel_label(ax, "D", dx=-0.36, dy=1.16)

    # ------------------------------------------------------------------
    # Panel E: 基准组 vs 屏蔽组B (0~30 min)
    # ------------------------------------------------------------------
    ax = axes[1, 0]
    e_wt_0 = [1, 2, 5, 13, 15, 16, 18, 19, 20, 21]
    e_wt_7 = [18, 22, 23, 35, 36, 40, 47, 49, 50, 59]
    e_ko_0 = [4, 9, 15, 17, 19, 19, 20, 22, 25, 32]
    e_ko_7 = [9, 23, 24, 24, 28, 30, 36, 40, 42, 48]

    xs_e = [0.0, 0.85, 2.15, 3.00]
    for x, vals, col in [
        (xs_e[0], e_wt_0, c_gray),
        (xs_e[1], e_wt_7, c_orange),
        (xs_e[2], e_ko_0, c_gray),
        (xs_e[3], e_ko_7, c_orange),
    ]:
        draw_prism_violin(
            ax, x, vals, col, fill_alpha=v_alpha, width=0.36, bw_method=0.45, dot_size=26, y_span=80.0, x_step=0.11, y_tol=0.044
        )
    draw_sig(ax, xs_e[0], xs_e[1], 64.0, "***", 80.0)
    draw_sig(ax, xs_e[2], xs_e[3], 55.0, "*", 80.0)
    ax.set_xlim(-0.65, 3.65)
    style_axes(
        ax,
        ylim=(0, 82),
        yticks=[0, 20, 40, 60, 80],
        xticks=[0.425, 2.575],
        xlabels=["基准组", "屏蔽组B"],
        ylabel="脉冲计数 (0~30 min)",
    )
    add_top_legend(ax, c_gray, "工况A(T0)", c_orange, "工况A(T7)", y_anchor=1.06)
    add_panel_label(ax, "E", dx=-0.38, dy=1.16)

    # ------------------------------------------------------------------
    # Panel F: 响应单元数 (x10^4), 基准组 vs 屏蔽组B
    # ------------------------------------------------------------------
    ax = axes[1, 1]
    f_wt_0 = [0.25, 0.32, 0.40, 0.45, 0.55, 0.85, 0.90, 0.98]
    f_wt_7 = [2.15, 2.65, 2.75, 3.10, 3.70, 3.85, 4.30, 4.55]
    f_ko_0 = [0.22, 0.26, 0.35, 0.42, 0.50, 0.65, 0.80, 0.96]
    f_ko_7 = [1.25, 1.60, 1.75, 1.95, 2.95, 4.10, 5.50, 5.70]

    xs_f = [0.0, 0.85, 2.15, 3.00]
    for x, vals, col in [
        (xs_f[0], f_wt_0, c_gray),
        (xs_f[1], f_wt_7, c_orange),
        (xs_f[2], f_ko_0, c_gray),
        (xs_f[3], f_ko_7, c_orange),
    ]:
        draw_bar_scatter(
            ax, x, vals, col, fill_alpha=b_alpha, bar_width=0.58, dot_size=26, y_span=8.0, x_step=0.145, y_tol=0.044
        )
    draw_sig(ax, xs_f[0], xs_f[1], 5.6, "****", 8.0)
    draw_sig(ax, xs_f[2], xs_f[3], 6.7, "****", 8.0)
    ax.set_xlim(-0.62, 3.62)
    style_axes(
        ax,
        ylim=(0, 8.2),
        yticks=[0, 2, 4, 6, 8],
        xticks=[0.425, 2.575],
        xlabels=["基准组", "屏蔽组B"],
        ylabel="响应单元数 ($\\times 10^4$)",
    )
    add_top_legend(ax, c_gray, "工况B(T0)/A(T7)", c_orange, "工况A(T0)/A(T7)", y_anchor=1.06)
    add_panel_label(ax, "F", dx=-0.38, dy=1.16)

    # ------------------------------------------------------------------
    # Panel G: 配置C+/+ vs 配置Cs/+ (0~30 min)
    # ------------------------------------------------------------------
    ax = axes[1, 2]
    g_wt_0 = [2, 3, 13, 17, 21, 27, 42, 42.5, 56]
    g_wt_7 = [2, 14, 36, 46, 50, 50.5, 56, 59, 80]
    g_ko_0 = [3, 9, 10, 15, 17, 18, 25, 26, 32]
    g_ko_7 = [9, 10, 10.5, 21, 42, 43, 52, 52.5, 65]

    xs_g = [0.0, 0.85, 2.15, 3.00]
    for x, vals, col in [
        (xs_g[0], g_wt_0, c_gray),
        (xs_g[1], g_wt_7, c_orange),
        (xs_g[2], g_ko_0, c_gray),
        (xs_g[3], g_ko_7, c_orange),
    ]:
        draw_prism_violin(
            ax, x, vals, col, fill_alpha=v_alpha, width=0.36, bw_method=0.45, dot_size=26, y_span=100.0, x_step=0.11, y_tol=0.044
        )
    draw_sig(ax, xs_g[0], xs_g[1], 85.0, "*", 100.0)
    draw_sig(ax, xs_g[2], xs_g[3], 71.0, "*", 100.0)
    ax.set_xlim(-0.65, 3.65)
    style_axes(
        ax,
        ylim=(0, 103),
        yticks=[0, 20, 40, 60, 80, 100],
        xticks=[0.425, 2.575],
        xlabels=["配置$C^{+/+}$", "配置$C^{s/+}$"],
        ylabel="脉冲计数 (0~30 min)",
    )
    add_top_legend(ax, c_gray, "工况A(T0)", c_orange, "工况A(T7)", y_anchor=1.06)
    add_panel_label(ax, "G", dx=-0.38, dy=1.16)

    # ------------------------------------------------------------------
    # Panel H: 响应单元数 (x10^4), 配置C+/+ vs 配置Cs/+
    # ------------------------------------------------------------------
    ax = axes[1, 3]
    h_wt_0 = [0.18, 0.28, 0.42, 0.55, 0.72, 1.00, 1.28, 1.48]
    h_wt_7 = [1.10, 1.22, 1.38, 1.50, 1.72, 2.02, 2.15, 3.15]
    h_ko_0 = [0.58, 0.62, 0.68, 0.75, 0.85, 0.92, 1.08, 1.20]
    h_ko_7 = [0.88, 0.95, 1.15, 1.25, 2.30, 2.42, 2.60, 3.68]

    xs_h = [0.0, 0.85, 2.15, 3.00]
    for x, vals, col in [
        (xs_h[0], h_wt_0, c_gray),
        (xs_h[1], h_wt_7, c_orange),
        (xs_h[2], h_ko_0, c_gray),
        (xs_h[3], h_ko_7, c_orange),
    ]:
        draw_bar_scatter(
            ax, x, vals, col, fill_alpha=b_alpha, bar_width=0.58, dot_size=26, y_span=4.0, x_step=0.145, y_tol=0.044
        )
    draw_sig(ax, xs_h[0], xs_h[1], 3.38, "*", 4.0)
    draw_sig(ax, xs_h[2], xs_h[3], 3.80, "*", 4.0)
    ax.set_xlim(-0.62, 3.62)
    style_axes(
        ax,
        ylim=(0, 4.12),
        yticks=[0, 1, 2, 3, 4],
        xticks=[0.425, 2.575],
        xlabels=["配置$C^{+/+}$", "配置$C^{s/+}$"],
        ylabel="响应单元数 ($\\times 10^4$)",
    )
    add_top_legend(ax, c_gray, "工况B(T0)/A(T7)", c_orange, "工况A(T0)/A(T7)", y_anchor=1.06)
    add_panel_label(ax, "H", dx=-0.36, dy=1.16)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.16, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
