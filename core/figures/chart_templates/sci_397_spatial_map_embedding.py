import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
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


# ---------------------------------------------------------------------------
# Color palette (exact ColorBrewer Set2/Set3 hues sampled from reference)
# ---------------------------------------------------------------------------
CLUSTER_NAMES = [
    "smcs",        # 0: orange hook + bridge
    "pericytes",   # 1: slate-blue boomerang
    "mastcs",      # 2: pink small island
    "faps",        # 3: coral-red left peninsula
    "apcs2",       # 4: lavender upper lobe
    "apcs1",       # 5: pale-yellow main mass
    "endoscs",     # 6: purple upper-right lobe
    "endovcs",     # 7: light-gray main right mass
    "endoacs",     # 8: mint-green lower-right tail
    "adipocytes",  # 9: teal central island
    "tcells",      # 10: lime-green bottom-right comma
    "macro1",      # 11: sky-blue bottom-left oval
    "macro2",      # 12: medium-gray bottom-right boot
]

DEFAULT_COLORS = [
    "#FC8D62",  # smcs (orange)
    "#8DA0CB",  # pericytes (slate blue)
    "#E78AC3",  # mastcs (pink)
    "#FB8072",  # faps (coral red)
    "#BEBADA",  # apcs2 (lavender)
    "#FFFFB3",  # apcs1 (pale yellow)
    "#BC80BD",  # endoscs (purple)
    "#D9D9D9",  # endovcs (light gray)
    "#CCEBC5",  # endoacs (mint green)
    "#8DD3C7",  # adipocytes (teal)
    "#B3DE69",  # tcells (lime green)
    "#80B1D3",  # macro1 (sky blue)
    "#B3B3B3",  # macro2 (medium gray)
]


def resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = list(get_palette("auto"))
        if not pal:
            pal = list(DEFAULT_COLORS)
        # Ensure strong distinct coverage across all 13 clusters
        out = [pal[i % len(pal)] for i in range(len(DEFAULT_COLORS))]
        return out
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.94, len(DEFAULT_COLORS))]
    return list(DEFAULT_COLORS)


# ---------------------------------------------------------------------------
# Organic UMAP cluster geometry helpers (standalone parametric synthesis)
# ---------------------------------------------------------------------------
def _sample_capsule_chain(rng, segments, n_pts, noise_scale=0.32, core_bias=0.68):
    """Sample densely packed organic points along a chain of tapered capsules.
    segments: list of (x0, y0, r0, x1, y1, r1, weight)
    """
    weights = np.array([s[6] for s in segments], dtype=float)
    weights /= weights.sum()
    counts = rng.multinomial(n_pts, weights)
    xs, ys = [], []
    for (x0, y0, r0, x1, y1, r1, _), cnt in zip(segments, counts):
        if cnt <= 0:
            continue
        t = rng.uniform(0.0, 1.0, size=cnt)
        cx = x0 + (x1 - x0) * t
        cy = y0 + (y1 - y0) * t
        rr = r0 + (r1 - r0) * t
        # Soft disk fill with slight organic boundary ripple
        angle = rng.uniform(0.0, 2.0 * np.pi, size=cnt)
        rad = np.sqrt(rng.uniform(0.0, 1.0, size=cnt))
        # Push slightly away from extreme edge except occasional bump
        rad = np.where(rng.uniform(0, 1, cnt) < core_bias, rad * 0.92, rad * (1.0 + rng.normal(0, noise_scale * 0.28, cnt)))
        rad = np.clip(rad, 0.0, 1.25)
        xs.append(cx + rr * rad * np.cos(angle))
        ys.append(cy + rr * rad * np.sin(angle))
    return np.concatenate(xs), np.concatenate(ys)


def _sample_blob(rng, cx, cy, rx, ry, angle_deg, n_pts, ripple=None):
    """Sample an organically rippled elliptical blob."""
    ang = rng.uniform(0.0, 2.0 * np.pi, size=n_pts)
    rad = np.sqrt(rng.uniform(0.0, 1.0, size=n_pts))
    mod = np.ones(n_pts)
    if ripple:
        for k, amp, ph in ripple:
            mod += amp * np.sin(k * ang + ph)
    lx = rx * rad * mod * np.cos(ang)
    ly = ry * rad * mod * np.sin(ang)
    th = np.deg2rad(angle_deg)
    x = cx + lx * np.cos(th) - ly * np.sin(th)
    y = cy + lx * np.sin(th) + ly * np.cos(th)
    return x, y


def _add_satellites(rng, x, y, centers, n_each=3, spread=0.004):
    sx, sy = [x], [y]
    for cx, cy, cnt in centers:
        sx.append(cx + rng.normal(0, spread, size=cnt))
        sy.append(cy + rng.normal(0, spread, size=cnt))
    return np.concatenate(sx), np.concatenate(sy)


