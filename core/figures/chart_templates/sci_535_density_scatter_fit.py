import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = get_palette("auto")
        c_grey = pal[0 % len(pal)]
        c_blue = pal[1 % len(pal)]
        c_rep = pal[2 % len(pal)]
        return c_grey, c_blue, c_rep
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return cmap(0.22), cmap(0.58), cmap(0.88)
    # Reference exact sampled colors
    return "#B3B3B3", "#88A7C6", "#F9C37D"


def make_beeswarm_x(y_vals, center_x, max_half_width=0.33, rng=None):
    """Density-shaped deterministic/semi-random beeswarm horizontal offsets matching Nature SuperPlots."""
    if rng is None:
        rng = np.random.default_rng(42)
    y = np.asarray(y_vals, dtype=float)
    n = len(y)
    kde = gaussian_kde(y, bw_method=0.22)
    dens = kde(y)
    dens_norm = dens / max(dens.max(), 1e-9)

    # Sort by y so adjacent points fill lanes symmetrically without collapsing into a vertical line
    order = np.argsort(y)
    offsets = np.zeros(n, dtype=float)

    placed_y = []
    placed_x = []
    dy_thresh = 0.036
    dx_step = 0.056

    for idx in order:
        yi = y[idx]
        hw = max_half_width * (0.12 + 0.88 * (dens_norm[idx] ** 0.85))
        # Candidate horizontal positions ordered from center outward, alternating sides
        cands = [0.0]
        k = 1
        while k * dx_step <= max_half_width * 1.15:
            if rng.random() < 0.5:
                cands.extend([k * dx_step, -k * dx_step])
            else:
                cands.extend([-k * dx_step, k * dx_step])
            k += 1

        chosen = 0.0
        found = False
        # Check recent nearby placed points
        near_idx = [j for j, py in enumerate(placed_y) if abs(py - yi) < dy_thresh]
        for cx in cands:
            if abs(cx) > hw and len(near_idx) < 4:
                continue
            ok = True
            for j in near_idx:
                dy_n = (placed_y[j] - yi) / dy_thresh
                dx_n = (placed_x[j] - cx) / (dx_step * 0.92)
                if dy_n * dy_n + dx_n * dx_n < 0.90:
                    ok = False
                    break
            if ok:
                chosen = cx
                found = True
                break
        if not found:
            chosen = rng.uniform(-hw * 0.95, hw * 0.95)
        # Subtle micro-jitter for organic high-density look
        chosen = np.clip(chosen + rng.uniform(-0.012, 0.012), -max_half_width, max_half_width)
        placed_y.append(yi)
        placed_x.append(chosen)
        offsets[idx] = chosen

    return center_x + offsets


def generate_group_data(spec, seed):
    """Generate realistic unimodal/skewed-tail distribution matching reference group geometry."""
    rng = np.random.default_rng(seed)
    n_main = spec["n"]
    mu = spec["mu"]
    sigma = spec["sigma"]
    ymin, ymax = spec["ylim"]

    # Main dense core (slightly skewed mixture for natural ratio distribution)
    n_core = int(n_main * 0.80)
    n_hi = int(n_main * 0.12)
    n_lo = n_main - n_core - n_hi

    core = rng.normal(mu, sigma, n_core)
    hi_tail = rng.normal(mu + spec.get("hi_shift", 0.34), spec.get("hi_sigma", 0.16), n_hi)
    lo_tail = rng.normal(mu - spec.get("lo_shift", 0.30), spec.get("lo_sigma", 0.13), n_lo)
    vals = np.concatenate([core, hi_tail, lo_tail])

    # Include explicit sparse extreme points matching visual silhouette
    extremes = np.array(spec.get("extremes", []), dtype=float)
    if len(extremes):
        vals = np.concatenate([vals, extremes])

    vals = np.clip(vals, ymin, ymax)
    return vals


