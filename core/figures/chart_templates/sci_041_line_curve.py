import os
import sys
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D

# Compatible import of NewMathAgent plot_utils
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

try:
    from core.figures.plot_utils import get_colormap  # noqa: E402
except Exception:
    get_colormap = None

# Typography & export settings
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_curve_colors(n_curves: int) -> list:
    """Resolve 13-step curve gradient.

    Defaults to the exact pixel-sampled olive-gold -> deep grass-green
    gradient of the reference figure. Switches dynamically when
    NMA_FIG_CMAP / NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS are set.
    """
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        if get_colormap is not None:
            try:
                cmap = get_colormap(cmap_env)
            except Exception:
                cmap = plt.get_cmap(cmap_env)
        else:
            cmap = plt.get_cmap(cmap_env)
        return [cmap(t) for t in np.linspace(0.08, 0.92, n_curves)]

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 2:
            stops = pal[: min(len(pal), 6)]
            cmap = LinearSegmentedColormap.from_list("nma_palette_grad", stops)
            return [cmap(t) for t in np.linspace(0.0, 1.0, n_curves)]
        return [pal[0]] * n_curves

    # Exact pixel-sampled gradient from reference (bottom 2.7 Å -> top 5.1 Å)
    cmap = LinearSegmentedColormap.from_list(
        "ref_olive_grass",
        ["#B2B200", "#8FA800", "#6B9E00", "#479400", "#248A00"],
    )
    return [cmap(t) for t in np.linspace(0.0, 1.0, n_curves)]


