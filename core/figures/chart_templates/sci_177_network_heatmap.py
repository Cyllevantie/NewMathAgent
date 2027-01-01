# -*- coding: utf-8 -*-
"""
d00177 — 超大型高维指标关联特征与多模块互作网络复合面板 (Cell Fig.3 1:1 复刻)
五面板布局：
  A: 多因子调控下 86 项指标系数估计森林散点图（圆形/方形双因子 + 显著性误差棒与直标）
  B: 目标子群下 86 项指标发散式水平条形图（靛蓝-灰白-柔粉橙连续色谱 + P<0.05 虚线引出标记）
  C: 核心拓扑结构族 2×(7+6) 骨架与可变侧链（红色高亮）示意图
  D: 阶梯二分式高共现互作网络图（节点类型图例 + 边权频次图例）
  E: 上下双层 22 工况配对箱线散点图（含局部拓扑结构嵌图）
支持环境变量 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP 实时换色。
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap, to_hex, to_rgba
from matplotlib.lines import Line2D
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# 25 个通用核心结构族（脱敏中文化，对应原图 25 个 head group 的视觉层次）
# ---------------------------------------------------------------------------
HEAD_GROUPS = [
    ("序列AL", "#E6D2C5"),
    ("氨基AV", "#5AC5B8"),
    ("支链AG", "#F3E5AB"),
    ("酸性AS", "#BDB8AE"),
    ("核心CV", "#433E73"),
    ("核心DP", "#B8CDB9"),
    ("极性GL", "#E7D5C4"),
    ("焦点HS", "#3D7D4E"),
    ("基准HD", "#DCDFC3"),
    ("双峰LD", "#BCCAD0"),
    ("支链LC", "#6E4A8F"),
    ("长链LS", "#C75498"),
    ("桥接MT", "#6685B5"),
    ("派生MX", "#C9D0DA"),
    ("派生MH", "#D4D7DD"),
    ("修饰NC", "#A83333"),
    ("环状PL", "#3E9956"),
    ("短链PT", "#EA8B73"),
    ("复合SR", "#F4C9BC"),
    ("扩展SP", "#F5D9CE"),
    ("复合TH", "#E6CEE2"),
    ("多环TR", "#D4D0E0"),
    ("对称TY", "#EAEAEA"),
    ("常规TS", "#E9D9D0"),
    ("轻量VL", "#E1DCD6"),
]

# Panel A 86 项指标（与原图顺序和命名密度 1:1 对齐，完全脱敏）
FEATURES_A = [
    ("序列AL-C5:0", "序列AL"),
    ("氨基AV-C2:0", "氨基AV"),
    ("支链AG-C15:0", "支链AG"),
    ("支链AG-C17:0", "支链AG"),
    ("支链AG-C18:1", "支链AG"),
    ("支链AG-C5:0", "支链AG"),
    ("酸性AS-C2:0", "酸性AS"),
    ("核心CV-C16:0", "核心CV"),
    ("核心CV-C18:0", "核心CV"),
    ("核心CV-C18:1", "核心CV"),
    ("核心CV-C2:0", "核心CV"),
    ("核心CV-C2:0...15", "核心CV"),
    ("核心CV-C3:0", "核心CV"),
    ("核心CV-C4:0", "核心CV"),
    ("核心CV-C5:0", "核心CV"),
    ("核心CV-C6:0", "核心CV"),
    ("核心CV-C7:0", "核心CV"),
    ("核心CV-C8:0", "核心CV"),
    ("极性GL-C2:0", "极性GL"),
    ("焦点HS-C10:0", "焦点HS"),
    ("焦点HS-C12:0", "焦点HS"),
    ("焦点HS-C16:0", "焦点HS"),
    ("焦点HS-C18:0", "焦点HS"),
    ("焦点HS-C18:1", "焦点HS"),
    ("焦点HS-C2:0", "焦点HS"),
    ("焦点HS-C2:0...29", "焦点HS"),
    ("焦点HS-C3:0", "焦点HS"),
    ("焦点HS-C4:0...32", "焦点HS"),
    ("焦点HS-C4:0...33", "焦点HS"),
    ("焦点HS-C5:0...34", "焦点HS"),
    ("焦点HS-C5:0...35", "焦点HS"),
    ("焦点HS-C6:0...36", "焦点HS"),
    ("焦点HS-C6:0...37", "焦点HS"),
    ("基准HD-C5:0", "基准HD"),
    ("双峰LD-C2:0", "双峰LD"),
    ("支链LC-C14:0", "支链LC"),
    ("支链LC-C16:0", "支链LC"),
    ("支链LC-C18:0", "支链LC"),
    ("支链LC-C18:1...43", "支链LC"),
    ("支链LC-C18:1...42", "支链LC"),
    ("支链LC-C18:2", "支链LC"),
    ("支链LC-C2:0", "支链LC"),
    ("支链LC-C4:0", "支链LC"),
    ("支链LC-C5:0", "支链LC"),
    ("支链LC-C7:0", "支链LC"),
    ("支链LC-C9:4", "支链LC"),
    ("长链LS-C16:0", "长链LS"),
    ("长链LS-C18:0", "长链LS"),
    ("长链LS-C18:1", "长链LS"),
    ("长链LS-C18:2", "长链LS"),
    ("长链LS-C2:0", "长链LS"),
    ("长链LS-C5:0", "长链LS"),
    ("桥接MT-C16:0", "桥接MT"),
    ("桥接MT-C18:2", "桥接MT"),
    ("桥接MT-C3:0", "桥接MT"),
    ("桥接MT-C4:0", "桥接MT"),
    ("派生MX-C2:0", "派生MX"),
    ("派生MH-C2:0", "派生MH"),
    ("修饰NC-C18:1", "修饰NC"),
    ("修饰NC-C2:0", "修饰NC"),
    ("修饰NC-C3:0", "修饰NC"),
    ("修饰NC-C2:0...62", "修饰NC"),
    ("修饰NC-C2:0...63", "修饰NC"),
    ("修饰NC-C2:0...64", "修饰NC"),
    ("环状PL-C18:2", "环状PL"),
    ("环状PL-C18:3", "环状PL"),
    ("环状PL-C4:0", "环状PL"),
    ("短链PT-C16:0", "短链PT"),
    ("短链PT-C18:0", "短链PT"),
    ("短链PT-C18:1", "短链PT"),
    ("短链PT-C4:0", "短链PT"),
    ("短链PT-C5:0...74", "短链PT"),
    ("短链PT-C5:0...75", "短链PT"),
    ("复合SR-C18:1", "复合SR"),
    ("复合SR-C2:0", "复合SR"),
    ("复合SR-C20:0", "复合SR"),
    ("扩展SP-C18:1", "扩展SP"),
    ("扩展SP-C2:0", "扩展SP"),
    ("扩展SP-C4:0...83", "扩展SP"),
    ("扩展SP-C4:0...84", "扩展SP"),
    ("扩展SP-C5:0", "扩展SP"),
    ("复合TH-C4:0", "复合TH"),
    ("多环TR-C18:1", "多环TR"),
    ("多环TR-C18:2", "多环TR"),
    ("多环TR-C3:0", "多环TR"),
    ("对称TY-C18:2", "对称TY"),
]


def _resolve_colors():
    """根据环境变量解析默认原图色板或实时换色主题。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    recolor = bool(pal_env or custom_env)
    if recolor:
        pal = get_palette("auto")
        if len(pal) < 8:
            pal = list(pal) + ["#3C5488", "#00A087", "#F39B7F", "#8491B4", "#91D1C2", "#DC0000", "#7E6148", "#B09C85"]
        group_colors = {name: pal[i % len(pal)] for i, (name, _) in enumerate(HEAD_GROUPS)}
        node_core = pal[1 % len(pal)]
        node_sel = pal[0 % len(pal)]
        node_other = "#F2F4F8"
        tail_red = pal[0 % len(pal)]
        sig_dot_b = pal[3 % len(pal)]
        box_pal = [pal[i % len(pal)] for i in range(11)]
        # 给 E 图留出足够辨识度
        edge_gray = "#5E6873"
    else:
        group_colors = {name: col for name, col in HEAD_GROUPS}
        node_core = "#48B3E6"
        node_sel = "#F19FB1"
        node_other = "#FFFFFF"
        tail_red = "#DF3B2F"
        sig_dot_b = "#C68EC4"
        box_pal = [
            "#5B7FA6",  # 基准介质
            "#6BA2A8",  # 增强介质
            "#7AA6C2",  # 簇群01 (显著高)
            "#8FB79B",  # 簇群02
            "#B8B6A9",  # 簇群03
            "#D9C4A3",  # 簇群04
            "#B79A7E",  # 簇群05 (显著中)
            "#E0A586",  # 簇群06
            "#A84A52",  # 簇群07 (显著高)
            "#7B4F6B",  # 簇群08
            "#4C3559",  # 簇群09
        ]
        edge_gray = "#7E7E82"

    if cmap_env:
        cmap_b = plt.get_cmap(cmap_env)
    else:
        # 原图 Panel B 优雅发散色谱：深靛蓝 -> 淡灰紫 -> 柔白 -> 浅桃 -> 柔粉珊瑚橙
        cmap_b = LinearSegmentedColormap.from_list(
            "cell_div",
            [
                (0.00, "#49528E"),
                (0.22, "#6E73AD"),
                (0.42, "#B7B4D4"),
                (0.55, "#F2ECEE"),
                (0.72, "#F0C5B6"),
                (0.88, "#E88B72"),
                (1.00, "#DF6D54"),
            ],
        )

    return {
        "recolor": recolor,
        "group_colors": group_colors,
        "node_core": node_core,
        "node_sel": node_sel,
        "node_other": node_other,
        "tail_red": tail_red,
        "sig_dot_b": sig_dot_b,
        "box_pal": box_pal,
        "edge_gray": edge_gray,
        "cmap_b": cmap_b,
    }


