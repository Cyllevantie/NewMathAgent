# -*- coding: utf-8 -*-
"""
d00030: 多模型响应效度分布对比小提琴图
复刻参考：Nature Human Behaviour 风格（单面板 9 组小提琴 + 内嵌 IQR 杆 + 多维空心指标叠加 + 阈值参考虚线 + 底部双行图例）
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib as mpl
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from scipy.stats import gaussian_kde

# 兼容加载 NewMathAgent 公共配色工具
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


def _blend_with_white(hex_color: str, factor: float) -> str:
    """将颜色与白色按比例混合，factor 越大越浅。"""
    rgb = np.array(mcolors.to_rgb(hex_color))
    mixed = rgb * (1.0 - factor) + np.array([1.0, 1.0, 1.0]) * factor
    return mcolors.to_hex(np.clip(mixed, 0.0, 1.0))


def _darken(hex_color: str, factor: float) -> str:
    """适度压暗颜色用于边框或内嵌杆。"""
    rgb = np.array(mcolors.to_rgb(hex_color))
    return mcolors.to_hex(np.clip(rgb * (1.0 - factor), 0.0, 1.0))


def _resolve_colors() -> dict[str, str]:
    """默认严格忠实原图取色；若设置 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS 则实时切换。"""
    use_external = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_external and get_palette is not None:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal.extend(pal)
        base_blue = pal[0]
        return {
            "violin_fill": _blend_with_white(base_blue, 0.56),
            "violin_edge": _darken(base_blue, 0.22),
            "box_bar": _darken(base_blue, 0.22),
            "threshold": pal[2] if len(pal) > 2 else pal[1],
            "m_overall": pal[1],
            "m_front": pal[0],
            "m_attn": _darken(pal[3], 0.20),
            "m_eff": pal[4],
            "m_hon": pal[5],
            "m_spd": pal[6],
            "m_att": pal[7],
            "grid": "#e8e8ec",
            "vgrid": "#f2f2f5",
            "spine": "#2f2f2f",
            "text": "#1f2328",
        }
    return {
        "violin_fill": "#a5cdf2",
        "violin_edge": "#4574b4",
        "box_bar": "#4574b4",
        "threshold": "#f29b7c",
        "m_overall": "#e62c1e",
        "m_front": "#3c57a6",
        "m_attn": "#2f5b70",
        "m_eff": "#008d3a",
        "m_hon": "#f47e06",
        "m_spd": "#7c1e6d",
        "m_att": "#e61a7a",
        "grid": "#e8e8ec",
        "vgrid": "#f2f2f5",
        "spine": "#2f2f2f",
        "text": "#1f2328",
    }


def _generate_distributions(seed: int = 42) -> list[np.ndarray]:
    """合成 9 组响应效度分布：前 3 组为连续多峰偏态分布，后 6 组为 11 级离散主峰珠状分布。"""
    rng = np.random.default_rng(seed)
    n_pts = 1800

    # 1. 线性基准：宽分布，多峰饱满，上部宽泡且下部略带波纹尾延伸至 0.04
    d1 = np.concatenate([
        rng.normal(0.95, 0.048, int(n_pts * 0.24)),
        rng.normal(0.87, 0.046, int(n_pts * 0.26)),
        rng.normal(0.76, 0.048, int(n_pts * 0.13)),
        rng.normal(0.66, 0.055, int(n_pts * 0.11)),
        rng.normal(0.50, 0.072, int(n_pts * 0.12)),
        rng.normal(0.36, 0.046, int(n_pts * 0.065)),
        rng.normal(0.24, 0.042, int(n_pts * 0.035)),
        rng.normal(0.14, 0.032, int(n_pts * 0.025)),
        rng.uniform(0.05, 0.11, int(n_pts * 0.015)),
    ])
    d1 = np.clip(d1, 0.042, 1.045)

    # 2. 开源集成网：主峰 ~0.92，次峰 ~0.82，中段收腰，细尾至 0.04
    d2 = np.concatenate([
        rng.normal(0.96, 0.042, int(n_pts * 0.26)),
        rng.normal(0.885, 0.044, int(n_pts * 0.23)),
        rng.normal(0.79, 0.044, int(n_pts * 0.22)),
        rng.normal(0.68, 0.046, int(n_pts * 0.11)),
        rng.normal(0.55, 0.055, int(n_pts * 0.075)),
        rng.normal(0.41, 0.058, int(n_pts * 0.05)),
        rng.normal(0.27, 0.050, int(n_pts * 0.03)),
        rng.normal(0.15, 0.040, int(n_pts * 0.015)),
        rng.uniform(0.05, 0.14, int(n_pts * 0.01)),
    ])
    d2 = np.clip(d2, 0.042, 1.045)

    # 3. 核支持向量：上部饱满双肩泡 (0.82-1.028)，0.80 以下骤缩为长细尾
    d3 = np.concatenate([
        rng.normal(0.97, 0.035, int(n_pts * 0.30)),
        rng.normal(0.895, 0.036, int(n_pts * 0.42)),
        rng.normal(0.825, 0.034, int(n_pts * 0.17)),
        rng.normal(0.69, 0.055, int(n_pts * 0.048)),
        rng.normal(0.52, 0.068, int(n_pts * 0.025)),
        rng.normal(0.35, 0.065, int(n_pts * 0.016)),
        rng.normal(0.19, 0.055, int(n_pts * 0.011)),
        rng.uniform(0.065, 0.16, int(n_pts * 0.01)),
    ])
    d3 = np.clip(d3, 0.062, 1.026)

    # 4-9. 后 6 组：典型 11 阶离散比率 (k/11)，主峰 0.909，顶部宽平帽 1.00，次峰 0.818，下方可见小珠
    levels = np.array([1.00, 0.909, 0.818, 0.727, 0.636, 0.545, 0.455, 0.364, 0.273, 0.182, 0.091])
    weight_specs = [
        [0.245, 0.435, 0.170, 0.055, 0.028, 0.020, 0.015, 0.012, 0.008, 0.006, 0.006],  # 贝叶斯工具
        [0.235, 0.500, 0.165, 0.038, 0.019, 0.012, 0.009, 0.007, 0.005, 0.005, 0.005],  # 图连接网
        [0.245, 0.505, 0.158, 0.035, 0.017, 0.011, 0.008, 0.007, 0.005, 0.005, 0.004],  # 因果推断
        [0.250, 0.500, 0.158, 0.035, 0.017, 0.011, 0.008, 0.006, 0.005, 0.005, 0.005],  # 多头注意
        [0.250, 0.505, 0.155, 0.034, 0.016, 0.011, 0.008, 0.006, 0.005, 0.005, 0.005],  # 多头注意-R
        [0.255, 0.508, 0.152, 0.032, 0.015, 0.010, 0.008, 0.006, 0.005, 0.005, 0.004],  # 图连接网-R
    ]

    dists = [d1, d2, d3]
    for w in weight_specs:
        probs = np.array(w, dtype=float)
        probs /= probs.sum()
        samples = rng.choice(levels, size=2400, p=probs) + rng.normal(0.0, 0.003, 2400)
        dists.append(np.clip(samples, 0.075, 1.008))

    return dists


def _draw_violin(
    ax: plt.Axes,
    x_pos: float,
    data: np.ndarray,
    is_discrete: bool,
    fill_color: str,
    edge_color: str,
    box_color: str,
    max_half_width: float = 0.36,
) -> None:
    """绘制单个对称小提琴及其内部竖向细须线与粗 IQR 杆。"""
    if is_discrete:
        y_grid = np.linspace(0.068, 1.012, 540)
        kde = gaussian_kde(data, bw_method=0.105)
        dens = kde(y_grid)
        # 复刻原图顶部略微平切感及底部细珠清晰度
        dens = dens / np.max(dens) * max_half_width
        dens[y_grid > 1.000] *= np.linspace(1.0, 0.88, np.sum(y_grid > 1.000))
        dens = np.where((y_grid < 0.78) & (dens < 0.0045), 0.0022, dens)
        # 内部细须与粗 IQR 杆
        q1, q3 = np.percentile(data, [25, 75])
        ax.plot([x_pos, x_pos], [0.75, 1.008], color=box_color, lw=1.05, zorder=2.5)
        ax.plot([x_pos, x_pos], [q1, q3], color=box_color, lw=2.9, solid_capstyle="butt", zorder=2.6)
    else:
        y_low, y_high = float(np.min(data)), float(np.max(data))
        y_grid = np.linspace(max(0.040, y_low), min(1.046, y_high), 360)
        kde = gaussian_kde(data, bw_method=0.165)
        dens = kde(y_grid)
        dens = dens / np.max(dens) * (max_half_width * 0.90)
        # 轻微平顶模拟原图 KDE 截断轮廓
        top_mask = y_grid > (y_grid[-1] - 0.022)
        if np.any(top_mask):
            dens[top_mask] = np.maximum(dens[top_mask], dens[top_mask][0] * np.linspace(1.0, 0.86, np.sum(top_mask)))
        q1, q3 = np.percentile(data, [25, 75])
        w_low = max(0.075, float(np.percentile(data, 1.5)))
        w_high = min(1.00, float(np.percentile(data, 98.5)))
        ax.plot([x_pos, x_pos], [w_low, w_high], color=box_color, lw=1.05, zorder=2.5)
        ax.plot([x_pos, x_pos], [q1, q3], color=box_color, lw=3.0, solid_capstyle="butt", zorder=2.6)

    ax.fill_betweenx(
        y_grid,
        x_pos - dens,
        x_pos + dens,
        facecolor=fill_color,
        edgecolor=edge_color,
        linewidth=1.05,
        alpha=0.92,
        zorder=2,
    )


def main() -> None:
    colors = _resolve_colors()
    dists = _generate_distributions(seed=2026)

    labels = [
        "线性基准",
        "开源集成网",
        "核支持向量",
        "贝叶斯工具",
        "图连接网",
        "因果推断",
        "多头注意",
        "多头注意-R",
        "图连接网-R",
    ]

    # 7 类叠加指标数值（精准复刻原图各列几何位置关系）
    metrics = {
        "overall": [0.646, 0.770, 0.832, 0.870, 0.900, 0.899, 0.905, 0.906, 0.910],
        "front":   [0.725, 0.752, 0.885, 0.895, 0.915, 0.940, 0.935, 0.935, 0.952],
        "attn":    [0.726, 0.830, 0.842, 0.885, 0.901, 0.902, 0.906, 0.907, 0.916],
        "eff":     [0.688, 0.742, 0.900, 0.992, 0.996, 0.996, 0.996, 0.996, 0.996],
        "hon":     [0.761, 0.585, 0.862, 0.956, 0.970, 0.976, 0.976, 0.980, 0.980],
        "spd":     [0.735, 0.732, 0.920, 0.842, 0.905, 0.935, 0.920, 0.922, 0.946],
        "att":     [np.nan, 0.940, np.nan, 0.966, 0.976, 0.970, 0.970, 0.976, 0.982],
    }

    fig, ax = plt.subplots(figsize=(8.8, 5.9), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    xs = np.arange(len(labels), dtype=float)

    # 极淡垂直网格辅助对齐
    for x in xs:
        ax.axvline(x, color=colors["vgrid"], lw=0.65, zorder=0)

    # 水平虚线网格（0.0 到 1.0）
    yticks = np.round(np.arange(0.0, 1.01, 0.1), 1)
    for y in yticks:
        ax.axhline(y, color=colors["grid"], lw=0.75, ls=(0, (5, 4)), zorder=0.5)

    # 关键阈值参考线 y = 0.80
    ax.axhline(0.80, color=colors["threshold"], lw=1.25, ls=(0, (6, 4)), zorder=1.2)

    # 绘制 9 组小提琴
    for i, d in enumerate(dists):
        is_disc = i >= 3
        _draw_violin(
            ax=ax,
            x_pos=xs[i],
            data=d,
            is_discrete=is_disc,
            fill_color=colors["violin_fill"],
            edge_color=colors["violin_edge"],
            box_color=colors["box_bar"],
            max_half_width=0.35 if is_disc else 0.34,
        )

    # 叠加 7 类指标空心标记（层级按原图清晰度微调）
    ax.scatter(
        xs, metrics["overall"], marker="D", s=165, facecolors="none",
        edgecolors=colors["m_overall"], linewidths=1.45, zorder=4.2,
    )
    ax.scatter(
        xs, metrics["front"], marker="D", s=155, facecolors="none",
        edgecolors=colors["m_front"], linewidths=1.45, zorder=4.1,
    )
    ax.scatter(
        xs, metrics["spd"], marker="s", s=58, facecolors="none",
        edgecolors=colors["m_spd"], linewidths=1.55, zorder=4.5,
    )
    ax.scatter(
        xs, metrics["attn"], marker="o", s=26, facecolors="none",
        edgecolors=colors["m_attn"], linewidths=1.45, zorder=4.8,
    )
    ax.scatter(
        xs, metrics["eff"], marker="^", s=74, facecolors="none",
        edgecolors=colors["m_eff"], linewidths=1.55, zorder=4.9,
    )
    ax.scatter(
        xs, metrics["hon"], marker="+", s=82, color=colors["m_hon"],
        linewidths=1.75, zorder=5.0,
    )
    att_vals = np.array(metrics["att"], dtype=float)
    valid_att = ~np.isnan(att_vals)
    ax.scatter(
        xs[valid_att], att_vals[valid_att], marker="x", s=54, color=colors["m_att"],
        linewidths=1.65, zorder=4.7,
    )

    # 坐标轴设置
    ax.set_xlim(-0.48, len(labels) - 0.52)
    ax.set_ylim(-0.04, 1.07)
    ax.set_xticks(xs)
    ax.set_xticklabels(labels, rotation=38, ha="right", rotation_mode="anchor", fontsize=11.4, color=colors["text"])
    ax.set_yticks(yticks)
    ax.set_yticklabels(["0" if y == 0 else f"{y:.1f}" for y in yticks], fontsize=11.0, color=colors["text"])
    ax.set_ylabel("响应效度", fontsize=13.5, color=colors["text"], labelpad=8)
    ax.set_xlabel("评估模型", fontsize=13.5, color=colors["text"], labelpad=7)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(colors["spine"])
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_color(colors["spine"])
    ax.spines["bottom"].set_linewidth(0.95)
    ax.tick_params(axis="both", which="both", color=colors["spine"], length=3.8, width=0.9)

    # 底部双行图例（严格对齐原图 4 + 3 结构）
    legend_handles = [
        # 第一行（按 ncol=4 列主序填入前 4 位，再填第二行？Matplotlib 按 column-major！）
        Line2D([0], [0], linestyle="none", marker="D", markersize=11.0, markerfacecolor="none",
               markeredgecolor=colors["m_overall"], markeredgewidth=1.5, label="综合效度"),
        Line2D([0], [0], linestyle="none", marker="+", markersize=9.0,
               color=colors["m_hon"], markeredgewidth=1.7, label="鲁棒性"),

        Line2D([0], [0], linestyle="none", marker="D", markersize=11.0, markerfacecolor="none",
               markeredgecolor=colors["m_front"], markeredgewidth=1.5, label="综合效度（前验）"),
        Line2D([0], [0], linestyle="none", marker="s", markersize=7.5, markerfacecolor="none",
               markeredgecolor=colors["m_spd"], markeredgewidth=1.5, label="时延约束"),

        Line2D([0], [0], linestyle="none", marker="o", markersize=5.0, markerfacecolor="none",
               markeredgecolor=colors["m_attn"], markeredgewidth=1.4, label="一致性检验"),
        Line2D([0], [0], linestyle="none", marker="x", markersize=7.8,
               color=colors["m_att"], markeredgewidth=1.65, label="样本留存"),

        Line2D([0], [0], linestyle="none", marker="^", markersize=8.5, markerfacecolor="none",
               markeredgecolor=colors["m_eff"], markeredgewidth=1.5, label="收敛效率"),
    ]

    leg = fig.legend(
        handles=legend_handles,
        loc="lower center",
        bbox_to_anchor=(0.515, 0.008),
        ncol=4,
        frameon=False,
        fontsize=11.4,
        handletextpad=0.60,
        columnspacing=2.65,
        labelspacing=0.65,
    )
    for txt in leg.get_texts():
        txt.set_color(colors["text"])

    fig.subplots_adjust(left=0.088, right=0.985, top=0.975, bottom=0.295)

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00030.png")
    out_file = Path(out_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(out_file), dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
