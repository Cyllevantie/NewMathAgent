import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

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


# Domain-desensitized neutral group identifiers matching visual rhythm of reference
LABELS = [
    "G6",
    "G26",
    "G15",
    "G25",
    "G11",
    "G18",
    "SG1",
    "G4",
    "G13",
    "G31",
    "SG2",
    "G20",
    "G24",
    "G10d",
    "G16",
    "G10bc",
    "G22",
    "G12",
    "G21",
    "对照组",
    "G17",
    "G9",
    "G10ad",
    "G10a",
]

# Exact per-group hex colors sampled from reference horizontal mean bars
ORIG_COLORS = [
    "#1F78B3",  # G6
    "#67BD68",  # G26
    "#D4DE33",  # G15
    "#FAB263",  # G25
    "#F47E20",  # G11
    "#BB80B6",  # G18
    "#6E6E6E",  # SG1
    "#A5CDE1",  # G4
    "#6B3E97",  # G13
    "#F8CCE0",  # G31
    "#325133",  # SG2
    "#F5EB31",  # G20
    "#80B1D2",  # G24
    "#FCBE6E",  # G10d
    "#B05A28",  # G16
    "#349F48",  # G10bc
    "#F37F73",  # G22
    "#C9B2D5",  # G12
    "#8DD0C5",  # G21
    "#111111",  # 对照组
    "#BDB9D9",  # G17
    "#B3D789",  # G9
    "#F59898",  # G10ad
    "#E11F26",  # G10a
]

# Exact target means measured from horizontal bars in reference image
TOP_MEANS = np.array([
    4.34, 4.40, 4.76, 4.76, 4.94, 4.94, 5.06, 5.24,
    5.30, 5.30, 5.36, 5.36, 5.60, 5.66, 5.78, 5.96,
    6.08, 6.39, 6.45, 6.42, 6.57, 7.23, 7.35, 7.53,
])

BOT_MEANS = np.array([
    0.553, 0.475, 0.438, 0.457, 0.521, 0.429, 0.502, 0.525,
    0.475, 0.402, 0.521, 0.489, 0.429, 0.420, 0.356, 0.507,
    0.438, 0.434, 0.402, 0.377, 0.379, 0.365, 0.438, 0.470,
])

CTRL_IDX = 19
TOP_SIG_IDX = [0, 1]
BOT_SIG_IDX = [0, 4, 6, 7, 10, 15]

# Hand-captured outlier values per column for close 1:1 distributional match
TOP_OUTLIERS = {
    0: [8.0, 7.2],
    1: [7.6, 6.8],
    2: [7.8],
    3: [15.65, 7.2],
    4: [7.9, 7.6],
    5: [8.3],
    6: [8.8],
    7: [10.0, 7.7],
    8: [11.2, 8.6],
    9: [9.7, 8.6],
    10: [13.55, 13.45, 8.1],
    11: [13.50],  # Annotated single session point
    12: [13.2, 10.3],
    13: [13.0, 8.8],
    14: [12.0, 11.2, 10.0, 8.6],
    15: [11.2, 10.6, 8.2],
    16: [12.4, 8.9, 8.8],
    17: [12.0, 9.8],
    18: [9.2, 9.0],
    19: [14.55, 13.0, 12.6, 12.0, 11.1, 10.9, 10.8, 10.2, 10.0, 9.8, 9.6, 9.1],
    20: [11.3, 8.7],
    21: [12.1, 9.6, 9.0],
    22: [11.9, 11.0, 10.2],
    23: [11.1, 10.3, 9.1],
}

BOT_OUTLIERS = {
    0: [0.82, 0.72],
    3: [0.87],
    4: [0.88, 0.78],
    5: [0.09],
    6: [0.16],
    8: [0.82, 0.16],
    9: [0.05, 0.10],
    10: [0.98, 0.20],
    11: [0.21],
    12: [0.00, 0.10],
    13: [0.10, 0.16],
    14: [0.00, 0.02, 0.08, 0.12, 0.15],
    15: [0.71, 0.67],
    16: [0.10, 0.17],
    17: [0.91],
    18: [0.98, 0.70, 0.13],
    19: [0.03, 0.07, 0.09, 0.12, 0.14],
    20: [0.12, 0.68],
    21: [0.01, 0.07, 0.71],
    22: [0.86, 0.16],
    23: [0.07, 0.78],
}


def resolve_colors():
    """Return original colors by default, or theme-recolored palette when env vars are set."""
    recolor_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    recolor_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor_pal or recolor_custom:
        pal = list(get_palette("auto"))
        if not pal:
            return list(ORIG_COLORS)
        colors = [pal[i % len(pal)] for i in range(len(ORIG_COLORS))]
        colors[CTRL_IDX] = pal[0]
        return colors
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [cmap(v) for v in np.linspace(0.08, 0.92, len(ORIG_COLORS))]
    return list(ORIG_COLORS)


