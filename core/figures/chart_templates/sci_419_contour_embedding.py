import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
import numpy as np
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["text.parse_math"] = True


def _has_theme_override():
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )


def _get_cmap_override():
    return os.environ.get("NMA_FIG_CMAP", "").strip()


def _cycle_palette(pal, n):
    if not pal:
        return ["#1482BA"] * n
    return [pal[i % len(pal)] for i in range(n)]


def _build_colors():
    """Return all color tables, honoring NMA_FIG_PALETTE / NMA_FIG_CMAP hooks."""
    override = _has_theme_override()
    cmap_name = _get_cmap_override()

    if override:
        base = get_palette("auto")
        if len(base) < 6:
            base = base + list(plt.get_cmap("tab20").colors)
        pal13 = _cycle_palette(base, 13)
        colors_e = {
            "成熟态簇群": pal13[0],
            "簇群 P": pal13[1],
            "簇群 M": pal13[2],
            "簇群 S": pal13[3],
            "簇群 T4": pal13[4],
            "簇群 T3": pal13[5],
            "早期态簇群": pal13[6],
            "簇群 G": pal13[7],
            "簇群 T2": pal13[8],
            "簇群 T1": pal13[9],
            "簇群 N": pal13[10],
            "簇群 E": pal13[11],
            "簇群 Y": pal13[12],
        }
        colors_d = {
            "簇群 B": pal13[6],
            "簇群 E": pal13[11],
            "簇群 M": pal13[2],
            "簇群 Y": pal13[12],
            "簇群 N": pal13[10],
            "簇群 P": pal13[1],
            "簇群 G": pal13[7],
            "簇群 S": pal13[3],
            "簇群 T": pal13[5],
        }
        colors_g = [pal13[11], pal13[4], pal13[12], pal13[8], pal13[0]]
        colors_h = (pal13[0], pal13[6])  # mature, immature
        gate_color = pal13[12]
        line_pal = _cycle_palette(base, 18)
        sig_red = pal13[5]
        sig_blue = pal13[12]
    else:
        colors_e = {
            "成熟态簇群": "#B9A5C3",
            "簇群 P": "#C8D89A",
            "簇群 M": "#8CC797",
            "簇群 S": "#F4A97E",
            "簇群 T4": "#F18331",
            "簇群 T3": "#BD2126",
            "早期态簇群": "#58559A",
            "簇群 G": "#EDEAB2",
            "簇群 T2": "#E48A8B",
            "簇群 T1": "#991646",
            "簇群 N": "#CA9990",
            "簇群 E": "#50AB92",
            "簇群 Y": "#1482BA",
        }
        colors_d = {
            "簇群 B": "#58559A",
            "簇群 E": "#50AB92",
            "簇群 M": "#8CC797",
            "簇群 Y": "#1482BA",
            "簇群 N": "#CA9990",
            "簇群 P": "#C8D89A",
            "簇群 G": "#EDEAB2",
            "簇群 S": "#F18331",
            "簇群 T": "#BD2126",
        }
        colors_g = ["#53AB95", "#F18B61", "#7E91C7", "#DF89AE", "#7A7A7A"]
        colors_h = ("#B9A5C3", "#58559A")
        gate_color = "#6E78C9"
        line_pal = [
            "#5B245D", "#9F2043", "#4F9F8A", "#4A7FB5", "#6B5BA0",
            "#D88344", "#8B4A7E", "#48866A", "#9E9AC8", "#C84B31",
            "#5C6BC0", "#7CB342", "#AB47BC", "#26A69A", "#EF6C00",
            "#78909C", "#D4AC0D", "#6E78C9",
        ]
        sig_red = "#C82333"
        sig_blue = "#1C4E9B"

    if cmap_name:
        cmap_f = plt.get_cmap(cmap_name)
        cmap_flow = plt.get_cmap(cmap_name)
    else:
        cmap_f = LinearSegmentedColormap.from_list(
            "padj_rb", ["#313695", "#6A2C91", "#B0215D", "#E31A22"]
        )
        cmap_flow = LinearSegmentedColormap.from_list(
            "flow_gray", ["#FFFFFF", "#E0E0E0", "#9E9E9E", "#4A4A4A", "#141414"]
        )

    return {
        "e": colors_e,
        "d": colors_d,
        "g": colors_g,
        "h": colors_h,
        "gate": gate_color,
        "lines": line_pal,
        "sig_red": sig_red,
        "sig_blue": sig_blue,
        "cmap_f": cmap_f,
        "cmap_flow": cmap_flow,
        "override": override,
        "cmap_override": bool(cmap_name),
    }


