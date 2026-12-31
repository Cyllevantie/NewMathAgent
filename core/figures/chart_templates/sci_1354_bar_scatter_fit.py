import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, Polygon, RegularPolygon
import numpy as np
from scipy.interpolate import make_interp_spline
from scipy.stats import gaussian_kde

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


def _resolve_colors():
    """Return default reference palette, switching when NMA theme env vars are active."""
    use_recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_recolor:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal = pal + pal
        colors = {
            "ctrl": pal[0],
            "f01": pal[1],
            "f08": pal[2],
            "f11": pal[3],
            "f11_light": pal[3],
            "cell_low": pal[4],
            "cell_low_edge": pal[5],
            "cell_mid": pal[6],
            "cell_mid_edge": pal[7],
            "cell_high": pal[0],
            "cell_high_edge": pal[2],
            "core": pal[1],
            "vec_a": pal[1],
            "vec_b": pal[7],
            "vec_coil": pal[2],
            "vec_sub1": pal[0],
            "vec_sub2": pal[3],
            "rank_pt": "#222222",
            "bar_bg": to_rgba(pal[4], 0.14),
        }
    else:
        colors = {
            "ctrl": "#2E468F",
            "f01": "#E4322B",
            "f08": "#177B42",
            "f11": "#6B2679",
            "f11_light": "#BD5BB9",
            "cell_low": "#FBE61B",
            "cell_low_edge": "#F9D63D",
            "cell_mid": "#90C83A",
            "cell_mid_edge": "#C99F38",
            "cell_high": "#0E6B4F",
            "cell_high_edge": "#8E9C2F",
            "core": "#1B74CE",
            "vec_a": "#E02323",
            "vec_b": "#151515",
            "vec_coil": "#1F8E4B",
            "vec_sub1": "#2974D4",
            "vec_sub2": "#D84BA8",
            "rank_pt": "#0B0B0B",
            "bar_bg": "#FFFFFF",
        }

    if cmap_env:
        flow_cmap = plt.get_cmap(cmap_env)
    elif use_recolor:
        flow_cmap = LinearSegmentedColormap.from_list(
            "recolor_flow", [pal[0], pal[2], pal[4], pal[1], pal[3]]
        )
    else:
        flow_cmap = LinearSegmentedColormap.from_list(
            "flow_pseudocolor",
            [
                (0.00, "#3154A6"),
                (0.24, "#2892C7"),
                (0.46, "#37B875"),
                (0.68, "#C9DF38"),
                (0.84, "#F59E22"),
                (1.00, "#D92626"),
            ],
        )
    return colors, flow_cmap


def _smooth_star_polygon(cx, cy, r_outer, r_inner, n_lobes, angle_deg, rng):
    """Build a smooth irregular stellate polygon mimicking organic unit silhouettes."""
    angles = np.linspace(0, 2 * np.pi, 2 * n_lobes, endpoint=False)
    radii = np.empty_like(angles)
    for i in range(2 * n_lobes):
        if i % 2 == 0:
            radii[i] = r_outer * rng.uniform(0.78, 1.18)
        else:
            radii[i] = r_inner * rng.uniform(0.82, 1.12)
    angles += np.deg2rad(angle_deg)
    angles += rng.uniform(-0.08, 0.08, size=angles.shape)

    # Periodic cubic spline interpolation
    ext_a = np.concatenate([angles[-3:] - 2 * np.pi, angles, angles[:3] + 2 * np.pi])
    ext_r = np.concatenate([radii[-3:], radii, radii[:3]])
    t_dense = np.linspace(angles[0], angles[0] + 2 * np.pi, 180)
    spl = make_interp_spline(ext_a, ext_r, k=3)
    r_dense = np.clip(spl(t_dense), r_inner * 0.65, r_outer * 1.28)
    x = cx + r_dense * np.cos(t_dense)
    y = cy + r_dense * np.sin(t_dense)
    return np.column_stack([x, y])


