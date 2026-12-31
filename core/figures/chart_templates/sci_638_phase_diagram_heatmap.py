# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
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


def _build_cmap():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if env_cmap:
        return plt.get_cmap(env_cmap)
    if os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip():
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            return LinearSegmentedColormap.from_list("recolored_field", pal[:6], N=256)
        if len(pal) == 2:
            return LinearSegmentedColormap.from_list("recolored_field", [pal[0], "#F3F4F6", pal[1]], N=256)
    # 1:1 dark-navy -> steel-blue -> pale-gray -> tan/ochre -> dark-espresso diverging colormap
    stops = [
        (0.00, "#00104E"),
        (0.10, "#002263"),
        (0.20, "#00467C"),
        (0.30, "#2876A1"),
        (0.40, "#6DA4C1"),
        (0.47, "#D5DDE0"),
        (0.50, "#E8E7E1"),
        (0.58, "#D4C8AE"),
        (0.66, "#CAB17E"),
        (0.76, "#A77E2F"),
        (0.86, "#7A470A"),
        (0.94, "#5A2400"),
        (1.00, "#3E0D00"),
    ]
    return LinearSegmentedColormap.from_list("stark_navy_amber", stops, N=256)


def _generate_field_map(seed=42):
    rng = np.random.default_rng(seed)
    # Match discrete scan pixel resolution visible in the reference (~130 x 101 grid)
    energy = np.linspace(1.27, 1.40, 130)
    field = np.linspace(-100.0, 100.0, 101)
    ee, ff = np.meshgrid(energy, field)

    # Primary linear-quadratic Stark shift ridge
    e_main = 1.341 - 0.000480 * ff - 1.0e-7 * (ff ** 2)
    sigma_main = 0.0060 - 0.000010 * ff + 2.8e-8 * (ff ** 2)
    amp_main = 0.99 + 0.01 * np.exp(-((ff + 5.0) / 50.0) ** 2)
    # Slight asymmetric broadening / pseudo-Voigt profile
    d_main = (ee - e_main) / sigma_main
    main_gauss = np.exp(-0.5 * (d_main ** 2))
    main_lorentz = 1.0 / (1.0 + 0.85 * (d_main ** 2))
    ridge_main = amp_main * (0.78 * main_gauss + 0.22 * main_lorentz)

    # Secondary fainter diagonal side-band (lower-energy side)
    e_sub = 1.318 - 0.000415 * ff - 3.2e-7 * (ff ** 2)
    sigma_sub = 0.0125 + 0.000015 * (100.0 - ff) / 2.0
    amp_sub = 0.145 + 0.165 * ((ff + 100.0) / 200.0) ** 1.25
    d_sub = (ee - e_sub) / sigma_sub
    ridge_sub = amp_sub * np.exp(-0.5 * (d_sub ** 2))

    # Very subtle background floor modulation + tiny sensor noise
    bg = 0.006 + 0.022 * np.exp(-((ee - (1.334 - 0.00047 * ff)) / 0.038) ** 2)
    noise = rng.normal(0.0, 0.0055, size=ee.shape)

    z = np.clip(ridge_main + ridge_sub + bg + noise, 0.0, 1.0)
    # Add tiny row-wise jitter along ridge center for experimental realism
    row_jitter = rng.normal(0.0, 0.006, size=(field.size, 1))
    z = np.clip(z + row_jitter * np.exp(-0.5 * (d_main ** 2)), 0.0, 1.0)
    return energy, field, z


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    energy, field, z = _generate_field_map(seed=638)
    cmap = _build_cmap()

    # Reference dimensions: 667 x 751 (AR = 0.888)
    fig = plt.figure(figsize=(5.336, 6.008), facecolor="#FFFFFF")

    # Invisible full-canvas anchor to prevent bbox_inches="tight" from shifting aspect ratio
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.plot([0.002, 0.998], [0.002, 0.998], alpha=0.0, lw=0.1)

    # Exact axes geometry matching reference proportions & balanced margins
    ax = fig.add_axes([0.072, 0.168, 0.696, 0.598])
    cax = fig.add_axes([0.072, 0.813, 0.696, 0.031])

    dx = (energy[-1] - energy[0]) / (energy.size - 1)
    dy = (field[-1] - field[0]) / (field.size - 1)
    im = ax.imshow(
        z,
        extent=[energy[0] - dx / 2.0, energy[-1] + dx / 2.0, field[0] - dy / 2.0, field[-1] + dy / 2.0],
        origin="lower",
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="nearest",
    )

    ax.set_xlim(1.27, 1.40)
    ax.set_ylim(-100, 100)

    # X-axis ticks (major labeled at 1.28, 1.32, 1.36, 1.40; unlabeled intermediate at 1.30, 1.34, 1.38)
    xticks_all = [1.28, 1.30, 1.32, 1.34, 1.36, 1.38, 1.40]
    xlabels_all = ["1.28", "", "1.32", "", "1.36", "", "1.40"]
    ax.set_xticks(xticks_all)
    ax.set_xticklabels(xlabels_all, fontsize=12.5, color="#111111")
    ax.set_xlabel("能量 (eV)", fontsize=14.0, labelpad=10, color="#111111")

    # Y-axis on the right side
    ax.yaxis.tick_right()
    ax.yaxis.set_label_position("right")
    yticks = np.arange(-100, 101, 20)
    ax.set_yticks(yticks)
    ax.set_yticklabels([f"{int(v)}" for v in yticks], fontsize=12.5, color="#111111")
    ax.set_ylabel(r"电场 ($\mathrm{mV\ nm^{-1}}$)", fontsize=14.0, rotation=-90, labelpad=14, va="bottom", color="#111111")

    # Spines: only bottom and right visible, matching reference
    ax.spines["top"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_color("#111111")
    ax.spines["right"].set_color("#111111")
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["right"].set_linewidth(0.85)

    ax.tick_params(axis="x", which="major", direction="out", length=4.5, width=0.85, color="#111111", pad=6, top=False)
    ax.tick_params(axis="y", which="major", direction="out", length=4.5, width=0.85, color="#111111", pad=5, left=False, right=True)

    # Top horizontal colorbar
    cbar = fig.colorbar(im, cax=cax, orientation="horizontal")
    cax.xaxis.set_ticks_position("top")
    cax.xaxis.set_label_position("top")
    cbar_ticks = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
    cbar.set_ticks(cbar_ticks)
    cbar.set_ticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"])
    cax.tick_params(axis="x", direction="out", length=4.0, width=0.85, color="#111111", pad=5, labelsize=12.5, bottom=False, top=True)
    cbar.outline.set_edgecolor("#111111")
    cbar.outline.set_linewidth(0.85)
    cax.set_title("PL 强度 (a.u.)", fontsize=14.0, pad=24, color="#111111")

    # Panel label 'c' aligned vertically with colorbar title
    fig.text(0.062, 0.948, "c", fontsize=19.5, fontweight="bold", ha="left", va="center", color="#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
