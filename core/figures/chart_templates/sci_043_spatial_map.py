"""1:1 复刻模板：三面板区域热荷载与扩散风险空间分布图 (Science Advances Fig.1 风格)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.cm import ScalarMappable
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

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


def _resolve_cmap() -> matplotlib.colors.Colormap:
    """默认使用原图精确采样的暖黄—橘红—深红渐变，支持环境变量实时换色。"""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        try:
            return plt.get_cmap(cmap_name)
        except Exception:
            pass
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            return LinearSegmentedColormap.from_list("nma_custom_seq", pal[:5])
    # 原图精确采样 YlOrRd 伪彩
    stops = [
        (0.00, "#FFFFB2"),
        (0.16, "#F7EEAC"),
        (0.35, "#F3CE7E"),
        (0.54, "#F7A64E"),
        (0.74, "#F46838"),
        (0.90, "#DA2428"),
        (1.00, "#B00C18"),
    ]
    return LinearSegmentedColormap.from_list("orig_ylorrd", stops)


def _region_polygon_verts() -> np.ndarray:
    """精细拟合原图西海岸斜长带状区域多边形轮廓（x in [0, 1], y in [0, 1.18]）。"""
    verts = [
        (0.052, 1.168), (0.418, 1.168), (0.418, 0.872),
        # 东北斜切边界
        (0.456, 0.830), (0.506, 0.780), (0.556, 0.730), (0.612, 0.674),
        (0.668, 0.616), (0.722, 0.560), (0.778, 0.502), (0.832, 0.445),
        (0.886, 0.388), (0.938, 0.332), (0.960, 0.300),
        # 东南拐角与南界
        (0.972, 0.272), (0.958, 0.242), (0.924, 0.212), (0.908, 0.182),
        (0.912, 0.152), (0.932, 0.122), (0.938, 0.092), (0.918, 0.066),
        (0.888, 0.045), (0.864, 0.030), (0.812, 0.022), (0.742, 0.014),
        (0.676, 0.008), (0.642, 0.018),
        # 西南沿海北上（海湾、半岛、北岸曲线）
        (0.630, 0.045), (0.620, 0.072), (0.606, 0.098), (0.590, 0.122),
        (0.575, 0.144), (0.558, 0.162), (0.532, 0.174), (0.506, 0.182),
        (0.490, 0.198), (0.474, 0.212), (0.444, 0.216), (0.418, 0.230),
        (0.398, 0.244), (0.368, 0.250), (0.348, 0.264), (0.342, 0.288),
        (0.348, 0.315), (0.334, 0.338), (0.314, 0.362), (0.296, 0.386),
        (0.280, 0.412), (0.264, 0.438), (0.248, 0.464), (0.234, 0.492),
        (0.220, 0.518), (0.208, 0.545), (0.195, 0.570), (0.205, 0.594),
        (0.192, 0.620), (0.176, 0.646), (0.162, 0.674), (0.155, 0.698),
        # 海湾凹口
        (0.172, 0.710), (0.158, 0.728), (0.138, 0.744), (0.122, 0.770),
        (0.110, 0.800), (0.098, 0.830), (0.090, 0.862), (0.082, 0.895),
        (0.066, 0.925), (0.060, 0.958), (0.056, 0.992), (0.048, 1.024),
        (0.052, 1.058), (0.058, 1.090), (0.052, 1.128), (0.052, 1.168),
    ]
    return np.array(verts, dtype=float)


def _island_polygons() -> list[np.ndarray]:
    """西南外海极小离岸岛屿轮廓，增强地理真实感。"""
    return [
        np.array([(0.340, 0.196), (0.368, 0.201), (0.374, 0.192), (0.346, 0.188)]),
        np.array([(0.386, 0.194), (0.420, 0.199), (0.423, 0.190), (0.390, 0.187)]),
        np.array([(0.438, 0.145), (0.464, 0.142), (0.460, 0.132), (0.433, 0.136)]),
        np.array([(0.436, 0.108), (0.452, 0.100), (0.446, 0.090), (0.430, 0.098)]),
    ]


def _build_warped_unit_raster(
    rng: np.random.Generator,
    region_path: MplPath,
    nx: int = 560,
    ny: int = 660,
) -> tuple[np.ndarray, np.ndarray, tuple[float, float, float, float]]:
    """构造有机蜿蜒的行政区划栅格标签图（Domain-Warped Voronoi，严丝合缝无晶体直线感）。"""
    extent = (0.0, 1.0, 0.0, 1.19)
    xs = np.linspace(extent[0], extent[1], nx)
    ys = np.linspace(extent[2], extent[3], ny)
    gx, gy = np.meshgrid(xs, ys)

    # 非均匀种子点：沿海/都市带密集细碎，内陆/山区宽大
    pts_list = []
    cand = np.column_stack([rng.uniform(-0.02, 1.02, 3400), rng.uniform(-0.02, 1.22, 3400)])
    pts_list.append(cand[region_path.contains_points(cand)][:560])

    centers = [
        (0.165, 0.720, 0.065, 190),  # 西中海湾密集区
        (0.540, 0.185, 0.085, 250),  # 西南都市带
        (0.640, 0.085, 0.055, 110),  # 南岸
        (0.285, 0.590, 0.095, 150),  # 中部谷地
        (0.220, 0.960, 0.095, 95),   # 北部谷地
        (0.320, 0.420, 0.075, 80),   # 中南沿海
    ]
    for cx, cy, sig, cnt in centers:
        c = rng.normal([cx, cy], sig, size=(cnt * 3, 2))
        c_in = c[region_path.contains_points(c)]
        if len(c_in) > 0:
            pts_list.append(c_in[:cnt])

    seeds = np.vstack(pts_list)

    # 多尺度平滑空间扭曲（低频 + 中频），把直线 Voronoi 边界变成真实邮编区蜿蜒曲线
    wx = gaussian_filter(rng.normal(0.0, 1.0, (ny, nx)), sigma=13.0) * 140.0
    wx += gaussian_filter(rng.normal(0.0, 1.0, (ny, nx)), sigma=4.2) * 32.0
    wy = gaussian_filter(rng.normal(0.0, 1.0, (ny, nx)), sigma=13.0) * 140.0
    wy += gaussian_filter(rng.normal(0.0, 1.0, (ny, nx)), sigma=4.2) * 32.0

    # 用 KDTree 计算每个像素归属的最近种子点
    tree = cKDTree(seeds)
    coords = np.column_stack([gx.ravel(), gy.ravel()])
    _, labels = tree.query(coords, workers=-1)
    label_img = labels.reshape(ny, nx)

    # 使用 order=0 最近邻重映射实现零缝隙有机边缘
    yy, xx = np.meshgrid(np.arange(ny, dtype=float), np.arange(nx, dtype=float), indexing="ij")
    src_y = np.clip(yy + wy * 0.28, 0, ny - 1)
    src_x = np.clip(xx + wx * 0.28, 0, nx - 1)
    warped_labels = map_coordinates(label_img, [src_y, src_x], order=0, mode="nearest")

    return warped_labels, seeds, extent


def _gauss2d(xy: np.ndarray, cx: float, cy: float, sx: float, sy: float, amp: float = 1.0) -> np.ndarray:
    return amp * np.exp(-0.5 * (((xy[:, 0] - cx) / sx) ** 2 + ((xy[:, 1] - cy) / sy) ** 2))


def _synthesize_panel_fields(
    centroids: np.ndarray,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """合成三个面板的数值与有效掩膜（精准贴合原图三面板空间热点与灰底分布）。"""
    x = centroids[:, 0]
    y = centroids[:, 1]
    n = len(x)

    # 灰底无数据区掩膜：东部高山荒漠带、东南大片荒漠、以及北部交错空白
    p_valid = np.full(n, 0.90)
    p_valid -= _gauss2d(centroids, 0.78, 0.16, 0.145, 0.135, 0.94)
    p_valid -= _gauss2d(centroids, 0.83, 0.31, 0.125, 0.095, 0.84)
    p_valid -= _gauss2d(centroids, 0.56, 0.57, 0.095, 0.165, 0.76)
    p_valid -= _gauss2d(centroids, 0.38, 0.86, 0.075, 0.105, 0.50)
    p_valid -= _gauss2d(centroids, 0.14, 1.05, 0.055, 0.075, 0.52)
    valid = (p_valid + rng.normal(0.0, 0.24, size=n)) > 0.42

    # 保证核心谷地和主要南岸城市带较完整
    valid |= ((x > 0.16) & (x < 0.36) & (y > 0.52) & (y < 0.76) & (rng.random(n) < 0.84))
    se_dot = (x > 0.76) & (x < 0.805) & (y > 0.115) & (y < 0.155)
    valid[se_dot] = True

    # ---------------- 面板 A: 复合高负荷与扩散 (0~35) ----------------
    a = (
        2.8
        + _gauss2d(centroids, 0.215, 1.08, 0.045, 0.058, 29.0)  # 北中偏西深红
        + _gauss2d(centroids, 0.335, 0.96, 0.058, 0.078, 28.0)  # 东北山区大片深红
        + _gauss2d(centroids, 0.195, 0.88, 0.080, 0.090, 15.5)  # 北部橘红过渡
        + _gauss2d(centroids, 0.340, 0.74, 0.095, 0.110, 12.0)  # 中北暖橘
        + _gauss2d(centroids, 0.475, 0.64, 0.032, 0.032, 18.5)  # 中东孤立热点
        + _gauss2d(centroids, 0.355, 0.52, 0.110, 0.120, 9.5)   # 中部谷地暖黄
        + _gauss2d(centroids, 0.500, 0.33, 0.125, 0.110, 5.8)   # 中南淡黄
        + rng.normal(0.0, 2.7, size=n)
    )
    a = np.clip(a, 0.5, 34.5)
    a[y < 0.35] = np.clip(a[y < 0.35] * 0.40, 0.4, 10.8)

    # ---------------- 面板 B: 单一高热负荷 (0~560) ----------------
    b = (
        105.0
        + _gauss2d(centroids, 0.165, 0.68, 0.048, 0.068, 260.0)  # 西中海湾沿岸橘红
        + _gauss2d(centroids, 0.270, 0.47, 0.045, 0.065, 295.0)  # 中西沿海红带
        + _gauss2d(centroids, 0.440, 0.23, 0.056, 0.042, 315.0)  # 西南沿海橘红
        + _gauss2d(centroids, 0.540, 0.17, 0.062, 0.036, 330.0)  # 南岸都市带鲜红
        + _gauss2d(centroids, 0.630, 0.06, 0.026, 0.038, 265.0)  # 最南岸红点
        + _gauss2d(centroids, 0.285, 0.66, 0.130, 0.190, 140.0)  # 中央谷地暖黄橘
        + _gauss2d(centroids, 0.265, 0.96, 0.120, 0.120, 118.0)  # 北部暖黄橘
        + _gauss2d(centroids, 0.560, 0.34, 0.125, 0.125, 140.0)  # 中东南暖黄
        + rng.normal(0.0, 32.0, size=n)
    )
    b[se_dot] = rng.uniform(435.0, 540.0, size=se_dot.sum())
    b[y > 0.78] = np.clip(b[y > 0.78] * 0.80, 65.0, 290.0)
    b = np.clip(b, 20.0, 555.0)

    # ---------------- 面板 C: 单一扩散暴露 (0~230) ----------------
    c = (
        22.0
        + _gauss2d(centroids, 0.180, 1.09, 0.046, 0.055, 175.0)  # 北偏西鲜红斑块
        + _gauss2d(centroids, 0.245, 0.94, 0.058, 0.072, 130.0)  # 中北橘红
        + _gauss2d(centroids, 0.355, 0.98, 0.052, 0.075, 102.0)  # 东北橘黄
        + _gauss2d(centroids, 0.230, 0.76, 0.098, 0.115, 78.0)   # 中北暖橘
        + _gauss2d(centroids, 0.380, 0.54, 0.115, 0.135, 55.0)   # 中部谷地暖黄
        + _gauss2d(centroids, 0.450, 0.34, 0.105, 0.110, 48.0)   # 中南浅橘黄
        + rng.normal(0.0, 14.5, size=n)
    )
    c = np.clip(c, 5.0, 226.0)
    c[y < 0.26] = np.clip(c[y < 0.26] * 0.52, 5.0, 78.0)

    return valid, a, b, c


def _draw_panel(
    fig: plt.Figure,
    ax: plt.Axes,
    panel_label: str,
    title: str,
    region_verts: np.ndarray,
    islands: list[np.ndarray],
    warped_labels: np.ndarray,
    extent: tuple[float, float, float, float],
    values: np.ndarray,
    valid: np.ndarray,
    vmin: float,
    vmax: float,
    ticks: list[int],
    cmap: matplotlib.colors.Colormap,
) -> None:
    """绘制单个空间分布面板（灰底区域 + 有机蜿蜒行政单元 + 右上竖直无框色条）。"""
    bg_gray_rgb = np.array([206, 203, 199, 255], dtype=np.float32) / 255.0
    norm = Normalize(vmin=vmin, vmax=vmax)

    # 1. 构造区域 RGBA 图像（无效单元填浅中灰）
    palette_rgba = cmap(norm(values))
    palette_rgba[~valid] = bg_gray_rgb
    rgba_img = palette_rgba[warped_labels]

    # 2. 矢量主轮廓裁剪（保持海岸线与北界绝对锐利！）
    base_patch = mpatches.Polygon(
        region_verts, closed=True, facecolor=bg_gray_rgb[:3], edgecolor="none", zorder=1
    )
    ax.add_patch(base_patch)

    im = ax.imshow(
        rgba_img, extent=extent, origin="lower", interpolation="nearest", zorder=2
    )
    im.set_clip_path(base_patch)

    # 3. 离岸小岛
    for isl in islands:
        ax.add_patch(mpatches.Polygon(isl, closed=True, facecolor=bg_gray_rgb[:3], edgecolor="none", zorder=2))

    # 4. 坐标范围与无框设置
    ax.set_xlim(0.0, 1.02)
    ax.set_ylim(-0.005, 1.185)
    ax.set_aspect("equal")
    ax.axis("off")

    # 5. 左上角粗体大写面板字母 A / B / C
    bbox = ax.get_position()
    fig.text(
        bbox.x0 - 0.015, bbox.y1 + 0.004, panel_label,
        fontsize=13.0, fontweight="bold", color="#111111", va="bottom", ha="left"
    )

    # 6. 面板右上侧竖直无框色条 + 顶部标题
    cax = fig.add_axes([
        bbox.x0 + bbox.width * 0.720,
        bbox.y0 + bbox.height * 0.565,
        bbox.width * 0.072,
        bbox.height * 0.258,
    ])
    sm = ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical", ticks=ticks)
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=0, pad=3.5, labelsize=8.8, colors="#111111")

    fig.text(
        bbox.x0 + bbox.width * 0.695, bbox.y0 + bbox.height * 0.842,
        title, fontsize=9.2, color="#111111", ha="left", va="bottom", linespacing=1.28
    )


def main() -> None:
    rng = np.random.default_rng(2025)
    cmap = _resolve_cmap()

    region_verts = _region_polygon_verts()
    region_path = MplPath(region_verts)
    islands = _island_polygons()
    warped_labels, seeds, extent = _build_warped_unit_raster(rng, region_path)
    valid, vals_a, vals_b, vals_c = _synthesize_panel_fields(seeds, rng)

    # 画布纵横比严格贴合原图 731x891 (ar = 0.820)
    fig = plt.figure(figsize=(7.31, 8.91), facecolor="#FFFFFF")

    # 2x2 网格三面板布局，右下角留空，最大化轮廓饱满度
    ax_a = fig.add_axes([0.032, 0.506, 0.448, 0.458])
    ax_b = fig.add_axes([0.520, 0.506, 0.448, 0.458])
    ax_c = fig.add_axes([0.032, 0.014, 0.448, 0.458])

    _draw_panel(
        fig, ax_a, "A", "复合高负荷与扩散\n累计持续天数",
        region_verts, islands, warped_labels, extent, vals_a, valid,
        vmin=0.0, vmax=35.0, ticks=[10, 20, 30], cmap=cmap,
    )
    _draw_panel(
        fig, ax_b, "B", "单一高热负荷\n累计持续天数",
        region_verts, islands, warped_labels, extent, vals_b, valid,
        vmin=0.0, vmax=560.0, ticks=[100, 200, 300, 400, 500], cmap=cmap,
    )
    _draw_panel(
        fig, ax_c, "C", "单一扩散暴露\n累计持续天数",
        region_verts, islands, warped_labels, extent, vals_c, valid,
        vmin=0.0, vmax=230.0, ticks=[50, 100, 150, 200], cmap=cmap,
    )

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00043.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
