"""1:1 replicated scientific figure: d00148 (Nature - 2D Vector Field, Attractor Zones & Navigation Trajectories)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Patch
import numpy as np
from scipy.interpolate import make_interp_spline

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette

# Global typography matching publication CJK + STIX math standards
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _tint_hex(hex_color: str, white_ratio: float = 0.68) -> str:
    """Blend a HEX color softly toward white for pastel zone fills."""
    r, g, b = mcolors.to_rgb(hex_color)
    nr = r + (1.0 - r) * white_ratio
    ng = g + (1.0 - g) * white_ratio
    nb = b + (1.0 - b) * white_ratio
    return mcolors.to_hex((nr, ng, nb))


def _resolve_colors() -> dict[str, object]:
    """Default to exact original Nature colors; switch dynamically when NMA env vars are set."""
    has_pal_env = bool(
        (os.environ.get("NMA_FIG_PALETTE") or "").strip()
        or (os.environ.get("NMA_FIG_CUSTOM_COLORS") or "").strip()
    )
    has_cmap_env = bool((os.environ.get("NMA_FIG_CMAP") or "").strip())

    # Exact colors sampled from original figure lib1_09616_p05.png
    colors: dict[str, object] = {
        "traj": "#008000",       # Rich navigation green
        "zone": "#C7F6C7",       # Pastel mint green circular zones
        "arrow": "#7E7EFF",      # Periwinkle/lavender dense vector arrows
        "ring": "#4C5D68",       # Slate gray dashed reference circle
        "fail": "#FF0000",       # Alert red blocked/divergent segments
        "goal": "#000000",       # Target origin black star
        "cmap": None,
        "use_cmap": False,
    }

    if has_pal_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 1:
            colors["traj"] = pal[0]
        if len(pal) >= 2:
            colors["arrow"] = pal[1]
        if len(pal) >= 3:
            colors["zone"] = _tint_hex(pal[2], 0.62)
        if len(pal) >= 4:
            colors["fail"] = pal[3]
        if len(pal) >= 5:
            colors["ring"] = pal[4]

    if has_cmap_env:
        cmap_name = os.environ["NMA_FIG_CMAP"].strip()
        try:
            colors["cmap"] = plt.get_cmap(cmap_name)
            colors["use_cmap"] = True
        except Exception:
            colors["cmap"] = None
            colors["use_cmap"] = False

    return colors


# Exact attractor / local potential zone centers (radius = 2.0 m) matched 1:1 to original
ATTRACTOR_ZONES: list[tuple[float, float, float]] = [
    (-6.0, 17.9, 2.0),
    (5.9, 17.9, 2.0),
    (16.0, 16.0, 2.0),
    (-1.0, 12.0, 2.0),
    (16.0, 11.0, 2.0),
    (-17.0, 7.0, 2.0),
    (20.6, 6.0, 2.0),   # Right-edge partial zone (peeks cleanly at x=18.6..20)
    (9.0, 1.0, 2.0),
    (7.0, -7.0, 2.0),
    (-19.9, -9.0, 2.0), # Left-edge partial zone
    (17.0, -16.0, 2.0),
    (5.2, -18.8, 2.0),  # Bottom-edge partial zone
]


def _vector_field(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Smooth autonomous navigation potential flow with gentle harmonic warping and local swirls."""
    r = np.hypot(x, y) + 1e-6
    # Primary radial convergence toward target origin (0, 0)
    u = -x / r
    v = -y / r

    # Subtle large-scale non-radial flow deformation (silky smooth curves across quadrants)
    u += 0.22 * np.sin(0.13 * y + 0.35) + 0.12 * np.cos(0.10 * x - 0.5)
    v += 0.20 * np.sin(0.12 * x - 0.25) - 0.11 * np.cos(0.11 * y + 0.4)

    # Gentle local swirl / potential modulation near each attractor zone
    for cx, cy, rad in ATTRACTOR_ZONES:
        dx = x - cx
        dy = y - cy
        d2 = dx * dx + dy * dy
        w = np.exp(-d2 / (2.0 * (rad * 1.25) ** 2))
        d = np.sqrt(d2) + 0.65
        sign = 1.0 if (cx + cy) >= 0 else -1.0
        u += w * (sign * (-dy / d) * 0.24 - (dx / d) * 0.12)
        v += w * (sign * (dx / d) * 0.24 - (dy / d) * 0.12)

    # Ensure smooth inward pull near the target center so arrows converge cleanly
    center_blend = np.exp(-(r ** 2) / (2.0 * 4.5 ** 2))
    u = (1.0 - 0.70 * center_blend) * u + 0.70 * center_blend * (-x / r)
    v = (1.0 - 0.70 * center_blend) * v + 0.70 * center_blend * (-y / r)

    mag = np.hypot(u, v) + 1e-6
    u_unit = u / mag
    v_unit = v / mag
    length_scale = 0.78 + 0.22 * np.tanh(r / 5.0)
    return u_unit * length_scale, v_unit * length_scale, mag


