"""d00058: 三维涡旋晶格拓扑与相位投影分布图 (1:1 复刻 lib1_03392_p03.png)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgb
import numpy as np

# 兼容导入 NewMathAgent 配色工具
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    get_palette = None

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """默认 100% 忠实原图深孔雀绿-碧青色阶；检测到环境变量时实时换色。"""
    default_pal = ["#07625B", "#228E85", "#848585", "#59BCB5", "#383A39", "#DCE0E0", "#B0B5B4", "#5B5C5B"]
    cmap_env = str(os.environ.get("NMA_FIG_CMAP") or "").strip()
    pal_env = str(os.environ.get("NMA_FIG_PALETTE") or "").strip()
    custom_env = str(os.environ.get("NMA_FIG_CUSTOM_COLORS") or "").strip()

    use_custom_pal = bool(pal_env or custom_env)
    if use_custom_pal and get_palette is not None:
        pal = list(get_palette("auto"))
    else:
        pal = default_pal

    if cmap_env:
        density_cmap = plt.get_cmap(cmap_env)
        cloud_rgb = np.array(density_cmap(0.76)[:3], dtype=np.float64)
        spec_rgb = np.clip(0.55 * np.array(density_cmap(0.95)[:3]) + 0.45, 0.0, 1.0)
        shadow_rgb = np.array(density_cmap(0.18)[:3], dtype=np.float64) * 0.55
        if use_custom_pal:
            p0 = np.array(to_rgb(pal[0]), dtype=np.float64)
            cloud_rgb = 0.65 * cloud_rgb + 0.35 * p0
    elif use_custom_pal:
        p0 = np.array(to_rgb(pal[0]), dtype=np.float64)
        p1 = np.array(to_rgb(pal[1 if len(pal) > 1 else 0]), dtype=np.float64)
        mid_hi = np.clip(0.55 * p1 + 0.45, 0.0, 1.0)
        dark_end = p0 * 0.72
        density_cmap = LinearSegmentedColormap.from_list(
            "nma_density_custom",
            [
                (0.00, "#000000"),
                (0.18, "#383A39"),
                (0.36, "#7A7B7B"),
                (0.53, "#E8ECEB"),
                (0.69, mid_hi),
                (0.84, p1),
                (1.00, dark_end),
            ],
        )
        cloud_rgb = p0
        spec_rgb = np.clip(0.52 * p1 + 0.48, 0.0, 1.0)
        shadow_rgb = p0 * 0.30
    else:
        # 1:1 复刻原图 Density 色条: 黑 -> 深灰 -> 灰 -> 亮白 -> 碧青 -> 孔雀绿 -> 深墨绿
        density_cmap = LinearSegmentedColormap.from_list(
            "orig_density",
            [
                (0.00, "#000000"),
                (0.17, "#333535"),
                (0.34, "#767878"),
                (0.51, "#EEF2F1"),
                (0.66, "#59BCB5"),
                (0.82, "#127D74"),
                (1.00, "#013F3A"),
            ],
        )
        cloud_rgb = np.array(to_rgb("#066059"), dtype=np.float64)
        spec_rgb = np.array(to_rgb("#8CD8D2"), dtype=np.float64)
        shadow_rgb = np.array(to_rgb("#012320"), dtype=np.float64)

    phase_cmap = LinearSegmentedColormap.from_list(
        "orig_phase",
        [(0.0, "#000000"), (0.5, "#848585"), (1.0, "#FFFFFF")],
    )
    return density_cmap, phase_cmap, cloud_rgb, spec_rgb, shadow_rgb


def _vortex_positions():
    """生成略带有机扰动的三角/阿布里科索夫涡旋晶格坐标 (x, y) 及杆长参数。"""
    rng = np.random.default_rng(17)
    pts = []
    # 5 行略微错落的六角晶格，匹配原图中约 18 根垂直涡旋柱
    rows = [
        (0.74, [-0.62, -0.06, 0.50]),
        (0.37, [-0.88, -0.34, 0.22, 0.76]),
        (0.00, [-1.08, -0.54, 0.00, 0.54, 1.02]),
        (-0.37, [-0.82, -0.26, 0.28, 0.80]),
        (-0.74, [-0.50, 0.06, 0.58]),
    ]
    for ry, xs in rows:
        for rx in xs:
            jx = rng.uniform(-0.065, 0.065)
            jy = rng.uniform(-0.055, 0.055)
            x0, y0 = rx + jx, ry + jy
            ang = -0.06
            xr = x0 * np.cos(ang) - y0 * np.sin(ang)
            yr = x0 * np.sin(ang) + y0 * np.cos(ang)
            # 前排略高、后排略矮，强化三维纵深感
            top_h = 0.86 + rng.uniform(-0.06, 0.09)
            bot_h = -0.78 + rng.uniform(-0.08, 0.06)
            pts.append((xr, yr, top_h, bot_h))
    return np.array(pts, dtype=np.float64)


def _eval_density_2d(X: np.ndarray, Y: np.ndarray, vortices: np.ndarray) -> np.ndarray:
    """计算中间平面归一化柱积分密度场 [0, 1]。"""
    r2_env = (X / 1.44) ** 2 + (Y / 1.18) ** 2
    env = np.exp(-1.08 * np.maximum(0.0, r2_env) ** 1.25)

    # 旋转坐标系下的中心双条纹亮脊 (忠实复刻原图中央两道青绿色亮带 + 高对比度白晕)
    ct, st = np.cos(-0.10), np.sin(-0.10)
    Xr = X * ct + Y * st
    Yr = -X * st + Y * ct

    ridge1 = np.exp(-((Xr + 0.04) / 0.68) ** 2 - ((Yr - 0.14) / 0.14) ** 2)
    ridge2 = np.exp(-((Xr - 0.02) / 0.64) ** 2 - ((Yr + 0.24) / 0.14) ** 2)
    ridge3 = 0.42 * np.exp(-((Xr + 0.08) / 0.85) ** 2 - ((Yr - 0.48) / 0.145) ** 2)
    gap = 1.0 - 0.44 * np.exp(-((Yr + 0.05) / 0.095) ** 2) * np.exp(-(Xr / 0.96) ** 2)

    ripples = (
        0.18 * np.sin(5.4 * Xr + 1.4 * Yr)
        + 0.14 * np.cos(8.0 * Yr - 2.3 * Xr + 0.6)
        + 0.10 * np.sin(10.8 * X + 8.0 * Y + 1.2)
        + 0.07 * np.cos(12.6 * X - 6.8 * Y)
    )

    rho = 0.145 + env * (0.42 + 0.66 * (ridge1 + 1.02 * ridge2 + ridge3) + ripples * 0.48) * gap

    # 在涡旋核处形成清晰暗洞 (与三维涡旋棒、相位奇点严格对齐)
    xi = 0.16
    hole_prod = np.ones_like(X)
    for vx, vy, _, _ in vortices:
        d2 = (X - vx) ** 2 + (Y - vy) ** 2
        hole_prod *= d2 / (d2 + xi ** 2) + 0.015
    center_boost = 0.56 * np.exp(-((Xr / 0.60) ** 2 + (Yr / 0.34) ** 2))
    rho = 0.14 + (rho - 0.14) * (0.18 + 0.82 * np.clip(hole_prod, 0.0, 1.0) + 0.24 * center_boost)

    bg_blend = np.clip((r2_env - 1.12) / 0.90, 0.0, 1.0)
    bg_blend = bg_blend * bg_blend * (3.0 - 2.0 * bg_blend)
    rho = rho * (1.0 - bg_blend) + 0.18 * bg_blend
    return np.clip(rho, 0.0, 1.0)


def _eval_phase_2d(X: np.ndarray, Y: np.ndarray, vortices: np.ndarray) -> np.ndarray:
    """计算底层圆盘内的涡旋叠加相位场 [-pi, pi]，外部为 0 (中灰)。"""
    r_norm = np.sqrt((X / 1.54) ** 2 + (Y / 1.50) ** 2)
    phase = np.zeros_like(X)
    swirl = 0.26 * np.sin(1.5 * X - 1.0 * Y) + 0.20 * np.cos(1.7 * Y + 0.8 * X)
    for vx, vy, _, _ in vortices:
        phase += np.arctan2(Y - vy, X - vx)
    phase += swirl + 0.55
    wrapped = (phase + np.pi) % (2.0 * np.pi) - np.pi
    norm_phase = (wrapped + np.pi) / (2.0 * np.pi)
    return np.where(r_norm <= 1.0, norm_phase, 0.5)


def _cloud_sdf(x: np.ndarray, y: np.ndarray, z: np.ndarray, vortices: np.ndarray) -> np.ndarray:
    """
    三维涡旋凝聚体等值面隐函数 (< 0 在内部, > 0 在外部)。
    强化垂直-斜向雕塑褶皱、饱满前缘团块与深凹槽，复刻原图珊瑚/玉石质感。
    """
    x_s = x / 1.38
    y_s = y / 1.08
    z_s = z / 0.57

    # 多频强起伏褶皱 (形成原图丰富的垂直沟壑与起伏脊线)
    lobe = (
        0.14 * np.sin(3.6 * x + 1.2 * y + 0.3) * np.cos(2.8 * y - 0.7)
        + 0.11 * np.cos(6.2 * x - 2.6 * y + 1.2 * z)
        + 0.09 * np.sin(8.8 * x + 3.4 * y - 2.4 * z)
        + 0.075 * np.cos(5.4 * y + 6.4 * z - 1.8 * x)
        + 0.055 * np.sin(12.2 * x - 5.2 * y + 4.1 * z)
        + 0.045 * np.cos(15.5 * x + 9.8 * y - 2.8 * z)
    )
    # 明显的斜向竖肋沟壑
    ribs = (
        0.105 * np.sin(10.5 * (x * 0.90 + y * 0.42) + 0.8 * np.sin(3.4 * y + 1.2 * z))
        + 0.065 * np.cos(14.8 * (x * 0.82 - y * 0.56) + 1.1 * z)
        + 0.055 * np.sin(9.0 * (x * 0.25 + y * 0.96) + 1.6 * z)
    )
    # 对竖肋取轻微绝对值锐化脊谷对比
    ribs -= 0.038 * np.abs(np.sin(6.8 * x + 2.4 * y))

    r = np.sqrt(x_s ** 2 + y_s ** 2 + z_s ** 2 + 1e-6)
    base_d = (r - 0.97) * 0.52

    flat_bot = np.where(z < -0.26, 0.18 * (-0.26 - z), 0.0)
    d = base_d + flat_bot - 0.46 * (lobe + ribs)

    # 前缘与两侧鼓出饱满块状体
    bulges = [
        (-0.90, -0.52, -0.06, 0.40),
        (-0.42, -0.68, -0.10, 0.39),
        (0.18, -0.60, -0.08, 0.41),
        (0.76, -0.44, -0.04, 0.37),
        (-1.12, 0.04, -0.05, 0.34),
        (1.06, 0.10, 0.02, 0.31),
        (0.62, 0.58, 0.06, 0.35),
        (-0.56, 0.60, 0.05, 0.35),
    ]
    for bx, by, bz, br in bulges:
        bd = np.sqrt((x - bx) ** 2 + (y - by) ** 2 + ((z - bz) * 1.12) ** 2 + 1e-6) - br
        k = 0.20
        h = np.maximum(k - np.abs(d - bd), 0.0) / k
        d = np.minimum(d, bd) - h * h * k * 0.25

    # 右侧孤立微液滴 (原图右侧标志性小青绿点)
    drop = np.sqrt((x - 1.66) ** 2 + ((y - 0.04) * 1.1) ** 2 + ((z + 0.14) * 1.35) ** 2) - 0.058
    d = np.minimum(d, drop)

    # 沿垂直涡旋杆挖出清晰孔道
    hole_k = 0.075
    for vx, vy, _, _ in vortices:
        rd = np.sqrt((x - vx) ** 2 + (y - vy) ** 2 + 1e-6) - 0.062
        h = np.maximum(hole_k - np.abs(d + rd), 0.0) / hole_k
        d = np.maximum(d, -rd) + h * h * hole_k * 0.25

    return d


def _intersect_vortex_rod(ro: np.ndarray, rd: np.ndarray, vx: float, vy: float, z_top: float, z_bot: float):
    """向量化计算射线与加粗双锥尖垂直涡旋棒的精确求交。"""
    ox = ro[..., 0] - vx
    oy = ro[..., 1] - vy
    oz = ro[..., 2]
    dx = rd[..., 0]
    dy = rd[..., 1]
    dz = rd[..., 2]

    r_cyl = 0.048
    z_c_top = z_top - 0.21
    z_c_bot = z_bot + 0.19

    best_t = np.full(ox.shape, 1e9, dtype=np.float64)
    best_nx = np.zeros_like(ox)
    best_ny = np.zeros_like(ox)
    best_nz = np.zeros_like(ox)

    a = dx * dx + dy * dy + 1e-12
    b = 2.0 * (ox * dx + oy * dy)
    c = ox * ox + oy * oy - r_cyl * r_cyl
    disc = b * b - 4.0 * a * c
    ok = disc >= 0.0
    sq = np.sqrt(np.maximum(disc, 0.0))
    for sign in (-1.0, 1.0):
        t = (-b + sign * sq) / (2.0 * a)
        zt = oz + t * dz
        valid = ok & (t > 0.01) & (zt >= z_c_bot) & (zt <= z_c_top) & (t < best_t)
        if np.any(valid):
            best_t[valid] = t[valid]
            inv_r = 1.0 / r_cyl
            best_nx[valid] = (ox[valid] + t[valid] * dx[valid]) * inv_r
            best_ny[valid] = (oy[valid] + t[valid] * dy[valid]) * inv_r
            best_nz[valid] = 0.0

    for z_apex, z_base in ((z_top, z_c_top), (z_bot, z_c_bot)):
        h = z_base - z_apex
        k2 = (r_cyl / h) ** 2
        oz_a = oz - z_apex
        ac = dx * dx + dy * dy - k2 * dz * dz
        bc = 2.0 * (ox * dx + oy * dy - k2 * oz_a * dz)
        cc = ox * ox + oy * oy - k2 * oz_a * oz_a
        disc_c = bc * bc - 4.0 * ac * cc
        ok_c = (disc_c >= 0.0) & (np.abs(ac) > 1e-10)
        sq_c = np.sqrt(np.maximum(disc_c, 0.0))
        z_lo, z_hi = min(z_apex, z_base), max(z_apex, z_base)
        for sign in (-1.0, 1.0):
            t = (-bc + sign * sq_c) / np.where(np.abs(ac) > 1e-10, 2.0 * ac, 1.0)
            zt = oz + t * dz
            valid = ok_c & (t > 0.01) & (zt >= z_lo) & (zt <= z_hi) & (t < best_t)
            if np.any(valid):
                best_t[valid] = t[valid]
                hx = ox[valid] + t[valid] * dx[valid]
                hy = oy[valid] + t[valid] * dy[valid]
                hz_a = oz_a[valid] + t[valid] * dz[valid]
                nz_v = -k2 * hz_a
                ln = np.sqrt(hx * hx + hy * hy + nz_v * nz_v + 1e-12)
                best_nx[valid] = hx / ln
                best_ny[valid] = hy / ln
                best_nz[valid] = nz_v / ln

    return best_t, best_nx, best_ny, best_nz


def _make_camera(yaw_deg: float = -15.5, elev_deg: float = 24.5, dist: float = 12.2):
    """负 yaw 使平行四边形左边缘呈 / 方向倾斜，1:1 匹配原图视角。"""
    yaw = np.deg2rad(yaw_deg)
    elev = np.deg2rad(elev_deg)
    cam_pos = dist * np.array(
        [-np.sin(yaw) * np.cos(elev), -np.cos(yaw) * np.cos(elev), np.sin(elev)],
        dtype=np.float64,
    )
    target = np.array([0.0, 0.0, 0.0], dtype=np.float64)
    fwd = target - cam_pos
    fwd /= np.linalg.norm(fwd)
    up_world = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    right = np.cross(fwd, up_world)
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    return cam_pos, fwd, right, up


def _project_plane_to_rgba(
    plane_z: float,
    half_ext_x: float,
    half_ext_y: float,
    eval_fn,
    cmap,
    cam_pos: np.ndarray,
    fwd: np.ndarray,
    right: np.ndarray,
    up: np.ndarray,
    u_grid: np.ndarray,
    v_grid: np.ndarray,
    focal: float,
) -> np.ndarray:
    """用同一相机光线精确投射水平平面 (z = plane_z) 并着色彩图，返回 RGBA 图像。"""
    rd = (
        fwd[None, None, :]
        + (u_grid[:, :, None] / focal) * right[None, None, :]
        + (v_grid[:, :, None] / focal) * up[None, None, :]
    )
    rd /= np.linalg.norm(rd, axis=-1, keepdims=True)
    denom = rd[..., 2]
    safe_denom = np.where(np.abs(denom) > 1e-6, denom, 1.0)
    t = np.where(np.abs(denom) > 1e-6, (plane_z - cam_pos[2]) / safe_denom, -1.0)
    hx = cam_pos[0] + t * rd[..., 0]
    hy = cam_pos[1] + t * rd[..., 1]

    inside = (t > 0.0) & (np.abs(hx) <= half_ext_x) & (np.abs(hy) <= half_ext_y)
    edge_d = np.minimum(half_ext_x - np.abs(hx), half_ext_y - np.abs(hy))
    alpha = np.where(t > 0.0, np.clip(edge_d / 0.022 + 0.5, 0.0, 1.0), 0.0)

    vals = np.zeros_like(hx)
    if np.any(inside):
        mask_eval = (t > 0.0) & (np.abs(hx) <= half_ext_x + 0.06) & (np.abs(hy) <= half_ext_y + 0.06)
        vals[mask_eval] = eval_fn(hx[mask_eval], hy[mask_eval])
    rgba = cmap(np.clip(vals, 0.0, 1.0))
    rgba[..., 3] = alpha
    return rgba


def _render_scene(
    vortices: np.ndarray,
    density_cmap,
    phase_cmap,
    cloud_rgb: np.ndarray,
    spec_rgb: np.ndarray,
    shadow_rgb: np.ndarray,
    width: int = 620,
    height: int = 640,
) -> np.ndarray:
    """将三维涡旋云团+垂直涡旋棒、密度投影面、相位投影面合成于同一张白底高清画布。"""
    canvas = np.ones((height, width, 4), dtype=np.float64)
    # 图像归一化坐标: 适度放大主体并左移，紧致贴合原图比例
    xs = np.linspace(-0.68, 1.38, width)
    ys = np.linspace(1.24, -1.16, height)
    uu, vv = np.meshgrid(xs, ys)

    focal = 2.68
    cam_pos, fwd, right, up = _make_camera(yaw_deg=-15.5, elev_deg=24.0, dist=12.4)

    # 1. 底层相位平面 (z = -2.56) — 与中层之间留出清爽白隙
    phase_rgba = _project_plane_to_rgba(
        plane_z=-2.56,
        half_ext_x=1.88,
        half_ext_y=1.74,
        eval_fn=lambda x, y: _eval_phase_2d(x, y, vortices),
        cmap=phase_cmap,
        cam_pos=cam_pos,
        fwd=fwd,
        right=right,
        up=up,
        u_grid=uu,
        v_grid=vv,
        focal=focal,
    )
    a = phase_rgba[..., 3:4]
    canvas[..., :3] = canvas[..., :3] * (1.0 - a) + phase_rgba[..., :3] * a

    # 2. 中间密度平面 (z = -0.22)
    dens_rgba = _project_plane_to_rgba(
        plane_z=-0.22,
        half_ext_x=1.88,
        half_ext_y=1.74,
        eval_fn=lambda x, y: _eval_density_2d(x, y, vortices),
        cmap=density_cmap,
        cam_pos=cam_pos,
        fwd=fwd,
        right=right,
        up=up,
        u_grid=uu,
        v_grid=vv,
        focal=focal,
    )
    a = dens_rgba[..., 3:4]
    canvas[..., :3] = canvas[..., :3] * (1.0 - a) + dens_rgba[..., :3] * a

    # 3. 顶层三维涡旋云团 + 垂直涡旋棒 (中心在 z = 1.78)
    cloud_z0 = 1.78
    row_top = 0
    row_bot = int(height * 0.56)
    uu_c = uu[row_top:row_bot, :]
    vv_c = vv[row_top:row_bot, :]

    rd = (
        fwd[None, None, :]
        + (uu_c[:, :, None] / focal) * right[None, None, :]
        + (vv_c[:, :, None] / focal) * up[None, None, :]
    )
    rd /= np.linalg.norm(rd, axis=-1, keepdims=True)

    ro_base = np.array([cam_pos[0], cam_pos[1], cam_pos[2] - cloud_z0], dtype=np.float64)
    ro = np.broadcast_to(ro_base, rd.shape)

    b_sph = np.sum(ro * rd, axis=-1)
    c_sph = np.sum(ro * ro, axis=-1) - 2.30 ** 2
    disc_sph = b_sph * b_sph - c_sph
    active = disc_sph > 0.0

    t_cloud = np.full(uu_c.shape, 1e9, dtype=np.float64)
    hit_cloud = np.zeros(uu_c.shape, dtype=bool)

    if np.any(active):
        sq_sph = np.sqrt(np.maximum(disc_sph[active], 0.0))
        t_start = np.maximum(0.5, -b_sph[active] - sq_sph)
        t_end = -b_sph[active] + sq_sph

        ro_a = ro[active]
        rd_a = rd[active]
        t_cur = t_start.copy()
        prev_d = _cloud_sdf(
            ro_a[:, 0] + t_cur * rd_a[:, 0],
            ro_a[:, 1] + t_cur * rd_a[:, 1],
            ro_a[:, 2] + t_cur * rd_a[:, 2],
            vortices,
        )
        t_prev = t_cur.copy()
        done = prev_d <= 0.0
        t_hit_a = np.where(done, t_cur, 1e9)

        n_steps = 104
        dt = (t_end - t_start) / n_steps
        for _ in range(n_steps):
            if np.all(done):
                break
            rem = ~done
            tn = t_cur[rem] + dt[rem]
            px = ro_a[rem, 0] + tn * rd_a[rem, 0]
            py = ro_a[rem, 1] + tn * rd_a[rem, 1]
            pz = ro_a[rem, 2] + tn * rd_a[rem, 2]
            dn = _cloud_sdf(px, py, pz, vortices)

            crossed = dn <= 0.0
            if np.any(crossed):
                rem_idx = np.flatnonzero(rem)[crossed]
                lo = t_prev[rem_idx].copy()
                hi = tn[crossed].copy()
                for _ in range(6):
                    mid = 0.5 * (lo + hi)
                    dm = _cloud_sdf(
                        ro_a[rem_idx, 0] + mid * rd_a[rem_idx, 0],
                        ro_a[rem_idx, 1] + mid * rd_a[rem_idx, 1],
                        ro_a[rem_idx, 2] + mid * rd_a[rem_idx, 2],
                        vortices,
                    )
                    in_m = dm <= 0.0
                    hi = np.where(in_m, mid, hi)
                    lo = np.where(in_m, lo, mid)
                t_hit_a[rem_idx] = 0.5 * (lo + hi)
                done[rem_idx] = True

            t_prev[rem] = tn
            t_cur[rem] = tn
            prev_d[rem] = dn

        t_cloud[active] = t_hit_a
        hit_cloud[active] = done

    # 精确解析求交所有垂直涡旋棒
    t_rod = np.full(uu_c.shape, 1e9, dtype=np.float64)
    rod_nx = np.zeros(uu_c.shape, dtype=np.float64)
    rod_ny = np.zeros(uu_c.shape, dtype=np.float64)
    rod_nz = np.zeros(uu_c.shape, dtype=np.float64)
    for vx, vy, zt, zb in vortices:
        tr, nx, ny, nz = _intersect_vortex_rod(ro, rd, vx, vy, zt, zb)
        upd = tr < t_rod
        if np.any(upd):
            t_rod[upd] = tr[upd]
            rod_nx[upd] = nx[upd]
            rod_ny[upd] = ny[upd]
            rod_nz[upd] = nz[upd]
    hit_rod = t_rod < 1e8

    show_rod = hit_rod & (~hit_cloud | (t_rod < t_cloud))
    show_cloud = hit_cloud & (~hit_rod | (t_cloud <= t_rod))

    L1 = np.array([-0.46, -0.56, 0.69], dtype=np.float64)
    L1 /= np.linalg.norm(L1)
    L2 = np.array([0.62, -0.18, -0.35], dtype=np.float64)
    L2 /= np.linalg.norm(L2)

    sub_rgb = canvas[row_top:row_bot, :, :3].copy()

    if np.any(show_cloud):
        tc = t_cloud[show_cloud]
        roc = ro[show_cloud]
        rdc = rd[show_cloud]
        px = roc[:, 0] + tc * rdc[:, 0]
        py = roc[:, 1] + tc * rdc[:, 1]
        pz = roc[:, 2] + tc * rdc[:, 2]

        eps = 0.010
        gx = _cloud_sdf(px + eps, py, pz, vortices) - _cloud_sdf(px - eps, py, pz, vortices)
        gy = _cloud_sdf(px, py + eps, pz, vortices) - _cloud_sdf(px, py - eps, pz, vortices)
        gz = _cloud_sdf(px, py, pz + eps, vortices) - _cloud_sdf(px, py, pz - eps, vortices)
        gn = np.sqrt(gx * gx + gy * gy + gz * gz + 1e-12)
        n = np.stack([gx / gn, gy / gn, gz / gn], axis=-1)

        # 更深的沟壑 AO，突出雕塑般的垂直褶皱感
        ao = 1.0
        for step, wt in ((0.055, 0.50), (0.14, 0.35), (0.28, 0.22)):
            d_ao = _cloud_sdf(px + step * n[:, 0], py + step * n[:, 1], pz + step * n[:, 2], vortices)
            ao -= wt * np.clip((step - d_ao) / step, 0.0, 1.0)
        ao = np.clip(ao, 0.16, 1.0)

        view = -rdc
        h1 = L1[None, :] + view
        h1 /= np.linalg.norm(h1, axis=-1, keepdims=True)
        diff1 = np.clip(np.sum(n * L1[None, :], axis=-1), 0.0, 1.0)
        diff2 = np.clip(np.sum(n * L2[None, :], axis=-1), 0.0, 1.0)
        spec = np.clip(np.sum(n * h1, axis=-1), 0.0, 1.0) ** 38.0
        rim = (1.0 - np.clip(np.sum(n * view, axis=-1), 0.0, 1.0)) ** 3.2

        z_tint = np.clip((pz + 0.55) / 1.10, 0.0, 1.0)
        base_col = shadow_rgb[None, :] * (1.0 - z_tint[:, None]) + cloud_rgb[None, :] * (0.48 + 0.90 * z_tint[:, None])

        col = (
            base_col * (0.24 + 0.95 * diff1[:, None] + 0.20 * diff2[:, None]) * (0.28 + 0.72 * ao[:, None])
            + spec_rgb[None, :] * (0.68 * spec[:, None] * (0.35 + 0.65 * ao[:, None]))
            + cloud_rgb[None, :] * (0.20 * rim[:, None])
        )
        sub_rgb[show_cloud] = np.clip(col ** 0.96, 0.0, 1.0)

    if np.any(show_rod):
        n_r = np.stack([rod_nx[show_rod], rod_ny[show_rod], rod_nz[show_rod]], axis=-1)
        view_r = -rd[show_rod]
        h_r = L1[None, :] + view_r
        h_r /= np.linalg.norm(h_r, axis=-1, keepdims=True)
        diff_r = np.clip(np.sum(n_r * L1[None, :], axis=-1), 0.0, 1.0)
        spec_r = np.clip(np.sum(n_r * h_r, axis=-1), 0.0, 1.0) ** 22.0
        rod_col = (0.07 + 0.19 * diff_r + 0.24 * spec_r)[:, None] * np.array([[0.96, 0.98, 0.98]])
        sub_rgb[show_rod] = np.clip(rod_col, 0.0, 1.0)

    canvas[row_top:row_bot, :, :3] = sub_rgb
    return np.clip(canvas[..., :3], 0.0, 1.0)


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00058.png")
    density_cmap, phase_cmap, cloud_rgb, spec_rgb, shadow_rgb = _resolve_colors()
    vortices = _vortex_positions()

    img = _render_scene(
        vortices, density_cmap, phase_cmap, cloud_rgb, spec_rgb, shadow_rgb,
        width=620, height=640,
    )

    fig = plt.figure(figsize=(5.0, 5.07), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.imshow(img, extent=[0.0, 1.0, 0.0, 1.0], origin="upper", interpolation="lanczos", aspect="auto")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # 顶部标题 (紧贴三维涡旋棒上方，忠实原图布局比例)
    fig.text(
        0.135, 0.896,
        r"(3)   $\Omega > \Omega_{\mathrm{c}}^*$",
        fontsize=15.0, color="#111111", va="center", ha="left",
    )
    fig.text(
        0.445, 0.897,
        "三维涡旋晶格",
        fontsize=13.0, color="#262928", va="center", ha="left",
    )

    # 中层密度色条 (与中间平面精确对齐，留出干净白隙)
    cb_d_ax = fig.add_axes([0.752, 0.405, 0.032, 0.190])
    grad_d = np.linspace(0.0, 1.0, 256)[:, None]
    cb_d_ax.imshow(grad_d, aspect="auto", cmap=density_cmap, origin="lower", extent=[0, 1, 0, 1])
    cb_d_ax.set_xticks([])
    cb_d_ax.set_yticks([])
    for sp in cb_d_ax.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor("#111111")
        sp.set_linewidth(1.35)
    fig.text(0.802, 0.593, "1", fontsize=14.0, color="#111111", va="center", ha="left")
    fig.text(0.802, 0.407, "0", fontsize=14.0, color="#111111", va="center", ha="left")
    fig.text(0.884, 0.500, "密度", fontsize=14.5, color="#111111", va="center", ha="center", rotation=90)

    # 底层相位色条 (与底层平面精确对齐)
    cb_p_ax = fig.add_axes([0.752, 0.105, 0.032, 0.190])
    grad_p = np.linspace(0.0, 1.0, 256)[:, None]
    cb_p_ax.imshow(grad_p, aspect="auto", cmap=phase_cmap, origin="lower", extent=[0, 1, -np.pi, np.pi])
    cb_p_ax.set_xticks([])
    cb_p_ax.set_yticks([])
    for sp in cb_p_ax.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor("#111111")
        sp.set_linewidth(1.35)
    fig.text(0.802, 0.293, r"$\pi$", fontsize=14.5, color="#111111", va="center", ha="left")
    fig.text(0.802, 0.107, r"$-\pi$", fontsize=14.5, color="#111111", va="center", ha="left")
    fig.text(0.884, 0.200, "相位", fontsize=14.5, color="#111111", va="center", ha="center", rotation=90)

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
