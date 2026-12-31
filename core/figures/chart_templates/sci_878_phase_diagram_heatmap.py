# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
import numpy as np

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


def _build_colormap():
    """构建默认高对比物理场色图，并完整支持环境变量换色。"""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        cmap = plt.get_cmap(env_cmap).copy()
        cmap.set_over(cmap(0.98))
        cmap.set_under(cmap(0.02))
        return cmap, True

    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) >= 2:
            cmap = LinearSegmentedColormap.from_list("custom_recolor", pal, N=512)
            cmap.set_over(pal[-1])
            cmap.set_under(pal[0])
            return cmap, True

    stops = [
        (0.00, "#FFE200"),
        (0.10, "#FFC200"),
        (0.20, "#FF8C00"),
        (0.30, "#FF3A00"),
        (0.40, "#DE0000"),
        (0.50, "#990000"),
        (0.59, "#480000"),
        (0.65, "#050008"),
        (0.71, "#00004E"),
        (0.77, "#0008FF"),
        (0.84, "#007CFF"),
        (0.92, "#00D8FF"),
        (1.00, "#00FFFF"),
    ]
    cmap = LinearSegmentedColormap.from_list("dual_field_phase", stops, N=512)
    cmap.set_over("#FFF500")
    cmap.set_under("#FFE200")
    return cmap, False


