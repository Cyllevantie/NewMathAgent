import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import FancyArrowPatch
import numpy as np
from scipy.interpolate import make_interp_spline
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _make_default_stage_cmap():
    stops = [
        (0.00, "#05264F"),
        (0.16, "#1E66AC"),
        (0.34, "#67A9CF"),
        (0.49, "#E6EEF2"),
        (0.56, "#F7E6DF"),
        (0.70, "#EF8A62"),
        (0.86, "#B2182B"),
        (1.00, "#5C0018"),
    ]
    return LinearSegmentedColormap.from_list("stage_rdbu_pub", stops)


def _sample_truncated_gaussian(rng, n, center, cov, clip_fn=None):
    pts = []
    batch = max(n * 2, 200)
    while len(pts) < n:
        cand = rng.multivariate_normal(center, cov, size=batch)
        if clip_fn is not None:
            mask = clip_fn(cand[:, 0], cand[:, 1])
            cand = cand[mask]
        pts.extend(cand.tolist())
    return np.asarray(pts[:n], dtype=float)


def _generate_manifold(seed=242):
    rng = np.random.default_rng(seed)

    # Outer envelope helper for left main lobe (organic kidney/teardrop shape)
    def in_left_lobe(x, y):
        # Curved crescent boundary matching reference silhouette
        cx, cy = 0.255, 0.565
        dx = (x - cx) / 0.215
        dy = (y - cy) / 0.305
        r2 = dx * dx + dy * dy
        # Flatten bottom slightly and notch left-bottom gently
        bottom_cut = y > 0.24 + 0.045 * np.exp(-((x - 0.14) / 0.07) ** 2)
        top_cut = y < 0.875 - 0.25 * ((x - 0.26) / 0.24) ** 2
        right_cut = x < 0.445 + 0.03 * np.sin((y - 0.45) * 6.0)
        return (r2 < 1.05) & bottom_cut & top_cut & right_cut

    # 1. Left lobe core purple (largest dense mass)
    core_purple = _sample_truncated_gaussian(
        rng, 1650, [0.235, 0.525], [[0.0085, 0.0018], [0.0018, 0.0145]], in_left_lobe
    )
    # Denser tuft in lower-left/mid-left
    tuft_purple = _sample_truncated_gaussian(
        rng, 420, [0.205, 0.365], [[0.0022, 0.0005], [0.0005, 0.0028]],
        lambda x, y: (y > 0.235) & (y < 0.48) & (x > 0.10) & (x < 0.32)
    )
    # Extra inner purple density near right center of left lobe
    inner_purple = _sample_truncated_gaussian(
        rng, 480, [0.335, 0.575], [[0.0038, 0.0008], [0.0008, 0.0055]], in_left_lobe
    )

    # 2. Outer-left bright blue crescent
    left_blue = _sample_truncated_gaussian(
        rng, 680, [0.105, 0.575], [[0.0014, 0.0007], [0.0007, 0.0155]],
        lambda x, y: in_left_lobe(x, y) & (x < 0.20 + 0.03 * (y - 0.55)) & (x > 0.045)
    )
    # Lower-left blue-violet edge strip
    low_blue = _sample_truncated_gaussian(
        rng, 220, [0.125, 0.365], [[0.0011, -0.0003], [-0.0003, 0.0032]],
        lambda x, y: (x > 0.055) & (x < 0.20) & (y > 0.265) & (y < 0.48)
    )

    # 3. Top-left indigo/periwinkle cap (BAM_FOLR2^high)
    top_indigo = _sample_truncated_gaussian(
        rng, 650, [0.255, 0.765], [[0.0055, -0.0005], [-0.0005, 0.0026]],
        lambda x, y: in_left_lobe(x, y) & (y > 0.64) & (x > 0.10) & (x < 0.43)
    )

    # 4. Central sparse bridge (lavender + lilac + sparse coral)
    t_br = rng.uniform(0.0, 1.0, 460)
    bx = 0.36 + 0.37 * t_br + rng.normal(0, 0.042, 460)
    by = 0.56 + 0.08 * np.sin(t_br * np.pi * 0.9) + rng.normal(0, 0.098 * (1.0 - 0.25 * t_br), 460)
    keep_br = (by > 0.38 + 0.10 * t_br) & (by < 0.79 - 0.05 * (t_br - 0.2) ** 2)
    bridge_pts = np.column_stack([bx[keep_br], by[keep_br]])

    # 5. Upper-right orange transition cluster (MG)
    mg_orange = _sample_truncated_gaussian(
        rng, 195, [0.685, 0.675], [[0.0022, -0.0006], [-0.0006, 0.0022]],
        lambda x, y: (x > 0.54) & (x < 0.79) & (y > 0.54) & (y < 0.77)
    )
    # Small lower MG orange patch
    mg_orange_low = _sample_truncated_gaussian(
        rng, 75, [0.765, 0.615], [[0.0009, 0.0001], [0.0001, 0.0014]],
        lambda x, y: (x > 0.69) & (x < 0.83) & (y > 0.52) & (y < 0.69)
    )

    # 6. Upper-right green tip (MG_CD11c)
    t_g = rng.beta(1.8, 1.4, 240)
    gx = 0.705 + 0.082 * t_g + rng.normal(0, 0.022 * (1.0 - 0.55 * t_g), 240)
    gy = 0.685 + 0.092 * t_g + rng.normal(0, 0.024 * (1.0 - 0.50 * t_g), 240)
    mg_green = np.column_stack([gx, gy])
    mg_green_halo = _sample_truncated_gaussian(
        rng, 85, [0.765, 0.685], [[0.0012, 0.0003], [0.0003, 0.0014]],
        lambda x, y: (x > 0.69) & (x < 0.84) & (y > 0.58) & (y < 0.77)
    )

    # 7. Lower-right tapering tail (Pre_MAC)
    n_tail = 380
    s = rng.beta(1.15, 0.95, n_tail)
    tx_c = 0.768 + 0.158 * s
    ty_c = 0.615 - 0.445 * s
    spread_x = 0.042 * (1.0 - 0.60 * s)
    tx = tx_c + rng.normal(0, spread_x, n_tail)
    ty = ty_c + rng.normal(0, 0.022, n_tail)
    tail_red = np.column_stack([tx, ty])

    # Small sparse scattering connecting upper tail, lower bridge cavity, and orange/green region
    bridge_red = _sample_truncated_gaussian(
        rng, 105, [0.685, 0.545], [[0.0085, -0.0020], [-0.0020, 0.0050]],
        lambda x, y: (x > 0.47) & (x < 0.84) & (y > 0.38) & (y < 0.71)
    )

    # Assign cluster integer IDs:
    # 0: left_blue, 1: top_indigo, 2: core_purple, 3: bridge_lav,
    # 4: mg_orange, 5: mg_green, 6: tail_red
    groups = [
        (np.vstack([left_blue, low_blue]), 0),
        (top_indigo, 1),
        (np.vstack([core_purple, tuft_purple, inner_purple]), 2),
        (bridge_pts, 3),
        (np.vstack([mg_orange, mg_orange_low]), 4),
        (np.vstack([mg_green, mg_green_halo]), 5),
        (np.vstack([tail_red, bridge_red]), 6),
    ]

    all_xy = np.vstack([g[0] for g in groups])
    all_cid = np.concatenate([np.full(len(g[0]), g[1], dtype=int) for g in groups])

    # Add subtle local color mixing inside left lobe and bridge for realism
    x, y = all_xy[:, 0], all_xy[:, 1]
    stage = np.zeros(len(all_xy), dtype=float)

    # Stage/PCW continuous values matching right panel distribution (range ~6.8 to 20.8)
    for i in range(len(all_xy)):
        xi, yi, ci = x[i], y[i], all_cid[i]
        if ci in (0, 1, 2):
            # Left lobe: strongly mature (17.5 - 21.0) in core/right, with blue/pale specks near far-left edge & bottom
            if xi < 0.145 and rng.random() < 0.34:
                stage[i] = rng.uniform(7.5, 14.5)
            elif xi > 0.34 and rng.random() < 0.38:
                stage[i] = rng.uniform(14.5, 17.8)
            elif yi < 0.33 and rng.random() < 0.30:
                stage[i] = rng.uniform(8.0, 15.0)
            else:
                stage[i] = rng.normal(19.4, 1.15)
        elif ci == 3:
            # Bridge: broad heterogeneous mixture across 7.5 - 20.5
            r = rng.random()
            if r < 0.42:
                stage[i] = rng.uniform(7.6, 13.0)
            elif r < 0.65:
                stage[i] = rng.uniform(13.0, 16.5)
            else:
                stage[i] = rng.uniform(16.5, 20.4)
        elif ci in (4, 5):
            # Upper-right MG / MG_CD11c: mostly red/coral mixed with blue
            r = rng.random()
            if r < 0.25:
                stage[i] = rng.uniform(8.0, 12.8)
            elif r < 0.55:
                stage[i] = rng.uniform(14.5, 17.8)
            else:
                stage[i] = rng.uniform(17.8, 20.5)
        else:
            # Pre_MAC tail: mixed young blue + intermediate coral/peach
            r = rng.random()
            if r < 0.32:
                stage[i] = rng.uniform(7.2, 11.8)
            elif r < 0.55:
                stage[i] = rng.uniform(11.8, 15.2)
            else:
                stage[i] = rng.uniform(15.2, 18.8)

    stage = np.clip(stage, 6.8, 20.8)

    # Shuffle draw order slightly inside the bridge & tail while keeping main lobe dense
    perm = rng.permutation(len(all_xy))
    return all_xy[perm], all_cid[perm], stage[perm]


