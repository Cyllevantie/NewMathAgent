# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle, Ellipse, Polygon, PathPatch
from matplotlib.path import Path as MplPath
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
from scipy.ndimage import gaussian_filter1d, gaussian_filter

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _is_recolor_mode() -> bool:
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )


def _get_colors():
    """Return color dict matching the reference figure by default, or swapped palette."""
    if _is_recolor_mode():
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal = pal + pal
        return {
            "blue": pal[0],
            "red": pal[1],
            "green": pal[2],
            "purple": pal[3],
            "orange": pal[4],
            "cyan": pal[5],
            "navy": pal[6],
            "pink": pal[7],
            "olive": pal[4],
            "crimson": pal[1],
            "sky": pal[5],
            "light_green": pal[2],
            "light_red": pal[1],
            "light_blue": pal[0],
            "recolor": True,
            "pal": pal,
        }
    return {
        "blue": "#26368F",
        "red": "#C4311E",
        "green": "#0A8F3E",
        "purple": "#8E1F82",
        "orange": "#E89B1E",
        "cyan": "#28A9E0",
        "navy": "#382A82",
        "pink": "#C8438C",
        "olive": "#9DC236",
        "crimson": "#D41E26",
        "sky": "#74B0DC",
        "light_green": "#7DB25C",
        "light_red": "#D99186",
        "light_blue": "#7A9FD1",
        "recolor": False,
        "pal": [
            "#8E1F6B", "#C8438C", "#D41E26", "#E89B1E",
            "#9DC236", "#0A8F3E", "#382A82", "#28A9E0",
        ],
    }


def _get_cmaps(C):
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        base = plt.get_cmap(cmap_env)
        return {
            "div": base,
            "heat": base,
            "ryb": base,
            "density": base,
        }
    if C["recolor"]:
        p = C["pal"]
        div_cm = LinearSegmentedColormap.from_list("custom_div", [p[0], "#F7F7F7", p[1]])
        heat_cm = LinearSegmentedColormap.from_list("custom_heat", ["#FFFFFF", p[4], p[1]])
        ryb_cm = LinearSegmentedColormap.from_list("custom_ryb", [p[0], "#F5F2DC", p[1]])
        den_cm = LinearSegmentedColormap.from_list("custom_den", ["#FFFFFF", p[5], p[0], p[4]])
        return {"div": div_cm, "heat": heat_cm, "ryb": ryb_cm, "density": den_cm}

    div_cm = LinearSegmentedColormap.from_list(
        "ref_div", ["#194C8F", "#2D6CB5", "#7EA5CF", "#D8CFC9", "#CA4227", "#A31618"]
    )
    heat_cm = LinearSegmentedColormap.from_list(
        "ref_heat", ["#FFFFFF", "#FAF0E6", "#F0B98D", "#D65A31", "#9E1B16", "#590909"]
    )
    ryb_cm = LinearSegmentedColormap.from_list(
        "ref_ryb", ["#3B69B0", "#76A1CE", "#D7E4E5", "#FCEEA1", "#F28E43", "#C72B1F"]
    )
    den_cm = LinearSegmentedColormap.from_list(
        "ref_den", ["#E8EEF7", "#4A60C6", "#27A9E1", "#68C962", "#F4DF2E", "#E63B1F"]
    )
    return {"div": div_cm, "heat": heat_cm, "ryb": ryb_cm, "density": den_cm}


def _mix_white(hex_color: str, alpha: float = 0.16) -> str:
    """Blend a hex color toward white for soft card backgrounds."""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    rr = int(r * alpha + 255 * (1 - alpha))
    gg = int(g * alpha + 255 * (1 - alpha))
    bb = int(b * alpha + 255 * (1 - alpha))
    return f"#{rr:02X}{gg:02X}{bb:02X}"


def _panel_label(fig, x, y, letter, size=14.5):
    fig.text(
        x, y, letter, fontsize=size, fontweight="bold",
        color="#111111", va="top", ha="left",
    )


def _draw_panel_a(fig, C):
    """Panel A: System domain schematic cards (3 stacked rounded boxes)."""
    _panel_label(fig, 0.010, 0.990, "A")
    ax = fig.add_axes([0.018, 0.752, 0.242, 0.228])
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.axis("off")

    # Card 1: Core Domain (green)
    ax.text(5.0, 9.55, "核心域", ha="center", va="center", fontsize=11.5, fontweight="bold", color="#1A1A1A")
    card1 = FancyBboxPatch(
        (0.25, 6.20), 9.5, 2.95, boxstyle="round,pad=0.05,rounding_size=0.45",
        facecolor=_mix_white(C["green"], 0.11), edgecolor="none",
    )
    ax.add_patch(card1)
    ax.text(0.55, 8.40, "簇群 G", ha="left", va="center", fontsize=11.0, fontweight="bold", color=C["green"])
    ax.text(0.55, 7.56, "指标A高  指标B低", ha="left", va="center", fontsize=8.6, color="#222222")
    ax.text(0.55, 6.88, "标志C-  标志D-", ha="left", va="center", fontsize=8.6, color="#222222")

    # Branched radial sensor network graphic inside card 1
    rng = np.random.default_rng(11)
    cx, cy = 7.45, 7.65
    # Central soft polygon hub
    angles = np.linspace(0, 2 * np.pi, 7, endpoint=False) + 0.3
    hub_x = cx + 0.32 * np.cos(angles)
    hub_y = cy + 0.28 * np.sin(angles)
    ax.add_patch(Polygon(np.column_stack([hub_x, hub_y]), closed=True,
                         facecolor=_mix_white(C["green"], 0.42), edgecolor=C["green"], lw=0.75))
    ax.add_patch(Ellipse((cx, cy), 0.34, 0.25, facecolor=_mix_white(C["green"], 0.65),
                         edgecolor=C["green"], lw=0.5))
    for k in range(7):
        ang = angles[k] + rng.uniform(-0.18, 0.18)
        r1 = rng.uniform(0.65, 0.85)
        r2 = rng.uniform(1.15, 1.48)
        x1, y1 = cx + r1 * np.cos(ang), cy + r1 * 0.86 * np.sin(ang)
        x2, y2 = cx + r2 * np.cos(ang + 0.12), cy + r2 * 0.86 * np.sin(ang + 0.12)
        ax.plot([cx + 0.26 * np.cos(ang), x1, x2],
                [cy + 0.22 * np.sin(ang), y1, y2],
                color=C["light_green"], lw=1.6, solid_capstyle="round")
        for sgn in (-1, 1):
            sa = ang + sgn * rng.uniform(0.32, 0.55)
            sr = rng.uniform(0.38, 0.68)
            xs, ys = x1 + sr * np.cos(sa), y1 + sr * 0.85 * np.sin(sa)
            ax.plot([x1, xs], [y1, ys], color=C["light_green"], lw=1.1, solid_capstyle="round")
            ax.plot([xs, xs + 0.25 * np.cos(sa + sgn * 0.3)],
                    [ys, ys + 0.20 * np.sin(sa + sgn * 0.3)],
                    color=C["light_green"], lw=0.7, solid_capstyle="round")

    # Section title 2: Border Domain
    ax.text(5.0, 5.62, "边界域", ha="center", va="center", fontsize=11.5, fontweight="bold", color="#1A1A1A")

    # Card 2: Cluster M (red)
    card2 = FancyBboxPatch(
        (0.25, 3.25), 9.5, 2.02, boxstyle="round,pad=0.05,rounding_size=0.45",
        facecolor=_mix_white(C["red"], 0.11), edgecolor="none",
    )
    ax.add_patch(card2)
    ax.text(0.55, 4.65, "簇群 M", ha="left", va="center", fontsize=10.8, fontweight="bold", color=C["red"])
    ax.text(0.55, 3.88, "标志C低  标志D+", ha="left", va="center", fontsize=8.6, color="#222222")

    # Base slab (substrate) + flat dome node
    slab = FancyBboxPatch(
        (5.55, 3.60), 3.70, 0.55, boxstyle="round,pad=0.02,rounding_size=0.08",
        facecolor="#CFC6B8", edgecolor="#8F8474", lw=0.75,
    )
    ax.add_patch(slab)
    ax.text(7.40, 3.87, "基底界面", ha="center", va="center", fontsize=7.3, color="#3A3228")
    # Flat dome shape on top of slab
    t_dome = np.linspace(0, 2 * np.pi, 80)
    dx = 7.40 + 1.48 * np.cos(t_dome) * (1.0 + 0.08 * np.sin(3 * t_dome))
    dy = 4.25 + 0.42 * np.sin(t_dome)
    dy = np.maximum(dy, 4.16)
    ax.add_patch(Polygon(np.column_stack([dx, dy]), closed=True,
                         facecolor=_mix_white(C["red"], 0.35), edgecolor=C["red"], lw=0.8))
    ax.add_patch(Ellipse((7.38, 4.46), 0.72, 0.25, facecolor=_mix_white(C["red"], 0.55),
                         edgecolor=C["red"], lw=0.6))

    # Card 3: Cluster C (blue)
    card3 = FancyBboxPatch(
        (0.25, 0.12), 9.5, 2.86, boxstyle="round,pad=0.05,rounding_size=0.45",
        facecolor=_mix_white(C["blue"], 0.13), edgecolor="none",
    )
    ax.add_patch(card3)
    ax.text(0.55, 2.38, "簇群 C", ha="left", va="center", fontsize=10.8, fontweight="bold", color=C["blue"])
    ax.text(0.55, 1.72, "标志C高  标志E+", ha="left", va="center", fontsize=8.4, color="#222222")
    ax.text(0.55, 1.12, "标志F+  标志G+", ha="left", va="center", fontsize=8.4, color="#222222")
    ax.text(0.55, 0.52, "标志H+  标志D-", ha="left", va="center", fontsize=8.4, color="#222222")

    # Main circular channel (conduit ring) + flanking crescent nodes
    vx, vy = 7.15, 1.52
    ax.add_patch(Circle((vx, vy), 1.02, facecolor=_mix_white(C["red"], 0.10), edgecolor=C["red"], lw=1.6))
    ax.add_patch(Circle((vx, vy), 0.85, facecolor="#FFFFFF", edgecolor=_mix_white(C["red"], 0.55), lw=0.7))
    ax.text(vx, vy + 0.18, "主通", ha="center", va="center", fontsize=7.8, color="#333333")
    ax.text(vx, vy - 0.22, "道口", ha="center", va="center", fontsize=7.8, color="#333333")

    # Top-left crescent node
    t1 = np.linspace(0.65 * np.pi, 1.25 * np.pi, 40)
    ox1 = np.concatenate([vx + 1.08 * np.cos(t1), vx + 1.48 * np.cos(t1[::-1]) - 0.08])
    oy1 = np.concatenate([vy + 1.08 * np.sin(t1), vy + 1.42 * np.sin(t1[::-1]) + 0.05])
    ax.add_patch(Polygon(np.column_stack([ox1, oy1]), closed=True,
                         facecolor=_mix_white(C["blue"], 0.45), edgecolor=C["blue"], lw=0.75))
    ax.add_patch(Ellipse((vx - 1.18, vy + 0.28), 0.24, 0.38, angle=18,
                         facecolor=_mix_white(C["blue"], 0.72), edgecolor=C["blue"], lw=0.5))

    # Bottom-right crescent node
    t2 = np.linspace(-0.35 * np.pi, 0.22 * np.pi, 40)
    ox2 = np.concatenate([vx + 1.08 * np.cos(t2), vx + 1.48 * np.cos(t2[::-1]) + 0.08])
    oy2 = np.concatenate([vy + 1.08 * np.sin(t2), vy + 1.42 * np.sin(t2[::-1]) - 0.04])
    ax.add_patch(Polygon(np.column_stack([ox2, oy2]), closed=True,
                         facecolor=_mix_white(C["blue"], 0.45), edgecolor=C["blue"], lw=0.75))
    ax.add_patch(Ellipse((vx + 1.20, vy - 0.14), 0.26, 0.42, angle=-12,
                         facecolor=_mix_white(C["blue"], 0.72), edgecolor=C["blue"], lw=0.5))


