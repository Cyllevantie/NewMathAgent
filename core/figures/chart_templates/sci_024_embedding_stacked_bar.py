"""高维流形聚类嵌入与多条件占比堆叠柱状复合图 (1:1 复刻自 Nature 复合面板)."""
from __future__ import annotations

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

# 中文学术字体与排版契约
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.linewidth"] = 0.9


def _resolve_colors():
    """默认 100% 忠实原图精确采样色；设置环境变量时切换 NewMathAgent 主题。"""
    use_theme = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_theme:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal.extend(pal)
        return {
            "grp_a": pal[1],
            "grp_b": pal[0],
            "grp_na": "#BDBBBD",
            # C1 (底部) -> C7 (顶部) —— 确保 7 段互不撞色
            "clusters": [
                "#E6C229",
                pal[5],
                pal[2],
                pal[3],
                pal[0],
                pal[1],
                pal[4],
            ],
        }
    return {
        # 原图 UMAP 散点精确色 (翠绿、深紫、浅灰)
        "grp_a": "#62BD3D",
        "grp_b": "#7F228E",
        "grp_na": "#C0C2C5",
        # 原图堆叠柱状图精确采样色 (自下而上 C1 -> C7)
        "clusters": [
            "#F3DA3C",  # C1: 底部明黄细带
            "#D24638",  # C2: 珊瑚砖红细带
            "#E99C1D",  # C3: 暖琥珀橙
            "#5DB3E3",  # C4: 天空湛蓝
            "#8B5BA0",  # C5: 主导丁香紫
            "#119A73",  # C6: 祖母青绿
            "#EA276F",  # C7: 顶部洋红粉
        ],
    }


def _sample_blob(rng: np.random.Generator, cx: float, cy: float, rx: float, ry: float,
                 n: int, angle: float = 0.0, probs=(0.45, 0.35, 0.20),
                 hollow_center: float = 0.0, radial_bias: bool = False):
    """在指定椭圆/畸变瓣内采样高密度有机散点."""
    # 用轻度中心加密采样生成饱满实心岛屿与自然不规则边缘
    u = rng.uniform(0.0, 1.0, n)
    r = np.sqrt(u) ** (0.98 if not radial_bias else 1.15)
    if hollow_center > 0:
        r = hollow_center + (1.0 - hollow_center) * r
    theta = rng.uniform(0.0, 2.0 * np.pi, n)
    # 轻微多频边界扰动，模拟自然流形褶皱
    wobble = 1.0 + 0.17 * np.sin(3 * theta + cx * 5) + 0.11 * np.cos(5 * theta - cy * 7)
    x0 = r * wobble * rx * np.cos(theta)
    y0 = r * wobble * ry * np.sin(theta)
    ca, sa = np.cos(angle), np.sin(angle)
    x = cx + x0 * ca - y0 * sa
    y = cy + x0 * sa + y0 * ca
    g = rng.choice([0, 1, 2], size=n, p=probs)  # 0=组A(绿), 1=组B(紫), 2=未标注(灰)
    return x, y, g


