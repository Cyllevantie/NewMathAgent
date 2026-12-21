import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import MultipleLocator

# =============================================================================
# 1. 全局配置与字体回退
# =============================================================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'

np.random.seed(42)

# =============================================================================
# 2. 动态配色接口（带自包含回退）
# =============================================================================
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except Exception:
    PALETTE = {
        'red': '#C82829',
        'blue': '#1F5A92',
        'grid': '#F2F2F2',
        'text': '#1A1A1A',
    }
    CMAP = LinearSegmentedColormap.from_list(
        'harbor_diverging',
        [
            (0.00, '#2B5C9E'),
            (0.22, '#7CA3CE'),
            (0.45, '#D9E5F0'),
            (0.52, '#F9F8F5'),
            (0.62, '#F2C9B8'),
            (0.80, '#D46548'),
            (1.00, '#A31522'),
        ],
        N=256
    )

# =============================================================================
# 3. 原创科研数据合成：港口集装箱装卸效率与拥堵分布
# =============================================================================
# 20 种标准扰动工况代码（自下而上 A -> V，严格对应参考图纵轴20行）
condition_codes = [
    'A', 'R', 'N', 'D', 'C', 'Q', 'E', 'G', 'H', 'I',
    'L', 'K', 'M', 'F', 'P', 'S', 'T', 'W', 'Y', 'V'
]

# 24 个关键作业位点中文属性编号（对应参考图横轴24列）
site_labels = [
    'P32', 'E38', 'W42', 'T67', 'V76', 'C109',
    'E139', 'Q154', 'C164', 'L169', 'H181', 'W185',
    'W207', 'E234', 'L240', 'H255', 'C265', 'G281',
    'H297', 'H317', 'F318', 'V330', 'K338', 'S367'
]

n_rows = len(condition_codes)  # 20
n_cols = len(site_labels)      # 24

# 生成基础背景矩阵（浅色正态波动）
Z = np.random.normal(loc=0.02, scale=0.28, size=(n_rows, n_cols))

# 注入特征性作业位点拥堵能耗块（严格还原参考图高低能耗热点分布）
# 列 2 (W42): 上半部与中部强正能耗，底部偏负
Z[9:19, 2] = np.random.uniform(1.0, 2.35, size=10)
Z[0:5, 2] = np.random.uniform(-0.65, -0.15, size=5)
Z[16:19, 2] += 0.30

# 列 3 (T67): 顶部与下部局部负能耗
Z[0:6, 3] = np.random.uniform(-0.85, -0.35, size=6)

# 列 4 (V76): 整列显著负值（高效通畅/缓冲吸收）
Z[:, 4] = np.random.normal(loc=-0.78, scale=0.22, size=n_rows)
Z[10:19, 4] = np.random.uniform(-1.05, -0.55, size=9)

# 列 7 (E139): 温和正响应
Z[8:15, 7] = np.random.uniform(0.35, 0.85, size=7)

# 列 8 (Q154): 中下部深蓝低谷
Z[0:7, 8] = np.random.uniform(-1.15, -0.55, size=7)
Z[9:14, 8] = np.random.uniform(-0.45, 0.15, size=5)

# 列 10 (L169): 中部正峰值
Z[8:14, 10] = np.random.uniform(0.55, 1.15, size=6)

# 列 11 (H181): 下部负值
Z[3:9, 11] = np.random.uniform(-0.75, -0.35, size=6)

# 列 13 (E234): 全列极强深红拥堵带
Z[:, 13] = np.random.normal(loc=1.25, scale=0.48, size=n_rows)
Z[12:18, 13] = np.random.uniform(1.85, 2.80, size=6)
Z[0:4, 13] = np.random.uniform(-0.35, 0.25, size=4)

# 列 14 (L240): 顶部强负值
Z[10:19, 14] = np.random.uniform(-0.75, -0.25, size=9)

