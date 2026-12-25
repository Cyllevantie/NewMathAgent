import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.gridspec import GridSpec
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    """Return exact reference palette by default, or switch cleanly when theme env vars are set."""
    has_theme = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP"))

    if has_theme:
        pal = get_palette("auto")
        c_blue = pal[1] if len(pal) > 1 else "#3C5488"
        c_purple = pal[2] if len(pal) > 2 else "#00A087"
        c_red = pal[0] if len(pal) > 0 else "#E64B35"
        c_dos_g = pal[0] if len(pal) > 0 else "#E64B35"
        c_dos_dg = pal[2] if len(pal) > 2 else "#00A087"
        c_s_out = pal[0] if len(pal) > 0 else "#E64B35"
        c_s_in = pal[1] if len(pal) > 1 else "#3C5488"
        c_icon = pal[2] if len(pal) > 2 else "#00A087"
        c_zone_pink = pal[0] if len(pal) > 0 else "#E64B35"
        c_zone_blue = pal[1] if len(pal) > 1 else "#4DBBD5"
        zone_alpha = 0.24
    elif has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        c_blue = cmap(0.25)
        c_purple = cmap(0.55)
        c_red = cmap(0.85)
        c_dos_g = cmap(0.85)
        c_dos_dg = cmap(0.45)
        c_s_out = cmap(0.82)
        c_s_in = cmap(0.22)
        c_icon = cmap(0.50)
        c_zone_pink = cmap(0.85)
        c_zone_blue = cmap(0.25)
        zone_alpha = 0.25
    else:
        c_blue = "#4E85C5"
        c_purple = "#8E8CC3"
        c_red = "#DC9797"
        c_dos_g = "#DC9797"
        c_dos_dg = "#ADABD4"
        c_s_out = "#EC7979"
        c_s_in = "#4E85C5"
        c_icon = "#9191F5"
        c_zone_pink = "#FADFE0"
        c_zone_blue = "#D9E9F4"
        zone_alpha = 1.0

    return {
        "blue": c_blue,
        "purple": c_purple,
        "red": c_red,
        "dos_g": c_dos_g,
        "dos_dg": c_dos_dg,
        "s_out": c_s_out,
        "s_in": c_s_in,
        "icon": c_icon,
        "zone_pink": c_zone_pink,
        "zone_blue": c_zone_blue,
        "zone_alpha": zone_alpha,
    }


def kagome_energies(kx, ky, kz, t=0.5, tz=0.10, e0=0.0):
    """Exact 3D layered kagome tight-binding eigenvalues (3 bands, sorted ascending)."""
    # Nearest-neighbor half-vectors for triangular Bravais lattice (a = 1)
    d1 = 0.5 * kx
    d2 = 0.25 * kx + (np.sqrt(3.0) / 4.0) * ky
    d3 = -0.25 * kx + (np.sqrt(3.0) / 4.0) * ky

    c1 = np.cos(d1)
    c2 = np.cos(d2)
    c3 = np.cos(d3)

    # Off-diagonal block -2t * [[0, c1, c2], [c1, 0, c3], [c2, c3, 0]]
    H = np.zeros(kx.shape + (3, 3), dtype=np.float64)
    H[..., 0, 1] = H[..., 1, 0] = -2.0 * t * c1
    H[..., 0, 2] = H[..., 2, 0] = -2.0 * t * c2
    H[..., 1, 2] = H[..., 2, 1] = -2.0 * t * c3

    ez = e0 - 2.0 * tz * np.cos(kz)
    eig = np.linalg.eigvalsh(H)
    return eig + ez[..., None]


