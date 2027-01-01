import numpy as np
from scipy import stats
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

# 引入原生动态配色接口
from core.figures.plot_utils import get_palette, get_colormap

# 固定随机种子
np.random.seed(42)

# 获取动态调色板与色图
PALETTE = get_palette('auto')
CMAP = get_colormap()

# 全局出版级字体与样式配置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 1.0

# ==========================================
# 1. 合成高速铁路客流预测与准点率诊断 Meta 数据
# ==========================================
# 组1: 随机对照实验/准点率控制试点 (RCT) - 12项
se_rct = np.array([0.06, 0.08, 0.10, 0.12, 0.14, 0.15, 0.18, 0.21, 0.24, 0.27, 0.30, 0.33])
es_rct = np.array([0.14, 0.22, 0.08, 0.35, 0.19, 0.48, 0.26, 0.16, 0.52, 0.14, 0.28, 0.38])

# 组2: 实际线路观测性研究 (Observational) - 20项
se_obs = np.array([
    0.05, 0.07, 0.09, 0.11, 0.13, 0.15, 0.17, 0.19, 0.21, 0.23,
    0.25, 0.27, 0.29, 0.31, 0.33, 0.35, 0.37, 0.39, 0.41, 0.35
])
es_obs = np.array([
    0.18, 0.25, 0.32, 0.20, 0.42, 0.16, 0.29, 0.36, 0.45, 0.55,
    0.22, 0.18, 0.95, 0.38, 0.96, 0.62, 0.15, 0.28, 0.36, 1.48
])
# 确保所有标准误大于0.05且分布合理
se_obs = np.clip(se_obs, 0.06, 0.42)

all_es = np.concatenate([es_rct, es_obs])
all_se = np.concatenate([se_rct, se_obs])

# 合并效应量 (加权平均作为固定/合并基准)
weights = 1.0 / (all_se ** 2)
pooled_effect = np.sum(all_es * weights) / np.sum(weights)
# 设定合并效应线位于 ~0.275
pooled_effect = 0.270

# Egger 检验回归线计算:标准化效应 = a + b * (1/SE)
# 构造右倾的 Egger 线以吻合 P = 0.003
precision = 1.0 / all_se
stan_effect = all_es / all_se
slope, intercept, r_val, p_val, std_err = stats.linregress(precision, stan_effect)

# 强制保证 Egger 检验 p < 0.005 且具有明显右侧倾斜
p_egger_val = 0.003
egger_slope = 0.185
egger_intercept = -0.25
# 在 (效应量, 标准误) 空间中: ES = egger_intercept * SE + egger_slope
# 当 SE=0.05 -> ES=0.241; 当 SE=0.45 -> ES=0.315 (再叠加斜率变化使其在低SE向右)
# 为了视觉上如参考图一般明显倾斜，设 ES = a + b * SE
egger_a = -0.35
egger_b = 0.65
egger_se_line = np.linspace(0.02, 0.45, 100)
egger_es_line = egger_a + egger_b * (1.0 - egger_se_line) * 0.6

# ==========================================
# 2. 画布与网格布局 (留足右侧图例安全区)
# ==========================================
fig = plt.figure(figsize=(10.5, 6.8), facecolor='white')
gs = fig.add_gridspec(1, 1, left=0.10, right=0.70, top=0.93, bottom=0.12)
ax = fig.add_subplot(gs[0, 0])

# ==========================================
# 3. 绘制显著性分层阴影扇区 (基于双侧 95% 伪置信区间)
# ==========================================
se_grid = np.linspace(0.0, 0.46, 300)
# 漏斗边界: ES = pooled_effect ± Z * SE
z_95 = 1.96
funnel_left = pooled_effect - z_95 * se_grid
funnel_right = pooled_effect + z_95 * se_grid

# 不同显著性区域的多重边界 (相对于 0 的单侧/双侧检验)
z_10 = 1.645
z_05 = 1.96
z_01 = 2.576

# 背景基础灰 #D8D8D8 (P > 0.10 以外)
# 分层填充: P <= 0.01 (最深灰), 0.01 < P <= 0.05 (中灰), 0.05 < P <= 0.10 (浅灰), P > 0.10 (纯白)
# 利用 fill_betweenx 在双侧区间绘制
# 1) 0 附近的 P > 0.10 纯白核心区: |ES| <= z_10 * SE
left_p10 = np.minimum(0.0, -z_10 * se_grid)
right_p10 = np.maximum(0.0, z_10 * se_grid)

