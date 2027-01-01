import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle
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


def _lighten(color: str, amount: float = 0.62) -> str:
    rgb = np.array(mcolors.to_rgb(color))
    mixed = rgb + (1.0 - rgb) * amount
    return mcolors.to_hex(np.clip(mixed, 0.0, 1.0))


def _resolve_colors():
    recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if recolor:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        b_dk = pal[0]
        b_lt = _lighten(b_dk, 0.58)
        b_alt = pal[2]
        o_dk = pal[1]
        o_lt = _lighten(o_dk, 0.58)
        o_alt = pal[3]
        diag_fast = pal[0]
        diag_slow = pal[1]
        b_line_lt = _lighten(b_dk, 0.42)
        o_line_lt = _lighten(o_dk, 0.42)
        return {
            "b_lt": b_lt,
            "b_dk": b_dk,
            "b_alt": b_alt,
            "o_lt": o_lt,
            "o_dk": o_dk,
            "o_alt": o_alt,
            "diag_fast": diag_fast,
            "diag_slow": diag_slow,
            "b_line_lt": b_line_lt,
            "o_line_lt": o_line_lt,
        }
    return {
        "b_lt": "#CDD5EE",
        "b_dk": "#4F62B8",
        "b_alt": "#AD45A3",
        "o_lt": "#FDE1BA",
        "o_dk": "#F79009",
        "o_alt": "#F23B24",
        "diag_fast": "#5A65B8",
        "diag_slow": "#F9AE1E",
        "b_line_lt": "#96A8DC",
        "o_line_lt": "#F9CC8D",
    }


def _jitter_positions(x_center: float, vals: np.ndarray, rng: np.random.Generator, spread: float = 0.14):
    """Deterministic beeswarm-like horizontal offsets matching reference density."""
    n = len(vals)
    if n <= 1:
        return np.full(n, x_center)
    order = np.argsort(vals)
    offsets = np.zeros(n)
    span = max(float(vals.max() - vals.min()), 1e-6)
    bin_h = span / 9.0
    placed = []
    for idx in order:
        y = vals[idx]
        neighbors = [off for (py, off) in placed if abs(py - y) < bin_h]
        if not neighbors:
            off = rng.uniform(-0.04, 0.04)
        else:
            # Try evenly spaced candidate slots inside [-spread, spread]
            cands = np.linspace(-spread, spread, 9)
            rng.shuffle(cands)
            off = max(cands, key=lambda c: min(abs(c - nb) for nb in neighbors))
        offsets[idx] = off
        placed.append((y, off))
    return x_center + offsets


def _draw_box_group(ax, positions, data_list, colors, rng, width=0.52, whis=1.5, dot_size=28, show_mean=True):
    bp = ax.boxplot(
        data_list,
        positions=positions,
        widths=width,
        patch_artist=True,
        showfliers=False,
        showmeans=show_mean,
        whis=whis,
        zorder=2,
        boxprops=dict(edgecolor="#1A1A1A", linewidth=1.15),
        whiskerprops=dict(color="#1A1A1A", linewidth=1.1),
        capprops=dict(color="#1A1A1A", linewidth=1.1),
        medianprops=dict(color="#1A1A1A", linewidth=1.25),
        meanprops=dict(
            marker="+",
            markeredgecolor="#1A1A1A",
            markerfacecolor="#1A1A1A",
            markersize=5.6,
            markeredgewidth=1.15,
        ),
    )
    for patch, col in zip(bp["boxes"], colors):
        patch.set_facecolor(col)
        patch.set_alpha(0.95)
    for med in bp["medians"]:
        med.set_zorder(3)
    for mn in bp["means"]:
        mn.set_zorder(3)
    for pos, arr, col in zip(positions, data_list, colors):
        arr = np.asarray(arr, dtype=float)
        xs = _jitter_positions(pos, arr, rng, spread=width * 0.28)
        ax.scatter(
            xs,
            arr,
            s=dot_size,
            facecolor=col,
            edgecolor="#1A1A1A",
            linewidths=0.8,
            alpha=0.92,
            zorder=4,
            clip_on=False,
        )


