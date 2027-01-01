import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle
from matplotlib.lines import Line2D
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=float)


def _tint(color_hex: str, amount: float = 0.45) -> tuple:
    rgb = _hex_to_rgb(color_hex)
    return tuple(rgb * (1.0 - amount) + amount)


def _get_colors():
    has_override = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if has_override:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 3)[:6]
        c_red = pal[0]
        c_blue = pal[1]
        c_green_bg = _tint(pal[2], 0.35)
        c_blue_bg = _tint(pal[1], 0.42)
        c_tan_bg = _tint(pal[3], 0.35)
        c_red_bg = _tint(pal[0], 0.42)
        c_diamond = pal[4]
        c_highlight = pal[5]
        c_black = "#1F2937"
    else:
        c_red = "#C51C2F"
        c_blue = "#0081AA"
        c_blue_bg = "#8CB1CE"
        c_tan_bg = "#EDD6AA"
        c_green_bg = "#A5BD96"
        c_red_bg = "#CC9999"
        c_diamond = "#F7C825"
        c_highlight = "#D92332"
        c_black = "#181818"

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        c_blue_bg = cm(0.22)
        c_green_bg = cm(0.46)
        c_tan_bg = cm(0.72)
        c_red_bg = cm(0.88)
        c_diamond = cm(0.95)
        c_blue = cm(0.15)
        c_red = cm(0.82)

    return {
        "red": c_red,
        "blue": c_blue,
        "black": c_black,
        "blue_bg": c_blue_bg,
        "tan_bg": c_tan_bg,
        "green_bg": c_green_bg,
        "red_bg": c_red_bg,
        "white_bg": "#FFFFFF",
        "diamond": c_diamond,
        "highlight": c_highlight,
    }


def _smooth(arr: np.ndarray, win: int = 5) -> np.ndarray:
    if win <= 1:
        return arr
    k = np.ones(win) / win
    pad = win // 2
    padded = np.pad(arr, (pad, pad), mode="edge")
    return np.convolve(padded, k, mode="valid")[: len(arr)]


def _rw_noise(rng: np.random.Generator, n: int, scale: float = 0.02, rho: float = 0.85) -> np.ndarray:
    out = np.zeros(n)
    e = rng.normal(0.0, scale, n)
    for i in range(1, n):
        out[i] = rho * out[i - 1] + e[i]
    return out


