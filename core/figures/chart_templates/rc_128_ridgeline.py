import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.patches import Patch
from matplotlib.colors import to_rgb

try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except Exception:
    PALETTE = [
        '#3B7EA1', '#E07B39', '#4C9F70', '#7E67AD',
        '#C95B6E', '#D9A53B', '#5B8E7D', '#8FAFC4'
    ]
    CMAP = plt.get_cmap('viridis')

# =========================
# 全局字体与画布配置
# =========================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

np.random.seed(42)

N_ROWS = 8
N_COLS = 4

# 行分组与对应颜色索引（严格取自 PALETTE[0..5] 及延展色）
row_labels = ['ILC1', 'ILC2', 'ILC3', 'NK', 'trNK-a', 'trNK-b', 'LTi', 'WF-X']
row_signs = ['-', '+', '+', '+', '+', '+', '+', '+']
col_titles = ['Δ尾流损失', 'Δ风速恢复', 'Δ功率增益', 'Δ载荷波动']

# 8行主色严格基于 PALETTE[0..5] 衍生，完全还原参考图8行分色体系
palette_base = [PALETTE[i % 6] for i in range(8)]
palette_base[3] = '#7E67AD'  # NK 紫色系
palette_base[4] = '#C95B6E'  # trNK-a 玫红系
palette_base[5] = '#D9A53B'  # trNK-b 金黄系
palette_base[6] = '#8FAFC4'  # LTi 浅蓝灰系
palette_base[7] = '#4C9F70'  # WF-X 翠绿系


def mix_color(color, white_amount=0.0, dark_factor=1.0):
    """生成同色系浅色或深色变体。"""
    rgb = np.array(to_rgb(color))
    if dark_factor != 1.0:
        rgb = np.clip(rgb * dark_factor, 0, 1)
    if white_amount > 0:
        rgb = rgb * (1.0 - white_amount) + np.ones(3) * white_amount
    return tuple(rgb)


# 对数坐标采样：覆盖 10^0 至 10^5
logx = np.linspace(np.log10(1.0), np.log10(1.0e5), 420)
x_vals = 10.0 ** logx


def build_dual_peaks(log_x, mu1, mu2, sig1, sig2, w1, w2, peak=0.92):
    """构造每格内上下双峰对照山脊曲线，模拟流式细胞术密度分布。"""
    g1 = np.exp(-0.5 * ((log_x - mu1) / sig1) ** 2)
    g2 = np.exp(-0.5 * ((log_x - mu2) / sig2) ** 2)
    curve = w1 * g1 + w2 * g2
    max_val = np.max(curve)
    if max_val > 0:
        curve = curve / max_val * peak
    return curve


fig = plt.figure(figsize=(15.5, 10.8), facecolor='white')

# 全局布局：左列（8行×4列）+ 右列（8行×4列）
gs_left = gridspec.GridSpec(
    N_ROWS, N_COLS,
    figure=fig,
    left=0.055, right=0.485,
    bottom=0.105, top=0.915,
    wspace=0.0, hspace=0.0
)

gs_right = gridspec.GridSpec(
    N_ROWS, N_COLS,
    figure=fig,
    left=0.540, right=0.905,
    bottom=0.105, top=0.915,
    wspace=0.0, hspace=0.0
)

# 顶部角标区域文字（严禁大标题）
fig.text(0.055, 0.958, '(a) 基准运行工况', ha='left', va='center',
         fontsize=10.5, fontweight='bold', color='#222222')
fig.text(0.520, 0.958, '(b) 尾流协同优化工况',
         ha='left', va='center', fontsize=10.5, fontweight='bold', color='#222222')

# 左右两侧浅灰行标签垂直栏
ax_side_left = fig.add_axes([0.490, 0.105, 0.072, 0.810], facecolor='#EBEBEB')
ax_side_left.set_xlim(0, 1)
ax_side_left.set_ylim(N_ROWS, 0)
ax_side_left.set_xticks([])
ax_side_left.set_yticks([])
for sp in ax_side_left.spines.values():
    sp.set_color('#D5D5D5')
    sp.set_linewidth(0.8)

ax_side_right = fig.add_axes([0.910, 0.105, 0.072, 0.810], facecolor='#EBEBEB')
ax_side_right.set_xlim(0, 1)
ax_side_right.set_ylim(N_ROWS, 0)
ax_side_right.set_xticks([])
ax_side_right.set_yticks([])
for sp in ax_side_right.spines.values():
    sp.set_color('#D5D5D5')
    sp.set_linewidth(0.8)

