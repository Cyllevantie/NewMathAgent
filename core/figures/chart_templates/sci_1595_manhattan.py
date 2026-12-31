import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break

from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        ld_colors = [matplotlib.colors.to_hex(cmap(v)) for v in (0.12, 0.30, 0.50, 0.72, 0.90)]
        lead_color = matplotlib.colors.to_hex(cmap(0.98))
        recomb_color = matplotlib.colors.to_hex(cmap(0.20))
        track_color = matplotlib.colors.to_hex(cmap(0.15))
        gray_dot_color = matplotlib.colors.to_hex(cmap(0.38))
        return ld_colors, lead_color, recomb_color, track_color, gray_dot_color

    if has_pal:
        pal = get_palette("auto")
        if len(pal) < 6:
            pal = list(pal) + ["#1F77B4", "#FF7F0E", "#2CA02C", "#D62728", "#9467BD", "#8C564B"]
        # Order: [0.0-0.2, 0.2-0.4, 0.4-0.6, 0.6-0.8, 0.8-1.0]
        ld_colors = [pal[4], pal[2], pal[3], pal[1], pal[0]]
        lead_color = pal[5]
        recomb_color = pal[1] if pal[1] != pal[0] else pal[2]
        track_color = pal[4]
        gray_dot_color = pal[5]
        return ld_colors, lead_color, recomb_color, track_color, gray_dot_color

    # Exact reference LocusZoom palette:
    # dark navy (<0.2), sky blue (0.2-0.4), bright green (0.4-0.6), orange (0.6-0.8), red (>=0.8)
    ld_colors = ["#000080", "#87CEFA", "#00EE00", "#FFA500", "#FF0000"]
    lead_color = "#7D26CD"
    recomb_color = "#3A49FF"
    track_color = "#1E1E6B"
    gray_dot_color = "#868686"
    return ld_colors, lead_color, recomb_color, track_color, gray_dot_color