def _draw_bond(ax, x1, y1, x2, y2, color="#1A1A1A", lw=1.0, double=False, offset=0.05):
    """绘制单键或双键线段。"""
    if not double:
        ax.plot([x1, x2], [y1, y2], color=color, lw=lw, solid_capstyle="round", zorder=2)
    else:
        dx, dy = x2 - x1, y2 - y1
        L = max(np.hypot(dx, dy), 1e-6)
        nx, ny = -dy / L * offset, dx / L * offset
        ax.plot([x1 + nx, x2 + nx], [y1 + ny, y2 + ny], color=color, lw=lw * 0.9, solid_capstyle="round", zorder=2)
        ax.plot([x1 - nx, x2 - nx], [y1 - ny, y2 - ny], color=color, lw=lw * 0.9, solid_capstyle="round", zorder=2)


def _draw_atom(ax, x, y, txt, color="#1A1A1A", fs=4.4, pad=0.03):
    """带白底遮罩的原子符号（避免穿过键线）。"""
    ax.text(
        x, y, txt, color=color, fontsize=fs, ha="center", va="center", zorder=4,
        bbox=dict(boxstyle=f"square,pad={pad}", fc="#FFFFFF", ec="none"),
    )


def _draw_zigzag_tail(ax, x0, y0, n_carbons, color, lw=1.15, step=0.28, start_up=True, include_carbonyl=True, fs=4.3):
    """绘制红色高亮可变尾链（含 C=O 双键与锯齿碳链）。"""
    # 先接酰胺 C=O
    if include_carbonyl:
        xc = x0 + step * 0.85
        yc = y0 + (step * 0.52 if start_up else -step * 0.52)
        _draw_bond(ax, x0, y0, xc, yc, color=color, lw=lw)
        # 羰基双键氧
        yo = yc + (step * 0.82 if start_up else -step * 0.82)
        _draw_bond(ax, xc, yc, xc, yo, color=color, lw=lw, double=True, offset=0.038)
        _draw_atom(ax, xc, yo + (0.10 if start_up else -0.10), "O", color=color, fs=fs, pad=0.04)
        cur_x, cur_y = xc, yc
        going_up = not start_up
        rem = n_carbons - 1
    else:
        cur_x, cur_y = x0, y0
        going_up = start_up
        rem = n_carbons

    for _ in range(max(rem, 0)):
        nx = cur_x + step * 0.86
        ny = cur_y + (step * 0.50 if going_up else -step * 0.50)
        _draw_bond(ax, cur_x, cur_y, nx, ny, color=color, lw=lw)
        cur_x, cur_y = nx, ny
        going_up = not going_up