def _draw_flow_plot(ax, pts, title, xlabel, ylabel, gates, pal):
    """Draw a flow-cytometry-style scatter + density contour plot."""
    ax.set_facecolor("#FFFFFF")
    x, y = pts[:, 0], pts[:, 1]
    # Subsample slightly for clean dots + KDE contour
    cmap_flow = pal["cmap_flow"]
    dot_color = cmap_flow(0.82) if pal["cmap_override"] else "#202020"
    ax.scatter(x, y, s=0.35, c=[dot_color], alpha=0.28, linewidths=0, rasterized=True, zorder=1)

    grid_n = 70
    xg = np.linspace(0.0, 1.0, grid_n)
    yg = np.linspace(0.0, 1.0, grid_n)
    xx, yy = np.meshgrid(xg, yg)
    kde = gaussian_kde(np.vstack([x, y]), bw_method=0.22)
    zz = kde(np.vstack([xx.ravel(), yy.ravel()])).reshape(grid_n, grid_n)
    zmax = zz.max()
    levels = np.linspace(zmax * 0.14, zmax * 0.92, 9)
    if pal["cmap_override"]:
        ax.contourf(xx, yy, zz, levels=levels, cmap=cmap_flow, alpha=0.45, zorder=2)
        ax.contour(xx, yy, zz, levels=levels, cmap=cmap_flow, linewidths=0.55, zorder=3)
    else:
        ax.contour(xx, yy, zz, levels=levels, colors="#1D1D1D", linewidths=0.55, zorder=3)

    for (gx, gy, gw, gh, label, lx, ly, ha) in gates:
        rect = patches.Rectangle(
            (gx, gy), gw, gh, fill=False, edgecolor=pal["gate"], linewidth=0.95, zorder=4
        )
        ax.add_patch(rect)
        ax.text(lx, ly, label, color=pal["gate"], fontsize=6.5, fontweight="normal",
                ha=ha, va="center", zorder=5)

    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_linewidth(0.75)
        ax.spines[sp].set_color("#333333")
    ax.set_title(title, fontsize=7.5, pad=3.5, color="#1A1A1A")
    ax.set_xlabel(xlabel, fontsize=6.8, labelpad=2.5, color="#1A1A1A")
    ax.set_ylabel(ylabel, fontsize=6.8, labelpad=2.5, color="#1A1A1A")


def _draw_slope_panel(ax, pairs, colors, title, ylabel, ylim, yticks, n_text, p_text,
                      tick_labels=("核心域", "外周域")):
    """Paired BM vs PBL slopegraph with significance bracket."""
    for i, (v0, v1) in enumerate(pairs):
        c = colors[i % len(colors)]
        ax.plot([0, 1], [v0, v1], color=c, linewidth=0.95, alpha=0.9, zorder=2)
        ax.scatter([0, 1], [v0, v1], color=c, s=5.5, linewidths=0, zorder=3)

    # Significance bracket
    y_br = ylim[1] * 0.99
    h_br = (ylim[1] - ylim[0]) * 0.025
    ax.plot([0, 0, 1, 1], [y_br - h_br, y_br, y_br, y_br - h_br],
            color="#333333", linewidth=0.65, clip_on=False)
    ax.text(0.5, y_br + h_br * 0.35, p_text, ha="center", va="bottom",
            fontsize=6.8, color="#1A1A1A")
    ax.text(-0.56, ylim[1] * 0.95, n_text, ha="left", va="center",
            fontsize=6.6, color="#1A1A1A", fontstyle="italic")

    ax.set_xlim(-0.62, 1.55)
    ax.set_ylim(ylim[0] - (ylim[1] - ylim[0]) * 0.04, ylim[1] * 1.07)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(tick_labels, fontsize=7.0, color="#1A1A1A")
    ax.set_yticks(yticks)
    ax.set_yticklabels([f"{int(v)}%" for v in yticks], fontsize=6.6, color="#1A1A1A")
    ax.tick_params(axis="both", length=2.6, width=0.65, pad=2.5, color="#333333")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_linewidth(0.72)
        ax.spines[sp].set_color("#333333")
    ax.set_title(title, fontsize=7.6, pad=5.5, color="#1A1A1A", linespacing=1.18)
    ax.set_ylabel(ylabel, fontsize=7.0, labelpad=3.0, color="#1A1A1A")


