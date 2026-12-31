# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.patches import (
    Circle,
    Ellipse,
    FancyArrowPatch,
    FancyBboxPatch,
    Polygon,
    Rectangle,
)
import numpy as np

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


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        while len(pal) < 8:
            pal = list(pal) + list(pal)
        c = {
            "a_in": "#7E8285",
            "a_hi": pal[2],
            "a_lo": pal[0],
            "a_thr": pal[3],
            "b_in": pal[2],
            "b_l1_box": pal[2],
            "b_l1_node": pal[2],
            "b_l2_box": pal[4],
            "b_l2_node": pal[4],
            "b_l3_box": pal[0],
            "b_l3_node": pal[1],
            "b_out": pal[3],
            "icon_body": pal[5],
            "icon_port": pal[3],
            "c_hi": pal[0],
            "c_lo": pal[3],
            "hist": pal[0],
            "venn_outer": pal[2],
            "venn_inner": pal[3],
            "bolt": pal[3],
            "recolor": True,
        }
        seq_stops = ["#1F1A36", pal[0], pal[1], pal[2], pal[5], pal[3]]
        div_stops = [pal[0], "#FFFFFF", pal[3]]
    else:
        c = {
            "a_in": "#8F9294",
            "a_hi": "#5CB058",
            "a_lo": "#6E6BB8",
            "a_thr": "#D64541",
            "b_in": "#169B71",
            "b_l1_box": "#169B71",
            "b_l1_node": "#149870",
            "b_l2_box": "#C26DB0",
            "b_l2_node": "#C56CB2",
            "b_l3_box": "#46A7DC",
            "b_l3_node": "#4DAFE2",
            "b_out": "#F29D38",
            "icon_body": "#E9B949",
            "icon_port": "#D93A34",
            "c_hi": "#111111",
            "c_lo": "#111111",
            "hist": "#111111",
            "venn_outer": "#88CFA6",
            "venn_inner": "#C46C5F",
            "bolt": "#E52421",
            "recolor": False,
        }
        seq_stops = [
            "#35224A",
            "#3E3B8C",
            "#4F63AA",
            "#53AFBF",
            "#B2C74F",
            "#EAB43B",
            "#DE6035",
            "#991922",
        ]
        div_stops = [
            "#4B5AA3",
            "#828FC4",
            "#C5CAE6",
            "#FFFFFF",
            "#F6B4B0",
            "#E33E33",
            "#99161B",
        ]

    if cmap_env:
        seq_cmap = plt.get_cmap(cmap_env)
        div_cmap = plt.get_cmap(cmap_env)
    else:
        seq_cmap = LinearSegmentedColormap.from_list("d00647_seq", seq_stops, N=256)
        div_cmap = LinearSegmentedColormap.from_list("d00647_div", div_stops, N=256)

    return c, seq_cmap, div_cmap


def _draw_sensor_icon(ax, cx, cy, size, body_color, port_color, active=False, lw=0.85):
    """Minimal geometric dual-port sensor/actuator unit icon (domain-desensitized)."""
    s = size
    # Top antenna whiskers
    ax.plot([cx - 0.18 * s, cx - 0.36 * s], [cy + 0.42 * s, cy + 0.72 * s], color="#1A1A1A", lw=lw)
    ax.plot([cx + 0.18 * s, cx + 0.36 * s], [cy + 0.42 * s, cy + 0.72 * s], color="#1A1A1A", lw=lw)
    ax.plot([cx - 0.36 * s, cx - 0.56 * s], [cy + 0.72 * s, cy + 0.58 * s], color="#1A1A1A", lw=lw * 0.85)
    ax.plot([cx + 0.36 * s, cx + 0.56 * s], [cy + 0.72 * s, cy + 0.58 * s], color="#1A1A1A", lw=lw * 0.85)

    # Side receptor modules
    left_port = Ellipse((cx - 0.43 * s, cy + 0.04 * s), 0.30 * s, 0.52 * s, facecolor=port_color, edgecolor="#1A1A1A", lw=lw, zorder=3)
    right_port = Ellipse((cx + 0.43 * s, cy + 0.04 * s), 0.30 * s, 0.52 * s, facecolor=port_color, edgecolor="#1A1A1A", lw=lw, zorder=3)
    ax.add_patch(left_port)
    ax.add_patch(right_port)

    # Signal ticks inside side ports
    for dy in (-0.12, 0.04, 0.20):
        ax.plot([cx - 0.52 * s, cx - 0.34 * s], [cy + dy * s, cy + dy * s], color="#1A1A1A", lw=lw * 0.45, alpha=0.55, zorder=4)
        ax.plot([cx + 0.34 * s, cx + 0.52 * s], [cy + dy * s, cy + dy * s], color="#1A1A1A", lw=lw * 0.45, alpha=0.55, zorder=4)

    # Main chassis
    chassis = FancyBboxPatch(
        (cx - 0.33 * s, cy - 0.38 * s),
        0.66 * s,
        0.82 * s,
        boxstyle=f"round,pad=0.02,rounding_size={0.18 * s}",
        facecolor=body_color,
        edgecolor="#1A1A1A",
        lw=lw,
        zorder=4,
    )
    ax.add_patch(chassis)

    # Central indicator bar & nodes
    ax.plot([cx - 0.16 * s, cx + 0.16 * s], [cy + 0.15 * s, cy + 0.15 * s], color="#1A1A1A", lw=lw * 0.9, zorder=5)
    for ox in (-0.10, 0.0, 0.10):
        ax.add_patch(Circle((cx + ox * s, cy + 0.26 * s), 0.032 * s, facecolor="#1A1A1A", zorder=5))

    # Bottom terminal probe
    probe_h = 0.42 * s if active else 0.28 * s
    probe = FancyBboxPatch(
        (cx - 0.11 * s, cy - 0.38 * s - probe_h),
        0.22 * s,
        probe_h,
        boxstyle=f"round,pad=0.0,rounding_size={0.05 * s}",
        facecolor="#E5D8B0" if not active else body_color,
        edgecolor="#1A1A1A",
        lw=lw * 0.9,
        zorder=3,
    )
    ax.add_patch(probe)
    if active:
        ax.plot([cx - 0.07 * s, cx + 0.07 * s], [cy - 0.62 * s, cy - 0.62 * s], color="#1A1A1A", lw=lw * 0.85, zorder=4)
        ax.add_patch(Circle((cx, cy - 0.78 * s), 0.07 * s, facecolor=port_color, edgecolor="#1A1A1A", lw=lw * 0.7, zorder=4))


