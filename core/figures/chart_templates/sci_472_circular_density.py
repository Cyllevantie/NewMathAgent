"""Replication of d00472: Circular system architecture & multi-track feature distribution map.
Pure matplotlib + numpy standalone script with Chinese localization and domain desensitization.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge, Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


TOTAL_LEN = 238.0  # total circular coordinate length (units)


def _pos_to_rad(pos: float) -> float:
    """Convert circular coordinate [0, TOTAL_LEN] to angle in radians (0 at top, clockwise)."""
    return 0.5 * np.pi - 2.0 * np.pi * (pos / TOTAL_LEN)


def _pos_to_deg(pos: float) -> float:
    """Convert circular coordinate [0, TOTAL_LEN] to matplotlib Wedge angle (deg, 0=east, CCW)."""
    return 90.0 - 360.0 * (pos / TOTAL_LEN)


def _resolve_colors():
    """Return exact reference colors by default, or recolored theme colors when env hooks are set."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    cmap = plt.get_cmap(cmap_name) if cmap_name else None

    if has_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal.extend(pal)
        c_unknown = pal[0]
        c_known = pal[2]
        c_anchor = pal[4]
        c_adapter = pal[3]
        c_base_ratio = cmap(0.45) if cmap is not None else pal[5]
        c_skew_pos = cmap(0.86) if cmap is not None else pal[1]
        c_skew_neg = cmap(0.14) if cmap is not None else pal[6]
    elif cmap is not None:
        c_unknown = cmap(0.75)
        c_known = cmap(0.25)
        c_anchor = cmap(0.92)
        c_adapter = cmap(0.58)
        c_base_ratio = cmap(0.45)
        c_skew_pos = cmap(0.82)
        c_skew_neg = cmap(0.18)
    else:
        c_unknown = "#0092C5"   # Ring 1-2 unannotated modules
        c_known = "#335177"     # Ring 1-2 annotated modules
        c_anchor = "#F4C97A"    # Ring 3 anchor units
        c_adapter = "#E12C7B"   # Ring 3 adapter units
        c_base_ratio = "#82878B"  # Ring 4 baseline ratio
        c_skew_pos = "#EE92B7"  # Ring 5 positive skew
        c_skew_neg = "#A94C6B"  # Ring 5 negative skew

    return {
        "unknown": c_unknown,
        "known": c_known,
        "anchor": c_anchor,
        "adapter": c_adapter,
        "base_ratio": c_base_ratio,
        "skew_pos": c_skew_pos,
        "skew_neg": c_skew_neg,
        "text": "#1D1D1F",
        "muted_text": "#3A3A3D",
        "ring_line": "#D2D2D6",
        "outer_line": "#9A9AA0",
        "legend_bar": "#3A3A3D",
    }