def _draw_panel_c(ax):
    """Orthogonal sample flow diagram."""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    ax.text(0.50, 0.985, "序列采样流程示意图", ha="center", va="top",
            fontsize=8.2, color="#1A1A1A")

    lw = 0.72
    lc = "#1E1E1E"

    # Root text on left
    ax.text(0.015, 0.50, "序列采样\n$n = 45$ 份总样本", ha="left", va="center",
            fontsize=6.9, color="#1A1A1A", linespacing=1.28)

    # Root -> main vertical spine at x=0.195
    ax.plot([0.165, 0.195], [0.50, 0.50], color=lc, lw=lw)
    ax.plot([0.195, 0.195], [0.22, 0.78], color=lc, lw=lw)

    # Branch 1 (top): 5 untreated controls
    ax.plot([0.195, 0.220], [0.78, 0.78], color=lc, lw=lw)
    ax.text(0.228, 0.78, "5 例未干预\n对照样本", ha="left", va="center",
            fontsize=6.8, color="#1A1A1A", linespacing=1.22)
    ax.plot([0.365, 0.425], [0.78, 0.78], color=lc, lw=lw)
    ax.plot([0.425, 0.425], [0.69, 0.86], color=lc, lw=lw)
    ax.plot([0.425, 0.485], [0.86, 0.86], color=lc, lw=lw)
    ax.plot([0.425, 0.485], [0.69, 0.69], color=lc, lw=lw)
    ax.text(0.495, 0.86, "5 份独立核心域\n1 份技术重复", ha="left", va="center",
            fontsize=6.7, color="#1A1A1A", linespacing=1.22)
    ax.text(0.495, 0.69, "2 份独立外周域", ha="left", va="center",
            fontsize=6.7, color="#1A1A1A")

    # Branch 2 (mid): 4 pre-treated subjects
    ax.plot([0.195, 0.220], [0.50, 0.50], color=lc, lw=lw)
    ax.text(0.228, 0.50, "4 例预处置后\n观测对象", ha="left", va="center",
            fontsize=6.8, color="#1A1A1A", linespacing=1.22)
    ax.plot([0.382, 0.485], [0.50, 0.50], color=lc, lw=lw)
    ax.text(0.495, 0.50, "4 份独立外周域", ha="left", va="center",
            fontsize=6.7, color="#1A1A1A")

    # Branch 3 (bot): 19 post-intervention subjects
    ax.plot([0.195, 0.220], [0.22, 0.22], color=lc, lw=lw)
    ax.text(0.228, 0.22, "19 例干预后\n异常低值对象", ha="left", va="center",
            fontsize=6.8, color="#1A1A1A", linespacing=1.22)
    ax.plot([0.382, 0.425], [0.22, 0.22], color=lc, lw=lw)
    ax.plot([0.425, 0.425], [0.10, 0.34], color=lc, lw=lw)
    ax.plot([0.425, 0.485], [0.34, 0.34], color=lc, lw=lw)
    ax.plot([0.425, 0.485], [0.10, 0.10], color=lc, lw=lw)
    ax.text(
        0.495, 0.34,
        "21 份独立核心域（18 组 A、1 组 B、2 组 C）\n3 份技术重复（方法一对比方法二）\n2 组含 2 个时间点",
        ha="left", va="center", fontsize=6.5, color="#1A1A1A", linespacing=1.24,
    )
    ax.text(
        0.495, 0.10,
        "9 份独立外周域（与核心域配对）\n1 组含 2 个时间点",
        ha="left", va="center", fontsize=6.5, color="#1A1A1A", linespacing=1.24,
    )


def _generate_umap_points(rng):
    """Generate a dense synthetic UMAP silhouette closely matching reference panel d."""
    pts = []
    labels = []

    def add_blob(label, n, cx, cy, sx, sy, angle=0.0):
        raw = rng.normal(0.0, 1.0, (n, 2))
        raw[:, 0] *= sx
        raw[:, 1] *= sy
        c, s = np.cos(angle), np.sin(angle)
        rot = np.array([[c, -s], [s, c]])
        xy = raw @ rot.T + np.array([cx, cy])
        pts.append(xy)
        labels.extend([label] * n)

    # Large T cell mass (top-right, deep red)
    add_blob("簇群 T", 6200, 0.30, 0.62, 0.28, 0.26, -0.25)
    add_blob("簇群 T", 4800, 0.65, 0.45, 0.25, 0.28, 0.35)
    add_blob("簇群 T", 3200, 0.45, 0.22, 0.22, 0.18, 0.1)
    add_blob("簇群 T", 2200, 0.18, 0.42, 0.16, 0.15, 0.4)
    add_blob("簇群 T", 1400, 0.72, 0.18, 0.14, 0.14, -0.2)
    add_blob("簇群 T", 800, 0.16, -0.10, 0.14, 0.11, 0.2)
    add_blob("簇群 T", 650, -0.20, 0.15, 0.12, 0.10, 0.0)
    add_blob("簇群 T", 500, 0.90, -0.12, 0.09, 0.09, 0.3)

    # Small NK cluster overlapping bottom-right of T
    add_blob("簇群 N", 1700, 0.86, 0.10, 0.14, 0.13, 0.15)
    add_blob("簇群 N", 700, 0.56, 0.14, 0.12, 0.09, -0.3)

    # Erythroid cluster (upper-left arc, teal-green)
    add_blob("簇群 E", 2600, -0.78, 0.48, 0.16, 0.22, -0.35)
    add_blob("簇群 E", 1600, -0.95, 0.28, 0.16, 0.14, 0.4)
    add_blob("簇群 E", 1400, -0.52, 0.04, 0.12, 0.18, 0.2)
    add_blob("簇群 E", 900, -0.64, -0.28, 0.10, 0.16, -0.1)
    add_blob("簇群 E", 800, -0.35, -0.45, 0.11, 0.11, 0.2)

    # Megakaryocyte / platelet (light mint-green bridge, upper-center-left)
    add_blob("簇群 M", 1800, -0.18, 0.16, 0.12, 0.16, -0.25)
    add_blob("簇群 M", 900, 0.20, -0.26, 0.13, 0.08, 0.35)
    add_blob("簇群 M", 550, -0.30, -0.18, 0.11, 0.09, 0.0)

    # Myeloid cell (lower center + islands, blue)
    add_blob("簇群 Y", 4500, 0.05, -0.38, 0.19, 0.22, 0.15)
    add_blob("簇群 Y", 2600, -0.05, -0.62, 0.22, 0.16, -0.25)
    add_blob("簇群 Y", 1500, -0.24, -0.46, 0.14, 0.12, 0.1)
    add_blob("簇群 Y", 1200, 0.32, -0.58, 0.13, 0.12, -0.15)
    add_blob("簇群 Y", 750, -0.15, -0.98, 0.08, 0.10, 0.2)
    add_blob("簇群 Y", 650, -0.46, -0.66, 0.10, 0.09, 0.3)
    add_blob("簇群 Y", 400, 0.06, -1.04, 0.07, 0.06, 0.0)

    # B cell (distinct purple islands at lower-right and small lower-left)
    add_blob("簇群 B", 1250, 0.90, -0.62, 0.14, 0.13, 0.2)
    add_blob("簇群 B", 550, 0.32, -0.94, 0.06, 0.06, 0.1)
    add_blob("簇群 B", 300, -0.14, -1.08, 0.05, 0.04, 0.0)

    # Progenitor (pale yellow, lower-left scatter)
    add_blob("簇群 G", 1300, -0.60, -0.44, 0.14, 0.15, -0.3)
    add_blob("簇群 G", 850, -0.38, -0.52, 0.12, 0.10, 0.2)
    add_blob("簇群 G", 400, -0.78, -0.30, 0.10, 0.08, 0.1)

    # Plasma cell (olive-lime, small clusters)
    add_blob("簇群 P", 700, 0.62, 0.18, 0.09, 0.09, 0.0)
    add_blob("簇群 P", 450, 0.08, -0.15, 0.08, 0.08, 0.2)
    add_blob("簇群 P", 350, -0.72, -0.42, 0.08, 0.07, 0.0)

    # Stromal cell (orange, small flecks)
    add_blob("簇群 S", 380, -0.55, -0.12, 0.09, 0.07, 0.2)
    add_blob("簇群 S", 260, 0.56, -0.12, 0.08, 0.07, -0.2)
    add_blob("簇群 S", 200, -0.28, -0.72, 0.08, 0.05, 0.1)

    xy_all = np.vstack(pts)
    lbl_all = np.array(labels)
    perm = rng.permutation(len(lbl_all))
    return xy_all[perm], lbl_all[perm]


