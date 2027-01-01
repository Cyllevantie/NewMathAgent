# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_cmap_and_marker():
    """返回连续场色图及矢量点颜色，支持环境变量换色。"""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        marker_color = "#111111"
        return cmap, marker_color

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) < 2:
            pal = ["#2B5C8F", "#64B5CD", "#F2E28B", "#E67E22", "#B83227"]
        cmap = LinearSegmentedColormap.from_list("recolor_custom", pal, N=512)
        marker_color = pal[0]
        return cmap, marker_color

    # 精确还原原图 0–30 分段色图：
    # 0 深绿 -> 2 黄绿 -> 4.2 亮黄 -> 6 赭黄 -> 7.8 暗棕红 -> 9.6 暗红
    # -> 10.6 鲜红 -> 13 浅粉红 -> 15 纯白 -> 20 浅灰 -> 25 中灰 -> 30 深灰
    stops = [
        (0.000, "#005500"),
        (0.042, "#328800"),
        (0.088, "#9FD100"),
        (0.130, "#EFEF00"),
        (0.160, "#F5EB00"),
        (0.195, "#C7A60A"),
        (0.235, "#9C610B"),
        (0.285, "#831B06"),
        (0.322, "#6E0200"),
        (0.340, "#E40404"),
        (0.375, "#FF1818"),
        (0.425, "#FF7A7A"),
        (0.470, "#FFD4D4"),
        (0.500, "#FFFFFF"),
        (0.667, "#BFC0C0"),
        (0.833, "#7E7E7E"),
        (1.000, "#3A3A3A"),
    ]
    cmap = LinearSegmentedColormap.from_list("convection_exact", stops, N=512)
    return cmap, "#0000EA"


def _vortex_velocity(xx, yy, cx, cy, strength, radius, ellipticity=1.0, angle=0.0):
    """基于高斯流函数 psi = A * exp(-r^2 / (2*s^2)) 生成无散涡旋速度场。"""
    dx = xx - cx
    dy = yy - cy
    ca, sa = np.cos(angle), np.sin(angle)
    xr = ca * dx + sa * dy
    yr = (-sa * dx + ca * dy) * ellipticity
    inv_s2 = 1.0 / (radius * radius)
    r2 = (xr * xr + yr * yr) * inv_s2
    env = np.exp(-0.5 * r2)
    # 边界衰减确保四边近似不可穿透
    wall = np.sin(np.pi * np.clip(xx, 0.0, 1.0)) * np.sin(np.pi * np.clip(yy, 0.0, 1.0))
    dpsi_dxr = -strength * xr * inv_s2 * env
    dpsi_dyr = -strength * yr * inv_s2 * env * ellipticity
    dpsi_dx = ca * dpsi_dxr - sa * dpsi_dyr
    dpsi_dy = sa * dpsi_dxr + ca * dpsi_dyr
    # 无散速度 u = (dpsi/dy, -dpsi/dx) 乘墙面衰减窗口
    # 直接通过数值差分保证无散性更好，这里采用近似平滑窗口
    u = dpsi_dy * (0.28 + 0.72 * wall)
    v = -dpsi_dx * (0.28 + 0.72 * wall)
    return u, v


