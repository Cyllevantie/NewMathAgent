"""1:1 Replication of d00071 (Nat Neurosci style):
Multi-depth gradient feature profile curve bundle with smooth layer-to-layer transition.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
from scipy.interpolate import CubicSpline

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Original-calibrated diverging rust-sand-cyan-cobalt gradient
_ORIG_STOPS = [
    (0.00, "#6E1A08"),
    (0.14, "#9A4A12"),
    (0.28, "#BF822E"),
    (0.42, "#D2C578"),
    (0.54, "#BFE0CA"),
    (0.67, "#59B9CE"),
    (0.81, "#257EBB"),
    (0.93, "#154D9F"),
    (1.00, "#0A338B"),
]


def _resolve_cmap() -> LinearSegmentedColormap | matplotlib.colors.Colormap:
    cmap_env = (os.environ.get("NMA_FIG_CMAP") or "").strip()
    pal_env = (os.environ.get("NMA_FIG_PALETTE") or "").strip()
    custom_env = (os.environ.get("NMA_FIG_CUSTOM_COLORS") or "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)
    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            return LinearSegmentedColormap.from_list("nma_live", pal[: min(6, len(pal))])
    return LinearSegmentedColormap.from_list("d00071_orig", _ORIG_STOPS)


def _generate_profiles(n_curves: int = 52) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate smooth multi-depth feature profile curves matching the exact envelope & fan-out."""
    rng = np.random.default_rng(7)

    # Measured envelope anchor knots along normalized depth z in [0, 1] (0=bottom, 1=top)
    z_knots = np.array([0.00, 0.08, 0.18, 0.30, 0.40, 0.50, 0.60, 0.70, 0.78, 0.85, 0.92, 0.97, 1.00])
    # Leftmost (deep rust brown) envelope — crisp upper shoulder elbow at z~0.78
    x_left_knots = np.array([1.560, 1.610, 1.615, 1.652, 1.668, 1.635, 1.582, 1.567, 1.562, 1.450, 1.050, 0.765, 0.650])
    # Rightmost (deep cobalt blue) envelope — graceful lower belly peaking near z~0.35
    x_right_knots = np.array([1.970, 2.080, 2.170, 2.265, 2.280, 2.140, 1.940, 1.800, 1.750, 1.655, 1.350, 1.095, 0.975])

    cs_left = CubicSpline(z_knots, x_left_knots, bc_type="natural")
    cs_right = CubicSpline(z_knots, x_right_knots, bc_type="natural")

    z = np.linspace(0.0, 1.0, 340)
    x_lo = cs_left(z)
    x_hi = cs_right(z)

    # Dense warm/neutral core with delicate white breathing slits on the outer cobalt fan
    u_base = np.linspace(0.0, 1.0, n_curves)
    u_jit = np.clip(u_base + rng.normal(0.0, 0.011, size=n_curves), 0.0, 1.0)
    u_jit.sort()

    # Subtle nonlinear fan-out near lower belly (right tail fans wider)
    s_lower = 0.68 * u_jit + 0.32 * (u_jit ** 2.4)
    s_upper = u_jit
    alpha_z = 0.5 * (1.0 + np.tanh((z - 0.73) / 0.085))

    curves = np.empty((n_curves, len(z)), dtype=np.float64)
    for i in range(n_curves):
        w = (1.0 - alpha_z) * s_lower[i] + alpha_z * s_upper[i]
        # Organic smooth variation across depth matching real cortical layer profiles
        amp_env = 0.008 + 0.022 * np.exp(-((z - 0.34) / 0.24) ** 2)
        phase1 = rng.uniform(0, 2 * np.pi)
        phase2 = rng.uniform(0, 2 * np.pi)
        wobble = amp_env * (0.68 * np.sin(2.5 * np.pi * z + phase1) + 0.32 * np.sin(4.8 * np.pi * z + phase2))
        wobble *= np.clip(1.0 - 0.55 * z, 0.22, 1.0)
        # Small top-end spread so individual lines show distinct entry points at '表层'
        top_shift = rng.normal(0.0, 0.009) * np.exp(-((z - 1.0) / 0.08) ** 2)
        edge_damp = np.sin(np.pi * np.clip(u_jit[i], 0.03, 0.97)) ** 0.38
        curves[i] = x_lo + w * (x_hi - x_lo) + wobble * edge_damp + top_shift

    # Distinctly fanned outermost cobalt curves on the right for crisp Nature Neurosci silhouette
    for k, offset in enumerate([0.015, 0.032, 0.058]):
        idx = n_curves - 3 + k
        bulge = np.exp(-((z - 0.34) / 0.22) ** 2)
        curves[idx] += offset * bulge

    return z, curves, u_jit


def main() -> None:
    cmap = _resolve_cmap()
    z, curves, color_t = _generate_profiles(n_curves=52)

    # Exact aspect ratio tuned for bbox_inches="tight" matching original 601 x 803 (ar = 0.7484)
    fig = plt.figure(figsize=(4.86, 6.72), facecolor="#FFFFFF")
    ax = fig.add_axes([0.162, 0.142, 0.752, 0.742])

    for idx in range(len(curves)):
        col = cmap(float(color_t[idx]))
        lw = 0.82 if (idx < 2 or idx > len(curves) - 3) else 0.70
        ax.plot(
            curves[idx], z,
            color=col,
            linewidth=lw,
            alpha=0.89,
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=2 + idx * 0.01,
        )

    # Axis limits and clean Nature Neuroscience frame styling
    ax.set_xlim(0.5, 2.5)
    ax.set_ylim(0.0, 1.0)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.spines["left"].set_linewidth(1.05)
    ax.spines["bottom"].set_linewidth(1.05)

    # X-axis inward ticks at 0.5, 1.0, 1.5, 2.0, 2.5
    ax.set_xticks([0.5, 1.0, 1.5, 2.0, 2.5])
    ax.set_xticklabels(["0.5", "1.0", "1.5", "2.0", "2.5"], fontsize=11.0, color="#1A1A1A")
    ax.tick_params(axis="x", which="major", direction="in", length=4.5, width=0.95, pad=6, color="#222222")

    # Y-axis end labels only (no ticks, clean alignment matching original pial / wm)
    ax.set_yticks([0.0, 1.0])
    ax.set_yticklabels(["底层", "表层"], fontsize=11.0, color="#1A1A1A")
    ax.tick_params(axis="y", which="major", length=0, pad=7)

    # Axis titles (concise desensitized Chinese terminology)
    ax.set_xlabel(r"特征响应强度 ($\times 10^{4}$)", fontsize=12.5, color="#111111", labelpad=8)
    ax.set_ylabel("归一化层间深度", fontsize=12.5, color="#111111", labelpad=6)

    # Bold lowercase panel label 'e' positioned cleanly matching original (zero font fallback warning)
    fig.text(0.068, 0.930, "e", fontsize=22, fontweight="bold", color="#000000", ha="left", va="center")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00071.png")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
