"""Standalone 1:1 Matplotlib replication of d00632 (Nature ultrafast spectroscopy Fig. 1).

Panels:
  a: 3D isometric twisted heterostructure schematic with pump/probe wavepackets & gate circuit
  b: Five-stage ultrafast band-evolution diagram (I-V) along Δt with axis breaks
  c: Differential reflectance pump-probe modulation schematic
  d: Static reflectance heatmap R'(E, Vg, ν) with contour lines and colorbar
  e: Transient reflectance heatmap ΔR/R (Δt = 13 ps) with left/right scaling divider
  f: Transient reflectance heatmap ΔR/R (Δt = 300 ps)
  g: Exciton and trion |ΔR/R| traces versus gate voltage Vg with fractional-state annotations

All labels are accurately localized in Chinese and use theme-recolorable hooks via env vars.
"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_theme():
    """Return exact original colors by default, or recolored theme when env vars are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_discrete = bool(pal_env or custom_env)

    if recolor_discrete:
        pal = get_palette("auto")
        if len(pal) < 6:
            pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]
        theme = {
            "probe": pal[4] if len(pal) > 4 else pal[0],
            "pump": pal[0],
            "graphite_top": "#5A5E63",
            "graphite_side": "#3A3D40",
            "hbn_top": pal[1],
            "hbn_side": "#5A7D95",
            "tmote_top": pal[2],
            "tmote_side": "#1E6B5C",
            "lhb_fill": pal[2],
            "exciton": pal[3],
            "trion": pal[0],
            "frac_green": pal[2],
            "arrow_pump": pal[0],
        }
    else:
        theme = {
            "probe": "#EE9D80",
            "pump": "#E32222",
            "graphite_top": "#66686A",
            "graphite_side": "#3D3F41",
            "hbn_top": "#B0CAE0",
            "hbn_side": "#7E9CB5",
            "tmote_top": "#9AD15E",
            "tmote_side": "#6D9E3A",
            "lhb_fill": "#B9DE8E",
            "exciton": "#111111",
            "trion": "#F15A29",
            "frac_green": "#009444",
            "arrow_pump": "#E32222",
        }

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    else:
        stops = [
            (0.00, "#5B0A0A"),
            (0.14, "#A61C12"),
            (0.28, "#D4583B"),
            (0.42, "#EFA585"),
            (0.50, "#F7F8F9"),
            (0.58, "#9FC3DD"),
            (0.72, "#4682B4"),
            (0.86, "#1E4378"),
            (1.00, "#081C44"),
        ]
        cmap = LinearSegmentedColormap.from_list("nature_rdbu_rich", stops, N=512)

    return theme, cmap


def _draw_wavepacket(ax, x0, y0, x1, y1, color, n_cycles=4.2, amp=0.04, lw=1.45, alpha=1.0, zorder=8):
    """Draw a Gaussian-modulated sine wavepacket arrow from (x0, y0) to (x1, y1)."""
    dx, dy = x1 - x0, y1 - y0
    L = float(np.hypot(dx, dy))
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux

    # Wavepacket covers first 72% of segment, arrow shaft fills rest
    t = np.linspace(0.0, 0.72, 260)
    env = np.exp(-((t - 0.36) / 0.165) ** 2)
    wave = amp * env * np.sin(2.0 * np.pi * n_cycles * (t - 0.36) / 0.72)
    wx = x0 + t * dx + wave * nx
    wy = y0 + t * dy + wave * ny
    ax.plot(wx, wy, color=color, lw=lw, solid_capstyle="round", alpha=alpha, zorder=zorder)

    # Straight arrow tip from end of wavepacket to target
    ax.annotate(
        "",
        xy=(x1, y1),
        xytext=(x0 + 0.70 * dx, y0 + 0.70 * dy),
        arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.35", color=color, lw=lw, alpha=alpha),
        zorder=zorder,
    )


def _draw_iso_slab(ax, cx, cy, wx=0.145, wy=0.056, h=0.045, angle_deg=0.0, top_col="#B0CAE0", side_col="#7E9CB5", edge_col="#1D1D1D", lw=0.95, zorder=2):
    """Draw a 3D isometric diamond/parallelogram slab with subtle rotation for twist depiction."""
    theta = np.deg2rad(angle_deg)
    # 4 corners of top face (clockwise from top)
    base = np.array([
        [0.0, wy],
        [wx, 0.0],
        [0.0, -wy],
        [-wx, 0.0],
    ])
    c, s = np.cos(theta), np.sin(theta)
    rot = np.array([[c * base[i, 0] - s * base[i, 1] * 0.45,
                     s * base[i, 0] * 0.25 + c * base[i, 1]] for i in range(4)])
    top_pts = rot + np.array([cx, cy])

    # Left-front side face (corners 3 -> 2 -> 2-h -> 3-h)
    left_face = np.vstack([top_pts[3], top_pts[2], top_pts[2] - [0, h], top_pts[3] - [0, h]])
    # Right-front side face (corners 2 -> 1 -> 1-h -> 2-h)
    right_face = np.vstack([top_pts[2], top_pts[1], top_pts[1] - [0, h], top_pts[2] - [0, h]])

    # Slightly darker shade for right side to give 3D lighting
    def _darken(hex_col, factor=0.82):
        hex_col = hex_col.lstrip("#")
        rgb = np.array([int(hex_col[i:i+2], 16) for i in (0, 2, 4)]) * factor
        return "#%02X%02X%02X" % tuple(np.clip(rgb.astype(int), 0, 255))

    ax.add_patch(patches.Polygon(left_face, closed=True, facecolor=side_col, edgecolor=edge_col, lw=lw, zorder=zorder))
    ax.add_patch(patches.Polygon(right_face, closed=True, facecolor=_darken(side_col, 0.80), edgecolor=edge_col, lw=lw, zorder=zorder))
    ax.add_patch(patches.Polygon(top_pts, closed=True, facecolor=top_col, edgecolor=edge_col, lw=lw, zorder=zorder + 0.1))
    return top_pts


