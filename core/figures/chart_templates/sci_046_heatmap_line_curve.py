# -*- coding: utf-8 -*-
"""强化学习目标函数收敛曲线与拓扑结构演化图（1:1 复刻 Nat Mach Intell 图 h）"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Polygon
import numpy as np

# 兼容导入 NewMathAgent 统一调色板工具
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    def get_palette(name: str = "auto", **_kwargs):
        return ("#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4")

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend_hex(hex_color: str, target_hex: str, t: float) -> str:
    """Linearly blend two hex colors: t=0 -> hex_color, t=1 -> target_hex."""
    c1 = np.array(mcolors.to_rgb(hex_color))
    c2 = np.array(mcolors.to_rgb(target_hex))
    out = np.clip((1.0 - t) * c1 + t * c2, 0.0, 1.0)
    return mcolors.to_hex(out)


def _resolve_colors() -> dict[str, str]:
    """默认忠实原图配色；检测到 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS 时实时换色。"""
    use_dynamic = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_dynamic:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        return {
            "curve": pal[0],
            "band": _blend_hex(pal[4] if len(pal) > 4 else pal[0], "#FFFFFF", 0.40),
            "ref": "#9E9E9E",
            "node_a": pal[2],
            "node_b": pal[3],
            "node_c": pal[0],
            "node_d": pal[1],
            "poly_face": pal[0],
            "pill_gold": pal[2],
            "pill_green": pal[3],
            "pill_purple": pal[0],
            "pill_red": pal[1],
        }
    # 原图精确采样配色
    return {
        "curve": "#7E0CA6",
        "band": "#F4C6C0",
        "ref": "#A2A2A2",
        "node_a": "#EDD434",     # 金黄球（柔和亮丽）
        "node_b": "#74DF6C",     # 翠绿球
        "node_c": "#9858E0",     # 紫罗兰球
        "node_d": "#DF2324",     # 亮红球
        "poly_face": "#8A66DC",  # 半透明紫罗兰多面体
        "pill_gold": "#F7E442",
        "pill_green": "#78E46E",
        "pill_purple": "#9E4FE3",
        "pill_red": "#E21F23",
    }


def _make_sphere_rgba(hex_color: str, size: int = 128) -> np.ndarray:
    """生成柔和漫反射 + 细腻高光的 VESTA 风格 3D 球体贴图。"""
    rgb = np.array(mcolors.to_rgb(hex_color), dtype=np.float32)
    yy, xx = np.mgrid[-1.0:1.0:complex(size), -1.0:1.0:complex(size)]
    r2 = xx * xx + yy * yy
    radius = 0.96
    mask = r2 <= radius ** 2
    z = np.sqrt(np.clip(radius ** 2 - r2, 0.0, 1.0)) / radius
    nx = xx / radius
    ny = -yy / radius

    # 主光源（左上前）
    l1 = np.array([-0.36, 0.44, 0.82], dtype=np.float32)
    l1 /= np.linalg.norm(l1)
    diff = np.clip(nx * l1[0] + ny * l1[1] + z * l1[2], 0.0, 1.0)

    # 柔和镜面高光
    v = np.array([0.0, 0.0, 1.0], dtype=np.float32)
    h = l1 + v
    h /= np.linalg.norm(h)
    spec = np.power(np.clip(nx * h[0] + ny * h[1] + z * h[2], 0.0, 1.0), 18.0)

    # 更通透柔亮的明暗过渡（贴近原图）
    rim = np.power(np.clip(1.0 - z, 0.0, 1.0), 2.5)
    shade = 0.56 + 0.48 * diff - 0.09 * rim

    col = np.clip(rgb[None, None, :] * shade[:, :, None] + spec[:, :, None] * 0.34, 0.0, 1.0)
    dist = np.sqrt(r2)
    alpha = np.clip((0.965 - dist) / 0.032, 0.0, 1.0)
    alpha = np.where(mask | (dist <= 0.965), alpha, 0.0)

    rgba = np.zeros((size, size, 4), dtype=np.float32)
    rgba[:, :, :3] = col
    rgba[:, :, 3] = alpha
    return rgba


def _draw_bond(ax, p1, p2, c1: str, c2: str, lw: float = 2.6, z: float = 1.0) -> None:
    """绘制双色立体键连杆（柔和边缘阴影 + 细微高光）。"""
    x1, y1 = p1[:2]
    x2, y2 = p2[:2]
    xm, ym = 0.5 * (x1 + x2), 0.5 * (y1 + y2)

    ax.plot([x1, xm], [y1, ym], color=_blend_hex(c1, "#444444", 0.14),
            lw=lw + 0.55, solid_capstyle="butt", zorder=z)
    ax.plot([xm, x2], [ym, y2], color=_blend_hex(c2, "#444444", 0.14),
            lw=lw + 0.55, solid_capstyle="butt", zorder=z)
    ax.plot([x1, xm], [y1, ym], color=c1, lw=lw, solid_capstyle="butt", zorder=z + 0.05)
    ax.plot([xm, x2], [ym, y2], color=c2, lw=lw, solid_capstyle="butt", zorder=z + 0.05)
    ax.plot([x1, xm], [y1, ym], color=_blend_hex(c1, "#FFFFFF", 0.38),
            lw=max(0.6, lw * 0.28), solid_capstyle="butt", alpha=0.58, zorder=z + 0.1)
    ax.plot([xm, x2], [ym, y2], color=_blend_hex(c2, "#FFFFFF", 0.38),
            lw=max(0.6, lw * 0.28), solid_capstyle="butt", alpha=0.58, zorder=z + 0.1)


def _draw_sphere(ax, x: float, y: float, r: float, stamp: np.ndarray, z: float) -> None:
    ax.imshow(
        stamp,
        extent=[x - r, x + r, y - r, y + r],
        origin="upper",
        interpolation="bilinear",
        zorder=z,
    )


def _draw_pill_legend(ax, items: list[tuple[str, str, str]], x_left: float = 0.08,
                      y_top: float = 0.72, gap: float = 0.38, w: float = 0.76, h: float = 0.30) -> None:
    """绘制右侧圆角药丸图例标签（无厚重边框，匹配原图轻量风格）。"""
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    for idx, (label, bg, fg) in enumerate(items):
        yc = y_top - idx * gap
        edge = _blend_hex(bg, "#000000", 0.08)
        box = FancyBboxPatch(
            (x_left, yc - h / 2), w, h,
            boxstyle="round,pad=0.01,rounding_size=0.085",
            facecolor=bg, edgecolor=edge, linewidth=0.6,
        )
        ax.add_patch(box)
        ax.text(
            x_left + w / 2, yc, label,
            ha="center", va="center", fontsize=11.0, fontweight="normal",
            color=fg,
        )


def _draw_top_topology(ax, colors: dict[str, str]) -> None:
    """顶部结构图：正交对称晶格/网络拓扑构型 A（金黄+翠绿）。"""
    ax.set_xlim(-0.68, 0.68)
    ax.set_ylim(-0.68, 0.68)
    ax.set_aspect("equal")
    ax.axis("off")

    c_a = colors["node_a"]
    c_b = colors["node_b"]
    st_a = _make_sphere_rgba(c_a)
    st_b = _make_sphere_rgba(c_b)

    # 细灰正交晶胞边框
    rect = patches.Rectangle(
        (-0.42, -0.55), 0.84, 1.10,
        fill=False, edgecolor="#888888", linewidth=0.7, zorder=0.2
    )
    ax.add_patch(rect)

    pts = [
        ( 0.00,  0.54,  0.34, "a"),  # 0 顶顶点
        ( 0.00, -0.54,  0.34, "a"),  # 1 底顶点
        (-0.34,  0.33,  0.05, "a"),  # 2 左上
        ( 0.34,  0.33,  0.05, "a"),  # 3 右上
        (-0.34, -0.33,  0.05, "a"),  # 4 左下
        ( 0.34, -0.33,  0.05, "a"),  # 5 右下
        ( 0.00,  0.14,  0.42, "a"),  # 6 中上
        ( 0.00, -0.14,  0.42, "a"),  # 7 中下
        (-0.41,  0.00,  0.22, "b"),  # 8 左翠绿
        ( 0.41,  0.00,  0.22, "b"),  # 9 右翠绿
        (-0.17,  0.00, -0.22, "a"),  # 10 内左后
        ( 0.17,  0.00, -0.22, "a"),  # 11 内右后
    ]

    edges = [
        (0, 2), (0, 3), (0, 6),
        (1, 4), (1, 5), (1, 7),
        (2, 8), (4, 8), (3, 9), (5, 9),
        (6, 2), (6, 3), (6, 8), (6, 9),
        (7, 4), (7, 5), (7, 8), (7, 9),
        (6, 7),
        (2, 10), (4, 10), (3, 11), (5, 11),
        (10, 6), (10, 7), (11, 6), (11, 7),
        (8, 10), (9, 11),
    ]

    edge_items = []
    for i, j in edges:
        zm = 0.5 * (pts[i][2] + pts[j][2])
        ci = c_a if pts[i][3] == "a" else c_b
        cj = c_a if pts[j][3] == "a" else c_b
        edge_items.append((zm, i, j, ci, cj))
    edge_items.sort(key=lambda t: t[0])

    for idx, (zm, i, j, ci, cj) in enumerate(edge_items):
        _draw_bond(ax, pts[i], pts[j], ci, cj, lw=2.3, z=1.0 + zm * 0.5 + idx * 0.001)

    for idx, (x, y, zd, kind) in enumerate(sorted(pts, key=lambda t: t[2])):
        r = 0.098 if kind == "a" else 0.096
        if zd < 0:
            r *= 0.88
        st = st_a if kind == "a" else st_b
        _draw_sphere(ax, x, y, r, st, z=2.0 + zd * 0.8 + idx * 0.01)


def _draw_bottom_topology(ax, colors: dict[str, str]) -> None:
    """底部结构图：斜晶格多面体/簇网络拓扑构型 B（紫+金黄+亮红）。"""
    ax.set_xlim(-0.88, 0.86)
    ax.set_ylim(-0.58, 0.58)
    ax.set_aspect("equal")
    ax.axis("off")

    c_p = colors["node_c"]
    c_g = colors["node_a"]
    c_r = colors["node_d"]
    c_poly = colors["poly_face"]

    st_p = _make_sphere_rgba(c_p)
    st_g = _make_sphere_rgba(c_g)
    st_r = _make_sphere_rgba(c_r)

    cell = [(-0.74, -0.44), (0.48, -0.44), (0.74, 0.44), (-0.48, 0.44)]
    ax.add_patch(Polygon(cell, closed=True, fill=False, edgecolor="#888888",
                         linewidth=0.7, zorder=0.2))

    pts = [
        (-0.72, -0.42,  0.14, "p"),  # 0 左下角
        ( 0.48, -0.42,  0.10, "p"),  # 1 右下角
        (-0.46, -0.17, -0.10, "p"),  # 2 左中后
        (-0.12,  0.34,  0.10, "p"),  # 3 上中偏左
        ( 0.30,  0.33, -0.08, "p"),  # 4 上中偏右
        (-0.11, -0.05,  0.28, "p"),  # 5 中心紫 1
        ( 0.09, -0.16,  0.34, "p"),  # 6 中心紫 2
        ( 0.28, -0.02,  0.12, "p"),  # 7 右中紫
        (-0.08,  0.14,  0.20, "p"),  # 8 上中紫
        (-0.26,  0.16,  0.00, "p"),  # 9 左上内紫
        (-0.36, -0.10,  0.40, "r"),  # 10 左红
        (-0.20,  0.12,  0.44, "r"),  # 11 上左红
        ( 0.14,  0.18,  0.38, "r"),  # 12 上右红
        ( 0.23, -0.05,  0.48, "r"),  # 13 中右红
        ( 0.01, -0.38,  0.46, "r"),  # 14 底红
        (-0.56,  0.17,  0.35, "g"),  # 15 左金黄
        ( 0.54,  0.12,  0.42, "g"),  # 16 右金黄
    ]

    cmap_kind = {"p": c_p, "r": c_r, "g": c_g}
    smap_kind = {"p": st_p, "r": st_r, "g": st_g}

    poly_faces = [
        [pts[10], pts[11], pts[14]],
        [pts[11], pts[12], pts[5]],
        [pts[12], pts[13], pts[6]],
        [pts[10], pts[5], pts[14]],
        [pts[5], pts[13], pts[14]],
        [pts[11], pts[12], pts[13], pts[5]],
    ]
    for face in poly_faces:
        xy = [(p[0], p[1]) for p in face]
        ax.add_patch(Polygon(
            xy, closed=True, facecolor=c_poly, alpha=0.33,
            edgecolor=_blend_hex(c_poly, "#4A2B8A", 0.28),
            linewidth=0.55, zorder=1.2
        ))

    edges = [
        (0, 10), (0, 2), (2, 10), (2, 15),
        (1, 14), (1, 13), (1, 7),
        (15, 10), (15, 11),
        (16, 12), (16, 13), (16, 7),
        (10, 11), (10, 5), (10, 14),
        (11, 5), (11, 3), (11, 12),
        (12, 3), (12, 4), (12, 13),
        (13, 5), (13, 6), (13, 14), (13, 7),
        (14, 5), (14, 6),
        (5, 6), (5, 8), (6, 7), (7, 4), (8, 9), (9, 3),
    ]

    edge_items = []
    for i, j in edges:
        zm = 0.5 * (pts[i][2] + pts[j][2])
        edge_items.append((zm, i, j, cmap_kind[pts[i][3]], cmap_kind[pts[j][3]]))
    edge_items.sort(key=lambda t: t[0])

    for idx, (zm, i, j, ci, cj) in enumerate(edge_items):
        _draw_bond(ax, pts[i], pts[j], ci, cj, lw=2.5, z=1.5 + zm * 0.4 + idx * 0.001)

    for idx, (x, y, zd, kind) in enumerate(sorted(pts, key=lambda t: t[2])):
        base_r = {"p": 0.104, "r": 0.088, "g": 0.098}[kind]
        if zd < 0:
            base_r *= 0.88
        _draw_sphere(ax, x, y, base_r, smap_kind[kind], z=2.5 + zd * 0.8 + idx * 0.01)


def _generate_rl_curve(seed: int = 202503) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """合成贴近原图走势与波动密度的强化学习收敛曲线与置信带。"""
    rng = np.random.default_rng(seed)
    x = np.arange(0, 101, dtype=float)

    base = 975.0 + 2070.0 * np.exp(-x / 9.2) + 195.0 * np.exp(-x / 32.0)

    bumps = (
        220.0 * np.exp(-((x - 1.0) / 1.3) ** 2)
        + 450.0 * np.exp(-((x - 6.0) / 0.82) ** 2)
        - 250.0 * np.exp(-((x - 8.1) / 1.25) ** 2)
        + 220.0 * np.exp(-((x - 11.0) / 1.45) ** 2)
        + 175.0 * np.exp(-((x - 16.0) / 1.15) ** 2)
        + 150.0 * np.exp(-((x - 30.0) / 0.82) ** 2)
        + 115.0 * np.exp(-((x - 32.6) / 0.85) ** 2)
        + 108.0 * np.exp(-((x - 39.2) / 0.88) ** 2)
        + 118.0 * np.exp(-((x - 45.2) / 1.15) ** 2)
        + 128.0 * np.exp(-((x - 86.8) / 2.1) ** 2)
        + 72.0 * np.exp(-((x - 98.8) / 1.9) ** 2)
    )

    noise_amp = 42.0 + 112.0 * np.exp(-x / 17.0)
    raw = rng.normal(0.0, 1.0, size=len(x))
    jitter = noise_amp * (0.65 * raw + 0.35 * np.roll(raw, 1))
    jitter[0] = 0.0

    y = np.clip(base + bumps + jitter, 910.0, 3250.0)
    y[0] = 3110.0
    y[1] = 3190.0

    sigma_base = 122.0 + 275.0 * np.exp(-x / 13.5)
    sigma_spikes = (
        280.0 * np.exp(-((x - 11.0) / 1.25) ** 2)
        + 215.0 * np.exp(-((x - 16.0) / 1.5) ** 2)
        + 170.0 * np.exp(-((x - 24.5) / 1.45) ** 2)
        + 195.0 * np.exp(-((x - 39.0) / 1.35) ** 2)
        + 115.0 * np.exp(-((x - 85.8) / 1.25) ** 2)
    )
    up_noise = np.abs(rng.normal(0.0, 1.0, size=len(x))) * (36.0 + 56.0 * np.exp(-x / 20.0))
    lo_noise = np.abs(rng.normal(0.0, 1.0, size=len(x))) * (32.0 + 50.0 * np.exp(-x / 20.0))

    y_upper = np.clip(y + sigma_base * 0.72 + sigma_spikes + up_noise, y + 58, 3580.0)
    y_lower = np.clip(y - sigma_base * 0.68 - 0.55 * sigma_spikes - lo_noise, 780.0, y - 52)
    return x, y, np.vstack([y_lower, y_upper])


def build_figure(out_path: str) -> None:
    colors = _resolve_colors()

    # 匹配原图 1146×661 (ar=1.734)
    fig = plt.figure(figsize=(10.4, 6.0), dpi=240, facecolor="#FFFFFF")

    # 左上角子图字母标号（与顶部标题齐平）
    fig.text(0.052, 0.876, "h", fontsize=22, fontweight="bold", color="#000000",
             va="center", ha="left")

    # 左侧主收敛曲线面板
    ax = fig.add_axes([0.160, 0.165, 0.500, 0.620])
    ax.set_facecolor("#FFFFFF")

    x, y, band = _generate_rl_curve()
    y_lower, y_upper = band[0], band[1]

    # 水平目标参考虚线
    ax.axhline(1250, color=colors["ref"], linestyle=(0, (5.5, 4.0)),
               linewidth=1.4, zorder=1.0)

    # 置信阴影带
    ax.fill_between(x, y_lower, y_upper, color=colors["band"],
                    alpha=0.92, linewidth=0.0, zorder=2.0)

    # 主收敛曲线
    ax.plot(x, y, color=colors["curve"], linewidth=2.45,
            solid_joinstyle="round", solid_capstyle="round", zorder=3.0)

    # 目标文字标注
    ax.text(72.0, 1520, "目标 < 1,250", fontsize=13.5, color="#1A1A1A",
            ha="center", va="center", zorder=4.0)

    # 主坐标轴范围与刻度
    ax.set_xlim(0, 100)
    ax.set_ylim(720, 3680)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_xticklabels(["0", "20", "40", "60", "80", "100"], fontsize=12.5, color="#111111")
    ax.set_yticks([1000, 1500, 2000, 2500, 3000, 3500])
    ax.set_yticklabels(["1,000", "1,500", "2,000", "2,500", "3,000", "3,500"],
                       fontsize=12.5, color="#111111")

    ax.set_xlabel("强化学习迭代轮次", fontsize=14.5, color="#111111", labelpad=9)
    ax.set_ylabel("目标集中度分数 (HHI)", fontsize=14.5, color="#111111", labelpad=11)

    ax.tick_params(axis="both", which="major", direction="out",
                   length=6.5, width=1.05, colors="#111111", pad=6)
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(1.1)
        spine.set_color("#1A1A1A")

    # 顶部第二 x 轴：仿真评估预算开销（100 轮对应约 1,600）
    ax_top = ax.twiny()
    ax_top.set_xlim(0, 1600)
    ax_top.set_xticks([0, 500, 1000, 1500])
    ax_top.set_xticklabels(["0", "500", "1,000", "1,500"], fontsize=12.5, color="#111111")
    ax_top.set_xlabel("仿真评估预算开销", fontsize=14.5, color="#111111", labelpad=10)
    ax_top.tick_params(axis="x", which="major", direction="out",
                       length=6.5, width=1.05, colors="#111111", pad=6)
    for side in ("top", "bottom", "left", "right"):
        ax_top.spines[side].set_visible(side == "top")
    ax_top.spines["top"].set_linewidth(1.1)
    ax_top.spines["top"].set_color("#1A1A1A")

    # ---------------- 右侧上方拓扑结构构型 A ----------------
    fig.text(
        0.822, 0.840,
        "拓扑构型 A (Cmmm)\n$J_{\\mathrm{gap}}$ = 0.04 单位/节点\n710.7",
        ha="center", va="center", fontsize=12.3, color="#111111",
        linespacing=1.42,
    )
    ax_s1 = fig.add_axes([0.694, 0.495, 0.205, 0.270])
    _draw_top_topology(ax_s1, colors)

    ax_l1 = fig.add_axes([0.892, 0.560, 0.062, 0.140])
    _draw_pill_legend(
        ax_l1,
        [
            ("A类", colors["pill_gold"], "#1A1A1A"),
            ("B类", colors["pill_green"], "#1A1A1A"),
        ],
        x_left=0.06, y_top=0.69, gap=0.40, w=0.80, h=0.31,
    )

    # ---------------- 右侧下方拓扑结构构型 B ----------------
    fig.text(
        0.822, 0.392,
        "拓扑构型 B (Cm)\n$J_{\\mathrm{gap}}$ = 0.05 单位/节点\n751.3",
        ha="center", va="center", fontsize=12.3, color="#111111",
        linespacing=1.42,
    )
    ax_s2 = fig.add_axes([0.684, 0.088, 0.220, 0.240])
    _draw_bottom_topology(ax_s2, colors)

    ax_l2 = fig.add_axes([0.892, 0.102, 0.062, 0.215])
    _draw_pill_legend(
        ax_l2,
        [
            ("A类", colors["pill_purple"], "#FFFFFF"),
            ("B类", colors["pill_gold"], "#1A1A1A"),
            ("C类", colors["pill_red"], "#FFFFFF"),
        ],
        x_left=0.06, y_top=0.79, gap=0.30, w=0.80, h=0.22,
    )

    out_dir = Path(out_path).parent
    if str(out_dir):
        out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00046.png"
    )
    build_figure(out_path)


if __name__ == "__main__":
    main()
