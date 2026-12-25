import os
import sys
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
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
    default_colors = ["#FFC311", "#17B2EA", "#C077DB", "#72C37C"]
    if os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip():
        pal = list(get_palette("auto"))
        if len(pal) >= 4:
            return pal[:4]
    if os.environ.get("NMA_FIG_CMAP", "").strip():
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
        return [matplotlib.colors.to_hex(cmap(v)) for v in (0.15, 0.38, 0.65, 0.88)]
    return default_colors


def _sym_log_pos(vals, base_floor=10.0):
    arr = np.asarray(vals, dtype=float)
    out = np.zeros_like(arr)
    pos = arr > 0
    neg = arr < 0
    out[pos] = np.maximum(0.0, np.log10(np.maximum(arr[pos], base_floor)) - np.log10(base_floor))
    out[neg] = -np.maximum(0.0, np.log10(np.maximum(-arr[neg], base_floor)) - np.log10(base_floor))
    return out


def _draw_axis_break(ax, x=0.0):
    """Draw a crisp double-slash axis break mark '//' on the bottom spine at data x=0."""
    trans = ax.get_xaxis_transform()
    dx = 0.015
    dy = 0.032
    # White gap on the bottom spine
    ax.plot([x - 0.11, x + 0.11], [0, 0], transform=trans, color="#FFFFFF",
            linewidth=2.8, clip_on=False, zorder=6)
    for shift in (-0.075, 0.075):
        ax.plot([x + shift - dx * 5.0, x + shift + dx * 5.0], [-dy, dy],
                transform=trans, color="#1F1F1F", linewidth=0.95, clip_on=False, zorder=7)


