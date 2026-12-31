# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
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


def _build_colormaps():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    default_dot_colors = ["#6D3285", "#F16D85", "#0EA94E", "#00582E", "#EE3D96"]
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        dot_colors = [cmap(t) for t in np.linspace(0.08, 0.92, 5)]
        return cmap, dot_colors

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) < 2:
            pal = ["#2C6E91", "#D95F02", "#1B9E77", "#7570B3", "#E7298A"]
        c_low = pal[0]
        c_high = pal[1]
        c_mid = "#EFEFEF"
        cmap = LinearSegmentedColormap.from_list(
            "theme_div",
            [c_low, c_mid, c_high],
            N=256,
        )
        dot_colors = [pal[i % len(pal)] for i in range(5)]
        return cmap, dot_colors

    # Exact muted scientific diverging blue-slate-mauve-terracotta palette sampled from reference
    stops = [
        (0.00, "#1E4E77"),
        (0.16, "#2B6087"),
        (0.30, "#46809C"),
        (0.42, "#6596AA"),
        (0.52, "#859CAF"),
        (0.60, "#978D9D"),
        (0.70, "#AF8487"),
        (0.80, "#C0887C"),
        (0.90, "#C05F51"),
        (1.00, "#AE2A25"),
    ]
    cmap = LinearSegmentedColormap.from_list("ref_div", stops, N=256)
    return cmap, default_dot_colors