def _draw_panel_d(ax, pal, rng):
    xy, lbl = _generate_umap_points(rng)
    order = ["簇群 B", "簇群 E", "簇群 M", "簇群 Y", "簇群 N", "簇群 P", "簇群 G", "簇群 S", "簇群 T"]
    c_arr = np.array([pal["d"][k] for k in lbl])
    ax.scatter(xy[:, 0], xy[:, 1], s=0.9, c=c_arr, alpha=0.82, linewidths=0, rasterized=True)

    ax.set_xlim(-1.45, 1.32)
    ax.set_ylim(-1.28, 1.15)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)

    # L-shaped axis arrows at bottom-left
    x0, y0 = -1.30, -1.16
    ax.annotate("", xy=(x0 + 0.50, y0), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="-|>", color="#1E1E1E", lw=0.85, mutation_scale=7.5))
    ax.annotate("", xy=(x0, y0 + 0.45), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="-|>", color="#1E1E1E", lw=0.85, mutation_scale=7.5))
    ax.text(x0 + 0.25, y0 - 0.08, "UMAP1", ha="center", va="top", fontsize=6.9, color="#1A1A1A")
    ax.text(x0 - 0.09, y0 + 0.22, "UMAP2", ha="right", va="center", rotation=90,
            fontsize=6.9, color="#1A1A1A")

    ax.text(0.75, -1.18, "283,668 个节点", ha="center", va="bottom", fontsize=7.0, color="#1A1A1A")
    ax.set_title("系统状态簇群分布", fontsize=8.2, pad=4.0, color="#1A1A1A")

    handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=pal["d"][k],
               markersize=5.6, label=k)
        for k in order
    ]
    leg = ax.legend(
        handles=handles, title="簇群类型", loc="center left",
        bbox_to_anchor=(0.98, 0.54), frameon=False, fontsize=6.6,
        title_fontsize=7.1, handletextpad=0.35, labelspacing=0.38,
    )
    leg._legend_box.align = "left"


def _draw_group_brackets(ax, y_text_bar, y_line, y_group, fontsize=6.6):
    """Draw the shared group-level x-axis brackets for panels e and g."""
    # Bar labels (under each bar)
    sub_labels = [
        (0, "外周域\n$n = 4$"),
        (1, "核心域\n$n = 5$"),
        (2, "外周域\n$n = 2$"),
        (3, "核心域\n$n = 21$"),
        (4, "外周域\n$n = 9$"),
    ]
    for xi, txt in sub_labels:
        ax.text(xi, y_text_bar, txt, ha="center", va="top", fontsize=fontsize - 0.3,
                color="#1A1A1A", linespacing=1.18, clip_on=False)

    groups = [
        (0.0 - 0.36, 0.0 + 0.36, "预处置"),
        (1.0 - 0.36, 2.0 + 0.36, "未干预对照"),
        (3.0 - 0.36, 4.0 + 0.36, "干预后低值"),
    ]
    for x0, x1, gname in groups:
        ax.plot([x0, x1], [y_line, y_line], color="#1A1A1A", lw=0.75, clip_on=False)
        ax.text((x0 + x1) / 2, y_group, gname, ha="center", va="top",
                fontsize=fontsize, color="#1A1A1A", linespacing=1.15, clip_on=False)


