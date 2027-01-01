import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon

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
    default_colors = ["#A22A2E", "#DD952F", "#136698", "#1B8E6C"]
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) >= 4:
            return pal[:4], True
        # Extend gracefully if fewer than 4 colors provided
        return (pal + default_colors)[:4], True
    return default_colors, False


def _hex_points(angles_rad, radii):
    return np.column_stack([radii * np.cos(angles_rad), radii * np.sin(angles_rad)])


def build_figure():
    (c_red, c_orange, c_blue, c_green), is_themed = _resolve_colors()

    fig_w, fig_h = 6.39, 4.55
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")

    # Exact aspect ratio 639:455 with clean headroom for the top dashed rule
    # Vertical span: [-1.24, 1.80] -> height = 3.04
    # Horizontal span: 3.04 * (639/455) = 4.269 -> [-2.135, 2.135]
    ax.set_xlim(-2.135, 2.135)
    ax.set_ylim(-1.24, 1.80)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    # Center offset slightly down to match reference composition
    cy = -0.02
    angles_deg = np.array([90.0, 30.0, -30.0, -90.0, -150.0, 150.0])
    angles_rad = np.deg2rad(angles_deg)

    def pts(radii):
        arr = _hex_points(angles_rad, np.asarray(radii, dtype=float))
        arr[:, 1] += cy
        return arr

    # Grid rings (outermost ring slightly larger than the red polygon at r=1.0)
    grid_radii = [0.22, 0.44, 0.66, 0.88, 1.09]
    ring_colors = ["#CFCFCF", "#DADADA", "#E2E2E2", "#E6E6E6", "#E2E2E2"]

    # Subtle neutral concentric shading in the core to match reference depth
    for r_bg, alpha_bg in [(0.44, 0.05), (0.22, 0.11)]:
        p = Polygon(pts([r_bg] * 6), closed=True, facecolor="#98A7A8", edgecolor="none", alpha=alpha_bg, zorder=1)
        ax.add_patch(p)

    # Radial spokes from center to outermost hexagon ring
    for ang in angles_rad:
        x_end = 1.09 * np.cos(ang)
        y_end = cy + 1.09 * np.sin(ang)
        ax.plot([0.0, x_end], [cy, y_end], color="#DCDCDC", linewidth=0.85, zorder=2)

    # Concentric hexagon gridlines
    for r_g, col_g in zip(grid_radii, ring_colors):
        poly_g = Polygon(pts([r_g] * 6), closed=True, facecolor="none", edgecolor=col_g, linewidth=0.85, zorder=2)
        ax.add_patch(poly_g)

    # Data series (radii normalized so outer red polygon sits at r=1.0)
    r_red = [1.00, 1.00, 1.00, 1.00, 1.00, 1.00]
    r_orange = [0.00, 0.71, 0.85, 0.00, 0.85, 0.81]
    r_blue = [0.00, 0.49, 0.90, 0.00, 0.91, 0.62]
    r_green = [0.62, 0.25, 0.38, 0.62, 0.35, 0.43]

    fill_scale = 1.55 if is_themed else 1.0

    # Layer 1: Red outer polygon (square markers)
    p_red = pts(r_red)
    ax.add_patch(
        Polygon(
            p_red,
            closed=True,
            facecolor=c_red,
            edgecolor=c_red,
            alpha=0.055 * fill_scale,
            linewidth=0,
            zorder=3,
        )
    )
    ax.plot(
        np.append(p_red[:, 0], p_red[0, 0]),
        np.append(p_red[:, 1], p_red[0, 1]),
        color=c_red,
        linewidth=2.0,
        zorder=7,
    )
    ax.scatter(
        p_red[:, 0],
        p_red[:, 1],
        s=22,
        marker="s",
        color=c_red,
        edgecolors=c_red,
        linewidths=0.4,
        zorder=8,
    )

    # Layer 2: Orange bowtie polygon (circle markers)
    p_orange = pts(r_orange)
    ax.add_patch(
        Polygon(
            p_orange,
            closed=True,
            facecolor=c_orange,
            edgecolor="none",
            alpha=0.065 * fill_scale,
            zorder=4,
        )
    )
    ax.plot(
        np.append(p_orange[:, 0], p_orange[0, 0]),
        np.append(p_orange[:, 1], p_orange[0, 1]),
        color=c_orange,
        linewidth=1.15,
        zorder=5,
    )
    orange_nz = [1, 2, 4, 5]
    ax.scatter(
        p_orange[orange_nz, 0],
        p_orange[orange_nz, 1],
        s=20,
        marker="o",
        color=c_orange,
        edgecolors=c_orange,
        linewidths=0.3,
        zorder=6,
    )

    # Layer 3: Blue bowtie polygon (circle markers)
    p_blue = pts(r_blue)
    ax.add_patch(
        Polygon(
            p_blue,
            closed=True,
            facecolor=c_blue,
            edgecolor="none",
            alpha=0.095 * fill_scale,
            zorder=4.5,
        )
    )
    ax.plot(
        np.append(p_blue[:, 0], p_blue[0, 0]),
        np.append(p_blue[:, 1], p_blue[0, 1]),
        color=c_blue,
        linewidth=1.25,
        zorder=5.5,
    )
    blue_idx = [0, 1, 2, 4, 5]
    ax.scatter(
        p_blue[blue_idx, 0],
        p_blue[blue_idx, 1],
        s=22,
        marker="o",
        color=c_blue,
        edgecolors=c_blue,
        linewidths=0.3,
        zorder=9,
    )

    # Layer 4: Green vertical polygon (circle markers)
    p_green = pts(r_green)
    ax.add_patch(
        Polygon(
            p_green,
            closed=True,
            facecolor=c_green,
            edgecolor="none",
            alpha=0.075 * fill_scale,
            zorder=4.8,
        )
    )
    ax.plot(
        np.append(p_green[:, 0], p_green[0, 0]),
        np.append(p_green[:, 1], p_green[0, 1]),
        color=c_green,
        linewidth=1.2,
        zorder=6.0,
    )
    ax.scatter(
        p_green[:, 0],
        p_green[:, 1],
        s=21,
        marker="o",
        color=c_green,
        edgecolors=c_green,
        linewidths=0.3,
        zorder=8.5,
    )

    # Numeric labels at the 6 red vertices (cleanly positioned to prevent overlaps)
    val_specs = [
        ("33.22", 0, 0.00, 0.11, "center", "bottom"),
        ("34.29", 1, -0.02, 0.10, "center", "bottom"),
        ("22.07", 2, -0.02, 0.125, "center", "bottom"),
        ("28.51", 3, 0.00, 0.095, "center", "bottom"),
        ("25.87", 4, 0.02, 0.125, "center", "bottom"),
        ("28.23", 5, 0.02, 0.10, "center", "bottom"),
    ]
    for txt, idx, dx, dy, ha, va in val_specs:
        vx, vy = p_red[idx]
        ax.text(
            vx + dx,
            vy + dy,
            txt,
            color=c_red,
            fontsize=10.2,
            fontweight="bold",
            ha=ha,
            va=va,
            bbox=dict(boxstyle="square,pad=0.04", facecolor="#FFFFFF", edgecolor="none", alpha=0.85),
            zorder=10,
        )

    # Outer category labels (Chinese localized, zero biomedical jargon, exact layout)
    title_kw = dict(color="#111111", fontsize=12.0, fontweight="bold")
    sub_kw = dict(color="#7A7A7A", fontsize=9.8)

    # Top (90 deg): 图像修复
    ax.text(0.0, cy + 1.36, "图像修复", ha="center", va="bottom", **title_kw)
    ax.text(0.0, cy + 1.23, "掩码比例=0.5, Set5", ha="center", va="bottom", **sub_kw)

    # Top-right (30 deg): 图像去噪 / AWGN / σ=15, Kodak
    tr_x, tr_y = p_red[1]
    ax.text(tr_x + 0.17, tr_y + 0.21, "图像去噪", ha="left", va="bottom", **title_kw)
    ax.text(tr_x + 0.17, tr_y + 0.07, "AWGN", ha="left", va="bottom", **sub_kw)
    ax.text(tr_x + 0.17, tr_y - 0.07, r"$\sigma$=15, Kodak", ha="left", va="bottom", **sub_kw)

    # Bottom-right (-30 deg): 超分辨率重建 / ×8 含 AWGN / σ=15, Set5
    br_x, br_y = p_red[2]
    ax.text(br_x + 0.17, br_y + 0.10, "超分辨率重建", ha="left", va="bottom", **title_kw)
    ax.text(br_x + 0.17, br_y - 0.04, r"$\times$8 含 AWGN", ha="left", va="bottom", **sub_kw)
    ax.text(br_x + 0.17, br_y - 0.18, r"$\sigma$=15, Set5", ha="left", va="bottom", **sub_kw)

    # Bottom-left (-150 deg): 超分辨率重建 / ×4 含 AWGN / σ=15, Set5
    bl_x, bl_y = p_red[4]
    ax.text(bl_x - 0.17, bl_y + 0.10, "超分辨率重建", ha="right", va="bottom", **title_kw)
    ax.text(bl_x - 0.17, bl_y - 0.04, r"$\times$4 含 AWGN", ha="right", va="bottom", **sub_kw)
    ax.text(bl_x - 0.17, bl_y - 0.18, r"$\sigma$=15, Set5", ha="right", va="bottom", **sub_kw)

    # Top-left (150 deg): 图像去噪 / 泊松噪声 / α=15, Kodak
    tl_x, tl_y = p_red[5]
    ax.text(tl_x - 0.17, tl_y + 0.21, "图像去噪", ha="right", va="bottom", **title_kw)
    ax.text(tl_x - 0.17, tl_y + 0.07, "泊松噪声", ha="right", va="bottom", **sub_kw)
    ax.text(tl_x - 0.17, tl_y - 0.07, r"$\alpha$=15, Kodak", ha="right", va="bottom", **sub_kw)

    # Top horizontal dashed separator line (cleanly above top label)
    ax.plot([-1.66, 1.56], [1.62, 1.62], color="#1A1A1A", linewidth=1.35, linestyle=(0, (4.0, 4.0)), zorder=10)

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
