# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle
from matplotlib.path import Path as MplPath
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


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _blend(c1, c2, t):
    r1, g1, b1 = _hex_to_rgb(c1) if isinstance(c1, str) else c1
    r2, g2, b2 = _hex_to_rgb(c2) if isinstance(c2, str) else c2
    return (r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t)


def _sample_blob(rng, n, cx, cy, sx, sy, angle=0.0, clip_box=None, rmax=2.15):
    theta = np.deg2rad(angle)
    ct, st = np.cos(theta), np.sin(theta)
    u = rng.normal(0.0, 1.0, int(n * 1.35))
    v = rng.normal(0.0, 1.0, int(n * 1.35))
    if rmax is not None:
        mask = (u * u + v * v) <= (rmax * rmax)
        u = u[mask][:n]
        v = v[mask][:n]
    else:
        u = u[:n]
        v = v[:n]
    x = cx + sx * u * ct - sy * v * st
    y = cy + sx * u * st + sy * v * ct
    if clip_box is not None:
        x0, x1, y0, y1 = clip_box
        x = np.clip(x, x0, x1)
        y = np.clip(y, y0, y1)
    return x, y


def _sample_curved_strip(rng, n, pts, widths, noise_scale=1.0, rmax=2.1):
    pts = np.asarray(pts, dtype=float)
    widths = np.asarray(widths, dtype=float)
    t_nodes = np.linspace(0.0, 1.0, len(pts))
    t = rng.uniform(0.0, 1.0, n)
    tg = np.linspace(0.0, 1.0, 200)
    xg = np.interp(tg, t_nodes, pts[:, 0])
    yg = np.interp(tg, t_nodes, pts[:, 1])
    xg = gaussian_filter(xg, sigma=8, mode="nearest")
    yg = gaussian_filter(yg, sigma=8, mode="nearest")
    wg = np.interp(tg, t_nodes, widths)

    x_base = np.interp(t, tg, xg)
    y_base = np.interp(t, tg, yg)
    w_base = np.interp(t, tg, wg) * noise_scale

    dx = np.gradient(xg)
    dy = np.gradient(yg)
    norm = np.hypot(dx, dy) + 1e-12
    nx = np.interp(t, tg, -dy / norm)
    ny = np.interp(t, tg, dx / norm)

    offset = np.clip(rng.normal(0.0, 1.0, n), -rmax, rmax) * w_base
    return x_base + nx * offset, y_base + ny * offset


def _draw_organic_contour(ax, xs, ys, color, lw=1.45, sigma=2.6, level=0.14,
                          xlim=(0.0, 1.0), ylim=(0.0, 1.0), bins=240, ls=(0, (5.5, 2.5)),
                          zorder=6, smooth_extra=0.0):
    x = np.asarray(xs, dtype=float)
    y = np.asarray(ys, dtype=float)
    H, xedges, yedges = np.histogram2d(x, y, bins=bins, range=[xlim, ylim])
    H = gaussian_filter(H.T, sigma=sigma)
    if smooth_extra > 0:
        H = gaussian_filter(H, sigma=smooth_extra)
    hmax = H.max()
    if hmax <= 0:
        return
    H /= hmax
    xc = 0.5 * (xedges[:-1] + xedges[1:])
    yc = 0.5 * (yedges[:-1] + yedges[1:])
    ax.contour(
        xc, yc, H,
        levels=[level],
        colors=[color],
        linewidths=[lw],
        linestyles=[ls],
        zorder=zorder,
    )


