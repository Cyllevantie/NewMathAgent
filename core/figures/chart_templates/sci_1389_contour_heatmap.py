import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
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


def _sample_rotated_gaussian(rng, n, center, sx, sy, angle_deg):
    if n <= 0:
        return np.empty((0, 2), dtype=float)
    z = rng.normal(size=(n, 2))
    z[:, 0] *= sx
    z[:, 1] *= sy
    theta = np.deg2rad(angle_deg)
    c, s = np.cos(theta), np.sin(theta)
    rot = np.array([[c, -s], [s, c]])
    pts = z @ rot.T + np.asarray(center, dtype=float)
    return pts


def _make_panel_events(rng, spec):
    """Generate realistic multi-component flow-cytometry-style events in [0, 1]^2."""
    n_total = spec.get("n_total", 14000)
    pts_list = []

    # Main population (mixture of core + organic halo + optional tails)
    main_frac = spec["main_frac"]
    n_main = int(round(n_total * main_frac))
    mc = spec["main_center"]
    msx, msy, mang = spec["main_shape"]
    n_core = int(n_main * spec.get("main_core_ratio", 0.72))
    n_halo = int(n_main * spec.get("main_halo_ratio", 0.21))
    n_tail = max(0, n_main - n_core - n_halo)

    pts_list.append(_sample_rotated_gaussian(rng, n_core, mc, msx, msy, mang))
    pts_list.append(
        _sample_rotated_gaussian(
            rng,
            n_halo,
            (mc[0] + spec.get("halo_dx", 0.004), mc[1] + spec.get("halo_dy", 0.010)),
            msx * spec.get("halo_sx_mult", 1.38),
            msy * spec.get("halo_sy_mult", 1.48),
            mang,
        )
    )
    if n_tail > 0:
        tdx, tdy = spec.get("tail_offset", (0.008, 0.055))
        tsx, tsy = spec.get("tail_shape", (msx * 1.25, msy * 2.5))
        pts_list.append(
            _sample_rotated_gaussian(
                rng,
                n_tail,
                (mc[0] + tdx, mc[1] + tdy),
                tsx,
                tsy,
                spec.get("tail_angle", 8.0),
            )
        )

    # Optional secondary lobe / smear (e.g. row k col 2, row o cols 2 & 3)
    for lobe in spec.get("extra_lobes", []):
        nl = int(round(n_total * lobe["frac"]))
        pts_list.append(
            _sample_rotated_gaussian(
                rng, nl, lobe["center"], lobe["sx"], lobe["sy"], lobe.get("angle", 0.0)
            )
        )

    # Gated population (upper-left box)
    gate_frac = spec["gate_frac"]
    if gate_frac > 0:
        n_gate = max(spec.get("min_gate_n", 0), int(round(n_total * gate_frac)))
        gc = spec.get("gate_center", (0.230, 0.722))
        gsx, gsy, gang = spec.get("gate_shape", (0.017, 0.032, -8.0))
        if gate_frac >= 0.018:
            ng_core = int(n_gate * 0.78)
            ng_halo = int(n_gate * 0.16)
            ng_tail = max(0, n_gate - ng_core - ng_halo)
            pts_list.append(_sample_rotated_gaussian(rng, ng_core, gc, gsx, gsy, gang))
            pts_list.append(
                _sample_rotated_gaussian(
                    rng, ng_halo, gc, gsx * 1.38, gsy * 1.45, gang
                )
            )
            if ng_tail > 0:
                pts_list.append(
                    _sample_rotated_gaussian(
                        rng,
                        ng_tail,
                        (gc[0] + 0.002, gc[1] - spec.get("gate_tail_dy", 0.065)),
                        gsx * 1.25,
                        gsy * spec.get("gate_tail_sy_mult", 1.9),
                        0.0,
                    )
                )
        else:
            # Sparse dots inside gate without forming a dense core
            pts_list.append(_sample_rotated_gaussian(rng, n_gate, gc, gsx, gsy, gang))

    # Very sparse background noise specks
    n_bg = spec.get("n_bg", 26)
    if n_bg > 0:
        bg_x = rng.uniform(0.08, 0.88, size=n_bg)
        bg_y = rng.uniform(0.05, 0.90, size=n_bg)
        pts_list.append(np.column_stack([bg_x, bg_y]))

    pts = np.vstack(pts_list)
    mask = (pts[:, 0] > 0.01) & (pts[:, 0] < 0.99) & (pts[:, 1] > 0.01) & (pts[:, 1] < 0.99)
    return pts[mask]