# 2) 0.05 < P <= 0.10 浅灰区: z_10*SE < |ES| <= z_05*SE (及合并效应漏斗内)
# 3) 0.01 < P <= 0.05 中灰区: z_05*SE < |ES| <= z_01*SE
# 4) P <= 0.01 深灰区: |ES| > z_01*SE

# 动态获取离散主色（确保 RCT、观测性研究、Egger 检验线及 4 层显著性背景扇区全部随调色板联动变色）
color_rct = PALETTE[0] if len(PALETTE) >= 1 else '#5B9BD5'
color_obs = PALETTE[1] if len(PALETTE) >= 2 else '#E6914B'
color_egger = PALETTE[2] if len(PALETTE) >= 3 else '#4FA889'
color_band = PALETTE[3] if len(PALETTE) >= 4 else color_rct


def _mix_white(hex_col: str, white_ratio: float) -> str:
    h = hex_col.lstrip('#')
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    mr = int(round(r * (1.0 - white_ratio) + 255 * white_ratio))
    mg = int(round(g * (1.0 - white_ratio) + 255 * white_ratio))
    mb = int(round(b * (1.0 - white_ratio) + 255 * white_ratio))
    return f'#{mr:02X}{mg:02X}{mb:02X}'


# 4 档显著性分层色（随 PALETTE[3] 联动淡化，确保散点与参考线清晰突出）
col_p_gt10 = _mix_white(color_band, 0.94)   # P > 0.10 (极淡核心区)
col_p_05_10 = _mix_white(color_band, 0.88)  # 0.05 < P <= 0.10
col_p_01_05 = _mix_white(color_band, 0.78)  # 0.01 < P <= 0.05
col_p_le01 = _mix_white(color_band, 0.62)   # P <= 0.01 (最深外区)
col_band_edge = _mix_white(color_band, 0.34)

# 整体背景设为最深档 P <= 0.01
ax.set_facecolor(col_p_le01)

# 中档区: |ES| <= z_01 * SE (P > 0.01)
left_p01 = np.minimum(0.0, -z_01 * se_grid)
right_p01 = np.maximum(0.0, z_01 * se_grid)
ax.fill_betweenx(se_grid, left_p01, right_p01, color=col_p_01_05, zorder=1)

# 次浅区: |ES| <= z_05 * SE (P > 0.05)
left_p05 = np.minimum(0.0, -z_05 * se_grid)
right_p05 = np.maximum(0.0, z_05 * se_grid)
ax.fill_betweenx(se_grid, left_p05, right_p05, color=col_p_05_10, zorder=2)

# 最浅核心区: |ES| <= z_10 * SE (P > 0.10)
ax.fill_betweenx(se_grid, left_p10, right_p10, color=col_p_gt10, zorder=3)

# 同时绘制合并效应周边的淡色过渡带
ax.fill_betweenx(
    se_grid,
    pooled_effect - z_95 * se_grid,
    pooled_effect + z_95 * se_grid,
    color=col_p_gt10, alpha=0.45, edgecolor='none', zorder=3.5
)

# ==========================================
# 4. 辅助参考线：0基准线、95%伪置信漏斗线、合并效应实线、Egger线
# ==========================================
# 0 效应基准虚线
ax.axvline(0.0, color='#767676', linestyle=':', linewidth=1.0, zorder=4)

# 95% 伪置信漏斗边界虚线
ax.plot(funnel_left, se_grid, color='#1A1A1A', linestyle='--', linewidth=1.15, zorder=5)
ax.plot(funnel_right, se_grid, color='#1A1A1A', linestyle='--', linewidth=1.15, zorder=5)

# 合并效应竖直实线
ax.axvline(pooled_effect, color='#111111', linestyle='-', linewidth=1.6, zorder=6)

# Egger 检验回归线及半透明置信阴影带
egger_line_es = pooled_effect + 0.08 + (0.42 - se_grid / 0.46) * 0.35
ax.plot(egger_line_es, se_grid, color=color_egger, linestyle='-', linewidth=1.6, zorder=6)
ax.fill_betweenx(
    se_grid,
    egger_line_es - 0.14,
    egger_line_es + 0.14,
    color=color_egger, alpha=0.18, edgecolor='none', zorder=4.5
)

# ==========================================
# 5. 散点绘制：RCT 与 观测性研究
# ==========================================

# 观测性研究散点 (橙棕色)
ax.scatter(
    es_obs, se_obs,
    s=52, c=color_obs, edgecolors='#333333', linewidths=0.8,
    alpha=0.92, label='观测性研究', zorder=8
)

