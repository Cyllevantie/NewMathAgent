"""1:1 复刻模板：多模块功能特征点阵气泡分类关联矩阵 (Nature Fig.1 风格)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
import numpy as np

# 兼容导入 NewMathAgent 实时调色板接口
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette

# 全局中文字体与排版设置
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors() -> list[str]:
    """默认忠实原图配色（珊瑚红/青蓝/湖绿），支持环境变量实时换色。"""
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        # 确保三类具有高区分度
        if len(pal) >= 3:
            return [pal[0], pal[1], pal[2]]
        return (pal + ["#E9604D", "#4CB3D4", "#0FA58E"])[:3]
    return ["#E9604D", "#4CB3D4", "#0FA58E"]


def _build_bubble_data(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """合成 50x42 的 (log10_count, is_calibrated) 矩阵，1:1 贴合原图稀疏度与热点列结构。"""
    n_core = 6
    n_ext = 44
    n_rows = n_core + n_ext  # 50
    n_cols = 42  # 19 + 1 + 22

    # 数值范围 0 (无点) 或 0.25 ~ 3.25 (对应 log10 样本量)
    val = np.zeros((n_rows, n_cols), dtype=float)
    # 标定状态：1.0 = 已标定 (实色), 0.0 = 未标定 (半透明浅色)
    cal = np.ones((n_rows, n_cols), dtype=float)

    # ---- 上组：核心域 6 行 (y=0..5 自上而下) ----
    # 第 0 行 (核心域-A1): 红点在 c=8, 14, 15; 青蓝点在 c=19; 绿点在 c=26-31, 33, 34, 37-39, 41
    for c, v in [(8, 1.95), (14, 1.75), (15, 1.85), (19, 1.85),
                 (26, 2.05), (27, 1.75), (28, 1.55), (29, 1.45), (30, 1.35), (31, 1.45),
                 (33, 1.65), (34, 1.55), (37, 1.85), (38, 1.45), (39, 1.75), (41, 2.1)]:
        val[0, c] = v
    # 第 1 行 (核心域-A2)
    for c, v in [(19, 1.65), (22, 0.85), (23, 1.15), (24, 1.15),
                 (27, 1.85), (29, 1.55), (31, 1.35), (32, 1.45),
                 (37, 1.45), (38, 1.65), (39, 1.85), (40, 1.65), (41, 2.15)]:
        val[1, c] = v
    # 第 2 行 (核心域-A3)
    for c, v in [(19, 1.55), (26, 1.35), (39, 1.55), (40, 1.45)]:
        val[2, c] = v
    # 第 3 行 (核心域-A4)
    for c, v in [(14, 0.65), (19, 1.70), (26, 1.15), (31, 1.25), (32, 0.95), (39, 2.05)]:
        val[3, c] = v
    # 第 4 行 (核心域-A5**): 浅色稀疏
    for c, v in [(26, 0.65), (31, 0.60), (32, 0.68), (39, 1.35)]:
        val[4, c] = v
        cal[4, c] = 0.0
    # 第 5 行 (核心域-A6**): 浅色稀疏
    for c, v in [(26, 0.58), (27, 0.58), (28, 0.55), (31, 0.68), (32, 0.65), (39, 1.28)]:
        val[5, c] = v
        cal[5, c] = 0.0

    # ---- 下组：扩展域 44 行 (r=6..49) ----
    # 第 6 行 (模块_B01，最密集主干行)
    for c in range(n_cols):
        if c == 19:
            val[6, c] = 2.85  # 青蓝列
        elif c in (0, 1, 2, 3, 5, 6, 7, 8, 10, 11, 12, 13, 14, 16, 17, 18):
            val[6, c] = rng.uniform(1.45, 2.85)
        elif c == 4:
            val[6, c] = 0.85
        elif c == 9:
            val[6, c] = 1.15
        elif c >= 20:
            val[6, c] = rng.uniform(1.75, 3.05)
    val[6, 2] = 3.05
    val[6, 8] = 3.15
    val[6, 16] = 3.00
    val[6, 17] = 2.95
    val[6, 18] = 2.75
    val[6, 26] = 3.15
    val[6, 27] = 3.05
    val[6, 39] = 2.95

    # 扩展域第 2~23 行 (r=7..28)：自然断点 + 清晰的纵向热点带
    hot_red = {1: 0.14, 2: 0.52, 5: 0.12, 6: 0.14, 7: 0.18, 8: 0.56, 14: 0.24, 16: 0.44, 17: 0.58, 18: 0.26}
    hot_grn = {
        20: 0.46, 21: 0.36, 22: 0.54, 23: 0.30, 24: 0.24,
        25: 0.50, 26: 0.44, 27: 0.72, 28: 0.62, 29: 0.58,
        30: 0.46, 31: 0.62, 32: 0.54, 33: 0.52, 34: 0.48,
        35: 0.24, 36: 0.40, 37: 0.46, 38: 0.64, 39: 0.84,
        40: 0.24, 41: 0.62,
    }
    for r in range(7, 29):
        row_scale = np.exp(-0.075 * (r - 7))
        # 红区
        for c in range(19):
            p = hot_red.get(c, 0.03) * (0.42 + 0.78 * row_scale)
            if r in (7, 8, 9):
                p = min(0.90, p * 1.45)
            if r in (19, 20, 21, 22, 23, 24, 25, 26, 27, 28):
                p *= 0.38
            if rng.random() < p:
                val[r, c] = np.clip(rng.uniform(0.45, 2.35) * (0.58 + 0.58 * row_scale), 0.40, 2.95)
        # 青蓝列
        if rng.random() < (0.78 if r < 18 else 0.35):
            val[r, 19] = np.clip(rng.uniform(0.55, 2.15) * (0.65 + 0.45 * row_scale), 0.45, 2.55)
        # 绿区
        for c in range(20, 42):
            p = hot_grn.get(c, 0.12) * (0.45 + 0.72 * row_scale)
            if r in (7, 8, 9, 11):
                p = min(0.92, p * 1.38)
            if r in (26, 27, 28):
                p *= 0.20
            if rng.random() < p:
                val[r, c] = np.clip(rng.uniform(0.50, 2.45) * (0.60 + 0.55 * row_scale), 0.42, 3.05)

    # 强化原图 r=7,8,9 的部分明显大点（避免整齐重复糖葫芦）
    for r, rc_list, gc_list in [
        (7, [1, 2, 7, 8, 16, 17, 18], [21, 22, 26, 27, 28, 29, 31, 32, 33, 37, 38, 39, 41]),
        (8, [2, 6, 8, 16, 17, 18], [21, 22, 26, 27, 28, 31, 32, 33, 37, 38, 39, 41]),
        (9, [2, 7, 8, 16, 17], [22, 27, 28, 29, 31, 32, 37, 38, 39, 41]),
    ]:
        for c in rc_list:
            val[r, c] = max(val[r, c], rng.uniform(1.35, 2.55))
        for c in gc_list:
            val[r, c] = max(val[r, c], rng.uniform(1.25, 2.55))
    # 制造几个视觉断点，更自然
    for r, c in [(10, 2), (12, 8), (14, 17), (16, 2), (17, 8), (11, 26), (13, 31), (15, 27)]:
        val[r, c] = 0.0
    val[7, 19] = 2.05
    val[8, 19] = 1.85
    val[9, 19] = 1.30
    val[10, 19] = 2.30
    val[11, 19] = 2.10
    val[12, 19] = 1.55
    for r in (16, 17, 20, 22):
        for c in (31, 32, 33, 38):
            if val[r, c] == 0 and rng.random() < 0.55:
                val[r, c] = rng.uniform(0.45, 1.05)
                cal[r, c] = 0.0

    # 扩展域第 24~44 行 (r=29..49，带 ** 标识，以浅色未标定为主，穿插少量深色已标定)
    for r in range(29, 50):
        row_scale = max(0.30, 1.0 - 0.032 * (r - 29))
        # 上半部分 r=29..34 仍有较高密度深色点
        is_mixed = r <= 34
        for c in (2, 8, 14, 17, 18):
            if rng.random() < (0.48 if is_mixed else 0.18):
                val[r, c] = rng.uniform(0.55, 1.85) * row_scale
                cal[r, c] = 1.0 if (is_mixed and rng.random() < 0.7) else (0.0 if rng.random() < 0.78 else 1.0)
        if rng.random() < 0.30:
            val[r, 19] = rng.uniform(0.5, 1.2)
            cal[r, 19] = 0.0 if rng.random() < 0.75 else 1.0
        for c in range(20, 42):
            p = hot_grn.get(c, 0.12) * (0.72 if is_mixed else 0.34)
            if c in (26, 27, 28, 31, 32, 37, 38, 39, 41):
                p *= 1.35
            if rng.random() < p:
                val[r, c] = rng.uniform(0.50, 2.25) * row_scale
                if is_mixed:
                    cal[r, c] = 1.0 if rng.random() < 0.68 else 0.0
                else:
                    cal[r, c] = 1.0 if (c in (22, 26, 27, 39, 41) and rng.random() < 0.32) else 0.0

    # 特意增强底部的几处典型视觉锚点（对应原图 Chloroflexota**, Verrucomicrobiota**, Nitrospirota**, Methylomirabilota**, shyB）
    for r, cols_dark in [
        (29, [23, 27, 28, 31, 34, 37, 38, 39, 41]),
        (30, [26, 27, 28, 31, 32, 37, 38, 39]),
        (31, [20, 26, 27, 28, 31, 32, 34, 37, 38, 39]),
        (32, [26, 27, 28, 29, 30, 31, 33, 37, 38, 39]),
        (33, [21, 22, 27, 28, 29, 30, 31, 32, 37, 38, 39]),
        (38, [14, 39]),
        (40, [23, 24, 26, 27, 39, 41]),
    ]:
        for c in cols_dark:
            val[r, c] = max(val[r, c], rng.uniform(1.1, 2.2))
            cal[r, c] = 1.0
    # 末尾几行在 r=39..49 保持 shyB 列 (c=39) 一串连续浅绿/深绿气泡
    for r in range(29, 50):
        if val[r, 39] == 0:
            val[r, 39] = rng.uniform(0.7, 1.8)
            cal[r, 39] = 0.0 if r >= 35 else 1.0

    return val, cal


def main() -> None:
    rng = np.random.default_rng(42)
    colors = _resolve_colors()
    c_dyn, c_mod, c_sta = colors[0], colors[1], colors[2]

    # 画布纵横比严格贴合原图 2166x1782 (ar = 1.215)
    fig = plt.figure(figsize=(11.0, 9.05), facecolor="#FFFFFF")

    # ==========================================================
    # 面板 a：顶部双并排水平堆叠条形图
    # ==========================================================
    tiers = ["核心域", "结构层", "模块层", "子群层", "聚类层", "终端层"]  # 自下而上
    y_pos = np.arange(len(tiers))

    # 左图数据：全集样本规模分布
    left_black = np.array([120, 287, 695, 1515, 5109, 16839], dtype=float)
    left_white = np.array([29, 92, 339, 1085, 4319, 15071], dtype=float)
    left_totals = left_black + left_white
    left_pcts = [80.5, 75.7, 67.2, 58.3, 54.2, 52.8]

    # 右图数据：活跃特征样本规模分布
    right_black = np.array([71, 173, 414, 880, 2386, 5557], dtype=float)
    right_white = np.array([49, 114, 281, 635, 2723, 11282], dtype=float)
    right_totals = right_black + right_white
    right_pcts = [59.2, 60.3, 59.6, 58.1, 46.7, 33.0]

    ax_a1 = fig.add_axes([0.088, 0.742, 0.388, 0.220])
    ax_a2 = fig.add_axes([0.555, 0.742, 0.388, 0.220])

    for ax, blk, wht, tot, pcts, title, leg_w, leg_b in [
        (ax_a1, left_black, left_white, left_totals, left_pcts,
         "全集样本规模分布", "其他样本", "活跃特征模块样本"),
        (ax_a2, right_black, right_white, right_totals, right_pcts,
         "活跃特征样本规模分布", "已标定样本", "未标定样本"),
    ]:
        ax.barh(y_pos, blk, height=0.82, color="#000000", edgecolor="#000000", linewidth=0.8)
        ax.barh(y_pos, wht, left=blk, height=0.82, color="#FFFFFF", edgecolor="#000000", linewidth=0.8)
        xmax = tot.max() * 1.29
        for yi, tv, pv in zip(y_pos, tot, pcts):
            ax.text(tv + tot.max() * 0.020, yi, f"{int(tv):,} ({pv:.1f}%)",
                    va="center", ha="left", fontsize=9.0, color="#111111")
        ax.set_yticks(y_pos)
        ax.set_yticklabels(tiers, fontsize=9.2, color="#111111")
        ax.tick_params(axis="y", length=0, pad=5)
        ax.set_xticks([])
        ax.set_xlim(0, xmax)
        ax.set_ylim(-0.62, 5.62)
        ax.set_title(title, fontsize=10.2, fontweight="bold", color="#111111", pad=6)
        for sp in ("top", "right", "bottom", "left"):
            ax.spines[sp].set_visible(False)

        # 右下角无框正方形图例
        handles = [
            mpatches.Patch(facecolor="#FFFFFF", edgecolor="#000000", linewidth=0.85, label=leg_w),
            mpatches.Patch(facecolor="#000000", edgecolor="#000000", linewidth=0.85, label=leg_b),
        ]
        leg = ax.legend(handles=handles, loc="lower right", bbox_to_anchor=(0.98, 0.01),
                        frameon=False, fontsize=8.8, handlelength=1.45, handleheight=1.45,
                        labelspacing=0.60, borderaxespad=0.2)
        for txt in leg.get_texts():
            txt.set_color("#111111")

    # ==========================================================
    # 面板 b：点阵气泡分类关联矩阵 (50 行 × 42 数据列，带分组间隙)
    # ==========================================================
    ax_b = fig.add_axes([0.118, 0.062, 0.708, 0.652])

    val, cal = _build_bubble_data(rng)

    # 行名称（核心域 6 行 + 扩展域 44 行）
    core_labels = [
        "核心域-A1", "核心域-A2", "核心域-A3",
        "核心域-A4", "核心域-A5**", "核心域-A6**",
    ]
    ext_labels = [
        "模块_B01", "模块_B02", "模块_B03", "模块_B04", "模块_B05",
        "模块_B06", "模块_B07", "模块_B08", "模块_B09", "模块_B10",
        "模块_B11", "模块_B12", "模块_B13", "模块_B14", "模块_B15",
        "模块_B16", "模块_B17", "模块_B18", "模块_B19", "模块_B20",
        "模块_B21", "模块_B22", "模块_B23",
        "扩展_C01**", "扩展_C02**", "扩展_C03**", "扩展_C04**", "扩展_C05**",
        "扩展_C06**", "扩展_C07**", "扩展_C08**", "扩展_C09**", "扩展_C10**",
        "扩展_C11**", "扩展_C12**", "扩展_C13**", "扩展_C14**", "扩展_C15**",
        "扩展_C16**", "扩展_C17**", "扩展_C18**", "扩展_C19**", "扩展_C20**",
        "扩展_C21**",
    ]
    row_labels = core_labels + ext_labels

    # Y 坐标：自上而下，core 与 ext 之间留出 1.3 个单位空隙
    n_core = len(core_labels)
    y_coords = []
    cur_y = 51.0
    for i in range(n_core):
        y_coords.append(cur_y)
        cur_y -= 1.0
    cur_y -= 1.15  # 两大域之间分隔空白
    for i in range(len(ext_labels)):
        y_coords.append(cur_y)
        cur_y -= 1.0
    y_coords = np.array(y_coords)

    # 列名称（19 + 1 + 22 = 42 列），类间留出约 1.1 个单位空隙
    cols_dyn = [f"dC{i:02d}" for i in range(1, 20)]
    cols_mod = ["qM01"]
    cols_sta = [f"sT{i:02d}" for i in range(1, 23)]
    col_labels = cols_dyn + cols_mod + cols_sta

    x_coords = []
    cur_x = 0.0
    for c in range(19):
        x_coords.append(cur_x)
        cur_x += 1.0
    cur_x += 0.95  # 第 1 类与第 2 类间隔
    x_coords.append(cur_x)
    cur_x += 1.95  # 第 2 类与第 3 类间隔
    for c in range(22):
        x_coords.append(cur_x)
        cur_x += 1.0
    x_coords = np.array(x_coords)

    # 绘制气泡（按类别和标定状态分组 scatter）
    for cat_idx, (c_start, c_end, col_hex) in enumerate([
        (0, 19, c_dyn),
        (19, 20, c_mod),
        (20, 42, c_sta),
    ]):
        xs_d, ys_d, ss_d = [], [], []
        xs_l, ys_l, ss_l = [], [], []
        for r in range(len(row_labels)):
            for c in range(c_start, c_end):
                v = val[r, c]
                if v <= 0.0:
                    continue
                # 气泡面积映射：覆盖原图从小点到几乎撑满格子的圆点
                area = 5.0 + (v ** 1.78) * 21.0
                if cal[r, c] >= 0.5:
                    xs_d.append(x_coords[c])
                    ys_d.append(y_coords[r])
                    ss_d.append(area)
                else:
                    xs_l.append(x_coords[c])
                    ys_l.append(y_coords[r])
                    ss_l.append(area)
        if xs_l:
            ax_b.scatter(xs_l, ys_l, s=ss_l, color=col_hex, alpha=0.33, edgecolors="none", zorder=2)
        if xs_d:
            ax_b.scatter(xs_d, ys_d, s=ss_d, color=col_hex, alpha=0.98, edgecolors="none", zorder=3)

    # 坐标轴刻度与标签
    ax_b.set_yticks(y_coords)
    ax_b.set_yticklabels(row_labels, fontsize=6.9, color="#1F2937")
    ax_b.set_xticks(x_coords)
    ax_b.set_xticklabels(col_labels, fontsize=7.6, color="#1F2937", rotation=90, style="italic")
    ax_b.tick_params(axis="both", length=2.8, width=0.65, color="#333333", pad=2.5)
    ax_b.set_xlim(-0.75, x_coords[-1] + 0.72)
    ax_b.set_ylim(y_coords[-1] - 0.80, y_coords[0] + 0.80)

    for sp in ("top", "right", "bottom", "left"):
        ax_b.spines[sp].set_visible(False)

    # ----------------------------------------------------------
    # 右侧分组边框（核心域 / 扩展域）
    # ----------------------------------------------------------
    def _add_group_box(ax: plt.Axes, y_top: float, y_bot: float, text: str) -> None:
        bbox = ax.get_position()
        y0_fig = bbox.y0 + (y_bot - ax.get_ylim()[0]) / (ax.get_ylim()[1] - ax.get_ylim()[0]) * bbox.height
        y1_fig = bbox.y0 + (y_top - ax.get_ylim()[0]) / (ax.get_ylim()[1] - ax.get_ylim()[0]) * bbox.height
        x0_fig = bbox.x1 + 0.005
        w_fig = 0.025
        rect = mpatches.FancyBboxPatch(
            (x0_fig, y0_fig), w_fig, y1_fig - y0_fig,
            boxstyle="square,pad=0", transform=fig.transFigure,
            facecolor="#FFFFFF", edgecolor="#111111", linewidth=1.0, clip_on=False,
        )
        fig.patches.append(rect)
        fig.text(x0_fig + w_fig * 0.5, (y0_fig + y1_fig) * 0.5, text,
                 ha="center", va="center", rotation=-90, fontsize=9.2, color="#111111")

    _add_group_box(ax_b, y_coords[0] + 0.50, y_coords[5] - 0.50, "核心域")
    _add_group_box(ax_b, y_coords[6] + 0.50, y_coords[-1] - 0.50, "扩展域")

    # ----------------------------------------------------------
    # 右侧三组纵向图例（零黑边，紧致 Nature 风格）
    # ----------------------------------------------------------
    lx = 0.866
    # 1. 特征类别
    h_cat = [
        Line2D([0], [0], marker="o", color="none", markeredgewidth=0, markerfacecolor=c_dyn, markersize=6.8, label="动态耦合类"),
        Line2D([0], [0], marker="o", color="none", markeredgewidth=0, markerfacecolor=c_mod, markersize=6.8, label="序列调制类"),
        Line2D([0], [0], marker="o", color="none", markeredgewidth=0, markerfacecolor=c_sta, markersize=6.8, label="稳态传输类"),
    ]
    leg1 = fig.legend(handles=h_cat, title="特征类别", loc="center left",
                      bbox_to_anchor=(lx, 0.495), frameon=False, fontsize=8.8,
                      title_fontsize=9.2, handletextpad=0.55, labelspacing=0.95)
    leg1._legend_box.align = "left"

    # 2. 标定状态
    h_cal = [
        Line2D([0], [0], marker="o", color="none", markeredgewidth=0, markerfacecolor="#000000", markersize=5.8, label="已标定"),
        Line2D([0], [0], marker="o", color="none", markeredgewidth=0, markerfacecolor="#B8B8B8", markersize=5.8, label="未标定"),
    ]
    leg2 = fig.legend(handles=h_cal, title="标定状态", loc="center left",
                      bbox_to_anchor=(lx, 0.358), frameon=False, fontsize=8.8,
                      title_fontsize=9.2, handletextpad=0.55, labelspacing=0.90)
    leg2._legend_box.align = "left"

    # 3. 样本规模
    h_sz = [
        Line2D([0], [0], marker="o", color="none", markeredgewidth=0, markerfacecolor="#000000",
               markersize=np.sqrt(5.0 + (1.0 ** 1.78) * 21.0), label="1"),
        Line2D([0], [0], marker="o", color="none", markeredgewidth=0, markerfacecolor="#000000",
               markersize=np.sqrt(5.0 + (2.0 ** 1.78) * 21.0), label="2"),
        Line2D([0], [0], marker="o", color="none", markeredgewidth=0, markerfacecolor="#000000",
               markersize=np.sqrt(5.0 + (3.0 ** 1.78) * 21.0), label="3"),
    ]
    leg3 = fig.legend(handles=h_sz, title=r"$\log_{10}$(样本量)", loc="center left",
                      bbox_to_anchor=(lx, 0.238), frameon=False, fontsize=8.8,
                      title_fontsize=9.2, handletextpad=0.80, labelspacing=1.08)
    leg3._legend_box.align = "left"

    # 面板角标 a, b
    fig.text(0.012, 0.980, "a", fontsize=13.5, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.012, 0.728, "b", fontsize=13.5, fontweight="bold", va="top", ha="left", color="#000000")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00042.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
