import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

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


def resolve_group_colors():
    """Return (control_color, treated_color) honoring theme recolor env vars."""
    default_ctrl = "#0E0EBF"
    default_trt = "#F30B0B"
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            return pal[0], pal[1]
        if len(pal) == 1:
            return pal[0], default_trt
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return matplotlib.colors.to_hex(cmap(0.2)), matplotlib.colors.to_hex(cmap(0.8))
    return default_ctrl, default_trt


def _pack_beeswarm(y_vals, x_center, sep_x, sep_y, max_half_width=0.40):
    """Deterministic greedy beeswarm x-offset packer in data coordinates."""
    order = np.argsort(y_vals)
    ys = y_vals[order]
    xs = np.zeros_like(ys, dtype=float)
    placed_x = []
    placed_y = []

    for i, y in enumerate(ys):
        # Collect nearby already-placed points within vertical interaction window
        close_idx = []
        for j in range(i - 1, -1, -1):
            if y - placed_y[j] >= sep_y:
                break
            close_idx.append(j)

        if not close_idx:
            x_off = 0.0
        else:
            # Build candidate x offsets: 0 plus left/right tangent candidates
            cands = [0.0]
            for j in close_idx:
                dy_norm = (y - placed_y[j]) / sep_y
                if abs(dy_norm) < 1.0:
                    dx_req = sep_x * np.sqrt(max(0.0, 1.0 - dy_norm * dy_norm))
                    # Tiny epsilon avoids floating-point false collision
                    cands.append(placed_x[j] + dx_req * 1.005)
                    cands.append(placed_x[j] - dx_req * 1.005)

            # Alternate small tie-break preference by parity for visual symmetry
            cands.sort(key=lambda v: (abs(v), (1 if i % 2 == 0 else -1) * v))
            chosen = None
            for cand in cands:
                if abs(cand) > max_half_width:
                    continue
                ok = True
                for j in close_idx:
                    dxn = (cand - placed_x[j]) / sep_x
                    dyn = (y - placed_y[j]) / sep_y
                    if dxn * dxn + dyn * dyn < 0.999:
                        ok = False
                        break
                if ok:
                    chosen = cand
                    break

            if chosen is None:
                # Fallback: pick candidate with minimum overlap inside max_half_width
                grid = np.linspace(-max_half_width, max_half_width, 41)
                best_cand = 0.0
                best_pen = float("inf")
                for cand in grid:
                    pen = 0.0
                    for j in close_idx:
                        dxn = (cand - placed_x[j]) / sep_x
                        dyn = (y - placed_y[j]) / sep_y
                        d2 = dxn * dxn + dyn * dyn
                        if d2 < 1.0:
                            pen += (1.0 - d2) * 10.0
                    pen += 0.02 * abs(cand)
                    if pen < best_pen:
                        best_pen = pen
                        best_cand = cand
                chosen = float(best_cand)
            x_off = chosen

        placed_x.append(x_off)
        placed_y.append(y)
        xs[i] = x_center + x_off

    return xs, ys


