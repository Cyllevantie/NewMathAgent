import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle, FancyBboxPatch
from matplotlib.lines import Line2D

# 引入原生动态配色接口
from core.figures.plot_utils import get_palette, get_colormap

# 固定随机种子以保证完全可复现
np.random.seed(42)

# 获取动态配色与色图
PALETTE = get_palette('auto')
CMAP = get_colormap()

# 全局中文字体与出版级纯净样式配置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'

# ==========================================
# 100% 原创数据：公共卫生传播干预政策效应分析
# 格式: (干预措施, 例数, (均值, SD), β, (CI_low, CI_high), padj_str, tier)
# 共 16 行，分为 3 个效应层级区块 (6 + 5 + 5)
# ==========================================
data = [
    # 区块 1：高传播强度与定向干预 (较高)
    ("高危社区定向推送", 24, (1.62, 1.48), 1.25, (0.75, 1.75), "<0.0001", "high"),
    ("基层医护短讯提醒", 7, (1.05, 1.46), 1.13, (0.32, 1.95), "0.023", "high"),
    ("电视公益广告轮播", 12, (1.04, 0.60), 1.09, (0.52, 1.66), "0.001", "high"),
    ("社区网格员入户宣讲", 79, (0.66, 1.25), 0.74, (0.50, 0.98), "<0.0001", "high"),
    ("移动端风险弹窗提示", 34, (0.55, 1.81), 0.69, (0.32, 1.06), "0.002", "high"),
    ("接种点交通补贴通知", 9, (0.65, 1.23), 0.68, (0.01, 1.34), "0.099", "high"),
    # 区块 2：中强度行为助推与环境干预 (中等)
    ("公共场所口罩派发", 38, (0.24, 1.25), 0.49, (0.15, 0.84), "0.021", "mid"),
    ("学校健康同伴教育", 19, (0.60, 1.53), 0.47, (0.00, 0.94), "0.099", "mid"),
    ("药房购药同步宣教", 4, (0.28, 2.22), 0.40, (-0.60, 1.39), "0.506", "mid"),
    ("社区营养标签公示", 13, (0.57, 1.33), 0.37, (-0.19, 0.92), "0.327", "mid"),
    ("公众号科普推文", 107, (0.25, 0.82), 0.30, (0.06, 0.53), "0.040", "mid"),
    # 区块 3：常规告知与弱效应/负效应干预 (较低)
    ("政务网站常规公告", 62, (0.40, 0.93), 0.24, (0.04, 0.44), "0.051", "low"),
    ("候诊区海报展示", 306, (0.00, 1.49), 0.22, (0.05, 0.40), "0.040", "low"),
    ("电话热线被动咨询", 82, (-0.15, 0.78), 0.18, (-0.01, 0.38), "0.115", "low"),
    ("纯文字手册发放", 28, (-0.11, 1.10), 0.17, (-0.10, 0.44), "0.327", "low"),
    ("无差别群发通知", 43, (-0.59, 1.62), 0.07, (-0.09, 0.23), "0.489", "low"),
]

n_rows = len(data)
assert n_rows == 16, "行数须严格为 16 行"

# 配色提取与层级颜色定义
c_high = PALETTE[1] if len(PALETTE) > 1 else '#D9773A'
c_mid = PALETTE[0] if len(PALETTE) > 0 else '#4B8BBE'
c_low = PALETTE[2] if len(PALETTE) > 2 else '#3B5B7A'

# 针对森林图正值延伸与分层着色
bg_low = '#F0F6FA'
bg_mid = '#DFF0F8'
bg_high = '#FCECE2'

pts_colors = {
    'high': c_high,
    'mid': c_mid,
    'low': c_low
}
bar_colors = {
    'high': mcolors.to_rgba(c_high, alpha=0.85),
    'mid': mcolors.to_rgba(c_mid, alpha=0.65),
    'low': mcolors.to_rgba(c_low, alpha=0.65)
}

# ==========================================
# 画布与精确 6 列布局规划 (Figure-fraction)
# ==========================================
fig = plt.figure(figsize=(15.5, 9.2), facecolor='#FFFFFF')

left_margin = 0.045
right_margin = 0.025
bottom_margin = 0.085
top_margin = 0.90

