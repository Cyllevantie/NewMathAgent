# -*- coding: utf-8 -*-
"""d00018: 二维周期网格扭转叠加莫尔干涉结构与势场图 (1:1 复刻原图 lib1_03896_p04.png)"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import FancyArrowPatch
import numpy as np

# ---------------------------------------------------------------------------
# NewMathAgent 配色接口兼容导入
# ---------------------------------------------------------------------------
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    get_palette = None  # type: ignore[assignment]

# ---------------------------------------------------------------------------
# 全局中文字体与数学排版
# ---------------------------------------------------------------------------
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors() -> tuple[str, str, str]:
    """返回 (顶层网格色, 底层网格色, 主文字/标注色)。

    默认 100% 忠实原图淡紫蓝/暖珊瑚藕粉色系；
    当设置 NMA_FIG_PALETTE 或 NMA_FIG_CUSTOM_COLORS 时自动实时换色。
    """
    use_external = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_external and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            return pal[0], pal[1], "#222222"
    # 默认原图精确取色（淡紫蓝顶层 + 柔暖珊瑚藕粉底层，交叠区自然呈现 #AC9EC0 / #B58FA3）
    return "#8D92C9", "#DF8F89", "#111111"


def build_hex_honeycomb_segments(
    n_rings: int = 21,
    a: float = 1.0,
) -> tuple[np.ndarray, np.ndarray, float]:
    """生成尖顶正六边形外轮廓内的单层蜂窝（六方）晶格全部唯一边线段。"""
    s = a / np.sqrt(3.0)
    a1 = np.array([a, 0.0])
    a2 = np.array([0.5 * a, 0.5 * np.sqrt(3.0) * a])

    angles_hex = np.deg2rad(np.array([30, 90, 150, 210, 270, 330]))
    cell_offsets = np.stack([s * np.cos(angles_hex), s * np.sin(angles_hex)], axis=1)

    normals = np.array([
        [1.0, 0.0],
        [0.5, 0.5 * np.sqrt(3.0)],
        [-0.5, 0.5 * np.sqrt(3.0)],
    ])
    r_in = n_rings * a + 0.08 * a

    edge_map: dict[tuple[tuple[int, int], tuple[int, int]], tuple[np.ndarray, np.ndarray]] = {}
    q_scale = 10000.0

    def qkey(pt: np.ndarray) -> tuple[int, int]:
        return (int(np.round(pt[0] * q_scale)), int(np.round(pt[1] * q_scale)))

    span = int(np.ceil(r_in / (0.5 * np.sqrt(3.0) * a))) + 5
    for i in range(-span, span + 1):
        for j in range(-span, span + 1):
            center = i * a1 + j * a2
            if np.max(np.abs(normals @ center)) > r_in:
                continue
            verts = center + cell_offsets
            for k in range(6):
                p0 = verts[k]
                p1 = verts[(k + 1) % 6]
                k0, k1 = qkey(p0), qkey(p1)
                key = (k0, k1) if k0 < k1 else (k1, k0)
                if key not in edge_map:
                    edge_map[key] = (p0, p1)

    segments = np.array(list(edge_map.values()), dtype=float)

    # 严格对应的尖顶正六边形外轮廓 6 顶点：90°(上), 150°(左上), 210°(左下), 270°(下), 330°(右下), 30°(右上)
    r_corner = (n_rings + 0.55) * a / (np.sqrt(3.0) / 2.0)
    corner_angles = np.deg2rad(np.array([90, 150, 210, 270, 330, 30]))
    corners = np.stack([r_corner * np.cos(corner_angles), r_corner * np.sin(corner_angles)], axis=1)
    return segments, corners, r_in


def rot2d(pts: np.ndarray, angle_rad: float) -> np.ndarray:
    c, s = np.cos(angle_rad), np.sin(angle_rad)
    R = np.array([[c, -s], [s, c]])
    return pts @ R.T


def make_ortho_tilt_projector(tilt_x_deg: float = 34.0, shear_deg: float = -4.5):
    """构造贴合原图 572×471 正六边形扁平比例与轻微斜视感的 3D 投影器。

    tilt_x_deg=34° 使垂直方向压缩为 cos(34°)=0.829（与原图 235/286=0.822 几乎完全一致），
    保持正六边形 6 个角尖锐挺拔、顶/底角居正。
    """
    cos_t = np.cos(np.deg2rad(tilt_x_deg))
    sin_t = np.sin(np.deg2rad(tilt_x_deg))
    sh = np.tan(np.deg2rad(shear_deg))

    def project(xyz: np.ndarray) -> np.ndarray:
        x = xyz[..., 0]
        y = xyz[..., 1]
        z = xyz[..., 2]
        # 轻度透视缩放（上方略小，下方略大，增强三维层叠感）
        persp = 1.0 / (1.0 + 0.0032 * y)
        px = (x + sh * y - 0.14 * z) * persp
        py = (y * cos_t + z * sin_t) * persp
        return np.stack([px, py], axis=-1)

    return project


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00018.png"
    )
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)

    c_top, c_bot, c_ink = resolve_colors()

    # 严格贴合原图 572 x 471 (纵横比 1.2144)
    fig = plt.figure(figsize=(5.72, 4.71), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.2144)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("equal")
    ax.axis("off")

    # ------------------------------------------------------------------
    # 1. 生成扭转双层尖顶正六边形蜂窝晶格（精确物理莫尔干涉）
    #    n_rings=20, theta_deg=6.2° -> λ = a/(2 sin 3.1°) ≈ 9.25a
    #    整片宽度 40a 恰含 ~4.3 λ（中心 1 个 + 外围一圈 6 个清晰白亮 AA 斑）
    # ------------------------------------------------------------------
    n_rings = 20
    a = 1.0
    theta_deg = 6.2
    half_theta = np.deg2rad(theta_deg / 2.0)

    base_segs, base_corners, r_in = build_hex_honeycomb_segments(n_rings=n_rings, a=a)

    # 底层与顶层分别相对基准角旋转 -θ/2 与 +θ/2（让两层在左下与右下自然错开露边）
    base_orient = np.deg2rad(0.5)
    segs_bot_2d = rot2d(base_segs, base_orient - half_theta)
    segs_top_2d = rot2d(base_segs, base_orient + half_theta)
    corners_bot_2d = rot2d(base_corners, base_orient - half_theta)
    corners_top_2d = rot2d(base_corners, base_orient + half_theta)

    dz = 1.15

    def to_3d(pts2: np.ndarray, z_val: float) -> np.ndarray:
        z = np.full(pts2.shape[:-1] + (1,), z_val, dtype=float)
        return np.concatenate([pts2, z], axis=-1)

    project = make_ortho_tilt_projector(tilt_x_deg=35.0, shear_deg=-3.8)

    scale = 0.0128
    center_xy = np.array([0.578, 0.455])

    def map_screen(pts3: np.ndarray) -> np.ndarray:
        return center_xy + scale * project(pts3)

    segs_bot_scr = map_screen(to_3d(segs_bot_2d, -0.5 * dz))
    segs_top_scr = map_screen(to_3d(segs_top_2d, +0.5 * dz))
    corners_bot_scr = map_screen(to_3d(corners_bot_2d, -0.5 * dz))
    corners_top_scr = map_screen(to_3d(corners_top_2d, +0.5 * dz))

    # 细腻且有层次感的双层线条，呈现丝滑透亮的莫尔亮斑阵列
    lc_bot = LineCollection(
        segs_bot_scr,
        colors=c_bot,
        linewidths=0.86,
        alpha=0.80,
        capstyle="round",
        joinstyle="round",
        zorder=2,
    )
    lc_top = LineCollection(
        segs_top_scr,
        colors=c_top,
        linewidths=0.88,
        alpha=0.82,
        capstyle="round",
        joinstyle="round",
        zorder=3,
    )
    ax.add_collection(lc_bot)
    ax.add_collection(lc_top)

    # 顶点索引：0=上(90°), 1=左上(150°), 2=左下(210°), 3=下(270°), 4=右下(330°), 5=右上(30°)
    top_n = corners_top_scr[0]
    top_bl = corners_top_scr[2]
    top_bt = corners_top_scr[3]
    bot_bl = corners_bot_scr[2]
    bot_bt = corners_bot_scr[3]
    bot_br = corners_bot_scr[4]

    # ------------------------------------------------------------------
    # 2. 精确计算莫尔周期 λ 双箭头（右上区域相邻两个 AA 亮斑中心）
    # ------------------------------------------------------------------
    lam_len = a / (2.0 * np.sin(half_theta))
    m1_dir = rot2d(np.array([[1.0, 0.0]]), base_orient + np.pi / 2.0)[0]
    m2_dir = rot2d(np.array([[0.5, 0.5 * np.sqrt(3.0)]]), base_orient + np.pi / 2.0)[0]

    aa_candidates = []
    for i in range(-3, 4):
        for j in range(-3, 4):
            p = lam_len * (i * m1_dir + j * m2_dir)
            if np.linalg.norm(p) < 0.88 * r_in:
                aa_candidates.append(p)
    aa_arr = np.array(aa_candidates)
    aa_scr = map_screen(to_3d(aa_arr, +0.55 * dz))

    target_mid = np.array([0.70, 0.555])
    best_pair = None
    best_score = 1e9
    for idx1 in range(len(aa_arr)):
        for idx2 in range(idx1 + 1, len(aa_arr)):
            d_world = np.linalg.norm(aa_arr[idx1] - aa_arr[idx2])
            if abs(d_world - lam_len) < 0.15 * lam_len:
                p1, p2 = aa_scr[idx1], aa_scr[idx2]
                vec = p2 - p1
                ang = abs(np.degrees(np.arctan2(vec[1], vec[0])))
                if ang > 90:
                    ang = 180 - ang
                mid = 0.5 * (p1 + p2)
                score = np.linalg.norm(mid - target_mid) + 0.0045 * ang
                if score < best_score:
                    best_score = score
                    best_pair = (p1, p2) if p1[0] < p2[0] else (p2, p1)

    if best_pair is not None:
        p1, p2 = best_pair
        d_vec = p2 - p1
        p1_draw = p1 + 0.02 * d_vec
        p2_draw = p2 - 0.02 * d_vec
        ax.add_patch(
            FancyArrowPatch(
                p1_draw,
                p2_draw,
                arrowstyle="<|-|>,head_length=5.0,head_width=2.8",
                color=c_ink,
                linewidth=1.10,
                mutation_scale=1.0,
                zorder=8,
            )
        )
        lam_mid = 0.5 * (p1_draw + p2_draw)
        ax.annotate(
            r"$\lambda$",
            xy=(lam_mid[0], lam_mid[1] + 0.004),
            xytext=(lam_mid[0] + 0.048, 0.775),
            fontsize=15.5,
            color=c_ink,
            ha="center",
            va="center",
            arrowprops=dict(arrowstyle="-", color=c_ink, lw=0.80, shrinkA=7, shrinkB=2),
            zorder=9,
        )

    # ------------------------------------------------------------------
    # 3. 左下角扭转角 θ 标注（两条黑实线严格贴合顶/底层左下边并向外延伸）
    # ------------------------------------------------------------------
    u_top = (top_bt - top_bl) / np.linalg.norm(top_bt - top_bl)
    u_bot = (bot_bt - bot_bl) / np.linalg.norm(bot_bt - bot_bl)

    ray_origin = top_bl + np.array([0.005, -0.004])
    ray_len = 0.365
    end_top = ray_origin + ray_len * u_top
    end_bot = ray_origin + ray_len * u_bot

    ax.plot([ray_origin[0], end_top[0]], [ray_origin[1], end_top[1]], color=c_ink, lw=1.15, zorder=8)
    ax.plot([ray_origin[0], end_bot[0]], [ray_origin[1], end_bot[1]], color=c_ink, lw=1.15, zorder=8)

    theta_pos = 0.5 * (end_top + end_bot) + np.array([-0.036, -0.040])
    ax.text(theta_pos[0], theta_pos[1], r"$\theta$", fontsize=15.0, color=c_ink, ha="center", va="center", zorder=9)

    # ------------------------------------------------------------------
    # 4. 上层/下层周期网格标注与精确贴边短引线
    # ------------------------------------------------------------------
    top_edge_pt = 0.80 * top_n + 0.20 * corners_top_scr[1]
    ax.annotate(
        "上层\n周期网格",
        xy=(top_edge_pt[0], top_edge_pt[1]),
        xytext=(0.240, 0.770),
        fontsize=12.0,
        color=c_ink,
        ha="center",
        va="center",
        linespacing=1.25,
        arrowprops=dict(arrowstyle="-", color=c_ink, lw=0.82, shrinkA=16, shrinkB=1),
        zorder=9,
    )

    bot_edge_pt = 0.45 * bot_bt + 0.55 * bot_br
    ax.annotate(
        "下层\n周期网格",
        xy=(bot_edge_pt[0], bot_edge_pt[1]),
        xytext=(0.895, 0.145),
        fontsize=12.0,
        color=c_ink,
        ha="center",
        va="center",
        linespacing=1.25,
        arrowprops=dict(arrowstyle="-", color=c_ink, lw=0.82, shrinkA=16, shrinkB=1),
        zorder=9,
    )

    # ------------------------------------------------------------------
    # 5. 右侧 3D 坐标轴小箭头 (x, y, z) — 与原图方位角严格一致
    # ------------------------------------------------------------------
    axis_o = np.array([1.025, 0.420])
    axis_len = 0.105
    axes_spec = [
        (np.array([0.78, -0.62]), r"$x$", (0.015, -0.014)),
        (np.array([0.76, 0.65]), r"$y$", (0.011, 0.019)),
        (np.array([-0.13, 0.99]), r"$z$", (-0.002, 0.025)),
    ]
    for vec, label, offset in axes_spec:
        u = vec / np.linalg.norm(vec)
        tip = axis_o + axis_len * u
        ax.add_patch(
            FancyArrowPatch(
                axis_o,
                tip,
                arrowstyle="-|>,head_length=5.0,head_width=2.8",
                color=c_ink,
                linewidth=1.15,
                mutation_scale=1.0,
                zorder=8,
            )
        )
        ax.text(tip[0] + offset[0], tip[1] + offset[1], label, fontsize=14.8, color=c_ink, ha="center", va="center", zorder=9)

    # ------------------------------------------------------------------
    # 6. 左上角子图标签与居中顶部标题
    # ------------------------------------------------------------------
    ax.text(0.112, 0.892, "c", fontsize=17.5, fontweight="bold", color=c_ink, ha="left", va="center")
    ax.text(0.605, 0.895, "莫尔超晶格干涉结构", fontsize=14.8, color=c_ink, ha="center", va="center")

    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
