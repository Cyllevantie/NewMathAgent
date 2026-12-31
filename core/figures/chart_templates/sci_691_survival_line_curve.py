# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.lines import Line2D
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return 3 row palettes matching original Nat Med Fig. 1 or active recolor env."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        base = list(get_palette("auto"))
        while len(base) < 8:
            base = base + base
        return {
            "row1": [base[0], base[1], base[2]],
            "row2": [base[3 % len(base)], base[4 % len(base)]],
            "row3": [base[5 % len(base)], base[6 % len(base)], base[7 % len(base)]],
        }
    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        xs = [0.12, 0.38, 0.62, 0.85, 0.25, 0.50, 0.72, 0.92]
        cols = [matplotlib.colors.to_hex(cm(v)) for v in xs]
        return {
            "row1": [cols[0], cols[1], cols[2]],
            "row2": [cols[3], cols[4]],
            "row3": [cols[5], cols[6], cols[7]],
        }
    return {
        "row1": ["#346470", "#6E1D55", "#01AED8"],
        "row2": ["#459096", "#235459"],
        "row3": ["#5E4981", "#73AB6A", "#DE8ABB"],
    }


def _build_km_curve(seed, anchors, n_events_hint, n_censors, drop_end=None):
    """Build deterministic Kaplan-Meier step curve passing through (t, pct) anchors.

    anchors: list of (t, y) tuples in increasing t order, starting at (0.0, 100.0).
    drop_end: optional (t_drop, y_after) for late tail drop (e.g. small cohort event).
    """
    rng = np.random.default_rng(seed)
    ts = [0.0]
    ys = [100.0]
    for i in range(len(anchors) - 1):
        t0, y0 = anchors[i]
        t1, y1 = anchors[i + 1]
        dy = y0 - y1
        if dy <= 1e-6:
            ts.append(t1)
            ys.append(y1)
            continue
        # Distribute steps proportional to drop magnitude, capped realistically
        k = max(2, int(round(dy * n_events_hint / 14.0)))
        step_ts = np.sort(rng.uniform(t0 + 0.01 * (t1 - t0), t1 - 0.01 * (t1 - t0), size=k))
        weights = rng.exponential(scale=1.0, size=k)
        weights = weights / weights.sum() * dy
        cur_y = y0
        for st, dw in zip(step_ts, weights):
            cur_y = max(y1, cur_y - dw)
            ts.append(float(st))
            ys.append(float(cur_y))
        ts.append(float(t1))
        ys.append(float(y1))

    if drop_end is not None:
        t_drop, y_after = drop_end
        if t_drop > ts[-1]:
            ts.append(float(t_drop))
            ys.append(float(ys[-1]))
        ts.append(float(t_drop))
        ys.append(float(y_after))
        if y_after > 0.5:
            ts.append(float(t_drop + 0.14))
            ys.append(float(y_after))

    t_arr = np.array(ts)
    y_arr = np.array(ys)

    # Censor times distributed smoothly across active follow-up range
    t_max = t_arr[-1]
    if drop_end is not None and drop_end[1] == 0.0:
        t_max = drop_end[0] - 0.05
    if n_censors > 0 and t_max > 0.25:
        u = rng.beta(1.5, 1.35, size=n_censors)
        ct = np.sort(0.18 + u * (t_max - 0.20))
        # Map censor time to post-step survival value
        idx = np.searchsorted(t_arr, ct, side="right") - 1
        idx = np.clip(idx, 0, len(y_arr) - 1)
        cy = y_arr[idx]
    else:
        ct = np.array([])
        cy = np.array([])

    return t_arr, y_arr, ct, cy


