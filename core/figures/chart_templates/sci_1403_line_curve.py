# -*- coding: utf-8 -*-
"""
多轨信号峰值对比图（总览 + 双区段局部放大复合面板）
1:1 出版级纯代码复刻，已完成中文化与领域术语脱敏。
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import ConnectionPatch, Rectangle
import numpy as np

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


def _resolve_colors():
    """默认严格还原原图配色；换色环境变量激活时整体显著切换。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return {
            "primary": cmap(0.18),
            "accent": cmap(0.76),
            "teal": cmap(0.42),
            "gold": cmap(0.88),
            "bar": cmap(0.32),
            "bar_edge": cmap(0.55),
            "chevron": cmap(0.62),
            "block": cmap(0.12),
            "text": "#111111",
        }
    if pal_env or cust_env:
        pal = get_palette("auto")
        if len(pal) < 5:
            pal = list(pal) + ["#2E86AB", "#E05A47", "#3CA39A", "#C7A73A", "#8C9BA5"]
        return {
            "primary": pal[0],
            "accent": pal[1],
            "teal": pal[2],
            "gold": pal[3],
            "bar": pal[4],
            "bar_edge": pal[0],
            "chevron": pal[2],
            "block": pal[0],
            "text": "#111111",
        }
    return {
        "primary": "#080808",
        "accent": "#E86247",
        "teal": "#4CA69F",
        "gold": "#C7A73A",
        "bar": "#D5DEE3",
        "bar_edge": "#8A8B8A",
        "chevron": "#0101FF",
        "block": "#080808",
        "text": "#080808",
    }


def _gauss(x, mu, sigma, amp):
    return amp * np.exp(-0.5 * ((x - mu) / sigma) ** 2)


