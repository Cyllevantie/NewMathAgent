import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.gridspec import GridSpec
from matplotlib.colors import to_rgb, ListedColormap
from core.figures.plot_utils import get_palette, get_colormap

# ==============================================================================
# 全局出版级样式与字体配置
# ==============================================================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'

# 获取动态配色接口
PALETTE = get_palette('auto')
CMAP = get_colormap()

# 固定随机种子（保证自包含与完全可复现）
np.random.seed(42)

# ==============================================================================
# 1. 构建原创科研数据：城市微电网储能优化与碳排对比
# ==============================================================================
methods = [
    "本文方法",
    "XGBoost",
    "随机森林",
    "GRU",
    "Transformer",
    "LSTM",
    "SVR",
    "ARIMA"
]
types = [
    "深度",
    "集成",
    "集成",
    "深度",
    "深度",
    "深度",
    "核",
    "统计"
]

# 维度1：精度 (蓝系)：MAE↓, RMSE↓, R²↑
prec_mae  = np.array([2.50, 3.12, 3.40, 3.24, 2.69, 3.30, 4.03, 5.20])
prec_rmse = np.array([3.32, 3.99, 4.46, 4.20, 3.54, 4.28, 5.25, 6.90])
prec_r2   = np.array([0.950, 0.934, 0.909, 0.927, 0.947, 0.921, 0.885, 0.839])

# 维度2：稳健性 (橙/棕系)：噪声↓, 跨站↓
stab_noise = np.array([6.7, 8.4, 7.8, 9.1, 7.4, 10.2, 11.9, 14.6])
stab_cross = np.array([0.21, 0.28, 0.28, 0.32, 0.25, 0.33, 0.39, 0.54])

# 维度3：效率 (绿系)：训练↓, 推理↓
eff_train  = np.array([160, 45, 30, 295, 606, 375, 12, 3])
eff_infer  = np.array([3.2, 1.9, 2.6, 5.7, 12.4, 6.2, 0.9, 0.4])

# 维度4：综合得分 (灰/青调条形图)
scores     = np.array([0.93, 0.83, 0.77, 0.67, 0.66, 0.61, 0.58, 0.29])

# 识别各列最优值（布尔矩阵）
prec_opt = np.column_stack([
    prec_mae == np.min(prec_mae),
    prec_rmse == np.min(prec_rmse),
    prec_r2 == np.max(prec_r2)
])
stab_opt = np.column_stack([
    stab_noise == np.min(stab_noise),
    stab_cross == np.min(stab_cross)
])
eff_opt = np.column_stack([
    eff_train == np.min(eff_train),
    eff_infer == np.min(eff_infer)
])

# ==============================================================================
# 2. 归一化映射与渐变色卡构建
# ==============================================================================
def norm_col(vals, higher_better=False):
    vmin, vmax = np.min(vals), np.max(vals)
    if vmax == vmin:
        return np.full_like(vals, 0.5, dtype=float)
    if higher_better:
        return (vals - vmin) / (vmax - vmin)
    else:
        return (vmax - vals) / (vmax - vmin)

prec_norm = np.column_stack([
    norm_col(prec_mae, False),
    norm_col(prec_rmse, False),
    norm_col(prec_r2, True)
])
stab_norm = np.column_stack([
    norm_col(stab_noise, False),
    norm_col(stab_cross, False)
])
eff_norm = np.column_stack([
    norm_col(eff_train, False),
    norm_col(eff_infer, False)
])

def make_shades(base_hex, n=256):
    base_rgb = np.array(to_rgb(base_hex))
    # 浅底柔和梯度起点
    if base_rgb[2] > base_rgb[0]:
        light_rgb = np.array([0.94, 0.97, 0.99])
    elif base_rgb[1] > base_rgb[0] and base_rgb[1] > base_rgb[2]:
        light_rgb = np.array([0.94, 0.98, 0.96])
    else:
        light_rgb = np.array([0.98, 0.95, 0.93])
    ts = np.linspace(0.0, 1.0, n)
    colors = np.zeros((n, 3))
    for i, t in enumerate(ts):
        w = t ** 0.85
        colors[i] = (1.0 - w) * light_rgb + w * base_rgb
    return ListedColormap(colors)