def _build_tracks():
    """Return digitized track intervals for Rings 1-3 matching the reference silhouette."""
    # Each tuple: (start, end, is_known)
    # Track 1 (outer forward channel, r=0.885..0.952)
    ring1 = [
        # 0 - 3
        (0.2, 1.3, True), (1.4, 2.5, True),
        # 3 - 24 (long bright cyan/blue unannotated span with crisp internal breaks)
        (2.8, 7.6, False), (7.8, 12.2, False), (12.4, 15.8, False),
        (16.0, 20.5, False), (20.7, 24.4, False),
        # 24.5 - 35.5 (annotated navy block cluster)
        (24.7, 27.0, True), (27.2, 29.1, True), (29.3, 30.8, True),
        (31.0, 32.5, True), (32.7, 34.4, True),
        # protruding short markers at ~36 and ~44
        (35.3, 36.1, True),
        (43.2, 44.1, True),
        # 46 - 52
        (45.5, 48.0, True), (48.2, 50.8, True),
        # 52 - 68 (bright unannotated span)
        (51.4, 56.8, False), (57.0, 61.8, False), (62.0, 67.2, False),
        # 67.5 - 79 (annotated navy cluster)
        (67.6, 70.5, True), (70.7, 73.2, True), (73.4, 75.8, True),
        (76.0, 78.6, True),
        # 79 - 83
        (79.4, 80.5, True), (81.1, 82.9, True),
        # 83 - 92 (unannotated span)
        (83.2, 87.0, False), (87.2, 91.6, False),
        # 92 - 96.5
        (92.0, 94.3, True), (94.5, 96.8, True),
        # 97 - 101
        (97.2, 99.4, False), (99.6, 100.8, True),
        # 101 - 114 (long dark navy block)
        (101.2, 103.0, True), (103.2, 105.6, True), (105.8, 107.4, True),
        (107.6, 109.8, True), (110.0, 112.2, True), (112.4, 114.2, False),
        # 115.8 - 117.6 (iconic outer protruding blue block near 120)
        (115.6, 117.5, False),
        # 120.5 - 134 (lower-left bright blue)
        (120.6, 125.0, False), (125.2, 129.6, False), (129.8, 134.0, False),
        # 136 - 143 (dark navy block cluster)
        (136.4, 138.2, True), (138.4, 140.0, True), (140.2, 142.2, True),
        # 143 - 174 (long dense arc)
        (143.0, 147.8, False), (148.0, 150.2, True), (150.4, 153.2, True),
        (153.4, 156.0, True), (156.2, 158.8, True), (159.0, 161.2, False),
        (161.4, 163.5, True), (163.7, 165.4, False), (165.6, 167.2, True),
        (167.4, 169.8, False), (170.0, 173.4, True),
        # 174.5 - 180.5
        (174.8, 177.2, True), (177.4, 180.2, False),
        # 181 - 186.5
        (181.2, 183.8, True), (184.0, 186.8, True),
        # 188 - 203 (dense alternating block cluster)
        (188.0, 190.2, False), (190.4, 192.0, True), (192.2, 194.0, True),
        (194.2, 196.4, False), (196.6, 198.4, True), (198.6, 200.8, False),
        (201.0, 203.2, True),
        # 204 - 210
        (204.2, 207.0, False), (207.2, 210.0, True),
        # 213 - 215 (small outer blue tip)
        (213.4, 214.6, False),
        # 216 - 230 (prominent top-left bright blue arc)
        (216.2, 221.0, False), (221.2, 225.8, False), (226.0, 229.8, False),
        # 231 - 233 (narrow navy bar left of 0)
        (231.2, 232.6, True),
        # 234 - 237.8 (close to 0)
        (234.4, 236.0, True), (236.2, 237.8, True),
    ]

    # Track 2 (inner reverse channel, r=0.805..0.875)
    # Matching the secondary inner band seen strongly at 218-232, 195-210, 174-184, 145-168, etc.
    ring2 = [
        (0.0, 2.0, True),
        (36.0, 39.2, False),
        (41.5, 44.8, False),
        (46.0, 48.8, True),
        (74.8, 76.6, True),
        (96.6, 98.2, True),
        (100.4, 102.0, False),
        (114.6, 115.6, False),
        (118.2, 120.2, False),
        (134.2, 136.0, True),
        (142.4, 146.5, False),
        (158.0, 160.2, True),
        (171.2, 174.5, True),
        (175.0, 179.2, True),
        (179.5, 183.4, False),
        (183.6, 186.2, True),
        (188.0, 191.0, False),
        (194.2, 197.8, True),
        (202.0, 205.5, False),
        (210.2, 212.5, False),
        (212.8, 214.2, True),
        (217.5, 220.4, False),
        (220.8, 224.0, True),
        (224.2, 227.6, True),
        (227.8, 230.2, True),
        (230.4, 232.0, False),
        (232.6, 235.2, True),
        (235.5, 237.4, False),
    ]

    # Slightly reorganize to create the iconic double-ring profile on left side (175-235)
    # and cleaner protruding outer blocks at 35, 44, 79, 99, 116
    ring1_clean = []
    ring2_clean = []
    for s, e, k in ring1:
        # Protruding outer accents stay on ring1 (outer); main continuous ring sits mostly at r=0.885..0.950
        ring1_clean.append((s, e, k))

    # Sparse inner secondary blocks (Ring 2) clearly visible inside Ring 1 at top-left, left, bottom-right
    ring2_clean = [
        (39.4, 41.4, False),
        (42.0, 44.6, True),
        (114.2, 115.4, False),
        (118.4, 119.8, False),
        (134.2, 136.0, True),
        (147.8, 151.0, False),
        (171.6, 174.4, True),
        (175.0, 179.4, True),
        (179.6, 183.4, False),
        (183.6, 186.2, True),
        (194.0, 196.4, False),
        (209.6, 211.4, True),
        (211.6, 213.6, False),
        (214.0, 216.2, True),
        (217.6, 219.8, True),
        (220.0, 222.2, True),
        (222.4, 224.2, False),
        (224.4, 226.4, True),
        (226.6, 228.4, True),
        (228.6, 230.2, True),
        (231.8, 233.2, False),
        (234.0, 235.6, True),
    ]

    # Ring 3: 2 anchor units (amber blocks side-by-side at ~36-39) and 31 adapter ticks (magenta radial lines)
    anchors = [
        (36.0, 39.2, 0.720, 0.750),
        (36.0, 39.2, 0.758, 0.788),
    ]

    adapter_positions = [
        25.8, 33.8, 70.8, 73.2, 81.4,
        107.2, 110.4, 113.2, 116.8, 117.3,
        118.4, 119.0, 135.4, 136.2, 140.4,
        141.1, 162.8, 169.4, 170.0, 173.8,
        174.4, 177.2, 182.8, 183.4, 185.2,
        191.0, 191.6, 194.0, 205.8, 206.5,
        207.2,
    ]
    return ring1_clean, ring2_clean, anchors, adapter_positions