def _get_theme_style():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(env_pal or env_custom or env_cmap)

    if not recolor:
        return {
            "recolor": False,
            "line_color": "#000000",
            "dot_color": "#111111",
            "gate_color": "#262626",
            "spine_color": "#333333",
            "text_color": "#111111",
            "group_colors": ["#111111", "#111111"],
            "cmap": None,
            "use_fill": False,
        }

    pal = get_palette("auto")
    if len(pal) < 2:
        pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
    c1 = pal[0]
    c2 = pal[1]
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
    else:
        cmap = mcolors.LinearSegmentedColormap.from_list(
            "theme_density",
            ["#FFFFFF", mcolors.to_hex(c2), mcolors.to_hex(c1), "#1D2433"],
            N=256,
        )
    return {
        "recolor": True,
        "line_color": mcolors.to_hex(cmap(0.88)),
        "dot_color": mcolors.to_hex(cmap(0.62)),
        "gate_color": mcolors.to_hex(c1),
        "spine_color": "#2B303A",
        "text_color": "#161B22",
        "group_colors": [mcolors.to_hex(c1), mcolors.to_hex(c2)],
        "cmap": cmap,
        "use_fill": True,
    }


def _draw_flow_panel(ax, pts, label_text, style, contour_low=0.032, n_levels=11, sigma=2.35):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_facecolor("#FFFFFF")
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color(style["spine_color"])
        sp.set_linewidth(0.65)

    # 2D smoothed density histogram on fine grid
    bins = 128
    H, xedges, yedges = np.histogram2d(
        pts[:, 0], pts[:, 1], bins=bins, range=[[0.0, 1.0], [0.0, 1.0]]
    )
    H = gaussian_filter(H.T, sigma=sigma)
    h_max = float(H.max())

    xc = 0.5 * (xedges[:-1] + xedges[1:])
    yc = 0.5 * (yedges[:-1] + yedges[1:])
    X, Y = np.meshgrid(xc, yc)

    if h_max > 0:
        Hn = H / h_max
        # Evaluate point densities for outlier selection
        xi = np.clip((pts[:, 0] * bins).astype(int), 0, bins - 1)
        yi = np.clip((pts[:, 1] * bins).astype(int), 0, bins - 1)
        pt_dens = Hn[yi, xi]

        # Plot outlier dots below the outermost contour level
        outliers = pts[pt_dens < contour_low * 1.18]
        if len(outliers) > 0:
            if len(outliers) > 1500:
                idx = np.linspace(0, len(outliers) - 1, 1500, dtype=int)
                outliers = outliers[idx]
            ax.scatter(
                outliers[:, 0],
                outliers[:, 1],
                s=0.65 if not style["recolor"] else 1.25,
                c=style["dot_color"],
                marker=".",
                linewidths=0,
                alpha=0.62 if not style["recolor"] else 0.78,
                zorder=2,
            )

        # Geometric contour levels create smooth FlowJo dark cores + crisp thin outer rings
        levels = np.geomspace(contour_low, 0.88, n_levels)
        if style["use_fill"]:
            fill_levels = np.geomspace(contour_low * 0.55, 1.001, 20)
            ax.contourf(
                X,
                Y,
                Hn,
                levels=fill_levels,
                cmap=style["cmap"],
                alpha=0.92,
                zorder=3,
            )
            ax.contour(
                X,
                Y,
                Hn,
                levels=levels[::2],
                colors=[style["line_color"]],
                linewidths=0.55,
                alpha=0.82,
                zorder=4,
            )
        else:
            # Fill innermost core dark for authentic FlowJo appearance, leaving crisp outer white bands
            ax.contourf(
                X,
                Y,
                Hn,
                levels=[levels[min(4, n_levels - 2)], 1.01],
                colors=["#080808"],
                zorder=3,
            )
            ax.contour(
                X,
                Y,
                Hn,
                levels=levels,
                colors=["#000000"],
                linewidths=0.56,
                zorder=4,
            )
            # Subtle thin white inner ring inside the dense core (exact FlowJo detail)
            ax.contour(
                X,
                Y,
                Hn,
                levels=[levels[min(6, n_levels - 2)], levels[min(8, n_levels - 2)]],
                colors=["#FFFFFF"],
                linewidths=0.38,
                alpha=0.82,
                zorder=5,
            )

    # Gate box in upper-left quadrant
    gate = mpatches.Rectangle(
        (0.145, 0.440),
        0.175,
        0.430,
        fill=style["recolor"],
        facecolor=(*mcolors.to_rgb(style["gate_color"]), 0.08) if style["recolor"] else "none",
        edgecolor=style["gate_color"],
        linewidth=0.68 if not style["recolor"] else 1.1,
        zorder=6,
    )
    ax.add_patch(gate)

    # Percentage label to the right of gate
    ax.text(
        0.365,
        0.665,
        label_text,
        fontsize=8.9,
        color=style["gate_color"] if style["recolor"] else style["text_color"],
        fontweight="semibold" if style["recolor"] else "normal",
        ha="left",
        va="center",
        zorder=7,
    )