def build_figure(out_png: Path):
    colors = _resolve_colors()
    c_econ_u, c_clim_u, c_econ_c, c_clim_c = colors

    years = np.array([2020, 2025, 2030, 2035, 2040, 2045, 2050, 2055, 2060])
    bar_h = 3.1

    # Row 1: Unit net economic benefits (US$ per t)
    row1_data = [
        # a
        (np.array([-1160, -720, -370, -170, 50, 200, 380, 590, 910], dtype=float),
         np.array([0, 0, 0, 0, 22, 48, 75, 105, 185], dtype=float),
         np.array([0, 0, 0, 0, 22, 45, 72, 105, 265], dtype=float)),
        # b
        (np.array([-1160, -710, -370, -135, 80, 315, 580, 910, 1380], dtype=float),
         np.array([0, 0, 0, 0, 22, 55, 95, 135, 230], dtype=float),
         np.array([0, 0, 0, 0, 22, 55, 105, 185, 345], dtype=float)),
        # c
        (np.array([-1160, -715, -365, -105, 130, 380, 660, 1020, 1500], dtype=float),
         np.array([0, 0, 0, 0, 25, 55, 90, 140, 245], dtype=float),
         np.array([0, 0, 0, 0, 25, 65, 105, 200, 375], dtype=float)),
        # d
        (np.array([-1160, -715, -360, -90, 115, 315, 520, 800, 1170], dtype=float),
         np.array([0, 0, 0, 0, 25, 50, 75, 120, 190], dtype=float),
         np.array([0, 0, 0, 0, 25, 55, 85, 150, 265], dtype=float)),
    ]

    # Row 2: Unit climate benefits (t CO2 equiv. per t), origin at x=3
    row2_data = [
        # e
        (np.array([3.80, 3.85, 3.90, 3.95, 4.00, 4.06, 4.11, 4.13, 4.15]),
         np.array([0.02, 0.03, 0.05, 0.08, 0.12, 0.17, 0.21, 0.23, 0.25]),
         np.array([0.02, 0.05, 0.10, 0.17, 0.25, 0.32, 0.37, 0.38, 0.38])),
        # f
        (np.array([3.80, 3.88, 3.98, 4.24, 4.65, 5.05, 5.42, 5.65, 5.88]),
         np.array([0.02, 0.05, 0.08, 0.14, 0.22, 0.28, 0.33, 0.35, 0.38]),
         np.array([0.02, 0.08, 0.15, 0.26, 0.35, 0.42, 0.48, 0.50, 0.54])),
        # g
        (np.array([3.82, 3.95, 4.28, 4.68, 5.18, 5.62, 5.95, 6.18, 6.32]),
         np.array([0.02, 0.06, 0.10, 0.16, 0.22, 0.28, 0.32, 0.35, 0.38]),
         np.array([0.02, 0.10, 0.20, 0.30, 0.42, 0.52, 0.56, 0.58, 0.60])),
        # h
        (np.array([3.80, 3.85, 3.88, 3.74, 3.95, 3.96, 4.18, 4.30, 4.40]),
         np.array([0.02, 0.04, 0.06, 0.10, 0.14, 0.16, 0.18, 0.20, 0.22]),
         np.array([0.02, 0.05, 0.10, 0.20, 0.24, 0.26, 0.26, 0.26, 0.26])),
    ]

    # Row 3: Cumulative net economic benefits (million US$), piecewise symlog with ±10 -> 0
    row3_data = [
        # i (val, lo_val, hi_val)
        (np.array([-36, -340, -820, -1120, 300, 3700, 26000, 108000, 275000], dtype=float),
         np.array([-36, -340, -820, -1120, 82, 2700, 20000, 84000, 205000], dtype=float),
         np.array([-36, -340, -820, -1120, 520, 5000, 34000, 142000, 375000], dtype=float)),
        # j
        (np.array([-36, -340, -820, -760, 1650, 13500, 60000, 175000, 385000], dtype=float),
         np.array([-36, -340, -820, -900, 1300, 10800, 47000, 138000, 295000], dtype=float),
         np.array([-36, -340, -820, -640, 2050, 17200, 79000, 225000, 510000], dtype=float)),
        # k
        (np.array([-36, -340, -790, -115, 1900, 15200, 66000, 195000, 425000], dtype=float),
         np.array([-36, -340, -790, -270, 1520, 12100, 52000, 152000, 330000], dtype=float),
         np.array([-36, -340, -790, -95, 2320, 19200, 86000, 250000, 540000], dtype=float)),
        # l
        (np.array([-36, -340, -820, -850, 710, 9400, 48000, 155000, 355000], dtype=float),
         np.array([-36, -340, -820, -850, 410, 7300, 38000, 121000, 270000], dtype=float),
         np.array([-36, -340, -820, -850, 1080, 12200, 62000, 202000, 460000], dtype=float)),
    ]

    # Row 4: Cumulative climate benefits (Mt CO2 equiv.)
    row4_data = [
        # m
        (np.array([1, 4, 12, 32, 95, 225, 420, 720, 1080], dtype=float),
         np.array([0, 0, 1, 5, 18, 35, 65, 95, 130], dtype=float),
         np.array([0, 0, 3, 12, 30, 60, 120, 195, 340], dtype=float)),
        # n
        (np.array([1, 5, 16, 48, 145, 340, 680, 1200, 1800], dtype=float),
         np.array([0, 0, 2, 8, 25, 55, 100, 165, 230], dtype=float),
         np.array([0, 0, 4, 15, 45, 95, 180, 340, 600], dtype=float)),
        # o
        (np.array([1, 5, 18, 52, 155, 355, 720, 1250, 1840], dtype=float),
         np.array([0, 0, 2, 9, 28, 55, 105, 175, 240], dtype=float),
         np.array([0, 0, 4, 16, 45, 100, 190, 360, 620], dtype=float)),
        # p
        (np.array([1, 4, 14, 40, 118, 260, 520, 940, 1450], dtype=float),
         np.array([0, 0, 1, 6, 20, 40, 75, 135, 190], dtype=float),
         np.array([0, 0, 3, 12, 35, 70, 140, 260, 460], dtype=float)),
    ]

    fig = plt.figure(figsize=(8.6, 10.1), facecolor="#FFFFFF")

    # Explicit normalized layout matching reference (AR ≈ 0.851)
    # Columns matching measured spans: left ~0.072, width ~0.214, gap ~0.022
    col_lefts = [0.066, 0.303, 0.540, 0.777]
    col_w = 0.216
    row_bots = [0.838, 0.598, 0.376, 0.132]
    row_h = 0.144

    panel_letters = list("abcdefghijklmnop")
    edge_col = "#1F1F1F"
    err_kw = dict(ecolor="#222222", elinewidth=0.68, capsize=2.8, capthick=0.68, zorder=4)

    def _style_base_ax(ax, col_idx, letter):
        ax.set_ylim(2016.8, 2063.2)
        ax.set_yticks(years)
        if col_idx == 0:
            ax.set_yticklabels([str(y) for y in years], fontsize=8.3, color="#111111")
            ax.set_ylabel("年份", fontsize=9.0, labelpad=4, color="#111111")
        else:
            ax.set_yticklabels([])
        ax.tick_params(axis="y", direction="out", length=3.0, width=0.75, color="#1F1F1F", pad=2.5)
        ax.tick_params(axis="x", direction="out", length=3.0, width=0.75, color="#1F1F1F", pad=2.5)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.75)
        ax.spines["left"].set_color("#1F1F1F")
        ax.spines["bottom"].set_linewidth(0.75)
        ax.spines["bottom"].set_color("#1F1F1F")
        ax.text(-0.042, 1.018, letter, transform=ax.transAxes,
                fontsize=11.0, fontweight="bold", ha="left", va="bottom", color="#000000")

    # ---- Row 1: Unit net economic benefits ----
    for c in range(4):
        ax = fig.add_axes([col_lefts[c], row_bots[0], col_w, row_h])
        vals, elo, ehi = row1_data[c]
        ax.barh(years, vals, height=bar_h, color=c_econ_u,
                edgecolor=edge_col, linewidth=0.62, zorder=3)
        # Only plot error bars where nonzero
        mask = (elo > 0) | (ehi > 0)
        if mask.any():
            ax.errorbar(vals[mask], years[mask], xerr=[elo[mask], ehi[mask]],
                        fmt="none", **err_kw)
        ax.axvline(0, color="#1F1F1F", linewidth=0.75, zorder=2.5)
        ax.set_xlim(-2000, 2350)
        ax.set_xticks([-2000, -1000, 0, 1000, 2000])
        ax.set_xticklabels(["-2,000", "-1,000", "0", "1,000", "2,000"],
                           rotation=45, ha="right", fontsize=8.0, color="#111111")
        _style_base_ax(ax, c, panel_letters[c])
    fig.text(0.530, row_bots[0] - 0.056, "单位净经济效益（美元/吨）",
             ha="center", va="top", fontsize=9.2, color="#111111")

    # ---- Row 2: Unit climate benefits ----
    for c in range(4):
        ax = fig.add_axes([col_lefts[c], row_bots[1], col_w, row_h])
        vals, elo, ehi = row2_data[c]
        ax.barh(years, vals - 3.0, left=3.0, height=bar_h, color=c_clim_u,
                edgecolor=edge_col, linewidth=0.62, zorder=3)
        ax.errorbar(vals, years, xerr=[elo, ehi], fmt="none", **err_kw)
        ax.set_xlim(3.0, 9.0)
        ax.set_xticks([3, 4, 5, 6, 7, 8, 9])
        ax.set_xticklabels(["3", "4", "5", "6", "7", "8", "9"],
                           fontsize=8.2, color="#111111")
        _style_base_ax(ax, c, panel_letters[4 + c])
    fig.text(0.530, row_bots[1] - 0.038, r"单位气候效益（t $\mathrm{CO_2}$ 当量/t）",
             ha="center", va="top", fontsize=9.2, color="#111111")

    # ---- Row 3: Cumulative net economic benefits (broken symlog) ----
    for c in range(4):
        ax = fig.add_axes([col_lefts[c], row_bots[2], col_w, row_h])
        vals, lo_vals, hi_vals = row3_data[c]
        t_vals = _sym_log_pos(vals)
        t_lo = _sym_log_pos(lo_vals)
        t_hi = _sym_log_pos(hi_vals)
        ax.barh(years, t_vals, height=bar_h, color=c_econ_c,
                edgecolor=edge_col, linewidth=0.62, zorder=3)
        err_l = np.maximum(0.0, t_vals - t_lo)
        err_h = np.maximum(0.0, t_hi - t_vals)
        mask = (err_l > 1e-4) | (err_h > 1e-4)
        if mask.any():
            ax.errorbar(t_vals[mask], years[mask], xerr=[err_l[mask], err_h[mask]],
                        fmt="none", **err_kw)
        ax.axvline(0.0, color="#1F1F1F", linewidth=0.75, zorder=2.5)
        ax.set_xlim(-2.35, 4.75)
        ax.set_xticks([-2.0, -1.0, 1.0, 2.0, 3.0, 4.0])
        ax.set_xticklabels(["-1,000", "-100", "100", "1,000", "10,000", "100,000"],
                           rotation=64, ha="right", rotation_mode="anchor",
                           fontsize=6.4, color="#111111")
        _style_base_ax(ax, c, panel_letters[8 + c])
        ax.tick_params(axis="x", pad=3.5)
        _draw_axis_break(ax, x=0.0)
    fig.text(0.530, row_bots[2] - 0.068, "累计净经济效益（百万美元）",
             ha="center", va="top", fontsize=9.2, color="#111111")

    # ---- Row 4: Cumulative climate benefits ----
    for c in range(4):
        ax = fig.add_axes([col_lefts[c], row_bots[3], col_w, row_h])
        vals, elo, ehi = row4_data[c]
        ax.barh(years, vals, height=bar_h, color=c_clim_c,
                edgecolor=edge_col, linewidth=0.62, zorder=3)
        mask = (elo > 0) | (ehi > 0)
        if mask.any():
            ax.errorbar(vals[mask], years[mask], xerr=[elo[mask], ehi[mask]],
                        fmt="none", **err_kw)
        ax.set_xlim(0, 2800)
        ax.set_xticks([0, 700, 1400, 2100, 2800])
        ax.set_xticklabels(["0", "700", "1,400", "2,100", "2,800"],
                           rotation=45, ha="right", fontsize=8.0, color="#111111")
        _style_base_ax(ax, c, panel_letters[12 + c])
    fig.text(0.530, row_bots[3] - 0.056, r"累计气候效益（Mt $\mathrm{CO_2}$ 当量）",
             ha="center", va="top", fontsize=9.2, color="#111111")

    # ---- Bottom 2x2 Legend ----
    handles = [
        mpatches.Patch(facecolor=c_econ_u, edgecolor=edge_col, linewidth=0.7, label="单位净经济效益"),
        mpatches.Patch(facecolor=c_clim_u, edgecolor=edge_col, linewidth=0.7, label="单位气候效益"),
        mpatches.Patch(facecolor=c_econ_c, edgecolor=edge_col, linewidth=0.7, label="累计净经济效益"),
        mpatches.Patch(facecolor=c_clim_c, edgecolor=edge_col, linewidth=0.7, label="累计气候效益"),
    ]
    fig.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.53, 0.004),
        ncol=2,
        frameon=False,
        handlelength=2.1,
        handleheight=1.15,
        handletextpad=0.6,
        columnspacing=3.4,
        labelspacing=0.75,
        fontsize=8.9,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_path)