def _draw_panel_e(ax, pal):
    # Bottom-to-top categories (13)
    cats_bt = [
        "成熟态簇群", "簇群 P", "簇群 M", "簇群 S", "簇群 T4", "簇群 T3",
        "早期态簇群", "簇群 G", "簇群 T2", "簇群 T1", "簇群 N", "簇群 E", "簇群 Y",
    ]
    # Fractions per bar: autoHCT PBL, Untreated BM, Untreated PBL, Post-CAR BM, Post-CAR PBL
    data = np.array([
        # mature,  P,     M,     S,    T4,    T3,   imm,     G,    T2,    T1,     N,     E,     Y
        [0.043, 0.008, 0.015, 0.006, 0.008, 0.004, 0.002, 0.003, 0.112, 0.488, 0.092, 0.004, 0.215],
        [0.102, 0.007, 0.009, 0.007, 0.163, 0.016, 0.042, 0.036, 0.168, 0.080, 0.098, 0.122, 0.150],
        [0.181, 0.004, 0.010, 0.003, 0.154, 0.005, 0.006, 0.002, 0.216, 0.138, 0.136, 0.008, 0.137],
        [0.012, 0.006, 0.016, 0.005, 0.008, 0.003, 0.004, 0.040, 0.162, 0.268, 0.092, 0.136, 0.248],
        [0.010, 0.004, 0.035, 0.003, 0.018, 0.002, 0.002, 0.004, 0.180, 0.285, 0.102, 0.005, 0.350],
    ])
    # Normalize each row to exact 1.0
    data = data / data.sum(axis=1, keepdims=True)

    x = np.arange(5)
    bottom = np.zeros(5)
    for idx, cat in enumerate(cats_bt):
        vals = data[:, idx]
        ax.bar(
            x, vals, width=0.88, bottom=bottom,
            color=pal["e"][cat], edgecolor="#1E1E1E", linewidth=0.45, label=cat,
        )
        bottom += vals

    # Significance markers matching reference
    ax.text(1, 0.805, "***", ha="center", va="center", color=pal["sig_red"], fontsize=7.8, fontweight="bold")
    ax.text(1, 0.382, "***", ha="center", va="center", color=pal["sig_red"], fontsize=7.8, fontweight="bold")
    ax.text(1, 0.322, "*", ha="center", va="center", color=pal["sig_red"], fontsize=7.8, fontweight="bold")
    ax.text(3, 0.365, "*", ha="center", va="center", color=pal["sig_blue"], fontsize=7.6, fontweight="bold")
    ax.text(3, 0.076, "***", ha="center", va="center", color=pal["sig_blue"], fontsize=6.6, fontweight="bold")
    ax.text(3, 0.006, "***", ha="center", va="center", color=pal["sig_blue"], fontsize=6.6, fontweight="bold",
            clip_on=False)

    ax.set_xlim(-0.55, 4.55)
    ax.set_ylim(0.0, 1.01)
    ax.set_xticks(x)
    ax.set_xticklabels([])
    ax.tick_params(axis="x", length=0)
    ax.set_yticks([0.0, 0.25, 0.50, 0.75, 1.00])
    ax.set_yticklabels(["0", "0.25", "0.50", "0.75", "1.00"], fontsize=6.8, color="#1A1A1A")
    ax.tick_params(axis="y", length=2.6, width=0.65, pad=2.5, color="#333333")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_linewidth(0.75)
        ax.spines[sp].set_color("#333333")

    ax.set_title("各工况下簇群占比分布", fontsize=8.0, pad=4.5, color="#1A1A1A")
    ax.set_ylabel("节点占比", fontsize=7.2, labelpad=3.5, color="#1A1A1A")

    _draw_group_brackets(ax, y_text_bar=-0.045, y_line=-0.185, y_group=-0.215, fontsize=6.5)

    # Legend in top-to-bottom order matching stacked bar
    handles, labels = ax.get_legend_handles_labels()
    leg = ax.legend(
        handles[::-1], labels[::-1], title="簇群类型",
        loc="center left", bbox_to_anchor=(1.01, 0.50),
        frameon=False, fontsize=6.1, title_fontsize=6.9,
        handlelength=0.95, handleheight=0.85, handletextpad=0.38, labelspacing=0.22,
    )
    leg._legend_box.align = "left"


