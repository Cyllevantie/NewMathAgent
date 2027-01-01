"""d00059: 高维流形密度等高线 UMAP 与分组可靠度曲线复合图 (1:1 复刻 lib1_08893_p02.png)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
import numpy as np
from scipy.stats import gaussian_kde

# 兼容导入 NewMathAgent 配色工具
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    get_palette = None

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _darken(hex_or_rgb, factor: float = 0.58) -> tuple[float, float, float]:
    r, g, b = to_rgb(hex_or_rgb)
    return (r * factor, g * factor, b * factor)


def _lighten(hex_or_rgb, mix_white: float = 0.55) -> tuple[float, float, float]:
    r, g, b = to_rgb(hex_or_rgb)
    return (
        r * (1.0 - mix_white) + mix_white,
        g * (1.0 - mix_white) + mix_white,
        b * (1.0 - mix_white) + mix_white,
    )


def _resolve_colors():
    """默认 100% 忠实原图玫瑰粉/矢车菊蓝优雅配色；支持环境变量实时换色。"""
    cmap_env = str(os.environ.get("NMA_FIG_CMAP") or "").strip()
    pal_env = str(os.environ.get("NMA_FIG_PALETTE") or "").strip()
    custom_env = str(os.environ.get("NMA_FIG_CUSTOM_COLORS") or "").strip()

    if (pal_env or custom_env) and get_palette is not None:
        pal = list(get_palette("auto"))
        blue_main = pal[0]
        rose_main = pal[1] if len(pal) > 1 else "#D6604D"
        accent = pal[2] if len(pal) > 2 else blue_main
        blue_contour = _darken(blue_main, 0.56)
        red_contour = _darken(rose_main, 0.54)
        badge_color = _lighten(accent, 0.55)
    elif cmap_env:
        cm = plt.get_cmap(cmap_env)
        blue_main = cm(0.28)[:3]
        rose_main = cm(0.78)[:3]
        blue_contour = _darken(blue_main, 0.58)
        red_contour = _darken(rose_main, 0.58)
        badge_color = _lighten(cm(0.55)[:3], 0.45)
    else:
        # 1:1 匹配原图散点/曲线/等高线与采样色板 #E28390, #7283C9, #954759
        blue_main = "#5472CC"
        rose_main = "#EE7077"
        blue_contour = "#1A409A"
        red_contour = "#8B0D18"
        badge_color = "#E6B2E2"

    return {
        "blue_dot": blue_main,
        "rose_dot": rose_main,
        "blue_curve": blue_main if (pal_env or custom_env or cmap_env) else "#456AC4",
        "rose_curve": rose_main if (pal_env or custom_env or cmap_env) else "#F0676D",
        "blue_contour": blue_contour,
        "red_contour": red_contour,
        "badge": badge_color,
    }


def _generate_umap_manifold(seed: int = 2026):
    """合成具有原图鲜明锐利边界、大陆瓣、尖翼、细颈与双峰右半岛特征的 UMAP 流形点云与两组 KDE 采样。"""
    rng = np.random.default_rng(seed)

    # 通过平滑多叶包络场 (metaball/SDF 密度掩模) 进行锐利拒绝采样，彻底消除外围松散噪点!
    blobs = [
        # (cx, cy, rx, ry, ang_deg, weight, p_rose)
        # 左大陆主体
        (-2.75, 0.05, 1.38, 0.92, 6.0, 1.15, 0.48),
        (-1.55, 0.38, 0.98, 1.02, -16.0, 1.05, 0.44),
        (-3.55, -0.35, 0.92, 0.78, 22.0, 1.02, 0.42),
        # 左上尖翼 (玫瑰粉外缘)
        (-4.05, 1.05, 0.38, 0.62, 18.0, 0.92, 0.66),
        (-4.35, 1.88, 0.18, 0.38, 24.0, 0.88, 0.78),
        # 左上分离垂条岛
        (-2.35, 2.85, 0.25, 0.48, 12.0, 0.96, 0.42),
        (-2.55, 3.40, 0.16, 0.28, 20.0, 0.90, 0.50),
        # 左侧尖突翼
        (-4.35, 0.22, 0.48, 0.20, -10.0, 0.86, 0.36),
        # 左下斜尾 (蓝色外缘)
        (-4.25, -1.25, 0.50, 0.28, 36.0, 0.92, 0.26),
        (-4.85, -1.98, 0.34, 0.18, 42.0, 0.88, 0.20),
        # 左下饱满腹部 (高风险玫瑰粉富集)
        (-2.72, -1.35, 1.02, 0.68, 14.0, 1.08, 0.74),
        (-2.22, -2.18, 0.62, 0.44, 20.0, 0.98, 0.80),
        (-1.35, -0.78, 0.76, 0.68, -10.0, 1.02, 0.62),
        # 左上桥接脊
        (-0.82, 1.38, 0.52, 0.38, 16.0, 0.92, 0.42),
        (-0.22, 0.32, 0.66, 0.52, -8.0, 0.94, 0.52),
        # 右大陆中枢 (双等高线叠加区)
        (1.08, 0.12, 0.74, 0.98, -12.0, 1.10, 0.56),
        (1.68, -0.88, 0.74, 0.88, -22.0, 1.08, 0.58),
        (1.38, 1.52, 0.52, 0.72, -6.0, 0.98, 0.36),
        # 右上宽扇半岛
        (2.48, 1.72, 0.68, 0.76, 16.0, 1.04, 0.44),
        (3.32, 2.25, 0.58, 0.48, 22.0, 0.96, 0.58),
        (3.52, 1.35, 0.44, 0.56, -14.0, 0.92, 0.54),
        # 右下水滴尾叶 (粉底 + 右外侧蓝耳钩)
        (2.58, -1.98, 0.72, 0.66, -25.0, 1.06, 0.70),
        (3.16, -2.58, 0.44, 0.38, -15.0, 0.96, 0.78),
        (3.68, -1.48, 0.28, 0.50, -12.0, 0.92, 0.22),
        (2.85, -0.18, 0.34, 0.38, 10.0, 0.86, 0.38),
    ]

    xs_all, ys_all, p_rose_all = [], [], []
    # 分批在包围盒内均匀撒点并按平滑有机包络函数锐利裁剪
    target_n = 26000
    while sum(len(a) for a in xs_all) < target_n:
        cand_x = rng.uniform(-5.4, 4.3, size=36000)
        cand_y = rng.uniform(-3.3, 4.0, size=36000)
        # 轻量高频有机皱褶扭曲边界
        wx = cand_x + 0.14 * np.sin(1.4 * cand_y + 0.4) + 0.08 * np.cos(2.7 * cand_x - 0.8)
        wy = cand_y + 0.13 * np.cos(1.3 * cand_x - 0.5) + 0.08 * np.sin(2.5 * cand_y + 0.6)

        field = np.zeros_like(cand_x)
        rose_num = np.zeros_like(cand_x)
        for cx, cy, rx, ry, ang_d, w, p_r in blobs:
            ang = np.deg2rad(ang_d)
            dx = wx - cx
            dy = wy - cy
            u = dx * np.cos(ang) + dy * np.sin(ang)
            v = -dx * np.sin(ang) + dy * np.cos(ang)
            q2 = (u / rx) ** 2 + (v / ry) ** 2
            val = w * np.exp(-1.55 * q2 ** 1.35)
            field += val
            rose_num += val * p_r

        # 刻意雕刻左大陆与右上半岛之间的适中白色海湾 (忠实原图轮廓而不切断中桥)
        bay1 = 0.52 * np.exp(-((cand_x - 0.12) / 0.52) ** 2 - ((cand_y - 2.18) / 0.85) ** 2)
        bay2 = 0.44 * np.exp(-((cand_x - 0.52) / 0.36) ** 2 - ((cand_y + 2.40) / 0.72) ** 2)
        bay3 = 0.42 * np.exp(-((cand_x - 2.85) / 0.42) ** 2 - ((cand_y - 0.42) / 0.36) ** 2)
        field = field - bay1 - bay2 - bay3

        # 锐利而饱满的有机边界 (消除 RuntimeWarning，同时保留细腻边缘散点)
        accept = field > 0.48
        edge_pos = np.maximum(field - 0.32, 0.0) / 0.16
        jitter_edge = (field > 0.32) & (field <= 0.48) & (rng.random(len(field)) < (edge_pos ** 2.4) * 0.55)
        keep = accept | jitter_edge
        if np.any(keep):
            xs_all.append(cand_x[keep])
            ys_all.append(cand_y[keep])
            denom = np.maximum(field[keep] + bay1[keep] + bay2[keep] + bay3[keep], 1e-6)
            p_rose_all.append(np.clip(rose_num[keep] / denom, 0.08, 0.92))

    x_pts = np.concatenate(xs_all)[:target_n]
    y_pts = np.concatenate(ys_all)[:target_n]
    p_rose = np.concatenate(p_rose_all)[:target_n]
    is_rose = rng.random(target_n) < p_rose

    # 两组等高线 KDE 采样点 (精准复刻原图右上蓝色双峰环 + 中偏下深褐红月牙环)
    def _sample_mix(specs):
        sx_list, sy_list = [], []
        for cx, cy, rx, ry, ang_d, n in specs:
            ang = np.deg2rad(ang_d)
            u = rng.normal(0.0, rx, n)
            v = rng.normal(0.0, ry, n)
            sx_list.append(cx + u * np.cos(ang) - v * np.sin(ang))
            sy_list.append(cy + u * np.sin(ang) + v * np.cos(ang))
        return np.vstack([np.concatenate(sx_list), np.concatenate(sy_list)])

    # 蓝色等高线: 上窄峰 (1.42, 1.55) + 细颈 + 下右峰 (2.60, -1.25)
    kde_blue_pts = _sample_mix([
        (1.42, 1.52, 0.42, 0.62, -16.0, 900),
        (1.62, 0.25, 0.36, 0.68, -14.0, 520),
        (2.42, -1.05, 0.44, 0.58, 28.0, 760),
        (2.68, -1.35, 0.36, 0.44, 24.0, 420),
    ])

    # 深酒红等高线: 紧贴蓝环左下方弯曲延伸
    kde_red_pts = _sample_mix([
        (0.95, 0.22, 0.44, 0.72, -10.0, 760),
        (1.25, -0.58, 0.48, 0.66, 22.0, 820),
        (1.98, -1.52, 0.52, 0.56, 36.0, 720),
        (2.38, -1.92, 0.38, 0.40, 28.0, 380),
    ])

    return x_pts, y_pts, is_rose, kde_blue_pts, kde_red_pts


def _generate_reliability_curves(seed: int = 123):
    """合成阶梯状分组可靠度曲线 (Kaplan-Meier 形态，1:1 匹配原图曲线走势与阶梯数)。"""
    rng = np.random.default_rng(seed)

    # 低风险组 (蓝线): 从 t=1.8 开始缓慢阶梯下降至 t=22.4 约 0.585 (严格单调排序!)
    t_lo_events = np.sort(rng.uniform(1.85, 18.2, size=53))
    t_lo_events = np.concatenate([t_lo_events, np.array([18.4, 19.2, 21.55, 21.75, 22.25])])
    t_lo_events = np.sort(t_lo_events)
    t_lo = np.concatenate([[1.75], t_lo_events, [22.6]])
    n_at_risk = 276.0
    cur_s = 1.0
    vals_lo = [1.0]
    for i, te in enumerate(t_lo_events):
        # 早中期略慢、后期轻微加快
        drop_scale = 0.0052 if te < 14.0 else (0.0085 if te < 21.0 else 0.048)
        if i >= len(t_lo_events) - 3:
            drop_scale = 0.044 if i == len(t_lo_events) - 3 else (0.015 if i == len(t_lo_events) - 2 else 0.068)
        cur_s *= (1.0 - drop_scale * rng.uniform(0.65, 1.35) * (276.0 / max(n_at_risk, 90.0)) * 0.65)
        n_at_risk = max(n_at_risk - rng.uniform(2.5, 4.2), 24.0)
        vals_lo.append(cur_s)
    # 精确线性重缩放至终点比例 [0.985 -> 0.585]，保持全部阶梯质感不变
    arr_lo = np.array(vals_lo, dtype=np.float64)
    arr_lo = 0.985 - (0.985 - 0.585) * (arr_lo[0] - arr_lo) / (arr_lo[0] - arr_lo[-1])
    arr_lo = np.append(arr_lo, arr_lo[-1])

    # 高风险组 (粉红线): 从 t=1.8 开始较陡下降至 t=19.2 处 0.39 并平台延伸到 t=22.6
    t_hi_events = np.sort(rng.uniform(1.85, 19.3, size=82))
    s_hi = [1.0]
    cur_s = 1.0
    for te in t_hi_events:
        w = 1.28 if te < 11.2 else (0.72 if te < 16.5 else 1.05)
        cur_s *= (1.0 - 0.0108 * w * rng.uniform(0.45, 1.55))
        s_hi.append(cur_s)
    arr_hi = np.array(s_hi, dtype=np.float64)
    arr_hi = 0.975 - (0.975 - 0.392) * (arr_hi[0] - arr_hi) / (arr_hi[0] - arr_hi[-1])
    t_hi = np.concatenate([[1.75], t_hi_events, [22.6]])
    arr_hi = np.append(arr_hi, arr_hi[-1])

    return t_lo, arr_lo, t_hi, arr_hi


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00059.png")
    c = _resolve_colors()

    fig = plt.figure(figsize=(11.53, 6.15), dpi=240, facecolor="#FFFFFF")

    # ============================================================
    # 左面板 b: 高维流形密度等高线 UMAP
    # ============================================================
    ax_b = fig.add_axes([0.062, 0.148, 0.425, 0.635], facecolor="#FFFFFF")
    x_pts, y_pts, is_rose, kde_blue_pts, kde_red_pts = _generate_umap_manifold()

    # 随机交错绘制散点，复刻原图蓝粉点阵交融 Stipple 质感
    rng = np.random.default_rng(7)
    order = rng.permutation(len(x_pts))
    xo, yo, ro = x_pts[order], y_pts[order], is_rose[order]
    colors_pts = np.where(ro[:, None], np.array([to_rgb(c["rose_dot"])]), np.array([to_rgb(c["blue_dot"])]))
    ax_b.scatter(
        xo, yo,
        s=5.6,
        c=colors_pts,
        edgecolors="#FFFFFF",
        linewidths=0.14,
        alpha=0.96,
        rasterized=True,
        zorder=2,
    )

    # 计算平滑 2D KDE 等高线 (仅覆盖右侧核心聚集区域)
    gx = np.linspace(-0.7, 4.3, 180)
    gy = np.linspace(-3.4, 3.3, 180)
    GX, GY = np.meshgrid(gx, gy)
    grid_pos = np.vstack([GX.ravel(), GY.ravel()])

    # 簇 B 富集区 (深酒红等高线)
    kde_r = gaussian_kde(kde_red_pts, bw_method=0.40)
    Zr = kde_r(grid_pos).reshape(GX.shape)
    zr_max = float(Zr.max())
    levels_r = np.linspace(0.16 * zr_max, 0.88 * zr_max, 6)
    ax_b.contour(
        GX, GY, Zr,
        levels=levels_r,
        colors=[c["red_contour"]],
        linewidths=1.65,
        linestyles="solid",
        zorder=4,
    )

    # 簇 A 核心区 (深皇家蓝等高线)
    kde_b = gaussian_kde(kde_blue_pts, bw_method=0.38)
    Zb = kde_b(grid_pos).reshape(GX.shape)
    zb_max = float(Zb.max())
    levels_b = np.linspace(0.18 * zb_max, 0.90 * zb_max, 6)
    ax_b.contour(
        GX, GY, Zb,
        levels=levels_b,
        colors=[c["blue_contour"]],
        linewidths=1.65,
        linestyles="solid",
        zorder=5,
    )

    ax_b.set_xlim(-6.15, 4.45)
    ax_b.set_ylim(-3.45, 4.10)
    ax_b.set_xticks([])
    ax_b.set_yticks([])
    for sp in ax_b.spines.values():
        sp.set_visible(False)

    # 左下角简洁 L 形 UMAP 坐标指示角标 (1:1 复刻原图)
    ax_b.plot([-5.75, -5.75, -4.15], [-1.35, -3.22, -3.22], color="#111111", lw=1.50, solid_capstyle="butt", zorder=6)
    ax_b.text(-4.95, -3.52, "UMAP 1", fontsize=11.5, color="#111111", ha="center", va="top")
    ax_b.text(-6.10, -2.28, "UMAP 2", fontsize=11.5, color="#111111", ha="center", va="center", rotation=90)

    # 面板 b 标题与左上淡紫徽章
    fig.text(0.036, 0.892, "b", fontsize=19.5, fontweight="bold", color="#000000", ha="left", va="center")
    swatch = Rectangle((0.072, 0.835), 0.025, 0.019, transform=fig.transFigure, facecolor=c["badge"], edgecolor="none")
    fig.patches.append(swatch)
    fig.text(0.106, 0.844, "高维流形观测样本", fontsize=12.6, color="#1A1A1A", ha="left", va="center")
    fig.text(0.106, 0.806, "(基准仿真数据集)", fontsize=12.0, color="#2D2D2D", ha="left", va="center")

    # 面板 b 下方 2×2 无框图例 (精炼对齐)
    leg_handles_b = [
        Patch(facecolor=c["blue_dot"], edgecolor="none", label="低风险组"),
        Patch(facecolor=c["rose_dot"], edgecolor="none", label="高风险组"),
        Line2D([0], [0], color=c["blue_contour"], lw=3.0, label="簇 A 核心区"),
        Line2D([0], [0], color=c["red_contour"], lw=3.0, label="簇 B 富集区"),
    ]
    fig.legend(
        handles=leg_handles_b,
        loc="lower center",
        bbox_to_anchor=(0.305, 0.022),
        ncol=2,
        frameon=False,
        fontsize=12.2,
        handlelength=1.45,
        handletextpad=0.6,
        columnspacing=1.9,
        labelspacing=0.45,
    )

    # ============================================================
    # 右面板 c: 分组可靠度阶梯曲线 (Kaplan-Meier 形态)
    # ============================================================
    ax_c = fig.add_axes([0.568, 0.175, 0.388, 0.540], facecolor="#FFFFFF")
    t_lo, s_lo, t_hi, s_hi = _generate_reliability_curves()

    ax_c.step(t_lo, s_lo, where="post", color=c["blue_curve"], lw=1.95, zorder=3)
    ax_c.step(t_hi, s_hi, where="post", color=c["rose_curve"], lw=1.95, zorder=3)

    ax_c.set_xlim(0.0, 22.8)
    ax_c.set_ylim(0.18, 1.06)
    ax_c.set_xticks([0, 5, 10, 15, 20])
    ax_c.set_yticks([0.2, 0.4, 0.6, 0.8, 1.0])
    ax_c.tick_params(axis="both", which="major", labelsize=12.0, length=4.5, width=1.05, direction="out", colors="#111111", pad=5)

    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(1.15)
    ax_c.spines["bottom"].set_linewidth(1.15)
    ax_c.spines["left"].set_color("#1A1A1A")
    ax_c.spines["bottom"].set_color("#1A1A1A")

    ax_c.set_xlabel("运行时间 (年)", fontsize=12.8, color="#111111", labelpad=8)
    ax_c.set_ylabel("可靠度概率", fontsize=12.8, color="#111111", labelpad=8)

    # 曲线尾部样本/事件计数标注
    ax_c.text(22.4, 0.775, "276/58", fontsize=12.5, color="#111111", ha="right", va="bottom")
    ax_c.text(22.4, 0.448, "265/99", fontsize=12.5, color="#111111", ha="right", va="bottom")

    # 左下角显著性检验统计量
    ax_c.text(0.85, 0.245, r"$P = 1.91 \times 10^{-7}$", fontsize=12.5, color="#111111", ha="left", va="bottom")

    # 右面板右上角简洁无框图例
    leg_handles_c = [
        Patch(facecolor=c["blue_curve"], edgecolor="none", label="低风险组"),
        Patch(facecolor=c["rose_curve"], edgecolor="none", label="高风险组"),
    ]
    ax_c.legend(
        handles=leg_handles_c,
        loc="upper right",
        bbox_to_anchor=(0.98, 1.15),
        frameon=False,
        fontsize=12.5,
        handlelength=1.45,
        handletextpad=0.65,
        labelspacing=0.45,
    )

    # 面板 c 标签与居中标题
    fig.text(0.502, 0.892, "c", fontsize=19.5, fontweight="bold", color="#000000", ha="left", va="center")
    fig.text(0.712, 0.844, "分组可靠度分层曲线", fontsize=13.5, color="#111111", ha="center", va="center")

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
