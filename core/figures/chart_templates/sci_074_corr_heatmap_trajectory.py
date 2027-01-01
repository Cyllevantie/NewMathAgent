"""1:1 Replicated Template: d00074 — 多状态相空间扫描轨迹与耦合相关热图超宽复合面板.

Pure Python/Matplotlib ultra-wide (3.24:1) composite reproduction:
  - Panel a: Black periodic-lattice sweep-time map + overlaid trajectory + gradient bar + scale bar
  - Middle 3 panels: 模块 1/2/3 hexagonal mode insets + alternating dual-color phase-space sweep branches
  - Panel b: Two stacked high-contrast bimodal coupling correlation heatmaps with white crosshairs
  - Panel c: Overlapping sweep-length distributions + linear scaling regression scatter plot

Supports live recoloring via NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, Rectangle
import numpy as np

# Ensure NewMathAgent palette hooks resolve cleanly
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_colormap, get_palette
except Exception:  # pragma: no cover
    def get_palette(name: str = "auto", n: int = 8):
        return ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4", "#91D1C2", "#DC0000"][:n]

    def get_colormap(name: str = "viridis"):
        return plt.get_cmap(name)

# Typography & math rendering contract
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme() -> dict:
    """Return exact original palette by default, or dynamically switch under NMA env vars."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal.extend(pal)
        traj_blue = pal[1]
        traj_orange = pal[0]
        origin_red = pal[7]
        hist_colors = [pal[0], pal[3], pal[1]]
        sweep_cmap = LinearSegmentedColormap.from_list(
            "nma_sweep", [pal[1], pal[3], pal[0]], N=256
        )
        scatter_colors = pal[:8]
    else:
        traj_blue = "#3399D9"
        traj_orange = "#FE861F"
        origin_red = "#E61E19"
        hist_colors = ["#FF7474", "#B060B8", "#506EFF"]
        sweep_cmap = LinearSegmentedColormap.from_list(
            "orig_sweep", ["#07F8FF", "#3A88FF", "#7B72FF", "#F906FF"], N=256
        )
        scatter_colors = [
            "#E6194B", "#3CB44B", "#4363D8", "#F58231", "#911EB4",
            "#42D4F4", "#F032E6", "#1F2937", "#9A6324", "#469990",
        ]

    if env_cmap:
        try:
            corr_cmap = get_colormap(env_cmap)
            inset_cmap = get_colormap(env_cmap)
        except Exception:
            corr_cmap = plt.get_cmap(env_cmap)
            inset_cmap = plt.get_cmap(env_cmap)
    else:
        corr_cmap = LinearSegmentedColormap.from_list(
            "orig_corr",
            ["#04020B", "#1E0B3A", "#56165A", "#9D2963", "#D84D3D", "#F98E26", "#FDE05B", "#FFFAD2"],
            N=256,
        )
        inset_cmap = LinearSegmentedColormap.from_list(
            "orig_inset",
            ["#3338B8", "#2B6CE6", "#25A6D4", "#4CD19A", "#A8E152", "#FDE725"],
            N=256,
        )

    return {
        "traj_blue": traj_blue,
        "traj_orange": traj_orange,
        "origin_red": origin_red,
        "hist_colors": hist_colors,
        "sweep_cmap": sweep_cmap,
        "corr_cmap": corr_cmap,
        "inset_cmap": inset_cmap,
        "scatter_colors": scatter_colors,
    }


def _hex_field(xx: np.ndarray, yy: np.ndarray, freq: float, angle_deg: float, phase: tuple[float, float]) -> np.ndarray:
    """Smooth triangular/hexagonal periodic spatial mode field in [0, 1]."""
    theta = np.deg2rad(angle_deg)
    xr = (xx - phase[0]) * np.cos(theta) - (yy - phase[1]) * np.sin(theta)
    yr = (xx - phase[0]) * np.sin(theta) + (yy - phase[1]) * np.cos(theta)
    s = np.zeros_like(xr)
    for k in range(3):
        a = k * np.pi / 3.0
        s += np.cos(freq * (xr * np.cos(a) + yr * np.sin(a)))
    val = np.clip((s + 1.5) / 4.5, 0.0, 1.0)
    return val ** 2.2


