import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap
from matplotlib.patches import Circle, FancyArrowPatch

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_cmap_and_accent():
    """Return (cmap, norm, accent_color) honoring theme recolor hooks."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    levels = np.linspace(-10.0, 10.0, 37)  # 36 crisp discrete bins like reference
    norm = BoundaryNorm(levels, ncolors=256, clip=True)

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        pal = get_palette("auto") if (pal_env or custom_env) else None
        accent = pal[1] if pal and len(pal) > 1 else "#D98A00"
        return cmap, norm, accent

    if pal_env or custom_env:
        pal = get_palette("auto")
        stops = [pal[0], pal[min(1, len(pal) - 1)], "#1A1A1A", pal[min(2, len(pal) - 1)], pal[min(3, len(pal) - 1)]]
        cmap = LinearSegmentedColormap.from_list("nma_div", stops, N=256)
        accent = pal[min(1, len(pal) - 1)]
        return cmap, norm, accent

    # Exact black-centered diverging palette sampled from the reference colorbar
    ref_stops = [
        (0.000, "#00007C"),
        (0.090, "#0000B8"),
        (0.180, "#0000FF"),
        (0.290, "#006EFF"),
        (0.385, "#00EEFF"),
        (0.445, "#008E8E"),
        (0.482, "#002B2B"),
        (0.500, "#060602"),
        (0.518, "#2C2C00"),
        (0.555, "#8E8E00"),
        (0.615, "#EFEF00"),
        (0.710, "#FFA200"),
        (0.810, "#FF2A00"),
        (0.910, "#CC0000"),
        (1.000, "#750000"),
    ]
    cmap = LinearSegmentedColormap.from_list("ref_bipolar", ref_stops, N=256)
    return cmap, norm, "#FFA600"


def _gauss(r, mu, sigma):
    return np.exp(-0.5 * ((r - mu) / sigma) ** 2)


def _field_5fs(r, th):
    """5 fs: strong inner dipole (left +, right -), bright outer diagonal opposite lobes."""
    c1 = np.cos(th)
    c3 = np.cos(3.0 * th)
    c5 = np.cos(5.0 * th)
    # Strong inner red (180°)/blue (0°) dipole with sustained tail along horizontal axis
    f1 = -8.4 * _gauss(r, 0.25, 0.19) - 3.6 * _gauss(r, 0.62, 0.27) - 0.8 * _gauss(r, 0.90, 0.16)
    # Bright diagonal yellow (±55°) / cyan (±125°) lobes peaking around r=0.63
    f3 = -5.6 * _gauss(r, 0.64, 0.19) - 2.3 * _gauss(r, 0.22, 0.13)
    # Gently shift diagonal peaks slightly outward and sharpen nodal curves
    f5 = -0.8 * _gauss(r, 0.72, 0.17)
    # Soft dark fade only near the very edge around ±65°-±90°
    rim = 1.0 - 0.52 * np.clip((r - 0.80) / 0.20, 0.0, 1.0) ** 1.5 * (0.45 + 0.55 * np.sin(th) ** 2)
    z = (f1 * c1 + f3 * c3 + f5 * c5) * rim
    return np.clip(z, -10.0, 10.0)


def _field_11fs(r, th):
    """11 fs: broad right-positive / left-negative pattern with ±38° orange/blue hotspots."""
    c1 = np.cos(th)
    c3 = np.cos(3.0 * th)
    c5 = np.cos(5.0 * th)
    # Broad odd-in-x signal filling right/left halves with bright edge near ±70°
    f1 = 6.2 * _gauss(r, 0.68, 0.34) + 2.1 * _gauss(r, 0.24, 0.15)
    # Subtle dip along 0°/180° axis creating the two distinct hotspots at ±38°
    f3 = -1.75 * _gauss(r, 0.62, 0.23) - 0.8 * _gauss(r, 0.28, 0.12)
    # Pull hotspots cleanly toward θ ≈ ±38°, r ≈ 0.66
    f5 = -1.25 * _gauss(r, 0.66, 0.16)
    # Slight narrow boost near 90°/270° so the black vertical null stays tight like original
    sharp = np.sign(np.cos(th)) * (np.abs(np.cos(th)) ** 0.72)
    env = (f1 * c1 + f3 * c3 + f5 * c5) / (np.abs(c1) + 1e-4) * np.abs(c1)
    # Blend slightly tighter vertical null without distorting smooth contours
    z = 0.82 * (f1 * c1 + f3 * c3 + f5 * c5) + 0.18 * (4.6 * _gauss(r, 0.68, 0.36) * sharp)
    return np.clip(z, -10.0, 10.0)


def _field_17fs(r, th):
    """17 fs: tight inner inverted dipole + broad olive/teal outer lobes fading to dark rim."""
    c1 = np.cos(th)
    c3 = np.cos(3.0 * th)
    c5 = np.cos(5.0 * th)
    c7 = np.cos(7.0 * th)
    # Tight strong inner dipole (180° red, 0° blue)
    f1_in = -7.2 * _gauss(r, 0.22, 0.105)
    f3_in = -3.8 * _gauss(r, 0.22, 0.10)
    # Broad muted olive-yellow (right) / teal-cyan (left) outer distribution
    f1_out = 3.9 * _gauss(r, 0.66, 0.21) - 0.6 * _gauss(r, 0.96, 0.09)
    # Soft 3-lobe angular ripple (0°, ±42°, ±70°) instead of a circular ring
    f3_out = -0.85 * _gauss(r, 0.64, 0.19)
    f5_out = 0.85 * _gauss(r, 0.68, 0.18)
    f7_out = -0.45 * _gauss(r, 0.70, 0.16)
    # Pinch nodal black zone mainly along 0°/180° near r ≈ 0.42 (NOT a full circle)
    horiz_pinch = 1.0 - 0.88 * _gauss(r, 0.42, 0.065) * (np.cos(th) ** 4)
    # Strong dark olive/black fade at outer boundary (r > 0.78)
    outer_fade = 1.0 - 0.86 * np.clip((r - 0.75) / 0.25, 0.0, 1.0) ** 1.4
    z = (
        (f1_in + f1_out) * c1
        + (f3_in + f3_out) * c3
        + f5_out * c5
        + f7_out * c7
    ) * horiz_pinch * outer_fade
    return np.clip(z, -10.0, 10.0)


def _field_26fs(r, th):
    """26 fs: inner yellow/cyan petals, wide bright orange/blue wings, outer ±70° cap lobes."""
    c1 = np.cos(th)
    c3 = np.cos(3.0 * th)
    c5 = np.cos(5.0 * th)
    # Inner dipole (left yellow +, right cyan -) rounded petals
    f1_in = -4.2 * _gauss(r, 0.21, 0.095)
    f3_in = -1.9 * _gauss(r, 0.21, 0.09)
    # Wide strong orange (right) / cyan-blue (left) wings filling r ∈ [0.42, 0.96], θ ∈ [-40°, +40°]
    f1_mid = 6.2 * _gauss(r, 0.68, 0.21)
    f3_mid = 2.6 * _gauss(r, 0.67, 0.20)
    # Gentle notch separating horizontal wing from ±70° cap lobes
    f5_mid = -1.75 * _gauss(r, 0.66, 0.19)
    # Distinct outer yellow-olive / cyan-teal cap lobes at θ ≈ ±70°, r ≈ 0.85
    f1_rim = 1.8 * _gauss(r, 0.85, 0.095)
    f3_rim = -2.35 * _gauss(r, 0.84, 0.095)
    f5_rim = 1.15 * _gauss(r, 0.85, 0.095)
    # Clean black gap around r ≈ 0.37..0.41 separating inner petals from outer wings
    gap = 1.0 - 0.78 * _gauss(r, 0.38, 0.048) * (0.35 + 0.65 * np.cos(th) ** 2)
    # Only fade strongly at high latitudes (near ±55°..±90°), keeping 0°/180° wings bright to rim
    outer_fade = 1.0 - 0.82 * np.clip((r - 0.86) / 0.14, 0.0, 1.0) ** 1.4 * (0.30 + 0.70 * np.sin(th) ** 2)
    # Deepen dark nodal zone near ±52°, r ∈ [0.55, 0.82]
    notch = 1.0 - 0.85 * _gauss(np.abs(th), np.deg2rad(54.0), np.deg2rad(11.0)) * _gauss(r, 0.70, 0.20)
    notch *= 1.0 - 0.85 * _gauss(np.pi - np.abs(th), np.deg2rad(54.0), np.deg2rad(11.0)) * _gauss(r, 0.70, 0.20)
    z = (
        (f1_in + f1_mid + f1_rim) * c1
        + (f3_in + f3_mid + f3_rim) * c3
        + (f5_mid + f5_rim) * c5
    ) * gap * outer_fade * notch
    return np.clip(z, -10.0, 10.0)


def build_figure():
    cmap, norm, accent_color = _build_cmap_and_accent()

    # Exact aspect ratio matching 1527 x 605 (ar=2.524) with snug margins
    fig_w, fig_h = 9.55, 4.05
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Precompute high-res polar-to-cartesian grid
    n_grid = 280
    u = np.linspace(-1.02, 1.02, n_grid)
    xx, yy = np.meshgrid(u, u)
    rr = np.sqrt(xx**2 + yy**2)
    th = np.arctan2(yy, xx)
    mask_disk = (rr < 0.092) | (rr > 1.0)

    panels = [
        ("5 fs", _field_5fs, 0.160),
        ("11 fs", _field_11fs, 0.395),
        ("17 fs", _field_17fs, 0.628),
        ("26 fs", _field_26fs, 0.861),
    ]

    disk_w = 0.160
    disk_h = disk_w * (fig_w / fig_h)  # exact circle in figure coordinates
    y_center = 0.495
    y_bottom = y_center - disk_h / 2.0

    last_mesh = None
    levels = np.linspace(-10.0, 10.0, 37)
    r_dashed = 0.328
    r_hole = 0.092

    for label, field_fn, x_center in panels:
        ax = fig.add_axes([x_center - disk_w / 2.0, y_bottom, disk_w, disk_h])
        ax.set_facecolor("#FFFFFF")
        ax.set_aspect("equal")
        ax.set_xlim(-1.06, 1.06)
        ax.set_ylim(-1.06, 1.06)
        ax.axis("off")

        zz = field_fn(rr, th)
        zz_masked = np.ma.masked_where(mask_disk, zz)

        # Filled discrete contours clipped precisely to the unit circle
        last_mesh = ax.contourf(
            xx, yy, zz_masked, levels=levels, cmap=cmap, norm=norm, extend="both"
        )
        # Ensure clean circular outer boundary via clip path
        clip_circle = Circle((0.0, 0.0), 1.0, transform=ax.transData, facecolor="none", edgecolor="none")
        ax.add_patch(clip_circle)
        if hasattr(last_mesh, "collections"):
            for col in last_mesh.collections:
                col.set_clip_path(clip_circle)
        else:
            last_mesh.set_clip_path(clip_circle)

        # Subtle thin dark outer ring to keep edge crisp
        outer_ring = Circle((0.0, 0.0), 1.0, facecolor="none", edgecolor="#181818", linewidth=0.25, zorder=4)
        ax.add_patch(outer_ring)

        # Crisp white dashed concentric reference circle
        dashed_ring = Circle(
            (0.0, 0.0),
            r_dashed,
            facecolor="none",
            edgecolor="#FFFFFF",
            linewidth=1.15,
            linestyle=(0, (4.2, 2.6)),
            zorder=5,
        )
        ax.add_patch(dashed_ring)

        # Crisp white center hole
        hole = Circle((0.0, 0.0), r_hole, facecolor="#FFFFFF", edgecolor="none", zorder=6)
        ax.add_patch(hole)

        # Cardinal angle labels hugging the disk rim
        label_kw = dict(fontsize=9.8, color="#111111", fontweight="normal")
        ax.text(1.08, 0.0, "0°", ha="left", va="center", **label_kw)
        ax.text(-1.08, 0.0, "180°", ha="right", va="center", **label_kw)
        ax.text(0.0, 1.10, "90°", ha="center", va="bottom", **label_kw)
        ax.text(0.0, -1.11, "270°", ha="center", va="top", **label_kw)

        # Delay label below timeline arrow
        fig.text(
            x_center,
            0.140,
            label,
            ha="center",
            va="center",
            fontsize=10.2,
            color="#111111",
        )

    # Top-center horizontal discrete colorbar
    cb_ax = fig.add_axes([0.348, 0.838, 0.312, 0.044])
    cb_grad = np.linspace(-10.0, 10.0, 36).reshape(1, -1)
    cb_ax.imshow(
        cb_grad,
        aspect="auto",
        cmap=cmap,
        norm=norm,
        extent=[-10.0, 10.0, 0.0, 1.0],
        interpolation="nearest",
    )
    cb_ax.set_yticks([])
    cb_ax.set_xticks([-10, -5, 0, 5, 10])
    cb_ax.set_xticklabels(["−10%", "−5%", "0", "5%", "10%"], fontsize=10.0, color="#111111")
    cb_ax.tick_params(axis="x", length=0, pad=4.0)
    for sp in cb_ax.spines.values():
        sp.set_visible(False)

    # Panel label 'c'
    fig.text(0.072, 0.836, "c", ha="left", va="center", fontsize=14.0, fontweight="bold", color="#000000")

    # Dashed orange z-axis arrow above the 4th disk
    z_arrow = FancyArrowPatch(
        (0.785, 0.808),
        (0.922, 0.808),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=5.2,head_width=2.5",
        linestyle=(0, (4.0, 2.2)),
        linewidth=1.15,
        color=accent_color,
        mutation_scale=1.0,
    )
    fig.add_artist(z_arrow)
    fig.text(0.902, 0.834, "z", ha="center", va="bottom", fontsize=11.0, color="#111111")

    # Long horizontal black timeline arrow beneath all 4 disks
    t_arrow = FancyArrowPatch(
        (0.056, 0.198),
        (0.958, 0.198),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=7.0,head_width=2.8",
        linewidth=1.15,
        color="#111111",
        mutation_scale=1.0,
    )
    fig.add_artist(t_arrow)

    # Chinese-localized bottom axis title
    fig.text(0.508, 0.068, "延迟时间", ha="center", va="center", fontsize=10.8, color="#111111")

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
