import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgb, to_rgba
from matplotlib.patches import Circle, FancyArrow, Polygon, Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend(c1, c2, t: float):
    r1, g1, b1 = to_rgb(c1)
    r2, g2, b2 = to_rgb(c2)
    return (r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t)


def _shade(color, factor: float):
    r, g, b = to_rgb(color)
    return (
        max(0.0, min(1.0, r * factor)),
        max(0.0, min(1.0, g * factor)),
        max(0.0, min(1.0, b * factor)),
    )


def _build_bar_cmap(custom_palette, cmap_env: str):
    if cmap_env:
        return plt.get_cmap(cmap_env)
    if custom_palette:
        seq = [
            custom_palette[0],
            custom_palette[min(2, len(custom_palette) - 1)],
            "#F2F2F2",
            custom_palette[min(1, len(custom_palette) - 1)],
            _shade(custom_palette[min(1, len(custom_palette) - 1)], 0.55),
        ]
        return LinearSegmentedColormap.from_list("recolor_bar", seq, N=256)
    # Exact reference color ramp: deep navy -> ocean blue -> icy grey -> cream -> terracotta -> dark maroon
    stops = [
        (0.00, "#15256A"),
        (0.14, "#173477"),
        (0.28, "#0A508B"),
        (0.42, "#3580AA"),
        (0.56, "#7BB0CA"),
        (0.66, "#C8D8E2"),
        (0.74, "#E6DFDA"),
        (0.84, "#D49672"),
        (0.92, "#AB532C"),
        (1.00, "#671A1B"),
    ]
    return LinearSegmentedColormap.from_list("nature_photon_bar", stops, N=256)


def _make_diamond_tile(color_hex: str, bg_hex: str = "#FFFFFF", tile_px: int = 12, dot_r: float = 4.2, nx: int = 56, ny: int = 30):
    """Generate a crisp diagonal diamond/dot halftone pattern matching Nature Fig 2 forbidden bands."""
    rgb_fg = np.array(to_rgb(color_hex), dtype=np.float32)
    rgb_bg = np.array(to_rgb(bg_hex), dtype=np.float32)
    ys, xs = np.mgrid[0:tile_px, 0:tile_px]
    # Two offset diamonds per tile (checkerboard diamond lattice)
    d1 = np.abs(xs - tile_px * 0.25) + np.abs(ys - tile_px * 0.25)
    d2 = np.abs(xs - tile_px * 0.75) + np.abs(ys - tile_px * 0.75)
    d = np.minimum(d1, d2)
    mask = np.clip((dot_r - d) / 1.1 + 0.5, 0.0, 1.0)
    tile = rgb_bg[None, None, :] * (1.0 - mask[:, :, None]) + rgb_fg[None, None, :] * mask[:, :, None]
    return np.tile(tile, (ny, nx, 1))


