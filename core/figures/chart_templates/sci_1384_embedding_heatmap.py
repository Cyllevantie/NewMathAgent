import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Circle, Polygon, Rectangle
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.cm import ScalarMappable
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


def _is_recolored():
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )


def _get_colors():
    if _is_recolored():
        pal = get_palette("auto")
        # Ensure enough distinct colors
        while len(pal) < 6:
            pal = list(pal) + list(pal)
        return {
            "ctrl_dot": pal[2],
            "ctrl_umap": pal[2],
            "stim_dot": pal[1],
            "stim_umap": pal[1],
            "dom_a": pal[3],
            "dom_b": pal[0],
            "dom_c": pal[4],
            "dom_b_text": pal[0],
            "dom_c_text": pal[4],
            "dom_a_text": pal[3],
            "line_ctrl": pal[2],
            "line_stim": pal[1],
            "ctrl_light": "#D8D8D8",
        }
    return {
        "ctrl_dot": "#D3D3D3",
        "ctrl_umap": "#303030",
        "stim_dot": "#E12725",
        "stim_umap": "#D12622",
        "dom_a": "#29A344",
        "dom_b": "#4A7EBB",
        "dom_c": "#F2AA4C",
        "dom_b_text": "#1D2FA0",
        "dom_c_text": "#EA9326",
        "dom_a_text": "#1E9B3B",
        "line_ctrl": "#CCCCCC",
        "line_stim": "#E12725",
        "ctrl_light": "#B0B0B0",
    }


def _get_expr_cmap():
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        return plt.get_cmap(cmap_name)
    if _is_recolored():
        pal = get_palette("auto")
        return LinearSegmentedColormap.from_list("recol_expr", [pal[0], pal[3], pal[1]])
    return LinearSegmentedColormap.from_list(
        "cell_expr",
        ["#24469F", "#3888C2", "#5DC386", "#C8DE57", "#F8BE3D", "#EE6D25", "#DC2624"],
    )


def _get_flow_cmap():
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        base = plt.get_cmap(cmap_name)
        cols = [base(x) for x in np.linspace(0.05, 0.98, 7)]
        cols[0] = (1.0, 1.0, 1.0, 0.0)
        return LinearSegmentedColormap.from_list("recol_flow", cols)
    if _is_recolored():
        pal = get_palette("auto")
        return LinearSegmentedColormap.from_list(
            "recol_flow_p", [(1, 1, 1, 0), pal[0], pal[3], pal[4], pal[1]]
        )
    return LinearSegmentedColormap.from_list(
        "flow_pseudo",
        [
            (1.0, 1.0, 1.0, 0.0),
            (0.32, 0.43, 0.80, 0.72),
            (0.30, 0.62, 0.78, 0.88),
            (0.45, 0.78, 0.56, 0.94),
            (0.86, 0.88, 0.28, 0.98),
            (0.96, 0.72, 0.16, 1.0),
            (0.88, 0.28, 0.18, 1.0),
        ],
    )


def _gen_umap_data(rng):
    # Blue cluster (域B): tight crisp vertical peanut/bean on left side
    n_b1 = 2700  # upper lobe
    n_b2 = 2400  # lower lobe
    n_b3 = 1100  # bridge
    b1 = rng.multivariate_normal([-5.4, 3.2], [[1.65, 0.55], [0.55, 2.55]], n_b1)
    b2 = rng.multivariate_normal([-4.9, -4.3], [[1.35, 0.42], [0.42, 2.40]], n_b2)
    b3 = rng.multivariate_normal([-5.2, -0.5], [[1.05, 0.12], [0.12, 1.25]], n_b3)
    # Trim outlier crescent to form clean upper-left notch & crisp edges
    b1 = b1[(b1[:, 0] > -8.6) & (b1[:, 1] < 7.8)]
    b2 = b2[(b2[:, 0] > -8.1) & (b2[:, 1] > -8.6)]
    # Dense upper-right lobe inside B (classic Ctrl-rich core)
    b_core = rng.multivariate_normal([-3.4, 5.1], [[0.72, -0.22], [-0.22, 1.15]], 1400)
    b_tip = rng.multivariate_normal([-1.8, 7.1], [[0.22, 0.16], [0.16, 0.30]], 260)
    pts_b = np.vstack([b1, b2, b3, b_core, b_tip])

    # Orange cluster (域C): tucked tightly beside middle-right of B
    c1 = rng.multivariate_normal([-2.9, 1.9], [[0.55, 0.28], [0.28, 1.25]], 1350)
    c2 = rng.multivariate_normal([-3.6, -1.6], [[0.65, 0.22], [0.22, 1.15]], 650)
    c3 = rng.multivariate_normal([-5.4, -4.0], [[0.85, 0.15], [0.15, 1.10]], 360)
    pts_c = np.vstack([c1, c2, c3])

    # Green cluster (域A): compact island on right with a subtle vertical hook
    a1 = rng.multivariate_normal([5.1, -1.4], [[0.68, 0.08], [0.08, 1.45]], 1900)
    a2 = rng.multivariate_normal([4.5, -2.5], [[0.28, -0.04], [-0.04, 0.52]], 450)
    a3 = rng.multivariate_normal([5.9, -1.0], [[0.18, 0.06], [0.06, 0.45]], 350)
    a_hook = rng.multivariate_normal([1.6, 6.9], [[0.09, -0.02], [-0.02, 0.15]], 75)
    pts_a = np.vstack([a1, a2, a3, a_hook])

    pts = np.vstack([pts_b, pts_c, pts_a])
    labels = np.array(
        [0] * len(pts_b) + [1] * len(pts_c) + [2] * len(pts_a)
    )  # 0=B(blue), 1=C(orange), 2=A(green)

    # Condition assignment probability (0=Ctrl, 1=Stim)
    x, y = pts[:, 0], pts[:, 1]
    p_ctrl = np.full(len(pts), 0.35)
    # B upper core strongly Ctrl
    p_ctrl += 0.55 * np.exp(-((x + 3.6) ** 2 / 6.0 + (y - 5.0) ** 2 / 7.5))
    # B lower-left strongly Stim
    p_ctrl -= 0.28 * np.exp(-((x + 5.0) ** 2 / 8.0 + (y + 4.3) ** 2 / 10.0))
    # A upper portion mixed Ctrl/Stim, lower-right more Stim
    p_ctrl[labels == 2] = 0.42 + 0.35 * np.exp(-((x[labels == 2] - 5.6) ** 2 / 1.5 + (y[labels == 2] + 0.8) ** 2 / 2.2))
    # C mostly Stim
    p_ctrl[labels == 1] = 0.22 + 0.15 * (y[labels == 1] > 1.5)
    p_ctrl = np.clip(p_ctrl, 0.04, 0.96)
    is_ctrl = rng.random(len(pts)) < p_ctrl

    # Continuous markers matching reference Panel C spatial patterns
    # M1 (CD25): high in B upper, medium-high in C, medium-low in A
    m1 = (
        0.78
        + 0.22 * np.exp(-((x + 4.0) ** 2 / 12.0 + (y - 3.5) ** 2 / 18.0))
        - 0.32 * (labels == 2)
        - 0.22 * np.exp(-((x + 5.5) ** 2 / 6.0 + (y + 5.0) ** 2 / 9.0))
        + rng.normal(0, 0.08, len(pts))
    )
    m1 = np.clip(m1, 0.05, 0.99)

    # M2 (Sca-1): high in B upper-middle, low in B bottom, high-medium in A
    m2 = (
        0.25
        + 0.65 * (1.0 / (1.0 + np.exp(-(y + 1.8) * 0.65)))
        - 0.22 * np.exp(-((x + 3.0) ** 2 / 3.0 + (y - 3.8) ** 2 / 5.0))
        + 0.18 * (labels == 2) * (1.0 / (1.0 + np.exp(-(y + 1.5) * 0.9)))
        + rng.normal(0, 0.07, len(pts))
    )
    m2 = np.clip(m2, 0.02, 0.98)

    # M3 (a4b7): low in B upper, high in B lower & C, medium in A
    m3 = (
        0.35
        + 0.55 * (1.0 / (1.0 + np.exp((y - 0.8) * 0.6)))
        + 0.12 * (labels == 1)
        - 0.10 * (labels == 2)
        + rng.normal(0, 0.08, len(pts))
    )
    m3 = np.clip(m3, 0.02, 0.98)

    return pts, labels, is_ctrl, (m1, m2, m3)


