import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from core.figures.plot_utils import get_palette

np.random.seed(2024)

PALETTE = get_palette('auto')

# ---------------------------------------------------------------------------
# Synthetic data: Public-health communication intervention policy effects
# Two deployment channels (Community Outreach vs. Digital Media) across
# 12 population sub-groups. Stacked shares (sum to 100 per row) describe
# behavioural response states, ordered from "no response" to "full adoption".
# ---------------------------------------------------------------------------

groups = [
    "Rural Seniors 65+",
    "Urban Seniors 65+",
    "Low-Income Families",
    "Night-Shift Workers",
    "College Students",
    "Healthcare Workers",
    "Primary-Care Patients",
    "Factory Employees",
    "Parents of Minors",
    "Migrant Workers",
    "Public-Service Staff",
    "Retail Clerks",
]

# Response states, ordered outer -> inner on the LEFT channel,
# inner -> outer on the RIGHT channel (mirrored butterfly).
states = [
    "No Exposure",
    "Passive Recall",
    "Information Only",
    "Partial Compliance",
    "Full Compliance",
    "Active Advocacy",
]

# Left panel: Community Outreach (% shares, outermost -> innermost)
data_left = np.array([
    [18, 22, 24, 16, 14,  6],
    [12, 18, 26, 20, 17,  7],
    [20, 24, 22, 15, 13,  6],
    [25, 20, 21, 14, 12,  8],
    [10, 16, 25, 22, 19,  8],
    [ 6, 12, 20, 24, 25, 13],
    [ 9, 15, 24, 23, 20,  9],
    [16, 21, 23, 17, 15,  8],
    [ 7, 14, 22, 25, 22, 10],
    [22, 23, 20, 15, 12,  8],
    [ 8, 13, 21, 24, 23, 11],
    [19, 22, 23, 16, 13,  7],
], dtype=float)

# Right panel: Digital Media (% shares, innermost -> outermost)
data_right = np.array([
    [12, 20, 24, 20, 16,  8],
    [15, 22, 25, 18, 13,  7],
    [10, 18, 23, 22, 18,  9],
    [ 8, 16, 22, 24, 20, 10],
    [22, 26, 24, 15,  9,  4],
    [30, 28, 22, 12,  6,  2],
    [18, 24, 24, 18, 11,  5],
    [11, 18, 24, 22, 17,  8],
    [16, 22, 24, 20, 13,  5],
    [ 9, 17, 23, 23, 19,  9],
    [20, 25, 23, 17, 10,  5],
    [13, 20, 24, 21, 15,  7],
], dtype=float)

# Normalise to exactly 100 (guard against rounding)
data_left = data_left / data_left.sum(axis=1, keepdims=True) * 100.0
data_right = data_right / data_right.sum(axis=1, keepdims=True) * 100.0

# ---------------------------------------------------------------------------
# Figure construction — strict white-ground, top-journal aesthetic
# ---------------------------------------------------------------------------
fig = plt.figure(figsize=(7.2, 4.6), dpi=150, facecolor='white')
ax = fig.add_axes([0.16, 0.11, 0.72, 0.84], facecolor='white')

n_rows = len(groups)
bar_h = 0.60
y_pos = np.arange(n_rows)[::-1]  # top row = first group

# 6 distinct palette colours (states)
state_colors = [PALETTE[i] for i in range(6)]

# Left channel — grow from centre (x=0) outward to -100,
# outermost state painted on the far left (largest accumulation).
left_acc = np.zeros(n_rows)
for i in range(len(states)):
    w = data_left[:, i]
    ax.barh(
        y_pos, -w, left=-left_acc, height=bar_h,
        color=state_colors[i], edgecolor='none', align='center',
        zorder=2,
    )
    left_acc += w

# Right channel — grow from centre (x=0) outward to +100.
right_acc = np.zeros(n_rows)
for i in range(len(states)):
    w = data_right[:, i]
    ax.barh(
        y_pos, w, left=right_acc, height=bar_h,
        color=state_colors[i], edgecolor='none', align='center',
        zorder=2,
    )
    right_acc += w

# ---- Axes styling ---------------------------------------------------------
ax.set_xlim(-118, 118)
ax.set_ylim(-0.75, n_rows - 0.25)

ax.set_xticks([-100, -80, -60, -40, -20, 0, 20, 40, 60, 80, 100])
ax.set_xticklabels(
    ['100', '80', '60', '40', '20', '0', '20', '40', '60', '80', '100'],
    fontsize=8.5, color='#334155'
)
ax.tick_params(axis='x', length=0, pad=4)
ax.set_yticks([])

ax.set_axisbelow(True)
ax.xaxis.grid(True, linestyle='--', linewidth=0.5, color='#94a3b8', alpha=0.28)
ax.yaxis.grid(False)

for spine in ['top', 'right', 'left']:
    ax.spines[spine].set_visible(False)
ax.spines['bottom'].set_color('#334155')
ax.spines['bottom'].set_linewidth(0.8)

# Central divider
ax.axvline(0, color='#64748b', linewidth=0.9, zorder=3)

# ---- Centre group labels (white pill for readability) ---------------------
for y, lbl in zip(y_pos, groups):
    ax.text(
        0, y, lbl, ha='center', va='center',
        fontsize=8.6, color='#1e293b', fontweight='medium',
        bbox=dict(facecolor='white', edgecolor='none', pad=1.6),
        zorder=4,
    )

# ---- Channel headers ------------------------------------------------------
ax.text(-112, n_rows - 0.45, 'Community Outreach',
        ha='left', va='bottom', fontsize=9.0, color='#334155',
        fontweight='semibold')
ax.text(112, n_rows - 0.45, 'Digital Media',
        ha='right', va='bottom', fontsize=9.0, color='#334155',
        fontweight='semibold')

# ---- Bottom axis label ----------------------------------------------------
ax.text(0, -1.35, 'Share of Respondents (%)',
        ha='center', va='top', fontsize=9.2, color='#334155')

# ---- Frameless legend on the right ---------------------------------------
handles = [mpatches.Patch(facecolor=state_colors[i], edgecolor='none')
           for i in range(len(states))]
leg = ax.legend(
    handles, states,
    loc='center left', bbox_to_anchor=(1.06, 0.5),
    frameon=False, fontsize=8.5, handlelength=1.1, handleheight=1.1,
    labelspacing=0.55, borderaxespad=0.0,
)
for txt in leg.get_texts():
    txt.set_color('#334155')

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')