# -*- coding: utf-8 -*-
"""双热图对比：上下两张同 x 的热图，各自独立色标。"""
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

from atlas_runtime import studio

ctx = studio.context(SKILL)

INDEX = "D135"
NAME = "双热图对比"
STYLE = {"figsize": (7.4, 5.0), "left": 0.11, "right": 0.84,
         "bottom": 0.10, "top": 0.94, "gap": 0.10, "cbar_pad": 0.015}


def configure() -> None:
    typo = studio._typo(ctx)
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "legend.fontsize": typo["legend_pt"],
        "axes.unicode_minus": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })


def draw(fig, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)
    panels = options.get("panels") or []
    if not panels:
        raise ValueError("双热图对比需要 panels 列表")
    x = np.asarray(options["x"], float)
    n = len(panels)
    height = (STYLE["top"] - STYLE["bottom"]
              - STYLE["gap"] * (n - 1)) / n
    axes = []
    for index, panel in enumerate(panels):
        y = STYLE["top"] - (index + 1) * height - index * STYLE["gap"]
        ax = fig.add_axes([STYLE["left"], y,
                           STYLE["right"] - STYLE["left"], height])
        matrix = np.asarray(panel["matrix"], float)
        rows = np.asarray(panel.get("y", np.arange(matrix.shape[0])), float)
        if matrix.shape != (rows.size, x.size):
            raise ValueError("matrix 形状必须是 len(y) × len(x)")
        vmin = panel.get("vmin", float(np.nanmin(matrix)))
        vmax = panel.get("vmax", float(np.nanmax(matrix)))
        cmap = studio.field_cmap(ctx, panel.get("quantity", "value"),
                                 unit=panel.get("unit", ""),
                                 colorbar_label=panel.get("colorbar_label"),
                                 cmap=panel.get("cmap"))
        mesh = ax.pcolormesh(x, rows, matrix, shading="auto", cmap=cmap,
                             vmin=vmin, vmax=vmax, zorder=2)
        if panel.get("title"):
            ax.set_title(str(panel["title"]), loc="left",
                         fontsize=float(studio._typo(ctx)["panel_title_pt"]) * 0.9,
                         pad=3)
        ax.set_yticks(rows)
        if panel.get("ylabel"):
            ax.set_ylabel(str(panel["ylabel"]))
        if index == n - 1:
            ax.set_xlabel(options.get("xlabel") or ctx.L("time_h", "时间 / h"))
        else:
            ax.tick_params(axis="x", labelbottom=False)
        studio.clean(ax, grid=None)
        cax = fig.add_axes([STYLE["right"] + STYLE["cbar_pad"], y,
                            0.018, height])
        cb = fig.colorbar(mesh, cax=cax)
        if panel.get("colorbar_label"):
            cb.ax.set_title(str(panel["colorbar_label"]),
                            fontsize=mpl.rcParams["font.size"] * 0.78,
                            pad=4)
        cb.ax.tick_params(labelsize=mpl.rcParams["xtick.labelsize"] * 0.85)
        axes.append(ax)
    return axes


def demo_data():
    x = np.arange(24)
    y = np.arange(4, 20, 3)
    xx, yy = np.meshgrid(x, y)
    rmse = 120 + 260 * np.exp(-((xx - 9) / 4.0) ** 2) \
        + 90 * (yy - yy.min()) / max(1.0, yy.max() - yy.min())
    bias = 180 * np.sin((xx - 6) / 24.0 * 2 * np.pi) \
        * (0.4 + 0.6 * (yy - yy.min()) / max(1.0, yy.max() - yy.min()))
    return {
        "x": x.tolist(),
        "panels": [
            {"matrix": rmse.tolist(), "y": y.tolist(),
             "title": ctx.L("rmse", "RMSE"), "cmap": "Blues",
             "colorbar_label": "RMSE / kW",
             "ylabel": ctx.L("release_hour", "发布时刻")},
            {"matrix": bias.tolist(), "y": y.tolist(),
             "title": ctx.L("bias", "Bias"), "cmap": "RdBu_r",
             "colorbar_label": "Bias / kW",
             "ylabel": ctx.L("release_hour", "发布时刻")},
        ],
        "xlabel": ctx.L("target_hour", "目标时刻 / h"),
    }


def main() -> None:
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, demo_data())
    fig.savefig(Path(__file__).with_name("example.png"), dpi=300,
                facecolor="white", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