def _build_matrices():
    rng = np.random.default_rng(897)

    # Panel e: 17 rows x 61 columns, range ~[17.2, 25.4] (colorbar ticks 18, 20, 22, 24)
    mat_e = np.full((17, 61), 19.6, dtype=float)
    # Subtle structured baseline noise matching Nature heatmap granularity
    mat_e += rng.normal(0.0, 0.55, size=mat_e.shape)

    # Row-wise global modulation (rows 0-1, 4-5, 9-11 generally cooler; rows 2-3, 6-8, 12-14 warmer)
    row_bias_e = np.array([
        -1.05, -0.55,  0.85,  0.75, -0.40, -0.30,
         0.75,  0.55,  0.15, -0.60, -0.95, -0.25,
         0.90,  0.80,  0.25, -0.35, -0.10,
    ])
    mat_e += row_bias_e[:, None]

    # Block 1: Cols 0..10 (deep cool block on left with bottom warm spikes)
    mat_e[:, 0:11] -= 1.35
    mat_e[12:14, 0:11] += 1.45
    mat_e[15:17, 0:11] += 0.90
    mat_e[15, [3, 5, 6]] = [23.8, 23.6, 23.9]
    mat_e[16, [0, 1, 2, 3, 5, 6, 7]] = [22.6, 22.9, 22.4, 24.4, 24.2, 23.4, 22.8]
    mat_e[1, 0:11] -= 0.4
    mat_e[9:12, 0:11] -= 0.5
    mat_e[6, [3, 4, 7]] += 2.0
    mat_e[4, [1, 2, 7]] += 1.5
    mat_e[2:4, [0, 5, 8]] += 1.0
    mat_e[12, 0:8] += 0.5
    mat_e[14, [1, 4, 5]] += 1.3

    # Block 2: Cols 11..14 (prominent warm vertical strip)
    mat_e[1:17, 11:15] += 2.55
    mat_e[0, 11:15] = [19.4, 20.1, 21.8, 21.2]
    mat_e[2:5, 11:15] = np.array([
        [22.4, 22.6, 22.8, 22.5],
        [22.1, 22.5, 22.9, 22.6],
        [21.9, 22.4, 22.7, 22.4],
    ])
    mat_e[6:10, 11:15] = np.array([
        [24.9, 22.8, 24.8, 22.6],
        [24.5, 23.0, 23.9, 22.7],
        [23.3, 22.9, 23.4, 22.2],
        [23.4, 22.1, 22.8, 22.6],
    ])
    mat_e[10:12, 11:15] = np.array([
        [22.4, 25.1, 22.7, 22.6],
        [21.8, 23.4, 22.7, 22.9],
    ])
    mat_e[12:17, 11:15] = np.array([
        [23.1, 22.8, 23.8, 22.6],
        [23.9, 23.5, 24.7, 24.6],
        [22.5, 22.3, 24.5, 24.2],
        [22.2, 21.4, 21.8, 23.9],
        [21.9, 20.9, 23.4, 23.8],
    ])

    # Block 3: Cols 15..20 (vivid crimson upper cluster)
    mat_e[0:4, 15:21] = np.array([
        [20.2, 21.0, 20.4, 19.6, 19.5, 19.8],
        [24.8, 22.6, 22.4, 22.0, 21.9, 22.1],
        [23.1, 23.4, 24.5, 24.9, 24.7, 24.3],
        [21.8, 23.8, 24.3, 24.7, 24.5, 24.6],
    ])
    mat_e[4:12, 15:21] -= 0.45
    mat_e[6:8, 15:21] += 0.9
    mat_e[12:15, 15:21] += 0.6
    mat_e[15:17, 15:21] -= 0.7

    # Block 4: Cols 21..28 (mixed warm horizontal bands)
    mat_e[2, 21:29] = [23.3, 22.4, 23.1, 24.6, 24.1, 22.4, 22.2, 23.0]
    mat_e[3, 21:29] = [21.9, 22.5, 22.2, 22.9, 22.4, 22.1, 21.8, 22.5]
    mat_e[6, 21:29] = [21.9, 22.5, 23.3, 23.5, 23.1, 22.6, 22.1, 22.7]
    mat_e[7, 21:29] = [22.9, 22.7, 24.0, 24.1, 23.4, 22.8, 22.4, 22.9]
    mat_e[12, 21:29] = [22.6, 22.2, 22.4, 23.2, 23.3, 22.8, 22.2, 22.6]
    mat_e[13, 21:29] = [23.0, 22.8, 22.6, 23.1, 22.9, 22.5, 22.1, 22.4]
    mat_e[9:11, 21:29] -= 0.6
    mat_e[15:17, 21:29] -= 0.6

    # Block 5: Cols 29..36 (mostly cool slate/blue with subtle warm spots)
    mat_e[:, 29:37] -= 0.55
    mat_e[6, 32:35] = [22.8, 23.1, 22.5]
    mat_e[7, 32:35] = [21.9, 22.4, 21.8]
    mat_e[12:14, 32:35] += 1.2
    mat_e[15:17, 32:34] += 1.1
    mat_e[9:12, 29:37] -= 0.5

    # Block 6: Cols 37..41 (warm bands at rows 2-3, 6-8, 12-14)
    mat_e[2:4, 37:41] += 1.8
    mat_e[6, 37:42] = [22.2, 22.5, 23.4, 23.9, 23.2]
    mat_e[7, 37:42] = [22.0, 22.7, 23.1, 23.4, 22.8]
    mat_e[8, 37:42] += 1.2
    mat_e[12:14, 37:42] += 1.15
    mat_e[9:11, 37:42] -= 0.5

    # Block 7: Cols 42..44 (sharp warm feeding/taste hotspot)
    mat_e[0:2, 42:45] -= 1.0
    mat_e[6, 42:45] = [23.3, 24.8, 22.1]
    mat_e[7, 42:45] = [24.0, 22.6, 22.9]
    mat_e[13:15, 42:45] += 1.3
    mat_e[15:17, 42:45] -= 0.5

    # Block 8: Cols 45..50 (cool top, warm lower-middle cluster)
    mat_e[0:5, 45:51] -= 0.35
    mat_e[2, [46, 48]] += 1.7
    mat_e[3, [46, 47, 48]] += 1.4
    mat_e[11:15, 45:51] += 1.25
    mat_e[13, 47:51] = [22.8, 23.3, 23.4, 22.9]
    mat_e[14, 47:51] = [22.6, 22.9, 23.1, 22.8]
    mat_e[8:11, 45:51] -= 0.65

    # Block 9: Cols 51..53 (deep blue mid valley)
    mat_e[3:12, 51:54] -= 1.15
    mat_e[2, 51:54] += 1.1
    mat_e[12:14, 51:54] += 0.7
    mat_e[15:17, 51:54] -= 0.6

    # Block 10: Cols 54..60 (alternating slate-blue & warm dusty-rose bands)
    mat_e[2:4, 54:61] += 1.4
    mat_e[2, 54:60] = [22.6, 22.3, 22.9, 22.1, 21.8, 22.4]
    mat_e[4:12, 54:61] -= 0.65
    mat_e[12:14, 54:61] += 0.9
    mat_e[16, 58:61] = [22.2, 22.7, 23.1]

    # Extra crisp cell variations for authentic empirical texture
    mat_e += rng.normal(0.0, 0.25, size=mat_e.shape)
    mat_e = np.clip(mat_e, 17.3, 25.3)

    # Panel f: 17 rows x 15 columns, range ~[19.2, 26.8] (colorbar ticks 20, 22, 24, 26)
    mat_f = np.full((17, 15), 21.8, dtype=float)
    mat_f += rng.normal(0.0, 0.45, size=mat_f.shape)

    row_bias_f = np.array([
        -1.15, -0.75,  0.90,  0.70, -0.50, -0.25,
         0.55,  0.35, -0.05, -0.75, -1.05, -0.35,
         0.85,  0.95,  0.35, -0.20,  0.30,
    ])
    mat_f += row_bias_f[:, None]

    # Left block cols 0..5: cool blue upper/mid, vivid crimson bottom rows 15-16
    mat_f[0:14, 0:6] -= 1.05
    mat_f[12:14, 0:6] += 1.1
    mat_f[15, 0:6] = [23.6, 24.4, 25.3, 24.9, 24.2, 23.8]
    mat_f[16, 0:6] = [24.2, 26.2, 26.5, 26.6, 25.9, 25.0]
    mat_f[0:2, 0:6] -= 0.45
    mat_f[4:6, 0:6] -= 0.3
    mat_f[9:11, 0:6] -= 0.35

    # Middle block cols 6..9: warm bands at rows 2-3 & 12-14
    mat_f[2:4, 6:10] += 1.55
    mat_f[2, 6:8] = [25.1, 24.2]
    mat_f[3, 6:8] = [24.9, 24.4]
    mat_f[6:8, 6:10] += 0.9
    mat_f[12:15, 6:10] += 1.4
    mat_f[13, 6:10] = [24.3, 24.9, 24.6, 24.2]
    mat_f[14, 7:10] = [24.6, 24.2, 23.8]
    mat_f[0:2, 6:10] -= 0.7
    mat_f[9:11, 6:10] -= 0.7
    mat_f[15:17, 6:10] -= 0.8

    # Right block cols 10..14: warm crimson clusters at rows 2-3, 6-7, 12-14
    mat_f[2:4, 10:15] += 1.65
    mat_f[2, 10:14] = [25.2, 25.8, 25.3, 24.4]
    mat_f[3, 10:13] = [24.7, 24.9, 24.2]
    mat_f[6:8, 10:15] += 1.15
    mat_f[6, 12:15] = [24.6, 24.3, 23.9]
    mat_f[7, 12:15] = [24.8, 24.5, 24.1]
    mat_f[12:15, 10:15] += 1.55
    mat_f[12, 11:15] = [24.9, 24.7, 25.1, 24.8]
    mat_f[13, 11:15] = [25.4, 24.8, 25.2, 24.9]
    mat_f[14, 12:15] = [24.5, 24.7, 24.2]
    mat_f[0:2, 10:15] -= 0.9
    mat_f[4:6, 10:15] -= 0.65
    mat_f[9:11, 10:15] -= 0.75
    mat_f[15:17, 10:15] -= 0.4

    mat_f = np.clip(mat_f, 19.3, 26.7)
    return mat_e, mat_f


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    cmap, dot_colors = _build_colormaps()
    mat_e, mat_f = _build_matrices()

    row_labels = [
        "航向微调 1",
        "航向微调 2",
        "动力输出",
        "首端定向",
        "表面清理",
        "探测搜寻",
        "摄入调控",
        "味触协同",
        "接触感知",
        "异常响应",
        "振动感知",
        "本体感知",
        "姿态维持",
        "行进驱动",
        "行进转向",
        "周期调控",
        "内稳态控制",
    ]

    col_labels_e = [
        "中后段耦合",
        "后段供能通道",
        "主干输运通道",
        "后壁多分支",
        "内腔化敏检测",
        "内腔多分支",
        "周期信标节点",
        "中段多分支",
        "后节谐振单元",
        "枢轴传感单元 D",
        "侧翼孤立节点",
        "支足化敏探针",
        "支足谐振单元",
        "支足接触探针",
        "支足纤敏板",
        "平衡杆应变单元",
        "视窗微探针",
        "前节纤敏板",
        "辅助光强通道",
        "水平广域光流",
        "垂直广域光流",
        "逼近预警通道",
        "小目标追踪",
        "中段接触探针",
        "侧翼应变单元",
        "枢轴传感单元 E",
        "侧翼谐振单元",
        "枢轴传感单元 A",
        "枢轴传感单元 B",
        "前端化敏柱",
        "前腔筛滤通道",
        "循环介质监测",
        "后段压力通道",
        "侧翼多分支",
        "副口化敏节点",
        "内腔周期节点",
        "前探杆触须",
        "枢轴传感单元 F",
        "探杆气敏节点",
        "探杆湿敏节点",
        "探杆温敏节点",
        "中段应变单元",
        "侧翼化敏探针",
        "前端外测化敏",
        "前腔内测节点",
        "支足多分支",
        "后段多分支",
        "末端微探针",
        "支足应变单元",
        "首段接触探针",
        "前端接触探针",
        "基节谐振单元",
        "后支谐振单元",
        "连接节谐振单元",
        "窄竖条光信号",
        "消色差光信号",
        "多光谱光信号",
        "平衡杆谐振单元",
        "侧翼纤敏板",
        "探杆应变单元",
        "枢轴传感单元 C",
    ]

    col_labels_f = [
        "后段定位",
        "摄入–处理",
        "后段–周期",
        "能量稳态",
        "后段–排导",
        "中后段联动",
        "首段–视觉–探杆",
        "前支驱动",
        "中后支驱动",
        "后段驱动 2",
        "推力–供能",
        "航向微调",
        "前口–探杆",
        "后段驱动 1",
        "摄入–内调",
    ]

    # Exact aspect ratio matching reference image 2312 x 949 (AR = 2.4362)
    fig = plt.figure(figsize=(14.45, 5.93), facecolor="#FFFFFF")

    # Invisible full-canvas anchor to lock aspect ratio exactly under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.plot([0.001, 0.999], [0.001, 0.999], color="#FFFFFF", alpha=0.01, linewidth=0.5)

    # Top category legend strip (matching reference dot positions & colors, clean & balanced)
    legend_items = [
        (0.056, "内稳态控制", dot_colors[0]),
        (0.156, "周期调控", dot_colors[1]),
        (0.258, "摄入调控", dot_colors[2]),
        (0.703, "味触协同", dot_colors[3]),
        (0.822, "接触感知", dot_colors[4]),
    ]
    for lx, ltxt, lcol in legend_items:
        ax_anchor.scatter([lx], [0.912], s=42, color=lcol, edgecolors="none", zorder=5, clip_on=False)
        ax_anchor.text(lx + 0.010, 0.912, ltxt, fontsize=8.8, color="#222222",
                       va="center", ha="left")

    # Heatmap axes matching reference relative positions
    ax_e = fig.add_axes([0.037, 0.457, 0.694, 0.377])
    ax_f = fig.add_axes([0.828, 0.457, 0.138, 0.377])

    norm_e = Normalize(vmin=17.4, vmax=25.2)
    norm_f = Normalize(vmin=19.4, vmax=26.6)

    im_e = ax_e.imshow(mat_e, aspect="auto", cmap=cmap, norm=norm_e, interpolation="nearest")
    im_f = ax_f.imshow(mat_f, aspect="auto", cmap=cmap, norm=norm_f, interpolation="nearest")

    # Clean borderless Nature heatmap styling
    for ax in (ax_e, ax_f):
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.tick_params(length=0)

    # X-axis rotated labels for panel e
    ax_e.set_xticks(np.arange(len(col_labels_e)))
    ax_e.set_xticklabels(col_labels_e, rotation=90, ha="center", va="top",
                         fontsize=7.3, color="#1F1F1F")
    ax_e.tick_params(axis="x", pad=4)

    # Shared 17 Y-axis labels placed cleanly between panel e and panel f
    ax_e.set_yticks(np.arange(len(row_labels)))
    ax_e.set_yticklabels(row_labels, fontsize=8.4, color="#1F1F1F", ha="left", va="center")
    ax_e.yaxis.tick_right()
    ax_e.tick_params(axis="y", pad=12)

    # X-axis rotated labels for panel f
    ax_f.set_xticks(np.arange(len(col_labels_f)))
    ax_f.set_xticklabels(col_labels_f, rotation=90, ha="center", va="top",
                         fontsize=7.3, color="#1F1F1F")
    ax_f.tick_params(axis="x", pad=4)
    ax_f.set_yticks([])

    # Panel letters & titles
    ax_anchor.text(0.032, 0.858, "e", fontsize=12.5, fontweight="bold",
                   color="#111111", ha="left", va="center")
    ax_anchor.text(0.384, 0.858, "源端：传感通道子类", fontsize=9.8,
                   color="#1F1F1F", ha="center", va="center")

    ax_anchor.text(0.824, 0.858, "f", fontsize=12.5, fontweight="bold",
                   color="#111111", ha="left", va="center")
    ax_anchor.text(0.897, 0.858, "目标端：执行器分组", fontsize=9.5,
                   color="#1F1F1F", ha="center", va="center")

    # Bottom-right Colorbar for panel e
    cax_e = fig.add_axes([0.687, 0.114, 0.087, 0.015])
    cb_e = fig.colorbar(im_e, cax=cax_e, orientation="horizontal")
    cb_e.set_ticks([18, 20, 22, 24])
    cb_e.ax.set_xticklabels(["18", "20", "22", "24"], fontsize=8.2, color="#222222")
    cb_e.ax.tick_params(axis="x", length=3.2, width=0.7, color="#555555", pad=3)
    cb_e.outline.set_visible(False)
    ax_anchor.text(0.7305, 0.146, "校正影响度", fontsize=8.8, color="#1F1F1F",
                   ha="center", va="center")

    # Bottom-right Colorbar for panel f
    cax_f = fig.add_axes([0.875, 0.115, 0.090, 0.015])
    cb_f = fig.colorbar(im_f, cax=cax_f, orientation="horizontal")
    cb_f.set_ticks([20, 22, 24, 26])
    cb_f.ax.set_xticklabels(["20", "22", "24", "26"], fontsize=8.2, color="#222222")
    cb_f.ax.tick_params(axis="x", length=3.2, width=0.7, color="#555555", pad=3)
    cb_f.outline.set_visible(False)
    ax_anchor.text(0.920, 0.146, "校正影响度", fontsize=8.8, color="#1F1F1F",
                   ha="center", va="center")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
