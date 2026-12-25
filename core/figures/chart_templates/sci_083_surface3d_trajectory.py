# -*- coding: utf-8 -*-
"""d00083: 二维动力学势能曲面与相空间演化轨迹图 (1:1 Nature-style replication)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.cm import ScalarMappable
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

try:
    from core.figures.plot_utils import get_colormap  # type: ignore  # noqa: E402
except Exception:
    get_colormap = None


# ---- Typography & vector export defaults ----
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme():
    """Default to exact original Nature muted blue-to-peach palette; honor env overrides."""
    env_pal = str(os.environ.get("NMA_FIG_PALETTE") or "").strip()
    env_custom = str(os.environ.get("NMA_FIG_CUSTOM_COLORS") or "").strip()
    env_cmap = str(os.environ.get("NMA_FIG_CMAP") or "").strip()

    has_pal_override = bool(env_pal or env_custom)
    has_cmap_override = bool(env_cmap)

    if has_pal_override:
        pal = list(get_palette("auto"))
        arrow_color = pal[0]
        traj_color = "#14161A"
        marker_face = pal[min(2, len(pal) - 1)]
        surface_alpha_back = 0.72
        surface_alpha_front = 0.62
    else:
        pal = [
            "#F8DACF",
            "#EFBBB0",
            "#9BA8CC",
            "#C1CCE2",
            "#E4E6ED",
            "#6A6A6F",
            "#444244",
            "#949194",
        ]
        arrow_color = "#2C82C2"
        traj_color = "#0E0F12"
        marker_face = "#9A9A9F"
        surface_alpha_back = 0.56
        surface_alpha_front = 0.50

    if has_cmap_override:
        cmap = None
        if get_colormap is not None:
            try:
                cmap = get_colormap(env_cmap)
            except Exception:
                cmap = None
        if cmap is None:
            try:
                cmap = plt.get_cmap(env_cmap)
            except Exception:
                cmap = None
        if cmap is None:
            cmap = LinearSegmentedColormap.from_list("custom_env", [pal[0], "#F0F2F5", pal[1]])
    elif has_pal_override:
        c_low = pal[1] if len(pal) > 1 else pal[0]
        c_high = pal[0]
        cmap = LinearSegmentedColormap.from_list(
            "nma_pal_div",
            [(0.0, c_low), (0.48, "#EEF1F5"), (1.0, c_high)],
        )
    else:
        # Matches original colorbar (steel-blue -> alabaster -> muted coral-red)
        # which blends over white at ~0.58 alpha to the exact #9BA8CC / #E4E6ED / #F8DACF / #EFBBB0 surface tones.
        cmap = LinearSegmentedColormap.from_list(
            "nature_velocity_div",
            [
                (0.00, "#3A7EB6"),
                (0.16, "#7A98C6"),
                (0.36, "#BCC8E0"),
                (0.50, "#EAEAEF"),
                (0.66, "#F6D5C8"),
                (0.84, "#E6A096"),
                (1.00, "#D26462"),
            ],
        )

    return cmap, arrow_color, traj_color, marker_face, surface_alpha_back, surface_alpha_front


def _wall_grid(p00, p10, p01, p11, nu=90, nv=48):
    """Build bilinearly interpolated 2D projected quad mesh and normalized slope height."""
    u = np.linspace(0.0, 1.0, nu)
    v = np.linspace(0.0, 1.0, nv)
    U, V = np.meshgrid(u, v)

    # Slight parabolic valley curvature near v=0 so crease feels physically smooth
    V_curve = np.power(V, 1.02)

    X = (
        (1 - U) * (1 - V_curve) * p00[0]
        + U * (1 - V_curve) * p10[0]
        + (1 - U) * V_curve * p01[0]
        + U * V_curve * p11[0]
    )
    Y = (
        (1 - U) * (1 - V_curve) * p00[1]
        + U * (1 - V_curve) * p10[1]
        + (1 - U) * V_curve * p01[1]
        + U * V_curve * p11[1]
    )
    return X, Y, U, V


def _smooth_random_walk(points, n_sub=18, jitter=0.0026, seed=7):
    """Generate a natural stochastic Langevin-like trajectory threading through control points."""
    from scipy.interpolate import make_interp_spline
    from scipy.ndimage import gaussian_filter1d

    rng = np.random.default_rng(seed)
    pts = np.asarray(points, dtype=float)
    d = np.hypot(np.diff(pts[:, 0]), np.diff(pts[:, 1]))
    s = np.concatenate([[0.0], np.cumsum(d)])
    s_dense = np.linspace(0.0, s[-1], max(120, len(pts) * n_sub))

    spl_x = make_interp_spline(s, pts[:, 0], k=min(3, len(pts) - 1))
    spl_y = make_interp_spline(s, pts[:, 1], k=min(3, len(pts) - 1))
    xd = spl_x(s_dense)
    yd = spl_y(s_dense)

    # Smooth Brownian-like micro-fluctuations tapered at endpoints
    wx = gaussian_filter1d(rng.normal(0.0, jitter, size=len(s_dense)), sigma=1.6)
    wy = gaussian_filter1d(rng.normal(0.0, jitter, size=len(s_dense)), sigma=1.6)
    taper = np.sin(np.linspace(0.0, np.pi, len(s_dense))) ** 0.35
    return xd + wx * taper, yd + wy * taper


def _build_trajectory():
    """Construct the phase-space trajectory matching the original dynamic excursion & relaxation."""
    from scipy.ndimage import gaussian_filter1d

    rng = np.random.default_rng(42)

    # Segment 1: Tight trapped stochastic cluster near t_0 -> t_50 in left valley
    n1 = 220
    t1 = np.linspace(0.0, 1.0, n1)
    c1x, c1y = 0.348, 0.246
    sx = np.zeros(n1)
    sy = np.zeros(n1)
    sx[0], sy[0] = 0.0, -0.020
    for i in range(1, n1):
        step_x = rng.normal(0.0, 0.0056) - 0.19 * sx[i - 1]
        step_y = rng.normal(0.0, 0.0056) - 0.19 * sy[i - 1]
        sx[i] = sx[i - 1] + step_x
        sy[i] = sy[i - 1] + step_y
    sx = gaussian_filter1d(sx, sigma=0.7)
    sy = gaussian_filter1d(sy, sigma=0.7)
    seg1_x = c1x + sx
    seg1_y = c1y + sy
    # Anchor exact start t_0 and exit t_50
    t_start = np.exp(-((t1 - 0.0) / 0.07) ** 2)
    t_end = np.exp(-((t1 - 1.0) / 0.12) ** 2)
    seg1_x = seg1_x * (1 - t_start) + 0.346 * t_start
    seg1_y = seg1_y * (1 - t_start) + 0.228 * t_start
    seg1_x = seg1_x * (1 - t_end) + 0.362 * t_end
    seg1_y = seg1_y * (1 - t_end) + 0.296 * t_end

    # Segment 2: Perturbation-driven climb strictly inside back/front wall silhouette, graceful loop, descent to t_100
    ctrl_excursion = [
        (0.362, 0.296),
        (0.376, 0.342),
        (0.398, 0.388),
        (0.424, 0.408),
        (0.452, 0.424),
        (0.470, 0.466),
        (0.506, 0.504),
        (0.548, 0.520),
        (0.590, 0.524),
        (0.606, 0.492),
        (0.596, 0.462),
        (0.580, 0.472),
        (0.590, 0.496),
        (0.620, 0.498),
        (0.634, 0.514),
        (0.642, 0.490),
        (0.624, 0.456),
        (0.640, 0.422),
        (0.624, 0.398),
        (0.596, 0.380),
        (0.588, 0.346),
        (0.602, 0.312),
        (0.610, 0.278),
        (0.608, 0.250),
    ]
    seg2_x, seg2_y = _smooth_random_walk(ctrl_excursion, n_sub=18, jitter=0.0028, seed=19)

    # Segment 3: Trapped relaxation along the bottom line attractor leftward from t_100 -> t_170
    ctrl_relax = [
        (0.608, 0.250),
        (0.604, 0.230),
        (0.588, 0.240),
        (0.576, 0.228),
        (0.566, 0.252),
        (0.560, 0.229),
        (0.548, 0.248),
        (0.540, 0.227),
        (0.528, 0.240),
        (0.514, 0.232),
        (0.500, 0.234),
        (0.482, 0.236),
        (0.470, 0.245),
        (0.462, 0.272),
        (0.454, 0.252),
        (0.450, 0.234),
    ]
    seg3_x, seg3_y = _smooth_random_walk(ctrl_relax, n_sub=16, jitter=0.0020, seed=31)
    seg3_y = np.maximum(seg3_y, 0.222)

    x_all = np.concatenate([seg1_x, seg2_x[1:], seg3_x[1:]])
    y_all = np.concatenate([seg1_y, seg2_y[1:], seg3_y[1:]])

    key_pts = {
        "t0": (seg1_x[0], seg1_y[0]),
        "t50": (seg1_x[-1], seg1_y[-1]),
        "t100": (seg2_x[-1], seg2_y[-1]),
        "t170": (seg3_x[-1], seg3_y[-1]),
    }
    return x_all, y_all, key_pts


def main():
    cmap, arrow_color, traj_color, marker_face, alpha_back, alpha_front = _resolve_theme()

    # Exact aspect ratio of lib1_03731_p05.png (603 x 465 -> ar = 1.297)
    fig = plt.figure(figsize=(6.03, 4.65), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # ---- Surface geometry (shifted up +0.055 for balanced margins, keeping exact proportions) ----
    dy = 0.055
    C_L = (0.252, 0.222 + dy)
    C_R = (0.658, 0.217 + dy)
    B_L = (0.332, 0.642 + dy)
    B_R = (0.742, 0.514 + dy)
    F_L = (0.160, 0.468 + dy)
    F_R = (0.600, 0.498 + dy)

    norm = Normalize(vmin=0.0, vmax=1.0)

    # Back wall (silky seamless Gouraud shading, zero polygon seams)
    Xb, Yb, Ub, Vb = _wall_grid(C_L, C_R, B_L, B_R, nu=140, nv=80)
    Zb = np.clip(0.04 + 0.90 * np.power(Vb, 0.92) + 0.06 * (1.0 - Ub) * Vb, 0.0, 1.0)
    pm_back = ax.pcolormesh(
        Xb, Yb, Zb, cmap=cmap, norm=norm, shading="gouraud", alpha=alpha_back, rasterized=True, zorder=1
    )

    # Subtle bottom crease soft valley tone
    uc = np.linspace(0.0, 1.0, 80)
    cx = (1 - uc) * C_L[0] + uc * C_R[0]
    cy = (1 - uc) * C_L[1] + uc * C_R[1]
    ax.plot(cx, cy, color=cmap(norm(0.08)), lw=1.1, alpha=0.45, solid_capstyle="round", zorder=2)

    # Front wall (translucent foreground wall overlapping lower back wall)
    Xf, Yf, Uf, Vf = _wall_grid(C_L, C_R, F_L, F_R, nu=140, nv=76)
    Zf = np.clip(0.03 + 0.87 * np.power(Vf, 0.94) + 0.04 * (1.0 - Uf) * Vf, 0.0, 1.0)
    pm_front = ax.pcolormesh(
        Xf, Yf, Zf, cmap=cmap, norm=norm, shading="gouraud", alpha=alpha_front, rasterized=True, zorder=3
    )

    # Keep subtle edge polish on rims
    ax.plot([B_L[0], B_R[0]], [B_L[1], B_R[1]], color=cmap(norm(0.95)), lw=0.6, alpha=0.18, zorder=2.5)
    ax.plot([F_L[0], F_R[0]], [F_L[1], F_R[1]], color=cmap(norm(0.90)), lw=0.7, alpha=0.22, zorder=3.5)
    _ = (pm_back, pm_front)

    # ---- Black phase-space trajectory ----
    tx, ty, kpts = _build_trajectory()
    ty = ty + dy
    ax.plot(
        tx,
        ty,
        color=traj_color,
        lw=1.95,
        solid_capstyle="round",
        solid_joinstyle="round",
        zorder=6,
    )

    # Milestone markers (t0, t50, t100, t170)
    for key in ("t0", "t50", "t100", "t170"):
        kx, ky = kpts[key][0], kpts[key][1] + dy
        ax.scatter(
            [kx],
            [ky],
            s=36,
            facecolor=marker_face,
            edgecolor=traj_color,
            linewidths=0.95,
            zorder=7,
        )

    # ---- Annotations ----
    # Panel letter (clean Nature anchor)
    ax.text(
        0.072,
        0.742 + dy,
        "a",
        fontsize=19,
        fontweight="bold",
        color="#0F1115",
        ha="left",
        va="center",
    )

    # Title centered above the landscape (crisp Nature clean weight)
    ax.text(
        0.482,
        0.724 + dy,
        "二维动力学势能曲面与相轨迹",
        fontsize=13.5,
        fontweight="normal",
        color="#14161A",
        ha="center",
        va="center",
    )

    # 3D miniature coordinate triad (upper-left)
    ox, oy = 0.206, 0.548 + dy
    ax.plot([ox, ox + 0.088], [oy, oy], color="#14161A", lw=1.35, solid_capstyle="round", zorder=8)
    ax.plot([ox, ox + 0.048], [oy, oy + 0.068], color="#14161A", lw=1.35, solid_capstyle="round", zorder=8)
    ax.plot([ox, ox - 0.022], [oy, oy + 0.082], color="#14161A", lw=1.35, solid_capstyle="round", zorder=8)
    ax.text(ox + 0.044, oy - 0.036, "$x_1$", fontsize=13.5, color="#14161A", ha="center", va="center")
    ax.text(ox + 0.056, oy + 0.068, "$x_2$", fontsize=13.5, color="#14161A", ha="left", va="center")

    # External perturbation callout cleanly above the front-wall rim
    t50_x, t50_y = kpts["t50"][0], kpts["t50"][1] + dy
    ax.text(
        t50_x - 0.008,
        t50_y + 0.132,
        "外部扰动",
        fontsize=11.0,
        color="#14161A",
        ha="center",
        va="bottom",
    )
    ax.text(
        t50_x - 0.006,
        t50_y + 0.088,
        "1",
        fontsize=11.0,
        color="#14161A",
        ha="center",
        va="bottom",
    )
    ax.annotate(
        "",
        xy=(t50_x - 0.002, t50_y + 0.017),
        xytext=(t50_x - 0.004, t50_y + 0.083),
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color="#1E1F24", lw=1.15),
        zorder=8,
    )

    # Time milestone labels
    ax.text(kpts["t0"][0] + 0.010, kpts["t0"][1] + dy - 0.024, "$t_0$", fontsize=12.0, color="#14161A", ha="left", va="top")
    ax.text(t50_x - 0.028, t50_y + 0.008, "$t_{50}$", fontsize=12.0, color="#14161A", ha="right", va="bottom")
    ax.text(kpts["t100"][0] + 0.006, kpts["t100"][1] + dy - 0.048, "$t_{100}$", fontsize=12.0, color="#14161A", ha="left", va="top")
    ax.text(kpts["t170"][0] + 0.002, kpts["t170"][1] + dy - 0.036, "$t_{170}$", fontsize=12.0, color="#14161A", ha="center", va="top")

    # Line attractor label + dotted arrow along bottom
    ax.text(
        0.184,
        0.144 + dy,
        "一维\n线吸引子",
        fontsize=11.5,
        color="#14161A",
        ha="center",
        va="center",
        linespacing=1.22,
    )
    arrow_y0, arrow_y1 = 0.156 + dy, 0.134 + dy
    ax.plot(
        [0.252, 0.568],
        [arrow_y0, arrow_y1],
        color=arrow_color,
        lw=2.1,
        linestyle=(0, (1.5, 1.8)),
        solid_capstyle="round",
        zorder=8,
    )
    head = mpatches.FancyArrowPatch(
        (0.556, arrow_y1 + 0.0008),
        (0.594, arrow_y1 - 0.0018),
        arrowstyle="-|>,head_length=6.8,head_width=3.6",
        color=arrow_color,
        linewidth=0.0,
        mutation_scale=1.0,
        zorder=8,
    )
    ax.add_patch(head)

    # ---- Right-side compact vertical colorbar ----
    cb_ax = fig.add_axes([0.858, 0.350 + dy, 0.015, 0.128])
    sm = ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cb_ax, orientation="vertical")
    cb.set_ticks([])
    cb.outline.set_edgecolor("#14161A")
    cb.outline.set_linewidth(0.9)

    ax.text(0.844, 0.414 + dy, "势能速度", fontsize=11.5, color="#14161A", ha="right", va="center")
    ax.text(0.8655, 0.490 + dy, "高", fontsize=11.0, color="#14161A", ha="center", va="bottom")
    ax.text(0.8655, 0.338 + dy, "低", fontsize=11.0, color="#14161A", ha="center", va="top")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00083.png")
    fig.savefig(out_path, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
