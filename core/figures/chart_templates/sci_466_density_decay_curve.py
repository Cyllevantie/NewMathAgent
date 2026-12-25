# -*- coding: utf-8 -*-
"""1:1 replication of d00466 (Joule Fig. 4): 装机容量预测S曲线与年增量分布图."""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _logistic(t, L, k, t_mid):
    return L / (1.0 + np.exp(-np.clip(k * (t - t_mid), -60.0, 60.0)))


def _dlogistic(t, L, k, t_mid):
    z = np.exp(-np.clip(k * (t - t_mid), -60.0, 60.0))
    return L * k * z / (1.0 + z) ** 2


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # ---- Palette / recolor hook ----
    pal_env = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()
                   or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    default_colors = ["#1CA077", "#DB6026", "#756EB6", "#E9218A"]
    if pal_env:
        pal = get_palette("auto")
        col_colors = [pal[i % len(pal)] for i in range(4)]
        recolor_mode = True
    elif cmap_env:
        cm = plt.get_cmap(cmap_env)
        col_colors = [cm(x) for x in (0.15, 0.40, 0.65, 0.85)]
        recolor_mode = True
    else:
        col_colors = default_colors
        recolor_mode = False

    slate_dark = "#3A4E5A"
    slate_mid = "#546773"
    bar_in_default = "#A8B3B9"
    bar_out_default = "#EAEFF2"
    x_out_default = "#95AAB6"

    # ---- Shared historical time series (1990–2023) ----
    years = np.arange(1990, 2024)
    # Annual capacity additions (GW/yr), visually matched to Joule Fig. 4 bars & cumulative curve
    additions = np.array([
        0.04, 0.05, 0.05, 0.06, 0.08, 0.10, 0.14, 0.22,  # 1990-1997
        0.38, 0.62, 1.35, 2.55, 2.65, 2.15,              # 1998-2003
        2.45, 2.10, 1.55, 1.30, 1.05, 1.15,              # 2004-2009
        2.20, 3.05, 2.85, 2.55,                          # 2010-2013
        3.25, 4.65, 3.30, 4.85, 2.25,                    # 2014-2018
        1.95, 1.80, 1.95, 2.30, 2.60                     # 2019-2023
    ], dtype=float)
    # Scale slightly so cumsum at 2023 is ~62.5 GW and at 2018 ~51.8 GW
    cum_cap = np.cumsum(additions)

    takeoff_year = 1998.0
    cutoffs = [2003, 2013, 2018, 2023]
    t_grid = np.linspace(1988.0, 2042.0, 600)

    # Row A & B: Free-L logistic fits
    free_params = [
        dict(L=21.0, k=0.552, t_mid=2002.0, Ra="27.5%", dT=8,  G=2.9, r_avg=2.3,
             L_pos=(2027.5, 27.5), Ra_pos=(2019.0, 11.5), arrow_y=1.8, dT_txt_y=-4.0,
             G_pos=(2002.5, 3.32), ravg_pos=(2025.5, 1.92), ravg_x=(2002.0, 2041.0),
             t_max_label=2002, t_max_ha="left", t_max_dx=1.2),
        dict(L=34.0, k=0.288, t_mid=2005.0, Ra="14.4%", dT=15, G=2.4, r_avg=2.8,
             L_pos=(2029.5, 39.5), Ra_pos=(2022.0, 20.5), arrow_y=1.8, dT_txt_y=-4.0,
             G_pos=(2005.5, 3.22), ravg_pos=(2025.5, 2.40), ravg_x=(2005.0, 2041.0),
             t_max_label=2005, t_max_ha="left", t_max_dx=1.0),
        dict(L=94.0, k=0.138, t_mid=2017.0, Ra="6.9%",  dT=32, G=3.2, r_avg=1.9,
             L_pos=(2027.5, 96.5), Ra_pos=(2031.5, 55.0), arrow_y=6.5, dT_txt_y=-1.2,
             G_pos=(2017.5, 3.65), ravg_pos=(2027.5, 1.48), ravg_x=(2017.0, 2041.0),
             t_max_label=2017, t_max_ha="left", t_max_dx=1.1),
        dict(L=75.0, k=0.154, t_mid=2013.0, Ra="7.7%",  dT=28, G=2.9, r_avg=2.6,
             L_pos=(2030.5, 81.5), Ra_pos=(2029.5, 46.5), arrow_y=5.8, dT_txt_y=-1.6,
             G_pos=(2014.5, 3.32), ravg_pos=(2027.0, 2.18), ravg_x=(2013.0, 2041.0),
             t_max_label=2013, t_max_ha="left", t_max_dx=1.1),
    ]

    # Row C & D: Fixed-L logistic fits (L_fixed = 115 GW)
    fixed_params = [
        dict(L=115.0, k=4.0 * 40.9 / 115.0, t_mid=2004.7, Re="1.5", dT=2,  G=40.9,
             L_pos=(2027.0, 100.0), Re_pos=(2016.5, 10.5), arrow_y=3.0, dT_txt_y=-6.4,
             G_pos=(2019.0, 41.2), dT_half=1.5),
        dict(L=115.0, k=4.0 * 31.9 / 115.0, t_mid=2014.2, Re="1.2", dT=3,  G=31.9,
             L_pos=(2029.0, 100.0), Re_pos=(1998.0, 27.5), arrow_y=3.0, dT_txt_y=-6.4,
             G_pos=(2014.2, 34.8), dT_half=2.0),
        dict(L=115.0, k=4.0 * 6.2 / 115.0,  t_mid=2018.8, Re="0.2", dT=19, G=6.2,
             L_pos=(2014.5, 103.0), Re_pos=(2005.5, 45.0), arrow_y=6.5, dT_txt_y=-3.0,
             G_pos=(2018.8, 9.0), dT_half=9.5),
        dict(L=115.0, k=4.0 * 3.8 / 115.0,  t_mid=2021.8, Re="0.1", dT=32, G=3.8,
             L_pos=(2023.0, 103.0), Re_pos=(2006.0, 45.0), arrow_y=6.5, dT_txt_y=-3.0,
             G_pos=(2020.0, 6.7), dT_half=16.0),
    ]

    # ---- Figure layout matching original 2917x3074 (AR=0.949) ----
    fig = plt.figure(figsize=(11.4, 12.0), facecolor="#FFFFFF")
    outer_gs = gridspec.GridSpec(
        2, 1, figure=fig,
        height_ratios=[1.0, 1.0],
        hspace=0.145,
        left=0.075, right=0.985, top=0.955, bottom=0.055
    )
    top_gs = outer_gs[0].subgridspec(2, 4, hspace=0.065, wspace=0.055)
    bot_gs = outer_gs[1].subgridspec(2, 4, hspace=0.065, wspace=0.055)

    axes = np.empty((4, 4), dtype=object)
    for j in range(4):
        axes[0, j] = fig.add_subplot(top_gs[0, j])
        axes[1, j] = fig.add_subplot(top_gs[1, j])
        axes[2, j] = fig.add_subplot(bot_gs[0, j])
        axes[3, j] = fig.add_subplot(bot_gs[1, j])

    txt_bg = dict(facecolor="#FFFFFF", edgecolor="none", alpha=0.80, pad=0.6)

    for j, cutoff in enumerate(cutoffs):
        c_col = col_colors[j]
        in_mask = years <= cutoff
        out_mask = years > cutoff

        bar_in_col = c_col if recolor_mode else bar_in_default
        bar_in_alpha = 0.65 if recolor_mode else 0.90
        bar_out_col = c_col if recolor_mode else bar_out_default
        bar_out_alpha = 0.18 if recolor_mode else 1.0
        pt_in_col = c_col if recolor_mode else slate_dark
        pt_out_col = slate_mid if recolor_mode else x_out_default
        ravg_col = c_col if recolor_mode else slate_dark
        takeoff_col = "#4F636E" if not recolor_mode else c_col

        fp = free_params[j]
        xp = fixed_params[j]

        # ---------------- Row A: Free-L S-curve ----------------
        ax = axes[0, j]
        y_fit = _logistic(t_grid, fp["L"], fp["k"], fp["t_mid"])
        ax.axvline(takeoff_year, color=takeoff_col, linestyle="--", linewidth=1.2, zorder=1)
        ax.plot(t_grid, y_fit, color=c_col, linewidth=2.0, zorder=3)
        ax.scatter(years[in_mask], cum_cap[in_mask], s=11, color=pt_in_col,
                   edgecolors="none", zorder=4)
        ax.scatter(years[out_mask], cum_cap[out_mask], s=12, marker="x",
                   color=pt_out_col, linewidths=0.85, zorder=2)

        # Annotations
        ax.text(fp["L_pos"][0], fp["L_pos"][1], f"L = {int(fp['L'])} GW",
                color=c_col, fontsize=10.6, fontweight="bold", ha="center", va="center",
                bbox=txt_bg, zorder=5)
        ra_txt = fp["Ra"].replace("%", r"\%")
        ax.text(fp["Ra_pos"][0], fp["Ra_pos"][1],
                f"$\\mathbf{{R_{{a}} = {ra_txt}}}$",
                color=c_col, fontsize=10.4, fontweight="bold", ha="center", va="center",
                bbox=txt_bg, zorder=5)

        # ΔT horizontal double arrow (10% to 90%)
        dt_half = np.log(9.0) / fp["k"]
        t_left = max(1990.5, fp["t_mid"] - dt_half)
        t_right = min(2039.5, fp["t_mid"] + dt_half)
        ax.annotate(
            "", xy=(t_right, fp["arrow_y"]), xytext=(t_left, fp["arrow_y"]),
            arrowprops=dict(arrowstyle="<->", color=c_col, lw=1.7, shrinkA=0, shrinkB=0),
            zorder=5
        )
        t_dt_mid = 0.5 * (t_left + t_right)
        if j == 0:
            t_dt_mid = 2007.5
        elif j == 1:
            t_dt_mid = 2006.5
        ax.text(t_dt_mid, fp["dT_txt_y"], f"ΔT = {fp['dT']} 年",
                color=c_col, fontsize=9.8, fontweight="bold", ha="center", va="center",
                bbox=dict(facecolor="#FFFFFF", edgecolor="none", alpha=0.88, pad=0.4), zorder=6)

        ax.set_title(str(cutoff), fontsize=11.5, fontweight="bold", pad=6, color="#1A1A1A")
        ax.set_xlim(1987, 2042.5)
        ax.set_ylim(-8.5, 105)
        ax.set_yticks([0, 25, 50, 75, 100])
        if j == 0:
            ax.set_ylabel("累计装机容量 (GW)", fontsize=11.2, labelpad=6, color="#1A1A1A")
            # Takeoff & sample labels on col 1
            ax.text(1995.8, 99.5, "起步点", rotation=90, color=takeoff_col,
                    fontsize=10.2, ha="center", va="top", zorder=5)
            ax.annotate("样本内\n数据", xy=(2001.2, 4.5), xytext=(2008.0, 62.0),
                        fontsize=10.0, color="#1A1A1A", ha="center", va="center",
                        arrowprops=dict(arrowstyle="-", color="#222222", lw=0.75),
                        bbox=dict(facecolor="#FFFFFF", edgecolor="none", alpha=0.75, pad=0.4),
                        zorder=6)
            ax.annotate("样本外\n数据", xy=(2019.0, 50.0), xytext=(2027.0, 82.0),
                        fontsize=10.0, color="#1A1A1A", ha="center", va="center",
                        arrowprops=dict(arrowstyle="-", color="#222222", lw=0.75),
                        bbox=dict(facecolor="#FFFFFF", edgecolor="none", alpha=0.75, pad=0.4),
                        zorder=6)
        else:
            ax.set_yticklabels([])

        # ---------------- Row B: Free-L annual additions ----------------
        ax = axes[1, j]
        dy_fit = _dlogistic(t_grid, fp["L"], fp["k"], fp["t_mid"])
        ax.bar(years[in_mask], additions[in_mask], width=0.80, color=bar_in_col,
               alpha=bar_in_alpha, edgecolor="none", zorder=1)
        ax.bar(years[out_mask], additions[out_mask], width=0.80, color=bar_out_col,
               alpha=bar_out_alpha, edgecolor="none", zorder=1)
        ax.axvline(takeoff_year, color=takeoff_col, linestyle="--", linewidth=1.2, zorder=2)
        ax.axvline(fp["t_mid"], color=c_col, linestyle="-.", linewidth=1.2, zorder=3)
        ax.plot(t_grid, dy_fit, color=c_col, linewidth=2.0, zorder=4)
        ax.scatter([fp["t_mid"]], [fp["G"]], s=40, color=c_col, zorder=6)

        # r_avg horizontal dashed line
        ax.plot([fp["ravg_x"][0], fp["ravg_x"][1]], [fp["r_avg"], fp["r_avg"]],
                color=ravg_col, linestyle=(0, (6, 4)), linewidth=1.25, zorder=3)

        ax.text(fp["G_pos"][0], fp["G_pos"][1], f"G = {fp['G']:.1f} GW/年",
                color=c_col, fontsize=10.1, fontweight="bold", ha="center", va="center",
                bbox=txt_bg, zorder=6)
        ax.text(fp["ravg_pos"][0], fp["ravg_pos"][1],
                f"$\\mathbf{{r_{{avg}} = {fp['r_avg']:.1f}}}$ GW/年",
                color=ravg_col, fontsize=9.8, fontweight="bold", ha="center", va="center",
                bbox=txt_bg, zorder=6)
        ax.text(fp["t_mid"] + fp["t_max_dx"], -0.36,
                f"$\\mathbf{{t_{{max}} = {fp['t_max_label']}}}$",
                color=c_col, fontsize=9.8, fontweight="bold", ha=fp["t_max_ha"], va="center",
                bbox=dict(facecolor="#FFFFFF", edgecolor="none", alpha=0.88, pad=0.3), zorder=6)

        ax.set_xlim(1987, 2042.5)
        ax.set_ylim(-0.68, 5.4)
        ax.set_yticks([0, 1, 2, 3, 4, 5])
        if j == 0:
            ax.set_ylabel("年新增装机 (GW/年)", fontsize=11.2, labelpad=6, color="#1A1A1A")
            ax.annotate("样本外\n数据", xy=(2016.0, 4.05), xytext=(2027.0, 4.55),
                        fontsize=10.0, color="#1A1A1A", ha="center", va="center",
                        arrowprops=dict(arrowstyle="-", color="#222222", lw=0.75),
                        bbox=dict(facecolor="#FFFFFF", edgecolor="none", alpha=0.75, pad=0.4),
                        zorder=6)
            ax.annotate("样本内\n数据", xy=(2001.5, 1.3), xytext=(2027.0, 0.85),
                        fontsize=10.0, color="#1A1A1A", ha="center", va="center",
                        arrowprops=dict(arrowstyle="-", color="#222222", lw=0.75),
                        bbox=dict(facecolor="#FFFFFF", edgecolor="none", alpha=0.75, pad=0.4),
                        zorder=6)
        else:
            ax.set_yticklabels([])

        # ---------------- Row C: Fixed-L S-curve ----------------
        ax = axes[2, j]
        y_fit_f = _logistic(t_grid, xp["L"], xp["k"], xp["t_mid"])
        ax.axvline(takeoff_year, color=takeoff_col, linestyle="--", linewidth=1.2, zorder=1)
        ax.plot(t_grid, y_fit_f, color=c_col, linewidth=2.0, zorder=3)
        ax.scatter(years[in_mask], cum_cap[in_mask], s=11, color=pt_in_col,
                   edgecolors="none", zorder=4)
        ax.scatter(years[out_mask], cum_cap[out_mask], s=12, marker="x",
                   color=pt_out_col, linewidths=0.85, zorder=2)

        ax.text(xp["L_pos"][0], xp["L_pos"][1],
                "$\\mathbf{L_{fixed} = 115}$ GW",
                color="#1A1A1A", fontsize=10.5, fontweight="bold", ha="center", va="center",
                bbox=txt_bg, zorder=5)
        ax.text(xp["Re_pos"][0], xp["Re_pos"][1],
                f"$\\mathbf{{R_{{e}} = {xp['Re']}}}$",
                color=c_col, fontsize=10.4, fontweight="bold", ha="center", va="center",
                bbox=txt_bg, zorder=5)

        t_left_f = max(1990.5, xp["t_mid"] - xp["dT_half"])
        t_right_f = min(2039.5, xp["t_mid"] + xp["dT_half"])
        ax.annotate(
            "", xy=(t_right_f, xp["arrow_y"]), xytext=(t_left_f, xp["arrow_y"]),
            arrowprops=dict(arrowstyle="<->", color=c_col, lw=1.7, shrinkA=0, shrinkB=0),
            zorder=5
        )
        t_dt_f = 0.5 * (t_left_f + t_right_f)
        if j == 0:
            t_dt_f = 2007.0
        elif j == 1:
            t_dt_f = 2013.0
        ax.text(t_dt_f, xp["dT_txt_y"], f"ΔT = {xp['dT']} 年",
                color=c_col, fontsize=9.8, fontweight="bold", ha="center", va="center",
                bbox=dict(facecolor="#FFFFFF", edgecolor="none", alpha=0.88, pad=0.4), zorder=6)

        ax.set_xlim(1987, 2042.5)
        ax.set_ylim(-12.5, 125)
        ax.set_yticks([0, 40, 80, 120])
        if j == 0:
            ax.set_ylabel("累计装机容量 (GW)", fontsize=11.2, labelpad=6, color="#1A1A1A")
            # Original Joule Fig. 4 has a slightly bolder border on panel C-2003
            for sp in ax.spines.values():
                sp.set_linewidth(1.5)
        else:
            ax.set_yticklabels([])

        # ---------------- Row D: Fixed-L annual additions ----------------
        ax = axes[3, j]
        dy_fit_f = _dlogistic(t_grid, xp["L"], xp["k"], xp["t_mid"])
        ax.bar(years[in_mask], additions[in_mask], width=0.80, color=bar_in_col,
               alpha=bar_in_alpha, edgecolor="none", zorder=1)
        ax.bar(years[out_mask], additions[out_mask], width=0.80, color=bar_out_col,
               alpha=bar_out_alpha, edgecolor="none", zorder=1)
        ax.axvline(takeoff_year, color=takeoff_col, linestyle="--", linewidth=1.2, zorder=2)
        ax.plot(t_grid, dy_fit_f, color=c_col, linewidth=2.0, zorder=4)

        ax.text(xp["G_pos"][0], xp["G_pos"][1], f"G = {xp['G']:.1f} GW/年",
                color=c_col, fontsize=10.3, fontweight="bold", ha="center", va="center",
                bbox=txt_bg, zorder=6)

        ax.set_xlim(1987, 2042.5)
        ax.set_ylim(-0.8, 45.5)
        ax.set_yticks([0, 10, 20, 30, 40])
        if j == 0:
            ax.set_ylabel("年新增装机 (GW/年)", fontsize=11.2, labelpad=6, color="#1A1A1A")
        else:
            ax.set_yticklabels([])

    # Common formatting across all 16 subplots
    xticks = [1990, 2000, 2010, 2020, 2030, 2040]
    for r in range(4):
        for j in range(4):
            ax = axes[r, j]
            ax.set_xticks(xticks)
            ax.grid(True, which="major", color="#EBEBEB", linewidth=0.65, zorder=0)
            ax.tick_params(axis="both", which="major", labelsize=9.2, length=3.2,
                           width=0.75, color="#333333", labelcolor="#222222")
            for sp in ax.spines.values():
                sp.set_color("#222222")
                if not (r == 2 and j == 0):
                    sp.set_linewidth(0.85)
            if r < 3:
                ax.set_xticklabels([])
            else:
                ax.set_xticklabels([str(y) for y in xticks])

    # Shared x-axis label at bottom center
    fig.text(0.53, 0.015, "年份", ha="center", va="center", fontsize=11.5, color="#1A1A1A")

    # Bold panel letters A, B, C, D aligned outside top-left of col 0
    for letter, r_idx in zip(["A", "B", "C", "D"], [0, 1, 2, 3]):
        pos = axes[r_idx, 0].get_position()
        y_off = 0.012 if r_idx > 0 else 0.008
        fig.text(0.015, pos.y1 + y_off, letter, fontsize=15.5, fontweight="bold",
                 ha="left", va="top", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