# 列 15 (H255): 上半部强正红带
Z[10:19, 15] = np.random.uniform(0.85, 2.25, size=9)
Z[0:8, 15] = np.random.uniform(-0.35, 0.25, size=8)

# 列 20 (F318): 局部温和负值
Z[5:11, 20] = np.random.uniform(-0.55, -0.15, size=6)

# 列 23 (S367): 顶部与底部极端深红拥堵，中间浅蓝/中性
Z[16:20, 23] = np.random.uniform(1.85, 2.85, size=4)
Z[0:1, 23] = np.random.uniform(1.45, 2.15, size=1)
Z[5:14, 23] = np.random.uniform(-0.35, 0.3, size=9)

# 微调若干零散高亮点以增强真实纹理
for r_idx, c_idx, val in [
    (17, 0, 1.45), (1, 3, 0.95), (16, 3, 1.25),
    (4, 1, 0.75), (15, 1, -0.65), (11, 12, -0.75),
    (13, 14, 0.85), (8, 17, 0.65), (9, 18, 0.75),
    (11, 19, -0.55), (13, 19, 0.45), (4, 21, 0.65),
    (12, 22, 0.55), (6, 16, -0.65), (15, 18, 0.95)
]:
    Z[r_idx, c_idx] = val

Z = np.clip(Z, -1.45, 2.85)

# 各作业位点平均扰动能耗折线（红线：峰值负荷；蓝虚线：缓冲余量/负向波动）
# 严格保证零点基准线精准对齐 0 刻度
y_red = np.array([
    -0.05, 0.08, 1.86, 0.10, -0.42, 0.18,
     0.02, 0.08, -0.15, 0.96, -0.05, 0.12,
     0.04, 1.82, -0.25, 1.02, 0.08, -0.18,
     0.26, -0.08, 0.12, 0.02, 0.16, 1.24
])
y_blue = np.array([
    -0.08, 0.02, -0.54, -0.12, -0.52, 0.05,
    -0.16, -0.08, -0.58, 0.04, 0.02, -0.12,
    -0.58, 0.06, -0.22, 0.04, -0.38, -0.12,
    -0.08, -0.06, -0.25, -0.08, -0.12, -0.18
])

# =============================================================================
# 4. 画布与主图坐标系创建
# =============================================================================
fig = plt.figure(figsize=(15.2, 7.2), dpi=200)

# 显式配置主图、顶部色标与右侧垂直色标位置，确保充足边距与外置安全区零重叠
ax = fig.add_axes([0.075, 0.175, 0.800, 0.680])
cax_top = fig.add_axes([0.205, 0.905, 0.540, 0.026])
cax_right = fig.add_axes([0.905, 0.175, 0.018, 0.680])

# =============================================================================
# 5. 绘制矢量热图（20x24，使用 pcolormesh）
# =============================================================================
X_edges = np.arange(n_cols + 1) - 0.5
Y_edges = np.arange(n_rows + 1) - 0.5

vmin, vmax = -1.45, 2.85
mesh = ax.pcolormesh(
    X_edges, Y_edges, Z,
    cmap=CMAP, vmin=vmin, vmax=vmax,
    edgecolors='#FFFFFF', linewidth=0.45,
    antialiased=True, shading='flat', zorder=1
)

ax.set_xlim(-0.5, n_cols - 0.5)
ax.set_ylim(-0.5, n_rows - 0.5)

# =============================================================================
# 6. 坐标轴标签与刻度
# =============================================================================
ax.set_xticks(np.arange(n_cols))
ax.set_xticklabels(site_labels, rotation=90, fontsize=9.5, color='#1A1A1A')
ax.set_yticks(np.arange(n_rows))
ax.set_yticklabels(condition_codes, fontsize=9.5, color='#1A1A1A')
ax.tick_params(axis='both', which='both', length=3.5, width=0.8, color='#444444', pad=4)

ax.set_xlabel('突变位点', fontsize=11.5, labelpad=10, color='#1A1A1A')
ax.set_ylabel('突变后残基', fontsize=11.5, labelpad=8, color='#1A1A1A')

