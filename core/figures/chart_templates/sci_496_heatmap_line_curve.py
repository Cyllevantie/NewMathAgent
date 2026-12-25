import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from scipy.optimize import curve_fit

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    """Return 4 discrete colors matching reference by default, or recolored via env hooks."""
    default_colors = ["#0000C0", "#099963", "#C700CF", "#FF8000"]
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if pal_env or custom_env:
        pal = get_palette("auto")
        if pal and len(pal) >= 4:
            return list(pal[:4])
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return [matplotlib.colors.to_hex(cmap(v)) for v in (0.12, 0.38, 0.65, 0.90)]
    return default_colors


def hill_func(x, bottom, top, log_ec50, hill):
    """Standard 4-parameter logistic (Hill) response curve on log10 concentration."""
    z = np.clip((log_ec50 - x) * hill, -40.0, 40.0)
    return bottom + (top - bottom) / (1.0 + np.power(10.0, z))


def fit_or_eval_curve(x_obs, y_obs, x_dense, params, is_linear=False):
    """Return smooth curve values using fitted Hill model or true generative curve."""
    if is_linear:
        coef = np.polyfit(x_obs, y_obs, 1)
        return np.polyval(coef, x_dense)
    bottom, top, log_ec50, hill = params
    try:
        popt, _ = curve_fit(
            hill_func,
            x_obs,
            y_obs,
            p0=[bottom, top, log_ec50, hill],
            bounds=(
                [-0.12, -0.08, -11.5, 0.45],
                [0.08, 0.72, -3.2, 2.2],
            ),
            maxfev=3000,
        )
        return hill_func(x_dense, *popt)
    except Exception:
        return hill_func(x_dense, bottom, top, log_ec50, hill)


# Each panel entry:
#   title: desensitized Chinese panel title
#   curves: dict with keys ('nt', 'p1', 's2', 'r3')
#           value = (x_pts, (bottom, top, log_ec50, hill), err_scale, mode)
#           mode = 'hill' or 'flat' (with optional gentle slope given by top)
X_NT = np.array([-12.0, -11.0, -10.0, -9.0, -8.0, -7.0, -6.0, -5.2])
X_P1_STD = np.array([-8.5, -8.0, -7.5, -7.0, -6.5, -6.0, -5.5, -5.0, -4.5])
X_P1_LATE = np.array([-7.5, -7.0, -6.5, -6.0, -5.5, -5.0, -4.5])
X_P1_MID = np.array([-8.0, -7.5, -7.0, -6.5, -6.0, -5.5, -5.0, -4.5])
X_P1_BAR1 = np.array([-9.0, -8.0, -7.5, -7.0, -6.5, -6.0, -5.5, -5.2])
X_P1_BAR2 = np.array([-8.0, -7.5, -7.0, -6.5, -6.0, -5.5, -5.2])
X_P1_R3 = np.array([-7.5, -7.0, -6.5, -6.0, -5.5, -5.0, -4.7])
X_S2_STD = np.array([-7.0, -6.5, -6.0, -5.5, -5.0, -4.5])
X_S2_BAR = np.array([-7.5, -7.0, -6.5, -6.0, -5.5, -5.0, -4.5, -4.0])
X_S2_R3 = np.array([-7.0, -6.5, -6.0, -5.5, -5.0, -4.7])
X_R3 = np.array([-12.0, -10.0, -9.0, -8.0, -7.0, -6.0, -5.0, -4.0])

