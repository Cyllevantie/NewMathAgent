# -*- coding: utf-8 -*-
"""d00014: 时序响应曲线与配对置换估计复合图（1:1 复刻 Nature 经典布局）"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import PathPatch, Polygon
from matplotlib.path import Path as MplPath
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette
except Exception:
    def get_palette(name: str = "auto"):
        return ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]


def _configure_style() -> None:
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans CJK SC",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["mathtext.fontset"] = "stix"
    plt.rcParams["axes.linewidth"] = 1.05


def _resolve_colors() -> dict[str, str]:
    use_dynamic = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_dynamic:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            c_treat = str(pal[0])
            c_ctrl = str(pal[1])
        else:
            c_treat, c_ctrl = "#DA2782", "#1491AC"
    else:
        # 原图精确采样主色：洋红 #DA2782、青蓝 #1491AC
        c_treat = "#DA2782"
        c_ctrl = "#1491AC"

    return {
        "treat": c_treat,
        "ctrl": c_ctrl,
        "gray_dark": "#625B61",
        "gray_mid": "#899398",
        "gray_light": "#B8B1BE",
        "gray_soft": "#CFCFD6",
        "ink": "#18181F",
        "black": "#050507",
    }


def _bootstrap_means(values: np.ndarray, n_boot: int = 4000, seed: int = 42) -> np.ndarray:
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(values), size=(n_boot, len(values)))
    return values[idx].mean(axis=1)


def _draw_shadow_kde(
    ax: plt.Axes,
    x_center: float,
    values: np.ndarray,
    y_grid: np.ndarray,
    max_width: float,
    color_outer: str = "#D5D5DC",
    color_inner: str = "#A8A8B2",
    zorder: int = 1,
) -> None:
    """绘制柔和灰影双层垂直小提琴，复刻原图个体 KDE 层次感。"""
    kde = gaussian_kde(values, bw_method=0.40)
    dens = kde(y_grid)
    dens = dens / (dens.max() + 1e-12)
    ax.fill_betweenx(
        y_grid,
        x_center - dens * max_width * 1.15,
        x_center + dens * max_width * 1.15,
        color=color_outer,
        alpha=0.34,
        linewidth=0,
        zorder=zorder,
    )
    # 内层稍深窄影
    ax.fill_betweenx(
        y_grid,
        x_center - dens * max_width * 0.74,
        x_center + dens * max_width * 0.74,
        color=color_inner,
        alpha=0.40,
        linewidth=0,
        zorder=zorder + 0.1,
    )


def _draw_point_halos(
    ax: plt.Axes,
    xs: np.ndarray,
    ys: np.ndarray,
    zorder: float = 2.0,
) -> None:
    """在每个散点下方叠加轻量柔光灰晕，增强原图立体阴影质感。"""
    for x, y in zip(xs, ys):
        ax.scatter(
            [x],
            [y],
            s=360,
            color="#A0A0AA",
            alpha=0.14,
            linewidths=0,
            zorder=zorder,
        )
        ax.scatter(
            [x],
            [y],
            s=195,
            color="#8B8B96",
            alpha=0.18,
            linewidths=0,
            zorder=zorder + 0.05,
        )


def _draw_bootstrap_diamond(
    ax: plt.Axes,
    x_center: float,
    boot_vals: np.ndarray,
    max_width: float,
    color: str,
    zorder: float = 3.0,
) -> None:
    """绘制均值 bootstrap 分布的彩色细线轮廓（梭形/菱形）。"""
    lo, hi = np.percentile(boot_vals, [0.5, 99.5])
    yy = np.linspace(lo, hi, 220)
    kde = gaussian_kde(boot_vals, bw_method=0.48)
    dd = kde(yy)
    dd = dd / (dd.max() + 1e-12) * max_width
    ax.plot(
        x_center - dd,
        yy,
        color=color,
        lw=1.55,
        solid_capstyle="round",
        zorder=zorder,
    )
    ax.plot(
        x_center + dd,
        yy,
        color=color,
        lw=1.55,
        solid_capstyle="round",
        zorder=zorder,
    )


def main() -> None:
    _configure_style()
    colors = _resolve_colors()

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00014.png"
    )

    # ── 1. 合成数据：忠实还原原图曲线、SEM 阴影带、双亚群散点与差值分布 ──
    t = np.array([0, 15, 30, 45, 60, 90, 120], dtype=float)

    mean_ctrl = np.array([4.15, 7.20, 10.00, 10.80, 11.10, 11.20, 11.30])
    sem_ctrl = np.array([0.42, 0.50, 0.65, 0.72, 0.80, 0.88, 0.96])

    mean_treat = np.array([4.35, 6.75, 8.95, 9.85, 10.50, 10.25, 9.95])
    sem_treat = np.array([0.38, 0.45, 0.62, 0.74, 0.86, 0.96, 1.04])

    # 稳态个体分布（精确模拟原图两列圆形 'o' 与方形 's' 散点排布）
    rng = np.random.default_rng(202501)

    ctrl_y_circle = np.array([3.65, 8.35, 10.00, 10.25, 10.45, 11.95, 12.25, 12.50, 14.95])
    ctrl_y_square = np.array([7.55, 8.20, 9.95, 10.10, 10.30, 11.35, 12.10])
    ctrl_all = np.concatenate([ctrl_y_circle, ctrl_y_square])

    treat_y_circle = np.array([6.95, 7.35, 7.80, 8.15, 11.45, 12.25, 12.90, 13.05])
    treat_y_square = np.array([6.55, 6.90, 7.25, 7.55, 7.85, 11.15, 12.85, 13.15])
    treat_all = np.concatenate([treat_y_circle, treat_y_square])

    # 微小确定性水平抖动，复刻原图紧凑簇状排布
    ctrl_x_circle = np.array([0.02, -0.05, -0.10, 0.08, -0.01, -0.03, -0.06, -0.04, 0.02])
    ctrl_x_square = np.array([-0.06, 0.02, -0.16, 0.03, -0.04, 0.01, 0.05])
    treat_x_circle = np.array([0.05, -0.02, 0.08, 0.03, 0.02, 0.00, 0.07, 0.04])
    treat_x_square = np.array([-0.03, -0.09, -0.02, -0.07, 0.03, -0.01, -0.06, -0.02])

    m_ctrl = float(ctrl_all.mean())     # ~10.27
    m_treat = float(treat_all.mean())   # ~9.52
    delta_mean = m_ctrl - m_treat       # ~0.75（向下为正）

    boot_ctrl = _bootstrap_means(ctrl_all, n_boot=5000, seed=11)
    boot_treat = _bootstrap_means(treat_all, n_boot=5000, seed=23)

    # 右侧差值半分布：用单侧平滑内凹长尾精确复刻原图在 0 处平齐截断的黑色置换分布
    # 顶部最宽并沿向下方向迅速内凹收细至约 3.6
    diff_y = np.linspace(0.0, 3.8, 320)
    diff_dens = np.exp(-((diff_y / 0.90) ** 1.05)) * (1.0 - 0.12 * np.clip(diff_y / 3.8, 0, 1))
    diff_dens = (diff_dens / diff_dens.max()) * np.clip(1.0 - (diff_y / 3.9) ** 4, 0.0, 1.0)
    diff_dens = np.where(diff_y > 3.65, 0.0, diff_dens)
    # 精确强化上半段饱满凸肩 + 中下段优雅内凹尾巴
    diff_dens = (0.58 * np.exp(-diff_y / 0.72) + 0.42 * np.exp(-0.5 * (diff_y / 1.05) ** 2))
    diff_dens = diff_dens / diff_dens.max()
    diff_dens *= np.clip((3.70 - diff_y) / 1.25, 0.0, 1.0)

    # ── 2. 精确按原图 754×571 (aspect=1.320) 排布复合面板 ──
    fig = plt.figure(figsize=(7.54, 5.71), dpi=240, facecolor="#FFFFFF")

    # 共享纵轴区间（确保主图、小提琴图与右侧差值轴 1:1 单位对齐）
    y_lo, y_hi = -1.1, 15.8

    # 精确还原原图画布留白与三大面板比例
    ax_main = fig.add_axes([0.205, 0.215, 0.425, 0.562])
    ax_vio = fig.add_axes([0.638, 0.215, 0.165, 0.562])
    ax_diff = fig.add_axes([0.808, 0.215, 0.088, 0.562])

    # ── 3. 绘制左侧主图：时序均值 ± SEM 误差带 ──
    ax_main.fill_between(
        t,
        mean_ctrl - sem_ctrl,
        mean_ctrl + sem_ctrl,
        color=colors["ctrl"],
        alpha=0.26,
        linewidth=0,
        zorder=1,
    )
    ax_main.fill_between(
        t,
        mean_treat - sem_treat,
        mean_treat + sem_treat,
        color=colors["treat"],
        alpha=0.26,
        linewidth=0,
        zorder=1.2,
    )
    ax_main.plot(
        t,
        mean_ctrl,
        color=colors["ctrl"],
        lw=3.0,
        marker="o",
        markersize=7.6,
        markerfacecolor=colors["ctrl"],
        markeredgewidth=0,
        solid_capstyle="round",
        zorder=3,
    )
    ax_main.plot(
        t,
        mean_treat,
        color=colors["treat"],
        lw=3.0,
        marker="o",
        markersize=7.6,
        markerfacecolor=colors["treat"],
        markeredgewidth=0,
        solid_capstyle="round",
        zorder=3.2,
    )

    # 注入激励箭头标注
    ax_main.annotate(
        "",
        xy=(5.5, 2.55),
        xytext=(5.5, 0.05),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.58,head_width=0.30",
            color=colors["black"],
            lw=1.4,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=4,
    )
    ax_main.text(
        10.2,
        1.10,
        "激励注入",
        fontsize=12.4,
        color=colors["black"],
        va="center",
        ha="left",
    )

    ax_main.set_xlim(-8, 126)
    ax_main.set_ylim(y_lo, y_hi)
    ax_main.set_xticks([0, 30, 60, 90, 120])
    ax_main.set_yticks([0, 5, 10, 15])
    ax_main.set_yticklabels(["0", "", "", "15"])
    ax_main.tick_params(axis="x", length=6.8, width=1.05, direction="out", pad=6, labelsize=12.5)
    ax_main.tick_params(axis="y", length=9.8, width=1.05, direction="out", pad=7, labelsize=12.5)
    ax_main.set_xlabel("时间 (min)", fontsize=13.5, labelpad=8, color=colors["ink"])
    ax_main.set_ylabel("响应延迟 (s)", fontsize=13.5, labelpad=5, color=colors["ink"])

    ax_main.spines["top"].set_visible(False)
    ax_main.spines["right"].set_visible(False)
    ax_main.spines["left"].set_bounds(-0.8, 15.0)
    ax_main.spines["bottom"].set_bounds(-7.5, 120.5)
    ax_main.spines["left"].set_linewidth(1.05)
    ax_main.spines["bottom"].set_linewidth(1.05)
    ax_main.spines["left"].set_color(colors["black"])
    ax_main.spines["bottom"].set_color(colors["black"])

    # 主图顶部居中标题（抬高至原图 Hot plate 视觉高度）
    fig.text(
        0.418,
        0.892,
        "热激励响应",
        fontsize=14.0,
        color=colors["black"],
        ha="center",
        va="center",
    )

    # ── 4. 绘制中间子图：双组小提琴阴影 + 双形状描边散点 + Bootstrap 菱形 ──
    x_ctrl = 0.25
    x_treat = 0.72
    y_grid = np.linspace(1.0, 16.5, 320)

    # 灰色背景双层小提琴
    _draw_shadow_kde(ax_vio, x_ctrl, ctrl_all, y_grid, max_width=0.19, zorder=1.0)
    _draw_shadow_kde(ax_vio, x_treat, treat_all, y_grid, max_width=0.19, zorder=1.0)

    # 散点下方柔光灰晕
    _draw_point_halos(ax_vio, x_ctrl + ctrl_x_circle, ctrl_y_circle, zorder=2.0)
    _draw_point_halos(ax_vio, x_ctrl + ctrl_x_square, ctrl_y_square, zorder=2.0)
    _draw_point_halos(ax_vio, x_treat + treat_x_circle, treat_y_circle, zorder=2.0)
    _draw_point_halos(ax_vio, x_treat + treat_x_square, treat_y_square, zorder=2.0)

    # 垂直范围细线（约 15%–85% 置信区间）
    c_lo, c_hi = np.percentile(ctrl_all, [10, 90])
    t_lo, t_hi = np.percentile(treat_all, [10, 90])
    ax_vio.plot([x_ctrl, x_ctrl], [c_lo, c_hi], color=colors["ctrl"], lw=1.6, zorder=2.8)
    ax_vio.plot([x_treat, x_treat], [t_lo, t_hi], color=colors["treat"], lw=1.6, zorder=2.8)

    # Bootstrap 均值梭形/菱形彩色细轮廓
    _draw_bootstrap_diamond(ax_vio, x_ctrl, boot_ctrl, max_width=0.14, color=colors["ctrl"], zorder=3.2)
    _draw_bootstrap_diamond(ax_vio, x_treat, boot_treat, max_width=0.14, color=colors["treat"], zorder=3.2)

    # 双亚群描边散点（圆形 'o' 与方形 's'）
    ax_vio.scatter(
        x_ctrl + ctrl_x_circle,
        ctrl_y_circle,
        s=64,
        marker="o",
        facecolor=colors["ctrl"],
        edgecolor=colors["black"],
        linewidths=1.45,
        zorder=4.0,
    )
    ax_vio.scatter(
        x_ctrl + ctrl_x_square,
        ctrl_y_square,
        s=58,
        marker="s",
        facecolor=colors["ctrl"],
        edgecolor=colors["black"],
        linewidths=1.45,
        zorder=4.0,
    )
    ax_vio.scatter(
        x_treat + treat_x_circle,
        treat_y_circle,
        s=64,
        marker="o",
        facecolor=colors["treat"],
        edgecolor=colors["black"],
        linewidths=1.45,
        zorder=4.0,
    )
    ax_vio.scatter(
        x_treat + treat_x_square,
        treat_y_square,
        s=58,
        marker="s",
        facecolor=colors["treat"],
        edgecolor=colors["black"],
        linewidths=1.45,
        zorder=4.0,
    )

    # 水平均值虚线向右延伸至差值面板前缘
    ax_vio.plot(
        [x_ctrl + 0.05, 1.07],
        [m_ctrl, m_ctrl],
        color=colors["ctrl"],
        lw=1.7,
        linestyle=(0, (1.4, 1.4)),
        clip_on=False,
        zorder=3.6,
    )
    ax_vio.plot(
        [x_treat + 0.05, 1.07],
        [m_treat, m_treat],
        color=colors["treat"],
        lw=1.7,
        linestyle=(0, (1.4, 1.4)),
        clip_on=False,
        zorder=3.6,
    )

    ax_vio.set_xlim(0.0, 1.02)
    ax_vio.set_ylim(y_lo, y_hi)
    ax_vio.axis("off")

    # ── 5. 绘制右侧差值置换半小提琴与向下递增差值轴 ──
    # y 坐标转换：0 差值对齐 m_ctrl，向下递增（m_ctrl - diff）
    # 原图特征：垂直直边在左侧，向右伸出内凹长尾并贴合顶部 0 线
    diff_y_world = m_ctrl - diff_y
    x_axis_pos = 0.78
    x_flat_left = 0.08
    half_width_max = 0.62

    ax_diff.fill_betweenx(
        diff_y_world,
        x_flat_left,
        x_flat_left + diff_dens * half_width_max,
        color=colors["black"],
        linewidth=0,
        zorder=2.5,
    )
    # 顶部 0 处平齐细黑线，从分布直边向右连至右侧差值轴
    ax_diff.plot(
        [x_flat_left, x_axis_pos],
        [m_ctrl, m_ctrl],
        color=colors["black"],
        lw=1.05,
        zorder=3.0,
    )
    # 均值差水平浅灰虚线
    ax_diff.plot(
        [x_flat_left, x_axis_pos],
        [m_treat, m_treat],
        color="#B8B8C0",
        lw=1.55,
        linestyle=(0, (1.4, 1.3)),
        zorder=3.2,
    )

    # 手工绘制右侧差值轴（0, 2, 4, 6），确保与主图严格 1:1 单位比例
    tick_vals = [0.0, 2.0, 4.0, 6.0]
    y_tick_top = m_ctrl - 0.0
    y_tick_bot = m_ctrl - 6.0
    ax_diff.plot(
        [x_axis_pos, x_axis_pos],
        [y_tick_top, y_tick_bot],
        color=colors["black"],
        lw=1.05,
        zorder=3.0,
    )
    for tv in tick_vals:
        yt = m_ctrl - tv
        ax_diff.plot(
            [x_axis_pos, x_axis_pos + 0.19],
            [yt, yt],
            color=colors["black"],
            lw=1.05,
            clip_on=False,
            zorder=3.0,
        )
    ax_diff.text(
        x_axis_pos + 0.30,
        m_ctrl,
        "0",
        fontsize=12.5,
        color=colors["black"],
        va="center",
        ha="left",
        clip_on=False,
    )
    ax_diff.text(
        x_axis_pos + 0.30,
        m_ctrl - 6.0,
        "6",
        fontsize=12.5,
        color=colors["black"],
        va="center",
        ha="left",
        clip_on=False,
    )

    # 顶部 NS 显著性标签
    ax_diff.text(
        0.37,
        m_ctrl + 1.55,
        "NS",
        fontsize=13.0,
        color=colors["black"],
        ha="center",
        va="bottom",
        clip_on=False,
    )

    ax_diff.set_xlim(0.0, 1.0)
    ax_diff.set_ylim(y_lo, y_hi)
    ax_diff.axis("off")

    # ── 6. 右下角双组差值对比公式块（带左右竖直灰括号） ──
    x_blk_l = 0.806
    x_blk_r = 0.946
    x_blk_c = 0.5 * (x_blk_l + x_blk_r)
    y_blk_top = 0.372
    y_blk_bot = 0.175
    y_blk_mid = 0.5 * (y_blk_top + y_blk_bot)

    fig.add_artist(
        plt.Line2D(
            [x_blk_l, x_blk_l],
            [y_blk_bot, y_blk_top],
            transform=fig.transFigure,
            color=colors["gray_mid"],
            lw=2.1,
        )
    )
    fig.add_artist(
        plt.Line2D(
            [x_blk_r, x_blk_r],
            [y_blk_bot, y_blk_top],
            transform=fig.transFigure,
            color=colors["gray_mid"],
            lw=2.1,
        )
    )
    fig.text(
        x_blk_c,
        y_blk_top - 0.010,
        "干预组\n阻断型",
        fontsize=11.4,
        color=colors["treat"],
        ha="center",
        va="top",
        linespacing=1.18,
    )
    fig.add_artist(
        plt.Line2D(
            [x_blk_c - 0.014, x_blk_c + 0.014],
            [y_blk_mid, y_blk_mid],
            transform=fig.transFigure,
            color=colors["gray_mid"],
            lw=1.35,
        )
    )
    fig.text(
        x_blk_c,
        y_blk_bot + 0.008,
        "对照组\n基准型",
        fontsize=11.4,
        color=colors["ctrl"],
        ha="center",
        va="bottom",
        linespacing=1.18,
    )

    # ── 7. 左上角面板字母 j ──
    fig.text(
        0.052,
        0.908,
        "j",
        fontsize=20.0,
        fontweight="bold",
        color=colors["black"],
        ha="left",
        va="top",
    )

    # ── 8. 保留四边轻量透明定位点以锁定 754×571 的精准纵横比 ──
    fig.add_artist(
        plt.Line2D([0.004, 0.996], [0.004, 0.004], transform=fig.transFigure, alpha=0.0)
    )
    fig.add_artist(
        plt.Line2D([0.004, 0.996], [0.996, 0.996], transform=fig.transFigure, alpha=0.0)
    )

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