usable_w = 1.0 - left_margin - right_margin
gap = 0.012
n_gaps = 5
net_w = usable_w - gap * n_gaps

# 列宽比例: 指标名 | 例数 | 均值(SD) | 森林图 | β(95% CI) | padj
col_ratios = [2.25, 0.68, 1.28, 3.25, 1.55, 0.82]
total_ratio = sum(col_ratios)
col_widths = [net_w * r / total_ratio for r in col_ratios]

col_x = []
curr_x = left_margin
for w in col_widths:
    col_x.append(curr_x)
    curr_x += w + gap

ax_height = top_margin - bottom_margin

# 创建 6 个精准对齐的子轴
axes = []
for x_pos, w in zip(col_x, col_widths):
    ax = fig.add_axes([x_pos, bottom_margin, w, ax_height], facecolor='#FFFFFF')
    ax.set_yticks([])
    ax.set_xticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    axes.append(ax)

ax_name, ax_n, ax_mean, ax_forest, ax_beta, ax_padj = axes

# 统一 y 轴数据坐标: 行索引 0..15 自上而下排列; 顶部预留给表头和区间标签
y_top_limit = -1.45
y_bot_limit = n_rows - 0.35

for ax in [ax_name, ax_n, ax_mean, ax_beta, ax_padj]:
    ax.set_xlim(0, 1)
    ax.set_ylim(y_bot_limit, y_top_limit)

# 森林图使用真实 β 值作为 x 轴坐标，保留左右充足边距防止文字重叠
x_min, x_max = -0.75, 1.95
ax_forest.set_xlim(x_min, x_max)
ax_forest.set_ylim(y_bot_limit, y_top_limit)

# ==========================================
# 森林图背景分层色块 (较低 | 中等 | 较高)
# ==========================================
# 背景阈值划分：x < 0.225 为较低，0.225 <= x < 0.65 为中等，x >= 0.65 为较高
ax_forest.axvspan(x_min, 0.225, color=bg_low, alpha=1.0, zorder=0)
ax_forest.axvspan(0.225, 0.65, color=bg_mid, alpha=1.0, zorder=0)
ax_forest.axvspan(0.65, x_max, color=bg_high, alpha=1.0, zorder=0)

# 垂直分割虚线与零效应参考线
ax_forest.axvline(0.0, color='#222222', linestyle='-', linewidth=1.0, alpha=0.85, zorder=1)
ax_forest.axvline(0.225, color='#7A8B99', linestyle='--', linewidth=1.0, alpha=0.85, zorder=1)
ax_forest.axvline(0.65, color='#7A8B99', linestyle='--', linewidth=1.0, alpha=0.85, zorder=1)

# 区块间水平分割虚线
ax_forest.axhline(5.5, color='#555555', linestyle=':', linewidth=1.1, alpha=0.8, zorder=1)
ax_forest.axhline(10.5, color='#555555', linestyle=':', linewidth=1.1, alpha=0.8, zorder=1)

# 也同步在左右文字区画极淡的水平分隔线，增强表格可读性
for ax_txt in [ax_name, ax_n, ax_mean, ax_beta, ax_padj]:
    ax_txt.axhline(5.5, color='#666666', linestyle=':', linewidth=0.9, alpha=0.55, zorder=1)
    ax_txt.axhline(10.5, color='#666666', linestyle=':', linewidth=0.9, alpha=0.55, zorder=1)

# 森林图顶部区间文字标签
ax_forest.text(-0.25, -0.82, "较低", fontsize=10.5, ha='center', va='center', color='#3B5B7A', fontweight='bold')
ax_forest.text(0.44, -0.82, "中等", fontsize=10.5, ha='center', va='center', color='#34688A', fontweight='bold')
ax_forest.text(0.88, -0.82, "较高", fontsize=10.5, ha='center', va='center', color='#B85D2B', fontweight='bold')

# ==========================================
# 绘制表头 (y = -0.95)
# ==========================================
header_y = -0.95

ax_name.text(0.01, header_y, "公共卫生干预策略", fontsize=11.5, fontweight='bold',
             ha='left', va='center', color='#111111')
ax_n.text(0.50, header_y, "例数", fontsize=11.5, fontweight='bold',
          ha='center', va='center', color='#111111')