def _draw_zoom_ribbon(ax, cmap_override=None):
    # Smooth curved connecting ribbon from left panel main cluster to right panel frame
    n = 160
    t = np.linspace(0.0, 1.0, n)
    # Cubic Bezier for top boundary
    p0_top = np.array([0.365, 0.720])
    p1_top = np.array([0.425, 0.805])
    p2_top = np.array([0.500, 0.837])
    p3_top = np.array([0.577, 0.831])
    top = (
        ((1 - t) ** 3)[:, None] * p0_top
        + (3 * ((1 - t) ** 2) * t)[:, None] * p1_top
        + (3 * (1 - t) * (t ** 2))[:, None] * p2_top
        + (t ** 3)[:, None] * p3_top
    )

    # Cubic Bezier for bottom boundary
    p0_bot = np.array([0.388, 0.708])
    p1_bot = np.array([0.465, 0.735])
    p2_bot = np.array([0.515, 0.590])
    p3_bot = np.array([0.577, 0.391])
    bot = (
        ((1 - t) ** 3)[:, None] * p0_bot
        + (3 * ((1 - t) ** 2) * t)[:, None] * p1_bot
        + (3 * (1 - t) * (t ** 2))[:, None] * p2_bot
        + (t ** 3)[:, None] * p3_bot
    )

    # Render fine gradient image clipped to ribbon polygon
    poly_verts = np.vstack([top, bot[::-1]])
    clip_patch = Polygon(poly_verts, closed=True, transform=ax.transData, facecolor="none", edgecolor="none")
    ax.add_patch(clip_patch)

    gx = np.linspace(0.36, 0.58, 300)
    gy = np.linspace(0.39, 0.84, 300)
    XX, YY = np.meshgrid(gx, gy)
    # Distance-like normalized progress from top-left anchor toward right edge
    s = np.clip((XX - 0.368) / (0.577 - 0.368), 0.0, 1.0)
    s = s ** 0.78
    # Slightly darker near the top-left arch, quickly softening to airy light gray toward the right panel
    v_bias = np.clip((YY - 0.39) / 0.44, 0.0, 1.0)
    shade = np.clip(0.08 + 0.90 * s - 0.06 * (1.0 - s) * v_bias, 0.0, 1.0)

    rgba = np.ones((300, 300, 4), dtype=float)
    if cmap_override is not None:
        cm = plt.get_cmap(cmap_override)
        # Map shade to cmap with fading alpha toward right panel edge
        colors = cm(0.15 + 0.75 * shade)
        rgba[..., :3] = colors[..., :3]
        rgba[..., 3] = np.clip(0.95 * (1.0 - 0.82 * (s ** 1.3)), 0.08, 0.95)
    else:
        gray = shade
        rgba[..., 0] = gray
        rgba[..., 1] = gray
        rgba[..., 2] = gray
        rgba[..., 3] = np.clip(0.95 * (1.0 - 0.72 * (s ** 1.7)), 0.16, 0.95)

    im = ax.imshow(
        rgba,
        origin="lower",
        extent=[gx[0], gx[-1], gy[0], gy[-1]],
        aspect="auto",
        interpolation="bilinear",
        zorder=1,
    )
    im.set_clip_path(clip_patch)


