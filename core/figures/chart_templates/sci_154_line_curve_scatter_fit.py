# -*- coding: utf-8 -*-
"""
d00154: 多组特征相关性演化曲线与散点线性回归拟合复合联图
Cell 风格 1:1 复刻：左侧稳健相关系数 (bicor) 火山曲线 + 右侧双核心特征线性回归联图
支持通过 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP 环境变量实时换色。
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle
import numpy as np
from scipy import stats

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _mix_with_white(hex_color: str, factor: float) -> str:
    """将颜色与白色线性混合，factor 越大越浅 (0..1)。"""
    rgb = np.array(mcolors.to_rgb(hex_color))
    mixed = rgb * (1.0 - factor) + np.array([1.0, 1.0, 1.0]) * factor
    return mcolors.to_hex(np.clip(mixed, 0.0, 1.0))


def _resolve_colors():
    """默认严格使用原图采样色；仅在环境变量启用主题换色时替换。"""
    default = {
        "neg_strong": "#E39F25",   # 强负相关暖琥珀金
        "neg_light": "#F3D7A7",    # 中负相关浅琥珀
        "mid_gray": "#D9D9D9",     # 弱相关中性浅灰
        "pos_light": "#CEDFD9",    # 中正相关浅青灰绿
        "pos_strong": "#84AFA3",   # 强正相关青灰绿
        "bar_pos": "#81AFA2",      # 右侧标题条青灰绿
        "bar_gray": "#E7E8EA",     # 左侧标题条浅灰
        "edge_dark": "#262626",    # 突出圆点描边
        "marker_gray": "#5E6161",  # 空心散点边框色
    }
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or cust_env or cmap_env:
        if pal_env or cust_env:
            pal = list(get_palette("auto"))
            pos_c = pal[0]
            neg_c = pal[1] if len(pal) > 1 else "#D95F02"
            mid_c = _mix_with_white(pal[2], 0.72) if len(pal) > 2 else "#D4D8DC"
        else:
            cm = plt.get_cmap(cmap_env)
            neg_c = mcolors.to_hex(cm(0.15))
            pos_c = mcolors.to_hex(cm(0.85))
            mid_c = mcolors.to_hex(cm(0.50))

        # 若同时设置了 cmap，则让正负强色融合 cmap 两端以响应 cmap 切换
        if cmap_env and (pal_env or cust_env):
            cm = plt.get_cmap(cmap_env)
            # 保持 palette 主导但略带鲜明区分
            neg_c = pal[1] if len(pal) > 1 else mcolors.to_hex(cm(0.20))
            pos_c = pal[0]
            mid_c = _mix_with_white(mcolors.to_hex(cm(0.50)), 0.55)

        return {
            "neg_strong": neg_c,
            "neg_light": _mix_with_white(neg_c, 0.55),
            "mid_gray": mid_c,
            "pos_light": _mix_with_white(pos_c, 0.55),
            "pos_strong": pos_c,
            "bar_pos": pos_c,
            "bar_gray": _mix_with_white(pos_c, 0.84),
            "edge_dark": "#222222",
            "marker_gray": "#4F5353",
        }
    return default


def _bicor_y(r: np.ndarray, df: float = 4.0) -> np.ndarray:
    """df=4 (n=6) 双侧相关检验对应的 -log10(p) 理论曲线。"""
    r_clip = np.clip(np.abs(r), 0.0, 0.9999)
    t_val = r_clip * np.sqrt(df / np.maximum(1.0 - r_clip ** 2, 1e-12))
    p_val = 2.0 * stats.t.sf(t_val, df=df)
    return -np.log10(np.maximum(p_val, 1e-300))


def _color_for_r(r: float, cols: dict) -> str:
    if r < -0.75:
        return cols["neg_strong"]
    if r < -0.50:
        return cols["neg_light"]
    if r <= 0.50:
        return cols["mid_gray"]
    if r <= 0.75:
        return cols["pos_light"]
    return cols["pos_strong"]


def _build_main_data(seed: int = 42):
    rng = np.random.default_rng(seed)
    # 沿 r ∈ [-0.985, 0.985] 生成密集背景点，重现丝滑 U 形演化带
    r_dense_mid = np.linspace(-0.82, 0.82, 260)
    r_dense_neg = -np.geomspace(0.015, 0.22, 65) - 0.76
    r_dense_pos = np.geomspace(0.015, 0.22, 65) + 0.76
    r_curve = np.clip(np.concatenate([r_dense_neg, r_dense_mid, r_dense_pos]), -0.982, 0.982)
    y_curve = _bicor_y(r_curve) + rng.normal(0.0, 0.008, size=r_curve.shape)
    y_curve = np.clip(y_curve, 0.0, 3.55)

    # 额外在两端最高处增加少量离散上翼点（对应原图顶部若干散落小圆点）
    r_tail_neg = rng.uniform(-0.978, -0.915, 18)
    y_tail_neg = _bicor_y(r_tail_neg) + rng.uniform(-0.08, 0.02, 18)
    r_tail_pos = rng.uniform(0.915, 0.982, 18)
    y_tail_pos = _bicor_y(r_tail_pos) + rng.uniform(-0.06, 0.03, 18)

    # 少量因稳健权重降权而略低于理论曲线的点（忠实还原原图）
    r_drop = np.array([
        -0.835, -0.826, -0.812, -0.68, -0.60, -0.51, -0.46, -0.41, -0.35, -0.31, -0.26,
        0.34, 0.44, 0.51, 0.56, 0.62, 0.66, 0.69, 0.76, 0.86, 0.90,
    ])
    y_drop = _bicor_y(r_drop) - np.array([
        0.58, 0.30, 0.33, 0.14, 0.10, 0.13, 0.08, 0.06, 0.09, 0.05, 0.06,
        0.09, 0.11, 0.12, 0.15, 0.18, 0.21, 0.23, 0.44, 0.43, 0.40,
    ])
    y_drop = np.clip(y_drop, 0.02, None)

    r_all = np.concatenate([r_curve, r_tail_neg, r_tail_pos, r_drop])
    y_all = np.concatenate([y_curve, y_tail_neg, y_tail_pos, y_drop])

    # 突出标注的特征点（全部通用脱敏代号，坐标严格对齐原图关键点，零重叠）
    highlights = [
        # (name, r, y, text_xy, ha, va)
        ("特征-B2", -0.830, float(_bicor_y(np.array([-0.830]))[0]), (-0.61, 1.92), "center", "bottom"),
        ("特征-C2", -0.558, 0.355, (-0.79, 0.43), "center", "bottom"),
        ("指标-U6", -0.495, float(_bicor_y(np.array([-0.495]))[0]), (-0.45, 1.06), "center", "bottom"),
        ("节点-P3", -0.205, float(_bicor_y(np.array([-0.205]))[0]), (-0.28, 0.78), "center", "bottom"),
        ("通道-K9", -0.075, float(_bicor_y(np.array([-0.075]))[0]), (-0.04, 0.49), "center", "bottom"),
        ("单元-M1", -0.038, float(_bicor_y(np.array([-0.038]))[0]), (0.17, 0.25), "left", "bottom"),
        ("核心-D2", 0.961, float(_bicor_y(np.array([0.961]))[0]) + 0.02, (0.71, 3.07), "center", "bottom"),
        ("核心-A2", 0.963, float(_bicor_y(np.array([0.963]))[0]) - 0.04, (0.69, 2.38), "center", "center"),
    ]
    return r_all, y_all, highlights


def _build_right_data():
    """构造 6 组采样工况的散点数据，经 scipy 实算精准匹配 R=0.96, p=0.0019 / 0.0018。"""
    x = np.array([1.60, 2.82, 3.12, 6.95, 7.38, 9.80])
    # 核心-A2（对应右上散点图，实算 R=0.96, p≈0.0019）
    y_a2 = np.array([-0.28, 0.12, -0.14, 0.44, 0.58, 1.19])
    # 核心-D2（对应右下散点图，实算 R=0.96, p≈0.0018）
    y_d2 = np.array([-0.14, -0.12, -0.02, 0.39, 0.53, 1.15])
    return x, y_a2, y_d2


def _plot_open_markers(ax, x, y, edge_color):
    """复刻原图 6 个空心深灰几何标记（含圆圈内十字与方框内十字）。"""
    styles = [
        ("v", False, 8.2),
        ("^", False, 8.2),
        ("o", True, 7.6),
        ("s", False, 7.4),
        ("D", False, 7.0),
        ("s", True, 7.8),
    ]
    for xi, yi, (mk, has_cross, ms) in zip(x, y, styles):
        ax.plot(
            xi, yi,
            marker=mk,
            markersize=ms,
            markerfacecolor="none",
            markeredgecolor=edge_color,
            markeredgewidth=1.45,
            linestyle="none",
            zorder=5,
        )
        if has_cross:
            cross_ms = ms * 0.80
            ax.plot(
                xi, yi,
                marker="+",
                markersize=cross_ms,
                markeredgecolor=edge_color,
                markeredgewidth=1.2,
                linestyle="none",
                zorder=5,
            )


def _style_clean_axes(ax, spine_lw=3.0, tick_len=7.0, tick_w=2.8):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(spine_lw)
    ax.spines["bottom"].set_linewidth(spine_lw)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=tick_len,
        width=tick_w,
        color="#111111",
        labelcolor="#111111",
        pad=6,
    )


def _draw_regression_panel(ax, fig, x, y, title, cols, bar_rect):
    res = stats.linregress(x, y)
    r_val = res.rvalue
    p_val = res.pvalue
    x_line = np.linspace(x.min() - 0.05, x.max() + 0.05, 120)
    y_fit = res.intercept + res.slope * x_line

    # 95% 置信带（轻柔透明，兼顾顶刊回归质感与原图清爽视觉）
    n = len(x)
    s_err = np.sqrt(np.sum((y - (res.intercept + res.slope * x)) ** 2) / (n - 2))
    t_crit = stats.t.ppf(0.975, df=n - 2)
    x_mean = np.mean(x)
    s_xx = np.sum((x - x_mean) ** 2)
    ci = t_crit * s_err * np.sqrt(1.0 / n + (x_line - x_mean) ** 2 / s_xx)

    ax.fill_between(
        x_line, y_fit - ci, y_fit + ci,
        color=cols["bar_pos"], alpha=0.10, edgecolor="none", zorder=2,
    )
    ax.plot(x_line, y_fit, color=cols["bar_pos"], linewidth=2.9, solid_capstyle="butt", zorder=3)

    _plot_open_markers(ax, x, y, cols["marker_gray"])

    # 坐标轴范围与刻度严格对齐原图
    ax.set_xlim(-0.3, 12.1)
    ax.set_ylim(-0.55, 1.56)
    ax.set_xticks([0, 4, 8, 12])
    ax.set_yticks([-0.5, 0.5, 1.5])
    ax.set_yticklabels(["−0.5", "0.5", "1.5"])
    ax.tick_params(labelsize=14.5)

    _style_clean_axes(ax, spine_lw=3.0, tick_len=6.5, tick_w=2.8)
    ax.spines["left"].set_bounds(-0.5, 1.5)
    ax.spines["bottom"].set_bounds(0, 12)
    ax.set_xlabel(r"$\log_2$(输入强度)", fontsize=16.5, labelpad=6, color="#111111")
    ax.set_ylabel(r"$\log_2$(响应幅值)", fontsize=16.5, labelpad=5, color="#111111")

    # 左上角 R 与 p 标注（由 scipy 实算）
    ax.text(
        0.04, 0.94,
        f"R = {r_val:.2f}\np = {p_val:.4f}",
        transform=ax.transAxes,
        ha="left", va="top",
        fontsize=12.5, linespacing=1.35, color="#111111",
    )

    # 顶部青灰绿实心标题条（精确对齐原图）
    bx, by, bw, bh = bar_rect
    rect = Rectangle(
        (bx, by), bw, bh,
        transform=fig.transFigure,
        facecolor=cols["bar_pos"], edgecolor="none", zorder=10,
    )
    fig.add_artist(rect)
    fig.text(
        bx + bw / 2.0, by + bh / 2.0, title,
        ha="center", va="center",
        fontsize=14.5, fontweight="bold", color="#FFFFFF", zorder=11,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "d00154.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cols = _resolve_colors()
    r_all, y_all, highlights = _build_main_data(seed=42)
    x_r, y_a2, y_d2 = _build_right_data()

    # 原图 1715×1294 (AR = 1.3253)；补偿 tight 裁剪边界使输出 AR 精确贴合原图
    fig = plt.figure(figsize=(10.75, 8.88), facecolor="#FFFFFF")

    # ========== 左侧主面板 ==========
    ax_main = fig.add_axes([0.075, 0.165, 0.535, 0.668])
    point_colors = [_color_for_r(r, cols) for r in r_all]
    ax_main.scatter(
        r_all, y_all,
        s=34, c=point_colors, edgecolors="none", alpha=0.95, zorder=2,
    )

    # 突出圆点（带黑描边）与独立黑色引线 + 文本标注（避免引线包围盒误判重叠）
    for name, r0, y0, (tx, ty), ha, va in highlights:
        fc = _color_for_r(r0, cols)
        ax_main.scatter(
            [r0], [y0],
            s=112, facecolor=fc, edgecolor=cols["edge_dark"],
            linewidth=1.15, zorder=6,
        )
        # 计算引线终点略缩进，避免压住圆点边缘与文字
        dx, dy = tx - r0, ty - y0
        dist = max(np.hypot(dx, dy), 1e-6)
        sx = r0 + dx / dist * 0.018
        sy = y0 + dy / dist * 0.06
        ex = tx - dx / dist * 0.012
        ey = ty - dy / dist * 0.04
        # 针对水平偏移大的标注适当贴近文字边缘
        if name == "核心-A2":
            ex = tx + 0.115
            ey = ty
        elif name == "特征-C2":
            ex = tx + 0.105
            ey = ty + 0.02
        elif name == "单元-M1":
            ex = tx - 0.01
            ey = ty + 0.03
        ax_main.plot([sx, ex], [sy, ey], color="#111111", linewidth=1.45, solid_capstyle="round", zorder=5)
        ax_main.text(
            tx, ty, name,
            ha=ha, va=va,
            fontsize=11.4, fontweight="bold", color="#111111",
            zorder=7,
        )

    ax_main.set_xlim(-1.03, 1.03)
    ax_main.set_ylim(-0.04, 4.08)
    ax_main.set_xticks([-1.0, -0.5, 0.0, 0.5, 1.0])
    ax_main.set_xticklabels(["−1.0", "−0.5", "0.0", "0.5", "1.0"])
    ax_main.set_yticks([0, 2, 4])
    ax_main.tick_params(labelsize=17)

    _style_clean_axes(ax_main, spine_lw=3.4, tick_len=7.5, tick_w=3.2)
    ax_main.spines["left"].set_bounds(0, 4)
    ax_main.spines["bottom"].set_bounds(-1.0, 1.0)
    ax_main.set_xlabel("稳健相关系数 (bicor)", fontsize=21, labelpad=10, color="#111111")

    # 左上角面板标号 A
    fig.text(0.018, 0.905, "A", fontsize=22, fontweight="bold", color="#111111", ha="left", va="center")

    # 左侧浅灰标题条（严格对齐原图几何）
    lbar = Rectangle(
        (0.073, 0.850), 0.537, 0.074,
        transform=fig.transFigure,
        facecolor=cols["bar_gray"], edgecolor="none", zorder=10,
    )
    fig.add_artist(lbar)
    fig.text(
        0.073 + 0.537 / 2.0, 0.850 + 0.074 / 2.0,
        "全局特征与输入强度相关性",
        ha="center", va="center",
        fontsize=20.0, fontweight="bold", color="#111111", zorder=11,
    )

    # ========== 右侧双回归子面板 ==========
    # 面板标号 B（对齐原图右侧左上角的粗体标号位置）
    fig.text(0.642, 0.905, "B", fontsize=22, fontweight="bold", color="#111111", ha="left", va="center")

    ax_r1 = fig.add_axes([0.728, 0.592, 0.222, 0.278])
    _draw_regression_panel(
        ax_r1, fig, x_r, y_a2, "核心-A2", cols,
        bar_rect=(0.728, 0.881, 0.222, 0.043),
    )

    ax_r2 = fig.add_axes([0.728, 0.118, 0.222, 0.278])
    _draw_regression_panel(
        ax_r2, fig, x_r, y_d2, "核心-D2", cols,
        bar_rect=(0.728, 0.407, 0.222, 0.043),
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