def _style_clean_ax(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.9)
    ax.spines["bottom"].set_linewidth(0.9)
    ax.tick_params(axis="both", width=0.9, length=3.2, labelsize=7.5, pad=2.5)


def _sig_bracket(ax, x1, x2, y, label, h=0.0, fontsize=8.0, lw=0.85, dy_text=0.015):
    yr = ax.get_ylim()[1] - ax.get_ylim()[0]
    if h > 0:
        ax.plot([x1, x1, x2, x2], [y, y + h * yr, y + h * yr, y], color="#111111", lw=lw, clip_on=False)
        yt = y + h * yr + dy_text * yr
    else:
        ax.plot([x1, x2], [y, y], color="#111111", lw=lw, clip_on=False)
        yt = y + dy_text * yr
    if label == "ns":
        ax.text(
            0.5 * (x1 + x2),
            yt,
            label,
            ha="center",
            va="bottom",
            fontsize=fontsize - 0.8,
            color="#222222",
        )
    else:
        ax.text(
            0.5 * (x1 + x2),
            yt - 0.008 * yr,
            label,
            ha="center",
            va="bottom",
            fontsize=fontsize + 1.2,
            fontweight="bold",
            color="#111111",
        )


def _plot_dot_group(ax, xs, ys_ctrl, ys_stim, colors, size=24, line_w=0.45):
    for i, x in enumerate(xs):
        yc = np.asarray(ys_ctrl[i])
        ys = np.asarray(ys_stim[i])
        xc_j = np.full_like(yc, x - 0.16) + np.linspace(-0.07, 0.07, len(yc))
        xs_j = np.full_like(ys, x + 0.16) + np.linspace(-0.07, 0.07, len(ys))
        # Slight alternating offset to look natural like prism plots
        if len(yc) >= 4:
            xc_j = x - 0.18 + np.array([(-1) ** k * 0.055 * ((k % 3) + 0.5) / 2.0 for k in range(len(yc))])
        if len(ys) >= 4:
            xs_j = x + 0.18 + np.array([(-1) ** k * 0.055 * ((k % 3) + 0.5) / 2.0 for k in range(len(ys))])
        ax.scatter(
            xc_j,
            yc,
            s=size,
            facecolor=colors["ctrl_dot"],
            edgecolor="#222222",
            linewidth=0.75,
            zorder=3,
        )
        ax.scatter(
            xs_j,
            ys,
            s=size,
            facecolor=colors["stim_dot"],
            edgecolor="#222222",
            linewidth=0.75,
            zorder=3,
        )
        ax.plot([x - 0.30, x - 0.06], [np.mean(yc), np.mean(yc)], color="#111111", lw=1.0, zorder=4)
        ax.plot([x + 0.06, x + 0.30], [np.mean(ys), np.mean(ys)], color="#111111", lw=1.0, zorder=4)


