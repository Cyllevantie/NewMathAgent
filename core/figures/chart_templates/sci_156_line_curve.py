# -*- coding: utf-8 -*-
"""
d00156: 多倾角参数堆叠周期振荡波形曲线簇 (Nature 1:1 复刻)
原始参考图: lib1_08730_p03.png (732×907, ar=0.807)
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors(default_colors):
    """默认严格使用原图精确配色；环境变量换色模式下实时重着色。"""
    n = len(default_colors)
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = (
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [cmap(v) for v in np.linspace(0.06, 0.94, n)]
    if pal_env:
        pal = get_palette("auto")
        if pal:
            return [pal[i % len(pal)] for i in range(n)]
    return list(default_colors)


def build_waveforms():
    """构建 12 条多倾角参数 (θ, φ) 堆叠的 1/H 周期拍频振荡曲线。"""
    rng = np.random.default_rng(15603)
    h = np.linspace(22.0, 41.0, 2600)
    inv_h = 1.0 / h

    # 顺序：由上 (y≈3.75) 至下 (y≈0.00)，与原图 12 条曲线逐一对应
    specs = [
        # (offset, hex_color, theta, phi, components, noise_amp, tail_kick)
        # components: list of (amp, F1, phase1, alpha_dingle, F2_beat_or_0, phase2)
        (
            3.748, "#4249B1", 76.7, 72.5,
            [(0.015, 3280.0, 0.4, 24.0, 0.0, 0.0)],
            0.0045,
            [(26.2, 0.35, 0.026, 3300.0, 0.5), (32.0, 0.50, 0.024, 3250.0, 1.2),
             (35.8, 0.70, 0.016, 3150.0, 0.2), (40.82, 0.36, 0.088, 3200.0, -1.0)],
        ),
        (
            3.568, "#467DF4", 77.0, 68.6,
            [(0.040, 3260.0, 1.1, 20.0, 3400.0, 0.3)],
            0.0045,
            [(26.4, 0.45, 0.024, 3320.0, 0.7), (31.8, 0.70, 0.026, 3200.0, 1.8),
             (40.95, 0.24, -0.055, 2900.0, 0.0)],
        ),
        (
            3.424, "#31AFF5", 77.9, 60.7,
            [(0.125, 3240.0, 2.0, 48.0, 3360.0, 0.8)],
            0.0045,
            [(40.98, 0.20, -0.035, 3000.0, 0.2)],
        ),
        (
            3.230, "#18D9C8", 78.6, 55.8,
            [(0.34, 3230.0, 0.6, 52.0, 3255.0, 0.6)],
            0.005,
            [],
        ),
        (
            2.978, "#0DCD67", 79.3, 50.8,
            [(0.14, 3220.0, 1.8, 44.0, 3385.0, -0.5)],
            0.005,
            [(40.95, 0.25, 0.030, 3100.0, 0.1)],
        ),
        (
            2.763, "#40DC00", 80.7, 42.9,
            [(0.24, 3225.0, 0.3, 44.0, 3395.0, 1.9)],
            0.006,
            [(40.95, 0.22, 0.095, 3000.0, 0.4)],
        ),
        (
            2.489, "#CEEC0A", 81.9, 36.2,
            [(0.40, 3235.0, 2.5, 50.0, 3270.0, 2.0)],
            0.006,
            [(40.97, 0.22, 0.075, 2950.0, 0.0)],
        ),
        (
            2.108, "#E9D539", 83.2, 29.4,
            [(0.52, 3230.0, 1.2, 52.0, 3280.0, 0.9)],
            0.006,
            [],
        ),
        (
            1.309, "#FEA933", 84.8, 21.8,
            [(0.78, 3215.0, 0.9, 55.0, 3425.0, 2.1)],
            0.006,
            [],
        ),
        (
            0.662, "#F8721C", 85.9, 15.6,
            [(0.74, 3210.0, 2.1, 56.0, 3390.0, -0.6)],
            0.005,
            [],
        ),
        (
            0.201, "#DF3F08", 87.2, 8.9,
            [(0.38, 3215.0, 0.2, 58.0, 3415.0, 1.4)],
            0.0045,
            [],
        ),
        (
            0.000, "#B41B01", 88.5, 2.4,
            [(0.16, 3225.0, 1.5, 62.0, 0.0, 0.0)],
            0.004,
            [],
        ),
    ]

    # 高场端轻微指数抑制与包络，确保左侧 22–25 T 平直带微噪声，右侧 26–41 T 清晰增长
    curves = []
    for idx, (offset, color, theta, phi, comps, noise_amp, bursts) in enumerate(specs):
        y = np.zeros_like(h)
        for amp, f1, ph1, alpha, f2, ph2 in comps:
            # 经典的 Dingle 衰减包络 exp(-alpha / H) 归一化到 H=38 T
            env = np.exp(-alpha * (1.0 / h - 1.0 / 38.0))
            # 低场平滑淡入，保持 22–25 T 平直
            env *= 1.0 / (1.0 + np.exp(-(h - 26.2) / 1.4))
            if idx == 11:
                env *= 1.0 / (1.0 + np.exp(-(h - 31.5) / 2.2))
            if idx in (8, 9):
                env *= 1.0 / (1.0 + np.exp(-(h - 27.5) / 1.6))
            if idx == 10:
                env *= 1.0 / (1.0 + np.exp(-(h - 28.0) / 1.8))

            # 拍频叠加
            if f2 > 0:
                carrier = 0.62 * np.sin(2.0 * np.pi * f1 * inv_h + ph1) + 0.38 * np.sin(
                    2.0 * np.pi * f2 * inv_h + ph2
                )
            else:
                carrier = np.sin(2.0 * np.pi * f1 * inv_h + ph1)

            # 按 H=38 处的包络值归一化幅度
            y += amp * env * carrier * np.exp(-alpha * (1.0 / 38.0) * 0.0) * 0.36

        # 局部高场/拍频波包微调（还原原图曲线 1,2,9,10,11 的标志性波峰与尾端跳变）
        for center, width, b_amp, b_freq, b_ph in bursts:
            g = np.exp(-0.5 * ((h - center) / width) ** 2)
            if b_freq > 0 and center < 40.9:
                y += b_amp * g * np.sin(2.0 * np.pi * b_freq * inv_h + b_ph)
            else:
                # 尾端尖锐脉冲（如橙色曲线 41 T 处陡降、顶部蓝紫曲线 40.8 T 处小波包）
                if center >= 40.9:
                    y += b_amp * g * np.cos(0.4 * (h - center) / width)
                else:
                    y += b_amp * g * np.sin(2.0 * np.pi * b_freq * inv_h + b_ph)

        # 对顶部两条小幅曲线做局部节点调制，使其呈现稀疏微弱波包
        if idx == 0:
            y *= 0.62
        elif idx == 1:
            y *= 0.58
        elif idx == 3:
            # 第 4 条青绿色曲线平滑均匀增长
            env4 = np.exp(-62.0 * (1.0 / h - 1.0 / 40.0)) * (
                1.0 / (1.0 + np.exp(-(h - 24.8) / 1.5))
            )
            y = 0.115 * env4 * np.sin(2.0 * np.pi * 3230.0 * inv_h + 0.5)
        elif idx == 6:
            # 第 7 条黄绿色曲线平滑增长
            env7 = np.exp(-52.0 * (1.0 / h - 1.0 / 40.0)) * (
                1.0 / (1.0 + np.exp(-(h - 24.5) / 1.4))
            )
            y = (
                0.132 * env7 * np.sin(2.0 * np.pi * 3235.0 * inv_h + 1.8)
                + 0.055 * np.exp(-0.5 * ((h - 40.96) / 0.14) ** 2)
            )
        elif idx == 7:
            # 第 8 条明黄曲线平滑增长，39–40 T 略达峰值
            env8 = np.exp(-56.0 * (1.0 / h - 1.0 / 39.5)) * (
                1.0 / (1.0 + np.exp(-(h - 25.0) / 1.5))
            )
            y = (
                0.172 * env8 * np.sin(2.0 * np.pi * 3230.0 * inv_h + 1.1)
                * (1.0 - 0.16 * np.exp(-0.5 * ((h - 41.0) / 0.8) ** 2))
            )
        elif idx == 8:
            # 第 9 条琥珀橙色：显著三拍包络（32.8 / 35.8 / 39.2 T 三个明显波腹 + 41 T 陡降）
            env9 = np.exp(-52.0 * (1.0 / h - 1.0 / 39.5)) * (
                1.0 / (1.0 + np.exp(-(h - 26.5) / 1.6))
            )
            beat9 = (
                0.56 * np.exp(-0.5 * ((h - 32.8) / 1.35) ** 2)
                + 0.84 * np.exp(-0.5 * ((h - 35.7) / 1.35) ** 2)
                + 0.96 * np.exp(-0.5 * ((h - 39.0) / 1.55) ** 2)
                + 0.24 * env9
            )
            y = 0.248 * beat9 * np.sin(2.0 * np.pi * 3215.0 * inv_h + 0.9)
            # 40.78 T 高峰与 41.02 T 陡峭下行尾翼
            y += 0.24 * np.exp(-0.5 * ((h - 40.78) / 0.12) ** 2)
            y -= 0.56 * np.exp(-0.5 * ((h - 41.02) / 0.09) ** 2)
        elif idx == 9:
            # 第 10 条橙红色：三个递进波腹（31.2 / 34.6 / 38.6 T）
            beat10 = (
                0.44 * np.exp(-0.5 * ((h - 31.1) / 1.35) ** 2)
                + 0.84 * np.exp(-0.5 * ((h - 34.5) / 1.45) ** 2)
                + 1.00 * np.exp(-0.5 * ((h - 38.6) / 1.75) ** 2)
                + 0.08 * (1.0 / (1.0 + np.exp(-(h - 26.5) / 1.5)))
            )
            y = 0.245 * beat10 * np.sin(2.0 * np.pi * 3210.0 * inv_h + 2.0)
        elif idx == 10:
            # 第 11 条砖红色：30.8 T 小起伏，38.2 T 明显波腹
            beat11 = (
                0.22 * np.exp(-0.5 * ((h - 30.8) / 1.7) ** 2)
                + 0.96 * np.exp(-0.5 * ((h - 38.2) / 1.85) ** 2)
                + 0.07 * (1.0 / (1.0 + np.exp(-(h - 27.5) / 1.4)))
            )
            y = 0.155 * beat11 * np.sin(2.0 * np.pi * 3215.0 * inv_h + 0.3)
        elif idx == 11:
            # 第 12 条深暗红：微弱规律振荡
            env12 = np.exp(-52.0 * (1.0 / h - 1.0 / 40.5)) * (
                1.0 / (1.0 + np.exp(-(h - 31.0) / 2.2))
            )
            y = 0.044 * env12 * np.sin(2.0 * np.pi * 3225.0 * inv_h + 1.5)

        noise = rng.normal(0.0, noise_amp, size=h.shape)
        # 略微平滑随机噪点，模拟仪器采集纹理
        kernel = np.array([0.2, 0.6, 0.2])
        noise = np.convolve(noise, kernel, mode="same")

        curves.append({
            "h": h,
            "y": offset + y + noise,
            "offset": offset,
            "color": color,
            "theta": theta,
            "phi": phi,
        })
    return curves


def make_figure(out_png: Path):
    curves = build_waveforms()
    default_colors = [c["color"] for c in curves]
    colors = resolve_colors(default_colors)

    # 原图宽高 732×907 (ar = 0.80706)
    fig = plt.figure(figsize=(5.49, 6.80), facecolor="#FFFFFF")
    # 精准对齐原图坐标系边界 (left≈156/732=0.213, right≈678/732=0.926, bottom≈264/907=0.291, top≈0.942)
    ax = fig.add_axes([0.195, 0.290, 0.745, 0.642])
    ax.set_facecolor("#FFFFFF")

    # 逐条绘制 12 条堆叠振荡曲线
    for c, col in zip(curves, colors):
        ax.plot(
            c["h"],
            c["y"],
            color=col,
            linewidth=1.55,
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=3,
        )

    # 坐标范围与刻度（严格 1:1 对应原图）
    ax.set_xlim(21.0, 42.0)
    ax.set_ylim(-0.25, 4.08)
    ax.set_xticks([25, 30, 35, 40])
    ax.set_yticks([0, 1, 2, 3, 4])
    ax.set_yticklabels(["0", "1.0", "2.0", "3.0", "4.0"])

    # 仅保留左、下坐标轴，刻度朝内，匹配 Nature 极简风格
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["bottom"].set_linewidth(1.0)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["bottom"].set_color("#1A1A1A")

    ax.tick_params(
        axis="both",
        which="major",
        direction="in",
        length=6.0,
        width=0.95,
        pad=5.5,
        labelsize=12.0,
        colors="#1A1A1A",
        top=False,
        right=False,
    )

    ax.set_xlabel(r"控制场强 $\mu_0 H$ (T)", fontsize=12.5, labelpad=7.0, color="#1A1A1A")
    ax.set_ylabel(r"响应偏移 $\Delta\tau$ (fF)", fontsize=12.5, labelpad=8.0, color="#1A1A1A")

    # 顶部子图编号 + 紧凑脱敏中文标题
    fig.text(
        0.042, 0.962, "c",
        fontsize=17.5, fontweight="bold", color="#111111",
        ha="left", va="center",
    )
    fig.text(
        0.195, 0.960, "多倾角参数堆叠周期振荡波形曲线簇",
        fontsize=10.8, fontweight="bold", color="#1F1F1F",
        ha="left", va="center",
    )

    # 底部 3 列 × 4 行完整图例（覆盖全部 12 组倾角/方位角参数，零裁切零重叠）
    handles = [
        Line2D([0], [0], color=col, lw=2.0, solid_capstyle="round")
        for col in colors
    ]
    labels = [
        rf"$\theta={c['theta']:.1f}^\circ,\,\varphi={c['phi']:.1f}^\circ$"
        for c in curves
    ]

    fig.legend(
        handles,
        labels,
        loc="lower center",
        bbox_to_anchor=(0.505, 0.032),
        ncol=3,
        frameon=False,
        fontsize=9.3,
        handlelength=1.25,
        handletextpad=0.45,
        columnspacing=1.25,
        labelspacing=0.95,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    # 不使用 bbox_inches="tight" 裁剪，以精确锁定 732×907 (0.807) 出版级画幅比例
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    make_figure(out_png)


if __name__ == "__main__":
    main()
