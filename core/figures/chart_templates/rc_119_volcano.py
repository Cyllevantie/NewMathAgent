import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from core.figures.plot_utils import get_palette, get_colormap

# 固定随机种子与全局字体配置
np.random.seed(42)
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# 获取原生动态配色接口
PALETTE = get_palette('auto')
CMAP = get_colormap()

# 颜色映射（全部离散分组主色取自 PALETTE[0..5]）
c_other = '#C8C8C8'          # 其他节点/其他基因
c_control = '#151515'        # 非靶向对照
c_pos = '#D8BFE0'            # 正向命中
c_neg = '#A6D4EA'            # 负向命中

# 通路/筛选类别颜色
c_path_0 = PALETTE[0] if len(PALETTE) > 0 else '#3B9AB2'  # 柔性转运
c_path_1 = PALETTE[1] if len(PALETTE) > 1 else '#E69F00'  # 冗余缓冲
c_path_2 = PALETTE[2] if len(PALETTE) > 2 else '#4DAF4A'  # 应急响应
c_path_3 = PALETTE[3] if len(PALETTE) > 3 else '#7570B3'  # 上游预测
c_path_4 = PALETTE[4] if len(PALETTE) > 4 else '#D95F02'  # 跨区协同

# 创建画布
fig, ax = plt.subplots(figsize=(11.5, 6.8), facecolor='#FFFFFF')
fig.subplots_adjust(left=0.09, right=0.74, top=0.92, bottom=0.12)

# 1. 生成合成数据（供应链韧性恢复与应急库存权衡）
# 非靶向对照（底部中央高密度）
x_ctrl = np.random.normal(0.0, 0.26, 450)
y_ctrl = np.abs(x_ctrl) * 1.1 + np.random.exponential(0.55, 450)
y_ctrl = np.clip(y_ctrl, 0.05, 2.5)
mask_ctrl = (np.abs(x_ctrl) < 0.55) & (y_ctrl < 2.6)
x_ctrl, y_ctrl = x_ctrl[mask_ctrl], y_ctrl[mask_ctrl]

# 其他节点（中部弥散）
x_other = np.random.normal(0.0, 0.85, 900)
y_other = np.abs(x_other) * 1.2 + np.random.exponential(0.95, 900)
y_other = np.clip(y_other, 0.1, 4.2)
mask_other = (y_other < 4.3) & (np.abs(x_other) < 2.3)
x_other, y_other = x_other[mask_other], y_other[mask_other]

# 负向命中（左侧云团，敲低恢复韧性表型）
x_neg = np.random.normal(-1.45, 0.62, 260)
y_neg = 2.7 + np.random.normal(0, 0.72, 260) - 0.35 * (x_neg + 1.45)
y_neg = np.clip(y_neg, 1.2, 5.6)
x_neg = np.clip(x_neg, -3.1, -0.55)

# 正向命中（右侧云团，敲低应急库存表型）
x_pos = np.random.normal(1.15, 0.58, 240)
y_pos = 2.5 + np.random.normal(0, 0.70, 240) + 0.25 * (x_pos - 1.15)
y_pos = np.clip(y_pos, 1.1, 5.2)
x_pos = np.clip(x_pos, 0.45, 2.35)

# 2. 绘制双曲线阈值边界与散点
x_grid = np.linspace(-4, 4, 600)
# 双曲线显著阈值公式：y = c / (|x| + d) + base
y_thresh = 0.28 + 1.65 / (np.abs(x_grid) + 0.42)
ax.plot(x_grid, y_thresh, color='#151515', linestyle=':', linewidth=1.35, zorder=2)

# 绘制背景散点
ax.scatter(x_other, y_other, s=22, color=c_other, alpha=0.55, edgecolors='none', zorder=1, label='其他节点')
ax.scatter(x_pos, y_pos, s=22, color=c_pos, alpha=0.68, edgecolors='none', zorder=2, label='正向命中')
ax.scatter(x_neg, y_neg, s=22, color=c_neg, alpha=0.68, edgecolors='none', zorder=2, label='负向命中')
ax.scatter(x_ctrl, y_ctrl, s=22, color=c_control, alpha=0.85, edgecolors='none', zorder=3, label='非靶向对照')

# 3. 高亮 Top 标注节点（精心错开布局，带引线，零重叠）
# 格式：(x, y, 标签文本, 类别色, 文本偏移(ox, oy), 文本对齐)
top_nodes_left = [
    (-3.12, 4.35, 'Node3701', c_path_1, (-0.10, 1.30), 'center'),
    (-2.82, 4.55, 'Node2108', c_path_0, (-0.58, 0.25), 'right'),
    (-2.52, 4.90, 'Node1942', c_path_2, (-0.15, 0.25), 'center'),
    (-2.25, 4.72, 'Node1150', c_path_0, (0.12, 0.95), 'left'),
    (-3.28, 4.38, 'Node3984', c_path_1, (-0.85, -1.85), 'center'),
]