def _add_group_legend(fig, x_center, y_pos, colors, fontsize=7.5):
    # Draw two neat circles + Chinese labels using figure coords
    dx_gap = 0.038
    ax_leg = fig.add_axes([x_center - 0.055, y_pos - 0.012, 0.11, 0.024])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")
    ax_leg.scatter([0.14], [0.5], s=30, facecolor=colors["ctrl_dot"], edgecolor="#222222", lw=0.8)
    ax_leg.text(0.22, 0.5, "对照", va="center", ha="left", fontsize=fontsize, color="#111111")
    ax_leg.scatter([0.60], [0.5], s=30, facecolor=colors["stim_dot"], edgecolor="#222222", lw=0.8)
    ax_leg.text(0.68, 0.5, "激励", va="center", ha="left", fontsize=fontsize, color="#111111")


def _draw_flow_panel(ax, rng, x_mu, x_sd, y_mu, y_sd, n_main, pct_label, gate_x, gate_y, flow_cmap,
                     bg_x_mu=0.22, bg_x_sd=0.06, bg_y_mu=0.60, bg_y_sd=0.08, n_bg=1200):
    # Generate density clouds
    xm = rng.normal(x_mu, x_sd, n_main)
    ym = rng.normal(y_mu, y_sd, n_main)
    xb = rng.normal(bg_x_mu, bg_x_sd, n_bg)
    yb = rng.normal(bg_y_mu, bg_y_sd, n_bg)
    # Add realistic slight negative slope correlation on main cloud
    xm = np.concatenate([xm, xb])
    ym = np.concatenate([ym, yb])
    mask = (xm >= 0.02) & (xm <= 0.98) & (ym >= 0.02) & (ym <= 0.98)
    xm, ym = xm[mask], ym[mask]

    # 2D histogram smoothed as pseudo-color density image (crisp Cell flow look)
    H, xedges, yedges = np.histogram2d(xm, ym, bins=78, range=[[0, 1], [0, 1]])
    H = gaussian_filter(H.T, sigma=0.85)
    H_disp = np.power(H / max(H.max(), 1e-6), 0.78)
    H_disp[H_disp < 0.08] = np.nan

    # Scatter faint outer single events for authentic flow-cytometry look
    sub = rng.choice(len(xm), size=min(1050, len(xm)), replace=False)
    ax.scatter(xm[sub], ym[sub], s=0.65, c="#5B72B4", alpha=0.38, linewidths=0, zorder=1, rasterized=True)
    ax.imshow(
        H_disp,
        origin="lower",
        extent=[0, 1, 0, 1],
        cmap=flow_cmap,
        vmin=0.05,
        vmax=0.98,
        aspect="auto",
        interpolation="bilinear",
        zorder=2,
    )

    # Gate box
    gx0, gx1 = gate_x
    gy0, gy1 = gate_y
    rect = Rectangle((gx0, gy0), gx1 - gx0, gy1 - gy0, fill=False, edgecolor="#111111", lw=0.85, zorder=4)
    ax.add_patch(rect)
    ax.text(
        0.5 * (gx0 + gx1),
        gy0 + 0.14 * (gy1 - gy0),
        pct_label,
        ha="center",
        va="bottom",
        fontsize=8.2,
        color="#111111",
        zorder=5,
        bbox=dict(boxstyle="square,pad=0.08", facecolor="white", edgecolor="none", alpha=0.72),
    )

    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#111111")
        sp.set_linewidth(0.85)


def _draw_node_icon(ax, cx, cy, scale=1.0):
    """Draw a clean, domain-desensitized dark hardware/sensor node silhouette."""
    s = scale
    # Main chassis body
    body = FancyBboxPatch(
        (cx - 0.105 * s, cy - 0.095 * s),
        0.21 * s,
        0.165 * s,
        boxstyle="round,pad=0.015,rounding_size=0.045",
        facecolor="#3B3A3D",
        edgecolor="#222222",
        lw=0.7,
        zorder=3,
    )
    ax.add_patch(body)
    # Top antenna / dome ears
    ear1 = Circle((cx - 0.068 * s, cy + 0.092 * s), 0.036 * s, facecolor="#3B3A3D", edgecolor="#222222", lw=0.6, zorder=2)
    ear2 = Circle((cx + 0.028 * s, cy + 0.092 * s), 0.032 * s, facecolor="#3B3A3D", edgecolor="#222222", lw=0.6, zorder=2)
    ax.add_patch(ear1)
    ax.add_patch(ear2)
    # Subtle signal screen / indicator
    scr = FancyBboxPatch(
        (cx - 0.072 * s, cy - 0.032 * s),
        0.10 * s,
        0.058 * s,
        boxstyle="round,pad=0.004,rounding_size=0.015",
        facecolor="#D8D8D8",
        edgecolor="none",
        zorder=4,
    )
    ax.add_patch(scr)
    # Status LED
    led = Circle((cx + 0.062 * s, cy - 0.002 * s), 0.017 * s, facecolor="#9E9E9E", edgecolor="none", zorder=4)
    ax.add_patch(led)
    # Base port line / cable tail
    ax.plot([cx - 0.125 * s, cx - 0.175 * s], [cy - 0.04 * s, cy - 0.08 * s], color="#3B3A3D", lw=2.2, solid_capstyle="round", zorder=2)
    # Feet / mounts
    ax.plot([cx - 0.065 * s, cx - 0.065 * s], [cy - 0.115 * s, cy - 0.138 * s], color="#222222", lw=2.0, solid_capstyle="round")
    ax.plot([cx + 0.065 * s, cx + 0.065 * s], [cy - 0.115 * s, cy - 0.138 * s], color="#222222", lw=2.0, solid_capstyle="round")


