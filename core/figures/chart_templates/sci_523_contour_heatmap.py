"""1:1 replication of d00523: dual-panel 2D polarization contour heatmap."""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Parula-like exact stops sampled from the reference colorbar (-1.0 -> +1.0)
_PARULA_STOPS = [
    (0.00, "#3D26B2"),
    (0.10, "#3148D3"),
    (0.20, "#2368E5"),
    (0.30, "#1487DD"),
    (0.40, "#0DA4C9"),
    (0.50, "#1EB4A6"),
    (0.60, "#4EC17B"),
    (0.70, "#90C64D"),
    (0.80, "#D3BE2F"),
    (0.90, "#F6CF23"),
    (1.00, "#F9FA19"),
]


def _resolve_colormap_and_markers():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    is_recolor = bool(pal_env or custom_env)

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    elif is_recolor:
        pal = get_palette("auto")
        stops = pal[: min(len(pal), 6)] if len(pal) >= 2 else ["#3730B6", "#F8F71F"]
        cmap = LinearSegmentedColormap.from_list("recolor_cmap", stops, N=512)
    else:
        cmap = LinearSegmentedColormap.from_list("parula_exact", _PARULA_STOPS, N=512)

    if is_recolor:
        pal = get_palette("auto")
        red_color = pal[0]
        dark_color = pal[1] if len(pal) > 1 else "#1F2937"
    else:
        red_color = "#F40808"
        dark_color = "#050505"

    return cmap, red_color, dark_color


def _field(theta_deg: np.ndarray, phi_deg: np.ndarray, sign: float) -> np.ndarray:
    """Normalized intensity difference Delta I for +/-45 deg linear polarization state."""
    th = np.deg2rad(theta_deg)
    ph = np.deg2rad(phi_deg)
    return sign * (-(np.cos(2.0 * th) ** 2) * np.sin(4.0 * ph) + 0.5 * np.sin(4.0 * th) * np.cos(4.0 * ph))


def _add_pill_badge(ax, text: str, x_center: float = 0.770, y_center: float = 0.842):
    """Draw a stadium-shaped white badge with thick black outline inside the axes."""
    w = 0.380
    h = 0.162
    pad = 0.0
    patch = FancyBboxPatch(
        (x_center - w / 2, y_center - h / 2),
        w,
        h,
        boxstyle=f"round,pad={pad},rounding_size={h / 2}",
        transform=ax.transAxes,
        facecolor="#FFFFFF",
        edgecolor="#000000",
        linewidth=2.8,
        zorder=7,
        clip_on=False,
    )
    ax.add_patch(patch)
    ax.text(
        x_center,
        y_center - 0.004,
        text,
        transform=ax.transAxes,
        ha="center",
        va="center",
        fontsize=13.5,
        fontweight="normal",
        color="#111111",
        zorder=8,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, red_color, dark_color = _resolve_colormap_and_markers()

    fig = plt.figure(figsize=(5.24, 9.06), facecolor="#FFFFFF")

    # Panel geometry matched closely to the reference aspect (524 x 906, AR=0.5784)
    ax_top = fig.add_axes([0.160, 0.606, 0.525, 0.326])
    ax_bot = fig.add_axes([0.160, 0.146, 0.525, 0.326])
    cax = fig.add_axes([0.768, 0.350, 0.068, 0.340])

    # High-resolution evaluation grid over [0, 180] x [0, 180] degrees
    theta = np.linspace(0.0, 180.0, 401)
    phi = np.linspace(0.0, 180.0, 401)
    TH, PH = np.meshgrid(theta, phi)

    # Even number of boundary points keeps 0.0 centered inside the middle cyan band
    levels = np.linspace(-1.0, 1.0, 22)

    panels = [
        (ax_top, +1.0, "偏振" + r"$_{+45^\circ}$"),
        (ax_bot, -1.0, "偏振" + r"$_{-45^\circ}$"),
    ]

    cf_ref = None
    for ax, sign, badge_text in panels:
        Z = _field(TH, PH, sign)
        cf = ax.contourf(TH, PH, Z, levels=levels, cmap=cmap, vmin=-1.0, vmax=1.0, extend="neither")
        ax.contour(TH, PH, Z, levels=levels, colors="#000000", linewidths=1.45, linestyles="solid")
        cf_ref = cf

        # Reference marker crosses
        ax.plot(
            [90.0, 90.0],
            [157.5, 112.5],
            linestyle="none",
            marker="x",
            markersize=12.0,
            markeredgewidth=4.0,
            color=red_color,
            zorder=6,
        )
        ax.plot(
            [45.0, 135.0],
            [112.5, 112.5],
            linestyle="none",
            marker="x",
            markersize=12.0,
            markeredgewidth=4.0,
            color=dark_color,
            zorder=6,
        )

        ax.set_xlim(0.0, 180.0)
        ax.set_ylim(0.0, 180.0)
        ticks = [0, 45, 90, 135, 180]
        ax.set_xticks(ticks)
        ax.set_yticks(ticks)
        ax.set_xticklabels([str(t) for t in ticks], rotation=45, ha="right", rotation_mode="anchor", fontsize=14.5)
        ax.set_yticklabels([str(t) for t in ticks], fontsize=14.5)

        ax.tick_params(axis="both", which="major", direction="out", length=0, pad=6, colors="#222222")
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_linewidth(0.8)
            sp.set_edgecolor("#222222")

        _add_pill_badge(ax, badge_text)

    # Bottom x-axis label only (matches original)
    ax_bot.set_xlabel("波片角 " + r"$\theta\ (^\circ)$", fontsize=15.0, labelpad=10, color="#222222")

    # Shared vertical colorbar
    cbar = fig.colorbar(cf_ref, cax=cax, orientation="vertical")
    cbar.set_ticks([-1.0, -0.5, 0.0, 0.5])
    cbar.set_ticklabels(["-1.0", "-0.5", "0", "0.5"])
    cbar.ax.tick_params(axis="y", direction="in", length=4.5, width=0.9, pad=5, labelsize=14.5, colors="#222222")
    cbar.outline.set_linewidth(0.95)
    cbar.outline.set_edgecolor("#222222")

    # Colorbar title above bar
    cax.text(
        0.5,
        1.035,
        r"$\Delta I$",
        transform=cax.transAxes,
        ha="center",
        va="bottom",
        fontsize=15.5,
        color="#222222",
    )

    # Keep exact figure aspect ratio consistent with target PNG
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
