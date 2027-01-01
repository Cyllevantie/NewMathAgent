# -*- coding: utf-8 -*-
"""d00178: 高维残差曲面流形与低维子空间投影引导演化三维对比图 (ICML 2026 1:1 复刻)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, FancyArrowPatch, Polygon
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _mix(c1, c2, t):
    """Linearly interpolate two RGB/hex colors (t=0 -> c1, t=1 -> c2)."""
    a = np.array(mcolors.to_rgb(c1))
    b = np.array(mcolors.to_rgb(c2))
    return mcolors.to_hex(np.clip(a * (1.0 - t) + b * t, 0.0, 1.0))


def _resolve_theme():
    """Return color palette dictionary, defaulting to original ICML colors and honoring env overrides."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Original sampled palette:
    # ['#F6DAB3', '#92C7E8', '#76B4DF', '#B9D7E6', '#DDECF5', '#C3A291', '#7A7A7A', '#554C4B']
    theme = {
        "title": "#181818",
        "plane_top": "#F9E2BF",
        "plane_bot": "#F3D2A6",
        "plane_edge": "#8A7156",
        "contour_edge": "#C9A57D",
        "contour_rings": ["#FDEAB0", "#F7BD7E", "#ED8464", "#C0404D", "#8B2142"],
        "proj_line": "#3A669B",
        "proj_label": "#6F7378",
        "steer_arrow": "#CC634F",
        "task_arrow": "#2A5DA1",
        "task_label": "#224B84",
        "unaligned_label": "#B63A3A",
        "ht_face": "#65B4EB",
        "ht_edge": "#1A2938",
        "traj_color": "#141414",
        "manifold_edge": "#77AED5",
        "recolor_cmap": None,
        "manifold_stops": [
            (0.00, "#4F9DD2"),
            (0.26, "#76B4DF"),
            (0.54, "#9DCBE8"),
            (0.78, "#C7E0EE"),
            (1.00, "#ECF5FB"),
        ],
    }

    if has_pal:
        pal = get_palette("auto")
        if len(pal) < 5:
            pal = list(pal) + ["#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#E64B35"]
        p0, p1, p2, p3, p4 = pal[0], pal[1], pal[2], pal[3], pal[4]
        theme["plane_top"] = _mix(p1, "#FFFFFF", 0.58)
        theme["plane_bot"] = _mix(p1, "#FFFFFF", 0.34)
        theme["plane_edge"] = _mix(p1, "#222222", 0.45)
        theme["contour_edge"] = _mix(p0, "#333333", 0.25)
        theme["contour_rings"] = [
            _mix(p4, "#FFFFFF", 0.58),
            _mix(p4, p0, 0.35),
            _mix(p0, "#FFFFFF", 0.12),
            p0,
            _mix(p0, "#1E1E1E", 0.42),
        ]
        theme["proj_line"] = p3
        theme["proj_label"] = _mix(p3, "#444444", 0.35)
        theme["steer_arrow"] = p0
        theme["task_arrow"] = p2
        theme["task_label"] = _mix(p2, "#111111", 0.30)
        theme["unaligned_label"] = _mix(p0, "#111111", 0.15)
        theme["ht_face"] = p1
        theme["manifold_edge"] = _mix(p2, "#222222", 0.25)

    if cmap_name:
        theme["recolor_cmap"] = plt.get_cmap(cmap_name)

    return theme


def _surface_coords(u, v):
    """Map parametric coordinates (u, v) in [-1, 1]^2 to 2D projected manifold (X, Y) and height H."""
    # Main hill centered near h_t (left-center ridge)
    hill = 1.06 * np.exp(-((u + 0.24) / 0.54) ** 2 - ((v - 0.12) / 1.18) ** 2)
    # Deep valley trough along the front-center-right flank
    valley = -0.78 * np.exp(-((u - 0.28) / 0.54) ** 2 - ((v + 0.62) / 0.92) ** 2)
    # Right-side sweeping rise into the right tip
    right_up = 0.34 * np.exp(-((u - 0.95) / 0.48) ** 2 - ((v - 0.05) / 1.25) ** 2)
    # Subtle left flank shoulder
    left_sh = 0.20 * np.exp(-((u + 0.88) / 0.48) ** 2 - ((v + 0.05) / 1.15) ** 2)
    # Subtle gentle back wave near right
    back_dip = -0.14 * np.exp(-((u - 0.42) / 0.52) ** 2 - ((v - 0.72) / 0.65) ** 2)

    H = hill + valley + right_up + left_sh + back_dip

    # Perspective footprint matching original oblique view
    X = 5.52 + 3.62 * u + 0.58 * v - 0.10 * v * u
    # Slight narrowing toward the right edge for natural perspective sweep
    y_span = 0.46 - 0.09 * (u + 1.0) * 0.5
    Y = 1.16 + y_span * v + 0.11 * u + H
    return X, Y, H