def _make_photon_dist(g2: float, side: str = "in", n: int = 9) -> np.ndarray:
    """
    Construct visually authentic 9x9 joint photon-number distribution P(n1, n2).
    Matches the stepped pyramidal shapes of Nature Fig 2:
      - Higher g^(2) (3.04, 3.07): tall sharp peak near (0,0) with tight exponential shoulders.
      - Medium g^(2) (2.58, 2.15, 2.03, 1.98): fuller stepped pyramid across n1, n2 in 0..4.
      - Lower g^(2) (1.50, 1.25): broad rounded multi-bar mound extending across n1, n2 in 0..5.
    """
    i, j = np.meshgrid(np.arange(n, dtype=float), np.arange(n, dtype=float), indexing="ij")
    # Center peak slightly inside the corner (at ~1,1 for low g2; near 0.35,0.35 for high g2)
    t = float(np.clip((g2 - 1.20) / (3.10 - 1.20), 0.0, 1.0))

    # Decay lengths: much broader for low g^(2), narrower for super-thermal g^(2)
    sigma_diag = 2.65 - 1.32 * t       # 2.65 (broad) -> 1.33 (tight)
    sigma_off = 2.05 - 0.90 * t        # 2.05 -> 1.15

    # Main symmetric peak shifted subtly away from exact edge (so bars step up on all sides!)
    c0 = 1.65 - 0.72 * t if g2 < 2.3 else 1.15 - 0.35 * t
    if side == "out":
        c0 -= 0.08
    r_sum = ((i + j) - 2.0 * c0) / (sigma_diag * 1.35)
    r_diff = (i - j) / sigma_off
    # Asymmetric exponential-Gaussian mound matching the rounded Nature 3D bars
    mound = np.exp(-0.55 * (r_sum ** 2) - 0.42 * (r_diff ** 2))
    # Add thermal tail decay from corner (0,0)
    tail = np.exp(-(i + j) / (2.45 - 1.10 * t)) * np.exp(-0.08 * np.abs(i - j))
    # Sharp super-thermal crown near (c_peak, c_peak)
    crown_w = 0.25 + 0.55 * (t ** 1.3)
    cp = 0.85 if g2 < 2.4 else 0.75
    crown = crown_w * np.exp(-((i - cp) ** 2 + (j - cp) ** 2) / (1.85 - 0.75 * t))

    # Slight Arm1/Arm2 asymmetry just like experimental tomograms
    asym = 1.0 + (0.04 if side == "in" else -0.04) * np.tanh((i - j) / 2.5)
    z = (0.58 * mound + 0.42 * tail + crown) * asym

    # Smooth low baseline floor so dark-blue edge tiles remain visible
    z = np.maximum(z, 0.025 * np.exp(-(i + j) / 8.0))
    z = z / float(z.max())

    # Gently sharpen tall-to-mid ratio for super-thermal plots
    gamma = 1.10 + 0.72 * (t ** 1.15)
    z = np.power(z, gamma)

    # Slight height scaling across panels matching reference peak heights
    peak_scale = 0.90 + 0.10 * t
    if abs(g2 - 1.25) < 0.02:
        peak_scale = 0.88
    elif abs(g2 - 1.50) < 0.02:
        peak_scale = 0.93
    return z * peak_scale