def draw_bracket(ax, x1, x2, y_top, y_left_bot, y_right_bot, label, text_x=None, text_y=None):
    ax.plot(
        [x1, x1, x2, x2],
        [y_left_bot, y_top, y_top, y_right_bot],
        color="#111111",
        linewidth=1.05,
        solid_capstyle="butt",
        zorder=6,
    )
    tx = 0.5 * (x1 + x2) if text_x is None else text_x
    ty = y_top + 0.032 if text_y is None else text_y
    ax.text(
        tx,
        ty,
        label,
        ha="center",
        va="bottom",
        fontsize=9.2,
        color="#111111",
        zorder=7,
    )


def main():
    c_grey, c_blue, c_rep = resolve_colors()

    # 12 groups across 3 blocks of 4: (grey open, grey filled, blue open, blue filled)
    specs = [
        # Block 1
        dict(color=c_grey, filled=False, n=148, mu=0.91, sigma=0.17, hi_shift=0.38, hi_sigma=0.17, lo_shift=0.32, lo_sigma=0.14,
             ylim=(0.20, 1.61), extremes=[0.21, 0.34, 1.51, 1.56, 1.60],
             bar_y=0.91, err_lo=0.84, err_hi=1.00,
             reps=[(0.87, -0.18), (1.01, -0.01), (0.90, 0.17)]),
        dict(color=c_grey, filled=True, n=142, mu=0.58, sigma=0.13, hi_shift=0.25, hi_sigma=0.10, lo_shift=0.24, lo_sigma=0.10,
             ylim=(0.14, 1.71), extremes=[0.15, 0.16, 1.00, 1.15, 1.70],
             bar_y=0.58, err_lo=0.55, err_hi=0.61,
             reps=[(0.56, -0.18), (0.59, 0.00), (0.58, 0.17)]),
        dict(color=c_blue, filled=False, n=146, mu=0.97, sigma=0.18, hi_shift=0.32, hi_sigma=0.15, lo_shift=0.31, lo_sigma=0.13,
             ylim=(0.30, 1.86), extremes=[0.31, 0.50, 1.46, 1.85],
             bar_y=0.955, err_lo=0.84, err_hi=0.985,
             reps=[(0.95, -0.17), (0.84, 0.01), (0.90, 0.18)]),
        dict(color=c_blue, filled=True, n=152, mu=0.92, sigma=0.16, hi_shift=0.34, hi_sigma=0.17, lo_shift=0.30, lo_sigma=0.14,
             ylim=(0.16, 1.75), extremes=[0.17, 0.25, 1.58, 1.64, 1.74],
             bar_y=0.92, err_lo=0.85, err_hi=0.96,
             reps=[(0.93, -0.17), (0.86, -0.14), (0.91, 0.17)]),
        # Block 2
        dict(color=c_grey, filled=False, n=136, mu=0.96, sigma=0.19, hi_shift=0.34, hi_sigma=0.18, lo_shift=0.33, lo_sigma=0.15,
             ylim=(0.17, 1.75), extremes=[0.18, 0.26, 1.57, 1.69, 1.74],
             bar_y=0.95, err_lo=0.80, err_hi=0.99,
             reps=[(0.95, -0.17), (0.80, 0.01), (0.94, 0.18)]),
        dict(color=c_grey, filled=True, n=134, mu=0.61, sigma=0.17, hi_shift=0.32, hi_sigma=0.16, lo_shift=0.25, lo_sigma=0.12,
             ylim=(0.15, 1.42), extremes=[0.16, 0.18, 1.14, 1.35, 1.40],
             bar_y=0.63, err_lo=0.45, err_hi=0.67,
             reps=[(0.45, 0.00), (0.55, 0.01), (0.63, 0.00)]),
        dict(color=c_blue, filled=False, n=148, mu=0.98, sigma=0.19, hi_shift=0.38, hi_sigma=0.17, lo_shift=0.33, lo_sigma=0.15,
             ylim=(0.21, 1.77), extremes=[0.22, 0.29, 1.57, 1.74, 1.76],
             bar_y=0.985, err_lo=0.83, err_hi=1.01,
             reps=[(0.99, -0.18), (0.83, 0.01), (0.95, 0.18)]),
        dict(color=c_blue, filled=True, n=146, mu=0.52, sigma=0.15, hi_shift=0.38, hi_sigma=0.20, lo_shift=0.22, lo_sigma=0.07,
             ylim=(0.20, 1.68), extremes=[0.21, 1.22, 1.48, 1.67],
             bar_y=0.535, err_lo=0.46, err_hi=0.56,
             reps=[(0.48, -0.17), (0.53, 0.01), (0.48, 0.19)]),
        # Block 3
        dict(color=c_grey, filled=False, n=138, mu=0.89, sigma=0.17, hi_shift=0.36, hi_sigma=0.16, lo_shift=0.27, lo_sigma=0.11,
             ylim=(0.43, 1.89), extremes=[0.44, 1.39, 1.45, 1.88],
             bar_y=0.90, err_lo=0.87, err_hi=0.95,
             reps=[(0.88, -0.18), (0.93, 0.00), (0.90, 0.17)]),
        dict(color=c_grey, filled=True, n=140, mu=0.51, sigma=0.16, hi_shift=0.34, hi_sigma=0.18, lo_shift=0.23, lo_sigma=0.09,
             ylim=(0.12, 1.79), extremes=[0.13, 0.20, 1.32, 1.78],
             bar_y=0.55, err_lo=0.52, err_hi=0.68,
             reps=[(0.66, -0.18), (0.54, 0.01), (0.63, 0.18)]),
        dict(color=c_blue, filled=False, n=144, mu=0.98, sigma=0.17, hi_shift=0.33, hi_sigma=0.16, lo_shift=0.29, lo_sigma=0.12,
             ylim=(0.41, 1.57), extremes=[0.42, 0.45, 1.49, 1.53, 1.56],
             bar_y=0.975, err_lo=0.83, err_hi=1.005,
             reps=[(0.97, -0.17), (0.83, 0.01), (0.96, 0.18)]),
        dict(color=c_blue, filled=True, n=144, mu=0.92, sigma=0.16, hi_shift=0.33, hi_sigma=0.15, lo_shift=0.25, lo_sigma=0.10,
             ylim=(0.52, 1.83), extremes=[0.53, 1.46, 1.76, 1.82],
             bar_y=0.93, err_lo=0.89, err_hi=0.96,
             reps=[(0.91, -0.18), (0.94, 0.00), (0.93, 0.18)]),
    ]

    xs = np.array([0.5, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.5, 9.5, 10.5, 11.5])

    fig, ax = plt.subplots(figsize=(6.67, 5.20), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    for i, (cx, sp) in enumerate(zip(xs, specs)):
        vals = generate_group_data(sp, seed=20260535 + i * 31)
        rng_bw = np.random.default_rng(7700 + i * 19)
        sx = make_beeswarm_x(vals, cx, max_half_width=0.33, rng=rng_bw)

        ax.scatter(
            sx,
            vals,
            s=15.5,
            facecolor=sp["color"],
            edgecolor="none",
            alpha=0.92,
            linewidths=0.0,
            zorder=2,
        )

        rep_ys = np.array([r[0] for r in sp["reps"]], dtype=float)
        rep_xs = np.array([cx + r[1] for r in sp["reps"]], dtype=float)
        bar_y = sp["bar_y"]
        err_lo = sp["err_lo"]
        err_hi = sp["err_hi"]

        # Thick horizontal summary bar across each group
        ax.plot(
            [cx - 0.25, cx + 0.25],
            [bar_y, bar_y],
            color="#0A0A0A",
            linewidth=2.8,
            solid_capstyle="butt",
            zorder=4,
        )

        # Asymmetric vertical whisker/error bar spanning replicate spread
        ax.errorbar(
            cx,
            bar_y,
            yerr=[[max(bar_y - err_lo, 0.0)], [max(err_hi - bar_y, 0.0)]],
            fmt="none",
            ecolor="#111111",
            elinewidth=1.1,
            capsize=5.0,
            capthick=1.0,
            zorder=4,
        )

        # Replicate mean overlay dots (warm peach/amber with crisp dark outline)
        ax.scatter(
            rep_xs,
            rep_ys,
            s=58,
            facecolor=c_rep,
            edgecolor="#111111",
            linewidths=1.1,
            zorder=5,
        )

    # Vertical dashed divider lines between the 3 blocks
    for vx in (4.0, 8.0):
        ax.plot(
            [vx, vx],
            [0.0, 1.98],
            color="#111111",
            linewidth=1.45,
            linestyle=(0, (4.2, 3.0)),
            zorder=3,
        )

    # Statistical comparison brackets and P-value labels
    draw_bracket(ax, xs[0], xs[1], y_top=2.03, y_left_bot=1.68, y_right_bot=1.86,
                 label=r"$P = 6.92 \times 10^{-7}$", text_x=0.92, text_y=2.07)
    draw_bracket(ax, xs[1], xs[3], y_top=1.94, y_left_bot=1.86, y_right_bot=1.84,
                 label=r"$P = 2.92 \times 10^{-6}$", text_x=2.66, text_y=1.975)
    draw_bracket(ax, xs[5], xs[7], y_top=1.95, y_left_bot=1.47, y_right_bot=1.84,
                 label=r"$P > 0.9999$", text_x=6.50, text_y=1.985)
    draw_bracket(ax, xs[9], xs[11], y_top=1.95, y_left_bot=1.84, y_right_bot=1.88,
                 label=r"$P = 5.55 \times 10^{-6}$", text_x=10.50, text_y=1.985)

    # Bottom condition circles (open = baseline, filled = perturbed)
    y_circ = -0.145
    for cx, sp in zip(xs, specs):
        ax.scatter(
            [cx],
            [y_circ],
            s=98,
            facecolor="#0A0A0A" if sp["filled"] else "#FFFFFF",
            edgecolor="#0A0A0A",
            linewidths=1.2,
            clip_on=False,
            zorder=5,
        )

    # Condition label on the right of the circles
    ax.text(
        12.28,
        y_circ,
        "扰动",
        ha="left",
        va="center",
        fontsize=12.5,
        color="#111111",
        clip_on=False,
    )

    # 3 block horizontal underlines below the circles
    y_line = -0.255
    for x_start, x_end in [(0.12, 3.88), (4.12, 7.88), (8.12, 11.88)]:
        ax.plot(
            [x_start, x_end],
            [y_line, y_line],
            color="#111111",
            linewidth=1.15,
            clip_on=False,
        )

    # Axes styling matching Nature/Prism aesthetic
    ax.set_xlim(-0.22, 12.10)
    ax.set_ylim(0.0, 2.24)
    ax.set_xticks([])
    ax.set_yticks([0.0, 0.5, 1.0, 1.5, 2.0])
    ax.set_yticklabels(["0", "0.5", "1.0", "1.5", "2.0"], fontsize=12.5, color="#111111")
    ax.tick_params(axis="y", which="major", direction="out", length=7.5, width=1.15, pad=5, color="#111111")

    ax.set_ylabel("比值 A/B", fontsize=14, color="#111111", labelpad=8)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.15)
    ax.spines["left"].set_color("#111111")
    ax.spines["left"].set_bounds(0.0, 2.0)
    ax.spines["bottom"].set_linewidth(1.15)
    ax.spines["bottom"].set_color("#111111")
    ax.spines["bottom"].set_bounds(-0.22, 12.10)

    fig.subplots_adjust(left=0.145, right=0.920, top=0.945, bottom=0.165)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
