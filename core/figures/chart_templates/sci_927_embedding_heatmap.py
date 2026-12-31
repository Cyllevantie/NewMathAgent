# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.path import Path as MplPath
from matplotlib.patches import FancyArrowPatch
import numpy as np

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


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    default_clusters = [
        "#A162F7",  # 簇群 0: 紫色主团
        "#78B4FF",  # 簇群 1: 浅蓝亚团
        "#125A84",  # 簇群 2: 深蓝过渡桥
        "#C9500C",  # 簇群 3: 橙褐上弧
        "#F4DE3B",  # 簇群 4: 明黄转折段
        "#11584A",  # 簇群 5: 深青环簇
        "#109B84",  # 簇群 6: 翠绿离散带
        "#CCB742",  # 簇群 7: 橄榄黄离群簇
    ]
    default_cmap = mcolors.LinearSegmentedColormap.from_list(
        "pseudo_seq",
        ["#301872", "#3459D8", "#22A8D8", "#3BD47E", "#B6E532", "#F7B51E", "#E6460F", "#8A0E04"],
        N=256,
    )
    default_highlight = "#F5BF00"
    default_line = "#050505"

    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            pal = [pal[i % len(pal)] for i in range(8)]
        cluster_colors = pal[:8]
        line_color = pal[0]
        highlight_color = pal[min(2, len(pal) - 1)]
        if cmap_name:
            seq_cmap = plt.get_cmap(cmap_name)
        else:
            seq_cmap = mcolors.LinearSegmentedColormap.from_list("pal_seq", pal[:6], N=256)
    elif cmap_name:
        seq_cmap = plt.get_cmap(cmap_name)
        cluster_colors = [mcolors.to_hex(seq_cmap(v)) for v in np.linspace(0.08, 0.92, 8)]
        line_color = mcolors.to_hex(seq_cmap(0.25))
        highlight_color = mcolors.to_hex(seq_cmap(0.88))
    else:
        cluster_colors = default_clusters
        seq_cmap = default_cmap
        line_color = default_line
        highlight_color = default_highlight

    return cluster_colors, seq_cmap, line_color, highlight_color


def _sample_curve(rng, ctrl_pts, n_pts, spread_x=1.4, spread_y=1.4, along_jitter=0.4):
    ctrl = np.asarray(ctrl_pts, dtype=float)
    diffs = np.diff(ctrl, axis=0)
    seglen = np.hypot(diffs[:, 0], diffs[:, 1])
    cum = np.concatenate([[0.0], np.cumsum(seglen)])
    total = cum[-1]
    t_raw = np.linspace(0.0, total, n_pts) + rng.normal(0.0, along_jitter, n_pts)
    t_raw = np.clip(t_raw, 0.0, total)
    xs = np.interp(t_raw, cum, ctrl[:, 0]) + rng.normal(0.0, spread_x, n_pts)
    ys = np.interp(t_raw, cum, ctrl[:, 1]) + rng.normal(0.0, spread_y, n_pts)
    order = np.linspace(0.0, 1.0, n_pts)
    return xs, ys, order