def _draw_panel_b(fig, C, cmaps):
    """Panel B: Two paired differential fold-change heatmaps."""
    _panel_label(fig, 0.266, 0.990, "B")
    rng = np.random.default_rng(21)

    n_top, n_bot = 190, 175
    n_tot = n_top + n_bot

    def make_pair(strength_top, strength_bot, noise=0.45):
        data = np.zeros((n_tot, 2))
        data[:n_top, 0] = rng.normal(strength_top, noise, n_top)
        data[:n_top, 1] = rng.normal(-strength_top * 0.92, noise, n_top)
        data[n_top:, 0] = rng.normal(-strength_bot * 0.92, noise, n_bot)
        data[n_top:, 1] = rng.normal(strength_bot, noise, n_bot)
        # Mild horizontal stripe smoothness
        data = gaussian_filter1d(data, sigma=0.7, axis=0)
        return np.clip(data, -2.0, 2.0)

    d_left = make_pair(1.55, 1.50, 0.48)
    d_right = make_pair(1.45, 1.40, 0.55)

    # Left heatmap: C vs G
    ax_l = fig.add_axes([0.296, 0.774, 0.088, 0.194])
    ax_l.imshow(d_left, aspect="auto", cmap=cmaps["div"], vmin=-2.0, vmax=2.0, interpolation="nearest")
    ax_l.axhline(n_top - 0.5, color="#1A1A1A", lw=0.9)
    ax_l.axvline(0.5, color="#1A1A1A", lw=0.7)
    ax_l.set_xticks([0, 1])
    ax_l.set_xticklabels(["簇群 C", "簇群 G"], fontsize=7.8)
    ax_l.xaxis.tick_top()
    ax_l.tick_params(axis="x", length=0, pad=3)
    ax_l.set_yticks([])
    for sp in ax_l.spines.values():
        sp.set_linewidth(0.7)
        sp.set_color("#333333")
    ax_l.text(-0.18, 0.74, "C区活跃峰", transform=ax_l.transAxes, rotation=90,
              ha="center", va="center", fontsize=7.8, color="#1A1A1A")
    ax_l.text(-0.18, 0.24, "G区活跃峰", transform=ax_l.transAxes, rotation=90,
              ha="center", va="center", fontsize=7.8, color="#1A1A1A")

    # Right heatmap: C vs M
    ax_r = fig.add_axes([0.408, 0.774, 0.088, 0.194])
    im = ax_r.imshow(d_right, aspect="auto", cmap=cmaps["div"], vmin=-2.0, vmax=2.0, interpolation="nearest")
    ax_r.axhline(n_top - 0.5, color="#1A1A1A", lw=0.9)
    ax_r.axvline(0.5, color="#1A1A1A", lw=0.7)
    ax_r.set_xticks([0, 1])
    ax_r.set_xticklabels(["簇群 C", "簇群 M"], fontsize=7.8)
    ax_r.xaxis.tick_top()
    ax_r.tick_params(axis="x", length=0, pad=3)
    ax_r.set_yticks([])
    for sp in ax_r.spines.values():
        sp.set_linewidth(0.7)
        sp.set_color("#333333")
    ax_r.text(-0.18, 0.74, "C区活跃峰", transform=ax_r.transAxes, rotation=90,
              ha="center", va="center", fontsize=7.8, color="#1A1A1A")
    ax_r.text(-0.18, 0.24, "M区活跃峰", transform=ax_r.transAxes, rotation=90,
              ha="center", va="center", fontsize=7.8, color="#1A1A1A")

    # Colorbar bottom-right of Panel B
    cax = fig.add_axes([0.418, 0.753, 0.068, 0.008])
    cb = fig.colorbar(im, cax=cax, orientation="horizontal")
    cb.set_ticks([-2, 0, 2])
    cb.set_ticklabels(["-2", "0", "+2"])
    cb.ax.tick_params(labelsize=6.6, length=1.8, pad=1.5)
    cb.outline.set_linewidth(0.5)
    fig.text(0.452, 0.765, "$\\mathrm{Log}_2(\\mathrm{FC})$", ha="center", va="bottom", fontsize=7.2)


def _make_peak_matrix(rng, n_rows, n_cols, peak_pos=0.5, sigma=0.055, amp_hi=0.33, bg=0.012):
    x = np.linspace(0, 1, n_cols)
    # Sorted descending row amplitudes
    amps = np.linspace(amp_hi, amp_hi * 0.28, n_rows) + rng.normal(0, amp_hi * 0.06, n_rows)
    amps = np.clip(amps, 0.02, amp_hi * 1.15)
    jit = rng.normal(0, 0.006, n_rows)
    widths = rng.uniform(sigma * 0.72, sigma * 1.25, n_rows)
    mat = np.zeros((n_rows, n_cols))
    for i in range(n_rows):
        prof = amps[i] * np.exp(-0.5 * ((x - (peak_pos + jit[i])) / widths[i]) ** 2)
        mat[i] = prof + rng.exponential(bg, n_cols)
    # Mild vertical blur to mimic realistic density scan
    mat = gaussian_filter(mat, sigma=(0.45, 0.7))
    return mat


