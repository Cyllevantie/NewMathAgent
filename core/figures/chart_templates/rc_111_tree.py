import numpy as np
import matplotlib.pyplot as plt
from core.figures.plot_utils import get_palette

PALETTE = get_palette('auto')

plt.rcParams['font.sans-serif'] = [
    'SimHei', 'Microsoft YaHei', 'WenQuanYi Micro Hei',
    'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False


def polar_to_cart(theta, r):
    return r * np.cos(theta), r * np.sin(theta)


def draw_arc(ax, r, th1, th2, color, lw=0.9, alpha=1.0, zorder=2):
    t0, t1 = min(th1, th2), max(th1, th2)
    if t1 - t0 < 1e-4:
        return
    npt = max(8, int((t1 - t0) * 180 / np.pi * 2))
    t = np.linspace(t0, t1, npt)
    x, y = polar_to_cart(t, r)
    ax.plot(x, y, color=color, lw=lw, alpha=alpha,
            solid_capstyle='butt', zorder=zorder)


def draw_branch(ax, th_p, r_p, th_c, r_c, color, lw=0.85, alpha=1.0, zorder=2):
    draw_arc(ax, r_p, th_p, th_c, color, lw=lw, alpha=alpha, zorder=zorder)
    x1, y1 = polar_to_cart(th_c, r_p)
    x2, y2 = polar_to_cart(th_c, r_c)
    ax.plot([x1, x2], [y1, y2], color=color, lw=lw, alpha=alpha,
            solid_capstyle='round', zorder=zorder)


def build_subtree(leaf_thetas, r_inner, r_outer, rng):
    """Return list of (th_parent, r_parent, th_child, r_child) branches."""
    branches = []

    def rec(i0, i1, r_parent, depth):
        n = i1 - i0
        if n == 1:
            return leaf_thetas[i0], r_outer
        if n == 2:
            split = i0 + 1
        else:
            ratio = rng.uniform(0.42, 0.58)
            split = i0 + int(max(1, min(n - 1, round(n * ratio))))
        th_mid = 0.5 * (leaf_thetas[i0] + leaf_thetas[i1 - 1])
        frac = np.log2(max(2, n)) / np.log2(max(4, n))
        r_node = r_parent + (r_outer - r_parent) * (1.0 - 0.62 * frac)
        r_node = np.clip(r_node + rng.uniform(-0.006, 0.006),
                         r_parent + 0.004, r_outer - 0.012)
        th_l, r_l = rec(i0, split, r_node, depth + 1)
        th_r, r_r = rec(split, i1, r_node, depth + 1)
        branches.append((th_mid, r_node, th_l, r_l))
        branches.append((th_mid, r_node, th_r, r_r))
        return th_mid, r_node

    rec(0, len(leaf_thetas), r_inner, 0)
    return branches


def main():
    rng = np.random.default_rng(2024)

    # ---------------------------------------------------------
    # Synthetic reservoir-basin metrics
    # ---------------------------------------------------------
    # 8 watershed groups (each a "reservoir basin sub-basin")
    basins = [
        ('B1 上游干流', 22),
        ('B2 西支库群', 18),
        ('B3 东支库群', 26),
        ('B4 中游控制站', 20),
        ('B5 下游平原', 16),
        ('B6 南岸支流', 24),
        ('B7 北岸支流', 14),
        ('B8 尾闾湿地', 10),
    ]
    n_total = sum(b[1] for b in basins)

    total_angle = 2 * np.pi * 0.985
    th_start = np.deg2rad(100)
    th_end = th_start - total_angle

    basins_meta = []
    cur = th_start
    for bi, (bname, n) in enumerate(basins):
        dth = total_angle * n / n_total
        th_hi, th_lo = cur, cur - dth
        pitch = dth / n
        leaf_thetas = np.linspace(th_hi - 0.5 * pitch, th_lo + 0.5 * pitch, n)

        # Innermost ring (Ring 1): flood-regulation performance categories
        # 0 = 优 (excellent), 1 = 良 (good), 2 = 中 (moderate), 3 = 差 (poor)
        perf = []
        block_plan = rng.choice([0, 1, 2, 3], p=[0.18, 0.32, 0.32, 0.18])
        for k in range(n):
            if k % max(3, n // 4) == 0:
                block_plan = rng.choice([0, 1, 2, 3], p=[0.20, 0.30, 0.30, 0.20])
            val = block_plan
            if rng.random() < 0.12:
                val = int(rng.choice([0, 1, 2, 3]))
            perf.append(val)

        # Middle ring (Ring 2): ecological flow satisfaction class
        # continuous-like value in [0,1], binned later
        eco = []
        base = rng.uniform(0.2, 0.8)
        for k in range(n):
            base = 0.7 * base + 0.3 * rng.uniform(0.15, 0.9)
            eco.append(np.clip(base + rng.normal(0, 0.06), 0.0, 1.0))

        # Outer ring (Ring 3): multi-objective tradeoff score (normalized)
        tradeoff = []
        for k in range(n):
            tradeoff.append(np.clip(eco[k] * 0.6 + perf[k] / 3.0 * 0.3
                                    + rng.normal(0, 0.10), 0.0, 1.0))

        basins_meta.append({
            'name': bname, 'n': n,
            'th_hi': th_hi, 'th_lo': th_lo,
            'theta': 0.5 * (th_hi + th_lo),
            'leaf_thetas': leaf_thetas,
            'perf': np.array(perf),
            'eco': np.array(eco),
            'tradeoff': np.array(tradeoff),
        })
        cur = th_lo

    # ---------------------------------------------------------
    # Radii layout (inner -> outer)
    # ---------------------------------------------------------
    r_root = 0.10
    r_clade_root = 0.26
    r_leaf = 0.54

    r_ring1_in, r_ring1_out = 0.58, 0.66
    r_ring2_in, r_ring2_out = 0.70, 0.78
    r_ring3_in, r_ring3_out = 0.82, 0.90

    # ---------------------------------------------------------
    # Figure (explicit left tree canvas + right legend/colorbar zone, zero overlap)
    # ---------------------------------------------------------
    fig = plt.figure(figsize=(8.6, 5.4), dpi=150, facecolor='#FFFFFF')
    ax = fig.add_axes([0.02, 0.04, 0.62, 0.92])
    ax.set_facecolor('#FFFFFF')
    ax.set_aspect('equal')
    ax.axis('off')

    # ---------------------------------------------------------
    # Tree backbone (root -> clade roots)
    # ---------------------------------------------------------
    # Sort clades by theta to keep angular order
    clades_sorted = sorted(basins_meta, key=lambda c: -c['theta'])
    clade_root_rs = np.linspace(r_clade_root - 0.06, r_clade_root + 0.06,
                                len(clades_sorted))

    # Simple backbone: root -> two arcs -> clade roots
    mid_mask = len(clades_sorted) // 2
    left_group = clades_sorted[:mid_mask]
    right_group = clades_sorted[mid_mask:]

    r_backbone = r_root + 0.06

    left_th_mid = 0.5 * (left_group[0]['theta'] + left_group[-1]['theta'])
    right_th_mid = 0.5 * (right_group[0]['theta'] + right_group[-1]['theta'])

    # Root arcs from r_root to r_backbone
    draw_arc(ax, r_root, left_th_mid, right_th_mid, PALETTE[0], lw=1.1, zorder=3)
    for th in (left_th_mid, right_th_mid):
        x1, y1 = polar_to_cart(th, r_root)
        x2, y2 = polar_to_cart(th, r_backbone)
        ax.plot([x1, x2], [y1, y2], color=PALETTE[0], lw=1.1, zorder=3)

    # Backbone arcs covering left and right groups
    if len(left_group) > 1:
        draw_arc(ax, r_backbone, left_group[0]['theta'], left_group[-1]['theta'],
                 PALETTE[0], lw=1.0, zorder=3)
    if len(right_group) > 1:
        draw_arc(ax, r_backbone, right_group[0]['theta'], right_group[-1]['theta'],
                 PALETTE[0], lw=1.0, zorder=3)

    # Connect backbone to clade roots
    for i, c in enumerate(clades_sorted):
        r_cr = clade_root_rs[i]
        th_bb = left_th_mid if i < mid_mask else right_th_mid
        draw_arc(ax, r_backbone, th_bb, c['theta'], PALETTE[0], lw=0.95, zorder=3)
        x1, y1 = polar_to_cart(c['theta'], r_backbone)
        x2, y2 = polar_to_cart(c['theta'], r_cr)
        ax.plot([x1, x2], [y1, y2], color=PALETTE[0], lw=0.95, zorder=3)

    # ---------------------------------------------------------
    # Sub-trees per basin clade
    # ---------------------------------------------------------
    for i, c in enumerate(clades_sorted):
        r_cr = clade_root_rs[i]
        branches = build_subtree(c['leaf_thetas'], r_cr, r_leaf, rng)
        for (thp, rp, thc, rc) in branches:
            draw_branch(ax, thp, rp, thc, rc, PALETTE[0], lw=0.85, zorder=2)

    # ---------------------------------------------------------
    # Ring 1: flood-regulation performance (4 colors categorical)
    # ---------------------------------------------------------
    perf_colors = [PALETTE[0], PALETTE[1], PALETTE[2], PALETTE[3]]
    perf_labels = ['优', '良', '中', '差']

    # Draw as annular wedges
    for c in basins_meta:
        ths = c['leaf_thetas']
        pitch = (c['th_hi'] - c['th_lo']) / c['n']
        for th, p in zip(ths, c['perf']):
            t0 = th - 0.5 * pitch * 0.96
            t1 = th + 0.5 * pitch * 0.96
            th_arc = np.linspace(min(t0, t1), max(t0, t1), 12)
            x_in, y_in = polar_to_cart(th_arc, r_ring1_in)
            x_out, y_out = polar_to_cart(th_arc[::-1], r_ring1_out)
            xs = np.concatenate([x_in, x_out])
            ys = np.concatenate([y_in, y_out])
            ax.fill(xs, ys, color=perf_colors[p], edgecolor='#FFFFFF',
                    linewidth=0.4, zorder=2)

    # ---------------------------------------------------------
    # Ring 2: ecological-flow satisfaction (continuous colormap)
    # ---------------------------------------------------------
    # Use a simple green sequential colormap derived from PALETTE[1]
    import matplotlib.colors as mcolors
    from matplotlib import cm
    eco_cmap = mcolors.LinearSegmentedColormap.from_list(
        'eco_seq', ['#F5F7FA', PALETTE[1]])
    eco_norm = mcolors.Normalize(vmin=0.0, vmax=1.0)

    for c in basins_meta:
        ths = c['leaf_thetas']
        pitch = (c['th_hi'] - c['th_lo']) / c['n']
        for th, v in zip(ths, c['eco']):
            t0 = th - 0.5 * pitch * 0.96
            t1 = th + 0.5 * pitch * 0.96
            th_arc = np.linspace(min(t0, t1), max(t0, t1), 12)
            x_in, y_in = polar_to_cart(th_arc, r_ring2_in)
            x_out, y_out = polar_to_cart(th_arc[::-1], r_ring2_out)
            xs = np.concatenate([x_in, x_out])
            ys = np.concatenate([y_in, y_out])
            ax.fill(xs, ys, color=eco_cmap(eco_norm(v)),
                    edgecolor='#FFFFFF', linewidth=0.4, zorder=2)

    # ---------------------------------------------------------
    # Ring 3: multi-objective tradeoff score (diverging colormap)
    # ---------------------------------------------------------
    tr_cmap = mcolors.LinearSegmentedColormap.from_list(
        'tr_div', [PALETTE[3], '#FFFFFF', PALETTE[0]])
    tr_norm = mcolors.Normalize(vmin=0.0, vmax=1.0)

    for c in basins_meta:
        ths = c['leaf_thetas']
        pitch = (c['th_hi'] - c['th_lo']) / c['n']
        for th, v in zip(ths, c['tradeoff']):
            t0 = th - 0.5 * pitch * 0.96
            t1 = th + 0.5 * pitch * 0.96
            th_arc = np.linspace(min(t0, t1), max(t0, t1), 12)
            x_in, y_in = polar_to_cart(th_arc, r_ring3_in)
            x_out, y_out = polar_to_cart(th_arc[::-1], r_ring3_out)
            xs = np.concatenate([x_in, x_out])
            ys = np.concatenate([y_in, y_out])
            ax.fill(xs, ys, color=tr_cmap(tr_norm(v)),
                    edgecolor='#FFFFFF', linewidth=0.4, zorder=2)

    # ---------------------------------------------------------
    # Ring perimeter outlines (subtle)
    # ---------------------------------------------------------
    for r in (r_ring1_in, r_ring1_out, r_ring2_in, r_ring2_out,
              r_ring3_in, r_ring3_out):
        th = np.linspace(th_end, th_start, 600)
        x, y = polar_to_cart(th, r)
        ax.plot(x, y, color='#334155', lw=0.5, alpha=0.5, zorder=4)

    # ---------------------------------------------------------
    # Basin labels along outer rim
    # ---------------------------------------------------------
    for c in basins_meta:
        th = c['theta']
        r_label = r_ring3_out + 0.07
        x, y = polar_to_cart(th, r_label)
        # rotate text radially
        deg = np.rad2deg(th)
        if deg > 90 and deg < 270:
            deg_rot = deg + 180
        else:
            deg_rot = deg
        ax.text(x, y, c['name'],
                fontsize=7.5, color='#334155',
                ha='center', va='center',
                rotation=deg_rot, rotation_mode='anchor',
                zorder=5)

    # ---------------------------------------------------------
    # Legend (frameless, bottom-right)
    # ---------------------------------------------------------
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D

    legend_handles = []

    # Tree backbone
    legend_handles.append(Line2D([0], [0], color=PALETTE[0], lw=1.0,
                                 label='系统发育骨干 (Phylogeny)'))
    # Ring 1 categories
    for i, lbl in enumerate(perf_labels):
        legend_handles.append(Patch(facecolor=perf_colors[i],
                                    edgecolor='#FFFFFF', label=f'防洪等级 · {lbl}'))
    # Ring 2 & 3 noted as colored strips
    legend_handles.append(Patch(facecolor=eco_cmap(eco_norm(0.85)),
                                edgecolor='#FFFFFF', label='生态流量满足度 (连续)'))
    legend_handles.append(Patch(facecolor=tr_cmap(tr_norm(0.85)),
                                edgecolor='#FFFFFF', label='多目标权衡得分 (连续)'))

    leg = ax.legend(handles=legend_handles, loc='upper left',
                    bbox_to_anchor=(1.04, 0.95),
                    frameon=False, fontsize=8.0,
                    handlelength=1.3, handleheight=0.95,
                    labelspacing=0.60, borderaxespad=0.0)

    # ---------------------------------------------------------
    # Small colorbar for Rings 2 & 3 (frameless, cleanly below legend)
    # ---------------------------------------------------------
    cax2 = fig.add_axes([0.70, 0.14, 0.016, 0.24])
    cb2 = plt.colorbar(cm.ScalarMappable(norm=eco_norm, cmap=eco_cmap),
                       cax=cax2, orientation='vertical')
    cb2.set_ticks([0.0, 0.5, 1.0])
    cb2.set_ticklabels(['0', '0.5', '1.0'])
    cb2.ax.tick_params(labelsize=7.0, length=2, width=0.5,
                       colors='#334155')
    cb2.outline.set_linewidth(0.5)
    cb2.outline.set_edgecolor('#334155')
    cax2.set_ylabel('生态流量满足度', fontsize=7.5, color='#334155',
                    labelpad=4)

    cax3 = fig.add_axes([0.84, 0.14, 0.016, 0.24])
    cb3 = plt.colorbar(cm.ScalarMappable(norm=tr_norm, cmap=tr_cmap),
                       cax=cax3, orientation='vertical')
    cb3.set_ticks([0.0, 0.5, 1.0])
    cb3.set_ticklabels(['0', '0.5', '1.0'])
    cb3.ax.tick_params(labelsize=7.0, length=2, width=0.5,
                       colors='#334155')
    cb3.outline.set_linewidth(0.5)
    cb3.outline.set_edgecolor('#334155')
    cax3.set_ylabel('多目标权衡得分', fontsize=7.5, color='#334155',
                    labelpad=4)

    ax.set_xlim(-1.18, 1.18)
    ax.set_ylim(-1.18, 1.18)

    fig.savefig('out.svg', bbox_inches='tight', pad_inches=0.14, facecolor='white')


if __name__ == '__main__':
    main()