def _generate_data():
    rng = np.random.default_rng(202612)
    xmin, xmax = 197.310, 197.810

    # --- Recombination rate curve (right axis, 0-100) ---
    xr = np.linspace(xmin, xmax, 500)
    yr = np.full_like(xr, 0.15)
    # Sharp left-border spike reaching ~82 right at 197.310-197.314
    spike_mask = (xr >= 197.310) & (xr <= 197.3145)
    yr[spike_mask] = 82.0 * np.exp(-((xr[spike_mask] - 197.3116) / 0.00095) ** 2)
    # Tiny secondary blips matching original
    yr += 5.8 * np.exp(-((xr - 197.482) / 0.0020) ** 2)
    yr += 2.2 * np.exp(-((xr - 197.472) / 0.0030) ** 2)
    yr += 1.6 * np.exp(-((xr - 197.558) / 0.0025) ** 2)
    yr += 1.2 * np.exp(-((xr - 197.630) / 0.0035) ** 2)
    yr += 0.9 * np.exp(-((xr - 197.710) / 0.0040) ** 2)
    yr = np.clip(yr, 0.0, 84.0)

    # --- Gray (NA / missing correlation) dense background points ---
    n_base = 540
    xg_base = rng.uniform(xmin, xmax, n_base)
    # Small dip/gap around 197.675-197.688 matching original
    gap_mask = (xg_base > 197.673) & (xg_base < 197.687) & (rng.random(n_base) < 0.72)
    xg_base = xg_base[~gap_mask]
    yg_base = rng.exponential(scale=0.58, size=len(xg_base))
    yg_base = np.clip(yg_base, 0.02, 4.7)

    # Second slightly sparser mid-height gray band (y ~ 0.6 to 2.2)
    n_mid = 190
    xg_mid = rng.uniform(xmin, xmax, n_mid)
    gap_mid = (xg_mid > 197.673) & (xg_mid < 197.687) & (rng.random(n_mid) < 0.65)
    xg_mid = xg_mid[~gap_mid]
    yg_mid = rng.uniform(0.35, 2.05, size=len(xg_mid))

    # Sparse high gray points (y ~ 2.0 to 4.7)
    xg_hi = np.array([
        197.313, 197.322, 197.330, 197.344, 197.362, 197.391, 197.434, 197.435,
        197.437, 197.462, 197.463, 197.501, 197.507, 197.527, 197.542, 197.549,
        197.554, 197.555, 197.562, 197.580, 197.582, 197.621, 197.627, 197.671,
        197.675, 197.676, 197.690, 197.710, 197.742, 197.793, 197.801, 197.412,
        197.448, 197.488, 197.515, 197.575, 197.603, 197.652, 197.721, 197.768,
    ])
    yg_hi = np.array([
        2.98, 2.18, 2.75, 2.10, 3.01, 2.02, 2.78, 2.52,
        2.41, 4.72, 3.30, 2.50, 2.12, 4.12, 3.30, 4.03,
        4.58, 2.95, 2.66, 2.15, 1.98, 3.88, 3.52, 3.92,
        3.40, 2.98, 2.75, 2.38, 2.18, 3.56, 2.48, 2.02,
        2.25, 2.38, 1.85, 2.54, 1.90, 2.12, 2.40, 2.15,
    ])
    xg = np.concatenate([xg_base, xg_mid, xg_hi])
    yg = np.concatenate([yg_base, yg_mid, yg_hi])

    # --- Dark navy (r^2 < 0.2) ---
    # Characteristic low horizontal bands + scattered mid points
    x_n1 = rng.uniform(197.312, 197.470, 38)
    y_n1 = rng.uniform(0.05, 0.52, 38)
    x_n2 = rng.uniform(197.500, 197.668, 44)
    y_n2 = rng.normal(0.50, 0.06, 44)
    x_n3 = rng.uniform(197.705, 197.810, 36)
    y_n3 = rng.normal(0.41, 0.06, 36)
    x_n_hi = np.array([
        197.315, 197.326, 197.334, 197.350, 197.367, 197.381, 197.392, 197.405,
        197.419, 197.424, 197.438, 197.441, 197.446, 197.456, 197.468, 197.479,
        197.486, 197.499, 197.505, 197.523, 197.542, 197.561, 197.571, 197.574,
        197.584, 197.588, 197.593, 197.602, 197.615, 197.643, 197.658, 197.698,
        197.708, 197.716, 197.734, 197.745, 197.764, 197.775, 197.786, 197.804,
    ])
    y_n_hi = np.array([
        0.92, 1.35, 1.05, 0.85, 0.78, 1.18, 1.48, 0.72,
        1.22, 1.31, 3.58, 1.98, 2.08, 1.82, 1.62, 0.95,
        1.12, 5.10, 0.98, 1.25, 1.02, 1.40, 1.84, 2.52,
        1.94, 1.82, 1.56, 1.22, 0.96, 1.45, 0.88, 1.12,
        0.94, 1.18, 1.65, 3.55, 1.52, 0.82, 1.20, 0.95,
    ])
    xn = np.concatenate([x_n1, x_n2, x_n3, x_n_hi])
    yn = np.clip(np.concatenate([y_n1, y_n2, y_n3, y_n_hi]), 0.03, 5.2)

    # --- Light sky blue (0.2 <= r^2 < 0.4) ---
    xb = np.array([
        197.412, 197.422, 197.448, 197.458, 197.463, 197.466, 197.468, 197.472,
        197.479, 197.484, 197.488, 197.489, 197.493, 197.504, 197.523, 197.536,
        197.537, 197.542, 197.552, 197.554, 197.559, 197.562, 197.563, 197.575,
        197.589, 197.699, 197.701, 197.709, 197.743, 197.748, 197.777, 197.781,
        197.791, 197.511, 197.530, 197.614, 197.630, 197.660, 197.728,
    ])
    yb = np.array([
        3.70, 2.96, 3.50, 2.78, 3.48, 3.98, 2.52, 2.28,
        2.38, 4.20, 4.38, 4.24, 3.98, 4.34, 3.74, 2.12,
        1.88, 1.56, 3.68, 4.62, 2.02, 1.66, 2.52, 2.46,
        3.56, 2.40, 4.26, 1.82, 2.18, 2.14, 3.74, 2.40,
        3.76, 3.12, 2.72, 2.32, 2.58, 2.06, 2.42,
    ])

    # --- Bright green (0.4 <= r^2 < 0.6) ---
    # Left characteristic double cluster (197.342-197.392)
    xg1 = np.array([
        197.342, 197.344, 197.345, 197.348, 197.349, 197.350, 197.351,
        197.359, 197.362, 197.366, 197.369, 197.372, 197.375, 197.378,
        197.381, 197.383, 197.386, 197.388, 197.391,
        # Lower band of left cluster
        197.343, 197.345, 197.346, 197.348, 197.352, 197.355,
        197.372, 197.374, 197.376, 197.379, 197.382, 197.384, 197.386,
    ])
    yg1 = np.array([
        2.72, 2.86, 2.94, 2.78, 2.84, 2.76, 2.80,
        2.68, 2.60, 2.68, 2.72, 2.64, 2.70, 2.62,
        2.66, 2.72, 2.68, 2.74, 2.66,
        # Lower band
        1.88, 1.80, 1.84, 1.76, 1.74, 1.66,
        1.86, 1.70, 1.74, 1.72, 1.80, 1.94, 1.76,
    ])
    # Scattered + top-left + far-right green dots
    xg2 = np.array([
        197.317, 197.352, 197.465, 197.482, 197.492, 197.516, 197.551,
        197.565, 197.574, 197.581, 197.614, 197.621, 197.625, 197.628,
        197.646, 197.674, 197.693, 197.701, 197.727, 197.786, 197.789, 197.808,
    ])
    yg2 = np.array([
        5.50, 2.42, 3.30, 3.30, 3.00, 2.84, 3.64,
        3.62, 2.42, 3.46, 2.42, 3.52, 1.96, 3.50,
        2.02, 2.32, 2.38, 2.46, 2.86, 5.34, 5.46, 6.24,
    ])
    xgr = np.concatenate([xg1, xg2])
    ygr = np.concatenate([yg1, yg2])

    # --- Orange (0.6 <= r^2 < 0.8) ---
    xo = np.array([197.335, 197.755, 197.757, 197.758])
    yo = np.array([4.92, 2.15, 7.12, 0.04])

    # --- Red (r^2 >= 0.8) ---
    xrd = np.array([
        197.378, 197.471, 197.471, 197.478, 197.494, 197.512, 197.518,
        197.532, 197.533, 197.556, 197.562, 197.563, 197.596, 197.599,
        197.609, 197.611, 197.631, 197.639, 197.645, 197.666, 197.668,
        197.671, 197.701, 197.702, 197.702, 197.704, 197.743, 197.780, 197.780,
    ])
    yrd = np.array([
        6.22, 4.30, 5.98, 7.30, 5.90, 7.36, 5.50,
        6.62, 6.68, 7.82, 6.72, 7.72, 5.80, 7.16,
        5.98, 7.54, 7.38, 7.54, 7.46, 5.64, 5.60,
        7.58, 7.76, 7.74, 6.94, 5.68, 6.68, 7.12, 4.90,
    ])
    # Slightly offset the twin 197.471/197.478 top dots to mirror original
    xrd[2], yrd[2] = 197.472, 7.30
    xrd[3], yrd[3] = 197.478, 7.35

    # --- Lead purple diamond ---
    x_lead, y_lead = 197.560, 8.05

    return {
        "xmin": xmin, "xmax": xmax,
        "xr": xr, "yr": yr,
        "gray": (xg, yg),
        "navy": (xn, yn),
        "blue": (xb, yb),
        "green": (xgr, ygr),
        "orange": (xo, yo),
        "red": (xrd, yrd),
        "lead": (x_lead, y_lead),
    }


