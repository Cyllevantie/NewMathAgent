import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.colors as mcolors
from matplotlib.gridspec import GridSpec
from core.figures.plot_utils import get_palette, get_colormap

# ==============================================================================
# 全局字体与配色接口
# ==============================================================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#CCCCCC'
plt.rcParams['axes.linewidth'] = 0.8

PALETTE = get_palette('auto')
CMAP = get_colormap()

np.random.seed(42)

# ==============================================================================
# 1. 高速铁路客流预测与准点率诊断：变量与分类定义
# ==============================================================================
variables = [
    # 预测类 (0-4)
    '客流周期', '周中客流峰谷', '节假日客流', '异常大客流', '客流弹性',
    # 环境类 (5-9)
    '强降雨干扰', '大风限速', '极端温差', '雾霾能见度', '轨温波动',
    # 调度类 (10-14)
    '区间闭塞能力', '折返周转率', '车载信号状态', '接触网负荷', '道岔切换频次',
    # 诊断类 (15-19)
    '初始晚点率', '站台停站延误', '区间限速传播', '列车越行损耗', '终到晚点率'
]

categories = [
    '预测', '预测', '预测', '预测', '预测',
    '环境', '环境', '环境', '环境', '环境',
    '调度', '调度', '调度', '调度', '调度',
    '诊断', '诊断', '诊断', '诊断', '诊断'
]

sources = [
    '路网中心', '路网中心', '路网中心', '路网中心', '路网中心',
    '气象局', '气象局', '气象局', '气象局', '气象局',
    '调度所', '调度所', '调度所', '调度所', '调度所',
    '车载传感', '车载传感', '车载传感', '车载传感', '车载传感'
]

n_var = len(variables)

# 类别与来源配色（柔和出版级色板）
cat_colors_map = {
    '预测': '#6BAED6',
    '环境': '#74C476',
    '调度': '#FD8D3C',
    '诊断': '#9E9AC8'
}
src_colors_map = {
    '路网中心': '#2B5C8F',
    '气象局': '#2E7D32',
    '调度所': '#B85D19',
    '车载传感': '#5E4FA2'
}

# ==============================================================================
# 2. 构建上下三角对比相关矩阵
# ==============================================================================
base_corr = np.eye(n_var) * 0.95
for i in range(n_var):
    for j in range(i + 1, n_var):
        if categories[i] == categories[j]:
            r = np.random.uniform(0.45, 0.82)
        elif i < 5 and j >= 15:
            r = np.random.uniform(-0.48, 0.58)
        elif 5 <= i < 10 and j >= 15:
            r = np.random.uniform(-0.62, 0.28)
        elif 10 <= i < 15 and j >= 15:
            r = np.random.uniform(-0.52, 0.62)
        else:
            r = np.random.uniform(-0.32, 0.40)
        base_corr[i, j] = r
        base_corr[j, i] = r

eigvals, eigvecs = np.linalg.eigh(base_corr)
eigvals = np.clip(eigvals, 0.15, None)
corr_base = eigvecs @ np.diag(eigvals) @ eigvecs.T
d = np.sqrt(np.diag(corr_base))
corr_base = corr_base / np.outer(d, d)

r_upper = np.triu(corr_base, k=1)
r_lower = np.tril(corr_base, k=-1)

for i in range(n_var):
    for j in range(i + 1, n_var):
        diff_upper = np.random.normal(0, 0.12)
        diff_lower = np.random.normal(0, 0.14)
        u_val = np.clip(corr_base[i, j] * 0.90 + diff_upper, -0.92, 0.92)
        l_val = np.clip(corr_base[i, j] * 0.94 + diff_lower, -0.92, 0.92)
        if categories[i] == categories[j]:
            u_val = np.clip(abs(u_val) * 0.85 + 0.12, 0.25, 0.92)
            l_val = np.clip(abs(l_val) * 0.85 + 0.10, 0.22, 0.90)
        r_upper[i, j] = u_val
        r_lower[j, i] = l_val

np.fill_diagonal(r_upper, 1.0)
np.fill_diagonal(r_lower, 1.0)

# 显著性检验阈值
N_sample = 248
t_stat = np.abs(r_upper) * np.sqrt(N_sample - 2) / np.sqrt(1 - np.clip(r_upper**2, 0, 0.999))
sig_mask = t_stat > 2.58

