# -*- coding: utf-8 -*-
"""d00039: 周期压力响应波形与多组分布统计复合面板（Science 风格 1:1 复刻）。"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

# 字体与出版级渲染配置
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors() -> dict:
    """默认 100% 忠实原图配色；环境变量 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS 触发实时换色。"""
    use_custom = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_custom:
        pal = list(get_palette("auto"))
        if len(pal) < 5:
            pal = (pal * 5)[:5]
        return {
            "group_dots": [pal[0], pal[1], pal[2], pal[3], pal[4]],
            "labels": [pal[0], pal[1], pal[2], pal[3], pal[4]],
            "band_fill": pal[1],
            "band_edge": pal[0],
            "band_alpha_top": 0.30,
            "band_alpha_ribbon": 0.24,
            "ij_dot": pal[0],
            "mean_line": "#111111",
            "wave_color": "#0F172A",
            "table_accent": pal[1],
            "bar_dark": pal[0],
        }
    return {
        "group_dots": ["#7E7E7E", "#C51B6B", "#1F8A92", "#B5121B", "#1F6AB0"],
        "labels": ["#111111", "#C51B6B", "#1F8A92", "#B5121B", "#1F6AB0"],
        "band_fill": "#FCD6B0",
        "band_edge": "#F2AF72",
        "band_alpha_top": 0.68,
        "band_alpha_ribbon": 0.45,
        "ij_dot": "#111111",
        "mean_line": "#111111",
        "wave_color": "#060606",
        "table_accent": "#111111",
        "bar_dark": "#0A0A0A",
    }


def _gen_waveform(rng: np.random.Generator, n: int, split: float, profile: dict) -> tuple[np.ndarray, np.ndarray]:
    """生成高度拟真的高频周期压力脉冲波形。"""
    t = np.linspace(0.0, 1.0, n)
    # 低幅背景微噪与轻度漂移
    base = profile["base_level"] + rng.normal(0.0, profile["base_noise"], size=n)
    base += profile["drift"] * np.sin(2.0 * np.pi * t * 1.8)
    y = np.maximum(-profile["neg_clip"], base)

    # 基线阶段（split 之前）稀疏脉冲
    pre_mask = t < split
    n_pre_spikes = profile["pre_spikes"]
    pre_idx = rng.integers(5, int(n * split) - 5, size=n_pre_spikes)
    pre_amps = rng.exponential(scale=profile["pre_scale"], size=n_pre_spikes) + profile["pre_offset"]
    pre_amps = np.clip(pre_amps, 15.0, profile["pre_max"])
    # 少量超高尖峰
    for k in rng.choice(pre_idx, size=profile["pre_tall_n"], replace=False):
        y[k] += rng.uniform(profile["pre_tall_lo"], profile["pre_tall_hi"])
        if k + 1 < n:
            y[k + 1] += rng.uniform(20.0, 80.0)
    for k, amp in zip(pre_idx, pre_amps):
        w = int(rng.integers(1, 3))
        y[max(0, k - w):min(n, k + w + 1)] = np.maximum(
            y[max(0, k - w):min(n, k + w + 1)],
            base[k] + amp * np.exp(-0.5 * ((np.arange(max(0, k - w), min(n, k + w + 1)) - k) / 0.9) ** 2),
        )

    # 高亮窗内触发峰（尤其第 1 组具有显著高尖峰）
    win_lo, win_hi = profile["win"]
    i0, i1 = int(win_lo * n), int(win_hi * n)
    win_spikes = rng.integers(i0, max(i0 + 1, i1), size=profile["win_spikes"])
    for k in win_spikes:
        y[k] = max(y[k], rng.uniform(profile["win_lo_amp"], profile["win_hi_amp"]))

    # 响应阶段（split 之后）密集高频强脉冲
    post_idx = rng.integers(int(n * split), n - 4, size=profile["post_spikes"])
    post_amps = rng.gamma(shape=profile["post_shape"], scale=profile["post_scale"], size=len(post_idx))
    post_amps = np.clip(post_amps, 20.0, profile["post_max"])
    for k, amp in zip(post_idx, post_amps):
        w = int(rng.integers(1, 4))
        lo, hi = max(0, k - w), min(n, k + w + 1)
        shape = np.exp(-0.5 * ((np.arange(lo, hi) - k) / (0.75 + 0.35 * w)) ** 2)
        y[lo:hi] = np.maximum(y[lo:hi], base[k] + amp * shape)

    # 少数负向回弹（与原图第 2、3 面板下探特征一致）
    if profile["neg_dips"] > 0:
        dip_idx = rng.integers(int(n * (split - 0.08)), n - 2, size=profile["neg_dips"])
        for k in dip_idx:
            y[k] = -rng.uniform(8.0, profile["neg_clip"])

    y = np.clip(y, -profile["neg_clip"], 452.0)
    return t, y


def _gen_peak_strips(rng: np.random.Generator, n_reps: int, mean_hi: float, max_val: float, n_range: tuple[int, int]) -> list[tuple[np.ndarray, np.ndarray]]:
    """生成 Panel H 每列内多条垂直重复采样点带（稀疏高值 + 密集低值）。"""
    strips = []
    xs = np.linspace(0.14, 0.86, n_reps)
    for x0 in xs:
        cnt = int(rng.integers(n_range[0], n_range[1]))
        # 混合分布：大量 38–120 集中点 + 指数尾高值点
        n_low = int(cnt * 0.66)
        n_hi = cnt - n_low
        y_low = rng.uniform(37.0, 92.0, size=n_low) + rng.normal(0.0, 5.5, size=n_low)
        y_hi = 82.0 + rng.exponential(scale=mean_hi, size=n_hi)
        ys = np.concatenate([y_low, y_hi])
        ys = np.clip(ys, 37.0, max_val)
        xj = x0 + rng.normal(0.0, 0.006, size=len(ys))
        strips.append((xj, ys))
    return strips


def _beeswarm_offsets(values: np.ndarray, step: float = 0.135, tol_y: float = 11.0) -> np.ndarray:
    """简洁确定性微扰排布，避免散点互相遮盖。"""
    order = np.argsort(values)
    offsets = np.zeros(len(values), dtype=float)
    placed: list[tuple[float, float]] = []
    for idx in order:
        yv = values[idx]
        cand = 0.0
        for level in (0.0, -1.0, 1.0, -2.0, 2.0, -3.0, 3.0):
            x_try = level * step
            collision = any(abs(yv - py) < tol_y and abs(x_try - px) < step * 0.88 for px, py in placed)
            if not collision:
                cand = x_try
                break
        offsets[idx] = cand
        placed.append((cand, yv))
    return offsets


def main() -> None:
    rng = np.random.default_rng(2026039)
    pal = _resolve_colors()

    # 原图 1724 x 922 -> ar = 1.870
    fig = plt.figure(figsize=(13.6, 7.28), facecolor="#FFFFFF")

    # 竖排堆叠中文标签：与原图竖向轮廓 1:1 对应，同时彻底消除旋转标签包围盒重叠
    group_names_4 = ["基\n准\n组", "通\n道\nA", "通\n道\nB", "联\n合\n组"]
    group_names_5 = ["基\n准\n组", "通\n道\nA", "通\n道\nB", "联\n合\n组", "外\n参\n组"]

    # ===== 顶行：4 个周期压力波形面板 =====
    y_top0, y_top_h = 0.715, 0.252
    x_left_all, x_right_all = 0.088, 0.942
    gap_top = 0.025
    w_top = (x_right_all - x_left_all - 3 * gap_top) / 4.0

    # 与原图一致的 4 组高亮窗位置和脉冲形态
    profiles = [
        dict(
            base_level=9.0, base_noise=4.2, drift=2.4, neg_clip=14.0,
            pre_spikes=85, pre_scale=25.0, pre_offset=16.0, pre_max=125.0,
            pre_tall_n=2, pre_tall_lo=130.0, pre_tall_hi=210.0,
            win=(0.602, 0.626), win_spikes=16, win_lo_amp=140.0, win_hi_amp=448.0,
            post_spikes=270, post_shape=2.0, post_scale=56.0, post_max=395.0,
            neg_dips=3,
        ),
        dict(
            base_level=6.0, base_noise=3.0, drift=1.8, neg_clip=32.0,
            pre_spikes=50, pre_scale=18.0, pre_offset=12.0, pre_max=95.0,
            pre_tall_n=2, pre_tall_lo=140.0, pre_tall_hi=270.0,
            win=(0.542, 0.573), win_spikes=10, win_lo_amp=55.0, win_hi_amp=165.0,
            post_spikes=310, post_shape=2.3, post_scale=88.0, post_max=450.0,
            neg_dips=14,
        ),
        dict(
            base_level=12.0, base_noise=5.5, drift=3.2, neg_clip=22.0,
            pre_spikes=145, pre_scale=36.0, pre_offset=18.0, pre_max=215.0,
            pre_tall_n=5, pre_tall_lo=170.0, pre_tall_hi=300.0,
            win=(0.592, 0.624), win_spikes=14, win_lo_amp=80.0, win_hi_amp=260.0,
            post_spikes=300, post_shape=2.1, post_scale=86.0, post_max=448.0,
            neg_dips=10,
        ),
        dict(
            base_level=8.0, base_noise=3.8, drift=2.0, neg_clip=12.0,
            pre_spikes=90, pre_scale=26.0, pre_offset=13.0, pre_max=165.0,
            pre_tall_n=4, pre_tall_lo=180.0, pre_tall_hi=360.0,
            win=(0.658, 0.688), win_spikes=10, win_lo_amp=45.0, win_hi_amp=160.0,
            post_spikes=245, post_shape=2.0, post_scale=52.0, post_max=325.0,
            neg_dips=2,
        ),
    ]

    top_axes = []
    win_fig_spans = []
    for i in range(4):
        ax = fig.add_axes([x_left_all + i * (w_top + gap_top), y_top0, w_top, y_top_h])
        prof = profiles[i]
        t, y = _gen_waveform(rng, n=1900, split=prof["win"][1], profile=prof)

        # 竖向高亮时间窗（从波形底部直达周期条下方）
        w0, w1 = prof["win"]
        ax.axvspan(
            w0, w1, ymin=0.0, ymax=0.922,
            facecolor=pal["band_fill"], edgecolor=pal["band_edge"],
            alpha=pal["band_alpha_top"], linewidth=0.9, zorder=1,
        )
        # 波形曲线
        ax.plot(t, y, color=pal["wave_color"], linewidth=0.50, zorder=2)

        # 顶部黑白周期指示条（紧贴上框边，3段黑色激励段，4段白色间歇段）
        bar_y0, bar_h = 456.0, 38.0
        ax.axhline(455.5, color="#222222", linewidth=0.75, zorder=3)
        for bs, be in ((0.06, 0.285), (0.388, 0.612), (0.715, 0.94)):
            ax.add_patch(
                Rectangle(
                    (bs, bar_y0), be - bs, bar_h,
                    facecolor=pal["bar_dark"], edgecolor=pal["bar_dark"], linewidth=0.4, zorder=4,
                )
            )

        ax.set_xlim(-0.02, 1.02)
        ax.set_ylim(-36.0, 494.0)
        for sp in ax.spines.values():
            sp.set_color("#222222")
            sp.set_linewidth(0.85)
        ax.set_xticks([])
        if i == 0:
            ax.set_yticks([0, 100, 200, 300, 400])
            ax.tick_params(axis="y", labelsize=10.5, length=3.5, width=0.8, color="#222222")
            ax.set_ylabel("压力 (mmHg)", fontsize=11.5, labelpad=6, color="#111111")
        else:
            ax.set_yticks([])

        # 记录窗口底边在 Figure 坐标下的精确左右端点
        pos = ax.get_position()
        x0_fig = pos.x0 + ((w0 - (-0.02)) / 1.04) * pos.width
        x1_fig = pos.x0 + ((w1 - (-0.02)) / 1.04) * pos.width
        win_fig_spans.append((x0_fig, x1_fig, pos.y0))
        top_axes.append(ax)

    # ===== 下行 Panel H：多组峰值分布垂直点带 =====
    h_x0, h_y0, h_w, h_h = 0.088, 0.195, 0.220, 0.302
    ax_h = fig.add_axes([h_x0, h_y0, h_w, h_h])
    ax_h.spines["top"].set_visible(False)
    ax_h.spines["right"].set_visible(False)
    ax_h.spines["left"].set_color("#222222")
    ax_h.spines["bottom"].set_color("#222222")
    ax_h.spines["left"].set_linewidth(0.95)
    ax_h.spines["bottom"].set_linewidth(0.95)

    strip_specs = [
        (7, 94.0, 442.0, (28, 60)),
        (8, 68.0, 398.0, (26, 56)),
        (7, 46.0, 242.0, (20, 42)),
        (8, 42.0, 298.0, (22, 50)),
    ]
    for g, (n_rep, mhi, mxv, nrg) in enumerate(strip_specs):
        strips = _gen_peak_strips(rng, n_rep, mhi, mxv, nrg)
        for xj, ys in strips:
            ax_h.scatter(
                g + xj, ys,
                s=5.6, color=pal["group_dots"][g],
                alpha=0.62, edgecolors="none", zorder=2,
            )
        if g > 0:
            ax_h.axvline(g, color="#222222", linestyle=(0, (3.2, 2.6)), linewidth=1.0, zorder=3)

    ax_h.set_xlim(0.0, 4.0)
    ax_h.set_ylim(0.0, 500.0)
    ax_h.set_yticks([0, 100, 200, 300, 400, 500])
    ax_h.tick_params(axis="y", labelsize=10.5, length=3.5, width=0.85, color="#222222")
    ax_h.set_ylabel("压力 (mmHg)", fontsize=11.5, labelpad=6, color="#111111")
    ax_h.set_xticks([0.5, 1.5, 2.5, 3.5])
    ax_h.set_xticklabels(group_names_4, fontsize=10.6, va="top", ha="center", linespacing=1.08)
    ax_h.tick_params(axis="x", length=0, pad=6)
    for lbl, col in zip(ax_h.get_xticklabels(), pal["labels"][:4]):
        lbl.set_color(col)

    # ===== 跨子图连接带：顶行 4 个高亮窗 -> Panel H 对应 4 列 =====
    h_pos = ax_h.get_position()
    for g in range(4):
        tx0, tx1, ty0 = win_fig_spans[g]
        bx0 = h_pos.x0 + (g / 4.0) * h_pos.width + 0.0025
        bx1 = h_pos.x0 + ((g + 1) / 4.0) * h_pos.width - 0.0025
        by1 = h_pos.y1
        poly = Polygon(
            [(tx0, ty0), (tx1, ty0), (bx1, by1), (bx0, by1)],
            closed=True,
            facecolor=pal["band_fill"],
            edgecolor=pal["band_edge"],
            alpha=pal["band_alpha_ribbon"],
            linewidth=1.1,
            transform=fig.transFigure,
            zorder=0.6,
        )
        fig.add_artist(poly)

    # ===== 下行 Panel I 左侧：平均压力散点与均值线 =====
    i_x0, i_y0, i_w, i_h = 0.380, 0.195, 0.112, 0.302
    ax_i = fig.add_axes([i_x0, i_y0, i_w, i_h])
    ax_i.spines["top"].set_visible(False)
    ax_i.spines["right"].set_visible(False)
    ax_i.spines["left"].set_color("#222222")
    ax_i.spines["bottom"].set_color("#222222")
    ax_i.spines["left"].set_linewidth(0.95)
    ax_i.spines["bottom"].set_linewidth(0.95)

    mean_data = [
        np.array([64.0, 77.0, 84.0, 142.0, 152.0, 160.0, 198.0, 204.0]),
        np.array([65.0, 71.0, 78.0, 86.0, 89.0, 94.0, 180.0, 182.0]),
        np.array([72.0, 76.0, 82.0, 86.0, 90.0, 92.0, 93.0]),
        np.array([41.0, 48.0, 54.0, 58.0, 61.0, 64.0, 70.0, 106.0]),
    ]
    for g, vals in enumerate(mean_data):
        offs = _beeswarm_offsets(vals, step=0.19, tol_y=12.0)
        ax_i.scatter(
            g + offs, vals,
            s=23, color=pal["ij_dot"], edgecolors="none", zorder=3,
        )
        med = float(np.median(vals))
        ax_i.plot([g - 0.33, g + 0.33], [med, med], color=pal["mean_line"], linewidth=1.1, zorder=2)

    ax_i.set_xlim(-0.55, 3.55)
    ax_i.set_ylim(0.0, 255.0)
    ax_i.set_yticks([0, 50, 100, 150, 200, 250])
    ax_i.tick_params(axis="y", labelsize=10.5, length=3.5, width=0.85, color="#222222")
    ax_i.set_ylabel("压力 (mmHg)", fontsize=11.5, labelpad=6, color="#111111")
    ax_i.set_xticks([0, 1, 2, 3])
    ax_i.set_xticklabels(group_names_4, fontsize=10.6, va="top", ha="center", linespacing=1.08)
    ax_i.tick_params(axis="x", length=0, pad=6)
    for lbl, col in zip(ax_i.get_xticklabels(), pal["labels"][:4]):
        lbl.set_color(col)
    ax_i.set_title("平均压力", fontsize=12.5, pad=10, color="#111111")

    # ===== 下行 Panel I 右侧：三线统计回归表 =====
    ax_tbl = fig.add_axes([0.510, 0.195, 0.222, 0.328])
    ax_tbl.axis("off")
    ax_tbl.set_xlim(0.0, 1.0)
    ax_tbl.set_ylim(0.0, 1.0)

    ax_tbl.text(0.50, 0.90, "K-W 检验 $p = 0.0362$", ha="center", va="center", fontsize=11.5, color="#111111")
    ax_tbl.text(0.50, 0.77, r"压力 $\sim \beta_{\mathrm{A}} + \beta_{\mathrm{B}}$", ha="center", va="center", fontsize=11.5, color="#111111")

    # 三线表水平线
    for yy in (0.64, 0.45, 0.06):
        ax_tbl.plot([0.04, 0.96], [yy, yy], color=pal["table_accent"], linewidth=0.95)

    # 表头
    ax_tbl.text(0.41, 0.545, r"$\beta$", ha="center", va="center", fontsize=11.8, color="#111111")
    ax_tbl.text(0.75, 0.545, "单侧 p 值", ha="center", va="center", fontsize=11.2, color="#111111")

    # 表体
    rows = [
        ("通道A", "-16.01", "0.0458", 0.335),
        ("通道B", "-47.11", "0.0013", 0.165),
    ]
    for name, beta, pval, yy in rows:
        ax_tbl.text(0.16, yy, name, ha="center", va="center", fontsize=11.2, color="#111111")
        ax_tbl.text(0.41, yy, beta, ha="center", va="center", fontsize=11.2, color="#111111")
        ax_tbl.text(0.75, yy, pval, ha="center", va="center", fontsize=11.2, color="#111111")

    # ===== 下行 Panel J：五组指标差异与显著性连线 =====
    j_x0, j_y0, j_w, j_h = 0.802, 0.195, 0.128, 0.242
    ax_j = fig.add_axes([j_x0, j_y0, j_w, j_h])
    ax_j.spines["top"].set_visible(False)
    ax_j.spines["right"].set_visible(False)
    ax_j.spines["left"].set_color("#222222")
    ax_j.spines["bottom"].set_color("#222222")
    ax_j.spines["left"].set_linewidth(0.95)
    ax_j.spines["bottom"].set_linewidth(0.95)

    j_data = [
        np.array([2.0, 2.3, 2.5, 2.6, 2.75, 2.9, 3.25, 3.45]),
        np.array([2.45, 2.55, 2.7, 2.8, 3.2, 3.45, 3.65, 3.8]),
        np.array([-1.4, -0.35, 0.65, 1.0, 1.35, 1.5, 1.65]),
        np.array([-2.95, -2.05, -0.9, -0.3, 0.4, 0.75, 2.55, 2.85]),
        np.array([-5.8, -5.55, -3.55, -3.15]),
    ]
    for g, vals in enumerate(j_data):
        offs = _beeswarm_offsets(vals, step=0.19, tol_y=0.55)
        ax_j.scatter(
            g + offs, vals,
            s=22, color=pal["ij_dot"], edgecolors="none", zorder=3,
        )
        mean_v = float(np.mean(vals))
        ax_j.plot([g - 0.34, g + 0.34], [mean_v, mean_v], color=pal["mean_line"], linewidth=1.1, zorder=2)

    ax_j.set_xlim(-0.55, 4.55)
    ax_j.set_ylim(-8.0, 4.2)
    ax_j.set_yticks([-8, -6, -4, -2, 0, 2, 4])
    ax_j.tick_params(axis="y", labelsize=10.5, length=3.5, width=0.85, color="#222222")
    ax_j.set_ylabel(r"相对变化 $\Delta \eta$", fontsize=11.5, labelpad=4, color="#111111")
    ax_j.set_xticks([0, 1, 2, 3, 4])
    ax_j.set_xticklabels(group_names_5, fontsize=10.4, va="top", ha="center", linespacing=1.08)
    ax_j.tick_params(axis="x", length=0, pad=6)
    for lbl, col in zip(ax_j.get_xticklabels(), pal["labels"][:5]):
        lbl.set_color(col)

    # 三层水平显著性括号（与原图一致：无竖钩纯水平细线）
    brackets = [
        (0.0, 2.0, 4.85, "0.0084"),
        (0.0, 3.0, 6.45, "0.0084"),
        (0.0, 4.0, 8.05, "0.0003"),
    ]
    for x0_b, x1_b, yb, ptxt in brackets:
        ax_j.plot([x0_b, x1_b], [yb, yb], color="#111111", linewidth=0.95, clip_on=False)
        ax_j.text(
            0.5 * (x0_b + x1_b), yb + 0.25, ptxt,
            ha="center", va="bottom", fontsize=10.2, color="#111111", clip_on=False,
        )
    ax_j.text(
        2.0, 10.2, "通道B 特征值",
        ha="center", va="bottom", fontsize=12.5, color="#111111", clip_on=False,
    )

    # ===== 面板字母标识 H / I / J（与原图一样稳稳落在连接带下方留白区） =====
    fig.text(0.044, 0.495, "H", fontsize=17.0, fontweight="normal", ha="left", va="center", color="#111111")
    fig.text(0.340, 0.486, "I", fontsize=17.0, fontweight="normal", ha="left", va="center", color="#111111")
    fig.text(0.764, 0.495, "J", fontsize=17.0, fontweight="normal", ha="left", va="center", color="#111111")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00039.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
