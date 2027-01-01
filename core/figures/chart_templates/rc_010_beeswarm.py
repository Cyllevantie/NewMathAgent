import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.patches import FancyBboxPatch
from matplotlib.colors import LinearSegmentedColormap
from scipy.stats import gaussian_kde

# 动态配色接口（自包含回退机制，确保独立运行不报错）
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except ImportError:
    PALETTE = [
        '#4E79A7', '#F28E2B', '#59A14F', '#E15759',
        '#76B7B2', '#EDC948', '#B07AA1', '#FF9DA7'
    ]
    CMAP = LinearSegmentedColormap.from_list(
        'div_flow', ['#D97706', '#F3C68F', '#F8F8F8', '#9E9AC8', '#4A2882']
    )

# 全局期刊级排版设置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'

np.random.seed(42)

# ==============================================================================
# 1. 原创科研题材与合成数据生成：流域水库防洪与生态流量评估
#    指标涵盖 16 个水沙生态监测单元在早孕期/晚孕期调度的丰度差异 (log2FC)
# ==============================================================================
# (单元名称, 主分布均值, 标准差, 离散点数, 方向倾向)
# 方向: 'neg' 偏向左(橙黄端), 'pos' 偏向右(深紫端), 'sparse' 稀疏近零
units_spec = [
    ("砾石滩漫流区",   -0.48, 0.09, 180, 'neg'),
    ("深槽砂质床",     -0.38, 0.12, 165, 'neg'),
    ("库湾缓流带",      0.32, 0.06, 110, 'pos_light'),
    ("回水淹没浅滩",    0.45, 0.11, 230, 'pos_strong'),
    ("泥沙沉降漏斗",   -0.42, 0.10, 150, 'neg'),
    ("消落带湿生群落",  0.42, 0.09, 175, 'pos'),
    ("支流汇口扰动区", -0.38, 0.10, 160, 'neg'),
    ("浮游生物滞留区",  0.38, 0.07, 140, 'pos'),
    ("库中深水层",      0.58, 0.14, 240, 'pos_strong'),
    ("底栖软泥沉积区",  0.28, 0.06,  95, 'pos_light'),
    ("大坝泄流近区",    0.32, 0.09, 170, 'pos'),
    ("坝下消能塘",      0.58, 0.16, 225, 'pos_strong'),
    ("主河道中泓",      0.36, 0.14, 170, 'pos'),
    ("下泄清水落差段", -0.42, 0.12, 130, 'neg_sparse'),
    ("洪泛漫滩湿地",    0.48, 0.11, 185, 'pos'),
    ("库尾砾石砾滩",   -0.54, 0.11, 190, 'neg'),
    ("尾水回归沉砂池",  0.32, 0.10, 160, 'pos_light'),
]

n_rows = len(units_spec)
y_positions = np.arange(n_rows)[::-1]  # 自上而下排列

fig = plt.figure(figsize=(11.5, 12.0), dpi=200)
gs = gridspec.GridSpec(
    1, 2, width_ratios=[1.0, 3.6], wspace=0.04,
    left=0.16, right=0.95, top=0.92, bottom=0.13
)

ax_label = fig.add_subplot(gs[0, 0])
ax_main = fig.add_subplot(gs[0, 1])

# 创建水平双向发散渐变色图（左: 暖琥珀橙 -> 中: 纯白透明 -> 右: 深靛紫）
c_neg = '#CC7A14'
c_pos = '#41217E'
c_mid = '#FFFFFF'

# ==============================================================================
# 2. 左侧标签面板：规范色块与中文监测单元名称
# ==============================================================================
ax_label.set_xlim(0, 1)
ax_label.set_ylim(-0.7, n_rows - 0.3)
ax_label.axis('off')

