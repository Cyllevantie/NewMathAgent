import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Ellipse, Rectangle, Polygon, Circle
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
from scipy.stats import gaussian_kde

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


def _hex_to_rgb(hx):
    hx = hx.lstrip("#")
    return tuple(int(hx[i : i + 2], 16) / 255.0 for i in (0, 2, 4))


def _tint(hx, factor=0.65):
    r, g, b = _hex_to_rgb(hx)
    return (r + (1 - r) * factor, g + (1 - g) * factor, b + (1 - b) * factor)


def _shade(hx, factor=0.82):
    r, g, b = _hex_to_rgb(hx)
    return (r * factor, g * factor, b * factor)


def _build_theme():
    recolor_on = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor_on:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal = pal + pal
        c_blue = pal[0]
        c_red = pal[1]
        c_orange = pal[2]
        c_green = pal[3]
        c_flow_b = pal[0]
        c_flow_r = pal[1]
        c_exp_r = pal[4] if len(pal) > 4 else _shade(pal[1], 0.8)
        c_exp_dr = pal[5] if len(pal) > 5 else _shade(pal[1], 0.7)
        c_ctrl = "#A8ADB0"
        c_gray_bar = "#B9BDC0"
        c_banner = _tint(pal[0], 0.78)
        c_g_list = [pal[0], pal[1], pal[2], pal[3]]
        c_d_track = pal[4] if len(pal) > 4 else pal[0]
        c_d_mid = pal[2]
        c_d_acc = pal[1]
        contour_tint = pal[0]
        sig_cmap = plt.get_cmap(cmap_env) if cmap_env else LinearSegmentedColormap.from_list(
            "sig_recolor", [pal[0], "#DCDDE0", pal[1]]
        )
    else:
        c_blue = "#2A549C"
        c_red = "#C83D22"
        c_orange = "#F19B1D"
        c_green = "#2B8F3E"
        c_flow_b = "#2F72B5"
        c_flow_r = "#CB3F2E"
        c_exp_r = "#C51E1E"
        c_exp_dr = "#B31914"
        c_ctrl = "#A9A9A9"
        c_gray_bar = "#B8B8B8"
        c_banner = "#ECECEC"
        c_g_list = ["#161616", "#D25248", "#F0C59B", "#B0D9B1"]
        c_d_track = "#B01E56"
        c_d_mid = "#E9A233"
        c_d_acc = "#9E1B1E"
        contour_tint = "#303030"
        sig_cmap = plt.get_cmap(cmap_env) if cmap_env else LinearSegmentedColormap.from_list(
            "sig_orig", ["#34568B", "#CBC8CC", "#C1392B"]
        )

    return dict(
        recolor=recolor_on,
        c_blue=c_blue,
        c_red=c_red,
        c_orange=c_orange,
        c_green=c_green,
        c_flow_b=c_flow_b,
        c_flow_r=c_flow_r,
        c_exp_r=c_exp_r,
        c_exp_dr=c_exp_dr,
        c_ctrl=c_ctrl,
        c_gray_bar=c_gray_bar,
        c_banner=c_banner,
        c_g_list=c_g_list,
        c_d_track=c_d_track,
        c_d_mid=c_d_mid,
        c_d_acc=c_d_acc,
        contour_tint=contour_tint,
        sig_cmap=sig_cmap,
    )


