import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Ellipse, FancyArrowPatch
from matplotlib.ticker import FixedLocator, NullFormatter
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


def _get_density_cmap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            # Build a high-contrast theme colormap preserving multi-stop structure
            return LinearSegmentedColormap.from_list("nma_theme_density", pal, N=256)
    stops = [
        (0.00, "#124189"),  # deep FlowJo cobalt outer edge
        (0.28, "#1B5298"),  # rich royal blue
        (0.46, "#2E71A7"),  # medium deep blue
        (0.58, "#4B94B4"),  # reference cyan-blue
        (0.68, "#67A672"),  # teal-green transition
        (0.76, "#85AB3F"),  # reference olive-green
        (0.83, "#C4C12C"),  # bright yellow-olive
        (0.89, "#E59826"),  # warm amber-orange
        (0.95, "#D94922"),  # red-orange
        (1.00, "#B41E1A"),  # deep red peak core
    ]
    return LinearSegmentedColormap.from_list("flow_pseudocolor", stops, N=256)


def _sample_gaussian(rng, n, mean, cov):
    return rng.multivariate_normal(mean, cov, size=n)


def _make_panel_data(panel_key, seed):
    rng = np.random.default_rng(seed)
    pts_list = []
    gate_pts_list = []
    extra_outliers = []

    if panel_key in ("bm_ctrl", "bm_enh"):
        is_enh = panel_key == "bm_enh"
        # Bottom-left intense peak (red-orange-yellow-green core)
        pts_list.append(_sample_gaussian(rng, 12800, [0.198, 0.190], [[0.0020, 0.0001], [0.0001, 0.0012]]))
        # Left narrow vertical blue column (slightly thicker, flatter-topped at ~0.55)
        pts_list.append(_sample_gaussian(rng, 3900, [0.225, 0.355], [[0.0011, 0.00022], [0.00022, 0.0075]]))
        pts_list.append(_sample_gaussian(rng, 2200, [0.242, 0.495], [[0.0010, 0.00012], [0.00012, 0.0022]]))
        # Bottom flat bridge between left & right lobes
        pts_list.append(_sample_gaussian(rng, 2900, [0.355, 0.192], [[0.0048, 0.0002], [0.0002, 0.0010]]))
        # Right broad lower green-olive lobe (tight warm highlight)
        pts_list.append(_sample_gaussian(rng, 9800, [0.515, 0.222], [[0.0038, -0.0004], [-0.0004, 0.0020]]))
        pts_list.append(_sample_gaussian(rng, 5200, [0.558, 0.206], [[0.0019, 0.00005], [0.00005, 0.0011]]))
        # Right tall middle-upper lobe rising to ~0.70
        pts_list.append(_sample_gaussian(rng, 8200, [0.502, 0.415], [[0.0048, -0.0005], [-0.0005, 0.0080]]))
        pts_list.append(_sample_gaussian(rng, 5400, [0.478, 0.562], [[0.0035, 0.00025], [0.00025, 0.0036]]))
        pts_list.append(_sample_gaussian(rng, 2100, [0.422, 0.515], [[0.0022, 0.0006], [0.0006, 0.0030]]))
        # Slight right shoulder bulge
        pts_list.append(_sample_gaussian(rng, 2000, [0.588, 0.365], [[0.0014, -0.0003], [-0.0003, 0.0042]]))

        if is_enh:
            # Uniform deep-blue population inside the top oval gate
            gate_pts_list.append(_sample_gaussian(rng, 2600, [0.455, 0.822], [[0.0028, 0.0000], [0.0000, 0.0011]]))
            gate_pts_list.append(_sample_gaussian(rng, 600, [0.420, 0.815], [[0.0012, 0.0002], [0.0002, 0.0006]]))
            extra_outliers.append(_sample_gaussian(rng, 42, [0.455, 0.815], [[0.0110, 0.0000], [0.0000, 0.0032]]))
            extra_outliers.append(_sample_gaussian(rng, 55, [0.300, 0.560], [[0.0105, 0.0020], [0.0020, 0.0120]]))
            extra_outliers.append(_sample_gaussian(rng, 38, [0.650, 0.440], [[0.0065, -0.0005], [-0.0005, 0.0130]]))
            extra_outliers.append(rng.uniform([0.04, 0.03], [0.76, 0.72], size=(26, 2)))
        else:
            extra_outliers.append(_sample_gaussian(rng, 14, [0.470, 0.820], [[0.0040, 0.0000], [0.0000, 0.0010]]))
            extra_outliers.append(_sample_gaussian(rng, 52, [0.310, 0.565], [[0.0070, 0.0015], [0.0015, 0.0080]]))
            extra_outliers.append(_sample_gaussian(rng, 38, [0.660, 0.440], [[0.0050, -0.0004], [-0.0004, 0.0110]]))
            extra_outliers.append(rng.uniform([0.12, 0.12], [0.78, 0.65], size=(18, 2)))

    else:
        is_enh = panel_key == "dln_enh"
        # Bottom-left tight slightly-oval peak (red-orange-yellow-green core)
        pts_list.append(_sample_gaussian(rng, 13000, [0.205, 0.192], [[0.0018, 0.0000], [0.0000, 0.0010]]))
        # Narrow horizontal blue bridge
        pts_list.append(_sample_gaussian(rng, 2100, [0.370, 0.190], [[0.0052, 0.0001], [0.0001, 0.00075]]))
        # Right tall boot/teardrop lobe
        right_x = 0.578 if is_enh else 0.598
        peak_weight = 16500 if is_enh else 10800
        pts_list.append(_sample_gaussian(rng, peak_weight, [right_x, 0.210], [[0.0028, 0.00005], [0.00005, 0.0016]]))
        pts_list.append(_sample_gaussian(rng, 6200, [right_x + 0.025, 0.340], [[0.0028, 0.00025], [0.00025, 0.0058]]))
        pts_list.append(_sample_gaussian(rng, 4400, [right_x + 0.022, 0.478], [[0.0022, -0.0003], [-0.0003, 0.0046]]))
        pts_list.append(_sample_gaussian(rng, 1700, [right_x + 0.005, 0.562], [[0.0015, -0.0003], [-0.0003, 0.0020]]))
        # Slight leftward bulge on lower shoulder
        pts_list.append(_sample_gaussian(rng, 1900, [right_x - 0.062, 0.232], [[0.0022, 0.0004], [0.0004, 0.0016]]))

        if is_enh:
            # Uniform deep-blue population inside the top oval gate
            gate_pts_list.append(_sample_gaussian(rng, 2400, [0.460, 0.822], [[0.0025, 0.0000], [0.0000, 0.0010]]))
            gate_pts_list.append(_sample_gaussian(rng, 650, [0.435, 0.785], [[0.0009, 0.0001], [0.0001, 0.0005]]))
            extra_outliers.append(_sample_gaussian(rng, 32, [0.450, 0.825], [[0.0110, 0.0000], [0.0000, 0.0028]]))
            extra_outliers.append(_sample_gaussian(rng, 92, [0.365, 0.495], [[0.0135, 0.0020], [0.0020, 0.0170]]))
            extra_outliers.append(rng.uniform([0.14, 0.14], [0.76, 0.72], size=(26, 2)))
        else:
            extra_outliers.append(_sample_gaussian(rng, 46, [0.440, 0.820], [[0.0052, 0.0000], [0.0000, 0.0006]]))
            extra_outliers.append(_sample_gaussian(rng, 90, [0.365, 0.485], [[0.0130, 0.0018], [0.0018, 0.0155]]))
            extra_outliers.append(rng.uniform([0.15, 0.15], [0.78, 0.70], size=(24, 2)))

    pts = np.vstack(pts_list)
    pts = pts[(pts[:, 0] > 0.015) & (pts[:, 0] < 0.985) & (pts[:, 1] > 0.015) & (pts[:, 1] < 0.985)]

    if gate_pts_list:
        gate_pts = np.vstack(gate_pts_list)
        gate_pts = gate_pts[(gate_pts[:, 0] > 0.02) & (gate_pts[:, 0] < 0.98) & (gate_pts[:, 1] > 0.02) & (gate_pts[:, 1] < 0.98)]
    else:
        gate_pts = None

    extra = np.vstack(extra_outliers)
    extra = extra[(extra[:, 0] > 0.025) & (extra[:, 0] < 0.975) & (extra[:, 1] > 0.025) & (extra[:, 1] < 0.975)]
    return pts, gate_pts, extra


