# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return palette dict matching the reference figure or active theme overrides."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_colors = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        vals = [cmap(v) for v in np.linspace(0.10, 0.90, 6)]
        return {
            "exp_line": vals[0],
            "ctrl_line": vals[5],
            "ctrl_band": vals[5],
            "groups": {
                "resp": (vals[1], vals[1]),
                "trans": (vals[2], vals[2]),
                "gain": (vals[3], vals[3]),
                "diss": (vals[4], vals[4]),
            },
            "recolored": True,
        }

    if pal_name or custom_colors:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 6)[:6]
        return {
            "exp_line": pal[0],
            "ctrl_line": pal[1],
            "ctrl_band": pal[1],
            "groups": {
                "resp": (pal[2], pal[2]),
                "trans": (pal[3], pal[3]),
                "gain": (pal[4], pal[4]),
                "diss": (pal[5], pal[5]),
            },
            "recolored": True,
        }

    # Exact reference palette (Sci Transl Med Fig. 3 style)
    return {
        "exp_line": "#4F59E6",
        "ctrl_line": "#57B26B",
        "ctrl_band": "#9BD8A9",
        "groups": {
            "resp": ("#E56BA7", "#F4BBD5"),
            "trans": ("#F4A65A", "#F7CCA0"),
            "gain": ("#6E7DF0", "#9EAFF7"),
            "diss": ("#A8AAAD", "#C6C9CF"),
        },
        "recolored": False,
    }


