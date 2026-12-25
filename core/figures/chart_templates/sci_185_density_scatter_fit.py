# -*- coding: utf-8 -*-
"""d00185: 四面板六边形分箱密度热图与分段样条回归曲线对照面板（1:1 复刻）.

参考风格：Nat Ment Health 四面板六边形密度分段线性回归图
脱敏说明：所有术语转为通用系统/信号响应与特征偏移维度指标，无生物医学/临床专词。
换色契约：
- 默认严格还原原图烟紫灰单色阶（#EDE9EC -> #413B40）与浅藕紫注释框（#C6A4C3）。
- 当环境变量 NMA_FIG_CMAP 非空时，使用 plt.get_cmap(NMA_FIG_CMAP) 实时替换连续色阶；
  当 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS 非空时，同步联动注释框与回归置信带配色。
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import FancyBboxPatch

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# 原图采样烟紫灰单色阶（从稀疏浅灰紫到高密深烟紫炭）
_DEFAULT_HEX_COLORS = [
    "#EFEBEE",
    "#DFD7DE",
    "#C9BCC7",
    "#B3A5B1",
    "#9A8D98",
    "#827580",
    "#695C66",
    "#4B4249",
]
_DEFAULT_BOX_COLOR = "#C6A2C3"
_DEFAULT_BAND_COLOR = "#B8A4B7"
_DEFAULT_LINE_COLOR = "#0B0B0B"


def _resolve_theme():
    """解析默认原图色板或环境变量触发的实时换色方案。"""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    recolor_active = bool(cmap_env or pal_env or custom_env)
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    elif recolor_active:
        pal = get_palette("auto")
        cmap = LinearSegmentedColormap.from_list("nma_recolor", pal[:6], N=256)
    else:
        cmap = LinearSegmentedColormap.from_list(
            "mauve_grey_seq", _DEFAULT_HEX_COLORS, N=256
        )

    if recolor_active:
        pal = get_palette("auto")
        box_color = pal[1] if len(pal) > 1 else cmap(0.32)
        band_color = pal[0] if len(pal) > 0 else cmap(0.55)
        line_color = "#111111"
        box_alpha = 0.58
    else:
        box_color = _DEFAULT_BOX_COLOR
        band_color = _DEFAULT_BAND_COLOR
        line_color = _DEFAULT_LINE_COLOR
        box_alpha = 0.96

    return cmap, box_color, band_color, line_color, box_alpha


def _generate_panel_samples(cfg, rng):
    """合成具有离散对数分层特征与偏态 x 衰减分布的观测样本。

    y = ln(count + 1)，其中 count 为非负整数，因此低 y 处自然形成
    y = 0, 0.69, 1.10, 1.39, 1.61... 的离散水平六边形条带，
    高 y 处连续汇集成云团，忠实再现原图的真实统计质感。
    """
    n_main = cfg["n_main"]
    n_zero = cfg["n_zero"]
    n_low = cfg["n_low"]
    x_shape = cfg["x_shape"]
    x_scale = cfg["x_scale"]
    x_max = cfg["x_max"]

    # 主连续分布云团（左密右稀偏态 Gamma 分布）
    x_raw = rng.gamma(shape=x_shape, scale=x_scale, size=int(n_main * 1.18))
    x_main = x_raw[(x_raw >= 0.35) & (x_raw <= x_max)][:n_main]
    # y_count 对数均值随 x 略微上抬并带适度离散度（无硬顶截断，形成自然羽化上缘）
    mu_log = (
        cfg["cloud_y0"]
        + cfg["cloud_slope"] * x_main
        + cfg["cloud_quad"] * (x_main ** 2)
    )
    sigma_log = cfg["cloud_sigma"] + cfg["cloud_sigma_x"] * np.minimum(x_main, 16.0)
    log_val = rng.normal(loc=mu_log, scale=sigma_log)
    counts_main = np.maximum(np.round(np.exp(log_val) - 1.0), 1.0)
    # 自然剔除极少数超界值，避免在顶部堆积形成平齐假天花板
    counts_main = counts_main[counts_main <= cfg["max_count"]]
    x_main = x_main[: len(counts_main)]
    y_main = np.log(counts_main + 1.0)

    # 低整数稀疏尾部分布（k = 1, 2, 3, 4 -> y ≈ 0.69, 1.10, 1.39, 1.61）
    x_low = rng.gamma(shape=1.45, scale=cfg["low_x_scale"], size=int(n_low * 1.2))
    x_low = x_low[(x_low >= 0.45) & (x_low <= cfg["low_x_max"])][:n_low]
    k_low = rng.choice([1, 2, 3], size=len(x_low), p=cfg["low_p"])
    y_low = np.log(k_low + 1.0)

    # y = 0 底部离散基准带（count = 0）
    x_zero = rng.gamma(shape=1.55, scale=cfg["zero_x_scale"], size=int(n_zero * 1.25))
    x_zero = x_zero[(x_zero >= 0.55) & (x_zero <= cfg["zero_x_max"])][:n_zero]
    if cfg.get("zero_gap"):
        g0, g1 = cfg["zero_gap"]
        keep = ~((x_zero > g0) & (x_zero < g1))
        x_zero = x_zero[keep]
    y_zero = np.zeros_like(x_zero)

    # 额外右侧高频稀散点，匹配右上边缘极浅色孤立六边形
    n_tail = cfg.get("n_tail", 0)
    if n_tail > 0:
        x_tail = rng.uniform(cfg["tail_x"][0], cfg["tail_x"][1], size=n_tail)
        y_tail = rng.normal(cfg["tail_y"][0], cfg["tail_y"][1], size=n_tail)
        y_tail = np.clip(y_tail, 1.8, 3.85)
    else:
        x_tail = np.array([])
        y_tail = np.array([])

    x_all = np.concatenate([x_main, x_low, x_zero, x_tail])
    y_all = np.concatenate([y_main, y_low, y_zero, y_tail])
    return x_all, y_all


def _draw_regular_hexbin(
    ax, x, y, x_lim, y_lim, fig_w, fig_h, ax_rect, cmap, n_cols=23, gap_ratio=0.80
):
    """在屏幕像素空间绘制严格正六边形平顶分箱，带均匀纯白间隙。"""
    ax_w_in = ax_rect[2] * fig_w
    ax_h_in = ax_rect[3] * fig_h
    x_span = x_lim[1] - x_lim[0]
    y_span = y_lim[1] - y_lim[0]

    # 屏幕英寸空间中平顶正六边形的几何参数
    dx_in = ax_w_in / float(n_cols)
    r_in = dx_in / 1.5
    dy_in = np.sqrt(3.0) * r_in

    # 转换为数据单位
    sx = ax_w_in / x_span  # inches per x-unit
    sy = ax_h_in / y_span  # inches per y-unit

    # 映射数据点到英寸坐标（以轴左下角为原点）
    px = (x - x_lim[0]) * sx
    py = (y - y_lim[0]) * sy

    # 对应到最近六边形网格中心（两套错位矩形子格取最近）
    c1 = np.round(px / (2.0 * dx_in)) * 2.0 * dx_in
    r1 = np.round(py / dy_in) * dy_in
    d1 = (px - c1) ** 2 + (py - r1) ** 2

    c2 = (np.round((px - dx_in) / (2.0 * dx_in)) * 2.0 + 1.0) * dx_in
    r2 = (np.round((py - 0.5 * dy_in) / dy_in) + 0.5) * dy_in
    d2 = (px - c2) ** 2 + (py - r2) ** 2

    use_first = d1 <= d2
    cx_in = np.where(use_first, c1, c2)
    cy_in = np.where(use_first, r1, r2)

    # 量化为整数格索引进行聚合计数
    col_idx = np.round(cx_in / dx_in).astype(int)
    row_idx = np.round(cy_in / (0.5 * dy_in)).astype(int)

    bins = {}
    for ci, ri in zip(col_idx, row_idx):
        key = (ci, ri)
        bins[key] = bins.get(key, 0) + 1

    # 仅保留位于可视范围内且 count >= 1 的六边形
    angles = np.deg2rad([0, 60, 120, 180, 240, 300])
    r_draw = r_in * gap_ratio
    vx_off = (r_draw * np.cos(angles)) / sx
    vy_off = (r_draw * np.sin(angles)) / sy

    verts = []
    counts = []
    for (ci, ri), cnt in bins.items():
        cx_data = x_lim[0] + (ci * dx_in) / sx
        cy_data = y_lim[0] + (ri * 0.5 * dy_in) / sy
        if cx_data < x_lim[0] + 0.1 or cx_data > x_lim[1] - 0.2:
            continue
        if cy_data < -0.25 or cy_data > y_lim[1] - 0.1:
            continue
        verts.append(np.column_stack([cx_data + vx_off, cy_data + vy_off]))
        counts.append(cnt)

    counts = np.asarray(counts, dtype=float)
    # 按对数计数映射烟紫灰单色阶；略降高密饱和阈值使云团内部层次分明且左侧沉稳深紫
    log_c = np.log1p(counts)
    vmin = np.log1p(1.0) * 0.55
    vmax = np.percentile(log_c, 95.0)
    norm = Normalize(vmin=vmin, vmax=vmax, clip=True)
    facecolors = cmap(norm(log_c))

    coll = PolyCollection(
        verts,
        facecolors=facecolors,
        edgecolors="none",
        linewidths=0.0,
        antialiased=True,
        zorder=2,
    )
    ax.add_collection(coll)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, box_color, band_color, line_color, box_alpha = _resolve_theme()

    # 严格贴近原图 1056×1050 (ar ≈ 1.006)
    fig_w, fig_h = 8.0, 7.95
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=240, facecolor="#FFFFFF")

    # 精确手动定位四面板坐标矩形 [left, bottom, width, height]
    # 保证四周留白匀称、共享坐标轴与标题空间充裕且零重叠
    x0, w = 0.088, 0.432
    y0, h = 0.084, 0.378
    xgap, ygap = 0.036, 0.090
    panel_rects = [
        [x0, y0 + h + ygap, w, h],           # 左上
        [x0 + w + xgap, y0 + h + ygap, w, h],  # 右上
        [x0, y0, w, h],                       # 左下
        [x0 + w + xgap, y0, w, h],            # 右下
    ]

    x_lim = (-0.95, 23.15)
    y_lim = (-0.68, 4.30)

    panels = [
        {
            "title": "外向响应关于\n调控偏移指标",
            "seed": 202601,
            "n_main": 6200,
            "n_zero": 210,
            "n_low": 340,
            "x_shape": 1.62,
            "x_scale": 3.45,
            "x_max": 20.0,
            "cloud_y0": 2.26,
            "cloud_slope": 0.082,
            "cloud_quad": -0.0014,
            "cloud_sigma": 0.62,
            "cloud_sigma_x": 0.002,
            "max_count": 50,
            "low_x_scale": 3.4,
            "low_x_max": 16.0,
            "low_p": [0.36, 0.34, 0.30],
            "zero_x_scale": 2.8,
            "zero_x_max": 14.2,
            "n_tail": 140,
            "tail_x": (12.8, 19.6),
            "tail_y": (3.25, 0.32),
            "seg": [(0.0, 0.28), (1.35, 1.32), (20.0, 4.00)],
            "band_hw": (0.042, 0.028, 0.064),
            "label": "$B_1$ = 0.76 (113%)\n$B_2$ = 0.15 (16%)",
            "show_y": True,
            "show_x": False,
        },
        {
            "title": "外向响应关于\n表征偏移指标",
            "seed": 202602,
            "n_main": 5800,
            "n_zero": 160,
            "n_low": 250,
            "x_shape": 1.50,
            "x_scale": 2.55,
            "x_max": 18.0,
            "cloud_y0": 2.40,
            "cloud_slope": 0.064,
            "cloud_quad": -0.0012,
            "cloud_sigma": 0.60,
            "cloud_sigma_x": 0.002,
            "max_count": 44,
            "low_x_scale": 2.3,
            "low_x_max": 10.5,
            "low_p": [0.34, 0.36, 0.30],
            "zero_x_scale": 1.9,
            "zero_x_max": 10.0,
            "n_tail": 95,
            "tail_x": (10.5, 17.5),
            "tail_y": (3.20, 0.34),
            "seg": [(0.78, -0.44), (1.55, -0.06), (22.0, 2.90)],
            "band_hw": (0.040, 0.026, 0.060),
            "label": "$B_1$ = 0.52 (68%)\n$B_2$ = 0.15 (16%)",
            "show_y": False,
            "show_x": False,
        },
        {
            "title": "内向响应关于\n调控偏移指标",
            "seed": 202603,
            "n_main": 6000,
            "n_zero": 190,
            "n_low": 300,
            "x_shape": 1.62,
            "x_scale": 3.25,
            "x_max": 19.6,
            "cloud_y0": 2.42,
            "cloud_slope": 0.048,
            "cloud_quad": -0.0011,
            "cloud_sigma": 0.60,
            "cloud_sigma_x": 0.002,
            "max_count": 44,
            "low_x_scale": 3.1,
            "low_x_max": 14.5,
            "low_p": [0.36, 0.34, 0.30],
            "zero_x_scale": 2.6,
            "zero_x_max": 15.2,
            "zero_gap": (10.2, 12.2),
            "n_tail": 110,
            "tail_x": (12.2, 19.5),
            "tail_y": (2.98, 0.32),
            "seg": [(0.0, 0.52), (3.85, 1.50), (22.0, 2.58)],
            "band_hw": (0.040, 0.026, 0.058),
            "label": "$B_1$ = 0.25 (28%)\n$B_2$ = 0.11 (11%)",
            "show_y": True,
            "show_x": True,
        },
        {
            "title": "内向响应关于\n表征偏移指标",
            "seed": 202604,
            "n_main": 5600,
            "n_zero": 120,
            "n_low": 220,
            "x_shape": 1.48,
            "x_scale": 2.48,
            "x_max": 17.6,
            "cloud_y0": 2.42,
            "cloud_slope": 0.050,
            "cloud_quad": -0.0012,
            "cloud_sigma": 0.58,
            "cloud_sigma_x": 0.002,
            "max_count": 40,
            "low_x_scale": 2.2,
            "low_x_max": 10.2,
            "low_p": [0.35, 0.35, 0.30],
            "zero_x_scale": 1.7,
            "zero_x_max": 7.4,
            "n_tail": 80,
            "tail_x": (10.2, 17.2),
            "tail_y": (2.94, 0.36),
            "seg": [(0.55, -0.45), (5.20, 0.78), (22.0, 1.92)],
            "band_hw": (0.038, 0.026, 0.058),
            "label": "$B_1$ = 0.47 (59%)\n$B_2$ = 0.13 (14%)",
            "show_y": False,
            "show_x": True,
        },
    ]

    for rect, cfg in zip(panel_rects, panels):
        ax = fig.add_axes(rect, facecolor="#FFFFFF")
        rng = np.random.default_rng(cfg["seed"])
        x, y = _generate_panel_samples(cfg, rng)

        _draw_regular_hexbin(
            ax,
            x,
            y,
            x_lim,
            y_lim,
            fig_w,
            fig_h,
            rect,
            cmap=cmap,
            n_cols=23,
            gap_ratio=0.80,
        )

        # 分段样条回归曲线 + 极精致置信带
        (sx0, sy0), (sk, syk), (sx1, sy1) = cfg["seg"]
        hw0, hwk, hw1 = cfg["band_hw"]
        xs1 = np.linspace(sx0, sk, 40)
        ys1 = np.linspace(sy0, syk, 40)
        es1 = np.linspace(hw0, hwk, 40)

        xs2 = np.linspace(sk, sx1, 80)
        ys2 = np.linspace(syk, sy1, 80)
        es2 = np.linspace(hwk, hw1, 80)

        xs = np.concatenate([xs1, xs2[1:]])
        ys = np.concatenate([ys1, ys2[1:]])
        es = np.concatenate([es1, es2[1:]])

        ax.fill_between(
            xs,
            ys - es,
            ys + es,
            color=band_color,
            alpha=0.22,
            linewidth=0,
            zorder=3,
        )
        ax.plot(
            [sx0, sk, sx1],
            [sy0, syk, sy1],
            color=line_color,
            linewidth=2.55,
            solid_capstyle="butt",
            solid_joinstyle="round",
            zorder=4,
        )

        # 右下角参数注释框（藕紫纯色矩形，无描边，与原图严格一致）
        box_x, box_y, box_w, box_h = 13.95, -0.36, 8.45, 0.82
        patch = FancyBboxPatch(
            (box_x, box_y),
            box_w,
            box_h,
            boxstyle="square,pad=0.0",
            facecolor=box_color,
            edgecolor="none",
            alpha=box_alpha,
            zorder=5,
        )
        ax.add_patch(patch)
        ax.text(
            box_x + 0.42,
            box_y + box_h * 0.5,
            cfg["label"],
            ha="left",
            va="center",
            fontsize=11.3,
            color="#111111",
            linespacing=1.32,
            zorder=6,
        )

        # 标题（两行居中，清爽无拥挤）
        ax.set_title(
            cfg["title"],
            fontsize=13.2,
            fontweight="normal",
            color="#141414",
            pad=10,
            linespacing=1.22,
        )

        ax.set_xlim(x_lim)
        ax.set_ylim(y_lim)
        ax.set_xticks([0, 5, 10, 15, 20])
        ax.set_yticks([0, 1, 2, 3, 4])

        if cfg["show_x"]:
            ax.set_xticklabels(["0", "5", "10", "15", "20"], fontsize=11.5, color="#141414")
        else:
            ax.set_xticklabels([])

        if cfg["show_y"]:
            ax.set_yticklabels(["0", "1", "2", "3", "4"], fontsize=11.5, color="#141414")
        else:
            ax.set_yticklabels([])

        ax.tick_params(
            axis="both",
            which="major",
            direction="out",
            length=4.5,
            width=0.95,
            color="#1A1A1A",
            pad=5,
        )
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.95)
        ax.spines["bottom"].set_linewidth(0.95)
        ax.spines["left"].set_color("#1A1A1A")
        ax.spines["bottom"].set_color("#1A1A1A")

    # 共享外轴标签
    fig.text(
        0.025,
        y0 + h + ygap * 0.5,
        "Log(输入量)+1",
        rotation=90,
        ha="center",
        va="center",
        fontsize=13.0,
        color="#141414",
    )
    fig.text(
        x0 + w + xgap * 0.5,
        0.026,
        "响应指标 (DV)",
        ha="center",
        va="center",
        fontsize=13.0,
        color="#141414",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
