# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Polygon
import numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.signal import hilbert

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
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())

    if has_pal:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#0C346E", "#68020E", "#599BC8", "#C08EEF"]
        e_color = pal[0]
        dq_edge = pal[1]
        dq_fill = pal[1]
        dq_text = pal[1]
        env_color = "#9EA4AA"
        wedge_color = "#D8DADE"
        cmap = (
            plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
            if has_cmap
            else mcolors.LinearSegmentedColormap.from_list(
                "recolor_div", [pal[0], "#EFEFF2", pal[1]], N=256
            )
        )
    else:
        e_color = "#A9160E"
        dq_fill = "#B884EE"
        dq_edge = "#8C42D6"
        dq_text = "#9141DE"
        env_color = "#B1B8BF"
        wedge_color = "#D8D8D8"
        if has_cmap:
            cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
        else:
            cmap = mcolors.LinearSegmentedColormap.from_list(
                "charge_div",
                [
                    (0.00, "#68020E"),
                    (0.18, "#8F0E16"),
                    (0.32, "#D14E43"),
                    (0.42, "#EB9280"),
                    (0.50, "#EBE6E8"),
                    (0.60, "#A9CBE2"),
                    (0.72, "#4689BD"),
                    (0.84, "#0F4685"),
                    (1.00, "#0C346E"),
                ],
                N=256,
            )
    return e_color, dq_fill, dq_edge, dq_text, env_color, wedge_color, cmap