def _draw_unit(
    ax,
    cx,
    cy,
    scale,
    angle_deg,
    fill_color,
    edge_color,
    core_color,
    rng,
    halo_alpha=0.22,
    core_tint=None,
    edge_lw=0.8,
):
    pts = _smooth_star_polygon(
        cx, cy, r_outer=0.046 * scale, r_inner=0.022 * scale,
        n_lobes=int(rng.integers(6, 9)), angle_deg=angle_deg, rng=rng,
    )
    # Soft outer halo
    halo_pts = np.column_stack([
        cx + (pts[:, 0] - cx) * 1.10,
        cy + (pts[:, 1] - cy) * 1.10,
    ])
    ax.add_patch(Polygon(halo_pts, closed=True, facecolor=edge_color, edgecolor="none", alpha=halo_alpha, zorder=2))
    ax.add_patch(Polygon(pts, closed=True, facecolor=fill_color, edgecolor=edge_color, linewidth=edge_lw, zorder=3))
    # Subtle core glow ring
    core_w = 0.021 * scale
    core_h = 0.015 * scale
    core_ang = float(rng.uniform(-25, 25))
    ax.add_patch(Ellipse(
        (cx, cy), width=core_w * 1.35, height=core_h * 1.35, angle=core_ang,
        facecolor=core_tint if core_tint else "#E8E278", edgecolor="none", alpha=0.45, zorder=4,
    ))
    ax.add_patch(Ellipse(
        (cx, cy), width=core_w, height=core_h, angle=core_ang,
        facecolor=core_color, edgecolor="none", zorder=5,
    ))
    # Small inner highlight dot
    ax.add_patch(Ellipse(
        (cx - 0.002 * scale, cy + 0.0015 * scale),
        width=core_w * 0.42, height=core_h * 0.40, angle=core_ang,
        facecolor="#FFFFFF", edgecolor="none", alpha=0.28, zorder=6,
    ))


def _draw_library_particle(ax, cx, cy, r, colors, variant=0, n_spikes=12):
    """Draw a vector particle with mushroom spikes, segmented inner ring, and coiled strand."""
    spike_col = colors["vec_a"]
    for i in range(n_spikes):
        ang = 2 * np.pi * i / n_spikes + 0.15 * variant
        x0, y0 = cx + r * np.cos(ang), cy + r * np.sin(ang)
        x1, y1 = cx + (r * 1.24) * np.cos(ang), cy + (r * 1.24) * np.sin(ang)
        ax.plot([x0, x1], [y0, y1], color=spike_col, lw=1.05 if r > 0.028 else 0.75, zorder=3)
        ax.add_patch(Ellipse(
            (x1, y1), width=r * 0.28, height=r * 0.18,
            angle=np.rad2deg(ang) + 90,
            facecolor=spike_col, edgecolor="none", zorder=4,
        ))
    # Main envelope
    ax.add_patch(Circle((cx, cy), radius=r, facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=1.3 if r > 0.028 else 0.9, zorder=5))
    # Segmented colorful inner ring
    seg_colors = [colors["vec_sub1"], colors["vec_sub2"], colors["vec_coil"], colors["vec_a"]]
    for s in range(6):
        a0 = s * (np.pi / 3) + 0.1 + 0.3 * variant
        a1 = a0 + 0.72
        tt = np.linspace(a0, a1, 16)
        rr = r * 0.76
        ax.plot(
            cx + rr * np.cos(tt), cy + rr * np.sin(tt),
            color=seg_colors[(s + variant) % len(seg_colors)],
            lw=1.3 if r > 0.028 else 0.9, zorder=6,
        )
    # Coiled inner double strand
    coil_col = [colors["vec_a"], colors["vec_sub1"], colors["vec_coil"]][variant % 3]
    u = np.linspace(-0.46, 0.46, 60)
    wave_y = u * r * 1.1
    wave_x1 = np.sin(u * 16.0 + variant) * r * 0.13
    wave_x2 = -wave_x1
    ax.plot(cx + wave_x1, cy + wave_y, color=coil_col, lw=1.05 if r > 0.028 else 0.75, zorder=7)
    ax.plot(cx + wave_x2, cy + wave_y, color=colors["vec_sub1"] if variant == 0 else coil_col, lw=0.9 if r > 0.028 else 0.65, alpha=0.85, zorder=7)


def _draw_tracer_particle(ax, cx, cy, r, colors, variant=0, n_spikes=14):
    """Draw a dark-rimmed hexagonal-core tracer particle with green coiled signal."""
    env_col = colors["vec_b"]
    for i in range(n_spikes):
        ang = 2 * np.pi * i / n_spikes + 0.2 * variant
        x0, y0 = cx + r * np.cos(ang), cy + r * np.sin(ang)
        x1, y1 = cx + (r * 1.24) * np.cos(ang), cy + (r * 1.24) * np.sin(ang)
        ax.plot([x0, x1], [y0, y1], color=env_col, lw=1.15 if r > 0.028 else 0.8, zorder=3)
        ax.add_patch(Ellipse(
            (x1, y1), width=r * 0.27, height=r * 0.16,
            angle=np.rad2deg(ang) + 90,
            facecolor=env_col, edgecolor="none", zorder=4,
        ))
    ax.add_patch(Circle((cx, cy), radius=r, facecolor="#FFFFFF", edgecolor=env_col, lw=1.5 if r > 0.028 else 1.0, zorder=5))
    # Hexagonal inner capsid
    ax.add_patch(RegularPolygon(
        (cx, cy), numVertices=6, radius=r * 0.72, orientation=0.25 * variant,
        facecolor="#F8FBF8", edgecolor=env_col, lw=1.1 if r > 0.028 else 0.8, zorder=6,
    ))
    # Green coiled strand inside
    t = np.linspace(0, 1, 90)
    ang_s = t * 3.1 * np.pi + variant * 0.8
    rad_s = r * (0.14 + 0.30 * np.sin(t * np.pi))
    ax.plot(
        cx + rad_s * np.cos(ang_s), cy + rad_s * np.sin(ang_s),
        color=colors["vec_coil"], lw=1.3 if r > 0.028 else 0.9, solid_capstyle="round", zorder=7,
    )


