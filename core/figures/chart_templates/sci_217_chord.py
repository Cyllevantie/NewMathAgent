import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
from matplotlib.path import Path as MplPath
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


def _resolve_colors():
    """Return 6 sector colors + hero highlight chord color with theme recolor hook."""
    # Exact sampled colors from reference:
    # [0] S1+ core cluster (crimson), [1] S1- core cluster (dark teal),
    # [2] control domain (coral red), [3] feedback node (magenta),
    # [4] buffer node (amber), [5] transport layer (green)
    default_sectors = [
        "#C92151",
        "#005E6A",
        "#ED3B3D",
        "#BF2987",
        "#ED9F2A",
        "#5DAD57",
    ]
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
        if pal and len(pal) > 0:
            sectors = [pal[i % len(pal)] for i in range(6)]
            # Distinct contrasting hero tint derived from sector 0
            rgb0 = np.array(mcolors.to_rgb(sectors[0]))
            hero = mcolors.to_hex(np.clip(rgb0 * 0.72 + 0.28, 0.0, 1.0))
            return sectors, hero, True

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        sectors = [mcolors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, 6)]
        rgb0 = np.array(mcolors.to_rgb(sectors[0]))
        hero = mcolors.to_hex(np.clip(rgb0 * 0.72 + 0.28, 0.0, 1.0))
        return sectors, hero, True

    return default_sectors, "#DF8D94", False


def _arc_points(a0_deg, a1_deg, radius, n=28):
    ang = np.deg2rad(np.linspace(a0_deg, a1_deg, n))
    return np.column_stack([radius * np.cos(ang), radius * np.sin(ang)])


def _quad_bezier(p0, p1, p2, n=28):
    t = np.linspace(0.0, 1.0, n)[:, None]
    return ((1.0 - t) ** 2) * p0 + 2.0 * (1.0 - t) * t * p1 + (t ** 2) * p2


def _make_chord_patch(
    a0, a1, b0, b1,
    r=0.858,
    pull_ab=0.0,
    pull_ba=0.0,
    facecolor="#888888",
    alpha=0.55,
    edgecolor="none",
    linewidth=0.0,
    zorder=2,
):
    """Build a twist-free chord ribbon connecting arc [a0, a1] to arc [b0, b1]."""
    arc_a = _arc_points(a0, a1, r, n=36)
    arc_b = _arc_points(b0, b1, r, n=36)

    p_a_start, p_a_end = arc_a[0], arc_a[-1]
    p_b_start, p_b_end = arc_b[0], arc_b[-1]

    # pull=0 pulls toward circle center (classic circlize swoop);
    # pull~1 keeps short edge hugging the inner rim gap between adjacent sectors.
    ctrl_1 = pull_ab * 0.5 * (p_a_end + p_b_start)
    ctrl_2 = pull_ba * 0.5 * (p_b_end + p_a_start)

    bez_ab = _quad_bezier(p_a_end, ctrl_1, p_b_start, n=36)
    bez_ba = _quad_bezier(p_b_end, ctrl_2, p_a_start, n=36)

    verts = np.vstack([arc_a, bez_ab[1:], arc_b[1:], bez_ba[1:]])
    codes = [MplPath.MOVETO] + [MplPath.LINETO] * (len(verts) - 2) + [MplPath.CLOSEPOLY]
    path = MplPath(verts, codes)
    return mpatches.PathPatch(
        path,
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=linewidth,
        alpha=alpha,
        joinstyle="round",
        capstyle="round",
        zorder=zorder,
    )


def _draw_sector_wedge(ax, a0, a1, r_in, r_out, color, edgecolor="#1A1A1A", lw=0.95):
    outer = _arc_points(a0, a1, r_out, n=64)
    inner = _arc_points(a1, a0, r_in, n=64)
    verts = np.vstack([outer, inner, outer[0]])
    codes = [MplPath.MOVETO] + [MplPath.LINETO] * (len(verts) - 2) + [MplPath.CLOSEPOLY]
    patch = mpatches.PathPatch(
        MplPath(verts, codes),
        facecolor=color,
        edgecolor=edgecolor,
        linewidth=lw,
        joinstyle="round",
        zorder=10,
    )
    ax.add_patch(patch)


