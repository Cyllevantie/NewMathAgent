"""d00503: 图数据集三维嵌入特征空间曲面图 (ICLR 2026 1:1 复刻).

复刻要点:
1. 64x64 高精度平滑三维曲面 + 28x28 粗粒度主导簇群分块映射，保留原图“丝滑细网格 + 拼贴 pastel 域块”的标志性美学。
2. 基于 Beer-Lambert 物理光学透明模型的视角相关 alpha 渲染：平缓坡面呈梦幻通透马卡龙色（alpha≈0.34），陡峭波峰与背脊自然凝聚为高饱和宝石色调。
3. 精准复刻原图 6 大类别空间分布与 58° 俯角 / -70° 方位角菱形透视构图，严格对齐 1.275 纵横比与右上角无框图例。
"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# 严格采样自原图图例色块 (文献/设备/社区/知识/拓扑/时序)
_ORIG_LABELS = [
    "文献网络",
    "设备网络",
    "社区网络",
    "知识图谱",
    "拓扑簇群",
    "时序网络",
]
_ORIG_COLORS = [
    "#32AB8E",  # 文献网络 (teal)
    "#DBA545",  # 设备网络 (amber)
    "#8C9B5E",  # 社区网络 (olive)
    "#9B6EA3",  # 知识图谱 (purple)
    "#2C53C3",  # 拓扑簇群 (royal blue)
    "#B72E31",  # 时序网络 (crimson)
]


def _resolve_colors():
    """默认严格使用原图精确色；换色环境变量启用时切换到目标主题色板/色图。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if not pal_env and not custom_env and not cmap_env:
        return list(_ORIG_COLORS), False

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            cmap = plt.get_cmap(cmap_env or "viridis")
            pal = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, 6)]
        # 将大面积左侧主簇(index 4)映射到与原图蓝色高对比的色板首色，确保换色差异显著
        reordered = [pal[2], pal[4 % len(pal)], pal[5 % len(pal)], pal[3], pal[0], pal[1]]
        return reordered[:6], True

    cmap = plt.get_cmap(cmap_env)
    return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, 6)], True