def _build_overview_signals(rng, n=520):
    """构造总览面板 7 条通道信号（归一化到各自量程比例 0..1）。"""
    x = np.linspace(0.0, 1.0, n)

    # 通道 1：核心簇（广谱连续峰包络）
    t1 = np.full(n, 0.03)
    mounds = [
        (0.025, 0.008, 0.22),
        (0.082, 0.007, 0.28),
        (0.108, 0.006, 0.31),
        (0.128, 0.006, 0.28),
        (0.172, 0.009, 0.42),
        (0.194, 0.009, 0.56),
        (0.207, 0.007, 0.46),
        (0.308, 0.009, 0.62),
        (0.320, 0.008, 0.32),
        (0.362, 0.010, 0.14),
        (0.415, 0.012, 0.16),
        (0.455, 0.011, 0.19),
        (0.492, 0.009, 0.13),
        (0.551, 0.012, 0.54),  # 近簇高亮窗口（青绿框内高耸）
        (0.683, 0.015, 0.51),
        (0.706, 0.010, 0.25),
        (0.760, 0.010, 0.24),
        (0.790, 0.014, 0.19),
        (0.835, 0.012, 0.28),
        (0.875, 0.011, 0.62),
        (0.896, 0.009, 0.36),
        (0.920, 0.010, 0.44),
        (0.946, 0.009, 0.37),
        (0.976, 0.008, 0.53),
        (0.994, 0.007, 0.80),
    ]
    for mu, sig, amp in mounds:
        t1 += _gauss(x, mu, sig, amp)
    t1 += rng.uniform(0.0, 0.08, n) + rng.exponential(0.03, n)
    # 压低远簇窗口（金框 0.598..0.646）形成鲜明对比
    far_mask = (x >= 0.598) & (x <= 0.646)
    t1[far_mask] = np.clip(t1[far_mask] * 0.26 + rng.uniform(0.01, 0.04, far_mask.sum()), 0.01, 0.13)
    t1 = np.clip(t1, 0.0, 0.96)

    def _spiky_subband(scale_noise=0.05, extra_spikes=None, far_damp=0.22):
        y = np.zeros(n)
        # 与核心簇对齐的窄脉冲簇
        clusters = [
            (0.024, 0.005, 0.38, 4),
            (0.084, 0.002, 0.78, 1),
            (0.112, 0.004, 0.35, 3),
            (0.130, 0.003, 0.36, 2),
            (0.168, 0.005, 0.42, 4),
            (0.193, 0.005, 0.88, 5),
            (0.207, 0.004, 0.45, 3),
            (0.308, 0.005, 0.94, 6),
            (0.551, 0.008, 0.58, 6),  # 近簇窗口内显著簇
            (0.684, 0.008, 0.32, 6),
            (0.758, 0.004, 0.64, 2),
            (0.812, 0.003, 0.46, 2),
            (0.875, 0.007, 0.86, 6),
            (0.955, 0.008, 0.34, 4),
            (0.985, 0.006, 0.40, 3),
        ]
        for mu, sig, amp, k in clusters:
            for _ in range(k):
                pos = mu + rng.normal(0.0, sig * 0.75)
                h = amp * rng.uniform(0.38, 1.05)
                idx = int(np.clip(round(pos * (n - 1)), 0, n - 1))
                y[idx] = max(y[idx], h)
                if idx + 1 < n:
                    y[idx + 1] = max(y[idx + 1], h * rng.uniform(0.3, 0.7))
        # 背景稀疏毛刺（更饱满连续的低底噪梳齿，还原原图密度）
        bg_mask = rng.random(n) < 0.42
        y[bg_mask] = np.maximum(y[bg_mask], rng.exponential(scale_noise * 0.95, bg_mask.sum()))
        y += rng.uniform(0.015, 0.065, n)
        if extra_spikes:
            for pos, h in extra_spikes:
                idx = int(np.clip(round(pos * (n - 1)), 0, n - 1))
                y[idx] = max(y[idx], h)
        y[far_mask] *= far_damp
        return np.clip(y, 0.0, 0.97)

    t2 = _spiky_subband(0.06, [(0.084, 0.80), (0.764, 0.78), (0.874, 0.90)], far_damp=0.28)
    t3 = _spiky_subband(0.05, [(0.084, 0.72), (0.193, 0.92), (0.307, 0.90), (0.762, 0.82)], far_damp=0.22)
    t4 = _spiky_subband(0.09, [(0.084, 0.76), (0.205, 0.62), (0.692, 0.56), (0.868, 0.93)], far_damp=0.35)
    t4 = np.clip(t4 * 0.82 + rng.random(n) * (rng.random(n) < 0.16) * 0.22, 0.0, 0.95)
    t5 = _spiky_subband(0.06, [(0.084, 0.70), (0.192, 0.88), (0.307, 0.91), (0.550, 0.58)], far_damp=0.20)

    # 通道 6：主控信号（珊瑚红，密集细梳 + 中等峰）
    t6 = rng.uniform(0.03, 0.14, n) + rng.exponential(0.04, n)
    p6_locs = [
        (0.018, 0.78), (0.028, 0.48), (0.085, 0.45), (0.115, 0.26), (0.171, 0.34),
        (0.193, 0.38), (0.309, 0.40), (0.431, 0.31), (0.506, 0.34), (0.548, 0.47),
        (0.556, 0.39), (0.680, 0.35), (0.755, 0.32), (0.805, 0.34), (0.873, 0.42),
        (0.892, 0.36), (0.946, 0.29), (0.986, 0.39),
    ]
    for pos, h in p6_locs:
        t6 += _gauss(x, pos, 0.0055, h * 0.75)
    t6 += (rng.random(n) < 0.18) * rng.uniform(0.08, 0.22, n)
    t6[far_mask] *= 0.45
    t6 = np.clip(t6, 0.0, 0.92)

    # 通道 7：输出响应（珊瑚红，稀疏高耸针状峰）
    t7 = rng.uniform(0.0, 0.04, n)
    needle_clusters = [
        (0.022, 0.007, 0.92, 4),
        (0.086, 0.005, 0.88, 2),
        (0.114, 0.009, 0.82, 4),
        (0.174, 0.012, 0.90, 5),
        (0.200, 0.007, 0.90, 3),
        (0.236, 0.008, 0.48, 2),
        (0.307, 0.009, 0.92, 6),
        (0.352, 0.006, 0.42, 2),
        (0.415, 0.012, 0.48, 3),
        (0.460, 0.010, 0.44, 3),
        (0.494, 0.005, 0.62, 2),
        (0.551, 0.009, 0.92, 6),  # 近簇窗口内高密度输出
        (0.676, 0.012, 0.86, 6),
        (0.706, 0.010, 0.78, 4),
        (0.766, 0.016, 0.85, 6),
        (0.818, 0.014, 0.88, 5),
        (0.875, 0.012, 0.90, 7),
        (0.920, 0.010, 0.70, 4),
        (0.952, 0.009, 0.82, 4),
        (0.985, 0.008, 0.88, 4),
    ]
    for mu, sig, amp, k in needle_clusters:
        for _ in range(k):
            pos = mu + rng.normal(0.0, sig * 0.75)
            idx = int(np.clip(round(pos * (n - 1)), 0, n - 1))
            t7[idx] = max(t7[idx], amp * rng.uniform(0.48, 1.02))
    bg7 = rng.random(n) < 0.08
    t7[bg7] = np.maximum(t7[bg7], rng.uniform(0.12, 0.35, bg7.sum()))
    t7[far_mask] *= 0.16
    t7 = np.clip(t7, 0.0, 0.95)

    return x, [t1, t2, t3, t4, t5, t6, t7]


