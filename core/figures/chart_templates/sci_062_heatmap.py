import os
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, FancyArrowPatch

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette, get_colormap

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _make_original_cmaps():
    fwd_cmap = LinearSegmentedColormap.from_list(
        "nat_phot_fwd",
        [
            (0.00, "#000000"),
            (0.18, "#133E00"),
            (0.42, "#35A802"),
            (0.62, "#5FD41C"),
            (0.80, "#A9E888"),
            (0.93, "#E4F8DA"),
            (1.00, "#FFFFFF"),
        ],
        N=256,
    )
    bwd_cmap = LinearSegmentedColormap.from_list(
        "nat_phot_bwd",
        [
            (0.00, "#000000"),
            (0.20, "#4B004B"),
            (0.45, "#A70BA6"),
            (0.65, "#DE36DD"),
            (0.82, "#EC9BEB"),
            (0.94, "#F7DCF7"),
            (1.00, "#FFFFFF"),
        ],
        N=256,
    )
    return fwd_cmap, bwd_cmap


def _resolve_theme():
    use_custom_pal = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    use_custom_cmap = bool(os.environ.get("NMA_FIG_CMAP"))

    fwd_orig, bwd_orig = _make_original_cmaps()

    if use_custom_cmap:
        cmap_name = os.environ["NMA_FIG_CMAP"]
        try:
            shared = plt.get_cmap(cmap_name)
        except Exception:
            shared = get_colormap()
        cmap_fwd = shared
        cmap_bwd = shared
    else:
        cmap_fwd, cmap_bwd = fwd_orig, bwd_orig

    if use_custom_pal:
        pal = get_palette("auto")
        fwd_title_color = pal[0]
        bwd_title_color = pal[1]
        ring_color = pal[2] if len(pal) > 2 else "#E64B35"
        core_color = pal[3] if len(pal) > 3 else "#F39B7F"
    else:
        fwd_title_color = "#12C90E"
        bwd_title_color = "#E80CE4"
        ring_color = "#FE0000"
        core_color = "#FFFF00"

    return cmap_fwd, cmap_bwd, fwd_title_color, bwd_title_color, ring_color, core_color


def _draw_double_arrow(ax, cx, cy, length, angle_deg, lw=0.95, mut=4.2):
    ang = np.deg2rad(angle_deg)
    dx = 0.5 * length * np.cos(ang)
    dy = 0.5 * length * np.sin(ang)
    arr = FancyArrowPatch(
        (cx - dx, cy - dy),
        (cx + dx, cy + dy),
        arrowstyle="<|-|>",
        mutation_scale=mut,
        linewidth=lw,
        color="#050505",
        shrinkA=0,
        shrinkB=0,
        zorder=15,
    )
    ax.add_patch(arr)


def _draw_polarization_inset(parent_ax, bounds, ring_color, core_color, azimuthal=False):
    ins = parent_ax.inset_axes(bounds, transform=parent_ax.transAxes, zorder=12)
    ins.set_xlim(-1.04, 1.04)
    ins.set_ylim(-1.04, 1.04)
    ins.set_aspect("equal")
    ins.set_xticks([])
    ins.set_yticks([])
    for sp in ins.spines.values():
        sp.set_visible(False)
    ins.set_facecolor("none")

    # Outer red ring with black border
    outer = Circle((0, 0), 0.98, facecolor=ring_color, edgecolor="#000000", linewidth=1.15, zorder=11)
    # White annular gap
    gap = Circle((0, 0), 0.58, facecolor="#FFFFFF", edgecolor="none", zorder=12)
    # Inner yellow core
    core = Circle((0, 0), 0.45, facecolor=core_color, edgecolor="none", zorder=13)
    ins.add_patch(outer)
    ins.add_patch(gap)
    ins.add_patch(core)

    # 6 vertical double-headed arrows inside yellow core (1-2-2-1 symmetric layout)
    core_arrows = [
        (-0.23, 0.00, 0.31),
        (-0.08, 0.16, 0.31),
        (-0.08, -0.16, 0.31),
        (0.08, 0.16, 0.31),
        (0.08, -0.16, 0.31),
        (0.23, 0.00, 0.31),
    ]
    for x, y, L in core_arrows:
        _draw_double_arrow(ins, x, y, L, 90.0, lw=0.84, mut=3.6)

    # 6 double-headed arrows around outer ring at 0, 60, 120, 180, 240, 300 deg
    r_mid = 0.775
    for deg in [0, 60, 120, 180, 240, 300]:
        rad = np.deg2rad(deg)
        x = r_mid * np.cos(rad)
        y = r_mid * np.sin(rad)
        arrow_ang = (deg + 90.0) if azimuthal else 90.0
        _draw_double_arrow(ins, x, y, 0.34, arrow_ang, lw=0.90, mut=4.0)


