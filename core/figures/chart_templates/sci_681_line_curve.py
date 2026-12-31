# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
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


def _resolve_colors(n: int) -> list:
    orig_colors = [
        "#3F52C9",  # 86 deg: indigo blue
        "#3A95F5",  # 87 deg: azure blue
        "#12C4C4",  # 88 deg: cyan
        "#16B94E",  # 89 deg: emerald green
        "#7AD60E",  # 90 deg: lime green
        "#D5DF24",  # 91 deg: yellow-lime
        "#FFA12C",  # 92 deg: amber orange
        "#EB4D08",  # 93 deg: red-orange
        "#B81E04",  # 94 deg: deep crimson
    ]
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_colors = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, n)]

    if pal_name or custom_colors:
        pal = list(get_palette("auto"))
        if len(pal) >= n:
            return pal[:n]
        if len(pal) >= 2:
            cmap = LinearSegmentedColormap.from_list("nma_recolor", pal)
            return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.05, 0.95, n)]
        if len(pal) == 1:
            cmap = LinearSegmentedColormap.from_list("nma_recolor", [pal[0], "#222222"])
            return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.0, 0.85, n)]

    return orig_colors[:n]


def _lk_damping(h: np.ndarray, alpha: float, lam: float) -> np.ndarray:
    x = lam / h
    # Numerically safe x / sinh(x)
    thermal = np.where(x < 1e-4, 1.0, x / np.sinh(x))
    return np.exp(-alpha / h) * thermal


def _generate_waveform(
    h: np.ndarray,
    components: list,
    target_peak: float,
    rng: np.random.Generator,
    noise_std: float = 0.0045,
) -> np.ndarray:
    inv_h = 1.0 / h
    y = np.zeros_like(h)
    for amp, freq, phase, alpha, lam in components:
        y += amp * _lk_damping(h, alpha, lam) * np.cos(2.0 * np.pi * freq * inv_h + phase)
    max_abs = np.max(np.abs(y))
    if max_abs > 0:
        y = y / max_abs * target_peak
    # Slight realistic baseline roughness in low-field flat region
    noise = rng.normal(0.0, noise_std, size=h.shape)
    return y + noise


def _beat_pair(f1: float, df: float, h_node: float, r: float, phase1: float, alpha: float, lam: float) -> list:
    """Return two Lifshitz-Kosevich components whose interference has a node at h_node."""
    f2 = f1 + df
    phase2 = phase1 + np.pi - 2.0 * np.pi * df / h_node
    return [
        (1.0, f1, phase1, alpha, lam),
        (r, f2, phase2, alpha + 2.0, lam),
    ]


