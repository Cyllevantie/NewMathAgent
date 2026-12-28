import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle, Wedge
from matplotlib.ticker import NullFormatter
import numpy as np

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
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def _tint(hex_color, factor=0.55):
    rgb = _hex_to_rgb(hex_color)
    out = rgb + (1.0 - rgb) * factor
    return tuple(np.clip(out, 0.0, 1.0))


def _shade(hex_color, factor=0.72):
    rgb = _hex_to_rgb(hex_color)
    return tuple(np.clip(rgb * factor, 0.0, 1.0))


def _resolve_colors():
    """Return color dict; switch cleanly under NMA_FIG_PALETTE / CUSTOM / CMAP."""
    use_recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_recolor:
        pal = get_palette("auto")
        while len(pal) < 8:
            pal = list(pal) + list(pal)
        if cmap_name:
            cm = plt.get_cmap(cmap_name)
            tile_dark = cm(0.28)
            tile_light = cm(0.62)
        else:
            tile_dark = pal[1]
            tile_light = _tint(pal[1], 0.48)
        return {
            "tile_dark": tile_dark,
            "tile_light": tile_light,
            "data_edge": pal[2],
            "data_fill": _tint(pal[2], 0.55),
            "meas_edge": _shade(pal[1], 0.72),
            "meas_fill": _tint(pal[1], 0.52),
            "leak_edge": pal[3],
            "leak_fill": _tint(pal[3], 0.55),
            "gray_edge": "#BFC3C8",
            "gray_fill": "#E0E2E6",
            "c_1q": pal[0],
            "c_cz": pal[7] if len(pal) > 7 else "#1A1A1A",
            "c_idle": pal[2],
            "c_meas": pal[4],
            "c_det": pal[5],
            "d3": pal[0],
            "d3_ind": _tint(pal[0], 0.42),
            "d5": pal[5],
            "d5_ind": _tint(pal[5], 0.45),
            "d7": pal[1],
            "best_q": pal[3],
            "ref_d3": "#7C7E82",
            "ref_d5": "#111111",
            "fit_d": pal[4],
            "sim_line": "#9FA4A8",
        }
    elif cmap_name:
        cm = plt.get_cmap(cmap_name)
        return {
            "tile_dark": cm(0.22),
            "tile_light": cm(0.55),
            "data_edge": cm(0.85),
            "data_fill": cm(0.95),
            "meas_edge": cm(0.12),
            "meas_fill": cm(0.68),
            "leak_edge": cm(0.72),
            "leak_fill": cm(0.88),
            "gray_edge": "#C8CCD2",
            "gray_fill": "#E1E3E8",
            "c_1q": cm(0.18),
            "c_cz": cm(0.05),
            "c_idle": cm(0.82),
            "c_meas": cm(0.45),
            "c_det": cm(0.62),
            "d3": cm(0.15),
            "d3_ind": cm(0.28),
            "d5": cm(0.62),
            "d5_ind": cm(0.72),
            "d7": cm(0.35),
            "best_q": cm(0.82),
            "ref_d3": "#7C7E82",
            "ref_d5": "#111111",
            "fit_d": cm(0.42),
            "sim_line": "#9FA4A8",
        }

    # Exact Nature reference palette
    return {
        "tile_dark": "#5F98F2",
        "tile_light": "#A7C8F9",
        "data_edge": "#F6A800",
        "data_fill": "#FBE08C",
        "meas_edge": "#1A5BBC",
        "meas_fill": "#A5C7F8",
        "leak_edge": "#53B96A",
        "leak_fill": "#A9DFB4",
        "gray_edge": "#CBCCD4",
        "gray_fill": "#E1E2E7",
        "c_1q": "#E73C2E",
        "c_cz": "#111111",
        "c_idle": "#F4A618",
        "c_meas": "#186EE6",
        "c_det": "#1EC1DE",
        "d3": "#E73C2E",
        "d3_ind": "#EB948C",
        "d5": "#1EC1DE",
        "d5_ind": "#8ADCF0",
        "d7": "#186EE6",
        "best_q": "#2FA54F",
        "ref_d3": "#76787B",
        "ref_d5": "#0F1012",
        "fit_d": "#5993E0",
        "sim_line": "#A8ACAC",
    }


