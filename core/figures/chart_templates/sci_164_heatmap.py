import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import MultipleLocator
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _make_original_heatmap_cmap() -> LinearSegmentedColormap:
    """High-fidelity colormap matching the inset T-E differential conductance map."""
    stops = [
        (0.00, "#090010"),  # deepest gap minimum (~0.20)
        (0.07, "#3B005D"),  # dark purple
        (0.17, "#0918BF"),  # deep indigo blue
        (0.27, "#205CE0"),  # royal blue
        (0.36, "#3C96BA"),  # cyan blue (mid-T gap tongue)
        (0.41, "#4AA67E"),  # teal green (E ~ -5 meV shallow dip)
        (0.47, "#50B536"),  # grass green (baseline ~1.0)
        (0.55, "#5BC531"),  # brighter green
        (0.65, "#A2F436"),  # bright lime
        (0.75, "#ECEE32"),  # vivid yellow
        (0.84, "#F08118"),  # orange
        (0.92, "#DC2016"),  # vivid red (left peak)
        (1.00, "#7E0010"),  # deep crimson (right peak)
    ]
    return LinearSegmentedColormap.from_list("dIdV_orig_map", stops, N=512)


def _baseline_and_gap(E: np.ndarray, T: float) -> np.ndarray:
    """Smooth physical model of temperature-dependent dI/dV(E, T) normalized at E = +/-9 meV."""
    dt = float(max(T - 1.9, 0.0))
    t = float(np.clip(dt / (12.5 - 1.9), 0.0, 1.0))

    # Smooth gentle asymmetric background (broad shallow dip near E = -4.8 meV)
    bg_dip_center = -4.8 + 0.9 * t
    bg_dip_depth = 0.165 - 0.038 * t
    bg_dip_width = 2.85 + 0.65 * t
    bg_right_bump = 0.040 * np.exp(-((E - 2.9) / 2.8) ** 2) * (0.35 + 0.65 * t)
    bg_right_trough = -0.035 * np.exp(-((E - 6.8) / 1.9) ** 2) * (0.25 + 0.75 * t)
    baseline = 1.0 - bg_dip_depth * np.exp(-((E - bg_dip_center) / bg_dip_width) ** 2)
    baseline += bg_right_bump + bg_right_trough

    # Coherence peak positions (shift slightly outward with T)
    e_left = -2.02 - 0.25 * np.tanh((T - 2.8) / 2.2) - 0.08 * t
    e_right = 2.12 + 0.30 * np.tanh((T - 2.8) / 2.3) + 0.10 * t

    # Peak widths broaden with thermal smearing
    w_left = 0.76 + 0.095 * dt
    w_right = 0.76 + 0.105 * dt

    # Slight right-side shoulder visible around +3.2 meV at low T
    shoulder_amp = 0.13 * np.exp(-((dt / 3.4) ** 1.4))
    shoulder = shoulder_amp * np.exp(-((E - (3.25 + 0.15 * t)) / (1.00 + 0.07 * dt)) ** 2)

    # Coherence peak amplitudes matched to 1.9 K (1.63/1.84), 3.7 K (1.21/1.43), 5.8 K (0.99/1.08)
    amp_left = 0.63 * np.exp(-((dt / 1.95) ** 1.15)) + 0.03 * np.exp(-((dt / 5.5) ** 1.5))
    amp_right = 0.72 * np.exp(-((dt / 2.20) ** 1.15)) + 0.04 * np.exp(-((dt / 6.0) ** 1.5))

    # Subtle lower wings for the 1.9 K and 3.7 K coherence peaks
    wing_amp = 0.065 * np.exp(-((dt / 2.6) ** 1.4))
    wing_left = wing_amp * np.exp(-((E - (-2.95)) / 1.10) ** 2)
    wing_right = (wing_amp * 1.10) * np.exp(-((E - 3.05) / 1.30) ** 2)

    # Gap dip centered near E = 0 meV:
    # 1.9 K -> ~0.22, 3.7 K -> ~0.62, 5.8 K -> ~0.67, 8.6 K -> ~0.86, 10.8/12.5 K -> ~0.96
    e_dip = 0.02 - 0.06 * np.sin(np.pi * t)
    w_dip = 0.74 + 0.055 * dt
    dip_amp = 0.36 * np.exp(-dt / 1.05) + 0.41 * np.exp(-((dt / 5.4) ** 1.8))
    v_shape = np.exp(-((np.abs(E - e_dip) / w_dip) ** (1.68 + 0.28 * t)))
    dip_term = -dip_amp * v_shape

    # Mild vertical lift at 5.8 K dip to keep 3.7 K (~0.62) and 5.8 K (~0.67) close
    mid_t_dip = -0.055 * np.exp(-((T - 5.8) / 1.55) ** 2) * np.exp(-((E - 0.0) / 0.78) ** 2)

    # Subtle slope so 12.5 K sits just below 1.0 at E=0
    asym_low = -0.032 * np.exp(-((E + 0.8) / 2.3) ** 2) * np.exp(-((T - 10.8) / 5.2) ** 2)

    y = (
        baseline
        + amp_left * np.exp(-((E - e_left) / w_left) ** 2)
        + amp_right * np.exp(-((E - e_right) / w_right) ** 2)
        + shoulder
        + wing_left
        + wing_right
        + dip_term
        + mid_t_dip
        + asym_low
    )

    # Very small deterministic measurement ripple matching authentic STM curves
    ripple = (
        0.0040 * np.sin(1.45 * E + 0.35 * T)
        + 0.0025 * np.cos(2.60 * E - 0.22 * T)
    ) * (0.60 - 0.30 * t)
    y = y + ripple

    # Pin normalization smoothly to 1.0 at both ends (E = -9 and +9 meV)
    e_norm = E / 9.0
    end_left = y[0]
    end_right = y[-1]
    corr = 0.5 * (1.0 - e_norm) * (1.0 - end_left) + 0.5 * (1.0 + e_norm) * (1.0 - end_right)
    edge_w = 0.25 + 0.75 * (e_norm ** 2)
    y = y + corr * edge_w

    return y