def _draw_panel_f(ax, pal):
    pathways = [
        "级联调控信号",
        "排斥应答通路",
        "能量代谢途径",
        "通路乙响应",
        "通路甲响应",
    ]
    nes = np.array([1.67, 1.78, 1.82, 2.26, 2.33])
    padj = np.array([0.00175, 0.00062, 0.00055, 0.00048, 0.00045])

    norm = Normalize(vmin=0.00042, vmax=0.00180)
    cols = pal["cmap_f"](1.0 - norm(padj))  # red for low p-adj, blue for higher

    y = np.arange(len(pathways))
    for yi in y:
        ax.axhline(yi, color="#D8D8D8", linewidth=0.55, zorder=0)

    ax.scatter(nes, y, s=22, c=cols, edgecolors="#1A1A1A", linewidths=0.35, zorder=3)

    ax.set_yticks(y)
    ax.set_yticklabels(pathways, fontsize=6.8, color="#1A1A1A")
    ax.set_xlim(1.62, 2.39)
    ax.set_ylim(-0.6, 4.6)
    ax.set_xticks([1.8, 2.0, 2.2])
    ax.set_xticklabels(["1.8", "2.0", "2.2"], fontsize=6.8, color="#1A1A1A")
    ax.tick_params(axis="both", length=2.6, width=0.65, pad=2.5, color="#333333")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_linewidth(0.75)
        ax.spines[sp].set_color("#333333")

    ax.set_title("核心域响应簇特征富集\n（干预后核心域对比未干预对照）", fontsize=7.8, pad=5.0,
                 color="#1A1A1A", linespacing=1.2)
    ax.set_xlabel("标准化富集得分", fontsize=7.0, labelpad=3.5, color="#1A1A1A")
    ax.set_ylabel("信号通路", fontsize=7.0, labelpad=4.0, color="#1A1A1A")

    # Discrete dot legend inside bottom-right
    leg_vals = [0.0005, 0.0010, 0.0015]
    leg_handles = [
        Line2D([0], [0], marker="o", color="none",
               markerfacecolor=pal["cmap_f"](1.0 - norm(v)),
               markeredgecolor="#1A1A1A", markeredgewidth=0.35,
               markersize=4.8, label=f"{v:.4f}")
        for v in leg_vals
    ]
    leg = ax.legend(
        handles=leg_handles, title="校正后 $P$ 值",
        loc="lower right", bbox_to_anchor=(0.99, 0.04),
        frameon=False, fontsize=6.4, title_fontsize=6.6,
        handletextpad=0.3, labelspacing=0.25,
    )
    leg._legend_box.align = "left"


def _draw_panel_g(ax, pal, rng):
    baseline = -0.82
    ax.axhline(baseline, color="#9A9A9A", linestyle=(0, (4, 3)), linewidth=0.75, zorder=1)

    # Synthetic data closely matching panel g medians & spread
    d0 = np.array([-0.78, 1.65, 3.05, 3.70])               # autoHCT PBL n=4
    d1 = np.array([2.72, 2.75, 2.91, 2.94, 2.96])          # Untreated BM n=5
    d2 = np.array([2.40, 3.02])                             # Untreated PBL n=2
    d3 = np.array([
        -0.78, 1.05, 1.12, 1.18, 1.24, 1.28, 1.32, 1.36, 1.42, 1.46,
        1.52, 1.60, 1.68, 1.75, 1.82, 1.88, 2.04, 2.15, 2.20, 2.25, 3.12,
    ])                                                      # Post-CAR BM n=21
    d4 = np.full(9, baseline)                               # Post-CAR PBL n=9

    groups = [d0, d1, d2, d3, d4]
    positions = [0, 1, 2, 3, 4]

    # Paired gray lines first (behind boxes/dots)
    # Untreated paired (BM -> PBL)
    ax.plot([1.05, 1.98], [2.75, 2.40], color="#8E8E8E", lw=0.6, alpha=0.85, zorder=1.5)
    ax.plot([1.02, 1.98], [2.94, 3.02], color="#8E8E8E", lw=0.6, alpha=0.85, zorder=1.5)
    # Post-CAR paired (BM -> PBL)
    paired_idx = [1, 3, 6, 8, 10, 12, 15, 17, 19]
    x_bm_jit = rng.uniform(-0.18, 0.18, len(d3))
    x_pb_jit = rng.uniform(-0.18, 0.18, len(d4))
    for k, pi in enumerate(paired_idx):
        ax.plot([3 + x_bm_jit[pi], 4 + x_pb_jit[k]], [d3[pi], d4[k]],
                color="#8E8E8E", lw=0.55, alpha=0.72, zorder=1.5)

    # Boxplots
    bp = ax.boxplot(
        groups, positions=positions, widths=0.66, patch_artist=True,
        showfliers=False, showcaps=False,
        medianprops=dict(color="#1A1A1A", linewidth=1.15),
        boxprops=dict(edgecolor="#1E1E1E", linewidth=0.72),
        whiskerprops=dict(color="#333333", linewidth=0.72),
        zorder=2,
    )
    for patch, c in zip(bp["boxes"], pal["g"]):
        patch.set_facecolor(c)
        patch.set_alpha(0.95)

    # Individual points
    for i, vals in enumerate(groups):
        if i == 3:
            xj = i + x_bm_jit
        elif i == 4:
            xj = i + x_pb_jit
        else:
            xj = i + rng.uniform(-0.08, 0.08, len(vals))
        ax.scatter(xj, vals, s=7.5, color="#555555", alpha=0.85, linewidths=0, zorder=3)

    # Significance brackets
    brackets = [
        (3.0, 4.0, 3.62, r"$P = 3.6 \times 10^{-5}$"),
        (1.0, 4.0, 4.08, "$P = 0.0067$"),
        (0.0, 4.0, 4.46, "$P = 0.0051$"),
    ]
    for x0, x1, yb, label in brackets:
        hb = 0.11
        ax.plot([x0, x0, x1, x1], [yb - hb, yb, yb, yb - hb], color="#333333", lw=0.68)
        ax.text((x0 + x1) / 2, yb + 0.05, label, ha="center", va="bottom",
                fontsize=6.6, color="#1A1A1A")

    ax.set_xlim(-0.55, 4.55)
    ax.set_ylim(-1.05, 4.92)
    ax.set_xticks(positions)
    ax.set_xticklabels([])
    ax.tick_params(axis="x", length=0)
    ax.set_yticks([0, 2, 4])
    ax.set_yticklabels(["0", "2", "4"], fontsize=6.9, color="#1A1A1A")
    ax.tick_params(axis="y", length=2.6, width=0.65, pad=2.5, color="#333333")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_linewidth(0.75)
        ax.spines[sp].set_color("#333333")

    ax.set_title("有效特征链检出数量", fontsize=8.0, pad=4.5, color="#1A1A1A")
    ax.set_ylabel(r"有效特征链检出数 ($\log_{10}$)", fontsize=7.2, labelpad=3.5, color="#1A1A1A")

    _draw_group_brackets(ax, y_text_bar=-1.24, y_line=-2.18, y_group=-2.35, fontsize=6.5)