def _draw_panel_label(fig, x, y, text):
    fig.text(x, y, text, fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")


def _draw_banner(fig, x0, y0, w, h, text, bg_color, fontsize=8.0, text_color="#1A1A1A"):
    ax = fig.add_axes([x0, y0, w, h])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    rect = Rectangle((0, 0), 1, 1, facecolor=bg_color, edgecolor="none", transform=ax.transAxes)
    ax.add_patch(rect)
    ax.text(0.5, 0.48, text, ha="center", va="center", fontsize=fontsize, color=text_color, fontweight="normal")
    return ax


def _clean_box_ax(ax, left_only=False, bottom_only=False, lw=0.8):
    if not len(ax.get_xticks()) and not len(ax.get_yticks()):
        for sp in ax.spines.values():
            sp.set_linewidth(0.65)
        return
    if left_only:
        for sp in ("top", "right", "bottom"):
            ax.spines[sp].set_visible(False)
        ax.spines["left"].set_linewidth(lw)
    elif bottom_only:
        for sp in ("top", "right", "left"):
            ax.spines[sp].set_visible(False)
        ax.spines["bottom"].set_linewidth(lw)
    else:
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(lw)
        ax.spines["bottom"].set_linewidth(lw)
    ax.tick_params(length=2.5, width=lw, labelsize=6.8, pad=2)


def _make_tsne_data_1(rng):
    # Cluster 1 (blue): bottom small tight cluster
    x1 = rng.normal(-0.5, 0.55, 85)
    y1 = rng.normal(-3.8, 0.45, 85)
    # Cluster 2 (red): large central blob with organic elongation
    t = rng.normal(0, 1, 950)
    s = rng.normal(0, 1, 950)
    x2 = -1.1 + 1.55 * t + 0.35 * s
    y2 = 0.2 - 0.35 * t + 1.15 * s
    mask_keep = (x2 * x2) / 14.5 + (y2 * y2) / 9.2 < 1.15
    x2, y2 = x2[mask_keep], y2[mask_keep]
    # Add a slight left-top lobe to Cluster 2
    x2b = rng.normal(-3.4, 0.55, 160)
    y2b = rng.normal(1.2, 0.65, 160)
    x2 = np.concatenate([x2, x2b])
    y2 = np.concatenate([y2, y2b])
    # Cluster 3 (orange): top-left distinct cluster
    x3 = rng.normal(-3.9, 0.42, 130)
    y3 = rng.normal(3.6, 0.42, 130)
    # Cluster 4 (green): lower-right cluster
    x4 = rng.normal(1.6, 0.58, 120)
    y4 = rng.normal(-2.1, 0.38, 120)

    xs = np.concatenate([x1, x2, x3, x4])
    ys = np.concatenate([y1, y2, y3, y4])
    lab = np.concatenate([
        np.full(len(x1), 1),
        np.full(len(x2), 2),
        np.full(len(x3), 3),
        np.full(len(x4), 4),
    ])
    # Signature score (higher in orange cluster + parts of red rim)
    sig = np.concatenate([
        rng.normal(1.4, 0.38, len(x1)),
        rng.normal(2.2, 0.55, len(x2)) + 0.22 * (y2 - 0.1),
        rng.normal(4.05, 0.28, len(x3)),
        rng.normal(1.6, 0.42, len(x4)),
    ])
    sig = np.clip(sig, 0.53, 4.65)
    return xs, ys, lab, sig


def _make_tsne_data_2(rng):
    # Cluster 1 (blue): upper-left central elongated cluster
    x1 = rng.normal(-1.4, 0.62, 180)
    y1 = rng.normal(1.6, 0.78, 180)
    # Cluster 2 (red): lower central large crescent cluster
    x2a = rng.normal(-0.8, 0.95, 360)
    y2a = rng.normal(-1.8, 0.72, 360)
    x2b = rng.normal(1.1, 0.68, 220)
    y2b = rng.normal(-2.9, 0.62, 220)
    x2 = np.concatenate([x2a, x2b])
    y2 = np.concatenate([y2a, y2b])
    # Cluster 3 (orange): right middle cluster
    x3 = rng.normal(2.6, 0.48, 125)
    y3 = rng.normal(0.55, 0.65, 125)
    # Cluster 4 (green): far left cluster
    x4 = rng.normal(-3.8, 0.52, 130)
    y4 = rng.normal(0.35, 0.75, 130)

    xs = np.concatenate([x1, x2, x3, x4])
    ys = np.concatenate([y1, y2, y3, y4])
    lab = np.concatenate([
        np.full(len(x1), 1),
        np.full(len(x2), 2),
        np.full(len(x3), 3),
        np.full(len(x4), 4),
    ])
    sig = np.concatenate([
        rng.normal(1.3, 0.35, len(x1)),
        rng.normal(2.55, 0.55, len(x2)) + 0.12 * x2,
        rng.normal(3.65, 0.28, len(x3)),
        rng.normal(1.15, 0.32, len(x4)),
    ])
    sig = np.clip(sig, 0.39, 4.03)
    return xs, ys, lab, sig


def _draw_feature_cards(fig, x0, y0, w, h, theme, cards):
    ax = fig.add_axes([x0, y0, w, h])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    positions = [
        (0.03, 0.515, 0.44, 0.385),  # 1 top-left
        (0.53, 0.515, 0.44, 0.385),  # 2 top-right
        (0.03, 0.025, 0.44, 0.385),  # 3 bottom-left
        (0.53, 0.025, 0.44, 0.385),  # 4 bottom-right
    ]
    for (num, title, color, items), (bx, by, bw, bh) in zip(cards, positions):
        fill_c = _tint(color, 0.62 if not theme["recolor"] else 0.55)
        rect = FancyBboxPatch(
            (bx, by), bw, bh,
            boxstyle="round,pad=0.0,rounding_size=0.015",
            facecolor=fill_c, edgecolor=color, linewidth=0.5,
        )
        ax.add_patch(rect)
        # Small badge circle at top-left above box
        badge = Circle((bx + 0.065, by + bh + 0.048), radius=0.044, facecolor="#FFFFFF", edgecolor="#333333", linewidth=0.65)
        ax.add_patch(badge)
        ax.text(bx + 0.065, by + bh + 0.048, str(num), ha="center", va="center", fontsize=6.4, color="#111111")
        # Title text next to badge
        ax.text(bx + bw * 0.56, by + bh + 0.048, title, ha="center", va="center", fontsize=7.6, fontweight="bold", color=color)
        # 5 rows of feature names
        n_it = len(items)
        for i, label in enumerate(items):
            yy = by + bh - (i + 0.55) * (bh / (n_it + 0.1))
            ax.text(bx + bw * 0.5, yy, label, ha="center", va="center", fontsize=6.6, color="#1A1A1A")


def _draw_scatter_badge(ax, x, y, num, fs=6.2):
    ax.text(
        x, y, str(num), fontsize=fs, ha="center", va="center", color="#111111",
        bbox=dict(boxstyle="circle,pad=0.18", facecolor="#FFFFFF", edgecolor="#333333", linewidth=0.6),
        zorder=8,
    )


def _draw_contour_2d(ax, xs, ys, xlim, ylim, color="#262626", fill_tint=None, levels=8, scatter_n=0, rng=None, alpha_pts=0.55):
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    gx, gy = np.mgrid[xlim[0]:xlim[1]:65j, ylim[0]:ylim[1]:65j]
    pts = np.vstack([gx.ravel(), gy.ravel()])
    try:
        kde = gaussian_kde(np.vstack([xs, ys]), bw_method=0.23)
        z = kde(pts).reshape(gx.shape)
    except Exception:
        z = np.zeros_like(gx)
    zmax = float(z.max()) if z.max() > 0 else 1.0
    lvls = np.linspace(zmax * 0.08, zmax * 0.96, levels)
    if fill_tint is not None:
        cmap_f = LinearSegmentedColormap.from_list("f_tmp", ["#FFFFFF", _tint(fill_tint, 0.72), _tint(fill_tint, 0.25)])
        ax.contourf(gx, gy, z, levels=np.linspace(zmax * 0.06, zmax * 1.02, levels + 2), cmap=cmap_f, alpha=0.55)
    ax.contour(gx, gy, z, levels=lvls, colors=[color], linewidths=0.48, alpha=0.9)
    if scatter_n > 0 and rng is not None:
        idx = rng.choice(len(xs), size=min(scatter_n, len(xs)), replace=False)
        ax.scatter(xs[idx], ys[idx], s=1.4, c=color, alpha=alpha_pts, linewidths=0, zorder=3)


def _build_panel_abc(fig, rng, theme):
    _draw_panel_label(fig, 0.010, 0.990, "A")
    _draw_panel_label(fig, 0.422, 0.990, "B")
    _draw_panel_label(fig, 0.576, 0.990, "C")

    c_map = {1: theme["c_blue"], 2: theme["c_red"], 3: theme["c_orange"], 4: theme["c_green"]}

    for y in (0.858, 0.728):
        fig.add_artist(Rectangle((0.012, y), 0.026, 0.118, transform=fig.transFigure,
                                 facecolor=theme["c_banner"], edgecolor="none", zorder=-1))
    # ---------------- Panel A & B Row 1 ----------------
    xs1, ys1, lab1, sig1 = _make_tsne_data_1(rng)
    ax_a1 = fig.add_axes([0.042, 0.858, 0.195, 0.118])
    for k in (2, 1, 4, 3):
        m = lab1 == k
        ax_a1.scatter(xs1[m], ys1[m], s=6.8, c=c_map[k], alpha=0.88, linewidths=0)
    _draw_scatter_badge(ax_a1, -0.5, -5.1, 1)
    _draw_scatter_badge(ax_a1, -0.6, 2.75, 2)
    _draw_scatter_badge(ax_a1, -4.1, 5.0, 3)
    _draw_scatter_badge(ax_a1, 2.4, -2.55, 4)
    ax_a1.set_xlim(-5.4, 3.6)
    ax_a1.set_ylim(-5.8, 5.8)
    ax_a1.axis("off")
    fig.text(0.025, 0.917, "工况甲 (M1)", rotation=90, ha="center", va="center", fontsize=8.0, color="#1A1A1A")

    cards1 = [
        (1, "簇A", theme["c_blue"], ["特征A1", "特征A2", "特征A3", "特征A4", "特征A5"]),
        (2, "簇B", theme["c_red"], ["特征B1", "特征B2", "特征B3", "特征B4", "特征B5"]),
        (3, "簇C", theme["c_orange"], ["特征C1", "特征C2", "特征C3", "特征C4", "特征C5"]),
        (4, "簇D", theme["c_green"], ["特征D1", "特征D2", "特征D3", "特征D4", "特征D5"]),
    ]
    _draw_feature_cards(fig, 0.240, 0.858, 0.172, 0.118, theme, cards1)

    # Panel B title + Row 1 colorbar + scatter
    fig.text(0.495, 0.985, "核心特征得分", ha="center", va="top", fontsize=8.5, color="#1A1A1A")
    cax1 = fig.add_axes([0.464, 0.952, 0.064, 0.008])
    grad = np.linspace(0, 1, 256).reshape(1, -1)
    cax1.imshow(grad, aspect="auto", cmap=theme["sig_cmap"])
    cax1.set_xticks([])
    cax1.set_yticks([])
    for sp in cax1.spines.values():
        sp.set_visible(False)
    fig.text(0.496, 0.962, "均值", ha="center", va="bottom", fontsize=6.6, color="#222222")
    fig.text(0.459, 0.956, "0.53", ha="right", va="center", fontsize=6.6, color="#222222")
    fig.text(0.533, 0.956, "4.65", ha="left", va="center", fontsize=6.6, color="#222222")

    ax_b1 = fig.add_axes([0.425, 0.858, 0.145, 0.088])
    sc1 = ax_b1.scatter(xs1, ys1, s=5.7, c=sig1, cmap=theme["sig_cmap"], vmin=0.53, vmax=4.65, alpha=0.9, linewidths=0)
    _ = sc1
    ax_b1.set_xlim(-5.4, 3.6)
    ax_b1.set_ylim(-5.8, 5.8)
    ax_b1.axis("off")

    # ---------------- Panel A & B Row 2 ----------------
    xs2, ys2, lab2, sig2 = _make_tsne_data_2(rng)
    ax_a2 = fig.add_axes([0.042, 0.728, 0.195, 0.118])
    for k in (2, 1, 4, 3):
        m = lab2 == k
        ax_a2.scatter(xs2[m], ys2[m], s=6.8, c=c_map[k], alpha=0.88, linewidths=0)
    _draw_scatter_badge(ax_a2, -0.35, 3.3, 1)
    _draw_scatter_badge(ax_a2, -2.55, -2.25, 2)
    _draw_scatter_badge(ax_a2, 2.75, 2.25, 3)
    _draw_scatter_badge(ax_a2, -4.45, 1.95, 4)
    # Corner axis arrows for tSNE-1 / tSNE-2
    ax_a2.annotate("", xy=(-2.8, -5.0), xytext=(-5.0, -5.0), arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.32", color="#111111", lw=0.85))
    ax_a2.annotate("", xy=(-5.0, -2.5), xytext=(-5.0, -5.0), arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.32", color="#111111", lw=0.85))
    ax_a2.text(-3.8, -5.65, "嵌入轴-1", ha="center", va="top", fontsize=6.6, color="#111111")
    ax_a2.text(-5.55, -3.75, "嵌入轴-2", ha="right", va="center", rotation=90, fontsize=6.6, color="#111111")
    ax_a2.set_xlim(-5.8, 3.9)
    ax_a2.set_ylim(-5.9, 4.4)
    ax_a2.axis("off")
    fig.text(0.025, 0.787, "工况乙 (M2)", rotation=90, ha="center", va="center", fontsize=8.0, color="#1A1A1A")

    cards2 = [
        (1, "簇A", theme["c_blue"], ["特征E1", "特征E2", "特征E3", "特征E4", "特征E5"]),
        (2, "簇B", theme["c_red"], ["特征F1", "特征F2", "特征F3", "特征F4", "特征F5"]),
        (3, "簇C", theme["c_orange"], ["特征G1", "特征G2", "特征G3", "特征G4", "特征G5"]),
        (4, "簇D", theme["c_green"], ["特征H1", "特征H2", "特征H3", "特征H4", "特征H5"]),
    ]
    _draw_feature_cards(fig, 0.240, 0.728, 0.172, 0.118, theme, cards2)

    cax2 = fig.add_axes([0.464, 0.830, 0.064, 0.008])
    cax2.imshow(grad, aspect="auto", cmap=theme["sig_cmap"])
    cax2.set_xticks([])
    cax2.set_yticks([])
    for sp in cax2.spines.values():
        sp.set_visible(False)
    fig.text(0.496, 0.840, "均值", ha="center", va="bottom", fontsize=6.6, color="#222222")
    fig.text(0.459, 0.834, "0.39", ha="right", va="center", fontsize=6.6, color="#222222")
    fig.text(0.533, 0.834, "4.03", ha="left", va="center", fontsize=6.6, color="#222222")

    ax_b2 = fig.add_axes([0.425, 0.728, 0.145, 0.095])
    ax_b2.scatter(xs2, ys2, s=5.7, c=sig2, cmap=theme["sig_cmap"], vmin=0.39, vmax=4.03, alpha=0.9, linewidths=0)
    ax_b2.set_xlim(-5.8, 3.9)
    ax_b2.set_ylim(-5.9, 4.4)
    ax_b2.axis("off")

    # ---------------- Panel C: Two columns of 5 violins + stacked bars ----------------
    # Shared legend at top right
    ax_cl = fig.add_axes([0.930, 0.960, 0.065, 0.025])
    ax_cl.axis("off")
    ax_cl.add_patch(Rectangle((0.02, 0.56), 0.16, 0.28, facecolor=theme["c_orange"], edgecolor="none"))
    ax_cl.text(0.24, 0.70, "已检出", ha="left", va="center", fontsize=6.6, color="#222222")
    ax_cl.add_patch(Rectangle((0.02, 0.14), 0.16, 0.28, facecolor=theme["c_gray_bar"], edgecolor="none"))
    ax_cl.text(0.24, 0.28, "未检出", ha="left", va="center", fontsize=6.6, color="#222222")

    col_specs = [
        dict(
            title="工况甲 (M1)",
            x0=0.625,
            n_text="150 样本",
            metrics=["指标C1", "指标C2", "指标C3", "指标C4", "指标C5"],
            yticks=[[0, 5, 10, 15]] * 5,
            ylims=[(-0.2, 15.6)] * 5,
            det=[82.7, 81.3, 98.0, 65.3, 84.0],
            vmeans=[10.5, 9.6, 11.5, 9.7, 10.4],
            vstds=[1.25, 1.4, 1.15, 1.55, 1.3],
        ),
        dict(
            title="工况乙 (M2)",
            x0=0.822,
            n_text="119 样本",
            metrics=["指标C2", "指标C1", "指标C3", "指标C6", "指标C7"],
            yticks=[[0, 5, 10, 15]] * 5,
            ylims=[(-0.2, 15.6)] * 5,
            det=[90.7, 82.3, 97.5, 84.0, 71.4],
            vmeans=[10.5, 9.6, 11.5, 9.7, 10.4],
            vstds=[1.25, 1.4, 1.15, 1.55, 1.3],
        ),
    ]
    g_colors = [theme["c_green"], theme["c_blue"], theme["c_red"], theme["c_orange"]]
    g_labels = ["簇D", "簇A", "簇B", "簇C"]
    row_ys = [0.916, 0.874, 0.832, 0.790, 0.748]
    vh = 0.036
    vw = 0.104

    for col in col_specs:
        fig.text(col["x0"] + vw * 0.5, 0.985, col["title"], ha="center", va="top", fontsize=7.8, color="#1A1A1A")
        fig.text(col["x0"] + vw + 0.022, 0.955, "簇C", ha="center", va="bottom", fontsize=7.0, color="#1A1A1A")
        fig.text(col["x0"] + vw + 0.022, 0.739, col["n_text"], ha="center", va="top", fontsize=6.6, color="#333333")

        for r in range(5):
            ax_v = fig.add_axes([col["x0"], row_ys[r], vw, vh])
            # Generate 4 groups: first 3 mostly near 0, 4th elevated
            data_g = []
            for gi in range(4):
                if gi < 3:
                    vals = np.abs(rng.normal(0.0, 0.22 if gi == 1 else 0.12, 80))
                    # occasional small upper tail
                    if r == 2 and gi == 1:
                        vals[:8] = rng.uniform(1.5, 3.6, 8)
                    elif r == 1 and gi == 2:
                        vals[:6] = rng.uniform(1.2, 3.4, 6)
                else:
                    n_det = int(120 * col["det"][r] / 100.0)
                    vals_hi = np.clip(rng.normal(col["vmeans"][r], col["vstds"][r], n_det), 0.7, col["ylims"][r][1] - 0.15)
                    vals_lo = np.zeros(120 - n_det)
                    vals = np.concatenate([vals_lo, vals_hi])
                if gi < 3:
                    vals[0] = rng.uniform(8.7, 13.4)
                data_g.append(vals)

            parts = ax_v.violinplot(data_g, positions=[0, 1, 2, 3], widths=0.62, bw_method=0.19, showmeans=False, showextrema=False, showmedians=False)
            for gi, body in enumerate(parts["bodies"]):
                body.set_facecolor(g_colors[gi])
                body.set_edgecolor("#222222")
                body.set_linewidth(0.55)
                body.set_alpha(0.95)
            # Subtle median tick inside violins
            for gi, vals in enumerate(data_g):
                if gi == 3:
                    med = np.median(vals[vals > 0.1]) if np.any(vals > 0.1) else 0
                    ax_v.plot([gi - 0.18, gi + 0.18], [med, med], color="#222222", lw=0.65)
                else:
                    ax_v.plot([gi - 0.22, gi + 0.22], [0.0, 0.0], color=g_colors[gi], lw=1.0)

            ax_v.set_ylim(*col["ylims"][r])
            ax_v.set_xlim(-0.55, 3.55)
            ax_v.set_yticks(col["yticks"][r])
            ax_v.tick_params(axis="y", labelsize=6.0, length=2.0, pad=1.5)
            ax_v.set_xticks([0, 1, 2, 3])
            if r == 4:
                ax_v.set_xticklabels(g_labels, fontsize=6.5, rotation=45, ha="right")
                ax_v.tick_params(axis="x", length=2.0, pad=1)
            else:
                ax_v.set_xticklabels([])
                ax_v.tick_params(axis="x", length=0)
            ax_v.spines["top"].set_visible(False)
            ax_v.spines["right"].set_visible(False)
            ax_v.spines["left"].set_linewidth(0.65)
            ax_v.spines["bottom"].set_linewidth(0.65)
            ax_v.set_ylabel(col["metrics"][r], fontsize=6.6, labelpad=3, color="#1A1A1A", fontstyle="italic")

            # Stacked percentage bar right next to violin
            ax_b = fig.add_axes([col["x0"] + vw + 0.008, row_ys[r] + 0.003, 0.015, vh - 0.006])
            det_p = col["det"][r] / 100.0
            und_p = 1.0 - det_p
            ax_b.bar([0], [und_p], bottom=0, width=0.85, color=theme["c_gray_bar"], edgecolor="none")
            ax_b.bar([0], [det_p], bottom=und_p, width=0.85, color=theme["c_orange"], edgecolor="none")
            ax_b.set_xlim(-0.5, 0.5)
            ax_b.set_ylim(0, 1)
            ax_b.axis("off")
            fig.text(col["x0"] + vw + 0.025, row_ys[r] + vh * 0.68, f"{col['det'][r]:.1f}%", fontsize=5.8, color=theme["c_orange"], ha="left", va="center")
            fig.text(col["x0"] + vw + 0.025, row_ys[r] + vh * 0.25, f"{100.0 - col['det'][r]:.1f}%", fontsize=5.8, color="#666666", ha="left", va="center")


def _draw_node_icon(ax, cx, cy, color_dot, scale=1.0):
    """Abstract sensor-node schematic replacing animal silhouette."""
    body = Ellipse((cx, cy), 10.5 * scale, 6.2 * scale, facecolor="#FFFFFF", edgecolor="#1A1A1A", linewidth=0.95)
    ax.add_patch(body)
    # Two small outer receiver arcs/loops
    ax.add_patch(Circle((cx - 4.4 * scale, cy + 2.3 * scale), 1.45 * scale, facecolor="#FFFFFF", edgecolor="#1A1A1A", linewidth=0.85))
    ax.add_patch(Circle((cx + 4.4 * scale, cy + 2.3 * scale), 1.45 * scale, facecolor="#FFFFFF", edgecolor="#1A1A1A", linewidth=0.85))
    # Inner star-shaped active signal node
    n_rays = 7
    for i in range(n_rays):
        ang = 2 * np.pi * i / n_rays
        dx = 2.5 * scale * np.cos(ang)
        dy = 1.9 * scale * np.sin(ang)
        ax.plot([cx, cx + dx], [cy, cy + dy], color=color_dot, lw=1.05, solid_capstyle="round")
    ax.add_patch(Circle((cx, cy), 1.15 * scale, facecolor=color_dot, edgecolor="none", zorder=5))
    # Bottom small anchor dots
    ax.plot([cx - 3.6 * scale, cx + 3.6 * scale], [cy - 3.1 * scale, cy - 3.1 * scale], "o", color="#1A1A1A", markersize=2.2)


def _draw_scissor_icon(ax, cx, cy):
    """Pure matplotlib scissor graphic."""
    ax.add_patch(Circle((cx - 1.3, cy + 2.5), 1.15, facecolor="none", edgecolor="#222222", lw=0.85))
    ax.add_patch(Circle((cx + 1.3, cy + 2.5), 1.15, facecolor="none", edgecolor="#222222", lw=0.85))
    ax.plot([cx - 0.8, cx + 1.5], [cy + 1.5, cy - 3.0], color="#222222", lw=0.95)
    ax.plot([cx + 0.8, cx - 1.5], [cy + 1.5, cy - 3.0], color="#222222", lw=0.95)
    ax.add_patch(Circle((cx, cy - 0.4), 0.35, facecolor="#222222", edgecolor="none"))


def _draw_box_node(ax, x, y, w, h, fc, ec, text, tc="#111111", fs=6.4, fw="normal"):
    rect = Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, linewidth=0.75, zorder=2.5)
    ax.add_patch(rect)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=tc, fontweight=fw)


def _build_panel_d(fig, theme):
    _draw_panel_label(fig, 0.010, 0.708, "D")
    ax = fig.add_axes([0.015, 0.542, 0.425, 0.160])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    # Top branch 1
    ax.plot([4, 48], [82, 82], color="#222222", lw=1.0)
    ax.plot([10, 10, 15], [82, 91, 91], color="#222222", lw=0.9)
    ax.annotate("", xy=(17, 91), xytext=(14.5, 91), arrowprops=dict(arrowstyle="-|>,head_width=0.18,head_length=0.25", color="#222222", lw=0.8))
    _draw_box_node(ax, 5, 76, 15, 12, theme["c_flow_b"], "#1E4773", "模块A", tc="#FFFFFF", fs=6.8, fw="bold")
    _draw_box_node(ax, 23, 76, 22, 12, "#A8A8A8", "#555555", "触发器", tc="#1A1A1A", fs=6.4)
    ax.text(10, 66.5, "或", ha="center", va="center", fontsize=7.6, fontweight="bold", color="#111111")

    # Top branch 2
    ax.plot([4, 48], [55, 55], color="#222222", lw=1.0)
    ax.plot([10, 10, 15], [55, 63, 63], color="#222222", lw=0.9)
    ax.annotate("", xy=(17, 63), xytext=(14.5, 63), arrowprops=dict(arrowstyle="-|>,head_width=0.18,head_length=0.25", color="#222222", lw=0.8))
    _draw_box_node(ax, 5, 49, 15, 12, _tint(theme["c_flow_b"], 0.45), "#3A6FA3", "模块B", tc="#111111", fs=6.8, fw="bold")
    _draw_box_node(ax, 23, 49, 22, 12, "#A8A8A8", "#555555", "触发器", tc="#1A1A1A", fs=6.4)

    # Connecting arrows to right schematic outputs
    ax.annotate("", xy=(75, 78), xytext=(49, 82), arrowprops=dict(arrowstyle="->,head_width=0.22,head_length=0.3", color="#222222", lw=0.85))
    ax.annotate("", xy=(75, 44), xytext=(49, 55), arrowprops=dict(arrowstyle="->,head_width=0.22,head_length=0.3", color="#222222", lw=0.85))
    ax.annotate("", xy=(76, 62), xytext=(32, 39), arrowprops=dict(arrowstyle="->,head_width=0.20,head_length=0.28", color="#222222", lw=0.75))
    ax.annotate("", xy=(76, 26), xytext=(69, 12), arrowprops=dict(arrowstyle="->,head_width=0.20,head_length=0.28", color="#222222", lw=0.75))

    # Right top output node (mode I)
    ax.text(85.5, 92, "高亮标记", ha="center", va="center", fontsize=7.0, fontweight="bold", color=theme["c_exp_r"])
    ax.text(85.5, 83.5, "簇C 激活", ha="center", va="center", fontsize=6.8, fontweight="bold", color=theme["c_exp_r"])
    _draw_node_icon(ax, 85.5, 69, theme["c_orange"], scale=1.22)
    ax.text(85.5, 56, "模式I", ha="center", va="center", fontsize=7.2, color="#1A1A1A")

    # Right bottom output node (mode II)
    ax.text(85.5, 46, "高亮标记", ha="center", va="center", fontsize=7.0, fontweight="bold", color=theme["c_exp_r"])
    ax.text(85.5, 37.5, "簇A 激活", ha="center", va="center", fontsize=6.8, fontweight="bold", color=theme["c_exp_r"])
    _draw_node_icon(ax, 85.5, 22, theme["c_flow_b"], scale=1.22)
    ax.text(85.5, 9, "模式II", ha="center", va="center", fontsize=7.2, color="#1A1A1A")

    # X symbol + scissor between upper and lower tracks
    ax.text(5.5, 42, "X", ha="center", va="center", fontsize=9.0, fontweight="bold", color="#111111")
    ax.plot([22, 26], [47, 36], color="#333333", lw=0.75, ls="--")
    ax.plot([36, 33], [47, 36], color="#333333", lw=0.75, ls="--")
    _draw_scissor_icon(ax, 30.5, 39)

    # Conditional track (middle)
    ax.plot([2, 68], [29, 29], color="#222222", lw=0.95)
    ax.plot([7, 7, 11], [29, 36, 36], color="#222222", lw=0.85)
    ax.annotate("", xy=(13, 36), xytext=(10.5, 36), arrowprops=dict(arrowstyle="-|>,head_width=0.18,head_length=0.25", color="#222222", lw=0.8))
    _draw_box_node(ax, 3, 23, 12.5, 11.5, theme["c_d_track"], "#6E1035", "核心轨", tc="#FFFFFF", fs=5.8, fw="bold")
    # Black triangle 1
    ax.add_patch(Polygon([[18, 25], [18, 33], [21.5, 29]], facecolor="#111111", edgecolor="none"))
    _draw_box_node(ax, 22.5, 23, 11.5, 11.5, "#111111", "#111111", "阻断", tc="#FFFFFF", fs=5.8, fw="bold")
    # Black triangle 2
    ax.add_patch(Polygon([[35, 25], [35, 33], [38.5, 29]], facecolor="#111111", edgecolor="none"))
    _draw_box_node(ax, 39.5, 23, 8.5, 11.5, _tint(theme["c_d_mid"], 0.35), "#A66A14", "连接", tc="#111111", fs=5.6)
    _draw_box_node(ax, 49, 23, 7.5, 11.5, theme["c_flow_b"], "#1E4773", "映射", tc="#FFFFFF", fs=5.6)
    _draw_box_node(ax, 57.5, 23, 10.5, 11.5, theme["c_d_acc"], "#5A0D0E", "标记端", tc="#FFFFFF", fs=5.6)
    _draw_box_node(ax, 68.5, 24.5, 7.2, 8.5, "#B5B5B5", "#666666", "终止", tc="#1A1A1A", fs=5.0)

    # Dashed splice lines
    ax.plot([17.5, 17.5], [22.5, 13.5], color="#333333", lw=0.7, ls="--")
    ax.plot([36.5, 17.5], [22.5, 13.5], color="#333333", lw=0.7, ls="--")

    # Activated track (bottom)
    ax.plot([2, 54], [8, 8], color="#222222", lw=0.95)
    ax.plot([7, 7, 11], [8, 15, 15], color="#222222", lw=0.85)
    ax.annotate("", xy=(13, 15), xytext=(10.5, 15), arrowprops=dict(arrowstyle="-|>,head_width=0.18,head_length=0.25", color="#222222", lw=0.8))
    _draw_box_node(ax, 3, 2, 12.5, 11.5, theme["c_d_track"], "#6E1035", "核心轨", tc="#FFFFFF", fs=5.8, fw="bold")
    _draw_box_node(ax, 19.5, 2, 8.5, 11.5, _tint(theme["c_d_mid"], 0.35), "#A66A14", "连接", tc="#111111", fs=5.6)
    _draw_box_node(ax, 29, 2, 7.5, 11.5, theme["c_flow_b"], "#1E4773", "映射", tc="#FFFFFF", fs=5.6)
    _draw_box_node(ax, 37.5, 2, 10.5, 11.5, theme["c_d_acc"], "#5A0D0E", "标记端", tc="#FFFFFF", fs=5.6)
    _draw_box_node(ax, 49, 3.5, 7.2, 8.5, "#B5B5B5", "#666666", "终止", tc="#1A1A1A", fs=5.0)


def _build_panel_e(fig, rng, theme):
    _draw_panel_label(fig, 0.448, 0.708, "E")
    _draw_banner(fig, 0.478, 0.684, 0.105, 0.018, "表层域甲", theme["c_banner"], fontsize=7.6)

    # Left gating contour: 通道C1 vs 通道M
    ax_e0 = fig.add_axes([0.480, 0.578, 0.095, 0.088])
    x_bg = np.concatenate([rng.normal(2.2, 0.7, 300), rng.normal(4.8, 0.65, 260), rng.normal(7.0, 0.7, 220)])
    y_bg = np.concatenate([rng.normal(3.0, 0.9, 300), rng.normal(5.3, 0.7, 260), rng.normal(3.2, 0.85, 220)])
    _draw_contour_2d(ax_e0, x_bg, y_bg, (0, 9.5), (0, 9.5), color=theme["contour_tint"], levels=8, scatter_n=120, rng=rng, alpha_pts=0.32)
    ax_e0.add_patch(Ellipse((4.8, 6.2), 2.5, 2.2, angle=-20, facecolor="none", edgecolor="#111111", lw=0.85))
    ax_e0.add_patch(Ellipse((7.2, 3.8), 2.4, 2.1, angle=-25, facecolor="none", edgecolor="#111111", lw=0.85))
    ax_e0.text(3.7, 7.8, "稳态组 0.2%", fontsize=5.8, ha="center", va="bottom", color="#111111")
    ax_e0.text(6.8, 1.5, "迁移组 1.2%", fontsize=5.8, ha="center", va="top", color="#111111")
    ax_e0.set_xticks([])
    ax_e0.set_yticks([])
    ax_e0.set_xlabel("通道M", fontsize=6.8, labelpad=3)
    ax_e0.set_ylabel("通道C1", fontsize=6.8, labelpad=3)
    _clean_box_ax(ax_e0)

    # Connector arrows to middle 2 gating plots
    ax_ar = fig.add_axes([0.573, 0.562, 0.021, 0.130])
    ax_ar.set_xlim(0, 1)
    ax_ar.set_ylim(0, 1)
    ax_ar.axis("off")
    ax_ar.annotate("", xy=(0.95, 0.78), xytext=(0.05, 0.52), arrowprops=dict(arrowstyle="->,head_width=0.16,head_length=0.22", color="#333333", lw=0.75))
    ax_ar.annotate("", xy=(0.95, 0.22), xytext=(0.05, 0.42), arrowprops=dict(arrowstyle="->,head_width=0.16,head_length=0.22", color="#333333", lw=0.75))

    # Middle top: 迁移组
    ax_e1 = fig.add_axes([0.614, 0.636, 0.068, 0.053])
    xm = np.concatenate([rng.normal(2.2, 0.6, 150), rng.normal(6.3, 0.9, 320)])
    ym = np.concatenate([rng.normal(6.0, 0.8, 150), rng.normal(2.6, 0.75, 320)])
    _draw_contour_2d(ax_e1, xm, ym, (0, 9.5), (0, 9.5), color=theme["contour_tint"], levels=6, scatter_n=60, rng=rng, alpha_pts=0.25)
    ax_e1.add_patch(Rectangle((0.8, 4.6), 2.8, 3.6, facecolor="none", edgecolor="#111111", lw=0.75))
    ax_e1.add_patch(Rectangle((4.0, 0.9), 4.8, 3.3, facecolor="none", edgecolor="#111111", lw=0.75))
    ax_e1.text(4.2, 8.35, "子集A 6.0%", fontsize=5.3, ha="center", va="bottom", color="#111111")
    ax_e1.text(5.0, 0.08, "子集B 58.1%", fontsize=5.3, ha="center", va="bottom", color="#111111")
    ax_e1.set_title("迁移组", fontsize=6.6, pad=4)
    ax_e1.set_xticks([])
    ax_e1.set_yticks([])
    ax_e1.set_xlabel("通道B", fontsize=6.2, labelpad=2)
    ax_e1.set_ylabel("通道X", fontsize=6.2, labelpad=2)
    _clean_box_ax(ax_e1)

    # Middle bottom: 稳态组
    ax_e2 = fig.add_axes([0.614, 0.551, 0.068, 0.053])
    xr = np.concatenate([rng.normal(2.5, 0.65, 220), rng.normal(6.2, 0.85, 280)])
    yr = np.concatenate([rng.normal(6.3, 0.85, 220), rng.normal(2.7, 0.75, 280)])
    _draw_contour_2d(ax_e2, xr, yr, (0, 9.5), (0, 9.5), color=theme["contour_tint"], levels=6, scatter_n=60, rng=rng, alpha_pts=0.25)
    ax_e2.add_patch(Rectangle((0.9, 4.7), 3.1, 3.6, facecolor="none", edgecolor="#111111", lw=0.75))
    ax_e2.add_patch(Rectangle((4.1, 0.9), 4.7, 3.3, facecolor="none", edgecolor="#111111", lw=0.75))
    ax_e2.text(4.2, 8.35, "子集A 33.9%", fontsize=5.3, ha="center", va="bottom", color="#111111")
    ax_e2.text(5.0, 0.08, "子集B 45.5%", fontsize=5.3, ha="center", va="bottom", color="#111111")
    ax_e2.set_title("稳态组", fontsize=6.6, pad=4)
    ax_e2.set_xticks([])
    ax_e2.set_yticks([])
    ax_e2.set_xlabel("通道B", fontsize=6.2, labelpad=2)
    ax_e2.set_ylabel("通道X", fontsize=6.2, labelpad=2)
    _clean_box_ax(ax_e2)

    # Arrows from gating boxes to 4 histograms
    ax_ar2 = fig.add_axes([0.683, 0.556, 0.026, 0.132])
    ax_ar2.set_xlim(0, 1)
    ax_ar2.set_ylim(0, 1)
    ax_ar2.axis("off")
    ax_ar2.annotate("", xy=(0.92, 0.87), xytext=(0.02, 0.80), arrowprops=dict(arrowstyle="->,head_width=0.14,head_length=0.20", color="#333333", lw=0.65))
    ax_ar2.annotate("", xy=(0.92, 0.62), xytext=(0.02, 0.66), arrowprops=dict(arrowstyle="->,head_width=0.14,head_length=0.20", color="#333333", lw=0.65))
    ax_ar2.annotate("", xy=(0.92, 0.37), xytext=(0.02, 0.32), arrowprops=dict(arrowstyle="->,head_width=0.14,head_length=0.20", color="#333333", lw=0.65))
    ax_ar2.annotate("", xy=(0.92, 0.12), xytext=(0.02, 0.15), arrowprops=dict(arrowstyle="->,head_width=0.14,head_length=0.20", color="#333333", lw=0.65))

    # 4 normalized histograms
    hist_specs = [
        ("97.8%", "0.06%", 7.2, 0.9, 1.0),
        ("96.8%", "0.04%", 7.0, 0.85, 0.96),
        ("6.85%", "0.04%", 2.8, 0.7, 0.25),
        ("5.23%", "0.04%", 2.6, 0.65, 0.22),
    ]
    xs_h = np.linspace(0, 10, 200)
    for i, (p_hi, p_lo, mu_r, sd_r, amp_r) in enumerate(hist_specs):
        hy = 0.656 - i * 0.032
        ax_h = fig.add_axes([0.730, hy, 0.074, 0.029])
        y_ctrl = 0.50 * np.exp(-0.5 * ((xs_h - 1.9) / 0.52) ** 2)
        y_exp = 0.5 * amp_r * np.exp(-0.5 * ((xs_h - mu_r) / sd_r) ** 2)
        ax_h.fill_between(xs_h, 0, y_ctrl, color=theme["c_ctrl"], alpha=0.82, lw=0)
        ax_h.fill_between(xs_h, 0.58, 0.58 + y_exp, color=theme["c_exp_r"], alpha=0.85, lw=0)
        ax_h.plot(xs_h, y_ctrl, color="#555555", lw=0.45)
        ax_h.plot(xs_h, 0.58 + y_exp, color="#7A1111", lw=0.45)
        ax_h.text(0.44 if i >= 2 else 0.05, 0.95, p_hi, transform=ax_h.transAxes, fontsize=5.2, color="#1A1A1A", ha="left", va="top")
        ax_h.text(0.96, 0.09, p_lo, transform=ax_h.transAxes, fontsize=5.0, color="#444444", ha="right", va="bottom")
        ax_h.set_xlim(0, 10)
        ax_h.set_ylim(0, 1.15)
        ax_h.set_xticks([])
        ax_h.set_yticks([])
        _clean_box_ax(ax_h)
        if i == 3:
            ax_h.set_xlabel("标记值", fontsize=6.4, labelpad=2)
    fig.text(0.720, 0.620, "归一化峰值", rotation=90, ha="center", va="center", fontsize=6.6, color="#1A1A1A")

    # Right summary scatter plot
    ax_es = fig.add_axes([0.855, 0.580, 0.128, 0.106])
    cats = ["稳态-A", "迁移-A", "稳态-B", "迁移-B"]
    ctrl_vals = [
        rng.uniform(0.0, 0.5, 4),
        rng.uniform(0.0, 0.8, 4),
        rng.uniform(0.0, 0.6, 4),
        rng.uniform(0.0, 0.5, 4),
    ]
    exp_vals = [
        np.array([1.2, 2.4, 3.8, 5.1]),
        np.array([96.2, 97.4, 98.1, 96.8]),
        np.array([1.5, 3.0, 4.9, 6.2]),
        np.array([92.4, 95.8, 97.6, 98.3]),
    ]
    for ci in range(4):
        jit_c = rng.uniform(-0.14, 0.14, 4)
        jit_e = rng.uniform(-0.14, 0.14, 4)
        ax_es.scatter(np.full(4, ci - 0.18) + jit_c, ctrl_vals[ci], s=22, color=theme["c_ctrl"], edgecolor="#222222", linewidth=0.55, zorder=4)
        ax_es.scatter(np.full(4, ci + 0.18) + jit_e, exp_vals[ci], s=22, color=theme["c_exp_r"], edgecolor="#222222", linewidth=0.55, zorder=4)
    ax_es.set_xlim(-0.55, 3.55)
    ax_es.set_ylim(-5, 108)
    ax_es.set_xticks([0, 1, 2, 3])
    ax_es.set_xticklabels(cats, rotation=40, ha="right", fontsize=6.2)
    ax_es.set_yticks([0, 20, 40, 60, 80, 100])
    ax_es.set_ylabel("% 标记占比", fontsize=6.8, labelpad=2)
    _clean_box_ax(ax_es)
    h_ctrl = plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=theme["c_ctrl"], markeredgecolor="#222222", markeredgewidth=0.6, markersize=5.2, label="对照")
    h_exp = plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=theme["c_exp_r"], markeredgecolor="#222222", markeredgewidth=0.6, markersize=5.2, label="模式I")
    ax_es.legend(handles=[h_ctrl, h_exp], loc="lower center", bbox_to_anchor=(0.48, 1.02), ncol=2, frameon=False, fontsize=6.5, handletextpad=0.3, columnspacing=0.8)