PANELS = [
    # Row 1
    {
        "title": "通道 C$_1$",
        "nt": (X_NT, (0.00, 0.31, -8.50, 1.12), 0.012, "hill"),
        "p1": (X_P1_STD, (0.00, 0.34, -5.95, 1.00), 0.015, "hill"),
        "s2": (X_S2_STD, (0.00, -0.006, -5.0, 1.0), 0.005, "flat"),
        "r3": (X_R3, (0.00, -0.015, -5.0, 1.0), 0.005, "flat"),
    },
    {
        "title": "通道 C$_2$",
        "nt": (X_NT, (0.00, 0.29, -8.80, 1.15), 0.012, "hill"),
        "p1": (X_P1_STD, (0.00, 0.31, -6.65, 1.05), 0.014, "hill"),
        "s2": (X_S2_STD, (0.00, -0.005, -5.0, 1.0), 0.006, "flat"),
        "r3": (X_R3, (0.00, 0.006, -5.0, 1.0), 0.005, "flat"),
    },
    {
        "title": "通道 C$_3$",
        "nt": (X_NT, (0.00, 0.16, -8.68, 1.20), 0.009, "hill"),
        "p1": (X_P1_MID, (0.00, 0.19, -6.55, 1.00), 0.010, "hill"),
        "s2": (X_S2_STD, (0.00, 0.16, -5.25, 0.95), 0.009, "hill"),
        "r3": (X_R3, (0.00, 0.018, -5.0, 1.0), 0.005, "flat"),
    },
    {
        "title": "通道 C$_4$",
        "nt": (X_NT, (0.00, -0.004, -5.0, 1.0), 0.008, "flat"),
        "p1": (X_P1_LATE, (0.00, -0.032, -5.0, 1.0), 0.011, "flat"),
        "s2": (X_S2_STD, (0.00, 0.002, -5.0, 1.0), 0.008, "flat"),
        "r3": (X_R3, (0.005, 0.012, -5.0, 1.0), 0.009, "flat"),
    },
    {
        "title": "通道 C$_5$",
        "nt": (X_NT, (0.00, 0.30, -8.00, 1.12), 0.012, "hill"),
        "p1": (X_P1_LATE, (0.00, 0.31, -5.22, 0.95), 0.015, "hill"),
        "s2": (X_S2_STD, (0.00, 0.18, -4.48, 0.95), 0.009, "hill"),
        "r3": (X_R3, (0.005, -0.018, -5.0, 1.0), 0.006, "flat"),
    },
    # Row 2
    {
        "title": "通道 C$_6$",
        "nt": (X_NT, (0.00, 0.255, -7.92, 1.15), 0.012, "hill"),
        "p1": (X_P1_LATE, (0.00, 0.30, -5.25, 1.00), 0.015, "hill"),
        "s2": (X_S2_STD, (0.00, 0.18, -4.42, 1.05), 0.010, "hill"),
        "r3": (X_R3, (0.005, 0.008, -5.0, 1.0), 0.006, "flat"),
    },
    {
        "title": "通道 C$_7$",
        "nt": (X_NT, (0.00, 0.39, -7.82, 1.18), 0.018, "hill"),
        "p1": (X_P1_LATE, (0.00, 0.36, -4.68, 0.85), 0.017, "hill"),
        "s2": (X_S2_STD, (0.00, 0.16, -4.30, 1.00), 0.010, "hill"),
        "r3": (X_R3, (0.005, 0.024, -5.0, 1.0), 0.006, "flat"),
    },
    {
        "title": "通道 C$_8$",
        "nt": (X_NT, (0.00, 0.26, -8.02, 1.15), 0.012, "hill"),
        "p1": (X_P1_LATE, (0.00, 0.33, -5.08, 0.90), 0.014, "hill"),
        "s2": (X_S2_STD, (0.00, 0.24, -4.45, 1.05), 0.012, "hill"),
        "r3": (X_R3, (0.00, -0.042, -5.0, 1.0), 0.007, "flat"),
    },
    {
        "title": "通道 C$_9$",
        "nt": (X_NT, (0.00, 0.26, -7.78, 1.05), 0.013, "hill"),
        "p1": (X_P1_LATE, (0.00, 0.34, -5.02, 0.88), 0.015, "hill"),
        "s2": (X_S2_STD, (0.00, 0.28, -4.48, 1.05), 0.013, "hill"),
        "r3": (X_R3, (0.00, -0.024, -5.0, 1.0), 0.007, "flat"),
    },
    {
        "title": "反馈回路 1",
        "nt": (X_NT, (0.00, 0.42, -7.42, 1.18), 0.016, "hill"),
        "p1": (X_P1_BAR1, (0.00, 0.43, -6.50, 1.02), 0.015, "hill"),
        "s2": (X_S2_BAR, (0.00, 0.42, -5.22, 1.08), 0.015, "hill"),
        "r3": (X_R3, (0.00, 0.002, -5.0, 1.0), 0.004, "flat"),
    },
    # Row 3
    {
        "title": "通道 C$_{10}$",
        "nt": (X_NT, (0.00, 0.30, -7.92, 1.18), 0.012, "hill"),
        "p1": (X_P1_R3, (0.00, 0.33, -5.45, 1.08), 0.013, "hill"),
        "s2": (X_S2_R3, (0.00, 0.06, -4.45, 0.90), 0.007, "hill"),
        "r3": (X_R3, (0.005, 0.012, -5.0, 1.0), 0.005, "flat"),
    },
    {
        "title": "通道 C$_{11}$",
        "nt": (X_NT, (0.00, 0.098, -7.95, 1.12), 0.007, "hill"),
        "p1": (X_P1_R3, (0.00, 0.09, -4.85, 0.95), 0.007, "hill"),
        "s2": (X_S2_R3, (0.00, 0.08, -4.55, 0.95), 0.007, "hill"),
        "r3": (X_R3, (0.00, 0.004, -5.0, 1.0), 0.004, "flat"),
    },
    {
        "title": "通道 C$_{12}$",
        "nt": (X_NT, (0.00, 0.38, -7.58, 1.22), 0.018, "hill"),
        "p1": (X_P1_R3, (0.00, 0.35, -4.95, 0.92), 0.016, "hill"),
        "s2": (X_S2_R3, (0.00, 0.28, -4.62, 1.00), 0.015, "hill"),
        "r3": (X_R3, (0.005, -0.018, -5.0, 1.0), 0.006, "flat"),
    },
    {
        "title": "通道 C$_{13}$",
        "nt": (X_NT, (0.00, 0.545, -7.78, 1.18), 0.018, "hill"),
        "p1": (X_P1_R3, (0.00, 0.62, -5.08, 1.12), 0.022, "hill"),
        "s2": (X_S2_R3, (0.00, 0.44, -4.75, 1.10), 0.018, "hill"),
        "r3": (X_R3, (0.005, 0.056, -5.0, 1.0), 0.007, "flat"),
    },
    {
        "title": "反馈回路 2",
        "nt": (X_NT, (0.00, 0.475, -7.35, 1.22), 0.016, "hill"),
        "p1": (X_P1_BAR2, (0.00, 0.495, -6.92, 1.12), 0.016, "hill"),
        "s2": (X_S2_BAR, (0.00, 0.490, -5.42, 1.08), 0.016, "hill"),
        "r3": (X_R3, (0.00, 0.008, -5.0, 1.0), 0.005, "flat"),
    },
]

