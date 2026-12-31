# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.offsetbox import AnnotationBbox, OffsetImage
from matplotlib.patches import Rectangle
from matplotlib.ticker import FixedLocator, LogLocator, NullFormatter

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


def _resolve_colors():
    default = {
        "main": "#E53F38",
        "main_line": "#EB4D46",
        "l1": "#3B79BD",
        "c1": "#19AEA9",
        "c2": "#8CA8A8",
        "f1": "#CC676C",
        "m1": "#8B59B0",
        "m2": "#ED8A27",
        "s1": "#174C9C",
        "s2": "#4A7EB5",
        "n1": "#A49482",
        "comp1": "#5B9190",
        "r1": "#B86008",
        "hex_a": "#9B449B",
        "hex_b": "#C4970C",
        "hex_b_edge": "#A88000",
    }
    has_discrete = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_discrete:
        pal = list(get_palette("auto"))
        if not pal:
            return default
        def pick(i):
            return pal[i % len(pal)]
        return {
            "main": pick(0),
            "main_line": pick(0),
            "l1": pick(1),
            "c1": pick(2),
            "c2": pick(3),
            "f1": pick(4),
            "m1": pick(5),
            "m2": pick(6),
            "s1": pick(7),
            "s2": pick(1),
            "n1": pick(3),
            "comp1": pick(2),
            "r1": pick(6),
            "hex_a": pick(5),
            "hex_b": pick(4),
            "hex_b_edge": pick(4),
        }
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        vals = np.linspace(0.12, 0.88, 8)
        pal = [mcolors.to_hex(cmap(v)) for v in vals]
        return {
            "main": pal[6],
            "main_line": pal[6],
            "l1": pal[1],
            "c1": pal[2],
            "c2": pal[3],
            "f1": pal[5],
            "m1": pal[4],
            "m2": pal[7],
            "s1": pal[0],
            "s2": pal[1],
            "n1": pal[3],
            "comp1": pal[2],
            "r1": pal[7],
            "hex_a": pal[4],
            "hex_b": pal[5],
            "hex_b_edge": pal[4],
        }
    return default