def _build_panel_f(fig, rng, theme):
    _draw_panel_label(fig, 0.010, 0.530, "F")
    _draw_banner(fig, 0.068, 0.506, 0.214, 0.018, "表层域甲", theme["c_banner"], fontsize=7.6)

    fig.text(0.118, 0.494, "稳态组", ha="center", va="center", fontsize=7.0, color="#1A1A1A")
    fig.text(0.228, 0.494, "迁移组", ha="center", va="center", fontsize=7.0, color="#1A1A1A")

    specs = [
        # row 0 (blue, 子集A)
        (0.070, 0.422, theme["c_flow_b"], 2.3, 2.0, 0.65, 0.65, "1.4%"),
        (0.180, 0.422, theme["c_flow_b"], 6.6, 6.2, 0.55, 1.05, "94.4%"),
        # row 1 (red, 子集B)
        (0.070, 0.354, theme["c_flow_r"], 2.4, 2.1, 0.65, 0.65, "2.9%"),
        (0.180, 0.354, theme["c_flow_r"], 6.6, 5.2, 0.55, 1.15, "92.5%"),
    ]
    for idx, (x0, y0, col, mx, my, sx, sy, pct) in enumerate(specs):
        ax = fig.add_axes([x0, y0, 0.098, 0.060])
        xs = rng.normal(mx, sx, 420)
        ys = rng.normal(my, sy, 420)
        if idx in (1, 3):
            # small residual dots near left
            xs = np.concatenate([xs, rng.uniform(1.0, 4.5, 18)])
            ys = np.concatenate([ys, rng.uniform(2.0, 6.5, 18)])
        _draw_contour_2d(ax, xs, ys, (0, 9.2), (0, 9.2), color=col, fill_tint=col, levels=7, scatter_n=25 if idx in (1, 3) else 8, rng=rng, alpha_pts=0.55)
        ax.add_patch(Rectangle((4.5, 2.1), 4.0, 6.4, facecolor="none", edgecolor="#1A1A1A", lw=0.75))
        ax.text(8.1, 2.5, pct, ha="right", va="bottom", fontsize=6.0, color="#1A1A1A")
        ax.set_xticks([])
        ax.set_yticks([])
        _clean_box_ax(ax)
        if idx == 2:
            ax.set_xlabel("标记值", fontsize=6.8, labelpad=3)
            ax.set_ylabel("通道R", fontsize=6.8, labelpad=3)
        elif idx == 0:
            ax.set_ylabel("通道R", fontsize=6.8, labelpad=3)
        elif idx == 3:
            ax.set_xlabel("标记值", fontsize=6.8, labelpad=3)

    # Vertical color bars on right of Panel F
    for y0, col, lbl in [(0.422, theme["c_flow_b"], "子集A"), (0.354, theme["c_flow_r"], "子集B")]:
        ax_cb = fig.add_axes([0.285, y0, 0.008, 0.060])
        ax_cb.add_patch(Rectangle((0, 0), 1, 1, facecolor=col, edgecolor="none", transform=ax_cb.transAxes))
        ax_cb.axis("off")
        fig.text(0.300, y0 + 0.030, lbl, ha="left", va="center", fontsize=6.8, color="#1A1A1A")