def _sig_bar(ax, x1, x2, y, label, lw=1.7, fontsize=10.5, dy_text=0.0):
    ax.plot([x1, x2], [y, y], color="#111111", linewidth=lw, solid_capstyle="butt", zorder=5, clip_on=False)
    ax.text(
        0.5 * (x1 + x2),
        y + dy_text,
        label,
        ha="center",
        va="bottom",
        fontsize=fontsize,
        fontweight="bold",
        color="#111111",
        zorder=6,
        clip_on=False,
    )


def _ptx_banner(ax, x1, x2, y, h, text="+干预"):
    rect = Rectangle(
        (x1, y),
        x2 - x1,
        h,
        facecolor="#EAEAEA",
        edgecolor="none",
        zorder=1,
    )
    ax.add_patch(rect)
    ax.text(
        0.5 * (x1 + x2),
        y + 0.5 * h,
        text,
        ha="center",
        va="center",
        fontsize=10.5,
        color="#222222",
        zorder=2,
    )


def _draw_state_diagram(ax, c_fast, c_slow, emphasize="fast_to_slow"):
    """Draw the 2-state transition inset diagram in axes-fraction coordinates."""
    # Center-top-right of panel A / B
    cx1, cx2, cy = 0.61, 0.87, 0.99
    r_x = 0.096
    # Circle aspect compensation because axes are nearly square
    bbox = ax.get_position()
    fig = ax.figure
    w_in = bbox.width * fig.get_figwidth()
    h_in = bbox.height * fig.get_figheight()
    r_y = r_x * (w_in / max(h_in, 1e-6))

    from matplotlib.patches import Ellipse

    fast_e = Ellipse((cx1, cy), 2 * r_x, 2 * r_y, facecolor=c_fast, edgecolor="none",
                     transform=ax.transAxes, clip_on=False, zorder=8)
    slow_e = Ellipse((cx2, cy), 2 * r_x, 2 * r_y, facecolor=c_slow, edgecolor="none",
                     transform=ax.transAxes, clip_on=False, zorder=8)
    ax.add_patch(fast_e)
    ax.add_patch(slow_e)
    ax.text(cx1, cy, "快态", ha="center", va="center", fontsize=9.8, fontweight="bold",
            color="#FFFFFF", transform=ax.transAxes, clip_on=False, zorder=9)
    ax.text(cx2, cy, "慢态", ha="center", va="center", fontsize=9.8, fontweight="bold",
            color="#1A1A1A", transform=ax.transAxes, clip_on=False, zorder=9)

    col_top = "#111111" if emphasize == "fast_to_slow" else "#A2A2A2"
    col_bot = "#111111" if emphasize == "slow_to_fast" else "#A2A2A2"
    lw_top = 1.6 if emphasize == "fast_to_slow" else 1.35
    lw_bot = 1.6 if emphasize == "slow_to_fast" else 1.35

    arr_top = FancyArrowPatch(
        (cx1 + 0.025, cy + r_y * 0.95),
        (cx2 - 0.025, cy + r_y * 0.95),
        connectionstyle="arc3,rad=-0.42",
        arrowstyle="-|>,head_length=4.0,head_width=2.5",
        color=col_top,
        linewidth=lw_top,
        transform=ax.transAxes,
        clip_on=False,
        zorder=7,
    )
    arr_bot = FancyArrowPatch(
        (cx2 - 0.025, cy - r_y * 0.95),
        (cx1 + 0.025, cy - r_y * 0.95),
        connectionstyle="arc3,rad=-0.42",
        arrowstyle="-|>,head_length=4.0,head_width=2.5",
        color=col_bot,
        linewidth=lw_bot,
        transform=ax.transAxes,
        clip_on=False,
        zorder=7,
    )
    # Self-loops on left and right
    loop_l = FancyArrowPatch(
        (cx1 - r_x * 0.95, cy + r_y * 0.56),
        (cx1 - r_x * 0.95, cy - r_y * 0.56),
        connectionstyle="arc3,rad=2.15",
        arrowstyle="-|>,head_length=3.4,head_width=2.1",
        color="#A2A2A2",
        linewidth=1.2,
        transform=ax.transAxes,
        clip_on=False,
        zorder=7,
    )
    loop_r = FancyArrowPatch(
        (cx2 + r_x * 0.95, cy + r_y * 0.56),
        (cx2 + r_x * 0.95, cy - r_y * 0.56),
        connectionstyle="arc3,rad=-2.15",
        arrowstyle="-|>,head_length=3.4,head_width=2.1",
        color="#A2A2A2",
        linewidth=1.2,
        transform=ax.transAxes,
        clip_on=False,
        zorder=7,
    )
    for a in (arr_top, arr_bot, loop_l, loop_r):
        ax.add_patch(a)


