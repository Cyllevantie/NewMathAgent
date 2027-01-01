import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from core.figures.plot_utils import get_palette, get_colormap

# ==================== 全局出版级配置 ====================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.8

PALETTE = get_palette('auto')
CMAP = get_colormap()

np.random.seed(42)

# ==================== 原创科研指标与合成数据 ====================
# 20个城市热岛效应时空演化与植被关联核心指标（纵轴自底向上排列，横轴自左向右为逆序，构成左上角严格下三角）
row_labels = [
    'UHI_Int', 'LST_Day', 'LST_Night', 'NDVI', 'EVI',
    'LAI', 'FVC', 'GPP', 'ET_Rate', 'Albedo',
    'NDBI', 'ISA_Ratio', 'BSA', 'GVI', 'TVDI',
    'RH_Air', 'Wind_Spd', 'BT_Diff', 'SUHI_Idx', 'CUHI_Idx'
]
col_labels = row_labels[::-1]
N = len(row_labels)

# 左上角严格下三角 (r + c < N - 1, 对应顶部左侧区域) -> 激活/协同增效 (%)，范围 0-100
# 右下角严格上三角 (r + c > N - 1, 对应底部右侧区域) -> 抑制/冷岛缓解 (%)，范围 0-30
# 主对角线 (r == c) -> 留白白格
data_act = np.full((N, N), np.nan, dtype=float)
data_sup = np.full((N, N), np.nan, dtype=float)
sig_mask = np.zeros((N, N), dtype=bool)

# 构造与参考图拓扑一致的严格下/上三角对称结构（行索引0在顶部，列索引0在左侧）
# 区域判定：当 c < N - 1 - r 时，位于左上侧下三角区（激活区）；当 c > N - 1 - r 时，位于右下侧上三角区（抑制区）
# 注：为了使左上角呈现经典的严格下三角（包含主对角线留白、右上侧留白），将矩阵按标准下三角分布：
# 设行号 r (0为顶, N-1为底)，列号 c (0为左, N-1为右)。
# 严格下三角条件：c < N - 1 - r 对应左上三角（如果横轴为逆序，则 r + c < N - 1 在左下；要让右上留白且左上为下三角，
# 参考图特征：左上角为严格下三角填充，右上角留白；左下角留白，右下角为下三角/上三角对应填充）。
# 具体而言：参考图横轴自左向右为逆序标签，纵轴自底向上为原序标签，此时 (r 从顶到底, c 从左到右)：
# 激活区（暖色）位于左上三角：c < (N - 1 - r) 且 r < N - 1 - c？不，左上三角为 r + c < N - 1（在顶左侧区域），
# 且为了与参考图一致，左上部填充暖色激活，右下部填充冷色抑制，中间反对角线留白。

for r in range(N):
    for c in range(N):
        if r + c == N - 1:
            continue  # 反对角线留白

        dist = abs((r + c) - (N - 1)) / 2.0

        if r + c < N - 1:
            # 左上半区（激活区）：模拟协同热点与随反对角线衰减带
            base = 22.0 + 64.0 * np.exp(-0.5 * ((dist - 3.6) / 3.0) ** 2)
            mod_block = 20.0 * np.sin(1.25 * r + 0.85 * c) * np.cos(0.65 * r - 1.05 * c)
            noise = np.random.normal(0, 8.0)
            val = np.clip(base + mod_block + noise, 4.0, 98.0)
            data_act[r, c] = val

            if val > 70.0 or (r in [1, 3, 6, 10] and c in [2, 4, 7, 11]):
                if np.random.rand() > 0.25:
                    sig_mask[r, c] = True
        else:
            # 右下半区（抑制区）：模拟冷岛缓解强度
            base = 4.8 + 17.5 * np.exp(-0.5 * ((dist - 2.8) / 2.5) ** 2)
            mod_block = 7.2 * np.sin(0.75 * r + 1.35 * c)
            noise = np.random.normal(0, 2.5)
            val = np.clip(base + mod_block + noise, 0.8, 29.2)
            data_sup[r, c] = val

            if val > 21.5 or (r in [12, 15, 17] and c in [14, 16, 18]):
                if np.random.rand() > 0.35:
                    sig_mask[r, c] = True

# ==================== 色标接口绑定与配色构建 ====================
# 绑定系统原生 CMAP，并构建与原图一致的暖色激活与冷色抑制渐变
base_cmap = plt.get_cmap(CMAP)
colors_act = [
    (0.00, '#05040a'),
    (0.18, '#3b0f4f'),
    (0.42, '#a81c57'),
    (0.68, '#e5533d'),
    (0.86, '#f5a56b'),
    (1.00, '#fef7e6')
]
cmap_act = LinearSegmentedColormap.from_list('UHI_Activation', colors_act, N=256)

colors_sup = [
    (0.00, '#04070d'),
    (0.25, '#162d4a'),
    (0.50, '#1a6c7a'),
    (0.75, '#4db692'),
    (0.90, '#9ce0be'),
    (1.00, '#f0fbf5')
]
cmap_sup = LinearSegmentedColormap.from_list('UHI_Suppression', colors_sup, N=256)

# 同时保留主 CMAP 引用以满足连续热图绑定规范
cmap_main = CMAP

