import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.transforms as mtransforms
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Circle, Polygon, Rectangle
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    use_pal = bool(pal_env or cust_env)
    use_cmap = bool(cmap_env)

    default_colors = {
        "hbn_top": "#76AED9",
        "hbn_mid": "#629CC8",
        "hbn_bot": "#528CB8",
        "hbn_side_l": "#3D7099",
        "hbn_side_r": "#2D597D",
        "gate_top": "#6D7680",
        "gate_bot": "#505760",
        "gate_side_l": "#3B4148",
        "gate_side_r": "#2B3036",
        "sample_top": "#9E4244",
        "sample_side_l": "#782E30",
        "sample_side_r": "#5B2123",
        "blue_curve": "#2166A6",
        "red_curve": "#9E1B1F",
        "lat_top": "#4A7FB5",
        "lat_bot": "#B58D46",
    }

    if use_pal:
        p = get_palette("auto")
        while len(p) < 8:
            p = list(p) + list(p)
        colors = {
            "hbn_top": p[0],
            "hbn_mid": p[1],
            "hbn_bot": p[2],
            "hbn_side_l": p[3],
            "hbn_side_r": p[4],
            "gate_top": p[5],
            "gate_bot": p[6],
            "gate_side_l": p[4],
            "gate_side_r": p[5],
            "sample_top": p[7],
            "sample_side_l": p[6],
            "sample_side_r": p[5],
            "blue_curve": p[0],
            "red_curve": p[1],
            "lat_top": p[2],
            "lat_bot": p[3],
        }
    else:
        colors = default_colors

    if use_cmap:
        cm_override = plt.get_cmap(cmap_env)
        cmap_seq = cm_override
        cmap_div = cm_override
        cmap_div_rev = cm_override.reversed()
    else:
        cmap_seq = LinearSegmentedColormap.from_list(
            "bdc_nature",
            [
                (0.00, "#FFFFFF"),
                (0.18, "#E7ECF0"),
                (0.38, "#B4BBC6"),
                (0.58, "#7D8193"),
                (0.76, "#4D4E63"),
                (0.90, "#2A2B36"),
                (1.00, "#101218"),
            ],
        )
        cmap_div = LinearSegmentedColormap.from_list(
            "dbn_nature",
            [
                (0.00, "#08306B"),
                (0.14, "#1C5A99"),
                (0.30, "#4B97C9"),
                (0.43, "#B8D9EC"),
                (0.50, "#F7F7F7"),
                (0.57, "#F6CFC0"),
                (0.70, "#DC7156"),
                (0.86, "#A6201C"),
                (1.00, "#5B0A08"),
            ],
        )
        cmap_div_rev = cmap_div.reversed()

    return colors, cmap_seq, cmap_div, cmap_div_rev


def _draw_slab(ax, cx, cy, u, v, h, c_top, c_left, c_right, z, alpha=1.0, ec="#2A2F35", lw=0.45):
    """Draw a 3D isometric slab centered at (cx, cy) on its bottom face."""
    p0 = np.array([cx - u[0] - v[0], cy - u[1] - v[1]])
    p1 = np.array([cx + u[0] - v[0], cy + u[1] - v[1]])
    p2 = np.array([cx + u[0] + v[0], cy + u[1] + v[1]])
    p3 = np.array([cx - u[0] + v[0], cy - u[1] + v[1]])
    dh = np.array([0.0, h])

    t0, t1, t2, t3 = p0 + dh, p1 + dh, p2 + dh, p3 + dh

    left_face = Polygon([p0, p1, t1, t0], closed=True, facecolor=c_left, edgecolor=ec, lw=lw, alpha=alpha, zorder=z)
    right_face = Polygon([p1, p2, t2, t1], closed=True, facecolor=c_right, edgecolor=ec, lw=lw, alpha=alpha, zorder=z)
    top_face = Polygon([t0, t1, t2, t3], closed=True, facecolor=c_top, edgecolor=ec, lw=lw, alpha=alpha, zorder=z + 0.1)
    ax.add_patch(left_face)
    ax.add_patch(right_face)
    ax.add_patch(top_face)
    return t0, t1, t2, t3


def _draw_ground(ax, x, y, scale=0.022, z=15):
    ax.plot([x, x], [y, y - scale * 0.8], color="#222222", lw=0.85, zorder=z)
    for k, w in enumerate([1.0, 0.65, 0.32]):
        yy = y - scale * (0.8 + k * 0.35)
        ax.plot([x - scale * w, x + scale * w], [yy, yy], color="#222222", lw=0.85, zorder=z)


def _draw_ac_source(ax, x, y, r=0.028, z=15):
    circ = Circle((x, y), r, facecolor="#FFFFFF", edgecolor="#222222", lw=0.85, zorder=z)
    ax.add_patch(circ)
    t = np.linspace(-0.7 * r, 0.7 * r, 40)
    s = y + 0.42 * r * np.sin(t / (0.7 * r) * np.pi)
    ax.plot(x + t, s, color="#222222", lw=0.8, zorder=z + 0.1)


def _draw_dc_battery(ax, x, y, horizontal=True, z=15):
    if horizontal:
        ax.plot([x - 0.008, x - 0.008], [y - 0.022, y + 0.022], color="#222222", lw=0.95, zorder=z)
        ax.plot([x + 0.008, x + 0.008], [y - 0.012, y + 0.012], color="#222222", lw=1.45, zorder=z)
    else:
        ax.plot([x - 0.022, x + 0.022], [y + 0.008, y + 0.008], color="#222222", lw=0.95, zorder=z)
        ax.plot([x - 0.012, x + 0.012], [y - 0.008, y - 0.008], color="#222222", lw=1.45, zorder=z)


