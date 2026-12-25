# -*- coding: utf-8 -*-
"""1:1 复刻模板 d00048 — 全球尺度空间承载负荷分布地图 (Nature Food 风格).

参考版式: 无框白底 Winkel Tripel 投影全球陆地空间负荷分布图 (无南极洲),
左上角面板标记 b, 底部居中水平连续色条 (浅米白 — 珊瑚红 — 深酒红).
内置压缩 Natural Earth 110m 矢量国界/海岸线 (离线自包含, 零外部依赖).
"""
from __future__ import annotations

import base64
import os
import struct
import sys
import zlib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.collections import LineCollection
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

# ── NewMathAgent 调色板钩子 ──────────────────────────────────────────────
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:  # pragma: no cover
    def get_palette(name: str = "auto"):
        return ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]

# ── 中文字体与数学排版 ────────────────────────────────────────────────────
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# ── 压缩矢量世界国界/海岸线 (Natural Earth 110m, 0.1° 量化 delta 编码) ────
_WORLD_POLYS_B64 = (
    "eNpdfQmwrdlV1tr/dKY7vKn7dffrdOjudGeg0ZBExBACoYxAAQKiIpRINEqhBUHAkpJRAcuUFoqWgJRSTBaBiJazBJVCFFIE"
    "sRgCISSETne608PrN9zhnPOP272+79v/e9Bd9917zz3n//e/99pr+Na31l7acvGV0ayPXZxim75irKy2wkoza9K/KztvvjiW"
    "eGVMf+3Su2LsY7AYa6vSq5X5Z7r92/C6/1xYsE+2LwnbWKS/vcKup3d38ci26e9n+LlJ1wrpa0zXC7hun+7Rpc9u09cU9+n1"
    "8zikfw3vavE9pk+X5vcf46EN6f5T+n2X7tLh0yG9VphfqY8HuMuUvoL5+1bpX8No/fn8eSLuVKRX/SkCnndI76/Sz5v025X0"
    "9YD9VLwn+L3NbsffT/8G+3jcphFMacRFeu2DGmFIn7s3/bXAHfyKR+n/TbrXAa5e2jL9HzBbHEmR7me4q9/7ILyhfyG8GNfp"
    "+Sq74TOaxhzSX8/wnMv0fZHeV+N//9TN9Ps2btL7F2kOasxel75v02i2aeb26fUWM1qmL7/Tn0hfj9nldLULaYbWaSSrNB4f"
    "33H6+Tj9fCH9vEizsMB61+nnmN67S2u3SGPZp1kt8GwHeH2IV9PXUbreOv31MF3zJM3KpfT7tfT7Kr13nUbkc+Cr2uBehllY"
    "4TP+t2AX0+cupPcep7/5evnn/NqW7ttg1vyp13YefS64OgdpPIdpDOv02aP0l126rz9XTE9+lD5xkJ7cpWaVvm/Sexe2wueO"
    "8Jwx+lhD+nI5W1gP+Xspvf8k/XQeXdL7dM1dusaQZI6v79PPEXI5xdP02xYSuodUHkOatmn223T/Is3xkMY24NoH6Wqb9POF"
    "9J5N+vIr+Yos0riP0/clZnqT3nmcPt2kZ6/Mx9xg9n0NV1j7A7xnla52nP5SpnkbtYaF+asH2AVDmn//b5d+PosrSI7vvSbN"
    "4AZrsEx/O0x/26SvIT3bIa7apfGN6S5jeg6XnCl9d6n2p/eZHOLN9P0szcnN9AQvQPbNtniaNs3HEG+nWfKVWKbxXEyrcyXd"
    "6Rhr7XPpY/OZ3eN+FyEbvvr+xD7HXXw+fe0w337FgCe7lK5xK93nHNrJ98tRerfrgCmNprA9Rucr4//7a2auHW6k7/45f+0c"
    "GitiLXcYs2HFi/SMrntOtabnac1H7Ga/dwFJr6EDG8zimMbjKxygOwJ0AvVHAcnLv0c8pX9VWIUtvo/4+xlenyL3ZGEtrhMg"
    "9wP26BCvp+8f0ddTf+hrq+8fS18L+5nh64tFGuURVnxKM9dDU7pW3NhTw+8U5xhvBZ12NY3sklGjbtM9zzWvfv+l/d7wtQW1"
    "OZ/Hde+A0bn28nf8heFG4a+dQCoK6KEjyV4F2fnzw6Ls01VfwhMV0KALzI2v5acOV8oD4yrdjq7jXVdX0L+H0ooP2j8enitu"
    "pc8/C1lu8LrP4IsYMXXrFeykMfr1V+ldPre+y3ydjiAjERrlCrRLxE70q7nUnERf8cKeTj+/iFl8V39Uug7zq7yUvk6i62qf"
    "1ZD++u7+SnmIuZ3iLayQS24BHfywvX8MRQ+buIu+Eg1swRg5J6WtMboW+jTgadvYS5O0kLElZuoMO8RHU0MufJ2vQ5ZL7Fm3"
    "a0vs4QvQDNQZhlFfsfcM/6jYGOfAZXuJkQ/QX7dnu0rt7FbzNN19CSu/hIVf4Kn6WMMmjfFz7frw/mKd/nYv9OsAXXkZz9PG"
    "+9LvK3zt0j7r0+9d0kiulXbRdbg/7800X66rb6W5P8X6d9D3R5gDl/Yt5sVX4uNpLEdpV2xkwZ/BatPulen/2+n7CaRjjL5q"
    "u/R31+iXYaMLSGgFO7uG1hrSl3/mxei2rEhS4/bRsB976IYpfjj97YX05ZLmr6/TFU6wM9ZpTlb4/QHzvdql0bkGXqbf6yRN"
    "53gWn4uNfeHwTHFPGoVbnttpXGfQIvv05T7OcrbWLi8be33fFhfTde5Jc3wMKXU900Iadtg1Q5Iwl1B/9693DxZuVcd0taX5"
    "ewzrOMLSl7MX4b7Bxj7a31/6rrgmm+Oz4M92K73z+fTd1/Is0ue5YJ/UPxNcA97E9ailIvRzgesbnm7CflrhM/5qj33kPsZF"
    "e0v/XOF75v703rXs22ma2+ewpi0077NJNnwkz8OnqmSF3Wdp7JH0ZPfa+/ptQS+B8tel938kzcDHYU2ox+5JT/ibmpWj9M5V"
    "GtuDsHI+DkurtrIVLGaE3+dP/kn2gf5DxQb6Ywtr4T7GJWh9n5cIbTtCFkLytUqsqu/9j6c73cAK+y5x39Kt+xI+2oX05drl"
    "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"
)