def _build_umap_dataset(seed: int = 2026):
    """1:1 重建原图高维流形多岛屿聚类拓扑结构 (主大陆 + 环绕卫星簇 + 放射状簇)."""
    rng = np.random.default_rng(seed)
    xs, ys, gs = [], [], []

    def add(cx, cy, rx, ry, n, angle=0.0, probs=(0.45, 0.35, 0.20), radial_bias=False):
        x, y, g = _sample_blob(rng, cx, cy, rx, ry, n, angle, probs, radial_bias=radial_bias)
        xs.append(x); ys.append(y); gs.append(g)

    # 1. 中央巨型主大陆 (略呈横向不规则多瓣形状，绿+紫高密混杂，点缀灰斑)
    add(-0.01, -0.14, 0.19, 0.15, 3600, 0.15, (0.48, 0.36, 0.16))
    add(-0.10, -0.07, 0.12, 0.10, 1500, -0.35, (0.52, 0.34, 0.14))
    add(0.11, -0.11, 0.13, 0.11, 1600, 0.25, (0.46, 0.38, 0.16))
    add(-0.24, -0.08, 0.085, 0.045, 550, -0.25, (0.50, 0.38, 0.12))   # 左侧伸出小触角
    add(-0.13, 0.04, 0.055, 0.075, 480, 0.20, (0.55, 0.32, 0.13))     # 左上凸起
    add(0.08, -0.29, 0.068, 0.072, 620, -0.15, (0.40, 0.44, 0.16))    # 下方脚部
    add(0.19, -0.08, 0.060, 0.045, 320, 0.10, (0.12, 0.10, 0.78))     # 右缘浅灰小块
    add(-0.05, -0.18, 0.10, 0.08, 900, 0.40, (0.42, 0.32, 0.26))      # 中央微灰高密核
    add(0.04, -0.02, 0.09, 0.06, 750, -0.20, (0.56, 0.34, 0.10))      # 上缘偏绿

    # 2. 左上大型复合岛 (左紫右绿 + 左侧灰缘 + 右伸细尾)
    add(-0.46, 0.44, 0.115, 0.090, 1750, 0.15, (0.36, 0.44, 0.20))
    add(-0.52, 0.40, 0.060, 0.075, 720, -0.15, (0.08, 0.78, 0.14))    # 左侧偏紫
    add(-0.53, 0.49, 0.042, 0.048, 320, 0.20, (0.08, 0.12, 0.80))     # 左上灰斑
    add(-0.42, 0.48, 0.068, 0.052, 620, 0.25, (0.72, 0.18, 0.10))     # 上右偏绿
    add(-0.33, 0.45, 0.055, 0.022, 260, 0.15, (0.46, 0.46, 0.08))     # 右侧细尾

    # 3. 中上圆形岛 (紫绿紧密交织)
    add(-0.14, 0.40, 0.075, 0.068, 1100, 0.35, (0.48, 0.40, 0.12))
    add(-0.17, 0.38, 0.045, 0.045, 360, -0.20, (0.28, 0.56, 0.16))

    # 4. 右上羽状宽岛 (紫+绿+中灰)
    add(0.11, 0.47, 0.110, 0.072, 1450, -0.12, (0.45, 0.36, 0.19))
    add(0.16, 0.44, 0.065, 0.055, 580, 0.20, (0.35, 0.52, 0.13))
    add(0.03, 0.47, 0.052, 0.045, 420, -0.25, (0.58, 0.26, 0.16))

    # 5. 中右有机不规则簇 (中心紫绿交叠，向四周不对称散出细碎触须，绝不呈规则太阳花!)
    add(0.35, 0.16, 0.068, 0.062, 1050, 0.25, (0.36, 0.50, 0.14))
    add(0.32, 0.10, 0.042, 0.036, 360, -0.35, (0.62, 0.24, 0.14))
    add(0.38, 0.21, 0.035, 0.045, 340, 0.40, (0.14, 0.78, 0.08))
    asym_wisps = [
        (0.24, 0.15, 0.048, 0.016, 150, 0.25, (0.68, 0.14, 0.18)),
        (0.27, 0.09, 0.030, 0.014, 95, 0.55, (0.85, 0.10, 0.05)),
        (0.34, 0.29, 0.018, 0.032, 110, -0.15, (0.08, 0.88, 0.04)),
        (0.45, 0.24, 0.034, 0.014, 110, 0.45, (0.82, 0.12, 0.06)),
        (0.47, 0.13, 0.028, 0.012, 95, -0.10, (0.88, 0.06, 0.06)),
        (0.43, 0.05, 0.024, 0.015, 85, -0.60, (0.82, 0.12, 0.06)),
        (0.51, 0.18, 0.020, 0.011, 70, 0.18, (0.12, 0.82, 0.06)),
        (0.39, 0.34, 0.016, 0.022, 65, 0.30, (0.85, 0.10, 0.05)),
        (0.48, 0.31, 0.018, 0.012, 55, 0.65, (0.88, 0.06, 0.06)),
        (0.28, 0.26, 0.020, 0.012, 60, -0.50, (0.20, 0.72, 0.08)),
        (0.55, 0.26, 0.015, 0.010, 45, 0.30, (0.10, 0.85, 0.05)),
    ]
    for cx, cy, rx, ry, n, ang, pr in asym_wisps:
        add(cx, cy, rx, ry, n, ang, pr, radial_bias=True)

    # 6. 外围环绕小卫星岛 (纯净单色/精准混色，1:1 复刻原图空间方位)
    satellites = [
        # (cx, cy, rx, ry, n, angle, (p_green, p_purple, p_gray))
        (-0.20, 0.74, 0.036, 0.034, 260, 0.4, (0.0, 0.0, 1.0)),       # 顶部偏左灰团
        (-0.07, 0.84, 0.046, 0.034, 380, 0.1, (0.0, 1.0, 0.0)),       # 顶部居中紫团
        (0.08, 0.83, 0.032, 0.022, 180, -0.2, (0.0, 0.0, 1.0)),       # 顶部灰小团
        (0.06, 0.69, 0.048, 0.028, 300, -0.3, (0.0, 1.0, 0.0)),       # 顶部紫弯团
        (0.26, 0.75, 0.042, 0.026, 290, 0.1, (1.0, 0.0, 0.0)),        # 顶部右绿团
        (0.41, 0.70, 0.022, 0.016, 95, -0.2, (0.0, 0.0, 1.0)),        # 右上灰点
        (0.39, 0.56, 0.026, 0.032, 165, 0.2, (0.0, 1.0, 0.0)),        # 右上紫小团
        (0.46, 0.44, 0.018, 0.030, 110, -0.4, (1.0, 0.0, 0.0)),       # 右缘绿细点
        (-0.38, 0.17, 0.038, 0.036, 290, 0.1, (0.48, 0.34, 0.18)),    # 中左混色小圆
        (-0.29, 0.06, 0.025, 0.020, 130, -0.3, (0.0, 1.0, 0.0)),      # 中左紫小点
        (-0.60, -0.02, 0.052, 0.038, 460, -0.2, (0.36, 0.46, 0.18)),  # 远左混色团
        (-0.43, -0.14, 0.024, 0.018, 130, 0.3, (0.0, 1.0, 0.0)),      # 左下紫小点
        (-0.43, -0.28, 0.016, 0.020, 80, 0.1, (0.0, 0.65, 0.35)),     # 左下微点
        (0.57, 0.03, 0.024, 0.032, 165, -0.1, (1.0, 0.0, 0.0)),       # 远右绿点
        (0.47, -0.18, 0.032, 0.026, 185, 0.2, (0.0, 0.0, 1.0)),       # 右下灰团
        (0.54, -0.22, 0.024, 0.020, 120, -0.1, (0.0, 0.0, 1.0)),      # 右下灰点
        (0.36, -0.33, 0.028, 0.022, 150, 0.4, (0.0, 0.0, 1.0)),       # 下右灰点
        (0.33, -0.45, 0.032, 0.036, 240, -0.2, (1.0, 0.0, 0.0)),      # 下右绿团
        (0.47, -0.49, 0.022, 0.032, 155, 0.2, (1.0, 0.0, 0.0)),       # 远下右绿点
        (0.24, -0.44, 0.020, 0.026, 120, 0.0, (0.0, 1.0, 0.0)),       # 下右紫点
        # 底部拖尾复合岛
        (-0.14, -0.60, 0.068, 0.044, 620, 0.15, (0.28, 0.08, 0.64)),  # 底部左灰+绿
        (-0.04, -0.63, 0.060, 0.022, 290, -0.15, (0.45, 0.25, 0.30)), # 底部中连接带
        (0.05, -0.66, 0.056, 0.028, 330, -0.30, (0.06, 0.90, 0.04)),  # 底部右紫斜尾
        (-0.03, -0.52, 0.036, 0.028, 240, 0.25, (0.38, 0.32, 0.30)),  # 底部上方小岛
        (-0.19, 0.61, 0.022, 0.014, 78, 0.1, (0.42, 0.43, 0.15)),     # 左上小散点
    ]
    for cx, cy, rx, ry, n, ang, pr in satellites:
        add(cx, cy, rx, ry, n, ang, pr)

    x_all = np.concatenate(xs)
    y_all = np.concatenate(ys)
    g_all = np.concatenate(gs)
    # 轻微全局随机混排避免某色整体覆盖
    perm = rng.permutation(len(x_all))
    return x_all[perm], y_all[perm], g_all[perm]


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00024.png")
    colors = _resolve_colors()

    # 纵横比 808 / 587 = 1.376 (微调画布比例补偿 tight 裁剪以精准对齐原图纵横比)
    fig = plt.figure(figsize=(7.95, 6.0), facecolor="#FFFFFF")

    # 左侧 Panel e (UMAP) 与右侧 Panel f (堆叠柱状图 + 简洁类别图例)
    ax_e = fig.add_axes([0.055, 0.095, 0.565, 0.805])
    ax_f = fig.add_axes([0.725, 0.205, 0.165, 0.695])

    # ---------------- 绘制 Panel e: 高维流形聚类嵌入 ----------------
    x_all, y_all, g_all = _build_umap_dataset()
    # 先画灰(2)，再混画绿(0)/紫(1)，保持色彩高饱和清透
    mask_na = g_all == 2
    mask_ab = ~mask_na
    c_ab = np.where(g_all[mask_ab] == 0, colors["grp_a"], colors["grp_b"])

    ax_e.scatter(x_all[mask_na], y_all[mask_na], s=2.6, c=colors["grp_na"], edgecolors="none", alpha=0.95, zorder=1, rasterized=True)
    ax_e.scatter(x_all[mask_ab], y_all[mask_ab], s=2.6, c=c_ab, edgecolors="none", alpha=0.95, zorder=2, rasterized=True)

    # 彻底清空坐标刻度/文字/边框（避免 axis("off") 遗留隐形刻度文字触发重叠审计）
    ax_e.set_xlim(-0.74, 0.70)
    ax_e.set_ylim(-0.78, 0.94)
    ax_e.set_xticks([])
    ax_e.set_yticks([])
    for sp in ax_e.spines.values():
        sp.set_visible(False)
    ax_e.set_title("响应分组", fontsize=13.5, pad=6, color="#111827")

    # 左下角 L 型坐标箭头 (UMAP1 / UMAP2)
    ox, oy = -0.66, -0.69
    ax_e.annotate("", xy=(ox + 0.30, oy), xytext=(ox, oy),
                  arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.25", color="#111827", lw=1.25))
    ax_e.annotate("", xy=(ox, oy + 0.36), xytext=(ox, oy),
                  arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.25", color="#111827", lw=1.25))
    ax_e.text(ox + 0.145, oy - 0.068, "UMAP1", fontsize=11.0, ha="center", va="top", color="#111827")
    ax_e.text(ox - 0.048, oy + 0.175, "UMAP2", fontsize=11.0, ha="right", va="center", rotation=90, color="#111827")

    # 底部清爽横向分组图例 (无描边纯色圆点，1:1 对齐原图)
    umap_handles = [
        Line2D([0], [0], marker="o", color="None", markerfacecolor=colors["grp_a"],
               markeredgecolor="none", markeredgewidth=0.0, markersize=10.5, label="组 A"),
        Line2D([0], [0], marker="o", color="None", markerfacecolor=colors["grp_b"],
               markeredgecolor="none", markeredgewidth=0.0, markersize=10.5, label="组 B"),
        Line2D([0], [0], marker="o", color="None", markerfacecolor=colors["grp_na"],
               markeredgecolor="none", markeredgewidth=0.0, markersize=10.5, label="未标注"),
    ]
    fig.legend(
        handles=umap_handles,
        loc="center",
        bbox_to_anchor=(0.39, 0.082),
        ncol=3,
        frameon=False,
        fontsize=12.0,
        handletextpad=0.30,
        columnspacing=1.6,
    )

    # ---------------- 绘制 Panel f: 多条件占比堆叠柱状图 ----------------
    # 7 个聚类簇 (自下而上 C1 -> C7)，精确匹配原图百分比比例
    bar_labels = ["组 A", "组 B"]
    cluster_names = ["簇 C1", "簇 C2", "簇 C3", "簇 C4", "簇 C5", "簇 C6", "簇 C7"]
    vals_a = np.array([0.7, 0.9, 2.0, 14.5, 61.4, 11.0, 9.5])
    vals_b = np.array([0.9, 1.2, 3.4, 12.7, 55.3, 13.8, 12.7])
    data = np.vstack([vals_a, vals_b]).T  # shape (7, 2)

    xs_bar = np.array([0, 1])
    bottom = np.zeros(2)
    bar_handles = []
    for k in range(len(cluster_names)):
        h = ax_f.bar(xs_bar, data[k], bottom=bottom, width=0.80, color=colors["clusters"][k], edgecolor="none")
        bar_handles.append(h[0])
        bottom += data[k]

    ax_f.set_xlim(-0.62, 1.62)
    ax_f.set_ylim(-3.5, 105.0)
    ax_f.set_xticks(xs_bar)
    ax_f.set_xticklabels(bar_labels, fontsize=11.8, color="#111827")
    ax_f.set_yticks([0, 50, 100])
    ax_f.set_yticklabels(["0", "50", "100"], fontsize=11.5, color="#111827")
    ax_f.set_xlabel("响应分组", fontsize=12.0, labelpad=8, color="#111827")
    ax_f.set_ylabel("类别占比 (%)", fontsize=12.2, labelpad=6, color="#111827")
    ax_f.spines["top"].set_visible(False)
    ax_f.spines["right"].set_visible(False)
    ax_f.tick_params(axis="both", length=4.5, width=0.9, color="#111827")

    # 右侧极简纵向簇图例 (自上而下对应柱体 C7 -> C1)
    ax_f.legend(
        handles=bar_handles[::-1],
        labels=cluster_names[::-1],
        loc="center left",
        bbox_to_anchor=(1.04, 0.50),
        frameon=False,
        fontsize=9.2,
        handlelength=1.05,
        handleheight=0.95,
        handletextpad=0.45,
        labelspacing=0.68,
    )

    # ---------------- Nature 风格粗黑面板角标 e, f ----------------
    fig.text(0.032, 0.925, "e", fontsize=19, fontweight="bold", ha="left", va="center", color="#111827")
    fig.text(0.635, 0.925, "f", fontsize=19, fontweight="bold", ha="left", va="center", color="#111827")

    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.14)
    plt.close(fig)


if __name__ == "__main__":
    main()