def _build_signals():
    # High-resolution time grid in fs
    t = np.linspace(-25.0, 15.0, 1600)

    # Smooth beating/chirped femtosecond electric field E(t)
    # Key extrema (t, E) traced precisely to reproduce the reference pulse shape
    ext_t = np.array([
        -25.0, -24.1, -22.6, -20.8, -17.3, -14.7, -10.9, -8.7, -6.7, -5.05,
        -3.7, -1.7, 0.5, 2.7, 5.1, 7.6, 10.3, 12.8, 15.0
    ])
    ext_v = np.array([
        -0.015, -0.02, 0.02, -0.105, 0.27, -0.25, 0.37, -0.51, 0.30, -0.01,
        0.39, -0.92, 1.03, -0.71, 0.20, -0.15, -0.32, 0.39, -0.33
    ])
    # Refine intermediate points so oscillations between 5 and 15 look natural
    ext_t = np.array([
        -25.0, -24.1, -23.1, -22.1, -20.6, -18.8, -17.3, -16.0, -14.7, -12.9,
        -10.9, -9.8, -8.7, -7.7, -6.7, -5.8, -5.05, -4.3, -3.7, -2.7,
        -1.7, -0.6, 0.5, 1.6, 2.7, 3.9, 5.1, 6.4, 7.6, 9.0,
        10.3, 11.6, 12.8, 13.9, 15.0
    ])
    ext_v = np.array([
        -0.015, -0.020, 0.005, 0.010, -0.110, 0.145, 0.275, -0.020, -0.250, 0.060,
        0.375, -0.060, -0.510, -0.040, 0.300, 0.090, -0.015, 0.240, 0.395, -0.250,
        -0.915, 0.090, 1.030, -0.020, -0.710, -0.180, 0.205, 0.020, -0.145, 0.020,
        -0.325, 0.070, 0.395, 0.030, -0.330
    ])
    # Wait — use smooth phase-envelope parameterization so every peak & trough is perfectly rounded
    # Construct nodes for the signed amplitude and phase of the carrier
    t_env = np.array([
        -25.0, -23.6, -21.8, -19.8, -17.6, -14.8, -11.5, -8.6, -6.5, -5.05,
        -3.5, -1.6, 0.0, 2.0, 4.3, 6.4, 8.8, 11.0, 13.1, 15.0
    ])
    env_p = np.array([
        0.040, 0.018, 0.035, 0.165, 0.295, 0.255, 0.375, 0.515, 0.295, 0.020,
        0.440, 0.925, 1.055, 0.770, 0.340, 0.175, 0.285, 0.365, 0.405, 0.385
    ])
    env_cs = CubicSpline(t_env, env_p, bc_type="natural")
    env = np.maximum(env_cs(t), 0.015)

    # Zero-padded helper to enforce exact carrier extrema at the key times
    # Notice: phase jumps by pi across t = -5.05 (where signed envelope crosses zero)
    # Build continuous signed envelope A(t) — tighter match to every peak & trough
    t_amp = np.array([
        -25.0, -24.1, -22.2, -20.5, -17.3, -14.7, -10.9, -8.7, -6.6, -5.05,
        -3.7, -1.7, 0.0, 0.5, 2.7, 5.1, 6.4, 8.8, 10.3, 12.8, 15.0
    ])
    amp_v = np.array([
        -0.030, -0.020, 0.012, -0.120, -0.275, -0.245, -0.370, -0.515, -0.295, 0.000,
        0.415, 0.920, 1.045, 1.035, 0.715, 0.215, 0.175, 0.290, 0.335, 0.395, 0.365
    ])
    A_cs = PchipInterpolator(t_amp, amp_v)
    A = A_cs(t)

    # Phase nodes (multiples of pi where |E| == |A|, with cos(phi) alternating)
    t_phi = np.array([
        -25.0, -24.1, -22.2, -20.5, -17.3, -14.7, -10.9, -8.7, -6.6,
        -3.7, -1.7, 0.5, 2.7, 5.1, 7.6, 10.3, 12.8, 15.0
    ])
    phi_v = np.array([
        -7.25, -6.8, -6.0, -5.0, -4.0, -3.0, -2.0, -1.0, 0.0,
        1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 8.8
    ]) * np.pi
    phi_cs = CubicSpline(t_phi, phi_v, bc_type="natural")
    phi = phi_cs(t) + np.pi
    E = A * np.cos(phi)

    # Smooth analytic envelope matching the exact reference silhouette
    pad_n = 200
    E_pad = np.pad(E, (pad_n, pad_n), mode="reflect")
    env_h = np.abs(hilbert(E_pad))[pad_n:-pad_n]
    # Pure smoothed envelope hugs peaks tightly with smooth pinch at -5.05
    env_out = 0.20 * env_h + 0.80 * np.abs(A)
    env_out = np.maximum(env_out, 0.014)

    # Soft V pinch around -5.05
    pinch_mask = np.abs(t + 5.05) < 0.65
    env_out[pinch_mask] = np.maximum(env_out[pinch_mask], 0.018 * (1.0 - np.abs(t[pinch_mask] + 5.05) / 0.65))

    # Fix tiny mismatch between -25..-18 by keeping clean low amplitude
    # (Already handled by amp_v)

    # Recompute dQ/dt purple curve (right y-axis scale ~0..4)
    dq = np.full_like(t, 0.055)
    # Add gentle baseline ripples matching the reference
    ripples = [
        (-19.0, 0.9, 0.04),
        (-15.5, 0.7, 0.05),
        (-12.5, 0.7, 0.04),
        (-10.0, 0.6, 0.06),
        (-7.4, 0.55, 0.09),
        (-5.6, 0.45, 0.09),
        (-3.6, 0.50, 0.06),
        (-2.2, 0.40, 0.06),
        (-0.85, 0.32, 0.14),
        (1.12, 0.38, 3.05),   # Main sharp spike between 0.5 and 2.0
        (2.55, 0.32, 0.42),   # Small shoulder right after 2.0
        (4.55, 0.42, -0.27),  # Negative undershoot below 0
        (6.40, 0.45, 0.25),
        (7.45, 0.35, 0.18),
        (8.85, 0.50, 0.52),
        (10.85, 0.38, -0.18),
        (11.95, 0.40, 0.20),
        (13.55, 0.48, 0.48),
        (14.60, 0.30, -0.18),
    ]
    for mu, sig, amp in ripples:
        dq += amp * np.exp(-0.5 * ((t - mu) / sig) ** 2)

    # Ensure flat-ish low floor left of -10
    left_mask = t < -10.0
    dq[left_mask] = 0.065 + 0.02 * np.sin(0.9 * t[left_mask]) + 0.01 * np.cos(1.7 * t[left_mask])

    return t, E, env_out, dq


