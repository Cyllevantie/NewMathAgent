import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from scipy.stats import gaussian_kde

# 引入原生动态配色接口
from core.figures.plot_utils import get_palette, get_colormap

# 全局字体与出版级配置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# 获取动态色板与色标
PALETTE = get_palette('auto')
CMAP = get_colormap()

# 固定随机种子确保完全可复现
np.random.seed(42)

# ==========================================
# 1. 100% 原创合成数据：公共卫生传播干预政策效应
# ==========================================
# 对照组（上）：基准传播知识指数分布
n_ctrl = 1800
ctrl_x = np.concatenate([
    np.random.normal(loc=49.0, scale=8.2, size=int(n_ctrl * 0.78)),
    np.random.normal(loc=58.5, scale=6.5, size=int(n_ctrl * 0.22))
])
ctrl_x = np.clip(ctrl_x, 24, 86)

# 处理组（下）：政策干预后呈现双峰右移分布
n_trt = 1800
trt_x = np.concatenate([
    np.random.normal(loc=51.5, scale=7.8, size=int(n_trt * 0.55)),
    np.random.normal(loc=67.2, scale=5.2, size=int(n_trt * 0.45))
])
trt_x = np.clip(trt_x, 26, 88)

# 计算 10 个关键分位点（10% ~ 100% 分位）
quantiles = np.linspace(0.10, 1.00, 10)
q_ctrl = np.quantile(ctrl_x, quantiles)
q_trt = np.quantile(trt_x, quantiles)

# 定义分位数差异显著性（前3个灰显不显著，后7个黑显显著）
sig_flags = [False, False, False, True, True, True, True, True, True, True]

# ==========================================
# 2. 画布与坐标轴结构
# ==========================================
fig, ax = plt.subplots(figsize=(10.5, 5.8), dpi=200)
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')

# 密度曲线计算（共用平滑网格）
grid = np.linspace(20, 90, 600)
kde_ctrl = gaussian_kde(ctrl_x, bw_method=0.22)(grid)
kde_trt = gaussian_kde(trt_x, bw_method=0.22)(grid)

# 归一化密度峰值高度，控制上下脊线间距
kde_ctrl = kde_ctrl / kde_ctrl.max() * 0.95
kde_trt = kde_trt / kde_trt.max() * 0.95

y_baseline_top = 0.0
y_baseline_bot = 0.0

# 配色取自 PALETTE[0..5]
color_ctrl = PALETTE[0] if len(PALETTE) > 0 else '#89B8D6'
color_trt = PALETTE[1] if len(PALETTE) > 1 else '#F3CF78'

# 为确保高对比度与参考图高级柔和视觉，适度融合浅蓝与暖黄基调
from matplotlib.colors import to_rgba
fill_ctrl_core = to_rgba(color_ctrl, 0.55)
fill_trt_core = to_rgba(color_trt, 0.55)
rug_ctrl_color = to_rgba(color_ctrl, 0.65)
rug_trt_color = to_rgba(color_trt, 0.75)

# ==========================================
# 3. 绘制镜像核密度曲线与山脊填充
# ==========================================
# 对照组密度（向上隆起）
ax.fill_between(
    grid, y_baseline_top, y_baseline_top + kde_ctrl,
    color=fill_ctrl_core, edgecolor='none', alpha=0.85, zorder=2
)
ax.plot(
    grid, y_baseline_top + kde_ctrl,
    color=to_rgba(color_ctrl, 0.7), lw=1.0, zorder=3
)

# 处理组密度（向下镜像隆起）
ax.fill_between(
    grid, y_baseline_bot, y_baseline_bot - kde_trt,
    color=fill_trt_core, edgecolor='none', alpha=0.85, zorder=2
)
ax.plot(
    grid, y_baseline_bot - kde_trt,
    color=to_rgba(color_trt, 0.85), lw=1.0, zorder=3
)

# ==========================================
# 4. 绘制边际地毯线 (Rug Plot)
# ==========================================
# 随机抽样约 130 个观测值显示地毯线，保持疏密真实且不糊成色块
rug_ctrl_sub = np.random.choice(ctrl_x, size=135, replace=False)
rug_trt_sub = np.random.choice(trt_x, size=135, replace=False)