for idx, (name, mean, std, n_pts, direction) in enumerate(units_spec):
    y = y_positions[idx]
    # 标签左侧方块色彩取自 PALETTE，保持齐整、柔和高雅
    box_color = PALETTE[idx % 6]
    # 绘制左侧指示色块
    rect = FancyBboxPatch(
        (0.65, y - 0.32), 0.14, 0.62,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        facecolor=box_color, edgecolor='none', alpha=0.85
    )
    ax_label.add_patch(rect)
    # 文本右对齐，确保与色块间距清晰
    ax_label.text(
        0.58, y + 0.02, name,
        ha='right', va='center', fontsize=10.5,
        color='#222222', fontweight='medium'
    )

# 同步主图 y 轴范围
ax_main.set_ylim(-0.7, n_rows - 0.3)
ax_main.set_xlim(-1.18, 1.18)

# 参考零线
ax_main.axvline(0.0, color='#888888', linestyle='--', linewidth=1.0, alpha=0.75, zorder=1)

# ==============================================================================
# 3. 主图：核密度柔滑渐变峰 + 对称抖动蜂群散点
# ==============================================================================
x_grid_neg = np.linspace(-1.12, 0.0, 120)
x_grid_pos = np.linspace(0.0, 1.12, 120)
kde_scale = 0.42  # 密度峰垂直半宽

for idx, (name, mean, std, n_pts, direction) in enumerate(units_spec):
    y0 = y_positions[idx]
    
    # 生成带有轻微偏态和离群值的合成数据
    if direction in ('neg', 'neg_sparse'):
        raw = np.random.normal(mean, std, n_pts)
        # 少量向正方向或极小极值偏移的长尾点
        if direction == 'neg_sparse':
            raw = np.concatenate([raw, np.random.uniform(-0.85, -0.65, 6)])
        else:
            raw = np.concatenate([raw, np.random.normal(-0.15, 0.12, 8)])
        raw = np.clip(raw, -1.08, 0.12)
    else:
        raw = np.random.normal(mean, std, n_pts)
        # 增加右侧长尾离群点
        tail_n = 18 if direction == 'pos_strong' else 10
        raw = np.concatenate([raw, raw.max() + np.random.exponential(0.09, tail_n)])
        raw = np.clip(raw, -0.18, 1.10)
        if direction == 'pos_light':
            raw = np.concatenate([raw, np.random.uniform(-0.12, 0.08, 12)])

    # 实际点数（合并/裁剪后可能变化）
    n_actual = raw.size

    # 计算 KDE 密度
    kde = gaussian_kde(raw, bw_method=0.28)
    
    # 分段绘制柔滑半透明渐变密度峰
    if np.min(raw) < 0:
        y_dens_neg = kde(x_grid_neg)
        y_dens_neg = y_dens_neg / y_dens_neg.max() * kde_scale
        # 仅在需要一侧绘制渐变
        ax_main.fill_between(
            x_grid_neg, y0 - y_dens_neg, y0 + y_dens_neg,
            color=c_neg, alpha=0.42, edgecolor='none', zorder=2
        )
        # 叠加二层柔化高光核峰
        ax_main.fill_between(
            x_grid_neg, y0 - y_dens_neg * 0.65, y0 + y_dens_neg * 0.65,
            color='#E69F00', alpha=0.22, edgecolor='none', zorder=3
        )
    if np.max(raw) > 0:
        y_dens_pos = kde(x_grid_pos)
        if y_dens_pos.max() > 0:
            y_dens_pos = y_dens_pos / y_dens_pos.max() * kde_scale
            ax_main.fill_between(
                x_grid_pos, y0 - y_dens_pos, y0 + y_dens_pos,
                color=c_pos, alpha=0.42, edgecolor='none', zorder=2
            )
            ax_main.fill_between(
                x_grid_pos, y0 - y_dens_pos * 0.65, y0 + y_dens_pos * 0.65,
                color='#6A3D9A', alpha=0.25, edgecolor='none', zorder=3
            )

    # 蜂群散点对称抖动计算
    # 依据局部密度分配垂直抖动宽度，越密集处垂直展开越宽，边缘稀疏点贴近中轴
    dens_at_pts = kde(raw)
    dens_norm = dens_at_pts / np.max(kde(raw))
    # 使用伪随机交替方向形成对称蜂群轮廓
    jitter_amp = (1.0 - np.clip(dens_norm, 0.0, 1.0) * 0.55) * 0.23 + 0.03
    signs = np.where(np.arange(n_actual) % 2 == 0, 1.0, -1.0)
    # 引入受控的相位抖动，防止规则条纹感
    np.random.shuffle(signs)
    y_jitter = signs * np.random.uniform(0.05, 1.0, n_actual) ** 0.8 * jitter_amp

    # 散点颜色映射：按 log2FC 值在发散色谱上连续着色
    norm_vals = np.clip((raw + 1.0) / 2.0, 0.0, 1.0)
    for x_val, y_off, nv in zip(raw, y_jitter, norm_vals):
        if x_val < 0:
            pt_color = plt.cm.YlOrBr(0.35 + 0.45 * (1.0 + x_val))
            pt_alpha = 0.68 if direction in ('neg', 'neg_sparse') else 0.35
        else:
            pt_color = plt.cm.Purples(0.30 + 0.55 * x_val)
            pt_alpha = 0.68 if direction.startswith('pos') else 0.35
        ax_main.scatter(
            x_val, y0 + y_off,
            s=7.5, color=pt_color, alpha=pt_alpha,
            edgecolors='none', zorder=4
        )