def _build_umap_data(seed=202504):
    rng = np.random.default_rng(seed)

    # 簇群 0: 左上紫色大团 (近似C形分散环)
    x0a, y0a, _ = _sample_curve(
        rng,
        [(6.0, 90.0), (10.0, 74.0), (16.5, 78.0), (22.5, 86.0), (18.5, 92.5), (12.0, 91.0)],
        n_pts=88,
        spread_x=1.65,
        spread_y=1.75,
        along_jitter=0.9,
    )
    # 少量散点向外延展，接近原图稀疏感
    x0b = rng.normal(14.5, 4.2, 22)
    y0b = rng.normal(84.0, 4.8, 22)
    x0 = np.concatenate([x0a, x0b])
    y0 = np.concatenate([y0a, y0b])
    c0 = np.zeros(len(x0), dtype=int)
    p0 = np.linspace(0, 110, len(x0))

    # 簇群 1: 紫色顶部少量浅蓝亚点
    x1 = rng.normal(16.2, 1.8, 13)
    y1 = rng.normal(90.5, 1.3, 13)
    c1 = np.ones(len(x1), dtype=int)
    p1 = np.linspace(25, 65, len(x1))

    # 簇群 2: 深蓝过渡细桥 (左上连到中上)
    x2, y2, _ = _sample_curve(
        rng,
        [(23.0, 84.0), (30.0, 84.5), (36.5, 83.2), (43.0, 85.0), (50.8, 86.5)],
        n_pts=48,
        spread_x=0.85,
        spread_y=1.1,
        along_jitter=0.5,
    )
    c2 = np.full(len(x2), 2, dtype=int)
    p2 = np.linspace(112, 168, len(x2))

    # 簇群 3: 橙褐上弧
    x3, y3, _ = _sample_curve(
        rng,
        [(51.5, 86.8), (60.0, 87.2), (68.0, 85.0), (74.5, 81.5), (76.2, 76.5)],
        n_pts=56,
        spread_x=1.05,
        spread_y=1.45,
        along_jitter=0.6,
    )
    c3 = np.full(len(x3), 3, dtype=int)
    p3 = np.linspace(170, 240, len(x3))

    # 簇群 4: 明黄下行段 (弯曲至右下)
    x4a, y4a, _ = _sample_curve(
        rng,
        [(76.2, 79.5), (78.5, 73.5), (81.0, 66.5), (84.2, 59.5), (89.5, 54.0)],
        n_pts=54,
        spread_x=1.35,
        spread_y=1.55,
        along_jitter=0.6,
    )
    x4b = rng.normal(79.5, 2.2, 12)
    y4b = rng.normal(66.0, 2.4, 12)
    x4 = np.concatenate([x4a, x4b])
    y4 = np.concatenate([y4a, y4b])
    c4 = np.full(len(x4), 4, dtype=int)
    p4 = np.linspace(242, 315, len(x4))

    # 簇群 5: 右下深青环状簇 (含目标高亮样本，完整位于插图上方)
    ang = np.linspace(0.0, 2.0 * np.pi, 58, endpoint=False)
    x5a = 84.0 + 7.2 * np.cos(ang) + rng.normal(0.0, 1.05, 58)
    y5a = 52.8 + 4.3 * np.sin(ang) + rng.normal(0.0, 0.90, 58)
    # 右下角更密集的一簇深青点
    x5b = rng.normal(90.6, 2.0, 24)
    y5b = rng.normal(51.5, 1.9, 24)
    # 内侧少量散点
    x5c = rng.normal(76.5, 2.0, 14)
    y5c = rng.normal(50.0, 1.4, 14)
    x5 = np.concatenate([x5a, x5b, x5c])
    y5 = np.concatenate([y5a, y5b, y5c])
    c5 = np.full(len(x5), 5, dtype=int)
    p5 = np.linspace(316, 385, len(x5))

    # 簇群 6a: 中下部翠绿斜带
    x6a, y6a, _ = _sample_curve(
        rng,
        [(43.5, 42.5), (46.8, 45.2), (50.2, 48.0), (52.0, 49.5)],
        n_pts=40,
        spread_x=0.75,
        spread_y=0.75,
        along_jitter=0.4,
    )
    # 簇群 6b: 右上方极小翠绿斜带
    x6b, y6b, _ = _sample_curve(
        rng,
        [(91.8, 79.0), (94.0, 81.2), (96.0, 82.8)],
        n_pts=16,
        spread_x=0.45,
        spread_y=0.45,
        along_jitter=0.2,
    )
    # 在右下环簇内混入少量翠绿过渡点
    x6c = np.array([78.0, 79.2, 81.5, 86.2])
    y6c = np.array([58.2, 56.5, 59.5, 49.8])
    x6 = np.concatenate([x6a, x6b, x6c])
    y6 = np.concatenate([y6a, y6b, y6c])
    c6 = np.full(len(x6), 6, dtype=int)
    p6 = np.concatenate([
        np.linspace(390, 445, len(x6a)),
        np.linspace(455, 482, len(x6b)),
        np.linspace(330, 360, len(x6c)),
    ])

    # 簇群 7: 左下角独立橄榄黄小簇
    x7, y7, _ = _sample_curve(
        rng,
        [(6.0, 8.2), (7.5, 13.0), (8.8, 17.8), (8.2, 22.0)],
        n_pts=35,
        spread_x=0.95,
        spread_y=1.15,
        along_jitter=0.4,
    )
    c7 = np.full(len(x7), 7, dtype=int)
    p7 = np.linspace(380, 420, len(x7))

    # 少量散落过渡点（增加真实感）
    x_mix = np.array([25.5, 34.0, 38.2, 54.0, 74.2, 77.0, 80.5])
    y_mix = np.array([84.2, 83.0, 84.5, 86.8, 61.5, 56.8, 62.0])
    c_mix = np.array([0, 2, 3, 2, 5, 6, 4], dtype=int)
    p_mix = np.array([115, 138, 152, 175, 305, 325, 290], dtype=float)

    x = np.concatenate([x0, x1, x2, x3, x4, x5, x6, x7, x_mix])
    y = np.concatenate([y0, y1, y2, y3, y4, y5, y6, y7, y_mix])
    cid = np.concatenate([c0, c1, c2, c3, c4, c5, c6, c7, c_mix])
    pseudo = np.concatenate([p0, p1, p2, p3, p4, p5, p6, p7, p_mix])

    # 裁剪至 [3, 97] 内部留白
    x = np.clip(x, 3.5, 96.5)
    y = np.clip(y, 5.0, 95.5)

    # 目标高亮单个样本坐标（明显位于插图框上方，清晰无遮挡）
    target_xy = (87.4, 48.2)
    return x, y, cid, pseudo, target_xy


