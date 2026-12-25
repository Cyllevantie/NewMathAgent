"""1:1 replicated template d00113 (Nat Geosci · data track).

区域地形高程与水深二维空间连续场分布图
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LightSource, LinearSegmentedColormap
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

# Global typography & mathtext setup
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Exact colors sampled from lib1_12049_p02.png
_ORIG_TOPO_STOPS = [
    (0.00, "#022C89"),  # 深海裂谷底部深钴蓝
    (0.16, "#10439E"),  # 深海蓝
    (0.28, "#297AB4"),  # 裂谷中层海蓝
    (0.39, "#4CA2CC"),  # 裂谷外台阶亮青蓝
    (0.47, "#A6E5D4"),  # 远场平缓区与断崖过渡浅青绿
    (0.55, "#B7E7C8"),  # 浅薄荷绿
    (0.65, "#D0DD92"),  # 嫩黄绿
    (0.76, "#CEBF60"),  # 暖黄橄榄
    (0.88, "#B88B31"),  # 琥珀褐
    (1.00, "#9A671C"),  # 脊峰深琥珀棕
]


def _resolve_colormap() -> mcolors.Colormap:
    cmap_env = str(os.environ.get("NMA_FIG_CMAP") or "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            return LinearSegmentedColormap.from_list("nma_dynamic_topo", pal, N=512)
    return LinearSegmentedColormap.from_list("orig_natgeo_topo", _ORIG_TOPO_STOPS, N=512)


def _fbm_2d(
    nx: int,
    ny: int,
    rng: np.random.Generator,
    sigmas: tuple[tuple[float, float], ...],
    weights: tuple[float, ...],
) -> np.ndarray:
    """Anisotropic multi-scale smooth noise field (pure numpy/scipy)."""
    field = np.zeros((ny, nx), dtype=np.float64)
    w_sum = 0.0
    for (sy, sx), w in zip(sigmas, weights):
        raw = rng.standard_normal((ny, nx))
        sm = gaussian_filter(raw, sigma=(sy, sx), mode="reflect")
        std = float(np.std(sm))
        if std > 1e-8:
            sm /= std
        field += w * sm
        w_sum += w
    return field / max(w_sum, 1e-8)


def _build_topography(nx: int = 960, ny: int = 460) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Synthesize a smooth, crisp Nat Geosci oceanic rift-valley topography field."""
    rng = np.random.default_rng(20250321)
    x = np.linspace(-400.0, 400.0, nx)
    y = np.linspace(-260.0, 260.0, ny)
    X, Y = np.meshgrid(x, y)

    # Nearly vertical rift axis with subtle graceful curve matching lib1_12049_p02.png
    axis_shift = 6.0 * (Y / 260.0) - 9.0 * np.sin(Y / 150.0 + 0.45)

    # Ridge-parallel geological lineations (strongly elongated along Y, zero blotchy clouds)
    fabric_coarse = _fbm_2d(
        nx, ny, rng,
        sigmas=((42.0, 8.5), (22.0, 4.5)),
        weights=(0.65, 0.35),
    )
    fabric_fine = _fbm_2d(
        nx, ny, rng,
        sigmas=((18.0, 2.6), (9.0, 1.5)),
        weights=(0.60, 0.40),
    )

    # Crisp en-echelon sawtooth overlapping ridge segments along Y
    def _en_echelon_offset(yy: np.ndarray, centers: list[float], amps: list[float], width: float = 28.0) -> np.ndarray:
        out = np.zeros_like(yy)
        for yc, amp in zip(centers, amps):
            # Sharp downward-facing step tip with smooth back-tail
            rise = 0.5 * (1.0 + np.tanh((yy - yc) / 7.5))
            tail = np.exp(-0.5 * ((yy - yc - width * 0.55) / width) ** 2)
            out += amp * rise * tail
        return out

    Xr = X - axis_shift
    # Sharp jagged offsets on the inner wall (smaller magnitude outside so amber shoulders stay continuous!)
    left_inner_warp = _en_echelon_offset(Y, [-182.0, -96.0, -14.0, 74.0, 168.0], [-14.0, -18.0, -11.0, 9.0, 12.0], 26.0)
    right_inner_warp = _en_echelon_offset(Y, [-162.0, -76.0, 12.0, 102.0, 178.0], [8.0, -9.0, -16.0, 15.0, 10.0], 25.0)

    # Smooth outer shoulder position (continuous vertical amber ridge belts)
    edge_outer_l = -68.0 + 4.5 * fabric_coarse + 0.25 * left_inner_warp
    edge_outer_r = 66.0 + 4.5 * fabric_coarse + 0.25 * right_inner_warp
    s_edge = np.where(Xr < 0.0, -(Xr - edge_outer_l), Xr - edge_outer_r)

    # Inner rift wall edge (sharper en-echelon fault scarps)
    edge_inner_l = -58.0 + left_inner_warp + 4.0 * fabric_coarse
    edge_inner_r = 58.0 + right_inner_warp + 4.0 * fabric_coarse
    s_inner = np.where(Xr < 0.0, -(Xr - edge_inner_l), Xr - edge_inner_r)

    d_abs = np.abs(Xr)

    # Sharp steep scarp separating amber crest from deep blue valley
    outer_slope = 1.0 / (1.0 + np.exp(-s_inner / 4.2))
    bench_mask = 1.0 - outer_slope

    # Smooth continuous raised rift shoulders (deep ochre-brown crest -> olive-gold -> yellow-green -> mint-aqua)
    shoulder_rise = np.exp(-((np.maximum(s_edge - 8.0, 0.0)) / 82.0) ** 1.55)
    crest_ridge = np.exp(-((np.maximum(s_edge - 4.0, 0.0)) / 28.0) ** 2)
    flank_scale = np.where(Xr < 0.0, 2.75, 2.95)
    z_flanks = (
        -1.36
        + flank_scale * (0.58 * shoulder_rise + 0.50 * crest_ridge)
        - 0.14 * np.clip((d_abs - 185.0) / 215.0, 0.0, 1.0)
    )

    # Prominent two-level rift valley matching original:
    # Wide sky-blue / cyan-blue outer bench + crisp narrow deep cobalt axial trough
    trough_center = 10.0 - 6.0 * np.sin(Y / 130.0) + 4.5 * fabric_coarse
    axial_half = np.where(Xr < trough_center, 34.0, 28.0) + 5.0 * fabric_coarse
    axial_mask = 1.0 / (1.0 + np.exp((np.abs(Xr - trough_center) - axial_half) / 4.8))

    z_valley_bench = -2.28 - 0.32 * fabric_coarse + 0.12 * fabric_fine
    z_axial_trough = -3.98 - 0.45 * np.exp(-((Xr - trough_center) / 17.0) ** 2) - 0.20 * fabric_coarse

    # Crisp diagonal relay ramps / glowing mint-cyan fault tongues protruding into the valley
    ramps = np.zeros_like(X)
    ramp_specs = [
        # (xc, yc, wx, wy, ang, amp)
        (-46.0, -108.0, 19.0, 58.0, -0.18, 1.05),   # bright cyan-blue bench lower-left
        (-52.0, 28.0, 13.0, 38.0, -0.25, 2.25),     # crisp mint-cyan ridge tongue mid-left
        (-58.0, -185.0, 11.0, 34.0, -0.16, 2.10),   # lower-left mint scarp
        (52.0, 18.0, 16.0, 44.0, 0.22, 2.85),       # iconic amber-mint relay ramp mid-right
        (46.0, 152.0, 11.0, 42.0, 0.18, 1.50),      # upper-right mint edge
        (-34.0, 192.0, 15.0, 48.0, -0.14, 1.15),    # upper-left sky-blue bench
    ]
    for (xc, yc, wx, wy, ang, amp) in ramp_specs:
        dx = Xr - xc
        dy = Y - yc
        u = dx * np.cos(ang) + dy * np.sin(ang)
        v = -dx * np.sin(ang) + dy * np.cos(ang)
        lobe = np.exp(-0.5 * ((u / wx) ** 4 + (v / wy) ** 2))
        ramps += amp * lobe * (0.85 + 0.15 * fabric_coarse)

    z = (
        z_flanks * outer_slope
        + (z_valley_bench * (1.0 - axial_mask) + z_axial_trough * axial_mask) * bench_mask
        + ramps * bench_mask * 0.96
    )

    # Subtle vertical ridge-parallel abyssal hill striations (matching the Nat Geosci fabric!)
    plain_att = np.exp(-(d_abs / 230.0) ** 2)
    z += (
        0.13 * np.sin(0.11 * s_edge + 1.4 * fabric_coarse) * outer_slope * (0.30 + 0.70 * plain_att)
        + 0.10 * fabric_coarse * (0.28 + 0.72 * plain_att)
        + 0.045 * fabric_fine * (0.30 + 0.70 * plain_att)
        + 0.16 * np.sin(0.24 * (Xr - 0.08 * Y) + 1.3 * fabric_coarse) * bench_mask * (0.45 + 0.55 * axial_mask)
    )

    # Crisp yet silky finish
    z = gaussian_filter(z, sigma=(0.95, 0.75))
    return X, Y, z


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00113.png")
    cmap = _resolve_colormap()

    X, Y, Z = _build_topography()
    vmin, vmax = -4.4, 2.0
    Z_disp = np.clip(Z, vmin, vmax)

    # Balanced soft hillshade so fault scarps pop delicately while flanks remain silky
    ls = LightSource(azdeg=308, altdeg=46)
    norm = mcolors.Normalize(vmin=vmin, vmax=vmax)
    rgb_shaded = ls.shade(Z_disp, cmap=cmap, norm=norm, blend_mode="soft", vert_exag=10.5)[..., :3]
    rgb_base = cmap(norm(Z_disp))[..., :3]
    rgb = np.clip(0.45 * rgb_base + 0.55 * rgb_shaded, 0.0, 1.0)

    # Aspect ratio calibrated to lib1_12049_p02.png (826x442 -> ar = 1.869)
    fig = plt.figure(figsize=(8.6, 4.56), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.115, 0.135, 0.745, 0.715])
    cax = fig.add_axes([0.878, 0.135, 0.022, 0.715])

    ax.imshow(
        rgb,
        origin="lower",
        extent=[float(X.min()), float(X.max()), float(Y.min()), float(Y.max())],
        aspect="auto",
        interpolation="bilinear",
    )

    # Crisp thin black frame on all 4 sides
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.95)
        sp.set_color("#111827")

    # Axis ticks pointing outward matching original
    ax.set_yticks([-200, 0, 200])
    ax.set_xticks([-300, -150, 0, 150, 300])
    ax.tick_params(axis="both", which="major", direction="out", length=5.0, width=0.9, labelsize=10.5, colors="#111827", pad=4.5)

    ax.set_ylabel("纵向距离 Y (km)", fontsize=11.5, color="#111827", labelpad=6)
    ax.set_xlabel("横向距离 X (km)", fontsize=10.8, color="#111827", labelpad=4)

    # Header matching bold panel tag 'd' + concise Chinese title
    fig.text(0.115, 0.905, "d", fontsize=17, fontweight="bold", color="#000000", ha="left", va="center")
    fig.text(0.152, 0.905, "区域地形高程与水深二维空间连续场分布图", fontsize=12.5, fontweight="bold", color="#111827", ha="left", va="center")

    # Corner annotations inside the map panel (matching 'G3' and '0.7 Myr')
    ax.text(0.968, 0.945, "工况 G3", transform=ax.transAxes, ha="right", va="top", fontsize=11.0, color="#111827")
    ax.text(0.968, 0.055, "t = 0.7 Myr", transform=ax.transAxes, ha="right", va="bottom", fontsize=11.0, color="#111827")

    # Minimal crisp scale bar in lower-left corner (100 km)
    sx0, sy0, slen = -368.0, -228.0, 100.0
    ax.plot([sx0, sx0 + slen], [sy0, sy0], color="#111827", linewidth=2.2, solid_capstyle="butt")
    ax.plot([sx0, sx0], [sy0 - 6.0, sy0 + 6.0], color="#111827", linewidth=1.2)
    ax.plot([sx0 + slen, sx0 + slen], [sy0 - 6.0, sy0 + 6.0], color="#111827", linewidth=1.2)
    ax.text(sx0 + slen * 0.5, sy0 + 11.0, "100 km", ha="center", va="bottom", fontsize=8.8, color="#111827")

    # Independent colorbar
    sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array([])
    cbar = fig.colorbar(sm, cax=cax, orientation="vertical")
    cbar.set_ticks([-4, -2, 0, 2])
    cbar.ax.tick_params(labelsize=9.5, length=3.5, width=0.8, colors="#111827")
    cbar.outline.set_linewidth(0.85)
    cbar.outline.set_edgecolor("#111827")
    cbar.set_label("高程 (km)", fontsize=10.2, color="#111827", labelpad=5)

    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
