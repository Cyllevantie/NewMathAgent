"""1:1 复刻模板 d00063 (Nature 风格): 傅里叶频谱堆叠曲线与三维等能费米面结构图。

支持环境变量实时换色：
- NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS: 通过 core.figures.plot_utils.get_palette 切换主配色
- NMA_FIG_CMAP: 切换堆叠谱线渐变色带
- NMA_FIG_OUT_PNG: 指定输出 PNG 路径
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import FancyArrowPatch, Polygon
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

# 中文字体与矢量数学排版配置
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# 从原图精确采样的 12 条堆叠谱线色阶（自底向上：暗酒红 -> 橙红 -> 暖黄 -> 翠绿 -> 湖青 -> 靛蓝）
_ORIG_STACK_HEX = [
    "#B41B01",
    "#DF3F08",
    "#F8721C",
    "#FEA933",
    "#E9D539",
    "#CEEC0A",
    "#40DC00",
    "#0DCD67",
    "#18D9C8",
    "#31AFF5",
    "#467DF4",
    "#4249B1",
]
_ORIG_TEAL = "#48A8A8"
_ORIG_RED = "#BD4E42"
_ORIG_MAGENTA = "#B35592"
_ORIG_MAGENTA_EDGE = "#8A3A6E"


def _resolve_colors() -> tuple[list[tuple[float, float, float]], tuple[float, float, float], tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]:
    """根据环境变量决定默认原图配色或 NMA 实时主题配色。"""
    has_palette_env = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_palette_env:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        teal_rgb = to_rgb(pal[1])
        red_rgb = to_rgb(pal[0])
        mag_rgb = to_rgb(pal[3])
        mag_edge = tuple(max(0.0, c * 0.72) for c in mag_rgb)
        if cmap_name:
            try:
                cm = plt.get_cmap(cmap_name)
                stack_rgbs = [to_rgb(cm(t)) for t in np.linspace(0.08, 0.92, 12)]
            except Exception:
                cm = LinearSegmentedColormap.from_list("nma_stack", pal[: min(len(pal), 6)])
                stack_rgbs = [to_rgb(cm(t)) for t in np.linspace(0.0, 1.0, 12)]
        else:
            cm = LinearSegmentedColormap.from_list("nma_stack", pal[: min(len(pal), 6)])
            stack_rgbs = [to_rgb(cm(t)) for t in np.linspace(0.0, 1.0, 12)]
        return stack_rgbs, teal_rgb, red_rgb, mag_rgb, mag_edge

    if cmap_name:
        try:
            cm = plt.get_cmap(cmap_name)
            stack_rgbs = [to_rgb(cm(t)) for t in np.linspace(0.08, 0.92, 12)]
        except Exception:
            stack_rgbs = [to_rgb(c) for c in _ORIG_STACK_HEX]
    else:
        stack_rgbs = [to_rgb(c) for c in _ORIG_STACK_HEX]

    return (
        stack_rgbs,
        to_rgb(_ORIG_TEAL),
        to_rgb(_ORIG_RED),
        to_rgb(_ORIG_MAGENTA),
        to_rgb(_ORIG_MAGENTA_EDGE),
    )


def _synth_fft_spectrum(x: np.ndarray, idx: int) -> np.ndarray:
    """合成逼真的量子振荡 FFT 频谱（自底向上 idx=0..11）。"""
    rng = np.random.default_rng(20260 + idx * 37)
    # 主峰位置、主峰高度、次峰参数
    peak_pos = [4.01, 3.80, 3.55, 3.37, 3.30, 3.22, 3.22, 3.36, 3.24, 3.22, 2.98, 2.96][idx]
    peak_amp = [1.14, 1.18, 1.13, 1.10, 1.08, 1.12, 1.10, 1.05, 1.12, 1.11, 1.12, 1.02][idx]
    peak_sig = [0.056, 0.052, 0.054, 0.055, 0.056, 0.052, 0.052, 0.055, 0.050, 0.052, 0.050, 0.048][idx]

    y = peak_amp * np.exp(-0.5 * ((x - peak_pos) / peak_sig) ** 2)

    # 添加角度相关的分裂峰/肩峰
    if idx == 1:
        y += 0.34 * np.exp(-0.5 * ((x - 3.92) / 0.042) ** 2)
    elif idx == 2:
        y += 0.24 * np.exp(-0.5 * ((x - 3.74) / 0.048) ** 2)
    elif idx in (3, 4, 5, 6):
        sec_pos = [3.84, 3.81, 3.79, 3.82][idx - 3]
        sec_amp = [0.24, 0.21, 0.18, 0.20][idx - 3]
        y += sec_amp * np.exp(-0.5 * ((x - sec_pos) / 0.055) ** 2)
    elif idx == 7:
        # 典型双峰劈裂结构
        y += 0.62 * np.exp(-0.5 * ((x - 3.57) / 0.052) ** 2)
    elif idx == 8:
        y += 0.16 * np.exp(-0.5 * ((x - 3.77) / 0.060) ** 2)
    elif idx >= 9:
        # 高角度下主峰右侧窗函数旁瓣涟漪
        dx = np.clip(x - peak_pos, 0.0, None)
        ripple_env = (0.14 + 0.04 * (idx - 9)) * np.exp(-dx / 1.15) * (1.0 - np.exp(-dx / 0.12))
        y += ripple_env * (0.55 + 0.45 * np.cos(14.5 * dx - 0.6 * idx))

    # 主峰左侧极弱基线微扰
    side = 0.045 * np.exp(-0.5 * ((x - (peak_pos - 0.34)) / 0.16) ** 2) * (0.6 + 0.4 * np.sin(24.0 * x))
    y += side

    # 高频基底噪声（平滑滤波后更像真实实验频谱）
    raw_noise = rng.normal(0.0, 0.032, size=x.size)
    kernel = np.array([0.2, 0.6, 0.2])
    noise = np.convolve(raw_noise, kernel, mode="same")
    noise_boost = 1.0 + 1.1 * np.exp(-0.5 * ((x - (peak_pos + 0.65)) / 0.95) ** 2)
    y = np.maximum(0.0, y + noise * noise_boost)
    return y


def _make_camera(elev_deg: float = 16.5, azim_deg: float = -62.0):
    """构造右手系正交投影相机矩阵：返回 (right, up, forward)。"""
    el = np.deg2rad(elev_deg)
    az = np.deg2rad(azim_deg)
    # 从原点指向观察者的方向
    view_dir = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], dtype=float)
    view_dir /= np.linalg.norm(view_dir)
    world_up = np.array([0.0, 0.0, 1.0], dtype=float)
    right = np.cross(world_up, view_dir)
    right /= np.linalg.norm(right)
    up = np.cross(view_dir, right)
    up /= np.linalg.norm(up)
    return right, up, view_dir


def _project_pts(pts: np.ndarray, right: np.ndarray, up: np.ndarray, view_dir: np.ndarray):
    """将 (..., 3) 坐标正交投影为屏幕 (sx, sy, depth)，depth 越大越靠近观察者。"""
    sx = pts @ right
    sy = pts @ up
    depth = pts @ view_dir
    return sx, sy, depth


def _fermi_surface_mesh(
    teal_rgb: tuple[float, float, float],
    red_rgb: tuple[float, float, float],
    n_u: int = 136,
    n_phi: int = 192,
    phi0_deg: float = -8.0,
):
    """生成具有 C6/g-wave 交错对称性的三维沙漏状费米面网格（瘦削优雅比例）。"""
    h_fs = 0.495
    phi0 = np.deg2rad(phi0_deg)

    # 参数 s ∈ [0, 1] 构造上半枝（窄腰 -> 小翻领 -> 细颈 -> 展宽喇叭口 -> 微内收杯沿）
    u_ctrl = np.array([0.00, 0.04, 0.11, 0.18, 0.26, 0.34, 0.48, 0.66, 0.84, 0.95, 1.00, 1.032, 1.015, 0.96])
    r_ctrl = np.array([0.040, 0.072, 0.125, 0.142, 0.112, 0.104, 0.132, 0.175, 0.222, 0.246, 0.232, 0.182, 0.115, 0.068])
    t_ctrl = np.linspace(0.0, 1.0, len(u_ctrl))
    t_half = np.linspace(0.0, 1.0, n_u // 2)
    from scipy.interpolate import PchipInterpolator
    u_half = PchipInterpolator(t_ctrl, u_ctrl)(t_half)
    r_half = PchipInterpolator(t_ctrl, r_ctrl)(t_half)

    # 拼合下半枝 -> 上半枝
    u_all = np.concatenate([-u_half[:0:-1], u_half])
    r_all = np.concatenate([r_half[:0:-1], r_half])
    t_all = np.concatenate([-t_half[:0:-1], t_half])
    amp_all = 0.185 * np.clip(1.0 - 0.60 * np.maximum(0.0, (np.abs(t_all) - 0.84) / 0.16), 0.25, 1.0)
    amp_all *= (0.42 + 0.58 * np.clip(np.abs(u_all) / 0.22, 0.0, 1.0))

    phi = np.linspace(0.0, 2.0 * np.pi, n_phi, endpoint=True)
    UU, PP = np.meshgrid(u_all, phi, indexing="ij")
    RR0, _ = np.meshgrid(r_all, phi, indexing="ij")
    AMP, _ = np.meshgrid(amp_all, phi, indexing="ij")

    # 6 瓣交错对称波形：花瓣边缘更利落，节线处形成清晰内凹折谷
    lobe = np.abs(np.cos(3.0 * (PP - phi0)))
    rad = RR0 * (1.0 + AMP * (lobe ** 0.62 - 0.34))
    z_mod = UU * h_fs + 0.014 * np.sign(UU) * (np.abs(t_all)[:, None] > 0.72) * np.cos(6.0 * (PP - phi0))

    X = rad * np.cos(PP)
    Y = rad * np.sin(PP)
    Z = z_mod

    # 计算顶点法向用于真实感 Lambert + Blinn-Phong 明暗着色
    dX_du, dX_dp = np.gradient(X, axis=(0, 1))
    dY_du, dY_dp = np.gradient(Y, axis=(0, 1))
    dZ_du, dZ_dp = np.gradient(Z, axis=(0, 1))
    Tu = np.stack([dX_du, dY_du, dZ_du], axis=-1)
    Tp = np.stack([dX_dp, dY_dp, dZ_dp], axis=-1)
    N = np.cross(Tp, Tu)
    nlen = np.linalg.norm(N, axis=-1, keepdims=True)
    N = np.where(nlen > 1e-10, N / np.maximum(nlen, 1e-10), np.array([0.0, 0.0, 1.0]))

    # 构造三角面片 (M, 3, 3) 与面片中心/法向/颜色
    v00 = np.stack([X[:-1, :-1], Y[:-1, :-1], Z[:-1, :-1]], axis=-1)
    v10 = np.stack([X[1:, :-1], Y[1:, :-1], Z[1:, :-1]], axis=-1)
    v11 = np.stack([X[1:, 1:], Y[1:, 1:], Z[1:, 1:]], axis=-1)
    v01 = np.stack([X[:-1, 1:], Y[:-1, 1:], Z[:-1, 1:]], axis=-1)

    n00 = N[:-1, :-1]
    n10 = N[1:, :-1]
    n11 = N[1:, 1:]
    n01 = N[:-1, 1:]

    # g-wave 交错色标：上下半区符号反转
    u_mid = 0.5 * (UU[:-1, :-1] + UU[1:, 1:])
    p_mid = 0.5 * (PP[:-1, :-1] + PP[1:, 1:])
    spin_val = np.sign(np.where(np.abs(u_mid) < 1e-4, 1.0, u_mid)) * np.cos(3.0 * (p_mid - phi0))

    # 合并每个四边形为 2 个三角形
    q_tris_1 = np.stack([v00, v10, v11], axis=2).reshape(-1, 3, 3)
    q_tris_2 = np.stack([v00, v11, v01], axis=2).reshape(-1, 3, 3)
    tris = np.concatenate([q_tris_1, q_tris_2], axis=0)

    fn_1 = (n00 + n10 + n11).reshape(-1, 3)
    fn_2 = (n00 + n11 + n01).reshape(-1, 3)
    fn = np.concatenate([fn_1, fn_2], axis=0)
    fn_len = np.linalg.norm(fn, axis=-1, keepdims=True)
    fn = np.where(fn_len > 1e-10, fn / np.maximum(fn_len, 1e-10), np.array([0.0, 0.0, 1.0]))

    spin_all = np.concatenate([spin_val.reshape(-1), spin_val.reshape(-1)], axis=0)
    # 平滑节线边缘过渡（极窄过渡带，保留锐利红青分界）
    t_mix = np.clip(0.5 + spin_all / 0.035, 0.0, 1.0)[:, None]
    base_rgb = t_mix * np.array(teal_rgb)[None, :] + (1.0 - t_mix) * np.array(red_rgb)[None, :]

    # 让双面法向与真实朝向一致（防止内杯壁变黑）
    return tris, fn, base_rgb


def _shade_faces(fn: np.ndarray, base_rgb: np.ndarray, view_dir: np.ndarray) -> np.ndarray:
    """计算自然柔和的双光源 Blinn-Phong 明暗着色（贴合原图哑光金属质感）。"""
    # 若法向背向观察者则翻转用于内腔合理照明
    dot_v = fn @ view_dir
    fn_eff = np.where(dot_v[:, None] >= 0, fn, -fn)

    light1 = np.array([-0.55, -0.62, 0.56])
    light1 /= np.linalg.norm(light1)
    light2 = np.array([0.75, -0.30, 0.42])
    light2 /= np.linalg.norm(light2)

    diff1 = np.clip(fn_eff @ light1, 0.0, 1.0)
    diff2 = np.clip(fn_eff @ light2, 0.0, 1.0)
    half1 = light1 + view_dir
    half1 /= np.linalg.norm(half1)
    spec = np.clip(fn_eff @ half1, 0.0, 1.0) ** 22

    # 环境光 + 主漫反射 + 柔和补光 + 克制高光
    lum = 0.42 + 0.52 * diff1 + 0.24 * diff2
    rgb = base_rgb * lum[:, None] + 0.14 * spec[:, None]
    # 对最深背光区轻轻压暗以凸显六瓣沟壑立体感
    rgb = np.clip(rgb, 0.0, 1.0)
    return rgb


def _draw_plane_poly(ax, verts_3d, right, up, view_dir, facecolor, edgecolor, alpha, lw=0.7, zorder=2):
    sx, sy, _ = _project_pts(np.asarray(verts_3d), right, up, view_dir)
    poly = Polygon(
        np.column_stack([sx, sy]),
        closed=True,
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        alpha=alpha,
        zorder=zorder,
    )
    ax.add_patch(poly)


def _draw_seg_3d(ax, p0, p1, right, up, view_dir, color="#111111", lw=1.05, alpha=1.0, zorder=5, ls="-"):
    sx, sy, _ = _project_pts(np.asarray([p0, p1]), right, up, view_dir)
    ax.plot(sx, sy, color=color, linewidth=lw, alpha=alpha, solid_capstyle="round", linestyle=ls, zorder=zorder)


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00063.png")
    stack_rgbs, teal_rgb, red_rgb, mag_rgb, mag_edge = _resolve_colors()

    # 目标纵横比 1144 × 929 (ar = 1.231)
    fig = plt.figure(figsize=(9.20, 7.60), dpi=240, facecolor="#FFFFFF")

    # ============================================================
    # 左侧面板 d：FFT 频谱堆叠曲线
    # ============================================================
    ax_d = fig.add_axes([0.100, 0.280, 0.285, 0.650])
    x = np.linspace(0.0, 7.0, 900)
    for idx in range(12):
        y = _synth_fft_spectrum(x, idx) + idx * 1.0
        ax_d.plot(x, y, color=stack_rgbs[idx], linewidth=2.20, solid_capstyle="round", zorder=2 + idx)

    ax_d.set_xlim(-0.32, 7.35)
    ax_d.set_ylim(-0.65, 12.68)
    ax_d.set_xticks([0, 5])
    ax_d.set_yticks([0, 2, 4, 6, 8, 10])
    ax_d.set_yticklabels([])
    ax_d.tick_params(axis="x", direction="in", length=6.0, width=0.95, pad=6, labelsize=13.5, colors="#111111")
    ax_d.tick_params(axis="y", direction="in", length=5.5, width=0.95, colors="#111111")
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_linewidth(0.95)
    ax_d.spines["bottom"].set_linewidth(0.95)
    ax_d.spines["left"].set_color("#111111")
    ax_d.spines["bottom"].set_color("#111111")
    ax_d.set_xlabel("频率 (kT)", fontsize=14.0, labelpad=8, color="#111111")
    ax_d.set_ylabel("FFT 振幅 (a.u.)", fontsize=14.0, labelpad=11, color="#111111")

    # 底部双列三行角度图例（贴合原图排布，每项均配清晰色标线段）
    legend_entries = [
        # (col, row, curve_idx, label)
        (0, 0, 11, r"$\theta = 81.4^\circ,\ \varphi = 38.8^\circ$"),
        (0, 1, 9,  r"$\theta = 82.6^\circ,\ \varphi = 32.8^\circ$"),
        (0, 2, 7,  r"$\theta = 84.4^\circ,\ \varphi = 24.6^\circ$"),
        (1, 0, 3,  r"$\theta = 86.2^\circ,\ \varphi = 16.5^\circ$"),
        (1, 1, 2,  r"$\theta = 88.1^\circ,\ \varphi = 8.2^\circ$"),
        (1, 2, 1,  r"$\theta = 90.0^\circ,\ \varphi = 0^\circ$"),
    ]
    col_x = [0.024, 0.255]
    row_y = [0.160, 0.112, 0.064]
    for col, row, cidx, lbl in legend_entries:
        lx = col_x[col]
        ly = row_y[row]
        fig.lines.append(
            plt.Line2D(
                [lx, lx + 0.017],
                [ly, ly],
                transform=fig.transFigure,
                color=stack_rgbs[cidx],
                linewidth=1.9,
                solid_capstyle="butt",
            )
        )
        fig.text(
            lx + 0.022,
            ly,
            lbl,
            fontsize=13.0,
            color="#111111",
            va="center",
            ha="left",
        )

    # ============================================================
    # 右侧面板 e：六方布里渊区与三维交错对称费米面
    # ============================================================
    ax_e = fig.add_axes([0.418, 0.145, 0.555, 0.785])
    ax_e.set_facecolor("#FFFFFF")
    ax_e.axis("off")

    right, up, view_dir = _make_camera(elev_deg=11.0, azim_deg=-61.0)

    # 六方棱柱布里渊区顶点（略扩大留出呼吸感）
    R_hex = 0.90
    H_hex = 0.585
    hex_ang = np.deg2rad(np.arange(6) * 60.0 + 30.0)
    bot_hex = np.column_stack([R_hex * np.cos(hex_ang), R_hex * np.sin(hex_ang), np.full(6, -H_hex)])
    top_hex = np.column_stack([R_hex * np.cos(hex_ang), R_hex * np.sin(hex_ang), np.full(6, H_hex)])

    # 判断六方棱柱各条边的前/后可见性
    all_edges = []
    for i in range(6):
        j = (i + 1) % 6
        all_edges.append((top_hex[i], top_hex[j]))
        all_edges.append((bot_hex[i], bot_hex[j]))
        all_edges.append((bot_hex[i], top_hex[i]))

    # 切面定义：两个垂直节面 + 一个微倾近水平灰面 + 一个倾斜洋红主切面
    w_p, h_p = 1.08, 0.84
    ang_v1 = np.deg2rad(11.0)
    ang_v2 = np.deg2rad(101.0)
    v1_u = np.array([np.cos(ang_v1), np.sin(ang_v1), 0.0])
    v2_u = np.array([np.cos(ang_v2), np.sin(ang_v2), 0.0])
    ez = np.array([0.0, 0.0, 1.0])

    plane_v1 = np.array([
        -w_p * v1_u - h_p * ez,
        w_p * v1_u - h_p * ez,
        w_p * v1_u + h_p * ez,
        -w_p * v1_u + h_p * ez,
    ])
    plane_v2 = np.array([
        -w_p * v2_u - h_p * ez,
        w_p * v2_u - h_p * ez,
        w_p * v2_u + h_p * ez,
        -w_p * v2_u + h_p * ez,
    ])

    # 近水平淡灰切面
    g_u = np.array([1.0, 0.0, 0.025])
    g_v = np.array([0.0, 1.0, 0.045])
    plane_gh = np.array([
        -1.12 * g_u - 0.94 * g_v,
        1.12 * g_u - 0.94 * g_v,
        1.12 * g_u + 0.94 * g_v,
        -1.12 * g_u + 0.94 * g_v,
    ])

    # 倾斜洋红切面（穿过腰部 z=0，法向轻微偏斜，与左右留出均衡空白）
    m_u = np.array([1.0, 0.02, 0.132])
    m_v = np.array([0.0, 1.0, -0.025])
    plane_mag = np.array([
        -1.10 * m_u - 0.86 * m_v,
        1.10 * m_u - 0.86 * m_v,
        1.10 * m_u + 0.86 * m_v,
        -1.10 * m_u + 0.86 * m_v,
    ])
    mag_normal = np.cross(m_u, m_v)
    mag_normal /= np.linalg.norm(mag_normal)
    if np.dot(mag_normal, view_dir) < 0:
        mag_normal = -mag_normal

    # 先绘制后侧半透明灰平面
    _draw_plane_poly(ax_e, plane_v2, right, up, view_dir, "#CFCFCF", "#B8B8B8", alpha=0.33, lw=0.65, zorder=1.0)
    _draw_plane_poly(ax_e, plane_v1, right, up, view_dir, "#D3D3D3", "#BCBCBC", alpha=0.30, lw=0.65, zorder=1.1)
    _draw_plane_poly(ax_e, plane_gh, right, up, view_dir, "#CBCBCB", "#AAAAAA", alpha=0.25, lw=0.7, zorder=1.4)

    # 后侧棱柱黑线（zorder 低于费米面）
    for p0, p1 in all_edges:
        mid = 0.5 * (p0 + p1)
        if np.dot(mid, view_dir) < -0.06:
            _draw_seg_3d(ax_e, p0, p1, right, up, view_dir, color="#181818", lw=0.95, alpha=0.92, zorder=1.6)

    # 生成三维费米面三角面片并严格按观察深度与洋红切面前后拆分绘制
    tris, fn, base_rgb = _fermi_surface_mesh(teal_rgb, red_rgb, n_u=136, n_phi=192, phi0_deg=-8.0)
    shaded_rgb = _shade_faces(fn, base_rgb, view_dir)
    centers = tris.mean(axis=1)
    depth_c = centers @ view_dir
    side_mag = centers @ mag_normal  # >0 表示处于洋红平面朝观察者一侧（上方/前方）

    sx_t, sy_t, _ = _project_pts(tris, right, up, view_dir)
    polys_2d = np.stack([sx_t, sy_t], axis=-1)

    # 背面（被洋红平面覆盖的下半/后半部分）
    mask_back = side_mag < 0.0
    if np.any(mask_back):
        idx_b = np.argsort(depth_c[mask_back])
        col_b = PolyCollection(
            polys_2d[mask_back][idx_b],
            facecolors=shaded_rgb[mask_back][idx_b],
            edgecolors=shaded_rgb[mask_back][idx_b],
            linewidths=0.18,
            antialiased=True,
            zorder=2.5,
        )
        ax_e.add_collection(col_b)

    # 绘制半透明倾斜洋红切面（精准夹在费米面上下两枝之间！）
    _draw_plane_poly(ax_e, plane_mag, right, up, view_dir, mag_rgb, mag_edge, alpha=0.45, lw=1.05, zorder=3.5)

    # 平面内特征矢量：前左黑点 -> 原点 -> 后右深紫粗箭头
    pt_dot = -0.34 * m_u - 0.62 * m_v
    pt_org = np.array([0.0, 0.0, 0.0])
    pt_tip = 0.88 * m_u + 0.12 * m_v
    _draw_seg_3d(ax_e, pt_dot, pt_org, right, up, view_dir, color="#260A1C", lw=3.1, zorder=3.8)
    dx0, dy0, _ = _project_pts(pt_dot, right, up, view_dir)
    ax_e.scatter([dx0], [dy0], s=78, color="#000000", edgecolors="none", zorder=4.2)

    ox, oy, _ = _project_pts(pt_org, right, up, view_dir)
    tx, ty, _ = _project_pts(pt_tip, right, up, view_dir)
    arr_mag = FancyArrowPatch(
        (float(ox), float(oy)),
        (float(tx), float(ty)),
        arrowstyle="-|>,head_length=8.5,head_width=4.2",
        linewidth=3.2,
        color="#6E3B59",
        alpha=0.82,
        zorder=3.7,
    )
    ax_e.add_patch(arr_mag)

    # 正面（处于洋红平面朝观察者一侧的清晰上半费米面）
    mask_front = ~mask_back
    if np.any(mask_front):
        idx_f = np.argsort(depth_c[mask_front])
        col_f = PolyCollection(
            polys_2d[mask_front][idx_f],
            facecolors=shaded_rgb[mask_front][idx_f],
            edgecolors=shaded_rgb[mask_front][idx_f],
            linewidths=0.18,
            antialiased=True,
            zorder=4.5,
        )
        ax_e.add_collection(col_f)

    # 若下半区最底端在洋红切面前缘下方，重绘洋红切面前边缘使立体层次更锐利
    front_edge_0 = plane_mag[0]
    front_edge_1 = plane_mag[1]
    _draw_seg_3d(ax_e, front_edge_0, front_edge_1, right, up, view_dir, color=mag_edge, lw=1.05, alpha=0.85, zorder=4.8)

    # 前侧棱柱黑线（锐利清晰覆盖于切面之上）
    for p0, p1 in all_edges:
        mid = 0.5 * (p0 + p1)
        if np.dot(mid, view_dir) >= -0.06:
            _draw_seg_3d(ax_e, p0, p1, right, up, view_dir, color="#111111", lw=1.08, alpha=0.98, zorder=5.2)

    # 右侧视角下固定等比边界，确保不裁切切面与棱柱，并为下方晶轴留出呼吸空间
    ax_e.set_xlim(-1.24, 1.24)
    ax_e.set_ylim(-1.32, 0.98)
    ax_e.set_aspect("equal")

    # 左下角晶轴坐标三元组 (c, a, ab)，与六方棱柱底边清晰分离
    org_x, org_y = -0.66, -1.07
    triad_arrows = [
        (0.0, 0.28, "c", (-0.04, 0.02), "right", "center"),
        (0.30, 0.0, "ab", (0.02, -0.02), "left", "top"),
        (-0.14, -0.13, "a", (-0.015, -0.01), "right", "top"),
    ]
    for dx, dy, lbl, (ox_t, oy_t), ha, va in triad_arrows:
        ax_e.add_patch(
            FancyArrowPatch(
                (org_x, org_y),
                (org_x + dx, org_y + dy),
                arrowstyle="-|>,head_length=5.5,head_width=3.0",
                linewidth=1.25,
                color="#111111",
                mutation_scale=1.1,
                zorder=6.0,
            )
        )
        ax_e.text(
            org_x + dx + ox_t,
            org_y + dy + oy_t,
            f"${lbl}$",
            fontsize=15.0,
            color="#111111",
            ha=ha,
            va=va,
            zorder=6.2,
        )

    # 子图标签 d / e
    fig.text(0.062, 0.942, "d", fontsize=19, fontweight="bold", color="#111111", ha="left", va="top")
    fig.text(0.415, 0.942, "e", fontsize=19, fontweight="bold", color="#111111", ha="left", va="top")

    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
