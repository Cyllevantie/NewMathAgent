import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, Wedge
from matplotlib.path import Path
import matplotlib.patches as mpatches

# ==================== 原生动态配色接口 ====================
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except Exception:
    PALETTE = [
        '#7251A8', '#3C88A8', '#2B2F36',
        '#67B7C4', '#5CB78A', '#E8C758', '#E89595', '#4A5B54'
    ]
    CMAP = plt.get_cmap('viridis')

# 兜底：保证 PALETTE 至少 8 个颜色，避免索引越界
if len(PALETTE) < 8:
    _default = [
        '#7251A8', '#3C88A8', '#2B2F36',
        '#67B7C4', '#5CB78A', '#E8C758', '#E89595', '#4A5B54'
    ]
    PALETTE = list(PALETTE) + _default[len(PALETTE):8]
PALETTE = tuple(PALETTE)

# ==================== 全局字体与画布配置 ====================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
np.random.seed(42)


def hex_to_rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return '#{:02x}{:02x}{:02x}'.format(
        int(np.clip(rgb[0], 0, 1) * 255),
        int(np.clip(rgb[1], 0, 1) * 255),
        int(np.clip(rgb[2], 0, 1) * 255),
    )


def lighten_color(hex_color, factor=0.35):
    r, g, b = hex_to_rgb(hex_color)
    r = r + (1.0 - r) * factor
    g = g + (1.0 - g) * factor
    b = b + (1.0 - b) * factor
    return rgb_to_hex((r, g, b))


def draw_ribbon(ax, theta1_a, theta2_a, theta1_b, theta2_b, r_inner, color, alpha=0.55, zorder=2):
    """绘制和弦连接带（使用二次/三次贝塞尔曲线平滑连接两段圆弧）"""
    n_pts = 30
    t_a = np.linspace(theta1_a, theta2_a, n_pts)
    t_b = np.linspace(theta1_b, theta2_b, n_pts)

    arc_a = np.column_stack([np.cos(t_a) * r_inner, np.sin(t_a) * r_inner])
    arc_b = np.column_stack([np.cos(t_b) * r_inner, np.sin(t_b) * r_inner])

    p_a1 = arc_a[0]
    p_a2 = arc_a[-1]
    p_b2 = arc_b[-1]
    p_b1 = arc_b[0]

    ctrl_r = r_inner * 0.12
    mid_a1_b1 = 0.5 * (theta1_a + theta1_b)
    mid_a2_b2 = 0.5 * (theta2_a + theta2_b)

    c1 = np.array([np.cos(mid_a1_b1) * ctrl_r, np.sin(mid_a1_b1) * ctrl_r])
    c2 = np.array([np.cos(mid_a2_b2) * ctrl_r, np.sin(mid_a2_b2) * ctrl_r])

    s = np.linspace(0, 1, 25)
    bez1 = (
        ((1 - s) ** 3)[:, None] * p_a2
        + (3 * (1 - s) ** 2 * s)[:, None] * c1
        + (3 * (1 - s) * s ** 2)[:, None] * c1
        + (s ** 3)[:, None] * p_b1
    )
    bez2 = (
        ((1 - s) ** 3)[:, None] * p_b2
        + (3 * (1 - s) ** 2 * s)[:, None] * c2
        + (3 * (1 - s) * s ** 2)[:, None] * c2
        + (s ** 3)[:, None] * p_a1
    )

    poly_pts = np.vstack([arc_a, bez1[1:-1], arc_b[::-1], bez2[1:-1]])
    patch = Polygon(
        poly_pts, closed=True,
        facecolor=color, edgecolor='none',
        alpha=alpha, zorder=zorder
    )
    ax.add_patch(patch)


