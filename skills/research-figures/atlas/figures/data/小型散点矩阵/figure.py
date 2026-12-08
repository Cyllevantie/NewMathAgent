# -*- coding: utf-8 -*-
"""小型散点矩阵：D49 的回归散点 + D54 的直方图/KDE 拼成紧凑配对图。"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[3]
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D60"
NAME = "小型散点矩阵"
STYLE = {
    "figsize": (6.8, 6.2),
    "point_size": 7,
    "bins": 10,
    "corr_cmap": "RdBu_r",
    "small_tick": 5,
    "label_size": 6,
    "corr_text": 7,
}
for _pair in (("D49", "figures/data/回归散点图/figure.py"),
              ("D54", "figures/data/直方图 + 密度曲线/figure.py")):
    _spec = importlib.util.spec_from_file_location(_pair[0].lower(), SKILL / _pair[1])
    _mod = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    globals()[_pair[0]] = _mod


def configure():
    D49.configure()


def _small_axes(ax, row, col, n):
    for spine in ax.spines.values():
        spine.set_color("#737373")
        spine.set_linewidth(0.45)
    ax.tick_params(labelsize=STYLE["small_tick"], pad=1)
    if row < n - 1:
        ax.set_xticklabels([])
    if col > 0:
        ax.set_yticklabels([])


def draw(fig, data, *, variables=None):
    # bind_panel passes one field-named mapping; this template draws the
    # variable mapping itself, so unwrap the single "data" slot.
    if isinstance(data, dict) and set(data) == {"data"} \
            and isinstance(data["data"], dict):
        data = data["data"]
    if isinstance(data, dict):
        variables = list(variables or data)
        matrix = np.column_stack([np.asarray(data[v], float) for v in variables])
    else:
        matrix = np.asarray(data, float)
        if matrix.ndim != 2:
            raise ValueError("data must be a dict or a 2D array")
        variables = list(variables or [f"{ctx.L('variable')} {i}"
                                       for i in range(1, matrix.shape[1] + 1)])
    if matrix.ndim != 2 or matrix.shape[1] < 2:
        raise ValueError("a pairplot needs at least two variables")
    if matrix.shape[1] != len(variables):
        raise ValueError("variables must match the number of columns")
    n = matrix.shape[1]
    corr = np.corrcoef(matrix, rowvar=False)
    cmap = mpl.colormaps[STYLE["corr_cmap"]]
    norm = mpl.colors.Normalize(-1, 1)
    grid = fig.add_gridspec(n, n, left=0.09, right=0.90, bottom=0.09,
                            top=0.95, wspace=0.12, hspace=0.12)
    for row in range(n):
        for col in range(n):
            ax = fig.add_subplot(grid[row, col])
            if row > col:
                xlabel = variables[col] if row == n - 1 else ""
                ylabel = variables[row] if col == 0 else ""
                D49.draw(ax, matrix[:, col], matrix[:, row],
                         xlabel=xlabel, ylabel=ylabel,
                         point_size=STYLE["point_size"])
                ax.grid(False)
                ax.xaxis.label.set_size(STYLE["label_size"])
                ax.yaxis.label.set_size(STYLE["label_size"])
                _small_axes(ax, row, col, n)
            elif row == col:
                xlabel = variables[col] if row == n - 1 else ""
                D54.draw(ax, matrix[:, col], xlabel=xlabel, ylabel="",
                         bins=STYLE["bins"])
                ax.grid(False)
                ax.xaxis.label.set_size(STYLE["label_size"])
                ax.set_yticklabels([])
                _small_axes(ax, row, col, n)
            else:
                value = float(corr[row, col])
                ax.set_facecolor(cmap(norm(value)))
                ax.set_xticks([])
                ax.set_yticks([])
                for spine in ax.spines.values():
                    spine.set_color("white")
                    spine.set_linewidth(1.4)
                color = "white" if abs(value) >= 0.55 else "#1f1f1f"
                ax.text(0.5, 0.5, f"{value:.2f}", ha="center", va="center",
                        fontsize=STYLE["corr_text"], color=color,
                        transform=ax.transAxes)
    cax = fig.add_axes([0.925, 0.18, 0.022, 0.64])
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=cmap)
    cbar = fig.colorbar(sm, cax=cax)
    cbar.set_label(ctx.L("correlation"), fontsize=8, labelpad=6)
    cbar.set_ticks(np.linspace(-1, 1, 9))
    cbar.ax.tick_params(labelsize=6, length=2)
    return fig


def demo_data():
    rng = np.random.default_rng(31)
    n = 120
    x1 = rng.normal(size=n)
    x2 = 0.8 * x1 + rng.normal(0, 0.6, n)
    x3 = -0.5 * x1 + 0.4 * x2 + rng.normal(0, 0.7, n)
    # 示例：温度 / 压力 / 流量
    return {"变量 1": x1, "变量 2": x2, "变量 3": x3}


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
