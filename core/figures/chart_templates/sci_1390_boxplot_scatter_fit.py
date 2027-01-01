# -*- coding: utf-8 -*-
"""Replication of d08934 (multi-panel boxplot + scatter & schematic workflow).
Fully Chinese-localized and domain-desensitized standalone matplotlib script.
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import matplotlib.pyplot as plt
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


def _lighten(color_hex: str, amount: float = 0.62) -> str:
    rgb = np.array(mcolors.to_rgb(color_hex))
    mixed = rgb * (1.0 - amount) + np.array([1.0, 1.0, 1.0]) * amount
    return mcolors.to_hex(np.clip(mixed, 0.0, 1.0))


def _resolve_colors() -> dict:
    # Default reference colors matching d08934 closely
    colors = {
        "fast_veh": "#C7CCE6",
        "fast_trt": "#4256B8",
        "slow_veh": "#FCE0BD",
        "slow_trt": "#F79608",
        "traj_fast": "#1C4ED8",
        "traj_slow": "#F79608",
        "state_fast": "#4359C9",
        "state_slow": "#FFA000",
        "box_edge": "#C7C6C6",
        "ink": "#181818",
        "marker_gray": "#93908E",
    }
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP"))
    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            c0 = pal[0]
            c1 = pal[1]
            c2 = pal[2] if len(pal) >= 3 else _lighten(c0, 0.50)
            c3 = pal[3] if len(pal) >= 4 else _lighten(c1, 0.50)
            colors["fast_trt"] = c0
            colors["fast_veh"] = c2 if len(pal) >= 4 else _lighten(c0, 0.52)
            colors["slow_trt"] = c1
            colors["slow_veh"] = c3 if len(pal) >= 4 else _lighten(c1, 0.52)
            colors["traj_fast"] = c0
            colors["traj_slow"] = c1
            colors["state_fast"] = c0
            colors["state_slow"] = c1
    elif has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        c0 = mcolors.to_hex(cmap(0.22))
        c1 = mcolors.to_hex(cmap(0.78))
        colors["fast_trt"] = c0
        colors["fast_veh"] = _lighten(c0, 0.52)
        colors["slow_trt"] = c1
        colors["slow_veh"] = _lighten(c1, 0.52)
        colors["traj_fast"] = c0
        colors["traj_slow"] = c1
        colors["state_fast"] = c0
        colors["state_slow"] = c1
    return colors


def _beeswarm_offsets(values: np.ndarray, y_range: float, max_spread: float, seed: int) -> np.ndarray:
    """Deterministic symmetric horizontal offsets resembling Prism scatter-boxplots."""
    rng = np.random.default_rng(seed)
    vals = np.asarray(values, dtype=float)
    n = len(vals)
    order = np.argsort(vals)
    offsets = np.zeros(n, dtype=float)
    y_tol = y_range * 0.032
    placed = []  # list of (val, off)

    for idx in order:
        v = vals[idx]
        # Candidate offsets centered around 0
        cands = [0.0]
        for step in (0.28, 0.55, 0.80, 1.0):
            cands.extend([-step * max_spread, step * max_spread])
        chosen = None
        for c in cands:
            conflict = False
            for pv, po in placed:
                if abs(v - pv) < y_tol and abs(c - po) < max_spread * 0.44:
                    conflict = True
                    break
            if not conflict:
                chosen = c
                break
        if chosen is None:
            chosen = float(rng.uniform(-max_spread * 0.9, max_spread * 0.9))
        else:
            chosen += float(rng.uniform(-max_spread * 0.08, max_spread * 0.08))
            chosen = float(np.clip(chosen, -max_spread, max_spread))
        offsets[idx] = chosen
        placed.append((v, chosen))
    return offsets


def _draw_box_scatter(
    ax,
    positions,
    datasets,
    facecolors,
    ylim,
    box_width=0.33,
    point_size=34,
    seed_base=10,
    z_base=2,
):
    y_span = ylim[1] - ylim[0]
    for i, (pos, data, fc) in enumerate(zip(positions, datasets, facecolors)):
        arr = np.asarray(data, dtype=float)
        bp = ax.boxplot(
            [arr],
            positions=[pos],
            widths=box_width,
            patch_artist=True,
            showfliers=False,
            showmeans=True,
            whis=1.5,
            zorder=z_base,
            medianprops=dict(color="#181818", linewidth=1.0),
            boxprops=dict(facecolor=fc, edgecolor="#181818", linewidth=0.95),
            whiskerprops=dict(color="#181818", linewidth=0.9),
            capprops=dict(color="#181818", linewidth=0.9),
            meanprops=dict(
                marker="+",
                markeredgecolor="#181818",
                markerfacecolor="#181818",
                markersize=5.2,
                markeredgewidth=0.95,
            ),
        )
        # Ensure cap widths look crisp (~55% of box width)
        for cap in bp["caps"]:
            xdata = cap.get_xdata()
            cx = 0.5 * (xdata[0] + xdata[1])
            half = box_width * 0.28
            cap.set_xdata([cx - half, cx + half])

        offs = _beeswarm_offsets(arr, y_span, max_spread=box_width * 0.36, seed=seed_base + i * 17)
        ax.scatter(
            pos + offs,
            arr,
            s=point_size,
            facecolor=fc,
            edgecolor="#181818",
            linewidth=0.68,
            zorder=z_base + 2,
        )


def _style_axis(ax, ylim, yticks, xticks=None, xticklabels=None, ylabel="", title=""):
    ax.set_ylim(ylim)
    ax.set_yticks(yticks)
    if xticks is not None:
        ax.set_xticks(xticks)
        ax.set_xticklabels(xticklabels if xticklabels is not None else [], fontsize=10.5, color="#181818")
    else:
        ax.set_xticks([])
    ax.tick_params(axis="y", labelsize=10.0, width=1.15, length=4.0, color="#181818", direction="out")
    ax.tick_params(axis="x", width=1.15, length=4.0 if xticks is not None else 0, color="#181818", direction="out", pad=4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.25)
    ax.spines["bottom"].set_linewidth(1.25)
    ax.spines["left"].set_color("#181818")
    ax.spines["bottom"].set_color("#181818")
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=10.8, color="#181818", labelpad=5)
    if title:
        ax.set_title(title, fontsize=11.0, fontweight="bold", color="#181818", pad=8)


def _add_sig_bar(ax, x1, x2, y, label="**", fontsize=10.0, dy=0.0):
    ax.plot([x1, x2], [y, y], color="#181818", linewidth=1.35, solid_capstyle="butt", clip_on=False)
    ax.text(
        0.5 * (x1 + x2),
        y + dy,
        label,
        ha="center",
        va="bottom",
        fontsize=fontsize,
        fontweight="bold",
        color="#181818",
        clip_on=False,
    )


def _make_legend_handles(c_veh, c_trt, lab_veh="对照组", lab_trt="激励组"):
    h1 = plt.Line2D(
        [0], [0], marker="o", linestyle="none", markersize=6.8,
        markerfacecolor=c_veh, markeredgecolor="#181818", markeredgewidth=0.75, label=lab_veh,
    )
    h2 = plt.Line2D(
        [0], [0], marker="o", linestyle="none", markersize=6.8,
        markerfacecolor=c_trt, markeredgecolor="#181818", markeredgewidth=0.75, label=lab_trt,
    )
    return [h1, h2]


def _generate_trajectory():
    """Generate a realistic 2D random-walk trajectory with a compact slow-state cluster near the end."""
    rng = np.random.default_rng(20240834)
    n_fast1 = 155
    n_slow = 48
    n_fast2 = 14

    steps_f1 = rng.normal(0.0, 0.048, size=(n_fast1, 2))
    # Gentle drift so trajectory spans a pleasing box shape like the reference
    drift = np.linspace([0.008, -0.012], [-0.010, 0.006], n_fast1)
    p1 = np.vstack([[0.58, 0.87], np.array([0.58, 0.87]) + np.cumsum(steps_f1 + drift, axis=0)])

    # Pull back smoothly toward upper-left corner for the confined slow segment
    anchor = np.array([0.27, 0.72])
    bridge_t = np.linspace(0, 1, 18)[:, None]
    bridge = (1 - bridge_t) * p1[-1] + bridge_t * anchor + rng.normal(0.0, 0.018, size=(18, 2))
    p_fast = np.vstack([p1, bridge])

    # Confined slow segment near anchor
    slow_steps = rng.normal(0.0, 0.016, size=(n_slow, 2))
    slow_pos = [anchor.copy()]
    for s in slow_steps:
        nxt = slow_pos[-1] + s + 0.16 * (anchor - slow_pos[-1])
        slow_pos.append(nxt)
    p_slow = np.array(slow_pos)

    # Tiny tail connecting to end square marker
    end_steps = rng.normal(0.0, 0.022, size=(n_fast2, 2))
    p_end = np.vstack([p_slow[-1], p_slow[-1] + np.cumsum(end_steps, axis=0)])

    # Combine and normalize independently with gentle padding so trajectory fills the rounded box naturally
    full = np.vstack([p_fast, p_slow[1:], p_end[1:]])
    mn = full.min(axis=0)
    mx = full.max(axis=0)
    span = np.maximum(mx - mn, 1e-6)
    nx = 0.14 + 0.78 * (full[:, 0] - mn[0]) / span[0]
    ny = 0.08 + 0.70 * (full[:, 1] - mn[1]) / span[1]
    norm = np.column_stack([nx, ny])

    i1 = len(p_fast)
    i2 = i1 + len(p_slow) - 1
    return norm, i1, i2


def _draw_panel_a(ax, colors):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Left-side workflow text and arrows
    lx = 0.172
    ax.text(lx, 0.900, "追踪轨迹", ha="center", va="center", fontsize=11.0, color=colors["ink"], linespacing=1.22)
    ax.annotate(
        "", xy=(lx, 0.765), xytext=(lx, 0.842),
        arrowprops=dict(arrowstyle="simple,head_width=0.60,head_length=0.52,tail_width=0.24", color=colors["ink"], lw=0.4),
    )
    ax.text(lx, 0.665, "分段检测\n自由运动段", ha="center", va="center", fontsize=10.5, color=colors["ink"], linespacing=1.28)
    ax.annotate(
        "", xy=(lx, 0.515), xytext=(lx, 0.592),
        arrowprops=dict(arrowstyle="simple,head_width=0.60,head_length=0.52,tail_width=0.24", color=colors["ink"], lw=0.4),
    )
    ax.text(lx, 0.418, "贝叶斯双态\n状态模型？", ha="center", va="center", fontsize=10.5, color=colors["ink"], linespacing=1.28)

    # True circular state badges compensating for axes display aspect ratio
    pos = ax.get_position()
    fig = ax.figure
    ax_disp_ar = (pos.width * fig.get_figwidth()) / (pos.height * fig.get_figheight())
    r_y = 0.088
    r_x = r_y / ax_disp_ar
    cx_f, cy_c = 0.076, 0.195
    cx_s = 0.278
    ax.add_patch(mpatches.Ellipse((cx_f, cy_c), r_x * 2.0, r_y * 2.0, facecolor=colors["state_fast"], edgecolor="none", zorder=3))
    ax.add_patch(mpatches.Ellipse((cx_s, cy_c), r_x * 2.0, r_y * 2.0, facecolor=colors["state_slow"], edgecolor="none", zorder=3))
    ax.text(cx_f, cy_c, "快态", ha="center", va="center", fontsize=10.5, fontweight="bold", color="#FFFFFF", zorder=4)
    ax.text(cx_s, cy_c, "慢态", ha="center", va="center", fontsize=10.5, fontweight="bold", color="#181818", zorder=4)

    # Curved transition arrows between circles
    arr_top = FancyArrowPatch(
        (cx_f + r_x * 0.18, cy_c + r_y * 1.12),
        (cx_s - r_x * 0.18, cy_c + r_y * 1.12),
        connectionstyle="arc3,rad=-0.42",
        arrowstyle="-|>,head_length=4.8,head_width=3.0",
        color=colors["ink"],
        linewidth=1.25,
        zorder=2,
    )
    arr_bot = FancyArrowPatch(
        (cx_s - r_x * 0.18, cy_c - r_y * 1.12),
        (cx_f + r_x * 0.18, cy_c - r_y * 1.12),
        connectionstyle="arc3,rad=-0.42",
        arrowstyle="-|>,head_length=4.8,head_width=3.0",
        color=colors["ink"],
        linewidth=1.25,
        zorder=2,
    )
    ax.add_patch(arr_top)
    ax.add_patch(arr_bot)

    # Right-side trajectory panels (two stacked rounded boxes)
    traj, i1, i2 = _generate_trajectory()
    box_x, box_w, box_h = 0.398, 0.578, 0.455
    for idx, box_y in enumerate((0.525, 0.025)):
        rect = FancyBboxPatch(
            (box_x, box_y), box_w, box_h,
            boxstyle="round,pad=0.012,rounding_size=0.055",
            facecolor="#FFFFFF",
            edgecolor=colors["box_edge"],
            linewidth=2.4,
            zorder=1,
        )
        ax.add_patch(rect)

        tx = box_x + traj[:, 0] * box_w
        ty = box_y + traj[:, 1] * box_h

        if idx == 0:
            ax.plot(tx, ty, color=colors["ink"], linewidth=0.95, zorder=2)
            # Legend inside upper-left of top rounded box with clean white halo
            mx = box_x + 0.048
            ax.scatter([mx], [box_y + 0.402], s=42, color=colors["marker_gray"], edgecolor="none", zorder=6)
            ax.text(mx + 0.042, box_y + 0.402, "$t = 0\\ \\mathrm{s}$", ha="left", va="center", fontsize=9.8, color=colors["ink"],
                    bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.6, alpha=0.92), zorder=6)
            ax.scatter([mx], [box_y + 0.326], s=38, marker="s", color=colors["marker_gray"], edgecolor="none", zorder=6)
            ax.text(mx + 0.042, box_y + 0.326, "$t = 6.7\\ \\mathrm{s}$", ha="left", va="center", fontsize=9.8, color=colors["ink"],
                    bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.6, alpha=0.92), zorder=6)
        else:
            ax.plot(tx[:i1 + 1], ty[:i1 + 1], color=colors["traj_fast"], linewidth=1.0, zorder=2)
            ax.plot(tx[i1:i2 + 1], ty[i1:i2 + 1], color=colors["traj_slow"], linewidth=1.25, zorder=3)
            ax.plot(tx[i2:], ty[i2:], color=colors["traj_fast"], linewidth=1.0, zorder=2)

        # Start circle and end square markers on trajectory
        ax.scatter([tx[0]], [ty[0]], s=46, color=colors["marker_gray"], edgecolor="#706E6C", linewidth=0.45, zorder=5)
        ax.scatter([tx[-1]], [ty[-1]], s=40, marker="s", color=colors["marker_gray"], edgecolor="#706E6C", linewidth=0.45, zorder=5)


def _panel_label(fig, ax, letter, y_override=None):
    pos = ax.get_position()
    y_val = y_override if y_override is not None else (pos.y1 + 0.018)
    fig.text(
        pos.x0 - 0.048 if letter != "A" else pos.x0 - 0.008,
        y_val,
        letter,
        fontsize=15.5,
        fontweight="bold",
        color="#181818",
        ha="left",
        va="bottom",
    )


def _build_data():
    """Carefully digitized representative datasets matching medians, IQRs, spreads, and outliers of d08934."""
    return {
        # Panel B: D (um^2/s)
        "B_fast_neg_veh": np.array([0.440, 0.452, 0.466, 0.471, 0.483, 0.488, 0.491, 0.496, 0.502, 0.507, 0.515, 0.538]),
        "B_fast_neg_trt": np.array([0.443, 0.451, 0.460, 0.465, 0.472, 0.476, 0.480, 0.483, 0.487, 0.490, 0.495, 0.502]),
        "B_slow_neg_veh": np.array([0.100, 0.104, 0.108, 0.110, 0.113, 0.116, 0.118, 0.121, 0.125, 0.130, 0.135, 0.141]),
        "B_slow_neg_trt": np.array([0.102, 0.106, 0.110, 0.112, 0.115, 0.118, 0.120, 0.123, 0.126, 0.130, 0.136, 0.140]),
        "B_fast_pos_veh": np.array([0.391, 0.395, 0.400, 0.404, 0.415, 0.422, 0.428, 0.441, 0.453, 0.465, 0.478, 0.496]),
        "B_fast_pos_trt": np.array([0.388, 0.396, 0.405, 0.418, 0.435, 0.450, 0.462, 0.476, 0.492, 0.508, 0.520, 0.540]),
        "B_slow_pos_veh": np.array([0.092, 0.097, 0.100, 0.103, 0.105, 0.108, 0.112, 0.116, 0.121, 0.127, 0.135, 0.144]),
        "B_slow_pos_trt": np.array([0.101, 0.105, 0.108, 0.111, 0.114, 0.118, 0.122, 0.128, 0.134, 0.140, 0.149, 0.171]),
        # Panel C: k (Fast -> Slow)
        "C_neg_veh": np.array([0.0068, 0.0072, 0.0075, 0.0078, 0.0080, 0.0082, 0.0085, 0.0088, 0.0092, 0.0098, 0.0102, 0.0110]),
        "C_neg_trt": np.array([0.0080, 0.0085, 0.0090, 0.0095, 0.0100, 0.0106, 0.0114, 0.0120, 0.0126, 0.0135, 0.0145, 0.0160]),
        "C_pos_veh": np.array([0.0062, 0.0066, 0.0071, 0.0075, 0.0079, 0.0083, 0.0087, 0.0092, 0.0098, 0.0105, 0.0115, 0.0130]),
        "C_pos_trt": np.array([0.0060, 0.0068, 0.0075, 0.0081, 0.0088, 0.0096, 0.0105, 0.0118, 0.0130, 0.0144, 0.0158, 0.0178]),
        # Panel D: k (Slow -> Fast)
        "D_neg_veh": np.array([0.0152, 0.0165, 0.0178, 0.0188, 0.0195, 0.0202, 0.0212, 0.0225, 0.0238, 0.0252]),
        "D_neg_trt": np.array([0.0112, 0.0125, 0.0138, 0.0148, 0.0155, 0.0162, 0.0170, 0.0182, 0.0195, 0.0360]),
        "D_pos_veh": np.array([0.0092, 0.0140, 0.0185, 0.0210, 0.0245, 0.0272, 0.0330, 0.0385, 0.0440, 0.0532]),
        "D_pos_trt": np.array([0.0115, 0.0135, 0.0152, 0.0168, 0.0185, 0.0208, 0.0245, 0.0315, 0.0378, 0.0422, 0.0700]),
        # Panel E: Occupancy Fast (Gai1-Halo -> 主通道 S1)
        "E_neg_veh": np.array([0.708, 0.722, 0.735, 0.742, 0.752, 0.764, 0.778, 0.790, 0.800, 0.808, 0.816]),
        "E_neg_trt": np.array([0.580, 0.592, 0.610, 0.625, 0.638, 0.648, 0.660, 0.675, 0.692, 0.712, 0.738]),
        "E_pos_veh": np.array([0.642, 0.695, 0.715, 0.735, 0.745, 0.780, 0.840, 0.855, 0.860, 0.866]),
        "E_pos_trt": np.array([0.655, 0.698, 0.718, 0.732, 0.745, 0.758, 0.775, 0.790, 0.812, 0.892]),
        # Panel F: Occupancy Slow (主通道 S1)
        "F_neg_veh": np.array([0.184, 0.192, 0.200, 0.210, 0.222, 0.236, 0.248, 0.258, 0.268, 0.285, 0.308]),
        "F_neg_trt": np.array([0.260, 0.280, 0.305, 0.322, 0.338, 0.352, 0.365, 0.378, 0.392, 0.408, 0.422]),
        "F_pos_veh": np.array([0.136, 0.140, 0.146, 0.152, 0.160, 0.185, 0.245, 0.285, 0.312, 0.360]),
        "F_pos_trt": np.array([0.110, 0.190, 0.212, 0.228, 0.245, 0.258, 0.272, 0.288, 0.305, 0.348]),
        # Panel G: Lifetime Fast (s) (主通道 S1)
        "G_neg_veh": np.array([0.320, 0.360, 0.382, 0.398, 0.412, 0.424, 0.436, 0.450, 0.468, 0.488, 0.510]),
        "G_neg_trt": np.array([0.185, 0.320, 0.355, 0.380, 0.405, 0.425, 0.440, 0.455, 0.472, 0.492, 0.515]),
        "G_pos_veh": np.array([0.200, 0.365, 0.405, 0.428, 0.452, 0.475, 0.520, 0.585, 0.635, 0.665]),
        "G_pos_trt": np.array([0.210, 0.295, 0.335, 0.365, 0.390, 0.418, 0.452, 0.495, 0.545, 0.785]),
        # Panel H: Lifetime Slow (s) (主通道 S1)
        "H_neg_veh": np.array([0.420, 0.445, 0.468, 0.488, 0.505, 0.522, 0.540, 0.562, 0.595, 0.738]),
        "H_neg_trt": np.array([0.378, 0.465, 0.520, 0.560, 0.610, 0.665, 0.705, 0.742, 0.778, 0.812, 1.190]),
        "H_pos_veh": np.array([0.320, 0.360, 0.405, 0.450, 0.525, 0.600, 0.710, 0.825, 0.880, 0.925]),
        "H_pos_trt": np.array([0.340, 0.390, 0.440, 0.485, 0.565, 0.640, 0.735, 0.830, 0.895, 1.010]),
        # Panel I: Occupancy Fast (myr-Halo -> 基准通道 M0)
        "I_veh": np.array([0.748, 0.785, 0.802, 0.815, 0.826, 0.838, 0.855, 0.875, 0.890, 0.900]),
        "I_trt": np.array([0.655, 0.695, 0.778, 0.800, 0.814, 0.824, 0.836, 0.848, 0.862, 0.895, 0.902]),
        # Panel J: Occupancy Slow (基准通道 M0)
        "J_veh": np.array([0.100, 0.118, 0.132, 0.148, 0.165, 0.178, 0.192, 0.212, 0.232, 0.255]),
        "J_trt": np.array([0.095, 0.108, 0.135, 0.155, 0.170, 0.184, 0.200, 0.228, 0.268, 0.302, 0.342]),
        # Panel K: Lifetime Fast (s) (基准通道 M0)
        "K_veh": np.array([0.182, 0.205, 0.228, 0.258, 0.295, 0.315, 0.332, 0.348, 0.362, 0.375]),
        "K_trt": np.array([0.100, 0.185, 0.218, 0.242, 0.270, 0.298, 0.338, 0.398, 0.448, 0.485, 1.780]),
        # Panel L: Lifetime Slow (s) (基准通道 M0)
        "L_veh": np.array([0.215, 0.255, 0.285, 0.320, 0.365, 0.410, 0.480, 0.640, 0.785, 0.900]),
        "L_trt": np.array([0.190, 0.235, 0.275, 0.310, 0.340, 0.365, 0.392, 0.422, 0.452, 0.478]),
    }


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    data = _build_data()

    # Exact aspect ratio 3312 / 2490 = 1.3301
    fig = plt.figure(figsize=(13.3, 10.0), facecolor="#FFFFFF")

    # Manual precise axes grid matching reference spacing cleanly
    col_x = [0.072, 0.318, 0.562, 0.806]
    col_w = 0.176
    row_y = [0.708, 0.382, 0.056]
    row_h = 0.242

    # Panel A (slightly wider on the left to match the schematic nicely)
    axA = fig.add_axes([0.015, row_y[0] - 0.012, 0.244, row_h + 0.036])
    _draw_panel_a(axA, colors)
    row1_label_y = row_y[0] + row_h + 0.024
    _panel_label(fig, axA, "A", y_override=row1_label_y)

    # Panel B: 4-group paired boxplot (fast/slow x -/+ inhibition)
    axB = fig.add_axes([col_x[1], row_y[0], col_w, row_h])
    b_pos = [0.76, 1.12, 1.72, 2.08]
    _draw_box_scatter(
        axB,
        b_pos,
        [data["B_fast_neg_veh"], data["B_fast_neg_trt"], data["B_fast_pos_veh"], data["B_fast_pos_trt"]],
        [colors["fast_veh"], colors["fast_trt"], colors["fast_veh"], colors["fast_trt"]],
        ylim=(0.0, 0.59),
        box_width=0.31,
        point_size=30,
        seed_base=101,
    )
    _draw_box_scatter(
        axB,
        b_pos,
        [data["B_slow_neg_veh"], data["B_slow_neg_trt"], data["B_slow_pos_veh"], data["B_slow_pos_trt"]],
        [colors["slow_veh"], colors["slow_trt"], colors["slow_veh"], colors["slow_trt"]],
        ylim=(0.0, 0.59),
        box_width=0.31,
        point_size=30,
        seed_base=201,
    )
    axB.set_xlim(0.45, 2.38)
    _style_axis(
        axB,
        ylim=(0.0, 0.59),
        yticks=[0.0, 0.1, 0.2, 0.3, 0.4, 0.5],
        xticks=[0.94, 1.90],
        xticklabels=["无抑制", "有抑制"],
        ylabel=r"扩散系数 $D$ ($\mu\mathrm{m}^2/\mathrm{s}$)",
    )
    _add_sig_bar(axB, 0.76, 1.72, 0.556, "**", fontsize=10.5, dy=-0.002)

    # Panel B compact 2x2 header legend above axes (generous clearance over ** bar)
    axB_pos = axB.get_position()
    lx0, lx1 = axB_pos.x0 + 0.028, axB_pos.x0 + 0.114
    ly_hdr = axB_pos.y1 + 0.056
    ly_r1 = axB_pos.y1 + 0.036
    ly_r2 = axB_pos.y1 + 0.016
    fig.text(lx0 + 0.012, ly_hdr, "对照组", ha="center", va="center", fontsize=9.8, color="#181818")
    fig.text(lx1 + 0.012, ly_hdr, "激励组", ha="center", va="center", fontsize=9.8, color="#181818")
    for yy, col_l, col_r, txt in [
        (ly_r1, colors["fast_veh"], colors["fast_trt"], "快态"),
        (ly_r2, colors["slow_veh"], colors["slow_trt"], "慢态"),
    ]:
        fig.add_artist(
            plt.Line2D([lx0 - 0.004], [yy], transform=fig.transFigure, marker="o", linestyle="none",
                       markersize=7.2, markerfacecolor=col_l, markeredgecolor="#181818", markeredgewidth=0.72)
        )
        fig.text(lx0 + 0.007, yy, txt, ha="left", va="center", fontsize=9.5, color="#181818")
        fig.add_artist(
            plt.Line2D([lx1 - 0.004], [yy], transform=fig.transFigure, marker="o", linestyle="none",
                       markersize=7.2, markerfacecolor=col_r, markeredgecolor="#181818", markeredgewidth=0.72)
        )
        fig.text(lx1 + 0.007, yy, txt, ha="left", va="center", fontsize=9.5, color="#181818")
    _panel_label(fig, axB, "B", y_override=row1_label_y)

    # Helper for standard 4-box panels (C-H)
    four_pos = [0.78, 1.15, 1.69, 2.06]
    four_xticks = [0.965, 1.875]

    # Panel C
    axC = fig.add_axes([col_x[2], row_y[0], col_w, row_h])
    _draw_box_scatter(
        axC, four_pos,
        [data["C_neg_veh"], data["C_neg_trt"], data["C_pos_veh"], data["C_pos_trt"]],
        [colors["fast_veh"], colors["fast_trt"], colors["fast_veh"], colors["fast_trt"]],
        ylim=(0.0, 0.155), box_width=0.32, point_size=30, seed_base=301,
    )
    axC.set_xlim(0.45, 2.38)
    _style_axis(
        axC, ylim=(0.0, 0.155), yticks=[0.00, 0.05, 0.10, 0.15],
        xticks=four_xticks, xticklabels=["无抑制", "有抑制"],
        ylabel=r"速率 $k$ (快态$\rightarrow$慢态)", title="主通道 S1",
    )
    axC.legend(handles=_make_legend_handles(colors["fast_veh"], colors["fast_trt"]),
               loc="upper left", bbox_to_anchor=(0.01, 0.99), frameon=False, fontsize=9.4, handletextpad=0.35, labelspacing=0.4)
    _panel_label(fig, axC, "C", y_override=row1_label_y)

    # Panel D
    axD = fig.add_axes([col_x[3], row_y[0], col_w, row_h])
    _draw_box_scatter(
        axD, four_pos,
        [data["D_neg_veh"], data["D_neg_trt"], data["D_pos_veh"], data["D_pos_trt"]],
        [colors["slow_veh"], colors["slow_trt"], colors["slow_veh"], colors["slow_trt"]],
        ylim=(0.0, 0.155), box_width=0.32, point_size=30, seed_base=401,
    )
    axD.set_xlim(0.45, 2.38)
    _style_axis(
        axD, ylim=(0.0, 0.155), yticks=[0.00, 0.05, 0.10, 0.15],
        xticks=four_xticks, xticklabels=["无抑制", "有抑制"],
        ylabel=r"速率 $k$ (慢态$\rightarrow$快态)", title="主通道 S1",
    )
    axD.legend(handles=_make_legend_handles(colors["slow_veh"], colors["slow_trt"]),
               loc="upper left", bbox_to_anchor=(0.01, 0.99), frameon=False, fontsize=9.4, handletextpad=0.35, labelspacing=0.4)
    _panel_label(fig, axD, "D", y_override=row1_label_y)

    # Panel E
    axE = fig.add_axes([col_x[0], row_y[1], col_w, row_h])
    _draw_box_scatter(
        axE, four_pos,
        [data["E_neg_veh"], data["E_neg_trt"], data["E_pos_veh"], data["E_pos_trt"]],
        [colors["fast_veh"], colors["fast_trt"], colors["fast_veh"], colors["fast_trt"]],
        ylim=(0.0, 1.03), box_width=0.32, point_size=30, seed_base=501,
    )
    axE.set_xlim(0.45, 2.38)
    _style_axis(
        axE, ylim=(0.0, 1.03), yticks=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
        xticks=four_xticks, xticklabels=["无抑制", "有抑制"],
        ylabel="快态占比", title="主通道 S1",
    )
    _add_sig_bar(axE, 0.78, 1.15, 0.900, "**", fontsize=9.6, dy=-0.006)
    _add_sig_bar(axE, 1.15, 1.69, 0.946, "**", fontsize=9.6, dy=-0.006)
    _add_sig_bar(axE, 1.15, 2.06, 0.992, "**", fontsize=9.6, dy=-0.006)
    axE.legend(handles=_make_legend_handles(colors["fast_veh"], colors["fast_trt"]),
               loc="lower left", bbox_to_anchor=(0.01, 0.14), frameon=False, fontsize=9.4, handletextpad=0.35, labelspacing=0.4)
    _panel_label(fig, axE, "E")

    # Panel F
    axF = fig.add_axes([col_x[1], row_y[1], col_w, row_h])
    _draw_box_scatter(
        axF, four_pos,
        [data["F_neg_veh"], data["F_neg_trt"], data["F_pos_veh"], data["F_pos_trt"]],
        [colors["slow_veh"], colors["slow_trt"], colors["slow_veh"], colors["slow_trt"]],
        ylim=(0.0, 1.03), box_width=0.32, point_size=30, seed_base=601,
    )
    axF.set_xlim(0.45, 2.38)
    _style_axis(
        axF, ylim=(0.0, 1.03), yticks=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
        xticks=four_xticks, xticklabels=["无抑制", "有抑制"],
        ylabel="慢态占比", title="主通道 S1",
    )
    _add_sig_bar(axF, 0.78, 1.15, 0.468, "**", fontsize=9.6, dy=-0.006)
    _add_sig_bar(axF, 1.15, 1.69, 0.516, "**", fontsize=9.6, dy=-0.006)
    _add_sig_bar(axF, 1.15, 2.06, 0.564, "**", fontsize=9.6, dy=-0.006)
    axF.legend(handles=_make_legend_handles(colors["slow_veh"], colors["slow_trt"]),
               loc="upper left", bbox_to_anchor=(0.01, 0.99), frameon=False, fontsize=9.4, handletextpad=0.35, labelspacing=0.4)
    _panel_label(fig, axF, "F")

    # Panel G
    axG = fig.add_axes([col_x[2], row_y[1], col_w, row_h])
    _draw_box_scatter(
        axG, four_pos,
        [data["G_neg_veh"], data["G_neg_trt"], data["G_pos_veh"], data["G_pos_trt"]],
        [colors["fast_veh"], colors["fast_trt"], colors["fast_veh"], colors["fast_trt"]],
        ylim=(0.0, 2.05), box_width=0.32, point_size=30, seed_base=701,
    )
    axG.set_xlim(0.45, 2.38)
    _style_axis(
        axG, ylim=(0.0, 2.05), yticks=[0.0, 0.5, 1.0, 1.5, 2.0],
        xticks=four_xticks, xticklabels=["无抑制", "有抑制"],
        ylabel="快态驻留时长 (s)", title="主通道 S1",
    )
    axG.legend(handles=_make_legend_handles(colors["fast_veh"], colors["fast_trt"]),
               loc="upper left", bbox_to_anchor=(0.01, 0.99), frameon=False, fontsize=9.4, handletextpad=0.35, labelspacing=0.4)
    _panel_label(fig, axG, "G")

    # Panel H
    axH = fig.add_axes([col_x[3], row_y[1], col_w, row_h])
    _draw_box_scatter(
        axH, four_pos,
        [data["H_neg_veh"], data["H_neg_trt"], data["H_pos_veh"], data["H_pos_trt"]],
        [colors["slow_veh"], colors["slow_trt"], colors["slow_veh"], colors["slow_trt"]],
        ylim=(0.0, 2.05), box_width=0.32, point_size=30, seed_base=801,
    )
    axH.set_xlim(0.45, 2.38)
    _style_axis(
        axH, ylim=(0.0, 2.05), yticks=[0.0, 0.5, 1.0, 1.5, 2.0],
        xticks=four_xticks, xticklabels=["无抑制", "有抑制"],
        ylabel="慢态驻留时长 (s)", title="主通道 S1",
    )
    axH.legend(handles=_make_legend_handles(colors["slow_veh"], colors["slow_trt"]),
               loc="upper left", bbox_to_anchor=(0.01, 0.99), frameon=False, fontsize=9.4, handletextpad=0.35, labelspacing=0.4)
    _panel_label(fig, axH, "H")

    # Helper positions for 2-box panels (I-L)
    two_pos = [0.76, 1.44]

    # Panel I
    axI = fig.add_axes([col_x[0], row_y[2], col_w, row_h])
    _draw_box_scatter(
        axI, two_pos, [data["I_veh"], data["I_trt"]],
        [colors["fast_veh"], colors["fast_trt"]],
        ylim=(0.0, 1.03), box_width=0.48, point_size=48, seed_base=901,
    )
    axI.set_xlim(0.25, 1.95)
    _style_axis(
        axI, ylim=(0.0, 1.03), yticks=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
        ylabel="快态占比", title="基准通道 M0",
    )
    axI.legend(handles=_make_legend_handles(colors["fast_veh"], colors["fast_trt"]),
               loc="lower left", bbox_to_anchor=(0.01, 0.08), frameon=False, fontsize=9.4, handletextpad=0.35, labelspacing=0.4)
    _panel_label(fig, axI, "I")

    # Panel J
    axJ = fig.add_axes([col_x[1], row_y[2], col_w, row_h])
    _draw_box_scatter(
        axJ, two_pos, [data["J_veh"], data["J_trt"]],
        [colors["slow_veh"], colors["slow_trt"]],
        ylim=(0.0, 1.03), box_width=0.48, point_size=48, seed_base=1001,
    )
    axJ.set_xlim(0.25, 1.95)
    _style_axis(
        axJ, ylim=(0.0, 1.03), yticks=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
        ylabel="慢态占比", title="基准通道 M0",
    )
    axJ.legend(handles=_make_legend_handles(colors["slow_veh"], colors["slow_trt"]),
               loc="upper left", bbox_to_anchor=(0.01, 0.99), frameon=False, fontsize=9.4, handletextpad=0.35, labelspacing=0.4)
    _panel_label(fig, axJ, "J")

    # Panel K
    axK = fig.add_axes([col_x[2], row_y[2], col_w, row_h])
    _draw_box_scatter(
        axK, two_pos, [data["K_veh"], data["K_trt"]],
        [colors["fast_veh"], colors["fast_trt"]],
        ylim=(0.0, 2.05), box_width=0.48, point_size=48, seed_base=1101,
    )
    axK.set_xlim(0.25, 1.95)
    _style_axis(
        axK, ylim=(0.0, 2.05), yticks=[0.0, 0.5, 1.0, 1.5, 2.0],
        ylabel="快态驻留时长 (s)", title="基准通道 M0",
    )
    axK.legend(handles=_make_legend_handles(colors["fast_veh"], colors["fast_trt"]),
               loc="upper left", bbox_to_anchor=(0.01, 0.99), frameon=False, fontsize=9.4, handletextpad=0.35, labelspacing=0.4)
    _panel_label(fig, axK, "K")

    # Panel L
    axL = fig.add_axes([col_x[3], row_y[2], col_w, row_h])
    _draw_box_scatter(
        axL, two_pos, [data["L_veh"], data["L_trt"]],
        [colors["slow_veh"], colors["slow_trt"]],
        ylim=(0.0, 2.05), box_width=0.48, point_size=48, seed_base=1201,
    )
    axL.set_xlim(0.25, 1.95)
    _style_axis(
        axL, ylim=(0.0, 2.05), yticks=[0.0, 0.5, 1.0, 1.5, 2.0],
        ylabel="慢态驻留时长 (s)", title="基准通道 M0",
    )
    axL.legend(handles=_make_legend_handles(colors["slow_veh"], colors["slow_trt"]),
               loc="upper left", bbox_to_anchor=(0.01, 0.99), frameon=False, fontsize=9.4, handletextpad=0.35, labelspacing=0.4)
    _panel_label(fig, axL, "L")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
