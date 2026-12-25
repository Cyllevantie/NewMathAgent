# -*- coding: utf-8 -*-
"""1:1 replication of d00462: Multi-channel sequence synteny ribbon alignment diagram."""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.path import Path as MplPath
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return exact reference palette by default, or theme-recolored palette when requested."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) < 6:
            pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]
        def _tint_hex(hx, frac=0.62):
            hx = hx.lstrip("#")
            r, g, b = int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)
            r = int(r * (1 - frac) + 255 * frac)
            g = int(g * (1 - frac) + 255 * frac)
            b = int(b * (1 - frac) + 255 * frac)
            return f"#{r:02X}{g:02X}{b:02X}"
        return {
            "h1": pal[0],
            "h2": pal[1],
            "syn": _tint_hex(pal[3], 0.58),
            "inv": pal[4],
            "tr": pal[2],
            "dup": pal[5],
        }
    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        def _hex(v):
            rgba = cm(v)
            return matplotlib.colors.to_hex(rgba[:3])
        def _tint_rgba(v, frac=0.55):
            r, g, b = cm(v)[:3]
            return (r * (1 - frac) + frac, g * (1 - frac) + frac, b * (1 - frac) + frac)
        return {
            "h1": _hex(0.15),
            "h2": _hex(0.85),
            "syn": _tint_rgba(0.45, 0.52),
            "inv": _hex(0.95),
            "tr": _hex(0.62),
            "dup": _hex(0.30),
        }

    return {
        "h1": "#FF8010",   # 通道A (orange bar)
        "h2": "#1F77B4",   # 通道B (blue bar)
        "syn": "#E5E5E5",  # 共序区 (light gray)
        "inv": "#FFA81A",  # 反向区 (amber/orange-yellow)
        "tr": "#99CA3C",   # 跨位区 (yellow-green)
        "dup": "#2AC8FF",  # 复用区 (sky blue)
    }


def _bezier_ribbon(ax, x0_top, x1_top, y_top, x0_bot, x1_bot, y_bot,
                   facecolor, alpha=1.0, zorder=2, curve_frac=0.52, edgecolor="none", lw=0.0):
    """Draw a smooth vertical cubic Bézier ribbon connecting [x0_top, x1_top] to [x0_bot, x1_bot]."""
    dy = y_bot - y_top
    cy1 = y_top + dy * curve_frac
    cy2 = y_bot - dy * curve_frac

    verts = [
        (x0_top, y_top),
        (x0_top, cy1), (x0_bot, cy2), (x0_bot, y_bot),
        (x1_bot, y_bot),
        (x1_bot, cy2), (x1_top, cy1), (x1_top, y_top),
        (x0_top, y_top),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.LINETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.CLOSEPOLY,
    ]
    patch = patches.PathPatch(
        MplPath(verts, codes),
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        alpha=alpha,
        zorder=zorder,
        antialiased=True,
    )
    ax.add_patch(patch)


def _diagonal_band(ax, x0_top, x1_top, y_top, x0_bot, x1_bot, y_bot,
                   facecolor, alpha=0.90, zorder=4, half_w=4.3):
    """Draw a sweeping translocation ribbon with true uniform perpendicular thickness."""
    dy = y_bot - y_top
    xc_top = 0.5 * (x0_top + x1_top)
    xc_bot = 0.5 * (x0_bot + x1_bot)

    t = np.linspace(0.0, 1.0, 160)
    # Graceful bow matching plotsr/SyRI exact arc profile (sweeping wide across the gap)
    s_arc = np.where(t <= 0.5, 0.5 * (2.0 * t) ** 0.72, 1.0 - 0.5 * (2.0 * (1.0 - t)) ** 0.72)
    xc = xc_top + (xc_bot - xc_top) * s_arc
    ys = y_top + dy * t

    # True perpendicular normal vector (1 data unit x == 1 data unit y)
    dx_dt = np.gradient(xc)
    dy_dt = np.gradient(ys)
    norm = np.hypot(dx_dt, dy_dt)
    norm = np.where(norm < 1e-6, 1.0, norm)
    nx = -dy_dt / norm
    ny = dx_dt / norm

    xl = xc - nx * half_w
    yl = np.clip(ys - ny * half_w, y_top, y_bot)
    xr = xc + nx * half_w
    yr = np.clip(ys + ny * half_w, y_top, y_bot)

    xs_poly = np.concatenate([xl, xr[::-1]])
    ys_poly = np.concatenate([yl, yr[::-1]])
    poly = patches.Polygon(
        np.column_stack([xs_poly, ys_poly]),
        closed=True,
        facecolor=facecolor,
        edgecolor="none",
        alpha=alpha,
        zorder=zorder,
        antialiased=True,
    )
    ax.add_patch(poly)


