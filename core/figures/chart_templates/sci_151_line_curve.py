import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch
import numpy as np
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors(n_curves: int):
    """默认严格还原原图电光冰蓝渐变曲线簇；环境变量触发时实时换色。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    is_recolored = bool(pal_env or custom_env or cmap_env)

    # 原图采样主色
    primary_default = "#1CD1FE"
    base_shades = ["#1CD1FE", "#14CEFE", "#2ED5FE", "#54D9FD", "#00C6FB"]

    if not is_recolored:
        rng = np.random.default_rng(151)
        curve_colors = [base_shades[i % len(base_shades)] for i in rng.integers(0, len(base_shades), n_curves)]
        legend_color = "#7FE4FD"
        thresh_color = "#080808"
        grid_major = "#E2E6E8"
        grid_minor = "#EFF2F3"
        alpha_main = 0.30
        lw_main = 1.45
        return curve_colors, legend_color, thresh_color, grid_major, grid_minor, alpha_main, lw_main

    # 换色模式：优先调用 get_palette("auto") 钩子并结合 NMA_FIG_CMAP
    pal = list(get_palette("auto"))
    if not pal:
        pal = [primary_default]

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        # 若同时设置了离散色板，则在曲线间融合色板与连续色图，保证显著视觉切换
        if pal_env or custom_env:
            curve_colors = []
            for i in range(n_curves):
                if i % 2 == 0:
                    curve_colors.append(cmap(0.10 + 0.80 * (i / max(1, n_curves - 1))))
                else:
                    curve_colors.append(pal[i % len(pal)])
        else:
            curve_colors = [cmap(0.10 + 0.80 * (i / max(1, n_curves - 1))) for i in range(n_curves)]
        legend_color = cmap(0.45)
    else:
        curve_colors = [pal[i % len(pal)] for i in range(n_curves)]
        legend_color = pal[0]

    thresh_color = "#111111"
    grid_major = "#E2E6E8"
    grid_minor = "#EFF2F3"
    alpha_main = 0.56
    lw_main = 1.65
    return curve_colors, legend_color, thresh_color, grid_major, grid_minor, alpha_main, lw_main


def simulate_panels(x: np.ndarray, n_sim: int = 88):
    """生成 6 个面板对应的非线性变换参数敏感度仿真曲线簇。"""
    rng = np.random.default_rng(20250151)

    # Panel A: 线性尺度 - 无交互效应 (在 λ=1 处收敛至极小值)
    yA = []
    for _ in range(n_sim):
        y_min = np.clip(rng.normal(0.38, 0.11), 0.15, 0.72)
        amp_l = np.clip(rng.normal(10.3, 1.35), 6.9, 13.8)
        amp_r = np.clip(rng.normal(4.45, 0.65), 3.0, 6.2)
        left_mask = x <= 1.0
        vals = np.empty_like(x)
        u_l = (1.0 - x[left_mask]) / 2.0
        shape_l = 0.62 * (0.5 * (1.0 - np.cos(np.pi * u_l))) + 0.38 * (u_l ** 1.42)
        vals[left_mask] = y_min + amp_l * shape_l
        u_r = np.clip(x[~left_mask] - 1.0, 0.0, 1.0)
        vals[~left_mask] = y_min + amp_r * (u_r ** 1.52)
        # 细微仿真抖动（越靠近收敛点抖动越小）
        wiggle_amp = 0.16 * np.minimum(np.abs(x - 1.0) / 1.5, 1.0)
        noise = rng.normal(0.0, 1.0, len(x))
        noise = np.convolve(np.pad(noise, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")
        vals = np.clip(vals + wiggle_amp * noise * 1.6, 0.08, 14.3)
        yA.append(vals)

    # Panel B: 指数尺度 - 无交互效应 (在 λ=0 处收敛，λ≈1.27 达峰)
    yB = []
    for _ in range(n_sim):
        y_min = np.clip(rng.normal(0.58, 0.22), 0.20, 1.55)
        amp_l = np.clip(rng.normal(24.0, 1.35), 21.0, 27.5)
        peak_x = np.clip(rng.normal(1.27, 0.055), 1.14, 1.42)
        peak_h = np.clip(rng.normal(48.8, 2.3), 43.2, 54.0)
        # 右端离散扇形展开
        drop_frac = np.clip(rng.normal(0.52, 0.14), 0.24, 0.87)
        vals = np.empty_like(x)
        m_left = x <= 0.0
        u_l = np.clip(-x[m_left], 0.0, 1.0)
        shape_l = 0.5 * (1.0 - np.cos(np.pi * (u_l ** 0.86)))
        vals[m_left] = y_min + amp_l * shape_l

        m_mid = (x > 0.0) & (x <= peak_x)
        u_m = x[m_mid] / peak_x
        shape_m = np.sin(0.5 * np.pi * u_m) ** 1.58
        vals[m_mid] = y_min + peak_h * shape_m

        m_right = x > peak_x
        u_r = (x[m_right] - peak_x) / (2.0 - peak_x)
        vals[m_right] = y_min + peak_h * (1.0 - drop_frac * (u_r ** 1.72))

        noise = rng.normal(0.0, 0.65, len(x))
        noise = np.convolve(np.pad(noise, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")
        scale_n = np.clip(np.abs(x) / 1.0, 0.12, 1.0)
        vals = np.clip(vals + noise * scale_n, 0.15, 55.8)
        yB.append(vals)

    # Panel C: 反Logit尺度 - 无交互效应 (近乎平坦略微上拱)
    yC = []
    for i in range(n_sim):
        base = rng.normal(25.1, 0.72) if i < n_sim - 6 else rng.uniform(22.5, 24.0)
        base = np.clip(base, 22.4, 26.8)
        slope = rng.normal(-0.04, 0.14)
        arch = np.clip(rng.normal(0.32, 0.10), 0.05, 0.55)
        vals = base + slope * (x - 0.5) - arch * ((x - 0.35) / 1.65) ** 2
        yC.append(np.clip(vals, 21.8, 27.6))

    # Panel D: 线性尺度 - 含交互效应 (左陡右缓上升曲线簇，含交叉与低斜率离群曲线)
    yD = []
    for i in range(n_sim):
        is_flat = i < 6
        is_steep = (6 <= i < 14)
        y_m1 = np.clip(rng.normal(59.0, 7.8), 37.0, 74.5)
        if is_flat:
            y_0 = y_m1 + rng.uniform(6.0, 22.0)
            y_1 = y_0 + rng.uniform(-2.0, 8.0)
            y_2 = y_1 + rng.uniform(-1.0, 10.0)
        elif is_steep:
            y_0 = y_m1 + rng.uniform(14.0, 28.0)
            y_1 = y_0 + rng.uniform(16.0, 26.0)
            y_2 = y_1 + rng.uniform(16.0, 28.0)
        else:
            rise = np.clip(rng.normal(25.5, 6.2), 11.0, 40.0)
            y_0 = y_m1 + rise
            y_1 = y_0 + np.clip(rng.normal(10.5, 4.2), 2.5, 21.0)
            y_2 = y_1 + np.clip(rng.normal(10.2, 4.6), 2.0, 23.0)

        anchors_x = np.array([-1.0, -0.58, 0.0, 1.0, 2.0])
        y_m05 = y_m1 + 0.72 * (y_0 - y_m1) + rng.normal(0.0, 1.4)
        anchors_y = np.array([y_m1, y_m05, y_0, y_1, y_2])
        vals = PchipInterpolator(anchors_x, anchors_y)(x)
        noise = rng.normal(0.0, 0.35, len(x))
        noise = np.convolve(np.pad(noise, 1, mode="edge"), [0.25, 0.5, 0.25], mode="valid")
        vals = np.clip(vals + noise, 34.0, 136.0)
        yD.append(vals)

    # Panel E: 指数尺度 - 含交互效应 (λ=0 轻微收束，λ≈0.75 高耸山峰，右侧急降)
    yE = []
    for i in range(n_sim):
        is_low = i < 7
        y_m1 = np.clip(rng.normal(56.5, 9.2), 32.0, 74.5)
        if is_low:
            y_0 = rng.uniform(64.0, 90.0)
            peak_x = rng.uniform(0.55, 1.05)
            y_peak = y_0 + rng.uniform(6.0, 22.0)
            y_2 = rng.uniform(12.0, 58.0)
        else:
            y_0 = np.clip(rng.normal(97.5, 7.6), 78.0, 116.0)
            peak_x = np.clip(rng.normal(0.76, 0.09), 0.54, 1.00)
            y_peak = np.clip(rng.normal(127.0, 18.5), 96.0, 169.0)
            y_2 = np.clip(rng.normal(35.0, 11.8), 6.0, 62.0)

        anchors_x = np.array([-1.0, 0.0, peak_x, 1.45, 2.0])
        # 确保单调节点
        if peak_x >= 0.99:
            anchors_x = np.array([-1.0, 0.0, 0.95, 1.48, 2.0])
            peak_x = 0.95
        y_145 = y_peak - (y_peak - y_2) * np.clip(rng.normal(0.46, 0.06), 0.34, 0.62)
        anchors_y = np.array([y_m1, y_0, y_peak, y_145, y_2])
        vals = PchipInterpolator(anchors_x, anchors_y)(x)
        vals = np.clip(vals, 5.0, 171.0)
        yE.append(vals)

    # Panel F: 反Logit尺度 - 含交互效应 (近似平行缓慢线性上升)
    yF = []
    for i in range(n_sim):
        if i == 0:
            y_m1 = 37.5
        elif i == 1:
            y_m1 = 41.0
        elif i == n_sim - 1:
            y_m1 = 78.5
        else:
            y_m1 = np.clip(rng.normal(60.0, 7.4), 43.0, 75.0)
        slope = np.clip(rng.normal(3.35, 0.72), 1.9, 5.3)
        curve = rng.normal(0.18, 0.25)
        vals = y_m1 + slope * (x + 1.0) - curve * ((x - 0.5) / 1.5) ** 2
        yF.append(np.clip(vals, 35.0, 91.0))

    return [yA, yB, yC, yD, yE, yF]


def draw_curly_brace(ax, x_right, y_center, height, width, color="#111111", lw=1.0):
    """绘制出版级矢量左大括号 '{'，零字体依赖。"""
    y0 = y_center - height / 2.0
    y1 = y_center + height / 2.0
    ym = y_center
    x_tip = x_right - width
    x_mid = x_right - width * 0.45

    # 外轮廓闭合路径形成尖锐优雅的经典数学花括号
    outer_verts = [
        (x_right, y1),
        (x_mid - width * 0.28, y1 - height * 0.01),
        (x_mid - width * 0.24, y1 - height * 0.14),
        (x_mid - width * 0.24, y1 - height * 0.25),
        # 向下至中心尖角
        (x_mid - width * 0.24, ym + height * 0.10),
        (x_mid - width * 0.25, ym + height * 0.03),
        (x_tip, ym),
        # 从尖角向下半部
        (x_mid - width * 0.25, ym - height * 0.03),
        (x_mid - width * 0.24, ym - height * 0.10),
        (x_mid - width * 0.24, y0 + height * 0.25),
        # 底部收尾
        (x_mid - width * 0.24, y0 + height * 0.14),
        (x_mid - width * 0.28, y0 + height * 0.01),
        (x_right, y0),
        # 内侧回返（稍窄形成粗细变化）
        (x_mid + width * 0.06, y0 + height * 0.025),
        (x_mid + width * 0.06, y0 + height * 0.13),
        (x_mid + width * 0.06, y0 + height * 0.24),
        (x_mid + width * 0.06, ym - height * 0.08),
        (x_mid + width * 0.04, ym - height * 0.02),
        (x_tip + width * 0.20, ym),
        (x_mid + width * 0.04, ym + height * 0.02),
        (x_mid + width * 0.06, ym + height * 0.08),
        (x_mid + width * 0.06, y1 - height * 0.24),
        (x_mid + width * 0.06, y1 - height * 0.13),
        (x_mid + width * 0.06, y1 - height * 0.025),
        (x_right, y1),
    ]
    codes = [MplPath.MOVETO] + [MplPath.CURVE4] * 24
    patch = PathPatch(
        MplPath(outer_verts, codes),
        facecolor=color,
        edgecolor=color,
        linewidth=lw * 0.25,
        transform=ax.transAxes,
        clip_on=False,
    )
    ax.add_patch(patch)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00151.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    n_sim = 104
    x = np.linspace(-1.0, 2.0, 41)
    all_curves = simulate_panels(x, n_sim=n_sim)
    curve_colors, legend_color, thresh_color, grid_major, grid_minor, alpha_main, lw_main = resolve_colors(n_sim)

    # 与原图 3396x1972 (ar=1.7221) 严格等比例
    fig = plt.figure(figsize=(13.6, 7.9), facecolor="#FFFFFF")

    # 精确匹配原图 2×3 网格面板相对坐标
    col_specs = [
        (0.064, 0.205),
        (0.308, 0.205),
        (0.546, 0.205),
    ]
    row_specs = [
        (0.546, 0.402),  # 上排 A B C
        (0.072, 0.402),  # 下排 D E F
    ]

    panel_meta = [
        ("A", "线性尺度 - 无交互效应", (-0.4, 14.7), [0, 5, 10], [2.5, 7.5, 12.5]),
        ("B", "指数尺度 - 无交互效应", (-1.8, 56.5), [0, 20, 40], [10, 30, 50]),
        ("C", "反Logit尺度 - 无交互效应", (1.2, 28.1), [10, 20], [5, 15, 25]),
        ("D", "线性尺度 - 含交互效应", (-5.0, 139.0), [0, 50, 100], [25, 75, 125]),
        ("E", "指数尺度 - 含交互效应", (-4.5, 174.0), [0, 50, 100, 150], [25, 75, 125]),
        ("F", "反Logit尺度 - 含交互效应", (-2.0, 95.0), [25, 50, 75], [12.5, 37.5, 62.5, 87.5]),
    ]

    y_thresh = 2.70  # -log10(0.002)

    for idx, (letter, title, ylim, yticks, yminor) in enumerate(panel_meta):
        r, c = divmod(idx, 3)
        left, width = col_specs[c]
        bottom, height = row_specs[r]
        ax = fig.add_axes([left, bottom, width, height], facecolor="#FFFFFF")

        # 细微双层背景网格
        ax.set_xticks([-1, 0, 1, 2])
        ax.set_xticks([-0.5, 0.5, 1.5], minor=True)
        ax.set_yticks(yticks)
        ax.set_yticks(yminor, minor=True)
        ax.grid(which="major", color=grid_major, linewidth=0.95, zorder=0)
        ax.grid(which="minor", color=grid_minor, linewidth=0.65, zorder=0)

        # 绘制仿真曲线簇
        curves = all_curves[idx]
        for i, y in enumerate(curves):
            ax.plot(
                x,
                y,
                color=curve_colors[i],
                alpha=alpha_main,
                linewidth=lw_main,
                solid_capstyle="round",
                solid_joinstyle="round",
                zorder=2,
            )

        # 绘制显著性阈值粗黑虚线
        ax.axhline(
            y_thresh,
            color=thresh_color,
            linestyle=(0, (4.8, 3.5)),
            linewidth=2.95,
            zorder=4,
        )

        ax.set_xlim(-1.14, 2.14)
        ax.set_ylim(*ylim)
        ax.tick_params(axis="both", which="both", length=0, pad=5, labelsize=12.5, colors="#222222")

        if r == 0:
            ax.set_xticklabels([])
        else:
            ax.set_xticklabels(["-1", "0", "1", "2"])

        # 四周完整黑色边框（出版级 theme_bw 风格）
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_color("#111111")
            sp.set_linewidth(1.35)

        # 面板标题居中于子图上方
        ax.set_title(title, fontsize=13.4, fontweight="bold", color="#111111", pad=10.5)

        # 子图左上角大号加粗编号 A-F（对齐原图位置，与共享纵轴标签保持宽裕间距）
        letter_x = -0.055 if c == 0 else (-0.085 if c == 1 else -0.068)
        ax.text(
            letter_x,
            1.028,
            letter,
            transform=ax.transAxes,
            fontsize=17.5,
            fontweight="bold",
            color="#0A0A0A",
            ha="right",
            va="bottom",
        )

    # 共享纵轴与横轴标签
    fig.text(
        0.014,
        0.510,
        r"$-\log_{10}(p)$",
        rotation=90,
        ha="center",
        va="center",
        fontsize=17.0,
        color="#111111",
    )
    fig.text(
        col_specs[1][0] + col_specs[1][1] / 2.0,
        0.022,
        r"Box-Cox $\lambda$",
        ha="center",
        va="center",
        fontsize=16.5,
        color="#111111",
    )

    # 右侧边栏：上部分图例 + 下部分 Box-Cox 分段变换公式
    side_ax = fig.add_axes([0.766, 0.072, 0.228, 0.876], frameon=False)
    side_ax.set_xticks([])
    side_ax.set_yticks([])
    side_ax.set_xlim(0.0, 1.0)
    side_ax.set_ylim(0.0, 1.0)

    # --- 图例区 ---
    side_ax.text(0.05, 0.915, "图例", fontsize=19.0, fontweight="normal", color="#111111", ha="left", va="center")
    # 仿真曲线图例项
    side_ax.plot([0.06, 0.21], [0.830, 0.830], color=legend_color, linewidth=3.8, solid_capstyle="butt")
    side_ax.text(0.255, 0.830, "各次仿真曲线", fontsize=15.8, color="#111111", ha="left", va="center")
    # 显著性阈值图例项
    side_ax.plot([0.06, 0.21], [0.745, 0.745], color=thresh_color, linewidth=3.8, solid_capstyle="butt")
    side_ax.text(0.255, 0.745, "显著性阈值", fontsize=15.8, color="#111111", ha="left", va="center")

    # --- Box-Cox 分段公式区 ---
    side_ax.text(0.05, 0.378, "Box-Cox 变换", fontsize=18.2, fontweight="normal", color="#111111", ha="left", va="center")

    y_eq = 0.232
    side_ax.text(0.05, y_eq, r"$Y^* =$", fontsize=19.2, color="#111111", ha="left", va="center")
    draw_curly_brace(side_ax, x_right=0.325, y_center=y_eq, height=0.198, width=0.052, color="#111111", lw=1.0)

    # 第一行分支：分式 (Y^λ - 1)/λ
    side_ax.text(0.470, y_eq + 0.052, r"$\dfrac{Y^{\lambda} - 1}{\lambda},$", fontsize=18.8, color="#111111", ha="center", va="center")
    side_ax.text(0.760, y_eq + 0.052, r"$\lambda \neq 0$", fontsize=18.8, color="#111111", ha="left", va="center")

    # 第二行分支：log(Y)
    side_ax.text(0.470, y_eq - 0.055, r"$\log(Y),$", fontsize=18.8, color="#111111", ha="center", va="center")
    side_ax.text(0.760, y_eq - 0.055, r"$\lambda = 0$", fontsize=18.8, color="#111111", ha="left", va="center")

    fig.savefig(out_png, dpi=250, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
