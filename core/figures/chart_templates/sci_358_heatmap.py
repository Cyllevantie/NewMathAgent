import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FixedLocator
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_cmap():
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        return plt.get_cmap(cmap_name)
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_name or custom:
        pal = get_palette("auto")
        if pal and len(pal) >= 2:
            return LinearSegmentedColormap.from_list("nma_theme_cmap", pal, N=256)
    return plt.get_cmap("jet")


def _build_giwaxs_map(panel: str, seed: int = 42):
    """Synthesize physically realistic 2D GIWAXS log-intensity map with curved Ewald wedge & detector gaps."""
    rng = np.random.default_rng(seed)
    nx, ny = 600, 624
    qx = np.linspace(0.0, 2.0, nx)
    qz = np.linspace(-0.08, 2.0, ny)
    QX, QZ = np.meshgrid(qx, qz)
    QZ_pos = np.maximum(QZ, 0.0)
    Q = np.sqrt(QX ** 2 + QZ_pos ** 2)
    chi = np.arctan2(QX, np.maximum(QZ_pos, 1e-6))  # 0 at OOP (vertical), pi/2 at IP (horizontal)

    if panel == "d":
        # Base diffuse scattering field (cyan-turquoise ~3.00–3.03, slightly cooler toward high q / top-right)
        base = (
            3.028
            - 0.022 * Q
            + 0.012 * np.exp(-((Q - 1.15) / 0.55) ** 2)
            - 0.026 * np.exp(-((QX - 1.92) / 0.58) ** 2 - ((QZ - 1.92) / 0.55) ** 2)
            - 0.020 * np.exp(-((QX - 1.85) / 0.52) ** 2 - ((QZ - 0.15) / 0.52) ** 2)
            - 0.010 * (QX / 2.0) ** 1.6 * (QZ_pos / 2.0) ** 1.2
        )

        # Low-q scattering halo: tight crimson edge right at wedge, bright orange-yellow dome below qz=0.6
        wedge_dist = np.maximum(QX - (0.002 + 0.035 * QZ_pos + 0.084 * QZ_pos ** 2), 0.0)
        low_q_core = 0.145 * np.exp(-((QX + 0.02) / 0.125) ** 2 - ((QZ - 0.125) / 0.135) ** 2)
        low_q_mid = 0.125 * np.exp(-(Q / 0.36) ** 1.75)
        low_q_tail = 0.052 * np.exp(-(Q / 0.62) ** 2.1)
        oop_glow = 0.062 * np.exp(-(wedge_dist / 0.13) ** 1.6) * np.exp(-((QZ - 0.21) / 0.20) ** 2)
        ip_glow = 0.024 * np.exp(-((QX - 0.32) / 0.26) ** 2) * np.exp(-((QZ - 0.09) / 0.14) ** 2)

        # Soft broad outer diffraction ring at q ~ 2.17 Å^-1 (yellow-green arc)
        ring_az = 0.58 + 0.42 * np.sin(np.clip((chi - 0.22) / 1.15, 0.0, np.pi))
        outer_ring = 0.096 * ring_az * np.exp(-((Q - 2.17) / 0.050) ** 2)
        # Subtle faint inner halo near q ~ 1.55 Å^-1
        inner_halo = 0.014 * np.exp(-((Q - 1.55) / 0.19) ** 2)

        Z = base + low_q_core + low_q_mid + low_q_tail + oop_glow + ip_glow + outer_ring + inner_halo

        # Very mild correlated diffuse fluctuation + realistic photon/detector noise
        smooth_n = gaussian_filter(rng.normal(0.0, 0.018, size=Z.shape), sigma=6.5)
        fine_n = rng.normal(0.0, 0.0055, size=Z.shape)
        Z = Z + smooth_n + fine_n

        # Very subtle tiny detector flecks (barely visible like real data)
        specks = [(1.68, 0.80, 0.009)]

        # Left Ewald missing wedge
        wedge_x = 0.002 + 0.035 * QZ_pos + 0.084 * QZ_pos ** 2
        mask_wedge = QX < wedge_x

        # Detector module dead-pixel gaps (curved downward slightly with q_xy)
        h_gaps = [
            (0.035, 0.005, 0.022),   # bottom horizontal gap
            (0.640, 0.014, 0.022),   # 2nd horizontal gap
            (1.258, 0.022, 0.021),   # 3rd horizontal gap
            (1.832, 0.031, 0.020),   # top horizontal gap
        ]
        mask_vgap = np.abs(QX - (0.842 + 0.0085 * QZ_pos ** 3)) < 0.0125

        # Subtle narrow crimson rim right at bottom-left edge (0..0.05, 0.07..0.24) + soften below bottom gap
        corner_hot = 0.055 * np.exp(-((QX - 0.005) / 0.052) ** 2 - ((QZ - 0.145) / 0.095) ** 2)
        Z = Z + corner_hot
        below_gap = QZ < 0.02
        Z = np.where(below_gap, Z - 0.11 * np.exp(-(QX / 0.35) ** 2), Z)

    else:
        # Panel e: brighter green-turquoise diffuse background (~3.04–3.08), decaying gently toward bottom-right
        base = (
            3.076
            - 0.019 * Q
            + 0.016 * np.exp(-((QX - 0.72) / 0.65) ** 2 - ((QZ - 1.38) / 0.72) ** 2)
            - 0.042 * np.exp(-((QX - 1.90) / 0.58) ** 2 - ((QZ - 0.18) / 0.60) ** 2)
            - 0.026 * np.exp(-((QX - 1.75) / 0.45) ** 2 - ((QZ - 1.68) / 0.48) ** 2)
            - 0.012 * (QX / 2.0) ** 1.5
        )

        # Low-q scattering halo: tight crimson sliver on left edge, vibrant orange-gold dome extending smoothly
        wedge_dist = np.maximum(QX - (0.005 + 0.032 * QZ_pos + 0.080 * QZ_pos ** 2), 0.0)
        low_q_core = 0.118 * np.exp(-((QX + 0.03) / 0.125) ** 2 - ((QZ - 0.16) / 0.165) ** 2)
        low_q_mid = 0.108 * np.exp(-(Q / 0.44) ** 1.85)
        low_q_tail = 0.048 * np.exp(-(Q / 0.78) ** 2.0)

        oop_glow = 0.065 * np.exp(-(wedge_dist / 0.14) ** 1.6) * np.exp(-((QZ - 0.24) / 0.22) ** 2)
        ip_glow = 0.025 * np.exp(-((QX - 0.34) / 0.28) ** 2) * np.exp(-((QZ - 0.11) / 0.16) ** 2)

        # Subtle faint concentric inner arc around q ~ 2.05 Å^-1
        inner_ring = 0.020 * np.exp(-((Q - 2.06) / 0.065) ** 2) * np.clip((chi - 0.35) / 0.5, 0.0, 1.0)
        # Subtle cyan dip just inside the blazing outer ring
        outer_dip = -0.040 * np.exp(-((Q - 2.38) / 0.08) ** 2)
        # Razor-sharp intense outer diffraction ring at q ~ 2.525 Å^-1 (bright red-orange-yellow arc)
        outer_ring = 0.265 * np.exp(-((Q - 2.525) / 0.026) ** 2)
        outer_shoulder = 0.068 * np.exp(-((Q - 2.525) / 0.052) ** 2)

        Z = base + low_q_core + low_q_mid + low_q_tail + oop_glow + ip_glow + inner_ring + outer_dip + outer_ring + outer_shoulder

        smooth_n = gaussian_filter(rng.normal(0.0, 0.018, size=Z.shape), sigma=6.5)
        fine_n = rng.normal(0.0, 0.0055, size=Z.shape)
        Z = Z + smooth_n + fine_n

        specks = [(1.52, 0.84, 0.009)]

        wedge_x = 0.005 + 0.032 * QZ_pos + 0.080 * QZ_pos ** 2
        mask_wedge = QX < wedge_x

        h_gaps = [
            (0.062, 0.006, 0.023),   # bottom horizontal gap (leaves narrow bright sliver near qz=0)
            (0.642, 0.013, 0.022),   # 2nd horizontal gap
            (1.228, 0.021, 0.022),   # 3rd horizontal gap
            (1.770, 0.031, 0.021),   # top horizontal gap
        ]
        mask_vgap = np.abs(QX - (0.785 + 0.0080 * QZ_pos ** 3)) < 0.0125

        # Subtle narrow crimson lip right against left wedge edge + soften sliver under bottom gap
        Z = Z + 0.055 * np.exp(-(wedge_dist / 0.032) ** 1.5) * np.exp(-((QZ - 0.19) / 0.11) ** 2)
        below_gap = QZ < 0.042
        Z = np.where(below_gap, Z - 0.11 * np.exp(-(QX / 0.36) ** 2), Z)
        Z = Z + 0.028 * np.exp(-((QX - 0.16) / 0.07) ** 2 - ((QZ - 0.00) / 0.03) ** 2)

    # Apply tiny dark specks inside valid region
    for sx, sy, sr in specks:
        dist2 = (QX - sx) ** 2 + (QZ - sy) ** 2
        Z -= 0.055 * np.exp(-dist2 / (sr ** 2))

    # Clip physical data to colormap display range
    vmin, vmax = 2.84, 3.31
    Z = np.clip(Z, vmin + 0.04, vmax)

    # Build combined detector mask (missing wedge + dead-pixel module gaps)
    mask = mask_wedge | mask_vgap
    for qz0, curv, half_w in h_gaps:
        qz_curve = qz0 - curv * (QX ** 2)
        mask |= np.abs(QZ - qz_curve) < half_w

    # Small dark beamstop bite right at (0, 0) in panel d
    if panel == "d":
        mask |= (QX < 0.035) & (QZ < 0.075)
    else:
        mask |= (QX < 0.020) & (QZ < 0.085)

    # Assign masked regions to exact vmin so they render deep navy (jet) and recolor cleanly with any cmap!
    Z[mask] = vmin
    return Z, vmin, vmax


