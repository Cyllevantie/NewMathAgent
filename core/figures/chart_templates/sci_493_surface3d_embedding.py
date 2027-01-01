"""三维流形状态聚类散点图 (d00493) — 1:1 纯代码复刻与中文化脱敏脚本。"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors() -> dict[str, str]:
    """默认严格还原参考图配色；换色环境变量生效时切换为对应主题色。"""
    base = {
        "navy": "#1A325D",
        "dark_purple": "#6A2367",
        "orchid": "#A34D91",
        "orange": "#F26921",
        "peach": "#F99F4B",
        "red": "#BB2025",
        "gray_ur": "#CFCED0",
        "gray_ll": "#D8D7DA",
    }
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
        if pal and len(pal) > 0:
            keys = list(base.keys())
            if len(pal) >= len(keys):
                return {k: pal[i] for i, k in enumerate(keys)}
            return {k: pal[i % len(pal)] for i, k in enumerate(keys)}
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        keys = list(base.keys())
        return {
            k: matplotlib.colors.to_hex(cmap(val))
            for k, val in zip(keys, np.linspace(0.08, 0.92, len(keys)))
        }
    return base


def _disk_noise(rng: np.random.Generator, n_points: int) -> np.ndarray:
    """生成边界利落的近似球形噪声，消除高斯弥散光晕，贴合真实 UMAP 簇边缘。"""
    dirs = rng.normal(0.0, 1.0, size=(n_points, 3))
    norms = np.linalg.norm(dirs, axis=1, keepdims=True)
    dirs = dirs / np.maximum(norms, 1e-8)
    radii = rng.uniform(0.0, 1.0, size=(n_points, 1)) ** 0.48
    return dirs * radii


def _sample_polyline_cloud(
    rng: np.random.Generator,
    waypoints: np.ndarray,
    radii: np.ndarray,
    n_points: int,
    aniso: tuple[float, float, float] = (1.0, 1.0, 1.0),
    weights: np.ndarray | None = None,
) -> np.ndarray:
    """沿三维折线骨架采样边界紧致平滑的流形点云。"""
    n_seg = len(waypoints) - 1
    if weights is None:
        seg_len = np.linalg.norm(waypoints[1:] - waypoints[:-1], axis=1)
        weights = np.maximum(seg_len, 1e-6)
    probs = weights / np.sum(weights)
    seg_idx = rng.choice(n_seg, size=n_points, p=probs)
    t = rng.uniform(0.0, 1.0, size=n_points)
    p0 = waypoints[seg_idx]
    p1 = waypoints[seg_idx + 1]
    centers = p0 + (p1 - p0) * t[:, None]
    r = radii[seg_idx] + (radii[seg_idx + 1] - radii[seg_idx]) * t
    noise = _disk_noise(rng, n_points)
    scale = np.array(aniso, dtype=float)[None, :]
    return centers + noise * r[:, None] * scale


def _sample_blob(
    rng: np.random.Generator,
    center: tuple[float, float, float],
    std: tuple[float, float, float],
    n_points: int,
    rot_deg: float = 0.0,
) -> np.ndarray:
    """采样带可选平面倾角的紧致三维椭球簇。"""
    pts = _disk_noise(rng, n_points) * np.array(std)[None, :]
    if rot_deg != 0.0:
        rad = np.deg2rad(rot_deg)
        c, s = np.cos(rad), np.sin(rad)
        xz = pts[:, [0, 2]] @ np.array([[c, s], [-s, c]])
        pts[:, 0], pts[:, 2] = xz[:, 0], xz[:, 1]
    return pts + np.array(center)[None, :]


def _carve_holes(
    rng: np.random.Generator,
    pts: np.ndarray,
    holes: list[tuple[float, float, float, float, float]],
    keep_prob: float = 0.08,
) -> np.ndarray:
    """在二维投影截面 (x, z) 上挖出轻微空洞，还原真实流形内部空隙。"""
    keep = np.ones(len(pts), dtype=bool)
    for cx, cz, rx, rz, kp in holes:
        d = np.hypot((pts[:, 0] - cx) / rx, (pts[:, 2] - cz) / rz)
        inside = d < 1.0
        drop = inside & (rng.uniform(0.0, 1.0, size=len(pts)) > kp)
        keep &= ~drop
    return pts[keep]


def _build_clusters(rng: np.random.Generator) -> list[tuple[str, np.ndarray, float, float]]:
    """构造 8 个三维状态簇 (颜色键, 三维坐标, 点大小, 透明度)。"""
    clusters: list[tuple[str, np.ndarray, float, float]] = []

    # 1. 右上角孤立灰白微簇（极紧致斜向短棒）
    gray_ur = _sample_polyline_cloud(
        rng,
        np.array([
            [21.6, 13.5, 11.4],
            [22.3, 13.8, 10.1],
            [22.8, 14.0, 8.9],
        ]),
        np.array([0.55, 0.72, 0.52]),
        n_points=320,
        aniso=(0.9, 0.9, 0.9),
    )
    clusters.append(("gray_ur", gray_ur, 8.5, 0.92))

    # 2. 左下与兰紫之间的浅灰过渡簇（右侧细带 + 内部小孔洞衬底）
    gray_ll_tail = _sample_polyline_cloud(
        rng,
        np.array([
            [-3.0, -3.5, -2.0],
            [-2.6, -3.6, -4.8],
            [-2.2, -3.8, -7.8],
            [-2.4, -3.9, -9.8],
        ]),
        np.array([1.1, 1.25, 0.95, 0.65]),
        n_points=680,
        aniso=(0.9, 0.85, 1.0),
    )
    gray_ll_mid = _sample_polyline_cloud(
        rng,
        np.array([
            [-9.2, -3.2, -6.2],
            [-8.4, -3.3, -8.0],
            [-13.0, -3.4, -6.8],
        ]),
        np.array([0.95, 1.05, 0.75]),
        n_points=260,
        aniso=(0.95, 0.8, 0.95),
    )
    gray_ll_speck = _sample_blob(rng, (-15.0, -2.2, -0.3), (0.8, 0.6, 0.9), 110, rot_deg=10)
    gray_ll_bot = _sample_blob(rng, (-14.2, -3.2, -10.8), (0.7, 0.6, 1.1), 110, rot_deg=-5)
    gray_ll = np.vstack([gray_ll_tail, gray_ll_mid, gray_ll_speck, gray_ll_bot])
    clusters.append(("gray_ll", gray_ll, 8.0, 0.84))

    # 3. 左上深蓝簇（底部双叶厚座 + 右上紧致弯钩拱顶）
    navy_main = _sample_polyline_cloud(
        rng,
        np.array([
            [-8.8, 5.2, 5.6],
            [-8.2, 5.5, 8.6],
            [-6.6, 5.8, 10.6],
            [-4.6, 5.9, 10.8],
            [-2.4, 6.2, 12.6],
            [0.2, 6.5, 13.4],
            [1.6, 6.6, 11.8],
        ]),
        np.array([1.35, 1.75, 1.45, 1.25, 1.05, 0.95, 0.90]),
        n_points=2300,
        aniso=(1.08, 0.9, 0.98),
    )
    navy_foot_l = _sample_blob(rng, (-8.8, 5.1, 6.2), (1.3, 1.0, 1.45), 420, rot_deg=-10)
    navy_foot_r = _sample_blob(rng, (-5.4, 5.3, 6.8), (1.7, 1.1, 1.45), 620, rot_deg=12)
    navy_left_ear = _sample_blob(rng, (-10.0, 5.2, 9.5), (1.2, 0.9, 0.95), 320, rot_deg=15)
    navy = np.vstack([navy_main, navy_foot_l, navy_foot_r, navy_left_ear])
    navy = _carve_holes(rng, navy, [(-6.0, 8.8, 0.75, 0.65, 0.12), (-3.8, 9.0, 0.85, 0.7, 0.08)])
    clusters.append(("navy", navy, 7.6, 0.92))

    # 4. 左下深紫簇（厚实上肩 + 竖向主躯干 + 左下锐钩尾 + 右伸细弧臂）
    dp_core = _sample_polyline_cloud(
        rng,
        np.array([
            [-12.2, -3.4, -15.6],
            [-10.6, -3.2, -13.9],
            [-9.5, -2.9, -11.4],
            [-11.8, -2.6, -9.2],
            [-12.6, -2.3, -6.2],
            [-11.4, -2.1, -3.8],
        ]),
        np.array([0.85, 1.15, 1.9, 2.1, 1.65, 1.3]),
        n_points=2650,
        aniso=(1.1, 0.9, 0.98),
    )
    dp_belly = _sample_blob(rng, (-10.0, -2.7, -9.2), (2.4, 1.2, 2.15), 1150, rot_deg=14)
    dp_arm = _sample_polyline_cloud(
        rng,
        np.array([
            [-8.4, -2.7, -9.2],
            [-5.8, -2.8, -8.3],
            [-3.8, -2.8, -6.8],
        ]),
        np.array([1.05, 0.75, 0.55]),
        n_points=420,
        aniso=(1.0, 0.8, 0.78),
    )
    dp_spur = _sample_blob(rng, (-13.6, -3.0, -9.6), (1.05, 0.75, 1.45), 320, rot_deg=-8)
    dark_purple = np.vstack([dp_core, dp_belly, dp_arm, dp_spur])
    dark_purple = _carve_holes(
        rng, dark_purple, [(-12.6, -7.8, 0.7, 0.65, 0.12), (-9.8, -11.9, 0.6, 0.55, 0.15)]
    )
    clusters.append(("dark_purple", dark_purple, 7.6, 0.92))

    # 5. 左中兰紫簇（宽阔紧致飞翼：左厚翼 + 拱桥 + 右双垂叶）
    orchid_left = _sample_polyline_cloud(
        rng,
        np.array([
            [-21.2, -1.6, 0.2],
            [-19.2, -1.5, 0.8],
            [-16.8, -1.4, 0.1],
            [-14.5, -1.4, -0.5],
            [-12.2, -1.6, 0.6],
        ]),
        np.array([1.15, 1.65, 1.75, 1.45, 1.15]),
        n_points=2250,
        aniso=(1.15, 0.9, 0.95),
    )
    orchid_bridge = _sample_polyline_cloud(
        rng,
        np.array([
            [-11.8, -1.5, 1.0],
            [-9.5, -1.5, 1.3],
            [-7.0, -1.4, 1.2],
            [-4.8, -1.4, 2.1],
            [-2.9, -1.3, 2.8],
        ]),
        np.array([1.05, 1.25, 1.15, 1.45, 1.25]),
        n_points=1650,
        aniso=(1.05, 0.85, 0.9),
    )
    orchid_right_drop = _sample_polyline_cloud(
        rng,
        np.array([
            [-3.9, -1.4, 1.8],
            [-3.2, -1.5, -0.5],
            [-3.2, -1.7, -2.5],
        ]),
        np.array([1.3, 1.15, 0.95]),
        n_points=750,
        aniso=(0.95, 0.8, 0.95),
    )
    orchid_mid_drop = _sample_polyline_cloud(
        rng,
        np.array([
            [-8.4, -1.4, 0.4],
            [-7.2, -1.6, -1.8],
            [-5.6, -1.8, -3.5],
        ]),
        np.array([0.85, 0.78, 0.65]),
        n_points=480,
        aniso=(0.9, 0.8, 0.95),
    )
    orchid_inner = _sample_blob(rng, (-17.4, -1.6, -1.3), (1.55, 0.8, 1.15), 460, rot_deg=20)
    orchid = np.vstack([
        orchid_left,
        orchid_bridge,
        orchid_right_drop,
        orchid_mid_drop,
        orchid_inner,
    ])
    orchid = _carve_holes(
        rng,
        orchid,
        [(-15.5, -0.5, 0.7, 0.85, 0.1), (-11.2, -0.4, 1.15, 0.8, 0.05), (-5.2, 0.6, 0.75, 0.65, 0.12)],
    )
    clusters.append(("orchid", orchid, 7.6, 0.86))

    # 6. 上中鲜橙簇（锐利倒V尖峰 + 平直左臂 + 斜降右腿）
    orange_base = _sample_polyline_cloud(
        rng,
        np.array([
            [-0.4, 5.0, 5.8],
            [2.0, 5.1, 6.6],
            [4.6, 5.2, 7.5],
            [7.0, 5.3, 8.0],
        ]),
        np.array([0.92, 1.12, 1.15, 0.92]),
        n_points=1250,
        aniso=(1.1, 0.85, 0.76),
    )
    orange_peak = _sample_polyline_cloud(
        rng,
        np.array([
            [6.0, 5.2, 7.8],
            [5.8, 5.4, 10.6],
            [5.3, 5.6, 12.9],
            [4.2, 5.8, 14.3],
        ]),
        np.array([0.95, 0.78, 0.62, 0.42]),
        n_points=780,
        aniso=(0.82, 0.8, 0.95),
    )
    orange_right = _sample_polyline_cloud(
        rng,
        np.array([
            [6.2, 5.3, 11.4],
            [8.0, 5.4, 9.5],
            [9.8, 5.5, 7.6],
            [11.4, 5.6, 6.1],
            [12.7, 5.7, 4.9],
        ]),
        np.array([0.8, 0.85, 0.82, 0.68, 0.45]),
        n_points=900,
        aniso=(0.95, 0.8, 0.85),
    )
    orange_spur = _sample_blob(rng, (8.4, 5.3, 6.5), (1.0, 0.75, 0.65), 180, rot_deg=15)
    orange = np.vstack([orange_base, orange_peak, orange_right, orange_spur])
    orange = _carve_holes(rng, orange, [(5.0, 10.2, 0.6, 1.0, 0.12)])
    clusters.append(("orange", orange, 7.6, 0.92))

    # 7. 中下浅橙/杏桃簇（紧致三角主团 + 左下弯垂舌）
    peach_main = _sample_blob(rng, (5.2, 1.4, -0.7), (3.6, 1.8, 3.0), 2350, rot_deg=12)
    peach_upper_r = _sample_blob(rng, (7.7, 1.6, 0.7), (2.25, 1.4, 2.05), 1050, rot_deg=-10)
    peach_upper_l = _sample_blob(rng, (2.6, 1.2, 0.2), (2.15, 1.3, 1.95), 920, rot_deg=25)
    peach_tongue = _sample_polyline_cloud(
        rng,
        np.array([
            [2.4, 1.0, -2.2],
            [3.2, 0.8, -4.8],
            [2.5, 0.6, -7.0],
            [1.6, 0.5, -8.1],
        ]),
        np.array([1.75, 1.45, 1.05, 0.72]),
        n_points=900,
        aniso=(1.0, 0.85, 0.95),
    )
    peach_lower_r = _sample_blob(rng, (6.4, 1.2, -3.2), (2.05, 1.2, 1.35), 620, rot_deg=-15)
    peach = np.vstack([peach_main, peach_upper_r, peach_upper_l, peach_tongue, peach_lower_r])
    peach = _carve_holes(
        rng,
        peach,
        [(4.2, -3.4, 1.05, 1.35, 0.08), (5.5, 0.8, 0.7, 0.65, 0.16), (2.2, -1.8, 0.55, 0.65, 0.15)],
    )
    clusters.append(("peach", peach, 7.8, 0.82))

    # 8. 右中深红簇（紧致斜倾厚豆）
    red_core = _sample_polyline_cloud(
        rng,
        np.array([
            [13.4, 4.2, 2.2],
            [15.2, 4.3, 0.8],
            [17.0, 4.4, -0.4],
            [18.1, 4.5, -1.2],
        ]),
        np.array([1.45, 1.85, 1.85, 1.3]),
        n_points=1750,
        aniso=(1.08, 0.9, 1.08),
    )
    red_lobe = _sample_blob(rng, (16.6, 4.2, 1.1), (1.85, 1.1, 1.55), 650, rot_deg=-25)
    red_bot = _sample_blob(rng, (14.6, 4.0, -0.9), (1.45, 1.0, 1.25), 420, rot_deg=15)
    red = np.vstack([red_core, red_lobe, red_bot])
    red = _carve_holes(rng, red, [(15.0, 1.9, 0.5, 0.6, 0.1)])
    clusters.append(("red", red, 7.6, 0.93))

    return clusters


class _Camera3D:
    """简洁严谨的三维透视相机投影器（零私有API依赖，像素级精确构图）。"""

    def __init__(
        self,
        center: tuple[float, float, float],
        yaw_deg: float = 11.5,
        pitch_deg: float = 9.5,
        dist: float = 128.0,
        focal: float = 115.0,
        origin_xy: tuple[float, float] = (0.485, 0.505),
        scale: float = 0.0156,
    ) -> None:
        self.center = np.array(center, dtype=float)
        yaw = np.deg2rad(yaw_deg)
        pitch = np.deg2rad(pitch_deg)
        self.cy, self.sy = np.cos(yaw), np.sin(yaw)
        self.cp, self.sp = np.cos(pitch), np.sin(pitch)
        self.dist = dist
        self.focal = focal
        self.origin_xy = origin_xy
        self.scale = scale

    def project(self, pts: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """将 (N, 3) 世界坐标投影为 (u, v, depth)，u/v 为归一化图幅坐标。"""
        p = np.asarray(pts, dtype=float) - self.center[None, :]
        # 绕 Z 轴偏航：正 yaw 将 +y 转向画面右侧
        xc = p[:, 0] * self.cy + p[:, 1] * self.sy
        yc = -p[:, 0] * self.sy + p[:, 1] * self.cy
        zc = p[:, 2]
        # 绕 X 轴俯仰：正 pitch 将远处 +y 抬高到画面上方
        depth = yc * self.cp - zc * self.sp + self.dist
        vc = yc * self.sp + zc * self.cp
        factor = self.focal / np.maximum(depth, 1.0)
        u = self.origin_xy[0] + xc * factor * self.scale
        v = self.origin_xy[1] + vc * factor * self.scale * 1.2764
        return u, v, depth


def _draw_segment(
    ax: plt.Axes,
    cam: _Camera3D,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    color: str,
    lw: float,
    zorder: int = 1,
) -> None:
    u, v, _ = cam.project(np.array([p0, p1], dtype=float))
    ax.plot(u, v, color=color, linewidth=lw, solid_capstyle="round", zorder=zorder)


def build_figure(out_png: Path) -> None:
    rng = np.random.default_rng(493)
    colors = _resolve_colors()

    # 参考图分辨率 822x644 -> AR = 1.2764
    fig = plt.figure(figsize=(8.22, 6.44), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # 精确包围盒范围与参考图刻度
    x_min, x_max = -22.5, 26.5
    y_min, y_max = -15.5, 24.5
    z_min, z_max = -17.5, 25.0
    x_ticks = [-15, 0, 15]
    y_ticks = [-10, 5, 20]
    z_ticks = [-10, 5, 20]

    cam = _Camera3D(
        center=(2.0, 4.5, 3.8),
        yaw_deg=8.8,
        pitch_deg=8.0,
        dist=126.0,
        focal=116.0,
        origin_xy=(0.455, 0.525),
        scale=0.0136,
    )

    grid_color = "#B2B2B2"
    axis_color = "#1B1B1B"
    grid_lw = 1.0
    axis_lw = 1.25

    # 1. 背景与底面三维网格线（无填充透明盒壁）
    # x 刻度：沿底面 y 方向延伸，再沿背面墙 z 方向竖直上升
    for xt in x_ticks:
        _draw_segment(ax, cam, (xt, y_min, z_min), (xt, y_max, z_min), grid_color, grid_lw, zorder=1)
        _draw_segment(ax, cam, (xt, y_max, z_min), (xt, y_max, z_max), grid_color, grid_lw, zorder=1)

    # y 刻度：沿底面 x 方向延伸，再沿左侧墙 z 方向竖直上升
    for yt in y_ticks:
        _draw_segment(ax, cam, (x_min, yt, z_min), (x_max, yt, z_min), grid_color, grid_lw, zorder=1)
        _draw_segment(ax, cam, (x_min, yt, z_min), (x_min, yt, z_max), grid_color, grid_lw, zorder=1)

    # z 刻度：沿左侧墙 y 方向延伸，再沿背面墙 x 方向水平延伸
    for zt in z_ticks:
        _draw_segment(ax, cam, (x_min, y_min, zt), (x_min, y_max, zt), grid_color, grid_lw, zorder=1)
        _draw_segment(ax, cam, (x_min, y_max, zt), (x_max, y_max, zt), grid_color, grid_lw, zorder=1)

    # 2. 外框三条黑色主坐标轴（底前 x、底右 y、背右竖直 z）
    _draw_segment(ax, cam, (x_min, y_min, z_min), (x_max, y_min, z_min), axis_color, axis_lw, zorder=2)
    _draw_segment(ax, cam, (x_max, y_min, z_min), (x_max, y_max, z_min), axis_color, axis_lw, zorder=2)
    _draw_segment(ax, cam, (x_max, y_max, z_min), (x_max, y_max, z_max), axis_color, axis_lw, zorder=2)

    # 3. 构造全部三维点云并按相机深度严格由远到近排序绘制
    clusters = _build_clusters(rng)
    all_u, all_v, all_d, all_s, all_c, all_a = [], [], [], [], [], []
    for key, pts, sz, alpha in clusters:
        u, v, d = cam.project(pts)
        # 轻微按前后景映射透明度与点径，增强三维纵深感
        all_u.append(u)
        all_v.append(v)
        all_d.append(d)
        all_s.append(np.full(len(u), sz, dtype=float))
        all_c.append(np.full(len(u), colors[key], dtype=object))
        all_a.append(np.full(len(u), alpha, dtype=float))

    u_cat = np.concatenate(all_u)
    v_cat = np.concatenate(all_v)
    d_cat = np.concatenate(all_d)
    s_cat = np.concatenate(all_s)
    c_cat = np.concatenate(all_c)
    a_cat = np.concatenate(all_a)

    # 深度由大到小（远->近）绘制；用 RGBA 数组单次 scatter 获得平滑叠加
    order = np.argsort(d_cat)[::-1]
    u_ord, v_ord, s_ord = u_cat[order], v_cat[order], s_cat[order]
    rgba = np.zeros((len(order), 4), dtype=float)
    unique_keys = {colors[k]: k for k in colors}
    for hex_val in unique_keys:
        mask = c_cat[order] == hex_val
        if np.any(mask):
            rgb = matplotlib.colors.to_rgb(hex_val)
            rgba[mask, :3] = rgb
            rgba[mask, 3] = a_cat[order][mask]

    ax.scatter(
        u_ord,
        v_ord,
        s=s_ord,
        c=rgba,
        marker="o",
        linewidths=0.0,
        rasterized=False,
        zorder=4,
    )

    # 4. 刻度短线与刻度数值标签
    tick_fs = 12.8
    label_fs = 14.5

    # x 轴刻度
    for xt in x_ticks:
        u0, v0, _ = cam.project(np.array([[xt, y_min, z_min]]))
        u1, v1, _ = cam.project(np.array([[xt, y_min - 1.5, z_min]]))
        ax.plot([u0[0], u1[0]], [v0[0], v1[0]], color=axis_color, lw=axis_lw, zorder=5)
        txt = f"{xt}" if xt >= 0 else f"−{abs(xt)}"
        ax.text(
            u1[0],
            v1[0] - 0.022,
            txt,
            ha="center",
            va="top",
            fontsize=tick_fs,
            color=axis_color,
            zorder=6,
        )

    # y 轴刻度
    for yt in y_ticks:
        u0, v0, _ = cam.project(np.array([[x_max, yt, z_min]]))
        u1, v1, _ = cam.project(np.array([[x_max + 1.5, yt, z_min]]))
        ax.plot([u0[0], u1[0]], [v0[0], v1[0]], color=axis_color, lw=axis_lw, zorder=5)
        txt = f"{yt}" if yt >= 0 else f"−{abs(yt)}"
        ax.text(
            u1[0] + 0.011,
            v1[0] - 0.002,
            txt,
            ha="left",
            va="center",
            fontsize=tick_fs,
            color=axis_color,
            zorder=6,
        )

    # z 轴刻度（短横线穿过右竖直主轴）
    for zt in z_ticks:
        u0, v0, _ = cam.project(np.array([[x_max - 1.2, y_max, zt]]))
        u1, v1, _ = cam.project(np.array([[x_max + 1.2, y_max, zt]]))
        ax.plot([u0[0], u1[0]], [v0[0], v1[0]], color=axis_color, lw=axis_lw, zorder=5)
        txt = f"{zt}" if zt >= 0 else f"−{abs(zt)}"
        ax.text(
            u1[0] + 0.012,
            v1[0],
            txt,
            ha="left",
            va="center",
            fontsize=tick_fs,
            color=axis_color,
            zorder=6,
        )

    # 5. 三维坐标轴标签（$x$, $y$, $z$）与中文化脱敏角标
    ux, vx, _ = cam.project(np.array([[0.0, y_min - 1.5, z_min]]))
    ax.text(
        ux[0],
        vx[0] - 0.088,
        r"$x$",
        ha="center",
        va="top",
        fontsize=label_fs,
        color=axis_color,
        zorder=6,
    )

    uy, vy, _ = cam.project(np.array([[x_max + 1.5, 5.0, z_min]]))
    ax.text(
        uy[0] + 0.068,
        vy[0] - 0.012,
        r"$y$",
        ha="left",
        va="center",
        fontsize=label_fs,
        color=axis_color,
        zorder=6,
    )

    uz, vz, _ = cam.project(np.array([[x_max + 1.2, y_max, 5.0]]))
    ax.text(
        uz[0] + 0.072,
        vz[0] - 0.010,
        r"$z$",
        ha="left",
        va="center",
        fontsize=label_fs,
        color=axis_color,
        zorder=6,
    )

    # 右下角脱敏中文化标注（替代原图 "States"，位于 x 轴下方）
    us, vs, _ = cam.project(np.array([[22.5, y_min - 1.5, z_min]]))
    ax.text(
        us[0] - 0.018,
        vs[0] - 0.068,
        "系统状态",
        ha="center",
        va="top",
        fontsize=12.6,
        color=axis_color,
        zorder=6,
    )

    # 左上角子图编号 "e"
    ax.text(
        0.048,
        0.922,
        "e",
        ha="left",
        va="center",
        fontsize=20.0,
        fontweight="bold",
        color="#1A1A1A",
        zorder=6,
    )

    # 透明角点锁定画幅比例，避免 bbox_inches="tight" 导致纵横比偏移
    ax.plot([0.001, 0.999], [0.001, 0.999], alpha=0.0, lw=0.0, zorder=0)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    build_figure(out_png)


if __name__ == "__main__":
    main()
