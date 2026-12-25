import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon, Rectangle
from scipy.interpolate import splprep, splev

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


def _mix_hex(hex_a: str, hex_b: str, t: float) -> tuple[float, float, float]:
    ra, ga, ba = mcolors.to_rgb(hex_a)
    rb, gb, bb = mcolors.to_rgb(hex_b)
    return (ra * (1 - t) + rb * t, ga * (1 - t) + gb * t, ba * (1 - t) + bb * t)


def _shade(hex_c: str, factor: float) -> str:
    """factor < 1 darkens, > 1 tints toward white."""
    r, g, b = mcolors.to_rgb(hex_c)
    if factor <= 1.0:
        r, g, b = r * factor, g * factor, b * factor
    else:
        t = min(1.0, factor - 1.0)
        r, g, b = r + (1.0 - r) * t, g + (1.0 - g) * t, b + (1.0 - b) * t
    return mcolors.to_hex((np.clip(r, 0, 1), np.clip(g, 0, 1), np.clip(b, 0, 1)))


def _get_cluster_colors() -> dict[int, tuple[str, str]]:
    """Return (core_hex, edge_hex) for clusters 0..12."""
    orig = {
        0: ("#1C499C", "#3E66B2"),   # 深钴蓝
        1: ("#6275B2", "#929EC8"),   # 雾蓝紫
        2: ("#B4BAD1", "#CFD3E2"),   # 浅雾蓝灰
        3: ("#CEB0B5", "#E2CBCE"),   # 浅藕粉
        4: ("#AF6875", "#CC949E"),   # 灰绛红
        5: ("#861C3E", "#AA4C6B"),   # 暗绛红
        6: ("#4A66AE", "#7C91C6"),   # 中钴蓝
        7: ("#7E8EC6", "#B1B9DB"),   # 雾蓝条
        8: ("#A8AAD4", "#CACCE6"),   # 淡雾紫蓝桥
        9: ("#E2A4B1", "#F0CAD1"),   # 浅粉
        10: ("#DC6A84", "#EC98AB"),  # 柔玫红
        11: ("#CE3B67", "#E47E9B"),  # 亮玫红
        12: ("#3FB452", "#86D292"),  # 鲜绿
    }
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_cust = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if not (env_pal or env_cust or env_cmap):
        return orig

    pal = list(get_palette("auto"))
    if not pal:
        pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]
    cmap = plt.get_cmap(env_cmap) if env_cmap else None

    out = {}
    for cid in range(13):
        if cmap is not None and cid in (0, 2, 3, 5, 8, 9, 10):
            base = mcolors.to_hex(cmap(0.10 + 0.80 * (cid / 12.0)))
        else:
            base = pal[cid % len(pal)]
        # Keep edge visibly tinted but distinct from original muted tones
        out[cid] = (_shade(base, 0.90), _shade(base, 1.32))
    # Ensure largest clusters pick distinct high-contrast colors under recolor
    if cmap is not None:
        key_pos = {0: 0.12, 1: 0.28, 5: 0.56, 3: 0.72, 2: 0.88, 4: 0.42, 6: 0.20, 7: 0.64}
        for cid, pos in key_pos.items():
            base = mcolors.to_hex(cmap(pos))
            out[cid] = (_shade(base, 0.92), _shade(base, 1.28))
    return out