def _build_smooth_path(waypoints: list[tuple[float, float]], jitter: float, seed: int, n_pts: int = 120) -> tuple[np.ndarray, np.ndarray]:
    """Interpolate smooth organic navigation trajectory with light correlated physical noise."""
    pts = np.asarray(waypoints, dtype=float)
    diffs = np.hypot(np.diff(pts[:, 0]), np.diff(pts[:, 1]))
    s = np.concatenate([[0.0], np.cumsum(diffs)])
    s /= s[-1]

    k = min(3, len(pts) - 1)
    sx = make_interp_spline(s, pts[:, 0], k=k)
    sy = make_interp_spline(s, pts[:, 1], k=k)
    t = np.linspace(0.0, 1.0, n_pts)
    xs = sx(t)
    ys = sy(t)

    if jitter > 0:
        rng = np.random.default_rng(seed)
        raw_x = rng.normal(0.0, jitter, n_pts)
        raw_y = rng.normal(0.0, jitter, n_pts)
        # Smooth noise along path with Gaussian kernel
        ker = np.exp(-np.linspace(-2.2, 2.2, 13) ** 2)
        ker /= ker.sum()
        nx = np.convolve(raw_x, ker, mode="same")
        ny = np.convolve(raw_y, ker, mode="same")
        # Taper perturbations smoothly to zero near target & start
        r_pts = np.hypot(xs, ys)
        center_env = np.clip((r_pts - 1.2) / 5.0, 0.0, 1.0)
        env = (np.sin(np.pi * t) ** 0.75) * center_env
        xs += nx * env
        ys += ny * env

    return xs, ys


