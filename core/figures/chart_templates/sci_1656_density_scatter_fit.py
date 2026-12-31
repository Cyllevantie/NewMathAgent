import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_cmap():
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        return plt.get_cmap(cmap_name)
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_cols = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_name or custom_cols:
        cols = list(get_palette("auto"))
        if len(cols) >= 2:
            return mcolors.LinearSegmentedColormap.from_list("custom_density", cols[:6], N=256)
    return plt.get_cmap("viridis")


def _generate_left_data(rng: np.random.Generator, n_total: int = 24494):
    """Generate bimodal/skewed 2D density matching panel A (R ≈ 0.36)."""
    # 1) Tight bright yellow-green dense core near (0.58, 1.51)
    n1 = 6800
    cov1 = np.array([[0.0065, 0.0032], [0.0032, 0.0115]])
    d1 = rng.multivariate_normal([0.58, 1.51], cov1, size=n1)

    # 2) Secondary upper-right teal-green ridge near (0.85, 1.65)
    n2 = 5800
    cov2 = np.array([[0.030, 0.013], [0.013, 0.025]])
    d2 = rng.multivariate_normal([0.84, 1.64], cov2, size=n2)

    # 3) Main tilted body
    n3 = 7600
    cov3 = np.array([[0.062, 0.019], [0.019, 0.036]])
    d3 = rng.multivariate_normal([0.78, 1.57], cov3, size=n3)

    # 4) Upper-right tail fan (stays mostly above y=1.1)
    n4 = 2400
    cov4 = np.array([[0.046, 0.024], [0.024, 0.058]])
    d4 = rng.multivariate_normal([1.14, 1.72], cov4, size=n4)

    # 5) Crisp left flank near x=0.35..0.55
    n5 = 1400
    cov5 = np.array([[0.013, 0.002], [0.002, 0.048]])
    d5 = rng.multivariate_normal([0.46, 1.46], cov5, size=n5)

    # 6) Sparse outer scatter matching reference silhouette
    n6 = n_total - (n1 + n2 + n3 + n4 + n5) - 24
    cov6 = np.array([[0.105, 0.045], [0.045, 0.082]])
    d6 = rng.multivariate_normal([0.82, 1.65], cov6, size=n6)

    ex = np.array([
        0.00, 0.00, 0.01, 0.02, 0.04, 0.08, 0.12, 0.15,
        0.52, 0.54, 1.54, 1.62, 1.71, 1.76, 1.78, 1.82,
        1.86, 1.91, 1.95, 1.99, 1.48, 1.56, 1.66, 0.31,
    ])
    ey = np.array([
        0.78, 1.60, 1.48, 1.92, 1.32, 1.42, 1.58, 1.72,
        2.61, 0.70, 2.48, 2.25, 2.15, 2.47, 2.06, 2.41,
        2.34, 2.09, 2.17, 1.75, 2.55, 1.92, 2.38, 2.43,
    ])
    d_out = np.column_stack([ex, ey])

    data = np.vstack([d1, d2, d3, d4, d5, d6, d_out])
    x = np.clip(data[:, 0], 0.0, 2.02)
    y = np.clip(data[:, 1], 0.68, 2.64)
    return x, y