# ==============================================================================
# 3. 画布与精细 GridSpec 结构（严格还原完整方阵 + 顶部/左侧双标注条 + 底部图例）
# ==============================================================================
fig = plt.figure(figsize=(16.5, 13.8), facecolor='#FFFFFF')

# 网格布局：
# 行0：顶部标注矩阵（列条带 + 垂直列标签）
# 行1：主相关矩阵（左侧双条带标注 + 主热图方阵）
# 行2：底部图例、色标与说明区
# 列0：行文字标签；列1：标注条 i；列2：标注条 ii；列3：主矩阵；列4：右侧图例留白区
gs = GridSpec(
    3, 5,
    figure=fig,
    height_ratios=[2.15, 6.2, 1.75],
    width_ratios=[1.05, 0.12, 0.12, 7.2, 2.15],
    wspace=0.04,
    hspace=0.04,
    left=0.06, right=0.96, top=0.95, bottom=0.04
)

# 顶部区域轴：列标注条 + 列标签
ax_top_notes_box = fig.add_subplot(gs[0, 0])   # 左上角 i / ii 标识
ax_top_cat_bar   = fig.add_subplot(gs[0, 3])   # 顶部类别色条（共享主图x范围）
ax_top_col_labels = fig.add_subplot(gs[0, 3])  # 顶部垂直列标签
ax_top_src_bar   = fig.add_subplot(gs[0, 2])   # 右上来源参考指示块

# 中部主矩阵区
ax_left_labels   = fig.add_subplot(gs[1, 0])   # 左侧水平行标签
ax_cat_bar       = fig.add_subplot(gs[1, 1])   # 左侧类别色条 i
ax_src_bar       = fig.add_subplot(gs[1, 2])   # 左侧来源色条 ii
ax_main          = fig.add_subplot(gs[1, 3])   # 主相关方阵

# 右侧与底部图例区
ax_right_legend  = fig.add_subplot(gs[0:2, 4]) # 右侧说明/对比信息区（保持留白与参考图右侧平衡）
ax_bottom_left   = fig.add_subplot(gs[2, 0:3]) # 底部图例：i类别、ii来源
ax_bottom_right  = fig.add_subplot(gs[2, 3])   # 底部色标：Spearman rho

ax_right_legend.axis('off')

# ==============================================================================
# 4. 绘制完整 20x20 主相关矩阵
# ==============================================================================
ax_main.set_facecolor('#FFFFFF')
norm = mcolors.Normalize(vmin=-1.0, vmax=1.0)

# 单元格网格底纹
for k in range(n_var + 1):
    ax_main.axhline(k - 0.5, color='#EFEFEF', lw=0.6, zorder=0)
    ax_main.axvline(k - 0.5, color='#EFEFEF', lw=0.6, zorder=0)

# 主对角线参考线（左上到右下）
ax_main.plot([-0.5, n_var - 0.5], [-0.5, n_var - 0.5], color='#D5D5D5', ls='--', lw=0.8, zorder=1)

for i in range(n_var):
    for j in range(n_var):
        y_pos = n_var - 1 - i
        x_pos = j

        if i == j:
            # 对角线：自相关 r = 1.0
            r_val = 1.0
            color = CMAP(norm(r_val))
            ax_main.scatter(
                x_pos, y_pos, s=190, color=color,
                edgecolor='#FFFFFF', linewidth=0.8, zorder=4
            )
        elif i < j:
            # 上三角：全网基准模型相关性
            r_val = r_upper[i, j]
            color = CMAP(norm(r_val))
            size = 90 + 185 * (abs(r_val) ** 1.1)
            edge_col = '#2B2B2B' if sig_mask[i, j] else '#FFFFFF'
            edge_lw = 0.75 if sig_mask[i, j] else 0.55
            ax_main.scatter(
                x_pos, y_pos, s=size, color=color,
                edgecolor=edge_col, linewidth=edge_lw, alpha=0.95, zorder=3
            )
        else:
            # 下三角：高峰时段现场诊断模型相关性
            r_val = r_lower[i, j]
            color = CMAP(norm(r_val))
            size = 90 + 185 * (abs(r_val) ** 1.1)
            ax_main.scatter(
                x_pos, y_pos, s=size, color=color,
                edgecolor='#FFFFFF', linewidth=0.65, alpha=0.95, zorder=3
            )
            if abs(r_val) >= 0.55:
                ax_main.scatter(
                    x_pos, y_pos, s=size * 0.18,
                    color='#222222', alpha=0.35, zorder=4
                )