def _draw_tornado_pair(fig, C, cmaps, letter, x0, y0, w_col, h_prof, h_top, h_bot,
                       left_title, right_title, top_label, bot_label, vmax,
                       cbar_ticks, seed, left_peak_scale=(1.0, 0.14), right_peak_scale=(0.14, 1.0),
                       bg_scale=0.015, x_label="距峰中心偏移 (k)"):
    """Reusable dual-column profile + 2-block tornado heatmap (Panels C & F)."""
    _panel_label(fig, x0 - 0.022, y0 + h_bot + h_top + h_prof + 0.022, letter)
    rng = np.random.default_rng(seed)
    n_top, n_bot, n_cols = 135, 130, 100
    x = np.linspace(-3, 3, n_cols)

    # Top row (Cluster C peaks)
    m_lt = _make_peak_matrix(rng, n_top, n_cols, peak_pos=0.5, sigma=0.052,
                             amp_hi=vmax * left_peak_scale[0], bg=bg_scale * vmax)
    m_rt = _make_peak_matrix(rng, n_top, n_cols, peak_pos=0.5, sigma=0.085,
                             amp_hi=vmax * left_peak_scale[1], bg=bg_scale * vmax * 1.6)
    # Bottom row (Cluster G peaks)
    m_lb = _make_peak_matrix(rng, n_bot, n_cols, peak_pos=0.5, sigma=0.085,
                             amp_hi=vmax * right_peak_scale[0], bg=bg_scale * vmax * 1.6)
    m_rb = _make_peak_matrix(rng, n_bot, n_cols, peak_pos=0.5, sigma=0.052,
                             amp_hi=vmax * right_peak_scale[1], bg=bg_scale * vmax)

    gap_x = 0.009
    gap_y = 0.004
    y_bot = y0
    y_top = y0 + h_bot + gap_y
    y_prof = y_top + h_top + 0.005

    col_xs = [x0, x0 + w_col + gap_x]
    col_data = [
        (m_lt, m_lb, left_title, C["blue"], C["light_green"]),
        (m_rt, m_rb, right_title, C["light_green"], C["blue"]),
    ]

    im_ref = None
    for ci, (mt, mb, title, c_main, c_sec) in enumerate(col_data):
        cx = col_xs[ci]
        # Profile subplot
        axp = fig.add_axes([cx, y_prof, w_col, h_prof])
        p_t = mt.mean(axis=0)
        p_b = mb.mean(axis=0)
        axp.plot(x, p_t, color=C["blue"], lw=1.15)
        axp.plot(x, p_b, color=C["light_green"], lw=1.15)
        axp.set_xlim(-3, 3)
        ymax_p = max(p_t.max(), p_b.max()) * 1.18
        axp.set_ylim(0, ymax_p)
        axp.set_xticks([-3, 3])
        axp.set_xticklabels(["-3", "+3"], fontsize=6.4)
        if ci == 0:
            if vmax < 1.0:
                axp.set_yticks([0.0, 0.1, 0.2, 0.3])
                axp.set_yticklabels(["0.0", "0.1", "0.2", "0.3"], fontsize=5.6)
            else:
                axp.set_yticks([0, 5, 10, 15])
                axp.set_yticklabels(["0", "5", "10", "15"], fontsize=5.6)
            axp.tick_params(axis="y", length=1.6, pad=1.2)
        else:
            axp.set_yticks([])
        axp.tick_params(axis="x", length=1.8, pad=1)
        axp.text(0.05, 0.90, title, transform=axp.transAxes, ha="left", va="top",
                 fontsize=7.0, color=c_main, fontweight="bold")
        for sp in axp.spines.values():
            sp.set_linewidth(0.6)
            sp.set_color("#333333")

        # Top heatmap block
        axt = fig.add_axes([cx, y_top, w_col, h_top])
        im_ref = axt.imshow(mt, aspect="auto", cmap=cmaps["heat"], vmin=0, vmax=vmax,
                            extent=[-3, 3, 0, n_top], interpolation="nearest")
        axt.set_xticks([])
        axt.set_yticks([])
        for sp in axt.spines.values():
            sp.set_linewidth(0.65)
            sp.set_color("#333333")

        # Bottom heatmap block
        axb = fig.add_axes([cx, y_bot, w_col, h_bot])
        axb.imshow(mb, aspect="auto", cmap=cmaps["heat"], vmin=0, vmax=vmax,
                   extent=[-3, 3, 0, n_bot], interpolation="nearest")
        axb.set_xticks([-3, 3])
        axb.set_xticklabels(["-3", "+3"], fontsize=6.6)
        axb.set_yticks([])
        axb.tick_params(axis="x", length=2.0, pad=1.5)
        for sp in axb.spines.values():
            sp.set_linewidth(0.65)
            sp.set_color("#333333")

        if ci == 0:
            # Left colored vertical indicator bars
            bar_t = patches.Rectangle((-0.055, 0.0), 0.032, 1.0, transform=axt.transAxes,
                                      clip_on=False, facecolor=C["blue"], edgecolor="none")
            axt.add_patch(bar_t)
            bar_b = patches.Rectangle((-0.055, 0.0), 0.032, 1.0, transform=axb.transAxes,
                                      clip_on=False, facecolor=C["light_green"], edgecolor="none")
            axb.add_patch(bar_b)
            axt.text(-0.145, 0.5, top_label, transform=axt.transAxes, rotation=90,
                     ha="center", va="center", fontsize=8.0, color="#1A1A1A")
            axb.text(-0.145, 0.5, bot_label, transform=axb.transAxes, rotation=90,
                     ha="center", va="center", fontsize=8.0, color="#1A1A1A")

    # Shared x-label
    fig.text(x0 + w_col + gap_x / 2, y_bot - 0.017, x_label, ha="center", va="top", fontsize=7.6)

    # Vertical colorbar on the right
    cax = fig.add_axes([x0 + 2 * w_col + gap_x + 0.005, y_bot, 0.008, h_bot + gap_y + h_top])
    cb = fig.colorbar(im_ref, cax=cax)
    cb.set_ticks(cbar_ticks)
    cb.ax.tick_params(labelsize=6.3, length=1.8, pad=1.5)
    cb.outline.set_linewidth(0.5)