def _get_colors():
    recolor_env = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip() or None

    if not recolor_env:
        # Exact reference colors
        sub = {
            "tex1": "#7A0403",   # dark maroon-red
            "tex2": "#F01A08",   # vivid red
            "tpex": "#F57C74",   # salmon pink
            "prol1": "#F58A00",  # orange
            "prol2": "#F5D000",  # yellow
            "tap1": "#8C8D90",   # medium gray
            "tap2": "#B7BAC0",   # light gray
            "treg": "#2E8B57",   # sea green
            "tem": "#0095F6",    # sky blue
            "tmem": "#0033E6",   # royal blue
        }
        left = {
            "endo": "#F02A08",
            "endo_edge": "#E61808",
            "yellow_small": "#F8D14E",
            "tumour": "#8A4A0B",
            "green_small": "#64CC00",
            "gray_l": "#8F8F92",
            "gray_r": "#48484A",
            "gray_edge": "#5F6063",
            "magenta_top": "#E8156D",
            "magenta_edge": "#DC5200",
            "mono_top": "#93084E",
            "mono_bot": "#8A1992",
            "mono_edge": "#7A1FA2",
            "cdc": "#707275",
            "cdc_edge": "#1E1E1E",
            "macro": "#0B7808",
            "macro_hi": "#7CC030",
            "macro_edge": "#1B5E20",
            "tiny_dark": "#2E3033",
            "b_left": "#0095F6",
            "b_right": "#0033E6",
            "b_edge": "#1166C2",
            "t_pink": "#E61EE6",
            "t_blue": "#0038EE",
            "t_cyan": "#00A6F4",
            "t_gray": "#8D9285",
            "t_red": "#F21208",
            "t_yellow": "#F5C600",
            "t_edge": "#F01808",
            "nk": "#F48FFF",
            "nk_edge": "#F290A8",
        }
    else:
        pal = list(get_palette("auto"))
        if len(pal) < 10:
            pal = (pal * ((10 // max(len(pal), 1)) + 1))[:10]
        sub = {
            "tex1": pal[0],
            "tex2": pal[1],
            "tpex": pal[2],
            "prol1": pal[3],
            "prol2": pal[4],
            "tap1": pal[5],
            "tap2": pal[6],
            "treg": pal[7],
            "tem": pal[8],
            "tmem": pal[9],
        }
        left = {
            "endo": pal[0],
            "endo_edge": pal[0],
            "yellow_small": pal[4],
            "tumour": pal[3],
            "green_small": pal[7],
            "gray_l": pal[5],
            "gray_r": pal[6],
            "gray_edge": pal[5],
            "magenta_top": pal[2],
            "magenta_edge": pal[3],
            "mono_top": pal[0],
            "mono_bot": pal[2],
            "mono_edge": pal[2],
            "cdc": pal[6],
            "cdc_edge": pal[5],
            "macro": pal[7],
            "macro_hi": pal[8],
            "macro_edge": pal[7],
            "tiny_dark": pal[5],
            "b_left": pal[8],
            "b_right": pal[9],
            "b_edge": pal[9],
            "t_pink": pal[2],
            "t_blue": pal[9],
            "t_cyan": pal[8],
            "t_gray": pal[6],
            "t_red": pal[1],
            "t_yellow": pal[4],
            "t_edge": pal[1],
            "nk": pal[3],
            "nk_edge": pal[3],
        }
    return left, sub, cmap_env


def build_figure(out_png: Path):
    rng = np.random.default_rng(20260640)
    left_c, sub_c, cmap_env = _get_colors()

    fig = plt.figure(figsize=(11.17, 5.79), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Invisible tiny corner anchors to lock exact 1117x579 aspect ratio under bbox_inches="tight"
    ax.plot([0.002, 0.998], [0.002, 0.998], linestyle="none", marker=".", markersize=0.5,
            color="#FFFFFF", zorder=0)

    # ------------------------------------------------------------------
    # 1. Curved gradient zoom ribbon connecting panel c and panel g
    # ------------------------------------------------------------------
    _draw_zoom_ribbon(ax, cmap_override=cmap_env)

    # ------------------------------------------------------------------
    # 2. Panel c (Left UMAP overview)
    # ------------------------------------------------------------------
    ax.text(0.049, 0.903, "c", fontsize=20, fontweight="bold", color="#1A1A1A",
            ha="center", va="center", zorder=10)

    def _scatter(xs, ys, c, s=1.05, alpha=0.90, z=3):
        ax.scatter(xs, ys, s=s, color=c, linewidths=0, alpha=alpha, rasterized=True, zorder=z)

    # Endothelial (边界簇)
    x_en1, y_en1 = _sample_blob(rng, 1000, 0.273, 0.892, 0.008, 0.010, angle=-25)
    x_en2, y_en2 = _sample_blob(rng, 400, 0.262, 0.881, 0.006, 0.006, angle=15)
    x_en, y_en = np.concatenate([x_en1, x_en2]), np.concatenate([y_en1, y_en2])
    _scatter(x_en, y_en, left_c["endo"], s=1.0, alpha=0.88, z=3)
    _draw_organic_contour(ax, x_en, y_en, left_c["endo_edge"], lw=1.45, sigma=2.5, level=0.14)
    ax.text(0.175, 0.899, "边界簇", fontsize=12.5, color=left_c["endo_edge"], ha="center", va="center", zorder=10)

    # Small yellow crescent below-left of Endothelial
    x_ys, y_ys = _sample_curved_strip(
        rng, 420, [[0.228, 0.865], [0.225, 0.848], [0.238, 0.840]], [0.0038, 0.0042, 0.0035]
    )
    _scatter(x_ys, y_ys, left_c["yellow_small"], s=0.9, alpha=0.80, z=3)
    _draw_organic_contour(ax, x_ys, y_ys, left_c["yellow_small"], lw=1.2, sigma=2.4, level=0.18)

    # Brown cluster (基态簇)
    x_tm1, y_tm1 = _sample_blob(rng, 700, 0.237, 0.815, 0.010, 0.0065, angle=-10)
    x_tm2, y_tm2 = _sample_blob(rng, 300, 0.249, 0.809, 0.006, 0.005, angle=-20)
    x_tm, y_tm = np.concatenate([x_tm1, x_tm2]), np.concatenate([y_tm1, y_tm2])
    _scatter(x_tm, y_tm, left_c["tumour"], s=1.0, alpha=0.88, z=3)
    _draw_organic_contour(ax, x_tm, y_tm, left_c["tumour"], lw=1.35, sigma=2.4, level=0.16)
    ax.text(0.273, 0.773, "基态簇", fontsize=12.0, color=left_c["tumour"], ha="center", va="center", zorder=10)

    # Small green cluster
    x_gs, y_gs = _sample_blob(rng, 280, 0.209, 0.772, 0.0055, 0.0045, angle=15)
    _scatter(x_gs, y_gs, left_c["green_small"], s=0.9, alpha=0.88, z=3)
    _draw_organic_contour(ax, x_gs, y_gs, left_c["green_small"], lw=1.2, sigma=2.4, level=0.18)

    # Elongated dual-lobe gray cluster
    x_gl, y_gl = _sample_blob(rng, 950, 0.276, 0.835, 0.012, 0.008, angle=15)
    x_gb, y_gb = _sample_curved_strip(
        rng, 450, [[0.285, 0.839], [0.312, 0.848], [0.330, 0.861]], [0.0048, 0.0038, 0.0048]
    )
    x_gr, y_gr = _sample_blob(rng, 800, 0.335, 0.864, 0.008, 0.007, angle=10)
    x_g_all = np.concatenate([x_gl, x_gb, x_gr])
    y_g_all = np.concatenate([y_gl, y_gb, y_gr])
    _scatter(x_gl, y_gl, left_c["gray_l"], s=1.0, alpha=0.80, z=3)
    _scatter(x_gb, y_gb, _blend(left_c["gray_l"], left_c["gray_r"], 0.4), s=0.9, alpha=0.60, z=3)
    _scatter(x_gr, y_gr, left_c["gray_r"], s=1.0, alpha=0.92, z=3)
    _draw_organic_contour(ax, x_g_all, y_g_all, left_c["gray_edge"], lw=1.4, sigma=2.8, level=0.11)

    # Upper-right magenta cluster
    x_mt, y_mt = _sample_curved_strip(
        rng, 1000, [[0.362, 0.778], [0.376, 0.795], [0.388, 0.812]], [0.006, 0.007, 0.005]
    )
    _scatter(x_mt, y_mt, left_c["magenta_top"], s=1.0, alpha=0.90, z=3)
    _draw_organic_contour(ax, x_mt, y_mt, left_c["magenta_edge"], lw=1.4, sigma=2.6, level=0.14)

    # Monocytes (簇群 A)
    x_m1, y_m1 = _sample_blob(rng, 1800, 0.146, 0.728, 0.009, 0.011, angle=-20)
    x_m2, y_m2 = _sample_blob(rng, 2200, 0.175, 0.703, 0.011, 0.013, angle=25)
    x_m3, y_m3 = _sample_curved_strip(
        rng, 700, [[0.143, 0.725], [0.165, 0.688], [0.186, 0.703]], [0.0055, 0.0065, 0.0055]
    )
    x_m_all = np.concatenate([x_m1, x_m2, x_m3])
    y_m_all = np.concatenate([y_m1, y_m2, y_m3])
    _scatter(x_m1, y_m1, left_c["mono_top"], s=1.0, alpha=0.92, z=3)
    _scatter(np.concatenate([x_m2, x_m3]), np.concatenate([y_m2, y_m3]), left_c["mono_bot"], s=1.0, alpha=0.90, z=3)
    _draw_organic_contour(ax, x_m_all, y_m_all, left_c["mono_edge"], lw=1.45, sigma=2.6, level=0.14)
    ax.text(0.105, 0.793, "簇群 A", fontsize=12.5, color=left_c["mono_edge"], ha="center", va="center", zorder=10)

    # cDCs (核心簇)
    x_dc, y_dc = _sample_blob(rng, 550, 0.145, 0.672, 0.0085, 0.0065, angle=10)
    _scatter(x_dc, y_dc, left_c["cdc"], s=0.95, alpha=0.90, z=4)
    _draw_organic_contour(ax, x_dc, y_dc, left_c["cdc_edge"], lw=1.35, sigma=2.5, level=0.16, zorder=7)
    ax.text(0.068, 0.692, "核心簇", fontsize=12.5, color="#1A1A1A", ha="center", va="center", zorder=10)

    # Macrophages (簇群 B)
    x_ma1, y_ma1 = _sample_blob(rng, 3200, 0.152, 0.614, 0.014, 0.019, angle=8)
    x_ma2, y_ma2 = _sample_blob(rng, 600, 0.165, 0.632, 0.008, 0.010, angle=-10)
    x_ma_hi, y_ma_hi = _sample_blob(rng, 180, 0.166, 0.614, 0.012, 0.009, angle=0)
    x_ma_all = np.concatenate([x_ma1, x_ma2])
    y_ma_all = np.concatenate([y_ma1, y_ma2])
    _scatter(x_ma_all, y_ma_all, left_c["macro"], s=1.0, alpha=0.92, z=3)
    _scatter(x_ma_hi, y_ma_hi, left_c["macro_hi"], s=0.9, alpha=0.78, z=4)
    _draw_organic_contour(ax, x_ma_all, y_ma_all, left_c["macro_edge"], lw=1.45, sigma=2.7, level=0.14)
    ax.text(0.130, 0.528, "簇群 B", fontsize=12.5, color=left_c["macro_edge"], ha="center", va="center", zorder=10)

    # Faint sparse bridge from macrophages to T-cell tail
    x_br, y_br = _sample_curved_strip(rng, 40, [[0.175, 0.602], [0.205, 0.598]], [0.0016, 0.0016])
    _scatter(x_br, y_br, left_c["t_yellow"], s=0.8, alpha=0.55, z=2)

    # Tiny dark cluster below macrophages
    x_td, y_td = _sample_curved_strip(rng, 220, [[0.214, 0.542], [0.228, 0.526]], [0.0030, 0.0030])
    _scatter(x_td, y_td, left_c["tiny_dark"], s=0.9, alpha=0.92, z=3)
    _draw_organic_contour(ax, x_td, y_td, left_c["tiny_dark"], lw=1.2, sigma=2.4, level=0.16)

    # B cells (簇群 C)
    x_b1, y_b1 = _sample_blob(rng, 420, 0.214, 0.494, 0.0052, 0.0060, angle=-15)
    x_b2, y_b2 = _sample_blob(rng, 520, 0.268, 0.478, 0.0055, 0.0068, angle=15)
    x_bb, y_bb = _sample_curved_strip(rng, 100, [[0.222, 0.490], [0.258, 0.482]], [0.0024, 0.0024])
    x_b_all = np.concatenate([x_b1, x_b2, x_bb])
    y_b_all = np.concatenate([y_b1, y_b2, y_bb])
    _scatter(x_b1, y_b1, left_c["b_left"], s=1.0, alpha=0.90, z=3)
    _scatter(x_b2, y_b2, left_c["b_right"], s=1.0, alpha=0.92, z=3)
    _scatter(x_bb, y_bb, _blend(left_c["b_left"], left_c["b_right"], 0.4), s=0.7, alpha=0.45, z=2)
    _draw_organic_contour(ax, x_b_all, y_b_all, left_c["b_edge"], lw=1.4, sigma=3.5, level=0.09)
    ax.text(0.336, 0.478, "簇群 C", fontsize=12.5, color=left_c["b_edge"], ha="center", va="center", zorder=10)

    # Main central T cells cluster (主簇群)
    x_ty, y_ty = _sample_curved_strip(
        rng, 2200,
        [[0.222, 0.591], [0.255, 0.592], [0.295, 0.598]],
        [0.0046, 0.0075, 0.0095],
    )
    x_tp, y_tp = _sample_curved_strip(
        rng, 1600,
        [[0.268, 0.713], [0.295, 0.706], [0.312, 0.692]],
        [0.0046, 0.0075, 0.0075],
    )
    x_tbl, y_tbl = _sample_blob(rng, 4200, 0.325, 0.705, 0.014, 0.015, angle=10)
    x_tcy1, y_tcy1 = _sample_blob(rng, 2600, 0.352, 0.684, 0.018, 0.012, angle=5)
    x_tcy2, y_tcy2 = _sample_curved_strip(
        rng, 1200,
        [[0.365, 0.684], [0.390, 0.687], [0.405, 0.692]],
        [0.0075, 0.006, 0.0045],
    )
    x_tcy = np.concatenate([x_tcy1, x_tcy2])
    y_tcy = np.concatenate([y_tcy1, y_tcy2])
    x_tgr, y_tgr = _sample_blob(rng, 2400, 0.309, 0.654, 0.015, 0.012, angle=-5)
    x_tr1, y_tr1 = _sample_blob(rng, 5200, 0.323, 0.610, 0.016, 0.021, angle=8)
    x_tr2, y_tr2 = _sample_blob(rng, 1400, 0.335, 0.630, 0.013, 0.013, angle=-10)
    x_tr = np.concatenate([x_tr1, x_tr2])
    y_tr = np.concatenate([y_tr1, y_tr2])

    _scatter(x_ty, y_ty, left_c["t_yellow"], s=1.0, alpha=0.88, z=3)
    _scatter(x_tp, y_tp, left_c["t_pink"], s=1.0, alpha=0.88, z=3)
    _scatter(x_tcy, y_tcy, left_c["t_cyan"], s=1.0, alpha=0.84, z=3)
    _scatter(x_tgr, y_tgr, left_c["t_gray"], s=1.0, alpha=0.75, z=4)
    _scatter(x_tbl, y_tbl, left_c["t_blue"], s=1.0, alpha=0.82, z=4)
    _scatter(x_tr, y_tr, left_c["t_red"], s=1.0, alpha=0.88, z=5)

    x_t_all = np.concatenate([x_ty, x_tp, x_tbl, x_tcy, x_tgr, x_tr])
    y_t_all = np.concatenate([y_ty, y_tp, y_tbl, y_tcy, y_tgr, y_tr])
    _draw_organic_contour(ax, x_t_all, y_t_all, left_c["t_edge"], lw=1.55, sigma=2.8, level=0.11, zorder=7)
    ax.text(0.354, 0.520, "主簇群", fontsize=12.5, color=left_c["t_edge"], ha="center", va="center", zorder=10)

    # NK cluster (伴随簇) — right of T cells
    x_nk1, y_nk1 = _sample_blob(rng, 2200, 0.415, 0.703, 0.015, 0.011, angle=18)
    x_nk2, y_nk2 = _sample_blob(rng, 1000, 0.398, 0.663, 0.011, 0.0095, angle=35)
    x_nk = np.concatenate([x_nk1, x_nk2])
    y_nk = np.concatenate([y_nk1, y_nk2])
    _scatter(x_nk, y_nk, left_c["nk"], s=1.0, alpha=0.85, z=4)
    _draw_organic_contour(ax, x_nk, y_nk, left_c["nk_edge"], lw=1.45, sigma=2.7, level=0.14, zorder=7)
    ax.text(0.478, 0.665, "伴随簇", fontsize=12.5,
            color=left_c["nk_edge"] if os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip() else "#E56590",
            ha="center", va="center", zorder=10,
            bbox=dict(boxstyle="round,pad=0.10", facecolor="#FFFFFF", edgecolor="none", alpha=0.75))

    # Subclustering annotation
    ax.text(0.460, 0.580, "主簇群细分聚类", fontsize=12.5, color="#1A1A1A",
            ha="center", va="center", zorder=10)

    # Bottom-left summary stats box
    box_rect = Rectangle((0.155, 0.123), 0.247, 0.180, facecolor="#FFFFFF",
                         edgecolor="#1A1A1A", linewidth=1.45, zorder=5)
    ax.add_patch(box_rect)
    stats_text = (
        "主工况: 252,667 样本\n"
        "迁移态: 31,416 样本\n"
        "基准态: 91,096 样本\n"
        "扰动簇: 11,059 样本"
    )
    ax.text(0.2785, 0.213, stats_text, fontsize=11.3, color="#111111",
            ha="center", va="center", linespacing=1.55, zorder=10)

    # ------------------------------------------------------------------
    # 3. Panel g (Right zoomed subcluster panel)
    # ------------------------------------------------------------------
    ax.text(0.585, 0.903, "g", fontsize=20, fontweight="bold", color="#1A1A1A",
            ha="center", va="center", zorder=10)
    ax.text(0.7685, 0.865, "队列 2 细分样本簇群", fontsize=13.5, color="#111111",
            ha="center", va="center", zorder=10)

    # Frame coordinates
    bx0, by0, bw, bh = 0.577, 0.391, 0.383, 0.440
    ax.add_patch(Rectangle((bx0, by0), bw, bh, facecolor="#FFFFFF",
                           edgecolor="#1A1A1A", linewidth=1.6, zorder=4))

    def _uv_to_fig(u, v):
        return bx0 + np.asarray(u) * bw, by0 + np.asarray(v) * bh

    # Local [0, 1] x [0, 1] subcluster clouds
    # 1. Tmem (royal blue) — upper left main body
    u_tm1, v_tm1 = _sample_blob(rng, 4200, 0.195, 0.675, 0.044, 0.078, angle=10)
    u_tm2, v_tm2 = _sample_blob(rng, 1800, 0.232, 0.755, 0.036, 0.045, angle=-20)
    u_tm3, v_tm3 = _sample_blob(rng, 1200, 0.205, 0.545, 0.034, 0.048, angle=5)
    u_tmem = np.concatenate([u_tm1, u_tm2, u_tm3])
    v_tmem = np.concatenate([v_tm1, v_tm2, v_tm3])

    # 2. TEM (sky blue) — upper-right cap sitting on Tmem
    u_em1, v_em1 = _sample_blob(rng, 2200, 0.295, 0.855, 0.040, 0.042, angle=22)
    u_em2, v_em2 = _sample_blob(rng, 450, 0.245, 0.800, 0.034, 0.038, angle=10)
    u_tem = np.concatenate([u_em1, u_em2])
    v_tem = np.concatenate([v_em1, v_em2])

    # 3. Treg-like (sea green) — compact cluster near neck
    u_tr_g, v_tr_g = _sample_blob(rng, 240, 0.372, 0.648, 0.014, 0.021, angle=-25)

    # 4. TAP-1 (medium gray) & TAP-2 (light gray) — lower-left big lobe
    u_ap1, v_ap1 = _sample_blob(rng, 4200, 0.215, 0.320, 0.055, 0.078, angle=-10)
    u_ap1b, v_ap1b = _sample_blob(rng, 1100, 0.168, 0.370, 0.030, 0.050, angle=12)
    u_tap1 = np.concatenate([u_ap1, u_ap1b])
    v_tap1 = np.concatenate([v_ap1, v_ap1b])

    u_ap2, v_ap2 = _sample_blob(rng, 3200, 0.255, 0.200, 0.052, 0.055, angle=-18)
    u_ap2b, v_ap2b = _sample_blob(rng, 1000, 0.210, 0.250, 0.044, 0.046, angle=15)
    u_tap2 = np.concatenate([u_ap2, u_ap2b])
    v_tap2 = np.concatenate([v_ap2, v_ap2b])

    # 5. Tex-1 (dark red) — upper-right dome of bottom main cluster
    u_ex1a, v_ex1a = _sample_blob(rng, 4600, 0.445, 0.425, 0.048, 0.058, angle=-12)
    u_ex1b, v_ex1b = _sample_blob(rng, 1200, 0.482, 0.365, 0.035, 0.042, angle=10)
    u_tex1 = np.concatenate([u_ex1a, u_ex1b])
    v_tex1 = np.concatenate([v_ex1a, v_ex1b])

    # 6. Tex-2 (vivid red) — central mixing zone
    u_ex2a, v_ex2a = _sample_blob(rng, 4200, 0.415, 0.265, 0.053, 0.072, angle=15)
    u_ex2b, v_ex2b = _sample_blob(rng, 1100, 0.368, 0.340, 0.042, 0.045, angle=-10)
    u_tex2 = np.concatenate([u_ex2a, u_ex2b])
    v_tex2 = np.concatenate([v_ex2a, v_ex2b])

    # 7. TPex (salmon pink) — bottom crescent below Tex-2
    u_pxa, v_pxa = _sample_curved_strip(
        rng, 2800,
        [[0.322, 0.115], [0.395, 0.088], [0.475, 0.160], [0.512, 0.242]],
        [0.026, 0.028, 0.031, 0.024],
    )
    u_pxb, v_pxb = _sample_blob(rng, 1000, 0.435, 0.162, 0.043, 0.038, angle=12)
    u_tpex = np.concatenate([u_pxa, u_pxb])
    v_tpex = np.concatenate([v_pxa, v_pxb])

    # 8. Tprol-1 (orange) — inner half of right tail
    u_p1, v_p1 = _sample_curved_strip(
        rng, 1500,
        [[0.552, 0.285], [0.640, 0.300], [0.735, 0.322], [0.790, 0.342]],
        [0.021, 0.019, 0.021, 0.021],
    )

    # 9. Tprol-2 (yellow) — outer tip of right tail curving up-right
    u_p2, v_p2 = _sample_curved_strip(
        rng, 1800,
        [[0.755, 0.338], [0.835, 0.378], [0.902, 0.415], [0.930, 0.430]],
        [0.024, 0.027, 0.022, 0.013],
    )

    # Scattered realistic overlap points across cluster interfaces
    def _mix_scatter(u_arr, v_arr, col, n_sub, spread=0.042):
        idx = rng.integers(0, len(u_arr), n_sub)
        return (u_arr[idx] + rng.normal(0, spread, n_sub),
                v_arr[idx] + rng.normal(0, spread, n_sub), col)

    # Clamp all right-panel points safely inside [0.065, 0.955] x [0.045, 0.945]
    def _clip_uv(u, v):
        return np.clip(u, 0.065, 0.955), np.clip(v, 0.045, 0.945)

    u_tmem, v_tmem = _clip_uv(u_tmem, v_tmem)
    u_tem, v_tem = _clip_uv(u_tem, v_tem)
    u_tr_g, v_tr_g = _clip_uv(u_tr_g, v_tr_g)
    u_tap1, v_tap1 = _clip_uv(u_tap1, v_tap1)
    u_tap2, v_tap2 = _clip_uv(u_tap2, v_tap2)
    u_tex1, v_tex1 = _clip_uv(u_tex1, v_tex1)
    u_tex2, v_tex2 = _clip_uv(u_tex2, v_tex2)
    u_tpex, v_tpex = _clip_uv(u_tpex, v_tpex)
    u_p1, v_p1 = _clip_uv(u_p1, v_p1)
    u_p2, v_p2 = _clip_uv(u_p2, v_p2)

    layers = [
        (u_tap2, v_tap2, sub_c["tap2"], 2.2, 0.88),
        (u_tap1, v_tap1, sub_c["tap1"], 2.1, 0.86),
        (u_tpex, v_tpex, sub_c["tpex"], 2.2, 0.90),
        (u_tex2, v_tex2, sub_c["tex2"], 2.0, 0.84),
        (u_tex1, v_tex1, sub_c["tex1"], 2.0, 0.88),
        (u_p1, v_p1, sub_c["prol1"], 2.2, 0.90),
        (u_p2, v_p2, sub_c["prol2"], 2.2, 0.90),
        (u_tmem, v_tmem, sub_c["tmem"], 2.0, 0.88),
        (u_tem, v_tem, sub_c["tem"], 2.1, 0.88),
        (u_tr_g, v_tr_g, sub_c["treg"], 2.8, 0.92),
    ]
    for u, v, col, sz, al in layers:
        fx, fy = _uv_to_fig(u, v)
        ax.scatter(fx, fy, s=sz, color=col, linewidths=0, alpha=al, rasterized=True, zorder=5)

    mix_specs = [
        (u_tap1, v_tap1, sub_c["tex2"], 220, 0.045),
        (u_tap2, v_tap2, sub_c["tmem"], 85, 0.045),
        (u_tex2, v_tex2, sub_c["tex1"], 260, 0.042),
        (u_tex2, v_tex2, sub_c["tpex"], 240, 0.040),
        (u_tex1, v_tex1, sub_c["tex2"], 260, 0.038),
        (u_tmem, v_tmem, sub_c["tem"], 180, 0.038),
        (u_tem, v_tem, sub_c["tmem"], 150, 0.034),
        (u_p1, v_p1, sub_c["prol2"], 130, 0.028),
        (u_p2, v_p2, sub_c["prol1"], 120, 0.030),
        (u_p1, v_p1, sub_c["tmem"], 55, 0.025),
        (u_tex2, v_tex2, sub_c["tap1"], 180, 0.044),
    ]
    for u_src, v_src, col, n_m, sp in mix_specs:
        um, vm, c = _mix_scatter(u_src, v_src, col, n_m, spread=sp)
        um, vm = _clip_uv(um, vm)
        fx, fy = _uv_to_fig(um, vm)
        ax.scatter(fx, fy, s=1.9, color=c, linewidths=0, alpha=0.82, rasterized=True, zorder=6)

    # Dashed blue contour enclosing Tmem + TEM with clean white halo gap
    fx_b, fy_b = _uv_to_fig(np.concatenate([u_tmem, u_tem]), np.concatenate([v_tmem, v_tem]))
    _draw_organic_contour(
        ax, fx_b, fy_b, sub_c["tmem"], lw=1.75, sigma=5.6, level=0.055,
        xlim=(bx0, bx0 + bw), ylim=(by0, by0 + bh), bins=240,
        ls=(0, (6.0, 2.5)), zorder=9,
    )
    lx, ly = _uv_to_fig(0.488, 0.875)
    ax.text(lx, ly, "稳态簇", fontsize=13.5, color=sub_c["tmem"], ha="center", va="center", zorder=10)

    # Dashed red contour enclosing Tex-1 + Tex-2 + TPex + Tprol-1 + Tprol-2 with clean white halo gap
    u_ex_all = np.concatenate([u_tex1, u_tex2, u_tpex, u_p1, u_p2])
    v_ex_all = np.concatenate([v_tex1, v_tex2, v_tpex, v_p1, v_p2])
    fx_r, fy_r = _uv_to_fig(u_ex_all, v_ex_all)
    _draw_organic_contour(
        ax, fx_r, fy_r, sub_c["tex2"], lw=1.75, sigma=5.4, level=0.038,
        xlim=(bx0, bx0 + bw), ylim=(by0, by0 + bh), bins=260,
        ls=(0, (6.0, 2.5)), zorder=9,
    )
    lx2, ly2 = _uv_to_fig(0.795, 0.625)
    ax.text(lx2, ly2, "衰减簇", fontsize=13.5, color=sub_c["tex2"], ha="center", va="center", zorder=10)

    # ------------------------------------------------------------------
    # 4. Right panel legend (2 columns x 5 rows)
    # ------------------------------------------------------------------
    col1 = [
        (sub_c["tex1"], "子簇 A-1"),
        (sub_c["tex2"], "子簇 A-2"),
        (sub_c["tpex"], "子簇 A-p"),
        (sub_c["prol1"], "子簇 P-1"),
        (sub_c["prol2"], "子簇 P-2"),
    ]
    col2 = [
        (sub_c["tap1"], "子簇 B-1"),
        (sub_c["tap2"], "子簇 B-2"),
        (sub_c["treg"], "过渡簇 R"),
        (sub_c["tem"], "子簇 E-1"),
        (sub_c["tmem"], "稳态簇 M"),
    ]
    row_ys = [0.296, 0.240, 0.184, 0.128, 0.072]

    for (col_c, label), ry in zip(col1, row_ys):
        ax.scatter([0.635], [ry], s=26, color=col_c, linewidths=0, zorder=10)
        ax.text(0.650, ry, label, fontsize=11.8, color="#111111", ha="left", va="center", zorder=10)

    for (col_c, label), ry in zip(col2, row_ys):
        ax.scatter([0.785], [ry], s=26, color=col_c, linewidths=0, zorder=10)
        ax.text(0.800, ry, label, fontsize=11.8, color="#111111", ha="left", va="center", zorder=10)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
