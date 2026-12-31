import os, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle, PathPatch, Circle
from matplotlib.path import Path as MplPath
import numpy as np
from scipy import stats

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC",
    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return exact reference palette by default, or recolored palette under env override."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cus_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    active = bool(pal_env or cus_env or cmap_env)

    # Default exact swatches matched from reference image
    umap_colors = [
        "#C80A0A",  # 簇群 A (red)
        "#C96512",  # 簇群 B (orange-brown)
        "#3252B0",  # 簇群 C (royal blue)
        "#1B7A36",  # 簇群 D (dark green)
        "#20B9B5",  # 簇群 E (cyan/teal)
        "#C2A914",  # 簇群 F (olive yellow)
        "#B944C6",  # 簇群 G (purple)
        "#F5A8DF",  # 簇群 H (pink)
    ]
    status_abnormal = "#C84B46"
    status_control = "#4168D8"
    status_ref = "#BEBCBE"

    bar_abnormal = "#AE443E"
    bar_control = "#446AE0"

    box_control_face = "#B9C9F5"
    box_control_dot = "#5679E6"
    box_abnormal_face = "#E5B7B3"
    box_abnormal_dot = "#DA665E"

    d_faces = ["#F5C0BC", "#D8ECB0", "#B4ECE9", "#E5D2F7"]
    d_dots = ["#E65C55", "#76B626", "#16B5AD", "#9A4EE0"]

    zone_colors = ["#7B9FCE", "#6FB0B5", "#CAA356", "#6EA05A", "#C4C7CC"]
    zone_dark = ["#4F74A6", "#458389", "#9B7831", "#487439", "#92969C"]
    reg_line = "#2C62F6"
    reg_band = "#C7C7C7"

    if active:
        if cmap_env and not (pal_env or cus_env):
            cm = plt.get_cmap(cmap_env)
            base_pal = [matplotlib.colors.to_hex(cm(v)) for v in np.linspace(0.12, 0.90, 8)]
        else:
            raw = list(get_palette("auto"))
            if len(raw) < 8:
                raw = (raw * ((8 // max(len(raw), 1)) + 1))[:8]
            base_pal = raw[:8]

        def _tint(hex_c, frac=0.58):
            rgb = np.array(matplotlib.colors.to_rgb(hex_c))
            return matplotlib.colors.to_hex(rgb * (1 - frac) + frac)

        def _shade(hex_c, frac=0.28):
            rgb = np.array(matplotlib.colors.to_rgb(hex_c))
            return matplotlib.colors.to_hex(rgb * (1 - frac))

        umap_colors = list(base_pal[:8])
        status_abnormal = base_pal[0]
        status_control = base_pal[1]
        status_ref = _tint(base_pal[7], 0.45)

        bar_abnormal = base_pal[0]
        bar_control = base_pal[1]

        box_control_face = _tint(base_pal[1], 0.55)
        box_control_dot = base_pal[1]
        box_abnormal_face = _tint(base_pal[0], 0.55)
        box_abnormal_dot = base_pal[0]

        d_dots = [base_pal[i % len(base_pal)] for i in (0, 2, 3, 4)]
        d_faces = [_tint(c, 0.58) for c in d_dots]

        zone_colors = [base_pal[i % len(base_pal)] for i in (1, 3, 4, 2, 5)]
        zone_dark = [_shade(c, 0.25) for c in zone_colors]
        reg_line = base_pal[2]
        reg_band = _tint(base_pal[3], 0.65)

    return {
        "umap": umap_colors,
        "status_abn": status_abnormal,
        "status_ctrl": status_control,
        "status_ref": status_ref,
        "bar_abn": bar_abnormal,
        "bar_ctrl": bar_control,
        "box_ctrl_face": box_control_face,
        "box_ctrl_dot": box_control_dot,
        "box_abn_face": box_abnormal_face,
        "box_abn_dot": box_abnormal_dot,
        "d_faces": d_faces,
        "d_dots": d_dots,
        "zones": zone_colors,
        "zones_dark": zone_dark,
        "reg_line": reg_line,
        "reg_band": reg_band,
    }


def _blob(rng, n, cx, cy, sx, sy, angle_deg=0.0):
    pts = rng.normal(size=(n, 2))
    # Slightly crisper silhouette matching dense published UMAP manifolds
    pts[:, 0] *= sx * 0.80
    pts[:, 1] *= sy * 0.80
    th = np.deg2rad(angle_deg)
    c, s = np.cos(th), np.sin(th)
    rot = np.array([[c, -s], [s, c]])
    pts = pts @ rot.T
    pts[:, 0] += cx
    pts[:, 1] += cy
    return pts


def _generate_umap(seed=42):
    rng = np.random.default_rng(seed)
    clusters = []
    labels = []

    def add(pts, cid):
        clusters.append(pts)
        labels.append(np.full(len(pts), cid, dtype=int))

    # 0: 簇群 A (large bottom-center red rounded manifold)
    add(_blob(rng, 2200, 0.8, -6.5, 1.85, 1.45, 18), 0)
    add(_blob(rng, 950, -0.4, -7.8, 1.25, 0.95, -25), 0)
    add(_blob(rng, 680, 1.9, -5.0, 0.95, 1.15, 30), 0)
    add(_blob(rng, 320, 0.1, -4.8, 0.65, 0.55, 0), 0)
    add(_blob(rng, 210, -1.6, -7.6, 0.55, 0.45, 35), 0)
    add(_blob(rng, 160, 2.8, -5.8, 0.40, 0.55, 15), 0)
    add(_blob(rng, 95, -0.7, -9.2, 0.55, 0.22, 12), 0)

    # 1: 簇群 B (orange-brown crescent wrapping upper-left of A + small rim)
    add(_blob(rng, 380, -2.1, -4.8, 0.55, 0.68, -28), 1)
    add(_blob(rng, 180, -1.5, -5.7, 0.36, 0.42, 12), 1)
    add(_blob(rng, 140, -1.7, -3.5, 0.48, 0.28, -32), 1)
    add(_blob(rng, 85, -3.4, -5.4, 0.25, 0.30, 10), 1)

    # 2: 簇群 C (blue multi-lobed cluster on left + central vertical streaks + islands)
    add(_blob(rng, 1450, -10.8, -1.7, 1.10, 2.00, 16), 2)
    add(_blob(rng, 820, -8.5, 1.0, 1.40, 0.95, -22), 2)
    add(_blob(rng, 650, -10.6, 1.2, 1.05, 0.85, 30), 2)
    add(_blob(rng, 420, -11.9, -4.1, 0.65, 0.85, -30), 2)
    add(_blob(rng, 400, -13.9, -1.0, 0.65, 0.35, -38), 2)
    add(_blob(rng, 350, -6.9, 6.7, 0.55, 0.28, -12), 2)
    add(_blob(rng, 380, -1.8, 1.5, 0.55, 1.40, -22), 2)
    add(_blob(rng, 320, -0.5, 3.2, 0.45, 0.95, 22), 2)
    add(_blob(rng, 240, -3.1, 2.6, 0.55, 0.32, 8), 2)
    add(_blob(rng, 210, -4.8, 0.7, 0.35, 0.50, -35), 2)
    add(_blob(rng, 180, -1.0, 5.4, 0.52, 0.22, -20), 2)
    # tiny diagonal streaks at bottom-left
    add(_blob(rng, 55, -4.8, -13.2, 0.14, 0.68, -42), 2)
    add(_blob(rng, 50, 0.6, -13.8, 0.72, 0.12, 14), 2)

    # 3: 簇群 D (dark green compact cluster at top)
    add(_blob(rng, 920, -3.6, 12.1, 1.25, 0.85, -12), 3)
    add(_blob(rng, 260, -4.9, 12.5, 0.55, 0.40, 28), 3)
    add(_blob(rng, 140, -3.8, 10.7, 0.38, 0.28, 0), 3)

    # 4: 簇群 E (cyan/teal large kidney cluster on right)
    add(_blob(rng, 2100, 8.2, 1.0, 1.85, 2.60, -10), 4)
    add(_blob(rng, 980, 7.6, -1.9, 1.35, 1.25, 18), 4)
    add(_blob(rng, 720, 9.6, 3.2, 1.05, 1.15, -24), 4)
    add(_blob(rng, 320, 6.2, 0.3, 0.55, 0.90, 8), 4)
    add(_blob(rng, 220, 11.1, 0.5, 0.48, 0.65, -25), 4)
    # small curved arc beneath E
    t = np.linspace(-0.2, 1.5, 110)
    arc = np.column_stack([6.5 + 1.1 * t, -4.8 - 0.65 * np.sin(t * 2.0)])
    arc += rng.normal(scale=0.14, size=arc.shape)
    add(arc, 4)

    # 5: 簇群 F (olive yellow elongated cluster top-right)
    add(_blob(rng, 420, 5.4, 12.6, 0.60, 0.92, -32), 5)
    add(_blob(rng, 150, 4.9, 11.4, 0.28, 0.32, 10), 5)

    # 6: 簇群 G (purple thin bottom-center cluster)
    add(_blob(rng, 180, 4.4, -12.6, 0.92, 0.22, 12), 6)
    add(_blob(rng, 75, 2.5, -13.0, 0.35, 0.14, -8), 6)
    add(_blob(rng, 40, 5.8, -11.9, 0.24, 0.12, 22), 6)

    # 7: 簇群 H (pink small cluster near bottom of A)
    add(_blob(rng, 85, -3.6, -5.8, 0.28, 0.24, 15), 7)
    add(_blob(rng, 40, -1.9, -6.9, 0.22, 0.20, -10), 7)

    xy = np.vstack(clusters)
    cid = np.concatenate(labels)

    # Slight organic jitter & outlier bridge dots
    n = len(xy)
    status = np.full(n, 2, dtype=int)  # 2=基准参考, 1=对照工况, 0=异常工况
    idx_a = np.where(cid == 0)[0]
    idx_b = np.where(cid == 1)[0]
    idx_d = np.where(cid == 3)[0]
    idx_c = np.where(cid == 2)[0]
    idx_e = np.where(cid == 4)[0]

    # Populate abnormal (0) & control (1) heavily in lower region of A/B like reference
    sel_a = rng.permutation(idx_a)
    # Bias control/abnormal toward bottom-left/lower edge of A
    low_bias = np.argsort(xy[idx_a, 1] + 0.35 * xy[idx_a, 0] + rng.normal(0, 1.3, len(idx_a)))
    ctrl_from_a = idx_a[low_bias[:560]]
    abn_from_a = idx_a[low_bias[360:860]]
    status[ctrl_from_a] = 1
    status[abn_from_a] = 0
    # Mix some more randomly across A
    status[sel_a[:190]] = 0
    status[sel_a[190:330]] = 1

    status[rng.choice(idx_b, size=min(140, len(idx_b)), replace=False)] = 1
    status[rng.choice(idx_b, size=min(120, len(idx_b)), replace=False)] = 0
    status[rng.choice(idx_d, size=95, replace=False)] = 0
    status[rng.choice(idx_d, size=95, replace=False)] = 1
    status[rng.choice(idx_c, size=120, replace=False)] = 0
    status[rng.choice(idx_c, size=140, replace=False)] = 1
    status[rng.choice(idx_e, size=85, replace=False)] = 0
    status[rng.choice(idx_e, size=95, replace=False)] = 1

    return xy, cid, status


def _draw_layered_schematic(ax, zone_colors, zone_dark):
    """Draw a sleek, domain-desensitized 5-zone segmented system manifold with pointer lines."""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # 5 interlocking curved vector zones inspired by the balanced silhouette
    # Zone 0 (top-left, slate blue)
    z0_verts = [
        (0.07, 0.56), (0.04, 0.68), (0.10, 0.80), (0.24, 0.86),
        (0.42, 0.87), (0.50, 0.78), (0.46, 0.66), (0.31, 0.63), (0.18, 0.59),
    ]
    # Zone 1 (top-right, teal)
    z1_verts = [
        (0.42, 0.87), (0.61, 0.84), (0.76, 0.77), (0.83, 0.63),
        (0.76, 0.53), (0.59, 0.55), (0.46, 0.66), (0.50, 0.78),
    ]
    # Zone 2 (far-right curved cap, amber gold)
    z2_verts = [
        (0.76, 0.53), (0.83, 0.63), (0.89, 0.54), (0.88, 0.41),
        (0.82, 0.34), (0.74, 0.38), (0.72, 0.46),
    ]
    # Zone 3 (lower-middle band, sage green)
    z3_verts = [
        (0.18, 0.59), (0.31, 0.63), (0.46, 0.66), (0.59, 0.55),
        (0.76, 0.53), (0.72, 0.46), (0.74, 0.38), (0.58, 0.35),
        (0.39, 0.37), (0.23, 0.40), (0.14, 0.48),
    ]
    # Zone 4 (bottom support module, light neutral grey)
    z4_verts = [
        (0.38, 0.37), (0.58, 0.35), (0.74, 0.38), (0.79, 0.31),
        (0.74, 0.21), (0.62, 0.17), (0.51, 0.20), (0.44, 0.10),
        (0.37, 0.11), (0.39, 0.25),
    ]

    # Drop soft base shadow for polish
    shadow = Polygon([(x + 0.015, y - 0.018) for x, y in z3_verts],
                     closed=True, facecolor="#E8EAEF", edgecolor="none", zorder=0)
    ax.add_patch(shadow)

    # Order so borders overlap crisply
    for idx, verts in enumerate([z4_verts, z3_verts, z0_verts, z1_verts, z2_verts]):
        poly = Polygon(verts, closed=True, facecolor=zone_colors[idx],
                       edgecolor="#383B42", linewidth=1.05, joinstyle="round", zorder=2 + idx * 0.1)
        ax.add_patch(poly)

    # Delicate internal contour striations (gives editorial vector richness)
    rng = np.random.default_rng(7)
    lines = [
        ([(0.12, 0.72), (0.26, 0.77), (0.41, 0.76)], 0),
        ([(0.15, 0.65), (0.29, 0.70), (0.43, 0.70)], 0),
        ([(0.20, 0.79), (0.33, 0.82), (0.45, 0.81)], 0),
        ([(0.52, 0.77), (0.64, 0.76), (0.75, 0.68)], 1),
        ([(0.52, 0.69), (0.65, 0.67), (0.76, 0.59)], 1),
        ([(0.58, 0.61), (0.70, 0.58)], 1),
        ([(0.78, 0.54), (0.83, 0.46), (0.80, 0.39)], 2),
        ([(0.25, 0.52), (0.42, 0.54), (0.62, 0.48)], 3),
        ([(0.24, 0.45), (0.44, 0.46), (0.65, 0.42)], 3),
        ([(0.49, 0.31), (0.62, 0.30), (0.73, 0.27)], 4),
        ([(0.52, 0.24), (0.64, 0.23), (0.72, 0.21)], 4),
    ]
    for pts, zid in lines:
        xs, ys = zip(*pts)
        # Smooth interpolation via quadratic Bezier or spline
        t = np.linspace(0, 1, 25)
        if len(pts) == 3:
            bx = (1 - t) ** 2 * xs[0] + 2 * (1 - t) * t * xs[1] + t ** 2 * xs[2]
            by = (1 - t) ** 2 * ys[0] + 2 * (1 - t) * t * ys[1] + t ** 2 * ys[2]
        else:
            bx = np.linspace(xs[0], xs[1], 10)
            by = np.linspace(ys[0], ys[1], 10)
        ax.plot(bx, by, color=zone_dark[zid], linewidth=0.9, alpha=0.68, solid_capstyle="round", zorder=5)

    # Tiny anchor nodes on outer perimeter for a technical system schematic feel
    anchors = [(0.26, 0.80), (0.68, 0.72), (0.84, 0.47), (0.46, 0.45), (0.61, 0.27)]
    for i, (ax_x, ax_y) in enumerate(anchors):
        ax.scatter([ax_x], [ax_y], s=14, color="#FFFFFF", edgecolor="#383B42", linewidth=0.75, zorder=6)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    pal = _resolve_colors()
    rng = np.random.default_rng(2026)

    # Exact aspect ratio matching 2905 x 3847 (AR = 0.7551)
    fig = plt.figure(figsize=(10.5, 13.905), facecolor="#FFFFFF")

    # =========================================================================
    # PANEL A: UMAP (cluster) + UMAP (status) + 2 stacked pie charts
    # =========================================================================
    xy, cid, status = _generate_umap(seed=42)
    cluster_names = ["簇群 A", "簇群 B", "簇群 C", "簇群 D", "簇群 E", "簇群 F", "簇群 G", "簇群 H"]

    # Panel A left UMAP
    ax_u1 = fig.add_axes([0.058, 0.778, 0.246, 0.194])
    order = rng.permutation(len(xy))
    pt_colors_c = [pal["umap"][c] for c in cid[order]]
    ax_u1.scatter(xy[order, 0], xy[order, 1], c=pt_colors_c, s=1.45, linewidths=0, rasterized=True, alpha=0.96)
    ax_u1.set_xlim(-16.2, 13.0)
    ax_u1.set_ylim(-16.0, 16.0)
    ax_u1.set_xticks([-10, 0, 10])
    ax_u1.set_yticks([-10, 0, 10])
    ax_u1.tick_params(labelsize=7.8, length=3.0, width=0.85)
    ax_u1.set_xlabel("UMAP-1", fontsize=9.2, labelpad=2)
    ax_u1.set_ylabel("UMAP-2", fontsize=9.2, labelpad=2)
    ax_u1.spines["top"].set_visible(False)
    ax_u1.spines["right"].set_visible(False)
    ax_u1.spines["left"].set_linewidth(0.95)
    ax_u1.spines["bottom"].set_linewidth(0.95)

    # Legend between u1 and u2
    handles_c = [
        plt.Line2D([0], [0], marker="o", linestyle="None", markersize=5.8,
                   markerfacecolor=pal["umap"][i], markeredgecolor="none", label=cluster_names[i])
        for i in range(8)
    ]
    leg_c = fig.legend(
        handles=handles_c, title="节点类别", loc="center left",
        bbox_to_anchor=(0.312, 0.875), frameon=False, fontsize=8.2,
        title_fontsize=8.8, labelspacing=0.46, handletextpad=0.35, borderaxespad=0,
    )
    leg_c.get_title().set_fontweight("bold")

    # Panel A middle UMAP (status)
    ax_u2 = fig.add_axes([0.466, 0.778, 0.246, 0.194])
    # Draw reference first, then control & abnormal on top
    for st_val, col, sz, al in [
        (2, pal["status_ref"], 1.15, 0.78),
        (1, pal["status_ctrl"], 1.65, 0.90),
        (0, pal["status_abn"], 1.65, 0.90),
    ]:
        m = status == st_val
        ax_u2.scatter(xy[m, 0], xy[m, 1], c=col, s=sz, linewidths=0, rasterized=True, alpha=al)
    ax_u2.set_xlim(-16.2, 13.0)
    ax_u2.set_ylim(-16.0, 16.0)
    ax_u2.set_xticks([-10, 0, 10])
    ax_u2.set_yticks([-10, 0, 10])
    ax_u2.tick_params(labelsize=7.8, length=3.0, width=0.85)
    ax_u2.set_xlabel("UMAP-1", fontsize=9.2, labelpad=2)
    ax_u2.set_ylabel("UMAP-2", fontsize=9.2, labelpad=2)
    ax_u2.spines["top"].set_visible(False)
    ax_u2.spines["right"].set_visible(False)
    ax_u2.spines["left"].set_linewidth(0.95)
    ax_u2.spines["bottom"].set_linewidth(0.95)

    handles_s = [
        plt.Line2D([0], [0], marker="o", linestyle="None", markersize=5.6,
                   markerfacecolor=pal["status_abn"], markeredgecolor="none", label="异常工况"),
        plt.Line2D([0], [0], marker="o", linestyle="None", markersize=5.6,
                   markerfacecolor=pal["status_ctrl"], markeredgecolor="none", label="对照工况"),
        plt.Line2D([0], [0], marker="o", linestyle="None", markersize=5.6,
                   markerfacecolor=pal["status_ref"], markeredgecolor="none", label="基准参考"),
    ]
    leg_s = fig.legend(
        handles=handles_s, title="工况状态", loc="center left",
        bbox_to_anchor=(0.718, 0.875), frameon=False, fontsize=8.2,
        title_fontsize=8.8, labelspacing=0.46, handletextpad=0.35, borderaxespad=0,
    )
    leg_s.get_title().set_fontweight("bold")

    # Panel A right: two stacked pie charts
    pie_specs = [
        (fig.add_axes([0.812, 0.874, 0.145, 0.106]), "异常工况",
         [75.1, 4.4, 8.2, 5.1, 4.0, 1.5, 1.1, 0.6], "75.1%", "4.4%", 82),
        (fig.add_axes([0.812, 0.758, 0.145, 0.106]), "对照工况",
         [76.9, 9.8, 4.9, 3.2, 2.7, 1.2, 0.8, 0.5], "76.9%", "9.8%", 84),
    ]
    for ax_p, ptitle, vals, main_pct, sub_pct, start_deg in pie_specs:
        ax_p.pie(
            vals, colors=pal["umap"], startangle=start_deg, counterclock=True,
            wedgeprops=dict(linewidth=0.25, edgecolor="#FFFFFF"),
        )
        ax_p.set_title(ptitle, fontsize=9.2, fontweight="bold", pad=2)
        ax_p.set_aspect("equal")
        # Inside text for cluster A (bottom slice)
        ax_p.text(0.0, -0.25, f"簇群 A\n({main_pct})", ha="center", va="center",
                  fontsize=7.4, color="#141414", linespacing=1.15)
        # Outside right label for cluster B (orange slice on right)
        ax_p.annotate(
            f"簇群 B\n({sub_pct})", xy=(0.94, 0.08), xytext=(1.10, 0.06),
            ha="left", va="center", fontsize=7.0, color="#1E1E1E", linespacing=1.12,
            arrowprops=dict(arrowstyle="-", color="#4A4A4A", lw=0.65, shrinkA=1, shrinkB=1),
            annotation_clip=False,
        )

    fig.text(0.015, 0.978, "A", fontsize=14.5, fontweight="bold", va="top", ha="left")

    # =========================================================================
    # PANEL B: Log-scale enrichment ratio bar chart (19 features)
    # =========================================================================
    ax_b = fig.add_axes([0.070, 0.562, 0.732, 0.168])
    b_labels = [
        "特征M01\n(位点1429)", "特征M02\n(位点484)", "特征M03\n(位点483)",
        "特征M04\n(位点1371)", "特征M05\n(位点380)", "特征M04\n(位点882)",
        "特征M04\n(位点1194)", "特征M06\n(位点591)", "特征M04\n(位点1699)",
        "特征M04\n(位点1188)", "特征M04\n(位点860)", "特征M02\n(位点326)",
        "特征M01\n(位点638)", "特征M02\n(位点468)", "特征M07\n(位点280)",
        "特征M07\n(位点204)", "特征M01\n(位点1851)", "特征M04\n(位点1337)",
        "特征M08\n(位点473)",
    ]
    b_vals = np.array([
        438, 194, 150, 148, 60, 56, 48, 35, 33, 30,
        22, 19, 18, 16, 7, 4, 2, 1, 0.25,
    ], dtype=float)
    # 0=异常工况, 1=对照工况
    b_grp = np.array([0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 1, 1, 0, 1, 0, 0, 1, 0, 0])

    x_b = np.arange(len(b_vals))
    w_b = 0.56
    ax_b.set_yscale("log")
    for i, (val, grp) in enumerate(zip(b_vals, b_grp)):
        col = pal["bar_abn"] if grp == 0 else pal["bar_ctrl"]
        if val > 1.0:
            ax_b.bar(i, val - 1.0, bottom=1.0, width=w_b, color=col,
                     edgecolor="#181818", linewidth=0.95, zorder=3)
            txt = f"{int(val)}"
            ax_b.text(i, val * 1.15, txt, ha="center", va="bottom", fontsize=7.2, color="#1E1E1E")
        elif val == 1.0:
            ax_b.plot([i - w_b / 2, i + w_b / 2], [1.0, 1.0], color="#181818", lw=1.6, zorder=4)
            ax_b.text(i, 1.18, "1", ha="center", va="bottom", fontsize=7.2, color="#1E1E1E")
        else:
            # Downward hatched bar from 1.0 down to 0.25
            rect = Rectangle(
                (i - w_b / 2, val), w_b, 1.0 - val,
                facecolor="#FFFFFF", edgecolor=col, hatch="///", linewidth=1.2, zorder=3,
            )
            ax_b.add_patch(rect)
            border = Rectangle(
                (i - w_b / 2, val), w_b, 1.0 - val,
                facecolor="none", edgecolor="#181818", linewidth=0.95, zorder=4,
            )
            ax_b.add_patch(border)
            ax_b.text(i, val * 0.86, "0.25", ha="center", va="top", fontsize=6.8, color="#1E1E1E")

    ax_b.axhline(1.0, color="#222222", linestyle=(0, (6, 4)), linewidth=1.1, zorder=2)
    ax_b.set_xlim(-0.75, len(b_vals) - 0.25)
    ax_b.set_ylim(0.10, 1150)
    ax_b.set_yticks([1, 10, 100, 1000])
    ax_b.set_yticklabels(["1", "10", "100", "1000"], fontsize=7.8)
    ax_b.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax_b.set_xticks(x_b)
    # 62 deg rotation guarantees zero axis-aligned bounding-box overlaps on all 19 labels
    ax_b.set_xticklabels(b_labels, rotation=62, ha="right", rotation_mode="anchor",
                         fontsize=5.85, linespacing=1.02)
    ax_b.tick_params(axis="x", length=2.8, width=0.8, pad=1.8)
    ax_b.tick_params(axis="y", length=3.2, width=0.85)
    ax_b.set_ylabel("富集比值\n(通道A+/通道B+)", fontsize=9.0, labelpad=4)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.95)
    ax_b.spines["bottom"].set_linewidth(0.95)

    handles_b = [
        Rectangle((0, 0), 1, 1, facecolor=pal["bar_abn"], edgecolor="#181818", linewidth=0.9, label="异常工况"),
        Rectangle((0, 0), 1, 1, facecolor=pal["bar_ctrl"], edgecolor="#181818", linewidth=0.9, label="对照工况"),
    ]
    ax_b.legend(
        handles=handles_b, loc="upper right", bbox_to_anchor=(0.94, 0.98),
        ncol=2, frameon=False, fontsize=8.4, handlelength=1.15, handleheight=1.15, columnspacing=1.3,
    )

    fig.text(0.015, 0.744, "B", fontsize=14.5, fontweight="bold", va="top", ha="left")

    # =========================================================================
    # PANEL C: Boxplot comparing control vs abnormal
    # =========================================================================
    ax_c = fig.add_axes([0.876, 0.562, 0.098, 0.166])
    ctrl_vals = np.array([0.008, 0.009, 0.011, 0.012, 0.015, 0.025, 0.045, 0.100])
    abn_vals = np.array([0.007, 0.009, 0.012, 0.021, 0.036, 0.062, 0.088, 0.106, 0.114, 0.145, 0.246])

    bp = ax_c.boxplot(
        [ctrl_vals, abn_vals], positions=[0, 1], widths=0.66,
        patch_artist=True, showfliers=False,
        medianprops=dict(color="#111111", linewidth=2.1),
        whiskerprops=dict(color="#181818", linewidth=1.15),
        capprops=dict(color="none"),
        boxprops=dict(linewidth=1.15, edgecolor="#181818"),
    )
    bp["boxes"][0].set_facecolor(pal["box_ctrl_face"])
    bp["boxes"][1].set_facecolor(pal["box_abn_face"])

    j_ctrl = rng.uniform(-0.14, 0.14, len(ctrl_vals))
    j_abn = rng.uniform(-0.14, 0.14, len(abn_vals))
    ax_c.scatter(0 + j_ctrl, ctrl_vals, s=11, color=pal["box_ctrl_dot"], edgecolor="none", alpha=0.88, zorder=4)
    ax_c.scatter(1 + j_abn, abn_vals, s=11, color=pal["box_abn_dot"], edgecolor="none", alpha=0.88, zorder=4)

    # Significance bracket & text
    ax_c.plot([0, 1], [0.264, 0.264], color="#222222", lw=0.85, clip_on=False)
    ax_c.text(0.5, 0.269, "$p = 0.096$\n提升 400%", ha="center", va="bottom",
              fontsize=7.3, linespacing=1.15, clip_on=False)

    ax_c.set_xlim(-0.58, 1.58)
    ax_c.set_ylim(-0.006, 0.266)
    ax_c.set_yticks([0.00, 0.05, 0.10, 0.15, 0.20, 0.25])
    ax_c.set_yticklabels(["0.00", "0.05", "0.10", "0.15", "0.20", "0.25"], fontsize=7.2)
    ax_c.set_xticks([0, 1])
    ax_c.set_xticklabels(["对照", "异常"], fontsize=7.8)
    ax_c.set_ylabel("通道A+响应占比", fontsize=8.4, labelpad=3)
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.95)
    ax_c.spines["bottom"].set_linewidth(0.95)
    ax_c.tick_params(length=2.8, width=0.8)

    fig.text(0.818, 0.744, "C", fontsize=14.5, fontweight="bold", va="top", ha="left")

    # =========================================================================
    # PANEL D: 4 compact bar + jitter sub-panels
    # =========================================================================
    d_specs = [
        ("特征M04\n(位点1194)", [0.242, 0.004, 0.045, 0.039], [0.008, 0.002, 0.003, 0.004], [0.0, 0.1, 0.2], 0.275, "{:.1f}"),
        ("特征M04\n(位点1371)", [0.114, 0.001, 0.006, 0.012], [0.015, 0.001, 0.002, 0.007], [0.00, 0.05, 0.10], 0.142, "{:.2f}"),
        ("特征M01\n(位点1429)", [0.114, 0.001, 0.031, 0.021], [0.006, 0.001, 0.002, 0.004], [0.00, 0.05, 0.10], 0.128, "{:.2f}"),
        ("特征M02\n(位点484)", [0.042, 0.001, 0.005, 0.002], [0.004, 0.001, 0.002, 0.001], [0.00, 0.02, 0.04], 0.049, "{:.2f}"),
    ]
    d_xlabels = ["通道A+", "通道B+", "通道B-", "通道C+"]
    d_w = 0.114
    d_gap = 0.043
    d_x0 = 0.068

    for k, (dtitle, means, sems, yticks, ymax, yfmt) in enumerate(d_specs):
        ax_d = fig.add_axes([d_x0 + k * (d_w + d_gap), 0.308, d_w, 0.132])
        x_d = np.arange(4)
        for j in range(4):
            ax_d.bar(j, means[j], width=0.64, facecolor=pal["d_faces"][j],
                     edgecolor="#181818", linewidth=0.95, zorder=2)
            # Error bar
            lo = max(0.0, means[j] - sems[j])
            hi = means[j] + sems[j]
            ax_d.plot([j, j], [lo, hi], color="#181818", lw=1.05, zorder=4)
            ax_d.plot([j - 0.11, j + 0.11], [hi, hi], color="#181818", lw=1.05, zorder=4)
            if lo > 0:
                ax_d.plot([j - 0.11, j + 0.11], [lo, lo], color="#181818", lw=1.05, zorder=4)
            # Replicate dots
            n_rep = 3 if j == 0 else (4 if (k == 1 and j == 3) else 3)
            offsets = rng.normal(0, sems[j] * 0.9, size=n_rep)
            pts_y = np.clip(means[j] + offsets, 0.0005, ymax * 0.98)
            pts_x = j + rng.uniform(-0.14, 0.14, size=n_rep)
            ax_d.scatter(pts_x, pts_y, s=11.5, color=pal["d_dots"][j], edgecolor="none", alpha=0.95, zorder=5)

        ax_d.set_title(dtitle, fontsize=8.1, pad=5, linespacing=1.15)
        ax_d.set_xlim(-0.55, 3.55)
        ax_d.set_ylim(0.0, ymax)
        ax_d.set_yticks(yticks)
        ax_d.set_yticklabels([yfmt.format(v) for v in yticks], fontsize=7.1)
        ax_d.set_xticks(x_d)
        ax_d.set_xticklabels(d_xlabels, rotation=54, ha="right", rotation_mode="anchor", fontsize=6.4)
        ax_d.tick_params(length=2.6, width=0.8, pad=1.8)
        ax_d.spines["top"].set_visible(False)
        ax_d.spines["right"].set_visible(False)
        ax_d.spines["left"].set_linewidth(0.95)
        ax_d.spines["bottom"].set_linewidth(0.95)
        if k == 0:
            ax_d.set_ylabel("特征偏移占比", fontsize=8.9, labelpad=3)

    fig.text(0.015, 0.476, "D", fontsize=14.5, fontweight="bold", va="top", ha="left")

    # =========================================================================
    # PANEL F: Correlation scatter with regression line & 95% CI ribbon
    # =========================================================================
    ax_f = fig.add_axes([0.715, 0.308, 0.258, 0.150])
    fx = np.array([0.011, 0.010, 0.021, 0.022, 0.023, 0.045, 0.087, 0.111, 0.114, 0.118, 0.249])
    fy = np.array([0.091, 0.022, 0.027, 0.001, 0.204, 0.256, 0.174, 0.335, 0.109, 0.178, 0.276])
    slope, intercept, r_val, _, _ = stats.linregress(fx, fy)
    x_grid = np.linspace(0.008, 0.252, 80)
    y_hat = intercept + slope * x_grid
    # 95% confidence band for regression mean
    n_f = len(fx)
    y_pred = intercept + slope * fx
    s_err = np.sqrt(np.sum((fy - y_pred) ** 2) / (n_f - 2))
    t_crit = stats.t.ppf(0.975, df=n_f - 2)
    x_mean = np.mean(fx)
    sxx = np.sum((fx - x_mean) ** 2)
    ci = t_crit * s_err * np.sqrt(1.0 / n_f + (x_grid - x_mean) ** 2 / sxx)

    ax_f.fill_between(x_grid, y_hat - ci, y_hat + ci, color=pal["reg_band"], alpha=0.68, linewidth=0, zorder=1)
    ax_f.plot(x_grid, y_hat, color=pal["reg_line"], linewidth=2.3, zorder=2)
    ax_f.scatter(fx, fy, s=18, color="#1D1D1D", edgecolor="none", zorder=3)

    ax_f.set_title(f"Pearson 相关系数 $r = {r_val:.2f}$", fontsize=8.8, pad=6)
    ax_f.set_xlim(-0.005, 0.262)
    ax_f.set_ylim(-0.015, 0.435)
    ax_f.set_xticks([0.00, 0.05, 0.10, 0.15, 0.20, 0.25])
    ax_f.set_xticklabels(["0.00", "0.05", "0.10", "0.15", "0.20", "0.25"], fontsize=7.2)
    ax_f.set_yticks([0.0, 0.1, 0.2, 0.3, 0.4])
    ax_f.set_yticklabels(["0.0", "0.1", "0.2", "0.3", "0.4"], fontsize=7.2)
    ax_f.set_xlabel("通道A+响应占比", fontsize=8.5, labelpad=3)
    ax_f.set_ylabel("参考通道响应占比", fontsize=8.5, labelpad=3)
    ax_f.spines["top"].set_visible(False)
    ax_f.spines["right"].set_visible(False)
    ax_f.spines["left"].set_linewidth(0.95)
    ax_f.spines["bottom"].set_linewidth(0.95)
    ax_f.tick_params(length=2.8, width=0.8)

    fig.text(0.648, 0.476, "F", fontsize=14.5, fontweight="bold", va="top", ha="left")

    # =========================================================================
    # PANEL E: Left schematic manifold + 5 zones × 7 features horizontal bars
    # =========================================================================
    fig.text(0.015, 0.270, "E", fontsize=14.5, fontweight="bold", va="top", ha="left")

    sch_box = [0.012, 0.068, 0.122, 0.136]
    ax_sch = fig.add_axes(sch_box)
    _draw_layered_schematic(ax_sch, pal["zones"], pal["zones_dark"])

    # Zone labels & clean leader lines in figure coordinates
    zone_names = ["分区一", "分区二", "分区三", "分区四", "分区五"]
    zone_anchors_local = [(0.26, 0.80), (0.68, 0.72), (0.84, 0.47), (0.46, 0.45), (0.61, 0.27)]
    row_centers_y = [0.218, 0.177, 0.136, 0.095, 0.054]
    label_x = 0.215

    for zi in range(5):
        ax_x = sch_box[0] + zone_anchors_local[zi][0] * sch_box[2]
        ax_y = sch_box[1] + zone_anchors_local[zi][1] * sch_box[3]
        ly = row_centers_y[zi]
        line = matplotlib.lines.Line2D(
            [ax_x, label_x - 0.052], [ax_y, ly],
            transform=fig.transFigure, color="#303030", linewidth=0.75, zorder=10,
        )
        fig.add_artist(line)
        fig.text(
            label_x, ly, zone_names[zi],
            ha="right", va="center", fontsize=8.3, color="#1A1A1A",
        )

    # 7 columns of 5 horizontal bar pairs
    e_cols = [
        ("特征M04\n(位点1194)", 0.265, [0.00, 0.10, 0.20], ["0.00", "0.10", "0.20"],
         [(0.225, 0.015), (0.115, 0.001), (0.125, 0.025), (0.145, 0.014), (0.162, 0.002)],
         [(0.022, 0.010), (0.068, 0.001), (0.038, 0.028), (0.052, 0.012), (0.031, 0.002)]),
        ("特征M04\n(位点1188)", 0.265, [0.0, 0.1, 0.2], ["0.0", "0.1", "0.2"],
         [(0.095, 0.002), (0.118, 0.001), (0.120, 0.001), (0.218, 0.001), (0.092, 0.001)],
         [(0.025, 0.002), (0.024, 0.001), (0.026, 0.001), (0.028, 0.001), (0.022, 0.001)]),
        ("特征M01\n(位点1429)", 0.130, [0.00, 0.05, 0.10], ["0.00", "0.05", "0.10"],
         [(0.112, 0.001), (0.096, 0.001), (0.108, 0.001), (0.098, 0.001), (0.028, 0.001)],
         [(0.014, 0.001), (0.012, 0.001), (0.012, 0.001), (0.014, 0.001), (0.016, 0.001)]),
        ("特征M02\n(位点484)", 0.088, [0.00, 0.05], ["0.00", "0.05"],
         [(0.038, 0.001), (0.049, 0.006), (0.072, 0.004), (0.026, 0.002), (0.018, 0.001)],
         [(0.010, 0.001), (0.014, 0.004), (0.008, 0.004), (0.015, 0.002), (0.012, 0.001)]),
        ("特征M01\n(位点638)", 0.064, [0.00, 0.05], ["0.00", "0.05"],
         [(0.018, 0.001), (0.034, 0.001), (0.051, 0.001), (0.032, 0.001), (0.014, 0.001)],
         [(0.010, 0.001), (0.012, 0.001), (0.006, 0.001), (0.010, 0.001), (0.007, 0.001)]),
        ("特征M07\n(位点280)", 0.064, [0.00, 0.05], ["0.00", "0.05"],
         [(0.019, 0.006), (0.015, 0.002), (0.024, 0.001), (0.014, 0.001), (0.008, 0.001)],
         [(0.009, 0.006), (0.022, 0.002), (0.003, 0.001), (0.008, 0.001), (0.005, 0.001)]),
        ("特征M07\n(位点204)", 0.056, [0.00, 0.05], ["0.00", "0.05"],
         [(0.008, 0.004), (0.022, 0.003), (0.006, 0.006), (0.008, 0.003), (0.010, 0.004)],
         [(0.006, 0.004), (0.029, 0.003), (0.008, 0.006), (0.010, 0.003), (0.006, 0.004)]),
    ]

    e_x0 = 0.285
    e_w = 0.084
    e_gap = 0.0155
    row_h = 0.031

    for ci, (ctitle, xlim, xticks, xtlabs, vals, errs) in enumerate(e_cols):
        cx = e_x0 + ci * (e_w + e_gap)
        fig.text(cx + e_w / 2.0, 0.242, ctitle, ha="center", va="bottom",
                 fontsize=7.3, linespacing=1.12, color="#181818")
        for ri in range(5):
            ry = row_centers_y[ri] - row_h / 2.0
            ax_e = fig.add_axes([cx, ry, e_w, row_h])
            v_a, v_b = vals[ri]
            e_a, e_b = errs[ri]
            # Top bar (y=1): 通道A+, bottom bar (y=0): 通道B+
            ax_e.barh(1.0, v_a, height=0.62, facecolor=pal["zones"][ri],
                      edgecolor="#181818", linewidth=1.0, zorder=2)
            ax_e.barh(0.0, v_b, height=0.62, facecolor="#F7F7F7",
                      edgecolor="#181818", linewidth=1.0, zorder=2)
            # Horizontal error bars
            ax_e.plot([max(0.0, v_a - e_a), v_a + e_a], [1.0, 1.0], color="#181818", lw=1.08, zorder=3)
            ax_e.plot([max(0.0, v_b - e_b), v_b + e_b], [0.0, 0.0], color="#181818", lw=1.08, zorder=3)

            ax_e.set_xlim(0.0, xlim)
            ax_e.set_ylim(-0.65, 1.65)
            ax_e.set_yticks([0.0, 1.0])
            if ci == 0:
                ax_e.set_yticklabels(["通道B+", "通道A+"], fontsize=7.0, color="#1A1A1A")
                ax_e.tick_params(axis="y", length=2.4, width=0.8, pad=2.0)
            else:
                ax_e.set_yticklabels([])
                ax_e.tick_params(axis="y", length=0)

            ax_e.set_xticks(xticks)
            if ri == 4:
                ax_e.set_xticklabels(xtlabs, fontsize=6.3)
                ax_e.tick_params(axis="x", length=2.4, width=0.8, pad=1.8)
            else:
                ax_e.set_xticklabels([])
                ax_e.tick_params(axis="x", length=0)

            ax_e.spines["top"].set_visible(False)
            ax_e.spines["right"].set_visible(False)
            ax_e.spines["left"].set_linewidth(0.88)
            ax_e.spines["bottom"].set_linewidth(0.88)

    # Shared bottom x-axis title centered cleanly below row-5 tick labels
    e_center_x = e_x0 + (7 * e_w + 6 * e_gap) / 2.0
    fig.text(e_center_x, 0.005, "特征偏移占比", ha="center", va="bottom", fontsize=9.0, color="#181818")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
