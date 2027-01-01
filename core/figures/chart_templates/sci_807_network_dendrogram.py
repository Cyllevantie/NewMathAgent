# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import FancyBboxPatch, Rectangle
import matplotlib.gridspec as gridspec
import numpy as np
from scipy.cluster.hierarchy import linkage, dendrogram
from scipy.spatial.distance import pdist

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
    """Return exact reference palette by default, or recolor cleanly under theme override."""
    pal_override = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_override = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_override:
        p = get_palette("auto")
        if len(p) < 10:
            p = (list(p) * 3)[:10]
        disc = {
            "a_clusters": list(p[:9]),
            "c_clusters": [p[0], p[1], p[2], p[3]],
            "e_clusters": [p[4], p[0]],
            "g_clusters": [p[1], p[2]],
            "i_clusters": [p[3], p[7]],
            "k_pos": p[2],
            "k_dark": p[0],
            "l_pos": p[1],
            "l_dark": p[5],
            "m_bar": p[0],
            "m_edge": p[4],
            "n_bar": p[1],
            "n_edge": p[5],
            "q_hi": p[1],
            "q_lo": "#DFDFDD",
            "q_box": p[0],
            "o_box": p[2],
            "km_low": p[2],
            "km_high": p[1],
            "bg": "#EDEDED",
            "base_gray": "#C8C9C8",
        }
        cmap_feat_a = LinearSegmentedColormap.from_list("re_feat_a", ["#C8C9C8", p[0], p[1]])
        cmap_feat_b = LinearSegmentedColormap.from_list("re_feat_b", ["#C8C9C8", p[2], p[3]])
        cmap_o = LinearSegmentedColormap.from_list("re_o", ["#DCE3E0", p[2], p[0]])
        cmap_p = LinearSegmentedColormap.from_list("re_p", [p[2], "#F0EFEA", p[1]])
    else:
        disc = {
            "a_clusters": [
                "#C47528",  # 0 top-left orange-brown
                "#9A8D32",  # 1 lower-right olive-yellow
                "#508935",  # 2 central rich green
                "#4C6E81",  # 3 left slate blue-teal
                "#789A48",  # 4 bottom-left sage green
                "#6B7542",  # 5 top-right olive
                "#BA9C53",  # 6 middle-right warm tan
                "#8EA4AE",  # 7 far-left light blue-gray
                "#666A68",  # 8 tiny bottom-left dark gray
            ],
            "c_clusters": ["#4C82B6", "#C85038", "#8C7062", "#69B0A6"],
            "e_clusters": ["#C8BC9E", "#2F6388"],
            "g_clusters": ["#4C6E8F", "#C9853B"],
            "i_clusters": ["#B98A99", "#AEB3B8"],
            "k_pos": "#46583E",
            "k_dark": "#5D655A",
            "l_pos": "#9E4F4C",
            "l_dark": "#4B4C4A",
            "m_bar": "#788367",
            "m_edge": "#3C4233",
            "n_bar": "#AD7E86",
            "n_edge": "#593E43",
            "q_hi": "#9E535F",
            "q_lo": "#F3F2F0",
            "q_box": "#1B5EB8",
            "o_box": "#C82828",
            "km_low": "#6FB1A4",
            "km_high": "#D48262",
            "bg": "#EDEDED",
            "base_gray": "#C0C2C4",
        }
        cmap_feat_a = LinearSegmentedColormap.from_list("ref_feat_a", ["#C0C2C4", "#9E95B5", "#483E6B"])
        cmap_feat_b = LinearSegmentedColormap.from_list("ref_feat_b", ["#C2C4C6", "#8B7FD6", "#3E2DD4"])
        cmap_o = LinearSegmentedColormap.from_list("ref_o", ["#C6DDD5", "#89A99D", "#4F786B"])
        cmap_p = LinearSegmentedColormap.from_list("ref_p", ["#5E6A58", "#B5BAAC", "#F0EBE3", "#D89A6C", "#C16C34"])

    if cmap_override:
        cm = plt.get_cmap(cmap_override)
        cmap_feat_a = cm
        cmap_feat_b = cm
        cmap_o = cm
        cmap_p = cm

    return disc, cmap_feat_a, cmap_feat_b, cmap_o, cmap_p


def _draw_umap_axes_arrows(ax, x0, y0, dx, dy, lx="嵌入轴 1", ly="嵌入轴 2", fs=6.0):
    ax.annotate(
        "", xy=(x0 + dx, y0), xytext=(x0, y0),
        xycoords="axes fraction", textcoords="axes fraction",
        arrowprops=dict(arrowstyle="->", color="#222222", lw=0.85, mutation_scale=7),
        annotation_clip=False,
    )
    ax.annotate(
        "", xy=(x0, y0 + dy), xytext=(x0, y0),
        xycoords="axes fraction", textcoords="axes fraction",
        arrowprops=dict(arrowstyle="->", color="#222222", lw=0.85, mutation_scale=7),
        annotation_clip=False,
    )
    ax.text(x0 + dx * 0.52, y0 - 0.045, lx, transform=ax.transAxes,
            ha="center", va="top", fontsize=fs, color="#1A1A1A")
    ax.text(x0 - 0.035, y0 + dy * 0.52, ly, transform=ax.transAxes,
            ha="right", va="center", rotation=90, fontsize=fs, color="#1A1A1A")


def _clean_ax(ax, bg="none"):
    ax.set_facecolor(bg)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)


