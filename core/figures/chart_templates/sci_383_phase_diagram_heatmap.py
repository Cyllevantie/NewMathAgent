import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_phase_cmap() -> matplotlib.colors.Colormap:
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)
    # Sampled directly from reference phase map (pale cream-yellow -> mint -> cyan -> blue -> deep indigo)
    stops = [
        (0.00, "#FDFEDD"),
        (0.12, "#F4FBC6"),
        (0.24, "#DDF1C1"),
        (0.36, "#B9E4C5"),
        (0.46, "#83CECB"),
        (0.50, "#63C0CE"),
        (0.57, "#4CA6CC"),
        (0.66, "#4E84BC"),
        (0.74, "#4F71B3"),
        (0.84, "#4E5EA8"),
        (0.94, "#414F88"),
        (1.00, "#394A7A"),
    ]
    return LinearSegmentedColormap.from_list("ref_phase_ylgnbu", stops, N=512)


def _compute_phase_field(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Analytic phase field theta_1(g/gamma, (omega_d - omega)/gamma) with:
    - hyperbolic 2pi wrap locus: (x + 1)^2 - 4 y^2 = 2 (vertices X_2, X_1 = -1 +- sqrt(2))
    - horizontal branch cut along y = 0 for x <= 1
    - topological phase singularity PS_1 at (1, 0)
    """
    H = (x + 1.0) ** 2 - 4.0 * y**2 - 2.0
    # Smoothly transition from (x - 1) near y = 0 (fixing PS_1 at (1, 0)) to negative real axis on H = 0
    # while opening a bright cyan fan near PS_1 and matching top-blue / bottom-green gradients
    re_part = (
        (x - 1.0) * np.exp(-3.2 * y**2)
        - 0.85 * y**2
        - 0.25 * H * (1.0 - np.exp(-0.30 * y**2))
    )
    im_part = -0.34 * y * H
    theta = np.arctan2(im_part, re_part)
    # Normalize theta in [-pi, pi] to [0, 1]
    return (theta + np.pi) / (2.0 * np.pi)


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        pal = get_palette("auto")
        dash_color = pal[0]
        x2_color = pal[0]
        x1_color = pal[1] if len(pal) > 1 else pal[0]
    else:
        dash_color = "#C03A3B"
        x2_color = "#C03A3B"
        x1_color = "#2E6FB2"

    cmap = _build_phase_cmap()

    # Figure geometry matched to reference 910 x 503 (ar = 1.809)
    fig = plt.figure(figsize=(9.10, 5.03), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.137, 0.215, 0.811, 0.688])

    nx, ny = 1200, 720
    xs = np.linspace(-4.0, 2.0, nx)
    ys = np.linspace(-2.20, 2.20, ny)
    XX, YY = np.meshgrid(xs, ys)
    field = _compute_phase_field(XX, YY)

    ax.imshow(
        field,
        origin="lower",
        extent=[-4.0, 2.0, -2.20, 2.20],
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
        zorder=1,
    )

    # Dashed phase-jump curves
    dash_style = (0, (3.1, 2.3))
    # Horizontal line along y = 0 from x = -4 to PS_1 (x = 1)
    ax.plot(
        [-4.0, 1.0],
        [0.0, 0.0],
        color=dash_color,
        linestyle=dash_style,
        linewidth=2.3,
        zorder=4,
    )

    # Hyperbola branches (x + 1)^2 - 4 y^2 = 2
    t = np.linspace(-1.40, 1.40, 700)
    x_right = -1.0 + np.sqrt(2.0 + 4.0 * t**2)
    x_left = -1.0 - np.sqrt(2.0 + 4.0 * t**2)
    mask_r = (x_right >= -4.0) & (x_right <= 2.0)
    mask_l = (x_left >= -4.0) & (x_left <= 2.0)
    ax.plot(
        x_right[mask_r],
        t[mask_r],
        color=dash_color,
        linestyle=dash_style,
        linewidth=2.3,
        zorder=4,
    )
    ax.plot(
        x_left[mask_l],
        t[mask_l],
        color=dash_color,
        linestyle=dash_style,
        linewidth=2.3,
        zorder=4,
    )

    # Bullseye markers at X_2 and X_1
    x2 = -np.sqrt(2.0) - 1.0
    x1 = np.sqrt(2.0) - 1.0
    for xv, col in [(x2, x2_color), (x1, x1_color)]:
        ax.scatter([xv], [0.0], s=145, facecolor=col, edgecolor="#FFFFFF", linewidth=1.2, zorder=6)
        ax.scatter([xv], [0.0], s=60, facecolor=col, edgecolor="#FFFFFF", linewidth=1.0, zorder=7)

    # Annotations inside plot
    ax.text(
        -3.76,
        1.78,
        r"$\theta_1,\,\Omega = 0$",
        color="#FFFFFF",
        fontsize=14.5,
        ha="left",
        va="center",
        zorder=8,
    )

    ax.text(
        x2 + 0.02,
        0.50,
        r"$X_2$",
        color="#FFFFFF",
        fontsize=14.5,
        ha="center",
        va="center",
        zorder=8,
    )
    ax.text(
        x1 - 0.14,
        0.38,
        r"$X_1$",
        color="#FFFFFF",
        fontsize=14.5,
        ha="center",
        va="center",
        zorder=8,
    )

    # Arrows & labels pointing to X_2 and X_1
    ax.annotate(
        "",
        xy=(x2, -0.17),
        xytext=(x2, -0.82),
        arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.45", color="#000000", lw=1.4),
        zorder=8,
    )
    ax.text(
        x2,
        -0.93,
        r"$-\sqrt{2}-1$",
        color="#000000",
        fontsize=14.0,
        ha="center",
        va="top",
        zorder=8,
    )

    ax.annotate(
        "",
        xy=(x1, -0.17),
        xytext=(x1, -0.82),
        arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.45", color="#000000", lw=1.4),
        zorder=8,
    )
    ax.text(
        x1,
        -0.93,
        r"$\sqrt{2}-1$",
        color="#000000",
        fontsize=14.0,
        ha="center",
        va="top",
        zorder=8,
    )

    # Phase singularity PS_1 arrow & localized Chinese label
    ax.annotate(
        "",
        xy=(1.0, 0.03),
        xytext=(1.0, 0.96),
        arrowprops=dict(arrowstyle="-|>,head_width=0.24,head_length=0.48", color="#666666", lw=1.8),
        zorder=8,
    )
    ax.text(
        1.0,
        1.56,
        "相位奇点",
        color="#FFFFFF",
        fontsize=14.5,
        ha="center",
        va="center",
        zorder=8,
    )
    ax.text(
        1.0,
        1.14,
        r"$\mathrm{PS}_1$",
        color="#FFFFFF",
        fontsize=14.5,
        ha="center",
        va="center",
        zorder=8,
    )

    # Axes formatting
    ax.set_xlim(-4.0, 2.0)
    ax.set_ylim(-2.20, 2.20)
    ax.set_xticks([-4, -3, -2, -1, 0, 1, 2])
    ax.set_xticklabels([r"$-4$", "", r"$-2$", "", r"$0$", "", r"$2$"], fontsize=14.0)
    ax.set_yticks([-2, 0, 2])
    ax.set_yticklabels([r"$-2$", r"$0$", r"$2$"], fontsize=14.0)

    ax.tick_params(
        axis="both",
        which="major",
        direction="in",
        top=False,
        right=False,
        length=6.0,
        width=1.05,
        pad=7,
        color="#000000",
    )
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#000000")
        spine.set_linewidth(1.15)

    ax.set_xlabel(r"$g/\gamma$", fontsize=16.0, labelpad=8, color="#000000")
    ax.set_ylabel(r"$(\omega_{\mathrm{d}} - \omega)/\gamma$", fontsize=16.0, labelpad=10, color="#000000")

    # Panel label 'c'
    fig.text(0.068, 0.892, "c", fontsize=20, fontweight="bold", color="#000000", ha="center", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
