import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.path import Path as MplPath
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


def _mix_color(c1, c2, t):
    r1 = np.array(mcolors.to_rgb(c1))
    r2 = np.array(mcolors.to_rgb(c2))
    return mcolors.to_hex(np.clip((1.0 - t) * r1 + t * r2, 0.0, 1.0))


def _draw_double_arrow_over_mu(ax, x, y, width=0.017, color="#14171F", lw=0.85, z=20):
    """Draw a crisp horizontal double-headed tensor arrow above mu."""
    ax.annotate(
        "",
        xy=(x + width * 0.52, y),
        xytext=(x - width * 0.52, y),
        arrowprops=dict(
            arrowstyle="<->",
            color=color,
            lw=lw,
            mutation_scale=5.2,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=z,
    )


def _draw_spin_icon_on_plane(ax, cx, cy, theta, color, rx=0.0102, ry=0.0064, z=10):
    """Draw a tilted precessing spin arrow + circular loop icon on the (kx, ky) plane."""
    # Draw faint ellipse loop in plane
    t = np.linspace(0.20 * np.pi, 1.92 * np.pi, 26)
    ex = cx + rx * np.cos(t)
    ey = cy + ry * np.sin(t)
    ax.plot(ex, ey, color=color, lw=0.72, alpha=0.92, solid_capstyle="round", zorder=z)

    # Small arrowhead on the ellipse loop (counter-clockwise direction)
    ax_end = (ex[-1], ey[-1])
    ax_prev = (ex[-4], ey[-4])
    ax.annotate(
        "",
        xy=ax_end,
        xytext=ax_prev,
        arrowprops=dict(
            arrowstyle="-|>",
            color=color,
            lw=0.6,
            mutation_scale=4.2,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=z + 0.1,
    )

    # Inner tilted spin vector pointing along angle theta
    dx = 0.0072 * np.cos(theta)
    dy = 0.0056 * np.sin(theta) + 0.0022
    ax.plot([cx - 0.18 * dx, cx + 0.72 * dx], [cy - 0.35 * dy, cy + 0.65 * dy],
            color=color, lw=0.85, zorder=z + 0.2)
    ax.annotate(
        "",
        xy=(cx + 0.95 * dx, cy + 0.92 * dy),
        xytext=(cx + 0.35 * dx, cy + 0.30 * dy),
        arrowprops=dict(
            arrowstyle="-|>",
            color=color,
            lw=0.55,
            mutation_scale=3.8,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=z + 0.3,
    )


def _draw_panel_c(ax, colors, wave_cmap, is_recolor):
    """Draw Panel c: 3D gyromagnetic slab, B_ext arrows, 4 precessing spins, and wave ribbons."""
    origin = np.array([0.432, 0.640])
    eu = np.array([0.070, 0.030])    # along left-wave -> right-wave axis
    ev = np.array([0.038, -0.050])   # along wave oscillation axis (top-left -> bottom-right)
    ew = np.array([0.0, 0.044])      # vertical axis

    def proj(u, v, w):
        return origin + u * eu + v * ev + w * ew

    def draw_poly(pts_uvw, fc, ec="none", lw=0.8, alpha=1.0, z=5):
        pts2d = np.array([proj(*p) for p in pts_uvw])
        poly = mpatches.Polygon(
            pts2d, closed=True, facecolor=fc, edgecolor=ec, linewidth=lw, alpha=alpha, zorder=z
        )
        ax.add_patch(poly)
        return pts2d

    def draw_wave_ribbon(u0, u1, z_base):
        nu = 3
        nv = 220
        us = np.linspace(u0, u1, nu)
        vs = np.linspace(-1.02, 1.02, nv)
        amp = 0.62
        # 2.55 cycles across v in [-1, 1] gives 3 crests and 2-3 troughs matching reference
        phase = 2.65 * np.pi * vs + 0.55 * np.pi

        def w_fn(ph):
            return amp * np.sin(ph)

        # Build quads sorted by depth (smaller v is farther back, larger v is nearer)
        quads = []
        edge_v_min = []
        edge_v_max = []

        for j in range(nv - 1):
            v_a, v_b = vs[j], vs[j + 1]
            w_a, w_b = w_fn(phase[j]), w_fn(phase[j + 1])
            w_mid = 0.5 * (w_a + w_b)
            t_col = np.clip((w_mid / amp + 1.0) * 0.5, 0.0, 1.0)
            dw = (w_b - w_a) / (v_b - v_a)
            shade = np.clip(0.96 + 0.04 * (dw / 6.0), 0.90, 1.04)
            rgba = np.array(wave_cmap(t_col))
            rgba[:3] = np.clip(rgba[:3] * shade, 0.0, 1.0)

            for i in range(nu - 1):
                u_a, u_b = us[i], us[i + 1]
                p0 = proj(u_a, v_a, w_a)
                p1 = proj(u_b, v_a, w_a)
                p2 = proj(u_b, v_b, w_b)
                p3 = proj(u_a, v_b, w_b)
                depth = 0.5 * (v_a + v_b) - 0.15 * 0.5 * (u_a + u_b)
                quads.append((depth, [p0, p1, p2, p3], rgba))

            edge_v_min.append(proj(u0, v_a, w_a))
            edge_v_max.append(proj(u1, v_a, w_a))

        edge_v_min.append(proj(u0, vs[-1], w_fn(phase[-1])))
        edge_v_max.append(proj(u1, vs[-1], w_fn(phase[-1])))

        quads.sort(key=lambda item: item[0])
        verts = [q[1] for q in quads]
        cols = [q[2] for q in quads]
        pc = PolyCollection(verts, facecolors=cols, edgecolors=cols, linewidths=0.18, zorder=z_base)
        ax.add_collection(pc)

        em = np.array(edge_v_min)
        ex = np.array(edge_v_max)
        ax.plot(em[:, 0], em[:, 1], color=colors["edge"], lw=1.05, zorder=z_base + 0.15)
        ax.plot(ex[:, 0], ex[:, 1], color=colors["edge"], lw=1.05, zorder=z_base + 0.15)
        for idx in (0, -1):
            ax.plot([em[idx, 0], ex[idx, 0]], [em[idx, 1], ex[idx, 1]],
                    color=colors["edge"], lw=0.95, zorder=z_base + 0.16)

    # 1. Slab back faces & bottom face
    slab_fc = colors["slab_face"]
    slab_ec = colors["edge"]
    draw_poly([(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1)],
              fc=colors["slab_bottom"], ec=slab_ec, lw=0.80, alpha=0.58, z=3.0)
    draw_poly([(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)],
              fc=slab_fc, ec=slab_ec, lw=0.70, alpha=0.22, z=3.2)

    # Mid-plane cream layer (warm yellow glow matching original)
    draw_poly([(-1, -1, -0.10), (1, -1, -0.10), (1, 1, -0.10), (-1, 1, -0.10)],
              fc=colors["mid_plane"], ec="none", alpha=0.68, z=3.5)

    # 2. Right (back-right) wave ribbon emerging from u = +1
    draw_wave_ribbon(1.00, 1.72, z_base=3.8)

    # 3. Back-right face of slab (u = +1)
    draw_poly([(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)],
              fc=slab_fc, ec=slab_ec, lw=0.80, alpha=0.22, z=4.1)

    # 4. Draw 4 precessing spins + B_ext vertical dashed arrows in back-to-front order
    spin_coords = [
        (0.45, -0.45),   # back-top
        (-0.45, -0.45),  # back-left
        (0.45, 0.45),    # front-right
        (-0.45, 0.45),   # front-left
    ]
    spin_coords.sort(key=lambda uv: uv[1] - 0.35 * uv[0])

    for idx, (su, sv) in enumerate(spin_coords):
        z_spin = 4.6 + idx * 0.25
        p_bot = proj(su, sv, -1.02)
        p_mid = proj(su, sv, 0.72)
        p_top = proj(su, sv, 2.28)
        ax.plot([p_bot[0], p_mid[0]], [p_bot[1], p_mid[1]],
                color="#3A4154", ls=(0, (2.2, 2.0)), lw=0.90, zorder=z_spin - 0.08)

        p_tip_base = proj(su, sv, -0.52)
        c_disk = proj(su, sv, 0.56)
        rx_d, ry_d = 0.0275, 0.0124
        cone_pts = np.array([
            p_tip_base,
            [c_disk[0] - rx_d * 0.90, c_disk[1] + 0.08 * ry_d],
            [c_disk[0] + rx_d * 0.90, c_disk[1] - 0.08 * ry_d],
        ])
        ax.add_patch(mpatches.Polygon(
            cone_pts, closed=True, facecolor=colors["spin_cone"], edgecolor="none",
            alpha=0.28, zorder=z_spin - 0.04
        ))

        disk_patch = mpatches.Ellipse(
            (c_disk[0], c_disk[1]), width=2 * rx_d, height=2 * ry_d,
            angle=-3.0, facecolor=colors["spin_disk"], edgecolor=colors["spin_edge"],
            linewidth=1.0, alpha=0.95, zorder=z_spin
        )
        ax.add_patch(disk_patch)

        ta = np.linspace(0.32 * np.pi, 1.85 * np.pi, 32)
        ax_pts = c_disk[0] + rx_d * 0.62 * np.cos(ta)
        ay_pts = c_disk[1] + ry_d * 0.58 * np.sin(ta)
        ax.plot(ax_pts, ay_pts, color=colors["spin_edge"], lw=0.88, zorder=z_spin + 0.06)
        ax.annotate(
            "",
            xy=(ax_pts[-1], ay_pts[-1]),
            xytext=(ax_pts[-4], ay_pts[-4]),
            arrowprops=dict(
                arrowstyle="-|>",
                color=colors["spin_edge"],
                lw=0.72,
                mutation_scale=5.2,
                shrinkA=0,
                shrinkB=0,
            ),
            zorder=z_spin + 0.07,
        )

        tilt_u = [0.22, -0.18, 0.25, 0.18][idx]
        tilt_v = [-0.12, 0.20, 0.15, -0.15][idx]
        p_s0 = proj(su - 0.36 * tilt_u, sv - 0.36 * tilt_v, -0.38)
        p_s1 = proj(su + 0.72 * tilt_u, sv + 0.72 * tilt_v, 0.92)
        ax.annotate(
            "",
            xy=p_s1,
            xytext=p_s0,
            arrowprops=dict(
                arrowstyle="simple,head_width=0.68,head_length=0.58,tail_width=0.30",
                facecolor=colors["spin_arrow"],
                edgecolor=colors["spin_edge"],
                lw=0.92,
                shrinkA=0,
                shrinkB=0,
            ),
            zorder=z_spin + 0.09,
        )

        ax.plot([p_mid[0], p_top[0]], [p_mid[1], p_top[1]],
                color="#2E3547", ls=(0, (2.2, 1.9)), lw=0.95, zorder=z_spin + 0.20)
        ax.annotate(
            "",
            xy=(p_top[0], p_top[1] + 0.008),
            xytext=(p_top[0], p_top[1] - 0.008),
            arrowprops=dict(
                arrowstyle="-|>",
                color="#222836",
                lw=0.90,
                mutation_scale=9.0,
                shrinkA=0,
                shrinkB=0,
            ),
            zorder=z_spin + 0.22,
        )

    # 5. Front faces of slab
    draw_poly([(-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1)],
              fc=colors["slab_front"], ec=slab_ec, lw=0.90, alpha=0.28, z=6.2)
    draw_poly([(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)],
              fc=colors["slab_top"], ec=slab_ec, lw=0.90, alpha=0.16, z=6.3)
    draw_poly([(-1, -1, -1), (-1, 1, -1), (-1, 1, 1), (-1, -1, 1)],
              fc=colors["slab_front"], ec=slab_ec, lw=0.90, alpha=0.24, z=6.4)

    edge_pairs = [
        ((-1, -1, 1), (1, -1, 1)),
        ((1, -1, 1), (1, 1, 1)),
        ((1, 1, 1), (-1, 1, 1)),
        ((-1, 1, 1), (-1, -1, 1)),
        ((-1, 1, 1), (-1, 1, -1)),
        ((1, 1, 1), (1, 1, -1)),
        ((-1, 1, -1), (1, 1, -1)),
    ]
    for a, b in edge_pairs:
        pa, pb = proj(*a), proj(*b)
        ax.plot([pa[0], pb[0]], [pa[1], pb[1]], color=slab_ec, lw=0.95, zorder=6.5)

    # 6. Front-left wave ribbon entering u = -1
    draw_wave_ribbon(-1.72, -1.00, z_base=6.8)

    # Panel c label and B_ext label
    ax.text(0.252, 0.852, "c", fontsize=21.0, fontweight="bold", color="#111111",
            ha="left", va="center", zorder=15)
    ax.text(0.425, 0.818, r"$B_{\mathrm{ext}}$", fontsize=17.0, color="#14171F",
            ha="center", va="center", zorder=15)


def _draw_panel_d(ax, colors, plane_cmap, is_recolor):
    """Draw Panel d: 3D square-bounded Dirac cones and pseudospin vortex texture plane."""
    # --- Bottom (kx, ky) plane ---
    gamma_pt = np.array([0.790, 0.214])
    ekx_b = np.array([-0.091, -0.0755])  # down-left
    eky_b = np.array([0.091, -0.0755])   # down-right

    def proj_base(kx, ky):
        return gamma_pt + kx * ekx_b + ky * eky_b

    # Base diamond boundary
    base_corners = np.array([
        proj_base(-1, -1),
        proj_base(1, -1),
        proj_base(1, 1),
        proj_base(-1, 1),
    ])
    ax.add_patch(mpatches.Polygon(
        base_corners, closed=True, facecolor="#FFFFFF", edgecolor="#2A2E3A",
        linewidth=1.1, zorder=2.0
    ))

    # Dashed diagonal axes (kx and ky) crossing at Gamma
    p_kxm, p_kxp = proj_base(-1.05, 0), proj_base(1.12, 0)
    p_kym, p_kyp = proj_base(0, -1.05), proj_base(0, 1.12)
    ax.plot([p_kxm[0], p_kxp[0]], [p_kxm[1], p_kxp[1]],
            color="#20242E", ls=(0, (3.2, 2.5)), lw=0.95, zorder=2.2)
    ax.plot([p_kym[0], p_kyp[0]], [p_kym[1], p_kyp[1]],
            color="#20242E", ls=(0, (3.2, 2.5)), lw=0.95, zorder=2.2)

    # 9 x 9 pseudospin/polarization vortex icon grid on the base plane
    grid_vals = np.linspace(-0.84, 0.84, 9)
    for kx in grid_vals:
        for ky in grid_vals:
            if abs(kx) < 0.08 and abs(ky) < 0.08:
                continue
            pt = proj_base(kx, ky)
            theta = np.arctan2(ky, kx)
            # Map angle to smooth rainbow wheel matching reference:
            # top(-,-): green/yellow-green, right(-,+): cyan->blue, bottom(+,+): magenta/purple, left(+,-): orange/yellow
            if is_recolor:
                hue_t = (theta + np.pi) / (2.0 * np.pi)
                col = mcolors.to_hex(plane_cmap(hue_t))
            else:
                # Angle around screen plane so top is green, right is blue, bottom is magenta, left is orange
                screen_ang = np.arctan2(pt[1] - gamma_pt[1], pt[0] - gamma_pt[0])
                hue = (0.60 + (screen_ang / (2.0 * np.pi))) % 1.0
                # Tune hue: screen_ang=+pi/2 (top) -> 0.85? Let's define explicitly:
                # Desired hues: top(+pi/2)=0.34(green), right(0)=0.58(blue), bottom(-pi/2)=0.84(magenta), left(pi)=0.09(orange)
                hue = (0.58 - (screen_ang / (2.0 * np.pi))) % 1.0
                col = mcolors.to_hex(mcolors.hsv_to_rgb([hue, 0.78, 0.88]))
            _draw_spin_icon_on_plane(ax, pt[0], pt[1], screen_ang if not is_recolor else theta, col, z=3.2)

    # Gamma bullseye dot + label with crisp white backing so it never collides with icons
    ax.scatter([gamma_pt[0]], [gamma_pt[1]], s=72, facecolor="#FFFFFF", edgecolor="#1A1D24", lw=1.05, zorder=4.0)
    ax.scatter([gamma_pt[0]], [gamma_pt[1]], s=14, facecolor="#1A1D24", edgecolor="none", zorder=4.1)
    ax.text(gamma_pt[0], gamma_pt[1] - 0.036, r"$\Gamma$", fontsize=17.5, color="#14171F",
            ha="center", va="center", zorder=4.8,
            bbox=dict(boxstyle="circle,pad=0.06", facecolor="#FFFFFF", edgecolor="none", alpha=0.86))

    # kx, ky axis labels
    ax.text(p_kxp[0] - 0.028, p_kxp[1] - 0.006, r"$k_x$", fontsize=17.5, color="#14171F",
            ha="center", va="center", zorder=4.5)
    ax.text(p_kyp[0] + 0.028, p_kyp[1] - 0.006, r"$k_y$", fontsize=17.5, color="#14171F",
            ha="center", va="center", zorder=4.5)

    # --- 3D Dirac Cone Projection ---
    dirac_pt = np.array([0.790, 0.517])
    ekx_c = np.array([-0.074, -0.044])
    eky_c = np.array([0.074, -0.044])
    cz = 0.115

    def proj_cone(kx, ky, sign):
        z = sign * np.sqrt(kx * kx + ky * ky)
        return dirac_pt + kx * ekx_c + ky * eky_c + np.array([0.0, cz * z])

    # Vertical dashed omega axis from Gamma straight through Dirac point to top arrow
    omega_top = np.array([0.790, 0.875])
    ax.plot([gamma_pt[0], dirac_pt[0]], [gamma_pt[1] + 0.011, dirac_pt[1]],
            color="#1E222B", ls=(0, (3.0, 2.4)), lw=1.0, zorder=2.5)

    def render_cone(sign, z_base):
        n = 48
        vals = np.linspace(-1.0, 1.0, n)
        quads = []
        base_rgb = np.array(mcolors.to_rgb(colors["cone_fill"]))
        shade_dark = np.array(mcolors.to_rgb(colors["cone_dark"]))
        r_ring = 0.72

        for i in range(n - 1):
            for j in range(n - 1):
                k0, k1 = vals[i], vals[i + 1]
                l0, l1 = vals[j], vals[j + 1]
                km = 0.5 * (k0 + k1)
                lm = 0.5 * (l0 + l1)
                r = np.hypot(km, lm)
                p0 = proj_cone(k0, l0, sign)
                p1 = proj_cone(k1, l0, sign)
                p2 = proj_cone(k1, l1, sign)
                p3 = proj_cone(k0, l1, sign)
                ang = np.arctan2(lm, km)
                light = 0.5 + 0.5 * np.cos(ang - 2.3)
                t_ring = 0.18 if r < r_ring else 0.0
                if is_recolor:
                    c_val = np.clip((r / 1.42) * 0.65 + 0.2 * light, 0.0, 1.0)
                    col_rgb = (1.0 - t_ring) * base_rgb + t_ring * shade_dark
                    col_rgb = 0.52 * col_rgb + 0.48 * np.array(plane_cmap(c_val)[:3])
                else:
                    col_rgb = (1.0 - 0.26 * light - t_ring) * base_rgb + (0.26 * light + t_ring) * shade_dark
                rgba = np.append(np.clip(col_rgb, 0.0, 1.0), 0.54 if r < r_ring else 0.68)
                depth = (km + lm) * 1.0 + sign * r * 0.02
                quads.append((depth, [p0, p1, p2, p3], rgba))

        quads.sort(key=lambda item: item[0])
        pc = PolyCollection(
            [q[1] for q in quads],
            facecolors=[q[2] for q in quads],
            edgecolors="none",
            zorder=z_base,
        )
        ax.add_collection(pc)

        # Crisp square boundary hyperbolic edges
        s_pts = np.linspace(-1.0, 1.0, 64)
        edges = [
            (s_pts, np.full_like(s_pts, -1.0)),
            (s_pts, np.full_like(s_pts, 1.0)),
            (np.full_like(s_pts, -1.0), s_pts),
            (np.full_like(s_pts, 1.0), s_pts),
        ]
        for ex, ey in edges:
            pts = np.array([proj_cone(kx, ky, sign) for kx, ky in zip(ex, ey)])
            ax.plot(pts[:, 0], pts[:, 1], color=colors["cone_edge"], lw=1.45, zorder=z_base + 0.3)

        # Flattened clean inner contour ring at r = 0.72 matching original perspective waist
        th = np.linspace(0, 2 * np.pi, 100)
        rc = proj_cone(0, 0, sign) + np.array([0.0, sign * cz * r_ring])
        a_rx = r_ring * 0.074 * np.sqrt(2)
        b_ry = r_ring * 0.023 * np.sqrt(2)
        ex_ring = rc[0] + a_rx * np.cos(th)
        ey_ring = rc[1] + b_ry * np.sin(th)
        ax.plot(ex_ring, ey_ring, color=colors["cone_edge"], lw=1.15, alpha=0.90, zorder=z_base + 0.28)

        # Exact straight-line tangent silhouettes from Dirac point to ring left/right edges
        ax.plot([dirac_pt[0], rc[0] - a_rx], [dirac_pt[1], rc[1]],
                color=colors["cone_edge"], lw=1.25, zorder=z_base + 0.32)
        ax.plot([dirac_pt[0], rc[0] + a_rx], [dirac_pt[1], rc[1]],
                color=colors["cone_edge"], lw=1.25, zorder=z_base + 0.32)

    # Render lower cone, then dashed axis inside, then upper cone
    render_cone(-1.0, z_base=5.0)
    ax.plot([dirac_pt[0], omega_top[0]], [dirac_pt[1], omega_top[1]],
            color="#1E222B", ls=(0, (3.0, 2.4)), lw=1.05, zorder=5.8)
    render_cone(+1.0, z_base=6.0)

    # Omega arrowhead on top
    ax.annotate(
        "",
        xy=(omega_top[0], omega_top[1] + 0.012),
        xytext=(omega_top[0], omega_top[1] - 0.010),
        arrowprops=dict(
            arrowstyle="-|>",
            color="#111318",
            lw=1.1,
            mutation_scale=12.5,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=8.5,
    )
    ax.text(omega_top[0] + 0.028, omega_top[1] + 0.002, r"$\omega$", fontsize=17.5,
            color="#14171F", ha="center", va="center", zorder=8.5)

    # Dirac point mint-green dot + label omega_0
    ax.scatter([dirac_pt[0]], [dirac_pt[1]], s=62, facecolor=colors["dirac_dot"],
               edgecolor="#FFFFFF", lw=1.15, zorder=12.0)
    ax.text(dirac_pt[0] + 0.036, dirac_pt[1] + 0.001, r"$\omega_0$", fontsize=17.0,
            color="#14171F", ha="center", va="center", zorder=12.0)

    # Panel d label
    ax.text(0.642, 0.852, "d", fontsize=21.0, fontweight="bold", color="#111111",
            ha="left", va="center", zorder=15)

    return dirac_pt


def _draw_equations_and_annotations(ax, dirac_pt, colors):
    """Draw top title, left curved arrow, Dirac point leader line, and tensor equations."""
    # Main title
    ax.text(0.625, 0.925, "旋磁双零介质", fontsize=20.5, color="#14171F",
            ha="center", va="center", zorder=15)

    # Top-left time-reversal breaking label and curved arrow
    ax.text(0.125, 0.788, "时间反演\n破缺", fontsize=16.5, color="#14171F",
            ha="center", va="center", linespacing=1.22, zorder=15)

    # Smooth curved arrow with subtle color gradient from light grey to dark slate
    t = np.linspace(0.0, 1.0, 60)
    x0, y0 = 0.042, 0.716
    x1, y1 = 0.132, 0.752
    x2, y2 = 0.228, 0.715
    bx = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * x1 + t ** 2 * x2
    by = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * y1 + t ** 2 * y2
    pts = np.array([bx, by]).T.reshape(-1, 1, 2)
    segs = np.concatenate([pts[:-1], pts[1:]], axis=1)
    grad_cols = [_mix_color(colors["arrow_start"], colors["arrow_end"], s) for s in np.linspace(0, 1, len(segs))]
    lc = LineCollection(segs, colors=grad_cols, linewidths=2.2, capstyle="round", zorder=14)
    ax.add_collection(lc)
    ax.annotate(
        "",
        xy=(bx[-1] + 0.010, by[-1] - 0.004),
        xytext=(bx[-3], by[-3]),
        arrowprops=dict(
            arrowstyle="-|>",
            color=colors["arrow_end"],
            lw=1.5,
            mutation_scale=12.5,
            shrinkA=0,
            shrinkB=0,
        ),
        zorder=14.5,
    )

    # Leader line from "自旋-1/2 狄拉克点" to the Dirac point
    ax.text(0.328, 0.432, "自旋-1/2 狄拉克点", fontsize=17.0, color="#14171F",
            ha="center", va="center", zorder=15)
    lx = [0.452, 0.715, dirac_pt[0] - 0.009]
    ly = [0.436, dirac_pt[1], dirac_pt[1]]
    ax.plot(lx, ly, color=colors["leader"], lw=1.75, solid_joinstyle="round", zorder=11.0)

    # Equation 1: epsilon_z(omega_0) = 0
    ax.text(0.240, 0.340, r"$\varepsilon_z(\omega_0) = 0$", fontsize=19.0, color="#14171F",
            ha="left", va="center", zorder=15)

    # Equation 2: mu_T(omega_0) = ( alpha_0  -i alpha_0 ; i alpha_0  alpha_0 )
    eq2_y = 0.240
    ax.text(0.240, eq2_y, r"$\mu_{\mathrm{T}}(\omega_0) =$", fontsize=19.0, color="#14171F",
            ha="left", va="center", zorder=15)
    _draw_double_arrow_over_mu(ax, 0.251, eq2_y + 0.025, width=0.020, color="#14171F", lw=0.95)

    # Matrix curved parentheses + 2x2 entries
    mx_left = 0.362
    mx_right = 0.508
    mh = 0.062
    p_left = MplPath(
        [(mx_left + 0.015, eq2_y + mh), (mx_left - 0.007, eq2_y), (mx_left + 0.015, eq2_y - mh)],
        [MplPath.MOVETO, MplPath.CURVE3, MplPath.CURVE3],
    )
    ax.add_patch(mpatches.PathPatch(p_left, facecolor="none", edgecolor="#14171F", lw=1.75, zorder=15))
    p_right = MplPath(
        [(mx_right - 0.015, eq2_y + mh), (mx_right + 0.007, eq2_y), (mx_right - 0.015, eq2_y - mh)],
        [MplPath.MOVETO, MplPath.CURVE3, MplPath.CURVE3],
    )
    ax.add_patch(mpatches.PathPatch(p_right, facecolor="none", edgecolor="#14171F", lw=1.75, zorder=15))

    ax.text(0.398, eq2_y + 0.026, r"$\alpha_0$", fontsize=18.0, color="#14171F", ha="center", va="center", zorder=15)
    ax.text(0.466, eq2_y + 0.026, r"$-\mathrm{i}\alpha_0$", fontsize=18.0, color="#14171F", ha="center", va="center", zorder=15)
    ax.text(0.398, eq2_y - 0.026, r"$\mathrm{i}\alpha_0$", fontsize=18.0, color="#14171F", ha="center", va="center", zorder=15)
    ax.text(0.466, eq2_y - 0.026, r"$\alpha_0$", fontsize=18.0, color="#14171F", ha="center", va="center", zorder=15)

    # Equation 3: (det[ mu_T(omega_0) ] = 0)
    eq3_y = 0.140
    ax.text(0.240, eq3_y, r"$(\det[\;\mu_{\mathrm{T}}(\omega_0)\;] = 0)$", fontsize=18.5, color="#14171F",
            ha="left", va="center", zorder=15)
    _draw_double_arrow_over_mu(ax, 0.314, eq3_y + 0.025, width=0.020, color="#14171F", lw=0.95)


def main():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    is_recolor = bool(pal_env or cmap_env)

    if is_recolor:
        pal = get_palette("auto")
        if len(pal) < 5:
            pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F"]
        colors = {
            "edge": _mix_color(pal[3], "#1A2233", 0.35),
            "slab_face": pal[1],
            "slab_front": pal[1],
            "slab_top": _mix_color(pal[1], "#FFFFFF", 0.35),
            "slab_bottom": _mix_color(pal[3], "#FFFFFF", 0.55),
            "mid_plane": pal[4],
            "spin_disk": pal[2],
            "spin_arrow": _mix_color(pal[2], "#FFFFFF", 0.18),
            "spin_cone": pal[2],
            "spin_edge": _mix_color(pal[2], "#122620", 0.55),
            "cone_fill": pal[0],
            "cone_dark": _mix_color(pal[3], pal[0], 0.35),
            "cone_edge": _mix_color(pal[3], "#1B2230", 0.45),
            "dirac_dot": pal[2],
            "arrow_start": pal[1],
            "arrow_end": pal[3],
            "leader": _mix_color(pal[0], "#1A1D24", 0.45),
        }
        wave_cmap = plt.get_cmap(cmap_env if cmap_env else "viridis")
        plane_cmap = plt.get_cmap(cmap_env if cmap_env else "viridis")
    else:
        colors = {
            "edge": "#323A4E",
            "slab_face": "#CFD1DB",
            "slab_front": "#D6DAE6",
            "slab_top": "#EAE7EF",
            "slab_bottom": "#C3C7D4",
            "mid_plane": "#EEE9C1",
            "spin_disk": "#7EF2AD",
            "spin_arrow": "#6BEBA1",
            "spin_cone": "#8BF0B6",
            "spin_edge": "#246B48",
            "cone_fill": "#C8CCD8",
            "cone_dark": "#9DA4B8",
            "cone_edge": "#2C354D",
            "dirac_dot": "#7EF2AD",
            "arrow_start": "#9BA3B4",
            "arrow_end": "#2D3954",
            "leader": "#1D1B1A",
        }
        wave_cmap = mcolors.LinearSegmentedColormap.from_list(
            "dzim_wave",
            [
                (0.00, "#4B86C4"),
                (0.20, "#7EC4DB"),
                (0.38, "#CBE6C8"),
                (0.54, "#EEE9C1"),
                (0.72, "#F2BA7D"),
                (0.88, "#E28368"),
                (1.00, "#D45753"),
            ],
        )
        plane_cmap = None

    fig = plt.figure(figsize=(10.34, 7.49), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xticks([])
    ax.set_yticks([])

    # Full-bleed white background patch preserves exact aspect ratio under bbox_inches="tight"
    ax.add_patch(mpatches.Rectangle((0.0, 0.0), 1.0, 1.0, facecolor="#FFFFFF", edgecolor="none", zorder=0))

    _draw_panel_c(ax, colors, wave_cmap, is_recolor)
    dirac_pt = _draw_panel_d(ax, colors, plane_cmap, is_recolor)
    _draw_equations_and_annotations(ax, dirac_pt, colors)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
