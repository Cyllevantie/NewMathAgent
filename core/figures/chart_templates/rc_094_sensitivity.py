import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import to_rgba
from core.figures.plot_utils import get_palette, get_colormap

# ==========================================
# 1. 全局配置与原创配色接口
# ==========================================
np.random.seed(42)
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

PALETTE = get_palette('auto')
CMAP = get_colormap()

# 离散分组主色严格取自 PALETTE[0..5]
COLOR_HIGH = to_rgba(PALETTE[0], 0.78)   # 高值主色（柔和冷蓝系）
COLOR_LOW = to_rgba(PALETTE[1], 0.78)    # 低值主色（柔和暖橙系）
EDGE_BAR = '#3B3B3B'
TEXT_DARK = '#1A1A1A'
GUIDE_ZERO = '#2E2E2E'
DIVIDER_COLOR = '#6F6F6F'

# ==========================================
# 2. 原创科研数据：异质车队配送成本与时效灵敏度
# ==========================================
# 结构: (分组索引, 参数名, 高值%, 高值SE, 低值%, 低值SE, P值文本)
data = [
    (0, '需求波动率 σ_d',    +15.9, 1.5, -12.0, 1.8, '<0.001'),
    (0, '硬时窗比例 W_t',     +6.8, 1.2,  -9.1, 1.5, '<0.001'),
    (1, '车队异质系数 H_f',   +5.3, 0.8,  -6.7, 1.0, '<0.001'),
    (1, '补能等待时间 τ_c',   +4.4, 0.9,  -5.9, 0.7, '<0.001'),
    (2, '路网拥堵指数 C_i',   -3.0, 0.9,  +3.5, 1.0, '<0.001'),
    (2, '司机行为离散 δ_s',   +1.7, 0.5,  -1.8, 0.9, '<0.001'),
]

groups_info = [
    {'name': '高敏感', 'y_min': 3.42, 'y_max': 5.58, 'bg': '#555555', 'fg': '#FFFFFF'},
    {'name': '中敏感', 'y_min': 1.18, 'y_max': 3.32, 'bg': '#8C8C8C', 'fg': '#FFFFFF'},
    {'name': '低敏感', 'y_min': -1.08, 'y_max': 1.06, 'bg': '#C8C8C8', 'fg': '#222222'},
]

# 行纵坐标（分组间留出自然间距）
y_coords = [4.95, 4.05, 2.72, 1.82, 0.48, -0.42]
y_dividers = [3.37, 1.12]
y_lim = (-1.18, 5.82)

# ==========================================
# 3. 画布与三栏 GridSpec 布局
# ==========================================
fig = plt.figure(figsize=(9.8, 4.5), facecolor='#FFFFFF', dpi=200)
gs = fig.add_gridspec(
    1, 3,
    width_ratios=[0.21, 0.46, 0.33],
    wspace=0.0,
    left=0.015, right=0.985,
    top=0.85, bottom=0.16
)

ax_left = fig.add_subplot(gs[0, 0])
ax_bar = fig.add_subplot(gs[0, 1])
ax_table = fig.add_subplot(gs[0, 2])

# ==========================================
# 4. 左侧面板：分组色条 + 参数名
# ==========================================
ax_left.set_xlim(0.0, 1.0)
ax_left.set_ylim(*y_lim)
ax_left.axis('off')

# 顶栏标题
ax_left.text(
    0.23, 5.64, '参数',
    ha='left', va='bottom', fontsize=10.5, fontweight='bold', color=TEXT_DARK
)

# 绘制三组垂直色条与竖排标签
for g in groups_info:
    rect = patches.Rectangle(
        (0.0, g['y_min']), 0.155, g['y_max'] - g['y_min'],
        facecolor=g['bg'], edgecolor='none', zorder=2
    )
    ax_left.add_patch(rect)
    y_mid = 0.5 * (g['y_min'] + g['y_max'])
    ax_left.text(
        0.0775, y_mid, g['name'],
        ha='center', va='center', rotation=90,
        fontsize=9.8, fontweight='bold', color=g['fg'], zorder=3
    )

# 绘制参数名称
for y, row in zip(y_coords, data):
    param_name = row[1]
    ax_left.text(
        0.23, y, param_name,
        ha='left', va='center', fontsize=10.2, color=TEXT_DARK, zorder=4
    )

# ==========================================
# 5. 中央面板：双向龙卷风条形图 + 误差棒
# ==========================================
ax_bar.set_xlim(-17.8, 17.8)
ax_bar.set_ylim(*y_lim)