def _draw_schematic_bar(ax, ticks, labels, time_title, bracket_span=None, bracket_label="",
                        arrows=None, top_bracket=None):
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    _draw_node_icon(ax, 0.115, 0.30, scale=0.94)

    y_bar = 0.27
    ax.plot([0.24, 0.96], [y_bar, y_bar], color="#111111", lw=1.35)
    for tx, tl in zip(ticks, labels):
        ax.plot([tx, tx], [y_bar - 0.065, y_bar + 0.065], color="#111111", lw=1.2)
        ax.text(tx, y_bar - 0.12, tl, ha="center", va="top", fontsize=8.0, color="#111111")

    ax.text(0.19, y_bar - 0.12, time_title, ha="right", va="top", fontsize=8.0, color="#111111")

    if bracket_span is not None:
        x0, x1 = bracket_span
        yb = y_bar + 0.165
        ax.plot([x0, x0, x1, x1], [yb - 0.055, yb, yb, yb - 0.055], color="#111111", lw=1.0)
        ax.text(0.5 * (x0 + x1), yb + 0.035, bracket_label, ha="center", va="bottom", fontsize=8.1, color="#111111")

    if top_bracket is not None:
        x0, x1, lbl = top_bracket
        yt = 0.69
        ax.plot([x0, x0, x1, x1], [yt - 0.065, yt, yt, yt - 0.065], color="#111111", lw=1.0)
        ax.text(0.5 * (x0 + x1), yt + 0.05, lbl, ha="center", va="bottom", fontsize=8.3, color="#111111")

    if arrows:
        for ax_x, text, tx_off, ha in arrows:
            ax.annotate(
                "",
                xy=(ax_x, y_bar + 0.025),
                xytext=(ax_x, 0.56),
                arrowprops=dict(arrowstyle="->", color="#111111", lw=1.1, mutation_scale=8.5),
            )
            if text:
                ax.text(ax_x + tx_off, 0.59, text, ha=ha, va="bottom", fontsize=7.8, color="#111111", linespacing=1.18)


