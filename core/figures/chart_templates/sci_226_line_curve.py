import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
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


def resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = get_palette("auto")
        if len(pal) >= 3:
            return pal[0], pal[2]
        return pal[0], pal[1 % len(pal)]
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return cmap(0.18), cmap(0.82)
    return "#2D72AE", "#F25C68"


def interp_curve(t_fine, knots_t, knots_y):
    return PchipInterpolator(knots_t, knots_y)(t_fine)


def build_data():
    rng = np.random.default_rng(202604)
    t = np.arange(0.25, 15.01, 0.25)  # 6-hourly steps, 60 points
    # 12-hour alternating diurnal phase (+1 at .5, 1.0, ...; -1 at .25, .75, ...)
    cyc = np.cos(2.0 * np.pi * t / 0.5)

    # ---- Row 1: RMSE ----
    knots_t_rmse_z = np.array([0.25, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0])
    z500_rmse_base = interp_curve(
        t,
        knots_t_rmse_z,
        [27, 48, 86, 140, 210, 290, 376, 456, 524, 581, 628, 667, 697, 720, 738, 754],
    ) + 2.0 * cyc * np.exp(-t / 5.0)
    z500_rmse_ai = interp_curve(
        t,
        knots_t_rmse_z,
        [22, 41, 76, 127, 194, 272, 358, 440, 511, 571, 620, 660, 691, 715, 733, 749],
    )

    knots_t_ws = np.array([0.25, 0.5, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0])
    ws_rmse_base = interp_curve(
        t,
        knots_t_ws,
        [1.16, 1.28, 1.48, 1.90, 2.34, 2.75, 3.12, 3.43, 3.69, 3.89, 4.04, 4.15, 4.23, 4.29, 4.33, 4.36, 4.38],
    ) + 0.032 * cyc * np.exp(-t / 4.2)
    ws_rmse_ai = interp_curve(
        t,
        knots_t_ws,
        [0.68, 0.96, 1.23, 1.66, 2.11, 2.54, 2.93, 3.27, 3.56, 3.79, 3.96, 4.09, 4.18, 4.24, 4.29, 4.32, 4.34],
    ) + 0.015 * cyc * np.exp(-t / 2.2)

    knots_t_t2m = np.array([0.25, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0])
    t2m_rmse_base = interp_curve(
        t,
        knots_t_t2m,
        [0.92, 1.00, 1.13, 1.28, 1.45, 1.63, 1.81, 1.97, 2.11, 2.22, 2.31, 2.38, 2.44, 2.48, 2.52, 2.55],
    ) + 0.018 * cyc * np.exp(-t / 7.5)
    t2m_rmse_ai = interp_curve(
        t,
        knots_t_t2m,
        [0.66, 0.76, 0.91, 1.08, 1.26, 1.45, 1.64, 1.82, 1.97, 2.10, 2.21, 2.29, 2.36, 2.41, 2.45, 2.47],
    ) + 0.008 * cyc * np.exp(-t / 9.0)

    # ---- Row 2: ACC ----
    z500_acc_base = interp_curve(
        t,
        knots_t_rmse_z,
        [0.998, 0.996, 0.990, 0.978, 0.958, 0.925, 0.882, 0.830, 0.773, 0.715, 0.659, 0.606, 0.558, 0.515, 0.478, 0.445],
    )
    z500_acc_ai = interp_curve(
        t,
        knots_t_rmse_z,
        [0.999, 0.997, 0.992, 0.982, 0.965, 0.936, 0.896, 0.846, 0.789, 0.731, 0.674, 0.620, 0.571, 0.528, 0.491, 0.457],
    )

    ws_acc_base = interp_curve(
        t,
        knots_t_ws,
        [0.967, 0.959, 0.946, 0.916, 0.880, 0.830, 0.769, 0.699, 0.624, 0.552, 0.489, 0.436, 0.391, 0.354, 0.324, 0.300, 0.281],
    ) + 0.004 * cyc * (1.0 - np.exp(-t / 6.0))
    ws_acc_ai = interp_curve(
        t,
        knots_t_ws,
        [0.990, 0.978, 0.961, 0.933, 0.900, 0.855, 0.798, 0.730, 0.656, 0.583, 0.517, 0.460, 0.413, 0.374, 0.342, 0.317, 0.296],
    ) + 0.003 * cyc * (1.0 - np.exp(-t / 7.0))

    t2m_acc_base = interp_curve(
        t,
        knots_t_t2m,
        [0.957, 0.948, 0.937, 0.923, 0.905, 0.882, 0.853, 0.821, 0.789, 0.758, 0.731, 0.708, 0.690, 0.676, 0.666, 0.658],
    ) + (0.0018 + 0.0052 * (t / 15.0) ** 1.3) * cyc
    t2m_acc_ai = interp_curve(
        t,
        knots_t_t2m,
        [0.985, 0.976, 0.965, 0.951, 0.932, 0.909, 0.881, 0.849, 0.816, 0.785, 0.757, 0.734, 0.715, 0.701, 0.690, 0.682],
    ) + (0.0016 + 0.0062 * (t / 15.0) ** 1.3) * cyc

    # ---- Row 3: MBE ----
    knots_t_mbe = np.array([0.25, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0])
    z500_mbe_base = interp_curve(
        t,
        knots_t_mbe,
        [-9.2, -8.1, -6.7, -5.6, -5.1, -5.0, -5.3, -6.1, -6.7, -7.1, -7.4, -7.7, -7.9, -8.1, -8.3, -8.5, -8.7, -8.8, -9.0],
    ) + 1.45 * cyc
    z500_mbe_ai = interp_curve(
        t,
        knots_t_mbe,
        [5.8, 9.2, 13.8, 17.5, 19.8, 22.0, 23.8, 24.8, 26.0, 26.3, 26.5, 26.1, 26.6, 26.8, 27.6, 27.9, 28.8, 29.6, 30.2],
    ) + rng.normal(0.0, 0.55, size=len(t))

    knots_t_wsm = np.array([0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.25, 2.5, 2.75, 3.0, 3.5, 4.0, 4.5, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0])
    ws_mbe_base = interp_curve(
        t,
        knots_t_wsm,
        [-0.168, -0.130, -0.106, -0.090, -0.075, -0.066, -0.064, -0.056, -0.050, -0.044, -0.040, -0.038, -0.034, -0.028, -0.023, -0.017, -0.008, 0.000, 0.003, 0.003, 0.004, 0.004, 0.003, 0.002, 0.000, -0.001],
    ) + 0.0032 * cyc * np.clip((t - 5.0) / 3.0, 0.3, 1.0)
    ws_mbe_ai = interp_curve(
        t,
        knots_t_wsm,
        [0.001, 0.018, 0.032, 0.040, 0.038, 0.045, 0.040, 0.037, 0.026, 0.015, 0.002, 0.008, 0.008, 0.015, 0.006, 0.008, 0.023, 0.028, 0.041, 0.034, 0.032, 0.044, 0.056, 0.062, 0.072, 0.084],
    ) + rng.normal(0.0, 0.0022, size=len(t))
    ws_mbe_ai[0] = 0.001

    t2m_mbe_base = interp_curve(
        t,
        knots_t_mbe,
        [0.080, 0.098, 0.118, 0.130, 0.141, 0.149, 0.155, 0.165, 0.172, 0.178, 0.183, 0.186, 0.189, 0.191, 0.192, 0.193, 0.194, 0.194, 0.194],
    ) + 0.009 * cyc
    t2m_mbe_ai = interp_curve(
        t,
        knots_t_mbe,
        [0.010, 0.017, 0.029, 0.036, 0.042, 0.049, 0.054, 0.062, 0.068, 0.074, 0.080, 0.086, 0.090, 0.095, 0.100, 0.106, 0.111, 0.116, 0.121],
    ) + 0.0038 * cyc + rng.normal(0.0, 0.0025, size=len(t))
    t2m_mbe_ai[0] = 0.010

    panels = [
        # Row 0: RMSE
        [
            {"title": r"位势高度 Z500 ($\mathrm{m^2\,s^{-2}}$)", "base": z500_rmse_base, "ai": z500_rmse_ai, "yticks": [0, 200, 400, 600], "ylim": (-15, 795), "zero": False},
            {"title": "风速 WS850 (m/s)", "base": ws_rmse_base, "ai": ws_rmse_ai, "yticks": [1, 2, 3, 4], "ylim": (0.48, 4.66), "zero": False},
            {"title": "近地温度 T2M (K)", "base": t2m_rmse_base, "ai": t2m_rmse_ai, "yticks": [1.0, 1.5, 2.0, 2.5], "ylim": (0.56, 2.68), "zero": False},
        ],
        # Row 1: ACC
        [
            {"title": "位势高度 Z500", "base": z500_acc_base, "ai": z500_acc_ai, "yticks": [0.45, 0.60, 0.75, 0.90], "ylim": (0.42, 1.032), "zero": False},
            {"title": "风速 WS850", "base": ws_acc_base, "ai": ws_acc_ai, "yticks": [0.4, 0.6, 0.8, 1.0], "ylim": (0.24, 1.03), "zero": False},
            {"title": "近地温度 T2M", "base": t2m_acc_base, "ai": t2m_acc_ai, "yticks": [0.72, 0.80, 0.88, 0.96], "ylim": (0.635, 1.005), "zero": False},
        ],
        # Row 2: MBE
        [
            {"title": r"位势高度 Z500 ($\mathrm{m^2\,s^{-2}}$)", "base": z500_mbe_base, "ai": z500_mbe_ai, "yticks": [-30, -15, 0, 15, 30], "ylim": (-33, 35), "zero": True},
            {"title": "风速 WS850 (m/s)", "base": ws_mbe_base, "ai": ws_mbe_ai, "yticks": [-0.16, -0.08, 0.00, 0.08, 0.16], "ylim": (-0.172, 0.172), "zero": True},
            {"title": "近地温度 T2M (K)", "base": t2m_mbe_base, "ai": t2m_mbe_ai, "yticks": [-0.2, -0.1, 0.0, 0.1, 0.2], "ylim": (-0.215, 0.228), "zero": True},
        ],
    ]
    row_labels = ["均方根误差 (RMSE)", "异常相关系数 (ACC)", "平均偏差误差 (MBE)"]
    return t, panels, row_labels


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_base, c_ai = resolve_colors()
    t, panels, row_labels = build_data()

    fig, axes = plt.subplots(3, 3, figsize=(9.5, 7.0), dpi=240)
    xticks = [1, 3, 5, 7, 9, 11, 13, 15]

    for r in range(3):
        for c in range(3):
            ax = axes[r, c]
            spec = panels[r][c]

            if spec["zero"]:
                ax.axhline(0.0, color="#222222", linestyle="--", linewidth=0.8, zorder=1)

            ax.plot(t, spec["base"], color=c_base, linewidth=1.05, zorder=2)
            ms = 1.65 if r < 2 else 1.15
            if r == 2 and c == 2:
                ms = 1.6
            ax.plot(
                t,
                spec["ai"],
                color=c_ai,
                linewidth=0.95,
                marker="o",
                markersize=ms,
                markerfacecolor=c_ai,
                markeredgecolor=c_ai,
                markeredgewidth=0.0,
                zorder=3,
            )

            ax.set_title(spec["title"], fontsize=10.0, pad=5.0, color="#111111")
            ax.set_xlim(-0.35, 15.65)
            ax.set_xticks(xticks)
            ax.set_xticklabels([str(x) for x in xticks], fontsize=8.6, color="#111111")
            ax.set_ylim(*spec["ylim"])
            ax.set_yticks(spec["yticks"])
            ax.tick_params(axis="both", direction="out", length=2.8, width=0.72, labelsize=8.6, colors="#111111", pad=2.5)

            for spine in ax.spines.values():
                spine.set_linewidth(0.75)
                spine.set_color("#222222")

            if c == 0:
                ax.set_ylabel(row_labels[r], fontsize=10.2, labelpad=6.0, color="#111111")
            if r == 2:
                ax.set_xlabel("预报时效 (天)", fontsize=10.0, labelpad=4.5, color="#111111")

    handles = [
        Line2D([0], [0], color=c_base, linewidth=1.25, label="传统集合预报 (ECMWF-ENS)"),
        Line2D([0], [0], color=c_ai, linewidth=1.25, label="智能集合预报 (FuXi-ENS)"),
    ]
    fig.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.515, 0.008),
        ncol=2,
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#D2D2D2",
        framealpha=1.0,
        fontsize=9.6,
        handlelength=2.1,
        handletextpad=0.65,
        columnspacing=2.2,
        borderpad=0.45,
    )

    fig.subplots_adjust(left=0.085, right=0.985, top=0.945, bottom=0.125, wspace=0.22, hspace=0.335)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)
    print(f"Saved: {out_png}")


if __name__ == "__main__":
    main()
