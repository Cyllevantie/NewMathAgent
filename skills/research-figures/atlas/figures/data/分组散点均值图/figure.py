# -*- coding: utf-8 -*-
"""分组散点均值图：原始观测抖动散点 + 组均值折线 + 误差棒。"""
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

INDEX = "D137"
NAME = "分组散点均值图"
STYLE = {"figsize": (6.4, 3.6), "axes_rect": [0.12, 0.22, 0.80, 0.68]}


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


def draw(ax, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)
    labels = [str(v) for v in options.get("categories") or []]
    observations = options.get("observations") or []
    if not labels or len(labels) != len(observations):
        raise ValueError("categories 与 observations 必须等长且非空")
    rng = np.random.default_rng(int(options.get("seed", 3)))
    jitter = float(options.get("jitter", 0.11))
    point_color = studio._geom_color(ctx, options.get("point_color"),
                                     studio._series(ctx)[0])
    mean_color = studio._geom_color(ctx, options.get("mean_color"),
                                    studio._semantic(ctx, "ink"))
    cleaned = []
    for index, values in enumerate(observations):
        vals = np.asarray(values, float)
        vals = vals[np.isfinite(vals)]
        if vals.size == 0:
            raise ValueError(f"第 {index + 1} 组没有有效观测")
        cleaned.append(vals)
    x = np.arange(len(labels))

    if options.get("trajectories", False):
        color = studio._geom_color(
            ctx, options.get("trajectory_color"),
            studio._semantic(ctx, "muted"))
        max_len = max(len(vals) for vals in cleaned)
        for obs_index in range(max_len):
            ys = np.asarray([
                vals[obs_index] if obs_index < vals.size else np.nan
                for vals in cleaned], float)
            if np.isfinite(ys).sum() < 2:
                continue
            ax.plot(x, ys, color=color,
                    lw=float(options.get("trajectory_lw", 0.8)),
                    alpha=float(options.get("trajectory_alpha", 0.35)),
                    marker=options.get("trajectory_marker"),
                    ms=float(options.get("trajectory_ms", 2.5)),
                    zorder=1.5,
                    label=(options.get("trajectory_label")
                           if obs_index == 0 else None))

    if options.get("range_band", False):
        lows = [float(np.min(vals)) for vals in cleaned]
        highs = [float(np.max(vals)) for vals in cleaned]
        band_color = studio._geom_color(
            ctx, options.get("band_color"), studio._series(ctx)[1])
        ax.fill_between(x, lows, highs, color=band_color,
                        alpha=float(options.get("band_alpha", 0.16)),
                        linewidth=0,
                        label=options.get("range_label", "观测范围"),
                        zorder=1)

    means = []
    errors = []
    for index, vals in enumerate(cleaned):
        if options.get("show_points", True):
            point_size = options.get("point_size")
            if point_size is None:
                point_size = studio.density_point_size(vals.size, 11.0)
            ax.scatter(index + rng.uniform(-jitter, jitter, vals.size), vals,
                       s=float(point_size), color=point_color,
                       alpha=float(options.get("point_alpha", 0.42)),
                       edgecolor="none", zorder=2,
                       label=(options.get("point_label")
                              if index == 0 else None))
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
            ax.hlines(mean, index - half, index + half, color=mean_color,
                      lw=float(options.get("mean_lw", 2.2)), zorder=4,
                      label=(mean_label if index == 0 else None))
    else:
        ax.plot(x, means, color=mean_color, lw=1.2, marker="D",
                ms=float(options.get("mean_size", 4.0)), zorder=4,
                label=mean_label)
    if options.get("value_labels", False):
        fmt = str(options.get("value_fmt", "{:.1f}"))
        for index, mean in enumerate(means):
            ax.annotate(fmt.format(mean), xy=(index, mean),
                        xytext=(0, float(options.get("value_offset", 8))),
                        textcoords="offset points", ha="center", va="bottom",
                        color=mean_color, zorder=5,
                        fontsize=float(options.get(
                            "value_size", mpl.rcParams["font.size"] * 0.78)))
    ax.errorbar(x, means, yerr=errors, fmt="none", ecolor=mean_color,
                elinewidth=0.8, capsize=2.5, zorder=3)
    reference = options.get("reference")
    if reference is not None:
        ref = float(reference.get("y") if isinstance(reference, dict) else reference)
        ref_label = (reference.get("label") if isinstance(reference, dict)
                     else options.get("reference_label", "总体均值"))
        ax.axhline(ref, color=studio._semantic(ctx, "muted"), lw=0.8,
                   ls="--", zorder=1, label=ref_label)
    ax.set_xticks(x, labels, rotation=float(options.get("rotate", 0)))
    ax.set_xlabel(options.get("xlabel") or "")
    ax.set_ylabel(options.get("ylabel") or ctx.L("metric_value", "指标"))
    studio.clean(ax, grid="y")
    ax.margins(x=0.04)
    if options.get("legend", True):
        ax.legend(loc=options.get("legend_loc", "upper right"),
                  frameon=False, handlelength=1.2,
                  ncol=int(options.get("legend_ncol", 1)))
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data():
    rng = np.random.default_rng(11)
    categories = [ctx.L("translation_error", "平移误差"),
                  ctx.L("positive_edge", "正边界"),
                  ctx.L("negative_edge", "负边界"),
                  ctx.L("mixed_error", "混合误差"),
                  ctx.L("model_partition", "模型分区误差")]
    observations = [rng.normal(m, 140, 30).tolist()
                    for m in (3020, 3060, 2980, 3090, 3000)]
    return {
        "categories": categories,
        "observations": observations,
        "xlabel": "",
        "ylabel": ctx.L("total_time_s", "总虚拟时间 / s"),
        "mean_label": ctx.L("mean_30", "30 场景均值"),
        "error": "sd",
    }


def main() -> None:
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes(STYLE["axes_rect"])
    draw(ax, demo_data())
    fig.savefig(Path(__file__).with_name("example.png"), dpi=300,
                facecolor="white", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