def main() -> None:
    rng = np.random.default_rng(681)
    h = np.linspace(21.0, 41.0, 4200)

    # 9 channels corresponding to polar angle theta = 86..94 deg, phi = 90 deg
    # Multi-frequency Lifshitz-Kosevich oscillations matched to exact beating nodes
    specs = [
        # 86 deg (top, indigo): steady growth with mild pinch near 34.0, tall peaks 38.5-41
        (86, 0.47, _beat_pair(3280.0, 125.0, 33.8, 0.36, 0.25, 118.0, 95.0)),
        # 87 deg (azure): dip at 32.0, lobe 35.8, gentle pinch 38.8, tall end 40.4
        (87, 0.48, _beat_pair(3300.0, 195.0, 39.2, 0.46, 1.15, 120.0, 96.0)),
        # 88 deg (cyan): classic beating nodes at 29.7, 34.0, 39.4; giant lobe at 36.6
        (88, 0.49, _beat_pair(3290.0, 248.0, 34.0, 0.86, 0.40, 116.0, 92.0)),
        # 89 deg (emerald): lobe around 32.5, sharp node at 35.5, strong rise to 41
        (89, 0.46, _beat_pair(3315.0, 210.0, 35.5, 0.84, -0.35, 124.0, 98.0)),
        # 90 deg (lime): weak up to 35, pinch around 36.0, strong rise 37-41
        (90, 0.45, _beat_pair(3330.0, 185.0, 35.9, 0.48, 0.90, 146.0, 102.0)),
        # 91 deg (yellow-lime): ultra-clean single node at 32.0, broad smooth giant lobe peaking at 38.0
        (91, 0.48, _beat_pair(3320.0, 102.0, 32.0, 0.96, 0.15, 118.0, 95.0)),
        # 92 deg (amber): lobe 32.6, gentle pinch 35.5, large lobe peaking 38.8
        (92, 0.47, _beat_pair(3310.0, 172.0, 35.5, 0.48, 1.75, 122.0, 95.0)),
        # 93 deg (red-orange): steady growth to 41 with very mild pinch near 35.2
        (93, 0.47, _beat_pair(3335.0, 160.0, 35.2, 0.25, -0.55, 126.0, 96.0)),
        # 94 deg (crimson): smooth Lifshitz-Kosevich growth to 41 with minimal beating
        (94, 0.47, _beat_pair(3340.0, 130.0, 33.5, 0.20, 0.70, 126.0, 96.0)),
    ]

    colors = _resolve_colors(len(specs))
    n = len(specs)
    offsets = np.linspace(float(n - 1), 0.0, n)

    # Match reference image aspect ratio: 572 x 1081 (AR = 0.5291)
    fig = plt.figure(figsize=(5.2, 9.83), facecolor="#FFFFFF")

    # Invisible full-canvas anchor axis to lock tight bounding-box aspect ratio
    ax_lock = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_lock.set_xlim(0.0, 1.0)
    ax_lock.set_ylim(0.0, 1.0)
    ax_lock.axis("off")
    ax_lock.plot([0.002, 0.998], [0.002, 0.998], linestyle="none", marker=".", markersize=0.5, color="#FFFFFF", alpha=0.01)

    ax = fig.add_axes([0.142, 0.285, 0.785, 0.676])
    ax.set_facecolor("#FFFFFF")

    legend_handles = []
    legend_labels = []
    for idx, ((theta_deg, peak, comps), y0, col) in enumerate(zip(specs, offsets, colors)):
        sig = _generate_waveform(h, comps, target_peak=peak, rng=rng, noise_std=0.005)
        ax.plot(h, sig + y0, color=col, linewidth=1.72, solid_capstyle="round", solid_joinstyle="round", zorder=2 + (n - idx) * 0.01)
        legend_handles.append(Line2D([0], [0], color=col, linewidth=2.05, solid_capstyle="butt"))
        legend_labels.append(rf"$\theta = {theta_deg}^\circ,\ \varphi = 90^\circ$")

    ax.set_xlim(20.0, 42.0)
    ax.set_ylim(-0.78, 8.88)

    # Spines: left and bottom only, clean Nature thickness
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["bottom"].set_color("#1A1A1A")
    ax.spines["left"].set_linewidth(1.05)
    ax.spines["bottom"].set_linewidth(1.05)

    # Ticks: inward, no y tick labels, clean evenly spaced y ticks
    ax.set_xticks([25, 30, 35, 40])
    ax.set_xticklabels(["25", "30", "35", "40"], fontsize=14.2, color="#111111")
    y_ticks = np.linspace(-0.42, 8.62, 9)
    ax.set_yticks(y_ticks)
    ax.set_yticklabels([])
    ax.tick_params(axis="x", which="major", direction="in", length=6.5, width=1.0, pad=7.0, color="#1A1A1A")
    ax.tick_params(axis="y", which="major", direction="in", length=6.0, width=1.0, color="#1A1A1A")

    # Chinese-localized, domain-desensitized labels
    ax.set_xlabel(r"激励参量 $\mu_0 H$ (T)", fontsize=14.5, labelpad=8.5, color="#111111")
    ax.set_ylabel(r"响应偏移 $\Delta\tau$ (a.u.)", fontsize=14.5, labelpad=11.0, color="#111111")

    # Panel index label 'i' aligned at top-left beside the y-axis spine
    fig.text(0.078, 0.953, "i", fontsize=20.0, fontweight="bold", ha="center", va="center", color="#000000")

    # 2-column legend beneath the x-axis label: 5 rows left (86-90), 4 rows right (91-94)
    fig.legend(
        legend_handles,
        legend_labels,
        loc="upper center",
        bbox_to_anchor=(0.542, 0.214),
        ncol=2,
        frameon=False,
        fontsize=14.6,
        handlelength=0.95,
        handletextpad=0.42,
        columnspacing=0.92,
        labelspacing=0.82,
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