def _draw_monitor_icon(ax, cx, cy, s, body_col="#DCDDE0", edge_col="#A8AAAC"):
    # Screen outer
    ax.add_patch(FancyBboxPatch((cx - 0.42 * s, cy - 0.18 * s), 0.84 * s, 0.62 * s,
                                boxstyle=f"round,pad=0.0,rounding_size={0.04 * s}",
                                facecolor="#F4F5F6", edgecolor=edge_col, lw=1.0, zorder=2))
    # Screen inner
    ax.add_patch(Rectangle((cx - 0.35 * s, cy - 0.11 * s), 0.70 * s, 0.48 * s,
                           facecolor="#E4E6E8", edgecolor=edge_col, lw=0.6, zorder=3))
    # Stand
    ax.add_patch(Rectangle((cx - 0.12 * s, cy - 0.30 * s), 0.24 * s, 0.12 * s,
                           facecolor=body_col, edgecolor=edge_col, lw=0.8, zorder=2))
    # Base
    ax.add_patch(Polygon([
        (cx - 0.38 * s, cy - 0.44 * s),
        (cx + 0.38 * s, cy - 0.44 * s),
        (cx + 0.28 * s, cy - 0.30 * s),
        (cx - 0.28 * s, cy - 0.30 * s),
    ], closed=True, facecolor=body_col, edgecolor=edge_col, lw=0.8, zorder=2))
    # Keyboard bars
    for k in range(3):
        yy = cy - (0.34 + k * 0.04) * s
        ax.plot([cx - (0.24 + k * 0.03) * s, cx + (0.24 + k * 0.03) * s], [yy, yy],
                color="#B8BABC", lw=0.65, zorder=3)


def _draw_bolt(ax, x, y, s, color):
    pts = [
        (x - 0.18 * s, y + 0.42 * s),
        (x + 0.12 * s, y + 0.42 * s),
        (x + 0.00 * s, y + 0.10 * s),
        (x + 0.22 * s, y + 0.10 * s),
        (x - 0.02 * s, y - 0.36 * s),
        (x + 0.04 * s, y - 0.06 * s),
        (x - 0.18 * s, y - 0.06 * s),
    ]
    ax.add_patch(Polygon(pts, closed=True, facecolor=color, edgecolor="none", zorder=6))


