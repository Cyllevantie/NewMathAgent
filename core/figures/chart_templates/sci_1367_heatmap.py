import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.legend_handler import HandlerBase
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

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


class _HandlerPointRange(HandlerBase):
    """Legend glyph matching a vertical confidence interval bar with a center dot."""

    def create_artists(self, legend, orig_handle, xdescent, ydescent, width, height, fontsize, trans):
        color = orig_handle.get_color()
        cx = xdescent + width * 0.5
        cy = ydescent + height * 0.5
        half_h = height * 0.92
        line = Line2D(
            [cx, cx],
            [cy - half_h, cy + half_h],
            color=color,
            linewidth=2.0,
            solid_capstyle="butt",
        )
        line.set_transform(trans)
        dot = Line2D(
            [cx],
            [cy],
            color=color,
            marker="o",
            markersize=5.6,
            markeredgewidth=0.0,
            linestyle="none",
        )
        dot.set_transform(trans)
        return [line, dot]


def _resolve_colors_and_cmap():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    default_obs = "#EE9A00"
    default_unobs = "#1224F8"
    default_stops = [
        (0.00, "#FFF4EC"),
        (0.10, "#FDE8D5"),
        (0.24, "#FACB9B"),
        (0.45, "#F98837"),
        (0.68, "#DC5714"),
        (0.86, "#B43705"),
        (1.00, "#872302"),
    ]
    default_cmap = LinearSegmentedColormap.from_list("rmse_orange", default_stops, N=256)

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            obs_color, unobs_color = pal[0], pal[1]
        elif len(pal) == 1:
            obs_color, unobs_color = pal[0], default_unobs
        else:
            obs_color, unobs_color = default_obs, default_unobs
        if env_cmap:
            cmap = plt.get_cmap(env_cmap)
        else:
            mid_color = pal[2] if len(pal) >= 3 else obs_color
            cmap = LinearSegmentedColormap.from_list(
                "rmse_recolor",
                [(0.0, "#F4F6FA"), (0.45, mid_color), (1.0, obs_color)],
                N=256,
            )
    else:
        obs_color = default_obs
        unobs_color = default_unobs
        cmap = plt.get_cmap(env_cmap) if env_cmap else default_cmap

    return obs_color, unobs_color, cmap