def _draw_panel_a(fig, colors, cmap_div):
    ax = fig.add_axes([0.004, 0.505, 0.300, 0.475])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    u = np.array([0.192, -0.088])
    v = np.array([0.188, 0.082])
    cx = 0.485

    # 1. Back gate (G)
    _draw_slab(ax, cx, 0.455, u, v, 0.032, colors["gate_bot"], colors["gate_side_l"], colors["gate_side_r"], z=2)
    # 2. Bottom hBN
    _draw_slab(ax, cx, 0.502, u, v, 0.028, colors["hbn_bot"], colors["hbn_side_l"], colors["hbn_side_r"], z=4, alpha=0.95)
    # 3. Sample bilayer (MoTe2)
    _draw_slab(ax, cx, 0.556, u * 0.90, v * 0.90, 0.020, colors["sample_top"], colors["sample_side_l"], colors["sample_side_r"], z=6)
    # 4. Middle hBN
    _draw_slab(ax, cx, 0.594, u * 0.94, v * 0.94, 0.026, colors["hbn_mid"], colors["hbn_side_l"], colors["hbn_side_r"], z=8, alpha=0.93)
    # 5. Top gate (narrow G)
    _draw_slab(ax, cx + 0.02, 0.642, u * 0.58, v * 0.52, 0.020, colors["gate_top"], colors["gate_side_l"], colors["gate_side_r"], z=10)
    # 6. Top hBN
    t0, t1, t2, t3 = _draw_slab(ax, cx, 0.678, u * 0.94, v * 0.94, 0.024, colors["hbn_top"], colors["hbn_side_l"], colors["hbn_side_r"], z=12, alpha=0.92)

    # Top magnetic scan patch mapped on top hBN surface
    scan_u = u * 0.46
    scan_v = v * 0.48
    sc_c = (t0 + t1 + t2 + t3) / 4.0 + np.array([0.002, 0.012])
    s0 = sc_c - scan_u - scan_v
    s1 = sc_c + scan_u - scan_v
    s2 = sc_c + scan_u + scan_v
    s3 = sc_c - scan_u + scan_v

    yy, xx = np.mgrid[-1:1:120j, -1:1:120j]
    ring = np.exp(-((xx - 0.12) ** 2 + (yy + 0.18) ** 2) / 0.16)
    lobe1 = 1.05 * np.exp(-((xx - 0.05) ** 2 + (yy + 0.05) ** 2) / 0.045)
    lobe2 = -0.85 * np.exp(-((xx + 0.28) ** 2 + (yy - 0.18) ** 2) / 0.065)
    lobe3 = -0.60 * np.exp(-((xx - 0.35) ** 2 + (yy + 0.32) ** 2) / 0.075)
    lobe4 = 0.45 * np.exp(-((xx + 0.10) ** 2 + (yy - 0.42) ** 2) / 0.12)
    z_scan = (lobe1 + lobe2 + lobe3 + lobe4 + 0.18 * ring) * 140.0
    # Slight smooth edge fade
    edge = np.clip(1.0 - (np.maximum(np.abs(xx), np.abs(yy)) - 0.85) / 0.15, 0.0, 1.0)
    z_scan *= edge

    ax_scan = ax.imshow(
        z_scan,
        cmap=cmap_div,
        vmin=-150,
        vmax=150,
        origin="lower",
        extent=[0, 1, 0, 1],
        zorder=13.5,
        interpolation="bilinear",
    )
    # Affine transform mapping unit square [0,1]x[0,1] -> parallelogram (s0, s1, s2, s3)
    ax_mat = np.array([
        [s1[0] - s0[0], s3[0] - s0[0], s0[0]],
        [s1[1] - s0[1], s3[1] - s0[1], s0[1]],
        [0.0, 0.0, 1.0],
    ])
    tr_scan = mtransforms.Affine2D(ax_mat) + ax.transData
    ax_scan.set_transform(tr_scan)
    ax.add_patch(Polygon([s0, s1, s2, s3], closed=True, facecolor="none", edgecolor="#F0F4F8", lw=0.8, zorder=14))

    # SQUID probe tip hovering above the dipole center
    tip_pt = sc_c + np.array([0.005, 0.025])
    tip_w_top = 0.055
    tip_h = 0.21
    tip_top_y = tip_pt[1] + tip_h
    n_stripes = 9
    shades = ["#343940", "#555C65", "#9AA1AA", "#E5E8EC", "#F6F8FA", "#C4C9CF", "#828992", "#4B525B", "#2D3238"]
    for i in range(n_stripes):
        f0 = -1.0 + 2.0 * i / n_stripes
        f1 = -1.0 + 2.0 * (i + 1) / n_stripes
        poly = Polygon(
            [
                tip_pt,
                (tip_pt[0] + tip_w_top * f0, tip_top_y),
                (tip_pt[0] + tip_w_top * f1, tip_top_y),
            ],
            closed=True,
            facecolor=shades[i],
            edgecolor="none",
            zorder=16,
        )
        ax.add_patch(poly)
    # Tip ellipse rim
    th = np.linspace(0, 2 * np.pi, 60)
    ax.fill(
        tip_pt[0] + tip_w_top * np.cos(th),
        tip_top_y + 0.011 * np.sin(th),
        color="#6E747E",
        edgecolor="#2D3238",
        lw=0.45,
        zorder=16.5,
    )
    ax.plot(
        [tip_pt[0] - tip_w_top, tip_pt[0], tip_pt[0] + tip_w_top],
        [tip_top_y, tip_pt[1], tip_top_y],
        color="#23282E",
        lw=0.55,
        zorder=17,
    )

    # Layer labels on left side (Chinese concise, unobstructed high zorder)
    lbl_style = dict(
        fontsize=7.3,
        color="#1D2228",
        ha="right",
        va="center",
        zorder=25,
        bbox=dict(facecolor="#FFFFFF", edgecolor="none", alpha=0.82, pad=0.8),
    )
    ax.text(0.188, 0.728, "氮化硼", **lbl_style)
    ax.plot([0.195, 0.305], [0.728, 0.708], color="#333333", lw=0.65, zorder=24)

    ax.text(0.188, 0.656, "顶电极", **lbl_style)
    ax.plot([0.195, 0.345], [0.656, 0.646], color="#333333", lw=0.65, zorder=24)

    ax.text(0.158, 0.594, "氮化硼", **lbl_style)
    ax.plot([0.165, 0.305], [0.594, 0.590], color="#333333", lw=0.65, zorder=24)

    ax.text(0.158, 0.520, "氮化硼", **lbl_style)
    ax.plot([0.165, 0.296], [0.520, 0.514], color="#333333", lw=0.65, zorder=24)

    ax.text(0.188, 0.448, "背电极", **lbl_style)
    ax.plot([0.195, 0.312], [0.448, 0.442], color="#333333", lw=0.65, zorder=24)

    # Electrical circuits (right & bottom)
    # Top gate ground
    ax.plot([0.675, 0.89, 0.89], [0.682, 0.682, 0.656], color="#222222", lw=0.85, zorder=20)
    _draw_ground(ax, 0.89, 0.656, scale=0.020, z=20)

    # Sample circuit (right vertical loop: AC δv_s + DC v_s + ground)
    ax.plot([0.668, 0.848, 0.848], [0.576, 0.576, 0.554], color="#222222", lw=0.85, zorder=20)
    _draw_ac_source(ax, 0.848, 0.526, r=0.028, z=20)
    ax.plot([0.848, 0.848], [0.498, 0.472], color="#222222", lw=0.85, zorder=20)
    _draw_dc_battery(ax, 0.848, 0.464, horizontal=False, z=20)
    ax.plot([0.848, 0.848], [0.456, 0.430], color="#222222", lw=0.85, zorder=20)
    _draw_ground(ax, 0.848, 0.430, scale=0.020, z=20)
    ax.text(0.888, 0.526, r"$\delta v_{\mathrm{s}}$", fontsize=7.6, va="center", ha="left", color="#1A1A1A", zorder=25)
    ax.text(0.886, 0.464, r"$v_{\mathrm{s}}$", fontsize=7.6, va="center", ha="left", color="#1A1A1A", zorder=25)

    # Back gate circuit (bottom horizontal loop: DC v_b + AC δv_b + ground)
    ax.plot([0.575, 0.575, 0.612], [0.415, 0.376, 0.376], color="#222222", lw=0.85, zorder=20)
    _draw_dc_battery(ax, 0.620, 0.376, horizontal=True, z=20)
    ax.plot([0.628, 0.664], [0.376, 0.376], color="#222222", lw=0.85, zorder=20)
    _draw_ac_source(ax, 0.692, 0.376, r=0.028, z=20)
    ax.plot([0.720, 0.770, 0.770], [0.376, 0.376, 0.363], color="#222222", lw=0.85, zorder=20)
    _draw_ground(ax, 0.770, 0.363, scale=0.019, z=20)
    ax.text(0.620, 0.330, r"$v_{\mathrm{b}}$", fontsize=7.6, va="top", ha="center", color="#1A1A1A", zorder=25)
    ax.text(0.692, 0.330, r"$\delta v_{\mathrm{b}}$", fontsize=7.6, va="top", ha="center", color="#1A1A1A", zorder=25)

    # Twisted bilayer moiré lattice schematic at bottom of panel a
    def _proj_layer(angle_deg, z_off, y_base):
        a = np.deg2rad(angle_deg)
        ca, sa = np.cos(a), np.sin(a)
        pts = []
        a1 = np.array([1.0, 0.0])
        a2 = np.array([0.5, np.sqrt(3) / 2.0])
        for i in range(-5, 6):
            for j in range(-4, 5):
                p = i * a1 + j * a2
                xr = p[0] * ca - p[1] * sa
                yr = p[0] * sa + p[1] * ca
                if -4.4 <= xr <= 4.4 and -2.6 <= yr <= 2.6:
                    # Perspective projection
                    persp = 1.0 / (1.0 - 0.11 * yr)
                    px = 0.44 + 0.068 * xr * persp
                    py = y_base + 0.028 * yr * persp + z_off
                    pts.append((px, py, persp, i, j))
        return pts

    bot_pts = _proj_layer(0.0, 0.0, 0.155)
    top_pts = _proj_layer(11.5, 0.044, 0.155)

    # Bonds (subtle)
    bot_map = {(i, j): (px, py) for px, py, _, i, j in bot_pts}
    for (i, j), (px, py) in bot_map.items():
        for di, dj in [(1, 0), (0, 1), (-1, 1)]:
            if (i + di, j + dj) in bot_map:
                qx, qy = bot_map[(i + di, j + dj)]
                ax.plot([px, qx], [py, qy], color="#6C7680", lw=0.45, alpha=0.55, zorder=3)
    top_map = {(i, j): (px, py) for px, py, _, i, j in top_pts}
    for (i, j), (px, py) in top_map.items():
        for di, dj in [(1, 0), (0, 1), (-1, 1)]:
            if (i + di, j + dj) in top_map:
                qx, qy = top_map[(i + di, j + dj)]
                ax.plot([px, qx], [py, qy], color="#4D5A68", lw=0.45, alpha=0.60, zorder=5)

    # Draw bottom atoms (gold/amber + slight blue alternate for bilayer feel)
    for px, py, persp, i, j in sorted(bot_pts, key=lambda t: -t[1]):
        c_atom = colors["lat_bot"] if (i + j) % 2 == 0 else "#6E7E90"
        ax.scatter(px, py, s=11 * persp, color=c_atom, edgecolors="#3E3A32", linewidths=0.25, zorder=4, alpha=0.92)

    # Draw top atoms (blue + gold center)
    for px, py, persp, i, j in sorted(top_pts, key=lambda t: -t[1]):
        c_atom = colors["lat_top"] if (i + j) % 2 == 0 else colors["lat_bot"]
        ax.scatter(px, py, s=12 * persp, color=c_atom, edgecolors="#263340", linewidths=0.25, zorder=6, alpha=0.95)

    # Twist angle guide lines
    ax.plot([0.16, 0.74], [0.162, 0.088], color="#1C2026", lw=1.05, zorder=9)
    ax.plot([0.16, 0.74], [0.192, 0.056], color="#1C2026", lw=1.05, zorder=9)
    ax.plot([0.40, 0.72], [0.156, 0.098], color="#3A3F47", lw=0.75, ls=(0, (4, 3)), zorder=8)
    ax.text(0.755, 0.055, r"$\theta$", fontsize=8.8, color="#1A1A1A", ha="left", va="center", zorder=25)
    ax.text(
        0.015,
        0.175,
        "转角双层",
        fontsize=7.4,
        color="#1D2228",
        ha="left",
        va="center",
        zorder=25,
        bbox=dict(facecolor="#FFFFFF", edgecolor="none", alpha=0.85, pad=0.8),
    )

    # Top-right mini colorbar inside panel a
    cax_a = fig.add_axes([0.212, 0.916, 0.068, 0.017])
    cb_a = fig.colorbar(
        plt.cm.ScalarMappable(norm=Normalize(-150, 150), cmap=cmap_div),
        cax=cax_a,
        orientation="horizontal",
    )
    cb_a.set_ticks([])
    cb_a.outline.set_linewidth(0.6)
    cax_a.set_title(r"$\delta B_{\mathrm{s}}$ (nT)", fontsize=7.2, pad=3.5, color="#1A1A1A")
    cax_a.text(-0.08, 0.5, "−150", transform=cax_a.transAxes, fontsize=6.6, ha="right", va="center")
    cax_a.text(1.08, 0.5, "150", transform=cax_a.transAxes, fontsize=6.6, ha="left", va="center")