def _draw_motif(ax, cx, cy, kind, n_tail, tail_color, scale=1.0, fs=4.3, lw=1.05):
    """
    在给定坐标系 (cx, cy) 绘制标准 2D 骨架拓扑结构示意图。
    kind: 'hist' (五元杂环+短链), 'cad' (直链二端), 'sero' (双环), 'dopa' (六元环+双氧), 'tryp' (双环+支链羧基)
    """
    s = scale
    bk = "#1A1A1A"
    st = 0.30 * s

    if kind == "hist":
        # 五元咪唑环
        ang = np.deg2rad([90, 162, 234, 306, 18])
        r = 0.30 * s
        px = cx - 0.85 * s + r * np.cos(ang)
        py = cy + r * np.sin(ang)
        for i in range(5):
            j = (i + 1) % 5
            _draw_bond(ax, px[i], py[i], px[j], py[j], color=bk, lw=lw, double=(i in (1, 4)), offset=0.032 * s)
        _draw_atom(ax, px[0], py[0], "N", color=bk, fs=fs)
        _draw_atom(ax, px[2], py[2], "HN", color=bk, fs=fs)
        # 连接短链到 N-H 酰胺位
        x1, y1 = px[4] + st * 0.86, py[4] - st * 0.50
        x2, y2 = x1 + st * 0.86, y1 + st * 0.50
        x3, y3 = x2 + st * 0.86, y2 - st * 0.50
        _draw_bond(ax, px[4], py[4], x1, y1, color=bk, lw=lw)
        _draw_bond(ax, x1, y1, x2, y2, color=bk, lw=lw)
        _draw_bond(ax, x2, y2, x3, y3, color=bk, lw=lw)
        _draw_atom(ax, x3, y3 - 0.04 * s, "N", color=bk, fs=fs)
        ax.text(x3, y3 - 0.28 * s, "H", color=bk, fontsize=fs * 0.9, ha="center", va="center", zorder=4)
        _draw_zigzag_tail(ax, x3 + 0.04 * s, y3, n_tail, color=tail_color, lw=lw * 1.08, step=st, start_up=True, fs=fs)

    elif kind == "cad":
        # 左侧 H2N-(CH2)5-NH- 骨架（用 mathtext 避免缺字警告）
        x_start = cx - 1.55 * s
        _draw_atom(ax, x_start - 0.16 * s, cy - 0.05 * s, r"$\mathrm{H_2N}$", color=bk, fs=fs)
        cur_x, cur_y = x_start + 0.06 * s, cy - 0.02 * s
        up = True
        for _ in range(5):
            nx = cur_x + st * 0.84
            ny = cur_y + (st * 0.48 if up else -st * 0.48)
            _draw_bond(ax, cur_x, cur_y, nx, ny, color=bk, lw=lw)
            cur_x, cur_y = nx, ny
            up = not up
        nx = cur_x + st * 0.84
        ny = cur_y - st * 0.46
        _draw_bond(ax, cur_x, cur_y, nx, ny, color=bk, lw=lw)
        _draw_atom(ax, nx, ny - 0.02 * s, "N", color=bk, fs=fs)
        ax.text(nx, ny - 0.26 * s, "H", color=bk, fontsize=fs * 0.9, ha="center", va="center", zorder=4)
        _draw_zigzag_tail(ax, nx + 0.04 * s, ny, n_tail, color=tail_color, lw=lw * 1.08, step=st, start_up=True, fs=fs)

    elif kind == "sero":
        # 六元苯环 + 五元环并合
        r = 0.29 * s
        hx = cx - 0.92 * s
        hy = cy + 0.06 * s
        ang6 = np.deg2rad([30, 90, 150, 210, 270, 330])
        px = hx + r * np.cos(ang6)
        py = hy + r * np.sin(ang6)
        for i in range(6):
            j = (i + 1) % 6
            _draw_bond(ax, px[i], py[i], px[j], py[j], color=bk, lw=lw, double=(i in (0, 2, 4)), offset=0.032 * s)
        # 左侧 HO
        ox, oy = px[2] - st * 0.82, py[2] + st * 0.40
        _draw_bond(ax, px[2], py[2], ox, oy, color=bk, lw=lw)
        _draw_atom(ax, ox - 0.14 * s, oy + 0.03 * s, "HO", color=bk, fs=fs)
        # 右侧并合五元环
        vx = px[0] + st * 0.92
        vy = hy + 0.16 * s
        wx = vx + st * 0.48
        wy = hy - 0.14 * s
        zx = px[5] + st * 0.84
        zy = py[5] - 0.04 * s
        _draw_bond(ax, px[0], py[0], vx, vy, color=bk, lw=lw)
        _draw_bond(ax, vx, vy, wx, wy, color=bk, lw=lw, double=True, offset=0.032 * s)
        _draw_bond(ax, wx, wy, zx, zy, color=bk, lw=lw)
        _draw_bond(ax, zx, zy, px[5], py[5], color=bk, lw=lw)
        _draw_atom(ax, zx, zy - 0.04 * s, "NH", color=bk, fs=fs)
        # 右下延伸链
        x1, y1 = wx + st * 0.72, wy - st * 0.46
        x2, y2 = x1 + st * 0.14, y1 - st * 0.80
        x3, y3 = x2 + st * 0.72, y2 - st * 0.34
        _draw_bond(ax, wx, wy, x1, y1, color=bk, lw=lw)
        _draw_bond(ax, x1, y1, x2, y2, color=bk, lw=lw)
        _draw_bond(ax, x2, y2, x3, y3, color=bk, lw=lw)
        _draw_atom(ax, x3, y3, "N", color=bk, fs=fs)
        ax.text(x3 - 0.02 * s, y3 - 0.25 * s, "H", color=bk, fontsize=fs * 0.9, ha="center", va="center", zorder=4)
        _draw_zigzag_tail(ax, x3 + 0.05 * s, y3 + 0.02 * s, n_tail, color=tail_color, lw=lw * 1.08, step=st, start_up=True, fs=fs)

    elif kind == "dopa":
        r = 0.30 * s
        hx = cx - 0.78 * s
        hy = cy + 0.04 * s
        ang6 = np.deg2rad([30, 90, 150, 210, 270, 330])
        px = hx + r * np.cos(ang6)
        py = hy + r * np.sin(ang6)
        for i in range(6):
            j = (i + 1) % 6
            _draw_bond(ax, px[i], py[i], px[j], py[j], color=bk, lw=lw, double=(i in (0, 2, 4)), offset=0.032 * s)
        # 两个 OH 取代
        _draw_bond(ax, px[2], py[2], px[2] - st * 0.70, py[2] + st * 0.42, color=bk, lw=lw)
        _draw_atom(ax, px[2] - st * 0.88, py[2] + st * 0.50, "HO", color=bk, fs=fs)
        _draw_bond(ax, px[3], py[3], px[3] - st * 0.70, py[3] - st * 0.42, color=bk, lw=lw)
        _draw_atom(ax, px[3] - st * 0.88, py[3] - st * 0.50, "HO", color=bk, fs=fs)
        # 右链
        x1, y1 = px[0] + st * 0.82, py[0] + st * 0.25
        x2, y2 = x1 + st * 0.78, y1 - st * 0.48
        x3, y3 = x2 + st * 0.78, y2 + st * 0.25
        _draw_bond(ax, px[0], py[0], x1, y1, color=bk, lw=lw)
        _draw_bond(ax, x1, y1, x2, y2, color=bk, lw=lw)
        _draw_bond(ax, x2, y2, x3, y3, color=bk, lw=lw)
        _draw_atom(ax, x3, y3, "N", color=bk, fs=fs)
        ax.text(x3, y3 - 0.26 * s, "H", color=bk, fontsize=fs * 0.9, ha="center", va="center", zorder=4)
        _draw_zigzag_tail(ax, x3 + 0.05 * s, y3, n_tail, color=tail_color, lw=lw * 1.08, step=st, start_up=True, fs=fs)

    elif kind == "tryp":
        r = 0.27 * s
        hx = cx - 1.02 * s
        hy = cy + 0.20 * s
        ang6 = np.deg2rad([30, 90, 150, 210, 270, 330])
        px = hx + r * np.cos(ang6)
        py = hy + r * np.sin(ang6)
        for i in range(6):
            j = (i + 1) % 6
            _draw_bond(ax, px[i], py[i], px[j], py[j], color=bk, lw=lw, double=(i in (0, 2, 4)), offset=0.030 * s)
        # 五元并环
        vx = px[0] + st * 0.86
        vy = hy + 0.14 * s
        wx = vx + st * 0.45
        wy = hy - 0.14 * s
        zx = px[5] + st * 0.78
        zy = py[5] - 0.04 * s
        _draw_bond(ax, px[0], py[0], vx, vy, color=bk, lw=lw)
        _draw_bond(ax, vx, vy, wx, wy, color=bk, lw=lw, double=True, offset=0.030 * s)
        _draw_bond(ax, wx, wy, zx, zy, color=bk, lw=lw)
        _draw_bond(ax, zx, zy, px[5], py[5], color=bk, lw=lw)
        _draw_atom(ax, zx, zy - 0.04 * s, "NH", color=bk, fs=fs)
        # 侧链 + 羧基
        x1, y1 = wx + st * 0.68, wy - st * 0.45
        x2, y2 = x1 + st * 0.18, y1 - st * 0.76
        # 下方 COOH
        cx1, cy1 = x2 - st * 0.22, y2 - st * 0.62
        _draw_bond(ax, wx, wy, x1, y1, color=bk, lw=lw)
        _draw_bond(ax, x1, y1, x2, y2, color=bk, lw=lw)
        _draw_bond(ax, x2, y2, cx1, cy1, color=bk, lw=lw)
        _draw_bond(ax, cx1, cy1, cx1 - st * 0.62, cy1 - st * 0.18, color=bk, lw=lw, double=True, offset=0.028 * s)
        _draw_atom(ax, cx1 - st * 0.82, cy1 - st * 0.24, "O", color=bk, fs=fs)
        _draw_bond(ax, cx1, cy1, cx1 + st * 0.42, cy1 - st * 0.50, color=bk, lw=lw)
        _draw_atom(ax, cx1 + st * 0.62, cy1 - st * 0.62, "OH", color=bk, fs=fs)
        # 右侧接 NH-尾链
        nx, ny = x2 + st * 0.74, y2 + st * 0.28
        _draw_bond(ax, x2, y2, nx, ny, color=bk, lw=lw)
        _draw_atom(ax, nx, ny, "N", color=bk, fs=fs)
        ax.text(nx, ny - 0.25 * s, "H", color=bk, fontsize=fs * 0.9, ha="center", va="center", zorder=4)
        _draw_zigzag_tail(ax, nx + 0.05 * s, ny, n_tail, color=tail_color, lw=lw * 1.08, step=st, start_up=True, fs=fs)


