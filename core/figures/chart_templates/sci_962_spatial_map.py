# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, BoundaryNorm
from matplotlib.patches import PathPatch, Polygon
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.ndimage import gaussian_filter

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# 1. Color palette resolution (exact 9-bin discrete scale + recolor hooks)
# ---------------------------------------------------------------------------
_DEFAULT_BIN_COLORS = [
    "#3B0F5A",  # 0
    "#462C7A",  # 15–30
    "#3B518A",  # 30–50
    "#2C718E",  # 50–100
    "#21908C",  # 100–150
    "#2AB07F",  # 150–200
    "#5DC863",  # 200–300
    "#B5DE2B",  # 300–500
    "#FDE725",  # >500
]

_BIN_LABELS = ["0", "15–30", "30–50", "50–100", "100–150", "150–200", "200–300", "300–500", ">500"]
_BIN_EDGES = np.array([0.0, 15.0, 30.0, 50.0, 100.0, 150.0, 200.0, 300.0, 500.0, 750.0])


def _resolve_bin_colors() -> list[str]:
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        return [matplotlib.colors.to_hex(cm(v)) for v in np.linspace(0.04, 0.96, 9)]
    if os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip():
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            cm = LinearSegmentedColormap.from_list("nma_custom", pal[: min(len(pal), 9)])
            return [matplotlib.colors.to_hex(cm(v)) for v in np.linspace(0.0, 1.0, 9)]
    return list(_DEFAULT_BIN_COLORS)


# ---------------------------------------------------------------------------
# 2. Corridor geometry (normalized [0, 1] x [0, 1], y up, AR_box = 0.555)
# ---------------------------------------------------------------------------
_OUTER_POLY = np.array([
    (0.086, 0.992), (0.138, 0.982), (0.138, 0.966), (0.163, 0.938), (0.163, 0.927),
    (0.138, 0.911), (0.257, 0.811), (0.253, 0.801), (0.278, 0.792), (0.274, 0.767),
    (0.344, 0.676), (0.344, 0.658), (0.368, 0.653), (0.364, 0.628), (0.393, 0.614),
    (0.442, 0.568), (0.426, 0.555), (0.442, 0.523), (0.516, 0.484), (0.553, 0.457),
    (0.582, 0.420), (0.628, 0.390), (0.658, 0.380), (0.667, 0.369), (0.700, 0.369),
    (0.728, 0.346), (0.749, 0.355), (0.751, 0.336), (0.790, 0.328), (0.821, 0.304),
    (0.817, 0.297), (0.848, 0.289), (0.879, 0.267), (0.866, 0.240), (0.895, 0.221),
    (0.903, 0.194), (0.895, 0.187), (0.903, 0.176), (0.895, 0.119), (0.951, 0.086),
    (0.986, 0.078), (0.936, 0.053), (0.969, 0.032), (0.918, 0.013), (0.897, 0.008),
    (0.856, 0.019), (0.840, 0.013), (0.807, 0.013), (0.778, 0.029), (0.765, 0.026),
    (0.767, 0.034), (0.681, 0.080), (0.689, 0.084), (0.681, 0.094), (0.591, 0.137),
    (0.599, 0.180), (0.516, 0.228), (0.558, 0.240), (0.494, 0.284), (0.455, 0.292),
    (0.459, 0.304), (0.440, 0.321), (0.426, 0.315), (0.428, 0.305), (0.409, 0.311),
    (0.405, 0.329), (0.434, 0.342), (0.403, 0.350), (0.397, 0.361), (0.364, 0.374),
    (0.368, 0.393), (0.352, 0.404), (0.356, 0.416), (0.340, 0.425), (0.340, 0.441),
    (0.253, 0.484), (0.198, 0.531), (0.177, 0.533), (0.169, 0.519), (0.132, 0.517),
    (0.109, 0.539), (0.117, 0.559), (0.105, 0.580), (0.119, 0.592), (0.146, 0.598),
    (0.146, 0.610), (0.130, 0.646), (0.084, 0.696), (0.084, 0.792), (0.047, 0.822),
    (0.031, 0.854), (0.039, 0.884), (0.031, 0.904), (0.014, 0.913), (0.014, 0.934),
    (0.035, 0.945), (0.031, 0.963), (0.049, 0.962), (0.086, 0.992),
], dtype=np.float64)