def _decode_world_rings() -> list[np.ndarray]:
    raw = zlib.decompress(base64.b64decode(_WORLD_POLYS_B64))
    vals = struct.unpack("<" + "h" * (len(raw) // 2), raw)
    rings: list[np.ndarray] = []
    i = 0
    n_total = len(vals)
    while i < n_total:
        m = vals[i]
        i += 1
        arr = np.empty((m, 2), dtype=np.float64)
        px = 0
        py = 0
        for k in range(m):
            px += vals[i]
            py += vals[i + 1]
            i += 2
            arr[k, 0] = px * 0.1
            arr[k, 1] = py * 0.1
        rings.append(arr)
    return rings


# ── Winkel Tripel 正/逆投影 (φ₁ = arccos(2/π)) ───────────────────────────
_PHI1 = float(np.arccos(2.0 / np.pi))
_COS_PHI1 = float(np.cos(_PHI1))


def _wintri_forward(lon_deg: np.ndarray, lat_deg: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    lam = np.deg2rad(lon_deg)
    phi = np.deg2rad(lat_deg)
    half_lam = 0.5 * lam
    cos_phi = np.cos(phi)
    sin_phi = np.sin(phi)
    cos_alpha = np.clip(cos_phi * np.cos(half_lam), -1.0, 1.0)
    alpha = np.arccos(cos_alpha)
    sinc_a = np.where(alpha < 1e-8, 1.0, np.sin(alpha) / np.maximum(alpha, 1e-8))
    x = 0.5 * (lam * _COS_PHI1 + 2.0 * cos_phi * np.sin(half_lam) / sinc_a)
    y = 0.5 * (phi + sin_phi / sinc_a)
    return x, y


def _wintri_inverse(x: np.ndarray, y: np.ndarray, n_iter: int = 12) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """向量化数值逆 Winkel Tripel 投影，返回 (lon_deg, lat_deg, valid_mask)."""
    lam = np.clip(x / max(_COS_PHI1, 1e-6), -np.pi, np.pi)
    phi = np.clip(y * 1.15, -np.pi / 2 + 1e-4, np.pi / 2 - 1e-4)
    eps = 1e-5

    def _f(la: np.ndarray, ph: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        hl = 0.5 * la
        cp = np.cos(ph)
        sp = np.sin(ph)
        ca = np.clip(cp * np.cos(hl), -1.0, 1.0)
        al = np.arccos(ca)
        sa = np.where(al < 1e-8, 1.0, np.sin(al) / np.maximum(al, 1e-8))
        fx = 0.5 * (la * _COS_PHI1 + 2.0 * cp * np.sin(hl) / sa)
        fy = 0.5 * (ph + sp / sa)
        return fx, fy

    for _ in range(n_iter):
        fx, fy = _f(lam, phi)
        rx = fx - x
        ry = fy - y
        if np.max(np.abs(rx)) < 1e-6 and np.max(np.abs(ry)) < 1e-6:
            break
        fx_l, fy_l = _f(lam + eps, phi)
        fx_p, fy_p = _f(lam, phi + eps)
        dxdl = (fx_l - fx) / eps
        dydl = (fy_l - fy) / eps
        dxdp = (fx_p - fx) / eps
        dydp = (fy_p - fy) / eps
        det = dxdl * dydp - dxdp * dydl
        safe_det = np.where(np.abs(det) < 1e-10, 1e-10, det)
        dlam = -(dydp * rx - dxdp * ry) / safe_det
        dphi = -(-dydl * rx + dxdl * ry) / safe_det
        lam = lam + np.clip(dlam, -0.35, 0.35)
        phi = np.clip(phi + np.clip(dphi, -0.35, 0.35), -np.pi / 2 + 1e-5, np.pi / 2 - 1e-5)

    fx, fy = _f(lam, phi)
    err = np.hypot(fx - x, fy - y)
    valid = (err < 5e-3) & (np.abs(lam) <= np.pi + 1e-4) & (np.abs(phi) <= np.pi / 2 + 1e-4)
    return np.rad2deg(lam), np.rad2deg(phi), valid


def _resolve_colormap() -> mcolors.Colormap:
    """默认忠实还原原图浅米白-珊瑚红-深酒红渐变; 支持 NMA_FIG_CMAP / NMA_FIG_PALETTE 实时换色."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        try:
            return plt.get_cmap(cmap_env)
        except Exception:
            pass

    if os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip():
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            colors = ["#F7F9FB", pal[1], pal[0], pal[3] if len(pal) > 3 else pal[2]]
            return mcolors.LinearSegmentedColormap.from_list("nma_dynamic_map", colors, N=256)

    # 从原图色条精确采样的 10 阶连续渐变
    stops = [
        (0.000, "#FFFFFF"),
        (0.045, "#FCF3EF"),
        (0.150, "#FFDCCF"),
        (0.275, "#FFBFAA"),
        (0.400, "#FF9C84"),
        (0.520, "#FE725C"),
        (0.645, "#EF433D"),
        (0.770, "#CB1A35"),
        (0.890, "#9B0332"),
        (1.000, "#710027"),
    ]
    return mcolors.LinearSegmentedColormap.from_list("natfood_debt", stops, N=512)


def _rasterize_land_mask(
    rings: list[np.ndarray],
    nx: int,
    ny: int,
    lon_min: float,
    lon_max: float,
    lat_min: float,
    lat_max: float,
) -> np.ndarray:
    img = Image.new("L", (nx, ny), 0)
    draw = ImageDraw.Draw(img)
    sx = nx / (lon_max - lon_min)
    sy = ny / (lat_max - lat_min)
    for ring in rings:
        if np.any(np.abs(np.diff(ring[:, 0])) > 180.0):
            continue
        pts = [((lon - lon_min) * sx, (lat_max - lat) * sy) for lon, lat in ring]
        if len(pts) >= 3:
            draw.polygon(pts, fill=255)
    return np.asarray(img) > 127


def _aniso_gauss(
    lon: np.ndarray,
    lat: np.ndarray,
    lon0: float,
    lat0: float,
    slon: float,
    slat: float,
    angle_deg: float = 0.0,
) -> np.ndarray:
    dx = lon - lon0
    dy = lat - lat0
    if angle_deg != 0.0:
        th = np.deg2rad(angle_deg)
        ct, st = np.cos(th), np.sin(th)
        xr = ct * dx + st * dy
        yr = -st * dx + ct * dy
    else:
        xr, yr = dx, dy
    return np.exp(-0.5 * ((xr / slon) ** 2 + (yr / slat) ** 2))


def _build_spatial_load_field(
    rings: list[np.ndarray], nx: int = 1600, ny: int = 720
) -> tuple[np.ndarray, np.ndarray]:
    """构建多尺度空间承载负荷合成场 (lon in [-180,180], lat in [-58,84])."""
    lon_min, lon_max = -180.0, 180.0
    lat_min, lat_max = -58.0, 84.0
    lons = np.linspace(lon_min, lon_max, nx)
    lats = np.linspace(lat_max, lat_min, ny)
    LON, LAT = np.meshgrid(lons, lats)

    land = _rasterize_land_mask(rings, nx, ny, lon_min, lon_max, lat_min, lat_max)
    rng = np.random.default_rng(42048)

    # 1) 北美中西部玉米带与密西西比走廊 (鲜红镂空脉络 + 少量深红核)
    env_na = (
        1.18 * _aniso_gauss(LON, LAT, -90.5, 41.2, 6.2, 4.0, 22)
        + 0.98 * _aniso_gauss(LON, LAT, -97.0, 42.5, 4.4, 8.8, -8)
        + 0.85 * _aniso_gauss(LON, LAT, -82.5, 40.2, 5.2, 3.0, 28)
        + 0.72 * _aniso_gauss(LON, LAT, -92.0, 34.0, 3.2, 4.0, 18)
        + 0.48 * _aniso_gauss(LON, LAT, -98.0, 51.0, 5.8, 2.8, -10)
        + 0.52 * _aniso_gauss(LON, LAT, -120.5, 37.2, 1.5, 3.2, -22)
        + 0.24 * _aniso_gauss(LON, LAT, -102.5, 22.8, 4.2, 3.5, -28)
        + 0.28 * _aniso_gauss(LON, LAT, -77.5, 36.2, 3.8, 2.6, 36)
    )
    # 2) 南美潘帕斯深酒红核心 + 巴西南部/中西部亮红弧带
    env_sa = (
        1.85 * _aniso_gauss(LON, LAT, -61.2, -35.2, 2.6, 4.0, 8)
        + 1.28 * _aniso_gauss(LON, LAT, -54.0, -27.2, 3.6, 4.6, 28)
        + 0.92 * _aniso_gauss(LON, LAT, -49.2, -20.8, 3.8, 4.0, 36)
        + 0.62 * _aniso_gauss(LON, LAT, -43.5, -13.2, 3.2, 4.2, 24)
        + 0.50 * _aniso_gauss(LON, LAT, -71.0, -35.5, 1.2, 5.5, 4)
        + 0.22 * _aniso_gauss(LON, LAT, -73.0, 6.2, 3.5, 2.8, 10)
    )
    # 3) 欧洲珊瑚橙红连续分布区 + 土耳其/高加索/中亚细带
    env_eu = (
        0.74 * _aniso_gauss(LON, LAT, 4.0, 49.0, 7.6, 4.2, 8)
        + 0.68 * _aniso_gauss(LON, LAT, 17.8, 50.2, 7.2, 4.0, -5)
        + 0.60 * _aniso_gauss(LON, LAT, 31.8, 49.2, 8.2, 3.6, -6)
        + 0.64 * _aniso_gauss(LON, LAT, -1.5, 52.8, 2.6, 2.5, -10)
        + 0.54 * _aniso_gauss(LON, LAT, -3.5, 40.5, 4.2, 2.5, 6)
        + 0.56 * _aniso_gauss(LON, LAT, 11.2, 44.8, 3.2, 1.9, -18)
        + 0.36 * _aniso_gauss(LON, LAT, 44.0, 52.0, 6.8, 2.8, 4)
        + 0.46 * _aniso_gauss(LON, LAT, 33.2, 39.2, 5.8, 1.7, 2)
        + 0.42 * _aniso_gauss(LON, LAT, 46.5, 35.5, 5.4, 1.9, -24)
        + 0.38 * _aniso_gauss(LON, LAT, 66.5, 42.5, 3.4, 2.4, 14)
    )
    # 4) 南亚、东亚及东南亚柔和浅珊瑚分布
    env_as = (
        0.38 * _aniso_gauss(LON, LAT, 77.0, 27.5, 6.8, 3.8, -16)
        + 0.34 * _aniso_gauss(LON, LAT, 77.5, 17.8, 4.0, 5.4, -4)
        + 0.28 * _aniso_gauss(LON, LAT, 89.2, 24.5, 3.2, 2.6, 0)
        + 0.20 * _aniso_gauss(LON, LAT, 114.8, 34.0, 6.8, 4.8, 15)
        + 0.16 * _aniso_gauss(LON, LAT, 123.5, 44.5, 4.8, 3.0, 20)
        + 0.30 * _aniso_gauss(LON, LAT, 102.5, 15.2, 4.4, 3.6, -12)
        + 0.18 * _aniso_gauss(LON, LAT, 136.5, 36.2, 3.2, 2.0, 35)
        + 0.24 * _aniso_gauss(LON, LAT, 112.0, -7.2, 5.2, 1.2, -5)
    )
    # 5) 澳大利亚东南细长亮红弧带与西南角小簇
    env_au = (
        1.12 * _aniso_gauss(LON, LAT, 147.8, -33.5, 1.6, 2.8, 34)
        + 0.92 * _aniso_gauss(LON, LAT, 141.5, -36.2, 3.4, 1.2, -10)
        + 0.78 * _aniso_gauss(LON, LAT, 151.0, -27.6, 1.4, 3.0, 20)
        + 0.76 * _aniso_gauss(LON, LAT, 117.6, -32.4, 2.4, 1.1, -22)
    )
    # 6) 非洲零星极浅扰动
    env_af = (
        0.16 * _aniso_gauss(LON, LAT, -4.5, 33.2, 4.5, 1.8, 18)
        + 0.13 * _aniso_gauss(LON, LAT, 26.5, -28.5, 3.8, 2.6, 10)
        + 0.14 * _aniso_gauss(LON, LAT, 31.2, 30.2, 1.8, 1.4, 0)
        + 0.10 * _aniso_gauss(LON, LAT, 8.5, 10.5, 4.5, 2.4, 0)
    )

    smooth_env = env_na + env_sa + env_eu + env_as + env_au + env_af

    # 多尺度精细纹理场 (复现原图镂空脉络与高分辨栅格颗粒感)
    n_coarse = gaussian_filter(rng.standard_normal((ny, nx)), sigma=12.0)
    n_coarse = (n_coarse - n_coarse.mean()) / (n_coarse.std() + 1e-8)

    n_mid = gaussian_filter(rng.standard_normal((ny, nx)), sigma=3.0)
    n_mid = (n_mid - n_mid.mean()) / (n_mid.std() + 1e-8)

    n_fine = gaussian_filter(rng.standard_normal((ny, nx)), sigma=0.85)
    n_fine = (n_fine - n_fine.mean()) / (n_fine.std() + 1e-8)

    regional_sharp = np.clip(
        _aniso_gauss(LON, LAT, -91.0, 39.5, 16.0, 12.0)
        + _aniso_gauss(LON, LAT, -56.0, -28.0, 15.0, 15.0)
        + 0.9 * _aniso_gauss(LON, LAT, 146.0, -32.0, 12.0, 8.0),
        0.0,
        1.0,
    )
    # 欧美印中等平滑且带细致空洞
    tex_smooth = np.clip(0.95 + 0.34 * n_coarse + 0.30 * n_mid + 0.22 * n_fine, 0.08, 1.72)
    # 高值核心区 (北美/南美/澳洲) 强脉络镂空纹理，保留洁白缝隙
    raw_vein = 0.42 + 0.58 * n_mid + 0.65 * n_fine
    vein = np.where(raw_vein > 0.15, np.clip(raw_vein, 0.0, 1.85) ** 1.18, 0.0)
    tex_sharp = np.clip(vein * (0.78 + 0.38 * np.tanh(n_coarse * 0.9)), 0.0, 2.05)

    field = smooth_env * ((1.0 - 0.78 * regional_sharp) * tex_smooth + 0.78 * regional_sharp * tex_sharp)
    field = np.where(field < 0.085, 0.0, field)
    field = np.clip(field, 0.0, 2.15)
    field = np.where(land, field, np.nan)
    return field, land


def _project_field_to_wintri(
    field: np.ndarray, land: np.ndarray, out_w: int = 1800, out_h: int = 920
) -> tuple[np.ndarray, tuple[float, float, float, float]]:
    samp_lon = np.linspace(-180.0, 180.0, 400)
    samp_lat = np.linspace(-58.0, 84.0, 200)
    bx1, by1 = _wintri_forward(samp_lon, np.full_like(samp_lon, 84.0))
    bx2, by2 = _wintri_forward(samp_lon, np.full_like(samp_lon, -58.0))
    bx3, by3 = _wintri_forward(np.full_like(samp_lat, -180.0), samp_lat)
    bx4, by4 = _wintri_forward(np.full_like(samp_lat, 180.0), samp_lat)
    xmin = float(min(bx1.min(), bx2.min(), bx3.min(), bx4.min())) * 1.01
    xmax = float(max(bx1.max(), bx2.max(), bx3.max(), bx4.max())) * 1.01
    ymin = float(min(by1.min(), by2.min(), by3.min(), by4.min())) * 1.02
    ymax = float(max(by1.max(), by2.max(), by3.max(), by4.max())) * 1.02

    xs = np.linspace(xmin, xmax, out_w)
    ys = np.linspace(ymax, ymin, out_h)
    XX, YY = np.meshgrid(xs, ys)
    lon_p, lat_p, valid = _wintri_inverse(XX, YY)

    ny, nx = field.shape
    ix = np.clip(((lon_p + 180.0) / 360.0 * (nx - 1)).round().astype(np.int32), 0, nx - 1)
    iy = np.clip(((84.0 - lat_p) / (84.0 - (-58.0)) * (ny - 1)).round().astype(np.int32), 0, ny - 1)

    proj = np.full((out_h, out_w), np.nan, dtype=np.float32)
    mask = valid & (lat_p >= -58.0) & (lat_p <= 84.0) & (lon_p >= -180.0) & (lon_p <= 180.0)
    mask &= land[iy, ix]
    proj[mask] = field[iy[mask], ix[mask]]
    return proj, (xmin, xmax, ymin, ymax)


def main() -> None:
    rings = _decode_world_rings()
    field, land = _build_spatial_load_field(rings, nx=1600, ny=720)
    proj, extent = _project_field_to_wintri(field, land, out_w=1800, out_h=920)
    xmin, xmax, ymin, ymax = extent

    cmap = _resolve_colormap()
    cmap.set_bad(color=(1.0, 1.0, 1.0, 0.0))

    fig = plt.figure(figsize=(9.78, 6.34), dpi=240, facecolor="#FFFFFF")

    # 地图主轴: 严格对齐原图留白与构图比例
    ax = fig.add_axes([0.042, 0.275, 0.916, 0.655])
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)
    ax.set_aspect(0.90)
    ax.axis("off")

    norm = mcolors.Normalize(vmin=0.0, vmax=2.0, clip=True)
    im = ax.imshow(
        proj,
        extent=[xmin, xmax, ymin, ymax],
        origin="upper",
        cmap=cmap,
        norm=norm,
        interpolation="nearest",
        zorder=2,
        aspect=0.90,
    )

    # 顶层精细国界与海岸线矢量描边 (与原图同款细深灰线)
    segments = []
    for ring in rings:
        if np.any(np.abs(np.diff(ring[:, 0])) > 180.0):
            jumps = np.where(np.abs(np.diff(ring[:, 0])) > 180.0)[0] + 1
            parts = np.split(ring, jumps)
        else:
            parts = [ring]
        for part in parts:
            if len(part) >= 2:
                px, py = _wintri_forward(part[:, 0], part[:, 1])
                segments.append(np.column_stack([px, py]))

    lc = LineCollection(
        segments,
        colors="#545454",
        linewidths=0.42,
        antialiased=True,
        zorder=3,
        capstyle="round",
        joinstyle="round",
    )
    ax.add_collection(lc)

    # 左上角面板标号 b (无衬线粗黑体，保留舒适外边距)
    fig.text(
        0.046, 0.935, "b",
        fontsize=24, fontweight="bold", color="#000000",
        ha="left", va="top",
        fontfamily=["Arial", "Microsoft YaHei", "DejaVu Sans"],
    )

    # 底部居中水平连续色条 (精确对齐原图 0.235..0.760)
    cax = fig.add_axes([0.236, 0.128, 0.528, 0.033])
    cb = fig.colorbar(im, cax=cax, orientation="horizontal")
    cb.outline.set_edgecolor("#111111")
    cb.outline.set_linewidth(0.85)
    cb.set_ticks([0.0, 0.5, 1.0, 1.5, 2.0])
    cb.set_ticklabels(["0", "0.5", "1.0", "1.5", ">2.0"])
    cax.tick_params(
        axis="x", which="major",
        direction="in", length=4.2, width=0.85,
        pad=7.5, labelsize=13.0, colors="#111111",
        top=False, bottom=True,
    )
    cb.ax.xaxis.get_major_ticks()[0].tick1line.set_visible(False)
    cb.ax.xaxis.get_major_ticks()[-1].tick1line.set_visible(False)

    cax.set_title(
        "空间承载负荷指数（无量纲）",
        fontsize=14.8,
        color="#111111",
        pad=12.5,
        fontweight="normal",
    )

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00048.png")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    # 精确保持 9.78×6.34 画布留白与纵横比
    fig.savefig(out_path, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
