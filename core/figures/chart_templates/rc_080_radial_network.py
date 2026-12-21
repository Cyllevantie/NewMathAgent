import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge

from core.figures.plot_utils import get_palette

# ---------------------------------------------------------------------------
# Deterministic synthetic dataset: Li-ion battery cycle life & thermal stability
# ---------------------------------------------------------------------------
np.random.seed(20240517)

PALETTE = get_palette('auto')

# Axis scaling helpers
R_INNER = 0.85          # inner scaffold radius
R_NODE_HUB = 1.55       # category hub radius (nodes / spokes originate here)
R_BAR_BASE = 2.10       # radial start of bars
BAR_RADIAL_W = 0.34     # radial thickness of each circular bar
BAR_RADIAL_GAP = 0.16   # radial gap between stacked bar rings
N_RINGS = 3             # number of concentric bar rings

# Category definitions:
#   (english_tag, chinese_label, anchor_angle_deg, color_index, n_items)
CATEGORIES = [
    ("Cathode",   "正极材料退化",  28, 0, 5),
    ("Anode",     "负极析锂",      82, 1, 6),
    ("SEI",       "SEI 膜演化",   140, 2, 7),
    ("Thermal",   "热失控起始",   196, 3, 5),
    ("Electrolyte", "电解液分解", 252, 4, 6),
    ("Gas",       "产气与膨胀",   312, 5, 5),
]

# Per-category sub-labels (crisp, domain-specific) and three metrics per sub-item:
#   - cycle life retention (% of nominal life)
#   - thermal onset temperature (°C, normalized)
#   - impedance growth rate (normalized)
SUBLABELS = {
    "Cathode":     ["NCM811", "NMC622", "LFP", "NCA", "LMO"],
    "Anode":       ["Graphite", "Si-C", "SiOx", "Hard C", "Li-metal", "Blend"],
    "SEI":         ["EC-DMC", "FEC-2%", "VC-1%", "LiF-rich", "Li2CO3", "LiOH", "ROCO2Li"],
    "Thermal":     ["Onset 90°C", "Onset 120°C", "Onset 150°C", "Propagation", "Vent"],
    "Electrolyte": ["DMC", "EMC", "DEC", "LiPF6", "LiBF4", "LiTFSI"],
    "Gas":         ["CO2", "CO", "H2", "C2H4", "Puffing"],
}

fig, ax = plt.subplots(figsize=(7.2, 6.6), dpi=150)
ax.set_aspect('equal')
ax.axis('off')
fig.patch.set_facecolor('white')
ax.set_facecolor('white')

cx, cy = 0.0, 0.0

# Inner scaffold ring (subtle, thin dashed/dark)
theta_full = np.linspace(0, 2 * np.pi, 360)
ax.plot(R_INNER * np.cos(theta_full), R_INNER * np.sin(theta_full),
        color='#94a3b8', lw=0.6, ls=(0, (2, 3)), zorder=1)

# Central hub anchor
ax.scatter([cx], [cy], s=42, color='#334155', zorder=5, edgecolors='white',
           linewidths=1.2)

