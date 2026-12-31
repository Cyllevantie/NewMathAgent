# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.path import Path as MplPath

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


def _resolve_cmap():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if env_cmap:
        return plt.get_cmap(env_cmap)
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) >= 2:
            return mcolors.LinearSegmentedColormap.from_list("custom_theme_cmap", pal[: min(len(pal), 7)], N=256)
    # Reference Nature plasma-inspired continuous colormap anchored to original swatches
    stops = [
        (0.00, "#24357E"),
        (0.16, "#423C85"),
        (0.32, "#6E2B8D"),
        (0.46, "#9A2788"),
        (0.60, "#B33A7C"),
        (0.73, "#CD675D"),
        (0.86, "#EA973B"),
        (1.00, "#FBC927"),
    ]
    return mcolors.LinearSegmentedColormap.from_list("ref_feature_plasma", stops, N=256)


def _sample_polygon_grid(poly_xy, step, rng, jitter=0.0, keep_prob=1.0):
    pts = np.asarray(poly_xy, dtype=float)
    path = MplPath(pts)
    xmin, ymin = pts.min(axis=0)
    xmax, ymax = pts.max(axis=0)
    xs = np.arange(xmin, xmax + step, step)
    ys = np.arange(ymin, ymax + step, step)
    gx, gy = np.meshgrid(xs, ys)
    cand = np.column_stack([gx.ravel(), gy.ravel()])
    mask = path.contains_points(cand)
    out = cand[mask]
    if keep_prob < 1.0 and len(out) > 0:
        keep = rng.random(len(out)) < keep_prob
        out = out[keep]
    if jitter > 0 and len(out) > 0:
        out = out + rng.normal(0.0, jitter, size=out.shape)
    return out


