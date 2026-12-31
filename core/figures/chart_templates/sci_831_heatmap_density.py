# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle
from matplotlib.collections import LineCollection
import numpy as np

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


def _build_colors():
    """Return palette and continuous colormap honoring theme env overrides."""
    has_pal_override = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact reference discrete colors
    default_strip = [
        "#FEFB00",  # yellow
        "#9900F0",  # purple
        "#00F9FA",  # cyan
        "#8FF291",  # light green
        "#D0B1D4",  # lavender
        "#FF7F0E",  # orange
        "#00B140",  # green
        "#FF1414",  # red
    ]
    # Bar order (left -> right): 核心区, 调控区, 过渡区, 自然区
    default_bars = [
        "#C174F4",  # purple (核心区 / Urban)
        "#12BDC6",  # teal   (调控区 / Managed)
        "#70A800",  # olive  (过渡区 / Edge)
        "#F6766D",  # coral  (自然区 / Wild)
    ]
    default_cmap = LinearSegmentedColormap.from_list(
        "ref_gamma",
        [
            (0.00, "#E62210"),
            (0.16, "#FF7F00"),
            (0.32, "#FCF20A"),
            (0.50, "#1CD818"),
            (0.68, "#00DCE8"),
            (0.84, "#1E42F5"),
            (1.00, "#161AD4"),
        ],
    )

    if has_pal_override:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        bars = pal[:4]
        strip = [pal[i % len(pal)] for i in range(8)]
        if cmap_env:
            cmap = plt.get_cmap(cmap_env)
        else:
            cmap_stops = pal[:min(6, len(pal))]
            if len(cmap_stops) < 2:
                cmap_stops = [cmap_stops[0], "#FFFFFF"]
            cmap = LinearSegmentedColormap.from_list("override_pal_cmap", cmap_stops)
    elif cmap_env:
        cmap = plt.get_cmap(cmap_env)
        bars = [matplotlib.colors.to_hex(cmap(t)) for t in (0.15, 0.38, 0.62, 0.85)]
        strip = [matplotlib.colors.to_hex(cmap(t)) for t in np.linspace(0.08, 0.92, 8)]
    else:
        bars = default_bars
        strip = default_strip
        cmap = default_cmap

    return bars, strip, cmap


def _draw_grad_rect_segment(ax, x0, y0, x1, y1, v0, v1, lw_pts, cmap, norm,
                            border_pts=0.85, outline_only=False, fill_only=False):
    """Draw a horizontal or vertical segment with smooth color interpolation and crisp border."""
    if not fill_only:
        ax.plot(
            [x0, x1], [y0, y1],
            color="#0B0B0B",
            linewidth=lw_pts + 2.0 * border_pts,
            solid_capstyle="projecting",
            zorder=2,
        )
    if not outline_only:
        n = 48 if (abs(x1 - x0) > 0.08 or abs(y1 - y0) > 0.08) else 18
        xs = np.linspace(x0, x1, n)
        ys = np.linspace(y0, y1, n)
        vs = np.linspace(v0, v1, n)
        pts = np.array([xs, ys]).T.reshape(-1, 1, 2)
        segs = np.concatenate([pts[:-1], pts[1:]], axis=1)
        seg_vals = 0.5 * (vs[:-1] + vs[1:])
        colors = cmap(norm(np.clip(seg_vals, 484.0, 958.0)))
        lc = LineCollection(segs, colors=colors, linewidths=lw_pts, capstyle="butt", zorder=3)
        ax.add_collection(lc)


