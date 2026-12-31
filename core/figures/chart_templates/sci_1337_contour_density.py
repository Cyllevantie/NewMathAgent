import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Ellipse, Polygon, Rectangle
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


def _is_recolor_mode() -> bool:
    return bool(
        os.environ.get("NMA_FIG_PALETTE")
        or os.environ.get("NMA_FIG_CUSTOM_COLORS")
        or os.environ.get("NMA_FIG_CMAP")
    )


def _get_theme():
    recolor = _is_recolor_mode()
    if not recolor:
        return {
            "recolor": False,
            "c1": "#000000",
            "c2": "#FFFFFF",
            "edge": "#111111",
            "bar_fill_1": "#FFFFFF",
            "bar_fill_2": "#FFFFFF",
            "bar_edge_1": "#111111",
            "bar_edge_2": "#111111",
            "line": "#111111",
            "pair_line": "#222222",
            "contour_line": "#1A1A1A",
            "contour_soft": "#6E6E6E",
            "dot_outlier": "#0F0F0F",
            "gate": "#222222",
            "gate_bold": "#111111",
            "cmap": None,
            "text": "#000000",
            "bg_tint": "#FFFFFF",
            "sig": "#000000",
        }
    pal = list(get_palette("auto"))
    if len(pal) < 4:
        pal = (pal * 4)[:4]
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
    else:
        cmap = LinearSegmentedColormap.from_list("nma_flow_theme", ["#FFFFFF", pal[0], pal[1], pal[2]])
    return {
        "recolor": True,
        "c1": pal[0],
        "c2": pal[1],
        "edge": pal[2],
        "bar_fill_1": pal[0],
        "bar_fill_2": pal[1],
        "bar_edge_1": pal[0],
        "bar_edge_2": pal[1],
        "line": pal[2],
        "pair_line": pal[2],
        "contour_line": pal[0],
        "contour_soft": pal[1],
        "dot_outlier": pal[0],
        "gate": pal[2],
        "gate_bold": pal[3],
        "cmap": cmap,
        "text": "#111111",
        "bg_tint": "#FFFFFF",
        "sig": pal[2],
    }


def _style_bar_ax(ax, hide_top_right=True):
    if hide_top_right:
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_linewidth(0.95)
        ax.spines[sp].set_color("#111111")
    ax.tick_params(axis="both", which="major", direction="out", length=3.5, width=0.9, labelsize=9.6, pad=2.5)
    ax.set_facecolor("#FFFFFF")


def _style_flow_ax(ax):
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.9)
        sp.set_color("#111111")
    ax.tick_params(axis="both", which="major", direction="out", length=3.0, width=0.85, labelsize=9.0, pad=2.0)
    ax.set_facecolor("#FFFFFF")


def _draw_flow_contour_dots(
    ax,
    pts,
    theme,
    bins=110,
    sigma=1.55,
    n_levels=12,
    outlier_frac=0.06,
    show_dots=True,
    dot_size=1.25,
    dot_marker="o",
    soft_contour=False,
    max_dots=4200,
    seed=0,
):
    """FlowJo-style contour lines with optional outer stippled event dots."""
    rng = np.random.default_rng(seed)
    x = np.clip(pts[:, 0], 0.005, 0.995)
    y = np.clip(pts[:, 1], 0.005, 0.995)

    H, xedges, yedges = np.histogram2d(x, y, bins=bins, range=[[0.0, 1.0], [0.0, 1.0]])
    Z = gaussian_filter(H.T, sigma=sigma)
    zmax = float(Z.max())
    if zmax <= 0:
        return

    xc = 0.5 * (xedges[:-1] + xedges[1:])
    yc = 0.5 * (yedges[:-1] + yedges[1:])

    # Power-spaced levels closely resemble FlowJo 5% / geometric contours
    q = np.linspace(outlier_frac ** 0.55, 0.96 ** 0.55, n_levels) ** (1.0 / 0.55)
    levels = q * zmax
    low_thr = levels[0]

    if show_dots:
        ix = np.clip(np.searchsorted(xedges, x, side="right") - 1, 0, bins - 1)
        iy = np.clip(np.searchsorted(yedges, y, side="right") - 1, 0, bins - 1)
        dval = Z[iy, ix]
        mask = dval < (low_thr * 1.18)
        ox, oy = x[mask], y[mask]
        if len(ox) > max_dots:
            idx = rng.choice(len(ox), size=max_dots, replace=False)
            ox, oy = ox[idx], oy[idx]
        ax.scatter(
            ox,
            oy,
            s=dot_size,
            marker=dot_marker,
            c=theme["dot_outlier"],
            alpha=0.82 if theme["recolor"] else 0.88,
            linewidths=0,
            rasterized=True,
            zorder=2,
        )

    if theme["recolor"] and theme["cmap"] is not None:
        fill_levels = np.concatenate([[low_thr * 0.85], levels, [zmax * 1.05]])
        ax.contourf(
            xc,
            yc,
            Z,
            levels=fill_levels,
            cmap=theme["cmap"],
            alpha=0.86,
            zorder=3,
        )
        line_color = theme["contour_soft"] if soft_contour else theme["contour_line"]
        ax.contour(
            xc,
            yc,
            Z,
            levels=levels,
            colors=[line_color],
            linewidths=0.68,
            alpha=0.90,
            zorder=4,
        )
    else:
        # Paint clean white base inside lowest contour so dense dots frame the contour cleanly
        ax.contourf(
            xc,
            yc,
            Z,
            levels=[low_thr, zmax * 1.05],
            colors=["#FFFFFF"],
            zorder=3,
        )
        ax.contour(
            xc,
            yc,
            Z,
            levels=levels,
            colors=[theme["contour_soft"] if soft_contour else theme["contour_line"]],
            linewidths=0.42 if soft_contour else 0.52,
            zorder=4,
        )

    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)


def _sample_gauss(rng, n, mean, cov):
    return rng.multivariate_normal(mean, cov, size=n)


