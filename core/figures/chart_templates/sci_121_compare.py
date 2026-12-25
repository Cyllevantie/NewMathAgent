# -*- coding: utf-8 -*-
"""
d00121 — 九宫格多情景能源结构与碳排放路径正负堆叠面积演化面板
1:1 复刻 Nature Climate Change Fig. 1 排版与视觉密度，100% 纯代码合成数据，支持实时换色。
"""
import os
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgb, to_hex

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None

# 字体与公式规范
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend(c1, c2, t):
    r1, g1, b1 = to_rgb(c1)
    r2, g2, b2 = to_rgb(c2)
    return to_hex((r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t))


def _resolve_colors():
    """默认使用原图精确采样 HEX；若注入环境变量则实时切换配色/色图。"""
    use_env_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if not use_env_pal and not env_cmap:
        row1 = [
            "#1E0728",  # 天然气
            "#3B0B35",  # 石油
            "#5E1745",  # 煤炭
            "#A81E4F",  # 生物质能
            "#D14242",  # 核能
            "#E77647",  # 水电
            "#EB995B",  # 风电
            "#F3C499",  # 太阳能
        ]
        row2_pos = [
            "#61040B",  # 电力
            "#9E1A22",  # 交通
            "#D4312C",  # 工业
            "#E65D3B",  # 炼化
            "#F2915E",  # 建筑
            "#FAD986",  # 甲烷
            "#FBE8A6",  # 氧化亚氮
            "#F2D290",  # 氟化气体
        ]
        row2_neg = [
            "#0B8338",  # 造林汇
            "#36AB58",  # 原料固碳
            "#5EC469",  # 炼化负排
            "#8DD46D",  # 电力负排
            "#B2DF7E",  # 直接捕集
        ]
        row3 = [
            "#E58E43",  # 工业过程
            "#F1A85F",  # 工业能耗
            "#F4DC8B",  # 建筑
            "#EFE8B8",  # 交通
            "#98CBE0",  # 其他
            "#5BA2CE",  # 炼化
            "#3D7FB5",  # 电力
            "#2C629C",  # 电力捕集
            "#1F4A7D",  # 生物质负排
        ]
        return row1, row2_pos, row2_neg, row3

    # 实时换色模式：融合 palette 与 cmap
    pal = None
    if use_env_pal and get_palette is not None:
        try:
            pal = list(get_palette("auto"))
        except Exception:
            pal = None
    if not pal or len(pal) < 4:
        pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]

    cmap_obj = None
    if env_cmap:
        if get_colormap is not None:
            try:
                cmap_obj = get_colormap(env_cmap)
            except Exception:
                cmap_obj = None
        if cmap_obj is None:
            try:
                cmap_obj = plt.get_cmap(env_cmap)
            except Exception:
                cmap_obj = None

    if cmap_obj is not None:
        row1 = [to_hex(cmap_obj(v)) for v in np.linspace(0.08, 0.92, 8)]
    else:
        base_cmap = LinearSegmentedColormap.from_list(
            "nma_r1", [_blend(pal[3], "#111111", 0.45), pal[3], pal[0], _blend(pal[4], "#ffffff", 0.42)]
        )
        row1 = [to_hex(base_cmap(v)) for v in np.linspace(0.0, 1.0, 8)]

    row2_pos = [
        _blend(pal[0], "#222222", 0.35),
        pal[0],
        _blend(pal[0], pal[4], 0.45),
        pal[4],
        _blend(pal[4], "#ffffff", 0.35),
        _blend(pal[2], "#ffffff", 0.55),
        _blend(pal[2], "#ffffff", 0.72),
        _blend(pal[4], "#fff3b0", 0.55),
    ]
    row2_neg = [
        _blend(pal[2], "#0d3b2e", 0.25),
        pal[2],
        _blend(pal[2], "#c7f9cc", 0.32),
        _blend(pal[1], pal[2], 0.5),
        _blend(pal[1], "#e9f5db", 0.55),
    ]
    row3_cmap = LinearSegmentedColormap.from_list(
        "nma_r3", [pal[4], _blend(pal[4], "#fff4cc", 0.65), pal[1], _blend(pal[3], "#0f2042", 0.25)]
    )
    row3 = [to_hex(row3_cmap(v)) for v in np.linspace(0.0, 1.0, 9)]
    return row1, row2_pos, row2_neg, row3