def make_figure(out_png: Path) -> None:
    cmap = _resolve_cmap()

    # Exact aspect ratio match to reference (835 x 1102 => ar = 0.7577)
    fig = plt.figure(figsize=(6.0, 7.92), facecolor="#FFFFFF")

    # Precise manual axes layout so both panels are square-ish (w:h = 2.00:2.08 = 0.961)
    # matching reference exact margins, vertical spacing, colorbar width, and panel label clearance.
    left = 0.295
    panel_w = 0.505
    panel_h = 0.398
    cb_gap = 0.015
    cb_w = 0.022

    y_bot_d = 0.512
    y_bot_e = 0.072

    ax_d = fig.add_axes([left, y_bot_d, panel_w, panel_h])
    cax_d = fig.add_axes([left + panel_w + cb_gap, y_bot_d, cb_w, panel_h])

    ax_e = fig.add_axes([left, y_bot_e, panel_w, panel_h])
    cax_e = fig.add_axes([left + panel_w + cb_gap, y_bot_e, cb_w, panel_h])

    Z_d, vmin, vmax = _build_giwaxs_map("d", seed=101)
    Z_e, _, _ = _build_giwaxs_map("e", seed=202)

    extent = [0.0, 2.0, -0.08, 2.0]

    im_d = ax_d.imshow(
        Z_d, origin="lower", extent=extent, cmap=cmap,
        vmin=vmin, vmax=vmax, interpolation="bilinear", aspect="auto",
    )
    im_e = ax_e.imshow(
        Z_e, origin="lower", extent=extent, cmap=cmap,
        vmin=vmin, vmax=vmax, interpolation="bilinear", aspect="auto",
    )

    # Configure axes spines & ticks matching Nat Energy style
    for ax, is_top in [(ax_d, True), (ax_e, False)]:
        for sp in ax.spines.values():
            sp.set_color("#111111")
            sp.set_linewidth(0.9)
        ax.set_xlim(0.0, 2.0)
        ax.set_ylim(-0.08, 2.0)

        ax.xaxis.set_major_locator(FixedLocator([0.0, 0.5, 1.0, 1.5, 2.0]))
        ax.xaxis.set_minor_locator(FixedLocator([0.25, 0.75, 1.25, 1.75]))
        if is_top:
            ax.set_xticklabels([])
            ax.yaxis.set_major_locator(FixedLocator([0.5, 1.0, 1.5, 2.0]))
            ax.set_yticklabels(["0.5", "1.0", "1.5", "2.0"])
            ax.yaxis.set_minor_locator(FixedLocator([0.25, 0.75, 1.25, 1.75]))
        else:
            ax.set_xticklabels(["0", "0.5", "1.0", "1.5", "2.0"])
            ax.yaxis.set_major_locator(FixedLocator([0.0, 0.5, 1.0, 1.5, 2.0]))
            ax.set_yticklabels(["0", "0.5", "1.0", "1.5", "2.0"])
            ax.yaxis.set_minor_locator(FixedLocator([0.25, 0.75, 1.25, 1.75]))

        ax.tick_params(
            axis="both", which="major", direction="out",
            length=5.8, width=0.9, colors="#111111", labelsize=12.0, pad=5,
        )
        ax.tick_params(
            axis="both", which="minor", direction="out",
            length=3.4, width=0.75, colors="#111111",
        )
        ax.set_ylabel(r"$q_z\ (\mathrm{\AA^{-1}})$", fontsize=13.5, labelpad=10, color="#111111")

    # Configure colorbars
    for cax, im in [(cax_d, im_d), (cax_e, im_e)]:
        cb = fig.colorbar(im, cax=cax)
        cb.set_ticks([2.9, 3.0, 3.1, 3.2, 3.3])
        cb.set_ticklabels(["2.9", "3.0", "3.1", "3.2", "3.3"])
        cb.outline.set_linewidth(0.65)
        cb.outline.set_edgecolor("#111111")
        cb.ax.tick_params(
            axis="y", which="major", direction="out",
            length=0, width=0, colors="#111111", labelsize=12.0, pad=5,
        )
        cb.set_label("对数强度 (a.u.)", rotation=-90, va="bottom", fontsize=13.5, labelpad=17, color="#111111")

    # In-panel Chinese labels (localized & desensitized)
    ax_d.text(
        1.91, 1.91, "单层膜", color="#FFFFFF", fontsize=13.0,
        ha="right", va="top",
        path_effects=[pe.withStroke(linewidth=1.4, foreground=(0.0, 0.0, 0.0, 0.25))],
    )
    ax_e.text(
        1.90, 1.91, "双层膜", color="#FFFFFF", fontsize=13.0,
        ha="right", va="top",
        path_effects=[pe.withStroke(linewidth=1.8, foreground=(0.0, 0.0, 0.0, 0.35))],
    )

    # Panel d OOP and IP directional callouts + arrows
    ax_d.text(
        0.37, 0.23, "面外峰", color="#111111", fontsize=11.5,
        ha="center", va="center",
    )
    ax_d.annotate(
        "", xy=(0.11, 0.365), xytext=(0.45, 0.365),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.25, mutation_scale=11, shrinkA=0, shrinkB=0),
    )

    ax_d.text(
        1.34, 0.255, "面内峰", color="#111111", fontsize=11.5,
        ha="center", va="center",
    )
    ax_d.annotate(
        "", xy=(1.51, 0.145), xytext=(1.17, 0.145),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.25, mutation_scale=11, shrinkA=0, shrinkB=0),
    )

    # Panel labels d and e
    fig.text(0.082, 0.925, "d", fontsize=17.5, fontweight="bold", ha="left", va="center", color="#000000")
    fig.text(0.082, 0.482, "e", fontsize=17.5, fontweight="bold", ha="left", va="center", color="#000000")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    # Use fixed exact canvas (no bbox_inches="tight" shifting margins) while preserving crisp white background
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    make_figure(out_path)