def _synth_data():
    rng = np.random.default_rng(11062)

    # Panel 1: Forward (21 x 21), X in [20, 80], Y in [0, 40]
    x1 = np.linspace(20.0, 80.0, 21)
    y1 = np.linspace(0.0, 40.0, 21)
    X1, Y1 = np.meshgrid(x1, y1)
    # Smooth diagonal rise from top-left (20,40)=~1 to broad bottom-right peak (70,3)=100
    g1 = np.exp(-0.5 * ((X1 - 70.0) / 38.0) ** 2 - 0.5 * ((Y1 - 3.0) / 31.5) ** 2)
    z1_raw = g1 * (0.24 + 0.76 * np.sin(np.deg2rad(np.clip((X1 - 6.0) * 1.15, 0, 95))) ** 1.08)
    z1_raw = z1_raw + 0.22 * np.exp(-0.5 * ((X1 - 80.0) / 26.0) ** 2 - 0.5 * ((Y1 - 32.0) / 22.0) ** 2)
    z1 = 1.0 + 99.0 * (z1_raw - z1_raw.min()) / (z1_raw.max() - z1_raw.min())

    # Panel 2: Backward parallel (22 x 21), X in [20, 80], Y in [40, 70]
    x2 = np.linspace(20.0, 80.0, 21)
    y2 = np.linspace(40.0, 70.0, 22)
    X2, Y2 = np.meshgrid(x2, y2)
    peak2 = np.exp(-0.5 * ((X2 - 48.0) / 25.0) ** 2 - 0.5 * ((Y2 - 57.0) / 14.0) ** 2)
    shoulder2 = 0.55 * np.exp(-0.5 * ((X2 - 64.0) / 30.0) ** 2 - 0.5 * ((Y2 - 60.0) / 13.0) ** 2)
    left_lift2 = 0.34 * np.exp(-0.5 * ((X2 - 28.0) / 18.0) ** 2 - 0.5 * ((Y2 - 63.0) / 8.0) ** 2)
    top_roll2 = 1.0 - 0.44 * np.exp(-0.5 * ((Y2 - 70.5) / 2.3) ** 2)
    # Subtle horizontal experimental row banding
    row_mod2 = 0.040 * np.sin(np.linspace(0, 7.5 * np.pi, len(y2)))[:, None] + rng.normal(0, 0.022, (len(y2), 1))
    z2_raw = (peak2 + 0.52 * shoulder2 + left_lift2) * top_roll2 + row_mod2 * np.clip(peak2 + 0.35, 0, 1)
    z2 = 1.9 + 9.0 * (z2_raw - z2_raw.min()) / (z2_raw.max() - z2_raw.min())

    # Panel 3: Backward azimuthal (22 x 21), X in [20, 80], Y in [40, 70]
    X3, Y3 = X2, Y2
    peak3 = np.exp(-0.5 * ((X3 - 29.0) / 20.0) ** 2 - 0.5 * ((Y3 - 64.0) / 9.2) ** 2)
    ridge3 = 0.52 * np.exp(-0.5 * ((X3 - 45.0) / 32.0) ** 2 - 0.5 * ((Y3 - 58.0) / 10.5) ** 2)
    tail3 = 0.30 * np.exp(-0.5 * ((X3 - 62.0) / 28.0) ** 2 - 0.5 * ((Y3 - 53.0) / 10.0) ** 2)
    top_roll3 = 1.0 - 0.46 * np.exp(-0.5 * ((Y3 - 70.6) / 2.3) ** 2)
    row_mod3 = 0.038 * np.cos(np.linspace(0, 8.2 * np.pi, len(y2)))[:, None] + rng.normal(0, 0.020, (len(y2), 1))
    z3_raw = (peak3 + 0.62 * ridge3 + 0.35 * tail3) * top_roll3 + row_mod3 * np.clip(peak3 + 0.30, 0, 1)
    z3 = 3.0 + 24.0 * (z3_raw - z3_raw.min()) / (z3_raw.max() - z3_raw.min())

    return z1, z2, z3