def _build_panel_g(fig, rng, theme):
    _draw_panel_label(fig, 0.348, 0.530, "G")
    _draw_banner(fig, 0.382, 0.506, 0.214, 0.018, "外围域乙", theme["c_banner"], fontsize=7.6)

    # Gating 1
    ax_g0 = fig.add_axes([0.384, 0.402, 0.092, 0.080])
    xb = np.concatenate([rng.normal(2.5, 0.7, 280), rng.normal(6.0, 0.9, 260)])
    yb = np.concatenate([rng.normal(3.2, 0.85, 280), rng.normal(5.0, 0.95, 260)])
    _draw_contour_2d(ax_g0, xb, yb, (0, 9.5), (0, 9.5), color=theme["contour_tint"], levels=8, scatter_n=85, rng=rng, alpha_pts=0.28)
    ax_g0.add_patch(Ellipse((5.8, 5.1), 2.5, 2.3, angle=-18, facecolor="none", edgecolor="#111111", lw=0.85))
    ax_g0.text(5.7, 6.7, "主簇 1.3%", ha="center", va="bottom", fontsize=5.8, color="#111111")
    ax_g0.set_xticks([])
    ax_g0.set_yticks([])
    ax_g0.set_xlabel("通道M", fontsize=6.8, labelpad=3)
    ax_g0.set_ylabel("通道C1", fontsize=6.8, labelpad=3)
    _clean_box_ax(ax_g0)

    # Arrow 1
    ax_ga1 = fig.add_axes([0.475, 0.432, 0.013, 0.020])
    ax_ga1.axis("off")
    ax_ga1.annotate("", xy=(0.95, 0.5), xytext=(0.05, 0.5), arrowprops=dict(arrowstyle="->,head_width=0.18,head_length=0.22", color="#333333", lw=0.75))

    # Gating 2
    ax_g1 = fig.add_axes([0.504, 0.402, 0.092, 0.080])
    xc = np.concatenate([rng.normal(2.5, 0.65, 260), rng.normal(6.3, 0.85, 280)])
    yc = np.concatenate([rng.normal(5.8, 0.85, 260), rng.normal(2.8, 0.75, 280)])
    _draw_contour_2d(ax_g1, xc, yc, (0, 9.5), (0, 9.5), color=theme["contour_tint"], levels=8, scatter_n=85, rng=rng, alpha_pts=0.28)
    ax_g1.add_patch(Rectangle((1.1, 4.1), 2.8, 3.8, facecolor="none", edgecolor="#111111", lw=0.8))
    ax_g1.add_patch(Rectangle((4.2, 1.0), 4.6, 3.2, facecolor="none", edgecolor="#111111", lw=0.8))
    ax_g1.text(4.0, 8.2, "子集A 43.4%", ha="center", va="bottom", fontsize=5.6, color="#111111")
    ax_g1.text(6.5, 0.35, "子集B 42.4%", ha="center", va="bottom", fontsize=5.6, color="#111111")
    ax_g1.set_xticks([])
    ax_g1.set_yticks([])
    ax_g1.set_xlabel("通道B", fontsize=6.8, labelpad=3)
    ax_g1.set_ylabel("通道X", fontsize=6.8, labelpad=3)
    _clean_box_ax(ax_g1)

    # Split arrow to 2 contour plots
    ax_ga2 = fig.add_axes([0.596, 0.382, 0.033, 0.118])
    ax_ga2.set_xlim(0, 1)
    ax_ga2.set_ylim(0, 1)
    ax_ga2.axis("off")
    ax_ga2.annotate("", xy=(0.95, 0.80), xytext=(0.05, 0.62), arrowprops=dict(arrowstyle="->,head_width=0.16,head_length=0.22", color="#333333", lw=0.75))
    ax_ga2.annotate("", xy=(0.95, 0.22), xytext=(0.05, 0.36), arrowprops=dict(arrowstyle="->,head_width=0.16,head_length=0.22", color="#333333", lw=0.75))

    # Top: 子集A
    ax_g2 = fig.add_axes([0.648, 0.442, 0.088, 0.068])
    x1 = np.concatenate([rng.normal(2.2, 0.55, 300), rng.normal(6.3, 0.7, 90)])
    y1 = np.concatenate([rng.normal(4.8, 0.9, 300), rng.normal(6.8, 0.75, 90)])
    _draw_contour_2d(ax_g2, x1, y1, (0, 9.5), (0, 9.5), color=theme["c_flow_b"], fill_tint=theme["c_flow_b"], levels=7)
    ax_g2.add_patch(Ellipse((6.3, 6.8), 2.5, 2.2, facecolor="none", edgecolor="#111111", lw=0.8))
    ax_g2.text(6.6, 5.2, "18.4%", ha="center", va="top", fontsize=6.0, color="#1A1A1A")
    ax_g2.set_xticks([])
    ax_g2.set_yticks([])
    ax_g2.set_ylabel("通道M", fontsize=6.6, labelpad=3)
    _clean_box_ax(ax_g2)

    # Bottom: 子集B
    ax_g3 = fig.add_axes([0.648, 0.360, 0.088, 0.068])
    x2 = np.concatenate([rng.normal(2.2, 0.55, 320), rng.normal(6.2, 0.65, 65)])
    y2 = np.concatenate([rng.normal(4.6, 0.9, 320), rng.normal(6.7, 0.7, 65)])
    _draw_contour_2d(ax_g3, x2, y2, (0, 9.5), (0, 9.5), color=theme["c_flow_r"], fill_tint=theme["c_flow_r"], levels=7)
    ax_g3.add_patch(Ellipse((6.2, 6.7), 2.5, 2.2, facecolor="none", edgecolor="#111111", lw=0.8))
    ax_g3.text(6.6, 5.1, "11.1%", ha="center", va="top", fontsize=6.0, color="#1A1A1A")
    ax_g3.set_xticks([])
    ax_g3.set_yticks([])
    ax_g3.set_xlabel("标记值", fontsize=6.6, labelpad=3)
    ax_g3.set_ylabel("通道M", fontsize=6.6, labelpad=3)
    _clean_box_ax(ax_g3)

    for y0, col, lbl in [(0.442, theme["c_flow_b"], "子集A"), (0.360, theme["c_flow_r"], "子集B")]:
        ax_cb = fig.add_axes([0.742, y0, 0.008, 0.068])
        ax_cb.add_patch(Rectangle((0, 0), 1, 1, facecolor=col, edgecolor="none", transform=ax_cb.transAxes))
        ax_cb.axis("off")
        fig.text(0.757, y0 + 0.034, lbl, ha="left", va="center", fontsize=6.8, color="#1A1A1A")

    # Right scatter summary
    ax_gs = fig.add_axes([0.858, 0.372, 0.120, 0.116])
    vals_c = [rng.uniform(0.0, 0.5, 4), rng.uniform(0.0, 0.4, 4)]
    vals_e = [np.array([16.8, 18.2, 24.5, 31.8]), np.array([7.5, 8.8, 11.4, 13.6])]
    for ci in range(2):
        ax_gs.scatter(np.full(4, ci - 0.18) + rng.uniform(-0.1, 0.1, 4), vals_c[ci], s=26, color=theme["c_ctrl"], edgecolor="#222222", lw=0.6, zorder=4)
        ax_gs.scatter(np.full(4, ci + 0.18) + rng.uniform(-0.1, 0.1, 4), vals_e[ci], s=26, color=theme["c_exp_r"], edgecolor="#222222", lw=0.6, zorder=4)
    ax_gs.set_xlim(-0.55, 1.55)
    ax_gs.set_ylim(-2.5, 52)
    ax_gs.set_xticks([0, 1])
    ax_gs.set_xticklabels(["子集A", "子集B"], rotation=35, ha="right", fontsize=6.8)
    ax_gs.set_yticks([0, 10, 20, 30, 40, 50])
    ax_gs.set_ylabel("% 标记占比", fontsize=6.8, labelpad=2)
    _clean_box_ax(ax_gs)
    h_ctrl = plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=theme["c_ctrl"], markeredgecolor="#222222", markeredgewidth=0.6, markersize=5.2, label="对照")
    h_exp = plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=theme["c_exp_r"], markeredgecolor="#222222", markeredgewidth=0.6, markersize=5.2, label="模式I")
    ax_gs.legend(handles=[h_ctrl, h_exp], loc="lower center", bbox_to_anchor=(0.45, 1.03), ncol=1, frameon=False, fontsize=6.5, handletextpad=0.3)


