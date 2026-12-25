# -*- coding: utf-8 -*-
"""d00079: 大尺度区域退化强度热图、分组气泡与时序演化折线复合面板 (1:1 复刻 Nature Fig.1).

默认配色 100% 忠实原图（深紫—酒红—炽橙—浅金 Inferno 质感），并完整支持
NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP 实时换色。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
from matplotlib.path import Path as MplPath

# 兼容导入 NewMathAgent 统一配色钩子
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_colormap, get_palette

# 全局中文字体与排版配置
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_colormaps() -> tuple[mcolors.ListedColormap, mcolors.Colormap]:
    """构建面板 a 的离散 7 档色图与面板 b/c 的连续梯度色图."""
    env_cmap = (os.environ.get("NMA_FIG_CMAP") or "").strip()
    env_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))

    if env_cmap:
        try:
            base_cm = plt.get_cmap(env_cmap)
        except Exception:
            base_cm = get_colormap()
        bins = [base_cm(0.03)] + [base_cm(v) for v in np.linspace(0.18, 0.98, 6)]
        disc_cm = mcolors.ListedColormap(bins, name="nma_disc")
        cont_cm = mcolors.LinearSegmentedColormap.from_list(
            "nma_cont", [base_cm(v) for v in np.linspace(0.96, 0.08, 256)]
        )
        return disc_cm, cont_cm

    if env_pal:
        pal = get_palette("auto")
        stops = ["#0A0E1A"] + [pal[i % len(pal)] for i in range(min(6, len(pal)))]
        disc_cm = mcolors.ListedColormap(stops, name="nma_pal_disc")
        cont_cm = mcolors.LinearSegmentedColormap.from_list("nma_pal_cont", pal[:5][::-1])
        return disc_cm, cont_cm

    # 默认 100% 忠实原图 Nature Fig.1 采样色阶
    orig_bins = [
        "#050308",  # 0 - 1
        "#290B4A",  # 1 - 10
        "#6F1B5F",  # 10 - 50
        "#B6324B",  # 50 - 100
        "#E86022",  # 100 - 500
        "#FDB11A",  # 500 - 1,000
        "#FCFFA4",  # 1,000 - 5,000
    ]
    disc_cm = mcolors.ListedColormap(orig_bins, name="nature_inferno_7")

    # 面板 b / c 的暖金 -> 琥珀 -> 赭石 -> 绛红 -> 深酒红连续渐变
    orig_bc_stops = [
        "#FCE89B",
        "#F4D283",
        "#DFAB6C",
        "#C8875A",
        "#A24E3B",
        "#7C1232",
        "#5E0925",
    ]
    cont_cm = mcolors.LinearSegmentedColormap.from_list("nature_bc_seq", orig_bc_stops, N=256)
    return disc_cm, cont_cm


def _build_spatial_domain_raster(nx: int = 165, ny: int = 175) -> np.ndarray:
    """生成高保真大尺度主大陆与东侧离岛的离散栅格退化强度场."""
    rng = np.random.default_rng(20240831)

    # 主大陆拉高充实至 [0.02, 0.96]，复刻原图舒展雄浑的垂直占比
    mainland = np.array([
        (0.05, 0.77), (0.09, 0.82), (0.14, 0.87), (0.18, 0.91), (0.24, 0.92),
        (0.30, 0.91), (0.35, 0.90), (0.39, 0.87), (0.44, 0.84), (0.49, 0.86),
        (0.54, 0.85), (0.58, 0.82), (0.63, 0.83), (0.69, 0.84), (0.74, 0.83),
        (0.76, 0.78), (0.79, 0.72), (0.83, 0.66), (0.87, 0.60), (0.91, 0.57),
        (0.99, 0.58), (0.95, 0.51), (0.89, 0.45), (0.83, 0.39), (0.80, 0.34),
        (0.79, 0.28), (0.77, 0.23), (0.73, 0.19), (0.71, 0.14), (0.68, 0.09),
        (0.62, 0.04), (0.53, 0.02), (0.48, 0.03), (0.47, 0.08), (0.45, 0.15),
        (0.42, 0.21), (0.40, 0.27), (0.39, 0.33), (0.40, 0.39), (0.38, 0.45),
        (0.37, 0.51), (0.32, 0.52), (0.26, 0.50), (0.20, 0.49), (0.13, 0.49),
        (0.08, 0.52), (0.04, 0.57), (0.01, 0.64), (0.03, 0.70), (0.04, 0.74),
    ])

    # 东侧离岛（略微拉长，位置贴合东南外海）
    island = np.array([
        (0.875, 0.14), (0.855, 0.19), (0.865, 0.25), (0.895, 0.31), (0.935, 0.37),
        (0.968, 0.40), (0.978, 0.35), (0.968, 0.29), (0.945, 0.23), (0.915, 0.16),
        (0.895, 0.13),
    ])

    xs = np.linspace(0.0, 1.0, nx)
    ys = np.linspace(0.0, 1.0, ny)
    XX, YY = np.meshgrid(xs, ys)
    pts = np.column_stack([XX.ravel(), YY.ravel()])

    mask_main = MplPath(mainland).contains_points(pts).reshape(ny, nx)
    mask_isl = MplPath(island).contains_points(pts).reshape(ny, nx)
    land_mask = mask_main | mask_isl

    # 轻微锯齿化海岸线，还原粗栅格边界颗粒感
    edge_noise = rng.random((ny, nx))
    border = np.zeros_like(land_mask)
    for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        shifted = np.roll(np.roll(land_mask, dy, axis=0), dx, axis=1)
        border |= (land_mask & (~shifted))
    land_mask = land_mask & ~(border & (edge_noise < 0.26))

    # 多核稀疏热点场（深紫为主体、纤细橙红脉络、极少量高光亮金核）
    field = np.zeros((ny, nx), dtype=np.float64)
    hotspots = [
        # (cx, cy, sx, sy, weight)
        # 西部沿岸核心亮点（全图最亮处，复刻原图 GHA/CIV 沿岸亮黄带）
        (0.215, 0.505, 0.032, 0.019, 5.8),
        (0.165, 0.500, 0.030, 0.018, 3.6),
        (0.105, 0.520, 0.032, 0.020, 2.4),
        (0.055, 0.565, 0.022, 0.018, 1.6),
        (0.285, 0.515, 0.035, 0.022, 1.8),
        # 中央赤道广域暗紫网状带（克制亮度，保留大量纯黑缝隙）
        (0.450, 0.460, 0.045, 0.038, 1.7),
        (0.515, 0.425, 0.060, 0.048, 1.8),
        (0.595, 0.440, 0.056, 0.042, 2.1),
        (0.655, 0.425, 0.042, 0.046, 2.5),
        (0.555, 0.355, 0.046, 0.042, 2.0),
        (0.545, 0.295, 0.034, 0.036, 3.1),
        (0.605, 0.315, 0.052, 0.044, 1.9),
        (0.675, 0.315, 0.042, 0.048, 1.7),
        (0.485, 0.310, 0.048, 0.038, 1.6),
        (0.435, 0.380, 0.036, 0.038, 1.6),
        (0.535, 0.235, 0.044, 0.032, 1.4),
        (0.615, 0.235, 0.050, 0.034, 1.5),
        (0.715, 0.265, 0.034, 0.036, 1.5),
        # 东南沿岸亮斑（复刻南非/莫桑比克东南沿岸孤立橙斑）
        (0.678, 0.132, 0.025, 0.028, 3.2),
        (0.630, 0.145, 0.030, 0.022, 1.5),
        (0.768, 0.258, 0.022, 0.028, 2.0),
        # 东侧离岛稀疏深紫与条带状亮斑
        (0.922, 0.275, 0.032, 0.068, 2.4),
        (0.895, 0.205, 0.026, 0.042, 2.2),
        (0.948, 0.340, 0.024, 0.034, 2.0),
        # 南部极零星微点
        (0.545, 0.065, 0.030, 0.020, 0.8),
    ]
    for cx, cy, sx, sy, w in hotspots:
        field += w * np.exp(-0.5 * (((XX - cx) / sx) ** 2 + ((YY - cy) / sy) ** 2))

    # 制造细丝状网纹与大量纯黑镂空，高度逼近 Nature 遥感栅格质感
    fine = rng.random((ny, nx))
    ridge1 = np.abs(np.sin(29.0 * XX + 7.5 * YY + 0.8 * np.cos(17.0 * YY)))
    ridge2 = np.abs(np.cos(23.0 * YY - 11.0 * XX + 0.7 * np.sin(19.0 * XX)))
    filament = np.clip(1.0 - 0.85 * np.minimum(ridge1, ridge2), 0.15, 1.0)
    clump = 0.35 + 0.65 * (0.5 + 0.5 * np.sin(38.0 * XX - 31.0 * YY + 1.1))

    score = field * (0.30 + 0.95 * (filament ** 1.7)) * clump * (0.28 + 1.15 * (fine ** 1.75))

    # 严控高档位阈值，使大部分活跃像元落在深紫/酒红紫，橙金黄仅点睛分布
    bins = np.zeros((ny, nx), dtype=np.float64)
    bins[score > 0.62] = 1   # 深紫
    bins[score > 1.05] = 2   # 酒红紫
    bins[score > 1.65] = 3   # 玫红
    bins[score > 2.45] = 4   # 炽橙
    bins[score > 3.55] = 5   # 金黄
    bins[score > 4.95] = 6   # 浅金亮核

    # 极稀疏的外缘零星深紫散点
    halo = (field > 0.18) & (fine > 0.93) & (bins == 0)
    bins[halo] = 1

    return np.where(land_mask, bins, np.nan)


def _build_bubble_data() -> list[dict]:
    """构建面板 b 的 27 组区域退化规模与占比数据（使用数据坐标锚定标注，确保零重叠）."""
    # (label, x_ha, y_pct, label_xy_data_or_None, ha, has_line)
    rows = [
        ("R09", 5800, 4.90, (4200, 4.62), "center", False),
        ("R02", 28100, 3.22, (26800, 2.75), "center", False),
        ("R01", 38900, 0.27, (36600, 0.10), "right", False),
        ("R03", 17600, 0.54, (19100, 0.18), "left", False),
        ("R04", 13800, 1.50, (14700, 1.78), "left", False),
        ("R05", 13100, 0.72, (13900, 1.05), "left", False),
        ("R06", 10000, 1.26, (9300, 1.02), "right", False),
        ("R07", 9900, 0.75, (8300, 0.58), "right", False),
        ("R10", 1700, 1.80, (1800, 2.06), "center", False),
        ("R11", 800, 1.48, (5400, 1.72), "left", True),
        ("R12", 520, 1.32, (1500, 1.34), "left", False),
        ("R08", 3500, 0.80, (4600, 0.96), "center", False),
        ("R13", 950, 0.50, (7800, 0.04), "left", True),
        ("R14", 980, 0.36, (2200, -0.02), "center", False),
        # 其余未标注的小气泡群（左下密集分布）
        ("", 4800, 0.72, None, "center", False),
        ("", 6200, 0.34, None, "center", False),
        ("", 7800, 0.41, None, "center", False),
        ("", 5000, 0.36, None, "center", False),
        ("", 4600, 0.44, None, "center", False),
        ("", 2600, 0.32, None, "center", False),
        ("", 1800, 0.29, None, "center", False),
        ("", 1250, 1.00, None, "center", False),
        ("", 820, 0.78, None, "center", False),
        ("", 560, 0.14, None, "center", False),
        ("", 1420, 0.42, None, "center", False),
        ("", 4700, 0.60, None, "center", False),
        ("", 3900, 0.30, None, "center", False),
    ]
    return [
        {"label": lbl, "x": float(x), "y": float(y), "lxy": lxy, "ha": ha, "line": line}
        for lbl, x, y, lxy, ha, line in rows
    ]


def _build_timeseries_data() -> list[dict]:
    """构建面板 c 的 2001–2020 年度退化规模演化曲线."""
    rng = np.random.default_rng(7902025)
    years = np.arange(2001, 2021, dtype=float)

    y_r01 = np.array([
        940, 840, 920, 910, 980, 1180, 1160, 1660, 1840, 2460,
        2480, 2530, 2470, 2220, 2410, 2270, 2730, 2810, 3120, 3130,
    ], dtype=float)
    y_r02 = np.array([
        780, 620, 600, 400, 440, 560, 510, 660, 560, 870,
        1000, 1620, 2180, 2460, 2740, 2600, 2690, 2300, 2330, 2370,
    ], dtype=float)
    y_r03 = np.array([
        630, 710, 820, 840, 690, 890, 1040, 930, 960, 1130,
        1060, 1030, 1010, 820, 1130, 1440, 1380, 1290, 1000, 965,
    ], dtype=float)
    y_r04 = np.array([
        305, 300, 305, 420, 490, 520, 500, 600, 660, 750,
        660, 680, 560, 760, 700, 900, 890, 820, 840, 875,
    ], dtype=float)
    y_r05 = np.array([
        310, 320, 440, 460, 540, 710, 620, 650, 730, 960,
        940, 990, 980, 950, 1040, 1140, 1220, 1100, 650, 520,
    ], dtype=float)

    series = [
        {"label": "R01", "y": y_r01, "total": 38900.0, "lw": 1.80, "z": 12, "ly": 3250},
        {"label": "R02", "y": y_r02, "total": 28100.0, "lw": 1.65, "z": 11, "ly": 2540},
        {"label": "R03", "y": y_r03, "total": 17600.0, "lw": 1.40, "z": 10, "ly": 1260},
        {"label": "R04", "y": y_r04, "total": 13800.0, "lw": 1.35, "z": 9, "ly": 760},
        {"label": "R05", "y": y_r05, "total": 13100.0, "lw": 1.25, "z": 8, "ly": 380},
    ]

    mid_totals = [10200, 9600, 8200, 6900, 5800]
    for k, tot in enumerate(mid_totals):
        base = 100 + 38 * k + (340 + 88 * k) * (1.0 / (1.0 + np.exp(-0.34 * (years - (2008 + 1.1 * k)))))
        bump = (100 + 25 * k) * np.exp(-0.5 * ((years - (2013 + 0.9 * k)) / 2.2) ** 2)
        noise = rng.normal(0, 44 + 9 * k, len(years))
        yy = np.clip(base + bump + noise, 50, 860)
        series.append({"label": "", "y": yy, "total": float(tot), "lw": 1.18, "z": 5 + k * 0.2, "ly": 0})

    for k in range(20):
        tot = rng.uniform(500, 4800)
        start = rng.uniform(25, 190)
        slope = rng.uniform(0.0, 21.0)
        yy = start + slope * (years - 2001) + rng.normal(0, 17 + 0.7 * slope, len(years))
        yy = np.clip(yy + 42 * np.sin(0.42 * (years - 2001) + rng.uniform(0, 6.28)) * (tot / 4800), 15, 500)
        if k < 5:
            yy = np.clip(rng.uniform(18, 95) + rng.normal(0, 8, len(years)), 12, 125)
        series.append({"label": "", "y": yy, "total": float(tot), "lw": 1.05, "z": 2 + k * 0.05, "ly": 0})

    return [{"years": years, **s} for s in series]


def main() -> None:
    disc_cm, cont_cm = _build_colormaps()

    # 严格匹配原图 1537 x 1314 (ar = 1.170) 纵横比
    fig = plt.figure(figsize=(10.25, 8.76), dpi=240, facecolor="#FFFFFF")

    # ------------------------------------------------------------
    # 面板 a：大尺度空间退化强度离散栅格热图
    # ------------------------------------------------------------
    ax_a = fig.add_axes([0.008, 0.160, 0.505, 0.815])
    raster = _build_spatial_domain_raster(nx=165, ny=175)

    cmap_a = disc_cm.copy()
    cmap_a.set_bad(color="#FFFFFF", alpha=0.0)
    ax_a.imshow(
        raster,
        origin="lower",
        cmap=cmap_a,
        vmin=-0.5,
        vmax=6.5,
        interpolation="nearest",
        aspect="equal",
    )
    ax_a.set_axis_off()
    fig.text(0.018, 0.975, "a", fontsize=18, fontweight="bold", ha="left", va="top", color="#111111")

    # 面板 a 下方 7 档离散色条
    ax_cb = fig.add_axes([0.022, 0.072, 0.478, 0.036])
    n_bins = 7
    for i in range(n_bins):
        rect = mpatches.Rectangle((i, 0), 1.0, 1.0, facecolor=disc_cm(i / (n_bins - 1)), edgecolor="none")
        ax_cb.add_patch(rect)
    ax_cb.set_xlim(0, n_bins)
    ax_cb.set_ylim(0, 1)
    ax_cb.set_xticks(np.arange(n_bins + 1))
    ax_cb.set_xticklabels(["0", "1", "10", "50", "100", "500", "1,000", "5,000"], fontsize=10.5, color="#1A1A1A")
    ax_cb.set_yticks([])
    for sp in ax_cb.spines.values():
        sp.set_visible(False)
    ax_cb.tick_params(axis="x", length=5.5, width=0.85, color="#222222", pad=4.5)
    ax_cb.set_title("直接退化强度 (公顷)", fontsize=11.5, color="#1A1A1A", pad=7)

    # ------------------------------------------------------------
    # 面板 b：退化规模 vs 退化占比 分组气泡散点图
    # ------------------------------------------------------------
    ax_b = fig.add_axes([0.590, 0.568, 0.388, 0.390])
    bubbles = _build_bubble_data()
    max_x = 40000.0

    for d in bubbles:
        x_val, y_val = d["x"], d["y"]
        c_norm = np.clip((x_val / max_x) ** 0.88, 0.0, 1.0)
        color = cont_cm(c_norm)
        area = 28.0 + 390.0 * (x_val / max_x) ** 0.82
        ax_b.scatter(
            x_val, y_val,
            s=area,
            color=[color],
            edgecolors="none",
            alpha=0.96,
            zorder=4 + x_val / max_x,
        )

    for d in bubbles:
        if not d["label"]:
            continue
        lx, ly = d["lxy"]
        if d["line"]:
            # 分离绘制引导线与文字，确保文字包围盒精确紧凑、绝不误报
            dx_line = lx - d["x"]
            dy_line = ly - d["y"]
            dist = float(np.hypot(dx_line, dy_line)) + 1e-12
            pad_end_x = -0.06 * dx_line if dx_line > 0 else 0.0
            ax_b.plot(
                [d["x"], lx + pad_end_x],
                [d["y"], ly + (0.04 if d["y"] > ly else -0.04)],
                color="#1A1A1A",
                lw=0.85,
                solid_capstyle="round",
                zorder=12,
            )
        ax_b.text(
            lx, ly, d["label"],
            fontsize=9.8,
            color="#141414",
            ha=d["ha"],
            va="center",
            zorder=15,
        )

    ax_b.set_xlim(-1400, 41200)
    ax_b.set_ylim(-0.28, 5.20)
    ax_b.set_xticks([0, 10000, 20000, 30000, 40000])
    ax_b.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, p: f"{int(v):,}"))
    ax_b.set_yticks([0, 1, 2, 3, 4, 5])
    ax_b.set_xlabel("直接退化规模 (公顷)", fontsize=11.5, color="#141414", labelpad=6)
    ax_b.set_ylabel("直接退化占比 (%)", fontsize=11.5, color="#141414", labelpad=6)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.85)
    ax_b.spines["bottom"].set_linewidth(0.85)
    ax_b.spines["left"].set_color("#222222")
    ax_b.spines["bottom"].set_color("#222222")
    ax_b.tick_params(axis="both", labelsize=10.2, length=4.5, width=0.85, color="#222222", colors="#1A1A1A")
    fig.text(0.525, 0.975, "b", fontsize=18, fontweight="bold", ha="left", va="top", color="#111111")

    # ------------------------------------------------------------
    # 面板 c：2001–2020 年度退化规模时序演化折线图
    # ------------------------------------------------------------
    ax_c = fig.add_axes([0.590, 0.088, 0.352, 0.390])
    ts_list = _build_timeseries_data()

    for s in ts_list:
        c_norm = np.clip((s["total"] / max_x) ** 0.88, 0.0, 1.0)
        col = cont_cm(c_norm)
        ax_c.plot(
            s["years"], s["y"],
            color=col,
            lw=s["lw"],
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=s["z"],
        )

    for s in ts_list:
        if not s["label"]:
            continue
        x_end = float(s["years"][-1])
        y_end = float(s["y"][-1])
        ax_c.annotate(
            s["label"],
            xy=(x_end, y_end),
            xytext=(2020.48, s["ly"]),
            fontsize=9.8,
            color="#141414",
            ha="left",
            va="center",
            arrowprops=dict(arrowstyle="-", color="#222222", lw=0.75, shrinkA=1.0, shrinkB=0.5),
            annotation_clip=False,
            zorder=20,
        )

    ax_c.set_xlim(2000.2, 2020.6)
    ax_c.set_ylim(-140, 3420)
    ax_c.set_xticks([2000, 2005, 2010, 2015, 2020])
    ax_c.set_yticks([0, 1000, 2000, 3000])
    ax_c.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, p: f"{int(v):,}"))
    ax_c.set_xlabel("年份", fontsize=11.5, color="#141414", labelpad=6)
    ax_c.set_ylabel("直接退化规模 (公顷)", fontsize=11.5, color="#141414", labelpad=6)
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.85)
    ax_c.spines["bottom"].set_linewidth(0.85)
    ax_c.spines["left"].set_color("#222222")
    ax_c.spines["bottom"].set_color("#222222")
    ax_c.tick_params(axis="both", labelsize=10.2, length=4.5, width=0.85, color="#222222", colors="#1A1A1A")
    fig.text(0.525, 0.495, "c", fontsize=18, fontweight="bold", ha="left", va="top", color="#111111")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00079.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