def _panel_a(fig, colors):
    # Left toy schematic
    ax_s = fig.add_axes([0.015, 0.840, 0.125, 0.125])
    ax_s.set_xlim(0, 1.0)
    ax_s.set_ylim(0, 1.0)
    ax_s.axis("off")

    c_in = Circle((0.18, 0.50), 0.155, facecolor=colors["a_in"], edgecolor="#1A1A1A", lw=1.0, zorder=3)
    c_hi = Circle((0.77, 0.78), 0.155, facecolor=colors["a_hi"], edgecolor="#1A1A1A", lw=1.0, zorder=3)
    c_lo = Circle((0.77, 0.22), 0.155, facecolor=colors["a_lo"], edgecolor="#1A1A1A", lw=1.0, zorder=3)
    for patch in (c_in, c_hi, c_lo):
        ax_s.add_patch(patch)

    ax_s.annotate(
        "", xy=(0.60, 0.72), xytext=(0.34, 0.56),
        arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=1.25, mutation_scale=11, shrinkA=0, shrinkB=0),
    )
    ax_s.annotate(
        "", xy=(0.60, 0.28), xytext=(0.34, 0.44),
        arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=1.25, mutation_scale=11, shrinkA=0, shrinkB=0),
    )
    ax_s.text(0.45, 0.71, "80", fontsize=8.5, ha="center", va="center", color="#1A1A1A")
    ax_s.text(0.45, 0.29, "40", fontsize=8.5, ha="center", va="center", color="#1A1A1A")

    # Right response trace
    ax = fig.add_axes([0.165, 0.840, 0.182, 0.125])
    dt = 0.2
    t = np.arange(0, 255, dt)
    pulse_times = [50.0, 150.0, 165.0, 180.0]

    def sim_lif(weight, thr=1.0):
        v = np.zeros_like(t)
        s = 0.0
        tau_m = 20.0
        tau_s = 3.5
        refrac = 0
        for i in range(1, len(t)):
            for pt in pulse_times:
                if abs(t[i] - pt) < dt * 0.5:
                    s += weight * 0.0112
            if refrac > 0:
                v[i] = 0.0
                s *= np.exp(-dt / tau_s)
                refrac -= 1
                continue
            ds = -s / tau_s
            dv = (-v[i - 1] + 2.6 * s) / tau_m
            s += ds * dt
            v[i] = max(0.0, v[i - 1] + dv * dt)
            if v[i] >= thr:
                v[i] = thr
                refrac = int(1.0 / dt)
        return v

    # Calibrated weights so green hits threshold on 3rd & 4th pulse and purple stays subthreshold
    def sim_trace(amp, thr=1.0):
        v = np.zeros_like(t)
        s = 0.0
        tau_m = 20.0
        tau_s = 3.2
        ref = 0
        for i in range(1, len(t)):
            for pt in pulse_times:
                if abs(t[i] - pt) < dt * 0.5:
                    s += amp
            if ref > 0:
                v[i] = 0.0
                s = 0.0
                ref -= 1
                continue
            s_next = s * np.exp(-dt / tau_s)
            v_next = v[i - 1] * np.exp(-dt / tau_m) + s * 0.24
            s = s_next
            if v_next >= thr:
                v[i] = thr
                ref = 3
            else:
                v[i] = v_next
        return v

    v_hi = sim_trace(0.285, thr=1.0)
    v_lo = sim_trace(0.145, thr=1.0)

    ax.axhline(1.0, color=colors["a_thr"], ls="--", lw=0.95, zorder=2)
    ax.plot(t, v_hi, color=colors["a_hi"], lw=1.0, zorder=3)
    ax.plot(t, v_lo, color=colors["a_lo"], lw=1.0, zorder=3)
    ax.text(2, 1.045, "触发阈值", fontsize=7.8, color="#1A1A1A", ha="left", va="bottom")

    ax.set_xlim(-5, 255)
    ax.set_ylim(-0.08, 1.15)
    ax.set_xticks([0, 50, 100, 150, 200, 250])
    ax.set_xticklabels(["0", "50", "100", "150", "200", "250"], fontsize=7.5)
    ax.set_yticks([])
    ax.set_xlabel("时间 (ms)", fontsize=8.2, labelpad=15)
    ax.set_ylabel("状态响应幅值", fontsize=8.2, labelpad=5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.tick_params(axis="x", length=2.8, width=0.8, pad=2.5)

    # Small input impulse arrows beneath x-axis tick labels
    for pt in pulse_times:
        ax.annotate(
            "", xy=(pt, -0.175), xytext=(pt, -0.27),
            xycoords=("data", "axes fraction"), textcoords=("data", "axes fraction"),
            arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=0.95, mutation_scale=7.5),
            annotation_clip=False,
        )