def _build_panel_h(fig, rng, theme):
    _draw_panel_label(fig, 0.010, 0.336, "H")
    _draw_banner(fig, 0.052, 0.308, 0.095, 0.018, "目标域", theme["c_banner"], fontsize=7.6)

    ax_h0 = fig.add_axes([0.052, 0.214, 0.095, 0.080])
    xt = np.concatenate([rng.normal(2.7, 0.65, 140), rng.normal(6.3, 0.9, 440)])
    yt = np.concatenate([rng.normal(5.8, 0.85, 140), rng.normal(2.7, 0.75, 440)])
    _draw_contour_2d(ax_h0, xt, yt, (0, 9.5), (0, 9.5), color=theme["contour_tint"], levels=8, scatter_n=80, rng=rng, alpha_pts=0.3)
    ax_h0.add_patch(Rectangle((1.2, 4.1), 2.9, 3.8, facecolor="none", edgecolor="#111111", lw=0.8))
    ax_h0.add_patch(Rectangle((4.3, 0.9), 4.6, 3.5, facecolor="none", edgecolor="#111111", lw=0.8))
    ax_h0.text(3.2, 8.2, "子集A 11.0%", ha="center", va="bottom", fontsize=5.6, color="#111111")
    ax_h0.text(6.6, 4.65, "子集B\n78.8%", ha="center", va="bottom", fontsize=5.5, color="#111111", linespacing=1.0)
    ax_h0.set_xticks([])
    ax_h0.set_yticks([])
    ax_h0.set_xlabel("通道B", fontsize=6.6, labelpad=3)
    ax_h0.set_ylabel("通道X", fontsize=6.6, labelpad=3)
    _clean_box_ax(ax_h0)

    # Arrows to dual-population contours
    ax_ha = fig.add_axes([0.148, 0.195, 0.033, 0.118])
    ax_ha.set_xlim(0, 1)
    ax_ha.set_ylim(0, 1)
    ax_ha.axis("off")
    ax_ha.annotate("", xy=(0.95, 0.80), xytext=(0.05, 0.62), arrowprops=dict(arrowstyle="->,head_width=0.16,head_length=0.22", color="#333333", lw=0.75))
    ax_ha.annotate("", xy=(0.95, 0.22), xytext=(0.05, 0.36), arrowprops=dict(arrowstyle="->,head_width=0.16,head_length=0.22", color="#333333", lw=0.75))

    # Top dual contour: 子集A
    ax_h1 = fig.add_axes([0.200, 0.262, 0.092, 0.062])
    xa_rest = rng.normal(2.5, 0.75, 280)
    ya_rest = rng.normal(4.8, 1.0, 280)
    xa_act = rng.normal(5.8, 0.72, 220)
    ya_act = rng.normal(6.6, 0.82, 220)
    _draw_contour_2d(ax_h1, xa_rest, ya_rest, (0, 9.5), (0, 9.5), color=_tint(theme["c_flow_b"], 0.45), levels=6)
    _draw_contour_2d(ax_h1, xa_act, ya_act, (0, 9.5), (0, 9.5), color=theme["c_flow_b"], levels=6)
    for center, width, height in [((2.5, 4.8), 3.4, 4.8), ((5.8, 6.6), 4.1, 3.3)]:
        ax_h1.add_patch(Ellipse(center, width, height, fill=False, lw=0.75))
    ax_h1.text(7.2, 3.6, "活跃A\n38.1%", ha="center", va="center", fontsize=5.4, color=theme["c_flow_b"], fontweight="bold", linespacing=1.05)
    ax_h1.text(2.4, 1.4, "静息A\n61.3%", ha="center", va="center", fontsize=5.4, color=_tint(theme["c_flow_b"], 0.35), linespacing=1.05)
    ax_h1.set_xticks([])
    ax_h1.set_yticks([])
    ax_h1.set_ylabel("通道M", fontsize=6.6, labelpad=3)
    _clean_box_ax(ax_h1)

    # Bottom dual contour: 子集B
    ax_h2 = fig.add_axes([0.200, 0.184, 0.092, 0.062])
    xb_rest = rng.normal(2.4, 0.72, 320)
    yb_rest = rng.normal(4.5, 1.0, 320)
    xb_act = rng.normal(5.9, 0.72, 160)
    yb_act = rng.normal(6.6, 0.80, 160)
    _draw_contour_2d(ax_h2, xb_rest, yb_rest, (0, 9.5), (0, 9.5), color=_tint(theme["c_flow_r"], 0.45), levels=6)
    _draw_contour_2d(ax_h2, xb_act, yb_act, (0, 9.5), (0, 9.5), color=theme["c_flow_r"], levels=6)
    for center, width, height in [((2.4, 4.5), 3.4, 4.6), ((5.9, 6.6), 4.2, 3.3)]:
        ax_h2.add_patch(Ellipse(center, width, height, fill=False, lw=0.75))
    ax_h2.text(7.2, 3.6, "活跃B\n20.6%", ha="center", va="center", fontsize=5.4, color=theme["c_flow_r"], fontweight="bold", linespacing=1.05)
    ax_h2.text(2.4, 1.3, "静息B\n78.3%", ha="center", va="center", fontsize=5.4, color=_tint(theme["c_flow_r"], 0.35), linespacing=1.05)
    ax_h2.set_xticks([])
    ax_h2.set_yticks([])
    ax_h2.set_xlabel("标记值", fontsize=6.6, labelpad=3)
    ax_h2.set_ylabel("通道M", fontsize=6.6, labelpad=3)
    _clean_box_ax(ax_h2)

    for y0, col, lbl in [(0.262, theme["c_flow_b"], "子集A"), (0.178, theme["c_flow_r"], "子集B")]:
        ax_cb = fig.add_axes([0.298, y0, 0.008, 0.068])
        ax_cb.add_patch(Rectangle((0, 0), 1, 1, facecolor=col, edgecolor="none", transform=ax_cb.transAxes))
        ax_cb.axis("off")
        fig.text(0.312, y0 + 0.034, lbl, ha="left", va="center", fontsize=6.8, color="#1A1A1A")

    # Bottom 2 multi-group scatter plots
    g_markers = ["o", "D", "s", "^"]
    g_names = ["组1", "组2", "组3", "组4"]
    datasets = [
        (
            0.056,
            "% 活跃A (占子集A)",
            [
                np.array([7.5, 29.0, 29.5, 36.2, 40.5, 44.2, 48.0]),
                np.array([8.8, 17.5, 20.1, 22.8, 25.0]),
                np.array([28.5, 37.0, 41.2, 45.6, 51.4]),
                np.array([10.5, 16.0, 24.2, 24.8, 39.2]),
            ],
        ),
        (
            0.222,
            "% 活跃B (占子集B)",
            [
                np.array([21.5, 25.8, 28.4, 30.2, 33.0, 35.8, 38.4]),
                np.array([12.2, 13.8, 15.6, 17.2, 29.8]),
                np.array([18.5, 27.6, 32.0, 36.5, 39.4]),
                np.array([9.4, 15.2, 19.6, 21.8, 27.4]),
            ],
        ),
    ]
    for x0, yl, grp_vals in datasets:
        ax_m = fig.add_axes([x0, 0.036, 0.115, 0.105])
        for gi in range(4):
            vs = grp_vals[gi]
            jit = rng.uniform(-0.16, 0.16, len(vs))
            ax_m.scatter(
                np.full(len(vs), gi) + jit, vs, s=26,
                marker=g_markers[gi], color=theme["c_g_list"][gi],
                edgecolor="#1A1A1A", linewidth=0.65, zorder=4,
            )
            med = float(np.median(vs))
            ax_m.plot([gi - 0.28, gi + 0.28], [med, med], color="#1A1A1A", lw=0.85, zorder=5)
        ax_m.set_xlim(-0.55, 3.55)
        ax_m.set_ylim(0, 62)
        ax_m.set_xticks([0, 1, 2, 3])
        ax_m.set_xticklabels(g_names, rotation=38, ha="right", fontsize=6.8)
        ax_m.set_yticks([0, 20, 40, 60])
        ax_m.set_ylabel(yl, fontsize=6.6, labelpad=2)
        _clean_box_ax(ax_m)