def _build_continuous_profiles(n: int = 640):
    """Synthesize realistic jagged periodic profiles for Ring 4 (baseline ratio) & Ring 5 (skew index)."""
    rng = np.random.default_rng(47205)
    pos = np.linspace(0.0, TOTAL_LEN, n, endpoint=False)
    phase = 2.0 * np.pi * pos / TOTAL_LEN

    # Ring 4: Baseline ratio around 28.9%, visual range 24% - 38%
    # Balanced high-frequency oscillations around baseline plus sharp high peak near anchor units (~36.5)
    base_gc = (
        28.9
        + 0.75 * np.sin(3 * phase - 0.3)
        + 0.65 * np.cos(6 * phase + 1.1)
        + 0.55 * np.sin(11 * phase + 0.4)
        + 0.45 * np.cos(19 * phase - 0.7)
        + 4.6 * np.exp(-0.5 * ((pos - 36.6) / 3.0) ** 2)
        + 1.6 * np.exp(-0.5 * ((pos - 16.0) / 3.8) ** 2)
        - 1.4 * np.exp(-0.5 * ((pos - 58.0) / 6.0) ** 2)
        + 1.5 * np.exp(-0.5 * ((pos - 137.0) / 4.2) ** 2)
        - 1.3 * np.exp(-0.5 * ((pos - 115.0) / 5.5) ** 2)
        + 1.3 * np.exp(-0.5 * ((pos - 197.0) / 4.5) ** 2)
        - 1.2 * np.exp(-0.5 * ((pos - 220.0) / 5.0) ** 2)
    )
    raw = rng.normal(0.0, 1.85, n)
    kernel = np.array([0.15, 0.30, 0.45, 0.30, 0.15])
    kernel /= kernel.sum()
    padded = np.concatenate([raw[-4:], raw, raw[:4]])
    smooth_jagged = np.convolve(padded, kernel, mode="valid")[:n]
    fine = rng.normal(0.0, 0.70, n)
    gc_vals = np.clip(base_gc + smooth_jagged + fine, 23.2, 38.2)

    # Ring 5: Skew index around 0, range approx [-0.10, +0.10]
    # Rich alternating burgundy (-) interior basins and crisp pink (+) outward spikes matching reference
    skew_env = (
        0.022 * np.exp(-0.5 * ((pos - 2.0) / 6.0) ** 2)
        + 0.018 * np.exp(-0.5 * ((pos - 235.5) / 5.0) ** 2)
        - 0.052 * np.exp(-0.5 * ((pos - 26.0) / 10.5) ** 2)
        + 0.022 * np.exp(-0.5 * ((pos - 49.0) / 5.5) ** 2)
        - 0.048 * np.exp(-0.5 * ((pos - 66.0) / 8.5) ** 2)
        + 0.036 * np.exp(-0.5 * ((pos - 89.0) / 8.5) ** 2)
        - 0.058 * np.exp(-0.5 * ((pos - 116.0) / 10.0) ** 2)
        + 0.040 * np.exp(-0.5 * ((pos - 137.0) / 6.5) ** 2)
        - 0.064 * np.exp(-0.5 * ((pos - 165.0) / 12.5) ** 2)
        - 0.028 * np.exp(-0.5 * ((pos - 190.0) / 6.5) ** 2)
        + 0.044 * np.exp(-0.5 * ((pos - 208.0) / 7.5) ** 2)
        - 0.046 * np.exp(-0.5 * ((pos - 224.0) / 6.5) ** 2)
    )
    raw_s = rng.normal(0.0, 0.028, n)
    padded_s = np.concatenate([raw_s[-4:], raw_s, raw_s[:4]])
    jagged_s = np.convolve(padded_s, kernel, mode="valid")[:n]
    skew_vals = np.clip(skew_env + jagged_s + rng.normal(0.0, 0.010, n), -0.098, 0.098)

    return pos, gc_vals, skew_vals


