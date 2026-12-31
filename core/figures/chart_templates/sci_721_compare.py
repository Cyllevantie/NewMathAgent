# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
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


def _resolve_band_colors():
    """Return (colors_for_low_mid_high, is_recolored)."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_colors = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [cmap(0.15), cmap(0.50), cmap(0.85)], True

    if pal_name or custom_colors:
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            return [pal[0], pal[1], pal[2]], True
        if len(pal) == 2:
            return [pal[0], pal[1], pal[0]], True
        if len(pal) == 1:
            return [pal[0], pal[0], pal[0]], True

    # Exact reference palette: pure red (4-6 GHz), classic green (7-13 GHz), pure blue (14-16 GHz)
    return ["#FF0000", "#008000", "#0000FF"], False


def _periodic_pulse_train(t_ps, freq_ghz, fwhm_ps):
    """Smooth periodic Gaussian-like pulse train normalized to [0, 1]."""
    period_ps = 1000.0 / freq_ghz
    # Wrap time relative to nearest pulse center at k * period_ps
    dt = ((t_ps + 0.5 * period_ps) % period_ps) - 0.5 * period_ps
    # Slightly softer wing than pure sech^2; calibrated Gaussian with exact FWHM
    sigma_factor = 4.0 * np.log(2.0) / (fwhm_ps ** 2)
    # Sum nearest neighbors to keep exact periodic smoothness even for wide pulses
    y = np.zeros_like(t_ps, dtype=float)
    for k in (-1, 0, 1):
        d = dt - k * period_ps
        y += np.exp(-sigma_factor * (d ** 2))
    y_min = np.min(y)
    y_max = np.max(y)
    if y_max > y_min:
        y = (y - y_min) / (y_max - y_min)
    return y


def main():
    freqs = np.arange(4, 17, dtype=int)
    fwhms = {
        4: 49.8,
        5: 39.8,
        6: 26.5,
        7: 20.5,
        8: 24.5,
        9: 28.6,
        10: 15.4,
        11: 20.5,
        12: 17.9,
        13: 13.2,
        14: 16.3,
        15: 17.6,
        16: 16.9,
    }

    band_colors, is_recolored = _resolve_band_colors()
    fill_alpha = 0.24 if is_recolored else 0.12
    line_lw = 1.45 if is_recolored else 1.25

    # Match reference image aspect ratio (1119 x 990 => AR = 1.1303)
    fig = plt.figure(figsize=(6.78, 6.00), facecolor="#FFFFFF")

    # Invisible full-canvas patch to lock aspect ratio when saving with bbox_inches="tight"
    fig.patches.append(
        Rectangle(
            (0.0, 0.0),
            1.0,
            1.0,
            transform=fig.transFigure,
            facecolor="none",
            edgecolor="#FFFFFF",
            linewidth=0.1,
            zorder=-10,
        )
    )

    # Exact plot box matching reference proportions
    ax = fig.add_axes([0.165, 0.115, 0.692, 0.822])
    ax.set_facecolor("#FFFFFF")

    t_ps = np.linspace(-300.0, 300.0, 2401)
    baseline_offset = -0.44
    pulse_amp = 0.84

    for f in freqs:
        if f <= 6:
            color = band_colors[0]
        elif f <= 13:
            color = band_colors[1]
        else:
            color = band_colors[2]

        y0 = f + baseline_offset
        env = _periodic_pulse_train(t_ps, float(f), fwhms[int(f)])
        y = y0 + pulse_amp * env

        ax.fill_between(
            t_ps,
            y0,
            y,
            color=color,
            alpha=fill_alpha,
            linewidth=0.0,
            zorder=2,
        )
        # Subtle faint baseline across pulse foot matching reference
        ax.plot(
            [-300.0, 300.0],
            [y0, y0],
            color=color,
            alpha=0.28,
            linewidth=0.65,
            zorder=2.5,
        )
        ax.plot(
            t_ps,
            y,
            color=color,
            linewidth=line_lw,
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=3,
        )

    ax.set_xlim(-300.0, 300.0)
    ax.set_ylim(3.54, 16.56)

    xticks = [-300, -200, -100, 0, 100, 200, 300]
    ax.set_xticks(xticks)
    ax.set_xticklabels([str(x) for x in xticks], fontsize=10.5, color="#000000")
    ax.tick_params(axis="x", which="major", direction="out", length=3.8, width=0.85, pad=4.5)
    ax.set_xlabel("时间 (ps)", fontsize=11.0, labelpad=8.0, color="#000000")

    ax.set_yticks(freqs)
    ax.set_yticklabels([str(int(f)) for f in freqs], fontsize=10.5, color="#000000")
    ax.tick_params(axis="y", which="major", length=0, pad=5.5)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#000000")
        spine.set_linewidth(0.9)

    # Right-side pulse width values aligned cleanly at each row center
    for f in freqs:
        y_frac = (f - 3.54) / (16.56 - 3.54)
        ax.text(
            1.018,
            y_frac,
            f"{fwhms[int(f)]:.1f}",
            transform=ax.transAxes,
            ha="left",
            va="center",
            fontsize=10.2,
            color="#000000",
        )

    # Panel label 'd'
    fig.text(0.043, 0.955, "d", fontsize=15.0, fontweight="bold", ha="left", va="top", color="#000000")

    # Left inner vertical axis label + upward arrow line
    x_mod = 0.098
    fig.text(
        x_mod,
        0.526,
        "调制频率 (GHz)",
        rotation=90,
        ha="center",
        va="center",
        fontsize=11.0,
        color="#000000",
    )
    # Lower line segment (from bottom spine up to below label)
    fig.lines.append(
        plt.Line2D([x_mod, x_mod], [0.118, 0.408], transform=fig.transFigure, color="#000000", linewidth=0.95)
    )
    # Upper arrow segment (from above label up to top spine)
    ax.annotate(
        "",
        xy=(x_mod, 0.935),
        xytext=(x_mod, 0.644),
        xycoords="figure fraction",
        textcoords="figure fraction",
        arrowprops=dict(arrowstyle="-|>", color="#000000", lw=0.95, mutation_scale=10.0),
        annotation_clip=False,
    )

    # Left outer vertical axis label
    fig.text(
        0.056,
        0.526,
        "时域强度 (a.u., 线性刻度)",
        rotation=90,
        ha="center",
        va="center",
        fontsize=11.0,
        color="#000000",
    )

    # Right outer vertical axis label + vertical guide lines (no arrowhead, matching reference)
    x_pw = 0.946
    fig.text(
        x_pw,
        0.526,
        "脉冲宽度 (ps)",
        rotation=90,
        ha="center",
        va="center",
        fontsize=11.0,
        color="#000000",
    )
    fig.lines.append(
        plt.Line2D([x_pw, x_pw], [0.148, 0.422], transform=fig.transFigure, color="#000000", linewidth=0.95)
    )
    fig.lines.append(
        plt.Line2D([x_pw, x_pw], [0.630, 0.910], transform=fig.transFigure, color="#000000", linewidth=0.95)
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