ax_main.set_xlim(-0.55, n_var - 0.45)
ax_main.set_ylim(-0.55, n_var - 0.45)
ax_main.set_aspect('equal')
ax_main.set_xticks([])
ax_main.set_yticks([])
for spine in ax_main.spines.values():
    spine.set_visible(False)

# ==============================================================================
# 5. 顶部列标注色条与垂直列标签（与主矩阵列完全对齐）
# ==============================================================================
# 顶部类别色条
ax_top_cat_bar.set_xlim(-0.55, n_var - 0.45)
ax_top_cat_bar.set_ylim(0, 1)
ax_top_cat_bar.set_xticks([])
ax_top_cat_bar.set_yticks([])
for spine in ax_top_cat_bar.spines.values():
    spine.set_visible(False)

for j in range(n_var):
    rect = mpatches.Rectangle(
        (j - 0.5, 0.0), 1.0, 1.0,
        facecolor=cat_colors_map[categories[j]],
        edgecolor='#FFFFFF', linewidth=0.7
    )
    ax_top_cat_bar.add_patch(rect)

# 顶部列标签轴
ax_top_col_labels.set_xlim(-0.55, n_var - 0.45)
ax_top_col_labels.set_ylim(0, 1)
ax_top_col_labels.axis('off')

for j, var_name in enumerate(variables):
    ax_top_col_labels.text(
        j, 0.06, var_name,
        rotation=90, ha='center', va='bottom',
        fontsize=9.5, color='#222222', fontweight='medium'
    )

# 左上角 i / ii 轴标识和顶部来源色条示意
ax_top_notes_box.axis('off')
ax_top_notes_box.set_xlim(0, 1)
ax_top_notes_box.set_ylim(0, 1)
ax_top_notes_box.text(0.92, 0.25, 'i', ha='center', va='center', fontsize=10, color='#333333', fontweight='bold')
ax_top_notes_box.text(0.65, 0.25, 'ii', ha='center', va='center', fontsize=10, color='#333333', fontweight='bold')

ax_top_src_bar.axis('off')

# ==============================================================================
# 6. 左侧行标注色条与水平行标签（与主矩阵行完全对齐）
# ==============================================================================
ax_left_labels.set_xlim(0, 1)
ax_left_labels.set_ylim(-0.55, n_var - 0.45)
ax_left_labels.axis('off')

for i, var_name in enumerate(variables):
    y_pos = n_var - 1 - i
    ax_left_labels.text(
        0.94, y_pos, var_name,
        ha='right', va='center',
        fontsize=9.5, color='#222222', fontweight='medium'
    )

# 列1：类别条 i
ax_cat_bar.set_xlim(0, 1)
ax_cat_bar.set_ylim(-0.55, n_var - 0.45)
ax_cat_bar.set_xticks([])
ax_cat_bar.set_yticks([])
for spine in ax_cat_bar.spines.values():
    spine.set_visible(False)

for i in range(n_var):
    y_pos = n_var - 1 - i
    rect = mpatches.Rectangle(
        (0.0, y_pos - 0.5), 1.0, 1.0,
        facecolor=cat_colors_map[categories[i]],
        edgecolor='#FFFFFF', linewidth=0.7
    )
    ax_cat_bar.add_patch(rect)

# 列2：来源条 ii
ax_src_bar.set_xlim(0, 1)
ax_src_bar.set_ylim(-0.55, n_var - 0.45)
ax_src_bar.set_xticks([])
ax_src_bar.set_yticks([])
for spine in ax_src_bar.spines.values():
    spine.set_visible(False)

for i in range(n_var):
    y_pos = n_var - 1 - i
    rect = mpatches.Rectangle(
        (0.0, y_pos - 0.5), 1.0, 1.0,
        facecolor=src_colors_map[sources[i]],
        edgecolor='#FFFFFF', linewidth=0.7
    )
    ax_src_bar.add_patch(rect)