def _generate_field(nx=220, ny=260):
    """生成双场调控二维相图标量场（高还原多分支扇形特征与微细扫描纹理）。"""
    rng = np.random.default_rng(20240878)

    x_edges = np.linspace(-0.80, 0.00, nx + 1)
    y_edges = np.linspace(0.00, 0.91, ny + 1)
    xc = 0.5 * (x_edges[:-1] + x_edges[1:])
    yc = 0.5 * (y_edges[:-1] + y_edges[1:])
    X, Y = np.meshgrid(xc, yc)

    # 相对右侧边缘的偏移量 u = -x
    U = -X
    y_eff = np.maximum(Y, 0.0)

    # 1. 基底连续演化：底部暖黄橙 -> 中部亮红 -> 顶部深红暗棕
    Z = (
        0.045
        + 0.425 * (y_eff / 0.91) ** 1.06
        + 0.055 * (y_eff / 0.91) * np.clip(1.0 - U / 0.80, 0.0, 1.0)
        - 0.045 * (y_eff / 0.91) ** 1.6 * np.exp(-((U - 0.62) / 0.25) ** 2)
    )

    # 2. 右侧亮黄垂直窄带边界（随 D 略微向左倾斜）
    u_yellow = 0.020 + 0.010 * (y_eff / 0.91)

    # 3. 蓝-青楔形高响应区：从 (n_e≈-0.022, D≈0.09) 向上左展开
    onset_blue = 0.5 * (1.0 + np.tanh((y_eff - 0.11) / 0.032))
    dy_b = np.maximum(y_eff - 0.09, 0.0)
    u_blue_left = 0.022 + 0.145 * dy_b + 0.055 * dy_b ** 1.85
    in_blue = (
        0.5 * (1.0 + np.tanh((U - u_yellow) / 0.0020))
        * 0.5 * (1.0 + np.tanh((u_blue_left - U) / (0.007 + 0.011 * dy_b)))
    )
    frac_right = np.clip((u_blue_left - U) / np.maximum(u_blue_left - u_yellow, 0.012), 0.0, 1.0)
    z_blue_profile = 0.66 + 0.278 * frac_right ** 0.76
    cyan_ridge = 0.08 * np.exp(-((frac_right - 0.92) / 0.10) ** 2) * onset_blue
    Z = Z * (1.0 - onset_blue * in_blue) + (z_blue_profile + cyan_ridge) * (onset_blue * in_blue)

    # 4. 扇形辐射明暗条纹（从右下方原点向上左弯曲展开）
    dy = np.maximum(y_eff - 0.06, 0.0)
    fan_gate = 0.5 * (1.0 + np.tanh((y_eff - 0.08) / 0.045))

    def _band(u_center, width, amp):
        return amp * fan_gate * np.exp(-((U - u_center) / width) ** 2)

    # 条纹 1：紧邻蓝楔左侧的锐利深黑暗槽（穿过白叉标记附近）
    u_d1 = 0.022 + 0.148 * dy + 0.058 * dy ** 1.85
    w_d1 = 0.0055 + 0.012 * dy
    Z += (0.65 - Z) * np.clip(0.95 * fan_gate * np.exp(-((U - u_d1) / w_d1) ** 2), 0.0, 1.0)

    # 条纹 1b：暗槽 1 左内侧的极锐高亮红橙脊（增强对比）
    u_r1 = 0.025 + 0.192 * dy + 0.072 * dy ** 1.85
    w_r1 = 0.0075 + 0.014 * dy
    Z += (0.315 - Z) * np.clip(0.92 * fan_gate * np.exp(-((U - u_r1) / w_r1) ** 2), 0.0, 1.0)

    # 条纹 2：第二条清晰窄黑谷
    u_d2 = 0.027 + 0.236 * dy + 0.092 * dy ** 1.85
    w_d2 = 0.007 + 0.016 * dy
    Z += (0.64 - Z) * np.clip(0.92 * fan_gate * np.exp(-((U - u_d2) / w_d2) ** 2), 0.0, 1.0)

    # 条纹 2b：暗谷 2 与 3 之间的鲜明 crimson 亮脊
    u_r2 = 0.030 + 0.276 * dy + 0.112 * dy ** 1.80
    w_r2 = 0.010 + 0.020 * dy
    Z += (0.42 - Z) * np.clip(0.80 * fan_gate * np.exp(-((U - u_r2) / w_r2) ** 2), 0.0, 1.0)

    # 条纹 3：最显著的宽幅弯曲黑褐主暗谷
    u_d3 = 0.032 + 0.305 * dy + 0.158 * dy ** 1.75
    w_d3 = 0.011 + 0.028 * dy
    Z += (0.65 - Z) * np.clip(0.96 * fan_gate * np.exp(-((U - u_d3) / w_d3) ** 2), 0.0, 1.0)

    # 条纹 4：最左侧较柔和的弯曲深红阴影带（上移并收窄以留出中左亮红区）
    u_d4 = 0.055 + 0.560 * dy + 0.430 * dy ** 1.70
    w_d4 = 0.022 + 0.062 * dy
    Z += (0.565 - Z) * np.clip(0.56 * fan_gate * np.exp(-((U - u_d4) / w_d4) ** 2), 0.0, 1.0)

    # 条纹 5：左中区域微弱斜向调制波纹
    u_w5 = 0.044 + 0.45 * dy + 0.26 * dy ** 1.75
    Z += _band(u_w5, 0.018 + 0.038 * dy, -0.035)

    # 5. 右下方（靠近 n_e=0, D<0.12）的轻微暖橙-红过渡
    corner_warm = np.exp(-((U - 0.035) / 0.040) ** 2) * np.exp(-((y_eff - 0.07) / 0.055) ** 2)
    Z += 0.16 * corner_warm

    # 6. 紧贴白叉外缘的一丝极锐红橙-青对比
    glint_u = u_d1 - 0.008 * dy
    glint = np.exp(-((U - glint_u) / (0.004 + 0.004 * dy)) ** 2) * np.clip((y_eff - 0.45) / 0.35, 0.0, 1.0)
    Z += 0.14 * glint

    # 7. 柔和实验扫描风格微细颗粒（减弱纵向条纹强度，贴合原图质感）
    col_jitter = rng.normal(0.0, 0.0065, size=(1, nx))
    row_jitter = rng.normal(0.0, 0.0035, size=(ny, 1))
    px_noise = rng.normal(0.0, 0.014, size=(ny, nx))
    noise_weight = np.where(Z < 0.62, 1.0, 0.35)
    Z = Z + (col_jitter + row_jitter + px_noise) * noise_weight

    # 裁剪有效域，并将右侧窄带置为超量程触发亮黄饱和色
    Z = np.clip(Z, 0.0, 0.945)
    return X, Y, Z, u_yellow, y_eff