def _draw_xmon(ax, x, y, edge_col, fill_col, size=0.175, zorder=4):
    """Draw a stylized rounded-cross superconducting qubit node."""
    # Four diagonal cross arms (rotated 45 deg)
    arm_w = size * 0.34
    arm_l = size * 1.44
    for angle in (45, 135):
        rad = np.deg2rad(angle)
        ca, sa = np.cos(rad), np.sin(rad)
        dx = np.array([-arm_l, arm_l, arm_l, -arm_l])
        dy = np.array([-arm_w, -arm_w, arm_w, arm_w])
        px = x + dx * ca - dy * sa
        py = y + dx * sa + dy * ca
        ax.add_patch(Polygon(np.column_stack([px, py]), closed=True,
                             facecolor=edge_col, edgecolor="none", zorder=zorder))
    # Central rounded body
    box = FancyBboxPatch(
        (x - size, y - size), 2 * size, 2 * size,
        boxstyle=f"round,pad=0.0,rounding_size={size * 0.62}",
        facecolor=fill_col, edgecolor=edge_col, linewidth=0.95, zorder=zorder + 0.1
    )
    ax.add_patch(box)


def _draw_panel_a(fig, colors):
    ax = fig.add_axes([0.008, 0.388, 0.232, 0.592])
    ax.set_aspect("equal")
    ax.set_xlim(-1.12, 7.12)
    ax.set_ylim(-1.12, 7.12)
    ax.axis("off")

    # Outer thin frame around chip
    frame = Rectangle((-1.06, -1.06), 8.12, 8.12,
                      facecolor="#FFFFFF", edgecolor="#C4C7CB", linewidth=0.90, zorder=0)
    ax.add_patch(frame)

    # Interior 6x6 stabilizer tiles (checkerboard)
    for r in range(6):
        for c in range(6):
            is_light = ((r + c) % 2 == 1)
            col = colors["tile_light"] if is_light else colors["tile_dark"]
            tile = FancyBboxPatch(
                (c, r), 1.0, 1.0,
                boxstyle="round,pad=0.0,rounding_size=0.03",
                facecolor=col, edgecolor="none", zorder=1
            )
            ax.add_patch(tile)

    # Boundary 2-body domes (semicircles)
    dome_r = 0.55
    for cx in (0.5, 2.5, 4.5):
        ax.add_patch(Wedge((cx, 6.0), dome_r, 0, 180,
                           facecolor=colors["tile_dark"], edgecolor="none", zorder=1))
    for cx in (1.5, 3.5, 5.5):
        ax.add_patch(Wedge((cx, 0.0), dome_r, 180, 360,
                           facecolor=colors["tile_dark"], edgecolor="none", zorder=1))
    for cy in (0.5, 2.5, 4.5):
        ax.add_patch(Wedge((0.0, cy), dome_r, 90, 270,
                           facecolor=colors["tile_light"], edgecolor="none", zorder=1))
    for cy in (1.5, 3.5, 5.5):
        ax.add_patch(Wedge((6.0, cy), dome_r, -90, 90,
                           facecolor=colors["tile_light"], edgecolor="none", zorder=1))

    # Interior 6x6 measure qubits
    q_size = 0.172
    for r in range(6):
        for c in range(6):
            _draw_xmon(ax, c + 0.5, r + 0.5, colors["meas_edge"], colors["meas_fill"], size=q_size, zorder=4)

    # Boundary measure qubits (12 total)
    for cx in (0.5, 2.5, 4.5):
        _draw_xmon(ax, cx, 6.5, colors["meas_edge"], colors["meas_fill"], size=q_size, zorder=4)
    for cx in (1.5, 3.5, 5.5):
        _draw_xmon(ax, cx, -0.5, colors["meas_edge"], colors["meas_fill"], size=q_size, zorder=4)
    for cy in (0.5, 2.5, 4.5):
        _draw_xmon(ax, -0.5, cy, colors["meas_edge"], colors["meas_fill"], size=q_size, zorder=4)
    for cy in (1.5, 3.5, 5.5):
        _draw_xmon(ax, 6.5, cy, colors["meas_edge"], colors["meas_fill"], size=q_size, zorder=4)

    # Top unused gray qubits (4 total)
    for cx in (-0.5, 1.5, 3.5, 5.5):
        _draw_xmon(ax, cx, 6.5, colors["gray_edge"], colors["gray_fill"], size=q_size * 0.94, zorder=4)

    # Bottom leakage removal qubits (4 total)
    for cx in (0.5, 2.5, 4.5, 6.5):
        _draw_xmon(ax, cx, -0.5, colors["leak_edge"], colors["leak_fill"], size=q_size * 0.94, zorder=4)

    # 7x7 Data qubits (49 total)
    for r in range(7):
        for c in range(7):
            _draw_xmon(ax, c, r, colors["data_edge"], colors["data_fill"], size=q_size, zorder=5)

    # Clean Chinese callout annotations to the right of panel a
    ann_kw = dict(fontsize=7.1, va="center", ha="left", color="#1A1A1A",
                  arrowprops=dict(arrowstyle="-", color="#1A1A1A", lw=0.70, shrinkA=1.5, shrinkB=2.0))
    ax.annotate("数据比特", xy=(6.16, 4.00), xytext=(7.52, 3.58), annotation_clip=False, **ann_kw)
    ax.annotate("测量比特", xy=(6.66, 1.50), xytext=(7.52, 1.50), annotation_clip=False, **ann_kw)
    ax.annotate("泄漏消除\n比特", xy=(6.66, -0.50), xytext=(7.52, -0.45), annotation_clip=False, **ann_kw)