def draw_grouped_chord_with_bars():
    fig = plt.figure(figsize=(10.2, 7.2), dpi=200, facecolor='#FFFFFF')
    gs = fig.add_gridspec(1, 2, width_ratios=[1.85, 0.55], wspace=0.02,
                          left=0.02, right=0.98, top=0.96, bottom=0.04)
    ax = fig.add_subplot(gs[0, 0])
    ax_leg = fig.add_subplot(gs[0, 1])

    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_facecolor('#FFFFFF')
    ax_leg.axis('off')
    ax_leg.set_facecolor('#FFFFFF')

    # ==================== 原创科研数据：高铁客流预测与准点率诊断 ====================
    drivers = [
        '客流强度', '降水', '温度', '风速', '日照时数',
        '道岔状态', '接触网压', '轨道几何', '列车定员', '调度间隔'
    ]
    n_drivers = len(drivers)

    group_names = ['京沪高铁', '沪宁城际', '京广高铁']
    group_colors = [PALETTE[0], PALETTE[1], PALETTE[2]]

    region_names = ['华北区段', '华东区段', '华中区段', '华南区段']
    region_colors = [PALETTE[3], PALETTE[4], PALETTE[5], PALETTE[1]]

    n_outer = 20
    rng = np.random.RandomState(42)
    bar_values = np.array([
        5.4, 6.8, 5.7, 5.0, 4.6, 4.4, 6.3, 8.1, 5.4, 5.6,
        4.3, 6.6, 4.9, 5.1, 5.3, 4.7, 6.6, 7.1, 4.6, 4.8
    ])
    node_codes = [
        'K-NT-2', 'K-NT-1', 'T-CT-2', 'T-CT-1', 'W-NT-2',
        'W-NT-1', 'D-CT-2', 'D-CT-1', 'G-NT-2', 'G-NT-1',
        'S-CT-2', 'S-CT-1', 'C-NT-2', 'C-NT-1', 'R-CT-2',
        'R-CT-1', 'P-NT-2', 'P-NT-1', 'J-CT-2', 'J-CT-1'
    ]
    node_groups = [
        0, 0, 1, 1, 2,
        2, 0, 0, 1, 1,
        2, 2, 0, 0, 1,
        1, 2, 2, 0, 1
    ]

    # ==================== 几何半径参数 ====================
    r_chord = 0.46
    r_inner_ring_in, r_inner_ring_out = 0.45, 0.53
    r_mid_ring_in, r_mid_ring_out = 0.555, 0.62
    r_bar_base = 0.68
    r_bar_max_h = 0.32

    # ==================== 角度分配 ====================
    total_outer_angle = 2 * np.pi
    outer_gap_frac = 0.0025
    outer_gap = outer_gap_frac * total_outer_angle
    outer_span = (total_outer_angle - n_outer * outer_gap) / n_outer

    outer_edges = []
    cur_angle = np.pi / 2 - outer_span * 0.5
    for i in range(n_outer):
        a0 = cur_angle - outer_span / 2
        a1 = cur_angle + outer_span / 2
        outer_edges.append((a0, a1, cur_angle))
        cur_angle += outer_span + outer_gap

    driver_span = (2 * np.pi - n_drivers * 0.045) / n_drivers
    driver_gap = 0.045
    driver_edges = []
    cur_d_a = np.pi / 2 + 0.15
    for i in range(n_drivers):
        a0 = cur_d_a - driver_span / 2
        a1 = cur_d_a + driver_span / 2
        driver_edges.append((a0, a1, cur_d_a))
        cur_d_a += driver_span + driver_gap

    # ==================== 1. 绘制和弦连接带 ====================
    driver_targets = [
        [0, 1, 2], [3, 4, 5], [6, 7, 8], [9, 10, 11], [12, 13, 14],
        [15, 16, 17], [18, 19, 0], [1, 3, 5], [7, 9, 11], [13, 15, 17]
    ]
    driver_ribbon_colors = [
        PALETTE[0], PALETTE[1], PALETTE[2], PALETTE[3], PALETTE[4],
        PALETTE[5], PALETTE[6], PALETTE[7], PALETTE[0], PALETTE[1]
    ]

    outer_chord_offsets = np.zeros(n_outer)
    driver_chord_offsets = np.zeros(n_drivers)

    for d_idx in range(n_drivers):
        d_a0, d_a1, _ = driver_edges[d_idx]
        d_total = d_a1 - d_a0
        targets = driver_targets[d_idx]
        n_t = len(targets)
        seg_d = d_total / n_t

        for t_i, o_idx in enumerate(targets):
            da0 = d_a0 + t_i * seg_d
            da1 = da0 + seg_d * 0.85

            o_a0, o_a1, _ = outer_edges[o_idx]
            o_total = o_a1 - o_a0
            anchor_len = o_total * 0.55
            center_o = 0.5 * (o_a0 + o_a1)
            oa0 = center_o - anchor_len * 0.5
            oa1 = center_o + anchor_len * 0.5

            rib_color = lighten_color(group_colors[node_groups[o_idx]], 0.25)
            draw_ribbon(
                ax, da0, da1, oa0, oa1,
                r_inner=r_chord,
                color=rib_color,
                alpha=0.52,
                zorder=2 + (d_idx % 3) * 0.1
            )

    for d_idx in range(n_drivers):
        d_a0, d_a1, _ = driver_edges[d_idx]
        target_d = (d_idx + 3) % n_drivers
        td_a0, td_a1, _ = driver_edges[target_d]
        mid1 = 0.5 * (d_a0 + d_a1)
        mid2 = 0.5 * (td_a0 + td_a1)
        draw_ribbon(
            ax, mid1 - 0.03, mid1 + 0.03,
            mid2 - 0.03, mid2 + 0.03,
            r_inner=r_chord * 0.96,
            color=region_colors[d_idx % len(region_colors)],
            alpha=0.30,
            zorder=1.8
        )

    # ==================== 2. 内圈驱动因子环 ====================
    for i, (a0, a1, mid_a) in enumerate(driver_edges):
        theta1, theta2 = np.degrees(a0), np.degrees(a1)
        wedge_color = '#3A3F47' if i % 2 == 0 else '#4F5661'
        w = Wedge((0, 0), r_inner_ring_out, theta1, theta2,
                  width=r_inner_ring_out - r_inner_ring_in,
                  facecolor=wedge_color, edgecolor='white', lw=1.2, zorder=5)
        ax.add_patch(w)

        r_txt = r_inner_ring_in - 0.055
        tx = np.cos(mid_a) * r_txt
        ty = np.sin(mid_a) * r_txt
        deg = np.degrees(mid_a) % 360
        rot = deg - 180 if 90 < deg < 270 else deg
        ha = 'right' if 90 < deg < 270 else 'left'
        ax.text(tx, ty, drivers[i], ha=ha, va='center',
                fontsize=7.5, fontweight='bold', color='#222222',
                rotation=rot, rotation_mode='anchor', zorder=8)

    # ==================== 3. 中圈区段环 ====================
    # 将 4 个区段均匀分布到中圈
    n_regions = len(region_names)
    region_span = (2 * np.pi - n_regions * 0.06) / n_regions
    region_gap = 0.06
    cur_r_a = np.pi / 2
    region_edges = []
    for i in range(n_regions):
        a0 = cur_r_a - region_span / 2
        a1 = cur_r_a + region_span / 2
        region_edges.append((a0, a1, cur_r_a))
        cur_r_a += region_span + region_gap

    for i, (a0, a1, mid_a) in enumerate(region_edges):
        theta1, theta2 = np.degrees(a0), np.degrees(a1)
        w = Wedge((0, 0), r_mid_ring_out, theta1, theta2,
                  width=r_mid_ring_out - r_mid_ring_in,
                  facecolor=region_colors[i], edgecolor='white',
                  lw=1.5, alpha=0.92, zorder=6)
        ax.add_patch(w)

        r_txt = 0.5 * (r_mid_ring_in + r_mid_ring_out)
        tx = np.cos(mid_a) * r_txt
        ty = np.sin(mid_a) * r_txt
        deg = np.degrees(mid_a) % 360
        rot = deg - 180 if 90 < deg < 270 else deg
        ax.text(tx, ty, region_names[i], ha='center', va='center',
                fontsize=8.5, fontweight='bold', color='white',
                rotation=rot, rotation_mode='anchor', zorder=9)

    # ==================== 4. 外圈柱状图轨道 + 节点 ====================
    max_val = bar_values.max()
    for i, (a0, a1, mid_a) in enumerate(outer_edges):
        # 轨道背景
        theta1, theta2 = np.degrees(a0), np.degrees(a1)
        track = Wedge((0, 0), r_bar_base + r_bar_max_h, theta1, theta2,
                      width=r_bar_max_h + 0.02,
                      facecolor='#F0F2F5', edgecolor='none',
                      alpha=0.7, zorder=3)
        ax.add_patch(track)

        # 柱高
        h = (bar_values[i] / max_val) * r_bar_max_h
        gidx = node_groups[i]
        bar_color = group_colors[gidx]
        bar = Wedge((0, 0), r_bar_base + h, theta1, theta2,
                    width=h, facecolor=bar_color, edgecolor='white',
                    lw=0.8, alpha=0.95, zorder=4)
        ax.add_patch(bar)

        # 数值标签
        r_val = r_bar_base + h + 0.03
        vx = np.cos(mid_a) * r_val
        vy = np.sin(mid_a) * r_val
        ax.text(vx, vy, f'{bar_values[i]:.1f}', ha='center', va='center',
                fontsize=6.5, color='#333333', zorder=10)

        # 节点编号（更外层）
        r_code = r_bar_base + r_bar_max_h + 0.11
        cx = np.cos(mid_a) * r_code
        cy = np.sin(mid_a) * r_code
        deg = np.degrees(mid_a) % 360
        rot = deg - 180 if 90 < deg < 270 else deg
        ha = 'right' if 90 < deg < 270 else 'left'
        ax.text(cx, cy, node_codes[i], ha=ha, va='center',
                fontsize=6.0, color='#555555',
                rotation=rot, rotation_mode='anchor', zorder=10)

    # ==================== 5. 图例 ====================
    legend_handles = []
    for i, gname in enumerate(group_names):
        legend_handles.append(mpatches.Patch(color=group_colors[i], label=gname))
    for i, rname in enumerate(region_names):
        legend_handles.append(mpatches.Patch(color=region_colors[i], label=rname))

    ax_leg.legend(handles=legend_handles, loc='center left',
                  frameon=False, fontsize=10.5, title='分组与区段',
                  title_fontsize=11.5, handlelength=1.6, labelspacing=0.95)

    # 轴范围（紧凑贴合外圈节点标签，消除多余大白边）
    ax.set_xlim(-1.32, 1.32)
    ax.set_ylim(-1.32, 1.32)

    plt.savefig('rc_020_chord_r1.png', dpi=200, bbox_inches='tight', pad_inches=0.14,
                facecolor='#FFFFFF')
    plt.close(fig)


if __name__ == '__main__':
    draw_grouped_chord_with_bars()