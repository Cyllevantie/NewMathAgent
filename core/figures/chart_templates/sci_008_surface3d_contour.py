"""1:1 复刻模板 d00008 — 周期势能曲面结构与多状态演化响应曲线面板 (Nature 风格).

参考版式: 竖版三面板 (a: 3D 多层势阱与八向光束示意, b: 2D 准周期晶格势能等值线热图,
c: 四状态一维周期势能与局域/扩展波包响应曲线)。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.gridspec as gridspec
import numpy as np
from scipy.signal import find_peaks

# ── NewMathAgent 调色板钩子 ──────────────────────────────────────────────
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:  # pragma: no cover
    def get_palette(name: str = "auto"):
        return ("#4C88B6", "#477193", "#7FB0D0", "#2D547C", "#FEE5E5", "#949697")

# ── 中文字体与数学排版 ────────────────────────────────────────────────────
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["font.size"] = 9.5

# 原图精确采样主色 (d00008)
_ORIG_PALETTE = [
    "#4C88B6",  # 主冰蓝 / 波包曲线 / 光束中调
    "#2D547C",  # 深海蓝 / 势阱暗部 / 光束阴影
    "#7FB0D0",  # 亮冰蓝 / 光束高光 / 浅势区
    "#477193",  # 钢青蓝
    "#FEE5E5",  # 浅粉能量带 (μ band)
    "#949697",  # 灰势能曲线
]


def _resolve_theme():
    """默认 100% 忠实原图配色; 当 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP 存在时实时换色."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP"))

    if has_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.append(_ORIG_PALETTE[len(pal)])
        primary = pal[0]
        rgb_p = np.array(mcolors.to_rgb(primary))
        dark = mcolors.to_hex(np.clip(rgb_p * 0.48, 0, 1))
        light = mcolors.to_hex(np.clip(rgb_p * 0.50 + 0.50, 0, 1))
        rgb_s = np.array(mcolors.to_rgb(pal[1] if len(pal) > 1 else primary))
        band = mcolors.to_hex(np.clip(rgb_s * 0.16 + 0.84, 0, 1))
        colors = {
            "primary": primary,
            "dark": dark,
            "light": light,
            "mid": pal[3] if len(pal) > 3 else primary,
            "band": band,
            "gray": "#B2B4B7",
        }
    else:
        colors = {
            "primary": "#1A72B8",
            "dark": "#154A7C",
            "light": "#6DB5E3",
            "mid": "#3886C4",
            "band": "#FEE4E4",
            "gray": "#B4B6B9",
        }

    if has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    else:
        cmap = mcolors.LinearSegmentedColormap.from_list(
            "lattice_ice_blue",
            [
                (0.00, "#08306B"),
                (0.16, "#174A7E"),
                (0.35, "#31699B"),
                (0.55, "#4E8AB8"),
                (0.75, "#83B4D4"),
                (0.89, "#CBE2F0"),
                (1.00, "#FFFFFF"),
            ],
        )
    return colors, cmap


# ═══════════════════════════════════════════════════════════════════════════
# Panel (a): 纯 NumPy 向量化正交光线投射 3D 多层圆盘 + 半透明平面 + 十向激光束
# ═══════════════════════════════════════════════════════════════════════════
def _make_camera():
    """与原图匹配的俯视斜轴测正交相机 (+z 竖直向上, +x 左下, +y 右下)."""
    elev = np.deg2rad(33.5)
    azim = np.deg2rad(32.0)
    vf = np.array([
        np.cos(elev) * np.cos(azim),
        np.cos(elev) * np.sin(azim),
        np.sin(elev),
    ], dtype=np.float64)
    vf /= np.linalg.norm(vf)
    world_up = np.array([0.0, 0.0, 1.0])
    right = np.cross(world_up, vf)
    right /= np.linalg.norm(right)
    up = np.cross(vf, right)
    up /= np.linalg.norm(up)
    ray_d = -vf
    return right, up, ray_d