def _draw_track(ax, track_color, xmin, xmax):
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(0.0, 1.0)
    ax.set_yticks([])

    for sp in ax.spines.values():
        sp.set_color("#A6A6A6")
        sp.set_linewidth(0.75)

    ax.set_xticks([197.4, 197.5, 197.6, 197.7, 197.8])
    ax.set_xticklabels(["197.4", "197.5", "197.6", "197.7", "197.8"], fontsize=8.0, color="#333333")
    ax.tick_params(axis="x", which="major", direction="out", length=4.5, width=0.75, color="#8C8C8C", pad=3.5)
    ax.set_xlabel("主通道 1 位置 (M)", fontsize=8.2, color="#222222", labelpad=5.0)

    y_line = 0.25
    # Segment A (left track: 197.310 -> 197.448)
    ax.plot([197.311, 197.447], [y_line, y_line], color=track_color, linewidth=0.80, zorder=2)
    exons_a = [
        (197.312, 0.0025), (197.318, 0.0018), (197.326, 0.0015), (197.330, 0.0012),
        (197.392, 0.0018), (197.398, 0.0020), (197.405, 0.0022), (197.412, 0.0015),
        (197.446, 0.0022),
    ]
    for ex_x, ex_w in exons_a:
        rect = mpatches.Rectangle((ex_x, y_line - 0.11), ex_w, 0.22, facecolor=track_color, edgecolor=track_color, linewidth=0.3, zorder=3)
        ax.add_patch(rect)
    ax.text(197.313, 0.67, "模块 A →", fontsize=7.4, fontstyle="italic", fontweight="bold", color="#1A1A1A", va="center", ha="left")

    # Segment B (right track: 197.475 -> 197.744)
    ax.plot([197.475, 197.744], [y_line, y_line], color=track_color, linewidth=0.80, zorder=2)
    exons_b = [
        (197.475, 0.0040), (197.4795, 0.0030), (197.510, 0.0016), (197.516, 0.0018),
        (197.523, 0.0015), (197.552, 0.0015), (197.562, 0.0016), (197.590, 0.0015),
        (197.601, 0.0016), (197.614, 0.0015), (197.624, 0.0015), (197.628, 0.0014),
        (197.658, 0.0015), (197.688, 0.0016), (197.704, 0.0022), (197.742, 0.0022),
    ]
    for ex_x, ex_w in exons_b:
        rect = mpatches.Rectangle((ex_x, y_line - 0.11), ex_w, 0.22, facecolor=track_color, edgecolor=track_color, linewidth=0.3, zorder=3)
        ax.add_patch(rect)
    ax.text(197.612, 0.67, "← 模块 B", fontsize=7.4, fontstyle="italic", fontweight="bold", color="#1A1A1A", va="center", ha="center")


