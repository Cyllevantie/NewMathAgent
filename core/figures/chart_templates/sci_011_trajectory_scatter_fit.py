"""Dev Cell-style pseudotime trajectory replication: Complex system state manifold & multi-branch phase trajectory."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.interpolate import make_interp_spline

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    def get_palette(name="auto"):
        return ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]


def _resolve_colors() -> dict[str, str]:
    use_dynamic = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_dynamic:
        pal = list(get_palette("auto"))
        while len(pal) < 4:
            pal.extend(pal)
        return {
            "p1": pal[0],
            "p2": pal[1],
            "p3": pal[2],
            "ink": "#242021",
            "line": "#565552",
            "branch_edge": pal[1],
            "leaf_fill": "#D2D5D5",
            "root_fill": "#FFFFFF",
        }
    return {
        "p1": "#8DCACB",       # G1 -> 相态 I (aqua teal)
        "p2": "#D74F5B",       # S  -> 相态 II (coral crimson)
        "p3": "#E6D547",       # G2M -> 相态 III (golden yellow)
        "ink": "#242021",
        "line": "#565552",
        "branch_edge": "#C9434F",
        "leaf_fill": "#C9CCCC",
        "root_fill": "#FFFFFF",
    }


def _organic_curve(
    pts: list[tuple[float, float]],
    n: int = 120,
    wiggle: float = 0.0045,
    rng: np.random.Generator | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Build a smooth spline through control points with authentic principal-graph micro-wiggles."""
    arr = np.array(pts, dtype=float)
    d = np.sqrt(np.sum(np.diff(arr, axis=0) ** 2, axis=1))
    t = np.concatenate([[0.0], np.cumsum(d)])
    if t[-1] == 0:
        return arr[:, 0], arr[:, 1]
    t /= t[-1]
    ts = np.linspace(0.0, 1.0, n)
    k = min(3, len(arr) - 1)
    if k >= 2:
        sx = make_interp_spline(t, arr[:, 0], k=k)
        sy = make_interp_spline(t, arr[:, 1], k=k)
        xs, ys = sx(ts), sy(ts)
    else:
        xs = np.interp(ts, t, arr[:, 0])
        ys = np.interp(ts, t, arr[:, 1])

    if rng is not None and wiggle > 0:
        env = np.sin(np.pi * ts)
        freq1 = rng.uniform(5.0, 8.5)
        freq2 = rng.uniform(13.0, 20.0)
        freq3 = rng.uniform(24.0, 34.0)
        ph1, ph2, ph3 = rng.uniform(0, 2 * np.pi, 3)
        dx = wiggle * env * (
            0.52 * np.sin(freq1 * np.pi * ts + ph1)
            + 0.30 * np.sin(freq2 * np.pi * ts + ph2)
            + 0.18 * np.sin(freq3 * np.pi * ts + ph3)
        )
        dy = wiggle * env * (
            0.52 * np.cos(freq1 * np.pi * ts + ph2)
            + 0.30 * np.sin(freq2 * np.pi * ts + ph1)
            + 0.18 * np.cos(freq3 * np.pi * ts + ph3)
        )
        xs += dx
        ys += dy
    return xs, ys