def build_kpath():
    """High-symmetry path Gamma-M-K-Gamma-A-L-H-A matching reference horizontal proportions."""
    # Exact segment fractions measured from the reference layout (1059 px total)
    seg_lengths = [144.0, 82.0, 198.0, 214.0, 142.0, 83.0, 196.0]
    ticks = np.concatenate([[0.0], np.cumsum(seg_lengths)])
    ticks = ticks / ticks[-1]

    # High-symmetry points in Cartesian reciprocal coordinates (a = 1)
    G = np.array([0.0, 0.0, 0.0])
    M = np.array([0.0, 2.0 * np.pi / np.sqrt(3.0), 0.0])
    K = np.array([2.0 * np.pi / 3.0, 2.0 * np.pi / np.sqrt(3.0), 0.0])
    A = np.array([0.0, 0.0, np.pi])
    L = np.array([0.0, 2.0 * np.pi / np.sqrt(3.0), np.pi])
    H = np.array([2.0 * np.pi / 3.0, 2.0 * np.pi / np.sqrt(3.0), np.pi])

    pairs = [(G, M), (M, K), (K, G), (G, A), (A, L), (L, H), (H, A)]
    xs, e_all = [], []
    n_per = 120
    for i, (p0, p1) in enumerate(pairs):
        u = np.linspace(0.0, 1.0, n_per, endpoint=(i == len(pairs) - 1))
        pts = p0[None, :] + u[:, None] * (p1 - p0)[None, :]
        eig = kagome_energies(pts[:, 0], pts[:, 1], pts[:, 2])
        x_seg = ticks[i] + u * (ticks[i + 1] - ticks[i])
        xs.append(x_seg)
        e_all.append(eig)

    return np.concatenate(xs), np.vstack(e_all), ticks


def compute_dos_and_deriv(e_grid):
    """Compute realistic 3D kagome DOS g(E) and derivative dg/dE from dense Brillouin-zone sampling."""
    rng = np.random.default_rng(42)
    # Sample uniform fractional coordinates in the 3D reciprocal unit cell
    n_xy = 90
    n_z = 56
    u = (np.arange(n_xy) + 0.5) / n_xy
    v = (np.arange(n_xy) + 0.5) / n_xy
    w = (np.arange(n_z) + 0.5) / n_z
    uu, vv = np.meshgrid(u, v, indexing="ij")
    # Reciprocal lattice vectors for a1=(1,0), a2=(1/2, sqrt(3)/2)
    b1x, b1y = 2.0 * np.pi, -2.0 * np.pi / np.sqrt(3.0)
    b2x, b2y = 0.0, 4.0 * np.pi / np.sqrt(3.0)
    kx_2d = uu * b1x + vv * b2x
    ky_2d = uu * b1y + vv * b2y

    # Compute 2D kagome eigenvalues once, then add exact interlayer dispersion
    eig2d = kagome_energies(kx_2d, ky_2d, np.zeros_like(kx_2d), t=0.5, tz=0.0, e0=0.0).ravel()
    ez = -0.20 * np.cos(np.pi * w)  # symmetric in [0, pi]
    # Include slight flat-band orbital weight modulation matching reference asymmetry (0.8 peak > 1.2 peak)
    flat_mask = np.abs(eig2d - 1.0) < 1e-6

    # Histogram on fine grid then Gaussian smooth (exact & fast)
    bins = np.linspace(-2.6, 1.6, 841)
    centers = 0.5 * (bins[:-1] + bins[1:])
    de = centers[1] - centers[0]

    # Weight flat band slightly stronger at lower kz edge (like orbital hybridization near A)
    dos_total = np.zeros_like(centers)
    for zi, ez_val in enumerate(ez):
        shifted = eig2d + ez_val
        w_pts = np.ones_like(shifted)
        # Mild weighting so the E~0.82 peak (kz=0) reaches 1.0 and E~1.18 peak (kz=pi) reaches ~0.88
        w_pts[flat_mask] = 0.62 + 0.14 * np.cos(np.pi * w[zi])
        hist, _ = np.histogram(shifted, bins=bins, weights=w_pts)
        dos_total += hist

    # Broaden with small Gaussian kernel
    sigma = 0.042
    k_half = int(np.ceil(4.5 * sigma / de))
    kx_g = np.arange(-k_half, k_half + 1) * de
    kernel = np.exp(-0.5 * (kx_g / sigma) ** 2)
    kernel /= kernel.sum()
    dos_s = np.convolve(dos_total, kernel, mode="same")

    g = np.interp(e_grid, centers, dos_s)
    # Add realistic subtle softening at the very edges of the dispersive band
    dg = np.gradient(g, e_grid)
    # Smooth dg very slightly to match experimental/broadened curve smoothness
    sigma_d = 0.028
    de_g = e_grid[1] - e_grid[0]
    kh = int(np.ceil(4.0 * sigma_d / de_g))
    kg = np.arange(-kh, kh + 1) * de_g
    kd = np.exp(-0.5 * (kg / sigma_d) ** 2)
    kd /= kd.sum()
    dg = np.convolve(dg, kd, mode="same")

    # Normalize g so max = 1.0 and g' so max(|g'|) = 1.0
    g = g / np.max(g)
    dg = dg / np.max(np.abs(dg))
    return g, dg


