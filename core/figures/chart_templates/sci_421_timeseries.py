# -*- coding: utf-8 -*-
"""
d00421: 磁场强度、粒子回旋半径、损失锥与抛射角时序多面板图
1:1 pure-Matplotlib replication of Nature Astronomy Fig. 4 style.
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4))


def _resolve_colors():
    use_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 10:
            pal = pal + pal
        b_mag_c = pal[0]
        bx_c, by_c, bz_c = pal[1], pal[2], pal[3]
        mirror_c = pal[4] if len(pal) > 4 else pal[1]
        side_colors = [pal[0], pal[2], pal[1]]
        lc_north_c = pal[5] if len(pal) > 5 else pal[0]
        lc_south_c = pal[6] if len(pal) > 6 else pal[3]
        if cmap_name:
            cm = plt.get_cmap(cmap_name)
            proton_colors = [cm(v) for v in np.linspace(0.95, 0.15, 6)]
            elec_colors = [cm(v) for v in np.linspace(0.85, 0.10, 6)]
        else:
            proton_colors = [pal[i % len(pal)] for i in range(6)]
            elec_colors = [pal[(i + 2) % len(pal)] for i in range(6)]
    else:
        b_mag_c = "#000000"
        bx_c = "#006CA8"
        by_c = "#009C6C"
        bz_c = "#CC789C"
        proton_colors = ["#FCCC00", "#F0B454", "#C08430", "#906000", "#6C3C00", "#3C1800"]
        elec_colors = ["#B490FC", "#00D8FC", "#00B4CC", "#3C9CCC", "#3C60C0", "#2A3E78"]
        mirror_c = "#1890FC"
        side_colors = ["#543C30", "#00C0A8", "#FC843C"]
        lc_north_c = "#000000"
        lc_south_c = "#808080"
        if cmap_name:
            cm = plt.get_cmap(cmap_name)
            proton_colors = [cm(v) for v in np.linspace(0.95, 0.15, 6)]
            elec_colors = [cm(v) for v in np.linspace(0.85, 0.10, 6)]
            mirror_c = cm(0.65)
            side_colors = [cm(0.20), cm(0.55), cm(0.85)]

    return {
        "b_mag": b_mag_c,
        "bx": bx_c,
        "by": by_c,
        "bz": bz_c,
        "protons": proton_colors,
        "electrons": elec_colors,
        "mirror": mirror_c,
        "sides": side_colors,
        "lc_north": lc_north_c,
        "lc_south": lc_south_c,
    }


def _interp(x_ctrl, y_ctrl, x_new):
    return PchipInterpolator(x_ctrl, y_ctrl)(x_new)


def build_data():
    rng = np.random.default_rng(421)
    t = np.linspace(0.0, 30.0, 301)

    # Panel a: Magnetic field components (nT)
    tc_b = np.array([0, 3, 6, 9, 12, 14, 15.5, 16.5, 18.0, 19.5, 20.5, 22.0, 24.5, 27.0, 30.0])
    bx_c = np.array([68, 72, 79, 80, 60, 20, -18, -42, -55, -48, -32, -5, 15, 12, -2])
    by_c = np.array([-18, -15, -5, 32, 155, 268, 325, 320, 260, 145, 58, -15, -66, -78, -72])
    bz_c = np.array([-32, -62, -108, -162, -195, -165, -80, 15, 128, 198, 212, 190, 140, 102, 68])

    bx = _interp(tc_b, bx_c, t)
    by = _interp(tc_b, by_c, t)
    bz = _interp(tc_b, bz_c, t)
    b_mag = np.sqrt(bx**2 + by**2 + bz**2)

    # Panel b: Proton gyroradii (km) — proportional to 1 / |B|
    # At t=0, |B| ~ 77.5 nT; at peak ~ 332 nT
    inv_b = 1.0 / b_mag
    scale_p = np.array([8650.0, 6350.0, 4450.0, 3450.0, 2650.0, 2280.0])
    # Slight smooth modulation matching the slight asymmetry on the right
    mod = 1.0 + 0.03 * np.sin(2.0 * np.pi * (t - 2.0) / 30.0)
    b_norm = (inv_b / inv_b[0]) * mod
    # Adjust slightly so left/right match reference closely
    b_norm = b_norm * np.linspace(1.0, 0.96, len(t))
    protons = [s * b_norm for s in scale_p]

    # Panel c: Electron gyroradii (km) — same 1 / |B| scaling
    scale_e = np.array([362.0, 122.0, 60.0, 30.0, 17.5, 11.5])
    electrons = [s * b_norm for s in scale_e]

    # Panels d & e: Discrete time points (~50 samples, step 0.6 min)
    t_pts = np.linspace(0.0, 30.0, 51)
    # North loss cone angle (deg)
    tc_ln = np.array([0, 3, 6, 9, 12, 14, 15.5, 17.0, 18.5, 20.5, 23, 26, 30])
    ln_c = np.array([20.0, 22.0, 26.0, 31.0, 41.0, 49.0, 55.0, 60.5, 59.0, 53.0, 42.0, 31.0, 23.5])
    lc_north = _interp(tc_ln, ln_c, t_pts) + rng.normal(0.0, 0.7, len(t_pts))
    lc_north = np.clip(lc_north, 18.0, 62.0)
    # Mirror ratio = 1 / sin^2(loss_cone)
    mr_north = 1.0 / (np.sin(np.deg2rad(lc_north)) ** 2)
    mr_north = mr_north + rng.normal(0.0, 0.06, len(t_pts))

    # South loss cone angle (deg)
    tc_ls_l = np.array([0.0, 3.0, 5.5, 7.5])
    ls_l_c = np.array([36.0, 41.0, 48.0, 57.5])
    tc_ls_r = np.array([20.4, 21.5, 23.5, 26.5, 30.0])
    ls_r_c = np.array([83.0, 72.0, 59.0, 48.5, 42.0])

    lc_south = np.full_like(t_pts, 90.0)
    mask_l = t_pts <= 7.8
    mask_r = t_pts >= 20.3
    lc_south[mask_l] = _interp(tc_ls_l, ls_l_c, t_pts[mask_l]) + rng.normal(0.0, 0.5, mask_l.sum())
    lc_south[mask_r] = _interp(tc_ls_r, ls_r_c, t_pts[mask_r]) + rng.normal(0.0, 0.5, mask_r.sum())
    lc_south = np.clip(lc_south, 30.0, 90.0)
    mr_south = 1.0 / (np.sin(np.deg2rad(lc_south)) ** 2)

    # Panel f: Electron pitch angle bands (Side 0, Side 1, Side 2)
    tc_s0 = np.array([0, 3, 6, 9, 12, 14.5, 16.7, 18.5, 20.5, 22.5, 25, 27.5, 30])
    s0_c = np.array([112, 106, 96, 78, 52, 26, 2, 26, 56, 86, 114, 126, 132])
    side0 = _interp(tc_s0, s0_c, t)
    # Keep crisp V-bounce near 16.7
    s0_lo = np.clip(side0 - 25.0, 0.0, 180.0)
    s0_hi = np.clip(side0 + 25.0, 0.0, 180.0)

    tc_s1 = np.array([0, 3, 6, 9, 12, 14.5, 16.7, 19.0, 21.0, 23.0, 26.0, 30.0])
    s1_c = np.array([108, 100, 88, 75, 67, 73, 92, 116, 131, 138, 134, 118])
    side1 = _interp(tc_s1, s1_c, t)
    s1_lo = np.clip(side1 - 25.0, 0.0, 180.0)
    s1_hi = np.clip(side1 + 25.0, 0.0, 180.0)

    tc_s2 = np.array([0, 3, 6, 9, 12, 14.5, 16.7, 19.0, 21.5, 24.0, 27.0, 30.0])
    s2_c = np.array([151, 164, 171, 159, 139, 116, 91, 66, 48, 50, 57, 54])
    side2 = _interp(tc_s2, s2_c, t)
    s2_lo = np.clip(side2 - 27.0, 0.0, 180.0)
    s2_hi = np.clip(side2 + 27.0, 0.0, 180.0)

    return {
        "t": t,
        "bx": bx,
        "by": by,
        "bz": bz,
        "b_mag": b_mag,
        "protons": protons,
        "electrons": electrons,
        "t_pts": t_pts,
        "lc_north": lc_north,
        "mr_north": mr_north,
        "lc_south": lc_south,
        "mr_south": mr_south,
        "side0": (side0, s0_lo, s0_hi),
        "side1": (side1, s1_lo, s1_hi),
        "side2": (side2, s2_lo, s2_hi),
    }


def _add_vlines(ax):
    ax.axvline(16.0, color="#000000", ls=(0, (5, 2, 1, 2)), lw=1.05, zorder=5)
    ax.axvline(18.0, color="#000000", ls=(0, (4.5, 2.5)), lw=2.3, zorder=5)
    ax.axvline(20.5, color="#000000", ls=(0, (5, 2, 1, 2)), lw=1.05, zorder=5)


def _style_axis(ax, show_xticklabels=False):
    ax.set_xlim(0.0, 30.0)
    ax.set_xticks([0, 5, 10, 15, 20, 25, 30])
    if show_xticklabels:
        ax.set_xticklabels(["21:30", "21:35", "21:40", "21:45", "21:50", "21:55", "22:00"], fontsize=10.5)
    else:
        ax.set_xticklabels([])
    ax.tick_params(axis="both", which="major", direction="out", length=4.2, width=0.9, labelsize=10.5)
    for sp in ax.spines.values():
        sp.set_linewidth(0.95)
        sp.set_color("#000000")


def _panel_label(ax, label, x=0.012, y=0.955):
    ax.text(
        x, y, label, transform=ax.transAxes,
        fontsize=17, fontweight="bold", va="top", ha="left",
        color="#000000", zorder=10,
    )


def render(out_png: Path):
    colors = _resolve_colors()
    d = build_data()
    t = d["t"]
    t_pts = d["t_pts"]

    # Reference aspect ratio: 1053 / 1295 = 0.813
    fig = plt.figure(figsize=(8.2, 10.0), facecolor="#FFFFFF")
    # Precise manual panel rectangles [left, bottom, width, height] in figure coords
    # matching reference spine positions closely
    left = 0.148
    width = 0.692
    heights = [0.120, 0.120, 0.120, 0.094, 0.094, 0.270]
    gap = 0.024
    bottoms = []
    cur = 0.068
    for h in reversed(heights):
        bottoms.append(cur)
        cur += h + gap
    bottoms.reverse()

    axes = [fig.add_axes([left, b, width, h]) for b, h in zip(bottoms, heights)]
    ax_a, ax_b, ax_c, ax_d, ax_e, ax_f = axes

    # ── Panel a: Magnetic field ──
    ax_a.axhline(0.0, color="#000000", ls="--", lw=0.85, zorder=1)
    ax_a.plot(t, d["bx"], color=colors["bx"], lw=1.9, zorder=3)
    ax_a.plot(t, d["by"], color=colors["by"], lw=1.9, zorder=3)
    ax_a.plot(t, d["bz"], color=colors["bz"], lw=1.9, zorder=3)
    ax_a.plot(t, d["b_mag"], color=colors["b_mag"], lw=2.8, zorder=4)
    _add_vlines(ax_a)
    _style_axis(ax_a)
    ax_a.set_ylim(-400, 400)
    ax_a.set_yticks([-400, -200, 0, 200, 400])
    ax_a.set_ylabel("磁场强度\nKTH22 (nT)", fontsize=11.5, labelpad=6)
    _panel_label(ax_a, "a")

    # Inline colored legend at bottom-right inside Panel a
    items = [
        (r"$|\mathbf{B}|$", colors["b_mag"], "bold"),
        (r"$B_X$", colors["bx"], "normal"),
        (r"$B_Y$", colors["by"], "normal"),
        (r"$B_Z$", colors["bz"], "normal"),
    ]
    x_pos = 0.785
    for txt, col, fw in items:
        ax_a.text(
            x_pos, 0.08, txt, transform=ax_a.transAxes,
            fontsize=11.0, color=col, fontweight=fw, ha="left", va="bottom", zorder=10,
        )
        x_pos += 0.050

    # ── Panel b: Protons gyroradius ──
    for curve, col in zip(d["protons"], colors["protons"]):
        ax_b.plot(t, curve, color=col, lw=1.9, zorder=3)
    _add_vlines(ax_b)
    _style_axis(ax_b)
    ax_b.set_ylim(0, 9600)
    ax_b.set_yticks([1000, 3000, 5000, 7000, 9000])
    ax_b.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    _panel_label(ax_b, "b", y=0.96)
    ax_b.text(0.135, 0.86, "质子", transform=ax_b.transAxes, fontsize=11.5, color="#000000", va="top", ha="left")

    # ── Panel c: Electrons gyroradius ──
    for curve, col in zip(d["electrons"], colors["electrons"]):
        ax_c.plot(t, curve, color=col, lw=1.9, zorder=3)
    _add_vlines(ax_c)
    _style_axis(ax_c)
    ax_c.set_ylim(-15, 480)
    ax_c.set_yticks([0, 100, 200, 300, 400])
    _panel_label(ax_c, "c", y=0.96)
    ax_c.text(0.135, 0.86, "电子", transform=ax_c.transAxes, fontsize=11.5, color="#000000", va="top", ha="left")

    # Shared y-label centered across panels b and c
    yc_bc = 0.5 * ((bottoms[1] + heights[1]) + bottoms[2])
    fig.text(0.050, yc_bc, "回旋半径\n(km)", fontsize=11.5, rotation=90, va="center", ha="center", color="#000000")

    # ── Panel d: North loss cone & mirror ratio ──
    ax_d.axhline(0.0, color="#000000", ls="--", lw=0.85, zorder=1)
    ax_d.scatter(t_pts, d["lc_north"], s=14, color=colors["lc_north"], marker="o", linewidths=0, zorder=4)
    _add_vlines(ax_d)
    _style_axis(ax_d)
    ax_d.set_ylim(-10, 104)
    ax_d.set_yticks([0, 30, 60, 90])
    _panel_label(ax_d, "d", y=0.92)
    ax_d.text(0.84, 0.84, "北侧", transform=ax_d.transAxes, fontsize=11.2, color="#000000", va="top", ha="left")

    ax_dr = ax_d.twinx()
    ax_dr.scatter(t_pts, d["mr_north"], s=14, color=colors["mirror"], marker="s", linewidths=0, zorder=3)
    ax_dr.set_ylim(-0.2, 7.8)
    ax_dr.set_yticks([1, 3, 5, 7])
    ax_dr.tick_params(axis="y", direction="out", length=4.2, width=0.9, labelsize=10.5, colors=colors["mirror"])
    ax_dr.spines["right"].set_linewidth(0.95)
    ax_dr.spines["right"].set_color("#000000")
    ax_dr.spines["top"].set_visible(False)
    ax_dr.spines["left"].set_visible(False)
    ax_dr.spines["bottom"].set_visible(False)

    # ── Panel e: South loss cone & mirror ratio ──
    ax_e.axhline(0.0, color="#000000", ls="--", lw=0.85, zorder=1)
    ax_e.scatter(t_pts, d["lc_south"], s=14, color=colors["lc_south"], marker="o", linewidths=0, zorder=4)
    _add_vlines(ax_e)
    _style_axis(ax_e)
    ax_e.set_ylim(-10, 104)
    ax_e.set_yticks([0, 30, 60, 90])
    _panel_label(ax_e, "e", y=0.92)
    ax_e.text(0.84, 0.84, "南侧", transform=ax_e.transAxes, fontsize=11.2, color="#000000", va="top", ha="left")

    ax_er = ax_e.twinx()
    ax_er.scatter(t_pts, d["mr_south"], s=14, color=colors["mirror"], marker="s", linewidths=0, zorder=3)
    ax_er.set_ylim(-0.2, 7.8)
    ax_er.set_yticks([1, 3, 5, 7])
    ax_er.tick_params(axis="y", direction="out", length=4.2, width=0.9, labelsize=10.5, colors=colors["mirror"])
    ax_er.spines["right"].set_linewidth(0.95)
    ax_er.spines["right"].set_color("#000000")
    ax_er.spines["top"].set_visible(False)
    ax_er.spines["left"].set_visible(False)
    ax_er.spines["bottom"].set_visible(False)

    # Shared y-labels for panels d and e
    yc_de = 0.5 * ((bottoms[3] + heights[3]) + bottoms[4])
    fig.text(0.075, yc_de, "损失锥 (°)", fontsize=11.5, rotation=90, va="center", ha="center", color="#000000")
    fig.text(
        0.908, yc_de,
        "镜像比\n" + r"($B_{\max}/B_{\mathrm{local}}$)",
        fontsize=11.5, rotation=-90, va="center", ha="center", color=colors["mirror"],
    )

    # ── Panel f: Electron Pitch Angle ──
    ax_f.axhline(90.0, color="#000000", ls="--", lw=0.85, zorder=1)
    for (mean_y, lo_y, hi_y), col in zip([d["side0"], d["side1"], d["side2"]], colors["sides"]):
        ax_f.fill_between(t, lo_y, hi_y, color=col, alpha=0.28, linewidth=0, zorder=2)
        ax_f.plot(t, mean_y, color=col, lw=1.55, zorder=3)

    # North loss cone lines (both hemispheres)
    ax_f.plot(t_pts, d["lc_north"], color=colors["lc_north"], lw=1.2, marker="o", markersize=3.5, zorder=4)
    ax_f.plot(t_pts, 180.0 - d["lc_north"], color=colors["lc_north"], lw=1.2, marker="o", markersize=3.5, zorder=4)
    # South loss cone lines (both hemispheres)
    ax_f.plot(t_pts, d["lc_south"], color=colors["lc_south"], lw=1.2, marker="o", markersize=3.5, zorder=4)
    ax_f.plot(t_pts, 180.0 - d["lc_south"], color=colors["lc_south"], lw=1.2, marker="o", markersize=3.5, zorder=4)

    _add_vlines(ax_f)
    _style_axis(ax_f, show_xticklabels=True)
    ax_f.set_ylim(0, 180)
    ax_f.set_yticks([0, 30, 60, 90, 120, 150, 180])
    ax_f.set_ylabel("电子抛射角 (°)", fontsize=11.5, labelpad=6)
    ax_f.set_xlabel("时间 (UTC) (2024年9月4日)", fontsize=11.5, labelpad=8)
    _panel_label(ax_f, "f", y=0.96)

    # Right-side clean legend matching reference
    lx = 1.035
    ax_f.text(lx, 0.72, "损失锥", transform=ax_f.transAxes, fontsize=11.5, color="#000000", ha="left", va="center")
    ax_f.plot([lx, lx + 0.042], [0.64, 0.64], transform=ax_f.transAxes, color=colors["lc_north"], lw=2.3, clip_on=False)
    ax_f.text(lx + 0.06, 0.64, "北侧", transform=ax_f.transAxes, fontsize=10.8, color="#000000", ha="left", va="center")
    ax_f.plot([lx, lx + 0.042], [0.57, 0.57], transform=ax_f.transAxes, color=colors["lc_south"], lw=2.3, clip_on=False)
    ax_f.text(lx + 0.06, 0.57, "南侧", transform=ax_f.transAxes, fontsize=10.8, color="#000000", ha="left", va="center")

    side_labels = [("侧区 0", colors["sides"][0]), ("侧区 1", colors["sides"][1]), ("侧区 2", colors["sides"][2])]
    for i, (lab, col) in enumerate(side_labels):
        ax_f.text(
            lx, 0.455 - i * 0.065, lab, transform=ax_f.transAxes,
            fontsize=11.0, color=col, ha="left", va="center",
        )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    render(out_path)
