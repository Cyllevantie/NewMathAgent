# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MplPath
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D
import numpy as np
from scipy.ndimage import gaussian_filter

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


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal.extend(pal)
        umap_colors = [pal[0], pal[1], pal[2], pal[3], pal[4], pal[5], pal[6]]
        box_colors = [pal[1], pal[0], pal[5]]
        motif_colors = {
            "C": pal[0],
            "A": pal[2],
            "G": pal[3],
            "S": pal[1],
        }
        edit_band_top = mcolors.to_rgba(pal[0], alpha=0.28)
        edit_band_bot = mcolors.to_rgba(pal[6], alpha=0.28)
    else:
        # Exact colors sampled from reference image
        umap_colors = [
            "#2D6DA3",  # 状态 1 (top legend, blue)
            "#318C44",  # 状态 2 (green)
            "#826D19",  # 状态 3 (olive)
            "#E6BC48",  # 状态 4 (gold)
            "#F0A98A",  # 状态 5 (peach/salmon)
            "#ED742B",  # 状态 6 (orange)
            "#7D2B8A",  # 状态 7 (purple)
        ]
        box_colors = [
            "#30943C",  # 方法 A (green)
            "#2B729E",  # 方法 B (blue)
            "#E47C24",  # 无先验对照 (orange)
        ]
        motif_colors = {
            "C": "#245BA6",
            "A": "#CE2727",
            "G": "#F4AE1A",
            "S": "#2E8C46",
        }
        edit_band_top = "#C7D2E5"
        edit_band_bot = "#D4D7DC"

    if cmap_name:
        cmap_signal = plt.get_cmap(cmap_name)
        cmap_heat = plt.get_cmap(cmap_name)
    else:
        cmap_signal = mcolors.LinearSegmentedColormap.from_list(
            "signal_ref",
            ["#E2E0EA", "#C8C1DC", "#A698CE", "#7D6EB4", "#3F59B4"],
        )
        cmap_heat = mcolors.LinearSegmentedColormap.from_list(
            "heat_ref",
            ["#FFFFFF", "#FCE6E4", "#F7AEAA", "#F16761", "#E7332C", "#CE1F1B"],
        )

    return umap_colors, box_colors, motif_colors, edit_band_top, edit_band_bot, cmap_signal, cmap_heat


def _make_ring_blob(rng, n, cx, cy, rx, ry, inner_frac=0.0, angle=0.0, noise=0.14):
    theta = rng.uniform(0, 2 * np.pi, n)
    if inner_frac > 0:
        u = rng.uniform(inner_frac ** 2, 1.0, n)
        r = np.sqrt(u) + rng.normal(0, noise, n)
    else:
        r = np.sqrt(rng.uniform(0, 1.0, n)) * (1.0 + rng.normal(0, noise * 0.6, n))
    r = np.clip(r, 0.0, 1.28)
    x = r * rx * np.cos(theta)
    y = r * ry * np.sin(theta)
    ca, sa = np.cos(angle), np.sin(angle)
    xr = cx + x * ca - y * sa
    yr = cy + x * sa + y * ca
    return xr, yr


