import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    default_colors = [
        "#898583",  # 基准
        "#8FD0EB",  # 1档
        "#3C5396",  # 2档
        "#FF9523",  # 20%
        "#CE4545",  # 40%
    ]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if len(pal) >= 5:
            # Offset to ensure strong contrast shift across all five curves
            return [pal[i % len(pal)] for i in range(5)]
        return [pal[i % len(pal)] for i in range(5)]
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [cmap(v) for v in np.linspace(0.12, 0.88, 5)]
    return default_colors


def _build_km_curve(anchors, n_steps, seed, plateau_ranges=()):
    """Generate a realistic Kaplan-Meier step curve passing through anchor points."""
    rng = np.random.default_rng(seed)
    anchors = np.asarray(anchors, dtype=float)
    ax_t, ax_s = anchors[:, 0], anchors[:, 1]

    t_list = [ax_t[0]]
    s_list = [ax_s[0]]

    for i in range(len(ax_t) - 1):
        t0, t1 = ax_t[i], ax_t[i + 1]
        s0, s1 = ax_s[i], ax_s[i + 1]
        ds_total = s0 - s1
        if ds_total <= 1e-6:
            t_list.append(t1)
            s_list.append(s1)
            continue

        in_plateau = any(p0 <= 0.5 * (t0 + t1) <= p1 for p0, p1 in plateau_ranges)
        if in_plateau:
            k = 1 if ds_total < 0.015 else 2
        else:
            k = max(1, int(round(n_steps * ds_total)))

        # Event times within [t0, t1], avoid overlapping flat regions too uniformly
        dt = rng.dirichlet(np.ones(k) * 1.4) * (t1 - t0)
        ts = t0 + np.cumsum(dt)
        ts[-1] = t1

        # Discrete step sizes with slight natural variation (single/double events)
        weights = rng.choice([1.0, 1.0, 1.0, 1.5, 2.0], size=k)
        ds = weights / weights.sum() * ds_total
        ss = s0 - np.cumsum(ds)
        ss[-1] = s1

        t_list.extend(ts.tolist())
        s_list.extend(ss.tolist())

    return np.asarray(t_list), np.asarray(s_list)


def _eval_step_post(t, s, query_x):
    idx = np.searchsorted(t, query_x, side="right") - 1
    idx = np.clip(idx, 0, len(s) - 1)
    return float(s[idx])