def _build_zoom_signals(rng, is_close=True):
    """构造放大面板数据：前 5 条为宽柱分箱阶梯直方图，后 2 条为高分辩率尖峰。"""
    nbins = 44
    bx = np.linspace(0.0, 1.0, nbins, endpoint=False)
    bw = 1.0 / nbins

    if is_close:
        # 核心邻近区段（高信号）
        # 1. 核心簇 [0-200] 拱形高峰
        centers = bx + 0.5 * bw
        b1 = 0.08 + 0.62 * np.exp(-0.5 * ((centers - 0.45) / 0.22) ** 2)
        b1 += rng.uniform(-0.04, 0.05, nbins)
        b1 = np.clip(b1, 0.05, 0.76)

        # 2. 子带 1 [0-80]（锯齿分箱峰，对比鲜明）
        b2 = rng.uniform(0.03, 0.10, nbins)
        vals2 = [
            0.05, 0.08, 0.06, 0.04, 0.05, 0.07, 0.05, 0.06, 0.11, 0.14,
            0.22, 0.36, 0.48, 0.42, 0.32, 0.35, 0.38, 0.29, 0.24, 0.42,
            0.46, 0.38, 0.32, 0.25, 0.68, 0.34, 0.29, 0.22, 0.18, 0.19,
            0.14, 0.12, 0.15, 0.11, 0.09, 0.10, 0.08, 0.07, 0.05, 0.04,
            0.05, 0.04, 0.03, 0.04,
        ]
        b2 = np.clip(np.array(vals2) + rng.uniform(-0.02, 0.02, nbins), 0.03, 0.74)

        # 3. 子带 2 [0-80]（双峰锯齿分箱）
        vals3 = [
            0.04, 0.08, 0.05, 0.04, 0.05, 0.04, 0.06, 0.08, 0.09, 0.11,
            0.16, 0.32, 0.50, 0.24, 0.16, 0.22, 0.28, 0.24, 0.35, 0.38,
            0.34, 0.46, 0.42, 0.29, 0.36, 0.26, 0.20, 0.46, 0.22, 0.15,
            0.12, 0.10, 0.11, 0.09, 0.08, 0.09, 0.12, 0.15, 0.11, 0.09,
            0.07, 0.06, 0.05, 0.04,
        ]
        b3 = np.clip(np.array(vals3) + rng.uniform(-0.02, 0.02, nbins), 0.03, 0.60)

        # 4. 子带 4 [0-80]（起伏明显的稀疏中峰）
        vals4 = [
            0.03, 0.04, 0.06, 0.12, 0.06, 0.08, 0.05, 0.07, 0.14, 0.09,
            0.36, 0.12, 0.09, 0.18, 0.34, 0.22, 0.12, 0.28, 0.40, 0.22,
            0.18, 0.26, 0.36, 0.28, 0.14, 0.20, 0.38, 0.16, 0.11, 0.32,
            0.12, 0.08, 0.24, 0.22, 0.09, 0.07, 0.16, 0.11, 0.08, 0.06,
            0.05, 0.04, 0.07, 0.12,
        ]
        b4 = np.clip(np.array(vals4) + rng.uniform(-0.015, 0.015, nbins), 0.03, 0.50)

        # 5. 子带 6 [0-80]（高尖锯齿分箱峰）
        vals5 = [
            0.04, 0.06, 0.05, 0.04, 0.05, 0.07, 0.05, 0.06, 0.12, 0.18,
            0.26, 0.48, 0.72, 0.26, 0.20, 0.38, 0.44, 0.32, 0.24, 0.56,
            0.46, 0.58, 0.40, 0.68, 0.52, 0.38, 0.28, 0.42, 0.24, 0.38,
            0.22, 0.15, 0.14, 0.10, 0.09, 0.11, 0.09, 0.10, 0.07, 0.05,
            0.06, 0.05, 0.04, 0.05,
        ]
        b5 = np.clip(np.array(vals5) + rng.uniform(-0.02, 0.02, nbins), 0.03, 0.78)

        # 6. 主控信号 [0-1.00] 高密度尖峰
        nf = 420
        fx = np.linspace(0.0, 1.0, nf)
        f6 = rng.uniform(0.02, 0.11, nf) + rng.exponential(0.035, nf)
        p6 = [
            (0.184, 0.76), (0.292, 0.72), (0.415, 0.88), (0.426, 0.68),
            (0.452, 0.45), (0.468, 0.82), (0.495, 0.55), (0.512, 0.42),
            (0.668, 0.86), (0.685, 0.38), (0.760, 0.35),
        ]
        for mu, amp in p6:
            f6 += _gauss(fx, mu, 0.0028, amp)
        f6 = np.clip(f6, 0.0, 0.94)

        # 7. 输出响应 [0-50] 稀疏高针
        f7 = np.zeros(nf)
        p7 = [
            (0.184, 0.72), (0.282, 0.34), (0.312, 0.38), (0.402, 0.86),
            (0.418, 0.55), (0.435, 0.40), (0.468, 0.64), (0.492, 0.42),
            (0.510, 0.88), (0.558, 0.36), (0.588, 0.70), (0.635, 0.82),
            (0.672, 0.58), (0.692, 0.40), (0.750, 0.32),
        ]
        for mu, amp in p7:
            idx = int(np.clip(round(mu * (nf - 1)), 0, nf - 1))
            f7[idx] = max(f7[idx], amp)
            if idx + 1 < nf:
                f7[idx + 1] = max(f7[idx + 1], amp * rng.uniform(0.25, 0.55))
        bg = rng.random(nf) < 0.08
        f7[bg] = np.maximum(f7[bg], rng.uniform(0.05, 0.16, bg.sum()))
        f7 = np.clip(f7, 0.0, 0.93)
    else:
        # 核心远离区段（低信号，极强对比）
        centers = bx + 0.5 * bw
        b1 = 0.04 + 0.07 * np.exp(-0.5 * ((centers - 0.32) / 0.05) ** 2)
        b1 += 0.05 * np.exp(-0.5 * ((centers - 0.83) / 0.06) ** 2)
        b1 += rng.uniform(0.0, 0.04, nbins)
        b1 = np.clip(b1, 0.02, 0.21)

        b2 = rng.uniform(0.01, 0.06, nbins)
        b2[13:17] = [0.22, 0.21, 0.16, 0.11]
        b2[36:39] = [0.28, 0.26, 0.13]
        b2 = np.clip(b2, 0.01, 0.34)

        b3 = rng.uniform(0.01, 0.05, nbins)
        b3[13:16] = [0.20, 0.14, 0.10]
        b3[36:39] = [0.29, 0.28, 0.12]
        b3 = np.clip(b3, 0.01, 0.34)

        b4 = rng.uniform(0.02, 0.11, nbins)
        b4[6:8] = [0.26, 0.20]
        b4[20:22] = [0.18, 0.24]
        b4[26:28] = [0.28, 0.15]
        b4[36:38] = [0.17, 0.20]
        b4[42:44] = [0.28, 0.14]
        b4 = np.clip(b4, 0.02, 0.33)

        b5 = rng.uniform(0.01, 0.06, nbins)
        b5[13:15] = [0.14, 0.10]
        b5[36:39] = [0.46, 0.34, 0.09]
        b5 = np.clip(b5, 0.01, 0.50)

        nf = 420
        fx = np.linspace(0.0, 1.0, nf)
        f6 = rng.uniform(0.01, 0.06, nf) + rng.exponential(0.018, nf)
        p6 = [
            (0.312, 0.85), (0.358, 0.72), (0.408, 0.81),
            (0.838, 0.90), (0.852, 0.68), (0.878, 0.52),
        ]
        for mu, amp in p6:
            f6 += _gauss(fx, mu, 0.0028, amp)
        f6 = np.clip(f6, 0.0, 0.93)

        f7 = np.zeros(nf)
        p7 = [
            (0.312, 0.18), (0.840, 0.84), (0.852, 0.62), (0.878, 0.45),
        ]
        for mu, amp in p7:
            idx = int(np.clip(round(mu * (nf - 1)), 0, nf - 1))
            f7[idx] = max(f7[idx], amp)
            if idx + 1 < nf:
                f7[idx + 1] = max(f7[idx + 1], amp * 0.4)
        bg = rng.random(nf) < 0.03
        f7[bg] = np.maximum(f7[bg], rng.uniform(0.02, 0.08, bg.sum()))
        f7 = np.clip(f7, 0.0, 0.92)

    return bx, bw, [b1, b2, b3, b4, b5], fx, [f6, f7]