def _generate_curves() -> list:
    """Generate 13 smooth, strictly convex potential-energy curves.

    Evaluated strictly within each curve's [z_left, z_right] domain where
    V ∈ [V_min, 60.0], eliminating any polynomial extrapolation artefacts.
    """
    from scipy.interpolate import PchipInterpolator

    # Anchored (z, V) points calibrated from the reference envelope
    # Ordered from R = 2.7 Å (bottom olive-yellow) to 5.1 Å (top grass green)
    specs = [
        # 2.7 Å — symmetric Zundel-like well
        ([-0.308, -0.290, -0.262, -0.223, -0.179, -0.138, -0.097, -0.050, 0.000,
           0.050,  0.097,  0.138,  0.179,  0.223,  0.262,  0.290,  0.308],
         [ 60.0,   50.0,   35.0,   20.0,   10.0,    5.0,    2.0,    0.45,  0.0,
            0.45,   2.0,    5.0,   10.0,   20.0,   35.0,   50.0,   60.0]),
        # 2.9 Å
        ([-0.312, -0.292, -0.262, -0.220, -0.175, -0.130, -0.092, -0.060, 0.000,
           0.050,  0.100,  0.145,  0.195,  0.242,  0.278,  0.298],
         [ 60.0,   49.2,   34.4,   19.6,   10.0,    5.2,    3.5,    3.2,   4.1,
            5.6,    8.0,   12.0,   20.5,   35.2,   50.2,   60.0]),
        # 3.1 Å
        ([-0.314, -0.295, -0.264, -0.220, -0.175, -0.135, -0.102, -0.055, 0.000,
           0.050,  0.100,  0.150,  0.200,  0.242,  0.271,  0.285],
         [ 60.0,   49.8,   35.2,   20.8,   12.6,    9.5,    8.6,    9.4,  11.0,
           13.2,   16.3,   21.2,   29.8,   44.5,   54.8,   60.0]),
        # 3.3 Å
        ([-0.316, -0.297, -0.266, -0.224, -0.180, -0.140, -0.110, -0.055, 0.000,
           0.050,  0.100,  0.150,  0.200,  0.238,  0.262,  0.273],
         [ 60.0,   50.6,   37.2,   24.4,   17.2,   15.0,   14.8,   16.3,  18.8,
           21.6,   24.8,   30.0,   38.2,   50.0,   56.8,   60.0]),
        # 3.5 Å
        ([-0.318, -0.298, -0.268, -0.228, -0.186, -0.150, -0.125, -0.055, 0.000,
           0.050,  0.100,  0.150,  0.200,  0.234,  0.258],
         [ 60.0,   51.4,   39.2,   28.2,   22.5,   20.4,   20.3,   22.4,  25.4,
           28.4,   31.7,   37.0,   44.5,   53.4,   60.0]),
        # 3.7 Å
        ([-0.318, -0.299, -0.270, -0.232, -0.194, -0.158, -0.132, -0.055, 0.000,
           0.050,  0.100,  0.150,  0.198,  0.226,  0.244],
         [ 60.0,   52.0,   40.6,   30.8,   26.2,   24.4,   24.4,   27.2,  30.7,
           33.8,   37.2,   42.5,   49.4,   55.8,   60.0]),
        # 3.9 Å
        ([-0.317, -0.298, -0.270, -0.236, -0.200, -0.165, -0.132, -0.055, 0.000,
           0.050,  0.100,  0.150,  0.195,  0.229],
         [ 60.0,   52.6,   42.0,   33.0,   28.8,   26.8,   27.3,   30.6,  34.7,
           38.2,   41.8,   47.2,   53.6,   60.0]),
        # 4.1 Å
        ([-0.316, -0.297, -0.270, -0.238, -0.204, -0.170, -0.132, -0.055, 0.000,
           0.050,  0.100,  0.150,  0.188,  0.212],
         [ 60.0,   53.2,   43.4,   35.0,   31.0,   29.2,   30.0,   33.8,  38.2,
           41.9,   45.7,   51.4,   56.8,   60.0]),
        # 4.3 Å
        ([-0.314, -0.296, -0.270, -0.240, -0.208, -0.173, -0.132, -0.055, 0.000,
           0.050,  0.100,  0.150,  0.192],
         [ 60.0,   53.6,   44.8,   37.2,   33.8,   32.2,   33.0,   37.1,  41.5,
           45.3,   49.2,   55.0,   60.0]),
        # 4.5 Å
        ([-0.312, -0.294, -0.270, -0.242, -0.212, -0.176, -0.132, -0.055, 0.000,
           0.050,  0.100,  0.145,  0.167],
         [ 60.0,   54.0,   46.2,   39.6,   36.6,   35.2,   36.2,   40.6,  45.2,
           49.2,   53.2,   57.8,   60.0]),
        # 4.7 Å
        ([-0.310, -0.292, -0.268, -0.244, -0.214, -0.178, -0.132, -0.055, 0.000,
           0.050,  0.100,  0.138],
         [ 60.0,   54.4,   47.4,   41.6,   39.0,   38.0,   39.1,   43.6,  48.4,
           52.4,   56.3,   60.0]),
        # 4.9 Å
        ([-0.307, -0.290, -0.268, -0.246, -0.216, -0.180, -0.132, -0.055, 0.000,
           0.050,  0.100,  0.111],
         [ 60.0,   54.8,   48.4,   43.2,   40.6,   39.4,   40.7,   45.8,  50.9,
           55.0,   59.1,   60.0]),
        # 5.1 Å — asymmetric Eigen-like well
        ([-0.304, -0.288, -0.266, -0.246, -0.216, -0.181, -0.132, -0.055, 0.000,
           0.050,  0.100,  0.103],
         [ 60.0,   55.0,   49.0,   44.0,   41.2,   39.9,   41.3,   46.4,  51.6,
           55.7,   59.8,   60.0]),
    ]

    result = []
    for zp, vp in specs:
        zp_arr = np.asarray(zp, dtype=float)
        vp_arr = np.asarray(vp, dtype=float)
        interp = PchipInterpolator(zp_arr, vp_arr)
        z_fine = np.linspace(zp_arr[0], zp_arr[-1], 600)
        v_fine = interp(z_fine)
        # Smooth tiny second-derivative steps so every well bottom is silk-smooth
        kernel = np.exp(-0.5 * (np.linspace(-2.2, 2.2, 31)) ** 2)
        kernel /= kernel.sum()
        v_pad = np.pad(v_fine, (15, 15), mode="edge")
        v_smooth = np.convolve(v_pad, kernel, mode="valid")
        # Preserve smooth curve endpoints hitting V=60.0 cleanly
        v_smooth[0] = 60.0
        v_smooth[-1] = 60.0
        result.append((z_fine, v_smooth))
    return result


