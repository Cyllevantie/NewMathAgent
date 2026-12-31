import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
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


def _resolve_colors():
    has_discrete = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_discrete or cmap_name:
        if has_discrete:
            base = list(get_palette("auto"))
            if len(base) < 10:
                cmap = plt.get_cmap("tab10")
                base = base + [matplotlib.colors.to_hex(cmap(i % 10)) for i in range(10 - len(base))]
        else:
            cmap = plt.get_cmap(cmap_name)
            base = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, 10)]

        return {
            # Panels a & c
            "cty_purple": base[0],
            "lao_green": base[1],
            "co_blue": base[2],
            "ch4_orange": base[3],
            "co2_red": base[4],
            # Panels b & d
            "bar_lao": base[0],
            "bar_iso": base[1],
            "bar_par": base[2],
            # Panel e
            "e_c2c4_ol": base[0],
            "e_c5c10_lao": base[1],
            "e_c5c10_iso": base[2],
            "e_ch4": base[3],
            "e_c2c4_par": base[4],
            "e_c5c10_par": base[5],
            "e_other": base[6],
            "e_co2": base[7],
            "e_star": "#222222",
            # Panel f (10 bars + triangle)
            "f_bars": [base[i % len(base)] for i in range(10)],
            "f_tri": base[1],
            "f_leg_sq": base[6],
        }

    return {
        # Panels a & c (exact reference colors)
        "cty_purple": "#9A34E8",
        "lao_green": "#1B8A6B",
        "co_blue": "#1261B5",
        "ch4_orange": "#F4A61E",
        "co2_red": "#C93E3E",
        # Panels b & d
        "bar_lao": "#F5A81E",
        "bar_iso": "#C44538",
        "bar_par": "#1462B3",
        # Panel e
        "e_c2c4_ol": "#FEFD07",
        "e_c5c10_lao": "#F7A91D",
        "e_c5c10_iso": "#ED7317",
        "e_ch4": "#61B0F4",
        "e_c2c4_par": "#448FD8",
        "e_c5c10_par": "#0B569D",
        "e_other": "#8D959B",
        "e_co2": "#C43B3B",
        "e_star": "#3B3F44",
        # Panel f (10 bars descending)
        "f_bars": [
            "#F7941D",
            "#FFA726",
            "#FBB885",
            "#FDE2C8",
            "#B6D6FF",
            "#6BA6EC",
            "#1E55B0",
            "#9A82E8",
            "#6670B0",
            "#2B303A",
        ],
        "f_tri": "#008A00",
        "f_leg_sq": "#9D9FA2",
    }


def _style_axes(ax, show_right=False):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(show_right)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    if show_right:
        ax.spines["right"].set_linewidth(0.85)
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=3.5,
        width=0.8,
        labelsize=8.2,
        color="#111111",
        labelcolor="#111111",
    )


def _draw_axis_marker_strip(ax, side, y_positions, markers, colors, size=4.6, x_offset=None):
    """Draw tiny legend markers neatly alongside a y-axis label without Unicode glyphs."""
    if side == "left":
        x_pos = -0.118 if x_offset is None else x_offset
    else:
        x_pos = 1.135 if x_offset is None else x_offset
    for yp, mk, col in zip(y_positions, markers, colors):
        ax.plot(
            [x_pos],
            [yp],
            marker=mk,
            markersize=size,
            color=col,
            markeredgecolor=col,
            markeredgewidth=0.35,
            linestyle="none",
            transform=ax.transAxes,
            clip_on=False,
            zorder=10,
        )