def _generate_umap_data(rng):
    xs, ys, labels, sigs = [], [], [], []

    # 状态 7 (bottom-left large crescent/ring, purple)
    x, y = _make_ring_blob(rng, 880, -2.35, -1.95, 1.85, 1.35, inner_frac=0.20, angle=0.35, noise=0.13)
    s = np.clip(rng.normal(62, 26, len(x)) + 14 * np.sin(x * 1.1) + 12 * np.cos(y * 1.2), 8, 152)
    # Sparse edge tail up-left
    x2, y2 = _make_ring_blob(rng, 105, -3.75, -0.45, 0.42, 0.70, inner_frac=0.0, angle=-0.25, noise=0.16)
    s2 = np.clip(rng.normal(72, 24, len(x2)), 12, 148)
    # Couple sparse dots along bridge toward top cluster
    xb = np.array([-0.75, -0.95, -0.45, -1.15]) + rng.normal(0, 0.08, 4)
    yb = np.array([2.25, 2.55, 2.75, 2.15]) + rng.normal(0, 0.08, 4)
    sb = rng.uniform(55, 118, 4)
    xs.append(np.concatenate([x, x2, xb]))
    ys.append(np.concatenate([y, y2, yb]))
    labels.append(np.full(len(x) + len(x2) + 4, 6, dtype=int))
    sigs.append(np.concatenate([s, s2, sb]))

    # 状态 6 (central huge orange cluster with slight hollow region)
    x1, y1 = _make_ring_blob(rng, 1420, -0.60, 0.30, 1.68, 1.65, inner_frac=0.08, angle=0.2, noise=0.16)
    # Punch soft internal crescent gap matching reference
    gap_mask = ~(((x1 + 0.80) ** 2 / 0.36 + (y1 + 0.10) ** 2 / 0.20 < 1.0) & (rng.random(len(x1)) < 0.76))
    x1, y1 = x1[gap_mask], y1[gap_mask]
    # Left lower extension lobe of orange
    x1b, y1b = _make_ring_blob(rng, 250, -2.25, -0.15, 0.52, 0.82, inner_frac=0.0, angle=-0.35, noise=0.15)
    # Scattered orange points inside purple & left edge
    x1c = rng.normal(-2.65, 0.75, 62)
    y1c = rng.normal(-1.50, 0.72, 62)
    x1d = np.array([-1.05, -0.82, -0.60, -0.28, -0.52, 0.05]) + rng.normal(0, 0.07, 6)
    y1d = np.array([2.10, 2.38, 2.68, 2.95, 3.12, 3.30]) + rng.normal(0, 0.07, 6)
    xo = np.concatenate([x1, x1b, x1c, x1d])
    yo = np.concatenate([y1, y1b, y1c, y1d])
    so = np.clip(rng.normal(54, 22, len(xo)) + 14 * (xo < -1.0) + 10 * rng.normal(0, 1, len(xo)), 6, 145)
    xs.append(xo)
    ys.append(yo)
    labels.append(np.full(len(xo), 5, dtype=int))
    sigs.append(so)

    # 状态 4 (yellow oval left-middle)
    x, y = _make_ring_blob(rng, 210, -3.95, 0.65, 0.35, 0.58, inner_frac=0.0, angle=-0.22, noise=0.14)
    # Small overlap dots near bottom of orange/purple
    x_e, y_e = _make_ring_blob(rng, 22, -2.2, -1.25, 0.25, 0.22, inner_frac=0.0, angle=0.0, noise=0.15)
    xs.append(np.concatenate([x, x_e]))
    ys.append(np.concatenate([y, y_e]))
    labels.append(np.full(len(x) + len(x_e), 3, dtype=int))
    sigs.append(np.clip(rng.normal(72, 22, len(x) + len(x_e)), 18, 145))

    # 状态 2 (top-right green ring cluster with arch)
    x, y = _make_ring_blob(rng, 340, 0.95, 4.15, 0.65, 0.92, inner_frac=0.45, angle=0.08, noise=0.15)
    x_top, y_top = _make_ring_blob(rng, 100, 0.65, 4.65, 0.55, 0.35, inner_frac=0.0, angle=-0.2, noise=0.18)
    x_tr = np.array([0.08, 0.16, 0.28, -0.05, -0.35]) + rng.normal(0, 0.05, 5)
    y_tr = np.array([3.35, 3.05, 3.55, 2.85, 2.60]) + rng.normal(0, 0.05, 5)
    xg = np.concatenate([x, x_top, x_tr])
    yg = np.concatenate([y, y_top, y_tr])
    sg = np.clip(rng.normal(66, 26, len(xg)), 12, 150)
    xs.append(xg)
    ys.append(yg)
    labels.append(np.full(len(xg), 1, dtype=int))
    sigs.append(sg)

    # 状态 3 (tiny olive cluster left of green)
    x, y = _make_ring_blob(rng, 22, -0.82, 4.28, 0.13, 0.11, inner_frac=0.0, angle=0.0, noise=0.18)
    xs.append(x)
    ys.append(y)
    labels.append(np.full(len(x), 2, dtype=int))
    sigs.append(np.clip(rng.normal(52, 18, len(x)), 15, 110))

    # 状态 1 (far right blue diagonal streak)
    t = rng.uniform(-0.48, 0.48, 72)
    x = 3.25 + t * 0.72 + rng.normal(0, 0.04, 72)
    y = 0.85 - t * 0.78 + rng.normal(0, 0.04, 72)
    xs.append(x)
    ys.append(y)
    labels.append(np.full(len(x), 0, dtype=int))
    sigs.append(np.clip(rng.normal(82, 22, len(x)), 22, 148))

    # 状态 5 (far right bottom peach/salmon elongated cluster)
    x, y = _make_ring_blob(rng, 235, 3.05, -2.05, 0.68, 0.27, inner_frac=0.0, angle=-0.72, noise=0.14)
    xs.append(x)
    ys.append(y)
    labels.append(np.full(len(x), 4, dtype=int))
    sigs.append(np.clip(rng.normal(74, 24, len(x)), 16, 148))

    x_all = np.concatenate(xs)
    y_all = np.concatenate(ys)
    l_all = np.concatenate(labels)
    s_all = np.concatenate(sigs)
    return x_all, y_all, l_all, s_all


