import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_cmaps(cmap_env: str, recolor_on: bool, pal: list):
    if cmap_env:
        base_cmap = plt.get_cmap(cmap_env)
        rain_cmap = base_cmap
        cattle_cmap = plt.get_cmap(cmap_env + "_r") if cmap_env in plt.colormaps() and (cmap_env + "_r") in plt.colormaps() else base_cmap
        # Use palette-driven diverging & sequential ramps for strong theme contrast
        p0 = pal[0] if len(pal) > 0 else "#E64B35"
        p1 = pal[1] if len(pal) > 1 else "#4DBBD5"
        p2 = pal[2] if len(pal) > 2 else "#00A087"
        p3 = pal[3] if len(pal) > 3 else "#3C5488"
        well_cmap = LinearSegmentedColormap.from_list("well_recolor", [p0, "#F4F6F8", p3])
        grass_cmap = LinearSegmentedColormap.from_list("grass_recolor", ["#F0F4F8", p1, p2, p3])
    elif recolor_on:
        p0 = pal[0] if len(pal) > 0 else "#E64B35"
        p1 = pal[1] if len(pal) > 1 else "#4DBBD5"
        p2 = pal[2] if len(pal) > 2 else "#00A087"
        p3 = pal[3] if len(pal) > 3 else "#3C5488"
        p4 = pal[4] if len(pal) > 4 else "#F39B7F"
        rain_cmap = LinearSegmentedColormap.from_list("rain_recolor", [p4, p1, p3])
        cattle_cmap = LinearSegmentedColormap.from_list("cattle_recolor", [p4, p2, p0])
        well_cmap = LinearSegmentedColormap.from_list("well_recolor", [p0, "#F4F6F8", p3])
        grass_cmap = LinearSegmentedColormap.from_list("grass_recolor", ["#E8F1F2", p1, p2])
    else:
        rain_cmap = LinearSegmentedColormap.from_list(
            "rain_ref",
            ["#FCE642", "#D8C669", "#ADA574", "#848274", "#5D6570", "#344668", "#122A53"],
        )
        cattle_cmap = LinearSegmentedColormap.from_list(
            "cattle_ref",
            ["#FDE725", "#A5D849", "#54BB71", "#289689", "#336C8C", "#424186", "#430D57"],
        )
        well_cmap = LinearSegmentedColormap.from_list(
            "well_ref",
            ["#BE3334", "#F19671", "#FCE0CF", "#F1F5F8", "#C7DEEE", "#61A3CC", "#1F5FA8"],
        )
        grass_cmap = LinearSegmentedColormap.from_list(
            "grass_ref",
            ["#D3EDD0", "#A6DBA0", "#69BC70", "#2E964A", "#0A6F31", "#004F1E"],
        )
    return rain_cmap, cattle_cmap, well_cmap, grass_cmap


def _draw_vbar(ax, x, y0, w, h, cmap, top_label, bot_label,
               top_frac=0.88, bot_frac=0.14, tick_len=0.45,
               title=None, title_dy=1.1, label_fs=9.8, title_fs=10.6):
    grad = np.linspace(0.0, 1.0, 256).reshape(-1, 1)
    ax.imshow(
        grad,
        extent=(x, x + w, y0, y0 + h),
        origin="lower",
        aspect="auto",
        cmap=cmap,
        interpolation="bilinear",
        zorder=2,
    )
    # Subtle horizontal reference ticks matching Nature Sustainability style
    yt = y0 + top_frac * h
    yb = y0 + bot_frac * h
    ax.plot([x + w, x + w + tick_len], [yt, yt], color="#333333", lw=0.85, zorder=4)
    ax.plot([x + w, x + w + tick_len], [yb, yb], color="#333333", lw=0.85, zorder=4)
    ax.text(x + w + tick_len + 0.35, yt, top_label, ha="left", va="center", fontsize=label_fs, color="#1A1A1A", zorder=5)
    ax.text(x + w + tick_len + 0.35, yb, bot_label, ha="left", va="center", fontsize=label_fs, color="#1A1A1A", zorder=5)
    if title:
        ax.text(x - 0.15, y0 + h + title_dy, title, ha="left", va="bottom",
                fontsize=title_fs, color="#111111", linespacing=1.18, zorder=5)