def _make_panel_a_data():
    rng = np.random.default_rng(42)

    # Stage 1: 240 C (t = 7.5 to 16.0 h)
    t1 = np.array([7.5, 8.3, 9.5, 10.6, 11.8, 13.0, 14.2, 15.6])
    cty1 = np.array([5.52, 6.25, 7.62, 8.05, 8.12, 8.18, 8.23, 8.30])
    lao1 = np.array([34.0, 34.4, 38.2, 39.2, 41.2, 42.3, 43.4, 44.3])
    co1 = np.array([26.8, 34.0, 34.2, 34.6, 34.9, 35.1, 35.4, 35.6])
    ch4_1 = np.array([7.0, 5.4, 5.6, 5.7, 5.8, 5.9, 5.9, 6.0])
    co2_1 = np.array([4.5, 4.7, 5.0, 5.2, 5.4, 5.6, 5.8, 6.0])

    # Stage 2: 245 C (t = 16.8 to 28.0 h)
    t2 = np.linspace(16.8, 28.0, 10)
    cty2 = np.array([9.35, 9.38, 9.34, 9.32, 9.31, 9.30, 9.29, 9.28, 9.27, 9.28])
    lao2 = np.array([45.3, 45.7, 46.2, 46.5, 47.0, 47.2, 47.3, 47.4, 47.2, 47.5])
    co2_x = np.linspace(39.4, 40.9, 10) + rng.normal(0, 0.15, 10)
    co2_x[-1] = 40.9
    co_2 = co2_x
    ch4_2 = np.linspace(6.7, 6.9, 10)
    co2_2 = np.linspace(6.9, 7.4, 10)

    # Stage 3a: 250 C (t = 29.0 to 52.6 h)
    t3a = np.linspace(29.0, 52.6, 20)
    cty3a = np.linspace(10.18, 10.68, 20) + rng.normal(0, 0.04, 20)
    lao3a = np.linspace(46.8, 48.0, 20) + rng.normal(0, 0.45, 20)
    co_3a = np.linspace(44.4, 45.3, 20) + rng.normal(0, 0.18, 20)
    ch4_3a = np.linspace(7.2, 7.8, 20) + rng.normal(0, 0.08, 20)
    co2_3a = np.linspace(8.2, 8.9, 20) + rng.normal(0, 0.08, 20)

    # Gap around 53 - 58 h, Stage 3b: 250 C (t = 58.6 to 100.0 h)
    t3b = np.linspace(58.6, 100.0, 32)
    cty3b = np.linspace(10.72, 10.98, 32) + rng.normal(0, 0.03, 32)
    lao3b = np.linspace(48.0, 49.0, 32) + rng.normal(0, 0.65, 32)
    co_3b = np.linspace(45.6, 46.2, 32) + rng.normal(0, 0.18, 32)
    ch4_3b = np.linspace(8.0, 8.5, 32) + rng.normal(0, 0.08, 32)
    co2_3b = np.linspace(9.1, 9.6, 32) + rng.normal(0, 0.08, 32)

    return {
        "seg123a": (
            np.concatenate([t1, t2, t3a]),
            np.concatenate([cty1, cty2, cty3a]),
            np.concatenate([lao1, lao2, lao3a]),
            np.concatenate([co1, co_2, co_3a]),
            np.concatenate([ch4_1, ch4_2, ch4_3a]),
            np.concatenate([co2_1, co2_2, co2_3a]),
        ),
        "seg3b": (t3b, cty3b, lao3b, co_3b, ch4_3b, co2_3b),
    }


def _make_panel_c_data():
    rng = np.random.default_rng(108)
    t_early = np.linspace(2.0, 26.0, 24)
    t_late = np.linspace(27.5, 160.0, 74)
    t = np.concatenate([t_early, t_late])

    # Smooth asymptotic activation curves matching reference panel c
    cty = 100.8 - 79.0 * np.exp(-((t - 2.0) / 5.4)) - 13.5 * np.exp(-((t - 2.0) / 36.0))
    cty = np.clip(cty, 21.0, 101.2)
    cty[0] = 22.8
    cty += rng.normal(0, 0.18, len(t))

    co = 71.2 - 51.0 * np.exp(-((t - 2.0) / 6.2)) - 9.0 * np.exp(-((t - 2.0) / 40.0))
    co[0] = 20.5
    co += rng.normal(0, 0.14, len(t))

    lao = 42.3 + 9.2 * np.exp(-((t - 2.0) / 4.2))
    lao[0] = 51.5
    lao += rng.normal(0, 0.62, len(t))
    # Subtle dip mid-run as seen in ref
    lao -= 0.7 * np.exp(-(((t - 95.0) / 28.0) ** 2))

    co2 = 22.2 - 15.6 * np.exp(-((t - 2.0) / 6.5)) - 2.0 * np.exp(-((t - 2.0) / 42.0))
    co2[0] = 6.8
    co2 += rng.normal(0, 0.10, len(t))

    ch4 = 6.8 + 4.0 * np.exp(-((t - 2.0) / 2.8)) + 0.9 * (t / 160.0)
    ch4[0] = 10.7
    ch4 += rng.normal(0, 0.08, len(t))

    return t, cty, lao, co, ch4, co2


