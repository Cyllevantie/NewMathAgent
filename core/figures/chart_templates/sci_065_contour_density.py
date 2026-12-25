from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.gridspec as gridspec
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    get_palette = None

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(hx: str) -> np.ndarray:
    return np.array(mcolors.to_rgb(hx), dtype=float)


def _mix(c1: str | np.ndarray, c2: str | np.ndarray, t: float) -> str:
    a = _hex_to_rgb(c1) if isinstance(c1, str) else np.asarray(c1, dtype=float)
    b = _hex_to_rgb(c2) if isinstance(c2, str) else np.asarray(c2, dtype=float)
    rgb = np.clip((1.0 - t) * a + t * b, 0.0, 1.0)
    return mcolors.to_hex(rgb)


def _resolve_colors() -> dict:
    has_override = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if has_override and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = (pal + ["#4DBBD5", "#00A087"])[:3]
        c1, c2, c3 = pal[0], pal[1], pal[2]
        ramp1 = [
            _mix("#FFFFFF", c1, 0.32),
            _mix("#FFFFFF", c1, 0.50),
            _mix("#FFFFFF", c1, 0.68),
            _mix("#FFFFFF", c1, 0.85),
            c1,
            _mix(c1, "#2A2438", 0.22),
            _mix(c1, "#1F1B2C", 0.42),
            _mix(c1, "#1A1822", 0.56),
        ]
        ramp2 = [
            _mix("#FFFFFF", c2, 0.32),
            _mix("#FFFFFF", c2, 0.50),
            _mix("#FFFFFF", c2, 0.68),
            _mix("#FFFFFF", c2, 0.85),
            c2,
            _mix(c2, "#382A1E", 0.24),
            _mix(c2, "#2A2018", 0.44),
            _mix(c2, "#201914", 0.58),
        ]
        return {
            "stage1_line": c1,
            "stage1_fill": _mix("#FFFFFF", c1, 0.24),
            "stage1_cmap": mcolors.ListedColormap(ramp1),
            "stage2_line": c2,
            "stage2_fill": _mix("#FFFFFF", c2, 0.24),
            "stage2_cmap": mcolors.ListedColormap(ramp2),
            "target": c3,
        }

    # Exact colors sampled from original figure lib1_10672_m01.png
    ramp1_orig = [
        "#D8B9F5",
        "#C89DF2",
        "#B980EE",
        "#A960E9",
        "#9A3FDF",
        "#8B24CE",
        "#7B22AE",
        "#6C2D8C",
        "#5E3074",
    ]
    ramp2_orig = [
        "#EEB996",
        "#ECAB7F",
        "#EA9C66",
        "#E68D4A",
        "#DC7D31",
        "#BB6C30",
        "#965A30",
        "#754D34",
        "#604331",
    ]
    return {
        "stage1_line": "#7B069E",
        "stage1_fill": "#D5B6EE",
        "stage1_cmap": mcolors.ListedColormap(ramp1_orig),
        "stage2_line": "#F59340",
        "stage2_fill": "#FBE3CE",
        "stage2_cmap": mcolors.ListedColormap(ramp2_orig),
        "target": "#B72D88",
    }


def _sample_gmm(
    rng: np.random.Generator,
    n_total: int,
    components: list[tuple[float, list[float], list[list[float]]]],
) -> np.ndarray:
    weights = np.array([c[0] for c in components], dtype=float)
    weights /= weights.sum()
    counts = rng.multinomial(n_total, weights)
    parts = []
    for cnt, (_, mean, cov) in zip(counts, components):
        if cnt > 0:
            parts.append(
                rng.multivariate_normal(
                    np.asarray(mean, dtype=float),
                    np.asarray(cov, dtype=float),
                    size=cnt,
                )
            )
    return np.vstack(parts)


