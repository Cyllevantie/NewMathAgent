import numpy as np
import matplotlib.pyplot as plt
from core.figures.plot_utils import get_palette

# Deterministic reproducibility
np.random.seed(20240517)

# Typography configuration
plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "Helvetica"]
plt.rcParams["axes.unicode_minus"] = False

# Live palette
PALETTE = get_palette("auto")

# ---------------------------------------------------------------
# Synthetic scientific data: urban microgrid storage optimization
# Six dispatch strategies evaluated on two planning horizons:
#   Left  = Baseline horizon (2024 reference year)
#   Right = Decarbonized horizon (2035 transition year)
# Metric: annualized carbon-intensity reduction rate (tCO2 / MWh saved),
# expressed as normalized performance score in [0, 1].
# ---------------------------------------------------------------
strategies = [
    # (left_label, left_val, right_label, right_val, color, is_highlight)
    ("BESS-Rule",     0.612, "BESS-Rule",      0.548, PALETTE[0], False),
    ("BESS-MPC",      0.688, "BESS-MPC",       0.731, PALETTE[1], True),
    ("PV-Coupled",    0.654, "PV-Coupled",     0.682, PALETTE[2], False),
    ("DR-Aggregate",  0.596, "DR-Aggregate",   0.634, PALETTE[3], False),
    ("Hybrid-EMS",    0.642, "Hybrid-EMS",     0.605, PALETTE[4], False),
    ("Thermal-CAES",  0.628, "Thermal-CAES",   0.671, PALETTE[5], False),
]

x_left, x_right = 0.0, 1.0
y_min, y_max = 0.52, 0.77

fig, ax = plt.subplots(figsize=(6.8, 4.2), dpi=160)
fig.patch.set_facecolor("#FFFFFF")
ax.set_facecolor("#FFFFFF")

# Grid behind data
ax.grid(True, which="major", linestyle="--", linewidth=0.6,
        color="#CBD5E1", alpha=0.28, zorder=0)
ax.set_axisbelow(True)

# Draw reference vertical baselines at each horizon
for xv in (x_left, x_right):
    ax.plot([xv, xv], [y_min, y_max], color="#334155", lw=0.8, zorder=1)

# Faint jittered "ensemble spread" dots around each endpoint
for (lname, lval, rname, rval, col, hl) in strategies:
    for xv, yv in [(x_left, lval), (x_right, rval)]:
        n_dots = 16
        jx = xv + np.random.normal(0, 0.010, n_dots)
        jy = yv + np.random.normal(0, 0.0045, n_dots)
        ax.scatter(jx, jy, s=6.0, color=col, alpha=0.35,
                   edgecolors="none", zorder=2)

# Slope segments and terminal markers
for (lname, lval, rname, rval, col, hl) in strategies:
    lw = 2.4 if hl else 1.4
    ms = 7.2 if hl else 5.0
    alpha = 0.95 if hl else 0.85
    ax.plot([x_left, x_right], [lval, rval],
            color=col, lw=lw, alpha=alpha, zorder=4 if hl else 3,
            solid_capstyle="round")
    ax.plot([x_left, x_right], [lval, rval], "o",
            color=col, markersize=ms,
            markeredgecolor="#FFFFFF", markeredgewidth=0.8,
            zorder=5 if hl else 4)

# Left annotations (right-aligned to the left baseline)
left_offsets = {
    "BESS-MPC": 0.0,
    "PV-Coupled": 0.0,
    "Hybrid-EMS": 0.0,
    "Thermal-CAES": 0.0,
    "BESS-Rule": 0.0,
    "DR-Aggregate": 0.0,
}
for (lname, lval, rname, rval, col, hl) in strategies:
    dy = left_offsets.get(lname, 0.0)
    weight = "bold" if hl else "normal"
    ax.text(x_left - 0.055, lval + dy, f"{lname}  {lval:.3f}",
            color="#1E293B" if hl else col,
            fontsize=9.2, fontweight=weight,
            ha="right", va="center", zorder=6)

# Right annotations (left-aligned to the right baseline)
right_offsets = {
    "BESS-MPC": 0.0,
    "BESS-Rule": 0.0,
    "PV-Coupled": 0.0,
    "DR-Aggregate": 0.0,
    "Hybrid-EMS": 0.0,
    "Thermal-CAES": 0.0,
}
for (lname, lval, rname, rval, col, hl) in strategies:
    dy = right_offsets.get(rname, 0.0)
    weight = "bold" if hl else "normal"
    ax.text(x_right + 0.045, rval + dy, f"{rval:.3f}  {rname}",
            color="#1E293B" if hl else col,
            fontsize=9.2, fontweight=weight,
            ha="left", va="center", zorder=6)

# Statistical annotation (frameless, top-center)
ax.text((x_left + x_right) / 2, y_max + 0.008,
        "Kendall τ = 0.52   P = 0.07",
        color="#334155", fontsize=9.0, ha="center", va="bottom",
        fontweight="medium")

# Horizon labels below baselines
ax.text(x_left, y_min - 0.006, "基线情景 (2024)",
        color="#475569", fontsize=9.4, ha="center", va="top",
        fontweight="semibold")
ax.text(x_right, y_min - 0.006, "降碳情景 (2035)",
        color="#475569", fontsize=9.4, ha="center", va="top",
        fontweight="semibold")

# Clean up axes
ax.set_xlim(-0.62, 1.62)
ax.set_ylim(y_min - 0.035, y_max + 0.025)
ax.set_xticks([])
ax.set_yticks([])

# Hide spines on an axis-free slope chart
for spine in ax.spines.values():
    spine.set_visible(False)

plt.subplots_adjust(left=0.02, right=0.98, top=0.98, bottom=0.02)
fig.savefig("out.svg", bbox_inches="tight", facecolor="white")