def _draw_flow_subplot(ax, is_high, colors, flow_cmap, rng):
    """Draw pseudocolor density scatter matching flow-style gating panels."""
    n_neg = 4200 if not is_high else 3600
    n_pos = 460 if not is_high else 1850
    n_tail = 350

    # Negative cluster centered near x = 0.88 (just below 10^2)
    xn = rng.normal(0.86, 0.19, n_neg)
    yn = rng.normal(86000, 30000, n_neg) + (xn - 0.86) * 58000
    # Positive gated cluster kept lower-left of the percentage text
    if not is_high:
        xp = rng.normal(2.02, 0.34, n_pos)
        yp = rng.normal(76000, 29000, n_pos) + (xp - 2.02) * 10000
    else:
        xp = rng.normal(2.26, 0.34, n_pos)
        yp = rng.normal(84000, 28000, n_pos) + (xp - 2.26) * 12000
    # Low scattered bridge points (kept below percentage text)
    xt = rng.uniform(0.35, 3.05 if is_high else 2.75, n_tail)
    yt = rng.normal(78000, 34000, n_tail)

    x = np.concatenate([xn, xp, xt])
    y = np.concatenate([yn, yp, yt])
    mask = (x >= 0.08) & (x <= 4.78) & (y >= 4000) & (y <= 246000)
    x, y = x[mask], y[mask]

    # Fast 2D KDE on normalized coordinates for crisp pseudocolor density
    xy_norm = np.vstack([x / 4.8, y / 250000.0])
    idx_sub = rng.choice(len(x), size=min(1200, len(x)), replace=False)
    kde = gaussian_kde(xy_norm[:, idx_sub], bw_method=0.14)
    z = kde(xy_norm)
    z = np.power(np.clip(z / np.percentile(z, 99.2), 0, 1), 0.72)

    order = np.argsort(z)
    ax.scatter(
        x[order], y[order], c=z[order], cmap=flow_cmap,
        s=1.45, edgecolors="none", alpha=0.88, rasterized=True, zorder=2,
    )

    # Trapezoidal gate polygon
    gate_x = [1.52, 1.78, 4.76, 4.76, 1.52]
    gate_y = [4500, 173000, 173000, 4500, 4500]
    ax.plot(gate_x[:4], gate_y[:4], color="#181818", lw=0.9, zorder=5)
    ax.plot([gate_x[0], gate_x[3]], [gate_y[0], gate_y[3]], color="#181818", lw=0.8, zorder=5)

    # Labels inside plot (clean white background area)
    if not is_high:
        ax.text(2.45, 206000, "基准组", fontsize=9.8, ha="center", va="center", color="#111111")
        ax.text(3.60, 134000, "8.67%", fontsize=9.8, ha="center", va="center", color="#111111")
    else:
        ax.text(2.55, 206000, "扰动组 S1", fontsize=9.8, ha="center", va="center", color="#111111")
        ax.text(3.60, 134000, "30.2%", fontsize=9.8, ha="center", va="center", color="#111111")

    ax.set_xlim(0.0, 4.82)
    ax.set_ylim(0, 260000)
    ax.set_yticks([0, 50000, 100000, 150000, 200000, 250000])
    ax.set_yticklabels(["0", "50,000", "100,000", "150,000", "200,000", "250,000"], fontsize=8.4)
    ax.set_xticks([0.22, 1.15, 2.10, 3.05, 4.00])
    if is_high:
        ax.set_xticklabels(["0", r"$10^2$", r"$10^3$", r"$10^4$", r"$10^5$"], fontsize=8.4)
    else:
        ax.set_xticklabels([])

    # Subtle log-spaced minor ticks between decades
    minor_xs = []
    for base in [1.15, 2.10, 3.05]:
        for m in [2, 3, 4, 5, 6, 7, 8, 9]:
            minor_xs.append(base + 0.95 * np.log10(m))
    ax.set_xticks(minor_xs, minor=True)
    ax.tick_params(axis="x", which="major", length=3.5, width=0.8, direction="out")
    ax.tick_params(axis="x", which="minor", length=2.0, width=0.6, direction="out")
    ax.tick_params(axis="y", which="major", length=3.5, width=0.8, direction="out", pad=2.5)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_linewidth(0.85)
        ax.spines[sp].set_color("#111111")