y_rug_ctrl_base = -0.10
rug_ctrl_len = np.random.uniform(0.07, 0.13, size=len(rug_ctrl_sub))
for x_val, length in zip(rug_ctrl_sub, rug_ctrl_len):
    ax.plot([x_val, x_val], [y_rug_ctrl_base, y_rug_ctrl_base - length],
            color=rug_ctrl_color, lw=0.8, alpha=0.75, zorder=2.5)

y_rug_trt_base = -0.36
rug_trt_len = np.random.uniform(0.07, 0.13, size=len(rug_trt_sub))
for x_val, length in zip(rug_trt_sub, rug_trt_len):
    ax.plot([x_val, x_val], [y_rug_trt_base, y_rug_trt_base + length],
            color=rug_trt_color, lw=0.8, alpha=0.80, zorder=2.5)

# ==========================================
# 5. 绘制分位数锚点与跨组连线
# ==========================================
y_q_top = -0.15   # 对照组分位数节点高度
y_q_bot = -0.50   # 处理组分位数节点高度

for i in range(len(quantiles)):
    x1 = q_ctrl[i]
    x2 = q_trt[i]
    is_sig = sig_flags[i]

    if is_sig:
        line_color = '#1A1A1A'
        line_lw = 1.25
        marker_face_top = '#1A1A1A'
        marker_face_bot = '#1A1A1A'
        marker_edge = '#1A1A1A'
        z_order = 5
    else:
        line_color = '#B0B5BA'
        line_lw = 1.15
        marker_face_top = '#B0B5BA'
        marker_face_bot = '#B0B5BA'
        marker_edge = '#B0B5BA'
        z_order = 4

    # 绘制分位数连线
    ax.plot(
        [x1, x2], [y_q_top, y_q_bot],
        color=line_color, lw=line_lw, zorder=z_order
    )

    # 绘制顶部与底部节点
    ax.scatter(
        [x1], [y_q_top],
        s=34, facecolor=marker_face_top, edgecolor=marker_edge,
        linewidth=0.8, zorder=z_order + 1
    )
    ax.scatter(
        [x2], [y_q_bot],
        s=34, facecolor=marker_face_bot, edgecolor=marker_edge,
        linewidth=0.8, zorder=z_order + 1
    )

# ==========================================
# 6. 坐标轴刻度、标签与出版级样式
# ==========================================
ax.set_xlim(20, 90)
ax.set_ylim(-1.08, 1.15)

# 仅保留底部 X 轴线与刻度
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['left'].set_visible(False)
ax.spines['bottom'].set_color('#666666')
ax.spines['bottom'].set_linewidth(1.0)

ax.set_yticks([])
xticks = np.arange(20, 91, 10)
ax.set_xticks(xticks)
ax.set_xticklabels(xticks, fontsize=11.5, color='#333333', fontfamily='DejaVu Sans')
ax.tick_params(axis='x', length=4, width=1.0, color='#666666', pad=6)

ax.set_xlabel('指标值 (单位)', fontsize=13.5, color='#1A1A1A', labelpad=10, fontweight='medium')

# ==========================================
# 7. 顶部安全区图例（零重叠、无裁切）
# ==========================================
legend_handles = [
    Patch(facecolor=fill_ctrl_core, edgecolor='none', label='对照组（上）'),
    Patch(facecolor=fill_trt_core, edgecolor='none', label='处理组（下）'),
    Line2D([0], [0], color='#1A1A1A', lw=1.25, marker='o', markersize=5.5,
           markerfacecolor='#1A1A1A', markeredgecolor='#1A1A1A', label='分位数差显著'),
    Line2D([0], [0], color='#B0B5BA', lw=1.15, marker='o', markersize=5.5,
           markerfacecolor='#B0B5BA', markeredgecolor='#889098', label='不显著')
]

leg = ax.legend(
    handles=legend_handles,
    loc='upper center',
    bbox_to_anchor=(0.5, 1.13),
    ncol=4,
    frameon=False,
    fontsize=11.5,
    handlelength=1.8,
    handleheight=0.9,
    columnspacing=2.0,
    handletextpad=0.6
)

# 调整边距并保存
plt.subplots_adjust(left=0.05, right=0.97, top=0.88, bottom=0.16)
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()