def _draw_iso_bars(
    fig,
    rect,
    z: np.ndarray,
    cmap,
    g2_val: float,
    fig_w: float,
    fig_h: float,
):
    """
    Draw a razor-sharp isometric 9x9 3D bar chart inside figure rectangle [x0, y0, w, h]
    using painter's algorithm sorting. Matches Nature Fig 2 angle and shading 1:1.
    """
    x0, y0, bw, bh = rect
    ax = fig.add_axes([x0, y0, bw, bh])
    ax.set_facecolor("none")
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])

    n = z.shape[0]
    # Axis physical aspect ratio in points/inches so angles match screen accurately
    phys_ar = (bw * fig_w) / (bh * fig_h)

    # Isometric projection in local data coords:
    # sx, sy define the diamond base; sz defines bar max height.
    # Visual angle of edge ~30 deg -> dy_in / dx_in = tan(30 deg) = 0.577
    sx = 0.104
    sy = sx * 0.56 * phys_ar
    sz = 1.08

    # Center vertically so tallest bar reaches top cleanly and labels sit comfortably at bottom
    y_top_base = 0.30

    def proj(xi, yj, zk):
        px = (xi - yj) * sx
        py = y_top_base - (xi + yj) * sy + zk * sz
        return px, py

    gap = 0.045
    # Painter's algorithm: draw back-to-front by (i + j)
    order = sorted([(i, j) for i in range(n) for j in range(n)], key=lambda ij: (ij[0] + ij[1], -abs(ij[0] - ij[1])))

    # Normalize colors over [0, 1.0] so tall spikes hit deep maroon & base stays navy
    vmax_norm = max(0.86, float(z.max()) * 1.00)

    for i, j in order:
        h = float(z[i, j])
        h_draw = max(0.014, h)
        c_val = float(np.clip(h / vmax_norm, 0.0, 1.0))

        x_a, x_b = i + gap, i + 1.0 - gap
        y_a, y_b = j + gap, j + 1.0 - gap

        # Draw side faces with smooth vertical color gradient (matches Nature Fig 2 bars 1:1!)
        n_slices = 1 if h_draw < 0.06 else max(4, min(14, int(round(h_draw * 16))))
        z_edges = np.linspace(0.0, h_draw, n_slices + 1)
        zorder_base = 10 + i + j

        for s_idx in range(n_slices):
            za, zb = float(z_edges[s_idx]), float(z_edges[s_idx + 1])
            z_mid = 0.5 * (za + zb)
            sc_val = float(np.clip(z_mid / vmax_norm, 0.0, 1.0))
            sc_col = cmap(sc_val)[:3]

            # Directional lighting: front-left slightly brighter than front-right
            col_left = _shade(sc_col, 0.96)
            col_right = _shade(sc_col, 0.80)

            lt0 = proj(x_a, y_b, za)
            lt1 = proj(x_b, y_b, za)
            lt2 = proj(x_b, y_b, zb)
            lt3 = proj(x_a, y_b, zb)

            rt0 = proj(x_b, y_b, za)
            rt1 = proj(x_b, y_a, za)
            rt2 = proj(x_b, y_a, zb)
            rt3 = proj(x_b, y_b, zb)

            ax.add_patch(
                Polygon(
                    [lt0, lt1, lt2, lt3],
                    closed=True,
                    facecolor=col_left,
                    edgecolor=col_left,
                    linewidth=0.25,
                    zorder=zorder_base,
                )
            )
            ax.add_patch(
                Polygon(
                    [rt0, rt1, rt2, rt3],
                    closed=True,
                    facecolor=col_right,
                    edgecolor=col_right,
                    linewidth=0.25,
                    zorder=zorder_base,
                )
            )

        # Crisp hairline white outer outline on visible vertical prism silhouette
        b01 = proj(x_a, y_b, 0.0)
        b11 = proj(x_b, y_b, 0.0)
        b10 = proj(x_b, y_a, 0.0)
        t00 = proj(x_a, y_a, h_draw)
        t10 = proj(x_b, y_a, h_draw)
        t11 = proj(x_b, y_b, h_draw)
        t01 = proj(x_a, y_b, h_draw)

        ax.plot([b01[0], t01[0]], [b01[1], t01[1]], color="#FFFFFF", lw=0.22, alpha=0.82, zorder=zorder_base + 0.03)
        ax.plot([b11[0], t11[0]], [b11[1], t11[1]], color="#FFFFFF", lw=0.22, alpha=0.82, zorder=zorder_base + 0.03)
        ax.plot([b10[0], t10[0]], [b10[1], t10[1]], color="#FFFFFF", lw=0.22, alpha=0.82, zorder=zorder_base + 0.03)
        ax.plot([b01[0], b11[0], b10[0]], [b01[1], b11[1], b10[1]], color="#FFFFFF", lw=0.22, alpha=0.82, zorder=zorder_base + 0.03)

        # Top face (z = h_draw), lightest face
        top_col = _blend(cmap(c_val)[:3], "#FFFFFF", 0.06)
        ax.add_patch(
            Polygon(
                [t00, t10, t11, t01],
                closed=True,
                facecolor=top_col,
                edgecolor="white",
                linewidth=0.26,
                joinstyle="round",
                zorder=zorder_base + 0.06,
            )
        )

    # Set limits so entire bar plot + tilted labels fit cleanly without clipping
    x_left_c, y_left_c = proj(0, n, 0)
    x_right_c, y_right_c = proj(n, 0, 0)
    x_front_c, y_front_c = proj(n, n, 0)
    ax.set_xlim(x_left_c - 0.14, x_right_c + 0.14)
    ax.set_ylim(y_front_c - 0.56, y_top_base + sz * 1.06)

    # Exact screen-space rotation angle for labels along both front edges
    dx_edge = (x_front_c - x_left_c) / (ax.get_xlim()[1] - ax.get_xlim()[0]) * (bw * fig_w)
    dy_edge = (y_front_c - y_left_c) / (ax.get_ylim()[1] - ax.get_ylim()[0]) * (bh * fig_h)
    ang_deg = np.degrees(np.arctan2(abs(dy_edge), abs(dx_edge)))

    # Tick numbers along front-left edge (Arm 1: 0, 2, 4, 6, 8)
    for k in (0, 2, 4, 6, 8):
        px, py = proj(k + 0.5, n + 0.25, 0.0)
        ax.text(
            px - 0.025,
            py - 0.04,
            str(k),
            fontsize=7.3,
            ha="center",
            va="top",
            rotation=-ang_deg,
            color="#1A1A1A",
            rotation_mode="anchor",
        )
    # Tick numbers along front-right edge (Arm 2: 0, 2, 4, 6, 8 from right to bottom)
    for k in (0, 2, 4, 6, 8):
        px, py = proj(n + 0.25, k + 0.5, 0.0)
        ax.text(
            px + 0.025,
            py - 0.04,
            str(k),
            fontsize=7.3,
            ha="center",
            va="top",
            rotation=ang_deg,
            color="#1A1A1A",
            rotation_mode="anchor",
        )

    # Combined multi-line axis titles (ZERO overlap guaranteed!)
    lx_mid, ly_mid = proj(4.5, n + 1.55, 0.0)
    ax.text(
        lx_mid - 0.11,
        ly_mid - 0.15,
        "臂 1\n光子数",
        fontsize=7.9,
        ha="center",
        va="top",
        linespacing=1.18,
        rotation=-ang_deg,
        color="#111111",
        rotation_mode="anchor",
    )

    rx_mid, ry_mid = proj(n + 1.55, 4.5, 0.0)
    ax.text(
        rx_mid + 0.11,
        ry_mid - 0.15,
        "臂 2\n光子数",
        fontsize=7.9,
        ha="center",
        va="top",
        linespacing=1.18,
        rotation=ang_deg,
        color="#111111",
        rotation_mode="anchor",
    )

    # g^(2) annotation placed cleanly in upper-right beside the peak (well clear of arrows)
    tx, ty = proj(1.8, 0.15, 0.87)
    ax.text(
        tx + 0.12,
        ty + 0.02,
        f"$g^{{(2)}} = {g2_val:.2f}$",
        fontsize=9.0,
        ha="left",
        va="center",
        color="#111111",
        fontweight="normal",
    )


