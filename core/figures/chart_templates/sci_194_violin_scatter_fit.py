import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge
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


def _resolve_colors():
    """Return (panel_colors[3], violin_color, pie_bg, line_color, median_color, quartile_color)."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#888888"] * (4 - len(pal))
        panel_colors = [pal[0], pal[1], pal[2]]
        violin_color = matplotlib.colors.to_rgba(pal[3], alpha=0.45)
        pie_bg = "#E0E3E3"
        return panel_colors, violin_color, pie_bg, "#333333", "#1A1A1A", "#555555"

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        panel_colors = [
            matplotlib.colors.to_hex(cmap(0.20)),
            matplotlib.colors.to_hex(cmap(0.55)),
            matplotlib.colors.to_hex(cmap(0.82)),
        ]
        violin_color = cmap(0.72, alpha=0.40)
        pie_bg = "#E0E3E3"
        return panel_colors, violin_color, pie_bg, "#333333", "#1A1A1A", "#555555"

    # Exact reference palette (Nature composite panel)
    panel_colors = ["#2F3D8A", "#1F76BA", "#54AFDF"]
    violin_color = "#A6D7EF"
    pie_bg = "#E0E3E3"
    return panel_colors, violin_color, pie_bg, "#333333", "#1A1A1A", "#555555"


def _beeswarm_offsets(values, max_half_width=0.22, y_tol=18.0, x_step=0.145):
    """Deterministic compact swarm-style horizontal offsets matching reference density."""
    vals = np.asarray(values, dtype=float)
    n = len(vals)
    if n == 1:
        return np.zeros(1)
    order = np.argsort(vals)
    offsets = np.zeros(n)
    placed_x = []
    placed_y = []

    for idx in order:
        y = vals[idx]
        # Candidate offsets: center first, then symmetric pairs
        candidates = [0.0]
        for k in range(1, 5):
            sign = 1.0 if (len(placed_y) % 2 == 0) else -1.0
            candidates.append(sign * k * x_step)
            candidates.append(-sign * k * x_step)
        chosen = 0.0
        best_clearance = -1.0
        for cx in candidates:
            if abs(cx) > max_half_width + 1e-6:
                continue
            if not placed_y:
                chosen = cx
                break
            min_dist = min(
                np.hypot((cx - px) / x_step, (y - py) / y_tol)
                for px, py in zip(placed_x, placed_y)
            )
            if min_dist >= 0.92:
                chosen = cx
                break
            if min_dist > best_clearance:
                best_clearance = min_dist
                chosen = cx
        offsets[idx] = chosen
        placed_x.append(chosen)
        placed_y.append(y)
    return offsets


def _draw_violin(ax, x_center, values, fill_color, median_color, quartile_color,
                 max_width=0.40, bw_method=0.42):
    vals = np.asarray(values, dtype=float)
    n = len(vals)
    if n < 2:
        return

    y_min_val = float(np.min(vals))
    y_max_val = float(np.max(vals))
    span = max(y_max_val - y_min_val, 12.0)

    # Slight special case when two points are nearly identical (e.g. panel 3 tier 5)
    if span < 8.0:
        grid = np.linspace(max(0.0, y_min_val - 4.0), y_max_val + 4.0, 120)
        sigma = 2.6
        density = np.sum(np.exp(-0.5 * ((grid - vals[:, None]) / sigma) ** 2), axis=0)
        half_w = (density / density.max()) * (max_width * 0.42)
    else:
        std_val = np.std(vals, ddof=1) if n > 1 else 10.0
        # Use Silverman-like / custom bw so separated outliers show slender waists
        bw_abs = max(std_val * bw_method, 11.0)
        # Keep tight smooth lobes for low compact clusters
        if y_max_val < 110 and n >= 4:
            bw_abs = max(std_val * 0.56, 11.5)
        if y_max_val > 250 and n <= 10:
            bw_abs = 24.0
        if 160 < y_max_val < 220 and n >= 6:
            bw_abs = 14.0
        pad = bw_abs * 2.1
        y_lo = max(0.0, y_min_val - pad)
        y_hi = min(592.0, y_max_val + pad)
        grid = np.linspace(y_lo, y_hi, 320)
        kde = gaussian_kde(vals, bw_method=bw_abs / max(std_val, 1e-6))
        density = kde(grid)
        # Zero out negligible tails to match crisp detached islands (e.g. Panel 2, 2/3)
        d_max = float(density.max())
        half_w = (density / d_max) * max_width
        mask = density > (d_max * 0.015)

        # Fill contiguous segments separately so separated clusters look authentic
        if np.any(mask):
            idx = np.where(mask)[0]
            splits = np.where(np.diff(idx) > 1)[0] + 1
            for seg in np.split(idx, splits):
                if len(seg) < 3:
                    continue
                yg = grid[seg]
                hw = half_w[seg]
                ax.fill_betweenx(
                    yg, x_center - hw, x_center + hw,
                    facecolor=fill_color, edgecolor="none", zorder=2,
                )
        else:
            ax.fill_betweenx(
                grid, x_center - half_w, x_center + half_w,
                facecolor=fill_color, edgecolor="none", zorder=2,
            )

    if span < 8.0:
        ax.fill_betweenx(
            grid, x_center - half_w, x_center + half_w,
            facecolor=fill_color, edgecolor="none", zorder=2,
        )

    # Quartile (thin gray) & Median (thick dark) bars clipped to violin width
    q1, med, q3 = np.percentile(vals, [25, 50, 75])
    if span >= 8.0:
        for val_bar, col, lw in [
            (q1, quartile_color, 1.45),
            (q3, quartile_color, 1.45),
            (med, median_color, 2.75),
        ]:
            w_at = float(np.interp(val_bar, grid, half_w, left=0.14, right=0.14))
            w_bar = max(min(w_at, max_width * 0.96), 0.14)
            ax.plot(
                [x_center - w_bar, x_center + w_bar], [val_bar, val_bar],
                color=col, linewidth=lw, solid_capstyle="butt", zorder=3,
            )
    else:
        w_bar = 0.16
        ax.plot(
            [x_center - w_bar, x_center + w_bar], [med, med],
            color=median_color, linewidth=2.4, solid_capstyle="butt", zorder=3,
        )


def _draw_pie(fig, cx_fig, cy_fig, diam_h_fig, pct, slice_color, bg_color, text_pos):
    """Draw a publication-style pie chart with outline only on the colored wedge."""
    fig_w, fig_h = fig.get_size_inches()
    diam_w_fig = diam_h_fig * (fig_h / fig_w)
    ax_pie = fig.add_axes(
        [cx_fig - diam_w_fig / 2.0, cy_fig - diam_h_fig / 2.0, diam_w_fig, diam_h_fig],
        aspect="equal",
        zorder=5,
    )
    ax_pie.set_xlim(-1.08, 1.08)
    ax_pie.set_ylim(-1.08, 1.08)
    ax_pie.axis("off")

    theta1 = 90.0
    sweep = 360.0 * (pct / 100.0)
    theta2 = theta1 + sweep

    # Background light gray wedge (no outline)
    bg_wedge = Wedge(
        (0.0, 0.0), 1.0, theta2, theta1 + 360.0,
        facecolor=bg_color, edgecolor="none", linewidth=0.0, zorder=1,
    )
    ax_pie.add_patch(bg_wedge)

    # Colored slice with crisp dark border only on the active wedge
    fg_wedge = Wedge(
        (0.0, 0.0), 1.0, theta1, theta2,
        facecolor=slice_color, edgecolor="#1F1F1F", linewidth=1.35, zorder=2,
    )
    ax_pie.add_patch(fg_wedge)

    ax_pie.text(
        text_pos[0], text_pos[1], f"{pct}%",
        color="#FFFFFF", fontsize=14.0, fontweight="normal",
        ha="center", va="center", zorder=3,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "d00194.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    panel_colors, violin_color, pie_bg, line_color, median_color, quartile_color = _resolve_colors()

    # Desensitized tier labels (matching 1, 2/3, 4, 5, 6 structure)
    tier_labels = ["1", "2/3", "4", "5", "6"]

    # Digitized synthetic distributions matching 1:1 visual silhouettes & counts
    datasets = [
        # Panel 1: 总计 (70%)
        {
            "pct": 70,
            "pie_text_pos": (-0.50, 0.06),
            "bw": 0.42,
            "data": [
                [8, 22, 26, 28, 30, 32, 34, 36, 39, 45, 54, 96, 108],         # 1
                [4, 18, 20, 22, 24, 26, 28, 30, 33, 36, 48, 55, 58, 92],      # 2/3
                [4, 22, 30, 38],                                               # 4
                [12, 14, 15, 16, 18, 20, 22, 26, 40, 175],                    # 5
                [20, 28, 32, 60, 68, 95, 104, 130, 165, 348, 422, 456, 486],  # 6
            ],
        },
        # Panel 2: 子群 A (52%)
        {
            "pct": 52,
            "pie_text_pos": (-0.52, 0.02),
            "bw": 0.36,
            "data": [
                [36, 68, 86, 98],                                              # 1
                [10, 12, 13, 14, 16, 30, 58, 266, 290],                       # 2/3
                [18, 48, 78],                                                  # 4
                [8, 12, 13, 15, 18, 20, 22, 30, 193],                         # 5
                [16, 120, 135, 265],                                           # 6
            ],
        },
        # Panel 3: 子群 B (34%)
        {
            "pct": 34,
            "pie_text_pos": (-0.49, 0.16),
            "bw": 0.42,
            "data": [
                [12],                                                          # 1
                [4, 6, 8, 9, 10, 12, 26, 56, 72],                             # 2/3
                [5, 9, 12, 16],                                                # 4
                [9, 10],                                                       # 5
                [18],                                                          # 6
            ],
        },
    ]

    # Exact aspect ratio 1040 x 572 (ar = 1.818)
    fig = plt.figure(figsize=(10.4, 5.72), facecolor="#FFFFFF")

    # Single shared coordinate canvas spanning all 3 panels
    ax_left, ax_bottom, ax_width, ax_height = 0.144, 0.175, 0.806, 0.725
    ax = fig.add_axes([ax_left, ax_bottom, ax_width, ax_height])
    ax.set_facecolor("none")

    # Horizontal x layout for the 3 panels inside shared axis
    panel_offsets = [0.65, 6.35, 12.05]
    x_min_all = 0.0
    x_max_all = 16.95
    ax.set_xlim(x_min_all, x_max_all)
    ax.set_ylim(0, 600)

    # Configure y-axis spine (left) cleanly
    ax.spines["left"].set_color("#2A2A2A")
    ax.spines["left"].set_linewidth(1.05)
    ax.spines["left"].set_bounds(0, 600)
    ax.spines["right"].set_visible(False)
    ax.spines["top"].set_visible(False)
    ax.spines["bottom"].set_visible(False)

    ax.set_yticks([0, 200, 400, 600])
    ax.set_yticklabels(["0", "200", "400", "600"], fontsize=14.0, color="#111111")
    ax.tick_params(axis="y", direction="out", length=6.5, width=1.05, color="#2A2A2A", pad=7)
    ax.set_xticks([])

    # Y-axis label (desensitized Chinese)
    ax.set_ylabel("信号幅值 (pA)", fontsize=15.5, color="#111111", labelpad=14)

    # Top-left panel annotation ("Total" -> "总计")
    ax.text(
        0.24, 602, "总计",
        fontsize=14.5, color="#111111", ha="left", va="top", zorder=6,
    )

    # Continuous horizontal dashed reference lines across all 3 panels at y=200 and y=400
    dash_end = panel_offsets[2] + 4.45
    for y_ref in (200, 400):
        ax.plot(
            [x_min_all, dash_end], [y_ref, y_ref],
            color="#444444", linestyle=(0, (6.5, 4.0)), linewidth=0.98,
            zorder=1, clip_on=False,
        )

    # Vertical solid divider lines between Panel 1/2 and Panel 2/3
    for div_x in (5.50, 11.20):
        ax.plot(
            [div_x, div_x], [0, 600],
            color="#2A2A2A", linewidth=1.0, zorder=1, clip_on=False,
        )

    # Plot each of the 3 panels
    for p_idx, (p_info, p_off, p_col) in enumerate(zip(datasets, panel_offsets, panel_colors)):
        # Bottom axis segment for this panel (slight gap from y-axis on panel 1)
        x_seg_lo = p_off - 0.50
        x_seg_hi = p_off + 4.50
        ax.plot(
            [x_seg_lo, x_seg_hi], [0, 0],
            color=line_color, linewidth=0.95, solid_capstyle="butt",
            zorder=5, clip_on=False,
        )

        # Tier tick labels (no tick marks) & panel x-axis title
        for t_idx, lbl in enumerate(tier_labels):
            ax.text(
                p_off + t_idx, -18, lbl,
                fontsize=14.0, color="#111111", ha="center", va="top",
                clip_on=False,
            )
        ax.text(
            p_off + 2.0, -68, "层级",
            fontsize=14.5, color="#111111", ha="center", va="top",
            clip_on=False,
        )

        # Violins + summary lines + deterministic swarm dots
        for t_idx, vals in enumerate(p_info["data"]):
            xc = p_off + t_idx
            _draw_violin(
                ax, xc, vals,
                fill_color=violin_color,
                median_color=median_color,
                quartile_color=quartile_color,
                max_width=0.36,
                bw_method=p_info["bw"],
            )
            offsets = _beeswarm_offsets(
                vals,
                max_half_width=0.22 if len(vals) <= 6 else 0.25,
                y_tol=21.0,
                x_step=0.14 if len(vals) >= 10 else 0.17,
            )
            # Small visual polish for Panel 2 tier 6 (two middle dots flank median bar)
            if p_idx == 1 and t_idx == 4:
                offsets = np.array([-0.03, -0.22, 0.21, -0.02])
            # Small visual polish for Panel 3 tier 5 (two dots side by side)
            if p_idx == 2 and t_idx == 3:
                offsets = np.array([-0.21, 0.21])

            ax.scatter(
                xc + offsets, vals,
                s=72, color=p_col, edgecolors="none",
                zorder=4, clip_on=False,
            )

        # Top-centered pie chart positioned directly above tier "4" (center x = p_off + 2.0)
        cx_frac = ax_left + ((p_off + 2.0 - x_min_all) / (x_max_all - x_min_all)) * ax_width
        cy_data = 518.0
        cy_frac = ax_bottom + (cy_data / 600.0) * ax_height
        diam_h_frac = (186.0 / 600.0) * ax_height
        _draw_pie(
            fig, cx_frac, cy_frac, diam_h_frac,
            pct=p_info["pct"],
            slice_color=p_col,
            bg_color=pie_bg,
            text_pos=p_info["pie_text_pos"],
        )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