def _ray_cylinder_cap(ro, rd, center, axis, radius, half_len):
    """光线与有限高封闭圆柱相交."""
    ax = axis / np.linalg.norm(axis)
    oc = ro - center
    rd_a = float(np.dot(rd, ax))
    rd_p = rd - rd_a * ax
    a = float(np.dot(rd_p, rd_p))

    oc_a = oc @ ax
    oc_p = oc - oc_a[:, None] * ax[None, :]

    N = ro.shape[0]
    t_best = np.full(N, np.inf, dtype=np.float64)
    n_best = np.zeros((N, 3), dtype=np.float64)

    if a > 1e-12:
        b = 2.0 * (oc_p @ rd_p)
        c = np.sum(oc_p * oc_p, axis=1) - radius * radius
        disc = b * b - 4.0 * a * c
        valid = disc >= 0.0
        if np.any(valid):
            sd = np.sqrt(np.maximum(disc[valid], 0.0))
            for sign in (-1.0, 1.0):
                t = (-b[valid] + sign * sd) / (2.0 * a)
                h = oc_a[valid] + t * rd_a
                ok = (t > -1e4) & (np.abs(h) <= half_len)
                if np.any(ok):
                    idx = np.flatnonzero(valid)[ok]
                    t_ok = t[ok]
                    upd = t_ok < t_best[idx]
                    if np.any(upd):
                        ii = idx[upd]
                        tt = t_ok[upd]
                        t_best[ii] = tt
                        p_p = oc_p[ii] + tt[:, None] * rd_p[None, :]
                        nn = p_p / (np.linalg.norm(p_p, axis=1, keepdims=True) + 1e-12)
                        n_best[ii] = nn

    if abs(rd_a) > 1e-10:
        for cap_s in (-1.0, 1.0):
            t = (cap_s * half_len - oc_a) / rd_a
            p_p = oc_p + t[:, None] * rd_p[None, :]
            r2 = np.sum(p_p * p_p, axis=1)
            ok = (r2 <= radius * radius) & (t < t_best)
            if np.any(ok):
                t_best[ok] = t[ok]
                n_best[ok] = cap_s * ax

    return t_best, n_best


def _ray_disc_bevel(ro, rd, z_center, radius, half_h):
    """柔和圆润倒角扁圆盘."""
    ax = np.array([0.0, 0.0, 1.0])
    t_cyl, n_cyl = _ray_cylinder_cap(ro, rd, np.array([0.0, 0.0, z_center]), ax, radius, half_h)
    hit = np.isfinite(t_cyl)
    if np.any(hit):
        p = ro[hit] + t_cyl[hit, None] * rd[None, :]
        dz = (p[:, 2] - z_center) / max(half_h, 1e-6)
        side = np.abs(n_cyl[hit, 2]) < 0.5
        if np.any(side):
            idx = np.flatnonzero(hit)[side]
            nn = n_cyl[idx].copy()
            # 轻柔斜率使每层圆盘拥有丝缎般的圆弧反光而非生硬暗带
            slope = np.clip(dz[side], -1.0, 1.0) * 0.42
            nn[:, 2] += slope
            nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-12
            n_cyl[idx] = nn
    return t_cyl, n_cyl


