"""1:1 replication of Nature Fig 1: joint density contour and marginals with gap."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.ticker as mticker
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -60.0, 60.0)))


def _build_joint_density(m_grid):
    """Build smooth self-consistent 2D joint density p(m1, m2) for m1 >= m2."""
    M2, M1 = np.meshgrid(m_grid, m_grid)

    # Low-mass smooth turn-on shared by both axes
    turn_on_1 = _sigmoid((M1 - 6.8) / 0.72)
    turn_on_2 = _sigmoid((M2 - 5.2) / 0.55)

    # Primary mass envelope (smoothly decreasing with a mild ~33 shoulder)
    f1_power = (M1 / 10.0) ** (-2.35)
    f1_peak_low = 3.8 * np.exp(-0.5 * ((M1 - 9.2) / 1.55) ** 2)
    f1_shoulder = 0.095 * np.exp(-0.5 * ((M1 - 32.5) / 5.2) ** 2)
    p1_raw = turn_on_1 * (f1_power + f1_peak_low + f1_shoulder)

    # Secondary mass envelope below the instability gap
    f2_power = (M2 / 10.0) ** (-1.55)
    f2_peak_low = 2.1 * np.exp(-0.5 * ((M2 - 7.8) / 1.35) ** 2)
    f2_mid = 0.28 * np.exp(-0.5 * ((M2 - 23.0) / 11.0) ** 2)

    # Tilted ridge axis: lower lobe sweeps smoothly up-right toward (m2=37, m1=118)
    # matching the clean diagonal teardrop contour of the reference
    left_edge = 5.2 + 0.23 * np.maximum(M1 - 22.0, 0.0) + 0.0014 * np.maximum(M1 - 22.0, 0.0) ** 2
    left_wall = _sigmoid((M2 - left_edge) / 3.8)
    right_edge = 51.0 - 0.085 * np.maximum(M1 - 50.0, 0.0)
    right_wall = 1.0 - _sigmoid((M2 - right_edge) / 2.2)

    # Favor near-equal mass pairing along the diagonal
    q = np.clip(M2 / np.maximum(M1, 1e-6), 1e-6, 1.0)
    pairing = 0.22 + 0.78 * (q ** 1.15)

    # Compact low-mass peak right above diagonal near (m2=6.8, m1=9.0)
    low_peak = (
        1.15
        * np.exp(-0.5 * ((M2 - 6.8) / 2.1) ** 2)
        * np.exp(-0.5 * ((M1 - 9.0) / 2.4) ** 2)
    )

    # Broad orange triangle/shoulder around (m2=10..38, m1=15..44)
    shoulder_blob = (
        0.048
        * np.exp(-0.5 * ((M1 - 31.0) / 8.5) ** 2)
        * np.exp(-0.5 * ((M2 - 24.5) / 11.5) ** 2)
        * right_wall
    )

    # Smooth arched dome rising from (m2=28, m1=50) to rounded cap at (m2=38, m1=121)
    dome_center_m2 = 25.0 + 0.20 * np.clip(M1 - 35.0, 0.0, 85.0)
    dome_width_m2 = 14.5 - 0.078 * np.clip(M1 - 35.0, 0.0, 85.0)
    dome = (
        0.0018
        * np.exp(-0.5 * ((M2 - dome_center_m2) / dome_width_m2) ** 2)
        * np.exp(-((np.maximum(M1 - 45.0, 0.0) / 42.0) ** 1.8))
        * np.exp(-((np.maximum(M1 - 104.0, 0.0) / 14.5) ** 2.6))
        * right_wall
        * left_wall
    )

    # Smooth fade of main branch so it ends cleanly below m1 ~ 122
    top_cap = np.exp(-((np.maximum(M1 - 96.0, 0.0) / 20.0) ** 2.8))
    branch_low = (
        p1_raw * turn_on_2 * (f2_power + f2_peak_low + f2_mid) * pairing * right_wall * left_wall * top_cap
        + low_peak * turn_on_1 * turn_on_2
        + shoulder_blob
        + dome
    )
    branch_low = np.where(M1 >= M2, branch_low, 0.0)
    p_max_low = np.max(branch_low)

    # Upper-right island beyond the instability gap: calibrate directly in log units relative to p_max_low
    # so it renders as 2-3 crisp pale peach contours from (108,108) -> (124,138) -> (150,150)
    island_base = np.exp(-9.55) * p_max_low
    # Diagonal-aligned ridge tapering off above m1 - m2 > 22 and below m2 < 109
    island_diag = np.exp(-0.5 * ((M1 - M2) / 12.0) ** 2)
    island_start = _sigmoid((M2 - 117.5) / 4.2)
    island_m1_env = _sigmoid((M1 - 114.0) / 4.0) * (1.0 - 0.15 * np.exp(-0.5 * ((M1 - 150.0) / 15.0) ** 2))
    # Smooth soft arch peaking near (m2=134, m1=143)
    island_arch = np.exp(-0.5 * ((M1 - M2 - 4.0) / 10.5) ** 2) * _sigmoid((M2 - 116.0) / 4.5)
    upper_island = island_base * (0.55 * island_diag * island_start * island_m1_env + 0.65 * island_arch)

    p_joint = branch_low + np.where((M1 >= M2) & (M2 >= 103.0), upper_island, 0.0)

    # Strict upper triangle m1 >= m2
    p_joint = np.where(M1 >= M2, p_joint, 0.0)

    # Normalize to probability density
    dm = m_grid[1] - m_grid[0]
    total = np.sum(p_joint) * dm * dm
    p_joint /= total

    return p_joint


def _build_marginals(m_grid, p_joint):
    """Build smooth marginal curves and 90% credible bands matching the joint density."""
    # Exact numerical integrals from joint density
    dm = m_grid[1] - m_grid[0]
    p_m1_raw = np.sum(p_joint, axis=1) * dm
    p_m2_raw = np.sum(p_joint, axis=0) * dm

    # Smooth right marginal p(m1): clean shape from m1~5.5 to 150
    p1_med = (
        0.48 * np.exp(-0.5 * ((m_grid - 9.4) / 1.02) ** 2) * _sigmoid((m_grid - 7.3) / 0.42)
        + 0.022 * (m_grid / 14.0) ** (-2.35) * _sigmoid((m_grid - 7.5) / 0.7)
        + 0.0085 * np.exp(-0.5 * ((m_grid - 32.8) / 4.5) ** 2)
        + 0.0014 * (m_grid / 42.0) ** (-3.05) * _sigmoid((m_grid - 32.0) / 4.0)
    )
    # Blend slightly with actual integral to maintain tight fidelity
    p1_blend = 0.80 * p1_med + 0.20 * p_m1_raw
    p1_blend = np.where(m_grid < 6.0, 1e-8, p1_blend)
    p1_blend /= (np.sum(p1_blend) * dm)
    # Scale peak nicely to ~0.42 matching original
    p1_blend *= (0.42 / np.max(p1_blend))

    # Uncertainty band for p(m1)
    p1_rel_hi = 0.36 + 0.55 * np.clip((m_grid - 35.0) / 115.0, 0.0, 1.0)
    p1_rel_lo = 0.28 + 0.42 * np.clip((m_grid - 35.0) / 115.0, 0.0, 1.0)
    p1_hi = p1_blend * (1.0 + p1_rel_hi)
    p1_lo = p1_blend * (1.0 - p1_rel_lo)
    # Lower horizontal edge near m1 ~ 4.4-8.6 drops to 1e-6
    base_floor_mask = (m_grid >= 4.4) & (m_grid <= 8.6)
    p1_hi = np.where((m_grid >= 4.4) & (m_grid < 6.9), np.maximum(p1_hi, 0.0035 * np.exp(-((m_grid - 6.9) / 2.2) ** 2)), p1_hi)
    p1_hi = np.where(m_grid < 4.4, 1e-8, p1_hi)
    p1_lo = np.where(base_floor_mask, np.where(m_grid < 7.2, 1e-8, p1_lo), p1_lo)
    # Smooth sharp drop for p1_med at m1 ~ 6.1 (no exp overflow warning)
    p1_med_curve = np.where(m_grid < 6.0, 1e-8, p1_blend)
    ramp_p1 = 1e-6 * np.exp(np.clip((m_grid - 6.0) * 11.5, -60.0, 60.0))
    p1_med_curve = np.where((m_grid >= 6.0) & (m_grid < 6.75), np.minimum(ramp_p1, p1_blend), p1_med_curve)

    # Normalize the left and right branches of p(m2) cleanly around the gap
    m2_left_shape = (
        0.30 * np.exp(-0.5 * ((m_grid - 7.8) / 1.05) ** 2) * _sigmoid((m_grid - 5.1) / 0.38)
        + 0.017 * (m_grid / 14.0) ** (-1.45) * _sigmoid((m_grid - 6.2) / 0.8)
        + 0.0040 * np.exp(-0.5 * ((m_grid - 26.5) / 8.5) ** 2)
    )
    m2_left_blend = 0.82 * m2_left_shape + 0.18 * np.where(m_grid <= 44.5, p_m2_raw, 0.0)
    m2_right_shape = (
        3.8e-5 * np.exp(-0.018 * np.maximum(m_grid - 118.0, 0.0))
        * _sigmoid((m_grid - 116.5) / 0.45)
    )

    p2_med_curve = np.where(
        m_grid <= 44.6,
        np.where(m_grid >= 4.7, m2_left_blend, 1e-8),
        np.where(m_grid >= 116.2, m2_right_shape, 1e-8),
    )
    # Sharp vertical descent right at the two gap walls (no negative power warning)
    p2_med_curve = np.where(
        (m_grid >= 116.2) & (m_grid < 117.2),
        1e-6 * (np.maximum(m_grid - 116.0, 0.0) ** 2.5) + 1.2e-5,
        p2_med_curve,
    )

    # Shaded 90% credible band for p(m2)
    p2_hi = np.full_like(m_grid, 1e-8)
    p2_lo = np.full_like(m_grid, 1e-8)

    # Left branch band (seamless continuous taper across m2 = 38.8..51.6)
    left_main = (m_grid >= 4.0) & (m_grid <= 44.6)
    p2_hi[left_main] = p2_med_curve[left_main] * 1.48
    p2_lo[left_main] = p2_med_curve[left_main] * 0.68
    left_foot = (m_grid >= 3.8) & (m_grid < 5.2)
    p2_hi[left_foot] = np.maximum(p2_hi[left_foot], 0.0028 * _sigmoid((m_grid[left_foot] - 4.3) / 0.25))
    p2_lo[left_foot] = 1e-8
    gap_left_drop = (m_grid >= 38.8) & (m_grid <= 44.6)
    p2_lo[gap_left_drop] = 1e-8
    gap_left_ext = (m_grid > 44.6) & (m_grid <= 51.6)
    edge_hi_44 = p2_hi[np.searchsorted(m_grid, 44.6)]
    t_ext = (m_grid[gap_left_ext] - 44.6) / 7.0
    p2_hi[gap_left_ext] = edge_hi_44 * np.exp(-2.15 * t_ext)
    p2_lo[gap_left_ext] = 1e-8

    # Right branch band (starts smoothly at m2 ~ 102.0, rises to ~1.7e-4 at 118, tapers to 4.5e-5 at 150)
    right_band = m_grid >= 102.0
    mr = m_grid[right_band]
    ramp = _sigmoid((mr - 107.2) / 2.2)
    p2_hi[right_band] = ramp * 1.75e-4 * np.exp(-0.021 * np.maximum(mr - 118.0, 0.0))
    p2_lo_vals = np.where(mr < 125.0, 1e-8, 0.42 * m2_right_shape[right_band])
    p2_lo[right_band] = p2_lo_vals

    return p1_med_curve, p1_lo, p1_hi, p2_med_curve, p2_lo, p2_hi


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))

    # Theme / recolor hooks
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
        line_color = pal[0]
        band_color = pal[1] if len(pal) > 1 else pal[0]
    else:
        line_color = "#1C6FA8"
        band_color = "#77B0D7"

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    else:
        cmap = plt.get_cmap("Oranges")

    # Build grid and self-consistent densities
    m_grid = np.linspace(0.5, 150.0, 360)
    p_joint = _build_joint_density(m_grid)
    p1_med, p1_lo, p1_hi, p2_med, p2_lo, p2_hi = _build_marginals(m_grid, p_joint)

    # Compute log normalized joint density: log(p / max p)
    p_max = np.max(p_joint)
    with np.errstate(divide="ignore"):
        log_norm = np.where(p_joint > 0.0, np.log(p_joint / p_max), -99.0)

    # Mask exact lower triangle so contourf stays crisp at m1 = m2
    M2, M1 = np.meshgrid(m_grid, m_grid)
    log_norm_masked = np.ma.masked_where((M1 < M2) | (log_norm < -11.4), log_norm)

    # Figure geometry matching reference aspect ratio ~1.169 (1042x891)
    fig = plt.figure(figsize=(8.0, 6.84), facecolor="#FFFFFF")
    gs = gridspec.GridSpec(
        2, 3,
        width_ratios=[1.0, 0.235, 0.045],
        height_ratios=[0.245, 1.0],
        wspace=0.055,
        hspace=0.055,
        left=0.095, right=0.885, bottom=0.095, top=0.965,
    )

    ax_top = fig.add_subplot(gs[0, 0])
    ax_main = fig.add_subplot(gs[1, 0])
    ax_right = fig.add_subplot(gs[1, 1])
    ax_cbar = fig.add_subplot(gs[1, 2])

    # Discrete contour levels: 19 bands from -11.4 to 0.0 (step 0.6)
    levels = np.linspace(-11.4, 0.0, 20)
    cf = ax_main.contourf(
        M2, M1, log_norm_masked,
        levels=levels,
        cmap=cmap,
        vmin=-11.4,
        vmax=0.0,
        extend="neither",
        antialiased=True,
    )

    # Diagonal reference line m1 = m2
    ax_main.plot([0, 150], [0, 150], color="#111111", linestyle=(0, (4.2, 3.4)), linewidth=0.95, zorder=4)

    ax_main.set_xlim(0, 150)
    ax_main.set_ylim(0, 150)
    ax_main.set_xticks(np.arange(0, 141, 20))
    ax_main.set_yticks(np.arange(0, 141, 20))
    ax_main.xaxis.set_minor_locator(mticker.MultipleLocator(5))
    ax_main.yaxis.set_minor_locator(mticker.MultipleLocator(5))
    ax_main.tick_params(axis="both", which="major", direction="in", length=5.5, width=0.85, labelsize=10.5, pad=5)
    ax_main.tick_params(axis="both", which="minor", direction="in", length=2.8, width=0.65)
    ax_main.spines["top"].set_visible(False)
    ax_main.spines["right"].set_visible(False)
    ax_main.spines["left"].set_linewidth(0.85)
    ax_main.spines["bottom"].set_linewidth(0.85)
    ax_main.set_xlabel(r"次质量 $m_2\ (M_\odot)$", fontsize=11.5, labelpad=7)
    ax_main.set_ylabel(r"主质量 $m_1\ (M_\odot)$", fontsize=11.5, labelpad=7)

    # Top marginal p(m2) with crisp vertical walls at gap boundaries
    ax_top.fill_between(
        m_grid,
        np.maximum(p2_lo, 1e-8),
        np.maximum(p2_hi, 1e-8),
        color=band_color,
        alpha=0.92,
        linewidth=0.0,
        zorder=2,
    )
    left_mask = (m_grid >= 4.7) & (m_grid <= 44.6)
    right_mask = m_grid >= 116.2
    m2_l = np.concatenate([[4.7], m_grid[left_mask], [44.6]])
    p2_l = np.concatenate([[1e-8], p2_med[left_mask], [1e-8]])
    m2_r = np.concatenate([[116.2], m_grid[right_mask]])
    p2_r = np.concatenate([[1e-8], p2_med[right_mask]])
    ax_top.plot(m2_l, p2_l, color=line_color, linewidth=2.15, zorder=3)
    ax_top.plot(m2_r, p2_r, color=line_color, linewidth=2.15, zorder=3)
    ax_top.set_yscale("log")
    ax_top.set_xlim(0, 150)
    ax_top.set_ylim(1e-6, 2.2)
    ax_top.set_xticks(np.arange(0, 141, 20))
    ax_top.xaxis.set_minor_locator(mticker.MultipleLocator(5))
    ax_top.set_xticklabels([])
    ax_top.set_yticks([1e-6, 1e-3, 1e0])
    ax_top.set_yticklabels([r"$10^{-6}$", r"$10^{-3}$", r"$10^{0}$"])
    ax_top.yaxis.set_minor_locator(mticker.NullLocator())
    ax_top.tick_params(axis="x", which="major", direction="in", length=5.0, width=0.9)
    ax_top.tick_params(axis="x", which="minor", direction="in", length=2.6, width=0.65)
    ax_top.tick_params(axis="y", which="major", direction="in", length=5.0, width=0.9, labelsize=11.0, pad=4)
    ax_top.spines["top"].set_visible(False)
    ax_top.spines["right"].set_visible(False)
    ax_top.spines["left"].set_linewidth(0.9)
    ax_top.spines["bottom"].set_linewidth(0.9)
    ax_top.set_ylabel(r"$p(m_2)\ (M_\odot^{-1})$", fontsize=11.5, labelpad=4)

    # Gap bracket annotation inside top marginal panel
    gap_l, gap_r = 45.0, 116.0
    bar_y = 0.092
    cap_lo, cap_hi = 0.006, 1.35
    ax_top.plot([gap_l, gap_r], [bar_y, bar_y], color="#111111", linewidth=1.25, zorder=5)
    ax_top.plot([gap_l, gap_l], [cap_lo, cap_hi], color="#111111", linewidth=1.25, zorder=5)
    ax_top.plot([gap_r, gap_r], [cap_lo, cap_hi], color="#111111", linewidth=1.25, zorder=5)
    ax_top.text(
        0.5 * (gap_l + gap_r), 0.011,
        "对不稳定间隙",
        ha="center", va="center",
        fontsize=11.5, color="#111111", zorder=6,
    )

    # Right marginal p(m1)
    ax_right.fill_betweenx(
        m_grid,
        np.maximum(p1_lo, 1e-8),
        np.maximum(p1_hi, 1e-8),
        color=band_color,
        alpha=0.92,
        linewidth=0.0,
        zorder=2,
    )
    p1_mask = m_grid >= 6.0
    ax_right.plot(
        np.concatenate([[1e-8], p1_med[p1_mask]]),
        np.concatenate([[6.0], m_grid[p1_mask]]),
        color=line_color, linewidth=2.15, zorder=3,
    )
    ax_right.set_xscale("log")
    ax_right.set_ylim(0, 150)
    ax_right.set_xlim(1e-6, 2.2)
    ax_right.set_yticks(np.arange(0, 141, 20))
    ax_right.yaxis.set_minor_locator(mticker.MultipleLocator(5))
    ax_right.set_yticklabels([])
    ax_right.set_xticks([1e-6, 1e-3, 1e0])
    ax_right.set_xticklabels([r"$10^{-6}$", r"$10^{-3}$", r"$10^{0}$"])
    ax_right.xaxis.set_minor_locator(mticker.NullLocator())
    ax_right.tick_params(axis="y", which="major", direction="in", length=5.0, width=0.9)
    ax_right.tick_params(axis="y", which="minor", direction="in", length=2.6, width=0.65)
    ax_right.tick_params(axis="x", which="major", direction="in", length=5.0, width=0.9, labelsize=11.0, pad=5)
    ax_right.spines["top"].set_visible(False)
    ax_right.spines["right"].set_visible(False)
    ax_right.spines["left"].set_linewidth(0.9)
    ax_right.spines["bottom"].set_linewidth(0.9)
    ax_right.set_xlabel(r"$p(m_1)\ (M_\odot^{-1})$", fontsize=11.5, labelpad=7)

    # Colorbar with exact tick spacing 1.8 from -10.8 to 0
    cbar = fig.colorbar(cf, cax=ax_cbar, ticks=[0, -1.8, -3.6, -5.4, -7.2, -9.0, -10.8])
    cbar.ax.set_yticklabels(["0", "-1.8", "-3.6", "-5.4", "-7.2", "-9.0", "-10.8"])
    cbar.ax.tick_params(direction="in", length=4.2, width=0.85, labelsize=11.0, pad=5)
    cbar.outline.set_linewidth(0.9)
    cbar.outline.set_edgecolor("#111111")
    cbar.set_label(r"对数归一化密度 $\log(p(m_1, m_2)/\max p(m_1, m_2))$", fontsize=11.0, labelpad=10)

    # Position colorbar axis cleanly matching reference width and gap
    pos_r = ax_right.get_position()
    pos_m = ax_main.get_position()
    ax_cbar.set_position([pos_r.x1 + 0.044, pos_m.y0, 0.036, pos_m.height])

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