def _build_stream_velocity(xx, yy, seed=42):
    """构建多尺度无散对流速度场（含大尺度双主涡、上升/下沉羽流剪切与小尺度卷吸）。"""
    rng = np.random.default_rng(seed)

    # 通过叠加多个模态与局部涡旋构建流函数 psi，再做中心差分保证严格无散
    psi = np.zeros_like(xx)

    # 1. 大尺度与中尺度对流胞（自然满足四壁无穿透 psi=0）
    modes = [
        (1, 1, 0.16, 0.0),
        (2, 1, 0.13, 0.3),
        (3, 1, 0.09, -0.4),
        (2, 2, 0.08, 0.2),
        (4, 1, 0.055, 0.6),
        (3, 2, 0.06, -0.2),
        (5, 2, 0.042, 0.5),
        (4, 3, 0.036, -0.3),
        (6, 2, 0.028, 0.1),
        (5, 3, 0.025, 0.4),
    ]
    for mx, my, amp, ph in modes:
        sign = 1.0 if rng.random() > 0.45 else -1.0
        psi += sign * amp * np.sin(mx * np.pi * xx) * np.sin(my * np.pi * yy) * (
            0.75 + 0.25 * np.cos(ph + 0.4 * mx * yy)
        )

    # 2. 定向局部涡旋（塑造中部拉丝、右侧垂向条带、左上钩状羽流）
    eddies = [
        # (cx, cy, amp, rx, ry)
        (0.32, 0.72, 0.14, 0.11, 0.13),
        (0.45, 0.78, -0.11, 0.09, 0.14),
        (0.62, 0.68, 0.12, 0.10, 0.12),
        (0.20, 0.42, -0.10, 0.09, 0.11),
        (0.36, 0.48, 0.09, 0.10, 0.10),
        (0.54, 0.40, -0.09, 0.09, 0.12),
        (0.74, 0.52, 0.11, 0.09, 0.16),
        (0.84, 0.44, -0.10, 0.08, 0.18),
        (0.14, 0.68, -0.08, 0.08, 0.13),
        (0.28, 0.26, 0.075, 0.09, 0.08),
        (0.66, 0.27, -0.08, 0.08, 0.09),
        (0.48, 0.22, 0.065, 0.08, 0.08),
        (0.88, 0.72, 0.08, 0.07, 0.15),
    ]
    wall_env = np.sin(np.pi * xx) * np.sin(np.pi * yy)
    for cx, cy, amp, rx, ry in eddies:
        g = np.exp(-0.5 * (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2))
        psi += amp * g * wall_env

    # 3. 高频柔和随机微扰（产生丰富次级折叠与丝状分层）
    fine = rng.standard_normal(xx.shape)
    fine = gaussian_filter(fine, sigma=max(2.0, xx.shape[0] * 0.032))
    fine = fine / (np.std(fine) + 1e-8)
    psi += 0.028 * fine * (wall_env ** 0.85)

    # 严格零边界无散差分 u = dpsi/dy, v = -dpsi/dx
    dy = yy[1, 0] - yy[0, 0]
    dx = xx[0, 1] - xx[0, 0]
    u = np.gradient(psi, dy, axis=0)
    v = -np.gradient(psi, dx, axis=1)

    # 略微增强垂直向拉伸感（对流羽流特征）
    v *= 1.18
    u *= 0.88
    return u, v