top_nodes_right = [
    (2.18, 4.42, 'Node3521', c_path_4, (0.25, 1.15), 'center'),
    (2.55, 4.58, 'Node4710', c_path_4, (0.65, 0.32), 'left'),
    (2.72, 3.98, 'Node4922', c_path_3, (0.62, -0.35), 'left'),
    (2.95, 4.02, 'Node5186', c_path_3, (0.32, 0.65), 'left'),
    (2.58, 4.55, 'Node4820', c_path_4, (0.28, -2.25), 'center'),
]

all_top = top_nodes_left + top_nodes_right

for x_val, y_val, label_txt, col, (ox, oy), ha in all_top:
    ax.scatter([x_val], [y_val], s=68, color=col, edgecolors='#151515', linewidths=0.9, zorder=6)
    tx, ty = x_val + ox, y_val + oy
    # 画精细引线
    ax.plot([x_val, tx], [y_val, ty - 0.12 if oy < 0 else ty - 0.15],
            color='#555555', linewidth=0.85, linestyle='-', zorder=4)
    ax.text(tx, ty, label_txt, fontsize=9.2, color='#111111',
            ha=ha, va='center', zorder=7,
            bbox=dict(boxstyle='round,pad=0.12', facecolor='white', edgecolor='none', alpha=0.78))

# 4. 坐标轴与顶刊纯净版式
ax.set_xlim(-4.0, 4.0)
ax.set_ylim(0, 8.4)
ax.set_xlabel('敲低韧性恢复表型 (AU)', fontsize=11.5, labelpad=8, color='#111111')
ax.set_ylabel(r'$-\log_{10} P$', fontsize=12.0, labelpad=8, color='#111111')

ax.set_xticks(np.arange(-4, 5, 1))
ax.set_yticks(np.arange(0, 9, 1))
ax.tick_params(axis='both', which='major', labelsize=10.5, length=4, width=0.9, colors='#222222')

# 去除上、右框线
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['left'].set_linewidth(1.0)
ax.spines['bottom'].set_linewidth(1.0)
ax.spines['left'].set_color('#333333')
ax.spines['bottom'].set_color('#333333')

# 5. 右侧外部双分组图例（类别 + 筛选）
handles_category = [
    Line2D([0], [0], marker='o', color='w', label='其他节点',
           markerfacecolor=c_other, markersize=7.5, alpha=0.85),
    Line2D([0], [0], marker='o', color='w', label='非靶向对照',
           markerfacecolor=c_control, markersize=7.5, alpha=0.95),
    Line2D([0], [0], marker='o', color='w', label='正向命中',
           markerfacecolor=c_pos, markersize=7.5, alpha=0.95),
    Line2D([0], [0], marker='o', color='w', label='负向命中',
           markerfacecolor=c_neg, markersize=7.5, alpha=0.95),
]

handles_filter = [
    Line2D([0], [0], marker='o', color='w', label='柔性转运',
           markerfacecolor=c_path_0, markeredgecolor='#151515', markeredgewidth=0.8, markersize=8.0),
    Line2D([0], [0], marker='o', color='w', label='冗余缓冲',
           markerfacecolor=c_path_1, markeredgecolor='#151515', markeredgewidth=0.8, markersize=8.0),
    Line2D([0], [0], marker='o', color='w', label='应急响应',
           markerfacecolor=c_path_2, markeredgecolor='#151515', markeredgewidth=0.8, markersize=8.0),
    Line2D([0], [0], marker='o', color='w', label='上游预测',
           markerfacecolor=c_path_3, markeredgecolor='#151515', markeredgewidth=0.8, markersize=8.0),
    Line2D([0], [0], marker='o', color='w', label='跨区协同',
           markerfacecolor=c_path_4, markeredgecolor='#151515', markeredgewidth=0.8, markersize=8.0),
]

# 类别图例（右上安全区）
leg1 = ax.legend(handles=handles_category, title='类别', loc='upper left',
                 bbox_to_anchor=(1.03, 0.98), frameon=False, fontsize=9.8,
                 title_fontsize=10.8, handletextpad=0.55, labelspacing=0.85)
leg1._legend_box.align = "left"
ax.add_artist(leg1)

# 筛选通路图例（右下安全区）
leg2 = ax.legend(handles=handles_filter, title='筛选通路', loc='upper left',
                 bbox_to_anchor=(1.03, 0.58), frameon=False, fontsize=9.8,
                 title_fontsize=10.8, handletextpad=0.55, labelspacing=0.85)
leg2._legend_box.align = "left"

# 保存图像
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()