def _draw_panel(ax_main, ax_risk, label, ylabel, p_text, p_pos, curves, labels, colors, risk_rows, annotations):
    # Reference vertical dashed lines at 3 and 5 years
    for xv in (3, 5):
        ax_main.axvline(xv, color="#BEBEBE", linestyle=(0, (3.2, 2.5)), linewidth=0.82, zorder=1)

    # Curves + censor ticks
    for (t_arr, y_arr, ct, cy), col in zip(curves, colors):
        ax_main.step(t_arr, y_arr, where="post", color=col, linewidth=1.18, zorder=3)
        if len(ct) > 0:
            ax_main.plot(
                ct, cy, linestyle="None", marker="|", color=col,
                markersize=4.1, markeredgewidth=0.68, zorder=4,
            )

    # Landmark annotations (numbers at 3y / 5y)
    for txt, x, y, col, ha, va in annotations:
        ax_main.text(
            x, y, txt, color=col, fontsize=8.0,
            ha=ha, va=va, fontweight="normal", zorder=5,
        )

    # P-value text
    if p_text:
        px, py, pha, pva = p_pos
        ax_main.text(px, py, p_text, fontsize=8.2, color="#1A1A1A", ha=pha, va=pva, zorder=5)

    # Axes styling
    ax_main.set_xlim(-0.18, 6.28)
    ax_main.set_ylim(-2.0, 102.5)
    ax_main.set_xticks([0, 1, 2, 3, 4, 5, 6])
    ax_main.set_yticks([0, 20, 40, 60, 80, 100])
    ax_main.tick_params(axis="both", which="major", labelsize=9.0, length=3.8, width=0.85, color="#222222", direction="out", pad=3.2)
    ax_main.spines["top"].set_visible(False)
    ax_main.spines["right"].set_visible(False)
    ax_main.spines["left"].set_linewidth(0.88)
    ax_main.spines["bottom"].set_linewidth(0.88)
    ax_main.spines["left"].set_color("#222222")
    ax_main.spines["bottom"].set_color("#222222")
    ax_main.set_ylabel(ylabel, fontsize=9.8, color="#1A1A1A", labelpad=5.0)
    ax_main.set_xlabel("时间（年）", fontsize=9.4, color="#1A1A1A", labelpad=4.0)

    # Panel letter (bold lowercase a-i)
    ax_main.text(
        -0.18, 1.06, label, transform=ax_main.transAxes,
        fontsize=15.0, fontweight="bold", color="#111111", va="bottom", ha="left",
    )

    # Legend with short cross-tick censor mark (Nature Medicine style)
    handles = [
        Line2D(
            [0], [0], color=col, linewidth=1.25, marker="|",
            markersize=4.8, markeredgewidth=0.78, label=lbl,
        )
        for col, lbl in zip(colors, labels)
    ]
    leg = ax_main.legend(
        handles=handles, loc="lower left", bbox_to_anchor=(0.015, 0.03),
        frameon=False, fontsize=8.0, handlelength=0.95, handletextpad=0.55,
        labelspacing=0.40, borderaxespad=0.2,
    )
    for text in leg.get_texts():
        text.set_color("#1F1F1F")

    # Risk table subplot
    ax_risk.set_xlim(-0.18, 6.28)
    n_rows = len(risk_rows)
    ax_risk.set_ylim(-0.55, n_rows - 0.10)
    ax_risk.axis("off")

    # Title aligned with left edge of separator
    ax_risk.text(
        -0.31, n_rows - 0.08, "在册样本数", fontsize=9.2, color="#1A1A1A",
        ha="left", va="bottom", clip_on=False,
    )

    # Vertical separator line next to colored bars
    sep_x = -0.31
    ax_risk.plot(
        [sep_x, sep_x], [-0.38, n_rows - 0.45],
        color="#222222", linewidth=0.90, clip_on=False,
    )

    x_ticks = [0, 1, 2, 3, 4, 5, 6]
    for r_idx, (vals, col) in enumerate(zip(risk_rows, colors)):
        y_pos = (n_rows - 1) - r_idx
        # Thick short color bar
        ax_risk.plot(
            [-0.72, -0.43], [y_pos, y_pos],
            color=col, linewidth=2.55, solid_capstyle="butt", clip_on=False,
        )
        for xv, v in zip(x_ticks, vals):
            ax_risk.text(
                xv, y_pos, str(v), fontsize=8.6, color="#1A1A1A",
                ha="center", va="center", clip_on=False,
            )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    pal = _resolve_colors()
    c1, c2, c3 = pal["row1"], pal["row2"], pal["row3"]

    labels_r1 = ["模式 A", "模式 B", "模式 A+B"]
    labels_r2 = ["单通路模式", "协同模式"]
    labels_r3 = ["协同子组 I", "协同子组 II", "协同子组 III"]

    # Build figure with exact target aspect ratio 2158 / 1721 ≈ 1.254
    fig = plt.figure(figsize=(12.54, 10.0), facecolor="#FFFFFF")

    # Outer 3x3 grid with dedicated height ratios for main survival curve + risk table
    outer = gridspec.GridSpec(
        3, 3, figure=fig,
        left=0.056, right=0.990, top=0.962, bottom=0.022,
        wspace=0.25, hspace=0.31,
    )

    # Panel specifications
    # Row 1: a, b, c
    p_a_curves = [
        _build_km_curve(101, [(0.0, 100), (0.35, 92), (0.85, 84), (1.5, 79), (2.2, 74), (3.0, 72), (4.0, 69.5), (5.0, 69), (5.5, 66.5), (6.25, 66.0)], 22, 115),
        _build_km_curve(102, [(0.0, 100), (0.35, 94), (0.75, 82), (1.2, 66), (1.8, 52), (2.4, 44), (3.0, 41), (4.0, 40), (5.0, 38), (6.25, 36.2)], 18, 36),
        _build_km_curve(103, [(0.0, 100), (0.35, 93), (0.95, 83), (1.8, 78), (2.6, 75), (3.0, 74), (4.5, 74), (5.54, 74)], 14, 62, drop_end=(5.55, 0.0)),
    ]
    p_b_curves = [
        _build_km_curve(111, [(0.0, 100), (0.35, 92), (0.85, 85), (1.6, 80), (2.3, 76), (3.0, 74), (4.0, 71.5), (5.0, 71), (5.45, 68.0), (6.25, 67.5)], 22, 112),
        _build_km_curve(112, [(0.0, 100), (0.35, 90), (0.75, 75), (1.3, 62), (1.9, 50), (2.4, 43), (3.0, 41), (4.2, 39.5), (5.0, 37), (6.25, 35.5)], 18, 34),
        _build_km_curve(113, [(0.0, 100), (0.35, 93), (0.90, 84), (1.8, 80), (2.5, 77), (3.0, 76), (4.5, 76), (5.31, 76)], 14, 58, drop_end=(5.32, 0.0)),
    ]
    p_c_curves = [
        _build_km_curve(121, [(0.0, 100), (0.7, 98), (1.3, 94), (2.0, 89), (2.7, 87.5), (3.0, 87), (4.2, 87), (5.0, 86.5), (5.5, 83.5), (6.25, 83.0)], 18, 125),
        _build_km_curve(122, [(0.0, 100), (0.8, 97), (1.5, 94), (2.1, 89), (2.6, 86), (3.0, 82), (3.6, 78), (4.1, 73), (5.0, 70), (6.25, 68.0)], 14, 48),
        _build_km_curve(123, [(0.0, 100), (0.7, 98), (1.3, 93), (2.0, 87), (2.6, 85), (3.0, 84), (4.5, 84), (5.0, 84), (6.16, 82.0)], 15, 70),
    ]

    # Row 2: d, e, f
    p_d_curves = [
        _build_km_curve(201, [(0.0, 100), (0.35, 88), (0.85, 76), (1.4, 71), (2.1, 67), (3.0, 64), (3.9, 60), (5.0, 58), (5.4, 55.5), (6.25, 55.0)], 18, 56),
        _build_km_curve(202, [(0.0, 100), (0.35, 95), (0.90, 87), (1.7, 81), (2.4, 77), (3.0, 76), (4.0, 74), (5.0, 73), (5.6, 72.0), (6.25, 71.5)], 20, 108),
    ]
    p_e_curves = [
        _build_km_curve(211, [(0.0, 100), (0.35, 90), (0.80, 79), (1.35, 74), (2.0, 70), (3.0, 68), (3.9, 63), (5.0, 61), (5.4, 58.5), (6.25, 58.0)], 18, 54),
        _build_km_curve(212, [(0.0, 100), (0.35, 94), (0.95, 87), (1.7, 82), (2.4, 78), (3.0, 76), (4.0, 75), (5.0, 74), (5.5, 72.0), (6.25, 71.5)], 20, 104),
    ]
    p_f_curves = [
        _build_km_curve(221, [(0.0, 100), (0.8, 96), (1.35, 91), (2.0, 86), (2.6, 83.5), (3.0, 83), (4.5, 83), (5.0, 82.5), (5.5, 77.5), (6.25, 76.5)], 16, 62),
        _build_km_curve(222, [(0.0, 100), (0.8, 98), (1.45, 95), (2.1, 91), (2.7, 89.5), (3.0, 89), (4.2, 88.2), (5.0, 87.5), (5.6, 84.8), (6.25, 84.5)], 17, 118),
    ]

    # Row 3: g, h, i
    p_g_curves = [
        _build_km_curve(301, [(0.0, 100), (0.35, 95), (0.95, 87), (1.7, 81), (2.3, 76), (3.0, 75), (4.2, 73), (5.0, 72), (5.45, 70.0), (6.25, 69.5)], 19, 92),
        _build_km_curve(302, [(0.0, 100), (0.45, 94), (1.05, 89), (1.8, 82), (2.5, 78), (3.0, 77), (5.0, 77), (5.30, 72.0), (5.55, 71.5)], 10, 24),
        _build_km_curve(303, [(0.0, 100), (0.40, 96), (1.10, 91), (1.8, 86), (2.5, 85), (3.0, 85), (3.10, 85)], 8, 16, drop_end=(3.11, 56.5)),
    ]
    p_h_curves = [
        _build_km_curve(311, [(0.0, 100), (0.35, 95), (0.90, 86), (1.65, 80), (2.3, 76), (3.0, 75), (4.2, 73.5), (5.0, 73), (5.45, 70.2), (6.25, 69.8)], 19, 90),
        _build_km_curve(312, [(0.0, 100), (0.45, 94), (1.00, 90), (1.7, 85), (2.4, 80), (3.0, 79), (5.0, 79), (5.20, 78.5)], 9, 22),
        _build_km_curve(313, [(0.0, 100), (0.40, 96), (1.05, 91), (1.7, 87), (2.3, 84.5), (3.0, 84), (3.12, 84)], 8, 15),
    ]
    p_i_curves = [
        _build_km_curve(321, [(0.0, 100), (0.85, 98), (1.45, 94), (2.1, 90), (2.6, 89), (3.0, 88), (4.2, 87.5), (5.0, 87), (6.25, 86.5)], 16, 98),
        _build_km_curve(322, [(0.0, 100), (0.75, 97), (1.30, 94), (2.1, 91), (2.7, 89), (3.0, 88), (5.0, 88), (5.17, 88)], 9, 26, drop_end=(5.18, 44.0)),
        _build_km_curve(323, [(0.0, 100), (0.85, 99), (1.70, 97), (2.1, 94), (3.0, 94), (3.42, 94)], 6, 16),
    ]

    panels = [
        # (r, c, label, ylabel, p_text, p_pos, curves, labels, colors, risk_rows, annotations)
        (0, 0, "a", "无事件率 (%)", r"$P$ < 0.0001", (6.15, 98.0, "right", "top"),
         p_a_curves, labels_r1, c1,
         [[732, 473, 319, 244, 139, 60, 31],
          [119, 85, 50, 29, 25, 21, 17],
          [184, 147, 91, 47, 26, 10, 0]],
         [("74", 3.12, 76.8, c1[2], "left", "bottom"),
          ("74", 5.12, 76.8, c1[2], "left", "bottom"),
          ("72", 3.12, 68.5, c1[0], "left", "top"),
          ("69", 5.12, 65.2, c1[0], "left", "top"),
          ("41", 3.12, 37.5, c1[1], "left", "top"),
          ("38", 5.12, 34.0, c1[1], "left", "top")]),

        (0, 1, "b", "稳定运行率 (%)", r"$P$ < 0.0001", (6.15, 98.0, "right", "top"),
         p_b_curves, labels_r1, c1,
         [[690, 431, 286, 221, 105, 49, 20],
          [115, 76, 43, 28, 25, 20, 17],
          [174, 137, 80, 46, 26, 4, 0]],
         [("76", 3.12, 79.0, c1[2], "left", "bottom"),
          ("76", 5.12, 79.0, c1[2], "left", "bottom"),
          ("74", 3.12, 69.8, c1[0], "left", "top"),
          ("71", 5.12, 66.8, c1[0], "left", "top"),
          ("41", 3.12, 37.0, c1[1], "left", "top"),
          ("37", 4.92, 33.2, c1[1], "right", "top")]),

        (0, 2, "c", "总留存率 (%)", r"$P$ = 0.1", (6.15, 5.0, "right", "bottom"),
         p_c_curves, labels_r1, c1,
         [[734, 546, 376, 289, 176, 79, 43],
          [119, 115, 84, 59, 49, 40, 33],
          [184, 165, 104, 53, 30, 13, 1]],
         [("87", 3.12, 90.0, c1[0], "left", "bottom"),
          ("87", 5.10, 89.2, c1[0], "left", "bottom"),
          ("84", 2.86, 80.2, c1[2], "right", "top"),
          ("84", 5.12, 80.2, c1[2], "left", "top"),
          ("82", 3.12, 76.2, c1[1], "left", "top"),
          ("70", 5.12, 65.5, c1[1], "left", "top")]),

        (1, 0, "d", "无事件率 (%)", r"$P$ < 0.0001", (6.15, 5.0, "right", "bottom"),
         p_d_curves, labels_r2, c2,
         [[241, 102, 67, 49, 30, 21, 12],
          [488, 368, 250, 193, 107, 37, 17]],
         [("76", 3.12, 79.2, c2[1], "left", "bottom"),
          ("73", 5.12, 76.5, c2[1], "left", "bottom"),
          ("64", 3.12, 67.5, c2[0], "left", "bottom"),
          ("58", 5.12, 61.5, c2[0], "left", "bottom")]),

        (1, 1, "e", "稳定运行率 (%)", r"$P$ = 0.009", (6.15, 5.0, "right", "bottom"),
         p_e_curves, labels_r2, c2,
         [[213, 91, 60, 42, 26, 18, 11],
          [475, 339, 225, 178, 78, 30, 8]],
         [("76", 3.12, 79.2, c2[1], "left", "bottom"),
          ("74", 5.12, 77.5, c2[1], "left", "bottom"),
          ("68", 3.12, 63.5, c2[0], "left", "top"),
          ("61", 5.12, 64.8, c2[0], "left", "bottom")]),

        (1, 2, "f", "总留存率 (%)", r"$P$ = 0.04", (6.15, 5.0, "right", "bottom"),
         p_f_curves, labels_r2, c2,
         [[242, 136, 85, 67, 46, 33, 21],
          [488, 406, 287, 218, 126, 42, 19]],
         [("89", 3.12, 92.2, c2[1], "left", "bottom"),
          ("88", 5.12, 91.0, c2[1], "left", "bottom"),
          ("83", 3.12, 79.2, c2[0], "left", "top"),
          ("83", 4.92, 77.8, c2[0], "right", "top")]),

        (2, 0, "g", "无事件率 (%)", None, None,
         p_g_curves, labels_r3, c3,
         [[385, 294, 209, 170, 97, 35, 17],
          [58, 41, 27, 20, 10, 2, 0],
          [58, 33, 14, 3, 0, 0, 0]],
         [("85", 3.24, 87.8, c3[2], "left", "bottom"),
          ("77", 2.86, 81.5, c3[1], "right", "bottom"),
          ("77", 5.12, 80.8, c3[1], "left", "bottom"),
          ("75", 3.12, 70.6, c3[0], "left", "top"),
          ("72", 5.12, 67.6, c3[0], "left", "top")]),

        (2, 1, "h", "稳定运行率 (%)", None, None,
         p_h_curves, labels_r3, c3,
         [[374, 274, 188, 158, 70, 29, 8],
          [57, 38, 27, 19, 8, 1, 0],
          [44, 27, 10, 1, 0, 0, 0]],
         [("84", 2.86, 87.4, c3[2], "right", "bottom"),
          ("79", 3.12, 82.2, c3[1], "left", "bottom"),
          ("79", 5.12, 82.2, c3[1], "left", "bottom"),
          ("75", 3.12, 70.8, c3[0], "left", "top"),
          ("73", 5.12, 68.8, c3[0], "left", "top")]),

        (2, 2, "i", "总留存率 (%)", None, None,
         p_i_curves, labels_r3, c3,
         [[385, 328, 244, 193, 114, 39, 19],
          [58, 42, 29, 22, 12, 3, 0],
          [45, 36, 14, 3, 0, 0, 0]],
         [("94", 3.12, 96.8, c3[2], "left", "bottom"),
          ("88", 2.86, 84.5, c3[0], "right", "top"),
          ("88", 3.12, 84.5, c3[1], "left", "top"),
          ("87", 4.84, 82.0, c3[0], "right", "top"),
          ("88", 5.12, 91.0, c3[1], "left", "bottom")]),
    ]

    for r, c, label, ylabel, p_text, p_pos, curves, labels, colors, risk_rows, annotations in panels:
        n_risk = len(risk_rows)
        # Keep risk table compact and aligned across rows
        h_ratio = [3.65, 1.05 if n_risk == 3 else 0.80]
        inner = gridspec.GridSpecFromSubplotSpec(
            2, 1, subplot_spec=outer[r, c],
            height_ratios=h_ratio,
            hspace=0.52 if n_risk == 3 else 0.54,
        )
        ax_main = fig.add_subplot(inner[0])
        ax_risk = fig.add_subplot(inner[1])
        if n_risk == 2:
            # Align top of 2-row risk table with 3-row risk table height feel
            pos = ax_risk.get_position()
            ax_risk.set_position([pos.x0, pos.y0 + pos.height * 0.14, pos.width, pos.height * 0.86])
        _draw_panel(ax_main, ax_risk, label, ylabel, p_text, p_pos, curves, labels, colors, risk_rows, annotations)

    # Tighten figure directly with fixed aspect ratio (no loose whitespace)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