def main():
    cmap, is_recolor = _build_colormap()
    X, Y, Z, u_yellow, y_eff = _generate_field(nx=220, ny=260)

    # 锁死与原图 1:1 一致的画布比例 (557 x 697, AR = 0.7991)
    fig = plt.figure(figsize=(5.57, 6.97), facecolor="#FFFFFF")
    # 隐形对角锚点，防止 bbox_inches="tight" 裁剪改变画布纵横比
    fig.patches.append(
        Rectangle((0.0, 0.0), 1.0, 1.0, transform=fig.transFigure, facecolor="none", edgecolor="none", linewidth=0.0)
    )
    fig.text(0.002, 0.002, " ", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, " ", fontsize=1, color="#FFFFFF", alpha=0.01)

    # 主图区精确位置（匹配原图边框与留白）
    ax = fig.add_axes([0.300, 0.188, 0.616, 0.718])

    im = ax.imshow(
        Z,
        extent=(-0.80, 0.00, 0.00, 0.91),
        origin="lower",
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=0.95,
        interpolation="bilinear",
        zorder=1,
    )
    _ = im

    # 使用矢量多边形精确绘制右侧亮黄饱和窄带，消除像素阶梯锯齿
    y_strip = np.linspace(-0.002, 0.91, 200)
    x_strip = -(0.020 + 0.010 * (np.maximum(y_strip, 0.0) / 0.91))
    strip_color = "#FFF500" if not is_recolor else cmap(0.98)
    ax.fill_betweenx(y_strip, x_strip, 0.002, color=strip_color, linewidth=0.0, zorder=2)

    # 在亮黄带与青色区交界处叠加极细暗色分界线（默认配色下还原原图锐利台阶）
    y_line = np.linspace(0.14, 0.91, 200)
    x_line = -(0.020 + 0.010 * (y_line / 0.91))
    ax.plot(
        x_line,
        y_line,
        color="#1B2A22" if not is_recolor else "#FFFFFF",
        linewidth=0.55,
        alpha=0.80 if not is_recolor else 0.55,
        zorder=3,
    )

    # 顶部水平白色虚线 (D = 0.80)
    ax.plot(
        [-0.80, 0.00],
        [0.80, 0.80],
        linestyle=(0, (4.2, 4.2)),
        color="#FFFFFF",
        linewidth=1.55,
        zorder=4,
    )

    # 白色叉号标记点与标签 a
    ax.plot(
        [-0.120],
        [0.600],
        marker="x",
        markersize=9.5,
        markeredgewidth=2.6,
        color="#FFFFFF",
        linestyle="none",
        zorder=5,
    )
    ax.text(
        -0.162,
        0.630,
        "a",
        color="#FFFFFF",
        fontsize=15.5,
        ha="center",
        va="center",
        zorder=6,
    )

    # 右下角工况条件文字
    ax.text(
        -0.190,
        0.056,
        "30 mK",
        color="#000000" if not is_recolor else "#FFFFFF",
        fontsize=15.0,
        ha="center",
        va="center",
        zorder=6,
    )

    # 坐标轴范围与刻度（内向刻度，仅底与左）
    ax.set_xlim(-0.80, 0.00)
    ax.set_ylim(-0.002, 0.91)
    ax.set_xticks([-0.6, -0.3, 0.0])
    ax.set_xticklabels(["−0.6", "−0.3", "0"], fontsize=14.5)
    ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8])
    ax.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8"], fontsize=14.5)

    ax.tick_params(axis="both", which="major", direction="in", length=5.5, width=0.95, pad=6, top=False, right=False)
    for sp in ("top", "bottom", "left", "right"):
        ax.spines[sp].set_visible(True)
        ax.spines[sp].set_linewidth(0.95)
        ax.spines[sp].set_color("#111111")

    # 中文化通用物理术语坐标轴标签
    ax.set_xlabel(r"调控密度 $n_{\mathrm{e}}\ (10^{12}\ \mathrm{cm^{-2}})$", fontsize=16.0, labelpad=10, color="#111111")
    ax.set_ylabel(r"偏置场强度 $D\ (\mathrm{V\ nm^{-1}})$", fontsize=16.0, labelpad=12, color="#111111")

    # 左上角子图编号 c
    fig.text(0.068, 0.924, "c", fontsize=22.0, fontweight="bold", color="#000000", ha="left", va="center")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
