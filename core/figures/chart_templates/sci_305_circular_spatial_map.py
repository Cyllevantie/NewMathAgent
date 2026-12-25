import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.cm import ScalarMappable
import numpy as np
from scipy.interpolate import interp1d

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_manifold_data(seed: int = 202505):
    """Synthesize a ring-shaped UMAP pseudotime manifold and principal trajectory."""
    rng = np.random.default_rng(seed)

    # Backbone control points: (t, x, y) extracted to match the reference loop topology
    backbone_pts = np.array([
        [0.0,  -8.65, -2.95],
        [1.5,  -8.20, -2.25],
        [3.0,  -7.20, -2.20],
        [4.5,  -6.10, -2.10],
        [6.0,  -5.15, -1.65],
        [7.5,  -4.85, -0.40],
        [9.0,  -4.95,  0.65],
        [11.0, -5.35,  1.80],
        [13.0, -4.95,  2.85],
        [15.0, -3.90,  3.20],
        [17.0, -3.15,  4.45],
        [19.0, -2.15,  5.35],
        [21.0, -0.85,  6.20],
        [23.0,  0.30,  6.85],
        [25.0,  1.45,  7.05],
        [27.0,  2.60,  7.55],
        [29.0,  3.95,  8.05],
        [31.0,  5.15,  7.75],
        [33.0,  6.00,  6.60],
        [34.5,  6.55,  5.65],
        [36.0,  7.25,  5.55],
        [37.2,  7.85,  5.15],
        [38.5,  8.45,  5.65],
        [39.8,  9.25,  4.70],
        [41.0,  9.55,  3.50],
        [42.2,  9.40,  2.30],
        [43.5,  9.00,  1.00],
        [44.8,  8.85, -0.45],
        [46.0,  8.95, -1.90],
        [47.2,  8.95, -3.55],
        [48.5,  8.85, -5.10],
        [49.5,  8.55, -6.30],
        [50.8,  7.40, -6.70],
        [52.2,  5.95, -7.25],
        [53.8,  4.50, -7.95],
        [55.2,  3.40, -8.85],
        [56.5,  2.35, -8.75],
        [57.8,  1.75, -9.20],
        [59.0,  0.65, -9.15],
        [60.2, -0.60, -9.10],
        [61.5, -1.75, -8.65],
        [62.8, -2.75, -7.95],
        [64.0, -3.70, -7.05],
        [65.0, -4.25, -6.15],
        [65.8, -3.85, -5.50],
    ])

    s_norm = backbone_pts[:, 0] / backbone_pts[-1, 0]
    fx = interp1d(s_norm, backbone_pts[:, 1], kind="quadratic")
    fy = interp1d(s_norm, backbone_pts[:, 2], kind="quadratic")

    # Fine trajectory curve with subtle organic MST-like micro-jitters
    n_traj = 340
    s_traj = np.linspace(0.0, 1.0, n_traj)
    tx = fx(s_traj)
    ty = fy(s_traj)
    # Add small smooth high-freq jitter along interior of curve
    wiggle_env = np.sin(np.pi * s_traj) ** 0.4
    raw_jx = rng.normal(0, 0.11, n_traj)
    raw_jy = rng.normal(0, 0.11, n_traj)
    kernel = np.array([0.2, 0.6, 0.2])
    jx = np.convolve(raw_jx, kernel, mode="same") * wiggle_env
    jy = np.convolve(raw_jy, kernel, mode="same") * wiggle_env
    traj_x = tx + jx
    traj_y = ty + jy

    # Small side-curl near the top-right bend (matches reference loop artifact)
    branch_x = np.array([7.35, 7.65, 8.15, 8.42, 8.32])
    branch_y = np.array([5.58, 5.20, 5.65, 5.38, 4.98])

    # Build rich multi-lobe point cloud mimicking dense UMAP clusters
    # Each tuple: (center_x, center_y, sx, sy, angle_deg, n_pts, t_val, t_jitter)
    blobs = [
        # Start purple bulb (lower-left, dense & bulbous)
        (-8.60, -3.75, 0.72, 0.55,  15, 220,  0.5, 1.2),
        (-7.60, -3.20, 0.90, 0.72,  20, 260,  1.2, 1.6),
        (-6.75, -2.55, 0.72, 0.60, -10, 180,  2.4, 1.8),
        (-5.80, -3.15, 0.48, 0.78,  12, 140,  3.2, 1.5),
        (-5.75, -4.10, 0.42, 0.35, -15,  55,  3.5, 1.0),
        (-7.30, -1.35, 0.35, 0.58, -25,  65,  4.0, 1.4),
        (-5.90, -1.30, 0.68, 0.65,  10, 175,  5.0, 1.8),
        (-5.55,  0.10, 0.58, 0.85,  -8, 175,  7.2, 1.8),
        (-4.50, -0.50, 0.30, 0.45,  15,  45,  6.5, 1.2),
        # Upper-left indigo ascending band
        (-6.20,  1.50, 0.65, 0.75, -18, 185,  9.2, 1.8),
        (-5.95,  2.85, 0.78, 0.68,  20, 210, 11.2, 1.8),
        (-4.85,  3.45, 0.65, 0.55,  30, 165, 12.8, 1.8),
        (-3.60,  4.35, 0.65, 0.50,  35, 155, 14.5, 1.8),
        (-2.25,  5.15, 0.68, 0.55,  28, 150, 16.5, 1.8),
        (-0.85,  5.85, 0.62, 0.50,  25, 130, 18.2, 1.8),
        # Top arch (blue -> teal-blue)
        ( 0.45,  6.65, 0.65, 0.42,  22, 115, 20.0, 1.8),
        ( 1.95,  7.20, 0.65, 0.38,  15, 105, 22.0, 1.8),
        ( 3.55,  7.65, 0.75, 0.48,  12, 145, 24.0, 1.8),
        ( 4.85,  7.45, 0.68, 0.58, -22, 135, 25.8, 1.8),
        ( 5.45,  5.85, 0.42, 0.72,  10,  75, 26.8, 1.5),
        ( 6.65,  5.85, 0.55, 0.38, -25,  80, 28.0, 1.5),
        # Upper-right elbow (teal)
        ( 7.65,  5.45, 0.45, 0.32,  10,  60, 29.8, 1.4),
        ( 8.65,  5.25, 0.55, 0.45, -15,  90, 31.5, 1.5),
        ( 9.25,  4.05, 0.42, 0.68,  15, 100, 33.2, 1.5),
        ( 8.60,  3.15, 0.38, 0.40, -10,  45, 34.0, 1.2),
        # Narrow right vertical stem (emerald green)
        ( 9.25,  2.35, 0.38, 0.68,  -5,  95, 35.8, 1.6),
        ( 8.95,  0.90, 0.32, 0.75,   5,  85, 37.8, 1.5),
        ( 8.95, -0.60, 0.25, 0.68,  -4,  55, 39.8, 1.5),
        ( 8.95, -2.05, 0.30, 0.72,   5,  75, 41.8, 1.5),
        ( 8.95, -3.55, 0.26, 0.65,   0,  55, 43.2, 1.4),
        ( 8.75, -5.05, 0.34, 0.70, -12,  80, 44.8, 1.5),
        ( 8.20, -6.20, 0.42, 0.32,  35,  65, 46.2, 1.5),
        # Bottom-right to bottom arc (green -> lime)
        ( 6.85, -6.85, 0.65, 0.32,  22,  95, 48.0, 1.5),
        ( 5.30, -7.50, 0.68, 0.32,  24,  95, 50.0, 1.5),
        ( 3.90, -8.35, 0.58, 0.36,  28,  90, 51.8, 1.5),
        ( 2.65, -8.90, 0.65, 0.42,  10, 115, 53.5, 1.5),
        ( 1.25, -9.20, 0.65, 0.38,  -5, 110, 55.2, 1.5),
        (-0.20, -9.05, 0.65, 0.36, -15, 105, 56.8, 1.5),
        (-1.60, -8.55, 0.58, 0.38, -28, 100, 58.2, 1.4),
        # Bottom-left yellow arc rising to End
        (-2.85, -7.75, 0.55, 0.42, -38, 105, 59.5, 1.2),
        (-3.80, -6.80, 0.48, 0.42, -48, 100, 60.5, 1.1),
        (-4.35, -5.75, 0.45, 0.42, -25,  95, 61.3, 0.9),
        (-5.25, -4.85, 0.42, 0.38,  25,  80, 61.8, 0.6),
        # Signature yellow spur pointing right from End
        (-3.25, -5.75, 0.36, 0.13,  -8,  22, 62.0, 0.3),
        (-2.30, -5.90, 0.30, 0.12, -12,  16, 62.0, 0.2),
    ]

    xs, ys, ts = [], [], []
    for cx, cy, sx, sy, ang_deg, n_pts, tv, tj in blobs:
        th = np.deg2rad(ang_deg)
        ct, st = np.cos(th), np.sin(th)
        # Truncated normal / radial blend for crisp rounded UMAP cluster edges
        r = np.sqrt(rng.beta(1.8, 1.4, n_pts)) * 1.45
        phi = rng.uniform(0, 2 * np.pi, n_pts)
        ux = r * np.cos(phi) * sx
        uy = r * np.sin(phi) * sy
        px = cx + ux * ct - uy * st
        py = cy + ux * st + uy * ct
        pt = np.clip(tv + rng.normal(0, tj * 0.45, n_pts), 0.0, 62.0)
        xs.append(px)
        ys.append(py)
        ts.append(pt)

    # Add light connecting scatter along backbone so there are no unintended breaks
    n_spine = 650
    s_sp = rng.uniform(0, 1, n_spine)
    # Tighter spread on the narrow right stem (s in 0.56..0.76)
    stem_mask = (s_sp > 0.56) & (s_sp < 0.78)
    spread = np.where(stem_mask, 0.22, 0.38)
    xs.append(fx(s_sp) + rng.normal(0, spread, n_spine))
    ys.append(fy(s_sp) + rng.normal(0, spread, n_spine))
    ts.append(np.clip(s_sp * 62.0 + rng.normal(0, 0.8, n_spine), 0.0, 62.0))

    x_all = np.concatenate(xs)
    y_all = np.concatenate(ys)
    t_all = np.concatenate(ts)

    # Clamp inside clean plot bounds matching reference
    keep = (x_all >= -10.0) & (x_all <= 10.05) & (y_all >= -9.85) & (y_all <= 8.75)
    x_all, y_all, t_all = x_all[keep], y_all[keep], t_all[keep]

    # Mildly shuffle draw order so colors blend naturally without flat layering artifacts
    order = rng.permutation(len(x_all))
    return (
        x_all[order],
        y_all[order],
        t_all[order],
        traj_x,
        traj_y,
        branch_x,
        branch_y,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Palette & theme recolor logic
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_mode = bool(env_pal or env_custom or env_cmap)

    if recolor_mode:
        pal = get_palette("auto")
        if env_cmap and env_cmap.lower() != "viridis":
            cmap = plt.get_cmap(env_cmap)
        elif env_pal or env_custom:
            stops = pal[:5] if len(pal) >= 5 else (pal * 3)[:4]
            cmap = LinearSegmentedColormap.from_list("nma_recolor", stops, N=256)
        else:
            cmap = plt.get_cmap(env_cmap)
        traj_color = "#1A1A1A" if pal[0].upper() in {"#E64B35", "#DC0000", "#BA4629"} else pal[0]
    else:
        cmap = plt.get_cmap("viridis")
        traj_color = "#FD2500"

    x, y, t, traj_x, traj_y, branch_x, branch_y = _build_manifold_data()

    # Exact aspect ratio 559 / 491 = 1.1385
    fig = plt.figure(figsize=(5.59, 4.91), dpi=240, facecolor="#FFFFFF")

    # Main axes positioned to mirror reference spine geometry (x: 120..463/559, y: 96..440/491)
    ax = fig.add_axes([0.215, 0.196, 0.614, 0.700])
    ax.set_facecolor("#FFFFFF")

    norm = Normalize(vmin=0, vmax=62)
    ax.scatter(
        x, y,
        c=t, cmap=cmap, norm=norm,
        s=13.5,
        edgecolors="#1B1B1B",
        linewidths=0.35,
        alpha=1.0,
        rasterized=False,
        zorder=2,
    )

    # Principal trajectory curve & small right-upper branch curl
    ax.plot(traj_x, traj_y, color=traj_color, linewidth=1.25, solid_capstyle="round", solid_joinstyle="round", zorder=4)
    ax.plot(branch_x, branch_y, color=traj_color, linewidth=1.1, solid_capstyle="round", solid_joinstyle="round", zorder=4)

    # Start & End labels localized to Chinese (clean open interior space, zero overlap)
    ax.text(-4.05, -2.80, "起点", fontsize=12.0, color="#111111", ha="left", va="center", zorder=6)
    ax.text(-2.85, -4.70, "终点", fontsize=12.0, color="#111111", ha="left", va="center", zorder=6)

    ax.set_xlim(-11.0, 11.0)
    ax.set_ylim(-11.0, 11.0)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xticks([-10, -5, 0, 5, 10])
    ax.set_yticks([-10, -5, 0, 5, 10])
    ax.tick_params(axis="both", which="major", labelsize=12, width=1.4, length=5.0, colors="#111111", pad=5)

    ax.set_xlabel("UMAP 维度 1", fontsize=13, color="#111111", labelpad=6)
    ax.set_ylabel("UMAP 维度 2", fontsize=13, color="#111111", labelpad=6)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.5)
    ax.spines["bottom"].set_linewidth(1.5)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")

    # Compact inverted colorbar aligned right next to lower quadrant (y = -10 to -5)
    # Main axes y=-10 corresponds to 0.196 + (1/22)*0.700 = 0.228; y=-5 corresponds to 0.196 + (6/22)*0.700 = 0.387
    cax = fig.add_axes([0.848, 0.228, 0.028, 0.159])
    sm = ScalarMappable(norm=Normalize(vmin=0, vmax=62), cmap=cmap)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical")
    cb.outline.set_visible(False)
    cb.set_ticks([0, 20, 40, 60])
    cb.ax.set_yticklabels(["0", "20", "40", "60"])
    cb.ax.invert_yaxis()
    cb.ax.tick_params(axis="y", length=0, pad=5, labelsize=12, colors="#111111")
    cax.set_title("伪时序", fontsize=10.5, color="#111111", pad=7, loc="center")

    # Panel tag at top-left
    fig.text(0.068, 0.875, "f", fontsize=22, fontweight="bold", color="#000000", ha="left", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
