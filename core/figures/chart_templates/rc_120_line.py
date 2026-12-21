import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.lines import Line2D
from matplotlib.gridspec import GridSpec

# 引入平台原生动态配色接口
from core.figures.plot_utils import get_palette, get_colormap

# 全局字体与出版级样式配置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['savefig.facecolor'] = '#FFFFFF'

# 固定随机种子
np.random.seed(42)

# 获取原生调色板与色标
PALETTE = get_palette('auto')
CMAP = get_colormap()


def build_spectral_colormap(palette, cmap, n_stops=256):
    """
    结合离散主色 PALETTE[0..5] 构建从青蓝绿到暖黄橙的平滑顺序色图，
    用于光伏风电多尺度预测误差谱密度曲线族着色。
    """
    try:
        # 提取 PALETTE 前6个离散主色作为渐变色锚点
        anchor_hex = [palette[i] for i in range(6)]
        # 校正色调方向：确保从冷色(青绿)过渡到暖色(黄橙)
        stop_colors = [
            '#4E9C99',  # 浅青绿
            anchor_hex[0],
            anchor_hex[1],
            anchor_hex[2],
            anchor_hex[3],
            '#D9B44A',  # 暖黄
            '#E58F52',  # 暖橙
        ]
        cmap_custom = LinearSegmentedColormap.from_list(
            'pv_wind_spectral', stop_colors, N=n_stops
        )
    except Exception:
        # 安全回退至原生 CMAP
        cmap_custom = cmap
    return cmap_custom


SPECTRAL_CMAP = build_spectral_colormap(PALETTE, CMAP)

# =============================================================================
# 1. 合成原创科研数据：光伏风电出力预测模型多指标评测（多尺度预测误差谱）
# =============================================================================
# 参数序列：预测时域特征尺度 52 min 至 152 min（步长 4 min，共 26 条工况曲线）
scales = np.arange(52, 153, 4)
n_curves = len(scales)

# 对数频率坐标：10^-1 Hz 到 10^3 Hz（对应多分辨率小波分解频段）
freqs = np.logspace(-1, 3, 25)
log_f = np.log10(freqs)

curves_y = []
for idx, scale in enumerate(scales):
    # 峰值中心随预测时域尺度增大沿对数频率轴右移
    center_log_f = -0.68 + 0.145 * idx
    # 峰值幅值随不确定性累积呈指数衰减
    amp = 0.0462 * np.exp(-0.0245 * idx)
    # 谱峰展宽
    sigma = 0.50 + 0.0085 * idx

    # 对数高斯主峰 + 右侧长尾非对称偏度项
    delta = log_f - center_log_f
    main_peak = amp * np.exp(-0.5 * (delta / sigma) ** 2)
    asymmetry = 1.0 + 0.085 * np.maximum(delta, 0.0) * (idx / 12.0)

    # 高频预测背景噪声基底（随多步预测误差累积而抬升）
    bg_floor = (0.00045 + 0.00033 * idx) * ((freqs / 1000.0) ** 0.58)

    # 极微弱的平滑合成观测扰动（保证曲线自然且无锯齿）
    ripple = 0.00018 * np.sin(2.2 * log_f + 0.35 * idx) * np.exp(-0.03 * idx)

    y = main_peak * asymmetry + bg_floor + ripple
    # 约束在物理合理正值区间
    y = np.clip(y, 1.5e-5, 0.0468)
    curves_y.append(y)

# =============================================================================
# 2. 画布布局与出版级视觉层次
# =============================================================================
fig = plt.figure(figsize=(11.8, 5.9), dpi=200)
gs = GridSpec(
    1, 1,
    figure=fig,
    left=0.105, right=0.745,
    bottom=0.145, top=0.940,
    wspace=0.0, hspace=0.0
)
ax = fig.add_subplot(gs[0, 0])

# 构造离散渐变色序列（严格取自 SPECTRAL_CMAP 与 PALETTE 锚点）
sample_positions = np.linspace(0.04, 0.96, n_curves)
curve_colors = [SPECTRAL_CMAP(p) for p in sample_positions]

# 绘制 26 条点线族曲线（空心圆标记 + 细实线，还原参考图视觉质感）
legend_handles = []
for idx, (scale, y_vals, color) in enumerate(zip(scales, curves_y, curve_colors)):
    ax.plot(
        freqs, y_vals,
        color=color,
        linewidth=1.05,
        marker='o',
        markersize=4.2,
        markerfacecolor='#FFFFFF',
        markeredgecolor=color,
        markeredgewidth=1.15,
        alpha=0.96,
        zorder=3 + (idx % 5)
    )
    # 构建与曲线完全一致的自定义图例句柄
    handle = Line2D(
        [0], [0],
        color=color,
        linewidth=1.05,
        marker='o',
        markersize=4.2,
        markerfacecolor='#FFFFFF',
        markeredgecolor=color,
        markeredgewidth=1.15,
        label=f'{scale} min'
    )
    legend_handles.append(handle)

# 坐标轴尺度与范围设置
ax.set_xscale('log')
ax.set_xlim(1e-1, 1e3)
ax.set_ylim(0.0, 0.0485)

# X轴对数刻度与次刻度格式
ax.xaxis.set_major_locator(ticker.LogLocator(base=10.0, numticks=5))
ax.xaxis.set_major_formatter(
    ticker.FuncFormatter(lambda val, pos: f'$10^{{{int(np.round(np.log10(val)))}}}$')
)
ax.xaxis.set_minor_locator(
    ticker.LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=10)
)
ax.xaxis.set_minor_formatter(ticker.NullFormatter())

# Y轴线性刻度
ax.yaxis.set_major_locator(ticker.MultipleLocator(0.01))
ax.yaxis.set_major_formatter(ticker.FormatStrFormatter('%.2f'))
ax.yaxis.set_minor_locator(ticker.NullLocator())

# 顶刊纯净版式：去除冗余上右框线，保留左底框线
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['left'].set_color('#222222')
ax.spines['bottom'].set_color('#222222')
ax.spines['left'].set_linewidth(1.0)
ax.spines['bottom'].set_linewidth(1.0)

# 刻度参数配置
ax.tick_params(
    axis='both', which='major',
    direction='out',
    length=4.8, width=1.0,
    colors='#222222',
    labelsize=10.5,
    pad=6
)
ax.tick_params(
    axis='x', which='minor',
    direction='out',
    length=2.6, width=0.75,
    colors='#555555'
)

# 坐标轴中文与物理量标签
ax.set_xlabel('归一化频率 (Hz)', fontsize=12.5, color='#111111', labelpad=8)
ax.set_ylabel('预测误差谱密度 $\\chi_{\\mathrm{err}}\'\'$ (MW$^2$/Hz)', fontsize=12.5, color='#111111', labelpad=10)

# 图例置入画布右侧安全区（双列排布，无边框，零遮挡）
legend = ax.legend(
    handles=legend_handles,
    labels=[h.get_label() for h in legend_handles],
    loc='upper left',
    bbox_to_anchor=(1.025, 1.01),
    ncol=2,
    frameon=False,
    fontsize=8.6,
    handlelength=1.65,
    handletextpad=0.45,
    columnspacing=1.35,
    labelspacing=0.42,
    borderaxespad=0.0
)
for text in legend.get_texts():
    text.set_color('#222222')

# 安全保存输出
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)