cmap_prec = make_shades(PALETTE[0] if len(PALETTE) > 0 else '#28587B')
cmap_stab = make_shades(PALETTE[1] if len(PALETTE) > 1 else '#B85D2B')
cmap_eff  = make_shades(PALETTE[2] if len(PALETTE) > 2 else '#2E7D5B')

# ==============================================================================
# 3. 画布与 GridSpec 精确安全布局（彻底消除第8行裁切与底部图例重叠）
# ==============================================================================
# 加大画布高度与宽度，确保表格底部行与图例拥有充足物理间距
fig = plt.figure(figsize=(14.0, 8.8), dpi=200, facecolor='#FFFFFF')

# 明确划分上下两个独立区域：上部主表格(约76%高度)，底部图例安全带(约15%高度)
gs_main = GridSpec(
    2, 1, figure=fig,
    height_ratios=[5.2, 1.0],
    left=0.03, right=0.97, top=0.95, bottom=0.03,
    hspace=0.12
)

ax = fig.add_subplot(gs_main[0, 0])
ax_leg = fig.add_subplot(gs_main[1, 0])
ax.set_facecolor('#FFFFFF')
ax_leg.set_facecolor('#FFFFFF')

# 坐标系统设置：x 从 0 到 100，y 从 0.2 到 10.5（底部留足 0.2 缓冲防裁切）
ax.set_xlim(0, 100)
ax.set_ylim(0.2, 10.4)
ax.axis('off')

# 行高与表头精确坐标
n_rows = len(methods)
banner_y = 9.80        # 一级分组横幅中心
banner_h = 0.62
sub_header_y = 8.95    # 二级列标题中心
separator_y = 8.56     # 表头底线
row_h = 0.96           # 每行高度
first_row_y = 7.82     # 第1行中心Y坐标（第8行中心 = 7.82 - 7*0.96 = 1.10 > 0.2，完全安全）

# 列 X 中心坐标（严格对齐，分列标题完整）
col_rank_x  = 2.2
col_name_x  = 8.8
col_type_x  = 15.6

# 精度 3列
col_mae_x   = 22.2
col_rmse_x  = 27.2
col_r2_x    = 32.8

# 稳健性 2列
col_noise_x = 40.6
col_cross_x = 45.8

# 效率 2列
col_train_x = 54.4
col_infer_x = 59.6

# 综合条形图区与得分列
bar_start_x = 64.5
bar_max_w   = 25.5
bar_header_x = 77.25
col_score_x = 95.2

cell_w = 4.35
cell_h = 0.74

# ==============================================================================
# 4. 绘制顶部维度分组横幅与二级列标题
# ==============================================================================
banners = [
    (0.6,  17.4, "方法",       "#F2F4F7", "#2C3E50"),
    (19.6, 35.6, "精度",       "#DCEAF4", "#1B4F72"),
    (38.0, 48.4, "稳健性",     "#F8E5D8", "#7E3F1D"),
    (51.8, 62.2, "效率",       "#DDF0E6", "#1E5E43"),
    (64.5, 98.2, "综合",       "#ECEEF2", "#2C3E50"),
]

for bx0, bx1, btxt, bbg, bfg in banners:
    rect = patches.Rectangle(
        (bx0, banner_y - banner_h / 2.0), bx1 - bx0, banner_h,
        facecolor=bbg, edgecolor='none', zorder=2
    )
    ax.add_patch(rect)
    ax.text(
        (bx0 + bx1) / 2.0, banner_y, btxt,
        ha='center', va='center', fontsize=11.0, fontweight='bold',
        color=bfg, zorder=3
    )