def _ray_cone(ro, rd, apex, axis_dir, length, radius):
    """光线与封闭圆锥相交 (axis_dir 从 apex 指向底面)."""
    ax = axis_dir / np.linalg.norm(axis_dir)
    N = ro.shape[0]
    t_best = np.full(N, np.inf, dtype=np.float64)
    n_best = np.zeros((N, 3), dtype=np.float64)

    k = radius / max(length, 1e-8)
    k2 = k * k
    oc = ro - apex
    rd_a = float(np.dot(rd, ax))
    rd_p = rd - rd_a * ax
    oc_a = oc @ ax
    oc_p = oc - oc_a[:, None] * ax[None, :]

    a = float(np.dot(rd_p, rd_p)) - k2 * rd_a * rd_a
    b = 2.0 * (oc_p @ rd_p - k2 * oc_a * rd_a)
    c = np.sum(oc_p * oc_p, axis=1) - k2 * oc_a * oc_a

    if abs(a) > 1e-12:
        disc = b * b - 4.0 * a * c
        valid = disc >= 0.0
        if np.any(valid):
            sd = np.sqrt(np.maximum(disc[valid], 0.0))
            for sign in (-1.0, 1.0):
                t = (-b[valid] + sign * sd) / (2.0 * a)
                h = oc_a[valid] + t * rd_a
                ok = (h >= 0.0) & (h <= length)
                if np.any(ok):
                    idx = np.flatnonzero(valid)[ok]
                    t_ok = t[ok]
                    upd = t_ok < t_best[idx]
                    if np.any(upd):
                        ii = idx[upd]
                        tt = t_ok[upd]
                        hh = h[ok][upd]
                        t_best[ii] = tt
                        p_p = oc_p[ii] + tt[:, None] * rd_p[None, :]
                        nn = p_p - (k2 * hh)[:, None] * ax[None, :]
                        nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-12
                        n_best[ii] = nn
    else:
        valid = np.abs(b) > 1e-12
        if np.any(valid):
            t = -c[valid] / b[valid]
            h = oc_a[valid] + t * rd_a
            ok = (h >= 0.0) & (h <= length)
            if np.any(ok):
                idx = np.flatnonzero(valid)[ok]
                t_best[idx] = t[ok]
                hh = h[ok]
                p_p = oc_p[idx] + t[ok, None] * rd_p[None, :]
                nn = p_p - (k2 * hh)[:, None] * ax[None, :]
                nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-12
                n_best[idx] = nn

    if abs(rd_a) > 1e-10:
        t = (length - oc_a) / rd_a
        p_p = oc_p + t[:, None] * rd_p[None, :]
        ok = (np.sum(p_p * p_p, axis=1) <= radius * radius) & (t < t_best)
        if np.any(ok):
            t_best[ok] = t[ok]
            n_best[ok] = ax

    return t_best, n_best


def _ray_cylinder_segment(ro, rd, p0, p1, radius):
    d = p1 - p0
    L = float(np.linalg.norm(d))
    ax = d / L
    mid = 0.5 * (p0 + p1)
    return _ray_cylinder_cap(ro, rd, mid, ax, radius, 0.5 * L)


def _shade_phong(normal, base_rgb, spec_color, shininess=30.0, ambient=0.48,
                 diff1=0.46, diff2=0.22, spec_str=0.40, light1=None, light2=None, view_dir=None):
    flip = (normal @ view_dir) < 0
    n = normal.copy()
    n[flip] = -n[flip]

    nd1 = np.maximum(0.0, n @ light1)
    nd2 = np.maximum(0.0, n @ light2)
    h1 = light1 + view_dir
    h1 /= np.linalg.norm(h1)
    sp1 = np.power(np.maximum(0.0, n @ h1), shininess)

    col = (
        base_rgb[None, :] * (ambient + diff1 * nd1[:, None] + diff2 * nd2[:, None])
        + spec_color[None, :] * (spec_str * sp1[:, None])
    )
    return np.clip(col, 0.0, 1.0)


