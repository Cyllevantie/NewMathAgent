import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.path import Path
from core.figures.plot_utils import get_palette

# ---------------------------------------------------------------
# Deterministic synthetic data — 「流域水库防洪与生态流量评估」
# ---------------------------------------------------------------
np.random.seed(20240711)

PALETTE = get_palette('auto')

# Columns of the alluvial diagram
COL_A = ['丰水年', '平水年', '枯水年']                # inflow regimes
COL_B = ['防洪调度', '兴利调度', '生态调度']          # operation modes
COL_C = ['达标', '临界', '不达标']                   # assessment levels

# Base populations (person·episodes / 1000)
A_vals = np.array([420, 315, 265])                    # sum = 1000
B_vals = np.array([285, 330, 385])                    # sum = 1000
C_vals = np.array([512, 268, 220])                    # sum = 1000

# Flow A -> B (rows: A, cols: B) — columns sum to B_vals, rows sum to A_vals
A2B = np.array([
    [175, 145, 100],   # 丰水年
    [ 85, 120, 110],   # 平水年
    [ 25,  65, 175],   # 枯水年
])
assert np.all(A2B.sum(axis=0) == B_vals) and np.all(A2B.sum(axis=1) == A_vals)

# Flow B -> C (rows: B, cols: C) — columns sum to C_vals, rows sum to B_vals
B2C = np.array([
    [196,  62,  27],   # 防洪调度
    [170,  98,  62],   # 兴利调度
    [146, 108, 131],   # 生态调度
])
# Adjust to exactly match C_vals
B2C[0, 0] = 200
B2C[0, 1] = 58
B2C[0, 2] = 27
B2C[1, 2] = 62
B2C[2, 1] = 112
B2C[2, 2] = 127
B2C[2, 0] = 146
B2C[1, 0] = 166
B2C[0, 0] = 200
B2C[0, 1] = 58
B2C[0, 2] = 27
B2C[1, 0] = 166
B2C[1, 1] = 102
B2C[1, 2] = 62
B2C[2, 0] = 146
B2C[2, 1] = 108
B2C[2, 2] = 131
assert np.all(B2C.sum(axis=0) == C_vals) and np.all(B2C.sum(axis=1) == B_vals)

# ---------------------------------------------------------------
# Figure setup — pure white, no internal title
# ---------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=150)
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')

ax.set_xlim(0, 10)
ax.set_ylim(0, 10)
ax.axis('off')

# Column positions and widths
col_x = [0.8, 4.6, 8.4]
col_w = 1.1

top_y = 9.0
bottom_y = 1.0
total_h = top_y - bottom_y

# ---------------------------------------------------------------
# Alluvial ribbon helper
# ---------------------------------------------------------------
def ribbon(x1, y1b, y1t, x2, y2b, y2t, color, alpha=0.5, zorder=2):
    """Smooth cubic Bezier ribbon from left block span to right block span."""
    xm = 0.5 * (x1 + x2)
    verts = [
        (x1, y1b),
        (xm, y1b), (xm, y2b), (x2, y2b),
        (x2, y2t),
        (xm, y2t), (xm, y1t), (x1, y1t),
        (x1, y1b),
    ]
    codes = [
        Path.MOVETO,
        Path.CURVE4, Path.CURVE4, Path.CURVE4,
        Path.LINETO,
        Path.CURVE4, Path.CURVE4, Path.CURVE4,
        Path.CLOSEPOLY,
    ]
    ax.add_patch(patches.PathPatch(
        Path(verts, codes), facecolor=color, edgecolor='none',
        alpha=alpha, zorder=zorder, antialiased=True))

# ---------------------------------------------------------------
# Compute vertical positions (top-down stacking)
# ---------------------------------------------------------------
def stack(heights, top):
    ys = []
    cur = top
    for h in heights:
        cur -= h
        ys.append(cur)
    return ys  # bottom of each block

hA = total_h * A_vals / A_vals.sum()
hB = total_h * B_vals / B_vals.sum()
hC = total_h * C_vals / C_vals.sum()

yA = stack(hA, top_y)
yB = stack(hB, top_y)
yC = stack(hC, top_y)

# ---------------------------------------------------------------
# Draw ribbons: A -> B
# ---------------------------------------------------------------
# For each source block, walk its allocations top-down;
# for each destination block, fill from its top down.
src_cursor = [yA[i] + hA[i] for i in range(len(A_vals))]   # current top of source
dst_cursor = [yB[j] + hB[j] for j in range(len(B_vals))]   # current top of dest