def _build_velocity_field(xy, nx=72, ny=72):
    x1 = np.linspace(0.02, 0.98, nx)
    y1 = np.linspace(0.04, 0.92, ny)
    gx, gy = np.meshgrid(x1, y1)

    # Density mask via fast 2D histogram + Gaussian blur
    hist, _, _ = np.histogram2d(
        xy[:, 0], xy[:, 1], bins=[nx, ny], range=[[0.02, 0.98], [0.04, 0.92]]
    )
    dens = gaussian_filter(hist.T, sigma=1.9)
    dens_norm = dens / max(dens.max(), 1e-9)

    # Anchor vectors (x0, y0, vx, vy, sigma, weight) defining coherent pseudotime flow
    anchors = [
        # Lower tail moving up-left
        (0.91, 0.21, -0.38, 0.92, 0.11, 2.0),
        (0.85, 0.33, -0.40, 0.92, 0.12, 2.0),
        (0.80, 0.45, -0.46, 0.89, 0.11, 1.8),
        # Upper tail curving toward green tip (MG_CD11c)
        (0.79, 0.55, -0.22, 0.98, 0.08, 1.8),
        (0.76, 0.66, 0.05, 0.99, 0.08, 2.1),
        (0.77, 0.74, 0.22, 0.97, 0.07, 2.2),
        # Bridge sweeping left & slightly up
        (0.68, 0.52, -0.88, 0.47, 0.11, 1.7),
        (0.57, 0.60, -0.92, 0.39, 0.12, 1.8),
        (0.45, 0.68, -0.93, 0.36, 0.12, 1.8),
        (0.45, 0.78, -0.96, 0.22, 0.09, 1.4),
        # Upper-left peak (BAM_FOLR2^high)
        (0.35, 0.75, -0.78, 0.62, 0.10, 1.9),
        (0.28, 0.81, -0.68, 0.73, 0.09, 2.0),
        # Left lobe bifurcation arching smoothly left then downward
        (0.33, 0.61, -0.93, -0.18, 0.11, 1.7),
        (0.26, 0.62, -0.72, -0.69, 0.10, 1.9),
        (0.21, 0.52, -0.35, -0.94, 0.10, 2.1),
        (0.18, 0.39, -0.20, -0.98, 0.09, 1.8),
        # Lower-right of left lobe sweeping up-left into center-left
        (0.38, 0.48, -0.86, 0.51, 0.10, 1.6),
        (0.30, 0.42, -0.80, 0.60, 0.10, 1.5),
        # Far-left cerulean crescent flowing nearly straight down
        (0.11, 0.70, -0.22, -0.98, 0.08, 2.0),
        (0.09, 0.56, -0.05, -1.00, 0.08, 2.2),
        (0.11, 0.41, 0.12, -0.99, 0.08, 1.8),
    ]

    U = np.zeros_like(gx)
    V = np.zeros_like(gy)
    W = np.full_like(gx, 1e-6)
    for x0, y0, vx, vy, sig, wt in anchors:
        w = wt * np.exp(-((gx - x0) ** 2 + (gy - y0) ** 2) / (2.0 * sig * sig))
        U += w * vx
        V += w * vy
        W += w

    U /= W
    V /= W
    # Normalize speed gently so streamlines stay smooth and crisp
    spd = np.hypot(U, V)
    spd = np.where(spd < 1e-6, 1.0, spd)
    U /= spd
    V /= spd

    # Strict mask to keep streamlines inside populated manifold only
    mask = dens_norm < 0.048
    U_m = np.where(mask, np.nan, U)
    V_m = np.where(mask, np.nan, V)
    return x1, y1, U_m, V_m