def _style_axes(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.45)
    ax.spines["bottom"].set_linewidth(1.45)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")
    ax.tick_params(axis="both", which="major", direction="out", length=5.2, width=1.45, labelsize=11.2, colors="#111111")
    ax.set_facecolor("#FFFFFF")


def _legend_handles(labels, colors):
    return [
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=c,
            markeredgecolor="#1A1A1A",
            markeredgewidth=0.95,
            markersize=7.8,
            label=lbl,
        )
        for lbl, c in zip(labels, colors)
    ]


def build_figure():
    C = _resolve_colors()
    rng = np.random.default_rng(2026)

    # Exact aspect ratio matching reference (1652 x 3338 -> AR = 0.4949)
    fig, axes = plt.subplots(4, 2, figsize=(8.0, 16.16), facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.118, right=0.975, top=0.962, bottom=0.042, wspace=0.33, hspace=0.31)

    # -------------------- Synthetic data matching reference distributions --------------------
    # Panel A: k (快态 -> 慢态) at 1200
    a_ctrl = np.array([
        0.011, 0.015, 0.018, 0.019, 0.020, 0.021, 0.022, 0.022,
        0.023, 0.025, 0.026, 0.027, 0.028, 0.029, 0.030, 0.032,
        0.033, 0.034, 0.037, 0.042, 0.048, 0.068, 0.083, 0.100,
    ])
    a_stim = np.array([0.044, 0.061, 0.065, 0.080, 0.088, 0.090, 0.094, 0.096, 0.111])
    a_ctrl_p = np.array([0.013, 0.021, 0.031, 0.033, 0.034])
    a_stim_p = np.array([0.026, 0.027, 0.028, 0.033, 0.039, 0.042, 0.046])

    # Panel B: k (慢态 -> 快态) at 1200
    b_ctrl = np.array([
        0.003, 0.004, 0.005, 0.006, 0.008, 0.009, 0.010, 0.011,
        0.012, 0.013, 0.014, 0.015, 0.015, 0.016, 0.016, 0.017,
        0.018, 0.019, 0.020, 0.021, 0.024, 0.025, 0.028, 0.055,
    ])
    b_stim = np.array([0.008, 0.014, 0.016, 0.023, 0.029, 0.036, 0.041, 0.042, 0.048])
    b_ctrl_p = np.array([0.018, 0.026, 0.047, 0.057, 0.064])
    b_stim_p = np.array([0.029, 0.031, 0.032, 0.047, 0.050, 0.058, 0.065])

    # Panel C: 快态驻留时长 (s) at 1200 (5 groups)
    c_ctrl = np.array([
        0.185, 0.188, 0.195, 0.200, 0.205, 0.212, 0.220, 0.238,
        0.250, 0.268, 0.295, 0.305, 0.312, 0.320, 0.335, 0.350,
        0.362, 0.368, 0.380, 0.402, 0.405, 0.485,
    ])
    c_stim = np.array([0.151, 0.168, 0.172, 0.180, 0.186, 0.198, 0.202, 0.212, 0.218, 0.228, 0.240, 0.252])
    c_blk = np.array([0.232, 0.264, 0.278, 0.285, 0.320, 0.340, 0.365, 0.378, 0.402, 0.460, 0.468, 0.518])
    c_ctrl_p = np.array([0.336, 0.348, 0.366, 0.456, 0.470])
    c_stim_p = np.array([0.268, 0.282, 0.288, 0.295, 0.300, 0.305, 0.398])

    # Panel D: 慢态驻留时长 (s) at 1200 (5 groups)
    d_ctrl = np.array([
        0.41, 0.42, 0.52, 0.60, 0.63, 0.65, 0.66, 0.70,
        0.74, 0.78, 0.80, 0.82, 0.86, 0.90, 0.93, 0.98,
        1.05, 1.15, 1.18, 1.41, 1.66, 1.70,
    ])
    d_stim = np.array([0.60, 0.65, 0.68, 0.72, 0.76, 0.78, 0.81, 0.85, 0.88, 0.91])
    d_blk = np.array([0.47, 0.48, 0.49, 0.51, 0.53, 0.56, 0.59, 0.64, 0.73, 0.86])
    d_ctrl_p = np.array([0.39, 0.40, 0.41, 0.52, 0.60])
    d_stim_p = np.array([0.34, 0.37, 0.39, 0.42, 0.47, 0.49, 0.57])

    # Panel E: 快态驻留时长 (s) across 100 / 300 / 1200
    e_100_c = np.array([0.256, 0.302, 0.335, 0.356, 0.460, 0.478, 0.492])
    e_100_s = np.array([0.264, 0.308, 0.312, 0.320, 0.326, 0.348, 0.356, 0.362])
    e_300_c = np.array([0.215, 0.280, 0.288, 0.295, 0.315, 0.355, 0.368, 0.542])
    e_300_s = np.array([0.130, 0.208, 0.238, 0.242, 0.378, 0.405])

    # Panel F: 慢态驻留时长 (s) across 100 / 300 / 1200
    f_100_c = np.array([0.35, 0.40, 0.48, 0.56, 0.68, 0.72, 0.83])
    f_100_s = np.array([0.38, 0.42, 0.45, 0.46, 0.49, 0.52, 0.54, 0.56])
    f_300_c = np.array([0.42, 0.45, 0.52, 0.57, 0.67, 0.89, 1.11])
    f_300_s = np.array([0.21, 0.48, 0.51, 0.65, 0.71, 0.81, 0.89, 1.08])

    # -------------------- Panel A --------------------
    ax = axes[0, 0]
    _style_axes(ax)
    pos_ab = [0.75, 1.55, 2.95, 3.75]
    _draw_box_group(ax, pos_ab, [a_ctrl, a_stim, a_ctrl_p, a_stim_p],
                    [C["b_lt"], C["b_dk"], C["b_lt"], C["b_dk"]], rng, width=0.56, whis=1.5)
    _ptx_banner(ax, 2.55, 4.15, 0.056, 0.015, "+干预")
    _sig_bar(ax, 0.75, 1.55, 0.118, "****", fontsize=11.2, dy_text=0.0002)
    _sig_bar(ax, 1.55, 3.75, 0.112, "***", fontsize=11.2, dy_text=0.0002)
    _sig_bar(ax, 1.55, 2.95, 0.125, "***", fontsize=11.2, dy_text=0.0002)
    ax.set_xlim(0.18, 4.30)
    ax.set_ylim(0.00, 0.15)
    ax.set_yticks([0.00, 0.05, 0.10, 0.15])
    ax.set_xticks([2.25])
    ax.set_xticklabels(["1200"])
    ax.set_ylabel(r"$k$ (快态 $\rightarrow$ 慢态)", fontsize=12.0, labelpad=6)
    ax.set_xlabel("输入载荷 (au)", fontsize=11.5, labelpad=4)
    ax.legend(handles=_legend_handles(["对照组", "激励组"], [C["b_lt"], C["b_dk"]]),
              loc="upper left", bbox_to_anchor=(-0.01, 1.10), frameon=False, fontsize=10.5,
              handletextpad=0.35, labelspacing=0.38, borderaxespad=0.1)
    _draw_state_diagram(ax, C["diag_fast"], C["diag_slow"], emphasize="fast_to_slow")

    # -------------------- Panel B --------------------
    ax = axes[0, 1]
    _style_axes(ax)
    _draw_box_group(ax, pos_ab, [b_ctrl, b_stim, b_ctrl_p, b_stim_p],
                    [C["o_lt"], C["o_dk"], C["o_lt"], C["o_dk"]], rng, width=0.56, whis=(0, 100))
    _ptx_banner(ax, 2.55, 4.15, 0.072, 0.015, "+干预")
    _sig_bar(ax, 0.75, 2.95, 0.098, "**", fontsize=11.2, dy_text=0.0002)
    _sig_bar(ax, 0.75, 3.75, 0.111, "***", fontsize=11.2, dy_text=0.0002)
    ax.set_xlim(0.18, 4.30)
    ax.set_ylim(0.00, 0.15)
    ax.set_yticks([0.00, 0.05, 0.10, 0.15])
    ax.set_xticks([2.25])
    ax.set_xticklabels(["1200"])
    ax.set_ylabel(r"$k$ (慢态 $\rightarrow$ 快态)", fontsize=12.0, labelpad=6)
    ax.set_xlabel("输入载荷 (au)", fontsize=11.5, labelpad=4)
    ax.legend(handles=_legend_handles(["对照组", "激励组"], [C["o_lt"], C["o_dk"]]),
              loc="upper left", bbox_to_anchor=(-0.01, 1.10), frameon=False, fontsize=10.5,
              handletextpad=0.35, labelspacing=0.38, borderaxespad=0.1)
    _draw_state_diagram(ax, C["diag_fast"], C["diag_slow"], emphasize="slow_to_fast")

    # -------------------- Panel C --------------------
    ax = axes[1, 0]
    _style_axes(ax)
    pos_cd = [0.68, 1.38, 2.08, 3.12, 3.82]
    _draw_box_group(ax, pos_cd, [c_ctrl, c_stim, c_blk, c_ctrl_p, c_stim_p],
                    [C["b_lt"], C["b_dk"], C["b_alt"], C["b_lt"], C["b_dk"]], rng, width=0.46, whis=(0, 100))
    _ptx_banner(ax, 2.75, 4.18, 0.484, 0.036, "+干预")
    _sig_bar(ax, 0.68, 1.38, 0.515, "**", fontsize=10.6, dy_text=-0.003)
    _sig_bar(ax, 1.38, 2.08, 0.538, "****", fontsize=10.6, dy_text=-0.003)
    _sig_bar(ax, 3.12, 3.82, 0.538, "**", fontsize=10.6, dy_text=-0.003)
    _sig_bar(ax, 1.38, 3.82, 0.564, "****", fontsize=10.6, dy_text=-0.003)
    _sig_bar(ax, 0.68, 3.12, 0.591, "**", fontsize=10.6, dy_text=-0.003)
    _sig_bar(ax, 1.38, 3.12, 0.618, "**", fontsize=10.6, dy_text=-0.003)
    ax.set_xlim(0.20, 4.30)
    ax.set_ylim(0.00, 0.652)
    ax.set_yticks([0.0, 0.2, 0.4, 0.6])
    ax.set_xticks([2.25])
    ax.set_xticklabels(["1200"])
    ax.set_ylabel("快态驻留时长 (s)", fontsize=12.0, labelpad=6)
    ax.set_xlabel("输入载荷 (au)", fontsize=11.5, labelpad=4)
    ax.legend(handles=_legend_handles(["对照组", "激励组", "阻断组"], [C["b_lt"], C["b_dk"], C["b_alt"]]),
              loc="lower right", bbox_to_anchor=(0.98, 0.02), frameon=False, fontsize=10.4,
              handletextpad=0.35, labelspacing=0.45)

    # -------------------- Panel D --------------------
    ax = axes[1, 1]
    _style_axes(ax)
    _draw_box_group(ax, pos_cd, [d_ctrl, d_stim, d_blk, d_ctrl_p, d_stim_p],
                    [C["o_lt"], C["o_dk"], C["o_alt"], C["o_lt"], C["o_dk"]], rng, width=0.46, whis=(0, 100))
    _ptx_banner(ax, 2.75, 4.18, 0.65, 0.14, "+干预")
    _sig_bar(ax, 1.38, 3.82, 1.69, "***", fontsize=10.8, dy_text=-0.005)
    _sig_bar(ax, 0.68, 2.08, 1.78, "*", fontsize=10.8, dy_text=-0.005)
    _sig_bar(ax, 0.68, 3.12, 1.87, "***", fontsize=10.8, dy_text=-0.005)
    _sig_bar(ax, 0.68, 3.82, 1.96, "***", fontsize=10.8, dy_text=-0.005)
    ax.set_xlim(0.20, 4.30)
    ax.set_ylim(0.00, 2.08)
    ax.set_yticks([0.0, 0.5, 1.0, 1.5, 2.0])
    ax.set_xticks([2.25])
    ax.set_xticklabels(["1200"])
    ax.set_ylabel("慢态驻留时长 (s)", fontsize=12.0, labelpad=6)
    ax.set_xlabel("输入载荷 (au)", fontsize=11.5, labelpad=4)
    ax.legend(handles=_legend_handles(["对照组", "激励组", "阻断组"], [C["o_lt"], C["o_dk"], C["o_alt"]]),
              loc="upper right", bbox_to_anchor=(0.98, 0.80), frameon=False, fontsize=10.4,
              handletextpad=0.35, labelspacing=0.45)

    # -------------------- Panel E --------------------
    ax = axes[2, 0]
    _style_axes(ax)
    pos_ef = [0.72, 1.28, 2.02, 2.58, 3.32, 3.88]
    e_data = [e_100_c, e_100_s, e_300_c, e_300_s, c_ctrl, c_stim]
    _draw_box_group(ax, pos_ef, e_data,
                    [C["b_lt"], C["b_dk"]] * 3, rng, width=0.42, whis=1.5)
    _sig_bar(ax, 3.32, 3.88, 0.505, "**", fontsize=10.8, dy_text=-0.001)
    _sig_bar(ax, 1.28, 3.88, 0.562, "**", fontsize=10.8, dy_text=-0.001)
    ax.set_xlim(0.26, 4.34)
    ax.set_ylim(0.00, 0.61)
    ax.set_yticks([0.0, 0.2, 0.4, 0.6])
    ax.set_xticks([1.0, 2.3, 3.6])
    ax.set_xticklabels(["100", "300", "1200"])
    ax.set_ylabel("快态驻留时长 (s)", fontsize=12.0, labelpad=6)
    ax.set_xlabel("输入载荷 (au)", fontsize=11.5, labelpad=4)
    ax.legend(handles=_legend_handles(["对照组", "激励组"], [C["b_lt"], C["b_dk"]]),
              loc="lower left", bbox_to_anchor=(0.01, 0.03), frameon=False, fontsize=10.4,
              handletextpad=0.35, labelspacing=0.42)

    # -------------------- Panel F --------------------
    ax = axes[2, 1]
    _style_axes(ax)
    f_data = [f_100_c, f_100_s, f_300_c, f_300_s, d_ctrl, d_stim]
    _draw_box_group(ax, pos_ef, f_data,
                    [C["o_lt"], C["o_dk"]] * 3, rng, width=0.42, whis=(0, 100))
    _sig_bar(ax, 0.72, 3.32, 1.78, "*", fontsize=11.5, dy_text=-0.004)
    ax.set_xlim(0.26, 4.34)
    ax.set_ylim(0.00, 2.02)
    ax.set_yticks([0.0, 0.5, 1.0, 1.5, 2.0])
    ax.set_xticks([1.0, 2.3, 3.6])
    ax.set_xticklabels(["100", "300", "1200"])
    ax.set_ylabel("慢态驻留时长 (s)", fontsize=12.0, labelpad=6)
    ax.set_xlabel("输入载荷 (au)", fontsize=11.5, labelpad=4)
    ax.legend(handles=_legend_handles(["对照组", "激励组"], [C["o_lt"], C["o_dk"]]),
              loc="upper left", bbox_to_anchor=(0.02, 0.84), frameon=False, fontsize=10.4,
              handletextpad=0.35, labelspacing=0.42)

    # -------------------- Panel G (Mean ± SEM of E) --------------------
    ax = axes[3, 0]
    _style_axes(ax)
    xs = np.array([1.0, 2.0, 3.0])
    g_c_groups = [e_100_c, e_300_c, c_ctrl]
    g_s_groups = [e_100_s, e_300_s, c_stim]
    g_c_m = [np.mean(a) for a in g_c_groups]
    g_c_se = [np.std(a, ddof=1) / np.sqrt(len(a)) for a in g_c_groups]
    g_s_m = [np.mean(a) for a in g_s_groups]
    g_s_se = [np.std(a, ddof=1) / np.sqrt(len(a)) for a in g_s_groups]

    ax.errorbar(xs, g_c_m, yerr=g_c_se, fmt="o-", color=C["b_line_lt"], ecolor=C["b_line_lt"],
                markersize=11.5, linewidth=2.6, elinewidth=1.8, capsize=8.0, capthick=1.8,
                alpha=0.80, markeredgecolor="none", zorder=3)
    ax.errorbar(xs, g_s_m, yerr=g_s_se, fmt="o-", color=C["b_dk"], ecolor=C["b_dk"],
                markersize=11.5, linewidth=2.6, elinewidth=1.8, capsize=8.0, capthick=1.8,
                alpha=0.88, markeredgecolor="none", zorder=4)
    ax.set_xlim(0.32, 3.68)
    ax.set_ylim(0.00, 0.52)
    ax.set_yticks([0.0, 0.1, 0.2, 0.3, 0.4, 0.5])
    ax.set_xticks(xs)
    ax.set_xticklabels(["100", "300", "1200"])
    ax.set_ylabel("快态驻留时长 (s)", fontsize=12.0, labelpad=6)
    ax.set_xlabel("输入载荷 (au)", fontsize=11.5, labelpad=4)
    ax.legend(handles=_legend_handles(["对照组", "激励组"], [C["b_lt"], C["b_dk"]]),
              loc="lower left", bbox_to_anchor=(0.01, 0.03), frameon=False, fontsize=10.4,
              handletextpad=0.35, labelspacing=0.42)

    # -------------------- Panel H (Mean ± SEM of F) --------------------
    ax = axes[3, 1]
    _style_axes(ax)
    h_c_groups = [f_100_c, f_300_c, d_ctrl]
    h_s_groups = [f_100_s, f_300_s, d_stim]
    h_c_m = [np.mean(a) for a in h_c_groups]
    h_c_se = [np.std(a, ddof=1) / np.sqrt(len(a)) for a in h_c_groups]
    h_s_m = [np.mean(a) for a in h_s_groups]
    h_s_se = [np.std(a, ddof=1) / np.sqrt(len(a)) for a in h_s_groups]

    ax.errorbar(xs, h_c_m, yerr=h_c_se, fmt="o-", color=C["o_line_lt"], ecolor=C["o_line_lt"],
                markersize=11.5, linewidth=2.6, elinewidth=1.8, capsize=8.0, capthick=1.8,
                alpha=0.85, markeredgecolor="none", zorder=3)
    ax.errorbar(xs, h_s_m, yerr=h_s_se, fmt="o-", color=C["o_dk"], ecolor=C["o_dk"],
                markersize=11.5, linewidth=2.6, elinewidth=1.8, capsize=8.0, capthick=1.8,
                alpha=0.92, markeredgecolor="none", zorder=4)
    ax.set_xlim(0.32, 3.68)
    ax.set_ylim(0.00, 1.52)
    ax.set_yticks([0.0, 0.5, 1.0, 1.5])
    ax.set_xticks(xs)
    ax.set_xticklabels(["100", "300", "1200"])
    ax.set_ylabel("慢态驻留时长 (s)", fontsize=12.0, labelpad=6)
    ax.set_xlabel("输入载荷 (au)", fontsize=11.5, labelpad=4)
    ax.legend(handles=_legend_handles(["对照组", "激励组"], [C["o_lt"], C["o_dk"]]),
              loc="lower left", bbox_to_anchor=(0.01, 0.03), frameon=False, fontsize=10.4,
              handletextpad=0.35, labelspacing=0.42)

    # -------------------- Panel Labels A–H --------------------
    labels = ["A", "B", "C", "D", "E", "F", "G", "H"]
    for idx, (ax, lbl) in enumerate(zip(axes.flat, labels)):
        y_off = 1.05 if idx >= 2 else 1.04
        ax.text(
            -0.23,
            y_off,
            lbl,
            transform=ax.transAxes,
            fontsize=17.5,
            fontweight="bold",
            color="#111111",
            ha="left",
            va="bottom",
            clip_on=False,
        )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