def _compute_density_grid(pts, gate_pts=None, nbins=220, sigma=2.5):
    H, xedges, yedges = np.histogram2d(
        pts[:, 0], pts[:, 1], bins=nbins, range=[[0.0, 1.0], [0.0, 1.0]]
    )
    H = gaussian_filter(H.T, sigma=sigma)
    h_max = float(H.max())
    if h_max <= 0:
        return H, xedges, yedges
    H_norm = H / h_max
    # Tuned compression so broad outer shoulders remain rich deep cobalt blue
    Z = np.log1p(H_norm * 30.0) / np.log1p(30.0)

    if gate_pts is not None:
        Hg, _, _ = np.histogram2d(
            gate_pts[:, 0], gate_pts[:, 1], bins=nbins, range=[[0.0, 1.0], [0.0, 1.0]]
        )
        Hg = gaussian_filter(Hg.T, sigma=2.2)
        hg_max = float(Hg.max())
        if hg_max > 0:
            # Cap gate population strictly inside the deep royal blue range (matching FlowJo)
            Zg = (Hg / hg_max) * 0.42
            Z = np.maximum(Z, Zg)

    xc = 0.5 * (xedges[:-1] + xedges[1:])
    yc = 0.5 * (yedges[:-1] + yedges[1:])
    X, Y = np.meshgrid(xc, yc)
    return X, Y, Z