def _panel_b(fig, colors):
    ax = fig.add_axes([0.398, 0.785, 0.592, 0.198])
    ax.set_xlim(0, 10.0)
    ax.set_ylim(0, 3.55)
    ax.axis("off")

    ax.text(5.05, 3.30, "分层触发网络", fontsize=9.0, ha="center", va="center", color="#1A1A1A")

    # Left sensor icon & input signal oval
    _draw_sensor_icon(ax, 0.90, 1.82, 0.55, colors["icon_body"], colors["icon_port"], active=False, lw=0.85)
    in_oval = Ellipse((0.56, 0.62), 0.94, 0.86, facecolor=colors["b_in"], edgecolor="#1A1A1A", lw=1.0, zorder=3)
    ax.add_patch(in_oval)
    ax.text(0.56, 0.62, "单侧输入\n信号", fontsize=7.6, color="#FFFFFF", ha="center", va="center", zorder=4)

    ax.annotate("", xy=(1.94, 1.82), xytext=(1.36, 1.82),
                arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=1.15, mutation_scale=10))

    # Layer bounding boxes
    boxes = [
        (2.00, 0.22, 2.02, 2.48, colors["b_l1_box"], "二阶节点层"),
        (4.24, 0.28, 1.72, 2.34, colors["b_l2_box"], "三阶节点层"),
        (6.28, 0.82, 1.38, 1.80, colors["b_l3_box"], "前驱控制层"),
    ]
    for bx, by, bw, bh, bc, title in boxes:
        ax.add_patch(FancyBboxPatch(
            (bx, by), bw, bh,
            boxstyle="round,pad=0.0,rounding_size=0.14",
            facecolor="none", edgecolor=bc, lw=2.3, zorder=1,
        ))
        ax.text(bx + bw / 2, by + bh + 0.14, title, fontsize=8.0, color="#1A1A1A", ha="center", va="bottom")

    # Nodes
    nodes = {
        # Second-order (6)
        "S1": (2.28, 2.42, colors["b_l1_node"], "S1", (0.18, 0.0)),
        "S2": (2.28, 1.76, colors["b_l1_node"], "S2", (0.18, 0.0)),
        "S3": (2.28, 0.92, colors["b_l1_node"], "S3", (0.18, 0.0)),
        "S4": (3.25, 2.02, colors["b_l1_node"], "S4", (0.18, 0.0)),
        "S5": (3.25, 1.28, colors["b_l1_node"], "S5", (0.18, 0.0)),
        "S6": (3.25, 0.54, colors["b_l1_node"], "S6", (0.18, 0.0)),
        # Third-order (4)
        "T1": (4.54, 2.26, colors["b_l2_node"], "T1", (0.19, 0.0)),
        "T2": (4.54, 1.36, colors["b_l2_node"], "T2", (0.19, -0.02)),
        "T3": (4.54, 0.68, colors["b_l2_node"], "T3", (0.19, 0.0)),
        "T4": (5.20, 1.02, colors["b_l2_node"], "T4", (0.18, -0.10)),
        # Premotor (3)
        "P1": (6.62, 2.28, colors["b_l3_node"], "P1", (0.20, 0.0)),
        "P2": (6.62, 1.70, colors["b_l3_node"], "P2", (0.20, 0.0)),
        "P3": (6.62, 1.12, colors["b_l3_node"], "P3", (0.20, 0.0)),
        # Output node
        "M9": (8.34, 1.78, colors["b_out"], "输出节点 M9", (0.0, -0.32)),
    }

    # Edges (src, dst, lw)
    edges = [
        ("S1", "S4", 0.7), ("S1", "T1", 0.6), ("S1", "S5", 0.5),
        ("S2", "S4", 1.1), ("S2", "S5", 0.9), ("S2", "S6", 0.6), ("S2", "T1", 0.5),
        ("S3", "S4", 0.6), ("S3", "S5", 0.8), ("S3", "S6", 1.0), ("S3", "T2", 0.6),
        ("S4", "T1", 1.1), ("S4", "T2", 0.7), ("S4", "P1", 0.9), ("S4", "P2", 0.6),
        ("S5", "T1", 0.7), ("S5", "T2", 0.9), ("S5", "T4", 0.8), ("S5", "P1", 0.55), ("S5", "P3", 0.55),
        ("S6", "T2", 0.8), ("S6", "T3", 0.9), ("S6", "T4", 0.75), ("S6", "P2", 0.5),
        ("T1", "P1", 1.15), ("T1", "P2", 0.75), ("T1", "P3", 0.65),
        ("T2", "T4", 0.8), ("T2", "P1", 0.65), ("T2", "P2", 0.85), ("T2", "P3", 0.65),
        ("T3", "T4", 0.75), ("T3", "P2", 0.6), ("T3", "P3", 0.85),
        ("T4", "P1", 0.75), ("T4", "P2", 0.7), ("T4", "P3", 0.7),
        ("P1", "M9", 1.35), ("P2", "M9", 1.05), ("P3", "M9", 0.85),
    ]
    for src, dst, lw in edges:
        x1, y1 = nodes[src][0], nodes[src][1]
        x2, y2 = nodes[dst][0], nodes[dst][1]
        ax.add_patch(FancyArrowPatch(
            (x1, y1), (x2, y2),
            arrowstyle="-|>", mutation_scale=7.5,
            shrinkA=6.2, shrinkB=6.8,
            color="#B5B7BA", lw=lw, zorder=2,
        ))

    for key, (nx, ny, ncol, label, (dx, dy)) in nodes.items():
        rad = 0.125
        ax.add_patch(Circle((nx, ny), rad, facecolor=ncol, edgecolor="#1A1A1A", lw=0.95, zorder=4))
        ha = "center" if key == "M9" else "left"
        va = "top" if key == "M9" else "center"
        fs = 7.8 if key == "M9" else 7.4
        bbox = dict(facecolor="#FFFFFF", edgecolor="none", pad=0.55, alpha=0.88) if key != "M9" else None
        ax.text(nx + dx, ny + dy, label, fontsize=fs, color="#1A1A1A", ha=ha, va=va, bbox=bbox, zorder=5)

    # Output arrow to actuator icon
    ax.annotate("", xy=(8.98, 1.78), xytext=(8.52, 1.78),
                arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=1.15, mutation_scale=10))
    _draw_sensor_icon(ax, 9.48, 1.84, 0.55, colors["icon_body"], colors["icon_port"], active=True, lw=0.85)


