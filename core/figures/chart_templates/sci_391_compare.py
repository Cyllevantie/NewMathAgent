# -*- coding: utf-8 -*-
"""1:1 replication of d00391: Nature stacked experimental vs. theoretical conductance/spectral curves."""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors_left() -> list[str]:
    """Return 4 discrete curve colors; respect NMA recolor env vars."""
    default_colors = ["#0018FF", "#58119D", "#A00A51", "#FF0505"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = get_palette("auto")
        if pal and len(pal) >= 4:
            return list(pal[:4])
    return default_colors


def _resolve_cmap_right():
    """Return continuous colormap for right panel; respect NMA_FIG_CMAP."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        return plt.get_cmap(cmap_name)
    return plt.get_cmap("magma")


def _build_exp_curve(
    x_grid: np.ndarray,
    pts_x: list[float],
    pts_y: list[float],
    rng: np.random.Generator,
    noise_std: float,
    smooth_w: int = 3,
) -> np.ndarray:
    """Build realistic smooth experimental trace with subtle correlated noise."""
    interp = PchipInterpolator(np.asarray(pts_x, float), np.asarray(pts_y, float))
    base = interp(x_grid)
    raw = rng.normal(0.0, noise_std, size=x_grid.size)
    # Mild box smoothing gives authentic lock-in measurement texture
    kernel = np.ones(smooth_w) / smooth_w
    corr = np.convolve(raw, kernel, mode="same") * 1.15
    # Keep endpoints tidy
    edge_taper = np.ones_like(x_grid)
    edge_taper[:3] = np.linspace(0.4, 1.0, 3)
    edge_taper[-3:] = np.linspace(1.0, 0.4, 3)
    return base + corr * edge_taper


def _build_theory_curve(
    x: np.ndarray,
    y_left: float,
    y_right: float,
    y_min: float,
    x_min: float,
    peak_x0: float,
    peak_amp: float,
    peak_gamma: float,
    fano_q: float = 0.0,
) -> np.ndarray:
    """Construct smooth continuum dip plus asymmetric Lorentzian/Fano resonance."""
    # Asymmetric smooth background via piecewise-skewed parabolic trough
    u = np.where(x < x_min, (x - x_min) / (-20.0 - x_min), (x - x_min) / (20.0 - x_min))
    depth_l = y_left - y_min
    depth_r = y_right - y_min
    depth = np.where(x < x_min, depth_l, depth_r)
    bg = y_min + depth * (np.abs(u) ** 1.72)

    if peak_amp <= 0.0:
        return bg

    eps = (x - peak_x0) / peak_gamma
    # Standard Lorentzian with mild asymmetry controlled by fano_q
    lorentz = 1.0 / (1.0 + eps * eps)
    asym = (1.0 + fano_q * eps) * lorentz
    # Normalize peak amplitude strictly to peak_amp
    asym_max = np.max(asym) if np.max(asym) > 0 else 1.0
    # Slight smooth attenuation far in wings so background endpoints remain clean
    window = np.exp(-0.5 * ((x - peak_x0) / (peak_gamma * 4.2 + 5.0)) ** 2)
    return bg + peak_amp * (asym / asym_max) * window


def main() -> None:
    rng = np.random.default_rng(20260401)
    x_exp = np.linspace(-20.0, 20.0, 320)
    x_th = np.linspace(-20.0, 20.0, 600)

    colors_left = _resolve_colors_left()
    cmap_right = _resolve_cmap_right()

    # Exact reference aspect ratio ~ 742 / 786 = 0.944
    fig = plt.figure(figsize=(5.66, 6.00), facecolor="#FFFFFF")

    # Precise manual axes placement matching Nature two-column stack geometry
    ax_e = fig.add_axes([0.140, 0.140, 0.305, 0.765])
    ax_f = fig.add_axes([0.635, 0.140, 0.305, 0.765])

    # =========================================================================
    # Panel e: Experimental stacked differential conductance curves
    # =========================================================================
    curves_e = [
        # (temp_label, pts_x, pts_y, noise_std, dashed_cfg, label_pos)
        (
            "2 K",
            [-20.0, -18.0, -15.6, -13.0, -10.5, -8.2, -5.8, -4.6, -3.2, -1.6, -0.4, 0.75, 1.55, 2.7, 3.8, 5.5, 7.2, 10.5, 14.5, 18.0, 20.0],
            [3.60, 3.82, 3.96, 3.55, 2.68, 1.68, 1.08, 1.09, 1.38, 1.88, 2.34, 2.98, 2.32, 1.52, 1.47, 1.50, 1.56, 1.42, 1.21, 1.04, 0.98],
            0.028,
            None,
            (11.8, 1.82),
        ),
        (
            "5 K",
            [-20.0, -17.5, -15.0, -12.5, -10.0, -7.8, -5.6, -4.1, -2.5, -1.0, 0.0, 0.85, 1.8, 3.0, 4.8, 7.5, 11.0, 15.0, 18.5, 20.0],
            [3.78, 3.88, 3.92, 3.68, 3.30, 3.02, 2.92, 3.06, 3.36, 3.74, 4.04, 4.35, 4.08, 3.73, 3.70, 3.61, 3.44, 3.20, 3.04, 2.98],
            0.021,
            (
                [-4.6, -3.4, -2.2, -1.0, 0.0, 0.80, 1.65, 2.55, 3.35],
                [3.34, 3.54, 3.86, 4.30, 4.68, 4.89, 4.56, 4.02, 3.72],
            ),
            (11.8, 3.98),
        ),
        (
            "10 K",
            [-20.0, -18.2, -16.0, -13.8, -11.4, -9.0, -6.5, -5.0, -3.4, -1.8, -0.4, 1.1, 2.6, 4.6, 7.2, 10.8, 14.8, 18.2, 20.0],
            [6.85, 6.72, 6.45, 6.12, 5.56, 5.06, 4.84, 4.85, 5.02, 5.26, 5.50, 5.75, 5.73, 5.71, 5.72, 5.58, 5.34, 5.10, 5.00],
            0.024,
            (
                [-4.6, -3.4, -2.2, -1.0, 0.0, 0.78, 1.7, 2.8, 4.0],
                [5.34, 5.47, 5.72, 6.02, 6.32, 6.46, 6.20, 5.84, 5.71],
            ),
            (10.6, 5.96),
        ),
        (
            "13 K",
            [-20.0, -17.0, -13.5, -10.5, -7.8, -5.2, -2.8, -0.6, 1.5, 4.0, 6.8, 10.2, 14.0, 17.5, 20.0],
            [7.18, 7.09, 6.92, 6.80, 6.75, 6.84, 6.98, 7.11, 7.20, 7.25, 7.24, 7.17, 7.06, 7.00, 6.98],
            0.028,
            (
                [-4.6, -3.4, -2.2, -1.0, 0.0, 0.80, 1.75, 2.9, 4.2],
                [6.91, 7.04, 7.25, 7.46, 7.64, 7.75, 7.56, 7.34, 7.24],
            ),
            (10.6, 7.52),
        ),
    ]

    ax_e.axvline(0.0, color="#111111", linestyle=(0, (4.8, 3.6)), linewidth=1.15, zorder=1)

    for idx, (label, px, py, nstd, dashed, lpos) in enumerate(curves_e):
        col = colors_left[idx]
        y_vals = _build_exp_curve(x_exp, px, py, rng, nstd, smooth_w=3)
        ax_e.plot(x_exp, y_vals, color=col, linewidth=1.55, solid_capstyle="round", zorder=3 + idx)

        if dashed is not None:
            dx = np.linspace(dashed[0][0], dashed[0][-1], 140)
            di = PchipInterpolator(np.asarray(dashed[0], float), np.asarray(dashed[1], float))
            ax_e.plot(
                dx,
                di(dx),
                color=col,
                linestyle=(0, (4.0, 2.2)),
                linewidth=1.45,
                solid_capstyle="butt",
                zorder=2 + idx,
            )

        ax_e.text(lpos[0], lpos[1], label, fontsize=11.0, color="#111111", va="center", ha="left")

    ax_e.text(-18.3, 7.82, r"$\nu = 1.15$", fontsize=11.2, color="#111111", va="top", ha="left")
    ax_e.set_title("器件 #2", fontsize=12.0, color="#111111", pad=8.0, fontweight="normal")
    ax_e.set_xlim(-20.0, 20.0)
    ax_e.set_ylim(0.62, 8.20)
    ax_e.set_xticks([-20, -10, 0, 10, 20])
    ax_e.set_xticklabels(["−20", "", "0", "", "20"], fontsize=11.0, color="#111111")
    ax_e.set_yticks([1, 2, 3, 4, 5, 6, 7, 8])
    ax_e.set_yticklabels(["", "2", "", "4", "", "6", "", "8"], fontsize=11.0, color="#111111")
    ax_e.set_xlabel(r"偏压 $V_{\mathrm{Bias}}$ (mV)", fontsize=11.5, color="#111111", labelpad=5.0)
    ax_e.set_ylabel("归一化 dI/dV", fontsize=11.5, color="#111111", labelpad=5.0)

    # =========================================================================
    # Panel f: Theoretical stacked spectral function curves
    # =========================================================================
    # Parameters carefully tuned to match 10 stacked spectra (5 K to 59 K)
    theory_specs = [
        # (y_left, y_right, y_min, x_min, peak_x0, peak_amp, peak_gamma, fano_q)
        (0.40, 0.47, 0.31, -7.2, 1.48, 1.63, 0.72, 0.05),   # 5 K (sharp peak crossing upper traces)
        (0.64, 0.74, 0.53, -8.0, 1.72, 0.80, 1.62, 0.06),
        (1.00, 1.08, 0.85, -8.8, 2.02, 0.40, 2.45, 0.08),
        (1.32, 1.40, 1.16, -9.2, 2.75, 0.22, 3.60, 0.10),
        (1.63, 1.68, 1.48, -9.2, 3.60, 0.10, 4.80, 0.10),
        (1.95, 1.99, 1.78, -9.0, 4.50, 0.04, 5.80, 0.08),
        (2.29, 2.32, 2.08, -8.0, 5.00, 0.015, 6.50, 0.05),
        (2.58, 2.58, 2.37, -7.0, 5.00, 0.0, 1.0, 0.0),
        (2.90, 2.87, 2.65, -6.2, 5.00, 0.0, 1.0, 0.0),
        (3.23, 3.18, 2.93, -5.8, 5.00, 0.0, 1.0, 0.0),      # 59 K
    ]

    ax_f.axvline(0.0, color="#6B6B6B", linestyle=(0, (4.0, 3.0)), linewidth=0.95, zorder=1)

    n_th = len(theory_specs)
    cmap_positions = np.linspace(0.0, 0.90, n_th)
    for i, spec in enumerate(theory_specs):
        y_th = _build_theory_curve(x_th, *spec)
        color = cmap_right(cmap_positions[i])
        # Lower temperatures (sharper peaks) sit in front of higher temperatures
        ax_f.plot(x_th, y_th, color=color, linewidth=1.42, solid_capstyle="round", zorder=20 - i)

    ax_f.text(-18.3, 3.36, r"$\nu = 1.25$", fontsize=11.2, color="#111111", va="top", ha="left")
    ax_f.text(7.2, 3.24, "59 K", fontsize=11.0, color="#111111", va="center", ha="left")
    ax_f.text(8.2, 0.30, "5 K", fontsize=11.0, color="#111111", va="center", ha="left")
    ax_f.set_title("器件 (理论)", fontsize=12.0, color="#111111", pad=8.0, fontweight="normal")
    ax_f.set_xlim(-20.0, 20.0)
    ax_f.set_ylim(0.14, 3.53)
    ax_f.set_xticks([-20, -10, 0, 10, 20])
    ax_f.set_xticklabels(["−20", "", "0", "", "20"], fontsize=11.0, color="#111111")
    ax_f.set_yticks([0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5])
    ax_f.set_yticklabels(["0.5", "", "1.5", "", "2.5", "", "3.5"], fontsize=11.0, color="#111111")
    ax_f.set_xlabel(r"$\omega$ (meV)", fontsize=11.5, color="#111111", labelpad=5.0)
    ax_f.set_ylabel(r"$A(\omega)$", fontsize=11.5, color="#111111", labelpad=3.0)

    # Shared spine & inward tick styling (Nature style)
    for ax in (ax_e, ax_f):
        ax.set_facecolor("#FFFFFF")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.9)
        ax.spines["bottom"].set_linewidth(0.9)
        ax.spines["left"].set_color("#1A1A1A")
        ax.spines["bottom"].set_color("#1A1A1A")
        ax.tick_params(
            axis="both",
            which="major",
            direction="in",
            length=6.5,
            width=0.85,
            color="#1A1A1A",
            pad=4.5,
        )

    # Panel labels aligned to top outside axes
    fig.text(0.052, 0.927, "e", fontsize=15.0, fontweight="bold", color="#111111", va="center", ha="left")
    fig.text(0.495, 0.927, "f", fontsize=15.0, fontweight="bold", color="#111111", va="center", ha="left")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
