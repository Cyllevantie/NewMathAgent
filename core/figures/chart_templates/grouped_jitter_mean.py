# -*- coding: utf-8 -*-
"""分组散点均值图：原始观测抖动散点 + 组均值折线 + 误差棒。"""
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
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "PingFang SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 10.0
plt.rcParams["axes.labelsize"] = 10.5
plt.rcParams["xtick.labelsize"] = 9.5
plt.rcParams["ytick.labelsize"] = 9.5
plt.rcParams["legend.fontsize"] = 9.5
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["pdf.fonttype"] = 42

INK = "#1F2937"
MUTED = "#64748B"
SPINE = "#334155"


def density_point_size(count: int, base: float, floor: float = 3.0) -> float:
    """Marker area that shrinks as the point cloud grows."""
    return max(float(floor), min(float(base), 900.0 / max(int(count), 1)))


def _clean_axes(ax, grid: str = "y") -> None:
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(SPINE)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=SPINE, labelsize=9.5, width=0.8, length=3.5)
    if grid in ("y", "both"):
        ax.yaxis.grid(True, color="#E2E8F0", linewidth=0.7, zorder=0)
    if grid in ("x", "both"):
        ax.xaxis.grid(True, color="#E2E8F0", linewidth=0.7, zorder=0)
    ax.set_axisbelow(True)


def draw(ax, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)

    labels = [str(v) for v in options.get("categories") or []]
    observations = options.get("observations") or []
    if not labels or len(labels) != len(observations):
        raise ValueError("categories 与 observations 必须等长且非空")

    rng = np.random.default_rng(int(options.get("seed", 3)))
    jitter = float(options.get("jitter", 0.11))
    point_color = options.get("point_color") or PALETTE[0]
    mean_color = options.get("mean_color") or INK

    cleaned = []
    for index, values in enumerate(observations):
        vals = np.asarray(values, float)
        vals = vals[np.isfinite(vals)]
        if vals.size == 0:
            raise ValueError(f"第 {index + 1} 组没有有效观测")
        cleaned.append(vals)

    x = np.arange(len(labels))

    if options.get("trajectories", False):
        color = options.get("trajectory_color") or MUTED
        max_len = max(len(vals) for vals in cleaned)
        for obs_index in range(max_len):
            ys = np.asarray([
                vals[obs_index] if obs_index < vals.size else np.nan
                for vals in cleaned
            ], float)
            if np.isfinite(ys).sum() < 2:
                continue
            ax.plot(
                x, ys, color=color,
                lw=float(options.get("trajectory_lw", 0.8)),
                alpha=float(options.get("trajectory_alpha", 0.35)),
                marker=options.get("trajectory_marker"),
                ms=float(options.get("trajectory_ms", 2.5)),
                zorder=1.5,
                label=(options.get("trajectory_label") if obs_index == 0 else None),
            )

    if options.get("range_band", False):
        lows = [float(np.min(vals)) for vals in cleaned]
        highs = [float(np.max(vals)) for vals in cleaned]
        band_color = options.get("band_color") or PALETTE[1]
        ax.fill_between(
            x, lows, highs, color=band_color,
            alpha=float(options.get("band_alpha", 0.16)),
            linewidth=0,
            label=options.get("range_label", "观测范围"),
            zorder=1,
        )

    means = []
    errors = []
    for index, vals in enumerate(cleaned):
        if options.get("show_points", True):
            point_size = options.get("point_size")
            if point_size is None:
                point_size = density_point_size(vals.size, 11.0)
            ax.scatter(
                index + rng.uniform(-jitter, jitter, vals.size), vals,
                s=float(point_size), color=point_color,
                alpha=float(options.get("point_alpha", 0.42)),
                edgecolor="none", zorder=2,
                label=(options.get("point_label") if index == 0 else None),
            )
        mean = float(np.mean(vals))
        error = options.get("errors")
        if error is not None:
            err = float(np.asarray(error, float)[index])
        else:
            kind = str(options.get("error", "sd")).lower()
            if kind == "se":
                err = float(np.std(vals, ddof=1) / np.sqrt(vals.size))
            elif kind == "ci":
                err = float(1.96 * np.std(vals, ddof=1) / np.sqrt(vals.size))
            else:
                err = float(np.std(vals, ddof=1)) if vals.size > 1 else 0.0
        means.append(mean)
        errors.append(err)

    mean_label = options.get("mean_label", "组均值")
    mean_style = str(options.get("mean_style", "line")).lower()
    if mean_style == "bar":
        half = float(options.get("mean_half_width", 0.22))
        for index, mean in enumerate(means):
            ax.hlines(
                mean, index - half, index + half, color=mean_color,
                lw=float(options.get("mean_lw", 2.2)), zorder=4,
                label=(mean_label if index == 0 else None),
            )
    else:
        ax.plot(
            x, means, color=mean_color, lw=1.2, marker="D",
            ms=float(options.get("mean_size", 4.0)), zorder=4,
            label=mean_label,
        )

    if options.get("value_labels", False):
        fmt = str(options.get("value_fmt", "{:.1f}"))
        for index, mean in enumerate(means):
            ax.annotate(
                fmt.format(mean), xy=(index, mean),
                xytext=(0, float(options.get("value_offset", 8))),
                textcoords="offset points", ha="center", va="bottom",
                color=mean_color, zorder=5,
                fontsize=float(options.get("value_size", 8.5)),
            )

    ax.errorbar(
        x, means, yerr=errors, fmt="none", ecolor=mean_color,
        elinewidth=0.8, capsize=2.5, zorder=3,
    )

    reference = options.get("reference")
    if reference is not None:
        ref = float(reference.get("y") if isinstance(reference, dict) else reference)
        ref_label = (
            reference.get("label") if isinstance(reference, dict)
            else options.get("reference_label", "总体均值")
        )
        ax.axhline(ref, color=MUTED, lw=0.8, ls="--", zorder=1, label=ref_label)

    ax.set_xticks(x, labels, rotation=float(options.get("rotate", 0)))
    ax.set_xlabel(options.get("xlabel") or "")
    ax.set_ylabel(options.get("ylabel") or "指标值")
    _clean_axes(ax, grid="y")
    ax.margins(x=0.04)

    if options.get("legend", True):
        ax.legend(
            loc=options.get("legend_loc", "upper right"),
            frameon=False, handlelength=1.2,
            ncol=int(options.get("legend_ncol", 1)),
        )
    return ax


def demo_data():
    rng = np.random.default_rng(11)
    categories = ["平移误差", "正边界", "负边界", "混合误差", "模型分区误差"]
    observations = [
        rng.normal(m, 140, 30).tolist()
        for m in (3020, 3060, 2980, 3090, 3000)
    ]
    return {
        "categories": categories,
        "observations": observations,
        "xlabel": "",
        "ylabel": "总虚拟时间 / s",
        "mean_label": "30 场景均值",
        "error": "sd",
    }


def main() -> None:
    cid = "grouped_jitter_mean"
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png")
    )

    fig = plt.figure(figsize=(6.4, 3.6), facecolor="#FFFFFF")
    ax = fig.add_axes([0.12, 0.22, 0.80, 0.68])
    ax.set_facecolor("#FFFFFF")

    draw(ax, demo_data())

    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