def _gen_panel_a_data(rng):
    """Synthesize multi-cluster manifold matching reference panel A geometry."""
    specs = [
        # (n, cx, cy, sx, sy, angle, cid)
        (950, -3.2, 5.2, 0.95, 0.65, -0.5, 0),   # top-left orange
        (260, -1.8, 4.3, 0.55, 0.45, 0.2, 0),
        (1600, -0.6, 1.4, 0.95, 1.35, 0.25, 2),  # central large green
        (750, -1.8, 0.3, 0.62, 0.88, -0.1, 2),
        (420, -2.5, 1.8, 0.45, 0.55, 0.3, 3),    # left slate blue
        (360, -3.0, 0.9, 0.32, 0.55, 0.1, 3),
        (900, -2.0, -2.3, 0.72, 0.92, -0.2, 4),  # bottom-left sage
        (350, -3.8, -1.6, 0.32, 0.38, 0.4, 7),   # far-left light blue-gray
        (120, -4.6, -2.7, 0.22, 0.22, 0.0, 8),   # tiny dark dot
        (580, 2.2, 1.8, 0.55, 0.78, -0.35, 6),   # middle-right tan
        (320, 3.3, 3.6, 0.38, 0.52, 0.2, 5),     # top-right olive
        (200, 3.4, -1.3, 0.28, 0.36, -0.2, 1),   # lower-right olive-yellow
        (180, -0.2, -2.4, 0.38, 0.45, 0.1, 4),
    ]
    xs, ys, cs = [], [], []
    for n, cx, cy, sx, sy, ang, cid in specs:
        u = rng.normal(0, sx, n)
        v = rng.normal(0, sy, n)
        x = cx + u * np.cos(ang) - v * np.sin(ang)
        y = cy + u * np.sin(ang) + v * np.cos(ang)
        xs.append(x)
        ys.append(y)
        cs.append(np.full(n, cid, dtype=int))
    # connecting bridge wisps
    bx = rng.uniform(-2.6, -1.0, 280) + rng.normal(0, 0.22, 280)
    by = np.linspace(3.9, 2.3, 280) + rng.normal(0, 0.25, 280)
    xs.append(bx)
    ys.append(by)
    cs.append(np.full(280, 2, dtype=int))

    x = np.concatenate(xs)
    y = np.concatenate(ys)
    c = np.concatenate(cs)
    perm = rng.permutation(len(x))
    return x[perm], y[perm], c[perm]


def _gen_panel_c_data(rng):
    """Sub-manifold matching reference panel C: tall L-stem + right detached blob."""
    specs = [
        (750, -2.6, 2.6, 0.48, 0.85, 0.05, 0),    # blue top
        (520, -2.1, 1.8, 0.55, 0.42, -0.2, 0),
        (950, -2.8, -0.4, 0.62, 1.05, -0.05, 1),  # orange-red mid
        (380, -3.5, -1.6, 0.42, 0.48, 0.35, 1),
        (720, -2.1, -2.4, 0.52, 0.88, 0.15, 2),   # warm brown bottom
        (240, -1.3, -3.3, 0.32, 0.38, -0.2, 2),
        (480, 2.5, 0.9, 0.62, 0.58, -0.2, 3),     # right blob teal/green
        (380, 2.7, -0.5, 0.48, 0.52, 0.1, 3),
    ]
    xs, ys, cs = [], [], []
    for n, cx, cy, sx, sy, ang, cid in specs:
        u = rng.normal(0, sx, n)
        v = rng.normal(0, sy, n)
        x = cx + u * np.cos(ang) - v * np.sin(ang)
        y = cy + u * np.sin(ang) + v * np.cos(ang)
        xs.append(x)
        ys.append(y)
        cs.append(np.full(n, cid, dtype=int))
    x = np.concatenate(xs)
    y = np.concatenate(ys)
    c = np.concatenate(cs)
    perm = rng.permutation(len(x))
    return x[perm], y[perm], c[perm]


def _gen_panel_e_data(rng):
    """Dense rounded manifold split left beige / right dark-blue crescent."""
    n1, n2 = 2200, 1400
    x1 = rng.normal(-1.1, 1.35, n1)
    y1 = rng.normal(0.0, 1.35, n1)
    m1 = (x1 + 1.1) ** 2 / 2.9 ** 2 + y1 ** 2 / 2.8 ** 2 < 1.0
    x1, y1 = x1[m1], y1[m1]
    # Trim right border softly
    keep1 = x1 < 1.15 + 0.35 * np.sin(y1 * 1.1)
    x1, y1 = x1[keep1], y1[keep1]

    # Crescent right group
    ang = rng.uniform(-1.35, 1.35, n2)
    rad = rng.normal(2.2, 0.48, n2)
    x2 = 0.3 + rad * np.cos(ang)
    y2 = rad * np.sin(ang) * 1.08
    x = np.concatenate([x1, x2])
    y = np.concatenate([y1, y2])
    c = np.concatenate([np.zeros(len(x1), dtype=int), np.ones(len(x2), dtype=int)])
    perm = rng.permutation(len(x))
    return x[perm], y[perm], c[perm]


def _gen_panel_g_data(rng):
    """Butterfly manifold split left blue / right amber-orange."""
    specs = [
        (1100, -1.6, -0.3, 0.88, 0.95, 0.25, 0),
        (550, -0.8, 0.6, 0.55, 0.62, -0.2, 0),
        (420, -2.5, 0.3, 0.38, 0.52, 0.1, 0),
        (1200, 1.3, 0.7, 0.85, 1.05, -0.3, 1),
        (680, 1.8, -0.9, 0.58, 0.72, 0.2, 1),
        (360, 0.4, 1.5, 0.45, 0.55, 0.1, 1),
    ]
    xs, ys, cs = [], [], []
    for n, cx, cy, sx, sy, ang, cid in specs:
        u = rng.normal(0, sx, n)
        v = rng.normal(0, sy, n)
        xs.append(cx + u * np.cos(ang) - v * np.sin(ang))
        ys.append(cy + u * np.sin(ang) + v * np.cos(ang))
        cs.append(np.full(n, cid, dtype=int))
    x = np.concatenate(xs)
    y = np.concatenate(ys)
    c = np.concatenate(cs)
    perm = rng.permutation(len(x))
    return x[perm], y[perm], c[perm]


def _gen_panel_i_data(rng):
    """Sparse cloud matching reference panel I."""
    n1, n2 = 950, 520
    x1 = rng.normal(-0.3, 1.55, n1)
    y1 = rng.normal(0.5, 1.25, n1)
    x2 = rng.normal(1.2, 0.85, n2)
    y2 = rng.normal(-1.5, 0.68, n2)
    x = np.concatenate([x1, x2])
    y = np.concatenate([y1, y2])
    c = np.concatenate([np.zeros(n1, dtype=int), np.ones(n2, dtype=int)])
    perm = rng.permutation(len(x))
    return x[perm], y[perm], c[perm]


