import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgba
from matplotlib.lines import Line2D
from scipy.stats import f_oneway, tukey_hsd

# 动态配色接口（带纯自包含回退机制）
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except Exception:
    PALETTE = ["#4A5568", "#DD6B20", "#319795", "#6B46C1", "#D69E2E", "#3182CE"]
    CMAP = None

# 全局出版级样式配置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'

# 固定随机种子
np.random.seed(42)

# =========================================================
# 1. 原创科研数据：公共卫生传播干预政策效应分析
# =========================================================
group_names = [
    "常规对照",
    "50% 覆盖",
    "100% 覆盖",
    "50% 覆盖",
    "100% 覆盖",
]
legend_labels = ["常规对照", "社区宣讲干预", "新媒体推送干预"]

# 5个实验组，每组4次区域公共卫生调查重复
groups_data = [
    np.array([0.44, 0.58, 0.96, 0.99]),  # 常规对照
    np.array([1.40, 1.57, 1.84, 1.96]),  # 社区宣讲 50% 覆盖
    np.array([1.07, 1.14, 1.25, 1.33]),  # 社区宣讲 100% 覆盖
    np.array([1.41, 1.45, 1.86, 2.05]),  # 新媒体推送 50% 覆盖
    np.array([1.08, 1.13, 1.26, 1.60]),  # 新媒体推送 100% 覆盖
]

# =========================================================
# 2. 单因素方差分析 + Tukey HSD 显著性字母算法
# =========================================================
f_stat, anova_p = f_oneway(*groups_data)
tukey_res = tukey_hsd(*groups_data)
p_matrix = tukey_res.pvalue

def compact_letter_display(groups, pmat, alpha=0.05):
    """基于 Tukey HSD 两两比较 p 值矩阵生成 Compact Letter Display"""
    n = len(groups)
    means = np.array([np.mean(g) for g in groups])
    order = np.argsort(means)[::-1]  # 按均值从高到低分配字母

    letters = [set() for _ in range(n)]
    alphabet = "abcdefghijklmnopqrstuvwxyz"
    next_char = 0

    for pos, idx in enumerate(order):
        nonsig_prev = [
            order[k] for k in range(pos) if pmat[idx, order[k]] >= alpha
        ]
        if not nonsig_prev:
            letters[idx].add(alphabet[next_char])
            next_char += 1
        else:
            common = set.intersection(*(letters[j] for j in nonsig_prev))
            if common:
                letters[idx].update(common)
            else:
                new_letter = alphabet[next_char]
                next_char += 1
                letters[idx].add(new_letter)
                for j in nonsig_prev:
                    letters[j].add(new_letter)

    return ["".join(sorted(s)) for s in letters]

sig_letters = compact_letter_display(groups_data, p_matrix, alpha=0.05)

# 计算均值与标准误 (SEM)
means = np.array([np.mean(g) for g in groups_data])
sems = np.array([
    np.std(g, ddof=1) / np.sqrt(len(g)) for g in groups_data
])

# =========================================================
# 3. 画布与版式布局配置
# =========================================================
fig, ax = plt.subplots(figsize=(7.8, 5.1), dpi=200)
fig.subplots_adjust(left=0.11, right=0.96, bottom=0.20, top=0.94)

x = np.arange(len(groups_data))
bar_width = 0.56

# 离散分组主色严格取自 PALETTE[0..2]
c_ctrl = PALETTE[0]
c_interv_a = PALETTE[1]
c_interv_b = PALETTE[2]
base_colors = [c_ctrl, c_interv_a, c_interv_a, c_interv_b, c_interv_b]

