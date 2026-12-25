# -*- coding: utf-8 -*-
"""d00318 — 天文天区灰度等高线与目标源标注图 (1:1 Matplotlib 复刻)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _add_elliptical_source(canvas, ra_min, ra_max, dec_min, dec_max,
                           ra0, dec0, sigma_maj_px, axis_ratio, angle, amp,
                           core_frac=0.68, halo_scale=2.1, halo_frac=0.32):
    """在二维天区栅格上叠加各向同性像素尺度的椭圆源 (致密核 + 柔和外晕)."""
    ny, nx = canvas.shape
    scale_x = nx / (ra_max - ra_min)
    scale_y = ny / (dec_max - dec_min)
    cx = (ra_max - ra0) * scale_x
    cy = (dec0 - dec_min) * scale_y
    sx_px = max(sigma_maj_px, 0.45)
    sy_px = max(sigma_maj_px * axis_ratio, 0.40)
    rad = sx_px * halo_scale * 2.8 + 2.5
    ix0 = max(0, int(np.floor(cx - rad)))
    ix1 = min(nx, int(np.ceil(cx + rad + 1)))
    iy0 = max(0, int(np.floor(cy - rad)))
    iy1 = min(ny, int(np.ceil(cy + rad + 1)))
    if ix0 >= ix1 or iy0 >= iy1:
        return

    yy, xx = np.mgrid[iy0:iy1, ix0:ix1]
    dx = xx - cx
    dy = yy - cy
    ca, sa = np.cos(angle), np.sin(angle)
    xr = dx * ca + dy * sa
    yr = -dx * sa + dy * ca
    r2 = (xr / sx_px) ** 2 + (yr / sy_px) ** 2
    core = np.exp(-0.5 * r2)
    halo = np.exp(-0.5 * (np.sqrt(r2 + 0.06) / halo_scale) ** 1.35)
    patch = amp * (core_frac * core + halo_frac * halo)
    canvas[iy0:iy1, ix0:ix1] = np.maximum(canvas[iy0:iy1, ix0:ix1], patch)


def _add_diffraction_star(canvas, ra_min, ra_max, dec_min, dec_max,
                          ra0, dec0, core_px, spike_len_px, amp,
                          angles_deg=(14.0, 76.0, 125.0),
                          spike_weights=(0.82, 0.36, 1.0),
                          spike_width_px=1.15, halo_px=12.0,
                          central_pinhole=False):
    """叠加各向同性像素尺度的六芒衍射芒亮前景星."""
    ny, nx = canvas.shape
    scale_x = nx / (ra_max - ra_min)
    scale_y = ny / (dec_max - dec_min)
    cx = (ra_max - ra0) * scale_x
    cy = (dec0 - dec_min) * scale_y
    rad = spike_len_px * 1.12 + 8.0
    ix0 = max(0, int(np.floor(cx - rad)))
    ix1 = min(nx, int(np.ceil(cx + rad + 1)))
    iy0 = max(0, int(np.floor(cy - rad)))
    iy1 = min(ny, int(np.ceil(cy + rad + 1)))
    if ix0 >= ix1 or iy0 >= iy1:
        return

    yy, xx = np.mgrid[iy0:iy1, ix0:ix1]
    dx = xx - cx
    dy = yy - cy
    dist = np.hypot(dx, dy)

    val = amp * (0.98 * np.exp(-0.5 * (dist / max(core_px, 0.7)) ** 2)
                 + 0.42 * np.exp(-0.5 * (dist / max(halo_px, 1.8)) ** 1.35)
                 + 0.14 * np.exp(-dist / (max(halo_px, 1.8) * 2.1)))

    for ang_d, wt in zip(angles_deg, spike_weights):
        ang = np.deg2rad(ang_d)
        ca, sa = np.cos(ang), np.sin(ang)
        u = dx * ca + dy * sa
        v = -dx * sa + dy * ca
        width = spike_width_px * (0.78 + 0.38 * (np.abs(u) / max(spike_len_px, 1.0)))
        decay = np.exp(-np.abs(u) / (spike_len_px * 0.46))
        spike = wt * np.exp(-0.5 * (v / width) ** 2) * decay
        spike *= 0.88 + 0.12 * np.cos(np.abs(u) * 0.55)
        spike *= np.where(np.abs(u) < spike_len_px * 1.10, 1.0, 0.0)
        val += amp * 0.62 * spike

    if central_pinhole:
        pin = np.exp(-0.5 * (dist / 1.9) ** 2)
        val -= amp * 0.90 * pin

    canvas[iy0:iy1, ix0:ix1] = np.maximum(canvas[iy0:iy1, ix0:ix1], np.clip(val, 0.0, None))


def _build_sky_field(ra_min, ra_max, dec_min, dec_max, nx=960, ny=740):
    """合成逼真的反色白底高对比天区观测场与倾斜拼接视场掩膜."""
    rng = np.random.default_rng(20250412)
    field = np.zeros((ny, nx), dtype=np.float64)

    # 1. 极淡天空底噪 (保留清爽高白底质感)
    noise_fine = rng.normal(0.0, 0.022, (ny, nx))
    noise_med = gaussian_filter(rng.normal(0.0, 0.026, (ny, nx)), sigma=0.9)
    field += np.clip(noise_fine + noise_med - 0.008, 0.0, 0.10)

    # 2. 密集细小背景点源与远场椭圆星系 (清脆高对比度 JWST 质感)
    ras = rng.uniform(ra_min, ra_max, 2650)
    decs = rng.uniform(dec_min, dec_max, 2650)
    for r0, d0 in zip(ras, decs):
        maj = rng.uniform(0.60, 2.20) ** 1.12
        ar = rng.uniform(0.45, 0.98)
        ang = rng.uniform(0, np.pi)
        amp = rng.uniform(0.28, 0.96) ** 1.25
        _add_elliptical_source(field, ra_min, ra_max, dec_min, dec_max,
                               r0, d0, maj, ar, ang, amp,
                               core_frac=0.82, halo_scale=1.6, halo_frac=0.18)

    # 3. 沿主星系团脊线和子团簇增加中小型椭圆星系
    cluster_centers = [
        (21.5, -24.1, 1.8, 0.50, 145),   # 南部主核
        (20.0, -23.5, 1.6, 0.45, 125),   # 中央核
        (11.4, -22.35, 2.2, 0.36, 120),  # 右上子核
        (15.4, -22.05, 1.7, 0.48, 105),  # 亮星周围团簇
        (18.8, -21.42, 0.65, 0.22, 42),  # 北侧小团
        (14.2, -23.65, 1.9, 0.55, 70),   # 右下过渡区
        (26.5, -22.4, 2.4, 0.80, 75),    # 左中散群
    ]
    for cra, cdec, sr, sd, count in cluster_centers:
        for _ in range(count):
            r0 = rng.normal(cra, sr)
            d0 = rng.normal(cdec, sd)
            if not (ra_min < r0 < ra_max and dec_min < d0 < dec_max):
                continue
            maj = rng.uniform(1.0, 3.8)
            ar = rng.uniform(0.42, 0.95)
            ang = rng.uniform(0, np.pi)
            amp = rng.uniform(0.32, 0.95)
            _add_elliptical_source(field, ra_min, ra_max, dec_min, dec_max,
                                   r0, d0, maj, ar, ang, amp,
                                   core_frac=0.66, halo_scale=2.2, halo_frac=0.34)

    # 4. 关键大尺度亮椭圆星系 / 主导目标 (精确锚定原图显著亮斑位置)
    prominent_galaxies = [
        # (ra, dec, sigma_maj_px, axis_ratio, angle_rad, amp, core_frac, halo_scale)
        (21.45, -24.02, 7.2, 0.55, 0.60, 1.05, 0.52, 2.7),
        (20.12, -24.18, 6.2, 0.58, -0.45, 0.96, 0.56, 2.5),
        (20.95, -23.58, 6.8, 0.62, 0.20, 0.98, 0.52, 2.6),
        (23.70, -23.82, 6.5, 0.48, -0.55, 0.95, 0.58, 2.3),
        (19.65, -23.38, 5.2, 0.62, -0.30, 0.88, 0.56, 2.3),
        (19.85, -23.75, 5.5, 0.56, 0.50, 0.92, 0.55, 2.4),
        (13.80, -22.38, 6.8, 0.46, 0.40, 1.00, 0.54, 2.5),
        (14.52, -22.24, 8.2, 0.52, -0.50, 1.02, 0.48, 2.7),
        (14.82, -21.78, 8.8, 0.42, -0.42, 1.06, 0.48, 2.6),
        (17.55, -22.15, 7.4, 0.58, 0.10, 0.98, 0.52, 2.5),
        (18.78, -21.43, 6.4, 0.62, 1.45, 0.96, 0.58, 2.3),
        (13.30, -22.53, 6.2, 0.50, 0.25, 0.96, 0.54, 2.5),
        (10.35, -22.32, 7.0, 0.48, 0.30, 1.02, 0.54, 2.5),
        (15.48, -21.42, 6.2, 0.44, -0.55, 0.94, 0.55, 2.3),
        (16.10, -21.72, 5.0, 0.60, 0.30, 0.86, 0.58, 2.2),
        (12.20, -21.95, 5.5, 0.48, 0.70, 0.84, 0.56, 2.2),
        (15.95, -22.65, 5.8, 0.52, -0.20, 0.88, 0.56, 2.3),
        (22.45, -24.48, 5.6, 0.52, 0.40, 0.92, 0.58, 2.3),
        (25.10, -23.42, 5.8, 0.48, 0.15, 0.84, 0.56, 2.2),
        (27.80, -23.02, 4.8, 0.52, -0.40, 0.82, 0.58, 2.1),
        (24.75, -21.95, 5.2, 0.54, 0.80, 0.78, 0.56, 2.2),
        (10.70, -23.62, 5.4, 0.50, 0.20, 0.84, 0.58, 2.2),
        (8.75, -23.15, 4.8, 0.56, -0.50, 0.80, 0.58, 2.2),
        (11.45, -24.08, 5.8, 0.48, 0.30, 0.88, 0.56, 2.3),
    ]
    for r0, d0, maj, ar, ang, amp, cf, hs in prominent_galaxies:
        _add_elliptical_source(field, ra_min, ra_max, dec_min, dec_max,
                               r0, d0, maj, ar, ang, amp,
                               core_frac=cf, halo_scale=hs, halo_frac=1.0 - cf)

    # 5. 标志性亮前景星 (各向同性像素长六芒衍射芒)
    _add_diffraction_star(
        field, ra_min, ra_max, dec_min, dec_max,
        ra0=15.58, dec0=-22.06,
        core_px=7.2, spike_len_px=245.0, amp=1.24,
        angles_deg=(15.5, 76.5, 126.0),
        spike_weights=(0.86, 0.44, 1.05),
        spike_width_px=1.25, halo_px=13.5,
        central_pinhole=True,
    )

    # 6. 散落次亮前景星 (精致小六芒星芒)
    small_stars = [
        (28.28, -22.25, 2.8, 28.0, 0.84),
        (29.30, -23.12, 2.4, 22.0, 0.78),
        (26.68, -24.78, 2.4, 20.0, 0.74),
        (20.42, -24.72, 2.6, 24.0, 0.80),
        (17.75, -24.48, 2.2, 18.0, 0.70),
        (6.48, -22.65, 2.4, 22.0, 0.74),
        (10.30, -21.15, 2.3, 20.0, 0.72),
        (23.58, -23.22, 2.0, 16.0, 0.66),
        (12.88, -22.95, 2.0, 16.0, 0.66),
        (25.45, -24.98, 2.2, 18.0, 0.70),
    ]
    for r0, d0, cp, sl, am in small_stars:
        _add_diffraction_star(
            field, ra_min, ra_max, dec_min, dec_max,
            ra0=r0, dec0=d0, core_px=cp, spike_len_px=sl, amp=am,
            angles_deg=(15.5, 76.5, 126.0),
            spike_weights=(0.68, 0.50, 0.78),
            spike_width_px=0.82, halo_px=5.5,
            central_pinhole=False,
        )

    # 柔和 S 曲线映射，确保白底清透、星核漆黑、外晕细腻
    field = np.clip(field, 0.0, 1.35)
    field_norm = np.clip((field ** 0.92) * 0.96, 0.0, 1.0)

    # 7. 倾斜矩形拼接视场掩膜 (左上角、右下角及左下拼缝楔形留白)
    ras_grid = np.linspace(ra_max, ra_min, nx)
    decs_grid = np.linspace(dec_min, dec_max, ny)
    RR, DD = np.meshgrid(ras_grid, decs_grid)

    # 左上斜边: 经过 (31.92, -22.72) 与 (25.45, -20.91)
    dec_tl = -22.72 + (RR - 31.92) * ((-20.91) - (-22.72)) / (25.45 - 31.92)
    mask_tl = DD > dec_tl

    # 右下斜边: 经过 (15.85, -25.45) 与 (4.68, -22.58)
    dec_br = -25.45 + (RR - 15.85) * ((-22.58) - (-25.45)) / (4.68 - 15.85)
    mask_br = DD < dec_br

    # 左下极细白楔拼缝: 从 (30.52, -24.42) 向右下张开至底部 (27.38~28.15, -25.45)
    t_wedge = (-24.42 - DD) / (-24.42 - (-25.45))
    ra_w_left = 30.52 - t_wedge * (30.52 - 28.05)
    ra_w_right = 30.52 - t_wedge * (30.52 - 27.15)
    mask_wedge = (DD < -24.42) & (RR < ra_w_left) & (RR > ra_w_right)

    invalid = mask_tl | mask_br | mask_wedge
    field_norm[invalid] = 0.0
    return ras_grid, decs_grid, field_norm, invalid


def _g2(RR, DD, r0, d0, sr, sd, amp, angle=0.0):
    """旋转二维高斯核."""
    dx = (RR - r0) / sr
    dy = (DD - d0) / sd
    if angle != 0.0:
        ca, sa = np.cos(angle), np.sin(angle)
        xr = dx * ca + dy * sa
        yr = -dx * sa + dy * ca
    else:
        xr, yr = dx, dy
    return amp * np.exp(-0.5 * (xr ** 2 + yr ** 2))


def _build_contour_field(ras_grid, decs_grid):
    """构建平滑多峰等高线标量场 (还原外黑包络 + 双核心青绿等高线 + 孤立小环)."""
    RR, DD = np.meshgrid(ras_grid, decs_grid)
    rng = np.random.default_rng(7788)

    Z = np.zeros_like(RR)

    # ---- 外围黑色总包络 (斜向靴/花生形主域) ----
    # 南部底座与西南延伸
    Z += _g2(RR, DD, 22.8, -24.6, 2.35, 0.85, 0.86, angle=0.25)
    Z += _g2(RR, DD, 23.6, -23.75, 1.85, 0.72, 0.74, angle=-0.3)
    # 南部向东北斜向主躯干
    Z += _g2(RR, DD, 20.3, -23.5, 2.75, 1.05, 0.88, angle=0.42)
    Z += _g2(RR, DD, 18.2, -22.55, 2.85, 1.15, 0.90, angle=0.35)
    Z += _g2(RR, DD, 18.4, -21.42, 1.65, 0.62, 0.78, angle=0.10)
    # 右上宽大圆弧膨出 (延伸至 RA ~ 5.0 s, 上缘恰好穿过 38335)
    Z += _g2(RR, DD, 12.2, -22.42, 3.15, 0.90, 0.85, angle=0.10)
    Z += _g2(RR, DD, 8.2, -22.35, 2.25, 0.78, 0.80, angle=-0.18)
    Z += _g2(RR, DD, 15.2, -22.90, 2.20, 0.80, 0.72, angle=0.18)
    # 左下边缘轻微收缩与起伏 (形成原图特征性左缘凹凸)
    Z -= _g2(RR, DD, 26.8, -22.65, 1.35, 0.55, 0.36)
    Z -= _g2(RR, DD, 26.9, -24.25, 0.72, 0.25, 0.24)
    Z -= _g2(RR, DD, 13.6, -23.95, 1.50, 0.60, 0.35)
    Z -= _g2(RR, DD, 21.8, -21.45, 1.60, 0.58, 0.32)
    Z -= _g2(RR, DD, 13.2, -21.15, 1.85, 0.38, 0.22)

    # 多尺度低频自然扰动，让黑外包络具备真实观测等高线的微弱曲折
    low_noise = gaussian_filter(rng.normal(0.0, 1.0, Z.shape), sigma=26.0)
    low_noise /= max(np.std(low_noise), 1e-6)
    med_env = gaussian_filter(rng.normal(0.0, 1.0, Z.shape), sigma=10.0)
    med_env /= max(np.std(med_env), 1e-6)
    Z += 0.052 * low_noise + 0.022 * med_env

    # ---- 中央-南部致密子核 (嵌套绿-青等高线, 环绕 18924/16155/12899/8613) ----
    Z_core = np.zeros_like(RR)
    Z_core += _g2(RR, DD, 22.15, -24.28, 0.90, 0.32, 1.15, angle=0.35)
    Z_core += _g2(RR, DD, 20.95, -23.62, 1.05, 0.36, 1.26, angle=0.55)
    Z_core += _g2(RR, DD, 19.35, -23.32, 0.65, 0.22, 0.78, angle=0.25)
    Z_core += _g2(RR, DD, 21.30, -23.02, 0.52, 0.22, 0.68, angle=-0.15)
    Z_core += _g2(RR, DD, 22.58, -23.38, 0.52, 0.18, 0.68, angle=0.30)
    Z_core += _g2(RR, DD, 20.08, -24.10, 0.58, 0.21, 0.68, angle=0.40)

    # ---- 右上斜向双峰子核 (嵌套绿-青等高线 + 内峰黑环) ----
    Z_core += _g2(RR, DD, 13.05, -22.50, 0.72, 0.14, 1.12, angle=0.28)
    Z_core += _g2(RR, DD, 11.45, -22.38, 1.02, 0.18, 0.96, angle=0.28)
    Z_core += _g2(RR, DD, 10.12, -22.28, 0.70, 0.15, 1.32, angle=0.28)
    Z_core += _g2(RR, DD, 8.95, -22.20, 0.42, 0.11, 0.68, angle=0.25)

    # ---- 北侧紧致小核 (18.8, -21.42) ----
    Z_core += _g2(RR, DD, 18.80, -21.42, 0.34, 0.14, 1.62, angle=0.05)

    # 将细小扰动融入核心场使青绿环带更真实自然
    mid_noise = gaussian_filter(rng.normal(0.0, 1.0, Z.shape), sigma=8.5)
    mid_noise /= max(np.std(mid_noise), 1e-6)
    Z_core += 0.048 * mid_noise * np.clip(Z_core, 0.0, 1.0)

    # 仅在北侧小核与右上双峰处构建内黑峰等高线 (保持中南主核纯绿-青嵌套)
    Z_peak = np.zeros_like(RR)
    Z_peak += _g2(RR, DD, 18.80, -21.42, 0.28, 0.085, 1.55, angle=0.05)
    Z_peak += _g2(RR, DD, 13.05, -22.50, 0.32, 0.055, 1.38, angle=0.25)
    Z_peak += _g2(RR, DD, 10.12, -22.28, 0.35, 0.068, 1.44, angle=0.22)

    # ---- 孤立黑色小环岛 (包括右侧白区与左边缘，匹配各向同性形状) ----
    Z_outer = Z + 0.0
    small_black_islands = [
        (26.42, -22.92, 0.38, 0.065, 0.66),  # 23619 左下方小黑环
        (29.25, -24.92, 0.36, 0.062, 0.66),  # 左下角小黑环
        (14.92, -24.10, 0.36, 0.062, 0.64),  # 主轮廓右缘小黑环
        (7.32, -24.38, 0.58, 0.105, 0.74),   # 右下白区特征黑环岛
        (30.60, -21.34, 0.16, 0.028, 0.64),  # 左上白区微黑点
        (17.62, -25.35, 0.18, 0.036, 0.64),  # 底边微黑环
        (5.90, -24.58, 0.14, 0.028, 0.60),   # 右下白区微点
        (9.55, -24.68, 0.12, 0.024, 0.59),   # 右下白区微点
    ]
    for r0, d0, sr, sd, amp in small_black_islands:
        Z_outer += _g2(RR, DD, r0, d0, sr, sd, amp, angle=0.35)

    # ---- 散落微弱青色高亮等高斑点 ----
    Z_specks = np.zeros_like(RR)
    specks = [
        (7.38, -24.38, 0.065, 0.025, 1.05),
        (7.24, -24.36, 0.048, 0.020, 0.96),
        (30.60, -21.34, 0.045, 0.018, 0.98),
        (16.02, -23.12, 0.095, 0.040, 0.92),
        (14.20, -22.92, 0.085, 0.034, 0.88),
        (12.88, -22.95, 0.105, 0.045, 0.94),
        (18.08, -22.88, 0.090, 0.038, 0.90),
        (21.12, -22.42, 0.075, 0.032, 0.86),
        (21.72, -22.02, 0.070, 0.028, 0.84),
        (18.92, -24.55, 0.095, 0.038, 0.90),
        (23.72, -23.82, 0.075, 0.030, 0.88),
        (25.18, -23.95, 0.080, 0.032, 0.85),
        (24.35, -24.62, 0.065, 0.026, 0.84),
        (16.65, -22.12, 0.068, 0.026, 0.86),
        (15.32, -22.08, 0.072, 0.028, 0.86),
    ]
    for r0, d0, sr, sd, amp in specks:
        Z_specks += _g2(RR, DD, r0, d0, sr, sd, amp)

    return Z_outer, Z_core, Z_peak, Z_specks


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # 检测主题换色钩子
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_mode = bool(pal_env or custom_env or cmap_env)

    if recolor_mode:
        pal = get_palette("auto")
        c_outer = pal[0]
        c_green_dark = pal[1] if len(pal) > 1 else "#00A087"
        c_green_mid = pal[2] if len(pal) > 2 else "#3C5488"
        c_cyan = pal[3] if len(pal) > 3 else "#4DBBD5"
        c_marker = pal[0] if pal[0] != c_green_dark else "#E64B35"
        c_peak = pal[4] if len(pal) > 4 else c_outer
        lw_scale = 1.35
        cmap_name = cmap_env if cmap_env else "viridis"
        bg_cmap = plt.get_cmap(cmap_name)
    else:
        # 原图精确出版级配色
        c_outer = "#161616"
        c_green_dark = "#2D8A68"
        c_green_mid = "#47B18D"
        c_cyan = "#8AE2DE"
        c_marker = "#D62728"
        c_peak = "#181818"
        lw_scale = 1.0
        bg_cmap = matplotlib.colors.LinearSegmentedColormap.from_list(
            "sky_inv_gray",
            ["#FFFFFF", "#E8E9E9", "#C5C8C7", "#8B8E8D", "#4F5251", "#1B1C1C"],
        )

    # 天区坐标范围 (严格匹配原图 1:1 投影比例)
    ra_min, ra_max = 4.68, 31.92
    dec_min, dec_max = -25.45, -20.91

    ras_grid, decs_grid, field_norm, invalid = _build_sky_field(ra_min, ra_max, dec_min, dec_max)
    Z_outer, Z_core, Z_peak, Z_specks = _build_contour_field(ras_grid, decs_grid)

    # 画布尺寸与 axes 严格匹配原图 1134x990 (ar=1.145) 与内部框比例 (1.295)
    fig = plt.figure(figsize=(7.95, 7.08), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.175, 0.295, 0.750, 0.650])
    ax.set_facecolor("#FFFFFF")

    # 渲染背景场
    if recolor_mode:
        rgba = bg_cmap(np.clip(field_norm * 0.92 + 0.08, 0.0, 1.0))
        rgba[invalid] = [1.0, 1.0, 1.0, 1.0]
        ax.imshow(
            rgba,
            origin="lower",
            extent=[ra_max, ra_min, dec_min, dec_max],
            aspect="auto",
            interpolation="bilinear",
            zorder=1,
        )
    else:
        ax.imshow(
            field_norm,
            origin="lower",
            extent=[ra_max, ra_min, dec_min, dec_max],
            cmap=bg_cmap,
            vmin=0.0,
            vmax=0.98,
            aspect="auto",
            interpolation="bilinear",
            zorder=1,
        )

    # 等高线层 (不裁剪至拼接掩膜，真实还原原图右下白区孤岛)
    ax.contour(
        ras_grid, decs_grid, Z_outer,
        levels=[0.46],
        colors=[c_outer],
        linewidths=[1.12 * lw_scale],
        zorder=3,
    )
    ax.contour(
        ras_grid, decs_grid, Z_core,
        levels=[0.50],
        colors=[c_green_dark],
        linewidths=[0.95 * lw_scale],
        zorder=4,
    )
    ax.contour(
        ras_grid, decs_grid, Z_core,
        levels=[0.74],
        colors=[c_green_mid],
        linewidths=[0.88 * lw_scale],
        zorder=4,
    )
    ax.contour(
        ras_grid, decs_grid, Z_core,
        levels=[1.02],
        colors=[c_cyan],
        linewidths=[0.85 * lw_scale],
        zorder=5,
    )
    # 致密主峰内环 (仅还原北侧小核双黑环与右上核内黑斑)
    ax.contour(
        ras_grid, decs_grid, Z_peak,
        levels=[1.10, 1.32],
        colors=[c_peak, c_peak],
        linewidths=[0.88 * lw_scale, 0.85 * lw_scale],
        zorder=5,
    )
    # 散落微弱青色高亮斑点等高线
    ax.contour(
        ras_grid, decs_grid, Z_specks,
        levels=[0.62],
        colors=[c_cyan],
        linewidths=[0.82 * lw_scale],
        zorder=5,
    )

    # 8 个红色空心圆标记与编号标注 (严格对应原图位置)
    sources = [
        ("38335", 9.90, -21.45, (0.0, 0.14)),
        ("27335", 30.00, -22.52, (-0.18, 0.14)),
        ("23619", 25.75, -22.84, (-0.08, 0.14)),
        ("23920", 17.35, -22.81, (-0.12, 0.14)),
        ("18924", 19.35, -23.38, (-0.18, 0.14)),
        ("16155", 19.82, -23.72, (-0.12, 0.14)),
        ("12899", 19.72, -24.16, (-0.12, 0.14)),
        ("8613",  24.15, -24.61, (0.04, 0.14)),
    ]

    for label, ra0, dec0, (dra, ddec) in sources:
        # 使用 scatter 绘制真实视觉圆环，避免数据轴纵横比拉伸
        ax.scatter(
            [ra0], [dec0],
            s=46,
            facecolors="none",
            edgecolors=c_marker,
            linewidths=1.35,
            zorder=8,
        )
        txt = ax.text(
            ra0 + dra, dec0 + ddec,
            label,
            fontsize=11.0,
            color="#111111",
            ha="center",
            va="bottom",
            fontweight="normal",
            zorder=9,
        )
        txt.set_path_effects([
            pe.withStroke(linewidth=2.2, foreground="#FFFFFF", alpha=0.88),
        ])

    # 坐标范围、刻度与精准中文化标签
    ax.set_xlim(ra_max, ra_min)
    ax.set_ylim(dec_min, dec_max)

    ra_ticks = [30, 24, 18, 12, 6]
    ra_labels = ["0时14分30秒", "0时14分24秒", "0时14分18秒", "0时14分12秒", "0时14分6秒"]
    ax.set_xticks(ra_ticks)
    ax.set_xticklabels(ra_labels, rotation=45, ha="right", rotation_mode="anchor", fontsize=11.5, color="#111111")

    dec_ticks = [-25, -24, -23, -22, -21]
    dec_labels = ["−30° 25′", "−30° 24′", "−30° 23′", "−30° 22′", "−30° 21′"]
    ax.set_yticks(dec_ticks)
    ax.set_yticklabels(dec_labels, fontsize=11.0, color="#111111")

    ax.tick_params(axis="both", which="major", direction="out", length=4.8, width=0.95, color="#111111", pad=5)
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(0.95)

    ax.set_xlabel("赤经 (J2000)", fontsize=12.5, color="#111111", labelpad=14)
    ax.set_ylabel("赤纬 (J2000)", fontsize=12.5, color="#111111", labelpad=10)

    # 保持严格等比物理画布，不采用 tight 破坏留白比例
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
