# -*- coding: utf-8 -*-
"""1:1 replication of d00371 (Nat Phys: log-log scaling collapse scatter with inset)."""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedFormatter, FixedLocator, LogLocator, NullFormatter
import numpy as np
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return (main_colors, inset_colors) respecting env theme overrides."""
    default_main = [
        "#0000FF",  # 0.01 T - blue
        "#008000",  # 0.05 T - green
        "#800080",  # 0.1 T  - purple
        "#F50000",  # 0.2 T  - red
        "#FF7F00",  # 0.5 T  - orange
    ]
    default_inset = [
        "#5E81B5",  # 0.1 K  - steel blue
        "#E19C24",  # 0.5 K  - amber
        "#8FB032",  # 1.5 K  - olive green
        "#EB6235",  # 3 K    - vermilion
        "#8778B3",  # 10 K   - muted purple
    ]
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 10:
            if cmap_name:
                cm = plt.get_cmap(cmap_name)
                extra = [matplotlib.colors.to_hex(cm(v)) for v in np.linspace(0.15, 0.88, 5)]
            else:
                extra = list(reversed(pal[:5]))
            main_c = [pal[i % len(pal)] for i in range(5)]
            inset_c = [extra[i % len(extra)] for i in range(5)]
        else:
            main_c = pal[:5]
            inset_c = pal[5:10]
        return main_c, inset_c
    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        main_c = [matplotlib.colors.to_hex(cm(v)) for v in np.linspace(0.10, 0.90, 5)]
        inset_c = [matplotlib.colors.to_hex(cm(v)) for v in np.linspace(0.18, 0.82, 5)]
        return main_c, inset_c
    return default_main, default_inset


def _generate_main_data(rng: np.random.Generator):
    """Synthesize realistic multi-field log-log scaling collapse scatter data."""
    # Empirical master curve in log10 space matching the reference envelope
    ax_x = np.log10(
        np.array(
            [
                0.0033,
                0.0052,
                0.0080,
                0.0115,
                0.018,
                0.030,
                0.050,
                0.080,
                0.10,
                0.16,
                0.26,
                0.42,
                0.68,
                1.00,
            ]
        )
    )
    ax_y = np.log10(
        np.array(
            [
                0.76e-4,
                0.92e-4,
                0.94e-4,
                0.78e-4,
                0.50e-4,
                0.29e-4,
                0.145e-4,
                0.078e-4,
                0.058e-4,
                0.030e-4,
                0.0148e-4,
                0.0074e-4,
                0.0035e-4,
                0.0019e-4,
            ]
        )
    )
    master = PchipInterpolator(ax_x, ax_y)

    # (label, x_min, x_max, n_pts, marker_size, tail_shift, noise_lo, noise_hi, zorder)
    specs = [
        ("0.01 T", 0.014, 1.00, 72, 27, +0.16, 0.055, 0.075, 2),
        ("0.05 T", 0.0078, 0.99, 86, 23, +0.09, 0.068, 0.068, 3),
        ("0.1 T", 0.0095, 1.00, 78, 24, +0.02, 0.065, 0.062, 4),
        ("0.2 T", 0.0080, 1.00, 92, 14, -0.07, 0.060, 0.095, 5),
        ("0.5 T", 0.0033, 1.00, 108, 15, -0.10, 0.036, 0.045, 6),
    ]

    datasets = []
    for label, xmin, xmax, n_pts, msize, tail_shift, n_lo, n_hi, zord in specs:
        u = np.linspace(0.0, 1.0, n_pts)
        # Slightly denser sampling at intermediate and high x like real T-scans
        jitter = rng.uniform(-0.006, 0.006, size=n_pts)
        u_jit = np.clip(u + jitter, 0.0, 1.0)
        logx = np.log10(xmin) + u_jit * (np.log10(xmax) - np.log10(xmin))
        x = 10.0**logx

        logy_base = master(logx)
        # Slight systematic field fanning in the high-x tail
        fan = tail_shift * np.clip((logx - np.log10(0.09)) / (0.0 - np.log10(0.09)), 0.0, 1.0)
        # Noise envelope: slightly wider at low x and high x, tightest near x ~ 0.1
        w_lo = np.clip((np.log10(0.07) - logx) / 1.2, 0.0, 1.0)
        w_hi = np.clip((logx - np.log10(0.15)) / 0.85, 0.0, 1.0)
        sigma = 0.036 + w_lo * n_lo + w_hi * n_hi
        logy = logy_base + fan + rng.normal(0.0, sigma, size=n_pts)

        # Keep points in physically visible range with occasional edge points
        y = 10.0**logy
        datasets.append((label, x, y, msize, zord))

    return datasets


def _inset_curve(u: np.ndarray) -> np.ndarray:
    """Smooth phenomenological scaling curve S * T^alpha vs hbar*omega / (k_B * T)."""
    roll = 1.0 - 0.16 * np.exp(-u / 0.045)
    return 4.95 * roll / (1.0 + (u / 0.36) ** 1.02) ** 0.72


def _generate_inset_data(rng: np.random.Generator):
    """Synthesize dynamic scaling inset error-bar data for 5 temperatures."""
    # Exact visual ordering matches reference legend: 0.1 K, 0.5 K, 1.5 K, 3 K, 10 K
    specs = [
        # (label, x_vals, y_vals, yerr_log10_half)
        (
            "0.1 K",
            np.array([2.6, 3.3, 4.1, 5.1, 6.2, 7.6, 9.8]),
            np.array([0.85, 0.72, 0.65, 0.92, 0.61, 0.39, 0.56]),
            np.array([0.14, 0.13, 0.14, 0.13, 0.16, 0.22, 0.19]),
        ),
        (
            "0.5 K",
            np.array([0.64, 0.81, 1.04, 1.28, 1.55, 1.85, 2.10, 2.48]),
            np.array([2.05, 1.98, 1.38, 1.62, 1.08, 1.00, 0.82, 1.18]),
            np.array([0.14, 0.12, 0.13, 0.12, 0.14, 0.15, 0.16, 0.14]),
        ),
        (
            "1.5 K",
            np.array([0.18, 0.23, 0.29, 0.36, 0.44, 0.54, 0.65]),
            np.array([5.8, 5.4, 4.2, 3.0, 2.4, 1.75, 1.18]),
            np.array([0.16, 0.15, 0.14, 0.15, 0.15, 0.17, 0.21]),
        ),
        (
            "3 K",
            np.array([0.064, 0.081, 0.102, 0.132, 0.175, 0.225, 0.275, 0.315, 0.355]),
            np.array([13.2, 10.6, 7.6, 2.4, 2.8, 3.6, 2.1, 2.3, 2.0]),
            np.array([0.15, 0.22, 0.19, 0.24, 0.21, 0.18, 0.22, 0.19, 0.20]),
        ),
        (
            "10 K",
            np.array([0.042, 0.052, 0.062, 0.072, 0.080, 0.088, 0.098, 0.108]),
            np.array([4.3, 7.2, 3.9, 5.1, 1.85, 1.38, 7.7, 4.4]),
            np.array([0.23, 0.20, 0.24, 0.22, 0.31, 0.38, 0.18, 0.22]),
        ),
    ]
    out = []
    for label, xv, yv, err_dex in specs:
        # Tiny deterministic jitter so points feel organic while preserving structure
        xj = xv * (1.0 + rng.uniform(-0.015, 0.015, size=len(xv)))
        yj = yv * (10.0 ** rng.normal(0.0, 0.012, size=len(yv)))
        y_lo = yj - yj * (10.0 ** (-err_dex))
        y_hi = yj * (10.0 ** err_dex) - yj
        # Clamp very large downward error bar cleanly near bottom boundary
        y_lo = np.minimum(y_lo, yj - 0.25)
        y_hi = np.minimum(y_hi, 21.5 - yj)
        out.append((label, xj, yj, np.vstack([np.maximum(y_lo, 0.01), np.maximum(y_hi, 0.01)])))
    return out


def build_figure(out_png: Path):
    rng = np.random.default_rng(202505)
    main_colors, inset_colors = _resolve_colors()
    main_data = _generate_main_data(rng)
    inset_data = _generate_inset_data(rng)

    fig = plt.figure(figsize=(6.2, 5.02), facecolor="#FFFFFF")
    ax = fig.add_axes([0.165, 0.145, 0.790, 0.785])
    ax.set_facecolor("#FFFFFF")

    # Outer scatter collapse (draw larger lower fields underneath, finer high fields on top)
    for (label, x, y, msize, zord), color in zip(main_data, main_colors):
        ax.scatter(
            x,
            y,
            s=msize,
            color=color,
            edgecolors="none",
            linewidths=0.0,
            alpha=0.97,
            label=label,
            zorder=zord,
        )

    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(0.0030, 1.0)
    ax.set_ylim(1.0e-7, 2.0e-4)

    # Exact ticks and formatting
    ax.xaxis.set_major_locator(FixedLocator([0.01, 0.1, 1.0]))
    ax.xaxis.set_major_formatter(FixedFormatter(["0.01", "0.1", "1"]))
    ax.xaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12))
    ax.xaxis.set_minor_formatter(NullFormatter())

    ax.yaxis.set_major_locator(FixedLocator([1e-7, 1e-6, 1e-5, 1e-4]))
    ax.yaxis.set_major_formatter(
        FixedFormatter([r"$10^{-7}$", r"$10^{-6}$", r"$10^{-5}$", r"$10^{-4}$"])
    )
    ax.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12))
    ax.yaxis.set_minor_formatter(NullFormatter())

    ax.tick_params(
        axis="both",
        which="major",
        direction="in",
        length=5.5,
        width=0.85,
        top=False,
        right=False,
        labelsize=10.5,
        pad=5,
    )
    ax.tick_params(
        axis="both",
        which="minor",
        direction="in",
        length=3.0,
        width=0.7,
        top=False,
        right=False,
    )

    for spine in ax.spines.values():
        spine.set_linewidth(0.85)
        spine.set_color("#1A1A1A")

    # Axis labels (Chinese academic terminology + crisp math notation)
    ax.set_xlabel(
        r"标度变量 $T/H^{0.35}$ ($\mathrm{K\,m^{0.35}\,A^{-0.35}}$)",
        fontsize=12.0,
        labelpad=6,
    )
    ax.set_ylabel(
        r"响应导数 $-\partial(M/H)/\partial T \cdot H^{0.50}$ ($\mathrm{m^{2.50}\,A^{0.50}\,mol^{-1}\,K^{-1}}$)",
        fontsize=11.0,
        labelpad=5,
    )

    # Panel index label 'c' at top-left outside axes
    fig.text(0.042, 0.946, "c", fontsize=17, fontweight="bold", ha="left", va="top", color="#000000")

    # Main legend on the upper-right inside main axes
    leg_main = ax.legend(
        title=r"外场 $B \perp c$",
        loc="upper right",
        bbox_to_anchor=(0.945, 0.942),
        frameon=False,
        handletextpad=0.35,
        labelspacing=0.68,
        markerscale=1.18,
        fontsize=10.2,
    )
    leg_main.get_title().set_fontsize(11.0)
    leg_main._legend_box.align = "center"

    # Inset axes positioned in lower-left open region
    ax_in = ax.inset_axes([0.028, 0.052, 0.472, 0.468])
    ax_in.set_facecolor("#FFFFFF")

    # Dashed master scaling curve inside inset
    u_curve = np.logspace(np.log10(0.042), np.log10(11.5), 220)
    y_curve = _inset_curve(u_curve)
    ax_in.plot(u_curve, y_curve, color="#111111", linestyle="--", linewidth=1.25, zorder=2)

    # Error-bar points for each temperature
    handles_in = []
    labels_in = []
    for (label, xj, yj, yerr), color in zip(inset_data, inset_colors):
        eb = ax_in.errorbar(
            xj,
            yj,
            yerr=yerr,
            fmt="o",
            color=color,
            ecolor=color,
            elinewidth=1.05,
            capsize=2.0,
            capthick=1.0,
            markersize=5.0,
            markeredgecolor=color,
            markeredgewidth=0.6,
            alpha=0.95,
            zorder=4,
        )
        # Proxy handle for clean dot-only legend
        h = matplotlib.lines.Line2D(
            [],
            [],
            marker="o",
            linestyle="none",
            color=color,
            markeredgecolor=color,
            markersize=5.6,
            label=label,
        )
        handles_in.append(h)
        labels_in.append(label)

    ax_in.set_xscale("log")
    ax_in.set_yscale("log")
    ax_in.set_xlim(0.022, 22.0)
    ax_in.set_ylim(0.25, 22.0)

    ax_in.xaxis.set_ticks_position("both")
    ax_in.xaxis.set_label_position("top")
    ax_in.xaxis.set_major_locator(FixedLocator([0.1, 1.0, 10.0]))
    ax_in.xaxis.set_major_formatter(FixedFormatter(["0.1", "1", "10"]))
    ax_in.xaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12))
    ax_in.xaxis.set_minor_formatter(NullFormatter())

    ax_in.yaxis.set_ticks_position("both")
    ax_in.yaxis.set_label_position("right")
    ax_in.yaxis.set_major_locator(FixedLocator([1.0, 10.0]))
    ax_in.yaxis.set_major_formatter(FixedFormatter(["1", "10"]))
    ax_in.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12))
    ax_in.yaxis.set_minor_formatter(NullFormatter())

    ax_in.tick_params(
        axis="x",
        which="major",
        direction="in",
        top=True,
        bottom=True,
        labeltop=True,
        labelbottom=False,
        length=4.5,
        width=0.75,
        labelsize=9.8,
        pad=3.5,
    )
    ax_in.tick_params(
        axis="x",
        which="minor",
        direction="in",
        top=True,
        bottom=True,
        length=2.4,
        width=0.6,
    )
    ax_in.tick_params(
        axis="y",
        which="major",
        direction="in",
        right=True,
        left=True,
        labelright=True,
        labelleft=False,
        length=4.5,
        width=0.75,
        labelsize=9.8,
        pad=3.5,
    )
    ax_in.tick_params(
        axis="y",
        which="minor",
        direction="in",
        right=True,
        left=True,
        length=2.4,
        width=0.6,
    )

    for spine in ax_in.spines.values():
        spine.set_linewidth(0.75)
        spine.set_color("#1A1A1A")

    ax_in.set_xlabel(r"标度比 $\hbar\omega / k_{\mathrm{B}} T$", fontsize=11.0, labelpad=6)
    ax_in.set_ylabel(
        r"动态谱 $S \times T^{\alpha}$ (任意单位)",
        fontsize=10.5,
        rotation=270,
        labelpad=16,
        va="bottom",
    )

    # 2-column inset legend matching reference: left col (0.1 K, 0.5 K), right col (1.5 K, 3 K, 10 K)
    leg_in_r = ax_in.legend(
        handles=handles_in[2:],
        labels=labels_in[2:],
        loc="upper left",
        bbox_to_anchor=(0.665, 0.96),
        frameon=False,
        handletextpad=0.20,
        columnspacing=0.6,
        labelspacing=0.62,
        markerscale=0.92,
        fontsize=8.8,
    )
    leg_in_l = ax_in.legend(
        handles=handles_in[:2],
        labels=labels_in[:2],
        loc="upper left",
        bbox_to_anchor=(0.405, 0.96),
        frameon=False,
        handletextpad=0.20,
        columnspacing=0.6,
        labelspacing=0.62,
        markerscale=0.92,
        fontsize=8.8,
    )
    ax_in.add_artist(leg_in_r)
    _ = leg_in_l

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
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