def build_figure():
    obs_color, unobs_color, rmse_cmap = _resolve_colors_and_cmap()

    # Figure aspect ratio matched to reference 800 x 499 (AR = 1.603)
    fig = plt.figure(figsize=(10.0, 6.24), facecolor="#FFFFFF")

    # Heatmap data: rows ordered bottom->top (y = 0.25, 0.50, 0.75),
    # cols ordered left->right (x = 0.25, 0.50, 0.75).
    rmse_observed = np.array(
        [
            [0.025, 0.015, 0.016],
            [0.014, 0.016, 0.021],
            [0.023, 0.060, 0.128],
        ],
        dtype=float,
    )
    rmse_unobserved = np.array(
        [
            [0.240, 0.017, 0.039],
            [0.021, 0.016, 0.018],
            [0.126, 0.129, 0.125],
        ],
        dtype=float,
    )
    vmin, vmax = 0.005, 0.242
    grid_centers = [0.25, 0.50, 0.75]
    tile_half = 0.125
    hm_lim = (0.088, 0.912)
    border_col = "#2B2B2B"
    strip_bg = "#E0E0E2"
    tile_edge = "#BFBEC1"

    # Left column: Panel A (two stacked faceted 3x3 heatmaps with strip headers)
    hm_left = 0.068
    hm_width = 0.274
    hm_height = 0.368
    strip_h = 0.047

    hm_specs = [
        (0.542, rmse_observed, "O（观测变量）", False),
        (0.098, rmse_unobserved, "X（未观测变量）", True),
    ]

    last_mappable = None
    for bottom, mat, strip_label, show_x in hm_specs:
        ax_hm = fig.add_axes([hm_left, bottom, hm_width, hm_height])
        ax_hm.set_facecolor("#FFFFFF")
        ax_hm.set_xlim(*hm_lim)
        ax_hm.set_ylim(*hm_lim)

        # Draw each cell as a bordered rectangle matching the subtle tile gaps and outer white padding
        for r, yc in enumerate(grid_centers):
            for c, xc in enumerate(grid_centers):
                norm_val = float(np.clip((mat[r, c] - vmin) / (vmax - vmin), 0.0, 1.0))
                rect = Rectangle(
                    (xc - tile_half, yc - tile_half),
                    tile_half * 2.0,
                    tile_half * 2.0,
                    facecolor=rmse_cmap(norm_val),
                    edgecolor=tile_edge,
                    linewidth=0.65,
                )
                ax_hm.add_patch(rect)

        ax_hm.set_yticks(grid_centers)
        ax_hm.set_yticklabels(["0.25", "0.50", "0.75"], fontsize=9.2, color="#333333")
        ax_hm.set_xticks(grid_centers)
        if show_x:
            ax_hm.set_xticklabels(["0.25", "0.50", "0.75"], fontsize=9.2, color="#333333")
            ax_hm.set_xlabel("X 的发生率（未观测）", fontsize=11.0, labelpad=6, color="#111111")
        else:
            ax_hm.set_xticklabels([])
            ax_hm.tick_params(axis="x", length=3.2, width=0.8, color="#333333", bottom=False)

        ax_hm.tick_params(
            axis="both",
            which="major",
            length=3.3,
            width=0.85,
            color="#333333",
            direction="out",
        )
        if not show_x:
            ax_hm.tick_params(axis="x", length=0)

        for sp in ax_hm.spines.values():
            sp.set_visible(True)
            sp.set_color(border_col)
            sp.set_linewidth(0.95)

        # Strip header directly attached above heatmap
        ax_st = fig.add_axes([hm_left, bottom + hm_height, hm_width, strip_h])
        ax_st.set_facecolor(strip_bg)
        ax_st.set_xticks([])
        ax_st.set_yticks([])
        for sp in ax_st.spines.values():
            sp.set_visible(True)
            sp.set_color(border_col)
            sp.set_linewidth(0.95)
        ax_st.text(
            0.5,
            0.5,
            strip_label,
            ha="center",
            va="center",
            fontsize=9.2,
            color="#1A1A1A",
            transform=ax_st.transAxes,
        )

    # Shared Y-axis label spanning both heatmaps in Panel A
    fig.text(
        0.019,
        0.528,
        "X 对 O 的交叉干扰强度",
        rotation=90,
        ha="center",
        va="center",
        fontsize=11.2,
        color="#111111",
    )

    # Colorbar between Panel A and right panels (matching reference centered placement)
    sm = plt.cm.ScalarMappable(
        norm=matplotlib.colors.Normalize(vmin=vmin, vmax=vmax),
        cmap=rmse_cmap,
    )
    sm.set_array([])
    last_mappable = sm

    cax = fig.add_axes([0.371, 0.365, 0.036, 0.278])
    cb = fig.colorbar(last_mappable, cax=cax, orientation="vertical")
    cb.outline.set_visible(False)
    cb_ticks = [0.05, 0.10, 0.15, 0.20]
    cb.set_ticks(cb_ticks)
    cb.set_ticklabels([f"{t:.2f}" for t in cb_ticks])
    cb.ax.tick_params(
        axis="y",
        labelsize=9.4,
        length=4.8,
        width=0.9,
        color="#FFFFFF",
        direction="in",
        pad=6,
        labelcolor="#1A1A1A",
    )
    # Matching left-side white inward notches on colorbar (ggplot2 guide_colorbar style)
    for t in cb_ticks:
        cax.plot([0.0, 0.16], [t, t], transform=cax.get_yaxis_transform(), color="#FFFFFF", linewidth=0.9)
    cax.set_title("RMSE", fontsize=11.8, pad=9, color="#111111", fontweight="normal")

    # Right column: Panels B, C, D (zone-wise point estimates with 95% confidence intervals)
    zones = ["区域 A", "区域 B", "区域 C", "区域 D", "区域 E"]
    x_pos = np.arange(len(zones), dtype=float)
    dodge = 0.115

    panels = [
        {
            "letter": "B",
            "bottom": 0.706,
            "ylabel": "通道 1 检出率",
            "legend_title": "通道 1 信号",
            "ylim": (-0.015, 0.388),
            "yticks": [0.0, 0.1, 0.2, 0.3],
            "yminor": [0.05, 0.15, 0.25, 0.35],
            "show_x": False,
            "obs": (
                [0.099, 0.049, 0.057, 0.268, 0.316],
                [0.062, 0.030, 0.030, 0.214, 0.268],
                [0.147, 0.073, 0.098, 0.324, 0.365],
            ),
            "unobs": (
                [0.102, 0.056, 0.048, 0.254, 0.307],
                [0.064, 0.035, 0.025, 0.205, 0.264],
                [0.155, 0.081, 0.086, 0.308, 0.354],
            ),
        },
        {
            "letter": "C",
            "bottom": 0.402,
            "ylabel": "通道 2 检出率",
            "legend_title": "通道 2 信号",
            "ylim": (-0.015, 0.495),
            "yticks": [0.0, 0.1, 0.2, 0.3, 0.4],
            "yminor": [0.05, 0.15, 0.25, 0.35, 0.45],
            "show_x": False,
            "obs": (
                [0.023, 0.075, 0.017, 0.073, 0.296],
                [0.008, 0.050, 0.004, 0.045, 0.250],
                [0.048, 0.105, 0.044, 0.108, 0.343],
            ),
            "unobs": (
                [0.393, 0.291, 0.238, 0.197, 0.202],
                [0.317, 0.232, 0.172, 0.140, 0.150],
                [0.471, 0.351, 0.310, 0.257, 0.256],
            ),
        },
        {
            "letter": "D",
            "bottom": 0.098,
            "ylabel": "通道 3 检出率",
            "legend_title": "通道 3 信号",
            "ylim": (-0.015, 0.460),
            "yticks": [0.0, 0.1, 0.2, 0.3, 0.4],
            "yminor": [0.05, 0.15, 0.25, 0.35, 0.45],
            "show_x": True,
            "obs": (
                [0.362, 0.338, 0.212, 0.183, 0.180],
                [0.289, 0.292, 0.153, 0.135, 0.139],
                [0.436, 0.385, 0.276, 0.235, 0.224],
            ),
            "unobs": (
                [0.275, 0.278, 0.200, 0.155, 0.165],
                [0.206, 0.230, 0.137, 0.108, 0.123],
                [0.350, 0.328, 0.274, 0.209, 0.211],
            ),
        },
    ]

    r_left = 0.526
    r_width = 0.328
    r_height = 0.251

    for p in panels:
        ax = fig.add_axes([r_left, p["bottom"], r_width, r_height])
        ax.set_facecolor("#FFFFFF")
        ax.set_xlim(-0.62, 4.62)
        ax.set_ylim(*p["ylim"])
        ax.set_axisbelow(True)

        # Crisp ggplot2 theme_bw major & minor gridlines
        ax.set_yticks(p["yticks"])
        ax.set_yticks(p["yminor"], minor=True)
        ax.set_xticks(x_pos)
        ax.grid(which="major", axis="both", color="#E2E2E4", linewidth=0.85, linestyle="-")
        ax.grid(which="minor", axis="y", color="#EFEFF1", linewidth=0.55, linestyle="-")

        # Draw intervals and point estimates (no caps)
        for series_key, offset, color, label in [
            ("obs", -dodge, obs_color, "观测组"),
            ("unobs", dodge, unobs_color, "未观测组"),
        ]:
            means, lows, highs = p[series_key]
            means_a = np.asarray(means, dtype=float)
            lows_a = np.asarray(lows, dtype=float)
            highs_a = np.asarray(highs, dtype=float)
            xs = x_pos + offset
            for xi, lo, hi in zip(xs, lows_a, highs_a):
                ax.plot([xi, xi], [lo, hi], color=color, linewidth=1.85, solid_capstyle="butt", zorder=3)
            ax.scatter(xs, means_a, s=34, color=color, edgecolors="none", zorder=4)

        ax.set_yticklabels([f"{y:.1f}" for y in p["yticks"]], fontsize=9.2, color="#333333")
        ax.set_ylabel(p["ylabel"], fontsize=10.6, labelpad=6, color="#111111")

        if p["show_x"]:
            ax.set_xticklabels(zones, fontsize=9.1, color="#222222")
        else:
            ax.set_xticklabels([])

        ax.tick_params(
            axis="both",
            which="major",
            length=3.3,
            width=0.85,
            color="#333333",
            direction="out",
        )
        ax.tick_params(axis="y", which="minor", length=0)

        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_color(border_col)
            sp.set_linewidth(0.95)

        # Panel-specific legend on the right matching ggplot2 layout
        h_obs = Line2D([0], [0], color=obs_color, label="观测组")
        h_unobs = Line2D([0], [0], color=unobs_color, label="未观测组")
        leg = ax.legend(
            handles=[h_obs, h_unobs],
            handler_map={Line2D: _HandlerPointRange()},
            title=p["legend_title"],
            loc="center left",
            bbox_to_anchor=(1.045, 0.50),
            frameon=False,
            fontsize=9.2,
            handlelength=1.4,
            handletextpad=0.8,
            labelspacing=1.05,
            borderaxespad=0.0,
        )
        leg.get_title().set_fontsize(10.5)
        leg.get_title().set_color("#111111")
        leg._legend_box.align = "left"

    # Bold panel tags A, B, C, D aligned cleanly to reference positions
    fig.text(0.012, 0.968, "A", fontsize=13.8, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.456, 0.968, "B", fontsize=13.8, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.456, 0.663, "C", fontsize=13.8, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.456, 0.359, "D", fontsize=13.8, fontweight="bold", ha="left", va="center", color="#111111")

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
