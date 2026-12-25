# -*- coding: utf-8 -*-
"""1:1 像素级复刻：Cancer Cell Fig1 (d00132)
脱敏主题：多模块系统异常分布结构图、复合故障占比饼图与多队列 OncoPrint 矩阵复合面板。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Wedge, Rectangle
import numpy as np

# 兼容导入 NewMathAgent 配色接口
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    def get_palette(name: str = "auto"):
        return ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(hx: str) -> tuple[float, float, float]:
    hx = hx.lstrip("#")
    return tuple(int(hx[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _rgb_to_hex(rgb: tuple[float, float, float]) -> str:
    return "#{:02X}{:02X}{:02X}".format(
        int(round(max(0.0, min(1.0, rgb[0])) * 255)),
        int(round(max(0.0, min(1.0, rgb[1])) * 255)),
        int(round(max(0.0, min(1.0, rgb[2])) * 255)),
    )


def _mix(hx: str, target: str = "#FFFFFF", frac: float = 0.5) -> str:
    c1 = _hex_to_rgb(hx)
    c2 = _hex_to_rgb(target)
    return _rgb_to_hex(tuple(a * (1.0 - frac) + b * frac for a, b in zip(c1, c2)))


def _resolve_colors() -> dict[str, str]:
    custom_on = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if custom_on:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
        c_mag = pal[0]
        c_purp = pal[1]
        c_org = pal[2]
        c_del = pal[3]
        return {
            "exon_pink": _mix(c_mag, "#FFFFFF", 0.62),
            "dom_gray": "#E6E5E9",
            "backbone": "#A8A8AE",
            "stem_red": c_mag,
            "pie_mag": c_mag,
            "pie_orchid": _mix(c_del, "#FFFFFF", 0.22),
            "pie_gray": "#929292",
            "pie_dark": "#1C1C1E",
            "mut_purple": c_purp,
            "amp_orange": c_org,
            "del_magenta": c_del,
            "bg_gray": "#E9E7EC",
            "ink": "#18181B",
            "ink_sub": "#3F3F46",
            "border": "#262626",
        }
    # 默认 100% 忠实原图 Cancer Cell 像素采样配色
    return {
        "exon_pink": "#F5C8DF",
        "dom_gray": "#E6E5E9",
        "backbone": "#A8A8AE",
        "stem_red": "#BE1314",
        "pie_mag": "#C74A96",
        "pie_orchid": "#C4599D",
        "pie_gray": "#929292",
        "pie_dark": "#1A1A1A",
        "mut_purple": "#504498",
        "amp_orange": "#F4A600",
        "del_magenta": "#D14699",
        "bg_gray": "#E9E7EC",
        "ink": "#18181B",
        "ink_sub": "#2F2F35",
        "border": "#2B2B2E",
    }


def _build_oncoprint_rgba(
    row_specs: list[tuple[str, float, str, str]],
    n_cols: int,
    colors: dict[str, str],
    rng: np.random.Generator,
    row_h_px: int = 20,
    gap_px: int = 3,
    group_gap_px: int = 9,
    split_idx: int = 6,
) -> tuple[np.ndarray, list[float]]:
    """生成高密度、瀑布排序真实的 OncoPrint RGBA 像素矩阵。
    row_specs: [(label, pct_0_100, color_key, group), ...]
    返回 (rgba_array, row_center_fracs_from_top)
    """
    n_rows = len(row_specs)
    # 先构造按样本列排序的 0/1 矩阵，再映射成像素行
    mat = np.zeros((n_rows, n_cols), dtype=np.uint8)

    # 生成各行的真实分布与温和共现相关性
    # 第 0 行：主模块异常 100%
    mat[0, :] = 1

    # 点状异常组（第 1..split_idx-1 行）
    # 以第 1 行（~47-57%）作为主导瀑布边界
    n1 = int(round(row_specs[1][1] / 100.0 * n_cols))
    mat[1, :n1] = 1

    # 其余点状行：在左段有较高密度、右段也有稀疏散点
    for r in range(2, split_idx):
        cnt = max(1, int(round(row_specs[r][1] / 100.0 * n_cols)))
        p_weights = np.linspace(2.6, 0.35, n_cols)
        # 与第 1 行右侧边界稍微错开，营造真实 OncoPrint 层次
        p_weights[:n1] *= 1.15
        p_weights /= p_weights.sum()
        idx = rng.choice(n_cols, size=min(cnt, n_cols), replace=False, p=p_weights)
        mat[r, idx] = 1

    # 幅值异常组（第 split_idx..n_rows-1 行）
    # 制造典型的左偏簇状分布（覆盖左 25–30%）与 GATE-A/GATE-B 强共缺失特征
    amp_cluster_n = int(round(0.26 * n_cols))
    cluster_mask = np.zeros(n_cols, dtype=float)
    cluster_mask[:amp_cluster_n] = np.linspace(3.4, 1.4, amp_cluster_n)
    cluster_mask[amp_cluster_n:] = np.linspace(0.55, 0.08, n_cols - amp_cluster_n)

    gate_a_idx = None
    for r in range(split_idx, n_rows):
        label, pct, ckey, _ = row_specs[r]
        cnt = max(1, int(round(pct / 100.0 * n_cols)))
        if label == "GATE-A":
            pw = cluster_mask.copy()
            pw[: int(0.14 * n_cols)] *= 1.45
            pw /= pw.sum()
            idx = rng.choice(n_cols, size=min(cnt, n_cols), replace=False, p=pw)
            mat[r, idx] = 1
            gate_a_idx = idx
        elif label == "GATE-B" and gate_a_idx is not None:
            # GATE-B 与 GATE-A 高度共发生（约 82% 重合）
            shared_n = min(len(gate_a_idx), int(round(cnt * 0.85)))
            shared = rng.choice(gate_a_idx, size=shared_n, replace=False)
            mat[r, shared] = 1
            rem = cnt - shared_n
            if rem > 0:
                avail = np.where(mat[r] == 0)[0]
                pw = cluster_mask[avail]
                pw /= pw.sum()
                extra = rng.choice(avail, size=min(rem, len(avail)), replace=False, p=pw)
                mat[r, extra] = 1
        elif ckey == "amp_orange":
            pw = cluster_mask.copy()
            pw[: int(0.24 * n_cols)] *= 1.5
            pw /= pw.sum()
            idx = rng.choice(n_cols, size=min(cnt, n_cols), replace=False, p=pw)
            mat[r, idx] = 1
        else:
            pw = cluster_mask.copy()
            pw[: int(0.20 * n_cols)] *= 1.4
            pw /= pw.sum()
            idx = rng.choice(n_cols, size=min(cnt, n_cols), replace=False, p=pw)
            mat[r, idx] = 1

    # 按标准 OncoPrint 瀑布规则排序：主行 CTRL-A 居左，幅值行呈高密度左偏条码簇（避免死板实心色块）
    sort_keys = np.zeros(n_cols, dtype=np.float64)
    sort_keys += mat[1] * 100.0
    if n_rows > split_idx:
        sort_keys += mat[split_idx] * 16.0
    if n_rows > split_idx + 1:
        sort_keys += mat[split_idx + 1] * 10.0
    if n_rows > split_idx + 2:
        sort_keys += mat[split_idx + 2] * 8.0
    for r in range(2, split_idx):
        sort_keys += mat[r] * (9.0 / max(1, r - 1))
    sort_keys += rng.uniform(0.0, 68.0, size=n_cols)
    order = np.argsort(-sort_keys, kind="mergesort")
    mat = mat[:, order]

    # 在第 1 行左段引入极细微的真实样本间隔感（~2% 极细白/灰竖缝），避免像纯色长条
    ctrl_ones = np.where(mat[1] == 1)[0]
    if len(ctrl_ones) > 20:
        n_slits = max(4, int(round(len(ctrl_ones) * 0.045)))
        slit_idx = rng.choice(ctrl_ones, size=n_slits, replace=False)
        mat[1, slit_idx] = 0

    # 计算总像素高度
    total_h = n_rows * row_h_px + (n_rows - 2) * gap_px + group_gap_px
    rgba = np.ones((total_h, n_cols, 4), dtype=np.float32)  # 白色间隙底

    bg_rgb = _hex_to_rgb(colors["bg_gray"])
    row_centers_frac: list[float] = []
    y_cur = 0
    for r in range(n_rows):
        fg_rgb = _hex_to_rgb(colors[row_specs[r][2]])
        # 铺底色
        rgba[y_cur:y_cur + row_h_px, :, :3] = bg_rgb
        rgba[y_cur:y_cur + row_h_px, :, 3] = 1.0
        # 铺异常条
        mask = mat[r] == 1
        rgba[y_cur:y_cur + row_h_px, mask, :3] = fg_rgb
        row_centers_frac.append((y_cur + row_h_px * 0.5) / total_h)
        y_cur += row_h_px + (group_gap_px if r == split_idx - 1 else gap_px)

    return rgba, row_centers_frac


def draw_panel_a(fig: plt.Figure, colors: dict[str, str]) -> None:
    """绘制 Panel A：系统模块结构与异常位点棒棒糖图。"""
    ax = fig.add_axes([0.004, 0.678, 0.440, 0.312])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # 面板标签 A
    fig.text(0.005, 0.985, "A", fontsize=17.5, fontweight="bold", color=colors["ink"], va="top", ha="left")

    # 骨干条位置
    y_mid = 0.140
    bar_h = 0.172
    y_bot = y_mid - bar_h * 0.5
    y_top = y_mid + bar_h * 0.5

    # 贯穿灰色底轴
    ax.add_patch(Rectangle((0.002, y_mid - 0.017), 0.975, 0.034, facecolor=colors["backbone"], edgecolor="none", zorder=1))

    # 7 个结构模块块 (x0, x1, color_key, title, n_left, n_right, multiline)
    blocks = [
        (0.010, 0.142, "dom_gray", "接入域", "", "", False),
        (0.150, 0.192, "dom_gray", "桥\n接", "", "", True),
        (0.200, 0.344, "exon_pink", "模块 18", "688", "728", False),
        (0.352, 0.472, "exon_pink", "模块 19", "729", "761", False),
        (0.480, 0.668, "exon_pink", "模块 20", "762", "823", False),
        (0.676, 0.786, "exon_pink", "模块 21", "824", "875", False),
        (0.794, 0.966, "dom_gray", "模块 22–31", "876", "1255", False),
    ]
    for x0, x1, ckey, title, nl, nr, is_ml in blocks:
        ax.add_patch(
            Rectangle(
                (x0, y_bot),
                x1 - x0,
                bar_h,
                facecolor=colors[ckey],
                edgecolor=colors["border"],
                linewidth=1.35,
                zorder=3,
            )
        )
        xc = 0.5 * (x0 + x1)
        if is_ml:
            ax.text(xc, y_mid, title, fontsize=8.1, color="#52525B", ha="center", va="center", linespacing=1.06, zorder=4)
        else:
            ty = y_mid + 0.012 if nl else y_mid
            fs = 8.8 if (x1 - x0) >= 0.10 else 8.0
            ax.text(xc, ty, title, fontsize=fs, color="#52525B", ha="center", va="center", zorder=4)
        if nl:
            ax.text(x0 + 0.008, y_bot + 0.020, nl, fontsize=6.6, color="#27272A", ha="left", va="bottom", zorder=4)
        if nr:
            ax.text(x1 - 0.008, y_bot + 0.020, nr, fontsize=6.6, color="#27272A", ha="right", va="bottom", zorder=4)

    # 棒棒糖数据：比例映射为垂直高度（40.7% -> y=0.955）
    # (x_pos, pct, dot_y, polyline_pts, label_text, lx, ly, ha, va)
    lollipops = [
        # 模块 18
        (0.264, 4.0,  y_top + 0.095, None, "F18-D1 4%",     0.248, y_top + 0.095, "right", "center"),
        (0.266, 10.3, y_top + 0.245, None, "F18-A 10.3%",   0.250, y_top + 0.245, "right", "center"),
        (0.304, 40.7, 0.955,         None, "F18-M 40.7%",   0.321, 0.955,         "left",  "center"),
        (0.336, 1.6,  y_top + 0.044,
         [(0.336, y_top + 0.044), (0.354, y_top + 0.078), (0.354, y_top + 0.092)],
         "F18-S\n1.6%", 0.354, y_top + 0.104, "center", "bottom"),
        # 模块 19
        (0.402, 1.7,  y_top + 0.046,
         [(0.402, y_top + 0.046), (0.418, y_top + 0.100), (0.418, y_top + 0.255)],
         "F19-dup\n1.7%", 0.418, y_top + 0.268, "center", "bottom"),
        (0.426, 3.1,  y_top + 0.074,
         [(0.426, y_top + 0.074), (0.456, y_top + 0.074)],
         "F19-L\n3.1%", 0.460, y_top + 0.074, "left", "center"),
        # 模块 20
        (0.518, 20.7, y_top + 0.455, None, "F20-S 20.7%",   0.500, y_top + 0.455, "right", "center"),
        (0.526, 4.0,  y_top + 0.096,
         [(0.526, y_top + 0.096), (0.562, y_top + 0.155), (0.562, y_top + 0.285)],
         "F20-V\n4%", 0.562, y_top + 0.298, "center", "bottom"),
        (0.588, 2.8,  y_top + 0.068,
         [(0.588, y_top + 0.068), (0.648, y_top + 0.255), (0.648, y_top + 0.398)],
         "F20-M 2.8%", 0.656, y_top + 0.405, "left", "center"),
        (0.616, 3.4,  y_top + 0.080,
         [(0.616, y_top + 0.080), (0.678, y_top + 0.228), (0.678, y_top + 0.312)],
         "F20-R 3.4%", 0.686, y_top + 0.320, "left", "center"),
        (0.634, 1.7,  y_top + 0.044,
         [(0.634, y_top + 0.044), (0.702, y_top + 0.184), (0.702, y_top + 0.228)],
         "F20-G 1.7%", 0.710, y_top + 0.236, "left", "center"),
        (0.652, 3.0,  y_top + 0.072,
         [(0.652, y_top + 0.072), (0.728, y_top + 0.136)],
         "F20-C 3%", 0.735, y_top + 0.144, "left", "center"),
    ]

    red = colors["stem_red"]
    for xp, pct, dy, leader, txt, lx, ly, ha, va in lollipops:
        # 垂直茎
        ax.plot([xp, xp], [y_top, dy], color=red, linewidth=1.05, zorder=5)
        # 折线引导（如有）
        if leader is not None:
            xs = [p[0] for p in leader]
            ys = [p[1] for p in leader]
            ax.plot(xs, ys, color=red, linewidth=0.9, zorder=5)
        # 圆头
        ax.scatter([xp], [dy], s=26, color=red, edgecolor="none", zorder=6)
        # 标签
        ax.text(
            lx, ly, txt,
            fontsize=8.1, color=colors["ink"],
            ha=ha, va=va, linespacing=1.08, zorder=7,
        )


def draw_panel_b(fig: plt.Figure, colors: dict[str, str]) -> None:
    """绘制 Panel B：复合故障模式占比饼图与四向典型组合说明。"""
    fig.text(0.005, 0.634, "B", fontsize=17.5, fontweight="bold", color=colors["ink"], va="top", ha="left")

    # 精确正方形坐标轴绘制绝对正圆饼图（与底部文字留出充足白边，绝不重叠）
    fig_w, fig_h = fig.get_size_inches()
    r_in = 1.18
    ax_w = (2.0 * r_in * 1.08) / fig_w
    ax_h = (2.0 * r_in * 1.08) / fig_h
    cx_fig = 0.2155
    cy_fig = 0.432
    ax = fig.add_axes([cx_fig - ax_w * 0.5, cy_fig - ax_h * 0.5, ax_w, ax_h])
    ax.set_xlim(-1.08, 1.08)
    ax.set_ylim(-1.08, 1.08)
    ax.set_aspect("equal")
    ax.axis("off")

    # 饼图扇区（起点 93° 逆时针排布，与原图 1:1 角度一致）
    vals = [33.0, 31.0, 9.0, 27.0]
    slice_colors = [
        colors["pie_mag"],     # 左上 33%
        colors["pie_orchid"],  # 下方 31%
        colors["pie_dark"],    # 右下 9%
        colors["pie_gray"],    # 右上 27%
    ]
    start_ang = 93.0
    for val, fc in zip(vals, slice_colors):
        sweep = 360.0 * (val / 100.0)
        wedge = Wedge(
            (0.0, 0.0), 1.0, start_ang, start_ang + sweep,
            facecolor=fc, edgecolor="#FFFFFF", linewidth=2.2, zorder=2
        )
        ax.add_patch(wedge)
        start_ang += sweep

    # 外部四向说明文字（使用全局 fig 坐标确保精确布局且与饼图边缘留足呼吸空间）
    # 1) 左上 33%
    tx, ty = 0.068, 0.566
    fig.text(tx, ty, "复合型 + 复合型", fontsize=11.0, fontweight="bold", color=colors["pie_mag"], ha="center", va="bottom")
    fig.text(tx, ty - 0.004, "33%", fontsize=11.2, fontweight="bold", color=colors["pie_mag"], ha="center", va="top")
    fig.text(tx, ty - 0.036, "典型故障对：", fontsize=9.0, fontweight="bold", color=colors["ink"], ha="center", va="top")
    fig.text(
        tx, ty - 0.064,
        "F18-M + F20-S\nF20-S + F20-V\nF20-S + F18-S",
        fontsize=9.6, color=colors["pie_mag"], ha="center", va="top", linespacing=1.38
    )

    # 2) 右上 27%
    tx, ty = 0.368, 0.580
    fig.text(tx, ty, "复合型 + 标准/", fontsize=10.6, fontweight="bold", color=colors["pie_gray"], ha="center", va="bottom")
    fig.text(tx, ty - 0.004, "类标准型\n27%", fontsize=10.6, fontweight="bold", color=colors["pie_gray"], ha="center", va="top", linespacing=1.22)
    fig.text(tx, ty - 0.059, "典型故障对：", fontsize=9.0, fontweight="bold", color=colors["ink"], ha="center", va="top")
    fig.text(
        tx, ty - 0.087,
        "F18-M + L833\nF18-A + L858\nF20-R + L861",
        fontsize=9.6, color=colors["pie_gray"], ha="center", va="top", linespacing=1.38
    )

    # 3) 右下 9%
    tx, ty = 0.380, 0.354
    fig.text(tx, ty, "复合型 +\n其他主模块", fontsize=10.0, fontweight="bold", color=colors["pie_dark"], ha="center", va="bottom", linespacing=1.18)
    fig.text(tx, ty - 0.005, "9%", fontsize=10.8, fontweight="bold", color=colors["pie_dark"], ha="center", va="top")
    fig.text(tx, ty - 0.036, "典型故障对：", fontsize=8.8, fontweight="bold", color=colors["ink"], ha="center", va="top")
    fig.text(
        tx, ty - 0.064,
        "F20-M + H773\nF20-S + S784",
        fontsize=9.4, color=colors["pie_dark"], ha="center", va="top", linespacing=1.38
    )

    # 4) 正下方 31%（位于饼底 y=0.285 之下，留足 0.03+ 清晰留白）
    bx, by = 0.2155, 0.236
    fig.text(bx, by, "单一复合型", fontsize=11.2, fontweight="bold", color=colors["pie_orchid"], ha="center", va="bottom")
    fig.text(bx, by - 0.005, "31%", fontsize=11.2, fontweight="bold", color=colors["pie_orchid"], ha="center", va="top")
    fig.text(bx, by - 0.040, "典型故障码：", fontsize=9.2, fontweight="bold", color=colors["ink"], ha="center", va="top")

    col_y = by - 0.075
    fig.text(
        0.095, col_y,
        "F18-M\nF20-S\nF18-A\nF18-D1\nF18-S",
        fontsize=9.5, color=colors["pie_orchid"], ha="center", va="top", linespacing=1.42
    )
    fig.text(
        0.2155, col_y,
        "F19-L\nK757\nF20-M\nF19-dup",
        fontsize=9.5, color=colors["pie_orchid"], ha="center", va="top", linespacing=1.42
    )
    fig.text(
        0.336, col_y,
        "V765\nF20-V\nF20-R\nF20-G",
        fontsize=9.5, color=colors["pie_orchid"], ha="center", va="top", linespacing=1.42
    )


def draw_oncoprint_cohort(
    fig: plt.Figure,
    y_bot: float,
    height: float,
    title: str,
    row_specs: list[tuple[str, float, str, str]],
    n_cols: int,
    colors: dict[str, str],
    seed: int,
) -> None:
    """绘制单个队列的 OncoPrint 热图矩阵 + 左侧标签 + 右侧百分比与条形图 + 独立图例。"""
    rng = np.random.default_rng(seed)
    x_hm = 0.514
    w_hm = 0.340

    # 构建高密度像素矩阵
    rgba, centers_top = _build_oncoprint_rgba(
        row_specs=row_specs,
        n_cols=n_cols,
        colors=colors,
        rng=rng,
        row_h_px=20,
        gap_px=3,
        group_gap_px=9,
        split_idx=6,
    )

    # 队列标题
    fig.text(
        x_hm + w_hm * 0.5, y_bot + height + 0.013,
        title, fontsize=11.0, color=colors["ink"], ha="center", va="bottom"
    )

    # 热图坐标轴
    ax_hm = fig.add_axes([x_hm, y_bot, w_hm, height])
    ax_hm.imshow(rgba, aspect="auto", interpolation="nearest", origin="upper")
    ax_hm.set_xticks([])
    ax_hm.set_yticks([])
    for sp in ax_hm.spines.values():
        sp.set_visible(False)

    # 计算每行中心的全局 y 坐标
    row_ys = [y_bot + height * (1.0 - c) for c in centers_top]

    # 左侧分组旋转标签：点异常 / 幅异常
    y_grp1 = 0.5 * (row_ys[0] + row_ys[5])
    y_grp2 = 0.5 * (row_ys[6] + row_ys[-1])
    fig.text(0.454, y_grp1, "点异常", fontsize=10.2, color=colors["ink"], rotation=90, ha="center", va="center")
    fig.text(0.454, y_grp2, "幅异常", fontsize=10.2, color=colors["ink"], rotation=90, ha="center", va="center")

    # 左侧模块名称（斜体清晰字号）
    for r, (label, pct, ckey, _) in enumerate(row_specs):
        fig.text(
            x_hm - 0.005, row_ys[r], label,
            fontsize=8.8, fontstyle="italic", color=colors["ink"],
            ha="right", va="center"
        )

    # 右侧百分比文本列
    x_pct = x_hm + w_hm + 0.004
    for r, (label, pct, ckey, _) in enumerate(row_specs):
        pct_str = "100%" if pct >= 99.9 else (f"{int(pct)}%" if abs(pct - round(pct)) < 1e-6 else f"{pct:.1f}%")
        fig.text(
            x_pct, row_ys[r], pct_str,
            fontsize=8.3, color=colors["ink"],
            ha="left", va="center"
        )

    # 强制略宽一点的右侧条形图间隔以适配更大百分数字号
    x_bar = x_hm + w_hm + 0.043
    w_bar = 0.032
    ax_bar = fig.add_axes([x_bar, y_bot, w_bar, height])
    ax_bar.set_xlim(0.0, 100.0)
    ax_bar.set_ylim(0.0, 1.0)
    ax_bar.axis("off")

    bar_h_frac = (20.0 / rgba.shape[0]) * 0.90
    for r, (label, pct, ckey, _) in enumerate(row_specs):
        yc = 1.0 - centers_top[r]
        bw = max(1.5, pct)  # 确保极小百分比也有清晰可见色线
        ax_bar.add_patch(
            Rectangle(
                (0.0, yc - bar_h_frac * 0.5),
                bw, bar_h_frac,
                facecolor=colors[ckey], edgecolor="none"
            )
        )

    # 最右侧独立图例：「异常类型」
    x_leg = x_bar + w_bar + 0.008
    y_leg_mid = y_bot + height * 0.52
    fig.text(x_leg, y_leg_mid + 0.044, "异常类型", fontsize=8.4, fontweight="bold", color=colors["ink"], ha="left", va="center")

    leg_items = [
        ("主模块异常", "exon_pink"),
        ("点状异常", "mut_purple"),
        ("幅值增益", "amp_orange"),
        ("幅值缺失", "del_magenta"),
    ]
    sw_w, sw_h = 0.0092, 0.0155
    for idx, (ltxt, ckey) in enumerate(leg_items):
        ly = y_leg_mid + 0.022 - idx * 0.0205
        fig.patches.append(
            Rectangle(
                (x_leg, ly - sw_h * 0.5), sw_w, sw_h,
                transform=fig.transFigure,
                facecolor=colors[ckey], edgecolor="none", zorder=10
            )
        )
        fig.text(x_leg + sw_w + 0.0038, ly, ltxt, fontsize=7.6, color=colors["ink"], ha="left", va="center")


def main() -> None:
    colors = _resolve_colors()
    # 精确匹配原图 3333×2026 (AR = 1.645)
    fig = plt.figure(figsize=(13.16, 8.0), facecolor="#FFFFFF")

    # 1. Panel A: 系统模块结构与异常位点棒棒糖图
    draw_panel_a(fig, colors)

    # 2. Panel B: 复合故障占比饼图
    draw_panel_b(fig, colors)

    # 3. Panel C: 三队列叠置 OncoPrint 矩阵
    fig.text(0.456, 0.985, "C", fontsize=17.5, fontweight="bold", color=colors["ink"], va="top", ha="left")

    c1_rows = [
        ("SYS-M",  100.0, "exon_pink",   "snv"),
        ("CTRL-A",  56.6, "mut_purple",  "snv"),
        ("NODE-R",   9.8, "mut_purple",  "snv"),
        ("BUS-P",    7.4, "mut_purple",  "snv"),
        ("GATE-A",   2.6, "mut_purple",  "snv"),
        ("GATE-B",   0.3, "mut_purple",  "snv"),
        ("SYS-M",   10.5, "amp_orange",  "cnv"),
        ("GATE-A",   8.5, "del_magenta", "cnv"),
        ("GATE-B",   8.2, "del_magenta", "cnv"),
        ("LINK-M",   3.5, "amp_orange",  "cnv"),
        ("UNIT-E",   1.3, "amp_orange",  "cnv"),
    ]
    c2_rows = [
        ("SYS-M",  100.0, "exon_pink",   "snv"),
        ("CTRL-A",  47.6, "mut_purple",  "snv"),
        ("BUS-P",    3.9, "mut_purple",  "snv"),
        ("GATE-A",   2.0, "mut_purple",  "snv"),
        ("NODE-R",   2.0, "mut_purple",  "snv"),
        ("GATE-B",   0.3, "mut_purple",  "snv"),
        ("GATE-A",  11.7, "del_magenta", "cnv"),
        ("GATE-B",  11.4, "del_magenta", "cnv"),
        ("SYS-M",    8.8, "amp_orange",  "cnv"),
        ("UNIT-E",   0.3, "amp_orange",  "cnv"),
        ("LINK-M",   0.3, "amp_orange",  "cnv"),
    ]
    c3_rows = [
        ("SYS-M",  100.0, "exon_pink",   "snv"),
        ("CTRL-A",  50.4, "mut_purple",  "snv"),
        ("BUS-P",    9.4, "mut_purple",  "snv"),
        ("NODE-R",   8.7, "mut_purple",  "snv"),
        ("GATE-A",   2.8, "mut_purple",  "snv"),
        ("GATE-B",   0.2, "mut_purple",  "snv"),
        ("GATE-A",  10.0, "del_magenta", "cnv"),
        ("SYS-M",   10.0, "amp_orange",  "cnv"),
        ("GATE-B",   9.6, "del_magenta", "cnv"),
        ("UNIT-E",   1.3, "amp_orange",  "cnv"),
        ("LINK-M",   0.4, "amp_orange",  "cnv"),
    ]

    h_panel = 0.226
    draw_oncoprint_cohort(fig, 0.715, h_panel, "标准/类标准队列 (n = 2706)", c1_rows, 520, colors, seed=101)
    draw_oncoprint_cohort(fig, 0.396, h_panel, "模块 20 异常队列 (n = 307)", c2_rows, 307, colors, seed=202)
    draw_oncoprint_cohort(fig, 0.078, h_panel, "复合异常队列 (n = 470)",      c3_rows, 380, colors, seed=303)

    # 强制锁定画布边缘避免 bbox_inches="tight" 破坏纵横比
    fig.text(0.001, 0.001, " ", fontsize=1, color="#FFFFFF")
    fig.text(0.999, 0.999, " ", fontsize=1, color="#FFFFFF")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00132.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
