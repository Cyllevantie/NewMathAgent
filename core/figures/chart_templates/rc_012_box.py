import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors

from core.figures.plot_utils import get_palette

# ----------------------------------------------------------------------------
# Fonts / global style
# ----------------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = [
    'Microsoft YaHei', 'SimHei', 'Noto Sans CJK SC',
    'WenQuanYi Micro Hei', 'PingFang SC', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['mathtext.fontset'] = 'cm'
plt.rcParams['axes.linewidth'] = 0.8

PALETTE = get_palette('auto')

np.random.seed(20240517)


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def make_bxp_stat(whislo, q1, med, q3, whishi, fliers=None):
    """Build a bxp stats dict from synthetic quantile knots."""
    if fliers is None:
        fliers = []
    probs = np.linspace(0.0, 1.0, 201)
    knots_p = [0.0, 0.25, 0.5, 0.75, 1.0]
    knots_v = [whislo, q1, med, q3, whishi]
    synth = np.interp(probs, knots_p, knots_v)
    return {
        'med': float(np.percentile(synth, 50)),
        'q1': float(np.percentile(synth, 25)),
        'q3': float(np.percentile(synth, 75)),
        'whislo': float(whislo),
        'whishi': float(whishi),
        'fliers': list(fliers),
        'label': '',
    }


def make_vertical_gradient(bottom_hex, top_hex='#ffffff', alpha_max=0.80):
    """Vertical white->tinted gradient RGB array (row 0 = top)."""
    n = 256
    c_top = np.array(mcolors.to_rgb(top_hex))
    c_bot = np.array(mcolors.to_rgb(bottom_hex))
    t = np.linspace(0.0, 1.0, n) ** 1.2
    alpha = (t * alpha_max).reshape(-1, 1, 1)
    grad = (1.0 - alpha) * c_top.reshape(1, 1, 3) + alpha * c_bot.reshape(1, 1, 3)
    grad = np.repeat(grad, 2, axis=1)
    return np.clip(grad, 0.0, 1.0)


# ----------------------------------------------------------------------------
# Panel specification: 海上风电场尾流损失与发电增益
# Each panel = one inflow-turbulence / array-spacing regime.
# Reference series: 传统间距基线; Comparison series: 优化偏航控制.
# ----------------------------------------------------------------------------
panels = [
    {
        'tag': '(a)',
        'header': '间距 5$D$ · 湍流低',
        'bg_bottom': PALETTE[0],
        'comp_face': PALETTE[1],
        'ylim': (4.0, 22.0),
        'yticks': [6, 10, 14, 18, 22],
        'p_line_y': 20.2,
        'p_text_y': 20.9,
        'p_text': r'$\mathit{P}$ = 0.048',
        'ref_stats': (5.2, 8.4, 10.9, 13.1, 17.6, []),
        'comp_stats': (6.4, 9.8, 12.6, 15.0, 19.4, []),
    },
    {
        'tag': '(b)',
        'header': '间距 7$D$ · 湍流中',
        'bg_bottom': PALETTE[2],
        'comp_face': PALETTE[3],
        'ylim': (2.0, 16.0),
        'yticks': [4, 7, 10, 13, 16],
        'p_line_y': 14.9,
        'p_text_y': 12.9,
        'p_text': r'$\mathit{P}$ = 0.023',
        'ref_stats': (3.1, 5.6, 7.4, 9.1, 12.4, []),
        'comp_stats': (4.2, 6.7, 8.9, 10.8, 14.0, [14.8, 2.6]),
    },
    {
        'tag': '(c)',
        'header': '间距 9$D$ · 湍流高',
        'bg_bottom': PALETTE[4],
        'comp_face': PALETTE[5],
        'ylim': (0.4, 12.0),
        'yticks': [2, 4, 6, 8, 10, 12],
        'p_line_y': 11.2,
        'p_text_y': 9.6,
        'p_text': r'$\mathit{P}$ < 0.001',
        'ref_stats': (1.2, 3.0, 4.4, 6.1, 8.6, [9.7]),
        'comp_stats': (2.1, 4.6, 6.5, 8.4, 10.9, []),
    },
]


# ----------------------------------------------------------------------------
# Figure
# ----------------------------------------------------------------------------
fig, axes = plt.subplots(1, 3, figsize=(9.6, 4.3), dpi=160)
plt.subplots_adjust(wspace=0.30, top=0.86, bottom=0.20, left=0.075, right=0.985)