def _draw_schematic_b(ax, colors):
    """Draw the screening workflow schematic in panel b using full panel width."""
    sx = 2.60  # matches (0.712 * 10.45) / (0.282 * 10.0) ≈ 2.638
    ax.set_xlim(0.0, sx)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    rng = np.random.default_rng(42)

    # Top row section titles
    ax.text(0.115 * sx, 0.945, "候选扰动库", fontsize=10.4, ha="center", va="center", color="#111111")
    ax.text(0.495 * sx, 0.945, "示踪激励源", fontsize=10.4, ha="center", va="center", color="#111111")
    ax.text(0.825 * sx, 0.945, "加载后 17 h", fontsize=10.4, ha="center", va="center", color="#111111")

    # Left: Library particles (1 large + 2 small)
    _draw_library_particle(ax, 0.085 * sx, 0.785, 0.052, colors, variant=1, n_spikes=11)
    _draw_library_particle(ax, 0.145 * sx, 0.768, 0.047, colors, variant=2, n_spikes=11)
    _draw_library_particle(ax, 0.115 * sx, 0.605, 0.095, colors, variant=0, n_spikes=13)

    # Left: Host unit cluster (5 yellow irregular stars)
    left_units = [
        (0.055 * sx, 0.365, 2.25, 12),
        (0.155 * sx, 0.355, 2.35, 35),
        (0.105 * sx, 0.235, 2.45, -18),
        (0.056 * sx, 0.140, 2.20, 50),
        (0.168 * sx, 0.160, 2.25, -42),
    ]
    for ux, uy, sc, ang in left_units:
        _draw_unit(ax, ux, uy, sc, ang, colors["cell_low"], colors["cell_low_edge"], colors["core"], rng, edge_lw=0.45)
    ax.text(0.115 * sx, 0.030, "测试单元群", fontsize=10.0, ha="center", va="center", color="#111111")

    # Arrow 1: selection
    ax.add_patch(FancyArrowPatch(
        (0.242 * sx, 0.265), (0.378 * sx, 0.265),
        arrowstyle="-|>,head_length=5.5,head_width=3.0",
        lw=1.2, color="#151515", zorder=4,
    ))
    ax.text(0.310 * sx, 0.318, "+筛选条件", fontsize=9.6, ha="center", va="center", color="#111111")
    ax.text(0.310 * sx, 0.212, "7 天", fontsize=9.6, ha="center", va="center", color="#111111")

    # Center: Tracer particles (1 large + 2 small)
    _draw_tracer_particle(ax, 0.466 * sx, 0.785, 0.052, colors, variant=1, n_spikes=12)
    _draw_tracer_particle(ax, 0.526 * sx, 0.768, 0.047, colors, variant=2, n_spikes=12)
    _draw_tracer_particle(ax, 0.495 * sx, 0.605, 0.095, colors, variant=0, n_spikes=14)

    # Center: Selected unit cluster (5 yellow stars)
    mid_units = [
        (0.440 * sx, 0.382, 1.90, 20),
        (0.522 * sx, 0.372, 2.05, -28),
        (0.482 * sx, 0.262, 1.98, 40),
        (0.442 * sx, 0.145, 2.00, -12),
        (0.530 * sx, 0.155, 1.94, 55),
    ]
    for ux, uy, sc, ang in mid_units:
        _draw_unit(ax, ux, uy, sc, ang, colors["cell_low"], colors["cell_low_edge"], colors["core"], rng, edge_lw=0.45)

    # Split arrows: upward (control) & right (sorting)
    ax.add_patch(FancyArrowPatch(
        (0.645 * sx, 0.325), (0.645 * sx, 0.560),
        arrowstyle="-|>,head_length=5.5,head_width=3.0",
        lw=1.2, color="#151515", zorder=4,
    ))
    ax.text(0.645 * sx, 0.590, "未分选\n(基准对照)", fontsize=9.4, ha="center", va="bottom", color="#111111", linespacing=1.24)

    ax.add_patch(FancyArrowPatch(
        (0.595 * sx, 0.265), (0.728 * sx, 0.265),
        arrowstyle="-|>,head_length=5.5,head_width=3.0",
        lw=1.2, color="#151515", zorder=4,
    ))
    ax.text(0.662 * sx, 0.212, "阈值分选", fontsize=9.6, ha="center", va="center", color="#111111")

    # Right outcome 1: Low response (yellow)
    low_units = [
        (0.772 * sx, 0.725, 1.65, 14),
        (0.832 * sx, 0.755, 1.65, -30),
        (0.866 * sx, 0.655, 1.70, 42),
    ]
    for ux, uy, sc, ang in low_units:
        _draw_unit(ax, ux, uy, sc, ang, colors["cell_low"], colors["cell_low_edge"], colors["core"], rng, edge_lw=0.45)
    ax.text(0.918 * sx, 0.715, "信号 (−)", fontsize=9.9, ha="left", va="center", color="#111111")

    # Right outcome 2: Weak/mid response (yellow-green)
    mid_out = [
        (0.774 * sx, 0.482, 1.65, -18),
        (0.828 * sx, 0.415, 1.65, 26),
        (0.876 * sx, 0.452, 1.65, 52),
    ]
    for ux, uy, sc, ang in mid_out:
        _draw_unit(
            ax, ux, uy, sc, ang, colors["cell_mid"], colors["cell_mid_edge"],
            colors["core"], rng, core_tint="#A6D95E", edge_lw=0.85, halo_alpha=0.18,
        )
    ax.text(0.918 * sx, 0.452, "弱响应", fontsize=9.9, ha="left", va="center", color="#111111")

    # Right outcome 3: High response (deep teal-green, collected)
    high_out = [
        (0.806 * sx, 0.256, 1.70, 10),
        (0.768 * sx, 0.145, 1.70, -22),
        (0.856 * sx, 0.148, 1.70, 34),
    ]
    for ux, uy, sc, ang in high_out:
        _draw_unit(
            ax, ux, uy, sc, ang, colors["cell_high"], colors["cell_high_edge"],
            "#0D5C8A" if colors["core"] == "#1B74CE" else colors["core"],
            rng, core_tint="#1FA16A", edge_lw=1.0, halo_alpha=0.22,
        )
    ax.text(0.918 * sx, 0.192, "强响应\n(采集组)", fontsize=9.9, ha="left", va="center", color="#111111", linespacing=1.24)