def _draw_panel_h(ax, pal):
    c_mature, c_imm = pal["h"]
    x = np.array([0, 1])
    mature = np.array([0.695, 0.082])
    immature = 1.0 - mature

    ax.bar(x, mature, width=0.90, color=c_mature, edgecolor="#1E1E1E", linewidth=0.55, label="成熟态簇群")
    ax.bar(x, immature, bottom=mature, width=0.90, color=c_imm, edgecolor="#1E1E1E", linewidth=0.55, label="早期态簇群")

    # Bracket
    yb = 1.015
    hb = 0.015
    ax.plot([0, 0, 1, 1], [yb - hb, yb, yb, yb - hb], color="#333333", lw=0.68, clip_on=False)
    ax.text(0.5, yb + 0.008, r"$P < 2.2 \times 10^{-16}$", ha="center", va="bottom",
            fontsize=6.6, color="#1A1A1A")

    ax.set_xlim(-0.55, 1.55)
    ax.set_ylim(0.0, 1.045)
    ax.set_xticks(x)
    ax.set_xticklabels(
        ["干预后低值\n$n = 241$ 节点", "未干预对照\n$n = 3,007$ 节点"],
        fontsize=6.7, color="#1A1A1A", linespacing=1.22,
    )
    ax.set_yticks([0.0, 0.25, 0.50, 0.75, 1.00])
    ax.set_yticklabels(["0", "0.25", "0.50", "0.75", "1.00"], fontsize=6.8, color="#1A1A1A")
    ax.tick_params(axis="both", length=2.6, width=0.65, pad=2.5, color="#333333")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_linewidth(0.75)
        ax.spines[sp].set_color("#333333")

    ax.set_title("核心域早期簇群占比", fontsize=8.0, pad=15.0, color="#1A1A1A")
    ax.set_ylabel("目标簇群内部占比", fontsize=7.2, labelpad=3.5, color="#1A1A1A")

    handles, labels = ax.get_legend_handles_labels()
    leg = ax.legend(
        handles[::-1], labels[::-1], title="簇群类型",
        loc="center left", bbox_to_anchor=(1.02, 0.50),
        frameon=False, fontsize=6.6, title_fontsize=7.0,
        handlelength=1.0, handleheight=0.9, handletextpad=0.38, labelspacing=0.35,
    )
    leg._legend_box.align = "left"


