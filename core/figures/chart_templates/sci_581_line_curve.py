# -*- coding: utf-8 -*-
"""1:1 Chinese-localized & domain-desensitized replication of d00581
(Multi-model scaling law log-curve composite panel, Nature Machine Intelligence Fig. 2).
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


def _resolve_colors():
    """Return exact reference palette by default, or theme-recolored palette when env vars are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or cust_env or cmap_env)

    # Original exact palette
    models = {
        "RP": "#39A69E",       # 随机投影
        "PCA": "#3B52BF",      # 主成分分析
        "LVM": "#EBA81B",      # 潜变量模型
        "Seq": "#D7563B",      # 序列模型
        "State": "#C2B5DC",    # 状态模型
    }
    metrics = {
        "attr": "#9A9A9A",     # 属性互信息
        "clust": "#DC5A72",    # 簇群互信息
        "temp": "#F28B5B",     # 时序互信息
        "spat": "#F4D160",     # 空间互信息
        "img1": "#2E9C55",     # 物体二分类
        "img2": "#4862A8",     # 纹理图像分类
        "seq": "#8E52AC",      # 基准序列集
    }
    clusters = [
        "#DEC20A",  # 子簇 1
        "#1E8A38",  # 子簇 2
        "#186A3B",  # 子簇 3
        "#78B0B2",  # 子簇 4
        "#2E9696",  # 子簇 5
        "#3A7EB3",  # 子簇 6
        "#C86716",  # 子簇 7
        "#CE5A6C",  # 子簇 8
        "#941E46",  # 八分类互信息
    ]
    sizes = ["#1E4681", "#EB8055", "#F3AF4A"]  # 150M, 35M, 8M
    ann = {
        "cap": "#0E8080",
        "exp": "#930D7A",
        "sat": "#066508",
        "fit": "#D7563B",
        "diag": "#888888",
    }

    if recolor:
        p = list(get_palette("auto"))
        if len(p) < 10:
            p = (p * 3)[:10]
        cmap = plt.get_cmap(cmap_env) if cmap_env else None
        if cmap is not None:
            def _hex(v):
                r, g, b, _ = cmap(v)
                return "#%02X%02X%02X" % (int(r * 255), int(g * 255), int(b * 255))
            models = {
                "RP": p[0],
                "PCA": p[1],
                "LVM": p[2],
                "Seq": p[3],
                "State": p[4],
            }
            metrics = {
                "attr": _hex(0.15),
                "clust": _hex(0.30),
                "temp": _hex(0.45),
                "spat": _hex(0.60),
                "img1": _hex(0.75),
                "img2": _hex(0.88),
                "seq": _hex(0.95),
            }
            clusters = [_hex(v) for v in np.linspace(0.08, 0.94, 9)]
            sizes = [p[0], p[2], p[4]]
        else:
            models = {
                "RP": p[0],
                "PCA": p[1],
                "LVM": p[2],
                "Seq": p[3],
                "State": p[4],
            }
            metrics = {
                "attr": p[5 % len(p)],
                "clust": p[0],
                "temp": p[1],
                "spat": p[2],
                "img1": p[3],
                "img2": p[4],
                "seq": p[6 % len(p)],
            }
            clusters = [p[i % len(p)] for i in range(9)]
            sizes = [p[0], p[2], p[3]]
        ann = {
            "cap": p[1],
            "exp": p[3],
            "sat": p[2],
            "fit": p[0],
            "diag": p[4],
        }

    return models, metrics, clusters, sizes, ann


def _style_axis(ax, tick_size=7.0, grid=True, grid_axis="both"):
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.75)
        sp.set_color("#222222")
    ax.tick_params(
        axis="both", which="major", direction="out",
        length=2.8, width=0.65, color="#333333",
        labelsize=tick_size, pad=2.2,
    )
    ax.tick_params(axis="both", which="minor", length=0, width=0)
    if grid:
        ax.grid(True, which="major", axis=grid_axis,
                color="#D6D6D6", linestyle="--", linewidth=0.55, zorder=0)
    ax.set_axisbelow(True)


def _draw_section_header(fig, y_pos, title, x0=0.015, x1=0.985, gap_half=0.18):
    """Draw a thin horizontal line broken by a centered Chinese section title."""
    mid = 0.5
    fig.add_artist(Line2D([x0, mid - gap_half], [y_pos, y_pos],
                          color="#333333", linewidth=0.72, transform=fig.transFigure))
    fig.add_artist(Line2D([mid + gap_half, x1], [y_pos, y_pos],
                          color="#333333", linewidth=0.72, transform=fig.transFigure))
    fig.text(mid, y_pos, title, ha="center", va="center",
             fontsize=9.2, color="#1A1A1A", fontweight="normal")


