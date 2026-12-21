import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from scipy.interpolate import make_interp_spline

# 动态配色接口（带安全回退，确保纯自包含可执行）
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except Exception:
    PALETTE = [
        '#1b9e77', '#d95f02', '#7570b3', '#e7298a',
        '#66a61e', '#e6ab02', '#a6761d', '#666666'
    ]
    CMAP = plt.cm.viridis

# 字体与全局出版级样式配置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['xtick.major.width'] = 0.8
plt.rcParams['ytick.major.width'] = 0.8
plt.rcParams['xtick.direction'] = 'out'
plt.rcParams['ytick.direction'] = 'out'

np.random.seed(42)


def build_rcs_curve(x_grid, ref_x, beta, k_shape=2.5, asymmetry=0.0):
    """
    生成平滑限制性立方样条（RCS）剂量-反应曲线及95%置信区间
    在 ref_x 处 HR = 1.0，向两端呈非线性上升，并带平滑渐宽的标准误
    """
    # 使用平滑双曲余弦/幂函数组合构造严格的RCS形态
    dx = x_grid - ref_x
    scale = (x_grid.max() - x_grid.min()) * 0.28
    u = dx / scale
    # 非线性样条核响应
    y_spline = beta * (
        (np.sqrt(u**2 + 0.15) - np.sqrt(0.15)) +
        asymmetry * (np.maximum(u, 0)**1.6) / 2.2
    )
    hr = np.exp(y_spline)

    # 95% CI 半宽（随偏离参考点距离平滑增大）
    se = 0.095 * (np.abs(u)**0.92 + 0.14)
    ci_low = np.exp(np.log(hr) - 1.96 * se)
    ci_high = np.exp(np.log(hr) + 1.96 * se)
    return hr, ci_low, ci_high


def build_inset_curve(x_vals, ref_x, beta, asym):
    """生成子面板左上角局部放大/边际响应小窗曲线"""
    x_fine = np.linspace(x_vals[0], x_vals[-1], 160)
    dx = x_fine - ref_x
    scale = (x_fine.max() - x_fine.min()) * 0.30
    u = dx / scale
    y_spline = beta * (
        (np.sqrt(u**2 + 0.18) - np.sqrt(0.18)) +
        asym * (np.maximum(u, 0)**1.5) / 2.0
    )
    hr = np.exp(y_spline)
    se = 0.09 * (np.abs(u)**0.90 + 0.15)
    ci_low = np.exp(np.log(hr) - 1.96 * se)
    ci_high = np.exp(np.log(hr) + 1.96 * se)
    return x_fine, hr, ci_low, ci_high


# ==================== 画布与 GridSpec 布局 ====================
fig = plt.figure(figsize=(11.5, 8.2), facecolor='#FFFFFF', dpi=200)
gs = GridSpec(
    2, 2,
    figure=fig,
    left=0.075, right=0.965,
    bottom=0.085, top=0.945,
    wspace=0.30, hspace=0.36
)

# 4个子面板配置（原创科研题材：光伏风电出力预测模型多指标评测）
panels_cfg = [
    {
        'col': 'c0', 'label': 'RMSE (m/s)',
        'xlim': (10, 70), 'xticks': [10, 20, 30, 40, 50, 60, 70],
        'ylim': (0, 2.35), 'yticks': [0, 1, 2],
        'ref_x': 22.0, 'beta': 0.72, 'asym': 0.35,
        'inset_x': np.linspace(10, 65, 160), 'inset_ref': 24.0,
        'inset_ylim': (0.55, 2.65), 'inset_yticks': [1.0, 2.0],
        'inset_xticks': [25, 50],
        'p_nonlin': '0.002', 'p_overall': '< 0.001'
    },
    {
        'col': 'c1', 'label': 'MAE (m/s)',
        'xlim': (10, 55), 'xticks': [15, 30, 45, 60],
        'ylim': (0, 2.35), 'yticks': [0, 1, 2],
        'ref_x': 21.0, 'beta': 0.78, 'asym': 0.22,
        'inset_x': np.linspace(10, 52, 160), 'inset_ref': 23.0,
        'inset_ylim': (0.55, 2.65), 'inset_yticks': [1.0, 2.0],
        'inset_xticks': [15, 30, 45],
        'p_nonlin': '< 0.001', 'p_overall': '< 0.001'
    },
    {
        'col': 'c2', 'label': 'MAPE (%)',
        'xlim': (10, 115), 'xticks': [20, 40, 60, 80, 100],
        'ylim': (0, 2.15), 'yticks': [0, 1, 2],
        'ref_x': 22.0, 'beta': 0.62, 'asym': -0.20,
        'inset_x': np.linspace(10, 110, 160), 'inset_ref': 18.0,
        'inset_ylim': (0.35, 1.70), 'inset_yticks': [0.6, 1.2],
        'inset_xticks': [40, 80],
        'p_nonlin': '< 0.001', 'p_overall': '< 0.001'
    },
    {
        'col': 'c3', 'label': 'Bias (m/s)',
        'xlim': (0.70, 1.95), 'xticks': [0.8, 1.0, 1.2, 1.4, 1.6, 1.8],
        'ylim': (0, 3.05), 'yticks': [0, 1, 2, 3],
        'ref_x': 1.25, 'beta': 0.68, 'asym': -0.35,
        'inset_x': np.linspace(0.70, 1.90, 160), 'inset_ref': 1.22,
        'inset_ylim': (0.65, 2.65), 'inset_yticks': [1.0, 2.0],
        'inset_xticks': [1.0, 1.5],
        'p_nonlin': '< 0.001', 'p_overall': '< 0.001'
    }
]