def _draw_dashed_arrow(ax, pts, lw=1.55, color="#111111", head_len=1.05, head_wid=0.95):
    pts = np.asarray(pts, dtype=float)
    if len(pts) > 2:
        ax.plot(pts[:-1, 0], pts[:-1, 1], color=color, lw=lw,
                linestyle=(0, (3.2, 2.5)), solid_capstyle="butt", zorder=6)
    p_start, p_end = pts[-2], pts[-1]
    vec = p_end - p_start
    dist = np.hypot(vec[0], vec[1])
    if dist < 1e-6:
        return
    u = vec / dist
    p_shaft_end = p_end - u * (head_len * 0.65)
    ax.plot([p_start[0], p_shaft_end[0]], [p_start[1], p_shaft_end[1]],
            color=color, lw=lw, linestyle=(0, (3.2, 2.5)), solid_capstyle="butt", zorder=6)
    arr = FancyArrowPatch(
        p_end - u * head_len, p_end,
        arrowstyle=f"-|>,head_length={head_len * 4.5:.2f},head_width={head_wid * 2.8:.2f}",
        color=color, lw=0, mutation_scale=1.0, zorder=7,
    )
    ax.add_patch(arr)


def _draw_person_icon(ax, cx, y0, height, color="#0B0B0B"):
    """Minimalist geometric person-with-hat silhouette matching reference proportions."""
    s = height / 12.0
    # Hat brim & rounded dome crown
    brim = FancyBboxPatch((cx - 2.38 * s, y0 + 10.62 * s), 4.76 * s, 0.36 * s,
                          boxstyle=f"round,pad=0,rounding_size={0.18 * s}",
                          facecolor=color, edgecolor="none", zorder=4)
    ax.add_patch(brim)
    ax.add_patch(Circle((cx, y0 + 10.95 * s), 1.28 * s, facecolor=color, edgecolor="none", zorder=4))
    # Head
    ax.add_patch(Circle((cx, y0 + 9.62 * s), 1.04 * s, facecolor=color, edgecolor="none", zorder=4))
    # Shoulders & torso (rounded block)
    torso = FancyBboxPatch((cx - 1.52 * s, y0 + 4.35 * s), 3.04 * s, 3.85 * s,
                           boxstyle=f"round,pad=0,rounding_size={0.22 * s}",
                           facecolor=color, edgecolor="none", zorder=4)
    shoulders = FancyBboxPatch((cx - 2.75 * s, y0 + 7.22 * s), 5.50 * s, 1.02 * s,
                               boxstyle=f"round,pad=0,rounding_size={0.51 * s}",
                               facecolor=color, edgecolor="none", zorder=4)
    ax.add_patch(torso)
    ax.add_patch(shoulders)
    # Arms (separated by crisp white slots)
    for side in (-1, 1):
        arm = FancyBboxPatch((cx + side * 1.75 * s - (0.98 * s if side == -1 else 0), y0 + 4.02 * s),
                             0.98 * s, 4.10 * s,
                             boxstyle=f"round,pad=0,rounding_size={0.46 * s}",
                             facecolor=color, edgecolor="none", zorder=4)
        ax.add_patch(arm)
        # White gap between arm and torso
        gap_x = cx + side * 1.52 * s - (0.23 * s if side == -1 else 0)
        ax.add_patch(Rectangle((gap_x, y0 + 4.30 * s), 0.23 * s, 3.10 * s,
                               facecolor="#FFFFFF", edgecolor="none", zorder=5))
    # Legs
    for side in (-1, 1):
        leg_x = cx + side * 0.14 * s - (1.28 * s if side == -1 else 0)
        leg = FancyBboxPatch((leg_x, y0 + 0.05 * s), 1.28 * s, 4.65 * s,
                             boxstyle=f"round,pad=0,rounding_size={0.55 * s}",
                             facecolor=color, edgecolor="none", zorder=4)
        ax.add_patch(leg)
    # Crisp white notch between legs
    ax.add_patch(Rectangle((cx - 0.14 * s, y0), 0.28 * s, 4.12 * s,
                           facecolor="#FFFFFF", edgecolor="none", zorder=5))