def _panel_c(fig, colors):
    ax = fig.add_axes([0.068, 0.478, 0.238, 0.220])
    x = np.array([0, 20, 40, 60, 80, 100, 120, 140, 160, 180], dtype=float)
    y_ipsi = np.array([0.0, 0.0, 0.8, 25.0, 39.2, 45.8, 51.8, 55.6, 59.8, 62.0])
    y_contra = np.array([0.0, 0.0, 1.1, 28.5, 51.5, 62.8, 73.5, 81.2, 86.5, 91.0])
    e_ipsi = np.array([0.0, 0.0, 0.5, 3.2, 4.0, 4.2, 4.3, 4.4, 4.5, 3.6])
    e_contra = np.array([0.0, 0.0, 0.6, 3.5, 5.2, 4.6, 4.0, 3.8, 4.4, 3.8])

    ax.errorbar(
        x, y_ipsi, yerr=e_ipsi, fmt="-o", color=colors["c_hi"],
        markersize=5.0, lw=1.0, capsize=3.0, capthick=0.85, elinewidth=0.8,
        label="同侧通道 M9", zorder=3,
    )
    ax.errorbar(
        x, y_contra, yerr=e_contra, fmt="-s", color=colors["c_lo"],
        markersize=4.6, lw=1.0, capsize=3.0, capthick=0.85, elinewidth=0.8,
        label="对侧通道 M9", zorder=4,
    )

    p_annots = [
        (23, 6.2, r"$P = 0.14$"),
        (33, 33.8, r"$P = 3.6 \times 10^{-11}$"),
        (49, 55.5, r"$P = 3.4 \times 10^{-17}$"),
        (68, 69.5, r"$P = 1.2 \times 10^{-16}$"),
        (85, 79.0, r"$P = 1.7 \times 10^{-17}$"),
        (106, 87.5, r"$P = 1.7 \times 10^{-17}$"),
        (128, 95.5, r"$P = 1.7 \times 10^{-17}$"),
        (158, 102.5, r"$P = 1.7 \times 10^{-17}$"),
    ]
    for px, py, txt in p_annots:
        ax.text(px, py, txt, fontsize=6.5, color="#1A1A1A", ha="center", va="bottom")

    ax.set_xlim(-6, 190)
    ax.set_ylim(-2, 114)
    ax.set_xticks([0, 50, 100, 150])
    ax.set_yticks([0, 50, 100])
    ax.set_xlabel("输入通道频率 (Hz)", fontsize=8.4, labelpad=4)
    ax.set_ylabel("预测输出频率 (Hz)", fontsize=8.4, labelpad=4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.tick_params(labelsize=7.8, length=2.8, width=0.8)
    ax.legend(loc="upper left", frameon=False, fontsize=7.6, handlelength=1.8, bbox_to_anchor=(0.0, 1.03))


def _mini_header_d(fig, colors):
    ax = fig.add_axes([0.382, 0.654, 0.228, 0.088])
    ax.set_xlim(0, 3.8)
    ax.set_ylim(0, 1.45)
    ax.axis("off")

    _draw_monitor_icon(ax, 0.45, 0.56, 0.68)
    _draw_bolt(ax, 0.88, 0.88, 0.62, colors["bolt"])

    ax.add_patch(Circle((1.44, 0.52), 0.34, facecolor=colors["b_in"], edgecolor="#1A1A1A", lw=0.85, zorder=3))
    ax.text(1.44, 0.52, "输入\n通道", fontsize=6.8, color="#FFFFFF", ha="center", va="center", zorder=4)

    ax.annotate("", xy=(2.28, 0.52), xytext=(1.86, 0.52),
                arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=1.05, mutation_scale=9))

    ax.add_patch(Rectangle((2.38, 0.20), 0.72, 0.66, facecolor="#888A8C", edgecolor="#1A1A1A", lw=0.85, zorder=3))
    ax.text(2.74, 0.53, "输入激活\n节点集", fontsize=6.3, color="#FFFFFF", ha="center", va="center", zorder=4)
    ax.text(2.74, 1.06, "预测全部节点", fontsize=7.8, color="#1A1A1A", ha="center", va="center")


def _mini_header_e(fig, colors):
    ax = fig.add_axes([0.708, 0.654, 0.228, 0.088])
    ax.set_xlim(0, 3.8)
    ax.set_ylim(0, 1.45)
    ax.axis("off")

    _draw_monitor_icon(ax, 0.50, 0.56, 0.68)
    _draw_bolt(ax, 0.96, 0.88, 0.62, colors["bolt"])

    ax.add_patch(Rectangle((1.22, 0.20), 0.68, 0.66, facecolor="#888A8C", edgecolor="#1A1A1A", lw=0.85, zorder=3))

    ax.annotate("", xy=(2.38, 0.52), xytext=(1.98, 0.52),
                arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=1.05, mutation_scale=9))

    _draw_sensor_icon(ax, 2.86, 0.56, 0.54, colors["icon_body"], colors["icon_port"], active=True, lw=0.75)
    ax.text(2.86, 1.15, "预测 M9 激活", fontsize=7.8, color="#1A1A1A", ha="center", va="center")


