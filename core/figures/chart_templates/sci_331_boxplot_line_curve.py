"""1:1 replication of dual-axis boxplot with beeswarm points and expansion-rate curve (d00331)."""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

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
    """Default exact reference colors; recolor cleanly when theme env hooks are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        while len(pal) < 4:
            pal.extend(pal)
        return {
            "rate": pal[0],
            "box": pal[1],
            "curve": pal[2],
            "point": pal[3],
            "edge": "#1F1F1F",
            "grid": "#ECECEC",
            "box_alpha": 0.85,
        }
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return {
            "rate": cmap(0.85),
            "box": cmap(0.35),
            "curve": cmap(0.12),
            "point": cmap(0.18),
            "edge": "#1F1F1F",
            "grid": "#ECECEC",
            "box_alpha": 0.85,
        }
    return {
        "rate": "#CB0B49",
        "box": "#B1B2B4",
        "curve": "#1A1A1A",
        "point": "#1A1A1A",
        "edge": "#1A1A1A",
        "grid": "#EFEFEF",
        "box_alpha": 1.0,
    }


def _beeswarm_offsets(values, x_center, dx_step=0.68, dy_tol=0.145, max_offset=3.4):
    """Pure-NumPy symmetric beeswarm horizontal placement avoiding marker collisions."""
    values = np.asarray(values, dtype=float)
    order = np.argsort(values)
    xs = np.empty_like(values)
    placed_x = []
    placed_y = []

    for idx in order:
        y = values[idx]
        # Candidate horizontal offsets symmetrically around 0
        chosen_x = 0.0
        for step in range(0, 12):
            candidates = [0.0] if step == 0 else [step * dx_step, -step * dx_step]
            found = False
            for off in candidates:
                if abs(off) > max_offset:
                    continue
                ok = True
                for px, py in zip(placed_x, placed_y):
                    if ((off - px) / dx_step) ** 2 + ((y - py) / dy_tol) ** 2 < 0.92:
                        ok = False
                        break
                if ok:
                    chosen_x = off
                    found = True
                    break
            if found:
                break
        placed_x.append(chosen_x)
        placed_y.append(y)
        xs[idx] = x_center + chosen_x
    return xs


def _build_datasets():
    """Deterministic representative samples matching the 7 time-point distributions."""
    times = np.array([48, 60, 72, 84, 96, 108, 120], dtype=float)
    samples = [
        # t=48: range ~5.50-7.25, median ~6.38, Q1 ~5.95, Q3 ~6.90
        np.array([
            5.50, 5.56, 5.68, 5.80, 5.91, 5.98, 6.08, 6.26, 6.34,
            6.40, 6.46, 6.62, 6.80, 6.88, 6.94, 7.02, 7.12, 7.25,
        ]),
        # t=60: range ~6.32-8.28, median ~7.42, Q1 ~7.18, Q3 ~7.78
        np.array([
            6.32, 6.64, 6.72, 6.82, 7.15, 7.18, 7.24, 7.30, 7.36, 7.38,
            7.42, 7.46, 7.52, 7.62, 7.70, 7.76, 7.82, 7.90, 7.96, 8.04, 8.28,
        ]),
        # t=72: lower cluster ~7.82-8.35, dense upper cluster ~8.85-9.48
        np.array([
            7.82, 7.90, 7.96, 8.02, 8.08, 8.12, 8.18, 8.24, 8.32, 8.66,
            8.84, 8.95, 9.02, 9.08, 9.10, 9.14, 9.16, 9.20, 9.24, 9.26,
            9.30, 9.34, 9.38, 9.40, 9.43, 9.46, 9.48,
        ]),
        # t=84: outliers at ~8.28, 8.50; main ~8.88-10.88, median ~9.78
        np.array([
            8.28, 8.50, 8.88, 9.12, 9.52, 9.60, 9.64, 9.68, 9.70, 9.72,
            9.76, 9.78, 9.80, 9.84, 9.88, 9.94, 10.02, 10.08, 10.14,
            10.22, 10.30, 10.42, 10.56, 10.68, 10.88,
        ]),
        # t=96: outlier ~9.50; main ~9.92-11.50, median ~10.60
        np.array([
            9.50, 9.92, 10.05, 10.12, 10.28, 10.40, 10.44, 10.48, 10.52,
            10.56, 10.60, 10.62, 10.66, 10.72, 10.78, 10.84, 10.90,
            11.02, 11.18, 11.24, 11.42, 11.50,
        ]),
        # t=108: range ~10.62-11.98, median ~11.18
        np.array([
            10.62, 10.80, 10.92, 10.96, 11.00, 11.04, 11.08, 11.10, 11.14,
            11.16, 11.18, 11.20, 11.22, 11.26, 11.30, 11.34, 11.38, 11.42,
            11.46, 11.52, 11.58, 11.66, 11.74, 11.82, 11.90, 11.98,
        ]),
        # t=120: range ~10.82-12.08, median ~11.65
        np.array([
            10.82, 11.02, 11.08, 11.12, 11.34, 11.40, 11.46, 11.50, 11.54,
            11.58, 11.62, 11.64, 11.66, 11.68, 11.72, 11.74, 11.78, 11.80,
            11.84, 11.86, 11.88, 11.92, 11.95, 11.98, 12.02, 12.05, 12.08,
        ]),
    ]
    return times, samples


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    times, samples = _build_datasets()

    # Exact Gompertz growth trajectory and its analytical derivative (expansion rate)
    t0 = 40.0
    alpha0 = 0.1430
    k = 0.01565
    lnA_inf = 5.15 + alpha0 / k
    t_dense = np.linspace(40.0, 128.0, 500)
    alpha_curve = alpha0 * np.exp(-k * (t_dense - t0))
    lnA_curve = lnA_inf - (alpha0 / k) * np.exp(-k * (t_dense - t0))

    # Figure sized to match reference aspect ratio (1816 x 1093, ar = 1.6615)
    fig = plt.figure(figsize=(8.64, 5.20), facecolor="#FFFFFF")
    ax = fig.add_axes([0.175, 0.195, 0.628, 0.715], facecolor="#FFFFFF")
    ax_r = ax.twinx()

    # Panel label 'M' at top-left matching reference placement
    fig.text(
        0.048,
        0.916,
        "M",
        fontsize=19,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
        fontfamily="DejaVu Sans",
    )

    # Background faint grid matching reference spacing
    ax.set_axisbelow(True)
    ax.xaxis.set_minor_locator(mticker.MultipleLocator(6))
    ax.yaxis.set_minor_locator(mticker.MultipleLocator(0.5))
    ax.grid(True, which="major", axis="both", color=colors["grid"], linewidth=0.75, zorder=0)
    ax.grid(True, which="minor", axis="both", color=colors["grid"], linewidth=0.60, zorder=0)

    # Boxplots (whiskers exclude outliers shown in overlay)
    bp = ax.boxplot(
        samples,
        positions=times,
        widths=7.6,
        patch_artist=True,
        showfliers=False,
        whis=1.5,
        zorder=2,
        boxprops=dict(
            facecolor=colors["box"],
            edgecolor=colors["edge"],
            linewidth=1.25,
            alpha=colors["box_alpha"],
        ),
        medianprops=dict(color=colors["edge"], linewidth=1.25),
        whiskerprops=dict(color=colors["edge"], linewidth=1.15),
        capprops=dict(color=colors["edge"], linewidth=1.15),
    )
    # Shorten cap horizontal width slightly to match reference proportion
    for cap in bp["caps"]:
        xd = cap.get_xdata()
        mid = 0.5 * (xd[0] + xd[1])
        half = 0.38 * (xd[1] - xd[0])
        cap.set_xdata([mid - half, mid + half])

    # Beeswarm individual sample points
    for t_val, vals in zip(times, samples):
        xs = _beeswarm_offsets(vals, t_val, dx_step=0.68, dy_tol=0.14, max_offset=3.2)
        ax.scatter(
            xs,
            vals,
            s=11.5,
            color=colors["point"],
            edgecolors="none",
            zorder=4,
        )

    # Fitted ln(A) curve on left axis
    ax.plot(t_dense, lnA_curve, color=colors["curve"], linewidth=1.45, zorder=3)

    # Expansion rate alpha(t) curve on right axis
    ax_r.plot(t_dense, alpha_curve, color=colors["rate"], linewidth=1.55, zorder=3)

    # Axis limits & ticks
    ax.set_xlim(40.0, 128.0)
    ax.set_ylim(5.0, 12.6)
    ax.set_xticks(times)
    ax.set_xticklabels([f"{int(t)}" for t in times], fontsize=14, color="#1A1A1A")
    ax.set_yticks([5, 8, 11])
    ax.set_yticklabels(["5", "8", "11"], fontsize=14, color="#1A1A1A")
    ax.tick_params(axis="both", which="major", direction="out", length=5.5, width=1.1, pad=7, colors="#1A1A1A")
    ax.tick_params(axis="both", which="minor", length=0)

    ax_r.set_ylim(0.0, 0.15)
    ax_r.set_yticks([0.00, 0.06, 0.12])
    ax_r.set_yticklabels(["0.00", "0.06", "0.12"], fontsize=14, color=colors["rate"])
    ax_r.yaxis.set_minor_locator(mticker.MultipleLocator(0.01))
    ax_r.tick_params(
        axis="y",
        which="major",
        direction="out",
        length=5.5,
        width=1.15,
        pad=7,
        colors=colors["rate"],
    )
    ax_r.tick_params(
        axis="y",
        which="minor",
        direction="out",
        length=3.0,
        width=0.9,
        colors=colors["rate"],
    )

    # Spines styling (left/top/bottom dark, right crimson)
    ax.spines["top"].set_color(colors["edge"])
    ax.spines["bottom"].set_color(colors["edge"])
    ax.spines["left"].set_color(colors["edge"])
    ax.spines["right"].set_visible(False)
    for sp in ("top", "bottom", "left"):
        ax.spines[sp].set_linewidth(1.15)

    ax_r.spines["top"].set_visible(False)
    ax_r.spines["bottom"].set_visible(False)
    ax_r.spines["left"].set_visible(False)
    ax_r.spines["right"].set_color(colors["rate"])
    ax_r.spines["right"].set_linewidth(1.25)

    # Localized & domain-neutral axis labels (balanced 2-line matching reference)
    ax.set_xlabel(r"演化时间，$t\ [\mathrm{h}]$", fontsize=15.0, color="#1A1A1A", labelpad=11)
    ax.set_ylabel(
        "特征区域面积\n" + r"自然对数，$\log_e A$",
        fontsize=14.5,
        color="#1A1A1A",
        labelpad=13,
        linespacing=1.32,
    )
    ax_r.set_ylabel(
        "归一化面积\n" + r"扩张速率，$\alpha$",
        fontsize=14.5,
        color=colors["rate"],
        labelpad=13,
        linespacing=1.32,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.16, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
