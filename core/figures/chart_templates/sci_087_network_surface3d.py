import os
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Polygon, FancyArrowPatch, PathPatch
from matplotlib.path import Path as MplPath
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette, get_colormap


def setup_style():
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    use_custom = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_custom:
        pal = list(get_palette("auto"))
        c_ref = pal[0]
        c_alt = pal[1] if len(pal) > 1 else "#3C7C8A"
        c_acc = pal[2] if len(pal) > 2 else "#BD2938"
        c_sky = pal[3] if len(pal) > 3 else "#5CA4C4"
        c_dark = pal[4] if len(pal) > 4 else "#4B326D"
        c_soft = pal[5] if len(pal) > 5 else "#D4D5D9"
    else:
        # Exact colors sampled from 05362_nature-genetics_Fig1.png
        c_ref = "#4B326D"    # Deep purple (Reference / baseline)
        c_alt = "#3C8C8C"    # Teal-cyan (Alternate / perturbed)
        c_acc = "#C62828"    # Viewpoint red triangle
        c_sky = "#63A4D0"    # Openness signal blue
        c_dark = "#454852"   # Boundary constraint dark slate
        c_soft = "#D4D5D9"   # Neutral gray

    cmap_env = os.environ.get("NMA_FIG_CMAP")
    if cmap_env:
        try:
            cmap = get_colormap()
        except Exception:
            cmap = plt.get_cmap(cmap_env)
    else:
        # Classic Nature Genetics dark-purple -> indigo -> teal -> emerald -> bright yellow
        cmap = LinearSegmentedColormap.from_list(
            "natgen_contact",
            [
                (0.00, "#450656"),
                (0.16, "#43286F"),
                (0.35, "#31688E"),
                (0.56, "#26968A"),
                (0.76, "#5DC863"),
                (0.92, "#C8E020"),
                (1.00, "#FDE725"),
            ],
        )

    return {
        "ref": c_ref,
        "alt": c_alt,
        "acc": c_acc,
        "sky": c_sky,
        "dark": c_dark,
        "soft": c_soft,
        "cmap": cmap,
        "tint_blue": "#DCECF4",
        "tint_pink": "#F7DAE2",
        "tint_lime": "#EBF2DE",
        "tint_purple": "#DDD4EC",
        "tint_band": "#CBE6E8",
        "ink": "#1B1E24",
    }


def make_contact_matrix(n=150, mode="ref", seed=87):
    """Synthesize symmetric nanoscale contact association matrix with diagonal gap and periodic banding."""
    rng = np.random.default_rng(seed)
    idx = np.arange(n)
    x, y = np.meshgrid(idx, idx)
    c = (n - 1) / 2.0
    dx = x - c
    dy = y - c
    # Distance from main diagonal and perpendicular coordinate along diagonal
    d_perp = np.abs(x - y) / np.sqrt(2.0)
    d_along = np.abs((x + y) / 2.0 - c)
    r_center = np.hypot(dx, dy)

    # Central focal intensity (alternate/perturbed has stronger sub-window near-diagonal signal)
    if mode == "ref":
        main_band = 10.5 * np.exp(-((d_perp - 11.5) ** 2) / 38.0) * np.exp(-(d_along ** 2) / (2 * 26.0 ** 2))
        sub_band = 4.2 * np.exp(-((d_perp - 3.8) ** 2) / 14.0) * np.exp(-(d_along ** 2) / (2 * 16.0 ** 2))
        linker1 = 8.2 * np.exp(-((d_perp - 29.0) ** 2) / 32.0) * np.exp(-(d_along ** 2) / (2 * 30.0 ** 2))
        linker2 = 2.6 * np.exp(-((d_perp - 47.0) ** 2) / 48.0) * np.exp(-(d_along ** 2) / (2 * 34.0 ** 2))
        cross = 1.9 * (np.exp(-(dx ** 2) / 12.0) + np.exp(-(dy ** 2) / 12.0)) * np.exp(-(r_center ** 2) / (2 * 38.0 ** 2))
        base = 0.25 + 1.2 * np.exp(-(r_center ** 2) / (2 * 36.0 ** 2))
    else:
        main_band = 12.5 * np.exp(-((d_perp - 10.0) ** 2) / 56.0) * np.exp(-(d_along ** 2) / (2 * 28.0 ** 2))
        sub_band = 12.0 * np.exp(-((d_perp - 4.2) ** 2) / 18.0) * np.exp(-(d_along ** 2) / (2 * 22.0 ** 2))
        linker1 = 6.0 * np.exp(-((d_perp - 29.5) ** 2) / 40.0) * np.exp(-(d_along ** 2) / (2 * 29.0 ** 2))
        linker2 = 2.0 * np.exp(-((d_perp - 47.5) ** 2) / 56.0) * np.exp(-(d_along ** 2) / (2 * 32.0 ** 2))
        cross = 2.6 * (np.exp(-(dx ** 2) / 14.0) + np.exp(-(dy ** 2) / 14.0)) * np.exp(-(r_center ** 2) / (2 * 38.0 ** 2))
        base = 0.30 + 1.3 * np.exp(-(r_center ** 2) / (2 * 36.0 ** 2))

    lam = np.maximum(0.05, base + main_band + sub_band + linker1 + linker2 + cross)
    # Add fine stippled Poisson noise & diagonal symmetry
    mat = rng.poisson(lam).astype(float)
    mat = 0.5 * (mat + mat.T)

    # Diagonal self-contact exclusion groove (distinct dark purple line matching Nat Genet)
    mask_diag = np.abs(x - y) <= 1.2
    mask_groove = (np.abs(x - y) <= 2.2) & (d_along < 44) & (d_along > 6)
    mat[mask_diag] = 0.0
    mat[mask_groove] *= 0.15
    # Crisp bright center anchor pixel
    ci = n // 2
    mat[ci - 2:ci + 2, ci - 2:ci + 2] = np.clip(mat[ci - 2:ci + 2, ci - 2:ci + 2] + 9.0, 0, 20)
    return np.clip(mat, 0, 20)


def make_sparse_matrix(n=120, mode="ref", seed=108):
    """Synthesize sparse low-count interaction matrix (0-5 scale) for panel d."""
    rng = np.random.default_rng(seed)
    idx = np.arange(n)
    x, y = np.meshgrid(idx, idx)
    c = (n - 1) / 2.0
    dx, dy = x - c, y - c
    d_perp = np.abs(x - y) / np.sqrt(2.0)

    # Faint lattice striping characteristic of sparse ligation grids
    grid_x = 0.35 + 0.65 * (0.5 + 0.5 * np.sin(dx * 0.42)) ** 2
    grid_y = 0.35 + 0.65 * (0.5 + 0.5 * np.sin(dy * 0.42)) ** 2
    env = np.exp(-((dx ** 2 + dy ** 2) / (2 * 44.0 ** 2)))
    diag_hint = 1.4 * np.exp(-((d_perp - 9.0) ** 2) / 36.0) + 0.9 * np.exp(-((d_perp - 24.0) ** 2) / 48.0)

    if mode == "ref":
        prob = 0.022 + 0.19 * env * (0.55 * grid_x + 0.45 * grid_y) + 0.11 * diag_hint * env
    else:
        prob = 0.018 + 0.17 * env * (0.45 * grid_x + 0.55 * grid_y) + 0.12 * diag_hint * env

    # Suppress narrow cross-hair near exact site coordinate
    cross_drop = (np.abs(dx) < 2.2) | (np.abs(dy) < 2.2)
    prob = np.where(cross_drop, prob * 0.25, prob)

    mat = rng.binomial(5, np.clip(prob, 0, 0.78)).astype(float)
    # Sharpen sparsity to match crisp glowing dots on deep purple
    zero_mask = rng.random((n, n)) < 0.36
    mat[zero_mask] = 0.0
    mat = np.maximum(mat, mat.T)
    np.fill_diagonal(mat, 0.0)
    return np.clip(mat, 0, 5)