def _draw_feature_grid(fig, bounds, x, y, c, titles, target_cids, cmap, rng, nrows, ncols,
                       s=1.6, title_fs=6.8, bg_gray="#C0C2C4"):
    l0, b0, w0, h0 = bounds
    cw = w0 / ncols
    rh = h0 / nrows
    for idx, ttl in enumerate(titles):
        r = idx // ncols
        col = idx % ncols
        ax = fig.add_axes([
            l0 + col * cw + 0.002,
            b0 + (nrows - 1 - r) * rh + 0.002,
            cw - 0.004,
            rh - 0.015,
        ])
        _clean_ax(ax)
        # Base gray points
        ax.scatter(x, y, s=s, c=bg_gray, linewidths=0, alpha=0.80, rasterized=True)
        # Signal points concentrated on target_cids[idx]
        tset = set(target_cids[idx])
        mask = np.isin(c, list(tset))
        sel = mask & (rng.random(len(x)) < 0.72)
        if np.any(sel):
            val = rng.uniform(0.42, 1.0, sel.sum())
            order = np.argsort(val)
            ax.scatter(x[sel][order], y[sel][order], s=s * 1.25,
                       c=val[order], cmap=cmap, vmin=0.0, vmax=1.0,
                       linewidths=0, alpha=0.95, rasterized=True)
        ax.set_title(ttl, fontsize=title_fs, fontweight="bold", color="#1A1A1A", pad=2.0)
        xr = x.max() - x.min()
        yr = y.max() - y.min()
        ax.set_xlim(x.min() - 0.08 * xr, x.max() + 0.08 * xr)
        ax.set_ylim(y.min() - 0.08 * yr, y.max() + 0.08 * yr)


def _spatial_grid_mask(mode="OR"):
    """Create hexagonal-grid mask with realistic cavity matching K and L panels."""
    nx, ny = 60, 56
    xs, ys = [], []
    for j in range(ny):
        for i in range(nx):
            px = i + (0.5 if j % 2 else 0.0)
            py = j * 0.866
            if mode == "OR":
                # Cavity at top-left, slight slant on left
                in_box = (px >= 1.5) and (px <= 58.0) and (py >= 1.5) and (py <= 47.0)
                cav1 = ((px - 11.0) / 14.5) ** 2 + ((py - 39.5) / 11.0) ** 2 < 1.0
                cav2 = (px < 10.5) and (py > 25.0) and (py < 43.0)
                cav3 = ((px - 2.0) / 6.5) ** 2 + ((py - 26.0) / 7.5) ** 2 < 1.0
                if in_box and not (cav1 or cav2 or cav3):
                    xs.append(px)
                    ys.append(py)
            else:
                # SD mode: curved top-left hollow + slight lower-right bevel
                in_box = (px >= 1.5) and (px <= 57.5) and (py >= 1.5) and (py <= 47.0)
                cav1 = ((px - 7.0) / 17.5) ** 2 + ((py - 45.0) / 12.0) ** 2 < 1.0
                cav2 = (px < 12.0) and (py > 29.0) and ((px - 0.0) ** 2 + (py - 37.0) ** 2 < 150)
                bevel = (px + py * 0.35 > 72.0)
                if in_box and not (cav1 or cav2 or bevel):
                    xs.append(px)
                    ys.append(py)
    return np.array(xs), np.array(ys)