# ---------------------------------------------------------------------------
# Draw radial network + concentric rounded bars for each category
# ---------------------------------------------------------------------------
for tag, label, anchor_deg, cidx, n_items in CATEGORIES:
    color = PALETTE[cidx]
    anchor_rad = np.deg2rad(anchor_deg)

    # Category hub node position
    hx = R_NODE_HUB * np.cos(anchor_rad)
    hy = R_NODE_HUB * np.sin(anchor_rad)

    # Spoke from center hub to category node (thin, colored)
    ax.plot([cx, hx], [cy, hy], color=color, lw=1.1, alpha=0.9, zorder=2)

    # Small inner node where spokes emerge near center
    sc_r = 0.42
    ax.plot([cx, sc_r * np.cos(anchor_rad)],
            [cy, sc_r * np.sin(anchor_rad)],
            color=color, lw=1.4, zorder=2)

    # Category hub node marker
    ax.scatter([hx], [hy], s=58, color=color, zorder=6,
               edgecolors='white', linewidths=1.0)

    # ---- Category angle span for sub-bars ----
    span_deg = min(46, 7.5 * n_items)
    ang_hi = anchor_deg + span_deg / 2.0
    ang_lo = anchor_deg - span_deg / 2.0
    angles = np.linspace(ang_hi, ang_lo, n_items)

    # Deterministic synthetic metrics per sub-item (scaled to [0.25, 1.0])
    sublabels = SUBLABELS[tag]
    rng = np.random.RandomState(1000 + cidx * 17 + int(anchor_deg))

    lifetimes = np.clip(rng.normal(0.78, 0.14, n_items), 0.28, 0.99)
    thermal = np.clip(rng.normal(0.70, 0.16, n_items), 0.25, 0.98)
    impedance = np.clip(rng.normal(0.62, 0.18, n_items), 0.22, 0.97)

    for j, ang_deg in enumerate(angles):
        ar = np.deg2rad(ang_deg)

        # --- Network edges: hub -> inner endpoint of bar stack -> each ring tip ---
        base_r = R_BAR_BASE
        tip_r_base = base_r + BAR_RADIAL_W
        ax.plot([hx, base_r * np.cos(ar)], [hy, base_r * np.sin(ar)],
                color=color, lw=0.75, alpha=0.75, zorder=2)

        # Tiny tick at bar base
        ax.scatter([base_r * np.cos(ar)], [base_r * np.sin(ar)],
                   s=9, color=color, alpha=0.9, zorder=3, edgecolors='none')

        # Sub-label text outside the bar stack
        label_r = base_r + N_RINGS * (BAR_RADIAL_W + BAR_RADIAL_GAP) + 0.16
        lx = label_r * np.cos(ar)
        ly = label_r * np.sin(ar)

        if 20 <= ang_deg <= 160:
            ha = 'left'
        elif 200 <= ang_deg <= 340:
            ha = 'right'
        else:
            ha = 'center'
        if 70 <= ang_deg <= 110:
            ha = 'center'
        va = 'center'

        ax.text(lx, ly, sublabels[j], fontsize=6.8,
                color='#475569', ha=ha, va=va, zorder=9)

        # --- Concentric rounded bar rings (three metrics) ---
        # Ang geometry: half-width in angle
        arc_half_deg = 2.6
        vals = [lifetimes[j], thermal[j], impedance[j]]

        for k, val in enumerate(vals):
            r0 = base_r + k * (BAR_RADIAL_W + BAR_RADIAL_GAP)
            r1 = r0 + BAR_RADIAL_W

            # Inner base ring at r0 (thin arc backbone) -> always visible
            ax.plot([r0 * np.cos(ar)], [r0 * np.sin(ar)],
                    marker='o', ms=1.8, color=color, alpha=0.55,
                    zorder=3, markeredgewidth=0)

            # Convert metric to angular extent (radial bar is represented
            # as an arc segment that visually reads as radial "bar" on a ring)
            wedge_theta0 = np.rad2deg(ar) - arc_half_deg
            wedge = Wedge(center=(0, 0), r=r1, theta1=wedge_theta0,
                          theta2=wedge_theta0 + 2 * arc_half_deg,
                          width=BAR_RADIAL_W, facecolor=color,
                          edgecolor='white', linewidth=0.5,
                          alpha=0.40 + 0.55 * val, zorder=4)
            ax.add_patch(wedge)

            # Cap radial tick at tip for metric magnitude readability
            tip_ang = arc_half_deg * (val - 0.5)
            tip_r = r1 + 0.02
            tx = tip_r * np.cos(ar + np.deg2rad(tip_ang))
            ty = tip_r * np.sin(ar + np.deg2rad(tip_ang))
            ax.scatter([tx], [ty], s=6 + 26 * val,
                       color=color, alpha=0.85, zorder=7,
                       edgecolors='white', linewidths=0.6)

    # ---- Category label (bilingual, at outer end of spoke) ----
    text_r = R_NODE_HUB + 0.20
    tx = text_r * np.cos(anchor_rad)
    ty = text_r * np.sin(anchor_rad)

    if 15 <= anchor_deg <= 90:
        ha, va = 'left', 'bottom' if anchor_deg < 90 else 'bottom'
    elif 90 < anchor_deg <= 165:
        ha, va = 'right', 'bottom'
    elif 165 < anchor_deg <= 210:
        ha, va = 'right', 'center'
    elif 210 < anchor_deg <= 270:
        ha, va = 'right', 'top'
    elif 270 < anchor_deg <= 345:
        ha, va = 'left', 'top'
    else:
        ha, va = 'left', 'center'

    ax.text(tx, ty, f"{label}\n{tag}", fontsize=9.0,
            color=color, fontweight='bold', ha=ha, va=va,
            linespacing=1.15, zorder=10)