def _generate_skyline(xs):
    """Generate the top skyline silhouette and basal/tip metric values matching reference rhythm."""
    rng = np.random.default_rng(831)
    y_base = 0.700
    n = len(xs)

    # Piecewise smooth baseline height of the comb
    ys = np.full(n, 0.720) + rng.uniform(-0.004, 0.005, size=n)

    # Slight gentle arch around middle-left
    ys += 0.008 * np.exp(-((xs - 0.30) / 0.14) ** 2)
    ys += 0.005 * np.exp(-((xs - 0.55) / 0.16) ** 2)

    # Lower right-side purple/cyan/orange/green cluster heights
    mask_purple = (xs >= 0.712) & (xs <= 0.748)
    ys[mask_purple] = 0.713 + rng.uniform(-0.004, 0.007, size=mask_purple.sum())
    mask_cyan = (xs > 0.748) & (xs <= 0.808)
    ys[mask_cyan] = 0.733 + rng.uniform(-0.005, 0.008, size=mask_cyan.sum())
    mask_lgreen_l = (xs > 0.808) & (xs <= 0.832)
    ys[mask_lgreen_l] = 0.744 + rng.uniform(-0.004, 0.009, size=mask_lgreen_l.sum())
    mask_lgreen_r = (xs > 0.832) & (xs <= 0.885)
    ys[mask_lgreen_r] = 0.736 + rng.uniform(-0.004, 0.008, size=mask_lgreen_r.sum())
    mask_tail = xs > 0.885
    ys[mask_tail] = 0.724 + rng.uniform(-0.004, 0.006, size=mask_tail.sum())

    # Prominent spikes matching reference (x_center, width, target_y)
    spikes = [
        (0.082, 0.0030, 0.740),
        (0.095, 0.0035, 0.758),
        (0.146, 0.0035, 0.738),
        (0.155, 0.0032, 0.847),  # tallest blue spike
        (0.184, 0.0030, 0.735),
        (0.207, 0.0035, 0.740),
        (0.244, 0.0032, 0.734),
        (0.298, 0.0034, 0.773),  # tall spike
        (0.341, 0.0030, 0.742),
        (0.350, 0.0030, 0.752),
        (0.357, 0.0030, 0.758),
        (0.382, 0.0032, 0.755),
        (0.408, 0.0030, 0.744),
        (0.433, 0.0034, 0.777),  # tall yellow-green-blue spike
        (0.494, 0.0030, 0.753),
        (0.525, 0.0036, 0.742),
        (0.609, 0.0034, 0.753),
        (0.644, 0.0032, 0.783),  # tall blue spike
        (0.703, 0.0030, 0.740),
        (0.758, 0.0032, 0.753),  # red spike in cyan group
        (0.770, 0.0032, 0.746),
        (0.813, 0.0034, 0.770),  # yellow-orange spike in light green
        (0.824, 0.0032, 0.758),
        (0.852, 0.0032, 0.755),  # blue peak in light green right
        (0.876, 0.0030, 0.742),
        (0.916, 0.0032, 0.738),
    ]
    for xc, hw, yh in spikes:
        w = np.abs(xs - xc) <= hw
        if np.any(w):
            ys[w] = np.maximum(ys[w], yh)

    # Tip values (958 = deep blue, 484 = red/orange)
    v_top = np.full(n, 925.0) + rng.uniform(-22.0, 28.0, size=n)
    v_bot = np.full(n, 895.0) + rng.uniform(-35.0, 35.0, size=n)

    # Localized colorful patches along the comb (matching ancestral transitions)
    patches = [
        # (xc, half_width, v_bot_target, v_top_target)
        (0.095, 0.006, 610, 665),
        (0.207, 0.007, 650, 740),
        (0.244, 0.006, 730, 820),
        (0.254, 0.006, 760, 880),
        (0.350, 0.008, 635, 760),
        (0.357, 0.006, 625, 710),
        (0.433, 0.006, 645, 665),  # yellow-green spike
        (0.525, 0.008, 645, 740),
        (0.578, 0.009, 540, 665),  # orange-red patch
        (0.703, 0.006, 515, 615),  # red-orange patch
        (0.728, 0.017, 640, 505),  # purple strip green base -> red/orange tips
        (0.778, 0.029, 710, 500),  # cyan strip green base -> red/orange/yellow tips
        (0.818, 0.014, 700, 600),  # light green left green base -> yellow-orange peak
        (0.855, 0.024, 840, 915),  # light green right blue-green
        (0.915, 0.036, 922, 938),  # far right blue
    ]
    for xc, hw, vb, vt in patches:
        dist = np.abs(xs - xc)
        m = dist <= hw
        if np.any(m):
            alpha = 1.0 - 0.35 * (dist[m] / hw) ** 2
            v_bot[m] = v_bot[m] * (1.0 - alpha) + vb * alpha
            v_top[m] = v_top[m] * (1.0 - alpha) + vt * alpha

    # Extra crisp contrast for specific reference spikes
    for xc, hw, vb, vt in [
        (0.155, 0.0038, 910, 945),
        (0.298, 0.0038, 900, 940),
        (0.433, 0.0032, 690, 615),
        (0.644, 0.0038, 920, 945),
        (0.758, 0.0036, 520, 495),
        (0.813, 0.0036, 610, 590),
    ]:
        m = np.abs(xs - xc) <= hw
        if np.any(m):
            v_bot[m] = vb
            v_top[m] = vt

    # Make purple cluster slightly serrated with tiny green flecks
    idx_p = np.where((xs >= 0.713) & (xs <= 0.747))[0]
    for k, i in enumerate(idx_p):
        if k % 4 == 1:
            v_bot[i] = 720.0
        elif k % 3 == 0:
            v_top[i] = 495.0

    # Small cyan/green underglow along left comb base
    for xc, hw, vb in [
        (0.088, 0.012, 740),
        (0.175, 0.015, 760),
        (0.300, 0.012, 780),
        (0.340, 0.014, 720),
        (0.425, 0.016, 730),
        (0.518, 0.015, 740),
        (0.610, 0.018, 760),
    ]:
        m = np.abs(xs - xc) <= hw
        if np.any(m):
            v_bot[m] = np.minimum(v_bot[m], vb + 40 * (np.abs(xs[m] - xc) / hw))

    v_bot = np.clip(v_bot, 484.0, 958.0)
    v_top = np.clip(v_top, 484.0, 958.0)
    return y_base, ys, v_bot, v_top


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    bar_colors, strip_colors, cmap = _build_colors()
    norm = Normalize(vmin=484.0, vmax=958.0)

    # Exact aspect ratio 1830 / 989 = 1.8504
    fig = plt.figure(figsize=(9.25, 5.0), facecolor="#FFFFFF")

    # Full-canvas axes for top strip, tree, colorbar, and annotations
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.axis("off")

    # Invisible corner anchors to lock exact aspect ratio under bbox_inches="tight"
    ax_bg.plot([0.0, 1.0], [0.0, 1.0], color="#FFFFFF", alpha=0.0, lw=0.1)

    # Panel label "d"
    ax_bg.text(
        0.039, 0.884, "d",
        fontsize=15.0, fontweight="bold", color="#000000",
        ha="left", va="center",
    )

    # Top strip title
    ax_bg.text(
        0.495, 0.912, "环境类型",
        fontsize=11.0, color="#111111",
        ha="center", va="center",
    )

    # Top habitat categorical strip (staggered heights exactly like reference)
    strip_specs = [
        # (x0, x1, y0, h, color_idx)
        (0.076, 0.711, 0.855, 0.024, 0),  # yellow
        (0.712, 0.748, 0.838, 0.024, 1),  # purple
        (0.751, 0.808, 0.855, 0.024, 2),  # cyan
        (0.809, 0.885, 0.838, 0.024, 3),  # light green
        (0.887, 0.900, 0.855, 0.024, 4),  # lavender
        (0.902, 0.911, 0.838, 0.024, 5),  # orange
        (0.914, 0.946, 0.855, 0.024, 6),  # green
        (0.950, 0.954, 0.838, 0.024, 7),  # red
    ]
    for x0, x1, y0, h, ci in strip_specs:
        ax_bg.add_patch(
            Rectangle((x0, y0), x1 - x0, h, facecolor=strip_colors[ci], edgecolor="none", zorder=3)
        )

    # ------------------------------------------------------------------
    # Phylogenetic Tree Backbone + Comb Skyline
    # ------------------------------------------------------------------
    # Major backbone segments: (x0, y0, x1, y1, v0, v1, lw_pts)
    lw_main = 3.9
    backbone = [
        # Bottom-most deepest loop (far right, royal blue)
        (0.906, 0.244, 0.953, 0.244, 948, 952, lw_main),
        (0.906, 0.244, 0.906, 0.431, 948, 942, lw_main),
        (0.953, 0.244, 0.953, 0.696, 952, 922, lw_main),
        # Second loop up
        (0.865, 0.431, 0.953, 0.431, 926, 946, lw_main),
        (0.865, 0.431, 0.865, 0.539, 926, 916, lw_main),
        # Third loop up
        (0.781, 0.539, 0.953, 0.539, 906, 938, lw_main),
        (0.781, 0.539, 0.781, 0.637, 906, 868, lw_main),
        # Right internal U-dip inside third loop
        (0.904, 0.637, 0.916, 0.637, 922, 930, lw_main),
        (0.904, 0.637, 0.904, 0.714, 922, 928, lw_main),
        (0.916, 0.637, 0.916, 0.714, 930, 930, lw_main),
        # Fourth long horizontal bar (cyan -> blue)
        (0.652, 0.637, 0.909, 0.637, 818, 920, lw_main),
        (0.652, 0.637, 0.652, 0.658, 818, 804, lw_main),
        (0.888, 0.637, 0.888, 0.718, 912, 916, lw_main),
        # Fifth long horizontal bar (green -> cyan)
        (0.415, 0.658, 0.888, 0.658, 742, 855, lw_main),
        (0.415, 0.658, 0.415, 0.680, 742, 725, lw_main),
        # Sixth main long horizontal bar (green left -> yellow-green right)
        (0.081, 0.680, 0.793, 0.680, 730, 685, lw_main),
        (0.081, 0.680, 0.081, 0.706, 730, 835, lw_main),
        # Orange vertical stem dropping from purple cluster into cyan-green bar
        (0.713, 0.658, 0.713, 0.714, 560, 525, lw_main - 0.6),
        # Subtree steps under cyan and light-green clusters
        (0.755, 0.669, 0.793, 0.669, 600, 635, lw_main - 0.6),
        (0.755, 0.669, 0.755, 0.728, 600, 525, lw_main - 0.6),
        (0.793, 0.669, 0.793, 0.688, 635, 650, lw_main - 0.6),
        (0.785, 0.688, 0.825, 0.688, 645, 685, lw_main - 0.6),
        (0.785, 0.688, 0.785, 0.726, 645, 535, lw_main - 0.6),
        (0.825, 0.688, 0.825, 0.720, 685, 665, lw_main - 0.6),
        (0.825, 0.712, 0.836, 0.712, 695, 725, lw_main - 0.6),
        (0.836, 0.712, 0.836, 0.730, 725, 810, lw_main - 0.6),
        # Upper right connector bar under tail
        (0.888, 0.716, 0.946, 0.716, 916, 926, lw_main - 0.5),
    ]

    # Pass 1: Black outer borders for backbone
    for seg in backbone:
        _draw_grad_rect_segment(
            ax_bg, *seg, cmap=cmap, norm=norm, border_pts=0.75, outline_only=True
        )
    # Pass 2: Inner colored fill for backbone
    for seg in backbone:
        _draw_grad_rect_segment(
            ax_bg, *seg, cmap=cmap, norm=norm, border_pts=0.75, fill_only=True
        )

    # Dense comb of terminal tips along x = 0.076 .. 0.946
    n_tips = 186
    tx = np.linspace(0.076, 0.946, n_tips)
    y_base, ty, v_bot, v_top = _generate_skyline(tx)

    # Slight vertical offset of comb base on purple/cyan/right sections
    yb_arr = np.full(n_tips, y_base)
    yb_arr[(tx >= 0.712) & (tx <= 0.748)] = 0.698
    yb_arr[(tx > 0.748) & (tx <= 0.808)] = 0.720
    yb_arr[(tx > 0.808) & (tx <= 0.832)] = 0.724
    yb_arr[(tx > 0.832) & (tx <= 0.885)] = 0.720
    yb_arr[tx > 0.885] = 0.714

    dx = (tx[1] - tx[0]) * 1.18
    # Draw comb outline as crisp union polygon (black border behind all vertical bars)
    for i in range(n_tips):
        ax_bg.add_patch(
            Rectangle(
                (tx[i] - dx * 0.5 - 0.0014, yb_arr[i] - 0.0028),
                dx + 0.0028,
                (ty[i] - yb_arr[i]) + 0.0056,
                facecolor="#0B0B0B", edgecolor="none", zorder=2,
            )
        )

    # Draw comb vertical gradient fills (rasterized smoothly with small image strip per bar)
    n_grad = 12
    for i in range(n_tips):
        x_l = tx[i] - dx * 0.5
        h_total = ty[i] - yb_arr[i]
        # Skip interior notch holes for crisp fidelity matching reference
        if (0.249 <= tx[i] <= 0.259) or (0.596 <= tx[i] <= 0.624):
            # Upper bar with tiny gap inside
            gap_y0 = yb_arr[i] + 0.006
            gap_y1 = yb_arr[i] + 0.015
            # Draw bottom lip
            c_lip = cmap(norm(v_bot[i]))
            ax_bg.add_patch(
                Rectangle((x_l, yb_arr[i]), dx, 0.006, facecolor=c_lip, edgecolor="none", zorder=3)
            )
            # Draw upper section above hole
            h_up = max(0.004, ty[i] - gap_y1)
            for j in range(n_grad):
                f0 = j / n_grad
                f1 = (j + 1) / n_grad
                val = v_bot[i] * (1.0 - (f0 + f1) * 0.5) + v_top[i] * ((f0 + f1) * 0.5)
                ax_bg.add_patch(
                    Rectangle(
                        (x_l, gap_y1 + f0 * h_up),
                        dx + 0.0002,
                        (f1 - f0) * h_up + 0.0004,
                        facecolor=cmap(norm(val)), edgecolor="none", zorder=3,
                    )
                )
            # Crisp inner border around white hole
            if i == int(np.argmin(np.abs(tx - 0.254))) or i == int(np.argmin(np.abs(tx - 0.610))):
                hw_hole = 0.006 if tx[i] < 0.4 else 0.015
                ax_bg.add_patch(
                    Rectangle(
                        (tx[i] - hw_hole, gap_y0), 2 * hw_hole, gap_y1 - gap_y0,
                        facecolor="#FFFFFF", edgecolor="#0B0B0B", linewidth=0.85, zorder=4,
                    )
                )
            continue

        for j in range(n_grad):
            f0 = j / n_grad
            f1 = (j + 1) / n_grad
            val = v_bot[i] * (1.0 - (f0 + f1) * 0.5) + v_top[i] * ((f0 + f1) * 0.5)
            ax_bg.add_patch(
                Rectangle(
                    (x_l, yb_arr[i] + f0 * h_total),
                    dx + 0.0002,
                    (f1 - f0) * h_total + 0.0004,
                    facecolor=cmap(norm(val)), edgecolor="none", zorder=3,
                )
            )

    # Tiny horizontal black tick accents along bottom of comb so baseline reads crisp
    ax_bg.plot([0.075, 0.711], [0.6975, 0.6975], color="#0B0B0B", lw=0.85, zorder=4)
    ax_bg.plot([0.075, 0.711], [0.6995, 0.6995], color=cmap(norm(890.0)), lw=1.2, zorder=3.5)

    # ------------------------------------------------------------------
    # Horizontal Colorbar below left side of tree
    # ------------------------------------------------------------------
    cb_ax = fig.add_axes([0.102, 0.591, 0.167, 0.013])
    grad = np.linspace(0, 1, 256).reshape(1, -1)
    cb_ax.imshow(grad, aspect="auto", cmap=cmap, origin="lower")
    cb_ax.set_xticks([])
    cb_ax.set_yticks([])
    for sp in cb_ax.spines.values():
        sp.set_edgecolor("#111111")
        sp.set_linewidth(0.75)

    ax_bg.text(0.102, 0.625, "484", fontsize=8.8, color="#111111", ha="center", va="center")
    ax_bg.text(0.1855, 0.625, "γ 多样性", fontsize=9.2, color="#111111", ha="center", va="center")
    ax_bg.text(0.269, 0.625, "958", fontsize=8.8, color="#111111", ha="center", va="center")

    # ------------------------------------------------------------------
    # Grouped Bar Chart Inset (bottom-center)
    # ------------------------------------------------------------------
    ax_bar = fig.add_axes([0.351, 0.198, 0.281, 0.422])
    ax_bar.set_facecolor("#FFFFFF")

    categories = ["全部组分", "关键敏感\n组分", "其他\n组分"]
    labels = ["核心区", "调控区", "过渡区", "自然区"]

    # Means (4 habitats x 3 categories) matching reference heights & colorbar 484..958
    means = np.array([
        [484.0, 53.0, 102.0],   # 核心区 (purple)
        [582.0, 61.0, 140.0],   # 调控区 (teal)
        [835.0, 95.0, 174.0],   # 过渡区 (olive)
        [958.0, 117.0, 260.0],  # 自然区 (coral)
    ])
    errs = np.array([
        [52.0, 12.0, 13.0],
        [64.0, 10.0, 16.0],
        [75.0, 26.0, 15.0],
        [84.0, 10.0, 16.0],
    ])

    x_centers = np.array([0.0, 1.0, 2.0])
    bw = 0.21
    offsets = np.array([-1.5, -0.5, 0.5, 1.5]) * bw

    bars_handles = []
    for i in range(4):
        b = ax_bar.bar(
            x_centers + offsets[i],
            means[i],
            width=bw,
            color=bar_colors[i],
            edgecolor="none",
            zorder=3,
            label=labels[i],
        )
        ax_bar.errorbar(
            x_centers + offsets[i],
            means[i],
            yerr=errs[i],
            fmt="none",
            ecolor="#222222",
            elinewidth=0.8,
            capsize=2.0,
            capthick=0.8,
            zorder=4,
        )
        bars_handles.append(b)

    # Significance brackets ("***")
    bracket_ys = [1142.0, 232.0, 382.0]
    tick_hs = [14.0, 10.0, 12.0]
    for g, (yb, th) in enumerate(zip(bracket_ys, tick_hs)):
        x_l = x_centers[g] + offsets[0] - 0.04
        x_r = x_centers[g] + offsets[3] + 0.04
        ax_bar.plot([x_l, x_l, x_r, x_r], [yb - th, yb, yb, yb - th], color="#222222", lw=0.8, zorder=5)
        ax_bar.text(
            x_centers[g], yb + 12.0, "***",
            fontsize=11.0, fontweight="normal", color="#111111",
            ha="center", va="bottom",
        )

    ax_bar.set_xlim(-0.56, 2.56)
    ax_bar.set_ylim(0, 1315)
    ax_bar.set_xticks(x_centers)
    ax_bar.set_xticklabels(categories, fontsize=8.8, color="#111111")
    ax_bar.set_yticks([0, 250, 500, 750, 1000, 1250])
    ax_bar.set_yticklabels(["0", "250", "500", "750", "1000", "1250"], fontsize=8.8, color="#111111")
    ax_bar.tick_params(axis="both", length=3.2, width=0.7, colors="#222222", pad=4.0)

    ax_bar.set_ylabel("γ 多样性", fontsize=9.8, color="#111111", labelpad=6.0)
    ax_bar.set_xlabel("组分类型", fontsize=9.8, color="#111111", labelpad=6.0)

    for sp in ax_bar.spines.values():
        sp.set_edgecolor("#222222")
        sp.set_linewidth(0.75)

    # Legend on the right side (reversed order to match reference: 自然区 top -> 核心区 bottom)
    leg = ax_bar.legend(
        handles=bars_handles[::-1],
        labels=labels[::-1],
        title="环境类型",
        loc="center left",
        bbox_to_anchor=(1.02, 0.41),
        frameon=False,
        fontsize=8.6,
        title_fontsize=9.1,
        handlelength=1.1,
        handleheight=1.1,
        handletextpad=0.6,
        labelspacing=0.38,
    )
    leg._legend_box.align = "left"

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