# 二级列标题（补全 方法/类型 分列标题及 综合表现/得分 标题）
sub_headers = [
    (col_rank_x,  "排名",     "#333333"),
    (col_name_x,  "方法",     "#333333"),
    (col_type_x,  "类型",     "#333333"),
    (col_mae_x,   "MAE↓",     "#333333"),
    (col_rmse_x,  "RMSE↓",    "#333333"),
    (col_r2_x,    "R²↑",      "#333333"),
    (col_noise_x, "噪声↓",    "#333333"),
    (col_cross_x, "跨站↓",    "#333333"),
    (col_train_x, "训练↓",    "#333333"),
    (col_infer_x, "推理↓",    "#333333"),
    (bar_header_x,"综合表现", "#333333"),
    (col_score_x, "得分",     "#333333"),
]
for sx, stxt, sfx in sub_headers:
    ax.text(
        sx, sub_header_y, stxt,
        ha='center', va='center', fontsize=10.0, fontweight='bold',
        color=sfx, zorder=3
    )

# 表头分隔线
ax.plot([0.6, 98.2], [banner_y - banner_h/2 - 0.06]*2, color='#E2E6EA', lw=0.9, zorder=2)
ax.plot([0.6, 98.2], [separator_y, separator_y], color='#CBD2D9', lw=1.1, zorder=2)

# ==============================================================================
# 5. 单元格绘制函数与逐行数据填充
# ==============================================================================
def draw_cell(ax, cx, cy, text_str, norm_val, cmap, is_opt=False, txt_color='#222222'):
    x0 = cx - cell_w / 2.0
    y0 = cy - cell_h / 2.0
    bg_rgba = cmap(0.18 + 0.80 * norm_val)
    
    rect = patches.FancyBboxPatch(
        (x0 + 0.10, y0 + 0.06), cell_w - 0.20, cell_h - 0.12,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        facecolor=bg_rgba, edgecolor='#FFFFFF', linewidth=1.1,
        zorder=3
    )
    ax.add_patch(rect)
    
    r, g, b, _ = bg_rgba
    luminance = 0.299 * r + 0.587 * g + 0.114 * b
    t_color = '#FFFFFF' if (is_opt and luminance < 0.45) else txt_color
    
    weight = 'bold' if is_opt else 'normal'
    fsize = 10.2 if is_opt else 9.6
    ax.text(
        cx, cy, text_str,
        ha='center', va='center', fontsize=fsize,
        fontweight=weight, color=t_color, zorder=4
    )

for i in range(n_rows):
    cy = first_row_y - i * row_h
    
    # 排名
    ax.text(
        col_rank_x, cy, f"{i + 1}",
        ha='center', va='center', fontsize=10.2,
        fontweight='bold' if i == 0 else 'normal',
        color='#111111' if i == 0 else '#555555'
    )
    
    # 方法名
    ax.text(
        col_name_x, cy, methods[i],
        ha='center', va='center', fontsize=10.6,
        fontweight='bold' if i == 0 else 'normal',
        color='#000000' if i == 0 else '#222222'
    )
    
    # 类型
    ax.text(
        col_type_x, cy, types[i],
        ha='center', va='center', fontsize=9.8,
        color='#444444'
    )
    
    # 精度3列
    draw_cell(ax, col_mae_x,  cy, f"{prec_mae[i]:.2f}",  prec_norm[i, 0], cmap_prec, prec_opt[i, 0])
    draw_cell(ax, col_rmse_x, cy, f"{prec_rmse[i]:.2f}", prec_norm[i, 1], cmap_prec, prec_opt[i, 1])
    draw_cell(ax, col_r2_x,   cy, f"{prec_r2[i]:.3f}",   prec_norm[i, 2], cmap_prec, prec_opt[i, 2])
    
    # 稳健性2列
    draw_cell(ax, col_noise_x, cy, f"{stab_noise[i]:.1f}", stab_norm[i, 0], cmap_stab, stab_opt[i, 0])
    draw_cell(ax, col_cross_x, cy, f"{stab_cross[i]:.2f}", stab_norm[i, 1], cmap_stab, stab_opt[i, 1])
    
    # 效率2列
    draw_cell(ax, col_train_x, cy, f"{eff_train[i]:.0f}", eff_norm[i, 0], cmap_eff, eff_opt[i, 0])
    draw_cell(ax, col_infer_x, cy, f"{eff_infer[i]:.1f}", eff_norm[i, 1], cmap_eff, eff_opt[i, 1])
    
    # 右侧综合得分条形图背景槽
    bar_h = 0.38
    bg_track = patches.Rectangle(
        (bar_start_x, cy - bar_h / 2.0), bar_max_w, bar_h,
        facecolor='#EEF1F4', edgecolor='none', zorder=2
    )
    ax.add_patch(bg_track)
    
    # 综合得分填充条
    fill_w = bar_max_w * scores[i]
    # 首行突出高亮，其余采用浅青灰渐变
    bar_color = '#8FA3B0' if i > 0 else '#6C8596'
    fill_bar = patches.Rectangle(
        (bar_start_x, cy - bar_h / 2.0), fill_w, bar_h,
        facecolor=bar_color, edgecolor='none', zorder=3
    )
    ax.add_patch(fill_bar)
    
    # 综合得分数字
    ax.text(
        col_score_x, cy, f"{scores[i]:.2f}",
        ha='center', va='center', fontsize=10.0,
        fontweight='bold' if i == 0 else 'normal',
        color='#111111' if i == 0 else '#444444',
        zorder=4
    )