def _sq_box(fig_w: float, fig_h: float, x_in: float, y_in: float, size_in: float) -> list[float]:
    """Convert inch coordinates into normalized figure bbox guaranteeing exact 1:1 square axes."""
    return [x_in / fig_w, y_in / fig_h, size_in / fig_w, size_in / fig_h]


def _rect_box(fig_w: float, fig_h: float, x_in: float, y_in: float, w_in: float, h_in: float) -> list[float]:
    return [x_in / fig_w, y_in / fig_h, w_in / fig_w, h_in / fig_h]


def _draw_sweep_map_panel(
    fig: plt.Figure,
    fig_w: float,
    fig_h: float,
    x_in: float,
    y_in: float,
    size_in: float,
    theme: dict,
) -> None:
    """Panel a: black hexagonal blob sweep-time evolution + winding white trajectory + pointer."""
    ax = fig.add_axes(_sq_box(fig_w, fig_h, x_in, y_in, size_in))
    res = 280
    gx = np.linspace(0.0, 1.0, res)
    gy = np.linspace(0.0, 1.0, res)
    xx, yy = np.meshgrid(gx, gy)

    canvas = np.zeros((res, res, 3), dtype=np.float32)
    centers = [
        (0.14, 0.78), (0.58, 0.62), (0.90, 0.90),
        (0.32, 0.25), (0.86, 0.36), (0.64, 0.14),
        (0.08, 0.10), (0.42, 0.02), (0.95, 0.06),
        (0.11, 0.49),
    ]
    radii = [0.082, 0.090, 0.094, 0.072, 0.086, 0.088, 0.036, 0.068, 0.082, 0.030]
    drifts = [
        (0.12, -0.09), (0.11, -0.09), (0.09, -0.08),
        (0.10, -0.08), (0.11, -0.09), (0.11, -0.09),
        (0.04, -0.03), (0.08, -0.05), (0.08, -0.06),
        (0.04, -0.02),
    ]

    cmap = theme["sweep_cmap"]
    n_steps = 11
    for ti in range(n_steps):
        t = ti / (n_steps - 1)
        col = np.array(cmap(t)[:3], dtype=np.float32)
        for (cx, cy), r, (dx, dy) in zip(centers, radii, drifts):
            wx = cx + dx * t + 0.012 * np.sin(t * np.pi * 1.4 + cx * 8.0)
            wy = cy + dy * t + 0.010 * np.cos(t * np.pi * 1.2 + cy * 6.0)
            ang = 0.4 * (cx + cy)
            rx = (xx - wx) * np.cos(ang) - (yy - wy) * np.sin(ang)
            ry = (xx - wx) * np.sin(ang) + (yy - wy) * np.cos(ang)
            d2 = (rx / (r * (0.96 + 0.10 * np.sin(t * 2.2)))) ** 2 + (ry / (r * 0.90)) ** 2
            mask = d2 < 1.0
            shade = np.clip(0.95 - 0.14 * d2, 0.72, 1.0)
            for ch in range(3):
                canvas[:, :, ch] = np.where(mask, col[ch] * shade, canvas[:, :, ch])

    ax.imshow(canvas, origin="lower", extent=[0, 1, 0, 1], interpolation="bilinear", aspect="equal")

    # Overlaid white winding trajectory ending at crisp white dart pointer
    t_path = np.linspace(0.0, 1.0, 80)
    px = 0.72 - 0.12 * t_path + 0.020 * np.sin(t_path * 13.0) - 0.008 * np.cos(t_path * 7.0)
    py = 0.16 + 0.41 * t_path + 0.014 * np.sin(t_path * 9.5)
    px = np.concatenate([[0.74, 0.73], px])
    py = np.concatenate([[0.18, 0.155], py])
    ax.plot(px, py, color="#FFFFFF", linewidth=1.6, solid_capstyle="round", zorder=4)

    arrow = FancyArrowPatch(
        (px[-4], py[-4]), (px[-1] - 0.055, py[-1] + 0.032),
        arrowstyle="-|>,head_length=13,head_width=7",
        facecolor="#FFFFFF",
        edgecolor="#111827",
        linewidth=0.9,
        mutation_scale=1.0,
        zorder=5,
    )
    ax.add_patch(arrow)

    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_edgecolor("#111827")
        sp.set_linewidth(0.85)

    # Outer crisp black hairline border mimicking Nature inset double frame
    outer_pad = 0.028
    fig.add_artist(Rectangle(
        ((x_in - outer_pad) / fig_w, (y_in - outer_pad) / fig_h),
        (size_in + 2 * outer_pad) / fig_w,
        (size_in + 2 * outer_pad) / fig_h,
        transform=fig.transFigure,
        fill=False,
        edgecolor="#111827",
        linewidth=0.65,
    ))

    # Colorbar below black box (clear gap before scale bar!)
    cb_x = x_in + 0.24
    cb_w = size_in * 0.39
    cb_y = y_in - 0.24
    cb_h = 0.095
    cb_ax = fig.add_axes(_rect_box(fig_w, fig_h, cb_x, cb_y, cb_w, cb_h))
    grad = np.linspace(0, 1, 256).reshape(1, -1)
    cb_ax.imshow(grad, aspect="auto", cmap=cmap, extent=[0, 1, 0, 1])
    cb_ax.set_xticks([])
    cb_ax.set_yticks([])
    for sp in cb_ax.spines.values():
        sp.set_edgecolor("#334155")
        sp.set_linewidth(0.65)

    fig.text((cb_x - 0.03) / fig_w, (cb_y + cb_h * 0.5) / fig_h, "起点", ha="right", va="center", fontsize=8.0, color="#111827")
    fig.text((cb_x + cb_w + 0.03) / fig_w, (cb_y + cb_h * 0.5) / fig_h, "终点", ha="left", va="center", fontsize=8.0, color="#111827")
    fig.text((cb_x + cb_w * 0.5) / fig_w, (cb_y - 0.145) / fig_h, "扫描时间", ha="center", va="center", fontsize=8.2, color="#111827")

    # Crisp black scale bar ("0.5 m") with clear horizontal separation from "终点"
    sb_x0 = x_in + size_in * 0.72
    sb_w = size_in * 0.28
    sb_y = cb_y + cb_h * 0.5
    fig.add_artist(plt.Line2D(
        [sb_x0 / fig_w, (sb_x0 + sb_w) / fig_w],
        [sb_y / fig_h, sb_y / fig_h],
        transform=fig.transFigure, color="#000000", linewidth=2.6,
    ))
    fig.text((sb_x0 + sb_w * 0.5) / fig_w, (cb_y - 0.145) / fig_h, "0.5 m", ha="center", va="center", fontsize=8.2, color="#111827")