def _make_tile_curves(kind: str, idx: int, rng: np.random.Generator):
    n = 140
    t = np.linspace(0.0, 1.0, n)

    if kind == "white":
        y_red = 0.50 + rng.normal(0.0, 0.011, n)
        drop_levels = [0.24, 0.18, 0.19, 0.28, 0.34, 0.26, 0.31]
        lvl = drop_levels[idx % len(drop_levels)]
        noise_amp = [0.025, 0.020, 0.045, 0.032, 0.016, 0.010, 0.018][idx % 7]
        y_blue = lvl + (0.50 - lvl) * np.exp(-t / 0.035) + _rw_noise(rng, n, noise_amp * 0.45, 0.72)
        y_blue += rng.normal(0.0, noise_amp * 0.35, n)
        if idx == 1:
            y_blue += 0.10 * np.exp(-((t - 0.48) / 0.02) ** 2)
        elif idx == 2:
            y_blue -= 0.06 * np.sin(2.5 * np.pi * t) * 0.35
        elif idx == 3:
            y_blue -= 0.10 * np.exp(-((t - 0.65) / 0.02) ** 2)
            y_blue -= 0.05 * t
        elif idx in (0, 4, 5):
            y_blue -= 0.05 * t

    elif kind == "blue":
        # Two-humped modulation from sine frequency drift
        amps = [(0.19, 0.25), (0.28, 0.20), (0.28, 0.34), (0.19, 0.22)]
        a1, a2 = amps[idx]
        env1 = np.sin(np.clip(t / 0.49, 0.0, 1.0) * np.pi) ** 1.35
        env2 = np.sin(np.clip((t - 0.48) / 0.52, 0.0, 1.0) * np.pi) ** 1.35
        y_red = 0.50 + a1 * env1 + a2 * env2 + _smooth(_rw_noise(rng, n, 0.014, 0.62), 3)
        b_base = [0.29, 0.27, 0.33, 0.30][idx]
        b_peak_pos = [0.62, 0.64, 0.68, 0.60][idx]
        b_peak_h = [0.16, 0.15, 0.24, 0.11][idx]
        y_blue = (
            b_base
            + (0.50 - b_base) * np.exp(-t / 0.04)
            - 0.09 * np.sin(np.clip(t / 0.48, 0.0, 1.0) * np.pi)
            + b_peak_h * np.exp(-((t - b_peak_pos) / 0.14) ** 2)
            + _rw_noise(rng, n, 0.014, 0.72)
        )

    elif kind == "tan":
        # Dual square-wave plateaus
        p1 = ((t >= 0.24) & (t <= 0.48)).astype(float)
        p2 = ((t >= 0.66) & (t <= 0.89)).astype(float)
        h1, h2 = [(0.14, 0.14), (0.29, 0.32), (0.24, 0.20), (0.19, 0.16)][idx]
        y_red = 0.50 + h1 * p1 + h2 * p2 + _rw_noise(rng, n, 0.011, 0.55)
        b0 = [0.39, 0.35, 0.34, 0.31][idx]
        y_blue = b0 + (0.50 - b0) * np.exp(-t / 0.04) - 0.10 * t + _rw_noise(rng, n, 0.014, 0.76)
        if idx == 1:
            y_blue += 0.25 * np.exp(-((t - 0.24) / 0.018) ** 2)
            y_blue += 0.28 * np.exp(-((t - 0.66) / 0.018) ** 2)
        elif idx == 2:
            y_blue += 0.09 * np.exp(-((t - 0.24) / 0.025) ** 2) - 0.05 * p2

    elif kind == "green":
        # 3-cycle oscillation (with taller 2-peak variant at idx==3)
        if idx == 3:
            w = np.abs(np.sin(2.0 * np.pi * (t - 0.01))) ** 1.85
            amp = 0.39
            y_blue = 0.39 - 0.10 * w + 0.03 * np.cos(4.0 * np.pi * t) + _rw_noise(rng, n, 0.015, 0.68)
        elif idx == 1:
            w = np.abs(np.sin(3.0 * np.pi * t)) ** 1.65
            amp = 0.30
            y_blue = 0.43 - 0.08 * w + 0.03 * np.sin(6.0 * np.pi * t) + _rw_noise(rng, n, 0.022, 0.60)
        elif idx == 4:
            w = np.abs(np.sin(3.0 * np.pi * t)) ** 1.75
            amp = 0.31
            y_blue = 0.39 - 0.14 * w + _rw_noise(rng, n, 0.017, 0.65)
        else:
            w = np.abs(np.sin(3.0 * np.pi * t)) ** 1.45
            amp = [0.10, 0.30, 0.12, 0.39, 0.31, 0.11][idx]
            b_lvl = [0.45, 0.43, 0.35, 0.39, 0.39, 0.40][idx]
            y_blue = b_lvl + (0.50 - b_lvl) * np.exp(-t / 0.04) - 0.10 * t + _rw_noise(rng, n, 0.013, 0.72)
        y_red = 0.50 + amp * w + _rw_noise(rng, n, 0.014 if amp < 0.2 else 0.020, 0.52)

    elif kind == "red":
        # Abrupt step jump at t=0.24
        step = (t >= 0.24).astype(float)
        h = [0.30, 0.22, 0.37][idx]
        ramp = 0.08 * np.clip((t - 0.24) / 0.76, 0.0, 1.0) if idx == 0 else 0.0
        n_amp = [0.042, 0.014, 0.015][idx]
        y_red = 0.50 + (h + ramp) * step + rng.normal(0.0, n_amp, n) * (0.25 + 0.75 * step)
        b_lvl = [0.31, 0.32, 0.31][idx]
        b_pre = [0.45, 0.42, 0.44][idx]
        spike = [0.28, 0.22, 0.28][idx] * np.exp(-((t - 0.24) / 0.020) ** 2) * (t >= 0.22)
        y_blue = np.where(t < 0.24, b_pre, b_lvl + (b_pre - b_lvl) * np.exp(-(t - 0.24) / 0.06))
        y_blue = y_blue + spike + _rw_noise(rng, n, 0.011, 0.70)
    else:
        y_red = np.full(n, 0.5)
        y_blue = np.full(n, 0.3)

    return t, np.clip(y_red, 0.05, 0.96), np.clip(y_blue, 0.05, 0.96)


