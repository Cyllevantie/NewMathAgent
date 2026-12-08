# -*- coding: utf-8 -*-
"""相图 + 时间轨迹：填充相区、白色虚线等值线、红色折返轨迹。"""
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
from styles.typography import TYPOGRAPHY

ctx = studio.context(SKILL)

INDEX = "D67"
NAME = "相图 + 时间轨迹"

# 颜色、画布、线宽、标记与刻度全部在本图 STYLE 内；字号只来自 TYPOGRAPHY。
STYLE = {
    "figsize": (5.6, 3.7),
    "axes_rect": [0.125, 0.155, 0.800, 0.775],
    "facecolor": "#FFFFFF",
    "fills": [
        "#F7FBFD", "#EFF6FB", "#E6F1F9", "#DCEBF5",
        "#D0E4F1", "#C3DAED", "#B4D1E8", "#A4C6E2",
        "#92B9DB", "#7FABD4", "#6B9CCC", "#588DC3",
        "#4780B9", "#3873AF", "#2B67A4", "#255E9C",
    ],
    "ink": "#3A3A3A",
    "spine_width": 0.9,
    "tick_width": 0.8,
    "tick_length": 3.0,
    "xticks": [0.05, 0.15, 0.5, 1.25, 2.5],
    "yticks": [15, 25, 35, 45],
    "xlabel": "浓度 C / (kg/kg)",
    "ylabel": "温度 T / (°C)",
    "traj_color": "#B84F4D",
    "traj_width": 3.8,
    "isoline_color": "#FFFFFF",
    "isoline_width": 0.9,
    "isoline_alpha": 0.65,
    "isoline_label_size": 6.0,
    "critical_width": 1.6,
    "critical_alpha": 0.95,
    "critical_dash": (3.0, 1.6),
    "critical_label_size": 8.5,
}


def configure():
    typo = studio._typo(ctx)
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "legend.fontsize": typo["legend_pt"],
        "axes.titlesize": typo["panel_title_pt"],
        "axes.linewidth": STYLE["spine_width"],
        "xtick.major.width": STYLE["tick_width"],
        "ytick.major.width": STYLE["tick_width"],
        "xtick.major.size": STYLE["tick_length"],
        "ytick.major.size": STYLE["tick_length"],
        "xtick.direction": "out",
        "ytick.direction": "out",
        "axes.unicode_minus": False,
        "lines.dashed_pattern": [3.4, 2.0],
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })


def _fmt_tick(value):
    return f"{value:g}"


def _pchip(xk, yk, x):
    """单调三次插值：轨迹只对 log C 求值，避免折返处的过冲。"""
    xk = np.asarray(xk, float)
    yk = np.asarray(yk, float)
    h = np.diff(xk)
    delta = np.diff(yk) / h
    slope = np.zeros_like(yk)
    w1 = 2.0 * h[1:] + h[:-1]
    w2 = h[1:] + 2.0 * h[:-1]
    same = delta[:-1] * delta[1:] > 0
    slope[1:-1][same] = (
        (w1[same] + w2[same])
        / (w1[same] / delta[:-1][same] + w2[same] / delta[1:][same])
    )
    slope[0] = delta[0]
    slope[-1] = delta[-1]
    idx = np.clip(np.searchsorted(xk, x) - 1, 0, xk.size - 2)
    t = (x - xk[idx]) / h[idx]
    t2 = t * t
    t3 = t2 * t
    return (
        (2 * t3 - 3 * t2 + 1) * yk[idx]
        + (t3 - 2 * t2 + t) * h[idx] * slope[idx]
        + (-2 * t3 + 3 * t2) * yk[idx + 1]
        + (t3 - t2) * h[idx] * slope[idx + 1]
    )