def _draw_rank_panel(ax, colors):
    """Draw panel c: Rank vs log2[Average fold change]."""
    rng = np.random.default_rng(123)
    ranks_base = np.arange(1, 311)
    # Smooth rising S-curve from ~0.58 to ~1.28 matching reference
    t = (ranks_base - 1) / 309.0
    x_base = (
        0.60
        + 0.42 * np.power(t, 0.72)
        + 0.28 * np.power(t, 2.2)
        + rng.normal(0, 0.008, size=len(ranks_base))
    )
    x_base = np.sort(np.clip(x_base, 0.58, 1.32))

    # Top 10 highlighted hits extending right
    top_x = np.array([1.27, 1.30, 1.33, 1.35, 1.37, 1.39, 1.42, 1.47, 1.54, 1.62, 1.86])
    top_r = np.array([310, 312, 313, 314, 315, 316, 317, 318, 319, 320, 321])
    # Wait: keep 10 exact labeled hits matching the reference
    hit_x = np.array([1.26, 1.29, 1.34, 1.36, 1.39, 1.42, 1.46, 1.53, 1.62, 1.86])
    hit_r = np.array([311, 313, 314, 315, 316, 317, 318, 319, 320, 321])

    ax.scatter(x_base, ranks_base, s=11, color=colors["rank_pt"], linewidths=0, zorder=3)
    ax.scatter(hit_x, hit_r, s=20, color=colors["rank_pt"], linewidths=0, zorder=4)

    # Colored emphasis on the 3 key factors
    ax.scatter([hit_x[2]], [hit_r[2]], s=24, color=colors["rank_pt"], linewidths=0, zorder=5)
    ax.scatter([hit_x[7]], [hit_r[7]], s=24, color=colors["rank_pt"], linewidths=0, zorder=5)
    ax.scatter([hit_x[9]], [hit_r[9]], s=24, color=colors["rank_pt"], linewidths=0, zorder=5)

    # Annotations: (hit_index, label, text_xy, ha, va, color)
    annots = [
        (0, "M-07", (0.94, 314), "right", "center", "#111111"),
        (1, "M-13", (0.96, 286), "right", "center", "#111111"),
        (2, "F-01", (1.28, 240), "right", "center", colors["f01"]),
        (3, "M-22", (1.33, 200), "right", "center", "#111111"),
        (4, "M-12", (1.37, 162), "center", "top", "#111111"),
        (5, "M-29", (1.47, 205), "center", "top", "#111111"),
        (6, "M-17", (1.58, 178), "center", "top", "#111111"),
        (7, "F-08", (1.70, 232), "center", "center", colors["f08"]),
        (8, "M-05", (1.74, 272), "center", "center", "#111111"),
        (9, "F-11", (1.84, 150), "center", "center", colors["f11_light"]),
    ]
    for idx, label, (tx, ty), ha, va, col in annots:
        hx, hy = hit_x[idx], hit_r[idx]
        if idx in (0, 1):
            ax.plot([hx - 0.015, tx + 0.02], [hy, ty], color="#222222", lw=0.72, zorder=2)
        elif idx == 9:
            ax.plot([hx, tx], [hy - 5, ty + 14], color="#222222", lw=0.72, zorder=2)
        elif idx in (2, 3, 4):
            y_end = ty + (10 if va == "center" else 4)
            x_end = tx + (0.01 if ha == "right" else 0.0)
            ax.plot([hx - 0.006, x_end], [hy - 4, y_end], color="#222222", lw=0.72, zorder=2)
        else:
            y_end = ty + (10 if va == "center" else 4)
            ax.plot([hx + 0.004, tx], [hy - 4, y_end], color="#222222", lw=0.72, zorder=2)
        ax.text(tx, ty, label, fontsize=8.8, style="italic", color=col, ha=ha, va=va, zorder=6)

    ax.set_xlim(0.52, 1.94)
    ax.set_ylim(-12, 336)
    ax.set_xticks([1.0, 1.5])
    ax.set_xticklabels(["1.0", "1.5"], fontsize=8.8)
    ax.set_yticks([0, 100, 200, 300])
    ax.set_yticklabels(["0", "100", "200", "300"], fontsize=8.8)
    ax.set_xlabel(r"$\log_2$ [平均变化倍数]", fontsize=9.8, labelpad=4)
    ax.set_ylabel("排序位次", fontsize=9.8, labelpad=3)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_linewidth(0.88)
        ax.spines[sp].set_color("#111111")
    ax.tick_params(length=3.5, width=0.85)