def _mini_header_f(fig, colors):
    ax = fig.add_axes([0.048, 0.312, 0.242, 0.092])
    ax.set_xlim(0, 4.1)
    ax.set_ylim(0, 1.50)
    ax.axis("off")

    _draw_monitor_icon(ax, 0.42, 0.58, 0.66)
    _draw_bolt(ax, 0.86, 0.90, 0.60, colors["bolt"])

    ax.add_patch(Circle((1.38, 0.54), 0.34, facecolor=colors["b_in"], edgecolor="#1A1A1A", lw=0.85, zorder=3))
    ax.text(1.38, 0.54, "输入\n通道", fontsize=6.6, color="#FFFFFF", ha="center", va="center", zorder=4)
    ax.text(1.88, 0.54, "+", fontsize=11.0, color="#1A1A1A", ha="center", va="center")

    # Silenced node box with red X
    ax.add_patch(Rectangle((2.06, 0.21), 0.68, 0.66, facecolor="#888A8C", edgecolor="#1A1A1A", lw=0.85, zorder=3))
    ax.plot([2.00, 2.80], [0.15, 0.93], color=colors["bolt"], lw=1.8, zorder=5)
    ax.plot([2.00, 2.80], [0.93, 0.15], color=colors["bolt"], lw=1.8, zorder=5)

    ax.annotate("", xy=(3.18, 0.54), xytext=(2.85, 0.54),
                arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=1.05, mutation_scale=9))

    _draw_sensor_icon(ax, 3.60, 0.58, 0.54, colors["icon_body"], colors["icon_port"], active=True, lw=0.75)
    ax.text(3.52, 1.18, "预测 M9 激活", fontsize=7.8, color="#1A1A1A", ha="center", va="center")


def _build_heatmap_data(rng):
    n_rows = 200
    n_in = 21

    # Panel d: 200 x 20 (10 to 200 Hz)
    x_d = np.linspace(10.0, 200.0, 20)
    mat_d = np.zeros((n_rows, len(x_d)))
    # Top 21 input channels: ramp smoothly from ~20 to ~180
    for i in range(n_in):
        gain = 0.88 + 0.14 * rng.uniform(-0.8, 0.8)
        mat_d[i, :] = np.clip(x_d * gain + rng.normal(0, 3.0, len(x_d)), 0, 185)
    # Remaining 179 responsive nodes sorted roughly by gain/threshold
    gains = np.exp(np.linspace(np.log(0.95), np.log(0.11), n_rows - n_in)) * rng.uniform(0.84, 1.16, n_rows - n_in)
    order = np.argsort(-gains)
    gains = gains[order]
    thresh = np.linspace(12.0, 62.0, n_rows - n_in) + rng.normal(0, 7.0, n_rows - n_in)
    thresh = np.clip(thresh, 8.0, 102.0)
    for k in range(n_rows - n_in):
        r = n_in + k
        vals = np.maximum(0.0, (x_d - thresh[k])) * gains[k] * 1.15
        band = rng.uniform(0.78, 1.24)
        mat_d[r, :] = np.clip(vals * band + rng.normal(0, 1.8, len(x_d)), 0, 182)
    mat_d[185:, :] *= 0.22

    # Panel e: 200 x 18 (25 to 200 Hz) - sparse active drivers
    x_e = np.linspace(25.0, 200.0, 18)
    mat_e = np.zeros((n_rows, len(x_e)))
    # Very slight background noise near zero
    mat_e += np.clip(rng.normal(1.2, 1.5, (n_rows, len(x_e))), 0, 6)
    # Select ~42 active rows (concentrated mildly in top/mid)
    active_rows = sorted(set(
        list(rng.choice(np.arange(0, 21), size=6, replace=False))
        + list(rng.choice(np.arange(21, 145), size=28, replace=False))
        + list(rng.choice(np.arange(145, 200), size=8, replace=False))
    ))
    for r in active_rows:
        strength = rng.choice([32, 52, 74, 98, 128, 165], p=[0.28, 0.22, 0.18, 0.14, 0.10, 0.08])
        t0 = rng.uniform(25.0, 115.0)
        ramp = np.clip((x_e - t0) / (200.0 - t0 + 1e-6), 0, 1) ** rng.uniform(0.7, 1.3)
        mat_e[r, :] = np.clip(strength * (0.20 + 0.80 * ramp), 0, 182)
    # Make a couple of prominent bright streaks like reference panel e
    for r_hi, amp in [(12, 155), (27, 140), (34, 168), (58, 175), (96, 132), (118, 158), (124, 112), (156, 98)]:
        mat_e[r_hi, :] = np.linspace(12, amp, len(x_e))

    # Panel f: 200 x 8 (50 to 120 Hz) - silencing ablation relative to 100%
    x_f = np.linspace(50.0, 120.0, 8)
    mat_f = np.full((n_rows, len(x_f)), 100.0)
    for r in range(n_rows):
        atten = np.exp(-r / 95.0)
        delta = rng.normal(0, 16.5 * atten + 3.0)
        slope = rng.normal(0, 7.0 * atten + 1.2)
        row_vals = 100.0 + delta + slope * np.linspace(-1, 1, len(x_f))
        mat_f[r, :] = np.clip(row_vals, 42, 265)
    # Strong sparse red/blue lines matching reference panel f
    red_rows = {6: 182, 11: 158, 22: 242, 31: 175, 42: 215, 67: 148, 84: 152, 95: 138}
    blue_rows = {17: 56, 29: 52, 38: 62, 47: 58, 54: 66, 72: 60, 88: 68, 112: 64, 130: 74, 146: 70}
    for r, val in red_rows.items():
        mat_f[r, :] = np.linspace(val * 0.85, val, len(x_f)) + rng.normal(0, 4, len(x_f))
    for r, val in blue_rows.items():
        mat_f[r, :] = np.linspace(val, val + 12, len(x_f)) + rng.normal(0, 3, len(x_f))
    mat_f = np.clip(mat_f, 40, 270)

    return mat_d, mat_e, mat_f