# Internal sub-basin dividing lines
_SUB_BASIN_LINES = [
    # Northern sub-basin divide
    np.array([(0.084, 0.788), (0.125, 0.782), (0.175, 0.774), (0.220, 0.768), (0.274, 0.766)]),
    # Upper-central sub-basin divide
    np.array([(0.128, 0.646), (0.175, 0.640), (0.228, 0.630), (0.295, 0.625), (0.365, 0.626)]),
    # Delta / estuary divide
    np.array([(0.146, 0.598), (0.195, 0.592), (0.265, 0.578), (0.350, 0.568), (0.428, 0.556)]),
    # Mid-valley divide
    np.array([(0.198, 0.531), (0.252, 0.518), (0.335, 0.495), (0.415, 0.478), (0.518, 0.483)]),
    # Central-south divide
    np.array([(0.340, 0.425), (0.405, 0.412), (0.485, 0.402), (0.562, 0.408), (0.628, 0.390)]),
    # Southern core divide
    np.array([(0.494, 0.284), (0.560, 0.268), (0.655, 0.254), (0.760, 0.246), (0.870, 0.244)]),
    # Far-south basin divide
    np.array([(0.599, 0.176), (0.678, 0.156), (0.768, 0.138), (0.848, 0.125), (0.896, 0.119)]),
]

# Delicate outer bay/foothill reference contour (echoes EPSG:3310 boundary line)
_BAY_ARC = np.array([
    (0.084, 0.696), (0.068, 0.676), (0.056, 0.652), (0.066, 0.626), (0.092, 0.608), (0.118, 0.592),
])
_EAST_ARC = np.array([
    (0.442, 0.568), (0.464, 0.554), (0.478, 0.532), (0.468, 0.506),
])


