import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch, Polygon, Wedge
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
    """Return group/chord colors and continuous colormap honoring theme env vars."""
    use_recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_recolor:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        colors = {
            "G1": pal[0],     # Yellow group -> palette 0
            "G2": pal[1],     # Red-orange group -> palette 1
            "G3": pal[2],     # Blue group -> palette 2
            "G1_G3": pal[3],  # Green cross-chords -> palette 3
            "G1_G2": pal[4],  # Orange cross-chords -> palette 4
            "G2_G3": pal[5],  # Purple cross-chords -> palette 5
        }
    else:
        colors = {
            "G1": "#FEFE04",     # Vivid yellow (ER, Vesicle, PM, Golgi)
            "G2": "#FD4501",     # Vivid orange-red (Nuclear plasma, NM, Nucleoli)
            "G3": "#4169E1",     # Royal blue (Mitochondria, MT, IF, CS, AT, Cytosol)
            "G1_G3": "#2C9328",  # Forest green (Yellow <-> Blue)
            "G1_G2": "#F89D1C",  # Amber orange (Yellow <-> Red)
            "G2_G3": "#9038D9",  # Violet purple (Red <-> Blue)
        }

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        use_cmap_for_gray = True
    else:
        # Linear grayscale from white (low significance) to near-black (high significance)
        cmap = matplotlib.colors.LinearSegmentedColormap.from_list(
            "sig_gray", ["#F7F7F7", "#CCCCCC", "#7F7F7F", "#333333", "#0D0D0D"]
        )
        use_cmap_for_gray = False

    return colors, cmap, use_cmap_for_gray


def _quadratic_bezier_patch(p0, p1, ctrl, color, lw=0.72, alpha=0.88, zorder=2):
    verts = [p0, ctrl, p1]
    codes = [MplPath.MOVETO, MplPath.CURVE3, MplPath.CURVE3]
    return PathPatch(
        MplPath(verts, codes),
        facecolor="none",
        edgecolor=color,
        linewidth=lw,
        alpha=alpha,
        capstyle="round",
        zorder=zorder,
    )