def _build_manifold(seed=202604):
    rng = np.random.default_rng(seed)

    # Large primary manifold island (normalized roughly to x in [0.1, 6.8], y in [0.5, 9.1])
    main_poly = [
        (0.55, 4.10), (0.35, 4.55), (0.28, 5.20), (0.38, 6.05),
        (0.42, 6.95), (0.48, 7.80), (0.62, 8.22), (0.98, 8.25),
        (1.22, 7.82), (1.28, 7.12), (1.42, 6.65), (1.72, 6.50),
        (1.98, 6.72), (2.15, 7.30), (2.28, 8.10), (2.42, 8.88),
        (2.68, 9.05), (2.98, 8.88), (3.18, 8.30), (3.32, 7.55),
        (3.48, 6.85), (3.68, 6.22), (3.92, 5.75), (4.22, 5.50),
        (4.55, 5.55), (4.80, 6.00), (5.00, 6.52), (5.26, 6.62),
        (5.55, 6.32), (5.72, 5.75), (5.88, 5.15), (6.05, 4.55),
        (6.16, 3.85), (6.24, 3.15), (6.48, 2.75), (6.72, 2.52),
        (6.80, 2.15), (6.68, 1.82), (6.42, 1.55), (6.28, 1.25),
        (6.02, 0.98), (5.60, 0.96), (5.15, 1.05), (4.70, 1.02),
        (4.28, 0.92), (3.85, 0.68), (3.40, 0.56), (3.08, 0.72),
        (3.04, 1.15), (3.08, 1.62), (2.75, 1.92), (2.28, 2.02),
        (1.95, 2.40), (1.72, 2.95), (1.42, 3.40), (1.02, 3.72),
    ]

    # Secondary upper-right curved teardrop island (slightly shifted right for open canyon matching original)
    branch_poly = [
        (7.38, 8.85), (7.64, 9.20), (8.02, 9.42), (8.42, 9.38),
        (8.70, 9.02), (8.82, 8.45), (8.94, 7.82), (9.12, 7.22),
        (9.38, 6.82), (9.66, 6.62), (9.82, 6.26), (9.76, 5.88),
        (9.50, 5.64), (9.18, 5.74), (9.04, 6.08), (8.98, 6.50),
        (8.78, 6.95), (8.54, 7.52), (8.36, 8.15), (8.20, 8.68),
        (7.92, 8.95), (7.58, 8.95),
    ]

    # Fine lattice points (dense pixel-square tapestry matching Nature original)
    step = 0.068
    p_main = _sample_polygon_grid(main_poly, step, rng, jitter=0.010, keep_prob=0.99)
    p_branch = _sample_polygon_grid(branch_poly, step, rng, jitter=0.008, keep_prob=0.99)

    # Organic boundary erosion (ragged realistic UMAP edges, solid interior)
    def erode_edges(pts, poly_xy, band=0.34):
        v = np.asarray(poly_xy)
        v_next = np.roll(v, -1, axis=0)
        seg = v_next - v
        seg_len2 = np.sum(seg * seg, axis=1) + 1e-12
        diff = pts[:, None, :] - v[None, :, :]
        t = np.clip(np.sum(diff * seg[None, :, :], axis=2) / seg_len2[None, :], 0.0, 1.0)
        proj = v[None, :, :] + t[:, :, None] * seg[None, :, :]
        dist = np.sqrt(np.min(np.sum((pts[:, None, :] - proj) ** 2, axis=2), axis=1))
        keep_p = np.where(dist < band, 0.35 + 0.65 * (dist / band) ** 0.65, 1.0)
        return pts[rng.random(len(pts)) < keep_p]

    p_main = erode_edges(p_main, main_poly, band=0.34)
    p_branch = erode_edges(p_branch, branch_poly, band=0.22)

    # Iconic internal white hole in the lower-middle of the primary island
    hx, hy = p_main[:, 0], p_main[:, 1]
    dx = hx - 3.68
    dy = hy - 2.52
    th = np.deg2rad(28.0)
    rx = dx * np.cos(th) + dy * np.sin(th)
    ry = -dx * np.sin(th) + dy * np.cos(th)
    hole_r = (rx / 0.42) ** 2 + (ry / 0.62) ** 2
    hole_keep = np.where(hole_r < 0.72, 0.0, np.where(hole_r < 1.25, (hole_r - 0.72) / 0.53, 1.0))
    p_main = p_main[rng.random(len(p_main)) < hole_keep]

    # Secondary tiny vertical notch gap near upper-left wing (around x=1.56, y=7.15)
    gx, gy = p_main[:, 0], p_main[:, 1]
    gap_r = ((gx - 1.56) / 0.30) ** 2 + ((gy - 7.15) / 0.42) ** 2
    p_main = p_main[gap_r > 0.68]

    # Sparse outer halo scatter dots matching real UMAP peripheral cells
    halo_main = [
        rng.normal([1.62, 7.15], [0.20, 0.22], size=(24, 2)),
        rng.normal([6.25, 3.60], [0.26, 0.52], size=(55, 2)),
        rng.normal([3.65, 2.58], [0.30, 0.36], size=(30, 2)),
        rng.normal([5.2, 1.15], [0.65, 0.18], size=(30, 2)),
    ]
    halo_branch = [
        rng.normal([8.35, 8.95], [0.42, 0.20], size=(26, 2)),
        rng.normal([8.90, 7.65], [0.20, 0.38], size=(24, 2)),
        rng.normal([9.46, 6.20], [0.20, 0.25], size=(160, 2)),
    ]

    p_all = np.vstack([p_main, p_branch] + halo_main + halo_branch)
    # Mark island membership (0 = main, 1 = branch)
    n_main = len(p_main) + sum(len(a) for a in halo_main)
    island = np.zeros(len(p_all), dtype=int)
    island[n_main:] = 1

    # Shuffle draw order slightly so high/low values interleave organically,
    # then plot high values slightly favored in core via natural alpha=1 squares
    x, y = p_all[:, 0], p_all[:, 1]
    is_b = island == 1

    # --- Feature 1: Top panel ("K" response, mirroring GZMK mRNA) ---
    # Strong golden orange-yellow core on right-center of main island (textured like Nature scRNA-seq)
    core1 = np.exp(-(((x - 4.78) / 1.28) ** 2 + ((y - 3.75) / 1.92) ** 2))
    core2 = np.exp(-(((x - 3.85) / 0.95) ** 2 + ((y - 4.45) / 1.32) ** 2))
    mait_trail = np.exp(-(((x - 2.88) / 0.62) ** 2 + ((y - 7.55) / 1.60) ** 2))
    gd_trail = np.exp(-(((x - 5.15) / 0.62) ** 2 + ((y - 5.65) / 0.85) ** 2))
    f1_main = 3.18 * np.maximum(core1, 0.80 * core2) + 1.62 * mait_trail + 1.48 * gd_trail
    suppress_left = np.clip((x - 1.90) / 1.75, 0.0, 1.0)
    suppress_bot = np.clip((y - 1.40) / 1.08, 0.0, 1.0)
    suppress_rm = 1.0 - 0.84 * np.exp(-(((x - 6.48) / 0.58) ** 2 + ((y - 2.08) / 0.72) ** 2))
    f1_main = f1_main * (0.28 + 0.72 * suppress_left) * (0.14 + 0.86 * suppress_bot) * suppress_rm

    # Branch island: vibrant purple-orange mid-spine, solid dark indigo lower bulb
    br_mid = np.exp(-(((x - 8.58) / 0.44) ** 2 + ((y - 8.18) / 0.92) ** 2))
    br_low_sup = np.clip((y - 6.72) / 0.52, 0.0, 1.0)
    f1_branch = 2.65 * br_mid * br_low_sup

    f1 = np.where(is_b, f1_branch, f1_main)
    noise1 = rng.normal(0.0, 0.64, size=len(x))
    drop1 = rng.random(len(x)) < np.where(f1 > 1.85, 0.11, 0.36)
    speck1 = rng.random(len(x)) < np.where((~is_b) & (x < 2.8) & (y > 3.2), 0.11, 0.0)
    f1 = f1 + noise1
    f1[drop1] *= 0.24
    f1[speck1] = rng.uniform(1.55, 2.95, size=np.sum(speck1))
    bulb_mask = is_b & (y < 6.62)
    f1[bulb_mask] = rng.uniform(0.0, 0.30, size=np.sum(bulb_mask))
    f1 = np.clip(f1, 0.0, 3.45)

    # --- Feature 2: Bottom-left panel ("A" intensity, mirroring CD4 protein) ---
    left_sig = 1.0 / (1.0 + np.exp((x - 3.38) / 0.48))
    bot_sup2 = 1.0 / (1.0 + np.exp(-(y - 2.25) / 0.42))
    peak_mod = 1.0 - 0.26 * np.exp(-(((x - 2.75) / 0.55) ** 2 + ((y - 8.35) / 0.85) ** 2))
    f2_main = 2.82 * left_sig * bot_sup2 * peak_mod + 0.55 * np.exp(-(((x - 1.15) / 1.05) ** 2 + ((y - 4.85) / 1.50) ** 2))
    f2_branch = np.full_like(x, 0.10)
    f2 = np.where(is_b, f2_branch, f2_main)
    f2 = f2 + rng.normal(0.0, 0.44, size=len(x))
    f2 = np.where((~is_b) & (x < 3.15) & (y > 2.6) & (rng.random(len(x)) < 0.22), f2 + rng.uniform(0.35, 0.95, size=len(x)), f2)
    f2 = np.where((is_b) & (rng.random(len(x)) < 0.04), rng.uniform(0.4, 0.95, size=len(x)), f2)
    f2 = np.clip(f2, 0.0, 3.45)

    # --- Feature 3: Bottom-right panel ("B" intensity, mirroring CD8a protein) ---
    right_sig = 1.0 / (1.0 + np.exp(-(x - 3.68) / 0.50))
    low_boost = 1.0 / (1.0 + np.exp((y - 3.85) / 0.68))
    tip_boost = np.exp(-(((x - 4.72) / 1.32) ** 2 + ((y - 1.72) / 1.25) ** 2))
    mait_b = 0.78 * np.exp(-(((x - 2.85) / 0.50) ** 2 + ((y - 7.75) / 1.25) ** 2))
    gd_b = 1.05 * np.exp(-(((x - 5.15) / 0.55) ** 2 + ((y - 5.65) / 0.80) ** 2))
    f3_main = 2.85 * np.clip(0.58 * right_sig * low_boost + 0.88 * tip_boost, 0.0, 1.15) + mait_b + gd_b
    f3_main = np.where((x < 2.2) & (y > 2.8), f3_main * 0.22, f3_main)
    f3_branch = 1.02 * np.exp(-(((x - 8.72) / 0.55) ** 2 + ((y - 7.55) / 1.15) ** 2))
    f3 = np.where(is_b, f3_branch, f3_main)
    f3 = f3 + rng.normal(0.0, 0.44, size=len(x))
    f3 = np.where((~is_b) & (y < 2.85) & (x > 3.5) & (rng.random(len(x)) < 0.26), f3 + rng.uniform(0.3, 0.90, size=len(x)), f3)
    f3 = np.clip(f3, 0.0, 3.45)

    # Sort softly (with slight jitter) so bright pixels pop cleanly like the original
    order1 = np.argsort(f1 + rng.normal(0, 0.48, size=len(x)))
    order2 = np.argsort(f2 + rng.normal(0, 0.48, size=len(x)))
    order3 = np.argsort(f3 + rng.normal(0, 0.48, size=len(x)))

    return p_all, (f1, f2, f3), (order1, order2, order3)


