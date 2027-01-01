# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import FancyArrowPatch, Polygon

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_cmaps():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        base_cmap = plt.get_cmap(env_cmap)
        surf_cmap = base_cmap
        quiv_cmap = base_cmap
        return surf_cmap, quiv_cmap

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = ["#2B5B84", "#4EA8DE", "#E07A5F", "#F2CC8F"]
        surf_cmap = LinearSegmentedColormap.from_list("recolor_surf", pal[: min(len(pal), 6)], N=256)
        quiv_pal = list(reversed(pal[: min(len(pal), 6)]))
        quiv_cmap = LinearSegmentedColormap.from_list("recolor_quiv", quiv_pal, N=256)
        return surf_cmap, quiv_cmap

    # 原图精确配色：冰青蓝 -> 天蓝 -> 钴蓝 -> 深靛蓝 (g_xx 量子度规)
    surf_stops = [
        (0.00, "#B4F8FF"),
        (0.18, "#99E4F5"),
        (0.36, "#7BBAD8"),
        (0.55, "#5A83C2"),
        (0.74, "#3849AC"),
        (0.90, "#142288"),
        (1.00, "#040858"),
    ]
    surf_cmap = LinearSegmentedColormap.from_list("dirac_metric", surf_stops, N=256)

    # 原图矢量环精确配色：靛蓝 -> 宝蓝 -> 青绿 -> 翠绿 -> 金黄
    quiv_stops = [
        (0.00, "#3C32D6"),
        (0.24, "#2464E8"),
        (0.46, "#1EA8B4"),
        (0.66, "#6AC656"),
        (0.84, "#E3D65C"),
        (1.00, "#F5C216"),
    ]
    quiv_cmap = LinearSegmentedColormap.from_list("spin_texture", quiv_stops, N=256)
    return surf_cmap, quiv_cmap


def _quantize_cmap(cmap, n_levels=26):
    colors = cmap(np.linspace(0.0, 1.0, n_levels))
    return mcolors.ListedColormap(colors)


