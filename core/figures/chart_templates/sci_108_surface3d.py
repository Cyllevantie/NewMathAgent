# -*- coding: utf-8 -*-
"""d00108: 三维势能/曲率场双峰曲面、二维等值投影与对称性物理场复合图 (1:1 复刻版)"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.collections import LineCollection
from matplotlib.patches import Circle, FancyArrowPatch, Polygon
from mpl_toolkits.mplot3d.art3d import Line3DCollection, Poly3DCollection
import numpy as np

# 兼容导入 NewMathAgent 调色板系统
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_colormap, get_palette
except Exception:
    get_palette = None
    get_colormap = None

# 全局字体与公式排版设置（避免 RuntimeWarning）
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors_and_cmaps():
    """默认 100% 忠实原图取色；环境变量存在时切换至 NewMathAgent 实时换色。"""
    has_pal_env = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    has_cmap_env = bool(os.environ.get("NMA_FIG_CMAP"))

    if has_pal_env and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 6)[:6]
        colors = {
            "s_low": pal[0],
            "s_mid": pal[1],
            "s_high": pal[2],
            "b_arrow": pal[3],
            "cone_line": pal[2],
            "cone_gap": pal[1],
            "cone_fill": pal[0],
            "disk": "#D9D9D9",
            "ink": "#111111",
        }
    else:
        colors = {
            "s_low": "#FA6C62",      # 珊瑚红（50）
            "s_mid": "#EDE054",      # 琥珀黄（100）
            "s_high": "#D842F6",     # 品紫（120）
            "b_arrow": "#0A1CFF",    # 亮蓝磁场箭头
            "cone_line": "#9A1BB3",  # 微型能带紫线
            "cone_gap": "#E4C83A",   # 微型能带黄带
            "cone_fill": "#4C9A5E",  # 微型能带绿填充
            "disk": "#D9D9D9",       # 圆盘灰底
            "ink": "#111111",
        }

    if has_cmap_env:
        cmap_name = os.environ["NMA_FIG_CMAP"]
        try:
            base_cmap = get_colormap() if get_colormap is not None else plt.get_cmap(cmap_name)
        except Exception:
            base_cmap = plt.get_cmap(cmap_name)
        cmap_cone = base_cmap
        cmap_ring = base_cmap
        cmap_vec = base_cmap
    else:
        # 双锥曲率场 cmap: 0 = 冰青浅蓝 -> 0.5 = 钴蓝 -> 1 = 深靛蓝（匹配原图左侧色条）
        cmap_cone = mcolors.LinearSegmentedColormap.from_list(
            "nmat_cone",
            [
                (0.00, "#B4F1FB"),
                (0.18, "#8ED6EC"),
                (0.42, "#5D9ED1"),
                (0.68, "#2F58A8"),
                (0.88, "#162A7C"),
                (1.00, "#0A1554"),
            ],
        )
        # 对称/非对称响应环 cmap: -1 深海蓝 -> 0 柔白 -> +1 深绯红（匹配原图中间色条）
        cmap_ring = mcolors.LinearSegmentedColormap.from_list(
            "nmat_ring",
            [
                (0.00, "#061D42"),
                (0.14, "#0C3E7A"),
                (0.32, "#4689BE"),
                (0.46, "#D6E3EE"),
                (0.50, "#F3EFEF"),
                (0.54, "#F0D8D4"),
                (0.68, "#D44835"),
                (0.86, "#A31214"),
                (1.00, "#59050B"),
            ],
        )
        # 3D 偶极环矢量 cmap: 深蓝 -> 亮青 -> 柠檬黄 -> 琥珀金
        cmap_vec = mcolors.LinearSegmentedColormap.from_list(
            "nmat_vec",
            [
                (0.00, "#243CE0"),
                (0.28, "#277FE8"),
                (0.55, "#45C9C8"),
                (0.78, "#C7DA3A"),
                (1.00, "#F2C12E"),
            ],
        )

    return colors, cmap_cone, cmap_ring, cmap_vec


def _draw_double_cone(fig, cmap_cone, colors):
    """Panel a 左侧：三维双锥曲率场曲面（正方形裁剪域 + 光滑径向衰减色阶 + 底部坐标箭头）。"""
    ax = fig.add_axes([0.040, 0.448, 0.278, 0.548], projection="3d")
    ax.set_facecolor("none")

    n = 130
    lim = 1.0
    u = np.linspace(-lim, lim, n)
    v = np.linspace(-lim, lim, n)
    X, Y = np.meshgrid(u, v)
    R = np.sqrt(X**2 + Y**2)
    Z_top = R * 1.02
    Z_bot = -R * 1.02

    # 曲率指标 g_xx 随径向距离衰减（顶点处深靛蓝，外围宽阔冰青翼面）
    r_max = np.sqrt(2.0) * lim
    val = 1.0 / (1.0 + (R / 0.42) ** 1.52)
    val = (val - val.min()) / (val.max() - val.min())
    ang = np.arctan2(Y, X)
    shade = 0.085 * np.cos(ang + 0.95) * (0.35 + 0.65 * R / r_max)
    val_shaded = np.clip(val + shade, 0.0, 1.0)
    val_banded = 0.72 * val_shaded + 0.28 * np.round(val_shaded * 14.0) / 14.0

    face_colors = cmap_cone(val_banded)
    face_colors[..., 3] = 0.97

    ax.plot_surface(
        X, Y, Z_bot,
        facecolors=face_colors,
        rstride=1, cstride=1,
        linewidth=0, antialiased=True, shade=False,
        zorder=1,
    )
    ax.scatter([0], [0], [0], s=18, color="#0B0F1A", marker="D", depthshade=False, zorder=5)

    ax.plot_surface(
        X, Y, Z_top,
        facecolors=face_colors,
        rstride=1, cstride=1,
        linewidth=0, antialiased=True, shade=False,
        zorder=3,
    )

    ax.view_init(elev=19, azim=-135)
    ax.set_xlim(-1.06, 1.06)
    ax.set_ylim(-1.06, 1.06)
    ax.set_zlim(-1.52, 1.52)
    try:
        ax.set_box_aspect((1.0, 1.0, 1.24), zoom=1.12)
    except TypeError:
        ax.set_box_aspect((1.0, 1.0, 1.24))
    ax.axis("off")

    # 2D overlay 绘制锐利的底部 kx / ky 箭头（从下锥顶点向外展开，不遮挡曲面）
    ov = fig.add_axes([0.040, 0.448, 0.278, 0.548], frameon=False)
    ov.set_xlim(0, 1)
    ov.set_ylim(0, 1)
    ov.set_xticks([])
    ov.set_yticks([])

    origin = (0.50, 0.036)
    end_ky = (0.20, 0.215)
    end_kx = (0.80, 0.215)
    arrow_kw = dict(arrowstyle="-|>,head_length=0.45,head_width=0.25", lw=2.0, color=colors["ink"], mutation_scale=12)
    ov.add_patch(FancyArrowPatch(origin, end_ky, **arrow_kw))
    ov.add_patch(FancyArrowPatch(origin, end_kx, **arrow_kw))
    ov.text(0.180, 0.220, r"$k_y$", fontsize=12.0, ha="right", va="bottom", color=colors["ink"])
    ov.text(0.820, 0.220, r"$k_x$", fontsize=12.0, ha="left", va="bottom", color=colors["ink"])


def _draw_dipole_ring(fig, rect, warped: bool, label_text: str, cmap_vec, disk_color: str):
    """Panel a 右侧两个三维矢量偶极环示意图（λ=0 平坦 / λ≠0 翘曲鞍面）。"""
    ax = fig.add_axes(rect, projection="3d")
    ax.set_facecolor("none")

    rng = np.random.default_rng(42 if not warped else 108)

    # 中央灰色圆盘
    phi_disk = np.linspace(0, 2 * np.pi, 96)
    r_disk = 0.72
    xd = r_disk * np.cos(phi_disk)
    yd = r_disk * np.sin(phi_disk)
    zd = np.zeros_like(phi_disk) - (0.05 if warped else 0.07)
    disk_poly = Poly3DCollection(
        [list(zip(xd, yd, zd))],
        facecolor=disk_color, edgecolor="#B8B8B8", linewidths=0.55, alpha=0.90, zorder=1
    )
    ax.add_collection3d(disk_poly)

    # 环形密集短矢量线簇（保证完全落在坐标盒内不被裁切）
    n_seg = 148
    thetas = np.linspace(0, 2 * np.pi, n_seg, endpoint=False) + rng.uniform(-0.04, 0.04, n_seg)
    segs = []
    vals = []

    for th in thetas:
        rad = rng.uniform(0.75, 0.98)
        if warped:
            warp_z = 0.42 * np.cos(2.0 * th - 0.55)
            z0 = rng.uniform(-0.18, 0.18) + warp_z
            tilt_z = 0.34 * np.sin(2.0 * th - 0.25) + rng.uniform(-0.18, 0.18)
            seg_len = rng.uniform(0.36, 0.54)
        else:
            z0 = rng.uniform(-0.22, 0.22)
            tilt_z = rng.uniform(-0.09, 0.09)
            seg_len = rng.uniform(0.34, 0.50)

        cx = rad * np.cos(th)
        cy = rad * np.sin(th)
        tx = -np.sin(th) + rng.uniform(-0.20, 0.20)
        ty = np.cos(th) + rng.uniform(-0.20, 0.20)
        norm = np.sqrt(tx**2 + ty**2 + tilt_z**2) + 1e-9
        dx, dy, dz = (tx / norm) * seg_len * 0.5, (ty / norm) * seg_len * 0.5, (tilt_z / norm) * seg_len * 0.5

        segs.append([(cx - dx, cy - dy, z0 - dz), (cx + dx, cy + dy, z0 + dz)])

        c_val = 0.50 + 0.30 * np.cos(th - 0.85) + 0.40 * (z0 / (0.62 if warped else 0.32))
        vals.append(np.clip(c_val, 0.0, 1.0))

    vals = np.asarray(vals)
    lc = Line3DCollection(segs, colors=cmap_vec(vals), linewidths=1.35, alpha=0.94, zorder=4)
    ax.add_collection3d(lc)

    ax.view_init(elev=35, azim=-115)
    ax.set_xlim(-1.18, 1.18)
    ax.set_ylim(-1.18, 1.18)
    ax.set_zlim(-0.96, 0.96)
    try:
        ax.set_box_aspect((1.0, 1.0, 0.92), zoom=1.24)
    except TypeError:
        ax.set_box_aspect((1.0, 1.0, 0.92))
    ax.axis("off")

    fig.text(
        rect[0] + rect[2] * 0.50,
        rect[1] + 0.028,
        label_text,
        ha="center", va="top", fontsize=11.5, color="#111111",
    )


def _draw_colorbar_a(fig, cmap_cone, colors):
    """Panel a 左侧垂直色条（g_xx: 0 ~ Max）。"""
    cax = fig.add_axes([0.024, 0.520, 0.0145, 0.382])
    grad = np.linspace(0.0, 1.0, 256).reshape(-1, 1)
    cax.imshow(grad, aspect="auto", origin="lower", cmap=cmap_cone, extent=[0, 1, 0, 1])
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor(colors["ink"])
        sp.set_linewidth(0.85)

    fig.text(0.031, 0.916, r"$g_{xx}$", ha="center", va="bottom", fontsize=12.0, color=colors["ink"])
    fig.text(0.020, 0.901, "极大", ha="right", va="center", fontsize=8.8, color=colors["ink"])
    fig.text(0.020, 0.521, "0", ha="right", va="center", fontsize=9.8, color=colors["ink"])


def _draw_ring_panel(fig, rect, asymmetric: bool, cmap_ring, colors, show_field_arrow: bool = False):
    """Panel b 单个二维等值投影圆环（对称 B=0 或非对称外场 B≠0）。"""
    ax = fig.add_axes(rect)
    ax.set_facecolor("none")
    ax.set_xlim(-1.48, 1.56)
    ax.set_ylim(-1.46, 1.48)
    ax.set_aspect("equal")
    ax.axis("off")

    # 十字坐标轴（位于色环下方）
    axis_kw = dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", lw=1.75, color=colors["ink"], mutation_scale=11)
    ax.add_patch(FancyArrowPatch((-1.46, 0.0), (1.50, 0.0), zorder=1, **axis_kw))
    ax.add_patch(FancyArrowPatch((0.0, -1.42), (0.0, 1.44), zorder=1, **axis_kw))

    ax.text(1.36, -0.15, r"$k_x$", ha="center", va="top", fontsize=11.5, color=colors["ink"])
    ax.text(0.08, 1.24, r"$k_y$", ha="left", va="center", fontsize=11.5, color=colors["ink"])

    # 构造平滑闭合环带（高分段 LineCollection 保证零接缝）
    n = 480
    th = np.linspace(0, 2 * np.pi, n + 1)
    xs = np.cos(th)
    ys = np.sin(th)
    pts = np.array([xs, ys]).T.reshape(-1, 1, 2)
    segs = np.concatenate([pts[:-1], pts[1:]], axis=1)

    th_mid = 0.5 * (th[:-1] + th[1:])
    c = np.cos(th_mid)
    if not asymmetric:
        vals = c  # [-1, +1] 对称偶极
    else:
        # 左侧深蓝 (-0.98)，上下浅蓝 (-0.18)，右侧淡粉白 (+0.08)，精准复刻原图 B≠0 非对称分布
        vals = -0.18 + 0.52 * c - 0.25 * (c**2)
    norm_vals = np.clip((vals + 1.0) / 2.0, 0.0, 1.0)

    lc = LineCollection(segs, colors=cmap_ring(norm_vals), linewidths=5.4, capstyle="round", zorder=4)
    ax.add_collection(lc)

    if not asymmetric:
        ax.text(0.76, -1.16, r"零场 $B = 0$", ha="center", va="center", fontsize=10.5, color=colors["ink"])
    elif show_field_arrow:
        arrow_b = FancyArrowPatch(
            (1.18, -1.42), (1.18, -0.60),
            arrowstyle="-|>,head_length=0.52,head_width=0.30",
            lw=2.5, color=colors["b_arrow"], mutation_scale=12, zorder=5,
        )
        ax.add_patch(arrow_b)
        ax.text(1.06, -1.03, r"$\mathbf{B}$", ha="right", va="center", fontsize=12.2, fontweight="bold", color=colors["ink"])


def _draw_colorbar_b(fig, cmap_ring, colors):
    """Panel b 中间共享垂直色条（v_x G^{xx}: -1 ~ +1）。"""
    cax = fig.add_axes([0.692, 0.562, 0.0140, 0.335])
    grad = np.linspace(-1.0, 1.0, 256).reshape(-1, 1)
    cax.imshow(grad, aspect="auto", origin="lower", cmap=cmap_ring, extent=[0, 1, -1, 1])
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor(colors["ink"])
        sp.set_linewidth(0.85)

    fig.text(0.699, 0.914, r"$v_x G^{xx}$", ha="center", va="bottom", fontsize=12.0, color=colors["ink"])
    fig.text(0.713, 0.896, "1", ha="left", va="center", fontsize=9.8, color=colors["ink"])
    fig.text(0.713, 0.729, "0", ha="left", va="center", fontsize=9.8, color=colors["ink"])
    fig.text(0.713, 0.563, "−1", ha="left", va="center", fontsize=9.8, color=colors["ink"])


def _draw_band_inset(ax_parent, x_center, y_center, fermi_low: bool, colors):
    """在 Panel c 左右边框上绘制微型能带填充示意图（严格限制在紫锥内部）。"""
    trans = ax_parent.transData
    inv = ax_parent.figure.transFigure.inverted()
    fx, fy = inv.transform(trans.transform((x_center, y_center)))
    w, h = 0.058, 0.135
    ins = ax_parent.figure.add_axes([fx - w / 2, fy - h / 2, w, h], zorder=10)
    ins.set_facecolor("none")
    ins.set_xlim(-1.12, 1.12)
    ins.set_ylim(-1.12, 1.28)
    ins.axis("off")

    x = np.linspace(-0.76, 0.76, 180)
    slope = 1.48
    y_up = np.abs(x) * slope
    y_lo = -np.abs(x) * slope
    y_par = 0.24 + 1.32 * x**2

    # 绿色双峰填充区域严格位于紫锥下翼内部，中央留白凹槽复刻原图双峰态密度
    x_fill = np.linspace(-0.67, 0.67, 160)
    y_cone_wall = -np.abs(x_fill) * slope
    y_floor = np.full_like(x_fill, -1.00)
    if not fermi_low:
        y_dome = -0.92 + 0.48 * np.exp(-((np.abs(x_fill) - 0.32) / 0.17) ** 2)
        ef_y = 0.05
    else:
        y_dome = -0.95 + 0.30 * np.exp(-((np.abs(x_fill) - 0.30) / 0.16) ** 2)
        ef_y = -0.50
    y_top_clip = np.clip(np.minimum(y_dome, y_cone_wall - 0.03), y_floor, 0.0)
    ins.fill_between(x_fill, y_floor, y_top_clip, color=colors["cone_fill"], alpha=0.88, zorder=2)
    ins.plot(x_fill[y_top_clip > y_floor + 0.01], y_top_clip[y_top_clip > y_floor + 0.01], color="#276336", lw=0.9, zorder=3)

    # 紫锥轮廓线与浅黄抛物上带
    ins.plot(x, y_up, color=colors["cone_line"], lw=1.45, zorder=4)
    ins.plot(x, y_lo, color=colors["cone_line"], lw=1.45, zorder=4)
    ins.plot(x, y_par, color=colors["cone_gap"], lw=1.20, zorder=4)

    # 水平虚线标注 E_F
    ins.plot([-1.02, 1.02], [ef_y, ef_y], ls=(0, (3, 2)), lw=1.0, color=colors["ink"], zorder=5)
    if fermi_low:
        ins.text(1.10, ef_y, r"$E_{\mathrm{F}}$", ha="left", va="center", fontsize=10.2, color=colors["ink"])


def _draw_panel_c(fig, colors):
    """Panel c 底部中央：非线性响应随参量密度衰减散点图（含双侧微型能带插图）。"""
    ax = fig.add_axes([0.376, 0.088, 0.340, 0.345])
    ax.set_facecolor("#FFFFFF")

    # 14 个采样点，精准还原原图平滑幂律衰减趋势与间距
    n_vals = np.arange(1.0, 7.6, 0.5)
    y_50 = 0.0175 / (n_vals**0.88 + 0.14)
    y_100 = 0.0326 / (n_vals**0.82 + 0.10)
    y_120 = 0.0390 / (n_vals**0.82 + 0.10)

    ax.scatter(n_vals, y_50, s=56, color=colors["s_low"], alpha=0.95, edgecolors="none", label="50", zorder=4)
    ax.scatter(n_vals, y_100, s=56, color=colors["s_mid"], alpha=0.95, edgecolors="none", label="100", zorder=4)
    ax.scatter(n_vals, y_120, s=56, color=colors["s_high"], alpha=0.95, edgecolors="none", label="120", zorder=4)

    ax.set_xlim(0.0, 9.0)
    ax.set_ylim(0.0, 0.0405)

    # 主/次刻度（向内，精准对应原图风格）
    ax.set_xticks([0, 2, 4, 6, 8])
    ax.set_xticks([1, 3, 5, 7], minor=True)
    ax.set_yticks([0.0, 0.02, 0.04])
    ax.set_yticks([0.01, 0.03], minor=True)
    ax.set_yticklabels(["0", "0.02", "0.04"])

    ax.tick_params(axis="both", which="major", direction="in", length=5.5, width=0.85, labelsize=10.2, pad=5, colors=colors["ink"])
    ax.tick_params(axis="both", which="minor", direction="in", length=3.2, width=0.75, colors=colors["ink"])

    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor(colors["ink"])
        sp.set_linewidth(0.88)

    ax.set_xlabel(r"参量密度 $n$ ($\times 10^{12}\,\mathrm{cm}^{-2}$)", fontsize=11.0, labelpad=6, color=colors["ink"])
    ax.set_ylabel(r"二阶响应 $\sigma^{2\omega}$ ($\mathrm{mA\,nm\,V^{-2}}$)", fontsize=11.0, labelpad=6, color=colors["ink"])

    leg = ax.legend(
        title=r"场强 $g_{\mathrm{L}} B_y$ (T)",
        loc="upper center",
        bbox_to_anchor=(0.56, 0.94),
        frameon=False,
        handletextpad=0.3,
        labelspacing=0.45,
        fontsize=10.5,
        title_fontsize=10.5,
        markerscale=1.0,
    )
    leg._legend_box.align = "left"

    # 两侧微型能带插图（位于坐标轴左右边线上）
    _draw_band_inset(ax, 0.0, 0.0095, fermi_low=False, colors=colors)
    _draw_band_inset(ax, 9.0, 0.0110, fermi_low=True, colors=colors)


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    colors, cmap_cone, cmap_ring, cmap_vec = _resolve_colors_and_cmaps()

    # 匹配原图纵横比 1634 / 1071 = 1.5257
    fig = plt.figure(figsize=(10.68, 7.00), facecolor="#FFFFFF")

    # 面板编号 a, b, c（顶刊无衬线粗体小写）
    fig.text(0.008, 0.985, "a", fontsize=16.5, fontweight="bold", ha="left", va="top", color=colors["ink"])
    fig.text(0.422, 0.985, "b", fontsize=16.5, fontweight="bold", ha="left", va="top", color=colors["ink"])
    fig.text(0.312, 0.440, "c", fontsize=16.5, fontweight="bold", ha="left", va="top", color=colors["ink"])

    # Panel a：色条 + 三维双锥 + 两个三维偶极环
    _draw_colorbar_a(fig, cmap_cone, colors)
    _draw_double_cone(fig, cmap_cone, colors)
    _draw_dipole_ring(fig, [0.304, 0.720, 0.120, 0.236], warped=False, label_text=r"$\lambda = 0$", cmap_vec=cmap_vec, disk_color=colors["disk"])
    _draw_dipole_ring(fig, [0.304, 0.482, 0.120, 0.236], warped=True, label_text=r"$\lambda \neq 0$", cmap_vec=cmap_vec, disk_color=colors["disk"])

    # Panel b：对称环 + 共享色条 + 非对称环
    _draw_ring_panel(fig, [0.420, 0.506, 0.258, 0.445], asymmetric=False, cmap_ring=cmap_ring, colors=colors, show_field_arrow=False)
    _draw_colorbar_b(fig, cmap_ring, colors)
    _draw_ring_panel(fig, [0.728, 0.506, 0.258, 0.445], asymmetric=True, cmap_ring=cmap_ring, colors=colors, show_field_arrow=True)

    # Panel c：非线性响应散点图 + 两侧微型能带插图
    _draw_panel_c(fig, colors)

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