def _generate_right_data(rng: np.random.Generator, n_total: int = 7289):
    """Generate tilted elliptical 2D density matching panel B (R ≈ 0.46)."""
    # 1) Dense core elongated upward-right
    n1 = 3000
    cov1 = np.array([[0.024, 0.012], [0.012, 0.023]])
    d1 = rng.multivariate_normal([1.31, 1.33], cov1, size=n1)

    # 2) Tight inner hot spot around (1.35, 1.36)
    n2 = 1200
    cov2 = np.array([[0.010, 0.0045], [0.0045, 0.010]])
    d2 = rng.multivariate_normal([1.34, 1.35], cov2, size=n2)

    # 3) Main envelope
    n3 = 2300
    cov3 = np.array([[0.048, 0.022], [0.022, 0.039]])
    d3 = rng.multivariate_normal([1.31, 1.35], cov3, size=n3)

    # 4) Sparse outer halo
    n4 = n_total - (n1 + n2 + n3) - 10
    cov4 = np.array([[0.088, 0.042], [0.042, 0.068]])
    d4 = rng.multivariate_normal([1.32, 1.37], cov4, size=n4)

    # 5) Characteristic sparse extreme outliers (including far right at x≈2.76, y≈2.01)
    ex = np.array([0.46, 0.58, 0.64, 0.72, 1.03, 1.12, 2.02, 2.12, 2.21, 2.76])
    ey = np.array([1.15, 1.24, 1.04, 1.48, 0.67, 0.80, 1.98, 1.72, 1.88, 2.01])
    d_out = np.column_stack([ex, ey])

    data = np.vstack([d1, d2, d3, d4, d_out])
    x = np.clip(data[:, 0], 0.44, 2.80)
    y = np.clip(data[:, 1], 0.66, 2.04)
    return x, y


def _tune_correlation(x: np.ndarray, y: np.ndarray, target_r: float) -> np.ndarray:
    """Apply minimal linear shear to match exact target Pearson R while keeping mean/std."""
    mx, my = x.mean(), y.mean()
    sx, sy = x.std(), y.std()
    zx = (x - mx) / sx
    zy = (y - my) / sy
    # Orthogonalize zy against zx
    r_cur = float(np.dot(zx, zy) / len(zx))
    zy_orth = zy - r_cur * zx
    zy_orth /= zy_orth.std()
    zy_new = target_r * zx + np.sqrt(1.0 - target_r ** 2) * zy_orth
    return my + sy * zy_new


def _draw_panel(
    fig: plt.Figure,
    ax_rect: list[float],
    cax_rect: list[float],
    x: np.ndarray,
    y: np.ndarray,
    bins: tuple[int, int],
    hist_range: list[list[float]],
    vmin: float,
    vmax: float,
    cmap,
    title: str,
    xlabel: str,
    ylabel: str,
    xlim: tuple[float, float],
    ylim: tuple[float, float],
    xticks: list[float],
    xtick_labels: list[str],
    yticks: list[float],
    ytick_labels: list[str],
    cb_ticks: list[int],
    r_val: float,
):
    ax = fig.add_axes(ax_rect)
    ax.set_facecolor("#FFFFFF")

    h = ax.hist2d(
        x,
        y,
        bins=bins,
        range=hist_range,
        cmap=cmap,
        cmin=1,
        vmin=vmin,
        vmax=vmax,
        rasterized=False,
    )
    quad = h[3]

    # Clean L-shaped Nature spines
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.55)
    ax.spines["bottom"].set_linewidth(1.55)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")

    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    ax.set_xticks(xticks)
    ax.set_xticklabels(xtick_labels, fontsize=11, color="#000000")
    ax.set_yticks(yticks)
    ax.set_yticklabels(ytick_labels, fontsize=11, color="#000000")
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=4.5,
        width=1.45,
        color="#000000",
        pad=4,
    )

    ax.set_xlabel(xlabel, fontsize=11.5, color="#000000", labelpad=6)
    ax.set_ylabel(ylabel, fontsize=11.5, color="#000000", labelpad=5)
    ax.set_title(title, fontsize=11.5, color="#000000", pad=9)

    # Bottom-right correlation annotation
    ax.text(
        0.555,
        0.04,
        f"$R = {r_val:.2f},$\n$P < 2.2 \\times 10^{{-16}}$",
        transform=ax.transAxes,
        fontsize=10.5,
        color="#000000",
        ha="left",
        va="bottom",
        linespacing=1.18,
    )

    # Compact ggplot2-style vertical colorbar with white tick lines across bar
    cax = fig.add_axes(cax_rect)
    cb = fig.colorbar(quad, cax=cax)
    cb.outline.set_visible(False)
    cb.set_ticks(cb_ticks)
    cb.set_ticklabels([str(t) for t in cb_ticks])
    cb.ax.tick_params(
        axis="y",
        which="major",
        direction="out",
        length=0,
        pad=4,
        labelsize=10.8,
        colors="#000000",
    )
    # White horizontal tick dashes across the colorbar body (matching reference)
    for tv in cb_ticks:
        cb.ax.plot([0.0, 0.23], [tv, tv], color="#FFFFFF", linewidth=0.9, solid_capstyle="butt")
        cb.ax.plot([0.77, 1.0], [tv, tv], color="#FFFFFF", linewidth=0.9, solid_capstyle="butt")

    cb.ax.text(
        0.0,
        1.07,
        "计数",
        transform=cb.ax.transAxes,
        fontsize=11.0,
        color="#000000",
        ha="left",
        va="bottom",
    )