def _draw_signed_radial_fill(ax, thetas, vals, baseline, scale, r_min, r_max, c_pos, c_neg, zorder=4):
    """Fill polar curve above/below baseline with crisp zero-crossings in Cartesian coordinates."""
    # Close loop periodically
    th = np.concatenate([thetas, [thetas[0] - 2.0 * np.pi]])
    vv = np.concatenate([vals, [vals[0]]])
    rr = np.clip(baseline + vv * scale, r_min, r_max)

    def _fill_side(sign: int, color):
        # Upsample linearly so zero-crossings are crisp and never leave wedges/gaps
        n_sub = 4
        th_hi = []
        r_hi = []
        for i in range(len(th) - 1):
            t0, t1 = th[i], th[i + 1]
            v0, v1 = vv[i], vv[i + 1]
            r0, r1 = rr[i], rr[i + 1]
            for s in range(n_sub):
                f = s / n_sub
                ti = t0 + f * (t1 - t0)
                vi = v0 + f * (v1 - v0)
                ri = r0 + f * (r1 - r0)
                if sign * vi >= 0:
                    r_hi.append(ri)
                else:
                    r_hi.append(baseline)
                th_hi.append(ti)
        th_hi = np.asarray(th_hi)
        r_hi = np.asarray(r_hi)

        # Build contiguous positive (or negative) polygon segments closed to baseline
        in_seg = False
        seg_th = []
        seg_r = []
        for i in range(len(th_hi)):
            active = (r_hi[i] - baseline) * sign > 1e-6
            if active:
                if not in_seg:
                    in_seg = True
                    seg_th = [th_hi[i]]
                    seg_r = [baseline]
                seg_th.append(th_hi[i])
                seg_r.append(r_hi[i])
            elif in_seg:
                seg_th.append(th_hi[i])
                seg_r.append(baseline)
                xs = np.asarray(seg_r) * np.cos(seg_th)
                ys = np.asarray(seg_r) * np.sin(seg_th)
                ax.fill(xs, ys, facecolor=color, edgecolor="none", linewidth=0.0, zorder=zorder)
                in_seg = False
        if in_seg:
            seg_th.append(seg_th[-1])
            seg_r.append(baseline)
            xs = np.asarray(seg_r) * np.cos(seg_th)
            ys = np.asarray(seg_r) * np.sin(seg_th)
            ax.fill(xs, ys, facecolor=color, edgecolor="none", linewidth=0.0, zorder=zorder)

    _fill_side(+1, c_pos)
    _fill_side(-1, c_neg)


def _draw_legend_block(fig, x_bar, y_top, y_bot, header, subtitle, note_lines, swatches, colors):
    """Draw one right-side legend group with thin left vertical bar, italic header, and color swatches."""
    # Left vertical bar
    bar = plt.Line2D(
        [x_bar, x_bar], [y_bot, y_top],
        transform=fig.transFigure, color=colors["legend_bar"], linewidth=0.85, solid_capstyle="butt"
    )
    fig.add_artist(bar)

    x_txt = x_bar + 0.011
    y_cur = y_top - 0.016
    fig.text(
        x_txt, y_cur, header,
        ha="left", va="center", fontsize=12.0, style="italic", color=colors["text"],
    )
    n_sub = subtitle.count("\n") + 1
    y_cur -= 0.036 + 0.011 * (n_sub - 1)
    fig.text(
        x_txt, y_cur, subtitle,
        ha="left", va="center", fontsize=11.4, color=colors["text"], linespacing=1.24,
    )
    y_cur -= 0.024 * n_sub + 0.018

    if note_lines:
        for line in note_lines:
            fig.text(
                x_txt, y_cur, line,
                ha="left", va="center", fontsize=9.8, color=colors["muted_text"],
            )
            y_cur -= 0.026
        y_cur -= 0.012

    sw_w = 0.0185
    sw_h = 0.030
    for color, label in swatches:
        rect = Rectangle(
            (x_txt, y_cur - sw_h * 0.50), sw_w, sw_h,
            transform=fig.transFigure, facecolor=color, edgecolor="none",
        )
        fig.add_artist(rect)
        fig.text(
            x_txt + sw_w + 0.007, y_cur, label,
            ha="left", va="center", fontsize=10.2, color=colors["muted_text"],
        )
        y_cur -= 0.044


