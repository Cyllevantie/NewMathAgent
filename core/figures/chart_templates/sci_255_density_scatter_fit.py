import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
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


def _blend_with_white(hex_color, amount=0.48):
    rgb = np.array(mcolors.to_rgb(hex_color))
    blended = rgb * (1.0 - amount) + np.ones(3) * amount
    return mcolors.to_hex(np.clip(blended, 0.0, 1.0))


def _get_theme_colors():
    use_palette = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_palette:
        pal = get_palette("auto")
        # Ensure at least 5 distinct colors
        fallback = ["#E64B35", "#00A087", "#F39B7F", "#3C5488", "#8491B4"]
        pal = list(pal) + [c for c in fallback if c not in pal]
        c_orange = pal[0]
        c_green = pal[1]
        c_yellow = pal[2]
        c_blue = pal[3]
        c_purple = pal[4]
        return {
            "orange": c_orange,
            "green": c_green,
            "yellow": c_yellow,
            "blue": c_blue,
            "box_orange": _blend_with_white(c_orange, 0.45),
            "box_green": _blend_with_white(c_green, 0.48),
            "box_yellow": _blend_with_white(c_yellow, 0.45),
            "box_blue": _blend_with_white(c_blue, 0.48),
            "box_purple": _blend_with_white(c_purple, 0.45),
            "fit_line": "#111111",
        }
    return {
        "orange": "#ED6E48",
        "green": "#5A7558",
        "yellow": "#D9C112",
        "blue": "#365E9E",
        "box_orange": "#FDAC8F",
        "box_green": "#A8C9AE",
        "box_yellow": "#F8EC62",
        "box_blue": "#A3B8E6",
        "box_purple": "#C8A7C6",
        "fit_line": "#000000",
    }


def _get_hex_cmap():
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        base = plt.get_cmap(cmap_name)
        # Keep very low counts visibly tinted rather than disappearing into pure white
        colors = base(np.linspace(0.12, 0.96, 256))
        return mcolors.LinearSegmentedColormap.from_list("custom_hex_cmap", colors)
    # Exact reference muted lavender-plum-charcoal sequential ramp
    stops = [
        (0.00, "#EEEBF0"),
        (0.22, "#D6CFD7"),
        (0.45, "#B2A8B2"),
        (0.68, "#8E818B"),
        (0.86, "#6D6069"),
        (1.00, "#4F434C"),
    ]
    return mcolors.LinearSegmentedColormap.from_list("plum_density", stops)


def _simulate_panel_b(rng, n=14000):
    # Right-skewed predictor X (dense at 0..22, rapidly decaying tail to 51)
    x_core = rng.gamma(shape=1.85, scale=4.9, size=int(n * 0.985))
    x_tail = rng.uniform(22, 51, size=n - int(n * 0.985))
    x = np.round(np.clip(np.concatenate([x_core, x_tail]), 0, 51))

    # Smooth organic conditional distribution (no hard flat ceiling)
    mu_log = np.where(x <= 5, 1.35 + 0.14 * x, 2.05 + 0.032 * (x - 5))
    # Slight downward droop on the lower-right edge to match original cloud silhouette
    sd = np.where(x < 22, 0.72, 0.62)
    y_cont = rng.normal(loc=mu_log, scale=sd)
    y_raw = np.rint(np.expm1(np.maximum(y_cont, 0.0))).astype(int)

    # Zero-inflation strip at y=0 (x mostly 0..24, rare faint hits to 30)
    p_zero = np.clip(0.11 * np.exp(-x / 9.5), 0.0005, 0.13)
    is_zero = rng.random(n) < p_zero
    y_raw[is_zero] = 0

    # Discrete count=1 strip at log(2)=0.693 (x mostly 0..22, rare faint hits to 33)
    p_one = np.clip(0.085 * np.exp(-x / 10.5), 0.0005, 0.10)
    is_one = (~is_zero) & (rng.random(n) < p_one)
    y_raw[is_one] = 1

    # Soft organic rejection above y~3.95 (creates dome shape instead of flat wall)
    y_log = np.log1p(y_raw)
    upper_lim = 3.92 - 0.0006 * (x - 16.0) ** 2
    keep = rng.random(n) < np.clip((upper_lim + 0.25 - y_log) / 0.55, 0.0, 1.0)
    # Also keep very few faint observations in x > 32 below y=2.1 (clears bottom-right box)
    keep &= ~((x > 33) & (y_log < 1.9))
    keep &= ~((x > 28) & (y_log < 0.5))
    keep &= (y_log < 4.02)

    # Add a small handful of sparse outer-right dots like original
    x_sp = np.array([34, 35, 36, 37, 38, 39, 41, 44, 49, 51, 36, 38, 40])
    y_sp = np.array([2.2, 2.5, 2.7, 3.0, 2.6, 2.4, 3.65, 3.1, 3.3, 2.95, 2.0, 2.25, 2.55])
    return np.concatenate([x[keep], x_sp]), np.concatenate([y_log[keep], y_sp])