def _build_panel_specs():
    """20 panel definitions (5 rows x 4 cols) matched 1:1 to reference structure."""
    return [
        # Row 0 (g): 采样区 / 核心段
        [
            {
                "label": "11.1",
                "n_total": 16000,
                "main_frac": 0.885,
                "main_center": (0.525, 0.200),
                "main_shape": (0.032, 0.034, 22.0),
                "gate_frac": 0.111,
                "gate_center": (0.232, 0.722),
                "gate_shape": (0.017, 0.026, 12.0),
                "tail_offset": (0.008, 0.068),
                "contour_low": 0.030,
            },
            {
                "label": "10.2",
                "n_total": 16000,
                "main_frac": 0.895,
                "main_center": (0.520, 0.198),
                "main_shape": (0.036, 0.030, 24.0),
                "gate_frac": 0.102,
                "gate_center": (0.228, 0.712),
                "gate_shape": (0.019, 0.025, 6.0),
                "tail_offset": (0.014, 0.056),
                "contour_low": 0.030,
            },
            {
                "label": "0.5",
                "n_total": 15000,
                "main_frac": 0.990,
                "main_center": (0.515, 0.180),
                "main_shape": (0.028, 0.038, -8.0),
                "gate_frac": 0.005,
                "gate_center": (0.232, 0.708),
                "gate_shape": (0.022, 0.044, 0.0),
                "min_gate_n": 55,
                "tail_offset": (0.002, 0.095),
                "contour_low": 0.032,
            },
            {
                "label": "0.1",
                "n_total": 14000,
                "main_frac": 0.996,
                "main_center": (0.524, 0.182),
                "main_shape": (0.026, 0.030, 16.0),
                "gate_frac": 0.001,
                "gate_center": (0.228, 0.705),
                "gate_shape": (0.020, 0.040, 0.0),
                "min_gate_n": 22,
                "tail_offset": (0.006, 0.056),
                "contour_low": 0.034,
            },
        ],
        # Row 1 (i): 汇聚站M
        [
            {
                "label": "3.6",
                "n_total": 15000,
                "main_frac": 0.960,
                "main_center": (0.530, 0.190),
                "main_shape": (0.028, 0.026, 22.0),
                "gate_frac": 0.036,
                "gate_center": (0.232, 0.750),
                "gate_shape": (0.012, 0.019, 4.0),
                "gate_tail_dy": 0.062,
                "tail_offset": (0.006, 0.082),
                "contour_low": 0.028,
            },
            {
                "label": "5.3",
                "n_total": 15000,
                "main_frac": 0.945,
                "main_center": (0.528, 0.192),
                "main_shape": (0.030, 0.026, 22.0),
                "gate_frac": 0.053,
                "gate_center": (0.226, 0.728),
                "gate_shape": (0.014, 0.023, -8.0),
                "gate_tail_dy": 0.060,
                "tail_offset": (0.010, 0.072),
                "contour_low": 0.028,
            },
            {
                "label": "0.1",
                "n_total": 14000,
                "main_frac": 0.996,
                "main_center": (0.518, 0.175),
                "main_shape": (0.026, 0.024, 18.0),
                "gate_frac": 0.001,
                "gate_center": (0.230, 0.710),
                "gate_shape": (0.020, 0.038, 0.0),
                "min_gate_n": 18,
                "tail_offset": (0.006, 0.058),
                "contour_low": 0.034,
            },
            {
                "label": "0.1",
                "n_total": 14000,
                "main_frac": 0.996,
                "main_center": (0.528, 0.178),
                "main_shape": (0.028, 0.020, 12.0),
                "gate_frac": 0.001,
                "gate_center": (0.225, 0.708),
                "gate_shape": (0.018, 0.036, 0.0),
                "min_gate_n": 16,
                "tail_offset": (0.008, 0.052),
                "contour_low": 0.034,
            },
        ],
        # Row 2 (k): 主腔体 / 区段
        [
            {
                "label": "15.7",
                "n_total": 17000,
                "main_frac": 0.840,
                "main_center": (0.550, 0.225),
                "main_shape": (0.044, 0.023, 3.0),
                "gate_frac": 0.157,
                "gate_center": (0.232, 0.730),
                "gate_shape": (0.019, 0.040, -4.0),
                "gate_tail_dy": 0.12,
                "gate_tail_sy_mult": 1.8,
                "extra_lobes": [
                    {"frac": 0.007, "center": (0.228, 0.360), "sx": 0.022, "sy": 0.068, "angle": 6.0}
                ],
                "tail_offset": (-0.045, 0.012),
                "tail_shape": (0.058, 0.032),
                "contour_low": 0.030,
            },
            {
                "label": "39.3",
                "n_total": 18000,
                "main_frac": 0.605,
                "main_center": (0.550, 0.236),
                "main_shape": (0.042, 0.016, 2.0),
                "gate_frac": 0.393,
                "gate_center": (0.222, 0.720),
                "gate_shape": (0.018, 0.034, -3.0),
                "gate_tail_dy": 0.085,
                "tail_offset": (-0.022, 0.014),
                "tail_shape": (0.048, 0.026),
                "contour_low": 0.030,
            },
            {
                "label": "0.1",
                "n_total": 16000,
                "main_frac": 0.960,
                "main_center": (0.525, 0.205),
                "main_shape": (0.040, 0.032, -12.0),
                "gate_frac": 0.001,
                "gate_center": (0.226, 0.700),
                "gate_shape": (0.018, 0.040, 0.0),
                "min_gate_n": 18,
                "extra_lobes": [
                    {"frac": 0.014, "center": (0.175, 0.312), "sx": 0.011, "sy": 0.020, "angle": -4.0},
                    {"frac": 0.016, "center": (0.395, 0.230), "sx": 0.036, "sy": 0.020, "angle": 16.0},
                ],
                "tail_offset": (-0.015, 0.032),
                "contour_low": 0.028,
            },
            {
                "label": "0",
                "n_total": 14000,
                "main_frac": 0.996,
                "main_center": (0.525, 0.220),
                "main_shape": (0.044, 0.010, 3.0),
                "gate_frac": 0.0,
                "n_bg": 14,
                "tail_offset": (-0.018, 0.005),
                "tail_shape": (0.056, 0.016),
                "contour_low": 0.036,
            },
        ],
        # Row 3 (m): 尾部+ / 侧翼 / 节点
        [
            {
                "label": "0.3",
                "n_total": 14500,
                "main_frac": 0.992,
                "main_center": (0.542, 0.188),
                "main_shape": (0.025, 0.022, 14.0),
                "gate_frac": 0.003,
                "gate_center": (0.244, 0.720),
                "gate_shape": (0.014, 0.040, 0.0),
                "min_gate_n": 46,
                "tail_offset": (0.010, 0.068),
                "contour_low": 0.034,
            },
            {
                "label": "2.6",
                "n_total": 15000,
                "main_frac": 0.972,
                "main_center": (0.535, 0.188),
                "main_shape": (0.026, 0.022, 22.0),
                "gate_frac": 0.026,
                "gate_center": (0.228, 0.722),
                "gate_shape": (0.009, 0.026, -10.0),
                "gate_tail_dy": 0.052,
                "tail_offset": (0.012, 0.066),
                "contour_low": 0.028,
            },
            {
                "label": "0.1",
                "n_total": 14000,
                "main_frac": 0.996,
                "main_center": (0.555, 0.175),
                "main_shape": (0.030, 0.017, 16.0),
                "gate_frac": 0.001,
                "gate_center": (0.232, 0.705),
                "gate_shape": (0.016, 0.036, 0.0),
                "min_gate_n": 18,
                "tail_offset": (0.016, 0.035),
                "contour_low": 0.034,
            },
            {
                "label": "0",
                "n_total": 14000,
                "main_frac": 0.997,
                "main_center": (0.525, 0.220),
                "main_shape": (0.032, 0.011, 8.0),
                "gate_frac": 0.0,
                "n_bg": 12,
                "tail_offset": (0.008, 0.010),
                "tail_shape": (0.042, 0.015),
                "contour_low": 0.036,
            },
        ],
        # Row 4 (o): 尾段 / 区段
        [
            {
                "label": "7.1",
                "n_total": 16000,
                "main_frac": 0.925,
                "main_center": (0.528, 0.205),
                "main_shape": (0.034, 0.032, 18.0),
                "gate_frac": 0.071,
                "gate_center": (0.228, 0.722),
                "gate_shape": (0.014, 0.026, 4.0),
                "gate_tail_dy": 0.068,
                "tail_offset": (0.010, 0.075),
                "contour_low": 0.028,
            },
            {
                "label": "26.7",
                "n_total": 17500,
                "main_frac": 0.730,
                "main_center": (0.525, 0.215),
                "main_shape": (0.033, 0.038, 14.0),
                "gate_frac": 0.267,
                "gate_center": (0.218, 0.718),
                "gate_shape": (0.017, 0.033, -6.0),
                "gate_tail_dy": 0.09,
                "tail_offset": (0.010, 0.075),
                "contour_low": 0.028,
            },
            {
                "label": "0",
                "n_total": 15000,
                "main_frac": 0.972,
                "main_center": (0.522, 0.246),
                "main_shape": (0.048, 0.020, 26.0),
                "gate_frac": 0.0,
                "extra_lobes": [
                    {"frac": 0.008, "center": (0.205, 0.295), "sx": 0.026, "sy": 0.046, "angle": 12.0}
                ],
                "tail_offset": (-0.012, 0.020),
                "tail_shape": (0.058, 0.028),
                "tail_angle": 24.0,
                "n_bg": 20,
                "contour_low": 0.030,
            },
            {
                "label": "0",
                "n_total": 15000,
                "main_frac": 0.978,
                "main_center": (0.525, 0.245),
                "main_shape": (0.052, 0.015, 22.0),
                "gate_frac": 0.0,
                "extra_lobes": [
                    {"frac": 0.006, "center": (0.212, 0.305), "sx": 0.022, "sy": 0.042, "angle": 10.0}
                ],
                "tail_offset": (-0.008, 0.012),
                "tail_shape": (0.058, 0.020),
                "tail_angle": 20.0,
                "n_bg": 18,
                "contour_low": 0.032,
            },
        ],
    ]