def build_figure(out_png: Path) -> None:
    colors = _resolve_colors()
    ring1, ring2, anchors, adapter_positions = _build_tracks()
    pos, gc_vals, skew_vals = _build_continuous_profiles(n=640)
    thetas = _pos_to_rad(pos)

    # Exact reference aspect ratio: 2244 / 1266 = 1.7725
    fig = plt.figure(figsize=(12.40, 7.00), facecolor="#FFFFFF")

    # Circular map axis spanning left ~56% of canvas
    ax_h = 0.960
    ax_w = ax_h * (7.00 / 12.40)
    ax = fig.add_axes([0.008, 0.020, ax_w, ax_h])
    ax.set_facecolor("#FFFFFF")
    ax.set_aspect("equal")
    ax.set_xlim(-1.13, 1.13)
    ax.set_ylim(-1.13, 1.13)
    ax.axis("off")

    # Guide circles (innermost, Ring 5 outer, Ring 4 inner, Ring 4 outer, outer scale circle)
    circle_theta = np.linspace(0.0, 2.0 * np.pi, 720)
    for r_guide, lw, col in [
        (0.256, 0.55, colors["ring_line"]),
        (0.436, 0.55, colors["ring_line"]),
        (0.492, 0.55, colors["ring_line"]),
        (0.678, 0.55, colors["ring_line"]),
        (1.000, 0.85, colors["outer_line"]),
    ]:
        ax.plot(
            r_guide * np.cos(circle_theta),
            r_guide * np.sin(circle_theta),
            color=col, linewidth=lw, zorder=1,
        )

    # Outer scale ticks and labels (0 .. 220 every 20 units, clockwise from 12 o'clock)
    for val in range(0, 221, 20):
        ang = _pos_to_rad(val)
        ca, sa = np.cos(ang), np.sin(ang)
        ax.plot([1.000 * ca, 1.018 * ca], [1.000 * sa, 1.018 * sa], color=colors["outer_line"], linewidth=0.85, zorder=2)
        lbl = "0 单位" if val == 0 else str(val)
        r_lbl = 1.052 if val == 0 else 1.050
        ha = "center" if val in (0, 120) else ("left" if val < 120 else "right")
        va = "bottom" if val == 0 else ("top" if val == 120 else "center")
        if val in (20, 220):
            va = "bottom"
        elif val in (100, 140):
            va = "top"
        ax.text(
            r_lbl * ca, r_lbl * sa, lbl,
            ha=ha, va=va, fontsize=12.0, color=colors["muted_text"],
        )

    # Ring 1 (outer forward channel: r=0.872..0.938) & Ring 2 (inner reverse channel: r=0.790..0.856)
    r1_in, r1_out = 0.872, 0.938
    r2_in, r2_out = 0.790, 0.856

    # Iconic outer-protruding features (35, 43, 79, 99, 116, 232) sit cleanly near tick circle
    outer_accents = [(35.3, 36.1), (43.2, 44.1), (79.4, 80.5), (99.6, 100.8), (115.6, 117.5), (231.2, 232.6)]
    for s, e, is_known in ring1:
        t1 = _pos_to_deg(e)
        t2 = _pos_to_deg(s)
        col = colors["known"] if is_known else colors["unknown"]
        is_acc = any(abs(s - a) < 0.2 and abs(e - b) < 0.2 for a, b in outer_accents)
        rin, rout = (0.902, 0.968) if is_acc else (r1_in, r1_out)
        wedge = Wedge(
            (0.0, 0.0), rout, t1, t2, width=(rout - rin),
            facecolor=col, edgecolor="none", linewidth=0.0, zorder=5,
        )
        ax.add_patch(wedge)

    for s, e, is_known in ring2:
        t1 = _pos_to_deg(e)
        t2 = _pos_to_deg(s)
        col = colors["known"] if is_known else colors["unknown"]
        wedge = Wedge(
            (0.0, 0.0), r2_out, t1, t2, width=(r2_out - r2_in),
            facecolor=col, edgecolor="none", linewidth=0.0, zorder=5,
        )
        ax.add_patch(wedge)

    # Ring 3: anchor units (amber blocks) & adapter units (magenta radial lines)
    for s, e, rin, rout in anchors:
        t1 = _pos_to_deg(e)
        t2 = _pos_to_deg(s)
        wedge = Wedge(
            (0.0, 0.0), rout, t1, t2, width=(rout - rin),
            facecolor=colors["anchor"], edgecolor="none", linewidth=0.0, zorder=6,
        )
        ax.add_patch(wedge)

    for p in adapter_positions:
        ang = _pos_to_rad(p)
        ca, sa = np.cos(ang), np.sin(ang)
        ax.plot(
            [0.716 * ca, 0.778 * ca],
            [0.716 * sa, 0.778 * sa],
            color=colors["adapter"], linewidth=0.90, solid_capstyle="butt", zorder=6,
        )

    # Ring 4: Baseline ratio (gray jagged fill around 28.9% mean, r_base=0.585)
    gc_mean = 28.9
    gc_base = 0.585
    gc_scale = 0.0125
    _draw_signed_radial_fill(
        ax, thetas, gc_vals - gc_mean,
        baseline=gc_base, scale=gc_scale, r_min=0.496, r_max=0.674,
        c_pos=colors["base_ratio"], c_neg=colors["base_ratio"], zorder=4,
    )

    # Ring 5: Skew index (pink outward +, burgundy inward -, r_base=0.365)
    sk_base = 0.365
    sk_scale = 1.05
    _draw_signed_radial_fill(
        ax, thetas, skew_vals,
        baseline=sk_base, scale=sk_scale, r_min=0.258, r_max=0.436,
        c_pos=colors["skew_pos"], c_neg=colors["skew_neg"], zorder=4,
    )

    # Right side: Main title (2 lines, bold, positioned like reference top-right)
    fig.text(
        0.525, 0.910, "环状系统核心架构",
        ha="left", va="center", fontsize=30.0, fontweight="bold", color=colors["text"],
    )
    fig.text(
        0.525, 0.822, "多维特征分布图谱",
        ha="left", va="center", fontsize=30.0, fontweight="bold", color=colors["text"],
    )

    # Right side: Summary metrics table
    x_lbl = 0.632
    x_lbl_sub = 0.656
    x_val = 0.838
    summary_rows = [
        (0.742, x_lbl, "总长度", True, "238 单位", "left"),
        (0.692, x_lbl_sub, "基础占比", False, "28.9%", "left"),
        (0.642, x_lbl_sub, "有效密度", False, "95.9%", "left"),
        (0.576, x_lbl, "单元总数", True, "222", "right"),
        (0.526, x_lbl_sub, "核心模块", False, "189", "right"),
        (0.476, x_lbl_sub, "适配单元", False, "31", "right"),
        (0.426, x_lbl_sub, "锚点单元", False, "2", "right"),
    ]
    for y_row, xl, lbl, is_bold, val_str, align in summary_rows:
        fig.text(
            xl, y_row, lbl,
            ha="left", va="center",
            fontsize=16.5, fontweight=("bold" if is_bold else "normal"),
            color=colors["text"],
        )
        xv = x_val if align == "left" else 0.892
        fig.text(
            xv, y_row, val_str,
            ha=align, va="center", fontsize=16.5, color=colors["text"],
        )

    # Right side: 2x2 Legend blocks matching reference styling & pushing width to AR ~1.77
    _draw_legend_block(
        fig, x_bar=0.610, y_top=0.382, y_bot=0.194,
        header="环层 1–2",
        subtitle="正/反向通道\n核心模块",
        note_lines=[],
        swatches=[
            (colors["unknown"], "未标注功能模块"),
            (colors["known"], "已标注功能模块"),
        ],
        colors=colors,
    )
    _draw_legend_block(
        fig, x_bar=0.610, y_top=0.174, y_bot=0.018,
        header="环层 3",
        subtitle="辅助结构单元",
        note_lines=[],
        swatches=[
            (colors["anchor"], "锚点单元"),
            (colors["adapter"], "适配单元"),
        ],
        colors=colors,
    )
    _draw_legend_block(
        fig, x_bar=0.862, y_top=0.382, y_bot=0.222,
        header="环层 4",
        subtitle="基础构成占比",
        note_lines=["外侧 = 偏高", "填充范围：24–38%"],
        swatches=[
            (colors["base_ratio"], "基础构成占比"),
        ],
        colors=colors,
    )
    _draw_legend_block(
        fig, x_bar=0.862, y_top=0.200, y_bot=0.018,
        header="环层 5",
        subtitle="偏移均衡指数",
        note_lines=["外侧 = 偏高", "填充范围：±0.1"],
        swatches=[
            (colors["skew_pos"], "正向偏移 (+)"),
            (colors["skew_neg"], "负向偏移 (−)"),
        ],
        colors=colors,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_path)