def _draw_diamond(fig, cx, cy, size_w, size_h, facecolor, edgecolor="none", lw=0.0, zorder=20):
    pts = [
        (cx, cy + size_h),
        (cx + size_w, cy),
        (cx, cy - size_h),
        (cx - size_w, cy),
    ]
    poly = Polygon(
        pts,
        closed=True,
        transform=fig.transFigure,
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        zorder=zorder,
    )
    fig.add_artist(poly)


def _draw_slanted_bar(fig, cx, cy, angle_deg, length_in, thick_in, fig_w, fig_h, color, zorder=22):
    ang = np.deg2rad(angle_deg)
    dx, dy = np.cos(ang), np.sin(ang)
    px, py = -dy, dx
    hl = length_in / 2.0
    ht = thick_in / 2.0
    pts_in = [
        (cx * fig_w + dx * hl + px * ht, cy * fig_h + dy * hl + py * ht),
        (cx * fig_w + dx * hl - px * ht, cy * fig_h + dy * hl - py * ht),
        (cx * fig_w - dx * hl - px * ht, cy * fig_h - dy * hl - py * ht),
        (cx * fig_w - dx * hl + px * ht, cy * fig_h - dy * hl + py * ht),
    ]
    pts = [(x / fig_w, y / fig_h) for x, y in pts_in]
    poly = Polygon(
        pts,
        closed=True,
        transform=fig.transFigure,
        facecolor=color,
        edgecolor="none",
        zorder=zorder,
    )
    fig.add_artist(poly)


def _draw_ring(fig, cx, cy, radius_in, fig_w, fig_h, color, lw=2.6, zorder=23):
    theta = np.linspace(0, 2 * np.pi, 100)
    xs = cx + (radius_in * np.cos(theta)) / fig_w
    ys = cy + (radius_in * np.sin(theta)) / fig_h
    line = Line2D(xs, ys, transform=fig.transFigure, color=color, linewidth=lw, zorder=zorder)
    fig.add_artist(line)


