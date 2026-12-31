# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from scipy.ndimage import gaussian_filter1d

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


def _resolve_colors(default_colors):
    n = len(default_colors)
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if env_pal or env_custom:
        pal = get_palette("auto")
        if isinstance(pal, (list, tuple)) and len(pal) > 0:
            return [pal[i % len(pal)] for i in range(n)]
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, n)]
    return list(default_colors)


def _asym_gauss(t, center, w_left, w_right):
    w = np.where(t < center, w_left, w_right)
    return np.exp(-0.5 * ((t - center) / w) ** 2)


def _smooth_noise(rng, n_pts, sigma, amp):
    z = rng.normal(0.0, 1.0, size=n_pts)
    s = gaussian_filter1d(z, sigma=sigma)
    std = np.std(s) + 1e-9
    return (s / std) * amp


def _gen_cluster_waveforms(rng, t, cid, count):
    waves = np.empty((count, len(t)), dtype=float)
    n_pts = len(t)
    for i in range(count):
        t0 = 1.50 + rng.normal(0.0, 0.012)
        if cid == 1:
            # 宽对称双相脉冲，前后正肩明显，尾部微正
            pre = rng.uniform(0.24, 0.44) * _asym_gauss(t, rng.uniform(0.88, 1.08), 0.34, 0.22)
            trough = -rng.uniform(0.98, 1.15) * _asym_gauss(t, t0, rng.uniform(0.14, 0.18), rng.uniform(0.17, 0.22))
            post = rng.uniform(0.22, 0.38) * _asym_gauss(t, rng.uniform(2.15, 2.55), 0.28, 0.58)
            tail = rng.uniform(0.02, 0.14) * (1.0 / (1.0 + np.exp(-(t - 2.75) / 0.35)))
            jitter = _smooth_noise(rng, n_pts, 4.5, rng.uniform(0.022, 0.042))
            if rng.random() < 0.12:
                pre += rng.uniform(0.12, 0.26) * _asym_gauss(t, rng.uniform(0.86, 1.02), 0.12, 0.09)
            w = pre + trough + post + tail + jitter
        elif cid == 2:
            # 前肩较高且偏左、谷底偏宽、后峰饱满随后缓降至零下
            pre = rng.uniform(0.34, 0.56) * _asym_gauss(t, rng.uniform(0.76, 0.95), 0.36, 0.17)
            trough = -rng.uniform(1.00, 1.18) * _asym_gauss(t, t0 - 0.01, rng.uniform(0.20, 0.26), rng.uniform(0.22, 0.28))
            post = rng.uniform(0.40, 0.56) * _asym_gauss(t, rng.uniform(2.15, 2.45), 0.26, 0.42)
            tail = -rng.uniform(0.10, 0.24) * (1.0 / (1.0 + np.exp(-(t - 2.88) / 0.30)))
            jitter = _smooth_noise(rng, n_pts, 4.0, rng.uniform(0.026, 0.055))
            if rng.random() < 0.22:
                trough -= rng.uniform(0.12, 0.26) * _asym_gauss(t, rng.uniform(1.16, 1.32), 0.10, 0.10)
            w = pre + trough + post + tail + jitter
        elif cid == 3:
            # 紧凑平滑窄谷，前后峰干净利落
            pre = rng.uniform(0.16, 0.26) * _asym_gauss(t, rng.uniform(0.88, 1.06), 0.35, 0.20)
            trough = -rng.uniform(1.02, 1.12) * _asym_gauss(t, t0, rng.uniform(0.11, 0.135), rng.uniform(0.125, 0.155))
            post = rng.uniform(0.30, 0.40) * _asym_gauss(t, rng.uniform(2.12, 2.38), 0.24, 0.48)
            tail = rng.uniform(-0.04, 0.05) * (1.0 / (1.0 + np.exp(-(t - 2.85) / 0.35)))
            jitter = _smooth_noise(rng, n_pts, 4.5, rng.uniform(0.015, 0.028))
            w = pre + trough + post + tail + jitter
        elif cid == 4:
            # 基线平坦，谷前出现尖锐瞬态波动，恢复段偶发起伏
            pre = rng.uniform(0.04, 0.14) * _asym_gauss(t, rng.uniform(0.75, 1.05), 0.38, 0.18)
            spike_amp = rng.uniform(0.05, 0.32)
            if rng.random() < 0.35:
                spike_amp = rng.uniform(0.32, 0.65)
            if rng.random() < 0.12:
                spike_amp = -rng.uniform(0.18, 0.42)
            pre_spike = spike_amp * _asym_gauss(t, rng.uniform(1.08, 1.24), 0.06, 0.06)
            trough = -rng.uniform(1.00, 1.15) * _asym_gauss(t, t0, rng.uniform(0.105, 0.135), rng.uniform(0.135, 0.175))
            post = rng.uniform(0.20, 0.36) * _asym_gauss(t, rng.uniform(2.00, 2.28), 0.22, 0.46)
            post_bump = (rng.uniform(0.08, 0.28) if rng.random() < 0.16 else 0.0) * _asym_gauss(
                t, rng.uniform(1.98, 2.22), 0.09, 0.11
            )
            tail = rng.uniform(-0.06, 0.03) * (1.0 / (1.0 + np.exp(-(t - 2.80) / 0.32)))
            jitter = _smooth_noise(rng, n_pts, 3.2, rng.uniform(0.020, 0.044))
            w = pre + pre_spike + trough + post + post_bump + tail + jitter
        elif cid == 5:
            # 高度一致的经典双相脉冲，曲线收敛紧密
            pre = rng.uniform(0.22, 0.32) * _asym_gauss(t, rng.uniform(0.86, 1.02), 0.34, 0.20)
            trough = -rng.uniform(1.00, 1.10) * _asym_gauss(t, t0, rng.uniform(0.125, 0.15), rng.uniform(0.145, 0.175))
            post = rng.uniform(0.32, 0.43) * _asym_gauss(t, rng.uniform(2.12, 2.38), 0.24, 0.48)
            tail = rng.uniform(0.01, 0.09) * (1.0 / (1.0 + np.exp(-(t - 2.85) / 0.35)))
            jitter = _smooth_noise(rng, n_pts, 5.0, rng.uniform(0.013, 0.024))
            w = pre + trough + post + tail + jitter
        elif cid == 6:
            # 缓升前斜坡叠加尖峰抖动，谷底陡降缓回，尾部平稳微正
            pre = rng.uniform(0.26, 0.46) * _asym_gauss(t, rng.uniform(0.95, 1.18), 0.42, 0.14)
            if rng.random() < 0.28:
                pre += rng.uniform(0.18, 0.45) * _asym_gauss(t, rng.uniform(1.02, 1.24), 0.08, 0.07)
            trough = -rng.uniform(0.98, 1.15) * _asym_gauss(t, t0, rng.uniform(0.10, 0.125), rng.uniform(0.165, 0.225))
            post = rng.uniform(0.14, 0.28) * _asym_gauss(t, rng.uniform(2.32, 2.75), 0.34, 0.56)
            tail = rng.uniform(0.04, 0.16) * (1.0 / (1.0 + np.exp(-(t - 2.70) / 0.35)))
            jitter = _smooth_noise(rng, n_pts, 3.0, rng.uniform(0.024, 0.048))
            w = pre + trough + post + tail + jitter
        else:
            # cid == 7: 超窄锐利负谷，后峰平坦，少数样本伴随中段小波纹
            pre = rng.uniform(0.16, 0.27) * _asym_gauss(t, rng.uniform(0.92, 1.12), 0.38, 0.18)
            trough = -rng.uniform(1.00, 1.12) * _asym_gauss(t, t0, rng.uniform(0.085, 0.108), rng.uniform(0.108, 0.138))
            post = rng.uniform(0.16, 0.28) * _asym_gauss(t, rng.uniform(2.05, 2.42), 0.26, 0.55)
            if rng.random() < 0.14:
                post += rng.uniform(-0.18, 0.22) * _asym_gauss(t, rng.uniform(1.92, 2.28), 0.09, 0.11)
            tail = rng.uniform(-0.08, 0.02) * (1.0 / (1.0 + np.exp(-(t - 2.85) / 0.30)))
            jitter = _smooth_noise(rng, n_pts, 3.8, rng.uniform(0.016, 0.032))
            w = pre + trough + post + tail + jitter

        # 轻微起点对齐并将负峰值精确归一化到 -1.0
        w = w - np.mean(w[:5]) * 0.88 + rng.normal(0.0, 0.022)
        min_idx = int(np.argmin(w[55:95])) + 55
        shift = 75 - min_idx
        w = np.roll(w, shift)
        if shift > 0:
            w[:shift] = w[shift]
        elif shift < 0:
            w[shift:] = w[shift - 1]
        scale = abs(float(np.min(w)))
        if scale > 1e-6:
            w = w / scale
        w = np.clip(w, -1.0, 1.0)
        waves[i] = w
    return waves