def _plot_carbon_bars(ax, lao, iso, par, colors, ylim, yticks, title_str, show_legend=True):
    bar_w = 0.27
    # C1: single blue paraffin bar centered at 1
    ax.bar([1.0], [par[0]], width=bar_w, color=colors["bar_par"], edgecolor="#111111", linewidth=0.65, zorder=3)

    # C2, C3: orange LAO + blue Paraffin (2 bars centered)
    for idx in (1, 2):
        c = idx + 1
        ax.bar(
            [c - bar_w / 2.0],
            [lao[idx]],
            width=bar_w,
            color=colors["bar_lao"],
            edgecolor="#111111",
            linewidth=0.65,
            zorder=3,
        )
        ax.bar(
            [c + bar_w / 2.0],
            [par[idx]],
            width=bar_w,
            color=colors["bar_par"],
            edgecolor="#111111",
            linewidth=0.65,
            zorder=3,
        )

    # C4 - C10: red Iso-olefin, orange LAO, blue Paraffin (3 bars centered)
    for idx in range(3, 10):
        c = idx + 1
        ax.bar(
            [c - bar_w],
            [iso[idx]],
            width=bar_w,
            color=colors["bar_iso"],
            edgecolor="#111111",
            linewidth=0.65,
            zorder=3,
        )
        ax.bar(
            [c],
            [lao[idx]],
            width=bar_w,
            color=colors["bar_lao"],
            edgecolor="#111111",
            linewidth=0.65,
            zorder=3,
        )
        ax.bar(
            [c + bar_w],
            [par[idx]],
            width=bar_w,
            color=colors["bar_par"],
            edgecolor="#111111",
            linewidth=0.65,
            zorder=3,
        )

    ax.set_xlim(0.38, 10.62)
    ax.set_xticks(range(1, 11))
    ax.set_ylim(*ylim)
    ax.set_yticks(yticks)
    ax.set_xlabel("碳数", fontsize=8.8, labelpad=4)
    ax.set_ylabel("选择性 (%)", fontsize=8.8, labelpad=4)
    ax.set_title(title_str, fontsize=8.8, loc="left", pad=6.5)
    _style_axes(ax, show_right=False)

    if show_legend:
        handles = [
            Patch(facecolor=colors["bar_lao"], edgecolor="#111111", linewidth=0.65, label="直链$\\alpha$-烯烃 (LAO)"),
            Patch(facecolor=colors["bar_iso"], edgecolor="#111111", linewidth=0.65, label="异构烯烃"),
            Patch(facecolor=colors["bar_par"], edgecolor="#111111", linewidth=0.65, label="烷烃"),
        ]
        ax.legend(
            handles=handles,
            loc="upper right",
            frameon=False,
            fontsize=8.0,
            handlelength=1.05,
            handleheight=0.95,
            handletextpad=0.5,
            labelspacing=0.42,
            borderaxespad=0.55,
        )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    colors = _resolve_colors()

    # Exact aspect ratio target: 2108 x 2147 => AR = 0.982
    fig = plt.figure(figsize=(10.0, 10.18), facecolor="#FFFFFF")

    # Precise manual axes layout to preserve Nature proportions and leave crisp room for rotated labels
    # Row 1 (a, b)
    ax_a = fig.add_axes([0.072, 0.728, 0.365, 0.222])
    ax_b = fig.add_axes([0.592, 0.728, 0.365, 0.222])
    # Row 2 (c, d)
    ax_c = fig.add_axes([0.072, 0.424, 0.365, 0.222])
    ax_d = fig.add_axes([0.592, 0.424, 0.365, 0.222])
    # Row 3 (e, f) - taller bottom margin for rotated catalyst labels, extra top space on e for 3-row legend
    ax_e = fig.add_axes([0.072, 0.118, 0.365, 0.205])
    ax_f = fig.add_axes([0.592, 0.118, 0.365, 0.228])

    # Panel labels (bold lowercase Nature style)
    panel_labels = [
        (0.015, 0.968, "a"),
        (0.535, 0.968, "b"),
        (0.015, 0.664, "c"),
        (0.535, 0.664, "d"),
        (0.015, 0.368, "e"),
        (0.535, 0.368, "f"),
    ]
    for px, py, ch in panel_labels:
        fig.text(px, py, ch, fontsize=11.8, fontweight="bold", ha="left", va="top", color="#111111")

    # ---------------- Panel a ----------------
    title_a = (
        r"$\mathrm{Mn}$-$\chi$-$\mathrm{Fe_5C_2}$   "
        r"$T$ = 250 °C, $P$ = 3.0 MPa, SV = 5,000 ml $\mathrm{g_{cat}^{-1}}$ $\mathrm{h^{-1}}$"
    )
    ax_a_r = ax_a.twinx()
    data_a = _make_panel_a_data()
    for seg_key in ("seg123a", "seg3b"):
        t, cty, lao, co, ch4, co2 = data_a[seg_key]
        ax_a_r.scatter(t, cty, s=16, marker="^", color=colors["cty_purple"], linewidths=0, zorder=4)
        ax_a.scatter(t, lao, s=13, marker="D", color=colors["lao_green"], linewidths=0, zorder=4)
        ax_a.scatter(t, co, s=15, marker="o", color=colors["co_blue"], linewidths=0, zorder=4)
        ax_a.scatter(t, ch4, s=16, marker="v", color=colors["ch4_orange"], linewidths=0, zorder=4)
        ax_a.scatter(t, co2, s=16, marker="h", color=colors["co2_red"], linewidths=0, zorder=4)

    ax_a.set_xlim(0, 100)
    ax_a.set_xticks([0, 20, 40, 60, 80, 100])
    ax_a.set_ylim(0, 100)
    ax_a.set_yticks([0, 20, 40, 60, 80, 100])
    ax_a_r.set_ylim(0, 14)
    ax_a_r.set_yticks([0, 2, 4, 6, 8, 10, 12, 14])

    ax_a.set_xlabel("反应时间 (h)", fontsize=8.8, labelpad=4)
    ax_a.set_ylabel("转化率或选择性 (%)", fontsize=8.8, labelpad=11)
    ax_a_r.set_ylabel(r"CTY ($10^{-6}\ \mathrm{mol_{CO}\ g_{cat}^{-1}\ s^{-1}}$)", fontsize=8.5, labelpad=11)
    ax_a.set_title(title_a, fontsize=8.6, loc="left", pad=6.5)

    _style_axes(ax_a, show_right=False)
    ax_a_r.spines["top"].set_visible(False)
    ax_a_r.spines["left"].set_visible(False)
    ax_a_r.spines["bottom"].set_visible(False)
    ax_a_r.spines["right"].set_linewidth(0.85)
    ax_a_r.tick_params(axis="y", direction="out", length=3.5, width=0.8, labelsize=8.2, color="#111111")

    # Temperature step annotations
    ax_a.text(11.0, 63.0, "240 °C", fontsize=7.9, ha="center", va="bottom", color="#111111")
    ax_a.text(22.5, 70.5, "245 °C", fontsize=7.9, ha="center", va="bottom", color="#111111")
    ax_a.text(36.5, 79.0, "250 °C", fontsize=7.9, ha="center", va="bottom", color="#111111")

    # Stacked axis-side marker icons (matches Nature style without Unicode glyphs)
    _draw_axis_marker_strip(
        ax_a,
        "left",
        [0.10, 0.16, 0.22, 0.28],
        ["h", "v", "o", "D"],
        [colors["co2_red"], colors["ch4_orange"], colors["co_blue"], colors["lao_green"]],
        size=4.5,
        x_offset=-0.128,
    )
    _draw_axis_marker_strip(ax_a, "right", [0.16], ["^"], [colors["cty_purple"]], size=4.6, x_offset=1.132)

    leg_handles_ac = [
        Line2D([0], [0], marker="^", color="none", markerfacecolor=colors["cty_purple"], markeredgecolor=colors["cty_purple"], markersize=5.2, label="CO CTY"),
        Line2D([0], [0], marker="D", color="none", markerfacecolor=colors["lao_green"], markeredgecolor=colors["lao_green"], markersize=4.6, label=r"$\mathrm{C_2}$–$\mathrm{C_{10}}$ LAO"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=colors["co_blue"], markeredgecolor=colors["co_blue"], markersize=4.8, label="CO"),
        Line2D([0], [0], marker="v", color="none", markerfacecolor=colors["ch4_orange"], markeredgecolor=colors["ch4_orange"], markersize=5.0, label=r"$\mathrm{CH_4}$"),
        Line2D([0], [0], marker="h", color="none", markerfacecolor=colors["co2_red"], markeredgecolor=colors["co2_red"], markersize=5.2, label=r"$\mathrm{CO_2}$"),
    ]
    ax_a.legend(
        handles=leg_handles_ac,
        loc="upper left",
        bbox_to_anchor=(0.01, 0.995),
        ncol=5,
        frameon=False,
        fontsize=7.3,
        handletextpad=0.18,
        columnspacing=0.65,
        borderaxespad=0.2,
    )

    # ---------------- Panel b ----------------
    lao_b = [0.0, 9.15, 14.55, 9.50, 6.55, 4.28, 2.82, 1.88, 1.02, 0.78]
    iso_b = [0.0, 0.0, 0.0, 2.25, 1.92, 1.62, 1.42, 0.62, 0.48, 0.36]
    par_b = [8.00, 2.82, 2.95, 2.68, 2.50, 2.00, 1.22, 0.88, 0.62, 0.48]
    _plot_carbon_bars(ax_b, lao_b, iso_b, par_b, colors, (0, 16), [0, 2, 4, 6, 8, 10, 12, 14, 16], title_a, show_legend=True)

    # ---------------- Panel c ----------------
    title_c = (
        r"$\mathrm{Mn}$-$\chi$-$\mathrm{Fe_5C_2}$   "
        r"$T$ = 290 °C, $P$ = 2.5 MPa, SV = 30,000 ml $\mathrm{g_{cat}^{-1}}$ $\mathrm{h^{-1}}$"
    )
    ax_c_r = ax_c.twinx()
    t_c, cty_c, lao_c, co_c, ch4_c, co2_c = _make_panel_c_data()
    ax_c_r.scatter(t_c, cty_c, s=11, marker="^", color=colors["cty_purple"], linewidths=0, zorder=4)
    ax_c.scatter(t_c, lao_c, s=9.5, marker="D", color=colors["lao_green"], linewidths=0, zorder=4)
    ax_c.scatter(t_c, co_c, s=10.5, marker="o", color=colors["co_blue"], linewidths=0, zorder=4)
    ax_c.scatter(t_c, ch4_c, s=11, marker="v", color=colors["ch4_orange"], linewidths=0, zorder=4)
    ax_c.scatter(t_c, co2_c, s=11, marker="h", color=colors["co2_red"], linewidths=0, zorder=4)

    ax_c.set_xlim(0, 160)
    ax_c.set_xticks([0, 20, 40, 60, 80, 100, 120, 140, 160])
    ax_c.set_ylim(0, 100)
    ax_c.set_yticks([0, 20, 40, 60, 80, 100])
    ax_c_r.set_ylim(0, 120)
    ax_c_r.set_yticks([0, 20, 40, 60, 80, 100, 120])

    ax_c.set_xlabel("反应时间 (h)", fontsize=8.8, labelpad=4)
    ax_c.set_ylabel("转化率或选择性 (%)", fontsize=8.8, labelpad=11)
    ax_c_r.set_ylabel(r"CTY ($10^{-6}\ \mathrm{mol_{CO}\ g_{cat}^{-1}\ s^{-1}}$)", fontsize=8.5, labelpad=11)
    ax_c.set_title(title_c, fontsize=8.6, loc="left", pad=6.5)

    _style_axes(ax_c, show_right=False)
    ax_c_r.spines["top"].set_visible(False)
    ax_c_r.spines["left"].set_visible(False)
    ax_c_r.spines["bottom"].set_visible(False)
    ax_c_r.spines["right"].set_linewidth(0.85)
    ax_c_r.tick_params(axis="y", direction="out", length=3.5, width=0.8, labelsize=8.2, color="#111111")

    _draw_axis_marker_strip(
        ax_c,
        "left",
        [0.10, 0.16, 0.22, 0.28],
        ["h", "v", "o", "D"],
        [colors["co2_red"], colors["ch4_orange"], colors["co_blue"], colors["lao_green"]],
        size=4.5,
        x_offset=-0.128,
    )
    _draw_axis_marker_strip(ax_c, "right", [0.16], ["^"], [colors["cty_purple"]], size=4.6, x_offset=1.132)

    ax_c.legend(
        handles=leg_handles_ac,
        loc="upper left",
        bbox_to_anchor=(0.01, 0.995),
        ncol=5,
        frameon=False,
        fontsize=7.3,
        handletextpad=0.18,
        columnspacing=0.65,
        borderaxespad=0.2,
    )

    # ---------------- Panel d ----------------
    lao_d = [0.0, 6.55, 12.35, 7.95, 5.25, 3.38, 2.22, 1.84, 1.16, 1.02]
    iso_d = [0.0, 0.0, 0.0, 2.02, 2.18, 2.04, 1.60, 1.04, 0.62, 0.34]
    par_d = [7.60, 2.98, 1.68, 1.55, 1.45, 1.12, 0.90, 0.78, 0.72, 0.70]
    _plot_carbon_bars(ax_d, lao_d, iso_d, par_d, colors, (0, 14), [0, 2, 4, 6, 8, 10, 12, 14], title_c, show_legend=True)

    # ---------------- Panel e ----------------
    labels_e = [
        r"$\mathrm{Mn}$-$\chi$-$\mathrm{Fe_5C_2}$" + "\n" + r"(250 °C, 5,000 $\mathrm{h^{-1}}$)",
        r"$\mathrm{Mn}$-$\chi$-$\mathrm{Fe_5C_2}$" + "\n" + r"(290 °C, 30,000 $\mathrm{h^{-1}}$)",
        r"$\mathrm{Mn}$-$\chi$-$\mathrm{Fe_5C_2}$" + "\n" + r"(290 °C, 60,000 $\mathrm{h^{-1}}$)",
        r"$\mathrm{Na_2S}$-$\mathrm{Fe}$-CNF" + "\n" + r"(340 °C)$^{13}$",
        r"FeMn@Si" + "\n" + r"(320 °C)$^{15}$",
        r"$\mathrm{Mn}$-$\mathrm{Na}$-$\mathrm{CO_2C}$" + "\n" + r"(250 °C)$^{19}$",
        r"$\mathrm{CO_1Mn_3}$-$\mathrm{Na_2S}$" + "\n" + r"(240 °C)$^{20}$",
        r"$\mathrm{CO_1Mn_3}$-$\mathrm{Na_2S}$" + "\n" + r"(280 °C)$^{20}$",
        r"$\mathrm{Fe}$-$\mathrm{Al_2O_3}$ (SCP)" + "\n" + r"(500 °C)$^{14}$",
    ]
    x_e = np.arange(len(labels_e))
    bar_w_e = 0.74

    c2c4_ol = np.array([33.8, 29.5, 27.6, 30.0, 26.8, 16.5, 31.2, 16.8, 25.0])
    c5c10_lao = np.array([25.0, 19.8, 23.0, 0.5, 22.8, 0.6, 0.4, 0.4, 0.2])
    c5c10_iso = np.array([1.0, 2.2, 3.0, 0.0, 2.2, 0.3, 0.0, 0.0, 0.0])
    ch4_e = np.array([8.0, 6.8, 6.8, 11.2, 7.2, 4.5, 9.8, 18.8, 22.0])
    c2c4_par = np.array([8.5, 5.7, 6.8, 1.5, 6.5, 0.8, 0.8, 3.8, 11.8])
    c5c10_par = np.array([7.5, 7.2, 5.8, 0.0, 7.8, 0.0, 0.0, 0.0, 0.0])
    other_hc = np.array([9.0, 7.0, 6.2, 14.8, 13.5, 30.8, 54.6, 22.5, 0.0])
    co2_neg = np.array([-7.2, -21.8, -20.8, -42.0, -13.2, -46.5, -3.2, -21.0, -41.0])
    cty_star = np.array([10.8, 100.0, 148.0, 3.5, 9.0, 3.0, 5.5, 4.2, 7.0])

    bottom = np.zeros(len(labels_e))
    stack_specs = [
        (c2c4_ol, colors["e_c2c4_ol"]),
        (c5c10_lao, colors["e_c5c10_lao"]),
        (c5c10_iso, colors["e_c5c10_iso"]),
        (ch4_e, colors["e_ch4"]),
        (c2c4_par, colors["e_c2c4_par"]),
        (c5c10_par, colors["e_c5c10_par"]),
        (other_hc, colors["e_other"]),
    ]
    for vals, col in stack_specs:
        ax_e.bar(x_e, vals, width=bar_w_e, bottom=bottom, color=col, edgecolor="none", zorder=3)
        bottom = bottom + vals

    ax_e.bar(x_e, co2_neg, width=bar_w_e, color=colors["e_co2"], edgecolor="none", zorder=3)
    ax_e.axhline(0, color="#111111", linewidth=0.75, zorder=4)

    ax_e_r = ax_e.twinx()
    ax_e_r.scatter(x_e, cty_star, s=46, marker="*", color=colors["e_star"], linewidths=0.35, edgecolors=colors["e_star"], zorder=6)

    ax_e.set_xlim(-0.75, len(labels_e) - 0.15)
    ax_e.set_xticks(x_e)
    ax_e.set_xticklabels(labels_e, rotation=90, ha="center", va="top", fontsize=7.1)
    ax_e.set_ylim(-50, 100)
    ax_e.set_yticks([-40, -20, 0, 20, 40, 60, 80, 100])
    ax_e_r.set_ylim(-90, 180)
    ax_e_r.set_yticks([-60, -30, 0, 30, 60, 90, 120, 150, 180])

    ax_e.set_ylabel("碳基选择性 (%)", fontsize=8.8, labelpad=6)
    ax_e_r.set_ylabel(r"CO CTY ($\mu\mathrm{mol\ g_{cat}^{-1}\ s^{-1}}$)", fontsize=8.5, labelpad=11)

    _style_axes(ax_e, show_right=False)
    ax_e_r.spines["top"].set_visible(False)
    ax_e_r.spines["left"].set_visible(False)
    ax_e_r.spines["bottom"].set_visible(False)
    ax_e_r.spines["right"].set_linewidth(0.85)
    ax_e_r.tick_params(axis="y", direction="out", length=3.5, width=0.8, labelsize=8.2, color="#111111")

    _draw_axis_marker_strip(ax_e, "right", [0.22], ["*"], [colors["e_star"]], size=6.0, x_offset=1.132)

    leg_handles_e = [
        Patch(facecolor=colors["e_c2c4_ol"], edgecolor="none", label=r"$\mathrm{C_2}$–$\mathrm{C_4}$ 烯烃"),
        Patch(facecolor=colors["e_ch4"], edgecolor="none", label=r"$\mathrm{CH_4}$"),
        Patch(facecolor=colors["e_other"], edgecolor="none", label="其他烃类"),
        Patch(facecolor=colors["e_c5c10_lao"], edgecolor="none", label=r"$\mathrm{C_5}$–$\mathrm{C_{10}}$ LAO"),
        Patch(facecolor=colors["e_c2c4_par"], edgecolor="none", label=r"$\mathrm{C_2}$–$\mathrm{C_4}$ 烷烃"),
        Patch(facecolor=colors["e_co2"], edgecolor="none", label=r"$\mathrm{CO_2}$"),
        Patch(facecolor=colors["e_c5c10_iso"], edgecolor="none", label=r"$\mathrm{C_5}$–$\mathrm{C_{10}}$ 异构烯烃"),
        Patch(facecolor=colors["e_c5c10_par"], edgecolor="none", label=r"$\mathrm{C_5}$–$\mathrm{C_{10}}$ 烷烃"),
        Line2D([0], [0], marker="*", color="none", markerfacecolor=colors["e_star"], markeredgecolor=colors["e_star"], markersize=7.0, label="CO CTY"),
    ]
    ax_e.legend(
        handles=leg_handles_e,
        loc="lower left",
        bbox_to_anchor=(-0.01, 1.025),
        ncol=3,
        frameon=False,
        fontsize=7.3,
        handlelength=1.45,
        handleheight=0.88,
        handletextpad=0.42,
        columnspacing=1.25,
        labelspacing=0.32,
        borderaxespad=0.1,
    )

    # ---------------- Panel f ----------------
    labels_f = [
        r"$\mathrm{Mn}$-$\chi$-$\mathrm{Fe_5C_2}$" + "\n" + r"(320 °C, 60,000 $\mathrm{h^{-1}}$)",
        r"$\mathrm{Mn}$-$\chi$-$\mathrm{Fe_5C_2}$" + "\n" + r"(290 °C, 60,000 $\mathrm{h^{-1}}$)",
        r"$\mathrm{Mn}$-$\chi$-$\mathrm{Fe_5C_2}$" + "\n" + r"(290 °C, 30,000 $\mathrm{h^{-1}}$)",
        r"$\mathrm{Mn}$-$\chi$-$\mathrm{Fe_5C_2}$" + "\n" + r"(250 °C, 5,000 $\mathrm{h^{-1}}$)",
        r"FeMn@Si" + "\n" + r"(320 °C)$^{15}$",
        r"$\mathrm{Fe}$-$\mathrm{Al_2O_3}$ (SCP)" + "\n" + r"(500 °C)$^{14}$",
        r"$\mathrm{CO_1Mn_3}$-$\mathrm{Na_2S}$" + "\n" + r"(240 °C)$^{20}$",
        r"$\mathrm{Na_2S}$-$\mathrm{Fe}$-CNF" + "\n" + r"(340 °C)$^{13}$",
        r"$\mathrm{CO_1Mn_3}$-$\mathrm{Na_2S}$" + "\n" + r"(280 °C)$^{20}$",
        r"$\mathrm{Mn}$-$\mathrm{Na}$-$\mathrm{CO_2C}$" + "\n" + r"(250 °C)$^{19}$",
    ]
    x_f = np.arange(len(labels_f))
    cty_f = np.array([73.5, 65.2, 42.0, 5.2, 3.8, 1.7, 1.6, 1.2, 0.9, 0.6])
    sel_f = np.array([28.8, 43.8, 42.5, 49.2, 44.2, 26.0, 29.5, 30.8, 17.8, 17.5])

    ax_f.bar(
        x_f,
        cty_f,
        width=0.70,
        color=colors["f_bars"],
        edgecolor="#111111",
        linewidth=0.78,
        zorder=3,
    )
    ax_f_r = ax_f.twinx()
    ax_f_r.scatter(
        x_f,
        sel_f,
        s=52,
        marker="^",
        color=colors["f_tri"],
        edgecolor=colors["f_tri"],
        linewidths=0.35,
        zorder=5,
    )

    ax_f.set_xlim(-0.78, len(labels_f) - 0.12)
    ax_f.set_xticks(x_f)
    ax_f.set_xticklabels(labels_f, rotation=90, ha="center", va="top", fontsize=7.1)
    ax_f.set_ylim(0, 80)
    ax_f.set_yticks([0, 10, 20, 30, 40, 50, 60, 70, 80])
    ax_f_r.set_ylim(0, 80)
    ax_f_r.set_yticks([0, 20, 40, 60, 80])

    ax_f.set_ylabel(r"目标 LAO CTY ($\mu\mathrm{mol\ g_{cat}^{-1}\ s^{-1}}$)", fontsize=8.5, labelpad=11)
    ax_f_r.set_ylabel("碳基目标 LAO 选择性 (%)", fontsize=8.5, labelpad=11)

    _style_axes(ax_f, show_right=False)
    ax_f_r.spines["top"].set_visible(False)
    ax_f_r.spines["left"].set_visible(False)
    ax_f_r.spines["bottom"].set_visible(False)
    ax_f_r.spines["right"].set_linewidth(0.85)
    ax_f_r.tick_params(axis="y", direction="out", length=3.5, width=0.8, labelsize=8.2, color="#111111")

    _draw_axis_marker_strip(ax_f, "left", [0.14], ["s"], [colors["f_leg_sq"]], size=4.6, x_offset=-0.128)
    _draw_axis_marker_strip(ax_f, "right", [0.14], ["^"], [colors["f_tri"]], size=4.8, x_offset=1.132)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