def _generate_diamond_data():
    rng = np.random.default_rng(357)
    n_ne, n_d = 340, 320
    ne = np.linspace(-6.0, -1.0, n_ne)
    D = np.linspace(-150.0, 130.0, n_d)
    NE, DD = np.meshgrid(ne, D)

    # Rotated diamond dual-gate mask (centered near ne=-3.65, D=-10)
    u_g = (NE + 3.65) / 2.28
    v_g = (DD + 10.0) / 138.0
    diamond = (np.abs(u_g + v_g) <= 0.98) & (np.abs(u_g - v_g) <= 0.98)
    diamond &= (NE >= -5.92) & (NE <= -1.08)

    # Subtle diagonal scanning striations (along constant top/bottom gate lines)
    s_raw = rng.normal(0.0, 1.0, (n_d, n_ne))
    stripe_a = gaussian_filter(rng.normal(0, 1, (n_d, n_ne)), sigma=(0.8, 12))
    # Rotate coordinate index loosely by mixing diagonal bands
    diag1 = np.sin(2.0 * np.pi * (u_g + v_g) * 18.0 + 0.5) * 0.045
    diag2 = np.cos(2.0 * np.pi * (u_g - v_g) * 26.0 - 0.3) * 0.032
    diag_n = gaussian_filter(rng.normal(0, 1, (n_d, n_ne)), sigma=(1.2, 1.2))

    # --- Panel b: B_dc (uT) ---
    # Vertical correlated band around nu = -1 (ne ≈ -3.95)
    dc = 0.02 + 0.04 * stripe_a + 0.04 * diag_n + 0.04 * diag1

    # Central triangular fan region between ne=-4.7 and ne=-2.6
    fan_left = -4.08 - 0.0085 * np.abs(DD)
    fan_right = -3.80 + 0.0115 * np.maximum(0.0, 100.0 - np.abs(DD))
    env_fan = np.exp(-0.5 * ((NE - (fan_left + fan_right) * 0.5) / ((fan_right - fan_left) * 0.52 + 0.05)) ** 4)
    env_y = np.exp(-0.5 * (DD / 92.0) ** 4)
    dc += 0.78 * env_fan * env_y

    # Sharp dark core stripe along ne ≈ -3.95 (flaring near ±80)
    core_w = 0.14 + 0.0022 * np.abs(DD)
    core = np.exp(-0.5 * ((NE + 3.96) / core_w) ** 2)
    dc += 0.62 * core * (1.0 - 0.15 * (DD / 120.0) ** 2)

    # Curved left shoulder (matches red arc in c)
    ne_arc_l = -4.60 - 0.000055 * DD ** 2
    arc_env = np.exp(-0.5 * ((NE - ne_arc_l) / 0.12) ** 2) * np.exp(-0.5 * (DD / 68.0) ** 4)
    dc += 0.36 * arc_env

    # Right lobe extending from ne = -2.8 to -1.55 within |D| < 38
    lobe_mask = np.exp(-0.5 * (DD / 32.0) ** 4)
    lobe_x = 1.0 / (1.0 + np.exp((NE + 1.56) / 0.10)) * (1.0 / (1.0 + np.exp(-(NE + 3.05) / 0.14)))
    dc += 0.58 * lobe_mask * lobe_x

    # Add realistic dark/light subtle parallel striations inside the fan
    dc += 0.032 * np.sin(2.0 * np.pi * (NE + 0.0018 * DD) * 11.0) * env_fan * env_y
    dc += 0.025 * gaussian_filter(rng.normal(0, 1, (n_d, n_ne)), sigma=(2.2, 0.7)) * env_fan
    # Slight smooth edge fade and fine experimental noise
    dc += 0.045 * gaussian_filter(s_raw, sigma=0.6)
    dc = np.clip(dc, -0.1, 1.52)
    dc_masked = np.where(diamond, dc, np.nan)

    # --- Panel c: delta B_n (nT) ---
    dbn = 13.0 * rng.normal(0, 1, (n_d, n_ne)) + 4.5 * diag2 * 8.0
    dbn = gaussian_filter(dbn, sigma=0.65)

    # 1. Strong curved RED arc on the left (bows rightward near D=0)
    ne_red = -4.60 - 0.000062 * DD ** 2
    red_arc = 285.0 * np.exp(-0.5 * ((NE - ne_red) / 0.048) ** 2)
    red_arc *= np.clip(1.0 - (np.abs(DD) - 62.0) / 16.0, 0.0, 1.0)
    # Faint pale blue halo right next to red arc
    red_halo = -45.0 * np.exp(-0.5 * ((NE - (ne_red - 0.11)) / 0.055) ** 2) * np.clip(1.0 - (np.abs(DD) - 62.0) / 16.0, 0.0, 1.0)
    dbn += red_arc + red_halo

    # 2. Sharp vertical BLUE line at nu = -1 (ne ≈ -3.96)
    ne_nu1 = -3.96 + 0.0003 * DD + 0.045 * np.clip((np.abs(DD) - 82.0) / 38.0, 0.0, 1.0) * np.sign(DD)
    nu1_w = 0.036 + 0.00018 * np.abs(DD)
    nu1_blue = -215.0 * np.exp(-0.5 * ((NE - ne_nu1) / nu1_w) ** 2)
    # Darker blue tips at top and bottom of diamond
    nu1_tips = -95.0 * np.exp(-0.5 * ((NE - ne_nu1) / 0.052) ** 2) * np.clip((np.abs(DD) - 72.0) / 28.0, 0.0, 1.0)
    # Weak pale red derivative flank to the right of nu = -1
    nu1_red = 48.0 * np.exp(-0.5 * ((NE - (ne_nu1 + 0.085)) / 0.05) ** 2) * (np.abs(DD) < 95.0)
    dbn += nu1_blue + nu1_tips + nu1_red

    # 3. Diagonal funnel BLUE ridges going from (-3.96, ±78) to (-2.75, ±25)
    for sgn in (+1.0, -1.0):
        t_param = np.clip((NE + 3.96) / 1.24, 0.0, 1.0)
        d_ridge = sgn * (78.0 - 54.0 * t_param + 11.0 * np.sin(np.pi * t_param))
        ridge_mask = (NE >= -3.98) & (NE <= -2.72)
        dbn += -155.0 * np.exp(-0.5 * ((DD - d_ridge) / 5.2) ** 2) * ridge_mask
        dbn += -65.0 * np.exp(-0.5 * ((DD - d_ridge) / 12.0) ** 2) * ridge_mask

    # 4. Feature around ne = -2.75 (nu ≈ -2/3): blue central bar + red top/bottom caps
    bar_env = np.exp(-0.5 * ((NE + 2.75) / 0.048) ** 2)
    dbn += -120.0 * bar_env * np.exp(-0.5 * (DD / 22.0) ** 2)
    for sgn in (+1.0, -1.0):
        dbn += 195.0 * np.exp(-0.5 * ((NE + 2.74) / 0.048) ** 2) * np.exp(-0.5 * ((DD - sgn * 38.0) / 8.5) ** 2)
    # Soft pale red halo around ne=-2.80
    dbn += 45.0 * np.exp(-0.5 * ((NE + 2.86) / 0.06) ** 2) * np.exp(-0.5 * (DD / 40.0) ** 2)

    # 5. Faint concentric arcs further right (ne = -2.35 and -1.62)
    ne_r1 = -2.42 + 0.00011 * DD ** 2
    dbn += -68.0 * np.exp(-0.5 * ((NE - ne_r1) / 0.042) ** 2) * np.exp(-0.5 * (DD / 32.0) ** 4)
    ne_r2 = -2.18 + 0.00009 * DD ** 2
    dbn += -42.0 * np.exp(-0.5 * ((NE - ne_r2) / 0.036) ** 2) * np.exp(-0.5 * (DD / 28.0) ** 4)
    ne_r3 = -1.62 - 0.00014 * DD ** 2
    dbn += -105.0 * np.exp(-0.5 * ((NE - ne_r3) / 0.045) ** 2) * np.exp(-0.5 * (DD / 30.0) ** 4)

    # Subtle background gate-line tint
    dbn += 5.0 * np.sin(2.0 * np.pi * (u_g + v_g) * 16.0)
    dbn = np.clip(dbn, -255, 255)
    dbn_masked = np.where(diamond, dbn, np.nan)

    return ne, D, dc_masked, dbn_masked