def _interp_series(ctrl_x, mat_y, x_dense):
    """用 PCHIP 沿时间轴做保单调平滑插值，避免尖折与过冲。"""
    out = []
    for row in mat_y:
        f = PchipInterpolator(ctrl_x, row)
        out.append(np.maximum(0.0, f(x_dense)))
    return np.array(out)


def _interp_signed(ctrl_x, mat_y, x_dense):
    out = []
    for row in mat_y:
        f = PchipInterpolator(ctrl_x, row)
        out.append(np.minimum(0.0, f(x_dense)))
    return np.array(out)


def build_synthetic_data():
    """构建三情景（基准、净零·高碳移除、净零·低碳移除）九宫格合成数据。"""
    ctrl_x = np.array([2020, 2025, 2030, 2035, 2040, 2045, 2050], dtype=float)
    x = np.linspace(2020, 2050, 91)

    # Row 1: 能源消费量 (EJ yr^-1) -> [天然气, 石油, 煤炭, 生物质能, 核能, 水电, 风电, 太阳能]
    r1_ref = _interp_series(ctrl_x, [
        [25.5, 26.2, 27.0, 27.6, 28.0, 28.2, 28.4],
        [17.5, 16.5, 15.6, 15.2, 15.0, 14.8, 14.6],
        [18.0, 16.2, 14.8, 13.8, 13.2, 12.8, 12.5],
        [3.8,  4.0,  4.2,  4.5,  4.9,  5.3,  5.8],
        [3.0,  3.1,  3.1,  3.1,  3.2,  3.2,  3.3],
        [1.1,  1.2,  1.2,  1.3,  1.3,  1.4,  1.4],
        [1.0,  1.5,  2.1,  2.8,  3.5,  4.1,  4.6],
        [0.4,  0.8,  1.3,  1.9,  2.6,  3.2,  3.9],
    ], x)

    r1_high = _interp_series(ctrl_x, [
        [25.5, 22.8, 22.6, 22.1, 21.8, 21.6, 21.4],
        [17.5, 15.4, 13.2, 11.4, 9.8,  8.6,  7.6],
        [18.0, 14.2, 11.0, 8.2,  5.8,  4.2,  3.1],
        [3.8,  5.8,  9.8,  13.8, 17.8, 22.0, 26.0],
        [3.0,  3.0,  3.2,  3.6,  4.1,  4.6,  5.1],
        [1.1,  1.2,  1.2,  1.3,  1.4,  1.5,  1.6],
        [1.0,  1.8,  3.0,  4.3,  5.8,  7.4,  9.0],
        [0.4,  1.1,  2.2,  3.8,  5.8,  8.0,  10.2],
    ], x)

    r1_low = _interp_series(ctrl_x, [
        [25.5, 23.0, 20.5, 17.8, 14.8, 11.4, 8.2],
        [17.5, 15.2, 12.6, 10.0, 7.6,  5.5,  3.8],
        [18.0, 11.5, 7.2,  4.2,  2.3,  1.2,  0.5],
        [3.8,  4.5,  5.8,  7.4,  9.6,  12.4, 15.2],
        [3.0,  3.2,  3.4,  3.7,  4.0,  4.3,  4.6],
        [1.1,  1.2,  1.2,  1.3,  1.3,  1.4,  1.4],
        [1.0,  2.1,  3.8,  6.2,  9.0,  12.2, 15.0],
        [0.4,  1.3,  3.1,  6.0,  9.5,  13.2, 17.0],
    ], x)

    # Row 2: 温室气体排放 (GtCO2e yr^-1)
    # 正值: [电力, 交通, 工业, 炼化, 建筑, 甲烷, 氧化亚氮, 氟化气体]
    r2_ref_pos = _interp_series(ctrl_x, [
        [1.62, 1.56, 1.58, 1.68, 1.78, 1.80, 1.74],
        [1.82, 1.86, 1.79, 1.72, 1.66, 1.60, 1.54],
        [0.72, 0.72, 0.71, 0.72, 0.74, 0.75, 0.76],
        [0.44, 0.43, 0.42, 0.42, 0.41, 0.41, 0.40],
        [0.44, 0.43, 0.42, 0.41, 0.40, 0.39, 0.38],
        [0.62, 0.62, 0.63, 0.64, 0.64, 0.64, 0.63],
        [0.33, 0.34, 0.35, 0.36, 0.36, 0.36, 0.36],
        [0.16, 0.17, 0.18, 0.19, 0.20, 0.20, 0.21],
    ], x)
    # 调整基准正值总量使其与原图完全贴合 (~4.9 CO2 + ~1.15 non-CO2 ≈ 6.0)
    r2_ref_pos[:5] *= 0.94
    r2_ref_neg = _interp_signed(ctrl_x, [
        [-0.08, -0.09, -0.10, -0.12, -0.14, -0.16, -0.18],
        [-0.08, -0.07, -0.06, -0.05, -0.04, -0.03, -0.02],
        [0.0,   0.0,   0.0,   0.0,   0.0,   0.0,   0.0],
        [0.0,   0.0,   0.0,   0.0,   0.0,   0.0,   0.0],
        [0.0,   0.0,   0.0,   0.0,   0.0,   0.0,   0.0],
    ], x)

    r2_high_pos = _interp_series(ctrl_x, [
        [1.56, 1.05, 0.68, 0.42, 0.25, 0.16, 0.10],
        [1.76, 1.56, 1.28, 0.98, 0.72, 0.50, 0.34],
        [0.72, 0.66, 0.60, 0.54, 0.49, 0.44, 0.38],
        [0.44, 0.41, 0.37, 0.34, 0.31, 0.29, 0.27],
        [0.44, 0.40, 0.35, 0.30, 0.26, 0.22, 0.19],
        [0.62, 0.56, 0.50, 0.46, 0.43, 0.40, 0.37],
        [0.33, 0.32, 0.30, 0.28, 0.27, 0.25, 0.24],
        [0.16, 0.15, 0.14, 0.13, 0.12, 0.11, 0.10],
    ], x)
    r2_high_neg = _interp_signed(ctrl_x, [
        [-0.08, -0.22, -0.36, -0.48, -0.60, -0.68, -0.74],
        [-0.08, -0.10, -0.13, -0.16, -0.19, -0.22, -0.25],
        [0.0,   -0.02, -0.06, -0.16, -0.32, -0.50, -0.68],
        [0.0,   -0.01, -0.05, -0.14, -0.28, -0.42, -0.52],
        [0.0,   0.0,   0.0,   -0.04, -0.14, -0.28, -0.44],
    ], x)

    r2_low_pos = _interp_series(ctrl_x, [
        [1.56, 0.85, 0.46, 0.26, 0.14, 0.08, 0.04],
        [1.76, 1.48, 1.15, 0.82, 0.54, 0.32, 0.18],
        [0.72, 0.65, 0.58, 0.50, 0.42, 0.34, 0.26],
        [0.44, 0.40, 0.36, 0.32, 0.28, 0.24, 0.20],
        [0.44, 0.38, 0.31, 0.24, 0.18, 0.13, 0.09],
        [0.62, 0.56, 0.50, 0.44, 0.39, 0.35, 0.31],
        [0.33, 0.32, 0.30, 0.28, 0.26, 0.24, 0.22],
        [0.16, 0.15, 0.14, 0.12, 0.11, 0.10, 0.09],
    ], x)
    r2_low_neg = _interp_signed(ctrl_x, [
        [-0.08, -0.22, -0.36, -0.50, -0.62, -0.72, -0.80],
        [-0.08, -0.09, -0.10, -0.11, -0.12, -0.12, -0.12],
        [0.0,   -0.02, -0.05, -0.10, -0.18, -0.28, -0.38],
        [0.0,   0.0,   -0.02, -0.06, -0.12, -0.20, -0.30],
        [0.0,   0.0,   0.0,   0.0,   -0.02, -0.04, -0.06],
    ], x)

    # Row 3: PM2.5 排放 (Mt yr^-1) -> [工业过程, 工业能耗, 建筑, 交通, 其他, 炼化, 电力, 电力捕集, 生物质负排]
    r3_ref = _interp_series(ctrl_x, [
        [0.34, 0.35, 0.38, 0.40, 0.43, 0.45, 0.47],
        [0.32, 0.33, 0.33, 0.34, 0.35, 0.35, 0.36],
        [0.31, 0.31, 0.30, 0.30, 0.29, 0.29, 0.28],
        [0.15, 0.14, 0.13, 0.12, 0.11, 0.11, 0.10],
        [0.08, 0.08, 0.08, 0.08, 0.08, 0.08, 0.08],
        [0.08, 0.08, 0.07, 0.07, 0.07, 0.07, 0.07],
        [0.07, 0.06, 0.06, 0.06, 0.06, 0.06, 0.06],
        [0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],
        [0.0,  0.0,  0.0,  0.0,  0.0,  0.0,  0.0],
    ], x)

    r3_high = _interp_series(ctrl_x, [
        [0.33, 0.33, 0.34, 0.36, 0.38, 0.40, 0.41],
        [0.30, 0.30, 0.31, 0.31, 0.31, 0.28, 0.24],
        [0.31, 0.30, 0.28, 0.25, 0.22, 0.18, 0.14],
        [0.15, 0.13, 0.11, 0.09, 0.07, 0.06, 0.05],
        [0.08, 0.07, 0.07, 0.06, 0.05, 0.05, 0.04],
        [0.07, 0.07, 0.06, 0.06, 0.05, 0.04, 0.04],
        [0.06, 0.05, 0.04, 0.03, 0.02, 0.02, 0.01],
        [0.0,  0.01, 0.03, 0.05, 0.07, 0.08, 0.09],
        [0.0,  0.0,  0.01, 0.03, 0.05, 0.06, 0.07],
    ], x)

    r3_low = _interp_series(ctrl_x, [
        [0.33, 0.32, 0.32, 0.31, 0.30, 0.29, 0.28],
        [0.29, 0.30, 0.31, 0.29, 0.25, 0.21, 0.17],
        [0.31, 0.30, 0.28, 0.24, 0.18, 0.14, 0.10],
        [0.15, 0.13, 0.11, 0.09, 0.07, 0.05, 0.04],
        [0.08, 0.07, 0.07, 0.06, 0.05, 0.04, 0.04],
        [0.07, 0.07, 0.06, 0.05, 0.04, 0.03, 0.02],
        [0.06, 0.04, 0.03, 0.02, 0.01, 0.01, 0.01],
        [0.0,  0.0,  0.01, 0.02, 0.02, 0.02, 0.02],
        [0.0,  0.0,  0.0,  0.01, 0.01, 0.01, 0.01],
    ], x)

    return x, (r1_ref, r1_high, r1_low), (
        (r2_ref_pos, r2_ref_neg),
        (r2_high_pos, r2_high_neg),
        (r2_low_pos, r2_low_neg),
    ), (r3_ref, r3_high, r3_low)