def _draw_umap_arrows(ax, x0, y0, dx, dy, label_x="维度 1", label_y="维度 2", fs=8.5):
    ax.annotate(
        "", xy=(x0 + dx, y0), xytext=(x0, y0),
        xycoords="axes fraction", textcoords="axes fraction",
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.25", color="#1A1A1A", lw=1.0),
    )
    ax.annotate(
        "", xy=(x0, y0 + dy), xytext=(x0, y0),
        xycoords="axes fraction", textcoords="axes fraction",
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.25", color="#1A1A1A", lw=1.0),
    )
    ax.text(
        x0 + dx * 0.48, y0 - 0.018, label_x,
        transform=ax.transAxes, ha="center", va="top", fontsize=fs, color="#1A1A1A",
    )
    ax.text(
        x0 - 0.018, y0 + dy * 0.48, label_y,
        transform=ax.transAxes, ha="right", va="center", rotation=90, fontsize=fs, color="#1A1A1A",
    )


def _draw_motif_logo(ax, motif_colors):
    # 15 positions: list of (letter, height), bottom to top
    # Uses desensitized generic tokens C, A, G, S keeping identical colorful stacked logo rhythm
    logo_data = [
        [("G", 0.08), ("S", 0.08), ("A", 0.07)],
        [("G", 0.14), ("A", 0.12), ("C", 0.09)],
        [("G", 0.12), ("A", 0.10)],
        [("C", 1.92)],
        [("S", 0.08), ("A", 0.08), ("C", 1.18)],
        [("G", 0.22), ("A", 0.68)],
        [("S", 0.20), ("G", 0.18), ("C", 0.56)],
        [("S", 0.15), ("C", 0.38)],
        [("A", 1.38)],
        [("G", 1.88)],
        [("A", 0.28), ("G", 1.10)],
        [("S", 0.30), ("G", 0.92)],
        [("C", 1.86)],
        [("S", 0.16), ("A", 0.14), ("G", 1.48)],
        [("A", 0.24), ("C", 0.18), ("G", 0.64)],
    ]

    font_prop = matplotlib.font_manager.FontProperties(family="DejaVu Sans", weight="bold")
    for idx, stack in enumerate(logo_data, start=1):
        y_base = 0.0
        for ch, h in stack:
            if h < 0.03:
                continue
            tp = TextPath((0, 0), ch, size=1.0, prop=font_prop)
            bbox = tp.get_extents()
            sx = 0.88 / bbox.width
            sy = h / bbox.height
            trans = (
                Affine2D()
                .translate(-bbox.x0, -bbox.y0)
                .scale(sx, sy)
                .translate(idx - 0.44, y_base)
            )
            verts = trans.transform(tp.vertices)
            path = MplPath(verts, tp.codes)
            patch = PathPatch(path, facecolor=motif_colors[ch], edgecolor="none", antialiased=True)
            ax.add_patch(patch)
            y_base += h

    ax.set_xlim(0.42, 15.58)
    ax.set_ylim(0.0, 2.05)
    ax.set_xticks(np.arange(1, 16))
    ax.set_xticklabels([str(i) for i in range(1, 16)], fontsize=6.5)
    ax.set_yticks([0, 2])
    ax.set_yticklabels(["0", "2"], fontsize=7.5)
    ax.set_ylabel("信息量 (bit)", fontsize=8.0, labelpad=2)
    ax.tick_params(axis="x", length=2.2, pad=1.5)
    ax.tick_params(axis="y", length=2.5, pad=2.0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.set_title("典型模式", fontsize=11.0, pad=5, fontweight="normal")
    ax.text(
        1.0, -0.25, "显著性: 1.6e-236",
        transform=ax.transAxes, ha="right", va="top", fontsize=9.0, color="#1A1A1A",
    )


def _generate_heatmaps(rng, n=210):
    ii, jj = np.indices((n, n))
    dist = np.abs(ii - jj)

    # Strong diagonal distance decay + gentle long-range floor matching real interaction maps
    mat = 0.85 * np.exp(-dist / 16.0) + 0.22 * np.exp(-dist / 120.0) + 0.03

    # Hierarchical block domains (TAD-like structures)
    blocks = [
        (0, 38, 0.22),
        (0, 22, 0.10),
        (38, 92, 0.19),
        (38, 60, 0.11),
        (60, 92, 0.12),
        (92, 146, 0.22),
        (92, 118, 0.11),
        (118, 146, 0.13),
        (146, 184, 0.24),
        (146, 166, 0.11),
        (184, 210, 0.26),
        # Subtle off-diagonal mega-blocks
        (38, 146, 0.11),
        (92, 184, 0.10),
        (0, 146, 0.05),
        (38, 210, 0.06),
    ]
    for a, b, amp in blocks:
        mat[a:b, a:b] += amp

    # Architectural cross-stripes at salient anchors
    anchors = [36, 52, 92, 144, 158, 178]
    for pos in anchors:
        w = 2 if pos in (92, 144) else 1
        lo, hi = max(0, pos - w), min(n, pos + w + 1)
        decay = np.exp(-np.abs(np.arange(n) - pos) / 140.0)
        mat[lo:hi, :] += 0.12 * decay[None, :]
        mat[:, lo:hi] += 0.12 * decay[:, None]

    # Subtle corner peaks (loops)
    for r, c, amp in [(38, 92, 0.22), (92, 144, 0.28), (144, 178, 0.26), (52, 144, 0.15), (92, 178, 0.18)]:
        blob = np.exp(-((ii - r) ** 2 + (jj - c) ** 2) / 15.0)
        mat += amp * (blob + blob.T)

    # Prediction heatmap: smooth clean architectural features
    pred = gaussian_filter(mat, sigma=1.15)
    pred = 0.5 * (pred + pred.T)
    diag_sharp = 0.34 * np.exp(-dist / 3.8)
    pred = pred + diag_sharp
    pred = np.clip(pred, 0.0, None)
    pred = pred / np.percentile(pred, 99.4)
    pred = np.clip(pred, 0.0, 1.0)

    # Measured heatmap: granular full-square contact map with realistic sparse red specks
    obs_base = gaussian_filter(mat, sigma=0.72) + 0.30 * np.exp(-dist / 3.2)
    obs_base = np.clip(obs_base / np.percentile(obs_base, 99.3), 0.0, 1.0)
    speckle = rng.gamma(shape=1.45, scale=1.0 / 1.45, size=(n, n))
    far_noise = rng.exponential(0.055, size=(n, n)) * (rng.random((n, n)) < 0.72)
    obs = obs_base * speckle + far_noise * (dist > 5)
    obs = 0.5 * (obs + obs.T)
    drop_prob = np.clip((dist / 260.0) * 0.26, 0.0, 0.24)
    mask = rng.random((n, n)) > drop_prob
    mask = np.triu(mask)
    mask = mask | mask.T
    obs = obs * mask
    obs = np.clip(obs, 0.0, 1.0)
    obs[np.arange(n), np.arange(n)] = 1.0
    return pred, obs


def _beeswarm_jitter(rng, vals, base_x, spread=0.10):
    bins = np.linspace(vals.min() - 0.01, vals.max() + 0.01, 22)
    xs = np.empty_like(vals)
    for b0, b1 in zip(bins[:-1], bins[1:]):
        idx = np.where((vals >= b0) & (vals < b1))[0]
        m = len(idx)
        if m == 0:
            continue
        order = rng.permutation(m)
        if m == 1:
            offsets = np.array([0.0])
        else:
            half = min(spread, 0.022 * m)
            offsets = np.linspace(-half, half, m) + rng.normal(0, 0.008, m)
        xs[idx[order]] = base_x + offsets
    return xs


def build_figure(out_png: Path) -> None:
    rng = np.random.default_rng(420863)
    umap_colors, box_colors, motif_colors, edit_band_top, edit_band_bot, cmap_signal, cmap_heat = _resolve_colors()

    # Exact target aspect ratio: 2896 / 2240 = 1.292857
    fig = plt.figure(figsize=(12.93, 10.0), facecolor="#FFFFFF")

    # Invisible full-canvas anchor axis to lock aspect ratio under bbox_inches='tight'
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.plot([0.0, 1.0], [0.0, 1.0], color="#FFFFFF", alpha=0.01, lw=0.1)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.set_zorder(-10)

    # Panel labels A..F
    label_kw = dict(fontsize=14.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.009, 0.986, "A", **label_kw)
    fig.text(0.515, 0.986, "B", **label_kw)
    fig.text(0.422, 0.574, "C", **label_kw)
    fig.text(0.722, 0.574, "D", **label_kw)
    fig.text(0.009, 0.383, "E", **label_kw)
    fig.text(0.520, 0.383, "F", **label_kw)

    # Generate shared UMAP data
    ux, uy, ul, us = _generate_umap_data(rng)

    # ------------------ Panel A: Discrete UMAP ------------------
    ax_a = fig.add_axes([0.015, 0.408, 0.450, 0.552], frameon=False)
    order_a = rng.permutation(len(ux))
    pt_colors_a = [umap_colors[i] for i in ul[order_a]]
    ax_a.scatter(
        ux[order_a], uy[order_a],
        c=pt_colors_a, s=14.5, alpha=0.92, edgecolors="none", rasterized=True,
    )
    ax_a.set_xlim(-4.95, 4.10)
    ax_a.set_ylim(-4.15, 5.25)
    ax_a.set_xticks([])
    ax_a.set_yticks([])
    ax_a.set_title("样本流形：离散簇群", fontsize=13.5, pad=4, color="#111111")
    _draw_umap_arrows(ax_a, 0.042, 0.032, 0.14, 0.115, "维度 1", "维度 2", fs=9.0)

    # Legend for Panel A placed cleanly at top-right between A and B
    legend_handles = [
        plt.Line2D(
            [0], [0], marker="o", color="w", linestyle="none",
            markerfacecolor=umap_colors[i], markeredgecolor="#1A1A1A",
            markeredgewidth=0.9, markersize=9.5, label=f"状态 {i + 1}",
        )
        for i in range(7)
    ]
    ax_a.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.815, 0.995),
        frameon=False,
        fontsize=12.0,
        handletextpad=0.35,
        labelspacing=0.45,
        borderaxespad=0.0,
    )

    # ------------------ Panel B: Continuous Signal UMAP ------------------
    ax_b = fig.add_axes([0.555, 0.592, 0.368, 0.368], frameon=False)
    # Sort so higher signal points stand out slightly like the reference
    order_b = np.argsort(us)
    sc_b = ax_b.scatter(
        ux[order_b], uy[order_b],
        c=us[order_b], cmap=cmap_signal, vmin=0, vmax=160,
        s=12.5, alpha=0.86, edgecolors="none", rasterized=True,
    )
    ax_b.set_xlim(-4.95, 4.10)
    ax_b.set_ylim(-4.15, 5.25)
    ax_b.set_xticks([])
    ax_b.set_yticks([])
    ax_b.set_title("样本流形：连续信号", fontsize=13.5, pad=4, color="#111111")
    _draw_umap_arrows(ax_b, 0.045, 0.035, 0.16, 0.145, "维度 1", "维度 2", fs=8.0)

    # Colorbar for Panel B
    cax_b = fig.add_axes([0.928, 0.678, 0.015, 0.185])
    cb = fig.colorbar(sc_b, cax=cax_b)
    cb.outline.set_visible(False)
    cb.set_ticks([0, 40, 80, 120, 160])
    cb.ax.tick_params(labelsize=11.0, length=0, pad=5)

    # ------------------ Panel C: Feature Window Profile (2 stacked) ------------------
    x_pos = np.arange(-100, 101)
    # Top: peak with central footprint oscillation
    base_top = 4.0 + 18.0 * np.exp(-(x_pos / 34.0) ** 2) + 8.0 * np.exp(-(x_pos / 12.0) ** 2)
    osc = np.where(
        np.abs(x_pos) <= 13,
        14.0 * np.cos(x_pos * 1.45) * np.exp(-(x_pos / 9.5) ** 2),
        0.0,
    )
    noise_top = rng.normal(0, 1.8, len(x_pos))
    y_top = np.clip(base_top + osc + noise_top, 1.5, 55.0)
    band_top = 3.5 + 9.0 * np.exp(-(x_pos / 38.0) ** 2) + np.abs(rng.normal(0, 1.4, len(x_pos)))

    # Bottom: flat background
    y_bot = np.clip(5.2 + 1.8 * np.exp(-(x_pos / 55.0) ** 2) + rng.normal(0, 1.4, len(x_pos)), 1.0, 16.0)
    band_bot = 3.2 + np.abs(rng.normal(0, 1.0, len(x_pos)))

    ax_c1 = fig.add_axes([0.460, 0.494, 0.248, 0.056])
    ax_c1.fill_between(x_pos, np.clip(y_top - band_top, 0, 60), np.clip(y_top + band_top, 0, 60),
                       color=edit_band_top, linewidth=0.5, edgecolor="#8A9BB8", alpha=0.85)
    ax_c1.plot(x_pos, y_top, color="#111111", lw=0.75)
    ax_c1.set_xlim(-100, 100)
    ax_c1.set_ylim(0, 60)
    ax_c1.set_yticks([0, 60])
    ax_c1.set_yticklabels(["0", "60"], fontsize=7.5)
    ax_c1.set_xticks([])
    ax_c1.text(0.02, 0.88, "目标峰值区", transform=ax_c1.transAxes, fontsize=8.5, va="top", ha="left")
    ax_c1.spines["top"].set_visible(False)
    ax_c1.spines["right"].set_visible(False)
    ax_c1.spines["left"].set_linewidth(0.8)
    ax_c1.spines["bottom"].set_linewidth(0.8)
    ax_c1.tick_params(axis="y", length=2.5, pad=2)
    ax_c1.set_title("特征窗口分布", fontsize=11.0, pad=5)

    ax_c2 = fig.add_axes([0.460, 0.418, 0.248, 0.056])
    ax_c2.fill_between(x_pos, np.clip(y_bot - band_bot, 0, 60), np.clip(y_bot + band_bot, 0, 60),
                       color=edit_band_bot, linewidth=0.5, edgecolor="#9FA4AC", alpha=0.85)
    ax_c2.plot(x_pos, y_bot, color="#111111", lw=0.7)
    ax_c2.set_xlim(-100, 100)
    ax_c2.set_ylim(0, 60)
    ax_c2.set_yticks([0, 60])
    ax_c2.set_yticklabels(["0", "60"], fontsize=7.5)
    ax_c2.set_xticks([-100, 0, 100])
    ax_c2.set_xticklabels(["-100", "0", "100"], fontsize=7.5)
    ax_c2.text(0.02, 0.88, "背景对照区", transform=ax_c2.transAxes, fontsize=8.5, va="top", ha="left")
    ax_c2.spines["top"].set_visible(False)
    ax_c2.spines["right"].set_visible(False)
    ax_c2.spines["left"].set_linewidth(0.8)
    ax_c2.spines["bottom"].set_linewidth(0.8)
    ax_c2.tick_params(axis="both", length=2.5, pad=2)

    fig.text(0.431, 0.484, "事件计数", rotation=90, va="center", ha="center", fontsize=8.5, color="#111111")

    # ------------------ Panel D: Motif Logo ------------------
    ax_d = fig.add_axes([0.762, 0.422, 0.222, 0.122])
    _draw_motif_logo(ax_d, motif_colors)

    # ------------------ Panel E: Dual Interaction Heatmaps ------------------
    pred_mat, obs_mat = _generate_heatmaps(rng, n=210)
    fig.text(0.262, 0.380, "状态 6 交互矩阵", fontsize=13.5, ha="center", va="top", color="#111111")

    ticks_h = [0, 25, 50, 75, 100, 125, 150, 175, 200]
    ax_e1 = fig.add_axes([0.036, 0.056, 0.214, 0.278])
    ax_e1.imshow(pred_mat, cmap=cmap_heat, vmin=0.0, vmax=1.0, origin="upper", interpolation="nearest", aspect="equal")
    ax_e1.set_xticks(ticks_h)
    ax_e1.set_yticks(ticks_h)
    ax_e1.tick_params(labelsize=7.5, length=2.5, pad=2)
    ax_e1.set_title("模型预测 (8k 分辨率)", fontsize=11.0, pad=5)
    for sp in ax_e1.spines.values():
        sp.set_linewidth(0.8)

    ax_e2 = fig.add_axes([0.274, 0.056, 0.214, 0.278])
    ax_e2.imshow(obs_mat, cmap=cmap_heat, vmin=0.0, vmax=1.0, origin="upper", interpolation="nearest", aspect="equal")
    ax_e2.set_xticks(ticks_h)
    ax_e2.set_yticks(ticks_h)
    ax_e2.tick_params(labelsize=7.5, length=2.5, pad=2)
    ax_e2.set_title("实测矩阵 (10k 分辨率)", fontsize=11.0, pad=5)
    for sp in ax_e2.spines.values():
        sp.set_linewidth(0.8)

    fig.text(0.036, 0.024, "区段 5: 95318635–97415787", fontsize=10.5, ha="left", va="center", color="#1A1A1A")

    # ------------------ Panel F: Boxplot + Swarm Dots ------------------
    g1 = np.concatenate([
        rng.normal(0.798, 0.036, 68),
        np.array([0.642, 0.618, 0.595, 0.512, 0.502, 0.382]),
    ])
    g1 = np.clip(g1, 0.35, 0.878)

    g2 = np.concatenate([
        rng.normal(0.782, 0.044, 65),
        np.array([0.612, 0.585, 0.562, 0.492, 0.408, 0.365]),
    ])
    g2 = np.clip(g2, 0.33, 0.865)

    g3 = np.concatenate([
        rng.normal(0.688, 0.072, 66),
        np.array([0.485, 0.472, 0.422, 0.405, 0.392, 0.228, 0.221]),
    ])
    g3 = np.clip(g3, 0.20, 0.835)

    groups = [g1, g2, g3]
    ax_f = fig.add_axes([0.578, 0.056, 0.404, 0.285])
    bp = ax_f.boxplot(
        groups,
        positions=[1, 2, 3],
        widths=0.74,
        patch_artist=True,
        showfliers=False,
        medianprops=dict(color="#222222", linewidth=1.15),
        whiskerprops=dict(color="#222222", linewidth=1.0),
        capprops=dict(color="#222222", linewidth=1.0),
        boxprops=dict(edgecolor="#222222", linewidth=1.0),
    )
    for patch, col in zip(bp["boxes"], box_colors):
        patch.set_facecolor(col)

    for idx, vals in enumerate(groups, start=1):
        jx = _beeswarm_jitter(rng, vals, idx, spread=0.105)
        ax_f.scatter(jx, vals, s=11.5, color="#111111", alpha=0.92, edgecolors="none", zorder=3)

    ax_f.set_xlim(0.46, 3.54)
    ax_f.set_ylim(0.18, 0.915)
    ax_f.set_xticks([1, 2, 3])
    ax_f.set_xticklabels(["方法 A (基准)", "方法 B (预测)", "无先验对照"], fontsize=11.5)
    ax_f.set_yticks(np.arange(0.2, 0.95, 0.1))
    ax_f.set_yticklabels([f"{v:.1f}" for v in np.arange(0.2, 0.95, 0.1)], fontsize=9.0)
    ax_f.set_ylabel("实测与预测相关系数", fontsize=10.5, labelpad=6)
    ax_f.set_title("状态 6 相关性评估", fontsize=13.0, pad=5)
    ax_f.tick_params(axis="x", length=3.0, pad=5)
    ax_f.tick_params(axis="y", length=3.0, pad=3)
    for sp in ax_f.spines.values():
        sp.set_linewidth(0.85)
        sp.set_color("#222222")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
