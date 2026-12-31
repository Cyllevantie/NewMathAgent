# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, PathPatch, Rectangle
from matplotlib.path import Path as MplPath
import numpy as np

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


def _blend_hex(c1: str, c2: str, t: float) -> str:
    """Blend two colors in sRGB space; t=0 returns c1, t=1 returns c2."""
    rgb1 = np.array(mcolors.to_rgb(c1))
    rgb2 = np.array(mcolors.to_rgb(c2))
    rgb = (1.0 - t) * rgb1 + t * rgb2
    return mcolors.to_hex(np.clip(rgb, 0.0, 1.0))


def _rounded_top_rect_path(x: float, y: float, w: float, h: float, rx: float, ry: float) -> MplPath:
    """Build a rectangle path with elliptical rounded top corners and square bottom corners."""
    k = 0.5522847498
    verts = [
        (x, y),
        (x + w, y),
        (x + w, y + h - ry),
        (x + w, y + h - ry + k * ry),
        (x + w - rx + k * rx, y + h),
        (x + w - rx, y + h),
        (x + rx, y + h),
        (x + rx - k * rx, y + h),
        (x, y + h - ry + k * ry),
        (x, y + h - ry),
        (x, y),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.LINETO,
        MplPath.LINETO,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.LINETO,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CLOSEPOLY,
    ]
    return MplPath(verts, codes)


def _rounded_rect_patch(
    x: float,
    y: float,
    w: float,
    h: float,
    rx: float,
    ry: float,
    facecolor: str,
    edgecolor: str = "none",
    linewidth: float = 0.0,
    zorder: float = 1,
) -> PathPatch:
    """Create a rounded rectangle patch with aspect-compensated radii (rx, ry)."""
    k = 0.5522847498
    verts = [
        (x + rx, y),
        (x + w - rx, y),
        (x + w - rx + k * rx, y),
        (x + w, y + ry - k * ry),
        (x + w, y + ry),
        (x + w, y + h - ry),
        (x + w, y + h - ry + k * ry),
        (x + w - rx + k * rx, y + h),
        (x + w - rx, y + h),
        (x + rx, y + h),
        (x + rx - k * rx, y + h),
        (x, y + h - ry + k * ry),
        (x, y + h - ry),
        (x, y + ry),
        (x, y + ry - k * ry),
        (x + rx - k * rx, y),
        (x + rx, y),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.LINETO,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.LINETO,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.LINETO,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.LINETO,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
    ]
    return PathPatch(
        MplPath(verts, codes),
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=linewidth,
        zorder=zorder,
    )


def _eval_surface(u: np.ndarray, v: np.ndarray, cx: float, cy: float, sx: float, sy: float, amp: float) -> np.ndarray:
    """Evaluate a smooth 2D Gaussian reward surface peak on [-1, 1]^2."""
    return amp * np.exp(-0.5 * (((u - cx) / sx) ** 2 + ((v - cy) / sy) ** 2))


def _project_point_to_fig(ax3d, x: float, y: float, z: float, fig) -> tuple[float, float]:
    """Project a 3D data point (x, y, z) on ax3d into figure fraction coordinates."""
    from mpl_toolkits.mplot3d import proj3d

    x2, y2, _ = proj3d.proj_transform(x, y, z, ax3d.get_proj())
    disp = ax3d.transData.transform((x2, y2))
    fx, fy = fig.transFigure.inverted().transform(disp)
    return float(fx), float(fy)