# ---------------------------------------------------------------------------
# 3. Synthetic high-resolution spatial nitrogen load field (deterministic)
# ---------------------------------------------------------------------------
def _build_base_field(nx: int = 200, ny: int = 360, seed: int = 42):
    rng = np.random.default_rng(seed)
    xs = np.linspace(0.0, 1.0, nx)
    ys = np.linspace(0.0, 1.0, ny)
    XX, YY = np.meshgrid(xs, ys)

    # Polygon mask
    poly_path = MplPath(_OUTER_POLY)
    pts = np.column_stack([XX.ravel(), YY.ravel()])
    mask = poly_path.contains_points(pts).reshape(ny, nx)

    def _gauss(cx, cy, sx, sy, amp, theta=0.0):
        dx = XX - cx
        dy = YY - cy
        ct, st = np.cos(theta), np.sin(theta)
        rx = ct * dx + st * dy
        ry = -st * dx + ct * dy
        return amp * np.exp(-0.5 * ((rx / sx) ** 2 + (ry / sy) ** 2))

    # Sparse regional envelope: most of corridor stays deep purple/indigo (0–50),
    # with concentrated high-load patches in the central-south core & delta ring
    env = (
        0.04
        + _gauss(0.11, 0.87, 0.055, 0.085, 0.14, 0.35)
        + _gauss(0.16, 0.72, 0.065, 0.085, 0.22, 0.40)
        + _gauss(0.23, 0.58, 0.085, 0.075, 0.28, 0.45)
        + _gauss(0.35, 0.47, 0.090, 0.075, 0.24, 0.48)
        + _gauss(0.55, 0.30, 0.080, 0.065, 0.44, 0.50)
        + _gauss(0.67, 0.21, 0.088, 0.062, 0.54, 0.52)
        + _gauss(0.75, 0.12, 0.068, 0.050, 0.30, 0.48)
        + _gauss(0.83, 0.05, 0.050, 0.032, 0.26, 0.30)
    )

    # Sharp sub-cluster peaks matching the dense parcel pockets in the source figure
    sub_cores = [
        (0.61, 0.27, 0.022, 0.020, 0.36),
        (0.68, 0.22, 0.025, 0.020, 0.42),
        (0.53, 0.32, 0.020, 0.018, 0.26),
        (0.73, 0.15, 0.020, 0.017, 0.32),
        (0.46, 0.37, 0.020, 0.017, 0.22),
        (0.27, 0.54, 0.019, 0.018, 0.24),
        (0.18, 0.67, 0.018, 0.016, 0.18),
        (0.78, 0.05, 0.019, 0.015, 0.30),
    ]
    for cx, cy, sx, sy, amp in sub_cores:
        env += _gauss(cx, cy, sx, sy, amp)

    # Crisp multi-scale speckled/cellular agricultural parcel texture
    n_coarse = gaussian_filter(rng.standard_normal((ny, nx)), sigma=5.5)
    n_med = gaussian_filter(rng.standard_normal((ny, nx)), sigma=1.8)
    n_fine = gaussian_filter(rng.standard_normal((ny, nx)), sigma=0.75)
    n_pix = rng.standard_normal((ny, nx))

    def _norm(arr):
        s = arr.std()
        return arr / s if s > 0 else arr

    tex = 0.20 * _norm(n_coarse) + 0.34 * _norm(n_med) + 0.30 * _norm(n_fine) + 0.16 * _norm(n_pix)

    # Parcel block mosaic (4x4 cell blocks, higher variance for mottled dark-purple + bright-dot look)
    bh, bw = ny // 4, nx // 4
    blocks = rng.gamma(shape=1.35, scale=0.72, size=(bh, bw))
    blocks_up = np.repeat(np.repeat(blocks, 4, axis=0), 4, axis=1)

    # Fine 2x2 sub-parcel mask so teal/purple interleave tightly
    bh2, bw2 = ny // 2, nx // 2
    sub_blk = rng.uniform(0.35, 1.55, size=(bh2, bw2))
    sub_blk_up = np.repeat(np.repeat(sub_blk, 2, axis=0), 2, axis=1)

    # Background potential load: sharp power curve pushes most area into 0–30–50 purple/indigo
    bg_raw = np.clip((env + 0.16 * tex) * blocks_up * (0.55 + 0.45 * sub_blk_up), 0.0, None)
    bg_load = (bg_raw ** 2.15) * 145.0

    # Concentrated source-term clusters (bright teal/green/yellow dots in Full, fading in Half/No)
    raw_pts = rng.random((ny, nx))
    src_seeds = (raw_pts > 0.978).astype(float) * rng.uniform(0.6, 1.8, size=(ny, nx))
    src_blobs = gaussian_filter(src_seeds, sigma=1.1)
    src_blobs = src_blobs / (src_blobs.max() + 1e-9)

    src_env = (
        _gauss(0.64, 0.24, 0.105, 0.085, 1.00, 0.50)
        + _gauss(0.75, 0.13, 0.075, 0.058, 0.65, 0.48)
        + _gauss(0.45, 0.38, 0.085, 0.068, 0.42, 0.45)
        + _gauss(0.24, 0.58, 0.070, 0.060, 0.34, 0.42)
        + _gauss(0.15, 0.77, 0.055, 0.070, 0.22, 0.35)
    )
    source_field = (0.12 + 2.85 * src_blobs) * np.clip(src_env, 0.0, 1.25)

    # Sparse tiny bright isolated hotspot speckles (matches yellow pinpoint clusters in source)
    dot_mask = rng.random((ny, nx)) > 0.991
    speckle = dot_mask.astype(float) * rng.uniform(180.0, 560.0, size=(ny, nx))
    speckle *= np.clip(src_env * 1.45, 0.06, 1.0)
    bg_load += 0.42 * speckle

    return mask, bg_load, source_field


def _compute_panel_grid(bg_load: np.ndarray, source_field: np.ndarray,
                        scen_scale: float, src_scale: float, bg_gamma: float,
                        col_idx: int, seed_offset: int) -> np.ndarray:
    rng = np.random.default_rng(1000 + seed_offset * 17 + col_idx * 5)
    # Column factor: Full (0) -> Half (1) -> No (2)
    col_bg_factor = [1.00, 0.80, 0.62][col_idx]
    col_src_factor = [1.00, 0.52, 0.10][col_idx]

    val = bg_load * scen_scale * col_bg_factor
    # Gentle nonlinear contrast keeping low areas deep purple while hotspots pop
    val = np.where(val > 0, (val / 100.0) ** bg_gamma * 100.0, 0.0)
    val += source_field * src_scale * col_src_factor * 310.0

    # Mild parcel-level variability
    jitter = rng.normal(1.0, 0.12, size=val.shape)
    val = np.clip(val * jitter, 0.0, 740.0)
    return val