def _find_median_x(t, s):
    idx = np.where(s <= 0.5)[0]
    if len(idx) == 0:
        return None
    return float(t[idx[0]])


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )

    colors = _resolve_colors()
    labels = ["基准", "1档", "2档", "20%", "40%"]

    # Digitized anchor trajectories from the reference panel (months, probability)
    specs = [
        # 基准 (grey)
        {
            "anchors": [
                (6.0, 1.000), (8.2, 0.990), (10.5, 0.980), (12.2, 0.958),
                (14.5, 0.922), (16.2, 0.892), (18.2, 0.855), (20.2, 0.785),
                (21.8, 0.715), (23.6, 0.610), (25.2, 0.500), (26.6, 0.478),
                (28.0, 0.402), (29.8, 0.305), (31.2, 0.255), (32.6, 0.205),
                (34.2, 0.105), (35.8, 0.068), (37.6, 0.036), (39.6, 0.020),
                (41.2, 0.008), (42.5, 0.000),
            ],
            "n_steps": 105,
            "seed": 101,
            "plateaus": [(25.3, 26.7)],
            "censors": [14.2, 16.6],
        },
        # 1档 (light blue)
        {
            "anchors": [
                (6.0, 1.000), (7.8, 0.982), (10.2, 0.940), (12.2, 0.926),
                (14.2, 0.895), (16.5, 0.880), (18.4, 0.832), (20.4, 0.790),
                (22.2, 0.738), (24.0, 0.678), (25.8, 0.602), (27.1, 0.548),
                (27.9, 0.500), (29.1, 0.455), (30.5, 0.398), (31.8, 0.322),
                (33.2, 0.260), (34.4, 0.192), (35.8, 0.135), (37.2, 0.072),
                (38.6, 0.038), (39.9, 0.018), (40.8, 0.000),
            ],
            "n_steps": 105,
            "seed": 202,
            "plateaus": [(15.2, 16.5)],
            "censors": [10.2, 22.0, 23.5],
        },
        # 2档 (navy blue)
        {
            "anchors": [
                (6.0, 1.000), (8.2, 0.985), (10.2, 0.972), (12.0, 0.948),
                (14.1, 0.930), (16.2, 0.905), (18.2, 0.875), (20.0, 0.822),
                (21.9, 0.748), (23.8, 0.680), (25.6, 0.598), (27.0, 0.540),
                (28.2, 0.500), (29.3, 0.450), (30.4, 0.410), (31.6, 0.382),
                (33.0, 0.325), (34.3, 0.242), (35.8, 0.172), (37.4, 0.138),
                (38.8, 0.102), (40.0, 0.056), (41.4, 0.025), (43.0, 0.006),
                (45.0, 0.000),
            ],
            "n_steps": 110,
            "seed": 303,
            "plateaus": [(30.1, 31.2)],
            "censors": [6.7, 10.2, 14.1, 28.2],
        },
        # 20% (orange)
        {
            "anchors": [
                (6.0, 1.000), (8.8, 0.990), (11.0, 0.972), (13.0, 0.948),
                (15.2, 0.910), (17.2, 0.892), (19.0, 0.842), (21.0, 0.782),
                (22.8, 0.752), (24.6, 0.692), (26.0, 0.648), (27.5, 0.612),
                (28.7, 0.562), (29.8, 0.500), (31.0, 0.460), (32.4, 0.382),
                (33.8, 0.335), (35.2, 0.272), (36.8, 0.200), (38.8, 0.158),
                (40.8, 0.120), (42.4, 0.070), (44.4, 0.028), (46.4, 0.008),
                (48.2, 0.000),
            ],
            "n_steps": 115,
            "seed": 404,
            "plateaus": [(25.8, 27.1), (38.0, 39.2)],
            "censors": [15.4, 15.9],
        },
        # 40% (red)
        {
            "anchors": [
                (6.0, 1.000), (9.8, 0.988), (11.8, 0.970), (13.8, 0.935),
                (16.0, 0.920), (18.8, 0.908), (21.2, 0.882), (23.0, 0.862),
                (24.8, 0.782), (26.4, 0.715), (27.8, 0.680), (29.4, 0.625),
                (31.0, 0.582), (32.6, 0.556), (33.8, 0.518), (34.4, 0.500),
                (35.6, 0.422), (37.0, 0.388), (38.0, 0.270), (39.6, 0.242),
                (41.4, 0.202), (43.4, 0.155), (45.2, 0.125), (46.8, 0.095),
                (48.6, 0.062), (50.6, 0.018), (52.5, 0.010), (54.0, 0.000),
            ],
            "n_steps": 120,
            "seed": 505,
            "plateaus": [(16.5, 19.0), (50.8, 52.6)],
            "censors": [10.2, 34.4],
        },
    ]

    fig = plt.figure(figsize=(5.59, 5.11), facecolor="#FFFFFF")
    # Match exact reference axes box fractions: left=0.155, right=0.935, top=0.899, bot=0.150
    ax = fig.add_axes([0.155, 0.150, 0.780, 0.749])
    ax.set_facecolor("#FFFFFF")

    # Plot curves & vertical dashed median lines
    for label, color, spec in zip(labels, colors, specs):
        t, s = _build_km_curve(
            spec["anchors"],
            spec["n_steps"],
            spec["seed"],
            plateau_ranges=spec["plateaus"],
        )
        # Ensure starts flush at left edge visually
        ax.step(t, s, where="post", color=color, linewidth=1.22, label=label, zorder=3)

        # Censoring 'x' marks
        cx = spec["censors"]
        cy = [_eval_step_post(t, s, x) for x in cx]
        ax.plot(
            cx,
            cy,
            linestyle="none",
            marker="x",
            markersize=4.1,
            markeredgewidth=1.15,
            color=color,
            zorder=4,
        )

        # Median dashed vertical drop line
        mx = _find_median_x(t, s)
        if mx is not None:
            ax.plot(
                [mx, mx],
                [-0.01, 0.50],
                linestyle=(0, (3.6, 3.0)),
                color="#262626",
                linewidth=0.72,
                zorder=2,
            )

    # Axes spines & styling
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["bottom"].set_linewidth(1.0)

    ax.set_xlim(5.75, 54.5)
    ax.set_ylim(-0.010, 1.015)

    xticks = [6, 12, 18, 24, 30, 36, 42, 48, 54]
    ax.set_xticks(xticks)
    ax.set_xticklabels([str(x) for x in xticks], fontsize=10.2, color="#111111")

    yticks = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
    ax.set_yticks(yticks)
    ax.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=10.2, color="#111111")

    ax.tick_params(axis="both", which="major", direction="out", length=3.6, width=0.9, color="#111111", pad=3.5)

    ax.set_xlabel("运行时长（月）", fontsize=11.0, color="#111111", labelpad=6.0)
    ax.set_ylabel("状态存续概率", fontsize=11.0, color="#111111", labelpad=6.0)

    # Legend inside upper-right with no border
    leg = ax.legend(
        loc="upper left",
        bbox_to_anchor=(0.745, 0.905),
        frameon=False,
        handlelength=1.10,
        handletextpad=0.52,
        labelspacing=0.42,
        borderaxespad=0.0,
        fontsize=10.8,
    )
    for txt in leg.get_texts():
        txt.set_color("#111111")

    # Panel label 'b' at top-left
    fig.text(0.056, 0.900, "b", fontsize=14.0, fontweight="bold", color="#000000", ha="left", va="baseline")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