# ---------------------------------------------------------------------------
# Concentric reference rings (subtle dashed)
# ---------------------------------------------------------------------------
for rr in [R_BAR_BASE, R_BAR_BASE + N_RINGS * (BAR_RADIAL_W + BAR_RADIAL_GAP)]:
    ax.plot(rr * np.cos(theta_full), rr * np.sin(theta_full),
            color='#cbd5e1', lw=0.5, ls=(0, (2, 4)), zorder=0)

# Radial tick scale (metric magnitude reference) at the right
for frac in [0.3, 0.6, 1.0]:
    rr = R_BAR_BASE + frac * N_RINGS * (BAR_RADIAL_W + BAR_RADIAL_GAP)
    ang = np.deg2rad(-32)
    ax.plot([rr * np.cos(ang), (rr + 0.06) * np.cos(ang)],
            [rr * np.sin(ang), (rr + 0.06) * np.sin(ang)],
            color='#64748b', lw=0.6, zorder=2)
    ax.text((rr + 0.14) * np.cos(ang), (rr + 0.14) * np.sin(ang),
            f"{frac:.1f}", fontsize=6.5, color='#64748b',
            ha='left', va='center', rotation=-32)

# ---------------------------------------------------------------------------
# Frameless legend (bottom-center)
# ---------------------------------------------------------------------------
metric_names = ["循环寿命保持率", "热失控起始温度", "阻抗增长率"]
metric_ring_ref = [R_BAR_BASE + k * (BAR_RADIAL_W + BAR_RADIAL_GAP)
                   for k in range(N_RINGS)]

handles = []
for nm, rr in zip(metric_names, metric_ring_ref):
    handles.append(plt.Line2D([], [], marker='o', linestyle='',
                              markersize=6, markerfacecolor=PALETTE[0],
                              markeredgecolor='white', markeredgewidth=0.6))

# Build richer legend: category colors + ring meaning
cat_handles = [plt.Line2D([], [], marker='o', linestyle='-',
                          markersize=6,
                          markerfacecolor=PALETTE[c[3]],
                          markeredgecolor='white', markeredgewidth=0.6,
                          color=PALETTE[c[3]], lw=1.0)
               for c in CATEGORIES]
cat_labels = [f"{c[1]} ({c[0]})" for c in CATEGORIES]

leg1 = ax.legend(cat_handles, cat_labels, loc='lower center',
                 bbox_to_anchor=(0.5, -0.14), ncol=3,
                 frameon=False, fontsize=7.2, handletextpad=0.4,
                 columnspacing=1.0, labelspacing=0.5)

ring_handles = [plt.Line2D([], [], marker='o', linestyle='',
                           markersize=5,
                           markerfacecolor='#94a3b8',
                           markeredgecolor='white', markeredgewidth=0.5)]
ring_labels = ["内→外环: 寿命 / 热稳定性 / 阻抗"]

leg2 = ax.legend(ring_handles, ring_labels, loc='lower center',
                 bbox_to_anchor=(0.5, -0.24), frameon=False,
                 fontsize=7.2, handletextpad=0.4)
ax.add_artist(leg1)

# Axis limits
lim = R_NODE_HUB + 1.45
ax.set_xlim(-lim, lim)
ax.set_ylim(-lim - 0.35, lim)

plt.tight_layout()
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')