# Iterate destination-major to keep dest ribbons orderly
for j in range(len(B_vals)):
    for i in range(len(A_vals)):
        v = A2B[i, j]
        if v <= 0:
            continue
        r = total_h * v / A_vals.sum()
        # source span (from top of remaining source)
        s_top = src_cursor[i]
        s_bot = s_top - r
        src_cursor[i] = s_bot
        # dest span (from top of remaining dest)
        d_top = dst_cursor[j]
        d_bot = d_top - r
        dst_cursor[j] = d_bot
        ribbon(col_x[0] + col_w, s_bot, s_top,
               col_x[1], d_bot, d_top,
               color=PALETTE[i], alpha=0.45, zorder=2)

# ---------------------------------------------------------------
# Draw ribbons: B -> C
# ---------------------------------------------------------------
src_cursor_b = [yB[i] + hB[i] for i in range(len(B_vals))]
dst_cursor_c = [yC[j] + hC[j] for j in range(len(C_vals))]

for j in range(len(C_vals)):
    for i in range(len(B_vals)):
        v = B2C[i, j]
        if v <= 0:
            continue
        r = total_h * v / B_vals.sum()
        s_top = src_cursor_b[i]
        s_bot = s_top - r
        src_cursor_b[i] = s_bot
        d_top = dst_cursor_c[j]
        d_bot = d_top - r
        dst_cursor_c[j] = d_bot
        ribbon(col_x[1] + col_w, s_bot, s_top,
               col_x[2], d_bot, d_top,
               color=PALETTE[i], alpha=0.45, zorder=2)

# ---------------------------------------------------------------
# Draw node blocks (columns) — palette-coded, thin dark edge
# ---------------------------------------------------------------
def draw_column(x, ys, hs, vals, labels, colors):
    for i in range(len(vals)):
        rect = patches.Rectangle(
            (x, ys[i]), col_w, hs[i],
            facecolor=colors[i], edgecolor='#334155',
            linewidth=0.8, zorder=5)
        ax.add_patch(rect)
        yc = ys[i] + hs[i] / 2.0
        share = 100.0 * vals[i] / vals.sum()
        ax.text(x + col_w / 2.0, yc + 0.16,
                f'n = {vals[i]}', ha='center', va='center',
                fontsize=8.6, color='#111827', zorder=10)
        ax.text(x + col_w / 2.0, yc - 0.16,
                f'{share:.1f}%', ha='center', va='center',
                fontsize=8.6, color='#111827', zorder=10)

draw_column(col_x[0], yA, hA, A_vals, COL_A,
            [PALETTE[0], PALETTE[1], PALETTE[2]])
draw_column(col_x[1], yB, hB, B_vals, COL_B,
            [PALETTE[0], PALETTE[1], PALETTE[2]])
draw_column(col_x[2], yC, hC, C_vals, COL_C,
            [PALETTE[0], PALETTE[1], PALETTE[2]])

# ---------------------------------------------------------------
# Column headers (kept frameless, left-aligned)
# ---------------------------------------------------------------
header_y = top_y + 0.30
headers = ['来水情势', '调度模式', '评估等级']
for x, h in zip(col_x, headers):
    ax.text(x + col_w / 2.0, header_y, h,
            ha='center', va='bottom',
            fontsize=9.5, fontweight='bold', color='#111827')

# ---------------------------------------------------------------
# Legend (frameless) — palette-coded by source block
# ---------------------------------------------------------------
legend_handles = [
    patches.Patch(facecolor=PALETTE[i], edgecolor='#334155',
                  linewidth=0.6, label=lbl)
    for i, lbl in enumerate(COL_A)
]
leg = ax.legend(handles=legend_handles,
                loc='lower center',
                bbox_to_anchor=(0.5, -0.06),
                ncol=3, frameon=False,
                handlelength=1.2, handleheight=0.9,
                columnspacing=1.8, fontsize=8.6,
                labelcolor='#111827')
leg.set_zorder(20)

# ---------------------------------------------------------------
# Subtle dashed gridlines for readability (behind data)
# ---------------------------------------------------------------
ax.set_axisbelow(True)
for yg in np.linspace(bottom_y, top_y, 5):
    ax.plot([0.4, 9.7], [yg, yg],
            linestyle=(0, (3, 3)), linewidth=0.5,
            color='#94A3B8', alpha=0.28, zorder=0)

# Thin crisp dark axis frame — but no tick marks (diagram)
for spine in ['left', 'right', 'top', 'bottom']:
    ax.spines[spine].set_visible(False)

# ---------------------------------------------------------------
# Save
# ---------------------------------------------------------------
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')