def _draw_km(ax, t_max, rng, low_rate, high_rate, hr_txt, p_txt, title,
             c_low, c_high, show_ylabel=True, flip_high_above=False):
    ax.set_facecolor("none")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color("#2A2A2A")
        ax.spines[sp].set_linewidth(0.85)

    def sim_curve(rate, n_steps=42):
        ts = np.sort(rng.uniform(0.0, t_max * 0.96, n_steps))
        ts = np.concatenate([[0.0], ts, [t_max]])
        surv = [1.0]
        cur = 1.0
        for _ in range(n_steps):
            drop = rng.exponential(rate)
            cur = max(0.02, cur * (1.0 - drop))
            surv.append(cur)
        surv.append(cur)
        surv = np.array(surv)
        censor_idx = rng.choice(np.arange(4, len(ts) - 1), size=max(6, n_steps // 2), replace=False)
        return ts, surv, censor_idx

    tl, sl, cl = sim_curve(low_rate)
    th, sh, ch = sim_curve(high_rate)

    if flip_high_above:
        # Ensure high curve sits visually above low (top row R, S, T)
        sh = np.clip(sl + 0.16 + 0.08 * np.sin(np.linspace(0, 3.0, len(sl))), 0.05, 1.0)
        sh[0] = 1.0
        sh = np.minimum.accumulate(sh)
        th = tl.copy()
        ch = rng.choice(np.arange(4, len(th) - 1), size=14, replace=False)
    else:
        # Ensure low curve sits visually above high (bottom row R, S, T)
        sl = np.clip(sh + 0.18 + 0.07 * np.sin(np.linspace(0, 2.8, len(sh))), 0.05, 1.0)
        sl[0] = 1.0
        sl = np.minimum.accumulate(sl)
        tl = th.copy()
        cl = rng.choice(np.arange(4, len(tl) - 1), size=14, replace=False)

    ax.step(tl, sl, where="post", color=c_low, lw=2.25, label="低组")
    ax.step(th, sh, where="post", color=c_high, lw=2.25, label="高组")
    ax.scatter(tl[cl], sl[cl], marker="+", s=24, color=c_low, lw=0.95, zorder=4)
    ax.scatter(th[ch], sh[ch], marker="+", s=24, color=c_high, lw=0.95, zorder=4)

    ax.set_ylim(-0.02, 1.05)
    ax.set_xlim(-t_max * 0.03, t_max * 1.05)
    ax.set_yticks([0.0, 0.25, 0.50, 0.75, 1.00])
    ax.set_yticklabels(["0.00", "0.25", "0.50", "0.75", "1.00"], fontsize=6.8, color="#222222")
    ax.tick_params(axis="x", labelsize=6.8, colors="#222222", length=2.8, width=0.8)
    ax.tick_params(axis="y", length=2.8, width=0.8)
    ax.set_xlabel("时间 (周期)", fontsize=7.6, color="#1A1A1A", labelpad=2.5)
    if show_ylabel:
        ax.set_ylabel("维持概率", fontsize=7.6, color="#1A1A1A", labelpad=2.5)
    ax.set_title(title, fontsize=9.0, fontweight="bold", color="#1A1A1A", pad=5.0)

    leg = ax.legend(title="分组", loc="upper right", frameon=False, fontsize=6.8,
                    title_fontsize=7.0, handlelength=1.5, labelspacing=0.25,
                    borderaxespad=0.35)
    for t in leg.get_texts():
        t.set_color("#222222")

    ax.text(0.03, 0.14, hr_txt, transform=ax.transAxes, fontsize=6.5, color="#222222")
    ax.text(0.03, 0.06, p_txt, transform=ax.transAxes, fontsize=6.5, color="#222222")


def main():
    rng = np.random.default_rng(20260401)
    disc, cmap_feat_a, cmap_feat_b, cmap_o, cmap_p = _resolve_colors()
    bg_color = disc["bg"]

    # Match reference aspect ratio 1600 x 2754 (AR = 0.58097)
    fig = plt.figure(figsize=(14.0, 24.10), facecolor=bg_color)
    # Full-figure background patch + invisible corner anchors to lock exact AR under bbox_inches="tight"
    fig.patches.append(Rectangle((0, 0), 1, 1, transform=fig.transFigure,
                                 facecolor=bg_color, edgecolor="none", zorder=-10))
    ax_anchor = fig.add_axes([0, 0, 1, 1], frameon=False, zorder=-9)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.plot([0, 1], [0, 1], alpha=0.0, lw=0)

    def panel_tag(letter, x, y, fs=18.0):
        fig.text(x, y, letter, fontsize=fs, fontweight="bold", color="#141414",
                 ha="left", va="top", zorder=30)

    # =========================================================================
    # ROW 1: A, B, C, D  (y: 0.824 .. 0.992)
    # =========================================================================
    # Panel A
    panel_tag("A", 0.008, 0.986)
    xa, ya, ca = _gen_panel_a_data(rng)
    ax_a = fig.add_axes([0.025, 0.840, 0.215, 0.136])
    _clean_ax(ax_a)
    colors_a = np.array([disc["a_clusters"][i] for i in ca])
    ax_a.scatter(xa, ya, s=3.6, c=colors_a, linewidths=0, alpha=0.92, rasterized=True)
    ax_a.set_xlim(-5.2, 4.3)
    ax_a.set_ylim(-3.9, 6.4)
    _draw_umap_axes_arrows(ax_a, 0.02, 0.02, 0.18, 0.14, fs=6.4)

    # Dashed group outlines in A
    ellipse_specs = [
        (-2.8, 4.9, 2.7, 2.2, -18),  # top-left cluster
        (-0.8, 0.9, 3.6, 3.8, 8),    # central green cluster
        (-2.0, -2.3, 2.3, 2.7, -8),  # bottom-left cluster
        (2.3, 1.8, 1.8, 2.4, -15),   # middle-right tan cluster
    ]
    for ex, ey, ew, eh, eang in ellipse_specs:
        el = mpatches.Ellipse((ex, ey), ew, eh, angle=eang, fill=False,
                              edgecolor="#202020", linestyle=(0, (4, 3)), linewidth=1.05)
        ax_a.add_patch(el)

    a_labels = [
        (-2.9, 5.1, "状态簇 A", "#FFFFFF"),
        (-1.0, 1.1, "核心簇 C", "#FFFFFF"),
        (-2.8, 1.4, "过渡簇 D", "#FFFFFF"),
        (-1.9, -2.4, "底层簇 E", "#1A1A1A"),
        (-3.9, -1.5, "边缘簇 H", "#1A1A1A"),
        (-4.6, -3.2, "稀疏簇 I", "#1A1A1A"),
        (2.3, 1.7, "辅助簇 G", "#1A1A1A"),
        (3.3, 3.9, "分支簇 F", "#1A1A1A"),
        (3.3, -1.6, "状态簇 B", "#1A1A1A"),
    ]
    for lx, ly, txt, col in a_labels:
        ax_a.text(lx, ly, txt, fontsize=5.8, fontweight="bold", color=col,
                  ha="center", va="center")

    # Panel B (3x4 mini feature maps, row 3 has 2)
    panel_tag("B", 0.252, 0.986)
    b_titles = ["F01", "F02", "F03", "F04", "F05", "F06", "F07", "F08", "F09", "F10"]
    b_targets = [[2], [5], [6], [0], [3], [3, 7], [4], [0, 3], [8], [4, 2]]
    _draw_feature_grid(fig, [0.256, 0.834, 0.268, 0.145], xa, ya, ca, b_titles, b_targets,
                       cmap_feat_a, rng, nrows=3, ncols=4, s=1.55, title_fs=6.8,
                       bg_gray=disc["base_gray"])

    # Panel C
    panel_tag("C", 0.538, 0.986)
    xc, yc, cc = _gen_panel_c_data(rng)
    ax_c = fig.add_axes([0.556, 0.840, 0.215, 0.136])
    _clean_ax(ax_c)
    colors_c = np.array([disc["c_clusters"][i] for i in cc])
    ax_c.scatter(xc, yc, s=3.8, c=colors_c, linewidths=0, alpha=0.92, rasterized=True)
    ax_c.set_xlim(-4.6, 4.1)
    ax_c.set_ylim(-4.1, 4.2)
    _draw_umap_axes_arrows(ax_c, 0.02, 0.02, 0.18, 0.14, fs=6.4)

    c_labels = [
        (-2.3, 2.3, "子簇 C1", "#FFFFFF"),
        (-2.8, -0.5, "子簇 C2", "#FFFFFF"),
        (-2.0, -2.5, "子簇 C3", "#1A1A1A"),
        (2.5, 0.6, "子簇 C4", "#1A1A1A"),
    ]
    for lx, ly, txt, col in c_labels:
        ax_c.text(lx, ly, txt, fontsize=6.0, fontweight="bold", color=col,
                  ha="center", va="center")

    # Panel D (3x3 mini feature maps, row 3 has 2)
    panel_tag("D", 0.783, 0.986)
    d_titles = ["S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08"]
    d_targets = [[0, 3], [1, 2], [0], [0], [3], [1, 2], [1], [2, 3]]
    _draw_feature_grid(fig, [0.788, 0.834, 0.200, 0.145], xc, yc, cc, d_titles, d_targets,
                       cmap_feat_a, rng, nrows=3, ncols=3, s=1.65, title_fs=6.8,
                       bg_gray=disc["base_gray"])

    # Subtle dashed connector lines from panel A clusters to C, E, G (staying clear of letter B)
    fig.add_artist(plt.Line2D([0.115, 0.115, 0.565, 0.565], [0.972, 0.992, 0.992, 0.972],
                              transform=fig.transFigure, color="#303030", lw=0.8,
                              linestyle=(0, (4, 3)), zorder=5))
    fig.add_artist(plt.Line2D([0.110, 0.110], [0.858, 0.818],
                              transform=fig.transFigure, color="#303030", lw=0.8,
                              linestyle=(0, (4, 3)), zorder=5))
    fig.add_artist(plt.Line2D([0.180, 0.180, 0.450, 0.450], [0.875, 0.826, 0.826, 0.815],
                              transform=fig.transFigure, color="#303030", lw=0.8,
                              linestyle=(0, (4, 3)), zorder=5))

    # =========================================================================
    # ROW 2: E, F, G, H, I, J  (y: 0.680 .. 0.818)
    # =========================================================================
    # Panel E
    panel_tag("E", 0.008, 0.818)
    xe, ye, ce = _gen_panel_e_data(rng)
    ax_e = fig.add_axes([0.025, 0.692, 0.215, 0.118])
    _clean_ax(ax_e)
    colors_e = np.array([disc["e_clusters"][i] for i in ce])
    ax_e.scatter(xe, ye, s=3.6, c=colors_e, linewidths=0, alpha=0.92, rasterized=True)
    ax_e.set_xlim(-4.3, 3.6)
    ax_e.set_ylim(-3.3, 3.3)
    _draw_umap_axes_arrows(ax_e, 0.02, 0.02, 0.18, 0.16, fs=6.2)
    ax_e.text(-1.2, 0.1, "稳态组", fontsize=6.4, fontweight="bold", color="#1A1A1A", ha="center")
    ax_e.text(2.15, -0.35, "动态组", fontsize=6.4, fontweight="bold", color="#FFFFFF", ha="center")

    # Panel F (3x2 mini feature maps, row 3 has 1)
    panel_tag("F", 0.252, 0.818)
    f_titles = ["K01", "K02", "K03", "K04", "K05"]
    f_targets = [[0], [0, 1], [1], [1], [0, 1]]
    _draw_feature_grid(fig, [0.258, 0.688, 0.136, 0.124], xe, ye, ce, f_titles, f_targets,
                       cmap_feat_a, rng, nrows=3, ncols=2, s=1.45, title_fs=6.5,
                       bg_gray=disc["base_gray"])

    # Panel G
    panel_tag("G", 0.404, 0.818)
    xg, yg, cg = _gen_panel_g_data(rng)
    ax_g = fig.add_axes([0.418, 0.692, 0.185, 0.118])
    _clean_ax(ax_g)
    colors_g = np.array([disc["g_clusters"][i] for i in cg])
    ax_g.scatter(xg, yg, s=3.6, c=colors_g, linewidths=0, alpha=0.92, rasterized=True)
    ax_g.set_xlim(-3.7, 3.5)
    ax_g.set_ylim(-2.9, 3.2)
    _draw_umap_axes_arrows(ax_g, 0.02, 0.02, 0.19, 0.16, fs=6.2)
    ax_g.text(-1.55, -0.25, "基准模式", fontsize=6.2, fontweight="bold", color="#FFFFFF", ha="center")
    ax_g.text(1.35, 0.35, "调控模式", fontsize=6.2, fontweight="bold", color="#1A1A1A", ha="center")

    # Panel H (3x2 mini feature maps)
    panel_tag("H", 0.612, 0.818)
    h_titles = ["P01", "P02", "P03", "P04", "P05", "P06"]
    h_targets = [[1], [0, 1], [1], [0], [0, 1], [1]]
    _draw_feature_grid(fig, [0.616, 0.688, 0.138, 0.124], xg, yg, cg, h_titles, h_targets,
                       cmap_feat_b, rng, nrows=3, ncols=2, s=1.45, title_fs=6.5,
                       bg_gray=disc["base_gray"])

    # Panel I
    panel_tag("I", 0.764, 0.818)
    xi, yi, ci = _gen_panel_i_data(rng)
    ax_i = fig.add_axes([0.778, 0.692, 0.136, 0.118])
    _clean_ax(ax_i)
    colors_i = np.array([disc["i_clusters"][i] for i in ci])
    ax_i.scatter(xi, yi, s=3.8, c=colors_i, linewidths=0, alpha=0.90, rasterized=True)
    ax_i.set_xlim(-4.8, 4.3)
    ax_i.set_ylim(-3.8, 4.2)
    _draw_umap_axes_arrows(ax_i, 0.02, 0.02, 0.22, 0.16, fs=5.8)
    ax_i.text(-0.5, 0.4, "主态节点", fontsize=5.8, fontweight="bold", color="#2B2226", ha="center")
    ax_i.text(1.3, -1.7, "次态节点", fontsize=5.8, fontweight="bold", color="#26282A", ha="center")

    # Panel J (3x1 mini feature maps)
    panel_tag("J", 0.920, 0.818)
    j_titles = ["Q01", "Q02", "Q03"]
    j_targets = [[0], [0], [0, 1]]
    _draw_feature_grid(fig, [0.922, 0.688, 0.068, 0.124], xi, yi, ci, j_titles, j_targets,
                       cmap_feat_a, rng, nrows=3, ncols=1, s=1.45, title_fs=6.4,
                       bg_gray=disc["base_gray"])

    # =========================================================================
    # ROW 3: K, L — Spatial hexagonal spot maps inside dashed rounded boxes
    # (y: 0.568 .. 0.668)
    # =========================================================================
    ox_or, oy_or = _spatial_grid_mask("OR")
    ox_sd, oy_sd = _spatial_grid_mask("SD")

    for p_idx, (letter, bx, title_txt, pos_col, dark_col, pos_probs) in enumerate([
        ("K", 0.044, "耦合簇 I & II", disc["k_pos"], disc["k_dark"], (0.78, 0.22)),
        ("L", 0.520, "耦合簇 III & IV", disc["l_pos"], disc["l_dark"], (0.05, 0.30)),
    ]):
        panel_tag(letter, bx - 0.036, 0.668)
        box = FancyBboxPatch((bx, 0.568), 0.435, 0.092,
                             boxstyle="round,pad=0.005,rounding_size=0.012",
                             transform=fig.transFigure,
                             facecolor="#EFEFEF", edgecolor="#1E1E1E",
                             linestyle=(0, (4, 3)), linewidth=1.1, zorder=2)
        fig.patches.append(box)

        # Left submap: 工况 A
        ax_k1 = fig.add_axes([bx + 0.012, 0.573, 0.156, 0.074], zorder=3)
        _clean_ax(ax_k1)
        is_pos1 = rng.random(len(ox_or)) < pos_probs[0]
        if p_idx == 1:
            patch = ((ox_or - 42.0) ** 2 + (oy_or - 28.0) ** 2 < 140)
            is_pos1 = is_pos1 | (patch & (rng.random(len(ox_or)) < 0.42))
        c1 = np.where(is_pos1, pos_col, "#4C4E4B" if p_idx == 1 else "#5E6857")
        ax_k1.scatter(ox_or, oy_or, s=5.6, c=c1, edgecolors="#262626", linewidths=0.22, rasterized=True)
        ax_k1.set_title("工况 A", fontsize=9.2, fontweight="bold", color="#1A1A1A", pad=2.8)
        ax_k1.set_xlim(-1, 61)
        ax_k1.set_ylim(-1, 50)
        ax_k1.set_aspect("equal", adjustable="box")

        # Right submap: 工况 B
        ax_k2 = fig.add_axes([bx + 0.178, 0.573, 0.156, 0.074], zorder=3)
        _clean_ax(ax_k2)
        is_pos2 = rng.random(len(ox_sd)) < pos_probs[1]
        c2 = np.where(is_pos2, pos_col, dark_col if p_idx == 1 else "#9FA49C")
        ax_k2.scatter(ox_sd, oy_sd, s=5.6, c=c2, edgecolors="#262626", linewidths=0.22, rasterized=True)
        ax_k2.set_title("工况 B", fontsize=9.2, fontweight="bold", color="#1A1A1A", pad=2.8)
        ax_k2.set_xlim(-1, 61)
        ax_k2.set_ylim(-1, 50)
        ax_k2.set_aspect("equal", adjustable="box")

        # Legend inside right portion of dashed box
        fig.text(bx + 0.344, 0.630, title_txt, fontsize=8.4, fontweight="bold",
                 color="#1A1A1A", ha="left", va="center", zorder=4)
        ax_lg = fig.add_axes([bx + 0.344, 0.580, 0.084, 0.040], zorder=4)
        _clean_ax(ax_lg)
        ax_lg.scatter([0.09], [0.70], s=34, facecolor="#E4E4E2", edgecolor="#222222", lw=0.75)
        ax_lg.text(0.24, 0.70, "阴性", fontsize=7.6, va="center", color="#1A1A1A")
        ax_lg.scatter([0.09], [0.24], s=34, facecolor=pos_col, edgecolor="#222222", lw=0.75)
        ax_lg.text(0.24, 0.24, "阳性", fontsize=7.6, va="center", color="#1A1A1A")
        ax_lg.set_xlim(0, 1)
        ax_lg.set_ylim(0, 1)

    # =========================================================================
    # ROW 4: M, N, O — Enrichment bars + Diverging logFC barplot
    # (y: 0.426 .. 0.558)  -- lifted slightly to clear panel P rotated labels!
    # =========================================================================
    # Panel M
    panel_tag("M", 0.008, 0.558)
    m_names = [
        "信号感知响应通路",
        "稳态失衡衰减过程",
        "阈值检查点调控",
        "迁移与跨界渗透",
        "双分支状态分化",
        "趋化因子信号传导",
        "特征识别与递呈",
        "程序性衰减过程",
        "核心转录响应通路",
        "介导吞噬调控通路",
    ]
    m_vals = np.array([1.92, 2.38, 3.85, 4.62, 4.78, 4.82, 4.91, 4.98, 5.12, 6.28])
    ax_m = fig.add_axes([0.040, 0.436, 0.295, 0.114])
    ax_m.set_facecolor("none")
    ym = np.arange(len(m_names))
    ax_m.barh(ym, m_vals, height=0.74, color=disc["m_bar"], edgecolor=disc["m_edge"], lw=0.65)
    for i, nm in enumerate(m_names):
        ax_m.text(0.10, i, nm, va="center", ha="left", fontsize=6.4, color="#141414")
    ax_m.set_yticks([])
    ax_m.set_xlim(0, 6.85)
    ax_m.set_xticks([0, 2, 4, 6])
    ax_m.tick_params(axis="x", labelsize=6.8, colors="#222222")
    ax_m.set_xlabel(r"$-\log_{10}(p)$", fontsize=7.4, color="#1A1A1A", labelpad=1.8)
    for sp in ("top", "right"):
        ax_m.spines[sp].set_visible(False)
    ax_m.spines["left"].set_color("#2A2A2A")
    ax_m.spines["bottom"].set_color("#2A2A2A")
    ax_m.spines["left"].set_linewidth(0.8)
    ax_m.spines["bottom"].set_linewidth(0.8)

    # Panel N
    panel_tag("N", 0.354, 0.558)
    n_names = [
        "低阈值适应响应",
        "能量耦合磷酸化",
        "长链能量氧化过程",
        "芳香环代谢链路",
        "外源物质转化通路",
        "核内受体响应网络",
        "双羧酸循环调控",
        "基础单元合成过程",
        "级联放大与稳定",
        "基础碳流代谢网络",
    ]
    n_vals = np.array([3.20, 3.55, 4.48, 5.42, 6.80, 8.22, 10.55, 11.78, 12.40, 16.05])
    ax_n = fig.add_axes([0.382, 0.436, 0.252, 0.114])
    ax_n.set_facecolor("none")
    yn = np.arange(len(n_names))
    ax_n.barh(yn, n_vals, height=0.74, color=disc["n_bar"], edgecolor=disc["n_edge"], lw=0.65)
    for i, nm in enumerate(n_names):
        ax_n.text(0.28, i, nm, va="center", ha="left", fontsize=6.4, color="#141414")
    ax_n.set_yticks([])
    ax_n.set_xlim(0, 17.5)
    ax_n.set_xticks([0, 5, 10, 15])
    ax_n.tick_params(axis="x", labelsize=6.8, colors="#222222")
    ax_n.set_xlabel(r"$-\log_{10}(p)$", fontsize=7.4, color="#1A1A1A", labelpad=1.8)
    for sp in ("top", "right"):
        ax_n.spines[sp].set_visible(False)
    ax_n.spines["left"].set_color("#2A2A2A")
    ax_n.spines["bottom"].set_color("#2A2A2A")
    ax_n.spines["left"].set_linewidth(0.8)
    ax_n.spines["bottom"].set_linewidth(0.8)

    # Panel O (36 diverging horizontal bars with colorbar + red dashed box highlight)
    panel_tag("O", 0.652, 0.558)
    n_o = 36
    o_labels = [f"指标-{i+1:02d}" for i in range(n_o)]
    o_labels[7] = "核心信号*"  # highlighted inside dashed box
    pos_vals = np.sort(rng.uniform(0.35, 5.55, n_o - 4))
    neg_vals = np.sort(rng.uniform(-3.8, -1.2, 4))
    o_vals = np.concatenate([neg_vals, pos_vals])
    o_fdr = np.linspace(3.5, 9.8, n_o) + rng.normal(0, 0.65, n_o)
    o_fdr = np.clip(o_fdr, 3.0, 10.5)
    o_fdr[-5:-1] = np.array([7.8, 8.9, 9.6, 10.2])
    o_norm = Normalize(vmin=3.2, vmax=10.2)
    o_cols = [cmap_o(o_norm(v)) for v in o_fdr]

    ax_o = fig.add_axes([0.690, 0.422, 0.242, 0.128])
    ax_o.set_facecolor("none")
    yo = np.arange(n_o)
    ax_o.barh(yo, o_vals, height=0.84, color=o_cols, edgecolor="none")
    ax_o.axvline(0.0, color="#333333", lw=0.7)
    for i in range(n_o):
        if o_vals[i] >= 0:
            ax_o.text(-0.16, i, o_labels[i], ha="right", va="center", fontsize=5.0, color="#1A1A1A")
        else:
            ax_o.text(0.16, i, o_labels[i], ha="left", va="center", fontsize=5.0, color="#1A1A1A")

    rect_o = Rectangle((-1.95, 6.45), 4.45, 1.15, facecolor="none",
                       edgecolor=disc["o_box"], linestyle=(0, (3, 2)), linewidth=1.2, zorder=6)
    ax_o.add_patch(rect_o)

    ax_o.set_yticks([])
    ax_o.set_ylim(-0.7, n_o - 0.3)
    ax_o.set_xlim(-4.2, 6.0)
    ax_o.set_xticks([-4, -2, 0, 2, 4, 6])
    ax_o.tick_params(axis="x", labelsize=6.6, colors="#222222")
    ax_o.set_xlabel("对数变化倍数 (logFC)", fontsize=7.4, color="#1A1A1A", labelpad=2.0)
    for sp in ("top", "right", "left"):
        ax_o.spines[sp].set_visible(False)
    ax_o.spines["bottom"].set_color("#2A2A2A")
    ax_o.spines["bottom"].set_linewidth(0.8)

    # Colorbar for O
    ax_ocb = fig.add_axes([0.946, 0.456, 0.011, 0.058])
    sm_o = plt.cm.ScalarMappable(cmap=cmap_o, norm=o_norm)
    sm_o.set_array([])
    cb_o = fig.colorbar(sm_o, cax=ax_ocb)
    cb_o.ax.tick_params(labelsize=6.2, length=2.2, colors="#222222")
    cb_o.outline.set_visible(False)
    cb_o.set_ticks([5, 7, 9])
    cb_o.ax.set_title(r"$-\log_{10}(\mathrm{FDR})$", fontsize=6.4, color="#1A1A1A", pad=4.2, loc="left")

    # =========================================================================
    # ROW 5: P (triangle corr matrix circles) & Q (clustered heatmap + dendrogram)
    # (y: 0.281 .. 0.398)
    # =========================================================================
    # Panel P
    panel_tag("P", 0.008, 0.400)
    p_labels = [
        "衰减过程", "识别递呈", "感知响应", "吞噬调控", "趋化传导",
        "迁移渗透", "状态分化", "检查点", "转录响应", "失衡衰减",
    ]
    n_p = len(p_labels)
    raw_p = rng.normal(0.0, 0.55, (n_p, 18))
    raw_p += np.linspace(-0.5, 0.8, n_p)[:, None]
    corr = np.corrcoef(raw_p)
    corr = np.clip(corr * 0.85 + 0.15, -0.85, 1.0)
    np.fill_diagonal(corr, 1.0)

    # Square axes in inches: 2.15 x 2.15 in => w=0.154, h=0.089 (leaves clear vertical gap below M!)
    ax_p = fig.add_axes([0.118, 0.292, 0.154, 0.089])
    ax_p.set_facecolor("#F2F1EE")
    for i in range(n_p):
        for j in range(n_p):
            ax_p.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False,
                                     edgecolor="#D3D2CF", lw=0.45))
            if j <= i:
                val = corr[i, j]
                col = cmap_p((val + 1.0) / 2.0)
                rad = 0.16 + 0.30 * abs(val)
                ax_p.add_patch(mpatches.Circle((j, i), radius=rad, facecolor=col,
                                               edgecolor="none", zorder=3))
    ax_p.set_xlim(-0.5, n_p - 0.5)
    ax_p.set_ylim(n_p - 0.5, -0.5)
    ax_p.set_xticks(range(n_p))
    ax_p.set_xticklabels(p_labels, fontsize=5.8, rotation=90, color="#1A1A1A")
    ax_p.xaxis.tick_top()
    ax_p.set_yticks(range(n_p))
    ax_p.set_yticklabels(p_labels, fontsize=5.8, color="#1A1A1A")
    ax_p.tick_params(length=0, pad=2.0)
    for sp in ax_p.spines.values():
        sp.set_visible(False)

    ax_pcb = fig.add_axes([0.118, 0.281, 0.154, 0.006])
    sm_p = plt.cm.ScalarMappable(cmap=cmap_p, norm=Normalize(vmin=-1.0, vmax=1.0))
    sm_p.set_array([])
    cb_p = fig.colorbar(sm_p, cax=ax_pcb, orientation="horizontal")
    cb_p.set_ticks([-1, -0.6, -0.2, 0.2, 0.6, 1.0])
    cb_p.ax.tick_params(labelsize=5.6, length=2.0, pad=1.4, colors="#222222")
    cb_p.outline.set_linewidth(0.45)
    cb_p.outline.set_edgecolor("#777777")

    # Panel Q (dendrogram + binary/activity heatmap + 3 blue dashed highlight boxes)
    panel_tag("Q", 0.326, 0.400)
    n_rows_q = 32
    n_cols_q = 180
    mat_q = np.zeros((n_rows_q, n_cols_q), dtype=float)
    for r in range(n_rows_q):
        if r < 8:
            p_on = 0.06 + 0.60 * (np.arange(n_cols_q) > 130)
        elif r < 16:
            p_on = 0.10 + 0.70 * ((np.arange(n_cols_q) > 95) & (np.arange(n_cols_q) < 165))
        elif r < 24:
            p_on = 0.08 + 0.76 * ((np.arange(n_cols_q) > 110) & (np.arange(n_cols_q) < 178))
        else:
            p_on = 0.05 + 0.64 * ((np.arange(n_cols_q) > 65) & (np.arange(n_cols_q) < 155))
        mat_q[r] = (rng.random(n_cols_q) < p_on).astype(float)
    col_ord = np.argsort(mat_q.sum(axis=0))
    mat_q = mat_q[:, col_ord]

    link_q = linkage(pdist(mat_q, metric="cityblock"), method="average")
    ax_qd = fig.add_axes([0.348, 0.289, 0.048, 0.106])
    _clean_ax(ax_qd)
    ddata = dendrogram(link_q, orientation="left", ax=ax_qd, no_labels=True,
                       color_threshold=0, above_threshold_color="#333333")
    for coll in ax_qd.collections:
        coll.set_linewidth(0.6)
    ax_qd.invert_yaxis()
    leaf_ord = ddata["leaves"]
    mat_q_ord = mat_q[leaf_ord, :]

    ax_q = fig.add_axes([0.398, 0.289, 0.212, 0.106])
    cmap_q = LinearSegmentedColormap.from_list("q_bin", [disc["q_lo"], disc["q_hi"]])
    ax_q.imshow(mat_q_ord, aspect="auto", cmap=cmap_q, interpolation="nearest", vmin=0, vmax=1)
    q_labels = [f"M-{i+1:02d}" for i in range(n_rows_q)]
    ax_q.set_yticks(np.arange(n_rows_q))
    ax_q.set_yticklabels(q_labels, fontsize=4.4, color="#1A1A1A")
    ax_q.yaxis.tick_right()
    ax_q.set_xticks([])
    ax_q.tick_params(axis="y", length=0, pad=2.0)
    for sp in ax_q.spines.values():
        sp.set_visible(False)

    for y_start, h_rows in [(6.5, 2.0), (14.5, 2.0), (24.5, 2.0)]:
        rbox = Rectangle((-0.5, y_start), n_cols_q + 26, h_rows,
                         facecolor="none", edgecolor=disc["q_box"],
                         linestyle=(0, (3, 2)), linewidth=1.1, clip_on=False, zorder=8)
        ax_q.add_patch(rbox)

    # =========================================================================
    # ROW 6: R, S, T — 3x2 Kaplan-Meier survival/reliability panels
    # (y: 0.025 .. 0.278)
    # =========================================================================
    km_cols = [
        ("R", 0.056, 3600, "队列 A — 信号甲", "队列 A — 特征乙",
         ("HR (高 vs 低) = 0.74 (95% CI 0.53–1.05)", "log-rank p = 0.0916"),
         ("HR (高 vs 低) = 1.66 (95% CI 1.18–2.35)", "log-rank p = 0.00343")),
        ("S", 0.384, 70, "队列 B — 信号甲", "队列 B — 特征乙",
         ("HR (高 vs 低) = 0.45 (95% CI 0.29–0.71)", "log-rank p = 0.000354"),
         ("HR (高 vs 低) = 2.27 (95% CI 1.20–4.28)", "log-rank p = 0.00913")),
        ("T", 0.712, 2600, "队列 C — 信号甲", "队列 C — 特征乙",
         ("HR (高 vs 低) = 0.35 (95% CI 0.14–0.85)", "log-rank p = 0.0147"),
         ("HR (高 vs 低) = 2.17 (95% CI 0.86–5.45)", "log-rank p = 0.0927")),
    ]

    for letter, x0, tmax, t_top, t_bot, ann_top, ann_bot in km_cols:
        panel_tag(letter, x0 - 0.046, 0.274)
        ax_top = fig.add_axes([x0, 0.162, 0.256, 0.098])
        _draw_km(ax_top, tmax, rng, low_rate=0.045, high_rate=0.032,
                 hr_txt=ann_top[0], p_txt=ann_top[1], title=t_top,
                 c_low=disc["km_low"], c_high=disc["km_high"],
                 show_ylabel=True, flip_high_above=True)

        ax_bot = fig.add_axes([x0, 0.028, 0.256, 0.098])
        _draw_km(ax_bot, tmax, rng, low_rate=0.026, high_rate=0.052,
                 hr_txt=ann_bot[0], p_txt=ann_bot[1], title=t_bot,
                 c_low=disc["km_low"], c_high=disc["km_high"],
                 show_ylabel=True, flip_high_above=False)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
