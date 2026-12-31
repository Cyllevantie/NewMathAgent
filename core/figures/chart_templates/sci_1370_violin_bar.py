# -*- coding: utf-8 -*-
"""
d08913 1:1 复刻 — 生存曲线、小提琴图与柱状/折线复合高密数据面板 (Cell 风格)
所有可见标签均已中文化并完成通用系统/信号/工况术语脱敏。
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC",
    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """默认严格使用原图精确配色；若启用换色环境变量，则切换至主题色板。"""
    has_theme = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())

    if has_theme:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#1F77B4", "#FF7F0E", "#2CA02C", "#D62728"]
        return {
            "coral": pal[0],
            "coral_edge": pal[0],
            "red_line": pal[0],
            "blue": pal[1],
            "blue_edge": pal[1],
            "blue_line": pal[1],
            "deep_blue": pal[3] if len(pal) > 3 else pal[1],
            "grey_bar": pal[2] if len(pal) > 2 else "#666666",
            "grey_edge": pal[2] if len(pal) > 2 else "#2A2A2A",
            "dark_line": pal[4] if len(pal) > 4 else pal[2],
            "km_red": pal[0],
            "km_dark": pal[2] if len(pal) > 2 else "#333333",
            "km_blue": pal[1],
            "orange_line": pal[0],
        }
    if has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
        c0 = matplotlib.colors.to_hex(cmap(0.18))
        c1 = matplotlib.colors.to_hex(cmap(0.45))
        c2 = matplotlib.colors.to_hex(cmap(0.72))
        c3 = matplotlib.colors.to_hex(cmap(0.90))
        return {
            "coral": c3,
            "coral_edge": c3,
            "red_line": c3,
            "blue": c1,
            "blue_edge": c1,
            "blue_line": c1,
            "deep_blue": c0,
            "grey_bar": c2,
            "grey_edge": c0,
            "dark_line": c0,
            "km_red": c3,
            "km_dark": c0,
            "km_blue": c1,
            "orange_line": c2,
        }

    return {
        "coral": "#FC745E",
        "coral_edge": "#F46852",
        "red_line": "#EB3B26",
        "blue": "#6F89FD",
        "blue_edge": "#5371FA",
        "blue_line": "#4F6DF8",
        "deep_blue": "#1F44C8",
        "grey_bar": "#696969",
        "grey_edge": "#232323",
        "dark_line": "#1A1A1A",
        "km_red": "#EB4338",
        "km_dark": "#2E2E2E",
        "km_blue": "#2146C7",
        "orange_line": "#F25D44",
    }


def _style_ax(ax, spine_lw=1.05, tick_size=7.4, tick_len=3.2):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(spine_lw)
    ax.spines["bottom"].set_linewidth(spine_lw)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["bottom"].set_color("#1A1A1A")
    ax.tick_params(axis="both", which="major", labelsize=tick_size, length=tick_len, width=0.9, pad=2.0, colors="#1A1A1A")


def _bracket(ax, x1, x2, y, h, text, lw=0.85, fs=7.0, text_pad=0.0):
    """在柱/点上方绘制显著性水平括号与星号/ns标记。"""
    ax.plot([x1, x1, x2, x2], [y, y + h, y + h, y], color="#1A1A1A", lw=lw, clip_on=False)
    is_star = text.startswith("*")
    ax.text(
        (x1 + x2) / 2.0,
        y + h + text_pad,
        text,
        ha="center",
        va="bottom",
        fontsize=fs + (1.0 if is_star else 0.0),
        fontweight="bold" if is_star else "normal",
        color="#1A1A1A",
        clip_on=False,
    )


def _vbracket(ax, x, y1, y2, w, text, lw=0.85, fs=7.0):
    """在折线图右侧绘制纵向显著性括号。"""
    ax.plot([x, x + w, x + w, x], [y1, y1, y2, y2], color="#1A1A1A", lw=lw, clip_on=False)
    ax.text(
        x + w + 0.35,
        (y1 + y2) / 2.0,
        text,
        ha="left",
        va="center",
        fontsize=fs,
        fontweight="bold" if text.startswith("*") else "normal",
        color="#1A1A1A",
        clip_on=False,
    )


def _gen_km_curve(rng, t_max, n_steps, end_surv, fast_decay=2.0):
    """生成高保真阶梯状生存/稳定运行率曲线及删失刻度。"""
    u = np.sort(rng.uniform(0.03, 0.92, size=n_steps))
    t_drops = t_max * (u ** fast_decay)
    t_drops = np.unique(np.concatenate([[0.0], t_drops, [t_max]]))
    n = len(t_drops)
    # 指数衰减型下降趋势
    s_raw = end_surv + (1.0 - end_surv) * np.exp(-3.4 * (t_drops / t_max) ** 0.72)
    noise = rng.normal(0, 0.008, size=n)
    s_raw[0] = 1.0
    for i in range(1, n):
        s_raw[i] = min(s_raw[i - 1], max(end_surv, s_raw[i] + noise[i]))
    s_raw[-1] = end_surv
    # 删失点
    n_c = max(6, n_steps // 3)
    idx_c = np.sort(rng.choice(np.arange(max(2, n // 4), n), size=min(n_c, n - max(2, n // 4)), replace=False))
    tc = t_drops[idx_c]
    sc = s_raw[idx_c]
    return t_drops, s_raw, tc, sc


def _draw_km(ax, rng, title, xlabel, ylabel, t_max, end1, end2, leg1, leg2, p_text, c1, c2, fast1=1.3, fast2=1.6, xticks=None):
    t1, s1, tc1, sc1 = _gen_km_curve(rng, t_max, 62, end1, fast_decay=fast1)
    t2, s2, tc2, sc2 = _gen_km_curve(rng, t_max, 68, end2, fast_decay=fast2)
    ax.step(t1, s1, where="post", color=c1, lw=1.45, alpha=0.90, label=leg1)
    ax.plot(tc1, sc1, ls="none", marker="|", markersize=5.2, markeredgewidth=0.85, color=c1, alpha=0.82)
    ax.step(t2, s2, where="post", color=c2, lw=1.45, alpha=0.86, label=leg2)
    ax.plot(tc2, sc2, ls="none", marker="|", markersize=5.2, markeredgewidth=0.85, color=c2, alpha=0.78)

    ax.set_xlim(0, t_max * 1.02)
    ax.set_ylim(0, 1.04)
    ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    if xticks is not None:
        ax.set_xticks(xticks)
    ax.set_title(title, fontsize=9.2, pad=4.5, color="#1A1A1A")
    ax.set_xlabel(xlabel, fontsize=8.4, labelpad=2.2, color="#1A1A1A")
    ax.set_ylabel(ylabel, fontsize=8.4, labelpad=2.2, color="#1A1A1A")
    ax.legend(frameon=False, loc="upper right", fontsize=7.6, handlelength=1.2, handletextpad=0.35, labelspacing=0.28, borderaxespad=0.2)
    ax.text(0.05, 0.08, p_text, transform=ax.transAxes, fontsize=8.0, color="#1A1A1A", ha="left", va="bottom")
    _style_ax(ax, spine_lw=1.08, tick_size=7.6)


def _draw_violin(ax, data_g, data_c, title, ylabel, ylim, yticks, sig_text, colors, draw_zero=False):
    parts = ax.violinplot([data_g, data_c], positions=[0, 1], widths=0.68, showmeans=False, showmedians=False, showextrema=False)
    fills = [colors["grey_bar"], colors["coral"]]
    edges = [colors["grey_edge"], colors["coral_edge"]]
    for i, body in enumerate(parts["bodies"]):
        body.set_facecolor(fills[i])
        body.set_edgecolor(edges[i])
        body.set_linewidth(0.85)
        body.set_alpha(0.92)
        d = [data_g, data_c][i]
        q25, med, q75 = np.percentile(d, [25, 50, 75])
        # 在小提琴内部绘制中位数虚线与四分位点点线
        verts = body.get_paths()[0].vertices
        for val, ls, lw in ((med, "--", 0.9), (q25, ":", 0.65), (q75, ":", 0.65)):
            mask = np.abs(verts[:, 1] - val) < (ylim[1] - ylim[0]) * 0.06
            if np.any(mask):
                xspan = verts[mask, 0]
                xl, xr = xspan.min(), xspan.max()
            else:
                xl, xr = i - 0.16, i + 0.16
            ax.plot([xl, xr], [val, val], color="#1A1A1A", ls=ls, lw=lw)

    if draw_zero:
        ax.axhline(0, color="#1A1A1A", ls=":", lw=0.8)

    top_val = max(np.max(data_g), np.max(data_c))
    pad = (ylim[1] - ylim[0]) * 0.04
    ax.text(1, np.max(data_c) + pad, sig_text, ha="center", va="bottom", fontsize=7.6, fontweight="bold", color="#1A1A1A")
    ax.set_xlim(-0.62, 1.62)
    ax.set_ylim(ylim[0], max(ylim[1], top_val + pad * 2.5))
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["未达标", "全达标"], rotation=42, ha="right", rotation_mode="anchor", fontsize=7.2)
    ax.set_yticks(yticks)
    ax.set_title(title, fontsize=8.0, pad=4.0, color="#1A1A1A")
    ax.set_ylabel(ylabel, fontsize=7.8, labelpad=1.8, color="#1A1A1A")
    _style_ax(ax, spine_lw=0.98, tick_size=7.2, tick_len=2.8)


def _draw_bar_pts(ax, means, pts_list, bar_colors, edge_colors, width=0.66, cap=2.8, pt_size=13, lw_edge=0.9, jitter=0.09, rng=None, yerr_override=None):
    x = np.arange(len(means))
    for i, m in enumerate(means):
        pts = np.asarray(pts_list[i], dtype=float)
        se = yerr_override[i] if yerr_override is not None else (np.std(pts, ddof=1) / np.sqrt(len(pts)) if len(pts) > 1 else 0.0)
        ax.bar(
            x[i], m, width=width,
            color=bar_colors[i], edgecolor=edge_colors[i], linewidth=lw_edge, zorder=2, alpha=0.95,
        )
        if se > 0:
            ax.errorbar(
                x[i], m, yerr=se, fmt="none", ecolor=edge_colors[i],
                elinewidth=0.85, capsize=cap, capthick=0.85, zorder=3,
            )
        if len(pts) == 1:
            xs = np.array([x[i]])
        elif rng is not None and len(pts) > 5:
            xs = x[i] + rng.uniform(-width * 0.34, width * 0.34, size=len(pts))
        else:
            xs = x[i] + np.linspace(-jitter, jitter, len(pts))
        ax.scatter(
            xs, pts, s=pt_size, facecolor="#FFFFFF",
            edgecolor=edge_colors[i], linewidth=0.75, zorder=4,
        )
    return x


def _draw_matrix_labels(ax, x_pos, row_names, rows_signs, y_start=-0.10, row_step=0.115, show_names=True, fs=6.1):
    """在柱状图 x 轴下方绘制 +/- 工况指示矩阵。"""
    for r_idx, (name, signs) in enumerate(zip(row_names, rows_signs)):
        y_ax = y_start - r_idx * row_step
        if show_names:
            ax.text(
                -0.08, y_ax, name, transform=ax.transAxes,
                ha="right", va="center", fontsize=fs, color="#1A1A1A", clip_on=False,
            )
        for c_idx, sg in enumerate(signs):
            ax.text(
                x_pos[c_idx], y_ax, sg,
                transform=ax.get_xaxis_transform(),
                ha="center", va="center", fontsize=fs + 0.5,
                fontweight="bold" if sg == "+" else "normal",
                color="#1A1A1A", clip_on=False,
            )


def _draw_line_err(ax, x_vals, series, title, xlabel, ylabel, xlim, ylim, xticks, yticks, leg_loc="upper left"):
    for s in series:
        ax.errorbar(
            x_vals, s["y"], yerr=s["err"], color=s["color"],
            marker="o", markersize=5.2, markerfacecolor=s["color"],
            markeredgecolor="#1A1A1A", markeredgewidth=0.5,
            lw=1.55, capsize=2.2, capthick=0.85, elinewidth=0.85,
            label=s["label"], zorder=3,
        )
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_xticks(xticks)
    ax.set_yticks(yticks)
    ax.set_title(title, fontsize=9.0, pad=4.0, color="#1A1A1A")
    ax.set_xlabel(xlabel, fontsize=8.2, labelpad=2.0, color="#1A1A1A")
    ax.set_ylabel(ylabel, fontsize=8.2, labelpad=2.0, color="#1A1A1A")
    if leg_loc == "outside_right":
        ax.legend(
            frameon=False, loc="center left", bbox_to_anchor=(1.03, 0.54),
            fontsize=7.8, handlelength=1.4, labelspacing=0.70,
        )
    else:
        ax.legend(
            frameon=False, loc=leg_loc, fontsize=7.3,
            handlelength=1.4, handletextpad=0.4, labelspacing=0.35, borderaxespad=0.25,
        )
    _style_ax(ax, spine_lw=1.08, tick_size=7.4)


def _panel_label(fig, x, y, text):
    fig.text(x, y, text, fontsize=13.0, fontweight="bold", ha="left", va="top", color="#1A1A1A")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(202612)
    C = _resolve_colors()

    # 目标纵横比 3333 x 3363 (AR = 0.991)
    fig = plt.figure(figsize=(13.9, 14.22), facecolor="#FFFFFF")

    # =========================================================================
    # 第 1 行: A, B, C, D1, D2   (y = 0.828 .. 0.956, h = 0.128)
    # =========================================================================
    r1_y, r1_h = 0.828, 0.128

    # --- Panel A ---
    axA = fig.add_axes([0.046, r1_y, 0.110, r1_h])
    a_vals = [17.4, 23.6, 21.6, 15.8, 2.7, 4.1, 10.6, 3.8]
    a_cols = [C["grey_bar"]] * 4 + [C["coral"]] * 4
    a_ec = [C["grey_edge"]] * 4 + [C["coral_edge"]] * 4
    xa = _draw_bar_pts(axA, a_vals, [[v] for v in a_vals], a_cols, a_ec, width=0.68, pt_size=15, rng=rng)
    axA.plot([-0.35, 3.35], [26.8, 26.8], color="#1A1A1A", lw=1.2, clip_on=False)
    axA.text(1.5, 27.6, "A类通道", ha="center", va="bottom", fontsize=7.6, color="#1A1A1A")
    axA.plot([3.65, 7.35], [14.0, 14.0], color="#1A1A1A", lw=1.2)
    axA.text(5.5, 14.8, "B类通道", ha="center", va="bottom", fontsize=7.6, color="#1A1A1A")
    axA.set_xlim(-0.65, 7.65)
    axA.set_ylim(0, 29.0)
    axA.set_yticks([0, 5, 10, 15, 20, 25])
    axA.set_xticks(xa)
    axA.set_xticklabels(["工况I", "工况II", "工况III", "工况IV"] * 2, rotation=90, ha="center", va="top", fontsize=6.4)
    axA.set_ylabel("指标P+/Q-占比 (%)", fontsize=8.0, labelpad=1.8)
    _style_ax(axA, spine_lw=1.08, tick_size=7.4)
    _panel_label(fig, 0.008, 0.982, "A")

    # --- Panel B ---
    axB = fig.add_axes([0.205, r1_y, 0.112, r1_h])
    b_vals = [26.2, 42.0, 44.2, 8.6, 12.2, 10.1, 4.1, 11.4]
    xb = _draw_bar_pts(axB, b_vals, [[v] for v in b_vals], a_cols, a_ec, width=0.68, pt_size=15, rng=rng)
    axB.plot([-0.35, 3.35], [52.2, 52.2], color="#1A1A1A", lw=1.2, clip_on=False)
    axB.text(1.5, 53.6, "A类通道", ha="center", va="bottom", fontsize=7.6, color="#1A1A1A")
    axB.plot([3.65, 7.35], [22.0, 22.0], color="#1A1A1A", lw=1.2)
    axB.text(5.5, 23.4, "B类通道", ha="center", va="bottom", fontsize=7.6, color="#1A1A1A")
    axB.set_xlim(-0.65, 7.65)
    axB.set_ylim(0, 56.5)
    axB.set_yticks([0, 10, 20, 30, 40, 50])
    axB.set_xticks(xb)
    axB.set_xticklabels(["样本M1", "样本M2", "样本M3", "样本M4"] * 2, rotation=90, ha="center", va="top", fontsize=6.4)
    axB.set_ylabel("指标P+/Q-占比 (%)", fontsize=8.0, labelpad=1.8)
    _style_ax(axB, spine_lw=1.08, tick_size=7.4)
    _panel_label(fig, 0.165, 0.982, "B")

    # --- Panel C ---
    axC = fig.add_axes([0.376, r1_y, 0.158, r1_h])
    _draw_km(
        axC, rng, "全工况汇总", "时间 (月)", "稳定运行率",
        t_max=200, end1=0.43, end2=0.23,
        leg1="高P组", leg2="低P组", p_text="p = 0.0068",
        c1=C["km_red"], c2=C["km_dark"], fast1=1.25, fast2=1.45,
        xticks=[0, 50, 100, 150, 200],
    )
    _panel_label(fig, 0.332, 0.980, "C")

    # --- Panel D1 ---
    axD1 = fig.add_axes([0.608, r1_y, 0.155, r1_h])
    _draw_km(
        axD1, rng, "策略 S1", "时间 (月)", "稳定运行率",
        t_max=60, end1=0.44, end2=0.19,
        leg1="高P组", leg2="低P组", p_text=r"p = $4.6\mathrm{e}^{-06}$",
        c1=C["km_red"], c2=C["km_dark"], fast1=1.18, fast2=1.35,
        xticks=[0, 20, 40, 60],
    )
    _panel_label(fig, 0.564, 0.980, "D")

    # --- Panel D2 ---
    axD2 = fig.add_axes([0.822, r1_y, 0.152, r1_h])
    _draw_km(
        axD2, rng, "策略 S2", "时间 (月)", "稳定运行率",
        t_max=42, end1=0.50, end2=0.18,
        leg1="高P组", leg2="低P组", p_text=r"p = $2\mathrm{e}^{-09}$",
        c1=C["km_red"], c2=C["km_dark"], fast1=1.15, fast2=1.40,
        xticks=[0, 10, 20, 30, 40],
    )

    # =========================================================================
    # 第 2 行: E, F, G, H1, H2, H3, H4   (y = 0.625 .. 0.742, h = 0.117)
    # =========================================================================
    r2_y, r2_h = 0.625, 0.117

    # --- Panel E ---
    axE = fig.add_axes([0.044, r2_y, 0.154, r2_h])
    _draw_km(
        axE, rng, "策略 S3", "时间 (月)", "稳定运行率",
        t_max=80, end1=0.51, end2=0.21,
        leg1="高P组", leg2="低P组", p_text=r"p = $1.2\mathrm{e}^{-05}$",
        c1=C["km_red"], c2=C["km_dark"], fast1=1.22, fast2=1.50,
        xticks=[0, 20, 40, 60, 80],
    )
    _panel_label(fig, 0.008, 0.766, "E")

    # --- Panel F ---
    axF = fig.add_axes([0.258, r2_y, 0.052, r2_h])
    f_pts = [[95, 118, 138, 165, 188], [190, 285, 345, 420, 480, 830]]
    f_means = [np.mean(p) for p in f_pts]
    xf = _draw_bar_pts(
        axF, f_means, f_pts, [C["grey_bar"], C["coral"]], [C["grey_edge"], C["coral_edge"]],
        width=0.68, pt_size=11, jitter=0.14, rng=rng,
    )
    axF.text(1, 880, "*", ha="center", va="bottom", fontsize=9.5, fontweight="bold", color="#1A1A1A")
    axF.set_xlim(-0.62, 1.62)
    axF.set_ylim(0, 1080)
    axF.set_yticks([0, 200, 400, 600, 800, 1000])
    axF.set_xticks(xf)
    axF.set_xticklabels(["-", "+"], fontsize=7.5)
    axF.text(-0.08, -0.095, "策略响应", transform=axF.transAxes, ha="right", va="center", fontsize=6.4, color="#1A1A1A", clip_on=False)
    axF.set_title("核心指标 P", fontsize=7.8, pad=4.0, color="#1A1A1A")
    axF.set_ylabel("信号强度", fontsize=7.2, labelpad=1.5)
    _style_ax(axF, spine_lw=0.90, tick_size=6.5)
    _panel_label(fig, 0.214, 0.766, "F")

    # --- Panel G ---
    axG = fig.add_axes([0.376, r2_y, 0.158, r2_h])
    _draw_km(
        axG, rng, "P/Q2 比值", "时间 (天)", "稳定运行率",
        t_max=1600, end1=0.50, end2=0.32,
        leg1="高比值", leg2="低比值", p_text="p = 0.031",
        c1=C["km_red"], c2=C["km_blue"], fast1=1.20, fast2=1.32,
        xticks=[0, 400, 800, 1200, 1600],
    )
    _panel_label(fig, 0.332, 0.766, "G")

    # --- Panel H (4 Violins) ---
    _panel_label(fig, 0.564, 0.766, "H")
    # H1
    h1_g = np.clip(rng.lognormal(np.log(0.28), 0.45, 220), 0.04, 1.05)
    h1_c = np.clip(rng.lognormal(np.log(0.45), 0.34, 220), 0.12, 1.12)
    axH1 = fig.add_axes([0.606, r2_y, 0.056, r2_h])
    _draw_violin(axH1, h1_g, h1_c, "A1通道 (工况IV)", "P:Q2 比值", (0, 1.55), [0.0, 0.5, 1.0, 1.5], "****", C)

    # H2
    h2_g = np.clip(rng.normal(0.47, 0.20, 220), 0.08, 1.38)
    h2_c = np.clip(rng.normal(0.55, 0.10, 220), 0.25, 0.85)
    axH2 = fig.add_axes([0.711, r2_y, 0.056, r2_h])
    _draw_violin(axH2, h2_g, h2_c, "B类通道 (工况IV)", "P:Q2 比值", (0, 1.55), [0.0, 0.5, 1.0, 1.5], "****", C)

    # H3
    h3_g = np.clip(rng.lognormal(np.log(0.32), 0.40, 220), 0.10, 1.18)
    h3_c = np.clip(rng.lognormal(np.log(0.40), 0.42, 220), 0.12, 1.44)
    axH3 = fig.add_axes([0.816, r2_y, 0.056, r2_h])
    _draw_violin(axH3, h3_g, h3_c, "A1通道 (工况IV)", "P:Q1 比值", (0, 2.05), [0.0, 0.5, 1.0, 1.5, 2.0], "***", C)

    # H4
    h4_g = np.clip(rng.lognormal(np.log(0.95), 0.55, 220), 0.05, 3.6)
    h4_c = np.clip(rng.lognormal(np.log(1.18), 0.62, 220), 0.10, 6.8)
    axH4 = fig.add_axes([0.920, r2_y, 0.056, r2_h])
    _draw_violin(axH4, h4_g, h4_c, "B类通道 (工况IV)", "P:Q1 比值", (-2.0, 8.2), [-2, 0, 2, 4, 6, 8], "****", C, draw_zero=True)

    # =========================================================================
    # 第 3 行: I1, I2, J, K, L1, L2, M   (y = 0.436 .. 0.548, h = 0.112)
    # =========================================================================
    r3_y, r3_h = 0.436, 0.112
    ib_cols = [C["grey_bar"], C["blue"], C["blue"], C["coral"]]
    ib_ec = [C["grey_edge"], C["blue_edge"], C["blue_edge"], C["coral_edge"]]

    # --- Panel I1 ---
    axI1 = fig.add_axes([0.044, r3_y, 0.076, r3_h])
    i1_pts = [[11.2, 11.7, 12.1], [17.7, 18.2, 18.6], [17.0, 17.5, 18.0], [11.6, 12.1, 12.5]]
    xi1 = _draw_bar_pts(axI1, [np.mean(p) for p in i1_pts], i1_pts, ib_cols, ib_ec, width=0.66, pt_size=10.5, jitter=0.14)
    axI1.text(1, 19.3, "****", ha="center", va="bottom", fontsize=7.2, fontweight="bold")
    _bracket(axI1, 1, 3, 21.8, 0.55, "****", lw=0.80, fs=6.5, text_pad=-0.2)
    _bracket(axI1, 2, 3, 19.8, 0.55, "****", lw=0.80, fs=6.5, text_pad=-0.2)
    axI1.set_xlim(-0.62, 3.62)
    axI1.set_ylim(0, 25.0)
    axI1.set_yticks([0, 5, 10, 15, 20])
    axI1.set_xticks(xi1)
    axI1.set_xticklabels(["无B通道", "基准B", r"$\Delta$Q2 B", r"$\Delta$P B"], rotation=90, ha="center", va="top", fontsize=6.4)
    axI1.set_title("场景H1", fontsize=8.6, pad=4.0)
    axI1.set_ylabel("失效率 (%)", fontsize=7.8, labelpad=1.6)
    _style_ax(axI1, spine_lw=1.0, tick_size=7.0)
    _panel_label(fig, 0.008, 0.572, "I")

    # --- Panel I2 ---
    axI2 = fig.add_axes([0.168, r3_y, 0.076, r3_h])
    i2_pts = [[9.3, 9.8, 10.2], [27.8, 28.4, 29.1], [26.0, 26.8, 27.6], [7.0, 7.6, 8.1]]
    xi2 = _draw_bar_pts(axI2, [np.mean(p) for p in i2_pts], i2_pts, ib_cols, ib_ec, width=0.66, pt_size=10.5, jitter=0.14)
    axI2.text(1, 29.8, "****", ha="center", va="bottom", fontsize=7.2, fontweight="bold")
    axI2.text(3, 9.2, "**", ha="center", va="bottom", fontsize=7.2, fontweight="bold")
    _bracket(axI2, 1, 3, 33.4, 0.85, "****", lw=0.80, fs=6.5, text_pad=-0.2)
    _bracket(axI2, 2, 3, 30.2, 0.85, "****", lw=0.80, fs=6.5, text_pad=-0.2)
    axI2.set_xlim(-0.62, 3.62)
    axI2.set_ylim(0, 38.0)
    axI2.set_yticks([0, 10, 20, 30])
    axI2.set_xticks(xi2)
    axI2.set_xticklabels(["无B通道", "基准B", r"$\Delta$Q2 B", r"$\Delta$P B"], rotation=90, ha="center", va="top", fontsize=6.4)
    axI2.set_title("场景H2", fontsize=8.6, pad=4.0)
    axI2.set_ylabel("失效率 (%)", fontsize=7.8, labelpad=1.6)
    _style_ax(axI2, spine_lw=1.0, tick_size=7.0)

    # --- Panel J ---
    axJ = fig.add_axes([0.312, r3_y, 0.068, r3_h])
    j_pts = [[9.8, 12.2, 22.8], [6.4, 7.6, 8.9], [33.5, 38.0, 42.2], [29.8, 35.5, 41.2]]
    j_cols = [C["grey_bar"], C["grey_bar"], C["coral"], C["coral"]]
    j_ec = [C["grey_edge"], C["grey_edge"], C["coral_edge"], C["coral_edge"]]
    xj = _draw_bar_pts(axJ, [np.mean(p) for p in j_pts], j_pts, j_cols, j_ec, width=0.66, pt_size=9.0, jitter=0.13)
    axJ.text(2, 43.2, "**", ha="center", va="bottom", fontsize=7.0, fontweight="bold")
    axJ.text(3, 42.4, "**", ha="center", va="bottom", fontsize=7.0, fontweight="bold")
    _bracket(axJ, 2, 3, 47.0, 1.1, "ns", lw=0.75, fs=6.5, text_pad=0.3)
    axJ.set_xlim(-0.62, 3.62)
    axJ.set_ylim(0, 54.0)
    axJ.set_yticks([0, 10, 20, 30, 40, 50])
    axJ.set_xticks([])
    _draw_matrix_labels(axJ, xj, ["Q2阻断", "B通道"], [["-", "+", "-", "+"], ["-", "-", "+", "+"]], y_start=-0.085, row_step=0.108, show_names=True, fs=5.8)
    axJ.set_title("场景H1", fontsize=7.8, pad=4.0)
    axJ.set_ylabel("失效率 (%)", fontsize=7.0, labelpad=1.5)
    _style_ax(axJ, spine_lw=0.88, tick_size=6.4)
    _panel_label(fig, 0.258, 0.568, "J")

    # --- Panel K ---
    axK = fig.add_axes([0.450, r3_y, 0.068, r3_h])
    k_pts = [[7.5, 9.2, 11.4], [19.5, 22.8, 26.2], [59.0, 62.5, 66.0], [67.5, 71.0, 74.5]]
    xk = _draw_bar_pts(axK, [np.mean(p) for p in k_pts], k_pts, j_cols, j_ec, width=0.66, pt_size=9.0, jitter=0.13)
    axK.text(1, 28.0, "**", ha="center", va="bottom", fontsize=7.0, fontweight="bold")
    axK.text(2, 67.8, "****", ha="center", va="bottom", fontsize=6.8, fontweight="bold")
    axK.text(3, 76.2, "****", ha="center", va="bottom", fontsize=6.8, fontweight="bold")
    _bracket(axK, 2, 3, 84.0, 2.0, "*", lw=0.75, fs=7.0, text_pad=0.2)
    axK.set_xlim(-0.62, 3.62)
    axK.set_ylim(0, 96.0)
    axK.set_yticks([0, 20, 40, 60, 80, 100])
    axK.set_xticks([])
    _draw_matrix_labels(axK, xk, ["Q2阻断", "A通道"], [["-", "+", "-", "+"], ["-", "-", "+", "+"]], y_start=-0.085, row_step=0.108, show_names=True, fs=5.8)
    axK.set_title("样本M1", fontsize=7.8, pad=4.0)
    axK.set_ylabel("失效率 (%)", fontsize=7.0, labelpad=1.5)
    _style_ax(axK, spine_lw=0.88, tick_size=6.4)
    _panel_label(fig, 0.396, 0.568, "K")

    # --- Panel L1 ---
    axL1 = fig.add_axes([0.602, r3_y, 0.095, r3_h])
    l1_pts = [[7.8, 8.2, 8.6], [24.0, 24.5, 25.0], [24.5, 25.1, 25.6], [23.3, 23.8, 24.3]]
    xl1 = _draw_bar_pts(axL1, [np.mean(p) for p in l1_pts], l1_pts, j_cols, j_ec, width=0.64, pt_size=9.5, jitter=0.13)
    _bracket(axL1, 0, 1, 26.8, 0.55, "****", lw=0.75, fs=6.2, text_pad=-0.2)
    _bracket(axL1, 0, 2, 29.8, 0.55, "****", lw=0.75, fs=6.2, text_pad=-0.2)
    _bracket(axL1, 0, 3, 32.8, 0.55, "****", lw=0.75, fs=6.2, text_pad=-0.2)
    axL1.set_xlim(-0.62, 3.62)
    axL1.set_ylim(0, 37.5)
    axL1.set_yticks([0, 10, 20, 30])
    axL1.set_xticks([])
    _draw_matrix_labels(
        axL1, xl1,
        ["B通道", "Q项阻断", "C项阻断"],
        [["-", "+", "+", "+"], ["-", "-", "+", "-"], ["-", "-", "-", "+"]],
        y_start=-0.085, row_step=0.108, show_names=True, fs=5.8,
    )
    axL1.set_title("场景H1", fontsize=7.8, pad=4.0)
    axL1.set_ylabel("失效率 (%)", fontsize=7.0, labelpad=1.5)
    _style_ax(axL1, spine_lw=0.88, tick_size=6.4)
    _panel_label(fig, 0.540, 0.568, "L")

    # --- Panel L2 ---
    axL2 = fig.add_axes([0.754, r3_y, 0.095, r3_h])
    l2_pts = [[8.0, 8.5, 8.9], [21.3, 21.8, 22.3], [22.2, 22.8, 23.3], [23.4, 24.0, 24.6]]
    xl2 = _draw_bar_pts(axL2, [np.mean(p) for p in l2_pts], l2_pts, j_cols, j_ec, width=0.64, pt_size=9.5, jitter=0.13)
    _bracket(axL2, 1, 2, 25.0, 0.55, "***", lw=0.75, fs=6.2, text_pad=-0.2)
    _bracket(axL2, 0, 1, 27.6, 0.55, "****", lw=0.75, fs=6.2, text_pad=-0.2)
    _bracket(axL2, 0, 2, 30.6, 0.55, "****", lw=0.75, fs=6.2, text_pad=-0.2)
    _bracket(axL2, 0, 3, 33.6, 0.55, "****", lw=0.75, fs=6.2, text_pad=-0.2)
    axL2.set_xlim(-0.62, 3.62)
    axL2.set_ylim(0, 38.2)
    axL2.set_yticks([0, 10, 20, 30])
    axL2.set_xticks([])
    _draw_matrix_labels(
        axL2, xl2,
        ["B通道", "Q项阻断", "C项阻断"],
        [["-", "+", "+", "+"], ["-", "-", "+", "-"], ["-", "-", "-", "+"]],
        y_start=-0.085, row_step=0.108, show_names=False, fs=5.8,
    )
    axL2.set_title("场景H2", fontsize=7.8, pad=4.0)
    axL2.set_ylabel("失效率 (%)", fontsize=7.0, labelpad=1.5)
    _style_ax(axL2, spine_lw=0.88, tick_size=6.4)

    # --- Panel M ---
    axM = fig.add_axes([0.916, r3_y, 0.064, r3_h])
    m_pts = [[0.4, 0.8, 1.2], [54.2, 56.5, 58.8], [61.5, 64.0, 66.5]]
    xm = _draw_bar_pts(
        axM, [np.mean(p) for p in m_pts], m_pts,
        [C["grey_bar"], C["grey_bar"], C["coral"]],
        [C["grey_edge"], C["grey_edge"], C["coral_edge"]],
        width=0.66, pt_size=9.0, jitter=0.14,
    )
    _bracket(axM, 0, 1, 69.0, 1.5, "****", lw=0.75, fs=6.0, text_pad=-0.3)
    _bracket(axM, 0, 2, 76.5, 1.5, "****", lw=0.75, fs=6.0, text_pad=-0.3)
    _bracket(axM, 1, 2, 83.5, 1.5, "**", lw=0.75, fs=6.2, text_pad=-0.2)
    axM.set_xlim(-0.62, 2.62)
    axM.set_ylim(0, 93.0)
    axM.set_yticks([0, 20, 40, 60, 80])
    axM.set_xticks([])
    _draw_matrix_labels(axM, xm, ["A通道", "Q项阻断"], [["-", "+", "+"], ["-", "-", "+"]], y_start=-0.085, row_step=0.108, show_names=True, fs=5.8)
    axM.set_title("样本M1", fontsize=7.8, pad=4.0)
    axM.set_ylabel("失效率 (%)", fontsize=7.0, labelpad=1.5)
    _style_ax(axM, spine_lw=0.88, tick_size=6.4)
    _panel_label(fig, 0.864, 0.568, "M")

    # =========================================================================
    # 第 4 行: N, O, P1, P2, Q1, Q2   (y = 0.232 .. 0.348, h = 0.116)
    # =========================================================================
    r4_y, r4_h = 0.232, 0.116

    # --- Panel N ---
    axN = fig.add_axes([0.044, r4_y, 0.068, r4_h])
    n_pts = [[45.5, 48.0, 50.5], [18.8, 20.5, 22.2], [23.8, 25.5, 27.3]]
    xn = _draw_bar_pts(
        axN, [np.mean(p) for p in n_pts], n_pts,
        [C["grey_bar"]] * 3, [C["grey_edge"]] * 3,
        width=0.66, pt_size=9.5, jitter=0.14,
    )
    axN.text(1, 24.5, "****", ha="center", va="bottom", fontsize=7.0, fontweight="bold")
    axN.text(2, 29.8, "****", ha="center", va="bottom", fontsize=7.0, fontweight="bold")
    axN.set_xlim(-0.62, 2.62)
    axN.set_ylim(0, 62.0)
    axN.set_yticks([0, 20, 40, 60])
    axN.set_xticks(xn)
    axN.set_xticklabels(["空白对照", "方案Z", "方案L"], rotation=32, ha="right", rotation_mode="anchor", fontsize=6.4)
    axN.set_title("样本M1+", fontsize=7.8, pad=4.0)
    axN.set_ylabel("A通道损耗率 (%)", fontsize=7.0, labelpad=1.5)
    _style_ax(axN, spine_lw=0.88, tick_size=6.5)
    _panel_label(fig, 0.008, 0.370, "N")

    # --- Panel O ---
    axO = fig.add_axes([0.178, r4_y, 0.088, r4_h])
    o_pts = [[6.5, 7.0, 7.5], [39.5, 42.0, 44.5], [27.8, 29.8, 31.8], [19.2, 20.8, 22.4]]
    xo = _draw_bar_pts(axO, [np.mean(p) for p in o_pts], o_pts, ib_cols, ib_ec, width=0.66, pt_size=9.5, jitter=0.14)
    axO.text(1, 46.2, "****", ha="center", va="bottom", fontsize=6.8, fontweight="bold")
    axO.text(2, 33.2, "***", ha="center", va="bottom", fontsize=6.8, fontweight="bold")
    axO.text(3, 24.0, "***", ha="center", va="bottom", fontsize=6.8, fontweight="bold")
    _bracket(axO, 1, 2, 50.8, 1.1, "****", lw=0.75, fs=6.2, text_pad=-0.2)
    _bracket(axO, 2, 3, 45.0, 1.1, "**", lw=0.75, fs=6.4, text_pad=-0.2)
    axO.set_xlim(-0.62, 3.62)
    axO.set_ylim(0, 58.0)
    axO.set_yticks([0, 20, 40])
    axO.set_xticks(xo)
    axO.set_xticklabels(["-", "基准", r"$\Delta$Q组", r"$\Delta$P组"], fontsize=6.4)
    axO.text(-0.08, -0.095, "B通道", transform=axO.transAxes, ha="right", va="center", fontsize=6.2, color="#1A1A1A", clip_on=False)
    axO.set_title("场景Y1", fontsize=7.8, pad=4.0)
    axO.set_ylabel("失效率 (%)", fontsize=7.0, labelpad=1.5)
    _style_ax(axO, spine_lw=0.88, tick_size=6.5)
    _panel_label(fig, 0.130, 0.370, "O")

    # --- Panel P1 (Line) ---
    axP1 = fig.add_axes([0.338, r4_y, 0.122, r4_h])
    p_x = np.array([0, 7, 10, 14, 17, 21])
    _draw_line_err(
        axP1, p_x,
        [
            {"y": [0, 205, 290, 430, 560, 660], "err": [0, 20, 28, 42, 55, 70], "color": C["dark_line"], "label": "基准组"},
            {"y": [0, 230, 340, 555, 790, 1080], "err": [0, 24, 34, 52, 72, 105], "color": C["blue_line"], "label": r"$\Delta$Q1/2组"},
            {"y": [0, 305, 435, 765, 1185, 1620], "err": [0, 28, 45, 75, 110, 145], "color": C["red_line"], "label": r"$\Delta$P组"},
        ],
        title="样本M1", xlabel="运行天数", ylabel=r"扩展体积 ($\mathrm{mm}^3$)",
        xlim=(0, 24.5), ylim=(0, 2020), xticks=[0, 5, 10, 15, 20, 25], yticks=[0, 500, 1000, 1500, 2000],
    )
    _vbracket(axP1, 22.0, 1090, 1610, 0.65, "*", lw=0.75, fs=7.0)
    _vbracket(axP1, 22.0, 670, 1060, 0.65, "ns", lw=0.75, fs=6.2)
    _vbracket(axP1, 24.0, 660, 1620, 0.65, "****", lw=0.75, fs=6.2)
    _panel_label(fig, 0.285, 0.370, "P")

    # --- Panel P2 (Bar+Scatter) ---
    axP2 = fig.add_axes([0.525, r4_y, 0.072, r4_h])
    p_wt_pts = [
        np.clip(rng.normal(0.47, 0.25, 18), 0.14, 1.15),
        np.clip(rng.normal(0.67, 0.22, 18), 0.32, 1.16),
        np.clip(rng.normal(0.95, 0.26, 18), 0.42, 1.48),
    ]
    xp2 = _draw_bar_pts(
        axP2, [np.mean(p) for p in p_wt_pts], p_wt_pts,
        [C["grey_bar"], C["blue"], C["coral"]],
        [C["grey_edge"], C["blue_edge"], C["coral_edge"]],
        width=0.66, pt_size=9.5, rng=rng,
    )
    _bracket(axP2, 0, 1, 1.24, 0.035, "ns", lw=0.75, fs=6.2, text_pad=0.015)
    _bracket(axP2, 1, 2, 1.46, 0.035, "*", lw=0.75, fs=7.0, text_pad=0.005)
    _bracket(axP2, 0, 2, 1.63, 0.035, "***", lw=0.75, fs=6.5, text_pad=0.005)
    axP2.set_xlim(-0.62, 2.62)
    axP2.set_ylim(0, 1.80)
    axP2.set_yticks([0.0, 0.5, 1.0, 1.5])
    axP2.set_xticks(xp2)
    axP2.set_xticklabels(["基准", r"$\Delta$Q组", r"$\Delta$P组"], fontsize=6.4)
    axP2.set_title("样本M1", fontsize=7.8, pad=4.0)
    axP2.set_ylabel("终态质量 (g)", fontsize=7.0, labelpad=1.5)
    _style_ax(axP2, spine_lw=0.88, tick_size=6.5)

    # --- Panel Q1 (Line) ---
    axQ1 = fig.add_axes([0.668, r4_y, 0.130, r4_h])
    q_x = np.array([0, 7, 9, 11, 13, 15, 17, 20])
    _draw_line_err(
        axQ1, q_x,
        [
            {"y": [0, 82, 122, 172, 232, 322, 412, 520], "err": [0, 12, 16, 22, 30, 42, 52, 65], "color": C["dark_line"], "label": "基准组"},
            {"y": [0, 92, 142, 212, 292, 412, 512, 620], "err": [0, 14, 18, 28, 36, 50, 62, 74], "color": C["blue_line"], "label": r"$\Delta$Q1/2组"},
            {"y": [0, 132, 212, 342, 492, 652, 822, 1060], "err": [0, 18, 26, 40, 56, 72, 88, 105], "color": C["red_line"], "label": r"$\Delta$P组"},
        ],
        title="样本M2", xlabel="运行天数", ylabel=r"扩展体积 ($\mathrm{mm}^3$)",
        xlim=(0, 24.5), ylim=(0, 1520), xticks=[0, 5, 10, 15, 20, 25], yticks=[0, 500, 1000, 1500],
    )
    _panel_label(fig, 0.614, 0.370, "Q")

    # --- Panel Q2 (Bar+Scatter) ---
    axQ2 = fig.add_axes([0.858, r4_y, 0.078, r4_h])
    q_wt_pts = [
        np.clip(rng.normal(0.46, 0.16, 15), 0.18, 0.85),
        np.clip(rng.normal(0.44, 0.15, 15), 0.18, 0.82),
        np.clip(rng.normal(1.04, 0.25, 15), 0.56, 1.56),
    ]
    xq2 = _draw_bar_pts(
        axQ2, [np.mean(p) for p in q_wt_pts], q_wt_pts,
        [C["grey_bar"], C["blue"], C["coral"]],
        [C["grey_edge"], C["blue_edge"], C["coral_edge"]],
        width=0.66, pt_size=9.5, rng=rng,
    )
    _bracket(axQ2, 0, 1, 0.96, 0.045, "ns", lw=0.75, fs=6.2, text_pad=0.02)
    _bracket(axQ2, 1, 2, 1.72, 0.045, "****", lw=0.75, fs=6.4, text_pad=0.01)
    _bracket(axQ2, 0, 2, 1.98, 0.045, "****", lw=0.75, fs=6.4, text_pad=0.01)
    axQ2.set_xlim(-0.62, 2.62)
    axQ2.set_ylim(0, 2.25)
    axQ2.set_yticks([0.0, 0.5, 1.0, 1.5, 2.0])
    axQ2.set_xticks(xq2)
    axQ2.set_xticklabels(["基准", r"$\Delta$Q组", r"$\Delta$P组"], fontsize=6.4)
    axQ2.set_title("样本M2", fontsize=7.8, pad=4.0)
    axQ2.set_ylabel("终态质量 (g)", fontsize=7.0, labelpad=1.5)
    _style_ax(axQ2, spine_lw=0.88, tick_size=6.5)

    # =========================================================================
    # 第 5 行: R1, R2, S1, S2, T   (y = 0.046 .. 0.162, h = 0.116)
    # =========================================================================
    r5_y, r5_h = 0.046, 0.116

    # --- Panel R1 (Line) ---
    axR1 = fig.add_axes([0.048, r5_y, 0.132, r5_h])
    r_x = np.array([0, 10, 13, 15, 16, 20])
    _draw_line_err(
        axR1, r_x,
        [
            {"y": [0, 62, 112, 185, 325, 545], "err": [0, 12, 18, 28, 42, 68], "color": C["dark_line"], "label": "基准组"},
            {"y": [0, 56, 102, 155, 265, 480], "err": [0, 10, 16, 24, 36, 58], "color": C["blue_line"], "label": r"$\Delta$Q1/2组"},
            {"y": [0, 92, 195, 335, 565, 1105], "err": [0, 16, 30, 48, 72, 155], "color": C["red_line"], "label": r"$\Delta$P组"},
        ],
        title="样本C1", xlabel="运行天数", ylabel=r"扩展体积 ($\mathrm{mm}^3$)",
        xlim=(0, 24.5), ylim=(0, 1520), xticks=[0, 5, 10, 15, 20, 25], yticks=[0, 500, 1000, 1500],
    )
    _vbracket(axR1, 21.8, 545, 1105, 0.6, "*", lw=0.75, fs=7.0)
    _vbracket(axR1, 23.6, 480, 1105, 0.6, "**", lw=0.75, fs=7.0)
    _panel_label(fig, 0.008, 0.184, "R")

    # --- Panel R2 (Bar+Scatter) ---
    axR2 = fig.add_axes([0.244, r5_y, 0.078, r5_h])
    r_wt_pts = [
        np.clip(rng.normal(0.68, 0.25, 15), 0.25, 1.38),
        np.clip(rng.normal(0.56, 0.22, 15), 0.18, 1.15),
        np.clip(rng.normal(1.48, 0.45, 15), 0.85, 3.05),
    ]
    xr2 = _draw_bar_pts(
        axR2, [np.mean(p) for p in r_wt_pts], r_wt_pts,
        [C["grey_bar"], C["blue"], C["coral"]],
        [C["grey_edge"], C["blue_edge"], C["coral_edge"]],
        width=0.66, pt_size=9.5, rng=rng,
    )
    _bracket(axR2, 0, 1, 1.56, 0.08, "ns", lw=0.75, fs=6.2, text_pad=0.03)
    _bracket(axR2, 1, 2, 2.75, 0.08, "****", lw=0.75, fs=6.4, text_pad=0.02)
    _bracket(axR2, 0, 2, 3.22, 0.08, "***", lw=0.75, fs=6.4, text_pad=0.02)
    axR2.set_xlim(-0.62, 2.62)
    axR2.set_ylim(0, 3.65)
    axR2.set_yticks([0, 1, 2, 3])
    axR2.set_xticks(xr2)
    axR2.set_xticklabels(["基准", r"$\Delta$Q组", r"$\Delta$P组"], fontsize=6.4)
    axR2.set_title("样本C1", fontsize=7.8, pad=4.0)
    axR2.set_ylabel("终态质量 (g)", fontsize=7.0, labelpad=1.5)
    _style_ax(axR2, spine_lw=0.88, tick_size=6.5)

    # --- Panel S1 (Line) ---
    axS1 = fig.add_axes([0.398, r5_y, 0.128, r5_h])
    s_x = np.array([11, 13, 16, 18])
    _draw_line_err(
        axS1, s_x,
        [
            {"y": [18, 45, 118, 222], "err": [6, 12, 22, 34], "color": C["blue_line"], "label": "参照组"},
            {"y": [12, 35, 96, 172], "err": [5, 10, 18, 28], "color": C["dark_line"], "label": r"$\Delta$Q组"},
            {"y": [86, 298, 622, 1185], "err": [14, 34, 62, 115], "color": C["red_line"], "label": r"$\Delta$P"},
        ],
        title="样本L1", xlabel="运行天数", ylabel=r"扩展体积 ($\mathrm{mm}^3$)",
        xlim=(10.0, 20.5), ylim=(0, 1520), xticks=[10, 12, 14, 16, 18, 20], yticks=[0, 500, 1000, 1500],
    )
    axS1.text(18.35, 1185, "****", ha="left", va="center", fontsize=6.8, fontweight="bold", color="#1A1A1A")
    _panel_label(fig, 0.344, 0.184, "S")

    # --- Panel S2 (Bar+Scatter) ---
    axS2 = fig.add_axes([0.584, r5_y, 0.076, r5_h])
    s_wt_pts = [
        np.clip(rng.normal(0.55, 0.25, 15), 0.12, 1.15),
        np.clip(rng.normal(0.45, 0.20, 15), 0.12, 1.05),
        np.clip(rng.normal(1.74, 0.55, 15), 0.72, 2.58),
    ]
    xs2 = _draw_bar_pts(
        axS2, [np.mean(p) for p in s_wt_pts], s_wt_pts,
        [C["grey_bar"], C["blue"], C["coral"]],
        [C["grey_edge"], C["blue_edge"], C["coral_edge"]],
        width=0.66, pt_size=9.5, rng=rng,
    )
    _bracket(axS2, 0, 1, 1.32, 0.07, "ns", lw=0.75, fs=6.2, text_pad=0.03)
    _bracket(axS2, 1, 2, 2.66, 0.07, "****", lw=0.75, fs=6.4, text_pad=0.02)
    _bracket(axS2, 0, 2, 2.98, 0.07, "****", lw=0.75, fs=6.4, text_pad=0.02)
    axS2.set_xlim(-0.62, 2.62)
    axS2.set_ylim(0, 3.35)
    axS2.set_yticks([0, 1, 2, 3])
    axS2.set_xticks(xs2)
    axS2.set_xticklabels(["基准", r"$\Delta$Q组", r"$\Delta$P组"], fontsize=6.4)
    axS2.set_title("样本L1", fontsize=7.8, pad=4.0)
    axS2.set_ylabel("终态质量 (g)", fontsize=7.0, labelpad=1.5)
    _style_ax(axS2, spine_lw=0.88, tick_size=6.5)

    # --- Panel T (Line with external legend) ---
    axT = fig.add_axes([0.730, r5_y, 0.136, r5_h])
    t_x = np.array([0, 7, 14, 17, 19, 21, 33])
    _draw_line_err(
        axT, t_x,
        [
            {"y": [0, 30, 142, 285, 395, 495, 1185], "err": [0, 8, 22, 38, 48, 56, 130], "color": C["orange_line"], "label": "对照方案"},
            {"y": [0, 36, 182, 355, 455, 565, 1140], "err": [0, 9, 26, 44, 54, 62, 125], "color": C["dark_line"], "label": "屏蔽 A1"},
            {"y": [0, 25, 102, 202, 292, 382, 1045], "err": [0, 7, 18, 30, 38, 46, 118], "color": C["deep_blue"], "label": "屏蔽 B"},
        ],
        title=r"样本M2 ($\Delta$P环境)", xlabel="运行天数", ylabel=r"扩展体积 ($\mathrm{mm}^3$)",
        xlim=(0, 42), ylim=(0, 2020), xticks=[0, 10, 20, 30, 40], yticks=[0, 500, 1000, 1500, 2000],
        leg_loc="outside_right",
    )
    _panel_label(fig, 0.686, 0.184, "T")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
