import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LightSource
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_colormaps():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        base_edge = cmap(0.18)
        base_fill = cmap(0.12)
        ghost_fill = cmap(0.68)
        return cmap, base_edge, base_fill, ghost_fill

    if env_pal or env_custom:
        pal = get_palette("auto")
        c0 = pal[0] if len(pal) > 0 else "#4C72B0"
        c1 = pal[1] if len(pal) > 1 else "#55A868"
        c2 = pal[2] if len(pal) > 2 else "#C44E52"
        c3 = pal[3] if len(pal) > 3 else c2
        cmap = LinearSegmentedColormap.from_list(
            "theme_spike_cmap",
            [
                (0.00, c0),
                (0.16, "#E8EAE6"),
                (0.30, "#F7F7F6"),
                (0.55, c1),
                (0.80, c2),
                (1.00, c3),
            ],
        )
        return cmap, c0, c0, c2

    # Exact reference palette: fresh soft green floor -> wide luminous white waist -> early pastel lilac -> vivid violet peaks
    cmap = LinearSegmentedColormap.from_list(
        "ref_spike_cmap",
        [
            (0.00, "#8FC374"),
            (0.06, "#B4D69D"),
            (0.13, "#E5F0DC"),
            (0.20, "#FFFFFF"),
            (0.27, "#F5DCF9"),
            (0.37, "#E1A6F4"),
            (0.50, "#C96EF1"),
            (0.66, "#B44BE9"),
            (0.83, "#A036E1"),
            (1.00, "#942AD8"),
        ],
    )
    return cmap, "#82BC65", "#A6B09D", "#F2E1F8"