# ==============================================================================
# 7. 底部图例：i 类别、ii 来源、Spearman rho 色标
# ==============================================================================
# 左下：i 类别与 ii 来源
ax_bottom_left.axis('off')
ax_bottom_left.set_xlim(0, 1)
ax_bottom_left.set_ylim(0, 1)

# i 类别图例
ax_bottom_left.text(0.02, 0.78, 'i 类别', fontsize=10.5, color='#222222', fontweight='bold', va='center')
cat_order = ['预测', '环境', '调度', '诊断']
for idx, cname in enumerate(cat_order):
    x0 = 0.04 + idx * 0.10
    rect = mpatches.Rectangle((x0, 0.38), 0.028, 0.14, facecolor=cat_colors_map[cname], edgecolor='none')
    ax_bottom_left.add_patch(rect)
    ax_bottom_left.text(x0 + 0.036, 0.45, cname, fontsize=9.5, color='#222222', va='center', ha='left')

# ii 来源图例
ax_bottom_left.text(0.02, 0.16, 'ii 来源', fontsize=10.5, color='#222222', fontweight='bold', va='center')
src_order = ['路网中心', '气象局', '调度所', '车载传感']
for idx, sname in enumerate(src_order):
    x0 = 0.04 + idx * 0.13
    rect = mpatches.Rectangle((x0, -0.24), 0.032, 0.14, facecolor=src_colors_map[sname], edgecolor='none', clip_on=False)
    ax_bottom_left.add_patch(rect)
    ax_bottom_left.text(x0 + 0.040, -0.17, sname, fontsize=9.5, color='#222222', va='center', ha='left', clip_on=False)

# 右下：水平色标 Spearman rho
pos = ax_bottom_right.get_position()
cax = fig.add_axes([pos.x0 + 0.01, pos.y0 + 0.065, pos.width * 0.96, 0.022])
sm = plt.cm.ScalarMappable(cmap=CMAP, norm=norm)
sm.set_array([])
cb = fig.colorbar(sm, cax=cax, orientation='horizontal')
cb.set_ticks([-1.0, -0.5, 0.0, 0.5, 1.0])
cb.ax.set_xticklabels(['-1.0', '-0.5', '0.0', '0.5', '1.0'], fontsize=9.5, color='#222222')
cb.outline.set_edgecolor('#CCCCCC')
cb.outline.set_linewidth(0.7)
cb.ax.tick_params(length=3, width=0.7, color='#CCCCCC')
ax_bottom_right.axis('off')
ax_bottom_right.text(
    0.5, 0.78, 'Spearman ρ',
    ha='center', va='center', fontsize=10.5, color='#222222', fontweight='bold',
    transform=ax_bottom_right.transAxes
)
ax_bottom_right.text(
    0.5, 0.12, '上三角：全网基准模型  |  下三角：高峰实测诊断',
    ha='center', va='center', fontsize=8.8, color='#444444',
    transform=ax_bottom_right.transAxes
)

# 右侧辅助说明面板（保持画布版式平衡与出版级紧凑细节）
ax_right_legend.set_xlim(0, 1)
ax_right_legend.set_ylim(0, 1)
ax_right_legend.text(0.08, 0.95, '矩阵统计摘要', fontsize=10.5, color='#222222', fontweight='bold', va='top')
summary_lines = [
    '• 维度：20 × 20 成对相关方阵',
    '• 上三角：全网基准相关性 (|r|均值 = ' + f'{np.mean(np.abs(r_upper[np.triu_indices(n_var, 1)])):.2f})',
    '• 下三角：现场诊断相关性 (|r|均值 = ' + f'{np.mean(np.abs(r_lower[np.tril_indices(n_var, -1)])):.2f})',
    '• 对角实心圆：变量自相关 (r = 1.0)',
    '• 深色描边：达到 p < 0.01 显著性水平',
    '• 圆点面积与 |ρ| 呈正相关映射'
]
for idx, line in enumerate(summary_lines):
    ax_right_legend.text(0.08, 0.87 - idx * 0.055, line, fontsize=8.8, color='#444444', va='top', ha='left')

fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")