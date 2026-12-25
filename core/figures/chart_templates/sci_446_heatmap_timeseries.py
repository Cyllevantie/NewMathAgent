"""1:1 replication of d00446 (Nat Nanotechnol | Current time-series trace with break axes and schematic insets).

De-biomed and localized to Chinese generic engineering/system terminology:
- Current (nA) -> 电流 (nA)
- Time (s) -> 时间 (s)
- Top view -> 俯视图
- Strand codes B1/R3/B2/R4 -> 单元 B1 / 单元 R3 / 单元 B2 / 单元 R4
"""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(c):
    return np.array(mcolors.to_rgb(c), dtype=np.float64)


def _tint_with_white(rgb, white_weight):
    return rgb * (1.0 - white_weight) + np.ones(3) * white_weight


def _resolve_colors():
    """Return exact reference palette by default; switch dramatically under theme env vars."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or custom_env or cmap_env)

    if not recolor:
        return {
            "trace": "#6E85D9",
            "band": "#EDF4F8",
            "box_bg": "#E9E9E9",
            "wave_gray": "#9C9C9C",
            "b1": "#D07AC4",
            "r3": "#8FD99F",
            "b2": "#6E2E9C",
            "r4": "#E99B58",
            "helix_a": "#C85A50",
            "helix_b": "#EFEFEF",
            "barrier_head": "#D2C478",
            "barrier_tail": "#B3A45A",
            "ring_accent": "#CE645C",
            "ring_light": "#F2F2F2",
            "substrate": "#E0E0E0",
            "recolor": False,
        }

    pal = get_palette("auto")
    if len(pal) < 6:
        pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        c_trace = mcolors.to_hex(cmap(0.28)[:3])
        c_helix = mcolors.to_hex(cmap(0.78)[:3])
        c_barrier = mcolors.to_hex(cmap(0.55)[:3])
        c_ring = mcolors.to_hex(cmap(0.72)[:3])
        c_band = mcolors.to_hex(_tint_with_white(_hex_to_rgb(cmap(0.85)[:3]), 0.78))
    else:
        c_trace = pal[0]
        c_helix = pal[2]
        c_barrier = pal[4] if len(pal) > 4 else pal[3]
        c_ring = pal[2]
        c_band = mcolors.to_hex(_tint_with_white(_hex_to_rgb(pal[1]), 0.80))

    return {
        "trace": pal[0] if pal_env or custom_env else c_trace,
        "band": c_band,
        "box_bg": "#E9E9E9",
        "wave_gray": "#8F8F8F",
        "b1": pal[1],
        "r3": pal[2],
        "b2": pal[3],
        "r4": pal[4] if len(pal) > 4 else pal[1],
        "helix_a": c_helix,
        "helix_b": "#EAEAEA",
        "barrier_head": c_barrier,
        "barrier_tail": mcolors.to_hex(_hex_to_rgb(c_barrier) * 0.80),
        "ring_accent": c_ring,
        "ring_light": "#EBEBEB",
        "substrate": "#C9D0D4",
        "recolor": True,
    }


def _generate_current_trace(rng):
    """Generate realistic asymmetric high-frequency current trace segments."""
    def make_baseline(n):
        base = rng.normal(0.0055, 0.0092, size=n)
        # Tight flat lower floor around -0.015 and sparse upward spikes to +0.038
        low_clip = -0.0145 + rng.normal(0.0, 0.0016, size=n)
        y = np.maximum(base, low_clip)
        spikes = rng.random(n) < 0.05
        y[spikes] += rng.exponential(0.0085, size=spikes.sum())
        return np.clip(y, -0.018, 0.041)

    def make_open(n):
        base = rng.normal(0.098, 0.0155, size=n)
        spikes_up = rng.random(n) < 0.055
        spikes_dn = rng.random(n) < 0.055
        base[spikes_up] += rng.exponential(0.009, size=spikes_up.sum())
        base[spikes_dn] -= rng.exponential(0.010, size=spikes_dn.sum())
        return np.clip(base, 0.054, 0.143)

    return (
        make_baseline(4200),
        make_baseline(4200),
        make_baseline(4200),
        make_open(4200),
        make_open(4200),
    )


def _render_helix_bundle(accent_hex, light_hex, w=150, h=300, seed=7):
    """Render a 3D Phong-shaded vertical multi-helix bundle with alternating two-tone bands."""
    rng = np.random.default_rng(seed)
    c_acc = _hex_to_rgb(accent_hex)
    c_lgt = _hex_to_rgb(light_hex)

    rgba = np.zeros((h, w, 4), dtype=np.float64)
    yy, xx = np.mgrid[0:h, 0:w]
    xn = (xx - w / 2.0) / (w * 0.42)  # roughly -1..1 across bundle
    yn = yy / float(h)

    # Slight bundle tilt & organic outer envelope modulation
    tilt = (yn - 0.5) * 0.05
    x_shift = xn - tilt

    # Combine 3 overlapping vertical sub-columns for realistic tubular bundle look
    # Draw from outer/back to center/front
    zbuf = np.full((h, w), -1e9, dtype=np.float64)
    sub_cols = [
        (-0.56, 0.34, 0.15, -0.05),
        (0.56, 0.34, 0.75, 0.02),
        (-0.26, 0.36, 1.35, 0.12),
        (0.28, 0.35, 2.10, 0.10),
        (0.00, 0.38, 0.55, 0.22),
    ]
    light_dir = np.array([-0.42, -0.25, 0.87])
    light_dir /= np.linalg.norm(light_dir)

    for cx, rad, phase, z_off in sub_cols:
        # Slight helical wiggle along height
        wobble = 0.032 * np.sin(2.0 * np.pi * (yn * 3.8 + phase * 0.15))
        dx = (x_shift - (cx + wobble)) / rad
        inside = np.abs(dx) <= 1.0
        # Add subtle horizontal bead groove modulation
        groove = 0.94 + 0.06 * np.sin(2.0 * np.pi * yn * 26.0 + phase)
        mask = inside & (yn >= 0.02) & (yn <= 0.98)
        if not np.any(mask):
            continue
        dxm = dx[mask]
        ym = yn[mask]
        zm = np.sqrt(np.maximum(0.0, 1.0 - dxm * dxm)) * groove[mask]
        z_world = zm * rad + z_off
        upd = z_world > zbuf[mask]
        if not np.any(upd):
            continue

        idx_y = yy[mask][upd]
        idx_x = xx[mask][upd]
        d = dxm[upd]
        z = zm[upd]
        y_val = ym[upd]

        # Normal vector
        ny = 0.18 * np.cos(2.0 * np.pi * y_val * 26.0 + phase)
        nz = np.maximum(0.08, z)
        norm = np.sqrt(d * d + ny * ny + nz * nz)
        nx_n, ny_n, nz_n = d / norm, ny / norm, nz / norm

        # Diagonal helical stripe coloring (two alternating strands)
        theta = np.arctan2(d, nz)
        helix_coord = y_val * 10.5 + theta / (2.0 * np.pi) * 2.2 + phase * 0.35
        stripe = np.sin(2.0 * np.pi * helix_coord)
        mix = np.clip(0.5 + 2.8 * stripe, 0.0, 1.0)[:, None]
        # Subtle organic grain so it feels molecular/granular
        grain = 0.92 + 0.16 * rng.random((len(idx_y), 1))
        base_col = (c_acc[None, :] * mix + c_lgt[None, :] * (1.0 - mix)) * grain

        # Phong lighting + soft ambient occlusion (brighter, cleaner look)
        ndotl = np.clip(nx_n * light_dir[0] + ny_n * light_dir[1] + nz_n * light_dir[2], 0.0, 1.0)
        ao = 0.72 + 0.28 * np.clip(z + 0.25, 0.0, 1.0)
        ambient = 0.46
        diff = 0.56 * ndotl
        spec = 0.12 * (ndotl ** 14)

        col = np.clip(base_col * (ambient + diff)[:, None] * ao[:, None] + spec[:, None], 0.0, 1.0)
        rgba[idx_y, idx_x, :3] = col
        rgba[idx_y, idx_x, 3] = 1.0
        zbuf[idx_y, idx_x] = z_world[upd]

    # Soft jagged top/bottom end caps via alpha feather
    edge_y = np.minimum(yn / 0.04, (1.0 - yn) / 0.04)
    rgba[:, :, 3] *= np.clip(edge_y, 0.0, 1.0)
    return rgba


def _render_top_view(accent_hex, light_hex, sub_hex, n_pores=2, w=180, h=220):
    """Render hexagonal packed gray substrate with fused multi-pore beaded cross-section."""
    c_acc = _hex_to_rgb(accent_hex)
    c_lgt = _hex_to_rgb(light_hex)
    c_sub = _hex_to_rgb(sub_hex)
    c_acc_hi = _tint_with_white(c_acc, 0.42)

    img = np.ones((h, w, 3), dtype=np.float64) * (c_sub * 0.94)
    yy, xx = np.mgrid[0:h, 0:w]

    # 1. Background hexagonal packed spherical grid (soft bright substrate array)
    sp = 11.5
    rad = 5.9
    row_h = sp * 0.866
    n_rows = int(h / row_h) + 2
    n_cols = int(w / sp) + 2
    for r in range(-1, n_rows):
        cy = r * row_h
        offset = (sp * 0.5) if (r % 2) else 0.0
        for c in range(-1, n_cols):
            cx = c * sp + offset
            y0, y1 = max(0, int(cy - rad - 1)), min(h, int(cy + rad + 2))
            x0, x1 = max(0, int(cx - rad - 1)), min(w, int(cx + rad + 2))
            if y0 >= y1 or x0 >= x1:
                continue
            dx = (xx[y0:y1, x0:x1] - cx) / rad
            dy = (yy[y0:y1, x0:x1] - cy) / rad
            r2 = dx * dx + dy * dy
            m = r2 <= 1.0
            if not np.any(m):
                continue
            nz = np.sqrt(np.maximum(0.0, 1.0 - r2[m]))
            shade = np.clip(0.80 + 0.22 * (-0.35 * dx[m] - 0.35 * dy[m] + 0.86 * nz), 0.72, 1.04)
            col = np.clip(c_sub[None, :] * shade[:, None], 0.0, 1.0)
            img[y0:y1, x0:x1][m] = col

    # 2. Helper to stamp a shaded 3D bead
    def stamp_bead(cx, cy, br, color, shadow=True):
        if shadow:
            sy, sx = cy + 2.5, cx + 2.0
            sr = br * 1.08
            y0, y1 = max(0, int(sy - sr - 1)), min(h, int(sy + sr + 2))
            x0, x1 = max(0, int(sx - sr - 1)), min(w, int(sx + sr + 2))
            if y0 < y1 and x0 < x1:
                d2 = ((xx[y0:y1, x0:x1] - sx) / sr) ** 2 + ((yy[y0:y1, x0:x1] - sy) / sr) ** 2
                m = d2 < 1.0
                img[y0:y1, x0:x1][m] *= (1.0 - 0.28 * (1.0 - d2[m]))[:, None]
        y0, y1 = max(0, int(cy - br - 1)), min(h, int(cy + br + 2))
        x0, x1 = max(0, int(cx - br - 1)), min(w, int(cx + br + 2))
        if y0 >= y1 or x0 >= x1:
            return
        dx = (xx[y0:y1, x0:x1] - cx) / br
        dy = (yy[y0:y1, x0:x1] - cy) / br
        r2 = dx * dx + dy * dy
        m = r2 <= 1.0
        if not np.any(m):
            return
        nz = np.sqrt(np.maximum(0.0, 1.0 - r2[m]))
        ndotl = np.clip(-0.42 * dx[m] - 0.42 * dy[m] + 0.80 * nz, 0.0, 1.0)
        spec = 0.22 * (ndotl ** 10)
        shade = 0.46 + 0.62 * ndotl
        col = np.clip(color[None, :] * shade[:, None] + spec[:, None], 0.0, 1.0)
        img[y0:y1, x0:x1][m] = col

    # 3. Draw dark recessed inner pores and alternating beaded ring perimeter
    cx0 = w * 0.50
    if n_pores == 2:
        centers = [h * 0.33, h * 0.67]
        ring_r = 30.0
        n_beads = 16
        bead_r = 11.2
    else:
        centers = [h * 0.25, h * 0.50, h * 0.75]
        ring_r = 28.0
        n_beads = 16
        bead_r = 10.6

    # Soft recessed pore centers (darker tinted gray)
    for cy in centers:
        d2 = ((xx - cx0) / (ring_r * 0.85)) ** 2 + ((yy - cy) / (ring_r * 0.85)) ** 2
        m = d2 < 1.0
        img[m] = img[m] * (0.68 + 0.32 * d2[m])[:, None]

    # Collect outer beaded ring around each pore
    beads = []
    for p_idx, cy in enumerate(centers):
        for k in range(n_beads):
            ang = 2.0 * np.pi * k / n_beads + p_idx * 0.25
            bx = cx0 + ring_r * np.cos(ang)
            by = cy + ring_r * np.sin(ang)
            # Keep slight overlap at pinch points without cluttering inside other pore
            skip = False
            for q_idx, qy in enumerate(centers):
                if q_idx != p_idx and np.hypot(bx - cx0, by - qy) < ring_r * 0.72:
                    skip = True
                    break
            if skip:
                continue
            tone = (k + p_idx) % 3
            col = c_acc if tone == 0 else (c_acc_hi if tone == 1 else c_lgt)
            beads.append((bx, by, bead_r, col))

    # Stamp shadows first, then spheres
    for bx, by, br, col in beads:
        stamp_bead(bx, by, br, col, shadow=True)
    # Extra inner accent beads to create solid double-walled beaded look
    for p_idx, cy in enumerate(centers):
        for k in range(8):
            ang = 2.0 * np.pi * k / 8.0 + 0.4
            bx = cx0 + (ring_r + 1.5) * np.cos(ang)
            by = cy + (ring_r + 1.5) * np.sin(ang)
            if abs(bx - cx0) < ring_r * 0.55 and p_idx != 0 and p_idx != len(centers) - 1:
                continue
            col = c_acc if (k % 2 == 0) else c_lgt
            stamp_bead(bx, by, bead_r * 0.76, col, shadow=False)

    return np.clip(img, 0.0, 1.0)


def _draw_barrier_layer(ax, y_center, half_h, x_min, x_max, head_col, tail_col, gap=None):
    """Draw a dense horizontal dual-layer barrier array of paired vertical pillars & spherical caps."""
    n = 46
    xs = np.linspace(x_min, x_max, n)
    if gap is not None:
        g0, g1 = gap
        xs = xs[(xs < g0) | (xs > g1)]

    # Soft golden background ribbon
    if gap is None:
        ax.add_patch(mpatches.Rectangle(
            (x_min, y_center - half_h * 0.78), x_max - x_min, half_h * 1.56,
            facecolor=_tint_with_white(_hex_to_rgb(tail_col), 0.72), edgecolor="none", zorder=2
        ))
    else:
        for a, b in [(x_min, gap[0]), (gap[1], x_max)]:
            if b > a:
                ax.add_patch(mpatches.Rectangle(
                    (a, y_center - half_h * 0.78), b - a, half_h * 1.56,
                    facecolor=_tint_with_white(_hex_to_rgb(tail_col), 0.72), edgecolor="none", zorder=2
                ))

    # Paired vertical stems (slightly wavy tails)
    ys_top = y_center + half_h * 0.72
    ys_bot = y_center - half_h * 0.72
    dx = (x_max - x_min) / n * 0.16
    for x in xs:
        ax.plot([x - dx, x - dx * 0.6], [ys_top, y_center + half_h * 0.05], color=tail_col, lw=0.85, zorder=3)
        ax.plot([x + dx, x + dx * 0.6], [ys_top, y_center + half_h * 0.05], color=tail_col, lw=0.85, zorder=3)
        ax.plot([x - dx, x - dx * 0.6], [ys_bot, y_center - half_h * 0.05], color=tail_col, lw=0.85, zorder=3)
        ax.plot([x + dx, x + dx * 0.6], [ys_bot, y_center - half_h * 0.05], color=tail_col, lw=0.85, zorder=3)

    # Shaded spherical caps along top and bottom surfaces
    edge_col = mcolors.to_hex(_hex_to_rgb(tail_col) * 0.82)
    hi_col = mcolors.to_hex(_tint_with_white(_hex_to_rgb(head_col), 0.55))
    ax.scatter(xs, np.full_like(xs, ys_top), s=13, color=head_col, edgecolor=edge_col, linewidth=0.25, zorder=4)
    ax.scatter(xs, np.full_like(xs, ys_bot), s=13, color=head_col, edgecolor=edge_col, linewidth=0.25, zorder=4)
    ax.scatter(xs - dx * 0.4, np.full_like(xs, ys_top + half_h * 0.09), s=2.2, color=hi_col, edgecolor="none", zorder=5)
    ax.scatter(xs - dx * 0.4, np.full_like(xs, ys_bot + half_h * 0.09), s=2.2, color=hi_col, edgecolor="none", zorder=5)


def _draw_wave_icon(ax, x0, y0, width, amp, tail_color, gray_color):
    """Draw a compact two-tone ribbon/wave module icon."""
    t = np.linspace(0.0, 1.0, 120)
    xs = x0 + t * width
    ys = y0 + amp * np.sin(2.0 * np.pi * 2.15 * t + 0.35)
    split = 34
    ax.plot(xs[split - 1:], ys[split - 1:], color=gray_color, lw=2.3, solid_capstyle="round", zorder=5)
    ax.plot(xs[:split], ys[:split], color=tail_color, lw=2.3, solid_capstyle="round", zorder=6)


def _draw_rotation_arrow(ax, cx, cy, half_w, h):
    """Draw a crisp horizontal arrow crossed by a small circular rotation loop."""
    ax.annotate(
        "",
        xy=(cx + half_w, cy),
        xytext=(cx - half_w, cy),
        arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.2", lw=1.05, color="#111111"),
        zorder=5,
    )
    # Small elliptical rotation arc looping around the middle of the horizontal shaft
    arc = mpatches.Arc(
        (cx, cy), width=half_w * 0.72, height=h,
        angle=0, theta1=200, theta2=155,
        lw=0.95, color="#111111", zorder=6,
    )
    ax.add_patch(arc)
    # Tiny arrowhead on the arc
    ang = np.deg2rad(155)
    ax_pt = cx + half_w * 0.36 * np.cos(ang)
    ay_pt = cy + h * 0.50 * np.sin(ang)
    ax.annotate(
        "",
        xy=(ax_pt + 0.008, ay_pt - 0.045),
        xytext=(ax_pt, ay_pt),
        arrowprops=dict(arrowstyle="-|>,head_length=0.24,head_width=0.16", lw=0.85, color="#111111"),
        zorder=6,
    )


def _draw_inset_schematic(fig, rect, colors, inserted=False):
    """Create a dashed-border schematic inset showing vertical bundle, barrier, arrow & top view."""
    iax = fig.add_axes(rect)
    iax.set_xlim(0.0, 1.0)
    iax.set_ylim(0.0, 1.0)
    iax.set_xticks([])
    iax.set_yticks([])
    iax.set_facecolor("#FFFFFF")
    for spine in iax.spines.values():
        spine.set_edgecolor("#111111")
        spine.set_linewidth(1.15)
        spine.set_linestyle((0, (4.5, 3.0)))

    # 1. Horizontal dual-layer barrier across the full inset width
    if not inserted:
        barrier_y = 0.125
        barrier_hh = 0.068
        _draw_barrier_layer(iax, barrier_y, barrier_hh, 0.0, 1.0,
                            colors["barrier_head"], colors["barrier_tail"], gap=None)
        bundle_extent = [0.065, 0.325, 0.190, 0.960]
    else:
        barrier_y = 0.275
        barrier_hh = 0.068
        _draw_barrier_layer(iax, barrier_y, barrier_hh, 0.0, 1.0,
                            colors["barrier_head"], colors["barrier_tail"], gap=(0.105, 0.285))
        bundle_extent = [0.065, 0.325, 0.025, 0.895]

    # 2. 3D helical vertical bundle
    helix_img = _render_helix_bundle(colors["helix_a"], colors["helix_b"],
                                     w=150, h=300, seed=(11 if not inserted else 23))
    iax.imshow(helix_img, extent=bundle_extent, aspect="auto", zorder=6, interpolation="bilinear")

    # 3. Middle label + rotation arrow
    iax.text(0.495, 0.70, "俯视图", ha="center", va="center", fontsize=9.8,
             color="#111111", zorder=7)
    _draw_rotation_arrow(iax, 0.495, 0.46, half_w=0.145, h=0.14)

    # 4. Right top-view cross-section on packed gray substrate
    n_pores = 2 if not inserted else 3
    top_img = _render_top_view(colors["ring_accent"], colors["ring_light"],
                               colors["substrate"], n_pores=n_pores, w=180, h=220)
    tv_y0 = 0.215 if not inserted else 0.355
    tv_y1 = 0.960 if not inserted else 0.965
    iax.imshow(top_img, extent=[0.665, 0.975, tv_y0, tv_y1], aspect="auto",
               zorder=4, interpolation="bilinear")
    return iax


def build_figure():
    colors = _resolve_colors()
    rng = np.random.default_rng(42)

    # Canvas matches reference aspect ratio (1370 x 789, ar=1.7364)
    fig = plt.figure(figsize=(10.0, 5.76), facecolor="#FFFFFF")
    # Anchor exact outer canvas bounds so bbox_inches='tight' preserves 1.7364 AR cleanly
    fig.text(0.004, 0.996, " ", fontsize=1, color="#FFFFFF")
    fig.text(0.996, 0.004, " ", fontsize=1, color="#FFFFFF")

    ax = fig.add_axes([0.135, 0.176, 0.799, 0.714])
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(-0.15, 0.25)

    # 1. Pale blue vertical highlight band (1,950 s to 2,050 s)
    ax.axvspan(0.500, 0.749, color=colors["band"], zorder=0, linewidth=0)

    # 2. Generate and plot the 5 high-frequency current trace segments
    seg1, seg2, seg3, seg4, seg5 = _generate_current_trace(rng)
    x1 = np.linspace(0.000, 0.125, len(seg1))
    x2 = np.linspace(0.250, 0.375, len(seg2))
    x3 = np.linspace(0.500, 0.623, len(seg3))
    x4 = np.linspace(0.623, 0.749, len(seg4))
    x5 = np.linspace(0.863, 1.000, len(seg5))

    trace_lw = 0.66
    ax.plot(x1, seg1, color=colors["trace"], lw=trace_lw, zorder=3)
    ax.plot(x2, seg2, color=colors["trace"], lw=trace_lw, zorder=3)
    # Continuous transition across 1,950 -> 2,000 -> 2,050
    ax.plot(np.concatenate([x3, x4]), np.concatenate([seg3, seg4]),
            color=colors["trace"], lw=trace_lw, zorder=3)
    ax.plot(x5, seg5, color=colors["trace"], lw=trace_lw, zorder=3)

    # 3. Dashed horizontal connectors across the 3 time-axis breaks
    dash_kw = dict(color=colors["trace"], lw=2.0, dashes=(4.8, 3.0), solid_capstyle="butt", zorder=3)
    ax.plot([0.133, 0.242], [0.002, 0.002], **dash_kw)
    ax.plot([0.383, 0.492], [0.002, 0.002], **dash_kw)
    ax.plot([0.757, 0.855], [0.095, 0.095], **dash_kw)

    # 4. Axes ticks, spines, labels
    y_ticks = [-0.15, -0.10, -0.05, 0.0, 0.05, 0.10, 0.15, 0.20, 0.25]
    y_labels = ["-0.15", "-0.10", "-0.05", "0", "0.05", "0.10", "0.15", "0.20", "0.25"]
    ax.set_yticks(y_ticks)
    ax.set_yticklabels(y_labels, fontsize=10.5, color="#111111")

    x_ticks = [0.000, 0.125, 0.250, 0.375, 0.500, 0.623, 0.749, 0.863, 1.000]
    x_labels = ["0", "50", "1,000", "1,050", "1,950", "2,000", "2,050", "2,950", "3,000"]
    ax.set_xticks(x_ticks)
    ax.set_xticklabels(x_labels, fontsize=10.5, color="#111111")

    ax.tick_params(axis="both", which="major", direction="in", length=5.5, width=0.9,
                   top=False, right=False, pad=6)
    for spine in ax.spines.values():
        spine.set_linewidth(0.95)
        spine.set_color("#111111")

    ax.set_ylabel("电流 (nA)", fontsize=12.5, color="#111111", labelpad=8)
    ax.set_xlabel("时间 (s)", fontsize=12.5, color="#111111", labelpad=8)

    # 5. Draw 3 clean axis break marks ('//') on the bottom spine
    for bx in [0.189, 0.439, 0.807]:
        # White gap covering bottom spine
        ax.plot([bx - 0.007, bx + 0.007], [-0.15, -0.15],
                color="#FFFFFF", lw=3.0, clip_on=False, zorder=7)
        # Parallel slanted slashes
        for s_off in [-0.006, 0.006]:
            ax.plot([bx + s_off - 0.0045, bx + s_off + 0.0045], [-0.163, -0.137],
                    color="#111111", lw=1.05, clip_on=False, zorder=8)

    # 6. Two compact gray module tag boxes with wavy two-tone icons & curved black arrows
    def add_module_box(x0, y0, w_box, h_box, top_col, top_lbl, bot_col, bot_lbl, arrow_end):
        box = mpatches.Rectangle((x0, y0), w_box, h_box,
                                 facecolor=colors["box_bg"], edgecolor="none", zorder=4)
        ax.add_patch(box)
        icon_w = w_box * 0.28
        _draw_wave_icon(ax, x0 + w_box * 0.07, y0 + h_box * 0.71, icon_w, h_box * 0.14,
                        top_col, colors["wave_gray"])
        _draw_wave_icon(ax, x0 + w_box * 0.07, y0 + h_box * 0.29, icon_w, h_box * 0.14,
                        bot_col, colors["wave_gray"])
        ax.text(x0 + w_box * 0.41, y0 + h_box * 0.71, top_lbl,
                ha="left", va="center", fontsize=9.8, color="#111111", zorder=6)
        ax.text(x0 + w_box * 0.41, y0 + h_box * 0.29, bot_lbl,
                ha="left", va="center", fontsize=9.8, color="#111111", zorder=6)
        # Curved solid black arrow pointing down-right to the trace
        ax.annotate(
            "",
            xy=arrow_end,
            xytext=(x0 + w_box * 0.36, y0 - 0.005),
            arrowprops=dict(
                arrowstyle="-|>,head_length=0.45,head_width=0.25",
                color="#111111",
                lw=2.05,
                connectionstyle="arc3,rad=0.22",
            ),
            zorder=6,
        )

    add_module_box(
        0.012, 0.106, 0.145, 0.049,
        colors["b1"], "单元 B1",
        colors["r3"], "单元 R3",
        arrow_end=(0.080, 0.050),
    )
    add_module_box(
        0.232, 0.106, 0.145, 0.049,
        colors["b2"], "单元 B2",
        colors["r4"], "单元 R4",
        arrow_end=(0.302, 0.050),
    )

    # 7. Dashed connector arrows from both inset boxes to the state transition at t=2,000 s
    # Upper inset bottom-right corner -> just before jump
    ax.annotate(
        "",
        xy=(0.619, 0.036),
        xytext=(0.619, 0.107),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.45,head_width=0.25",
            color="#111111",
            lw=1.15,
            linestyle=(0, (3.2, 2.2)),
        ),
        zorder=6,
    )
    # Lower inset upper-left corner -> just after jump
    ax.annotate(
        "",
        xy=(0.631, 0.052),
        xytext=(0.631, -0.014),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.45,head_width=0.25",
            color="#111111",
            lw=1.15,
            linestyle=(0, (3.2, 2.2)),
        ),
        zorder=6,
    )

    # 8. Two dashed schematic inset axes (positioned accurately in figure coordinates)
    ax_l, ax_b, ax_w, ax_h = 0.135, 0.176, 0.799, 0.714
    def data_to_fig_rect(x0, x1, y0, y1):
        fx0 = ax_l + x0 * ax_w
        fw = (x1 - x0) * ax_w
        fy0 = ax_b + ((y0 + 0.15) / 0.40) * ax_h
        fh = ((y1 - y0) / 0.40) * ax_h
        return [fx0, fy0, fw, fh]

    upper_rect = data_to_fig_rect(0.391, 0.619, 0.108, 0.222)
    lower_rect = data_to_fig_rect(0.631, 0.858, -0.119, -0.013)
    _draw_inset_schematic(fig, upper_rect, colors, inserted=False)
    _draw_inset_schematic(fig, lower_rect, colors, inserted=True)

    # 9. Panel label 'b' at top-left outside the frame
    fig.text(0.043, 0.903, "b", fontsize=17.5, fontweight="bold", color="#111111",
             ha="left", va="center")

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