# ---------------------------------------------------------------------------
# 4. Panel definitions (a–h, desensitized Chinese labels)
# ---------------------------------------------------------------------------
_PANELS = [
    # (row, col, letter, subtitle, scen_scale, src_scale, bg_gamma)
    (0, 0, "a", "最大–最小\n无样本校正", 1.12, 1.18, 1.05),
    (0, 1, "b", "最大–最小\n含样本校正", 1.00, 1.05, 1.07),
    (0, 2, "c", "最大–最大\n无样本校正", 0.72, 0.80, 1.14),
    (1, 0, "d", "最大–最大\n含样本校正", 0.56, 0.62, 1.18),
    (1, 1, "e", "最小–最小\n无样本校正", 0.76, 0.86, 1.13),
    (1, 2, "f", "最小–最小\n含样本校正", 0.64, 0.70, 1.16),
    (2, 0, "g", "最小–最大\n无样本校正", 0.30, 0.36, 1.28),
    (2, 1, "h", "最小–最大\n含样本校正", 0.24, 0.28, 1.32),
]


def _draw_strip(ax, field: np.ndarray, mask: np.ndarray, cmap, norm):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("auto")
    ax.axis("off")
    ax.patch.set_alpha(0.0)

    # Mask exterior to NaN so transparent
    disp = np.where(mask, field, np.nan)
    im = ax.imshow(
        disp,
        origin="lower",
        extent=[0.0, 1.0, 0.0, 1.0],
        cmap=cmap,
        norm=norm,
        interpolation="nearest",
        aspect="auto",
        zorder=2,
    )
    # Clip image precisely to the vector polygon for razor-sharp coastline
    patch = Polygon(_OUTER_POLY, closed=True, facecolor="none", edgecolor="#111111",
                    linewidth=0.45, joinstyle="round", zorder=4)
    ax.add_patch(patch)
    im.set_clip_path(patch)

    # Crisp internal sub-basin divider lines
    for line in _SUB_BASIN_LINES:
        ax.plot(line[:, 0], line[:, 1], color="#0B0B0B", linewidth=0.48,
                solid_capstyle="round", zorder=5)

    # Delicate coastal/foothill contour accents
    ax.plot(_BAY_ARC[:, 0], _BAY_ARC[:, 1], color="#1A1A1A", linewidth=0.42, zorder=3)
    ax.plot(_EAST_ARC[:, 0], _EAST_ARC[:, 1], color="#1A1A1A", linewidth=0.40, zorder=3)


def _draw_colorbar(fig, bin_colors: list[str]):
    # Matches source position: x=(0.872, 0.889), y=(0.385, 0.753)
    cb_ax = fig.add_axes([0.858, 0.390, 0.0185, 0.362])
    cb_ax.set_xlim(0.0, 1.0)
    cb_ax.set_ylim(0.0, 9.0)
    cb_ax.axis("off")

    for i, color in enumerate(bin_colors):
        rect = matplotlib.patches.Rectangle(
            (0.0, float(i)), 1.0, 1.0,
            facecolor=color, edgecolor="#222222", linewidth=0.55, zorder=2
        )
        cb_ax.add_patch(rect)

    # Outer border frame
    frame = matplotlib.patches.Rectangle(
        (0.0, 0.0), 1.0, 9.0,
        facecolor="none", edgecolor="#111111", linewidth=0.75, zorder=4
    )
    cb_ax.add_patch(frame)

    # Right-aligned discrete bin labels (no protruding tick marks)
    for i, lbl in enumerate(_BIN_LABELS):
        cb_ax.text(
            1.38, i + 0.5, lbl,
            va="center", ha="left", fontsize=9.8, color="#111111"
        )

    # Vertical colorbar title
    fig.text(
        0.962, 0.571,
        "氮盈余（潜在浅层\n氮负荷，kgN ha$^{-1}$ yr$^{-1}$）",
        rotation=90, va="center", ha="center",
        fontsize=10.6, color="#111111", linespacing=1.32,
    )