def build_figure() -> plt.Figure:
    rng = np.random.default_rng(20250506)
    C = _get_colors()

    fig_w, fig_h = 7.20, 10.56
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panel a: 6x6 lattice geometry matching reference proportions
    # ------------------------------------------------------------------
    x_left_margin = 0.018
    total_w_fig = 0.964
    sq_w = total_w_fig * (142.0 / 1054.0)
    gap_w = total_w_fig * (40.4 / 1054.0)

    # Compute exact square height in fig coords so every tile is a true 1:1 square
    sq_h = sq_w * (fig_w / fig_h)
    gap_h = gap_w * (fig_w / fig_h)
    y_top_edge = 0.986

    def tile_rect(r: int, c: int):
        x0 = x_left_margin + c * (sq_w + gap_w)
        y0 = y_top_edge - (r + 1) * sq_h - r * gap_h
        return [x0, y0, sq_w, sq_h]

    def vertex_center(vr: int, vc: int):
        cx = x_left_margin + vc * (sq_w + gap_w) - gap_w * 0.5
        cy = y_top_edge - vr * (sq_h + gap_h) + gap_h * 0.5
        return cx, cy

    # (row, col): (kind, idx_within_kind)
    tiles = {
        (0, 2): ("white", 0),
        (0, 4): ("white", 1),
        (1, 0): ("white", 2),
        (1, 1): ("blue", 0),
        (1, 2): ("blue", 1),
        (1, 3): ("tan", 0),
        (1, 4): ("tan", 1),
        (2, 1): ("blue", 2),
        (2, 2): ("blue", 3),
        (2, 3): ("tan", 2),
        (2, 4): ("tan", 3),
        (2, 5): ("white", 3),
        (3, 0): ("white", 4),
        (3, 1): ("white", 5),
        (3, 2): ("white", 6),
        (3, 3): ("green", 0),
        (3, 4): ("green", 1),
        (4, 1): ("red", 0),
        (4, 2): ("red", 1),
        (4, 3): ("green", 2),
        (4, 4): ("green", 3),
        (4, 5): ("green", 4),
        (5, 1): ("red", 2),
        (5, 3): ("green", 5),
    }

    bg_map = {
        "white": C["white_bg"],
        "blue": C["blue_bg"],
        "tan": C["tan_bg"],
        "green": C["green_bg"],
        "red": C["red_bg"],
    }

    for (r, c), (kind, idx) in tiles.items():
        ax = fig.add_axes(tile_rect(r, c))
        ax.set_facecolor(bg_map[kind])
        t, y_red, y_blue = _make_tile_curves(kind, idx, rng)

        if kind != "white":
            ax.axhline(0.50, color="#FFFFFF", linewidth=1.35, zorder=1)
        ax.plot(t, y_red, color=C["red"], linewidth=1.42, solid_capstyle="round", zorder=3)
        ax.plot(t, y_blue, color=C["blue"], linewidth=1.42, solid_capstyle="round", zorder=2)

        ax.set_xlim(0.0, 1.0)
        ax.set_ylim(0.0, 1.0)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_color("#222222")
            sp.set_linewidth(1.55)

    # Corner markers (yellow diamonds + red highlight shapes)
    d_w = 0.0130
    d_h = d_w * (fig_w / fig_h)
    red_bars = {
        (2, 4): 45.0,
        (4, 4): -45.0,
        (4, 5): 45.0,
        (5, 4): 45.0,
    }

    for vr in range(1, 6):
        for vc in range(1, 6):
            cx, cy = vertex_center(vr, vc)
            if (vr, vc) == (2, 2):
                # Hollow red diamond enclosing yellow diamond
                _draw_diamond(
                    fig, cx, cy, d_w * 2.15, d_h * 2.15,
                    facecolor="none", edgecolor=C["highlight"], lw=3.2, zorder=22,
                )
                _draw_diamond(fig, cx, cy, d_w, d_h, facecolor=C["diamond"], zorder=23)
            elif (vr, vc) == (5, 2):
                # Red hollow ring (matches XY amplitude marker in panel b)
                _draw_ring(fig, cx, cy, radius_in=0.132, fig_w=fig_w, fig_h=fig_h, color=C["highlight"], lw=3.2)
            elif (vr, vc) in red_bars:
                _draw_slanted_bar(
                    fig, cx, cy,
                    angle_deg=red_bars[(vr, vc)],
                    length_in=0.30, thick_in=0.11,
                    fig_w=fig_w, fig_h=fig_h,
                    color=C["highlight"],
                )
            else:
                _draw_diamond(fig, cx, cy, d_w, d_h, facecolor=C["diamond"], zorder=21)

    # Panel a label & mini axis key in top-left blank area
    fig.text(0.018, 0.986, "a", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")

    key_ax = fig.add_axes([0.088, 0.916, 0.068, 0.046])
    key_ax.set_xlim(0, 1)
    key_ax.set_ylim(0, 1)
    key_ax.axis("off")
    key_ax.annotate(
        "", xy=(0.08, 0.56), xytext=(0.08, 0.08),
        arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.22", color="#111111", lw=1.1),
    )
    key_ax.annotate(
        "", xy=(0.68, 0.08), xytext=(0.08, 0.08),
        arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.22", color="#111111", lw=1.1),
    )
    fig.text(0.090, 0.949, "检测误差率（归一化）", fontsize=9.8, color="#111111", ha="left", va="bottom")
    fig.text(0.145, 0.919, "轮次", fontsize=9.8, color="#111111", ha="left", va="center")

    # Legend in bottom-right blank space of panel a
    leg_handles = [
        Line2D([0], [0], color=C["red"], lw=2.4, label="固定控制策略"),
        Line2D([0], [0], color=C["blue"], lw=2.4, label="强化学习调控"),
        Line2D([0], [0], color=C["black"], lw=2.4, label="含解码协同调控"),
    ]
    fig.legend(
        handles=leg_handles,
        loc="lower left",
        bbox_to_anchor=(0.665, 0.326),
        frameon=False,
        fontsize=10.5,
        handlelength=1.20,
        handletextpad=0.58,
        labelspacing=0.88,
    )

    # ------------------------------------------------------------------
    # Panel b: Control parameters (2 stacked subplots)
    # ------------------------------------------------------------------
    fig.text(0.018, 0.296, "b", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")
    ep_b = np.linspace(0, 1200, 300)

    # Top: XY amplitude step
    ax_b1 = fig.add_axes([0.098, 0.172, 0.292, 0.102])
    step_target = np.where(ep_b < 255, 0.0, -1.0)
    amp_track = np.zeros_like(ep_b)
    for i, x in enumerate(ep_b):
        if x < 255:
            amp_track[i] = 0.055 * np.sin(np.pi * x / 255.0) ** 0.65
        else:
            amp_track[i] = -1.0 + 1.04 * np.exp(-(x - 255) / 145.0)
    amp_track += _rw_noise(rng, len(ep_b), 0.012, 0.80)
    amp_track[0] = 0.0
    amp_track = np.clip(amp_track, -1.03, 0.12)

    ax_b1.plot(ep_b, step_target, color=C["blue"], linestyle=(0, (3.2, 1.8)), linewidth=1.65, zorder=2)
    ax_b1.plot(ep_b, amp_track, color=C["blue"], linewidth=1.75, zorder=3)
    ax_b1.set_xlim(-60, 1240)
    ax_b1.set_ylim(-1.08, 0.22)
    ax_b1.set_yticks([0, -1])
    ax_b1.set_yticklabels(["0", "−1"], fontsize=9.8)
    ax_b1.set_xticks([])
    ax_b1.tick_params(axis="y", direction="in", length=4.0, width=0.85, pad=4)
    ax_b1.spines["top"].set_visible(False)
    ax_b1.spines["right"].set_visible(False)
    ax_b1.spines["bottom"].set_visible(False)
    ax_b1.spines["left"].set_linewidth(0.85)
    ax_b1.spines["left"].set_color("#333333")
    ax_b1.text(815, -0.02, "XY 幅值", fontsize=10.5, ha="center", va="center", color="#111111")
    ax_b1.scatter([815], [-0.36], s=230, facecolors="none", edgecolors=C["highlight"], linewidths=2.2, zorder=5)

    # Bottom: XY frequency sine
    ax_b2 = fig.add_axes([0.098, 0.058, 0.292, 0.102])
    sin_target = -np.sin(2.0 * np.pi * ep_b / 1200.0)
    sin_track = -0.66 * np.sin(2.0 * np.pi * (ep_b - 60) / 1360.0) * (1.0 - np.exp(-ep_b / 90.0))
    sin_track += _rw_noise(rng, len(ep_b), 0.011, 0.85)
    sin_track[0] = 0.0

    ax_b2.plot(ep_b, sin_target, color=C["blue"], linestyle=(0, (3.2, 1.8)), linewidth=1.65, zorder=2)
    ax_b2.plot(ep_b, sin_track, color=C["blue"], linewidth=1.75, zorder=3)
    ax_b2.set_xlim(-60, 1240)
    ax_b2.set_ylim(-1.22, 1.22)
    ax_b2.set_yticks([1, 0, -1])
    ax_b2.set_yticklabels(["+1", "0", "−1"], fontsize=9.8)
    ax_b2.set_xticks([0, 500, 1000])
    ax_b2.set_xticklabels(["0", "500", "1,000"], fontsize=9.8)
    ax_b2.set_xlabel("轮次", fontsize=10.8, labelpad=4)
    ax_b2.tick_params(axis="both", direction="in", length=4.0, width=0.85, pad=4)
    ax_b2.spines["top"].set_visible(False)
    ax_b2.spines["right"].set_visible(False)
    ax_b2.spines["left"].set_linewidth(0.85)
    ax_b2.spines["bottom"].set_linewidth(0.85)
    ax_b2.spines["left"].set_color("#333333")
    ax_b2.spines["bottom"].set_color("#333333")
    ax_b2.text(320, 0.90, "XY 频率", fontsize=10.5, ha="center", va="center", color="#111111")
    ax_b2.scatter([320], [0.35], s=185, marker="D", facecolors="none", edgecolors=C["highlight"], linewidths=2.2, zorder=5)

    # Shared y-axis label for panel b
    fig.text(0.025, 0.165, "控制参数", fontsize=10.8, rotation=90, ha="center", va="center", color="#111111")

    # ------------------------------------------------------------------
    # Panel c: Normalized logical error rate + right-side histogram
    # ------------------------------------------------------------------
    fig.text(0.454, 0.296, "c", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")

    n_c = 280
    ep_c = np.linspace(0, 1100, n_c)

    # Red: fixed control policy (two broad noisy peaks ~1.28 and ~1.34)
    ler_red_base = (
        1.02
        + 0.24 * np.exp(-((ep_c - 320) / 140.0) ** 2)
        + 0.09 * np.exp(-((ep_c - 560) / 140.0) ** 2)
        + 0.30 * np.exp(-((ep_c - 880) / 125.0) ** 2)
        + 0.09 * np.exp(-((ep_c - 1060) / 80.0) ** 2)
    )
    ler_red = ler_red_base + _rw_noise(rng, n_c, 0.024, 0.70)
    ler_red[0] = 1.00
    ler_red = np.clip(ler_red, 1.00, 1.39)

    # Blue: RL steering (rapid initial drop to ~0.88)
    ler_blue = (
        0.875
        + 0.125 * np.exp(-ep_c / 14.0)
        + 0.045 * np.exp(-((ep_c - 255) / 22.0) ** 2)
        + 0.055 * np.exp(-((ep_c - 815) / 70.0) ** 2)
        - 0.040 * np.exp(-((ep_c - 1040) / 90.0) ** 2)
        + _rw_noise(rng, n_c, 0.011, 0.76)
    )
    ler_blue[0] = 1.00
    ler_blue = np.clip(ler_blue, 0.80, 1.00)

    # Black: including decoder steering (stays near ~0.80)
    ler_black = (
        0.805
        + 0.075 * np.exp(-ep_c / 18.0)
        + 0.050 * np.exp(-((ep_c - 255) / 20.0) ** 2)
        + 0.032 * np.exp(-((ep_c - 815) / 75.0) ** 2)
        - 0.038 * np.exp(-((ep_c - 1050) / 85.0) ** 2)
        + _rw_noise(rng, n_c, 0.0095, 0.72)
    )
    ler_black = np.clip(ler_black, 0.74, 0.89)

    ax_c = fig.add_axes([0.538, 0.058, 0.349, 0.216])
    ax_c.axhline(1.0, color="#111111", linestyle=(0, (4.0, 2.5)), linewidth=1.1, zorder=1)
    ax_c.plot(ep_c, ler_red, color=C["red"], linewidth=1.45, zorder=4)
    ax_c.plot(ep_c, ler_blue, color=C["blue"], linewidth=1.45, zorder=3)
    ax_c.plot(ep_c, ler_black, color=C["black"], linewidth=1.45, zorder=2)

    ax_c.set_xlim(-60, 1150)
    ax_c.set_ylim(0.71, 1.42)
    ax_c.set_yticks([0.8, 1.0, 1.2, 1.4])
    ax_c.set_yticklabels(["0.8", "1.0", "1.2", "1.4"], fontsize=9.8)
    ax_c.set_xticks([0, 500, 1000])
    ax_c.set_xticklabels(["0", "500", "1,000"], fontsize=9.8)
    ax_c.set_xlabel("轮次", fontsize=10.8, labelpad=4)
    ax_c.set_ylabel("逻辑误差率（归一化）", fontsize=10.8, labelpad=8)
    ax_c.tick_params(axis="both", direction="in", length=4.0, width=0.85, pad=4)
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.85)
    ax_c.spines["bottom"].set_linewidth(0.85)
    ax_c.spines["left"].set_color("#333333")
    ax_c.spines["bottom"].set_color("#333333")

    # Right-side horizontal histogram sharing y-range
    ax_h = fig.add_axes([0.901, 0.058, 0.080, 0.216])
    bins = np.linspace(0.71, 1.42, 85)
    ax_h.hist(ler_red, bins=bins, orientation="horizontal", color=C["red"], edgecolor="none", alpha=0.95)
    ax_h.hist(ler_blue, bins=bins, orientation="horizontal", color=C["blue"], edgecolor="none", alpha=0.95)
    ax_h.hist(ler_black, bins=bins, orientation="horizontal", color=C["black"], edgecolor="none", alpha=0.95)

    ax_h.set_ylim(0.71, 1.42)
    ax_h.set_xticks([])
    ax_h.set_yticks([])
    ax_h.spines["top"].set_visible(False)
    ax_h.spines["right"].set_visible(False)
    ax_h.spines["left"].set_linewidth(0.85)
    ax_h.spines["bottom"].set_linewidth(0.85)
    ax_h.spines["left"].set_color("#333333")
    ax_h.spines["bottom"].set_color("#333333")

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
