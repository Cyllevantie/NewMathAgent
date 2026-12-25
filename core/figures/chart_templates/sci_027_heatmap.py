# -*- coding: utf-8 -*-
"""1:1 像素级复刻模板 d00027：多站点—多类别事件检出率高密带数值矩阵热图"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_colormap, get_palette
except Exception:
    get_palette = None
    get_colormap = None

# 全局字体与排版设置（零 RuntimeWarning）
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# 从原图色条精确采样的连续色阶（0 -> 100）
_ORIG_CMAP_STOPS = [
    (0.00, "#045375"),
    (0.10, "#096983"),
    (0.20, "#088F99"),
    (0.30, "#58B09F"),
    (0.40, "#94CEA1"),
    (0.50, "#DEDA9E"),
    (0.60, "#FABD8D"),
    (0.70, "#F27C71"),
    (0.80, "#E65973"),
    (0.92, "#DC3977"),
    (1.00, "#DC3977"),
]

# 从原图顶部通道条精确采样的默认三色
_ORIG_BAR_COLORS = ["#91E3FE", "#E291FE", "#FE91AD"]


def _hex_to_tint(color: str, factor: float = 0.45) -> str:
    """将颜色向纯白线性混合，生成协调的高亮浅底色条。"""
    rgb = np.array(mcolors.to_rgb(color))
    mixed = rgb * (1.0 - factor) + np.ones(3) * factor
    return mcolors.to_hex(np.clip(mixed, 0.0, 1.0))


def _resolve_colors():
    """解析实时换色环境变量；默认严格忠实原图配色。"""
    use_custom_pal = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_custom_pal and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = (pal * 3)[:3]
        bar_colors = [_hex_to_tint(pal[i], factor=0.38) for i in range(3)]
    else:
        bar_colors = list(_ORIG_BAR_COLORS)

    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        cmap = None
        if get_colormap is not None:
            try:
                cmap = get_colormap(cmap_env)
            except Exception:
                cmap = None
        if cmap is None:
            try:
                cmap = plt.get_cmap(cmap_env)
            except Exception:
                cmap = None
        if cmap is None:
            cmap = mcolors.LinearSegmentedColormap.from_list("orig_hm", _ORIG_CMAP_STOPS, N=512)
    else:
        cmap = mcolors.LinearSegmentedColormap.from_list("orig_hm", _ORIG_CMAP_STOPS, N=512)

    return bar_colors, cmap


def _relative_luminance(rgba) -> float:
    """根据 sRGB 感知亮度公式计算背景明度。"""
    r, g, b = rgba[:3]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _fmt_val(v: float) -> str:
    """整数去小数点，其余保留一位小数。"""
    if v <= 0.0:
        return ""
    if abs(v - round(v)) < 1e-6:
        return f"{int(round(v))}"
    return f"{v:.1f}"


def _build_data():
    """构造 12×(10+10+6) 脱敏合成事件检出率矩阵（百分比），精确匹配原图稀疏度与峰值分布。"""
    row_labels = [
        ("核心事件 S-01", False),
        ("告警 A1", False),
        ("告警 A2", False),
        ("脉冲 P1", False),
        ("脉冲 P2", False),
        ("复合低频扰动模式 H6", False),
        ("复合低频扰动模式 H7", False),
        ("复合高频谐振模式 G8", False),
        ("泛化噪声簇 N0", False),
        ("持续性信道失真信号 D1", False),
        ("周期性流量尖峰事件 R1", False),
        ("瞬态中断事件 E1", False),
    ]

    tp_10 = ["基线", "4日", "7日", "14日", "21日", "28日", "3月", "6月", "9月", "12月"]
    tp_6 = ["基线", "4日", "7日", "14日", "21日", "28日"]

    mat_a = np.array([
        [0.8, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        [0.0, 0.2, 0.0, 0.0, 0.0, 0.0, 0.4, 0.3, 0.0, 0.8],
        [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        [18.6, 21.0, 16.0, 8.6, 13.0, 7.5, 2.2, 1.5, 1.4, 1.2],
        [1.4, 1.1, 1.8, 4.3, 9.1, 4.4, 0.0, 0.0, 0.0, 0.3],
        [0.4, 0.5, 0.8, 2.3, 2.9, 0.3, 0.0, 0.0, 0.0, 0.0],
        [0.2, 0.0, 0.0, 0.0, 0.0, 0.0, 0.3, 0.0, 0.0, 0.4],
        [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        [10.4, 10.9, 13.6, 10.5, 14.1, 6.3, 11.2, 7.8, 9.5, 8.0],
        [0.3, 0.2, 0.0, 0.0, 0.0, 1.0, 0.4, 0.0, 0.0, 0.3],
        [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        [0.2, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
    ], dtype=float)

    mat_b = np.array([
        [94.2, 89.6, 87.9, 81.8, 72.5, 67.8, 0.7, 0.9, 0.3, 0.6],
        [2.6, 4.9, 9.3, 10.0, 16.5, 4.2, 0.3, 0.0, 0.4, 0.0],
        [0.2, 0.0, 0.3, 0.6, 1.2, 0.4, 0.0, 0.0, 0.0, 0.0],
        [3.2, 4.0, 4.4, 3.0, 6.8, 3.4, 0.0, 0.3, 0.4, 0.0],
        [0.5, 0.9, 0.8, 1.6, 7.9, 2.0, 0.3, 0.4, 0.0, 0.3],
        [0.2, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 0.3, 1.2, 0.0, 0.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        [2.5, 2.3, 1.7, 1.2, 4.5, 1.8, 0.6, 0.5, 0.9, 0.8],
        [0.6, 1.0, 0.9, 0.0, 2.1, 0.8, 0.0, 0.3, 0.0, 0.0],
        [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.4],
        [2.1, 2.5, 2.8, 3.3, 0.0, 1.4, 5.6, 4.2, 4.4, 5.9],
    ], dtype=float)

    mat_c = np.array([
        [87.0, 91.6, 83.8, 74.9, 69.5, 58.4],
        [13.0, 22.8, 20.1, 42.6, 46.2, 31.4],
        [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        [1.4, 3.9, 3.7, 3.3, 0.0, 21.3],
        [2.5, 2.4, 1.4, 5.1, 2.8, 20.9],
        [0.0, 0.0, 2.7, 1.8, 0.0, 0.0],
        [1.4, 0.0, 0.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        [2.7, 7.4, 3.9, 0.0, 2.6, 5.4],
        [0.0, 0.0, 0.0, 0.0, 2.8, 0.0],
        [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
    ], dtype=float)

    blocks = [
        ("站点组 A", tp_10, mat_a),
        ("站点组 B", tp_10, mat_b),
        ("站点组 C", tp_6, mat_c),
    ]
    return row_labels, blocks


def build_figure() -> plt.Figure:
    """绘制 1:1 复刻高密带数值矩阵热图。"""
    bar_colors, cmap = _resolve_colors()
    row_labels, blocks = _build_data()

    # 原图尺寸 2292x868，纵横比 2.6406
    fig = plt.figure(figsize=(11.46, 4.34), dpi=240, facecolor="#FFFFFF")

    # 精确对应原图像素布局（归一化到 [0,1]）
    hm_y0 = 0.2062
    hm_h = 0.6290
    bar_y0 = 0.8410
    bar_h = 0.0334

    block_geom = [
        (0.2849, 0.2605),  # 10 列
        (0.5471, 0.2609),  # 10 列
        (0.8098, 0.1566),  # 6 列
    ]

    norm = mcolors.Normalize(vmin=0.0, vmax=100.0)
    n_rows = len(row_labels)

    for b_idx, ((title, x_labels, mat), (bx, bw)) in enumerate(zip(blocks, block_geom)):
        n_cols = mat.shape[1]

        # 顶部通道分类色条
        ax_bar = fig.add_axes([bx, bar_y0, bw, bar_h])
        ax_bar.set_xlim(0, n_cols)
        ax_bar.set_ylim(0, 1)
        ax_bar.set_facecolor(bar_colors[b_idx])
        for c_idx in range(1, n_cols):
            ax_bar.plot([c_idx, c_idx], [0, 1], color="#FFFFFF", alpha=0.14, linewidth=0.55)
        for sp in ax_bar.spines.values():
            sp.set_visible(False)
        ax_bar.set_xticks([])
        ax_bar.set_yticks([])

        # 分组标题
        fig.text(
            bx + bw * 0.5,
            bar_y0 + bar_h + 0.018,
            title,
            ha="center",
            va="bottom",
            fontsize=10.5,
            fontweight="normal",
            color="#111827",
        )

        # 主热图矩阵
        ax = fig.add_axes([bx, hm_y0, bw, hm_h])
        ax.imshow(
            mat,
            cmap=cmap,
            norm=norm,
            aspect="auto",
            interpolation="nearest",
        )

        # 细微单元格分隔线，增强矩阵网格精致感
        for r_idx in range(n_rows - 1):
            ax.axhline(r_idx + 0.5, color="#FFFFFF", alpha=0.06, linewidth=0.45)
        for c_idx in range(n_cols - 1):
            ax.axvline(c_idx + 0.5, color="#FFFFFF", alpha=0.06, linewidth=0.45)

        # 单元格自适应黑白数值标注
        for r_idx in range(n_rows):
            for c_idx in range(n_cols):
                val = mat[r_idx, c_idx]
                txt = _fmt_val(val)
                if not txt:
                    continue
                # 单元格自适应黑白数值标注：默认原图色阶按数值阈值(>40黑字)1:1匹配原图，自定义色图按感知亮度自适应
                if os.environ.get("NMA_FIG_CMAP", "").strip():
                    rgba = cmap(norm(val))
                    txt_color = "#111111" if _relative_luminance(rgba) > 0.42 else "#FFFFFF"
                else:
                    txt_color = "#111111" if val >= 40.0 else "#FFFFFF"
                ax.text(
                    c_idx,
                    r_idx,
                    txt,
                    ha="center",
                    va="center",
                    fontsize=7.35,
                    color=txt_color,
                    fontweight="normal",
                )

        # 黑色纤细外框
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_color("#111111")
            sp.set_linewidth(0.85)

        # X 轴倾斜标签
        ax.set_xticks(np.arange(n_cols))
        ax.set_xticklabels(
            x_labels,
            rotation=45,
            ha="right",
            va="top",
            rotation_mode="anchor",
            fontsize=8.6,
            color="#111827",
        )
        ax.tick_params(axis="x", which="both", length=0, pad=4)

        # 左侧仅第一块显示行标签
        if b_idx == 0:
            ax.set_yticks(np.arange(n_rows))
            ax.set_yticklabels([lbl for lbl, _ in row_labels], fontsize=9.0, color="#111827")
            for tick_lbl, (_, is_italic) in zip(ax.get_yticklabels(), row_labels):
                if is_italic:
                    tick_lbl.set_fontstyle("italic")
            ax.tick_params(axis="y", which="both", length=0, pad=6)
        else:
            ax.set_yticks([])

    # 左侧通道标签（与顶部色条齐平）
    fig.text(
        block_geom[0][0] - 0.0085,
        bar_y0 + bar_h * 0.5,
        "采样通道",
        ha="right",
        va="center",
        fontsize=9.0,
        color="#111827",
    )

    # 左上角面板标号 c
    fig.text(
        0.032,
        0.905,
        "c",
        ha="left",
        va="center",
        fontsize=12.5,
        fontweight="bold",
        color="#000000",
    )

    # 左侧纵向连续色条（精确对应原图位置与比例）
    cb_x0 = 0.0332
    cb_w = 0.0146
    cb_y0 = 0.5220
    cb_h = 0.2190
    cax = fig.add_axes([cb_x0, cb_y0, cb_w, cb_h])
    grad = np.linspace(0.0, 100.0, 512).reshape(-1, 1)
    cax.imshow(
        grad,
        cmap=cmap,
        norm=norm,
        aspect="auto",
        origin="lower",
        extent=[0, 1, 0, 100],
        interpolation="bilinear",
    )
    cax.set_xticks([])
    cax.set_yticks([0, 20, 40, 60, 80, 100])
    cax.yaxis.tick_right()
    cax.set_yticklabels(["0", "20", "40", "60", "80", "100"], fontsize=8.8, color="#111827")
    cax.tick_params(axis="y", which="both", length=2.2, width=0.6, color="#333333", pad=3.5)
    for sp in cax.spines.values():
        sp.set_visible(True)
        sp.set_color("#222222")
        sp.set_linewidth(0.75)

    # 色条上方两行标题
    fig.text(
        cb_x0,
        cb_y0 + cb_h + 0.022,
        "样本检出\n占比 (%)",
        ha="left",
        va="bottom",
        fontsize=9.1,
        color="#111827",
        linespacing=1.22,
    )

    # 隐形角标锚点，确保 bbox_inches='tight' 后仍精确维持原图 2.64:1 宽幅比例与呼吸留白
    anchor_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    anchor_ax.set_axis_off()
    anchor_ax.plot([0.005, 0.995], [0.02, 0.98], alpha=0.0, color="#FFFFFF")

    return fig


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00027.png"
    )
    out_file = Path(out_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(
        str(out_file),
        dpi=240,
        bbox_inches="tight",
        pad_inches=0.03,
        facecolor="#FFFFFF",
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
