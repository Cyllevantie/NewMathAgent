import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, Polygon
import numpy as np
from scipy.ndimage import gaussian_filter

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _biexp_fwd(vals, cofactor):
    return np.arcsinh(np.asarray(vals, dtype=float) / cofactor)


def _make_minor_ticks(low_decade, high_decade, include_neg_up_to=None):
    """Build FlowJo-style minor ticks (dense linear steps near 0, log steps in tails)."""
    ticks = [0.0]
    # Near-zero linear-like minor ticks
    for v in range(100, 1000, 100):
        ticks.append(float(v))
        ticks.append(-float(v))
    for v in range(1000, 10000, 1000):
        ticks.append(float(v))
        ticks.append(-float(v))
    # Decade minor ticks
    for d in range(low_decade, high_decade + 1):
        base = 10.0 ** d
        for m in range(2, 10):
            ticks.append(m * base)
            if include_neg_up_to is not None and d <= include_neg_up_to:
                ticks.append(-m * base)
    return np.array(sorted(set(ticks)), dtype=float)


def _configure_biexp_axes(ax, cx, cy, ux_lim, uy_lim, x_major, y_major, x_minor_raw, y_minor_raw, x_label, y_label):
    ax.set_xlim(ux_lim)
    ax.set_ylim(uy_lim)

    x_maj_u = _biexp_fwd(x_major, cx)
    y_maj_u = _biexp_fwd(y_major, cy)

    def _fmt_tick(v):
        if v == 0:
            return "0"
        av = abs(v)
        exp = int(round(np.log10(av)))
        sign = "-" if v < 0 else ""
        return rf"${sign}10^{{{exp}}}$"

    ax.set_xticks(x_maj_u)
    ax.set_xticklabels([_fmt_tick(v) for v in x_major], fontsize=10.5, color="#111111")
    ax.set_yticks(y_maj_u)
    ax.set_yticklabels([_fmt_tick(v) for v in y_major], fontsize=10.5, color="#111111")

    xm_u = _biexp_fwd(x_minor_raw, cx)
    xm_u = xm_u[(xm_u >= ux_lim[0]) & (xm_u <= ux_lim[1])]
    ym_u = _biexp_fwd(y_minor_raw, cy)
    ym_u = ym_u[(ym_u >= uy_lim[0]) & (ym_u <= uy_lim[1])]

    ax.set_xticks(xm_u, minor=True)
    ax.set_yticks(ym_u, minor=True)

    ax.tick_params(axis="both", which="major", direction="out", length=4.2, width=0.8, color="#111111", pad=3.5)
    ax.tick_params(axis="both", which="minor", direction="out", length=2.4, width=0.55, color="#222222")

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(0.85)
        spine.set_color("#111111")

    ax.set_xlabel(x_label, fontsize=11.0, labelpad=6.0, color="#111111")
    ax.set_ylabel(y_label, fontsize=11.0, labelpad=4.0, color="#111111")
    ax.set_facecolor("#FFFFFF")


def _density_colors(x, y, ux_lim, uy_lim, bins=180, sigma=1.8, gamma=0.58):
    """Compute smoothed 2D histogram density at each point for authentic pseudocolor scatter."""
    h, xedges, yedges = np.histogram2d(x, y, bins=bins, range=[ux_lim, uy_lim])
    hs = gaussian_filter(h, sigma=sigma)
    ix = np.clip(np.searchsorted(xedges, x, side="right") - 1, 0, bins - 1)
    iy = np.clip(np.searchsorted(yedges, y, side="right") - 1, 0, bins - 1)
    d = hs[ix, iy]
    d_max = np.percentile(d, 99.6) if d.size > 0 else 1.0
    d_norm = np.clip(d / max(d_max, 1e-9), 0.0, 1.0)
    d_norm = np.power(d_norm, gamma)
    order = np.argsort(d_norm)
    return x[order], y[order], d_norm[order]


def _frac_to_data(pts_frac, ux_lim, uy_lim):
    arr = np.asarray(pts_frac, dtype=float)
    dx = ux_lim[0] + arr[:, 0] * (ux_lim[1] - ux_lim[0])
    dy = uy_lim[0] + arr[:, 1] * (uy_lim[1] - uy_lim[0])
    return np.column_stack([dx, dy])