def _generate_data() -> tuple[np.ndarray, np.ndarray, tuple[float, float]]:
    rng = np.random.default_rng(202604)

    # Stage 1 (Loops 0-20 -> 迭代 0-20 轮): tight at x ~ 0, elongated vertically
    s1_components = [
        (0.28, [0.0010, 2850.0], [[0.000016, 0.0], [0.0, 200000.0]]),
        (0.20, [0.0016, 4050.0], [[0.000024, 0.0], [0.0, 520000.0]]),
        (0.18, [0.0014, 5250.0], [[0.000022, 0.0], [0.0, 460000.0]]),
        (0.08, [0.0010, 6250.0], [[0.000016, 0.0], [0.0, 190000.0]]),
        (0.11, [0.0012, 1480.0], [[0.000020, 0.0], [0.0, 210000.0]]),
        (0.09, [0.0110, 2240.0], [[0.000055, -1.0], [-1.0, 260000.0]]),
        (0.04, [0.0175, 2050.0], [[0.000048, 0.0], [0.0, 180000.0]]),
        (0.02, [0.0320, 2400.0], [[0.000400, 0.0], [0.0, 300000.0]]),
    ]
    s1 = _sample_gmm(rng, 2800, s1_components)
    s1[:, 0] = np.clip(s1[:, 0], -0.0055, 0.14)
    s1[:, 1] = np.clip(s1[:, 1], 680.0, 7050.0)

    # Stage 2 (Loops 100-120 -> 迭代 100-120 轮): smooth concentrated peak at (0.180, 1500)
    s2_components = [
        (0.50, [0.180, 1485.0], [[0.00033, -2.5], [-2.5, 56000.0]]),
        (0.24, [0.160, 1590.0], [[0.00040, -2.0], [-2.0, 72000.0]]),
        (0.10, [0.198, 1435.0], [[0.00020, -0.8], [-0.8, 52000.0]]),
        (0.09, [0.114, 1690.0], [[0.00032, 0.4], [0.4, 64000.0]]),
        (0.07, [0.175, 2240.0], [[0.00028, 0.1], [0.1, 68000.0]]),
    ]
    s2 = _sample_gmm(rng, 2800, s2_components)
    s2[:, 0] = np.clip(s2[:, 0], 0.05, 0.228)
    s2[:, 1] = np.clip(s2[:, 1], 880.0, 2720.0)

    target = (0.200, 1500.0)
    return s1, s2, target


