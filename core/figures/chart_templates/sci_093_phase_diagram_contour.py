# -*- coding: utf-8 -*-
"""绝热温变响应二维物理场相图与等温线分布 (d00093, Nature data 轨 1:1 复刻)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_colormap, get_palette
except Exception:  # pragma: no cover
    def get_palette(name: str = "auto", n: int | None = None) -> list[str]:
        base = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]
        return base[:n] if n else base

    def get_colormap(name: str = "viridis"):
        return plt.get_cmap(name)

# ---------------------------------------------------------------------------
# 字体与出版级全局排版
# ---------------------------------------------------------------------------
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.linewidth"] = 1.05
plt.rcParams["xtick.major.width"] = 1.05
plt.rcParams["ytick.major.width"] = 1.05
plt.rcParams["xtick.major.size"] = 5.0
plt.rcParams["ytick.major.size"] = 5.0

# ---------------------------------------------------------------------------
# 默认 100% 忠实原图取色，环境变量存在时自动切换 NewMathAgent 主题
# ---------------------------------------------------------------------------
_DEFAULT_CMAP_STOPS = [
    (0.00, "#3D45F4"),
    (0.10, "#325DC4"),
    (0.20, "#247791"),
    (0.30, "#189061"),
    (0.40, "#0BA92D"),
    (0.50, "#01C000"),
    (0.60, "#32CC0C"),
    (0.70, "#64D819"),
    (0.80, "#95E525"),
    (0.90, "#C6F132"),
    (1.00, "#FBFE3E"),
]
_DEFAULT_BOUNDARY_HEX = "#F285C2"


def _resolve_colors():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = (
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )

    if cmap_env:
        try:
            cmap = get_colormap(cmap_env)
        except Exception:
            cmap = plt.get_cmap(cmap_env)
    else:
        cmap = LinearSegmentedColormap.from_list(
            "electrocaloric_ref", _DEFAULT_CMAP_STOPS, N=512
        )

    if pal_env:
        pal = get_palette("auto")
        boundary_color = pal[0] if pal else _DEFAULT_BOUNDARY_HEX
    else:
        boundary_color = _DEFAULT_BOUNDARY_HEX

    return cmap, boundary_color


# ---------------------------------------------------------------------------
# 合成物理场：广义熵密度 S' vs 外加场强 E 下的绝热温变响应 |ΔT|(S', E)
# ---------------------------------------------------------------------------
def _compute_adiabatic_field(S: np.ndarray, E: np.ndarray) -> np.ndarray:
    """平滑解析热力学响应场：陡峭低温/低熵壁 + 一阶相界斜坡 + 高场 U 型极值区。"""
    # 一阶相变共存线斜率（对应图上虚线从 (0.422, 0) 延伸至临界点 (0.985, 4.95)）
    s0 = 0.4996
    k = 8.0799
    ec = k * (S - s0)
    de = E - ec

    # 随广义熵密度增大而平滑展宽的软化跨跃（低熵尖锐、高熵超临界平滑过渡）
    tw = np.maximum(0.32, 0.1453 + 1.9663 * np.maximum(0.0, S - s0))
    u = 0.5 * (de + np.sqrt(de * de + tw * tw))

    # 亚临界区弱响应背景，确保低场右侧为平滑深蓝-蓝紫过渡
    base = 0.25 * E * np.exp(-np.maximum(0.0, -de) / (2.5 + 3.0 * np.maximum(0.0, S - 0.5)))

    # 左侧低熵冻结壁面衰减
    left_wall = 1.0 - np.exp(-np.maximum(0.01, S - 0.345) / 0.1174)

    # 随场强略微右移的宽包络，形成顶边 S' ≈ 0.78-0.82 处亮黄绿峰值 (~4.15 K)
    s_pk = 0.1387 + 0.0504 * E
    right_env = np.exp(-((np.maximum(0.0, S - s_pk)) / 0.8305) ** 2)

    z = (1.6536 * np.maximum(0.0, u) ** 0.5170 - 0.6069 * base) * left_wall * right_env
    # 保证零场处严格归零且全区域非负
    z = np.maximum(0.0, z * (1.0 - np.exp(-E / 0.32)))

    # 叠加极弱的物理等温过渡微扰，呈现典型实验插值热图的细微层级质感
    ripple = 0.032 * np.exp(-((de + 1.8) / 3.4) ** 2) * np.sin(1.45 * de + 3.2 * (S - 0.8))
    z = np.clip(z + ripple * (1.0 - np.exp(-E / 1.5)), 0.0, 4.23)
    return z


def build_figure() -> plt.Figure:
    cmap, boundary_color = _resolve_colors()

    # 原图 709 x 756 (ar = 0.938)
    fig = plt.figure(figsize=(5.60, 5.97), facecolor="#FFFFFF")

    # 主绘图区精确复刻原图位置与 1.225:1 矩形比例
    ax = fig.add_axes([0.235, 0.308, 0.575, 0.440])

    s_min, s_max = 0.366, 1.477
    e_min, e_max = 0.0, 17.11
    v_max = 600.0

    ss = np.linspace(s_min, s_max, 420)
    ee = np.linspace(e_min, e_max, 420)
    S, E = np.meshgrid(ss, ee)
    Z = _compute_adiabatic_field(S, E)

    # 先铺连续底图消除细微缝隙，再叠加细腻等值填色还原出版级色带过渡
    ax.imshow(
        Z,
        origin="lower",
        extent=[s_min, s_max, e_min, e_max],
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=4.23,
        interpolation="bilinear",
        zorder=1,
    )
    levels = np.linspace(0.0, 4.23, 64)
    ax.contourf(
        S,
        E,
        Z,
        levels=levels,
        cmap=cmap,
        vmin=0.0,
        vmax=4.23,
        extend="both",
        antialiased=True,
        zorder=2,
    )

    # 极微弱的等温带分界提升原图出版级分层质感
    iso_levels = [0.6, 1.2, 1.8, 2.4, 3.0, 3.6]
    ax.contour(
        S,
        E,
        Z,
        levels=iso_levels,
        colors="#1A2A6C",
        linewidths=0.25,
        alpha=0.07,
        zorder=3,
    )

    # 粉色虚线一阶相界（从 (0.422, 0) 到临界端点 (0.985, 4.95)），复刻原图密集短方点虚线
    ax.plot(
        [0.422, 0.985],
        [0.0, 4.95],
        linestyle=(0, (0.58, 0.48)),
        linewidth=4.3,
        color=boundary_color,
        solid_capstyle="butt",
        clip_on=False,
        zorder=5,
    )

    # 主坐标轴设置
    ax.set_xlim(s_min, s_max)
    ax.set_ylim(e_min, e_max)
    ax.set_xticks([0.4, 0.6, 0.8, 1.0, 1.2, 1.4])
    ax.set_xticklabels(["0.4", "0.6", "0.8", "1.0", "1.2", "1.4"], fontsize=12.0)
    ax.set_yticks([0, 4, 8, 12, 16])
    ax.set_yticklabels(["0", "4", "8", "12", "16"], fontsize=12.0)
    ax.tick_params(axis="both", direction="out", length=5.5, pad=5.0, top=False, right=False)

    ax.set_xlabel(
        r"广义熵密度 $S'$ ($\mathrm{MJ\ K^{-1}\ m^{-3}}$)",
        fontsize=12.2,
        labelpad=8.5,
        color="#111111",
    )
    ax.set_ylabel(
        r"场强 $E$ ($\mathrm{V\ \mu m^{-1}}$)",
        fontsize=12.2,
        labelpad=8.0,
        color="#111111",
    )

    # 黑色清晰外框
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(1.05)

    # 右侧独立电压纵轴 V (V)
    ax_r = ax.twinx()
    ax_r.set_ylim(0.0, v_max)
    ax_r.set_yticks([0, 150, 300, 450, 600])
    ax_r.set_yticklabels(["0", "150", "300", "450", "600"], fontsize=12.0)
    ax_r.tick_params(axis="y", direction="out", length=5.5, pad=5.0, left=False)
    ax_r.set_ylabel(r"外加电压 $V$ (V)", fontsize=12.2, labelpad=8.5, color="#111111")
    for name, spine in ax_r.spines.items():
        spine.set_visible(name == "right")
        if name == "right":
            spine.set_color("#111111")
            spine.set_linewidth(1.05)

    # 底部偏置独立副横轴：环境温度 Ts (K)（复刻原图轻微非线性映射刻度位置）
    ax_ts = fig.add_axes([0.235, 0.148, 0.575, 0.001], frameon=True)
    ax_ts.set_xlim(s_min, s_max)
    ax_ts.set_ylim(0, 1)
    ts_tick_pos = [0.388, 0.698, 0.946, 1.177, 1.392]
    ts_tick_lbl = ["230", "260", "290", "320", "350"]
    ax_ts.set_xticks(ts_tick_pos)
    ax_ts.set_xticklabels(ts_tick_lbl, fontsize=12.0)
    ax_ts.set_yticks([])
    ax_ts.tick_params(
        axis="x",
        direction="out",
        length=5.5,
        width=1.05,
        pad=5.5,
        top=False,
        bottom=True,
    )
    ax_ts.set_xlabel(r"环境温度 $T_{\mathrm{s}}$ (K)", fontsize=12.2, labelpad=8.5, color="#111111")
    for name, spine in ax_ts.spines.items():
        spine.set_visible(name == "bottom")
        if name == "bottom":
            spine.set_color("#111111")
            spine.set_linewidth(1.05)

    # 顶部居中水平色条（精确对齐原图紧凑间距）
    cax = fig.add_axes([0.402, 0.790, 0.242, 0.022])
    grad = np.linspace(0.0, 4.23, 512).reshape(1, -1)
    cax.imshow(
        grad,
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=4.23,
        extent=[0.0, 4.23, 0.0, 1.0],
    )
    cax.set_yticks([])
    cax.set_xticks([0, 1, 2, 3, 4])
    cax.set_xticklabels(["0", "1", "2", "3", "4"], fontsize=11.5)
    cax.xaxis.set_ticks_position("top")
    cax.tick_params(
        axis="x",
        direction="out",
        length=4.2,
        width=1.0,
        pad=3.0,
        top=True,
        bottom=False,
    )
    for spine in cax.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(0.95)

    cax.text(
        0.5,
        3.25,
        r"绝热温变 $\left|\Delta T\right|$ (K)",
        transform=cax.transAxes,
        fontsize=11.8,
        color="#111111",
        ha="center",
        va="bottom",
    )

    # 左上角简洁面板标记
    fig.text(
        0.105,
        0.892,
        "c",
        fontsize=19.5,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="center",
    )

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00093.png"
    )
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(
        out_path,
        dpi=240,
        bbox_inches="tight",
        pad_inches=0.22,
        facecolor="#FFFFFF",
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
