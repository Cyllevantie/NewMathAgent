# -*- coding: utf-8 -*-
"""1:1 replication of Nature Energy Fig. 4 — 多行业中心性山脊分布图 (d00435)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Polygon, Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_default_industry_cmap():
    stops = [
        (0.00, "#A9E2D1"),
        (0.18, "#3CB8AC"),
        (0.38, "#1F8CA3"),
        (0.60, "#275A96"),
        (0.80, "#262361"),
        (1.00, "#050408"),
    ]
    return mcolors.LinearSegmentedColormap.from_list("nat_energy_teal_indigo", stops, N=512)


def _build_default_gray_cmap():
    stops = [
        (0.00, "#E1E2E4"),
        (0.25, "#C3C5C7"),
        (0.55, "#8C8E92"),
        (0.80, "#3A3A3D"),
        (1.00, "#0B0B0C"),
    ]
    return mcolors.LinearSegmentedColormap.from_list("nat_energy_gray", stops, N=512)


def _eval_mixture(x, peaks):
    """Evaluate sum of Gaussians: list of (amp, mu, sigma)."""
    y = np.zeros_like(x, dtype=float)
    for amp, mu, sig in peaks:
        y += amp * np.exp(-0.5 * ((x - mu) / sig) ** 2)
    return y


def _render_ridge(ax, x, y, y0, max_h, cmap, x_norm_scale=1.0, zorder_base=2,
                  edge_color="#1D1D20", lw=0.72, thresh=0.004, draw_zero_segments=False):
    """Draw a smooth horizontal-gradient-filled ridge curve using Polygon-clipped imshow."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    y = np.where(y < thresh, 0.0, y)
    if np.max(y) <= 0:
        return

    y_scaled = y / np.max(y) * max_h
    if not draw_zero_segments:
        # Single continuous ridge cropped to active support
        idx = np.where(y_scaled > 0)[0]
        i0, i1 = idx[0], idx[-1]
        xs = x[i0:i1 + 1]
        ys = y_scaled[i0:i1 + 1]
        # Force ends cleanly to 0 for crisp filled silhouette
        ys_poly = ys.copy()
        ys_poly[0] = 0.0
        ys_poly[-1] = 0.0
        verts = np.vstack([
            np.column_stack([xs, y0 + ys_poly]),
            [[xs[-1], y0], [xs[0], y0]],
        ])
        poly = Polygon(verts, closed=True, facecolor="none", edgecolor="none", zorder=zorder_base)
        ax.add_patch(poly)
        x_norm = np.clip(xs / x_norm_scale, 0.0, 1.0)
        rgba = cmap(x_norm)[None, :, :]
        im = ax.imshow(
            rgba,
            extent=[xs[0], xs[-1], y0, y0 + max_h],
            origin="lower",
            aspect="auto",
            interpolation="bicubic",
            zorder=zorder_base,
        )
        im.set_clip_path(poly)
        ax.plot(xs, y0 + ys_poly, color=edge_color, lw=lw, solid_capstyle="round",
                solid_joinstyle="round", zorder=zorder_base + 0.2)
    else:
        # Split into contiguous non-zero segments (handles small detached tail islands)
        active = y_scaled > 0
        padded = np.concatenate([[False], active, [False]])
        starts = np.where(padded[1:] & ~padded[:-1])[0]
        ends = np.where(~padded[1:] & padded[:-1])[0]
        for s_idx, e_idx in zip(starts, ends):
            if e_idx - s_idx < 3:
                continue
            xs = x[s_idx:e_idx]
            ys = y_scaled[s_idx:e_idx].copy()
            ys[0] = 0.0
            ys[-1] = 0.0
            verts = np.vstack([
                np.column_stack([xs, y0 + ys]),
                [[xs[-1], y0], [xs[0], y0]],
            ])
            poly = Polygon(verts, closed=True, facecolor="none", edgecolor="none", zorder=zorder_base)
            ax.add_patch(poly)
            x_norm = np.clip(xs / x_norm_scale, 0.0, 1.0)
            rgba = cmap(x_norm)[None, :, :]
            im = ax.imshow(
                rgba,
                extent=[xs[0], xs[-1], y0, y0 + max_h],
                origin="lower",
                aspect="auto",
                interpolation="bicubic",
                zorder=zorder_base,
            )
            im.set_clip_path(poly)
            ax.plot(xs, y0 + ys, color=edge_color, lw=lw, solid_capstyle="round",
                    solid_joinstyle="round", zorder=zorder_base + 0.2)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )

    # Check recolor hooks
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_discrete = bool(pal_env or custom_env)
    recolor_cmap = bool(cmap_env)

    if recolor_discrete:
        pal = get_palette("auto")
        # Ensure at least 4 distinct colors
        while len(pal) < 4:
            pal = list(pal) + ["#4C72B0", "#DD8452", "#55A868", "#C44E52"]
        c_ind, c_trans, c_heat, c_power = pal[0], pal[1], pal[2], pal[3]
    else:
        c_ind = "#3164A4"
        c_trans = "#68696C"
        c_heat = "#BFC1C3"
        c_power = "#EDEDEE"

    if recolor_cmap:
        cmap_ind = plt.get_cmap(cmap_env)
        # In recolor mode, use a softer muted slice of the selected cmap for non-industry ridges
        # so theme recolor difference is vivid and cohesive
        cmap_other = mcolors.LinearSegmentedColormap.from_list(
            "recolor_other",
            [cmap_ind(0.15), cmap_ind(0.45), cmap_ind(0.75), cmap_ind(0.95)],
            N=256,
        )
        shade_bg = "#F1F5F8"
    else:
        cmap_ind = _build_default_industry_cmap()
        cmap_other = _build_default_gray_cmap()
        shade_bg = "#F5F3F9"

    # Sector definitions (top -> bottom)
    sectors = [
        ("化工", "ind", 680),
        ("钢铁", "ind", 420),
        ("有色金属", "ind", 125),
        ("非金属矿", "ind", 1450),
        ("其他", "ind", 1220),
        ("制浆造纸", "ind", 580),
        ("炼化", "ind", 130),
        ("航空", "trans", 270),
        ("航运", "trans", 830),
        ("重卡货运", "trans", 960),
        ("供热", "heat", 7150),
        ("发电", "power", 620),
    ]
    n_rows = len(sectors)
    group_color_map = {"ind": c_ind, "trans": c_trans, "heat": c_heat, "power": c_power}

    # Share above 90th percentile (exact labels from reference)
    pct_b = ["26%", "10%", "20%", "6%", "8%", "5%", "10%", "3%", "25%", "10%", "8%", "8%"]
    pct_c = ["38%", "35%", "38%", "24%", "24%", "24%", "23%", "1%", "6%", "0", "1%", "5%"]

    # Parametric ridge profiles matching reference silhouettes closely
    # Panel b: Degree centrality | hydrogen valley (x in [0, 1.02])
    xb = np.linspace(0.0, 1.04, 600)
    specs_b = [
        # Chemicals (26%): broad peak ~0.13, dip ~0.55, prominent right peak ~0.77
        [(0.92, 0.13, 0.115), (0.48, 0.36, 0.13), (0.28, 0.56, 0.095), (0.95, 0.77, 0.088), (0.22, 0.90, 0.055)],
        # Iron and steel (10%): wide rounded peak ~0.18, shoulder ~0.48, tail bump ~0.82
        [(0.95, 0.17, 0.115), (0.62, 0.39, 0.125), (0.35, 0.58, 0.10), (0.34, 0.81, 0.08), (0.11, 0.94, 0.055)],
        # Non-ferrous metals (20%): broad plateau ~0.10-0.36, dip ~0.58, strong bump ~0.81
        [(0.86, 0.13, 0.115), (0.76, 0.34, 0.13), (0.40, 0.56, 0.10), (0.88, 0.80, 0.085), (0.18, 0.94, 0.055)],
        # Non-metallic minerals (6%): clean tall peak ~0.17, smooth tail
        [(1.05, 0.17, 0.105), (0.42, 0.41, 0.125), (0.24, 0.62, 0.12), (0.11, 0.82, 0.10)],
        # Other (8%): crisp peak ~0.12, broad shoulder ~0.35, tapering tail
        [(1.02, 0.12, 0.095), (0.50, 0.34, 0.135), (0.24, 0.60, 0.13), (0.13, 0.82, 0.10)],
        # Pulp and paper (5%): broad rounded mound ~0.10-0.30, tapering smoothly
        [(0.92, 0.12, 0.105), (0.68, 0.30, 0.115), (0.32, 0.53, 0.13), (0.14, 0.77, 0.12)],
        # Refining (10%): sharpish peak ~0.10, mid shoulder ~0.39, small bump ~0.78
        [(1.05, 0.10, 0.085), (0.45, 0.34, 0.125), (0.20, 0.55, 0.10), (0.26, 0.78, 0.085), (0.06, 0.91, 0.05)],
        # Aviation (3%): crisp tall peak ~0.07, quick drop + faint long tail
        [(1.08, 0.075, 0.078), (0.34, 0.25, 0.085), (0.18, 0.42, 0.095), (0.08, 0.64, 0.12), (0.03, 0.84, 0.08)],
        # Shipping (25%): low peak ~0.08, dip ~0.27, mid bump ~0.48, strong dark right hump ~0.81
        [(0.62, 0.085, 0.075), (0.16, 0.25, 0.075), (0.54, 0.47, 0.095), (0.42, 0.64, 0.085), (0.76, 0.81, 0.088), (0.16, 0.96, 0.055)],
        # Heavy duty (10%): broad peak ~0.11, gradual decline with gentle bumps
        [(0.86, 0.11, 0.10), (0.52, 0.31, 0.115), (0.34, 0.53, 0.115), (0.26, 0.76, 0.105), (0.07, 0.93, 0.05)],
        # Heat (8%): rounded peak ~0.13, moderate shoulder ~0.48, gentle tail
        [(0.95, 0.125, 0.11), (0.40, 0.34, 0.12), (0.38, 0.52, 0.105), (0.22, 0.72, 0.105), (0.11, 0.89, 0.08)],
        # Power (8%): peak ~0.11, minor bump ~0.44, thin tail to ~0.95
        [(1.02, 0.11, 0.088), (0.32, 0.32, 0.10), (0.26, 0.49, 0.085), (0.14, 0.72, 0.11), (0.05, 0.90, 0.065)],
    ]

    # Panel c: Betweenness centrality | hydrogen corridors (x in [0, 0.80])
    xc = np.linspace(0.0, 0.80, 640)
    specs_c = [
        # Chemicals (38%): sharp peak ~0.025, bump ~0.15, tail to ~0.56
        [(1.05, 0.025, 0.032), (0.46, 0.13, 0.058), (0.16, 0.27, 0.065), (0.10, 0.39, 0.06), (0.035, 0.52, 0.04)],
        # Iron and steel (35%): peak ~0.032, hump ~0.16, tail to ~0.44
        [(1.00, 0.030, 0.033), (0.48, 0.135, 0.055), (0.16, 0.26, 0.062), (0.05, 0.38, 0.045)],
        # Non-ferrous metals (38%): peak ~0.028, bump ~0.17, tail to ~0.40 + tiny island ~0.53
        [(1.02, 0.026, 0.030), (0.42, 0.155, 0.048), (0.19, 0.265, 0.055), (0.06, 0.37, 0.038), (0.03, 0.53, 0.022)],
        # Non-metallic minerals (24%): tall narrow peak ~0.025, smooth tail to ~0.47
        [(1.08, 0.026, 0.032), (0.36, 0.13, 0.055), (0.14, 0.25, 0.065), (0.055, 0.39, 0.065)],
        # Other (24%): tall peak ~0.025, smooth tail to ~0.49
        [(1.05, 0.024, 0.031), (0.38, 0.125, 0.055), (0.14, 0.255, 0.068), (0.055, 0.41, 0.065)],
        # Pulp and paper (24%): peak ~0.026, smooth tail to ~0.46
        [(1.02, 0.026, 0.033), (0.40, 0.13, 0.058), (0.13, 0.265, 0.062), (0.05, 0.39, 0.055)],
        # Refining (23%): tall narrow peak ~0.025, bump ~0.15, tail to ~0.51 + tiny island ~0.64
        [(1.10, 0.026, 0.029), (0.35, 0.14, 0.048), (0.12, 0.27, 0.062), (0.075, 0.42, 0.058), (0.032, 0.64, 0.022)],
        # Aviation (1%): narrow peak ~0.008, very short tail to ~0.14
        [(0.95, 0.006, 0.020), (0.16, 0.068, 0.032), (0.045, 0.115, 0.022)],
        # Shipping (6%): short peak ~0.006, tail to ~0.18
        [(0.55, 0.005, 0.018), (0.20, 0.065, 0.036), (0.065, 0.135, 0.030)],
        # Heavy duty (0): ultra narrow sharp spike to ~0.11
        [(0.92, 0.003, 0.014), (0.15, 0.048, 0.026), (0.04, 0.09, 0.020)],
        # Heat (1%): narrow spike to ~0.13
        [(0.88, 0.004, 0.015), (0.16, 0.052, 0.030), (0.05, 0.105, 0.022)],
        # Power (5%): narrow peak ~0.008, tail to ~0.16 + tiny dot ~0.195
        [(0.68, 0.008, 0.019), (0.14, 0.068, 0.030), (0.05, 0.125, 0.024), (0.028, 0.195, 0.012)],
    ]

    # Exact aspect ratio 2163 x 1018 (ar = 2.1248)
    fig = plt.figure(figsize=(10.8, 5.083), facecolor="#FFFFFF")

    # Panel positions matching reference geometry (tighter left margin for concise CJK labels)
    y_bot, y_h = 0.095, 0.842
    ax_a = fig.add_axes([0.092, y_bot, 0.148, y_h])
    ax_b = fig.add_axes([0.268, y_bot, 0.288, y_h])
    ax_c = fig.add_axes([0.578, y_bot, 0.288, y_h])

    # Row vertical positions (index 0 = top row, index 11 = bottom row)
    y_base_list = np.arange(n_rows - 1, -1, -1, dtype=float)
    row_pad_top = 0.92
    row_pad_bot = -0.35
    ridge_max_h = 0.72
    circle_y_offset = 0.27
    circle_x = 1.120
    circle_s = 325  # diameter ~18 pt in 10.8x5.083 figure

    # ── Panel a: Number of offtakers (承购方数量) ──
    ax_a.set_facecolor("#FFFFFF")
    bar_colors = [group_color_map[g] for _, g, _ in sectors]
    vals = [v for _, _, v in sectors]
    labels = [name for name, _, _ in sectors]
    ax_a.barh(
        y_base_list,
        vals,
        height=0.68,
        color=bar_colors,
        edgecolor="none",
        align="center",
        zorder=3,
    )
    ax_a.set_yticks(y_base_list)
    ax_a.set_yticklabels(labels, fontsize=9.0, color="#1D1D20")
    ax_a.set_ylim(row_pad_bot - 0.12, n_rows - 1 + 0.62)
    ax_a.set_xlim(0, 8000)
    ax_a.set_xticks([0, 2000, 4000, 6000, 8000])
    ax_a.set_xticklabels(["0", "2,000", "4,000", "6,000", "8,000"], fontsize=7.6, color="#222222")
    ax_a.tick_params(axis="x", length=3.5, width=0.75, color="#222222", pad=3)
    ax_a.tick_params(axis="y", length=3.5, width=0.75, color="#222222", pad=4)
    ax_a.set_title("承购方数量", fontsize=10.2, fontweight="normal", color="#1D1D20", pad=9, loc="center")
    for spine in ax_a.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(0.75)
        spine.set_color("#2B2B2E")

    # ── Helper for ridge panels b & c ──
    def _setup_ridge_panel(ax, x_grid, specs, pcts, p90_x, title, xlabel, detached=False):
        ax.set_facecolor("#FFFFFF")
        ax.set_xlim(0.0, 1.20)
        y_lo = row_pad_bot - 0.12 - 0.25
        y_hi = n_rows - 1 + 0.62 + 0.22
        ax.set_ylim(y_lo, y_hi)

        # Shaded region above 90th percentile
        ax.axvspan(p90_x, 1.20, facecolor=shade_bg, edgecolor="none", zorder=0)

        # Ridges (draw top-to-bottom so lower baselines never clip upper peaks improperly)
        for i in range(n_rows):
            grp = sectors[i][1]
            cmap_use = cmap_ind if grp == "ind" else cmap_other
            y0 = y_base_list[i] - 0.26
            y_curve = _eval_mixture(x_grid, specs[i])
            # Normalize relative ridge height cleanly
            if i >= 7 and title.startswith("介数"):
                # Keep bottom non-industry ridges visually shorter in panel c just like reference
                max_h_use = ridge_max_h * (0.72 if i in (7, 9, 10) else 0.56 if i == 11 else 0.45)
            elif i == 8 and title.startswith("度中心"):
                # Shipping in panel b has slightly flatter profile
                max_h_use = ridge_max_h * 0.56
            else:
                max_h_use = ridge_max_h * 0.90 if title.startswith("介数") else ridge_max_h * 0.84
            # Slight peak scale for crisp separation
            _render_ridge(
                ax,
                x_grid,
                y_curve,
                y0=y0,
                max_h=max_h_use,
                cmap=cmap_use,
                x_norm_scale=0.98 if title.startswith("度中心") else 0.48,
                zorder_base=2 + 0.05 * i,
                edge_color="#1E1E22",
                lw=0.70,
                thresh=0.018 if detached else 0.008,
                draw_zero_segments=detached,
            )

            # Share-above-90th circle badge
            cy = y0 + circle_y_offset
            ax.scatter(
                [circle_x],
                [cy],
                s=circle_s,
                facecolors="#FFFFFF",
                edgecolors="#141416",
                linewidths=0.85,
                zorder=8,
                clip_on=False,
            )
            ax.text(
                circle_x,
                cy,
                pcts[i],
                ha="center",
                va="center",
                fontsize=7.2,
                color="#141416",
                zorder=9,
            )

        # 90th percentile vertical line
        ax.axvline(p90_x, color="#222224", lw=0.92, zorder=6)

        ax.set_xticks([0.0, 0.3, 0.6, 0.9])
        ax.set_xticklabels(["0", "0.3", "0.6", "0.9"], fontsize=7.6, color="#222222")
        ax.set_yticks([])
        ax.tick_params(axis="x", length=3.5, width=0.75, color="#222222", pad=3)
        ax.set_xlabel(xlabel, fontsize=9.8, color="#1D1D20", labelpad=5)
        ax.set_title(title, fontsize=10.2, fontweight="normal", color="#1D1D20", pad=9, loc="center")
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_linewidth(0.75)
            spine.set_color("#2B2B2E")

    _setup_ridge_panel(
        ax_b, xb, specs_b, pct_b, p90_x=0.632,
        title="度中心性 | 氢能谷", xlabel="度中心性", detached=False,
    )
    _setup_ridge_panel(
        ax_c, xc, specs_c, pct_c, p90_x=0.138,
        title="介数中心性 | 氢能走廊", xlabel="介数中心性", detached=True,
    )

    # Panel labels a, b, c aligned with panel titles
    fig.text(0.022, 0.980, "a", fontsize=13.0, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.268, 0.980, "b", fontsize=13.0, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.578, 0.980, "c", fontsize=13.0, fontweight="bold", color="#111111", va="top", ha="left")

    # ── Right Legend Column (Sector group, Centrality colorbar, 90% line, Share circle) ──
    leg_x = 0.884

    # 1. Sector group
    fig.text(leg_x, 0.778, "行业分组", fontsize=9.2, color="#1D1D20", va="bottom", ha="left")
    swatch_items = [
        ("工业", c_ind),
        ("交通", c_trans),
        ("供热", c_heat),
        ("发电", c_power),
    ]
    sw_w, sw_h = 0.017, 0.032
    y_sw_top = 0.735
    for idx, (slabel, scol) in enumerate(swatch_items):
        yy = y_sw_top - idx * 0.033
        rect = Rectangle(
            (leg_x, yy), sw_w, sw_h,
            transform=fig.transFigure,
            facecolor=scol,
            edgecolor="none",
        )
        fig.patches.append(rect)
        fig.text(
            leg_x + sw_w + 0.008, yy + sw_h * 0.5,
            slabel,
            fontsize=8.2,
            color="#222222",
            va="center",
            ha="left",
        )

    # 2. Centrality colorbar
    fig.text(leg_x, 0.542, "中心性", fontsize=9.2, color="#1D1D20", va="bottom", ha="left")
    ax_cb = fig.add_axes([leg_x, 0.398, 0.017, 0.132])
    grad = np.linspace(0.0, 1.0, 256)[:, None]
    ax_cb.imshow(grad, aspect="auto", origin="lower", cmap=cmap_ind, extent=[0, 1, 0, 1])
    ax_cb.set_xticks([])
    ax_cb.set_yticks([0.0, 0.25, 0.50, 0.75, 1.00])
    ax_cb.set_yticklabels(["0", "0.25", "0.50", "0.75", "1.00"], fontsize=7.8, color="#222222")
    ax_cb.yaxis.tick_right()
    ax_cb.tick_params(axis="y", length=2.2, width=0.6, color="#FFFFFF", pad=4)
    for spine in ax_cb.spines.values():
        spine.set_visible(False)

    # 3. 90% percentile line legend item
    ax_leg_misc = fig.add_axes([0.880, 0.200, 0.115, 0.165])
    ax_leg_misc.set_xlim(0, 1)
    ax_leg_misc.set_ylim(0, 1)
    ax_leg_misc.axis("off")

    # Vertical line symbol
    ax_leg_misc.plot([0.145, 0.145], [0.70, 0.89], color="#222224", lw=1.0)
    ax_leg_misc.text(0.255, 0.795, "90% 分位数", fontsize=8.4, color="#1D1D20", va="center", ha="left")

    # Hollow circle symbol
    ax_leg_misc.scatter(
        [0.145], [0.35],
        s=360,
        facecolors="#FFFFFF",
        edgecolors="#141416",
        linewidths=1.0,
        zorder=5,
    )
    ax_leg_misc.text(
        0.31, 0.35, "高于 90%\n分位占比",
        fontsize=8.2, color="#1D1D20", va="center", ha="left", linespacing=1.22,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