def _draw_gate(ax, pts_frac, ux_lim, uy_lim, lw=0.85, color="#111111"):
    pts = _frac_to_data(pts_frac, ux_lim, uy_lim)
    poly = Polygon(pts, closed=True, fill=False, edgecolor=color, linewidth=lw, joinstyle="miter", zorder=6)
    ax.add_patch(poly)


def _sample_panel_f(rng, ux_lim, uy_lim):
    # Main elongated vertical-tilted capsule strictly inside the central tilted gate
    n_main = 30000
    t = rng.uniform(-0.20, 0.21, size=n_main)
    t_core = rng.normal(0.01, 0.105, size=n_main)
    t_mix = np.where(rng.random(n_main) < 0.60, t_core, t)
    t_mix = np.clip(t_mix, -0.255, 0.245)
    fx_center = 0.302 - 0.17 * t_mix
    spread_x = 0.025 + 0.009 * np.exp(-(t_mix / 0.16) ** 2)
    fx_main = fx_center + rng.normal(0.0, spread_x, size=n_main)
    fy_main = 0.405 + t_mix + rng.normal(0.0, 0.025, size=n_main)

    # Narrow crisp royal-blue outer halo staying inside gate bounds
    n_halo = 5200
    th = np.clip(rng.uniform(-0.26, 0.24, size=n_halo), -0.27, 0.25)
    fx_halo = 0.302 - 0.17 * th + rng.normal(0.0, 0.048, size=n_halo)
    fy_halo = 0.405 + th + rng.normal(0.0, 0.032, size=n_halo)

    # Right gate sparse population ("早期簇")
    n_early = 700
    fx_e1 = rng.normal(0.752, 0.048, size=int(n_early * 0.65))
    fy_e1 = rng.normal(0.515, 0.095, size=int(n_early * 0.65))
    fx_e2 = rng.normal(0.742, 0.055, size=n_early - int(n_early * 0.65))
    fy_e2 = rng.uniform(0.19, 0.69, size=n_early - int(n_early * 0.65))

    # Top gate very sparse scatter ("循环簇")
    n_rec = 115
    fx_r1 = rng.normal(0.30, 0.065, size=75)
    fy_r1 = rng.normal(0.745, 0.038, size=75)
    fx_r2 = rng.uniform(0.04, 0.71, size=n_rec - 75)
    fy_r2 = rng.uniform(0.76, 0.90, size=n_rec - 75)

    # Sparse axis-margin outliers
    n_out = 55
    fx_o = rng.uniform(0.12, 0.92, size=n_out)
    fy_o = np.where(rng.random(n_out) < 0.40, rng.uniform(0.002, 0.012, size=n_out), rng.uniform(0.05, 0.70, size=n_out))

    fx = np.concatenate([fx_main, fx_halo, fx_e1, fx_e2, fx_r1, fx_r2, fx_o])
    fy = np.concatenate([fy_main, fy_halo, fy_e1, fy_e2, fy_r1, fy_r2, fy_o])
    mask = (fx >= 0.005) & (fx <= 0.990) & (fy >= 0.003) & (fy <= 0.990)
    ux = ux_lim[0] + fx[mask] * (ux_lim[1] - ux_lim[0])
    uy = uy_lim[0] + fy[mask] * (uy_lim[1] - uy_lim[0])
    return ux, uy