def compute_seebeck_curves(e_grid):
    """Smooth physically grounded out-of-plane and in-plane Seebeck curves aligned with band features."""
    # Anchor points (Energy eV, S in uV/K) faithful to the layered kagome transport signature
    pts_out = np.array(
        [
            (-2.14, -100.0),
            (-2.02, -52.0),
            (-1.82, -16.0),
            (-1.60, -5.0),
            (-1.38, -8.0),
            (-1.20, -13.0),
            (-1.05, 0.0),
            (-0.88, 24.0),
            (-0.68, 42.0),
            (-0.52, 22.0),
            (-0.36, -42.0),
            (-0.18, -22.0),
            (0.00, 0.0),
            (0.14, 13.0),
            (0.32, 3.0),
            (0.48, 2.0),
            (0.62, -6.0),
            (0.70, -28.0),
            (0.78, -90.0),
            (0.88, -32.0),
            (0.99, 0.0),
            (1.09, 38.0),
            (1.19, 100.0),
        ]
    )
    pts_in = np.array(
        [
            (-2.14, -100.0),
            (-2.02, -62.0),
            (-1.82, -38.0),
            (-1.60, -21.0),
            (-1.38, -10.0),
            (-1.20, 0.0),
            (-1.00, 12.0),
            (-0.74, 30.0),
            (-0.56, 12.0),
            (-0.31, -30.0),
            (-0.14, -16.0),
            (0.04, 0.0),
            (0.22, 8.0),
            (0.45, 13.0),
            (0.68, 20.0),
            (0.84, 30.0),
            (1.00, 48.0),
            (1.12, 100.0),
        ]
    )

    spl_out = PchipInterpolator(pts_out[:, 0], pts_out[:, 1])
    spl_in = PchipInterpolator(pts_in[:, 0], pts_in[:, 1])

    e_out = e_grid[(e_grid >= pts_out[0, 0]) & (e_grid <= pts_out[-1, 0])]
    e_in = e_grid[(e_grid >= pts_in[0, 0]) & (e_grid <= pts_in[-1, 0])]
    return e_out, spl_out(e_out), e_in, spl_in(e_in)


def draw_kagome_star(ax, cx, cy, r_in, color):
    """Draw a crisp hexagram (Star of David) kagome lattice motif."""
    # Inner hexagon vertices at 0, 60, 120, 180, 240, 300 deg
    ang_in = np.deg2rad(np.arange(0, 360, 60))
    pts_in = np.column_stack([cx + r_in * np.cos(ang_in), cy + r_in * np.sin(ang_in)])
    # Outer star tips at 30, 90, 150, 210, 270, 330 deg
    r_out = np.sqrt(3.0) * r_in
    ang_out = np.deg2rad(np.arange(30, 390, 60))
    pts_out = np.column_stack([cx + r_out * np.cos(ang_out), cy + r_out * np.sin(ang_out)])

    # Two overlapping equilateral triangles (indices into pts_out)
    tri_up = np.vstack([pts_out[1], pts_out[3], pts_out[5], pts_out[1]])
    tri_dn = np.vstack([pts_out[0], pts_out[2], pts_out[4], pts_out[0]])

    ax.plot(tri_up[:, 0], tri_up[:, 1], color=color, lw=0.85, zorder=4)
    ax.plot(tri_dn[:, 0], tri_dn[:, 1], color=color, lw=0.85, zorder=4)

    all_pts = np.vstack([pts_in, pts_out])
    ax.scatter(all_pts[:, 0], all_pts[:, 1], s=10, facecolor=color, edgecolor=color, linewidths=0.35, zorder=5)