def _style_umap_axes(ax, label_fs=12.5, tick_len=6.0, lw=0.85):
    ax.set_xlim(-0.35, 10.15)
    ax.set_ylim(0.05, 9.85)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(lw)
    ax.spines["bottom"].set_linewidth(lw)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.set_xticks([0.0, 3.35, 6.70, 10.05])
    ax.set_yticks([1.95, 4.45, 6.95, 9.45])
    ax.set_xticklabels([])
    ax.set_yticklabels([])
    ax.tick_params(axis="both", which="major", direction="out", length=tick_len, width=lw, colors="#222222")
    ax.set_xlabel("UMAP1", fontsize=label_fs, labelpad=6, color="#1A1A1A")
    ax.set_ylabel("UMAP2", fontsize=label_fs, labelpad=6, color="#1A1A1A")


def _add_styled_colorbar(fig, cax, norm, cmap, title_text="归一化\n强度",
                         title_fs=11.0, tick_fs=11.0, tick_lw=1.1, pad_title=6):
    cb = matplotlib.colorbar.ColorbarBase(cax, cmap=cmap, norm=norm, orientation="vertical")
    cb.outline.set_visible(False)
    cb.set_ticks([0, 1, 2, 3])
    cb.set_ticklabels(["0", "1", "2", "3"])
    cb.ax.tick_params(axis="y", which="both", length=0, pad=5, labelsize=tick_fs, colors="#1A1A1A")

    # Crisp white inward horizontal tick notches on both sides (matching Nature original)
    for tv in (0, 1, 2, 3):
        cax.plot([0.0, 0.20], [tv, tv], color="#FFFFFF", linewidth=tick_lw, solid_capstyle="butt", zorder=5)
        cax.plot([0.80, 1.0], [tv, tv], color="#FFFFFF", linewidth=tick_lw, solid_capstyle="butt", zorder=5)

    # Title centered over colorbar + tick label block
    cax.text(0.85, 1.045, title_text, transform=cax.transAxes,
             ha="center", va="bottom", fontsize=title_fs, color="#1A1A1A", linespacing=1.15)
    return cb


