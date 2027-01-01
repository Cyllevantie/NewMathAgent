# -*- coding: utf-8 -*-
"""field_raincloud — 场分组云雨：把每个时间（或每个半径带）的切片画成一组雨云。"""

import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon

from core.figures.plot_utils import get_palette

# ----------------------------------------------------------------------------
# 全局样式
# ----------------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei',
                                   'Noto Sans CJK SC', 'PingFang SC',
                                   'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['savefig.facecolor'] = '#FFFFFF'
plt.rcParams['axes.edgecolor'] = '#334155'
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['xtick.color'] = '#334155'
plt.rcParams['ytick.color'] = '#334155'
plt.rcParams['text.color'] = '#1F2937'
plt.rcParams['axes.labelcolor'] = '#1F2937'
plt.rcParams['font.size'] = 9.5

PALETTE = get_palette('auto')

INK = '#1F2937'
GRID = '#E2E8F0'
MUTED = '#94A3B8'
WARN = '#EF4444'


# ----------------------------------------------------------------------------
# 雨云绘制核心
# ----------------------------------------------------------------------------
def _kde_curve(values, grid, bw_scale=1.0):
    """高斯核密度估计（纯 numpy 实现）。"""
    values = np.asarray(values, float)
    n = len(values)
    if n < 2:
        return np.zeros_like(grid)
    std = np.std(values, ddof=1)
    if std <= 0:
        std = 1e-6
    # Silverman 带宽
    bw = 1.06 * std * n ** (-1.0 / 5.0) * bw_scale
    bw = max(bw, 1e-9)
    diff = (grid[:, None] - values[None, :]) / bw
    dens = np.exp(-0.5 * diff ** 2).sum(axis=1)
    dens /= (n * bw * np.sqrt(2.0 * np.pi))
    return dens


def _raincloud_groups(ax, data, *, xlabel, reference=None,
                      reference_label=None, logx=False, value_labels=False,
                      value_fmt="{:.2f}"):
    """在给定 Axes 上绘制分组雨云（半小提琴 + 箱线 + 抖动散点）。"""
    labels = list(data.keys())
    n_groups = len(labels)
    rng = np.random.default_rng(42)

    all_vals = np.concatenate([np.asarray(v, float) for v in data.values()])
    lo, hi = np.nanmin(all_vals), np.nanmax(all_vals)
    span = hi - lo if hi > lo else 1.0
    pad = 0.08 * span
    grid_lo, grid_hi = lo - pad, hi + pad
    grid = np.linspace(grid_lo, grid_hi, 220)

    # 每个分组占一个纵向槽位，槽位内：小提琴在上、箱线居中、散点在下
    slot = 1.0
    violin_h = 0.42
    box_h = 0.10
    jitter_h = 0.16

    for i, lab in enumerate(labels):
        vals = np.asarray(data[lab], float)
        vals = vals[np.isfinite(vals)]
        if vals.size == 0:
            continue
        color = PALETTE[i % len(PALETTE)]
        y_center = i * slot

        # ---- 半小提琴（云）----
        dens = _kde_curve(vals, grid)
        dmax = dens.max() if dens.max() > 0 else 1.0
        dens_n = dens / dmax * violin_h
        # 上侧半小提琴：从 y_center 向上
        verts = [(grid[0], y_center)]
        for g, d in zip(grid, dens_n):
            verts.append((g, y_center + d))
        verts.append((grid[-1], y_center))
        poly = Polygon(verts, closed=True, facecolor=color, edgecolor=color,
                       alpha=0.35, linewidth=0.8, zorder=2)
        ax.add_patch(poly)
        ax.plot(grid, y_center + dens_n, color=color, linewidth=1.1, zorder=3)

        # ---- 箱线（雨）----
        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        iqr = q3 - q1
        wlo = max(vals.min(), q1 - 1.5 * iqr)
        whi = min(vals.max(), q3 + 1.5 * iqr)
        box_y = y_center - 0.02
        ax.plot([wlo, whi], [box_y, box_y], color=color, linewidth=1.0,
                zorder=4)
        ax.plot([wlo, wlo], [box_y - box_h / 2, box_y + box_h / 2],
                color=color, linewidth=1.0, zorder=4)
        ax.plot([whi, whi], [box_y - box_h / 2, box_y + box_h / 2],
                color=color, linewidth=1.0, zorder=4)
        ax.add_patch(plt.Rectangle((q1, box_y - box_h / 2), q3 - q1, box_h,
                                   facecolor=color, edgecolor=color,
                                   alpha=0.55, linewidth=0.9, zorder=5))
        ax.plot([med, med], [box_y - box_h / 2, box_y + box_h / 2],
                color='#FFFFFF', linewidth=1.4, zorder=6)

        # ---- 抖动散点（雨滴）----
        jitter = rng.uniform(-jitter_h, jitter_h, size=vals.size)
        ax.scatter(vals, y_center - 0.30 + jitter, s=9, color=color,
                   alpha=0.55, edgecolors='none', zorder=3)

        if value_labels:
            ax.text(hi + 0.02 * span, y_center, value_fmt.format(med),
                    va='center', ha='left', fontsize=8.5, color=INK)

    # ---- 参考线 ----
    if reference is not None:
        ax.axvline(reference, color=WARN, linestyle='--', linewidth=1.1,
                   zorder=1)
        if reference_label:
            ax.text(reference, n_groups - 0.35, reference_label,
                    color=WARN, fontsize=8.5, ha='center', va='bottom')

    # ---- 坐标轴 ----
    ax.set_yticks(np.arange(n_groups) * slot)
    ax.set_yticklabels(labels, fontsize=9.5)
    ax.set_ylim(-0.75, n_groups - 0.15)
    ax.set_xlim(grid_lo, grid_hi)
    if logx:
        ax.set_xscale('log')
    ax.set_xlabel(xlabel, fontsize=10)
    ax.grid(axis='x', color=GRID, linewidth=0.6, zorder=0)
    ax.set_axisbelow(True)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.tick_params(axis='both', labelsize=9)