def _generate_panel_de_data():
    rng = np.random.default_rng(771)
    ne = np.linspace(-4.10, -3.80, 180)
    D = np.linspace(-140.0, -120.0, 140)
    NE, DD = np.meshgrid(ne, D)

    # Diagonal gate-parallel striations (bottom-left to top-right, delicate)
    phase = (NE + 3.95) * 44.0 - (DD + 130.0) * 1.15
    tex = 4.2 * np.sin(phase) + 2.4 * np.sin(2.2 * phase + 0.7)
    tex += gaussian_filter(rng.normal(0, 9.5, NE.shape), sigma=(0.65, 1.15))

    # Vertical faint blue resonance above D = -134.2 at ne ≈ -3.982
    vert = -30.0 * np.exp(-0.5 * ((NE + 3.983) / 0.0040) ** 2) * (1.0 / (1.0 + np.exp(-(DD + 134.8) / 0.9)))
    # Sharp diagonal dark-blue streak crossing (-3.983, -134.2)
    d_line = -134.2 + (NE + 3.983) * 58.0
    diag = -82.0 * np.exp(-0.5 * ((DD - d_line) / 0.56) ** 2) * np.exp(-0.5 * ((NE + 3.972) / 0.025) ** 2)
    # Soft pale red diagonal shadow next to streak
    diag_red = 13.0 * np.exp(-0.5 * ((DD - (d_line + 1.3)) / 0.9) ** 2) * np.exp(-0.5 * ((NE + 3.972) / 0.032) ** 2)

    data = np.clip(tex + vert + diag + diag_red, -72, 72)

    # Extract realistic 1D linecuts along blue (-128.3) and red (-134.2) dashed lines
    cut_blue_y = 0.25 * np.interp(-128.3, D, data[:, 0]) + rng.normal(0, 7.2, ne.shape)
    cut_blue_y -= 17.0 * np.exp(-0.5 * ((ne + 3.983) / 0.0040) ** 2)
    cut_blue_y += 5.5 * np.sin((ne + 4.0) * 65.0)

    cut_red_y = rng.normal(0, 5.8, ne.shape)
    cut_red_y -= 97.0 * np.exp(-0.5 * ((ne + 3.983) / 0.0032) ** 2)
    cut_red_y += 4.0 * np.cos((ne + 4.0) * 80.0)

    return ne, D, data, cut_blue_y, cut_red_y


