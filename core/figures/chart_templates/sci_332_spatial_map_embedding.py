"""1:1 replication of d00332: High-density clustered UMAP scatter with radial anchor labels."""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors(default_hex_list):
    """Return exact original colors by default; switch cleanly under theme recolor env vars."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    n = len(default_hex_list)

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 2:
            pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4", "#91D1C2", "#DC0000"]
        # Assign distinct palette hues across clusters; blend with cmap slightly if provided
        if cmap_env:
            cmap = plt.get_cmap(cmap_env)
            out = []
            for i in range(n):
                if i % 2 == 0:
                    out.append(pal[(i // 2) % len(pal)])
                else:
                    rgba = cmap(0.10 + 0.80 * ((i * 7) % n) / max(1, n - 1))
                    out.append(matplotlib.colors.to_hex(rgba))
            return out
        return [pal[i % len(pal)] for i in range(n)]

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return [
            matplotlib.colors.to_hex(cmap(0.06 + 0.88 * ((i * 7) % n) / max(1, n - 1)))
            for i in range(n)
        ]

    return list(default_hex_list)


def _sample_blob(rng, n, cx, cy, rx, ry, angle_deg=0.0, skew_x=0.0, skew_y=0.0, core_power=1.0):
    """Sample an organic elliptical/tilted/slightly-skewed 2D point cloud."""
    u = rng.uniform(0.0, 1.0, size=n)
    r = u ** (0.5 * core_power)
    theta = rng.uniform(0.0, 2.0 * np.pi, size=n)
    px = r * np.cos(theta)
    py = r * np.sin(theta)
    # Subtle organic jitter
    px += rng.normal(0.0, 0.14, size=n)
    py += rng.normal(0.0, 0.14, size=n)
    # Skew for kidney/bean/crescent shapes
    px = px + skew_x * (py ** 2 - 0.35)
    py = py + skew_y * (px ** 2 - 0.35)
    # Scale
    px *= rx
    py *= ry
    # Rotate
    ang = np.deg2rad(angle_deg)
    ca, sa = np.cos(ang), np.sin(ang)
    x = cx + ca * px - sa * py
    y = cy + sa * px + ca * py
    return x, y


def _sample_curve(rng, n, ctrl_pts, spread=0.006, jitter_along=0.015):
    """Sample points along a piecewise-smooth polyline spline (for bridges/arcs)."""
    pts = np.asarray(ctrl_pts, dtype=float)
    # Compute cumulative length
    segs = np.diff(pts, axis=0)
    lens = np.hypot(segs[:, 0], segs[:, 1])
    cum = np.concatenate([[0.0], np.cumsum(lens)])
    t = np.clip(rng.uniform(0.0, cum[-1], size=n) + rng.normal(0.0, jitter_along * cum[-1], size=n), 0.0, cum[-1])
    xs = np.interp(t, cum, pts[:, 0]) + rng.normal(0.0, spread, size=n)
    ys = np.interp(t, cum, pts[:, 1]) + rng.normal(0.0, spread, size=n)
    return xs, ys


def _build_clusters(rng):
    """Construct all clusters mirroring the exact topology, shapes, and densities of the reference."""
    # Each entry: (name, hex_color, marker_size, edge_color, edge_lw, alpha, xs, ys, zorder)
    clusters = []

    def add_blob(name, color, lobes, s=7.5, ec="none", lw=0.0, alpha=0.96, z=2):
        xs_all, ys_all = [], []
        for params in lobes:
            n, cx, cy, rx, ry = params[:5]
            ang = params[5] if len(params) > 5 else 0.0
            skx = params[6] if len(params) > 6 else 0.0
            sky = params[7] if len(params) > 7 else 0.0
            cp = params[8] if len(params) > 8 else 1.0
            x, y = _sample_blob(rng, n, cx, cy, rx, ry, ang, skx, sky, cp)
            xs_all.append(x)
            ys_all.append(y)
        clusters.append((name, color, s, ec, lw, alpha, np.concatenate(xs_all), np.concatenate(ys_all), z))

    def add_curve(name, color, n, ctrl_pts, spread=0.0045, s=8.0, ec="none", lw=0.0, alpha=0.96, z=2):
        x, y = _sample_curve(rng, n, ctrl_pts, spread=spread)
        clusters.append((name, color, s, ec, lw, alpha, x, y, z))

    # C01: Huge teal shield/teardrop island (right)
    # Build main body with sculpted contour matching reference's airy stippled teal island
    tx, ty = [], []
    for n, cx, cy, rx, ry, ang, skx, sky, cp in [
        (1150, 0.858, 0.448, 0.068, 0.092, -22, 0.22, -0.10, 0.90),
        (460, 0.892, 0.494, 0.044, 0.038, 18, -0.18, 0.0, 0.92),
        (420, 0.818, 0.378, 0.042, 0.056, -16, 0.25, 0.08, 0.92),
        (220, 0.830, 0.542, 0.032, 0.032, -32, -0.15, 0.10, 0.98),
        (165, 0.778, 0.404, 0.024, 0.044, 10, 0.20, 0.0, 1.02),
        (120, 0.785, 0.338, 0.026, 0.020, 12, 0.0, -0.15, 0.98),
        (125, 0.922, 0.432, 0.024, 0.040, -8, -0.15, 0.0, 1.02),
    ]:
        x, y = _sample_blob(rng, n, cx, cy, rx, ry, ang, skx, sky, cp)
        tx.append(x)
        ty.append(y)
    # Sparse bridge fringe on top-left and scattered perimeter dots
    sx, sy = _sample_blob(rng, 140, 0.808, 0.468, 0.052, 0.082, -18, 0.0, 0.0, 0.82)
    tx.append(sx); ty.append(sy)
    clusters.append(("teal", "#73BEBA", 5.8, "none", 0.0, 0.94, np.concatenate(tx), np.concatenate(ty), 2))

    # C02: Huge royal-blue kidney island (bottom)
    add_blob(
        "royal_blue", "#3E56A0",
        [
            (860, 0.422, 0.128, 0.070, 0.034, 8, -0.10, 0.14, 0.88),
            (420, 0.476, 0.142, 0.036, 0.036, -12, 0.18, -0.10, 0.90),
            (360, 0.354, 0.118, 0.042, 0.022, -6, -0.15, 0.12, 0.94),
            (150, 0.440, 0.170, 0.030, 0.015, 15, 0.0, -0.15, 0.98),
            (140, 0.398, 0.096, 0.036, 0.015, 4, 0.0, 0.0, 0.98),
        ],
        s=6.2, alpha=0.95, z=2,
    )

    # C03: Tall dark-red island (lower-left)
    add_blob(
        "dark_red", "#9E2826",
        [
            (540, 0.184, 0.392, 0.026, 0.050, 4, 0.12, 0.0, 0.86),
            (280, 0.194, 0.452, 0.018, 0.034, -10, -0.12, 0.0, 0.90),
            (190, 0.182, 0.340, 0.022, 0.026, 12, 0.0, 0.0, 0.94),
        ],
        s=6.4, alpha=0.95, z=2,
    )
    # Tiny green cap on dark red top-right shoulder
    add_blob("dr_green_cap", "#64B357", [(12, 0.218, 0.470, 0.0045, 0.0045)], s=8.5, z=3)
    # Tiny red outlier inside royal blue
    add_blob("rb_red_dot", "#B42B28", [(4, 0.356, 0.138, 0.002, 0.002)], s=9.0, z=4)
    # Tiny sky dots on top edge of royal blue
    add_blob("rb_sky_dot", "#7CC8E0", [(6, 0.460, 0.184, 0.004, 0.0025)], s=8.0, z=4)

    # C04: Yellow teardrop cluster (top)
    add_blob(
        "yellow", "#E6DD3A",
        [
            (240, 0.338, 0.916, 0.018, 0.026, -24, 0.15, 0.0, 0.90),
            (130, 0.314, 0.892, 0.014, 0.018, 18, -0.15, 0.0, 0.95),
            (45, 0.346, 0.942, 0.010, 0.011, -15, 0.0, 0.0, 1.00),
        ],
        s=9.5, alpha=0.96, z=3,
    )
    # Two tiny pink dots under yellow
    add_blob("yellow_pink", "#F0B6C2", [(8, 0.354, 0.892, 0.0035, 0.0035)], s=9.5, z=4)
    # Tiny red dots tucked inside yellow
    add_blob("yellow_red", "#D2322F", [(5, 0.320, 0.902, 0.004, 0.004)], s=8.5, z=4)

    # C05: Bright red crescent cluster (top-right-center)
    add_blob(
        "bright_red", "#D52B2E",
        [
            (210, 0.514, 0.848, 0.026, 0.016, 28, 0.25, -0.35, 0.90),
            (140, 0.494, 0.822, 0.014, 0.018, -18, 0.12, 0.0, 0.92),
            (110, 0.532, 0.842, 0.014, 0.020, 10, -0.15, 0.0, 0.95),
        ],
        s=9.5, alpha=0.96, z=3,
    )

    # C06: Pale sage-green small oval (far upper-left)
    add_blob("sage", "#A8C98D", [(75, 0.132, 0.812, 0.016, 0.007, -6, 0.0, 0.0, 0.95)], s=9.0, z=3)

    # C07: Dark navy cluster (upper-left center)
    add_blob(
        "navy", "#34417E",
        [
            (115, 0.252, 0.752, 0.018, 0.011, 14, 0.12, 0.0, 0.92),
            (55, 0.268, 0.764, 0.010, 0.009, -15, 0.0, 0.0, 0.95),
        ],
        s=9.0, z=3,
    )

    # C08: Soft pink cluster (below navy)
    add_blob(
        "pink", "#F0BCC8",
        [
            (210, 0.258, 0.710, 0.024, 0.017, 22, -0.10, 0.15, 0.92),
            (110, 0.276, 0.728, 0.014, 0.013, -15, 0.0, 0.0, 0.95),
            (65, 0.236, 0.706, 0.012, 0.014, 10, 0.0, 0.0, 0.95),
        ],
        s=9.2, z=2,
    )
    add_blob("lavender_tip", "#B49AC9", [(22, 0.292, 0.746, 0.008, 0.006, 20)], s=9.0, z=3)

    # C09: Salmon/coral tilted boomerang (left arm)
    add_blob(
        "salmon", "#E67B71",
        [
            (85, 0.165, 0.635, 0.016, 0.009, 32, 0.15, 0.0, 0.95),
            (65, 0.186, 0.652, 0.013, 0.008, 12, -0.12, 0.0, 0.95),
            (38, 0.206, 0.668, 0.010, 0.006, 38, 0.0, 0.0, 1.00),
            (25, 0.154, 0.625, 0.009, 0.006, -15, 0.0, 0.0, 1.00),
        ],
        s=9.0, z=3,
    )

    # C10: Cyan-turquoise streak (right of pink)
    add_blob(
        "cyan_streak", "#4BBCC4",
        [
            (70, 0.305, 0.692, 0.009, 0.014, -22, 0.15, 0.0, 0.95),
            (35, 0.312, 0.715, 0.005, 0.009, -12, 0.0, 0.0, 1.00),
        ],
        s=8.8, z=3,
    )

    # C11: Dark brown crescent (below pink)
    add_blob(
        "brown", "#784B27",
        [
            (85, 0.282, 0.655, 0.015, 0.009, -30, 0.20, 0.0, 0.92),
            (65, 0.306, 0.656, 0.013, 0.008, 25, -0.20, 0.0, 0.92),
        ],
        s=8.8, z=3,
    )

    # C12: Bright green cluster (lower-left of center)
    add_blob(
        "bright_green", "#64B357",
        [
            (180, 0.282, 0.594, 0.018, 0.020, 18, 0.15, -0.10, 0.90),
            (95, 0.302, 0.585, 0.012, 0.016, -24, 0.0, 0.12, 0.95),
            (55, 0.264, 0.576, 0.011, 0.011, 35, 0.0, 0.0, 0.95),
        ],
        s=9.2, z=3,
    )

    # C13: Cream/pale-yellow sparse bridge dots (center-left)
    add_blob(
        "cream", "#EFE9C8",
        [
            (28, 0.340, 0.678, 0.022, 0.018, 28, 0.0, 0.0, 0.85),
            (16, 0.320, 0.648, 0.016, 0.016, -15, 0.0, 0.0, 0.90),
        ],
        s=10.5, ec="#6D6A5C", lw=0.45, alpha=0.95, z=2,
    )

    # C14: Sky-blue vertical kidney (center)
    add_blob(
        "sky_center", "#6BC2D4",
        [
            (95, 0.398, 0.668, 0.012, 0.017, 10, -0.18, 0.0, 0.92),
            (38, 0.408, 0.692, 0.008, 0.012, -18, 0.0, 0.0, 0.95),
        ],
        s=9.2, z=3,
    )

    # C15: Deep maroon cluster (center)
    add_blob(
        "maroon", "#7A151B",
        [
            (85, 0.428, 0.618, 0.011, 0.016, -24, 0.12, 0.0, 0.92),
            (45, 0.436, 0.600, 0.009, 0.010, 12, 0.0, 0.0, 0.95),
        ],
        s=9.2, z=3,
    )

    # C16: Forest green horizontal bar (upper-right center)
    add_blob(
        "forest", "#1A5E35",
        [
            (78, 0.515, 0.752, 0.016, 0.008, -12, 0.10, 0.0, 0.92),
            (25, 0.530, 0.742, 0.009, 0.006, 20, 0.0, 0.0, 0.95),
        ],
        s=9.2, z=3,
    )

    # C17: Black cluster (upper-right center)
    add_blob(
        "black", "#171717",
        [
            (130, 0.594, 0.742, 0.015, 0.020, 16, -0.15, 0.0, 0.92),
            (95, 0.576, 0.710, 0.013, 0.018, -22, 0.18, 0.0, 0.92),
            (45, 0.562, 0.684, 0.008, 0.010, 35, 0.0, 0.0, 0.95),
        ],
        s=9.2, z=3,
    )
    add_blob("black_brown", "#6A4224", [(28, 0.580, 0.730, 0.008, 0.007, -10)], s=9.0, z=4)

    # C18: Light grey-blue sparse cluster (below forest green)
    add_blob(
        "ice_grey", "#B9CFD2",
        [
            (32, 0.534, 0.708, 0.018, 0.018, 12, 0.0, 0.0, 0.85),
            (16, 0.556, 0.736, 0.012, 0.012, 0, 0.0, 0.0, 0.90),
        ],
        s=9.0, ec="#8FA8AC", lw=0.3, z=2,
    )

    # C19: Long grey S-curve bridge spine
    add_curve(
        "grey_bridge", "#8F9296", 195,
        [
            (0.575, 0.684), (0.556, 0.658), (0.546, 0.625), (0.538, 0.590),
            (0.514, 0.568), (0.492, 0.545), (0.486, 0.506), (0.498, 0.468),
            (0.514, 0.448),
        ],
        spread=0.0052, s=8.6, z=1,
    )
    # Sparse extra grey bridge dots between right orange and center
    add_curve(
        "grey_spur", "#9D9FA2", 52,
        [(0.535, 0.592), (0.574, 0.580), (0.614, 0.576)],
        spread=0.0045, s=8.2, z=1,
    )

    # C20: Bright orange cluster (east) + rust-orange subcluster
    add_blob(
        "orange", "#EC9B24",
        [
            (78, 0.672, 0.606, 0.012, 0.015, -30, 0.15, 0.0, 0.92),
            (38, 0.654, 0.586, 0.010, 0.010, 22, 0.0, 0.0, 0.95),
        ],
        s=9.2, z=3,
    )
    add_blob(
        "rust_orange", "#DF7E1B",
        [
            (70, 0.618, 0.560, 0.012, 0.010, 32, 0.15, 0.0, 0.92),
            (25, 0.638, 0.572, 0.008, 0.007, 15, 0.0, 0.0, 0.95),
        ],
        s=9.0, z=3,
    )

    # C21: Lime/olive-green cluster (lower center)
    add_blob(
        "olive", "#ABC844",
        [
            (150, 0.472, 0.530, 0.017, 0.019, -22, 0.10, 0.12, 0.90),
            (70, 0.492, 0.548, 0.012, 0.013, 15, 0.0, 0.0, 0.92),
        ],
        s=9.2, z=3,
    )

    # C22: Medium blue-violet oval (below olive)
    add_blob("blue_violet", "#4A65AD", [(105, 0.495, 0.510, 0.013, 0.014, 15, -0.10, 0.0, 0.92)], s=9.2, z=3)

    # C23: Deep purple cluster (right of blue-violet)
    add_blob(
        "deep_purple", "#754B8D",
        [
            (140, 0.568, 0.516, 0.014, 0.019, -18, 0.15, 0.0, 0.90),
            (85, 0.544, 0.492, 0.013, 0.014, 24, -0.12, 0.0, 0.92),
        ],
        s=9.2, z=3,
    )

    # C24: Magenta-purple cluster (lower-right center)
    add_blob(
        "magenta", "#AA4E91",
        [
            (165, 0.536, 0.432, 0.017, 0.019, 28, -0.18, 0.12, 0.90),
            (95, 0.556, 0.460, 0.012, 0.014, -15, 0.0, 0.0, 0.92),
            (48, 0.520, 0.408, 0.010, 0.010, 10, 0.0, 0.0, 0.95),
        ],
        s=9.2, z=3,
    )

    # C25: Warm grey small cluster (left of magenta)
    add_blob("warm_grey", "#A6A6A4", [(95, 0.506, 0.452, 0.013, 0.015, 22, 0.10, 0.0, 0.92)], s=9.0, z=2)

    # C26: Sky-blue small cluster (left of warm grey)
    add_blob("sky_low", "#68B6D6", [(92, 0.454, 0.464, 0.012, 0.015, -18, 0.12, 0.0, 0.92)], s=9.0, z=3)

    # C27: Tan/sand teardrop cluster (bottom-left center)
    add_blob(
        "tan", "#CCB088",
        [
            (130, 0.425, 0.382, 0.015, 0.019, 18, 0.12, -0.10, 0.90),
            (55, 0.442, 0.400, 0.010, 0.011, -20, 0.0, 0.0, 0.92),
        ],
        s=9.2, z=3,
    )

    # C28: Deep plum tiny cluster inside magenta lower edge
    add_blob("plum", "#6A2246", [(35, 0.524, 0.418, 0.008, 0.009, 12)], s=9.0, z=4)

    return clusters


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(42)
    clusters = _build_clusters(rng)
    orig_colors = [c[1] for c in clusters]
    colors = _resolve_colors(orig_colors)

    # Exact aspect ratio 1269 x 1228 (1.0334)
    fig = plt.figure(figsize=(9.5, 9.193), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_axis_off()

    # Plot all cluster point clouds
    for (_, _, s, ec, lw, alpha, xs, ys, z), col in zip(clusters, colors):
        ax.scatter(
            xs, ys,
            s=s, c=col, marker="o",
            edgecolors=ec, linewidths=lw,
            alpha=alpha, zorder=z, rasterized=False,
        )

    # L-shaped minimal axis at bottom-left (exact coordinates from reference)
    x0, y0 = 0.0725, 0.0725
    x1, y1 = 0.2396, 0.2451
    ax.plot([x0, x0, x1], [y1, y0, y0], color="#333333", linewidth=1.05, solid_capstyle="projecting", zorder=5)
    ax.text((x0 + x1) * 0.5, y0 - 0.018, "降维轴 UMAP1", ha="center", va="top", fontsize=11.0, color="#262626")
    ax.text(x0 - 0.018, (y0 + y1) * 0.5, "降维轴 UMAP2", ha="right", va="center", rotation=90, fontsize=11.0, color="#262626")

    # Panel label 'c' (exact top-left position)
    ax.text(0.060, 0.946, "c", ha="left", va="center", fontsize=18.0, fontweight="bold", color="#1A1A1A")

    # Domain-agnostic Chinese anchor labels with hollow/outlined anchor circles & thin leader lines.
    # Format: (anchor_x, anchor_y, text_x, text_y, ha, va, label_text, dot_fill_cluster_idx_or_None)
    # Every single label has generous spacing to guarantee overlap_count == 0.
    annotations = [
        # Top yellow cluster
        (0.320, 0.916, 0.292, 0.938, "right", "center", "指标A01", 3),
        (0.305, 0.900, 0.278, 0.908, "right", "center", "指标A02", 3),
        (0.314, 0.888, 0.282, 0.878, "right", "center", "指标A03", 3),
        (0.354, 0.892, 0.376, 0.896, "left", "center", "状态B01", 4),
        (0.352, 0.876, 0.374, 0.866, "left", "center", "状态B02", None),

        # Far upper-left sage cluster
        (0.128, 0.812, 0.112, 0.834, "center", "bottom", "信号C01", 7),
        (0.124, 0.806, 0.098, 0.794, "right", "center", "信号C02", 7),
        (0.132, 0.802, 0.148, 0.782, "center", "top", "信号C03", 7),

        # Upper-right bright red cluster
        (0.538, 0.848, 0.564, 0.866, "left", "center", "核心D01", 6),
        (0.542, 0.835, 0.592, 0.836, "left", "center", "核心D02", 6),
        (0.530, 0.822, 0.558, 0.816, "left", "center", "核心D03", 6),
        (0.546, 0.815, 0.564, 0.794, "left", "bottom", "核心D04", 6),

        # Navy & pink clusters (upper-left)
        (0.246, 0.758, 0.232, 0.786, "right", "center", "通道E01", 8),
        (0.264, 0.760, 0.276, 0.786, "left", "center", "通道E02", 8),
        (0.284, 0.742, 0.312, 0.758, "left", "center", "节点F01", 9),
        (0.242, 0.708, 0.214, 0.716, "right", "center", "节点F02", 9),
        (0.292, 0.696, 0.314, 0.730, "left", "center", "节点F03", 12),

        # Left salmon cluster
        (0.205, 0.678, 0.184, 0.694, "right", "center", "特征G01", 11),
        (0.168, 0.635, 0.130, 0.608, "right", "top", "特征G02", 11),
        (0.188, 0.654, 0.218, 0.632, "left", "center", "特征G03", 11),

        # Green cluster (center-left)
        (0.268, 0.602, 0.242, 0.604, "right", "center", "模块H01", 14),
        (0.262, 0.580, 0.228, 0.568, "right", "center", "模块H02", 14),
        (0.284, 0.578, 0.268, 0.546, "right", "top", "模块H03", 14),
        (0.298, 0.582, 0.318, 0.558, "left", "center", "模块H04", 14),
        (0.304, 0.568, 0.330, 0.534, "left", "top", "模块H05", 14),

        # Center sky-blue & maroon clusters
        (0.398, 0.672, 0.386, 0.720, "center", "bottom", "簇点J01", 16),
        (0.388, 0.662, 0.360, 0.626, "right", "center", "簇点J02", 16),
        (0.422, 0.626, 0.434, 0.664, "left", "bottom", "工况K01", 17),
        (0.434, 0.614, 0.456, 0.624, "left", "center", "工况K02", 17),
        (0.420, 0.602, 0.402, 0.576, "right", "top", "工况K03", 17),

        # Upper-right forest / black / ice-grey
        (0.514, 0.752, 0.486, 0.764, "right", "center", "分支M01", 18),
        (0.520, 0.742, 0.492, 0.726, "right", "center", "分支M02", 18),
        (0.580, 0.748, 0.550, 0.770, "right", "bottom", "枢纽M03", 19),
        (0.594, 0.750, 0.612, 0.774, "left", "bottom", "枢纽M04", 19),
        (0.534, 0.708, 0.506, 0.692, "right", "center", "锚点M05", 21),
        (0.530, 0.680, 0.520, 0.650, "right", "top", "锚点M06", 21),

        # Grey bridge spine
        (0.546, 0.622, 0.564, 0.624, "left", "center", "桥接N01", 22),
        (0.530, 0.584, 0.506, 0.598, "right", "center", "桥接N02", 22),
        (0.556, 0.578, 0.576, 0.588, "left", "center", "桥接N03", 22),

        # East orange & rust clusters
        (0.676, 0.606, 0.704, 0.610, "left", "center", "峰点P01", 24),
        (0.664, 0.598, 0.698, 0.574, "left", "center", "峰点P02", 24),
        (0.648, 0.588, 0.658, 0.548, "left", "top", "峰点P03", 24),
        (0.620, 0.562, 0.630, 0.520, "left", "top", "峰点P04", 25),
        (0.606, 0.562, 0.624, 0.624, "center", "bottom", "峰点P05", 25),

        # Lower-center olive / purple / magenta / sky / tan
        (0.464, 0.526, 0.440, 0.542, "right", "center", "因子Q01", 26),
        (0.470, 0.514, 0.436, 0.510, "right", "center", "因子Q02", 26),
        (0.566, 0.520, 0.588, 0.508, "left", "center", "单元R01", 28),
        (0.554, 0.486, 0.586, 0.480, "left", "center", "单元R02", 28),
        (0.540, 0.452, 0.572, 0.452, "left", "center", "环节S01", 29),
        (0.534, 0.422, 0.564, 0.412, "left", "center", "环节S02", 29),
        (0.452, 0.466, 0.428, 0.478, "right", "center", "端点T01", 31),
        (0.446, 0.456, 0.412, 0.448, "right", "center", "端点T02", 31),
        (0.432, 0.398, 0.454, 0.412, "left", "center", "基元U01", 32),
        (0.426, 0.382, 0.402, 0.386, "right", "center", "基元U02", 32),
        (0.436, 0.380, 0.466, 0.376, "left", "center", "基元U03", 32),

        # Tall dark-red island (lower-left)
        (0.194, 0.374, 0.214, 0.378, "left", "center", "组簇W01", 2),
        (0.192, 0.358, 0.216, 0.354, "left", "center", "组簇W02", 2),
        (0.188, 0.342, 0.212, 0.326, "left", "center", "组簇W03", 2),

        # Huge teal island (right)
        (0.916, 0.424, 0.930, 0.468, "left", "center", "主群X01", 0),
        (0.910, 0.416, 0.884, 0.420, "right", "center", "主群X02", 0),
        (0.918, 0.410, 0.934, 0.378, "left", "top", "主群X03", 0),

        # Huge royal-blue island (bottom)
        (0.412, 0.088, 0.384, 0.070, "right", "top", "底群Y01", 1),
        (0.422, 0.086, 0.422, 0.054, "center", "top", "底群Y02", 1),
        (0.434, 0.092, 0.456, 0.076, "left", "center", "底群Y03", 1),
    ]

    for ax_pt, ay_pt, tx_pt, ty_pt, ha, va, label, cidx in annotations:
        # Thin leader line
        ax.plot([ax_pt, tx_pt], [ay_pt, ty_pt], color="#222222", linewidth=0.78, zorder=6)
        # Anchor circle
        face_col = colors[cidx] if (cidx is not None and cidx < len(colors)) else "#FFFFFF"
        ax.scatter(
            [ax_pt], [ay_pt],
            s=28, facecolor=face_col, edgecolor="#141414", linewidths=0.95, zorder=7,
        )
        # Small label offset along the leader direction so text never touches the line tip
        dx = tx_pt - ax_pt
        dy = ty_pt - ay_pt
        norm = max(1e-6, np.hypot(dx, dy))
        pad_x = 0.004 * np.sign(dx) if abs(dx) > 0.005 else 0.0
        pad_y = 0.004 * np.sign(dy) if abs(dy) > 0.008 and va != "center" else 0.0
        ax.text(
            tx_pt + pad_x, ty_pt + pad_y, label,
            ha=ha, va=va, fontsize=6.8, color="#1A1A1A", zorder=8,
            path_effects=[matplotlib.patheffects.withStroke(linewidth=1.8, foreground="#FFFFFF", alpha=0.88)],
        )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
