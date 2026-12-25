"""1:1 replicated Nature Physics figure d00076:
Multi-distance gradient electric-field decay main curve, log-scale zoom panel,
micro-device cross-section schematic, and local gradient inset.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

# NewMathAgent palette integration
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette  # type: ignore
except Exception:
    get_palette = None

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colormap() -> LinearSegmentedColormap | mpl.colors.Colormap:
    """Default to exact original mint-cyan-teal-navy gradient; honor live theme env vars."""
    env_cmap = os.environ.get("NMA_FIG_CMAP")
    if env_cmap:
        try:
            return plt.get_cmap(env_cmap)
        except Exception:
            pass

    if (os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")) and get_palette is not None:
        try:
            pal = list(get_palette("auto"))
            if len(pal) >= 2:
                return LinearSegmentedColormap.from_list("nma_dynamic", pal[:6], N=256)
        except Exception:
            pass

    # Exact colors sampled from original lib1_02484_p04.png (low d=0.1 -> high d=1000.0)
    stops = [
        (0.00, "#00EDA2"),  # bright electric mint (0.1 um)
        (0.18, "#1BD4BF"),  # electric turquoise
        (0.38, "#009EAF"),  # rich cyan-teal
        (0.56, "#157F97"),  # deep ocean teal
        (0.76, "#0F3D66"),  # deep marine blue
        (1.00, "#030A3B"),  # ultra-deep midnight navy (1000.0 um)
    ]
    return LinearSegmentedColormap.from_list("nature_ed_grad", stops, N=256)


def field_profile(y: np.ndarray, idx: int) -> np.ndarray:
    """Synthesize physically realistic electrostatic fringe-field |E(y)| profile
    with outer electrode peaks at y = +-25 and ultra-sharp edge spikes at y = +-20.
    idx runs 0..10 corresponding to [0.1, 1.0, 3.0, 5.0, 8.0, 12.0, 20.0, 40.0, 55.0, 70.0, 1000.0].
    """
    ay = np.abs(y)

    # Outer electrode-edge peak height & width parameters matching original curves
    outer_amp = [29.4, 11.4, 4.75, 3.60, 1.72, 0.80, 0.39, 0.23, 0.145, 0.11, 0.014][idx]
    outer_sig_out = [10.6, 17.5, 22.0, 26.0, 36.0, 50.0, 75.0, 95.0, 110.0, 120.0, 160.0][idx]
    outer_sig_in = [1.05, 1.9, 2.6, 3.1, 3.8, 4.5, 5.5, 6.8, 7.8, 8.8, 12.0][idx]
    outer_center = [24.95, 25.05, 25.4, 25.9, 27.0, 29.0, 31.0, 32.0, 33.0, 34.0, 35.0][idx]

    # Asymmetric decay around outer electrode edge (warning-free non-negative bases)
    d_out = ay - outer_center
    d_pos = np.maximum(d_out, 0.0)
    d_neg = np.maximum(-d_out, 0.0)
    outer_peak = np.where(
        d_out >= 0,
        outer_amp * np.power(1.0 + np.power(d_pos / outer_sig_out, 1.35), -1.65),
        outer_amp * np.power(1.0 + np.power(d_neg / outer_sig_in, 1.15), -1.85),
    )

    # Slight left-right realism seen in original (left peak ~30.8, right peak ~32.5 at d=0.1)
    if idx == 0:
        lr_factor = np.where(y >= 0, 1.055, 0.995)
        outer_peak = outer_peak * lr_factor

    # Broad inner shoulder between |y|=20 and |y|=25
    shoulder_amp = [5.2, 2.6, 1.38, 0.98, 0.50, 0.30, 0.18, 0.12, 0.08, 0.055, 0.008][idx]
    shoulder = shoulder_amp * np.exp(-0.5 * ((ay - 22.0) / 1.55) ** 2) * np.where(
        ay > 19.9, 1.0, np.exp(-((19.9 - ay) / 0.45) ** 2)
    )

    # Razor-sharp inner channel-edge spike at y = +-20
    spike_amp = [15.8, 9.2, 5.8, 4.1, 2.8, 1.85, 1.25, 0.85, 0.58, 0.39, 0.115][idx]
    spike_w = [0.065, 0.09, 0.11, 0.13, 0.15, 0.17, 0.19, 0.20, 0.20, 0.19, 0.18][idx]
    spike_left = spike_amp * np.exp(-0.5 * ((y + 20.0) / spike_w) ** 2)
    spike_right = spike_amp * (0.94 if idx == 0 else 1.0) * np.exp(-0.5 * ((y - 20.0) / spike_w) ** 2)
    # Sharper power-law wings around +-20 (warning-free non-negative bases)
    wing_amp = [0.95, 0.62, 0.46, 0.36, 0.26, 0.19, 0.13, 0.09, 0.07, 0.05, 0.012][idx]
    wing_decay = [0.75, 0.90, 1.05, 1.2, 1.35, 1.5, 1.65, 1.8, 1.95, 2.0, 2.5][idx]
    gap_in = np.maximum(20.0 - ay, 0.0)
    inner_wing = np.where(
        ay < 20.0,
        wing_amp * np.power(1.0 + gap_in / wing_decay, -1.55),
        0.0,
    )

    # Center-region floor with subtle realistic curve crossing seen in log zoom panel
    center_base = [0.092, 0.052, 0.025, 0.048, 0.068, 0.045, 0.011, 0.008, 0.007, 0.005, 0.0165][idx]
    if idx in (6, 7, 8, 9):
        # Smooth dip toward zero around y=0 for intermediate-far distances (matches crossover in original)
        center_profile = center_base + 0.055 * np.power(np.minimum(ay / 16.0, 1.0), 1.6)
    elif idx == 10:
        center_profile = center_base + 0.002 * (1.0 - np.exp(-(ay / 10.0) ** 2))
    elif idx == 2:
        center_profile = center_base + 0.065 * np.power(np.minimum(ay / 12.0, 1.0), 1.8)
    else:
        center_profile = center_base + 0.042 * np.power(np.minimum(ay / 16.0, 1.0), 1.5)

    # Subtle outer baseline shelf for far curves outside +-25
    outer_floor = [0.0, 0.0, 0.0, 0.0, 0.0, 0.02, 0.08, 0.06, 0.04, 0.03, 0.005][idx] * (ay > 25.0)

    # Combine smoothly
    val = outer_peak + shoulder + spike_left + spike_right + inner_wing + outer_floor
    # Apply center profile dominantly inside |y| < 20
    blend = 1.0 / (1.0 + np.exp((ay - 19.6) / 0.35))
    val = val * (1.0 - 0.55 * blend) + center_profile * blend + 0.12 * inner_wing

    # Re-add exact spike height cleanly so spike peaks stay sharp at +-20
    if idx == 0:
        # Ensure clean shoulder around 6.5 inside [20.5, 22.5] and sharp dip at 22.8
        dip = 2.6 * np.exp(-0.5 * ((ay - 22.6) / 0.8) ** 2)
        val = np.maximum(val - dip, 0.05)

    # For d=0.1, top of outer curve at +-40 stays ~8.2; for d=1000 keep ~0.017 flat inside
    if idx == 10:
        val = np.where(
            ay < 19.4,
            0.0165 + 0.002 * np.sin(ay * 0.25) ** 2,
            val,
        )
        val = val + 0.105 * np.exp(-0.5 * ((ay - 20.0) / 0.16) ** 2)
        val = np.where(ay > 21.0, 0.018, val)

    # Fine-tune exact visual crossover near y=0 in log plot for indices 6,7,8,9
    if idx == 6:
        val = val * (1.0 - 0.72 * np.exp(-0.5 * (y / 4.2) ** 2))
    elif idx == 7:
        val = val * (1.0 - 0.78 * np.exp(-0.5 * (y / 5.0) ** 2))

    # Avoid exact zero on log axis
    return np.clip(val, 1e-4, 38.0)


def gradient_inset_profile(y: np.ndarray, idx: int) -> np.ndarray:
    """Negative electric-field gradient dip G_E(y) just inside y = -20.0 um."""
    u = y - (-20.0)  # distance inward from edge, roughly [-0.02, 0.21]
    dip_amp = [-2.32, -1.82, -1.48, -1.12, -0.78, -0.44, -0.27, -0.17, -0.11, -0.06, -0.02][idx]
    dip_pos = [0.016, 0.015, 0.014, 0.015, 0.016, 0.018, 0.021, 0.026, 0.032, 0.038, 0.045][idx]
    dip_w = [0.009, 0.011, 0.012, 0.013, 0.015, 0.017, 0.018, 0.022, 0.025, 0.030, 0.035][idx]

    # Sharp primary dip at y = -19.985
    g = dip_amp * np.exp(-0.5 * ((u - dip_pos) / dip_w) ** 2)

    # Exponential tail recovering toward zero by u = 0.20
    tail_amp = [-0.42, -0.35, -0.28, -0.22, -0.17, -0.12, -0.08, -0.05, -0.03, -0.02, -0.01][idx]
    tail = tail_amp * np.exp(-np.maximum(u - dip_pos, 0.0) / (0.062 - 0.002 * idx))
    g = g + np.where(u >= dip_pos, tail, tail_amp * np.exp(-(dip_pos - u) / 0.015))

    # Secondary gentle kink/shoulder around u = 0.055..0.09 reminiscent of original FEM mesh curves
    if idx in (2, 3, 4, 5):
        g = g + (-0.18 + 0.025 * idx) * np.exp(-0.5 * ((u - (0.055 + 0.006 * idx)) / 0.014) ** 2)
    elif idx == 0:
        g = g - 0.10 * np.exp(-0.5 * ((u - 0.075) / 0.028) ** 2)

    # Very subtle dip at left edge u=0.004 for intermediate-far curves (matching original inset)
    if idx in (3, 4, 5, 6):
        g = g + 0.18 * (idx - 2) * np.exp(-0.5 * ((u - 0.002) / 0.008) ** 2)

    return np.minimum(g, 0.0)


def draw_top_schematic(ax_top: plt.Axes) -> None:
    """Draw the crisp cross-section micro-device schematic inside top-center of ax_top."""
    # Coordinates in ax_top axes-fraction space so placement is exact
    trans = ax_top.transAxes

    # Top grey-blue substrate bar
    top_bar = Rectangle((0.28, 0.825), 0.44, 0.068, transform=trans,
                        facecolor="#8B9AA6", edgecolor="none", zorder=8)
    # Bottom grey-blue substrate bar
    bot_bar = Rectangle((0.28, 0.560), 0.44, 0.068, transform=trans,
                        facecolor="#8B9AA6", edgecolor="none", zorder=8)
    # Left & right yellow metallic electrodes
    au_left = Rectangle((0.28, 0.770), 0.16, 0.055, transform=trans,
                        facecolor="#F8E92C", edgecolor="none", zorder=9)
    au_right = Rectangle((0.56, 0.770), 0.16, 0.055, transform=trans,
                         facecolor="#F8E92C", edgecolor="none", zorder=9)
    # Active red channel strip slightly right of center on bottom bar
    ch_red = Rectangle((0.468, 0.628), 0.068, 0.045, transform=trans,
                       facecolor="#E31A1C", edgecolor="none", zorder=9)

    for p in (top_bar, bot_bar, au_left, au_right, ch_red):
        ax_top.add_patch(p)

    # Vertical dashed guide lines inside schematic (black at electrode edge, red at channel edge)
    ax_top.plot([0.418, 0.418], [0.545, 0.905], transform=trans,
                color="#1A1A1A", linestyle="--", linewidth=1.3, zorder=10)
    ax_top.plot([0.468, 0.468], [0.545, 0.905], transform=trans,
                color="#D62728", linestyle="--", linewidth=1.3, zorder=10)

    # Clean concise Chinese device labels (matching length of original "Au" and "Hall bar")
    ax_top.text(0.372, 0.700, "电极", transform=trans, fontsize=10.5,
                ha="center", va="center", color="#1A1A1A", zorder=11)
    ax_top.text(0.614, 0.654, "感测通道", transform=trans, fontsize=10.0,
                ha="center", va="center", color="#1A1A1A", zorder=11)


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    cmap = resolve_colormap()

    # Exact aspect ratio tuned so final bbox_inches="tight" output matches lib1_02484_p04.png (ar=0.692)
    fig = plt.figure(figsize=(7.22, 9.86), facecolor="#FFFFFF")

    # Precise axes placement matching Nature Physics portrait layout
    ax_top = fig.add_axes([0.135, 0.725, 0.620, 0.242])
    ax_main = fig.add_axes([0.135, 0.088, 0.620, 0.562])
    cax = fig.add_axes([0.782, 0.088, 0.041, 0.879])

    # 11 discrete distance values uniformly mapped along colorbar
    dist_labels = ["0.1", "1.0", "3.0", "5.0", "8.0", "12.0", "20.0", "40.0", "55.0", "70.0", "1,000.0"]
    n_curves = len(dist_labels)
    colors = [cmap(i / (n_curves - 1)) for i in range(n_curves)]

    # Dense grid concentrating extra resolution near sharp spikes at +-20 and +-25
    y_base = np.linspace(-40.0, 40.0, 1200)
    y_spike_l = np.linspace(-20.6, -19.4, 240)
    y_spike_r = np.linspace(19.4, 20.6, 240)
    y_outer_l = np.linspace(-26.0, -24.0, 140)
    y_outer_r = np.linspace(24.0, 26.0, 140)
    y_all = np.unique(np.concatenate([y_base, y_spike_l, y_spike_r, y_outer_l, y_outer_r]))

    # Plot curves back-to-front so mint/turquoise curves shine crisply on top (matching original!)
    for idx in range(n_curves - 1, -1, -1):
        E = field_profile(y_all, idx)
        lw = 2.05 if idx <= 3 else 1.85
        ax_main.plot(y_all, E, color=colors[idx], linewidth=lw, solid_capstyle="round", zorder=3 + (n_curves - idx) * 0.1)

        mask = (y_all >= -25.0) & (y_all <= 25.0)
        ax_top.plot(y_all[mask], E[mask], color=colors[idx], linewidth=1.95, solid_capstyle="round", zorder=3 + (n_curves - idx) * 0.1)

    # ---- Format ax_main ----
    ax_main.set_xlim(-40.0, 40.0)
    ax_main.set_ylim(0.0, 35.0)
    ax_main.set_xticks([-40, -20, 0, 20, 40])
    ax_main.set_yticks([0, 5, 10, 15, 20, 25, 30, 35])
    ax_main.tick_params(axis="both", which="major", labelsize=12.5, length=4.5, width=1.0, pad=5)
    ax_main.set_xlabel(r"横向坐标 $y$ ($\mu\mathrm{m}$)", fontsize=13.5, labelpad=6)

    # Open top & right spines exactly like original Nature figure
    ax_main.spines["top"].set_visible(False)
    ax_main.spines["right"].set_visible(False)
    ax_main.spines["left"].set_linewidth(1.05)
    ax_main.spines["bottom"].set_linewidth(1.05)

    # Pale grey shaded highlight box around the left edge spike (y ~ -20)
    shade = Rectangle((-22.4, 0.0), 5.4, 18.8, facecolor="#D8DDE0", edgecolor="none", zorder=1.0)
    ax_main.add_patch(shade)

    # Vertical dashed guide lines at +-25 (black) and +-20 (red)
    for xv in (-25.0, 25.0):
        ax_main.axvline(xv, color="#1A1A1A", linestyle="--", linewidth=1.4, zorder=2.2)
    for xv in (-20.0, 20.0):
        ax_main.axvline(xv, color="#D62728", linestyle="--", linewidth=1.4, zorder=2.2)

    # Tiny "−25" and "25" markers cleanly tucked outside the black dashed lines below diagonal bend
    ax_main.text(-26.8, 34.8, "−25", fontsize=11.5, ha="right", va="center", color="#1A1A1A", clip_on=False)
    ax_main.text(26.8, 34.8, "25", fontsize=11.5, ha="left", va="center", color="#1A1A1A", clip_on=False)

    # ---- Inner inset inside ax_main ----
    # Positioned high in the [-20, 20] empty cavity so y-label clears red dashed line cleanly
    ax_in = ax_main.inset_axes([0.428, 0.455, 0.270, 0.425])
    ax_in.set_facecolor("#FFFFFF")
    y_in = np.linspace(-20.015, -19.795, 220)
    for idx in range(n_curves - 1, -1, -1):
        g = gradient_inset_profile(y_in, idx)
        ax_in.plot(y_in, g, color=colors[idx], linewidth=1.95, zorder=3 + (n_curves - idx) * 0.1)

    ax_in.set_xlim(-20.01, -19.795)
    ax_in.set_ylim(-2.45, 0.14)
    ax_in.set_xticks([-20.0, -19.8])
    ax_in.set_yticks([-2, 0])
    ax_in.tick_params(axis="both", which="major", labelsize=11.5, length=3.8, width=0.9, pad=3.5)
    ax_in.set_xlabel(r"$y$ ($\mu\mathrm{m}$)", fontsize=12.5, labelpad=3)
    ax_in.set_ylabel(r"场梯度 $G_{\mathrm{E}}$ ($\times 10^8\ \mathrm{V\,m^{-2}}$)", fontsize=11.0, labelpad=2.5)
    for spine in ax_in.spines.values():
        spine.set_linewidth(0.95)
        spine.set_color("#1A1A1A")

    # ---- Format ax_top (log-scale zoom panel) ----
    ax_top.set_xlim(-25.0, 25.0)
    ax_top.set_ylim(1e-2, 4.2e1)
    ax_top.set_yscale("log")
    ax_top.set_xticks([-20, -10, 0, 10, 20])
    ax_top.set_yticks([1e-2, 1e0])
    ax_top.tick_params(axis="both", which="major", labelsize=12.5, length=4.5, width=1.0, pad=4)
    ax_top.tick_params(axis="y", which="minor", length=2.5, width=0.7)
    for spine in ax_top.spines.values():
        spine.set_linewidth(1.05)
        spine.set_color("#1A1A1A")

    # Vertical dashed red lines at +-20 inside top zoom panel
    for xv in (-20.0, 20.0):
        ax_top.axvline(xv, color="#D62728", linestyle="--", linewidth=1.4, zorder=2.2)

    # Top-center mini cross-section schematic
    draw_top_schematic(ax_top)

    # ---- Diagonal dashed connector lines between ax_main and ax_top ----
    def to_fig(ax: plt.Axes, x: float, y: float) -> tuple[float, float]:
        disp = ax.transData.transform((x, y))
        return tuple(fig.transFigure.inverted().transform(disp))

    # Black dashed connectors (-25, +25)
    for x_m, x_t in ((-25.0, -25.0), (25.0, 25.0)):
        p1 = to_fig(ax_main, x_m, 35.0)
        p2 = to_fig(ax_top, x_t, 1e-2)
        fig.add_artist(Line2D([p1[0], p2[0]], [p1[1], p2[1]],
                              transform=fig.transFigure, color="#1A1A1A",
                              linestyle="--", linewidth=1.4, zorder=1))

    # Red dashed connectors (-20, +20)
    for x_m, x_t in ((-20.0, -20.0), (20.0, 20.0)):
        p1 = to_fig(ax_main, x_m, 35.0)
        p2 = to_fig(ax_top, x_t, 1e-2)
        fig.add_artist(Line2D([p1[0], p2[0]], [p1[1], p2[1]],
                              transform=fig.transFigure, color="#D62728",
                              linestyle="--", linewidth=1.4, zorder=1))

    # ---- Full-height right colorbar ----
    sm = mpl.cm.ScalarMappable(norm=Normalize(vmin=0.0, vmax=1.0), cmap=cmap)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax)
    tick_pos = np.linspace(0.0, 1.0, n_curves)
    cb.set_ticks(tick_pos)
    cb.set_ticklabels(dist_labels)
    cb.ax.tick_params(labelsize=12.0, length=3.5, width=0.95, pad=5)
    cb.set_label(r"层间距离 $d$ ($\mu\mathrm{m}$)", fontsize=13.5, labelpad=9)
    cb.outline.set_linewidth(1.0)
    cb.outline.set_edgecolor("#1A1A1A")

    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
