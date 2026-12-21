# -*- coding: utf-8 -*-
"""3D 二次曲面：单叶/双叶双曲面与椭圆/双曲抛物面的几何形体。

这是几何曲面，不是数据响应面。默认画单叶双曲面；其余曲面通过
``data["kind"]`` 选择。曲面按 z 用 parula 色阶画成彩色细网格，不填充面。
"""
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
from matplotlib import colors as mcolors
from matplotlib.ticker import FormatStrFormatter, MaxNLocator
from mpl_toolkits.mplot3d.art3d import Line3DCollection

from styles.typography import TYPOGRAPHY

INDEX = "D94"
NAME = "3D 二次曲面"

# 本图全部样式常量；字体/字号共用 styles/typography.json（按 lang 选 zh/en 档）。
STYLE = {
    "figsize": (5.8, 5.4),
    "cmap": "parula",
    "mesh_width": 0.45,
    "pane_color": (1.0, 1.0, 1.0, 1.0),
    "pane_edge": "#CBD5E1",
    "pane_edge_width": 0.7,
    "grid_color": "#E2E8F0",
    "grid_width": 0.55,
    "axis_line_color": "#475569",
    "axis_line_width": 0.8,
    "ink": "#1F2937",
    "view": {"elev": 20, "azim": -60},
    "box_aspect": (1.0, 1.0, 1.0),
    "zoom": 1.0,
    "n_theta": 60,
    "n_u": 32,
    "n_grid": 45,
    "single_z_extent": 1.0,
    "double_z_extent": 2.4,
    "elliptic_xy_extent": 2.0,
    "hyperbolic_xy_extent": 1.5,
    "limit_pad": 0.03,
    "defaults": {
        "hyperboloid_one": {"a": 4.0, "b": 2.0, "c": 3.0},
        "hyperboloid_two": {"a": 2.0, "b": 3.0, "c": 5.0},
        "elliptic_paraboloid": {"a": 5.0, "b": 3.0},
        "hyperbolic_paraboloid": {"a": 5.0, "b": 3.0},
    },
    "xlabel": "x",
    "ylabel": "y",
    "zlabel": "z",
}


def configure(lang: str = "zh") -> None:
    typo = TYPOGRAPHY.get(str(lang or "zh"), TYPOGRAPHY["zh"])
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "axes.linewidth": 0.8,
        "axes.unicode_minus": False,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })


def _pair(value, default):
    if value is None:
        return float(default[0]), float(default[1])
    lo, hi = (float(v) for v in value)
    if not hi > lo:
        raise ValueError("范围必须满足下限 < 上限")
    return lo, hi


def _params(kind, data):
    params = dict(STYLE["defaults"][kind])
    for key in ("a", "b", "c"):
        if data.get(key) is not None:
            params[key] = float(data[key])
    if params["a"] <= 0 or params["b"] <= 0:
        raise ValueError("a、b 必须为正数")
    if "c" in params and params["c"] <= 0:
        raise ValueError("c 必须为正数")
    return params


def _surfaces(kind, params, data):
    """返回若干 (X, Y, Z) 网格；双叶双曲面的两叶各占一项。"""
    a, b = params["a"], params["b"]
    theta = np.linspace(0.0, 2.0 * np.pi, STYLE["n_theta"])

    if kind == "hyperboloid_one":
        c = params["c"]
        zlo, zhi = _pair(data.get("z_range"),
                         (-STYLE["single_z_extent"] * c,
                          STYLE["single_z_extent"] * c))
        z = np.linspace(zlo, zhi, STYLE["n_u"])
        theta_grid, zz = np.meshgrid(theta, z)
        radius = np.sqrt(1.0 + (zz / c) ** 2)
        return [(a * radius * np.cos(theta_grid),
                 b * radius * np.sin(theta_grid), zz)]

    if kind == "hyperboloid_two":
        c = params["c"]
        zlo, zhi = _pair(data.get("z_range"),
                         (-STYLE["double_z_extent"] * c,
                          STYLE["double_z_extent"] * c))
        zmax = max(abs(zlo), abs(zhi))
        if zmax <= c:
            raise ValueError("双叶双曲面的 |z| 范围必须大于 c")
        u = np.linspace(0.0, np.arccosh(zmax / c), STYLE["n_u"])
        theta_grid, uu = np.meshgrid(theta, u)
        radius = np.sinh(uu)
        x = a * radius * np.cos(theta_grid)
        y = b * radius * np.sin(theta_grid)
        zz = c * np.cosh(uu)
        return [(x, y, zz), (x, y, -zz)]

    if kind == "elliptic_paraboloid":
        xlo, xhi = _pair(data.get("x_range"),
                         (-STYLE["elliptic_xy_extent"] * a,
                          STYLE["elliptic_xy_extent"] * a))
        ylo, yhi = _pair(data.get("y_range"),
                         (-STYLE["elliptic_xy_extent"] * b,
                          STYLE["elliptic_xy_extent"] * b))
        x = np.linspace(xlo, xhi, STYLE["n_grid"])
        y = np.linspace(ylo, yhi, STYLE["n_grid"])
        xx, yy = np.meshgrid(x, y)
        return [(xx, yy, xx ** 2 / a ** 2 + yy ** 2 / b ** 2)]

    xlo, xhi = _pair(data.get("x_range"),
                     (-STYLE["hyperbolic_xy_extent"] * a,
                      STYLE["hyperbolic_xy_extent"] * a))
    ylo, yhi = _pair(data.get("y_range"),
                     (-STYLE["hyperbolic_xy_extent"] * b,
                      STYLE["hyperbolic_xy_extent"] * b))
    x = np.linspace(xlo, xhi, STYLE["n_grid"])
    y = np.linspace(ylo, yhi, STYLE["n_grid"])
    xx, yy = np.meshgrid(x, y)
    return [(xx, yy, xx ** 2 / a ** 2 - yy ** 2 / b ** 2)]