def _draw_contour_target(ax, cx, cy, rx, ry, theme):
    """Draw floating concentric elliptical Gaussian contours with subtle drop shadow."""
    # Subtle drop shadow
    shadow = Ellipse(
        (cx + 0.02, cy - 0.022), width=2.03 * rx, height=2.08 * ry,
        facecolor="#5A422B", edgecolor="none", alpha=0.18, zorder=4.0,
    )
    ax.add_patch(shadow)

    scales = [1.00, 0.77, 0.54, 0.32, 0.145]
    rings = theme["contour_rings"]
    for i, (sc, col) in enumerate(zip(scales, rings)):
        ec = theme["contour_edge"] if i == 0 else "none"
        lw = 0.65 if i == 0 else 0.0
        ell = Ellipse(
            (cx, cy), width=2.0 * rx * sc, height=2.0 * ry * sc,
            facecolor=col, edgecolor=ec, linewidth=lw, zorder=4.2 + i * 0.05,
        )
        ax.add_patch(ell)


def _draw_gradient_plane(ax, bl, br, tr, tl, theme):
    """Draw the tilted low-dimensional value subspace plane with soft vertical shading."""
    nu, nv = 2, 48
    us = np.linspace(0.0, 1.0, nu)
    vs = np.linspace(0.0, 1.0, nv)
    U, V = np.meshgrid(us, vs)

    bl, br, tr, tl = map(np.asarray, (bl, br, tr, tl))
    bot = (1.0 - U[..., None]) * bl + U[..., None] * br
    top = (1.0 - U[..., None]) * tl + U[..., None] * tr
    P = (1.0 - V[..., None]) * bot + V[..., None] * top

    plane_cmap = mcolors.LinearSegmentedColormap.from_list(
        "plane_grad", [theme["plane_bot"], theme["plane_top"]]
    )
    ax.pcolormesh(
        P[..., 0], P[..., 1], V,
        cmap=plane_cmap, vmin=0.0, vmax=1.0,
        shading="gouraud", rasterized=False, zorder=2.0,
    )
    border = Polygon(
        [bl, br, tr, tl], closed=True,
        facecolor="none", edgecolor=theme["plane_edge"],
        linewidth=0.95, zorder=2.5,
    )
    ax.add_patch(border)