def _build_panel_a_data(rng):
    """生成高度拟真的 Panel A 显著点与非显著云点数据。"""
    n = len(FEATURES_A)
    # 关键显著点：(索引, 因子 'c'=circle/'s'=square, 估计值, 半误差, 标签偏移 dx, dy, ha)
    sig_points = [
        (1,  "c",  0.042, 0.022,  0.004,  0.013, "left"),   # 氨基AV-C2:0
        (11, "c",  0.155, 0.036,  0.012,  0.000, "left"),   # 核心CV-C2:0...15
        (10, "c",  0.168, 0.038,  0.012, -0.003, "left"),   # 核心CV-C2:0
        (12, "c",  0.195, 0.042,  0.014, -0.002, "left"),   # 核心CV-C3:0
        (14, "c",  0.212, 0.044,  0.015,  0.000, "left"),   # 核心CV-C5:0
        (15, "c",  0.230, 0.048,  0.014,  0.003, "left"),   # 核心CV-C6:0
        (16, "c",  0.088, 0.045,  0.016,  0.006, "left"),   # 核心CV-C7:0
        (19, "s",  0.058, 0.040,  0.012,  0.004, "left"),   # 焦点HS-C10:0
        (24, "s",  0.138, 0.082,  0.014, -0.002, "left"),   # 焦点HS-C2:0
        (26, "s",  0.132, 0.085,  0.014,  0.004, "left"),   # 焦点HS-C3:0
        (36, "s", -0.052, 0.052, -0.012, -0.004, "right"),  # 支链LC-C16:0
        (40, "c", -0.088, 0.048, -0.012,  0.002, "right"),  # 支链LC-C18:2
        (42, "s", -0.030, 0.042, -0.012,  0.003, "right"),  # 支链LC-C4:0
        (51, "s",  0.058, 0.044,  0.012, -0.006, "left"),   # 长链LS-C5:0
        (52, "s", -0.042, 0.038, -0.012,  0.003, "right"),  # 桥接MT-C16:0
        (58, "c",  0.028, 0.022,  0.010, -0.002, "left"),   # 修饰NC-C18:1
        (60, "c",  0.112, 0.038,  0.012,  0.002, "left"),   # 修饰NC-C3:0
        (63, "c",  0.016, 0.016,  0.010,  0.001, "left"),   # 修饰NC-C2:0...64
        (71, "c",  0.160, 0.072,  0.014, -0.004, "left"),   # 短链PT-C5:0...74
        (72, "c",  0.172, 0.075,  0.014,  0.004, "left"),   # 短链PT-C5:0...75
        (85, "c",  0.095, 0.080,  0.010, -0.020, "left"),   # 对称TY-C18:2
    ]

    bg_points = []
    for i in range(n):
        for fac in ("c", "s"):
            val = rng.normal(0.015, 0.032)
            # 轻微带出原图的集群偏移趋势
            if 10 <= i <= 17:
                val += 0.035
            elif 24 <= i <= 32:
                val += 0.055 if fac == "s" else 0.015
            elif 67 <= i <= 73:
                val += 0.035
            val = float(np.clip(val, -0.14, 0.25))
            bg_points.append((i, fac, val))

    return sig_points, bg_points