def _flow_ticks(majors, left_edge_cluster):
    minors = []
    for i in range(len(majors) - 1):
        m0, m1 = majors[i], majors[i + 1]
        span = m1 - m0
        for k in range(2, 10):
            minors.append(m0 + span * np.log10(k))
    # Dense compressed ticks to the left/bottom of the first major tick (biexponential feel)
    minors.extend(left_edge_cluster)
    return majors, sorted(minors)


def _style_flow_axes(ax):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_facecolor("#FFFFFF")

    x_maj = [0.20, 0.43, 0.67, 0.91]
    x_left = [0.03, 0.145, 0.162, 0.175, 0.184, 0.191, 0.196, 0.215, 0.228]
    xmaj, xmin = _flow_ticks(x_maj, x_left)
    ax.xaxis.set_major_locator(FixedLocator(xmaj))
    ax.xaxis.set_minor_locator(FixedLocator(xmin))
    ax.xaxis.set_major_formatter(NullFormatter())
    ax.xaxis.set_minor_formatter(NullFormatter())

    y_maj = [0.16, 0.365, 0.575, 0.785, 0.99]
    y_bot = [0.02, 0.045, 0.068, 0.088, 0.105, 0.120, 0.132, 0.142, 0.150, 0.155]
    ymaj, ymin = _flow_ticks(y_maj, y_bot)
    ax.yaxis.set_major_locator(FixedLocator(ymaj))
    ax.yaxis.set_minor_locator(FixedLocator(ymin))
    ax.yaxis.set_major_formatter(NullFormatter())
    ax.yaxis.set_minor_formatter(NullFormatter())

    ax.tick_params(axis="both", which="major", direction="out", length=4.2, width=0.85, color="#1D1C1B")
    ax.tick_params(axis="both", which="minor", direction="out", length=2.4, width=0.65, color="#2C2B2A")

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(0.95)
        spine.set_edgecolor("#1D1C1B")


def _draw_row_annotations(fig, row_bottom, row_height, left0, right1, width, group_title):
    row_top = row_bottom + row_height
    mid_x = 0.5 * (left0 + right1)
    left_center = left0 + 0.5 * width
    right_center = right1 - 0.5 * width

    # Thick dark horizontal divider above both subplots
    bar_y = row_top + 0.015
    fig.add_artist(
        plt.Line2D([left0, right1], [bar_y, bar_y], color="#2B2928", linewidth=2.2, transform=fig.transFigure)
    )

    # Group header sitting directly above the divider
    fig.text(
        mid_x, bar_y + 0.005, group_title,
        ha="center", va="bottom", fontsize=12.0, fontweight="normal", color="#1A1918",
    )
    # Column condition labels positioned slightly higher on left/right
    col_label_y = bar_y + 0.029
    fig.text(
        left_center, col_label_y, "基线工况",
        ha="center", va="bottom", fontsize=12.0, color="#1A1918",
    )
    fig.text(
        right_center, col_label_y, "基线 + 增强",
        ha="center", va="bottom", fontsize=12.0, color="#1A1918",
    )

    # Left vertical Y-axis label + upward arrow
    y_label_x = left0 - 0.036
    fig.text(
        y_label_x, row_bottom + 0.022, "特征信号 Y",
        rotation=90, ha="center", va="bottom", fontsize=11.6, color="#1D1C1B",
    )
    fig.add_artist(
        FancyArrowPatch(
            (y_label_x, row_bottom + 0.138),
            (y_label_x, row_top),
            arrowstyle="-|>,head_length=5.5,head_width=3.6",
            mutation_scale=1.0,
            linewidth=1.55,
            color="#262524",
            transform=fig.transFigure,
        )
    )

    # Bottom horizontal X-axis label + rightward arrow spanning both panels
    x_label_y = row_bottom - 0.028
    fig.text(
        left0 + 0.014, x_label_y, "特征信号 X",
        ha="left", va="center", fontsize=11.6, color="#1D1C1B",
    )
    fig.add_artist(
        FancyArrowPatch(
            (left0 + 0.146, x_label_y),
            (right1, x_label_y),
            arrowstyle="-|>,head_length=5.8,head_width=3.6",
            mutation_scale=1.0,
            linewidth=1.55,
            color="#262524",
            transform=fig.transFigure,
        )
    )

    # Right-side rotated summary label
    fig.text(
        right1 + 0.044, row_bottom + 0.5 * row_height, "目标簇占有效样本比 (%)",
        rotation=90, ha="center", va="center", fontsize=11.6, color="#1D1C1B",
    )