def main():
    rng = np.random.default_rng(20261226)
    style = _get_theme_style()

    fig = plt.figure(figsize=(7.32, 10.0), facecolor="#FFFFFF")

    # Column geometry (normalized figure coordinates)
    col_x = [0.170, 0.354, 0.612, 0.796]
    ax_w = 0.171
    ax_h = 0.121
    row_y = [0.788, 0.608, 0.428, 0.248, 0.068]

    row_letters = ["g", "i", "k", "m", "o"]
    row_names = [
        "采样区\n核心段",
        "汇聚站M",
        "主腔体\n区段",
        "尾部+\n侧翼\n节点",
        "尾段\n区段",
    ]
    col_titles = ["第 6 天", "第 9 天", "第 6 天", "第 9 天"]

    specs = _build_panel_specs()

    for r in range(5):
        yb = row_y[r]
        yt = yb + ax_h

        # Panel letter
        fig.text(
            0.036,
            yt + 0.024,
            row_letters[r],
            fontsize=15.5,
            fontweight="bold",
            color=style["text_color"],
            ha="left",
            va="bottom",
        )

        # Row category label
        fig.text(
            0.088,
            yb + 0.50 * ax_h + (0.012 if r == 4 else 0.0),
            row_names[r],
            fontsize=9.8,
            color=style["text_color"],
            ha="center",
            va="center",
            linespacing=1.28,
        )

        for c in range(4):
            ax = fig.add_axes([col_x[c], yb, ax_w, ax_h])
            spec = specs[r][c]
            pts = _make_panel_events(rng, spec)
            _draw_flow_panel(
                ax,
                pts,
                spec["label"],
                style,
                contour_low=spec.get("contour_low", 0.014),
            )

            # Timepoint header above each subplot (matching reference)
            fig.text(
                col_x[c] + 0.5 * ax_w,
                yt + 0.008,
                col_titles[c],
                fontsize=9.6,
                color=style["text_color"],
                ha="center",
                va="bottom",
            )

    # Top group headers spanning column pairs
    g1_cx = 0.5 * (col_x[0] + col_x[1] + ax_w)
    g2_cx = 0.5 * (col_x[2] + col_x[3] + ax_w)
    fig.text(
        g1_cx,
        0.946,
        "方案A-特征1",
        fontsize=10.8,
        fontweight="semibold" if style["recolor"] else "normal",
        color=style["group_colors"][0] if style["recolor"] else style["text_color"],
        ha="center",
        va="bottom",
    )
    fig.text(
        g2_cx,
        0.946,
        "方案B-特征1",
        fontsize=10.8,
        fontweight="semibold" if style["recolor"] else "normal",
        color=style["group_colors"][1] if style["recolor"] else style["text_color"],
        ha="center",
        va="bottom",
    )

    # Shared orthogonal outer axis arrows (no border box)
    x_arr = 0.149
    y_arr = 0.054
    arrow_color = style["spine_color"]

    # Vertical arrow
    v_arrow = mpatches.FancyArrowPatch(
        (x_arr, y_arr),
        (x_arr, 0.916),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=5.5,head_width=2.8",
        linewidth=0.85,
        color=arrow_color,
        mutation_scale=1.0,
        zorder=10,
    )
    fig.add_artist(v_arrow)

    # Horizontal arrow
    h_arrow = mpatches.FancyArrowPatch(
        (x_arr, y_arr),
        (0.974, y_arr),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=5.5,head_width=2.8",
        linewidth=0.85,
        color=arrow_color,
        mutation_scale=1.0,
        zorder=10,
    )
    fig.add_artist(h_arrow)

    # Shared axis labels near origin corner
    fig.text(
        0.136,
        0.058,
        "特征值 A",
        fontsize=9.5,
        color=style["text_color"],
        rotation=90,
        ha="center",
        va="bottom",
    )
    fig.text(
        0.151,
        0.044,
        "特征值 B",
        fontsize=9.5,
        color=style["text_color"],
        ha="left",
        va="top",
    )

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