# 边框细节：保留左/下轴线，上/右边框由双轴与色标协同承载
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['left'].set_linewidth(0.9)
ax.spines['left'].set_color('#333333')
ax.spines['bottom'].set_linewidth(0.9)
ax.spines['bottom'].set_color('#333333')

# =============================================================================
# 7. 折线叠加与右侧双轴映射
#    映射关系：右轴 y_r = 0.0 精准对应热图内部 y_h = 7.325
#    斜率 k = 5.0，使刻度范围 [-1.0, 2.0] 与热图 20 行严格匹配且中心线回零
# =============================================================================
y_zero_h = 7.325
scale_k = 5.0

x_line = np.arange(n_cols)
y_red_h = y_zero_h + scale_k * y_red
y_blue_h = y_zero_h + scale_k * y_blue

# 水平零基线虚线（精准对齐右轴 0.0 刻度）
ax.axhline(y_zero_h, color='#222222', linestyle='--', linewidth=1.05, zorder=3)

# 绘制红/蓝折线与数据标记点
ax.plot(
    x_line, y_red_h,
    color='#B2182B', linewidth=1.25, linestyle='-',
    marker='o', markersize=2.6, markerfacecolor='#B2182B',
    markeredgecolor='#B2182B', markeredgewidth=0.4,
    zorder=5
)
ax.plot(
    x_line, y_blue_h,
    color='#1F4E79', linewidth=1.05, linestyle='--',
    marker='o', markersize=2.4, markerfacecolor='#1F4E79',
    markeredgecolor='#1F4E79', markeredgewidth=0.4,
    zorder=4
)

# 构建右侧双轴以显示对应能耗刻度
ax_r = ax.twinx()
ax_r.set_ylim(
    ((-0.5) - y_zero_h) / scale_k,
    ((n_rows - 0.5) - y_zero_h) / scale_k
)
ax_r.yaxis.set_major_locator(MultipleLocator(0.5))
ax_r.set_yticks([-1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0])
ax_r.set_yticklabels(['-1.0', '-0.5', '0.0', '0.5', '1.0', '1.5', '2.0'], fontsize=9.5, color='#1A1A1A')
ax_r.set_ylabel('位点平均能耗 (kcal/mol)', fontsize=11.5, labelpad=10, color='#1A1A1A')
ax_r.tick_params(axis='y', which='both', length=3.5, width=0.8, color='#444444', pad=4)

ax_r.spines['top'].set_visible(False)
ax_r.spines['left'].set_visible(False)
ax_r.spines['bottom'].set_visible(False)
ax_r.spines['right'].set_linewidth(0.9)
ax_r.spines['right'].set_color('#333333')

# =============================================================================
# 8. 顶部水平颜色条与右侧垂直色标条
# =============================================================================
ticks_cb_top = [-1, 0, 1, 2, 3]
cb_top = fig.colorbar(
    mesh, cax=cax_top,
    orientation='horizontal',
    ticks=ticks_cb_top
)
cb_top.outline.set_linewidth(0.8)
cb_top.outline.set_edgecolor('#333333')
cb_top.ax.tick_params(labelsize=9.5, length=3.0, width=0.8, color='#444444', pad=3)
cb_top.ax.set_title('饱和突变量能 (kcal/mol)', fontsize=11.5, pad=8, color='#1A1A1A')

# 右侧垂直色标条（严格复现参考图右侧双色标结构）
cb_right = fig.colorbar(
    mesh, cax=cax_right,
    orientation='vertical',
    ticks=ticks_cb_top
)
cb_right.outline.set_linewidth(0.8)
cb_right.outline.set_edgecolor('#333333')
cb_right.ax.tick_params(labelsize=9.5, length=3.0, width=0.8, color='#444444', pad=4)

# =============================================================================
# 9. 输出保存
# =============================================================================
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)