def _draw_panel_d(fig, C):
    """Panel D: Two stacked differential scatter plots."""
    _panel_label(fig, 0.742, 0.990, "D")
    rng = np.random.default_rng(42)

    # Top scatter: volcano-like motif accessibility
    ax1 = fig.add_axes([0.790, 0.878, 0.192, 0.088])
    # Main curve cloud
    n_blk = 140
    xb = rng.exponential(10.0, n_blk)
    xb = np.clip(xb, 0.2, 42.0)
    sgn = np.where(rng.random(n_blk) > 0.30, 1.0, -1.0)
    yb = sgn * (0.045 * np.sqrt(xb) * 4.5 + rng.normal(0.0, 0.10, n_blk))
    # Ensure tight near 0
    yb[xb < 5] *= 0.45
    ax1.scatter(xb, yb, s=6.5, color="#1A1A1A", edgecolors="none", alpha=0.88, zorder=2)

    # Red highlighted points (High in C)
    xr = np.array([22, 24.5, 27, 29, 31, 33, 34.5, 36, 38, 40, 42, 45, 48, 50.5, 52.5, 55, 58, 47, 51, 53])
    yr = np.array([0.85, 0.98, 1.05, 0.92, 1.12, 1.08, 1.25, 1.15, 1.32, 1.18, 1.30, 1.48, 1.56, 1.72, 1.62, 1.85, 1.98, 1.88, 1.95, 1.70])
    # Add a couple more mid-red points
    xr = np.concatenate([xr, rng.uniform(22, 46, 14)])
    yr = np.concatenate([yr, 0.60 + 0.022 * xr[-14:] + rng.normal(0, 0.08, 14)])
    ax1.scatter(xr, yr, s=11.0, color=C["red"], edgecolors="none", alpha=0.95, zorder=3)

    # Blue highlighted points (High in G)
    xbl = np.array([22.5, 25.2])
    ybl = np.array([-1.32, -1.48])
    ax1.scatter(xbl, ybl, s=11.0, color=C["blue"], edgecolors="none", zorder=3)

    # Labels (non-overlapping!)
    ax1.text(2.5, 1.90, "高响应于 簇群 C", color=C["red"], fontsize=7.8, fontweight="bold", va="top")
    ax1.text(2.5, -1.90, "高响应于 簇群 G", color=C["blue"], fontsize=7.8, fontweight="bold", va="bottom")
    ax1.text(46.0, 2.04, "F1", fontsize=6.4, color="#1A1A1A", ha="right", va="bottom")
    ax1.text(56.5, 2.08, "F2", fontsize=6.4, color="#1A1A1A", ha="right", va="bottom")
    ax1.text(58.8, 1.60, "F3", fontsize=6.4, color="#1A1A1A", ha="right", va="top")
    ax1.text(54.0, 1.24, "F4", fontsize=6.4, color="#1A1A1A", ha="center", va="top")
    ax1.text(26.5, -1.30, "S2/3", fontsize=6.2, color="#1A1A1A", ha="left", va="bottom")
    ax1.text(26.5, -1.58, "S9", fontsize=6.2, color="#1A1A1A", ha="left", va="top")

    ax1.set_xlim(0, 62)
    ax1.set_ylim(-2.2, 2.35)
    ax1.set_xticks([0, 20, 40, 60])
    ax1.set_yticks([-2, -1, 0, 1, 2])
    ax1.tick_params(labelsize=6.6, length=2.2, pad=2)
    ax1.set_xlabel("$-\\log_{10}(p)$", fontsize=7.6, labelpad=1.5)
    ax1.set_ylabel("平均差分可达性", fontsize=7.2, labelpad=2.5)
    ax1.set_title("簇群 C 对比 簇群 G", fontsize=8.4, pad=4)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.spines["left"].set_linewidth(0.75)
    ax1.spines["bottom"].set_linewidth(0.75)

    # Bottom scatter: quadrant plot (expression log2FC vs motif accessibility)
    ax2 = fig.add_axes([0.790, 0.766, 0.192, 0.088])
    # Subtle gray quadrant shading
    ax2.axvspan(-1.0, 0.0, ymin=0.0, ymax=0.45, color="#EFEFEF", zorder=0)
    ax2.axvspan(1.0, 4.5, ymin=0.45, ymax=1.0, color="#EFEFEF", zorder=0)
    ax2.axvspan(-1.0, 0.0, ymin=0.45, ymax=1.0, color="#F3F3F3", zorder=0)
    ax2.axhline(0, color="#555555", lw=0.65, zorder=1)
    ax2.axvline(0, color="#555555", lw=0.65, zorder=1)

    qx = rng.normal(-0.15, 0.45, 58)
    qx = np.clip(qx, -1.8, 1.5)
    qy = rng.normal(0.35, 0.65, 58)
    qy = np.clip(qy, -1.9, 1.9)
    # Add two outliers on right
    qx = np.append(qx, [3.85, -1.65])
    qy = np.append(qy, [-0.30, -0.35])
    ax2.scatter(qx, qy, s=6.5, color="#1A1A1A", edgecolors="none", zorder=2)
    # Highlight red point F1
    ax2.scatter([1.62], [1.92], s=14.0, color=C["red"], edgecolors="none", zorder=3)

    ax2.text(4.35, 2.05, "高响应于 簇群 C", color=C["red"], fontsize=7.3, ha="right", va="top")
    ax2.text(1.78, 1.88, "F1", fontsize=6.4, color="#1A1A1A", ha="left", va="center")
    ax2.text(-0.52, 1.62, "F5", fontsize=6.2, color="#1A1A1A", ha="right", va="center")
    ax2.text(0.58, 1.55, "F6", fontsize=6.2, color="#1A1A1A", ha="left", va="center")
    ax2.text(3.75, -0.58, "R1", fontsize=6.2, color="#1A1A1A", ha="center", va="top")
    ax2.text(-1.68, -0.60, "Z1", fontsize=6.2, color="#1A1A1A", ha="center", va="top")
    ax2.text(-0.35, -1.45, "S3", fontsize=6.2, color="#1A1A1A", ha="right", va="center")

    ax2.set_xlim(-2.4, 4.5)
    ax2.set_ylim(-2.1, 2.3)
    ax2.set_xticks([-2, 0, 2, 4])
    ax2.set_yticks([-2, -1, 0, 1, 2])
    ax2.tick_params(labelsize=6.6, length=2.2, pad=2)
    ax2.set_xlabel("强度变化 $\\mathrm{Log}_2(\\mathrm{FC})$", fontsize=7.4, labelpad=1.5)
    ax2.set_ylabel("平均差分可达性", fontsize=7.2, labelpad=2.5)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.spines["left"].set_linewidth(0.75)
    ax2.spines["bottom"].set_linewidth(0.75)


def _draw_y_probe(ax, x, y, angle_deg, color, scale=0.35):
    """Draw a clean Y-shaped probe vector icon."""
    th = np.deg2rad(angle_deg)
    ca, sa = np.cos(th), np.sin(th)

    def rot(px, py):
        return x + scale * (px * ca - py * sa), y + scale * (px * sa + py * ca)

    p0 = rot(0, -0.8)
    p1 = rot(0, 0.05)
    p2 = rot(-0.55, 0.65)
    p3 = rot(0.55, 0.65)
    ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=color, lw=1.6, solid_capstyle="round")
    ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=color, lw=1.6, solid_capstyle="round")
    ax.plot([p1[0], p3[0]], [p1[1], p3[1]], color=color, lw=1.6, solid_capstyle="round")


def _draw_panel_e(fig, C):
    """Panel E: Vertical 4-step acquisition & peak-calling workflow."""
    _panel_label(fig, 0.010, 0.736, "E")
    ax = fig.add_axes([0.018, 0.486, 0.242, 0.244])
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.axis("off")

    # Left column step labels & connecting arrows
    steps = [
        (8.60, "基准样本\n构建"),
        (6.05, "主信号\n采集"),
        (3.55, "峰值位置\n识别提取"),
        (1.05, "峰集与谱线\n叠加对齐"),
    ]
    for sy, txt in steps:
        ax.text(1.75, sy, txt, ha="center", va="center", fontsize=8.4, color="#1A1A1A", linespacing=1.22)

    for y_start, y_end in [(7.85, 6.72), (5.30, 4.22), (2.80, 1.72)]:
        ax.annotate(
            "", xy=(1.75, y_end), xytext=(1.75, y_start),
            arrowprops=dict(arrowstyle="-|>", color="#222222", lw=1.25, mutation_scale=10),
        )

    # Step 1 graphic: circular dish with green dispersed oval units
    dish_y = 8.65
    ax.add_patch(Ellipse((6.45, dish_y - 0.12), 4.85, 1.85, facecolor="#EAE6DF", edgecolor="#B5AFA5", lw=0.9))
    ax.add_patch(Ellipse((6.45, dish_y + 0.05), 4.85, 1.85, facecolor="#F5F3EE", edgecolor="#B5AFA5", lw=0.9))
    ax.add_patch(Ellipse((6.45, dish_y + 0.05), 4.42, 1.50, facecolor=_mix_white(C["green"], 0.16), edgecolor="none"))
    rng = np.random.default_rng(7)
    for _ in range(18):
        ex = rng.uniform(4.75, 8.15)
        ey = rng.uniform(dish_y - 0.42, dish_y + 0.52)
        if ((ex - 6.45) / 2.05) ** 2 + ((ey - (dish_y + 0.05)) / 0.65) ** 2 < 0.85:
            ang = rng.uniform(-35, 35)
            ax.add_patch(Ellipse((ex, ey), rng.uniform(0.55, 0.85), rng.uniform(0.16, 0.24),
                                 angle=ang, facecolor=_mix_white(C["green"], 0.55), edgecolor=C["green"], lw=0.55))

    # Step 2 graphic: Y-shaped probes capturing signal tracks + anchor spheres
    track_positions = [
        (5.05, 6.48, 22),
        (7.55, 6.45, -18),
        (5.30, 5.45, -15),
        (7.85, 5.50, 20),
    ]
    for tx, ty, ang in track_positions:
        th = np.deg2rad(ang)
        dx, dy = 0.72 * np.cos(th), 0.72 * np.sin(th)
        ax.plot([tx - dx, tx + dx], [ty - dy, ty + dy], color="#3A3A3A", lw=2.2, solid_capstyle="round")
        ax.plot([tx - dx, tx + dx], [ty - dy + 0.12, ty + dy + 0.12], color="#7A7A7A", lw=1.2, solid_capstyle="round")
        ax.add_patch(Circle((tx, ty + 0.06), 0.22, facecolor=_mix_white(C["orange"], 0.85), edgecolor="#8C5B12", lw=0.6))
        _draw_y_probe(ax, tx - 0.45 * np.sin(th), ty + 0.50 * np.cos(th), ang + 180, C["orange"], scale=0.45)

    # Step 3 graphic: peak calling curve with 2 red arrows
    px = np.linspace(3.85, 9.15, 160)
    py_bg = 0.28 + 0.08 * np.sin((px - 3.85) * 1.4)
    py_pk = (
        0.95 * np.exp(-0.5 * ((px - 4.95) / 0.34) ** 2)
        + 0.78 * np.exp(-0.5 * ((px - 7.95) / 0.38) ** 2)
        + 0.18 * np.exp(-0.5 * ((px - 6.35) / 0.55) ** 2)
    )
    ax.fill_between(px, 2.95, 2.95 + py_bg * 0.9, color="#DCE3EE", edgecolor=C["blue"], lw=0.9)
    ax.plot(px, 2.95 + py_bg + py_pk, color=C["red"], lw=1.35)
    ax.text(6.48, 4.30, "峰值提取", ha="center", va="center", fontsize=7.8, color=C["red"], fontweight="bold")
    ax.annotate("", xy=(4.95, 4.08), xytext=(5.72, 4.22),
                arrowprops=dict(arrowstyle="-|>", color=C["red"], lw=0.95, mutation_scale=8))
    ax.annotate("", xy=(7.95, 3.92), xytext=(7.24, 4.22),
                arrowprops=dict(arrowstyle="-|>", color=C["red"], lw=0.95, mutation_scale=8))
    ax.plot([3.85, 9.15], [2.95, 2.95], color="#333333", lw=0.75)

    # Step 4 graphic: multi-peak overlap skyline plot
    sx = np.linspace(3.85, 9.15, 260)
    sy_sig = (
        0.48 * np.exp(-0.5 * ((sx - 4.45) / 0.10) ** 2)
        + 0.62 * np.exp(-0.5 * ((sx - 5.15) / 0.08) ** 2)
        + 0.35 * np.exp(-0.5 * ((sx - 6.10) / 0.09) ** 2)
        + 1.18 * np.exp(-0.5 * ((sx - 7.35) / 0.08) ** 2)
        + 0.56 * np.exp(-0.5 * ((sx - 8.20) / 0.11) ** 2)
        + 0.25 * np.exp(-0.5 * ((sx - 8.70) / 0.09) ** 2)
        + 0.04 * np.abs(np.sin(sx * 19.0))
    )
    ax.fill_between(sx, 0.42, 0.42 + sy_sig, color=C["red"], alpha=0.88)
    ax.plot([3.85, 9.15], [0.42, 0.42], color="#333333", lw=0.75)