def _draw_ld_legend(ax, ld_colors):
    # Inset axes in top-left inside main plot, matching LocusZoom legend box
    leg_ax = ax.inset_axes([0.011, 0.688, 0.088, 0.296])
    leg_ax.set_xlim(0.0, 1.0)
    leg_ax.set_ylim(0.0, 1.0)
    leg_ax.set_xticks([])
    leg_ax.set_yticks([])
    leg_ax.set_facecolor("#FFFFFF")
    for sp in leg_ax.spines.values():
        sp.set_color("#8A8A8A")
        sp.set_linewidth(0.65)

    # Title r^2
    leg_ax.text(0.50, 0.895, r"$r^2$", ha="center", va="center", fontsize=8.0, color="#222222")

    # 5 stacked color blocks
    bx0, bw = 0.07, 0.34
    by0, bh_tot = 0.07, 0.74
    bh = bh_tot / 5.0
    for i, col in enumerate(ld_colors):
        rect = mpatches.Rectangle(
            (bx0, by0 + i * bh),
            bw,
            bh,
            facecolor=col,
            edgecolor="#333333",
            linewidth=0.5,
            zorder=3,
        )
        leg_ax.add_patch(rect)

    # Right tick labels at internal boundaries: 0.2, 0.4, 0.6, 0.8
    for i, lbl in enumerate(("0.2", "0.4", "0.6", "0.8"), start=1):
        yy = by0 + i * bh
        leg_ax.plot([bx0 + bw, bx0 + bw + 0.13], [yy, yy], color="#444444", linewidth=0.55, zorder=4)
        leg_ax.text(bx0 + bw + 0.18, yy, lbl, ha="left", va="center", fontsize=6.6, color="#333333")