def _draw_log_bar_panel(ax, ctrl_vals, treat_vals, treat_label, treat_color, ctrl_color, p_text, bracket_y, bar_bg):
    """Draw panels d, e, f: log-scale 2-bar plot with jittered points, error bars, and P bracket."""
    x = np.array([0, 1])
    means = [float(np.mean(ctrl_vals)), float(np.mean(treat_vals))]
    sds = [float(np.std(ctrl_vals, ddof=1)), float(np.std(treat_vals, ddof=1))]
    cols = [ctrl_color, treat_color]

    for i in range(2):
        ax.bar(
            x[i], means[i], width=0.58,
            facecolor=bar_bg, edgecolor=cols[i], linewidth=1.1, zorder=2,
        )
        # Error bar
        low_y = max(means[i] - sds[i], 1.1e4)
        high_y = means[i] + sds[i]
        ax.plot([x[i], x[i]], [low_y, high_y], color=cols[i], lw=0.95, zorder=4)
        ax.plot([x[i] - 0.14, x[i] + 0.14], [low_y, low_y], color=cols[i], lw=0.95, zorder=4)
        ax.plot([x[i] - 0.14, x[i] + 0.14], [high_y, high_y], color=cols[i], lw=0.95, zorder=4)

    # Individual replicate dots
    jitter = np.array([-0.10, 0.0, 0.10])
    ax.scatter(x[0] + jitter, ctrl_vals, s=16, color=ctrl_color, marker="o", zorder=5, linewidths=0.3, edgecolors=ctrl_color)
    ax.scatter(x[1] + jitter, treat_vals, s=16, color=treat_color, marker="s", zorder=5, linewidths=0.3, edgecolors=treat_color)

    # Significance bracket
    ax.plot([0, 1], [bracket_y, bracket_y], color="#111111", lw=1.05, zorder=6)
    ax.text(0.5, bracket_y * 1.24, p_text, fontsize=8.8, ha="center", va="bottom", color="#111111")

    ax.set_yscale("log")
    ax.set_ylim(1e4, 1e8)
    ax.set_xlim(-0.55, 1.55)
    ax.set_yticks([1e4, 1e5, 1e6, 1e7, 1e8])
    ax.set_yticklabels([r"$10^4$", r"$10^5$", r"$10^6$", r"$10^7$", r"$10^8$"], fontsize=8.6)
    ax.yaxis.set_minor_locator(plt.NullLocator())
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["基准项", treat_label], fontsize=8.9, rotation=40, ha="right", rotation_mode="anchor")
    ax.text(-0.62, -0.075, "方案:", fontsize=8.9, ha="right", va="top", transform=ax.get_xaxis_transform(), color="#111111")
    ax.set_ylabel(r"输出通量 (单位$\cdot\mathrm{mL}^{-1}$)", fontsize=9.2, labelpad=2)

    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_linewidth(0.88)
        ax.spines[sp].set_color("#111111")
    ax.tick_params(axis="y", length=3.5, width=0.85)
    ax.tick_params(axis="x", length=3.5, width=0.85, pad=2)