def _build_panel_b_data(rng):
    """生成排序后的 86 项指标发散条形图与 P<0.05 引出点。"""
    # 与原图特征排序结构类似：负端集中在焦点HS/多环TR/基准HD/核心CV，正端集中在核心CV/修饰NC
    raw_names = [f for f, _ in FEATURES_A]
    order_top = [
        "基准HD-C5:0", "焦点HS-C4:0...33", "焦点HS-C5:0...34", "焦点HS-C4:0...32",
        "焦点HS-C5:0...35", "常规TS-C2:0", "多环TR-C3:0", "焦点HS-C6:0...37",
        "轻量VL-C18:2", "对称TY-C18:2", "支链AG-C18:1", "焦点HS-C3:0",
        "焦点HS-C12:0", "支链LC-C18:2", "多环TR-C18:2", "焦点HS-C2:0",
        "长链LS-C2:0", "焦点HS-C10:0", "桥接MT-C16:0", "支链LC-C18:1...42",
        "焦点HS-C16:0", "核心CV-C8:0", "多环TR-C18:1", "支链LC-C18:0",
        "支链LC-C16:0",
    ]
    # 保证全部来自合法列表并补齐剩余
    pool = [x for x in raw_names if x not in order_top]
    # 添加常规TS-C2:0 与轻量VL-C18:2 替换少量尾巴保持 86 行
    valid_top = [x for x in order_top if x in raw_names]
    names_b = valid_top + pool
    # 按从负到正排列
    bottom_pos = [
        "修饰NC-C3:0", "桥接MT-C18:2", "核心CV-C4:0", "核心CV-C5:0",
        "修饰NC-C18:1", "核心CV-C6:0",
    ]
    names_b = [x for x in names_b if x not in bottom_pos] + bottom_pos
    names_b = names_b[:86]

    n = len(names_b)
    vals = np.zeros(n)
    # 平滑单调递增曲线（顶端约 -0.46 饱满楔形，中段贴近 0，底端约 +0.29）
    vals[:28] = -0.465 * (1 - np.linspace(0, 0.80, 28)) ** 1.15 + rng.normal(0, 0.007, 28)
    vals[28:68] = np.linspace(-0.088, 0.022, 40) + rng.normal(0, 0.004, 40)
    vals[68:] = np.linspace(0.030, 0.288, n - 68) ** 1.08 + rng.normal(0, 0.008, n - 68)
    # 排序保证绝对严格单调递增（顶部最负，底部最正）
    vals = np.sort(vals)

    # 显著性点（P < 0.05），用虚线连接到柱端
    sig_indices = [
        (0, -0.495), (1, -0.435), (2, -0.415), (3, -0.375), (4, -0.358),
        (5, -0.328), (6, -0.320), (8, -0.268), (11, -0.232), (14, -0.215),
        (22, -0.148), (24, -0.142), (35, -0.105), (43, -0.088),
        (75, 0.092), (79, 0.145), (84, 0.220), (85, 0.278),
    ]
    return names_b, vals, sig_indices