def _get_navigation_trajectories() -> list[tuple[np.ndarray, np.ndarray]]:
    """14 optimal autonomous navigation trajectories closely matched to original lib1_09616_p05.png."""
    specs: list[tuple[list[tuple[float, float]], float, int]] = [
        # 1. Top (~90 deg)
        ([(0.0, 20.0), (0.0, 16.0), (-0.4, 12.0), (-1.4, 8.2), (-2.0, 4.5), (-0.8, 1.8), (0.0, 0.0)], 0.28, 11),
        # 2. Upper-right (~45 deg) with small crest around (12.6, 15.0)
        ([(14.3, 14.0), (12.6, 15.0), (11.2, 13.4), (8.2, 9.8), (5.2, 7.2), (2.7, 5.2), (1.3, 2.4), (0.0, 0.0)], 0.24, 12),
        # 3. Right-upper (~22 deg)
        ([(18.6, 7.6), (16.4, 5.9), (12.5, 4.8), (8.2, 4.4), (4.2, 3.8), (1.8, 2.2), (0.0, 0.0)], 0.22, 13),
        # 4. Right (~0 deg) curving smoothly over zone (9, 1)
        ([(20.0, 0.0), (17.2, 2.4), (14.4, 3.7), (10.6, 4.2), (7.6, 4.6), (4.4, 3.7), (2.0, 2.1), (0.0, 0.0)], 0.22, 14),
        # 5. Lower-right-1 (~-23 deg) threading through zone (9, 1)
        ([(18.7, -7.8), (16.2, -4.4), (13.6, -1.8), (11.2, 0.6), (8.6, 1.8), (4.8, 2.2), (2.0, 1.2), (0.0, 0.0)], 0.22, 15),
        # 6. Lower-right-2 (~-45 deg)
        ([(14.2, -14.3), (12.8, -11.0), (11.4, -6.5), (8.8, -2.2), (5.6, -0.5), (2.6, -0.4), (0.0, 0.0)], 0.24, 16),
        # 7. Bottom-right (~-67 deg)
        ([(7.8, -18.5), (4.8, -14.6), (1.8, -10.4), (-0.4, -6.2), (-0.7, -2.6), (0.0, 0.0)], 0.22, 17),
        # 8. Bottom (~-90 deg)
        ([(0.0, -20.0), (-0.9, -16.2), (-1.9, -11.8), (-1.7, -7.4), (-1.1, -3.5), (0.0, 0.0)], 0.25, 18),
        # 9. Bottom-left-1 (~-112 deg)
        ([(-7.6, -18.6), (-7.4, -14.8), (-6.3, -10.8), (-4.0, -6.8), (-1.8, -3.2), (0.0, 0.0)], 0.22, 19),
        # 10. Bottom-left-2 (~-135 deg)
        ([(-14.2, -14.2), (-11.6, -10.8), (-8.4, -7.2), (-5.2, -3.8), (-2.2, -1.5), (0.0, 0.0)], 0.24, 20),
        # 11. Left (~180 deg)
        ([(-20.0, 0.0), (-16.6, -1.8), (-12.5, -2.1), (-7.6, -1.9), (-3.8, -1.2), (-1.4, -0.5), (0.0, 0.0)], 0.20, 21),
        # 12. Upper-left-1 (~156 deg) starting inside zone (-17, 7) with crisp exit jog
        ([(-18.5, 7.6), (-16.9, 7.2), (-16.3, 6.1), (-13.8, 5.4), (-12.5, 5.4), (-9.4, 3.2), (-5.6, 1.8), (-2.4, 0.8), (0.0, 0.0)], 0.16, 22),
        # 13. Upper-left-2 (~135 deg)
        ([(-14.2, 14.2), (-12.8, 12.8), (-9.6, 10.6), (-7.2, 7.2), (-5.0, 3.9), (-2.5, 1.7), (0.0, 0.0)], 0.22, 23),
        # 14. Top-left dramatic hook (~110 deg) exiting zone (-6, 18)
        ([(-7.4, 18.6), (-8.6, 18.9), (-11.6, 18.2), (-12.6, 16.8), (-11.4, 13.6), (-8.5, 10.0), (-5.8, 5.8), (-2.8, 2.2), (0.0, 0.0)], 0.20, 24),
    ]

    paths: list[tuple[np.ndarray, np.ndarray]] = []
    for wps, jit, seed in specs:
        xs, ys = _build_smooth_path(wps, jit, seed, n_pts=120)
        paths.append((xs, ys))
    return paths