def _draw_iso_stack(ax, base_grid, cx, cy_base, cmap, sx=11.4, sy=5.55, n_layers=4, dz=1.22):
    """Draw 3D isometric stacked 10x10 grids with tight dark slab rims."""
    n = base_grid.shape[0]
    slab_h = 0.44
    shifts = [-0.07, -0.04, -0.02, 0.0]
    for k in range(n_layers):
        yk = cy_base + k * dz
        layer_data = np.clip(base_grid + shifts[k] * (1.0 - 0.35 * base_grid), 0.0, 1.0)

        def proj(u, v):
            return cx + (u - v) * sx, yk + (u + v) * sy

        # Dark slab side walls along the two front-facing edges
        p_b = proj(-0.5, -0.5)
        p_l = proj(-0.5, 0.5)
        p_r = proj(0.5, -0.5)
        p_t = proj(0.5, 0.5)
        left_wall = Polygon(
            [p_l, p_b, (p_b[0], p_b[1] - slab_h), (p_l[0], p_l[1] - slab_h)],
            closed=True, facecolor="#141414", edgecolor="#141414", lw=0.5, zorder=10 + k * 4,
        )
        right_wall = Polygon(
            [p_b, p_r, (p_r[0], p_r[1] - slab_h), (p_b[0], p_b[1] - slab_h)],
            closed=True, facecolor="#0B0B0B", edgecolor="#0B0B0B", lw=0.5, zorder=10 + k * 4,
        )
        ax.add_patch(left_wall)
        ax.add_patch(right_wall)

        # Draw 10x10 cells on the top face of layer k
        for r in range(n):
            v0 = r / n - 0.5
            v1 = (r + 1) / n - 0.5
            for c in range(n):
                u0 = c / n - 0.5
                u1 = (c + 1) / n - 0.5
                val = float(layer_data[r, c])
                col = cmap(val)
                poly = Polygon(
                    [proj(u0, v0), proj(u1, v0), proj(u1, v1), proj(u0, v1)],
                    closed=True, facecolor=col, edgecolor="#222222", lw=0.35, zorder=11 + k * 4,
                )
                ax.add_patch(poly)

        # Crisp outer diamond border
        ax.add_patch(Polygon([p_b, p_r, p_t, p_l], closed=True,
                             facecolor="none", edgecolor="#0C0C0C", lw=1.15, zorder=12 + k * 4))