def _draw_feature_track(ax, rng, is_close, col_block, col_chev):
    """绘制底部结构区段条带（黑色方块 + 蓝色方向折角符号）。"""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    if is_close:
        spans = [
            (0.04, 0.15, "R"), (0.16, 0.21, "L"), (0.25, 0.34, "R"),
            (0.36, 0.53, "R"), (0.55, 0.63, "L"), (0.64, 0.72, "R"),
            (0.75, 0.83, "R"), (0.84, 0.94, "L"), (0.95, 0.99, "R"),
        ]
        dense_ranges = [(0.04, 0.14), (0.17, 0.21), (0.26, 0.34), (0.37, 0.52), (0.56, 0.62), (0.65, 0.71), (0.76, 0.83), (0.85, 0.93)]
        chev_pos = [0.06, 0.10, 0.28, 0.40, 0.48, 0.59, 0.68, 0.79, 0.89]
    else:
        spans = [
            (0.01, 0.03, "L"), (0.14, 0.23, "R"), (0.25, 0.34, "R"),
            (0.36, 0.48, "R"), (0.50, 0.58, "R"), (0.60, 0.74, "R"),
            (0.76, 0.84, "R"), (0.86, 0.91, "L"),
        ]
        dense_ranges = [(0.15, 0.22), (0.27, 0.33), (0.37, 0.45), (0.52, 0.57), (0.63, 0.73), (0.77, 0.83)]
        chev_pos = [0.22, 0.31, 0.41, 0.49, 0.55, 0.61, 0.68, 0.75]

    for s0, s1, _ in spans:
        ax.plot([s0, s1], [0.5, 0.5], color=col_block, lw=0.75, zorder=1)
        # 端线
        ax.add_patch(Rectangle((s0, 0.20), 0.004, 0.60, facecolor=col_block, edgecolor="none", zorder=2))

    # 填充密集块
    for d0, d1 in dense_ranges:
        cur = d0
        while cur < d1 - 0.004:
            w = float(rng.uniform(0.003, 0.013))
            if cur + w > d1:
                w = d1 - cur
            ax.add_patch(Rectangle((cur, 0.16), w, 0.68, facecolor=col_block, edgecolor="none", zorder=2))
            cur += w + float(rng.uniform(0.002, 0.008))

    # 远簇右侧稀疏短竖条
    if not is_close:
        for px in (0.012, 0.022, 0.848, 0.865, 0.882, 0.900, 0.935):
            ax.add_patch(Rectangle((px, 0.20), 0.004, 0.60, facecolor=col_block, edgecolor="none", zorder=2))

    # 蓝色小方向箭头
    for i, cx in enumerate(chev_pos):
        dx = 0.008 if i % 2 == 0 else -0.008
        ax.plot(
            [cx - dx, cx, cx - dx],
            [0.34, 0.50, 0.66],
            color=col_chev,
            lw=1.0,
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=3,
        )