def _render_panel_a_image(colors: dict[str, str], res: int = 760) -> tuple[np.ndarray, dict[str, tuple[float, float]]]:
    """渲染高保真 3D 光学多层圆盘 + 浅灰半透明水平平面 + 十向钴蓝激光束."""
    right, up, ray_d = _make_camera()
    view_dir = -ray_d

    # 收紧视野使主体饱满占据 Panel a 且四角/底部箭头零裁切
    half_span = 2.42
    xs = np.linspace(-half_span, half_span, res)
    ys = np.linspace(half_span, -half_span, res)
    uu, vv = np.meshgrid(xs, ys)
    u_flat = uu.ravel()
    v_flat = vv.ravel()
    N = u_flat.size

    D = 12.0
    ro = u_flat[:, None] * right[None, :] + v_flat[:, None] * up[None, :] + D * view_dir[None, :]

    # 更明快通透的钴蓝/蔚蓝色阶 (对齐原图明亮蓝箭头)
    rgb_mid = np.array(mcolors.to_rgb(colors["primary"]))
    rgb_dark = np.array(mcolors.to_rgb(colors["dark"]))
    rgb_light = np.array(mcolors.to_rgb(colors["light"]))
    beam_base = 0.72 * rgb_mid + 0.28 * rgb_dark
    beam_spec = np.clip(0.65 * rgb_light + 0.35, 0.0, 1.0)

    l1 = -0.40 * right + 0.58 * up + 0.71 * view_dir
    l1 /= np.linalg.norm(l1)
    l2 = 0.76 * right + 0.28 * up + 0.59 * view_dir
    l2 /= np.linalg.norm(l2)

    t_opa = np.full(N, np.inf, dtype=np.float64)
    col_opa = np.ones((N, 3), dtype=np.float64)
    has_opa = np.zeros(N, dtype=bool)

    def composite_opaque(t_hit, shaded_rgb):
        nonlocal t_opa, col_opa, has_opa
        upd = t_hit < t_opa
        if np.any(upd):
            t_opa[upd] = t_hit[upd]
            col_opa[upd] = shaded_rgb[upd]
            has_opa[upd] = True

    # 1) 4 层柔和哑光浅灰圆盘 (顶部圆盘明亮，侧面柔灰渐变，细白亮缝)
    disc_r = 0.84
    disc_h = 0.140
    z_centers = [-0.56, -0.28, 0.00, 0.28, 0.56]
    disc_base = np.array([0.82, 0.825, 0.83])
    disc_spec = np.array([0.96, 0.965, 0.97])
    for idx_d, zc in enumerate(z_centers):
        t_d, n_d = _ray_disc_bevel(ro, ray_d, zc, disc_r, disc_h)
        hit = np.isfinite(t_d)
        if np.any(hit):
            sh = _shade_phong(
                n_d[hit], disc_base, disc_spec,
                shininess=14.0, ambient=0.68, diff1=0.26, diff2=0.12, spec_str=0.12,
                light1=l1, light2=l2, view_dir=view_dir,
            )
            p_hit = ro[hit] + t_d[hit, None] * ray_d[None, :]
            dz_local = (p_hit[:, 2] - zc) / disc_h
            rim = np.exp(-np.power((dz_local - 0.85) / 0.18, 2.0)) * (np.abs(n_d[hit, 2]) < 0.72)
            seam = np.exp(-np.power((dz_local + 0.82) / 0.15, 2.0)) * (np.abs(n_d[hit, 2]) < 0.72)
            top_cap = (n_d[hit, 2] > 0.85)
            sh = np.where(top_cap[:, None], np.clip(sh * 1.02, 0, 0.93), sh)
            sh = np.clip(sh + rim[:, None] * 0.18 - seam[:, None] * 0.055, 0.0, 0.98)
            t_full = np.full(N, np.inf)
            col_full = np.ones((N, 3))
            t_full[hit] = t_d[hit]
            col_full[hit] = sh
            composite_opaque(t_full, col_full)

    # 2) 三条细暗灰坐标轴 x, y, z
    axis_col = np.array([0.28, 0.30, 0.34])
    axes_defs = [
        (np.array([-2.12, 0.0, 0.0]), np.array([2.12, 0.0, 0.0])),
        (np.array([0.0, -2.12, 0.0]), np.array([0.0, 2.12, 0.0])),
        (np.array([0.0, 0.0, -1.95]), np.array([0.0, 0.0, 1.98])),
    ]
    for p0, p1 in axes_defs:
        t_a, _ = _ray_cylinder_segment(ro, ray_d, p0, p1, 0.0115)
        hit = np.isfinite(t_a)
        if np.any(hit):
            col_full = np.ones((N, 3))
            col_full[hit] = axis_col
            composite_opaque(t_a, col_full)

    # 3) 上下两束大型竖直激光束箭头 (锥尖 + 阶梯领口 + 粗蓝柱柄)
    def add_vertical_arrow(sign_z: float):
        ax_out = np.array([0.0, 0.0, sign_z])
        tip_z = sign_z * 0.78
        cone_len = 0.44
        cone_r = 0.265
        t_c, n_c = _ray_cone(ro, ray_d, np.array([0.0, 0.0, tip_z]), ax_out, cone_len, cone_r)
        hit = np.isfinite(t_c)
        if np.any(hit):
            sh = _shade_phong(n_c[hit], beam_base, beam_spec, shininess=28.0,
                              ambient=0.48, diff1=0.46, diff2=0.22, spec_str=0.42,
                              light1=l1, light2=l2, view_dir=view_dir)
            cf = np.ones((N, 3)); cf[hit] = sh
            composite_opaque(t_c, cf)
        shaft_mid = np.array([0.0, 0.0, tip_z + sign_z * (cone_len + 0.25)])
        t_s, n_s = _ray_cylinder_cap(ro, ray_d, shaft_mid, np.array([0.0, 0.0, 1.0]), 0.145, 0.27)
        hit = np.isfinite(t_s)
        if np.any(hit):
            sh = _shade_phong(n_s[hit], beam_base, beam_spec, shininess=28.0,
                              ambient=0.48, diff1=0.46, diff2=0.22, spec_str=0.42,
                              light1=l1, light2=l2, view_dir=view_dir)
            cf = np.ones((N, 3)); cf[hit] = sh
            composite_opaque(t_s, cf)
        # 领口小阶梯环
        collar_mid = np.array([0.0, 0.0, tip_z + sign_z * 0.24])
        t_k, n_k = _ray_cylinder_cap(ro, ray_d, collar_mid, np.array([0.0, 0.0, 1.0]), 0.21, 0.055)
        hit = np.isfinite(t_k)
        if np.any(hit):
            sh = _shade_phong(n_k[hit], beam_base, beam_spec, shininess=28.0,
                              ambient=0.48, diff1=0.46, diff2=0.22, spec_str=0.42,
                              light1=l1, light2=l2, view_dir=view_dir)
            cf = np.ones((N, 3)); cf[hit] = sh
            composite_opaque(t_k, cf)

    add_vertical_arrow(+1.0)
    add_vertical_arrow(-1.0)

    # 4) 水平面八向激光束 (尺寸更修长醒目，与原图 8 束箭头比例一致)
    for k in range(8):
        ang = k * (np.pi / 4.0)
        radial = np.array([np.cos(ang), np.sin(ang), 0.0])
        is_cardinal = (k % 2 == 0)
        r_tip = 1.08 if is_cardinal else 1.16
        cone_len = 0.30 if is_cardinal else 0.25
        cone_r = 0.135 if is_cardinal else 0.105
        shaft_r = 0.068 if is_cardinal else 0.052
        shaft_len = 0.44 if is_cardinal else 0.33

        apex = radial * r_tip
        t_c, n_c = _ray_cone(ro, ray_d, apex, radial, cone_len, cone_r)
        hit = np.isfinite(t_c)
        if np.any(hit):
            sh = _shade_phong(n_c[hit], beam_base, beam_spec, shininess=30.0,
                              ambient=0.46, diff1=0.48, diff2=0.24, spec_str=0.44,
                              light1=l1, light2=l2, view_dir=view_dir)
            cf = np.ones((N, 3)); cf[hit] = sh
            composite_opaque(t_c, cf)

        shaft_mid = radial * (r_tip + cone_len + 0.5 * shaft_len - 0.02)
        t_s, n_s = _ray_cylinder_cap(ro, ray_d, shaft_mid, radial, shaft_r, 0.5 * shaft_len)
        hit = np.isfinite(t_s)
        if np.any(hit):
            sh = _shade_phong(n_s[hit], beam_base, beam_spec, shininess=30.0,
                              ambient=0.46, diff1=0.48, diff2=0.24, spec_str=0.44,
                              light1=l1, light2=l2, view_dir=view_dir)
            cf = np.ones((N, 3)); cf[hit] = sh
            composite_opaque(t_s, cf)

    # 5) 水平半透明浅灰菱形底面 (更柔和干净的磨砂浅灰，不遮蔽圆盘层次)
    plane_z = -0.02
    plane_half = 1.84
    plane_col = np.array([0.92, 0.925, 0.93])
    plane_alpha = 0.28

    final_rgb = col_opa.copy()
    if abs(ray_d[2]) > 1e-10:
        t_pl = (plane_z - ro[:, 2]) / ray_d[2]
        p_pl = ro + t_pl[:, None] * ray_d[None, :]
        in_pl = (np.abs(p_pl[:, 0]) <= plane_half) & (np.abs(p_pl[:, 1]) <= plane_half)
        in_front = in_pl & (t_pl < t_opa)
        bg_pl = in_front & (~has_opa)
        fg_pl = in_front & has_opa
        final_rgb[bg_pl] = plane_col
        final_rgb[fg_pl] = (1.0 - plane_alpha) * final_rgb[fg_pl] + plane_alpha * plane_col

    img = (np.clip(final_rgb, 0.0, 1.0).reshape(res, res, 3) * 255).astype(np.uint8)

    def proj(pt):
        return (float(np.dot(pt, right)), float(np.dot(pt, up)))

    anchors = {
        "x": proj(np.array([2.26, 0.0, 0.0])),
        "y": proj(np.array([0.0, 2.26, 0.0])),
        "z": proj(np.array([0.0, 0.0, 2.12])),
    }
    return img, anchors


