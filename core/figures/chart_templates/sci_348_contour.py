# -*- coding: utf-8 -*-
"""
d00348: 双子图偏振态干涉二维等高线图 (Nature | 3D曲面与物理场)
Ref: lib1_02306_p06.png (822x486, ar=1.691)
物理模型: 入射水平线偏振光依次通过四分之一波片 QWP(θ_Q) 与半波片 HWP(θ_H) 后的
Stokes 投影光强分布:
  - 左子图 (左旋圆偏振, LCP): I_LCP = (1 - sin(2θ_Q)) / 2
  - 右子图 (线偏振 90°, LP_90°): I_LP = (1 + cos²(2θ_Q)cos(4θ_H) + 0.5 sin(4θ_Q)sin(4θ_H)) / 2
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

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


def _build_default_cmap():
    stops = [
        (0.00, "#3B2CAB"),
        (0.16, "#4754F5"),
        (0.27, "#337AFC"),
        (0.40, "#1EA7DC"),
        (0.50, "#24C4BD"),
        (0.65, "#71CC63"),
        (0.80, "#F2BC35"),
        (0.91, "#F8E121"),
        (1.00, "#F9FB0E"),
    ]
    return LinearSegmentedColormap.from_list("ref_parula_vivid", stops, N=256)


def _resolve_colors_and_cmap():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    recolor = bool(env_cmap or env_pal or env_custom)
    if recolor:
        pal = get_palette("auto")
        if env_cmap:
            cmap = plt.get_cmap(env_cmap)
        else:
            cmap = LinearSegmentedColormap.from_list(
                "nma_recolor", pal[: min(len(pal), 6)], N=256
            )
        accent_color = pal[0] if len(pal) > 0 else "#E64B35"
        neutral_color = "#111111"
    else:
        cmap = _build_default_cmap()
        accent_color = "#FF0000"
        neutral_color = "#000000"
    return cmap, accent_color, neutral_color


def _compute_fields(n=600):
    theta_q = np.linspace(0.0, 180.0, n)
    theta_h = np.linspace(0.0, 180.0, n)
    tq, th = np.meshgrid(theta_q, theta_h)
    q_rad = np.deg2rad(tq)
    h_rad = np.deg2rad(th)

    # Left panel: circular polarization projection (LCP)
    z_lcp = 0.5 * (1.0 - np.sin(2.0 * q_rad))

    # Right panel: linear polarization projection (LP 90 deg)
    s1_after_qwp = np.cos(2.0 * q_rad) ** 2
    s2_after_qwp = 0.5 * np.sin(4.0 * q_rad)
    s1_after_hwp = s1_after_qwp * np.cos(4.0 * h_rad) + s2_after_qwp * np.sin(
        4.0 * h_rad
    )
    z_lp = 0.5 * (1.0 + s1_after_hwp)

    return tq, th, np.clip(z_lcp, 0.0, 1.0), np.clip(z_lp, 0.0, 1.0)


def _draw_panel(ax, tq, th, z, cmap, red_pts, black_pts, badge_text, accent_color, neutral_color, show_ylabel=False):
    fill_levels = np.linspace(0.0, 1.0, 21)
    line_levels = np.linspace(0.025, 0.975, 20)

    ax.contourf(
        tq,
        th,
        z,
        levels=fill_levels,
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        antialiased=True,
    )
    ax.contour(
        tq,
        th,
        z,
        levels=line_levels,
        colors="#060606",
        linewidths=1.40,
        linestyles="solid",
        antialiased=True,
    )

    # Highlight markers (bold X crosses)
    for px, py in black_pts:
        ax.plot(
            px,
            py,
            marker="x",
            linestyle="none",
            color=neutral_color,
            markersize=10.8,
            markeredgewidth=3.8,
            zorder=5,
        )
    for px, py in red_pts:
        ax.plot(
            px,
            py,
            marker="x",
            linestyle="none",
            color=accent_color,
            markersize=10.8,
            markeredgewidth=3.8,
            zorder=6,
        )

    # Rounded stadium badge inside upper-right corner
    ax.text(
        136.5,
        154.0,
        badge_text,
        ha="center",
        va="center",
        fontsize=9.3,
        fontweight="bold",
        color="#111111",
        zorder=8,
        bbox=dict(
            boxstyle="round,pad=0.45,rounding_size=0.90",
            facecolor="#FFFFFF",
            edgecolor="#000000",
            linewidth=2.2,
        ),
    )

    # Axes styling matching reference cleanly
    ticks = [0, 45, 90, 135, 180]
    ax.set_xlim(0.0, 180.0)
    ax.set_ylim(0.0, 180.0)
    ax.set_xticks(ticks)
    ax.set_yticks(ticks)
    ax.set_xticklabels([str(t) for t in ticks], fontsize=11.4, color="#222222", rotation=45, ha="right", rotation_mode="anchor")
    ax.set_yticklabels([str(t) for t in ticks], fontsize=11.4, color="#222222")
    ax.tick_params(axis="both", which="both", length=0, pad=5)

    for spine in ax.spines.values():
        spine.set_visible(False)

    ax.set_xlabel("四分之一波片 $\\theta$ (°)", fontsize=12.4, color="#222222", labelpad=8)
    if show_ylabel:
        ax.set_ylabel("半波片 $\\theta$ (°)", fontsize=12.4, color="#222222", labelpad=8)


def main():
    cmap, accent_color, neutral_color = _resolve_colors_and_cmap()
    tq, th, z_lcp, z_lp = _compute_fields(n=600)

    # 6 cardinal Poincaré sphere states shared across both panels
    lcp_red = [(45.0, 112.5), (135.0, 112.5)]
    lcp_black = [(90.0, 90.0), (90.0, 112.5), (90.0, 135.0), (90.0, 157.5)]

    lp_red = [(90.0, 90.0), (90.0, 135.0)]
    lp_black = [(45.0, 112.5), (135.0, 112.5), (90.0, 112.5), (90.0, 157.5)]

    # Exact aspect ratio matching reference (822 x 486, ar = 1.6914) with generous tight-bbox balance
    fig = plt.figure(figsize=(8.22, 5.10), facecolor="#FFFFFF")

    # Measured subplot box coordinates from reference
    ax_left = fig.add_axes([0.165, 0.255, 0.320, 0.610])
    ax_right = fig.add_axes([0.622, 0.255, 0.316, 0.610])

    _draw_panel(
        ax_left,
        tq,
        th,
        z_lcp,
        cmap,
        lcp_red,
        lcp_black,
        "左旋圆偏振",
        accent_color,
        neutral_color,
        show_ylabel=True,
    )
    _draw_panel(
        ax_right,
        tq,
        th,
        z_lp,
        cmap,
        lp_red,
        lp_black,
        "线偏振$_{90°}$",
        accent_color,
        neutral_color,
        show_ylabel=False,
    )

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.28, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
