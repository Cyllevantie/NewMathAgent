"""d00163: 规则对称腔体与混沌变形腔体动力学弹射轨迹双联对比图

1:1 pure-Matplotlib replication of circular (regular) vs. Bunimovich stadium (chaotic)
billiard trajectories using exact analytical specular-reflection ray tracing.
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.patches import Rectangle

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def trace_circular_billiard(cx, cy, radius, n_bounces=43, winding=18, theta0=np.pi / 2.0):
    """Exact specular-reflection orbit in a circular cavity.

    A chord step of delta_theta = 2*pi*winding/n_bounces forms a crisp closed
    caustic of radius R * cos(delta_theta / 2).
    """
    dtheta = 2.0 * np.pi * winding / float(n_bounces)
    thetas = theta0 + np.arange(n_bounces + 1) * dtheta
    xs = cx + radius * np.cos(thetas)
    ys = cy + radius * np.sin(thetas)
    # Build individual segments so cmap recoloring works seamlessly
    pts = np.column_stack([xs, ys])
    segs = np.stack([pts[:-1], pts[1:]], axis=1)
    return segs


def _stadium_intersect(px, py, vx, vy, half_L, R, eps=1e-9):
    """Next positive ray-boundary intersection inside a centered Bunimovich stadium.

    Stadium spans x in [-(half_L + R), +(half_L + R)], y in [-R, +R].
    Returns (t_min, x_hit, y_hit, nx, ny) with inward-pointing unit normal (nx, ny).
    """
    best_t = np.inf
    hit_x = hit_y = nx = ny = 0.0

    # Top flat wall y = +R, x in [-half_L, +half_L]
    if vy > eps:
        t = (R - py) / vy
        if eps < t < best_t:
            xh = px + t * vx
            if -half_L - eps <= xh <= half_L + eps:
                best_t, hit_x, hit_y, nx, ny = t, xh, R, 0.0, -1.0

    # Bottom flat wall y = -R, x in [-half_L, +half_L]
    if vy < -eps:
        t = (-R - py) / vy
        if eps < t < best_t:
            xh = px + t * vx
            if -half_L - eps <= xh <= half_L + eps:
                best_t, hit_x, hit_y, nx, ny = t, xh, -R, 0.0, 1.0

    # Right semicircle centered at (+half_L, 0), x >= +half_L
    dx = px - half_L
    b_val = dx * vx + py * vy
    c_val = dx * dx + py * py - R * R
    disc = b_val * b_val - c_val
    if disc >= 0.0:
        sq = np.sqrt(disc)
        for t in (-b_val - sq, -b_val + sq):
            if eps < t < best_t:
                xh = px + t * vx
                if xh >= half_L - eps:
                    yh = py + t * vy
                    inv_r = 1.0 / R
                    best_t, hit_x, hit_y = t, xh, yh
                    nx, ny = -(xh - half_L) * inv_r, -yh * inv_r

    # Left semicircle centered at (-half_L, 0), x <= -half_L
    dx = px + half_L
    b_val = dx * vx + py * vy
    c_val = dx * dx + py * py - R * R
    disc = b_val * b_val - c_val
    if disc >= 0.0:
        sq = np.sqrt(disc)
        for t in (-b_val - sq, -b_val + sq):
            if eps < t < best_t:
                xh = px + t * vx
                if xh <= -half_L + eps:
                    yh = py + t * vy
                    inv_r = 1.0 / R
                    best_t, hit_x, hit_y = t, xh, yh
                    nx, ny = -(xh + half_L) * inv_r, -yh * inv_r

    return best_t, hit_x, hit_y, nx, ny


def trace_stadium_billiard(cx, cy, half_L, radius, n_bounces=460, x0=22.0, y0=-41.0, angle0=1.0873):
    """Exact specular-reflection chaotic orbit in a Bunimovich stadium cavity."""
    px, py = float(x0), float(y0)
    vx, vy = float(np.cos(angle0)), float(np.sin(angle0))
    pts = np.empty((n_bounces + 1, 2), dtype=float)
    pts[0] = (cx + px, cy + py)

    for i in range(1, n_bounces + 1):
        t, hx, hy, nx, ny = _stadium_intersect(px, py, vx, vy, half_L, radius)
        if not np.isfinite(t):
            pts = pts[:i]
            break
        # Normalize normal defensively
        n_norm = np.hypot(nx, ny)
        nx /= n_norm
        ny /= n_norm
        # Specular reflection v' = v - 2 (v·n) n
        dot = vx * nx + vy * ny
        vx -= 2.0 * dot * nx
        vy -= 2.0 * dot * ny
        v_norm = np.hypot(vx, vy)
        vx /= v_norm
        vy /= v_norm
        px, py = hx, hy
        pts[i] = (cx + px, cy + py)

    segs = np.stack([pts[:-1], pts[1:]], axis=1)
    return segs


def stadium_boundary_xy(cx, cy, half_L, radius, n_arc=240):
    """Closed boundary contour of a Bunimovich stadium cavity."""
    t_right = np.linspace(-0.5 * np.pi, 0.5 * np.pi, n_arc)
    t_left = np.linspace(0.5 * np.pi, 1.5 * np.pi, n_arc)
    xr = cx + half_L + radius * np.cos(t_right)
    yr = cy + radius * np.sin(t_right)
    xl = cx - half_L + radius * np.cos(t_left)
    yl = cy + radius * np.sin(t_left)
    xs = np.concatenate([xr, xl, [xr[0]]])
    ys = np.concatenate([yr, yl, [yr[0]]])
    return xs, ys


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Exact native pixel coordinate system matching original 1249 x 541 (ar = 2.3087)
    W, H = 1249.0, 541.0
    fig = plt.figure(figsize=(10.39, 4.50), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, H)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    # White canvas anchor so bbox_inches="tight" preserves exact native whitespace & aspect ratio
    ax.add_patch(Rectangle((0.0, 0.0), W, H, facecolor="#FFFFFF", edgecolor="none", zorder=0))

    # Theme / recolor hook
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_mode = bool(pal_env or custom_env or cmap_env)

    # Default exact sampled/measured original colors (pure vivid red trajectories, pure blue boundary)
    traj_color_default = "#FD1F1F"
    bound_color_default = "#0000FF"

    use_cmap_segments = False
    cmap_obj = None
    if recolor_mode:
        pal = get_palette("auto")
        if cmap_env:
            cmap_obj = plt.get_cmap(cmap_env)
            use_cmap_segments = True
            bound_color = pal[1] if len(pal) > 1 else cmap_obj(0.92)
            traj_color = pal[0]
        else:
            traj_color = pal[0]
            bound_color = pal[1] if len(pal) > 1 else "#222222"
    else:
        traj_color = traj_color_default
        bound_color = bound_color_default

    # Measured geometry (y converted from top-down px to bottom-up data coords)
    R = 169.5
    cy = H - 317.5  # 223.5

    # Panel a: Circular regular cavity
    cx_a = 221.5
    segs_a = trace_circular_billiard(cx_a, cy, R, n_bounces=43, winding=18, theta0=np.pi / 2.0)

    # Panel b: Bunimovich stadium chaotic cavity (L = 334, total width = 673)
    cx_b = 859.5
    half_L = 167.0
    segs_b = trace_stadium_billiard(
        cx_b, cy, half_L, R, n_bounces=450, x0=23.5, y0=-41.2, angle0=1.087312
    )

    # Draw trajectory collections
    if use_cmap_segments and cmap_obj is not None:
        colors_a = cmap_obj(np.linspace(0.08, 0.92, len(segs_a)))
        colors_b = cmap_obj(np.linspace(0.05, 0.95, len(segs_b)))
        lc_a = LineCollection(segs_a, colors=colors_a, linewidths=0.92, capstyle="round", joinstyle="round", zorder=2)
        lc_b = LineCollection(segs_b, colors=colors_b, linewidths=0.70, capstyle="round", joinstyle="round", zorder=2)
    else:
        lc_a = LineCollection(segs_a, colors=traj_color, linewidths=0.92, capstyle="round", joinstyle="round", zorder=2)
        lc_b = LineCollection(segs_b, colors=traj_color, linewidths=0.70, capstyle="round", joinstyle="round", zorder=2)
    ax.add_collection(lc_a)
    ax.add_collection(lc_b)

    # Draw crisp blue boundaries on top
    theta_circ = np.linspace(0.0, 2.0 * np.pi, 481)
    ax.plot(
        cx_a + R * np.cos(theta_circ),
        cy + R * np.sin(theta_circ),
        color=bound_color,
        lw=1.9,
        solid_capstyle="round",
        solid_joinstyle="round",
        zorder=4,
    )
    sx, sy = stadium_boundary_xy(cx_b, cy, half_L, R, n_arc=240)
    ax.plot(
        sx,
        sy,
        color=bound_color,
        lw=1.9,
        solid_capstyle="round",
        solid_joinstyle="round",
        zorder=4,
    )

    # Panel labels & Chinese titles (desensitized terminology)
    label_y = H - 56.0  # matches original y=53..75
    title_y = H - 120.0  # matches original y=111..135

    ax.text(55.0, label_y, "a", fontsize=16, fontweight="bold", color="#000000", ha="left", va="top", zorder=5)
    ax.text(525.0, label_y, "b", fontsize=16, fontweight="bold", color="#000000", ha="left", va="top", zorder=5)

    ax.text(cx_a, title_y, "规则对称腔体", fontsize=14, fontweight="normal", color="#111111", ha="center", va="center", zorder=5)
    ax.text(cx_b, title_y, "混沌变形腔体", fontsize=14, fontweight="normal", color="#111111", ha="center", va="center", zorder=5)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