def build_figure(out_png):
    cmap = _resolve_cmap()
    norm = mcolors.Normalize(vmin=0.0, vmax=3.45)

    pts, (f1, f2, f3), (o1, o2, o3) = _build_manifold(seed=202604)
    x, y = pts[:, 0], pts[:, 1]

    # Exact reference aspect ratio: 816 x 801 (AR = 1.019)
    fig = plt.figure(figsize=(8.16, 8.01), facecolor="#FFFFFF")

    # Subtle corner anchors inside figure frame so bbox_inches="tight" locks exact AR=1.019
    fig.text(0.004, 0.004, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.996, 0.996, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    # Panel tag 'g' top-left (bold sans-serif matching Nature layout)
    fig.text(0.048, 0.946, "g", fontsize=22, fontweight="bold", ha="left", va="center", color="#111111")

    # --- Top main panel ---
    ax_top = fig.add_axes([0.118, 0.455, 0.482, 0.415])
    ax_top.scatter(x[o1], y[o1], c=f1[o1], cmap=cmap, norm=norm,
                   s=7.2, marker="s", edgecolors="none", linewidths=0.0, rasterized=False)
    _style_umap_axes(ax_top, label_fs=12.8, tick_len=6.2, lw=0.9)
    # Place title cleanly centered over the main manifold peak area (well clear of 簇群 A+)
    ax_top.text(3.75, 10.62, "特征 $K$ 响应强度", fontsize=13.2, ha="center", va="bottom",
                color="#1A1A1A", clip_on=False)

    # Top panel colorbar positioned to the right, lowered slightly to leave clear room for 分支簇 C1- C2+
    cax_top = fig.add_axes([0.658, 0.505, 0.044, 0.205])
    _add_styled_colorbar(fig, cax_top, norm, cmap, title_text="归一化\n强度",
                         title_fs=11.4, tick_fs=11.8, tick_lw=1.2)

    # Top panel 8 callout annotations in pure ax_top data coordinates (zero overlap, 1:1 arrow layout)
    arrow_kw = dict(arrowstyle="-|>,head_length=0.45,head_width=0.25",
                    color="#111111", lw=1.25, shrinkA=2, shrinkB=1)

    # Draw text and arrow separately so each text bbox reflects actual glyphs tightly
    annotations = [
        # (text, xy_target_in_data, arrow_tail_in_data, text_pos_in_data, ha, va)
        ("簇群 A$^+$", (1.58, 7.15), (1.12, 9.52), (0.95, 9.65), "center", "bottom"),
        ("顶端簇\nM", (2.82, 8.85), (3.96, 8.68), (4.08, 8.65), "left", "center"),
        ("过渡簇 $\\gamma\\delta$", (5.52, 6.22), (6.22, 7.08), (6.45, 7.42), "center", "center"),
        ("分支簇 C1$^+$ C2$^-$", (8.42, 9.15), (9.35, 10.48), (9.65, 10.65), "center", "bottom"),
        ("分支簇 C1$^-$ C2$^+$", (9.58, 6.55), (11.65, 8.88), (12.25, 9.05), "center", "bottom"),
        ("高响应簇\nK$^+$ B$^+$", (4.85, 3.65), (6.95, 4.22), (8.05, 4.45), "center", "center"),
        ("边界簇\nH$^+$ A$^+$", (6.72, 2.28), (7.45, 2.22), (8.35, 2.20), "center", "center"),
        ("末端簇 H$^+$ B$^+$", (6.12, 1.25), (7.45, 0.90), (9.15, 0.78), "center", "center"),
    ]
    for text, xy_data, xy_tail, xy_text, ha, va in annotations:
        ax_top.text(
            xy_text[0], xy_text[1], text,
            ha=ha, va=va, fontsize=11.0, color="#1A1A1A",
            linespacing=1.18, clip_on=False, zorder=10,
        )
        ax_top.annotate(
            "",
            xy=xy_data,
            xytext=xy_tail,
            arrowprops=arrow_kw,
            annotation_clip=False,
            zorder=9,
        )

    # --- Bottom-left panel ---
    ax_bl = fig.add_axes([0.098, 0.095, 0.308, 0.275])
    ax_bl.scatter(x[o2], y[o2], c=f2[o2], cmap=cmap, norm=norm,
                  s=3.4, marker="s", edgecolors="none", linewidths=0.0, rasterized=False)
    _style_umap_axes(ax_bl, label_fs=12.4, tick_len=5.5, lw=0.85)
    ax_bl.set_title("特征 $A$ 强度", fontsize=13.0, pad=8, color="#1A1A1A")

    cax_bl = fig.add_axes([0.418, 0.130, 0.032, 0.132])
    _add_styled_colorbar(fig, cax_bl, norm, cmap, title_text="归一化\n强度",
                         title_fs=10.8, tick_fs=11.0, tick_lw=1.0)

    # --- Bottom-right panel ---
    ax_br = fig.add_axes([0.562, 0.095, 0.308, 0.275])
    ax_br.scatter(x[o3], y[o3], c=f3[o3], cmap=cmap, norm=norm,
                  s=3.4, marker="s", edgecolors="none", linewidths=0.0, rasterized=False)
    _style_umap_axes(ax_br, label_fs=12.4, tick_len=5.5, lw=0.85)
    ax_br.set_title("特征 $B$ 强度", fontsize=13.0, pad=8, color="#1A1A1A")

    cax_br = fig.add_axes([0.882, 0.130, 0.032, 0.132])
    _add_styled_colorbar(fig, cax_br, norm, cmap, title_text="归一化\n强度",
                         title_fs=10.8, tick_fs=11.0, tick_lw=1.0)

    out_path = Path(out_png)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)