def _build_signals(seed=202505):
    rng = np.random.default_rng(seed)

    # 左侧两幅图: 相对位置 [-2, 2]
    xa = np.linspace(-2.0, 2.0, 1200)

    # Top-left: 锚点 A 抑制信号 (经典 V/U 型谷底)
    env_a_top = 0.065 + 0.565 * (1.0 - np.exp(-(xa / 0.92) ** 2))
    env_a_top += 0.03 * np.exp(-((np.abs(xa) - 1.55) / 0.28) ** 2)
    amp_a_top = 0.025 + 0.135 * (1.0 - np.exp(-(xa / 0.85) ** 2))
    sig_a_top = env_a_top + rng.normal(0.0, amp_a_top)
    # 添加典型尖锐读数毛刺
    spike_mask = rng.random(len(xa)) < 0.08
    sig_a_top[spike_mask] += rng.normal(0.0, amp_a_top[spike_mask] * 0.9)
    sig_a_top = np.clip(sig_a_top * 100.0, 1.5, 94.0)

    # Bottom-left: 锚点 A 状态开放度 (尖锐主峰 + 右侧肩峰)
    env_a_bot = (
        0.048
        + 0.312 * np.exp(-((xa + 0.04) / 0.125) ** 2)
        + 0.100 * np.exp(-((xa - 0.34) / 0.32) ** 2)
        + 0.052 * np.exp(-((xa + 0.15) / 0.52) ** 2)
        + 0.025 * np.exp(-(xa / 1.15) ** 2)
    )
    amp_a_bot = 0.015 + 0.022 * np.exp(-(xa / 0.45) ** 2)
    sig_a_bot = env_a_bot + rng.normal(0.0, amp_a_bot)
    sig_a_bot = np.clip(sig_a_bot * 100.0, 1.5, 42.5)

    # 右侧两幅图: 相对位置 [-1, 1]
    xb = np.linspace(-1.0, 1.0, 1000)

    # Top-right: 锚点 B 抑制信号 (中心深谷 + 两侧周期阻尼振荡)
    osc = np.cos(2.0 * np.pi * np.abs(xb) / 0.35 - 0.45) * np.exp(-np.abs(xb) / 0.65)
    env_b_top = (
        0.64
        - 0.47 * np.exp(-(xb / 0.18) ** 2)
        + 0.115 * osc * (1.0 - np.exp(-(xb / 0.22) ** 2))
        - 0.09 * np.exp(-((np.abs(xb) - 0.25) / 0.075) ** 2)
        - 0.06 * np.exp(-((np.abs(xb) - 0.60) / 0.08) ** 2)
    )
    amp_b_top = 0.068 + 0.032 * np.exp(-(xb / 0.14) ** 2)
    sig_b_top = env_b_top + rng.normal(0.0, amp_b_top)
    spike_b = rng.random(len(xb)) < 0.06
    sig_b_top[spike_b] += rng.normal(0.0, 0.08)
    sig_b_top = np.clip(sig_b_top * 100.0, 0.0, 90.0)

    # Bottom-right: 锚点 B 状态开放度 (双尖峰夹中心裂谷 + 对称微弱次峰)
    env_b_bot = (
        0.048
        + 0.275 * np.exp(-((xb + 0.043) / 0.028) ** 2)
        + 0.255 * np.exp(-((xb - 0.045) / 0.030) ** 2)
        + 0.045 * np.exp(-((xb + 0.21) / 0.032) ** 2)
        + 0.048 * np.exp(-((xb - 0.22) / 0.032) ** 2)
        + 0.024 * np.exp(-((xb + 0.42) / 0.038) ** 2)
        + 0.024 * np.exp(-((xb - 0.43) / 0.038) ** 2)
        + 0.015 * np.exp(-((xb + 0.63) / 0.045) ** 2)
        + 0.012 * np.exp(-((xb - 0.62) / 0.045) ** 2)
        + 0.035 * np.exp(-(xb / 0.11) ** 2)
    )
    # 加强中心裂谷
    cleft = 1.0 - 0.62 * np.exp(-(xb / 0.017) ** 2)
    env_b_bot = 0.048 + (env_b_bot - 0.048) * cleft
    amp_b_bot = 0.010 + 0.014 * np.exp(-(xb / 0.18) ** 2)
    sig_b_bot = env_b_bot + rng.normal(0.0, amp_b_bot)
    sig_b_bot = np.clip(sig_b_bot * 100.0, 1.5, 42.0)

    return xa, sig_a_top, sig_a_bot, xb, sig_b_top, sig_b_bot


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cluster_colors, seq_cmap, line_color, highlight_color = _resolve_colors()
    x, y, cid, pseudo, target_xy = _build_umap_data()
    xa, sig_a_top, sig_a_bot, xb, sig_b_top, sig_b_bot = _build_signals()

    # 锁定精确纵横比 1307x610 (AR = 2.1426)
    fig = plt.figure(figsize=(13.07, 6.10), facecolor="#FFFFFF")

    # 隐形对角锚点，确保 bbox_inches='tight' 后输出纵横比几乎无偏移
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    # ===== 面板 d: 三模态联合投影 UMAP =====
    ax_d = fig.add_axes([0.072, 0.125, 0.316, 0.720])
    point_colors = [cluster_colors[i] for i in cid]
    ax_d.scatter(x, y, c=point_colors, s=11.0, edgecolors="none", alpha=0.95, zorder=2, rasterized=False)

    # 高亮目标单个样本 (黄圈 + 黑心)
    ax_d.scatter(
        [target_xy[0]],
        [target_xy[1]],
        s=58,
        facecolor=highlight_color,
        edgecolor=highlight_color,
        linewidths=0.6,
        zorder=4,
    )
    ax_d.scatter(
        [target_xy[0]],
        [target_xy[1]],
        s=10,
        facecolor="#050505",
        edgecolor="none",
        zorder=5,
    )

    ax_d.set_xlim(0, 100)
    ax_d.set_ylim(0, 100)
    ax_d.set_xticks([])
    ax_d.set_yticks([])
    for sp in ax_d.spines.values():
        sp.set_visible(True)
        sp.set_color("#111111")
        sp.set_linewidth(1.0)
    ax_d.set_xlabel("UMAP1", fontsize=14.0, color="#111111", labelpad=8)
    ax_d.set_ylabel("UMAP2", fontsize=14.0, color="#111111", labelpad=8)

    # 面板 d 标签与标题
    fig.text(0.043, 0.892, "d", fontsize=18.5, fontweight="bold", color="#000000", ha="left", va="center")
    fig.text(0.072, 0.888, "三模态联合投影", fontsize=13.5, color="#111111", ha="left", va="center")

    # 面板 d 内嵌伪序轨迹小图 (右下角，与目标样本留足间距，且右端数字不越界)
    in_left = 0.072 + 0.316 * 0.548
    in_w = 0.316 * 0.388
    in_bot = 0.125 + 0.720 * 0.205
    in_h = 0.720 * 0.205
    ax_in = fig.add_axes([in_left, in_bot, in_w, in_h])

    # 过滤掉左下角离群点以复刻原图插图视角
    mask_in = y > 35.0
    p_norm = np.clip((pseudo[mask_in] - 1.0) / 481.0, 0.0, 1.0)
    ax_in.scatter(
        x[mask_in],
        y[mask_in],
        c=p_norm,
        cmap=seq_cmap,
        vmin=0.0,
        vmax=1.0,
        s=5.8,
        edgecolors="none",
        alpha=0.95,
    )
    ax_in.set_xlim(1.0, 99.5)
    ax_in.set_ylim(36.0, 98.0)
    ax_in.set_xticks([])
    ax_in.set_yticks([])
    ax_in.set_facecolor("#FFFFFF")
    for sp in ax_in.spines.values():
        sp.set_visible(True)
        sp.set_color("#111111")
        sp.set_linewidth(0.85)

    # 伪序色条紧贴插图下方
    cb_h = 0.017
    cb_bot = in_bot - 0.023
    ax_cb = fig.add_axes([in_left, cb_bot, in_w, cb_h])
    grad = np.linspace(0.0, 1.0, 256).reshape(1, -1)
    ax_cb.imshow(grad, aspect="auto", cmap=seq_cmap, extent=[1, 482, 0, 1])
    ax_cb.set_yticks([])
    ax_cb.set_xticks([1, 241, 482])
    ax_cb.set_xticklabels(["1", "241", "482"], fontsize=10.5, color="#111111")
    ax_cb.tick_params(axis="x", length=0, pad=2.5)
    for sp in ax_cb.spines.values():
        sp.set_visible(True)
        sp.set_color("#111111")
        sp.set_linewidth(0.75)

    # 色条下方方向箭头与中文说明
    arr_y = cb_bot - 0.042
    fig.patches.append(
        FancyArrowPatch(
            (in_left + 0.008, arr_y),
            (in_left + in_w - 0.008, arr_y),
            transform=fig.transFigure,
            arrowstyle="-|>,head_length=5.5,head_width=3.2",
            linewidth=1.15,
            color="#111111",
            zorder=6,
        )
    )
    fig.text(
        in_left + in_w * 0.5,
        arr_y - 0.035,
        "按演化序排列\n的样本",
        fontsize=10.5,
        color="#111111",
        ha="center",
        va="center",
        linespacing=1.15,
    )

    # ===== 面板 e: 四联平均信号剖面 =====
    fig.text(0.422, 0.892, "e", fontsize=18.5, fontweight="bold", color="#000000", ha="left", va="center")
    fig.text(0.490, 0.892, "单个样本的多维信号读数", fontsize=13.5, color="#111111", ha="left", va="center")

    # 跨面板虚线弯曲箭头: 从说明文字左侧指向 UMAP 目标高亮样本
    target_disp = ax_d.transData.transform(target_xy)
    target_fig = fig.transFigure.inverted().transform(target_disp)
    end_x = target_fig[0] + 0.007
    end_y = target_fig[1] - 0.004
    start_x = 0.483
    start_y = 0.892

    verts = [
        (start_x, start_y),
        (0.415, 0.875),
        (0.436, 0.440),
        (end_x, end_y),
    ]
    codes = [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4]
    curve_path = MplPath(verts, codes)
    dashed_arrow = FancyArrowPatch(
        path=curve_path,
        transform=fig.transFigure,
        arrowstyle="->,head_length=5.5,head_width=3.2",
        linestyle=(0, (3.2, 2.2)),
        linewidth=1.2,
        color="#111111",
        zorder=10,
    )
    fig.patches.append(dashed_arrow)

    # 四联子图坐标
    axes_specs = [
        # (rect, xdata, ydata, title, ylabel, xticks, ylim, yticks, ylabels, lw)
        (
            [0.482, 0.550, 0.190, 0.225],
            xa,
            sig_a_top,
            "典型锚点 A 平均信号",
            "抑制信号强度",
            [-2, -1, 0, 1, 2],
            (0, 106),
            [0, 50, 100],
            ["0%", "50%", "100%"],
            0.48,
        ),
        (
            [0.764, 0.550, 0.190, 0.225],
            xb,
            sig_b_top,
            "典型锚点 B 平均信号",
            "抑制信号强度",
            [-1, 0, 1],
            (0, 106),
            [0, 50, 100],
            ["0%", "50%", "100%"],
            0.46,
        ),
        (
            [0.482, 0.168, 0.190, 0.225],
            xa,
            sig_a_bot,
            "",
            "状态开放度",
            [-2, -1, 0, 1, 2],
            (0, 54),
            [0, 25, 50],
            ["0%", "25%", "50%"],
            0.48,
        ),
        (
            [0.764, 0.168, 0.190, 0.225],
            xb,
            sig_b_bot,
            "",
            "状态开放度",
            [-1, 0, 1],
            (0, 54),
            [0, 25, 50],
            ["0%", "25%", "50%"],
            0.46,
        ),
    ]

    for rect, xd, yd, title, ylabel, xticks, ylim, yticks, ylabels, lw in axes_specs:
        ax = fig.add_axes(rect)
        ax.plot(xd, yd, color=line_color, linewidth=lw, solid_capstyle="butt", zorder=3)
        ax.set_xlim(xticks[0] - 0.1 * (xticks[-1] - xticks[0]) / 2.0, xticks[-1] + 0.1 * (xticks[-1] - xticks[0]) / 2.0)
        ax.set_ylim(ylim)
        ax.set_xticks(xticks)
        ax.set_yticks(yticks)
        ax.set_yticklabels(ylabels, fontsize=11.5, color="#111111")
        ax.tick_params(axis="x", labelsize=11.5, colors="#111111", width=1.1, length=3.8, pad=3.5)
        ax.tick_params(axis="y", width=1.1, length=3.8, pad=3.5)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#111111")
        ax.spines["left"].set_linewidth(1.15)
        ax.spines["bottom"].set_color("#111111")
        ax.spines["bottom"].set_linewidth(1.15)
        ax.set_xlabel("相对位置 (k)", fontsize=12.2, color="#111111", labelpad=5)
        ax.set_ylabel(ylabel, fontsize=12.2, color="#111111", labelpad=5)
        if title:
            ax.set_title(title, fontsize=13.2, color="#111111", pad=12, fontweight="normal")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