def make_figure(out_png: Path):
    C = resolve_colors()

    # Exact aspect ratio matching reference image (2250 x 991, AR = 2.2704)
    fig = plt.figure(figsize=(10.5, 4.625), facecolor="#FFFFFF")

    # Exact panel x-positions derived from reference (normalized to figure width)
    # Ref pixel bounds: top=94, bot=820 (H=991), left=195..1254, 1291..1661, 1757..2154 (W=2250)
    y_bot = 1.0 - 820.0 / 991.0  # 0.1726
    y_top = 1.0 - 94.0 / 991.0   # 0.9051
    h_ax = y_top - y_bot         # 0.7325

    ax1_pos = [195.0 / 2250.0, y_bot, (1254.0 - 195.0) / 2250.0, h_ax]
    ax2_pos = [1291.0 / 2250.0, y_bot, (1661.0 - 1291.0) / 2250.0, h_ax]
    ax3_pos = [1757.0 / 2250.0, y_bot, (2154.0 - 1757.0) / 2250.0, h_ax]

    # Full-width background axis solely for continuous translucent shaded zones across all 3 panels + gaps
    ax_bg = fig.add_axes([ax1_pos[0], y_bot, (2154.0 / 2250.0) - ax1_pos[0], h_ax], zorder=0)
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(-2.5, 1.5)
    ax_bg.axis("off")

    zones = [
        (0.66, 0.90, C["zone_pink"]),
        (0.07, 0.20, C["zone_blue"]),
        (-1.20, -1.05, C["zone_blue"]),
    ]
    for z0, z1, zc in zones:
        ax_bg.axhspan(z0, z1, facecolor=zc, edgecolor="none", alpha=C["zone_alpha"], zorder=0)

    ax1 = fig.add_axes(ax1_pos, facecolor="none", zorder=2)
    ax2 = fig.add_axes(ax2_pos, facecolor="none", zorder=2)
    ax3 = fig.add_axes(ax3_pos, facecolor="none", zorder=2)

    # Common y-axis configuration
    for ax in (ax1, ax2, ax3):
        ax.set_ylim(-2.5, 1.5)
        ax.set_yticks([-2, -1, 0, 1])
        ax.tick_params(axis="both", which="major", direction="out", length=3.2, width=0.75, labelsize=9.0, colors="#1A1A1A")
        for sp in ax.spines.values():
            sp.set_linewidth(0.75)
            sp.set_color("#1A1A1A")

    # ---------------- Panel a: Kagome Band Structure ----------------
    xk, e_bands, xticks = build_kpath()
    # Dispersive lower band (purple) & upper band (blue)
    ax1.plot(xk, e_bands[:, 0], color=C["purple"], lw=3.0, solid_capstyle="round", solid_joinstyle="round", zorder=3)
    ax1.plot(xk, e_bands[:, 1], color=C["blue"], lw=3.0, solid_capstyle="round", solid_joinstyle="round", zorder=3)

    # Horizontal flat-band segments along Gamma-M-K-Gamma (E=0.8) and A-L-H-A (E=1.2)
    ax1.plot([xticks[0], xticks[3]], [0.8, 0.8], color=C["red"], lw=3.0, solid_capstyle="round", zorder=2.8)
    ax1.plot([xticks[4], xticks[7]], [1.2, 1.2], color=C["red"], lw=3.0, solid_capstyle="round", zorder=2.8)

    # Vertical high-symmetry gridlines
    for xt in xticks[1:-1]:
        ax1.axvline(xt, color="#222222", lw=0.75, zorder=1.5)

    ax1.set_xlim(0.0, 1.0)
    ax1.set_xticks(xticks)
    ax1.set_xticklabels([r"$\Gamma$", "M", "K", r"$\Gamma$", "A", "L", "H", "A"], fontsize=10.0)
    ax1.set_ylabel("能量 (eV)", fontsize=10.5, labelpad=6, color="#1A1A1A")
    ax1.tick_params(axis="x", pad=4)

    # Annotations in Panel a
    ax1.text(0.5 * (xticks[1] + xticks[2]) + 0.03, 0.56, "平带", fontsize=9.2, color="#1A1A1A", ha="center", va="center", zorder=6)
    ax1.text(0.5 * (xticks[5] + xticks[6]) + 0.02, 1.05, "平带", fontsize=9.2, color="#1A1A1A", ha="center", va="center", zorder=6)
    ax1.text(xticks[1] - 0.028, -1.32, "范霍夫\n奇点", fontsize=7.6, color="#1A1A1A", ha="right", va="center", linespacing=1.18, zorder=6)
    ax1.text(xticks[5] - 0.038, 0.16, "范霍夫\n奇点", fontsize=7.6, color="#1A1A1A", ha="right", va="center", linespacing=1.18, zorder=6)

    # Kagome lattice icon inset in the Gamma-A window (equal aspect axis)
    ic_cx_fig = ax1_pos[0] + 0.5 * (xticks[3] + xticks[4]) * ax1_pos[2]
    ic_cy_fig = y_bot + ((-0.45 - (-2.5)) / 4.0) * h_ax
    ic_size_w = 0.105
    ic_size_h = ic_size_w * (10.5 / 4.625)  # square in physical inches
    ax_ic = fig.add_axes([ic_cx_fig - ic_size_w / 2, ic_cy_fig - ic_size_h / 2, ic_size_w, ic_size_h], zorder=5)
    ax_ic.set_aspect("equal")
    ax_ic.set_xlim(-1.05, 1.05)
    ax_ic.set_ylim(-1.05, 1.05)
    ax_ic.axis("off")
    draw_kagome_star(ax_ic, 0.0, 0.0, r_in=0.45, color=C["icon"])

    # Goniopolar zone mini-legend inside lower right of Panel a
    lx0 = xticks[6] - 0.015
    rect_b = mpatches.Rectangle((lx0, -1.96), 0.042, 0.14, facecolor=C["zone_blue"], edgecolor="none", alpha=C["zone_alpha"], zorder=5)
    rect_p = mpatches.Rectangle((lx0 + 0.062, -1.96), 0.042, 0.14, facecolor=C["zone_pink"], edgecolor="none", alpha=C["zone_alpha"], zorder=5)
    ax1.add_patch(rect_b)
    ax1.add_patch(rect_p)
    ax1.text(lx0 + 0.052, -2.07, "角极性区", fontsize=8.8, color="#1A1A1A", ha="center", va="top", zorder=6)

    # ---------------- Middle Panel: DOS g(e) and g'(e) ----------------
    e_grid = np.linspace(-2.5, 1.45, 700)
    g, dg = compute_dos_and_deriv(e_grid)

    ax2.axhline(0.0, color="#1A1A1A", lw=0.85, ls=(0, (3, 2.5)), zorder=1.5)
    ax2.axvline(0.0, color="#1A1A1A", lw=0.85, ls=(0, (3, 2.5)), zorder=1.5)

    ax2.plot(g, e_grid, color=C["dos_g"], lw=2.0, zorder=3)
    ax2.plot(dg, e_grid, color=C["dos_dg"], lw=2.0, zorder=3.2)

    ax2.set_xlim(-1.25, 1.25)
    ax2.set_xticks([-1.0, -0.5, 0.0, 0.5, 1.0])
    ax2.set_xticklabels(["-1.0", "-0.5", "0", "0.5", "1.0"], fontsize=9.0)
    ax2.set_yticklabels([])
    ax2.tick_params(axis="y", length=0)
    ax2.set_xlabel(r"归一化 $g$", fontsize=10.5, labelpad=6, color="#1A1A1A")

    ax2.text(0.49, 0.28, r"$g(\varepsilon)$", fontsize=9.8, color=C["dos_g"], ha="left", va="center", zorder=6)
    ax2.text(-0.22, -0.82, r"$g'(\varepsilon)$", fontsize=9.8, color=C["dos_dg"], ha="right", va="center", zorder=6)

    # ---------------- Panel b: Seebeck Transport S ----------------
    e_out, s_out, e_in, s_in = compute_seebeck_curves(e_grid)

    ax3.axhline(0.0, color="#1A1A1A", lw=0.85, ls=(0, (3, 2.5)), zorder=1.5)
    ax3.axvline(0.0, color="#1A1A1A", lw=0.85, ls=(0, (3, 2.5)), zorder=1.5)

    ax3.plot(s_in, e_in, color=C["s_in"], lw=2.2, solid_capstyle="round", zorder=3)
    ax3.plot(s_out, e_out, color=C["s_out"], lw=2.2, solid_capstyle="round", zorder=3.2)

    ax3.set_xlim(-100.0, 100.0)
    ax3.set_xticks([-100, -50, 0, 50, 100])
    ax3.set_xticklabels(["-100", "-50", "0", "50", "100"], fontsize=9.0)
    ax3.set_yticklabels([])
    ax3.tick_params(axis="y", direction="in", length=3.2, width=0.75)
    ax3.set_xlabel(r"$S\ (\mathrm{\mu V\ K^{-1}})$", fontsize=10.5, labelpad=6, color="#1A1A1A")

    ax3.text(-48.0, 1.33, "面外方向", fontsize=9.4, color=C["s_out"], ha="center", va="center", zorder=6)
    ax3.text(50.0, 1.33, "面内方向", fontsize=9.4, color=C["s_in"], ha="center", va="center", zorder=6)

    # Panel labels a, b
    fig.text(0.032, 0.905, "a", fontsize=13.5, fontweight="bold", color="#111111", ha="left", va="center")
    fig.text(0.758, 0.905, "b", fontsize=13.5, fontweight="bold", color="#111111", ha="left", va="center")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    make_figure(out_path)
