# -*- coding: utf-8 -*-
"""CV ROC + 波动带：每折一条阶梯曲线，均值线 + 折间波动带。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from core.figures.plot_utils import get_palette

PALETTE = get_palette("auto")

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "PingFang SC", "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["pdf.fonttype"] = 42

FRAME_COLOR = "#334155"
GRID_COLOR = "#bcbcbc"
DIAGONAL_COLOR = "#a34545"


def _roc_points(y_true, y_score):
    y = np.asarray(y_true).astype(float)
    score = np.asarray(y_score, float)
    if y.ndim != 1 or score.ndim != 1 or y.shape != score.shape:
        raise ValueError("ROC needs 1D y_true and y_score of equal length")
    if not np.all(np.isin(y, (0.0, 1.0))):
        raise ValueError("y_true must be binary 0/1")
    order = np.argsort(-score, kind="mergesort")
    y, score = y[order], score[order]
    last = np.r_[np.where(np.diff(score))[0], len(score) - 1]
    tps = np.cumsum(y)[last]
    fps = (last + 1) - tps
    positives = float(y.sum())
    negatives = float(len(y) - positives)
    if positives == 0 or negatives == 0:
        raise ValueError("ROC needs both positive and negative examples")
    return np.r_[0.0, fps / negatives], np.r_[0.0, tps / positives]


def _auc(fpr, tpr):
    return float(np.sum(np.diff(fpr) * (tpr[1:] + tpr[:-1]) / 2.0))


def _fold_curve(fold):
    a, b = np.asarray(fold[0], float), np.asarray(fold[1], float)
    binary_a = set(np.unique(a).tolist()) <= {0.0, 1.0}
    looks_like_curve = (
        a.ndim == 1 and b.ndim == 1 and len(a) > 2
        and a[0] == 0 and a[-1] == 1 and b[0] == 0 and b[-1] == 1
        and np.all(np.diff(a) >= 0)
        and np.all((a >= 0) & (a <= 1))
        and np.all((b >= 0) & (b <= 1))
    )
    if looks_like_curve and not (binary_a and len(np.unique(b)) > 2):
        fpr, tpr = a, b
    else:
        fpr, tpr = _roc_points(a, b)
    order = np.argsort(fpr)
    return fpr[order], tpr[order]


def _summary(folds, grid):
    curves = [_fold_curve(fold) for fold in folds]
    tprs, areas = [], []
    for fpr, tpr in curves:
        tprs.append(np.interp(grid, fpr, tpr))
        areas.append(_auc(fpr, tpr))
    tprs = np.asarray(tprs)
    mean = tprs.mean(axis=0)
    sd = tprs.std(axis=0, ddof=1) if len(tprs) > 1 else np.zeros_like(mean)
    mean[0], mean[-1] = 0.0, 1.0
    return curves, mean, np.clip(mean - sd, 0, 1), np.clip(mean + sd, 0, 1), areas


def demo_data():
    specs = [
        ("逻辑回归", 0.889, 0.026, 0.030),
        ("随机森林", 0.906, 0.029, 0.026),
        ("XGBoost", 0.895, 0.032, 0.030),
        ("LightGBM", 0.902, 0.039, 0.035),
        ("支持向量机", 0.861, 0.043, 0.042),
    ]
    curves = {}
    for idx, (name, auc_mean, auc_sd, noise) in enumerate(specs):
        rng = np.random.default_rng(814 + idx * 17)
        offsets = np.array([-1.20, -0.45, 0.05, 0.55, 1.05])
        offsets = offsets - offsets.mean()
        offsets = offsets / offsets.std(ddof=1)
        targets = np.clip(auc_mean + offsets * auc_sd, 0.72, 0.98)
        folds = []
        for target in targets:
            exponent = np.clip(target, 0.60, 0.985) / (1.0 - np.clip(target, 0.60, 0.985))
            fpr = np.unique(np.r_[0.0, np.sort(rng.beta(0.72, 4.6, 22)),
                                  np.sort(rng.uniform(0.22, 1.0, 9)), 1.0])
            tpr = 1.0 - (1.0 - fpr) ** exponent
            tpr += 0.030 * np.exp(-((fpr - 0.055) / 0.055) ** 2)
            tpr -= 0.020 * np.exp(-((fpr - 0.34) / 0.20) ** 2)
            tpr = np.clip(tpr + rng.normal(0.0, noise * (1.15 - 0.55 * fpr)), 0.0, 1.0)
            tpr = np.maximum.accumulate(tpr)
            tpr[0], tpr[-1] = 0.0, 1.0
            folds.append((fpr, tpr))
        curves[name] = folds
    return curves


def draw(fig, curves, n_grid=101):
    grid = np.linspace(0.0, 1.0, int(n_grid))
    ax = fig.add_axes([0.13, 0.13, 0.80, 0.80])

    handles, labels = [], []
    for idx, (name, folds) in enumerate(curves.items()):
        if not folds:
            raise ValueError(f"{name!r} has no folds")
        color = PALETTE[idx % len(PALETTE)]
        fold_curves, mean, lower, upper, areas = _summary(folds, grid)
        for fpr, tpr in fold_curves:
            ax.step(fpr, tpr, where="post", color=color, alpha=0.13,
                    linewidth=0.65, zorder=1)
        ax.fill_between(grid, lower, upper, step="post", color=color,
                        alpha=0.15, linewidth=0, zorder=2)
        line, = ax.step(grid, mean, where="post", color=color,
                        linewidth=1.3, zorder=4)
        handles.append(line)
        auc_mean = float(np.mean(areas))
        auc_sd = float(np.std(areas, ddof=1)) if len(areas) > 1 else 0.0
        labels.append(f"{name}: {auc_mean:.3f}±{auc_sd:.3f}")

    ax.plot([0, 1], [0, 1], linestyle="--", color=DIAGONAL_COLOR,
            linewidth=0.8, alpha=0.78, zorder=0)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("假阳性率 (FPR)", fontsize=10.5)
    ax.set_ylabel("真阳性率 (TPR)", fontsize=10.5)
    ax.set_xticks(np.arange(0.0, 1.01, 0.1))
    ax.set_yticks(np.arange(0.0, 1.01, 0.1))
    ax.tick_params(labelsize=9.0, length=3, width=0.7)
    ax.grid(True, color=GRID_COLOR, alpha=0.28, linewidth=0.6)
    for spine in ax.spines.values():
        spine.set_color(FRAME_COLOR)
        spine.set_linewidth(0.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(handles, labels, loc="lower right", fontsize=9.0,
              frameon=False, handlelength=2.1, labelspacing=0.65)
    return ax


def main():
    curves = demo_data()
    fig = plt.figure(figsize=(6.6, 6.4), facecolor="#FFFFFF")
    draw(fig, curves)
    cid = "roc_curve_ci"
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png")
    )
    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