def _draw_dose_panel(ax, data_cols, col_color, ctrl_color, dose_label, p_items, bar_bg):
    """Draw panels g, h, i: 5-condition dose-response bar plot with shape-coded points."""
    x = np.arange(5)
    markers = ["o", "s", "^", "v", "D"]
    pt_colors = ["#111111", ctrl_color, col_color, col_color, col_color]
    edge_cols = ["#111111", ctrl_color, col_color, col_color, col_color]

    for i in range(5):
        vals = np.asarray(data_cols[i], dtype=float)
        mean = float(np.mean(vals))
        sd = float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0
        if i >= 1:
            ax.bar(
                x[i], mean, width=0.62,
                facecolor=bar_bg, edgecolor=edge_cols[i], linewidth=1.1, zorder=2,
            )
            ax.plot([x[i], x[i]], [mean - sd, mean + sd], color=edge_cols[i], lw=0.95, zorder=4)
            ax.plot([x[i] - 0.16, x[i] + 0.16], [mean - sd, mean - sd], color=edge_cols[i], lw=0.95, zorder=4)
            ax.plot([x[i] - 0.16, x[i] + 0.16], [mean + sd, mean + sd], color=edge_cols[i], lw=0.95, zorder=4)

        offsets = np.array([-0.14, 0.0, 0.14])
        ax.scatter(
            x[i] + offsets, vals,
            s=19 if markers[i] != "D" else 17,
            color=pt_colors[i], marker=markers[i],
            clip_on=False, zorder=5, linewidths=0.35, edgecolors=pt_colors[i],
        )

    # Stacked significance brackets
    for x1, y_b, tx, p_txt in p_items:
        ax.plot([1, x1], [y_b, y_b], color="#111111", lw=1.0, zorder=6)
        ax.text(tx, y_b + 1.5, p_txt, fontsize=8.4, ha="center", va="bottom", color="#111111")

    ax.set_xlim(-0.55, 4.55)
    ax.set_ylim(0, 106)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_yticklabels(["0", "20", "40", "60", "80", "100"], fontsize=8.8)
    ax.set_xticks(x)
    ax.set_xticklabels(["0", "0", "0.5", "1", "2"], fontsize=8.8)
    ax.tick_params(axis="x", length=0, pad=5.5)
    ax.tick_params(axis="y", length=3.5, width=0.85)

    # Two-row left header and excitation status row
    ax.text(-0.62, -0.095, dose_label, fontsize=8.7, ha="right", va="center",
            transform=ax.get_xaxis_transform(), color="#111111")
    ax.text(-0.62, -0.215, "激励源", fontsize=8.7, ha="right", va="center",
            transform=ax.get_xaxis_transform(), color="#111111")
    signs = [r"$-$", "+", "+", "+", "+"]
    for i, sgn in enumerate(signs):
        ax.text(i, -0.215, sgn, fontsize=9.2, ha="center", va="center",
                transform=ax.get_xaxis_transform(), color="#111111")

    ax.set_ylabel("高响应占比 (%)", fontsize=9.5, labelpad=3)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_linewidth(0.88)
        ax.spines[sp].set_color("#111111")