def main():
    sectors, hero_color, recolored = _resolve_colors()
    c_s1p, c_s1m, c_ctrl, c_fb, c_buf, c_trans = sectors

    # Exact aspect matching reference image (615 x 495, ar = 1.2424)
    fig = plt.figure(figsize=(6.15, 4.95), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_aspect("equal")
    ax.axis("off")

    # Ring geometry normalized to outer radius = 1.000
    r_out = 1.000
    r_in = 0.880
    r_chord = 0.858

    # Exact measured sector spans (degrees, CCW from +x axis)
    sector_defs = [
        (104.5, 159.0, c_s1p),   # S1+ core cluster
        (160.5, 233.0, c_s1m),   # S1- core cluster
        (235.0, 360.5, c_ctrl),  # Control domain
        (2.5, 10.0, c_fb),       # Feedback node
        (12.0, 22.0, c_buf),     # Buffer node
        (24.0, 102.5, c_trans),  # Transport layer
    ]

    # Chord ribbons (source -> target), carefully layered bottom-to-top to match reference
    # Format: (a0, a1, b0, b1, color, alpha, pull_ab, pull_ba, edgecolor, lw, zorder)
    chords = [
        # 1. Green (transport layer) -> Control domain (massive vertical-right swath)
        (24.2, 81.5, 294.5, 349.5, c_trans, 0.50 if not recolored else 0.58, 0.0, 0.0, "none", 0.0, 1),
        # 2. Green (transport layer) -> S1- core cluster (sweeping curved left swath)
        (83.2, 102.2, 161.5, 182.8, c_trans, 0.50 if not recolored else 0.58, 0.0, 0.0, "none", 0.0, 2),

        # 3. Dark teal (S1- core cluster) -> Control domain (single smooth dome, hugs rim gap at 233-236°)
        (186.2, 232.6, 235.4, 268.2, c_s1m, 0.58 if not recolored else 0.68, 0.98, 0.0, "none", 0.0, 3),

        # 4. Crimson (S1+ core cluster) -> S1- core cluster (smooth adjacent lobe, hugs rim gap at 159-161°)
        (142.2, 158.8, 161.0, 178.5, c_s1p, 0.52 if not recolored else 0.62, 0.98, 0.08, "none", 0.0, 4),

        # 5. Crimson (S1+ core cluster) -> Transport layer (arching upper ribbon crossing green)
        (104.8, 117.5, 25.0, 38.5, c_s1p, 0.50 if not recolored else 0.60, 0.0, 0.0, "none", 0.0, 4),

        # 6. Delicate crimson threads from S1+ -> Buffer & Feedback nodes
        (117.9, 119.3, 18.8, 20.6, c_s1p, 0.55, 0.0, 0.0, "none", 0.0, 4),
        (119.6, 120.8, 14.5, 15.8, c_s1p, 0.52, 0.0, 0.0, "none", 0.0, 4),
        (121.0, 122.0, 8.2, 9.5, c_s1p, 0.52, 0.0, 0.0, "none", 0.0, 4),

        # 7. Amber (buffer node) outgoing ribbons
        # Buffer -> Control domain (curved lower-right wedge)
        (12.2, 18.0, 350.0, 356.2, c_buf, 0.54 if not recolored else 0.66, 0.0, 0.0, "none", 0.0, 4),
        # Buffer -> Transport layer (small tucked arch)
        (19.2, 21.8, 24.4, 26.8, c_buf, 0.54 if not recolored else 0.66, 0.95, 0.15, "none", 0.0, 4),
        # Buffer -> S1- core cluster (long slender cross-circle filament)
        (18.1, 19.1, 183.1, 184.4, c_buf, 0.62 if not recolored else 0.74, 0.0, 0.0, "none", 0.0, 5),

        # 8. Magenta (feedback node) outgoing ribbons
        # Feedback -> Control domain (tight curved lower-right wedge)
        (2.8, 6.8, 356.5, 360.1, c_fb, 0.54 if not recolored else 0.66, 0.0, 0.95, "none", 0.0, 5),
        # Feedback -> Transport layer (thin curved filament)
        (7.9, 9.8, 24.0, 25.0, c_fb, 0.56 if not recolored else 0.68, 0.0, 0.0, "none", 0.0, 5),
        # Feedback -> S1- core cluster (long slender cross-circle filament)
        (6.9, 7.8, 184.7, 185.9, c_fb, 0.62 if not recolored else 0.74, 0.0, 0.0, "none", 0.0, 5),

        # 9. Highlighted primary chord: S1+ core cluster -> Control domain (bold black outline)
        (122.4, 141.6, 269.8, 294.2, hero_color, 0.84, 0.0, 0.0, "#1A1A1A", 1.25, 7),
    ]

    for a0, a1, b0, b1, col, alp, p_ab, p_ba, ec, lw, zo in chords:
        patch = _make_chord_patch(
            a0, a1, b0, b1,
            r=r_chord,
            pull_ab=p_ab,
            pull_ba=p_ba,
            facecolor=col,
            alpha=alp,
            edgecolor=ec,
            linewidth=lw,
            zorder=zo,
        )
        ax.add_patch(patch)

    # Outer ring white hairline halo behind sectors for crisp separation
    for a0, a1, col in sector_defs:
        _draw_sector_wedge(ax, a0, a1, r_in, r_out, col, edgecolor="#1A1A1A", lw=0.95)

    # Crisp white diagonal split inside the dark teal -> control chord (matching ref)
    ang_s = np.deg2rad(234.0)
    ang_t = np.deg2rad(212.0)
    ax.plot(
        [0.858 * np.cos(ang_s), 0.36 * np.cos(ang_t)],
        [0.858 * np.sin(ang_s), 0.36 * np.sin(ang_t)],
        color="#FFFFFF",
        linewidth=1.15,
        solid_capstyle="butt",
        zorder=4,
    )

    # Crisp white split inside upper-left S1+ -> S1- lobe (matching ref)
    ax.plot(
        [0.858 * np.cos(np.deg2rad(159.9)), 0.44 * np.cos(np.deg2rad(165.0))],
        [0.858 * np.sin(np.deg2rad(159.9)), 0.44 * np.sin(np.deg2rad(165.0))],
        color="#FFFFFF",
        linewidth=1.1,
        solid_capstyle="butt",
        zorder=5,
    )

    # Panel label 'i' (top-left, exact position relative to ring)
    ax.text(
        -1.69, 1.48, "i",
        fontsize=21,
        fontweight="bold",
        color="#1A1A1A",
        ha="left",
        va="center",
        zorder=12,
    )

    # Chinese sanitized labels (zero biomedical/gene/cell/species/clinical terms)
    label_kwargs = dict(fontsize=12.5, color="#1A1A1A", zorder=12)

    # Top-left: crimson sector (104.5° - 159.0°)
    ax.text(
        -0.78, 0.87, r"$\mathit{S1}$ 特征$^{+}$" + "\n核心簇",
        ha="right", va="bottom", linespacing=1.18, **label_kwargs
    )
    # Bottom-left: dark teal sector (160.5° - 233.0°)
    ax.text(
        -1.05, -0.34, r"$\mathit{S1}$" + "\n" + r"特征$^{-}$" + "\n核心簇",
        ha="right", va="center", linespacing=1.18, **label_kwargs
    )
    # Top-right: green sector (24.0° - 102.5°)
    ax.text(
        0.58, 0.96, "传输层",
        ha="center", va="bottom", **label_kwargs
    )
    # Right-upper: amber sector (12.0° - 22.0°)
    ax.text(
        1.07, 0.31, "调节端",
        ha="left", va="center", **label_kwargs
    )
    # Right-lower: magenta sector (2.5° - 10.0°)
    ax.text(
        1.08, 0.08, "反馈端",
        ha="left", va="center", **label_kwargs
    )
    # Bottom-right: coral red sector (235.0° - 360.5°)
    ax.text(
        0.52, -0.96, "主控域",
        ha="left", va="top", **label_kwargs
    )

    # Exact pixel-matched axis limits so aspect ratio matches 615x495 (1.2424)
    ax.set_xlim(-2.00, 1.81)
    ax.set_ylim(-1.26, 1.80)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