def build_figure():
    ld_colors, lead_color, recomb_color, track_color, gray_dot_color = _resolve_colors()
    data = _generate_data()
    xmin, xmax = data["xmin"], data["xmax"]

    # Match reference aspect ratio 464/362 = 1.2818 after bbox_inches="tight"
    fig = plt.figure(figsize=(5.24, 4.21), facecolor="#FFFFFF")

    # Manual axes placement matching exact reference margins & panel proportions
    # Main panel: [left, bottom, width, height]
    ax = fig.add_axes([0.155, 0.262, 0.690, 0.616])
    ax_track = fig.add_axes([0.155, 0.180, 0.690, 0.066])

    # Panel letter F at top-left outside plot
    fig.text(0.058, 0.892, "F", fontsize=14.0, fontweight="bold", color="#000000", ha="left", va="center")

    # Twin right axis for recombination/switching rate
    ax2 = ax.twinx()
    ax2.set_zorder(ax.get_zorder() - 1)
    ax.patch.set_visible(False)

    # Plot recombination curve behind scatter points
    ax2.fill_between(data["xr"], 0, data["yr"], color=recomb_color, alpha=0.14, zorder=1)
    ax2.plot(data["xr"], data["yr"], color=recomb_color, linewidth=1.65, alpha=0.95, zorder=1.5)

    ax2.set_ylim(-5.0, 105.0)
    ax2.set_yticks([0, 20, 40, 60, 80, 100])
    ax2.tick_params(axis="y", direction="out", length=4.2, width=0.75, colors=recomb_color, labelsize=7.9, pad=3.5)
    ax2.set_ylabel("耦合切换率 (u/M)", fontsize=8.4, color=recomb_color, rotation=270, labelpad=14.0)
    ax2.spines["right"].set_color(recomb_color)
    ax2.spines["right"].set_linewidth(0.85)
    ax2.spines["top"].set_visible(False)
    ax2.spines["left"].set_visible(False)
    ax2.spines["bottom"].set_visible(False)

    # Scatter layers (back to front: gray -> navy -> blue -> green -> orange -> red -> lead diamond)
    xg, yg = data["gray"]
    ax.scatter(xg, yg, s=5.6, c=gray_dot_color, edgecolors="#2F2F2F", linewidths=0.30, alpha=0.95, zorder=2.2)

    xn, yn = data["navy"]
    ax.scatter(xn, yn, s=6.2, c=ld_colors[0], edgecolors="#1A1A1A", linewidths=0.30, alpha=0.96, zorder=2.6)

    xb, yb = data["blue"]
    ax.scatter(xb, yb, s=7.0, c=ld_colors[1], edgecolors="#222222", linewidths=0.34, alpha=0.97, zorder=3.0)

    xgr, ygr = data["green"]
    ax.scatter(xgr, ygr, s=7.2, c=ld_colors[2], edgecolors="#1E1E1E", linewidths=0.34, alpha=0.97, zorder=3.4)

    xo, yo = data["orange"]
    ax.scatter(xo, yo, s=7.8, c=ld_colors[3], edgecolors="#222222", linewidths=0.36, alpha=0.98, zorder=3.8)

    xrd, yrd = data["red"]
    ax.scatter(xrd, yrd, s=7.8, c=ld_colors[4], edgecolors="#222222", linewidths=0.36, alpha=0.98, zorder=4.2)

    # Lead diamond marker + label
    x_lead, y_lead = data["lead"]
    ax.scatter([x_lead], [y_lead], marker="D", s=20.0, c=lead_color, edgecolors="#1A1A1A", linewidths=0.60, zorder=5.0)
    ax.text(
        x_lead,
        y_lead + 0.30,
        "峰值 P6702",
        ha="center",
        va="bottom",
        fontsize=7.6,
        color="#111111",
        zorder=5.2,
    )

    # Main axis limits, ticks, labels, spines
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(-0.5, 10.5)
    ax.set_yticks([0, 2, 4, 6, 8, 10])
    ax.set_xticks([])
    ax.tick_params(axis="y", direction="out", length=4.2, width=0.75, color="#8C8C8C", labelcolor="#333333", labelsize=7.9, pad=3.5)
    ax.set_ylabel(r"显著性 $-\log_{10}(p)$", fontsize=8.4, color="#222222", labelpad=5.0)

    ax.spines["left"].set_color("#A6A6A6")
    ax.spines["left"].set_linewidth(0.75)
    ax.spines["top"].set_color("#A6A6A6")
    ax.spines["top"].set_linewidth(0.75)
    ax.spines["bottom"].set_color("#A6A6A6")
    ax.spines["bottom"].set_linewidth(0.75)
    ax.spines["right"].set_color(recomb_color)
    ax.spines["right"].set_linewidth(0.85)

    # Legend inside top-left
    _draw_ld_legend(ax, ld_colors)

    # Bottom annotation track
    _draw_track(ax_track, track_color, xmin, xmax)

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