# ----------------------------------------------------------------------------
# 场数据分组
# ----------------------------------------------------------------------------
def _select_time_indices(y, groups, n_groups):
    y = np.asarray(y, float)
    if groups:
        if isinstance(groups, (int, float)):
            groups = [groups]
        return sorted({int(np.argmin(np.abs(y - float(t)))) for t in groups})
    n_groups = max(2, int(n_groups))
    return sorted(set(np.linspace(0, len(y) - 1, n_groups)
                      .round().astype(int).tolist()))


def field_raincloud(ax, x, y, z, *, group_by="time", groups=None,
                    n_groups=5, xlabel=None, group_labels=None,
                    reference=None, reference_label=None, logx=False,
                    value_labels=False, value_fmt="{:.2f}"):
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    z = np.asarray(z, float)
    if z.shape != (len(y), len(x)):
        raise ValueError(f"z 形状应为 (len(y), len(x))，实际 {z.shape}")

    labels = list(group_labels or [])
    data = {}
    if str(group_by).lower() == "time":
        idx = _select_time_indices(y, groups, n_groups)
        for k, j in enumerate(idx):
            lab = labels[k] if k < len(labels) else f"t {y[j]:g} h"
            data[lab] = z[j, :]
    elif str(group_by).lower() == "space":
        n_groups = max(2, int(n_groups))
        edges = np.linspace(0, len(x), n_groups + 1).round().astype(int)
        for k in range(n_groups):
            lo, hi = int(edges[k]), int(edges[k + 1])
            if hi <= lo:
                continue
            lab = (labels[k] if k < len(labels)
                   else f"r {x[lo]:g}–{x[hi - 1]:g}")
            data[lab] = z[:, lo:hi].ravel()
    else:
        raise ValueError("group_by 必须为 'time' 或 'space'")

    if not data:
        raise ValueError("未选出任何分组")

    _raincloud_groups(ax, data, xlabel=xlabel or "含水率 / (kg/kg)",
                      reference=reference, reference_label=reference_label,
                      logx=logx, value_labels=value_labels,
                      value_fmt=value_fmt)


# ----------------------------------------------------------------------------
# 合成演示数据
# ----------------------------------------------------------------------------
def make_demo_data():
    rng = np.random.default_rng(42)
    r = np.linspace(0.0, 1.0, 60)          # 空间轴
    t = np.linspace(0.0, 24.0, 9)          # 时间轴 (h)
    # 含水率场：随时间整体下降、随半径略有梯度，并叠加噪声
    base = 0.42 * np.exp(-0.055 * t)[:, None]
    grad = 0.10 * (1.0 - r)[None, :]
    noise = rng.normal(0.0, 0.018, size=(len(t), len(r)))
    C = np.clip(base + grad + noise, 0.02, 0.6)
    return {"r": r, "t": t, "C": C, "n_groups": 5, "reference": 0.15,
            "reference_label": "判据 0.15", "xlabel": "含水率 / (kg/kg)"}


# ----------------------------------------------------------------------------
# 主函数
# ----------------------------------------------------------------------------
def main():
    cid = "field_raincloud"
    out_path = (os.environ.get('NMA_FIG_OUT_PNG')
                or os.environ.get('NMA_FIG_OUT_PDF')
                or (sys.argv[1] if len(sys.argv) > 1 else f'{cid}.png'))

    data = make_demo_data()

    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    field_raincloud(
        ax, data["r"], data["t"], data["C"],
        group_by="time",
        n_groups=data["n_groups"],
        xlabel=data["xlabel"],
        reference=data["reference"],
        reference_label=data["reference_label"],
    )

    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    main()