# 零值垂直基线
ax_bar.axvline(0.0, color=GUIDE_ZERO, linewidth=1.15, zorder=3)

# 顶部方向图例（高值 / 低值）
ax_bar.text(
    -1.8, 5.58, '← 低值',
    ha='right', va='bottom', fontsize=10.2, fontweight='bold',
    color=COLOR_LOW, zorder=5
)
ax_bar.text(
    1.8, 5.58, '高值 →',
    ha='left', va='bottom', fontsize=10.2, fontweight='bold',
    color=COLOR_HIGH, zorder=5
)

# 绘制双向条形与误差棒
bar_height = 0.34
for y, row in zip(y_coords, data):
    _, _, h_val, h_se, l_val, l_se, _ = row

    # 高值条（按正负方向自0展开）
    ax_bar.barh(
        y, h_val, height=bar_height, left=0.0,
        color=COLOR_HIGH, edgecolor=EDGE_BAR, linewidth=0.65,
        zorder=2
    )
    # 低值条（按正负方向自0展开）
    ax_bar.barh(
        y, l_val, height=bar_height, left=0.0,
        color=COLOR_LOW, edgecolor=EDGE_BAR, linewidth=0.65,
        zorder=2
    )

    # 水平误差棒（高值）
    ax_bar.errorbar(
        h_val, y, xerr=h_se, fmt='none',
        ecolor='#1F1F1F', elinewidth=1.15, capsize=2.6, capthick=0.9,
        zorder=5
    )
    # 水平误差棒（低值）
    ax_bar.errorbar(
        l_val, y, xerr=l_se, fmt='none',
        ecolor='#1F1F1F', elinewidth=1.15, capsize=2.6, capthick=0.9,
        zorder=5
    )

# 分组水平虚线分隔
for yd in y_dividers:
    ax_bar.axhline(
        yd, color=DIVIDER_COLOR, linestyle='--', linewidth=0.85,
        zorder=6, clip_on=False
    )

# 坐标轴样式（纯净出版风：仅保留底部轴线和刻度）
ax_bar.set_yticks([])
ax_bar.set_xticks([-15, -10, -5, 0, 5, 10, 15])
ax_bar.tick_params(
    axis='x', labelsize=9.2, colors='#222222',
    length=3.5, width=0.8, pad=4
)
ax_bar.set_xlabel('目标函数变化 (%)', fontsize=10.5, labelpad=7, color=TEXT_DARK)

for side in ['top', 'right', 'left']:
    ax_bar.spines[side].set_visible(False)
ax_bar.spines['bottom'].set_color('#444444')
ax_bar.spines['bottom'].set_linewidth(0.9)

# ==========================================
# 6. 右侧面板：三列整齐统计表
# ==========================================
ax_table.set_xlim(0.0, 1.0)
ax_table.set_ylim(*y_lim)
ax_table.axis('off')

col_x_high = 0.21
col_x_low = 0.52
col_x_p = 0.84

# 表头
ax_table.text(
    col_x_high, 5.64, '高值 (%)',
    ha='center', va='bottom', fontsize=10.5, fontweight='bold', color=TEXT_DARK
)
ax_table.text(
    col_x_low, 5.64, '低值 (%)',
    ha='center', va='bottom', fontsize=10.5, fontweight='bold', color=TEXT_DARK
)
ax_table.text(
    col_x_p, 5.64, 'P',
    ha='center', va='bottom', fontsize=10.5, fontweight='bold', color=TEXT_DARK
)

# 逐行填入统计值与P值
for y, row in zip(y_coords, data):
    _, _, h_val, h_se, l_val, l_se, p_txt = row
    high_str = f"{h_val:+.1f} ({h_se:.1f})"
    low_str = f"{l_val:+.1f} ({l_se:.1f})"

    ax_table.text(
        col_x_high, y, high_str,
        ha='center', va='center', fontsize=9.8, color=TEXT_DARK
    )
    ax_table.text(
        col_x_low, y, low_str,
        ha='center', va='center', fontsize=9.8, color=TEXT_DARK
    )
    ax_table.text(
        col_x_p, y, p_txt,
        ha='center', va='center', fontsize=9.8, color=TEXT_DARK
    )

# 右侧/面板间虚线衔接
for yd in y_dividers:
    ax_table.axhline(
        yd, color=DIVIDER_COLOR, linestyle='--', linewidth=0.85,
        zorder=6, clip_on=False
    )

# 保持布局严谨无裁切
fig.subplots_adjust(left=0.015, right=0.985, top=0.85, bottom=0.16)

# ==========================================
# 7. 保存高分辨率图像
# ==========================================
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")