def _sample_panel_g(rng, ux_lim, uy_lim):
    # Dense lower-left core ("red-orange-yellow-green" body), shifted slightly up so bottom stays white
    n_core = 38000
    c1 = rng.multivariate_normal([0.308, 0.258], [[0.0046, 0.0014], [0.0014, 0.0032]], size=n_core)

    # Rightward green-cyan-blue shoulder extending into lower-right gate ("终态簇")
    n_sh = 11000
    sh = rng.multivariate_normal([0.485, 0.292], [[0.0095, 0.0022], [0.0022, 0.0048]], size=n_sh)

    # Lower-right deep royal-blue tail toward 10^6 (kept above fy=0.12 so "终态簇" is on pure white)
    n_tail = 3400
    tl = rng.multivariate_normal([0.618, 0.290], [[0.0072, 0.0024], [0.0024, 0.0082]], size=n_tail)

    # Upper-right diagonal plume (vivid royal blue with delicate cyan interior speckles)
    n_plume = 9600
    s = rng.beta(1.5, 1.5, size=n_plume)
    px = 0.43 + 0.32 * s + rng.normal(0.0, 0.062 * (1.12 - 0.32 * s), size=n_plume)
    py = 0.43 + 0.43 * s + rng.normal(0.0, 0.070 * (1.05 - 0.18 * s), size=n_plume)

    # Secondary diffuse bridge from core toward plume
    n_br = 4200
    sb = rng.uniform(0.0, 1.0, size=n_br)
    bx = 0.33 + 0.31 * sb + rng.normal(0.0, 0.068, size=n_br)
    by = 0.34 + 0.35 * sb + rng.normal(0.0, 0.056, size=n_br)

    # Soft blue outer halo
    n_halo = 3200
    hl = rng.multivariate_normal([0.335, 0.275], [[0.0115, 0.0025], [0.0025, 0.0092]], size=n_halo)

    # Very sparse dots in lower half of "演进态" (keep upper-left label completely clean)
    n_sp = 110
    spx = rng.uniform(0.10, 0.48, size=n_sp)
    spy = rng.uniform(0.45, 0.72, size=n_sp)

    # Small upper-right tip dots
    n_tip = 650
    st = rng.uniform(0.0, 1.0, size=n_tip)
    tx = 0.66 + 0.18 * st + rng.normal(0.0, 0.044, size=n_tip)
    ty = 0.72 + 0.22 * st + rng.normal(0.0, 0.046, size=n_tip)

    pts = np.vstack([
        c1,
        sh,
        tl,
        np.column_stack([px, py]),
        np.column_stack([bx, by]),
        hl,
        np.column_stack([spx, spy]),
        np.column_stack([tx, ty]),
    ])
    fx, fy = pts[:, 0], pts[:, 1]
    mask = (fx >= 0.04) & (fx <= 0.89) & (fy >= 0.09) & (fy <= 0.98)
    ux = ux_lim[0] + fx[mask] * (ux_lim[1] - ux_lim[0])
    uy = uy_lim[0] + fy[mask] * (uy_lim[1] - uy_lim[0])
    return ux, uy


def _sample_panel_h(rng, ux_lim, uy_lim):
    # Main tilted oval cluster inside "晚期簇" gate (authentic crisp speckled FlowJo look)
    n_main = 4600
    c1 = rng.multivariate_normal([0.625, 0.578], [[0.0068, 0.0052], [0.0052, 0.0098]], size=n_main)

    # Moderate inner ridge for crisp speckled green/yellow/orange-red pixels (not opaque red blob)
    n_ridge = 950
    c2 = rng.multivariate_normal([0.622, 0.574], [[0.0032, 0.0024], [0.0024, 0.0046]], size=n_ridge)

    # Leftward diffuse cloud outside gate
    n_left = 850
    lx = rng.normal(0.32, 0.092, size=n_left)
    ly = rng.normal(0.56, 0.112, size=n_left)
    l_keep = lx > 0.08
    lx, ly = lx[l_keep], ly[l_keep]

    # Upper-right sparse scatter inside gate
    n_ur = 420
    ux_s = rng.normal(0.74, 0.068, size=n_ur)
    uy_s = rng.normal(0.77, 0.072, size=n_ur)

    # Bottom tail inside gate
    n_bt = 320
    bx = rng.normal(0.51, 0.055, size=n_bt)
    by = rng.normal(0.41, 0.070, size=n_bt)

    pts = np.vstack([
        c1,
        c2,
        np.column_stack([lx, ly]),
        np.column_stack([ux_s, uy_s]),
        np.column_stack([bx, by]),
    ])
    fx, fy = pts[:, 0], pts[:, 1]
    mask = (fx >= 0.06) & (fx <= 0.90) & (fy >= 0.20) & (fy <= 0.94)
    ux = ux_lim[0] + fx[mask] * (ux_lim[1] - ux_lim[0])
    uy = uy_lim[0] + fy[mask] * (uy_lim[1] - uy_lim[0])
    return ux, uy


