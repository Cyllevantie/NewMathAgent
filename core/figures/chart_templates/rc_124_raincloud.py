import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import gaussian_kde, mannwhitneyu
from core.figures.plot_utils import get_palette, get_colormap

# ============================================================
# 全局样式与字体配置
# ============================================================
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.facecolor"] = "#FFFFFF"
plt.rcParams["axes.facecolor"] = "#FFFFFF"

# 原生动态配色接口
PALETTE = get_palette("auto")
CMAP = get_colormap()

c_left = PALETTE[0]
c_right = PALETTE[1] if len(PALETTE) > 1 else PALETTE[0]

# ============================================================
# 合成数据：锂离子电池循环寿命与热稳定性综合指标
# ============================================================
np.random.seed(42)

# 对照组：常规电解液体系（综合稳定指标偏低，离散度适中）
n_ctrl = 62
data_ctrl = np.random.normal(loc=50.2, scale=7.4, size=n_ctrl)
data_ctrl = np.clip(data_ctrl, 32.5, 69.2)
data_ctrl = np.round(data_ctrl, 1)

# 处理组：热稳定协同改质体系（综合稳定指标显著提升）
n_treat = 64
data_treat = np.random.normal(loc=62.8, scale=7.2, size=n_treat)
data_treat = np.clip(data_treat, 42.8, 78.4)
data_treat = np.round(data_treat, 1)

# 统计显著性检验
_, p_val = mannwhitneyu(data_ctrl, data_treat, alternative="two-sided")
p_label = "p<0.001" if p_val < 0.001 else f"p={p_val:.3f}"

# ============================================================
# 绘图辅助函数：矩阵式雨滴散点、窄箱线图、半小提琴
# ============================================================
def draw_grid_dots(ax, x_center, values, color, bin_h=1.45, dx=0.036, max_cols=7):
    """在组别中心左侧绘制规则栅格状抖动散点，还原雨滴图点阵结构。"""
    vals = np.sort(np.asarray(values))
    bins = np.floor(vals / bin_h).astype(int)
    unique_bins = np.unique(bins)

    x_anchor = x_center - 0.165
    xs = []
    ys = []

    for b in unique_bins:
        idx = np.where(bins == b)[0]
        group_vals = vals[idx]
        k = len(group_vals)

        if k <= max_cols:
            offsets = (np.arange(k) - (k - 1) / 2.0) * dx
            xs.extend(x_anchor + offsets)
            ys.extend(group_vals)
        else:
            # 极端拥挤层自动分化为两排，杜绝横向溢出
            k1 = (k + 1) // 2
            k2 = k - k1
            off1 = (np.arange(k1) - (k1 - 1) / 2.0) * dx
            off2 = (np.arange(k2) - (k2 - 1) / 2.0) * dx
            xs.extend(x_anchor + off1)
            ys.extend(group_vals[:k1] - 0.28)
            xs.extend(x_anchor + off2)
            ys.extend(group_vals[k1:] + 0.28)

    ax.scatter(
        xs,
        ys,
        s=26,
        marker="s",
        color=color,
        alpha=0.58,
        edgecolors="none",
        zorder=3,
    )


def draw_single_box(ax, x_pos, values, width=0.078):
    """绘制白底黑框中置窄箱线图，无端帽，中位线加粗。"""
    ax.boxplot(
        [values],
        positions=[x_pos],
        widths=width,
        patch_artist=True,
        showfliers=False,
        showcaps=False,
        whis=(2, 98),
        boxprops=dict(
            facecolor="#FFFFFF",
            edgecolor="#222222",
            linewidth=1.25,
            zorder=4,
        ),
        medianprops=dict(color="#111111", linewidth=1.9, zorder=5),
        whiskerprops=dict(color="#222222", linewidth=1.25, zorder=4),
    )


def draw_half_violin(ax, x_base, values, color, max_width=0.33):
    """向右展开的半小提琴核密度平滑填充。"""
    vals = np.asarray(values)
    kde = gaussian_kde(vals, bw_method=0.52)
    y_min = max(26.5, np.min(vals) - 2.6 * np.std(vals) * 0.45)
    y_max = min(95.0, np.max(vals) + 2.6 * np.std(vals) * 0.45)
    y_grid = np.linspace(y_min, y_max, 360)
    density = kde(y_grid)
    density = density / np.max(density) * max_width

    ax.fill_betweenx(
        y_grid,
        x_base,
        x_base + density,
        color=color,
        alpha=0.56,
        edgecolor="none",
        zorder=2,
    )


def draw_sig_bracket(ax, x1, x2, y_bottom, h, text):
    """绘制组间显著性括号及无重叠文本标注。"""
    ax.plot(
        [x1, x1, x2, x2],
        [y_bottom - h, y_bottom, y_bottom, y_bottom - h],
        color="#333333",
        linewidth=1.25,
        solid_capstyle="butt",
        zorder=6,
    )
    ax.text(
        (x1 + x2) / 2.0,
        y_bottom + 0.9,
        text,
        ha="center",
        va="bottom",
        fontsize=12.5,
        color="#111111",
        fontweight="normal",
        zorder=7,
    )


# ============================================================
# 主画布构建与全图层叠加
# ============================================================
fig, ax = plt.subplots(figsize=(6.8, 5.8), dpi=200)
fig.subplots_adjust(left=0.15, right=0.96, bottom=0.13, top=0.94)

centers = [0.0, 1.0]
datasets = [data_ctrl, data_treat]
colors = [c_left, c_right]

for center, data, col in zip(centers, datasets, colors):
    # 1. 左侧矩阵点阵
    draw_grid_dots(ax, center, data, col)
    # 2. 中间窄箱线图
    draw_single_box(ax, center - 0.012, data, width=0.078)
    # 3. 右侧半小提琴
    draw_half_violin(ax, center + 0.032, data, col, max_width=0.33)

# 顶部显著性括号（顶部预留 >25% 空间，确保零压字）
draw_sig_bracket(ax, 0.02, 0.98, y_bottom=85.2, h=2.6, text=p_label)

# ============================================================
# 坐标轴、刻度与出版级净化细节
# ============================================================
ax.set_xlim(-0.52, 1.62)
ax.set_ylim(26.0, 96.5)

ax.set_xticks(centers)
ax.set_xticklabels(["对照组", "处理组"], fontsize=12.5, color="#222222")
ax.set_yticks(np.arange(30, 95, 10))
ax.set_yticklabels([str(v) for v in np.arange(30, 95, 10)], fontsize=11.5, color="#333333")
ax.set_ylabel("指标值（单位）", fontsize=13.5, color="#111111", labelpad=10)

# 仅保留左、下框线，顶右彻底去除
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_color("#555555")
ax.spines["bottom"].set_color("#555555")
ax.spines["left"].set_linewidth(1.1)
ax.spines["bottom"].set_linewidth(1.1)

ax.tick_params(
    axis="both",
    which="major",
    direction="out",
    length=4.5,
    width=1.0,
    colors="#444444",
    pad=6,
)

# 无网格线，保持纯白顶刊背景
ax.grid(False)

# 保存成品图像
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")