def _sample_a_main(rng, gate_weight=1.0):
    """MHC2 (Y) vs CD11c (X) flow plot with vertical left bulk + small right oval gate."""
    # Main vertical bulk at x~0.28, y~0.22..0.82
    p1 = _sample_gauss(rng, 18000, [0.27, 0.44], [[0.0022, 0.0002], [0.0002, 0.0110]])
    p2 = _sample_gauss(rng, 10000, [0.29, 0.62], [[0.0028, -0.0003], [-0.0003, 0.0105]])
    p3 = _sample_gauss(rng, 6500, [0.26, 0.28], [[0.0018, 0.0001], [0.0001, 0.0065]])
    # Broad dim diagonal cloud to the right (low-mid CD11c, mid-high MHC2)
    p4 = _sample_gauss(rng, 4200, [0.46, 0.56], [[0.0130, 0.0020], [0.0020, 0.0180]])
    p5 = _sample_gauss(rng, 1800, [0.58, 0.64], [[0.0110, 0.0015], [0.0015, 0.0130]])
    # Gated high-CD11c / high-MHC2 population near (0.80, 0.70)
    p6 = _sample_gauss(rng, int(520 * gate_weight), [0.80, 0.69], [[0.0038, 0.0008], [0.0008, 0.0052]])
    # Sparse wide scatter
    p7 = rng.uniform([0.08, 0.12], [0.95, 0.90], size=(600, 2))
    bulk = np.vstack([p1, p2, p3])
    bulk[:,0] = 0.31 + (bulk[:,0]-0.27)*0.62
    bulk[:,1] = 0.49 + (bulk[:,1]-0.45)*0.73
    cloud = np.vstack([p4, p5, p6])
    cloud = cloud[(cloud[:,1]<0.75) & (cloud[:,0]>0.32)]
    return np.vstack([bulk, cloud, p7[:60]])


def _sample_a_sub(rng, c1_w=1.0, c2_w=1.0, dn_w=1.0):
    """CD8a (Y) vs CD11b (X) contour plot."""
    p_c1 = _sample_gauss(rng, int(3600 * c1_w), [0.285, 0.694], [[0.0026, -0.0014], [-0.0014, 0.0041]])
    p_dn = _sample_gauss(rng, int(7200 * dn_w), [0.305, 0.23], [[0.0090, 0.0002], [0.0002, 0.0017]])
    p_c2 = _sample_gauss(rng, int(9200 * c2_w), [0.59, 0.24], [[0.0125, -0.0005], [-0.0005, 0.0017]])
    p_bridge = _sample_gauss(rng, int(2200 * (c2_w + dn_w) * 0.5), [0.42, 0.23], [[0.0095, 0.0000], [0.0000, 0.0017]])
    if c1_w > 1:
        p_c2[:,1] += 0.03 * np.sin(21*(p_c2[:,0]-0.47))
        satellite = _sample_gauss(rng, 430, [0.81,0.26], [[0.0008,0],[0,0.00065]])
        p_c2 = np.vstack([p_c2, satellite])
        p_c1[:1100] += [0.045,-0.06]
    return np.vstack([p_c1, p_dn, p_c2, p_bridge])


def _sample_h_chimera(rng):
    """CD45.2 (Y) vs CD45.1 (X) mixed chimera plot."""
    p_dn = _sample_gauss(rng, 16000, [0.34, 0.26], [[0.0028, 0.0001], [0.0001, 0.0050]])
    p_s2 = _sample_gauss(rng, 9200, [0.32, 0.71], [[0.0035, 0.0003], [0.0003, 0.0085]])
    p_s1 = _sample_gauss(rng, 11500, [0.68, 0.26], [[0.0090, 0.0002], [0.0002, 0.0055]])
    p_mid = _sample_gauss(rng, 2200, [0.34, 0.49], [[0.0040, 0.0000], [0.0000, 0.0120]])
    p_bg = _sample_gauss(rng, 3200, [0.45, 0.40], [[0.025, -0.004], [-0.004, 0.028]])
    p_dn[:,0] = 0.30 + (p_dn[:,0]-0.34)*0.56
    p_dn[:,1] = 0.23 + (p_dn[:,1]-0.26)*0.8
    p_s2[:,0] = 0.32 + (p_s2[:,0]-0.32)*0.46
    p_s2[:,1] = 0.76 + (p_s2[:,1]-0.71)*0.61
    p_s1[:,1] = 0.21 + (p_s1[:,1]-0.26)*0.53
    p_s1[:,0] += 0.08
    p_mid[:,0] = rng.uniform(0.02, 0.31, len(p_mid))
    p_mid[:,1] = rng.uniform(0.16, 0.74, len(p_mid))
    left = _sample_gauss(rng, 2100, [0.15, 0.69], [[0.017,0],[0,0.0024]])
    left = left[(left[:,0]>0) & (left[:,0]<0.35)]
    return np.vstack([p_dn, p_s2, p_s1, p_mid, left, p_bg[:1150]])


def _sample_h_mid(rng, gate_w=1.0):
    """MHC2 (Y) vs CD11c (X) with dense blocky outer event cloud."""
    p_main = _sample_gauss(rng, 12000, [0.27, 0.29], [[0.0010, 0.0002], [0.0002, 0.0032]])
    p_horz = _sample_gauss(rng, 8500, [0.54, 0.30], [[0.0120, 0.0005], [0.0005, 0.00085]])
    p_up = _sample_gauss(rng, 5200, [0.44, 0.49], [[0.0140, 0.0045], [0.0045, 0.0110]])
    p_hi = _sample_gauss(rng, int(900 * gate_w), [0.78, 0.65], [[0.0055, 0.0010], [0.0010, 0.0065]])
    vertical = rng.uniform([0.21,0.27],[0.29,0.64],(2100,2))
    cloud = np.vstack([p_main, p_horz, p_up[:1800], p_hi[:125], vertical])
    cloud[:,0] = 0.235 + (cloud[:,0]-0.27)*0.86
    cloud[:,1] = 0.283 + (cloud[:,1]-0.29)*0.88
    return cloud[(cloud[:,1]<0.72) & (cloud[:,0]>0.145)]


def _sample_h_fsc(rng, right_w=1.0):
    """FSC-A (Y) vs CD11b (X) contour plot."""
    p_left = _sample_gauss(rng, 7000, [0.435, 0.202], [[0.0019, 0.0003], [0.0003, 0.00165]])
    p_right = _sample_gauss(rng, int(7200 * right_w), [0.62, 0.212], [[0.0026, -0.0004], [-0.0004, 0.00145]])
    return np.vstack([p_left, p_right])