def generate_clusters(seed=42):
    rng = np.random.default_rng(seed)
    all_x, all_y, all_c = [], [], []

    def push(x, y, cid):
        all_x.append(x)
        all_y.append(y)
        all_c.append(np.full(len(x), cid, dtype=int))

    # 0: SMCs (orange) - distinctive hook head + diagonal thin bridge
    x, y = _sample_capsule_chain(rng, [
        (0.462, 0.742, 0.008, 0.448, 0.750, 0.015, 0.25),  # top knob
        (0.448, 0.750, 0.015, 0.422, 0.730, 0.014, 0.22),  # left shoulder
        (0.422, 0.730, 0.013, 0.432, 0.698, 0.010, 0.20),  # left bend down
        (0.432, 0.698, 0.009, 0.478, 0.681, 0.005, 0.20),  # narrow bridge 1
        (0.478, 0.681, 0.005, 0.515, 0.668, 0.005, 0.13),  # narrow bridge 2
    ], 1150)
    # tiny inward tip on the hook opening
    x2, y2 = _sample_blob(rng, 0.464, 0.728, 0.006, 0.006, 0, 55)
    push(np.concatenate([x, x2]), np.concatenate([y, y2]), 0)

    # 1: Pericytes (slate blue) - J/boomerang attached at bridge tip
    x, y = _sample_capsule_chain(rng, [
        (0.515, 0.668, 0.009, 0.530, 0.642, 0.016, 0.22),  # inner joint
        (0.530, 0.642, 0.016, 0.502, 0.625, 0.016, 0.22),  # bottom curve
        (0.502, 0.625, 0.013, 0.483, 0.643, 0.009, 0.11),  # bottom-left stub
        (0.530, 0.642, 0.019, 0.562, 0.675, 0.019, 0.26),  # rising diagonal body
        (0.562, 0.675, 0.018, 0.592, 0.712, 0.012, 0.19),  # top-right rounded tip
    ], 1950)
    push(x, y, 1)

    # 2: MastCs (pink) - tiny triangular island at top right + tiny isolated speck
    x, y = _sample_capsule_chain(rng, [
        (0.734, 0.822, 0.005, 0.748, 0.808, 0.010, 0.55),
        (0.748, 0.808, 0.010, 0.764, 0.799, 0.005, 0.45),
    ], 160)
    x_s, y_s = _sample_blob(rng, 0.844, 0.692, 0.0032, 0.0028, 20, 10)
    push(np.concatenate([x, x_s]), np.concatenate([y, y_s]), 2)

    # 3: FAPs (coral red) - left peninsula blending into APCs1
    x, y = _sample_capsule_chain(rng, [
        (0.106, 0.502, 0.011, 0.125, 0.517, 0.017, 0.24),
        (0.125, 0.517, 0.017, 0.156, 0.542, 0.021, 0.28),
        (0.156, 0.542, 0.022, 0.180, 0.562, 0.020, 0.24),
        (0.156, 0.520, 0.019, 0.196, 0.534, 0.020, 0.24),
    ], 1850)
    x, y = _add_satellites(rng, x, y, [(0.145, 0.503, 18), (0.179, 0.500, 14), (0.187, 0.491, 8)], spread=0.005)
    push(x, y, 3)

    # 4: APCs2 (lavender) - vertical thumb lobe on top-right of yellow cluster
    x, y = _sample_capsule_chain(rng, [
        (0.296, 0.598, 0.008, 0.296, 0.572, 0.014, 0.48),
        (0.296, 0.572, 0.016, 0.294, 0.545, 0.016, 0.52),
    ], 580)
    push(x, y, 4)

    # 5: APCs1 (pale yellow) - large rounded mass in middle-left
    x, y = _sample_blob(rng, 0.268, 0.502, 0.068, 0.056, -12, 4200,
                        ripple=[(3, 0.09, 0.4), (5, 0.06, 1.3), (2, 0.05, 0.7)])
    x2, y2 = _sample_capsule_chain(rng, [
        (0.212, 0.542, 0.022, 0.262, 0.544, 0.026, 0.45),
        (0.258, 0.466, 0.024, 0.305, 0.455, 0.014, 0.35),
        (0.305, 0.455, 0.012, 0.332, 0.438, 0.006, 0.20),
    ], 1700)
    x_f, y_f = np.concatenate([x, x2]), np.concatenate([y, y2])
    x_f, y_f = _add_satellites(rng, x_f, y_f, [(0.194, 0.482, 8), (0.312, 0.439, 10)], spread=0.004)
    # tiny stray dot matching original near yellow tip
    push(x_f, y_f, 5)

    # 6: EndoSCs (purple) - plump diagonal upper-right lobe
    x, y = _sample_blob(rng, 0.862, 0.574, 0.064, 0.044, 24, 2100,
                        ripple=[(3, 0.11, -0.5), (5, 0.08, 1.1), (7, 0.05, 0.3)])
    x2, y2 = _sample_capsule_chain(rng, [
        (0.818, 0.548, 0.024, 0.875, 0.582, 0.029, 0.60),
        (0.875, 0.582, 0.026, 0.916, 0.604, 0.015, 0.40),
    ], 650)
    push(np.concatenate([x, x2]), np.concatenate([y, y2]), 6)

    # 7: EndoVCs (light gray) - large bulbous tilted central-right mass
    x, y = _sample_blob(rng, 0.748, 0.484, 0.068, 0.048, 12, 4100,
                        ripple=[(3, 0.07, 1.2), (5, 0.04, -0.4)])
    x2, y2 = _sample_capsule_chain(rng, [
        (0.790, 0.502, 0.028, 0.822, 0.530, 0.022, 0.45),
        (0.786, 0.468, 0.025, 0.818, 0.458, 0.016, 0.35),
        (0.706, 0.466, 0.022, 0.748, 0.450, 0.022, 0.20),
    ], 1500)
    x_f, y_f = np.concatenate([x, x2]), np.concatenate([y, y2])
    x_f, y_f = _add_satellites(rng, x_f, y_f, [(0.822, 0.432, 10), (0.768, 0.440, 8)], spread=0.004)
    push(x_f, y_f, 7)

    # 8: EndoACs (mint green) - slender diagonal curving tail to lower right
    x, y = _sample_capsule_chain(rng, [
        (0.824, 0.455, 0.014, 0.854, 0.422, 0.014, 0.34),
        (0.854, 0.422, 0.012, 0.885, 0.392, 0.011, 0.28),
        (0.885, 0.392, 0.011, 0.916, 0.372, 0.016, 0.26),
        (0.916, 0.372, 0.015, 0.922, 0.356, 0.010, 0.12),
    ], 1450)
    push(x, y, 8)

    # 9: Adipocytes (teal) - broad hat/almond island in lower center
    x, y = _sample_blob(rng, 0.482, 0.336, 0.078, 0.048, 8, 3600,
                        ripple=[(3, 0.10, -1.3), (2, 0.06, 0.4), (5, 0.04, 0.9)])
    x2, y2 = _sample_capsule_chain(rng, [
        (0.414, 0.326, 0.016, 0.478, 0.374, 0.025, 0.40),
        (0.478, 0.374, 0.024, 0.542, 0.334, 0.022, 0.38),
        (0.448, 0.305, 0.020, 0.506, 0.300, 0.020, 0.22),
    ], 1400)
    x_f, y_f = np.concatenate([x, x2]), np.concatenate([y, y2])
    # tiny teal outliers matching reference (near yellow tip, near purple left edge, near lime top)
    x_f, y_f = _add_satellites(rng, x_f, y_f, [
        (0.452, 0.386, 5),
        (0.339, 0.432, 6),
        (0.793, 0.580, 6),
        (0.758, 0.258, 4),
    ], spread=0.0022)
    push(x_f, y_f, 9)

    # 10: T cells (lime green) - slender curved vertical comma bottom right
    x, y = _sample_capsule_chain(rng, [
        (0.768, 0.278, 0.006, 0.778, 0.264, 0.007, 0.25),
        (0.778, 0.264, 0.007, 0.785, 0.238, 0.007, 0.35),
        (0.785, 0.238, 0.007, 0.796, 0.208, 0.006, 0.40),
    ], 340)
    push(x, y, 10)

    # 11: Macro 1 (sky blue) - plump cloud/oval bottom center-left
    x, y = _sample_blob(rng, 0.478, 0.118, 0.044, 0.041, -18, 1750,
                        ripple=[(3, 0.08, 0.8), (4, 0.06, -0.7)])
    x2, y2 = _sample_capsule_chain(rng, [
        (0.448, 0.130, 0.015, 0.486, 0.138, 0.018, 0.55),
        (0.464, 0.095, 0.019, 0.506, 0.114, 0.016, 0.45),
    ], 750)
    push(np.concatenate([x, x2]), np.concatenate([y, y2]), 11)

    # 12: Macro 2 (medium gray) - irregular arrow/boot extending right from Macro 1
    x, y = _sample_capsule_chain(rng, [
        (0.514, 0.128, 0.011, 0.550, 0.138, 0.019, 0.36),
        (0.550, 0.138, 0.018, 0.568, 0.168, 0.012, 0.24),  # upper peak
        (0.550, 0.138, 0.017, 0.600, 0.132, 0.011, 0.26),  # right arm
        (0.600, 0.132, 0.010, 0.629, 0.134, 0.008, 0.14),  # right toe
    ], 1150)
    push(x, y, 12)

    X = np.concatenate(all_x)
    Y = np.concatenate(all_y)
    C = np.concatenate(all_c)

    # Authentic subtle inter-cluster border mixing (sparse stray dots like real UMAP)
    mix_pairs = [
        (0, 1, 0.025, 0.495, 0.680, 0.035),
        (3, 5, 0.140, 0.195, 0.535, 0.045),
        (4, 5, 0.080, 0.295, 0.550, 0.035),
        (6, 7, 0.045, 0.822, 0.540, 0.035),
        (7, 8, 0.055, 0.825, 0.460, 0.032),
        (11, 12, 0.075, 0.515, 0.128, 0.032),
    ]
    for c_a, c_b, prob, mx, my, rad in mix_pairs:
        near_a = (C == c_a) & (np.hypot(X - mx, Y - my) < rad)
        near_b = (C == c_b) & (np.hypot(X - mx, Y - my) < rad)
        flip_a = near_a & (rng.uniform(0, 1, len(C)) < prob)
        flip_b = near_b & (rng.uniform(0, 1, len(C)) < prob)
        C[flip_a] = c_b
        C[flip_b] = c_a

    # Very light background scatter of single stray dots inside large clusters (like real scRNA UMAP)
    for src, dst, n_swap in [(5, 3, 28), (5, 4, 22), (7, 6, 30), (9, 5, 18), (9, 7, 14), (11, 9, 10)]:
        idx = np.where(C == src)[0]
        pick = rng.choice(idx, size=min(n_swap, len(idx)), replace=False)
        C[pick] = dst

    # Shuffle draw order slightly so mixed points appear naturally on top
    perm = rng.permutation(len(C))
    return X[perm], Y[perm], C[perm]


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = resolve_colors()
    X, Y, C = generate_clusters(seed=42)

    # Exact aspect ratio 646 / 565 = 1.1434
    fig = plt.figure(figsize=(6.46, 5.65), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("auto")
    ax.axis("off")

    # Signature Seurat/Nature outlined-union scatter plot:
    # Layer 1: slightly larger black circles form crisp thin outer border + subtle interior pinpricks
    ax.scatter(
        X, Y,
        s=13.2,
        c="#000000",
        edgecolors="none",
        linewidths=0,
        rasterized=False,
        zorder=2,
    )
    # Layer 2: slightly smaller colored circles sit inside the black shell
    point_colors = np.array(colors, dtype=object)[C]
    ax.scatter(
        X, Y,
        s=7.4,
        c=point_colors,
        edgecolors="none",
        linewidths=0,
        rasterized=False,
        zorder=3,
    )
    # Layer 3: sparse authentic micro-pinpricks (emulates real UMAP sub-pixel border gaps)
    rng_speck = np.random.default_rng(123)
    speck_idx = rng_speck.choice(len(X), size=420, replace=False)
    speck_sz = rng_speck.uniform(0.35, 1.65, size=len(speck_idx))
    ax.scatter(
        X[speck_idx], Y[speck_idx],
        s=speck_sz,
        c="#000000",
        edgecolors="none",
        linewidths=0,
        rasterized=False,
        zorder=4,
    )

    # Panel index letter (top left, Nature style)
    ax.text(
        0.062, 0.916, "e",
        fontsize=21.5, fontweight="bold", color="#000000",
        ha="left", va="center", zorder=5,
    )

    # Centered main title (desensitized & Chinese localized)
    ax.text(
        0.514, 0.882, "低维嵌入：多源簇群分布",
        fontsize=15.8, fontweight="normal", color="#000000",
        ha="center", va="center", zorder=5,
    )

    # Cluster annotations (desensitized generic system terms, Chinese, zero overlap)
    labels = [
        (0.396, 0.742, "动态簇 S", "right",  "center"),
        (0.562, 0.652, "协同簇 P", "left",   "center"),
        (0.764, 0.770, "稀疏簇 M", "center", "center"),
        (0.108, 0.588, "边缘簇 F", "center", "center"),
        (0.298, 0.618, "亚簇 A2",  "center", "center"),
        (0.348, 0.464, "主簇 A1",  "left",   "center"),
        (0.864, 0.656, "边界簇 S", "center", "center"),
        (0.718, 0.548, "核心簇 V", "right",  "center"),
        (0.840, 0.346, "延伸簇 A", "center", "center"),
        (0.484, 0.336, "中心簇 C", "center", "center"),
        (0.806, 0.244, "离散簇 T", "left",   "center"),
        (0.402, 0.098, "状态簇 1", "right",  "center"),
        (0.562, 0.186, "状态簇 2", "center", "center"),
    ]
    for lx, ly, txt, ha, va in labels:
        ax.text(
            lx, ly, txt,
            fontsize=12.0, fontweight="normal", color="#000000",
            ha=ha, va=va, zorder=6,
        )

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