def _style_ax(ax):
    ax.set_xlim(2020, 2050)
    ax.set_xticks([2020, 2030, 2040, 2050])
    ax.set_xticklabels(["2020", "2030", "2040", "2050"], fontsize=9.0, color="#1f2937")
    ax.tick_params(axis="both", which="major", direction="out", length=3.5, width=0.8, color="#1f2937")
    ax.set_xlabel("年份", fontsize=9.8, labelpad=3.5, color="#111827")
    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_visible(True)
        ax.spines[sp].set_linewidth(0.8)
        ax.spines[sp].set_color("#1f2937")


def _callout(ax, text, xy, xytext, fontsize=8.5, color="#111827", ha="center", va="center", rotation=0):
    ax.annotate(
        text,
        xy=xy,
        xytext=xytext,
        ha=ha,
        va=va,
        fontsize=fontsize,
        color=color,
        rotation=rotation,
        arrowprops=dict(arrowstyle="-", color="#222222", lw=0.72, shrinkA=1.5, shrinkB=0.5),
        zorder=8,
    )


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    c_r1, c_r2p, c_r2n, c_r3 = _resolve_colors()
    x, r1_all, r2_all, r3_all = build_synthetic_data()

    fig, axes = plt.subplots(3, 3, figsize=(10.79, 10.0), facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.095, right=0.985, top=0.945, bottom=0.055, wspace=0.33, hspace=0.33)

    col_titles = ["基准情景", "净零 · 高碳移除", "净零 · 低碳移除"]
    letters = [["a", "b", "c"], ["d", "e", "f"], ["g", "h", "i"]]

    # ================= Row 1: 能源消费量 =================
    for j in range(3):
        ax = axes[0, j]
        mat = r1_all[j]
        cum = np.vstack([np.zeros_like(x), np.cumsum(mat, axis=0)])
        for k in range(len(mat)):
            ax.fill_between(x, cum[k], cum[k + 1], color=c_r1[k], linewidth=0.0, zorder=2)

        ax.set_ylim(0, 100)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.set_yticklabels(["0", "25", "50", "75", "100"], fontsize=9.0, color="#1f2937")
        _style_ax(ax)
        ax.set_title(col_titles[j], fontsize=10.8, fontweight="normal", pad=9, color="#111827")
        ax.text(-0.22, 1.04, letters[0][j], transform=ax.transAxes, fontsize=13.5, fontweight="bold", color="#111827")

        if j == 0:
            ax.set_ylabel(r"能源消费量 (区域)" + "\n" + r"($\mathrm{EJ\ yr^{-1}}$)", fontsize=9.8, labelpad=6, color="#111827")
        else:
            ax.set_ylabel(r"($\mathrm{EJ\ yr^{-1}}$)", fontsize=9.5, labelpad=4, color="#111827")

    # Row 1 直接标注（还原顶刊干净内嵌标注）
    # a: 基准情景
    ax = axes[0, 0]
    ax.text(2035, 13.5, "天然气", ha="center", va="center", fontsize=9.2, color="#FFFFFF", zorder=6)
    ax.text(2029, 34.5, "石油", ha="center", va="center", fontsize=9.2, color="#FFFFFF", zorder=6)
    ax.text(2029, 49.5, "煤炭", ha="center", va="center", fontsize=9.2, color="#FFFFFF", zorder=6)
    ax.text(2045.5, 57.5, "生物质能", ha="center", va="center", fontsize=8.4, color="#FFFFFF", zorder=6)
    _callout(ax, "核能", (2022.8, 66.2), (2023.2, 79.5))
    _callout(ax, "水电", (2029.5, 65.5), (2029.8, 79.5))
    _callout(ax, "风电", (2036.0, 66.2), (2037.0, 79.5))
    _callout(ax, "太阳能", (2044.5, 70.6), (2045.5, 81.5))

    # b: 净零 · 高碳移除
    ax = axes[0, 1]
    ax.text(2035, 11.2, "天然气", ha="center", va="center", fontsize=9.2, color="#FFFFFF", zorder=6)
    ax.text(2028, 29.5, "石油", ha="center", va="center", fontsize=9.2, color="#FFFFFF", zorder=6)
    ax.text(2024, 44.5, "煤炭", ha="center", va="center", fontsize=9.0, color="#FFFFFF", zorder=6)
    ax.text(2044.5, 44.5, "生物质能", ha="center", va="center", fontsize=8.8, color="#FFFFFF", zorder=6)
    _callout(ax, "核能", (2022.5, 64.5), (2025.2, 79.5))
    _callout(ax, "水电", (2029.0, 61.5), (2032.8, 79.5))
    ax.text(2046.8, 67.5, "风电", ha="center", va="center", fontsize=8.6, color="#1f2937", zorder=6)
    ax.text(2046.5, 77.5, "太阳能", ha="center", va="center", fontsize=8.6, color="#1f2937", zorder=6)

    # c: 净零 · 低碳移除
    ax = axes[0, 2]
    ax.text(2031, 10.5, "天然气", ha="center", va="center", fontsize=9.2, color="#FFFFFF", zorder=6)
    ax.text(2028, 29.5, "石油", ha="center", va="center", fontsize=9.2, color="#FFFFFF", zorder=6)
    ax.text(2023.2, 46.5, "煤炭", ha="center", va="center", fontsize=8.8, color="#FFFFFF", zorder=6)
    ax.text(2045.8, 22.8, "生物质能", ha="center", va="center", fontsize=8.4, color="#FFFFFF", zorder=6)
    _callout(ax, "核能", (2022.0, 62.5), (2024.5, 79.5))
    _callout(ax, "水电", (2028.8, 51.0), (2031.5, 72.0))
    ax.text(2046.2, 44.0, "风电", ha="center", va="center", fontsize=8.6, color="#1f2937", zorder=6)
    ax.text(2046.2, 60.5, "太阳能", ha="center", va="center", fontsize=8.6, color="#1f2937", zorder=6)

    # ================= Row 2: 温室气体排放（正负双向堆叠 + 净值线） =================
    for j in range(3):
        ax = axes[1, j]
        pos, neg = r2_all[j]
        cum_p = np.vstack([np.zeros_like(x), np.cumsum(pos, axis=0)])
        for k in range(len(pos)):
            ax.fill_between(x, cum_p[k], cum_p[k + 1], color=c_r2p[k], linewidth=0.0, zorder=2)

        cum_n = np.vstack([np.zeros_like(x), np.cumsum(neg, axis=0)])
        for k in range(len(neg)):
            ax.fill_between(x, cum_n[k], cum_n[k + 1], color=c_r2n[k], linewidth=0.0, zorder=2)

        # 净 CO2（实黑线）与净温室气体（虚黑线）
        net_co2 = np.sum(pos[:5], axis=0) + np.sum(neg, axis=0)
        net_ghg = np.sum(pos, axis=0) + np.sum(neg, axis=0)
        ax.axhline(0, color="#1f2937", linewidth=0.65, zorder=3)
        ax.plot(x, net_co2, color="#111111", linewidth=2.1, solid_capstyle="round", zorder=5)
        ax.plot(x, net_ghg, color="#111111", linewidth=2.0, linestyle=(0, (2.1, 1.4)), zorder=5)

        ax.set_ylim(-3, 7)
        ax.set_yticks([-2, 0, 2, 4, 6])
        ax.set_yticklabels(["-2", "0", "2", "4", "6"], fontsize=9.0, color="#1f2937")
        _style_ax(ax)
        ax.text(-0.22, 1.04, letters[1][j], transform=ax.transAxes, fontsize=13.5, fontweight="bold", color="#111827")

        if j == 0:
            ax.set_ylabel(r"温室气体排放 (区域)" + "\n" + r"($\mathrm{GtCO_2e\ yr^{-1}}$)", fontsize=9.8, labelpad=6, color="#111827")
        else:
            ax.set_ylabel(r"($\mathrm{GtCO_2e\ yr^{-1}}$)", fontsize=9.5, labelpad=4, color="#111827")

    # d: 基准情景
    ax = axes[1, 0]
    ax.text(2034, 0.72, "电力", ha="center", va="center", fontsize=9.0, color="#FFFFFF", zorder=6)
    ax.text(2028, 2.48, "交通", ha="center", va="center", fontsize=9.0, color="#FFFFFF", zorder=6)
    ax.text(2043.8, 3.60, "工业", ha="center", va="center", fontsize=8.5, color="#FFFFFF", zorder=6)
    ax.text(2035.5, 3.96, "炼化", ha="center", va="center", fontsize=8.2, color="#FFFFFF", zorder=6)
    ax.text(2025.5, 4.24, "建筑", ha="center", va="center", fontsize=8.0, color="#FFFFFF", zorder=6)
    ax.text(2029, 6.24, "净总排放", ha="center", va="center", fontsize=8.4, color="#111111", zorder=6)
    ax.text(2026, 5.04, r"净 $\mathrm{CO_2}$", ha="center", va="center", fontsize=8.4, color="#111111", zorder=6)
    ax.text(2035.8, 5.16, "氟化气体", ha="center", va="center", fontsize=7.6, color="#111111", zorder=6)
    ax.text(2043.5, 5.26, r"$\mathrm{N_2O}$", ha="center", va="center", fontsize=7.9, color="#111111", zorder=6)
    ax.text(2046.8, 4.82, r"$\mathrm{CH_4}$", ha="center", va="center", fontsize=7.9, color="#111111", zorder=6)
    ax.text(2031, -0.58, "原料固碳", ha="center", va="center", fontsize=8.2, color="#111111", zorder=6)
    ax.text(2044.5, -0.58, "造林汇", ha="center", va="center", fontsize=8.2, color="#111111", zorder=6)

    # e: 净零 · 高碳移除
    ax = axes[1, 1]
    ax.text(2026, 0.45, "电力", ha="center", va="center", fontsize=8.6, color="#FFFFFF", zorder=6)
    ax.text(2031, 1.38, "交通", ha="center", va="center", fontsize=8.6, color="#FFFFFF", zorder=6)
    ax.text(2045.8, 1.72, "工业", ha="center", va="center", fontsize=8.2, color="#FFFFFF", zorder=6)
    ax.text(2027.2, 5.28, "净总排放", rotation=-31, ha="center", va="center", fontsize=8.0, color="#111111", zorder=6)
    ax.text(2023.8, 4.46, r"净 $\mathrm{CO_2}$", rotation=-31, ha="center", va="center", fontsize=7.9, color="#111111", zorder=6)
    _callout(ax, "建筑", (2035.8, 2.86), (2036.8, 4.78), fontsize=8.0)
    _callout(ax, "炼化", (2038.6, 2.45), (2041.2, 3.98), fontsize=8.0)
    ax.plot([2042.5, 2042.1, 2042.1, 2042.5], [2.42, 2.42, 2.98, 2.98], color="#222222", lw=0.75, zorder=7)
    ax.text(2046.2, 2.70, r"非$\mathrm{CO_2}$", ha="center", va="center", fontsize=7.9, color="#111111", zorder=6)
    ax.text(2042.8, -0.35, "造林汇", ha="center", va="center", fontsize=7.9, color="#FFFFFF", zorder=6)
    _callout(ax, "原料固碳", (2031.2, -0.45), (2025.6, -1.45), fontsize=7.8)
    ax.text(2044.0, -1.24, "炼化负排", ha="center", va="center", fontsize=7.4, color="#FFFFFF", zorder=6)
    _callout(ax, "电力负排", (2040.2, -1.28), (2034.6, -2.35), fontsize=7.8)
    _callout(ax, "直接捕集", (2046.8, -2.25), (2044.8, -2.74), fontsize=7.8)

    # f: 净零 · 低碳移除
    ax = axes[1, 2]
    ax.text(2025.8, 0.36, "电力", ha="center", va="center", fontsize=8.6, color="#FFFFFF", zorder=6)
    ax.text(2026.2, 1.82, "交通", ha="center", va="center", fontsize=8.6, color="#FFFFFF", zorder=6)
    ax.text(2025.2, 2.96, "工业", ha="center", va="center", fontsize=8.2, color="#FFFFFF", zorder=6)
    ax.text(2027.2, 5.20, "净总排放", rotation=-34, ha="center", va="center", fontsize=8.0, color="#111111", zorder=6)
    ax.text(2023.8, 4.38, r"净 $\mathrm{CO_2}$", rotation=-34, ha="center", va="center", fontsize=7.9, color="#111111", zorder=6)
    _callout(ax, "建筑", (2034.8, 2.75), (2036.0, 4.78), fontsize=8.0)
    _callout(ax, "炼化", (2038.2, 2.15), (2040.5, 3.98), fontsize=8.0)
    ax.plot([2042.5, 2042.1, 2042.1, 2042.5], [2.15, 2.15, 2.78, 2.78], color="#222222", lw=0.75, zorder=7)
    ax.text(2046.2, 2.48, r"非$\mathrm{CO_2}$", ha="center", va="center", fontsize=7.9, color="#111111", zorder=6)
    ax.text(2042.8, -0.40, "造林汇", ha="center", va="center", fontsize=7.9, color="#FFFFFF", zorder=6)
    _callout(ax, "炼化负排", (2041.2, -0.96), (2035.5, -1.78), fontsize=7.8)
    _callout(ax, "电力负排", (2048.4, -1.42), (2045.2, -2.52), fontsize=7.8)

    # ================= Row 3: 细颗粒物排放 (PM2.5) =================
    for j in range(3):
        ax = axes[2, j]
        mat = r3_all[j]
        cum = np.vstack([np.zeros_like(x), np.cumsum(mat, axis=0)])
        for k in range(len(mat)):
            ax.fill_between(x, cum[k], cum[k + 1], color=c_r3[k], linewidth=0.0, zorder=2)

        ax.set_ylim(0, 1.5)
        ax.set_yticks([0.0, 0.5, 1.0, 1.5])
        ax.set_yticklabels(["0", "0.5", "1.0", "1.5"], fontsize=9.0, color="#1f2937")
        _style_ax(ax)
        ax.text(-0.22, 1.04, letters[2][j], transform=ax.transAxes, fontsize=13.5, fontweight="bold", color="#111827")

        if j == 0:
            ax.set_ylabel(r"细颗粒物排放 (区域)" + "\n" + r"($\mathrm{Mt\ yr^{-1}}$)", fontsize=9.8, labelpad=6, color="#111827")
        else:
            ax.set_ylabel(r"($\mathrm{Mt\ yr^{-1}}$)", fontsize=9.5, labelpad=4, color="#111827")

    # g: 基准情景
    ax = axes[2, 0]
    ax.text(2032.5, 0.20, "工业过程", ha="center", va="center", fontsize=9.0, color="#FFFFFF", zorder=6)
    ax.text(2031.5, 0.54, "工业能耗", ha="center", va="center", fontsize=9.0, color="#FFFFFF", zorder=6)
    ax.text(2028.0, 0.85, "建筑", ha="center", va="center", fontsize=9.0, color="#1f2937", zorder=6)
    ax.text(2025.0, 1.06, "交通", ha="center", va="center", fontsize=8.6, color="#1f2937", zorder=6)
    _callout(ax, "炼化", (2022.5, 1.24), (2024.0, 1.42), fontsize=8.1)
    _callout(ax, "其他", (2031.2, 1.19), (2033.0, 1.42), fontsize=8.1)
    _callout(ax, "电力", (2040.2, 1.30), (2042.8, 1.42), fontsize=8.1)

    # h: 净零 · 高碳移除
    ax = axes[2, 1]
    ax.text(2032.0, 0.18, "工业过程", ha="center", va="center", fontsize=9.0, color="#FFFFFF", zorder=6)
    ax.text(2031.0, 0.49, "工业能耗", ha="center", va="center", fontsize=9.0, color="#FFFFFF", zorder=6)
    ax.text(2028.0, 0.79, "建筑", ha="center", va="center", fontsize=9.0, color="#1f2937", zorder=6)
    ax.text(2024.5, 1.00, "交通", ha="center", va="center", fontsize=8.5, color="#1f2937", zorder=6)
    _callout(ax, "炼化", (2022.5, 1.16), (2023.0, 1.42), fontsize=7.9)
    _callout(ax, "电力", (2028.2, 1.17), (2029.2, 1.42), fontsize=7.9)
    _callout(ax, "其他", (2033.2, 1.08), (2034.2, 1.30), fontsize=7.9)
    _callout(ax, "生物质负排", (2041.2, 1.15), (2041.8, 1.42), fontsize=7.7)
    _callout(ax, "电力捕集", (2046.8, 0.99), (2046.8, 1.24), fontsize=7.7)

    # i: 净零 · 低碳移除
    ax = axes[2, 2]
    ax.text(2031.5, 0.16, "工业过程", ha="center", va="center", fontsize=9.0, color="#FFFFFF", zorder=6)
    ax.text(2030.5, 0.46, "工业能耗", ha="center", va="center", fontsize=9.0, color="#FFFFFF", zorder=6)
    ax.text(2027.0, 0.76, "建筑", ha="center", va="center", fontsize=9.0, color="#1f2937", zorder=6)
    ax.text(2024.2, 0.98, "交通", ha="center", va="center", fontsize=8.5, color="#1f2937", zorder=6)
    _callout(ax, "炼化", (2022.5, 1.15), (2023.2, 1.41), fontsize=7.9)
    _callout(ax, "电力", (2028.0, 1.12), (2030.5, 1.41), fontsize=7.9)
    _callout(ax, "其他", (2033.2, 1.02), (2035.8, 1.31), fontsize=7.9)
    _callout(ax, "电力捕集", (2040.5, 0.90), (2041.8, 1.24), fontsize=7.8)
    _callout(ax, "生物质负排", (2046.5, 0.74), (2046.5, 1.07), fontsize=7.8)

    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
