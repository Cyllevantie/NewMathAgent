"""
双参数耦合三维临界相变曲面与等高投影图（Nat Energy 风格 1:1 复刻）
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import LinearNDInterpolator
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.cm import ScalarMappable
from matplotlib.path import Path as MplPath
from matplotlib.tri import Triangulation

# 兼容导入 NewMathAgent 配色工具
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    def get_palette(name="auto"):
        return ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]

# 全局中文字体与排版契约
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colormap():
    """默认 100% 忠实原图配色，响应 NMA_FIG_CMAP / NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS 实时换色。"""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if env_cmap:
        try:
            return plt.get_cmap(env_cmap)
        except Exception:
            pass

    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            use_cols = pal[: min(len(pal), 5)]
            return LinearSegmentedColormap.from_list("nma_dynamic_3d", use_cols, N=256)

    # 原图精确采样：鲜红 -> 烈焰橙 -> 琥珀金 -> 黄绿 -> 橄榄绿 -> 深森林绿
    orig_stops = [
        (0.00, "#F50A0A"),
        (0.22, "#F46B22"),
        (0.45, "#EDB61C"),
        (0.64, "#D2C318"),
        (0.79, "#7F9924"),
        (1.00, "#14661B"),
    ]
    return LinearSegmentedColormap.from_list("orig_nat_energy", orig_stops, N=256)


def build_surface_mesh():
    """构建利落平整、无波纹的双参数耦合 (H, S) -> Jc 分片线性三角曲面。"""
    # 与原图三维轮廓 1:1 对应的特征顶点（H: μm, S: μm, Jc: mA cm^-2）
    boundary_pts = np.array([
        [8.0,   12.0],    # 0: 左上尖峰（深森林绿）
        [12.0, 215.0],    # 1: 上缘绿肩
        [20.0, 305.0],    # 2: 上缘折点（绿->琥珀）
        [34.0, 480.0],    # 3: 中后缘直线
        [146.0, 892.0],   # 4: 右端最低尖峰（烈焰橙）
        [54.0,  110.0],   # 5: 前下拐角（琥珀金）
        [22.0,   20.0],   # 6: 左前陡坡折点
    ], dtype=float)

    ctrl_pts = np.array([
        (8.0,    12.0, 4.86),
        (12.0,  215.0, 4.18),
        (20.0,  305.0, 3.48),
        (34.0,  480.0, 2.84),
        (146.0, 892.0, 1.18),
        (54.0,  110.0, 2.38),
        (22.0,   20.0, 3.36),
        # 内部脊线支撑点（保持面片平滑硬挺、绝无多余波浪）
        (18.0,  160.0, 3.72),
        (32.0,  260.0, 3.04),
        (60.0,  410.0, 2.42),
        (98.0,  640.0, 1.82),
    ], dtype=float)

    interp = LinearNDInterpolator(ctrl_pts[:, :2], ctrl_pts[:, 2])
    poly_path = MplPath(boundary_pts)

    # 致密内部网格 + 精确直边边界点，保证色带平滑且边缘刀切般利落
    hs = np.linspace(8.0, 146.0, 110)
    ss = np.linspace(12.0, 892.0, 130)
    HH, SS = np.meshgrid(hs, ss)
    cand = np.column_stack([HH.ravel(), SS.ravel()])
    inside = poly_path.contains_points(cand, radius=1e-6)
    pts_in = cand[inside]

    b_dense = []
    n_b = len(boundary_pts)
    for i in range(n_b):
        p0 = boundary_pts[i]
        p1 = boundary_pts[(i + 1) % n_b]
        for t in np.linspace(0.0, 1.0, 24, endpoint=False):
            b_dense.append(p0 * (1.0 - t) + p1 * t)
    b_dense = np.array(b_dense)

    all_pts = np.vstack([pts_in, b_dense])
    zz = interp(all_pts)
    valid = ~np.isnan(zz)
    all_pts = all_pts[valid]
    zz = zz[valid]

    tri = Triangulation(all_pts[:, 0], all_pts[:, 1])
    xc = all_pts[tri.triangles, 0].mean(axis=1)
    yc = all_pts[tri.triangles, 1].mean(axis=1)
    tri_mask = ~poly_path.contains_points(np.column_stack([xc, yc]), radius=-1e-4)
    tri.set_mask(tri_mask)

    return tri, all_pts[:, 0], all_pts[:, 1], zz


def draw_cube_wireframe(ax, xlim, ylim, zlim):
    """按原图精确风格绘制极简纯白无填充三维坐标箱体（前实后虚）。"""
    x0, x1 = xlim
    y0, y1 = ylim
    z0, z1 = zlim

    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.set_pane_color((1.0, 1.0, 1.0, 0.0))
        axis._axinfo["grid"]["color"] = (0, 0, 0, 0)
        axis._axinfo["axisline"]["color"] = (0.12, 0.12, 0.12, 1.0)
        axis._axinfo["axisline"]["linewidth"] = 0.78

    dotted_edges = [
        ((x0, x0), (y0, y1), (z1, z1)),  # 顶左后
        ((x0, x1), (y1, y1), (z1, z1)),  # 顶右后
        ((x0, x0), (y1, y1), (z0, z1)),  # 中心后竖线
        ((x1, x1), (y1, y1), (z0, z1)),  # 最右竖线
        ((x0, x0), (y0, y1), (z0, z0)),  # 底左后
        ((x0, x1), (y1, y1), (z0, z0)),  # 底右后
    ]
    for xs, ys, zs in dotted_edges:
        ax.plot(xs, ys, zs, color="#333333", linestyle=":", linewidth=0.60, zorder=1)

    solid_edges = [
        ((x0, x1), (y0, y0), (z0, z0)),  # H 轴
        ((x1, x1), (y0, y1), (z0, z0)),  # S 轴
        ((x0, x0), (y0, y0), (z0, z1)),  # Z 轴
    ]
    for xs, ys, zs in solid_edges:
        ax.plot(xs, ys, zs, color="#1A1A1A", linestyle="-", linewidth=0.80, zorder=2)


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")

    cmap = resolve_colormap()
    norm = Normalize(vmin=0.0, vmax=5.0)

    # 匹配原图 810 x 707（纵横比 1.1457）
    fig = plt.figure(figsize=(8.10, 7.07), facecolor="#FFFFFF")

    # 精确居中三维坐标系并留出顶刊级呼吸留白
    ax = fig.add_axes([0.165, 0.140, 0.72, 0.77], projection="3d", facecolor="#FFFFFF")
    ax.set_proj_type("ortho")

    xlim = (0.0, 150.0)
    ylim = (0.0, 900.0)
    zlim = (0.0, 5.0)

    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_zlim(*zlim)
    ax.set_box_aspect((1.0, 1.0, 0.94))
    ax.view_init(elev=28.0, azim=-44.5)
    ax.grid(False)

    draw_cube_wireframe(ax, xlim, ylim, zlim)

    tri, xs, ys, zs = build_surface_mesh()

    # 底面 z=0 的利落极淡等高线投影
    ax.tricontour(
        tri, zs,
        levels=[1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5],
        zdir="z", offset=0.0,
        cmap=cmap, norm=norm,
        linewidths=0.60, alpha=0.28,
        zorder=2,
    )

    # 主三维平滑渐变曲面（关闭灰暗阴影与抗锯齿缝隙，呈现玻璃般丝滑无缝渐变）
    ax.plot_trisurf(
        xs, ys, zs,
        triangles=tri.triangles[~tri.mask],
        cmap=cmap, norm=norm,
        linewidth=0.0, edgecolor="none", antialiased=False,
        shade=False, alpha=1.0,
        zorder=4,
    )

    # 精确刻度
    ax.set_xticks([30, 60, 90, 120, 150])
    ax.set_yticks([0, 150, 300, 450, 600, 750, 900])
    ax.set_zticks([0, 1, 2, 3, 4, 5])

    ax.tick_params(axis="x", labelsize=11.5, pad=3, colors="#111111", length=3.0, width=0.75)
    ax.tick_params(axis="y", labelsize=11.5, pad=4, colors="#111111", length=3.0, width=0.75)
    ax.tick_params(axis="z", labelsize=12.5, pad=4, colors="#111111", length=3.0, width=0.75)

    # 关闭默认可能造成旋转外包框重叠的 3D xlabel/ylabel，改用精准对齐坐标轴倾角的 fig.text
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.set_zlabel("")

    # 调整前角点刻度标签对齐，彻底消除 "150" 与 "0" 之间的重叠
    for lbl in ax.get_xticklabels():
        lbl.set_horizontalalignment("right")
        lbl.set_verticalalignment("top")
    for lbl in ax.get_yticklabels():
        lbl.set_horizontalalignment("left")
        lbl.set_verticalalignment("top")

    ax.xaxis.line.set_color((0.1, 0.1, 0.1, 1.0))
    ax.yaxis.line.set_color((0.1, 0.1, 0.1, 1.0))
    ax.zaxis.line.set_color((0.1, 0.1, 0.1, 1.0))
    ax.zaxis._axinfo["juggled"] = (1, 2, 0)

    # 手动放置清晰端正、绝不与任何刻度重叠的中文轴标题
    fig.text(
        0.315, 0.088,
        r"特征峰高度 $H$ ($\mu\mathrm{m}$)",
        rotation=0,
        ha="center", va="center",
        fontsize=13.5, color="#111111",
    )
    fig.text(
        0.720, 0.088,
        r"特征峰间距 $S$ ($\mu\mathrm{m}$)",
        rotation=0,
        ha="center", va="center",
        fontsize=13.5, color="#111111",
    )

    # 左侧独立纤细色条（紧贴 Z 轴刻度左侧，纯黑细边框，无冗余刻度）
    cax = fig.add_axes([0.130, 0.310, 0.017, 0.405])
    sm = ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical")
    cb.set_ticks([])
    for sp in cax.spines.values():
        sp.set_edgecolor("#111111")
        sp.set_linewidth(0.95)

    # 左侧色条双行物理量标签
    fig.text(
        0.072, 0.512,
        "临界相变电流密度\n" + r"$(\mathrm{mA\,cm^{-2}})$",
        rotation=90, va="center", ha="center",
        fontsize=14.0, color="#111111", linespacing=1.30,
    )

    # 左上角顶刊面板标号 d
    fig.text(0.055, 0.895, "d", fontsize=25, fontweight="bold", color="#000000", ha="left", va="center")

    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