SERIES_KEYS = ["nt", "p1", "s2", "r3"]
SERIES_LABELS = ["基准态", "配置 P1", "配置 S2", "配置 R3"]
DRAW_ORDER = ["r3", "s2", "p1", "nt"]  # render orange underneath, blue on top


def build_figure(out_png: Path):
    rng = np.random.default_rng(20260496)
    colors = resolve_colors()
    color_map = dict(zip(SERIES_KEYS, colors))

    fig, axes = plt.subplots(3, 5, figsize=(10.38, 6.32), facecolor="#FFFFFF")
    fig.subplots_adjust(
        left=0.095,
        right=0.962,
        bottom=0.055,
        top=0.855,
        wspace=0.365,
        hspace=0.355,
    )

    for idx, (ax, spec) in enumerate(zip(axes.flat, PANELS)):
        row, col = divmod(idx, 5)
        ax.set_facecolor("#FFFFFF")

        # Dashed zero baseline
        ax.axhline(0.0, color="#000000", linewidth=0.72, linestyle=(0, (3.2, 2.5)), zorder=1)

        # Generate and plot the 4 series
        for key in DRAW_ORDER:
            x_obs, params, err_scale, mode = spec[key]
            bottom, top, log_ec50, hill = params
            c = color_map[key]

            if mode == "flat":
                t = (x_obs - (-12.0)) / 8.0
                y_true = bottom + (top - bottom) * t
                # Mild experimental fluctuation
                jitter = rng.normal(0.0, err_scale * 0.72, size=x_obs.shape)
                jitter[0] *= 0.25
                y_obs = y_true + jitter
                y_err = np.full_like(x_obs, err_scale * 0.65)
                x_dense = np.linspace(x_obs.min(), x_obs.max(), 80)
                y_dense = fit_or_eval_curve(x_obs, y_obs, x_dense, params, is_linear=True)
            else:
                y_true = hill_func(x_obs, bottom, top, log_ec50, hill)
                # Slightly larger noise in the steep/plateau region
                weight = 0.22 + 0.95 * np.clip(np.abs(y_true) / max(abs(top), 0.10), 0.0, 1.0)
                jitter = rng.normal(0.0, err_scale * 0.62, size=x_obs.shape) * weight
                jitter[0] *= 0.18
                y_obs = y_true + jitter
                y_err = err_scale * (0.28 + 0.85 * np.clip(np.abs(y_true) / max(abs(top), 0.10), 0.0, 1.0))
                x_dense = np.linspace(x_obs.min(), x_obs.max(), 120)
                y_dense = fit_or_eval_curve(x_obs, y_obs, x_dense, params, is_linear=False)

            ax.plot(x_dense, y_dense, color=c, linewidth=1.45, zorder=2 + SERIES_KEYS.index(key))
            ax.errorbar(
                x_obs,
                y_obs,
                yerr=y_err,
                fmt="o",
                color=c,
                markerfacecolor=c,
                markeredgecolor=c,
                markersize=4.6,
                markeredgewidth=0.5,
                elinewidth=0.78,
                capsize=1.8,
                capthick=0.78,
                linestyle="none",
                zorder=3 + SERIES_KEYS.index(key),
            )

        # Panel title inside top-left corner
        ax.text(
            0.075,
            0.945,
            spec["title"],
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=9.2,
            color="#000000",
        )

        # Axes limits & ticks (inward ticks, Nature style)
        ax.set_xlim(-13.0, -3.0)
        ax.set_ylim(-0.10, 0.60)
        ax.set_xticks([-12, -10, -8, -6, -4])
        ax.set_yticks([0.0, 0.2, 0.4, 0.6])
        ax.set_yticklabels(["0", "0.2", "0.4", "0.6"], fontsize=8.8, color="#000000")
        if row < 2:
            ax.set_xticklabels(["−12", "−10", "−8", "−6", "−4"], fontsize=8.8, color="#000000")
        else:
            ax.set_xticklabels([])

        ax.tick_params(
            axis="both",
            which="major",
            direction="in",
            length=3.0,
            width=0.8,
            pad=3.2,
            top=False,
            right=False,
            colors="#000000",
        )
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.8)
        ax.spines["bottom"].set_linewidth(0.8)
        ax.spines["left"].set_color("#000000")
        ax.spines["bottom"].set_color("#000000")

        # Y-axis label on leftmost column only
        if col == 0:
            ax.set_ylabel(
                "系统响应幅值\n(±Δ 净输出信号)",
                fontsize=9.2,
                color="#000000",
                labelpad=6.5,
                linespacing=1.25,
            )

    # Top panel tag 'b' matching original Nature panel placement
    fig.text(0.036, 0.892, "b", fontsize=14.0, fontweight="bold", color="#000000", va="center", ha="left")

    # Centered horizontal legend above the grid
    handles = [
        Line2D(
            [0],
            [0],
            color=color_map[k],
            marker="o",
            markersize=8.2,
            markerfacecolor=color_map[k],
            markeredgecolor=color_map[k],
            linewidth=2.1,
            label=lbl,
        )
        for k, lbl in zip(SERIES_KEYS, SERIES_LABELS)
    ]
    fig.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(0.50, 0.968),
        ncol=4,
        frameon=False,
        fontsize=9.6,
        handlelength=1.95,
        handletextpad=0.70,
        columnspacing=2.6,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    # Use full-canvas save to preserve exact 1709x988 (AR=1.730) margins and white frame
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.16, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    build_figure(out_png)


if __name__ == "__main__":
    main()
