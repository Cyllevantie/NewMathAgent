"""1:1 像素级复刻模板 d00004 —— 多源监测队列分析流程与高密复合统计面板 (Cell Fig.1 同构).

依赖: numpy, scipy, matplotlib, PIL, core.figures.plot_utils
默认配色严格采样自原图，支持 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP 实时换色。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import (
    Circle,
    Ellipse,
    FancyArrowPatch,
    FancyBboxPatch,
    Polygon,
    Rectangle,
)
import numpy as np

# ---------------------------------------------------------------------------
# NewMathAgent 实时换色兼容接入
# ---------------------------------------------------------------------------
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    def get_palette(name: str = "auto", n: int | None = None):
        base = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4", "#91D1C2", "#DC0000"]
        return base[:n] if n else base

    def get_colormap(name: str = "viridis"):
        return plt.get_cmap(name)

# ---------------------------------------------------------------------------
# 字体与排版全局设置
# ---------------------------------------------------------------------------
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# 调色板系统（默认精确原图采样色；环境变量切换 NPG / 自定义主题）
# ---------------------------------------------------------------------------
_ORIG_CAT_14 = [
    "#F3B874",  # 1 异常工况 - 浅杏橙
    "#EE781C",  # 2 重载失稳 - 亮橙
    "#9ED684",  # 3 脉冲扰动 - 嫩草绿
    "#2F8F2F",  # 4 能耗代谢 - 森林绿
    "#F0BFB9",  # 5 状态漂移 - 浅粉
    "#DF3D2D",  # 6 控制回路 - 珊瑚红
    "#9A1515",  # 7 传感光学 - 深绯红
    "#BBD3E9",  # 8 循环回路 - 浅天蓝
    "#6FA1CF",  # 9 气动流体 - 钢蓝
    "#206DB1",  # 10 热交换系 - 深海蓝
    "#12508C",  # 11 表层磨损 - 藏青蓝
    "#B6B2D8",  # 12 结构振动 - 浅薰衣草
    "#7A6CA6",  # 13 润滑排液 - 紫灰
    "#4C3B78",  # 14 附加阶段 - 深紫
]

_ORIG_ACCENT = {
    "brick": "#C85633",
    "peach": "#EAA86E",
    "peach_light": "#F4CEB6",
    "blue": "#4081B6",
    "blue_frame": "#6C9AD0",
    "orange_frame": "#E68E61",
    "green": "#56954D",
    "grey_bg": "#F4F5F7",
    "grey_edge": "#BCC4C5",
    "grey_mid": "#999DA8",
    "grey_light": "#E4E6E8",
    "ink": "#182028",
    "subink": "#4A525D",
    "dark_maroon": "#5C1E1A",
    "red_ref": "#E03A2B",
    "venn_blue": "#DCE2EE",
    "venn_peach": "#F7E1CC",
    "venn_text_blue": "#1B5E9E",
    "venn_text_brick": "#A54326",
}


def _tint_hex(hex_col: str, factor: float) -> str:
    rgb = np.array(mcolors.to_rgb(hex_col), dtype=float)
    if factor >= 0:
        rgb = rgb + (1.0 - rgb) * min(factor, 1.0)
    else:
        rgb = rgb * max(0.0, 1.0 + factor)
    return mcolors.to_hex(np.clip(rgb, 0.0, 1.0))


def _resolve_theme():
    use_dynamic = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if not use_dynamic:
        cats = list(_ORIG_CAT_14)
        acc = dict(_ORIG_ACCENT)
        src_colors = ["#2F942F", "#F17A1C", "#206DB1"]
        cmap_enrich = mcolors.LinearSegmentedColormap.from_list(
            "orig_enrich", ["#D4DDE8", "#6C9AD0", "#205B94"]
        )
        cmap_tile = mcolors.LinearSegmentedColormap.from_list(
            "orig_tile", ["#F5E4D8", "#C87D64", "#8D3B2C", "#4D1512"]
        )
    else:
        pal = list(get_palette("auto") or [])
        if len(pal) < 4:
            pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4", "#91D1C2", "#DC0000"]
        cats = []
        for i in range(14):
            base = pal[i % len(pal)]
            shift = 0.25 if (i // len(pal)) == 0 else (-0.18 if (i // len(pal)) == 1 else 0.42)
            cats.append(_tint_hex(base, shift if i % 2 == 0 else -0.05))
        acc = dict(_ORIG_ACCENT)
        acc["brick"] = pal[0]
        acc["blue"] = pal[1 % len(pal)]
        acc["green"] = pal[2 % len(pal)]
        acc["blue_frame"] = pal[1 % len(pal)]
        acc["orange_frame"] = pal[0]
        acc["peach"] = _tint_hex(pal[0], 0.35)
        acc["peach_light"] = _tint_hex(pal[0], 0.65)
        acc["venn_blue"] = _tint_hex(pal[1 % len(pal)], 0.72)
        acc["venn_peach"] = _tint_hex(pal[0], 0.72)
        acc["venn_text_blue"] = _tint_hex(pal[1 % len(pal)], -0.25)
        acc["venn_text_brick"] = _tint_hex(pal[0], -0.25)
        acc["dark_maroon"] = _tint_hex(pal[0], -0.45)
        src_colors = [pal[2 % len(pal)], pal[0], pal[3 % len(pal)]]
        cmap_name = os.environ.get("NMA_FIG_CMAP")
        if cmap_name:
            try:
                cmap_enrich = plt.get_cmap(cmap_name)
                cmap_tile = plt.get_cmap(cmap_name)
            except Exception:
                cmap_enrich = get_colormap()
                cmap_tile = get_colormap()
        else:
            cmap_enrich = mcolors.LinearSegmentedColormap.from_list(
                "dyn_enrich", [_tint_hex(pal[1], 0.65), pal[1], _tint_hex(pal[1], -0.3)]
            )
            cmap_tile = mcolors.LinearSegmentedColormap.from_list(
                "dyn_tile", [_tint_hex(pal[0], 0.72), pal[0], _tint_hex(pal[0], -0.45)]
            )
    return cats, acc, src_colors, cmap_enrich, cmap_tile


# ---------------------------------------------------------------------------
# 通用术语表（凝练工程监测 / 数理建模通用术语）
# ---------------------------------------------------------------------------
CAT_NAMES_14 = [
    "异常工况", "重载失稳", "脉冲扰动", "能耗代谢",
    "状态漂移", "控制回路", "传感光学", "循环回路",
    "气动流体", "热交换系", "表层磨损", "结构振动",
    "润滑排液", "附加阶段",
]
CAT_NAMES_13 = CAT_NAMES_14[:13]
CAT_SHORT_13 = [
    "异常", "失稳", "扰动", "能耗", "漂移", "控制", "光学",
    "循环", "气动", "换热", "磨损", "振动", "排液",
]


def _synth_manhattan(rng: np.random.Generator, n_cats: int, peak_specs: list[tuple[int, float, float, int]]):
    xs_all, ys_all, cs_all = [], [], []
    width = 1.0
    gap = 0.04
    for c_idx in range(n_cats):
        x0 = c_idx * (width + gap)
        n_base = int(rng.integers(320, 480))
        bx = x0 + rng.uniform(0.015, width - 0.015, n_base)
        by = np.clip(rng.gamma(shape=1.45, scale=30.0, size=n_base), 1.0, 155.0)
        xs_all.append(bx)
        ys_all.append(by)
        cs_all.append(np.full(n_base, c_idx, dtype=int))
    for c_idx, rel_x, peak_h, n_pts in peak_specs:
        if c_idx >= n_cats:
            continue
        x0 = c_idx * (width + gap)
        px = np.clip(x0 + rng.normal(rel_x, 0.14, n_pts), x0 + 0.02, x0 + width - 0.02)
        t = rng.beta(1.55, 0.95, n_pts)
        py = 25.0 + t * (peak_h - 25.0)
        xs_all.append(px)
        ys_all.append(py)
        cs_all.append(np.full(n_pts, c_idx, dtype=int))
    return (
        np.concatenate(xs_all),
        np.concatenate(ys_all),
        np.concatenate(cs_all),
    )


def _draw_mini_manhattan(ax, rng, cats, n_cats: int, peak_heights: list[float]):
    ax.set_facecolor("#FFFFFF")
    for i, ph in enumerate(peak_heights[:n_cats]):
        x0 = i
        nb = 110
        bx = x0 + rng.uniform(0.04, 0.96, nb)
        by = np.clip(rng.gamma(1.35, 0.15 * ph, nb), 0.01, ph * 0.78)
        ax.scatter(bx, by, s=2.6, color=cats[i % len(cats)], linewidths=0, alpha=0.92, rasterized=True)
        npk = 38
        px = x0 + np.clip(rng.normal(0.5, 0.16, npk), 0.06, 0.94)
        py = rng.uniform(0.22 * ph, ph, npk)
        ax.scatter(px, py, s=3.2, color=cats[i % len(cats)], linewidths=0, alpha=0.96, rasterized=True)
    ax.set_xlim(-0.18, n_cats + 0.18)
    ax.set_ylim(0, max(peak_heights) * 1.12)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color("#2B313A")
        ax.spines[sp].set_linewidth(0.95)


def _map_broken_y(y: np.ndarray, brk_lo: float = 292.0, brk_hi: float = 307.0):
    out = np.asarray(y, dtype=float).copy()
    hi_mask = out > brk_lo
    out[hi_mask] = brk_hi + (out[hi_mask] - brk_lo) * 0.125
    return np.clip(out, 0.0, 336.0)


def _draw_broken_manhattan(ax, rng, cats, cat_names, peak_specs, top_labels, panel_title: str, acc: dict):
    n_cats = len(cat_names)
    xs, ys, cs = _synth_manhattan(rng, n_cats, peak_specs)
    ym = _map_broken_y(ys, 292.0, 307.0)

    for i in range(n_cats):
        if i % 2 == 1:
            ax.axvspan(i * 1.04 - 0.02, i * 1.04 + 1.02, color="#F8F9FB", zorder=0, lw=0)

    for i in range(n_cats):
        m = cs == i
        ax.scatter(
            xs[m], ym[m],
            s=10.5,
            color=cats[i],
            edgecolors="none",
            alpha=0.93,
            zorder=2,
            rasterized=True,
        )

    for (ci, rx, y_val, lbl, dx, dy, ha) in top_labels:
        px = ci * 1.04 + rx
        py = float(_map_broken_y(np.array([y_val]), 292.0, 307.0)[0])
        ax.scatter([px], [py], s=22.0, color=cats[ci], edgecolors="#182028", linewidths=0.5, zorder=4)
        tx, ty = px + dx, py + dy
        if abs(dx) > 0.18 or abs(dy) > 9.0:
            ax.plot([px, tx], [py, ty - (2.4 if dy > 0 else -2.4)], color="#64748B", lw=0.45, zorder=3)
        ax.text(
            tx, ty, lbl,
            fontsize=6.4,
            color=acc["ink"],
            ha=ha,
            va="center",
            zorder=5,
        )

    brk_y = 299.5
    ax.plot([-0.22, n_cats * 1.04 - 0.04], [brk_y, brk_y], color="#FFFFFF", lw=4.8, zorder=3, clip_on=False)
    for dy_off in (-3.2, 3.2):
        ax.plot([-0.34, -0.02], [brk_y + dy_off - 2.6, brk_y + dy_off + 2.6],
                color="#182028", lw=1.05, clip_on=False, zorder=6)

    centers = [i * 1.04 + 0.5 for i in range(n_cats)]
    ax.set_xticks(centers)
    ax.set_xticklabels(cat_names, rotation=32, ha="right", fontsize=7.6, color=acc["ink"])
    ax.set_yticks([0, 100, 200, 300])
    ax.set_yticklabels(["0", "100", "200", "300"], fontsize=8.0, color=acc["ink"])
    ax.set_ylabel(r"$-\log_{10}(P)$", fontsize=9.6, color=acc["ink"], labelpad=3)
    ax.set_xlim(-0.18, n_cats * 1.04 + 0.06)
    ax.set_ylim(0, 338)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color("#182028")
        ax.spines[sp].set_linewidth(1.0)
    ax.tick_params(axis="both", width=0.85, length=3.2, colors="#182028", pad=2)
    ax.text(-0.088, 1.028, panel_title, transform=ax.transAxes, fontsize=15.0, fontweight="bold", color="#0F172A")


# ---------------------------------------------------------------------------
# 主绘图函数
# ---------------------------------------------------------------------------
def build_figure() -> plt.Figure:
    rng = np.random.default_rng(4201)
    cats, acc, src_colors, cmap_enrich, cmap_tile = _resolve_theme()

    # 精确匹配原图 3113 × 4250 纵横比 (0.7325)
    fig = plt.figure(figsize=(13.18, 18.0), facecolor="#FFFFFF")

    # =======================================================================
    # PANEL A —— 顶层多源监测队列分析全流程示意图 (y: 0.728 ~ 0.986)
    # =======================================================================
    axA = fig.add_axes([0.018, 0.728, 0.964, 0.258])
    axA.set_xlim(0, 100)
    axA.set_ylim(0, 32)
    axA.axis("off")

    axA.text(0.35, 30.5, "A", fontsize=15.0, fontweight="bold", color="#0F172A", va="center")

    # 左侧大圆角主框
    axA.add_patch(FancyBboxPatch(
        (2.4, 2.7), 47.0, 26.5,
        boxstyle="round,pad=0.3,rounding_size=1.3",
        facecolor=acc["grey_bg"],
        edgecolor="#9AA2AC",
        linewidth=2.0,
        zorder=1,
    ))

    # 顶部标题与底部总样本说明
    axA.text(12.2, 30.35, "数据输入", fontsize=11.8, fontweight="bold", color="#0F172A", ha="center", va="center")
    axA.text(36.4, 30.35, "关联分析", fontsize=11.8, fontweight="bold", color="#0F172A", ha="center", va="center")
    axA.text(12.6, 1.05, "纵向监测队列", fontsize=12.0, fontweight="bold", color=acc["blue"], ha="center", va="center")
    axA.text(32.8, 1.05, "N = 53,026 采样个体", fontsize=11.8, fontweight="bold", color="#0F172A", ha="center", va="center")

    # 1) 多源特征簇 + 采样管矢量图标
    cluster_specs = [
        (6.4, 24.6, 1.08, acc["brick"]),
        (9.5, 25.2, 0.98, "#E0B446"),
        (8.8, 22.9, 0.92, "#76A865"),
        (11.6, 23.3, 0.95, "#9B7AB8"),
        (7.1, 21.8, 0.82, "#5A8DC2"),
    ]
    for cx, cy, cr, col in cluster_specs:
        axA.add_patch(Ellipse((cx, cy), cr * 2.05, cr * 1.45, angle=float(rng.uniform(-25, 25)),
                              facecolor=col, edgecolor="#FFFFFF", lw=0.75, alpha=0.93, zorder=3))
        axA.add_patch(Circle((cx + 0.24, cy + 0.14), cr * 0.28, facecolor=_tint_hex(col, 0.45), lw=0, zorder=4))
    axA.add_patch(FancyBboxPatch((17.3, 21.2), 1.6, 5.1, boxstyle="round,pad=0.05,rounding_size=0.45",
                                 facecolor="#FFFFFF", edgecolor="#64748B", lw=1.05, zorder=3))
    axA.add_patch(Rectangle((17.42, 21.45), 1.36, 2.85, facecolor=acc["brick"], lw=0, zorder=4))
    axA.add_patch(Rectangle((17.12, 26.15), 1.96, 0.65, facecolor=acc["blue"], edgecolor="#475569", lw=0.7, zorder=5))
    axA.add_patch(FancyArrowPatch((10.5, 26.6), (17.2, 26.9), connectionstyle="arc3,rad=-0.28",
                                  arrowstyle="-|>,head_length=4.5,head_width=2.8", color="#95B8DC", lw=2.5, zorder=2))
    axA.text(10.8, 19.6, "多源特征指标", fontsize=10.6, fontweight="bold", color="#0F172A", ha="center")
    axA.text(10.8, 17.7, "N = 2,920 维度", fontsize=10.2, fontweight="bold", color="#0F172A", ha="center")

    # 2) 中间协变量圆形几何徽章
    axA.add_patch(Circle((17.8, 14.3), 2.42, facecolor="#DCE6F2", edgecolor="#FFFFFF", lw=1.3, zorder=3))
    axA.add_patch(Circle((17.8, 15.28), 0.58, facecolor="#2463A6", lw=0, zorder=4))
    axA.add_patch(Polygon([[16.55, 13.8], [17.8, 14.42], [19.05, 13.8], [18.9, 13.32],
                           [18.2, 13.68], [18.28, 12.52], [17.8, 12.52], [17.8, 13.42],
                           [17.32, 12.52], [17.4, 13.68], [16.7, 13.32]],
                          closed=True, facecolor="#2463A6", lw=0, zorder=4))
    axA.text(9.8, 14.3, "协变量 N = 986", fontsize=10.5, fontweight="bold", color="#0F172A", ha="center", va="center")
    axA.add_patch(FancyArrowPatch((14.8, 17.3), (16.4, 16.0), arrowstyle="-|>,head_length=4.2,head_width=2.6",
                                  color="#95B8DC", lw=2.0, zorder=2))
    axA.add_patch(FancyArrowPatch((14.8, 11.3), (16.4, 12.6), arrowstyle="-|>,head_length=4.2,head_width=2.6",
                                  color="#95B8DC", lw=2.0, zorder=2))

    # 3) 底部事件标签圆形徽章
    axA.add_patch(Circle((17.8, 8.7), 2.32, facecolor="#EAEFF4", edgecolor="#FFFFFF", lw=1.3, zorder=3))
    axA.add_patch(Circle((17.8, 8.7), 1.48, facecolor="none", edgecolor="#48759F", lw=1.45, zorder=4))
    axA.plot([16.85, 17.35, 17.75, 18.12, 18.70], [8.6, 8.6, 9.52, 7.92, 8.7],
             color="#48759F", lw=1.55, zorder=5)
    axA.text(10.8, 8.0, "目标事件", fontsize=10.5, fontweight="bold", color="#0F172A", ha="center")
    axA.text(10.8, 6.0, "存量 N = 406", fontsize=10.0, fontweight="bold", color="#0F172A", ha="center")
    axA.text(10.8, 4.1, "新增 N = 660", fontsize=10.0, fontweight="bold", color="#0F172A", ha="center")

    # 中间橙色关联引导箭头列
    axA.add_patch(FancyArrowPatch((21.6, 27.0), (21.6, 4.2), arrowstyle="-", color=acc["orange_frame"], lw=2.5, zorder=2))
    for yy in np.linspace(24.2, 6.0, 8):
        axA.add_patch(FancyArrowPatch((21.6, yy), (23.75, yy), arrowstyle="-|>,head_length=3.6,head_width=2.2",
                                      color=acc["orange_frame"], lw=1.55, zorder=3))

    # 右侧横断面与纵向分析框架
    axA.add_patch(FancyBboxPatch((25.2, 18.3), 23.0, 10.2, boxstyle="round,pad=0.1,rounding_size=0.3",
                                 facecolor="#FFFFFF", edgecolor=acc["blue_frame"], lw=2.1, zorder=2))
    axA.text(36.7, 27.1, "横断面关联分析", fontsize=10.4, fontweight="bold", color="#0F172A", ha="center", va="center", zorder=5)

    axA.add_patch(FancyBboxPatch((25.2, 6.1), 23.0, 10.2, boxstyle="round,pad=0.1,rounding_size=0.3",
                                 facecolor="#FFFFFF", edgecolor=acc["orange_frame"], lw=2.1, zorder=2))
    axA.text(36.7, 14.9, "纵向队列分析", fontsize=10.4, fontweight="bold", color="#0F172A", ha="center", va="center", zorder=5)

    # 黑色时间轴
    axA.add_patch(FancyArrowPatch((24.6, 28.8), (24.6, 3.6), arrowstyle="-|>,head_length=6.0,head_width=3.6",
                                  color="#182028", lw=2.2, zorder=4))
    axA.text(30.6, 17.25, "2006 - 2010", fontsize=9.4, fontweight="bold", color="#182028", ha="center", va="center", zorder=5)
    axA.text(30.6, 4.75, "2023 年 11 月", fontsize=9.4, fontweight="bold", color="#182028", ha="center", va="center", zorder=5)

    # 微型曼哈顿子图（填满分析框）
    ax_m1 = fig.add_axes([0.270, 0.879, 0.204, 0.064])
    _draw_mini_manhattan(ax_m1, rng, cats, 14, [6.5, 4.5, 8.2, 9.5, 3.2, 4.8, 7.6, 8.0, 5.2, 7.8, 4.5, 6.8, 9.2, 2.2])
    ax_m2 = fig.add_axes([0.270, 0.781, 0.204, 0.064])
    _draw_mini_manhattan(ax_m2, rng, cats, 13, [9.2, 5.5, 7.6, 9.8, 2.8, 4.6, 6.5, 9.0, 5.8, 8.5, 4.2, 7.2, 9.6])

    # 右侧三大功能模块分隔
    for yy in (25.6, 16.4, 6.4):
        axA.add_patch(FancyArrowPatch((49.6, yy), (52.7, yy), arrowstyle="-|>,head_length=5.5,head_width=3.4",
                                      color="#182028", lw=1.75, zorder=4))
    axA.plot([52.5, 99.4], [21.3, 21.3], ls="--", color="#334155", lw=1.4)
    axA.plot([52.5, 99.4], [10.8, 10.8], ls="--", color="#334155", lw=1.4)

    # ------ 右上：机理洞察 ------
    axA.text(57.8, 25.8, "机理洞察", fontsize=11.0, fontweight="bold", color="#0F172A", ha="center", va="center")
    axA.text(68.2, 29.8, "富集分析", fontsize=8.8, fontweight="bold", color="#0F172A", ha="center")
    axA.text(78.8, 29.8, "事件聚类", fontsize=8.8, fontweight="bold", color="#0F172A", ha="center")
    axA.text(91.5, 29.8, "特征传导路径", fontsize=8.8, fontweight="bold", color="#0F172A", ha="center")

    ax_en = fig.add_axes([0.625, 0.905, 0.088, 0.056])
    vals = np.linspace(0.92, 0.16, 10)
    for k, v in enumerate(vals):
        y_k = 9 - k
        ax_en.plot([0, v], [y_k, y_k], color="#CBD5E1", lw=1.15, zorder=1)
        ax_en.scatter([v], [y_k], s=15.0 - k * 0.7, color=cmap_enrich(1.0 - k / 10.0), zorder=2)
    ax_en.set_xlim(0, 1.08)
    ax_en.set_ylim(-0.8, 9.8)
    ax_en.set_xticks([])
    ax_en.set_yticks([])
    for sp in ("top", "right"):
        ax_en.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_en.spines[sp].set_color("#475569")
        ax_en.spines[sp].set_linewidth(0.85)

    ax_cl = fig.add_axes([0.722, 0.904, 0.095, 0.058])
    ax_cl.set_xlim(0, 10)
    ax_cl.set_ylim(0, 8)
    ax_cl.axis("off")
    for cx, cy, cr, col in [(3.2, 5.2, 2.0, acc["blue"]), (6.7, 4.7, 1.9, acc["brick"]), (4.1, 2.3, 1.65, acc["peach"])]:
        ax_cl.add_patch(Circle((cx, cy), cr, facecolor="#FFFFFF", edgecolor=col, lw=1.6, zorder=1))
        for _ in range(10):
            ang = rng.uniform(0, 2 * np.pi)
            rr = rng.uniform(0, cr * 0.70)
            ax_cl.scatter([cx + rr * np.cos(ang)], [cy + rr * np.sin(ang)], s=9.5, color=col, zorder=2, lw=0)

    ax_pw = fig.add_axes([0.856, 0.906, 0.098, 0.056])
    pw_vals = [0.42, 0.65, 0.95, 0.78, 0.56, 0.34]
    pw_cols = [acc["blue"]] * 3 + [acc["brick"]] * 3
    for idx, (wv, wc) in enumerate(zip(pw_vals, pw_cols)):
        ax_pw.barh(idx, wv, height=0.68, color=wc, edgecolor="none")
    ax_pw.set_xlim(0, 1.05)
    ax_pw.set_ylim(-0.6, 5.6)
    ax_pw.axis("off")
    for yy in (26.8, 25.5, 24.2):
        axA.add_patch(FancyArrowPatch((84.2, yy), (87.0, yy), arrowstyle="-|>,head_length=4,head_width=2.5",
                                      color="#182028", lw=1.25))

    # ------ 右中：预测与判别 ------
    axA.text(57.8, 16.4, "预测与判别", fontsize=11.0, fontweight="bold", color="#0F172A", ha="center", va="center")
    for idx, txt in enumerate(["多源特征", "基础属性", "融合特征"]):
        yy = 18.6 - idx * 2.55
        axA.add_patch(FancyBboxPatch((64.4, yy - 0.85), 8.2, 1.7,
                                     boxstyle="round,pad=0.05,rounding_size=0.45",
                                     facecolor="#FFF8F3", edgecolor=acc["peach"], lw=1.55))
        axA.text(68.5, yy, txt, fontsize=8.3, color="#0F172A", ha="center", va="center")
        axA.add_patch(FancyArrowPatch((73.0, yy), (75.2, 16.2), arrowstyle="-|>,head_length=3.5,head_width=2.2",
                                      color="#182028", lw=1.0))

    ml_xs = rng.uniform(76.2, 81.2, 16)
    ml_ys = rng.uniform(16.6, 19.3, 16)
    ml_cs = [acc["green"] if i % 2 == 0 else acc["blue"] for i in range(16)]
    axA.scatter(ml_xs, ml_ys, s=20, c=ml_cs, edgecolors="none", zorder=4)
    axA.text(78.8, 14.6, "机器学习\n建模评估", fontsize=8.4, fontweight="bold", color="#0F172A", ha="center", va="center")
    axA.add_patch(FancyArrowPatch((81.8, 16.4), (84.4, 16.4), arrowstyle="-|>,head_length=4,head_width=2.5",
                                  color="#182028", lw=1.3))

    # ROC 子图（向上留足空间，绝不碰触下方虚线）
    ax_roc = fig.add_axes([0.848, 0.834, 0.112, 0.053])
    fpr = np.linspace(0, 1, 100)
    ax_roc.plot([0, 1], [0, 1], ls="--", color="#94A3B8", lw=0.9)
    ax_roc.plot(fpr, 1 - (1 - fpr) ** 3.6, color=acc["blue"], lw=1.5)
    ax_roc.plot(fpr, 1 - (1 - fpr) ** 2.4, color=acc["green"], lw=1.35)
    ax_roc.plot(fpr, 1 - (1 - fpr) ** 1.6, color=acc["brick"], lw=1.25)
    ax_roc.set_xlim(0, 1)
    ax_roc.set_ylim(0, 1.02)
    ax_roc.set_xticks([0, 0.5, 1.0])
    ax_roc.set_yticks([0, 0.5, 1.0])
    ax_roc.tick_params(labelsize=5.4, length=2, pad=1.2)
    ax_roc.set_xlabel("特异度", fontsize=6.4, labelpad=1.0)
    ax_roc.set_ylabel("灵敏度", fontsize=6.4, labelpad=1.0)
    for sp in ("top", "right"):
        ax_roc.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_roc.spines[sp].set_color("#475569")
        ax_roc.spines[sp].set_linewidth(0.8)

    # ------ 右下：干预靶点评估 ------
    axA.text(57.8, 6.2, "干预靶点评估", fontsize=11.0, fontweight="bold", color="#0F172A", ha="center", va="center")
    axA.text(71.5, 9.65, "因果工具变量分析", fontsize=8.6, fontweight="bold", color="#0F172A", ha="center")
    for yb, col, txt in [
        (7.15, _tint_hex(acc["blue"], 0.45), "工具变量"),
        (4.35, _tint_hex(acc["green"], 0.45), "核心特征"),
        (1.55, "#CDD3DC", "目标事件"),
    ]:
        axA.add_patch(FancyBboxPatch((67.0, yb), 8.8, 1.85,
                                     boxstyle="round,pad=0.05,rounding_size=0.35",
                                     facecolor=col, edgecolor="#0F172A", lw=1.45, zorder=3))
        axA.text(71.4, yb + 0.92, txt, fontsize=8.2, fontweight="bold", color="#0F172A", ha="center", va="center", zorder=4)
    axA.add_patch(FancyArrowPatch((71.4, 7.10), (71.4, 6.25), arrowstyle="-|>,head_length=4,head_width=2.5",
                                  color="#0F172A", lw=1.35))
    axA.add_patch(FancyArrowPatch((71.4, 4.30), (71.4, 3.45), arrowstyle="-|>,head_length=4,head_width=2.5",
                                  color="#0F172A", lw=1.35))
    axA.text(80.3, 4.0, "混杂\n因子", fontsize=7.2, color="#182028", ha="center", va="center")
    axA.add_patch(FancyArrowPatch((78.2, 4.7), (76.0, 5.2), arrowstyle="-|>,head_length=3.6,head_width=2.2", color="#182028", lw=1.1))
    axA.add_patch(FancyArrowPatch((78.2, 3.3), (76.0, 2.55), arrowstyle="-|>,head_length=3.6,head_width=2.2", color="#182028", lw=1.1))

    axA.text(90.5, 9.65, "靶点验证与重定位", fontsize=8.6, fontweight="bold", color="#0F172A", ha="center")
    ax_tile = fig.add_axes([0.824, 0.735, 0.148, 0.068])
    col_heights = [1, 2, 1, 3, 2, 4, 2, 1, 1, 2, 1]
    tile_vals = [
        [2], [1, 3], [1], [14, 1, 2], [2, 3], [20, 29, 7, 1], [3, 12], [2], [1], [9, 5], [2],
    ]
    for xi, (h, vs) in enumerate(zip(col_heights, tile_vals)):
        for yi in range(h):
            val = vs[yi] if yi < len(vs) else 2
            c_norm = min(1.0, val / 30.0)
            ax_tile.add_patch(Rectangle((xi, yi), 0.96, 0.96, facecolor=cmap_tile(0.18 + 0.80 * c_norm),
                                        edgecolor="#FFFFFF", lw=0.45))
            ax_tile.text(xi + 0.48, yi + 0.48, str(val), fontsize=4.6,
                         color="#FFFFFF" if c_norm > 0.42 else "#182028", ha="center", va="center")
    ax_tile.add_patch(FancyBboxPatch((0.2, 2.38), 4.7, 1.38, boxstyle="round,pad=0.05,rounding_size=0.18",
                                     facecolor="#F1F5F9", edgecolor="#94A3B8", lw=0.65))
    ax_tile.text(2.55, 3.07, "特征: B19\n方案: 干预A", fontsize=4.4, color="#182028", ha="center", va="center")
    ax_tile.set_xlim(0, len(col_heights))
    ax_tile.set_ylim(0, 4.35)
    ax_tile.axis("off")

    # =======================================================================
    # PANEL B & C —— 双高密断轴曼哈顿图 (y: 0.482 ~ 0.700)
    # =======================================================================
    axB = fig.add_axes([0.058, 0.484, 0.430, 0.218])
    peaks_B = [
        (0, 0.50, 232, 280), (0, 0.72, 345, 55),
        (1, 0.45, 130, 95),  (1, 0.60, 415, 16),
        (2, 0.55, 205, 220), (2, 0.40, 325, 28),
        (3, 0.52, 290, 320), (3, 0.65, 425, 34),
        (4, 0.45, 112, 110),
        (5, 0.42, 120, 95),
        (6, 0.52, 240, 175), (6, 0.35, 415, 18),
        (7, 0.48, 295, 290), (7, 0.68, 430, 28),
        (8, 0.55, 200, 185), (8, 0.32, 375, 24),
        (9, 0.50, 272, 275), (9, 0.62, 402, 28),
        (10, 0.42, 108, 100),
        (11, 0.55, 236, 225),
        (12, 0.52, 282, 310), (12, 0.42, 428, 30),
        (13, 0.45, 68, 70),
    ]
    labels_B = [
        (0, 0.45, 205, "G15", -0.25, 14, "right"),
        (0, 0.72, 215, "W02", 0.32, 12, "left"),
        (1, 0.55, 410, "C03", -0.32, 10, "right"),
        (1, 0.78, 390, "G04", 0.30, -8, "left"),
        (2, 0.42, 185, "I04", -0.32, 10, "right"),
        (3, 0.55, 268, "L04", -0.34, 8, "right"),
        (3, 0.68, 422, "G15", 0.0, 12, "center"),
        (3, 0.48, 178, "T19", -0.30, -8, "right"),
        (5, 0.42, 100, "C12", 0.0, 12, "center"),
        (6, 0.50, 228, "C22", 0.0, 14, "center"),
        (6, 0.32, 415, "C22", 0.0, 12, "center"),
        (7, 0.55, 425, "N07", 0.0, 12, "center"),
        (8, 0.40, 365, "R01", -0.20, 10, "right"),
        (8, 0.55, 180, "G13", -0.25, -8, "right"),
        (9, 0.55, 395, "G08", 0.0, 12, "center"),
        (9, 0.48, 222, "W02", 0.25, 12, "left"),
        (10, 0.45, 92, "I19", 0.0, 12, "center"),
        (11, 0.55, 212, "C09", -0.25, 12, "right"),
        (12, 0.48, 425, "Q07", 0.0, 12, "center"),
        (12, 0.55, 228, "A12", 0.25, -10, "left"),
        (13, 0.48, 48, "P01", 0.28, 12, "left"),
    ]
    _draw_broken_manhattan(axB, rng, cats, CAT_NAMES_14, peaks_B, labels_B, "B", acc)

    axC = fig.add_axes([0.542, 0.484, 0.436, 0.218])
    peaks_C = [
        (0, 0.48, 294, 310), (0, 0.55, 435, 38),
        (1, 0.45, 162, 125), (1, 0.62, 415, 26),
        (2, 0.52, 228, 235), (2, 0.40, 422, 30),
        (3, 0.50, 298, 310), (3, 0.58, 436, 36),
        (4, 0.45, 122, 105),
        (5, 0.45, 136, 115),
        (6, 0.50, 166, 145),
        (7, 0.48, 300, 340), (7, 0.60, 432, 38),
        (8, 0.52, 240, 215), (8, 0.40, 420, 32),
        (9, 0.52, 286, 285), (9, 0.65, 412, 34),
        (10, 0.46, 140, 125),
        (11, 0.55, 274, 245),
        (12, 0.50, 302, 410), (12, 0.48, 438, 60),
    ]
    labels_C = [
        (0, 0.42, 435, "G15", -0.15, 12, "right"),
        (1, 0.58, 415, "K03", 0.0, 13, "center"),
        (2, 0.44, 420, "G15", 0.0, 12, "center"),
        (2, 0.45, 175, "T09", -0.34, 10, "right"),
        (3, 0.55, 435, "C17", 0.0, 12, "center"),
        (4, 0.46, 112, "G15", -0.15, 12, "center"),
        (5, 0.48, 125, "N05", 0.0, 12, "center"),
        (6, 0.52, 148, "P02", 0.25, 12, "left"),
        (7, 0.58, 430, "N07", 0.0, 12, "center"),
        (7, 0.45, 295, "I04", -0.30, 0, "right"),
        (8, 0.48, 415, "W02", 0.0, 13, "center"),
        (9, 0.58, 405, "N02", 0.0, 13, "center"),
        (9, 0.48, 222, "C04", -0.22, 10, "right"),
        (10, 0.46, 122, "I19", 0.22, 10, "left"),
        (11, 0.55, 240, "C09", -0.30, 10, "right"),
        (12, 0.46, 430, "A01", 0.0, 12, "center"),
        (12, 0.52, 268, "I04", -0.32, -8, "right"),
    ]
    _draw_broken_manhattan(axC, rng, cats[:13], CAT_NAMES_13, peaks_C, labels_C, "C", acc)

    # =======================================================================
    # PANEL D —— 左侧新增事件横向条形图 (x: 0.130~0.382, y: 0.036~0.422)
    # =======================================================================
    axD = fig.add_axes([0.130, 0.036, 0.252, 0.384])
    bar_data = [
        ("隐性故障A", 920, 0, "W02"),
        ("脉冲越限B", 910, 0, "G15"),
        ("瞬态漂移C", 880, 0, "G15"),
        ("重载失稳A", 190, 1, "I06"),
        ("谐波振荡B", 185, 1, "F02"),
        ("峰值畸变C", 180, 1, "F02"),
        ("缓冲溢出A", 860, 2, "G15"),
        ("供电跌落B", 710, 2, "G15"),
        ("未知扰动C", 680, 2, "G15"),
        ("高耗模式A", 955, 3, "N05"),
        ("阻尼失衡B", 825, 3, "G15"),
        ("代谢异常C", 815, 3, "G15"),
        ("状态滞后A", 545, 4, "G15"),
        ("噪声偏移B", 530, 4, "P09"),
        ("时延漂移C", 510, 4, "C17"),
        ("增益失调A", 480, 5, "G15"),
        ("反馈震荡B", 460, 5, "G15"),
        ("回路失锁C", 385, 5, "N01"),
        ("光学畸变A", 420, 6, "P01"),
        ("通道串扰B", 415, 6, "P02"),
        ("焦距漂移C", 275, 6, "E02"),
        ("压降报警A", 910, 7, "T19"),
        ("流量欠载B", 855, 7, "N07"),
        ("压力越限C", 845, 7, "H01"),
        ("气阻突变A", 895, 8, "W02"),
        ("回流异常B", 860, 8, "W02"),
        ("密封泄漏C", 830, 8, "G15"),
        ("热容衰减A", 740, 9, "T02"),
        ("换热阻塞B", 710, 9, "D02"),
        ("管壁结垢C", 685, 9, "B02"),
        ("表层剥落A", 455, 10, "G15"),
        ("局部磨蚀B", 440, 10, "G15"),
        ("轴系偏心A", 805, 11, "I04"),
        ("共振偏移B", 780, 11, "I04"),
        ("排液堵塞A", 980, 12, "A01"),
        ("润滑失效B", 955, 12, "C18"),
        ("泵压骤降C", 930, 12, "A01"),
    ]
    n_bars = len(bar_data)
    y_pos = np.arange(n_bars)[::-1]
    for yp, (nm, val, cidx, code) in zip(y_pos, bar_data):
        axD.barh(yp, val, height=0.82, color=cats[cidx], edgecolor="#FFFFFF", lw=0.35)
        if val >= 300:
            axD.text(val - 18, yp, code, fontsize=5.8, fontweight="bold",
                     color="#FFFFFF" if cidx in (3, 6, 9, 10, 12) else "#182028",
                     ha="right", va="center")
        else:
            axD.text(val + 18, yp, code, fontsize=5.8, color="#182028", ha="left", va="center")

    axD.set_yticks(y_pos)
    axD.set_yticklabels([b[0] for b in bar_data], fontsize=6.6, color=acc["ink"])
    axD.set_xticks([0, 300, 600, 900])
    axD.set_xticklabels(["0", "300", "600", "900"], fontsize=7.6, color=acc["ink"])
    axD.set_xlim(0, 1040)
    axD.set_ylim(-0.7, n_bars - 0.3)
    axD.set_xlabel("显著关联数量", fontsize=8.8, color=acc["ink"], labelpad=3)
    axD.set_ylabel("事件类别", fontsize=8.8, color=acc["ink"], labelpad=6)
    axD.set_title("新增事件", fontsize=9.6, fontweight="bold", color="#0F172A", pad=5)
    for sp in ("top", "right"):
        axD.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        axD.spines[sp].set_color("#182028")
        axD.spines[sp].set_linewidth(0.95)
    axD.tick_params(axis="y", length=2.2, pad=2.5)
    axD.text(-0.44, 1.01, "D", transform=axD.transAxes, fontsize=15.0, fontweight="bold", color="#0F172A")

    # =======================================================================
    # PANEL E —— 中上堆叠柱状图 (x: 0.442~0.642, y: 0.270~0.420)
    # =======================================================================
    axE = fig.add_axes([0.442, 0.272, 0.200, 0.148])
    inc_only = np.array([450, 180, 520, 1180, 510, 420, 310, 2950, 1450, 1880, 620, 920, 1320])
    prv_only = np.array([4150, 140, 1520, 6680, 1510, 1100, 950, 5650, 3820, 4680, 1480, 3880, 5100])
    both_src = np.array([6100, 180, 1820, 4520, 1320, 1280, 540, 3820, 5150, 5780, 1780, 5100, 4120])
    x_e = np.arange(13)
    axE.bar(x_e, inc_only, width=0.84, color=src_colors[0], label="新增事件")
    axE.bar(x_e, prv_only, bottom=inc_only, width=0.84, color=src_colors[1], label="存量事件")
    axE.bar(x_e, both_src, bottom=inc_only + prv_only, width=0.84, color=src_colors[2], label="两者共有")
    axE.set_xticks(x_e)
    # 使用简洁双字简称 + 90° 竖排，保证轴对齐包围盒绝对零重叠
    axE.set_xticklabels(CAT_SHORT_13, rotation=90, ha="center", va="top", fontsize=6.6, color=acc["ink"])
    axE.set_yticks([0, 5000, 10000, 15000])
    axE.set_yticklabels(["0", "5,000", "10,000", "15,000"], fontsize=7.0, color=acc["ink"])
    axE.set_ylim(0, 16800)
    axE.set_ylabel("显著关联数量", fontsize=8.4, color=acc["ink"], labelpad=3)
    axE.legend(title="来源", title_fontsize=6.8, fontsize=6.4, loc="upper left",
               frameon=False, handlelength=1.15, labelspacing=0.3)
    for sp in ("top", "right"):
        axE.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        axE.spines[sp].set_color("#182028")
        axE.spines[sp].set_linewidth(0.95)
    axE.tick_params(axis="x", pad=2.5, length=2.2)
    axE.text(-0.22, 1.03, "E", transform=axE.transAxes, fontsize=15.0, fontweight="bold", color="#0F172A")

    # =======================================================================
    # PANEL G —— 中下双韦恩图 (x: 0.408~0.646, y: 0.024~0.220)
    # =======================================================================
    axG = fig.add_axes([0.408, 0.024, 0.238, 0.198])
    axG.set_xlim(0, 10)
    axG.set_ylim(0, 8.6)
    axG.axis("off")
    axG.text(0.22, 8.0, "G", fontsize=15.0, fontweight="bold", color="#0F172A")

    def _draw_venn(y_center: float, lbl_l: str, lbl_r: str, vals_l, vals_c, vals_r):
        rad = 1.98
        dx = 1.05
        c1 = Circle((5.0 - dx, y_center), rad, facecolor=acc["venn_blue"], edgecolor="none", alpha=0.88, zorder=1)
        c2 = Circle((5.0 + dx, y_center), rad, facecolor=acc["venn_peach"], edgecolor="none", alpha=0.62, zorder=2)
        c1e = Circle((5.0 - dx, y_center), rad, facecolor="none", edgecolor="#182028", lw=1.6, zorder=3)
        c2e = Circle((5.0 + dx, y_center), rad, facecolor="none", edgecolor="#182028", lw=1.6, zorder=3)
        for p in (c1, c2, c1e, c2e):
            axG.add_patch(p)
        axG.text(3.05, y_center, lbl_l, fontsize=11.0, fontweight="bold", color="#0F172A", ha="center", va="center", zorder=4)
        axG.text(6.95, y_center, lbl_r, fontsize=11.0, fontweight="bold", color="#0F172A", ha="center", va="center", zorder=4)
        axG.text(3.15, y_center + 0.85, vals_l[0], fontsize=8.0, fontweight="bold", color=acc["venn_text_brick"], ha="center", zorder=4)
        axG.text(3.15, y_center - 0.85, vals_l[1], fontsize=8.0, fontweight="bold", color=acc["venn_text_blue"], ha="center", zorder=4)
        axG.text(5.00, y_center + 0.45, vals_c[0], fontsize=8.0, fontweight="bold", color=acc["venn_text_brick"], ha="center", zorder=4)
        axG.text(5.00, y_center - 0.45, vals_c[1], fontsize=8.0, fontweight="bold", color=acc["venn_text_blue"], ha="center", zorder=4)
        axG.text(6.85, y_center + 0.85, vals_r[0], fontsize=8.0, fontweight="bold", color=acc["venn_text_brick"], ha="center", zorder=4)
        axG.text(6.85, y_center - 0.85, vals_r[1], fontsize=8.0, fontweight="bold", color=acc["venn_text_blue"], ha="center", zorder=4)

    _draw_venn(6.35, "工况A", "工况B", ("23,910", "15,147"), ("38,011", "20,461"), ("14,069", "7,764"))
    _draw_venn(2.15, "早期段", "后期段", ("10,334", "5,353"), ("35,110", "19,627"), ("31,688", "20,960"))

    # =======================================================================
    # PANEL F —— 右上 HR vs OR 误差棒散点图 (x: 0.690~0.976, y: 0.246~0.422)
    # =======================================================================
    axF = fig.add_axes([0.690, 0.246, 0.286, 0.176])
    axF.axvline(1.0, ls=(0, (5, 4)), color=acc["red_ref"], lw=1.0, zorder=1)
    axF.axhline(1.0, ls=(0, (5, 4)), color=acc["red_ref"], lw=1.0, zorder=1)

    f_points = [
        (0.38, 4.15, 0.18, 0.90, 1, "R03", 0.38, 4.15),
        (0.45, 2.75, 0.16, 0.55, 5, "A13", 0.45, 2.75),
        (0.42, 2.15, 0.14, 0.38, 2, "C02", 0.42, 2.15),
        (0.30, 1.72, 0.10, 0.28, 12, "G15", 0.18, 1.72),
        (0.50, 1.48, 0.14, 0.22, 3, "G15", 0.58, 1.48),
        (0.68, 1.18, 0.16, 0.18, 4, "D02", 1.05, 1.24),
        (0.42, 0.98, 0.12, 0.16, 6, "T10", 0.32, 0.98),
        (0.40, 0.62, 0.11, 0.12, 8, "C04", 0.25, 0.62),
        (0.48, 0.38, 0.10, 0.10, 9, "A05", 0.60, 0.32),
        (0.85, 0.72, 0.20, 0.14, 11, "A03", 1.22, 0.88),
        (0.76, 0.48, 0.18, 0.12, 13, "P07", 1.10, 0.58),
        (1.42, 0.65, 0.24, 0.14, 7, "P01", 1.84, 0.66),
        (1.62, 0.36, 0.25, 0.10, 10, "K03", 1.98, 0.34),
        (3.15, 0.44, 0.45, 0.12, 9, "P27", 3.15, 0.44),
        (3.98, 0.44, 0.52, 0.12, 5, "T13", 3.98, 0.44),
    ]
    for (hr, orv, hx, hy, cidx, lbl, lx, ly) in f_points:
        col = cats[cidx % len(cats)]
        axF.errorbar(hr, orv, xerr=hx, yerr=hy, fmt="o", markersize=2.8,
                     color=col, ecolor="#182028", elinewidth=0.85, capsize=0, zorder=2)
        if abs(lx - hr) > 0.16 or abs(ly - orv) > 0.12:
            axF.plot([hr, lx], [orv, ly], color="#64748B", lw=0.45, zorder=2)
        axF.text(
            lx, ly, lbl, fontsize=5.8, fontweight="bold",
            color="#FFFFFF" if cidx in (3, 5, 6, 9, 10, 12, 13) else "#0F172A",
            ha="center", va="center",
            bbox=dict(boxstyle="square,pad=0.16", facecolor=col, edgecolor="#FFFFFF", lw=0.35),
            zorder=4,
        )

    leg_cats = [
        ("失稳事件A", 1), ("失稳事件B", 2), ("代谢失衡C", 3), ("回路异常D", 5),
        ("压降越限E", 6), ("流体阻滞F", 8), ("换热故障G", 9), ("振动偏移H", 11),
        ("排液异常I", 12), ("未知工况J", 13),
    ]
    handles = [plt.Line2D([0], [0], marker="s", color="none", markerfacecolor=cats[ci],
                          markersize=5.2, label=nm) for nm, ci in leg_cats]
    axF.legend(handles=handles, title="事件类别", title_fontsize=6.4, fontsize=5.5,
               loc="upper right", frameon=True, facecolor="#FFFFFF", edgecolor="#E2E8F0",
               framealpha=0.94, handletextpad=0.35, labelspacing=0.32, borderpad=0.40)

    axF.set_xlim(0.0, 4.75)
    axF.set_ylim(0.0, 5.25)
    axF.set_xticks([1, 2, 3, 4])
    axF.set_yticks([1, 2, 3, 4])
    axF.tick_params(labelsize=7.2, length=2.5, pad=2)
    axF.set_xlabel("风险比 HR (95% CI)", fontsize=8.4, color=acc["ink"], labelpad=2.5)
    axF.set_ylabel("优势比 OR (95% CI)", fontsize=8.4, color=acc["ink"], labelpad=2.5)
    for sp in ("top", "right"):
        axF.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        axF.spines[sp].set_color("#182028")
        axF.spines[sp].set_linewidth(0.95)
    axF.text(-0.14, 1.03, "F", transform=axF.transAxes, fontsize=15.0, fontweight="bold", color="#0F172A")

    # =======================================================================
    # PANEL H —— 右下 3 幅小型跨工况对照图 (y: 0.036~0.208)
    # =======================================================================
    axH1 = fig.add_axes([0.690, 0.136, 0.286, 0.070])
    axH1.axvline(1.0, ls=(0, (4, 3)), color=acc["red_ref"], lw=0.9)
    axH1.axhline(1.0, ls=(0, (4, 3)), color=acc["red_ref"], lw=0.9)
    h1_pts = [
        (0.28, 3.05, 0.12, 0.30, 8, "G15"),
        (0.42, 2.55, 0.16, 0.26, 2, "G15"),
        (0.32, 1.88, 0.14, 0.22, 3, "A13"),
        (1.65, 0.85, 0.28, 0.15, 6, "T03"),
        (4.25, 0.65, 0.85, 0.14, 1, "P04"),
    ]
    for (xv, yv, ex, ey, ci, lb) in h1_pts:
        col = cats[ci]
        axH1.errorbar(xv, yv, xerr=ex, yerr=ey, fmt="o", ms=2.6, color=col, ecolor="#182028", elinewidth=0.8)
        axH1.text(xv + 0.22, yv + (0.08 if yv > 1.5 else 0.24), lb, fontsize=5.4, fontweight="bold",
                  color="#FFFFFF" if ci in (3, 6, 8) else "#0F172A",
                  ha="left", va="center",
                  bbox=dict(boxstyle="square,pad=0.14", facecolor=col, edgecolor="#FFFFFF", lw=0.3))
    h1_handles = [
        plt.Line2D([0], [0], marker="s", color="none", ms=4.5, markerfacecolor=cats[1], label="故障A"),
        plt.Line2D([0], [0], marker="s", color="none", ms=4.5, markerfacecolor=cats[2], label="故障B"),
        plt.Line2D([0], [0], marker="s", color="none", ms=4.5, markerfacecolor=cats[3], label="故障C"),
        plt.Line2D([0], [0], marker="s", color="none", ms=4.5, markerfacecolor=cats[8], label="故障D"),
    ]
    axH1.legend(handles=h1_handles, title="事件类别", title_fontsize=5.8, fontsize=5.2,
                loc="upper right", ncol=2, frameon=False, handletextpad=0.28, columnspacing=0.65)
    axH1.set_xlim(0.0, 5.8)
    axH1.set_ylim(0.3, 3.6)
    axH1.set_xticks([0, 2, 4])
    axH1.set_yticks([1, 2, 3])
    axH1.tick_params(labelsize=6.4, length=2.2, pad=1.5)
    axH1.set_xlabel("工况B HR (95% CI)", fontsize=7.0, labelpad=1.5)
    axH1.set_ylabel("工况A HR", fontsize=7.0, labelpad=1.5)
    for sp in ("top", "right"):
        axH1.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        axH1.spines[sp].set_color("#182028")
        axH1.spines[sp].set_linewidth(0.9)
    axH1.text(-0.14, 1.05, "H", transform=axH1.transAxes, fontsize=15.0, fontweight="bold", color="#0F172A")

    axH2 = fig.add_axes([0.690, 0.036, 0.118, 0.068])
    axH2.axvline(1.0, ls=(0, (4, 3)), color=acc["red_ref"], lw=0.85)
    axH2.axhline(1.0, ls=(0, (4, 3)), color=acc["red_ref"], lw=0.85)
    h2_pts = [
        (0.68, 1.72, "R07", 0.06, 0.12),
        (0.69, 1.48, "S01", 0.05, 0.09),
        (0.76, 1.38, "N01", 0.06, 0.10),
        (0.64, 1.28, "I06", 0.05, 0.08),
        (0.76, 1.16, "H06", 0.05, 0.07),
    ]
    for (xv, yv, lb, ex, ey) in h2_pts:
        axH2.errorbar(xv, yv, xerr=ex, yerr=ey, fmt="o", ms=2.5, color=cats[1], ecolor="#182028", elinewidth=0.75)
        axH2.text(xv + (0.04 if lb != "I06" else -0.04), yv, lb, fontsize=5.0, fontweight="bold",
                  color="#0F172A", ha="left" if lb != "I06" else "right", va="center",
                  bbox=dict(boxstyle="square,pad=0.12", facecolor=cats[0], edgecolor="#FFFFFF", lw=0.25))
    axH2.set_xlim(0.48, 1.06)
    axH2.set_ylim(0.95, 1.98)
    axH2.set_xticks([0.6, 0.8, 1.0])
    axH2.set_yticks([1.0, 1.5])
    axH2.tick_params(labelsize=6.0, length=2, pad=1.5)
    axH2.set_xlabel("早期段 OR", fontsize=6.6, labelpad=1.5)
    axH2.set_ylabel("后期段 OR", fontsize=6.6, labelpad=1.5)
    for sp in ("top", "right"):
        axH2.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        axH2.spines[sp].set_color("#182028")
        axH2.spines[sp].set_linewidth(0.9)

    axH3 = fig.add_axes([0.858, 0.036, 0.118, 0.068])
    axH3.axvline(1.0, ls=(0, (4, 3)), color=acc["red_ref"], lw=0.85)
    axH3.axhline(1.0, ls=(0, (4, 3)), color=acc["red_ref"], lw=0.85)
    h3_pts = [
        (0.65, 4.75, 0.25, 0.55, 6, "C17", 0.35, 0.0),
        (0.75, 3.00, 0.32, 0.42, 3, "A13", 0.42, 0.0),
        (1.65, 1.38, 0.35, 0.28, 2, "B02", 0.0, 0.48),
        (3.85, 1.32, 0.90, 0.30, 5, "E02", 0.0, 0.48),
    ]
    for (xv, yv, ex, ey, ci, lb, dx, dy) in h3_pts:
        col = cats[ci]
        axH3.errorbar(xv, yv, xerr=ex, yerr=ey, fmt="o", ms=2.5, color=col, ecolor="#182028", elinewidth=0.75)
        axH3.text(xv + dx, yv + dy, lb, fontsize=5.0, fontweight="bold",
                  color="#FFFFFF" if ci in (3, 5, 6) else "#0F172A",
                  ha="left" if dx > 0 else "center", va="center",
                  bbox=dict(boxstyle="square,pad=0.12", facecolor=col, edgecolor="#FFFFFF", lw=0.25))
    h3_handles = [
        plt.Line2D([0], [0], marker="s", color="none", ms=3.8, markerfacecolor=cats[6], label="事件1"),
        plt.Line2D([0], [0], marker="s", color="none", ms=3.8, markerfacecolor=cats[3], label="事件2"),
        plt.Line2D([0], [0], marker="s", color="none", ms=3.8, markerfacecolor=cats[2], label="事件3"),
    ]
    axH3.legend(handles=h3_handles, loc="upper right", fontsize=4.6, frameon=False, handletextpad=0.2, labelspacing=0.2)
    axH3.set_xlim(0.0, 7.6)
    axH3.set_ylim(0.5, 5.8)
    axH3.set_xticks([0, 2.5, 5.0])
    axH3.set_yticks([1, 3, 5])
    axH3.tick_params(labelsize=6.0, length=2, pad=1.5)
    axH3.set_xlabel("早期段 HR", fontsize=6.6, labelpad=1.5)
    axH3.set_ylabel("后期段 HR", fontsize=6.6, labelpad=1.5)
    for sp in ("top", "right"):
        axH3.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        axH3.spines[sp].set_color("#182028")
        axH3.spines[sp].set_linewidth(0.9)

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00004.png")
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