def build_figure(out_png: Path):
    theme = _resolve_theme()

    # Exact aspect ratio of original (638 / 303 = 2.1056)
    W, H_fig = 10.53, 5.00
    fig = plt.figure(figsize=(W, H_fig), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, H_fig)
    ax.set_aspect("equal")
    ax.axis("off")

    # Anchor white canvas so bbox_inches="tight" preserves exact aspect ratio
    ax.add_patch(
        Polygon([(0, 0), (W, 0), (W, H_fig), (0, H_fig)], closed=True, facecolor="#FFFFFF", edgecolor="none", zorder=0)
    )

    # ------------------------------------------------------------------
    # 1. Lower 3D High-Dim Residual Manifold Surface (smooth shaded mesh)
    # ------------------------------------------------------------------
    nu, nv = 170, 90
    u_lin = np.linspace(-1.0, 1.0, nu)
    v_lin = np.linspace(-1.0, 1.0, nv)
    U, V = np.meshgrid(u_lin, v_lin)
    X, Y, H = _surface_coords(U, V)

    # Compute smooth surface shading from height + directional lighting
    du = u_lin[1] - u_lin[0]
    dv = v_lin[1] - v_lin[0]
    dH_dv, dH_du = np.gradient(H, dv, du)

    # Normal vector in (u, v, height) space
    nx = -dH_du * 0.72
    ny = -dH_dv * 0.58
    nz = np.ones_like(H)
    norm = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    nx /= norm
    ny /= norm
    nz /= norm

    # Upper-left soft studio lighting
    lx, ly, lz = -0.46, 0.52, 0.72
    lambert = np.clip(nx * lx + ny * ly + nz * lz, 0.0, 1.0)

    # Blend normalized height with Lambertian shading for luminous ICML aesthetic
    h_norm = (H - H.min()) / (H.max() - H.min() + 1e-9)
    # Gently accentuate the bright ridge on upper-left & deeper blue in front trough
    shade = 0.62 * h_norm + 0.30 * lambert + 0.08 * (V * 0.5 + 0.5)
    shade = np.clip((shade - shade.min()) / (shade.max() - shade.min() + 1e-9), 0.0, 1.0)

    if theme["recolor_cmap"] is not None:
        manifold_cmap = theme["recolor_cmap"]
        vmin, vmax = -0.18, 1.15
        # Remap shade into vivid slice [0.12, 0.92] of user colormap
        shade_plot = 0.12 + 0.80 * shade
        vmin, vmax = 0.0, 1.0
    else:
        manifold_cmap = mcolors.LinearSegmentedColormap.from_list(
            "manifold_ice", theme["manifold_stops"]
        )
        shade_plot = shade
        vmin, vmax = 0.0, 1.0

    ax.pcolormesh(
        X, Y, shade_plot,
        cmap=manifold_cmap, vmin=vmin, vmax=vmax,
        shading="gouraud", rasterized=False, zorder=1.0,
    )

    # Subtle outer rim edges for crisp publication polish
    rim_lw = 0.65
    rim_alpha = 0.52
    ax.plot(X[0, :], Y[0, :], color=theme["manifold_edge"], lw=rim_lw, alpha=rim_alpha, zorder=1.4)
    ax.plot(X[-1, :], Y[-1, :], color=theme["manifold_edge"], lw=0.45, alpha=0.35, zorder=1.4)
    ax.plot(X[:, 0], Y[:, 0], color=theme["manifold_edge"], lw=0.50, alpha=0.38, zorder=1.4)
    ax.plot(X[:, -1], Y[:, -1], color=theme["manifold_edge"], lw=0.50, alpha=0.38, zorder=1.4)

    # Subtle specular contour shimmer lines on the upper surface (very faint)
    # Kept minimal so the surface stays silky smooth like the original

    # ------------------------------------------------------------------
    # 2. Manifold Point h_t, Aligned & Unaligned Trajectories, Arrows
    # ------------------------------------------------------------------
    # Key point h_t near peak ridge
    u_ht, v_ht = -0.22, 0.14
    hx, hy, _ = _surface_coords(u_ht, v_ht)

    # Aligned trajectory (solid black): enters from left flank, crests at h_t, turns forward-down
    u_pre = np.linspace(-0.79, u_ht, 60)
    v_pre = -0.18 + 0.32 * np.sin(np.pi * 0.5 * (u_pre - u_pre[0]) / (u_ht - u_pre[0]))
    x_pre, y_pre, _ = _surface_coords(u_pre, v_pre)

    t_al = np.linspace(0.0, 1.0, 70)
    u_al = u_ht + 0.30 * (t_al ** 0.85)
    v_al = v_ht - 1.02 * (t_al ** 1.35)
    x_al, y_al, _ = _surface_coords(u_al, v_al)

    ax.plot(x_pre, y_pre, color=theme["traj_color"], lw=1.55, solid_capstyle="round", zorder=3.0)
    ax.plot(x_al, y_al, color=theme["traj_color"], lw=1.55, solid_capstyle="round", zorder=3.0)

    # Unaligned trajectory (dashed black): diverges rightward across the slope from h_t
    t_un = np.linspace(0.0, 1.0, 90)
    u_un = u_ht + 0.90 * t_un
    v_un = v_ht - 0.18 * np.sin(np.pi * 0.82 * t_un) - 0.12 * t_un
    # Add subtle deflection bump through the swirl loop
    v_un += 0.10 * np.exp(-((t_un - 0.45) / 0.18) ** 2)
    x_un, y_un, _ = _surface_coords(u_un, v_un)
    ax.plot(
        x_un, y_un, color=theme["traj_color"], lw=1.5,
        linestyle=(0, (4.2, 3.0)), dash_capstyle="round", zorder=2.8,
    )

    # Curved 3D swirl deviation arrow looping around the unaligned trajectory
    u_sw, v_sw = 0.25, -0.05
    sx, sy, _ = _surface_coords(u_sw, v_sw)
    theta = np.linspace(-0.35 * np.pi, 1.18 * np.pi, 80)
    rx_sw, ry_sw = 0.22, 0.28
    # Tilt swirl ellipse slightly rightward to wrap around trajectory axis
    tilt = np.deg2rad(-18)
    ex = rx_sw * np.cos(theta)
    ey = ry_sw * np.sin(theta)
    sw_x = sx + ex * np.cos(tilt) - ey * np.sin(tilt)
    sw_y = sy + ex * np.sin(tilt) + ey * np.cos(tilt)
    ax.plot(sw_x[:-1], sw_y[:-1], color=theme["traj_color"], lw=2.3, solid_capstyle="round", zorder=3.2)
    swirl_head = FancyArrowPatch(
        (sw_x[-6], sw_y[-6]), (sw_x[-1], sw_y[-1]),
        arrowstyle="-|>,head_length=6.0,head_width=3.8",
        color=theme["traj_color"], linewidth=2.0, zorder=3.3,
    )
    ax.add_patch(swirl_head)

    # Task signal tangent arrow starting from h_t
    task_dx, task_dy = 0.98, -0.22
    task_arrow = FancyArrowPatch(
        (hx + 0.06, hy - 0.01), (hx + task_dx, hy + task_dy),
        arrowstyle="-|>,head_length=5.5,head_width=3.2",
        color=theme["task_arrow"], linewidth=2.05, zorder=3.5,
    )
    ax.add_patch(task_arrow)

    # h_t dot right on top of ridge
    ax.scatter(
        [hx], [hy], s=68,
        facecolor=theme["ht_face"], edgecolor=theme["ht_edge"],
        linewidth=1.15, zorder=4.5,
    )

    # ------------------------------------------------------------------
    # 3. Upper Plane: Low-Dim Value Subspace
    # ------------------------------------------------------------------
    bl = (1.92, 3.55)
    br = (8.46, 3.55)
    tr = (9.16, 4.30)
    tl = (2.62, 4.30)
    _draw_gradient_plane(ax, bl, br, tr, tl, theme)

    # Left target: Unstable State
    c1x, c1y = 4.02, 3.91
    _draw_contour_target(ax, c1x, c1y, rx=0.45, ry=0.135, theme=theme)

    # Right target: Stable Target
    c2x, c2y = 6.46, 4.02
    _draw_contour_target(ax, c2x, c2y, rx=0.58, ry=0.18, theme=theme)

    # Correction vector arrow connecting centers on the subspace plane
    corr_arrow = FancyArrowPatch(
        (c1x + 0.05, c1y + 0.005), (c2x - 0.09, c2y + 0.005),
        arrowstyle="-|>,head_length=6.8,head_width=3.9",
        color=theme["traj_color"], linewidth=2.0, zorder=5.2,
    )
    ax.add_patch(corr_arrow)

    # ------------------------------------------------------------------
    # 4. Inter-Space Dashed Projection & Solid Steering Arrow
    # ------------------------------------------------------------------
    # Projection dashed line: bottom of unstable target -> h_t
    ax.plot(
        [c1x - 0.02, hx - 0.02], [c1y - 0.14, hy + 0.08],
        color=theme["proj_line"], lw=1.65,
        linestyle=(0, (4.8, 3.2)), dash_capstyle="round", zorder=3.6,
    )

    # Steering arrow: center of stable target -> h_t
    steer_arrow = FancyArrowPatch(
        (c2x - 0.02, c2y - 0.01), (hx + 0.04, hy + 0.06),
        arrowstyle="-|>,head_length=6.6,head_width=3.7",
        color=theme["steer_arrow"], linewidth=1.85, zorder=5.4,
    )
    ax.add_patch(steer_arrow)

    # ------------------------------------------------------------------
    # 5. Clean Chinese Labels & Formulas (Generous Spacing, Zero Overlap)
    # ------------------------------------------------------------------
    # Top title
    ax.text(
        4.95, 4.65, "低维价值子空间",
        fontsize=13.5, fontweight="bold", color=theme["title"],
        ha="center", va="center", zorder=6.0,
    )

    # Subspace state labels
    ax.text(
        3.40, 4.02, "不稳定状态",
        fontsize=10.2, fontweight="bold", color=theme["title"],
        ha="right", va="center", zorder=6.0,
    )
    ax.text(
        5.18, 4.15, "修正向量",
        fontsize=10.0, fontweight="bold", color=theme["title"],
        ha="center", va="center", zorder=6.0,
    )
    ax.text(
        7.16, 3.81, "稳定目标",
        fontsize=10.2, fontweight="bold", color=theme["title"],
        ha="left", va="center", zorder=6.0,
    )

    # Inter-space arrow labels
    ax.text(
        4.05, 3.06, r"$\Phi(\cdot)$ 投影",
        fontsize=10.5, fontweight="bold", color=theme["proj_label"],
        ha="right", va="center", zorder=6.0,
    )
    ax.text(
        5.82, 3.02, "引导调控",
        fontsize=10.5, fontweight="bold", color=theme["title"],
        ha="left", va="center", zorder=6.0,
    )

    # Manifold trajectory & signal labels
    ax.text(
        5.18, 2.55, "任务信号",
        fontsize=10.5, fontweight="bold", color=theme["task_label"],
        ha="left", va="center", zorder=6.0,
    )
    ax.text(
        7.15, 2.15, "未对齐",
        fontsize=10.8, fontweight="bold", color=theme["unaligned_label"],
        ha="left", va="center", zorder=6.0,
    )
    ax.text(
        hx - 0.02, hy - 0.34, r"$\mathbf{h}_t$",
        fontsize=13.5, fontweight="bold", color=theme["title"],
        ha="center", va="center", zorder=6.0,
    )
    ax.text(
        5.05, 1.15, "对齐轨线",
        fontsize=10.5, fontweight="bold", color=theme["title"],
        ha="right", va="center", zorder=6.0,
    )

    # Bottom title matching original placement
    ax.text(
        0.72, 0.35, "高维残差曲面流形",
        fontsize=13.5, fontweight="bold", color=theme["title"],
        ha="left", va="center", zorder=6.0,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