xlim = (0.34, 2.66)
ref_face = '#c7cbd2'
edge_col = '#334155'
med_col = '#111827'

for ax, cfg in zip(axes, panels):
    ymin, ymax = cfg['ylim']
    ax.set_xlim(xlim)
    ax.set_ylim(ymin, ymax)

    # ---- gradient background --------------------------------------------
    grad = make_vertical_gradient(cfg['bg_bottom'], '#ffffff', alpha_max=0.55)
    ax.imshow(
        grad, aspect='auto',
        extent=[xlim[0], xlim[1], ymin, ymax],
        origin='upper', zorder=0
    )

    # ---- boxplots -------------------------------------------------------
    stat_ref = make_bxp_stat(*cfg['ref_stats'])
    stat_comp = make_bxp_stat(*cfg['comp_stats'])

    bxp_kw = dict(
        positions=[1, 2], widths=0.44, showfliers=True,
        patch_artist=True, manage_ticks=False,
        medianprops=dict(color=med_col, linewidth=1.35),
        whiskerprops=dict(color=edge_col, linewidth=0.95),
        capprops=dict(color=edge_col, linewidth=0.95),
        flierprops=dict(
            marker='o', markerfacecolor='none',
            markeredgecolor=edge_col, markersize=3.6, markeredgewidth=0.9
        ),
    )
    ax.bxp([stat_ref, stat_comp], **bxp_kw)

    # recolour boxes
    boxes = [p for p in ax.patches if hasattr(p, 'set_facecolor')]
    for b in boxes[:2]:
        b.set_edgecolor(edge_col)
        b.set_linewidth(0.9)
    if len(boxes) >= 1:
        boxes[0].set_facecolor(ref_face)
    if len(boxes) >= 2:
        boxes[1].set_facecolor(cfg['comp_face'])

    # ---- P-value bracket -------------------------------------------------
    ax.plot(
        [1, 1, 2, 2],
        [cfg['p_line_y'] - 0.30, cfg['p_line_y'], cfg['p_line_y'], cfg['p_line_y'] - 0.30],
        color='#475569', linewidth=0.75, clip_on=False
    )
    ax.text(
        1.5, cfg['p_text_y'], cfg['p_text'],
        ha='center', va='bottom', fontsize=8.2, color='#334155'
    )

    # ---- axes cosmetics --------------------------------------------------
    ax.set_xticks([1, 2])
    ax.set_xticklabels(['基线阵列', '偏航优化'], fontsize=8.8, color='#1f2937')
    ax.set_yticks(cfg['yticks'])
    ax.tick_params(axis='y', labelsize=8.5, colors='#334155', length=3, width=0.8)
    ax.tick_params(axis='x', colors='#334155', length=3, width=0.8)

    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color(edge_col)
    ax.spines['bottom'].set_color(edge_col)
    ax.spines['left'].set_linewidth(0.8)
    ax.spines['bottom'].set_linewidth(0.8)

    ax.grid(axis='y', linestyle='--', linewidth=0.6, color='#94a3b8', alpha=0.28)
    ax.set_axisbelow(True)

    # ---- panel tag (bold, left-aligned) ---------------------------------
    ax.text(
        -0.005, 1.045, cfg['tag'],
        transform=ax.transAxes, ha='left', va='bottom',
        fontsize=9.6, fontweight='bold', color='#111827'
    )
    ax.text(
        0.105, 1.045, cfg['header'],
        transform=ax.transAxes, ha='left', va='bottom',
        fontsize=8.6, color='#475569'
    )

# shared y-axis label on the left-most panel
axes[0].set_ylabel('尾流效率增益 Δη (%)', fontsize=9.4, color='#1f2937')

# shared x-axis label
fig.text(0.53, 0.035, '偏航控制策略 / 阵列配置', ha='center', va='center',
         fontsize=9.4, color='#1f2937')

# frameless legend
handles = [
    plt.Rectangle((0, 0), 1, 1, facecolor=ref_face, edgecolor=edge_col, linewidth=0.8),
    plt.Rectangle((0, 0), 1, 1, facecolor=PALETTE[3], edgecolor=edge_col, linewidth=0.8),
]
fig.legend(
    handles, ['基线阵列 (无偏航)', '优化偏航控制'],
    loc='upper center', bbox_to_anchor=(0.53, 0.965),
    ncol=2, frameon=False, fontsize=8.8, handlelength=1.4,
    columnspacing=1.8, handletextpad=0.6
)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')