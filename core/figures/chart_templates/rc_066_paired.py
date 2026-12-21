import numpy as np
import scipy.stats as stats
import matplotlib.pyplot as plt
import matplotlib.lines as mlines
import matplotlib.patches as mpatches

from core.figures.plot_utils import get_palette, get_colormap

# 兼容本地独立运行与项目调色板接口
try:
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except Exception:
    PALETTE = ['#4E79A7', '#E6B84C', '#E17277', '#4FA689', '#8B6BB1', '#F28E2B']
    CMAP = 'viridis'

# 出版级全局字体与负号设置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# 固定随机种子，生成100%原创智能制造车间多目标调度性能重复测量数据
np.random.seed(42)
n_tasks = 20
groups = ['基线', '第2周期', '第4周期', '第8周期']
x_pos = np.arange(1, len(groups) + 1)

# 基础调度任务固有潜力（高相关性配对重复测量）
base = np.random.normal(52.0, 7.4, n_tasks)
base = (base - base.mean()) / base.std() * 7.5 + 52.0
# 任务对工艺迭代的响应斜率
slope = np.random.normal(0.0, 0.82, n_tasks)

# 各周期多目标调度评价值（单位）
e2 = np.random.normal(0.0, 1.25, n_tasks)
e3 = np.random.normal(0.0, 1.80, n_tasks)
e4 = np.random.normal(0.0, 2.30, n_tasks)

y1 = base
y2 = base + 1.85 + 0.55 * slope + e2
y3 = base + 4.10 + 0.95 * slope + e3
y4 = base + 5.55 + 1.35 * slope + e4

data_matrix = np.vstack([y1, y2, y3, y4])  # shape: (4, n_tasks)
data = [data_matrix[i] for i in range(len(groups))]

# 计算真实配对t检验p值
p12 = stats.ttest_rel(y2, y1).pvalue
p14 = stats.ttest_rel(y3, y1).pvalue
p18 = stats.ttest_rel(y4, y1).pvalue

# 离散分组颜色严格取自 PALETTE[0..3]
group_colors = [PALETTE[0], PALETTE[1], PALETTE[2], PALETTE[3]]

# 创建纯白画布，合理宽裕尺寸
fig, ax = plt.subplots(figsize=(7.6, 6.2), dpi=200)
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')

# 1. 绘制配对箱线图（白底黑框，置于底层）
ax.boxplot(
    data,
    positions=x_pos,
    widths=0.46,
    patch_artist=True,
    showfliers=False,
    zorder=1,
    boxprops=dict(facecolor='white', edgecolor='#222222', linewidth=1.15),
    medianprops=dict(color='#111111', linewidth=1.85),
    whiskerprops=dict(color='#222222', linewidth=1.15),
    capprops=dict(color='#222222', linewidth=1.15),
)

# 2. 绘制跨周期任务配对连接虚线（中层）
rng_jitter = np.random.default_rng(2024)
jitter = rng_jitter.uniform(-0.055, 0.055, size=(n_tasks, len(groups)))

for i in range(n_tasks):
    ax.plot(
        x_pos + jitter[i, :],
        data_matrix[:, i],
        color='#8C8C8C',
        linestyle='--',
        linewidth=0.85,
        alpha=0.76,
        zorder=2,
    )

# 3. 绘制各组配对观测散点（顶层）
for j in range(len(groups)):
    ax.scatter(
        x_pos[j] + jitter[:, j],
        data_matrix[j, :],
        s=25,
        color=group_colors[j],
        alpha=0.90,
        edgecolors='white',
        linewidths=0.45,
        zorder=3,
    )

# 4. 绘制多层嵌套显著性括号
def add_sig_bracket(ax, x1, x2, y, h, text):
    ax.plot(
        [x1, x1, x2, x2],
        [y - h, y, y, y - h],
        color='#333333',
        linewidth=1.05,
        zorder=4,
    )
    ax.text(
        (x1 + x2) / 2.0,
        y + 0.65,
        text,
        ha='center',
        va='bottom',
        fontsize=10.5,
        color='#111111',
    )

# 顶部预留充足空间，确保括号与文字完全不拥挤
add_sig_bracket(ax, 1, 2, 74.8, 1.5, f"p={p12:.1e}")
add_sig_bracket(ax, 1, 3, 80.0, 1.5, f"p={p14:.1e}")
add_sig_bracket(ax, 1, 4, 85.2, 1.5, f"p={p18:.1e}")

# 5. 坐标轴范围与刻度样式（顶部留足 >25% 空间）
ax.set_xlim(0.48, 4.52)
ax.set_ylim(32, 90)
ax.set_xticks(x_pos)
ax.set_xticklabels(
    groups,
    rotation=45,
    ha='right',
    rotation_mode='anchor',
    fontsize=10.5,
    color='#222222',
)
ax.set_yticks([40, 50, 60, 70, 80])
ax.set_ylabel('多目标调度评价值 (单位)', fontsize=11.5, color='#111111', labelpad=8)
ax.tick_params(
    axis='both',
    which='major',
    labelsize=10.5,
    length=4,
    width=0.9,
    color='#333333',
    labelcolor='#222222',
)

# 去掉冗余上右框线
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['left'].set_color('#333333')
ax.spines['bottom'].set_color('#333333')
ax.spines['left'].set_linewidth(1.0)
ax.spines['bottom'].set_linewidth(1.0)

# 6. 构建图例并移至画布上方外部安全区，严禁遮挡显著性括号
legend_handles = []
for idx, label in enumerate(groups):
    legend_handles.append(
        mlines.Line2D(
            [],
            [],
            marker='o',
            markersize=6.5,
            linestyle='None',
            markerfacecolor=group_colors[idx],
            markeredgecolor='white',
            markeredgewidth=0.5,
            label=label,
        )
    )

legend_handles.extend([
    mlines.Line2D(
        [],
        [],
        color='#8C8C8C',
        linestyle='--',
        linewidth=1.0,
        label='任务配对轨迹',
    ),
    mpatches.Patch(
        facecolor='white',
        edgecolor='#222222',
        linewidth=1.0,
        label='四分位箱线',
    ),
])

ax.legend(
    handles=legend_handles,
    loc='lower center',
    bbox_to_anchor=(0.5, 1.025),
    ncol=6,
    frameon=False,
    fontsize=9.3,
    handletextpad=0.5,
    columnspacing=1.15,
)

# 显式版面边距控制，防止文字裁切与重叠
fig.subplots_adjust(left=0.13, right=0.96, top=0.84, bottom=0.15)

# 保存最终输出图像
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")