def _get_colors_and_cmap(n_curves: int):
    orig_colors = [
        "#3E0751",  # 1.9 K
        "#404382",  # 3.7 K
        "#40768B",  # 5.8 K
        "#51A586",  # 8.6 K
        "#90D062",  # 10.8 K
        "#FBF087",  # 12.5 K
    ]
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < n_curves:
            # Extend smoothly if palette shorter than 6
            pal = (pal * ((n_curves // len(pal)) + 1))[:n_curves]
        colors = pal[:n_curves]
    else:
        colors = orig_colors[:n_curves]

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    else:
        cmap = _make_original_heatmap_cmap()

    return colors, cmap


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "d00164.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Exact aspect ratio matching original 768 x 736 (ar = 1.0435)
    fig = plt.figure(figsize=(6.40, 6.133), dpi=240, facecolor="#FFFFFF")

    # Main axes geometry matched to original pixel ratios
    ax = fig.add_axes([0.162, 0.170, 0.782, 0.747])
    ax.set_facecolor("#FFFFFF")

    temps = [1.9, 3.7, 5.8, 8.6, 10.8, 12.5]
    E = np.linspace(-9.0, 9.0, 420)
    colors, cmap = _get_colors_and_cmap(len(temps))

    # Plot curves from lowest T to highest T (so higher T overlays lower T cleanly, matching original)
    for idx, (T, col) in enumerate(zip(temps, colors)):
        y = _baseline_and_gap(E, T)
        ax.plot(
            E,
            y,
            color=col,
            linewidth=4.1,
            solid_capstyle="round",
            solid_joinstyle="round",
            label=f"{T:.1f} K",
            zorder=2 + idx,
        )

    # Main axes limits, ticks, spines
    ax.set_xlim(-9.0, 9.0)
    ax.set_ylim(-0.18, 2.10)
    ax.set_xticks([-5, 0, 5])
    ax.set_yticks([0, 1, 2])
    ax.tick_params(
        axis="both",
        which="major",
        direction="in",
        length=6.0,
        width=0.95,
        pad=6,
        labelsize=13.0,
        color="#1A1A1A",
        labelcolor="#111111",
    )

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["bottom"].set_color("#1A1A1A")

    ax.set_xlabel("能量 (meV)", fontsize=14.2, labelpad=10, color="#111111")
    ax.set_ylabel(r"微分电导 $\mathrm{d}I/\mathrm{d}V$ (a.u.)", fontsize=14.2, labelpad=10, color="#111111")

    # Legend in lower-left matching original layout
    leg = ax.legend(
        loc="lower left",
        bbox_to_anchor=(0.04, 0.025),
        frameon=False,
        handlelength=2.15,
        handletextpad=0.65,
        labelspacing=0.42,
        fontsize=12.6,
    )
    for line in leg.get_lines():
        line.set_linewidth(3.9)
    for text in leg.get_texts():
        text.set_color("#111111")

    # Panel label "f" at top-left outside axes
    fig.text(0.058, 0.905, "f", fontsize=17.5, fontweight="bold", color="#000000", ha="left", va="bottom")

    # Inset 2D T-E heatmap (lower right, exact matched box)
    ax_in = fig.add_axes([0.720, 0.286, 0.222, 0.264])

    T_grid = np.linspace(1.8, 12.6, 160)
    E_grid = np.linspace(-9.0, 9.0, 260)
    Z = np.empty((len(T_grid), len(E_grid)), dtype=float)
    for i, Tg in enumerate(T_grid):
        Z[i, :] = _baseline_and_gap(E_grid, float(Tg))

    # Map values smoothly onto [0.20, 1.85] matching original heatmap contrast
    vmin, vmax = 0.20, 1.85
    ax_in.imshow(
        Z,
        origin="lower",
        extent=[-9.0, 9.0, 1.8, 12.6],
        aspect="auto",
        cmap=cmap,
        vmin=vmin,
        vmax=vmax,
        interpolation="bicubic",
    )

    ax_in.set_xlim(-9.0, 9.0)
    ax_in.set_ylim(1.8, 12.6)
    ax_in.set_xticks([-5, 0, 5])
    ax_in.set_yticks([5, 10])
    ax_in.yaxis.set_minor_locator(MultipleLocator(1.0))

    ax_in.tick_params(
        axis="both",
        which="major",
        direction="in",
        length=4.5,
        width=0.8,
        pad=3.5,
        labelsize=10.2,
        color="#1A1A1A",
        labelcolor="#111111",
    )
    ax_in.tick_params(
        axis="y",
        which="minor",
        direction="in",
        length=2.6,
        width=0.65,
        color="#1A1A1A",
    )
    for side in ("top", "right", "left", "bottom"):
        ax_in.spines[side].set_linewidth(0.75)
        ax_in.spines[side].set_color("#1A1A1A")

    ax_in.set_xlabel(r"能量 $E$ (meV)", fontsize=10.6, labelpad=3.0, color="#111111")
    ax_in.set_ylabel(r"温度 $T$ (K)", fontsize=10.6, labelpad=2.5, color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