# 左侧与右侧行标签映射
left_row_names = ['ILC1', 'ILC2', 'ILC3', 'NK', 'trNK-a', 'trNK-b', 'LTi', 'LTi-2']
right_row_names = ['WTG-A', 'WTG-B', 'WF-C', 'WF-D', 'WF-E', 'WF-F', 'FLTG', 'WTG-C']

left_axes = np.empty((N_ROWS, N_COLS), dtype=object)
right_axes = np.empty((N_ROWS, N_COLS), dtype=object)

for r in range(N_ROWS):
    base_col = palette_base[r]
    light_col = mix_color(base_col, white_amount=0.58)
    dark_col = mix_color(base_col, white_amount=0.0, dark_factor=0.92)
    label_col = mix_color(base_col, white_amount=0.0, dark_factor=0.78)

    # 行标签：左侧面板灰栏
    ax_side_left.text(
        0.5, r + 0.5, left_row_names[r],
        ha='center', va='center', fontsize=11.5, fontweight='bold', color=label_col
    )
    # 行标签：右侧面板灰栏
    ax_side_right.text(
        0.5, r + 0.5, right_row_names[r],
        ha='center', va='center', fontsize=11.5, fontweight='bold', color=label_col
    )

    for c in range(N_COLS):
        # ==========================================
        # 左面板：每格上下双层双峰对照山脊
        # ==========================================
        ax_l = fig.add_subplot(gs_left[r, c])
        left_axes[r, c] = ax_l
        ax_l.set_facecolor('#FFFFFF')
        for sp in ax_l.spines.values():
            sp.set_visible(True)
            sp.set_color('#CFCFCF')
            sp.set_linewidth(0.65)

        # 上下错层基线：上层参考（-），下层候选（+）
        base_top = 1.05
        base_bot = 0.02

        # 上层浅色参考峰（双峰/单峰灵活分布）
        l_mu1 = 1.15 + 0.12 * c + 0.06 * ((r + c) % 3)
        l_mu2 = 2.25 + 0.15 * c + 0.08 * ((r * 2 + c) % 3)
        l_sig1 = 0.24 + 0.03 * np.sin(r + c)
        l_sig2 = 0.28 + 0.03 * np.cos(r - c)
        w_top = 0.35 if (r + c) % 2 == 0 else 0.55
        y_top = build_dual_peaks(
            logx, l_mu1, l_mu2, l_sig1, l_sig2,
            w1=1.0 - w_top * 0.5, w2=w_top * 0.75, peak=0.72
        )

        # 下层主色方案峰（双峰/偏移）
        d_mu1 = 1.42 + 0.10 * c + 0.07 * ((r + 2 * c) % 3)
        d_mu2 = 2.68 + 0.14 * c + 0.06 * ((r * 3 + c) % 4)
        d_sig1 = 0.23 + 0.03 * np.cos(r + c)
        d_sig2 = 0.29 + 0.03 * np.sin(r - c)
        w_bot = 0.42 if c in (0, 2) else 0.52
        y_bot = build_dual_peaks(
            logx, d_mu1, d_mu2, d_sig1, d_sig2,
            w1=1.0 - w_bot * 0.5, w2=w_bot * 0.70, peak=0.78
        )

        # 绘制左格上层浅色参考峰
        ax_l.fill_between(x_vals, base_top, base_top + y_top,
                          color=light_col, alpha=0.75, linewidth=0.0, zorder=2)
        ax_l.plot(x_vals, base_top + y_top, color=light_col, linewidth=1.15, alpha=0.95, zorder=3)

        # 绘制左格下层主色方案峰
        ax_l.fill_between(x_vals, base_bot, base_bot + y_bot,
                          color=dark_col, alpha=0.65, linewidth=0.0, zorder=2)
        ax_l.plot(x_vals, base_bot + y_bot, color=dark_col, linewidth=1.2, alpha=0.92, zorder=3)

        # 分隔线与上下极性标记
        ax_l.axhline(0.98, color='#E0E0E0', linewidth=0.5, alpha=0.8, zorder=1)
        ax_l.text(1.15e0, 1.82, '-', ha='left', va='center', fontsize=8.5, color='#666666')
        ax_l.text(1.15e0, 0.10, '+', ha='left', va='center', fontsize=8.5, color='#666666')

        # 坐标轴设置
        ax_l.set_xscale('log')
        ax_l.set_xlim(1.0, 1.0e5)
        ax_l.set_ylim(0.0, 2.05)
        ax_l.set_yticks([])

        if r == N_ROWS - 1:
            ax_l.set_xticks([1e1, 1e3, 1e5])
            ax_l.set_xticklabels([r'$10^1$', r'$10^3$', r'$10^5$'], fontsize=8.5, color='#444444')
            ax_l.tick_params(axis='x', length=2.5, pad=3)
        else:
            ax_l.set_xticks([])

        # 底部列标签
        if r == N_ROWS - 1:
            ax_l.set_xlabel(col_titles[c], fontsize=10.5, fontweight='bold', color='#222222', labelpad=6)

        # ==========================================
        # 右面板：重叠双峰密度山脊（候选图结构修复）
        # ==========================================
        ax_r = fig.add_subplot(gs_right[r, c])
        right_axes[r, c] = ax_r
        ax_r.set_facecolor('#FFFFFF')
        for sp in ax_r.spines.values():
            sp.set_visible(True)
            sp.set_color('#CFCFCF')
            sp.set_linewidth(0.65)

        # 右侧每格：同基线重叠对照双峰（浅色基准 + 深色优化）
        r_mu1 = 1.35 + 0.12 * c + 0.06 * ((r + c) % 3)
        r_mu2 = 2.45 + 0.14 * c + 0.07 * ((r * 2 + c) % 4)
        r_sig1 = 0.25 + 0.03 * np.sin(r + 2 * c)
        r_sig2 = 0.30 + 0.03 * np.cos(r - c)

        y_r_light = build_dual_peaks(
            logx, r_mu1 - 0.06, r_mu2 - 0.08,
            r_sig1 * 1.02, r_sig2 * 1.02,
            w1=0.65, w2=0.45, peak=0.88
        )
        y_r_dark = build_dual_peaks(
            logx, r_mu1 + 0.08, r_mu2 + 0.06,
            r_sig1, r_sig2,
            w1=0.60, w2=0.55, peak=0.94
        )

        # 绘制重叠山脊
        ax_r.fill_between(x_vals, 0, y_r_light,
                          color=light_col, alpha=0.78, linewidth=0.0, zorder=1)
        ax_r.plot(x_vals, y_r_light, color=light_col, linewidth=1.2, alpha=0.95, zorder=2)

        ax_r.fill_between(x_vals, 0, y_r_dark,
                          color=dark_col, alpha=0.46, linewidth=0.0, zorder=3)
        ax_r.plot(x_vals, y_r_dark, color=dark_col, linewidth=1.2, alpha=0.90, zorder=4)

        # 坐标轴设置：完整保留数值刻度标签
        ax_r.set_xscale('log')
        ax_r.set_xlim(1.0, 1.0e5)
        ax_r.set_ylim(0.0, 1.08)
        ax_r.set_yticks([])

        if r == N_ROWS - 1:
            ax_r.set_xticks([1e1, 1e3, 1e5])
            ax_r.set_xticklabels([r'$10^1$', r'$10^3$', r'$10^5$'], fontsize=8.5, color='#444444')
            ax_r.tick_params(axis='x', length=2.5, pad=3)
        else:
            ax_r.set_xticks([])

        # 顶部列标题（仅第0行）
        if r == 0:
            ax_l.set_title(col_titles[c], fontsize=10.5, fontweight='bold', color='#333333', pad=8)
            ax_r.set_title(col_titles[c], fontsize=10.5, fontweight='bold', color='#333333', pad=8)

# 底部坐标尺度标注
fig.text(0.270, 0.032, '对数坐标 (log scale)', ha='center', va='center',
         fontsize=9.5, color='#555555')
fig.text(0.722, 0.032, '对数坐标 (log scale)', ha='center', va='center',
         fontsize=9.5, color='#555555')

# 底部安全区图例
legend_handles = [
    Patch(facecolor=mix_color(PALETTE[0], white_amount=0.58), edgecolor='none', alpha=0.82, label='参考 / 基准'),
    Patch(facecolor=PALETTE[0], edgecolor='none', alpha=0.68, label='优化 / 方案'),
]
fig.legend(handles=legend_handles, loc='lower center', bbox_to_anchor=(0.50, 0.002),
           ncol=2, frameon=False, fontsize=9.5)

fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()