def _sample_blob(rng, center, cov, n, clip_box=None):
    pts = rng.multivariate_normal(center, cov, size=n)
    if clip_box is not None:
        pts[:, 0] = np.clip(pts[:, 0], clip_box[0], clip_box[1])
        pts[:, 1] = np.clip(pts[:, 1], clip_box[2], clip_box[3])
    return pts


def _gen_umap_points(rng, counts):
    # 按原图 1:1 构图布局生成 7 个聚类流形坐标（归一化至 [0, 1] x [0, 1]）
    pts_by_cluster = {}

    # 簇 1（红橙）：左上至中左斜带
    c1a = _sample_blob(rng, (0.31, 0.72), [[0.0068, 0.0038], [0.0038, 0.0062]], counts[1] - 18)
    c1b = _sample_blob(rng, (0.24, 0.56), [[0.0028, 0.0012], [0.0012, 0.0028]], 18)
    pts_by_cluster[1] = np.vstack([c1a, c1b])

    # 簇 2（深栗红）：最左侧紧凑小簇 + 2 个靠近簇 1 的过渡点
    c2a = _sample_blob(rng, (0.085, 0.48), [[0.00045, -0.0001], [-0.0001, 0.00075]], counts[2] - 2)
    c2b = np.array([[0.125, 0.525], [0.145, 0.545]])
    pts_by_cluster[2] = np.vstack([c2a, c2b])

    # 簇 3（青柠绿）：中心菱形分布
    pts_by_cluster[3] = _sample_blob(rng, (0.48, 0.54), [[0.0052, -0.0010], [-0.0010, 0.0058]], counts[3])

    # 簇 4（钢蓝）：底部弧形新月带
    n4 = counts[4]
    u4 = rng.uniform(-1.0, 1.0, size=n4)
    x4 = 0.72 + 0.21 * u4 + rng.normal(0.0, 0.025, size=n4)
    y4 = 0.095 + 0.082 * (u4 ** 2) + rng.normal(0.0, 0.026, size=n4)
    # 少量延伸点向左上靠拢簇 5 与簇 7
    x4[:6] = rng.uniform(0.49, 0.62, size=6)
    y4[:6] = rng.uniform(0.15, 0.23, size=6)
    pts_by_cluster[4] = np.column_stack([x4, y4])

    # 簇 5（琥珀黄）：左下松散簇
    c5a = _sample_blob(rng, (0.31, 0.34), [[0.0022, -0.0011], [-0.0011, 0.0028]], counts[5] - 10)
    c5b = _sample_blob(rng, (0.45, 0.28), [[0.0015, -0.0006], [-0.0006, 0.0014]], 10)
    pts_by_cluster[5] = np.vstack([c5a, c5b])

    # 簇 6（青绿）：右上主簇 + 最右侧孤立小岛
    n6_island = 14
    c6a = _sample_blob(rng, (0.62, 0.76), [[0.0055, -0.0014], [-0.0014, 0.0046]], counts[6] - n6_island)
    c6b = _sample_blob(rng, (0.855, 0.685), [[0.00028, -0.00005], [-0.00005, 0.00048]], n6_island)
    pts_by_cluster[6] = np.vstack([c6a, c6b])

    # 簇 7（深紫）：中右大簇
    c7a = _sample_blob(rng, (0.76, 0.42), [[0.0048, -0.0010], [-0.0010, 0.0055]], counts[7] - 12)
    c7b = _sample_blob(rng, (0.69, 0.29), [[0.0012, 0.0008], [0.0008, 0.0015]], 12)
    pts_by_cluster[7] = np.vstack([c7a, c7b])

    for k in pts_by_cluster:
        pts_by_cluster[k][:, 0] = np.clip(pts_by_cluster[k][:, 0], 0.03, 0.96)
        pts_by_cluster[k][:, 1] = np.clip(pts_by_cluster[k][:, 1], 0.03, 0.95)
    return pts_by_cluster