def _draw_panel_a(fig, theme):
    """Draw Panel a: 3D stacked heterostructure device + incoming beams + gate circuit."""
    ax = fig.add_axes([0.005, 0.675, 0.295, 0.312])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    cx = 0.37
    # Stacked slabs bottom to top (tight van der Waals stack)
    # Bottom graphite
    p_bg = _draw_iso_slab(ax, cx, 0.145, wx=0.25, wy=0.082, h=0.046,
                          top_col=theme["graphite_top"], side_col=theme["graphite_side"], zorder=2)
    # Bottom h-BN
    p_bh = _draw_iso_slab(ax, cx, 0.228, wx=0.25, wy=0.082, h=0.056,
                          top_col=theme["hbn_top"], side_col=theme["hbn_side"], zorder=4)
    # Twisted bilayer tMoTe2 (two thin green sheets with slight twist)
    p_m1 = _draw_iso_slab(ax, cx, 0.278, wx=0.245, wy=0.078, h=0.017, angle_deg=-5.5,
                          top_col=theme["tmote_top"], side_col=theme["tmote_side"], lw=0.75, zorder=6)
    p_m2 = _draw_iso_slab(ax, cx, 0.303, wx=0.245, wy=0.078, h=0.017, angle_deg=5.5,
                          top_col=theme["tmote_top"], side_col=theme["tmote_side"], lw=0.75, zorder=8)
    # Top h-BN
    p_th = _draw_iso_slab(ax, cx, 0.388, wx=0.25, wy=0.082, h=0.056,
                          top_col=theme["hbn_top"], side_col=theme["hbn_side"], zorder=10)
    # Top graphite
    p_tg = _draw_iso_slab(ax, cx, 0.468, wx=0.25, wy=0.082, h=0.046,
                          top_col=theme["graphite_top"], side_col=theme["graphite_side"], zorder=12)

    # Gate voltage circuit on the left side
    wire_x = 0.055
    tg_y = p_tg[3, 1] - 0.020
    bg_y = p_bg[3, 1] - 0.020
    m_y = 0.285
    mid_y = 0.5 * (tg_y + bg_y)

    # Top graphite -> wire
    ax.plot([p_tg[3, 0] + 0.005, wire_x, wire_x], [tg_y, tg_y, mid_y + 0.018], color="#1A1A1A", lw=1.25, zorder=15)
    # Bottom graphite -> wire
    ax.plot([p_bg[3, 0] + 0.005, wire_x, wire_x], [bg_y, bg_y, mid_y - 0.018], color="#1A1A1A", lw=1.25, zorder=15)
    # Battery/DC source symbol
    ax.plot([wire_x - 0.026, wire_x + 0.026], [mid_y + 0.018, mid_y + 0.018], color="#1A1A1A", lw=1.4, zorder=15)
    ax.plot([wire_x - 0.015, wire_x + 0.015], [mid_y - 0.004, mid_y - 0.004], color="#1A1A1A", lw=2.0, zorder=15)
    ax.plot([wire_x, wire_x], [mid_y - 0.004, mid_y - 0.018], color="#1A1A1A", lw=1.25, zorder=15)

    # Twisted layer -> ground
    g_x = 0.11
    ax.plot([p_m1[3, 0] + 0.012, g_x, g_x], [m_y, m_y, 0.068], color="#1A1A1A", lw=1.15, zorder=15)
    # Ground symbol below bottom graphite
    ax.plot([wire_x, wire_x], [bg_y, 0.068], color="#1A1A1A", lw=1.15, zorder=15)
    ax.plot([wire_x, g_x], [0.068, 0.068], color="#1A1A1A", lw=1.15, zorder=15)
    for idx, hw in enumerate([0.032, 0.020, 0.009]):
        gy = 0.056 - idx * 0.013
        ax.plot([wire_x - hw, wire_x + hw], [gy, gy], color="#1A1A1A", lw=1.25, zorder=15)

    # Optical beams (probe above pump)
    _draw_wavepacket(ax, cx, 0.965, cx, 0.745, color=theme["probe"], n_cycles=4.2, amp=0.095, lw=1.55, zorder=20)
    _draw_wavepacket(ax, cx, 0.720, cx, 0.490, color=theme["pump"], n_cycles=4.2, amp=0.098, lw=1.55, zorder=20)

    ax.text(cx + 0.125, 0.875, "探测光\n1.0–1.2 eV", fontsize=9.2, va="center", ha="left", color="#1A1A1A", linespacing=1.25)
    ax.text(cx + 0.125, 0.625, "泵浦光\n0.99 eV", fontsize=9.2, va="center", ha="left", color="#1A1A1A", linespacing=1.25)

    # Layer labels on the right
    lbl_x = 0.655
    ax.text(lbl_x, 0.455, "石墨", fontsize=9.0, va="center", ha="left", color="#1A1A1A")
    ax.text(lbl_x, 0.372, "氮化硼", fontsize=9.0, va="center", ha="left", color="#1A1A1A")
    ax.text(lbl_x, 0.285, "tMoTe$_2$\n(≈3.7°/3.1°)", fontsize=8.4, va="center", ha="left", color="#1A1A1A", linespacing=1.18)
    ax.text(lbl_x, 0.195, "氮化硼", fontsize=9.0, va="center", ha="left", color="#1A1A1A")
    ax.text(lbl_x, 0.118, "石墨", fontsize=9.0, va="center", ha="left", color="#1A1A1A")

    fig.text(0.012, 0.974, "a", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")


def _draw_dos_lobe(ax, x0, y_center, width, half_h, facecolor="none", edgecolor="#1A1A1A", lw=0.95, ls="-", zorder=3):
    """Draw a smooth parabolic DOS lobe opening right from x0."""
    y = np.linspace(y_center - half_h, y_center + half_h, 100)
    t = (y - y_center) / half_h
    x = x0 + width * (1.0 - t ** 2)
    pts = np.vstack([np.column_stack([x, y]), [x0, y_center - half_h]])
    poly = patches.Polygon(pts, closed=True, facecolor=facecolor, edgecolor=edgecolor, lw=lw, linestyle=ls, zorder=zorder)
    ax.add_patch(poly)


def _draw_panel_b(fig, theme):
    """Draw Panel b: Five-stage band-evolution schematic (I to V) along Δt."""
    ax = fig.add_axes([0.320, 0.822, 0.658, 0.162])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Continuum gradient image (black at top fading to white at bottom)
    grad = np.linspace(1.0, 0.0, 160).reshape(-1, 1)
    grad_rgb = np.ones((160, 2, 3))
    shade = 1.0 - 0.88 * (grad ** 1.15)
    grad_rgb[:, :, 0] = shade
    grad_rgb[:, :, 1] = shade
    grad_rgb[:, :, 2] = shade

    # Horizontal Δt axis line at bottom with axis breaks before IV and V
    y_axis = 0.115
    ax.annotate(
        "",
        xy=(0.99, y_axis),
        xytext=(0.015, y_axis),
        arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.35", color="#1A1A1A", lw=1.0),
        zorder=2,
    )
    ax.text(0.975, 0.035, r"$\Delta t$", fontsize=9.8, ha="right", va="center", color="#1A1A1A")

    # Double-slash axis breaks before stage IV and stage V
    for bx in [0.585, 0.785]:
        ax.plot([bx - 0.010, bx + 0.010], [y_axis - 0.02, y_axis + 0.02], color="#FFFFFF", lw=4.5, zorder=3)
        ax.plot([bx - 0.011, bx + 0.002], [y_axis - 0.025, y_axis + 0.025], color="#1A1A1A", lw=0.95, zorder=4)
        ax.plot([bx - 0.002, bx + 0.011], [y_axis - 0.025, y_axis + 0.025], color="#1A1A1A", lw=0.95, zorder=4)

    stages = ["I", "II", "III", "IV", "V"]
    xs = [0.060, 0.255, 0.450, 0.648, 0.845]
    band_w = 0.108
    y_lhb = 0.270
    y_uhb = 0.445
    y_cont0 = 0.605
    y_cont1 = 0.915

    for i, (label, x0) in enumerate(zip(stages, xs)):
        # Stage Roman numeral at top-left
        ax.text(x0 - 0.028, 0.955, label, fontsize=9.2, fontweight="bold", ha="left", va="top", color="#1A1A1A")

        # Continuum band gradient
        ax.imshow(
            grad_rgb,
            extent=[x0, x0 + band_w, y_cont0, y_cont1],
            aspect="auto",
            origin="lower",
            zorder=1,
            interpolation="bicubic",
        )

        # Vertical energy axis
        ax.annotate(
            "",
            xy=(x0, 0.935),
            xytext=(x0, y_axis),
            arrowprops=dict(arrowstyle="-|>,head_width=0.16,head_length=0.28", color="#1A1A1A", lw=0.95),
            zorder=5,
        )

        # Energy bands (UHB & LHB)
        if i == 3:
            # Stage IV: dashed original lobes + transiently shifted green overlap
            _draw_dos_lobe(ax, x0, y_uhb, band_w * 0.95, 0.062, facecolor="none", edgecolor="#1A1A1A", lw=0.9, ls="--", zorder=3)
            _draw_dos_lobe(ax, x0, y_lhb, band_w * 0.95, 0.062, facecolor=theme["lhb_fill"], edgecolor="#1A1A1A", lw=0.9, ls="--", zorder=3)
            # Renormalized/hybridized lobe extending upward into the gap
            y_m = np.linspace(y_lhb + 0.015, y_uhb + 0.03, 80)
            t_m = (y_m - 0.375) / 0.11
            x_m = x0 + band_w * 0.38 * np.maximum(0.0, 1.0 - t_m ** 2)
            pts_m = np.vstack([np.column_stack([x_m, y_m]), [x0, y_lhb + 0.015]])
            ax.add_patch(patches.Polygon(pts_m, closed=True, facecolor=theme["lhb_fill"], edgecolor="#1A1A1A", lw=0.75, alpha=0.82, zorder=4))
            _draw_dos_lobe(ax, x0, 0.375, band_w * 0.38, 0.095, facecolor="none", edgecolor="#1A1A1A", lw=0.85, zorder=4)
        else:
            _draw_dos_lobe(ax, x0, y_uhb, band_w * 0.95, 0.062, facecolor="none", edgecolor="#1A1A1A", lw=0.95, zorder=3)
            _draw_dos_lobe(ax, x0, y_lhb, band_w * 0.95, 0.062, facecolor=theme["lhb_fill"], edgecolor="#1A1A1A", lw=0.95, zorder=3)

        # Horizontal equilibrium line across bottom of each band lobe
        ax.plot([x0, x0 + band_w], [y_lhb, y_lhb], color="#1A1A1A", lw=0.85, zorder=4)
        ax.plot([x0, x0 + band_w], [y_uhb, y_uhb], color="#1A1A1A", lw=0.85, zorder=4)

        # Electrons & holes
        ex = x0 + band_w * 0.42
        if i == 0:
            # Stage I: E label, UHB/LHB labels, pump arrow exciting electron into continuum
            ax.text(x0 - 0.022, 0.760, r"$E$", fontsize=10.2, ha="right", va="center", color="#1A1A1A")
            ax.text(x0 + band_w + 0.010, y_uhb, "上带", fontsize=8.2, ha="left", va="center", color="#1A1A1A")
            ax.text(x0 + band_w + 0.010, y_lhb, "下带", fontsize=8.2, ha="left", va="center", color="#1A1A1A")
            ax.scatter([ex], [y_lhb], s=60, facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=0.9, ls="--", zorder=7)
            ax.scatter([ex], [0.770], s=62, facecolor=theme["tmote_top"], edgecolor="#1A1A1A", lw=0.85, zorder=8)
            ax.annotate(
                "",
                xy=(ex, 0.728),
                xytext=(ex, y_lhb + 0.036),
                arrowprops=dict(arrowstyle="-|>,head_width=0.18,head_length=0.28", color=theme["arrow_pump"], lw=1.25),
                zorder=6,
            )
            ax.text(ex + 0.016, 0.535, r"$\hbar\omega_{\mathrm{p}}$", fontsize=9.2, ha="left", va="center", color="#1A1A1A")
        elif i == 1:
            # Stage II: electron relaxing from continuum toward UHB
            ax.scatter([ex], [y_lhb], s=60, facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=0.9, ls="--", zorder=7)
            ax.scatter([ex], [0.770], s=62, facecolor=theme["tmote_top"], edgecolor="#1A1A1A", lw=0.85, zorder=8)
            ax.annotate(
                "",
                xy=(ex, y_uhb + 0.055),
                xytext=(ex, 0.725),
                arrowprops=dict(arrowstyle="-|>,head_width=0.18,head_length=0.28", color=theme["arrow_pump"], lw=1.2, ls="--"),
                zorder=6,
            )
        elif i == 2:
            # Stage III: electron sitting in UHB, hole in LHB
            ax.scatter([ex], [y_lhb], s=60, facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=0.9, ls="--", zorder=7)
            ax.scatter([ex], [y_uhb + 0.028], s=62, facecolor=theme["tmote_top"], edgecolor="#1A1A1A", lw=0.85, zorder=8)

    fig.text(0.312, 0.974, "b", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")


def _draw_panel_c(fig, theme):
    """Draw Panel c: Pump-probe differential reflectance schematic."""
    ax = fig.add_axes([0.365, 0.680, 0.605, 0.130])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    t = np.linspace(-1.0, 1.0, 240)
    # Derivative-of-Gaussian dispersive lineshape
    disp_off = -2.35 * t * np.exp(-5.0 * t ** 2)
    # Shifted & slightly broadened/reduced amplitude lineshape when pump is on
    disp_on = -1.65 * (t + 0.12) * np.exp(-4.0 * (t + 0.12) ** 2)
    diff = disp_on - disp_off

    # 1. Left curve: Pump off
    x1 = 0.12 + 0.108 * t
    y1 = 0.42 + 0.46 * disp_off
    ax.plot(x1, y1, color=theme["pump"], lw=1.45, zorder=4)
    ax.text(0.12, 0.90, "泵浦关闭", fontsize=9.4, ha="center", va="center", color="#1A1A1A")

    # 2. Middle curve: Pump on
    x2 = 0.44 + 0.108 * t
    y2_off = 0.42 + 0.46 * disp_off
    y2_on = 0.42 + 0.46 * disp_on
    ax.plot(x2, y2_off, color=theme["pump"], lw=1.20, ls="--", alpha=0.58, zorder=3)
    ax.plot(x2, y2_on, color=theme["pump"], lw=1.45, zorder=4)
    ax.text(0.44, 0.90, "泵浦开启", fontsize=9.4, ha="center", va="center", color="#1A1A1A")
    # Slanted red pump pulse incoming
    _draw_wavepacket(ax, 0.285, 0.67, 0.380, 0.48, color=theme["pump"], n_cycles=4.0, amp=0.065, lw=1.35, zorder=6)
    # Vertical double-headed ΔR arrow
    ax.annotate(
        "",
        xy=(0.485, 0.72),
        xytext=(0.485, 0.39),
        arrowprops=dict(arrowstyle="<->", color="#1A1A1A", lw=1.0),
        zorder=5,
    )
    ax.text(0.498, 0.56, r"$\Delta R$", fontsize=9.4, ha="left", va="center", color="#1A1A1A")

    # Horizontal transition arrow
    ax.annotate(
        "",
        xy=(0.715, 0.42),
        xytext=(0.615, 0.42),
        arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.35", color="#1A1A1A", lw=1.85),
        zorder=5,
    )

    # 3. Right curve: Pump on - Pump off
    x3 = 0.86 + 0.108 * t
    y3 = 0.42 + 0.46 * diff
    ax.plot(x3, y3, color="#1A1A1A", lw=1.50, zorder=4)
    ax.text(0.86, 0.90, "开/关差分信号", fontsize=9.4, ha="center", va="center", color="#1A1A1A")
    # Slanted probe pulse incoming
    _draw_wavepacket(ax, 0.720, 0.68, 0.815, 0.49, color=theme["probe"], n_cycles=4.0, amp=0.065, lw=1.35, zorder=6)

    fig.text(0.365, 0.806, "c", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")


def _g2d(X, Y, x0, y0, sx, sy, amp):
    return amp * np.exp(-0.5 * (((X - x0) / sx) ** 2 + ((Y - y0) / sy) ** 2))


def _generate_heatmaps():
    """Synthesize realistic high-fidelity 2D maps matching panels d, e, f."""
    rng = np.random.default_rng(42)
    vg = np.linspace(-13.35, 13.35, 220)
    en = np.linspace(1.107, 1.132, 95)
    X, Y = np.meshgrid(vg, en)

    # --- Panel d: Static reflectance R' (range ~3.18 to 4.12 x10^4) ---
    base_d = 3.22 + 0.62 * (1.0 - np.exp(-((Y - 1.107) / 0.0110) ** 1.30))
    # Main dark-blue exciton peak at ν=0, E=1.1205
    d_map = base_d + _g2d(X, Y, 0.0, 1.1205, 1.95, 0.0044, 0.52)
    # Broad flanking blue bands along Vg = ±7..13
    d_map += _g2d(X, Y, -9.2, 1.1235, 3.5, 0.0052, 0.16)
    d_map += _g2d(X, Y, 9.2, 1.1235, 3.6, 0.0052, 0.18)
    d_map += _g2d(X, Y, -12.8, 1.127, 2.5, 0.0048, 0.14)
    d_map += _g2d(X, Y, 12.6, 1.127, 2.5, 0.0048, 0.14)
    # Soft white-tinted valley around ±4.2 to match original bright flanking region
    d_map += _g2d(X, Y, -4.4, 1.1225, 1.7, 0.0052, -0.14)
    d_map += _g2d(X, Y, 4.4, 1.1225, 1.7, 0.0052, -0.14)
    # Slight red/orange dip at top center (Vg=0, E=1.1308)
    d_map += _g2d(X, Y, 0.0, 1.1310, 2.4, 0.0028, -0.60)
    # Subtle dips near ±4.7 creating wavy upper contours
    d_map += _g2d(X, Y, -4.7, 1.1292, 1.6, 0.0032, -0.18)
    d_map += _g2d(X, Y, 4.8, 1.1292, 1.6, 0.0032, -0.18)
    d_map += _g2d(X, Y, 0.0, 1.114, 4.0, 0.0032, -0.08)
    # Gentle low-pass experimental grain
    d_map += gaussian_filter(rng.normal(0.0, 0.011, d_map.shape), sigma=1.1)
    d_map = gaussian_filter(d_map, sigma=0.7)

    # --- Panel e: Transient ΔR/R (Δt = 13 ps, range -10.5 to +10.5 x10^-3) ---
    e_map = np.zeros_like(X)
    # Left region (Vg < -4.9)
    e_map += _g2d(X, Y, -12.5, 1.1128, 2.25, 0.0038, -10.2)
    e_map += _g2d(X, Y, -7.5, 1.1165, 1.35, 0.0022, 4.9)
    e_map += _g2d(X, Y, -7.2, 1.1275, 1.25, 0.0034, -4.6)
    e_map += _g2d(X, Y, -11.4, 1.1265, 1.8, 0.0035, 2.1)
    e_map += _g2d(X, Y, -5.6, 1.121, 1.2, 0.0035, 1.3)
    # Right region (Vg >= -4.9, scaled by ×4): cleaner white middle/lower background
    e_right = 0.85 * np.tanh((Y - 1.1215) / 0.0050)
    e_right += _g2d(X, Y, 8.1, 1.1268, 0.95, 0.0024, 9.6)
    e_right += _g2d(X, Y, 7.8, 1.1212, 0.78, 0.0016, -7.4)
    e_right += _g2d(X, Y, 3.85, 1.1282, 1.15, 0.0024, 5.8)
    e_right += _g2d(X, Y, 5.7, 1.1280, 0.95, 0.0022, 5.0)
    e_right += _g2d(X, Y, 6.6, 1.1255, 0.9, 0.0022, 3.6)
    e_right += _g2d(X, Y, 11.2, 1.1252, 1.4, 0.0028, 3.8)
    e_right += _g2d(X, Y, -2.5, 1.1265, 2.1, 0.0030, 3.2)
    e_right += _g2d(X, Y, 0.4, 1.1270, 1.6, 0.0028, 2.6)
    e_right += _g2d(X, Y, 7.9, 1.1128, 1.3, 0.0024, -4.0)
    e_right += _g2d(X, Y, 11.0, 1.1145, 1.8, 0.0028, -3.5)
    e_right += _g2d(X, Y, 3.9, 1.1152, 1.2, 0.0024, -2.8)
    e_right += _g2d(X, Y, 5.5, 1.1165, 1.0, 0.0022, -2.2)
    e_right += _g2d(X, Y, -1.8, 1.1140, 1.6, 0.0026, -1.6)
    # Realistic fine texture
    e_left_noise = gaussian_filter(rng.normal(0.0, 0.45, e_map.shape), sigma=0.8)
    e_right_noise = gaussian_filter(rng.normal(0.0, 0.72, e_map.shape), sigma=0.65)
    mask_right = X >= -4.9
    e_map = np.where(mask_right, e_right + e_right_noise, e_map + e_left_noise)

    # --- Panel f: Transient ΔR/R (Δt = 300 ps, range -3.1 to +3.1 x10^-3) ---
    f_map = 0.14 * np.tanh((Y - 1.119) / 0.0050)
    f_map += _g2d(X, Y, -12.1, 1.1135, 2.1, 0.0030, -2.45)
    f_map += _g2d(X, Y, -7.2, 1.1268, 1.35, 0.0034, -2.65)
    f_map += _g2d(X, Y, -7.6, 1.1165, 1.30, 0.0021, 2.75)
    f_map += _g2d(X, Y, -10.8, 1.1265, 1.6, 0.0028, 0.85)
    f_map += _g2d(X, Y, 0.0, 1.1282, 2.55, 0.0022, -3.25)
    f_map += _g2d(X, Y, -1.8, 1.1265, 1.4, 0.0020, -1.35)
    f_map += _g2d(X, Y, 2.1, 1.1262, 1.3, 0.0020, -1.35)
    f_map += _g2d(X, Y, 3.85, 1.1266, 0.95, 0.0019, 2.25)
    f_map += _g2d(X, Y, 5.85, 1.1270, 0.90, 0.0019, 2.35)
    f_map += _g2d(X, Y, 7.90, 1.1268, 0.95, 0.0020, 2.75)
    f_map += _g2d(X, Y, 7.4, 1.1122, 1.25, 0.0018, -2.05)
    f_map += _g2d(X, Y, 11.2, 1.1132, 1.65, 0.0020, -1.85)
    f_map += _g2d(X, Y, 4.4, 1.1116, 1.1, 0.0018, -1.25)
    f_map += _g2d(X, Y, 11.0, 1.1245, 1.5, 0.0026, 0.95)
    f_map += _g2d(X, Y, 1.8, 1.1188, 2.4, 0.0025, 0.55)
    f_map += gaussian_filter(rng.normal(0.0, 0.11, f_map.shape), sigma=0.75)

    return vg, en, X, Y, d_map, e_map, f_map


def _style_heatmap_ax(ax, show_bottom_ticks=True):
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.85)
        sp.set_color("#1A1A1A")
    ax.set_xlim(-13.35, 13.35)
    ax.set_ylim(1.107, 1.132)
    ax.set_yticks([1.110, 1.115, 1.120, 1.125, 1.130])
    ax.set_yticklabels(["1.110", "1.115", "1.120", "1.125", "1.130"], fontsize=8.4)
    ax.set_xticks([-10, -5, 0, 5, 10])
    if not show_bottom_ticks:
        ax.set_xticklabels([])
    ax.tick_params(axis="both", which="both", direction="out", length=3.0, width=0.8, color="#1A1A1A")
    ax.set_ylabel("能量 (eV)", fontsize=9.2, labelpad=4)


def _draw_colorbar(fig, left, bottom, width, height, cmap, vmin, vmax, ticks, ticklabels, title_lines):
    cax = fig.add_axes([left, bottom, width, height])
    cb = fig.colorbar(
        plt.cm.ScalarMappable(norm=Normalize(vmin=vmin, vmax=vmax), cmap=cmap),
        cax=cax,
    )
    cb.outline.set_linewidth(0.75)
    cb.outline.set_edgecolor("#1A1A1A")
    cb.set_ticks(ticks)
    cb.set_ticklabels(ticklabels)
    cb.ax.tick_params(labelsize=8.2, length=2.5, width=0.75, pad=3)

    # Stacked header text centered just above the colorbar
    tx = left + width * 0.65
    ty = bottom + height + 0.008
    fig.text(tx, ty, title_lines, fontsize=8.2, ha="center", va="bottom", color="#1A1A1A", linespacing=1.22)


def _draw_panels_def(fig, theme, cmap):
    """Draw Panels d, e, f stacked heatmaps with contour overlays and right colorbars."""
    vg, en, X, Y, d_map, e_map, f_map = _generate_heatmaps()
    left = 0.095
    width = 0.797
    h_box = 0.118

    # --- Panel d ---
    b_d = 0.517
    ax_d = fig.add_axes([left, b_d, width, h_box])
    im_d = ax_d.pcolormesh(X, Y, d_map, cmap=cmap, vmin=3.18, vmax=4.08, shading="gouraud", rasterized=True)
    _ = im_d
    levels_d = np.linspace(3.22, 4.02, 14)
    ax_d.contour(X, Y, gaussian_filter(d_map, sigma=1.1), levels=levels_d, colors="#111111", linewidths=0.62, linestyles="solid", alpha=0.88)
    _style_heatmap_ax(ax_d, show_bottom_ticks=False)
    ax_d.tick_params(axis="x", bottom=True, top=False)

    # Secondary top x-axis for filling factor ν
    ax_top = ax_d.twiny()
    ax_top.set_xlim(ax_d.get_xlim())
    ax_top.set_xticks([-8.2, 0.0, 8.2])
    ax_top.set_xticklabels(["−1", "0", "1"], fontsize=8.8)
    ax_top.tick_params(axis="x", direction="out", length=3.0, width=0.8, color="#1A1A1A", pad=2)
    ax_top.set_xlabel("填充因子 ($\\nu$)", fontsize=9.6, labelpad=4)
    for sp in ["bottom", "left", "right"]:
        ax_top.spines[sp].set_visible(False)
    ax_top.spines["top"].set_visible(True)
    ax_top.spines["top"].set_linewidth(0.85)

    # Device label
    ax_d.text(-13.1, 1.1352, "器件 D1：3.7°", fontsize=8.8, ha="left", va="bottom", color="#1A1A1A")
    _draw_colorbar(fig, 0.913, b_d + 0.002, 0.022, h_box * 0.60, cmap, 3.18, 4.08,
                   [3.2, 4.0], ["3.2", "4.0"], "静态\n$R'$  $\\times 10^{4}$")
    fig.text(0.012, b_d + h_box + 0.032, "d", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")

    # --- Panel e ---
    b_e = 0.380
    ax_e = fig.add_axes([left, b_e, width, h_box])
    ax_e.pcolormesh(X, Y, e_map, cmap=cmap, vmin=-10.2, vmax=10.2, shading="gouraud", rasterized=True)
    # Contours drawn separately on left and right to keep vertical divider crisp
    mask_l = vg <= -4.95
    mask_r = vg >= -4.85
    levels_el = np.linspace(-9.5, 9.5, 19)
    ax_e.contour(X[:, mask_l], Y[:, mask_l], gaussian_filter(e_map[:, mask_l], sigma=1.1),
                 levels=levels_el, colors="#111111", linewidths=0.58, linestyles="solid", alpha=0.88)
    levels_er = np.linspace(-9.0, 9.0, 11)
    ax_e.contour(X[:, mask_r], Y[:, mask_r], gaussian_filter(e_map[:, mask_r], sigma=1.15),
                 levels=levels_er, colors="#111111", linewidths=0.52, linestyles="solid", alpha=0.80)
    ax_e.axvline(-4.90, color="#1A1A1A", lw=0.95, zorder=6)
    ax_e.text(-4.15, 1.1118, r"$\Delta R/R \times 4$", fontsize=8.8, ha="left", va="bottom", color="#1A1A1A",
              bbox=dict(boxstyle="square,pad=0.10", facecolor="#FFFFFF", edgecolor="none", alpha=0.55), zorder=7)
    _style_heatmap_ax(ax_e, show_bottom_ticks=False)
    _draw_colorbar(fig, 0.913, b_e + 0.002, 0.022, h_box * 0.56, cmap, -10.2, 10.2,
                   [-10.0, 0.0, 10.0], ["−10.0", "0", "10.0"], "瞬态\n$\\Delta t=13$ ps\n$\\Delta R/R\\ \\times 10^{-3}$")
    fig.text(0.012, b_e + h_box + 0.016, "e", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")

    # --- Panel f ---
    b_f = 0.244
    ax_f = fig.add_axes([left, b_f, width, h_box])
    ax_f.pcolormesh(X, Y, f_map, cmap=cmap, vmin=-3.1, vmax=3.1, shading="gouraud", rasterized=True)
    levels_f = np.linspace(-2.9, 2.9, 15)
    ax_f.contour(X, Y, gaussian_filter(f_map, sigma=1.05), levels=levels_f, colors="#111111", linewidths=0.56, linestyles="solid", alpha=0.86)
    _style_heatmap_ax(ax_f, show_bottom_ticks=False)
    _draw_colorbar(fig, 0.913, b_f + 0.002, 0.022, h_box * 0.56, cmap, -3.1, 3.1,
                   [-3.0, 0.0, 3.0], ["−3.0", "0", "3.0"], "瞬态\n$\\Delta t=300$ ps\n$\\Delta R/R\\ \\times 10^{-3}$")
    fig.text(0.012, b_f + h_box + 0.016, "f", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")


def _draw_panel_g(fig, theme):
    """Draw Panel g: Exciton and trion |ΔR/R| curves with fractional filling annotations."""
    left = 0.095
    bottom = 0.056
    width = 0.797
    height = 0.160
    ax = fig.add_axes([left, bottom, width, height])

    # Exciton curve (left half: Vg = -9.8 to -0.05)
    ex_lx = np.array([-9.85, -9.55, -9.1, -8.5, -8.0, -7.5, -7.15, -6.75, -6.2, -5.6, -5.2, -4.5, -3.8, -3.0, -2.3, -1.6, -1.0, -0.5, -0.1])
    ex_ly = np.array([0.05,  0.02,  0.22, 0.45, 0.52, 0.80,  0.96,  0.80,  0.54, 0.30, 0.21, 0.18, 0.20, 0.26, 0.33, 0.36, 0.31, 0.24, 0.32])
    # Exciton curve (right half: Vg = +0.05 to +10.3)
    ex_rx = np.array([0.1,  0.45, 1.0,  1.6,  2.1,  2.85, 3.4,  3.8,  4.3,  4.65, 5.2,  5.7,  6.25, 6.95, 7.6,  8.1,  8.7,  9.3,  9.85, 10.25])
    ex_ry = np.array([0.18, 0.13, 0.24, 0.36, 0.45, 0.62, 0.64, 0.78, 0.70, 0.78, 0.63, 0.66, 0.81, 0.62, 0.66, 0.83, 0.68, 0.41, 0.19, 0.24])

    # Trion curve (left outer: Vg = -13.35 to -9.6)
    tr_l1x = np.array([-13.35, -12.9, -12.4, -11.9, -11.4, -10.9, -10.3, -9.9, -9.6])
    tr_l1y = np.array([0.96,   0.86,  0.80,  0.70,  0.60,  0.55,  0.42,  0.14, 0.03])
    # Trion curve (left inner: Vg = -5.6 to -0.05)
    tr_l2x = np.array([-5.55, -5.2, -4.8, -4.45, -4.0, -3.55, -3.0, -2.5, -2.1, -1.65, -1.15, -0.7, -0.35, -0.08])
    tr_l2y = np.array([0.23,  0.45, 0.61,  0.73,  0.67,  0.57,  0.55, 0.44, 0.30,  0.13,  0.03, 0.09,  0.16,  0.22])
    # Trion curve (right half: Vg = +0.08 to +13.0)
    tr_rx = np.array([0.08, 0.6,  1.2,  1.9,  2.6,  3.3,  4.0,  4.7,  5.3,  5.85, 6.4,  6.95, 7.6,  8.15, 8.65, 9.15, 9.65, 10.15, 10.65, 11.2, 11.75, 12.25, 12.75, 13.0])
    tr_ry = np.array([0.06, 0.04, 0.05, 0.11, 0.15, 0.18, 0.25, 0.31, 0.33, 0.43, 0.38, 0.56, 0.44, 0.62, 0.55, 0.48, 0.72,  0.78,  0.90, 0.73,  0.98,  0.80,  0.74,  0.93])

    def _smooth_xy(xs, ys, n=120):
        # Smooth linear-then-Gaussian interpolation (zero overshoot, matches experimental trace feel)
        xg = np.linspace(xs[0], xs[-1], n)
        yg = np.interp(xg, xs, ys)
        return xg, gaussian_filter(yg, sigma=1.1)

    for xs, ys in [(ex_lx, ex_ly), (ex_rx, ex_ry)]:
        sx, sy = _smooth_xy(xs, ys, 140)
        ax.plot(sx, sy, color=theme["exciton"], lw=1.75, zorder=4)
    for xs, ys in [(tr_l1x, tr_l1y), (tr_l2x, tr_l2y), (tr_rx, tr_ry)]:
        sx, sy = _smooth_xy(xs, ys, 140)
        ax.plot(sx, sy, color=theme["trion"], lw=1.75, zorder=4)

    # Legend proxies
    ax.plot([], [], color=theme["exciton"], lw=1.75, label="激子")
    ax.plot([], [], color=theme["trion"], lw=1.75, label="三子")
    leg = ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.46), frameon=False, fontsize=8.8, handlelength=1.4, labelspacing=0.65)
    for txt in leg.get_texts():
        txt.set_color("#1A1A1A")
    ax.text(1.015, 0.77, r"$\Delta t = 300$ ps", transform=ax.transAxes, fontsize=8.6, ha="left", va="center", color="#1A1A1A")

    # Fractional filling annotations (crisp large STIX fractions, green = highlighted, black = standard)
    annotations = [
        (-14.08, 0.96, r"$-\frac{5}{3}$", theme["frac_green"], 11.4),
        (-12.20, 0.63, r"$-\frac{3}{2}$", "#111111", 10.8),
        (-11.05, 0.34, r"$-\frac{4}{3}$", "#111111", 10.8),
        (-7.25,  0.50, r"$-1$",           "#111111", 9.8),
        (-5.30,  0.07, r"$-\frac{2}{3}$", "#111111", 10.6),
        (-4.75,  0.86, r"$-\frac{3}{5}$", theme["frac_green"], 10.8),
        (-3.90,  0.42, r"$-\frac{1}{2}$", "#111111", 10.6),
        (-2.85,  0.70, r"$-\frac{2}{5}$", theme["frac_green"], 10.6),
        (-2.10,  0.48, r"$-\frac{1}{3}$", "#111111", 10.6),
        (1.00,   0.46, r"$\frac{2}{7}$",  theme["frac_green"], 10.8),
        (2.15,   0.29, r"$\frac{1}{3}$",  "#111111", 10.6),
        (2.85,   0.81, r"$\frac{2}{5}$",  "#111111", 10.8),
        (3.80,   0.98, r"$\frac{3}{7}$",  "#111111", 10.8),
        (4.68,   0.98, r"$\frac{1}{2}$",  "#111111", 10.8),
        (4.85,   0.18, r"$\frac{4}{7}$",  "#111111", 10.6),
        (5.85,   0.26, r"$\frac{2}{3}$",  "#111111", 10.6),
        (6.25,   0.99, r"$\frac{3}{4}$",  "#111111", 10.8),
        (7.10,   0.80, r"$\frac{6}{7}$",  "#111111", 10.6),
        (8.12,   0.97, r"$1$",            "#111111", 9.8),
        (9.55,   0.57, r"$\frac{6}{5}$",  "#111111", 10.6),
        (10.65,  0.66, r"$\frac{4}{3}$",  "#111111", 10.6),
        (11.75,  0.70, r"$\frac{3}{2}$",  "#111111", 10.6),
        (13.25,  0.96, r"$\frac{5}{3}$",  theme["frac_green"], 11.4),
    ]
    for tx, ty, text, col, fsz in annotations:
        ax.text(tx, ty, text, fontsize=fsz, color=col, ha="center", va="center", clip_on=False)

    ax.set_xlim(-13.35, 13.35)
    ax.set_ylim(-0.02, 1.07)
    ax.set_xticks([-10, -5, 0, 5, 10])
    ax.set_xticklabels(["−10", "−5", "0", "5", "10"], fontsize=8.8)
    ax.set_yticks([])
    ax.set_xlabel(r"$V_{\mathrm{g}}\ (\mathrm{V})$", fontsize=9.8, labelpad=4)
    ax.set_ylabel(r"$|\Delta R/R|$", fontsize=9.6, labelpad=6)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.tick_params(axis="x", direction="out", length=3.2, width=0.8, color="#1A1A1A")

    fig.text(0.012, bottom + height + 0.015, "g", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    theme, cmap = _build_theme()
    fig = plt.figure(figsize=(10.0, 10.80), facecolor="#FFFFFF")

    _draw_panel_a(fig, theme)
    _draw_panel_b(fig, theme)
    _draw_panel_c(fig, theme)
    _draw_panels_def(fig, theme, cmap)
    _draw_panel_g(fig, theme)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