def generate_figure(out_png: Path):
    rng = np.random.default_rng(42)
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_on = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    pal = get_palette("auto") if recolor_on else []
    rain_cmap, cattle_cmap, well_cmap, grass_cmap = _build_cmaps(cmap_env, recolor_on, pal)

    # Discrete accent colors (SSP bars & conservation state palette)
    if recolor_on:
        ssp_colors = [
            pal[2 % len(pal)],
            pal[4 % len(pal)],
            pal[0 % len(pal)],
        ]
        ssp_txt_colors = ["#FFFFFF", "#FFFFFF", "#FFFFFF"]
        cons_false = "#CFD6DE"
        cons_true = pal[3 % len(pal)]
        cons_rest = pal[1 % len(pal)]
    else:
        ssp_colors = ["#009E73", "#EED237", "#C85A00"]
        ssp_txt_colors = ["#FFFFFF", "#1A1A1A", "#141414"]
        cons_false = "#C0C0C0"
        cons_true = "#086A0E"
        cons_rest = "#00E500"

    # Synthetic 10x10 / 20x20 data matching reference spatial patterns
    # 1. Precipitation grid (10x10, low/yellow bottom-left -> high/dark-blue top-right, subtle arc)
    yy, xx = np.mgrid[0:10, 0:10]
    dist_bl = np.hypot(xx / 9.0, yy / 9.0)
    rain_grid = np.clip(0.98 * (dist_bl / 1.18) ** 1.12 + rng.normal(0.0, 0.028, (10, 10)), 0.0, 1.0)
    rain_grid[0, 0] = 0.02
    rain_grid[9, 9] = 0.98
    rain_grid[8, 9] = 0.96
    rain_grid[9, 8] = 0.95

    # 2. Load/stock grid (10x10: lower-left yellow-green, upper-right indigo-purple, speckled)
    diag = (0.62 * xx + 0.48 * yy) / 9.0
    cattle_grid = np.clip(0.18 + 0.62 * diag + rng.normal(0.0, 0.19, (10, 10)), 0.0, 1.0)
    # Place a few distinctive low (yellow) cells along the bottom row & mid-left
    low_cells = [(0, 0), (0, 4), (0, 5), (1, 1), (2, 2), (2, 3), (3, 1), (3, 3), (3, 4), (5, 8)]
    for r, c in low_cells:
        cattle_grid[r, c] = np.clip(rng.uniform(0.01, 0.18), 0.0, 1.0)
    high_cells = [(9, 4), (9, 5), (7, 4), (7, 7), (7, 8), (6, 9), (4, 6), (3, 6), (3, 9), (2, 9)]
    for r, c in high_cells:
        cattle_grid[r, c] = np.clip(rng.uniform(0.84, 0.99), 0.0, 1.0)

    # 3. Conservation state grid (10x10 cells, each subdivided 2x2)
    # True cells transcribed from visual clusters of reference
    true_cells = {
        (9, 3), (9, 5),
        (8, 3), (8, 4), (8, 7),
        (7, 4), (7, 7),
        (6, 5), (6, 9),
        (5, 1),
        (4, 1), (4, 2),
        (3, 2), (3, 3), (3, 7),
        (2, 0), (2, 5), (2, 6), (2, 8), (2, 9),
        (1, 7),
        (0, 0), (0, 6), (0, 7), (0, 4),
    }
    # Build 20x20 state array: 0=False, 1=True, 2=Resting
    cons_sub = np.zeros((20, 20), dtype=int)
    for (r, c) in true_cells:
        cons_sub[2 * r:2 * r + 2, 2 * c:2 * c + 2] = 1
        # Choose 1 sub-plot as resting (bright lime green)
        rr = rng.integers(0, 2)
        cc = rng.integers(0, 2)
        cons_sub[2 * r + rr, 2 * c + cc] = 2

    # 4. Initial landscape grass cover (20x20, light airy Greens matching ref)
    gy, gx = np.mgrid[0:20, 0:20]
    grass_base = 0.16 + 0.22 * (0.45 * (gy / 19.0) + 0.30 * (gx / 19.0))
    grass_grid = np.clip(grass_base + rng.normal(0.0, 0.14, (20, 20)), 0.03, 0.85)
    for (r, c) in true_cells:
        if rng.random() < 0.55:
            grass_grid[2 * r:2 * r + 2, 2 * c:2 * c + 2] = np.clip(
                grass_grid[2 * r:2 * r + 2, 2 * c:2 * c + 2] + 0.18, 0.05, 0.90
            )

    # Exact reference aspect ratio: 1577 / 1838 = 0.8580
    fig_w, fig_h = 8.58, 10.00
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 85.8)
    ax.set_ylim(0.0, 100.0)
    ax.set_aspect("equal")
    ax.axis("off")

    # Invisible corner anchors to guarantee exact aspect ratio under bbox_inches="tight"
    ax.add_patch(Rectangle((0.3, 0.3), 85.2, 99.4, facecolor="none", edgecolor="none", zorder=0))

    # Grid geometry (exact 19.0 x 19.0 squares matching ref coordinates)
    S = 19.0
    g1_x, g1_y = 14.5, 75.0
    g2_x, g2_y = 14.5, 53.6
    g3_x, g3_y = 14.5, 12.8
    g4_x, g4_y = 55.3, 14.2

    # --- Panel Titles ---
    ax.text(g1_x + S / 2.0, g1_y + S + 1.35, "风格化数据", ha="center", va="bottom",
            fontsize=11.8, color="#111111")
    ax.text(g4_x + S * 0.72, g4_y + S + 1.65, "初始风格化格局", ha="center", va="bottom",
            fontsize=11.8, color="#111111")

    # --- Grid 1: Precipitation (10x10 with subtle 2x2 internal lines) ---
    ax.imshow(
        rain_grid, extent=(g1_x, g1_x + S, g1_y, g1_y + S),
        origin="lower", cmap=rain_cmap, vmin=0.0, vmax=1.0,
        interpolation="nearest", zorder=2,
    )
    step = S / 10.0
    for i in range(1, 10):
        ax.plot([g1_x + i * step, g1_x + i * step], [g1_y, g1_y + S], color="#151515", lw=0.88, zorder=3)
        ax.plot([g1_x, g1_x + S], [g1_y + i * step, g1_y + i * step], color="#151515", lw=0.88, zorder=3)
    # Subtle 2x2 inner plot dividers inside each community cell
    sub_step = S / 20.0
    for i in range(1, 20, 2):
        ax.plot([g1_x + i * sub_step, g1_x + i * sub_step], [g1_y, g1_y + S],
                color="#ECECEC", lw=0.35, alpha=0.45, zorder=3)
        ax.plot([g1_x, g1_x + S], [g1_y + i * sub_step, g1_y + i * sub_step],
                color="#ECECEC", lw=0.35, alpha=0.45, zorder=3)
    ax.add_patch(Rectangle((g1_x, g1_y), S, S, facecolor="none", edgecolor="#000000", lw=1.25, zorder=4))

    # --- Grid 2: Regional Load (10x10 solid cells) ---
    ax.imshow(
        cattle_grid, extent=(g2_x, g2_x + S, g2_y, g2_y + S),
        origin="lower", cmap=cattle_cmap, vmin=0.0, vmax=1.0,
        interpolation="nearest", zorder=2,
    )
    for i in range(1, 10):
        ax.plot([g2_x + i * step, g2_x + i * step], [g2_y, g2_y + S], color="#111111", lw=0.95, zorder=3)
        ax.plot([g2_x, g2_x + S], [g2_y + i * step, g2_y + i * step], color="#111111", lw=0.95, zorder=3)
    ax.add_patch(Rectangle((g2_x, g2_y), S, S, facecolor="none", edgecolor="#000000", lw=1.25, zorder=4))

    # --- Grid 3: Conservation State (10x10 cells, 2x2 sub-plots) ---
    cons_rgb = np.zeros((20, 20, 3))
    c_map = {
        0: matplotlib.colors.to_rgb(cons_false),
        1: matplotlib.colors.to_rgb(cons_true),
        2: matplotlib.colors.to_rgb(cons_rest),
    }
    for k, rgb in c_map.items():
        cons_rgb[cons_sub == k] = rgb
    ax.imshow(
        cons_rgb, extent=(g3_x, g3_x + S, g3_y, g3_y + S),
        origin="lower", interpolation="nearest", zorder=2,
    )
    # Thin white/grey sub-plot lines inside 2x2 cells
    for i in range(1, 20, 2):
        ax.plot([g3_x + i * sub_step, g3_x + i * sub_step], [g3_y, g3_y + S],
                color="#7E8285", lw=0.45, alpha=0.65, zorder=3)
        ax.plot([g3_x, g3_x + S], [g3_y + i * sub_step, g3_y + i * sub_step],
                color="#7E8285", lw=0.45, alpha=0.65, zorder=3)
    # Crisp black community grid lines
    for i in range(1, 10):
        ax.plot([g3_x + i * step, g3_x + i * step], [g3_y, g3_y + S], color="#000000", lw=1.0, zorder=4)
        ax.plot([g3_x, g3_x + S], [g3_y + i * step, g3_y + i * step], color="#000000", lw=1.0, zorder=4)
    ax.add_patch(Rectangle((g3_x, g3_y), S, S, facecolor="none", edgecolor="#000000", lw=1.25, zorder=5))

    # --- Grid 4: Initial Stylized Landscape (20x20 sub-plots in 10x10 communities) ---
    ax.imshow(
        grass_grid, extent=(g4_x, g4_x + S, g4_y, g4_y + S),
        origin="lower", cmap=grass_cmap, vmin=0.0, vmax=1.0,
        interpolation="nearest", zorder=2,
    )
    for i in range(1, 20, 2):
        ax.plot([g4_x + i * sub_step, g4_x + i * sub_step], [g4_y, g4_y + S],
                color="#263829", lw=0.35, alpha=0.42, zorder=3)
        ax.plot([g4_x, g4_x + S], [g4_y + i * sub_step, g4_y + i * sub_step],
                color="#263829", lw=0.35, alpha=0.42, zorder=3)
    for i in range(1, 10):
        ax.plot([g4_x + i * step, g4_x + i * step], [g4_y, g4_y + S], color="#0A0A0A", lw=0.95, zorder=4)
        ax.plot([g4_x, g4_x + S], [g4_y + i * step, g4_y + i * step], color="#0A0A0A", lw=0.95, zorder=4)
    ax.add_patch(Rectangle((g4_x, g4_y), S, S, facecolor="none", edgecolor="#000000", lw=1.25, zorder=5))

    # --- Left Colorbars ---
    _draw_vbar(ax, 4.4, 74.2, 0.78, 15.0, rain_cmap, "高", "低",
               top_frac=0.92, bot_frac=0.14, title="总降水量\n(2024)", title_dy=0.75)
    _draw_vbar(ax, 4.4, 54.7, 0.78, 15.0, cattle_cmap, "15,000", "0",
               top_frac=0.80, bot_frac=0.06, title="区域负载量\n(2020)", title_dy=0.75)
    _draw_vbar(ax, 4.4, 33.4, 0.78, 14.8, well_cmap, "高", "低",
               top_frac=0.89, bot_frac=0.10, title="综合发展水平\n(2010–2021)", title_dy=0.75)

    # --- Middle & Right Colorbars ---
    _draw_vbar(ax, 35.6, 75.2, 0.78, 16.0, rain_cmap, "高", "低",
               top_frac=0.88, bot_frac=0.10, title="$T_0$ 降水", title_dy=0.95)
    _draw_vbar(ax, 35.6, 54.2, 0.78, 15.8, cattle_cmap, "高", "低",
               top_frac=0.86, bot_frac=0.12, title="$T_0$ 负载", title_dy=0.95)
    _draw_vbar(ax, 76.6, 13.8, 0.80, 16.8, grass_cmap, "高", "低",
               top_frac=0.88, bot_frac=0.10, title="$T_0$ 覆盖度", title_dy=0.85)

    # --- Top-Right: Precipitation Variability Scenario Bars ---
    bx0, by_top = 51.6, 94.3
    bh = 2.40
    bar_specs = [
        (18.5, "SSP1–2.6：可持续发展", ssp_colors[0], ssp_txt_colors[0]),
        (22.9, "SSP2–4.5：中等发展路径", ssp_colors[1], ssp_txt_colors[1]),
        (26.6, "SSP5–8.5：高排放发展路径", ssp_colors[2], ssp_txt_colors[2]),
    ]
    ax.text(bx0, by_top + 1.0, "降水变率情景", ha="left", va="bottom",
            fontsize=11.0, color="#111111")
    for idx, (bw, lbl, col, tcol) in enumerate(bar_specs):
        by = by_top - (idx + 1) * bh - idx * 0.08
        ax.add_patch(Rectangle((bx0, by), bw, bh, facecolor=col, edgecolor="none", zorder=3))
        ax.text(bx0 + 0.75, by + bh / 2.0, lbl, ha="left", va="center",
                fontsize=9.35, color=tcol, zorder=4)

    # --- Top-Right: 3D Isometric Stacked Layers ---
    _draw_iso_stack(ax, rain_grid, cx=64.6, cy_base=75.8, cmap=rain_cmap,
                    sx=11.4, sy=5.55, n_layers=4, dz=1.22)

    # --- Individual Silhouette + Bracket + Labels ---
    _draw_person_icon(ax, cx=22.4, y0=36.3, height=12.0, color="#0B0B0B")
    # Bracket beside upper torso
    brk_x = 26.8
    ax.plot([brk_x - 0.7, brk_x, brk_x, brk_x - 0.7], [45.6, 45.6, 43.3, 43.3],
            color="#111111", lw=1.0, zorder=5)
    ax.plot([brk_x, brk_x + 0.65], [44.45, 44.45], color="#111111", lw=1.0, zorder=5)
    ax.text(28.0, 45.5, "个体单元", ha="left", va="bottom", fontsize=10.5, color="#111111")
    ax.text(28.0, 43.8, "– $T_0$ 资金", ha="left", va="center", fontsize=9.8, color="#111111")
    ax.text(28.0, 41.8, "– $T_0$ 负载", ha="left", va="center", fontsize=9.8, color="#111111")

    # --- Conservation Legend (right of Grid 3) ---
    lx0 = 35.6
    ax.text(lx0, 26.0, "$T_0$ 保护态\n分区", ha="left", va="bottom",
            fontsize=10.3, color="#111111", linespacing=1.18)
    leg_items = [
        (cons_false, "否", 23.6),
        (cons_true, "是", 21.5),
        (cons_rest, "静置单元\n（无负载）", 19.3),
    ]
    sw = 1.38
    for col, lbl, ly in leg_items:
        ax.add_patch(Rectangle((lx0, ly), sw, sw, facecolor=col, edgecolor="#999999", lw=0.45, zorder=4))
        va = "center" if "\n" not in lbl else "top"
        ty = ly + sw / 2.0 if "\n" not in lbl else ly + sw + 0.05
        ax.text(lx0 + sw + 0.65, ty, lbl, ha="left", va=va,
                fontsize=9.4, color="#111111", linespacing=1.15)

    # --- Bottom-Right Brackets & Explanations under Grid 4 ---
    # Left bracket: spans 1 sub-plot (width = sub_step = 0.95)
    px_l = g4_x + 3.0 * step
    px_r = px_l + sub_step
    px_m = 0.5 * (px_l + px_r)
    by_top_brk = g4_y - 0.1
    by_bot_brk = g4_y - 1.15
    ax.plot([px_l, px_l, px_r, px_r], [by_top_brk, by_bot_brk, by_bot_brk, by_top_brk],
            color="#111111", lw=0.95, zorder=5)
    ax.plot([px_m, px_m], [by_bot_brk, by_bot_brk - 0.85], color="#111111", lw=0.95, zorder=5)

    # Right bracket: spans 1 full community cell (width = step = 1.90)
    cx_l = g4_x + 8.0 * step
    cx_r = cx_l + step
    cx_m = 0.5 * (cx_l + cx_r)
    ax.plot([cx_l, cx_l, cx_r, cx_r], [by_top_brk, by_bot_brk, by_bot_brk, by_top_brk],
            color="#111111", lw=0.95, zorder=5)
    ax.plot([cx_m, cx_m], [by_bot_brk, by_bot_brk - 0.85], color="#111111", lw=0.95, zorder=5)

    # Text columns beneath brackets (wide horizontal spacing, zero overlap)
    ax.text(55.4, 11.7, "单元", ha="left", va="top", fontsize=10.6, color="#111111")
    ax.text(55.4, 9.4, "– 覆盖度\n– 增长率（降水）\n– 占用状态（是/否）",
            ha="left", va="top", fontsize=9.15, color="#1A1A1A", linespacing=1.45)

    ax.text(69.5, 11.7, "群落分区", ha="left", va="top", fontsize=10.6, color="#111111")
    ax.text(69.5, 9.4, "– 个体单元\n– 保护状态\n– 负载规模",
            ha="left", va="top", fontsize=9.15, color="#1A1A1A", linespacing=1.45)

    # --- Crisp Dashed Connecting Arrows ---
    _draw_dashed_arrow(ax, [(6.4, 84.5), (13.2, 84.5)])
    _draw_dashed_arrow(ax, [(6.4, 63.1), (13.2, 63.1)])
    _draw_dashed_arrow(ax, [(6.4, 41.7), (18.2, 41.7)])
    # Rain right arrow toward variability scenarios
    _draw_dashed_arrow(ax, [(37.2, 84.5), (48.2, 84.5)])
    # Long diagonal arrow: rain -> initial landscape
    _draw_dashed_arrow(ax, [(41.0, 84.5), (61.2, 34.0)])
    # Elbow arrow: regional load -> initial landscape
    _draw_dashed_arrow(ax, [(37.4, 62.9), (42.8, 62.9), (58.0, 34.0)])
    # Elbow arrow: individuals -> initial landscape
    _draw_dashed_arrow(ax, [(37.2, 46.2), (40.2, 46.2), (54.5, 34.0)])
    # Horizontal arrow: conservation state -> initial landscape
    _draw_dashed_arrow(ax, [(44.4, 23.4), (54.5, 23.4)])

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    generate_figure(out_png)


if __name__ == "__main__":
    main()