def main():
    rng = np.random.default_rng(202509)

    # Theme / colormap contract
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    flow_colors = [
        "#0000F5",
        "#143DF8",
        "#00A6FF",
        "#0FD1C0",
        "#5DE322",
        "#D4F000",
        "#FFC800",
        "#F56400",
        "#E81400",
    ]
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        arrow_color = cmap(0.22)
    elif pal_env or cust_env:
        pal = get_palette("auto")
        if len(pal) < 2:
            pal = [pal[0], "#F5F5F5"]
        cmap = LinearSegmentedColormap.from_list("nma_recolor", pal, N=256)
        arrow_color = pal[0]
    else:
        cmap = LinearSegmentedColormap.from_list("flow_pseudocolor", flow_colors, N=256)
        arrow_color = "#2C63B8"

    # Match reference aspect ratio 1506 x 578 (AR = 2.606) with 3 exact square panels
    fig_w, fig_h = 9.60, 3.68
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Panel boxes in figure coordinates (width/height chosen so panels are exact squares)
    ax_h = 0.630
    ax_w = ax_h * (fig_h / fig_w)  # exact square in inches (~0.2415)
    y0 = 0.220

    ax_f = fig.add_axes([0.100, y0, ax_w, ax_h])
    ax_g = fig.add_axes([0.416, y0, ax_w, ax_h])
    ax_h_plot = fig.add_axes([0.728, y0, ax_w, ax_h])

    # ---- Panel f ----
    cx_f, cy_f = 1500.0, 1500.0
    ux_f, uy_f = (-4.2, 8.2), (-5.1, 8.3)
    xf_raw, yf_raw = _sample_panel_f(rng, ux_f, uy_f)
    xf, yf, df = _density_colors(xf_raw, yf_raw, ux_f, uy_f, bins=210, sigma=1.45, gamma=0.52)
    ax_f.scatter(xf, yf, c=df, cmap=cmap, vmin=0.0, vmax=1.0, s=0.68, marker="o", linewidths=0, edgecolors="none", rasterized=True, zorder=3)

    _configure_biexp_axes(
        ax_f,
        cx_f,
        cy_f,
        ux_f,
        uy_f,
        x_major=[-1e4, 0, 1e4, 1e5, 1e6],
        y_major=[-1e5, -1e4, 0, 1e4, 1e5, 1e6],
        x_minor_raw=_make_minor_ticks(4, 6, include_neg_up_to=4),
        y_minor_raw=_make_minor_ticks(4, 6, include_neg_up_to=5),
        x_label="通道A-信号强度",
        y_label="通道B-信号强度",
    )

    # Gates for Panel f
    _draw_gate(ax_f, [(0.012, 0.752), (0.742, 0.752), (0.742, 0.996), (0.012, 0.996)], ux_f, uy_f)
    _draw_gate(ax_f, [(0.118, 0.688), (0.478, 0.706), (0.496, 0.102), (0.398, 0.072), (0.165, 0.082)], ux_f, uy_f)
    _draw_gate(ax_f, [(0.614, 0.095), (0.936, 0.095), (0.936, 0.718), (0.614, 0.718)], ux_f, uy_f)

    ax_f.text(0.052, 0.945, "循环态", transform=ax_f.transAxes, fontsize=10.8, ha="left", va="top", color="#111111", zorder=8)
    ax_f.text(0.642, 0.120, "早期簇", transform=ax_f.transAxes, fontsize=10.8, ha="left", va="bottom", color="#111111", zorder=8)

    # ---- Panel g ----
    cx_g, cy_g = 2400.0, 820.0
    ux_g, uy_g = (-3.4, 9.1), (-2.0, 6.5)
    xg_raw, yg_raw = _sample_panel_g(rng, ux_g, uy_g)
    xg, yg, dg = _density_colors(xg_raw, yg_raw, ux_g, uy_g, bins=210, sigma=1.55, gamma=0.72)
    ax_g.scatter(xg, yg, c=dg, cmap=cmap, vmin=0.0, vmax=1.0, s=0.65, marker="o", linewidths=0, edgecolors="none", rasterized=True, zorder=3)

    _configure_biexp_axes(
        ax_g,
        cx_g,
        cy_g,
        ux_g,
        uy_g,
        x_major=[-1e4, 0, 1e4, 1e5, 1e6, 1e7],
        y_major=[-1e3, 0, 1e3, 1e4, 1e5],
        x_minor_raw=_make_minor_ticks(4, 7, include_neg_up_to=4),
        y_minor_raw=_make_minor_ticks(3, 5, include_neg_up_to=3),
        x_label="通道C-信号强度",
        y_label="通道D-信号强度",
    )
    ax_g.yaxis.label.set_bbox(dict(facecolor="#FFFFFF", edgecolor="none", pad=1.2))
    ax_g.yaxis.label.set_zorder(12)

    # Gates for Panel g
    _draw_gate(ax_g, [(0.008, 0.990), (0.584, 0.978), (0.436, 0.482), (0.044, 0.440)], ux_g, uy_g)
    _draw_gate(ax_g, [(0.608, 0.976), (0.882, 0.988), (0.878, 0.372), (0.456, 0.492)], ux_g, uy_g)
    _draw_gate(ax_g, [(0.036, 0.014), (0.382, 0.014), (0.382, 0.422), (0.036, 0.422)], ux_g, uy_g)
    _draw_gate(ax_g, [(0.382, 0.014), (0.382, 0.416), (0.456, 0.478), (0.875, 0.348), (0.888, 0.022)], ux_g, uy_g)

    ax_g.text(0.052, 0.945, "演进态", transform=ax_g.transAxes, fontsize=10.8, ha="left", va="top", color="#111111", zorder=8)
    ax_g.text(0.412, 0.038, "终态簇", transform=ax_g.transAxes, fontsize=10.8, ha="left", va="bottom", color="#111111", zorder=8)

    # ---- Panel h ----
    cx_h, cy_h = 1800.0, 1800.0
    ux_h, uy_h = (-3.8, 7.6), (-2.7, 8.2)
    xh_raw, yh_raw = _sample_panel_h(rng, ux_h, uy_h)
    xh, yh, dh = _density_colors(xh_raw, yh_raw, ux_h, uy_h, bins=180, sigma=1.15, gamma=0.56)
    ax_h_plot.scatter(xh, yh, c=dh, cmap=cmap, vmin=0.0, vmax=1.0, s=0.92, marker="o", linewidths=0, edgecolors="none", rasterized=True, zorder=3)

    _configure_biexp_axes(
        ax_h_plot,
        cx_h,
        cy_h,
        ux_h,
        uy_h,
        x_major=[-1e4, 0, 1e4, 1e5],
        y_major=[0, 1e4, 1e5, 1e6],
        x_minor_raw=_make_minor_ticks(4, 6, include_neg_up_to=4),
        y_minor_raw=_make_minor_ticks(4, 6, include_neg_up_to=3),
        x_label="指标E-通道强度",
        y_label="散射强度",
    )

    # Gate for Panel h
    _draw_gate(ax_h_plot, [(0.428, 0.195), (0.922, 0.195), (0.922, 0.958), (0.428, 0.958)], ux_h, uy_h)
    ax_h_plot.text(0.878, 0.240, "晚期簇", transform=ax_h_plot.transAxes, fontsize=10.8, ha="right", va="bottom", color="#111111", zorder=8)

    # ---- Panel labels (f, g, h) ----
    for lbl, ax_cur in [("f", ax_f), ("g", ax_g), ("h", ax_h_plot)]:
        pos = ax_cur.get_position()
        fig.text(pos.x0 - 0.058, pos.y1 + 0.025, lbl, fontsize=13.5, fontweight="bold", ha="left", va="bottom", color="#000000")

    # ---- Inter-panel gating arrows ----
    pos_f = ax_f.get_position()
    pos_g = ax_g.get_position()
    pos_h = ax_h_plot.get_position()

    arrow_fg = FancyArrowPatch(
        (pos_f.x0 + 0.45 * pos_f.width, pos_f.y0 + 0.665 * pos_f.height),
        (pos_g.x0 - 0.006, pos_g.y0 + 0.665 * pos_g.height),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=5.5,head_width=2.6",
        linewidth=1.15,
        color=arrow_color,
        zorder=9,
    )
    fig.add_artist(arrow_fg)

    arrow_gh = FancyArrowPatch(
        (pos_g.x0 + 0.83 * pos_g.width, pos_g.y0 + 0.945 * pos_g.height),
        (pos_h.x0 - 0.006, pos_h.y0 + 0.945 * pos_h.height),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=5.5,head_width=2.6",
        linewidth=1.15,
        color=arrow_color,
        zorder=9,
    )
    fig.add_artist(arrow_gh)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.25, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