def build_figure():
    colors, flow_cmap = _resolve_colors()
    fig = plt.figure(figsize=(10.45, 10.0), facecolor="#FFFFFF")

    # ── Panel a: Two stacked flow-style density scatter plots ──
    ax_a1 = fig.add_axes([0.112, 0.852, 0.132, 0.114])
    ax_a2 = fig.add_axes([0.112, 0.715, 0.132, 0.114])
    rng_a = np.random.default_rng(7)
    _draw_flow_subplot(ax_a1, is_high=False, colors=colors, flow_cmap=flow_cmap, rng=rng_a)
    _draw_flow_subplot(ax_a2, is_high=True, colors=colors, flow_cmap=flow_cmap, rng=rng_a)

    fig.text(0.025, 0.840, "侧向特征强度", fontsize=10.0, rotation=90, ha="center", va="center", color="#111111")
    fig.text(0.178, 0.677, "响应信号", fontsize=10.0, ha="center", va="center", color="#111111")
    # Small horizontal arrow extending past bottom axis of panel a
    arr_a = FancyArrowPatch(
        (0.242, 0.715), (0.262, 0.715),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=4.5,head_width=2.6",
        lw=0.95, color="#111111", zorder=10,
    )
    fig.patches.append(arr_a)

    # ── Panel b: Screening workflow schematic ──
    ax_b = fig.add_axes([0.272, 0.688, 0.715, 0.282])
    _draw_schematic_b(ax_b, colors)

    # ── Panel c: Rank curve ──
    ax_c = fig.add_axes([0.072, 0.398, 0.312, 0.218])
    _draw_rank_panel(ax_c, colors)

    # ── Panels d, e, f: Log-scale bar charts ──
    ax_d = fig.add_axes([0.506, 0.398, 0.088, 0.218])
    _draw_log_bar_panel(
        ax_d,
        ctrl_vals=[1.75e6, 2.55e6, 3.85e6],
        treat_vals=[6.80e6, 8.20e6, 9.75e6],
        treat_label="F-01",
        treat_color=colors["f01"],
        ctrl_color=colors["ctrl"],
        p_text=r"$P$ = 0.0008",
        bracket_y=1.70e7,
        bar_bg=colors["bar_bg"],
    )

    ax_e = fig.add_axes([0.700, 0.398, 0.088, 0.218])
    _draw_log_bar_panel(
        ax_e,
        ctrl_vals=[2.05e6, 2.95e6, 4.15e6],
        treat_vals=[3.15e6, 4.45e6, 6.55e6],
        treat_label="F-08",
        treat_color=colors["f08"],
        ctrl_color=colors["ctrl"],
        p_text=r"$P$ = 0.1252",
        bracket_y=1.22e7,
        bar_bg=colors["bar_bg"],
    )

    ax_f = fig.add_axes([0.894, 0.398, 0.088, 0.218])
    _draw_log_bar_panel(
        ax_f,
        ctrl_vals=[1.95e6, 2.65e6, 3.65e6],
        treat_vals=[5.20e6, 6.70e6, 8.55e6],
        treat_label="F-11",
        treat_color=colors["f11"],
        ctrl_color=colors["ctrl"],
        p_text=r"$P$ = 0.0032",
        bracket_y=1.70e7,
        bar_bg=colors["bar_bg"],
    )

    # ── Panels g, h, i: Dose-response bar charts ──
    ax_g = fig.add_axes([0.112, 0.068, 0.208, 0.208])
    _draw_dose_panel(
        ax_g,
        data_cols=[
            [0.0, 0.0, 0.0],
            [74.0, 74.8, 75.5],
            [69.0, 70.5, 72.0],
            [57.2, 58.6, 60.0],
            [41.0, 42.1, 43.2],
        ],
        col_color=colors["f01"],
        ctrl_color=colors["ctrl"],
        dose_label=r"F-01 ($\mu\mathrm{g}$)",
        p_items=[
            (2, 80.5, 1.50, r"$P$ = 0.0069"),
            (3, 89.5, 2.00, r"$P$ = 0.0002"),
            (4, 98.5, 2.50, r"$P$ < 0.0001"),
        ],
        bar_bg=colors["bar_bg"],
    )

    ax_h = fig.add_axes([0.445, 0.068, 0.208, 0.208])
    _draw_dose_panel(
        ax_h,
        data_cols=[
            [0.0, 0.0, 0.0],
            [62.0, 68.0, 74.0],
            [60.5, 67.0, 73.5],
            [61.0, 64.5, 68.5],
            [50.8, 55.2, 60.5],
        ],
        col_color=colors["f08"],
        ctrl_color=colors["ctrl"],
        dose_label=r"F-08 ($\mu\mathrm{g}$)",
        p_items=[
            (2, 80.5, 1.50, r"$P$ = 0.9027"),
            (3, 89.5, 2.00, r"$P$ = 0.4573"),
            (4, 98.5, 2.50, r"$P$ = 0.0493"),
        ],
        bar_bg=colors["bar_bg"],
    )

    ax_i = fig.add_axes([0.778, 0.068, 0.208, 0.208])
    _draw_dose_panel(
        ax_i,
        data_cols=[
            [0.0, 0.0, 0.0],
            [60.0, 65.5, 71.0],
            [59.5, 63.5, 67.5],
            [55.2, 59.0, 63.0],
            [48.0, 50.5, 53.0],
        ],
        col_color=colors["f11"],
        ctrl_color=colors["ctrl"],
        dose_label=r"F-11 ($\mu\mathrm{g}$)",
        p_items=[
            (2, 76.5, 1.50, r"$P$ = 0.5637"),
            (3, 85.5, 2.00, r"$P$ = 0.1416"),
            (4, 94.5, 2.50, r"$P$ = 0.0118"),
        ],
        bar_bg=colors["bar_bg"],
    )

    # Panel labels (Nature bold lowercase)
    panel_labels = [
        ("a", 0.012, 0.978),
        ("b", 0.268, 0.978),
        ("c", 0.012, 0.638),
        ("d", 0.440, 0.638),
        ("e", 0.636, 0.638),
        ("f", 0.830, 0.638),
        ("g", 0.012, 0.296),
        ("h", 0.362, 0.296),
        ("i", 0.706, 0.296),
    ]
    for txt, lx, ly in panel_labels:
        fig.text(lx, ly, txt, fontsize=14.2, fontweight="bold", ha="left", va="center", color="#000000")

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