def _sigmoid_mi(x, i_max, x0, slope=0.5):
    """Universal MI noise-scaling curve: I(x) = -0.5*log2(2^(-2*Imax) + (1-2^(-2*Imax))/(1 + (x/x0)^slope))."""
    c = 2.0 ** (-2.0 * i_max)
    u = np.maximum(x / x0, 1e-12)
    z = (u ** (slope / 0.5) + c) / (1.0 - c)
    val = i_max - 0.5 * np.log2(1.0 + 1.0 / np.maximum(z, 1e-15))
    return np.maximum(val, 0.0)


def _cell_scaling_mi(n, i_inf, n0, s):
    """Finite-sample scaling law: I(N) = I_inf - (N/N0)^(-s)."""
    ratio = np.maximum(n / n0, 1e-6)
    return i_inf - (ratio ** (-s))


def main():
    rng = np.random.default_rng(202502)
    models, metrics, clusters, sizes, ann = _resolve_colors()

    # Exact reference aspect ratio: 1822 / 2269 = 0.803
    fig = plt.figure(figsize=(9.2, 11.46), facecolor="#FFFFFF")

    # =========================================================================
    # SECTION 1: 样本规模标度律（高维表征数据）
    # =========================================================================
    _draw_section_header(fig, 0.991, "样本规模标度律（高维表征数据）", gap_half=0.130)
    fig.text(0.012, 0.968, "a", fontsize=12.5, fontweight="bold", ha="left", va="top")
    fig.text(0.415, 0.968, "b", fontsize=12.5, fontweight="bold", ha="left", va="top")

    # --- Panel a ---
    ax_a = fig.add_axes([0.059, 0.848, 0.316, 0.111])
    _style_axis(ax_a, tick_size=7.2)

    i_inf_a, n0_a, s_a = 2.00, 190.0, 0.52
    n_curve = np.logspace(1.9, 7.2, 220)
    mi_curve_a = _cell_scaling_mi(n_curve, i_inf_a, n0_a, s_a)

    # Actual-looking scattered points along panel a curve
    n_pts_a = np.array([
        1.1e2, 1.5e2, 2.1e2, 3.0e2, 5.2e2, 1.1e3, 2.3e3,
        6.0e3, 1.7e4, 4.5e4, 1.2e5, 2.2e5, 8.5e5, 3.0e6, 9.0e6,
    ])
    mi_pts_a = _cell_scaling_mi(n_pts_a, i_inf_a, n0_a, s_a) + rng.normal(0, 0.045, len(n_pts_a))
    mi_pts_a = np.clip(mi_pts_a, 0.1, 2.08)
    mi_err_a = np.full_like(mi_pts_a, 0.03)
    mi_err_a[:4] = 0.05

    ax_a.plot(n_curve, mi_curve_a, linestyle=":", color=ann["fit"], linewidth=1.35, zorder=2)
    ax_a.errorbar(
        n_pts_a, mi_pts_a, yerr=mi_err_a, fmt="o",
        color=ann["fit"], markersize=3.8, markeredgecolor="none",
        elinewidth=0.7, capsize=0, zorder=3,
    )

    # Reference lines
    ax_a.axhline(i_inf_a, color=ann["cap"], linestyle="--", linewidth=1.65, zorder=2)
    ax_a.axvline(n0_a, color=ann["sat"], linestyle="--", linewidth=1.65, zorder=2)

    # Tangent scaling exponent line near N0
    n_tan = np.logspace(1.95, 3.45, 50)
    # tangent at n0: I(N0) = I_inf - 1 = 1.0, slope in ln(N) is s_a
    mi_tan = 1.0 + s_a * np.log(n_tan / n0_a) * 0.72
    ax_a.plot(n_tan, mi_tan, color=ann["exp"], linestyle="--", linewidth=1.65, zorder=2)

    # Annotations (generous spacing, zero overlap)
    ax_a.text(3.6e5, 1.72, "容量上限，$I_\\infty$", color=ann["cap"], fontsize=7.8, ha="left", va="center")
    ax_a.text(9.5e2, 1.24, "标度指数，$s$", color=ann["exp"], fontsize=7.8, ha="left", va="center")
    ax_a.text(3.4e2, 0.65, "1-bit 饱和点，$N_0$", color=ann["sat"], fontsize=7.8, ha="left", va="center")

    ax_a.set_xscale("log")
    ax_a.set_xlim(9e1, 1.5e7)
    ax_a.set_ylim(0.0, 2.28)
    ax_a.set_xticks([1e2, 1e3, 1e4, 1e5, 1e6, 1e7])
    ax_a.set_yticks([0.0, 0.5, 1.0, 1.5, 2.0])
    ax_a.set_xlabel("样本数量", fontsize=8.4, labelpad=3.0)
    ax_a.set_ylabel("时序互信息（bits）", fontsize=8.4, labelpad=3.0)

    # --- Panel b ---
    ax_b = fig.add_axes([0.483, 0.848, 0.335, 0.111])
    _style_axis(ax_b, tick_size=7.0)

    # Diagonal guide line
    dx = np.logspace(-5.3, 8.2, 60)
    ax_b.plot(dx, dx, linestyle="--", color=ann["diag"], linewidth=1.25, zorder=1)

    model_order_b = [("PCA", "主成分分析"), ("LVM", "潜变量模型"), ("Seq", "序列模型"), ("State", "状态模型")]
    metric_markers_b = [("o", "属性互信息"), ("s", "簇群互信息"), ("^", "时序互信息"), ("D", "空间互信息")]

    for m_key, _ in model_order_b:
        c = models[m_key]
        for mk, _ in metric_markers_b:
            if m_key == "PCA":
                lx = rng.uniform(0.3, 3.8, 12)
                ly = np.where(lx < 1.2, lx * 0.92 + rng.normal(0, 0.18, 12),
                              0.25 + rng.normal(0, 0.12, 12))
                if mk == "^":
                    lx = rng.uniform(1.8, 5.8, 8)
                    ly = 0.55 + rng.normal(0, 0.25, 8)
            elif m_key == "LVM":
                lx = rng.uniform(-4.8, 3.2, 13)
                ly = lx + rng.normal(0, 0.28, 13)
            elif m_key == "Seq":
                lx = rng.uniform(-4.6, 4.8, 13)
                ly = np.where(lx < 2.2, lx + rng.normal(0, 0.32, 13),
                              2.0 + rng.normal(0, 0.7, 13))
            else:  # State
                lx = rng.uniform(-1.5, 4.5, 11)
                ly = lx * 1.05 + 0.35 + rng.normal(0, 0.65, 11)
                if mk == "^":
                    lx = np.array([2.2, 3.1, 3.8, 4.2, 1.5, 0.4, 2.7])
                    ly = np.array([4.3, 5.9, 6.2, 4.9, 2.5, 0.8, 3.5])
            ax_b.scatter(
                10 ** lx, 10 ** ly, s=11.0, marker=mk,
                color=c, edgecolors="none", alpha=0.88, zorder=3,
            )

    ax_b.set_xscale("log")
    ax_b.set_yscale("log")
    ax_b.set_xlim(10 ** -5.6, 10 ** 8.5)
    ax_b.set_ylim(10 ** -6.8, 10 ** 8.0)
    ax_b.set_xticks([1e-4, 1e-2, 1e0, 1e2, 1e4, 1e6, 1e8])
    ax_b.set_yticks([1e-6, 1e-3, 1e0, 1e3, 1e6])
    ax_b.set_xlabel("$N / N_0$", fontsize=8.8, labelpad=2.5)
    ax_b.set_ylabel("$(I_\\infty - I)^{-1/s}$", fontsize=8.6, labelpad=2.5)

    # Combined legend right of panel b
    handles_b = [Line2D([0], [0], linestyle="none", label="模型")]
    for m_key, m_lbl in model_order_b:
        handles_b.append(
            Line2D([0], [0], marker="o", linestyle="none", color=models[m_key],
                   markersize=4.8, label=m_lbl)
        )
    handles_b.append(Line2D([0], [0], linestyle="none", label="指标"))
    for mk, mk_lbl in metric_markers_b:
        handles_b.append(
            Line2D([0], [0], marker=mk, linestyle="none", color="#111111",
                   markersize=4.5, label=mk_lbl)
        )
    leg_b = ax_b.legend(
        handles=handles_b, loc="center left", bbox_to_anchor=(1.025, 0.45),
        frameon=False, fontsize=7.5, handletextpad=0.35, labelspacing=0.46, borderaxespad=0.0,
    )
    for txt in leg_b.get_texts():
        if txt.get_text() in ("模型", "指标"):
            txt.set_fontsize(8.0)
            txt.set_fontweight("normal")
            txt.set_color("#1A1A1A")
            txt.set_x(-16)

    # =========================================================================
    # SECTION 2: 高维表征数据中的噪声标度律
    # =========================================================================
    _draw_section_header(fig, 0.790, "高维表征数据中的噪声标度律", gap_half=0.125)
    fig.text(0.012, 0.774, "c", fontsize=12.5, fontweight="bold", ha="left", va="top")

    c_specs = [
        {
            "ylabel": "属性互信息", "xlim": (2.5, 5.5e4), "ylim": (-0.25, 5.75),
            "xticks": [1e1, 1e4], "yticks": [0, 2, 4],
            "params": {
                "RP": (3.7, 3600, 0.56), "PCA": (4.0, 2200, 0.62),
                "LVM": (5.5, 1300, 0.52), "Seq": (3.85, 650, 0.55), "State": (4.1, 1100, 0.52),
            },
        },
        {
            "ylabel": "簇群互信息", "xlim": (2.5, 5.5e4), "ylim": (-0.12, 2.38),
            "xticks": [1e1, 1e4], "yticks": [0, 1, 2],
            "params": {
                "RP": (0.62, 5000, 0.55), "PCA": (1.82, 2200, 0.60),
                "LVM": (2.05, 1250, 0.56), "Seq": (1.30, 820, 0.58), "State": (2.0, 3200, 0.50),
            },
        },
        {
            "ylabel": "时序互信息", "xlim": (2.5, 5.5e4), "ylim": (-0.12, 2.75),
            "xticks": [1e1, 1e4], "yticks": [0, 1, 2],
            "params": {
                "RP": (0.90, 4800, 0.56), "PCA": (1.30, 2800, 0.58),
                "LVM": (2.55, 1050, 0.55), "Seq": (2.08, 600, 0.56), "State": (2.30, 2600, 0.48),
            },
        },
        {
            "ylabel": "空间互信息", "xlim": (1.5, 3.8e3), "ylim": (-0.15, 3.15),
            "xticks": [1e1, 1e2, 1e3], "yticks": [0, 1, 2, 3],
            "params": {
                "RP": (0.58, 1200, 0.52), "PCA": (2.75, 1600, 0.55),
                "LVM": (2.40, 420, 0.55), "Seq": (1.42, 210, 0.58), "State": (2.55, 780, 0.50),
            },
        },
    ]
    model_order_all = [("RP", "随机投影"), ("PCA", "主成分分析"), ("LVM", "潜变量模型"),
                       ("Seq", "序列模型"), ("State", "状态模型")]

    c_xs = [0.059, 0.264, 0.470, 0.676]
    c_w, c_y, c_h = 0.145, 0.654, 0.111
    for idx, spec in enumerate(c_specs):
        ax = fig.add_axes([c_xs[idx], c_y, c_w, c_h])
        _style_axis(ax, tick_size=7.0)
        x_lo, x_hi = spec["xlim"]
        xg = np.logspace(np.log10(x_lo * 1.4), np.log10(x_hi * 0.72), 140)
        xp = np.logspace(np.log10(x_lo * 1.8), np.log10(x_hi * 0.45), 14)

        for m_key, _ in model_order_all:
            imax, x0, sl = spec["params"][m_key]
            col = models[m_key]
            yg = _sigmoid_mi(xg, imax, x0, sl)
            band = 0.055 * yg + 0.025
            if m_key == "State" and idx in (1, 3):
                band = band * 1.8
            ax.fill_between(xg, np.maximum(yg - band, -0.05), yg + band,
                            color=col, alpha=0.19, linewidth=0, zorder=1)
            ax.plot(xg, yg, color=col, linestyle="--", linewidth=1.25, zorder=2)

            yp = _sigmoid_mi(xp, imax, x0, sl) + rng.normal(0, 0.045 * max(imax, 0.8), len(xp))
            if idx == 1 and m_key == "Seq":
                yp[-4:-2] -= 0.18
            ax.scatter(xp, np.clip(yp, -0.05, spec["ylim"][1] - 0.12),
                       s=17, color=col, edgecolors="white", linewidths=0.35, zorder=3)

        ax.set_xscale("log")
        ax.set_xlim(*spec["xlim"])
        ax.set_ylim(*spec["ylim"])
        ax.set_xticks(spec["xticks"])
        ax.set_yticks(spec["yticks"])
        ax.set_xlabel("单样本信号计数", fontsize=8.0, labelpad=3.0)
        ax.set_ylabel(spec["ylabel"], fontsize=8.2, labelpad=2.8)

    # Legend right of panel c
    handles_c = [
        Line2D([0], [0], marker="o", linestyle="none", color=models[k],
               markersize=5.2, label=lbl)
        for k, lbl in model_order_all
    ]
    leg_c = fig.legend(
        handles=handles_c, title="模型", loc="center left",
        bbox_to_anchor=(0.836, 0.710), frameon=False,
        fontsize=7.6, title_fontsize=8.2, handletextpad=0.38, labelspacing=0.52,
    )
    leg_c._legend_box.align = "left"

    # =========================================================================
    # SECTION 3: 通用噪声标度律（表征、序列与图像）
    # =========================================================================
    _draw_section_header(fig, 0.592, "通用噪声标度律（表征、序列与图像）", gap_half=0.148)
    fig.text(0.012, 0.575, "d", fontsize=12.5, fontweight="bold", ha="left", va="top")
    fig.text(0.390, 0.575, "e", fontsize=12.5, fontweight="bold", ha="left", va="top")

    # --- Panel d ---
    ax_d = fig.add_axes([0.059, 0.445, 0.304, 0.112])
    _style_axis(ax_d, tick_size=7.2)

    i_max_d, eta_bar_d = 2.04, 290.0
    xd_curve = np.logspace(0.75, 3.85, 220)
    yd_curve = _sigmoid_mi(xd_curve, i_max_d, eta_bar_d, 0.52)

    xd_pts = np.array([10.5, 18.0, 35.0, 62.0, 115.0, 210.0, 390.0, 740.0, 1380.0, 2600.0])
    yd_pts = _sigmoid_mi(xd_pts, i_max_d, eta_bar_d, 0.52) + rng.normal(0, 0.04, len(xd_pts))
    yd_pts_b = _sigmoid_mi(xd_pts[:5], i_max_d, eta_bar_d, 0.52) + rng.normal(0, 0.04, 5)
    yerr_d = 0.04 + 0.03 * rng.random(len(xd_pts))

    ax_d.plot(xd_curve, yd_curve, linestyle=":", color=ann["fit"], linewidth=1.35, zorder=2)
    ax_d.errorbar(xd_pts, yd_pts, yerr=yerr_d, fmt="o", color=ann["fit"],
                  markersize=4.6, markeredgecolor="white", markeredgewidth=0.45,
                  elinewidth=0.8, capsize=2.0, zorder=3)
    ax_d.scatter(xd_pts[:5], yd_pts_b, s=16, color=ann["fit"],
                 edgecolors="white", linewidths=0.4, zorder=3)

    ax_d.axhline(i_max_d, color=ann["cap"], linestyle="--", linewidth=1.65, zorder=2)
    ax_d.axvline(eta_bar_d, color=ann["sat"], linestyle="--", linewidth=1.65, zorder=2)

    ax_d.text(4.1e2, 2.24, "容量上限，$I_{\\max}$", color=ann["cap"], fontsize=7.8, ha="left", va="center")
    ax_d.text(4.1e2, 0.62, "灵敏度，$\\bar{\\eta}$", color=ann["sat"], fontsize=7.8, ha="left", va="center")

    ax_d.set_xscale("log")
    ax_d.set_xlim(4.0, 7.2e3)
    ax_d.set_ylim(0.0, 2.52)
    ax_d.set_xticks([1e1, 1e2, 1e3])
    ax_d.set_yticks([0.0, 0.5, 1.0, 1.5, 2.0, 2.5])
    ax_d.set_xlabel("单样本信号计数", fontsize=8.4, labelpad=3.0)
    ax_d.set_ylabel("时序互信息（bits）", fontsize=8.4, labelpad=3.0)

    # --- Panel e ---
    ax_e = fig.add_axes([0.466, 0.445, 0.354, 0.112])
    _style_axis(ax_e, tick_size=7.0)

    z_grid = np.logspace(-6.2, 5.6, 260)
    y_univ = -0.5 * np.log2(1.0 + 1.0 / z_grid)

    e_series = [
        ("attr", "属性互信息", -5.9, 1.8, 120, 0.22),
        ("clust", "簇群互信息", -3.8, 0.6, 42, 0.14),
        ("temp", "时序互信息", -4.6, 0.8, 48, 0.16),
        ("spat", "空间互信息", -4.8, 1.0, 50, 0.15),
        ("img1", "物体二分类", -1.4, 3.8, 38, 0.10),
        ("img2", "纹理图像分类", -0.8, 4.4, 42, 0.10),
        ("seq", "基准序列集", -1.2, 4.1, 36, 0.11),
    ]
    for key, _, zmin, zmax, npts, sig in e_series:
        lz = rng.uniform(zmin, zmax, npts)
        z = 10 ** lz
        y = -0.5 * np.log2(1.0 + 1.0 / z) + rng.normal(0, sig, npts)
        ax_e.scatter(z, np.clip(y, -10.3, 0.45), s=10.5, color=metrics[key],
                     edgecolors="none", alpha=0.84, zorder=2 if key == "attr" else 3)

    ax_e.plot(z_grid, y_univ, linestyle="--", color=ann["diag"], linewidth=1.45, zorder=4)

    ax_e.set_xscale("log")
    ax_e.set_xlim(1e-6, 3e5)
    ax_e.set_ylim(-10.5, 0.9)
    ax_e.set_xticks([1e-6, 1e-4, 1e-2, 1e0, 1e2, 1e4])
    ax_e.set_yticks([-10.0, -7.5, -5.0, -2.5, 0.0])
    ax_e.set_xlabel("$z = \\frac{\\eta / \\bar{\\eta} + 2^{-2\\mathcal{I}_{\\max}}}{1 - 2^{-2\\mathcal{I}_{\\max}}}$",
                    fontsize=10.6, labelpad=3.2)
    ax_e.set_ylabel("$\\mathcal{I} - \\mathcal{I}_{\\max}$", fontsize=8.8, labelpad=2.5)

    handles_e = [
        Line2D([0], [0], marker="o", linestyle="none", color=metrics[k],
               markersize=4.6, label=lbl)
        for k, lbl, *_ in e_series
    ]
    leg_e = ax_e.legend(
        handles=handles_e, title="指标", loc="center left",
        bbox_to_anchor=(1.028, 0.56), frameon=False,
        fontsize=7.4, title_fontsize=8.2, handletextpad=0.35, labelspacing=0.38,
        borderaxespad=0.0,
    )
    leg_e._legend_box.align = "left"
    # Universal curve equation below legend
    fig.add_artist(Line2D([0.836, 0.864], [0.440, 0.440],
                          color=ann["diag"], linestyle="--", linewidth=1.45,
                          transform=fig.transFigure))
    fig.text(0.869, 0.440, "$y = -\\frac{1}{2}\\log[1 + z^{-1}]$",
             fontsize=8.6, color="#1A1A1A", ha="left", va="center")

    # =========================================================================
    # SECTION 4: 噪声标度律评估模型的灵敏度与容量
    # =========================================================================
    _draw_section_header(fig, 0.363, "噪声标度律评估模型的灵敏度与容量", gap_half=0.145)
    fig.text(0.012, 0.346, "f", fontsize=12.5, fontweight="bold", ha="left", va="top")

    cats = ["簇群", "属性", "空间", "时序"]
    x_cat = np.arange(4)
    offsets = [-0.26, -0.13, 0.0, 0.13, 0.26]

    # Left: Sensitivity (log scale)
    sens_data = {
        "RP":    ([1850, 4800, 320, 1280], [450, 950, 80, 310]),
        "PCA":   ([2450, 4500, 3250, 680], [820, 1900, 2100, 210]),
        "LVM":   ([650, 4450, 650, 330], [160, 1100, 210, 80]),
        "Seq":   ([620, 920, 420, 290], [210, 280, 130, 70]),
        "State": ([3900, 2500, 1150, 920], [2600, 950, 880, 340]),
    }
    ax_f1 = fig.add_axes([0.088, 0.256, 0.332, 0.075])
    _style_axis(ax_f1, tick_size=7.0, grid=False)
    for xv in [0.5, 1.5, 2.5]:
        ax_f1.axvline(xv, color="#D8D8D8", linestyle="--", linewidth=0.55, zorder=0)

    for (m_key, _), dx in zip(model_order_all, offsets):
        vals, errs = sens_data[m_key]
        vals = np.array(vals, dtype=float)
        errs = np.array(errs, dtype=float)
        lo_err = np.minimum(errs, vals * 0.68)
        ax_f1.errorbar(
            x_cat + dx, vals, yerr=[lo_err, errs],
            fmt="o", color=models[m_key], markersize=5.2,
            elinewidth=1.3, capsize=2.2, markeredgecolor="none", zorder=3,
        )
    ax_f1.set_yscale("log")
    ax_f1.set_xlim(-0.5, 3.5)
    ax_f1.set_ylim(160, 1.4e4)
    ax_f1.set_xticks(x_cat)
    ax_f1.set_xticklabels(cats, fontsize=7.8)
    ax_f1.set_yticks([1e3, 1e4])
    ax_f1.set_xlabel("辅助互信息指标", fontsize=8.3, labelpad=3.0)
    ax_f1.set_ylabel("灵敏度（$\\bar{\\eta}$）", fontsize=8.2, labelpad=2.5)

    # Right: Capacity (linear scale)
    cap_data = {
        "RP":    ([0.45, 3.20, 0.65, 0.78], [0.12, 0.14, 0.12, 0.12]),
        "PCA":   ([1.95, 4.10, 3.35, 1.25], [0.16, 0.22, 1.15, 0.18]),
        "LVM":   ([1.92, 5.10, 2.65, 2.55], [0.14, 0.18, 0.24, 0.15]),
        "Seq":   ([1.35, 3.78, 1.62, 2.10], [0.15, 0.16, 0.22, 0.14]),
        "State": ([2.05, 3.98, 2.52, 2.38], [0.42, 0.30, 0.85, 0.22]),
    }
    ax_f2 = fig.add_axes([0.506, 0.256, 0.332, 0.075])
    _style_axis(ax_f2, tick_size=7.0, grid=False)
    for xv in [0.5, 1.5, 2.5]:
        ax_f2.axvline(xv, color="#D8D8D8", linestyle="--", linewidth=0.55, zorder=0)

    for (m_key, _), dx in zip(model_order_all, offsets):
        vals, errs = cap_data[m_key]
        ax_f2.errorbar(
            x_cat + dx, vals, yerr=errs,
            fmt="o", color=models[m_key], markersize=5.2,
            elinewidth=1.3, capsize=2.2, markeredgecolor="none", zorder=3,
        )
    ax_f2.set_xlim(-0.5, 3.5)
    ax_f2.set_ylim(0.0, 5.65)
    ax_f2.set_xticks(x_cat)
    ax_f2.set_xticklabels(cats, fontsize=7.8)
    ax_f2.set_yticks([2, 4])
    ax_f2.set_xlabel("辅助互信息指标", fontsize=8.3, labelpad=3.0)
    ax_f2.set_ylabel("容量上限，$\\mathcal{I}_{\\max}$", fontsize=8.2, labelpad=2.5)

    handles_f = [
        Line2D([0], [0], marker="o", linestyle="none", color=models[k],
               markersize=5.0, label=lbl)
        for k, lbl in model_order_all
    ]
    leg_f = fig.legend(
        handles=handles_f, title="模型", loc="center left",
        bbox_to_anchor=(0.855, 0.293), frameon=False,
        fontsize=7.6, title_fontsize=8.1, handletextpad=0.35, labelspacing=0.35,
    )
    leg_f._legend_box.align = "left"

    # =========================================================================
    # SECTION 5: 序列与图像数据中的噪声标度律
    # =========================================================================
    _draw_section_header(fig, 0.197, "序列与图像数据中的噪声标度律", gap_half=0.128)
    fig.text(0.012, 0.180, "g", fontsize=12.5, fontweight="bold", ha="left", va="top")
    fig.text(0.266, 0.180, "h", fontsize=12.5, fontweight="bold", ha="left", va="top")
    fig.text(0.730, 0.180, "i", fontsize=12.5, fontweight="bold", ha="left", va="top")

    cluster_labels = [
        "子簇 1", "子簇 2", "子簇 3", "子簇 4",
        "子簇 5", "子簇 6", "子簇 7", "子簇 8", "八分类互信息",
    ]
    gh_params_g = [
        (0.67, 4.5e-4), (0.69, 6.2e-4), (0.66, 5.1e-4), (0.71, 5.5e-4),
        (0.68, 4.8e-4), (0.73, 5.8e-4), (0.53, 8.2e-4), (0.64, 4.2e-4),
        (1.42, 3.6e-4),
    ]
    gh_params_h = [
        (0.62, 0.28), (0.68, 0.35), (0.65, 0.30), (0.69, 0.32),
        (0.71, 0.25), (0.72, 0.29), (0.54, 0.42), (0.66, 0.26),
        (1.48, 0.22),
    ]

    def _logistic_log(x, ymax, x0, steep=0.85):
        u = np.log10(np.maximum(x, 1e-12) / x0)
        return ymax / (1.0 + np.exp(-steep * 2.302585 * u))

    # --- Panel g ---
    ax_g = fig.add_axes([0.059, 0.051, 0.194, 0.112])
    _style_axis(ax_g, tick_size=7.0)
    xg = np.logspace(-5.0, 0.0, 140)
    xpg = np.array([1.8e-5, 6e-5, 1.8e-4, 4.5e-4, 1.3e-3, 3.8e-3, 1.1e-2, 3.0e-2, 9e-2, 2.5e-1])
    for i, ((ym, x0), col) in enumerate(zip(gh_params_g, clusters)):
        yg = _logistic_log(xg, ym, x0, steep=0.72)
        band = 0.055 if i < 8 else 0.075
        ax_g.fill_between(xg, np.maximum(yg - band, 0), yg + band, color=col, alpha=0.16, linewidth=0, zorder=1)
        ax_g.plot(xg, yg, color=col, linestyle="--", linewidth=1.05, zorder=2)
        yp = _logistic_log(xpg, ym, x0, steep=0.72) + rng.normal(0, 0.025, len(xpg))
        ax_g.scatter(xpg * (1 + rng.normal(0, 0.07, len(xpg))), np.clip(yp, 0.0, 1.55),
                     s=14, color=col, edgecolors="none", alpha=0.92, zorder=3)
    ax_g.set_xscale("log")
    ax_g.set_xlim(5e-6, 1.6)
    ax_g.set_ylim(-0.04, 1.56)
    ax_g.set_xticks([1e-4, 1e-2, 1e0])
    ax_g.set_yticks([0.0, 0.5, 1.0, 1.5])
    ax_g.set_xlabel("(下采样因子)$^{-1}$", fontsize=8.0, labelpad=3.0)
    ax_g.set_ylabel("互信息（bits）", fontsize=8.2, labelpad=2.5)

    # --- Panel h ---
    ax_h = fig.add_axes([0.312, 0.051, 0.194, 0.112])
    _style_axis(ax_h, tick_size=7.0)
    xh = np.logspace(-2.7, 2.5, 140)
    xph = np.logspace(-2.2, 2.1, 10)
    for i, ((ym, x0), col) in enumerate(zip(gh_params_h, clusters)):
        yh = _logistic_log(xh, ym, x0, steep=0.70)
        band = 0.055 if i < 8 else 0.075
        ax_h.fill_between(xh, np.maximum(yh - band, 0), yh + band, color=col, alpha=0.16, linewidth=0, zorder=1)
        ax_h.plot(xh, yh, color=col, linestyle="--", linewidth=1.05, zorder=2)
        yp = _logistic_log(xph, ym, x0, steep=0.70) + rng.normal(0, 0.025, len(xph))
        ax_h.scatter(xph * (1 + rng.normal(0, 0.08, len(xph))), np.clip(yp, 0.0, 1.56),
                     s=14, color=col, edgecolors="none", alpha=0.92, zorder=3)
    ax_h.set_xscale("log")
    ax_h.set_xlim(1.2e-3, 5e2)
    ax_h.set_ylim(-0.04, 1.56)
    ax_h.set_xticks([1e-2, 1e0, 1e2])
    ax_h.set_yticks([0.0, 0.5, 1.0, 1.5])
    ax_h.set_xlabel("(噪声方差)$^{-1}$", fontsize=8.0, labelpad=3.0)
    ax_h.set_ylabel("互信息（bits）", fontsize=8.2, labelpad=2.5)

    # Shared legend between h and i
    handles_gh = [
        Line2D([0], [0], marker="o", linestyle="none", color=col,
               markersize=4.8, label=lbl)
        for col, lbl in zip(clusters, cluster_labels)
    ]
    fig.legend(
        handles=handles_gh, loc="center left", bbox_to_anchor=(0.525, 0.105),
        frameon=False, fontsize=7.5, handletextpad=0.38, labelspacing=0.40,
    )

    # --- Panel i ---
    ax_i = fig.add_axes([0.793, 0.051, 0.194, 0.112])
    _style_axis(ax_i, tick_size=7.0)
    xi = np.logspace(-3.2, 6.8, 160)
    xpi = np.logspace(-3.0, 6.4, 9)
    size_specs = [
        ("基座模型-150M", 2.86, 1.0, 0.16),
        ("基座模型-35M",  3.02, 0.92, 0.14),
        ("基座模型-8M",   3.06, 0.85, 0.14),
    ]
    for (lbl, ym, x0, band), col in zip(size_specs, sizes):
        yi = _logistic_log(xi, ym, x0, steep=0.68)
        ax_i.fill_between(xi, np.maximum(yi - band, 0), yi + band, color=col, alpha=0.22, linewidth=0, zorder=1)
        ax_i.plot(xi, yi, color=col, linestyle="--", linewidth=1.2, zorder=2)
        yp = _logistic_log(xpi, ym, x0, steep=0.68) + rng.normal(0, 0.04, len(xpi))
        ax_i.scatter(xpi, np.clip(yp, 0.0, 3.2), s=18, color=col,
                     edgecolors="none", label=lbl, zorder=3)

    ax_i.set_xscale("log")
    ax_i.set_xlim(1e-4, 1.2e7)
    ax_i.set_ylim(-0.08, 3.35)
    ax_i.set_xticks([1e-3, 1e0, 1e3, 1e6])
    ax_i.set_yticks([0, 1, 2, 3])
    ax_i.set_ylabel("$I(L; z)$", fontsize=8.4, labelpad=2.5)
    ax_i.legend(
        loc="lower right", bbox_to_anchor=(0.99, 0.02), frameon=False,
        fontsize=7.1, handletextpad=0.32, labelspacing=0.32, borderaxespad=0.1,
    )

    # Stacked Chinese fraction x-label for panel i (avoids CJK inside mathtext)
    ax_i.text(0.5, -0.235, "真实符号数", transform=ax_i.transAxes,
              ha="center", va="center", fontsize=7.6, color="#1A1A1A")
    ax_i.add_artist(Line2D([0.30, 0.70], [-0.305, -0.305],
                           transform=ax_i.transAxes, color="#1A1A1A",
                           linewidth=0.65, clip_on=False))
    ax_i.text(0.5, -0.375, "扰动符号数", transform=ax_i.transAxes,
              ha="center", va="center", fontsize=7.6, color="#1A1A1A")

    # Save figure
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