ax_mean.text(0.50, header_y, "均值 (SD)", fontsize=11.5, fontweight='bold',
             ha='center', va='center', color='#111111')
ax_beta.text(0.50, header_y, "β (95% CI)", fontsize=11.5, fontweight='bold',
             ha='center', va='center', color='#111111')
ax_padj.text(0.50, header_y, "padj", fontsize=11.5, fontweight='bold',
             ha='center', va='center', color='#111111')

# ==========================================
# 逐行绘制左侧表格、森林图主体及右侧统计文本
# ==========================================
for i, (name, n_val, (mean_val, sd_val), beta_val, (ci_l, ci_u), padj_str, tier) in enumerate(data):
    y = float(i)
    
    # 1. 干预策略名称
    ax_name.text(0.01, y, name, fontsize=10.5, ha='left', va='center', color='#1A202C')
    
    # 2. 样本量
    ax_n.text(0.50, y, f"{n_val}", fontsize=10.5, ha='center', va='center', color='#1A202C')
    
    # 3. 均值 (SD)
    mean_str = f"{mean_val:.2f} ({sd_val:.2f})"
    ax_mean.text(0.50, y, mean_str, fontsize=10.5, ha='center', va='center', color='#1A202C')
    
    # 4. 森林图主体 (误差棒、区间方块/圆点、点估计方块)
    # 误差棒 (95% CI)
    ax_forest.plot([ci_l, ci_u], [y, y], color='#2D3748', linewidth=1.35, zorder=3)
    # 两端小帽
    cap_h = 0.16
    ax_forest.plot([ci_l, ci_l], [y - cap_h, y + cap_h], color='#2D3748', linewidth=1.2, zorder=3)
    ax_forest.plot([ci_u, ci_u], [y - cap_h, y + cap_h], color='#2D3748', linewidth=1.2, zorder=3)
    
    # 区间内量级条块 (从 0 到 β_val 的浅色/实色半透明矩形条)
    bar_w = beta_val
    if abs(bar_w) > 1e-4:
        rect = Rectangle(
            (min(0.0, bar_w), y - 0.24),
            abs(bar_w), 0.48,
            facecolor=bar_colors[tier],
            edgecolor='none',
            alpha=0.38 if tier != 'low' else 0.32,
            zorder=2
        )
        ax_forest.add_patch(rect)
    
    # 点估计标记 (实心圆点 + 深色轮廓)
    ax_forest.scatter(
        [beta_val], [y],
        s=44,
        facecolor=pts_colors[tier] if tier != 'low' else '#6B7C93',
        edgecolor='#1A202C',
        linewidth=0.85,
        zorder=4
    )
    
    # 5. β (95% CI) 文本列
    beta_str = f"{beta_val:.2f} ({ci_l:.2f}, {ci_u:.2f})"
    ax_beta.text(0.50, y, beta_str, fontsize=10.3, ha='center', va='center', color='#1A202C')
    
    # 6. padj 文本列
    ax_padj.text(0.50, y, padj_str, fontsize=10.3, ha='center', va='center', color='#1A202C')

# ==========================================
# 森林图坐标轴、刻度与边框配置
# ==========================================
ax_forest.spines['left'].set_visible(False)
ax_forest.spines['right'].set_visible(False)
ax_forest.spines['top'].set_visible(False)
ax_forest.spines['bottom'].set_visible(True)
ax_forest.spines['bottom'].set_color('#333333')
ax_forest.spines['bottom'].set_linewidth(1.1)

xticks = [-0.5, 0.0, 0.5, 1.0, 1.5]
ax_forest.set_xticks(xticks)
ax_forest.set_xticklabels([f"{t:.1f}" for t in xticks], fontsize=10.0, color='#222222')
ax_forest.tick_params(axis='x', length=4, width=1.0, pad=5, colors='#222222')

# x 轴标签 β
ax_forest.set_xlabel("β", fontsize=12.0, fontweight='bold', color='#111111', labelpad=8)

# ==========================================
# 底部轻量注释与画布输出
# ==========================================
fig.text(left_margin, 0.025, "注：β 表示政策干预相对于基线标准的效应量（95% 置信区间）；背景色带按效应强度划分为较低、中等与较高。",
         fontsize=9.2, color='#555555', ha='left', va='center')

fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")