def _sig_bracket(ax, x1, x2, y, h, label, color="#000000", fs=12.5):
    ax.plot([x1, x1, x2, x2], [y + 0.83*h, y + h, y + h, y], color=color, linewidth=1.0, clip_on=False)
    ax.text(
        0.5 * (x1 + x2),
        y + h + (ax.get_ylim()[1] - ax.get_ylim()[0]) * 0.008,
        label,
        ha="center",
        va="bottom",
        fontsize=fs,
        fontweight="bold",
        color=color,
    )


def _plot_bar_jitter(ax, xs, groups, theme, bar_w=0.62, filled_flags=None, dot_size=30, jitter_seed=1, jitter_w=0.22):
    rng = np.random.default_rng(jitter_seed)
    if filled_flags is None:
        filled_flags = [i % 2 == 0 for i in range(len(groups))]

    for i, (x, vals, is_filled) in enumerate(zip(xs, groups, filled_flags)):
        vals = np.asarray(vals, dtype=float)
        mean = float(vals.mean())
        sem = float(vals.std(ddof=1) / np.sqrt(len(vals))) if len(vals) > 1 else 0.0

        fill_c = theme["bar_fill_1"] if is_filled else theme["bar_fill_2"]
        edge_c = theme["bar_edge_1"] if is_filled else theme["bar_edge_2"]
        alpha_fill = 0.34 if theme["recolor"] else 1.0

        ax.bar(
            x,
            mean,
            width=bar_w,
            color=fill_c,
            alpha=alpha_fill,
            edgecolor=edge_c,
            linewidth=0.95,
            zorder=1,
        )
        ax.errorbar(
            x,
            mean,
            yerr=sem,
            fmt="none",
            ecolor=theme["line"],
            elinewidth=0.95,
            capsize=4.0,
            capthick=0.95,
            zorder=4,
        )
        # Spread points nicely without excessive overlap
        n = len(vals)
        if n <= 4:
            offsets = np.linspace(-jitter_w * 0.65, jitter_w * 0.65, n)
        else:
            order = np.argsort(vals)
            offsets = np.zeros(n)
            for k, idx in enumerate(order):
                offsets[idx] = rng.uniform(-jitter_w, jitter_w)
                if k > 0 and abs(vals[idx] - vals[order[k - 1]]) < 0.08 * (vals.max() - vals.min() + 1e-9):
                    prev_off = offsets[order[k - 1]]
                    if abs(offsets[idx] - prev_off) < 0.11:
                        offsets[idx] = -prev_off * 0.85 if abs(prev_off) > 0.08 else (0.14 if k % 2 == 0 else -0.14)
        face = theme["c1"] if is_filled else ("#FFFFFF" if not theme["recolor"] else theme["c2"])
        edge = theme["c1"] if (is_filled and theme["recolor"]) else theme["edge"]
        ax.scatter(
            x + offsets,
            vals,
            s=dot_size,
            facecolor=face,
            edgecolor=edge,
            linewidths=0.95,
            zorder=5,
        )