def _cloud_along(
    xs: np.ndarray,
    ys: np.ndarray,
    n_pts: int,
    spread_x: float,
    spread_y: float,
    weights: tuple[float, float, float],
    rng: np.random.Generator,
    bias_xy: tuple[float, float] = (0.0, 0.0),
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Sample crisp hugging scatter points around a curve backbone with phase probabilities."""
    if n_pts <= 0:
        return np.empty(0), np.empty(0), np.empty(0, dtype=int)
    idx = rng.integers(0, len(xs), size=n_pts)
    rx = np.clip(rng.normal(0.0, spread_x, size=n_pts), -2.2 * spread_x, 2.2 * spread_x)
    ry = np.clip(rng.normal(0.0, spread_y, size=n_pts), -2.2 * spread_y, 2.2 * spread_y)
    px = xs[idx] + bias_xy[0] + rx
    py = ys[idx] + bias_xy[1] + ry
    probs = np.array(weights, dtype=float)
    probs /= probs.sum()
    cls = rng.choice([0, 1, 2], size=n_pts, p=probs)
    return px, py, cls


def main() -> None:
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans CJK SC",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["mathtext.fontset"] = "stix"

    c = _resolve_colors()
    rng = np.random.default_rng(20260511)

    # Exact aspect ratio of lib1_12848_p01.png: 1183 / 1118 = 1.0581
    fig = plt.figure(figsize=(8.46, 8.0), facecolor="#FFFFFF")
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.94])
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)

    # -------------------------------------------------------------------------
    # Trajectory skeleton segments (faithful 3-wing manifold topology)
    # -------------------------------------------------------------------------
    segments = [
        # === Central-upper tower ===
        # Apex peak right descending twig (almost bare like original Monocle3 apex)
        {"pts": [(0.452, 0.858), (0.478, 0.808), (0.488, 0.752), (0.494, 0.718)], "wig": 0.005, "n": 18, "sx": 0.004, "sy": 0.004, "w": (0.1, 0.9, 0.0)},
        # Apex down-left to main upper bifurcation (sparse stem)
        {"pts": [(0.452, 0.858), (0.422, 0.798), (0.398, 0.746), (0.382, 0.692)], "wig": 0.005, "n": 75, "sx": 0.011, "sy": 0.011, "w": (0.06, 0.94, 0.0)},
        # Short upper-left twig (dense coral-red cap)
        {"pts": [(0.382, 0.692), (0.354, 0.706), (0.332, 0.696)], "wig": 0.004, "n": 240, "sx": 0.014, "sy": 0.013, "w": (0.04, 0.96, 0.0)},
        # Left-central spine descending to main hub (rich aqua-teal belly!)
        {"pts": [(0.382, 0.692), (0.362, 0.642), (0.376, 0.598), (0.392, 0.556), (0.390, 0.522), (0.366, 0.486), (0.368, 0.434), (0.398, 0.376), (0.402, 0.312), (0.386, 0.258)],
         "wig": 0.007, "n": 1050, "sx": 0.025, "sy": 0.022, "w": (0.86, 0.14, 0.0), "bias": (-0.012, -0.01)},
        # Side left upper loop branch (mostly teal with slight coral top edge)
        {"pts": [(0.362, 0.618), (0.332, 0.592), (0.304, 0.578), (0.288, 0.556)], "wig": 0.005, "n": 380, "sx": 0.018, "sy": 0.018, "w": (0.82, 0.18, 0.0)},
        {"pts": [(0.392, 0.556), (0.358, 0.542), (0.334, 0.526)], "wig": 0.004, "n": 240, "sx": 0.015, "sy": 0.015, "w": (0.94, 0.06, 0.0)},
        # Side left lower curved ear (pure teal)
        {"pts": [(0.366, 0.434), (0.346, 0.402), (0.322, 0.418), (0.310, 0.464)], "wig": 0.005, "n": 360, "sx": 0.016, "sy": 0.018, "w": (0.96, 0.04, 0.0)},
        # Right-central descending flank (crisp coral-red S band!)
        {"pts": [(0.382, 0.692), (0.422, 0.654), (0.456, 0.618), (0.478, 0.580), (0.484, 0.524), (0.486, 0.464), (0.492, 0.412)],
         "wig": 0.006, "n": 1020, "sx": 0.022, "sy": 0.020, "w": (0.08, 0.92, 0.0), "bias": (0.010, 0.004)},
        # Right-central short twig
        {"pts": [(0.478, 0.580), (0.506, 0.568), (0.522, 0.542)], "wig": 0.004, "n": 180, "sx": 0.012, "sy": 0.013, "w": (0.04, 0.96, 0.0)},

        # === Left wing / crescent lobe ===
        # Horizontal wavy bridge leftwards
        {"pts": [(0.386, 0.258), (0.332, 0.246), (0.278, 0.252), (0.228, 0.242), (0.186, 0.252), (0.132, 0.284)],
         "wig": 0.006, "n": 460, "sx": 0.016, "sy": 0.014, "w": (0.92, 0.08, 0.0)},
        # Far left outer ascending arc (bright teal inner, coral rim)
        {"pts": [(0.132, 0.284), (0.106, 0.314), (0.102, 0.352), (0.124, 0.388), (0.142, 0.418), (0.162, 0.440), (0.178, 0.446)],
         "wig": 0.005, "n": 580, "sx": 0.015, "sy": 0.015, "w": (0.80, 0.20, 0.0)},
        # Left lobe internal descending curl (teal)
        {"pts": [(0.142, 0.418), (0.186, 0.408), (0.194, 0.366), (0.218, 0.332), (0.226, 0.312)],
         "wig": 0.005, "n": 420, "sx": 0.017, "sy": 0.017, "w": (0.95, 0.05, 0.0)},
        {"pts": [(0.124, 0.388), (0.148, 0.368), (0.158, 0.346)], "wig": 0.003, "n": 130, "sx": 0.011, "sy": 0.012, "w": (0.95, 0.05, 0.0)},
        # Bottom-left drooping tail (coral-red tint)
        {"pts": [(0.132, 0.284), (0.148, 0.236), (0.176, 0.186)], "wig": 0.004, "n": 320, "sx": 0.015, "sy": 0.013, "w": (0.18, 0.82, 0.0)},

        # === Bottom root cluster & cross-bridge ===
        {"pts": [(0.386, 0.258), (0.432, 0.228), (0.464, 0.228), (0.502, 0.220), (0.532, 0.218)],
         "wig": 0.005, "n": 480, "sx": 0.019, "sy": 0.018, "w": (0.64, 0.36, 0.0)},
        # Upward small twigs in bottom cluster (teal)
        {"pts": [(0.446, 0.228), (0.456, 0.258), (0.466, 0.282)], "wig": 0.004, "n": 170, "sx": 0.014, "sy": 0.013, "w": (0.86, 0.14, 0.0)},
        {"pts": [(0.502, 0.220), (0.520, 0.256), (0.534, 0.278)], "wig": 0.004, "n": 180, "sx": 0.013, "sy": 0.013, "w": (0.90, 0.10, 0.0)},
        # Downward loop into bottom coral cluster (rich red compact cap)
        {"pts": [(0.502, 0.220), (0.534, 0.192), (0.528, 0.156), (0.492, 0.148), (0.452, 0.142), (0.422, 0.122), (0.452, 0.102), (0.482, 0.078)],
         "wig": 0.006, "n": 760, "sx": 0.022, "sy": 0.017, "w": (0.18, 0.82, 0.0), "bias": (-0.008, -0.006)},
        {"pts": [(0.532, 0.176), (0.562, 0.172), (0.580, 0.166)], "wig": 0.003, "n": 110, "sx": 0.011, "sy": 0.010, "w": (0.84, 0.16, 0.0)},
        {"pts": [(0.422, 0.122), (0.398, 0.136)], "wig": 0.002, "n": 90, "sx": 0.010, "sy": 0.010, "w": (0.06, 0.94, 0.0)},

        # === Right sweeping golden wing (相态 III) ===
        # Transition bridge (sleek red-gold horizontal bridge)
        {"pts": [(0.532, 0.218), (0.602, 0.216), (0.682, 0.216)],
         "wig": 0.005, "n": 190, "sx": 0.016, "sy": 0.007, "w": (0.02, 0.56, 0.42)},
        # Main golden sweep and upper return curl
        {"pts": [(0.682, 0.216), (0.768, 0.220), (0.846, 0.240), (0.908, 0.278), (0.940, 0.318), (0.922, 0.362), (0.874, 0.404), (0.826, 0.418), (0.790, 0.456)],
         "wig": 0.005, "n": 980, "sx": 0.015, "sy": 0.013, "w": (0.0, 0.01, 0.99)},
        # Inner horizontal golden spur
        {"pts": [(0.920, 0.326), (0.874, 0.324), (0.834, 0.312), (0.806, 0.316)],
         "wig": 0.004, "n": 310, "sx": 0.013, "sy": 0.012, "w": (0.0, 0.0, 1.0)},
    ]

    # Collect all scatter points and draw curved backbones
    all_px, all_py, all_cls = [], [], []
    curves = []
    for seg in segments:
        xs, ys = _organic_curve(seg["pts"], n=100, wiggle=seg["wig"], rng=rng)
        curves.append((xs, ys))
        px, py, cls = _cloud_along(
            xs, ys,
            n_pts=seg["n"],
            spread_x=seg["sx"],
            spread_y=seg["sy"],
            weights=seg["w"],
            rng=rng,
            bias_xy=seg.get("bias", (0.0, 0.0)),
        )
        all_px.append(px)
        all_py.append(py)
        all_cls.append(cls)

    # Subtle extra wispy scatter caps matching original silhouette
    # 1) Upper-right coral cap right on top golden tip (0.79, 0.475)
    all_px.append(np.clip(rng.normal(0.790, 0.008, 42), 0.772, 0.808))
    all_py.append(np.clip(rng.normal(0.478, 0.011, 42), 0.456, 0.502))
    all_cls.append(np.ones(42, dtype=int))
    # 2) Upper central red halo (tight cap around 0.34..0.41, 0.67..0.73)
    all_px.append(np.clip(rng.normal(0.366, 0.020, 260), 0.320, 0.420))
    all_py.append(np.clip(rng.normal(0.702, 0.016, 260), 0.668, 0.736))
    all_cls.append(np.ones(260, dtype=int))
    # 3) Bottom coral cloud halo (tight compact base)
    all_px.append(np.clip(rng.normal(0.468, 0.022, 180), 0.418, 0.518))
    all_py.append(np.clip(rng.normal(0.088, 0.013, 180), 0.060, 0.118))
    all_cls.append(np.ones(180, dtype=int))

    # Plot scatter points in crisp layered order (random shuffle to avoid unnatural banding)
    all_px = np.concatenate(all_px)
    all_py = np.concatenate(all_py)
    all_cls = np.concatenate(all_cls)
    order = rng.permutation(len(all_px))
    palette_arr = np.array([c["p1"], c["p2"], c["p3"]])
    # Keep scatter points cleanly inside bounds
    keep = (all_px > 0.06) & (all_px < 0.97) & (all_py > 0.04) & (all_py < 0.90)
    order = order[keep[order]]

    ax.scatter(
        all_px[order],
        all_py[order],
        c=palette_arr[all_cls[order]],
        s=2.4,
        alpha=0.78,
        linewidths=0,
        rasterized=False,
        zorder=2,
    )

    # Draw dark charcoal principal trajectory skeleton on top of scatter cloud
    for xs, ys in curves:
        ax.plot(xs, ys, color=c["line"], lw=1.85, solid_capstyle="round", solid_joinstyle="round", zorder=4)

    # -------------------------------------------------------------------------
    # Trajectory nodes:
    # - root: white circle with black edge (start/apex & bottom cluster)
    # - branch: white/tinted circle with coral-red edge (bifurcation points)
    # - leaf: light gray circle with black edge (terminal tips)
    # (Spaced carefully so zero text bounding-box overlap!)
    # -------------------------------------------------------------------------
    root_nodes = [
        (0.452, 0.858, "1"),
        (0.436, 0.834, "2"),
        (0.474, 0.822, "3"),
        (0.484, 0.072, "4"),
        (0.458, 0.092, "5"),
    ]
    branch_nodes = [
        (0.382, 0.692, "1"),
        (0.392, 0.556, "2"),
        (0.366, 0.434, "3"),
        (0.464, 0.606, "4"),
        (0.304, 0.578, "5"),
        (0.386, 0.258, "6"),
        (0.132, 0.284, "7"),
        (0.142, 0.418, "8"),
        (0.502, 0.220, "9"),
        (0.526, 0.164, "10"),
        (0.422, 0.122, "11"),
        (0.916, 0.326, "12"),
        (0.194, 0.252, "13"),
    ]
    leaf_nodes = [
        (0.494, 0.718, "1"),
        (0.332, 0.696, "2"),
        (0.288, 0.556, "3"),
        (0.334, 0.526, "4"),
        (0.310, 0.464, "5"),
        (0.522, 0.542, "6"),
        (0.492, 0.412, "7"),
        (0.178, 0.446, "8"),
        (0.226, 0.312, "9"),
        (0.158, 0.346, "10"),
        (0.176, 0.186, "11"),
        (0.466, 0.282, "12"),
        (0.534, 0.278, "13"),
        (0.580, 0.166, "14"),
        (0.398, 0.136, "15"),
        (0.790, 0.456, "16"),
        (0.806, 0.316, "17"),
    ]

    for (nx, ny, lbl) in root_nodes:
        ax.scatter([nx], [ny], s=95, facecolors=c["root_fill"], edgecolors="#1D1B1C", linewidths=1.15, zorder=7)
        ax.text(nx, ny, lbl, ha="center", va="center", fontsize=5.2, color="#1D1B1C", fontweight="bold", zorder=8)

    for (nx, ny, lbl) in branch_nodes:
        ax.scatter([nx], [ny], s=76, facecolors="#FFFFFF", edgecolors=c["branch_edge"], linewidths=1.3, zorder=6)
        ax.text(nx, ny, lbl, ha="center", va="center", fontsize=4.8, color="#1D1B1C", fontweight="bold", zorder=8)

    for (nx, ny, lbl) in leaf_nodes:
        ax.scatter([nx], [ny], s=76, facecolors=c["leaf_fill"], edgecolors="#222021", linewidths=0.95, zorder=6)
        ax.text(nx, ny, lbl, ha="center", va="center", fontsize=4.6, color="#222021", fontweight="bold", zorder=8)

    # -------------------------------------------------------------------------
    # Panel letter, title, and large floating right-side legend (Dev Cell style)
    # -------------------------------------------------------------------------
    fig.text(0.055, 0.916, "A", ha="left", va="center", fontsize=28, fontweight="bold", color=c["ink"])
    fig.text(0.455, 0.914, "系统状态演化轨迹", ha="center", va="center", fontsize=24, fontweight="bold", color=c["ink"])

    leg_items = [
        (0.812, "相态 I", c["p1"]),
        (0.732, "相态 II", c["p2"]),
        (0.652, "相态 III", c["p3"]),
    ]
    for ly, ltxt, lcol in leg_items:
        ax.scatter([0.818], [ly], s=145, color=lcol, linewidths=0, zorder=10, transform=fig.transFigure)
        fig.text(0.842, ly, ltxt, ha="left", va="center", fontsize=22, fontweight="bold", color=lcol, zorder=10)

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "out.png"
    )
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