def _generate_panel_f_data():
    rng = np.random.default_rng(912)
    ne = np.linspace(-5.0, -1.0, 520)

    # Blue curve: delta B_n (nT)
    dbn = np.zeros_like(ne)
    # Main positive peak at ne = -4.28
    dbn += 222.0 * np.exp(-0.5 * ((ne + 4.28) / 0.088) ** 2)
    # Small bump/oscillation before nu=-1
    dbn += 28.0 * np.exp(-0.5 * ((ne + 3.82) / 0.095) ** 2)
    dbn += 45.0 * np.exp(-0.5 * ((ne + 3.72) / 0.036) ** 2)
    # Sharp deep negative dip at nu=-1 (ne = -3.655)
    dbn -= 255.0 * np.exp(-0.5 * ((ne + 3.655) / 0.029) ** 2)
    # Fractional dips: -2/3, -3/5, -4/7, -5/9
    dbn -= 64.0 * np.exp(-0.5 * ((ne + 2.44) / 0.025) ** 2)
    dbn -= 19.0 * np.exp(-0.5 * ((ne + 2.19) / 0.017) ** 2)
    dbn -= 12.0 * np.exp(-0.5 * ((ne + 2.08) / 0.016) ** 2)
    dbn -= 8.0 * np.exp(-0.5 * ((ne + 2.01) / 0.014) ** 2)
    # Broad slight positive bump near -2.60 and -1.85
    dbn += 14.0 * np.exp(-0.5 * ((ne + 2.58) / 0.06) ** 2)
    dbn += 13.0 * np.exp(-0.5 * ((ne + 1.88) / 0.06) ** 2)
    # Right dip near -1.42
    dbn -= 72.0 * np.exp(-0.5 * ((ne + 1.42) / 0.048) ** 2)
    # Gentle smooth experimental noise
    noise_b = gaussian_filter(rng.normal(0, 6.2, ne.shape), sigma=1.1)
    dbn += noise_b - 5.0

    # Red curve: B_dc (uT)
    bdc = np.zeros_like(ne)
    # Steep step up around -4.32
    step_up = 1.28 / (1.0 + np.exp(-(ne + 4.30) / 0.042))
    # Gentle rise across plateau up to -3.70
    plateau_rise = 0.14 * np.clip((ne + 4.18) / 0.48, 0.0, 1.0)
    # Sharp drop at -3.655
    step_drop = -0.68 / (1.0 + np.exp(-(ne + 3.655) / 0.028))
    # Gradual downward slope from -3.6 to -1.5
    slope = -0.22 * np.clip((ne + 3.55) / 2.0, 0.0, 1.0)
    # Drop to zero around -1.40
    step_end = -0.52 / (1.0 + np.exp(-(ne + 1.41) / 0.048))
    # Local humps on red curve matching reference
    hump1 = 0.15 * np.exp(-0.5 * ((ne + 3.71) / 0.075) ** 2)
    hump2 = 0.07 * np.exp(-0.5 * ((ne + 2.50) / 0.085) ** 2)
    hump3 = 0.06 * np.exp(-0.5 * ((ne + 1.90) / 0.09) ** 2)
    noise_r = gaussian_filter(rng.normal(0, 0.020, ne.shape), sigma=1.0)
    bdc = step_up + plateau_rise + step_drop + slope + step_end + hump1 + hump2 + hump3 + noise_r - 0.01

    # Inset heatmap in panel f: ne in [-2.82, -1.32], D in [-75, 45]
    in_ne = np.linspace(-2.82, -1.32, 170)
    in_d = np.linspace(-75.0, 45.0, 140)
    INE, IDD = np.meshgrid(in_ne, in_d)
    in_data = gaussian_filter(rng.normal(0, 15.0, INE.shape), sigma=0.65)
    # Subtle diagonal texture
    in_data += 4.0 * np.sin((INE + 2.0) * 18.0 + IDD * 0.08)
    # Two strong curved red vertical arcs on the left (around -2.55 and -2.38)
    a1 = -2.56 + 0.000038 * (IDD + 15.0) ** 2
    a2 = -2.40 + 0.000038 * (IDD + 15.0) ** 2
    in_data += 76.0 * np.exp(-0.5 * ((INE - a1) / 0.028) ** 2) * np.exp(-0.5 * ((IDD + 10.0) / 48.0) ** 4)
    in_data += 68.0 * np.exp(-0.5 * ((INE - a2) / 0.026) ** 2) * np.exp(-0.5 * ((IDD + 10.0) / 46.0) ** 4)
    # Dark blue narrow trough right between/next to them
    a_b = -2.48 + 0.000038 * (IDD + 15.0) ** 2
    in_data -= 82.0 * np.exp(-0.5 * ((INE - a_b) / 0.026) ** 2) * np.exp(-0.5 * ((IDD + 10.0) / 46.0) ** 4)
    # Right blue arc around -1.46
    a_r = -1.46 - 0.000048 * (IDD + 15.0) ** 2
    in_data -= 74.0 * np.exp(-0.5 * ((INE - a_r) / 0.036) ** 2) * np.exp(-0.5 * ((IDD + 15.0) / 44.0) ** 4)
    # Subtle inner arcs around -2.18 and -2.05
    in_data += 32.0 * np.exp(-0.5 * ((INE + 2.18) / 0.04) ** 2) * np.exp(-0.5 * ((IDD + 20.0) / 42.0) ** 4)
    in_data -= 28.0 * np.exp(-0.5 * ((INE + 2.04) / 0.045) ** 2) * np.exp(-0.5 * ((IDD + 20.0) / 40.0) ** 4)
    in_data = np.clip(in_data, -72, 72)

    return ne, dbn, bdc, in_ne, in_d, in_data


