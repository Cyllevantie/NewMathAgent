import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colormap():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_env and cmap_env.lower() != "viridis":
        return plt.get_cmap(cmap_env)
    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 3:
            return mcolors.LinearSegmentedColormap.from_list("nma_theme_grad", pal[: min(6, len(pal))])
    if cmap_env:
        return plt.get_cmap(cmap_env)

    # Exact viridis colormap matching the reference trace progression
    return plt.get_cmap("viridis")


def _generate_curves():
    """Synthesize 19 vertically offset two-mode interferogram traces across optimization epochs."""
    x = np.linspace(0.0, 7.5, 420)
    n_curves = 19
    epochs = np.linspace(0.0, 180.0, n_curves)

    # Baseline offsets (curve 0 bottom -> curve 18 top)
    baselines = np.array([
        1.43, 1.97, 2.51, 3.01, 3.51,
        4.00, 4.50, 4.98, 5.47, 5.96,
        6.45, 6.94, 7.44, 7.94, 8.45,
        8.96, 9.47, 9.98, 10.50,
    ])
    # Fringe visibility/amplitude (strongest at epoch 0, decaying as coherence decreases)
    amplitudes = np.array([
        0.52, 0.34, 0.16, 0.15, 0.14,
        0.125, 0.12, 0.115, 0.105, 0.10,
        0.09, 0.085, 0.078, 0.068, 0.056,
        0.048, 0.042, 0.036, 0.032,
    ])
    # Phase of the maximum (radians) evolving smoothly through a phase flip near curve 2-3
    peak_x = np.array([
        2.76, 2.32, 3.45, 4.68, 4.95,
        5.12, 5.28, 5.48, 5.66, 5.84,
        5.96, 6.04, 6.10, 6.14, 6.16,
        6.18, 6.18, 6.18, 6.18,
    ])
    # Subtle wavenumber modulation (close to 2*pi period)
    omegas = np.linspace(1.01, 0.99, n_curves)

    curves = []
    for k in range(n_curves):
        y = baselines[k] + amplitudes[k] * np.cos(omegas[k] * (x - peak_x[k]))
        curves.append(y)
    return x, epochs, np.asarray(curves)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _resolve_colormap()
    norm = mcolors.Normalize(vmin=0.0, vmax=180.0)
    x, epochs, curves = _generate_curves()

    fig = plt.figure(figsize=(3.92, 7.85), facecolor="#FFFFFF")
    ax = fig.add_axes([0.275, 0.084, 0.575, 0.878])
    ax.set_facecolor("#FFFFFF")

    # Plot stacked interferogram traces from bottom (epoch 0) to top (epoch 180)
    for k in range(len(epochs)):
        color = cmap(norm(epochs[k]))
        ax.plot(
            x,
            curves[k],
            color=color,
            linewidth=2.35,
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=2 + k * 0.05,
        )

    # Axes limits, ticks, labels
    ax.set_xlim(0.0, 7.5)
    ax.set_ylim(0.82, 11.88)
    ax.set_xticks([0, 5])
    ax.set_xticklabels(["0", "5"], fontsize=11.0, color="#1F1F1F")
    ax.set_yticks([2, 4, 6, 8, 10])
    ax.set_yticklabels(["2", "4", "6", "8", "10"], fontsize=11.0, color="#1F1F1F")
    ax.tick_params(axis="both", which="major", direction="out", length=4.2, width=0.88, color="#222222", pad=4.5)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(0.88)
        spine.set_color("#222222")

    ax.set_xlabel("相位偏移 (rad)", fontsize=12.5, color="#1F1F1F", labelpad=9.0)
    ax.set_ylabel("双模干涉信号强度 (a.u.)", fontsize=12.5, color="#1F1F1F", labelpad=10.0)

    # Inset horizontal colorbar at top of axes
    cax = fig.add_axes([0.345, 0.892, 0.435, 0.024])
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array([])
    cbar = fig.colorbar(sm, cax=cax, orientation="horizontal")
    cbar.outline.set_linewidth(0.75)
    cbar.outline.set_edgecolor("#222222")
    cbar.set_ticks([0, 150])
    cbar.set_ticklabels(["0", "150"])
    cbar.ax.tick_params(axis="x", which="major", length=0, pad=3.5, labelsize=10.8, colors="#1F1F1F")
    cax.set_title("优化轮次", fontsize=12.2, color="#1F1F1F", pad=5.5)

    # Right-side vertical coherence gradient arrow and text
    ax.text(
        1.082,
        0.015,
        "相干性更强",
        transform=ax.transAxes,
        rotation=90,
        ha="center",
        va="bottom",
        fontsize=12.2,
        color="#1F1F1F",
        clip_on=False,
    )
    ax.text(
        1.082,
        0.985,
        "相干性更弱",
        transform=ax.transAxes,
        rotation=90,
        ha="center",
        va="top",
        fontsize=12.2,
        color="#1F1F1F",
        clip_on=False,
    )
    ax.annotate(
        "",
        xy=(1.082, 0.830),
        xytext=(1.082, 0.170),
        xycoords="axes fraction",
        textcoords="axes fraction",
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.52,head_width=0.28",
            color="#1F1F1F",
            lw=1.80,
            shrinkA=0,
            shrinkB=0,
        ),
        annotation_clip=False,
    )

    # Panel identifier "i" aligned with top spine at left margin
    fig.text(0.088, 0.935, "i", fontsize=18.0, fontweight="bold", color="#111111", ha="left", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