def _draw_panel_g(fig, C):
    """Panel G: Dual pie charts with shared 8-category legend."""
    _panel_label(fig, 0.506, 0.736, "G")

    sizes_left = [9.5, 1.5, 1.2, 0.8, 3.8, 42.5, 39.2, 1.5]
    sizes_right = [13.5, 2.0, 1.5, 1.0, 4.2, 38.0, 38.2, 1.6]
    labels = ["核心区-T", "终端区", "尾端段", "首端段", "有效段", "间隔区", "内部段", "辅助区"]
    pie_colors = C["pal"][:8]

    # Left pie
    ax1 = fig.add_axes([0.538, 0.642, 0.140, 0.088])
    ax1.pie(sizes_left, colors=pie_colors, startangle=90, counterclock=False,
            wedgeprops=dict(linewidth=0.35, edgecolor="#FFFFFF"))
    ax1.set_aspect("equal")
    fig.text(0.542, 0.686, "主信号\n(基准组)", rotation=90, ha="right", va="center", fontsize=8.0, color="#1A1A1A")

    # Right pie
    ax2 = fig.add_axes([0.708, 0.642, 0.140, 0.088])
    wedges, _ = ax2.pie(sizes_right, colors=pie_colors, startangle=90, counterclock=False,
                        wedgeprops=dict(linewidth=0.35, edgecolor="#FFFFFF"))
    ax2.set_aspect("equal")
    fig.text(0.712, 0.686, "辅信号\n(簇群 G)", rotation=90, ha="right", va="center", fontsize=8.0, color="#1A1A1A")

    # Shared legend on right
    ax_leg = fig.add_axes([0.862, 0.642, 0.125, 0.088])
    ax_leg.axis("off")
    leg = ax_leg.legend(
        wedges, labels, loc="center left", frameon=False,
        fontsize=7.3, handlelength=1.0, handleheight=0.85, labelspacing=0.22,
        handletextpad=0.5, borderaxespad=0.0,
    )
    for t in leg.get_texts():
        t.set_color("#1A1A1A")


def _draw_panel_h(fig, C, cmaps):
    """Panel H: Top 1000 sorted 2-row normalized count heatmap."""
    _panel_label(fig, 0.506, 0.633, "H")
    rng = np.random.default_rng(88)
    n_cols = 420
    split = int(n_cols * 0.72)

    mat = np.zeros((2, n_cols))
    # Left segment: top row sorted high -> low, bottom row mostly low with stripes
    mat[0, :split] = np.linspace(0.15, 0.048, split) + rng.normal(0, 0.004, split)
    mat[1, :split] = rng.choice([0.008, 0.015, 0.028, 0.055], size=split, p=[0.42, 0.34, 0.16, 0.08])
    # Right segment: bottom row sorted high -> low, top row mixed stripes
    n_r = n_cols - split
    mat[1, split:] = np.linspace(0.15, 0.052, n_r) + rng.normal(0, 0.004, n_r)
    mat[0, split:] = rng.choice([0.010, 0.022, 0.042, 0.072], size=n_r, p=[0.38, 0.34, 0.18, 0.10])
    mat = np.clip(mat, 0.0, 0.15)

    ax = fig.add_axes([0.542, 0.538, 0.442, 0.076])
    im = ax.imshow(mat, aspect="auto", cmap=cmaps["ryb"], vmin=0.0, vmax=0.15, interpolation="nearest")
    ax.axhline(0.5, color="#FFFFFF", lw=0.9)
    ax.set_yticks([0, 1])
    ax.set_yticklabels(["辅信号\n(簇群 G)", "主信号\n(基准组)"], fontsize=7.6)
    ax.set_xticks([])
    ax.tick_params(axis="y", length=0, pad=3)
    for sp in ax.spines.values():
        sp.set_linewidth(0.7)
        sp.set_color("#333333")

    ax.set_title("前 1000 主信号与辅信号峰值分布", fontsize=8.8, pad=4)

    # Clean non-overlapping short feature labels beneath heatmap
    feat_pos = [0.03, 0.11, 0.21, 0.30, 0.40, 0.51, 0.62, 0.72, 0.79, 0.86, 0.94]
    feat_txt = ["G01", "G02", "G03", "G04", "G05", "G06", "P04", "M07", "C04", "D02", "M12"]
    for fp, ft in zip(feat_pos, feat_txt):
        ax.text(fp, -0.07, ft, transform=ax.transAxes, ha="center", va="top",
                fontsize=6.5, color="#222222", style="italic")

    # Colorbar bottom-right
    cax = fig.add_axes([0.902, 0.496, 0.074, 0.008])
    cb = fig.colorbar(im, cax=cax, orientation="horizontal")
    cb.set_ticks([0.0, 0.05, 0.10, 0.15])
    cb.set_ticklabels(["0", "0.05", "0.1", "0.15"])
    cb.ax.tick_params(labelsize=6.1, length=1.8, pad=1.2)
    cb.outline.set_linewidth(0.5)
    fig.text(0.939, 0.508, "归一化计数", ha="center", va="bottom", fontsize=6.6, color="#222222")


def _draw_panel_i(fig, C):
    """Panel I: Spiky footprint profile plot with shaded confidence bands."""
    _panel_label(fig, 0.010, 0.464, "I")
    ax = fig.add_axes([0.056, 0.268, 0.302, 0.172])
    rng = np.random.default_rng(109)
    x = np.linspace(-250, 250, 320)

    def footprint(amp_peak, amp_base, noise_sd):
        # Smooth tent baseline + sharp periodic oscillation near center
        tent = amp_base * np.exp(-np.abs(x) / 95.0)
        osc = amp_peak * np.exp(-(x / 52.0) ** 2) * (0.55 + 0.45 * np.cos(x * 0.26))
        # Central subtle dip
        dip = 1.0 - 0.58 * np.exp(-(x / 10.0) ** 2)
        y = (tent + osc) * dip + rng.normal(0, noise_sd, len(x)) - 0.04
        return y

    y_c = footprint(1.18, 0.90, 0.065)
    y_g = footprint(0.76, 0.65, 0.055)
    y_m = footprint(0.58, 0.55, 0.052)

    for yv, col, lbl, lw in [
        (y_c, C["blue"], "簇群 C", 1.15),
        (y_m, C["red"], "簇群 M", 1.05),
        (y_g, C["green"], "簇群 G", 1.05),
    ]:
        err = 0.075 + 0.045 * np.exp(-(x / 85.0) ** 2)
        ax.fill_between(x, yv - err, yv + err, color=col, alpha=0.22, edgecolor="none")
        ax.plot(x, yv, color=col, lw=lw, label=lbl)

    ax.set_xlim(-250, 250)
    ax.set_ylim(-0.18, 1.92)
    ax.set_xticks([-200, -100, 0, 100, 200])
    ax.set_xticklabels(["-200", "-100", "0", "+100", "+200"], fontsize=7.4)
    ax.set_yticks([0.0, 0.5, 1.0, 1.5])
    ax.tick_params(labelsize=7.4, length=2.8, pad=2.5)
    ax.set_xlabel("距主信号中心偏移 (步)", fontsize=8.4, labelpad=3)
    ax.set_ylabel("归一化脉冲强度", fontsize=8.4, labelpad=3)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)

    leg = ax.legend(loc="upper right", frameon=False, fontsize=8.2, handlelength=1.4, labelspacing=0.35)
    for lh in leg.legend_handles:
        lh.set_linewidth(2.2)