def generate_synthetic_data():
    """Generate 6 high-density groups matching the reference distributions."""
    rng = np.random.default_rng(20260820)

    # Group 0: Baseline - Control (mean ~1.1, SD ~1.1, max ~5.0)
    g0 = np.concatenate([
        np.clip(rng.normal(0.75, 0.72, 48), 0.10, 3.0),
        rng.uniform(0.10, 1.15, 10),
        np.array([3.8, 4.1, 4.8, 5.0]),
    ])
    g0 = np.clip(g0, 0.10, 5.05)

    # Group 1: Baseline - Treated (mean ~1.0, SD ~1.0, outlier ~6.0)
    g1 = np.concatenate([
        np.clip(rng.normal(0.70, 0.65, 50), 0.10, 2.8),
        rng.uniform(0.10, 1.05, 10),
        np.array([3.2, 3.3, 6.0]),
    ])
    g1 = np.clip(g1, 0.10, 6.05)

    # Group 2: 0.5 h - Control (mean ~34.5, SD ~8.6, range 15..58)
    g2_core = rng.normal(34.8, 6.2, 74)
    g2_low = np.array([15.1, 16.0, 18.0, 19.2, 23.4, 24.0, 25.1])
    g2_high = np.array([45.5, 49.0, 51.2, 53.0, 58.0])
    g2 = np.clip(np.concatenate([g2_core, g2_low, g2_high]), 14.8, 58.2)

    # Group 3: 0.5 h - Treated (mean ~34.2, SD ~8.5, range 13..55.5)
    g3_core = rng.normal(34.3, 6.4, 74)
    g3_low = np.array([13.0, 15.0, 20.0, 22.1, 23.0, 24.2])
    g3_high = np.array([45.8, 49.1, 50.5, 54.6, 55.6])
    g3 = np.clip(np.concatenate([g3_core, g3_low, g3_high]), 12.8, 56.0)

    # Exact shift of g3 slightly to land t-test p close to 0.8598
    diff_target = 0.25
    cur_diff = g2.mean() - g3.mean()
    g3 = np.clip(g3 + (cur_diff - diff_target), 12.8, 56.0)

    # Group 4: 6 h - Control (mean ~16.1, SD ~6.1, range 3.3..30.9)
    g4_core = rng.normal(16.0, 4.9, 76)
    g4_low = np.array([3.3, 4.8, 7.0, 7.6, 8.0])
    g4_high = np.array([25.2, 25.8, 26.3, 29.7, 30.9])
    g4 = np.clip(np.concatenate([g4_core, g4_low, g4_high]), 3.0, 31.2)

    # Group 5: 6 h - Treated (mean ~7.0, SD ~5.5, teardrop flare up to 21.8)
    g5_core = np.clip(rng.normal(6.3, 3.9, 54), 1.0, 13.5)
    g5_low = rng.uniform(0.9, 3.6, 8)
    g5_high = np.array([12.8, 13.6, 14.5, 15.2, 16.0, 16.6, 20.3, 21.8])
    g5 = np.clip(np.concatenate([g5_core, g5_low, g5_high]), 0.85, 22.0)

    # Verify stats (kept purely in code, no stdout spam needed)
    _ = stats.ttest_ind(g2, g3, equal_var=True).pvalue
    _ = stats.ttest_ind(g4, g5, equal_var=True).pvalue

    return [g0, g1, g2, g3, g4, g5]


