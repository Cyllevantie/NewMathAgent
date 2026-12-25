import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.colorbar import ColorbarBase
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_colormap():
    """Return active colormap: env override for theme recolor, else exact reference green ramp."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        cols = get_palette("auto")
        if len(cols) >= 3:
            return LinearSegmentedColormap.from_list(
                "custom_spiral",
                [(0.0, "#FFFFFF"), (0.28, cols[0]), (0.62, cols[1]), (1.0, cols[2])],
            )
        if len(cols) >= 1:
            return LinearSegmentedColormap.from_list(
                "custom_spiral",
                [(0.0, "#FFFFFF"), (0.5, cols[0]), (1.0, "#101820")],
            )

    return LinearSegmentedColormap.from_list(
        "ref_spiral_green",
        [
            (0.00, "#FFFFFF"),
            (0.09, "#F1F8F3"),
            (0.20, "#C7EBD5"),
            (0.35, "#74D39D"),
            (0.50, "#0DB45B"),
            (0.70, "#136D38"),
            (0.88, "#1A2E1B"),
            (1.00, "#080C08"),
        ],
    )


def _spiral_arc_length(r, b):
    """Exact arc length of Archimedean spiral r(theta) = a + b*theta."""
    return 0.5 / b * (r * np.sqrt(r * r + b * b) + b * b * np.arcsinh(r / b))


def _generate_data(rng, n_cores, n_tracks, theta_mid):
    """Synthesize realistic 1,536 x 11 displacement (%) matrix with radial streaks & sparse hits."""
    # Gentle low-amplitude cell noise so radial bands dominate (matching airy reference texture)
    data = rng.exponential(scale=1.8, size=(n_cores, n_tracks))

    # Soft angularly clustered baseline arcs across the spiral
    ang_grid = np.linspace(0, 1, n_cores)
    patch_env = np.zeros(n_cores)
    for freq, amp, phase in [
        (3.5, 4.2, 0.3),
        (8.0, 4.8, 2.0),
        (17.0, 3.6, 1.1),
        (31.0, 2.6, 4.5),
        (56.0, 1.8, 0.8),
    ]:
        patch_env += amp * np.clip(np.sin(2 * np.pi * freq * ang_grid + phase), 0.0, 1.0)
    data += patch_env[:, None] * rng.uniform(0.55, 1.15, size=(n_cores, n_tracks))

    # Strong radial core-level correlation (characteristic continuous radial bands/stripes)
    core_strength = np.zeros(n_cores)
    active_cores = rng.random(n_cores) < 0.32
    core_strength[active_cores] = rng.uniform(5.0, 16.5, size=active_cores.sum())

    # Occasional crisp pale-sage/green radial columns around the whole spiral
    med_rays = rng.random(n_cores) < 0.06
    core_strength[med_rays] = rng.uniform(14.0, 24.0, size=med_rays.sum())

    # Prominent vivid green radial streaks matching bottom-left / bottom-right rays of reference
    streak_specs = [
        (4.0 * np.pi + np.deg2rad(248), 32.0),
        (4.0 * np.pi + np.deg2rad(251), 38.0),
        (4.0 * np.pi + np.deg2rad(266), 30.0),
        (6.0 * np.pi + np.deg2rad(244), 38.0),
        (6.0 * np.pi + np.deg2rad(246.5), 42.0),
        (6.0 * np.pi + np.deg2rad(257), 31.0),
        (6.0 * np.pi + np.deg2rad(260), 39.0),
        (6.0 * np.pi + np.deg2rad(288), 30.0),
        (6.0 * np.pi + np.deg2rad(296), 34.0),
        (6.0 * np.pi + np.deg2rad(306), 27.0),
        (6.0 * np.pi + np.deg2rad(322), 26.0),
        (6.0 * np.pi + np.deg2rad(334), 24.0),
        (2.0 * np.pi + np.deg2rad(124), 26.0),
        (2.0 * np.pi + np.deg2rad(252), 28.0),
        (2.0 * np.pi + np.deg2rad(304), 26.0),
        (6.0 * np.pi + np.deg2rad(18), 22.0),
        (6.0 * np.pi + np.deg2rad(68), 21.0),
        (6.0 * np.pi + np.deg2rad(106), 23.0),
        (6.0 * np.pi + np.deg2rad(145), 22.0),
        (6.0 * np.pi + np.deg2rad(185), 20.0),
    ]
    for sa, amp in streak_specs:
        idx = int(np.argmin(np.abs(theta_mid - sa)))
        core_strength[idx] = amp * rng.uniform(0.92, 1.12)
        if idx + 1 < n_cores and rng.random() < 0.45:
            core_strength[idx + 1] = amp * rng.uniform(0.45, 0.72)

    # Extra soft broad green glow around inner/lower turns (matching airy pale-mint arcs)
    for th_c, w_rad, amp in [
        (3.4 * np.pi, 0.95, 7.5),
        (5.45 * np.pi, 1.05, 8.5),
        (6.55 * np.pi, 0.75, 5.5),
        (5.9 * np.pi, 0.65, 6.0),
    ]:
        w = np.exp(-0.5 * ((theta_mid - th_c) / w_rad) ** 2)
        data += (w * amp)[:, None] * rng.uniform(0.60, 1.15, size=(n_cores, n_tracks))

    # High radial coherence across tracks 0..9
    track_profile = rng.uniform(0.70, 1.12, size=(n_cores, n_tracks))
    data += core_strength[:, None] * track_profile

    # Gently lighten the outermost turn and bottom-right end so it looks airy & clean
    outer_fade = np.where(theta_mid > 6.0 * np.pi, 0.68, 1.0)
    end_fade = np.where(theta_mid > 7.55 * np.pi, 0.55, 1.0)
    data *= (outer_fade * end_fade)[:, None]

    # Very sparse individual elevated cells (much fewer speckles than before)
    n_hits = 18
    hit_c = rng.integers(0, n_cores, size=n_hits)
    hit_t = rng.integers(0, n_tracks - 1, size=n_hits)
    data[hit_c, hit_t] = rng.uniform(42.0, 62.0, size=n_hits)

    # Tiny handful of crisp dark-green single-cell hits (like reference dots)
    rare_angles = [
        0.55 * np.pi, 1.82 * np.pi, 2.38 * np.pi, 3.86 * np.pi,
        4.41 * np.pi, 5.18 * np.pi, 6.56 * np.pi, 7.12 * np.pi,
    ]
    for ra in rare_angles:
        ri = int(np.argmin(np.abs(theta_mid - ra)))
        rt = int(rng.integers(2, n_tracks - 2))
        data[ri, rt] = rng.uniform(58.0, 76.0)

    # Control track (outermost track index 10): very low baseline (mostly white)
    ctrl_noise = rng.exponential(scale=1.1, size=n_cores)
    ctrl_mask = rng.random(n_cores) < 0.78
    ctrl_noise[ctrl_mask] *= 0.22
    data[:, -1] = np.clip(ctrl_noise, 0.0, 9.0)

    # Keep ~35% of cells near-white (<= 3%) for crisp breathing space
    quiet = rng.random(data.shape) < 0.30
    data[quiet] *= rng.uniform(0.08, 0.38, size=quiet.sum())

    # Signature highlighted hit pair (1 & 2) in Turn 3 around 101 deg, near outer edge
    hit_theta = 4.0 * np.pi + np.deg2rad(101.8)
    hit_idx = int(np.argmin(np.abs(theta_mid - hit_theta)))
    data[hit_idx, 9] = 97.0
    data[hit_idx, 8] = 84.0
    if hit_idx - 1 >= 0:
        data[hit_idx - 1, 9] = 64.0

    data = np.clip(data, 0.0, 100.0)
    return data, hit_idx


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(27701)
    cmap = _build_colormap()
    norm = Normalize(vmin=0.0, vmax=100.0)

    # Exact measured spiral geometry (normalized to pitch = 1.0)
    r0 = 0.9627
    pitch = 1.0
    n_turns = 4.0
    theta_max = 2.0 * np.pi * n_turns
    n_tracks = 11
    n_cores = 1536
    b = pitch / (2.0 * np.pi)

    # Constant arc-length binning along the spiral centerline
    a_mid = r0 + 0.5 * pitch
    theta_dense = np.linspace(0.0, theta_max, 20000)
    r_dense = a_mid + b * theta_dense
    s_dense = _spiral_arc_length(r_dense, b)
    s_edges = np.linspace(s_dense[0], s_dense[-1], n_cores + 1)
    theta_edges = np.interp(s_edges, s_dense, theta_dense)
    theta_mid = 0.5 * (theta_edges[:-1] + theta_edges[1:])

    data, hit_idx = _generate_data(rng, n_cores, n_tracks, theta_mid)

    # Build exact spiral quadrilateral polygons for all 1,536 x 11 cells
    dr = pitch / n_tracks
    t0 = theta_edges[:-1]
    t1 = theta_edges[1:]
    cos0, sin0 = np.cos(t0), np.sin(t0)
    cos1, sin1 = np.cos(t1), np.sin(t1)
    r_base0 = r0 + b * t0
    r_base1 = r0 + b * t1

    verts = np.empty((n_cores * n_tracks, 4, 2), dtype=np.float64)
    vals = np.empty(n_cores * n_tracks, dtype=np.float64)
    for j in range(n_tracks):
        r0_in = r_base0 + j * dr
        r0_out = r0_in + dr
        r1_in = r_base1 + j * dr
        r1_out = r1_in + dr
        sl = slice(j * n_cores, (j + 1) * n_cores)
        verts[sl, 0, 0] = r0_in * cos0
        verts[sl, 0, 1] = r0_in * sin0
        verts[sl, 1, 0] = r0_out * cos0
        verts[sl, 1, 1] = r0_out * sin0
        verts[sl, 2, 0] = r1_out * cos1
        verts[sl, 2, 1] = r1_out * sin1
        verts[sl, 3, 0] = r1_in * cos1
        verts[sl, 3, 1] = r1_in * sin1
        vals[sl] = data[:, j]

    # Exact canvas bounds matching reference 1555 x 1481 (ar = 1.050)
    fig = plt.figure(figsize=(8.4, 8.0), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    xlim = (-6.008, 6.896)
    ylim = (-6.274, 6.017)
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    # White anchor frame so bbox_inches="tight" keeps exact 1.05 canvas ratio
    ax.add_patch(
        patches.Rectangle(
            (xlim[0] + 0.02, ylim[0] + 0.02),
            (xlim[1] - xlim[0]) - 0.04,
            (ylim[1] - ylim[0]) - 0.04,
            facecolor="none",
            edgecolor="#FFFFFF",
            linewidth=0.2,
            zorder=0,
        )
    )

    # Render heatmap quads
    face_colors = cmap(norm(vals))
    poly = PolyCollection(
        verts,
        facecolors=face_colors,
        edgecolors=face_colors,
        linewidths=0.18,
        antialiased=True,
        zorder=2,
    )
    ax.add_collection(poly)

    # Render continuous black spiral divider boundary (theta: 0 -> 10*pi covers all inner & outer edges)
    th_line = np.linspace(0.0, theta_max + 2.0 * np.pi, 2400)
    r_line = r0 + b * th_line
    ax.plot(r_line * np.cos(th_line), r_line * np.sin(th_line), color="#2A2A2A", linewidth=0.72, zorder=4)

    # Slightly crisper outermost turn stroke for publication polish
    th_out = np.linspace(theta_max, theta_max + 2.0 * np.pi, 800)
    r_out = r0 + b * th_out
    ax.plot(r_out * np.cos(th_out), r_out * np.sin(th_out), color="#111111", linewidth=1.10, zorder=4)

    # Start radial cap (theta = 0) and end radial cap (theta = 8*pi)
    ax.plot([r0, r0 + pitch], [0.0, 0.0], color="#2A2A2A", linewidth=0.78, zorder=4)
    ax.plot([r0 + n_turns * pitch, r0 + (n_turns + 1.0) * pitch], [0.0, 0.0], color="#111111", linewidth=1.10, zorder=4)

    # Outline the signature highlighted hit cell (track 9 at hit_idx)
    ht0, ht1 = theta_edges[hit_idx], theta_edges[hit_idx + 1]
    hr0_in = r0 + b * ht0 + 8.5 * dr
    hr0_out = r0 + b * ht0 + 10.0 * dr
    hr1_in = r0 + b * ht1 + 8.5 * dr
    hr1_out = r0 + b * ht1 + 10.0 * dr
    hit_poly = patches.Polygon(
        [
            (hr0_in * np.cos(ht0), hr0_in * np.sin(ht0)),
            (hr0_out * np.cos(ht0), hr0_out * np.sin(ht0)),
            (hr1_out * np.cos(ht1), hr1_out * np.sin(ht1)),
            (hr1_in * np.cos(ht1), hr1_in * np.sin(ht1)),
        ],
        closed=True,
        facecolor="none",
        edgecolor="#0A0A0A",
        linewidth=0.65,
        zorder=5,
    )
    ax.add_patch(hit_poly)

    # Compute center of highlighted hit for crisp callout arrows (1 & 2)
    h_th = theta_mid[hit_idx]
    h_r = r0 + b * h_th + 9.25 * dr
    hx, hy = h_r * np.cos(h_th), h_r * np.sin(h_th)

    # Callout circle 1 (below-right inside Turn 3)
    c1_x, c1_y = hx + 0.14, hy - 0.72
    ax.add_patch(patches.Circle((c1_x, c1_y), radius=0.22, facecolor="#FFFFFF", edgecolor="#111111", linewidth=0.95, zorder=7))
    ax.text(c1_x, c1_y, "1", ha="center", va="center", fontsize=10.5, fontweight="bold", color="#111111", zorder=8)
    ax.annotate(
        "",
        xy=(hx + 0.01, hy - 0.09),
        xytext=(c1_x - 0.03, c1_y + 0.23),
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color="#111111", lw=1.15, shrinkA=0, shrinkB=0),
        zorder=6,
    )

    # Callout circle 2 (left-below inside Turn 3)
    c2_x, c2_y = hx - 0.65, hy - 0.22
    ax.add_patch(patches.Circle((c2_x, c2_y), radius=0.22, facecolor="#FFFFFF", edgecolor="#111111", linewidth=0.95, zorder=7))
    ax.text(c2_x, c2_y, "2", ha="center", va="center", fontsize=10.5, fontweight="bold", color="#111111", zorder=8)
    ax.annotate(
        "",
        xy=(hx - 0.08, hy - 0.01),
        xytext=(c2_x + 0.22, c2_y + 0.05),
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color="#111111", lw=1.15, shrinkA=0, shrinkB=0),
        zorder=6,
    )

    # Center white hole: CCW unwinding spiral arrow + sanitized Chinese summary label (generous separation!)
    arrow_t = np.linspace(np.deg2rad(55.0), np.deg2rad(302.0), 160)
    arrow_r = 0.25 + 0.075 * (arrow_t - arrow_t[0])
    acx, acy = -0.08, 0.42
    ax.plot(acx + arrow_r * np.cos(arrow_t), acy + arrow_r * np.sin(arrow_t), color="#111111", linewidth=2.0, solid_capstyle="round", zorder=5)
    # Arrowhead tangent along end of CCW curve
    t_end = arrow_t[-1]
    r_end = arrow_r[-1]
    t_prev = arrow_t[-5]
    r_prev = arrow_r[-5]
    ax.annotate(
        "",
        xy=(acx + r_end * np.cos(t_end), acy + r_end * np.sin(t_end)),
        xytext=(acx + r_prev * np.cos(t_prev), acy + r_prev * np.sin(t_prev)),
        arrowprops=dict(arrowstyle="-|>,head_length=0.50,head_width=0.28", color="#111111", lw=1.8, shrinkA=0, shrinkB=0),
        zorder=6,
    )

    ax.text(
        0.04,
        -1.08,
        "1,536 个\n环形核心\n单元",
        ha="center",
        va="center",
        fontsize=11.0,
        linespacing=1.30,
        color="#111111",
        zorder=6,
    )

    # Right-side bracket & control indicator on Turn 4 cap (theta = 8*pi)
    x_cap_start = r0 + n_turns * pitch
    x_c10_end = x_cap_start + 10.0 * dr
    x_ctrl_mid = x_cap_start + 10.5 * dr
    bracket_h = 0.115
    ax.add_patch(
        patches.Rectangle(
            (x_cap_start + 0.015, 0.0),
            (x_c10_end - x_cap_start) - 0.03,
            bracket_h,
            facecolor="#FFFFFF",
            edgecolor="#111111",
            linewidth=0.85,
            zorder=5,
        )
    )
    x_br_mid = 0.5 * (x_cap_start + x_c10_end)
    ax.plot([x_br_mid, x_br_mid - 0.18], [bracket_h, 1.98], color="#111111", linewidth=0.95, zorder=5)
    ax.text(
        x_br_mid - 0.24,
        2.56,
        "修饰因子\nC1–C10",
        ha="center",
        va="center",
        fontsize=11.0,
        linespacing=1.28,
        color="#111111",
        zorder=6,
    )

    # Outermost control track indicator (arrow + vertical rotated text)
    ax.annotate(
        "",
        xy=(x_ctrl_mid, 0.02),
        xytext=(x_ctrl_mid, 1.05),
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color="#111111", lw=0.95, shrinkA=0, shrinkB=0),
        zorder=6,
    )
    ax.text(
        x_ctrl_mid + 0.02,
        1.14,
        "无修饰因子对照",
        ha="center",
        va="bottom",
        rotation=90,
        fontsize=10.8,
        color="#111111",
        zorder=6,
    )

    # Panel label 'c' (top-left)
    ax.text(
        -5.40,
        5.42,
        "c",
        ha="left",
        va="center",
        fontsize=18.5,
        fontweight="bold",
        color="#000000",
        zorder=8,
    )

    # Top-right horizontal colorbar (matching reference size & position)
    cb_x0 = (3.32 - xlim[0]) / (xlim[1] - xlim[0])
    cb_w = (6.22 - 3.32) / (xlim[1] - xlim[0])
    cb_y0 = (4.35 - ylim[0]) / (ylim[1] - ylim[0])
    cb_h = (4.82 - 4.35) / (ylim[1] - ylim[0])
    cax = fig.add_axes([cb_x0, cb_y0, cb_w, cb_h])
    cb = ColorbarBase(cax, cmap=cmap, norm=norm, orientation="horizontal")
    cb.outline.set_edgecolor("#111111")
    cb.outline.set_linewidth(0.85)
    cb.set_ticks([0, 50, 100])
    cb.set_ticklabels(["0", "50", "100"])
    cax.tick_params(axis="x", length=4.5, width=0.85, color="#111111", labelsize=10.5, pad=4)
    cax.set_title("目标响应\n置换率 (%)", fontsize=11.5, linespacing=1.22, pad=8, color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
