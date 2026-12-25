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
    """Default to exact original Nature palette; honor NMA_FIG_PALETTE / NMA_FIG_CMAP."""
    pal_env = (
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env:
        pal = list(get_palette("auto"))
        c_mag = pal[0]
        c_teal = pal[1] if len(pal) > 1 else "#18859B"
        c_null = pal[2] if len(pal) > 2 else pal[0]
        c_outer_teal = pal[1] if len(pal) > 1 else "#B8CFD6"
        c_outer_mag = pal[0]
        c_outer_alpha = 0.24
        c_ref_gray = pal[3] if len(pal) > 3 else "#6E6E74"
        return c_mag, c_teal, c_null, c_outer_teal, c_outer_mag, c_outer_alpha, c_ref_gray

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        c_mag = matplotlib.colors.to_hex(cmap(0.15))
        c_teal = matplotlib.colors.to_hex(cmap(0.80))
        c_null = matplotlib.colors.to_hex(cmap(0.45))
        c_outer_teal = c_teal
        c_outer_mag = c_mag
        c_outer_alpha = 0.22
        c_ref_gray = "#6E6E74"
        return c_mag, c_teal, c_null, c_outer_teal, c_outer_mag, c_outer_alpha, c_ref_gray

    return (
        "#D71F7B",  # magenta (condition B)
        "#18859B",  # teal (condition A)
        "#000000",  # permutation half-density fill
        "#C8C8CC",  # outer gray violin (teal)
        "#C8C8CC",  # outer gray violin (magenta)
        0.68,       # outer gray violin alpha
        "#9A9A9E",  # gray brackets / dashed line / minus
    )


def _draw_shadowed_points(ax, xs, ys, markers, color, size=56, lw=1.4):
    """Draw circle/square markers with subtle soft drop shadows matching the Nature figure."""
    shadow_layers = [
        (0.0, -0.042, 2.35, 0.040),
        (0.0, -0.032, 1.95, 0.055),
        (0.0, -0.022, 1.60, 0.075),
        (0.0, -0.012, 1.32, 0.095),
    ]
    for dx, dy, scale, alpha in shadow_layers:
        for x, y, m in zip(xs, ys, markers):
            ax.scatter(
                [x + dx],
                [y + dy],
                s=size * (scale ** 2),
                marker=m,
                facecolor="#1A1A1E",
                edgecolor="none",
                alpha=alpha,
                linewidths=0,
                zorder=5,
            )

    for x, y, m in zip(xs, ys, markers):
        s_adj = size * 0.88 if m == "s" else size
        ax.scatter(
            [x],
            [y],
            s=s_adj,
            marker=m,
            facecolor=color,
            edgecolor="#000000",
            linewidths=lw,
            zorder=7,
        )


def _draw_layered_violin(
    ax,
    xc,
    values,
    color,
    outer_color,
    outer_alpha,
    outer_half_w,
    inner_half_w,
    outer_bw,
    inner_bw,
    y_outer_bounds,
    y_inner_bounds,
):
    """Draw wider outer background KDE violin + crisper colored inner outline violin."""
    y_out = np.linspace(y_outer_bounds[0], y_outer_bounds[1], 300)
    kde_out = gaussian_kde(values, bw_method=outer_bw)
    d_out = kde_out(y_out)
    d_out = d_out / np.max(d_out)
    # Smoothly taper ends to fine needle tips matching the original
    taper_out = np.sin(np.linspace(0.0, np.pi, len(y_out))) ** 0.42
    w_out = d_out * taper_out * outer_half_w
    ax.fill_betweenx(
        y_out,
        xc - w_out,
        xc + w_out,
        facecolor=outer_color,
        edgecolor="none",
        alpha=outer_alpha,
        zorder=2,
    )

    y_in = np.linspace(y_inner_bounds[0], y_inner_bounds[1], 300)
    kde_in = gaussian_kde(values, bw_method=inner_bw)
    d_in = kde_in(y_in)
    d_in = d_in / np.max(d_in)
    taper_in = np.sin(np.linspace(0.0, np.pi, len(y_in))) ** 0.35
    w_in = d_in * taper_in * inner_half_w
    ax.plot(xc - w_in, y_in, color=color, lw=1.75, solid_capstyle="round", zorder=3)
    ax.plot(xc + w_in, y_in, color=color, lw=1.75, solid_capstyle="round", zorder=3)
    ax.plot(
        [xc, xc],
        [y_inner_bounds[0], y_inner_bounds[1]],
        color=color,
        lw=1.75,
        solid_capstyle="round",
        zorder=3,
    )


def main():
    c_mag, c_teal, c_null, c_outer_teal, c_outer_mag, c_outer_alpha, c_ref_gray = (
        _resolve_colors()
    )

    # Reconstructed normalized response values for both conditions (n = 6 each)
    vals_teal = np.array([1.36, 1.14, 1.14, 0.96, 0.72, 0.54])
    x_off_teal = np.array([0.0, -0.042, 0.042, 0.0, -0.044, 0.0])
    mk_teal = ["s", "o", "s", "o", "s", "s"]

    vals_mag = np.array([0.75, 0.54, 0.39, 0.34, 0.34, 0.31])
    x_off_mag = np.array([0.0, 0.0, 0.022, -0.026, 0.072, -0.088])
    mk_mag = ["o", "o", "s", "s", "s", "o"]

    mean_teal = float(np.mean(vals_teal))
    sem_teal = float(np.std(vals_teal, ddof=1) / np.sqrt(len(vals_teal)))
    mean_mag = float(np.mean(vals_mag))
    sem_mag = float(np.std(vals_mag, ddof=1) / np.sqrt(len(vals_mag)))

    # Deterministic permutation test null distribution of absolute difference
    rng = np.random.default_rng(42)
    pooled = np.concatenate([vals_teal, vals_mag])
    n_perm = 25000
    n_a = len(vals_teal)
    perms = np.array([rng.permutation(pooled) for _ in range(n_perm)])
    perm_diffs = np.abs(perms[:, :n_a].mean(axis=1) - perms[:, n_a:].mean(axis=1))
    # Compute smooth empirical folded half-density from permutation null (no discrete combs)
    max_d = mean_teal - mean_mag + 0.04
    d_grid = np.linspace(0.0, max_d, 160)
    # Reflect perm_diffs around 0 so boundary density at Δ=0 peaks smoothly without drop-off
    reflected = np.concatenate([-perm_diffs, perm_diffs])
    kde_null = gaussian_kde(reflected, bw_method=0.28)
    null_dens = kde_null(d_grid)
    null_dens = null_dens / np.max(null_dens)
    # Add tiny authentic empirical histogram contour perturbation (seeded, smooth, non-negative)
    emp_bins = 22
    h_counts, h_edges = np.histogram(perm_diffs, bins=emp_bins, range=(0.0, max_d))
    h_centers = 0.5 * (h_edges[:-1] + h_edges[1:])
    h_interp = np.interp(d_grid, h_centers, h_counts / max(np.max(h_counts), 1))
    dens_blend = 0.72 * null_dens + 0.28 * h_interp
    dens_blend = dens_blend / np.max(dens_blend)
    # Gently taper tail to zero just at the bottom of the observed difference
    tail_taper = np.clip((max_d - d_grid) / (0.38 * max_d), 0.0, 1.0) ** 0.85
    dens_blend = dens_blend * np.where(d_grid > 0.62 * max_d, tail_taper, 1.0)

    # Coordinate layout matching original 503x501 proportions
    x_s1, x_s2 = 0.068, 0.218
    x_teal = 0.365
    x_mag = 0.635
    x_diff_left = 0.822
    x_diff_axis = 1.000
    diff_max_w = 0.128

    fig = plt.figure(figsize=(5.05, 5.03), facecolor="#FFFFFF")
    ax = fig.add_axes([0.245, 0.315, 0.575, 0.455])
    ax.set_facecolor("none")

    # Hide default spines; draw exact Nature spines manually
    for sp in ax.spines.values():
        sp.set_visible(False)

    # Left Y-axis spine (from y = -0.15 to 1.50)
    ax.plot([0.0, 0.0], [-0.15, 1.50], color="#222222", lw=1.0, clip_on=False, zorder=1)
    # Bottom-left X-axis spine (only under 1 and 2)
    ax.plot([0.0, x_s2], [-0.15, -0.15], color="#222222", lw=1.0, clip_on=False, zorder=1)
    # X ticks at 1 and 2
    for xt in (x_s1, x_s2):
        ax.plot([xt, xt], [-0.15, -0.205], color="#222222", lw=1.0, clip_on=False, zorder=1)
        ax.text(
            xt,
            -0.295,
            "1" if xt == x_s1 else "2",
            ha="center",
            va="center",
            fontsize=11.0,
            color="#111111",
            clip_on=False,
        )
    # Underline bar + desensitized baseline label
    ax.plot(
        [x_s1 - 0.015, x_s2 + 0.015],
        [-0.39, -0.39],
        color="#111111",
        lw=1.45,
        clip_on=False,
    )
    ax.text(
        0.5 * (x_s1 + x_s2),
        -0.505,
        "基线工况",
        ha="center",
        va="center",
        fontsize=10.5,
        color="#111111",
        clip_on=False,
    )

    # Left paired slope fans (1 -> 2, starting from 1.0)
    ax.fill(
        [x_s1, x_s2, x_s2],
        [1.0, mean_teal - sem_teal, mean_teal + sem_teal],
        facecolor=c_teal,
        alpha=0.28,
        edgecolor="none",
        zorder=2,
    )
    ax.fill(
        [x_s1, x_s2, x_s2],
        [1.0, mean_mag - sem_mag, mean_mag + sem_mag],
        facecolor=c_mag,
        alpha=0.25,
        edgecolor="none",
        zorder=2,
    )

    # Mean slope lines & endpoint circles
    ax.plot(
        [x_s1, x_s2],
        [1.0, mean_teal],
        color=c_teal,
        lw=3.0,
        solid_capstyle="round",
        zorder=4,
    )
    ax.plot(
        [x_s1, x_s2],
        [1.0, mean_mag],
        color=c_mag,
        lw=3.0,
        solid_capstyle="round",
        zorder=5,
    )
    ax.scatter([x_s2], [mean_teal], s=48, color=c_teal, edgecolor="none", zorder=6)
    ax.scatter([x_s2], [mean_mag], s=48, color=c_mag, edgecolor="none", zorder=7)
    ax.scatter([x_s1], [1.0], s=46, color=c_mag, edgecolor="none", zorder=8)

    # Horizontal dotted reference lines from violins toward the right permutation axis
    ax.plot(
        [x_teal - 0.088, 0.785],
        [mean_teal, mean_teal],
        color=c_teal,
        lw=2.0,
        linestyle=(0, (1.25, 1.35)),
        zorder=1,
    )
    ax.plot(
        [x_mag - 0.082, 0.785],
        [mean_mag, mean_mag],
        color=c_mag,
        lw=2.0,
        linestyle=(0, (1.25, 1.35)),
        zorder=1,
    )

    # Layered violins (outer wide gray KDE + inner colored outline KDE)
    _draw_layered_violin(
        ax,
        xc=x_teal,
        values=vals_teal,
        color=c_teal,
        outer_color=c_outer_teal,
        outer_alpha=c_outer_alpha,
        outer_half_w=0.098,
        inner_half_w=0.095,
        outer_bw=0.86,
        inner_bw=0.56,
        y_outer_bounds=(0.06, 1.80),
        y_inner_bounds=(0.38, 1.52),
    )
    _draw_layered_violin(
        ax,
        xc=x_mag,
        values=vals_mag,
        color=c_mag,
        outer_color=c_outer_mag,
        outer_alpha=c_outer_alpha,
        outer_half_w=0.092,
        inner_half_w=0.092,
        outer_bw=0.86,
        inner_bw=0.52,
        y_outer_bounds=(0.05, 0.96),
        y_inner_bounds=(0.20, 0.86),
    )

    # Shadowed circle & square markers
    _draw_shadowed_points(
        ax,
        x_teal + x_off_teal,
        vals_teal,
        mk_teal,
        color=c_teal,
        size=58,
        lw=1.35,
    )
    _draw_shadowed_points(
        ax,
        x_mag + x_off_mag,
        vals_mag,
        mk_mag,
        color=c_mag,
        size=58,
        lw=1.35,
    )

    # Right permutation null half-density (smooth filled folded |Δ|, downward from mean_teal)
    y_null = mean_teal - d_grid
    ax.fill_betweenx(
        y_null,
        x_diff_left,
        x_diff_left + dens_blend * diff_max_w,
        facecolor=c_null,
        edgecolor="none",
        zorder=4,
        clip_on=False,
    )

    # Gray dashed line marking observed difference on the right half-density axis
    ax.plot(
        [x_diff_left, x_diff_axis],
        [mean_mag, mean_mag],
        color=c_ref_gray,
        lw=1.9,
        linestyle=(0, (1.4, 1.3)),
        zorder=3,
        clip_on=False,
    )

    # Right vertical axis spine + top cap + ticks (0, 0.5 unlabeled, 1)
    ax.plot(
        [x_diff_left - 0.005, x_diff_axis],
        [mean_teal, mean_teal],
        color="#1A1A1A",
        lw=1.0,
        zorder=5,
        clip_on=False,
    )
    ax.plot(
        [x_diff_axis, x_diff_axis],
        [mean_teal, mean_teal - 1.0],
        color="#1A1A1A",
        lw=1.0,
        zorder=5,
        clip_on=False,
    )
    for d_val, lbl in [(0.0, "0"), (0.5, ""), (1.0, "1")]:
        y_t = mean_teal - d_val
        ax.plot(
            [x_diff_axis, x_diff_axis + 0.042],
            [y_t, y_t],
            color="#1A1A1A",
            lw=1.0,
            zorder=5,
            clip_on=False,
        )
        if lbl:
            ax.text(
                x_diff_axis + 0.070,
                y_t,
                lbl,
                ha="left",
                va="center",
                fontsize=11.0,
                color="#111111",
                clip_on=False,
            )

    # Significance marker "**" above right null distribution
    ax.text(
        x_diff_left + 0.088,
        1.27,
        "**",
        ha="center",
        va="center",
        fontsize=15.0,
        fontweight="bold",
        color="#111111",
        clip_on=False,
    )

    # Right bottom contrast bracket legend (desensitized)
    br_l, br_r = 0.822, 1.175
    br_mid = 0.5 * (br_l + br_r)
    ax.plot(
        [br_l, br_l], [-0.15, -0.96], color=c_ref_gray, lw=2.0, clip_on=False
    )
    ax.plot(
        [br_r, br_r], [-0.15, -0.96], color=c_ref_gray, lw=2.0, clip_on=False
    )
    ax.text(
        br_mid,
        -0.31,
        "目标组\n条件 B",
        ha="center",
        va="center",
        fontsize=10.2,
        linespacing=1.16,
        color=c_mag,
        clip_on=False,
    )
    ax.text(
        br_mid,
        -0.565,
        "−",
        ha="center",
        va="center",
        fontsize=11.5,
        color=c_ref_gray,
        clip_on=False,
    )
    ax.text(
        br_mid,
        -0.82,
        "对照组\n条件 A",
        ha="center",
        va="center",
        fontsize=10.2,
        linespacing=1.16,
        color=c_teal,
        clip_on=False,
    )

    # Configure left Y ticks & label
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(-0.15, 1.50)
    ax.set_xticks([])
    ax.set_yticks([0.0, 0.5, 1.0, 1.5])
    ax.set_yticklabels(["0", "0.5", "1.0", "1.5"], fontsize=11.0, color="#111111")
    ax.tick_params(axis="y", which="major", length=5.5, width=1.0, pad=6, color="#222222")
    ax.set_ylabel("归一化响应速率", fontsize=11.5, color="#111111", labelpad=8)

    # Top panel label "f" & main title (desensitized)
    fig.text(
        0.085,
        0.895,
        "f",
        fontsize=17.5,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="center",
    )
    fig.text(
        0.555,
        0.888,
        "跨阶段适应性变化对照",
        fontsize=12.0,
        color="#111111",
        ha="center",
        va="center",
    )

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(
        out_png,
        dpi=240,
        bbox_inches="tight",
        pad_inches=0.14,
        facecolor="#FFFFFF",
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
