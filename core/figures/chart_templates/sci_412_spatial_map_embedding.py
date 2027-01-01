import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import splev, splprep

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_jitter(rng: np.random.Generator, base_hex: str, n: int, spread: float = 0.045) -> np.ndarray:
    """Create natural subtle shade variations around a base hex color."""
    rgb = np.array(mcolors.to_rgb(base_hex), dtype=float)
    delta = rng.normal(0.0, spread, size=(n, 1))
    # slight chroma jitter too for authentic stippled texture
    cdelta = rng.normal(0.0, spread * 0.35, size=(n, 3))
    out = np.clip(rgb + delta + cdelta, 0.0, 1.0)
    return out


def _get_cluster_colors() -> dict[str, str]:
    """Return exact reference palette by default, or theme-overridden palette when env vars are set."""
    default_colors = {
        "pc": "#B28A84",      # 外围态 (muted dusty rose-brown)
        "smc": "#84A181",     # 稳态核 (muted sage green)
        "emt1": "#C09166",    # 迁移态 I (warm caramel tan)
        "art": "#F6B163",     # 前向态 (warm apricot ochre)
        "cap": "#C5ADA3",     # 泛化态 (warm taupe beige)
        "ven": "#87748F",     # 回流态 (muted dusty plum-purple)
        "rgc": "#9AB6C5",     # 离散岛 (muted slate blue)
        "emt2": "#FBB88A",    # 迁移态 II (soft peach orange)
        "lec": "#9BBCB7",     # 耗散簇 (muted seafoam teal)
        "lsec": "#E78C87",    # 尾态簇 (muted coral rose)
    }
    keys = ["pc", "smc", "emt1", "art", "cap", "ven", "rgc", "emt2", "lec", "lsec"]
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        if pal and len(pal) >= 2:
            # Ensure rich distinct assignments across all 10 clusters
            assigned = {}
            for i, k in enumerate(keys):
                c = pal[i % len(pal)]
                if i >= len(pal):
                    # slightly shift luminance/saturation when cycling past palette length
                    rgb = np.array(mcolors.to_rgb(c))
                    factor = 0.80 if (i // len(pal)) % 2 == 1 else 1.15
                    c = mcolors.to_hex(np.clip(rgb * factor, 0.0, 1.0))
                assigned[k] = c
            return assigned
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        vals = np.linspace(0.06, 0.94, len(keys))
        return {k: mcolors.to_hex(cmap(v)) for k, v in zip(keys, vals)}
    return default_colors


def _sample_blob(
    rng: np.random.Generator,
    cx: float,
    cy: float,
    sx: float,
    sy: float,
    n: int,
    angle_deg: float = 0.0,
    clip_fn=None,
) -> tuple[np.ndarray, np.ndarray]:
    """Sample rotated 2D Gaussian points with optional organic rejection mask."""
    th = np.deg2rad(angle_deg)
    ct, st = np.cos(th), np.sin(th)
    xs_all, ys_all = [], []
    need = n
    while need > 0:
        batch = int(need * 1.6) + 200 if clip_fn is not None else need
        u = rng.normal(0.0, sx, size=batch)
        v = rng.normal(0.0, sy, size=batch)
        x = cx + ct * u - st * v
        y = cy + st * u + ct * v
        if clip_fn is not None:
            m = clip_fn(x, y)
            x, y = x[m], y[m]
        take = min(need, len(x))
        if take > 0:
            xs_all.append(x[:take])
            ys_all.append(y[:take])
            need -= take
    return np.concatenate(xs_all), np.concatenate(ys_all)


def _wobble_mask(x: np.ndarray, y: np.ndarray, seed_phase: float = 0.0) -> np.ndarray:
    """Smooth organic low-frequency radial perturbation to avoid hard circular edges."""
    return (
        0.012 * np.sin(29.0 * x + 17.0 * y + seed_phase)
        + 0.008 * np.cos(43.0 * x - 31.0 * y + seed_phase * 1.7)
        + 0.005 * np.sin(71.0 * x + 53.0 * y - seed_phase * 0.9)
    )


def _sample_organic_region(
    rng: np.random.Generator,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    n: int,
    angle_deg: float = 0.0,
    phase: float = 0.0,
    edge_soft: float = 0.12,
    clip_fn=None,
) -> tuple[np.ndarray, np.ndarray]:
    """Sample points inside an organically warped ellipse with feathered soft boundary."""
    th = np.deg2rad(angle_deg)
    ct, st = np.cos(th), np.sin(th)
    xs_all, ys_all = [], []
    need = n
    while need > 0:
        batch = int(need * 2.2) + 400
        # Generate slightly oversized uniform disk + soft Gaussian tail
        r = np.sqrt(rng.random(batch)) * (1.0 + edge_soft * 0.8)
        a = rng.uniform(0.0, 2.0 * np.pi, batch)
        u = r * rx * np.cos(a)
        v = r * ry * np.sin(a)
        x = cx + ct * u - st * v
        y = cy + st * u + ct * v
        w = _wobble_mask(x, y, phase) / max(min(rx, ry), 0.02)
        rn = r + w * 0.55
        # Soft probabilistic acceptance near border for authentic UMAP feathering
        keep_prob = np.clip((1.05 - rn) / max(edge_soft * 1.8, 0.08), 0.0, 1.0)
        m = rng.random(batch) < keep_prob
        if clip_fn is not None:
            m &= clip_fn(x, y)
        x, y = x[m], y[m]
        take = min(need, len(x))
        if take > 0:
            xs_all.append(x[:take])
            ys_all.append(y[:take])
            need -= take
    return np.concatenate(xs_all), np.concatenate(ys_all)


def _smooth_closed_curve(pts: list[tuple[float, float]], n_samples: int = 360, s: float = 0.0):
    arr = np.asarray(pts, dtype=float)
    x = np.append(arr[:, 0], arr[0, 0])
    y = np.append(arr[:, 1], arr[0, 1])
    tck, _ = splprep([x, y], s=s, per=1, k=3)
    u = np.linspace(0.0, 1.0, n_samples)
    xs, ys = splev(u, tck)
    return xs, ys


def _build_point_clouds(rng: np.random.Generator, colors: dict[str, str]):
    """Synthesize authentic Nature-style UMAP manifold clouds with organic gaps and interleaved blends."""
    # We collect individual points into a blended pool where clusters naturally intermix (no stamped circles!)
    pts_x, pts_y, pts_c, pts_s = [], [], [], []

    def add_pts(x, y, hex_c, size=1.35, spread=0.030):
        c = _hex_jitter(rng, hex_c, len(x), spread=spread)
        pts_x.append(x)
        pts_y.append(y)
        pts_c.append(c)
        pts_s.append(np.full(len(x), size, dtype=float))

    # --- 1. PCs (外围态) — left half of MCs oval, snugly filling left/top/bottom ---
    pc_x1, pc_y1 = _sample_organic_region(
        rng, 0.148, 0.542, 0.095, 0.112, 9200, angle_deg=6, phase=0.5, edge_soft=0.14,
        clip_fn=lambda x, y: (x < 0.228 + _wobble_mask(x, y, 2.1) * 0.8) & (y > 0.432) & (y < 0.654),
    )
    pc_x2, pc_y2 = _sample_blob(
        rng, 0.165, 0.548, 0.048, 0.068, 2600, angle_deg=-5,
        clip_fn=lambda x, y: (x > 0.062) & (x < 0.268) & (y > 0.438) & (y < 0.648),
    )
    pc_x3, pc_y3 = _sample_blob(
        rng, 0.222, 0.558, 0.020, 0.042, 650,
        clip_fn=lambda x, y: (y > 0.468) & (y < 0.640),
    )
    add_pts(np.concatenate([pc_x1, pc_x2, pc_x3]), np.concatenate([pc_y1, pc_y2, pc_y3]),
            colors["pc"], size=1.42, spread=0.036)

    # --- 2. SMCs (稳态核) — right half of MCs oval ---
    smc_x1, smc_y1 = _sample_organic_region(
        rng, 0.262, 0.532, 0.066, 0.094, 6200, angle_deg=-8, phase=1.8, edge_soft=0.14,
        clip_fn=lambda x, y: (x > 0.200 + _wobble_mask(x, y, 3.0) * 0.6) & (x < 0.326) & (y > 0.448) & (y < 0.642),
    )
    smc_x2, smc_y2 = _sample_blob(
        rng, 0.268, 0.525, 0.030, 0.052, 1800, angle_deg=10,
        clip_fn=lambda x, y: (x > 0.212) & (x < 0.325) & (y > 0.452) & (y < 0.625),
    )
    smc_x3, smc_y3 = _sample_blob(
        rng, 0.204, 0.562, 0.015, 0.038, 380,
        clip_fn=lambda x, y: (x > 0.165) & (y > 0.48) & (y < 0.635),
    )
    add_pts(np.concatenate([smc_x1, smc_x2, smc_x3]), np.concatenate([smc_y1, smc_y2, smc_y3]),
            colors["smc"], size=1.42, spread=0.035)

    # --- 3. CapECs (泛化态) — organic upper dome + right flank + center-right trunk ---
    cap_d1x, cap_d1y = _sample_organic_region(
        rng, 0.715, 0.805, 0.132, 0.125, 13000, angle_deg=-10, phase=2.4, edge_soft=0.18,
        clip_fn=lambda x, y: (y < 0.924 - 1.10 * (x - 0.670) ** 2) & (x > 0.565),
    )
    cap_d2x, cap_d2y = _sample_organic_region(
        rng, 0.798, 0.678, 0.125, 0.128, 10500, angle_deg=-22, phase=3.7, edge_soft=0.22,
        clip_fn=lambda x, y: (x < 0.935) & (y > 0.515),
    )
    cap_d3x, cap_d3y = _sample_organic_region(
        rng, 0.865, 0.568, 0.078, 0.105, 4200, angle_deg=12, phase=4.9, edge_soft=0.26,
        clip_fn=lambda x, y: (x < 0.942) & (y > 0.435),
    )
    cap_d4x, cap_d4y = _sample_blob(
        rng, 0.688, 0.600, 0.056, 0.076, 4400, angle_deg=-18,
        clip_fn=lambda x, y: (x > 0.602) & (x < 0.785) & (y > 0.460),
    )
    cap_d5x, cap_d5y = _sample_blob(
        rng, 0.682, 0.495, 0.036, 0.068, 1900, angle_deg=10,
        clip_fn=lambda x, y: (x > 0.630) & (x < 0.745) & (y > 0.415),
    )
    cap_d6x, cap_d6y = _sample_blob(
        rng, 0.628, 0.548, 0.016, 0.048, 700, angle_deg=8,
        clip_fn=lambda x, y: (x > 0.598) & (x < 0.656) & (y > 0.470),
    )
    cap_d7x, cap_d7y = _sample_blob(
        rng, 0.638, 0.876, 0.044, 0.036, 1200, angle_deg=18,
        clip_fn=lambda x, y: (y < 0.922) & (x > 0.578),
    )
    cap_d8x, cap_d8y = _sample_blob(rng, 0.818, 0.846, 0.013, 0.008, 160, angle_deg=-10)
    # Extra fill into upper-right bulge
    cap_d9x, cap_d9y = _sample_blob(
        rng, 0.845, 0.755, 0.045, 0.045, 2200, angle_deg=-20,
        clip_fn=lambda x, y: (x < 0.905) & (y < 0.855),
    )
    add_pts(np.concatenate([cap_d1x, cap_d2x, cap_d3x, cap_d4x, cap_d5x, cap_d6x, cap_d7x, cap_d8x, cap_d9x]),
            np.concatenate([cap_d1y, cap_d2y, cap_d3y, cap_d4y, cap_d5y, cap_d6y, cap_d7y, cap_d8y, cap_d9y]),
            colors["cap"], size=1.38, spread=0.030)

    # --- 4. VenECs (回流态) — organic bottom-right plum-purple mass (no hard oval rim!) ---
    ven_x1, ven_y1 = _sample_organic_region(
        rng, 0.828, 0.455, 0.112, 0.118, 13000, angle_deg=-10, phase=6.1, edge_soft=0.26,
        clip_fn=lambda x, y: (x > 0.718 + _wobble_mask(x, y, 7.2) * 0.9) & (x < 0.940) & (y > 0.348) & (y < 0.585),
    )
    ven_x2, ven_y2 = _sample_blob(
        rng, 0.840, 0.520, 0.072, 0.052, 3000, angle_deg=-14,
        clip_fn=lambda x, y: (x > 0.720) & (x < 0.935) & (y > 0.43) & (y < 0.615),
    )
    ven_x3, ven_y3 = _sample_blob(
        rng, 0.805, 0.395, 0.068, 0.036, 3000, angle_deg=4,
        clip_fn=lambda x, y: (x > 0.715) & (x < 0.928) & (y > 0.348),
    )
    ven_x4, ven_y4 = _sample_blob(
        rng, 0.725, 0.415, 0.022, 0.052, 420,
        clip_fn=lambda x, y: (x > 0.688) & (y > 0.35),
    )
    ven_x5, ven_y5 = _sample_blob(
        rng, 0.895, 0.425, 0.036, 0.045, 2100, angle_deg=8,
        clip_fn=lambda x, y: (x < 0.938) & (y > 0.356),
    )
    add_pts(np.concatenate([ven_x1, ven_x2, ven_x3, ven_x4, ven_x5]),
            np.concatenate([ven_y1, ven_y2, ven_y3, ven_y4, ven_y5]),
            colors["ven"], size=1.40, spread=0.034)

    # --- 5. ArtECs (前向态) — feathered warm apricot-ochre cloud blending into CapECs ---
    art_x1, art_y1 = _sample_organic_region(
        rng, 0.542, 0.672, 0.092, 0.086, 7800, angle_deg=24, phase=8.3, edge_soft=0.34,
        clip_fn=lambda x, y: (x > 0.450) & (y > 0.588),
    )
    art_x2, art_y2 = _sample_blob(
        rng, 0.598, 0.775, 0.042, 0.072, 3400, angle_deg=22,
        clip_fn=lambda x, y: (y < 0.898) & (x > 0.515),
    )
    art_x3, art_y3 = _sample_blob(
        rng, 0.652, 0.720, 0.062, 0.060, 2200, angle_deg=-15,
        clip_fn=lambda x, y: (x > 0.56) & (y > 0.60),
    )
    art_x4, art_y4 = _sample_blob(
        rng, 0.525, 0.588, 0.028, 0.032, 380,
        clip_fn=lambda x, y: y > 0.538,
    )
    art_x5, art_y5 = _sample_blob(
        rng, 0.405, 0.685, 0.050, 0.026, 520, angle_deg=34,
    )
    art_x6, art_y6 = _sample_blob(
        rng, 0.342, 0.605, 0.022, 0.035, 380, angle_deg=18,
    )
    add_pts(np.concatenate([art_x1, art_x2, art_x3, art_x4, art_x5, art_x6]),
            np.concatenate([art_y1, art_y2, art_y3, art_y4, art_y5, art_y6]),
            colors["art"], size=1.40, spread=0.030)

    # --- 6. EndoMT-I (迁移态 I) — caramel-tan diagonal bridge ---
    e1_x1, e1_y1 = _sample_organic_region(
        rng, 0.398, 0.725, 0.106, 0.025, 2300, angle_deg=28, phase=9.1, edge_soft=0.28,
        clip_fn=lambda x, y: (x > 0.285) & (x < 0.515),
    )
    e1_x2, e1_y2 = _sample_blob(rng, 0.352, 0.695, 0.050, 0.021, 820, angle_deg=29)
    add_pts(np.concatenate([e1_x1, e1_x2]), np.concatenate([e1_y1, e1_y2]),
            colors["emt1"], size=1.36, spread=0.032)

    # --- 7. EndoMT-II (迁移态 II) — soft peach-orange lower foot + wispy vertical neck ---
    e2_x1, e2_y1 = _sample_organic_region(
        rng, 0.642, 0.402, 0.064, 0.030, 1950, angle_deg=2, phase=10.5, edge_soft=0.30,
        clip_fn=lambda x, y: (x > 0.572) & (x < 0.718) & (y > 0.365),
    )
    e2_x2, e2_y2 = _sample_blob(rng, 0.620, 0.475, 0.028, 0.055, 420, angle_deg=12)
    e2_x3, e2_y3 = _sample_blob(rng, 0.700, 0.485, 0.018, 0.058, 280, angle_deg=-8)
    e2_x4, e2_y4 = _sample_blob(rng, 0.735, 0.315, 0.016, 0.042, 140, angle_deg=-15)
    e2_x5, e2_y5 = _sample_blob(rng, 0.452, 0.362, 0.040, 0.018, 130, angle_deg=14)
    add_pts(np.concatenate([e2_x1, e2_x2, e2_x3, e2_x4, e2_x5]),
            np.concatenate([e2_y1, e2_y2, e2_y3, e2_y4, e2_y5]),
            colors["emt2"], size=1.34, spread=0.028)

    # --- 8. RGCs (离散岛) — small slate-blue island ---
    rgc_x1, rgc_y1 = _sample_organic_region(
        rng, 0.548, 0.496, 0.036, 0.030, 1850, angle_deg=-8, phase=11.4, edge_soft=0.22,
    )
    rgc_x2, rgc_y2 = _sample_blob(rng, 0.498, 0.458, 0.024, 0.018, 220, angle_deg=26)
    rgc_x3, rgc_y3 = _sample_blob(rng, 0.578, 0.468, 0.018, 0.012, 120, angle_deg=-22)
    add_pts(np.concatenate([rgc_x1, rgc_x2, rgc_x3]), np.concatenate([rgc_y1, rgc_y2, rgc_y3]),
            colors["rgc"], size=1.38, spread=0.028)

    # --- 9. LECs (耗散簇) — elongated seafoam-teal teardrop island ---
    lec_x1, lec_y1 = _sample_organic_region(
        rng, 0.542, 0.165, 0.052, 0.072, 5200, angle_deg=20, phase=12.8, edge_soft=0.22,
        clip_fn=lambda x, y: (y > 0.095) & (x < 0.602),
    )
    lec_x2, lec_y2 = _sample_blob(
        rng, 0.502, 0.242, 0.022, 0.044, 1550, angle_deg=26,
        clip_fn=lambda x, y: y < 0.315,
    )
    lec_x3, lec_y3 = _sample_blob(rng, 0.465, 0.295, 0.016, 0.022, 320, angle_deg=32)
    lec_x4, lec_y4 = _sample_blob(rng, 0.490, 0.335, 0.055, 0.028, 220, angle_deg=8)
    lec_x5, lec_y5 = _sample_blob(rng, 0.708, 0.332, 0.010, 0.018, 100)
    add_pts(np.concatenate([lec_x1, lec_x2, lec_x3, lec_x4, lec_x5]),
            np.concatenate([lec_y1, lec_y2, lec_y3, lec_y4, lec_y5]),
            colors["lec"], size=1.38, spread=0.026)

    # --- 10. LSECs (尾态簇) — tiny slanted dusty-rose island ---
    lsec_x1, lsec_y1 = _sample_organic_region(
        rng, 0.728, 0.252, 0.026, 0.015, 720, angle_deg=38, phase=14.1, edge_soft=0.24,
    )
    lsec_x2, lsec_y2 = _sample_blob(rng, 0.752, 0.282, 0.010, 0.014, 190, angle_deg=28)
    lsec_x3, lsec_y3 = _sample_blob(rng, 0.710, 0.232, 0.011, 0.008, 140, angle_deg=20)
    add_pts(np.concatenate([lsec_x1, lsec_x2, lsec_x3]), np.concatenate([lsec_y1, lsec_y2, lsec_y3]),
            colors["lsec"], size=1.38, spread=0.028)

    # Shuffle ALL points randomly so adjacent clusters genuinely stipple and blend like real UMAP!
    all_x = np.concatenate(pts_x)
    all_y = np.concatenate(pts_y)
    all_c = np.concatenate(pts_c, axis=0)
    all_s = np.concatenate(pts_s)
    perm = rng.permutation(len(all_x))
    return [(all_x[perm], all_y[perm], all_c[perm], all_s[perm], 0.90)]


def build_figure(out_png: Path) -> None:
    rng = np.random.default_rng(412026)
    colors = _get_cluster_colors()

    fig = plt.figure(figsize=(7.55, 6.85), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(-0.025, 1.025)
    ax.set_ylim(-0.025, 1.025)
    ax.axis("off")

    # 1) Render dense UMAP scatter clouds
    layers = _build_point_clouds(rng, colors)
    for x, y, c, sz, al in layers:
        ax.scatter(
            x, y, c=c, s=sz, alpha=al, linewidths=0,
            edgecolors="none", marker="o", zorder=2, rasterized=False,
        )

    # 2) Subtle dashed contour loops (1:1 Nature style)
    dash_kw = dict(color="#141414", linewidth=1.45, linestyle=(0, (3.4, 2.7)), zorder=4, solid_capstyle="round")

    # MCs (支撑簇) contour
    mc_pts = [
        (0.048, 0.565), (0.062, 0.625), (0.115, 0.665), (0.195, 0.678),
        (0.268, 0.660), (0.320, 0.615), (0.340, 0.545), (0.320, 0.478),
        (0.262, 0.440), (0.190, 0.428), (0.112, 0.445), (0.060, 0.495),
    ]
    mx, my = _smooth_closed_curve(mc_pts, s=0.00001)
    ax.plot(mx, my, **dash_kw)

    # Vertical dotted split line inside MCs between PCs and SMCs
    ax.plot(
        [0.212, 0.212], [0.432, 0.692],
        color="#141414", linewidth=1.9, linestyle=(0, (1.1, 1.4)), zorder=5,
    )

    # VECs (核心域) complex smooth boundary (tucked closely along EndoMT-I & ArtECs)
    vec_pts = [
        (0.254, 0.660),
        (0.295, 0.704),
        (0.365, 0.744),
        (0.450, 0.778),
        (0.518, 0.808),
        (0.556, 0.854),
        (0.592, 0.916),
        (0.648, 0.940),
        (0.720, 0.934),
        (0.782, 0.896),
        (0.830, 0.822),
        (0.876, 0.735),
        (0.916, 0.642),
        (0.944, 0.548),
        (0.955, 0.468),
        (0.938, 0.402),
        (0.892, 0.356),
        (0.825, 0.337),
        (0.758, 0.343),
        (0.715, 0.363),
        (0.655, 0.355),
        (0.592, 0.358),
        (0.562, 0.384),
        (0.578, 0.428),
        (0.628, 0.472),
        (0.630, 0.528),
        (0.588, 0.568),
        (0.522, 0.585),
        (0.466, 0.614),
        (0.445, 0.660),
        (0.466, 0.710),
        (0.496, 0.746),
        (0.452, 0.734),
        (0.390, 0.688),
        (0.342, 0.625),
        (0.295, 0.646),
    ]
    vx, vy = _smooth_closed_curve(vec_pts, n_samples=520, s=0.00003)
    ax.plot(vx, vy, **dash_kw)

    # RGCs (离散岛) small dashed oval
    rgc_pts = [
        (0.510, 0.495), (0.522, 0.528), (0.552, 0.538), (0.582, 0.522),
        (0.596, 0.492), (0.582, 0.464), (0.550, 0.454), (0.520, 0.468),
    ]
    rx, ry = _smooth_closed_curve(rgc_pts, s=0.00001)
    ax.plot(rx, ry, **dash_kw)

    # LECs (耗散簇) dashed teardrop contour
    lec_pts = [
        (0.442, 0.318), (0.475, 0.302), (0.512, 0.272), (0.548, 0.232),
        (0.586, 0.190), (0.606, 0.145), (0.598, 0.105), (0.566, 0.084),
        (0.525, 0.098), (0.496, 0.142), (0.480, 0.198), (0.464, 0.258),
    ]
    lx, ly = _smooth_closed_curve(lec_pts, s=0.00001)
    ax.plot(lx, ly, **dash_kw)

    # LSECs (尾态簇) small slanted dashed loop
    lsec_pts = [
        (0.692, 0.222), (0.718, 0.218), (0.746, 0.244), (0.766, 0.276),
        (0.769, 0.306), (0.752, 0.296), (0.730, 0.272), (0.704, 0.245),
    ]
    lsx, lsy = _smooth_closed_curve(lsec_pts, s=0.00001)
    ax.plot(lsx, lsy, **dash_kw)

    # 3) Annotations & Chinese domain-neutral labels (matching exact Nature visual hierarchy)
    white_halo_bold = [pe.withStroke(linewidth=3.6, foreground="#FFFFFF")]
    white_halo_med = [pe.withStroke(linewidth=2.6, foreground="#FFFFFF")]
    dark_halo_pc = [pe.withStroke(linewidth=2.0, foreground="#423331")]
    dark_halo_smc = [pe.withStroke(linewidth=2.0, foreground="#2D3B2C")]
    dark_halo_cap = [pe.withStroke(linewidth=2.0, foreground="#4A3F3A")]
    dark_halo_ven = [pe.withStroke(linewidth=2.0, foreground="#352B3B")]

    # Major bold group labels
    ax.text(0.232, 0.368, "支撑簇", fontsize=17.5, fontweight="bold", color="#0F0F0F",
            ha="center", va="center", zorder=8)
    # V-shaped leader lines from 支撑簇 to PCs & SMCs
    ax.plot([0.216, 0.180], [0.398, 0.456], color="#141414", linewidth=1.15, zorder=6)
    ax.plot([0.242, 0.268], [0.398, 0.474], color="#141414", linewidth=1.15, zorder=6)

    ax.text(0.700, 0.625, "核心域", fontsize=19.0, fontweight="bold", color="#0F0F0F",
            ha="center", va="center", path_effects=white_halo_bold, zorder=8)

    ax.text(0.432, 0.125, "耗散簇", fontsize=17.5, fontweight="bold", color="#0F0F0F",
            ha="center", va="center", zorder=8)

    # White-text subcluster labels with subtle dark outline (matching PCs/SMCs/CapECs/VenECs)
    ax.text(0.130, 0.562, "外围态", fontsize=12.5, fontweight="bold", color="#FFFFFF",
            ha="center", va="center", path_effects=dark_halo_pc, zorder=7)
    ax.text(0.278, 0.535, "稳态核", fontsize=12.5, fontweight="bold", color="#FFFFFF",
            ha="center", va="center", path_effects=dark_halo_smc, zorder=7)
    ax.text(0.706, 0.818, "泛化态", fontsize=13.5, fontweight="bold", color="#FFFFFF",
            ha="center", va="center", path_effects=dark_halo_cap, zorder=7)
    ax.text(0.840, 0.440, "回流态", fontsize=13.5, fontweight="bold", color="#FFFFFF",
            ha="center", va="center", path_effects=dark_halo_ven, zorder=7)

    # Black-text subcluster labels with crisp white halo (matching ArtECs/EndoMT-I/II)
    ax.text(0.542, 0.678, "前向态", fontsize=12.5, fontweight="normal", color="#111111",
            ha="center", va="center", path_effects=white_halo_med, zorder=7)
    ax.text(0.385, 0.728, "迁移态 I", fontsize=11.6, fontweight="normal", color="#111111",
            ha="center", va="center", path_effects=white_halo_med, zorder=7)
    ax.text(0.648, 0.395, "迁移态 II", fontsize=11.8, fontweight="normal", color="#111111",
            ha="center", va="center", path_effects=white_halo_med, zorder=7)

    # Peripheral small cluster labels
    ax.text(0.415, 0.464, "离散岛", fontsize=12.2, fontweight="normal", color="#111111",
            ha="center", va="center", zorder=7)
    ax.plot([0.462, 0.526], [0.472, 0.492], color="#141414", linewidth=1.15, zorder=6)

    ax.text(0.790, 0.194, "尾态簇", fontsize=12.2, fontweight="normal", color="#111111",
            ha="center", va="center", zorder=7)

    # 4) Bottom-left L-shaped UMAP axis arrows
    arrow_kw = dict(arrowstyle="-|>,head_width=0.28,head_length=0.45", lw=1.6, color="#111111")
    ax.annotate("", xy=(0.214, 0.103), xytext=(0.092, 0.103), arrowprops=arrow_kw, zorder=8)
    ax.annotate("", xy=(0.092, 0.228), xytext=(0.092, 0.102), arrowprops=arrow_kw, zorder=8)
    ax.text(0.146, 0.068, "UMAP 1", fontsize=12.2, color="#111111", ha="center", va="center", zorder=8)
    ax.text(0.065, 0.168, "UMAP 2", fontsize=12.2, color="#111111", ha="center", va="center",
            rotation=90, zorder=8)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