def _style_axis_box(ax, tick_len=3.2):
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.75)
        sp.set_color("#1A1A1A")
    ax.tick_params(direction="in", length=tick_len, width=0.7, colors="#1A1A1A", labelsize=7.6)


def _build_figure():
    colors, cmap_seq, cmap_div, cmap_div_rev = _resolve_theme()

    # Exact aspect ratio matching 2163 x 1560 (ar = 1.3865)
    fig = plt.figure(figsize=(10.8, 7.79), facecolor="#FFFFFF")

    # ── Panel a: 3D schematic + scanning map + circuits + moiré lattice ──
    _draw_panel_a(fig, colors, cmap_div)

    # ── Data for panels b & c ──
    ne_bc, d_bc, dc_map, dbn_map = _generate_diamond_data()

    # ── Panel b: B_dc diamond phase map ──
    ax_b = fig.add_axes([0.343, 0.578, 0.264, 0.370])
    im_b = ax_b.imshow(
        dc_map,
        origin="lower",
        extent=[ne_bc[0], ne_bc[-1], d_bc[0], d_bc[-1]],
        aspect="auto",
        cmap=cmap_seq,
        vmin=-0.1,
        vmax=1.5,
        interpolation="bilinear",
    )
    _style_axis_box(ax_b)
    ax_b.set_xlim(-6.0, -1.0)
    ax_b.set_ylim(-150, 130)
    ax_b.set_xticks([-6, -5, -4, -3, -2, -1])
    ax_b.set_yticks([-150, -100, -50, 0, 50, 100])
    ax_b.set_xlabel(r"载流子密度 $n_e$ ($10^{12}\ \mathrm{cm^{-2}}$)", fontsize=8.4, labelpad=3.5)
    ax_b.set_ylabel(r"位移场 $D$ ($\mathrm{mV\ nm^{-1}}$)", fontsize=8.4, labelpad=2.5)
    ax_b.text(-5.80, -133, r"$\theta = 3.74^\circ$", fontsize=8.0, color="#1A1A1A", ha="left", va="bottom")

    ax_b_top = ax_b.twiny()
    ax_b_top.set_xlim(ax_b.get_xlim())
    nu_ticks = np.array([-1.4, -1.2, -1.0, -0.8, -0.6, -0.4])
    ax_b_top.set_xticks(nu_ticks * 3.98)
    ax_b_top.set_xticklabels([f"{v:.1f}" for v in nu_ticks])
    ax_b_top.tick_params(direction="in", length=3.0, width=0.7, labelsize=7.6)
    ax_b_top.set_xlabel(r"填充因子 $\nu$", fontsize=8.4, labelpad=4.0)
    ax_b_top.spines["top"].set_linewidth(0.75)

    cax_b = fig.add_axes([0.495, 0.883, 0.072, 0.021])
    cb_b = fig.colorbar(im_b, cax=cax_b, orientation="horizontal")
    cb_b.set_ticks([])
    cb_b.outline.set_linewidth(0.6)
    cax_b.set_title(r"$B_{\mathrm{d.c.}}$ ($\mathrm{\mu T}$)", fontsize=7.6, pad=3.5)
    cax_b.text(-0.08, 0.5, "−0.1", transform=cax_b.transAxes, fontsize=6.8, ha="right", va="center")
    cax_b.text(1.08, 0.5, "1.5", transform=cax_b.transAxes, fontsize=6.8, ha="left", va="center")

    # ── Panel c: delta B_n diamond phase map ──
    ax_c = fig.add_axes([0.706, 0.578, 0.264, 0.370])
    im_c = ax_c.imshow(
        dbn_map,
        origin="lower",
        extent=[ne_bc[0], ne_bc[-1], d_bc[0], d_bc[-1]],
        aspect="auto",
        cmap=cmap_div,
        vmin=-250,
        vmax=250,
        interpolation="bilinear",
    )
    _style_axis_box(ax_c)
    ax_c.set_xlim(-6.0, -1.0)
    ax_c.set_ylim(-150, 130)
    ax_c.set_xticks([-6, -5, -4, -3, -2, -1])
    ax_c.set_yticks([-150, -100, -50, 0, 50, 100])
    ax_c.set_xlabel(r"载流子密度 $n_e$ ($10^{12}\ \mathrm{cm^{-2}}$)", fontsize=8.4, labelpad=3.5)
    ax_c.set_ylabel(r"位移场 $D$ ($\mathrm{mV\ nm^{-1}}$)", fontsize=8.4, labelpad=2.5)

    ax_c_top = ax_c.twiny()
    ax_c_top.set_xlim(ax_c.get_xlim())
    ax_c_top.set_xticks(nu_ticks * 3.98)
    ax_c_top.set_xticklabels([f"{v:.1f}" for v in nu_ticks])
    ax_c_top.tick_params(direction="in", length=3.0, width=0.7, labelsize=7.6)
    ax_c_top.set_xlabel(r"填充因子 $\nu$", fontsize=8.4, labelpad=4.0)
    ax_c_top.spines["top"].set_linewidth(0.75)

    cax_c = fig.add_axes([0.858, 0.883, 0.072, 0.021])
    cb_c = fig.colorbar(im_c, cax=cax_c, orientation="horizontal")
    cb_c.set_ticks([])
    cb_c.outline.set_linewidth(0.6)
    cax_c.set_title(r"$\delta B_n$ (nT)", fontsize=7.6, pad=3.5)
    cax_c.text(-0.08, 0.5, "−250", transform=cax_c.transAxes, fontsize=6.8, ha="right", va="center")
    cax_c.text(1.08, 0.5, "250", transform=cax_c.transAxes, fontsize=6.8, ha="left", va="center")

    # ── Panels d & e: zoom-in heatmap + 1D linecuts ──
    ne_d, d_d, data_d, cut_blue, cut_red = _generate_panel_de_data()

    ax_d = fig.add_axes([0.062, 0.285, 0.160, 0.205])
    im_d = ax_d.imshow(
        data_d,
        origin="lower",
        extent=[ne_d[0], ne_d[-1], d_d[0], d_d[-1]],
        aspect="auto",
        cmap=cmap_div,
        vmin=-70,
        vmax=70,
        interpolation="bilinear",
    )
    ax_d.axvline(-3.983, color="#222222", ls=(0, (3, 2.5)), lw=0.85)
    ax_d.axhline(-128.3, color=colors["blue_curve"], ls=(0, (3, 2.5)), lw=0.85)
    ax_d.axhline(-134.2, color=colors["red_curve"], ls=(0, (3, 2.5)), lw=0.85)
    _style_axis_box(ax_d, tick_len=2.8)
    ax_d.set_xticks([-4.1, -4.0, -3.9, -3.8])
    ax_d.set_yticks([-140, -135, -130, -125, -120])
    ax_d.set_xlabel(r"载流子密度 $n_e$ ($10^{12}\ \mathrm{cm^{-2}}$)", fontsize=7.6, labelpad=2.8)
    ax_d.set_ylabel(r"位移场 $D$ ($\mathrm{mV\ nm^{-1}}$)", fontsize=7.6, labelpad=2.0)
    ax_d.text(-3.812, -121.3, r"$\theta = 3.76^\circ$", fontsize=7.0, ha="right", va="top", color="#1A1A1A")

    cax_d = fig.add_axes([0.148, 0.300, 0.054, 0.017])
    cb_d = fig.colorbar(im_d, cax=cax_d, orientation="horizontal")
    cb_d.set_ticks([])
    cb_d.outline.set_linewidth(0.55)
    cax_d.set_title(r"$\delta B_n$ (nT)", fontsize=6.9, pad=2.5,
                    bbox=dict(facecolor="#FFFFFF", edgecolor="none", alpha=0.72, pad=0.6))
    cax_d.text(-0.08, 0.5, "−70", transform=cax_d.transAxes, fontsize=6.2, ha="right", va="center",
               bbox=dict(facecolor="#FFFFFF", edgecolor="none", alpha=0.78, pad=0.5))
    cax_d.text(1.08, 0.5, "70", transform=cax_d.transAxes, fontsize=6.2, ha="left", va="center",
               bbox=dict(facecolor="#FFFFFF", edgecolor="none", alpha=0.78, pad=0.5))

    ax_e = fig.add_axes([0.062, 0.058, 0.160, 0.148])
    ax_e.plot(ne_d, cut_blue, color=colors["blue_curve"], lw=0.95, zorder=3)
    ax_e.plot(ne_d, cut_red, color=colors["red_curve"], lw=0.95, zorder=4)
    ax_e.axvline(-3.983, color="#222222", ls=(0, (3, 2.5)), lw=0.80, zorder=2)
    ax_e.set_xlim(-4.10, -3.80)
    ax_e.set_ylim(-102, 22)
    ax_e.set_xticks([-4.1, -4.0, -3.9, -3.8])
    ax_e.set_yticks([-100, -50, 0])
    ax_e.spines["top"].set_visible(False)
    ax_e.spines["right"].set_visible(False)
    ax_e.spines["left"].set_linewidth(0.75)
    ax_e.spines["bottom"].set_linewidth(0.75)
    ax_e.tick_params(direction="in", length=2.8, width=0.7, labelsize=7.5)
    ax_e.set_xlabel(r"载流子密度 $n_e$ ($10^{12}\ \mathrm{cm^{-2}}$)", fontsize=7.6, labelpad=2.8)
    ax_e.set_ylabel(r"$\delta B_n$ (nT)", fontsize=7.8, labelpad=2.0)

    # ── Panel f: dual-y curves + inset heatmap ──
    ne_f, dbn_f, bdc_f, in_ne, in_d, in_data = _generate_panel_f_data()

    ax_f = fig.add_axes([0.343, 0.058, 0.614, 0.412])
    ax_f.plot(ne_f, dbn_f, color=colors["blue_curve"], lw=1.15, zorder=4)
    ax_f.set_xlim(-5.0, -1.0)
    ax_f.set_ylim(-300, 340)
    ax_f.set_xticks([-5.0, -4.5, -4.0, -3.5, -3.0, -2.5, -2.0, -1.5])
    ax_f.set_yticks([-300, -200, -100, 0, 100, 200, 300])
    ax_f.set_xlabel(r"载流子密度 $n_e$ ($10^{12}\ \mathrm{cm^{-2}}$)", fontsize=8.5, labelpad=3.5)
    ax_f.set_ylabel(r"微分磁场 $\delta B_n$ (nT)", fontsize=8.5, labelpad=3.5, color="#1A1A1A")
    _style_axis_box(ax_f)
    ax_f.text(-4.84, 275, r"$\theta = 3.6^\circ$", fontsize=8.0, color="#1A1A1A", ha="left", va="top")

    # Small colored legend bars cleanly separated below each rotated y-axis label
    fig.lines.append(
        plt.Line2D([0.295, 0.295], [0.163, 0.181], color=colors["blue_curve"], lw=2.0, transform=fig.transFigure)
    )
    fig.lines.append(
        plt.Line2D([0.992, 0.992], [0.155, 0.173], color=colors["red_curve"], lw=2.0, transform=fig.transFigure)
    )

    ax_f_r = ax_f.twinx()
    ax_f_r.plot(ne_f, bdc_f, color=colors["red_curve"], lw=1.15, zorder=3)
    ax_f_r.set_ylim(-0.5, 1.82)
    ax_f_r.set_yticks([-0.5, 0.0, 0.5, 1.0, 1.5])
    ax_f_r.set_yticklabels(["−0.5", "0", "0.5", "1.0", "1.5"])
    ax_f_r.tick_params(direction="in", length=3.2, width=0.7, labelsize=7.6)
    ax_f_r.set_ylabel(r"直流磁场 $B_{\mathrm{d.c.}}$ ($\mathrm{\mu T}$)", fontsize=8.5, labelpad=5.0, color="#1A1A1A")
    for sp in ax_f_r.spines.values():
        sp.set_visible(False)
    ax_f_r.spines["right"].set_visible(True)
    ax_f_r.spines["right"].set_linewidth(0.75)

    ax_f_t = ax_f.twiny()
    ax_f_t.set_xlim(ax_f.get_xlim())
    nu_f = np.array([-1.2, -1.0, -0.8, -0.6, -0.4])
    ax_f_t.set_xticks(nu_f * 3.66)
    ax_f_t.set_xticklabels([f"{v:.1f}" for v in nu_f])
    ax_f_t.tick_params(direction="in", length=3.0, width=0.7, labelsize=7.6)
    ax_f_t.set_xlabel(r"填充因子 $\nu$", fontsize=8.5, labelpad=4.0)
    ax_f_t.spines["top"].set_linewidth(0.75)

    # Fractional filling annotations with crisp thin leader lines
    fracs = [
        (-2.44, -73, (-2.55, -162), "−2/3"),
        (-2.19, -32, (-2.30, -172), "−3/5"),
        (-2.08, -22, (-1.97, -162), "−4/7"),
        (-2.01, -18, (-1.88, -118), "−5/9"),
    ]
    for x0, y0, (xt, yt), label in fracs:
        if x0 < xt:
            xs = [x0, x0, xt]
            ys = [y0, yt + 14, yt]
            ha = "center"
        else:
            xs = [x0, x0, xt]
            ys = [y0, yt + 14, yt]
            ha = "center"
        ax_f.plot(xs, ys, color="#262626", lw=0.75, zorder=5)
        ax_f.text(xt, yt - 8, label, fontsize=7.6, color="#1A1A1A", ha=ha, va="top", zorder=6)

    # Inset heatmap inside top-right of panel f (note reversed colorbar: 70 red on left, -70 blue on right)
    ax_in = fig.add_axes([0.808, 0.296, 0.118, 0.156])
    im_in = ax_in.imshow(
        in_data,
        origin="lower",
        extent=[in_ne[0], in_ne[-1], in_d[0], in_d[-1]],
        aspect="auto",
        cmap=cmap_div,
        vmin=-70,
        vmax=70,
        interpolation="bilinear",
    )
    _style_axis_box(ax_in, tick_len=2.4)
    ax_in.set_xticks([-2.5, -2.0, -1.5])
    ax_in.set_yticks([-60, -30, 0, 30])
    ax_in.tick_params(labelsize=6.8)
    ax_in.set_xlabel(r"$n_e$ ($10^{12}\ \mathrm{cm^{-2}}$)", fontsize=7.1, labelpad=1.8)
    ax_in.set_ylabel(r"$D$ ($\mathrm{mV\ nm^{-1}}$)", fontsize=7.1, labelpad=1.2)

    cax_in = fig.add_axes([0.844, 0.308, 0.044, 0.014])
    cb_in = fig.colorbar(
        plt.cm.ScalarMappable(norm=Normalize(-70, 70), cmap=cmap_div_rev),
        cax=cax_in,
        orientation="horizontal",
    )
    cb_in.set_ticks([])
    cb_in.outline.set_linewidth(0.5)
    cax_in.set_title(r"$\delta B_n$ (nT)", fontsize=6.4, pad=2.2,
                     bbox=dict(facecolor="#FFFFFF", edgecolor="none", alpha=0.78, pad=0.5))
    cax_in.text(-0.10, 0.5, "70", transform=cax_in.transAxes, fontsize=5.9, ha="right", va="center",
                bbox=dict(facecolor="#FFFFFF", edgecolor="none", alpha=0.82, pad=0.4))
    cax_in.text(1.10, 0.5, "−70", transform=cax_in.transAxes, fontsize=5.9, ha="left", va="center",
                bbox=dict(facecolor="#FFFFFF", edgecolor="none", alpha=0.82, pad=0.4))

    # ── Panel letters (Nature bold lowercase) ──
    for letter, (px, py) in [
        ("a", (0.006, 0.986)),
        ("b", (0.313, 0.986)),
        ("c", (0.674, 0.986)),
        ("d", (0.006, 0.506)),
        ("e", (0.006, 0.226)),
        ("f", (0.313, 0.506)),
    ]:
        fig.text(px, py, letter, fontsize=11.5, fontweight="bold", color="#111111", ha="left", va="top")

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = _build_figure()
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