def _sample_angle_in_sector(rng, sector, pad_frac=0.04, cluster_centers=None):
    """Sample an angle inside a sector with optional sub-bundle clustering."""
    s0, s1 = sector["start"], sector["end"]
    span = s1 - s0
    lo = s0 + span * pad_frac
    hi = s1 - span * pad_frac
    if hi <= lo:
        return 0.5 * (s0 + s1)
    if cluster_centers is not None and len(cluster_centers) > 0:
        c = cluster_centers[rng.integers(0, len(cluster_centers))]
        val = c + rng.normal(0.0, max(span * 0.045, 0.12))
        return float(np.clip(val, lo, hi))
    return float(rng.uniform(lo, hi))


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "d00502.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors, sig_cmap, use_cmap_for_gray = _resolve_colors()

    # Exact reference aspect ratio: 933 x 666 -> 1.4009
    AR = 933.0 / 666.0
    fig = plt.figure(figsize=(9.33, 6.66), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, AR)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("equal")
    ax.axis("off")

    # Geometry matched directly to measured reference circle
    cx = 0.394 * AR          # ~0.552
    cy = 1.0 - 0.521         # ~0.479
    r_out = 229.0 / 666.0    # ~0.3438
    r_in = r_out - 0.025     # ~0.3188 (inner colored ring thickness)
    r_chord = r_in - 0.001   # chord attachment radius
    r_g_in = r_out + 0.009   # outer significance bar inner radius
    r_g_out = r_g_in + 0.024 # outer significance bar outer radius

    # 13 sectors in CCW math angles (0 deg = East, 90 deg = North)
    # Domain-desensitized generic system/network module names in Chinese
    sectors = [
        # Group 1 (Yellow) - Top-right to Top
        {"id": "ER",  "label": "交换阵列", "group": "G1", "start":   3.7, "end":  39.0, "gray": 0.90, "gray_hex": "#1A1A1A"},
        {"id": "VES", "label": "缓存单元", "group": "G1", "start":  43.0, "end":  65.2, "gray": None, "gray_hex": None},
        {"id": "PM",  "label": "边界层",   "group": "G1", "start":  69.8, "end":  92.8, "gray": None, "gray_hex": None},
        {"id": "GOL", "label": "中继站",   "group": "G1", "start":  96.8, "end": 106.2, "gray": None, "gray_hex": None},
        # Group 3 (Blue) - Top-left to Bottom-left
        {"id": "MIT", "label": "供能簇",   "group": "G3", "start": 110.0, "end": 163.8, "gray": 0.80, "gray_hex": "#333333"},
        {"id": "MT",  "label": "主轴",     "group": "G3", "start": 167.8, "end": 174.2, "gray": None, "gray_hex": None},
        {"id": "IF",  "label": "桥链",     "group": "G3", "start": 178.2, "end": 179.3, "gray": None, "gray_hex": None},
        {"id": "CS",  "label": "支架",     "group": "G3", "start": 183.2, "end": 186.8, "gray": None, "gray_hex": None},
        {"id": "AT",  "label": "微梁",     "group": "G3", "start": 191.0, "end": 194.8, "gray": None, "gray_hex": None},
        {"id": "CYT", "label": "基底域",   "group": "G3", "start": 199.0, "end": 256.2, "gray": None, "gray_hex": None},
        # Group 2 (Red-orange) - Bottom to East
        {"id": "NP",  "label": "中心矩阵", "group": "G2", "start": 260.8, "end": 317.2, "gray": None, "gray_hex": None},
        {"id": "NM",  "label": "外包层",   "group": "G2", "start": 321.5, "end": 332.5, "gray": 0.50, "gray_hex": "#7F7F7F"},
        {"id": "NUC", "label": "汇聚簇",   "group": "G2", "start": 337.0, "end": 359.8, "gray": 0.22, "gray_hex": "#CCCCCC"},
    ]
    sec_map = {s["id"]: s for s in sectors}

    # Draw inner colored ring arcs and outer significance arcs
    for s in sectors:
        inner_wedge = Wedge(
            (cx, cy), r_out, s["start"], s["end"],
            width=(r_out - r_in),
            facecolor=colors[s["group"]],
            edgecolor="none",
            zorder=5,
        )
        ax.add_patch(inner_wedge)

        if s["gray"] is not None:
            gcol = sig_cmap(s["gray"]) if use_cmap_for_gray else s["gray_hex"]
            outer_wedge = Wedge(
                (cx, cy), r_g_out, s["start"], s["end"],
                width=(r_g_out - r_g_in),
                facecolor=gcol,
                edgecolor="none",
                zorder=5,
            )
            ax.add_patch(outer_wedge)

    # Tighter sub-band focus + clean pinched Circos bundling (matches white negative-space windows of original)
    chord_specs = [
        # --- Background sparse cross-group links ---
        ("GOL", "MIT", 10, "G1_G3", 0.40, 0.80, 0.06, 1.5, True),
        ("VES", "MIT",  9, "G1_G3", 0.40, 0.78, 0.05, 1.5, True),
        ("GOL", "MT",   3, "G1_G3", 0.36, 0.72, 0.04, 1.5, False),
        ("VES", "MT",   4, "G1_G3", 0.36, 0.72, 0.04, 1.5, False),
        ("PM",  "MT",   5, "G1_G3", 0.36, 0.72, 0.04, 1.5, False),
        ("PM",  "CS",   3, "G1_G3", 0.35, 0.68, 0.04, 1.5, False),
        ("VES", "CS",   3, "G1_G3", 0.35, 0.68, 0.04, 1.5, False),
        ("VES", "AT",   3, "G1_G3", 0.35, 0.68, 0.04, 1.5, False),
        ("GOL", "NP",   9, "G1_G2", 0.40, 0.82, 0.04, 1.7, True),
        ("GOL", "NUC",  7, "G1_G2", 0.38, 0.78, 0.04, 1.7, True),
        ("GOL", "NM",   3, "G1_G2", 0.36, 0.75, 0.04, 1.7, False),
        ("VES", "NM",   8, "G1_G2", 0.40, 0.82, 0.06, 1.8, True),
        ("PM",  "NM",  10, "G1_G2", 0.40, 0.82, 0.06, 1.8, True),
        ("ER",  "NM",  10, "G1_G2", 0.40, 0.84, 0.08, 1.8, True),
        ("NUC", "MT",   7, "G2_G3", 0.38, 0.75, 0.04, 1.6, True),
        ("NUC", "CS",   6, "G2_G3", 0.38, 0.75, 0.04, 1.6, True),
        ("NUC", "AT",   6, "G2_G3", 0.38, 0.75, 0.04, 1.6, True),
        ("NP",  "MT",   8, "G2_G3", 0.38, 0.75, 0.04, 1.6, True),
        ("NP",  "CS",   7, "G2_G3", 0.38, 0.75, 0.04, 1.6, True),
        ("NP",  "AT",   7, "G2_G3", 0.38, 0.75, 0.04, 1.6, True),
        ("NM",  "MIT", 12, "G2_G3", 0.42, 0.84, 0.04, 1.9, True),
        ("NM",  "CYT", 14, "G2_G3", 0.42, 0.84, 0.05, 1.9, True),
        ("IF",  "CYT",  3, "G3",    0.40, 0.84, 0.25, 2.0, False),
        ("IF",  "MIT",  3, "G3",    0.40, 0.84, 0.25, 2.0, False),
        ("IF",  "NP",   2, "G2_G3", 0.36, 0.78, 0.05, 1.8, False),

        # --- Within-group Blue bundles (delicate, sparse, leaving crisp white interior) ---
        ("MT",  "MIT",  9, "G3",    0.44, 0.88, 0.34, 2.1, True),
        ("CS",  "MIT",  8, "G3",    0.42, 0.86, 0.24, 2.1, True),
        ("AT",  "MIT",  8, "G3",    0.42, 0.86, 0.16, 2.1, True),
        ("MT",  "CYT", 10, "G3",    0.44, 0.88, 0.18, 2.1, True),
        ("CS",  "CYT", 12, "G3",    0.44, 0.88, 0.26, 2.1, True),
        ("AT",  "CYT", 12, "G3",    0.46, 0.90, 0.34, 2.2, True),
        ("MIT", "CYT", 14, "G3",    0.44, 0.82, 0.06, 2.0, True),

        # --- Mid-density orange cross-group bundles ---
        ("PM",  "NP",  26, "G1_G2", 0.46, 0.86, 0.04, 2.3, True),
        ("VES", "NP",  24, "G1_G2", 0.46, 0.86, 0.04, 2.4, True),
        ("ER",  "NP",  34, "G1_G2", 0.48, 0.90, 0.06, 2.5, True),
        ("VES", "NUC", 16, "G1_G2", 0.46, 0.86, 0.06, 2.4, True),
        ("PM",  "NUC", 14, "G1_G2", 0.44, 0.84, 0.04, 2.3, True),
        ("ER",  "NUC", 18, "G1_G2", 0.48, 0.90, 0.08, 2.5, True),

        # --- Distinct purple Red <-> Blue bundles (pinched diagonal + lower arc) ---
        ("NP",  "MIT", 34, "G2_G3", 0.48, 0.88, 0.04, 2.6, True),
        ("NUC", "MIT", 28, "G2_G3", 0.48, 0.88, 0.04, 2.6, True),
        ("NUC", "CYT", 30, "G2_G3", 0.48, 0.88, 0.06, 2.7, True),
        ("NP",  "CYT", 56, "G2_G3", 0.52, 0.92, 0.16, 2.8, True),

        # --- Within-group Red-orange fan on the right (pinched crisp strands) ---
        ("NUC", "NM",  16, "G2",    0.50, 0.92, 0.34, 3.0, True),
        ("NM",  "NP",  36, "G2",    0.52, 0.92, 0.18, 3.1, True),
        ("NUC", "NP",  76, "G2",    0.54, 0.92, 0.16, 3.2, True),

        # --- Green cross-group bundles (crisp tight ribbons with white gaps) ---
        ("PM",  "MIT", 18, "G1_G3", 0.48, 0.90, 0.04, 2.9, True),
        ("ER",  "MIT", 20, "G1_G3", 0.48, 0.90, 0.04, 3.0, True),
        ("ER",  "MT",  10, "G1_G3", 0.44, 0.88, 0.03, 2.9, True),
        ("ER",  "CS",   8, "G1_G3", 0.44, 0.88, 0.03, 2.9, True),
        ("ER",  "AT",  10, "G1_G3", 0.44, 0.88, 0.03, 2.9, True),
        ("GOL", "CYT", 18, "G1_G3", 0.48, 0.90, 0.04, 3.1, True),
        ("PM",  "CYT", 26, "G1_G3", 0.50, 0.92, 0.04, 3.2, True),
        ("VES", "CYT", 20, "G1_G3", 0.48, 0.90, 0.04, 3.1, True),
        # Signature focused dense green diagonal ER <-> Cytosol beam
        ("ER",  "CYT", 68, "G1_G3", 0.62, 0.96, 0.02, 3.4, True),

        # --- Within-group Yellow canopy (pinched vertical/radial fans like original) ---
        ("GOL", "ER",  14, "G1",    0.48, 0.92, 0.06, 3.5, True),
        ("GOL", "VES", 18, "G1",    0.50, 0.92, 0.14, 3.5, True),
        ("GOL", "PM",  30, "G1",    0.52, 0.94, 0.22, 3.6, True),
        ("PM",  "ER",  24, "G1",    0.50, 0.92, 0.08, 3.5, True),
        ("VES", "ER",  38, "G1",    0.54, 0.94, 0.16, 3.6, True),
        ("PM",  "VES", 48, "G1",    0.56, 0.94, 0.22, 3.7, True),
    ]

    rng = np.random.default_rng(20260402)
    # Use slight tonal variation for default palette to match authentic density depth
    use_recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )

    def _jitter_color(hex_col, key):
        rgb = np.array(matplotlib.colors.to_rgb(hex_col), dtype=float)
        if not use_recolor:
            if key == "G1_G3":
                # Mix rich dark green and medium forest green
                delta = rng.uniform(-0.08, 0.05)
                rgb = np.clip(rgb + np.array([delta * 0.5, delta, delta * 0.5]), 0.0, 1.0)
            elif key == "G1":
                rgb = np.clip(rgb * rng.uniform(0.90, 1.00), 0.0, 1.0)
            elif key == "G2":
                g_shift = rng.uniform(-0.04, 0.08)
                rgb = np.clip(rgb + np.array([0.0, g_shift, 0.0]), 0.0, 1.0)
            elif key == "G2_G3":
                delta = rng.uniform(-0.06, 0.06)
                rgb = np.clip(rgb + delta, 0.0, 1.0)
        return tuple(rgb)

    # Generate all patches then sort gently by zorder for natural interleaving
    patches = []
    for sa_id, sb_id, count, ckey, lw, alpha, pull, zbase, clustered in chord_specs:
        sa, sb = sec_map[sa_id], sec_map[sb_id]
        if clustered:
            # Focus into 1-2 tight sub-bands to preserve crisp white windows between Circos ribbons
            is_hero = (sa_id, sb_id) in {("ER", "CYT"), ("NP", "CYT"), ("NUC", "NP"), ("PM", "VES"), ("VES", "ER")}
            na = 1 if is_hero else max(1, min(2, int((sa["end"] - sa["start"]) / 22.0) + 1))
            nb = 1 if is_hero else max(1, min(2, int((sb["end"] - sb["start"]) / 22.0) + 1))
            ca = rng.uniform(sa["start"] + 0.22 * (sa["end"] - sa["start"]),
                             sa["end"] - 0.22 * (sa["end"] - sa["start"]), size=na)
            cb = rng.uniform(sb["start"] + 0.22 * (sb["end"] - sb["start"]),
                             sb["end"] - 0.22 * (sb["end"] - sb["start"]), size=nb)
        else:
            ca, cb = None, None

        for _ in range(count):
            a0 = _sample_angle_in_sector(rng, sa, pad_frac=0.05, cluster_centers=ca)
            a1 = _sample_angle_in_sector(rng, sb, pad_frac=0.05, cluster_centers=cb)
            t0, t1 = np.deg2rad(a0), np.deg2rad(a1)
            p0 = (cx + r_chord * np.cos(t0), cy + r_chord * np.sin(t0))
            p1 = (cx + r_chord * np.cos(t1), cy + r_chord * np.sin(t1))

            # Control point pulled toward circle center (larger f hugs arc, leaves white center)
            mx, my = 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1])
            jitter = rng.uniform(-0.02, 0.03)
            f = float(np.clip(pull + jitter, 0.0, 0.72))
            ctrl = (cx + f * (mx - cx), cy + f * (my - cy))

            col = _jitter_color(colors[ckey], ckey)
            z = zbase + rng.uniform(-0.22, 0.22)
            lw_i = lw * rng.uniform(0.84, 1.15)
            patches.append((z, _quadratic_bezier_patch(p0, p1, ctrl, col, lw=lw_i, alpha=alpha, zorder=z)))

    patches.sort(key=lambda item: item[0])
    for _, p in patches:
        ax.add_patch(p)

    # Labels placement: clean tangential alignment for wide sectors, radial stack for short left sectors
    # Manually tuned radii & offsets for crisp zero-overlap visual harmony matching the reference
    label_cfg = {
        "ER":  {"r": 0.402, "rot_mode": "tangent", "angle": 21.4,  "ha": "center", "va": "center", "fs": 13.5},
        "VES": {"r": 0.394, "rot_mode": "tangent", "angle": 54.1,  "ha": "center", "va": "center", "fs": 13.5},
        "PM":  {"r": 0.394, "rot_mode": "tangent", "angle": 81.3,  "ha": "center", "va": "center", "fs": 13.5},
        "GOL": {"r": 0.384, "rot_mode": "custom",  "angle": 101.5, "rot": 12, "ha": "center", "va": "bottom", "fs": 13.0},
        "MIT": {"r": 0.403, "rot_mode": "tangent", "angle": 136.9, "ha": "center", "va": "center", "fs": 13.5},
        # Stacked short sectors on the left tucked neatly beside their exact midpoints
        "MT":  {"r": 0.369, "rot_mode": "horiz",   "angle": 170.5, "ha": "right",  "va": "center", "fs": 11.8, "xy_off": (-0.004,  0.006)},
        "IF":  {"r": 0.369, "rot_mode": "horiz",   "angle": 178.5, "ha": "right",  "va": "center", "fs": 11.8, "xy_off": (-0.006,  0.002)},
        "CS":  {"r": 0.369, "rot_mode": "horiz",   "angle": 185.2, "ha": "right",  "va": "center", "fs": 11.8, "xy_off": (-0.006, -0.003)},
        "AT":  {"r": 0.369, "rot_mode": "horiz",   "angle": 193.2, "ha": "right",  "va": "center", "fs": 11.8, "xy_off": (-0.004, -0.007)},
        "CYT": {"r": 0.390, "rot_mode": "tangent", "angle": 227.6, "ha": "center", "va": "center", "fs": 13.5},
        "NP":  {"r": 0.392, "rot_mode": "tangent", "angle": 289.0, "ha": "center", "va": "center", "fs": 13.5},
        "NM":  {"r": 0.401, "rot_mode": "custom",  "angle": 327.0, "rot": 57, "ha": "center", "va": "center", "fs": 12.5},
        "NUC": {"r": 0.410, "rot_mode": "tangent", "angle": 348.4, "ha": "center", "va": "center", "fs": 13.5},
    }

    for s in sectors:
        cfg = label_cfg[s["id"]]
        ang = cfg["angle"]
        rad = np.deg2rad(ang)
        lx = cx + cfg["r"] * np.cos(rad)
        ly = cy + cfg["r"] * np.sin(rad)
        if "xy_off" in cfg:
            lx += cfg["xy_off"][0]
            ly += cfg["xy_off"][1]

        if cfg["rot_mode"] == "tangent":
            # Keep text upright everywhere around the circle
            rot = ang - 90.0
            if 180.0 < ang < 360.0:
                rot = ang + 90.0
                if rot >= 360.0:
                    rot -= 360.0
            # Fine upright adjustment for right-side sectors (e.g., 汇聚簇 at 348 deg)
            if 90.0 < rot < 270.0:
                rot -= 180.0
            if rot < -90.0:
                rot += 180.0
            if ang == 21.4:
                rot = -68.6
            elif ang == 348.4:
                rot = 78.4
        elif cfg["rot_mode"] == "custom":
            rot = cfg["rot"]
        else:
            rot = 0.0

        ax.text(
            lx, ly, s["label"],
            fontsize=cfg["fs"],
            color="#111111",
            ha=cfg["ha"],
            va=cfg["va"],
            rotation=rot,
            rotation_mode="anchor",
            zorder=8,
        )

    # Panel label 'a' at top-left matching reference
    ax.text(
        0.045, 0.954, "a",
        fontsize=26,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
        zorder=10,
    )

    # Wedge-shaped continuous significance legend in bottom-right corner
    leg_x_right = 1.158   # right vertical edge of wedge
    leg_w_top = 0.078     # wide black top
    leg_w_bot = 0.011     # narrow light bottom
    leg_y_bot = 0.060
    leg_y_top = 0.252

    # Title above the wedge
    ax.text(
        leg_x_right - leg_w_top, leg_y_top + 0.022,
        "超几何检验\n$P$ 值",
        fontsize=14.0,
        color="#111111",
        ha="left",
        va="bottom",
        linespacing=1.28,
        zorder=9,
    )

    # High-res vertical gradient clipped inside the right-angled trapezoid wedge
    grad = np.linspace(0.0, 1.0, 256)[:, None]
    poly_verts = [
        (leg_x_right - leg_w_bot, leg_y_bot),
        (leg_x_right,             leg_y_bot),
        (leg_x_right,             leg_y_top),
        (leg_x_right - leg_w_top, leg_y_top),
    ]
    wedge_poly = Polygon(poly_verts, closed=True, facecolor="none", edgecolor="none", zorder=6)
    ax.add_patch(wedge_poly)

    im = ax.imshow(
        grad,
        origin="lower",
        extent=[leg_x_right - leg_w_top, leg_x_right, leg_y_bot, leg_y_top],
        cmap=sig_cmap,
        vmin=0.0,
        vmax=1.0,
        aspect="equal",
        zorder=6,
    )
    im.set_clip_path(wedge_poly)

    # Subtle right tick line & 3 horizontal tick marks + scientific labels
    ax.plot([leg_x_right, leg_x_right], [leg_y_bot, leg_y_top], color="#555555", lw=0.6, zorder=7)
    ticks = [
        (1.00, r"$1.2\times 10^{-82}$"),
        (0.35, r"$3.7\times 10^{-13}$"),
        (0.06, r"$3.7\times 10^{-2}$"),
    ]
    tick_len = 0.015
    for frac, txt in ticks:
        ty = leg_y_bot + frac * (leg_y_top - leg_y_bot)
        ax.plot([leg_x_right, leg_x_right + tick_len], [ty, ty], color="#111111", lw=1.0, zorder=8)
        ax.text(
            leg_x_right + tick_len + 0.010, ty,
            txt,
            fontsize=12.5,
            color="#111111",
            ha="left",
            va="center",
            zorder=8,
        )

    # Keep exact full-canvas framing so aspect ratio matches 933x666 (1.401)
    # Invisible white corner anchor dots ensure bbox_inches="tight" preserves native margins
    ax.scatter([0.008, AR - 0.008], [0.008, 0.992], s=1, color="#FFFFFF", alpha=0.01, zorder=0)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