def main():
    rng = np.random.default_rng(42)
    colors = _get_colors()
    expr_cmap = _get_expr_cmap()
    flow_cmap = _get_flow_cmap()

    fig = plt.figure(figsize=(13.2, 10.63), facecolor="#FFFFFF")

    # ============================================================
    # PANEL A: Large UMAP + Ctrl/Stim split mini-UMAPs
    # ============================================================
    pts, labels, is_ctrl, (m1, m2, m3) = _gen_umap_data(rng)
    order = rng.permutation(len(pts))
    umap_color_map = {0: colors["dom_b"], 1: colors["dom_c"], 2: colors["dom_a"]}
    pt_colors = np.array([umap_color_map[l] for l in labels])

    ax_a = fig.add_axes([0.036, 0.722, 0.195, 0.228])
    ax_a.scatter(
        pts[order, 0],
        pts[order, 1],
        c=pt_colors[order],
        s=1.1,
        alpha=0.88,
        linewidths=0,
        rasterized=True,
    )
    ax_a.set_xlim(-10.2, 8.2)
    ax_a.set_ylim(-10.2, 9.2)
    ax_a.set_xticks([])
    ax_a.set_yticks([])
    ax_a.set_xlabel("降维分量1", fontsize=8.0, labelpad=3)
    ax_a.set_ylabel("降维分量2", fontsize=8.0, labelpad=3)
    ax_a.set_title("系统特征簇", fontsize=9.2, pad=5, color="#111111")
    for sp in ax_a.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.85)
    ax_a.text(0.65, 5.2, "域B", fontsize=10.8, fontweight="bold", color=colors["dom_b_text"], ha="center", va="center")
    ax_a.text(-0.45, -3.5, "域C", fontsize=10.8, fontweight="bold", color=colors["dom_c_text"], ha="center", va="center")
    ax_a.text(3.2, -6.2, "域A", fontsize=10.8, fontweight="bold", color=colors["dom_a_text"], ha="center", va="center")

    # Mini UMAP Ctrl (top) & Stim (bottom)
    ax_a_c = fig.add_axes([0.268, 0.842, 0.088, 0.108])
    c_idx = np.where(is_ctrl)[0]
    c_col = np.where(labels[c_idx] == 2, colors["ctrl_umap"], np.where(pts[c_idx, 1] > 1.2, colors["ctrl_umap"], colors["ctrl_light"]))
    ax_a_c.scatter(pts[c_idx, 0], pts[c_idx, 1], c=c_col, s=0.8, alpha=0.82, linewidths=0, rasterized=True)
    ax_a_c.set_xlim(-10.2, 8.2)
    ax_a_c.set_ylim(-10.2, 9.2)
    ax_a_c.set_xticks([])
    ax_a_c.set_yticks([])
    for sp in ax_a_c.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.7)
    fig.text(0.263, 0.896, "对照", ha="right", va="center", fontsize=8.8, color="#111111")

    ax_a_s = fig.add_axes([0.268, 0.722, 0.088, 0.108])
    s_idx = np.where(~is_ctrl)[0]
    s_col = colors["stim_umap"]
    ax_a_s.scatter(pts[s_idx, 0], pts[s_idx, 1], c=s_col, s=0.8, alpha=0.72, linewidths=0, rasterized=True)
    ax_a_s.set_xlim(-10.2, 8.2)
    ax_a_s.set_ylim(-10.2, 9.2)
    ax_a_s.set_xticks([])
    ax_a_s.set_yticks([])
    for sp in ax_a_s.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.7)
    fig.text(0.263, 0.776, "激励", ha="right", va="center", fontsize=8.8, color="#111111")

    # ============================================================
    # PANEL B: 3 side-by-side dot plots (% of cluster)
    # ============================================================
    b_specs = [
        ("域A", (0, 60), [0, 20, 40, 60], [10.5, 11.8, 16.5, 22.8, 19.2], [31.5, 51.0, 43.2, 32.5], "**", 55.0),
        ("域B", (0, 25), [0, 5, 10, 15, 20, 25], [2.2, 3.0, 4.5, 6.2, 6.8], [4.5, 7.2, 10.6, 13.8, 21.0], "*", 22.8),
        ("域C", (0, 40), [0, 10, 20, 30, 40], [14.0, 17.5, 20.5, 22.2, 29.0], [13.2, 14.2, 14.8, 17.5, 18.4], "ns", 36.2),
    ]
    b_lefts = [0.415, 0.487, 0.559]
    for i, (lbl, ylim, yticks, yc, ys, star, sy) in enumerate(b_specs):
        ax = fig.add_axes([b_lefts[i], 0.768, 0.052, 0.175])
        _plot_dot_group(ax, [0.5], [yc], [ys], colors, size=26)
        ax.set_xlim(0.0, 1.0)
        ax.set_ylim(*ylim)
        ax.set_yticks(yticks)
        ax.set_xticks([0.5])
        ax.set_xticklabels([lbl], fontsize=8.4)
        _style_clean_ax(ax)
        if i == 0:
            ax.set_ylabel("目标簇占比 (%)", fontsize=8.4, labelpad=3)
        _sig_bracket(ax, 0.25, 0.75, sy, star, h=0.0, fontsize=8.4, dy_text=0.025)
    _add_group_legend(fig, 0.512, 0.722, colors, fontsize=8.0)

    # ============================================================
    # PANEL C: 3 feature UMAPs + 3 dot plots
    # ============================================================
    c_titles = ["指标M1", "指标M2", "指标M3"]
    c_lefts = [0.668, 0.752, 0.836]
    c_data_m = [m1, m2, m3]
    for i in range(3):
        ax_m = fig.add_axes([c_lefts[i], 0.858, 0.076, 0.095])
        sc = ax_m.scatter(
            pts[order, 0],
            pts[order, 1],
            c=c_data_m[i][order],
            cmap=expr_cmap,
            vmin=0.0,
            vmax=1.0,
            s=0.65,
            linewidths=0,
            rasterized=True,
        )
        ax_m.set_xlim(-10.2, 8.2)
        ax_m.set_ylim(-10.2, 9.2)
        ax_m.set_xticks([])
        ax_m.set_yticks([])
        ax_m.set_title(c_titles[i], fontsize=9.0, pad=3.5, color="#111111")
        for sp in ax_m.spines.values():
            sp.set_visible(True)
            sp.set_linewidth(0.75)

    # Vertical colorbar on far right of Panel C UMAPs
    cax = fig.add_axes([0.922, 0.865, 0.0085, 0.056])
    cb = fig.colorbar(
        ScalarMappable(norm=Normalize(0, 1), cmap=expr_cmap),
        cax=cax,
        orientation="vertical",
    )
    cb.set_ticks([])
    cb.outline.set_linewidth(0.5)
    fig.text(0.934, 0.920, "高", va="center", ha="left", fontsize=8.4, color="#111111")
    fig.text(0.934, 0.866, "低", va="center", ha="left", fontsize=8.4, color="#111111")

    c_dot_specs = [
        # (ctrl_list_3, stim_list_3, stars_3, star_ys_3)
        (
            [[82, 89, 91, 93, 95], [84, 86, 90, 92, 95], [75, 81, 84, 86, 87]],
            [[32, 41, 45, 48, 63], [44, 52, 62, 68, 72], [58, 66, 70, 72, 74]],
            ["****", "****", "****"],
            [99, 99, 92],
        ),
        (
            [[65, 72, 75, 78, 82], [72, 74, 75, 76, 77], [71, 76, 78, 82, 86]],
            [[51, 56, 61, 66, 70], [20, 23, 27, 36, 40], [37, 42, 48, 62, 68]],
            ["**", "****", "**"],
            [90, 84, 92],
        ),
        (
            [[0.5, 1.2, 2.0, 2.5, 3.0], [3.5, 7.5, 11.5, 15.0, 18.0], [0.5, 1.0, 2.2, 3.0, 3.6]],
            [[0.8, 1.5, 2.2, 2.8, 3.5], [53, 61, 68, 72, 76], [22, 28, 32, 36, 43]],
            ["ns", "****", "****"],
            [11, 84, 51],
        ),
    ]
    for i, (yc_all, ys_all, stars, sys_y) in enumerate(c_dot_specs):
        ax = fig.add_axes([c_lefts[i], 0.742, 0.076, 0.098])
        _plot_dot_group(ax, [0, 1, 2], yc_all, ys_all, colors, size=18)
        ax.set_xlim(-0.55, 2.55)
        ax.set_ylim(-3, 108)
        ax.set_yticks([0, 20, 40, 60, 80, 100])
        ax.set_xticks([0, 1, 2])
        ax.set_xticklabels(["域A", "域B", "域C"], fontsize=7.6)
        _style_clean_ax(ax)
        ax.tick_params(axis="y", labelsize=7.2)
        if i == 0:
            ax.set_ylabel("阳性响应率 (%)", fontsize=8.0, labelpad=2)
        else:
            ax.set_yticklabels([])
        for g in range(3):
            _sig_bracket(ax, g - 0.30, g + 0.30, sys_y[g], stars[g], h=0.0, fontsize=6.8, dy_text=0.012)
    _add_group_legend(fig, 0.790, 0.702, colors, fontsize=7.6)

    # ============================================================
    # PANEL D: 2x3 Flow gating (X1) + Dot plot
    # ============================================================
    d_cols = ["域A", "域B", "域C"]
    d_x0 = 0.062
    d_w, d_h = 0.088, 0.112
    d_xgap, d_ygap = 0.008, 0.009
    d_top_y = 0.515

    # (row, col): (x_mu, x_sd, y_mu, y_sd, n_main, pct, bg_n)
    d_params = {
        (0, 0): (0.41, 0.085, 0.60, 0.055, 1100, "29.5", 1700),
        (0, 1): (0.23, 0.04, 0.63, 0.055, 250, "3.6", 1900),
        (0, 2): (0.24, 0.045, 0.59, 0.06, 300, "6.6", 1500),
        (1, 0): (0.55, 0.10, 0.57, 0.048, 2600, "72.5", 1000),
        (1, 1): (0.50, 0.075, 0.69, 0.048, 2800, "63.0", 550),
        (1, 2): (0.37, 0.08, 0.61, 0.055, 900, "24.9", 950),
    }
    for r in range(2):
        for c in range(3):
            ax = fig.add_axes([d_x0 + c * (d_w + d_xgap), d_top_y - r * (d_h + d_ygap), d_w, d_h])
            x_mu, x_sd, y_mu, y_sd, nm, pct, nbg = d_params[(r, c)]
            _draw_flow_panel(
                ax, rng, x_mu, x_sd, y_mu, y_sd, nm, pct,
                gate_x=(0.31, 0.86), gate_y=(0.14, 0.84),
                flow_cmap=flow_cmap, n_bg=nbg,
                bg_x_mu=0.22, bg_x_sd=0.038, bg_y_mu=0.60, bg_y_sd=0.055,
            )
            if r == 0:
                ax.set_title(d_cols[c], fontsize=8.8, pad=4, color="#111111")
    fig.text(0.053, d_top_y + 0.056, "对照", ha="right", va="center", fontsize=8.6, color="#111111")
    fig.text(0.053, d_top_y - (d_h + d_ygap) + 0.056, "激励", ha="right", va="center", fontsize=8.6, color="#111111")
    fig.text(0.022, d_top_y - 0.005, "通道Y", ha="center", va="center", rotation=90, fontsize=8.5, color="#111111")
    fig.text(d_x0 + 0.044, d_top_y - (d_h + d_ygap) - 0.015, "特征信号X1", ha="center", va="top", fontsize=8.4, color="#111111")

    ax_d_dot = fig.add_axes([0.382, 0.402, 0.095, 0.215])
    _plot_dot_group(
        ax_d_dot,
        [0, 1, 2],
        [[25, 29, 30, 46], [2.0, 2.8, 3.6, 4.1], [5.2, 5.8, 6.2]],
        [[74, 76, 78, 82, 85], [64, 70, 73, 75, 76], [25, 26, 27, 36]],
        colors,
        size=24,
    )
    ax_d_dot.set_xlim(-0.55, 2.55)
    ax_d_dot.set_ylim(-2, 102)
    ax_d_dot.set_yticks([0, 20, 40, 60, 80, 100])
    ax_d_dot.set_xticks([0, 1, 2])
    ax_d_dot.set_xticklabels(["域A", "域B", "域C"], fontsize=8.0)
    ax_d_dot.set_ylabel("X1高响应占比 (%)", fontsize=8.2, labelpad=2)
    _style_clean_ax(ax_d_dot)
    for g, sy, st in [(0, 91, "****"), (1, 82, "****"), (2, 43, "****")]:
        _sig_bracket(ax_d_dot, g - 0.30, g + 0.30, sy, st, h=0.0, fontsize=7.5, dy_text=0.012)
    _add_group_legend(fig, 0.430, 0.354, colors, fontsize=7.8)

    # ============================================================
    # PANEL E: 2x3 Flow gating (X2) + Dot plot
    # ============================================================
    e_x0 = 0.564
    e_params = {
        (0, 0): (0.45, 0.085, 0.59, 0.055, 1150, "43.4", 1300),
        (0, 1): (0.42, 0.085, 0.63, 0.052, 1250, "46.8", 1200),
        (0, 2): (0.40, 0.085, 0.61, 0.058, 900, "32.7", 1300),
        (1, 0): (0.64, 0.095, 0.53, 0.046, 2700, "93.1", 520),
        (1, 1): (0.58, 0.082, 0.55, 0.050, 2400, "89.8", 550),
        (1, 2): (0.47, 0.082, 0.60, 0.060, 1100, "43.0", 850),
    }
    for r in range(2):
        for c in range(3):
            ax = fig.add_axes([e_x0 + c * (d_w + d_xgap), d_top_y - r * (d_h + d_ygap), d_w, d_h])
            x_mu, x_sd, y_mu, y_sd, nm, pct, nbg = e_params[(r, c)]
            _draw_flow_panel(
                ax, rng, x_mu, x_sd, y_mu, y_sd, nm, pct,
                gate_x=(0.35, 0.88), gate_y=(0.14, 0.84),
                flow_cmap=flow_cmap, n_bg=nbg,
                bg_x_mu=0.25, bg_x_sd=0.045, bg_y_mu=0.58, bg_y_sd=0.058,
            )
            if r == 0:
                ax.set_title(d_cols[c], fontsize=8.8, pad=4, color="#111111")
    fig.text(0.555, d_top_y + 0.056, "对照", ha="right", va="center", fontsize=8.6, color="#111111")
    fig.text(0.555, d_top_y - (d_h + d_ygap) + 0.056, "激励", ha="right", va="center", fontsize=8.6, color="#111111")
    fig.text(0.525, d_top_y - 0.005, "通道Y", ha="center", va="center", rotation=90, fontsize=8.5, color="#111111")
    fig.text(e_x0 + 0.044, d_top_y - (d_h + d_ygap) - 0.015, "特征信号X2", ha="center", va="top", fontsize=8.4, color="#111111")

    ax_e_dot = fig.add_axes([0.884, 0.402, 0.095, 0.215])
    _plot_dot_group(
        ax_e_dot,
        [0, 1, 2],
        [[31, 35, 39, 41], [46, 47, 48, 52], [26, 31, 33, 36]],
        [[81, 83, 86, 89, 93], [75, 85, 87, 89, 90], [39, 42, 46, 51]],
        colors,
        size=24,
    )
    ax_e_dot.set_xlim(-0.55, 2.55)
    ax_e_dot.set_ylim(-2, 106)
    ax_e_dot.set_yticks([0, 20, 40, 60, 80, 100])
    ax_e_dot.set_xticks([0, 1, 2])
    ax_e_dot.set_xticklabels(["域A", "域B", "域C"], fontsize=8.0)
    ax_e_dot.set_ylabel("X2高响应占比 (%)", fontsize=8.2, labelpad=2)
    _style_clean_ax(ax_e_dot)
    for g, sy, st in [(0, 99, "****"), (1, 96, "****"), (2, 59, "**")]:
        _sig_bracket(ax_e_dot, g - 0.30, g + 0.30, sy, st, h=0.0, fontsize=7.5, dy_text=0.012)
    _add_group_legend(fig, 0.932, 0.354, colors, fontsize=7.8)

    # ============================================================
    # BOTTOM ROW: PANELS F, G, H, I (Schematics + Plots)
    # ============================================================
    # --- PANEL F ---
    ax_f_sch = fig.add_axes([0.058, 0.232, 0.178, 0.088])
    _draw_schematic_bar(
        ax_f_sch,
        ticks=[0.27, 0.59, 0.87],
        labels=["-28", "0", "+28"],
        time_title="时间:",
        bracket_span=(0.27, 0.59),
        bracket_label="激励",
        arrows=[(0.87, "强扰动A\n模式I", 0.0, "center")],
    )

    ax_f = fig.add_axes([0.082, 0.068, 0.125, 0.145])
    yc_f = [
        [2.2e3, 7.5e3, 1.1e4, 1.4e4, 1.8e4, 2.2e4, 2.6e4, 3.0e4],
        [2.5e4, 4.2e4, 7.5e4, 9.2e4, 1.2e5, 1.5e5, 1.8e5, 2.1e5],
    ]
    ys_f = [
        [1.1e2, 9.5e2, 1.8e3, 2.2e3, 3.0e3, 3.6e3, 4.8e3, 9.8e3, 1.2e4],
        [1.1e4, 2.6e4, 3.2e4, 3.8e4, 4.5e4, 5.2e4, 6.2e4, 7.5e4],
    ]
    _plot_dot_group(ax_f, [0, 1], yc_f, ys_f, colors, size=24)
    ax_f.set_yscale("log")
    ax_f.set_ylim(10, 1.2e6)
    ax_f.set_yticks([1e1, 1e2, 1e3, 1e4, 1e5, 1e6])
    ax_f.set_xlim(-0.55, 1.55)
    ax_f.set_xticks([0, 1])
    ax_f.set_xticklabels(["节点S1", "节点S2"], fontsize=8.2)
    ax_f.set_xlabel("扰动后 D3", fontsize=8.2, labelpad=4)
    ax_f.set_ylabel("残余负载值 (log)", fontsize=8.2, labelpad=3)
    _style_clean_ax(ax_f)
    # Log-scale manual bracket lines
    for gx, gy, lbl in [(0, 6.5e4, "**"), (1, 3.8e5, "**")]:
        ax_f.plot([gx - 0.30, gx + 0.30], [gy, gy], color="#111111", lw=0.85)
        ax_f.text(gx, gy * 1.15, lbl, ha="center", va="bottom", fontsize=9.2, fontweight="bold", color="#111111")
    _add_group_legend(fig, 0.145, 0.015, colors, fontsize=7.8)

    # --- PANEL G ---
    ax_g_sch = fig.add_axes([0.305, 0.232, 0.178, 0.088])
    _draw_schematic_bar(
        ax_g_sch,
        ticks=[0.27, 0.59, 0.87],
        labels=["-28", "0", "+28"],
        time_title="时间:",
        bracket_span=(0.27, 0.59),
        bracket_label="激励",
        arrows=[(0.87, "脉冲负载B\n模式II", 0.0, "center")],
    )

    ax_g = fig.add_axes([0.328, 0.068, 0.130, 0.145])
    xg = np.array([0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20])
    yg_ctrl = np.array([100.0, 93.2, 86.4, 76.2, 72.5, 70.1, 74.0, 77.6, 79.0, 81.2, 83.4])
    eg_ctrl = np.array([0.0, 2.0, 2.6, 3.2, 5.2, 7.6, 7.5, 6.8, 7.0, 7.8, 8.2])
    yg_stim = np.array([100.0, 95.4, 86.6, 76.8, 78.2, 80.1, 82.0, 91.0, 90.4, 91.2, 94.8])
    eg_stim = np.array([0.0, 2.2, 2.4, 3.0, 4.8, 5.8, 6.6, 9.2, 8.4, 8.0, 8.2])
    ax_g.errorbar(xg, yg_ctrl, yerr=eg_ctrl, color="#111111", lw=1.0, marker="o", ms=5.0,
                  mfc=colors["line_ctrl"], mec="#111111", mew=0.8, capsize=2.0, elinewidth=0.8, zorder=3)
    ax_g.errorbar(xg, yg_stim, yerr=eg_stim, color=colors["line_stim"], lw=1.1, marker="o", ms=5.0,
                  mfc=colors["line_stim"], mec="#111111", mew=0.8, capsize=2.0, elinewidth=0.8, zorder=4)
    ax_g.set_xlim(-0.8, 21.0)
    ax_g.set_ylim(60, 114)
    ax_g.set_xticks([0, 4, 8, 12, 16, 20])
    ax_g.set_yticks([60, 70, 80, 90, 100, 110])
    ax_g.set_xlabel("扰动后天数", fontsize=8.2, labelpad=4)
    ax_g.set_ylabel("基准幅值占比 (%)", fontsize=8.2, labelpad=3)
    _style_clean_ax(ax_g)
    _sig_bracket(ax_g, 8, 20, 106.5, "***", h=0.0, fontsize=8.5, dy_text=0.015)
    _add_group_legend(fig, 0.393, 0.015, colors, fontsize=7.8)

    # --- PANEL H ---
    ax_h_sch = fig.add_axes([0.548, 0.232, 0.172, 0.088])
    _draw_schematic_bar(
        ax_h_sch,
        ticks=[0.27, 0.59, 0.87],
        labels=["0", "4", "8"],
        time_title="周次:",
        bracket_span=(0.27, 0.59),
        bracket_label="激励",
        top_bracket=(0.27, 0.87, "连续监测周期"),
    )

    ax_h = fig.add_axes([0.570, 0.068, 0.128, 0.145])
    xh_pos = np.arange(7)
    xh_lbl = ["0", "1", "2", "3", "4", "6", "8"]
    yh_ctrl = np.array([100.0, 102.2, 106.0, 107.6, 113.5, 119.5, 127.6])
    eh_ctrl = np.array([0.0, 2.0, 3.0, 4.0, 4.5, 6.0, 7.8])
    yh_stim = np.array([100.0, 101.2, 103.2, 104.0, 106.2, 112.5, 121.0])
    eh_stim = np.array([0.0, 2.2, 4.2, 5.2, 5.0, 6.5, 7.2])
    ax_h.errorbar(xh_pos, yh_ctrl, yerr=eh_ctrl, color="#111111", lw=1.0, marker="o", ms=5.0,
                  mfc=colors["line_ctrl"], mec="#111111", mew=0.8, capsize=2.0, elinewidth=0.8, zorder=3)
    ax_h.errorbar(xh_pos, yh_stim, yerr=eh_stim, color=colors["line_stim"], lw=1.1, marker="o", ms=5.0,
                  mfc=colors["line_stim"], mec="#111111", mew=0.8, capsize=2.0, elinewidth=0.8, zorder=4)
    ax_h.set_xlim(-0.4, 6.4)
    ax_h.set_ylim(95, 143)
    ax_h.set_xticks(xh_pos)
    ax_h.set_xticklabels(xh_lbl, fontsize=7.8)
    ax_h.set_yticks([100, 110, 120, 130, 140])
    ax_h.set_xlabel("监测周次", fontsize=8.2, labelpad=4)
    ax_h.set_ylabel("基准幅值占比 (%)", fontsize=8.2, labelpad=3)
    _style_clean_ax(ax_h)
    for pos, sy, st in [(1, 106.2, "ns"), (2, 111.0, "ns"), (3, 113.5, "*"), (4, 120.5, "***"), (5, 127.8, "***"), (6, 137.0, "**")]:
        _sig_bracket(ax_h, pos - 0.30, pos + 0.30, sy, st, h=0.0, fontsize=7.0, dy_text=0.012)
    _add_group_legend(fig, 0.634, 0.015, colors, fontsize=7.8)

    # --- PANEL I ---
    ax_i_sch = fig.add_axes([0.778, 0.232, 0.195, 0.088])
    _draw_schematic_bar(
        ax_i_sch,
        ticks=[0.27, 0.50, 0.72, 0.90],
        labels=["-28", "0", "+45", "+60"],
        time_title="时间:",
        bracket_span=(0.27, 0.50),
        bracket_label="激励",
        arrows=[
            (0.71, "预激注入\n模式I", -0.04, "center"),
            (0.78, "", 0.0, "center"),
            (0.90, "阶跃冲击\n模式III", 0.03, "center"),
        ],
    )

    ax_i = fig.add_axes([0.808, 0.068, 0.132, 0.145])
    xi_pos = np.arange(9)
    xi_lbl = ["0", "15", "30", "45", "60", "90", "120", "180", "240"]
    yi_ctrl = np.array([37.2, 34.8, 31.8, 30.2, 29.0, 27.6, 28.0, 29.0, 29.5])
    ei_ctrl = np.array([0.8, 0.9, 0.8, 0.8, 0.9, 1.5, 2.0, 2.5, 2.8])
    yi_stim = np.array([37.8, 35.4, 32.0, 30.5, 29.2, 28.0, 28.6, 29.5, 29.4])
    ei_stim = np.array([0.6, 0.7, 0.7, 0.6, 0.7, 0.9, 1.1, 1.5, 1.6])
    ax_i.errorbar(xi_pos, yi_stim, yerr=ei_stim, color=colors["line_stim"], lw=1.1, marker="o", ms=5.0,
                  mfc=colors["line_stim"], mec="#111111", mew=0.8, capsize=2.0, elinewidth=0.8, zorder=4)
    ax_i.errorbar(xi_pos, yi_ctrl, yerr=ei_ctrl, color="#111111", lw=1.0, marker="o", ms=5.0,
                  mfc=colors["line_ctrl"], mec="#111111", mew=0.8, capsize=2.0, elinewidth=0.8, zorder=3)
    ax_i.set_xlim(-0.5, 8.5)
    ax_i.set_ylim(20, 40.5)
    ax_i.set_xticks(xi_pos)
    ax_i.set_xticklabels(xi_lbl, fontsize=7.0, rotation=38, ha="right")
    ax_i.set_yticks([20, 25, 30, 35, 40])
    ax_i.set_xlabel("冲击后时间 (min)", fontsize=8.2, labelpad=2)
    ax_i.set_ylabel("核心温度 ($^\\circ\\mathrm{C}$)", fontsize=8.2, labelpad=3)
    _style_clean_ax(ax_i)
    _sig_bracket(ax_i, 0, 8, 38.6, "ns", h=0.0, fontsize=7.8, dy_text=0.015)
    _add_group_legend(fig, 0.874, 0.015, colors, fontsize=7.8)

    # ============================================================
    # PANEL LETTERS (A - I)
    # ============================================================
    panel_labels = [
        ("A", 0.014, 0.968),
        ("B", 0.388, 0.968),
        ("C", 0.652, 0.968),
        ("D", 0.014, 0.655),
        ("E", 0.514, 0.655),
        ("F", 0.088, 0.312),
        ("G", 0.338, 0.312),
        ("H", 0.578, 0.312),
        ("I", 0.818, 0.312),
    ]
    for ch, lx, ly in panel_labels:
        fig.text(lx, ly, ch, fontsize=13.5, fontweight="bold", ha="left", va="top", color="#111111")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