def _draw_module_panel(
    fig: plt.Figure,
    fig_w: float,
    fig_h: float,
    x_in: float,
    y_in: float,
    size_in: float,
    title: str,
    freq: float,
    phase: tuple[float, float],
    scale_factor: float,
    n_branches: int,
    theme: dict,
    rng: np.random.Generator,
) -> None:
    """Middle panels: small square hexagonal mode inset above + square sweep-branch trajectory panel."""
    # 1. Small square hexagonal periodic mode inset (top-left flush with box edge)
    inset_sz = size_in * 0.32
    inset_y = y_in + size_in + 0.055
    iax = fig.add_axes(_sq_box(fig_w, fig_h, x_in, inset_y, inset_sz))
    res = 80
    gx = np.linspace(0.0, 1.0, res)
    gy = np.linspace(0.0, 1.0, res)
    xx, yy = np.meshgrid(gx, gy)
    field = _hex_field(xx, yy, freq=freq, angle_deg=24.0, phase=phase)
    iax.imshow(field, origin="lower", cmap=theme["inset_cmap"], vmin=0.0, vmax=0.95, aspect="equal", interpolation="bilinear")
    iax.set_xticks([])
    iax.set_yticks([])
    for sp in iax.spines.values():
        sp.set_edgecolor("#475569")
        sp.set_linewidth(0.6)

    fig.text(
        (x_in + inset_sz + (size_in - inset_sz) * 0.48) / fig_w,
        (inset_y + inset_sz * 0.48) / fig_h,
        title,
        ha="center",
        va="center",
        fontsize=9.6,
        color="#111827",
    )

    # 2. Main square trajectory panel
    ax = fig.add_axes(_sq_box(fig_w, fig_h, x_in, y_in, size_in))
    s = np.linspace(0.0, 1.0, 120)
    # Tighter gentle diagonal backbone matching original Nature silhouette
    bx = 0.11 + 0.67 * s + 0.012 * np.sin(s * 7.2) - 0.008 * np.sin(s * 14.0)
    by = 0.09 + 0.67 * s - 0.014 * np.sin(s * 6.0) + 0.008 * np.cos(s * 11.5)
    ax.plot(bx, by, color="#1F2937", linewidth=0.82, zorder=2)

    idxs = np.linspace(5, len(s) - 6, n_branches).astype(int)
    for k, i0 in enumerate(idxs):
        side = 1 if (k % 2 == 0) else -1
        if rng.random() < 0.20:
            side = -side

        ox, oy = bx[i0], by[i0]
        tx = bx[min(len(s) - 1, i0 + 2)] - bx[max(0, i0 - 2)]
        ty = by[min(len(s) - 1, i0 + 2)] - by[max(0, i0 - 2)]
        tn = max(1e-6, np.hypot(tx, ty))
        tx, ty = tx / tn, ty / tn
        nx, ny = -ty * side, tx * side

        # Forward-sweeping lateral branches hugging the diagonal backbone
        branch_len = scale_factor * rng.uniform(0.032, 0.130) * (0.68 + 0.52 * (i0 / len(s)))
        fwd_mix = rng.uniform(0.75, 1.55)
        n_seg = 12
        ts = np.linspace(0.0, 1.0, n_seg)
        curve_bend = rng.uniform(-0.032, 0.032) * scale_factor
        xs_b = ox + branch_len * (ts * (nx * 0.62 + tx * fwd_mix)) + curve_bend * np.sin(ts * np.pi)
        ys_b = oy + branch_len * (ts * (ny * 0.62 + ty * fwd_mix)) - curve_bend * 0.5 * np.sin(ts * np.pi)

        xs_b = np.clip(xs_b, 0.03, 0.97)
        ys_b = np.clip(ys_b, 0.03, 0.97)
        col = theme["traj_orange"] if side > 0 else theme["traj_blue"]
        ax.plot(xs_b, ys_b, color=col, linewidth=0.92, alpha=0.92, zorder=3)
        ax.scatter([xs_b[-1]], [ys_b[-1]], s=7.0, color=col, edgecolors="none", zorder=4)

    # Extra sweeping arcs in Module 3 matching original silhouette
    if scale_factor > 1.3:
        extra_specs = [
            (0.58, 0.55, 0.72, 0.85, 1),
            (0.66, 0.65, 0.79, 0.95, 1),
            (0.72, 0.70, 0.83, 0.94, 1),
            (0.74, 0.72, 0.95, 0.72, -1),
            (0.70, 0.68, 0.93, 0.64, -1),
            (0.49, 0.44, 0.74, 0.43, -1),
            (0.36, 0.29, 0.64, 0.25, -1),
        ]
        for x_s, y_s, x_e, y_e, side in extra_specs:
            ts = np.linspace(0, 1, 14)
            wob = 0.022 * np.sin(ts * np.pi * 1.25) * side
            ex = np.clip(x_s + (x_e - x_s) * ts + wob, 0.03, 0.97)
            ey = np.clip(y_s + (y_e - y_s) * ts - wob * 0.45, 0.03, 0.97)
            col = theme["traj_orange"] if side > 0 else theme["traj_blue"]
            ax.plot(ex, ey, color=col, linewidth=0.95, alpha=0.94, zorder=3)
            ax.scatter([ex[-1]], [ey[-1]], s=7.6, color=col, edgecolors="none", zorder=4)

    ax.scatter([bx[0]], [by[0]], s=34, color=theme["origin_red"], edgecolors="none", zorder=6)

    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_edgecolor("#334155")
        sp.set_linewidth(0.72)