def make_figure(out_png: Path):
    rng = np.random.default_rng(20261225)
    C = _resolve_colors()

    fig = plt.figure(figsize=(12.2, 16.5), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # PANEL A: 森林散点图（多因子调控下 86 项指标）
    # ------------------------------------------------------------------
    ax_a = fig.add_axes([0.125, 0.548, 0.252, 0.422])
    ax_a.set_facecolor("#FFFFFF")
    fig.text(0.012, 0.978, "A", fontsize=17, fontweight="bold", ha="left", va="top", color="#111111")
    ax_a.set_title("多因子调控下指标变化特征 — 全部样本", fontsize=10.2, fontweight="bold", pad=8, color="#111111")

    sig_pts, bg_pts = _build_panel_a_data(rng)
    y_pos_a = np.arange(len(FEATURES_A))

    # 极淡横网格
    for y in y_pos_a[::2]:
        ax_a.axhline(y, color="#F2F2F2", lw=0.45, zorder=0)
    ax_a.axvline(0.0, color="#3E3E3E", ls="--", lw=1.05, zorder=1)

    # 非显著背景云
    for idx, fac, val in bg_pts:
        gname = FEATURES_A[idx][1]
        col = C["group_colors"][gname]
        mk = "o" if fac == "c" else "s"
        ax_a.scatter(val, idx, s=24, marker=mk, color=col, alpha=0.26, edgecolors="none", zorder=2)

    # 显著点 + 误差棒 + 直标
    for idx, fac, val, err, dx, dy, ha in sig_pts:
        fname, gname = FEATURES_A[idx]
        col = C["group_colors"][gname]
        mk = "o" if fac == "c" else "s"
        ax_a.errorbar(
            val, idx, xerr=err, fmt="none", ecolor="#505050", elinewidth=0.80,
            capsize=2.3, capthick=0.80, zorder=3,
        )
        ax_a.scatter(
            val, idx, s=44, marker=mk, facecolor=col, edgecolor="#222222",
            linewidths=0.72, zorder=4,
        )
        ax_a.text(
            val + err * (1 if ha == "left" else -1) * 0.15 + dx,
            idx + dy * 48.0,
            fname,
            fontsize=5.0,
            color="#1E1E1E",
            ha=ha,
            va="center",
            zorder=5,
        )

    ax_a.set_yticks(y_pos_a)
    ax_a.set_yticklabels([f for f, _ in FEATURES_A], fontsize=4.35, color="#222222")
    ax_a.tick_params(axis="y", length=2.0, pad=2.0, width=0.5, color="#888888")
    ax_a.tick_params(axis="x", labelsize=7.5, length=3.0, width=0.6, color="#666666")
    ax_a.set_xlim(-0.19, 0.44)
    ax_a.set_ylim(-1.2, len(FEATURES_A) + 0.2)
    ax_a.set_xticks([-0.15, 0.0, 0.15, 0.30])
    ax_a.set_xticklabels(["-0.15", "0", "0.15", "0.30"])
    ax_a.set_xlabel("系数估计值", fontsize=8.8, fontweight="bold", labelpad=5, color="#111111")
    ax_a.set_ylabel("指标编号", fontsize=8.8, fontweight="bold", labelpad=3, color="#111111")
    for sp in ax_a.spines.values():
        sp.set_color("#C0C0C0")
        sp.set_linewidth(0.75)

    # ------------------------------------------------------------------
    # CENTER LEGEND (between Panel A and Panel B)
    # ------------------------------------------------------------------
    ax_leg = fig.add_axes([0.388, 0.548, 0.132, 0.422])
    ax_leg.axis("off")
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)

    ax_leg.text(0.05, 0.965, "因子类型", fontsize=9.0, fontweight="bold", color="#111111", va="top")
    ax_leg.scatter(0.11, 0.922, s=55, marker="o", facecolor="none", edgecolor="#222222", lw=0.95)
    ax_leg.text(0.24, 0.922, "全局状态因子", fontsize=7.6, color="#222222", va="center")
    ax_leg.scatter(0.11, 0.888, s=50, marker="s", facecolor="none", edgecolor="#222222", lw=0.95)
    ax_leg.text(0.24, 0.888, "分组状态因子", fontsize=7.6, color="#222222", va="center")

    ax_leg.text(0.05, 0.835, "核心结构族", fontsize=9.0, fontweight="bold", color="#111111", va="top")
    ys_leg = np.linspace(0.790, 0.025, len(HEAD_GROUPS))
    for y_l, (gname, _) in zip(ys_leg, HEAD_GROUPS):
        col = C["group_colors"][gname]
        ec = "#222222" if gname == "对称TY" else "#444444"
        lw_e = 1.2 if gname == "对称TY" else 0.55
        ax_leg.scatter(0.11, y_l, s=60, marker="o", facecolor=col, edgecolor=ec, lw=lw_e)
        ax_leg.text(0.24, y_l, gname, fontsize=7.3, color="#222222", va="center")

    # ------------------------------------------------------------------
    # PANEL B: 发散式水平条形图（目标子群，带色条与 P<0.05 引出点）
    # ------------------------------------------------------------------
    ax_b = fig.add_axes([0.640, 0.548, 0.340, 0.422])
    ax_b.set_facecolor("#FFFFFF")
    fig.text(0.532, 0.978, "B", fontsize=17, fontweight="bold", ha="left", va="top", color="#111111")
    ax_b.set_title("比值指标关联分析 — 目标子群", fontsize=10.2, fontweight="bold", pad=8, color="#111111")

    names_b, vals_b, sig_b = _build_panel_b_data(rng)
    y_pos_b = np.arange(len(names_b))
    # invert y so most negative is at the top (matching original!)
    y_draw = y_pos_b[::-1]

    for y in y_draw[::2]:
        ax_b.axhline(y, color="#F2F2F2", lw=0.42, zorder=0)
    ax_b.axvline(0.0, color="#666666", lw=0.75, zorder=1)

    vmin, vmax = -0.42, 0.30
    norm_b = plt.Normalize(vmin=vmin, vmax=vmax)
    bar_colors = [C["cmap_b"](norm_b(v)) for v in vals_b]

    ax_b.barh(y_draw, vals_b, height=0.92, color=bar_colors, edgecolor="#2B2B2B", linewidth=0.35, zorder=2)

    # P < 0.05 虚线引出圆点
    for idx_b, dot_x in sig_b:
        yv = y_draw[idx_b]
        xv = vals_b[idx_b]
        ax_b.plot([xv, dot_x], [yv, yv], color="#222222", ls="--", lw=0.82, zorder=3)
        ax_b.scatter(dot_x, yv, s=38, marker="o", facecolor=C["sig_dot_b"], edgecolor="#222222", lw=0.62, zorder=4)

    ax_b.set_yticks(y_draw)
    ax_b.set_yticklabels(names_b, fontsize=4.35, color="#222222")
    ax_b.tick_params(axis="y", length=2.0, pad=2.0, width=0.5, color="#888888")
    ax_b.tick_params(axis="x", labelsize=7.5, length=3.0, width=0.6, color="#666666")
    ax_b.set_xlim(-0.56, 0.31)
    ax_b.set_ylim(-1.1, len(names_b) + 0.15)
    ax_b.set_xticks([-0.4, -0.2, 0.0, 0.2])
    ax_b.set_xlabel("系数估计值", fontsize=8.8, fontweight="bold", labelpad=5, color="#111111")
    ax_b.set_ylabel("指标编号", fontsize=8.8, fontweight="bold", labelpad=3, color="#111111")
    for sp in ax_b.spines.values():
        sp.set_color("#C0C0C0")
        sp.set_linewidth(0.75)

    # 内嵌 P < 0.05 图例
    ax_b.scatter(0.08, len(names_b) - 4.5, s=46, marker="o", facecolor=C["sig_dot_b"], edgecolor="#222222", lw=0.65, zorder=6)
    ax_b.text(0.115, len(names_b) - 4.5, "P < 0.05", fontsize=8.6, color="#111111", va="center", zorder=6)

    # 内嵌垂直连续色条（位于 Panel B 右上空白区）
    ax_cb = fig.add_axes([0.885, 0.770, 0.025, 0.128])
    sm = plt.cm.ScalarMappable(cmap=C["cmap_b"], norm=norm_b)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=ax_cb)
    cb.outline.set_linewidth(0.55)
    cb.outline.set_edgecolor("#666666")
    cb.set_ticks([-0.25, 0.00, 0.25])
    cb.ax.tick_params(labelsize=7.0, length=2.0, width=0.5, pad=2.5)
    ax_cb.set_title("系数", fontsize=8.5, fontweight="bold", pad=5, loc="center", color="#111111")

    # ------------------------------------------------------------------
    # PANEL C: 2×(7+6) 核心拓扑结构示意图（黑色骨架 + 红色可变侧链）
    # ------------------------------------------------------------------
    fig.text(0.012, 0.502, "C", fontsize=17, fontweight="bold", ha="left", va="top", color="#111111")
    ax_c = fig.add_axes([0.008, 0.340, 0.984, 0.156])
    ax_c.set_facecolor("#FFFFFF")
    ax_c.axis("off")
    ax_c.set_xlim(0, 14.0)
    ax_c.set_ylim(0, 2.75)

    row1 = [
        ("焦点HS-C2:0", "hist", 2, 0.85),
        ("焦点HS-C3:0", "hist", 3, 1.00),
        ("焦点HS-C4:0", "hist", 4, 1.08),
        ("焦点HS-C5:0", "hist", 5, 1.15),
        ("焦点HS-C6:0", "hist", 6, 1.22),
        ("复合SR-C2:0", "sero", 2, 1.05),
        ("核心DP-C2:0", "dopa", 2, 1.00),
    ]
    x_r1 = [0.85, 2.72, 4.65, 6.68, 8.80, 11.02, 13.02]
    for x0, (lbl, kind, n_t, w_sc) in zip(x_r1, row1):
        y_m = 2.18 if kind == "sero" else 2.08
        _draw_motif(ax_c, x0, y_m, kind, n_t, C["tail_red"], scale=0.72, fs=5.4, lw=1.18)
        ax_c.text(x0, 1.38, lbl, fontsize=7.8, ha="center", va="center", color="#111111")

    row2 = [
        ("核心CV-C2:0", "cad", 2),
        ("核心CV-C3:0", "cad", 3),
        ("核心CV-C5:0", "cad", 5),
        ("核心CV-C6:0", "cad", 6),
        ("核心CV-C7:0", "cad", 7),
        ("多环TR-C3:0", "tryp", 3),
    ]
    x_r2 = [1.05, 3.22, 5.52, 7.90, 10.38, 12.78]
    for x0, (lbl, kind, n_t) in zip(x_r2, row2):
        y_m2 = 0.86 if kind == "tryp" else 0.76
        _draw_motif(ax_c, x0, y_m2, kind, n_t, C["tail_red"], scale=0.70, fs=5.4, lw=1.18)
        ax_c.text(x0, 0.12, lbl, fontsize=7.8, ha="center", va="center", color="#111111")

    # ------------------------------------------------------------------
    # PANEL D: 阶梯式二分高共现互作网络 + 下方节点/边权双图例
    # ------------------------------------------------------------------
    fig.text(0.012, 0.326, "D", fontsize=17, fontweight="bold", ha="left", va="top", color="#111111")
    ax_d = fig.add_axes([0.015, 0.068, 0.448, 0.244])
    ax_d.set_facecolor("#FFFFFF")
    ax_d.axis("off")
    ax_d.set_xlim(0, 10.0)
    ax_d.set_ylim(0, 6.2)

    # 两个蓝框核心信号节点
    node_h3 = (8.90, 5.65, 1.80, 0.56, "焦点HS-C3:0", C["node_core"])
    node_h2 = (1.10, 0.50, 1.80, 0.56, "焦点HS-C2:0", C["node_core"])

    # 10 个对角阶梯节点：(label, type 'w'/'p', weight_to_h2, weight_to_h3)
    diag_specs = [
        ("系统节点-01", "w",  2.0,  2.0),
        ("系统节点-02", "w",  4.0,  3.0),
        ("核心簇群-01", "p", 12.0,  4.5),
        ("核心簇群-02", "p", 26.0,  5.5),
        ("核心簇群-03", "p", 38.0,  7.0),
        ("核心簇群-04", "p", 58.0, 11.0),
        ("核心簇群-05", "p", 95.0, 16.0),
        ("核心簇群-06", "p", 160.0, 18.0),
        ("核心簇群-07", "p", 62.0, 10.0),
        ("系统节点-03", "w", 108.0, 12.0),
    ]
    diag_xs = np.linspace(1.12, 8.92, len(diag_specs))
    diag_ys = np.linspace(5.45, 0.50, len(diag_specs))

    # 先画边（下层），确保清晰体现权重层次
    for (x_n, y_n), (lbl, ntype, w2, w3) in zip(zip(diag_xs, diag_ys), diag_specs):
        lw2 = 0.70 + (w2 / 168.0) ** 0.92 * 12.6
        lw3 = 0.62 + (w3 / 168.0) * 9.8
        ax_d.plot([node_h2[0], x_n], [node_h2[1], y_n], color=C["edge_gray"], lw=lw2, solid_capstyle="round", alpha=0.88, zorder=1)
        ax_d.plot([node_h3[0], x_n], [node_h3[1], y_n], color=C["edge_gray"], lw=lw3, solid_capstyle="round", alpha=0.78, zorder=1)

    # 再画节点（圆角矩形，黑边框）
    def _draw_node_box(ax, cx, cy, w, h, text, fc):
        box = patches.FancyBboxPatch(
            (cx - w / 2, cy - h / 2), w, h,
            boxstyle="round,pad=0.04,rounding_size=0.10",
            facecolor=fc, edgecolor="#1F1F1F", linewidth=1.0, zorder=3,
        )
        ax.add_patch(box)
        # 若换色后节点偏深则自动切白字
        rgba = to_rgba(fc)
        lum = 0.299 * rgba[0] + 0.587 * rgba[1] + 0.114 * rgba[2]
        tc = "#FFFFFF" if lum < 0.45 else "#111111"
        ax.text(cx, cy, text, fontsize=6.6, fontweight="bold" if fc != "#FFFFFF" else "normal",
                color=tc, ha="center", va="center", zorder=4)

    _draw_node_box(ax_d, node_h3[0], node_h3[1], node_h3[2], node_h3[3], node_h3[4], node_h3[5])
    _draw_node_box(ax_d, node_h2[0], node_h2[1], node_h2[2], node_h2[3], node_h2[4], node_h2[5])
    for (x_n, y_n), (lbl, ntype, _, _) in zip(zip(diag_xs, diag_ys), diag_specs):
        fc = C["node_sel"] if ntype == "p" else C["node_other"]
        _draw_node_box(ax_d, x_n, y_n, 1.66, 0.52, lbl, fc)

    # Panel D 下方双图例
    ax_dl = fig.add_axes([0.015, 0.008, 0.448, 0.062])
    ax_dl.axis("off")
    ax_dl.set_xlim(0, 10.0)
    ax_dl.set_ylim(0, 2.2)

    ax_dl.text(2.1, 2.02, "节点图例", fontsize=7.8, fontweight="bold", ha="center", va="top", color="#111111")
    leg_nodes = [
        (1.30, C["node_core"], "焦点核心信号"),
        (0.75, C["node_other"], "高共现系统模块"),
        (0.22, C["node_sel"], "验证实验入选簇"),
    ]
    for yl, fc, txt in leg_nodes:
        rect = patches.FancyBboxPatch((0.55, yl - 0.14), 1.35, 0.28,
                                      boxstyle="round,pad=0.01,rounding_size=0.05",
                                      facecolor=fc, edgecolor="#1F1F1F", lw=0.85)
        ax_dl.add_patch(rect)
        ax_dl.text(2.15, yl, txt, fontsize=6.6, color="#222222", va="center", ha="left")

    ax_dl.text(7.65, 2.02, "边权图例：共现频次 > 6.0", fontsize=7.6, fontweight="bold", ha="center", va="top", color="#111111")
    for yl, lw_b, txt in [(1.28, 0.9, "2"), (0.76, 4.8, "85"), (0.24, 9.2, "168")]:
        ax_dl.plot([6.85, 7.65], [yl, yl], color=C["edge_gray"], lw=lw_b, solid_capstyle="round")
        ax_dl.text(8.15, yl, txt, fontsize=6.6, color="#222222", va="center", ha="left")

    # ------------------------------------------------------------------
    # PANEL E: 上下双层 22 工况配对箱线散点图（含嵌图拓扑）
    # ------------------------------------------------------------------
    fig.text(0.482, 0.326, "E", fontsize=17, fontweight="bold", ha="left", va="top", color="#111111")
    ax_e1 = fig.add_axes([0.530, 0.214, 0.456, 0.104])
    ax_e2 = fig.add_axes([0.530, 0.102, 0.456, 0.104])

    group_names = [
        "基准介质", "增强介质", "簇群01-S1", "簇群02-S2", "簇群03-S3",
        "簇群04-S4", "簇群05-S5", "簇群06-S6", "簇群07-S7", "簇群08-S8", "簇群09-S9",
    ]
    cond_labels = []
    for g in group_names:
        cond_labels.append(f"{g} (0h)")
        cond_labels.append(f"{g} (72h)")

    # 22 组真实分布特征：E1 (HS-C2:0) 与 E2 (HS-C3:0)
    means_e1 = [
        0.02, 0.02, 0.02, 0.02,
        1.18, 2.02, 0.02, 0.12,
        0.02, 0.02, 0.02, 0.02,
        0.02, 0.38, 0.02, 0.02,
        0.02, 0.41, 0.02, 0.02,
        0.02, 0.02,
    ]
    stds_e1 = [
        0.008, 0.008, 0.008, 0.008,
        0.13, 0.22, 0.008, 0.045,
        0.008, 0.008, 0.008, 0.008,
        0.008, 0.068, 0.008, 0.008,
        0.008, 0.072, 0.008, 0.008,
        0.008, 0.008,
    ]
    means_e2 = [
        0.004, 0.004, 0.004, 0.004,
        0.004, 0.162, 0.004, 0.044,
        0.004, 0.004, 0.004, 0.004,
        0.004, 0.004, 0.004, 0.004,
        0.004, 0.342, 0.004, 0.004,
        0.004, 0.004,
    ]
    stds_e2 = [
        0.002, 0.002, 0.002, 0.002,
        0.002, 0.024, 0.002, 0.014,
        0.002, 0.002, 0.002, 0.002,
        0.002, 0.002, 0.002, 0.002,
        0.002, 0.022, 0.002, 0.002,
        0.002, 0.002,
    ]

    xs = np.arange(len(cond_labels))
    for ax_cur, means, stds, ylim, yticks, ylabel in [
        (ax_e1, means_e1, stds_e1, (-0.08, 2.38), [0.0, 0.5, 1.0, 1.5, 2.0], "信号幅值 (μM)"),
        (ax_e2, means_e2, stds_e2, (-0.018, 0.39), [0.00, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35], "信号幅值 (μM)"),
    ]:
        ax_cur.set_facecolor("#FFFFFF")
        for y in yticks:
            ax_cur.axhline(y, color="#EFEFEF", lw=0.5, zorder=0)

        for i in range(len(cond_labels)):
            col = C["box_pal"][i // 2]
            pts = np.clip(rng.normal(means[i], stds[i], 5), 0.0, ylim[1] * 0.98)
            bp = ax_cur.boxplot(
                [pts], positions=[i], widths=0.68, patch_artist=True, showfliers=False,
                boxprops=dict(facecolor=to_rgba(col, 0.22), edgecolor=col, linewidth=1.0),
                medianprops=dict(color=col, linewidth=1.30),
                whiskerprops=dict(color=col, linewidth=0.92),
                capprops=dict(color=col, linewidth=0.92),
                zorder=2,
            )
            jitter = rng.uniform(-0.18, 0.18, len(pts))
            ax_cur.scatter(i + jitter, pts, s=14, color=col, alpha=0.84, edgecolors="none", zorder=3)

        ax_cur.set_ylim(*ylim)
        ax_cur.set_xlim(-0.8, len(cond_labels) - 0.2)
        ax_cur.set_yticks(yticks)
        ax_cur.tick_params(axis="y", labelsize=6.6, length=2.2, width=0.55, color="#666666")
        ax_cur.set_ylabel(ylabel, fontsize=7.6, color="#111111", labelpad=3)
        ax_cur.spines["top"].set_visible(False)
        ax_cur.spines["right"].set_visible(False)
        ax_cur.spines["left"].set_color("#555555")
        ax_cur.spines["bottom"].set_color("#555555")
        ax_cur.spines["left"].set_linewidth(0.7)
        ax_cur.spines["bottom"].set_linewidth(0.7)

    ax_e1.set_xticks(xs)
    ax_e1.set_xticklabels([])
    ax_e1.tick_params(axis="x", length=0)

    ax_e2.set_xticks(xs)
    ax_e2.set_xticklabels(cond_labels, rotation=90, ha="center", va="top", fontsize=5.35, color="#222222")
    ax_e2.tick_params(axis="x", length=2.2, width=0.55, pad=3.0, color="#666666")

    # Panel E 上下两幅嵌图结构示意图（复用 _draw_motif）
    ax_ins1 = fig.add_axes([0.750, 0.246, 0.155, 0.068])
    ax_ins1.axis("off")
    ax_ins1.set_xlim(-1.6, 1.8)
    ax_ins1.set_ylim(-0.9, 1.0)
    _draw_motif(ax_ins1, 0.0, 0.20, "hist", 2, C["tail_red"], scale=0.86, fs=5.5, lw=1.15)
    ax_ins1.text(0.05, -0.62, "焦点HS-C2:0", fontsize=7.6, ha="center", va="center", color="#111111")

    ax_ins2 = fig.add_axes([0.548, 0.138, 0.155, 0.068])
    ax_ins2.axis("off")
    ax_ins2.set_xlim(-1.6, 1.9)
    ax_ins2.set_ylim(-0.9, 1.0)
    _draw_motif(ax_ins2, -0.05, 0.22, "hist", 3, C["tail_red"], scale=0.82, fs=5.3, lw=1.15)
    ax_ins2.text(0.05, -0.62, "焦点HS-C3:0", fontsize=7.6, ha="center", va="center", color="#111111")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    make_figure(out_path)