def main():
    # Match reference image aspect ratio: 852 x 723 -> 1.1784
    fig = plt.figure(figsize=(6.40, 5.43), dpi=240, facecolor="#FFFFFF")
    # Match measured reference box margins (L=0.094, R=0.952, B=0.169, T=0.934)
    ax = fig.add_axes([0.095, 0.165, 0.857, 0.768])
    ax.set_facecolor("#FFFFFF")

    r_vals = np.round(np.arange(2.7, 5.11, 0.2), 1)
    colors = _resolve_curve_colors(len(r_vals))
    curves = _generate_curves()

    # Background solid grid lines (#B8B9B6) behind curves
    ax.set_axisbelow(True)
    ax.grid(True, which="major", linestyle="-", linewidth=0.80, color="#B8B9B6", zorder=0)

    # Plot curves from bottom (2.7 Å) to top (5.1 Å)
    for i, (z_c, v_c) in enumerate(curves):
        ax.plot(
            z_c,
            v_c,
            color=colors[i],
            linewidth=2.05,
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=2 + i * 0.05,
        )

    # Diagonal state-transition arrow pointing up-left across the curve family
    ax.annotate(
        "",
        xy=(-0.115, 48.0),
        xytext=(0.118, 5.3),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.52,head_width=0.22",
            color="#6A6A67",
            linewidth=2.05,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=15,
    )

    # Generalized Chinese regime labels in muted slate gray matching original
    ax.text(
        -0.145,
        50.2,
        "偏心单阱态",
        fontsize=11.6,
        fontweight="normal",
        color="#666663",
        ha="center",
        va="bottom",
        zorder=16,
    )
    ax.text(
        0.162,
        1.10,
        "中心对称态",
        fontsize=11.2,
        fontweight="normal",
        color="#666663",
        ha="center",
        va="bottom",
        bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.6, alpha=0.88),
        zorder=16,
    )

    # Panel identifier "d" in heavy bold sans-serif at top-left
    ax.text(
        0.018,
        0.968,
        "d",
        transform=ax.transAxes,
        fontsize=19.8,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
        zorder=17,
    )

    # Legend inside the right region: reversed order so 5.1 Å is on top
    handles = [
        Line2D([0], [0], color=colors[i], linewidth=2.15, solid_capstyle="butt")
        for i in range(len(r_vals) - 1, -1, -1)
    ]
    labels = [f"{r_vals[i]:.1f} Å" for i in range(len(r_vals) - 1, -1, -1)]
    leg = ax.legend(
        handles,
        labels,
        title=r"$R_{\mathrm{const}}$",
        loc="lower right",
        bbox_to_anchor=(0.980, 0.066),
        frameon=True,
        fancybox=False,
        framealpha=1.0,
        facecolor="#FFFFFF",
        edgecolor="#C2C3C0",
        borderpad=0.48,
        labelspacing=0.33,
        handlelength=1.70,
        handletextpad=0.58,
        fontsize=7.6,
        title_fontsize=8.2,
    )
    leg.get_frame().set_linewidth(1.55)
    leg.set_zorder(20)

    # Axes limits, ticks, and spines
    ax.set_xlim(-0.45, 0.45)
    ax.set_ylim(0.0, 60.0)

    xticks = [-0.4, -0.3, -0.2, -0.1, 0.0, 0.1, 0.2, 0.3, 0.4]
    ax.set_xticks(xticks)
    ax.set_xticklabels(["−0.4", "−0.3", "−0.2", "−0.1", "0", "0.1", "0.2", "0.3", "0.4"])

    yticks = [0, 10, 20, 30, 40, 50, 60]
    ax.set_yticks(yticks)
    ax.set_yticklabels(["0", "10", "20", "30", "40", "50", "60"])

    # Inward black ticks only on left & bottom axes
    ax.tick_params(
        axis="both",
        which="major",
        direction="in",
        top=False,
        right=False,
        bottom=True,
        left=True,
        length=6.4,
        width=0.95,
        pad=6.8,
        labelsize=11.4,
        colors="#000000",
    )

    # Clean black frame around all 4 sides
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#000000")
        spine.set_linewidth(0.95)

    # Generalized Chinese physics x-axis label (no y-label, matching original 1:1)
    ax.set_xlabel(r"广义位移坐标，$z$ (Å)", fontsize=12.8, labelpad=10.0, color="#000000")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00041.png")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