def _build_fields(nx=260, ny=300):
    x = np.linspace(-1.0, 1.0, nx)
    y = np.linspace(0.0, 1.0, ny)
    X, Y = np.meshgrid(x, y)

    # Helper for soft tip/cap shapes at the top center (x=0, y≈0.93)
    def tip_oval(cx, cy, rx, ry, softness=0.06):
        r = np.sqrt(((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2)
        return 0.5 * (1.0 - np.tanh((r - 1.0) / softness)), r

    # ------------------------------------------------------------
    # Field 1: t = -24.1 fs (weak pre-pulse, neutral background)
    # ------------------------------------------------------------
    f1 = np.full_like(X, -0.10)
    # Deep blue wide lobe hanging under the tip
    lobe_b1 = np.exp(-((X / 0.44) ** 2 + ((Y - 0.72) / 0.25) ** 2) ** 1.4)
    f1 += 4.3 * lobe_b1
    # Red halo around top cap
    halo_r1 = np.exp(-((X / 0.30) ** 2 + ((Y - 0.935) / 0.125) ** 2) ** 1.65)
    f1 -= 6.9 * halo_r1
    # Crisp dark red oval core at top center
    cap1, _ = tip_oval(0.0, 0.955, 0.21, 0.082, softness=0.03)
    f1 = np.where(cap1 > 0.5, -3.6, f1)
    # Soft reddish-coral gradient along the very bottom edge
    bot_r1 = np.exp(-(Y / 0.072) ** 1.4) * (0.58 + 0.52 * np.exp(-((X - 0.22) / 0.48) ** 2))
    f1 -= 1.25 * bot_r1
    # Mild cool tint near top edges
    f1 += 0.22 * np.exp(-((Y - 0.95) / 0.12) ** 2) * (X ** 2)

    # ------------------------------------------------------------
    # Field 2: t = -1.7 fs (strong negative field E ≈ -0.92)
    # ------------------------------------------------------------
    bowl2_y = 0.45 + 0.24 * (X ** 2) + 0.08 * (X ** 4)
    upper2 = 0.5 * (1.0 + np.tanh((Y - bowl2_y) / 0.095))
    sub2_y = 0.225 + 0.035 * X
    lower2 = 0.5 * (1.0 - np.tanh((Y - sub2_y) / 0.042))
    f2 = -5.2 * upper2 + 4.4 * lower2 - 0.12
    cap2, r2 = tip_oval(0.0, 0.975, 0.255, 0.120, softness=0.025)
    f2 = np.where(cap2 > 0.5, 3.6, f2)
    contour2 = (r2, 1.0)

    # ------------------------------------------------------------
    # Field 3: t = 0.5 fs (strongest positive field E ≈ +1.03)
    # ------------------------------------------------------------
    bowl3_y = 0.37 + 0.30 * (X ** 2) + 0.06 * (X ** 4)
    upper3 = 0.5 * (1.0 + np.tanh((Y - bowl3_y) / 0.085))
    sub3_y = 0.21 - 0.025 * X
    lower3 = 0.5 * (1.0 - np.tanh((Y - sub3_y) / 0.042))
    f3 = 5.4 * upper3 - 4.8 * lower3 + 0.08
    cap3, r3 = tip_oval(0.0, 0.96, 0.235, 0.120, softness=0.025)
    f3 = np.where(cap3 > 0.5, -3.6, f3)
    contour3 = (r3, 1.0)

    # ------------------------------------------------------------
    # Field 4: t = 2.0 fs (reversing back negative, detached blue droplet)
    # ------------------------------------------------------------
    bowl4_y = 0.57 + 0.22 * (X ** 2) - 0.05 * np.exp(-((X / 0.52) ** 2))
    upper4 = 0.5 * (1.0 + np.tanh((Y - bowl4_y) / 0.065))
    # Soft diffuse blue plume widening gently down into the substrate
    mid_blue = 1.45 * np.exp(-((X / 0.58) ** 2 + ((Y - 0.39) / 0.155) ** 2))
    mid_wash = 0.95 * np.exp(-((Y - 0.27) / 0.19) ** 2) * (0.72 + 0.35 * np.exp(-((X / 0.65) ** 2)))
    sub4_y = 0.165 + 0.020 * X
    lower4 = 0.5 * (1.0 - np.tanh((Y - sub4_y) / 0.030))
    f4 = -5.5 * upper4 + mid_blue + mid_wash + 4.4 * lower4 - 0.04
    # Detached deep-blue droplet slightly below the top edge (wider oval like original)
    cap4, r4 = tip_oval(0.0, 0.845, 0.205, 0.072, softness=0.022)
    f4 = np.where(cap4 > 0.5, 3.6, f4)
    contour4 = (r4, 1.0)

    fields = [
        np.clip(f1, -3.2, 3.2),
        np.clip(f2, -3.2, 3.2),
        np.clip(f3, -3.2, 3.2),
        np.clip(f4, -3.2, 3.2),
    ]
    contours = [None, contour2, contour3, contour4]
    return x, y, X, Y, fields, contours


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    e_color, dq_fill, dq_edge, dq_text, env_color, wedge_color, cmap = _resolve_colors()
    t, E, env, dq = _build_signals()
    x_grid, y_grid, X, Y, fields, contours = _build_fields()

    # Exact aspect ratio 1291 x 976 -> AR = 1.3227
    fig = plt.figure(figsize=(8.6, 6.50), dpi=240, facecolor="#FFFFFF")

    # Invisible corner anchors to lock exact AR even with bbox_inches="tight"
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    # ------------------------------------------------------------
    # Layout coordinates (figure fraction)
    # ------------------------------------------------------------
    left = 0.158
    total_w = 0.725
    ax_a_rect = [left, 0.460, total_w, 0.362]

    gap = 0.012
    sub_w = (total_w - 3 * gap) / 4.0
    sub_h = 0.302
    sub_y = 0.078

    ax_a = fig.add_axes(ax_a_rect)
    ax_a2 = ax_a.twinx()

    # Panel labels a, b
    fig.text(0.045, 0.942, "a", fontsize=15.5, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.045, 0.428, "b", fontsize=15.5, fontweight="bold", va="top", ha="left", color="#111111")

    # ------------------------------------------------------------
    # Panel a: Electric field E(t) & dQ/dt
    # ------------------------------------------------------------
    t_marks = [-24.1, -1.7, 0.5, 2.0]
    for tm in t_marks:
        ax_a.axvline(tm, color="#7A7D80", linewidth=0.9, zorder=1)

    # Envelope (gray)
    ax_a.plot(t, env, color=env_color, linewidth=1.65, zorder=2, solid_capstyle="round")
    ax_a.plot(t, -env, color=env_color, linewidth=1.65, zorder=2, solid_capstyle="round")

    # Main electric field curve
    ax_a.plot(t, E, color=e_color, linewidth=1.85, zorder=3, solid_capstyle="round")

    # Right axis: dQ/dt filled curve
    ax_a2.fill_between(t, 0.0, dq, color=dq_fill, alpha=0.78, zorder=4, linewidth=0.0, clip_on=True)
    ax_a2.plot(t, dq, color=dq_edge, linewidth=0.95, alpha=0.92, zorder=5, clip_on=True)

    ax_a.set_xlim(-25.0, 15.0)
    ax_a.set_ylim(-1.28, 1.28)
    ax_a2.set_ylim(-0.14, 4.02)

    # X-axis on TOP
    ax_a.xaxis.set_ticks_position("top")
    ax_a.xaxis.set_label_position("top")
    ax_a.set_xticks([-25, -20, -15, -10, -5, 0, 5, 10, 15])
    ax_a.set_xticklabels(["−25", "−20", "−15", "−10", "−5", "0", "5", "10", "15"], fontsize=10.0)
    ax_a.set_xlabel("时间 $t$ (fs)", fontsize=12.0, labelpad=10, color="#111111")
    ax_a.tick_params(axis="x", direction="out", length=4.5, width=0.9, top=True, bottom=False, pad=4)

    # Left Y-axis
    ax_a.set_yticks([-1, 0, 1])
    ax_a.set_yticklabels(["−1", "0", "1"], fontsize=10.0)
    ax_a.set_ylabel("电场 $E$ (V nm$^{-1}$)", fontsize=12.0, labelpad=10, color="#111111")
    ax_a.tick_params(axis="y", direction="out", length=4.5, width=0.9, left=True, right=False, pad=4)

    # Right Y-axis
    ax_a2.set_yticks([0, 2, 4])
    ax_a2.set_yticklabels(["0", "2", "4"], fontsize=10.0, color="#111111")
    ax_a2.set_ylabel("电荷变化率 $\\mathrm{d}Q/\\mathrm{d}t$ (a.u.)", fontsize=11.8, rotation=270, labelpad=18, color=dq_text)
    ax_a2.tick_params(axis="y", direction="out", length=4.5, width=0.9, left=False, right=True, pad=4)

    for spine in ("top", "bottom", "left", "right"):
        ax_a.spines[spine].set_color("#222222")
        ax_a.spines[spine].set_linewidth(0.85)
        ax_a2.spines[spine].set_visible(False)

    # Annotation: tau = 3.4 fs
    ax_a.text(
        13.8, 0.99, "$\\tau = 3.4$ fs",
        fontsize=10.5, color="#6A6D72", ha="right", va="center", zorder=6
    )

    # Double inward arrows for Δt across the purple peak
    y_arr = 0.88
    ax_a2.annotate(
        "", xy=(0.55, y_arr), xytext=(-0.95, y_arr),
        arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.35", color=dq_text, lw=1.25),
        zorder=7
    )
    ax_a2.annotate(
        "", xy=(1.70, y_arr), xytext=(3.20, y_arr),
        arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.35", color=dq_text, lw=1.25),
        zorder=7
    )
    ax_a2.text(
        2.78, 0.34, "$\\Delta t$",
        fontsize=11.8, color=dq_text, ha="left", va="center", zorder=7
    )

    # ------------------------------------------------------------
    # Panel b: 4 charge-density difference snapshots + wedges
    # ------------------------------------------------------------
    time_labels = ["$t = -24.1$ fs", "$t = -1.7$ fs", "$t = 0.5$ fs", "$t = 2.0$ fs"]
    axs_b = []

    for i in range(4):
        bx = left + i * (sub_w + gap)
        ax_b = fig.add_axes([bx, sub_y, sub_w, sub_h])
        axs_b.append(ax_b)

        ax_b.imshow(
            fields[i],
            origin="lower",
            extent=[-1.0, 1.0, 0.0, 1.0],
            cmap=cmap,
            vmin=-3.0,
            vmax=3.0,
            aspect="auto",
            interpolation="bilinear",
            zorder=1,
        )

        # Crisp thin light contour around the top tip core (as in reference b2, b3, b4)
        if contours[i] is not None:
            r_field, level = contours[i]
            ax_b.contour(
                X, Y, r_field,
                levels=[level],
                colors=["#D0D4DA"],
                linewidths=0.6,
                zorder=2,
            )

        ax_b.set_xticks([])
        ax_b.set_yticks([])
        for spine in ("top", "bottom", "left", "right"):
            ax_b.spines[spine].set_color("#222222")
            ax_b.spines[spine].set_linewidth(0.8)

        # Time caption below each map
        fig.text(
            bx + sub_w / 2.0, sub_y - 0.024, time_labels[i],
            fontsize=10.8, ha="center", va="top", color="#111111"
        )

        # Gray connecting triangle wedge from exact t_mark on panel a bottom spine to top edge of ax_b
        frac_x = (t_marks[i] - (-25.0)) / (15.0 - (-25.0))
        top_pt_x = left + frac_x * total_w
        top_pt_y = ax_a_rect[1]
        bot_y = sub_y + sub_h
        wedge = Polygon(
            [[top_pt_x, top_pt_y], [bx, bot_y], [bx + sub_w, bot_y]],
            closed=True,
            facecolor=wedge_color,
            edgecolor="none",
            transform=fig.transFigure,
            zorder=0,
        )
        fig.patches.append(wedge)

    # Inset vertical colorbar at top-left inside panel b1
    cb_w = 0.013
    cb_h = 0.112
    cb_ax = fig.add_axes([left + 0.001, sub_y + sub_h - cb_h - 0.001, cb_w, cb_h])
    norm = mcolors.Normalize(vmin=-3.0, vmax=3.0)
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cb_ax, orientation="vertical")
    cb_ax.yaxis.set_ticks_position("left")
    cb.set_ticks([-2, 0, 2])
    cb.set_ticklabels(["−2", "0", "2"])
    cb_ax.tick_params(axis="y", direction="out", length=3.0, width=0.8, labelsize=9.8, pad=3.5)
    for spine in cb_ax.spines.values():
        spine.set_color("#111111")
        spine.set_linewidth(0.75)

    # Panel b shared left y-axis label
    fig.text(
        0.088, sub_y + sub_h / 2.0 + 0.01,
        "电荷密度差 $\\rho - \\rho_0$ ($10^{-6}$ a.u.)",
        fontsize=11.6, rotation=90, va="center", ha="center", color="#111111"
    )

    # Scale bar (4 Å) inside b1 bottom-left
    ax_b1 = axs_b[0]
    ax_b1.plot([-0.86, -0.36], [0.068, 0.068], color="#000000", linewidth=2.6, solid_capstyle="butt", zorder=5)
    ax_b1.text(-0.61, 0.098, "4 Å", fontsize=10.5, ha="center", va="bottom", color="#000000", zorder=5)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