def _simulate_panel_c(rng, n=14000):
    # Predictor X (外显指标: tighter core at 0..18, sparse tail to 49)
    x_core = rng.gamma(shape=1.6, scale=4.2, size=int(n * 0.985))
    x_tail = rng.uniform(18, 49, size=n - int(n * 0.985))
    x = np.round(np.clip(np.concatenate([x_core, x_tail]), 0, 49))

    mu_log = np.where(x <= 4, 1.45 + 0.12 * x, 1.93 + 0.025 * (x - 4))
    sd = np.where(x < 18, 0.72, 0.62)
    y_cont = rng.normal(loc=mu_log, scale=sd)
    y_raw = np.rint(np.expm1(np.maximum(y_cont, 0.0))).astype(int)

    # Zero-inflation row at y=0 (x mostly 0..19, faint hits to 24)
    p_zero = np.clip(0.11 * np.exp(-x / 7.5), 0.0004, 0.12)
    is_zero = rng.random(n) < p_zero
    y_raw[is_zero] = 0

    # Discrete count=1 row at log(2)=0.693 (x mostly 0..20)
    p_one = np.clip(0.08 * np.exp(-x / 8.0), 0.0004, 0.095)
    is_one = (~is_zero) & (rng.random(n) < p_one)
    y_raw[is_one] = 1

    # Soft organic dome top edge (no flat wall)
    y_log = np.log1p(y_raw)
    upper_lim = 3.88 - 0.0008 * (x - 14.0) ** 2
    keep = rng.random(n) < np.clip((upper_lim + 0.25 - y_log) / 0.55, 0.0, 1.0)
    keep &= ~((x > 26) & (y_log < 1.35))
    keep &= ~((x > 22) & (y_log < 0.5))
    keep &= (y_log < 4.05)

    # Sparse upper-right tail observations
    x_sp = np.array([28, 30, 31, 33, 35, 36, 38, 40, 42, 44, 48, 34, 37])
    y_sp = np.array([2.2, 2.7, 3.0, 2.5, 3.4, 2.8, 3.1, 2.4, 2.9, 3.55, 1.9, 3.3, 2.65])
    return np.concatenate([x[keep], x_sp]), np.concatenate([y_log[keep], y_sp])


def _style_axis(ax, xlabel, ylabel, panel_label):
    ax.set_xlim(-2.6, 53.6)
    ax.set_ylim(-0.22, 5.42)
    ax.set_xticks([0, 10, 20, 30, 40, 50])
    ax.set_yticks([0, 1, 2, 3, 4, 5])
    ax.set_xlabel(xlabel, fontsize=11.5, labelpad=6, color="#111111")
    ax.set_ylabel(ylabel, fontsize=11.5, labelpad=6, color="#111111")
    ax.tick_params(axis="both", which="major", labelsize=10.5, length=4.2, width=0.9, colors="#111111")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.9)
    ax.spines["bottom"].set_linewidth(0.9)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")
    ax.text(
        -0.135,
        1.035,
        panel_label,
        transform=ax.transAxes,
        fontsize=15.5,
        fontweight="bold",
        va="top",
        ha="left",
        color="#000000",
    )


