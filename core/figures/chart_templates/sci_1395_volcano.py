# -*- coding: utf-8 -*-
"""1:1 replication of d08939: five-panel multi-condition volcano scatter matrix."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.colorbar import ColorbarBase
import matplotlib.patheffects as pe
import numpy as np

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


def _build_styles():
    """Return colormap, center neutral color, and highlight ring color."""
    recolor_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_discrete = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if recolor_cmap:
        cmap = plt.get_cmap(recolor_cmap)
        center_rgb = np.array(cmap(0.5)[:3]) * 0.55 + np.array([0.78, 0.78, 0.78]) * 0.45
        ring_color = "#1F2937"
        return cmap, tuple(center_rgb), ring_color

    if recolor_discrete:
        pal = get_palette("auto")
        c_pos = pal[0 % len(pal)]
        c_neg = pal[1 % len(pal)]
        c_ring = pal[2 % len(pal)]
        c_mid = matplotlib.colors.to_rgb(pal[3 % len(pal)])
        center_rgb = np.array(c_mid) * 0.40 + np.array([0.82, 0.82, 0.82]) * 0.60
        cmap = LinearSegmentedColormap.from_list(
            "nma_recolor_div",
            [c_neg, "#F5F7FA", c_pos],
            N=256,
        )
        return cmap, tuple(center_rgb), c_ring

    # Exact reference RdBu-like diverging palette anchored to reference swatches
    cmap = LinearSegmentedColormap.from_list(
        "ref_div",
        [
            (0.00, "#08306B"),
            (0.14, "#1E5F9E"),
            (0.28, "#6BAED0"),
            (0.39, "#97C1D5"),
            (0.46, "#D8E7EE"),
            (0.50, "#F3F2F2"),
            (0.55, "#F6DFD1"),
            (0.62, "#E9AD8B"),
            (0.74, "#CE7963"),
            (0.86, "#B45650"),
            (1.00, "#67001F"),
        ],
        N=256,
    )
    return cmap, "#D9D5D4", "#EFE31E"


def _size_from_cons(cons_pct):
    """Map robustness/conservation percentage (0..100) to scatter marker area (pt^2)."""
    # 100% -> ~190, 50% -> ~52, 25% -> ~14
    return np.clip(190.0 * (np.asarray(cons_pct, dtype=float) / 100.0) ** 1.9, 5.0, 210.0)


def _generate_panel_data(rng, cfg):
    """Generate realistic dense center band + airy translucent blue/red outer bubble tails."""
    # 1. Center neutral cloud (|z| < 2.0): continuous smooth density tapering toward y=0
    n_c = cfg["n_center_top"] + cfg["n_center_mid"] + cfg["n_center_bot"]
    u = rng.beta(1.9, 0.72, size=n_c)  # skewed high toward 1.0, smooth tail down to 0
    yc = 2.0 + u * 96.5
    # Gentle smooth width variation with NO hard diagonal notch
    sd = 0.85 + 1.05 * (u ** 0.8)
    zc = rng.normal(0.0, sd)
    # Keep strictly inside [-1.98, 1.98], softly filling the vertical threshold edges
    out_mask = np.abs(zc) > 1.98
    if out_mask.any():
        zc[out_mask] = rng.uniform(-1.98, 1.98, size=out_mask.sum())
    # Slight extra crispness near upper edge y=85..98
    n_extra_top = int(0.16 * n_c)
    y_et = rng.uniform(70.0, 98.5, size=n_extra_top)
    z_et = rng.uniform(-1.98, 1.98, size=n_extra_top)
    yc = np.concatenate([yc, y_et])
    zc = np.concatenate([zc, z_et])
    sc = rng.uniform(0.7, 3.8, size=len(zc)) * (0.6 + 0.4 * (yc / 100.0))
    gray_vals = rng.uniform(-0.06, 0.06, size=len(zc))

    # 2. Left negative tail (z <= -2.0): airy soft blue translucent bubbles
    n_left = cfg["n_left"]
    left_scale = cfg["left_scale"]
    y_l = 100.0 - rng.beta(1.35, 2.7, size=n_left) * 86.0
    y_l = np.clip(y_l, 8.0, 98.5)
    height_fac_l = 0.25 + 0.75 * np.clip((y_l - 15.0) / 85.0, 0.0, 1.0) ** 1.1
    z_l = -2.0 - rng.gamma(1.2, left_scale, size=n_left) * height_fac_l
    z_l = np.clip(z_l, cfg["left_min"], -2.01)
    cons_l = np.clip(
        rng.beta(1.6, 2.3, size=n_left) * 95.0 * (0.45 + 0.65 * (y_l / 100.0)),
        15.0,
        100.0,
    )
    n_lh = cfg["n_left_halo"]
    yh_l = rng.uniform(72.0, 96.5, size=n_lh)
    zh_l = np.clip(-2.05 - rng.exponential(left_scale * 0.85, size=n_lh), cfg["left_min"], -2.04)
    ch_l = rng.uniform(65.0, 100.0, size=n_lh)
    z_l = np.concatenate([z_l, zh_l])
    y_l = np.concatenate([y_l, yh_l])
    cons_l = np.concatenate([cons_l, ch_l])

    # 3. Right positive tail (z >= +2.0): airy soft peach-to-salmon translucent bubbles
    n_right = cfg["n_right"]
    right_scale = cfg["right_scale"]
    y_r = 100.0 - rng.beta(1.35, 2.5, size=n_right) * 90.0
    y_r = np.clip(y_r, 5.0, 98.5)
    height_fac_r = 0.22 + 0.78 * np.clip((y_r - 12.0) / 88.0, 0.0, 1.0) ** 1.05
    z_r = 2.0 + rng.gamma(1.25, right_scale, size=n_right) * height_fac_r
    z_r = np.clip(z_r, 2.01, cfg["right_max"])
    cons_r = np.clip(
        rng.beta(1.7, 2.1, size=n_right) * 96.0 * (0.42 + 0.68 * (y_r / 100.0)),
        15.0,
        100.0,
    )
    n_rh = cfg["n_right_halo"]
    yh_r = rng.uniform(58.0, 96.5, size=n_rh)
    zh_r = np.clip(2.05 + rng.gamma(1.35, right_scale * 0.85, size=n_rh), 2.04, cfg["right_max"])
    ch_r = rng.uniform(65.0, 100.0, size=n_rh)
    z_r = np.concatenate([z_r, zh_r])
    y_r = np.concatenate([y_r, yh_r])
    cons_r = np.concatenate([cons_r, ch_r])

    # Subtle tiny blue/red specks barely inside +-2 for organic boundary transition
    n_leak = 60
    zl_in = np.concatenate([
        -2.0 + rng.uniform(0.01, 0.16, size=n_leak // 2),
        2.0 - rng.uniform(0.01, 0.16, size=n_leak // 2),
    ])
    yl_in = rng.uniform(50.0, 97.5, size=len(zl_in))
    cl_in = rng.uniform(20.0, 48.0, size=len(zl_in))

    z_out = np.concatenate([z_l, z_r, zl_in])
    y_out = np.concatenate([y_l, y_r, yl_in])
    c_out = np.concatenate([cons_l, cons_r, cl_in])

    return zc, yc, sc, gray_vals, z_out, y_out, c_out


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, center_color, ring_color = _build_styles()
    norm = Normalize(vmin=-6.0, vmax=6.0)

    # Panel configurations matching d08939 visual density and highlight layout
    panels = [
        {
            "xlabel": "响应 z 值\n(工况 A 对照基准)",
            "cbar_label": "响应 z 值\n(工况 A/基准)",
            "show_size_legend": True,
            "seed": 101,
            "n_center_top": 2200, "n_center_mid": 950, "n_center_bot": 380,
            "n_left": 410, "n_left_halo": 50, "left_scale": 0.42, "left_min": -3.75,
            "n_right": 370, "n_right_halo": 35, "right_scale": 0.36, "right_max": 3.45,
            "highlights": [
                # (z, y, cons_pct, color_z_override, label, offset_xy_pts, ha, va)
                (-2.45, 93.8, 74.0, -2.7, "N01 S318", (0, 12), "center", "bottom"),
                (-2.22, 79.5, 62.0, -2.4, "N02 S330", (0, -12), "center", "top"),
                (1.82, 95.0, 68.0, 2.5, "N03 S717", (0, 12), "center", "bottom"),
                (1.84, 88.2, 60.0, 2.4, "N04 S657", (12, -11), "left", "top"),
                (3.15, 95.2, 78.0, 4.3, "HUB-673", (10, -1), "left", "center"),
            ],
        },
        {
            "xlabel": "响应 z 值\n(工况 B 对照基准)",
            "cbar_label": "响应 z 值\n(工况 B/基准)",
            "show_size_legend": True,
            "seed": 202,
            "n_center_top": 2350, "n_center_mid": 1000, "n_center_bot": 360,
            "n_left": 450, "n_left_halo": 60, "left_scale": 0.44, "left_min": -3.85,
            "n_right": 560, "n_right_halo": 75, "right_scale": 0.50, "right_max": 4.10,
            "highlights": [
                (-2.06, 95.8, 66.0, -2.6, "N05 S572", (-2, -14), "center", "top"),
                (1.88, 96.4, 70.0, 2.8, "N06 S358", (1, 12), "center", "bottom"),
                (3.98, 96.8, 78.0, 4.6, "HUB-673", (8, -14), "center", "top"),
            ],
        },
        {
            "xlabel": "响应 z 值\n(工况 C 对照基准)",
            "cbar_label": "响应 z 值\n(工况 C/基准)",
            "show_size_legend": True,
            "seed": 303,
            "n_center_top": 2250, "n_center_mid": 980, "n_center_bot": 390,
            "n_left": 370, "n_left_halo": 35, "left_scale": 0.34, "left_min": -3.45,
            "n_right": 420, "n_right_halo": 45, "right_scale": 0.38, "right_max": 3.45,
            "highlights": [
                (-2.15, 95.6, 58.0, -2.4, "N07 S618", (0, 12), "center", "bottom"),
                (1.92, 95.4, 70.0, 2.6, "N08 S632", (14, -14), "left", "top"),
                (3.38, 97.6, 80.0, 4.4, "HUB-673", (11, -1), "left", "center"),
            ],
        },
        {
            "xlabel": "响应 z 值\n(工况 D 对照基准)",
            "cbar_label": "响应 z 值\n(工况 D/基准)",
            "show_size_legend": True,
            "seed": 404,
            "n_center_top": 2200, "n_center_mid": 920, "n_center_bot": 350,
            "n_left": 390, "n_left_halo": 42, "left_scale": 0.40, "left_min": -3.65,
            "n_right": 490, "n_right_halo": 65, "right_scale": 0.48, "right_max": 4.05,
            "highlights": [
                (-2.62, 93.2, 70.0, -3.0, "N09 S180", (0, 13), "center", "bottom"),
                (-2.24, 81.2, 58.0, -2.4, "N10 S181", (-4, -13), "center", "top"),
                (2.04, 90.8, 66.0, 2.8, "N11 S110", (13, -11), "left", "top"),
                (2.22, 67.2, 48.0, 3.0, "N12 S417", (11, -10), "left", "top"),
                (4.06, 95.6, 76.0, 5.7, "HUB-673", (11, -1), "left", "center"),
            ],
        },
        {
            "xlabel": "响应 z 值\n(工况 E 对比参比)",
            "cbar_label": "响应 z 值\n(工况 E-参比)",
            "show_size_legend": False,
            "seed": 505,
            "n_center_top": 2300, "n_center_mid": 960, "n_center_bot": 370,
            "n_left": 340, "n_left_halo": 32, "left_scale": 0.32, "left_min": -3.35,
            "n_right": 620, "n_right_halo": 90, "right_scale": 0.62, "right_max": 4.45,
            "highlights": [
                (-2.12, 68.5, 62.0, -2.8, "N13 S242", (0, 13), "center", "bottom"),
                (1.88, 96.4, 72.0, 2.6, "HUB-673", (0, 13), "center", "bottom"),
                (2.26, 94.2, 74.0, 2.9, "N14 S148", (14, -13), "left", "top"),
            ],
        },
    ]

    # Calibrated figure size so tight-cropped PNG hits AR ~ 3.406 (matching 2003x588)
    fig = plt.figure(figsize=(16.25, 5.20), facecolor="#FFFFFF")

    # Panel geometry carefully aligned to reference proportions
    panel_x0 = [0.084, 0.267, 0.450, 0.633, 0.816]
    ax_w = 0.084
    ax_y0 = 0.292
    ax_h = 0.525

    # Panel letter 'e' at top-left
    fig.text(
        0.032, 0.895, "e",
        fontsize=17, fontweight="bold", color="#111111",
        ha="left", va="top",
    )

    # Size legend reference sizes (100%, 50%, 25%)
    leg_pcts = [100, 50, 25]

    for idx, cfg in enumerate(panels):
        rng = np.random.default_rng(cfg["seed"])
        x0 = panel_x0[idx]

        ax = fig.add_axes([x0, ax_y0, ax_w, ax_h])
        ax.set_facecolor("#FFFFFF")

        zc, yc, sc, _, z_out, y_out, c_out = _generate_panel_data(rng, cfg)

        # Center neutral points
        if isinstance(center_color, str):
            c_rgb = np.array(matplotlib.colors.to_rgb(center_color))
        else:
            c_rgb = np.array(center_color)
        jitter = rng.uniform(-0.06, 0.06, size=(len(zc), 1))
        center_colors = np.clip(c_rgb[None, :] + jitter, 0.0, 1.0)
        ax.scatter(
            zc, yc, s=sc, c=center_colors,
            alpha=0.58, edgecolors="none", linewidths=0,
            zorder=2, rasterized=False,
        )

        # Outer colored translucent bubbles (soft airy watercolor blend like Nature original)
        order = np.argsort(-c_out)
        z_o = z_out[order]
        y_o = y_out[order]
        s_o = _size_from_cons(c_out[order])
        # Keep true z mapping (slightly softened) so overlapping circles stay pastel peach & sky-blue
        z_color = np.sign(z_o) * (np.abs(z_o) * 0.82)
        colors_o = cmap(norm(z_color))
        ax.scatter(
            z_o, y_o, s=s_o, c=colors_o,
            alpha=0.22, edgecolors="none", linewidths=0,
            zorder=3, rasterized=False,
        )

        # Dashed vertical threshold lines at z = -2 and z = +2
        ax.axvline(-2.0, color="#141414", linestyle=(0, (4.2, 3.0)), linewidth=1.15, zorder=5)
        ax.axvline(2.0, color="#141414", linestyle=(0, (4.2, 3.0)), linewidth=1.15, zorder=5)

        # Highlighted nodes with opaque color fill & bright yellow border ring
        for (hz, hy, hcons, hz_col, hlbl, hofs, hha, hva) in cfg["highlights"]:
            hs = float(_size_from_cons(hcons))
            hrgba = cmap(norm(hz_col))
            ax.scatter(
                [hz], [hy], s=[hs], color=[hrgba],
                alpha=0.98, edgecolors=[ring_color], linewidths=1.65,
                zorder=10,
            )
            txt = ax.annotate(
                hlbl,
                xy=(hz, hy),
                xytext=hofs,
                textcoords="offset points",
                fontsize=7.9,
                color="#141414",
                ha=hha,
                va=hva,
                zorder=12,
                annotation_clip=False,
            )
            txt.set_path_effects([pe.withStroke(linewidth=2.2, foreground="#FFFFFF", alpha=0.88)])

        # Axes limits, ticks, labels, and spines
        ax.set_xlim(-4.65, 4.35)
        ax.set_ylim(-1.0, 101.0)
        ax.set_xticks([-4, -2, 0, 2, 4])
        ax.set_yticks([0, 20, 40, 60, 80, 100])
        ax.tick_params(axis="both", which="major", labelsize=8.0, length=3.0, width=0.8, pad=2.5, colors="#1A1A1A")

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.85)
        ax.spines["left"].set_color("#1A1A1A")
        ax.spines["bottom"].set_linewidth(0.85)
        ax.spines["bottom"].set_color("#1A1A1A")

        ax.set_ylabel("效应发生概率\n(A>B 跃迁, %)", fontsize=8.3, color="#141414", labelpad=5)
        ax.set_xlabel(cfg["xlabel"], fontsize=8.3, color="#141414", labelpad=5)

        # Compact vertical colorbar positioned at lower-right beside the scatter box
        cb_x = x0 + ax_w + 0.0155
        cb_y = ax_y0 + 0.025
        cb_w = 0.0072
        cb_h = 0.165
        cax = fig.add_axes([cb_x, cb_y, cb_w, cb_h])
        cb = ColorbarBase(cax, cmap=cmap, norm=norm, orientation="vertical")
        cb.outline.set_visible(False)
        cb.set_ticks([-6, 6])
        cb.set_ticklabels(["-6", "+6"])
        cax.yaxis.set_ticks_position("left")
        cax.tick_params(axis="y", length=0, labelsize=7.5, pad=2.0, colors="#141414")

        # Rotated colorbar label immediately right of colorbar
        fig.text(
            cb_x + cb_w + 0.0038,
            cb_y + cb_h * 0.5,
            cfg["cbar_label"],
            fontsize=7.3,
            color="#141414",
            rotation=90,
            ha="left",
            va="center",
            linespacing=1.18,
        )

        # Size legend (Panels 1–4 only, matching reference layout)
        if cfg["show_size_legend"]:
            leg_cx = cb_x + 0.018
            fig.text(
                leg_cx,
                ax_y0 - 0.020,
                "稳健性占比\n(%, 102 节点)",
                fontsize=7.3,
                color="#141414",
                ha="center",
                va="top",
                linespacing=1.18,
            )
            # Place custom tiny legend below the title text without any frame
            leg_ax = fig.add_axes([leg_cx - 0.026, ax_y0 - 0.215, 0.052, 0.125])
            leg_ax.set_axis_off()
            leg_ax.set_xlim(0, 1)
            leg_ax.set_ylim(0, 1)
            ys_leg = [0.78, 0.45, 0.16]
            for yp, pct in zip(ys_leg, leg_pcts):
                ms_area = float(_size_from_cons(pct)) * 0.78
                leg_ax.scatter(
                    [0.24], [yp], s=[ms_area], color=["#D5D5D5"],
                    edgecolors="none", alpha=0.9,
                )
                leg_ax.text(
                    0.50, yp, f"{pct}%",
                    fontsize=7.4, color="#141414", ha="left", va="center",
                )

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF", bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)


if __name__ == "__main__":
    main()