def make_mini_locus_signal(n=200, seed=31):
    rng = np.random.default_rng(seed)
    x = np.linspace(0, 1, n)
    sig = (
        0.04
        + 0.88 * np.exp(-((x - 0.24) ** 2) / 0.0007)
        + 0.32 * np.exp(-((x - 0.56) ** 2) / 0.0005)
        + 0.18 * np.exp(-((x - 0.78) ** 2) / 0.0009)
        + 0.08 * rng.exponential(0.5, n) * (0.4 + 0.6 * np.exp(-((x - 0.35) ** 2) / 0.08))
    )
    return np.clip(sig, 0, 1.0)


def draw_panel_label(fig, x, y, text):
    fig.text(x, y, text, fontsize=11.5, fontweight="bold", color="#111111", va="top", ha="left")


def draw_sankey_ribbon(ax, p0, p1, p2, p3, width_start, width_end, color, alpha=0.92, lw=0):
    """Draw smooth horizontal cubic Bezier ribbon between (p0..p3)."""
    t = np.linspace(0, 1, 60)
    cx = (1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * p1[0] + 3 * (1 - t) * t ** 2 * p2[0] + t ** 3 * p3[0]
    cy = (1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1] + 3 * (1 - t) * t ** 2 * p2[1] + t ** 3 * p3[1]
    hw = 0.5 * (width_start * (1 - t) + width_end * t)
    # Approximate normal via gradient
    dx = np.gradient(cx)
    dy = np.gradient(cy)
    norm = np.hypot(dx, dy) + 1e-9
    nx = -dy / norm
    ny = dx / norm
    top_x = cx + nx * hw
    top_y = cy + ny * hw
    bot_x = cx - nx * hw
    bot_y = cy - ny * hw
    xs = np.concatenate([top_x, bot_x[::-1]])
    ys = np.concatenate([top_y, bot_y[::-1]])
    poly = Polygon(np.column_stack([xs, ys]), closed=True, facecolor=color, edgecolor="none", alpha=alpha, linewidth=lw)
    ax.add_patch(poly)


def draw_library_bars(ax, x0, y0, w=0.055, h=0.22, n_bars=9, c_ref="#4B326D", c_alt="#3C8C8C"):
    """Draw compact alternating sampling library icon."""
    gap = h / n_bars
    for i in range(n_bars):
        yb = y0 + i * gap + 0.004
        bh = gap * 0.60
        c = c_ref if i % 2 == 0 else c_alt
        ax.add_patch(patches.Rectangle((x0, yb), w * 0.48, bh, facecolor=c, edgecolor="none"))
        ax.add_patch(patches.Rectangle((x0 + w * 0.55, yb), w * 0.45, bh, facecolor="#9AA0A8", edgecolor="none"))


def draw_seq_logo_letter(ax, ch, x, y, width, height, color):
    """Render stretched crisp sans-serif character for Sequence Logo."""
    tp = TextPath((0, 0), ch, size=1.0, prop=dict(family="DejaVu Sans", weight="bold"))
    bbox = tp.get_extents()
    sx = width / max(bbox.width, 1e-6)
    sy = height / max(bbox.height, 1e-6)
    trans = (
        Affine2D()
        .translate(-bbox.x0, -bbox.y0)
        .scale(sx, sy)
        .translate(x - width * 0.5, y)
        + ax.transData
    )
    ax.add_patch(PathPatch(tp, facecolor=color, edgecolor="none", transform=trans))


def main():
    setup_style()
    pal = resolve_colors()
    c_ref = pal["ref"]
    c_alt = pal["alt"]
    c_acc = pal["acc"]
    c_sky = pal["sky"]
    c_dark = pal["dark"]
    cmap = pal["cmap"]
    ink = pal["ink"]

    fig = plt.figure(figsize=(10.2, 10.0), facecolor="#FFFFFF")

    # =========================================================================
    # PANEL a: 解耦工作流与多尺度输出总览 (top-left)
    # =========================================================================
    draw_panel_label(fig, 0.012, 0.990, "a")
    ax_a = fig.add_axes([0.012, 0.742, 0.485, 0.238], facecolor="none")
    ax_a.set_xlim(0, 1)
    ax_a.set_ylim(0, 1)
    ax_a.axis("off")

    # Left input boxes
    ax_a.add_patch(FancyBboxPatch((0.005, 0.65), 0.175, 0.22, boxstyle="round,pad=0.005,rounding_size=0.015",
                                  facecolor=pal["tint_blue"], edgecolor="#B9D3E2", lw=0.6))
    ax_a.text(0.092, 0.76, "混合观测\n样本集合", ha="center", va="center", fontsize=8.0, color=ink)

    ax_a.add_patch(FancyBboxPatch((0.005, 0.38), 0.175, 0.17, boxstyle="round,pad=0.005,rounding_size=0.015",
                                  facecolor=c_alt, edgecolor="none", alpha=0.92))
    ax_a.text(0.092, 0.465, "融合信号", ha="center", va="center", fontsize=8.2, color="#FFFFFF", fontweight="normal")

    ax_a.add_patch(FancyBboxPatch((0.005, 0.08), 0.175, 0.20, boxstyle="round,pad=0.005,rounding_size=0.015",
                                  facecolor=pal["tint_pink"], edgecolor="#E6B8C6", lw=0.6))
    ax_a.text(0.092, 0.18, "参数扰动\n标定实验", ha="center", va="center", fontsize=8.0, color=ink)

    # Small vertical feed arrows
    ax_a.add_patch(FancyArrowPatch((0.092, 0.648), (0.092, 0.556), arrowstyle="-|>,head_length=5,head_width=4",
                                   color=pal["tint_blue"], lw=4.5, mutation_scale=1.1))
    ax_a.add_patch(FancyArrowPatch((0.092, 0.285), (0.092, 0.374), arrowstyle="-|>,head_length=5,head_width=4",
                                   color=pal["tint_pink"], lw=4.5, mutation_scale=1.1))

    # Sankey split ribbons (Reference purple top, Alternate teal bottom)
    draw_sankey_ribbon(ax_a, (0.182, 0.51), (0.28, 0.72), (0.37, 0.66), (0.47, 0.54), 0.075, 0.068, c_ref, alpha=0.88)
    draw_sankey_ribbon(ax_a, (0.182, 0.42), (0.28, 0.22), (0.37, 0.28), (0.47, 0.43), 0.075, 0.068, c_alt, alpha=0.88)

    # Three branch ribbons to output bars
    for (y_end, c_col) in [(0.77, c_ref), (0.49, c_ref), (0.22, c_ref)]:
        draw_sankey_ribbon(ax_a, (0.44, 0.52), (0.48, 0.56), (0.50, y_end + 0.025), (0.535, y_end + 0.025),
                           0.032, 0.030, c_col, alpha=0.86)
    for (y_end, c_col) in [(0.72, c_alt), (0.44, c_alt), (0.17, c_alt)]:
        draw_sankey_ribbon(ax_a, (0.44, 0.45), (0.48, 0.40), (0.50, y_end - 0.015), (0.535, y_end - 0.015),
                           0.032, 0.030, c_col, alpha=0.86)

    # Arrow heads at output junctions
    for y_mid in [0.745, 0.465, 0.195]:
        ax_a.add_patch(Polygon([[0.525, y_mid + 0.072], [0.556, y_mid], [0.525, y_mid - 0.072]],
                               closed=True, facecolor=c_alt, edgecolor="none", alpha=0.88))

    ax_a.text(0.325, 0.47, "状态解耦\n与分离", ha="center", va="center", fontsize=7.8, color=ink)

    # Three pale lime-green output panels
    row_specs = [
        (0.64, "微尺度拓扑结构"),
        (0.36, "局域关联结构"),
        (0.08, "多模态相位对齐"),
    ]
    for y0, label in row_specs:
        ax_a.add_patch(patches.Rectangle((0.555, y0), 0.255, 0.22, facecolor=pal["tint_lime"], edgecolor="none"))
        ax_a.add_patch(patches.Rectangle((0.555, y0 + 0.11), 0.028, 0.11, facecolor=c_ref, edgecolor="none"))
        ax_a.add_patch(patches.Rectangle((0.555, y0), 0.028, 0.11, facecolor=c_alt, edgecolor="none"))
        ax_a.text(0.694, y0 + 0.11, label, ha="center", va="center", fontsize=7.8, color=ink)

    # Mini thumbnails next to output panels
    m_ref_mini = make_contact_matrix(64, "ref", seed=11)
    m_alt_mini = make_contact_matrix(64, "alt", seed=12)
    ax_a_m1 = fig.add_axes([0.410, 0.892, 0.039, 0.041])
    ax_a_m1.imshow(m_ref_mini, cmap=cmap, vmin=0, vmax=18, origin="lower")
    ax_a_m1.axis("off")

    ax_a_m2 = fig.add_axes([0.453, 0.892, 0.039, 0.041])
    ax_a_m2.imshow(m_alt_mini, cmap=cmap, vmin=0, vmax=18, origin="lower")
    ax_a_m2.axis("off")

    # Mini locus peak plot
    ax_a_sig = fig.add_axes([0.408, 0.829, 0.086, 0.042], facecolor="none")
    xs_m = np.linspace(0, 1, 140)
    ys_m1 = make_mini_locus_signal(140, seed=19)
    ys_m2 = make_mini_locus_signal(140, seed=23) * 0.92
    ax_a_sig.fill_between(xs_m, 0, ys_m1, color=c_ref, alpha=0.72, lw=0)
    ax_a_sig.fill_between(xs_m, 0, ys_m2, color=c_alt, alpha=0.68, lw=0)
    ax_a_sig.plot([0, 1], [0, 0], color=ink, lw=0.6)
    ax_a_sig.set_xlim(0, 1)
    ax_a_sig.set_ylim(0, 1.05)
    ax_a_sig.axis("off")

    # Mini phased sequence icon
    for idx_b, (yb, col) in enumerate([(0.23, c_ref), (0.185, c_ref), (0.135, c_alt), (0.09, c_alt)]):
        ax_a.add_patch(patches.Rectangle((0.818, yb), 0.045, 0.022, facecolor=col, edgecolor="none"))
        ax_a.plot([0.863, 0.975], [yb + 0.011, yb + 0.011], color="#7A8088", lw=1.0)
    for xp, yp, ch in [(0.868, 0.258, "A"), (0.916, 0.258, "G"), (0.946, 0.213, "T"), (0.978, 0.213, "G")]:
        ax_a.text(xp, yp, ch, fontsize=6.4, color=ink, ha="center", va="bottom")

    # =========================================================================
    # PANEL b: 多尺度采样与解耦流程 (top-right)
    # =========================================================================
    draw_panel_label(fig, 0.506, 0.990, "b")
    ax_b = fig.add_axes([0.508, 0.742, 0.482, 0.238], facecolor="none")
    ax_b.set_xlim(0, 1)
    ax_b.set_ylim(0, 1)
    ax_b.axis("off")

    # Rounded purple cell/container box
    ax_b.add_patch(FancyBboxPatch((0.025, 0.34), 0.225, 0.44, boxstyle="round,pad=0.01,rounding_size=0.08",
                                  facecolor=pal["tint_purple"], edgecolor="#C5B6DA", lw=0.7))
    ax_b.text(0.135, 0.85, "异质观测集合", ha="center", va="center", fontsize=8.0, color=ink)

    # Inside container: reference & alternate state lines
    ax_b.text(0.135, 0.695, "基准状态", ha="center", va="center", fontsize=7.0, color=ink)
    ax_b.plot([0.042, 0.228], [0.605, 0.605], color=ink, lw=1.0)
    ax_b.add_patch(patches.Rectangle((0.088, 0.585), 0.018, 0.040, facecolor=c_ref, edgecolor="none"))
    ax_b.add_patch(patches.Rectangle((0.175, 0.585), 0.018, 0.040, facecolor=c_ref, edgecolor="none"))
    ax_b.text(0.082, 0.635, "A", fontsize=6.8, color=ink, ha="center")
    ax_b.text(0.165, 0.635, "×", fontsize=7.2, color="#666666", ha="center")

    ax_b.text(0.135, 0.505, "扰动状态", ha="center", va="center", fontsize=7.0, color=ink)
    ax_b.plot([0.042, 0.228], [0.415, 0.415], color=ink, lw=1.0)
    ax_b.add_patch(patches.Rectangle((0.088, 0.395), 0.018, 0.040, facecolor=c_ref, edgecolor="none"))
    ax_b.add_patch(patches.Rectangle((0.175, 0.395), 0.018, 0.040, facecolor=c_ref, edgecolor="none"))
    ax_b.text(0.082, 0.445, "G", fontsize=6.8, color=ink, ha="center")
    # Small probe marker
    ax_b.add_patch(patches.Rectangle((0.068, 0.315), 0.056, 0.022, facecolor="#333333", edgecolor="none"))
    ax_b.text(0.140, 0.305, "锚点", fontsize=6.6, color=ink, va="center")
    ax_b.text(0.135, 0.145, "基于特征锚点构建\n多尺度联合采样库\n聚焦异质关键位点", ha="center", va="center",
              fontsize=7.2, color=ink, linespacing=1.3)

    # Library icon
    ax_b.add_patch(FancyArrowPatch((0.265, 0.56), (0.312, 0.56), arrowstyle="-|>,head_length=4,head_width=3",
                                   color=ink, lw=1.1))
    ax_b.text(0.352, 0.72, "联合采样库", ha="center", va="center", fontsize=7.6, color=ink)
    draw_library_bars(ax_b, 0.320, 0.43, w=0.066, h=0.25, n_bars=9, c_ref=c_ref, c_alt=c_alt)

    # Split arrows to Reference (top) & Alternate (bottom)
    ax_b.add_patch(FancyArrowPatch((0.396, 0.58), (0.452, 0.69), arrowstyle="-|>,head_length=4,head_width=3",
                                   color=ink, lw=1.1))
    ax_b.add_patch(FancyArrowPatch((0.396, 0.52), (0.452, 0.40), arrowstyle="-|>,head_length=4,head_width=3",
                                   color=ink, lw=1.1))

    # Top branch: Reference
    ax_b.text(0.515, 0.80, "基准状态", ha="center", va="center", fontsize=7.6, color=ink)
    for k, yy in enumerate([0.72, 0.675, 0.63]):
        ax_b.add_patch(patches.Rectangle((0.460, yy), 0.044, 0.018, facecolor=c_ref, edgecolor="none"))
        ax_b.add_patch(patches.Rectangle((0.509, yy), 0.042 + 0.012 * (k == 0), 0.018, facecolor="#9AA0A8", edgecolor="none"))
    ax_b.text(0.465, 0.748, "A", fontsize=6.6, color=ink)
    ax_b.add_patch(FancyArrowPatch((0.570, 0.69), (0.640, 0.77), arrowstyle="-|>,head_length=4,head_width=3", color=ink, lw=1.0))
    ax_b.add_patch(FancyArrowPatch((0.570, 0.66), (0.640, 0.58), arrowstyle="-|>,head_length=4,head_width=3", color=ink, lw=1.0))
    ax_b.text(0.715, 0.84, "基准态输出", ha="center", va="center", fontsize=7.3, color=ink)
    ax_b.text(0.715, 0.75, "短程数据\n(<800 阶)", ha="center", va="center", fontsize=7.0, color=ink)
    ax_b.text(0.715, 0.58, "长程数据 (多尺度)", ha="center", va="center", fontsize=7.0, color=ink)
    ax_b.text(0.935, 0.745, "微尺度\n结构", ha="center", va="center", fontsize=7.0, color=ink)
    ax_b.text(0.840, 0.495, "全局关联结构", ha="center", va="center", fontsize=6.8, color=ink)

    # Bottom branch: Alternate
    ax_b.text(0.515, 0.45, "扰动状态", ha="center", va="center", fontsize=7.6, color=ink)
    for k, yy in enumerate([0.365, 0.32, 0.275]):
        ax_b.add_patch(patches.Rectangle((0.460, yy), 0.044, 0.018, facecolor=c_alt, edgecolor="none"))
        ax_b.add_patch(patches.Rectangle((0.509, yy), 0.042 + 0.014 * (k == 1), 0.018, facecolor="#9AA0A8", edgecolor="none"))
    ax_b.text(0.465, 0.394, "G", fontsize=6.6, color=ink)
    ax_b.add_patch(FancyArrowPatch((0.570, 0.34), (0.640, 0.41), arrowstyle="-|>,head_length=4,head_width=3", color=ink, lw=1.0))
    ax_b.add_patch(FancyArrowPatch((0.570, 0.31), (0.640, 0.20), arrowstyle="-|>,head_length=4,head_width=3", color=ink, lw=1.0))
    ax_b.text(0.715, 0.465, "扰动态输出", ha="center", va="center", fontsize=7.3, color=ink)
    ax_b.text(0.715, 0.375, "短程数据\n(<800 阶)", ha="center", va="center", fontsize=7.0, color=ink)
    ax_b.text(0.715, 0.20, "长程数据 (多尺度)", ha="center", va="center", fontsize=7.0, color=ink)
    ax_b.text(0.935, 0.375, "微尺度\n结构", ha="center", va="center", fontsize=7.0, color=ink)
    ax_b.text(0.840, 0.112, "全局关联结构", ha="center", va="center", fontsize=6.8, color=ink)

    # Mini heatmaps & long-range plots inside panel b
    ax_b_m1 = fig.add_axes([0.892, 0.903, 0.046, 0.047])
    ax_b_m1.imshow(make_contact_matrix(60, "ref", seed=31), cmap=cmap, vmin=0, vmax=18, origin="lower")
    ax_b_m1.axis("off")

    ax_b_s1 = fig.add_axes([0.808, 0.870, 0.128, 0.028], facecolor="none")
    xs_b = np.linspace(0, 1, 120)
    ax_b_s1.fill_between(xs_b, 0, make_mini_locus_signal(120, seed=41), color=c_ref, alpha=0.80, lw=0)
    ax_b_s1.plot([0, 1], [0, 0], color=ink, lw=0.6)
    ax_b_s1.axis("off")

    ax_b_m2 = fig.add_axes([0.892, 0.811, 0.046, 0.047])
    ax_b_m2.imshow(make_contact_matrix(60, "alt", seed=37), cmap=cmap, vmin=0, vmax=18, origin="lower")
    ax_b_m2.axis("off")

    ax_b_s2 = fig.add_axes([0.808, 0.779, 0.128, 0.028], facecolor="none")
    ax_b_s2.fill_between(xs_b, 0, make_mini_locus_signal(120, seed=47), color=c_alt, alpha=0.80, lw=0)
    ax_b_s2.plot([0, 1], [0, 0], color=ink, lw=0.6)
    ax_b_s2.axis("off")

    # =========================================================================
    # PANEL c: 多尺度接触关联矩阵热图 + 距离密度分布 (middle-left)
    # =========================================================================
    draw_panel_label(fig, 0.008, 0.728, "c")
    mat_c_ref = make_contact_matrix(160, "ref", seed=101)
    mat_c_alt = make_contact_matrix(160, "alt", seed=202)

    ax_c1 = fig.add_axes([0.038, 0.494, 0.198, 0.204])
    im1 = ax_c1.imshow(mat_c_ref, cmap=cmap, vmin=0, vmax=20, origin="lower", extent=[-400, 400, -400, 400])
    ax_c1.set_title("基准态 (静息)", fontsize=9.2, color=ink, pad=5)
    ax_c1.set_xticks([-400, 0, 400])
    ax_c1.set_xticklabels(["–400", "0", "+400"], fontsize=7.2, color=ink)
    ax_c1.get_xticklabels()[0].set_ha("left")
    ax_c1.get_xticklabels()[2].set_ha("right")
    ax_c1.set_yticks([-400, 400])
    ax_c1.set_yticklabels(["–400", "+400"], fontsize=7.2, color=ink, rotation=90)
    ax_c1.get_yticklabels()[0].set_va("bottom")
    ax_c1.get_yticklabels()[1].set_va("top")
    ax_c1.tick_params(length=2.5, width=0.7, pad=3)
    for sp in ax_c1.spines.values():
        sp.set_visible(False)
    # White scale bar 100
    ax_c1.plot([-365, -245], [310, 310], color="#FFFFFF", lw=2.3)
    ax_c1.text(-305, 330, "100 阶", color="#FFFFFF", fontsize=7.4, ha="center", fontweight="bold")
    # Annotation arrows matching original
    ax_c1.text(-355, 195, "周期性间隙\n条纹特征", color="#FFFFFF", fontsize=7.2, ha="left", va="center")
    ax_c1.annotate("", xy=(-155, 25), xytext=(-250, 140),
                   arrowprops=dict(arrowstyle="->", color="#FFFFFF", lw=1.2))
    ax_c1.annotate("", xy=(-290, 20), xytext=(-275, 130),
                   arrowprops=dict(arrowstyle="->", color="#FFFFFF", lw=1.2))

    # Thin black divider bar between c1 and c2
    ax_div = fig.add_axes([0.244, 0.562, 0.005, 0.068])
    ax_div.add_patch(patches.Rectangle((0, 0), 1, 1, facecolor="#1F242C", edgecolor="none"))
    ax_div.axis("off")

    ax_c2 = fig.add_axes([0.256, 0.494, 0.198, 0.204])
    im2 = ax_c2.imshow(mat_c_alt, cmap=cmap, vmin=0, vmax=20, origin="lower", extent=[-400, 400, -400, 400])
    ax_c2.set_title("扰动态 (激活)", fontsize=9.2, color=ink, pad=5)
    ax_c2.set_xticks([-400, 0, 400])
    ax_c2.set_xticklabels(["–400", "0", "+400"], fontsize=7.2, color=ink)
    ax_c2.get_xticklabels()[0].set_ha("left")
    ax_c2.get_xticklabels()[2].set_ha("right")
    ax_c2.set_yticks([])
    ax_c2.tick_params(length=2.5, width=0.7, pad=3)
    for sp in ax_c2.spines.values():
        sp.set_visible(False)
    ax_c2.plot([-365, -245], [310, 310], color="#FFFFFF", lw=2.3)
    ax_c2.text(-305, 330, "100 阶", color="#FFFFFF", fontsize=7.4, ha="center", fontweight="bold")
    ax_c2.text(-350, 195, "近程聚集\n增强信号", color="#FFFFFF", fontsize=7.2, ha="left", va="center")
    ax_c2.annotate("", xy=(-38, 12), xytext=(-220, 145),
                   arrowprops=dict(arrowstyle="->", color="#FFFFFF", lw=1.2))

    # Colorbar for panel c
    cax_c = fig.add_axes([0.462, 0.625, 0.011, 0.073])
    cb_c = fig.colorbar(im2, cax=cax_c, ticks=[0, 20])
    cb_c.outline.set_visible(False)
    cb_c.ax.tick_params(labelsize=7.5, length=0, pad=2)

    # Probe window & red anchor triangle under c1 and c2
    for x_left in [0.038, 0.256]:
        ax_m = fig.add_axes([x_left, 0.452, 0.198, 0.025], facecolor="none")
        ax_m.set_xlim(-400, 400)
        ax_m.set_ylim(0, 1)
        ax_m.plot([-140, 130], [0.76, 0.76], color=ink, lw=1.8)
        ax_m.text(148, 0.74, "探测窗口", fontsize=7.0, color=ink, va="center")
        ax_m.scatter([-65], [0.35], marker="^", s=34, color=c_acc, zorder=5)
        ax_m.text(-92, 0.32, "关键位点", fontsize=6.8, color=ink, ha="right", va="center")
        ax_m.axis("off")

    # Density curves under heatmaps in panel c
    ax_cd = fig.add_axes([0.044, 0.348, 0.422, 0.092])
    xd = np.linspace(0, 1080, 400)
    # Reference: peak ~190, strong secondary peak ~380, weak ripples ~570, 760, 950
    y_ref = (
        0.58 * np.exp(-((xd - 185) ** 2) / (2 * 48 ** 2))
        + 0.30 * np.exp(-((xd - 380) ** 2) / (2 * 56 ** 2))
        + 0.13 * np.exp(-((xd - 585) ** 2) / (2 * 64 ** 2))
        + 0.12 * np.exp(-((xd - 815) ** 2) / (2 * 70 ** 2))
        + 0.09 * np.exp(-((xd - 995) ** 2) / (2 * 60 ** 2))
    ) * 5.2
    # Alternate: prominent shoulder ~115 (sub-scale), main peak ~188, lower ~380 peak
    y_alt = (
        0.34 * np.exp(-((xd - 115) ** 2) / (2 * 28 ** 2))
        + 0.62 * np.exp(-((xd - 188) ** 2) / (2 * 44 ** 2))
        + 0.15 * np.exp(-((xd - 365) ** 2) / (2 * 52 ** 2))
        + 0.10 * np.exp(-((xd - 580) ** 2) / (2 * 64 ** 2))
        + 0.14 * np.exp(-((xd - 815) ** 2) / (2 * 68 ** 2))
        + 0.11 * np.exp(-((xd - 995) ** 2) / (2 * 62 ** 2))
    ) * 5.2

    ax_cd.fill_between(xd, 0, y_ref, color=c_ref, alpha=0.80, lw=0, label="基准态 (静息)")
    ax_cd.fill_between(xd, 0, y_alt, color=c_alt, alpha=0.78, lw=0, label="扰动态 (激活)")
    ax_cd.set_xlim(0, 1080)
    ax_cd.set_ylim(0, 4.3)
    ax_cd.set_xticks([0, 200, 400, 600, 800, 1000])
    ax_cd.set_xticklabels(["0", "200", "400", "600", "800", "1,000"], fontsize=7.6, color=ink)
    ax_cd.set_yticks([0, 2, 4])
    ax_cd.set_yticklabels(["0", "2", "4"], fontsize=7.6, color=ink)
    ax_cd.set_xlabel("连接点间空间距离", fontsize=8.0, color=ink, labelpad=2)
    ax_cd.set_ylabel("密度 ($\\times 10^{-3}$)", fontsize=8.0, color=ink, labelpad=2)
    ax_cd.spines["top"].set_visible(False)
    ax_cd.spines["right"].set_visible(False)
    ax_cd.spines["left"].set_linewidth(0.8)
    ax_cd.spines["bottom"].set_linewidth(0.8)
    ax_cd.tick_params(length=2.5, width=0.7)

    # Arrows marking the two signals
    ax_cd.annotate("近程聚集信号", xy=(115, 2.0), xytext=(115, 3.65),
                   ha="center", va="bottom", fontsize=7.4, color=ink,
                   arrowprops=dict(arrowstyle="-|>", color=c_alt, lw=1.6))
    ax_cd.annotate("周期性间隙信号", xy=(380, 1.8), xytext=(380, 3.65),
                   ha="center", va="bottom", fontsize=7.4, color=ink,
                   arrowprops=dict(arrowstyle="-|>", color=c_ref, lw=1.6))
    ax_cd.legend(loc="upper right", frameon=False, fontsize=7.2, handlelength=0.9, handletextpad=0.4,
                 borderaxespad=0.2)

    # =========================================================================
    # PANEL d: 稀疏关联矩阵 + 微结构球体示意 + 序列特征徽标 (middle-right)
    # =========================================================================
    draw_panel_label(fig, 0.506, 0.720, "d")
    mat_d_ref = make_sparse_matrix(125, "ref", seed=303)
    mat_d_alt = make_sparse_matrix(125, "alt", seed=404)

    ax_d1 = fig.add_axes([0.520, 0.494, 0.204, 0.204])
    ax_d1.imshow(mat_d_ref, cmap=cmap, vmin=0, vmax=3.8, origin="lower")
    ax_d1.set_title("基准态位点 (T)", fontsize=8.8, color=ink, pad=5)
    ax_d1.set_xticks([])
    ax_d1.set_yticks([])
    for sp in ax_d1.spines.values():
        sp.set_visible(False)
    ax_d1.plot([8, 28], [108, 108], color="#FFFFFF", lw=2.3)
    ax_d1.text(18, 112, "100 阶", color="#FFFFFF", fontsize=7.4, ha="center", fontweight="bold")

    ax_d2 = fig.add_axes([0.736, 0.494, 0.204, 0.204])
    im_d2 = ax_d2.imshow(mat_d_alt, cmap=cmap, vmin=0, vmax=3.8, origin="lower")
    ax_d2.set_title("扰动态位点 (A)", fontsize=8.8, color=ink, pad=5)
    ax_d2.set_xticks([])
    ax_d2.set_yticks([])
    for sp in ax_d2.spines.values():
        sp.set_visible(False)
    ax_d2.plot([8, 28], [108, 108], color="#FFFFFF", lw=2.3)
    ax_d2.text(18, 112, "100 阶", color="#FFFFFF", fontsize=7.4, ha="center", fontweight="bold")

    cax_d = fig.add_axes([0.949, 0.625, 0.011, 0.073])
    cb_d = fig.colorbar(im_d2, cax=cax_d, ticks=[0, 3.8])
    cb_d.ax.set_yticklabels(["0", "5"])
    cb_d.outline.set_visible(False)
    cb_d.ax.tick_params(labelsize=7.5, length=0, pad=2)

    # Coordinate captions & zoom trapezoid wedge under d1 / d2
    ax_dm1 = fig.add_axes([0.520, 0.440, 0.205, 0.048], facecolor="none")
    ax_dm1.set_xlim(0, 1)
    ax_dm1.set_ylim(0, 1)
    ax_dm1.add_patch(patches.Rectangle((0.46, 0.48), 0.04, 0.50, facecolor=ink, edgecolor="none"))
    ax_dm1.text(0.53, 0.72, "关键位点 V1", fontsize=7.2, color=ink, va="center")
    ax_dm1.text(0.02, 0.62, "区间 A: 3109–3113", fontsize=7.0, color=ink, va="center")
    ax_dm1.axis("off")

    ax_dm2 = fig.add_axes([0.736, 0.425, 0.205, 0.065], facecolor="none")
    ax_dm2.set_xlim(0, 1)
    ax_dm2.set_ylim(0, 1)
    ax_dm2.add_patch(Polygon([[0.42, 0.72], [0.58, 0.72], [0.95, 0.05], [0.05, 0.05]],
                             closed=True, facecolor="#E2E4E7", edgecolor="none"))
    ax_dm2.plot([0.46, 0.54], [0.80, 0.80], color=ink, lw=3.0)
    ax_dm2.plot([0.50, 0.50], [0.80, 0.99], color=ink, lw=2.2)
    ax_dm2.text(0.58, 0.76, "新增特征基序", fontsize=6.9, color=ink, va="center")
    ax_dm2.text(0.50, 0.26, "基序家族模式", fontsize=7.3, color=ink, ha="center", va="center")
    ax_dm2.axis("off")

    # d bottom-left: striped diagonal background + 2x2 sphere motif cartoon
    ax_ds = fig.add_axes([0.520, 0.326, 0.115, 0.112])
    gx, gy = np.meshgrid(np.linspace(0, 1, 80), np.linspace(0, 1, 80))
    stripes = np.exp(-((np.abs(gx - gy) - 0.18) ** 2) / 0.022) + 0.75 * np.exp(-((np.abs(gx - gy) - 0.55) ** 2) / 0.025)
    ax_ds.imshow(np.clip(stripes, 0, 1), cmap=cmap, vmin=0, vmax=1.25, origin="lower", extent=[0, 1, 0, 1])
    spheres = [(0.16, 0.36), (0.68, 0.36), (0.34, 0.72), (0.86, 0.72)]
    for sx, sy in spheres:
        ax_ds.add_patch(patches.Circle((sx, sy), 0.11, facecolor="#BDB2A4", edgecolor="#5A534A", lw=0.7, zorder=4))
        ax_ds.add_patch(patches.Circle((sx - 0.03, sy + 0.035), 0.038, facecolor="#F5F2EC", edgecolor="none", zorder=5))
        ax_ds.plot([sx - 0.11, sx + 0.11], [sy, sy], color="#70685F", lw=0.8, zorder=4)
    # White double arrows indicating fixed inter-node distance
    ax_ds.annotate("", xy=(0.56, 0.36), xytext=(0.28, 0.36),
                   arrowprops=dict(arrowstyle="<->", color="#FFFFFF", lw=1.3), zorder=6)
    ax_ds.annotate("", xy=(0.74, 0.72), xytext=(0.46, 0.72),
                   arrowprops=dict(arrowstyle="<->", color="#FFFFFF", lw=1.3), zorder=6)
    ax_ds.text(0.58, 0.87, "190 阶", color="#FFFFFF", fontsize=7.2, ha="center", fontweight="bold", zorder=6)
    ax_ds.set_xticks([])
    ax_ds.set_yticks([])
    for sp in ax_ds.spines.values():
        sp.set_visible(False)

    fig.text(0.642, 0.382, "节点间距恒定\n但随扰动产生\n整体位置漂移", fontsize=7.6, color=ink,
             va="center", ha="left", linespacing=1.45)

    # d bottom-right: Sequence Logo (pure TextPath glyphs!)
    ax_logo = fig.add_axes([0.734, 0.326, 0.236, 0.110], facecolor="none")
    ax_logo.set_xlim(-0.5, 7.8)
    ax_logo.set_ylim(-0.26, 1.15)
    ax_logo.axis("off")
    # Highlight column 3 (perturbed position)
    ax_logo.add_patch(patches.Rectangle((2.56, -0.22), 0.88, 1.32, facecolor="#DCE0E5", edgecolor="none"))

    # Sequence logo stacks matching A A C C g C A
    logo_cols = [
        (1, [("A", 0.14, c_alt)]),
        (2, [("A", 0.92, c_alt)]),
        (3, [("C", 0.86, c_ref)]),
        (4, [("C", 0.80, c_ref)]),
        (5, [("G", 0.16, "#2F759E"), ("A", 0.08, c_alt)]),
        (6, [("C", 0.86, c_ref)]),
        (7, [("A", 0.44, c_alt)]),
    ]
    for col_x, letters in logo_cols:
        y_base = 0.06
        for ch, h, col in letters:
            draw_seq_logo_letter(ax_logo, ch, col_x, y_base, 0.86, h, col)
            y_base += h

    # Base row labels beneath logo
    row_ref = ["A", "A", "T", "C", "C", "A", "C", "A", "A"]
    row_xs = np.linspace(0.65, 7.35, len(row_ref))
    for rx, ch in zip(row_xs, row_ref):
        ax_logo.text(rx, -0.02, ch, ha="center", va="center", fontsize=7.2,
                     fontweight="bold" if ch == "T" else "normal",
                     color=c_ref if ch == "T" else "#5A6270")
    ax_logo.text(row_xs[2], -0.17, "A", ha="center", va="center", fontsize=7.4, fontweight="bold", color=c_alt)
    ax_logo.text(-0.35, -0.17, "位点 V1", ha="left", va="center", fontsize=6.5, color=ink)
    ax_logo.text(7.55, -0.17, "区间 A: 3109–3116", ha="right", va="center", fontsize=6.5, color=ink)

    # =========================================================================
    # PANEL e: 5 轨对齐的多尺度序列特征信号轨道 (bottom-left)
    # =========================================================================
    draw_panel_label(fig, 0.012, 0.292, "e")
    rng_e = np.random.default_rng(707)
    xe = np.linspace(0, 350, 700)

    # Synthesize sharp realistic sequencing-like tracks
    def synth_track(seed, peaks, noise_amp=0.35):
        r = np.random.default_rng(seed)
        y = r.exponential(noise_amp, len(xe))
        for pos, h, w in peaks:
            y += h * np.exp(-((xe - pos) ** 2) / (2 * w ** 2)) * (0.78 + 0.42 * r.random(len(xe)))
        return y

    vp = 86.0
    p_dist = 142.0
    p_right = 335.0
    t_ref = np.clip(synth_track(51, [(vp, 16.0, 4.2), (p_dist, 9.2, 1.3), (p_right, 2.2, 1.8), (115, 2.5, 1.6)], 0.25), 0, 15.0)
    t_alt = np.clip(synth_track(52, [(vp, 17.5, 4.6), (p_dist, 11.8, 1.4), (p_right, 5.2, 1.9), (115, 2.1, 1.6), (175, 2.4, 1.4)], 0.25), 0, 15.0)
    t_diff = np.clip(
        22.0 * np.exp(-((xe - (vp - 4)) ** 2) / 14.0) * (rng_e.random(len(xe)) * 0.7 + 0.3)
        - 19.0 * np.exp(-((xe - (vp + 4)) ** 2) / 12.0) * (rng_e.random(len(xe)) * 0.7 + 0.3)
        + 10.0 * np.exp(-((xe - p_dist) ** 2) / 2.2)
        + 7.5 * np.exp(-((xe - p_right) ** 2) / 2.5)
        + rng_e.normal(0, 1.35, len(xe)),
        -20, 20,
    )
    t_open = np.clip(synth_track(53, [(vp, 32, 1.4), (p_dist - 4, 98, 0.9), (p_dist + 4, 130, 0.9), (p_right, 165, 1.0), (195, 28, 1.0)], 2.5), 0, 200)
    t_bnd = np.clip(synth_track(54, [(78, 1550, 0.65), (p_right, 520, 0.8), (14, 190, 0.65)], 14.0), 0, 2000)

    # Top annotation bar above Panel e
    ax_etop = fig.add_axes([0.044, 0.273, 0.430, 0.022], facecolor="none")
    ax_etop.set_xlim(0, 350)
    ax_etop.set_ylim(0, 1)
    ax_etop.plot([130, 230], [0.85, 0.85], color=ink, lw=1.0)
    ax_etop.plot([130, 130], [0.74, 0.96], color=ink, lw=1.0)
    ax_etop.plot([230, 230], [0.74, 0.96], color=ink, lw=1.0)
    ax_etop.text(104, 0.84, "100 尺度", fontsize=6.8, color=ink, ha="center", va="center")
    # Small directional module arrows
    ax_etop.plot([8, 44], [0.22, 0.22], color="#5B69C2", lw=1.2)
    for xx in np.linspace(12, 40, 6):
        ax_etop.plot([xx, xx], [0.06, 0.38], color="#5B69C2", lw=0.8)
    ax_etop.text(49, 0.22, "模块 α", fontsize=7.0, color="#4956A8", style="italic", va="center")
    ax_etop.plot([324, 348], [0.22, 0.22], color="#5B69C2", lw=1.2)
    ax_etop.text(318, 0.22, "模块 β", fontsize=7.0, color="#4956A8", style="italic", ha="right", va="center")
    ax_etop.axis("off")

    track_specs = [
        (0.224, 0.044, t_ref, c_ref, [0, 15], "基准态\n信号", True),
        (0.168, 0.044, t_alt, c_alt, [0, 15], "扰动态\n信号", True),
        (0.110, 0.046, t_diff, "diff", [-20, 0, 20], "差异谱", False),
        (0.064, 0.034, t_open, c_sky, [0, 200], "开放度", False),
        (0.025, 0.027, t_bnd, c_dark, [0, 2000], "边界约束", False),
    ]

    for idx_t, (yb, hh, vals, col, yticks, lbl, show_vp) in enumerate(track_specs):
        ax_t = fig.add_axes([0.044, yb, 0.430, hh], facecolor="none")
        # Vertical shaded highlight bands aligning distant peaks across all 5 tracks
        ax_t.axvspan(128, 155, color=pal["tint_band"], alpha=0.52, lw=0, zorder=0)
        ax_t.axvspan(328, 340, color=pal["tint_band"], alpha=0.52, lw=0, zorder=0)

        if col == "diff":
            ax_t.fill_between(xe, 0, np.maximum(vals, 0), color=c_alt, alpha=0.90, lw=0, zorder=2)
            ax_t.fill_between(xe, 0, np.minimum(vals, 0), color=c_ref, alpha=0.90, lw=0, zorder=2)
            ax_t.axhline(0, color=ink, lw=0.6, zorder=3)
            ax_t.text(348, 11.5, "增益响应", fontsize=6.2, color=ink, ha="right", va="center")
            ax_t.text(348, -11.5, "衰减响应", fontsize=6.2, color=ink, ha="right", va="center")
        else:
            ax_t.fill_between(xe, 0, vals, color=col, alpha=0.95, lw=0, zorder=2)
            ax_t.axhline(0, color=ink, lw=0.6, zorder=3)

        if idx_t == 0:
            ax_t.scatter([vp], [15.4], marker="v", s=24, color=c_acc, clip_on=False, zorder=6)
            ax_t.text(vp + 5, 13.8, "观测窗口", fontsize=6.4, color=ink, va="center")
            ax_t.text(vp, 18.0, "V1", fontsize=6.2, color=ink, ha="center")
        elif show_vp:
            ax_t.scatter([vp], [15.2], marker="v", s=20, color=c_acc, clip_on=False, zorder=6)

        ax_t.set_xlim(0, 350)
        if col == "diff":
            ax_t.set_ylim(-20, 20)
        else:
            ax_t.set_ylim(0, max(yticks))
        ax_t.set_yticks(yticks)
        ax_t.set_yticklabels([f"{y:,}" for y in yticks], fontsize=6.2, color=ink)
        ytl = ax_t.get_yticklabels()
        if len(ytl) >= 2:
            ytl[0].set_va("bottom")
            ytl[-1].set_va("top")
        ax_t.set_xticks([])
        ax_t.tick_params(length=2.0, width=0.6, pad=2.0)
        ax_t.text(8, max(yticks) * 0.56 if col != "diff" else 11.5, lbl, fontsize=6.8, color=ink,
                  ha="left", va="center", linespacing=1.12)
        ax_t.spines["top"].set_visible(False)
        ax_t.spines["right"].set_visible(False)
        ax_t.spines["bottom"].set_visible(False)
        ax_t.spines["left"].set_linewidth(0.7)

    fig.text(0.474, 0.008, "全局坐标区间: 3100–3135", fontsize=6.8, color=ink, ha="right", va="bottom")

    # =========================================================================
    # PANEL f: 相位对齐与目标模块耦合示意 (bottom-center)
    # =========================================================================
    draw_panel_label(fig, 0.495, 0.292, "f")
    ax_f = fig.add_axes([0.496, 0.032, 0.258, 0.250], facecolor="none")
    ax_f.set_xlim(0, 1)
    ax_f.set_ylim(0, 1)
    ax_f.axis("off")

    ax_f.text(0.11, 0.67, "联合采样库", ha="center", va="center", fontsize=7.8, color=ink)
    draw_library_bars(ax_f, 0.04, 0.22, w=0.14, h=0.40, n_bars=9, c_ref=c_ref, c_alt=c_alt)

    ax_f.add_patch(FancyArrowPatch((0.205, 0.46), (0.34, 0.72), arrowstyle="-|>,head_length=5,head_width=3.5",
                                   color=ink, lw=1.2))
    ax_f.add_patch(FancyArrowPatch((0.205, 0.40), (0.34, 0.14), arrowstyle="-|>,head_length=5,head_width=3.5",
                                   color=ink, lw=1.2))

    # Reference phasing block (top)
    ax_f.text(0.57, 0.89, "基准态相位", ha="center", va="center", fontsize=8.0, color=ink)
    for k, yy in enumerate([0.78, 0.71, 0.64]):
        ax_f.add_patch(patches.Rectangle((0.39, yy), 0.11, 0.025, facecolor=c_ref, edgecolor="none"))
        ax_f.add_patch(patches.Rectangle((0.52, yy), 0.16, 0.025, facecolor="#A5ABB2", edgecolor="none"))
    ax_f.text(0.41, 0.82, "A", fontsize=6.8, color=ink)
    ax_f.add_patch(Polygon([[0.60, 0.56], [0.92, 0.56], [0.76, 0.46]], closed=True, facecolor=c_ref, alpha=0.48, edgecolor="none"))
    ax_f.plot([0.39, 0.96], [0.56, 0.56], color="#3949AB", lw=1.2)
    for rx, rw in [(0.62, 0.07), (0.72, 0.04), (0.80, 0.05), (0.88, 0.06)]:
        ax_f.add_patch(patches.Rectangle((rx, 0.538), rw, 0.044, facecolor="#3949AB", edgecolor="none"))
    ax_f.plot([0.65, 0.89], [0.60, 0.60], color="#8E96A0", lw=2.2)
    for tx, ch in [(0.69, "G"), (0.77, "T"), (0.84, "G")]:
        ax_f.text(tx, 0.62, ch, fontsize=6.6, color=ink, ha="center")

    # Alternate phasing block (bottom)
    ax_f.text(0.57, 0.40, "扰动态相位", ha="center", va="center", fontsize=8.0, color=ink)
    for k, yy in enumerate([0.29, 0.22, 0.15]):
        ax_f.add_patch(patches.Rectangle((0.39, yy), 0.11, 0.025, facecolor=c_alt, edgecolor="none"))
        ax_f.add_patch(patches.Rectangle((0.52, yy), 0.16, 0.025, facecolor="#A5ABB2", edgecolor="none"))
    ax_f.text(0.41, 0.33, "G", fontsize=6.8, color=ink)
    ax_f.add_patch(Polygon([[0.60, 0.09], [0.92, 0.09], [0.76, -0.01]], closed=True, facecolor=c_alt, alpha=0.48, edgecolor="none"))
    ax_f.plot([0.39, 0.96], [0.09, 0.09], color="#3949AB", lw=1.2)
    for rx, rw in [(0.62, 0.07), (0.72, 0.04), (0.80, 0.05), (0.88, 0.06)]:
        ax_f.add_patch(patches.Rectangle((rx, 0.068), rw, 0.044, facecolor="#3949AB", edgecolor="none"))
    ax_f.plot([0.65, 0.89], [0.13, 0.13], color="#8E96A0", lw=2.2)
    for tx, ch in [(0.69, "A"), (0.77, "C"), (0.84, "T")]:
        ax_f.text(tx, 0.15, ch, fontsize=6.6, color=ink, ha="center")

    # =========================================================================
    # PANEL g: 分组柱状图 + SEM 误差棒 + 抖动散点 (bottom-right)
    # =========================================================================
    draw_panel_label(fig, 0.770, 0.292, "g")
    ax_g = fig.add_axes([0.818, 0.042, 0.168, 0.205])
    rng_g = np.random.default_rng(909)

    # Synthesize realistic sample counts matching original Nat Genet distribution
    g_a_ref = np.array([1, 2, 3, 4, 4, 5, 5, 6, 12, 13])
    g_a_alt = np.array([1, 2, 3, 4, 4, 5, 6, 11, 14])
    g_b_ref = np.array([10, 12, 15, 18, 20, 22, 24, 25, 29, 34, 38, 43, 52, 57])
    g_b_alt = np.array([18, 21, 26, 29, 33, 36, 38, 40, 46, 52, 57, 65, 70])

    data_groups = [
        (0.0, g_a_ref, c_ref, "基准态"),
        (0.32, g_a_alt, c_alt, "扰动态"),
        (1.0, g_b_ref, c_ref, None),
        (1.32, g_b_alt, c_alt, None),
    ]

    for xp, arr, col, lbl in data_groups:
        mean_v = float(np.mean(arr))
        sem_v = float(np.std(arr, ddof=1) / np.sqrt(len(arr)))
        ax_g.bar(xp, mean_v, width=0.26, color=col, edgecolor=ink, linewidth=0.75, alpha=0.92, zorder=2)
        ax_g.errorbar(xp, mean_v, yerr=sem_v, fmt="none", ecolor=ink, elinewidth=0.9, capsize=2.5, zorder=4)
        jitter = rng_g.uniform(-0.075, 0.075, len(arr))
        ax_g.scatter(xp + jitter, arr, s=7.0, color="#111111", zorder=5)

    # Significance brackets
    ax_g.plot([0.0, 0.32], [75, 75], color=ink, lw=0.8)
    ax_g.text(0.16, 76.5, "NS", ha="center", va="bottom", fontsize=7.6, color=ink)
    ax_g.plot([1.0, 1.32], [75, 75], color=ink, lw=0.8)
    ax_g.text(1.16, 75.8, "*", ha="center", va="bottom", fontsize=10.0, color=ink, fontweight="bold")

    ax_g.set_xticks([0.16, 1.16])
    ax_g.set_xticklabels(["模块 α", "模块 β"], fontsize=8.0, color=ink)
    ax_g.set_yticks([0, 20, 40, 60])
    ax_g.set_yticklabels(["0", "20", "40", "60"], fontsize=7.6, color=ink)
    ax_g.set_ylim(0, 82)
    ax_g.set_xlim(-0.32, 1.62)
    ax_g.set_ylabel("相位对齐响应计数", fontsize=8.0, color=ink, labelpad=3)
    ax_g.set_title("多尺度关联显著增强\n模块 β 输出响应", fontsize=8.2, color=ink, pad=8, linespacing=1.25)

    # Legend with circular markers matching original
    h_ref = plt.Line2D([0], [0], marker="o", color="w", label="基准态", markerfacecolor=c_ref, markersize=6.0)
    h_alt = plt.Line2D([0], [0], marker="o", color="w", label="扰动态", markerfacecolor=c_alt, markersize=6.0)
    ax_g.legend(handles=[h_ref, h_alt], loc="upper left", bbox_to_anchor=(-0.02, 0.90),
                frameon=False, fontsize=7.2, handletextpad=0.2, borderaxespad=0.1)

    ax_g.spines["top"].set_visible(False)
    ax_g.spines["right"].set_visible(False)
    ax_g.spines["left"].set_linewidth(0.8)
    ax_g.spines["bottom"].set_linewidth(0.8)
    ax_g.tick_params(length=2.5, width=0.7)

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00087.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