def _draw_surface_panel(
    fig,
    rect: list[float],
    cmap,
    cx: float,
    cy: float,
    sx: float,
    sy: float,
    amp: float,
    elev: float,
    azim: float,
    dot_xy: tuple[float, float],
    grid_n: int = 28,
    dot_color: str = "#BFC4CC",
    dot_edge: str = "#E8ECF2",
    dot_size: float = 5.5,
    grid_alpha: float = 0.16,
    grid_lw: float = 0.32,
    zoom: float = 1.0,
    z_aspect: float = 0.50,
) -> tuple[float, float]:
    """Render one clean axis-free 3D Gaussian surface with fine grid and initial-policy dot."""
    ax = fig.add_axes(rect, projection="3d")
    ax.set_facecolor("none")
    ax.patch.set_alpha(0.0)

    u_1d = np.linspace(-1.0, 1.0, grid_n)
    v_1d = np.linspace(-1.0, 1.0, grid_n)
    U, V = np.meshgrid(u_1d, v_1d)
    Z = _eval_surface(U, V, cx, cy, sx, sy, amp)

    norm = mcolors.Normalize(vmin=0.0, vmax=1.0)
    fcolors = cmap(norm(Z))
    edge_rgba = (0.86, 0.90, 0.96, grid_alpha)

    surf = ax.plot_surface(
        U,
        V,
        Z,
        facecolors=fcolors,
        rstride=1,
        cstride=1,
        linewidth=grid_lw,
        edgecolor=edge_rgba,
        antialiased=True,
        shade=False,
        zorder=2,
    )
    surf.set_rasterized(False)

    ax.set_xlim(-1.0, 1.0)
    ax.set_ylim(-1.0, 1.0)
    ax.set_zlim(0.0, 1.05)
    ax.set_box_aspect((1.16, 1.0, z_aspect), zoom=zoom)
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    ax.grid(False)

    # Ensure axes panes are fully transparent
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.fill = False
        axis.pane.set_edgecolor("none")

    fig.canvas.draw()
    dx, dy = dot_xy
    dz = float(_eval_surface(np.array(dx), np.array(dy), cx, cy, sx, sy, amp)) + 0.025
    fx, fy = _project_point_to_fig(ax, dx, dy, dz, fig)

    # Draw the marker on the 2D overlay in figure space for crisp circularity and no z-clipping
    overlay = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=25)
    overlay.set_xlim(0.0, 1.0)
    overlay.set_ylim(0.0, 1.0)
    overlay.set_axis_off()
    overlay.plot(
        [fx],
        [fy],
        marker="o",
        markersize=dot_size,
        markerfacecolor=dot_color,
        markeredgecolor=dot_edge,
        markeredgewidth=0.35,
        linestyle="none",
        zorder=30,
    )
    return fx, fy


def _draw_level_pill(
    ax_bg,
    center_x: float,
    center_y: float,
    label: str,
    filled_bars: int,
    active_color: str,
    inactive_color: str,
    pill_bg: str = "#FFFFFF",
    pill_edge: str = "#DFE6F0",
    aspect: float = 2.153,
) -> None:
    """Draw a compact rounded white pill badge with a 3-bar signal icon and Chinese label."""
    pill_w = 0.068
    pill_h = 0.052
    ry = pill_h * 0.48
    rx = ry / aspect

    x0 = center_x - pill_w / 2.0
    y0 = center_y - pill_h / 2.0
    patch = _rounded_rect_patch(
        x0,
        y0,
        pill_w,
        pill_h,
        rx,
        ry,
        facecolor=pill_bg,
        edgecolor=pill_edge,
        linewidth=0.65,
        zorder=15,
    )
    ax_bg.add_patch(patch)

    # 3-bar signal icon on the left side of the pill
    bar_w = 0.0034
    bar_gap = 0.0023
    icon_x0 = x0 + 0.0155
    bar_base_y = center_y - 0.0110
    bar_heights = [0.0092, 0.0156, 0.0224]

    for i, bh in enumerate(bar_heights):
        color = active_color if i < filled_bars else inactive_color
        bx = icon_x0 + i * (bar_w + bar_gap)
        br = FancyBboxPatch(
            (bx, bar_base_y),
            bar_w,
            bh,
            boxstyle="round,pad=0.0,rounding_size=0.0008",
            facecolor=color,
            edgecolor="none",
            zorder=18,
        )
        ax_bg.add_patch(br)

    ax_bg.text(
        icon_x0 + 3 * bar_w + 2 * bar_gap + 0.013,
        center_y,
        label,
        color=active_color,
        fontsize=9.8,
        fontweight="bold",
        va="center",
        ha="center",
        zorder=18,
    )