def _draw_top_bracket(fig, x_right, y_bot, y_top, lw=0.85, color="#111111"):
    """在总览面板左侧标签旁绘制细竖括号。"""
    tick_w = 0.004
    ax_ov = fig.axes[0]
    ax_ov.plot(
        [x_right - tick_w, x_right, x_right, x_right - tick_w],
        [y_bot, y_bot, y_top, y_top],
        color=color,
        lw=lw,
        clip_on=False,
        transform=fig.transFigure,
    )


def _draw_bottom_bracket(fig, x0, x1, y_bar, tick_h=0.012, lw=1.55, color="#111111"):
    """绘制底部区段范围方括号（含居中向下的短指示针）。"""
    ax_ov = fig.axes[0]
    ax_ov.plot(
        [x0, x0, x1, x1],
        [y_bar + tick_h, y_bar, y_bar, y_bar + tick_h],
        color=color,
        lw=lw,
        clip_on=False,
        transform=fig.transFigure,
        solid_capstyle="projecting",
        solid_joinstyle="miter",
    )
    xm = 0.5 * (x0 + x1)
    ax_ov.plot(
        [xm, xm],
        [y_bar, y_bar - tick_h * 0.72],
        color=color,
        lw=lw * 0.9,
        clip_on=False,
        transform=fig.transFigure,
    )