def _draw_panel_j(fig, C, cmaps):
    """Panel J: Bottom-left sorting & targeted acquisition schematic."""
    _panel_label(fig, 0.010, 0.220, "J")
    ax = fig.add_axes([0.015, 0.014, 0.348, 0.198])
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.axis("off")

    # Top-left: abstract initial sample units cluster (desensitized)
    ax.text(1.48, 9.10, "初始样本池", ha="center", va="center", fontsize=8.8, color="#1A1A1A")
    # Rounded capsule cluster icon
    capsule_coords = [
        (0.85, 7.65, 12), (1.45, 7.95, -8), (2.05, 7.55, 15),
        (1.05, 7.12, -12), (1.68, 7.15, 5), (1.35, 6.62, 10),
    ]
    for cx, cy, ang in capsule_coords:
        ax.add_patch(Ellipse((cx, cy), 1.15, 0.56, angle=ang,
                             facecolor="#E2C2B9", edgecolor="#9B756B", lw=0.65))
        ax.add_patch(Circle((cx + 0.28, cy + 0.04), 0.10, facecolor="#9B756B", edgecolor="none"))

    # Arrow from sample pool to gate plot 1
    ax.annotate("", xy=(3.08, 7.45), xytext=(2.62, 7.45),
                arrowprops=dict(arrowstyle="-|>", color="#222222", lw=1.2, mutation_scale=9))

    # Mini scatter/density gate plot 1
    ax_g1 = fig.add_axes([0.132, 0.128, 0.095, 0.068])
    rng = np.random.default_rng(123)
    px = np.concatenate([rng.normal(2.2, 0.9, 260), rng.normal(6.5, 0.75, 420)])
    py = np.concatenate([rng.normal(2.2, 0.85, 260), rng.normal(6.4, 0.95, 420)])
    px = np.clip(px, 0.3, 9.5)
    py = np.clip(py, 0.3, 9.5)
    ax_g1.hist2d(px, py, bins=26, range=[[0, 10], [0, 10]], cmap=cmaps["density"], cmin=1)
    ax_g1.add_patch(patches.Rectangle((4.8, 3.8), 3.6, 4.9, fill=False, edgecolor="#1A1A1A", lw=0.9))
    ax_g1.set_xticks([])
    ax_g1.set_yticks([])
    ax_g1.set_title("门控 A+B+", fontsize=7.6, pad=2.5)
    ax_g1.set_xlabel("通道 X", fontsize=6.6, labelpad=1.5)
    ax_g1.set_ylabel("通道 Y", fontsize=6.6, labelpad=1.5)
    for sp in ax_g1.spines.values():
        sp.set_linewidth(0.7)

    # Mini scatter/density gate plot 2
    ax_g2 = fig.add_axes([0.252, 0.128, 0.095, 0.068])
    qx = np.concatenate([rng.normal(2.6, 0.7, 320), rng.normal(6.6, 0.75, 280)])
    qy = np.concatenate([rng.normal(2.8, 0.65, 320), rng.normal(5.8, 0.85, 280)])
    qx = np.clip(qx, 0.3, 9.5)
    qy = np.clip(qy, 0.3, 9.5)
    ax_g2.hist2d(qx, qy, bins=26, range=[[0, 10], [0, 10]], cmap=cmaps["density"], cmin=1)
    ax_g2.add_patch(patches.Rectangle((1.1, 1.4), 3.1, 2.7, fill=False, edgecolor=C["green"], lw=1.0))
    ax_g2.add_patch(patches.Rectangle((4.9, 4.0), 3.5, 4.5, fill=False, edgecolor=C["blue"], lw=1.0))
    ax_g2.text(2.6, 0.55, "簇群 G", color=C["green"], fontsize=6.0, ha="center", va="bottom", fontweight="bold")
    ax_g2.text(6.6, 8.85, "簇群 C", color=C["blue"], fontsize=6.0, ha="center", va="bottom", fontweight="bold")
    ax_g2.set_xticks([])
    ax_g2.set_yticks([])
    ax_g2.set_xlabel("指标 C", fontsize=6.6, labelpad=1.5)
    ax_g2.set_ylabel("指标 D", fontsize=6.6, labelpad=1.5)
    for sp in ax_g2.spines.values():
        sp.set_linewidth(0.7)

    # Curved arrow from gate plot 2 down to bottom-left icon
    arrow_down = FancyArrowPatch(
        (7.70, 5.15), (4.20, 3.65),
        connectionstyle="arc3,rad=0.18", arrowstyle="-|>",
        color="#222222", lw=1.25, mutation_scale=10,
    )
    ax.add_patch(arrow_down)
    ax.text(6.05, 5.18, "分选", ha="center", va="center", fontsize=8.0, color="#1A1A1A")

    # Bottom-left: stylized dual-strand signal + core complex + probe
    ax.text(1.45, 0.85, "主信号\n靶向采集", ha="center", va="center", fontsize=8.2, color="#1A1A1A", linespacing=1.18)
    sx = np.linspace(0.35, 3.95, 100)
    w1 = 2.45 + 0.16 * np.sin(sx * 4.5)
    w2 = 2.45 - 0.16 * np.sin(sx * 4.5)
    ax.plot(sx, w1, color=C["cyan"], lw=1.4)
    ax.plot(sx, w2, color="#1E8FA8", lw=1.4)
    # Core complex oval
    ax.add_patch(Ellipse((2.15, 2.75), 1.35, 0.95, facecolor=_mix_white(C["red"], 0.65),
                         edgecolor=C["red"], lw=0.8))
    ax.add_patch(Circle((1.88, 2.95), 0.28, facecolor=_mix_white(C["red"], 0.80), edgecolor=C["red"], lw=0.6))
    ax.add_patch(Circle((2.40, 2.92), 0.25, facecolor=_mix_white(C["red"], 0.80), edgecolor=C["red"], lw=0.6))
    # Probe + anchor sphere
    _draw_y_probe(ax, 2.65, 3.88, -28, C["blue"], scale=0.65)
    ax.add_patch(Circle((2.95, 4.35), 0.30, facecolor=_mix_white(C["cyan"], 0.45), edgecolor=C["blue"], lw=0.7))

    # Arrow from complex to final peak profile
    arrow_r = FancyArrowPatch(
        (3.80, 1.35), (5.55, 1.25),
        connectionstyle="arc3,rad=0.10", arrowstyle="-|>",
        color="#222222", lw=1.25, mutation_scale=10,
    )
    ax.add_patch(arrow_r)

    # Bottom-middle: final peak profile plot
    px = np.linspace(5.75, 9.55, 200)
    py = (
        2.30 * np.exp(-0.5 * ((px - 6.62) / 0.16) ** 2)
        + 1.35 * np.exp(-0.5 * ((px - 7.12) / 0.18) ** 2)
        + 0.45 * np.exp(-0.5 * ((px - 7.75) / 0.22) ** 2)
        + 0.22 * np.exp(-0.5 * ((px - 8.55) / 0.25) ** 2)
        + 0.04
    )
    ax.fill_between(px, 0.72, 0.72 + py, color=C["red"], alpha=0.92)
    ax.plot([5.75, 9.55], [0.72, 0.72], color="#222222", lw=0.8)
    ax.text(7.65, 3.58, "主信号\n响应峰", ha="center", va="center", fontsize=8.4, color="#1A1A1A", linespacing=1.18)


def _gen_track_signal(rng, n, peaks, bg=0.04):
    """Generate realistic multi-peak genome-like signal track."""
    x = np.linspace(0, 1, n)
    y = rng.exponential(bg, n)
    for pos, height, width in peaks:
        y += height * np.exp(-0.5 * ((x - pos) / width) ** 2)
    # Fine high-frequency spikiness
    y = y * (0.72 + 0.35 * rng.random(n))
    return gaussian_filter1d(y, sigma=0.8)