def _plot_paired_bar(ax, vals_left, vals_right, theme, bar_w=0.66, dot_size=30):
    xs = [0.0, 1.0]
    vals_left = np.asarray(vals_left, dtype=float)
    vals_right = np.asarray(vals_right, dtype=float)
    for k, (x, vals) in enumerate(zip(xs, (vals_left, vals_right))):
        is_first = k == 0
        fill_c = theme["bar_fill_1"] if is_first else theme["bar_fill_2"]
        edge_c = theme["bar_edge_1"] if is_first else theme["bar_edge_2"]
        ax.bar(
            x,
            float(vals.mean()),
            width=bar_w,
            color=fill_c,
            alpha=0.32 if theme["recolor"] else 1.0,
            edgecolor=edge_c,
            linewidth=0.95,
            zorder=1,
        )
    for yl, yr in zip(vals_left, vals_right):
        ax.plot([0.0, 1.0], [yl, yr], color=theme["pair_line"], linewidth=0.85, zorder=3)
    ax.scatter(
        np.zeros(len(vals_left)),
        vals_left,
        s=dot_size,
        facecolor=theme["c1"],
        edgecolor=theme["c1"] if theme["recolor"] else "#000000",
        linewidths=0.9,
        zorder=4,
    )
    ax.scatter(
        np.ones(len(vals_right)),
        vals_right,
        s=dot_size,
        facecolor="#FFFFFF" if not theme["recolor"] else theme["c2"],
        edgecolor=theme["edge"],
        linewidths=0.95,
        zorder=4,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    theme = _get_theme()
    rng = np.random.default_rng(202612)

    # Reference aspect ratio: 1935 x 2040 => AR = 0.949
    fig = plt.figure(figsize=(11.4, 12.0), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # PANEL A: 2x2 FlowJo contour + outlier plots
    # ------------------------------------------------------------------
    fig.text(0.015, 0.972, "A", fontsize=15, fontweight="bold", ha="left", va="top")
    fig.text(0.145, 0.959, "预筛特征: B- C- D- E-", fontsize=11.0, fontweight="bold", ha="center", va="center")

    # A top-left: 状态 +/- main
    ax_a11 = fig.add_axes([0.058, 0.788, 0.148, 0.150])
    _draw_flow_contour_dots(
        ax_a11, _sample_a_main(rng, 1.0), theme, bins=115, sigma=1.45, n_levels=13, outlier_frac=0.055, dot_size=0.44, seed=11
    )
    _style_flow_ax(ax_a11)
    poly_a1 = Polygon(
        [(0.66, 0.56), (0.76, 0.50), (0.91, 0.60), (0.92, 0.78), (0.80, 0.85), (0.67, 0.76)],
        closed=True, fill=False, edgecolor=theme["gate"], linewidth=0.9, zorder=6,
    )
    ax_a11.add_patch(poly_a1)
    ax_a11.text(0.05, 0.95, "状态 +/-", fontsize=11.0, fontweight="bold", ha="left", va="top", transform=ax_a11.transAxes, zorder=7)
    ax_a11.text(0.79, 0.88, "1.02%", fontsize=9.5, ha="center", va="bottom", color=theme["text"], zorder=7)
    ax_a11.set_xticks([0.08, 0.28, 0.58, 0.82])
    ax_a11.set_xticklabels([r"$-10^4$", "0", r"$10^4$", r"$10^5$"])
    ax_a11.set_yticks([0.08, 0.28, 0.50, 0.72, 0.92])
    ax_a11.set_yticklabels([r"$-10^4$", "0", r"$10^3$", r"$10^4$", r"$10^5$"])
    ax_a11.set_xlabel("通道 X1 信号", fontsize=9.6, labelpad=2.5)
    ax_a11.set_ylabel("通道 Y1 响应", fontsize=9.6, labelpad=2.5)

    # A top-right: 状态 +/- subgates
    ax_a12 = fig.add_axes([0.266, 0.788, 0.148, 0.150])
    _draw_flow_contour_dots(
        ax_a12, _sample_a_sub(rng, c1_w=0.21, c2_w=1.25, dn_w=0.95), theme,
        bins=105, sigma=1.7, n_levels=9, outlier_frac=0.05, show_dots=False, seed=12,
    )
    _style_flow_ax(ax_a12)
    ax_a12.add_patch(Rectangle((0.10, 0.39), 0.35, 0.51, fill=False, edgecolor=theme["gate"], linewidth=0.9, zorder=6))
    ax_a12.add_patch(Rectangle((0.10, 0.03), 0.35, 0.36, fill=False, edgecolor=theme["gate"], linewidth=0.9, zorder=6))
    ax_a12.add_patch(Rectangle((0.45, 0.03), 0.52, 0.36, fill=False, edgecolor=theme["gate_bold"], linewidth=1.15, zorder=6))
    ax_a12.text(0.275, 0.905, "C1", fontsize=9.0, ha="center", va="bottom", transform=ax_a12.transAxes)
    ax_a12.text(0.16, 0.85, "13.5%", fontsize=9.3, ha="left", va="center", color=theme["text"], zorder=7)
    ax_a12.text(0.01, 0.36, "双低", fontsize=8.5, ha="left", va="center", color=theme["text"], zorder=7,
                bbox=dict(boxstyle="square,pad=0.08", fc="#FFFFFF", ec="none", alpha=0.82))
    ax_a12.text(0.12, 0.035, "31.9%", fontsize=9.3, ha="left", va="bottom", color=theme["text"], zorder=7)
    ax_a12.text(0.82, 0.395, "C2", fontsize=10.3, fontweight="bold", ha="center", va="bottom", color=theme["text"], zorder=7)
    ax_a12.text(0.93, 0.035, "51.4%", fontsize=9.6, fontweight="bold", ha="right", va="bottom", color=theme["text"], zorder=7)
    ax_a12.set_xticks([0.08, 0.25, 0.48, 0.72, 0.94])
    ax_a12.set_xticklabels([r"$-10^3$", "0", r"$10^3$", r"$10^4$", r"$10^5$"])
    ax_a12.set_yticks([0.06, 0.24, 0.48, 0.72, 0.94])
    ax_a12.set_yticklabels([r"$-10^3$", "0", r"$10^3$", r"$10^4$", r"$10^5$"])
    ax_a12.set_xlabel("通道 X2 特征", fontsize=9.6, labelpad=2.5)
    ax_a12.set_ylabel("通道 Y2 特征", fontsize=9.6, labelpad=2.5)

    # A bottom-left: 状态 -/- main
    ax_a21 = fig.add_axes([0.058, 0.583, 0.148, 0.150])
    _draw_flow_contour_dots(
        ax_a21, _sample_a_main(rng, 0.72), theme, bins=115, sigma=1.45, n_levels=13, outlier_frac=0.14, dot_size=0.44, max_dots=9000, seed=21
    )
    _style_flow_ax(ax_a21)
    poly_a2 = Polygon(
        [(0.66, 0.56), (0.76, 0.50), (0.91, 0.60), (0.92, 0.78), (0.80, 0.85), (0.67, 0.76)],
        closed=True, fill=False, edgecolor=theme["gate"], linewidth=0.9, zorder=6,
    )
    ax_a21.add_patch(poly_a2)
    ax_a21.text(0.05, 0.95, "状态 -/-", fontsize=11.0, fontweight="bold", ha="left", va="top", transform=ax_a21.transAxes, zorder=7)
    ax_a21.text(0.79, 0.88, "0.7%", fontsize=9.5, ha="center", va="bottom", color=theme["text"], zorder=7)
    ax_a21.set_xticks([0.08, 0.28, 0.58, 0.82])
    ax_a21.set_xticklabels([r"$-10^4$", "0", r"$10^4$", r"$10^5$"])
    ax_a21.set_yticks([0.08, 0.28, 0.50, 0.72, 0.92])
    ax_a21.set_yticklabels([r"$-10^4$", "0", r"$10^3$", r"$10^4$", r"$10^5$"])
    ax_a21.set_xlabel("通道 X1 信号", fontsize=9.6, labelpad=2.5)
    ax_a21.set_ylabel("通道 Y1 响应", fontsize=9.6, labelpad=2.5)

    # A bottom-right: 状态 -/- subgates
    ax_a22 = fig.add_axes([0.266, 0.583, 0.148, 0.150])
    _draw_flow_contour_dots(
        ax_a22, _sample_a_sub(rng, c1_w=1.25, c2_w=0.95, dn_w=1.0), theme,
        bins=105, sigma=1.7, n_levels=9, outlier_frac=0.05, show_dots=False, seed=22,
    )
    _style_flow_ax(ax_a22)
    ax_a22.add_patch(Rectangle((0.10, 0.39), 0.35, 0.51, fill=False, edgecolor=theme["gate"], linewidth=0.9, zorder=6))
    ax_a22.add_patch(Rectangle((0.10, 0.03), 0.35, 0.36, fill=False, edgecolor=theme["gate"], linewidth=0.9, zorder=6))
    ax_a22.add_patch(Rectangle((0.45, 0.03), 0.52, 0.36, fill=False, edgecolor=theme["gate_bold"], linewidth=1.15, zorder=6))
    ax_a22.text(0.275, 0.905, "C1", fontsize=9.0, ha="center", va="bottom", transform=ax_a22.transAxes)
    ax_a22.text(0.16, 0.405, "27.7%", fontsize=9.3, ha="left", va="bottom", color=theme["text"], zorder=7)
    ax_a22.text(0.01, 0.36, "双低", fontsize=8.5, ha="left", va="center", color=theme["text"], zorder=7,
                bbox=dict(boxstyle="square,pad=0.08", fc="#FFFFFF", ec="none", alpha=0.82))
    ax_a22.text(0.12, 0.035, "32.3%", fontsize=9.3, ha="left", va="bottom", color=theme["text"], zorder=7)
    ax_a22.text(0.82, 0.395, "C2", fontsize=10.3, fontweight="bold", ha="center", va="bottom", color=theme["text"], zorder=7)
    ax_a22.text(0.93, 0.035, "36.1%", fontsize=9.6, fontweight="bold", ha="right", va="bottom", color=theme["text"], zorder=7)
    ax_a22.set_xticks([0.08, 0.25, 0.48, 0.72, 0.94])
    ax_a22.set_xticklabels([r"$-10^3$", "0", r"$10^3$", r"$10^4$", r"$10^5$"])
    ax_a22.set_yticks([0.06, 0.24, 0.48, 0.72, 0.94])
    ax_a22.set_yticklabels([r"$-10^3$", "0", r"$10^3$", r"$10^4$", r"$10^5$"])
    ax_a22.set_xlabel("通道 X2 特征", fontsize=9.6, labelpad=2.5)
    ax_a22.set_ylabel("通道 Y2 特征", fontsize=9.6, labelpad=2.5)

    # ------------------------------------------------------------------
    # PANEL B: C2 counts
    # ------------------------------------------------------------------
    fig.text(0.440, 0.972, "B", fontsize=15, fontweight="bold", ha="left", va="top")
    ax_b = fig.add_axes([0.488, 0.795, 0.108, 0.133])
    b_pm = [155, 190, 210, 225, 248, 285, 315, 330, 342, 355, 378, 392, 520, 615]
    b_mm = [58, 108, 128, 145, 156, 178, 185, 198, 212, 228, 240, 290, 318, 378]
    _plot_bar_jitter(ax_b, [0.0, 1.0], [b_pm, b_mm], theme, bar_w=0.68, dot_size=30, jitter_seed=101, jitter_w=0.23)
    _style_bar_ax(ax_b)
    ax_b.set_title("簇群 C2", fontsize=12, fontweight="bold", pad=12)
    ax_b.set_ylabel("簇群 C2 计数 / 单元", fontsize=10, labelpad=3)
    ax_b.set_xticks([0.0, 1.0])
    ax_b.set_xticklabels(["状态 +/-", "状态 -/-"], fontsize=7.9)
    ax_b.set_yticks([0, 200, 400, 600, 800])
    ax_b.set_yticklabels(["0", r"$2\times10^2$", r"$4\times10^2$", r"$6\times10^2$", r"$8\times10^2$"])
    ax_b.set_xlim(-0.55, 1.55)
    ax_b.set_ylim(0, 820)
    _sig_bracket(ax_b, 0.0, 1.0, 415, 315, "*", color=theme["sig"], fs=13)

    # ------------------------------------------------------------------
    # PANEL C: C1 counts
    # ------------------------------------------------------------------
    fig.text(0.625, 0.972, "C", fontsize=15, fontweight="bold", ha="left", va="top")
    ax_c = fig.add_axes([0.676, 0.795, 0.108, 0.133])
    c_pm = [10, 16, 22, 34, 48, 62, 74, 86, 108, 114, 116, 122, 212, 248]
    c_mm = [8, 22, 28, 34, 48, 62, 68, 72, 92, 110, 134, 152, 185]
    _plot_bar_jitter(ax_c, [0.0, 1.0], [c_pm, c_mm], theme, bar_w=0.68, dot_size=30, jitter_seed=102, jitter_w=0.23)
    _style_bar_ax(ax_c)
    ax_c.set_title("簇群 C1", fontsize=12, fontweight="bold", pad=12)
    ax_c.set_ylabel("簇群 C1 计数 / 单元", fontsize=10, labelpad=3)
    ax_c.set_xticks([0.0, 1.0])
    ax_c.set_xticklabels(["状态 +/-", "状态 -/-"], fontsize=7.9)
    ax_c.set_yticks([0, 100, 200, 300])
    ax_c.set_yticklabels(["0", r"$1\times10^2$", r"$2\times10^2$", r"$3\times10^2$"])
    ax_c.set_xlim(-0.55, 1.55)
    ax_c.set_ylim(0, 305)

    # ------------------------------------------------------------------
    # PANEL D: DN counts
    # ------------------------------------------------------------------
    fig.text(0.810, 0.972, "D", fontsize=15, fontweight="bold", ha="left", va="top")
    ax_d = fig.add_axes([0.862, 0.795, 0.108, 0.133])
    d_pm = [52, 68, 78, 86, 135, 158, 178, 198, 218, 245, 315, 455, 495, 558, 628]
    d_mm = [34, 48, 62, 74, 88, 96, 108, 118, 132, 162, 195, 224, 322, 565]
    _plot_bar_jitter(ax_d, [0.0, 1.0], [d_pm, d_mm], theme, bar_w=0.68, dot_size=30, jitter_seed=103, jitter_w=0.23)
    _style_bar_ax(ax_d)
    ax_d.set_title("双低区", fontsize=12, fontweight="bold", pad=12)
    ax_d.set_ylabel("双低区 计数 / 单元", fontsize=10, labelpad=3)
    ax_d.set_xticks([0.0, 1.0])
    ax_d.set_xticklabels(["状态 +/-", "状态 -/-"], fontsize=7.9)
    ax_d.set_yticks([0, 200, 400, 600, 800])
    ax_d.set_yticklabels(["0", r"$2\times10^2$", r"$4\times10^2$", r"$6\times10^2$", r"$8\times10^2$"])
    ax_d.set_xlim(-0.55, 1.55)
    ax_d.set_ylim(0, 815)

    # ------------------------------------------------------------------
    # PANEL E: Subgroups D1 and M1
    # ------------------------------------------------------------------
    fig.text(0.440, 0.753, "E", fontsize=15, fontweight="bold", ha="left", va="top")
    ax_e = fig.add_axes([0.536, 0.568, 0.188, 0.120])
    e_d1_pm = [110, 145, 240, 420, 680, 1610, 1715]
    e_d1_mm = [75, 140, 210, 480, 740, 880, 1455]
    e_m1_pm = [65, 95, 130, 145, 170, 235, 385, 455]
    e_m1_mm = [60, 88, 125, 165, 195, 265, 390, 425]
    _plot_bar_jitter(
        ax_e,
        [0.0, 0.92, 2.0, 2.92],
        [e_d1_pm, e_d1_mm, e_m1_pm, e_m1_mm],
        theme,
        bar_w=0.64,
        dot_size=30,
        jitter_seed=104,
        jitter_w=0.20,
    )
    _style_bar_ax(ax_e)
    ax_e.set_title("子群 D1 与 M1", fontsize=12, fontweight="bold", pad=12)
    ax_e.set_ylabel("子群 D1 与 M1\n计数 / 单元", fontsize=10, labelpad=4)
    ax_e.set_xticks([0.0, 0.92, 2.0, 2.92])
    ax_e.set_xticklabels(["+/-", "-/-", "+/-", "-/-"], fontsize=9.0)
    ax_e.set_yticks([0, 500, 1000, 1500, 2000])
    ax_e.set_yticklabels(["0", r"$5\times10^2$", r"$1\times10^3$", r"$1.5\times10^3$", r"$2\times10^3$"])
    ax_e.set_xlim(-0.55, 3.47)
    ax_e.set_ylim(0, 2050)
    # Row prefix label and group underlines
    ax_e.text(-0.55, -240, "状态:", fontsize=8.2, ha="right", va="center", color=theme["text"])
    ax_e.plot([-0.28, 1.20], [-420, -420], color="#222222", linewidth=0.9, clip_on=False)
    ax_e.plot([1.72, 3.20], [-420, -420], color="#222222", linewidth=0.9, clip_on=False)
    ax_e.text(0.46, -540, "子群 D1", fontsize=9.5, ha="center", va="top", color=theme["text"])
    ax_e.text(2.46, -540, "子群 M1", fontsize=9.5, ha="center", va="top", color=theme["text"])

    # ------------------------------------------------------------------
    # PANEL F: Paired bar WT / 状态 +/-
    # ------------------------------------------------------------------
    fig.text(0.790, 0.753, "F", fontsize=15, fontweight="bold", ha="left", va="top")
    ax_f = fig.add_axes([0.858, 0.565, 0.099, 0.135])
    f_wt = [0.068, 0.092, 0.102, 0.125, 0.145, 0.200]
    f_pm = [0.088, 0.120, 0.118, 0.118, 0.238, 0.168]
    _plot_paired_bar(ax_f, f_wt, f_pm, theme, bar_w=0.68, dot_size=30)
    _style_bar_ax(ax_f)
    ax_f.set_title("基准 / 状态 +/-", fontsize=10.3, fontweight="bold", pad=12)
    ax_f.set_ylabel("簇群 C2 (占比 %)", fontsize=10, labelpad=3)
    ax_f.set_xticks([0.0, 1.0])
    ax_f.set_xticklabels(["基准 S1", "状态 +/-"], fontsize=7.9)
    ax_f.set_yticks([0.0, 0.1, 0.2, 0.3])
    ax_f.set_yticklabels(["0", "0.1", "0.2", "0.3"])
    ax_f.set_xlim(-0.55, 1.55)
    ax_f.set_ylim(0.0, 0.305)

    # ------------------------------------------------------------------
    # PANEL G: Paired bar WT / 状态 -/-
    # ------------------------------------------------------------------
    fig.text(0.015, 0.512, "G", fontsize=15, fontweight="bold", ha="left", va="top")
    ax_g = fig.add_axes([0.096, 0.322, 0.102, 0.133])
    g_wt = [0.130, 0.138, 0.140, 0.148, 0.168]
    g_mm = [0.056, 0.098, 0.078, 0.118, 0.092]
    _plot_paired_bar(ax_g, g_wt, g_mm, theme, bar_w=0.68, dot_size=30)
    _style_bar_ax(ax_g)
    ax_g.set_title("基准 / 状态 -/-", fontsize=10.3, fontweight="bold", pad=18)
    ax_g.set_ylabel("簇群 C2 (占比 %)", fontsize=10, labelpad=3)
    ax_g.set_xticks([0.0, 1.0])
    ax_g.set_xticklabels(["基准 S1", "状态 -/-"], fontsize=7.9)
    ax_g.set_yticks([0.0, 0.05, 0.10, 0.15, 0.20])
    ax_g.set_yticklabels(["0", "0.05", "0.1", "0.15", "0.2"])
    ax_g.set_xlim(-0.55, 1.55)
    ax_g.set_ylim(0.0, 0.215)
    _sig_bracket(ax_g, 0.0, 1.0, 0.130, 0.056, "**", color=theme["sig"], fs=12.5)

    # ------------------------------------------------------------------
    # PANEL H: Mixed chimera + 2x2 flow plots
    # ------------------------------------------------------------------
    fig.text(0.262, 0.512, "H", fontsize=15, fontweight="bold", ha="left", va="top")

    # H-left: CD45.2 vs CD45.1
    ax_h1 = fig.add_axes([0.340, 0.316, 0.152, 0.145])
    _draw_flow_contour_dots(
        ax_h1, _sample_h_chimera(rng), theme, bins=115, sigma=1.55, n_levels=13, outlier_frac=0.09, dot_size=0.53, max_dots=6200, seed=31
    )
    _style_flow_ax(ax_h1)
    ax_h1.add_patch(Rectangle((0.11, 0.58), 0.29, 0.33, fill=False, edgecolor=theme["gate"], linewidth=0.85, zorder=6))
    ax_h1.add_patch(Rectangle((0.40, 0.09), 0.42, 0.49, fill=False, edgecolor=theme["gate"], linewidth=0.85, zorder=6))
    ax_h1.text(0.51, 0.80, "状态 -/-", fontsize=9.5, ha="left", va="bottom", color=theme["text"], zorder=7,
               bbox=dict(boxstyle="square,pad=0.08", fc="#FFFFFF", ec="none", alpha=0.82))
    ax_h1.text(0.51, 0.69, "25%", fontsize=9.5, ha="left", va="bottom", color=theme["text"], zorder=7,
               bbox=dict(boxstyle="square,pad=0.08", fc="#FFFFFF", ec="none", alpha=0.82))
    ax_h1.text(0.58, 0.56, "状态 +/+", fontsize=9.5, ha="left", va="top", color=theme["text"], zorder=7,
               bbox=dict(boxstyle="square,pad=0.08", fc="#FFFFFF", ec="none", alpha=0.82))
    ax_h1.text(0.64, 0.46, "31.2%", fontsize=9.5, ha="left", va="top", color=theme["text"], zorder=7,
               bbox=dict(boxstyle="square,pad=0.08", fc="#FFFFFF", ec="none", alpha=0.82))
    ax_h1.set_title("混合工况样本\n通道 B- 通道 C-", fontsize=11.0, fontweight="bold", pad=6)
    ax_h1.set_xticks([0.08, 0.25, 0.46, 0.68, 0.90])
    ax_h1.set_xticklabels([r"$-10^3$", "0", r"$10^3$", r"$10^4$", r"$10^5$"])
    ax_h1.set_yticks([0.08, 0.25, 0.46, 0.68, 0.90])
    ax_h1.set_yticklabels([r"$-10^3$", "0", r"$10^3$", r"$10^4$", r"$10^5$"])
    ax_h1.set_xlabel("通道 S1 强度", fontsize=9.6, labelpad=2.5)
    ax_h1.set_ylabel("通道 S2 强度", fontsize=9.6, labelpad=2.5)

    # Top row header for H right 2x2
    fig.text(0.772, 0.490, "状态 +/+ (基准, 通道 S1)", fontsize=11.4, fontweight="bold", ha="center", va="center")

    # H top-middle
    ax_h21 = fig.add_axes([0.588, 0.322, 0.146, 0.145])
    _draw_flow_contour_dots(
        ax_h21, _sample_h_mid(rng, 1.0), theme, bins=100, sigma=1.55, n_levels=12,
        outlier_frac=0.13, dot_size=2.6, dot_marker="s", max_dots=1150, seed=32,
    )
    _style_flow_ax(ax_h21)
    ax_h21.add_patch(Ellipse((0.80, 0.64), 0.24, 0.30, fill=False, edgecolor=theme["gate"], linewidth=0.95, zorder=6))
    ax_h21.text(0.77, 0.81, "0.2%", fontsize=9.3, ha="center", va="bottom", color=theme["text"], zorder=7)
    ax_h21.set_xticks([0.08, 0.25, 0.46, 0.68, 0.90])
    ax_h21.set_xticklabels([r"$-10^3$", "0", r"$10^3$", r"$10^4$", r"$10^5$"])
    ax_h21.set_yticks([0.08, 0.25, 0.46, 0.68, 0.90])
    ax_h21.set_yticklabels([r"$-10^3$", "0", r"$10^3$", r"$10^4$", r"$10^5$"])
    ax_h21.set_xlabel("通道 X1 信号", fontsize=9.4, labelpad=2.2)
    ax_h21.set_ylabel("通道 Y1 响应", fontsize=9.4, labelpad=2.2)

    # H top-right: FSC-A vs CD11b
    ax_h31 = fig.add_axes([0.814, 0.322, 0.146, 0.145])
    _draw_flow_contour_dots(
        ax_h31, _sample_h_fsc(rng, 1.05), theme, bins=100, sigma=2.1, n_levels=14,
        outlier_frac=0.05, show_dots=False, soft_contour=True, seed=33,
    )
    _style_flow_ax(ax_h31)
    ax_h31.add_patch(Rectangle((0.52, 0.01), 0.40, 0.36, fill=False, edgecolor=theme["gate_bold"], linewidth=0.85, zorder=6))
    ax_h31.text(0.72, 0.505, "C2", fontsize=10.3, fontweight="bold", ha="center", va="bottom", color=theme["text"], zorder=7)
    ax_h31.text(0.72, 0.38, "51%", fontsize=9.6, ha="center", va="bottom", color=theme["text"], zorder=7)
    ax_h31.set_xticks([0.08, 0.25, 0.46, 0.68, 0.90])
    ax_h31.set_xticklabels([r"$-10^4$", "0", r"$10^3$", r"$10^4$", r"$10^5$"])
    ax_h31.set_yticks([0.02, 0.21, 0.40, 0.59, 0.78, 0.97])
    ax_h31.set_yticklabels(["0", "50K", "100K", "150K", "200K", "250K"])
    ax_h31.set_xlabel("通道 X2 特征", fontsize=9.4, labelpad=2.2)
    ax_h31.set_ylabel("前向幅值 A", fontsize=9.4, labelpad=2.2)

    # Bottom row header for H right 2x2
    fig.text(0.772, 0.288, "状态 -/- (通道 S2)", fontsize=11.4, fontweight="bold", ha="center", va="center")

    # H bottom-middle
    ax_h22 = fig.add_axes([0.588, 0.124, 0.146, 0.145])
    _draw_flow_contour_dots(
        ax_h22, _sample_h_mid(rng, 0.92), theme, bins=100, sigma=1.55, n_levels=12,
        outlier_frac=0.13, dot_size=2.6, dot_marker="s", max_dots=1150, seed=42,
    )
    _style_flow_ax(ax_h22)
    ax_h22.add_patch(Ellipse((0.80, 0.64), 0.24, 0.30, fill=False, edgecolor=theme["gate"], linewidth=0.95, zorder=6))
    ax_h22.text(0.77, 0.81, "0.19%", fontsize=9.3, ha="center", va="bottom", color=theme["text"], zorder=7)
    ax_h22.set_xticks([0.08, 0.25, 0.46, 0.68, 0.90])
    ax_h22.set_xticklabels([r"$-10^3$", "0", r"$10^3$", r"$10^4$", r"$10^5$"])
    ax_h22.set_yticks([0.08, 0.25, 0.46, 0.68, 0.90])
    ax_h22.set_yticklabels([r"$-10^3$", "0", r"$10^3$", r"$10^4$", r"$10^5$"])
    ax_h22.set_xlabel("通道 X1 信号", fontsize=9.4, labelpad=2.2)
    ax_h22.set_ylabel("通道 Y1 响应", fontsize=9.4, labelpad=2.2)

    # H bottom-right: FSC-A vs CD11b
    ax_h32 = fig.add_axes([0.814, 0.124, 0.146, 0.145])
    _draw_flow_contour_dots(
        ax_h32, _sample_h_fsc(rng, 0.45), theme, bins=100, sigma=2.1, n_levels=14,
        outlier_frac=0.05, show_dots=False, soft_contour=True, seed=43,
    )
    _style_flow_ax(ax_h32)
    ax_h32.add_patch(Rectangle((0.52, 0.01), 0.40, 0.36, fill=False, edgecolor=theme["gate_bold"], linewidth=0.85, zorder=6))
    ax_h32.text(0.72, 0.505, "C2", fontsize=10.3, fontweight="bold", ha="center", va="bottom", color=theme["text"], zorder=7)
    ax_h32.text(0.72, 0.38, "25.6%", fontsize=9.6, ha="center", va="bottom", color=theme["text"], zorder=7)
    ax_h32.set_xticks([0.08, 0.25, 0.46, 0.68, 0.90])
    ax_h32.set_xticklabels([r"$-10^4$", "0", r"$10^3$", r"$10^4$", r"$10^5$"])
    ax_h32.set_yticks([0.02, 0.21, 0.40, 0.59, 0.78, 0.97])
    ax_h32.set_yticklabels(["0", "50K", "100K", "150K", "200K", "250K"])
    ax_h32.set_xlabel("通道 X2 特征", fontsize=9.4, labelpad=2.2)
    ax_h32.set_ylabel("前向幅值 A", fontsize=9.4, labelpad=2.2)

    # ------------------------------------------------------------------
    # PANEL I: Migration response to Stimulus A
    # ------------------------------------------------------------------
    fig.text(0.015, 0.240, "I", fontsize=15, fontweight="bold", ha="left", va="top")
    fig.text(0.171, 0.236, "簇群 C2 迁移响应", fontsize=11.0, fontweight="bold", ha="center", va="top")
    ax_i = fig.add_axes([0.096, 0.044, 0.151, 0.114])
    i_hi_pp = [1.55, 1.62, 2.28]
    i_hi_mm = [0.62, 0.98, 1.24]
    i_lo_pp = [1.02, 1.28, 1.32]
    i_lo_mm = [1.00, 1.07, 1.12]
    _plot_bar_jitter(
        ax_i,
        [0.0, 0.85, 1.95, 2.80],
        [i_hi_pp, i_hi_mm, i_lo_pp, i_lo_mm],
        theme,
        bar_w=0.62,
        dot_size=30,
        jitter_seed=105,
        jitter_w=0.18,
    )
    _style_bar_ax(ax_i)
    ax_i.set_ylabel("相对基线倍增比", fontsize=9.6, labelpad=3)
    ax_i.set_xticks([0.425, 2.375])
    ax_i.set_xticklabels(["激励 A\n(100 单位)", "激励 A\n(10 单位)"], fontsize=8.5)
    ax_i.set_yticks([0.0, 0.5, 1.0, 1.5, 2.0])
    ax_i.set_yticklabels(["0", "0.5", "1.0", "1.5", "2.0"])
    ax_i.set_xlim(-0.55, 3.35)
    ax_i.set_ylim(0.0, 2.38)
    _sig_bracket(ax_i, 0.0, 0.85, 2.15, 0.25, "*", color=theme["sig"], fs=12.0)

    # Compact legend placed cleanly between title and axes
    h_pp = plt.Line2D([], [], marker="o", linestyle="none", markersize=5.2,
                      markerfacecolor=theme["c1"], markeredgecolor=theme["c1"] if theme["recolor"] else "#000000",
                      markeredgewidth=0.9, label="状态 +/+")
    h_mm = plt.Line2D([], [], marker="o", linestyle="none", markersize=5.2,
                      markerfacecolor="#FFFFFF" if not theme["recolor"] else theme["c2"], markeredgecolor=theme["edge"],
                      markeredgewidth=0.9, label="状态 -/-")
    fig.legend(handles=[h_pp, h_mm], loc="center", bbox_to_anchor=(0.171, 0.193),
               ncol=1, frameon=False, fontsize=9.5, handletextpad=0.25, columnspacing=0.9)

    # ------------------------------------------------------------------
    # PANEL J: Migration response to Stimulus B
    # ------------------------------------------------------------------
    fig.text(0.269, 0.240, "J", fontsize=15, fontweight="bold", ha="left", va="top")
    fig.text(0.397, 0.236, "簇群 C2 迁移响应", fontsize=11.0, fontweight="bold", ha="center", va="top")
    ax_j = fig.add_axes([0.347, 0.044, 0.100, 0.114])
    j_pp = [1.65, 6.20, 6.50]
    j_mm = [1.20, 2.95, 6.20]
    _plot_bar_jitter(ax_j, [0.0, 1.0], [j_pp, j_mm], theme, bar_w=0.68, dot_size=30, jitter_seed=106, jitter_w=0.20)
    _style_bar_ax(ax_j)
    ax_j.set_ylabel("相对基线倍增比", fontsize=9.6, labelpad=3)
    ax_j.set_xticks([0.5])
    ax_j.set_xticklabels(["激励 B"], fontsize=9.0)
    ax_j.set_yticks([0, 2, 4, 6, 8, 10])
    ax_j.set_yticklabels(["0", "2", "4", "6", "8", "10"])
    ax_j.set_xlim(-0.55, 1.55)
    ax_j.set_ylim(0.0, 10.2)

    fig.legend(handles=[h_pp, h_mm], loc="center", bbox_to_anchor=(0.397, 0.193),
               ncol=1, frameon=False, fontsize=9.5, handletextpad=0.25, columnspacing=0.9)

    for y in (0.478, 0.279):
        fig.add_artist(plt.Line2D([0.58, 0.96], [y, y], transform=fig.transFigure, lw=0.6, color=theme["line"]))
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