def build_figure(out_png: Path):
    rng = np.random.default_rng(4208947)
    colors = _resolve_colors()

    # 参考图 1149x897 (AR=1.2809)
    fig = plt.figure(figsize=(11.49, 8.97), facecolor="#FFFFFF")

    # 隐形锚点背景轴，确保 bbox_inches="tight" 严丝合缝维持 1149:897 纵横比
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False, zorder=0)
    bg_ax.set_xlim(0.0, 1.0)
    bg_ax.set_ylim(0.0, 1.0)
    bg_ax.set_xticks([])
    bg_ax.set_yticks([])
    bg_ax.add_patch(Rectangle((0.002, 0.002), 0.996, 0.996, fill=False, edgecolor="#FFFFFF", lw=0.6))

    # --- 布局参数（归一化 figure 坐标，y 自底向上）---
    # 左上角面板标识 f
    fig.text(0.048, 0.942, "f", fontsize=19.5, fontweight="bold", color=colors["text"], va="top", ha="left")

    # 总览区水平范围
    ov_x0, ov_x1 = 0.140, 0.863
    ov_w = ov_x1 - ov_x0

    # 总览主标题
    fig.text(ov_x0 + 0.008, 0.903, "主通道 7（145 单位）", fontsize=13.5, color=colors["text"], va="bottom", ha="left")

    # 顶部灰蓝概览条（参考图 y_img=0.1148..0.1282 -> fig y=0.8718..0.8852）
    bar_y0, bar_h = 0.872, 0.0135
    bg_ax.add_patch(
        Rectangle((ov_x0, bar_y0), ov_w, bar_h, facecolor=colors["bar"], edgecolor=colors["bar_edge"], lw=0.85, zorder=2)
    )

    # 高亮区间（在总览条中的归一化范围）
    # 参考图青绿框约 x=0.522..0.556，金框约 x=0.573..0.607
    t_x0, t_x1 = 0.522, 0.556
    g_x0, g_x1 = 0.573, 0.607
    bg_ax.add_patch(Rectangle((t_x0 + 0.004, bar_y0 + 0.0015), (t_x1 - t_x0) - 0.008, bar_h - 0.003,
                              facecolor=colors["teal"], edgecolor="none", zorder=3))
    bg_ax.add_patch(Rectangle((g_x0 + 0.004, bar_y0 + 0.0015), (g_x1 - g_x0) - 0.008, bar_h - 0.003,
                              facecolor=colors["gold"], edgecolor="none", zorder=3))

    # 总览 7 条轨道（y 从顶到底与参考图 baselines 对应）
    ov_baselines = [0.8294, 0.7860, 0.7436, 0.7012, 0.6583, 0.6159, 0.5725]
    ov_track_h = 0.036
    ov_labels = ["核心簇", "子带 1", "子带 2", "子带 4", "子带 6", "主控信号", "输出\n响应"]
    ov_ranges = ["[0–300]", "[0–150]", "[0–150]", "[0–150]", "[0–150]", "[0–1.00]", "[0–100]"]

    ox, ov_data = _build_overview_signals(rng, n=520)
    dx_ov = 1.0 / (len(ox) - 1)

    for i in range(7):
        y0 = ov_baselines[i]
        ax = fig.add_axes([ov_x0, y0, ov_w, ov_track_h], frameon=False, zorder=3)
        col = colors["primary"] if i < 5 else colors["accent"]
        ax.bar(ox, ov_data[i], width=dx_ov * 1.15, align="center", color=col, edgecolor=col, linewidth=0.15)
        ax.plot([0.0, 1.0], [0.0, 0.0], color=col, lw=0.8)
        ax.set_xlim(0.0, 1.0)
        ax.set_ylim(0.0, 1.0)
        ax.set_xticks([])
        ax.set_yticks([])

        # 左侧中文标签 + 细竖括号
        mid_y = y0 + ov_track_h * 0.5
        if "\n" in ov_labels[i]:
            fig.text(ov_x0 - 0.015, mid_y + 0.002, ov_labels[i], fontsize=11.5, color=colors["text"],
                     ha="right", va="center", linespacing=1.08)
        else:
            fig.text(ov_x0 - 0.015, mid_y, ov_labels[i], fontsize=11.5, color=colors["text"],
                     ha="right", va="center")
        _draw_top_bracket(fig, ov_x0 - 0.008, y0 + 0.001, y0 + ov_track_h - 0.002, lw=0.8, color=colors["text"])

        # 右侧量程标注
        fig.text(ov_x1 + 0.009, y0 + ov_track_h * 0.66, ov_ranges[i], fontsize=12.0, color=colors["text"],
                 ha="left", va="center")

    # 顶部青绿与金色高亮矩形框（包住概览条和 7 条轨道）
    hl_y0 = 0.556
    hl_y1 = 0.892
    bg_ax.add_patch(
        Rectangle((t_x0, hl_y0), t_x1 - t_x0, hl_y1 - hl_y0,
                  fill=False, edgecolor=colors["teal"], lw=1.65, zorder=5)
    )
    bg_ax.add_patch(
        Rectangle((g_x0, hl_y0), g_x1 - g_x0, hl_y1 - hl_y0,
                  fill=False, edgecolor=colors["gold"], lw=1.65, zorder=5)
    )

    # --- 底部左右局部放大面板 ---
    zl_x0, zl_x1 = 0.113, 0.526
    zr_x0, zr_x1 = 0.548, 0.957
    z_y0, z_y1 = 0.116, 0.461

    bg_ax.add_patch(Rectangle((zl_x0, z_y0), zl_x1 - zl_x0, z_y1 - z_y0,
                              fill=False, edgecolor=colors["teal"], lw=1.8, zorder=5))
    bg_ax.add_patch(Rectangle((zr_x0, z_y0), zr_x1 - zr_x0, z_y1 - z_y0,
                              fill=False, edgecolor=colors["gold"], lw=1.8, zorder=5))

    # 虚线连接（总览框底角 -> 放大框顶角）
    for (xa, ya), (xb, yb), col in [
        ((t_x0, hl_y0), (zl_x0, z_y1), colors["teal"]),
        ((t_x1, hl_y0), (zl_x1, z_y1), colors["teal"]),
        ((g_x0, hl_y0), (zr_x0, z_y1), colors["gold"]),
        ((g_x1, hl_y0), (zr_x1, z_y1), colors["gold"]),
    ]:
        bg_ax.plot([xa, xb], [ya, yb], linestyle=(0, (3.2, 2.2)), color=col, lw=1.2, zorder=4)

    # 放大面板顶部区段标题
    fig.text(zl_x1 - 0.008, z_y1 + 0.010, "区段 7：78–83 单位", fontsize=12.5,
             color=colors["text"], ha="right", va="bottom")
    fig.text(zr_x0 + 0.008, z_y1 + 0.010, "区段 7：88.4–93.4 单位", fontsize=12.5,
             color=colors["text"], ha="left", va="bottom")

    # 放大面板 7 条轨道（y 与参考图 baselines 对应）
    z_baselines = [0.421, 0.380, 0.339, 0.299, 0.260, 0.219, 0.179]
    z_track_h = 0.036
    z_ranges = ["[0–200]", "[0–80]", "[0–80]", "[0–80]", "[0–80]", "[0–1.00]", "[0–50]"]

    # 左放大框左侧标签
    for i in range(7):
        mid_y = z_baselines[i] + z_track_h * 0.42
        if i == 6:
            fig.text(zl_x0 - 0.010, z_baselines[i] + 0.005, "输出\n响应", fontsize=11.5,
                     color=colors["text"], ha="right", va="center", linespacing=1.08)
        else:
            fig.text(zl_x0 - 0.010, mid_y, ov_labels[i], fontsize=11.5,
                     color=colors["text"], ha="right", va="center")

    bx_l, bw_l, b_close, fx_l, f_close = _build_zoom_signals(rng, is_close=True)
    bx_r, bw_r, b_far, fx_r, f_far = _build_zoom_signals(rng, is_close=False)

    for side_idx, (zx0, zx1, bx, bw, bdata, fx, fdata, is_close) in enumerate([
        (zl_x0, zl_x1, bx_l, bw_l, b_close, fx_l, f_close, True),
        (zr_x0, zr_x1, bx_r, bw_r, b_far, fx_r, f_far, False),
    ]):
        zw = zx1 - zx0
        pad_x = 0.0025
        for i in range(7):
            y0 = z_baselines[i]
            ax = fig.add_axes([zx0 + pad_x, y0, zw - 2 * pad_x, z_track_h], frameon=False, zorder=3)
            if i < 5:
                col = colors["primary"]
                ax.bar(bx, bdata[i], width=bw * 1.02, align="edge", color=col, edgecolor=col, linewidth=0.2)
                ax.plot([0.0, 1.0], [0.0, 0.0], color=col, lw=0.85)
            else:
                col = colors["accent"]
                dfx = 1.0 / (len(fx) - 1)
                ax.bar(fx, fdata[i - 5], width=dfx * 1.15, align="center", color=col, edgecolor=col, linewidth=0.15)
                ax.plot([0.0, 1.0], [0.0, 0.0], color=col, lw=0.8)
            ax.set_xlim(0.0, 1.0)
            ax.set_ylim(0.0, 1.0)
            ax.set_xticks([])
            ax.set_yticks([])

            # 内嵌左上角量程标签
            ax.text(0.012, 0.89, z_ranges[i], fontsize=11.0, color=colors["text"],
                    ha="left", va="top", transform=ax.transAxes)

        # 底部结构区段轨道
        ft_y0, ft_h = 0.154, 0.022
        ax_ft = fig.add_axes([zx0 + pad_x, ft_y0, zw - 2 * pad_x, ft_h], frameon=False, zorder=3)
        _draw_feature_track(ax_ft, rng, is_close=is_close, col_block=colors["block"], col_chev=colors["chevron"])

        # 4 个脱敏节点标签（拉开充裕间距防止接近）
        if is_close:
            node_labels = [(0.145, "节点 A1"), (0.305, "节点 A2"), (0.470, "节点 A3"), (0.700, "节点 A4")]
        else:
            node_labels = [(0.140, "节点 B1"), (0.295, "节点 B2"), (0.455, "节点 B3"), (0.860, "节点 B4")]
        for nx, nlab in node_labels:
            fig.text(zx0 + pad_x + nx * (zw - 2 * pad_x), 0.136, nlab,
                     fontsize=10.5, style="italic", color=colors["text"], ha="center", va="center")

    # 底部方括号与说明文字
    _draw_bottom_bracket(fig, zl_x0 + 0.025, zl_x1 - 0.012, 0.098, tick_h=0.011, lw=1.55, color=colors["text"])
    fig.text(0.5 * (zl_x0 + 0.025 + zl_x1 - 0.012), 0.066, "核心邻近区段",
             fontsize=12.6, color=colors["text"], ha="center", va="center")

    _draw_bottom_bracket(fig, zr_x0 + 0.028, zr_x1 - 0.008, 0.098, tick_h=0.011, lw=1.55, color=colors["text"])
    fig.text(0.5 * (zr_x0 + 0.028 + zr_x1 - 0.008), 0.066, "核心远离区段",
             fontsize=12.6, color=colors["text"], ha="center", va="center")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.0)
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
