# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.lines as mlines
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
    """Resolve discrete pair colors with theme-recolor support."""
    default_mag = "#0D0BFF"
    default_phase = "#FA1E20"
    if os.environ.get("NMA_FIG_CUSTOM_COLORS") or os.environ.get("NMA_FIG_PALETTE"):
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            return pal[0], pal[1]
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return cmap(0.18), cmap(0.82)
    return default_mag, default_phase


def _synth_panel_curves(x, params):
    """Unified complex resonance transfer model: E(x) = [kappa - i*sin(theta)] * exp(i*tilt)."""
    x0 = params["x0"]
    kappa = params["kappa"]
    w_left = params["w_left"]
    w_right = params["w_right"]
    scale = params["scale"]
    phase_bias = params["phase_bias"]
    phase_tilt = params["phase_tilt"]
    phase_gain = params["phase_gain"]
    amp_tilt = params.get("amp_tilt", 0.0)

    dx = x - x0
    # Smooth transition between left/right phase velocities so minima have zero slope kink
    w = 0.5 * (w_left + w_right) + 0.5 * (w_right - w_left) * np.tanh(dx / 0.12)
    theta = w * dx
    s = np.sin(theta)

    # Smooth amplitude and phase from complex pole-zero interference response
    raw_mag = np.sqrt(kappa ** 2 + s ** 2)
    mag = raw_mag * scale + amp_tilt * dx
    mag = np.clip(mag, 0.0, 1.02)

    raw_phase = -np.arctan2(s, kappa)
    phase = raw_phase * phase_gain + phase_bias + phase_tilt * dx
    return mag, phase


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_mag, c_phase = _resolve_colors()

    # Exact aspect ratio matching reference image (807 x 1203, AR = 0.6708)
    fig_w, fig_h = 4.8, 7.155
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Panel geometry matched to reference layout
    left = 0.180
    right = 0.795
    bottom = 0.046
    top = 0.928
    nrows = 6
    gap = 0.028
    ax_h = (top - bottom - (nrows - 1) * gap) / nrows

    x = np.linspace(0.0, 1.0, 600)

    # Six modulation frequency conditions: f_mod / f_rep = 0.2, 0.5, 1.0, 1.5, 2.0, 2.5
    panels = [
        dict(
            label=r"$f_{\mathrm{mod}} = 2\ \mathrm{GHz} = f_{\mathrm{rep}}/5$",
            text_y=0.19,
            x0=-0.60,
            kappa=0.96,
            w_left=0.45,
            w_right=0.22,
            scale=1.01,
            amp_tilt=0.0,
            phase_bias=0.055 * np.pi,
            phase_tilt=-0.05 * np.pi,
            phase_gain=0.12,
        ),
        dict(
            label=r"$f_{\mathrm{mod}} = 5\ \mathrm{GHz} = f_{\mathrm{rep}}/2$",
            text_y=0.17,
            x0=-0.26,
            kappa=0.77,
            w_left=0.75,
            w_right=0.52,
            scale=1.04,
            amp_tilt=0.0,
            phase_bias=0.10 * np.pi,
            phase_tilt=-0.075 * np.pi,
            phase_gain=0.24,
        ),
        dict(
            label=r"$f_{\mathrm{mod}} = 10\ \mathrm{GHz} = f_{\mathrm{rep}}$",
            text_y=0.10,
            x0=0.14,
            kappa=0.42,
            w_left=1.55,
            w_right=1.78,
            scale=0.93,
            amp_tilt=0.0,
            phase_bias=0.14 * np.pi,
            phase_tilt=-0.16 * np.pi,
            phase_gain=0.52,
        ),
        dict(
            label=r"$f_{\mathrm{mod}} = 15\ \mathrm{GHz} = 1.5f_{\mathrm{rep}}$",
            text_y=0.06,
            x0=0.38,
            kappa=0.31,
            w_left=2.55,
            w_right=2.55,
            scale=0.955,
            amp_tilt=0.0,
            phase_bias=0.025 * np.pi,
            phase_tilt=-0.14 * np.pi,
            phase_gain=0.92,
        ),
        dict(
            label=r"$f_{\mathrm{mod}} = 20\ \mathrm{GHz} = 2f_{\mathrm{rep}}$",
            text_y=0.05,
            x0=0.515,
            kappa=0.20,
            w_left=3.10,
            w_right=2.30,
            scale=0.985,
            amp_tilt=-0.01,
            phase_bias=-0.005 * np.pi,
            phase_tilt=-0.065 * np.pi,
            phase_gain=1.02,
        ),
        dict(
            label=r"$f_{\mathrm{mod}} = 25\ \mathrm{GHz} = 2.5f_{\mathrm{rep}}$",
            text_y=0.04,
            x0=0.608,
            kappa=0.165,
            w_left=3.62,
            w_right=3.02,
            scale=0.988,
            amp_tilt=-0.015,
            phase_bias=0.0 * np.pi,
            phase_tilt=-0.165 * np.pi,
            phase_gain=1.03,
        ),
    ]

    for i, p in enumerate(panels):
        y0 = top - (i + 1) * ax_h - i * gap
        ax = fig.add_axes([left, y0, right - left, ax_h])
        ax2 = ax.twinx()

        mag, phase = _synth_panel_curves(x, p)

        # Plot blue solid magnitude curve (left axis) and red dashed phase curve (right axis)
        ax.plot(x, mag, color=c_mag, linewidth=3.25, solid_capstyle="butt", zorder=3)
        ax2.plot(
            x,
            phase,
            color=c_phase,
            linewidth=2.9,
            linestyle=(0, (4.35, 1.85)),
            dash_capstyle="butt",
            zorder=4,
        )

        # Axis limits matching inset ticks of reference image
        ax.set_xlim(-0.048, 1.048)
        ax.set_ylim(-0.13, 1.15)
        ax2.set_ylim(-0.625 * np.pi, 0.65 * np.pi)

        # X ticks pointing inward on both bottom and top spines, no labels
        ax.set_xticks([0.0, 0.25, 0.50, 0.75, 1.00])
        ax.set_xticklabels([])
        ax.tick_params(
            axis="x",
            which="major",
            direction="in",
            top=True,
            bottom=True,
            length=4.5,
            width=0.85,
            colors="#000000",
        )

        # Left Y ticks pointing outward: 0, 1
        ax.set_yticks([0.0, 1.0])
        ax.set_yticklabels(["0", "1"], fontsize=14.5, color="#000000")
        ax.tick_params(
            axis="y",
            which="major",
            direction="out",
            left=True,
            right=False,
            length=4.2,
            width=0.85,
            pad=4.0,
        )

        # Right Y ticks pointing outward: -pi/2, 0, pi/2
        ax2.set_yticks([-0.5 * np.pi, 0.0, 0.5 * np.pi])
        ax2.set_yticklabels(
            [r"$-\dfrac{\pi}{2}$", "0", r"$\dfrac{\pi}{2}$"],
            fontsize=13.2,
            color="#000000",
        )
        ax2.tick_params(
            axis="y",
            which="major",
            direction="out",
            left=False,
            right=True,
            length=4.2,
            width=0.85,
            pad=4.5,
        )

        # Spine styling
        for sp in ("top", "bottom", "left", "right"):
            ax.spines[sp].set_color("#000000")
            ax.spines[sp].set_linewidth(0.85)
            ax2.spines[sp].set_color("#000000")
            ax2.spines[sp].set_linewidth(0.85)
        ax2.set_xticks([0.0, 0.25, 0.50, 0.75, 1.00])
        ax2.set_xticklabels([])
        ax2.tick_params(axis="x", which="both", length=0)

        # In-panel frequency condition label
        ax.text(
            0.042,
            p["text_y"],
            p["label"],
            transform=ax.transAxes,
            fontsize=12.6,
            color="#000000",
            va="bottom",
            ha="left",
            zorder=5,
        )

    # Shared figure-level panel label
    fig.text(
        0.056,
        0.955,
        "c",
        fontsize=17.5,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="center",
    )

    # Shared left rotated Y-axis label (Chinese localized, domain-neutral)
    fig.text(
        0.072,
        0.487,
        r"射频场 $|E_y|$ 分量幅值（线性标度，任意单位）",
        fontsize=13.5,
        color=c_mag,
        rotation=90,
        ha="center",
        va="center",
    )

    # Shared right rotated Y-axis label (Chinese localized, domain-neutral)
    fig.text(
        0.935,
        0.487,
        r"$|E_y|$ 场分量相位（rad）",
        fontsize=13.5,
        color=c_phase,
        rotation=90,
        ha="center",
        va="center",
    )

    # Invisible diagonal anchors to preserve exact canvas aspect ratio with bbox_inches="tight"
    fig.add_artist(
        mlines.Line2D([0.002, 0.002], [0.002, 0.002], transform=fig.transFigure, alpha=0.0)
    )
    fig.add_artist(
        mlines.Line2D([0.998, 0.998], [0.998, 0.998], transform=fig.transFigure, alpha=0.0)
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