def _draw_stat_box(ax, x, y, text, facecolor, fontsize=9.6, pad=0.28):
    ax.text(
        x,
        y,
        text,
        ha="center",
        va="center",
        fontsize=fontsize,
        linespacing=1.32,
        color="#111111",
        bbox=dict(
            boxstyle=f"square,pad={pad}",
            facecolor=facecolor,
            edgecolor="none",
        ),
        zorder=6,
    )


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(202604)
    colors = _get_theme_colors()
    hex_cmap = _get_hex_cmap()

    fig, axes = plt.subplots(2, 2, figsize=(10.2, 10.3), facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.075, right=0.975, bottom=0.065, top=0.965, wspace=0.22, hspace=0.21)
    ax_a, ax_b, ax_c, ax_d = axes.ravel()

    # ------------------------------------------------------------------
    # Panel a: 0-CP, 1-CP, 2-CP piecewise regression comparison
    # ------------------------------------------------------------------
    x0 = np.array([0.0, 32.0])
    y0 = np.array([1.22, 4.95])
    ax_a.plot(x0, y0, color=colors["orange"], lw=2.3, solid_capstyle="round", zorder=3)

    x1 = np.array([0.0, 5.0, 42.0])
    y1 = np.array([0.80, 2.15, 4.65])
    ax_a.plot(x1, y1, color=colors["green"], lw=2.3, solid_capstyle="round", zorder=4)

    x2 = np.array([1.0, 3.0, 4.0, 42.0])
    y2 = np.array([0.16, 0.48, 2.08, 4.61])
    ax_a.plot(x2, y2, color=colors["yellow"], lw=2.2, solid_capstyle="round", zorder=2)

    # Inline curve labels
    ax_a.text(14.0, 3.22, "0折点", color=colors["orange"], fontsize=9.8, ha="center", va="bottom")
    ax_a.text(26.2, 3.42, "1折点", color=colors["green"], fontsize=9.8, ha="center", va="top")
    ax_a.text(36.8, 3.98, "2折点", color=colors["yellow"], fontsize=9.8, ha="center", va="top")

    # Right-bottom stacked annotation boxes (matches reference cleanly)
    bx = 42.5
    ax_a.text(bx, 2.34, "0折点", ha="center", va="center", fontsize=9.8, color="#111111")
    _draw_stat_box(ax_a, bx, 1.98, r"$B_1$ = 0.12 (12%)", colors["box_orange"], fontsize=9.4, pad=0.25)

    ax_a.text(bx, 1.66, "1折点", ha="center", va="center", fontsize=9.8, color="#111111")
    _draw_stat_box(
        ax_a,
        bx,
        1.22,
        "$B_1$ = 0.28 (32%)\n$B_2$ = 0.07 (7%)",
        colors["box_green"],
        fontsize=9.4,
        pad=0.25,
    )

    ax_a.text(bx, 0.78, "2折点", ha="center", va="center", fontsize=9.8, color="#111111")
    _draw_stat_box(
        ax_a,
        bx,
        0.24,
        "$B_1$ = 0.17 (18%)\n$B_2$ = 0.27 (32%)\n$B_3$ = 0.07 (7%)",
        colors["box_yellow"],
        fontsize=9.4,
        pad=0.25,
    )

    _style_axis(ax_a, "内生指标", "log(外显指标)+1", "a")

    # ------------------------------------------------------------------
    # Panel b: Hexbin density + 1-CP black fit line
    # ------------------------------------------------------------------
    xb, yb = _simulate_panel_b(rng, n=14000)
    ax_b.hexbin(
        xb,
        yb,
        gridsize=(22, 13),
        extent=(-0.6, 52.0, -0.15, 5.25),
        bins="log",
        mincnt=1,
        cmap=hex_cmap,
        edgecolors="#FFFFFF",
        linewidths=0.75,
        zorder=1,
    )
    ax_b.plot(
        [0.0, 5.0, 51.0],
        [0.80, 2.15, 5.30],
        color=colors["fit_line"],
        lw=2.3,
        solid_capstyle="round",
        zorder=4,
    )
    _draw_stat_box(
        ax_b,
        42.6,
        0.48,
        "$B_1$ = 0.28 (32%)\n$B_2$ = 0.07 (7%)",
        colors["box_purple"],
        fontsize=9.5,
        pad=0.30,
    )
    _style_axis(ax_b, "内生指标", "log(外显指标)+1", "b")

    # ------------------------------------------------------------------
    # Panel c: Swapped axes hexbin density + 1-CP black fit line
    # ------------------------------------------------------------------
    xc, yc = _simulate_panel_c(rng, n=14000)
    ax_c.hexbin(
        xc,
        yc,
        gridsize=(22, 13),
        extent=(-0.6, 52.0, -0.15, 5.25),
        bins="log",
        mincnt=1,
        cmap=hex_cmap,
        edgecolors="#FFFFFF",
        linewidths=0.75,
        zorder=1,
    )
    ax_c.plot(
        [0.0, 3.0, 49.0],
        [0.05, 0.98, 3.50],
        color=colors["fit_line"],
        lw=2.3,
        solid_capstyle="round",
        zorder=4,
    )
    _draw_stat_box(
        ax_c,
        43.2,
        0.45,
        "$B_1$ = 0.36 (44%)\n$B_2$ = 0.06 (6%)",
        colors["box_purple"],
        fontsize=9.5,
        pad=0.30,
    )
    _style_axis(ax_c, "外显指标", "log(内生指标)+1", "c")

    # ------------------------------------------------------------------
    # Panel d: Four longitudinal wave curves (阶段 1–4)
    # ------------------------------------------------------------------
    ax_d.plot([0.0, 5.0, 52.0], [0.80, 2.15, 5.33], color=colors["green"], lw=2.3, solid_capstyle="round", zorder=4)
    ax_d.plot([0.0, 4.5, 52.0], [0.50, 1.75, 5.22], color=colors["orange"], lw=2.3, solid_capstyle="round", zorder=3)
    ax_d.plot([0.0, 4.2, 52.0], [0.28, 1.65, 5.13], color=colors["yellow"], lw=2.2, solid_capstyle="round", zorder=2)
    ax_d.plot([0.0, 4.0, 52.0], [-0.05, 1.30, 4.81], color=colors["blue"], lw=2.3, solid_capstyle="round", zorder=3)

    dx = 44.5
    wave_specs = [
        ("阶段 1", 2.68, 2.24, "$B_1$ = 0.28 (32%)\n$B_2$ = 0.07 (7%)", colors["box_green"]),
        ("阶段 2", 1.93, 1.49, "$B_1$ = 0.28 (33%)\n$B_2$ = 0.07 (8%)", colors["box_orange"]),
        ("阶段 3", 1.18, 0.74, "$B_1$ = 0.38 (46%)\n$B_2$ = 0.07 (8%)", colors["box_blue"]),
        ("阶段 4", 0.43, -0.01, "$B_1$ = 0.38 (46%)\n$B_2$ = 0.07 (8%)", colors["box_yellow"]),
    ]
    for label, ty, by, txt, bg in wave_specs:
        ax_d.text(dx, ty, label, ha="center", va="center", fontsize=9.8, color="#111111")
        _draw_stat_box(ax_d, dx, by + 0.08, txt, bg, fontsize=9.2, pad=0.22)

    _style_axis(ax_d, "内生指标", "log(外显指标)+1", "d")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