def _build_panel_i_j(fig, rng, theme):
    _draw_panel_label(fig, 0.378, 0.336, "I")
    _draw_banner(fig, 0.422, 0.312, 0.222, 0.017, "表层域甲", theme["c_banner"], fontsize=7.6)

    col_titles = ["稳态组", "迁移组", "中枢域丙", "调节域丁", "外围域乙"]
    x_cols = [0.422, 0.538, 0.654, 0.770, 0.886]
    pw, ph = 0.106, 0.062

    row1_pcts = ["0.3%", "7.5%", "2.5%", "13.9%", "5.8%"]
    row2_pcts = ["0.8%", "5.5%", "2.2%", "13.8%", "5.8%"]
    row1_n = [8, 210, 85, 110, 48]
    row2_n = [8, 55, 105, 90, 33]

    for ci in range(5):
        fig.text(x_cols[ci] + pw / 2, 0.300, col_titles[ci], ha="center", va="center", fontsize=6.8, color="#1A1A1A")

        # Row 1: 通道X vs 标记值
        ax1 = fig.add_axes([x_cols[ci], 0.228, pw, ph])
        xs_l = rng.normal(1.6, 0.47, 400)
        ys_l = rng.normal(4.8, 1.45, 400) if ci != 0 else rng.choice([3.0, 7.1], 400) + rng.normal(0, 0.65, 400)
        _draw_contour_2d(ax1, xs_l, ys_l, (0, 9.2), (0, 9.2), color=theme["contour_tint"], levels=7, scatter_n=85, rng=rng, alpha_pts=0.55)
        # Gate box on right with sparse scatter points
        ax1.add_patch(Rectangle((4.1, 2.2), 4.4, 5.8, facecolor="none", edgecolor="#1A1A1A", lw=0.75))
        if ci == 1:
            # crescent/ring-like cloud in migratory DC
            ang = rng.uniform(-0.8, 3.8, row1_n[ci])
            rad = rng.normal(1.6, 0.38, row1_n[ci])
            px = np.clip(6.1 + rad * np.cos(ang), 4.2, 8.3)
            py = np.clip(5.2 + rad * np.sin(ang) * 1.1, 2.4, 7.8)
        else:
            px = rng.uniform(4.2, 8.3, row1_n[ci])
            py = rng.uniform(2.4, 7.8, row1_n[ci])
        ax1.scatter(px, py, s=2.2, color="#111111", alpha=0.8, linewidths=0, zorder=4)
        ax1.text(8.3, 1.9, row1_pcts[ci], ha="right", va="top", fontsize=5.8, color="#1A1A1A")
        ax1.set_xticks([])
        ax1.set_yticks([])
        _clean_box_ax(ax1)
        if ci == 0:
            ax1.set_ylabel("通道X", fontsize=6.6, labelpad=3)
            ax1.set_xlabel("标记值", fontsize=6.2, labelpad=1)

        # Row 2: 通道R vs 标记值
        ax2 = fig.add_axes([x_cols[ci], 0.156, pw, ph])
        xs_l2 = rng.normal(1.6, 0.42, 400)
        ys_l2 = rng.normal(3.8, 1.05, 400)
        _draw_contour_2d(ax2, xs_l2, ys_l2, (0, 9.2), (0, 9.2), color=theme["contour_tint"], levels=7, scatter_n=85, rng=rng, alpha_pts=0.55)
        ax2.add_patch(Rectangle((4.1, 1.9), 4.4, 5.8, facecolor="none", edgecolor="#1A1A1A", lw=0.75))
        px2 = rng.uniform(4.2, 8.3, row2_n[ci])
        py2 = rng.uniform(2.1, 7.5, row2_n[ci])
        ax2.scatter(px2, py2, s=2.2, color="#111111", alpha=0.8, linewidths=0, zorder=4)
        ax2.text(8.3, 1.6, row2_pcts[ci], ha="right", va="top", fontsize=5.8, color="#1A1A1A")
        ax2.set_xticks([])
        ax2.set_yticks([])
        if ci == 0:
            ax2.set_xlabel("标记值", fontsize=6.6, labelpad=2.5)
        _clean_box_ax(ax2)
        if ci == 0:
            ax2.set_ylabel("通道R", fontsize=6.6, labelpad=3)

    # ---------------- Panel J ----------------
    _draw_panel_label(fig, 0.378, 0.130, "J")

    j_specs = [
        (0.422, 0.128, "表层域甲", (0, 102), [0, 20, 40, 60, 80, 100], ["稳态-A", "迁移-A", "稳态-B", "迁移-B"],
         [np.array([0.1, 0.2, 0.3, 0.2]), np.array([40.5, 43.2, 46.8, 63.4]), np.array([0.2, 0.8, 1.2, 0.5]), np.array([0.3, 0.6, 0.4, 0.5])]),
        (0.588, 0.088, "中枢域丙", (0, 31), [0, 10, 20, 30], ["子集A", "子集B"],
         [np.array([2.2, 3.8, 4.5, 10.6]), np.array([0.1, 0.2, 0.3, 0.2])]),
        (0.712, 0.088, "调节域丁", (0, 31), [0, 10, 20, 30], ["子集A", "子集B"],
         [np.array([4.3, 7.2, 9.1, 18.6]), np.array([0.1, 0.2, 0.1, 0.2])]),
        (0.836, 0.088, "外围域乙", (0, 31), [0, 10, 20, 30], ["子集A", "子集B"],
         [np.array([10.4, 16.5, 17.8, 22.8]), np.array([0.1, 0.3, 0.2, 0.4])]),
    ]
    for ji, (x0, jw, title, ylim, yticks, cats, exp_data) in enumerate(j_specs):
        ax_j = fig.add_axes([x0, 0.036, jw, 0.082])
        n_c = len(cats)
        for ci in range(n_c):
            ctrl_v = rng.uniform(0.0, 0.4, 4)
            ax_j.scatter(np.full(4, ci - 0.17) + rng.uniform(-0.07, 0.07, 4), ctrl_v, s=22, marker="o", color=theme["c_ctrl"], edgecolor="#222222", lw=0.55, zorder=4)
            ev = exp_data[ci]
            ax_j.scatter(np.full(4, ci + 0.17) + rng.uniform(-0.07, 0.07, 4), ev, s=22, marker="s", color=theme["c_exp_dr"], edgecolor="#222222", lw=0.55, zorder=4)
            if np.mean(ev) > 1.5:
                m = float(np.mean(ev))
                se = float(np.std(ev) / np.sqrt(len(ev)))
                ax_j.errorbar([ci + 0.17], [m], yerr=[se], color="#1A1A1A", lw=0.75, capsize=2.0, capthick=0.75, zorder=5)
        ax_j.set_xlim(-0.55, n_c - 0.45)
        ax_j.set_ylim(ylim[0] - (ylim[1] - ylim[0]) * 0.06, ylim[1])
        ax_j.set_xticks(range(n_c))
        ax_j.set_xticklabels(cats, rotation=38, ha="right", fontsize=6.2)
        ax_j.set_yticks(yticks)
        ax_j.set_title(title, fontsize=7.0, pad=5)
        if ji == 0:
            ax_j.set_ylabel("% 标记占比", fontsize=6.8, labelpad=2)
        _clean_box_ax(ax_j)

    # Legend on far right of J
    ax_jl = fig.add_axes([0.922, 0.060, 0.074, 0.048])
    ax_jl.axis("off")
    h_c = plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=theme["c_ctrl"], markeredgecolor="#222222", markeredgewidth=0.6, markersize=5.4, label="对照")
    h_e = plt.Line2D([0], [0], marker="s", color="w", markerfacecolor=theme["c_exp_dr"], markeredgecolor="#222222", markeredgewidth=0.6, markersize=5.2, label="模式II")
    ax_jl.legend(handles=[h_c, h_e], loc="center left", frameon=False, fontsize=6.4, handletextpad=0.3)


def main():
    rng = np.random.default_rng(202612)
    theme = _build_theme()

    # Reference aspect ratio: 2671 / 4167 = 0.6410
    fig = plt.figure(figsize=(10.0, 15.88), facecolor="#FFFFFF")

    _build_panel_abc(fig, rng, theme)
    _build_panel_d(fig, theme)
    _build_panel_e(fig, rng, theme)
    _build_panel_f(fig, rng, theme)
    _build_panel_g(fig, rng, theme)
    _build_panel_h(fig, rng, theme)
    _build_panel_i_j(fig, rng, theme)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