def _draw_corr_heatmap(
    fig: plt.Figure,
    fig_w: float,
    fig_h: float,
    x_in: float,
    y_in: float,
    size_in: float,
    xlabel: str,
    ylabel: str,
    tightness: float,
    theme: dict,
    rng: np.random.Generator,
) -> None:
    """Panel b stacked square dark bimodal correlation heatmaps with white crosshairs and vertical colorbar."""
    ax = fig.add_axes(_sq_box(fig_w, fig_h, x_in, y_in, size_in))
    n = 44
    u = np.linspace(-70.0, 70.0, n)
    xx, yy = np.meshgrid(u, u)

    c_pos = 26.0 if tightness > 1.0 else 22.0
    sig_par = 19.0 / tightness
    sig_perp = 12.5 / tightness

    xr = (xx + yy) / np.sqrt(2.0)
    yr = (yy - xx) / np.sqrt(2.0)

    g1 = np.exp(-0.5 * ((xr - np.sqrt(2) * c_pos) / sig_par) ** 2 - 0.5 * (yr / sig_perp) ** 2)
    g2 = 1.08 * np.exp(-0.5 * ((xr + np.sqrt(2) * c_pos) / sig_par) ** 2 - 0.5 * (yr / sig_perp) ** 2)
    halo = 0.14 * np.exp(-0.5 * (xx / 36.0) ** 2 - 0.5 * (yy / 36.0) ** 2)
    base = g1 + g2 + halo
    noisy = np.clip(base + rng.normal(0.0, 0.055 * np.sqrt(np.clip(base, 0.02, 1.5)), size=base.shape), 0.0, None)
    noisy /= np.max(noisy)

    ax.imshow(
        noisy,
        origin="lower",
        extent=[-70, 70, -70, 70],
        cmap=theme["corr_cmap"],
        vmin=0.0,
        vmax=0.98,
        interpolation="nearest",
        aspect="equal",
    )

    ax.axhline(0, color="#FFFFFF", linewidth=0.70, alpha=0.88)
    ax.axvline(0, color="#FFFFFF", linewidth=0.70, alpha=0.88)

    ax.set_xticks([-70, 70])
    ax.set_yticks([-70, 70])
    ax.set_xticklabels(["−70°", "70°"], fontsize=7.8, color="#111827")
    ax.set_yticklabels(["−70°", "70°"], fontsize=7.8, color="#111827")
    ax.tick_params(length=0, pad=2.5)
    ax.set_xlabel(xlabel, fontsize=8.4, labelpad=-3, color="#111827")
    ax.set_ylabel(ylabel, fontsize=8.4, labelpad=-10, color="#111827")

    for sp in ax.spines.values():
        sp.set_edgecolor("#1F2937")
        sp.set_linewidth(0.75)

    # Slim vertical colorbar immediately to the right
    cb_x = x_in + size_in + 0.075
    cb_w = 0.115
    cb_y = y_in + 0.015
    cb_h = size_in - 0.030
    cax = fig.add_axes(_rect_box(fig_w, fig_h, cb_x, cb_y, cb_w, cb_h))
    grad = np.linspace(0, 1, 256).reshape(-1, 1)
    cax.imshow(grad, origin="lower", aspect="auto", cmap=theme["corr_cmap"], extent=[0, 1, 0, 1])
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_edgecolor("#1F2937")
        sp.set_linewidth(0.6)

    lbl_x = cb_x + cb_w + 0.045
    fig.text(lbl_x / fig_w, (cb_y + cb_h - 0.02) / fig_h, "峰值", ha="left", va="top", fontsize=7.4, color="#111827")
    fig.text(lbl_x / fig_w, (cb_y + 0.01) / fig_h, "0", ha="left", va="bottom", fontsize=7.4, color="#111827")
    fig.text((lbl_x + 0.075) / fig_w, (cb_y + cb_h * 0.49) / fig_h, "扫描频次", ha="center", va="center", rotation=90, fontsize=7.5, color="#111827")