def _build_panels():
    """25 panels (A-Y), 5x5 layout, domain-desensitized Chinese labels."""
    return [
        # Row 1: resp (A-E)
        dict(
            tag="A", name="指标 R1", group="resp", p_txt="<0.001", stars=2,
            ylim=(1.43, 1.662), yticks=[1.45, 1.50, 1.55, 1.60, 1.65], yfmt="%.2f",
            exp=[1.552, 1.578, 1.584, 1.594, 1.597], ehw=[0.017, 0.018, 0.019, 0.019, 0.018],
            ctrl=1.511, chw=0.025, n=[181, 165, 158, 153, 156],
        ),
        dict(
            tag="B", name="指标 R2", group="resp", p_txt="<0.001", stars=2,
            ylim=(2.02, 2.262), yticks=[2.05, 2.10, 2.15, 2.20, 2.25], yfmt="%.2f",
            exp=[2.163, 2.203, 2.201, 2.216, 2.219], ehw=[0.024, 0.026, 0.027, 0.026, 0.025],
            ctrl=2.126, chw=0.036, n=[181, 165, 158, 153, 156],
        ),
        dict(
            tag="C", name="指标 R3", group="resp", p_txt="0.016", stars=1,
            ylim=(2.49, 2.662), yticks=[2.50, 2.55, 2.60, 2.65], yfmt="%.2f",
            exp=[2.620, 2.613, 2.567, 2.581, 2.568], ehw=[0.025, 0.024, 0.025, 0.025, 0.024],
            ctrl=2.548, chw=0.023, n=[181, 165, 158, 153, 156],
        ),
        dict(
            tag="D", name="指标 R4", group="resp", p_txt="<0.001", stars=2,
            ylim=(2.88, 2.987), yticks=[2.88, 2.90, 2.92, 2.94, 2.96, 2.98], yfmt="%.2f",
            exp=[2.966, 2.964, 2.931, 2.942, 2.934], ehw=[0.014, 0.014, 0.015, 0.015, 0.015],
            ctrl=2.917, chw=0.016, n=[181, 165, 158, 153, 156],
        ),
        dict(
            tag="E", name="指标 R5", group="resp", p_txt="0.005", stars=2,
            ylim=(6.01, 6.262), yticks=[6.05, 6.10, 6.15, 6.20, 6.25], yfmt="%.2f",
            exp=[6.178, 6.224, 6.182, 6.161, 6.175], ehw=[0.028, 0.026, 0.028, 0.029, 0.028],
            ctrl=6.106, chw=0.044, n=[197, 187, 176, 169, 160],
        ),
        # Row 2: resp (F-J)
        dict(
            tag="F", name="指标 R6", group="resp", p_txt="<0.001", stars=2,
            ylim=(0.64, 0.872), yticks=[0.65, 0.70, 0.75, 0.80, 0.85], yfmt="%.2f",
            exp=[0.840, 0.818, 0.758, 0.755, 0.745], ehw=[0.022, 0.022, 0.023, 0.022, 0.023],
            ctrl=0.692, chw=0.029, n=[181, 165, 158, 153, 156],
        ),
        dict(
            tag="G", name="指标 R7", group="resp", p_txt="0.002", stars=2,
            ylim=(3.39, 3.93), yticks=[3.4, 3.5, 3.6, 3.7, 3.8, 3.9], yfmt="%.1f",
            exp=[3.81, 3.85, 3.66, 3.70, 3.60], ehw=[0.055, 0.055, 0.058, 0.058, 0.058],
            ctrl=3.49, chw=0.080, n=[197, 187, 172, 165, 159],
        ),
        dict(
            tag="H", name="指标 R8", group="resp", p_txt="<0.001", stars=2,
            ylim=(1.51, 2.135), yticks=[1.6, 1.7, 1.8, 1.9, 2.0, 2.1], yfmt="%.1f",
            exp=[2.045, 2.060, 2.012, 2.025, 2.045], ehw=[0.042, 0.042, 0.042, 0.042, 0.044],
            ctrl=1.640, chw=0.068, n=[181, 165, 158, 153, 156],
        ),
        dict(
            tag="I", name="指标 R9", group="resp", p_txt="0.814", stars=0,
            ylim=(-2.9, 6.4), yticks=[-2, 0, 2, 4, 6], yfmt="%d",
            exp=[4.5, -0.3, -0.3, 1.0, -0.5], ehw=[1.2, 1.2, 1.2, 1.3, 1.3],
            ctrl=-0.35, chw=1.45, n=[201, 188, 176, 171, 161],
        ),
        dict(
            tag="J", name="指标 R10", group="resp", p_txt="0.016", stars=1,
            ylim=(5.89, 6.33), yticks=[5.9, 6.0, 6.1, 6.2, 6.3], yfmt="%.1f",
            exp=[6.085, 6.040, 5.995, 6.012, 6.042], ehw=[0.060, 0.060, 0.060, 0.060, 0.062],
            ctrl=6.245, chw=0.052, n=[181, 165, 158, 153, 156],
        ),
        # Row 3: trans (K-O)
        dict(
            tag="K", name="指标 T1", group="trans", p_txt="<0.001", stars=2,
            ylim=(0.30, 1.07), yticks=[0.4, 0.6, 0.8, 1.0], yfmt="%.1f",
            exp=[0.97, 0.99, 0.89, 0.92, 0.87], ehw=[0.045, 0.045, 0.048, 0.048, 0.048],
            ctrl=0.42, chw=0.080, n=[181, 165, 158, 153, 156],
        ),
        dict(
            tag="L", name="指标 T2", group="trans", p_txt="<0.001", stars=2,
            ylim=(4.37, 4.665), yticks=[4.40, 4.45, 4.50, 4.55, 4.60, 4.65], yfmt="%.2f",
            exp=[4.590, 4.618, 4.572, 4.600, 4.580], ehw=[0.022, 0.022, 0.023, 0.023, 0.023],
            ctrl=4.460, chw=0.032, n=[181, 165, 158, 153, 156],
        ),
        dict(
            tag="M", name="指标 T3", group="trans", p_txt="0.016", stars=1,
            ylim=(5.66, 6.13), yticks=[5.7, 5.8, 5.9, 6.0, 6.1], yfmt="%.1f",
            exp=[6.015, 6.015, 6.030, 6.058, 6.052], ehw=[0.025, 0.025, 0.025, 0.024, 0.024],
            ctrl=5.845, chw=0.072, n=[181, 165, 158, 153, 156],
        ),
        dict(
            tag="N", name="指标 T4", group="trans", p_txt="<0.001", stars=2,
            ylim=(3.33, 3.515), yticks=[3.35, 3.40, 3.45, 3.50], yfmt="%.2f",
            exp=[3.448, 3.465, 3.446, 3.462, 3.452], ehw=[0.017, 0.017, 0.018, 0.018, 0.017],
            ctrl=3.382, chw=0.032, n=[181, 165, 158, 153, 156],
        ),
        dict(
            tag="O", name="指标 T5", group="trans", p_txt="0.814", stars=0,
            ylim=(5.46, 5.715), yticks=[5.50, 5.55, 5.60, 5.65, 5.70], yfmt="%.2f",
            exp=[5.622, 5.616, 5.609, 5.595, 5.596], ehw=[0.068, 0.068, 0.068, 0.068, 0.068],
            ctrl=5.608, chw=0.068, n=[181, 165, 158, 153, 156],
        ),
        # Row 4: gain (P-T)
        dict(
            tag="P", name="指标 G1", group="gain", p_txt="0.002", stars=2,
            ylim=(1.72, 1.965), yticks=[1.75, 1.80, 1.85, 1.90, 1.95], yfmt="%.2f",
            exp=[1.896, 1.898, 1.825, 1.855, 1.810], ehw=[0.036, 0.036, 0.036, 0.036, 0.036],
            ctrl=1.775, chw=0.044, n=[181, 165, 158, 153, 156],
        ),
        dict(
            tag="Q", name="指标 G2", group="gain", p_txt="0.002", stars=2,
            ylim=(4.76, 5.29), yticks=[4.8, 4.9, 5.0, 5.1, 5.2], yfmt="%.1f",
            exp=[5.05, 5.10, 5.15, 5.18, 5.07], ehw=[0.055, 0.055, 0.058, 0.058, 0.058],
            ctrl=4.92, chw=0.090, n=[197, 187, 157, 152, 155],
        ),
        dict(
            tag="R", name="指标 G3", group="gain", p_txt="0.013", stars=1,
            ylim=(3.98, 4.265), yticks=[4.00, 4.05, 4.10, 4.15, 4.20, 4.25], yfmt="%.2f",
            exp=[4.175, 4.115, 4.115, 4.178, 4.075], ehw=[0.048, 0.048, 0.048, 0.048, 0.048],
            ctrl=4.072, chw=0.048, n=[181, 165, 158, 153, 156],
        ),
        dict(
            tag="S", name="指标 G4", group="gain", p_txt="0.814", stars=0,
            ylim=(2.23, 2.525), yticks=[2.25, 2.30, 2.35, 2.40, 2.45, 2.50], yfmt="%.2f",
            exp=[2.348, 2.358, 2.332, 2.362, 2.338], ehw=[0.036, 0.036, 0.036, 0.036, 0.036],
            ctrl=2.452, chw=0.055, n=[181, 165, 158, 153, 156],
        ),
        dict(
            tag="T", name="指标 G5", group="gain", p_txt="0.814", stars=0,
            ylim=(1.74, 2.13), yticks=[1.8, 1.9, 2.0, 2.1], yfmt="%.1f",
            exp=[1.835, 1.895, 1.965, 1.970, 2.018], ehw=[0.044, 0.044, 0.044, 0.044, 0.044],
            ctrl=1.882, chw=0.088, n=[181, 165, 158, 153, 156],
        ),
        # Row 5: diss (U-Y)
        dict(
            tag="U", name="指标 D1", group="diss", p_txt="0.002", stars=2,
            ylim=(2.10, 3.06), yticks=[2.2, 2.4, 2.6, 2.8, 3.0], yfmt="%.1f",
            exp=[2.80, 2.81, 2.67, 2.51, 2.25], ehw=[0.16, 0.16, 0.16, 0.15, 0.13],
            ctrl=2.28, chw=0.15, n=[133, 36, 101, 99, 114],
        ),
        dict(
            tag="V", name="指标 D2", group="diss", p_txt="0.814", stars=0,
            ylim=(5.02, 5.43), yticks=[5.1, 5.2, 5.3, 5.4], yfmt="%.1f",
            exp=[5.17, 5.14, 5.22, 5.25, 5.28], ehw=[0.075, 0.075, 0.075, 0.075, 0.075],
            ctrl=5.30, chw=0.085, n=[145, 42, 107, 101, 107],
        ),
        dict(
            tag="W", name="指标 D3", group="diss", p_txt="0.056", stars=0,
            ylim=(2.53, 3.00), yticks=[2.6, 2.7, 2.8, 2.9], yfmt="%.1f",
            exp=[2.77, 2.92, 2.79, 2.80, 2.69], ehw=[0.068, 0.068, 0.068, 0.068, 0.068],
            ctrl=2.65, chw=0.058, n=[199, 194, 177, 170, 161],
        ),
        dict(
            tag="X", name="指标 D4", group="diss", p_txt="0.814", stars=0,
            ylim=(2.32, 3.63), yticks=[2.5, 3.0, 3.5], yfmt="%.1f",
            exp=[3.08, 2.60, 3.02, 2.94, 3.16], ehw=[0.16, 0.16, 0.16, 0.16, 0.16],
            ctrl=2.73, chw=0.26, n=[189, 45, 111, 105, 115],
        ),
        dict(
            tag="Y", name="指标 D5", group="diss", p_txt="0.814", stars=0,
            ylim=(-1.25, 0.74), yticks=[-1.0, -0.5, 0.0, 0.5], yfmt="%.1f",
            exp=[0.25, 0.44, 0.12, -0.32, -0.56], ehw=[0.17, 0.17, 0.17, 0.17, 0.17],
            ctrl=0.10, chw=0.26, n=[171, 47, 141, 132, 138],
        ),
    ]


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    panels = _build_panels()

    # Exact reference aspect ratio: 800 x 677 = 1.18168
    fig_w, fig_h = 14.2, 12.017
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    left_m = 0.072
    right_m = 0.992
    top_m = 0.964
    bottom_m = 0.088
    gs = fig.add_gridspec(
        5, 5,
        left=left_m, right=right_m, top=top_m, bottom=bottom_m,
        wspace=0.225, hspace=0.415,
    )

    x_pts = np.array([0.0, 4.3, 12.0, 24.0, 48.0])
    xlim = (-2.4, 51.8)
    x_ctrl = np.array([xlim[0], xlim[1]])

    band_alpha = 0.72 if colors["recolored"] else 0.54
    ctrl_alpha = 0.38 if colors["recolored"] else 0.22

    axes_grid = []
    for idx, p in enumerate(panels):
        row, col = divmod(idx, 5)
        ax = fig.add_subplot(gs[row, col])
        axes_grid.append(ax)

        grp_text_color, grp_band_color = colors["groups"][p["group"]]
        exp_y = np.array(p["exp"], dtype=float)
        ehw = np.array(p["ehw"], dtype=float)
        ctrl_y = np.full(2, p["ctrl"], dtype=float)
        chw = p["chw"]

        # Control band & reference dash-dot line
        ax.fill_between(x_ctrl, ctrl_y - chw, ctrl_y + chw, color=colors["ctrl_band"], alpha=ctrl_alpha, linewidth=0.0, zorder=1)
        ax.plot(x_ctrl, ctrl_y, color=colors["ctrl_line"], linestyle=(0, (6, 2.5, 1.2, 2.5)), linewidth=0.95, zorder=2)

        # Experimental 95% CI ribbon & curve
        ax.fill_between(x_pts, exp_y - ehw, exp_y + ehw, color=grp_band_color, alpha=band_alpha, linewidth=0.0, zorder=3)
        ax.plot(x_pts, exp_y - ehw, color=grp_text_color, linestyle=(0, (1.0, 2.0)), linewidth=0.45, alpha=0.55, zorder=3.5)
        ax.plot(x_pts, exp_y + ehw, color=grp_text_color, linestyle=(0, (1.0, 2.0)), linewidth=0.45, alpha=0.55, zorder=3.5)
        ax.plot(x_pts, exp_y, color=colors["exp_line"], linewidth=1.15, zorder=4)

        # Limits & grid
        ax.set_xlim(*xlim)
        ax.set_ylim(*p["ylim"])
        ax.set_xticks(x_pts)
        ax.set_xticklabels([])
        ax.set_yticks(p["yticks"])
        ax.set_yticklabels([p["yfmt"] % v for v in p["yticks"]], fontsize=6.4, rotation=90, va="center", color="#222222")
        ax.tick_params(axis="x", length=2.4, width=0.6, color="#444444", pad=1.0)
        ax.tick_params(axis="y", length=2.2, width=0.6, color="#444444", pad=1.5)
        ax.grid(True, which="major", linestyle=(0, (1.0, 2.4)), linewidth=0.55, color="#CFCFCF", zorder=0)

        for spine in ax.spines.values():
            spine.set_linewidth(0.7)
            spine.set_color("#333333")

        # Title
        ax.set_title(f"{p['tag']}. {p['name']}", fontsize=10.2, fontweight="bold", pad=3.2, color="#111111")

        # Y-axis label
        ax.set_ylabel(f"{p['name']} ($\\log_{{10}}$)", fontsize=7.0, labelpad=1.5, color="#222222")

        # Top stats annotation (stars on left, P-value on right)
        if p["stars"] > 0:
            star_str = "★" * p["stars"]
            ax.text(
                0.018, 0.968, star_str,
                transform=ax.transAxes, ha="left", va="top",
                fontsize=8.2, color="#111111", zorder=6,
            )
        ax.text(
            0.985, 0.968, f"实验组 vs 对照组，校正 $P$ = {p['p_txt']}",
            transform=ax.transAxes, ha="right", va="top",
            fontsize=5.9, style="italic", color="#1A1A1A", zorder=6,
        )

        # Compact legend in lower right
        handles = [
            Line2D([0], [0], color=colors["exp_line"], lw=1.15, label=f"{p['name']}（实验组 + 95% CI）"),
            Line2D([0], [0], color=colors["ctrl_line"], lw=1.0, linestyle=(0, (5, 2, 1, 2)), label=f"{p['name']}（对照组 + 95% CI）"),
        ]
        leg = ax.legend(
            handles=handles, loc="lower right", bbox_to_anchor=(0.985, 0.022),
            fontsize=5.2, frameon=True, facecolor="#FFFFFF", framealpha=0.88,
            edgecolor="#888888", borderpad=0.30, labelspacing=0.22,
            handlelength=1.45, handletextpad=0.45,
        )
        leg.get_frame().set_linewidth(0.45)

        # Custom x-axis tick labels: Base & Disch rotated vertically in crimson; 12/24/48 wks horizontal
        n0, n1, n2, n3, n4 = p["n"]
        ax.text(
            -0.3, -0.036, f"初态\nn={n0}",
            transform=ax.get_xaxis_transform(),
            rotation=90, ha="center", va="top",
            fontsize=4.9, linespacing=0.92, color="#8A2D2D", fontweight="bold",
        )
        ax.text(
            4.3, -0.036, f"切换\nn={n1}",
            transform=ax.get_xaxis_transform(),
            rotation=90, ha="center", va="top",
            fontsize=4.9, linespacing=0.92, color="#8A2D2D", fontweight="bold",
        )
        for xv, lbl, nv in ((13.0, "12周", n2), (24.5, "24周", n3), (47.2, "48周", n4)):
            ax.text(
                xv, -0.036, f"{lbl}\nn={nv}",
                transform=ax.get_xaxis_transform(),
                ha="center", va="top",
                fontsize=5.8, linespacing=1.04, color="#1A1A1A", fontweight="bold",
            )

        ax.text(
            0.50, -0.195, "观测周期",
            transform=ax.transAxes,
            ha="center", va="top", fontsize=7.0, color="#222222",
        )

    # Vertical category labels on the left margin spanning rows
    fig.canvas.draw()
    pos_r0 = axes_grid[0].get_position()
    pos_r1 = axes_grid[5].get_position()
    pos_r2 = axes_grid[10].get_position()
    pos_r3 = axes_grid[15].get_position()
    pos_r4 = axes_grid[20].get_position()

    cat_specs = [
        ((pos_r0.y1 + pos_r1.y0) / 2.0, "响应维度", "resp"),
        ((pos_r2.y1 + pos_r2.y0) / 2.0, "传输维度", "trans"),
        ((pos_r3.y1 + pos_r3.y0) / 2.0, "增益维度", "gain"),
        ((pos_r4.y1 + pos_r4.y0) / 2.0, "耗散维度", "diss"),
    ]
    for yc, label, gkey in cat_specs:
        c_txt, _ = colors["groups"][gkey]
        fig.text(
            0.021, yc, label,
            rotation=90, ha="center", va="center",
            fontsize=25.5, fontweight="normal", color=c_txt,
        )

    # Bottom covariate footnote (desensitized Chinese)
    fig.text(
        0.532, 0.015,
        "已校正协变量：尺度因子、负载波动、背景干扰、运行阶段、环境衰减、异常事件（突发、持续、复合）、采样区域、初始条件与基础状态。",
        ha="center", va="bottom", fontsize=9.8, color="#222222",
    )

    # Invisible corner anchors to lock exact figure aspect ratio under bbox_inches="tight"
    fig.text(0.001, 0.001, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.999, 0.999, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
