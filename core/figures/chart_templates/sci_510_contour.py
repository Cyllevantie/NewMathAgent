import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.path import Path as MplPath
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return exact reference palette by default, or recolored palette when env hooks are set."""
    default_non_target = {
        "base": "#5C8F2E",       # Olive green (dominant upper region)
        "channel": "#C91F8E",    # Magenta
        "core": "#231414",       # Very dark brownish-black (dominant lower region)
        "support": "#63827F",    # Slate teal-grey
        "grid": "#C9CE1A",       # Olive-yellow
        "resp1": "#F00000",      # Pure red
        "resp2": "#E60000",      # Pure red
        "transient": "#7E3DA0",  # Purple
    }
    default_target = {
        "S1": "#B83B3A",         # Crimson red (dominant upper region)
        "S2": "#E26C69",         # Salmon pink-red
        "S3": "#A66F8C",         # Dusty mauve
        "S4": "#0064CC",         # Cobalt blue (dominant lower region)
        "S5": "#7B4F24",         # Warm brown
        "S6": "#FFE64D",         # Bright lemon yellow
    }
    default_arc_left = "#FF0000"
    default_arc_right = "#141414"

    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if not env_pal and not env_custom and not env_cmap:
        return default_non_target, default_target, default_arc_left, default_arc_right

    if env_pal or env_custom:
        base_pal = list(get_palette("auto"))
    else:
        base_pal = []

    cmap = plt.get_cmap(env_cmap) if env_cmap else None

    def pick(idx, n_total, use_cmap_first=False):
        if use_cmap_first and cmap is not None:
            rgba = cmap(0.1 + 0.85 * (idx / max(1, n_total - 1)))
            return matplotlib.colors.to_hex(rgba)
        if base_pal:
            return base_pal[idx % len(base_pal)]
        if cmap is not None:
            rgba = cmap(0.1 + 0.85 * (idx / max(1, n_total - 1)))
            return matplotlib.colors.to_hex(rgba)
        return "#4E79A7"

    nt_keys = list(default_non_target.keys())
    tg_keys = list(default_target.keys())

    # Ensure dominant groups map to strongly contrasting colors under theme recolor
    non_target = {}
    for i, k in enumerate(nt_keys):
        non_target[k] = pick(i, len(nt_keys), use_cmap_first=False)

    target = {}
    for i, k in enumerate(tg_keys):
        target[k] = pick(i, len(tg_keys), use_cmap_first=(cmap is not None))

    arc_left = pick(2, 6, use_cmap_first=False)
    arc_right = "#111111" if not cmap else matplotlib.colors.to_hex(cmap(0.05))
    return non_target, target, arc_left, arc_right


def _sample_contour():
    """Outer silhouette polygon in data coordinates (x in [0.61, 11.20], y in [-0.06, 9.40])."""
    return np.array([
        [1.38, 1.92],
        [1.75, 1.80],
        [2.25, 1.68],
        [2.85, 1.54],
        [3.55, 1.40],
        [4.28, 1.27],
        [5.05, 1.09],
        [5.85, 0.89],
        [6.65, 0.67],
        [7.42, 0.49],
        [7.95, 0.43],
        [8.28, 0.56],
        [8.46, 0.98],
        [8.63, 1.58],
        [8.80, 2.22],
        [8.98, 2.86],
        [9.18, 3.48],
        [9.38, 4.02],
        [9.56, 4.46],
        [9.78, 4.86],
        [10.08, 5.26],
        [10.38, 5.64],
        [10.56, 6.00],
        [10.42, 6.38],
        [10.08, 6.82],
        [9.68, 7.28],
        [9.28, 7.64],
        [8.92, 7.66],
        [8.55, 7.42],
        [8.18, 7.48],
        [7.86, 7.82],
        [7.52, 8.28],
        [7.15, 8.74],
        [6.76, 9.02],
        [6.35, 8.88],
        [5.82, 8.56],
        [5.22, 8.14],
        [4.64, 7.68],
        [4.12, 7.16],
        [3.82, 6.66],
        [3.68, 6.26],
        [3.32, 6.02],
        [2.94, 5.64],
        [2.64, 5.14],
        [2.44, 4.60],
        [2.28, 4.06],
        [2.04, 3.88],
        [1.62, 3.74],
        [1.22, 3.48],
        [1.00, 3.04],
        [0.98, 2.52],
        [1.12, 2.12],
    ], dtype=float)


def _divide_curve_y(x):
    """Smooth arc separating upper region (I) and lower region (II) in data coords."""
    # Fitted directly to reference dashed curve (x in [3.66, 9.54])
    xf = (x - 0.61) / 10.59
    yf = 1.1885 * xf**2 - 1.7875 * xf + 1.1458
    return -0.06 + yf * 9.46


def _generate_points(rng, poly, n_target=24000):
    """Generate densely packed jittered points inside the sample contour with realistic tiny voids."""
    xmin, ymin = poly.min(axis=0)
    xmax, ymax = poly.max(axis=0)

    # Stratified grid + organic jitter for uniform tissue-like packing without clumping
    nx = int(np.sqrt(n_target * (xmax - xmin) / (ymax - ymin) * 1.48))
    ny = int(np.sqrt(n_target * (ymax - ymin) / (xmax - xmin) * 1.48))
    gx = np.linspace(xmin, xmax, nx)
    gy = np.linspace(ymin, ymax, ny)
    XX, YY = np.meshgrid(gx, gy)
    dx = (xmax - xmin) / nx
    dy = (ymax - ymin) / ny

    pts_x = XX.ravel() + rng.uniform(-0.62 * dx, 0.62 * dx, size=XX.size)
    pts_y = YY.ravel() + rng.uniform(-0.62 * dy, 0.62 * dy, size=YY.size)
    pts = np.column_stack([pts_x, pts_y])

    path = MplPath(poly)
    inside = path.contains_points(pts)
    pts = pts[inside]

    # Add delicate organic edge roughness by dropping a tiny fraction along concave lobes
    px, py = pts[:, 0], pts[:, 1]
    curve_y = _divide_curve_y(px)
    is_upper = py < curve_y

    # Subtle internal white micro-voids matching reference upper-left & mid-lower gaps
    voids = [
        (2.42, 4.02, 0.16, 0.24),
        (2.84, 4.82, 0.11, 0.16),
        (2.15, 3.45, 0.08, 0.11),
        (3.48, 3.92, 0.09, 0.10),
        (4.12, 2.55, 0.07, 0.08),
        (5.55, 1.95, 0.08, 0.06),
        (6.45, 3.60, 0.07, 0.07),
        (4.92, 4.10, 0.08, 0.07),
    ]
    keep = np.ones(len(pts), dtype=bool)
    for vx, vy, rx, ry in voids:
        d2 = ((px - vx) / rx) ** 2 + ((py - vy) / ry) ** 2
        keep &= d2 > 1.0

    # Slightly sparser texture in lower-right blue corner so dots look crisp
    sparse_prob = np.where(is_upper, 0.08, np.where(px > 7.2, 0.36, 0.18))
    # Tiny extra gap right along the thick dashed divider line
    near_arc = np.abs(py - curve_y) < 0.12
    sparse_prob = np.where(near_arc, 0.50, sparse_prob)
    keep &= rng.random(len(pts)) > sparse_prob

    pts = pts[keep]
    # Recompute upper/lower indicator
    return pts[:, 0], pts[:, 1], pts[:, 1] < _divide_curve_y(pts[:, 0])


def main():
    rng = np.random.default_rng(20260510)
    nt_colors, tg_colors, arc_left, arc_right = _resolve_colors()

    poly = _sample_contour()
    px, py, is_upper = _generate_points(rng, poly, n_target=25500)
    n_pts = len(px)

    # Smooth spatial modulation fields for natural clustered sub-regions
    dist_top = np.clip((py - 0.5) / 5.5, 0.0, 1.0)
    arc_y = _divide_curve_y(px)
    dist_from_arc = py - arc_y
    wave = (
        np.sin(0.85 * px + 0.65 * py) * 0.45
        + np.cos(1.6 * px - 1.2 * py) * 0.35
        + np.sin(2.4 * px + 1.9 * py) * 0.20
    )

    # --- Assign Panel 1 (常规组分) categories ---
    nt_keys = ["base", "channel", "core", "support", "grid", "resp1", "resp2", "transient"]
    nt_idx = np.zeros(n_pts, dtype=int)

    # Upper region: overwhelmingly olive green (base), light sprinkle of others
    u_mask = is_upper
    u_r = rng.random(u_mask.sum())
    u_x = px[u_mask]
    u_y = py[u_mask]
    u_d = dist_from_arc[u_mask]  # negative
    u_cat = np.zeros(u_mask.sum(), dtype=int)
    # Very thin wispy rim along the outer upper-right slanted cut edge
    edge_right = (u_y < 4.55) & (u_x > 8.18 + 0.285 * u_y)
    u_cat[(u_r >= 0.79) & (u_r < 0.855)] = 1  # channel (magenta)
    u_cat[(u_r >= 0.855) & (u_r < 0.89)] = 2  # core (dark)
    u_cat[(u_r >= 0.89) & (u_r < 0.945)] = 3  # support (slate)
    u_cat[(u_r >= 0.945) & (u_r < 0.978)] = 4  # grid (yellow-green)
    u_cat[(u_r >= 0.978) & (u_r < 0.988)] = 5  # resp1 (red)
    u_cat[(u_r >= 0.988) & (u_r < 0.992)] = 6  # resp2 (red)
    u_cat[u_r >= 0.992] = 7  # transient (purple)
    # Subtle magenta/dark enrichment just above the arc
    near_above = (u_d > -0.45) & (rng.random(u_mask.sum()) < 0.12)
    u_cat[near_above & (u_r < 0.5)] = 1
    u_cat[near_above & (u_r >= 0.5) & (u_r < 0.75)] = 4
    # Thin dark fringe along upper-right cut edge
    er_sel = edge_right & (rng.random(u_mask.sum()) < 0.55)
    u_cat[er_sel] = 2
    nt_idx[u_mask] = u_cat

    # Lower region: rich dark core + magenta + olive-yellow + slate bands
    l_mask = ~is_upper
    nl = l_mask.sum()
    l_r = rng.random(nl)
    l_w = wave[l_mask]
    l_x = px[l_mask]
    l_y = py[l_mask]
    l_cat = np.full(nl, 2, dtype=int)  # default core (dark)
    # Diagonal banding mimicking layered tissue architecture
    band = np.sin(0.95 * l_x + 1.45 * l_y)
    # Dark core dominant (~51%) for closer value balance to reference
    p_chan = 0.17 + 0.08 * (l_x > 6.9)
    p_grid = 0.16 + 0.05 * (band > 0.25)
    p_supp = 0.09 + 0.03 * (l_w > 0.2)
    p_base = 0.035
    p_resp = 0.015
    p_tran = 0.025

    t1 = p_chan
    t2 = t1 + p_grid
    t3 = t2 + p_supp
    t4 = t3 + p_base
    t5 = t4 + p_resp
    t6 = t5 + p_tran
    l_cat[l_r < t1] = 1
    l_cat[(l_r >= t1) & (l_r < t2)] = 4
    l_cat[(l_r >= t2) & (l_r < t3)] = 3
    l_cat[(l_r >= t3) & (l_r < t4)] = 0
    l_cat[(l_r >= t4) & (l_r < t5)] = 5
    l_cat[(l_r >= t5) & (l_r < t6)] = 7
    # Slight magenta ribbon near lower-right flank
    right_flank = (l_x > 8.2) & (l_y > 5.0) & (l_y < 7.2) & (rng.random(nl) < 0.25)
    l_cat[right_flank] = 1
    nt_idx[l_mask] = l_cat

    # --- Assign Panel 2 (目标组分) categories ---
    tg_keys = ["S1", "S2", "S3", "S4", "S5", "S6"]
    tg_idx = np.zeros(n_pts, dtype=int)

    # Upper region: S1 crimson dominant (~62%), S2 salmon (~24%, stronger on right mid-band),
    # sparse S3 mauve, S5 brown, S4 blue (thin fringe along right edge & near arc), tiny S6 yellow
    u_r2 = rng.random(u_mask.sum())
    u_w2 = wave[u_mask]
    s2_boost = ((u_x > 5.8) & (u_x < 9.0) & (u_y > 2.4) & (u_y < 4.8)).astype(float) * 0.22
    s2_boost += ((u_x > 3.2) & (u_x < 5.2) & (u_y > 1.3) & (u_y < 2.2)).astype(float) * 0.12
    p_s2 = 0.20 + s2_boost + 0.06 * (u_w2 > 0.25)
    u_tg = np.zeros(u_mask.sum(), dtype=int)  # S1 crimson
    u_tg[u_r2 < p_s2] = 1  # S2 salmon
    u_tg[(u_r2 >= 0.85) & (u_r2 < 0.90)] = 2  # S3 mauve
    u_tg[(u_r2 >= 0.90) & (u_r2 < 0.955)] = 4  # S5 brown
    u_tg[(u_r2 >= 0.955) & (u_r2 < 0.992)] = 3  # S4 blue
    u_tg[u_r2 >= 0.992] = 5  # S6 yellow
    # Thin cobalt-blue outer rim along right slanted cut border
    right_rim = (u_y < 4.65) & (u_x > 8.16 + 0.285 * u_y)
    u_tg[right_rim & (rng.random(u_mask.sum()) < 0.62)] = 3
    # Extra salmon/brown scatter right above the left end of the arc
    left_arc_band = (u_x < 4.6) & (u_d > -0.8) & (rng.random(u_mask.sum()) < 0.26)
    u_tg[left_arc_band] = 4
    tg_idx[u_mask] = u_tg

    # Lower region: S4 cobalt blue dominant (~62%, strongest on right lobe x>6.8),
    # S5 brown (~14%, bottom-left & near arc), S1 crimson (~13%), S2 salmon (~4%), S3 mauve (~5%), S6 yellow (~2%)
    l_r2 = rng.random(nl)
    right_blue_boost = np.clip((l_x - 6.4) / 2.9, 0.0, 1.0) * 0.28
    p_s4 = 0.54 + right_blue_boost
    p_s5 = 0.16 - 0.07 * (l_x > 7.6)
    p_s1 = 0.15 - 0.06 * (l_x > 7.6)
    p_s3 = 0.055
    p_s2 = 0.045
    l_tg = np.full(nl, 3, dtype=int)  # S4 blue
    t1 = p_s5
    t2 = t1 + p_s1
    t3 = t2 + p_s3
    t4 = t3 + p_s2
    l_tg[l_r2 < t1] = 4  # S5 brown
    l_tg[(l_r2 >= t1) & (l_r2 < t2)] = 0  # S1 crimson
    l_tg[(l_r2 >= t2) & (l_r2 < t3)] = 2  # S3 mauve
    l_tg[(l_r2 >= t3) & (l_r2 < t4)] = 1  # S2 salmon
    # Tiny bright yellow S6 flecks + iconic small patch near concave notch (7.72, 7.85)
    notch_dist2 = (l_x - 7.72) ** 2 + (l_y - 7.85) ** 2
    l_tg[(notch_dist2 < 0.09) & (rng.random(nl) < 0.55)] = 5
    l_tg[l_r2 > 0.991] = 5
    # Enrich brown/crimson near bottom-left tip (x<6.0, y>6.8)
    bl_mask = (l_x < 5.6) & (l_y > 6.5) & (l_r2 < 0.48)
    l_tg[bl_mask] = np.where(l_r2[bl_mask] < 0.28, 4, 0)
    # Extra crimson spots right beneath the dashed arc
    below_arc = (dist_from_arc[l_mask] < 0.55) & (l_x < 7.2) & (l_r2 < 0.36)
    l_tg[below_arc] = 0
    tg_idx[l_mask] = l_tg

    # --- Figure & axes layout matching reference AR = 1.889 exactly ---
    fig = plt.figure(figsize=(11.34, 6.00), facecolor="#FFFFFF")
    ax1 = fig.add_axes([0.070, 0.145, 0.371, 0.708])
    ax2 = fig.add_axes([0.583, 0.145, 0.379, 0.708])

    # Precompute dividing curve polyline
    arc_x = np.linspace(3.66, 9.54, 160)
    arc_yv = _divide_curve_y(arc_x)

    # Shuffled draw order so minority points remain visible & evenly interspersed
    draw_order = rng.permutation(n_pts)
    px_d = px[draw_order]
    py_d = py[draw_order]
    nt_palette_arr = np.array([nt_colors[k] for k in nt_keys])
    tg_palette_arr = np.array([tg_colors[k] for k in tg_keys])
    c_left = nt_palette_arr[nt_idx[draw_order]]
    c_right = tg_palette_arr[tg_idx[draw_order]]

    # Point sizes tuned so dots fill solidly with crisp organic texture
    pt_size = 7.6

    # Draw subtle background grid first, then scatter points, then dashed arc
    for ax, c_arr, arc_col, title in [
        (ax1, c_left, arc_left, "空间分布图 - 常规组分"),
        (ax2, c_right, arc_right, "空间分布图 - 目标组分"),
    ]:
        ax.set_facecolor("#FFFFFF")
        ax.set_xlim(0.61, 11.20)
        ax.set_ylim(9.40, -0.06)

        ax.set_xticks([3, 6, 9])
        ax.set_yticks([0, 3, 6, 9])
        ax.set_xticks([1.5, 4.5, 7.5, 10.5], minor=True)
        ax.set_yticks([1.5, 4.5, 7.5], minor=True)

        ax.grid(which="major", color="#EBEBEB", linewidth=0.95, zorder=0)
        ax.grid(which="minor", color="#F3F3F3", linewidth=0.65, zorder=0)

        ax.scatter(
            px_d,
            py_d,
            c=c_arr,
            s=pt_size,
            marker="o",
            linewidths=0,
            edgecolors="none",
            rasterized=True,
            zorder=2,
        )

        # Thick chunky dashed boundary arc matching reference
        ax.plot(
            arc_x,
            arc_yv,
            color=arc_col,
            linewidth=8.4,
            linestyle=(0, (0.95, 0.65)),
            solid_capstyle="butt",
            dash_capstyle="butt",
            zorder=4,
        )

        ax.set_title(title, fontsize=17.5, fontweight="bold", color="#000000", pad=13)
        ax.set_xlabel("横向位置 x (mm)", fontsize=14.2, color="#000000", labelpad=6)
        ax.set_ylabel("纵向位置 y (mm)", fontsize=14.2, color="#000000", labelpad=2)

        ax.tick_params(axis="both", which="major", labelsize=12.8, colors="#333333", length=0, pad=4)
        ax.tick_params(axis="both", which="minor", length=0)

        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_color("#222222")
            spine.set_linewidth(0.85)

        # Region labels inside empty corners matching reference placement
        ax.text(
            9.96,
            2.18,
            "上域\n主体区",
            fontsize=14.2,
            color="#000000",
            ha="center",
            va="center",
            linespacing=1.18,
            zorder=5,
        )
        ax.text(
            2.58,
            8.58,
            "下域 边缘区",
            fontsize=14.2,
            color="#000000",
            ha="center",
            va="center",
            zorder=5,
        )

    # --- Center dual-group legend (pure figure-level placement for zero overlap) ---
    nt_labels = [
        ("base", "基准簇"),
        ("channel", "通道簇"),
        ("core", "核心簇"),
        ("support", "支承簇"),
        ("grid", "网络簇"),
        ("resp1", "响应簇 I"),
        ("resp2", "响应簇 II"),
        ("transient", "瞬态簇"),
    ]
    tg_labels = [
        ("S1", "目标 S1"),
        ("S2", "目标 S2"),
        ("S3", "目标 S3"),
        ("S4", "目标 S4"),
        ("S5", "目标 S5"),
        ("S6", "目标 S6"),
    ]

    handles_nt = [
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=nt_colors[k],
            markeredgecolor="none",
            markersize=13.4,
            label=lbl,
        )
        for k, lbl in nt_labels
    ]
    handles_tg = [
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=tg_colors[k],
            markeredgecolor="none",
            markersize=13.4,
            label=lbl,
        )
        for k, lbl in tg_labels
    ]

    leg1 = fig.legend(
        handles=handles_nt,
        title="常规组分",
        loc="upper left",
        bbox_to_anchor=(0.445, 0.870),
        frameon=False,
        handletextpad=0.38,
        labelspacing=0.72,
        borderaxespad=0.0,
        fontsize=10.8,
    )
    leg1.get_title().set_fontsize(11.6)
    leg1.get_title().set_fontweight("bold")
    leg1._legend_box.align = "left"

    leg2 = fig.legend(
        handles=handles_tg,
        title="目标组分",
        loc="upper left",
        bbox_to_anchor=(0.445, 0.435),
        frameon=False,
        handletextpad=0.38,
        labelspacing=0.72,
        borderaxespad=0.0,
        fontsize=10.8,
    )
    leg2.get_title().set_fontsize(11.6)
    leg2.get_title().set_fontweight("bold")
    leg2._legend_box.align = "left"

    # Save exact figure canvas (AR=1.890 matches reference AR=1.889 to 0.05%)
    fig.patch.set_facecolor("#FFFFFF")
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
