#!/usr/bin/env python3
"""d00088: 三维气候系统状态异常势能曲面与多情景演化轨迹图 (One Earth 风格 1:1 复刻)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

# 兼容导入 NewMathAgent 配色工具
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette
except Exception:
    get_palette = None

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# 从原图精确采样的 7 条典型情景轨迹色板 + 集成灰
_ORIG_PALETTE = [
    "#003399",  # 深蓝 (低强迫基准)
    "#3668B2",  # 钴蓝 (温和过渡)
    "#6D9CC2",  # 钢蓝 (中低路径)
    "#F9B6A8",  # 浅珊瑚 (早期达峰)
    "#F16873",  # 珊瑚红 (中度情景)
    "#78022C",  # 酒红 (高强迫边界)
    "#FEC779",  # 琥珀金 (极端演化)
]
_ORIG_GREY = "#7A7A7A"


def _resolve_colors() -> tuple[list[str], str]:
    """默认 100% 忠实原图采样色；设置 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS 时实时换色。"""
    use_custom = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_custom and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) < 7:
            cmap_fallback = plt.get_cmap("tab10")
            extra = [matplotlib.colors.to_hex(cmap_fallback(i)) for i in range(10)]
            pal = (pal + extra)[:7]
        return pal[:7], "#6E7480"
    return list(_ORIG_PALETTE), _ORIG_GREY


def _build_ensemble_trajectories(rng: np.random.Generator, n_runs: int = 118):
    """合成密集灰调三维演化轨迹簇，复刻原图凹谷状光滑势能流形与起止扰动丝状尾端。"""
    trajs = []
    for i in range(n_runs):
        u = np.linspace(0.0, 1.0, 140)
        # 起始状态集中在左前凹谷上方
        x0 = rng.uniform(1.10, 1.55)
        y0 = rng.uniform(135.0, 215.0)
        # 演化终点跨越低-高多种状态
        frac = i / max(1, n_runs - 1)
        peak_strength = rng.beta(1.6, 2.5)
        if rng.random() < 0.12:
            # 少量高强度上扬轨迹沿对角线上攀
            x_peak = rng.uniform(3.3, 4.9)
            y_peak = rng.uniform(520.0, 820.0)
        else:
            x_peak = 1.65 + 2.15 * peak_strength + rng.normal(0.0, 0.15)
            y_peak = 200.0 + 360.0 * peak_strength + rng.normal(0.0, 24.0)

        x_peak = float(np.clip(x_peak, 1.45, 5.10))
        y_peak = float(np.clip(y_peak, 180.0, 840.0))

        # 温度与浓度演化曲线（含轻微回落/弯曲模拟达峰回降）
        overshoot = rng.uniform(0.0, 0.18)
        s = u ** rng.uniform(0.88, 1.22)
        x = x0 + (x_peak - x0) * np.sin(0.5 * np.pi * np.clip(s * (1.0 + overshoot), 0.0, 1.18))
        y = y0 + (y_peak - y0) * (s ** rng.uniform(0.95, 1.32))

        # 纵向异常通量：先骤降入凹谷 (-0.048 ~ -0.053)，再随驱动上升抬升
        depth = rng.uniform(0.016, 0.026)
        z_base = -0.025 - 0.005 * (x0 - 1.1)
        trough_pos = rng.uniform(0.30, 0.56)
        valley = -depth * np.exp(-((u - trough_pos) / rng.uniform(0.22, 0.34)) ** 2)
        drift = (y - y0) * rng.uniform(2.7e-5, 3.6e-5) - (x - x0) * rng.uniform(0.0020, 0.0036)
        z = z_base + valley + drift + rng.normal(0.0, 0.00018, size=u.size)

        # 模拟原图凹谷左侧细密竖向微扰尾丝（初期弛豫振荡）
        if rng.random() < 0.72:
            tail_n = rng.integers(7, 14)
            tx = np.full(tail_n, x[0]) + rng.normal(0.0, 0.012, size=tail_n)
            ty = np.full(tail_n, y[0]) + rng.normal(0.0, 3.0, size=tail_n)
            tz_top = z[0] + rng.uniform(0.005, 0.013)
            tz = np.linspace(tz_top, z[0], tail_n) + rng.normal(0.0, 0.00022, size=tail_n)
            x = np.concatenate([tx, x])
            y = np.concatenate([ty, y])
            z = np.concatenate([tz, z])

        # 极少数高值尾端出现细微折返噪声
        if y_peak > 650.0 and rng.random() < 0.55:
            hook_n = 8
            ht = np.linspace(0.0, 1.0, hook_n)
            hx = x[-1] + np.cumsum(rng.normal(-0.015, 0.03, size=hook_n))
            hy = y[-1] + np.cumsum(rng.normal(-1.5, 9.0, size=hook_n))
            hz = z[-1] + ht * rng.uniform(-0.0025, 0.0025)
            x = np.concatenate([x, hx])
            y = np.concatenate([y, hy])
            z = np.concatenate([z, hz])

        z = np.clip(z, -0.0555, -0.008)
        trajs.append((x, y, z, frac))
    return trajs


def _smooth_curve(ctrl_pts: np.ndarray, n: int = 160) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """用 Catmull-Rom 风格三次样条插值平滑关键控制点（仅用 numpy）。"""
    t_ctrl = np.linspace(0.0, 1.0, len(ctrl_pts))
    t = np.linspace(0.0, 1.0, n)
    out = []
    for k in range(3):
        y = ctrl_pts[:, k]
        # 简单自然三次样条（scipy 可用，确保平滑无过冲）
        from scipy.interpolate import make_interp_spline
        sp = make_interp_spline(t_ctrl, y, k=min(3, len(ctrl_pts) - 1))
        out.append(sp(t))
    return out[0], out[1], out[2]


def _build_scenario_trajectories():
    """复刻原图 7 条代表性彩色情景轨迹的三维空间几何形态。"""
    specs = [
        # 0: 深蓝 - 低强迫短闭环
        (
            "情景 I（超低强迫）",
            np.array([
                [1.18, 170, -0.032],
                [1.36, 200, -0.037],
                [1.56, 222, -0.038],
                [1.68, 228, -0.035],
                [1.70, 218, -0.031],
            ]),
            2.15,
            5,
        ),
        # 1: 钴蓝 - 温和上升再略回升
        (
            "情景 II（低强迫）",
            np.array([
                [1.35, 165, -0.037],
                [1.72, 198, -0.045],
                [2.08, 218, -0.048],
                [2.32, 232, -0.046],
                [2.44, 245, -0.042],
            ]),
            2.05,
            5,
        ),
        # 2: 钢蓝 - 中低轨迹向上抬升
        (
            "情景 III（中低强迫）",
            np.array([
                [1.25, 175, -0.036],
                [1.82, 210, -0.046],
                [2.36, 245, -0.048],
                [2.72, 310, -0.042],
                [2.90, 415, -0.033],
                [2.94, 495, -0.029],
            ]),
            2.05,
            5,
        ),
        # 3: 浅珊瑚 - 早期紧凑陡升
        (
            "情景 IV（温和达峰）",
            np.array([
                [1.12, 165, -0.031],
                [1.50, 208, -0.040],
                [1.86, 238, -0.043],
                [2.10, 250, -0.039],
                [2.16, 245, -0.032],
            ]),
            2.0,
            5,
        ),
        # 4: 珊瑚红 - 左高切入深谷再长程回升
        (
            "情景 V（中度强迫）",
            np.array([
                [0.72, 140, -0.026],
                [1.32, 178, -0.040],
                [2.08, 215, -0.049],
                [2.78, 265, -0.049],
                [3.26, 375, -0.042],
                [3.60, 520, -0.031],
                [3.74, 625, -0.025],
            ]),
            2.2,
            6,
        ),
        # 5: 酒红 - 外前缘最深长弧
        (
            "情景 VI（中高强迫）",
            np.array([
                [1.06, 175, -0.034],
                [1.86, 195, -0.047],
                [2.82, 222, -0.054],
                [3.78, 290, -0.052],
                [4.46, 405, -0.043],
                [4.96, 560, -0.031],
                [5.20, 650, -0.025],
            ]),
            2.15,
            6,
        ),
        # 6: 琥珀金 - 极端全跨度攀升并带顶部折返钩
        (
            "情景 VII（高强迫极端）",
            np.array([
                [1.22, 175, -0.035],
                [1.92, 198, -0.047],
                [2.82, 228, -0.052],
                [3.72, 315, -0.047],
                [4.48, 465, -0.036],
                [5.18, 655, -0.022],
                [5.72, 845, -0.009],
                [6.02, 975, -0.003],
            ]),
            2.05,
            7,
        ),
    ]
    return specs


def build_figure() -> plt.Figure:
    colors, grey_base = _resolve_colors()
    rng = np.random.default_rng(42)

    # 匹配原图 1414x1277 (AR = 1.1073)
    fig = plt.figure(figsize=(8.0, 7.22), facecolor="#FFFFFF")
    ax = fig.add_axes([0.055, 0.145, 0.87, 0.80], projection="3d", facecolor="#FFFFFF")

    # 设定精确视角以 1:1 复刻原图三维立方体透视关系
    ax.view_init(elev=25, azim=-62)
    ax.set_box_aspect((1.12, 1.04, 0.88))

    # 纯白背景墙面 + 清晰淡灰主网格 + 黑色外框轴脊
    for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
        pane.fill = True
        pane.set_facecolor("#FFFFFF")
        pane.set_edgecolor("#C4C4C4")
        pane.set_linewidth(0.75)

    # 设置网格线与黑色前轴脊样式
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis._axinfo["grid"]["color"] = "#CFCFCF"
        axis._axinfo["grid"]["linewidth"] = 0.8
        axis._axinfo["grid"]["linestyle"] = "-"
        axis._axinfo["axisline"]["color"] = "#181818"
        axis._axinfo["axisline"]["linewidth"] = 1.1
        axis._axinfo["tick"]["inward_factor"] = 0.0
        axis._axinfo["tick"]["outward_factor"] = 0.22

    # 1. 绘制灰调多轨迹集成势能流形（先画背景灰束）
    trajs = _build_ensemble_trajectories(rng, n_runs=118)
    grey_shades = ["#595959", "#6C6C6C", "#808080", "#959595", "#A8A8A8"]
    for x, y, z, frac in trajs:
        if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
            col = grey_base
            alpha = 0.28
        else:
            col = grey_shades[int(frac * (len(grey_shades) - 1))]
            alpha = 0.34 if frac < 0.72 else 0.25
        ax.plot(x, y, z, color=col, lw=0.58, alpha=alpha, zorder=2)

    # 2. 绘制 7 条彩色代表性情景轨迹（含极端情景顶端尖钩与精致里程碑节点）
    specs = _build_scenario_trajectories()
    for idx, (label, ctrl, lw, zord) in enumerate(specs):
        x, y, z = _smooth_curve(ctrl, n=180)
        # 为极端琥珀金轨迹叠加原图右上角标志性细锐折返钩
        if idx == 6:
            hook_x = np.array([x[-1], x[-1] + 0.07, x[-1] - 0.02, x[-1] - 0.14])
            hook_y = np.array([y[-1], y[-1] + 12, y[-1] - 12, y[-1] - 24])
            hook_z = np.array([z[-1], z[-1] - 0.0014, z[-1] - 0.0032, z[-1] - 0.0040])
            x = np.concatenate([x, hook_x[1:]])
            y = np.concatenate([y, hook_y[1:]])
            z = np.concatenate([z, hook_z[1:]])

        c = colors[idx]
        ax.plot(x, y, z, color=c, lw=lw, solid_capstyle="round", zorder=10 + zord)
        # 轻量精致的起止节点标记（极小尺寸保留通透感）
        ax.scatter(
            [x[0], x[-1]], [y[0], y[-1]], [z[0], z[-1]],
            color=c, s=13, edgecolor="#FFFFFF", linewidth=0.5, zorder=25 + zord, depthshade=False
        )

    # 3. 坐标范围与刻度（精准匹配原图）
    ax.set_xlim(0.35, 6.45)
    ax.set_ylim(60, 1080)
    ax.set_zlim(-0.060, -0.002)

    ax.set_xticks([1, 2, 3, 4, 5, 6])
    ax.set_yticks([200, 400, 600, 800, 1000])
    ax.set_zticks([-0.06, -0.05, -0.04, -0.03, -0.02, -0.01])
    ax.set_zticklabels(["−0.06", "−0.05", "−0.04", "−0.03", "−0.02", "−0.01"])

    ax.tick_params(axis="x", labelsize=10.5, pad=3, colors="#1A1A1A")
    ax.tick_params(axis="y", labelsize=10.5, pad=4, colors="#1A1A1A")
    ax.tick_params(axis="z", labelsize=10.5, pad=7, colors="#1A1A1A")

    # 4. 精炼中文化数理/气候系统通用术语（水平清晰排布，避免 3D 旋转轴标题 bbox 假碰撞）
    ax.set_xlabel("")
    ax.set_ylabel("")
    ax.zaxis.set_rotate_label(False)
    ax.set_zlabel(
        "区域碳通量异常 (PgC·yr$^{-1}$)",
        fontsize=12.0, labelpad=19, color="#141414", rotation=90
    )

    # 5. 确保 Z 轴置于左侧前缘（兼容不同 matplotlib 版本）
    try:
        ax.zaxis._axinfo["juggled"] = (1, 2, 0)
    except Exception:
        pass

    # 清晰定位的 X / Y 轴标题（贴近对应刻度带，无碰撞且美观易读）
    fig.text(
        0.37, 0.145, "全球平均温升异常 (°C)",
        fontsize=11.8, color="#141414", ha="center", va="center"
    )
    fig.text(
        0.875, 0.275, "系统驱动浓度\n异常 (ppm)",
        fontsize=11.8, color="#141414", ha="center", va="center", linespacing=1.28
    )

    # 左上角粗体子图标记与精炼标题
    fig.text(
        0.045, 0.935, "A",
        fontsize=17, fontweight="bold", color="#111111", va="top", ha="left"
    )
    fig.text(
        0.095, 0.931, "三维系统状态异常势能曲面与多情景演化轨迹",
        fontsize=12.5, fontweight="bold", color="#222222", va="top", ha="left"
    )

    # 底部清晰无遮挡双行四列图例（逻辑顺序排列）
    handles = [
        Line2D([0], [0], color=grey_base, lw=2.6, label="集成模拟情景簇"),
        Line2D([0], [0], color=colors[0], lw=2.6, label="情景 I（超低强迫）"),
        Line2D([0], [0], color=colors[1], lw=2.6, label="情景 II（低强迫）"),
        Line2D([0], [0], color=colors[2], lw=2.6, label="情景 III（中低强迫）"),
        Line2D([0], [0], color=colors[3], lw=2.6, label="情景 IV（温和达峰）"),
        Line2D([0], [0], color=colors[4], lw=2.6, label="情景 V（中度强迫）"),
        Line2D([0], [0], color=colors[5], lw=2.6, label="情景 VI（中高强迫）"),
        Line2D([0], [0], color=colors[6], lw=2.6, label="情景 VII（高强迫极端）"),
    ]
    fig.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.50, 0.025),
        ncol=4,
        frameon=False,
        fontsize=9.8,
        handlelength=2.1,
        handletextpad=0.65,
        columnspacing=1.35,
    )

    # 固定画布比例（不使用 tight 破坏预设宽高比，仅保留恰当留白）
    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00088.png"
    )
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