def main():
    rng = np.random.default_rng(20250923)

    counts = {1: 72, 2: 24, 3: 66, 4: 84, 5: 40, 6: 92, 7: 116}
    total_n = sum(counts.values())
    assert total_n == 494

    default_colors = [
        "#DC4326",  # 1: 红橙
        "#7A1119",  # 2: 深栗红
        "#97C92C",  # 3: 青柠绿
        "#5382C5",  # 4: 钢蓝
        "#FBB836",  # 5: 琥珀黄
        "#4CB89B",  # 6: 青绿
        "#5D1D6C",  # 7: 深紫
    ]
    colors = _resolve_colors(default_colors)

    t = np.linspace(0.0, 3.5, 176)
    waves_by_cluster = {cid: _gen_cluster_waveforms(rng, t, cid, counts[cid]) for cid in range(1, 8)}
    umap_by_cluster = _gen_umap_points(rng, counts)

    fig = plt.figure(figsize=(6.8, 6.59), facecolor="#FFFFFF")

    # 隐形对角锚框，确保 bbox_inches="tight" 精确锁死 1130x1095 (AR=1.032) 纵横比
    fig.add_artist(Rectangle((0.0, 0.0), 1.0, 1.0, fill=False, edgecolor="#FFFFFF", linewidth=0.2,
                             transform=fig.transFigure, clip_on=False))

    # 面板编号
    fig.text(0.028, 0.965, "e", fontsize=16.0, fontweight="bold", color="#111111",
             ha="left", va="top")

    # 1. 左上：全部 494 条归一化波形叠加图
    ax_all = fig.add_axes([0.218, 0.684, 0.304, 0.248])
    ax_all.set_facecolor("none")
    all_waves = np.vstack([waves_by_cluster[c] for c in range(1, 8)])
    overlay_color = "#111111"
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if env_cmap:
        overlay_color = matplotlib.colors.to_hex(plt.get_cmap(env_cmap)(0.22))
    elif os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip():
        overlay_color = colors[0]
    for w in all_waves:
        ax_all.plot(t, w, color=overlay_color, linewidth=1.25, alpha=0.078, solid_capstyle="round", rasterized=False)

    ax_all.set_xlim(-0.08, 3.55)
    ax_all.set_ylim(-1.05, 1.05)
    ax_all.set_xticks([0, 1, 2, 3])
    ax_all.set_xticklabels(["0", "1", "2", "3"], fontsize=10.8, color="#111111")
    ax_all.set_yticks([-1.0, 0.0, 1.0])
    ax_all.set_yticklabels(["−1.0", "0", "1.0"], fontsize=10.8, color="#111111")
    ax_all.set_xlabel("时间 (ms)", fontsize=11.2, color="#111111", labelpad=5)
    ax_all.set_ylabel("幅值 (a.u.)", fontsize=11.2, color="#111111", labelpad=4)

    ax_all.spines["top"].set_visible(False)
    ax_all.spines["right"].set_visible(False)
    ax_all.spines["left"].set_linewidth(0.95)
    ax_all.spines["bottom"].set_linewidth(0.95)
    ax_all.spines["left"].set_color("#111111")
    ax_all.spines["bottom"].set_color("#111111")
    ax_all.spines["left"].set_position(("outward", 6))
    ax_all.spines["bottom"].set_position(("outward", 6))
    ax_all.spines["left"].set_bounds(-1.0, 1.0)
    ax_all.spines["bottom"].set_bounds(0.0, 3.5)
    ax_all.tick_params(axis="both", which="major", length=4.5, width=0.95, color="#111111", direction="out", pad=3)

    ax_all.text(0.97, 0.96, f"$n = {total_n}$", transform=ax_all.transAxes,
                ha="right", va="top", fontsize=11.5, color="#111111")

    # 2. 左下：UMAP 二维聚类散点图
    ax_umap = fig.add_axes([0.115, 0.078, 0.455, 0.482])
    ax_umap.set_facecolor("none")
    for cid in range(1, 8):
        pts = umap_by_cluster[cid]
        ax_umap.scatter(
            pts[:, 0], pts[:, 1],
            s=31,
            color=colors[cid - 1],
            edgecolors="none",
            alpha=0.96,
            zorder=3,
        )

    ax_umap.set_xlim(0.0, 1.0)
    ax_umap.set_ylim(0.0, 1.0)
    ax_umap.axis("off")

    # L 型坐标轴角标（UMAP1 / UMAP2）
    ox, oy = 0.042, 0.032
    bar_x, bar_y = 0.215, 0.205
    ax_umap.plot([ox, ox, ox + bar_x], [oy + bar_y, oy, oy],
                 color="#111111", linewidth=1.8, solid_capstyle="projecting", clip_on=False)
    ax_umap.text(ox + bar_x * 0.5, oy - 0.025, "UMAP1", ha="center", va="top",
                 fontsize=10.8, color="#111111")
    ax_umap.text(ox - 0.025, oy + bar_y * 0.5, "UMAP2", ha="right", va="center",
                 rotation=90, fontsize=10.8, color="#111111")

    # 3. 右侧：7 个聚类波形堆叠面板
    fig.text(0.790, 0.954, "簇群", fontsize=12.0, color="#111111", ha="center", va="top")

    col_left = 0.614
    col_width = 0.352
    row_height = 0.140
    top_y0 = 0.768
    row_step = 0.1235

    for idx, cid in enumerate(range(1, 8)):
        y0 = top_y0 - idx * row_step
        ax_c = fig.add_axes([col_left, y0, col_width, row_height])
        ax_c.set_facecolor("none")
        for w in waves_by_cluster[cid]:
            ax_c.plot(t, w, color=colors[cid - 1], linewidth=1.08, alpha=0.58, solid_capstyle="round")
        ax_c.set_xlim(-0.02, 3.55)
        ax_c.set_ylim(-1.04, 0.72)
        ax_c.axis("off")
        ax_c.text(3.26, 0.50, str(cid), fontsize=12.0, color="#111111", ha="center", va="center")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