def _draw_panel_k(fig, C):
    """Panel K: Dual-region multi-track signal browser."""
    _panel_label(fig, 0.376, 0.466, "K")
    rng = np.random.default_rng(202)
    n = 360
    x = np.linspace(0, 1, n)

    regions = [
        {
            "x0": 0.435, "w": 0.268, "title": "区域 5", "feat": "M104",
            "scale_lbl": "1 k", "scale_frac": 0.28,
            "tracks": [
                ("对照", "#181818", 11.0, [(0.35, 1.4, 0.03), (0.68, 1.1, 0.025)], 0.28),
                ("簇群 G", C["green"], 11.0, [(0.33, 2.2, 0.03), (0.62, 1.6, 0.028)], 0.32),
                ("簇群 C", C["blue"], 11.0, [(0.34, 6.2, 0.038), (0.42, 3.0, 0.022), (0.68, 2.2, 0.03)], 0.30),
                ("参考谱\n基准组", C["purple"], 9.29, [(0.35, 8.8, 0.048), (0.43, 3.5, 0.025)], 0.16),
            ],
            "feat_blocks": [(0.62, 0.025), (0.66, 0.045), (0.72, 0.022), (0.755, 0.035)],
        },
        {
            "x0": 0.722, "w": 0.265, "title": "区域 6", "feat": "M208",
            "scale_lbl": "10 k", "scale_frac": 0.20,
            "tracks": [
                ("对照", "#181818", 14.0, [(0.12, 2.0, 0.008), (0.55, 1.4, 0.007)], 0.20),
                ("簇群 G", C["green"], 14.0, [(0.14, 2.8, 0.008), (0.42, 2.2, 0.008)], 0.22),
                ("簇群 C", C["blue"], 14.0, [(0.08, 7.6, 0.007), (0.14, 9.2, 0.008), (0.66, 6.4, 0.007), (0.85, 3.2, 0.008)], 0.18),
                ("参考谱\n基准组", C["purple"], 5.44, [(0.08, 3.2, 0.009), (0.14, 5.1, 0.008), (0.66, 3.0, 0.009)], 0.10),
            ],
            "feat_blocks": [(0.58, 0.015), (0.61, 0.010), (0.64, 0.015), (0.68, 0.012),
                            (0.71, 0.010), (0.74, 0.014), (0.77, 0.012), (0.80, 0.016), (0.84, 0.018)],
        },
    ]

    fig.text(0.391, 0.404, "靶向追踪", rotation=90, ha="center", va="center", fontsize=8.0, color="#1A1A1A")
    y_tops = [0.424, 0.400, 0.376, 0.352]
    h_trk = 0.019

    for ri, reg in enumerate(regions):
        # Region title + feature intron-exon bar
        ax_h = fig.add_axes([reg["x0"], 0.445, reg["w"], 0.018])
        ax_h.set_xlim(0, 1)
        ax_h.set_ylim(0, 1)
        ax_h.axis("off")
        ax_h.text(0.0, 0.45, reg["title"], fontsize=8.0, va="center", ha="left", color="#1A1A1A")
        b_min = reg["feat_blocks"][0][0]
        b_max = reg["feat_blocks"][-1][0] + reg["feat_blocks"][-1][1]
        ax_h.plot([b_min, b_max], [0.22, 0.22], color="#1A1A1A", lw=0.9)
        for bx, bw in reg["feat_blocks"]:
            ax_h.add_patch(patches.Rectangle((bx, 0.06), bw, 0.32, facecolor="#1A1A1A", edgecolor="none"))
        ax_h.text((b_min + b_max) / 2, 0.72, reg["feat"], ha="center", va="center",
                  fontsize=8.2, style="italic", fontweight="bold", color="#1A1A1A")
        ax_h.text((b_min + b_max) / 2, -0.14, ">>>>", ha="center", va="top", fontsize=5.8, color="#333333")

        for ti, (tname, col, ymax, pks, bg) in enumerate(reg["tracks"]):
            axt = fig.add_axes([reg["x0"], y_tops[ti], reg["w"], h_trk])
            sig = _gen_track_signal(rng, n, pks, bg=bg)
            axt.fill_between(x, 0, sig, color=col, alpha=0.92, linewidth=0.3, edgecolor=col)
            axt.plot([0, 1], [0, 0], color="#444444", lw=0.55)
            axt.set_xlim(0, 1)
            axt.set_ylim(0, ymax)
            axt.axis("off")
            axt.text(0.005, 0.92, f"{ymax:g}", transform=axt.transAxes, fontsize=5.5,
                     va="top", ha="left", color="#444444")
            if ri == 0:
                axt.text(-0.02, 0.42, tname, transform=axt.transAxes, fontsize=7.0,
                         va="center", ha="right", color=col, linespacing=1.08)

            # Scale bar on bottom track
            if ti == 3:
                x_end = 0.98
                x_st = x_end - reg["scale_frac"]
                axt.plot([x_st, x_end], [0.58, 0.58], color="#1A1A1A", lw=1.3,
                         transform=axt.transAxes, clip_on=False)
                axt.text((x_st + x_end) / 2, 0.70, reg["scale_lbl"],
                         transform=axt.transAxes, ha="center", va="bottom",
                         fontsize=7.0, color="#1A1A1A")


def _draw_panel_l(fig, C, cmaps):
    """Panel L: Top 1500 heatmap + paired comparison scatter plot."""
    _panel_label(fig, 0.376, 0.340, "L")
    rng = np.random.default_rng(314)

    # Left heatmap (2 rows x 520 cols)
    n_cols = 520
    mat = np.zeros((2, n_cols))
    # Bottom row (Cluster C) sorted high -> low left to right
    mat[1, :] = np.linspace(98, 22, n_cols) + rng.normal(0, 3.0, n_cols)
    # Top row (Cluster G) mixed stripes leaning higher on left
    probs_hi = np.linspace(0.55, 0.14, n_cols)
    mat[0, :] = np.where(rng.random(n_cols) < probs_hi,
                         rng.uniform(55, 98, n_cols),
                         rng.uniform(8, 42, n_cols))
    mat = np.clip(mat, 0, 100)

    ax_hm = fig.add_axes([0.438, 0.258, 0.378, 0.056])
    im = ax_hm.imshow(mat, aspect="auto", cmap=cmaps["ryb"], vmin=0, vmax=100, interpolation="nearest")
    ax_hm.axhline(0.5, color="#FFFFFF", lw=0.8)
    ax_hm.set_yticks([0, 1])
    ax_hm.set_yticklabels(["簇群 G", "簇群 C"], fontsize=7.6)
    ax_hm.set_xticks([])
    ax_hm.tick_params(axis="y", length=0, pad=3)
    for sp in ax_hm.spines.values():
        sp.set_linewidth(0.7)
        sp.set_color("#333333")
    ax_hm.set_title("前 1500 主信号峰值 (簇群 C)", fontsize=8.6, pad=4)

    # Vertical colorbar on the left of Panel L heatmap
    cax = fig.add_axes([0.402, 0.258, 0.008, 0.056])
    cb = fig.colorbar(im, cax=cax)
    cb.set_ticks([0, 20, 40, 60, 80, 100])
    cb.ax.tick_params(labelsize=5.8, length=1.6, pad=1.5)
    cb.ax.yaxis.set_ticks_position("left")
    cb.outline.set_linewidth(0.45)
    fig.text(0.378, 0.286, "归一化计数", rotation=90, ha="center", va="center", fontsize=6.4, color="#222222")

    # Feature labels under heatmap (cleanly spaced, no overlap)
    l_pos = [0.16, 0.28, 0.43, 0.54, 0.65, 0.77, 0.90]
    l_txt = ["S01", "C16", "P04", "M01", "M07", "L01", "S09"]
    for lp, lt in zip(l_pos, l_txt):
        ax_hm.text(lp, -0.10, lt, transform=ax_hm.transAxes, ha="center", va="top",
                   fontsize=6.8, color="#222222", style="italic")

    # Right scatter plot (Cluster C vs Cluster G normalized reads)
    ax_sc = fig.add_axes([0.858, 0.246, 0.128, 0.088])
    n_pts = 900
    x_s = rng.exponential(52.0, n_pts)
    y_s = x_s * rng.lognormal(0.18, 0.62, n_pts) + rng.normal(8, 12, n_pts)
    x_s = np.clip(x_s, 2, 430)
    y_s = np.clip(y_s, 2, 430)
    above = y_s >= x_s
    # Adjust fraction cleanly close to 59.9% / 40.1%
    ax_sc.scatter(x_s[above], y_s[above], s=4.5, color=C["sky"], alpha=0.65, edgecolors="none", label="C区峰值")
    ax_sc.scatter(x_s[~above], y_s[~above], s=4.5, color=C["light_green"], alpha=0.65, edgecolors="none", label="G区峰值")
    ax_sc.plot([0, 440], [0, 440], "--", color="#1A1A1A", lw=0.95)
    ax_sc.text(16, 422, "59.9%", fontsize=7.6, ha="left", va="top", color="#1A1A1A")
    ax_sc.text(426, 22, "40.1%", fontsize=7.6, ha="right", va="bottom", color="#1A1A1A")

    ax_sc.set_xlim(0, 440)
    ax_sc.set_ylim(0, 440)
    ax_sc.set_xticks([0, 100, 200, 300, 400])
    ax_sc.set_yticks([0, 100, 200, 300, 400])
    ax_sc.tick_params(labelsize=6.1, length=2.0, pad=1.5)
    ax_sc.set_xlabel("主信号强度 (簇群 G)", fontsize=6.6, labelpad=1.5)
    ax_sc.set_ylabel("主信号强度 (簇群 C)", fontsize=6.6, labelpad=1.5)
    ax_sc.spines["top"].set_visible(False)
    ax_sc.spines["right"].set_visible(False)
    ax_sc.spines["left"].set_linewidth(0.7)
    ax_sc.spines["bottom"].set_linewidth(0.7)
    ax_sc.legend(loc=(0.45, 0.14), frameon=False, fontsize=5.8, handletextpad=0.2, markerscale=1.4, labelspacing=0.2)