def _draw_panel_b(fig, colors):
    ax = fig.add_axes([0.062, 0.118, 0.224, 0.194])
    rng = np.random.default_rng(2025)

    def make_cdf(samples):
        s = np.sort(samples)
        y = np.linspace(0.0, 1.0, len(s))
        return s, y

    s_1q = 10 ** rng.normal(-3.33, 0.19, 49)
    s_1q = np.clip(s_1q, 2.1e-4, 2.4e-3)
    s_cz = 10 ** rng.normal(-2.46, 0.20, 96)
    s_cz = np.clip(s_cz, 8.5e-4, 1.2e-2)
    s_idle = 10 ** rng.normal(-2.16, 0.16, 49)
    s_idle = np.clip(s_idle, 1.3e-3, 1.4e-2)
    s_meas = 10 ** rng.normal(-2.15, 0.13, 48)
    s_meas = np.clip(s_meas, 3.4e-3, 1.3e-2)
    s_det = rng.normal(0.084, 0.008, 48)
    s_det = np.clip(s_det, 0.068, 0.105)

    curves = [
        ("单比特", s_1q, colors["c_1q"], 0.45, 5.4e-4),
        ("CZ门", s_cz, colors["c_cz"], 0.55, 3.9e-3),
        ("空闲", s_idle, colors["c_idle"], 0.58, 7.6e-3),
        ("测量", s_meas, colors["c_meas"], 0.50, 7.8e-3),
        ("探测", s_det, colors["c_det"], 0.55, 8.4e-2),
    ]

    for label, vals, col, v_alpha, mu in curves:
        ax.axvline(mu, color=col, lw=1.05, alpha=v_alpha, zorder=1)
        x, y = make_cdf(vals)
        ax.step(x, y, where="post", color=col, lw=1.25, label=label, zorder=3)

    ax.text(6.4e-4, 0.08, "均值", rotation=90, fontsize=6.6, color="#1A1A1A",
            va="bottom", ha="left")

    ax.set_xscale("log")
    ax.set_xlim(1e-4, 1.4e-1)
    ax.set_ylim(0.0, 1.03)
    ax.set_xticks([1e-4, 1e-3, 1e-2, 1e-1])
    ax.set_yticks([0.0, 0.5, 1.0])
    ax.set_yticklabels(["0", "0.5", "1.0"], fontsize=7.5)
    ax.tick_params(axis="x", labelsize=7.5, length=3.0, width=0.75)
    ax.tick_params(axis="x", which="minor", length=1.6, width=0.55)
    ax.tick_params(axis="y", labelsize=7.5, length=3.0, width=0.75)
    ax.set_xlabel("错误概率", fontsize=8.2, labelpad=3.0)
    ax.set_ylabel("累积分布", fontsize=8.2, labelpad=2.5)

    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_linewidth(0.75)
        ax.spines[sp].set_color("#222222")

    leg = ax.legend(loc="center left", bbox_to_anchor=(0.60, 0.42),
                    frameon=False, fontsize=6.5, handlelength=0.95,
                    handletextpad=0.35, labelspacing=0.22, borderaxespad=0.15)
    for t in leg.get_texts():
        t.set_color("#1A1A1A")