def draw(fig, data, *, title=None, levels=None, isoline_levels=None,
         colors=None, label_isolines=True, ax=None):
    """data: 必需 x, y, field, path；可选 isoline、critical、xlabel/ylabel。"""
    x = np.asarray(data["x"], float)
    y = np.asarray(data["y"], float)
    field = np.asarray(data["field"], float)
    if x.ndim != 1 or y.ndim != 1 or field.shape != (y.size, x.size):
        raise ValueError("field must have shape (len(y), len(x))")
    if np.any(x <= 0):
        raise ValueError("x must stay positive: the x axis is logarithmic")

    palette = list(colors or STYLE["fills"])
    if levels is None:
        levels = np.linspace(float(np.nanmin(field)), float(np.nanmax(field)),
                             len(palette) + 1)
    levels = np.asarray(levels, float)
    if levels.size < 2 or np.any(np.diff(levels) <= 0):
        raise ValueError("levels must be strictly increasing")

    n_band = levels.size - 1
    ramp = mpl.colors.LinearSegmentedColormap.from_list("phase_ramp", palette,
                                                        N=max(n_band, 2))
    band_colors = [ramp(i / max(n_band - 1, 1)) for i in range(n_band)]

    if ax is None:
        ax = fig.add_axes(STYLE["axes_rect"])
    ax.set_facecolor(STYLE["facecolor"])

    ax.contourf(x, y, field, levels=levels, colors=band_colors,
                antialiased=False, zorder=1)

    iso = data.get("isoline")
    if iso is not None:
        iso = np.asarray(iso, float)
        if iso.shape != field.shape:
            raise ValueError("isoline must share the field grid")
        if isoline_levels is None:
            isoline_levels = data.get("isoline_levels")
        if isoline_levels is None:
            isoline_levels = np.linspace(float(np.nanmin(iso)),
                                         float(np.nanmax(iso)), 8)
        cs = ax.contour(
            x, y, iso, levels=np.asarray(isoline_levels, float),
            colors=STYLE["isoline_color"], linewidths=STYLE["isoline_width"],
            linestyles="dashed", alpha=STYLE["isoline_alpha"], zorder=4,
        )
        if label_isolines:
            label_kwargs = {}
            if data.get("isoline_label_levels") is not None:
                label_kwargs["levels"] = data["isoline_label_levels"]
            if data.get("isoline_label_positions"):
                label_kwargs["manual"] = data["isoline_label_positions"]
            ax.clabel(cs, inline=True, fmt="%.3g",
                      fontsize=STYLE["isoline_label_size"],
                      colors=STYLE["isoline_color"], inline_spacing=3,
                      **label_kwargs)

    critical = data.get("critical") or {}
    if critical.get("x") is not None:
        cx = float(critical["x"])
        ax.axvline(cx, color=STYLE["isoline_color"],
                   lw=STYLE["critical_width"], dashes=STYLE["critical_dash"],
                   alpha=STYLE["critical_alpha"], zorder=5)
        if critical.get("label"):
            ax.text(float(critical.get("label_x", cx * 1.10)),
                    float(critical.get("label_y", float(y.max()) - 3.2)),
                    critical["label"], color=STYLE["isoline_color"],
                    fontsize=STYLE["critical_label_size"],
                    fontstyle="italic", math_fontfamily="cm",
                    ha="left", va="center", zorder=8)

    path = data.get("path") or {}
    path_x = np.asarray(path.get("x", []), float)
    path_y = np.asarray(path.get("y", []), float)
    if path_x.size or path_y.size:
        if path_x.shape != path_y.shape or path_x.ndim != 1:
            raise ValueError("path x and y must be paired 1D arrays")
        ax.plot(path_x, path_y, color=STYLE["traj_color"],
                lw=STYLE["traj_width"], solid_capstyle="round",
                solid_joinstyle="round", zorder=6)

    xlim = data.get("xlim") or (float(x.min()), float(x.max()))
    ylim = data.get("ylim") or (float(y.min()), float(y.max()))
    ax.set_xscale("log")
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    xticks = [v for v in data.get("xticks", STYLE["xticks"])
              if xlim[0] <= v <= xlim[1]]
    yticks = [v for v in data.get("yticks", STYLE["yticks"])
              if ylim[0] <= v <= ylim[1]]
    if xticks:
        ax.set_xticks(xticks)
        ax.set_xticklabels([_fmt_tick(v) for v in xticks])
    if yticks:
        ax.set_yticks(yticks)
        ax.set_yticklabels([_fmt_tick(v) for v in yticks])
    ax.xaxis.set_minor_locator(mpl.ticker.NullLocator())
    ax.set_xlabel(data.get("xlabel", ctx.L("concentration")), labelpad=2)
    ax.set_ylabel(data.get("ylabel", ctx.L("temperature")), labelpad=2)
    ax.tick_params(colors=STYLE["ink"], width=STYLE["tick_width"],
                   length=STYLE["tick_length"], pad=2)

    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(STYLE["ink"])
        ax.spines[side].set_linewidth(STYLE["spine_width"])

    if title:
        ax.set_title(title, fontsize=mpl.rcParams["axes.titlesize"],
                     fontweight="bold", pad=6)
    return ax