def _style_heatmap_ax(ax, xticks, yticks, ylabel=None):
    ax.set_xticks(xticks)
    ax.set_yticks(yticks)
    ax.tick_params(
        axis="both",
        which="major",
        direction="in",
        length=4.2,
        width=0.95,
        labelsize=10.5,
        pad=4.5,
        top=False,
        right=False,
    )
    for spine in ax.spines.values():
        spine.set_linewidth(0.95)
        spine.set_color("#111111")
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=12.5, labelpad=6)


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00062.png"
    )

    cmap_fwd, cmap_bwd, fwd_color, bwd_color, ring_color, core_color = _resolve_theme()
    z1, z2, z3 = _synth_data()

    # Exact 3:1 ultra-wide canvas matching original 1911x638 (ar=2.995)
    fig = plt.figure(figsize=(11.65, 4.06), facecolor="#FFFFFF")

    # Precise manual axes geometry matching original spacing & true 1:1 square panels
    pw, ph = 0.206, 0.592
    py = 0.150
    cbw, cbgap = 0.017, 0.0115

    # Panel 1 (Forward)
    x_p1 = 0.085
    ax1 = fig.add_axes([x_p1, py, pw, ph])
    cax1 = fig.add_axes([x_p1 + pw + cbgap, py, cbw, ph])

    # Panel 2 (Backward - linear)
    x_p2 = 0.396
    ax2 = fig.add_axes([x_p2, py, pw, ph])
    cax2 = fig.add_axes([x_p2 + pw + cbgap, py, cbw, ph])

    # Panel 3 (Backward - azimuthal)
    x_p3 = 0.706
    ax3 = fig.add_axes([x_p3, py, pw, ph])
    cax3 = fig.add_axes([x_p3 + pw + cbgap, py, cbw, ph])

    # Main suptitle
    fig.text(
        0.50,
        0.885,
        "前向与后向相干散射功率随偏振角分布",
        ha="center",
        va="center",
        fontsize=12.8,
        fontweight="normal",
        color="#0F172A",
    )

    # Panel titles ("前向" over panel 1, "后向" centered between panel 2 and panel 3)
    ax1.set_title("前向", fontsize=12.0, color=fwd_color, pad=6.5, fontweight="normal")
    bwd_center_x = 0.5 * ((x_p2 + pw + cbgap + cbw) + x_p3)
    fig.text(
        bwd_center_x,
        py + ph + 0.032,
        "后向",
        ha="center",
        va="center",
        fontsize=12.0,
        color=bwd_color,
        fontweight="normal",
    )

    # Render Panel 1
    im1 = ax1.imshow(
        z1,
        origin="lower",
        extent=[18.5, 81.5, -1.0, 41.0],
        aspect="auto",
        interpolation="nearest",
        cmap=cmap_fwd,
        vmin=1.0,
        vmax=100.0,
    )
    _style_heatmap_ax(ax1, [20, 40, 60, 80], [0, 10, 20, 30, 40], ylabel=r"$\theta_{\mathrm{min\,S}}\ (^\circ)$")
    cb1 = fig.colorbar(im1, cax=cax1)
    cb1.set_ticks([20, 40, 60, 80, 100])
    cb1.ax.tick_params(labelsize=10.5, length=3.0, width=0.85, pad=4.0)
    cb1.outline.set_linewidth(0.9)
    _draw_polarization_inset(ax1, [0.008, 0.592, 0.402, 0.402], ring_color, core_color, azimuthal=False)

    # Render Panel 2
    im2 = ax2.imshow(
        z2,
        origin="lower",
        extent=[18.5, 81.5, 39.3, 70.7],
        aspect="auto",
        interpolation="nearest",
        cmap=cmap_bwd,
        vmin=1.9,
        vmax=10.9,
    )
    _style_heatmap_ax(ax2, [20, 40, 60, 80], [40, 50, 60, 70])
    cb2 = fig.colorbar(im2, cax=cax2)
    cb2.set_ticks([2, 4, 6, 8, 10])
    cb2.ax.tick_params(labelsize=10.5, length=3.0, width=0.85, pad=4.0)
    cb2.outline.set_linewidth(0.9)
    _draw_polarization_inset(ax2, [0.594, 0.006, 0.402, 0.402], ring_color, core_color, azimuthal=False)

    # Render Panel 3
    im3 = ax3.imshow(
        z3,
        origin="lower",
        extent=[18.5, 81.5, 39.3, 70.7],
        aspect="auto",
        interpolation="nearest",
        cmap=cmap_bwd,
        vmin=3.0,
        vmax=27.0,
    )
    _style_heatmap_ax(ax3, [20, 40, 60, 80], [40, 50, 60, 70])
    cb3 = fig.colorbar(im3, cax=cax3)
    cb3.set_ticks([5, 10, 15, 20, 25])
    cb3.ax.tick_params(labelsize=10.5, length=3.0, width=0.85, pad=4.0)
    cb3.outline.set_linewidth(0.9)
    _draw_polarization_inset(ax3, [0.594, 0.006, 0.402, 0.402], ring_color, core_color, azimuthal=True)

    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.36)
    plt.close(fig)


if __name__ == "__main__":
    main()