def _blob(
    rng: np.random.Generator,
    n: int,
    cx: float,
    cy: float,
    sx: float,
    sy: float,
    angle_deg: float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    th = np.deg2rad(angle_deg)
    u = rng.normal(0.0, 1.0, n)
    v = rng.normal(0.0, 1.0, n)
    x = u * sx
    y = v * sy
    xr = cx + x * np.cos(th) - y * np.sin(th)
    yr = cy + x * np.sin(th) + y * np.cos(th)
    return xr, yr


def _tube(
    rng: np.random.Generator,
    n: int,
    pts: list[tuple[float, float]],
    width_start: float,
    width_end: float,
    noise_along: float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    arr = np.asarray(pts, dtype=float)
    tck, _ = splprep([arr[:, 0], arr[:, 1]], s=0, k=min(3, len(arr) - 1))
    ts = np.clip(rng.uniform(0.0, 1.0, n) + rng.normal(0, noise_along, n), 0.0, 1.0)
    cx, cy = splev(ts, tck)
    dx, dy = splev(ts, tck, der=1)
    norm = np.hypot(dx, dy) + 1e-12
    nx, ny = -dy / norm, dx / norm
    w = width_start + (width_end - width_start) * ts
    off = rng.normal(0.0, 1.0, n) * w
    return cx + nx * off, cy + ny * off


def _organic_disk(
    rng: np.random.Generator,
    n: int,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    angle_deg: float = 0.0,
    power: float = 0.48,
) -> tuple[np.ndarray, np.ndarray]:
    """Uniform-ish filled core with crisp organic boundary (realistic UMAP cluster)."""
    r = np.power(rng.uniform(0.0, 1.0, n), power)
    phi = rng.uniform(0.0, 2 * np.pi, n)
    x = r * np.cos(phi) * rx + rng.normal(0, rx * 0.08, n)
    y = r * np.sin(phi) * ry + rng.normal(0, ry * 0.08, n)
    th = np.deg2rad(angle_deg)
    xr = cx + x * np.cos(th) - y * np.sin(th)
    yr = cy + x * np.sin(th) + y * np.cos(th)
    return xr, yr


def _generate_clusters(rng: np.random.Generator) -> dict[int, tuple[np.ndarray, np.ndarray]]:
    data: dict[int, list[tuple[np.ndarray, np.ndarray]]] = {i: [] for i in range(13)}

    # 0: top large deep cobalt-blue dome seamlessly merging into cluster 1
    data[0].append(_organic_disk(rng, 3400, 0.352, 0.778, 0.060, 0.064, angle_deg=14, power=0.45))
    data[0].append(_organic_disk(rng, 1600, 0.338, 0.808, 0.044, 0.038, angle_deg=22, power=0.48))
    data[0].append(_organic_disk(rng, 1100, 0.354, 0.720, 0.052, 0.030, angle_deg=8, power=0.50))
    data[0].append(_blob(rng, 700, 0.382, 0.766, 0.020, 0.030, angle_deg=8))
    data[0].append(_blob(rng, 450, 0.308, 0.744, 0.014, 0.020, angle_deg=12))
    data[0].append(_blob(rng, 220, 0.402, 0.714, 0.014, 0.014, angle_deg=0))
    data[0].append(_blob(rng, 130, 0.420, 0.688, 0.007, 0.008, angle_deg=-10))

    # 1: fan-shaped mist-blue/periwinkle cluster fused cleanly under 0
    data[1].append(_organic_disk(rng, 2800, 0.338, 0.662, 0.054, 0.050, angle_deg=18, power=0.46))
    data[1].append(_organic_disk(rng, 1100, 0.312, 0.640, 0.034, 0.030, angle_deg=22, power=0.48))
    data[1].append(_blob(rng, 680, 0.376, 0.668, 0.020, 0.020, angle_deg=-10))
    data[1].append(_blob(rng, 420, 0.362, 0.608, 0.016, 0.018, angle_deg=12))
    data[1].append(_blob(rng, 85, 0.256, 0.635, 0.006, 0.006))  # small left wing
    data[1].append(_blob(rng, 140, 0.372, 0.562, 0.010, 0.016))  # bridge tongue into 5

    # 5: central deep burgundy / crimson double-lobed cluster (tighter core, richer saturation)
    data[5].append(_organic_disk(rng, 2500, 0.404, 0.506, 0.044, 0.034, angle_deg=-16, power=0.46))
    data[5].append(_organic_disk(rng, 1600, 0.460, 0.456, 0.032, 0.033, angle_deg=8, power=0.46))
    data[5].append(_blob(rng, 460, 0.392, 0.556, 0.014, 0.018, angle_deg=-10))
    data[5].append(_blob(rng, 280, 0.364, 0.480, 0.013, 0.014, angle_deg=18))
    data[5].append(_blob(rng, 220, 0.432, 0.422, 0.014, 0.015))
    data[5].append(_blob(rng, 70, 0.415, 0.678, 0.006, 0.006))  # stray burgundy specks near 0/1
    data[5].append(_blob(rng, 55, 0.424, 0.652, 0.005, 0.005))
    data[5].append(_blob(rng, 75, 0.425, 0.378, 0.010, 0.016))  # overlap specks into 3
    data[5].append(_blob(rng, 45, 0.258, 0.635, 0.004, 0.005))
    # small blue patch tucked inside right edge of 5
    data[6].append(_blob(rng, 75, 0.483, 0.515, 0.006, 0.008, angle_deg=10))

    # 3: wide pale-rose / dusty mauve block below 5
    data[3].append(_organic_disk(rng, 2600, 0.418, 0.334, 0.076, 0.036, angle_deg=-8, power=0.44))
    data[3].append(_organic_disk(rng, 1050, 0.474, 0.314, 0.038, 0.028, angle_deg=-15, power=0.48))
    data[3].append(_blob(rng, 480, 0.362, 0.348, 0.022, 0.018, angle_deg=-10))
    data[3].append(_blob(rng, 280, 0.394, 0.296, 0.020, 0.012))
    data[3].append(_blob(rng, 130, 0.518, 0.285, 0.010, 0.012))  # narrow right foot

    # 8: thin curved pale lavender-blue bridge extending right from 5 to 10
    data[8].append(_blob(rng, 220, 0.525, 0.516, 0.010, 0.011, angle_deg=12))
    data[8].append(_tube(rng, 170, [(0.52, 0.514), (0.60, 0.506), (0.675, 0.503), (0.728, 0.505)], 0.0038, 0.0016))
    data[8].append(_blob(rng, 75, 0.502, 0.502, 0.006, 0.007))

    # 10: thin rose-pink horizontal tail at right end of 8
    data[10].append(_tube(rng, 220, [(0.70, 0.506), (0.755, 0.506), (0.798, 0.511), (0.818, 0.514)], 0.0036, 0.0016))
    data[10].append(_blob(rng, 55, 0.778, 0.525, 0.005, 0.004))
    data[10].append(_blob(rng, 35, 0.785, 0.498, 0.004, 0.0025))

    # 6: isolated medium-cobalt crisp spiky/star-like cluster top right
    data[6].append(_tube(rng, 360, [(0.848, 0.692), (0.876, 0.658), (0.892, 0.622), (0.898, 0.580)], 0.0058, 0.0045))
    data[6].append(_tube(rng, 220, [(0.864, 0.650), (0.844, 0.626), (0.834, 0.602)], 0.0046, 0.0034))
    data[6].append(_tube(rng, 160, [(0.872, 0.648), (0.898, 0.640), (0.916, 0.620)], 0.0044, 0.0028))
    data[6].append(_tube(rng, 110, [(0.862, 0.628), (0.858, 0.602), (0.864, 0.580)], 0.0038, 0.0028))
    data[6].append(_blob(rng, 85, 0.870, 0.635, 0.007, 0.008))

    # 2: bottom-right cloud in soft mist blue-gray
    data[2].append(_organic_disk(rng, 2300, 0.646, 0.215, 0.068, 0.036, angle_deg=6, power=0.45))
    data[2].append(_organic_disk(rng, 980, 0.585, 0.210, 0.028, 0.026, angle_deg=15, power=0.48))
    data[2].append(_blob(rng, 520, 0.720, 0.224, 0.024, 0.015, angle_deg=12))
    data[2].append(_tube(rng, 220, [(0.525, 0.285), (0.545, 0.248), (0.570, 0.225)], 0.0065, 0.010))
    data[2].append(_blob(rng, 140, 0.665, 0.176, 0.022, 0.012, angle_deg=4))

    # 9: light-pink upper-right branch off cluster 2
    data[9].append(_organic_disk(rng, 440, 0.728, 0.288, 0.021, 0.014, angle_deg=18, power=0.48))
    data[9].append(_blob(rng, 140, 0.708, 0.278, 0.011, 0.010))
    data[9].append(_tube(rng, 110, [(0.752, 0.292), (0.780, 0.304), (0.806, 0.312)], 0.0032, 0.0018))
    data[9].append(_blob(rng, 38, 0.766, 0.320, 0.0035, 0.004))
    # tiny dark-blue specks near 9's upper edge (as in original)
    data[0].append(_blob(rng, 24, 0.752, 0.305, 0.0025, 0.0025))

    # 11: bright magenta-pink sharp spike extending right from 2
    data[11].append(_tube(rng, 210, [(0.758, 0.232), (0.785, 0.225), (0.812, 0.219)], 0.0048, 0.0018))
    data[11].append(_blob(rng, 60, 0.772, 0.238, 0.005, 0.004))
    data[11].append(_blob(rng, 35, 0.806, 0.225, 0.004, 0.0025))

    # 4: bottom-left dusty rose-mauve round cluster
    data[4].append(_organic_disk(rng, 2500, 0.205, 0.145, 0.052, 0.044, angle_deg=-6, power=0.45))
    data[4].append(_blob(rng, 600, 0.224, 0.158, 0.022, 0.019, angle_deg=10))
    data[4].append(_blob(rng, 380, 0.175, 0.125, 0.018, 0.015))
    data[4].append(_blob(rng, 160, 0.205, 0.200, 0.014, 0.010))

    # 7: slender vertical-tilted mist-blue strip above 4
    data[7].append(_tube(rng, 640, [(0.190, 0.216), (0.205, 0.268), (0.222, 0.320), (0.236, 0.366)], 0.0085, 0.0038))
    data[7].append(_blob(rng, 210, 0.195, 0.236, 0.010, 0.014, angle_deg=15))
    data[7].append(_blob(rng, 85, 0.214, 0.300, 0.006, 0.010))

    # 12: small bright-green satellite cluster left of 7
    data[12].append(_blob(rng, 85, 0.140, 0.274, 0.0045, 0.0055))
    data[12].append(_blob(rng, 65, 0.152, 0.327, 0.004, 0.0045))
    data[12].append(_blob(rng, 30, 0.163, 0.246, 0.0028, 0.0035))
    data[12].append(_blob(rng, 18, 0.332, 0.362, 0.0022, 0.0022))  # tiny speck near 3 left

    merged: dict[int, tuple[np.ndarray, np.ndarray]] = {}
    for cid, parts in data.items():
        xs = np.concatenate([p[0] for p in parts])
        ys = np.concatenate([p[1] for p in parts])
        merged[cid] = (xs, ys)
    return merged


def _draw_streamline(
    ax: plt.Axes,
    pts: list[tuple[float, float]],
    arrow_fracs: tuple[float, ...] = (0.35, 0.72),
    lw: float = 0.62,
    color: str = "#141414",
    arrow_len: float = 0.0095,
    arrow_half_w: float = 0.0036,
    zorder: int = 8,
) -> None:
    arr = np.asarray(pts, dtype=float)
    k = min(3, len(arr) - 1)
    if k < 1:
        return
    tck, _ = splprep([arr[:, 0], arr[:, 1]], s=0.0, k=k)
    u = np.linspace(0.0, 1.0, 80)
    xs, ys = splev(u, tck)
    ax.plot(xs, ys, color=color, linewidth=lw, solid_capstyle="round", zorder=zorder)

    # Compute arc-length parameterization for evenly placed arrowheads
    ds = np.hypot(np.diff(xs), np.diff(ys))
    s = np.concatenate([[0.0], np.cumsum(ds)])
    total = s[-1]
    if total < 1e-4:
        return

    for frac in arrow_fracs:
        target = np.clip(frac, 0.10, 0.92) * total
        idx = int(np.searchsorted(s, target))
        idx = max(1, min(len(xs) - 2, idx))
        px, py = xs[idx], ys[idx]
        tx = xs[idx + 1] - xs[idx - 1]
        ty = ys[idx + 1] - ys[idx - 1]
        tnorm = np.hypot(tx, ty)
        if tnorm < 1e-9:
            continue
        ux, uy = tx / tnorm, ty / tnorm
        nx, ny = -uy, ux

        tip = (px + ux * arrow_len * 0.55, py + uy * arrow_len * 0.55)
        left = (px - ux * arrow_len * 0.45 + nx * arrow_half_w, py - uy * arrow_len * 0.45 + ny * arrow_half_w)
        right = (px - ux * arrow_len * 0.45 - nx * arrow_half_w, py - uy * arrow_len * 0.45 - ny * arrow_half_w)
        ax.add_patch(Polygon([tip, left, right], closed=True, facecolor=color, edgecolor="none", zorder=zorder + 1))


def _get_streamlines() -> list[tuple[list[tuple[float, float]], tuple[float, ...]]]:
    """Curated vector-field streamlines aligned 1:1 with the reference manifold flow."""
    streams: list[tuple[list[tuple[float, float]], tuple[float, ...]]] = []

    # Cluster 0 -> 1 continuous downward flow seamlessly bridging neck
    c0_c1 = [
        ([(0.292, 0.822), (0.276, 0.768), (0.260, 0.712), (0.232, 0.652), (0.216, 0.618)], (0.26, 0.56, 0.85)),
        ([(0.312, 0.840), (0.302, 0.780), (0.292, 0.716), (0.268, 0.652), (0.248, 0.602)], (0.24, 0.54, 0.84)),
        ([(0.330, 0.846), (0.324, 0.784), (0.318, 0.718), (0.296, 0.650), (0.278, 0.592)], (0.24, 0.55, 0.85)),
        ([(0.352, 0.850), (0.348, 0.788), (0.344, 0.718), (0.328, 0.648), (0.312, 0.576)], (0.22, 0.52, 0.82)),
        ([(0.372, 0.852), (0.369, 0.790), (0.362, 0.718), (0.350, 0.645), (0.340, 0.562)], (0.25, 0.55, 0.84)),
        ([(0.391, 0.852), (0.392, 0.792), (0.378, 0.718), (0.372, 0.642), (0.366, 0.556)], (0.23, 0.53, 0.83)),
        ([(0.409, 0.856), (0.415, 0.796), (0.394, 0.720), (0.392, 0.642), (0.388, 0.554)], (0.24, 0.55, 0.84)),
        ([(0.424, 0.858), (0.436, 0.808), (0.436, 0.758)], (0.55,)),
        # Outer left short arcs framing cluster 1
        ([(0.246, 0.708), (0.220, 0.674), (0.204, 0.635)], (0.50,)),
        ([(0.278, 0.702), (0.248, 0.656), (0.232, 0.612)], (0.48,)),
        # Right inner neck fan flowing into 5
        ([(0.392, 0.690), (0.405, 0.625), (0.406, 0.550)], (0.42, 0.82)),
    ]
    streams.extend(c0_c1)

    # --- Cluster 5 -> Cluster 3 main downward S-shaped flow ---
    c5_c3 = [
        ([(0.340, 0.560), (0.330, 0.508), (0.312, 0.455), (0.305, 0.420)], (0.38, 0.78)),
        ([(0.358, 0.552), (0.348, 0.495), (0.336, 0.438), (0.332, 0.378), (0.336, 0.318)], (0.24, 0.58, 0.86)),
        ([(0.376, 0.548), (0.372, 0.488), (0.362, 0.428), (0.358, 0.365), (0.366, 0.295)], (0.22, 0.55, 0.85)),
        ([(0.394, 0.545), (0.396, 0.482), (0.390, 0.422), (0.386, 0.355), (0.396, 0.285)], (0.25, 0.56, 0.86)),
        ([(0.412, 0.544), (0.418, 0.480), (0.415, 0.415), (0.412, 0.350), (0.426, 0.278)], (0.26, 0.58, 0.88)),
        ([(0.430, 0.545), (0.438, 0.482), (0.438, 0.412), (0.438, 0.345), (0.454, 0.275)], (0.28, 0.60, 0.88)),
        ([(0.448, 0.546), (0.456, 0.482), (0.460, 0.410), (0.462, 0.342), (0.478, 0.272)], (0.24, 0.56, 0.86)),
        ([(0.466, 0.546), (0.476, 0.484), (0.480, 0.410), (0.484, 0.340), (0.502, 0.272)], (0.28, 0.62, 0.88)),
        ([(0.488, 0.548), (0.495, 0.488), (0.500, 0.418), (0.506, 0.348), (0.518, 0.288)], (0.32, 0.68)),
        ([(0.508, 0.546), (0.512, 0.486), (0.515, 0.425)], (0.48,)),
        # Left outer edge curved down-right into 3
        ([(0.324, 0.388), (0.312, 0.348), (0.328, 0.302), (0.352, 0.272)], (0.45, 0.82)),
        ([(0.316, 0.340), (0.324, 0.295), (0.350, 0.264)], (0.52,)),
    ]
    streams.extend(c5_c3)

    # --- Cluster 8 horizontal bridge -> Cluster 10 ---
    c8_c10 = [
        ([(0.522, 0.548), (0.548, 0.516), (0.620, 0.505), (0.715, 0.504), (0.785, 0.508)], (0.30, 0.66, 0.90)),
        ([(0.532, 0.558), (0.562, 0.526), (0.640, 0.515), (0.728, 0.513), (0.790, 0.516)], (0.38, 0.74)),
        ([(0.578, 0.494), (0.655, 0.490), (0.725, 0.492), (0.778, 0.496)], (0.40, 0.78)),
        ([(0.770, 0.518), (0.798, 0.538), (0.818, 0.554)], (0.55,)),
    ]
    streams.extend(c8_c10)

    # --- Cluster 6 isolated streamlines ---
    c6 = [
        ([(0.826, 0.712), (0.858, 0.692), (0.888, 0.652), (0.902, 0.600)], (0.36, 0.76)),
        ([(0.818, 0.678), (0.810, 0.635), (0.822, 0.588)], (0.50,)),
        ([(0.838, 0.655), (0.836, 0.605), (0.848, 0.568)], (0.48,)),
        ([(0.865, 0.648), (0.870, 0.602), (0.868, 0.568)], (0.52,)),
        ([(0.916, 0.650), (0.922, 0.608), (0.918, 0.575)], (0.50,)),
        ([(0.838, 0.576), (0.875, 0.566), (0.910, 0.572)], (0.55,)),
    ]
    streams.extend(c6)

    # --- Cluster 3 -> Cluster 2 bridge & rightward sweep toward 9 and 11 ---
    c2 = [
        ([(0.534, 0.282), (0.558, 0.242), (0.572, 0.196), (0.560, 0.158)], (0.38, 0.78)),
        ([(0.524, 0.262), (0.542, 0.220), (0.538, 0.172)], (0.52,)),
        ([(0.552, 0.296), (0.582, 0.252), (0.594, 0.200), (0.586, 0.156)], (0.34, 0.74)),
        ([(0.572, 0.304), (0.604, 0.258), (0.616, 0.204), (0.612, 0.158)], (0.32, 0.72)),
        ([(0.592, 0.306), (0.625, 0.260), (0.638, 0.206), (0.636, 0.160)], (0.32, 0.70)),
        ([(0.610, 0.302), (0.646, 0.255), (0.662, 0.205), (0.672, 0.168)], (0.35, 0.74)),
        ([(0.628, 0.295), (0.666, 0.250), (0.686, 0.205), (0.715, 0.180)], (0.36, 0.76)),
        ([(0.648, 0.285), (0.688, 0.242), (0.718, 0.212), (0.752, 0.200)], (0.38, 0.78)),
        ([(0.672, 0.270), (0.714, 0.236), (0.755, 0.224)], (0.48,)),
        # Lower edge sweeping right-upward
        ([(0.612, 0.132), (0.668, 0.148), (0.722, 0.172), (0.768, 0.204)], (0.35, 0.72)),
        ([(0.650, 0.160), (0.705, 0.176), (0.754, 0.206)], (0.48,)),
        # Branch 9 (upper right of 2)
        ([(0.752, 0.274), (0.778, 0.296), (0.806, 0.322)], (0.50,)),
        ([(0.764, 0.268), (0.794, 0.282), (0.822, 0.292)], (0.52,)),
        ([(0.728, 0.248), (0.748, 0.270), (0.768, 0.295)], (0.52,)),
        # Branch 11 (right tip of 2)
        ([(0.762, 0.236), (0.792, 0.242), (0.822, 0.244)], (0.55,)),
    ]
    streams.extend(c2)

    # --- Cluster 4 sweeping NW -> SE arcs ---
    c4 = [
        ([(0.138, 0.195), (0.142, 0.145), (0.158, 0.100), (0.190, 0.080)], (0.36, 0.76)),
        ([(0.152, 0.206), (0.162, 0.158), (0.184, 0.118), (0.218, 0.095)], (0.36, 0.74)),
        ([(0.166, 0.212), (0.182, 0.166), (0.208, 0.128), (0.244, 0.108)], (0.38, 0.76)),
        ([(0.180, 0.212), (0.202, 0.172), (0.232, 0.142), (0.268, 0.124)], (0.40, 0.78)),
        ([(0.196, 0.206), (0.224, 0.178), (0.258, 0.158)], (0.48,)),
        ([(0.130, 0.165), (0.136, 0.114), (0.164, 0.076), (0.198, 0.068)], (0.42, 0.80)),
    ]
    streams.extend(c4)

    # --- Cluster 7 vertical/curved streamlines ---
    c7 = [
        ([(0.228, 0.348), (0.218, 0.298), (0.202, 0.252), (0.184, 0.216)], (0.36, 0.76)),
        ([(0.210, 0.292), (0.194, 0.254), (0.168, 0.232)], (0.50,)),
        ([(0.212, 0.252), (0.232, 0.238), (0.244, 0.218)], (0.52,)),
        ([(0.196, 0.285), (0.172, 0.288), (0.156, 0.296)], (0.52,)),
    ]
    streams.extend(c7)

    return streams


def build_figure(out_png: Path) -> None:
    rng = np.random.default_rng(42)
    clusters = _generate_clusters(rng)
    palette = _get_cluster_colors()

    # Exact reference aspect ratio: 518 / 512 = 1.0117
    fig = plt.figure(figsize=(6.0, 5.93), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Invisible full-bleed white anchor keeps bbox_inches="tight" at exact 1:1.012 aspect ratio
    ax.add_patch(Rectangle((0.0, 0.0), 1.0, 1.0, facecolor="#FFFFFF", edgecolor="none", zorder=0))

    # Layer order matches natural depth in reference image
    draw_order = [3, 2, 8, 9, 4, 7, 1, 0, 5, 6, 10, 11, 12]
    for cid in draw_order:
        xs, ys = clusters[cid]
        core_hex, edge_hex = palette[cid]
        cx, cy = float(np.median(xs)), float(np.median(ys))
        dist = np.hypot(xs - cx, ys - cy)
        dmax = np.percentile(dist, 92) + 1e-6
        t = np.clip(dist / dmax, 0.0, 1.0)

        # Blend edge tint smoothly with core hue
        rc, gc, bc = mcolors.to_rgb(core_hex)
        re, ge, be = mcolors.to_rgb(edge_hex)
        cols = np.column_stack([
            rc * (1 - 0.55 * t) + re * (0.55 * t),
            gc * (1 - 0.55 * t) + ge * (0.55 * t),
            bc * (1 - 0.55 * t) + be * (0.55 * t),
            np.clip(0.84 - 0.28 * t, 0.42, 0.88),
        ])
        size = 4.9 if cid in (0, 1, 2, 3, 4, 5) else 5.2
        ax.scatter(xs, ys, s=size, c=cols, edgecolors="none", rasterized=False, zorder=2 + (cid in (5, 11, 12)))

    # Subtle internal blue-violet core highlight inside cluster 0 to echo reference depth
    x0, y0 = clusters[0]
    core0_mask = y0 > 0.725
    c0_hex = palette[0][0]
    ax.scatter(
        x0[core0_mask][::2],
        y0[core0_mask][::2],
        s=3.2,
        c=c0_hex,
        alpha=0.52,
        edgecolors="none",
        zorder=3.2,
    )

    # Streamline vector field overlay
    for pts, fracs in _get_streamlines():
        _draw_streamline(
            ax,
            pts,
            arrow_fracs=fracs,
            lw=0.60,
            color="#111111",
            arrow_len=0.0092,
            arrow_half_w=0.0033,
            zorder=8,
        )

    # Cluster labels 0..12 with crisp short leader ticks (zero collision with streamlines)
    label_specs: list[tuple[str, tuple[float, float], tuple[float, float]]] = [
        ("0", (0.458, 0.848), (0.431, 0.818)),
        ("1", (0.222, 0.560), (0.254, 0.596)),
        ("2", (0.768, 0.118), (0.742, 0.160)),
        ("3", (0.562, 0.366), (0.528, 0.336)),
        ("4", (0.314, 0.105), (0.278, 0.130)),
        ("5", (0.274, 0.438), (0.304, 0.464)),
        ("6", (0.808, 0.742), (0.836, 0.704)),
        ("7", (0.262, 0.286), (0.228, 0.270)),
        ("8", (0.560, 0.592), (0.536, 0.558)),
        ("9", (0.822, 0.344), (0.788, 0.308)),
        ("10", (0.728, 0.580), (0.758, 0.536)),
        ("11", (0.848, 0.190), (0.812, 0.214)),
        ("12", (0.142, 0.384), (0.164, 0.346)),
    ]
    for txt, (tx, ty), (lx, ly) in label_specs:
        ax.plot([tx + (lx - tx) * 0.24, lx], [ty + (ly - ty) * 0.24, ly], color="#111111", lw=0.95, zorder=10)
        ax.text(
            tx,
            ty,
            txt,
            fontsize=11.5,
            fontweight="normal",
            color="#111111",
            ha="center",
            va="center",
            zorder=11,
        )

    # Panel letter 'c' (top-left bold, exact position)
    ax.text(0.088, 0.905, "c", fontsize=25, fontweight="bold", color="#000000", ha="center", va="center", zorder=12)

    # Minimal Chinese title (desensitized: no biomedical/RNA/cell terms) in clean top margin
    ax.text(
        0.54,
        0.945,
        "高维流形降维散点与相空间速率流线场",
        fontsize=10.5,
        fontweight="bold",
        color="#222222",
        ha="center",
        va="center",
        zorder=12,
    )

    # Subtle bottom-left axis orientation glyph (clean, non-intrusive, Chinese labels)
    ax.annotate(
        "",
        xy=(0.115, 0.045),
        xytext=(0.045, 0.045),
        arrowprops=dict(arrowstyle="-|>", color="#444444", lw=0.8, mutation_scale=7),
        zorder=11,
    )
    ax.annotate(
        "",
        xy=(0.045, 0.115),
        xytext=(0.045, 0.045),
        arrowprops=dict(arrowstyle="-|>", color="#444444", lw=0.8, mutation_scale=7),
        zorder=11,
    )
    ax.text(0.080, 0.025, "流形分量 1", fontsize=6.8, color="#444444", ha="center", va="center", zorder=11)
    ax.text(0.025, 0.080, "流形分量 2", fontsize=6.8, color="#444444", ha="center", va="center", rotation=90, zorder=11)

    # Subtle footer annotation in empty bottom-right corner
    ax.text(
        0.96,
        0.028,
        "簇群 0–12 · 矢量箭头表征状态演化方向",
        fontsize=6.5,
        color="#666666",
        ha="right",
        va="center",
        zorder=11,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    build_figure(out_png)


if __name__ == "__main__":
    main()