def _generate_intensity_field(n=210):
    """Synthesize a 2D normalized optical intensity spike field matching the reference morphology."""
    rng = np.random.default_rng(42)

    # Coordinate convention:
    # We plot u = y (front-right axis, labeled 'y (μm)') and v = x (front-left axis, labeled 'x (μm)')
    # so (x=0, y=0) sits at the bottom-front vertex and the z-axis sits at (x=15, y=0) on the far left.
    x = np.linspace(0.0, 15.0, n)
    y = np.linspace(0.0, 15.0, n)
    X, Y = np.meshgrid(x, y, indexing="ij")
    Z = np.zeros_like(X)

    def add_peak(x0, y0, amp, sx, sy, shape="mixed"):
        nonlocal Z
        dx = (X - x0) / sx
        dy = (Y - y0) / sy
        r2 = dx * dx + dy * dy
        if shape == "gauss":
            p = amp * np.exp(-0.5 * r2)
        elif shape == "lorentz":
            p = amp / (1.0 + 0.9 * r2) ** 1.7
        else:
            # Crisp needle-like optical speckle profile (sharp tip, clean skirt)
            r = np.sqrt(r2 + 1e-12)
            p = amp * (0.62 * np.exp(-1.15 * r**1.35) + 0.38 * np.exp(-0.5 * r2))
        Z = np.maximum(Z, p)

    # Hero tall peaks carefully placed in (x, y) to match reference composition
    hero_peaks = [
        # (x, y, amp, sx, sy, shape)
        (7.1, 10.7, 0.83, 0.56, 0.58, "mixed"),   # tallest central-back broad purple spire
        (3.0, 11.4, 0.80, 0.25, 0.26, "mixed"),   # tall needle-sharp right spire
        (5.1, 12.1, 0.69, 0.24, 0.25, "mixed"),   # thin high spire just left of right needle
        (8.6, 10.1, 0.49, 0.34, 0.34, "mixed"),   # shoulder peak left of main spire
        (8.9, 4.1, 0.43, 0.34, 0.33, "mixed"),    # prominent foreground-left peak
        (10.8, 5.1, 0.39, 0.31, 0.31, "mixed"),   # left-mid peak
        (11.9, 2.5, 0.34, 0.30, 0.30, "mixed"),   # far-left peak near z-axis side
        (10.4, 7.6, 0.36, 0.34, 0.33, "mixed"),   # mid-back left peak
        (7.6, 7.2, 0.37, 0.33, 0.33, "mixed"),    # center peak
        (6.4, 4.3, 0.34, 0.31, 0.31, "mixed"),    # lower-center peak
        (13.2, 3.8, 0.29, 0.31, 0.31, "mixed"),   # near far-left edge
        (4.3, 8.9, 0.34, 0.31, 0.31, "mixed"),    # mid-right peak
        (9.6, 11.7, 0.35, 0.33, 0.33, "mixed"),   # back-center peak
        (12.2, 7.2, 0.32, 0.31, 0.31, "mixed"),   # back-left mid peak
        (6.1, 12.7, 0.31, 0.28, 0.29, "mixed"),   # back right-of-center
        (1.9, 7.8, 0.28, 0.28, 0.28, "mixed"),    # front-right cluster
        (2.4, 9.7, 0.31, 0.26, 0.26, "mixed"),    # right-side companion
        (5.4, 6.2, 0.29, 0.30, 0.30, "mixed"),    # center-right foreground
        (3.8, 5.1, 0.25, 0.28, 0.28, "mixed"),    # near front-right
        (7.9, 2.2, 0.23, 0.29, 0.29, "mixed"),    # front-left edge
        (13.6, 5.9, 0.26, 0.31, 0.31, "mixed"),   # far-left back
        (11.1, 9.8, 0.29, 0.31, 0.31, "mixed"),   # back-left
        (8.4, 13.0, 0.26, 0.31, 0.31, "mixed"),   # rear center
        (4.7, 13.4, 0.25, 0.28, 0.28, "mixed"),   # rear right
    ]
    for pk in hero_peaks:
        add_peak(*pk)

    # Secondary dense cluster of smaller speckles across the interior region
    # (leaving a clean green floor around front corner (x < 4.5, y < 3.5) and outer margins)
    for _ in range(230):
        px = rng.uniform(0.8, 14.2)
        py = rng.uniform(0.8, 14.0)
        # Keep front corner (0,0) and extreme right/front border clean like reference
        if px + py < 6.0 and rng.random() < 0.88:
            continue
        if py > 13.2 and px < 2.8:
            continue
        if px > 13.8 and py > 11.2:
            continue
        # Higher density in central diagonal band
        dist_band = abs((px - 7.5) * 0.55 + (py - 8.2) * 0.45)
        if dist_band > 5.4 and rng.random() < 0.50:
            continue
        amp = rng.uniform(0.08, 0.28)
        if 3.8 < px < 11.8 and 3.2 < py < 12.2 and rng.random() < 0.32:
            amp = rng.uniform(0.22, 0.36)
        sx = rng.uniform(0.16, 0.34)
        sy = sx * rng.uniform(0.85, 1.15)
        add_peak(px, py, amp, sx, sy, "mixed")

    # Fine micro-spikes for authentic dense optical speckle texture near the floor
    for _ in range(180):
        px = rng.uniform(0.6, 14.4)
        py = rng.uniform(0.6, 14.2)
        if px + py < 5.0:
            continue
        amp = rng.uniform(0.04, 0.14)
        sx = rng.uniform(0.11, 0.21)
        sy = rng.uniform(0.11, 0.21)
        add_peak(px, py, amp, sx, sy, "gauss")

    # Smooth tiny floor ripple + edge taper so boundaries stay crisp and green
    edge_x = np.clip(np.minimum(X, 15.0 - X) / 0.8, 0.0, 1.0)
    edge_y = np.clip(np.minimum(Y, 15.0 - Y) / 0.8, 0.0, 1.0)
    edge_mask = np.minimum(edge_x, edge_y)
    Z *= edge_mask

    # Gentle high-frequency floor grain matching the slightly matte base speckle
    noise = rng.normal(0.0, 0.004, size=Z.shape)
    Z = np.clip(Z + np.where(Z < 0.03, noise * edge_mask, 0.0), 0.0, 0.92)
    return X, Y, Z


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, base_edge, base_fill, ghost_fill = _build_colormaps()
    X, Y, Z = _generate_intensity_field(n=195)

    # Coordinate swap: U = Y (goes up-right, labeled y), V = X (goes up-left, labeled x)
    U, V = Y, X

    # Match reference image aspect ratio 651 x 450 (ar = 1.447)
    fig = plt.figure(figsize=(6.51, 4.50), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_subplot(111, projection="3d", facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.14, right=0.98, bottom=0.05, top=0.99)

    # Camera matching reference slopes: lower elevation, gentle right sweep so peaks tower over back grid
    ax.view_init(elev=25.5, azim=-128.0)
    ax.set_box_aspect((1.0, 1.0, 0.54), zoom=1.18)
    ax.set_proj_type("ortho")

    # Configure limits & ticks
    ax.set_xlim(0.0, 15.0)
    ax.set_ylim(0.0, 15.0)
    ax.set_zlim(0.0, 1.0)

    ax.set_xticks([0, 5, 10, 15])
    ax.set_xticklabels(["0", "", "", "15"], fontsize=13.0, color="#1A1A1A")
    ax.set_yticks([0, 5, 10, 15])
    ax.set_yticklabels(["0", "", "", "15"], fontsize=13.0, color="#1A1A1A")
    ax.set_zticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_zticklabels(["0", "", "", "", "", "1.0"], fontsize=13.0, color="#1A1A1A")

    ax.tick_params(axis="x", pad=-0.5, length=5.0, width=1.1, colors="#1A1A1A")
    ax.tick_params(axis="y", pad=2.5, length=5.0, width=1.1, colors="#1A1A1A")
    ax.tick_params(axis="z", pad=5.0, length=5.0, width=1.1, colors="#1A1A1A")

    # Axis labels matching reference positioning (u-axis = y, v-axis = x)
    ax.set_xlabel("$y$ (μm)", fontsize=13.5, color="#1A1A1A", labelpad=1.5)
    ax.set_ylabel("$x$ (μm)", fontsize=13.5, color="#1A1A1A", labelpad=1.0)
    ax.set_zlabel("")

    # White transparent panes with subtle light gray gridlines and crisp front axis lines
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.fill = False
        axis.pane.set_edgecolor("#D4D4D4")
        axis.pane.set_linewidth(0.7)
        axis._axinfo["grid"]["color"] = (0.83, 0.83, 0.83, 1.0)
        axis._axinfo["grid"]["linewidth"] = 0.65
        axis._axinfo["grid"]["linestyle"] = "-"
        axis._axinfo["tick"]["inward_factor"] = 0.0
        axis._axinfo["tick"]["outward_factor"] = 0.42
        axis._axinfo["tick"]["linewidth"] = {True: 1.1, False: 0.7}

    ax.xaxis.line.set_color("#1A1A1A")
    ax.xaxis.line.set_linewidth(1.1)
    ax.yaxis.line.set_color("#1A1A1A")
    ax.yaxis.line.set_linewidth(1.1)
    ax.zaxis.line.set_color("#1A1A1A")
    ax.zaxis.line.set_linewidth(1.1)

    # Render luminous airy surface with bright white mid-band and gentle lilac tops
    norm_z = np.clip(Z / 0.68, 0.0, 1.0)
    rgb = cmap(norm_z)[..., :3]

    # Slightly soften only very-low floor pixels so the sage-olive base contrasts gently with the green rim
    floor_weight = np.clip((0.022 - Z) / 0.022, 0.0, 1.0)[..., None]
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if not (env_cmap or env_pal or env_custom):
        muted_floor = np.array([0.675, 0.715, 0.642])
        rgb = rgb * (1.0 - 0.62 * floor_weight) + muted_floor * (0.62 * floor_weight)

    ls = LightSource(azdeg=315, altdeg=65)
    shaded_rgb = ls.shade_rgb(rgb, Z * 0.75, vert_exag=1.0, blend_mode="soft", fraction=0.10)
    facecolors = np.clip(0.92 * rgb + 0.08 * shaded_rgb, 0.0, 1.0)

    # Clean layering: base slab -> delicate faint lilac reference plane -> full spike surface
    ax.computed_zorder = False

    rim_pts = [
        [(0, 0, 0.0), (15, 0, 0.0), (15, 15, 0.0), (0, 15, 0.0)],
    ]
    base_poly = Poly3DCollection(
        rim_pts,
        facecolors=base_fill if (env_cmap or env_pal or env_custom) else "#A5AF9B",
        edgecolors=base_edge,
        linewidths=2.2,
        alpha=0.98,
        zorder=1,
    )
    ax.add_collection3d(base_poly)

    # Delicate faint pale lilac reference plane peeking out along the outer edges above the green slab
    ghost_pts = [
        [(0.0, 0.0, 0.040), (15.0, 0.0, 0.040), (15.0, 15.0, 0.040), (0.0, 15.0, 0.040)],
    ]
    ghost_poly = Poly3DCollection(
        ghost_pts,
        facecolors=ghost_fill,
        edgecolors="none",
        alpha=0.38,
        zorder=2,
    )
    ax.add_collection3d(ghost_poly)

    # Smoothly fade floor skirt without harsh holes while keeping crisp green border rim around outer edges
    Z_plot = Z.copy()
    Z_plot = np.where(Z_plot < 0.008, np.nan, Z_plot)

    ax.plot_surface(
        U,
        V,
        Z_plot,
        facecolors=facecolors,
        rstride=1,
        cstride=1,
        linewidth=0,
        antialiased=False,
        shade=False,
        zorder=3,
    )

    # Crisp green border rim drawn cleanly on front edges
    ax.plot([0, 15], [0, 0], [0.004, 0.004], color=base_edge, linewidth=2.6, zorder=4)
    ax.plot([0, 0], [0, 15], [0.004, 0.004], color=base_edge, linewidth=2.6, zorder=4)
    ax.plot([15, 15], [0, 15], [0.004, 0.004], color=base_edge, linewidth=2.0, zorder=2.5)
    ax.plot([0, 15], [15, 15], [0.004, 0.004], color=base_edge, linewidth=2.0, zorder=2.5)

    # Crisp outward black tick segments on front x and y axes so all ticks (0, 5, 10, 15) read clearly
    for t in (0, 5, 10, 15):
        ax.plot([t, t], [0.0, -0.58], [0.0, 0.0], color="#1A1A1A", linewidth=1.1, zorder=5, clip_on=False)
        ax.plot([0.0, -0.58], [t, t], [0.0, 0.0], color="#1A1A1A", linewidth=1.1, zorder=5, clip_on=False)

    # Subtle top-left metric label & vertical z-axis label in exact figure coords
    fig.text(
        0.135,
        0.875,
        "相对强度偏差：0.01",
        fontsize=12.5,
        color="#1A1A1A",
        ha="left",
        va="center",
    )
    fig.text(
        0.095,
        0.545,
        "归一化强度\n(a.u.)",
        fontsize=13.2,
        color="#1A1A1A",
        ha="center",
        va="center",
        rotation=90,
        linespacing=1.18,
    )

    # Preserve exact 651:450 aspect ratio (ar = 1.447) matching original canvas
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