def _draw_top_bracket(ax, y_top=0, y_bot=20, label="输入\n通道"):
    # Vertical bracket in axes-y-trans blend to the left of the heatmap
    ax.plot([-0.025, -0.025], [y_top + 1, y_bot], color="#1A1A1A", lw=0.95,
            transform=ax.get_yaxis_transform(), clip_on=False)
    ax.text(-0.048, (y_top + y_bot) / 2.0, label, fontsize=7.2, color="#1A1A1A",
            ha="right", va="center", transform=ax.get_yaxis_transform(), clip_on=False)


def _panel_d(fig, mat_d, seq_cmap, colors):
    _mini_header_d(fig, colors)
    ax = fig.add_axes([0.408, 0.440, 0.175, 0.208])
    im = ax.imshow(mat_d, aspect="auto", cmap=seq_cmap, vmin=0, vmax=185, interpolation="nearest")
    ax.set_yticks([199])
    ax.set_yticklabels(["200"], fontsize=7.5)
    ax.set_xticks([0, 19])
    ax.set_xticklabels(["10", "200"], fontsize=7.5)
    ax.set_xlabel("输入通道频率 (Hz)", fontsize=8.1, labelpad=3)
    ax.set_ylabel("响应节点", fontsize=8.1, labelpad=8)
    ax.tick_params(length=2.5, width=0.8, pad=2.5)
    for sp in ("top", "right", "left", "bottom"):
        ax.spines[sp].set_linewidth(0.8)
    _draw_top_bracket(ax, 0, 20, "输入\n通道")

    cax = fig.add_axes([0.590, 0.440, 0.013, 0.208])
    cb = fig.colorbar(im, cax=cax)
    cb.set_ticks([0, 175])
    cb.set_ticklabels(["0", "175"])
    cb.ax.tick_params(labelsize=7.5, length=2.2, width=0.75, pad=2.5)
    cb.outline.set_linewidth(0.6)
    cb.set_label("预测响应频率 (Hz)", fontsize=7.8, labelpad=2)


def _panel_e(fig, mat_e, seq_cmap, colors):
    _mini_header_e(fig, colors)
    ax = fig.add_axes([0.734, 0.440, 0.175, 0.208])
    im = ax.imshow(mat_e, aspect="auto", cmap=seq_cmap, vmin=0, vmax=185, interpolation="nearest")
    ax.set_yticks([199])
    ax.set_yticklabels(["200"], fontsize=7.5)
    ax.set_xticks([0, 17])
    ax.set_xticklabels(["25", "200"], fontsize=7.5)
    ax.set_xlabel("激活频率 (Hz)", fontsize=8.1, labelpad=3)
    ax.set_ylabel("输入响应节点", fontsize=8.1, labelpad=8)
    ax.tick_params(length=2.5, width=0.8, pad=2.5)
    for sp in ("top", "right", "left", "bottom"):
        ax.spines[sp].set_linewidth(0.8)
    _draw_top_bracket(ax, 0, 20, "输入\n通道")

    cax = fig.add_axes([0.916, 0.440, 0.013, 0.208])
    cb = fig.colorbar(im, cax=cax)
    cb.set_ticks([0, 175])
    cb.set_ticklabels(["0", "175"])
    cb.ax.tick_params(labelsize=7.5, length=2.2, width=0.75, pad=2.5)
    cb.outline.set_linewidth(0.6)
    cb.set_label("预测输出频率 (Hz)", fontsize=7.8, labelpad=2)


