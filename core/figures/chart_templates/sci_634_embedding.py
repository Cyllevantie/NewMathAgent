# -*- coding: utf-8 -*-
"""
d00634: 主群与扰动分组三联UMAP图 (Cell 风格 1:1 复刻)
纯代码脱敏中文复刻脚本，支持 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP 换色钩子。
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """默认严格使用原图精确采样色；换色模式下切换主题色板/色图。"""
    base_clusters = {
        1: "#1973B2",  # 蓝 (c1)
        2: "#EF7800",  # 橙 (c2)
        3: "#269934",  # 绿 (c3)
        4: "#D21914",  # 红 (c4)
        5: "#9B64A7",  # 紫 (c5)
        6: "#945649",  # 棕 (c6)
        7: "#DC79AF",  # 粉 (c7)
        8: "#878382",  # 灰 (c8)
        9: "#C2BE02",  # 橄榄黄 (c9)
    }
    base_ntc = "#868484"
    base_pert = "#D2A005"

    use_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 9:
            cmap = plt.get_cmap(cmap_name) if cmap_name else plt.get_cmap("tab10")
            extra = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.05, 0.95, 9)]
            pal = pal + extra
        clusters = {i: pal[(i - 1) % len(pal)] for i in range(1, 10)}
        ntc_color = "#7D8590"
        pert_color = pal[1] if len(pal) > 1 else pal[0]
        return clusters, ntc_color, pert_color

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        clusters = {i: matplotlib.colors.to_hex(cmap((i - 0.5) / 9.0)) for i in range(1, 10)}
        ntc_color = matplotlib.colors.to_hex(cmap(0.25))
        pert_color = matplotlib.colors.to_hex(cmap(0.75))
        return clusters, ntc_color, pert_color

    return base_clusters, base_ntc, base_pert


def _sample_rotated_gaussian(rng, n, cx, cy, sx, sy, angle_deg, skew_x=0.0, skew_y=0.0,
                             clip_r=2.35):
    """生成带旋转和轻微偏斜的二维椭圆点云，用于复刻紧致 UMAP 簇团流形。"""
    pts = []
    need = n
    while need > 0:
        batch = int(need * 1.35) + 32
        u = rng.normal(0.0, 1.0, batch)
        v = rng.normal(0.0, 1.0, batch)
        r2 = u * u + v * v
        keep = r2 <= clip_r * clip_r
        u, v = u[keep], v[keep]
        # 轻度边界向内收拢使簇核密实、边缘自然羽化
        rad = np.sqrt(u * u + v * v) + 1e-9
        soft = np.where(rad > 1.15, 1.15 + (rad - 1.15) * 0.52, rad)
        u = u * (soft / rad)
        v = v * (soft / rad)
        x = u * sx + skew_x * (v * v - 0.6) * sx
        y = v * sy + skew_y * (u * u - 0.6) * sy
        th = np.deg2rad(angle_deg)
        ct, st = np.cos(th), np.sin(th)
        rx = cx + x * ct - y * st
        ry = cy + x * st + y * ct
        pts.append(np.column_stack([rx, ry]))
        need -= len(u)
    return np.vstack(pts)[:n]


def _generate_umap_manifold(seed=20250634):
    """
    合成 n = 43,671 的主 UMAP 流形点云（c1..c9）及对照组 (4,854) / 扰动组 (38,817) 索引。
    所有坐标均位于归一化主坐标系 [0, 1] x [0, 1] 内（与原图 L 型坐标轴几何严格对应）。
    """
    rng = np.random.default_rng(seed)

    # 各簇样本数（总计精确 43,671）
    counts = {
        1: 11200,  # 主蓝簇
        2: 4550,   # 右侧橙色弧簇
        3: 5500,   # 左侧绿色新月簇
        4: 5550,   # 左上红色簇
        5: 4450,   # 右下紫色簇
        6: 4650,   # 中下棕色簇
        7: 2550,   # 中心粉色过渡簇
        8: 3171,   # 红绿下方灰色簇
        9: 2050,   # 最右橄榄黄细簇
    }
    assert sum(counts.values()) == 43671

    chunks_xy = []
    chunks_cid = []

    # c1 蓝色大主团（右上偏中，宽阔略斜椭圆）
    c1a = _sample_rotated_gaussian(rng, 9200, 0.778, 0.752, 0.084, 0.104, -10.0, clip_r=2.15)
    c1b = _sample_rotated_gaussian(rng, 2000, 0.730, 0.788, 0.052, 0.064, 24.0, clip_r=2.0)
    chunks_xy.append(np.vstack([c1a, c1b]))
    chunks_cid.append(np.full(counts[1], 1, dtype=int))

    # c2 橙色弧形带（沿 c1 右侧并向下弯折）
    c2_main = _sample_rotated_gaussian(rng, 3950, 0.878, 0.562, 0.034, 0.114, -20.0, skew_x=-0.20, clip_r=2.1)
    c2_top = _sample_rotated_gaussian(rng, 600, 0.900, 0.692, 0.024, 0.050, 14.0, clip_r=1.95)
    chunks_xy.append(np.vstack([c2_main, c2_top]))
    chunks_cid.append(np.full(counts[2], 2, dtype=int))

    # c3 绿色左弧新月团
    c3_main = _sample_rotated_gaussian(rng, 4900, 0.440, 0.722, 0.044, 0.108, -14.0, skew_x=0.20, clip_r=2.05)
    c3_low = _sample_rotated_gaussian(rng, 600, 0.456, 0.592, 0.034, 0.038, 16.0, clip_r=1.95)
    chunks_xy.append(np.vstack([c3_main, c3_low]))
    chunks_cid.append(np.full(counts[3], 3, dtype=int))

    # c4 红色左上团（连接 c3 与 c1）
    c4_main = _sample_rotated_gaussian(rng, 4800, 0.562, 0.818, 0.062, 0.068, -12.0, clip_r=2.05)
    c4_bridge = _sample_rotated_gaussian(rng, 750, 0.625, 0.752, 0.038, 0.045, 22.0, clip_r=1.95)
    chunks_xy.append(np.vstack([c4_main, c4_bridge]))
    chunks_cid.append(np.full(counts[4], 4, dtype=int))

    # c5 紫色右下斜团
    c5_main = _sample_rotated_gaussian(rng, counts[5], 0.790, 0.415, 0.048, 0.084, 30.0, clip_r=2.05)
    chunks_xy.append(c5_main)
    chunks_cid.append(np.full(counts[5], 5, dtype=int))

    # c6 棕色中下斜团
    c6_main = _sample_rotated_gaussian(rng, counts[6], 0.695, 0.398, 0.049, 0.086, 28.0, clip_r=2.05)
    chunks_xy.append(c6_main)
    chunks_cid.append(np.full(counts[6], 6, dtype=int))

    # c7 粉色中心枢纽团
    c7_main = _sample_rotated_gaussian(rng, counts[7], 0.662, 0.580, 0.042, 0.058, 20.0, clip_r=2.0)
    chunks_xy.append(c7_main)
    chunks_cid.append(np.full(counts[7], 7, dtype=int))

    # c8 灰色左中下部团（嵌入 c3/c4 下缘）
    c8_main = _sample_rotated_gaussian(rng, counts[8], 0.542, 0.648, 0.046, 0.064, -26.0, clip_r=2.0)
    chunks_xy.append(c8_main)
    chunks_cid.append(np.full(counts[8], 8, dtype=int))

    # c9 橄榄黄最右细长边簇
    c9_main = _sample_rotated_gaussian(rng, counts[9], 0.942, 0.510, 0.020, 0.092, -22.0, skew_x=-0.10, clip_r=2.05)
    chunks_xy.append(c9_main)
    chunks_cid.append(np.full(counts[9], 9, dtype=int))

    xy = np.vstack(chunks_xy)
    cid = np.concatenate(chunks_cid)

    # 制造底部稀疏拖尾散点（忠实还原原图 c6/c5 下方离群微点）
    n_tail = 140
    tail_idx = rng.choice(np.arange(len(xy)), size=n_tail, replace=False)
    tail_xy = np.column_stack([
        rng.normal(0.678, 0.036, n_tail),
        rng.uniform(0.088, 0.292, n_tail),
    ])
    # 让拖尾向左下轻度偏移
    tail_xy[:, 0] -= (0.292 - tail_xy[:, 1]) * 0.14
    tail_cid = rng.choice([1, 2, 4, 5, 6, 7], size=n_tail, p=[0.32, 0.16, 0.06, 0.22, 0.16, 0.08])
    xy[tail_idx] = tail_xy
    cid[tail_idx] = tail_cid

    # 簇间真实微量混杂（约 3.2% 边界/内部散落它簇点，兼顾高饱和度簇核与原生质感）
    n_mix = int(len(cid) * 0.032)
    mix_idx = rng.choice(len(cid), size=n_mix, replace=False)
    mix_weights = np.array([counts[i] for i in range(1, 10)], dtype=float)
    mix_weights /= mix_weights.sum()
    cid[mix_idx] = rng.choice(np.arange(1, 10), size=n_mix, p=mix_weights)

    # 轻微保留 c1 内部真实混杂的视觉细节（少量橙/紫/蓝散点）
    extra_c1 = np.where((cid == 1) & (xy[:, 1] > 0.56))[0]
    e_sel = rng.choice(extra_c1, size=int(len(extra_c1) * 0.018), replace=False)
    cid[e_sel] = rng.choice([2, 4, 5, 6, 7, 9], size=len(e_sel), p=[0.28, 0.18, 0.20, 0.12, 0.12, 0.10])

    # 打乱绘制顺序避免色层生硬遮挡
    order = rng.permutation(len(xy))
    xy = xy[order]
    cid = cid[order]

    # 对照组 (4,854) 与 扰动组 (38,817) 划分
    # 对照组略微偏重 c1/c5/c6/c2/c7 与少量 c3/c4/c8，视觉分布与原图右上一致
    p_ntc = np.zeros(len(cid))
    cluster_ntc_bias = {1: 1.25, 2: 1.15, 3: 0.72, 4: 0.72, 5: 1.18, 6: 1.10, 7: 1.05, 8: 0.80, 9: 0.90}
    for k, w in cluster_ntc_bias.items():
        p_ntc[cid == k] = w
    p_ntc /= p_ntc.sum()
    ntc_idx = rng.choice(len(cid), size=4854, replace=False, p=p_ntc)
    is_ntc = np.zeros(len(cid), dtype=bool)
    is_ntc[ntc_idx] = True

    return xy, cid, is_ntc


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cluster_colors, ntc_color, pert_color = _resolve_colors()
    xy, cid, is_ntc = _generate_umap_manifold()

    # 原图尺寸 1893 x 1006, AR = 1.8817
    fig_w, fig_h = 11.29, 6.00
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=240, facecolor="#FFFFFF")

    # 1. 左侧主 UMAP 坐标区（对齐原图 L 型黑轴范围）
    ax_main = fig.add_axes([0.064, 0.118, 0.676, 0.724], facecolor="none")
    point_colors = np.array([cluster_colors[int(c)] for c in cid])
    ax_main.scatter(
        xy[:, 0], xy[:, 1],
        c=point_colors, s=6.5, marker="o",
        linewidths=0, edgecolors="none",
        rasterized=True, zorder=2,
    )

    # 7 个虚线椭圆形簇界
    ellipses_spec = [
        # (cx, cy, width, height, angle_deg)
        (0.515, 0.730, 0.295, 0.425, -30.0),  # c3, c4, c8 复合区
        (0.778, 0.752, 0.246, 0.312, 10.0),   # c1
        (0.662, 0.580, 0.118, 0.152, 24.0),   # c7
        (0.695, 0.398, 0.140, 0.258, 30.0),   # c6
        (0.790, 0.415, 0.128, 0.258, 32.0),   # c5
        (0.878, 0.562, 0.090, 0.305, -20.0),  # c2
        (0.946, 0.510, 0.062, 0.278, -22.0),  # c9
    ]
    for ecx, ecy, ew, eh, eang in ellipses_spec:
        el = Ellipse(
            (ecx, ecy), width=ew, height=eh, angle=eang,
            facecolor="none", edgecolor="#141414",
            linewidth=1.30, linestyle=(0, (4.2, 3.0)),
            zorder=4, clip_on=False,
        )
        ax_main.add_patch(el)

    # 簇编号 1-9（粗体深黑数字，与原图位置逐一对应）
    label_pos = {
        1: (0.775, 0.768),
        2: (0.884, 0.505),
        3: (0.402, 0.720),
        4: (0.556, 0.830),
        5: (0.792, 0.408),
        6: (0.688, 0.372),
        7: (0.658, 0.580),
        8: (0.530, 0.620),
        9: (0.955, 0.508),
    }
    for num, (lx, ly) in label_pos.items():
        ax_main.text(
            lx, ly, str(num),
            fontsize=14.0, fontweight="bold", color="#0A0A0A",
            ha="center", va="center", zorder=6,
        )

    # 主面板坐标范围与干净 L 型黑色外轴
    ax_main.set_xlim(0.0, 1.0)
    ax_main.set_ylim(0.0, 1.0)
    ax_main.set_xticks([])
    ax_main.set_yticks([])
    for sp in ("top", "right"):
        ax_main.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_main.spines[sp].set_color("#111111")
        ax_main.spines[sp].set_linewidth(1.45)

    ax_main.set_xlabel("UMAP 1", fontsize=13.0, labelpad=7, color="#111111")
    ax_main.set_ylabel("UMAP 2", fontsize=13.0, labelpad=7, color="#111111")

    # 左上标题（全面脱敏中文，保持原图四行层级）
    ax_main.text(
        0.022, 1.005,
        "高通量扰动谱：\n双通道标记响应单元\n多阶段混合工况域\n(n = 43,671)",
        transform=ax_main.transAxes,
        fontsize=12.6, fontweight="normal", color="#111111",
        ha="left", va="top", linespacing=1.34,
        zorder=7,
    )

    # 左下特征簇注释清单（脱敏中文状态名 + 通用指标代码，行距充足零重叠）
    legend_lines = [
        "c1-高效态 (S01, S02, R02, Q09)",
        "c2-稳末态 (E01, D01, L05, H08)",
        "c5-适应态 (A07, K02, Z36, B04)",
        "c6-初源态 (U07, V03, F06, L07)",
        "c7-过渡态 (X01, L01, A02, Z32)",
        "c9-响应态 (W01, W03, W03b, W15)",
        "c3,4,8-倍增态 (P02, N67, M02, K20)",
    ]
    ax_main.text(
        0.014, 0.068,
        "\n".join(legend_lines),
        transform=ax_main.transAxes,
        fontsize=10.8, color="#111111",
        ha="left", va="bottom", linespacing=1.48,
        zorder=7,
    )

    # 2. 右侧上下双小图（同一流形：对照基线组 / 扰动组，共享底部 UMAP 1 轴线）
    # 裁剪到流形紧凑窗口 [0.35, 0.99] x [0.06, 0.95] 使其填满右列
    rx_min, rx_max = 0.35, 0.99
    ry_min, ry_max = 0.06, 0.95

    ax_ntc = fig.add_axes([0.780, 0.528, 0.184, 0.265], facecolor="none")
    xy_ntc = xy[is_ntc]
    ax_ntc.scatter(
        xy_ntc[:, 0], xy_ntc[:, 1],
        c=ntc_color, s=0.72, marker="o",
        linewidths=0, edgecolors="none",
        rasterized=True, zorder=2,
    )
    ax_ntc.set_xlim(rx_min, rx_max)
    ax_ntc.set_ylim(ry_min, ry_max)
    ax_ntc.axis("off")
    ax_ntc.text(
        0.5, 1.06, "对照组 (n = 4,854)",
        transform=ax_ntc.transAxes,
        fontsize=12.0, color="#111111",
        ha="center", va="bottom",
    )

    ax_pert = fig.add_axes([0.780, 0.155, 0.184, 0.265], facecolor="none")
    xy_pert = xy[~is_ntc]
    ax_pert.scatter(
        xy_pert[:, 0], xy_pert[:, 1],
        c=pert_color, s=0.95, marker="o",
        linewidths=0, edgecolors="none",
        rasterized=True, zorder=2,
    )
    ax_pert.set_xlim(rx_min, rx_max)
    ax_pert.set_ylim(ry_min, ry_max)
    ax_pert.axis("off")
    ax_pert.text(
        0.5, 1.06, "扰动组 (n = 38,817)",
        transform=ax_pert.transAxes,
        fontsize=12.0, color="#111111",
        ha="center", va="bottom",
    )

    # 右侧底部独立 UMAP 1 黑线（与主图底部 y=0.118 精确齐平）
    ax_rbase = fig.add_axes([0.785, 0.118, 0.174, 0.015], facecolor="none")
    ax_rbase.set_xlim(0, 1)
    ax_rbase.set_ylim(0, 1)
    ax_rbase.set_xticks([])
    ax_rbase.set_yticks([])
    for sp in ("top", "right", "left"):
        ax_rbase.spines[sp].set_visible(False)
    ax_rbase.spines["bottom"].set_color("#111111")
    ax_rbase.spines["bottom"].set_linewidth(1.45)
    ax_rbase.set_xlabel("UMAP 1", fontsize=13.0, labelpad=7, color="#111111")

    # 左上角面板标识 A
    fig.text(0.042, 0.928, "A", fontsize=23, fontweight="bold", color="#111111", ha="left", va="top")

    # 隐形锚点保持画布比例精确锁定为 1.882（防止 bbox_inches="tight" 过度裁白）
    fig.text(0.005, 0.005, " ", fontsize=1)
    fig.text(0.995, 0.995, " ", fontsize=1)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