def _eval_2d_kde(
    pts: np.ndarray,
    xlim: tuple[float, float],
    ylim: tuple[float, float],
    bw_scale: float = 1.0,
    n_grid: int = 220,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    # Normalize coordinates so KDE bandwidth is isotropic visually
    x_span = xlim[1] - xlim[0]
    y_span = ylim[1] - ylim[0]
    xn = (pts[:, 0] - xlim[0]) / x_span
    yn = (pts[:, 1] - ylim[0]) / y_span
    kde = gaussian_kde(np.vstack([xn, yn]))
    kde.set_bandwidth(kde.factor * bw_scale)

    xg = np.linspace(xlim[0], xlim[1], n_grid)
    yg = np.linspace(ylim[0], ylim[1], n_grid)
    XX, YY = np.meshgrid(xg, yg)
    coords = np.vstack([(XX.ravel() - xlim[0]) / x_span, (YY.ravel() - ylim[0]) / y_span])
    ZZ = kde(coords).reshape(XX.shape)
    return XX, YY, ZZ


def _eval_1d_kde(
    vals: np.ndarray, vmin: float, vmax: float, bw_scale: float = 1.0, n_pts: int = 400
) -> tuple[np.ndarray, np.ndarray]:
    kde = gaussian_kde(vals)
    kde.set_bandwidth(kde.factor * bw_scale)
    grid = np.linspace(vmin, vmax, n_pts)
    return grid, kde(grid)


def _fmt_x(val: float, _pos: int) -> str:
    if abs(val) < 1e-9:
        return "0"
    return f"{val:.2f}"


def _fmt_y(val: float, _pos: int) -> str:
    return f"{int(round(val)):,}"


def main() -> None:
    colors = _resolve_colors()
    s1, s2, target = _generate_data()

    xlim = (-0.01, 0.25)
    ylim = (0.0, 8000.0)

    # Create square-ish canvas matching 924x908 (ar=1.018)
    fig = plt.figure(figsize=(6.4, 6.29), facecolor="#FFFFFF")
    gs = gridspec.GridSpec(
        2,
        2,
        width_ratios=[4.35, 1.0],
        height_ratios=[1.0, 4.35],
        wspace=0.055,
        hspace=0.055,
        left=0.19,
        right=0.935,
        bottom=0.14,
        top=0.955,
    )

    ax_top = fig.add_subplot(gs[0, 0])
    ax_main = fig.add_subplot(gs[1, 0], sharex=ax_top)
    ax_right = fig.add_subplot(gs[1, 1], sharey=ax_main)

    # --- Main 2D filled KDE contours ---
    # Stage 1 (purple)
    X1, Y1, Z1 = _eval_2d_kde(s1, xlim, ylim, bw_scale=1.18, n_grid=260)
    z1_max = float(Z1.max())
    levels1 = np.linspace(z1_max * 0.058, z1_max * 1.02, 10)
    ax_main.contourf(
        X1,
        Y1,
        Z1,
        levels=levels1,
        cmap=colors["stage1_cmap"],
        antialiased=True,
        zorder=2,
    )

    # Stage 2 (orange)
    X2, Y2, Z2 = _eval_2d_kde(s2, xlim, ylim, bw_scale=1.28, n_grid=260)
    z2_max = float(Z2.max())
    levels2 = np.linspace(z2_max * 0.058, z2_max * 1.02, 10)
    ax_main.contourf(
        X2,
        Y2,
        Z2,
        levels=levels2,
        cmap=colors["stage2_cmap"],
        antialiased=True,
        zorder=3,
    )

    # Target star marker
    ax_main.plot(
        target[0],
        target[1],
        marker="*",
        markersize=20,
        color=colors["target"],
        markeredgecolor="#FFFFFF",
        markeredgewidth=1.1,
        linestyle="None",
        zorder=6,
    )

    # Axis limits & ticks
    ax_main.set_xlim(*xlim)
    ax_main.set_ylim(*ylim)
    xticks = [0.0, 0.05, 0.10, 0.15, 0.20, 0.25]
    yticks = np.arange(0, 8001, 1000)
    ax_main.set_xticks(xticks)
    ax_main.xaxis.set_major_formatter(mticker.FuncFormatter(_fmt_x))
    ax_main.set_yticks(yticks)
    ax_main.yaxis.set_major_formatter(mticker.FuncFormatter(_fmt_y))

    ax_main.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=5.5,
        width=0.95,
        labelsize=11.0,
        colors="#111111",
        pad=5,
    )
    ax_main.spines["top"].set_visible(False)
    ax_main.spines["right"].set_visible(False)
    ax_main.spines["left"].set_linewidth(0.95)
    ax_main.spines["bottom"].set_linewidth(0.95)
    ax_main.spines["left"].set_color("#222222")
    ax_main.spines["bottom"].set_color("#222222")
    ax_main.set_facecolor("#FFFFFF")

    ax_main.set_xlabel(r"特征密度 ($\mathrm{m}^{-3}$)", fontsize=12.5, labelpad=8, color="#111111")
    ax_main.set_ylabel("集中度指标", fontsize=12.5, labelpad=8, color="#111111")

    # Legend (frameless, upper right inside main panel)
    legend_handles = [
        Patch(facecolor=colors["stage1_line"], edgecolor="none", label="迭代 0–20 轮"),
        Patch(facecolor=colors["stage2_line"], edgecolor="none", label="迭代 100–120 轮"),
        Line2D(
            [0],
            [0],
            marker="*",
            color="none",
            markerfacecolor=colors["target"],
            markeredgecolor=colors["target"],
            markersize=13.0,
            label="目标最优点",
        ),
    ]
    leg = ax_main.legend(
        handles=legend_handles,
        loc="upper right",
        bbox_to_anchor=(0.975, 0.985),
        frameon=False,
        fontsize=10.5,
        handlelength=1.0,
        handleheight=1.0,
        handletextpad=0.6,
        labelspacing=0.6,
        borderpad=0.2,
    )
    for text in leg.get_texts():
        text.set_color("#111111")

    # --- Top marginal KDE ---
    gx, d1x = _eval_1d_kde(s1[:, 0], xlim[0], xlim[1], bw_scale=1.12, n_pts=600)
    _, d2x = _eval_1d_kde(s2[:, 0], xlim[0], xlim[1], bw_scale=1.18, n_pts=600)
    y_top_max = max(float(d1x.max()), float(d2x.max())) * 1.12
    scale_x = 0.27 / (float(d2x.max()) / float(d1x.max()))
    d2x_plot = d2x * np.clip(scale_x, 0.75, 1.35)

    ax_top.fill_between(gx, 0, d2x_plot, color=colors["stage2_fill"], alpha=0.85, zorder=2)
    ax_top.plot(gx, d2x_plot, color=colors["stage2_line"], lw=1.85, zorder=3)
    ax_top.fill_between(gx, 0, d1x, color=colors["stage1_fill"], alpha=0.72, zorder=4)
    ax_top.plot(gx, d1x, color=colors["stage1_line"], lw=1.85, zorder=5)

    ax_top.set_xlim(*xlim)
    ax_top.set_ylim(0, y_top_max)
    ax_top.set_xticks(xticks)
    ax_top.tick_params(
        axis="x",
        which="major",
        direction="out",
        length=5.0,
        width=0.95,
        colors="#222222",
        labelbottom=False,
    )
    ax_top.set_yticks([])
    for sp in ("top", "left", "right"):
        ax_top.spines[sp].set_visible(False)
    ax_top.spines["bottom"].set_linewidth(0.95)
    ax_top.spines["bottom"].set_color("#222222")
    ax_top.set_facecolor("#FFFFFF")

    # --- Right marginal KDE ---
    gy, d1y = _eval_1d_kde(s1[:, 1], ylim[0], ylim[1], bw_scale=1.08, n_pts=600)
    _, d2y = _eval_1d_kde(s2[:, 1], ylim[0], ylim[1], bw_scale=0.92, n_pts=600)
    x_right_max = max(float(d1y.max()), float(d2y.max())) * 1.16
    ratio_y = float(d1y.max()) / float(d2y.max())
    d1y_plot = d1y * np.clip(0.195 / max(ratio_y, 1e-6), 0.72, 1.35)

    ax_right.fill_betweenx(gy, 0, d1y_plot, color=colors["stage1_fill"], alpha=0.72, zorder=2)
    ax_right.plot(d1y_plot, gy, color=colors["stage1_line"], lw=1.85, zorder=3)
    ax_right.fill_betweenx(gy, 0, d2y, color=colors["stage2_fill"], alpha=0.85, zorder=4)
    ax_right.plot(d2y, gy, color=colors["stage2_line"], lw=1.85, zorder=5)

    ax_right.set_ylim(*ylim)
    ax_right.set_xlim(0, x_right_max)
    ax_right.set_yticks(yticks)
    ax_right.tick_params(
        axis="y",
        which="major",
        direction="out",
        length=5.0,
        width=0.95,
        colors="#222222",
        labelleft=False,
    )
    ax_right.set_xticks([])
    for sp in ("top", "right", "bottom"):
        ax_right.spines[sp].set_visible(False)
    ax_right.spines["left"].set_linewidth(0.95)
    ax_right.spines["left"].set_color("#222222")
    ax_right.set_facecolor("#FFFFFF")

    # Panel label "a" in top-left corner
    fig.text(
        0.044,
        0.946,
        "a",
        fontsize=17,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
        fontfamily="DejaVu Sans",
    )

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00065.png"
    )
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