def _draw_syntenic_background(ax, bars, rng, colors):
    """Draw dense light-gray syntenic ribbons with subtle white gaps and organic wavy drift."""
    # Define cumulative coordinate warping functions for each bar (mapping canonical [0,1] -> x)
    # So ribbons flow seamlessly across all 6 tracks like real haplotype genomes.
    def _track_x(track_idx, u):
        x0, x1 = bars[track_idx]["x0"], bars[track_idx]["x1"]
        # Anchor junction (区段1/区段2 boundary) smoothly tracks the black triangles
        j_frac = (bars[track_idx]["tri_x"] - x0) / (x1 - x0)
        # Piecewise smooth stretch between [0, 0.615] -> [0, j_frac] and [0.615, 1.0] -> [j_frac, 1.0]
        u_j = 0.615
        v = np.where(
            u <= u_j,
            (u / u_j) * j_frac,
            j_frac + ((u - u_j) / (1.0 - u_j)) * (1.0 - j_frac),
        )
        # Subtle internal waviness unique per track (matching organic genome indels)
        phase = track_idx * 1.15
        wobble = 0.008 * np.sin(2.5 * np.pi * u + phase) * np.sin(np.pi * u)
        return x0 + (x1 - x0) * np.clip(v + wobble, 0.0, 1.0)

    # Create dense blocks covering [0, 1] with occasional fine white gaps
    n_blocks = 128
    u_edges = np.linspace(0.0, 1.0, n_blocks + 1)
    # Jitter internal edges slightly
    jitter = rng.uniform(-0.0018, 0.0018, size=n_blocks - 1)
    u_edges[1:-1] = np.clip(u_edges[1:-1] + jitter, 0.002, 0.998)
    u_edges.sort()

    for i in range(len(bars) - 1):
        y_top = bars[i]["y"] + bars[i]["h"] / 2.0
        y_bot = bars[i + 1]["y"] - bars[i + 1]["h"] / 2.0

        # Small horizontal indel shifts per gap
        shift_a = rng.normal(0.0, 0.003, size=n_blocks)
        shift_b = rng.normal(0.0, 0.003, size=n_blocks)

        for k in range(n_blocks):
            ua0, ua1 = u_edges[k], u_edges[k + 1]
            # Leave tiny white hairline gaps between ~30% of blocks for crisp SyRI texture
            gap = rng.uniform(0.0005, 0.0026) if rng.random() < 0.38 else 0.0003
            if ua1 - ua0 <= gap * 2.2:
                continue
            xa0 = _track_x(i, ua0 + gap * 0.5 + shift_a[k] * 0.3)
            xa1 = _track_x(i, ua1 - gap * 0.5 + shift_a[k] * 0.3)
            xb0 = _track_x(i + 1, ua0 + gap * 0.5 + shift_b[k] * 0.3)
            xb1 = _track_x(i + 1, ua1 - gap * 0.5 + shift_b[k] * 0.3)
            # Subtle shade variation inside syntenic blocks for realistic layered depth
            _bezier_ribbon(
                ax, xa0, xa1, y_top, xb0, xb1, y_bot,
                facecolor=colors["syn"], alpha=0.90, zorder=1,
            )

        # Overlay a few delicate light-gray fiber lines (sub-block edges) matching reference texture
        for _ in range(28):
            u = rng.uniform(0.01, 0.99)
            w = rng.uniform(0.001, 0.003)
            xa0 = _track_x(i, u)
            xb0 = _track_x(i + 1, u + rng.normal(0, 0.002))
            _bezier_ribbon(
                ax, xa0, xa0 + w * 600, y_top, xb0, xb0 + w * 600, y_bot,
                facecolor="#D7D7D7" if colors["syn"] == "#E5E5E5" else colors["syn"],
                alpha=0.35, zorder=1.5,
            )


