import os
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

# NewMathAgent palette integration
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors_and_cmap():
    env_pal = os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    env_cmap = os.environ.get("NMA_FIG_CMAP")

    # Faithful sub-cluster palette sampled from the original 2x2 UMAP
    default_pool = [
        "#A33716",  # brick / saddle brown-red
        "#A8AF12",  # olive yellow-green
        "#518CE8",  # cobalt blue
        "#6D0E75",  # deep royal purple
        "#125A34",  # forest dark green
        "#EA2615",  # vivid crimson red
        "#8F4712",  # saddle brown
        "#78EDF4",  # bright icy cyan
        "#F59E9E",  # soft coral pink
        "#F2C0DC",  # pastel rose
        "#94D8B9",  # seafoam mint
        "#A8E03C",  # lime green
        "#7F1FE0",  # electric violet
        "#FBEA52",  # bright lemon yellow
        "#FF8200",  # bright orange
        "#B0177D",  # magenta berry
        "#213B8B",  # navy blue
        "#102D1C",  # dark pine charcoal
        "#D4AD94",  # warm tan
        "#D2C3BA",  # taupe grey
        "#76677B",  # muted plum
        "#2F453B",  # slate pine
        "#3BC439",  # emerald green
        "#C8ECEE",  # pale icy cyan
        "#8C8988",  # mid slate grey
    ]

    default_dots = ["#34B3F1", "#4A72A8", "#FA990E", "#F2C6DC"]

    if env_pal and get_palette is not None:
        base_pal = list(get_palette("auto"))
        if len(base_pal) < 4:
            base_pal = (base_pal * 4)[:4]
        dots = base_pal[:4]
        pool = []
        for i in range(25):
            c = np.array(matplotlib.colors.to_rgb(base_pal[i % len(base_pal)]))
            factor = 0.56 + 0.54 * ((i // len(base_pal)) % 3) / 2.0
            c_adj = np.clip(c * factor + (0.14 if i % 5 == 0 else 0.0), 0.04, 0.96)
            pool.append(matplotlib.colors.to_hex(c_adj))
    else:
        dots = default_dots
        pool = default_pool

    if env_cmap:
        if get_colormap is not None:
            try:
                cmap = get_colormap()
            except Exception:
                cmap = plt.get_cmap(env_cmap)
        else:
            cmap = plt.get_cmap(env_cmap)
    else:
        cmap = LinearSegmentedColormap.from_list(
            "nma_umap_orig",
            ["#31433E", "#6188D4", "#A8AF24", "#C7A287", "#BA3D1C"],
        )

    return dots, pool, cmap, bool(env_pal or env_cmap)


def _compact_blob(rng, cx, cy, sx, sy, n, angle=0.0, curl=0.0, power=0.62):
    """Compact bounded-tail manifold cluster mimicking sharp UMAP island edges."""
    theta = rng.uniform(0, 2 * np.pi, n)
    r = rng.beta(1.5, 1.35, n) ** power
    wobble = 1.0 + 0.14 * np.sin(3 * theta + cx * 12) + 0.10 * np.cos(5 * theta + cy * 9)
    x = r * wobble * np.cos(theta) * sx
    y = r * wobble * np.sin(theta) * sy + curl * (r * np.cos(theta)) ** 2 * sy
    halo = rng.random(n) < 0.10
    x[halo] *= rng.uniform(1.06, 1.34, halo.sum())
    y[halo] *= rng.uniform(1.06, 1.34, halo.sum())
    ca, sa = np.cos(angle), np.sin(angle)
    rx = ca * x - sa * y + cx
    ry = sa * x + ca * y + cy
    return rx, ry


def _banana(rng, x0, y0, x1, y1, bend, width, n):
    s = rng.beta(1.2, 1.2, n)
    mx = (x0 + x1) * 0.5
    my = (y0 + y1) * 0.5
    dx, dy = x1 - x0, y1 - y0
    ln = np.hypot(dx, dy) + 1e-8
    nx, ny = -dy / ln, dx / ln
    cpx, cpy = mx + nx * bend, my + ny * bend
    bx = (1 - s) ** 2 * x0 + 2 * (1 - s) * s * cpx + s ** 2 * x1
    by = (1 - s) ** 2 * y0 + 2 * (1 - s) * s * cpy + s ** 2 * y1
    # Tapered crisp tube rather than wide gaussian
    off = rng.normal(0, width * 0.65, n)
    off = np.clip(off, -width * 1.4, width * 1.4)
    bx += nx * off
    by += ny * off
    return bx, by


def _finalize_colors(x, y, c_idx, pool, cmap, recolor, bias_axis="y"):
    if recolor:
        if bias_axis == "y":
            span = float(np.ptp(y)) + 1e-8
            grad = (y - y.min()) / span
        else:
            span = float(np.ptp(x)) + 1e-8
            grad = (x - x.min()) / span
        vals = (c_idx / max(int(c_idx.max()), 1)) * 0.84 + 0.14 * grad
        return cmap(np.clip(vals, 0.0, 1.0))
    return np.array([pool[i % len(pool)] for i in c_idx])


def _assemble(rng, specs, pool, cmap, recolor, bias_axis="y"):
    xs, ys, cs = [], [], []
    for kind, p, ci in specs:
        bx, by = _compact_blob(rng, *p) if kind == "blob" else _banana(rng, *p)
        xs.append(bx)
        ys.append(by)
        cs.append(np.full(bx.shape, ci, dtype=int))
    x = np.concatenate(xs)
    y = np.concatenate(ys)
    c_idx = np.concatenate(cs)
    # Shuffle moderately so adjacent UMAP subclusters blend organically into continuous islands
    perm = rng.permutation(len(x))
    x, y, c_idx = x[perm], y[perm], c_idx[perm]
    colors = _finalize_colors(x, y, c_idx, pool, cmap, recolor, bias_axis)
    return x, y, colors


def _build_panel_a(rng, pool, cmap, recolor):
    """Top-left: sharp vertical double-lobed manifold with tiny satellites (主模态簇群 A)"""
    specs = [
        ("blob", (0.43, 0.81, 0.118, 0.072, 2200, -0.10, -0.15), 3),
        ("blob", (0.57, 0.77, 0.068, 0.052, 1000, 0.25, 0.0), 4),
        ("blob", (0.21, 0.70, 0.088, 0.076, 1750, 0.45, 0.10), 2),
        ("blob", (0.30, 0.69, 0.060, 0.062, 950, -0.12, 0.0), 9),
        ("blob", (0.33, 0.58, 0.085, 0.058, 1300, 0.08, 0.0), 24),
        ("blob", (0.46, 0.64, 0.108, 0.128, 3200, 0.15, -0.06), 6),
        ("blob", (0.39, 0.71, 0.068, 0.072, 1250, -0.12, 0.0), 0),
        ("blob", (0.30, 0.46, 0.095, 0.068, 2100, 0.18, -0.08), 1),
        ("blob", (0.20, 0.53, 0.055, 0.042, 680, -0.15, 0.0), 10),
        ("blob", (0.38, 0.49, 0.062, 0.058, 1050, 0.05, 0.0), 1),
        ("blob", (0.45, 0.24, 0.100, 0.098, 2500, 0.10, 0.0), 7),
        ("blob", (0.53, 0.22, 0.078, 0.084, 2250, -0.15, 0.0), 5),
        ("blob", (0.51, 0.32, 0.072, 0.058, 1300, 0.05, 0.0), 12),
        ("blob", (0.43, 0.19, 0.062, 0.055, 980, 0.20, 0.0), 13),
        ("blob", (0.61, 0.13, 0.055, 0.048, 950, -0.18, 0.0), 4),
        ("banana", (0.09, 0.11, 0.22, 0.02, -0.025, 0.015, 450), 22),
        ("blob", (0.75, 0.47, 0.048, 0.030, 560, 0.12, 0.0), 9),
        ("banana", (0.80, 0.44, 0.89, 0.43, -0.008, 0.008, 175), 14),
        ("banana", (0.91, 0.65, 0.96, 0.69, 0.004, 0.005, 90), 16),
    ]
    return _assemble(rng, specs, pool, cmap, recolor, "y")


def _build_panel_b(rng, pool, cmap, recolor):
    """Top-right: dense rounded multi-stratum diamond manifold (主模态簇群 B)"""
    specs = [
        ("blob", (0.71, 0.80, 0.165, 0.112, 4200, -0.30, -0.10), 8),
        ("blob", (0.58, 0.88, 0.132, 0.064, 2100, -0.16, 0.0), 18),
        ("blob", (0.85, 0.60, 0.082, 0.068, 1400, 0.20, 0.0), 11),
        ("blob", (0.38, 0.76, 0.132, 0.084, 2600, 0.50, 0.10), 20),
        ("blob", (0.43, 0.87, 0.066, 0.044, 780, 0.18, 0.0), 16),
        ("blob", (0.16, 0.58, 0.078, 0.066, 1250, 0.35, 0.0), 17),
        ("blob", (0.23, 0.50, 0.102, 0.082, 2050, -0.18, 0.0), 3),
        ("blob", (0.37, 0.60, 0.125, 0.105, 3200, 0.12, 0.0), 2),
        ("blob", (0.48, 0.68, 0.102, 0.084, 2400, -0.10, 0.0), 13),
        ("blob", (0.60, 0.66, 0.115, 0.095, 2900, 0.08, 0.0), 10),
        ("blob", (0.52, 0.57, 0.118, 0.092, 2900, 0.0, 0.0), 23),
        ("blob", (0.42, 0.45, 0.118, 0.076, 2600, 0.06, 0.0), 14),
        ("blob", (0.51, 0.43, 0.120, 0.068, 2700, -0.04, 0.0), 15),
        ("blob", (0.62, 0.47, 0.115, 0.082, 2650, 0.22, 0.0), 0),
        ("blob", (0.52, 0.51, 0.098, 0.058, 1750, -0.08, 0.0), 9),
        ("blob", (0.35, 0.36, 0.096, 0.074, 1950, 0.26, 0.0), 22),
        ("blob", (0.52, 0.28, 0.135, 0.085, 3100, 0.06, 0.0), 1),
        ("blob", (0.69, 0.34, 0.105, 0.082, 2250, -0.18, 0.0), 10),
        ("blob", (0.64, 0.39, 0.082, 0.066, 1380, 0.10, 0.0), 19),
        ("blob", (0.76, 0.42, 0.084, 0.064, 1280, -0.25, 0.0), 18),
        ("blob", (0.67, 0.17, 0.056, 0.044, 860, 0.15, 0.0), 0),
        ("blob", (0.54, 0.12, 0.026, 0.022, 240, 0.0, 0.0), 12),
        ("banana", (0.34, 0.22, 0.40, 0.06, -0.025, 0.028, 960), 10),
        ("blob", (0.39, 0.07, 0.026, 0.030, 320, -0.2, 0.0), 7),
    ]
    return _assemble(rng, specs, pool, cmap, recolor, "x")


def _build_panel_c(rng, pool, cmap, recolor):
    """Bottom-left: teardrop manifold with slender upper spire & distant wisps (主模态簇群 C)"""
    specs = [
        ("banana", (0.64, 0.59, 0.66, 0.79, -0.014, 0.022, 680), 1),
        ("blob", (0.65, 0.79, 0.036, 0.036, 400, 0.1, 0.0), 10),
        ("blob", (0.61, 0.53, 0.042, 0.054, 580, -0.1, 0.0), 15),
        ("blob", (0.57, 0.43, 0.076, 0.068, 1650, 0.1, 0.0), 13),
        ("blob", (0.48, 0.37, 0.088, 0.068, 1950, 0.22, 0.0), 12),
        ("blob", (0.59, 0.35, 0.072, 0.076, 1750, -0.12, 0.0), 10),
        ("blob", (0.55, 0.28, 0.078, 0.068, 1900, 0.1, 0.0), 7),
        ("blob", (0.50, 0.21, 0.102, 0.086, 3050, -0.08, 0.0), 5),
        ("blob", (0.71, 0.27, 0.084, 0.072, 1650, -0.18, 0.0), 13),
        ("blob", (0.71, 0.12, 0.066, 0.094, 1900, 0.12, 0.0), 0),
        ("blob", (0.37, 0.18, 0.054, 0.050, 820, 0.18, 0.0), 1),
        ("blob", (0.34, 0.11, 0.042, 0.040, 520, -0.18, 0.0), 9),
        ("blob", (0.35, 0.05, 0.036, 0.026, 360, 0.12, 0.0), 16),
        ("banana", (0.04, 0.30, 0.09, 0.42, -0.008, 0.008, 175), 3),
        ("blob", (0.04, 0.28, 0.014, 0.016, 85, 0.0, 0.0), 4),
        ("banana", (0.41, 0.87, 0.44, 0.94, 0.012, 0.006, 95), 2),
        ("banana", (0.32, 0.94, 0.42, 0.92, -0.008, 0.005, 80), 8),
        ("blob", (0.27, 0.56, 0.012, 0.010, 42, 0.0, 0.0), 6),
    ]
    return _assemble(rng, specs, pool, cmap, recolor, "y")


def _build_panel_d(rng, pool, cmap, recolor):
    """Bottom-right: sweeping C-arc with dense dark-pine lower basin & rose-blue crown (主模态簇群 D)"""
    specs = [
        ("blob", (0.64, 0.82, 0.112, 0.078, 2400, -0.08, 0.0), 2),
        ("blob", (0.58, 0.67, 0.128, 0.158, 4100, 0.14, 0.0), 9),
        ("blob", (0.50, 0.76, 0.082, 0.096, 1700, -0.1, 0.0), 9),
        ("blob", (0.75, 0.61, 0.108, 0.132, 3100, -0.22, 0.0), 4),
        ("blob", (0.81, 0.45, 0.084, 0.074, 1600, 0.15, 0.0), 15),
        ("blob", (0.41, 0.55, 0.088, 0.056, 1480, 0.25, 0.0), 16),
        ("banana", (0.20, 0.62, 0.35, 0.57, 0.015, 0.013, 440), 5),
        ("blob", (0.14, 0.55, 0.092, 0.068, 1800, 0.20, 0.0), 7),
        ("blob", (0.48, 0.29, 0.205, 0.158, 6000, 0.06, 0.0), 17),
        ("blob", (0.48, 0.31, 0.175, 0.135, 2200, -0.08, 0.0), 3),
        ("blob", (0.64, 0.36, 0.105, 0.078, 1600, 0.20, 0.0), 10),
        ("blob", (0.52, 0.17, 0.128, 0.064, 1450, 0.04, 0.0), 21),
        ("blob", (0.37, 0.26, 0.096, 0.078, 1300, -0.14, 0.0), 4),
        ("blob", (0.57, 0.26, 0.120, 0.080, 1750, 0.12, 0.0), 19),
    ]
    return _assemble(rng, specs, pool, cmap, recolor, "y")


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00107.png")
    rng = np.random.default_rng(2026)

    dots, pool, cmap, recolor = _resolve_colors_and_cmap()

    # Exact aspect ratio of lib1_05421_m06.png: 650 x 748 => ar = 0.869
    fig = plt.figure(figsize=(6.5, 7.48), dpi=240, facecolor="#FFFFFF")

    panel_specs = [
        ("主模态簇群 A", [0.03, 0.51, 0.455, 0.395], _build_panel_a),
        ("主模态簇群 B", [0.515, 0.51, 0.455, 0.395], _build_panel_b),
        ("主模态簇群 C", [0.03, 0.035, 0.455, 0.395], _build_panel_c),
        ("主模态簇群 D", [0.515, 0.035, 0.455, 0.395], _build_panel_d),
    ]

    for idx, (title, rect, builder) in enumerate(panel_specs):
        ax = fig.add_axes(rect, facecolor="#FFFFFF")
        x, y, colors = builder(rng, pool, cmap, recolor)
        ax.scatter(x, y, c=colors, s=2.6, linewidths=0, alpha=0.95, rasterized=False)
        ax.set_xlim(0.0, 1.0)
        ax.set_ylim(0.0, 1.0)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)

        cx = rect[0] + rect[2] * 0.5
        ty = rect[1] + rect[3] + 0.038
        dot_color = dots[idx % len(dots)]
        fig.text(
            cx - 0.130, ty, "●",
            fontsize=18, color=dot_color,
            ha="center", va="center", fontweight="bold",
        )
        fig.text(
            cx + 0.024, ty, title,
            fontsize=15.0, color="#1F2429",
            ha="center", va="center", fontweight="normal",
        )

    # Minimalist UMAP coordinate axes triad in lower-left corner
    ax_ind = fig.add_axes([0.032, 0.012, 0.115, 0.058], facecolor="none")
    ax_ind.annotate("", xy=(0.82, 0.16), xytext=(0.08, 0.16),
                    arrowprops=dict(arrowstyle="->", color="#4A5568", lw=1.0))
    ax_ind.annotate("", xy=(0.08, 0.86), xytext=(0.08, 0.16),
                    arrowprops=dict(arrowstyle="->", color="#4A5568", lw=1.0))
    ax_ind.text(0.46, 0.01, "UMAP1", fontsize=6.4, color="#4A5568", ha="center", va="top")
    ax_ind.text(0.01, 0.52, "UMAP2", fontsize=6.4, color="#4A5568", ha="right", va="center", rotation=90)
    ax_ind.set_xlim(0, 1)
    ax_ind.set_ylim(0, 1)
    ax_ind.axis("off")

    fig.savefig(out_path, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