def make_figure() -> plt.Figure:
    colors = _resolve_colors()
    traj_color = str(colors["traj"])
    zone_color = str(colors["zone"])
    arrow_color = str(colors["arrow"])
    ring_color = str(colors["ring"])
    fail_color = str(colors["fail"])
    goal_color = str(colors["goal"])
    use_cmap = bool(colors["use_cmap"])
    cmap_obj = colors["cmap"]

    # Match original aspect ratio (803 x 758 -> 1.059) while preserving exact square plot domain
    fig = plt.figure(figsize=(6.85, 6.46), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.165, 0.105, 0.780, 0.780])
    ax.set_facecolor("#FFFFFF")
    ax.set_aspect("equal", adjustable="box")

    # 1. Pastel mint attractor / local potential zones (bottom layer)
    for cx, cy, rad in ATTRACTOR_ZONES:
        patch = Circle(
            (cx, cy),
            radius=rad,
            facecolor=zone_color,
            edgecolor="none",
            alpha=0.95,
            zorder=1,
        )
        ax.add_patch(patch)

    # 2. Delicate dense vector field quiver grid (sleek arrows matching Nature texture)
    gx = np.linspace(-19.4, 19.4, 33)
    gy = np.linspace(-19.4, 19.4, 33)
    XX, YY = np.meshgrid(gx, gy)
    UU, VV, MAG = _vector_field(XX, YY)

    quiver_kwargs = dict(
        angles="xy",
        scale_units="xy",
        scale=1.38,
        pivot="mid",
        width=0.0029,
        headwidth=3.2,
        headlength=4.0,
        headaxislength=3.5,
        alpha=0.82,
        zorder=2,
    )
    if use_cmap and cmap_obj is not None:
        ax.quiver(XX, YY, UU, VV, MAG, cmap=cmap_obj, **quiver_kwargs)
    else:
        ax.quiver(XX, YY, UU, VV, color=arrow_color, **quiver_kwargs)

    # 3. Dashed reference circle (r = 10 m) centered at origin — crisp Nature dash rhythm
    ref_circle = Circle(
        (0.0, 0.0),
        radius=10.0,
        facecolor="none",
        edgecolor=ring_color,
        linewidth=2.0,
        linestyle=(0, (3.2, 2.2)),
        zorder=3,
    )
    ax.add_patch(ref_circle)

    # 4. Smooth dark-green autonomous navigation trajectories + crisp arrowheads near origin
    trajectories = _get_navigation_trajectories()
    for xs, ys in trajectories:
        dists = np.hypot(xs, ys)
        valid = dists >= 0.85
        if np.count_nonzero(valid) >= 4:
            xv, yv = xs[valid], ys[valid]
        else:
            xv, yv = xs[:-2], ys[:-2]

        ax.plot(xv, yv, color=traj_color, linewidth=2.15, solid_capstyle="round", solid_joinstyle="round", zorder=4)

        ax.annotate(
            "",
            xy=(xv[-1], yv[-1]),
            xytext=(xv[-4], yv[-4]),
            arrowprops=dict(
                arrowstyle="-|>",
                color=traj_color,
                lw=0.0,
                mutation_scale=9.2,
                shrinkA=0,
                shrinkB=0,
            ),
            zorder=5,
        )

    # 5. Blocked / divergent red trajectory segments inside top & bottom-left edge zones
    rx1 = np.array([5.3, 6.1, 6.9, 7.7])
    ry1 = np.array([19.75, 19.25, 18.75, 18.22])
    ax.plot(rx1, ry1, color=fail_color, linewidth=2.3, linestyle=(0, (3.2, 1.5)), zorder=6)

    t_loop = np.linspace(0.0, 5.2 * np.pi, 80)
    rx2 = -18.25 + 0.34 * np.cos(t_loop) + 0.20 * np.sin(2.3 * t_loop)
    ry2 = -7.75 + 0.26 * np.sin(1.4 * t_loop) + 0.14 * np.cos(2.7 * t_loop)
    ax.plot(rx2, ry2, color=fail_color, linewidth=2.15, solid_capstyle="round", zorder=6)

    # 6. Central target goal star at (0, 0)
    ax.plot(
        0.0,
        0.0,
        marker="*",
        markersize=16.2,
        markerfacecolor=goal_color,
        markeredgecolor=goal_color,
        markeredgewidth=0.6,
        linestyle="None",
        zorder=7,
    )

    # Axes bounds, ticks, spines (matching Nature clean left+bottom style)
    ax.set_xlim(-20.0, 20.0)
    ax.set_ylim(-20.0, 20.0)
    ticks = [-20, -15, -10, -5, 0, 5, 10, 15, 20]
    ax.set_xticks(ticks)
    ax.set_yticks(ticks)
    ax.tick_params(axis="both", which="major", direction="out", length=4.2, width=0.85, labelsize=10.2, colors="#111827")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["left"].set_color("#111827")
    ax.spines["bottom"].set_color("#111827")

    # Concise Chinese scientific axis labels
    ax.set_xlabel("横向位置 $x$ (m)", fontsize=11.0, labelpad=6, color="#111827")
    ax.set_ylabel("纵向位置 $y$ (m)", fontsize=11.0, labelpad=5, color="#111827")

    # Compact Chinese title & crisp single-row legend tightly tucked above top spine
    fig.text(
        0.025,
        0.955,
        "a",
        fontsize=14.2,
        fontweight="bold",
        color="#111827",
        ha="left",
        va="center",
    )
    fig.text(
        0.555,
        0.955,
        "二维矢量流场、吸引子分区与自主导航最优轨迹",
        fontsize=11.0,
        fontweight="bold",
        color="#111827",
        ha="center",
        va="center",
    )

    legend_handles = [
        Patch(facecolor=zone_color, edgecolor="none", label="吸引子分区"),
        Line2D([0], [0], color=traj_color, lw=2.0, label="导航轨迹"),
        Line2D([0], [0], color=fail_color, lw=2.0, linestyle=(0, (3.2, 1.5)), label="受阻轨迹"),
        Line2D([0], [0], color=ring_color, lw=1.8, linestyle=(0, (3.2, 2.0)), label="参考圆界"),
        Line2D([0], [0], marker="*", color="none", markerfacecolor=goal_color, markeredgecolor=goal_color, markersize=9.5, label="目标原点"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.555, 0.928),
        ncol=5,
        frameon=False,
        fontsize=8.3,
        handlelength=1.45,
        handletextpad=0.38,
        columnspacing=0.95,
    )

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    fig = make_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
