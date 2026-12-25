"""1:1 Replicated Publication Figure: d00103
Reference: Nature Fig. 1 (04640_nature_Fig1.png, 1039x1616, ar=0.643)
Topic: 热力学熵焓描述符凸包相图与组合筛选加速机制面板
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from matplotlib.gridspec import GridSpec

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

from core.figures.plot_utils import get_palette

# ---------- Typography & Publication Style ----------
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["font.size"] = 11.2


def _resolve_colors() -> dict[str, str]:
    """Use exact original Nature palette by default; switch live when NMA_FIG_PALETTE / CUSTOM is set."""
    use_dynamic = bool(
        (os.environ.get("NMA_FIG_PALETTE") or "").strip()
        or (os.environ.get("NMA_FIG_CUSTOM_COLORS") or "").strip()
    )
    if use_dynamic:
        pal = get_palette("auto")
        return {
            "yellow": pal[0],
            "blue": pal[1] if len(pal) > 1 else "#3B82F6",
            "green": pal[2] if len(pal) > 2 else "#10B981",
            "gray": "#808080",
            "ink": "#111111",
            "bg": "#FFFFFF",
        }
    return {
        "yellow": "#FFCC00",   # Exact sampled yellow fill & POCC frame
        "blue": "#558ED5",     # Exact sampled convex hull blue
        "green": "#36B336",    # Exact sampled cPOCC combination frame green
        "gray": "#808080",     # Exact sampled representative cross marker gray
        "ink": "#111111",
        "bg": "#FFFFFF",
    }


def _style_u_axes(ax: plt.Axes) -> None:
    """Apply clean Nature-style open-top U-shaped bounding spines without ticks."""
    ax.spines["top"].set_visible(False)
    ax.spines["left"].set_linewidth(1.05)
    ax.spines["right"].set_linewidth(1.05)
    ax.spines["bottom"].set_linewidth(1.05)
    for sp in ("left", "right", "bottom"):
        ax.spines[sp].set_color("#111111")
    ax.set_yticks([])
    ax.tick_params(axis="x", length=0, pad=6)
    ax.set_facecolor("#FFFFFF")


def _slope_angle_deg(ax: plt.Axes, p1: tuple[float, float], p2: tuple[float, float]) -> float:
    """Compute display-space angle in degrees of segment p1->p2 so rotated labels align tightly."""
    d1 = ax.transData.transform(p1)
    d2 = ax.transData.transform(p2)
    return float(np.degrees(np.arctan2(d2[1] - d1[1], d2[0] - d1[0])))


def _draw_panel_a(ax: plt.Axes, c: dict[str, str], fig: plt.Figure) -> None:
    _style_u_axes(ax)
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xticks([0.0, 0.5, 1.0])
    ax.set_xticklabels(["A", r"$M_x A_y$", "M"], fontsize=12.2, color=c["ink"])
    ax.set_ylabel(r"形成焓 $H_{\mathrm{f}}$", fontsize=12.0, color=c["ink"], labelpad=6)

    # Panel title (Nature bold lowercase label + concise Chinese descriptor)
    ax.text(-0.045, 1.050, "a", transform=ax.transAxes, fontsize=15.0, fontweight="bold",
            color=c["ink"], ha="left", va="center")
    ax.text(0.032, 1.050, "无序系统熵焓描述符（DEED）", transform=ax.transAxes, fontsize=12.4,
            color=c["ink"], ha="left", va="center")

    # 1. Convex hull piecewise-linear curve & black 'x' vertices
    hx = np.array([0.0, 0.25, 0.75, 1.0])
    hy = np.array([0.895, 0.145, 0.250, 0.895])
    ax.plot(hx, hy, color=c["blue"], linewidth=1.9, zorder=2, solid_capstyle="round")
    ax.plot(hx, hy, linestyle="none", marker="x", markersize=7.4, markeredgewidth=2.3,
            color=c["ink"], clip_on=False, zorder=5)

    # Convex hull point directly below ensemble at x=0.50
    y_hull = float(np.interp(0.50, hx, hy))  # 0.1975
    ax.plot([0.50], [y_hull], marker="o", markersize=7.4, color=c["ink"], zorder=6)
    ax.text(0.505, y_hull - 0.025, r"$H_{\mathrm{f,hull}}$", fontsize=11.6,
            color=c["ink"], ha="center", va="top")

    # Fine dotted guide lines from hull point
    ax.plot([0.50, 0.50], [y_hull, 0.275], linestyle=":", linewidth=1.05, color=c["ink"], zorder=1)
    ax.plot([0.50, 0.77], [y_hull, y_hull], linestyle=":", linewidth=1.05, color=c["ink"], zorder=1)

    # 2. Central yellow frame (candidate configuration set / POCC tiles)
    box_hw = 0.029
    box_y0, box_y1 = 0.275, 0.858
    rect = mpatches.Rectangle(
        (0.50 - box_hw, box_y0), 2 * box_hw, box_y1 - box_y0,
        facecolor="#FFFFFF", edgecolor=c["yellow"], linewidth=2.2, zorder=4
    )
    ax.add_patch(rect)

    # Carefully structured ensemble sample markers inside the yellow box (dense mid-low, sparse upper tail)
    sample_ys = np.array([
        0.312, 0.358, 0.369, 0.391, 0.402, 0.422, 0.431, 0.440,
        0.446, 0.453, 0.461, 0.471, 0.483, 0.517, 0.562, 0.625,
        0.640, 0.654, 0.718, 0.818,
    ])
    ax.plot(np.full_like(sample_ys, 0.50), sample_ys, linestyle="none",
            marker="x", markersize=7.2, markeredgewidth=2.15, color=c["ink"], zorder=6)

    # 3. Symmetric mirrored step-histogram DOS: Omega(E) dE
    gap = 0.0155
    x_base_l = 0.50 - box_hw - gap
    x_base_r = 0.50 + box_hw + gap

    # Smooth right-skewed bell + upper exponential tail matching reference shape closely
    n_bins = 52
    y_edges = np.linspace(0.285, 0.848, n_bins + 1)
    y_mid = 0.5 * (y_edges[:-1] + y_edges[1:])
    mode = 0.432
    w = np.where(
        y_mid <= mode,
        np.exp(-0.5 * ((y_mid - mode) / 0.088) ** 2),
        0.78 * np.exp(-0.5 * ((y_mid - mode) / 0.122) ** 2)
        + 0.22 * np.exp(-(y_mid - mode) / 0.205),
    )
    w = np.where(y_mid < 0.340, w * (0.28 + 0.72 * ((y_mid - 0.285) / (0.340 - 0.285)) ** 0.70), w)
    w = np.where(y_mid > 0.700, w * (0.14 + 0.86 * ((0.848 - y_mid) / (0.848 - 0.700)) ** 1.15), w)
    w = np.clip(w, 0.024, 1.0)
    w = w / w.max() * 0.175

    # Build step vertices for exact crisp outer black stroke with seamless yellow fill
    def _step_poly(base_x: float, widths: np.ndarray, sign: float) -> tuple[np.ndarray, np.ndarray]:
        xs = [base_x]
        ys = [y_edges[0]]
        for k in range(len(widths)):
            xk = base_x + sign * widths[k]
            xs.extend([xk, xk])
            ys.extend([y_edges[k], y_edges[k + 1]])
        xs.append(base_x)
        ys.append(y_edges[-1])
        return np.array(xs), np.array(ys)

    xl_s, yl_s = _step_poly(x_base_l, w, -1.0)
    xr_s, yr_s = _step_poly(x_base_r, w, +1.0)

    ax.fill(xl_s, yl_s, facecolor=c["yellow"], edgecolor="none", zorder=2)
    ax.plot(xl_s[1:-1], yl_s[1:-1], color=c["ink"], linewidth=0.75, zorder=3)
    ax.fill(xr_s, yr_s, facecolor=c["yellow"], edgecolor="none", zorder=2)
    ax.plot(xr_s[1:-1], yr_s[1:-1], color=c["ink"], linewidth=0.75, zorder=3)

    # Tiny C-shaped bracket end-caps framing the histogram baseline edges (signature Nature detail)
    cap_h = 0.011
    cap_w = 0.0085
    for bx, sgn in ((x_base_l, -1.0), (x_base_r, +1.0)):
        ax.plot([bx, bx + sgn * cap_w], [box_y0, box_y0], color=c["ink"], linewidth=0.95, zorder=4)
        ax.plot([bx, bx], [box_y0, box_y0 + cap_h], color=c["ink"], linewidth=0.95, zorder=4)
        ax.plot([bx, bx + sgn * cap_w], [box_y1, box_y1], color=c["ink"], linewidth=0.95, zorder=4)
        ax.plot([bx, bx], [box_y1, box_y1 - cap_h], color=c["ink"], linewidth=0.95, zorder=4)

    # 4. Annotations, arrows & dimension bars
    ax.text(0.50, 0.880, r"$\Omega(E)\delta E$", fontsize=11.8, color=c["ink"], ha="center", va="bottom")

    # POCC tiles callout (right upper)
    ax.annotate(
        "候选构型集",
        xy=(0.50 + box_hw + 0.003, 0.775), xytext=(0.672, 0.842),
        fontsize=11.3, color=c["ink"], ha="left", va="center",
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color=c["ink"], lw=1.05),
        zorder=7,
    )

    # Sigma vertical double-headed arrow inside left lobe
    sig_x = 0.415
    ax.annotate(
        "", xy=(sig_x, 0.598), xytext=(sig_x, 0.340),
        arrowprops=dict(arrowstyle="<->,head_length=0.38,head_width=0.18", color=c["ink"], lw=1.05),
        zorder=6,
    )
    ax.text(sig_x - 0.012, 0.468, r"$\sigma$", fontsize=12.4, color=c["ink"], ha="right", va="center", zorder=6)

    # Ensemble entropy gain callout (left upper)
    ax.annotate(
        "系综熵增益\n" + r"($\sigma^{-1}$)",
        xy=(0.354, 0.542), xytext=(0.240, 0.715),
        fontsize=11.2, color=c["ink"], ha="center", va="center", linespacing=1.35,
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color=c["ink"], lw=1.05),
        zorder=7,
    )

    # Mean enthalpy horizontal dashed guide & vertical double arrow
    y_mean = 0.448
    x_right_edge = float(np.interp(y_mean, y_mid, x_base_r + w))
    ax.plot([0.585, x_right_edge], [y_mean, y_mean], linestyle=(0, (5, 3.5)),
            linewidth=1.0, color=c["ink"], zorder=4)
    ax.annotate(
        "", xy=(0.585, y_mean), xytext=(0.585, y_hull),
        arrowprops=dict(arrowstyle="<->,head_length=0.38,head_width=0.18", color=c["ink"], lw=1.05),
        zorder=6,
    )
    ax.text(0.606, 0.258, r"$\langle \Delta H_{\mathrm{hull}} \rangle$", fontsize=11.2,
            color=c["ink"], ha="left", va="center",
            bbox=dict(boxstyle="square,pad=0.06", facecolor="#FFFFFF", edgecolor="none", alpha=0.90),
            zorder=7)

    # Ensemble enthalpy cost callout (right, skimming cleanly past yellow lobe)
    ax.annotate(
        "系综焓代价",
        xy=(0.692, 0.295), xytext=(0.795, 0.700),
        fontsize=11.2, color=c["ink"], ha="center", va="center",
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color=c["ink"], lw=1.05),
        zorder=7,
    )

    # DEED equation (bottom right open space)
    ax.text(
        0.848, 0.125,
        r"$\mathrm{DEED} \equiv \sqrt{\frac{\sigma^{-1}[H_{\mathrm{f}}]}{\langle \Delta H_{\mathrm{hull}} \rangle}}$",
        fontsize=12.6, color=c["ink"], ha="center", va="center", zorder=6,
    )

    # Draw figure once to get exact display-space angle for rotated convex hull label
    fig.canvas.draw()
    ang_a = _slope_angle_deg(ax, (0.0, 0.895), (0.25, 0.145))
    ax.text(0.112, 0.505, "凸包边界", fontsize=11.2, color=c["ink"],
            rotation=ang_a, rotation_mode="anchor", ha="center", va="top", zorder=6)


def _draw_panel_b(ax: plt.Axes, c: dict[str, str], fig: plt.Figure) -> None:
    _style_u_axes(ax)
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xticks([0.0, 0.30, 0.50, 0.70, 1.0])
    ax.set_xticklabels(
        [r"$M_5A_5$", r"$M_5A_3B_2$", r"$M_{10}A_5B_5$", r"$M_5A_2B_3$", r"$M_5B_5$"],
        fontsize=11.4, color=c["ink"],
    )
    ax.set_ylabel(r"形成焓 $H_{\mathrm{f}}$", fontsize=12.0, color=c["ink"], labelpad=6)

    # Panel title
    ax.text(-0.045, 1.050, "b", transform=ax.transAxes, fontsize=15.0, fontweight="bold",
            color=c["ink"], ha="left", va="center")
    ax.text(0.032, 1.050, "组合构型加速光谱评估（cPOCC）", transform=ax.transAxes, fontsize=12.4,
            color=c["ink"], ha="left", va="center")

    # 1. Convex hull piecewise-linear curve & black 'x' vertices
    hx = np.array([0.0, 0.25, 0.75, 1.0])
    hy = np.array([0.525, 0.192, 0.105, 0.525])
    ax.plot(hx, hy, color=c["blue"], linewidth=1.9, zorder=2, solid_capstyle="round")
    ax.plot(hx, hy, linestyle="none", marker="x", markersize=7.4, markeredgewidth=2.3,
            color=c["ink"], clip_on=False, zorder=5)

    # 2. Three vertical framing rectangles: left (yellow), middle (green), right (yellow)
    bw = 0.062
    x1, x_mid, x2 = 0.30, 0.50, 0.70
    boxes = [
        (x1, 0.278, 0.842, c["yellow"]),
        (x_mid, 0.240, 0.810, c["green"]),
        (x2, 0.192, 0.788, c["yellow"]),
    ]
    for xc, y0, y1, col in boxes:
        ax.add_patch(
            mpatches.Rectangle(
                (xc - bw / 2, y0), bw, y1 - y0,
                facecolor="#FFFFFF", edgecolor=col, linewidth=2.0, zorder=4
            )
        )

    # Black background ensemble markers in POCC_1 and POCC_2
    pocc1_blk = np.array([
        0.415, 0.422, 0.440, 0.455, 0.464, 0.478, 0.492, 0.515,
        0.542, 0.592, 0.652, 0.665, 0.680, 0.735,
    ])
    pocc2_blk = np.array([
        0.280, 0.335, 0.348, 0.365, 0.382, 0.405, 0.435, 0.450,
        0.462, 0.475, 0.486, 0.548, 0.618,
    ])
    ax.plot(np.full_like(pocc1_blk, x1), pocc1_blk, linestyle="none",
            marker="x", markersize=7.1, markeredgewidth=2.1, color=c["ink"], zorder=5)
    ax.plot(np.full_like(pocc2_blk, x2), pocc2_blk, linestyle="none",
            marker="x", markersize=7.1, markeredgewidth=2.1, color=c["ink"], zorder=5)

    # Representative 3 gray markers per side -> 3x3 Cartesian dashed lines -> 9 black dots in middle box
    rep1 = np.array([0.320, 0.648, 0.805])
    rep2 = np.array([0.220, 0.398, 0.752])

    for y_a in rep1:
        for y_b in rep2:
            ax.plot([x1, x2], [y_a, y_b], linestyle=(0, (5.5, 4.0)), linewidth=1.0,
                    color=c["ink"], zorder=3, alpha=0.92)
            ax.plot([x_mid], [0.5 * (y_a + y_b)], marker="o", markersize=6.8,
                    color=c["ink"], zorder=7)

    # Overlay gray 'x' markers cleanly on top of dashed endpoints
    ax.plot(np.full_like(rep1, x1), rep1, linestyle="none",
            marker="x", markersize=7.4, markeredgewidth=2.3, color=c["gray"], zorder=6)
    ax.plot(np.full_like(rep2, x2), rep2, linestyle="none",
            marker="x", markersize=7.4, markeredgewidth=2.3, color=c["gray"], zorder=6)

    # 3. Callouts with fine black arrows
    ax.annotate(
        r"构型集 $\mathrm{S}_1$",
        xy=(x1 - bw / 2 - 0.004, 0.770), xytext=(0.145, 0.770),
        fontsize=11.4, color=c["ink"], ha="center", va="center",
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color=c["ink"], lw=1.05),
        zorder=7,
    )
    ax.annotate(
        r"构型集 $\mathrm{S}_2$",
        xy=(x2 + bw / 2 + 0.004, 0.708), xytext=(0.865, 0.708),
        fontsize=11.4, color=c["ink"], ha="center", va="center",
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color=c["ink"], lw=1.05),
        zorder=7,
    )
    ax.annotate(
        r"$\mathrm{S}_1 \times \mathrm{S}_2$",
        xy=(x_mid + bw / 2 + 0.002, 0.808), xytext=(0.665, 0.878),
        fontsize=11.8, color=c["ink"], ha="left", va="center",
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color=c["ink"], lw=1.05),
        zorder=7,
    )

    fig.canvas.draw()
    ang_b = _slope_angle_deg(ax, (0.0, 0.525), (0.25, 0.192))
    ax.text(0.118, 0.340, "凸包边界", fontsize=11.2, color=c["ink"],
            rotation=ang_b, rotation_mode="anchor", ha="center", va="top", zorder=6)


def main() -> None:
    colors = _resolve_colors()
    # Original dimensions: 1039 x 1616 (aspect ratio = 0.643)
    fig = plt.figure(figsize=(6.45, 10.02), facecolor=colors["bg"])
    gs = GridSpec(
        2, 1, figure=fig,
        height_ratios=[1.0, 1.0],
        left=0.075, right=0.985, top=0.955, bottom=0.045,
        hspace=0.175,
    )
    ax_a = fig.add_subplot(gs[0])
    ax_b = fig.add_subplot(gs[1])

    _draw_panel_a(ax_a, colors, fig)
    _draw_panel_b(ax_b, colors, fig)

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00103.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor=colors["bg"])
    plt.close(fig)


if __name__ == "__main__":
    main()