def _parula():
    """MATLAB parula 的近似色阶：紫蓝 → 蓝 → 青 → 绿 → 黄。"""
    stops = ["#352A87", "#0363E1", "#1485D4", "#06A7C6",
             "#38B99E", "#92BF73", "#D9BA56", "#FCCE2E", "#F9FB0E"]
    return mcolors.LinearSegmentedColormap.from_list("parula", stops)


def _mesh_segments(x, y, z):
    """把参数网格拆成两族线段，供彩色线框逐段取色。"""
    segments = []
    for i in range(x.shape[0]):
        pts = np.column_stack([x[i], y[i], z[i]])
        segments.extend(np.stack([pts[:-1], pts[1:]], axis=1))
    for j in range(x.shape[1]):
        pts = np.column_stack([x[:, j], y[:, j], z[:, j]])
        segments.extend(np.stack([pts[:-1], pts[1:]], axis=1))
    return np.asarray(segments)


def _padded_limits(values):
    values = np.asarray(values, float)
    lo, hi = float(values.min()), float(values.max())
    span = hi - lo
    if span <= 0:
        span = 1.0
    pad = STYLE["limit_pad"] * span
    return lo - pad, hi + pad


def _light_axes(ax) -> None:
    """白墙 + 浅灰网格：曲面靠自身颜色立住，墙面只提供空间感。"""
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.set_facecolor(STYLE["pane_color"])
        axis.pane.set_edgecolor(STYLE["pane_edge"])
        axis.pane.set_linewidth(STYLE["pane_edge_width"])
        axis._axinfo["grid"].update({
            "color": mcolors.to_rgba(STYLE["grid_color"]),
            "linewidth": STYLE["grid_width"],
            "linestyle": "-",
        })
        axis.line.set_color(STYLE["axis_line_color"])
        axis.line.set_linewidth(STYLE["axis_line_width"])
    ax.tick_params(axis="both", colors=STYLE["ink"], width=0.6, pad=0.8)
    ax.zaxis.set_tick_params(colors=STYLE["ink"], width=0.6, pad=0.8)
    ax.zaxis.set_rotate_label(False)


def draw(fig, data, *, xlabel=None, ylabel=None, zlabel=None):
    kind = str(data.get("kind", "hyperboloid_one"))
    if kind not in STYLE["defaults"]:
        raise ValueError(
            "未知的 kind: %s；可选 %s" % (kind, "、".join(STYLE["defaults"])))
    params = _params(kind, data)
    surfaces = _surfaces(kind, params, data)

    ax = fig.add_subplot(111, projection="3d")
    ax.view_init(**STYLE["view"])
    ax.set_box_aspect(STYLE["box_aspect"], zoom=STYLE["zoom"])

    zs = np.concatenate([s[2].ravel() for s in surfaces])
    zlo, zhi = float(zs.min()), float(zs.max())
    if zhi - zlo < 1e-12:
        zhi = zlo + 1e-9
    cmap = _parula()
    norm = mcolors.Normalize(vmin=zlo, vmax=zhi)

    for x, y, z in surfaces:
        segments = _mesh_segments(x, y, z)
        mid_z = segments[:, :, 2].mean(axis=1)
        ax.add_collection3d(Line3DCollection(
            segments, colors=cmap(norm(mid_z)),
            linewidths=STYLE["mesh_width"], antialiased=True,
        ))

    ax.set_xlim(*_padded_limits(np.concatenate([s[0].ravel() for s in surfaces])))
    ax.set_ylim(*_padded_limits(np.concatenate([s[1].ravel() for s in surfaces])))
    ax.set_zlim(*_padded_limits(zs))
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.set_major_locator(
            MaxNLocator(nbins=5, steps=[1, 2, 2.5, 5, 10]))
        axis.set_major_formatter(FormatStrFormatter("%g"))

    ax.set_xlabel(xlabel or data.get("xlabel", STYLE["xlabel"]), labelpad=7)
    ax.set_ylabel(ylabel or data.get("ylabel", STYLE["ylabel"]), labelpad=7)
    ax.set_zlabel(zlabel or data.get("zlabel", STYLE["zlabel"]),
                  rotation=90, labelpad=6)
    for label in (ax.xaxis.label, ax.yaxis.label, ax.zaxis.label):
        label.set_color(STYLE["ink"])
        label.set_fontsize(mpl.rcParams["axes.labelsize"])
    for tick in list(ax.get_xticklabels()) + list(ax.get_yticklabels()):
        tick.set_rotation(0)
        tick.set_fontsize(mpl.rcParams["xtick.labelsize"])
    for tick in ax.get_zticklabels():
        tick.set_fontsize(mpl.rcParams["xtick.labelsize"])
    _light_axes(ax)
    return ax


def demo_data():
    return {
        "kind": "hyperboloid_one",
        "a": 4.0,
        "b": 2.0,
        "c": 3.0,
        "z_range": [-3.0, 3.0],
        "xlabel": "x",
        "ylabel": "y",
        "zlabel": "z",
    }


def main():
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, demo_data())
    fig.savefig(Path(__file__).resolve().parent / "example.png",
                dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
