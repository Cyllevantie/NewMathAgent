import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Arc
from core.figures.plot_utils import get_palette

# ----------------------------------------------------------------------
# 0. Deterministic setup & palette
# ----------------------------------------------------------------------
np.random.seed(20240517)
PALETTE = get_palette('auto')

# ----------------------------------------------------------------------
# 1. Figure & axes (Taylor diagram in first quadrant)
# ----------------------------------------------------------------------
fig = plt.figure(figsize=(7.2, 4.4), facecolor='white')
ax = fig.add_axes([0.05, 0.13, 0.52, 0.80])
ax.set_aspect('equal')
ax.axis('off')
ax.set_facecolor('white')

R_MAX = 1.55
theta = np.linspace(0.0, np.pi / 2.0, 400)

# Outer boundary arc + radial axes
arc_x = R_MAX * np.cos(theta)
arc_y = R_MAX * np.sin(theta)
ax.plot(arc_x, arc_y, color='#334155', lw=0.9, zorder=3)
ax.plot([0.0, R_MAX], [0.0, 0.0], color='#334155', lw=0.8, zorder=3)
ax.plot([0.0, 0.0], [0.0, R_MAX], color='#334155', lw=0.8, zorder=3)

# Subtle dashed radial grid (standard deviation)
for r_grid in [0.5, 1.0, 1.5]:
    t = np.linspace(0.0, np.pi / 2.0, 200)
    ax.plot(r_grid * np.cos(t), r_grid * np.sin(t),
            color='#94a3b8', ls='--', lw=0.5, alpha=0.28, zorder=1)

# Correlation isolines (dashed, light)
corr_isos = [0.30, 0.55, 0.75, 0.90, 0.97]
for Rc in corr_isos:
    ang = np.arccos(Rc)
    t = np.linspace(0.0, ang, 150)
    # iso-correlation line is a radius-vector at angle acos(Rc)
    ax.plot([0.0, R_MAX * np.cos(ang)],
            [0.0, R_MAX * np.sin(ang)],
            color='#94a3b8', ls=':', lw=0.55, alpha=0.35, zorder=1)

# Outer correlation tick labels
for Rc, label in [(0.30, '0.30'), (0.55, '0.55'), (0.75, '0.75'),
                  (0.90, '0.90'), (0.97, '0.97')]:
    ang = np.arccos(Rc)
    lx = (R_MAX + 0.09) * np.cos(ang)
    ly = (R_MAX + 0.09) * np.sin(ang)
    ax.text(lx, ly, label, fontsize=8.5, ha='center', va='center',
            color='#334155')

# Bottom axis ticks
for rv, lbl in [(0.5, '0.5'), (1.0, '1.0'), (1.5, '1.5')]:
    ax.plot([rv, rv], [0.0, 0.03], color='#334155', lw=0.8, zorder=3)
    ax.text(rv, -0.05, lbl, fontsize=8.5, ha='center', va='top',
            color='#334155')

ax.text(0.78, -0.15, '归一化标准差  σ / σref', fontsize=9.0,
        ha='center', va='top', color='#0f172a')
ax.text(1.05, 1.05, '相关系数 R', fontsize=9.0, rotation=-45,
        ha='center', va='center', color='#0f172a')

# ----------------------------------------------------------------------
# 2. Synthetic model performance data (brand-new domain labels)
# ----------------------------------------------------------------------
# (label, R, sigma_norm, color_index, marker, size)
models = [
    ('参考观测场',          1.00, 1.00, 0, '*', 130),
    ('EDL-GPR 本文',        0.965, 1.02, 1, 'D', 70),
    ('ConvLSTM',            0.940, 0.96, 2, 'o', 58),
    ('LightGBM',            0.925, 1.21, 3, 's', 58),
    ('Random Forest',       0.885, 0.84, 4, '^', 62),
    ('Ridge 线性基线',       0.820, 1.28, 5, 'v', 62),
]

for label, Rc, s_norm, cidx, mk, sz in models:
    px = s_norm * Rc
    py = s_norm * np.sqrt(max(0.0, 1.0 - Rc ** 2))
    ax.scatter([px], [py],
               c=PALETTE[cidx], marker=mk, s=sz,
               edgecolors='#1e293b' if cidx == 0 else 'none',
               linewidths=0.7, zorder=6 - cidx * 0.2 if False else 5,
               label=label)

# Legend (frameless)
leg = ax.legend(loc='upper right', bbox_to_anchor=(0.90, 0.94),
                frameon=False, fontsize=8.0, handletextpad=0.5,
                borderaxespad=0.0, labelspacing=0.35)
for txt in leg.get_texts():
    txt.set_color('#0f172a')

ax.set_xlim(-0.05, R_MAX + 0.22)
ax.set_ylim(-0.20, R_MAX + 0.20)

# ----------------------------------------------------------------------
# 3. Right-hand clean statistical table (frameless, white ground)
# ----------------------------------------------------------------------
tab = fig.add_axes([0.62, 0.13, 0.36, 0.80])
tab.axis('off')
tab.set_xlim(0.0, 1.0)
tab.set_ylim(0.0, 1.0)

# Horizontal rules top & bottom (thin, dark)
tab.plot([0.02, 0.98], [0.94, 0.94], color='#334155', lw=0.7)
tab.plot([0.02, 0.98], [0.10, 0.10], color='#334155', lw=0.7)

# Column headers
headers = [
    (0.06, '模型'),
    (0.44, 'R'),
    (0.62, 'σ/σref'),
    (0.79, 'NRMSE'),
    (0.93, 'KGE'),
]
for hx, ht in headers:
    tab.text(hx, 0.86, ht, fontsize=8.5, fontweight='bold',
             ha='center', va='center', color='#0f172a')

# Table rows (consistent with catalogue above)
rows = [
    ('参考观测场',        '1.000', '1.00', '0.000', '1.000', 0, False),
    ('EDL-GPR 本文',      '0.965', '1.02', '0.212', '0.978', 1, True),
    ('ConvLSTM',         '0.940', '0.96', '0.331', '0.961', 2, False),
    ('LightGBM',         '0.925', '1.21', '0.398', '0.934', 3, False),
    ('Random Forest',    '0.885', '0.84', '0.472', '0.903', 4, False),
    ('Ridge 线性基线',    '0.820', '1.28', '0.704', '0.851', 5, False),
]

y_rows = np.linspace(0.75, 0.18, len(rows))
for (name, r_s, s_s, e_s, k_s, cidx, bold), yc in zip(rows, y_rows):
    tab.text(0.06, yc, name, fontsize=8.2,
             fontweight='bold' if bold else 'normal',
             ha='left', va='center', color='#0f172a')
    for xpos, val in zip([0.44, 0.62, 0.79, 0.93],
                         [r_s, s_s, e_s, k_s]):
        tab.text(xpos, yc, val, fontsize=8.2,
                 fontweight='bold' if bold else 'normal',
                 ha='center', va='center', color='#0f172a')

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')