def _draw_quiver_ring(ax, warped=False, quiv_cmap=None):
    """绘制右侧 3D 等能面矢量纹理环（λ = 0 规则切向环 / λ ≠ 0 畸变星形环）。"""
    ax.set_proj_type("ortho")
    ax.set_axis_off()
    ax.patch.set_alpha(0.0)

    # 中间灰色圆盘 / 等能面投影
    n_disk = 72
    th_disk = np.linspace(0, 2 * np.pi, n_disk)
    if not warped:
        r_disk = 0.86
        xd = r_disk * np.cos(th_disk)
        yd = r_disk * np.sin(th_disk)
        zd = np.zeros_like(th_disk)
    else:
        r_disk = 0.78 * (1.0 + 0.08 * np.cos(4 * th_disk + 0.4))
        xd = r_disk * np.cos(th_disk)
        yd = r_disk * np.sin(th_disk)
        zd = np.zeros_like(th_disk)

    # 3D 填充圆盘
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    verts = [list(zip(xd, yd, zd))]
    disk_poly = Poly3DCollection(verts, facecolor="#DCDDDD", edgecolor="none", alpha=0.96, zorder=1)
    ax.add_collection3d(disk_poly)

    # 多层密集矢量箭头
    n_layers = 6 if not warped else 5
    n_arrows_per_layer = 26 if not warped else 22
    z_levels = np.linspace(-0.22, 0.22, n_layers) if not warped else np.linspace(-0.28, 0.28, n_layers)

    for li, z0 in enumerate(z_levels):
        phi = np.linspace(0, 2 * np.pi, n_arrows_per_layer, endpoint=False) + li * (np.pi / n_arrows_per_layer)
        tx, ty = -np.sin(phi), np.cos(phi)
        rx, ry = np.cos(phi), np.sin(phi)
        if not warped:
            # λ = 0: 紧贴圆盘外沿的丝滑编织切向环
            r_base = 0.88 + 0.03 * np.sin(2.0 * phi + li * 0.7)
            x = r_base * np.cos(phi)
            y = r_base * np.sin(phi)
            z = np.full_like(phi, z0) + 0.025 * np.sin(phi + 0.8 * li)

            u = 0.96 * tx + 0.10 * np.sin(2 * phi + li) * rx
            v = 0.96 * ty + 0.10 * np.sin(2 * phi + li) * ry
            w = 0.14 * np.cos(phi + 0.5 * li)
            length = 0.58
            lw = 1.65
            arrow_len_ratio = 0.24
        else:
            # λ ≠ 0: 强切向扭转风车状长箭头环 (平滑四角外翘)
            r_base = 0.80 + 0.05 * np.cos(4 * phi - 0.3)
            x = r_base * np.cos(phi)
            y = r_base * np.sin(phi)
            z = np.full_like(phi, z0) + 0.05 * np.sin(2 * phi + 0.4 * li)

            # 以平滑手性切向角为主，叠加轻微 4-fold 调制形成四角尖锐扫掠
            ang = phi + np.pi / 2.0 + 0.28 * np.sin(2 * phi) - 0.48
            u = np.cos(ang)
            v = np.sin(ang)
            w = 0.28 * np.sin(2 * phi + 0.3) + 0.12 * np.cos(4 * phi + 0.5 * li)
            length = 1.18
            lw = 1.60
            arrow_len_ratio = 0.14

        # 归一化箭头长度
        mag = np.sqrt(u**2 + v**2 + w**2) + 1e-12
        u, v, w = u / mag, v / mag, w / mag

        # 颜色随方位角平缓变化：底部/前侧深靛蓝 -> 两侧青绿 -> 整个顶部/后侧金黄
        c_raw = 0.92 * np.sin(phi) + 0.22 * np.cos(phi)
        c_val = np.clip(0.56 + 0.52 * c_raw, 0.0, 1.0)
        colors = quiv_cmap(c_val)

        # 用起点居中的 quiver 逐条绘制以获得精确每箭头配色与圆盘遮挡效果
        for i in range(n_arrows_per_layer):
            xs = x[i] - 0.5 * length * u[i]
            ys = y[i] - 0.5 * length * v[i]
            zs = z[i] - 0.5 * length * w[i]
            ax.quiver(
                xs, ys, zs,
                u[i] * length, v[i] * length, w[i] * length,
                color=colors[i],
                linewidth=lw,
                arrow_length_ratio=arrow_len_ratio,
                normalize=False,
                zorder=3,
            )

    if not warped:
        ax.set_xlim(-0.88, 0.88)
        ax.set_ylim(-0.88, 0.88)
        ax.set_zlim(-0.58, 0.58)
        ax.view_init(elev=35, azim=-102)
        ax.set_box_aspect((1.0, 1.0, 0.66))
    else:
        ax.set_xlim(-0.98, 0.98)
        ax.set_ylim(-0.98, 0.98)
        ax.set_zlim(-0.70, 0.70)
        ax.view_init(elev=40, azim=-102)
        ax.set_box_aspect((1.0, 1.0, 0.72))


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    surf_cmap, quiv_cmap = _resolve_cmaps()
    surf_cmap_q = _quantize_cmap(surf_cmap, n_levels=28)

    # 精确匹配原图尺寸与纵横比 755 x 565 (AR = 1.336)
    fig = plt.figure(figsize=(7.55, 5.65), dpi=240, facecolor="#FFFFFF")

    # 隐形对角锚点，锁死 bbox_inches="tight" 后的画布纵横比
    anchor_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    anchor_ax.set_xlim(0, 1)
    anchor_ax.set_ylim(0, 1)
    anchor_ax.set_axis_off()
    anchor_ax.scatter([0.002, 0.998], [0.002, 0.998], s=0.5, color="#FEFEFE", alpha=0.01, linewidths=0)

    # 1. 中央 3D 双狄拉克锥曲面 (量子度规 g_xx 着色)
    ax3d = fig.add_axes([0.128, 0.078, 0.625, 0.848], projection="3d")
    ax3d.set_proj_type("ortho")
    ax3d.set_axis_off()
    ax3d.patch.set_alpha(0.0)

    n_grid = 161
    lin = np.linspace(-1.0, 1.0, n_grid)
    KX, KY = np.meshgrid(lin, lin)
    R2 = KX**2 + KY**2
    R = np.sqrt(R2)

    # 双锥面高度：E_± = ±c * sqrt(kx^2 + ky^2)
    c_slope = 0.85
    Z_up = c_slope * R
    Z_lo = -c_slope * R

    # 二维狄拉克锥量子度规分量 g_xx = (ky^2 + Δ^2) / [4(kx^2 + ky^2 + Δ^2)^2]
    # 配合温和的幂次压缩，保留外沿明亮冰青蓝与顶点紧凑深靛蓝
    delta = 0.11
    g_raw = (KY**2 + 0.14 * delta**2) / ((R2 + delta**2) ** 2)
    g_norm = g_raw / np.max(g_raw)
    g_display = np.power(np.clip(g_norm, 0.0, 1.0), 0.44)
    g_display = np.clip((g_display - 0.06) / 0.94, 0.0, 1.0)

    fc = surf_cmap_q(g_display)

    # 先绘下锥，再绘狄拉克点小黑核，最后绘上锥，确保无遮挡错误
    ax3d.plot_surface(
        KX, KY, Z_lo,
        facecolors=fc,
        rstride=1, cstride=1,
        linewidth=0,
        edgecolor="none",
        antialiased=False,
        shade=False,
    )
    # 狄拉克锥尖端极小黑三角/尖核，呼应奇点处 g_xx 极大值
    ax3d.scatter([0.0], [0.0], [0.0], s=44, c="#020312", marker="^", depthshade=False, zorder=10)
    ax3d.plot_surface(
        KX, KY, Z_up,
        facecolors=fc,
        rstride=1, cstride=1,
        linewidth=0,
        edgecolor="none",
        antialiased=False,
        shade=False,
    )

    ax3d.set_xlim(-1.05, 1.05)
    ax3d.set_ylim(-1.05, 1.05)
    ax3d.set_zlim(-1.30, 1.30)
    ax3d.view_init(elev=23, azim=-135)
    ax3d.set_box_aspect((1.0, 1.0, 1.02))

    # 2. 底部二维坐标箭头 (k_x 向右上，k_y 向左上)
    origin = (0.468, 0.074)
    kx_end = (0.640, 0.212)
    ky_end = (0.296, 0.212)

    arr_kw = dict(arrowstyle="-|>,head_length=0.52,head_width=0.28", lw=2.3, color="#000000", mutation_scale=16)
    anchor_ax.add_patch(FancyArrowPatch(origin, kx_end, **arr_kw))
    anchor_ax.add_patch(FancyArrowPatch(origin, ky_end, **arr_kw))
    # 交叉处略微平滑衔接
    anchor_ax.plot([origin[0]], [origin[1]], marker="o", ms=2.1, color="#000000")

    anchor_ax.text(kx_end[0] + 0.012, kx_end[1] + 0.002, r"$k_x$", fontsize=16.5, color="#000000", ha="left", va="center")
    anchor_ax.text(ky_end[0] - 0.012, ky_end[1] + 0.002, r"$k_y$", fontsize=16.5, color="#000000", ha="right", va="center")

    # 3. 左侧竖向色标条 (g_xx, 0 ~ 最大)
    cax = fig.add_axes([0.125, 0.232, 0.031, 0.562])
    sm = ScalarMappable(cmap=surf_cmap, norm=Normalize(vmin=0.0, vmax=1.0))
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical")
    cb.outline.set_linewidth(1.2)
    cb.outline.set_edgecolor("#000000")
    cb.set_ticks([])

    anchor_ax.text(0.141, 0.822, r"$g_{xx}$", fontsize=17.5, color="#000000", ha="center", va="bottom")
    anchor_ax.text(0.112, 0.790, "最大", fontsize=12.8, color="#000000", ha="right", va="center")
    anchor_ax.text(0.112, 0.232, "0", fontsize=14.5, color="#000000", ha="right", va="center")

    # 4. 左上角子图编号 a
    anchor_ax.text(0.052, 0.885, "a", fontsize=25, fontweight="bold", color="#000000", ha="left", va="center")

    # 5. 右侧两个 3D 矢量纹理环 (λ = 0 与 λ ≠ 0)
    ax_top = fig.add_axes([0.692, 0.562, 0.296, 0.312], projection="3d")
    _draw_quiver_ring(ax_top, warped=False, quiv_cmap=quiv_cmap)
    anchor_ax.text(0.842, 0.548, r"$\lambda = 0$", fontsize=16.5, color="#000000", ha="center", va="center")

    ax_bot = fig.add_axes([0.688, 0.146, 0.304, 0.362], projection="3d")
    _draw_quiver_ring(ax_bot, warped=True, quiv_cmap=quiv_cmap)
    anchor_ax.text(0.842, 0.125, r"$\lambda \neq 0$", fontsize=16.5, color="#000000", ha="center", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
