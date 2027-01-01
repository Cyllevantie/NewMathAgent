import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Polygon
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    default_colors = ["#0000FE", "#FE7F0E", "#2BA02D", "#FA3C3C", "#808080"]
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or cust_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 5:
            return pal[:5]
        return (pal * 5)[:5]
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.12, 0.88, 5)]
    return default_colors


def _wedge_polygon(r_val, theta_center_deg, width_deg, color, zorder):
    t1 = np.deg2rad(theta_center_deg - width_deg / 2.0)
    t2 = np.deg2rad(theta_center_deg + width_deg / 2.0)
    # Straight-ended radial bar wedge from origin, matching reference bar geometry
    verts = [
        (0.0, 0.0),
        (r_val * np.cos(t1), r_val * np.sin(t1)),
        (r_val * np.cos(t2), r_val * np.sin(t2)),
    ]
    return Polygon(verts, closed=True, facecolor=color, edgecolor="none", zorder=zorder)


def _rect_bar_polygon(r_val, theta_center_deg, width_deg, color, zorder):
    """Slightly trapezoidal radial bar matching flat-ended polar bar wedges."""
    t_mid = np.deg2rad(theta_center_deg)
    t1 = np.deg2rad(theta_center_deg - width_deg / 2.0)
    t2 = np.deg2rad(theta_center_deg + width_deg / 2.0)
    # Slight constant origin offset so very short bars remain visible thin slivers
    r_eff = float(r_val)
    if r_eff <= 0.0:
        return None
    # True flat-ended circular-sector wedge using a short arc at r_eff
    ts = np.linspace(t1, t2, 12)
    verts = [(0.0, 0.0)] + [(r_eff * np.cos(t), r_eff * np.sin(t)) for t in ts]
    return Polygon(verts, closed=True, facecolor=color, edgecolor="none", zorder=zorder)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    labels = [
        r"$\boldsymbol{p^o}$ = 26.16 μm",
        r"$\boldsymbol{p^o}$ = 27.22 μm",
        r"$\boldsymbol{p^o}$ = 28.28 μm",
        r"$\boldsymbol{p^o}$ = 29.35 μm",
        "实测簇群",
    ]

    # Data values (% frequency) for [0°-30°, 30°-60°, 60°-90°]
    # Carefully calibrated 1:1 against the reference quadrant bars
    data = [
        [5.0, 44.5, 57.5],   # Blue   (p^o = 26.16 um)
        [0.0, 37.0, 63.5],   # Orange (p^o = 27.22 um)
        [8.5, 47.5, 46.5],   # Green  (p^o = 28.28 um)
        [16.0, 40.5, 44.5],  # Red    (p^o = 29.35 um)
        [0.0, 46.5, 56.0],   # Gray   (Organoids -> 实测簇群)
    ]

    # Angular positions (deg) matching the exact radial fan in the reference image
    theta_centers = [
        [1.8, 33.2, 63.4],   # Blue
        [6.5, 38.6, 69.8],   # Orange
        [10.2, 44.0, 75.8],  # Green
        [17.5, 49.6, 81.4],  # Red
        [24.5, 55.2, 86.4],  # Gray
    ]
    bar_width_deg = 5.4

    fig = plt.figure(figsize=(7.11, 6.0), dpi=240, facecolor="#FFFFFF")
    # Native white canvas matching reference aspect 1492 / 1259 = 1.185
    ax = fig.add_axes([0.075, 0.155, 0.855, 0.79])
    ax.set_facecolor("#FFFFFF")
    ax.set_aspect("equal", adjustable="box")

    r_max = 75.0
    r_grid = [25.0, 50.0]

    # 1. Background polar gridlines (gray circular arcs and radial spokes at 30°, 60°, 90°)
    theta_arc = np.linspace(0.0, np.pi / 2.0, 360)
    grid_color = "#B0B0B0"
    for r in r_grid:
        ax.plot(r * np.cos(theta_arc), r * np.sin(theta_arc), color=grid_color, lw=1.25, zorder=1)

    for deg in (30.0, 60.0):
        rad = np.deg2rad(deg)
        ax.plot([0.0, r_max * np.cos(rad)], [0.0, r_max * np.sin(rad)], color=grid_color, lw=1.25, zorder=1)

    # Vertical 90° spine in light gray (matching reference)
    ax.plot([0.0, 0.0], [0.0, r_max], color=grid_color, lw=1.25, zorder=1)

    # 2. Radial bars (drawn as crisp rectangular beams tapering slightly from base to tip?
    #    Wait: reference bars have noticeably constant-to-moderately-flared width in 30-90
    #    and narrower width in 0-30 -> pure polar wedges with constant width_deg match both!)
    # Draw order back-to-front: Gray (4) -> Red (3) -> Green (2) -> Orange (1) -> Blue (0)
    for b_idx in range(3):
        for s_idx in (4, 3, 2, 1, 0):
            val = data[s_idx][b_idx]
            if val <= 0.0:
                continue
            ang = theta_centers[s_idx][b_idx]
            # Keep bottom edge strictly >= 0° and top edge <= 90°
            t_low = max(0.0, ang - bar_width_deg / 2.0)
            t_high = min(90.0, ang + bar_width_deg / 2.0)
            # Small radial bars (0°-30°) appear slightly narrower in the reference
            if b_idx == 0:
                w = 3.2
                t_low = max(0.2, ang - w / 2.0)
                t_high = min(29.0, ang + w / 2.0)
            ts = np.linspace(np.deg2rad(t_low), np.deg2rad(t_high), 16)
            # Slightly rounded/flat tip: use straight chord from t_low to t_high for crisp flat bar tip
            # plus a tiny base width so bars do not look spiky at origin
            r_top = val
            # Reference bars in 30-60 and 60-90 look slightly thicker near the origin (rectangular bars!)
            if b_idx in (1, 2):
                ang_rad = np.deg2rad(ang)
                nx, ny = -np.sin(ang_rad), np.cos(ang_rad)
                ux, uy = np.cos(ang_rad), np.sin(ang_rad)
                # Sleek subtly flared radial bar matching reference (thin near origin, crisp flat tip)
                base_hw = 0.005 * r_max
                tip_hw = 0.036 * r_max
                pts = [
                    (-base_hw * nx, -base_hw * ny),
                    (r_top * ux - tip_hw * nx, r_top * uy - tip_hw * ny),
                    (r_top * ux + tip_hw * nx, r_top * uy + tip_hw * ny),
                    (base_hw * nx, base_hw * ny),
                ]
                clipped = [(max(0.25 if s_idx == 4 else 0.0, px), max(0.0, py)) for px, py in pts]
                poly = Polygon(clipped, closed=True, facecolor=colors[s_idx], edgecolor="none", zorder=2 + (4 - s_idx) * 0.2)
            else:
                verts = [(0.0, 0.0), (r_top * np.cos(ts[0]), r_top * np.sin(ts[0])), (r_top * np.cos(ts[-1]), r_top * np.sin(ts[-1]))]
                poly = Polygon(verts, closed=True, facecolor=colors[s_idx], edgecolor="none", zorder=2 + (4 - s_idx) * 0.2)
            ax.add_patch(poly)

    # 3. Outer black arc (0° to 90°), horizontal black axis (0°), and crisp inward ticks
    ax.plot(r_max * np.cos(theta_arc), r_max * np.sin(theta_arc), color="#000000", lw=1.6, zorder=6)
    ax.plot([0.0, r_max], [0.0, 0.0], color="#000000", lw=1.6, zorder=6)

    # Horizontal axis upward ticks at 25, 50, 75
    tick_len = 2.0
    for r in (25.0, 50.0, 75.0):
        ax.plot([r, r], [0.0, tick_len], color="#000000", lw=1.5, zorder=7)

    # Outer arc inward ticks at 30°, 60° (and small start at 90°)
    for deg in (30.0, 60.0):
        rad = np.deg2rad(deg)
        ax.plot(
            [(r_max - tick_len) * np.cos(rad), r_max * np.cos(rad)],
            [(r_max - tick_len) * np.sin(rad), r_max * np.sin(rad)],
            color="#000000",
            lw=1.5,
            zorder=7,
        )

    # 4. Axis tick labels (0, 25, 50, 75)
    for r in (0, 25, 50, 75):
        ax.text(
            r,
            -2.1,
            str(r),
            ha="center",
            va="top",
            fontsize=18.5,
            fontweight="bold",
            color="#000000",
            zorder=8,
        )

    # 5. X-axis label (localized & desensitized)
    ax.text(
        r_max / 2.0 + 3.5,
        -9.5,
        "基础 T1 跃迁频率 (%)",
        ha="center",
        va="top",
        fontsize=19.0,
        fontweight="bold",
        color="#000000",
        zorder=8,
    )

    # 6. Sector angle labels inside the outer annulus (r = 50..75)
    sector_labels = [
        (61.5, 13.5, "0°-30°"),
        (60.5, 45.0, "30°-60°"),
        (66.5, 76.5, "60°-90°"),
    ]
    for r_lbl, deg_lbl, txt in sector_labels:
        rad = np.deg2rad(deg_lbl)
        ax.text(
            r_lbl * np.cos(rad),
            r_lbl * np.sin(rad),
            txt,
            ha="center",
            va="center",
            fontsize=17.5,
            fontweight="bold",
            color="#000000",
            zorder=8,
        )

    # 7. Panel label "C" at top-left next to the 90° arc endpoint
    ax.text(
        -5.0,
        r_max - 0.8,
        "C",
        ha="center",
        va="center",
        fontsize=18.5,
        fontweight="bold",
        color="#000000",
        zorder=8,
    )

    # 8. Legend in top-right (borderless, crisp wide rectangular color patches)
    handles = [
        Patch(facecolor=colors[i], edgecolor="none", label=labels[i])
        for i in range(5)
    ]
    leg = ax.legend(
        handles=handles,
        loc="upper right",
        bbox_to_anchor=(1.075, 1.02),
        frameon=False,
        handlelength=2.2,
        handleheight=1.22,
        handletextpad=0.6,
        labelspacing=0.32,
        borderaxespad=0.0,
        prop={"size": 15.5, "weight": "bold"},
    )
    for txt in leg.get_texts():
        txt.set_color("#000000")

    ax.set_xlim(-9.5, 100.5)
    ax.set_ylim(-15.5, 78.5)
    ax.set_axis_off()

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