def _make_sphere_rgba(hex_color, size=96):
    """生成带有左上高光的 3D 球体 RGBA 纹理。"""
    base = np.array(mcolors.to_rgb(hex_color), dtype=float)
    light = base * 0.15 + np.array([1.0, 1.0, 1.0]) * 0.85
    mid = base * 0.92 + np.array([1.0, 1.0, 1.0]) * 0.08
    dark = base * 0.72 + np.array([0.08, 0.02, 0.02]) * 0.28

    yy, xx = np.mgrid[-1:1:complex(0, size), -1:1:complex(0, size)]
    r = np.sqrt(xx**2 + yy**2)
    mask = r <= 0.96

    # 高光中心偏左上 (-0.28, -0.32)
    hd = np.sqrt((xx + 0.28) ** 2 + (yy + 0.32) ** 2)
    spec = np.exp(-(hd**2) / 0.13)
    rim = np.clip((r - 0.15) / 0.82, 0.0, 1.0) ** 1.65

    rgb = mid[None, None, :] * (1.0 - 0.42 * rim[:, :, None]) + dark[None, None, :] * (0.42 * rim[:, :, None])
    rgb = rgb * (1.0 - 0.72 * spec[:, :, None]) + light[None, None, :] * (0.72 * spec[:, :, None])
    rgb = np.clip(rgb, 0.0, 1.0)

    # 抗锯齿边缘
    alpha = np.clip((0.98 - r) / 0.05, 0.0, 1.0) * mask.astype(float)
    rgba = np.zeros((size, size, 4), dtype=float)
    rgba[:, :, :3] = rgb
    rgba[:, :, 3] = alpha
    return rgba


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c = _resolve_colors()

    # 目标原图尺寸 765x662 (AR=1.156)
    fig = plt.figure(figsize=(7.65, 6.62), facecolor="#FFFFFF")
    # 隐形极细外框锁定画布长宽比，避免 bbox_inches="tight" 裁切导致长宽比偏移
    fig.add_artist(Rectangle((0.0, 0.0), 1.0, 1.0, transform=fig.transFigure,
                             fill=False, edgecolor="#FEFEFE", linewidth=0.25, zorder=0))

    ax = fig.add_axes([0.195, 0.175, 0.745, 0.735])
    ax.set_facecolor("#FFFFFF")

    # 数据序列（依据原图高分辨率 1:1 数字化）
    x_main = np.array([60, 80, 100, 120, 140, 160, 180, 200, 220, 240, 260, 280, 300], dtype=float)
    y_main = np.array([0.70, 1.32, 2.15, 3.20, 4.30, 5.75, 7.15, 10.1, 9.75, 10.7, 11.4, 11.4, 11.4], dtype=float)

    x_l1 = np.array([5, 11, 16, 22, 30, 44, 60, 77, 94, 112, 128, 146, 163, 179, 199, 214, 231, 247, 263, 280, 299], dtype=float)
    y_l1 = np.array([0.028, 0.145, 0.27, 0.36, 0.44, 0.45, 0.46, 0.48, 0.52, 0.60, 0.64, 0.72, 0.80, 0.91, 1.00, 1.08, 1.18, 1.24, 1.32, 1.40, 1.48], dtype=float)

    x_f1 = np.array([100, 122, 145, 168, 193, 218, 240, 260, 281, 300, 320, 336, 353, 371, 389], dtype=float)
    y_f1 = np.array([0.25, 0.255, 0.265, 0.275, 0.29, 0.305, 0.32, 0.335, 0.355, 0.37, 0.385, 0.40, 0.415, 0.43, 0.445], dtype=float)

    x_c2 = np.array([18, 21, 24, 28, 34, 42, 52, 61, 75, 92, 108, 124, 141, 157, 173, 191, 208, 226, 243, 260, 277, 294, 311, 328, 346, 363, 380, 389], dtype=float)
    y_c2 = np.array([0.00055, 0.0010, 0.0018, 0.0030, 0.0052, 0.0085, 0.014, 0.020, 0.028, 0.041, 0.056, 0.074, 0.098, 0.125, 0.155, 0.19, 0.225, 0.265, 0.31, 0.36, 0.41, 0.46, 0.50, 0.55, 0.59, 0.63, 0.66, 0.68], dtype=float)

    x_c1 = np.array([10, 11, 12, 13, 14.5, 16.5, 20, 24, 30, 37, 44, 53, 62, 72, 84, 96, 105, 112, 116, 121], dtype=float)
    y_c1 = np.array([0.00055, 0.0010, 0.0018, 0.0030, 0.0050, 0.0078, 0.0115, 0.0165, 0.023, 0.031, 0.041, 0.053, 0.064, 0.074, 0.080, 0.073, 0.061, 0.050, 0.042, 0.036], dtype=float)

    x_m1 = np.array([19, 23, 28, 33, 39, 47, 55, 64, 73, 82, 93, 105, 120, 135, 150, 163, 175, 187, 199, 212, 223], dtype=float)
    y_m1 = np.array([0.0018, 0.0028, 0.0040, 0.0054, 0.0070, 0.0090, 0.0108, 0.0124, 0.0138, 0.0148, 0.0153, 0.0156, 0.0154, 0.0150, 0.0145, 0.0138, 0.0130, 0.0120, 0.0110, 0.0098, 0.0085], dtype=float)

    x_m2 = np.array([67, 74, 82, 90, 99, 108, 118, 129, 141, 154, 167, 178, 190, 203, 216, 229, 242, 255, 268, 281, 291, 299], dtype=float)
    y_m2 = np.array([0.00068, 0.00084, 0.00105, 0.00130, 0.00158, 0.00190, 0.00222, 0.00255, 0.00288, 0.00315, 0.00338, 0.00350, 0.00348, 0.00340, 0.00325, 0.00305, 0.00278, 0.00250, 0.00218, 0.00188, 0.00162, 0.00135], dtype=float)

    # 水平参考虚线 (y = 10)
    ax.axhline(10.0, color="#000000", linestyle=(0, (4.2, 2.8)), linewidth=1.25, zorder=1)

    # 次要参考曲线（先画低层，保证层次清晰）
    ax.plot(x_m2, y_m2, color=c["m2"], linewidth=1.6, marker="v", markersize=7.2,
            markerfacecolor="#FFFFFF", markeredgecolor=c["m2"], markeredgewidth=1.35, zorder=3)
    ax.plot(x_m1, y_m1, color=c["m1"], linewidth=1.6, marker="D", markersize=6.6,
            markerfacecolor="#FFFFFF", markeredgecolor=c["m1"], markeredgewidth=1.35, zorder=4)
    ax.plot(x_c2, y_c2, color=c["c2"], linewidth=1.6, marker="<", markersize=7.2,
            markerfacecolor="#FFFFFF", markeredgecolor=c["c2"], markeredgewidth=1.35, zorder=5)
    ax.plot(x_c1, y_c1, color=c["c1"], linewidth=1.6, marker=">", markersize=7.2,
            markerfacecolor="#FFFFFF", markeredgecolor=c["c1"], markeredgewidth=1.35, zorder=6)
    ax.plot(x_l1, y_l1, color=c["l1"], linewidth=1.7, marker="o", markersize=6.8,
            markerfacecolor="#FFFFFF", markeredgecolor=c["l1"], markeredgewidth=1.45, zorder=7)

    # 单点基准数据（基准-S1 置于 F1 下方轻微遮挡，与原图层次一致）
    ax.plot([300], [0.43], linestyle="none", marker="s", markersize=8.5,
            markerfacecolor="#FFFFFF", markeredgecolor=c["s1"], markeredgewidth=1.6, zorder=7.5)
    ax.plot(x_f1, y_f1, color=c["f1"], linewidth=1.7, marker="h", markersize=7.6,
            markerfacecolor="#FFFFFF", markeredgecolor=c["f1"], markeredgewidth=1.45, zorder=8)

    ax.plot([300], [0.034], linestyle="none", marker="^", markersize=8.0,
            markerfacecolor="#FFFFFF", markeredgecolor=c["s2"], markeredgewidth=1.55, zorder=8)
    ax.plot([300], [0.017], linestyle="none", marker="*", markersize=9.2,
            markerfacecolor="#FFFFFF", markeredgecolor=c["n1"], markeredgewidth=1.25, zorder=8)
    ax.plot([300], [100.0], linestyle="none", marker="h", markersize=8.4,
            markerfacecolor="#FFFFFF", markeredgecolor=c["comp1"], markeredgewidth=1.55, zorder=8)
    ax.plot([420], [100.0], linestyle="none", marker="o", markersize=7.4,
            markerfacecolor="#FFFFFF", markeredgecolor=c["r1"], markeredgewidth=1.55, zorder=8)

    # 复合标定点（金六边形 + 紫五角星）
    ax.plot([300], [1.80], linestyle="none", marker="h", markersize=14.2,
            markerfacecolor=c["hex_b"], markeredgecolor=c["hex_b_edge"], markeredgewidth=0.9, zorder=9)
    ax.plot([300], [1.80], linestyle="none", marker="*", markersize=9.5,
            markerfacecolor=c["hex_a"], markeredgecolor=c["hex_a"], markeredgewidth=0.4, zorder=10)

    # 主曲线（红色连接线 + 3D 球形标记）
    ax.plot(x_main, y_main, color=c["main_line"], linewidth=2.0, zorder=9)
    sphere_rgba = _make_sphere_rgba(c["main"], size=96)
    for xv, yv in zip(x_main, y_main):
        oi = OffsetImage(sphere_rgba, zoom=0.155)
        ab = AnnotationBbox(oi, (xv, yv), frameon=False, pad=0.0, zorder=11)
        ax.add_artist(ab)

    # 左上角图例（线条 + 3D 球形图标 + 中文标签）
    leg_x0, leg_x1, leg_y = 0.025, 0.115, 0.910
    ax.plot([leg_x0, leg_x1], [leg_y, leg_y], color=c["main_line"], linewidth=2.0,
            transform=ax.transAxes, zorder=12, clip_on=False)
    oi_leg = OffsetImage(sphere_rgba, zoom=0.160)
    ab_leg = AnnotationBbox(oi_leg, (0.5 * (leg_x0 + leg_x1), leg_y),
                            xycoords="axes fraction", frameon=False, pad=0.0, zorder=13)
    ax.add_artist(ab_leg)
    ax.text(0.132, leg_y, "本工作", transform=ax.transAxes,
            fontsize=13.5, va="center", ha="left", color="#000000", zorder=12)
    ax.text(0.025, 0.832, "目标层状体系", transform=ax.transAxes,
            fontsize=13.0, va="center", ha="left", color="#000000", zorder=12)

    # 坐标轴范围、对数刻度与外观
    ax.set_xlim(0, 432)
    ax.set_ylim(1e-4, 3.2e2)
    ax.set_yscale("log")

    ax.set_xticks([0, 100, 200, 300, 400])
    ax.set_xticklabels(["0", "100", "200", "300", "400"], fontsize=13.5)

    major_y = [1e-4, 1e-3, 1e-2, 1e-1, 1e0, 1e1, 1e2]
    ax.yaxis.set_major_locator(FixedLocator(major_y))
    ax.set_yticklabels([r"$10^{-4}$", "", r"$10^{-2}$", "", r"$10^{0}$", "", r"$10^{2}$"], fontsize=13.5)
    ax.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10), numticks=100))
    ax.yaxis.set_minor_formatter(NullFormatter())

    ax.tick_params(axis="x", which="major", direction="out", length=5.5, width=1.0, top=False, pad=6)
    ax.tick_params(axis="y", which="major", direction="out", length=5.5, width=1.0, right=False, pad=5)
    ax.tick_params(axis="y", which="minor", direction="out", length=2.8, width=0.8, right=False)

    for spine in ("top", "right", "bottom", "left"):
        ax.spines[spine].set_linewidth(1.0)
        ax.spines[spine].set_color("#000000")

    ax.set_xlabel(r"温度 $T$ (K)", fontsize=15.5, labelpad=8, color="#000000")
    ax.set_ylabel(r"横向指标 $z_{xz}T$ ($10^{-3}$)", fontsize=15.5, labelpad=8, color="#000000")

    # 曲线与单点标注（全部中文化且零重叠）
    ax.text(276, 44.0, "复合体系-1", fontsize=12.5, color=c["comp1"], ha="center", va="center")
    ax.text(422, 44.0, "参比-R1", fontsize=12.5, color=c["r1"], ha="right", va="center")

    # 复合标定点双色标签与箭头
    ax.text(342, 5.2, "体系-A", fontsize=12.6, color=c["hex_a"], ha="right", va="center")
    ax.text(346, 5.2, "/", fontsize=12.6, color="#000000", ha="center", va="center")
    ax.text(350, 5.2, "体系-B", fontsize=12.6, color=c["hex_b"], ha="left", va="center")
    ax.text(375, 2.25, "(本工作)", fontsize=12.6, color="#000000", ha="center", va="center")
    ax.annotate("", xy=(312, 1.98), xytext=(339, 3.65),
                arrowprops=dict(arrowstyle="-|>", color="#000000", lw=1.25, mutation_scale=11, shrinkA=0, shrinkB=0),
                zorder=12)

    ax.text(192, 2.15, "体系-L1", fontsize=12.8, color=c["l1"], ha="center", va="center")
    ax.text(68, 0.165, "体系-C1", fontsize=12.8, color=c["c1"], ha="center", va="center")
    ax.text(198, 0.055, "体系-C2", fontsize=12.8, color=c["c2"], ha="center", va="center")
    ax.text(388, 0.195, "体系-F1", fontsize=12.8, color=c["f1"], ha="center", va="center")

    # 基准-S1 箭头与标签
    ax.text(300, 0.11, "基准-S1", fontsize=12.8, color=c["s1"], ha="center", va="center")
    ax.annotate("", xy=(300, 0.34), xytext=(300, 0.155),
                arrowprops=dict(arrowstyle="-|>", color="#000000", lw=1.25, mutation_scale=10, shrinkA=0, shrinkB=0),
                zorder=12)

    ax.text(286, 0.036, "基准-S2", fontsize=12.8, color=c["s2"], ha="right", va="center")
    ax.text(312, 0.012, "基准-N1", fontsize=12.8, color=c["n1"], ha="left", va="center")
    ax.text(98, 0.0052, "体系-M1", fontsize=12.8, color=c["m1"], ha="center", va="center")
    ax.text(172, 0.0012, "体系-M2", fontsize=12.8, color=c["m2"], ha="center", va="center")

    # 右下角工况标识
    ax.text(0.955, 0.068, r"外场 $B = 0\ \mathrm{T}$", transform=ax.transAxes,
            fontsize=13.0, ha="right", va="center", color="#000000")

    # 左上角面板标签
    fig.text(0.052, 0.920, "f", fontsize=22.5, fontweight="bold", ha="left", va="center", color="#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