def demo_data():
    """合成数据：相区指标随浓度/温度上升，等值线为对数判据，轨迹带一次折返。"""
    c = np.geomspace(0.036, 2.65, 280)
    t = np.linspace(11.0, 51.0, 280)
    cg, tg = np.meshgrid(c, t)

    log_c = np.log10(cg)
    s = (log_c - log_c.min()) / (log_c.max() - log_c.min())
    # 相区指标先快升后饱和：中段就进入深色带，剩余一档留给右上角。
    field = 0.85 * (1.0 - np.exp(-6.5 * s ** 1.35))
    field += 0.14 * (0.25 + 0.75 * s ** 0.8) * (tg - 30.0) / 20.0

    # 归一化判据在高浓度端饱和，等值线因此左密右疏。
    saturated = cg ** 0.6 / (cg ** 0.6 + 1.0)
    drift = 1.0 + (0.05 + 0.9 * (cg / 2.65) ** 4) * ((tg - 11.0) / 39.0) ** 3
    isoline = 10.0 * saturated * drift - 14.42

    anchors = [
        (0.055, 49.89), (0.062, 49.89), (0.070, 49.67), (0.079, 49.44),
        (0.089, 49.30), (0.101, 49.00), (0.114, 48.70), (0.129, 48.26),
        (0.146, 47.96), (0.165, 47.52), (0.187, 47.07), (0.211, 46.48),
        (0.239, 45.89), (0.270, 45.15), (0.305, 44.33), (0.344, 43.44),
        (0.389, 42.48), (0.440, 41.30), (0.498, 39.96), (0.562, 38.48),
        (0.636, 36.78), (0.719, 34.78), (0.812, 32.70), (0.840, 32.00),
        (0.918, 29.89), (1.038, 25.30), (1.100, 22.00), (1.173, 17.44),
        (1.240, 14.10), (1.310, 12.80), (1.326, 12.70), (1.380, 11.95),
        (1.440, 11.65), (1.499, 11.67), (1.560, 11.85), (1.694, 12.56),
        (1.800, 13.55), (1.915, 14.78), (2.050, 16.70), (2.165, 18.78),
        (2.300, 22.00), (2.447, 25.89), (2.530, 29.30),
    ]
    anchor_c = np.array([p[0] for p in anchors])
    anchor_t = np.array([p[1] for p in anchors])
    log_c_fine = np.log10(anchor_c[0]) + (
        np.log10(anchor_c[-1]) - np.log10(anchor_c[0])
    ) * np.linspace(0.0, 1.0, 420)
    path_t = _pchip(np.log10(anchor_c), anchor_t, log_c_fine)

    return {
        "x": c,
        "y": t,
        "field": field,
        "isoline": isoline,
        "isoline_levels": [-13.00, -12.60, -12.20, -11.60,
                           -10.90, -10.20, -8.00],
        "isoline_label_levels": [-12.20, -11.60, -10.90, -10.20, -8.00],
        "isoline_label_positions": [
            (0.123, 42.0), (0.209, 40.0), (0.359, 42.0),
            (0.590, 42.0), (1.900, 42.0),
        ],
        "path": {"x": 10.0 ** log_c_fine, "y": path_t},
        "critical": {
            "x": 0.15,
            "label": r"$C_{\mathrm{crit}}$",
            "label_x": 0.170,
            "label_y": 48.55,
        },
    }


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor=STYLE["facecolor"])
    draw(fig, demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, facecolor=STYLE["facecolor"])
    plt.close(fig)


if __name__ == "__main__":
    main()
