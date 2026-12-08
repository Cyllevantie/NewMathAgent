# -*- coding: utf-8 -*-
"""CV ROC + 波动带：每折一条阶梯曲线，均值线 + 折间波动带，附图注与指标表。"""
from __future__ import annotations

import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[3]
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from styles.typography import TYPOGRAPHY
from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D30"
NAME = "CV ROC + 波动带"
STYLE = {
    "figsize": (6.6, 6.4),
    "colors": ["#2d214c", "#8f3032", "#c47b4b", "#3c8849", "#242585"],
    "ci_alpha": [0.16, 0.13, 0.14, 0.15, 0.16],
    "grid_color": "#bcbcbc",
    "diagonal_color": "#a34545",
    "frame_color": "#C9D0D6",
    "roc_rect": [0.17, 0.335, 0.68, 0.585],
    "roc_rect_plain": [0.17, 0.14, 0.70, 0.78],
    "caption_rect": [0.06, 0.225, 0.88, 0.045],
    "table_rect": [0.045, 0.020, 0.91, 0.180],
}


def configure():
    typo = studio._typo(ctx)
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "legend.fontsize": typo["legend_pt"],
        "axes.titlesize": typo["panel_title_pt"],
        "axes.linewidth": 1.0,
        "axes.spines.right": True,
        "axes.spines.top": True,
        "legend.frameon": True,
    })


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
    return (np.r_[0.0, fps / negatives], np.r_[0.0, tps / positives])


def _auc(fpr, tpr):
    return float(np.sum(np.diff(fpr) * (tpr[1:] + tpr[:-1]) / 2.0))


def _fold_curve(fold):
    a, b = np.asarray(fold[0], float), np.asarray(fold[1], float)
    binary_a = set(np.unique(a).tolist()) <= {0.0, 1.0}
    looks_like_curve = (a.ndim == 1 and b.ndim == 1 and len(a) > 2
                        and a[0] == 0 and a[-1] == 1 and b[0] == 0 and b[-1] == 1
                        and np.all(np.diff(a) >= 0)
                        and np.all((a >= 0) & (a <= 1))
                        and np.all((b >= 0) & (b <= 1)))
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


def _add_caption(fig, caption):
    if not caption:
        return
    prefix, text = caption
    ax = fig.add_axes(STYLE["caption_rect"])
    ax.axis("off")
    typo = studio._typo(ctx)
    ax.text(0.00, 0.62, prefix, fontsize=typo["body_pt"], fontweight="bold",
            ha="left", va="center")
    ax.text(0.058, 0.62, text, fontsize=typo["small_pt"], color="#4b4b4b",
            ha="left", va="center")


def _add_table(fig, columns, rows, title):
    ax = fig.add_axes(STYLE["table_rect"])
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    typo = studio._typo(ctx)
    if title:
        prefix, text = title
        ax.text(0.00, 0.96, prefix, fontsize=typo["body_pt"], fontweight="bold",
                ha="left", va="center")
        ax.text(0.082, 0.96, text, fontsize=typo["small_pt"], color="#4b4b4b",
                ha="left", va="center")
    xs = np.array([0.00, 0.165, 0.285, 0.410, 0.535, 0.662, 0.792, 0.925])
    ax.plot([0, 1], [0.87, 0.87], color="#b8b8b8", linewidth=0.8)
    ax.plot([0, 1], [0.68, 0.68], color="#b8b8b8", linewidth=0.8)
    for x, label in zip(xs, columns):
        ax.text(x, 0.775, label, fontsize=typo["small_pt"], fontweight="bold",
                ha="left", va="center")
    row_y = np.linspace(0.56, 0.08, len(rows)) if rows else []
    for y, row in zip(row_y, rows):
        for x, value in zip(xs, row):
            ax.text(x, y, str(value), fontsize=typo["min_pt"], color="#555555",
                    ha="left", va="center")