def _draw_inversions(ax, bars, rng, colors):
    """Draw thin scattered inversion slivers plus the signature wider twisted hourglass inversions."""
    inv_c = colors["inv"]

    # 1. Scattered thin inversion ribbons across all 5 gaps (faithful density to reference)
    sliver_specs = [
        # gap 0 (工况A-1 -> 工况A-2)
        [(312, 314, 1.5), (342, 344, 1.2), (378, 380, 1.0), (412, 414, 1.4), (475, 478, 1.5),
         (520, 522, 1.2), (534, 537, 2.2), (558, 560, 1.2), (618, 620, 1.4), (636, 639, 1.3),
         (684, 686, 1.5), (710, 712, 1.0), (776, 779, 2.0), (808, 811, 1.5), (890, 892, 1.0)],
        # gap 1 (工况A-2 -> 工况B-1)
        [(314, 317, 1.4), (350, 353, 1.5), (390, 392, 1.2), (416, 419, 1.6), (482, 485, 1.8),
         (514, 517, 1.4), (566, 569, 1.3), (620, 622, 1.2), (642, 645, 1.5),
         (705, 708, 1.5), (722, 725, 1.3), (828, 831, 1.8)],
        # gap 2 (工况B-1 -> 工况B-2)
        [(315, 318, 1.3), (382, 386, 2.2), (420, 422, 1.2), (488, 491, 1.4), (530, 533, 1.8),
         (586, 589, 1.3), (638, 640, 1.4), (726, 729, 1.5), (768, 771, 2.0), (812, 815, 1.5),
         (845, 848, 1.6)],
        # gap 3 (工况B-2 -> 工况C-1)
        [(324, 327, 2.8), (376, 378, 1.5), (414, 417, 1.3), (455, 459, 2.2), (480, 483, 1.8),
         (520, 524, 2.0), (540, 543, 1.5), (595, 599, 2.5), (618, 621, 1.8), (640, 643, 1.4),
         (684, 687, 1.6), (720, 723, 1.5), (748, 751, 1.6), (795, 801, 4.5), (840, 845, 3.8)],
        # gap 4 (工况C-1 -> 工况C-2)
        [(334, 338, 2.5), (384, 387, 1.5), (428, 432, 1.4), (446, 452, 3.5), (488, 492, 1.8),
         (528, 531, 2.0), (558, 561, 1.5), (602, 606, 2.2), (636, 640, 2.0),
         (708, 711, 1.4), (744, 748, 1.8), (784, 789, 3.0), (826, 833, 4.8), (875, 881, 3.8)],
    ]

    for i, specs in enumerate(sliver_specs):
        y_top = bars[i]["y"] + bars[i]["h"] / 2.0
        y_bot = bars[i + 1]["y"] - bars[i + 1]["h"] / 2.0
        # Account for gentle rightward shift of 区段2 when bar width changes
        dx_right = bars[i + 1]["x1"] - bars[i]["x1"]
        for x_t, x_t1, w in specs:
            frac = np.clip((x_t - 650.0) / 280.0, 0.0, 1.0)
            dx = frac * dx_right * 0.85 + rng.normal(0.0, 3.0)
            # Small twist/shift for natural inversion look
            _bezier_ribbon(
                ax, x_t, x_t + w, y_top,
                x_t + dx + w * 0.25, x_t + dx - w * 0.25 + w * 1.15, y_bot,
                facecolor=inv_c, alpha=0.82, zorder=2.5,
            )

    # 2. Prominent leftmost amber inversion edge bar in Gap 1 (工况A-2 -> 工况B-1)
    _bezier_ribbon(
        ax, 265.0, 273.5, bars[1]["y"] + bars[1]["h"] / 2.0,
        265.0, 273.5, bars[2]["y"] - bars[2]["h"] / 2.0,
        facecolor=inv_c, alpha=0.92, zorder=3.0,
    )

    # 3. Signature wide amber gently-waisted inversions in 区段2 (right side, matching reference)
    def _waisted_ribbon(x0t, x1t, yt, x0b, x1b, yb, pinch=0.22):
        xm_t, w_t = 0.5 * (x0t + x1t), 0.5 * (x1t - x0t)
        xm_b, w_b = 0.5 * (x0b + x1b), 0.5 * (x1b - x0b)
        t = np.linspace(0.0, 1.0, 60)
        s = 3.0 * t**2 - 2.0 * t**3
        xc = xm_t + (xm_b - xm_t) * s
        hw = (w_t + (w_b - w_t) * s) * (1.0 - pinch * np.sin(np.pi * t))
        ys = yt + (yb - yt) * t
        xs_poly = np.concatenate([xc - hw, (xc + hw)[::-1]])
        ys_poly = np.concatenate([ys, ys[::-1]])
        ax.add_patch(patches.Polygon(
            np.column_stack([xs_poly, ys_poly]),
            closed=True, facecolor=inv_c, edgecolor="none", alpha=0.88, zorder=3.0, antialiased=True,
        ))

    # Gap 0 (工况A-1 -> 工况A-2)
    y0_b = bars[0]["y"] + bars[0]["h"] / 2.0
    y1_t = bars[1]["y"] - bars[1]["h"] / 2.0
    _waisted_ribbon(730.0, 754.0, y0_b, 744.0, 768.0, y1_t, pinch=0.18)
    _waisted_ribbon(846.0, 868.0, y0_b, 852.0, 866.0, y1_t, pinch=0.28)

    # Gap 1 (工况A-2 -> 工况B-1)
    y1_b = bars[1]["y"] + bars[1]["h"] / 2.0
    y2_t = bars[2]["y"] - bars[2]["h"] / 2.0
    _waisted_ribbon(745.0, 768.0, y1_b, 772.0, 800.0, y2_t, pinch=0.20)
    _waisted_ribbon(853.0, 867.0, y1_b, 878.0, 906.0, y2_t, pinch=0.18)