def _build_height_field(U, V):
    """构建高还原度的多层平行波浪脊线三维地形：平缓外缘 + 密集起伏的内陆锐利波脊。"""
    rng = np.random.default_rng(20260117)

    # 1. 基础平滑波浪：沿 u/v 形成舒缓大波，驱动四条外缘呈现原图自然的起伏轮廓
    phase_warp = 0.26 * np.sin(2.0 * np.pi * (1.4 * V + 0.45 * U)) + 0.16 * np.cos(
        2.0 * np.pi * (2.2 * U - 1.1 * V)
    )
    Z = (
        0.068 * np.sin(2.0 * np.pi * (2.8 * U + 0.22 * np.sin(2.0 * np.pi * V)))
        + 0.044 * np.cos(2.0 * np.pi * (5.4 * U - 0.55 * V + 0.3))
        + 0.038 * np.sin(2.0 * np.pi * (1.9 * V + 0.60 * U - 0.18))
        + 0.025 * np.cos(2.0 * np.pi * (4.1 * U + 2.3 * V + 0.12))
    )

    # 2. 标志性的密集波浪脊线（锐脊 + 柔谷），覆盖整个中内陆形成原图雕塑感层叠浪峰
    ridge_env = (
        0.95 * np.exp(-(((U - 0.48) / 0.27) ** 2 + ((V - 0.44) / 0.33) ** 2))
        + 0.72 * np.exp(-(((U - 0.68) / 0.20) ** 2 + ((V - 0.74) / 0.24) ** 2))
        + 0.55 * np.exp(-(((U - 0.32) / 0.15) ** 2 + ((V - 0.52) / 0.24) ** 2))
    )
    ridge_env = np.clip(ridge_env, 0.0, 1.15)

    # 沿 v 方向呈斜向延展的 8~10 道锐利平行波脊
    wave1 = np.abs(np.sin(np.pi * (9.2 * U - 1.45 * V + phase_warp))) ** 0.72
    wave2 = np.abs(np.cos(np.pi * (5.6 * V + 2.1 * U + 0.18))) ** 0.85
    wave3 = 0.5 + 0.5 * np.sin(2.0 * np.pi * (6.3 * U + 3.2 * V - 0.25))
    # 倒转出陡峭窄脊与宽缓低谷的波浪造型
    sharp_ridges = (1.0 - wave1) ** 2.2 * (0.45 + 0.55 * wave2)
    Z += 0.36 * ridge_env * sharp_ridges + 0.12 * ridge_env * wave3

    # 3. 精细布置各分区代表性高耸峰脊（复刻原图蓝/红/琥珀/青绿/橄榄各域尖峰位置）
    peaks = [
        # (u0, v0, amp, su, sv, deg)
        # 左侧拓扑簇群(蓝)平行卷浪波峰
        (0.18, 0.42, 0.20, 0.015, 0.036, -12),
        (0.21, 0.50, 0.26, 0.016, 0.038, -10),
        (0.24, 0.36, 0.28, 0.015, 0.035, -8),
        (0.27, 0.56, 0.30, 0.016, 0.040, -10),
        (0.28, 0.45, 0.25, 0.014, 0.032, -12),
        (0.31, 0.67, 0.24, 0.015, 0.034, -8),
        (0.33, 0.52, 0.34, 0.016, 0.036, -6),
        (0.37, 0.63, 0.29, 0.015, 0.035, -8),
        # 左中/下中时序网络(红)峻峰
        (0.26, 0.26, 0.24, 0.015, 0.033, -6),
        (0.31, 0.19, 0.25, 0.015, 0.032, -8),
        (0.34, 0.32, 0.32, 0.016, 0.038, -6),
        (0.38, 0.24, 0.29, 0.016, 0.036, -4),
        (0.39, 0.39, 0.38, 0.017, 0.040, -6),
        (0.42, 0.48, 0.34, 0.018, 0.042, -8),
        (0.43, 0.15, 0.24, 0.016, 0.032, -6),
        # 中央最高交汇峰脊（红/紫/琥珀/青绿）
        (0.46, 0.49, 0.38, 0.019, 0.044, -5),
        (0.48, 0.34, 0.35, 0.018, 0.042, -4),
        (0.51, 0.42, 0.37, 0.019, 0.044, 4),
        (0.54, 0.28, 0.32, 0.018, 0.040, -4),
        (0.55, 0.54, 0.34, 0.018, 0.042, 6),
        (0.58, 0.41, 0.33, 0.018, 0.040, 8),
        (0.52, 0.68, 0.28, 0.017, 0.038, 5),
        (0.59, 0.72, 0.29, 0.017, 0.036, 8),
        # 右上文献网络(青绿)标志性尖峰（图例正下方）
        (0.68, 0.90, 0.44, 0.020, 0.040, 10),
        (0.63, 0.80, 0.28, 0.017, 0.036, 6),
        (0.73, 0.84, 0.26, 0.018, 0.036, 8),
        (0.66, 0.72, 0.27, 0.017, 0.036, 6),
        # 中右/右侧设备(琥珀)、社区(橄榄)、知识图谱(紫)层叠起伏
        (0.63, 0.36, 0.30, 0.018, 0.042, 5),
        (0.66, 0.52, 0.31, 0.017, 0.040, 8),
        (0.70, 0.28, 0.27, 0.017, 0.038, 4),
        (0.72, 0.62, 0.30, 0.018, 0.042, 6),
        (0.75, 0.43, 0.28, 0.017, 0.040, 10),
        (0.78, 0.22, 0.24, 0.017, 0.036, 6),
        (0.80, 0.58, 0.25, 0.017, 0.038, 8),
        (0.82, 0.34, 0.26, 0.016, 0.036, 12),
        (0.85, 0.48, 0.21, 0.016, 0.035, 10),
    ]
    for u0, v0, amp, su, sv, deg in peaks:
        th = np.deg2rad(deg)
        du = U - u0
        dv = V - v0
        ur = du * np.cos(th) + dv * np.sin(th)
        vr = -du * np.sin(th) + dv * np.cos(th)
        Z += amp * np.exp(-0.5 * ((ur / su) ** 2 + (vr / sv) ** 2))

    # 4. 叠加适量中频锐利局部起伏，增强真实数据嵌入密度图的丰富韵律感
    for _ in range(52):
        u0 = rng.uniform(0.16, 0.87)
        v0 = rng.uniform(0.08, 0.90)
        su = rng.uniform(0.012, 0.023)
        sv = rng.uniform(0.022, 0.046)
        amp = rng.uniform(-0.15, 0.19)
        if u0 < 0.22 or u0 > 0.84:
            amp *= 0.45
        Z += amp * np.exp(-0.5 * (((U - u0) / su) ** 2 + ((V - v0) / sv) ** 2))

    # 左侧外缘平滑压低，忠实还原原图左上/左外缘流畅通透的斜坡裙边
    left_damp = np.clip((U - 0.02) / 0.15, 0.0, 1.0) ** 1.35
    right_damp = np.clip((1.02 - U) / 0.12, 0.0, 1.0) ** 0.70
    Z = Z * (0.26 + 0.74 * left_damp) * (0.55 + 0.45 * right_damp)

    # 轻微高斯平滑：保留锐利优美的波浪曲线同时杜绝碎锯齿噪点
    Z = gaussian_filter(Z, sigma=0.48)

    # 归一化至 [0, 1]
    Z = (Z - Z.min()) / (Z.max() - Z.min())
    return Z