# =========================================================
# 4. 绘制分组柱状图、误差棒与个体散点
# =========================================================
for i in range(len(groups_data)):
    face_col = to_rgba(base_colors[i], 0.42)
    edge_col = to_rgba(base_colors[i], 0.82)

    # 柱体
    ax.bar(
        x[i],
        means[i],
        width=bar_width,
        color=face_col,
        edgecolor=edge_col,
        linewidth=1.15,
        zorder=2,
    )

    # 黑色误差棒（Mean ± SEM）
    ax.errorbar(
        x[i],
        means[i],
        yerr=sems[i],
        fmt='none',
        ecolor='#222222',
        elinewidth=1.45,
        capsize=7.5,
        capthick=1.45,
        zorder=7,
    )

    # 叠加个体观测散点（轻微水平抖动）
    n_pts = len(groups_data[i])
    jitter = np.linspace(-0.08, 0.08, n_pts)
    jitter = jitter + np.random.uniform(-0.015, 0.015, size=n_pts)

    ax.scatter(
        x[i] + jitter,
        groups_data[i],
        s=44,
        color=to_rgba(base_colors[i], 0.90),
        edgecolors='#FFFFFF',
        linewidths=0.6,
        alpha=0.95,
        zorder=6,
    )

    # 显著性字母标注
    letter_y = means[i] + sems[i] + 0.23
    ax.text(
        x[i],
        letter_y,
        sig_letters[i],
        ha='center',
        va='bottom',
        fontsize=12.5,
        fontweight='semibold',
        color='#111111',
        zorder=8,
    )

# =========================================================
# 5. 坐标轴、刻度与出版级细节打磨
# =========================================================
ax.set_ylim(0.0, 2.55)
ax.set_yticks(np.arange(0.0, 2.6, 0.5))
ax.tick_params(
    axis='y',
    labelsize=10.5,
    colors='#333333',
    length=4.5,
    width=1.0,
    direction='out',
    pad=5,
)

ax.set_xlim(-0.62, len(groups_data) - 0.38)
ax.set_xticks(x)
ax.set_xticklabels(
    group_names,
    rotation=45,
    ha='right',
    rotation_mode='anchor',
    fontsize=10.5,
    color='#2B2B2B',
)
ax.tick_params(
    axis='x',
    length=4.5,
    width=1.0,
    colors='#333333',
    direction='out',
    pad=3,
)

ax.set_ylabel(
    "公共卫生政策效应相对指数",
    fontsize=12.2,
    fontweight='semibold',
    color='#1F1F1F',
    labelpad=9,
)

# 去除冗余上右框线，设置左侧与底部轴线样式
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['left'].set_color('#4A4A4A')
ax.spines['bottom'].set_color('#4A4A4A')
ax.spines['left'].set_linewidth(1.15)
ax.spines['bottom'].set_linewidth(1.15)

# =========================================================
# 6. 图例放置于右上角安全空白区
# =========================================================
legend_handles = [
    Line2D(
        [0], [0],
        marker='o',
        color='none',
        markerfacecolor=to_rgba(c_ctrl, 0.95),
        markeredgecolor='#FFFFFF',
        markersize=8.5,
        label=legend_labels[0],
    ),
    Line2D(
        [0], [0],
        marker='o',
        color='none',
        markerfacecolor=to_rgba(c_interv_a, 0.95),
        markeredgecolor='#FFFFFF',
        markersize=8.5,
        label=legend_labels[1],
    ),
    Line2D(
        [0], [0],
        marker='o',
        color='none',
        markerfacecolor=to_rgba(c_interv_b, 0.95),
        markeredgecolor='#FFFFFF',
        markersize=8.5,
        label=legend_labels[2],
    ),
]

legend = ax.legend(
    handles=legend_handles,
    loc='upper right',
    bbox_to_anchor=(0.985, 0.975),
    frameon=True,
    fancybox=False,
    edgecolor='#BFBFBF',
    facecolor='#FFFFFF',
    framealpha=1.0,
    fontsize=9.8,
    borderpad=0.65,
    labelspacing=0.65,
    handletextpad=0.55,
)
legend.get_frame().set_linewidth(1.0)

# 保存输出
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()