def _pl_curve(t, eps):
    return 0.5 * (1.0 - (1.0 - 2.0 * eps) ** t)


def _draw_panel_c_and_d(fig, colors):
    rng = np.random.default_rng(7049)

    ax_c = fig.add_axes([0.352, 0.126, 0.432, 0.832])
    ax_d = fig.add_axes([0.844, 0.126, 0.145, 0.832])
    ax_in = fig.add_axes([0.880, 0.650, 0.107, 0.285])

    # Exact error rates matching Willow Nature Fig. 1
    eps3_mean = 0.00626
    eps5_mean = 0.00291
    eps7_mean = 0.00143
    eps_best_q = 0.00352

    # Individual subgrid error rates (9 for d=3, 4 for d=5)
    eps3_inds = np.array([0.00485, 0.00515, 0.00545, 0.00575, 0.00605, 0.00635, 0.00675, 0.00745, 0.00910])
    eps5_inds = np.array([0.00256, 0.00274, 0.00308, 0.00334])

    t_cycles = np.arange(10, 251, 20)
    t_smooth = np.linspace(0, 255, 300)

    # Prior reference (ref. 17) curves: d=3 and d=5 up to t=25
    t_ref = np.array([4, 7, 10, 13, 16, 19, 22, 25])
    pl_ref3 = np.array([0.062, 0.115, 0.168, 0.222, 0.270, 0.316, 0.358, 0.394])
    pl_ref5 = np.array([0.056, 0.104, 0.150, 0.196, 0.246, 0.294, 0.340, 0.384])

    # Panel c: individual hollow points
    for e_i in eps3_inds:
        noise = rng.normal(0.0, 0.0035, size=len(t_cycles))
        y_i = np.clip(_pl_curve(t_cycles, e_i) + noise, 0.01, 0.497)
        ax_c.plot(t_cycles, y_i, marker="v", linestyle="none", ms=4.5,
                  markerfacecolor="none", markeredgecolor=colors["d3_ind"],
                  markeredgewidth=0.9, zorder=2)

    for e_i in eps5_inds:
        noise = rng.normal(0.0, 0.0030, size=len(t_cycles))
        y_i = np.clip(_pl_curve(t_cycles, e_i) + noise, 0.01, 0.490)
        ax_c.plot(t_cycles, y_i, marker="p", linestyle="none", ms=4.8,
                  markerfacecolor="none", markeredgecolor=colors["d5_ind"],
                  markeredgewidth=0.9, zorder=2)

    # Smooth fit lines
    ax_c.plot(t_smooth, _pl_curve(t_smooth, eps3_mean), color=colors["d3"], lw=1.6, zorder=4)
    ax_c.plot(t_smooth, _pl_curve(t_smooth, eps5_mean), color=colors["d5"], lw=1.6, zorder=4)
    ax_c.plot(t_smooth, _pl_curve(t_smooth, eps7_mean), color=colors["d7"], lw=1.6, zorder=4)
    ax_c.plot(t_smooth, _pl_curve(t_smooth, eps_best_q), color=colors["best_q"],
              lw=1.45, linestyle=(0, (5, 2.5, 1.2, 2.5)), zorder=3)

    # Mean markers with tiny realistic scatter
    y3_m = _pl_curve(t_cycles, eps3_mean) + rng.normal(0.0, 0.005, size=len(t_cycles))
    y5_m = _pl_curve(t_cycles, eps5_mean) + rng.normal(0.0, 0.004, size=len(t_cycles))
    y7_m = _pl_curve(t_cycles, eps7_mean) + rng.normal(0.0, 0.005, size=len(t_cycles))
    y7_m[-1] = 0.236  # match slight dip at t=250 in reference

    ax_c.plot(t_cycles, y3_m, marker="v", linestyle="none", ms=5.2,
              color=colors["d3"], zorder=5)
    ax_c.plot(t_cycles, y5_m, marker="p", linestyle="none", ms=5.6,
              color=colors["d5"], zorder=5)
    ax_c.plot(t_cycles, y7_m, marker=(7, 0, 0), linestyle="none", ms=5.8,
              color=colors["d7"], zorder=6)

    # Prior ref. 17 curves
    ax_c.plot(t_ref, pl_ref3, color=colors["ref_d3"], lw=1.35, zorder=4)
    ax_c.plot(t_ref, pl_ref3, marker="v", linestyle="none", ms=4.8,
              color=colors["ref_d3"], zorder=5)
    ax_c.plot(t_ref, pl_ref5, color=colors["ref_d5"], lw=1.35, zorder=5)
    ax_c.plot(t_ref, pl_ref5, marker="p", linestyle="none", ms=5.2,
              color=colors["ref_d5"], zorder=6)

    ax_c.set_xlim(-6, 258)
    ax_c.set_ylim(0.0, 0.506)
    ax_c.set_xticks([0, 50, 100, 150, 200, 250])
    ax_c.set_yticks([0.0, 0.1, 0.2, 0.3, 0.4, 0.5])
    ax_c.set_yticklabels(["0", "0.1", "0.2", "0.3", "0.4", "0.5"], fontsize=8.0)
    ax_c.tick_params(axis="x", labelsize=8.0, length=3.5, width=0.8)
    ax_c.tick_params(axis="y", labelsize=8.0, length=3.5, width=0.8)
    ax_c.set_xlabel("量子纠错周期，$t$", fontsize=9.0, labelpad=3.5)
    ax_c.set_ylabel("逻辑错误概率，$p_{\\mathrm{L}}$", fontsize=9.0, labelpad=3.0)
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.8)
    ax_c.spines["bottom"].set_linewidth(0.8)

    # Legend in open bottom-right region of panel c
    leg_handles = [
        Line2D([0], [0], marker="v", color="none", mfc=colors["ref_d3"], mec=colors["ref_d3"], ms=5.2, label="$d=3$ (文献17)"),
        Line2D([0], [0], marker="v", color="none", mfc=colors["d3"], mec=colors["d3"], ms=5.4, label="$d=3$ (均值)"),
        Line2D([0], [0], marker="v", color="none", mfc="none", mec=colors["d3_ind"], mew=1.0, ms=5.2, label="$d=3$ (个体)"),
        Line2D([0], [0], color=colors["best_q"], lw=1.5, ls=(0, (5, 2.5, 1.2, 2.5)), label="最佳物理比特"),
        Line2D([0], [0], marker="p", color="none", mfc=colors["ref_d5"], mec=colors["ref_d5"], ms=5.6, label="$d=5$ (文献17)"),
        Line2D([0], [0], marker="p", color="none", mfc=colors["d5"], mec=colors["d5"], ms=5.8, label="$d=5$ (均值)"),
        Line2D([0], [0], marker="p", color="none", mfc="none", mec=colors["d5_ind"], mew=1.0, ms=5.6, label="$d=5$ (个体)"),
        Line2D([0], [0], marker=(7, 0, 0), color="none", mfc=colors["d7"], mec=colors["d7"], ms=6.0, label="$d=7$"),
    ]
    ax_c.legend(handles=leg_handles, ncol=2, loc="lower right",
                bbox_to_anchor=(0.985, 0.012), frameon=False,
                fontsize=7.3, handletextpad=0.35, columnspacing=0.80,
                labelspacing=0.34, borderaxespad=0.2)

    # ---- Panel d: Exponential error suppression ----
    d_vals = np.array([3, 5, 7])
    eps_means = np.array([eps3_mean, eps5_mean, eps7_mean])

    # Individual points in panel d
    ax_d.plot(np.full_like(eps3_inds, 3.0), eps3_inds, marker="v", linestyle="none",
              ms=5.0, markerfacecolor="none", markeredgecolor=colors["d3_ind"],
              markeredgewidth=0.95, zorder=2)
    ax_d.plot(np.full_like(eps5_inds, 5.0), eps5_inds, marker="p", linestyle="none",
              ms=5.3, markerfacecolor="none", markeredgecolor=colors["d5_ind"],
              markeredgewidth=0.95, zorder=2)

    # Fit line: eps_d = C * Lambda^(-(d+1)/2)
    d_fit = np.linspace(3.0, 7.6, 50)
    lam = 2.14
    c_fit = eps3_mean * (lam ** 2.0)
    ax_d.plot(d_fit, c_fit * (lam ** (-(d_fit + 1.0) / 2.0)),
              color=colors["fit_d"], lw=1.65, zorder=3)

    # Mean markers
    ax_d.plot([3], [eps3_mean], marker="v", linestyle="none", ms=5.8, color=colors["d3"], zorder=5)
    ax_d.plot([5], [eps5_mean], marker="p", linestyle="none", ms=6.2, color=colors["d5"], zorder=5)
    ax_d.plot([7], [eps7_mean], marker=(7, 0, 0), linestyle="none", ms=6.4, color=colors["d7"], zorder=5)

    ax_d.set_yscale("log")
    ax_d.set_xlim(2.0, 8.0)
    ax_d.set_ylim(1.0e-3, 4.0e-2)
    ax_d.set_xticks([3, 5, 7])
    ax_d.set_yticks([1e-3, 1e-2])
    ax_d.set_yticklabels(["$10^{-3}$", "$10^{-2}$"], fontsize=8.0)
    ax_d.yaxis.set_minor_formatter(NullFormatter())
    ax_d.tick_params(axis="x", labelsize=8.0, length=3.5, width=0.8)
    ax_d.tick_params(axis="y", which="major", labelsize=8.0, length=4.0, width=0.8)
    ax_d.tick_params(axis="y", which="minor", length=2.0, width=0.6)
    ax_d.set_xlabel("表面码码距，$d$", fontsize=8.8, labelpad=3.5)
    ax_d.set_ylabel("单周期逻辑错误率，$\\varepsilon_d$", fontsize=8.8, labelpad=2.5)
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_linewidth(0.8)
    ax_d.spines["bottom"].set_linewidth(0.8)

    # Ratio annotations in open bottom-left of panel d
    ax_d.text(0.05, 0.22, "$\\frac{\\varepsilon_3}{\\varepsilon_5} = 2.15 \\pm 0.02$",
              transform=ax_d.transAxes, fontsize=8.1, color="#1A1A1A", va="center")
    ax_d.text(0.05, 0.13, "$\\frac{\\varepsilon_5}{\\varepsilon_7} = 2.12 \\pm 0.04$",
              transform=ax_d.transAxes, fontsize=8.1, color="#1A1A1A", va="center")
    ax_d.plot([0.05, 0.145], [0.052, 0.052], transform=ax_d.transAxes,
              color=colors["fit_d"], lw=1.65, clip_on=False)
    ax_d.text(0.175, 0.052, "$\\Lambda = 2.14 \\pm 0.02$",
              transform=ax_d.transAxes, fontsize=8.0, color="#1A1A1A", va="center")

    # ---- Panel d inset: Extrapolation to d=11 ----
    d_sim = np.array([3, 5, 7, 9, 11])
    eps_sim = np.array([5.35e-3, 2.30e-3, 1.05e-3, 4.75e-4, 2.15e-4])
    d_sim_line = np.linspace(2.2, 12.2, 60)
    ax_in.plot(d_sim_line, 5.35e-3 * (2.23 ** (-(d_sim_line - 3.0) / 2.0)),
               color=colors["sim_line"], lw=1.35, zorder=2)
    ax_in.plot(d_sim, eps_sim, marker="o", linestyle="none", ms=4.8,
               markerfacecolor="#FFFFFF", markeredgecolor="#1A1A1A",
               markeredgewidth=0.95, zorder=3)
    ax_in.plot([3], [eps3_mean], marker="v", linestyle="none", ms=4.6, color=colors["d3"], zorder=5)
    ax_in.plot([5], [eps5_mean], marker="p", linestyle="none", ms=4.8, color=colors["d5"], zorder=5)
    ax_in.plot([7], [eps7_mean], marker=(7, 0, 0), linestyle="none", ms=5.0, color=colors["d7"], zorder=5)

    ax_in.set_yscale("log")
    ax_in.set_xlim(2.0, 12.2)
    ax_in.set_ylim(1.0e-4, 1.6e-2)
    ax_in.set_xticks([3, 5, 7, 9, 11])
    ax_in.set_yticks([1e-4, 1e-3, 1e-2])
    ax_in.set_yticklabels(["$10^{-4}$", "$10^{-3}$", "$10^{-2}$"], fontsize=7.0)
    ax_in.yaxis.set_minor_formatter(NullFormatter())
    ax_in.tick_params(axis="x", labelsize=7.0, length=2.6, width=0.7, pad=1.8)
    ax_in.tick_params(axis="y", which="major", labelsize=7.0, length=2.8, width=0.7, pad=1.8)
    ax_in.tick_params(axis="y", which="minor", length=1.4, width=0.5)
    ax_in.spines["top"].set_visible(False)
    ax_in.spines["right"].set_visible(False)
    ax_in.spines["left"].set_linewidth(0.7)
    ax_in.spines["bottom"].set_linewidth(0.7)

    sim_handle = [
        Line2D([0], [0], color=colors["sim_line"], lw=1.35, marker="o",
               mfc="#FFFFFF", mec="#1A1A1A", mew=0.9, ms=4.6, label="仿真")
    ]
    ax_in.legend(handles=sim_handle, loc="lower left", bbox_to_anchor=(0.01, 0.02),
                 frameon=False, fontsize=7.0, handlelength=1.4, handletextpad=0.35,
                 borderaxespad=0.1)


def main():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(10.84, 4.30), facecolor="#FFFFFF")

    _draw_panel_a(fig, colors)
    _draw_panel_b(fig, colors)
    _draw_panel_c_and_d(fig, colors)

    # Nature-style bold lowercase panel labels
    label_kw = dict(fontsize=11.5, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.004, 0.992, "a", **label_kw)
    fig.text(0.004, 0.340, "b", **label_kw)
    fig.text(0.296, 0.992, "c", **label_kw)
    fig.text(0.805, 0.992, "d", **label_kw)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