# ==============================================================================
# 6. 底部独立安全区图例绘制（彻底隔离，零重叠）
# ==============================================================================
ax_leg.set_xlim(0, 100)
ax_leg.set_ylim(0, 10)
ax_leg.axis('off')

# 顶部细分隔线
ax_leg.plot([1.0, 99.0], [9.2, 9.2], color='#E5E8E8', lw=0.8)

# 图例项1：最优 vs 无显著差异（左侧）
box_opt = patches.Rectangle((2.2, 5.2), 2.4, 2.2, facecolor='#28587B', edgecolor='#222222', lw=1.2)
box_ns  = patches.Rectangle((2.2, 1.6), 2.4, 2.2, facecolor='#FFFFFF', edgecolor='#666666', lw=1.0)
ax_leg.add_patch(box_opt)
ax_leg.add_patch(box_ns)
ax_leg.text(5.4, 6.3, "最优", ha='left', va='center', fontsize=10.0, fontweight='bold', color='#111111')
ax_leg.text(5.4, 2.7, "无显著差异", ha='left', va='center', fontsize=10.0, color='#555555')

# 图例项2：三个热力色阶标尺（精度/稳健性/效率）
def draw_scale_legend(ax_l, x_start, y_pos, width, cmap_obj, title_str):
    ax_l.text(x_start, y_pos + 2.6, title_str, ha='left', va='center', fontsize=9.8, fontweight='bold', color='#222222')
    n_grad = 40
    w_step = width / n_grad
    for k in range(n_grad):
        c_rgba = cmap_obj(0.15 + 0.85 * (k / (n_grad - 1)))
        rect = patches.Rectangle(
            (x_start + k * w_step, y_pos), w_step + 0.05, 1.35,
            facecolor=c_rgba, edgecolor='none'
        )
        ax_l.add_patch(rect)
    ax_l.text(x_start, y_pos - 1.5, "差", ha='center', va='center', fontsize=9.5, color='#444444')
    ax_l.text(x_start + width, y_pos - 1.5, "优", ha='center', va='center', fontsize=9.5, color='#444444')

draw_scale_legend(ax_leg, 24.0, 4.6, 18.0, cmap_prec, "精度")
draw_scale_legend(ax_leg, 47.0, 4.6, 18.0, cmap_stab, "稳健性")
draw_scale_legend(ax_leg, 70.0, 4.6, 18.0, cmap_eff,  "效率")

# ==============================================================================
# 7. 保存图像
# ==============================================================================
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()