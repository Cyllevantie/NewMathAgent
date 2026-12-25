"""
多级供应链资源流向与转化损耗桑基图（1:1 复刻 Nature Food Fig.1 布局与丝滑渐变流带）
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patheffects as pe
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path as MplPath
import numpy as np

# 兼容导入 NewMathAgent 公共配色工具
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None

# 全局中文字体与排版设定
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors() -> dict:
    """默认 100% 忠实原图取色；检测到 NMA 环境变量时实时切换至用户调色板/色图。"""
    has_pal_env = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    has_cmap_env = bool(os.environ.get("NMA_FIG_CMAP"))

    if has_pal_env and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 3)[:8]
        col1_colors = [pal[3 % len(pal)], pal[1 % len(pal)], pal[4 % len(pal)], pal[5 % len(pal)], pal[2 % len(pal)]]
        hub_color = pal[2 % len(pal)]
        split_color = pal[0 % len(pal)]
        other_color = pal[1 % len(pal)]
    else:
        # 忠实原图采样主色
        col1_colors = [
            "#C6C7C6",  # 基础原料 A (浅灰)
            "#994B28",  # 基础原料 B (陶棕)
            "#1CE8F2",  # 辅助能源 C (亮青)
            "#5B5E61",  # 辅助能源 D (深灰)
            "#82D462",  # 清洁能源 E (嫩绿)
        ]
        hub_color = "#108B7B"    # 一级中间体总量 (碧青绿)
        split_color = "#540958"  # 核心转化流向 (深梅紫)
        other_color = "#DC6845"  # 其他应用与损耗 (陶粉珊瑚)

    if has_cmap_env:
        cmap_name = os.environ["NMA_FIG_CMAP"]
        try:
            cmap = get_colormap(cmap_name) if get_colormap is not None else plt.get_cmap(cmap_name)
        except Exception:
            cmap = plt.get_cmap("viridis")
        p_colors = [mcolors.to_hex(cmap(v)) for v in np.linspace(0.06, 0.94, 11)]
    else:
        # 忠实原图右侧 11 级节点渐变色阶（深靛紫 -> 钴蓝 -> 钢蓝 -> 青绿 -> 嫩绿 -> 亮黄）
        p_colors = [
            "#44227A",  # P1: 53.8
            "#43538F",  # P2: 17.4
            "#316F90",  # P3: 7.5
            "#25868D",  # P4: 6.1
            "#1B9F85",  # P5: 6.1
            "#3AB976",  # P6: 4.2
            "#6BCA58",  # P7: 3.7
            "#B3DE2E",  # P8: 3.5
            "#F5E821",  # P9: 3.3
            "#877D52",  # P10: 0.6
            "#EAE29A",  # P11: 0.5
        ]

    return {
        "col1": col1_colors,
        "hub": hub_color,
        "split": split_color,
        "other": other_color,
        "products": p_colors,
    }


def _draw_gradient_ribbon(
    ax: plt.Axes,
    x0: float,
    y0_bot: float,
    y0_top: float,
    x1: float,
    y1_bot: float,
    y1_top: float,
    c0: str,
    c1: str,
    alpha: float = 0.66,
    n_pts: int = 128,
) -> None:
    """使用连续平滑水平渐变图像 + 三次贝塞尔 PathPatch 裁剪，零竖纹零锯齿！"""
    t = np.linspace(0.0, 1.0, n_pts)
    # 标准三次贝塞尔平滑插值（两端一阶导数为 0，精确衔接竖条边缘）
    s = 3.0 * t ** 2 - 2.0 * t ** 3
    xs = x0 + (x1 - x0) * t
    yb = y0_bot + (y1_bot - y0_bot) * s
    yt = y0_top + (y1_top - y0_top) * s

    verts = np.vstack([
        np.column_stack([xs, yt]),
        np.column_stack([xs[::-1], yb[::-1]]),
        np.array([[xs[0], yt[0]]]),
    ])
    codes = np.full(len(verts), MplPath.LINETO, dtype=np.uint8)
    codes[0] = MplPath.MOVETO
    codes[-1] = MplPath.CLOSEPOLY
    clip_patch = PathPatch(MplPath(verts, codes), facecolor="none", edgecolor="none", transform=ax.transData)
    ax.add_patch(clip_patch)

    # 生成 256 像素宽的连续平滑水平 RGBA 渐变条带
    rgb0 = np.array(mcolors.to_rgb(c0), dtype=float)
    rgb1 = np.array(mcolors.to_rgb(c1), dtype=float)
    u = np.linspace(0.0, 1.0, 256)[None, :, None]
    rgb = (1.0 - u) * rgb0[None, None, :] + u * rgb1[None, None, :]
    rgba = np.concatenate([rgb, np.full((1, 256, 1), alpha, dtype=float)], axis=2)

    ymin = min(float(y0_bot), float(y1_bot))
    ymax = max(float(y0_top), float(y1_top))
    # 细流带垂直扩展极小边距，确保裁剪边界完整不缺像素
    pad_y = max(0.4, (ymax - ymin) * 0.02)
    im = ax.imshow(
        rgba,
        extent=[x0, x1, ymin - pad_y, ymax + pad_y],
        aspect="auto",
        origin="lower",
        interpolation="bilinear",
        zorder=2,
    )
    im.set_clip_path(clip_patch)


def _draw_node_bar(
    ax: plt.Axes,
    x: float,
    y_bot: float,
    width: float,
    height: float,
    facecolor: str,
    edgecolor: str = "#1A1A1A",
    lw: float = 0.85,
) -> None:
    """绘制带细黑描边的节点竖条。"""
    rect = Rectangle(
        (x, y_bot),
        width,
        height,
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        zorder=5,
    )
    ax.add_patch(rect)


def build_figure() -> plt.Figure:
    palette = _resolve_colors()

    # 精确匹配原图纵横比 1799 / 808 = 2.2265
    fig = plt.figure(figsize=(13.36, 6.0), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.004, 0.012, 0.992, 0.976])
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(-0.02, 212.0)
    ax.axis("off")

    # 竖条横向坐标与宽度（精确还原原图 4 列比例）
    bar_w = 0.026
    x_c1 = 0.002
    x_c2 = 0.244
    x_c3 = 0.478
    x_c4 = 0.720

    # 顶部基准线
    y_top_ref = 210.0

    # --- 第 1 列：5 个输入源（总值 = 150.2） ---
    src_specs = [
        ("基础原料 A: 105.0 万吨", 105.0, palette["col1"][0]),
        ("基础原料 B: 39.1 万吨", 39.1, palette["col1"][1]),
        ("辅助能源 C: 4.4 万吨", 4.4, palette["col1"][2]),
        ("辅助能源 D: 1.5 万吨", 1.5, palette["col1"][3]),
        ("清洁能源 E: 0.2 万吨", 0.2, palette["col1"][4]),
    ]
    src_gaps = [20.5, 16.5, 11.0, 10.6]
    src_rects = []
    cur_top = y_top_ref
    for i, (label, val, col) in enumerate(src_specs):
        y_bot = cur_top - val
        src_rects.append((label, val, col, y_bot, cur_top))
        _draw_node_bar(ax, x_c1, y_bot, bar_w, val, col)
        cur_top = y_bot - (src_gaps[i] if i < len(src_gaps) else 0.0)

    # --- 第 2 列：一级中间体总量（150.2，显示为 151.0） ---
    hub_total = sum(v for _, v, _ in src_specs)  # 150.2
    hub_top = y_top_ref
    hub_bot = hub_top - hub_total
    _draw_node_bar(ax, x_c2, hub_bot, bar_w, hub_total, palette["hub"])

    # 流带：Col 1 -> Col 2（堆叠严格守恒）
    c2_cursor = hub_top
    for label, val, col, y_bot, y_top in src_rects:
        _draw_gradient_ribbon(
            ax,
            x_c1 + bar_w,
            y_bot,
            y_top,
            x_c2,
            c2_cursor - val,
            c2_cursor,
            col,
            palette["hub"],
            alpha=0.66,
        )
        c2_cursor -= val

    # --- 第 3 列：核心转化流向（106.7，显示 107.0） ---
    prod_specs = [
        ("主干产品 P1: 53.8 万吨", 53.8, palette["products"][0]),
        ("核心产品 P2: 17.4 万吨", 17.4, palette["products"][1]),
        ("衍生产品 P3: 7.5 万吨", 7.5, palette["products"][2]),
        ("衍生产品 P4: 6.1 万吨", 6.1, palette["products"][3]),
        ("衍生产品 P5: 6.1 万吨", 6.1, palette["products"][4]),
        ("衍生产品 P6: 4.2 万吨", 4.2, palette["products"][5]),
        ("专用模块 P7: 3.7 万吨", 3.7, palette["products"][6]),
        ("直供通道 P8: 3.5 万吨", 3.5, palette["products"][7]),
        ("配套组件 P9: 3.3 万吨", 3.3, palette["products"][8]),
        ("副产输出 P10: 0.6 万吨", 0.6, palette["products"][9]),
        ("工艺损耗 P11: 0.5 万吨", 0.5, palette["products"][10]),
    ]
    core_total = sum(v for _, v, _ in prod_specs)  # 106.7
    other_val = hub_total - core_total             # 43.5
    other_display_h = 44.2

    split_top = y_top_ref
    split_bot = split_top - core_total
    _draw_node_bar(ax, x_c3, split_bot, bar_w, core_total, palette["split"])

    # 流带：Col 2 (上部) -> Col 3
    _draw_gradient_ribbon(
        ax,
        x_c2 + bar_w,
        split_bot,
        split_top,
        x_c3,
        split_bot,
        split_top,
        palette["hub"],
        palette["split"],
        alpha=0.72,
    )

    # --- 第 4 列：11 个核心产品节点 ---
    prod_gap = 5.1
    p_rects = []
    cur_p_top = y_top_ref
    for i, (label, val, col) in enumerate(prod_specs):
        y_bot = cur_p_top - val
        p_rects.append((label, val, col, y_bot, cur_p_top))
        _draw_node_bar(ax, x_c4, y_bot, bar_w, val, col)
        cur_p_top = y_bot - (prod_gap if i < len(prod_specs) - 1 else 0.0)

    # 流带：Col 3 -> Col 4 (11 条丝滑渐变 S 曲线)
    c3_cursor = split_top
    for label, val, col, y_bot, y_top in p_rects:
        _draw_gradient_ribbon(
            ax,
            x_c3 + bar_w,
            c3_cursor - val,
            c3_cursor,
            x_c4,
            y_bot,
            y_top,
            palette["split"],
            col,
            alpha=0.68,
        )
        c3_cursor -= val

    # --- 底部直通流带：Col 2 (下部) -> Col 4 底部「其他应用与损耗」 ---
    other_bot = 0.0
    other_top = other_bot + other_display_h
    _draw_node_bar(ax, x_c4, other_bot, bar_w, other_display_h, palette["other"])
    _draw_gradient_ribbon(
        ax,
        x_c2 + bar_w,
        hub_bot,
        hub_bot + other_val,
        x_c4,
        other_bot,
        other_top,
        palette["hub"],
        palette["other"],
        alpha=0.58,
    )

    # 柔和白色微光晕，确保穿过青色细流带的标签极其清晰
    halo = [pe.withStroke(linewidth=2.4, foreground="#FFFFFF", alpha=0.82)]

    # --- 精细排版零重叠标签 ---
    # 1. 第 1 列右侧标签
    for i, (label, val, col, y_bot, y_top) in enumerate(src_rects):
        yc = 0.5 * (y_bot + y_top)
        if i == 3:
            yc += 0.2
        elif i == 4:
            yc += 0.8
        txt_kwargs = dict(
            ha="left",
            va="center",
            fontsize=12.4,
            color="#1A1A1A",
            fontweight="normal",
            zorder=8,
        )
        if i >= 2:
            txt_kwargs["path_effects"] = halo
        ax.text(x_c1 + bar_w + 0.012, yc, label, **txt_kwargs)

    # 2. 第 2 列竖排白字标签
    ax.text(
        x_c2 + bar_w * 0.5,
        0.5 * (hub_bot + hub_top),
        "一级中间体总量: 151.0 万吨",
        ha="center",
        va="center",
        rotation=90,
        fontsize=12.2,
        color="#FFFFFF",
        fontweight="bold",
        zorder=8,
    )

    # 3. 第 3 列竖排白字标签
    ax.text(
        x_c3 + bar_w * 0.5,
        0.5 * (split_bot + split_top) + 3.0,
        "核心转化流向: 107.0 万吨",
        ha="center",
        va="center",
        rotation=90,
        fontsize=11.6,
        color="#FFFFFF",
        fontweight="bold",
        zorder=8,
    )

    # 4. 第 4 列 11 个核心产品标签（精确避让，零重叠，行距舒展！）
    label_y_centers = [0.5 * (yb + yt) for _, _, _, yb, yt in p_rects]
    min_gap = 8.4
    for i in range(len(label_y_centers) - 2, -1, -1):
        if label_y_centers[i] - label_y_centers[i + 1] < min_gap:
            label_y_centers[i] = label_y_centers[i + 1] + min_gap
    label_y_centers[10] = p_rects[10][3] - 0.6
    label_y_centers[9] = max(p_rects[9][3] + 0.6, label_y_centers[10] + 8.0)
    label_y_centers[8] = max(0.5 * (p_rects[8][3] + p_rects[8][4]), label_y_centers[9] + 8.2)
    label_y_centers[7] = max(0.5 * (p_rects[7][3] + p_rects[7][4]), label_y_centers[8] + 8.2)

    for (label, _, _, _, _), yc in zip(p_rects, label_y_centers):
        ax.text(
            x_c4 + bar_w + 0.012,
            yc,
            label,
            ha="left",
            va="center",
            fontsize=11.4,
            color="#1A1A1A",
            fontweight="normal",
            zorder=8,
        )

    # 5. 第 4 列底部「其他应用与损耗」标签
    ax.text(
        x_c4 + bar_w + 0.012,
        0.5 * (other_bot + other_top),
        "其他应用与损耗：\n44.2 万吨",
        ha="left",
        va="center",
        fontsize=12.6,
        color="#1A1A1A",
        fontweight="normal",
        linespacing=1.35,
        zorder=8,
    )

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "out.png"
    )
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