def _panel_f(fig, mat_f, div_cmap, colors):
    _mini_header_f(fig, colors)
    ax = fig.add_axes([0.068, 0.044, 0.206, 0.264])
    norm = TwoSlopeNorm(vmin=40.0, vcenter=100.0, vmax=270.0)
    im = ax.imshow(mat_f, aspect="auto", cmap=div_cmap, norm=norm, interpolation="nearest")
    ax.set_yticks([199])
    ax.set_yticklabels(["200"], fontsize=7.5)
    ax.set_xticks([0.5, 6.5])
    ax.set_xticklabels(["50", "120"], fontsize=7.5)
    ax.set_xlabel("输入通道频率 (Hz)", fontsize=8.1, labelpad=3)
    ax.set_ylabel("输入响应节点", fontsize=8.1, labelpad=8)
    ax.tick_params(length=2.5, width=0.8, pad=2.5)
    for sp in ("top", "right", "left", "bottom"):
        ax.spines[sp].set_linewidth(0.8)
    _draw_top_bracket(ax, 0, 20, "输入\n通道")

    cax = fig.add_axes([0.282, 0.044, 0.013, 0.264])
    cb = fig.colorbar(im, cax=cax)
    cb.set_ticks([50, 100, 250])
    cb.set_ticklabels(["50", "100", "250"])
    cb.ax.tick_params(labelsize=7.5, length=2.2, width=0.75, pad=2.5)
    cb.outline.set_linewidth(0.6)
    cb.set_label("相对输出频率 (%)", fontsize=7.8, labelpad=2)


def _panel_g(fig, colors):
    ax = fig.add_axes([0.478, 0.160, 0.195, 0.215])
    edges = np.arange(45.0, 285.0, 10.0)
    centers = edges[:-1] + 5.0
    counts = np.array([
        2, 3, 5, 7, 13, 72, 63, 7, 2, 1,
        1, 0, 0, 1, 1, 0, 1, 1, 0, 0,
        0, 0, 1,
    ], dtype=float)
    ax.bar(centers, counts, width=8.6, color=colors["hist"], edgecolor="none", zorder=3)
    ax.set_xlim(34, 285)
    ax.set_ylim(0, 77)
    ax.set_xticks([50, 100, 150, 200, 250])
    ax.set_yticks([0, 10, 20, 30, 40, 50, 60, 70])
    ax.set_xlabel("相对输出频率 (%)", fontsize=8.2, labelpad=3.5)
    ax.set_ylabel("频数", fontsize=8.2, labelpad=4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.tick_params(labelsize=7.5, length=2.6, width=0.8)


def _panel_h(fig, colors):
    ax = fig.add_axes([0.415, 0.008, 0.315, 0.104])
    ax.set_xlim(-2.6, 2.8)
    ax.set_ylim(-1.12, 1.12)
    ax.set_aspect("equal")
    ax.axis("off")

    outer = Circle((0.0, 0.0), 0.96, facecolor=colors["venn_outer"], edgecolor="#2A2A2A", lw=0.85, zorder=1)
    inner = Circle((0.28, 0.0), 0.62, facecolor=colors["venn_inner"], edgecolor="#2A2A2A", lw=0.85, zorder=2)
    ax.add_patch(outer)
    ax.add_patch(inner)

    ax.text(-0.62, 0.0, "33", fontsize=8.2, color="#1A1A1A", ha="center", va="center", zorder=4)
    ax.text(0.28, 0.0, "14", fontsize=8.2, color="#1A1A1A", ha="center", va="center", zorder=4)
    ax.text(-1.10, 0.0, "激活 M9 的\n节点数", fontsize=7.6, color="#1A1A1A", ha="right", va="center")
    ax.text(1.10, 0.0, "静默后使 M9\n频率下降>20%\n的节点数", fontsize=7.6, color="#1A1A1A", ha="left", va="center")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors, seq_cmap, div_cmap = _resolve_colors()
    rng = np.random.default_rng(42)
    mat_d, mat_e, mat_f = _build_heatmap_data(rng)

    # Exact aspect ratio 2121 / 1985 = 1.0685
    fig = plt.figure(figsize=(11.20, 10.48), facecolor="#FFFFFF")

    # Invisible corner anchors to lock tight bounding box aspect ratio exactly
    fig.text(0.002, 0.002, ".", color="#FFFFFF", fontsize=1)
    fig.text(0.998, 0.998, ".", color="#FFFFFF", fontsize=1)

    # Panel letters
    panel_labels = [
        ("a", 0.012, 0.976),
        ("b", 0.415, 0.976),
        ("c", 0.012, 0.728),
        ("d", 0.352, 0.728),
        ("e", 0.678, 0.728),
        ("f", 0.012, 0.398),
        ("g", 0.415, 0.398),
        ("h", 0.415, 0.114),
    ]
    for letter, lx, ly in panel_labels:
        fig.text(lx, ly, letter, fontsize=11.5, fontweight="bold", color="#000000", ha="left", va="top")

    _panel_a(fig, colors)
    _panel_b(fig, colors)
    _panel_c(fig, colors)
    _panel_d(fig, mat_d, seq_cmap, colors)
    _panel_e(fig, mat_e, seq_cmap, colors)
    _panel_f(fig, mat_f, div_cmap, colors)
    _panel_g(fig, colors)
    _panel_h(fig, colors)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.04)
    plt.close(fig)


if __name__ == "__main__":
    main()