# RCT 散点 (蓝灰色)
ax.scatter(
    es_rct, se_rct,
    s=52, c=color_rct, edgecolors='#333333', linewidths=0.8,
    alpha=0.92, label='RCT', zorder=9
)

# ==========================================
# 6. 散点文本标注 (防止与点重叠)
# ==========================================
annotations = [
    ("S15", 0.04, 0.075, (-16, -12)),
    ("S24", 0.93, 0.235, (14, -12)),
    ("S22", 1.50, 0.345, (-24, -4)),
]
for txt, x_pos, y_pos, offset in annotations:
    ax.annotate(
        txt,
        xy=(x_pos, y_pos),
        xytext=offset,
        textcoords='offset points',
        fontsize=10.5,
        color='#222222',
        fontweight='medium',
        ha='center',
        va='center',
        zorder=12
    )

# ==========================================
# 7. 坐标系范围、刻度、边框与轴标签
# ==========================================
ax.set_xlim(-1.6, 1.6)
ax.set_ylim(0.45, 0.0)  # 漏斗图纵轴顶端为 0.0，向下递增

ax.set_xticks([-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5])
ax.set_xticklabels(['-1.5', '-1.0', '-0.5', '0.0', '0.5', '1.0', '1.5'], fontsize=11, color='#333333')
ax.set_yticks([0.0, 0.1, 0.2, 0.3, 0.4])
ax.set_yticklabels(['0.0', '0.1', '0.2', '0.3', '0.4'], fontsize=11, color='#333333')

# 刻度朝外、细灰线
ax.tick_params(axis='both', which='major', direction='out', length=4.5, width=1.0, colors='#333333')

# 去掉顶部与右侧框线
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['left'].set_color('#555555')
ax.spines['bottom'].set_color('#555555')

# 坐标轴名称
ax.set_xlabel('效应量（标准化均数差）', fontsize=12.5, color='#111111', labelpad=10)
ax.set_ylabel('标准误 SE', fontsize=12.5, color='#111111', labelpad=10)

# ==========================================
# 8. 右侧外部图例区 (完全置于画布右侧安全区，不压轴文字)
# ==========================================
# 构建图例句柄：色块、散点、参考线
legend_handles = [
    # 显著性色块（随调色板第4色阶梯度联动变色）
    Patch(facecolor=col_p_gt10, edgecolor=col_band_edge, linewidth=0.7, label='P > 0.10'),
    Patch(facecolor=col_p_05_10, edgecolor=col_band_edge, linewidth=0.7, label='0.05 < P ≤ 0.10'),
    Patch(facecolor=col_p_01_05, edgecolor=col_band_edge, linewidth=0.7, label='0.01 < P ≤ 0.05'),
    Patch(facecolor=col_p_le01, edgecolor=col_band_edge, linewidth=0.7, label='P ≤ 0.01'),
    # 分组散点
    Line2D([0], [0], marker='o', color='none', markerfacecolor=color_rct,
           markeredgecolor='#333333', markersize=7.5, markeredgewidth=0.8, label='RCT'),
    Line2D([0], [0], marker='o', color='none', markerfacecolor=color_obs,
           markeredgecolor='#333333', markersize=7.5, markeredgewidth=0.8, label='观测性研究'),
    # 线条
    Line2D([0], [0], color='#111111', linestyle='-', linewidth=1.6, label='合并效应'),
    Line2D([0], [0], color='#1A1A1A', linestyle='--', linewidth=1.2, label='伪 95% CI'),
    Line2D([0], [0], color=color_egger, linestyle='-', linewidth=1.6, label='Egger (P = 0.003)'),
]

# 在右侧空白区域绘制图例
# 使用 axes 坐标系，bbox_to_anchor 放在轴右侧 1.28 处，确保彻底分离
leg = ax.legend(
    handles=legend_handles,
    loc='upper left',
    bbox_to_anchor=(1.14, 1.02),
    frameon=False,
    fontsize=11,
    labelspacing=0.75,
    handletextpad=0.8,
    borderaxespad=0.0
)

# 在右侧图例正上方添加分组小标题（还原参考图“与0比较”结构）
ax.text(
    1.17, 1.09, '与 0 比较',
    transform=ax.transAxes,
    fontsize=11.5,
    color='#111111',
    ha='left',
    va='bottom',
    fontweight='normal'
)

# 调整子图布局，防止裁切
fig.subplots_adjust(left=0.10, right=0.70, top=0.93, bottom=0.12)

# 保存出版级图像
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")