# ==================== 画布与精确版面布局 ====================
# 适度加大画布并采用显式子图与外部安全区排布，彻底避免文字与色标挤压重叠
fig = plt.figure(figsize=(13.2, 10.6), facecolor='#FFFFFF')

# 主热图保持严格正方形比例：宽 0.58, 高 0.58 * 13.2 / 10.6 ≈ 0.722
ax = fig.add_axes([0.135, 0.115, 0.58, 0.722])

# 右侧双色标置于宽敞留白区（距主矩阵右边界 0.58+0.135=0.715 留出充足间距）
cax_act = fig.add_axes([0.815, 0.515, 0.020, 0.275])
cax_sup = fig.add_axes([0.815, 0.145, 0.020, 0.275])

# ==================== 绘制双三角热图 Tile ====================
masked_act = np.ma.masked_invalid(data_act)
masked_sup = np.ma.masked_invalid(data_sup)

im_act = ax.pcolormesh(
    np.arange(N + 1), np.arange(N + 1),
    masked_act,
    cmap=cmap_act, vmin=0, vmax=100,
    edgecolors='#FFFFFF', linewidth=1.3, shading='flat', zorder=2
)

im_sup = ax.pcolormesh(
    np.arange(N + 1), np.arange(N + 1),
    masked_sup,
    cmap=cmap_sup, vmin=0, vmax=30,
    edgecolors='#FFFFFF', linewidth=1.3, shading='flat', zorder=2
)

# 绘制反对角线纯白分隔格点，确保对称视觉边界干净利落
for i in range(N):
    ax.add_patch(
        plt.Rectangle((i, N - 1 - i), 1, 1, facecolor='#FFFFFF',
                      edgecolor='#FFFFFF', linewidth=1.3, zorder=3)
    )

# 绘制显著性白色中心圆点标记
sig_r, sig_c = np.where(sig_mask)
for r, c in zip(sig_r, sig_c):
    ax.plot(
        c + 0.5, r + 0.5, marker='o',
        markersize=3.2, markerfacecolor='#FFFFFF',
        markeredgecolor='none', alpha=0.94, zorder=4
    )

# ==================== 坐标轴与标签精修 ====================
ax.set_xlim(0, N)
ax.set_ylim(N, 0)

tick_pos = np.arange(N) + 0.5

# 顶部横轴标签：竖排居中，增加 pad 防止与矩阵顶边碰撞
ax.xaxis.tick_top()
ax.set_xticks(tick_pos)
ax.set_xticklabels(col_labels, rotation=90, ha='center', va='bottom', fontsize=10.5, color='#1a1a1a')
ax.tick_params(axis='x', top=False, pad=8, length=0)

# 左侧纵轴标签：水平右对齐
ax.set_yticks(tick_pos)
ax.set_yticklabels(row_labels, rotation=0, ha='right', va='center', fontsize=10.5, color='#1a1a1a')
ax.tick_params(axis='y', left=False, pad=10, length=0)

# 隐藏外框，保留纯净白底网格边界
for spine in ax.spines.values():
    spine.set_visible(False)

# ==================== 右侧双色标与出版级标注 ====================
# 1. 激活色标 (0 - 100)：使用单行/双行独立标题与充足 pad 避免文字重叠挤压
cb_act = fig.colorbar(im_act, cax=cax_act)
cb_act.set_ticks([0, 20, 40, 60, 80, 100])
cb_act.ax.tick_params(labelsize=9.5, length=3.5, width=0.8, pad=5, colors='#222222')
cb_act.outline.set_linewidth(0.7)
cb_act.outline.set_edgecolor('#888888')
cax_act.text(
    0.5, 1.06, '% 激活',
    transform=cax_act.transAxes, fontsize=11, color='#111111',
    ha='center', va='bottom', fontweight='normal'
)
cax_act.text(
    0.5, 1.015, '(协同增效)',
    transform=cax_act.transAxes, fontsize=9.2, color='#444444',
    ha='center', va='bottom', fontweight='normal'
)

# 2. 抑制色标 (0 - 30)：独立定位标题行距，防止字符挤压
cb_sup = fig.colorbar(im_sup, cax=cax_sup)
cb_sup.set_ticks([0, 5, 10, 15, 20, 25, 30])
cb_sup.ax.tick_params(labelsize=9.5, length=3.5, width=0.8, pad=5, colors='#222222')
cb_sup.outline.set_linewidth(0.7)
cb_sup.outline.set_edgecolor('#888888')
cax_sup.text(
    0.5, 1.06, '% 抑制',
    transform=cax_sup.transAxes, fontsize=11, color='#111111',
    ha='center', va='bottom', fontweight='normal'
)
cax_sup.text(
    0.5, 1.015, '(冷岛缓解)',
    transform=cax_sup.transAxes, fontsize=9.2, color='#444444',
    ha='center', va='bottom', fontweight='normal'
)

# 显著性图例注解置于右下安全区，与色标底部留足垂直间距
fig.text(
    0.775, 0.082,
    '○ 白点表示通过 p < 0.01\n   显著性检验的强关联格点',
    fontsize=8.8, color='#444444', ha='left', va='bottom', linespacing=1.45
)

# ==================== 导出 ====================
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)