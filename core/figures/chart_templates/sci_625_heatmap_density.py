# -*- coding: utf-8 -*-
"""
d00625: 典型结构材料强韧性阿什比分类分布图（1:1 复刻，全中文化）
参考源图: 01033_nature_Fig1.png (Nature)
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.ticker import FixedLocator, FixedFormatter, NullFormatter
import numpy as np
from scipy.interpolate import splprep, splev

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def _rgb_to_hex(rgb):
    c = np.clip(np.round(np.asarray(rgb) * 255.0), 0, 255).astype(int)
    return "#{:02X}{:02X}{:02X}".format(c[0], c[1], c[2])


def _mix(hex_a, hex_b, t):
    """线性插值混合两种颜色，t=0 返回 hex_a，t=1 返回 hex_b。"""
    ra, rb = _hex_to_rgb(hex_a), _hex_to_rgb(hex_b)
    return _rgb_to_hex(ra * (1.0 - t) + rb * t)


def _darken(hex_c, factor=0.45):
    return _mix(hex_c, "#182028", factor)


def _lighten(hex_c, factor=0.42):
    return _mix(hex_c, "#FFFFFF", factor)


def _smooth_closed_curve(ctrl_pts_k_y, n_samples=260, smooth=0.0):
    """在 (log10(K_IC), σ_y) 空间中生成平滑闭合样条曲线并映射回 (K_IC, σ_y)。"""
    pts = np.asarray(ctrl_pts_k_y, dtype=float)
    lx = np.log10(pts[:, 0])
    y = pts[:, 1]
    tck, _ = splprep([lx, y], s=smooth, per=1, k=3)
    u_new = np.linspace(0.0, 1.0, n_samples, endpoint=False)
    lx_s, y_s = splev(u_new, tck)
    return np.column_stack([10.0 ** lx_s, y_s])


def _visual_ellipse(k_center, y_center, rx_vis, ry_vis, angle_deg,
                    sx=368.0, sy=104.375, n_pts=180):
    """
    在等视觉比例像素坐标系中构造旋转椭圆再反算回 (K_IC, σ_y)，
    保证对数横轴下椭圆倾角与长短轴视觉外观 1:1 精确。
    rx_vis, ry_vis 为以像素比例归一化的半轴长度（近似与数据 log10(K) × sx 等价）。
    """
    theta = np.linspace(0.0, 2.0 * np.pi, n_pts, endpoint=False)
    ang = np.deg2rad(angle_deg)
    u = rx_vis * np.cos(theta)
    v = ry_vis * np.sin(theta)
    dx_px = u * np.cos(ang) - v * np.sin(ang)
    dy_px = u * np.sin(ang) + v * np.cos(ang)
    lx = np.log10(k_center) + dx_px / sx
    y = y_center + dy_px / sy
    return np.column_stack([10.0 ** lx, y])


def _make_sphere_rgba(base_hex, size=180):
    """生成带高光与柔和边缘阴影的 3D 球体 RGBA 纹理。"""
    base = _hex_to_rgb(base_hex)
    highlight_tint = _hex_to_rgb(_lighten(base_hex, 0.90))
    dark_tint = _hex_to_rgb(_darken(base_hex, 0.36))

    yy, xx = np.mgrid[-1.0:1.0:complex(0, size), -1.0:1.0:complex(0, size)]
    rr = np.sqrt(xx ** 2 + yy ** 2)
    mask = rr <= 1.0

    img = np.zeros((size, size, 4), dtype=float)
    nz = np.zeros_like(rr)
    nz[mask] = np.sqrt(np.clip(1.0 - rr[mask] ** 2, 0.0, 1.0))

    # 主光源来自左上方
    lx, ly, lz = -0.38, -0.40, 0.834
    ndotl = np.clip(xx * lx + yy * ly + nz * lz, 0.0, 1.0)
    # 柔和镜面高光与亮白光斑（还原 Nature 经典质感球体）
    hx, hy, hz = -0.22, -0.25, 0.943
    spec = np.clip(xx * hx + yy * hy + nz * hz, 0.0, 1.0) ** 14
    dx_s = xx - (-0.30)
    dy_s = yy - (-0.28)
    spot = np.exp(-(dx_s ** 2 + dy_s ** 2) / 0.055) * 0.88

    for c in range(3):
        col = dark_tint[c] * (1.0 - ndotl) * 0.88 + base[c] * (0.18 + 0.98 * ndotl)
        col = col + (highlight_tint[c] - col) * np.clip(spec * 0.72 + spot * 0.74, 0.0, 0.96)
        img[..., c] = np.clip(col, 0.0, 1.0)

    # 抗锯齿圆形边缘
    alpha = np.clip((1.0 - rr) / 0.032, 0.0, 1.0)
    img[..., 3] = alpha
    return img


def _resolve_colors():
    """默认严格 1:1 复刻原图柔和配色；当启用换色环境变量时全面切换主题色。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    use_theme = bool(pal_env or cust_env or cmap_env)
    if not use_theme:
        return {
            # 三大背景包络
            "ceramics_fill": "#CCB3EA",
            "ceramics_edge": "#9347D1",
            "ceramics_leader": "#C9B0E5",
            "bmg_fill": "#F5D0CE",
            "bmg_edge": "#CE8382",
            "cryst_fill": "#A8CFA2",
            "cryst_edge": "#274754",
            # 子区域椭圆
            "pcd_fill": "#A9BDB9",
            "pcd_edge": "#4B626C",
            "cbn_fill": "#93B5D3",
            "cbn_edge": "#1F3E5B",
            "sic_fill": "#C9AAEC",
            "sic_edge": "#7D5CA6",
            "al2o3_fill": "#B5C6F0",
            "al2o3_edge": "#5E79AE",
            "zro2_fill": "#92B4CD",
            "zro2_edge": "#1D3E5A",
            "co_bmg_fill": "#DC968B",
            "co_bmg_edge": "#8A6567",
            "fe_bmg_fill": "#EC9F6A",
            "fe_bmg_edge": "#7D6F6C",
            "pd_bmg_fill": "#C3D2DB",
            "pd_bmg_edge": "#6D8291",
            "steel_fill": "#B1B9D6",
            "steel_edge": "#2C4366",
            "super_fill": "#8EA3C9",
            "super_edge": "#243B62",
            "ti_fill": "#97B8D6",
            "ti_edge": "#1C3C5E",
            "al_fill": "#B2D0EA",
            "al_edge": "#1C3E60",
            "hea_fill": "#9BC4A0",
            "hea_edge": "#204452",
            # 焦点标记与箭头
            "hero_sphere": "#D22624",
            "hero_arrow": "#C62822",
            "axis_ink": "#111111",
            "text_ink": "#111111",
            "is_theme": False,
        }

    # 换色模式：优先使用离散主题色板（如 npg），保证主题差异显著 (>=0.25)
    if pal_env or cust_env:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            pal = (pal * ((8 // len(pal)) + 1))[:8]
    else:
        cm = plt.get_cmap(cmap_env)
        pal = [_rgb_to_hex(cm(v)[:3]) for v in np.linspace(0.12, 0.90, 8)]

    c0, c1, c2, c3, c4, c5, c6, c7 = pal[:8]
    return {
        "ceramics_fill": _lighten(c1, 0.25),
        "ceramics_edge": _darken(c1, 0.30),
        "ceramics_leader": _darken(c1, 0.10),
        "bmg_fill": _lighten(c3, 0.32),
        "bmg_edge": _darken(c3, 0.28),
        "cryst_fill": _lighten(c2, 0.22),
        "cryst_edge": _darken(c2, 0.38),
        "pcd_fill": _lighten(c4, 0.18),
        "pcd_edge": _darken(c4, 0.42),
        "cbn_fill": _lighten(c5, 0.10),
        "cbn_edge": _darken(c5, 0.45),
        "sic_fill": _lighten(c6, 0.22),
        "sic_edge": _darken(c6, 0.32),
        "al2o3_fill": _lighten(c7, 0.24),
        "al2o3_edge": _darken(c7, 0.35),
        "zro2_fill": _lighten(c1, 0.05),
        "zro2_edge": _darken(c1, 0.48),
        "co_bmg_fill": _lighten(c0, 0.18),
        "co_bmg_edge": _darken(c0, 0.35),
        "fe_bmg_fill": _lighten(c3, 0.12),
        "fe_bmg_edge": _darken(c3, 0.38),
        "pd_bmg_fill": _lighten(c4, 0.30),
        "pd_bmg_edge": _darken(c4, 0.32),
        "steel_fill": _lighten(c5, 0.22),
        "steel_edge": _darken(c5, 0.45),
        "super_fill": _lighten(c1, 0.12),
        "super_edge": _darken(c1, 0.48),
        "ti_fill": _lighten(c2, 0.10),
        "ti_edge": _darken(c2, 0.48),
        "al_fill": _lighten(c4, 0.22),
        "al_edge": _darken(c4, 0.45),
        "hea_fill": _lighten(c6, 0.08),
        "hea_edge": _darken(c6, 0.48),
        "hero_sphere": c0,
        "hero_arrow": _darken(c0, 0.15),
        "axis_ink": "#111111",
        "text_ink": "#111111",
        "is_theme": True,
    }


def _add_poly(ax, xy, facecolor, edgecolor, alpha=0.7, lw=1.1, ls="-", zorder=2):
    patch = mpatches.Polygon(
        xy, closed=True,
        facecolor=facecolor, edgecolor="none",
        alpha=alpha, zorder=zorder,
    )
    ax.add_patch(patch)
    if edgecolor is not None and lw > 0:
        border = mpatches.Polygon(
            xy, closed=True,
            facecolor="none", edgecolor=edgecolor,
            linewidth=lw, linestyle=ls, alpha=0.95, zorder=zorder + 0.05,
        )
        ax.add_patch(border)


def build_figure(out_png: Path):
    col = _resolve_colors()

    # 原图尺寸 1051 x 951 (AR = 1.105)，留出中文轴标题呼吸感并匹配原图纵横比
    fig = plt.figure(figsize=(7.92, 6.88), facecolor="#FFFFFF")
    ax = fig.add_axes([0.118, 0.112, 0.836, 0.856], facecolor="#FFFFFF")

    # 坐标比例基准（严格对应原图 368 px/decade, 104.375 px/GPa）
    sx = 368.0
    sy = 104.375

    # ---------------- 1. 三大材料大类包络（底层到高层） ----------------
    # (a) 块体金属玻璃 (BMGs) —— 浅粉红虚线包络，位于陶瓷层之下
    bmg_ctrl = [
        (6.45, 6.02),
        (5.05, 5.45),
        (4.42, 4.30),
        (4.48, 3.05),
        (5.25, 1.85),
        (6.70, 0.88),
        (8.80, 0.44),
        (16.0, 0.39),
        (40.0, 0.40),
        (115.0, 0.44),
        (182.0, 0.92),
        (208.0, 1.55),
        (195.0, 1.92),
        (150.0, 2.28),
        (100.0, 2.82),
        (60.0, 3.45),
        (36.0, 4.08),
        (20.5, 4.78),
        (12.2, 5.40),
        (8.2, 5.88),
    ]
    bmg_xy = _smooth_closed_curve(bmg_ctrl, n_samples=280)
    _add_poly(ax, bmg_xy, col["bmg_fill"], col["bmg_edge"],
              alpha=0.58 if not col["is_theme"] else 0.48,
              lw=1.15, ls=(0, (4.2, 2.6)), zorder=1.0)

    # (b) 陶瓷材料 (Ceramics) —— 浅紫虚线包络，左半部覆盖 BMGs
    ceramics_ctrl = [
        (5.35, 7.12),
        (3.80, 7.00),
        (2.60, 6.68),
        (1.86, 6.02),
        (1.50, 4.95),
        (1.44, 3.55),
        (1.48, 2.15),
        (1.66, 1.20),
        (2.22, 0.69),
        (3.15, 0.82),
        (4.55, 1.48),
        (6.35, 2.28),
        (8.25, 2.98),
        (9.65, 3.65),
        (9.75, 4.55),
        (9.20, 5.48),
        (8.15, 6.26),
        (6.95, 6.82),
    ]
    ceramics_xy = _smooth_closed_curve(ceramics_ctrl, n_samples=280)
    _add_poly(ax, ceramics_xy, col["ceramics_fill"], col["ceramics_edge"],
              alpha=0.62 if not col["is_theme"] else 0.46,
              lw=1.25, ls=(0, (4.0, 2.5)), zorder=2.0)

    # (c) 晶态合金 (Crystalline alloys) —— 浅绿色虚线椭圆包络（完整包容高熵合金）
    cryst_xy = _visual_ellipse(48.5, 1.24, rx_vis=276.0, ry_vis=129.5,
                               angle_deg=-3.6, sx=sx, sy=sy, n_pts=240)
    _add_poly(ax, cryst_xy, col["cryst_fill"], col["cryst_edge"],
              alpha=0.76 if not col["is_theme"] else 0.56,
              lw=1.30, ls=(0, (4.2, 2.6)), zorder=2.2)

    # ---------------- 2. 陶瓷子区域 ----------------
    # PCD（聚晶金刚石）细长斜虚线椭圆
    pcd_xy = _visual_ellipse(5.05, 4.86, rx_vis=232.0, ry_vis=29.0,
                             angle_deg=-74.5, sx=sx, sy=sy)
    _add_poly(ax, pcd_xy, col["pcd_fill"], col["pcd_edge"],
              alpha=0.74, lw=1.25, ls=(0, (4.0, 2.5)), zorder=3.0)

    # SiC
    sic_xy = _visual_ellipse(3.84, 5.14, rx_vis=112.0, ry_vis=26.5,
                             angle_deg=-61.5, sx=sx, sy=sy)
    _add_poly(ax, sic_xy, col["sic_fill"], col["sic_edge"],
              alpha=0.72, lw=1.0, ls="-", zorder=3.2)

    # Al2O3
    al2o3_xy = _visual_ellipse(3.26, 3.10, rx_vis=104.0, ry_vis=27.0,
                               angle_deg=-76.0, sx=sx, sy=sy)
    _add_poly(ax, al2o3_xy, col["al2o3_fill"], col["al2o3_edge"],
              alpha=0.80, lw=1.15, ls="-", zorder=3.3)

    # c-BN
    cbn_xy = _visual_ellipse(5.32, 6.76, rx_vis=30.0, ry_vis=17.5,
                             angle_deg=86.0, sx=sx, sy=sy)
    _add_poly(ax, cbn_xy, col["cbn_fill"], col["cbn_edge"],
              alpha=0.88, lw=1.15, ls="-", zorder=3.6)

    # ZrO2
    zro2_xy = _visual_ellipse(8.55, 2.89, rx_vis=26.5, ry_vis=16.5,
                              angle_deg=24.0, sx=sx, sy=sy)
    _add_poly(ax, zro2_xy, col["zro2_fill"], col["zro2_edge"],
              alpha=0.90, lw=1.15, ls="-", zorder=3.7)

    # ---------------- 3. 金属玻璃子区域 ----------------
    # Fe-BMGs（宽横向暖橙椭圆）
    fe_xy = _visual_ellipse(22.2, 3.35, rx_vis=180.0, ry_vis=46.0,
                            angle_deg=-8.2, sx=sx, sy=sy)
    _add_poly(ax, fe_xy, col["fe_bmg_fill"], col["fe_bmg_edge"],
              alpha=0.76, lw=1.10, ls="-", zorder=3.4)

    # Co-BMGs（珊瑚粉饱满斜椭圆）
    co_xy = _visual_ellipse(7.15, 5.30, rx_vis=75.0, ry_vis=51.0,
                            angle_deg=-52.5, sx=sx, sy=sy)
    _add_poly(ax, co_xy, col["co_bmg_fill"], col["co_bmg_edge"],
              alpha=0.74, lw=1.15, ls="-", zorder=3.5)

    # Pd-BMGs（右侧半透明宽椭圆，叠于晶态合金之上）
    pd_xy = _visual_ellipse(112.0, 1.71, rx_vis=100.0, ry_vis=27.0,
                            angle_deg=-3.5, sx=sx, sy=sy)
    _add_poly(ax, pd_xy, col["pd_bmg_fill"], col["pd_bmg_edge"],
              alpha=0.60, lw=1.0, ls="-", zorder=4.2)

    # ---------------- 4. 晶态合金子区域 ----------------
    # 钢材 (Steel)
    steel_xy = _visual_ellipse(56.0, 1.48, rx_vis=192.0, ry_vis=82.0,
                               angle_deg=-21.5, sx=sx, sy=sy)
    _add_poly(ax, steel_xy, col["steel_fill"], col["steel_edge"],
              alpha=0.78, lw=1.15, ls="-", zorder=3.1)

    # 高温合金 (Superalloys)
    super_xy = _visual_ellipse(61.5, 1.59, rx_vis=77.0, ry_vis=30.0,
                               angle_deg=88.0, sx=sx, sy=sy)
    _add_poly(ax, super_xy, col["super_fill"], col["super_edge"],
              alpha=0.72, lw=1.15, ls="-", zorder=3.8)

    # 钛合金 (Ti alloys)
    ti_xy = _visual_ellipse(58.0, 0.83, rx_vis=53.0, ry_vis=20.0,
                            angle_deg=0.5, sx=sx, sy=sy)
    _add_poly(ax, ti_xy, col["ti_fill"], col["ti_edge"],
              alpha=0.86, lw=1.20, ls="-", zorder=4.0)

    # 铝合金 (Al alloys)
    al_xy = _visual_ellipse(28.5, 0.42, rx_vis=63.0, ry_vis=30.0,
                            angle_deg=0.0, sx=sx, sy=sy)
    _add_poly(ax, al_xy, col["al_fill"], col["al_edge"],
              alpha=0.88, lw=1.15, ls="-", zorder=4.1)

    # 高熵合金 (HEA)
    hea_xy = _visual_ellipse(228.0, 1.01, rx_vis=16.5, ry_vis=9.8,
                             angle_deg=89.0, sx=sx, sy=sy)
    _add_poly(ax, hea_xy, col["hea_fill"], col["hea_edge"],
              alpha=0.86, lw=1.20, ls="-", zorder=4.3)

    # ---------------- 5. 坐标轴设置 ----------------
    ax.set_xscale("log")
    ax.set_xlim(1.0, 300.0)
    ax.set_ylim(0.0, 8.0)

    ax.xaxis.set_major_locator(FixedLocator([1.0, 10.0, 100.0]))
    ax.xaxis.set_major_formatter(FixedFormatter(["1", "10", "100"]))
    minor_ticks = [2, 3, 4, 5, 6, 7, 8, 9,
                   20, 30, 40, 50, 60, 70, 80, 90,
                   200, 300]
    ax.xaxis.set_minor_locator(FixedLocator(minor_ticks))
    ax.xaxis.set_minor_formatter(NullFormatter())

    ax.yaxis.set_major_locator(FixedLocator([0, 2, 4, 6, 8]))
    ax.yaxis.set_major_formatter(FixedFormatter(["0", "2", "4", "6", "8"]))
    ax.yaxis.set_minor_locator(FixedLocator([1, 3, 5, 7]))
    ax.yaxis.set_minor_formatter(NullFormatter())

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(col["axis_ink"])
    ax.spines["bottom"].set_color(col["axis_ink"])
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["bottom"].set_linewidth(1.0)

    ax.tick_params(axis="x", which="major", direction="out", length=6.0, width=1.0,
                   color=col["axis_ink"], labelcolor=col["text_ink"], labelsize=12.5, pad=6)
    ax.tick_params(axis="x", which="minor", direction="out", length=3.5, width=0.85,
                   color=col["axis_ink"])
    ax.tick_params(axis="y", which="major", direction="out", length=6.0, width=1.0,
                   color=col["axis_ink"], labelcolor=col["text_ink"], labelsize=12.5, pad=6)
    ax.tick_params(axis="y", which="minor", direction="out", length=3.2, width=0.85,
                   color=col["axis_ink"])

    ax.set_xlabel(r"断裂韧性 $K_{\mathrm{IC}}$ ($\mathrm{MPa\,m^{1/2}}$)",
                  fontsize=13.5, color=col["text_ink"], labelpad=8)
    ax.set_ylabel(r"屈服强度 $\sigma_{\mathrm{y}}$ ($\mathrm{GPa}$)",
                  fontsize=13.5, color=col["text_ink"], labelpad=8)

    # ---------------- 6. 焦点球体“本研究”与指向箭头 ----------------
    # 坐标 (30.0, 6.40)
    hero_k, hero_y = 30.0, 6.40
    sphere_rgba = _make_sphere_rgba(col["hero_sphere"], size=180)
    # 在等视觉比例下设置球体半径 ≈ 24 px，饱满匹配原图比例
    rk_log = 24.0 / sx
    ry_val = 24.0 / sy
    ax.imshow(
        sphere_rgba,
        extent=[10.0 ** (np.log10(hero_k) - rk_log),
                10.0 ** (np.log10(hero_k) + rk_log),
                hero_y - ry_val,
                hero_y + ry_val],
        aspect="auto",
        interpolation="bilinear",
        zorder=8.0,
        clip_on=False,
    )
    ax.annotate(
        "",
        xy=(40.0, 6.56),
        xytext=(58.5, 6.85),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.52,head_width=0.26",
            color=col["hero_arrow"],
            lw=1.55,
            shrinkA=0, shrinkB=0,
        ),
        zorder=9.0,
    )
    ax.text(63.0, 6.88, "本研究", fontsize=12.8, color=col["text_ink"],
            ha="left", va="center", zorder=10.0)

    # ---------------- 7. 类别文字标签与引线（严控零重叠） ----------------
    # 陶瓷材料（顶部淡紫短引线）
    ax.text(3.35, 7.50, "陶瓷材料", fontsize=12.2, color=col["text_ink"],
            ha="center", va="center", zorder=10.0)
    ax.plot([3.65, 4.25], [7.28, 6.88], color=col["ceramics_leader"],
            lw=1.6, solid_capstyle="round", zorder=9.5)

    # 聚晶金刚石 (PCD) —— 左移完全避开虚线边缘
    ax.text(2.14, 6.24, "聚晶金刚石", fontsize=10.2, color=col["text_ink"],
            ha="center", va="center", zorder=10.0)
    ax.plot([2.90, 3.68], [6.33, 6.48], color=col["text_ink"],
            lw=1.2, solid_capstyle="round", zorder=9.5)

    # c-BN
    ax.text(5.32, 6.20, "c-BN", fontsize=11.2, color=col["text_ink"],
            ha="center", va="center", zorder=10.0)

    # SiC
    ax.text(2.30, 5.10, "SiC", fontsize=11.8, color=col["text_ink"],
            ha="center", va="center", zorder=10.0)
    ax.plot([2.72, 3.30], [5.20, 5.44], color=col["text_ink"],
            lw=1.25, solid_capstyle="round", zorder=9.5)

    # Al2O3
    ax.text(2.05, 2.75, r"$\mathrm{Al_2O_3}$", fontsize=11.8, color=col["text_ink"],
            ha="center", va="center", zorder=10.0)
    ax.plot([2.48, 2.86], [2.95, 3.12], color=col["text_ink"],
            lw=1.25, solid_capstyle="round", zorder=9.5)

    # ZrO2
    ax.text(8.55, 2.45, r"$\mathrm{ZrO_2}$", fontsize=11.5, color=col["text_ink"],
            ha="center", va="center", zorder=10.0)

    # 钴基金属玻璃
    ax.text(12.2, 5.95, "钴基金属玻璃", fontsize=11.5, color=col["text_ink"],
            ha="left", va="center", zorder=10.0)
    ax.plot([8.80, 11.7], [5.52, 5.88], color=col["text_ink"],
            lw=1.25, solid_capstyle="round", zorder=9.5)

    # 块体金属玻璃 —— 右上微调置于纯白留白区
    ax.text(39.0, 4.92, "块体金属玻璃", fontsize=11.8, color=col["text_ink"],
            ha="center", va="center", zorder=10.0)
    ax.plot([24.5, 34.5], [4.16, 4.66], color=col["text_ink"],
            lw=1.25, solid_capstyle="round", zorder=9.5)

    # 铁基金属玻璃
    ax.text(22.5, 3.33, "铁基金属玻璃", fontsize=11.5, color=col["text_ink"],
            ha="center", va="center", zorder=10.0)

    # 晶态合金 —— 左移与钯基金属玻璃拉开充裕留白
    ax.text(102.0, 3.55, "晶态合金", fontsize=12.0, color=col["text_ink"],
            ha="center", va="center", zorder=10.0)
    ax.plot([86.5, 100.0], [2.15, 3.28], color=col["text_ink"],
            lw=1.35, solid_capstyle="round", zorder=9.5)

    # 钯基金属玻璃 —— 上移微右脱离边界虚线
    ax.text(204.0, 2.66, "钯基金属玻璃", fontsize=11.2, color=col["text_ink"],
            ha="center", va="center", zorder=10.0)
    ax.plot([176.0, 200.0], [1.74, 2.42], color=col["text_ink"],
            lw=1.25, solid_capstyle="round", zorder=9.5)

    # 高熵合金
    ax.text(212.0, 1.38, "高熵合金", fontsize=10.5, color=col["text_ink"],
            ha="center", va="center", zorder=10.0)

    # 钢材
    ax.text(42.0, 1.72, "钢材", fontsize=11.8, color=col["text_ink"],
            ha="center", va="center", zorder=10.0)

    # 高温合金
    ax.text(26.5, 1.18, "高温合金", fontsize=11.2, color=col["text_ink"],
            ha="right", va="center", zorder=10.0)
    ax.plot([28.2, 56.5], [1.20, 1.35], color=col["text_ink"],
            lw=1.25, solid_capstyle="round", zorder=9.5)

    # 铝合金
    ax.text(28.5, 0.42, "铝合金", fontsize=11.0, color=col["text_ink"],
            ha="center", va="center", zorder=10.0)

    # 钛合金
    ax.text(64.5, 0.42, "钛合金", fontsize=11.2, color=col["text_ink"],
            ha="center", va="center", zorder=10.0)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    build_figure(out_png)


if __name__ == "__main__":
    main()