def _smooth_curve(pts, n=120):
    pts = np.asarray(pts, dtype=float)
    t = np.linspace(0, 1, len(pts))
    t_new = np.linspace(0, 1, n)
    spl = make_interp_spline(t, pts, k=min(3, len(pts) - 1))
    return spl(t_new)


def _draw_trajectory_branch(ax, ctrl_pts, lw=2.9, arrow=False, color="#0A0A0A", zorder=8):
    curve = _smooth_curve(ctrl_pts, n=140)
    if arrow:
        ax.plot(curve[:-6, 0], curve[:-6, 1], color=color, lw=lw,
                solid_capstyle="round", solid_joinstyle="round", zorder=zorder)
        p_start = curve[-14]
        p_end = curve[-1]
        arr = FancyArrowPatch(
            posA=(p_start[0], p_start[1]),
            posB=(p_end[0], p_end[1]),
            arrowstyle="-|>,head_length=7.4,head_width=4.6",
            color=color,
            lw=lw * 0.82,
            mutation_scale=1.0,
            shrinkA=0,
            shrinkB=0,
            zorder=zorder + 1,
        )
        ax.add_patch(arr)
    else:
        ax.plot(curve[:, 0], curve[:, 1], color=color, lw=lw,
                solid_capstyle="round", solid_joinstyle="round", zorder=zorder)