def _draw_legend_panel(fig):
    # Bottom-right slot (under panel f)
    leg_ax = fig.add_axes([0.605, 0.008, 0.380, 0.280])
    leg_ax.set_xlim(0.0, 1.0)
    leg_ax.set_ylim(0.0, 1.0)
    leg_ax.axis("off")
    leg_ax.patch.set_alpha(0.0)

    cx = 0.50

    # North arrow ("北" + sleek split black/white sharp arrowhead)
    leg_ax.text(cx, 0.880, "北", ha="center", va="center", fontsize=11.5, color="#111111")
    top = (cx, 0.822)
    left = (cx - 0.026, 0.682)
    right = (cx + 0.026, 0.682)
    notch = (cx, 0.718)
    leg_ax.add_patch(Polygon([top, left, notch], closed=True,
                             facecolor="#111111", edgecolor="#111111", linewidth=0.75, zorder=3))
    leg_ax.add_patch(Polygon([top, notch, right], closed=True,
                             facecolor="#FFFFFF", edgecolor="#111111", linewidth=0.75, zorder=3))

    # Projection & scale text
    leg_ax.text(cx, 0.495, "投影代码：EPSG:3310", ha="center", va="center",
                fontsize=10.8, color="#111111")
    leg_ax.text(cx, 0.335, "比例尺：1.2 × 10$^6$", ha="center", va="center",
                fontsize=10.8, color="#111111")

    # Horizontal gradient arrow
    leg_ax.annotate(
        "",
        xy=(0.865, 0.160), xytext=(0.135, 0.160),
        arrowprops=dict(arrowstyle="-|>,head_width=0.30,head_length=0.58",
                        color="#111111", lw=1.45, shrinkA=0, shrinkB=0),
        zorder=3,
    )

    # Three source-term labels
    leg_ax.text(0.165, 0.068, "全量源项", ha="center", va="center", fontsize=10.5, color="#111111")
    leg_ax.text(0.500, 0.068, "半量源项", ha="center", va="center", fontsize=10.5, color="#111111")
    leg_ax.text(0.835, 0.068, "零源项",   ha="center", va="center", fontsize=10.5, color="#111111")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Exact aspect ratio matching source image (1822 x 1516, AR = 1.2018)
    fig_w = 10.0
    fig_h = 10.0 / (1822.0 / 1516.0)
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Full-canvas anchor axes to lock exact AR under bbox_inches="tight"
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    bg_ax.set_xlim(0.0, 1.0)
    bg_ax.set_ylim(0.0, 1.0)
    bg_ax.axis("off")
    bg_ax.patch.set_facecolor("#FFFFFF")
    bg_ax.plot([0.002, 0.998], [0.002, 0.998], linestyle="none",
               marker=".", markersize=0.5, color="#FFFFFF", alpha=0.02)

    bin_colors = _resolve_bin_colors()
    cmap = LinearSegmentedColormap.from_list("nma_discrete_bins", bin_colors, N=9)
    norm = BoundaryNorm(_BIN_EDGES, ncolors=9, clip=True)

    # Generate high-resolution corridor raster field once
    mask, bg_load, source_field = _build_base_field(nx=200, ny=360, seed=202504)

    # Layout constants scaled gently to preserve small outer margins
    strip_w = 0.129
    strip_h = 0.282
    strip_dx = 0.059
    row_y0 = [0.684, 0.345, 0.008]
    col_x0 = [0.012, 0.308, 0.604]

    for p_idx, (r, c, letter, subtitle, scen_scale, src_scale, bg_gamma) in enumerate(_PANELS):
        px0 = col_x0[c]
        py0 = row_y0[r]

        # Panel letter (bold lowercase)
        fig.text(
            px0 - 0.002, py0 + strip_h + 0.004, letter,
            fontsize=15.0, fontweight="bold", ha="left", va="bottom", color="#111111"
        )

        # Scenario subtitle in upper-right empty space of the panel
        fig.text(
            px0 + 0.214, py0 + strip_h - 0.018, subtitle,
            fontsize=10.6, ha="center", va="top", color="#111111", linespacing=1.28
        )

        # Draw 3 shifted corridor strips (Full -> Half -> No)
        for s_col in range(3):
            sx0 = px0 + s_col * strip_dx
            ax = fig.add_axes([sx0, py0, strip_w, strip_h])
            grid = _compute_panel_grid(
                bg_load, source_field, scen_scale, src_scale, bg_gamma, s_col, p_idx
            )
            _draw_strip(ax, grid, mask, cmap, norm)

    _draw_colorbar(fig, bin_colors)
    _draw_legend_panel(fig)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