def _make_flow_points(rng, mode):
    if mode == "a_pbl":
        p1 = rng.normal([0.33, 0.28], [0.065, 0.065], (1800, 2))
        p2 = rng.normal([0.42, 0.34], [0.10, 0.08], (900, 2))
        p3 = rng.normal([0.62, 0.22], [0.06, 0.03], (65, 2))
        pts = np.vstack([p1, p2, p3])
    elif mode == "a_bm":
        p1 = rng.normal([0.34, 0.31], [0.065, 0.068], (1600, 2))
        p2 = rng.normal([0.30, 0.22], [0.11, 0.065], (950, 2))
        p3 = rng.normal([0.64, 0.24], [0.075, 0.038], (210, 2))
        p4 = rng.normal([0.52, 0.35], [0.07, 0.05], (250, 2))
        pts = np.vstack([p1, p2, p3, p4])
    elif mode == "b_pbl":
        p1 = rng.normal([0.28, 0.22], [0.095, 0.072], (1400, 2))
        p2 = rng.normal([0.68, 0.24], [0.075, 0.07], (1100, 2))
        p3 = rng.normal([0.32, 0.42], [0.055, 0.055], (110, 2))
        p4 = rng.normal([0.72, 0.46], [0.065, 0.07], (280, 2))
        pts = np.vstack([p1, p2, p3, p4])
    else:  # b_bm
        p1 = rng.normal([0.28, 0.24], [0.095, 0.075], (1500, 2))
        p2 = rng.normal([0.64, 0.22], [0.09, 0.065], (1000, 2))
        p3 = rng.normal([0.31, 0.45], [0.06, 0.065], (190, 2))
        p4 = rng.normal([0.66, 0.47], [0.08, 0.085], (460, 2))
        pts = np.vstack([p1, p2, p3, p4])
    return np.clip(pts, 0.02, 0.98)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20260419)
    pal = _build_colors()

    # Exact aspect ratio 1976 / 2699 = 0.73212
    fig = plt.figure(figsize=(8.80, 12.02), facecolor="#FFFFFF")

    # Invisible corner anchors to guarantee tight bbox preserves exact aspect ratio
    fig.text(0.002, 0.996, " ", fontsize=1)
    fig.text(0.998, 0.004, " ", fontsize=1)

    # Panel letters (bold lowercase, Nature Genetics style)
    panel_labels = [
        ("a", 0.014, 0.980),
        ("b", 0.506, 0.980),
        ("c", 0.014, 0.742),
        ("d", 0.526, 0.742),
        ("e", 0.014, 0.484),
        ("f", 0.526, 0.484),
        ("g", 0.014, 0.242),
        ("h", 0.526, 0.242),
    ]
    for txt, px, py in panel_labels:
        fig.text(px, py, txt, fontsize=11.0, fontweight="bold", ha="left", va="top", color="#111111")

    # ---------------- Panel a ----------------
    ax_a1 = fig.add_axes([0.048, 0.892, 0.088, 0.068])
    _draw_flow_plot(
        ax_a1, _make_flow_points(rng, "a_pbl"), "外周域", "指标 A", "通道 Y",
        gates=[(0.51, 0.16, 0.24, 0.23, "0.32%", 0.63, 0.53, "center")], pal=pal,
    )
    ax_a2 = fig.add_axes([0.048, 0.790, 0.088, 0.068])
    _draw_flow_plot(
        ax_a2, _make_flow_points(rng, "a_bm"), "核心域", "指标 A", "通道 Y",
        gates=[(0.51, 0.16, 0.27, 0.26, "8.35%", 0.82, 0.31, "left")], pal=pal,
    )
    ax_as = fig.add_axes([0.214, 0.790, 0.260, 0.168])
    pairs_a = [
        (15.2, 0.55), (3.4, 0.35), (1.7, 0.12), (0.85, 0.06), (0.65, 0.05),
        (0.42, 0.04), (0.28, 0.02), (0.18, 0.01), (0.14, 0.02), (0.09, 0.01),
        (0.06, 0.00), (0.05, 0.01), (0.04, 0.00), (0.03, 0.00), (0.02, 0.00), (0.01, 0.00),
    ]
    _draw_slope_panel(
        ax_as, pairs_a, pal["lines"],
        "工况 S 干预后核心域与外周域\n指标 A 产出比例",
        "指标 A$^+$ 样本占比",
        ylim=(0, 52), yticks=[0, 10, 20, 30, 40, 50],
        n_text="$n = 16$", p_text="$P = 0.004$",
    )

    # ---------------- Panel b ----------------
    ax_b1 = fig.add_axes([0.544, 0.892, 0.088, 0.068])
    _draw_flow_plot(
        ax_b1, _make_flow_points(rng, "b_pbl"), "外周域", "通道 X", "信号 R",
        gates=[
            (0.07, 0.37, 0.43, 0.55, "1.42%", 0.285, 0.74, "center"),
            (0.51, 0.37, 0.43, 0.55, "5.94%", 0.725, 0.74, "center"),
        ], pal=pal,
    )
    ax_b2 = fig.add_axes([0.544, 0.790, 0.088, 0.068])
    _draw_flow_plot(
        ax_b2, _make_flow_points(rng, "b_bm"), "核心域", "通道 X", "信号 R",
        gates=[
            (0.07, 0.37, 0.43, 0.55, "2.95%", 0.285, 0.74, "center"),
            (0.51, 0.37, 0.43, 0.55, "18.11%", 0.725, 0.74, "center"),
        ], pal=pal,
    )
    ax_bs = fig.add_axes([0.708, 0.790, 0.264, 0.168])
    pairs_b = [
        (21.2, 6.7), (4.2, 1.05), (2.95, 3.85), (2.60, 0.20), (1.35, 0.22),
        (0.75, 0.15), (0.62, 0.20), (0.50, 0.12), (0.42, 0.14), (0.35, 0.08),
        (0.28, 0.05), (0.20, 0.04), (0.16, 0.03), (0.12, 0.02), (0.09, 0.01),
        (0.06, 0.01), (0.04, 0.00), (0.02, 0.00),
    ]
    _draw_slope_panel(
        ax_bs, pairs_b, pal["lines"][1:] + pal["lines"][:1],
        "工况 S 干预后核心域与外周域\n目标响应簇留存比例",
        "目标响应簇占比",
        ylim=(0, 26), yticks=[0, 5, 10, 15, 20, 25],
        n_text="$n = 18$", p_text="$P = 0.014$",
    )

    # ---------------- Panel c ----------------
    ax_c = fig.add_axes([0.012, 0.542, 0.488, 0.195])
    _draw_panel_c(ax_c)

    # ---------------- Panel d ----------------
    ax_d = fig.add_axes([0.555, 0.514, 0.305, 0.214])
    _draw_panel_d(ax_d, pal, rng)

    # ---------------- Panel e ----------------
    ax_e = fig.add_axes([0.066, 0.318, 0.346, 0.156])
    _draw_panel_e(ax_e, pal)

    # ---------------- Panel f ----------------
    ax_f = fig.add_axes([0.706, 0.345, 0.258, 0.105])
    _draw_panel_f(ax_f, pal)

    # ---------------- Panel g ----------------
    ax_g = fig.add_axes([0.066, 0.072, 0.382, 0.160])
    _draw_panel_g(ax_g, pal, rng)

    # ---------------- Panel h ----------------
    ax_h = fig.add_axes([0.596, 0.048, 0.214, 0.172])
    _draw_panel_h(ax_h, pal)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