def build_figure(out_png: Path):
    _pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    _custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    _cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    _use_recolor = bool(_pal_env or _custom_env)

    # Default faithful publication palette matching reference swatches
    default_cluster_colors = [
        "#2F86C6",  # 0: outer-left cerulean blue
        "#5D68B4",  # 1: top-left indigo/periwinkle (#676AAB family)
        "#8766B5",  # 2: core BAM violet-purple
        "#C4A5DB",  # 3: bridge soft lavender
        "#F29548",  # 4: MG warm orange
        "#2FA878",  # 5: MG_CD11c emerald green
        "#EA7278",  # 6: Pre_MAC coral-salmon red
    ]

    if _use_recolor:
        pal = get_palette("auto")
        if len(pal) < 7:
            pal = (list(pal) * 4)[:7]
        cluster_colors = list(pal[:7])
    else:
        cluster_colors = default_cluster_colors

    # Slight intra-cluster tonal variance so left scatter matches natural density shading
    rng_c = np.random.default_rng(77)
    xy, cid, stage = _generate_manifold(seed=242)

    base_rgb = np.array([matplotlib.colors.to_rgb(c) for c in cluster_colors])
    pt_rgb = base_rgb[cid].copy()

    # Add subtle luminance jitter + spatial gradient in left lobe (matches reference blue->indigo->purple)
    jitter = rng_c.normal(0.0, 0.045, size=(len(xy), 1))
    pt_rgb = np.clip(pt_rgb + jitter, 0.0, 1.0)

    if not _use_recolor:
        # Smoothly blend cerulean edge into violet core for natural look
        m_left = cid == 0
        blend_l = np.clip((xy[m_left, 0] - 0.08) / 0.14, 0.0, 1.0)[:, None]
        pt_rgb[m_left] = (1.0 - 0.45 * blend_l) * pt_rgb[m_left] + (0.45 * blend_l) * base_rgb[2]

        m_top = cid == 1
        blend_t = np.clip((xy[m_top, 1] - 0.66) / 0.18, 0.0, 1.0)[:, None]
        pt_rgb[m_top] = (1.0 - 0.35 * blend_t) * np.array(matplotlib.colors.to_rgb("#7A6CB8")) + (0.35 * blend_t) * np.array(matplotlib.colors.to_rgb("#4869B8"))

        # Occasional peach/pink specks inside bridge for authentic heterogeneity
        m_br = np.where(cid == 3)[0]
        r_br = rng_c.random(len(m_br))
        for k, idx in enumerate(m_br):
            if r_br[k] < 0.18:
                pt_rgb[idx] = np.clip(np.array(matplotlib.colors.to_rgb("#F4B168")) + rng_c.normal(0, 0.03, 3), 0, 1)
            elif r_br[k] < 0.32:
                pt_rgb[idx] = np.clip(np.array(matplotlib.colors.to_rgb("#EE999D")) + rng_c.normal(0, 0.03, 3), 0, 1)

    stage_cmap = plt.get_cmap(_cmap_env) if _cmap_env else _make_default_stage_cmap()
    stage_norm = Normalize(vmin=6.8, vmax=20.8)

    # Exact aspect ratio 652x449 = 1.452
    fig = plt.figure(figsize=(6.52, 4.49), facecolor="#FFFFFF")

    # Left panel (main square-ish box)
    ax_main = fig.add_axes([0.098, 0.128, 0.470, 0.668])
    ax_main.set_facecolor("#FFFFFF")
    ax_main.set_xlim(0.0, 1.0)
    ax_main.set_ylim(0.0, 1.0)
    ax_main.set_xticks([])
    ax_main.set_yticks([])
    for sp in ax_main.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.95)
        sp.set_color("#111111")

    # Render points on left panel (small translucent overlapping circles)
    ax_main.scatter(
        xy[:, 0], xy[:, 1],
        c=pt_rgb, s=10.5, alpha=0.50, linewidths=0, rasterized=False, zorder=2
    )

    # Fine velocity streamlines masked tightly inside manifold density
    x1, y1, U_m, V_m = _build_velocity_field(xy, nx=72, ny=72)
    ax_main.streamplot(
        x1, y1, U_m, V_m,
        density=2.05,
        color="#1A1A1A",
        linewidth=0.38,
        arrowsize=0.58,
        arrowstyle="-|>",
        minlength=0.045,
        zorder=4,
    )

    # Thick black smoothed trajectory curves (branching tree from Pre_MAC -> MG/MG_CD11c & BAM_FOLR2^high/low)
    # 1. Main trunk: tail bottom-right to branch point B1
    _draw_trajectory_branch(ax_main, [
        (0.900, 0.215), (0.850, 0.315), (0.802, 0.398), (0.768, 0.452)
    ], lw=2.7, arrow=False)
    # 2. Short right branch: B1 -> MG_CD11c tip
    _draw_trajectory_branch(ax_main, [
        (0.768, 0.452), (0.736, 0.542), (0.734, 0.632), (0.752, 0.708), (0.774, 0.765)
    ], lw=2.7, arrow=True)
    # 3. Long bridge branch: B1 -> B2
    _draw_trajectory_branch(ax_main, [
        (0.768, 0.452), (0.672, 0.505), (0.552, 0.545), (0.452, 0.610), (0.372, 0.672)
    ], lw=2.7, arrow=False)
    # 4. Upper-left branch: B2 -> BAM_FOLR2^high tip
    _draw_trajectory_branch(ax_main, [
        (0.372, 0.672), (0.348, 0.730), (0.305, 0.772), (0.258, 0.818)
    ], lw=2.7, arrow=True)
    # 5. Lower-left branch: B2 -> BAM_FOLR2^low lobe
    _draw_trajectory_branch(ax_main, [
        (0.372, 0.672), (0.312, 0.684), (0.256, 0.638), (0.214, 0.564), (0.194, 0.495)
    ], lw=2.7, arrow=True)

    # Labels inside left panel (domain-desensitized Chinese terminology with exact visual placement)
    halo = [pe.withStroke(linewidth=2.4, foreground="#FFFFFF", alpha=0.88)]
    ax_main.text(0.052, 0.900, r"簇群B_$S_2^{\mathrm{high}}$",
                 fontsize=9.8, color="#111111", ha="left", va="bottom",
                 path_effects=halo, zorder=12)
    ax_main.text(0.185, 0.175, r"簇群B_$S_2^{\mathrm{low}}$",
                 fontsize=9.8, color="#111111", ha="left", va="center",
                 path_effects=halo, zorder=12)
    ax_main.text(0.558, 0.832, r"簇群M_$C_1$",
                 fontsize=9.8, color="#111111", ha="left", va="bottom",
                 path_effects=halo, zorder=12)
    ax_main.text(0.618, 0.608, "簇群M",
                 fontsize=9.8, color="#111111", ha="center", va="center",
                 path_effects=halo, zorder=12)
    ax_main.text(0.635, 0.088, r"初始簇_$P_0$",
                 fontsize=9.8, color="#111111", ha="left", va="bottom",
                 path_effects=halo, zorder=12)

    # Axis titles & panel title
    ax_main.set_title("系统簇群流形", fontsize=11.0, color="#111111", pad=8.5)
    ax_main.set_ylabel("UMAP1", fontsize=10.5, color="#111111", labelpad=5.0)
    ax_main.set_xlabel("UMAP2", fontsize=10.5, color="#111111", labelpad=5.5)

    # Top-left bold panel letter 'b'
    fig.text(0.062, 0.858, "b", fontsize=22.0, fontweight="bold",
             fontfamily="DejaVu Sans", color="#000000", ha="left", va="bottom")

    # Right panel (frameless Stage/PCW scatter, same silhouette scaled down)
    ax_stage = fig.add_axes([0.585, 0.145, 0.272, 0.395])
    ax_stage.set_facecolor("#FFFFFF")
    ax_stage.set_xlim(0.01, 0.98)
    ax_stage.set_ylim(0.09, 0.91)
    ax_stage.axis("off")

    # Draw subset of points slightly crisper and solid for exact visual match
    rng_s = np.random.default_rng(108)
    keep_idx = rng_s.choice(len(xy), size=min(1850, len(xy)), replace=False)
    sc = ax_stage.scatter(
        xy[keep_idx, 0], xy[keep_idx, 1],
        c=stage[keep_idx], cmap=stage_cmap, norm=stage_norm,
        s=5.4, alpha=0.95, linewidths=0, rasterized=False, zorder=2
    )
    ax_stage.text(0.49, 0.945, "阶段 / 周期",
                  fontsize=10.2, color="#111111", ha="center", va="bottom",
                  transform=ax_stage.transAxes)

    # Vertical slender colorbar on the far right
    cax = fig.add_axes([0.876, 0.175, 0.015, 0.365])
    cb = fig.colorbar(sc, cax=cax)
    cb.set_ticks([7.5, 10.0, 12.5, 15.0, 17.5, 20.0])
    cb.set_ticklabels(["7.5", "10.0", "12.5", "15.0", "17.5", "20.0"])
    cb.ax.tick_params(labelsize=8.8, length=2.6, width=0.75, pad=3.5, color="#111111")
    cb.outline.set_linewidth(0.8)
    cb.outline.set_edgecolor("#111111")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.28, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