def _draw_panel_m(fig, C):
    """Panel M: Bottom-right long-range multi-track browser with linkage arcs."""
    _panel_label(fig, 0.376, 0.220, "M")
    rng = np.random.default_rng(512)
    n = 560
    x = np.linspace(0, 1, n)

    x0, w = 0.436, 0.550
    fig.text(0.391, 0.132, "多通道谱", rotation=90, ha="center", va="center", fontsize=8.0, color="#1A1A1A")

    # Header: Region 8 & Locus M302
    ax_hdr = fig.add_axes([x0, 0.197, w, 0.018])
    ax_hdr.set_xlim(0, 1)
    ax_hdr.set_ylim(0, 1)
    ax_hdr.axis("off")
    ax_hdr.text(0.0, 0.48, "区域 8", fontsize=8.2, ha="left", va="center", color="#1A1A1A")
    ax_hdr.text(0.355, 0.08, "+92 k", fontsize=7.0, ha="center", va="bottom", color="#1A1A1A")
    ax_hdr.text(0.955, 0.50, "主节点 M302", fontsize=7.8, style="italic", fontweight="bold",
                ha="right", va="center", color="#1A1A1A")
    ax_hdr.add_patch(patches.Rectangle((0.962, 0.28), 0.016, 0.42, facecolor="#1A1A1A"))
    ax_hdr.plot([0.960, 0.985], [0.49, 0.49], color="#1A1A1A", lw=1.0)
    ax_hdr.text(0.970, -0.05, "<<<<", fontsize=5.8, ha="center", va="top", color="#222222")

    tracks = [
        ("簇群 G", C["green"], 1.06, [
            (0.11, 0.42, 0.004), (0.28, 0.22, 0.004), (0.345, 0.65, 0.004), (0.388, 0.56, 0.004),
            (0.60, 0.72, 0.004), (0.81, 0.20, 0.004), (0.970, 0.96, 0.0045),
        ], 0.012),
        ("簇群 M", C["red"], 1.06, [
            (0.11, 0.24, 0.004), (0.345, 0.60, 0.004), (0.388, 0.30, 0.004),
            (0.60, 0.48, 0.004), (0.970, 0.90, 0.0045),
        ], 0.012),
        ("簇群 C", C["blue"], 1.06, [
            (0.11, 0.56, 0.004), (0.345, 0.85, 0.004), (0.388, 0.45, 0.004),
            (0.60, 0.95, 0.004), (0.81, 0.24, 0.004), (0.970, 0.94, 0.0045),
        ], 0.012),
        ("参考谱\n基准组", C["purple"], 8.33, [
            (0.345, 7.6, 0.0055), (0.352, 4.2, 0.004), (0.388, 2.2, 0.004),
            (0.60, 5.1, 0.0045), (0.64, 1.5, 0.004), (0.970, 2.5, 0.005),
        ], 0.06),
    ]

    y_bots = [0.162, 0.128, 0.094, 0.060]
    h_trk = 0.029

    for ti, (lbl, col, ymax, pks, bg) in enumerate(tracks):
        axt = fig.add_axes([x0, y_bots[ti], w, h_trk])
        sig = _gen_track_signal(rng, n, pks, bg=bg)
        axt.fill_between(x, 0, sig, color=col, alpha=0.92, lw=0.25, edgecolor=col)
        axt.plot([0, 1], [0, 0], color="#444444", lw=0.55)
        axt.set_xlim(0, 1)
        axt.set_ylim(0, ymax)
        axt.axis("off")
        axt.text(0.003, 0.94, f"{ymax:.2f}", transform=axt.transAxes, fontsize=5.6,
                 va="top", ha="left", color="#444444")
        axt.text(-0.012, 0.45, lbl, transform=axt.transAxes, fontsize=7.6,
                 va="center", ha="right", color=col, linespacing=1.08)

        # Scale bar on track 4 right side
        if ti == 3:
            axt.plot([0.935, 0.992], [0.28, 0.28], color="#1A1A1A", lw=1.4, transform=axt.transAxes)
            axt.text(0.963, 0.40, "10 k", transform=axt.transAxes, fontsize=7.0,
                     ha="center", va="bottom", color="#1A1A1A")

    # Vertical dashed highlight box around +92 k peak spanning all 4 tracks
    ov = fig.add_axes([x0, 0.008, w, 0.187])
    ov.set_xlim(0, 1)
    ov.set_ylim(-0.04, 1.0)
    ov.axis("off")
    ov.add_patch(patches.Rectangle((0.335, 0.265), 0.024, 0.715, fill=False,
                                   edgecolor="#333333", linestyle="--", lw=0.85))

    # Motif / feature position ticks row
    plus_pos = [0.02, 0.06, 0.12, 0.21, 0.26, 0.34, 0.46, 0.53, 0.76, 0.89]
    minus_pos = [0.05, 0.17, 0.29, 0.35, 0.42, 0.58, 0.65, 0.72, 0.84, 0.93]
    for pp in plus_pos:
        ov.plot([pp, pp], [0.21, 0.24], color=C["orange"], lw=1.9)
    for mp in minus_pos:
        ov.plot([mp, mp], [0.15, 0.18], color=C["cyan"], lw=1.9)
    ov.text(-0.060, 0.195, "特征位点", fontsize=7.6, ha="right", va="center", color="#1A1A1A")
    ov.text(-0.010, 0.225, "+ 向", fontsize=5.8, ha="right", va="center", color=C["orange"])
    ov.text(-0.010, 0.162, "- 向", fontsize=5.8, ha="right", va="center", color=C["cyan"])

    # Curved linkage arcs connecting +92k region to M302 locus on far right (no clipping!)
    # Thin grey arc (moderate significance)
    verts_g = [(0.235, 0.245), (0.38, 0.02), (0.72, 0.02), (0.970, 0.245)]
    codes = [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4]
    ov.add_patch(PathPatch(MplPath(verts_g, codes), facecolor="none", edgecolor="#9E9E9E", lw=1.7))

    # Thick black arc (high significance)
    verts_k = [(0.347, 0.245), (0.46, -0.02), (0.78, -0.02), (0.970, 0.245)]
    ov.add_patch(PathPatch(MplPath(verts_k, codes), facecolor="none", edgecolor="#181818", lw=3.2))

    # Arc legend neatly placed in clean white gap above track 4 scale bar
    ov.text(0.835, 0.545, "关联强度置信度", ha="center", va="bottom", fontsize=7.4, color="#1A1A1A")
    ov.plot([0.742, 0.770], [0.495, 0.495], color="#9E9E9E", lw=2.0)
    ov.text(0.780, 0.495, "$-\\log_{10}(P)=13.2$", ha="left", va="center", fontsize=6.6, color="#222222")
    ov.plot([0.742, 0.770], [0.432, 0.432], color="#181818", lw=3.0)
    ov.text(0.780, 0.432, "$-\\log_{10}(P)=24.1$", ha="left", va="center", fontsize=6.6, color="#222222")


def main():
    C = _get_colors()
    cmaps = _get_cmaps(C)

    # Exact aspect ratio matching 2905 x 3867 (AR = 0.7512)
    fig = plt.figure(figsize=(15.0, 20.0), facecolor="#FFFFFF")

    # Full-canvas hairline border (white) to lock exact aspect ratio under bbox_inches="tight"
    ax_frame = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    ax_frame.add_patch(patches.Rectangle((0.001, 0.001), 0.998, 0.998,
                                         fill=False, edgecolor="#FFFFFF", lw=0.6))
    ax_frame.axis("off")

    _draw_panel_a(fig, C)
    _draw_panel_b(fig, C, cmaps)
    _draw_tornado_pair(
        fig, C, cmaps, letter="C",
        x0=0.526, y0=0.772, w_col=0.090, h_prof=0.036, h_top=0.075, h_bot=0.075,
        left_title="簇群 C\n谱图", right_title="簇群 G\n谱图",
        top_label="C区活跃峰", bot_label="G区活跃峰",
        vmax=0.35, cbar_ticks=[0.0, 0.1, 0.2, 0.3], seed=31,
        left_peak_scale=(1.0, 0.20), right_peak_scale=(0.18, 1.0), bg_scale=0.025,
    )
    _draw_panel_d(fig, C)

    _draw_panel_e(fig, C)
    _draw_tornado_pair(
        fig, C, cmaps, letter="F",
        x0=0.306, y0=0.506, w_col=0.079, h_prof=0.036, h_top=0.082, h_bot=0.082,
        left_title="主信号\n参考谱", right_title="辅信号\n参考谱",
        top_label="C区活跃峰", bot_label="G区活跃峰",
        vmax=16.0, cbar_ticks=[0, 2, 4, 6, 8, 10, 12, 14], seed=61,
        left_peak_scale=(0.95, 0.16), right_peak_scale=(0.16, 0.95), bg_scale=0.065,
    )
    _draw_panel_g(fig, C)
    _draw_panel_h(fig, C, cmaps)

    _draw_panel_i(fig, C)
    _draw_panel_k(fig, C)
    _draw_panel_l(fig, C, cmaps)

    _draw_panel_j(fig, C, cmaps)
    _draw_panel_m(fig, C)

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00821.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