def _draw_panel_c(fig: plt.Figure, fig_w: float, fig_h: float, theme: dict, rng: np.random.Generator) -> None:
    """Panel c: top overlapping sweep-length histograms + bottom linear scaling scatter."""
    px = 11.46
    pw = 1.40

    # Top: overlapping histograms
    ax_h = fig.add_axes(_rect_box(fig_w, fig_h, px, 2.26, pw, 1.15))
    bins = np.linspace(0.0, 0.6, 34)
    centers = 0.5 * (bins[:-1] + bins[1:])
    bw = bins[1] - bins[0]

    d1 = 1980.0 * np.exp(-0.5 * ((np.log(np.maximum(centers, 0.01) / 0.072)) / 0.35) ** 2)
    d2 = 1230.0 * np.exp(-0.5 * ((centers - 0.145) / 0.056) ** 2)
    d3 = 735.0 * np.exp(-0.5 * ((centers - 0.235) / 0.105) ** 2)
    d1[centers < 0.02] *= 0.2
    d2[centers < 0.04] *= 0.3
    d3[centers < 0.05] *= 0.25

    labels = ["模块 1 (0.5 m)", "模块 2 (0.8 m)", "模块 3 (1.2 m)"]
    alphas = [0.84, 0.68, 0.68]
    for data, col, lab, alp in zip([d1, d2, d3], theme["hist_colors"], labels, alphas):
        ax_h.bar(centers, data, width=bw * 1.02, color=col, alpha=alp, edgecolor="none", label=lab, align="center")

    ax_h.set_xlim(0.0, 0.6)
    ax_h.set_ylim(0, 2180)
    ax_h.set_xticks([0.0, 0.6])
    ax_h.set_xticklabels(["0", "0.6"], fontsize=7.9, color="#111827")
    ax_h.set_yticks([0, 2000])
    ax_h.set_yticklabels(["0", "2,000"], fontsize=7.9, color="#111827")
    ax_h.tick_params(direction="in", length=3.0, width=0.72, pad=2.5)
    ax_h.set_xlabel("扫描长度 (m)", fontsize=8.3, labelpad=-3, color="#111827")
    ax_h.set_ylabel("扫描频次", fontsize=8.3, labelpad=-10, color="#111827")
    ax_h.spines["top"].set_visible(False)
    ax_h.spines["right"].set_visible(False)
    ax_h.spines["left"].set_linewidth(0.72)
    ax_h.spines["bottom"].set_linewidth(0.72)
    ax_h.legend(
        frameon=False,
        loc="upper right",
        fontsize=7.3,
        handlelength=0.95,
        handleheight=0.95,
        handletextpad=0.45,
        labelspacing=0.26,
        bbox_to_anchor=(1.04, 1.06),
    )

    # Bottom: linear scaling scatter plot
    ax_s = fig.add_axes(_rect_box(fig_w, fig_h, px, 0.62, pw, 1.12))
    xs = np.array([
        0.46, 0.50, 0.54, 0.56, 0.59, 0.62, 0.64, 0.68, 0.72, 0.78,
        0.82, 0.85, 0.89, 0.96, 1.08, 1.15, 1.22, 1.28, 1.32, 1.44, 1.56,
    ])
    slope = 0.214
    ys = slope * xs + rng.normal(0.0, 0.022, size=len(xs))
    ys = np.clip(ys, 0.04, 0.39)

    ax_s.plot([0.0, 1.70], [0.0, slope * 1.70], color="#111827", linewidth=0.92, zorder=2)
    scols = [theme["scatter_colors"][i % len(theme["scatter_colors"])] for i in range(len(xs))]
    ax_s.scatter(xs, ys, s=11.0, c=scols, edgecolors="none", zorder=3, alpha=0.92)

    ax_s.set_xlim(0.0, 1.75)
    ax_s.set_ylim(0.0, 0.42)
    ax_s.set_xticks([0.0, 1.7])
    ax_s.set_xticklabels(["0", "1.7"], fontsize=7.9, color="#111827")
    ax_s.set_yticks([0.0, 0.4])
    ax_s.set_yticklabels(["0", "0.4"], fontsize=7.9, color="#111827")
    ax_s.tick_params(direction="in", length=3.0, width=0.72, pad=2.5)
    ax_s.set_xlabel("模块间距 (m)", fontsize=8.3, labelpad=-3, color="#111827")
    ax_s.set_ylabel("扫描长度 (m)", fontsize=8.3, labelpad=-10, color="#111827")
    ax_s.spines["top"].set_visible(False)
    ax_s.spines["right"].set_visible(False)
    ax_s.spines["left"].set_linewidth(0.72)
    ax_s.spines["bottom"].set_linewidth(0.72)


