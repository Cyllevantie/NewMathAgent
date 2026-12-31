# -*- coding: utf-8 -*-
"""三联空间传播与迁移网络示意图模板：隔室状态转移流 + 合成山体地形子区域耦合 + 区域空间交通网络。

支持通过环境变量 ``NMA_FIG_PALETTE`` / ``NMA_FIG_CUSTOM_COLORS`` / ``NMA_FIG_CMAP`` /
``NMA_FIG_CUSTOM_CMAP_STOPS`` 实时切换配色方案，输出路径从命令行参数或 ``NMA_FIG_OUT_PNG`` 读取。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import LightSource
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.interpolate import make_interp_spline
from scipy.ndimage import gaussian_filter
from scipy.spatial import Delaunay

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break

from core.figures.geo_basemap import load_world_lonlat
from core.figures.plot_utils import get_colormap, get_palette, lighten_hex


def _configure_fonts() -> None:
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "SimSun",
        "PingFang SC",
        "Noto Sans CJK SC",
        "DejaVu Sans",
    ]
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["mathtext.fontset"] = "stix"
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["svg.fonttype"] = "none"


def _hex_blend(c1: str, c2: str, t: float) -> str:
    r1, g1, b1 = mcolors.to_rgb(c1)
    r2, g2, b2 = mcolors.to_rgb(c2)
    t = float(np.clip(t, 0.0, 1.0))
    return mcolors.to_hex((r1 * (1 - t) + r2 * t, g1 * (1 - t) + g2 * t, b1 * (1 - t) + b2 * t))


def _resolve_theme() -> dict[str, object]:
    """解析实时配色与默认参考配色。"""
    has_pal_env = bool(
        str(os.environ.get("NMA_FIG_PALETTE") or "").strip()
        or str(os.environ.get("NMA_FIG_CUSTOM_COLORS") or "").strip()
    )
    has_cmap_env = bool(
        str(os.environ.get("NMA_FIG_CMAP") or "").strip()
        or str(os.environ.get("NMA_FIG_CUSTOM_CMAP_STOPS") or "").strip()
    )

    if has_pal_env:
        pal = list(get_palette("auto"))
        if len(pal) < 2:
            pal = ["#1E4E79", "#0F8B8D", "#D97706", "#9B2C2C", "#5B6C8F", "#6B8E23"]
        n = len(pal)
        c1 = pal[0]
        c2 = pal[1 % n]
        c_mobile = lighten_hex(pal[2 % n], 0.24)
        c_infect = lighten_hex(pal[4 % n], 0.22)
        c_flux = pal[2 % n]
        c_flux_edge = _hex_blend(c_flux, "#1A1A1A", 0.52)
        c_net = c2
        c_node_hi = _hex_blend(c1, c2, 0.45)
        c_land = lighten_hex(c1, 0.94)
        c_coast = _hex_blend(c1, "#334155", 0.45)
    else:
        c1 = "#2E7EB8"          # 前5%连边与常规节点（钢青蓝）
        c2 = "#C83232"          # 前1%强连边与交通迁移网络（绯红）
        c_mobile = "#F3CE5D"    # 潜在流动组（暖琥珀黄）
        c_infect = "#9B7B99"    # 感染传播组（灰紫）
        c_flux = "#F2BC24"      # 双向迁移通量箭头与标签
        c_flux_edge = "#6B4400" # 箭头与文字描边深色
        c_net = "#C83232"       # 中心地形面板迁移走廊
        c_node_hi = "#4A5285"   # 高权重枢纽节点
        c_land = "#F6F8FA"      # 国家内部底色
        c_coast = "#4A5568"     # 海岸线轮廓色

    cmap_obj = get_colormap() if has_cmap_env else None
    return {
        "c1": c1,
        "c2": c2,
        "c_mobile": c_mobile,
        "c_infect": c_infect,
        "c_flux": c_flux,
        "c_flux_edge": c_flux_edge,
        "c_net": c_net,
        "c_node_hi": c_node_hi,
        "c_land": c_land,
        "c_coast": c_coast,
        "c_border": "#2D3748",
        "c_ink": "#111827",
        "cmap": cmap_obj,
        "has_cmap_env": has_cmap_env,
    }


def _draw_compartment_panel(ax: plt.Axes, ax_leg: plt.Axes, theme: dict[str, object]) -> None:
    """左栏：隔室状态转移流程图（含双状态分区背景与底部图例）。"""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_facecolor("white")
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_edgecolor(theme["c_border"])
        sp.set_linewidth(1.0)

    c_mobile = str(theme["c_mobile"])
    c_infect = str(theme["c_infect"])
    c_ink = str(theme["c_ink"])

    # 1) 双 translucent 状态分区背景
    # 潜在流动组：覆盖 S_i, E_i, P_i, I_i, A_i, R_i 并形成标志性对角斜边
    poly_mobile = np.array([
        [0.028, 0.942],
        [0.922, 0.942],
        [0.922, 0.036],
        [0.720, 0.036],
        [0.028, 0.695],
    ])
    ax.add_patch(Polygon(poly_mobile, closed=True, facecolor=c_mobile, edgecolor="none", alpha=0.68, zorder=1))

    # 感染传播组：覆盖 P_i, I_i, A_i（右边缘略超潜在流动组以显示本色）
    poly_infect = np.array([
        [0.728, 0.935],
        [0.958, 0.935],
        [0.958, 0.365],
        [0.376, 0.365],
        [0.376, 0.565],
    ])
    ax.add_patch(Polygon(poly_infect, closed=True, facecolor=c_infect, edgecolor="none", alpha=0.58, zorder=2))

    # 2) 3x3 隔室方框布局
    bw, bh = 0.146, 0.160
    x_cols = [0.118, 0.468, 0.828]
    y_rows = [0.835, 0.478, 0.132]

    boxes = {
        "S": (x_cols[0], y_rows[0], r"$S_i$"),
        "E": (x_cols[1], y_rows[0], r"$E_i$"),
        "P": (x_cols[2], y_rows[0], r"$P_i$"),
        "H": (x_cols[0], y_rows[1], r"$H_i$"),
        "I": (x_cols[1], y_rows[1], r"$I_i$"),
        "A": (x_cols[2], y_rows[1], r"$A_i$"),
        "D": (x_cols[0], y_rows[2], r"$D_i$"),
        "Q": (x_cols[1], y_rows[2], r"$Q_i$"),
        "R": (x_cols[2], y_rows[2], r"$R_i$"),
    }

    for key, (cx, cy, label) in boxes.items():
        ax.add_patch(
            Rectangle(
                (cx - bw / 2, cy - bh / 2),
                bw,
                bh,
                facecolor=(1.0, 1.0, 1.0, 0.62),
                edgecolor=c_ink,
                linewidth=0.85,
                zorder=4,
            )
        )
        ax.text(cx, cy, label, fontsize=14.0, ha="center", va="center", color=c_ink, zorder=6)

    # 3) 通用箭头辅助函数
    def _arrow(p0: tuple[float, float], p1: tuple[float, float], lw: float = 0.85, ms: float = 9.0, z: int = 5) -> None:
        arr = FancyArrowPatch(
            p0,
            p1,
            arrowstyle="-|>",
            mutation_scale=ms,
            linewidth=lw,
            color=c_ink,
            shrinkA=0.0,
            shrinkB=0.0,
            zorder=z,
        )
        ax.add_patch(arr)

    def _edge_x(key: str, side: str) -> float:
        cx = boxes[key][0]
        return cx + (bw / 2 if side == "R" else -bw / 2)

    def _edge_y(key: str, side: str) -> float:
        cy = boxes[key][1]
        return cy + (bh / 2 if side == "T" else -bh / 2)

    # S_i -> E_i + λ 感染力调节框 + I_i -> λ 虚线/细实线指向
    lam_x, lam_y = (x_cols[0] + x_cols[1]) / 2.0, y_rows[0] + 0.044
    lam_w, lam_h = 0.078, 0.088
    _arrow((_edge_x("S", "R"), y_rows[0]), (_edge_x("E", "L"), y_rows[0]))
    ax.add_patch(
        Rectangle(
            (lam_x - lam_w / 2, lam_y - lam_h / 2),
            lam_w,
            lam_h,
            facecolor=_hex_blend(c_infect, "#8E6F4E", 0.35),
            edgecolor=c_ink,
            linewidth=0.65,
            alpha=0.82,
            zorder=5,
        )
    )
    ax.text(lam_x, lam_y, r"$\lambda$", fontsize=11.5, ha="center", va="center", color=c_ink, zorder=7)
    _arrow((x_cols[1] - 0.015, _edge_y("I", "T")), (lam_x + 0.008, lam_y - lam_h / 2), lw=0.65, ms=7.2, z=5)

    # E_i -> P_i
    _arrow((_edge_x("E", "R"), y_rows[0]), (_edge_x("P", "L"), y_rows[0]))
    ax.text((x_cols[1] + x_cols[2]) / 2.0, y_rows[0] + 0.056, r"$\delta_E$", fontsize=11.5, ha="center", va="center", color=c_ink, zorder=7)

    # P_i -> I_i (斜向)
    p_start = (_edge_x("P", "L"), _edge_y("P", "B") + 0.012)
    i_end = (_edge_x("I", "R"), _edge_y("I", "T") - 0.012)
    _arrow(p_start, i_end)
    ax.text(
        (p_start[0] + i_end[0]) / 2.0 + 0.042,
        (p_start[1] + i_end[1]) / 2.0 - 0.030,
        r"$\sigma\delta_P$",
        fontsize=11.0,
        ha="center",
        va="center",
        color=c_ink,
        zorder=7,
    )

    # P_i -> A_i (竖直)
    _arrow((x_cols[2], _edge_y("P", "B")), (x_cols[2], _edge_y("A", "T")))
    ax.text(
        x_cols[2],
        (y_rows[0] + y_rows[1]) / 2.0,
        r"$(1\!-\!\sigma)\delta_P$",
        fontsize=9.4,
        ha="center",
        va="center",
        color=c_ink,
        bbox=dict(boxstyle="round,pad=0.18", facecolor=_hex_blend(_hex_blend(c_mobile, c_infect, 0.50), "#FFFFFF", 0.32), edgecolor="none", alpha=0.92),
        zorder=7,
    )

    # I_i -> H_i (向左水平)
    _arrow((_edge_x("I", "L"), y_rows[1]), (_edge_x("H", "R"), y_rows[1]))
    ax.text(
        (x_cols[0] + x_cols[1]) / 2.0,
        y_rows[1] + 0.056,
        r"$(1\!-\!\zeta)\eta$",
        fontsize=10.2,
        ha="center",
        va="center",
        color=c_ink,
        zorder=7,
    )

    # H_i -> D_i (竖直向下)
    _arrow((x_cols[0], _edge_y("H", "B")), (x_cols[0], _edge_y("D", "T")))
    ax.text(
        x_cols[0] + 0.044,
        (y_rows[1] + y_rows[2]) / 2.0 + 0.014,
        r"$\alpha_H$",
        fontsize=10.8,
        ha="center",
        va="center",
        color=c_ink,
        zorder=7,
    )

    # I_i -> D_i (斜向左下)
    id_s = (_edge_x("I", "L") + 0.012, _edge_y("I", "B"))
    id_e = (_edge_x("D", "R"), _edge_y("D", "T") - 0.014)
    _arrow(id_s, id_e, lw=0.75)
    ax.text(
        (id_s[0] + id_e[0]) / 2.0 + 0.056,
        (id_s[1] + id_e[1]) / 2.0 + 0.004,
        r"$\alpha_I$",
        fontsize=10.8,
        ha="center",
        va="center",
        color=c_ink,
        zorder=7,
    )

    # I_i -> Q_i (竖直向下)
    _arrow((x_cols[1], _edge_y("I", "B")), (x_cols[1], _edge_y("Q", "T")))
    ax.text(
        x_cols[1] + 0.044,
        (y_rows[1] + y_rows[2]) / 2.0 + 0.010,
        r"$\zeta\eta$",
        fontsize=10.8,
        ha="center",
        va="center",
        color=c_ink,
        zorder=7,
    )

    # I_i -> R_i (斜向右下)
    ir_s = (_edge_x("I", "R") - 0.012, _edge_y("I", "B"))
    ir_e = (_edge_x("R", "L"), _edge_y("R", "T") - 0.008)
    _arrow(ir_s, ir_e, lw=0.80)
    ax.text(
        (ir_s[0] + ir_e[0]) / 2.0 + 0.036,
        (ir_s[1] + ir_e[1]) / 2.0 + 0.022,
        r"$\gamma_I$",
        fontsize=10.8,
        ha="center",
        va="center",
        color=c_ink,
        zorder=7,
    )

    # A_i -> R_i (竖直向下)
    _arrow((x_cols[2], _edge_y("A", "B")), (x_cols[2], _edge_y("R", "T")))
    ax.text(
        x_cols[2] + 0.044,
        (y_rows[1] + y_rows[2]) / 2.0 + 0.012,
        r"$\gamma_A$",
        fontsize=10.8,
        ha="center",
        va="center",
        color=c_ink,
        zorder=7,
    )

    # Q_i -> R_i (水平向右)
    _arrow((_edge_x("Q", "R"), y_rows[2]), (_edge_x("R", "L"), y_rows[2]))
    ax.text(
        (x_cols[1] + x_cols[2]) / 2.0,
        y_rows[2] + 0.045,
        r"$\gamma_Q$",
        fontsize=10.6,
        ha="center",
        va="center",
        color=c_ink,
        zorder=7,
    )

    # H_i -> R_i (沿左外侧与底边环绕箭头)
    path_x = [_edge_x("H", "L"), 0.018, 0.018, x_cols[2]]
    path_y = [y_rows[1], y_rows[1], 0.024, 0.024]
    ax.plot(path_x, path_y, color=c_ink, linewidth=0.75, zorder=5)
    _arrow((x_cols[2], 0.024), (x_cols[2], _edge_y("R", "B")), lw=0.75, ms=7.8, z=5)
    ax.text(
        (x_cols[1] + x_cols[2]) / 2.0,
        0.068,
        r"$\gamma_H$",
        fontsize=10.6,
        ha="center",
        va="center",
        color=c_ink,
        zorder=7,
    )

    # 4) 底部图例
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.axis("off")

    ax_leg.add_patch(Rectangle((0.08, 0.24), 0.072, 0.50, facecolor=c_mobile, edgecolor="none", alpha=0.72))
    ax_leg.text(0.172, 0.49, "潜在流动组", fontsize=11.5, va="center", ha="left", color=c_ink)

    ax_leg.add_patch(Rectangle((0.55, 0.24), 0.072, 0.50, facecolor=c_infect, edgecolor="none", alpha=0.62))
    ax_leg.text(0.642, 0.49, "感染传播组", fontsize=11.5, va="center", ha="left", color=c_ink)


def _generate_synthetic_dem(ny: int = 380, nx: int = 460) -> np.ndarray:
    """用平滑 2D 高斯山脊与多尺度分形山谷噪声生成合成地形高程场（零外部位图）。"""
    rng = np.random.default_rng(171508)
    y = np.linspace(0.0, 1.0, ny)
    x = np.linspace(0.0, 1.0, nx)
    X, Y = np.meshgrid(x, y)

    # 宽阔柔和的主山脊（左上—中上斜向山脉）与开阔谷地盆地趋势
    dem = (
        1.10 * np.exp(-(((X - 0.28) * 1.05 + (Y - 0.82) * 1.50) ** 2) / 0.16)
        + 0.85 * np.exp(-(((X - 0.66) * 0.85 - (Y - 0.72) * 1.35) ** 2) / 0.18)
        + 0.56 * np.exp(-(((X - 0.06) ** 2) / 0.10 + ((Y - 0.30) ** 2) / 0.16))
        + 0.42 * np.exp(-(((X - 0.90) ** 2) / 0.11 + ((Y - 0.20) ** 2) / 0.14))
        - 0.48 * np.exp(-(((X - 0.44) ** 2) / 0.14 + ((Y - 0.36) ** 2) / 0.13))
    )

    # 大尺度各向异性脊状肌理，避免高频颗粒感，复刻真实 DEM 柔和起伏
    raw1 = gaussian_filter(rng.standard_normal((ny, nx)), sigma=(24.0, 38.0))
    raw2 = gaussian_filter(rng.standard_normal((ny, nx)), sigma=(12.0, 19.0))
    raw3 = gaussian_filter(rng.standard_normal((ny, nx)), sigma=(5.5, 9.0))
    raw4 = gaussian_filter(rng.standard_normal((ny, nx)), sigma=(2.4, 3.8))

    def _norm(arr: np.ndarray) -> np.ndarray:
        return (arr - arr.mean()) / (arr.std() + 1e-9)

    ridge1 = 1.0 - np.abs(_norm(raw1))
    ridge2 = 1.0 - np.abs(_norm(raw2))
    ridge3 = 1.0 - np.abs(_norm(raw3))
    fine = _norm(raw4)

    dem = dem + 0.36 * ridge1 + 0.18 * ridge2 + 0.08 * ridge3 + 0.018 * fine
    dem = gaussian_filter(dem, sigma=1.1)
    dem = (dem - dem.min()) / (dem.max() - dem.min() + 1e-9)
    return dem


def _draw_patch_matrix(
    ax: plt.Axes,
    cx: float,
    cy: float,
    w: float,
    h: float,
    label: str,
    theme: dict[str, object],
    label_pos: tuple[float, float],
    lw_scale: float = 1.0,
) -> None:
    """在合成地形上绘制子区域 3x3 隔室耦合微矩阵卡片。"""
    x0, y0 = cx - w / 2, cy - h / 2
    c_mobile = str(theme["c_mobile"])
    c_infect = str(theme["c_infect"])

    # 卡片底板与外框
    ax.add_patch(
        Rectangle(
            (x0, y0),
            w,
            h,
            facecolor="#FFFFFF",
            edgecolor=str(theme["c_border"]),
            linewidth=0.80 * lw_scale,
            zorder=5,
        )
    )

    # 与左栏一致的双状态区微缩斜三角形
    tri_mobile = np.array([
        [x0, y0 + h],
        [x0 + w, y0 + h],
        [x0 + w, y0],
    ])
    ax.add_patch(Polygon(tri_mobile, closed=True, facecolor=c_mobile, edgecolor="none", alpha=0.68, zorder=5.2))

    tri_infect = np.array([
        [x0 + 0.42 * w, y0 + 0.42 * h],
        [x0 + w, y0 + h],
        [x0 + w, y0 + 0.34 * h],
    ])
    ax.add_patch(Polygon(tri_infect, closed=True, facecolor=c_infect, edgecolor="none", alpha=0.60, zorder=5.4))

    # 3x3 微型隔室方格
    pad_x, pad_y = w * 0.08, h * 0.08
    cell_w = w * 0.19
    cell_h = h * 0.19
    xs = np.linspace(x0 + pad_x + cell_w / 2, x0 + w - pad_x - cell_w / 2, 3)
    ys = np.linspace(y0 + pad_y + cell_h / 2, y0 + h - pad_y - cell_h / 2, 3)
    for gx in xs:
        for gy in ys:
            ax.add_patch(
                Rectangle(
                    (gx - cell_w / 2, gy - cell_h / 2),
                    cell_w,
                    cell_h,
                    facecolor=(1.0, 1.0, 1.0, 0.62),
                    edgecolor=str(theme["c_border"]),
                    linewidth=0.55 * lw_scale,
                    zorder=6,
                )
            )

    # 区域编号 i / j / k（白色高对比字体加暗色细描边）
    txt = ax.text(
        label_pos[0],
        label_pos[1],
        label,
        fontsize=15.0,
        fontweight="bold",
        color="#FFFFFF",
        ha="center",
        va="center",
        zorder=8,
    )
    txt.set_path_effects([pe.withStroke(linewidth=1.8, foreground="#334155")])


def _smooth_curve(pts: list[tuple[float, float]], n: int = 160) -> tuple[np.ndarray, np.ndarray]:
    arr = np.asarray(pts, dtype=float)
    d = np.sqrt(np.sum(np.diff(arr, axis=0) ** 2, axis=1))
    t = np.concatenate([[0.0], np.cumsum(d)])
    t = t / (t[-1] + 1e-9)
    tt = np.linspace(0.0, 1.0, n)
    k = min(3, len(arr) - 1)
    sx = make_interp_spline(t, arr[:, 0], k=k)(tt)
    sy = make_interp_spline(t, arr[:, 1], k=k)(tt)
    return sx, sy


def _draw_flux_pair(
    ax: plt.Axes,
    center: tuple[float, float],
    angle_deg: float,
    length: float,
    sep: float,
    label_fwd: str,
    label_rev: str,
    theme: dict[str, object],
    off_fwd: tuple[float, float],
    off_rev: tuple[float, float],
) -> None:
    """绘制一对双向通量彩色实心箭头及其带描边数学标签。"""
    rad = np.deg2rad(angle_deg)
    u = np.array([np.cos(rad), np.sin(rad)])
    v = np.array([-np.sin(rad), np.cos(rad)])
    c = np.array(center, dtype=float)

    c_flux = str(theme["c_flux"])
    c_edge = str(theme["c_flux_edge"])

    # 正向箭头（沿 +u，偏移 +v）
    p0_f = c - 0.5 * length * u + 0.5 * sep * v
    p1_f = c + 0.5 * length * u + 0.5 * sep * v
    ax.add_patch(
        FancyArrowPatch(
            tuple(p0_f),
            tuple(p1_f),
            arrowstyle="Simple,tail_width=2.1,head_width=6.4,head_length=5.8",
            facecolor=c_flux,
            edgecolor=c_edge,
            linewidth=0.55,
            zorder=7,
        )
    )
    # 反向箭头（沿 -u，偏移 -v）
    p0_r = c + 0.5 * length * u - 0.5 * sep * v
    p1_r = c - 0.5 * length * u - 0.5 * sep * v
    ax.add_patch(
        FancyArrowPatch(
            tuple(p0_r),
            tuple(p1_r),
            arrowstyle="Simple,tail_width=2.1,head_width=6.4,head_length=5.8",
            facecolor=c_flux,
            edgecolor=c_edge,
            linewidth=0.55,
            zorder=7,
        )
    )

    for lbl, off in ((label_fwd, off_fwd), (label_rev, off_rev)):
        t = ax.text(
            center[0] + off[0],
            center[1] + off[1],
            lbl,
            fontsize=12.8,
            fontweight="normal",
            color=c_flux,
            ha="center",
            va="center",
            zorder=9,
        )
        t.set_path_effects([pe.withStroke(linewidth=0.95, foreground=c_edge)])


def _draw_terrain_panel(ax: plt.Axes, ax_leg: plt.Axes, theme: dict[str, object]) -> None:
    """中栏：程序化山体阴影地形 + 交通迁移走廊 + 3 个子区域矩阵 + 双向通量标注。"""
    dem = _generate_synthetic_dem()
    ls = LightSource(azdeg=318, altdeg=38)
    shade = ls.hillshade(dem, vert_exag=2.05, dx=0.015, dy=0.015)

    # 默认柔和银灰地形质感；若用户显式指定 colormap，则轻微叠染以维持地形辨识度
    g = np.clip(0.40 + 0.50 * shade, 0.0, 1.0)
    rgb_gray = np.stack([g, g, g], axis=-1)
    if theme["has_cmap_env"] and theme["cmap"] is not None:
        rgb_cm = theme["cmap"](dem)[:, :, :3]
        tinted = np.clip(0.50 + 0.50 * rgb_cm, 0.0, 1.0) * (0.62 + 0.44 * shade[..., None])
        img = np.clip(0.76 * rgb_gray + 0.24 * tinted, 0.0, 1.0)
    else:
        img = rgb_gray

    ax.imshow(img, extent=(0.0, 1.0, 0.0, 1.0), origin="lower", aspect="auto", zorder=0, interpolation="bicubic")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)

    # 交通迁移网络曲线（红线）
    c_net = str(theme["c_net"])
    corridors = [
        # i -> j 主干走廊
        [(0.00, 0.62), (0.14, 0.70), (0.31, 0.71), (0.46, 0.76), (0.61, 0.80), (0.80, 0.84), (0.93, 0.90), (0.96, 1.00)],
        # i -> k 西南侧干道
        [(0.02, 0.56), (0.13, 0.49), (0.09, 0.37), (0.19, 0.25), (0.38, 0.23), (0.52, 0.18), (0.62, 0.20)],
        # j -> k 东侧干道（略微内收，确保右侧箭头与文字留白充足）
        [(0.86, 0.74), (0.86, 0.56), (0.82, 0.38), (0.74, 0.28), (0.68, 0.19), (0.63, 0.08), (0.58, 0.00)],
        # 南部支线
        [(0.64, 0.18), (0.72, 0.08), (0.76, 0.00)],
    ]
    for pts in corridors:
        sx, sy = _smooth_curve(pts, n=180)
        ax.plot(sx, sy, color="#FFFFFF", linewidth=1.6, alpha=0.22, zorder=2.8)
        ax.plot(sx, sy, color=c_net, linewidth=1.05, alpha=0.92, zorder=3.0)

    # 三个子区域 3x3 隔室耦合矩阵卡片
    _draw_patch_matrix(ax, cx=0.148, cy=0.718, w=0.245, h=0.260, label=r"$i$", theme=theme, label_pos=(0.305, 0.625), lw_scale=1.0)
    _draw_patch_matrix(ax, cx=0.836, cy=0.808, w=0.205, h=0.225, label=r"$j$", theme=theme, label_pos=(0.706, 0.742), lw_scale=0.92)
    _draw_patch_matrix(ax, cx=0.618, cy=0.212, w=0.165, h=0.185, label=r"$k$", theme=theme, label_pos=(0.626, 0.345), lw_scale=0.82)

    # 三对双向通量箭头与数学标注（紧凑成对排布并远离画布边缘）
    _draw_flux_pair(
        ax,
        center=(0.455, 0.755),
        angle_deg=22.0,
        length=0.115,
        sep=0.038,
        label_fwd=r"$C_{ij}^x$",
        label_rev=r"$C_{ji}^x$",
        theme=theme,
        off_fwd=(-0.024, 0.098),
        off_rev=(0.028, -0.094),
    )
    _draw_flux_pair(
        ax,
        center=(0.185, 0.258),
        angle_deg=-34.0,
        length=0.112,
        sep=0.038,
        label_fwd=r"$C_{ik}^x$",
        label_rev=r"$C_{ki}^x$",
        theme=theme,
        off_fwd=(-0.048, -0.095),
        off_rev=(0.056, 0.088),
    )
    _draw_flux_pair(
        ax,
        center=(0.836, 0.495),
        angle_deg=-82.0,
        length=0.118,
        sep=0.038,
        label_fwd=r"$C_{jk}^x$",
        label_rev=r"$C_{kj}^x$",
        theme=theme,
        off_fwd=(0.088, -0.088),
        off_rev=(-0.084, 0.058),
    )

    # 底部图例
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.axis("off")
    ax_leg.plot([0.24, 0.315], [0.49, 0.49], color=c_net, linewidth=1.45, solid_capstyle="round")
    ax_leg.text(0.34, 0.49, "交通迁移网络", fontsize=11.5, va="center", ha="left", color=str(theme["c_ink"]))


def _sample_nodes_in_italy(rings: list[np.ndarray]) -> tuple[np.ndarray, np.ndarray, list[int]]:
    """在意大利本土、西西里岛、撒丁岛矢量多边形内生成空间交通网络节点。"""
    rng = np.random.default_rng(20261715)
    paths = [MplPath(r) for r in rings]

    # 按地区设置真实城市群密度中心（北部波河平原更密）
    hubs = [
        # (lon, lat, weight)
        (9.19, 45.46, 3.0),   # 米兰
        (7.69, 45.07, 2.4),   # 都灵
        (12.32, 45.44, 2.2),  # 威尼斯
        (11.34, 44.49, 2.3),  # 博洛尼亚
        (8.95, 44.41, 1.9),   # 热那亚
        (10.99, 45.44, 2.0),  # 维罗纳
        (11.25, 43.77, 2.1),  # 佛罗伦萨
        (12.50, 41.90, 2.8),  # 罗马
        (14.27, 40.85, 2.5),  # 那不勒斯
        (16.87, 41.12, 1.8),  # 巴里
        (14.77, 40.68, 1.6),  # 萨勒诺
        (13.52, 43.62, 1.5),  # 安科纳
        (16.25, 39.30, 1.2),  # 科森扎
        (13.36, 38.12, 2.0),  # 巴勒莫（西西里）
        (15.09, 37.50, 1.9),  # 卡塔尼亚（西西里）
        (15.55, 38.19, 1.4),  # 墨西拿
        (9.11, 39.22, 1.8),   # 卡利亚里（撒丁）
        (8.56, 40.73, 1.5),   # 萨萨里（撒丁）
    ]

    pts_list: list[np.ndarray] = []
    region_ids: list[int] = []

    # 1) 关键枢纽先落入（若略有偏移则保留在多边形内者）
    for lon, lat, _ in hubs:
        p = np.array([[lon, lat]])
        for rid, pth in enumerate(paths):
            if pth.contains_point((lon, lat)):
                pts_list.append(p[0])
                region_ids.append(rid)
                break

    # 2) 按区域密度采样候选网格并严格裁剪到多边形内
    targets = [152, 24, 18]  # 本土、西西里、撒丁
    for rid, (ring, pth, n_target) in enumerate(zip(rings, paths, targets)):
        x_min, x_max = float(ring[:, 0].min()), float(ring[:, 0].max())
        y_min, y_max = float(ring[:, 1].min()), float(ring[:, 1].max())
        cur = sum(1 for r in region_ids if r == rid)
        attempts = 0
        min_d = 0.31 if rid == 0 else 0.24
        while cur < n_target and attempts < 8000:
            attempts += 1
            lx = rng.uniform(x_min + 0.08, x_max - 0.08)
            ly = rng.uniform(y_min + 0.08, y_max - 0.08)
            if not pth.contains_point((lx, ly)):
                continue
            if rid == 0 and ly < 43.0 and rng.random() > 0.72:
                continue
            if rid == 0 and ly >= 44.3 and lx < 12.4:
                d_req = 0.26
            else:
                d_req = min_d
            if pts_list:
                existing = np.asarray(pts_list)
                dists = np.sqrt((existing[:, 0] - lx) ** 2 + (existing[:, 1] - ly) ** 2)
                if np.min(dists) < d_req:
                    continue
            pts_list.append(np.array([lx, ly]))
            region_ids.append(rid)
            cur += 1

    pts = np.asarray(pts_list, dtype=float)

    # 根据距主要都市圈距离赋予节点规模权重（重力模型引力质量）
    masses = np.ones(len(pts), dtype=float)
    for i, (lx, ly) in enumerate(pts):
        score = 0.55
        for hlon, hlat, hw in hubs:
            d2 = (lx - hlon) ** 2 + (ly - hlat) ** 2
            score += hw * np.exp(-d2 / 0.55)
        masses[i] = score * rng.uniform(0.75, 1.25)

    return pts, masses, region_ids


def _draw_network_map_panel(ax: plt.Axes, ax_leg: plt.Axes, theme: dict[str, object]) -> None:
    """右栏：离线矢量意大利轮廓 + 双等级加权空间交通网络。"""
    world = load_world_lonlat()
    ita_rings = world.get("ITA", [])
    if not ita_rings:
        raise RuntimeError("Missing ITA polygon in core.figures.geo_basemap")

    c1 = str(theme["c1"])
    c2 = str(theme["c2"])
    c_node_hi = str(theme["c_node_hi"])
    c_land = str(theme["c_land"])
    c_coast = str(theme["c_coast"])
    c_ink = str(theme["c_ink"])

    # 1) 绘制国家与岛屿海岸线底图
    for ring in ita_rings:
        ax.add_patch(
            Polygon(
                ring,
                closed=True,
                facecolor=c_land,
                edgecolor=c_coast,
                linewidth=0.72,
                zorder=1,
            )
        )

    # 2) 构建区域内部节点与重力加权连边（严格裁剪跨海弦线）
    pts, masses, rids = _sample_nodes_in_italy(ita_rings)
    rids_arr = np.asarray(rids, dtype=int)
    region_paths = [MplPath(r) for r in ita_rings]

    def _edge_inside(a: int, b: int, pth: MplPath) -> bool:
        p0, p1 = pts[a], pts[b]
        for f in (0.25, 0.50, 0.75):
            if not pth.contains_point((float(p0[0] + (p1[0] - p0[0]) * f), float(p0[1] + (p1[1] - p0[1]) * f))):
                return False
        return True

    edges: list[tuple[int, int, float]] = []
    seen: set[tuple[int, int]] = set()
    for rid in (0, 1, 2):
        idx = np.where(rids_arr == rid)[0]
        if len(idx) < 4:
            continue
        pth = region_paths[rid]
        sub = pts[idx]
        tri = Delaunay(sub)
        for s in tri.simplices:
            for a_loc, b_loc in ((s[0], s[1]), (s[1], s[2]), (s[2], s[0])):
                a, b = int(idx[a_loc]), int(idx[b_loc])
                key = (a, b) if a < b else (b, a)
                if key in seen:
                    continue
                d = float(np.hypot(pts[a, 0] - pts[b, 0], pts[a, 1] - pts[b, 1]))
                max_d = 1.48 if rid == 0 else 1.42
                if d > max_d or not _edge_inside(a, b, pth):
                    continue
                seen.add(key)
                # 适度归一化引力权重，使前1%强连边自然贯穿南北主干而非仅聚集北部
                w = (masses[a] * masses[b]) / (d ** 1.25 + 0.30)
                edges.append((a, b, w))

    # 沿着亚平宁纵向骨干补充少量相邻枢纽连边（确保罗马-佛罗伦萨-博洛尼亚-那不勒斯-米兰走廊连通）
    backbone_edges: list[tuple[int, int]] = []
    main_idx = np.where(rids_arr == 0)[0]
    hub_order = [
        (7.69, 45.07), (9.19, 45.46), (10.99, 45.44), (12.32, 45.44),
        (11.34, 44.49), (11.25, 43.77), (12.50, 41.90), (14.27, 40.85),
        (16.87, 41.12), (14.77, 40.68),
    ]
    hub_nodes = [int(main_idx[np.argmin(np.hypot(pts[main_idx, 0] - hx, pts[main_idx, 1] - hy))]) for hx, hy in hub_order]
    pairs = [(0, 1), (1, 2), (2, 3), (1, 4), (2, 4), (4, 5), (5, 6), (6, 7), (7, 9), (6, 8), (8, 9)]
    for u_i, v_i in pairs:
        a, b = hub_nodes[u_i], hub_nodes[v_i]
        key = (a, b) if a < b else (b, a)
        backbone_edges.append(key)
        if key in seen:
            continue
        seen.add(key)
        d = float(np.hypot(pts[a, 0] - pts[b, 0], pts[a, 1] - pts[b, 1]))
        edges.append((a, b, 99.0 / (d + 1.0)))

    # 墨西拿海峡渡轮连接线（连接本土南部与西西里东北部）
    idx_main = np.where((rids_arr == 0) & (pts[:, 1] < 38.8) & (pts[:, 0] > 15.1))[0]
    idx_sic = np.where((rids_arr == 1) & (pts[:, 0] > 14.9) & (pts[:, 1] > 37.6))[0]
    if len(idx_main) > 0 and len(idx_sic) > 0:
        a = int(idx_main[np.argmin(pts[idx_main, 1])])
        b = int(idx_sic[np.argmax(pts[idx_sic, 0])])
        edges.append((a, b, 1.5))

    # 区分前1%强连边（约前 14% 展示权重边 + 纵向骨干走廊）与前5%常规连边
    backbone_set = set(backbone_edges)
    reg_weights = np.array([e[2] for e in edges if ((e[0], e[1]) if e[0] < e[1] else (e[1], e[0])) not in backbone_set], dtype=float)
    q_top1 = float(np.quantile(reg_weights, 0.87))

    segs_top5 = []
    segs_top1 = []
    strong_nodes = set()
    deg = np.zeros(len(pts), dtype=float)
    for (a, b, w) in edges:
        key = (a, b) if a < b else (b, a)
        seg = [tuple(pts[a]), tuple(pts[b])]
        eff_w = min(w, float(np.quantile(reg_weights, 0.98)))
        deg[a] += eff_w
        deg[b] += eff_w
        if key in backbone_set or w >= q_top1:
            segs_top1.append(seg)
            strong_nodes.add(a)
            strong_nodes.add(b)
        else:
            segs_top5.append(seg)

    # 先画常规前5%连边（c1），再叠画前1%强连边（c2）
    if segs_top5:
        lc5 = LineCollection(segs_top5, colors=c1, linewidths=0.52, alpha=0.66, zorder=2.5)
        ax.add_collection(lc5)
    if segs_top1:
        lc1 = LineCollection(segs_top1, colors=c2, linewidths=0.78, alpha=0.88, zorder=3.5)
        ax.add_collection(lc1)

    # 绘制节点（纤细通透，区分常规节点与核心枢纽）
    deg_norm = deg / (np.max(deg) + 1e-9)
    sizes = 4.2 + 13.5 * deg_norm
    mask_hi = np.array([i in strong_nodes and masses[i] >= np.quantile(masses, 0.72) for i in range(len(pts))])

    ax.scatter(
        pts[~mask_hi, 0],
        pts[~mask_hi, 1],
        s=sizes[~mask_hi],
        c=c1,
        edgecolors="#FFFFFF",
        linewidths=0.22,
        alpha=0.92,
        zorder=4.0,
    )
    ax.scatter(
        pts[mask_hi, 0],
        pts[mask_hi, 1],
        s=sizes[mask_hi] * 1.12,
        c=c_node_hi,
        edgecolors="#FFFFFF",
        linewidths=0.25,
        alpha=0.95,
        zorder=4.5,
    )

    ax.set_xlim(6.55, 18.65)
    ax.set_ylim(36.35, 47.45)
    ax.set_aspect(1.0 / np.cos(np.deg2rad(42.0)), adjustable="box")
    ax.axis("off")

    # 3) 底部双等级分支图标图例（严格复刻参考图微网络图例）
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.axis("off")

    # 左侧：前5%连边（节点+细支线）
    ax_leg.plot([0.04, 0.13], [0.49, 0.49], color=c1, linewidth=1.0, zorder=2)
    ax_leg.plot([0.13, 0.21], [0.49, 0.72], color=c1, linewidth=0.9, zorder=2)
    ax_leg.plot([0.13, 0.21], [0.49, 0.26], color=c1, linewidth=0.9, zorder=2)
    ax_leg.scatter([0.04, 0.13, 0.21, 0.21], [0.49, 0.49, 0.72, 0.26], s=[10, 11, 9, 9], c=c1, zorder=3)
    ax_leg.text(0.245, 0.49, "前5%连边", fontsize=11.0, va="center", ha="left", color=c_ink)

    # 右侧：前1%强连边（红色分叉强边）
    ax_leg.plot([0.52, 0.61], [0.49, 0.49], color=c2, linewidth=1.2, zorder=2)
    ax_leg.plot([0.61, 0.69], [0.49, 0.72], color=c2, linewidth=1.15, zorder=2)
    ax_leg.plot([0.61, 0.69], [0.49, 0.26], color=c2, linewidth=1.15, zorder=2)
    ax_leg.text(0.725, 0.49, "前1%强连边", fontsize=11.0, va="center", ha="left", color=c_ink)


def build_figure(out_path: str | Path) -> Path:
    _configure_fonts()
    theme = _resolve_theme()

    # 比例 14.2 x 5.0 (aspect 2.84，严格对齐参考图 757x267 = 2.835)
    fig = plt.figure(figsize=(14.2, 5.0), dpi=200, facecolor="white")

    # 三栏精确几何定位（近似 1 : 1.15 : 0.85，同时兼顾右栏真实经纬度纵横比）
    ax_left = fig.add_axes([0.008, 0.115, 0.332, 0.825])
    ax_left_leg = fig.add_axes([0.008, 0.015, 0.332, 0.080])

    ax_mid = fig.add_axes([0.356, 0.115, 0.376, 0.858])
    ax_mid_leg = fig.add_axes([0.356, 0.015, 0.376, 0.080])

    ax_right = fig.add_axes([0.742, 0.105, 0.250, 0.875])
    ax_right_leg = fig.add_axes([0.728, 0.015, 0.266, 0.080])

    _draw_compartment_panel(ax_left, ax_left_leg, theme)
    _draw_terrain_panel(ax_mid, ax_mid_leg, theme)
    _draw_network_map_panel(ax_right, ax_right_leg, theme)

    out_p = Path(out_path).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)
    ext = out_p.suffix.lower()
    save_kw: dict[str, object] = {"facecolor": "white", "edgecolor": "none"}
    if ext == ".png":
        save_kw["dpi"] = 220
    elif ext == ".svg":
        save_kw["dpi"] = 140
    fig.savefig(str(out_p), **save_kw)
    plt.close(fig)
    return out_p


def main() -> int:
    out_arg = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("NMA_FIG_OUT_PNG", "")
    if not out_arg:
        out_arg = str(_HERE.with_suffix(".png"))
    build_figure(out_arg)
    return 0


if __name__ == "__main__":
    main()