# ==============================================================================
# 4. 顶刊版式坐标轴、刻度与底部方向指示箭头
# ==============================================================================
ax_main.spines['top'].set_visible(False)
ax_main.spines['right'].set_visible(False)
ax_main.spines['left'].set_color('#333333')
ax_main.spines['bottom'].set_color('#333333')
ax_main.spines['left'].set_linewidth(0.9)
ax_main.spines['bottom'].set_linewidth(0.9)

ax_main.set_yticks([])
xticks = [-1.00, -0.75, -0.50, -0.25, 0.00, 0.25, 0.50, 0.75, 1.00]
ax_main.set_xticks(xticks)
ax_main.set_xticklabels([f"{t:.2f}" for t in xticks], fontsize=10.5, color='#222222')
ax_main.tick_params(axis='x', length=4.5, width=0.9, pad=6, color='#333333')

# X轴主标题
ax_main.set_xlabel(r'$\log_2\mathrm{FC}$', fontsize=12.5, color='#111111', labelpad=12)

# 底部双向发散方向指示箭头（早孕期 / 晚孕期，严格居中对齐主图）
arrow_y = -0.138  # 使用 axes fraction 坐标绘制在底部空白区
# 左向箭头 (早孕期)
ax_main.annotate(
    '', xy=(-1.12, 0), xytext=(-0.02, 0),
    xycoords=('data', 'axes fraction'),
    textcoords=('data', 'axes fraction'),
    arrowprops=dict(
        arrowstyle='-|>,head_length=0.65,head_width=0.28',
        color='#CC7A14', lw=1.8, shrinkA=0, shrinkB=0
    ),
    annotation_clip=False
)
# 右向箭头 (晚孕期)
ax_main.annotate(
    '', xy=(1.12, 0), xytext=(0.02, 0),
    xycoords=('data', 'axes fraction'),
    textcoords=('data', 'axes fraction'),
    arrowprops=dict(
        arrowstyle='-|>,head_length=0.65,head_width=0.28',
        color='#5C3594', lw=1.8, shrinkA=0, shrinkB=0
    ),
    annotation_clip=False
)

# 周期文本标注
ax_main.text(
    -0.74, -0.165, '早孕期（枯水调控段）',
    transform=ax_main.get_xaxis_transform(),
    ha='center', va='top', fontsize=10.5, color='#B36A0F', fontweight='medium'
)
ax_main.text(
    0.78, -0.165, '晚孕期（汛前腾库段）',
    transform=ax_main.get_xaxis_transform(),
    ha='center', va='top', fontsize=10.5, color='#552E8A', fontweight='medium'
)

# 轻微网格辅助线（仅垂直，极浅）
ax_main.xaxis.grid(True, linestyle=':', linewidth=0.5, color='#CCCCCC', alpha=0.55, zorder=0)
ax_main.set_axisbelow(True)

fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")