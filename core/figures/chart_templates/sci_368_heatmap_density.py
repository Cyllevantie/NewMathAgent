# -*- coding: utf-8 -*-
"""1:1 replication of Nature data figure d00368 (optical position-time 2D field map)."""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_theme():
    """Return (cmap, line_color, arrow_color) respecting NMA_FIG_* theme hooks."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or cust_env:
        pal = get_palette("auto")
        if cmap_env and cmap_env.lower() != "viridis":
            cmap = plt.get_cmap(cmap_env)
        else:
            # Build a high-contrast sequential/diverging gradient from the active palette
            stops = [pal[3], pal[5] if len(pal) > 5 else pal[1], pal[1], pal[2], pal[4] if len(pal) > 4 else pal[0]]
            cmap = LinearSegmentedColormap.from_list("nma_palette_field", stops)
        line_color = pal[0]
        arrow_color = "#FFFFFF"
    elif cmap_env:
        cmap = plt.get_cmap(cmap_env)
        line_color = "#FF0000"
        arrow_color = "#FFFFFF"
    else:
        cmap = plt.get_cmap("viridis")
        line_color = "#FF0000"
        arrow_color = "#FFFFFF"

    return cmap, line_color, arrow_color


def build_field_data():
    """Synthesize folded round-trip cavity optical position-time intensity map."""
    t_min, t_max = -214.0, 214.0
    nt = 900
    ny_half = 360
    t = np.linspace(t_min, t_max, nt)
    y_top = np.linspace(0.0, 6.0, ny_half, endpoint=False)
    y_bot = np.linspace(6.0, 12.0, ny_half, endpoint=True)
    y_all = np.concatenate([y_top, y_bot])

    # Modulation period corresponding to f_mod = 7 GHz ≈ f_rep,0
    period = 1000.0 / 7.0  # 142.857 ps
    centers_base = np.array([-period, 0.0, period])

    # Upper pass (0 -> 6 mm): smooth gently curving optical pulse envelope
    u1 = y_top / 6.0
    shift_top = 0.8 + 0.9 * np.sin(np.pi * u1) - 2.3 * (u1 ** 2.0)
    sigma_top = 14.3 - 0.6 * np.sin(np.pi * u1) + 1.0 * (u1 ** 1.6)
    amp_top = 0.94 - 0.04 * np.sin(np.pi * u1) + 0.06 * (u1 ** 2.2)
    amp_top *= 1.0 - 0.004 * np.sin(2.0 * np.pi * y_top / 2.4)

    # Lower pass (6 -> 0 mm): subtle step discontinuity at fold (y=6), brightest near mid-cavity
    u2 = (y_bot - 6.0) / 6.0
    shift_bot = -3.4 + 2.8 * (u2 ** 1.05) + 0.4 * np.sin(np.pi * u2)
    sigma_bot = 15.6 - 1.1 * (u2 ** 1.15)
    amp_bot = 1.04 - 0.11 * (u2 ** 1.25)
    amp_bot *= 1.0 + 0.004 * np.sin(2.0 * np.pi * (y_bot - 6.0) / 2.4)

    field = np.zeros((y_all.size, nt), dtype=float)

    def add_pulses(row_slice, shifts, sigmas, amps, super_exp=2.05):
        dt_grid = t[None, :, None] - (centers_base[None, None, :] + shifts[:, None, None])
        band_scale = np.array([1.0, 0.995, 0.99])[None, None, :]
        # Smooth Gaussian-like optical pulse envelope with gentle shoulder
        norm_d = np.abs(dt_grid / (sigmas[:, None, None] * np.sqrt(2.0)))
        pulses = amps[:, None, None] * band_scale * np.exp(-(norm_d ** super_exp))
        # Subtle pedestal wings matching EO-sampled intensity trace
        wings = 0.045 * amps[:, None, None] * np.exp(-0.5 * (dt_grid / (sigmas[:, None, None] * 1.48)) ** 2)
        total = np.sum(pulses + wings, axis=2)
        field[row_slice, :] = np.clip(total, 0.0, 1.0)

    add_pulses(slice(0, ny_half), shift_top, sigma_top, amp_top, super_exp=2.05)
    add_pulses(slice(ny_half, 2 * ny_half), shift_bot, sigma_bot, amp_bot, super_exp=2.08)

    # Mild subtle asymmetry near the fold at y=6 to mimic cavity reflection seam
    return t, y_all, field


def render_figure(out_png: Path):
    cmap, line_color, arrow_color = resolve_theme()
    t, y_all, field = build_field_data()

    # Target reference aspect ratio: 1037 / 759 = 1.3663
    fig_w = 7.0
    fig_h = 7.0 / (1037.0 / 759.0)
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=240, facecolor="#FFFFFF")

    # Axes placement matching reference margins:
    # left=0.121, right=0.043, top=0.117, bottom=0.166
    ax = fig.add_axes([0.121, 0.166, 0.836, 0.717])

    ax.imshow(
        field,
        extent=[t[0], t[-1], y_all[-1], y_all[0]],
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
        origin="upper",
        zorder=1,
    )

    # Axis limits & ticks
    ax.set_xlim(-214.0, 214.0)
    ax.set_ylim(12.0, 0.0)

    xticks = [-200, -150, -100, -50, 0, 50, 100, 150, 200]
    ax.set_xticks(xticks)
    ax.set_xticklabels([str(x) for x in xticks], fontsize=11.8, color="#1A1A1A")

    yticks = list(range(13))
    ylabels = ["0", "1", "2", "3", "4", "5", "6", "5", "4", "3", "2", "1", "0"]
    ax.set_yticks(yticks)
    ax.set_yticklabels(ylabels, fontsize=11.8, color="#1A1A1A")

    ax.tick_params(axis="x", which="major", direction="in", length=5.5, width=0.95,
                   top=False, bottom=True, pad=5, colors="#111111")
    ax.tick_params(axis="y", which="major", direction="in", length=0.0, width=0.0,
                   left=False, right=False, pad=6, colors="#111111")

    for spine in ax.spines.values():
        spine.set_color("#111111")
        spine.set_linewidth(0.95)
        spine.set_zorder(6)

    # Axis labels (localized Chinese)
    ax.set_xlabel("时间 (ps)", fontsize=13.0, color="#111111", labelpad=8)
    ax.set_ylabel("位置 (mm)", fontsize=13.0, color="#111111", labelpad=8)

    # Dashed group-velocity reference line at t = 0 ps (11 crisp dashes)
    ax.plot(
        [0.0, 0.0],
        [0.0, 12.0],
        color=line_color,
        linewidth=3.1,
        linestyle=(0, (4.3, 2.2)),
        solid_capstyle="butt",
        zorder=3,
    )

    # Bottom RF-delay marker: vertical white line + opposing white arrows
    ax.plot([0.0, 0.0], [10.76, 11.98], color=arrow_color, linewidth=1.7, solid_capstyle="butt", zorder=4)
    # Left arrow pointing right toward t=0
    ax.annotate(
        "",
        xy=(-2.0, 11.30),
        xytext=(-37.0, 11.30),
        arrowprops=dict(arrowstyle="-|>,head_length=0.60,head_width=0.29",
                        color=arrow_color, lw=2.1, shrinkA=0, shrinkB=0),
        zorder=5,
    )
    # Right arrow pointing left toward t=0
    ax.annotate(
        "",
        xy=(2.0, 11.30),
        xytext=(37.0, 11.30),
        arrowprops=dict(arrowstyle="-|>,head_length=0.60,head_width=0.29",
                        color=arrow_color, lw=2.1, shrinkA=0, shrinkB=0),
        zorder=5,
    )

    # Custom crisp legend box in upper left (axes fraction coordinates)
    box_x, box_y, box_w, box_h = 0.044, 0.720, 0.285, 0.228
    leg_box = patches.Rectangle(
        (box_x, box_y), box_w, box_h,
        transform=ax.transAxes,
        facecolor="#FFFFFF",
        edgecolor="#111111",
        linewidth=1.0,
        zorder=7,
    )
    ax.add_patch(leg_box)

    # Legend row 1: two bold dashed segments + v_g = 2 L f_{rep,0}
    row1_y = box_y + box_h * 0.68
    ax.plot(
        [box_x + 0.022, box_x + 0.048], [row1_y, row1_y],
        transform=ax.transAxes, color=line_color, lw=3.2, solid_capstyle="butt", zorder=8,
    )
    ax.plot(
        [box_x + 0.068, box_x + 0.094], [row1_y, row1_y],
        transform=ax.transAxes, color=line_color, lw=3.2, solid_capstyle="butt", zorder=8,
    )
    ax.text(
        box_x + 0.110, row1_y,
        r"$v_{\mathrm{g}} = 2Lf_{\mathrm{rep},0}$",
        transform=ax.transAxes,
        fontsize=12.4,
        color="#111111",
        va="center",
        ha="left",
        zorder=8,
    )

    # Legend row 2: hollow white arrow with black outline + 射频延迟
    row2_y = box_y + box_h * 0.28
    ax0_x = box_x + 0.022
    ax1_x = box_x + 0.094
    arrow_poly = np.array([
        [ax0_x, row2_y - 0.0070],
        [ax1_x - 0.021, row2_y - 0.0070],
        [ax1_x - 0.021, row2_y - 0.0155],
        [ax1_x, row2_y],
        [ax1_x - 0.021, row2_y + 0.0155],
        [ax1_x - 0.021, row2_y + 0.0070],
        [ax0_x, row2_y + 0.0070],
    ])
    hollow_arrow = patches.Polygon(
        arrow_poly, closed=True, transform=ax.transAxes,
        facecolor="#FFFFFF", edgecolor="#111111", linewidth=0.90, zorder=8,
    )
    ax.add_patch(hollow_arrow)
    ax.text(
        box_x + 0.110, row2_y,
        "射频延迟",
        transform=ax.transAxes,
        fontsize=12.0,
        color="#111111",
        va="center",
        ha="left",
        zorder=8,
    )

    # Top title equation above upper-left of axes
    fig.text(
        0.135, 0.899,
        r"$f_{\mathrm{mod}} = 7\ \mathrm{GHz} \approx f_{\mathrm{rep},0}$",
        fontsize=13.0,
        color="#111111",
        va="bottom",
        ha="left",
    )

    # Panel label "a"
    fig.text(
        0.049, 0.898,
        "a",
        fontsize=15.5,
        fontweight="bold",
        color="#111111",
        va="bottom",
        ha="left",
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF", bbox_inches="tight", pad_inches=0.14)
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    render_figure(out_png)


if __name__ == "__main__":
    main()
