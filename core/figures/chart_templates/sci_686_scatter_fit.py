# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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
    """Return colors matching reference swatches by default, or theme colors when requested."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) < 5:
            pal = list(pal) + list(pal)
        return {
            "state2": pal[0],
            "state0": pal[1],
            "bg_peak": pal[2],
            "raw_dots": pal[3],
            "envelope": pal[4],
        }
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        return {
            "state2": cmap(0.18),
            "state0": cmap(0.82),
            "bg_peak": cmap(0.42),
            "raw_dots": cmap(0.62),
            "envelope": cmap(0.08),
        }

    # Exact reference palette (Nature Sustainability stacked peak-fitting style)
    return {
        "state2": "#0A66A3",     # deep cerulean blue doublet (态 II)
        "state0": "#9D8B16",     # muted olive-ochre doublet (态 0)
        "bg_peak": "#74787B",    # medium cool slate gray singlet (基底峰)
        "raw_dots": "#939593",   # neutral gray scatter dots (reference swatch)
        "envelope": "#D3D5D6",   # light silver-gray total fit (reference swatch)
    }


def _pseudo_voigt(x, center, amp, sigma, eta=0.22):
    """Normalized-amplitude Pseudo-Voigt profile (Gaussian + Lorentzian blend)."""
    if amp <= 0.0:
        return np.zeros_like(x, dtype=float)
    dx = (x - center) / sigma
    gauss = np.exp(-0.5 * dx * dx)
    lorentz = 1.0 / (1.0 + 0.5 * dx * dx)
    return amp * ((1.0 - eta) * gauss + eta * lorentz)


def _shirley_baseline(x, total_peaks, base_left, base_right):
    """Compute a smooth descending Shirley-like baseline matching XPS background."""
    # x is descending from ~78.9 to ~68.6, so integrate from right (low BE) to left (high BE)
    cum = np.cumsum(total_peaks[::-1])[::-1]
    cmin, cmax = float(cum.min()), float(cum.max())
    if cmax - cmin < 1e-12:
        shirley = np.linspace(1.0, 0.0, len(x))
    else:
        shirley = (cum - cmin) / (cmax - cmin)
    # Blend slightly with a broad sigmoidal step centered at 74.5 eV so the slope is smooth
    sig = 0.5 * (1.0 + np.tanh((x - 74.4) / 2.2))
    norm = 0.65 * shirley + 0.35 * sig
    norm = (norm - norm.min()) / max(norm.max() - norm.min(), 1e-12)
    return base_right + (base_left - base_right) * norm


def _build_panel_data(spec, x_dense, rng):
    """Generate smooth fitted components, envelope, and realistic raw spectrum points."""
    # Pure Gaussian-dominated Voigt profiles match clean XPS doublet tails
    s2 = _pseudo_voigt(x_dense, *spec["s2_a"], eta=0.04) + _pseudo_voigt(x_dense, *spec["s2_b"], eta=0.04)
    bg = _pseudo_voigt(x_dense, *spec["bg"], eta=0.03)
    s0 = _pseudo_voigt(x_dense, *spec["s0_a"], eta=0.04) + _pseudo_voigt(x_dense, *spec["s0_b"], eta=0.04)
    peaks_sum = s2 + bg + s0

    base = _shirley_baseline(x_dense, peaks_sum, spec["base_l"], spec["base_r"])
    env = base + peaks_sum

    # Sample raw experimental dots along the spectrum with subtle jitter
    n_pts = spec["n_pts"]
    x_raw = np.linspace(spec["x_start"], spec["x_end"], n_pts)
    x_raw += rng.uniform(-0.025, 0.025, size=n_pts)
    x_raw = np.clip(x_raw, x_dense.min(), x_dense.max())
    env_raw = np.interp(x_raw, x_dense[::-1], env[::-1])
    noise = rng.normal(0.0, spec["noise"], size=n_pts)
    if spec.get("extra_spike"):
        idx, mag = spec["extra_spike"]
        noise[idx] += mag
    y_raw = env_raw + noise

    return {
        "x": x_dense,
        "base": base,
        "s2": base + s2,
        "bg": base + bg,
        "s0": base + s0,
        "env": env,
        "x_raw": x_raw,
        "y_raw": y_raw,
    }


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    rng = np.random.default_rng(20260686)

    # Dense binding energy grid (descending, matching XPS convention)
    x_dense = np.linspace(78.9, 68.6, 360)

    # 5 stacked panels ordered top -> bottom
    panels = [
        {
            "label": "工况 C-0.4",
            "ratio": "态 II: 100%",
            "base_l": 0.43, "base_r": 0.08,
            "s2_a": (75.95, 0.27, 0.65), "s2_b": (72.35, 0.21, 0.60),
            "bg": (74.85, 0.39, 1.00),
            "s0_a": (73.80, 0.0, 0.46), "s0_b": (70.45, 0.0, 0.44),
            "n_pts": 92, "x_start": 78.75, "x_end": 68.80, "noise": 0.025,
            "extra_spike": None,
        },
        {
            "label": "工况 C-0.3",
            "ratio": "态 II: 100%",
            "base_l": 0.44, "base_r": 0.08,
            "s2_a": (75.65, 0.37, 0.72), "s2_b": (72.35, 0.26, 0.62),
            "bg": (74.85, 0.14, 1.15),
            "s0_a": (73.80, 0.0, 0.46), "s0_b": (70.45, 0.0, 0.44),
            "n_pts": 88, "x_start": 78.70, "x_end": 68.80, "noise": 0.024,
            "extra_spike": (30, 0.075),
        },
        {
            "label": "工况 C-0.2",
            "ratio": "态 II: 100%",
            "base_l": 0.43, "base_r": 0.08,
            "s2_a": (75.95, 0.28, 0.65), "s2_b": (72.40, 0.22, 0.62),
            "bg": (75.02, 0.38, 1.00),
            "s0_a": (73.80, 0.0, 0.46), "s0_b": (70.45, 0.0, 0.44),
            "n_pts": 92, "x_start": 78.80, "x_end": 68.80, "noise": 0.025,
            "extra_spike": None,
        },
        {
            "label": "工况 C-0.1",
            "ratio": "态 II: 79%",
            "base_l": 0.46, "base_r": 0.06,
            "s2_a": (76.35, 0.19, 0.72), "s2_b": (72.40, 0.18, 0.64),
            "bg": (75.25, 0.42, 1.08),
            "s0_a": (73.95, 0.080, 0.43), "s0_b": (70.50, 0.130, 0.41),
            "n_pts": 88, "x_start": 78.85, "x_end": 68.80, "noise": 0.021,
            "extra_spike": None,
        },
        {
            "label": "基准 C-0.0",
            "ratio": "态 II: 70%",
            "base_l": 0.35, "base_r": 0.05,
            "s2_a": (76.00, 0.20, 0.74), "s2_b": (72.45, 0.21, 0.66),
            "bg": (75.20, 0.26, 1.22),
            "s0_a": (73.75, 0.130, 0.45), "s0_b": (70.40, 0.190, 0.43),
            "n_pts": 86, "x_start": 78.75, "x_end": 68.90, "noise": 0.019,
            "extra_spike": None,
        },
    ]

    # Exact reference aspect ratio: 585 x 870 (AR = 0.6724)
    fig, axes = plt.subplots(
        5, 1,
        figsize=(5.85, 8.70),
        sharex=True,
        gridspec_kw={"hspace": 0.0},
    )
    fig.patch.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.145, right=0.935, bottom=0.105, top=0.930, hspace=0.0)

    for i, (ax, spec) in enumerate(zip(axes, panels)):
        d = _build_panel_data(spec, x_dense, rng)
        ax.set_facecolor("#FFFFFF")

        # Raw data scatter points (bold beaded texture matching reference)
        ax.scatter(
            d["x_raw"], d["y_raw"],
            s=44, marker="o",
            color=colors["raw_dots"],
            edgecolors="none",
            alpha=0.92,
            zorder=1,
        )

        # Fitted component curves (drawn on top of dots)
        ax.plot(d["x"], d["s0"], color=colors["state0"], lw=1.40, solid_capstyle="round", zorder=2)
        ax.plot(d["x"], d["bg"], color=colors["bg_peak"], lw=1.40, solid_capstyle="round", zorder=3)
        ax.plot(d["x"], d["s2"], color=colors["state2"], lw=1.45, solid_capstyle="round", zorder=4)

        # Total fitted envelope curve
        ax.plot(d["x"], d["env"], color=colors["envelope"], lw=2.30, solid_capstyle="round", zorder=5)

        # Panel limits (inverted x-axis)
        ax.set_xlim(79.0, 68.6)
        ax.set_ylim(-0.04, 1.00)
        ax.set_yticks([])

        # Clean crisp frame borders matching stacked layout
        for spine_name, spine in ax.spines.items():
            spine.set_color("#1A1A1A")
            spine.set_linewidth(0.95)
            spine.set_visible(True)

        if i < 4:
            ax.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)
        else:
            ax.set_xticks([78, 76, 74, 72, 70])
            ax.set_xticklabels(["78", "76", "74", "72", "70"], fontsize=11, color="#1A1A1A")
            ax.tick_params(axis="x", which="major", direction="out", length=5.0, width=0.95, pad=5, top=False)
            ax.set_xlabel("结合能 (eV)", fontsize=12.5, color="#111111", labelpad=8)

        # Internal annotations
        if i == 0:
            ax.text(
                0.028, 0.835, "通道 4f",
                transform=ax.transAxes, ha="left", va="center",
                fontsize=12.0, color="#111111",
            )
        ax.text(
            0.972, 0.835, spec["ratio"],
            transform=ax.transAxes, ha="right", va="center",
            fontsize=11.8, color="#111111",
        )
        ax.text(
            0.028, 0.135, spec["label"],
            transform=ax.transAxes, ha="left", va="center",
            fontsize=11.8, color="#111111",
        )

        # Bottom panel peak assignment brackets (1:1 geometry with reference)
        if i == 4:
            # 态 II doublet bracket (76.00 to 72.45)
            y_b2 = 0.725
            ax.plot([76.00, 72.45], [y_b2, y_b2], color="#111111", lw=1.35, ls=(0, (3.2, 2.2)), zorder=6)
            ax.plot([76.00, 76.00], [y_b2, 0.45], color="#111111", lw=1.35, ls=(0, (3.2, 2.2)), zorder=6)
            ax.plot([72.45, 72.45], [y_b2, 0.45], color="#111111", lw=1.35, ls=(0, (3.2, 2.2)), zorder=6)
            ax.text(74.22, y_b2 + 0.04, "态 II", ha="center", va="bottom", fontsize=11.2, color="#111111", zorder=7)

            # 态 0 doublet bracket (73.75 to 70.40)
            y_b0 = 0.45
            ax.plot([73.75, 70.40], [y_b0, y_b0], color="#111111", lw=1.35, ls=(0, (3.2, 2.2)), zorder=6)
            ax.plot([73.75, 73.75], [y_b0, 0.25], color="#111111", lw=1.35, ls=(0, (3.2, 2.2)), zorder=6)
            ax.plot([70.40, 70.40], [y_b0, 0.16], color="#111111", lw=1.35, ls=(0, (3.2, 2.2)), zorder=6)
            ax.text(71.75, y_b0 + 0.035, "态 0", ha="center", va="bottom", fontsize=11.2, color="#111111", zorder=7)

            # 基底峰 vertical marker (75.20)
            ax.plot([75.20, 75.20], [0.695, 0.24], color="#111111", lw=1.35, ls=(0, (3.2, 2.2)), zorder=6)
            ax.text(75.15, 0.11, "基底峰", ha="center", va="center", fontsize=11.0, color="#111111", zorder=7)

    # Shared vertical axis label and top-left bold panel tag
    fig.text(0.064, 0.517, "信号强度 (a.u.)", rotation=90, ha="center", va="center", fontsize=13.0, color="#111111")
    fig.text(0.078, 0.936, "e", ha="left", va="bottom", fontsize=18.5, fontweight="bold", color="#000000")

    # Invisible corner anchors to preserve exact canvas aspect ratio under bbox_inches="tight"
    fig.text(0.002, 0.002, " ", fontsize=1)
    fig.text(0.998, 0.998, " ", fontsize=1)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
