import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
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


def _build_signal(t: np.ndarray) -> np.ndarray:
    """Construct smooth synthetic response curve matching the 4-stage transient profile."""
    # Exact visual control points matching the reference curve:
    # flat 0 -> sharp rise -> rounded peak ~1.445 at t=59 -> smooth trough ~0.812 at t=94
    # -> concave-down diffusive mixing recovery -> plateau ~1.198 with tiny late drift
    t_pts = np.array([
        48.0, 49.5, 50.8, 52.2, 54.0, 56.0, 58.2, 60.5, 63.5, 67.0,
        71.0, 75.5, 80.5, 86.0, 91.5, 97.0, 104.0, 114.0, 128.0, 146.0,
        168.0, 195.0, 230.0, 275.0, 326.0, 390.0, 465.0, 550.0, 645.0, 740.0,
        795.0, 840.0, 875.0, 900.0,
    ])
    y_pts = np.array([
        0.000, 0.005, 0.080, 0.420, 0.960, 1.320, 1.442, 1.430, 1.355, 1.245,
        1.115, 0.995, 0.900, 0.838, 0.815, 0.822, 0.858, 0.916, 0.978, 1.032,
        1.072, 1.102, 1.125, 1.142, 1.155, 1.167, 1.178, 1.186, 1.192, 1.196,
        1.198, 1.204, 1.200, 1.196,
    ])
    interp = PchipInterpolator(t_pts, y_pts)
    y = np.zeros_like(t, dtype=float)
    mask = t >= 48.0
    y[mask] = interp(t[mask])
    y[t < 49.0] = 0.0

    # Add ultra-fine deterministic sensor noise for authentic measurement look
    rng = np.random.default_rng(42)
    noise = rng.normal(0.0, 0.0012, size=t.shape)
    noise[t < 49.0] = 0.0
    y += noise
    return y


def _get_colors():
    """Return default reference-matched colors or theme-recolored palette colors."""
    has_palette = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_palette:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        return {
            "line": pal[0],
            "band_ii": pal[1],
            "band_iii": pal[2],
            "band_iv": pal[3],
            "band_alpha": 0.42,
            "recolor": True,
        }
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return {
            "line": cmap(0.10),
            "band_ii": cmap(0.35),
            "band_iii": cmap(0.65),
            "band_iv": cmap(0.88),
            "band_alpha": 0.42,
            "recolor": True,
        }

    # Exact reference visual palette: translucent blue, peach, green overlays over crisp black line
    return {
        "line": "#111111",
        "band_ii": "#C5E0FA",
        "band_iii": "#F9D6C4",
        "band_iv": "#C6EAB8",
        "band_alpha": 0.48,
        "recolor": False,
    }


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _get_colors()

    # Figure sized to match reference aspect ratio (1492 x 788, AR = 1.893)
    fig, ax = plt.subplots(figsize=(7.46, 3.94), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    # Fine time grid
    t = np.linspace(0.0, 900.0, 1800)
    y = _build_signal(t)

    # Plot main signal line (zorder=2 so translucent bands soften its color inside zones ii-iv, matching original)
    ax.plot(t, y, color=colors["line"], lw=1.75, solid_capstyle="round", solid_joinstyle="round", zorder=2)

    # Four stage background zones (white i, blue ii, peach iii, green iv, white tail)
    alpha = colors["band_alpha"]
    ax.axvspan(50.0, 88.5, facecolor=colors["band_ii"], edgecolor="none", alpha=alpha, zorder=3)
    ax.axvspan(88.5, 326.0, facecolor=colors["band_iii"], edgecolor="none", alpha=alpha, zorder=3)
    ax.axvspan(326.0, 760.0, facecolor=colors["band_iv"], edgecolor="none", alpha=alpha, zorder=3)

    # Limits matching reference spines
    ax.set_xlim(0, 900)
    ax.set_ylim(-0.11, 1.72)

    # Major and minor ticks
    ax.set_xticks([0, 200, 400, 600, 800])
    ax.xaxis.set_minor_locator(MultipleLocator(100))
    ax.set_yticks([0.0, 0.4, 0.8, 1.2, 1.6])
    ax.yaxis.set_minor_locator(MultipleLocator(0.2))

    ax.tick_params(axis="both", which="major", direction="out", length=5.0, width=0.95, labelsize=14.0, pad=5, colors="#111111")
    ax.tick_params(axis="both", which="minor", direction="out", length=2.8, width=0.80, colors="#111111")

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(0.95)
        spine.set_zorder(5)

    # Axis labels (Chinese-localized & domain-desensitized)
    ax.set_xlabel("时间 (s)", fontsize=15.0, color="#111111", labelpad=6)
    ax.set_ylabel("导纳 (mS)", fontsize=15.0, color="#111111", labelpad=8)

    # Stage annotations (placed cleanly with zero overlap with curve or edges)
    txt_kw = dict(fontsize=14.0, color="#111111", zorder=6)
    ax.text(68, 0.01, "i. 流入前", ha="left", va="bottom", **txt_kw)
    ax.text(58, 1.56, "ii. 预置介质复溶与待测液", ha="left", va="center", **txt_kw)
    ax.text(175, 0.78, "iii. 介质与待测液混合", ha="left", va="center", **txt_kw)
    ax.text(565, 1.35, "iv. 稳态平衡", ha="left", va="center", **txt_kw)
    ax.text(565, 0.03, r"流速 1.5 $\mathrm{\mu L\ min^{-1}}$", ha="left", va="bottom", **txt_kw)

    # Panel letter C (top-left outside axes, matching reference)
    fig.text(0.038, 0.905, "c", fontsize=24, fontweight="bold", color="#111111", ha="left", va="center")

    fig.subplots_adjust(left=0.160, right=0.962, top=0.865, bottom=0.215)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