def draw(fig, curves, *, colors=None, metrics=None, metric_columns=None,
         caption=None, table_title=None, n_grid=101):
    grid = np.linspace(0.0, 1.0, int(n_grid))
    colors = list(colors or STYLE["colors"])
    if not curves:
        raise ValueError("curves must contain at least one model")

    has_table = bool(metrics)
    ax = fig.add_axes(STYLE["roc_rect"] if has_table else STYLE["roc_rect_plain"])

    handles, labels = [], []
    for idx, (name, folds) in enumerate(curves.items()):
        if not folds:
            raise ValueError(f"{name!r} has no folds")
        color = colors[idx % len(colors)]
        fold_curves, mean, lower, upper, areas = _summary(folds, grid)
        for fpr, tpr in fold_curves:
            ax.step(fpr, tpr, where="post", color=color, alpha=0.13,
                    linewidth=0.65, zorder=1)
        ax.fill_between(grid, lower, upper, step="post", color=color,
                        alpha=STYLE["ci_alpha"][idx % len(STYLE["ci_alpha"])],
                        linewidth=0, zorder=2)
        line, = ax.step(grid, mean, where="post", color=color,
                        linewidth=1.15, zorder=4)
        handles.append(line)
        auc_mean = float(np.mean(areas))
        auc_sd = float(np.std(areas, ddof=1)) if len(areas) > 1 else 0.0
        labels.append(f"{name:<9}: {auc_mean:.3f}±{auc_sd:.3f}")

    ax.plot([0, 1], [0, 1], linestyle="--", color=STYLE["diagonal_color"],
            linewidth=0.8, alpha=0.78, zorder=0)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_aspect("equal", adjustable="box")
    typo = studio._typo(ctx)
    ax.set_xlabel(ctx.L("fpr"), fontsize=typo["axis_pt"])
    ax.set_ylabel(ctx.L("tpr"), fontsize=typo["axis_pt"])
    ax.set_xticks(np.arange(0.0, 1.01, 0.1))
    ax.set_yticks(np.arange(0.0, 1.01, 0.1))
    ax.tick_params(labelsize=typo["tick_pt"], length=3, width=0.7)
    ax.grid(True, color=STYLE["grid_color"], alpha=0.28, linewidth=0.6)
    for spine in ax.spines.values():
        spine.set_color(STYLE["frame_color"])
        spine.set_linewidth(0.6)
    ax.legend(handles, labels, loc="lower right", fontsize=typo["legend_pt"],
              framealpha=0.72, facecolor="white", edgecolor="#d9d9d9",
              handlelength=2.1, labelspacing=0.65, borderpad=0.45)

    _add_caption(fig, caption)
    if has_table:
        _add_table(fig, metric_columns or [], metrics, table_title)
    return ax


def demo_data():
    # 示例：LR / RF / XGBoost / LightGBM / SVM
    specs = [
        ("模型 1", 0.889, 0.026, 0.030),
        ("模型 2", 0.906, 0.029, 0.026),
        ("模型 3", 0.895, 0.032, 0.030),
        ("模型 4", 0.902, 0.039, 0.035),
        ("模型 5", 0.861, 0.043, 0.042),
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
            tpr = np.clip(tpr + rng.normal(0.0, noise * (1.15 - 0.55 * fpr)),
                          0.0, 1.0)
            tpr = np.maximum.accumulate(tpr)
            tpr[0], tpr[-1] = 0.0, 1.0
            folds.append((fpr, tpr))
        curves[name] = folds

    columns = ["Model", "F1 score (%)", "Accuracy (%)", "Recall (%)",
               "Precision (%)", "AUC (%)", "Sensitivity (%)", "Specificity (%)"]
    rows = [
        ["LR model", "80.8", "84.7", "80.0", "81.6", "88.9", "80.0", "87.8"],
        ["RF model", "82.1", "86.0", "81.3", "82.9", "90.6", "81.3", "89.2"],
        ["XGBoost", "81.4", "85.3", "80.9", "81.9", "89.5", "80.9", "88.5"],
        ["LightGBM", "81.9", "85.8", "81.1", "82.7", "90.2", "81.1", "88.9"],
        ["SVM", "78.6", "82.9", "77.8", "79.4", "86.1", "77.8", "86.2"],
    ]
    return curves, columns, rows


def main():
    configure()
    curves, _, _ = demo_data()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, curves)
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