def build_figure(out_png: Path) -> None:
    fig_w, fig_h = 10.44, 4.85
    aspect = fig_w / fig_h
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Palette & recolor hooks
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_active = bool(pal_env or custom_env)

    if recolor_active:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = (pal * 3)[:3]
        navy = pal[0]
        gold_title = pal[1]
        gold_arrow = pal[1]
        card_right_bg = _blend_hex(pal[0], "#FFFFFF", 0.90)
        card_right_hdr = _blend_hex(pal[0], "#FFFFFF", 0.78)
        card_right_edge = _blend_hex(pal[0], "#FFFFFF", 0.68)
        card_left_bg = _blend_hex(pal[1], "#FFFFFF", 0.89)
        card_left_edge = _blend_hex(pal[1], "#FFFFFF", 0.76)
        inactive_bar = _blend_hex(pal[0], "#FFFFFF", 0.72)
        if cmap_env:
            cmap_gt = plt.get_cmap(cmap_env)
            cmap_rm = plt.get_cmap(cmap_env)
        else:
            cmap_gt = mcolors.LinearSegmentedColormap.from_list(
                "nma_gt", [pal[2], pal[0], pal[1]], N=256
            )
            cmap_rm = mcolors.LinearSegmentedColormap.from_list(
                "nma_rm", [_blend_hex(pal[0], "#000000", 0.35), pal[0], _blend_hex(pal[1], "#FFFFFF", 0.25)], N=256
            )
    else:
        # Exact colors faithful to the reference figure and extracted swatches
        navy = "#133665"
        gold_title = "#C89D09"
        gold_arrow = "#D9AE1E"
        card_left_bg = "#FEF9E7"
        card_left_edge = "#F8EFCF"
        card_right_bg = "#ECF1F7"
        card_right_hdr = "#D5E1F1"
        card_right_edge = "#CEDBEA"
        inactive_bar = "#BCC7D8"
        if cmap_env:
            cmap_gt = plt.get_cmap(cmap_env)
            cmap_rm = plt.get_cmap(cmap_env)
        else:
            cmap_gt = plt.get_cmap("viridis")
            cmap_rm = plt.get_cmap("cividis")

    # Full-canvas background axes with subtle edge anchors to lock aspect ratio under tight save
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=0)
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.set_axis_off()
    ax_bg.add_patch(Rectangle((0.0, 0.0), 1.0, 1.0, facecolor="#FFFFFF", edgecolor="none", zorder=0))

    # --- Top section titles ---
    ax_bg.text(
        0.178,
        0.902,
        "真实奖励函数",
        color=gold_title,
        fontsize=15.5,
        fontweight="bold",
        ha="center",
        va="center",
        zorder=10,
    )
    ax_bg.text(
        0.646,
        0.902,
        "奖励模型",
        color=navy,
        fontsize=15.5,
        fontweight="bold",
        ha="center",
        va="center",
        zorder=10,
    )

    # --- Card geometry ---
    card_ry = 0.022
    card_rx = card_ry / aspect

    # Left card: Ground Truth Reward
    lx, ly, lw, lh = 0.043, 0.046, 0.270, 0.802
    ax_bg.add_patch(
        _rounded_rect_patch(lx, ly, lw, lh, card_rx, card_ry, card_left_bg, card_left_edge, 0.6, zorder=1)
    )

    # Right cards: Accuracy (top) & Reward Variance (bottom)
    rx0, rw = 0.335, 0.623
    hdr_h = 0.066

    # Top card
    ty, th = 0.468, 0.380
    ax_bg.add_patch(
        _rounded_rect_patch(rx0, ty, rw, th, card_rx, card_ry, card_right_bg, card_right_edge, 0.7, zorder=1)
    )
    ax_bg.add_patch(
        PathPatch(
            _rounded_top_rect_path(rx0, ty + th - hdr_h, rw, hdr_h, card_rx, card_ry),
            facecolor=card_right_hdr,
            edgecolor="none",
            zorder=2,
        )
    )
    ax_bg.text(
        rx0 + rw / 2.0,
        ty + th - hdr_h / 2.0,
        "精度",
        color=navy,
        fontsize=11.8,
        fontweight="bold",
        ha="center",
        va="center",
        zorder=10,
    )

    # Bottom card
    by, bh = 0.046, 0.380
    ax_bg.add_patch(
        _rounded_rect_patch(rx0, by, rw, bh, card_rx, card_ry, card_right_bg, card_right_edge, 0.7, zorder=1)
    )
    ax_bg.add_patch(
        PathPatch(
            _rounded_top_rect_path(rx0, by + bh - hdr_h, rw, hdr_h, card_rx, card_ry),
            facecolor=card_right_hdr,
            edgecolor="none",
            zorder=2,
        )
    )
    ax_bg.text(
        rx0 + rw / 2.0,
        by + bh - hdr_h / 2.0,
        "奖励方差",
        color=navy,
        fontsize=11.8,
        fontweight="bold",
        ha="center",
        va="center",
        zorder=10,
    )

    # --- 3D Surface parameters ---
    # Peak positioned along the back-left edge for the canonical (-58 deg) view
    sx, sy = 0.46, 0.52
    peak_left = (-0.86, 0.08)
    peak_mid = (0.0, 0.88)
    peak_right = (0.86, 0.08)

    # 1. Left panel: Ground Truth Reward (viridis)
    gt_dot_fx, gt_dot_fy = _draw_surface_panel(
        fig,
        rect=[0.036, 0.285, 0.284, 0.415],
        cmap=cmap_gt,
        cx=peak_left[0],
        cy=peak_left[1],
        sx=sx,
        sy=sy,
        amp=1.0,
        elev=23.0,
        azim=-58.0,
        dot_xy=(-0.05, -0.05),
        grid_n=30,
        dot_color="#C1C6CE",
        dot_edge="#E8ECF2",
        dot_size=7.0,
        grid_alpha=0.19,
        grid_lw=0.35,
        zoom=1.18,
        z_aspect=0.52,
    )

    # Initial policy annotation with golden elbow arrow
    elbow_y = 0.268
    arrow_end_y = gt_dot_fy - 0.020
    ax_bg.plot([gt_dot_fx, gt_dot_fx + 0.025], [elbow_y, elbow_y], color=gold_arrow, lw=1.45, zorder=22)
    ax_bg.add_patch(
        FancyArrowPatch(
            (gt_dot_fx, elbow_y - 0.001),
            (gt_dot_fx, arrow_end_y),
            arrowstyle="-|>,head_length=5.5,head_width=3.6",
            color=gold_arrow,
            linewidth=1.45,
            mutation_scale=1.0,
            zorder=22,
        )
    )
    ax_bg.text(
        gt_dot_fx + 0.032,
        elbow_y,
        "初始策略",
        color=gold_title,
        fontsize=11.0,
        fontweight="normal",
        va="center",
        ha="left",
        zorder=22,
    )

    # Horizontal column centers for the 3 right-hand sub-panels
    col_centers = [0.436, 0.646, 0.856]
    sub_w = 0.196
    sub_h = 0.238

    # 2. Top row: Accuracy (same peak rotated from left -> center back -> right)
    acc_y = 0.542
    acc_configs = [
        dict(peak=peak_left, elev=22.0, azim=-58.0, dot_xy=(-0.05, -0.05), label="高", bars=3, z_aspect=0.49),
        dict(peak=peak_mid, elev=21.0, azim=-90.0, dot_xy=(0.0, -0.08), label="中", bars=2, z_aspect=0.46),
        dict(peak=peak_right, elev=22.0, azim=-122.0, dot_xy=(0.05, -0.05), label="低", bars=1, z_aspect=0.49),
    ]
    for xc, cfg in zip(col_centers, acc_configs):
        _draw_surface_panel(
            fig,
            rect=[xc - sub_w / 2.0, acc_y, sub_w, sub_h],
            cmap=cmap_rm,
            cx=cfg["peak"][0],
            cy=cfg["peak"][1],
            sx=sx,
            sy=sy,
            amp=1.0,
            elev=cfg["elev"],
            azim=cfg["azim"],
            dot_xy=cfg["dot_xy"],
            grid_n=28,
            dot_color="#C1C6CE",
            dot_edge="#EDF1F7",
            dot_size=5.0,
            grid_alpha=0.14,
            grid_lw=0.28,
            zoom=1.22,
            z_aspect=cfg["z_aspect"],
        )
        _draw_level_pill(ax_bg, xc, 0.514, cfg["label"], cfg["bars"], navy, inactive_bar, aspect=aspect)

    # Connecting arrows in Accuracy row
    acc_arrow_y = 0.654
    for ax_mid in (0.541, 0.751):
        ax_bg.add_patch(
            FancyArrowPatch(
                (ax_mid - 0.015, acc_arrow_y),
                (ax_mid + 0.015, acc_arrow_y),
                arrowstyle="->,head_length=5.5,head_width=4.2",
                color=navy,
                linewidth=1.75,
                mutation_scale=1.0,
                zorder=20,
            )
        )

    # 3. Bottom row: Reward Variance (same view & peak, decreasing peak amplitude)
    var_y = 0.120
    var_configs = [
        dict(amp=1.00, label="高", bars=3),
        dict(amp=0.60, label="中", bars=2),
        dict(amp=0.28, label="低", bars=1),
    ]
    for xc, cfg in zip(col_centers, var_configs):
        _draw_surface_panel(
            fig,
            rect=[xc - sub_w / 2.0, var_y, sub_w, sub_h],
            cmap=cmap_rm,
            cx=peak_left[0],
            cy=peak_left[1],
            sx=sx,
            sy=sy,
            amp=cfg["amp"],
            elev=22.0,
            azim=-58.0,
            dot_xy=(-0.05, -0.05),
            grid_n=28,
            dot_color="#C1C6CE",
            dot_edge="#EDF1F7",
            dot_size=5.0,
            grid_alpha=0.14,
            grid_lw=0.28,
            zoom=1.22,
            z_aspect=0.49,
        )
        _draw_level_pill(ax_bg, xc, 0.092, cfg["label"], cfg["bars"], navy, inactive_bar, aspect=aspect)

    # Connecting arrows in Reward Variance row
    var_arrow_y = 0.232
    for ax_mid in (0.541, 0.751):
        ax_bg.add_patch(
            FancyArrowPatch(
                (ax_mid - 0.015, var_arrow_y),
                (ax_mid + 0.015, var_arrow_y),
                arrowstyle="->,head_length=5.5,head_width=4.2",
                color=navy,
                linewidth=1.75,
                mutation_scale=1.0,
                zorder=20,
            )
        )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