def _draw_block_arrow(ax, x_tail: float, x_head: float, y_center: float, height: float, head_w: float, head_len: float, facecolor: str, pattern_tile=None, edgecolor: str = "#111111", lw: float = 0.75, zorder: int = 8):
    """Draw a horizontal flat-tailed block arrow with optional halftone diamond fill."""
    sign = 1.0 if x_head > x_tail else -1.0
    x_neck = x_head - sign * head_len
    hh = height * 0.5
    hw = head_w * 0.5
    verts = [
        (x_tail, y_center - hh),
        (x_neck, y_center - hh),
        (x_neck, y_center - hw),
        (x_head, y_center),
        (x_neck, y_center + hw),
        (x_neck, y_center + hh),
        (x_tail, y_center + hh),
    ]
    poly = Polygon(verts, closed=True, facecolor=facecolor if pattern_tile is None else "none", edgecolor=edgecolor, linewidth=lw, zorder=zorder)
    ax.add_patch(poly)
    if pattern_tile is not None:
        clip_poly = Polygon(verts, closed=True, facecolor="none", edgecolor="none")
        ax.add_patch(clip_poly)
        x_lo, x_hi = min(x_tail, x_head), max(x_tail, x_head)
        im = ax.imshow(
            pattern_tile,
            extent=[x_lo, x_hi, y_center - hw, y_center + hw],
            aspect="auto",
            origin="lower",
            interpolation="bilinear",
            zorder=zorder - 0.1,
        )
        im.set_clip_path(clip_poly)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Theme / Recolor hook support
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_discrete = bool(pal_env or cust_env)
    custom_palette = get_palette("auto") if recolor_discrete else None

    if custom_palette:
        pink_band_top = _blend(custom_palette[0], "#FFFFFF", 0.72)
        pink_band_bot = _blend(custom_palette[0], "#FFFFFF", 0.58)
        pink_gap_fg = _blend(custom_palette[0], "#FFFFFF", 0.45)
        pink_curve_col = custom_palette[0]
        pink_arrow_solid = _blend(custom_palette[0], "#FFFFFF", 0.28)
        pink_arrow_dot = _blend(custom_palette[0], "#FFFFFF", 0.40)

        blue_band_top = _blend(custom_palette[min(2, len(custom_palette) - 1)], "#FFFFFF", 0.65)
        blue_band_bot = _blend(custom_palette[min(2, len(custom_palette) - 1)], "#FFFFFF", 0.48)
        blue_gap_fg = _blend(custom_palette[min(2, len(custom_palette) - 1)], "#FFFFFF", 0.40)
        blue_curve_col = custom_palette[min(3, len(custom_palette) - 1)]
        blue_arrow_solid = _blend(custom_palette[min(2, len(custom_palette) - 1)], "#FFFFFF", 0.15)
        blue_arrow_dot = _blend(custom_palette[min(2, len(custom_palette) - 1)], "#FFFFFF", 0.35)

        red_line_col = custom_palette[min(1, len(custom_palette) - 1)]
        axis_col = custom_palette[min(3, len(custom_palette) - 1)]
        yellow_arrow_col = custom_palette[min(4, len(custom_palette) - 1)]
    else:
        # Exact reference colors sampled from 09100_nature_Fig2.png
        pink_band_top = "#FBF0FA"
        pink_band_bot = "#F5CDF0"
        pink_gap_fg = "#FACDFC"
        pink_curve_col = "#CC5EC2"
        pink_arrow_solid = "#E59EDD"
        pink_arrow_dot = "#F2B8ED"

        blue_band_top = "#CBEFF9"
        blue_band_bot = "#A8E0F8"
        blue_gap_fg = "#B6E6FA"
        blue_curve_col = "#0070C0"
        blue_arrow_solid = "#46B1E1"
        blue_arrow_dot = "#9ADBF5"

        red_line_col = "#C00000"
        axis_col = "#78206E"
        yellow_arrow_col = "#FFC000"

    bar_cmap = _build_bar_cmap(custom_palette, cmap_env)

    # Exact aspect ratio of reference image: 1845 x 1295 -> 1.4247
    fig_w, fig_h = 12.6, 12.6 * (1295.0 / 1845.0)
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Full-canvas normalized overlay axis for center band diagram, titles, arrows
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")
    ax.set_facecolor("none")

    # =========================================================================
    # 1. Column Titles (Chinese, bold, exact top placement)
    # =========================================================================
    title_y = 0.968
    ax.text(0.115, title_y, "注入光子数分布", fontsize=12.5, fontweight="bold", ha="center", va="center", color="#111111")
    ax.text(0.492, title_y, "量子统计超晶体", fontsize=12.5, fontweight="bold", ha="center", va="center", color="#111111")
    ax.text(0.875, title_y, "透射光子数分布", fontsize=12.5, fontweight="bold", ha="center", va="center", color="#111111")

    # =========================================================================
    # 2. Center Panel: Quantum Statistical Metacrystal Band Map
    # =========================================================================
    cx0, cx1 = 0.323, 0.660
    cw = cx1 - cx0

    def gy(g_val: float) -> float:
        """Linear mapping from coherence degree g^(2) to figure y coordinate."""
        return 0.077 + (g_val - 1.0) * 0.3655

    y_10 = gy(1.00)   # 0.077
    y_15 = gy(1.50)   # 0.260
    y_154 = gy(1.54)  # 0.274
    y_20 = gy(2.00)   # 0.443
    y_203 = gy(2.03)  # 0.453
    y_215 = gy(2.15)  # 0.497
    y_220 = gy(2.20)  # 0.515
    y_260 = gy(2.60)  # 0.662
    y_300 = gy(3.00)  # 0.808
    y_304 = gy(3.04)  # 0.822
    y_axis_top = gy(3.22)  # 0.888

    # Top subtitle inside center panel
    ax.text(0.492, 0.900, "相干度", fontsize=11.0, ha="center", va="center", color="#111111")

    # --- Band 1 (Top Allowed): solid pink vertical gradient [2.60 .. 3.04] ---
    grad_n = 128
    g_arr = np.zeros((grad_n, 2, 3), dtype=np.float32)
    c_top_rgb = np.array(to_rgb(pink_band_top), dtype=np.float32)
    c_bot_rgb = np.array(to_rgb(pink_band_bot), dtype=np.float32)
    t_lin = np.linspace(0.0, 1.0, grad_n)[:, None]
    g_arr[:, :, :] = (c_bot_rgb[None, :] * (1.0 - t_lin) + c_top_rgb[None, :] * t_lin)[:, None, :]
    ax.imshow(g_arr, extent=[cx0, cx1, y_260, y_304], aspect="auto", origin="lower", zorder=1)

    # --- Band 2 (Upper Forbidden Gap): diamond halftone pink [2.03 .. 2.60] ---
    pink_tile = _make_diamond_tile(pink_gap_fg, "#FFFFFF", tile_px=12, dot_r=4.3, nx=58, ny=34)
    ax.imshow(pink_tile, extent=[cx0, cx1, y_203, y_260 - 0.004], aspect="auto", origin="lower", interpolation="bilinear", zorder=1)

    # --- Band 3 (Lower Allowed): solid light-blue vertical gradient [1.54 .. 2.03] ---
    b_arr = np.zeros((grad_n, 2, 3), dtype=np.float32)
    bc_top = np.array(to_rgb(blue_band_top), dtype=np.float32)
    bc_bot = np.array(to_rgb(blue_band_bot), dtype=np.float32)
    b_arr[:, :, :] = (bc_bot[None, :] * (1.0 - t_lin) + bc_top[None, :] * t_lin)[:, None, :]
    ax.imshow(b_arr, extent=[cx0, cx1, y_154, y_203], aspect="auto", origin="lower", zorder=1)

    # --- Band 4 (Lower Forbidden Gap): diamond halftone cyan [1.00 .. 1.54] ---
    blue_tile = _make_diamond_tile(blue_gap_fg, "#FFFFFF", tile_px=12, dot_r=4.3, nx=58, ny=34)
    ax.imshow(blue_tile, extent=[cx0, cx1, y_10, y_154], aspect="auto", origin="lower", interpolation="bilinear", zorder=1)

    # --- Horizontal threshold / boundary lines ---
    # Solid red boundary line at g^(2) = 2.60
    ax.plot([cx0, cx1], [y_260, y_260], color=red_line_col, linewidth=1.65, solid_capstyle="butt", zorder=4)
    # Dashed magenta top line at g^(2) = 3.04
    ax.plot([cx0, cx1], [y_304, y_304], color=pink_curve_col, linewidth=0.95, linestyle=(0, (4.5, 3.0)), zorder=3)
    # Dashed blue line at g^(2) = 2.03 (subtle across left, stronger on right half)
    ax.plot([cx0, cx0 + cw * 0.45], [y_203, y_203], color=_blend(blue_curve_col, "#FFFFFF", 0.45), linewidth=0.95, linestyle=(0, (4.5, 3.0)), zorder=3)
    ax.plot([cx0 + cw * 0.45, cx1], [y_203, y_203], color=blue_curve_col, linewidth=0.95, linestyle=(0, (4.5, 3.0)), zorder=3)

    # --- Smooth S-shaped dashed evolution curves inside forbidden bands ---
    s_x = np.linspace(0.0, 1.0, 200)
    # Upper sigmoid rises cleanly above the centered forbidden-band label
    sig_up = 1.0 / (1.0 + np.exp(-8.2 * (s_x - 0.56)))
    sig_up = (sig_up - sig_up[0]) / (sig_up[-1] - sig_up[0])
    # Slightly lofted upper curve matching reference
    y_upper_curve = y_220 + (y_260 - y_220) * (sig_up ** 0.85)
    ax.plot(cx0 + cw * s_x, y_upper_curve, color=pink_curve_col, linewidth=1.20, linestyle=(0, (3.8, 2.2)), zorder=4)

    # Lower sigmoid rises cleanly above the centered lower forbidden-band label
    sig_lo = 1.0 / (1.0 + np.exp(-8.2 * (s_x - 0.55)))
    sig_lo = (sig_lo - sig_lo[0]) / (sig_lo[-1] - sig_lo[0])
    y_lower_curve = gy(1.25) + (y_154 - gy(1.25)) * (sig_lo ** 0.90)
    ax.plot(cx0 + cw * s_x, y_lower_curve, color=blue_curve_col, linewidth=1.20, linestyle=(0, (3.8, 2.2)), zorder=4)

    # --- Open circle markers at left & right band boundaries ---
    marker_specs = [
        (cx0, y_304, pink_curve_col),
        (cx1, y_304, pink_curve_col),
        (cx0, y_220, pink_curve_col),
        (cx1, y_260, pink_curve_col),
        (cx0, y_203, "#111111"),
        (cx1, y_203, "#111111"),
        (cx0, gy(1.25), "#111111"),
        (cx1, y_154, "#111111"),
    ]
    for mx, my, mc in marker_specs:
        ax.scatter(
            [mx],
            [my],
            s=115,
            facecolors="none",
            edgecolors=mc,
            linewidths=0.95,
            zorder=6,
        )

    # --- Vertical purple axis spine with arrow tip & tick labels ---
    ax.annotate(
        "",
        xy=(cx0, y_axis_top),
        xytext=(cx0, y_10 - 0.015),
        arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.42", color=axis_col, lw=1.35),
        zorder=5,
    )
    ax.text(cx0, y_axis_top + 0.014, "$g^{(2)}$", fontsize=9.8, ha="center", va="bottom", color="#111111")

    y_ticks = [
        (3.0, "3.0", y_300),
        (2.6, "2.6", y_260),
        (2.0, "2.0", y_20 - 0.004),
        (1.5, "1.5", y_15 - 0.006),
        (1.0, "1.0", y_10 + 0.006),
    ]
    for _, lbl, yt in y_ticks:
        ax.text(cx0 - 0.010, yt, lbl, fontsize=9.4, ha="right", va="center", color="#111111")

    # --- Band text labels (clean centered Chinese, gentle white halo behind dotted bands) ---
    ax.text(0.492, (y_260 + y_304) * 0.5, "允许统计能带", fontsize=11.0, ha="center", va="center", color="#111111", zorder=5)
    ax.text(
        0.492,
        y_203 + (y_260 - y_203) * 0.36,
        "禁带（统计带隙）",
        fontsize=10.8,
        ha="center",
        va="center",
        color="#111111",
        bbox=dict(boxstyle="round,pad=0.14", facecolor="#FFFFFF", edgecolor="none", alpha=0.55),
        zorder=5,
    )
    ax.text(0.492, (y_154 + y_203) * 0.5, "允许统计能带", fontsize=11.0, ha="center", va="center", color="#111111", zorder=5)
    ax.text(
        0.492,
        y_10 + (y_154 - y_10) * 0.39,
        "禁带（统计带隙）",
        fontsize=10.8,
        ha="center",
        va="center",
        color="#111111",
        bbox=dict(boxstyle="round,pad=0.14", facecolor="#FFFFFF", edgecolor="none", alpha=0.55),
        zorder=5,
    )

    # --- Bottom gold horizontal transmission arrow & label ---
    _draw_block_arrow(
        ax,
        x_tail=0.326,
        x_head=0.650,
        y_center=0.052,
        height=0.010,
        head_w=0.022,
        head_len=0.012,
        facecolor=yellow_arrow_col,
        edgecolor="#2B5B88" if not custom_palette else "#333333",
        lw=0.65,
        zorder=5,
    )
    ax.text(
        0.492,
        0.024,
        "输入至输出超晶体透射",
        fontsize=10.4,
        ha="center",
        va="center",
        color="#111111",
    )

    # =========================================================================
    # 3. Left & Right Halftone/Solid Connecting Arrows
    # =========================================================================
    pink_arrow_tile = _make_diamond_tile(pink_arrow_dot, "#FFF7FF", tile_px=8, dot_r=3.0, nx=20, ny=6)
    blue_arrow_tile = _make_diamond_tile(blue_arrow_dot, "#F5FCFF", tile_px=8, dot_r=3.0, nx=20, ny=6)

    left_arrows = [
        (y_304, pink_arrow_solid, None),
        (y_220, pink_arrow_dot, pink_arrow_tile),
        (y_203, blue_arrow_solid, None),
        (gy(1.25), blue_arrow_dot, blue_arrow_tile),
    ]
    for ya, fc, tile in left_arrows:
        _draw_block_arrow(ax, 0.218, 0.289, ya, height=0.012, head_w=0.025, head_len=0.010, facecolor=fc, pattern_tile=tile, edgecolor="#111111", lw=0.72, zorder=7)

    right_arrows = [
        (y_304, pink_arrow_solid, None),
        (y_260, pink_arrow_dot, pink_arrow_tile),
        (y_203, blue_arrow_solid, None),
        (y_154, blue_arrow_dot, blue_arrow_tile),
    ]
    for ya, fc, tile in right_arrows:
        _draw_block_arrow(ax, 0.674, 0.748, ya, height=0.012, head_w=0.025, head_len=0.010, facecolor=fc, pattern_tile=tile, edgecolor="#111111", lw=0.72, zorder=7)

    # =========================================================================
    # 4. Left & Right Columns: 8 Isometric 3D Photon-Number Bar Charts
    # =========================================================================
    left_g2 = [3.04, 2.15, 2.03, 1.25]
    right_g2 = [3.07, 2.58, 1.98, 1.50]

    # Four evenly spaced row rectangles matching original reference layout (crisp gap to arrows)
    row_y0 = [0.728, 0.487, 0.246, 0.006]
    box_w = 0.200
    box_h = 0.238

    for idx, g_val in enumerate(left_g2):
        z_mat = _make_photon_dist(g_val, side="in", n=9)
        _draw_iso_bars(fig, [0.004, row_y0[idx], box_w, box_h], z_mat, bar_cmap, g_val, fig_w, fig_h)

    for idx, g_val in enumerate(right_g2):
        z_mat = _make_photon_dist(g_val, side="out", n=9)
        _draw_iso_bars(fig, [0.774, row_y0[idx], box_w, box_h], z_mat, bar_cmap, g_val, fig_w, fig_h)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
