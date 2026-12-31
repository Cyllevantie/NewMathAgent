# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle, Polygon
from matplotlib.lines import Line2D
import numpy as np
from scipy.ndimage import gaussian_filter1d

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


def _hex_to_rgb(hx):
    hx = hx.lstrip("#")
    return np.array([int(hx[i:i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def _mix_hex(hex_a, hex_b, t):
    rgb = (1.0 - t) * _hex_to_rgb(hex_a) + t * _hex_to_rgb(hex_b)
    rgb = np.clip(rgb, 0.0, 1.0)
    return "#{:02X}{:02X}{:02X}".format(int(rgb[0] * 255), int(rgb[1] * 255), int(rgb[2] * 255))


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        c_out = pal[0]
        c_ctrl = pal[1 % len(pal)]
        c_mid = pal[2 % len(pal)]
        c_box_bg = _mix_hex("#FFFFFF", c_ctrl, 0.14)
        c_icon_1 = _mix_hex("#FFFFFF", c_out, 0.30)
        c_icon_2 = _mix_hex("#FFFFFF", c_out, 0.62)
        c_icon_3 = _mix_hex("#C5C6C7", c_ctrl, 0.25)
        c_mon_bg = _mix_hex("#DEDEDE", c_ctrl, 0.22)
        c_mon_frame = _mix_hex("#4E4E4E", c_mid, 0.45)
        c_box_edge = _mix_hex("#111111", c_mid, 0.35)
    elif cmap_name:
        cm = plt.get_cmap(cmap_name)
        def _to_hex(v):
            rgba = cm(v)
            return "#{:02X}{:02X}{:02X}".format(int(rgba[0] * 255), int(rgba[1] * 255), int(rgba[2] * 255))
        c_out = _to_hex(0.85)
        c_ctrl = _to_hex(0.22)
        c_mid = _to_hex(0.50)
        c_box_bg = _mix_hex("#FFFFFF", c_ctrl, 0.14)
        c_icon_1 = _mix_hex("#FFFFFF", c_out, 0.30)
        c_icon_2 = _mix_hex("#FFFFFF", c_out, 0.62)
        c_icon_3 = _mix_hex("#C5C6C7", c_ctrl, 0.25)
        c_mon_bg = _mix_hex("#DEDEDE", c_ctrl, 0.22)
        c_mon_frame = _mix_hex("#4E4E4E", c_mid, 0.45)
        c_box_edge = _mix_hex("#111111", c_mid, 0.35)
    else:
        c_out = "#C80000"
        c_ctrl = "#456F8C"
        c_mid = "#111111"
        c_box_bg = "#F1F1F1"
        c_icon_1 = "#EEB5B4"
        c_icon_2 = "#E58383"
        c_icon_3 = "#A6ACAF"
        c_mon_bg = "#DEDEDE"
        c_mon_frame = "#4E4E4E"
        c_box_edge = "#111111"

    return {
        "out": c_out,
        "ctrl": c_ctrl,
        "mid": c_mid,
        "box_bg": c_box_bg,
        "box_edge": c_box_edge,
        "icon_1": c_icon_1,
        "icon_2": c_icon_2,
        "icon_3": c_icon_3,
        "mon_bg": c_mon_bg,
        "mon_frame": c_mon_frame,
        "mon_screen": "#F1F1F1" if not (has_pal or cmap_name) else _mix_hex("#FFFFFF", c_ctrl, 0.08),
        "gray_mid": "#C5C6C7",
        "gray_dark": "#858585",
    }


def _generate_curves():
    t = np.linspace(-2.0, 6.0, 801)
    dt = t[1] - t[0]
    m0 = t >= 0.0

    # --- Scenario 1: Step increase in target output (+15% at t = 0) ---
    s1_tgt = np.where(m0, 15.0, 0.0)
    s1_u_ol = np.zeros_like(t)
    s1_p_ol = np.zeros_like(t)
    s1_y_ol = np.zeros_like(t)

    tp = np.maximum(t, 0.0)
    # Control input: sharp jump to ~3.35 at t=0, rapid decay with small bump around 0.65, steady 1.55
    s1_u_cl = np.where(
        m0,
        1.55
        + 1.80 * np.exp(-tp / 0.22)
        + 0.24 * np.exp(-((tp - 0.68) / 0.28) ** 2)
        - 0.14 * np.exp(-((tp - 0.30) / 0.14) ** 2),
        0.0,
    )
    # Ensure peak right after t=0 is crisp (~3.35) without invalid power warnings
    s1_u_cl = np.where(
        (t >= 0.0) & (t < 0.04),
        3.35 * np.sin(0.5 * np.pi * np.clip(t / 0.04, 0.0, 1.0)) ** 0.35,
        s1_u_cl,
    )
    # Pressure: S-shaped rise with subtle shoulder at t~0.15 and plateau near 11.1 at t~1.05, steady 12.75
    s1_p_cl = np.where(
        m0,
        12.75 * (1.0 - np.exp(-((tp / 0.72) ** 2.1)))
        + 0.52 * np.exp(-((tp - 0.12) / 0.10) ** 2)
        + 0.72 * np.exp(-((tp - 0.98) / 0.28) ** 2)
        - 0.58 * np.exp(-((tp - 1.55) / 0.28) ** 2),
        0.0,
    )
    s1_p_cl[m0] = gaussian_filter1d(s1_p_cl[m0], sigma=2.0)
    s1_p_cl[~m0] = 0.0
    s1_p_cl = np.where((t >= 0.0) & (t < 0.05), s1_p_cl * (t / 0.05), s1_p_cl)
    # Output: smooth rise to 15% around t=1.8 with subtle inflection near t=0.15
    s1_y_cl = np.where(
        m0,
        15.0 * (1.0 - np.exp(-((tp / 0.64) ** 2.0)))
        + 0.95 * np.exp(-((tp - 0.08) / 0.07) ** 2)
        + 0.45 * np.exp(-((tp - 1.95) / 0.32) ** 2)
        - 0.55 * np.exp(-((tp - 1.40) / 0.25) ** 2),
        0.0,
    )
    s1_y_cl[m0] = gaussian_filter1d(s1_y_cl[m0], sigma=2.5)
    s1_y_cl[~m0] = 0.0
    s1_y_cl = np.where((t >= 0.0) & (t < 0.04), s1_y_cl * (t / 0.04), s1_y_cl)

    # --- Scenario 2: Rapid decrease in pressure (-15 over t in [0, 0.45]) ---
    t_end2 = 0.45
    ramp2 = np.clip(tp / t_end2, 0.0, 1.0)
    s2_tgt = np.zeros_like(t)
    s2_u_ol = np.zeros_like(t)
    s2_p_ol = -15.0 * ramp2
    s2_y_ol = np.where(
        t <= t_end2,
        -21.6 * ramp2,
        -20.0 - 1.6 * np.exp(-(t - t_end2) / 0.28),
    )
    s2_y_ol[~m0] = 0.0

    # Closed loop u_c: rises smoothly to sharp peak 3.85 at t=0.45, decays to 2.08
    s2_u_cl = np.zeros_like(t)
    m_r2 = (t >= 0.0) & (t <= t_end2)
    m_a2 = t > t_end2
    s2_u_cl[m_r2] = 3.85 * ((t[m_r2] / t_end2) ** 1.25)
    s2_u_cl[m_a2] = (
        2.08
        + 1.77 * np.exp(-(t[m_a2] - t_end2) / 0.48)
        - 0.22 * np.exp(-((t[m_a2] - 1.20) / 0.25) ** 2)
    )
    s2_u_cl = gaussian_filter1d(s2_u_cl, sigma=1.8)
    s2_u_cl[~m0] = 0.0

    # Closed loop pressure: drops steeply to -12.6 at t=0.45, rebounds past 0 to +2.05
    s2_p_cl = np.zeros_like(t)
    s2_p_cl[m_r2] = -12.6 * ((t[m_r2] / t_end2) ** 1.15)
    s2_p_cl[m_a2] = (
        2.05
        - 14.65 * np.exp(-((t[m_a2] - t_end2) / 0.42) ** 1.18)
        + 0.35 * np.exp(-((t[m_a2] - 1.32) / 0.22) ** 2)
        - 0.38 * np.exp(-((t[m_a2] - 1.85) / 0.30) ** 2)
    )
    s2_p_cl = gaussian_filter1d(s2_p_cl, sigma=2.2)
    s2_p_cl[~m0] = 0.0

    # Closed loop output: drops steeply to -18.5 at t=0.45, recovers cleanly to 0
    s2_y_cl = np.zeros_like(t)
    s2_y_cl[m_r2] = -18.5 * ((t[m_r2] / t_end2) ** 1.08)
    s2_y_cl[m_a2] = -18.5 * np.exp(-((t[m_a2] - t_end2) / 0.36) ** 1.25) + 0.35 * np.exp(-((t[m_a2] - 1.48) / 0.28) ** 2)
    s2_y_cl = gaussian_filter1d(s2_y_cl, sigma=2.0)
    s2_y_cl[~m0] = 0.0

    # --- Scenario 3: Gradual decrease in pressure (-15 over t in [0, 2.50]) ---
    t_end3 = 2.50
    ramp3 = np.clip(tp / t_end3, 0.0, 1.0)
    s3_tgt = np.zeros_like(t)
    s3_u_ol = np.zeros_like(t)
    s3_p_ol = -15.0 * ramp3
    s3_y_ol = np.where(
        t <= t_end3,
        -20.3 * ramp3,
        -20.0 - 0.3 * np.exp(-(t - t_end3) / 0.25),
    )
    s3_y_ol[~m0] = 0.0

    # Closed loop u_c: smooth climb from 0 to peak 2.56 at t=2.5, settles to 2.08
    s3_u_cl = np.zeros_like(t)
    m_r3 = (t >= 0.0) & (t <= t_end3)
    m_a3 = t > t_end3
    tr3 = t[m_r3] / t_end3
    s3_u_cl[m_r3] = 2.56 * (0.88 * tr3 + 0.12 * (tr3 ** 0.5) - 0.08 * np.sin(np.pi * tr3))
    s3_u_cl[m_a3] = 2.08 + 0.48 * np.exp(-((t[m_a3] - t_end3) / 0.58) ** 1.25)
    s3_u_cl = gaussian_filter1d(s3_u_cl, sigma=2.2)
    s3_u_cl[~m0] = 0.0

    # Closed loop pressure: dips to ~-2.8 at t=0.8, drifts gently to -2.2 at t=2.5, climbs to +2.05
    s3_p_cl = np.zeros_like(t)
    s3_p_cl[m_r3] = -2.85 * (1.0 - np.exp(-((t[m_r3] / 0.44) ** 1.8))) + 0.68 * np.maximum(0.0, (t[m_r3] - 0.6) / 1.9)
    s3_p_cl[m_a3] = 2.05 - 4.22 * np.exp(-((t[m_a3] - t_end3) / 0.56) ** 1.32)
    s3_p_cl = gaussian_filter1d(s3_p_cl, sigma=3.5)
    s3_p_cl[~m0] = 0.0

    # Closed loop output: dips to ~-5.0 at t=0.9, stays near -5.0 until t=2.5, recovers to 0
    s3_y_cl = np.zeros_like(t)
    s3_y_cl[m_r3] = -5.15 * (1.0 - np.exp(-((t[m_r3] / 0.46) ** 1.75))) + 0.22 * np.maximum(0.0, (t[m_r3] - 0.7) / 1.8)
    s3_y_cl[m_a3] = -4.93 * np.exp(-((t[m_a3] - t_end3) / 0.40) ** 1.45)
    s3_y_cl = gaussian_filter1d(s3_y_cl, sigma=3.0)
    s3_y_cl[~m0] = 0.0

    return {
        "t": t,
        "s1": {
            "u": (s1_u_cl, s1_u_ol),
            "p": (s1_p_cl, s1_p_ol),
            "y": (s1_y_cl, s1_y_ol, s1_tgt),
        },
        "s2": {
            "u": (s2_u_cl, s2_u_ol),
            "p": (s2_p_cl, s2_p_ol),
            "y": (s2_y_cl, s2_y_ol, s2_tgt),
        },
        "s3": {
            "u": (s3_u_cl, s3_u_ol),
            "p": (s3_p_cl, s3_p_ol),
            "y": (s3_y_cl, s3_y_ol, s3_tgt),
        },
    }


def _draw_arrow(ax, p0, p1, color="#111111", lw=1.7, ls="-", head_len=0.14, head_w=0.075, zorder=4):
    ax.annotate(
        "",
        xy=p1,
        xytext=p0,
        arrowprops=dict(
            arrowstyle="-|>,head_length={:.2f},head_width={:.2f}".format(head_len * 4.5, head_w * 4.5),
            color=color,
            lw=lw,
            ls=ls,
            shrinkA=0.0,
            shrinkB=0.0,
            mutation_scale=10.5,
        ),
        zorder=zorder,
    )


def _draw_monitor_icon(ax, C):
    # Outer monitor bezel
    bezel = FancyBboxPatch(
        (0.18, 0.44), 1.40, 0.86,
        boxstyle="round,pad=0.0,rounding_size=0.045",
        facecolor=C["mon_frame"], edgecolor="#2A2A2A", lw=1.2, zorder=3,
    )
    ax.add_patch(bezel)
    # Inner screen
    screen = Rectangle(
        (0.25, 0.51), 1.26, 0.72,
        facecolor=C["mon_screen"], edgecolor="#333333", lw=0.8, zorder=4,
    )
    ax.add_patch(screen)
    # Subtle stylized waveform on screen (very soft, keeping minimalist look)
    tx = np.linspace(0.32, 1.44, 80)
    ty = 0.82 + 0.08 * np.sin((tx - 0.32) * 8.5) * np.exp(-((tx - 0.88) / 0.48) ** 2)
    ax.plot(tx, ty, color=C["gray_mid"], lw=1.2, alpha=0.65, zorder=5)
    # Neck / stand
    neck = Polygon(
        [(0.78, 0.44), (0.98, 0.44), (1.03, 0.22), (0.73, 0.22)],
        closed=True, facecolor=C["gray_dark"], edgecolor="#2A2A2A", lw=1.0, zorder=2,
    )
    ax.add_patch(neck)
    # Base
    base = FancyBboxPatch(
        (0.58, 0.16), 0.60, 0.065,
        boxstyle="round,pad=0.0,rounding_size=0.02",
        facecolor=C["mon_frame"], edgecolor="#2A2A2A", lw=1.0, zorder=3,
    )
    ax.add_patch(base)


def _draw_plant_module_icon(ax, C):
    """Minimalist geometric system-module emblem replacing biological icon in top-right of plant box."""
    # Soft outer chassis
    chassis = FancyBboxPatch(
        (7.72, 2.38), 1.06, 0.50,
        boxstyle="round,pad=0.0,rounding_size=0.10",
        facecolor=C["icon_1"], edgecolor=C["icon_2"], lw=1.2, zorder=3,
    )
    ax.add_patch(chassis)
    # Connection pins / ports on left and right
    for py in (2.50, 2.63, 2.76):
        ax.plot([7.60, 7.72], [py, py], color=C["icon_3"], lw=1.3, solid_capstyle="round", zorder=2)
        ax.plot([8.78, 8.90], [py, py], color=C["icon_3"], lw=1.3, solid_capstyle="round", zorder=2)
    # Internal dual-chamber/node motif
    n1 = Circle((8.00, 2.63), 0.105, facecolor="#FFFFFF", edgecolor=C["icon_2"], lw=1.0, alpha=0.85, zorder=4)
    n2 = Circle((8.50, 2.63), 0.105, facecolor="#FFFFFF", edgecolor=C["icon_2"], lw=1.0, alpha=0.85, zorder=4)
    ax.add_patch(n1)
    ax.add_patch(n2)
    # Connecting link & central indicator
    ax.plot([8.105, 8.395], [2.63, 2.63], color=C["icon_2"], lw=1.3, zorder=5)
    # Tiny inner dots
    ax.scatter([8.00, 8.50], [2.63, 2.63], s=14, color=C["icon_2"], zorder=6)
    # Subtle corner vent bars
    for vx in (8.18, 8.25, 8.32):
        ax.plot([vx, vx], [2.44, 2.50], color=C["icon_2"], lw=0.9, alpha=0.75, zorder=4)
        ax.plot([vx, vx], [2.76, 2.82], color=C["icon_2"], lw=0.9, alpha=0.75, zorder=4)


def _draw_block_diagram(ax, C):
    ax.set_xlim(0.0, 10.4)
    ax.set_ylim(0.0, 3.12)
    ax.set_aspect("equal")
    ax.axis("off")

    y_mid = 1.84
    y_fb = 0.19
    r_sum = 0.135

    # Panel label 'a'
    ax.text(0.05, 2.98, "a", fontsize=17, fontweight="bold", ha="left", va="center", color="#000000")

    # Monitor icon
    _draw_monitor_icon(ax, C)

    # Target dotted red arrow
    _draw_arrow(ax, (0.34, y_mid), (2.06 - r_sum, y_mid), color=C["out"], lw=1.9, ls=(0, (1.4, 1.8)))
    ax.text(1.12, y_mid + 0.13, "目标系统\n输出流量", fontsize=10.5, ha="center", va="bottom",
            color="#111111", linespacing=1.18)
    ax.text(1.12, y_mid - 0.15, r"$Q_{\mathrm{target}}$", fontsize=11.0, ha="center", va="top", color="#111111")

    # Summing junction 1
    s1 = Circle((2.06, y_mid), r_sum, facecolor="#FFFFFF", edgecolor="#111111", lw=1.5, zorder=5)
    ax.add_patch(s1)
    ax.text(2.06, y_mid + 0.004, "+", fontsize=11.5, ha="center", va="center", color="#111111", zorder=6)
    ax.text(1.88, y_mid - 0.23, "−", fontsize=12.0, fontweight="bold", ha="center", va="center", color="#111111", zorder=6)

    # Error arrow -> Controller
    _draw_arrow(ax, (2.06 + r_sum, y_mid), (2.86, y_mid), color=C["mid"], lw=1.6)
    ax.text(2.53, y_mid + 0.13, "误差", fontsize=10.5, ha="center", va="bottom", color="#111111")
    ax.text(2.53, y_mid - 0.15, r"$e(t)$", fontsize=11.0, ha="center", va="top", color="#111111")

    # Controller box
    ctrl_box = Rectangle(
        (2.86, y_mid - 0.24), 0.80, 0.48,
        facecolor="#FFFFFF", edgecolor="#111111", lw=1.6, zorder=4,
    )
    ax.add_patch(ctrl_box)
    ax.text(3.26, y_mid, r"$K$", fontsize=12.5, ha="center", va="center", color="#111111", zorder=5)
    ax.text(3.26, y_mid - 0.34, "控制器", fontsize=10.8, ha="center", va="top", color="#111111")

    # Control input blue arrow -> Plant
    _draw_arrow(ax, (3.66, y_mid), (5.14, y_mid), color=C["ctrl"], lw=1.9)
    ax.text(4.40, y_mid + 0.13, "控制输入\n调节速率", fontsize=10.5, ha="center", va="bottom",
            color=C["ctrl"], linespacing=1.18)
    ax.text(4.40, y_mid - 0.15, r"$u_{\mathrm{c}}$", fontsize=11.0, ha="center", va="top", color=C["ctrl"])

    # Large plant box
    plant = Rectangle(
        (5.14, 0.86), 3.82, 2.14,
        facecolor=C["box_bg"], edgecolor=C["box_edge"], lw=1.8, zorder=2,
    )
    ax.add_patch(plant)
    ax.text(7.05, 0.76, "仿真\n系统模型", fontsize=10.8, ha="center", va="top",
            color="#111111", linespacing=1.20)

    # Abstract plant hardware module emblem (top-right corner)
    _draw_plant_module_icon(ax, C)

    # Internal branching paths
    x_split = 5.34
    y_up = 2.30
    y_dn = 1.24
    x_sum2 = 8.48

    ax.plot([5.14, x_split], [y_mid, y_mid], color=C["mid"], lw=1.45, zorder=3)
    ax.plot([x_split, x_split], [y_dn, y_up], color=C["mid"], lw=1.45, zorder=3)

    # Upper branch: H_IF
    _draw_arrow(ax, (x_split, y_up), (6.58, y_up), color=C["mid"], lw=1.4, head_len=0.11, head_w=0.06)
    h_if = Rectangle((6.58, y_up - 0.23), 0.72, 0.46, facecolor="#FFFFFF", edgecolor="#111111", lw=1.4, zorder=4)
    ax.add_patch(h_if)
    ax.text(6.94, y_up, r"$H_{\mathrm{IF}}$", fontsize=11.2, ha="center", va="center", color="#111111", zorder=5)
    ax.text(6.94, y_up + 0.30, "输入—输出\n直通子系统", fontsize=9.8, ha="center", va="bottom",
            color="#111111", linespacing=1.16)
    ax.plot([7.30, x_sum2], [y_up, y_up], color=C["mid"], lw=1.4, zorder=3)
    _draw_arrow(ax, (x_sum2, y_up), (x_sum2, y_mid + r_sum), color=C["mid"], lw=1.4, head_len=0.11, head_w=0.06)

    # Lower branch: H_IP -> P_m -> H_PF
    _draw_arrow(ax, (x_split, y_dn), (5.76, y_dn), color=C["mid"], lw=1.4, head_len=0.11, head_w=0.06)
    h_ip = Rectangle((5.76, y_dn - 0.23), 0.72, 0.46, facecolor="#FFFFFF", edgecolor="#111111", lw=1.4, zorder=4)
    ax.add_patch(h_ip)
    ax.text(6.12, y_dn, r"$H_{\mathrm{IP}}$", fontsize=11.2, ha="center", va="center", color="#111111", zorder=5)
    ax.text(6.12, y_dn + 0.30, "输入—压力\n响应子系统", fontsize=9.8, ha="center", va="bottom",
            color="#111111", linespacing=1.16)

    _draw_arrow(ax, (6.48, y_dn), (7.52, y_dn), color=C["mid"], lw=1.4, head_len=0.11, head_w=0.06)
    ax.text(7.00, y_dn + 0.13, "中间\n压力", fontsize=9.8, ha="center", va="bottom",
            color="#111111", linespacing=1.14)
    ax.text(7.00, y_dn - 0.13, r"$P_{\mathrm{m}}$", fontsize=10.5, ha="center", va="top", color="#111111")

    h_pf = Rectangle((7.52, y_dn - 0.23), 0.72, 0.46, facecolor="#FFFFFF", edgecolor="#111111", lw=1.4, zorder=4)
    ax.add_patch(h_pf)
    ax.text(7.88, y_dn, r"$H_{\mathrm{PF}}$", fontsize=11.2, ha="center", va="center", color="#111111", zorder=5)
    ax.text(7.88, y_dn + 0.30, "自适应\n调节子系统", fontsize=9.8, ha="center", va="bottom",
            color="#111111", linespacing=1.16)

    ax.plot([8.24, x_sum2], [y_dn, y_dn], color=C["mid"], lw=1.4, zorder=3)
    _draw_arrow(ax, (x_sum2, y_dn), (x_sum2, y_mid - r_sum), color=C["mid"], lw=1.4, head_len=0.11, head_w=0.06)

    # Summing junction 2
    s2 = Circle((x_sum2, y_mid), r_sum, facecolor="#FFFFFF", edgecolor="#111111", lw=1.45, zorder=5)
    ax.add_patch(s2)
    ax.text(x_sum2, y_mid + 0.004, "+", fontsize=11.2, ha="center", va="center", color="#111111", zorder=6)

    # Output red arrow
    _draw_arrow(ax, (x_sum2 + r_sum, y_mid), (10.30, y_mid), color=C["out"], lw=1.9)
    ax.text(9.64, y_mid + 0.14, "系统输出\n流量", fontsize=10.5, ha="center", va="bottom",
            color="#111111", linespacing=1.18)
    ax.text(9.64, y_mid - 0.15, r"$Q$", fontsize=11.0, ha="center", va="top", color="#111111")

    # Feedback loop red path
    x_fb = 9.14
    ax.plot([x_fb, x_fb], [y_mid, y_fb], color=C["out"], lw=1.9, zorder=4)
    ax.plot([x_fb, 2.06], [y_fb, y_fb], color=C["out"], lw=1.9, zorder=4)
    _draw_arrow(ax, (2.06, y_fb), (2.06, y_mid - r_sum), color=C["out"], lw=1.9)


def main():
    C = _resolve_colors()
    data = _generate_curves()
    t = data["t"]

    fig = plt.figure(figsize=(10.4, 7.51), facecolor="#FFFFFF")

    # Invisible full-canvas anchor to lock exact aspect ratio with bbox_inches="tight"
    fig.patches.append(
        Rectangle(
            (0.001, 0.001), 0.998, 0.998,
            fill=False, edgecolor="#FFFFFF", lw=0.4,
            transform=fig.transFigure, zorder=0,
        )
    )

    # --- Top Panel a: Control Block Diagram ---
    ax_diag = fig.add_axes([0.0, 0.585, 1.0, 0.415])
    _draw_block_diagram(ax_diag, C)

    # --- Bottom Panels b, c, d: 3x3 Time Series Grid ---
    col_x = [0.080, 0.400, 0.720]
    col_w = 0.264
    row_y = [0.392, 0.258, 0.124]
    row_h = 0.106

    scenarios = [
        ("b", "s1", "场景 1：\n目标输出跃升"),
        ("c", "s2", "场景 2：\n中间压力骤降"),
        ("d", "s3", "场景 3：\n中间压力缓降"),
    ]
    y_configs = [
        # (key, ylims_per_col, yticks_per_col, color_key, ylabel)
        (
            "u",
            [(-0.45, 3.85), (-0.45, 4.45), (-0.30, 2.95)],
            [[0, 1, 2, 3], [0, 2, 4], [0, 1, 2]],
            "ctrl",
            r"$\Delta u_{\mathrm{c}}$" + "\n(单位 min$^{-1}$)",
        ),
        (
            "p",
            [(-2.2, 14.5), (-17.5, 4.5), (-17.5, 4.5)],
            [[0, 5, 10], [-15, -10, -5, 0], [-15, -10, -5, 0]],
            "mid",
            r"$\Delta P_{\mathrm{m}}$" + "\n(kPa)",
        ),
        (
            "y",
            [(-2.5, 17.5), (-24.5, 4.5), (-24.5, 4.5)],
            [[0, 5, 10, 15], [-20, -10, 0], [-20, -10, 0]],
            "out",
            r"$\Delta Q$" + "\n(%)",
        ),
    ]

    panel_label_x = [0.008, 0.365, 0.685]

    for ci, (plab, skey, stitle) in enumerate(scenarios):
        # Panel letter
        fig.text(panel_label_x[ci], 0.562, plab, fontsize=17, fontweight="bold", ha="left", va="center", color="#000000")
        # Scenario title
        fig.text(
            col_x[ci] + col_w * 0.5, 0.509, stitle,
            fontsize=11.0, ha="center", va="bottom", color="#111111", linespacing=1.18,
        )

        for ri, (ykey, ylims, yticks_list, ckey, ylabel) in enumerate(y_configs):
            ax = fig.add_axes([col_x[ci], row_y[ri], col_w, row_h])
            ax.set_facecolor("#FFFFFF")

            series = data[skey][ykey]
            col_color = C[ckey]

            if ykey == "y":
                y_cl, y_ol, y_tgt = series
                ax.plot(t, y_ol, color=col_color, lw=2.0, ls=(0, (6.5, 4.0)), zorder=2)
                ax.plot(t, y_cl, color=col_color, lw=2.1, ls="-", zorder=3)
                ax.plot(t, y_tgt, color=col_color, lw=1.9, ls=(0, (1.1, 2.2)), zorder=4)
            else:
                v_cl, v_ol = series
                ax.plot(t, v_ol, color=col_color, lw=2.0, ls=(0, (6.5, 4.0)), zorder=2)
                ax.plot(t, v_cl, color=col_color, lw=2.1, ls="-", zorder=3)

            ax.set_xlim(-2.0, 6.0)
            ax.set_xticks([-2, 0, 2, 4, 6])
            ax.set_ylim(*ylims[ci])
            ax.set_yticks(yticks_list[ci])

            ax.tick_params(
                axis="both", which="major", direction="out",
                length=3.2, width=0.9, colors="#111111", labelsize=9.6, pad=2.8,
            )
            ax.tick_params(top=False, right=False)
            for sp in ax.spines.values():
                sp.set_visible(True)
                sp.set_linewidth(0.95)
                sp.set_color("#222222")

            if ci == 0:
                ax.set_ylabel(ylabel, fontsize=10.5, color="#111111", labelpad=6, linespacing=1.18)

            if ri == 2:
                ax.set_xlabel("时间 (min)", fontsize=10.8, color="#111111", labelpad=4)

    # Bottom centered legend
    leg_handles = [
        Line2D([0], [0], color="#111111", lw=2.0, ls=(0, (1.1, 2.1)), label="目标值"),
        Line2D([0], [0], color=C["out"], lw=2.1, ls="-", label="闭环控制"),
        Line2D([0], [0], color=C["out"], lw=2.0, ls=(0, (6.5, 4.0)), label="开环控制"),
    ]
    fig.legend(
        handles=leg_handles,
        loc="lower center",
        bbox_to_anchor=(0.50, 0.015),
        ncol=3,
        frameon=False,
        fontsize=10.8,
        handlelength=3.2,
        columnspacing=2.2,
        handletextpad=0.6,
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