# ═══════════════════════════════════════════════════════════════════════════
# Panel (b): 2D 八重准周期晶格势能面 V(r)
# ═══════════════════════════════════════════════════════════════════════════
def _compute_2d_quasicrystal(n: int = 480):
    x = np.linspace(-2.0, 2.0, n)
    y = np.linspace(-2.0, 2.0, n)
    X, Y = np.meshgrid(x, y)

    # 提高波数使 [-2, 2] 空间内呈现更丰富的 4~5 层准周期亮点与深蓝势阱 (贴近原图密度)
    k = 1.62 * np.pi
    angles = np.array([0.0, np.pi / 4.0, np.pi / 2.0, 3.0 * np.pi / 4.0])
    phases = np.array([0.28, 0.72, -0.35, 0.52])
    V = np.zeros_like(X)
    for ang, ph in zip(angles, phases):
        V += np.cos(k * (X * np.cos(ang) + Y * np.sin(ang)) + ph) ** 2
    V = 4.0 * (V - V.min()) / (V.max() - V.min() + 1e-12)
    return X, Y, V


# ═══════════════════════════════════════════════════════════════════════════
# Panel (c): 1D 准周期势能曲线 + 4 种局域/耦合/扩展态波包
# ═══════════════════════════════════════════════════════════════════════════
def _build_1d_potential_and_states():
    x = np.linspace(0.0, 16.5, 1600)
    raw = (
        0.52 * np.cos(2.0 * np.pi * x + 0.15)
        + 0.34 * np.cos(2.0 * np.pi * 0.72 * x - 0.55)
        + 0.16 * np.cos(2.0 * np.pi * 1.44 * x + 1.05)
    )
    V = 0.02 + 0.86 * (raw - raw.min()) / (raw.max() - raw.min())

    troughs, _ = find_peaks(-V, distance=45, prominence=0.05)

    def gaussian_state(idx_list, amp_list, width_list, window=None):
        y = np.zeros_like(x)
        for ti, amp, w in zip(idx_list, amp_list, width_list):
            xc = x[ti]
            y += amp * np.exp(-0.5 * ((x - xc) / w) ** 2)
        if window is not None:
            y = np.where(window, y, np.nan)
        return y

    mid_candidates = [i for i in troughs if 9.0 <= x[i] <= 12.2]
    i_deep = min(mid_candidates, key=lambda idx: V[idx])
    x_deep = x[i_deep]
    left_c1 = min([i for i in troughs if 2.0 <= x[i] <= 4.2], key=lambda idx: V[idx])
    left_c2 = min([i for i in troughs if 4.6 <= x[i] <= 6.8], key=lambda idx: V[idx])

    # 1) 局域态 (AI): 单个高耸尖锐的局域波包 (高出灰势能峰 ~30%)
    c1_win = np.abs(x - x_deep) <= 0.85
    y_ai = gaussian_state([i_deep], [1.22], [0.095], window=c1_win)

    # 2) 弱耦合态 (BG1): 3 个孤立尖峰 + 极薄能量带
    c2_win = (
        (np.abs(x - x[left_c1]) <= 0.72)
        | (np.abs(x - x[left_c2]) <= 0.72)
        | (np.abs(x - x_deep) <= 0.86)
    )
    y_bg1 = gaussian_state(
        [left_c1, left_c2, i_deep],
        [0.74, 0.56, 1.04],
        [0.100, 0.105, 0.102],
        window=c2_win,
    )

    # 3) 多峰耦合态 (BG2): 5 组圆润相连的跨势垒耦合波包团簇 (内部柔和隧穿不归零)
    y_bg2 = np.full_like(x, np.nan)
    cluster_defs = [
        # (a, b, 中心峰位置偏移权重, 峰值缩放)
        (0.05, 3.65, 0.62, 0.54),
        (4.15, 7.15, 0.56, 0.48),
        (7.45, 9.55, 0.50, 0.40),
        (9.85, 12.10, 0.50, 0.82),
        (12.50, 15.20, 0.48, 0.44),
    ]
    for a, b, center_frac, peak_scale in cluster_defs:
        mask = (x >= a) & (x <= b)
        sub_troughs = [i for i in troughs if a + 0.15 <= x[i] <= b - 0.15]
        if not sub_troughs:
            continue
        x_center = a + center_frac * (b - a)
        span_c = 0.5 * (b - a)
        # 柔和的团簇公共底座 (模拟势垒间隧穿耦合密度)
        base_env = np.exp(-0.5 * ((x - x_center) / (0.58 * span_c)) ** 2)
        yc = (0.14 * peak_scale + 0.06) * base_env
        for ti in sub_troughs:
            dist = abs(x[ti] - x_center) / max(span_c, 1e-6)
            amp = peak_scale * (0.42 + 0.62 * np.exp(-1.5 * dist * dist))
            if ti == i_deep:
                amp = 0.84
            # 较宽高斯使相邻峰自然连贯平滑
            yc += amp * 0.82 * np.exp(-0.5 * ((x - x[ti]) / 0.225) ** 2)
        # 两端平滑归零
        edge_env = np.clip(np.minimum((x - a) / 0.42, (b - x) / 0.42), 0.0, 1.0)
        edge_env = edge_env * edge_env * (3.0 - 2.0 * edge_env)
        y_bg2[mask] = yc[mask] * edge_env[mask]

    # 4) 全局扩展态 (SF): 全宽平稳连续振荡波函数 (清晰高于零点，贴近原图超流波动)
    v_norm = (V - V.min()) / (V.max() - V.min())
    y_sf = 0.14 + 0.46 * np.power(1.0 - v_norm, 0.96) + 0.03 * np.cos(2.0 * np.pi * 0.28 * x)

    return x, V, [y_ai, y_bg1, y_bg2, y_sf]


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00008.png")
    colors, cmap = _resolve_theme()

    # 严格贴合原图纵横比: 1061 x 1469 (ar = 0.722)
    fig = plt.figure(figsize=(7.22, 10.0), dpi=240, facecolor="#FFFFFF")

    # 顶行 (a, b) 占 ~33.5% 高度; 底行 (c 四层) 占 ~64.5% 高度
    gs = gridspec.GridSpec(
        2, 1,
        figure=fig,
        height_ratios=[3.30, 6.40],
        hspace=0.075,
        left=0.028, right=0.962, top=0.956, bottom=0.022,
    )

    # ── 顶行: Panel a (左) + Panel b (右) ─────────────────────────────────
    gs_top = gridspec.GridSpecFromSubplotSpec(1, 2, subplot_spec=gs[0], width_ratios=[1.05, 1.05], wspace=0.14)

    # Panel a: 3D 多层圆盘 + 八向激光束
    ax_a = fig.add_subplot(gs_top[0])
    img_a, anchors = _render_panel_a_image(colors, res=760)
    span = 2.42
    ax_a.imshow(img_a, extent=(-span, span, -span, span), origin="upper", interpolation="bicubic")
    ax_a.set_xlim(-span, span)
    ax_a.set_ylim(-span, span)
    ax_a.set_aspect("equal")
    ax_a.axis("off")

    ax_a.text(anchors["x"][0] - 0.09, anchors["x"][1] - 0.07, r"$x$", fontsize=12.0, color="#1D2227",
              ha="center", va="center")
    ax_a.text(anchors["y"][0] + 0.07, anchors["y"][1] - 0.11, r"$y$", fontsize=12.0, color="#1D2227",
              ha="center", va="center")
    ax_a.text(anchors["z"][0], anchors["z"][1] + 0.11, r"$z$", fontsize=12.0, color="#1D2227",
              ha="center", va="center")

    # Panel b: 2D 准周期势能等值线热图
    gs_b = gridspec.GridSpecFromSubplotSpec(1, 2, subplot_spec=gs_top[1], width_ratios=[1.0, 0.055], wspace=0.045)
    ax_b = fig.add_subplot(gs_b[0])
    cax_b = fig.add_subplot(gs_b[1])

    X, Y, V2d = _compute_2d_quasicrystal(480)
    im = ax_b.imshow(
        V2d,
        extent=(-2.0, 2.0, -2.0, 2.0),
        origin="lower",
        cmap=cmap,
        vmin=0.0,
        vmax=4.0,
        interpolation="bicubic",
    )
    ax_b.contour(
        X, Y, V2d,
        levels=[0.32, 0.65, 1.05, 1.52, 2.08, 2.75],
        colors="#14273B",
        linewidths=0.56,
        alpha=0.76,
    )
    ax_b.set_xlim(-2.0, 2.0)
    ax_b.set_ylim(-2.0, 2.0)
    ax_b.set_xticks([-2, -1, 0, 1, 2])
    ax_b.set_yticks([-2, -1, 0, 1, 2])
    ax_b.set_aspect("equal")
    ax_b.tick_params(axis="both", labelsize=10.0, direction="out", length=3.2, width=0.85, pad=2.5)
    for sp in ax_b.spines.values():
        sp.set_linewidth(0.9)
        sp.set_color("#14181C")
    ax_b.set_xlabel(r"位置 $x$ ($\lambda_{\mathrm{lat}}$)", fontsize=10.8, labelpad=2.5)
    ax_b.set_ylabel(r"位置 $y$ ($\lambda_{\mathrm{lat}}$)", fontsize=10.8, labelpad=2.0)

    cb = fig.colorbar(im, cax=cax_b)
    cb.set_ticks([0, 4])
    cb.ax.tick_params(labelsize=10.0, length=2.8, width=0.8, pad=2.2)
    cb.outline.set_linewidth(0.85)
    cb.outline.set_edgecolor("#14181C")
    cb.set_label(r"周期势能 $V(\mathbf{r})$ ($V_0$)", fontsize=10.8, labelpad=3.5)

    # ── 底行: Panel c (四状态一维演化响应曲线) ───────────────────────────
    gs_c = gridspec.GridSpecFromSubplotSpec(4, 1, subplot_spec=gs[1], hspace=0.14)
    x1d, V1d, states = _build_1d_potential_and_states()

    row_specs = [
        ("局域态：", r"$\mu = 0,\ \Delta > \Delta_c$", 0.0),
        ("弱耦合态：", r"$0 \lesssim \mu \ll \Delta$", 0.055),
        ("多峰耦合态：", r"$0 < \mu < \Delta$", 0.165),
        ("全局扩展态：", r"$0 < \Delta < \mu$", 0.295),
    ]
    # 保持第四行数学式与原图 SF: μ > Δ 高度一致
    row_specs[3] = ("全局扩展态：", r"$\mu > \Delta$", 0.295)

    ax_c0 = None
    for idx, (label_zh, label_math, mu_h) in enumerate(row_specs):
        ax_r = fig.add_subplot(gs_c[idx])
        if idx == 0:
            ax_c0 = ax_r
        ax_r.set_xlim(x1d[0], x1d[-1])
        ax_r.set_ylim(-0.04, 1.36)
        ax_r.axis("off")

        if mu_h > 0:
            ax_r.axhspan(0.0, mu_h, facecolor=colors["band"], edgecolor="none", zorder=1)
            ax_r.text(
                x1d[-1] + 0.12, 0.5 * mu_h, r"$\mu$",
                fontsize=11.0, color="#262A2E", ha="left", va="center", clip_on=False,
            )

        ax_r.plot(x1d, V1d, color=colors["gray"], linewidth=1.08, zorder=2, solid_capstyle="round")
        ax_r.plot(x1d, states[idx], color=colors["primary"], linewidth=2.05, zorder=3, solid_capstyle="round")

        ax_r.text(
            0.002, 1.00, f"{label_zh}{label_math}",
            transform=ax_r.transAxes,
            fontsize=11.6, color="#15181C", ha="left", va="top",
        )

    # 统一水平/垂直对齐顶刊粗体小写字母标签 a, b, c (充足呼吸感不贴近刻度)
    pos_b = ax_b.get_position()
    pos_c = ax_c0.get_position()
    top_label_y = pos_b.y1 + 0.024
    fig.text(0.020, top_label_y, "a", fontsize=15.5, fontweight="bold", color="#111111", va="bottom", ha="left")
    fig.text(pos_b.x0 - 0.058, top_label_y, "b", fontsize=15.5, fontweight="bold", color="#111111", va="bottom", ha="left")
    fig.text(0.020, pos_c.y1 + 0.016, "c", fontsize=15.5, fontweight="bold", color="#111111", va="bottom", ha="left")

    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.055, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