def main():
    rng = np.random.default_rng(202612)
    cmap = _resolve_cmap()

    x1, y1 = _generate_left_data(rng, n_total=24494)
    y1 = np.clip(_tune_correlation(x1, y1, 0.362), 0.68, 2.64)
    r1, _ = stats.pearsonr(x1, y1)

    x2, y2 = _generate_right_data(rng, n_total=7289)
    y2 = np.clip(_tune_correlation(x2, y2, 0.460), 0.66, 2.04)
    r2, _ = stats.pearsonr(x2, y2)

    # Exact canvas aspect matching 822x415 (AR = 1.981)
    fig = plt.figure(figsize=(8.22, 4.42), facecolor="#FFFFFF")

    # Left panel: System A1
    _draw_panel(
        fig=fig,
        ax_rect=[0.118, 0.210, 0.296, 0.618],
        cax_rect=[0.427, 0.335, 0.028, 0.335],
        x=x1,
        y=y1,
        bins=(104, 102),
        hist_range=[[0.0, 2.04], [0.66, 2.66]],
        vmin=1,
        vmax=58,
        cmap=cmap,
        title="系统 A1，$n = 24{,}494$ 个样本",
        xlabel="指标 M ($\\log_{10}[\\mathrm{S} + 1]$)",
        ylabel="指标 E ($\\log_{10}[\\mathrm{S} + 1]$)",
        xlim=(-0.10, 2.08),
        ylim=(0.60, 2.70),
        xticks=[0.0, 0.5, 1.0, 1.5, 2.0],
        xtick_labels=["0", "0.5", "1.0", "1.5", "2.0"],
        yticks=[1.0, 1.5, 2.0, 2.5],
        ytick_labels=["1.0", "1.5", "2.0", "2.5"],
        cb_ticks=[10, 20, 30, 40, 50],
        r_val=r1,
    )

    # Right panel: System B1
    _draw_panel(
        fig=fig,
        ax_rect=[0.602, 0.210, 0.296, 0.618],
        cax_rect=[0.911, 0.335, 0.028, 0.335],
        x=x2,
        y=y2,
        bins=(116, 86),
        hist_range=[[0.42, 2.82], [0.64, 2.06]],
        vmin=1,
        vmax=21,
        cmap=cmap,
        title="系统 B1，$n = 7{,}289$ 个样本",
        xlabel="指标 M ($\\log_{10}[\\mathrm{S} + 1]$)",
        ylabel="指标 F ($\\log_{10}[\\mathrm{S} + 1]$)",
        xlim=(0.34, 2.88),
        ylim=(0.58, 2.13),
        xticks=[1.0, 2.0],
        xtick_labels=["1", "2"],
        yticks=[1.0, 1.5, 2.0],
        ytick_labels=["1.0", "1.5", "2.0"],
        cb_ticks=[5, 10, 15, 20],
        r_val=r2,
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
