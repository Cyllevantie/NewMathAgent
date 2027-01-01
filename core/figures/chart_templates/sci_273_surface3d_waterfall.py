import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _asym_peak(t, t0, height, sigma_left, sigma_right):
    """Asymmetric split-Gaussian chromatographic peak with slight right tail."""
    dt = t - t0
    sigma = np.where(dt < 0.0, sigma_left, sigma_right)
    core = np.exp(-0.5 * (dt / sigma) ** 2)
    # Subtle exponential tail on the right side for realistic elution profile
    tail = np.where(dt > 0.0, 0.16 * np.exp(-dt / (sigma_right * 2.2)) * (1.0 - np.exp(-dt / (sigma_right * 0.6))), 0.0)
    y = core + tail
    return height * y / y.max()


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Color configuration with strict default match + recolor hook
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_mode = bool(pal_env or custom_env or cmap_env)

    if pal_env or custom_env:
        pal = get_palette("auto")
        c_primary = pal[0]
        c_secondary = pal[1] if len(pal) > 1 else pal[0]
    elif cmap_env:
        cmap = plt.get_cmap(cmap_env)
        c_primary = cmap(0.22)
        c_secondary = cmap(0.78)
    else:
        c_primary = "#65308F"    # Exact sampled deep violet (基态分量)
        c_secondary = "#069249"  # Exact sampled emerald green (转换态分量)

    if recolor_mode:
        edge_color = "#1F2937"
        fill_alpha_a = 0.20
        fill_alpha_b = 0.24
    else:
        edge_color = "#1A1A1A"
        fill_alpha_a = 0.0
        fill_alpha_b = 0.0

    # Canvas matching reference pixel geometry (605 x 362, aspect = 1.6713)
    W, H = 605.0, 362.0
    fig = plt.figure(figsize=(W / 100.0, H / 100.0), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, H)
    ax.set_axis_off()
    # Anchor full canvas white background so tight bbox preserves exact aspect ratio
    ax.add_patch(Rectangle((0.0, 0.0), W, H, facecolor="#FFFFFF", edgecolor="none", zorder=0))

    # Oblique 3D projection parameters (pixel-aligned to reference frame)
    # y_data = 362 - y_img
    x0_front, y0_front = 107.0, 362.0 - 265.0  # (107, 97)
    axis_w = 261.0                              # front baseline x: [107, 368]
    wall_h = 112.0                              # vertical wall height: 153..265
    dx_layer, dy_layer = 39.0, 52.0             # depth shift per trace (front -> mid -> back)

    # Data ranges
    t_min, t_max = 0.3, 8.9                     # retention time axis span
    z_max = 9.7                                 # vertical intensity scale (x10^6)

    def proj(t, z, layer):
        """Map (time, intensity, layer_idx in {0, 1, 2}) -> 2D canvas coords (x, y)."""
        u = (t - t_min) / (t_max - t_min)
        v = z / z_max
        x = x0_front + u * axis_w + layer * dx_layer
        y = y0_front + v * wall_h + layer * dy_layer
        return x, y

    # Frame coordinates (back wall, left wall, oblique floor borders)
    fl_b = proj(t_min, 0.0, 0)
    fr_b = proj(t_max, 0.0, 0)
    fl_t = proj(t_min, z_max, 0)
    bl_b = proj(t_min, 0.0, 2)
    br_b = proj(t_max, 0.0, 2)
    bl_t = proj(t_min, z_max, 2)
    br_t = proj(t_max, z_max, 2)

    lw_frame = 0.85
    # Back plane & side edges
    for p0, p1 in [
        (bl_t, br_t),
        (br_b, br_t),
        (bl_b, bl_t),
        (fl_t, bl_t),
        (fl_b, bl_b),
        (fr_b, br_b),
        (fl_b, fl_t),
    ]:
        ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=edge_color, lw=lw_frame, solid_capstyle="round", zorder=1)

    # Oblique tick marks along front x-axis (retention time)
    # Direction parallel to depth vector, normalized to short tick length
    d_len = np.hypot(dx_layer, dy_layer)
    ux_d, uy_d = dx_layer / d_len, dy_layer / d_len

    major_t = [2.0, 4.0, 6.0, 8.0]
    minor_t = np.arange(0.5, 8.9, 0.5)
    for t in minor_t:
        if any(abs(t - mt) < 1e-6 for mt in major_t):
            continue
        px, py = proj(t, 0.0, 0)
        tl = 4.6
        ax.plot([px, px - tl * ux_d], [py, py - tl * uy_d], color=edge_color, lw=0.7, zorder=2)

    for t in major_t:
        px, py = proj(t, 0.0, 0)
        tl = 8.4
        ax.plot([px, px - tl * ux_d], [py, py - tl * uy_d], color=edge_color, lw=0.85, zorder=2)
        ax.text(
            px - (tl + 4.0) * ux_d - 2.0,
            py - (tl + 4.0) * uy_d - 3.5,
            f"{int(t)}",
            fontsize=11.0,
            color=edge_color,
            ha="center",
            va="top",
            zorder=5,
        )

    # Vertical tick marks along front-left z-axis (intensity)
    major_z = [0.0, 4.0, 8.0]
    minor_z = np.arange(0.0, 9.6, 0.5)
    for z in minor_z:
        if any(abs(z - mz) < 1e-6 for mz in major_z):
            continue
        px, py = proj(t_min, z, 0)
        tl = 4.2
        ax.plot([px - tl, px], [py, py], color=edge_color, lw=0.68, zorder=2)

    for z in major_z:
        px, py = proj(t_min, z, 0)
        tl = 7.4
        ax.plot([px - tl, px], [py, py], color=edge_color, lw=0.85, zorder=2)
        ax.text(
            px - tl - 4.5,
            py,
            f"{int(z)}",
            fontsize=11.0,
            color=edge_color,
            ha="right",
            va="center",
            zorder=5,
        )

    # Trace specifications: (layer, label, peak_A_height, peak_B_height)
    # Peaks shift monotonically from state A (t=5.78) to state B (t=6.58)
    traces = [
        (2, "34.1 单位", 7.05, 4.45),
        (1, "3.41 单位", 8.65, 3.00),
        (0, "基准工况",  10.95, 1.50),
    ]

    t_grid = np.linspace(t_min, t_max, 1800)
    t_a, t_b = 5.78, 6.56
    # Segment masks for crisp two-color transitions with neutral baseline
    seg_a = (t_grid >= 5.52) & (t_grid <= 6.26)
    seg_b = (t_grid >= 6.32) & (t_grid <= 6.90)

    for layer, label, h_a, h_b in traces:
        y_a = _asym_peak(t_grid, t_a, h_a, sigma_left=0.048, sigma_right=0.072)
        y_b = _asym_peak(t_grid, t_b, h_b, sigma_left=0.036, sigma_right=0.048)
        y_tot = y_a + y_b

        x_p, y_p = proj(t_grid, y_tot, layer)
        _, y_base = proj(t_grid, np.zeros_like(t_grid), layer)

        z_ord = 10 + (2 - layer) * 10

        # Draw white occlusion polygon under peaks so front curves cleanly mask rear baselines
        ax.fill_between(x_p, y_base, y_p, where=(y_tot > 0.03), facecolor="#FFFFFF", edgecolor="none", zorder=z_ord)

        # Optional subtle color fill in recolor mode so theme switch is unmistakably distinct
        if fill_alpha_a > 0:
            ax.fill_between(x_p, y_base, y_p, where=seg_a, facecolor=c_primary, alpha=fill_alpha_a, edgecolor="none", zorder=z_ord + 1)
            ax.fill_between(x_p, y_base, y_p, where=seg_b, facecolor=c_secondary, alpha=fill_alpha_b, edgecolor="none", zorder=z_ord + 1)

        # Baseline drawn in dark charcoal on left, middle gap, and right segments
        left_mask = t_grid <= 5.54
        mid_mask = (t_grid >= 6.24) & (t_grid <= 6.34)
        right_mask = t_grid >= 6.88
        for m in (left_mask, mid_mask, right_mask):
            ax.plot(x_p[m], y_p[m], color=edge_color, lw=0.88, zorder=z_ord + 2)

        # Draw colored chromatographic peak curves
        ax.plot(x_p[seg_a], y_p[seg_a], color=c_primary, lw=1.22, solid_capstyle="round", solid_joinstyle="round", zorder=z_ord + 3)
        ax.plot(x_p[seg_b], y_p[seg_b], color=c_secondary, lw=1.22, solid_capstyle="round", solid_joinstyle="round", zorder=z_ord + 3)

        # Layer label placed neatly right of each oblique right edge
        rx, ry = proj(t_max, 0.0, layer)
        ax.text(
            rx + 12.0,
            ry,
            label,
            fontsize=12.6,
            color=edge_color,
            ha="left",
            va="center",
            zorder=40,
        )

    # Axis titles
    ax.text(
        228.0,
        38.0,
        "响应时间 (min)",
        fontsize=13.2,
        color=edge_color,
        ha="center",
        va="center",
        zorder=40,
    )
    ax.text(
        46.0,
        155.0,
        r"信号强度 ($\times 10^{6}$)",
        fontsize=13.2,
        color=edge_color,
        ha="center",
        va="center",
        rotation=90,
        zorder=40,
    )

    # Legend inside upper-left corner of the back plane (matching reference placement)
    leg_x0, leg_x1 = 197.0, 211.0
    leg_y1, leg_y2 = 294.0, 272.0
    ax.plot([leg_x0, leg_x1], [leg_y1, leg_y1], color=c_primary, lw=1.35, solid_capstyle="round", zorder=45)
    ax.text(leg_x1 + 6.5, leg_y1, "基态分量", fontsize=12.0, color=edge_color, ha="left", va="center", zorder=45)
    ax.plot([leg_x0, leg_x1], [leg_y2, leg_y2], color=c_secondary, lw=1.35, solid_capstyle="round", zorder=45)
    ax.text(leg_x1 + 6.5, leg_y2, "转换态分量", fontsize=12.0, color=edge_color, ha="left", va="center", zorder=45)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