def _plot_panel(ax, panel_key, gate_pct, gate_xy, gate_wh, cmap, seed):
    pts, gate_pts, extra = _make_panel_data(panel_key, seed)
    X, Y, Z = _compute_density_grid(pts, gate_pts=gate_pts, nbins=220, sigma=2.5)

    # Crisp outer cutoff so background stays pure white with sharp cobalt contour edge
    thr = 0.245 if panel_key.startswith("bm") else 0.255
    levels = np.linspace(thr, 1.0, 26)
    ax.contourf(
        X, Y, Z, levels=levels, cmap=cmap,
        vmin=thr, vmax=1.0, antialiased=True, zorder=2,
    )

    # Filter outlier dots strictly outside the solid contour region
    ix = np.clip((extra[:, 0] * (Z.shape[1] - 1)).astype(int), 0, Z.shape[1] - 1)
    iy = np.clip((extra[:, 1] * (Z.shape[0] - 1)).astype(int), 0, Z.shape[0] - 1)
    keep = Z[iy, ix] < thr
    outliers = extra[keep]
    ax.scatter(
        outliers[:, 0], outliers[:, 1],
        s=3.4, marker="s", color="#0C0C0C",
        linewidths=0, edgecolors="none", zorder=1.5,
    )

    # Gate oval + percentage label
    gx, gy = gate_xy
    gw, gh = gate_wh
    ell = Ellipse(
        (gx, gy), width=gw, height=gh,
        fill=False, edgecolor="#141414", linewidth=1.5, zorder=4,
    )
    ax.add_patch(ell)
    ax.text(
        gx + gw * 0.5 + 0.068, gy, gate_pct,
        ha="left", va="center", fontsize=12.0, color="#1A1918", zorder=5,
    )

    _style_flow_axes(ax)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _get_density_cmap()

    # Exact aspect ratio matching d09148.png (646 x 820 -> AR = 0.7878)
    fig = plt.figure(figsize=(6.46, 8.20), facecolor="#FFFFFF")

    # Panel geometry (square subplots closely matching d09148.png)
    left0 = 0.148
    w = 0.362
    gap = 0.020
    left1 = left0 + w + gap
    right1 = left1 + w
    h = 0.276

    row1_bottom = 0.576
    row2_bottom = 0.090

    # Panel identifier tag
    fig.text(0.056, 0.935, "j", fontsize=22, fontweight="bold", ha="left", va="top", color="#1A1918")

    configs = [
        # (rect, panel_key, gate_pct, gate_xy, gate_wh, seed)
        ([left0, row1_bottom, w, h], "bm_ctrl", "0.091", (0.445, 0.822), (0.315, 0.145), 101),
        ([left1, row1_bottom, w, h], "bm_enh",  "0.99",  (0.455, 0.822), (0.315, 0.145), 202),
        ([left0, row2_bottom, w, h], "dln_ctrl", "0.39", (0.445, 0.822), (0.315, 0.145), 303),
        ([left1, row2_bottom, w, h], "dln_enh",  "0.63", (0.455, 0.822), (0.315, 0.145), 404),
    ]

    for rect, key, pct, gxy, gwh, seed in configs:
        ax = fig.add_axes(rect)
        _plot_panel(ax, key, pct, gxy, gwh, cmap, seed)

    _draw_row_annotations(fig, row1_bottom, h, left0, right1, w, "区域 A")
    _draw_row_annotations(fig, row2_bottom, h, left0, right1, w, "区域 B")

    # Preserve exact full-canvas proportions matching reference AR=0.788
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