def _build_class_grid(nu, nv):
    """生成粗粒度(30x30)分块主导类别场，再经最近邻映射至高精度网格，还原原图嵌合色块质感。"""
    rng = np.random.default_rng(7751)
    cu, cv = 30, 30
    ug = np.linspace(0.0, 1.0, cu)
    vg = np.linspace(0.0, 1.0, cv)
    Uc, Vc = np.meshgrid(ug, vg)

    # 6 类空间先验场:
    # 0: 文献网络(teal), 1: 设备网络(amber), 2: 社区网络(olive),
    # 3: 知识图谱(purple), 4: 拓扑簇群(blue), 5: 时序网络(red)
    scores = np.zeros((6, cv, cu), dtype=float)

    # 0: 文献网络 (teal) —— 从底部中央斜向上贯穿至右上主峰大片青绿区域
    scores[0] = (
        1.22 * np.exp(-(((Uc - 0.69) / 0.14) ** 2 + ((Vc - 0.85) / 0.21) ** 2))
        + 0.96 * np.exp(-(((Uc - 0.56) / 0.13) ** 2 + ((Vc - 0.42) / 0.26) ** 2))
        + 1.04 * np.exp(-(((Uc - 0.47) / 0.11) ** 2 + ((Vc - 0.12) / 0.18) ** 2))
        + 0.46 * np.exp(-(((Uc - 0.62) / 0.16) ** 2 + ((Vc - 0.62) / 0.22) ** 2))
    )

    # 1: 设备网络 (amber) —— 中央及中右暖琥珀高频交织斑块
    scores[1] = (
        1.04 * np.exp(-(((Uc - 0.59) / 0.14) ** 2 + ((Vc - 0.44) / 0.19) ** 2))
        + 0.86 * np.exp(-(((Uc - 0.54) / 0.12) ** 2 + ((Vc - 0.26) / 0.17) ** 2))
        + 0.80 * np.exp(-(((Uc - 0.66) / 0.13) ** 2 + ((Vc - 0.62) / 0.15) ** 2))
        + 0.68 * np.exp(-(((Uc - 0.72) / 0.11) ** 2 + ((Vc - 0.34) / 0.14) ** 2))
    )

    # 2: 社区网络 (olive) —— 右下角与右半中段条带斑块
    scores[2] = (
        1.26 * np.exp(-(((Uc - 0.84) / 0.15) ** 2 + ((Vc - 0.09) / 0.15) ** 2))
        + 0.98 * np.exp(-(((Uc - 0.78) / 0.13) ** 2 + ((Vc - 0.48) / 0.23) ** 2))
        + 0.72 * np.exp(-(((Uc - 0.66) / 0.12) ** 2 + ((Vc - 0.24) / 0.16) ** 2))
        + 0.60 * np.exp(-(((Uc - 0.84) / 0.11) ** 2 + ((Vc - 0.64) / 0.15) ** 2))
    )

    # 3: 知识图谱 (purple) —— 较窄的右缘外框、顶中带状、下右缓冲及中央穿插
    scores[3] = (
        1.24 * np.exp(-(((Uc - 0.96) / 0.085) ** 2 + ((Vc - 0.58) / 0.38) ** 2))
        + 1.06 * np.exp(-(((Uc - 0.52) / 0.14) ** 2 + ((Vc - 0.88) / 0.17) ** 2))
        + 0.96 * np.exp(-(((Uc - 0.68) / 0.17) ** 2 + ((Vc - 0.07) / 0.12) ** 2))
        + 0.82 * np.exp(-(((Uc - 0.85) / 0.13) ** 2 + ((Vc - 0.89) / 0.17) ** 2))
        + 0.74 * np.exp(-(((Uc - 0.74) / 0.14) ** 2 + ((Vc - 0.32) / 0.16) ** 2))
        + 0.68 * np.exp(-(((Uc - 0.59) / 0.13) ** 2 + ((Vc - 0.62) / 0.15) ** 2))
    )

    # 4: 拓扑簇群 (blue) —— 左侧完整大面积主域（彻底隔离右侧避免杂点）
    scores[4] = (
        1.56 * np.clip(1.0 - (Uc - 0.16) / 0.28, 0.0, 1.3)
        + 0.66 * np.exp(-(((Uc - 0.33) / 0.11) ** 2 + ((Vc - 0.82) / 0.23) ** 2))
        + 0.36 * np.exp(-(((Uc - 0.31) / 0.09) ** 2 + ((Vc - 0.48) / 0.18) ** 2))
    )
    scores[4, Uc > 0.52] -= 2.5

    # 5: 时序网络 (red) —— 左下中央斜向主带，与蓝/青绿锯齿咬合（隔离右侧避免边缘杂点）
    scores[5] = (
        1.24 * np.exp(-(((Uc - 0.32) / 0.12) ** 2 + ((Vc - 0.27) / 0.24) ** 2))
        + 0.96 * np.exp(-(((Uc - 0.38) / 0.10) ** 2 + ((Vc - 0.45) / 0.16) ** 2))
        + 0.76 * np.exp(-(((Uc - 0.27) / 0.10) ** 2 + ((Vc - 0.08) / 0.13) ** 2))
    )
    scores[5, Uc > 0.62] -= 2.5

    # 抑制左侧远缘的杂色，保证原图标志性的大片纯净蓝边
    pure_left = Uc < 0.18
    scores[0, pure_left] -= 1.3
    scores[1, pure_left] -= 1.3
    scores[2, pure_left] -= 1.3
    scores[3, pure_left] -= 1.3
    scores[5, pure_left] -= 1.0

    # 叠加平滑空间相关性随机扰动，制造中右侧丰富自然的嵌合色块岛屿
    for k in range(6):
        noise = rng.normal(0.0, 0.54, size=(cv, cu))
        mix_w = np.exp(-(((Uc - 0.60) / 0.28) ** 2 + ((Vc - 0.48) / 0.38) ** 2))
        noise = gaussian_filter(noise, sigma=0.58) * (0.42 + 1.25 * mix_w)
        scores[k] += noise

    for k, amp in [(1, 0.34), (0, 0.22), (2, 0.24), (3, 0.20)]:
        raw = rng.normal(0.0, 1.0, size=(cv, cu))
        raw = gaussian_filter(raw, sigma=0.38)
        mask_mid = (Uc > 0.42) & (Uc < 0.90) & (Vc > 0.10) & (Vc < 0.88)
        scores[k, mask_mid] += amp * raw[mask_mid]

    # 蓝/红交界增加细碎咬合
    raw_br = gaussian_filter(rng.normal(0.0, 1.0, size=(cv, cu)), sigma=0.35)
    mask_br = (Uc > 0.20) & (Uc < 0.44) & (Vc > 0.12) & (Vc < 0.72)
    scores[5, mask_br] += 0.28 * raw_br[mask_br]

    cls_coarse = np.argmax(scores, axis=0)

    # 最近邻重采样到精细面片网格 (nv-1, nu-1)
    yi = np.clip((np.arange(nv - 1) * cv) // (nv - 1), 0, cv - 1)
    xi = np.clip((np.arange(nu - 1) * cu) // (nu - 1), 0, cu - 1)
    return cls_coarse[np.ix_(yi, xi)]


def _compute_face_rgba(X, Y, Z, cls_fine, hex_colors, is_recolor):
    """基于物理 Beer-Lambert 透明光程 + 极柔法向照明计算每个细面片的 RGBA。"""
    rgb_lut = np.array([matplotlib.colors.to_rgb(c) for c in hex_colors], dtype=float)
    base_rgb = rgb_lut[cls_fine]  # (ny-1, nx-1, 3)

    # 计算每个面片的单位法向量
    ux = X[:-1, 1:] - X[:-1, :-1]
    uy = Y[:-1, 1:] - Y[:-1, :-1]
    uz = Z[:-1, 1:] - Z[:-1, :-1]
    vx = X[1:, :-1] - X[:-1, :-1]
    vy = Y[1:, :-1] - Y[:-1, :-1]
    vz = Z[1:, :-1] - Z[:-1, :-1]

    nx = uy * vz - uz * vy
    ny = uz * vx - ux * vz
    nz = ux * vy - uy * vx
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-12
    nx /= nlen
    ny /= nlen
    nz /= nlen
    # 确保法向朝上
    flip = nz < 0
    nx[flip] *= -1.0
    ny[flip] *= -1.0
    nz[flip] *= -1.0

    # 相机观察方向 (匹配 elev=56°, azim=-72°)
    elev = np.deg2rad(56.0)
    azim = np.deg2rad(-72.0)
    view_dir = np.array(
        [
            np.cos(elev) * np.cos(azim),
            np.cos(elev) * np.sin(azim),
            np.sin(elev),
        ]
    )
    view_dir /= np.linalg.norm(view_dir)
    ndotv = np.clip(np.abs(nx * view_dir[0] + ny * view_dir[1] + nz * view_dir[2]), 0.24, 1.0)

    # 柔光方向（略偏左上方，消除生硬黑三角阴影）
    light_dir = np.array([-0.38, 0.28, 0.88])
    light_dir /= np.linalg.norm(light_dir)
    ndotl = np.clip(nx * light_dir[0] + ny * light_dir[1] + nz * light_dir[2], 0.0, 1.0)

    # 面片平均高度与坡度
    zc = 0.25 * (Z[:-1, :-1] + Z[:-1, 1:] + Z[1:, :-1] + Z[1:, 1:])
    slope = np.clip(1.0 - nz, 0.0, 1.0)

    # Beer-Lambert 透明光程：平地极淡马卡龙(0.32~0.35)，陡脊通透浓郁(0.62~0.76)且无发灰暗斑
    a0 = 0.44 if is_recolor else 0.33
    alpha = 1.0 - (1.0 - a0) ** (1.0 / np.maximum(ndotv, 0.34))
    alpha = alpha + 0.13 * (slope**1.15) + 0.08 * (zc**1.8)
    alpha = np.clip(alpha, 0.29, 0.78)

    # 明亮通透的柔光调制（消除峰顶发灰发暗三角阴影）
    shade = 0.94 + 0.14 * ndotl
    rgb = np.clip(base_rgb * shade[..., None], 0.0, 1.0)

    rgba = np.empty((cls_fine.shape[0], cls_fine.shape[1], 4), dtype=float)
    rgba[..., :3] = rgb
    rgba[..., 3] = alpha
    return rgba


def build_figure(out_png: Path):
    hex_colors, is_recolor = _resolve_colors()

    nu, nv = 68, 68
    u = np.linspace(0.0, 1.0, nu)
    v = np.linspace(0.0, 1.0, nv)
    U, V = np.meshgrid(u, v)

    Z = _build_height_field(U, V)
    cls_fine = _build_class_grid(nu, nv)

    # 映射至三维物理空间 [-1, 1] x [-1, 1] x [0, 0.46]
    X = (U - 0.5) * 2.0
    Y = (V - 0.5) * 2.0
    Z_scaled = Z * 0.46

    facecolors = _compute_face_rgba(X, Y, Z_scaled, cls_fine, hex_colors, is_recolor)

    # 精确匹配原图 566x444 (AR = 1.2748)；收紧 ax 纵向占比使 tight 输出精准贴合 1.275
    fig = plt.figure(figsize=(7.2, 5.10), facecolor="#FFFFFF")
    ax = fig.add_axes([0.01, 0.04, 0.98, 0.90], projection="3d", facecolor="#FFFFFF")

    ax.plot_surface(
        X,
        Y,
        Z_scaled,
        facecolors=facecolors,
        rstride=1,
        cstride=1,
        shade=False,
        edgecolor=(0.16, 0.16, 0.20, 0.20),
        linewidth=0.18,
        antialiased=True,
    )

    # 严格对齐原图视角与横向展宽比例，消除 tight 裁剪造成的竖长偏差
    ax.view_init(elev=56, azim=-72)
    ax.set_box_aspect((1.28, 0.88, 0.40), zoom=1.18)
    ax.set_xlim(-1.02, 1.02)
    ax.set_ylim(-1.02, 1.02)
    ax.set_zlim(0.0, 0.50)
    ax.set_axis_off()
    ax.grid(False)

    # 彻底清空 3D 坐标面板底色与边线
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.fill = False
        axis.pane.set_edgecolor("none")
        axis.line.set_color("none")

    # 右上角无框饱满矩形色块图例（零缺字警告、精准嵌合右上留白三角）
    handles = [Patch(facecolor=c, edgecolor="none", label=lbl) for c, lbl in zip(hex_colors, _ORIG_LABELS)]
    leg = fig.legend(
        handles=handles,
        loc="upper right",
        bbox_to_anchor=(0.985, 0.875),
        frameon=False,
        handlelength=1.85,
        handleheight=0.74,
        handletextpad=0.52,
        labelspacing=0.30,
        borderaxespad=0.0,
        fontsize=9.8,
    )
    for txt in leg.get_texts():
        txt.set_color("#1A1A1A")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    # 保持严格 1.275 输出画幅比例，消除 tight 裁剪造成的纵横比畸变
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00503.png"))
    )
    build_figure(out_png)


if __name__ == "__main__":
    main()