def _draw_duplications(ax, bars, colors):
    """Draw the crisp sky-blue duplication ribbons just right of the junction in Gap 0."""
    y0_b = bars[0]["y"] + bars[0]["h"] / 2.0
    y1_t = bars[1]["y"] - bars[1]["h"] / 2.0
    dup_c = colors["dup"]
    _bezier_ribbon(ax, 661.0, 663.5, y0_b, 662.5, 665.0, y1_t, facecolor=dup_c, alpha=0.92, zorder=3.3)
    _bezier_ribbon(ax, 692.5, 695.0, y0_b, 695.5, 698.0, y1_t, facecolor=dup_c, alpha=0.92, zorder=3.3)
    _bezier_ribbon(ax, 696.8, 699.2, y0_b, 701.0, 703.2, y1_t, facecolor=dup_c, alpha=0.88, zorder=3.3)


def _draw_translocations(ax, bars, colors):
    """Draw the iconic giant green X translocation ribbons (gaps 0-2) and central S-curves (gaps 3-4)."""
    tr_c = colors["tr"]

    # Gaps 0, 1, 2: Giant sweeping X crossings
    for i in range(3):
        y_top = bars[i]["y"] + bars[i]["h"] / 2.0
        y_bot = bars[i + 1]["y"] - bars[i + 1]["h"] / 2.0
        x0t, x1t = bars[i]["x0"], bars[i]["x1"]
        x0b, x1b = bars[i + 1]["x0"], bars[i + 1]["x1"]
        w = 10.5

        # Top-left -> Bottom-right
        _diagonal_band(ax, x0t, x0t + w, y_top, x1b - w, x1b, y_bot, facecolor=tr_c, alpha=0.88, zorder=4.0, half_w=4.3)
        # Top-right -> Bottom-left
        _diagonal_band(ax, x1t - w, x1t, y_top, x0b, x0b + w, y_bot, facecolor=tr_c, alpha=0.88, zorder=4.1, half_w=4.3)

    # Extra crisp vertical translocation lines in Gap 0 区段2 (matching reference)
    y0_b = bars[0]["y"] + bars[0]["h"] / 2.0
    y1_t = bars[1]["y"] - bars[1]["h"] / 2.0
    _bezier_ribbon(ax, 786.5, 794.0, y0_b, 790.5, 798.0, y1_t, facecolor=tr_c, alpha=0.86, zorder=3.6)
    _bezier_ribbon(ax, 703.0, 706.0, y0_b, 706.0, 709.0, y1_t, facecolor=tr_c, alpha=0.75, zorder=3.6)

    # Subtle outer right thin green hairline in Gap 1 (matching reference)
    y1_b = bars[1]["y"] + bars[1]["h"] / 2.0
    y2_t = bars[2]["y"] - bars[2]["h"] / 2.0
    _bezier_ribbon(ax, 882.0, 884.0, y1_b, 922.0, 924.0, y2_t, facecolor=tr_c, alpha=0.78, zorder=3.6)

    # Gap 3 (工况B-2 -> 工况C-1): Two parallel S-curve green ribbons curving right to the junction
    y3_b = bars[3]["y"] + bars[3]["h"] / 2.0
    y4_t = bars[4]["y"] - bars[4]["h"] / 2.0
    _bezier_ribbon(ax, 645.5, 651.5, y3_b, 687.5, 693.0, y4_t, facecolor=tr_c, alpha=0.92, zorder=4.0)
    _bezier_ribbon(ax, 655.0, 661.0, y3_b, 695.0, 700.5, y4_t, facecolor=tr_c, alpha=0.92, zorder=4.0)
    # Fine green sweeping arc to the left of junction
    _bezier_ribbon(ax, 720.0, 722.0, y3_b, 603.0, 605.2, y4_t, facecolor=tr_c, alpha=0.80, zorder=3.8)

    # Gap 4 (工况C-1 -> 工况C-2): Continuation curving back left to Bar 5 triangle
    y4_b = bars[4]["y"] + bars[4]["h"] / 2.0
    y5_t = bars[5]["y"] - bars[5]["h"] / 2.0
    _bezier_ribbon(ax, 687.5, 693.0, y4_b, 647.5, 653.0, y5_t, facecolor=tr_c, alpha=0.92, zorder=4.0)
    _bezier_ribbon(ax, 695.0, 700.5, y4_b, 656.5, 662.0, y5_t, facecolor=tr_c, alpha=0.92, zorder=4.0)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    rng = np.random.default_rng(42)

    # Match reference aspect ratio exactly (1030 x 946 => AR = 1.0888)
    W_REF, H_REF = 1030.0, 946.0
    fig = plt.figure(figsize=(W_REF / 150.0, H_REF / 150.0), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(14.0, 1016.0)
    ax.set_ylim(928.0, 18.0)  # y downwards to match pixel layout precisely
    ax.axis("off")

    # Track definitions (measured directly from reference image)
    bars = [
        {"label": "工况A-1", "y": 199.0, "h": 9.5, "x0": 268.0, "x1": 908.0, "kind": "h1", "tri_x": 657.6, "tri_dir": "v"},
        {"label": "工况A-2", "y": 329.0, "h": 9.5, "x0": 265.0, "x1": 915.0, "kind": "h2", "tri_x": 659.7, "tri_dir": "^"},
        {"label": "工况B-1", "y": 458.0, "h": 9.5, "x0": 265.0, "x1": 961.0, "kind": "h1", "tri_x": 692.8, "tri_dir": "v"},
        {"label": "工况B-2", "y": 588.0, "h": 9.5, "x0": 265.0, "x1": 907.0, "kind": "h2", "tri_x": 658.3, "tri_dir": "^"},
        {"label": "工况C-1", "y": 717.5, "h": 9.5, "x0": 268.0, "x1": 965.0, "kind": "h1", "tri_x": 696.5, "tri_dir": "v"},
        {"label": "工况C-2", "y": 847.0, "h": 9.5, "x0": 268.0, "x1": 905.0, "kind": "h2", "tri_x": 658.9, "tri_dir": "^"},
    ]

    # 1. Draw ribbon layers (back -> front)
    _draw_syntenic_background(ax, bars, rng, colors)
    _draw_inversions(ax, bars, rng, colors)
    _draw_duplications(ax, bars, colors)
    _draw_translocations(ax, bars, colors)

    # 2. Draw horizontal sequence bars, labels, and anchor triangles
    for b in bars:
        bar_c = colors[b["kind"]]
        rect = patches.Rectangle(
            (b["x0"], b["y"] - b["h"] / 2.0),
            b["x1"] - b["x0"],
            b["h"],
            facecolor=bar_c,
            edgecolor="none",
            zorder=6.0,
        )
        ax.add_patch(rect)

        # Left track label (right-aligned, crisp black sans-serif)
        ax.text(
            238.0, b["y"] + 1.0, b["label"],
            fontsize=11.2, color="#111111", ha="right", va="center", fontweight="normal",
        )

        # Black triangle marker at 区段1/区段2 junction
        tx = b["tri_x"]
        if b["tri_dir"] == "v":
            # Downward triangle sitting slightly above bottom edge of bar
            tri_y = b["y"] + 1.5
            pts = np.array([[tx - 9.5, tri_y - 10.5], [tx + 9.5, tri_y - 10.5], [tx, tri_y + 7.0]])
            if b["label"] in ("工况B-1", "工况C-1"):
                # Slightly shifted right & sits on bar
                pts = np.array([[tx - 9.5, b["y"] - 4.5], [tx + 9.5, b["y"] - 4.5], [tx, b["y"] + 13.5]])
            else:
                pts = np.array([[tx - 9.5, b["y"] - 7.5], [tx + 9.5, b["y"] - 7.5], [tx, b["y"] + 10.5]])
        else:
            # Upward triangle sitting at junction
            pts = np.array([[tx - 10.0, b["y"] + 6.0], [tx + 10.0, b["y"] + 6.0], [tx, b["y"] - 12.5]])
        ax.add_patch(patches.Polygon(pts, closed=True, facecolor="#000000", edgecolor="none", zorder=8.0))

    # 3. Top segment labels: 区段1 & 区段2
    ax.text(468.0, 173.0, "区段1", fontsize=11.8, color="#111111", ha="center", va="center")
    ax.text(775.0, 173.0, "区段2", fontsize=11.8, color="#111111", ha="center", va="center")

    # 4. Crisp annotation arrows
    arrow_kw = dict(arrowstyle="-|>,head_width=0.22,head_length=0.35", color="#000000", lw=1.15, shrinkA=0, shrinkB=0)
    # Top bar (工况A-1): vertical downward arrows at left & right ends
    ax.annotate("", xy=(270.0, 191.0), xytext=(270.0, 152.0), arrowprops=arrow_kw, zorder=9)
    ax.annotate("", xy=(907.0, 191.0), xytext=(907.0, 152.0), arrowprops=arrow_kw, zorder=9)
    # 3rd bar (工况B-1): diagonal inward arrows at left & right ends
    ax.annotate("", xy=(262.0, 452.0), xytext=(240.0, 424.0), arrowprops=arrow_kw, zorder=9)
    ax.annotate("", xy=(964.0, 452.0), xytext=(986.0, 424.0), arrowprops=arrow_kw, zorder=9)
    # Bottom bar (工况C-2): two parallel small upward vertical arrows near junction
    ax.annotate("", xy=(648.0, 859.0), xytext=(648.0, 895.0), arrowprops=arrow_kw, zorder=9)
    ax.annotate("", xy=(670.0, 859.0), xytext=(670.0, 895.0), arrowprops=arrow_kw, zorder=9)

    # 5. Scale bar (100 单位) below bottom left
    sb_x0, sb_x1, sb_y = 267.0, 447.0, 870.0
    ax.plot([sb_x0, sb_x1], [sb_y, sb_y], color="#000000", lw=1.25, zorder=9)
    ax.plot([sb_x0, sb_x0], [sb_y - 7.5, sb_y + 7.5], color="#000000", lw=1.25, zorder=9)
    ax.plot([sb_x1, sb_x1], [sb_y - 7.5, sb_y + 7.5], color="#000000", lw=1.25, zorder=9)
    ax.text(0.5 * (sb_x0 + sb_x1), sb_y + 24.0, "100 单位", fontsize=11.5, color="#111111", ha="center", va="center")

    # 6. Top panel letter 'b'
    ax.text(44.0, 56.0, "b", fontsize=16.5, fontweight="bold", color="#000000", ha="center", va="center")

    # 7. Legend (2 rows x 4 columns, crisp swatches matching reference layout exactly)
    sw_w, sw_h = 46.0, 15.0
    row1_y, row2_y = 70.0, 107.0
    leg_items = [
        (156.0, row1_y, "rect", colors["h1"], "通道A"),
        (156.0, row2_y, "rect", colors["h2"], "通道B"),
        (342.0, row1_y, "rect", colors["syn"], "共序区"),
        (342.0, row2_y, "rect", colors["inv"], "反向区"),
        (586.0, row1_y, "rect", colors["tr"], "跨位区"),
        (586.0, row2_y, "rect", colors["dup"], "复用区"),
        (868.0, row1_y, "tri", "#000000", "枢纽点"),
    ]
    for lx, ly, shape, c, text in leg_items:
        if shape == "rect":
            ax.add_patch(patches.Rectangle(
                (lx, ly - sw_h / 2.0), sw_w, sw_h,
                facecolor=c, edgecolor="none", zorder=9,
            ))
            ax.text(lx + sw_w + 13.0, ly + 0.5, text, fontsize=11.6, color="#111111", ha="left", va="center")
        else:
            pts = np.array([[lx + 10.0, ly - 9.5], [lx + 30.0, ly - 9.5], [lx + 20.0, ly + 9.5]])
            ax.add_patch(patches.Polygon(pts, closed=True, facecolor=c, edgecolor="none", zorder=9))
            ax.text(lx + 42.0, ly + 0.5, text, fontsize=11.6, color="#111111", ha="left", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