def build_column_data(rng, n_pts, target_mean, outliers, vmin, vmax, core_std, core_shift=0.0):
    """Synthesize individual observations whose mean matches target_mean while keeping bounds."""
    n_out = len(outliers)
    n_core = max(4, n_pts - n_out)
    # Skew core slightly below mean if high outliers pull it up
    if n_out > 0:
        core_target = (target_mean * n_pts - sum(outliers)) / n_core
    else:
        core_target = target_mean
    core_target = float(np.clip(core_target, vmin + 0.06 * (vmax - vmin), vmax - 0.06 * (vmax - vmin)))

    vals = rng.normal(loc=core_target + core_shift, scale=core_std, size=n_core)
    vals = np.clip(vals, vmin, vmax)
    all_vals = np.concatenate([vals, np.array(outliers, dtype=float)]) if n_out else vals

    # Iteratively nudge non-outlier points so sample mean matches target_mean closely
    for _ in range(10):
        diff = target_mean - all_vals.mean()
        if abs(diff) < 1e-4:
            break
        all_vals[:n_core] = np.clip(all_vals[:n_core] + diff * (len(all_vals) / n_core), vmin, vmax)
    return all_vals


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20250419)
    colors = resolve_colors()
    n_groups = len(LABELS)
    xs = np.arange(n_groups, dtype=float)

    # Exact reference aspect ratio: 902 x 716 (AR = 1.26)
    fig = plt.figure(figsize=(8.55, 7.25), facecolor="#FFFFFF")

    # Precise subplot boxes matching reference layout (with crisp gap for bottom asterisks)
    left = 0.215
    width = 0.745
    panel_h = 0.340
    ax_bot = fig.add_axes([left, 0.200, width, panel_h])
    ax_top = fig.add_axes([left, 0.588, width, panel_h], sharex=ax_bot)

    ctrl_top_mean = float(TOP_MEANS[CTRL_IDX])
    ctrl_bot_mean = float(BOT_MEANS[CTRL_IDX])

    # Dashed control-mean reference lines behind scatter points
    ax_top.axhline(
        ctrl_top_mean,
        color="#111111",
        linestyle=(0, (5.0, 4.0)),
        linewidth=1.35,
        zorder=1,
    )
    ax_bot.axhline(
        ctrl_bot_mean,
        color="#111111",
        linestyle=(0, (5.0, 4.0)),
        linewidth=1.35,
        zorder=1,
    )

    session_outlier_xy = None

    for i in range(n_groups):
        c = colors[i]
        is_ctrl = (i == CTRL_IDX)
        n_top = 60 if is_ctrl else int(rng.integers(14, 19))
        n_bot = 60 if is_ctrl else int(rng.integers(14, 19))

        top_out = TOP_OUTLIERS.get(i, [])
        bot_out = BOT_OUTLIERS.get(i, [])

        # Top panel points
        if is_ctrl:
            y_core_top = rng.normal(loc=5.1, scale=1.55, size=n_top - len(top_out))
            y_core_top = np.clip(y_core_top, 2.55, 8.2)
            y_top = np.concatenate([y_core_top, np.array(top_out, dtype=float)])
            y_top[:len(y_core_top)] = np.clip(
                y_top[:len(y_core_top)] + (ctrl_top_mean - y_top.mean()) * (n_top / len(y_core_top)),
                2.55,
                8.8,
            )
            jitter_top = rng.uniform(-0.22, 0.22, size=len(y_top))
        else:
            y_top = build_column_data(
                rng,
                n_pts=n_top,
                target_mean=float(TOP_MEANS[i]),
                outliers=top_out,
                vmin=2.55,
                vmax=15.9,
                core_std=1.35 if i < 12 else 1.55,
            )
            jitter_top = rng.uniform(-0.18, 0.18, size=len(y_top))

        # Keep annotated single-session outlier centered neatly above G20
        if i == 11:
            jitter_top[-1] = 0.0
            session_outlier_xy = (xs[i], float(y_top[-1]))

        ax_top.scatter(
            xs[i] + jitter_top,
            y_top,
            s=62,
            color=c,
            alpha=0.46 if not is_ctrl else 0.44,
            edgecolors="none",
            zorder=3,
        )

        # Horizontal mean bar on top panel
        ax_top.plot(
            [xs[i] - 0.43, xs[i] + 0.43],
            [TOP_MEANS[i], TOP_MEANS[i]],
            color=c,
            linewidth=2.8,
            solid_capstyle="butt",
            zorder=4,
        )

        # Bottom panel points
        if is_ctrl:
            y_core_bot = rng.normal(loc=0.405, scale=0.125, size=n_bot - len(bot_out))
            y_core_bot = np.clip(y_core_bot, 0.15, 0.64)
            y_bot = np.concatenate([y_core_bot, np.array(bot_out, dtype=float)])
            y_bot[:len(y_core_bot)] = np.clip(
                y_bot[:len(y_core_bot)] + (ctrl_bot_mean - y_bot.mean()) * (n_bot / len(y_core_bot)),
                0.08,
                0.65,
            )
            jitter_bot = rng.uniform(-0.22, 0.22, size=len(y_bot))
        else:
            y_bot = build_column_data(
                rng,
                n_pts=n_bot,
                target_mean=float(BOT_MEANS[i]),
                outliers=bot_out,
                vmin=0.00,
                vmax=0.99,
                core_std=0.115,
            )
            jitter_bot = rng.uniform(-0.18, 0.18, size=len(y_bot))

        ax_bot.scatter(
            xs[i] + jitter_bot,
            y_bot,
            s=62,
            color=c,
            alpha=0.46 if not is_ctrl else 0.44,
            edgecolors="none",
            zorder=3,
        )

        # Horizontal mean bar on bottom panel
        ax_bot.plot(
            [xs[i] - 0.43, xs[i] + 0.43],
            [BOT_MEANS[i], BOT_MEANS[i]],
            color=c,
            linewidth=2.8,
            solid_capstyle="butt",
            zorder=4,
        )

    # Significance asterisks
    for idx in TOP_SIG_IDX:
        ax_top.text(
            xs[idx],
            10.2,
            "*",
            ha="center",
            va="center",
            fontsize=17.5,
            color="#111111",
            zorder=5,
        )

    for idx in BOT_SIG_IDX:
        ax_bot.text(
            xs[idx],
            1.028,
            "*",
            ha="center",
            va="bottom",
            fontsize=17.5,
            color="#111111",
            clip_on=False,
            zorder=5,
        )

    # Axes limits, ticks, and spines
    ax_top.set_xlim(-0.62, n_groups - 0.30)
    ax_top.set_ylim(2.0, 16.33)
    ax_top.set_yticks([5, 10, 15])
    ax_top.set_yticklabels(["5", "10", "15"], fontsize=15.0, color="#111111")
    ax_top.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)
    ax_top.tick_params(axis="y", length=4.5, width=1.2, color="#111111", pad=5)
    ax_top.spines["top"].set_visible(False)
    ax_top.spines["right"].set_visible(False)
    ax_top.spines["left"].set_linewidth(1.35)
    ax_top.spines["bottom"].set_linewidth(1.35)
    ax_top.spines["left"].set_color("#111111")
    ax_top.spines["bottom"].set_color("#111111")

    ax_bot.set_xlim(-0.62, n_groups - 0.30)
    ax_bot.set_ylim(-0.055, 1.032)
    ax_bot.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_bot.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=15.0, color="#111111")
    ax_bot.set_xticks(xs)
    ax_bot.set_xticklabels(LABELS, rotation=90, ha="center", va="top", fontsize=14.0, color="#111111")
    ax_bot.tick_params(axis="x", which="both", length=0, pad=6)
    ax_bot.tick_params(axis="y", length=4.5, width=1.2, color="#111111", pad=5)
    ax_bot.spines["top"].set_visible(False)
    ax_bot.spines["right"].set_visible(False)
    ax_bot.spines["left"].set_linewidth(1.35)
    ax_bot.spines["bottom"].set_linewidth(1.35)
    ax_bot.spines["left"].set_color("#111111")
    ax_bot.spines["bottom"].set_color("#111111")

    # Axis labels (Chinese-localized & domain-desensitized)
    ax_top.set_ylabel("配对节点\n距离 (mm)", fontsize=15.5, color="#111111", labelpad=11, linespacing=1.18)
    ax_bot.set_ylabel(r"正弦占比 $P(\mathrm{sin}\,|\,\mathrm{sig})$", fontsize=15.0, color="#111111", labelpad=9)

    # Single-session outlier annotation in top panel (vertical arrow matching reference)
    if session_outlier_xy is not None:
        ox, oy = session_outlier_xy
        ax_top.annotate(
            "单次观测",
            xy=(ox, oy + 0.55),
            xytext=(ox, 16.55),
            ha="center",
            va="bottom",
            fontsize=14.5,
            color="#111111",
            annotation_clip=False,
            arrowprops=dict(
                arrowstyle="-|>",
                color="#7A7A7A",
                lw=1.15,
                mutation_scale=10,
                shrinkA=2,
                shrinkB=1,
            ),
        )

    # Directional trend callouts on bottom panel (left side of 1.0 and 0 ticks)
    ax_bot.annotate(
        "偏正弦\n信号",
        xy=(-1.85, 1.00),
        xytext=(-4.25, 1.09),
        ha="center",
        va="center",
        fontsize=12.8,
        color="#111111",
        linespacing=1.12,
        annotation_clip=False,
        arrowprops=dict(
            arrowstyle="->",
            color="#7A7A7A",
            lw=1.1,
            mutation_scale=9,
            shrinkA=2,
            shrinkB=2,
        ),
    )

    ax_bot.annotate(
        "偏脉冲\n信号",
        xy=(-1.85, 0.00),
        xytext=(-4.25, -0.09),
        ha="center",
        va="center",
        fontsize=12.8,
        color="#111111",
        linespacing=1.12,
        annotation_clip=False,
        arrowprops=dict(
            arrowstyle="->",
            color="#7A7A7A",
            lw=1.1,
            mutation_scale=9,
            shrinkA=2,
            shrinkB=2,
        ),
    )

    # Panel label 'e'
    fig.text(0.068, 0.945, "e", fontsize=22, fontweight="bold", color="#000000", ha="left", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
