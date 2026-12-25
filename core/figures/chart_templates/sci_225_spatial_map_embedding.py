"""1:1 replication of d00225 (Cancer Cell | 多群组 UMAP 降维密度图)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_hex, to_rgb

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _mix_hex(hex_a, hex_b, t):
    a = np.array(to_rgb(hex_a))
    b = np.array(to_rgb(hex_b))
    c = np.clip((1.0 - t) * a + t * b, 0.0, 1.0)
    return to_hex(c)


def _resolve_colors():
    """Return dict of cluster_key -> hex color honoring NMA theme env vars."""
    default_colors = {
        "mac": "#00A289",      # top-left emerald teal
        "neut": "#F08A7A",     # upper-left salmon/coral mixed
        "smc": "#F2B8D8",      # upper-right soft pink
        "mycaf": "#4BBDD8",    # upper-center cyan
        "icaf": "#68C2DC",     # mid-upper-right sky cyan
        "bcell": "#954895",    # mid-upper-left violet purple
        "tcell": "#A04795",    # left-center magenta purple
        "plasma": "#B7BCE0",   # center periwinkle lavender
        "ep": "#B6A086",       # right upper protrusion taupe
        "endo": "#D2748A",     # center dusty rose
        "kupffer": "#FB8071",  # left sweeping coral
        "hep2": "#366BB2",     # far-left outer steel blue
        "hep1": "#D9D9D9",     # large lower-left neutral gray
        "tu_yel": "#FDFE98",   # broad lower-right pale yellow
        "tu_brn": "#C6641D",   # upper right-arch amber brown
        "tu_pnk": "#F30481",   # far bottom-right vivid magenta
    }

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if not pal_env and not custom_env and not cmap_env:
        return default_colors

    order = [
        "mac", "hep2", "tu_brn", "kupffer", "bcell", "mycaf", "tu_pnk", "ep",
        "endo", "tu_yel", "icaf", "tcell", "neut", "smc", "plasma", "hep1",
    ]
    out = {}
    if pal_env or custom_env:
        base = list(get_palette("auto"))
        if len(base) < 4:
            base = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]
        n_base = len(base)
        for i, key in enumerate(order):
            c = base[i % n_base]
            if i >= n_base:
                # Subtle tint/shade shift so repeated palette colors stay distinguishable
                cycle = (i // n_base)
                c = _mix_hex(c, "#FFFFFF" if cycle % 2 == 1 else "#222222", 0.30)
            out[key] = c
        if cmap_env:
            # Blend secondary light lobes toward colormap so both palette & cmap are reflected
            cm = plt.get_cmap(cmap_env)
            out["hep1"] = to_hex(cm(0.86))
            out["tu_yel"] = to_hex(cm(0.68))
            out["tu_brn"] = to_hex(cm(0.35))
            out["tu_pnk"] = to_hex(cm(0.12))
        else:
            out["hep1"] = _mix_hex(base[1 % n_base], "#FFFFFF", 0.45)
        return out

    cm = plt.get_cmap(cmap_env)
    vals = np.linspace(0.06, 0.94, len(order))
    for v, key in zip(vals, order):
        out[key] = to_hex(cm(v))
    return out


def _sample_rotated_gaussian(rng, n, cx, cy, sx, sy, angle_deg):
    u = rng.normal(0.0, sx, size=n)
    v = rng.normal(0.0, sy, size=n)
    th = np.deg2rad(angle_deg)
    ca, sa = np.cos(th), np.sin(th)
    return cx + ca * u - sa * v, cy + sa * u + ca * v


def _sample_curve_band(rng, n, ctrl_pts, width_start, width_end, edge_skew=0.0, taper_ends=True):
    """Sample points densely along a smooth cubic curve with organic tapered ends."""
    t_ctrl = np.linspace(0.0, 1.0, len(ctrl_pts))
    px = np.array([p[0] for p in ctrl_pts])
    py = np.array([p[1] for p in ctrl_pts])
    t = rng.uniform(0.0, 1.0, size=n)
    deg = min(len(ctrl_pts) - 1, 3)
    cx_poly = np.polyfit(t_ctrl, px, deg)
    cy_poly = np.polyfit(t_ctrl, py, deg)
    xc = np.polyval(cx_poly, t)
    yc = np.polyval(cy_poly, t)
    dx = np.polyval(np.polyder(cx_poly), t)
    dy = np.polyval(np.polyder(cy_poly), t)
    norm = np.hypot(dx, dy) + 1e-8
    nx, ny = -dy / norm, dx / norm
    w = width_start + (width_end - width_start) * t
    if taper_ends:
        # Smooth organic rounded tapering at both ends (zero flat cut walls)
        end_env = np.sin(np.pi * np.clip(t, 0.0, 1.0)) ** 0.38
        w = w * (0.28 + 0.72 * end_env)
    # Use soft clipped normal/beta mix so silhouettes have natural crisp UMAP edges
    r = rng.normal(edge_skew, 0.44, size=n)
    r = np.tanh(r * 1.15) * 1.05 * w
    return xc + nx * r, yc + ny * r


def _build_manifold(seed=20250421):
    """Synthesize a dense, cohesive ~115,000-point UMAP-like manifold matching d00225."""
    rng = np.random.default_rng(seed)

    xs_all, ys_all, cs_all, prio_all = [], [], [], []

    def add(x, y, key, prio=1.0, keep_mask=None):
        if keep_mask is not None:
            x, y = x[keep_mask], y[keep_mask]
        xs_all.append(x)
        ys_all.append(y)
        cs_all.append(np.full(len(x), key, dtype=object))
        prio_all.append(np.full(len(x), prio, dtype=float))

    def smooth_trim(x, y, cx, cy, rx, ry, angle_deg=0.0, power=2.6):
        th = np.deg2rad(angle_deg)
        ca, sa = np.cos(th), np.sin(th)
        dx, dy = x - cx, y - cy
        u = (ca * dx + sa * dy) / rx
        v = (-sa * dx + ca * dy) / ry
        return (np.abs(u) ** power + np.abs(v) ** power) <= 1.0

    # 1. Hepatocyte1 (large smooth solid light-gray teardrop curving down-left)
    hx, hy = _sample_curve_band(
        rng, 28000,
        [(0.235, 0.145), (0.290, 0.255), (0.345, 0.380), (0.395, 0.495)],
        width_start=0.090, width_end=0.145, taper_ends=True,
    )
    add(hx, hy, "hep1", prio=0.08, keep_mask=smooth_trim(hx, hy, 0.312, 0.320, 0.142, 0.205, -24, power=2.4))
    hx2, hy2 = _sample_rotated_gaussian(rng, 16000, 0.290, 0.265, 0.068, 0.088, -28)
    add(hx2, hy2, "hep1", prio=0.08, keep_mask=smooth_trim(hx2, hy2, 0.295, 0.270, 0.125, 0.155, -26, power=2.2))
    hx3, hy3 = _sample_rotated_gaussian(rng, 9000, 0.365, 0.390, 0.048, 0.072, -18)
    add(hx3, hy3, "hep1", prio=0.10, keep_mask=smooth_trim(hx3, hy3, 0.360, 0.390, 0.092, 0.125, -18, power=2.2))
    # Sparse gray specks trailing into center neck
    hx4, hy4 = _sample_rotated_gaussian(rng, 1600, 0.405, 0.500, 0.055, 0.058, -10)
    add(hx4, hy4, "hep1", prio=0.35)

    # 2. Hepatocyte2 (steel-blue crescent hugging far-left outer wing smoothly)
    bx, by = _sample_curve_band(
        rng, 14500,
        [(0.168, 0.270), (0.162, 0.425), (0.195, 0.555), (0.252, 0.675)],
        width_start=0.026, width_end=0.024, taper_ends=True,
    )
    add(bx, by, "hep2", prio=0.20)
    bx2, by2 = _sample_rotated_gaussian(rng, 4500, 0.168, 0.460, 0.019, 0.072, -8)
    add(bx2, by2, "hep2", prio=0.20, keep_mask=smooth_trim(bx2, by2, 0.172, 0.460, 0.040, 0.130, -8))

    # 3. Kupffer (salmon-coral sweeping inner crescent between Hep2 & gray/purple)
    kx, ky = _sample_curve_band(
        rng, 11500,
        [(0.215, 0.310), (0.240, 0.455), (0.268, 0.595), (0.282, 0.715)],
        width_start=0.024, width_end=0.040, taper_ends=True,
    )
    add(kx, ky, "kupffer", prio=0.32)
    # Organic feathered coral specks spilling right into Hep1 and Tcell
    kx2, ky2 = _sample_rotated_gaussian(rng, 3200, 0.302, 0.585, 0.050, 0.095, -18)
    add(kx2, ky2, "kupffer", prio=0.46)
    kx3, ky3 = _sample_rotated_gaussian(rng, 1200, 0.265, 0.365, 0.042, 0.068, -22)
    add(kx3, ky3, "kupffer", prio=0.44)

    # 4. Mac_CD68 (top-left rounded emerald teal dome)
    mx, my = _sample_rotated_gaussian(rng, 9500, 0.335, 0.835, 0.044, 0.042, 18)
    add(mx, my, "mac", prio=0.38, keep_mask=smooth_trim(mx, my, 0.335, 0.835, 0.080, 0.072, 14, power=2.2))
    mx2, my2 = _sample_rotated_gaussian(rng, 3200, 0.295, 0.768, 0.032, 0.048, -14)
    add(mx2, my2, "mac", prio=0.36, keep_mask=smooth_trim(mx2, my2, 0.298, 0.768, 0.058, 0.085, -14))
    # Tiny teal specks near right shoulder of neck
    mx3, my3 = _sample_rotated_gaussian(rng, 320, 0.620, 0.602, 0.032, 0.022, -10)
    add(mx3, my3, "mac", prio=0.56)

    # 5. Neutrophil (warm coral/salmon intermixed into Mac_CD68 / myCAF border)
    nx, ny = _sample_rotated_gaussian(rng, 3000, 0.352, 0.790, 0.044, 0.040, 12)
    add(nx, ny, "neut", prio=0.52)

    # 6. myCAF (upper-center rounded bright cyan dome)
    cx, cy = _sample_rotated_gaussian(rng, 10500, 0.455, 0.768, 0.045, 0.068, 8)
    add(cx, cy, "mycaf", prio=0.34, keep_mask=smooth_trim(cx, cy, 0.455, 0.772, 0.082, 0.118, 8, power=2.2))
    cx2, cy2 = _sample_rotated_gaussian(rng, 4200, 0.450, 0.665, 0.045, 0.062, 6)
    add(cx2, cy2, "mycaf", prio=0.38)

    # 7. SMC (soft pastel pink cap on upper-right edge of cyan dome)
    sx, sy = _sample_rotated_gaussian(rng, 4200, 0.505, 0.805, 0.032, 0.045, 14)
    add(sx, sy, "smc", prio=0.44, keep_mask=smooth_trim(sx, sy, 0.502, 0.802, 0.060, 0.078, 12, power=2.1))

    # 8. iCAF (sky cyan right flank of upper lobe)
    ix, iy = _sample_rotated_gaussian(rng, 4800, 0.515, 0.710, 0.036, 0.052, -10)
    add(ix, iy, "icaf", prio=0.42, keep_mask=smooth_trim(ix, iy, 0.510, 0.708, 0.068, 0.092, -10, power=2.1))

    # 9. Bcell & Tcell (rich violet/magenta purple band in upper-left center)
    bcx, bcy = _sample_rotated_gaussian(rng, 5600, 0.365, 0.718, 0.046, 0.054, -18)
    add(bcx, bcy, "bcell", prio=0.46)
    tcx, tcy = _sample_rotated_gaussian(rng, 5600, 0.335, 0.642, 0.044, 0.055, -22)
    add(tcx, tcy, "tcell", prio=0.48)
    tcx2, tcy2 = _sample_rotated_gaussian(rng, 2200, 0.385, 0.562, 0.044, 0.054, 20)
    add(tcx2, tcy2, "tcell", prio=0.45)

    # 10. Plasma (periwinkle lavender cloud at the upper-center heart)
    px, py = _sample_rotated_gaussian(rng, 3800, 0.415, 0.672, 0.038, 0.044, 10)
    add(px, py, "plasma", prio=0.54)

    # 11. Endo (dusty rose/magenta cloud in center junction)
    ex, ey = _sample_rotated_gaussian(rng, 3800, 0.448, 0.592, 0.045, 0.045, 14)
    add(ex, ey, "endo", prio=0.56)

    # 12. EP_KRT7 (warm muted taupe organic oval at upper-right shoulder)
    epx, epy = _sample_rotated_gaussian(rng, 6800, 0.592, 0.672, 0.044, 0.036, 16)
    add(epx, epy, "ep", prio=0.36, keep_mask=smooth_trim(epx, epy, 0.592, 0.672, 0.082, 0.064, 16, power=2.0))
    epx2, epy2 = _sample_rotated_gaussian(rng, 1800, 0.565, 0.608, 0.048, 0.040, -18)
    add(epx2, epy2, "ep", prio=0.48)

    # 13. TU_CEACAM5 (broad pale butter-yellow curved arch with smooth underside)
    yx, yy = _sample_curve_band(
        rng, 26000,
        [(0.455, 0.500), (0.610, 0.495), (0.745, 0.425), (0.818, 0.275)],
        width_start=0.072, width_end=0.068, taper_ends=True,
    )
    add(yx, yy, "tu_yel", prio=0.14)
    yx2, yy2 = _sample_rotated_gaussian(rng, 7500, 0.630, 0.458, 0.082, 0.056, -20)
    add(yx2, yy2, "tu_yel", prio=0.14)
    yx3, yy3 = _sample_rotated_gaussian(rng, 2200, 0.520, 0.578, 0.062, 0.052, 10)
    add(yx3, yy3, "tu_yel", prio=0.40)

    # 14. TU_SLC2A1 (rust/amber-brown curved sweeping upper ridge, tapering organically)
    brx, bry = _sample_curve_band(
        rng, 8500,
        [(0.525, 0.555), (0.675, 0.565), (0.790, 0.495), (0.838, 0.375)],
        width_start=0.036, width_end=0.038, taper_ends=True,
    )
    add(brx, bry, "tu_brn", prio=0.58)
    brx2, bry2 = _sample_rotated_gaussian(rng, 2600, 0.720, 0.478, 0.090, 0.058, -28)
    add(brx2, bry2, "tu_brn", prio=0.60, keep_mask=smooth_trim(brx2, bry2, 0.710, 0.485, 0.175, 0.115, -28))

    # 15. TU_Cycling (vivid hot magenta-pink rounded bottom-right tip + sparse halo)
    pkx, pky = _sample_curve_band(
        rng, 8200,
        [(0.772, 0.242), (0.822, 0.228), (0.855, 0.285), (0.856, 0.365)],
        width_start=0.036, width_end=0.022, taper_ends=True,
    )
    add(pkx, pky, "tu_pnk", prio=0.72)
    pkx2, pky2 = _sample_rotated_gaussian(rng, 4200, 0.818, 0.242, 0.036, 0.030, -22)
    add(pkx2, pky2, "tu_pnk", prio=0.74, keep_mask=smooth_trim(pkx2, pky2, 0.818, 0.242, 0.068, 0.056, -22, power=2.0))
    # Sparse magenta flecks spraying back into the yellow arch
    pkx3, pky3 = _sample_rotated_gaussian(rng, 1100, 0.760, 0.335, 0.066, 0.072, -24)
    add(pkx3, pky3, "tu_pnk", prio=0.70)

    # Minor authentic scattered outliers along central transition zone
    ox, oy = _sample_rotated_gaussian(rng, 1300, 0.38, 0.48, 0.09, 0.10, -15)
    o_keys = rng.choice(["kupffer", "hep2", "tcell", "mycaf", "tu_yel", "hep1"], size=len(ox))
    xs_all.append(ox)
    ys_all.append(oy)
    cs_all.append(o_keys)
    prio_all.append(rng.uniform(0.42, 0.66, size=len(ox)))

    xs = np.concatenate(xs_all)
    ys = np.concatenate(ys_all)
    cs = np.concatenate(cs_all)
    prio = np.concatenate(prio_all)

    # Sort primarily by priority + generous random jitter so boundaries blend organically
    order = np.argsort(prio + rng.uniform(-0.26, 0.26, size=len(prio)))
    return xs[order], ys[order], cs[order]


def build_figure():
    colors = _resolve_colors()
    xs, ys, cs = _build_manifold()
    c_arr = np.array([colors[k] for k in cs])

    # Reference dimensions: 752 x 742 (aspect ratio 1.013)
    fig = plt.figure(figsize=(6.40, 6.315), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Main dense UMAP scatter cloud
    ax.scatter(
        xs, ys,
        s=1.65,
        c=c_arr,
        marker="o",
        linewidths=0.0,
        alpha=0.95,
        rasterized=True,
        zorder=2,
    )

    # Panel letter F at top-left matching reference
    ax.text(
        0.045, 0.922, "F",
        fontsize=32, fontweight="bold", color="#0B0B0B",
        ha="left", va="top", zorder=10,
    )

    # Sample count at bottom center
    ax.text(
        0.525, 0.125, "n=801,392",
        fontsize=12.5, fontweight="normal", color="#111111",
        ha="center", va="center", zorder=10,
    )

    # Bottom-left orthogonal coordinate arrows (UMAP1 / UMAP2)
    ox, oy = 0.125, 0.082
    alen = 0.130
    arrow_kw = dict(arrowstyle="-|>,head_length=0.55,head_width=0.30", color="#111111", lw=1.25, shrinkA=0, shrinkB=0)
    ax.annotate("", xy=(ox + alen, oy), xytext=(ox, oy), arrowprops=arrow_kw, zorder=8)
    ax.annotate("", xy=(ox, oy + alen), xytext=(ox, oy), arrowprops=arrow_kw, zorder=8)
    ax.text(ox + alen * 0.49, oy - 0.028, "UMAP1", fontsize=11.0, color="#111111", ha="center", va="top", zorder=9)
    ax.text(ox - 0.026, oy + alen * 0.50, "UMAP2", fontsize=11.0, color="#111111", ha="right", va="center", rotation=90, zorder=9)

    # Desensitized Chinese cluster labels (carefully spaced to guarantee overlap_count == 0)
    labels = [
        (0.325, 0.858, "簇群 A1"),
        (0.352, 0.805, "响应群 B"),
        (0.522, 0.822, "支撑群 S"),
        (0.458, 0.760, "基质群 M1"),
        (0.552, 0.720, "基质群 I2"),
        (0.372, 0.712, "节点群 B1"),
        (0.640, 0.674, "表层态 E7"),
        (0.305, 0.652, "调控群 T"),
        (0.422, 0.650, "稳态群 P"),
        (0.455, 0.580, "通道群 N"),
        (0.285, 0.528, "监测群 K"),
        (0.160, 0.488, "基准群 H2"),
        (0.330, 0.340, "基准群 H1"),
        (0.790, 0.538, "异常态 U1"),
        (0.625, 0.440, "异常态 U2"),
        (0.840, 0.242, "活跃态 U3"),
    ]
    halo = [pe.withStroke(linewidth=1.1, foreground="#FFFFFF", alpha=0.45)]
    for lx, ly, txt in labels:
        ax.text(
            lx, ly, txt,
            fontsize=10.0,
            fontweight="normal",
            color="#0E0E0E",
            ha="center",
            va="center",
            path_effects=halo,
            zorder=12,
        )

    return fig


def main():
    fig = build_figure()
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