def make_figure():
    ctrl_color, trt_color = resolve_group_colors()
    groups = generate_synthetic_data()

    # Reference image is 579x581 (AR = 0.997)
    fig_w, fig_h = 5.4, 5.42
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")
    ax = fig.add_axes([0.19, 0.24, 0.74, 0.54], facecolor="#FFFFFF")

    xlim = (-0.64, 5.64)
    ylim = (-0.9, 64.5)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)

    # Compute display-consistent point separation so beeswarm dots pack into
    # circular symmetry matching the reference figure.
    ax_w_in = fig_w * 0.74
    ax_h_in = fig_h * 0.54
    x_span = xlim[1] - xlim[0]
    y_span = ylim[1] - ylim[0]

    dot_diam_in = 0.072  # crisp Nature/Prism circle diameter
    sep_x = dot_diam_in * (x_span / ax_w_in)
    sep_y = dot_diam_in * (y_span / ax_h_in)

    # Scale marker area (pt^2) directly from dot_diam_in
    marker_diam_pt = dot_diam_in * 72.0 * 0.94
    marker_area = (marker_diam_pt / 2.0) ** 2 * np.pi

    for idx, vals in enumerate(groups):
        color = ctrl_color if idx % 2 == 0 else trt_color
        # Baseline groups sit compactly near 0; use clean symmetric packing
        if idx in (0, 1):
            xs, ys = _pack_beeswarm(vals, idx, sep_x * 0.88, sep_y * 0.88, max_half_width=0.39)
        else:
            xs, ys = _pack_beeswarm(vals, idx, sep_x * 0.96, sep_y * 0.96, max_half_width=0.41)

        # Clip bottom visually only gently on baseline without obscuring axis
        ax.scatter(
            xs,
            ys,
            s=marker_area,
            c=color,
            marker="o",
            edgecolors=color,
            linewidths=0.15,
            zorder=3,
            clip_on=True,
        )

        # Mean ± SD error bar overlay
        mu = float(np.mean(vals))
        sd = float(np.std(vals, ddof=1))
        lo = max(0.0, mu - sd)
        hi = mu + sd
        bar_col = "#111111"

        # Vertical SD stem
        ax.plot([idx, idx], [lo, hi], color=bar_col, lw=1.65, solid_capstyle="butt", zorder=5)
        # Upper and lower caps
        cap_hw = 0.165
        ax.plot([idx - cap_hw, idx + cap_hw], [hi, hi], color=bar_col, lw=1.65, zorder=5)
        ax.plot([idx - cap_hw, idx + cap_hw], [lo, lo], color=bar_col, lw=1.65, zorder=5)
        # Horizontal mean bar
        mean_hw = 0.275
        ax.plot([idx - mean_hw, idx + mean_hw], [mu, mu], color=bar_col, lw=1.85, zorder=6)

    # Significance brackets matching reference layout
    brk_col = "#111111"
    # Pair 2: 0.5 h (P = 0.8598)
    y_b1 = 62.6
    tick_h = 1.45
    ax.plot(
        [1.70, 1.70, 3.30, 3.30],
        [y_b1 - tick_h, y_b1, y_b1, y_b1 - tick_h],
        color=brk_col,
        lw=1.35,
        clip_on=False,
        zorder=4,
    )
    ax.text(
        2.50,
        y_b1 + 1.5,
        r"$P$ = 0.8598",
        ha="center",
        va="bottom",
        fontsize=12.6,
        color=brk_col,
        clip_on=False,
    )

    # Pair 3: 6 h (P < 0.0001)
    y_b2 = 38.6
    ax.plot(
        [3.70, 3.70, 5.30, 5.30],
        [y_b2 - tick_h, y_b2, y_b2, y_b2 - tick_h],
        color=brk_col,
        lw=1.35,
        clip_on=False,
        zorder=4,
    )
    ax.text(
        4.50,
        y_b2 + 1.5,
        r"$P$ < 0.0001",
        ha="center",
        va="bottom",
        fontsize=12.6,
        color=brk_col,
        clip_on=False,
    )

    # Clean GraphPad-style L-shaped axes anchored at y=0
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(brk_col)
    ax.spines["left"].set_linewidth(1.55)
    ax.spines["left"].set_bounds(0, 60)
    ax.spines["left"].set_position(("data", xlim[0]))
    ax.spines["bottom"].set_color(brk_col)
    ax.spines["bottom"].set_linewidth(1.55)
    ax.spines["bottom"].set_position(("data", 0))
    ax.spines["bottom"].set_bounds(xlim[0], xlim[1])

    # Y ticks & label
    ax.set_yticks([0, 10, 20, 30, 40, 50, 60])
    ax.tick_params(axis="y", which="major", length=5.0, width=1.5, colors=brk_col, labelsize=12.8, pad=4.5)
    ax.text(
        xlim[0] - 0.88,
        30.0,
        "响应偏移矩",
        rotation=90,
        ha="center",
        va="center",
        fontsize=13.8,
        color=brk_col,
        clip_on=False,
    )

    # X ticks positioned cleanly along the y=0 baseline
    ax.set_xticks([0, 1, 2, 3, 4, 5])
    ax.set_xticklabels(["", "", "", "", "", ""])
    ax.tick_params(axis="x", which="major", length=4.5, width=1.5, colors=brk_col, pad=2)

    # Rotated Chinese sub-group labels placed cleanly below y=0
    sub_labels = ["对照组", "处理组"] * 3
    for i, lbl in enumerate(sub_labels):
        ax.text(
            i + 0.16,
            -2.1,
            lbl,
            rotation=36,
            ha="right",
            va="top",
            fontsize=11.8,
            color=brk_col,
            clip_on=False,
        )

    # Bottom condition underlines and stage labels (aligned beneath each pair)
    stage_specs = [
        (-0.48, 1.18, "未加载"),
        (1.52, 3.18, "0.5 h"),
        (3.52, 5.18, "6 h"),
    ]
    y_line = -13.2
    for x0, x1, txt in stage_specs:
        ax.plot([x0, x1], [y_line, y_line], color=brk_col, lw=1.45, clip_on=False)
        ax.text(
            0.5 * (x0 + x1),
            y_line - 2.2,
            txt,
            ha="center",
            va="top",
            fontsize=12.0,
            color=brk_col,
            clip_on=False,
        )

    # Top title centered above the plot area
    fig.text(
        0.54,
        0.895,
        r"激励幅值 ($\mu\mathrm{m}$)",
        ha="center",
        va="center",
        fontsize=13.5,
        color=brk_col,
    )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = make_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