for idx, cfg in enumerate(panels_cfg):
    ax = fig.add_subplot(gs[idx // 2, idx % 2])
    color = PALETTE[idx % len(PALETTE)]

    # 主曲线计算
    x_main = np.linspace(cfg['xlim'][0], cfg['xlim'][1], 240)
    hr, ci_low, ci_high = build_rcs_curve(
        x_main, cfg['ref_x'], cfg['beta'], asymmetry=cfg['asym']
    )

    # 绘制参考线 (HR = 1.0)
    ax.axhline(1.0, color='#333333', linestyle='--', linewidth=1.05, zorder=1)

    # 绘制95%置信区间带与主曲线
    ax.fill_between(
        x_main, ci_low, ci_high,
        color=color, alpha=0.24, linewidth=0, zorder=2
    )
    ax.plot(x_main, hr, color=color, linewidth=2.1, zorder=3)

    # 坐标轴范围与刻度
    ax.set_xlim(cfg['xlim'])
    ax.set_ylim(cfg['ylim'])
    ax.set_xticks(cfg['xticks'])
    ax.set_yticks(cfg['yticks'])
    ax.tick_params(axis='both', labelsize=9.5, colors='#222222', pad=3)
    ax.set_xlabel(cfg['label'], fontsize=11.0, color='#111111', labelpad=4)
    if idx % 2 == 0:
        ax.set_ylabel('HR (95% CI)', fontsize=11.0, color='#111111', labelpad=4)

    # 顶部去除上、右框线，保持纯净顶刊风格
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)

    # 面板左上角标题“死亡”位置替换为原创评测目标标签
    ax.text(
        0.04, 0.90, '失效风险',
        transform=ax.transAxes,
        fontsize=10.5, fontweight='semibold', color='#222222',
        ha='left', va='center'
    )

    # 右上角 P 值统计标注（严格留足空间，零重叠）
    ax.text(
        0.50, 0.74, f'$P_{{nonlinear}}$ = {cfg["p_nonlin"]}',
        transform=ax.transAxes,
        fontsize=10.0, color='#111111', ha='left', va='center'
    )
    ax.text(
        0.50, 0.57, f'$P_{{overall}}$ {cfg["p_overall"]}',
        transform=ax.transAxes,
        fontsize=10.0, color='#111111', ha='left', va='center'
    )

    # ==================== 嵌入式局部放大边际子面板 ====================
    inset_bounds = [0.15, 0.67, 0.34, 0.27]
    ax_in = ax.inset_axes(inset_bounds)
    in_x, in_hr, in_lo, in_hi = build_inset_curve(
        cfg['inset_x'], cfg['inset_ref'], cfg['beta'] * 0.92, cfg['asym']
    )

    ax_in.axhline(1.0, color='#333333', linestyle=':', linewidth=0.95, zorder=1)
    ax_in.fill_between(in_x, in_lo, in_hi, color=color, alpha=0.26, linewidth=0, zorder=2)
    ax_in.plot(in_x, in_hr, color=color, linewidth=1.45, zorder=3)

    ax_in.set_xlim(cfg['inset_x'][0], cfg['inset_x'][-1])
    ax_in.set_ylim(cfg['inset_ylim'])
    ax_in.set_xticks(cfg['inset_xticks'])
    ax_in.set_yticks(cfg['inset_yticks'])
    ax_in.tick_params(axis='both', labelsize=7.8, length=2.5, pad=2, colors='#222222')
    ax_in.spines['top'].set_visible(False)
    ax_in.spines['right'].set_visible(False)
    ax_in.spines['left'].set_linewidth(0.65)
    ax_in.spines['bottom'].set_linewidth(0.65)
    ax_in.patch.set_alpha(0.0)

# 保存图片
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()