def _generate_convection_field(n=360):
    """生成 1:1 质感的热化学组分涡旋对流云图场 (数值范围 0–30，实际主体 1.0–15.5)。"""
    xs = np.linspace(0.0, 1.0, n)
    ys = np.linspace(0.0, 1.0, n)
    xx, yy = np.meshgrid(xs, ys)

    # 1. 初始多层高频垂直分层 + 底部富集红层（经多步无散平流后自然折叠出满屏致密拉丝与羽流）
    y_warp = (
        yy
        + 0.045 * np.sin(2.0 * np.pi * xx + 0.3)
        + 0.032 * np.cos(5.0 * np.pi * xx - 0.7)
        + 0.020 * np.sin(9.0 * np.pi * xx + 1.2)
    )
    # 主背景：底部 ~10.8，下部 ~8.8，中部 ~6.4，上部 ~4.4，顶边微黄绿 ~3.0
    field0 = (
        3.95
        + 6.95 * np.exp(-((np.maximum(y_warp, 0.0) / 0.42) ** 1.35))
        - 1.05 * np.exp(-(((1.0 - yy) / 0.07) ** 2.0))
    )
    # 关键：叠加周期性竖向/斜向条带浓度扰动，经无散涡旋卷吸后会形成极真实的密集黄-赭-暗红折叠丝带
    field0 += 1.95 * np.sin(14.0 * np.pi * y_warp + 2.2 * np.sin(3.0 * np.pi * xx)) * np.exp(
        -(((yy - 0.48) / 0.38) ** 2)
    )
    field0 += 1.35 * np.cos(9.0 * np.pi * xx + 3.5 * yy) * (1.0 - 0.45 * yy)
    field0 += 1.15 * np.sin(18.0 * np.pi * xx - 4.0 * yy + 0.8) * np.exp(
        -(((yy - 0.38) / 0.32) ** 2)
    )
    # 顶部保留若干柔和黄绿带，但绝不出现大块暗绿死角
    field0 = np.clip(field0, 2.2, 13.0)

    # 2. 多阶段强拉伸半拉格朗日向后追踪（RK2），形成满屏紧凑的层流折叠、垂向条带与涡卷钩丝
    u1, v1 = _build_stream_velocity(xx, yy, seed=17)
    u2, v2 = _build_stream_velocity(xx, yy, seed=43)
    u3, v3 = _build_stream_velocity(xx, yy, seed=89)

    bx, by = xx.copy(), yy.copy()
    n_steps = 30
    dt = 0.022

    def _sample(arr, px, py):
        gx = np.clip(px * (n - 1), 0.0, n - 1)
        gy = np.clip(py * (n - 1), 0.0, n - 1)
        return map_coordinates(arr, [gy, gx], order=1, mode="nearest")

    for step in range(n_steps):
        frac = step / max(n_steps - 1, 1)
        w1 = np.cos(0.5 * np.pi * frac) ** 2
        w3 = np.sin(0.5 * np.pi * frac) ** 2
        w2 = 1.0 - 0.5 * (w1 + w3)

        ux = w1 * u1 + w2 * u2 + w3 * u3
        vy = w1 * v1 + w2 * v2 + w3 * v3

        vx1 = _sample(ux, bx, by)
        vy1 = _sample(vy, bx, by)
        mx = np.clip(bx - 0.5 * dt * vx1, 0.0, 1.0)
        my = np.clip(by - 0.5 * dt * vy1, 0.0, 1.0)

        vx2 = _sample(ux, mx, my)
        vy2 = _sample(vy, mx, my)
        bx = np.clip(bx - dt * vx2, 0.0, 1.0)
        by = np.clip(by - dt * vy2, 0.0, 1.0)

    field = _sample(field0, bx, by)

    # 3. 强化竖向色调梯度以匹配原图：
    #    - 上部 (y > 0.65)：亮黄底色贯穿密集的细长赭黄/红棕下沉钩丝与局部浅黄绿条纹
    #    - 中部 (0.20–0.65)：极其丰富的赭黄-棕红-鲜红交织漩涡丝带，穿插明亮黄色夹缝
    #    - 下部 (y < 0.18)：致密暗红-鲜红对流底层
    upper_lift = 1.0 - np.exp(-((yy / 0.58) ** 1.8))
    field = field - 0.55 * upper_lift * np.clip((field - 7.8) / 3.5, 0.0, 1.0)

    # 上缘柔和浅黄绿薄丝（值 ~2.5–3.2，不发暗黑绿）
    green_mask = np.exp(-(((1.0 - yy) / 0.055) ** 1.8)) * (
        0.5 + 0.5 * np.sin(9.0 * xx + 0.6)
    )
    field -= 0.72 * np.clip(green_mask, 0.0, 1.0)
    field -= 0.65 * np.exp(-(((xx - 0.86) / 0.036) ** 2 + ((yy - 0.80) / 0.13) ** 2))
    field -= 0.52 * np.exp(-(((xx - 0.12) / 0.035) ** 2 + ((yy - 0.88) / 0.08) ** 2))

    # 4. 少量有机融合的对流液滴头（经平流掩膜微调边缘，不显生硬贴片）
    def _add_organic_blob(cx, cy, rx, ry, val, weight=0.82):
        nonlocal field
        r2 = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
        w = weight * np.exp(-0.5 * (r2 ** 1.45))
        field = field * (1.0 - w) + val * w

    # 细长红棕尾丝辅助连接，使液滴与对流丝自然衔接
    def _add_tendril(pts, width, val, weight=0.72):
        nonlocal field
        ts = np.linspace(0.0, 1.0, 90)
        p = np.asarray(pts)
        idx = np.linspace(0.0, 1.0, len(p))
        tx = np.interp(ts, idx, p[:, 0])
        ty = np.interp(ts, idx, p[:, 1])
        d2 = np.min((xx[..., None] - tx) ** 2 + (yy[..., None] - ty) ** 2, axis=-1)
        w = weight * np.exp(-d2 / (width ** 2))
        field = np.maximum(field, field * (1.0 - w) + val * w)

    _add_tendril([(0.36, 0.73), (0.37, 0.83), (0.40, 0.96)], 0.011, 9.0, 0.68)
    _add_organic_blob(0.36, 0.73, 0.025, 0.028, 9.4, 0.85)

    _add_tendril([(0.22, 0.36), (0.16, 0.45), (0.10, 0.54)], 0.009, 9.4, 0.72)
    _add_organic_blob(0.22, 0.36, 0.021, 0.024, 10.6, 0.85)
    _add_organic_blob(0.22, 0.36, 0.010, 0.011, 11.9, 0.75)

    _add_tendril([(0.65, 0.28), (0.67, 0.40), (0.70, 0.50)], 0.010, 9.3, 0.62)
    _add_organic_blob(0.65, 0.28, 0.022, 0.026, 10.4, 0.82)
    _add_organic_blob(0.69, 0.50, 0.019, 0.022, 10.0, 0.78)

    # 5. 底部紧凑致密红层（y ≈ 0–0.15）+ 波浪状窄幅浅粉-白高浓度底池（y < 0.048）
    rng = np.random.default_rng(123)
    edge_noise = gaussian_filter(rng.standard_normal(n), sigma=4.5)
    edge_noise /= np.std(edge_noise) + 1e-8
    red_top = (
        0.125
        + 0.036 * np.sin(3.5 * np.pi * xx + 0.6)
        + 0.024 * np.cos(8.5 * np.pi * xx - 0.5)
        + 0.016 * edge_noise
    )
    red_mask = 1.0 / (1.0 + np.exp((yy - red_top) / 0.022))
    red_val = 10.25 + 1.0 * np.exp(-(((yy - 0.035) / 0.055) ** 2))
    field = np.maximum(field, field * (1.0 - 0.90 * red_mask) + red_val * 0.90 * red_mask)

    # 左右两侧薄红边壁边界层
    left_wall = np.exp(-((xx / 0.014) ** 1.7)) * (0.45 + 0.55 * (1.0 - yy))
    right_wall = np.exp(-(((1.0 - xx) / 0.014) ** 1.7)) * (0.45 + 0.55 * (1.0 - yy))
    wall_red = np.clip(left_wall + right_wall, 0.0, 1.0)
    field = field * (1.0 - 0.70 * wall_red) + 10.0 * 0.70 * wall_red

    # 窄幅波浪形浅粉-白色底池（仅占底部左侧 y < 0.052，顶部有起伏尖角）
    pool_top = (
        0.026
        + 0.026 * np.exp(-(((xx - 0.36) / 0.14) ** 2))
        + 0.014 * np.exp(-(((xx - 0.62) / 0.09) ** 2))
        + 0.008 * np.sin(20.0 * xx + 0.4)
    )
    pool_x_env = (1.0 / (1.0 + np.exp(-(xx - 0.06) / 0.022))) * (
        1.0 / (1.0 + np.exp((xx - 0.80) / 0.030))
    )
    pool_mask = (1.0 / (1.0 + np.exp((yy - pool_top) / 0.008))) * pool_x_env
    pool_val = 13.7 + 1.15 * np.exp(-((yy / 0.022) ** 1.4)) + 0.35 * np.sin(28.0 * xx)
    field = field * (1.0 - pool_mask) + pool_val * pool_mask

    # 中下部夹断白色小囊泡 (x≈0.51, y≈0.15)
    _add_organic_blob(0.51, 0.155, 0.016, 0.020, 14.3, 0.90)
    _add_organic_blob(0.525, 0.138, 0.012, 0.011, 13.2, 0.80)

    # 柔和去锯齿同时保持锋利层流细丝纹理
    field = gaussian_filter(field, sigma=0.42)
    return np.clip(field, 1.9, 15.5)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, marker_color = _build_cmap_and_marker()
    field = _generate_convection_field(n=360)

    # 画布尺寸精确匹配原图宽高比 403x336 (AR = 1.1994)
    fig = plt.figure(figsize=(4.836, 4.032), dpi=240, facecolor="#FFFFFF")

    # 正方形主云图轴 + 紧贴右侧的细长垂直色条轴
    ax = fig.add_axes([0.100, 0.140, 0.540, 0.648])
    cax = fig.add_axes([0.654, 0.140, 0.032, 0.648])

    im = ax.imshow(
        field,
        origin="lower",
        extent=[0.0, 1.0, 0.0, 1.0],
        cmap=cmap,
        vmin=0.0,
        vmax=30.0,
        interpolation="bicubic",
        aspect="auto",
    )

    # 叠加规则网格蓝色速度示踪点（模拟极低速对流矢量场）
    ng = 19
    gx = np.linspace(0.012, 0.988, ng)
    gy = np.linspace(0.012, 0.988, ng)
    gxx, gyy = np.meshgrid(gx, gy)
    ax.scatter(
        gxx.ravel(),
        gyy.ravel(),
        s=2.6,
        c=marker_color,
        edgecolors="none",
        alpha=0.92,
        zorder=4,
    )

    # 原图特征细节：极少数稍明显的速度示踪点与底部中央微小箭头
    ax.scatter([0.205, 0.405, 0.752], [0.232, 0.068, 0.232], s=8.0, c=marker_color, zorder=5)
    ax.annotate(
        "",
        xy=(0.482, 0.072),
        xytext=(0.448, 0.036),
        arrowprops=dict(arrowstyle="-|>", color=marker_color, lw=1.2, mutation_scale=7.5),
        zorder=6,
    )

    # 无刻度线，四边细黑实线框
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(1.0)

    # 左上角粗体子图标签 I
    fig.text(
        0.103,
        0.812,
        "I",
        fontsize=20,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="bottom",
    )

    # 垂直色条 (0–30)，刻度横线贯穿色条内部，数值靠右排列
    cbar = fig.colorbar(im, cax=cax, orientation="vertical")
    ticks = [0, 5, 10, 15, 20, 25, 30]
    cbar.set_ticks(ticks)
    cbar.set_ticklabels([str(t) for t in ticks])
    cbar.outline.set_edgecolor("#111111")
    cbar.outline.set_linewidth(0.95)
    cbar.ax.tick_params(
        axis="y",
        which="both",
        length=0,
        pad=5.5,
        labelsize=16.5,
        colors="#111111",
    )
    # 在色条内部绘制 5/10/15/20/25 细黑水平分割刻度线
    for tv in ticks[1:-1]:
        cax.axhline(tv, color="#111111", linewidth=0.95, zorder=5)

    # 脱敏中文化色条标题（竖排自下而上）
    cax.text(
        4.35,
        15.0,
        "组分含量 (%)",
        rotation=90,
        fontsize=16.5,
        color="#111111",
        ha="center",
        va="center",
    )

    # 隐形对角锚点，配合 bbox_inches="tight" 锁定输出纵横比与原图 1:1 一致
    fig.text(0.002, 0.002, ".", fontsize=1, color=(1.0, 1.0, 1.0, 0.004))
    fig.text(0.998, 0.998, ".", fontsize=1, color=(1.0, 1.0, 1.0, 0.004))

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