def build_figure() -> plt.Figure:
    theme = _resolve_theme()
    rng = np.random.default_rng(2026074)

    # Exact canvas dimensions in inches matching 2315 x 715 (ar = 3.238)
    fig_w, fig_h = 12.95, 4.00
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Left panel a + 3 module square panels (2.04 in each, perfectly square!)
    sq_sz = 2.04
    sq_y = 0.72
    _draw_sweep_map_panel(fig, fig_w, fig_h, x_in=0.35, y_in=sq_y, size_in=sq_sz, theme=theme)

    mod_specs = [
        (2.49, "模块 1", 22.0, (0.12, 0.10), 0.70, 22),
        (4.62, "模块 2", 14.2, (0.28, 0.35), 1.05, 25),
        (6.75, "模块 3", 9.6, (0.18, 0.22), 1.48, 26),
    ]
    for x_in, title, freq, phase, scale, nbr in mod_specs:
        _draw_module_panel(fig, fig_w, fig_h, x_in=x_in, y_in=sq_y, size_in=sq_sz, title=title, freq=freq, phase=phase, scale_factor=scale, n_branches=nbr, theme=theme, rng=rng)

    # Panel b stacked strictly square correlation heatmaps (generous gap before panel c)
    hm_sz = 1.15
    hm_x = 9.26
    _draw_corr_heatmap(fig, fig_w, fig_h, x_in=hm_x, y_in=2.24, size_in=hm_sz, xlabel="模块 1", ylabel="模块 2", tightness=0.95, theme=theme, rng=rng)
    _draw_corr_heatmap(fig, fig_w, fig_h, x_in=hm_x, y_in=0.62, size_in=hm_sz, xlabel="模块 2", ylabel="模块 3", tightness=1.22, theme=theme, rng=rng)

    # Panel c right stacked histogram + scatter
    _draw_panel_c(fig, fig_w, fig_h, theme, rng)

    # Crisp bold panel letters (a, b, c) spanning full height so tight bbox preserves 3.24:1 aspect ratio
    fig.text(0.28 / fig_w, 3.68 / fig_h, "a", fontsize=14.0, fontweight="bold", color="#000000", va="top", ha="left")
    fig.text(9.05 / fig_w, 3.74 / fig_h, "b", fontsize=14.0, fontweight="bold", color="#000000", va="top", ha="left")
    fig.text(11.12 / fig_w, 3.74 / fig_h, "c", fontsize=14.0, fontweight="bold", color="#000000", va="top", ha="left")

    # Invisible corner anchors to lock tight bbox aspect ratio to exact 3.238:1
    fig.add_artist(Rectangle((0.0, 0.0), 1.0, 1.0, transform=fig.transFigure, fill=False, edgecolor="#FFFFFF", linewidth=0.2))

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00074.png")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.05)
    plt.close(fig)


if __name__ == "__main__":
    main()
