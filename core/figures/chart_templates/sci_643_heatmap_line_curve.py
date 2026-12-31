# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.collections import LineCollection
from matplotlib.patches import Polygon, Ellipse, FancyBboxPatch, Rectangle, FancyArrowPatch
from matplotlib.lines import Line2D
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(c):
    return np.array(mcolors.to_rgb(c), dtype=float)


def _rgb_to_hex(rgb):
    return mcolors.to_hex(np.clip(rgb, 0.0, 1.0))


def _mix(c1, c2, t):
    return _rgb_to_hex(_hex_to_rgb(c1) * (1.0 - t) + _hex_to_rgb(c2) * t)


def _shade_triplet(base_hex):
    """Return (shadow, base, highlight, spec) hex colors for 3D glossy rendering."""
    return (
        _mix(base_hex, "#0A0C18", 0.62),
        _rgb_to_hex(_hex_to_rgb(base_hex)),
        _mix(base_hex, "#FFFFFF", 0.36),
        _mix(base_hex, "#FFFFFF", 0.80),
    )


def _build_theme():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        cols = [_rgb_to_hex(cm(v)[:3]) for v in (0.12, 0.28, 0.44, 0.60, 0.76, 0.90)]
        atom_a = cols[0]
        atom_b = cols[5]
        spin_up = cols[2]
        spin_dn = cols[4]
        slab_cols = [_mix(cols[1], "#FFFFFF", 0.38), _mix(cols[2], "#FFFFFF", 0.38),
                     _mix(cols[4], "#FFFFFF", 0.38), _mix(cols[5], "#FFFFFF", 0.42)]
        fm_col, fi_col, af_col = cols[5], cols[0], cols[3]
        band_blue = _mix(cols[1], "#FFFFFF", 0.18)
        band_pink = _mix(cols[4], "#FFFFFF", 0.18)
        arrow_col = cols[2]
        box_col = cols[2]
        bond_col = _mix(cols[3], "#B8BEC8", 0.55)
    elif pal_env or cust_env:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 6)[:6]
        atom_a = pal[0]
        atom_b = pal[1]
        spin_up = pal[2]
        spin_dn = pal[3]
        slab_cols = [_mix(pal[2], "#FFFFFF", 0.42), _mix(pal[0], "#FFFFFF", 0.46),
                     _mix(pal[3], "#FFFFFF", 0.46), _mix(pal[4], "#FFFFFF", 0.45)]
        fm_col, fi_col, af_col = pal[1], pal[0], pal[4]
        band_blue = _mix(pal[2], "#FFFFFF", 0.16)
        band_pink = _mix(pal[3], "#FFFFFF", 0.16)
        arrow_col = pal[2]
        box_col = pal[2]
        bond_col = "#9BA0AA"
    else:
        # Exact reference Nature palette
        atom_a = "#1F44A8"
        atom_b = "#8F1028"
        spin_up = "#00DCFF"
        spin_dn = "#FF2294"
        slab_cols = ["#9AD0F5", "#9B93F8", "#F4B4D8", "#F8DA8A"]
        fm_col = "#F42410"
        fi_col = "#0A36FF"
        af_col = "#FF9A14"
        band_blue = "#9BD5FA"
        band_pink = "#F5A0C8"
        arrow_col = "#16B8FF"
        box_col = "#84D6F7"
        bond_col = "#989EA8"

    return {
        "atom_a": _shade_triplet(atom_a),
        "atom_b": _shade_triplet(atom_b),
        "bond_shadow": _mix(bond_col, "#181C24", 0.35),
        "bond_main": bond_col,
        "bond_hi": _mix(bond_col, "#FFFFFF", 0.72),
        "spin_up": spin_up,
        "spin_dn": spin_dn,
        "slabs": slab_cols,
        "slab_edges": [_mix(c, "#202430", 0.25) for c in slab_cols],
        "slab_faint": [_mix(c, "#FFFFFF", 0.62) for c in slab_cols],
        "fm": _shade_triplet(fm_col),
        "fi": _shade_triplet(fi_col),
        "af": _shade_triplet(af_col),
        "band_blue": band_blue,
        "band_pink": band_pink,
        "arrow": arrow_col,
        "box": box_col,
    }


def _generate_honeycomb_atoms(i_min, i_max, j_min, j_max, a=1.0):
    """Generate bipartite honeycomb atoms with zigzag axis along v (y) and armchair along u (x)."""
    h = np.sqrt(3.0) / 2.0 * a
    pts = []
    subs = []
    for i in range(i_min, i_max + 1):
        base_u = 3.0 * i * a
        for j in range(j_min, j_max + 1):
            base_v = 2.0 * h * j
            pts.append((base_u, base_v)); subs.append(0)
            pts.append((base_u + a, base_v)); subs.append(1)
            pts.append((base_u + 1.5 * a, base_v + h)); subs.append(0)
            pts.append((base_u + 2.5 * a, base_v + h)); subs.append(1)
    return np.asarray(pts, dtype=float), np.asarray(subs, dtype=int)


def _prune_and_bond(pts, subs, a=1.0, prune_deg1=True, min_keep_deg=2):
    """Build nearest-neighbor bond list and optionally iteratively prune dangling atoms."""
    n = len(pts)
    if n == 0:
        return pts, subs, np.zeros((0, 2), dtype=int)
    alive = np.ones(n, dtype=bool)
    tol2 = (1.12 * a) ** 2
    min2 = (0.50 * a) ** 2

    # Precompute neighbor adjacency once
    diff = pts[:, None, :] - pts[None, :, :]
    d2 = diff[:, :, 0] ** 2 + diff[:, :, 1] ** 2
    adj = (d2 < tol2) & (d2 > min2) & (subs[:, None] != subs[None, :])

    if prune_deg1:
        for _ in range(4):
            deg = (adj & alive[None, :]).sum(axis=1)
            drop = alive & (deg < min_keep_deg)
            if not np.any(drop):
                break
            alive[drop] = False

    idx_map = -np.ones(n, dtype=int)
    kept = np.where(alive)[0]
    idx_map[kept] = np.arange(len(kept))
    new_pts = pts[kept]
    new_subs = subs[kept]
    ii, jj = np.where(np.triu(adj & alive[:, None] & alive[None, :], k=1))
    edges = np.column_stack([idx_map[ii], idx_map[jj]]) if len(ii) else np.zeros((0, 2), dtype=int)
    return new_pts, new_subs, edges


def _build_panel_a_ribbon(kind, n_periods=12, a=1.0):
    """
    Build one ribbon in local (u, v) coordinates where v is along the ribbon length
    (zigzag direction) and u is across the ribbon width.
    kind in {'m1', 'm2', 'm3', 'zgnr'}
    """
    h = np.sqrt(3.0) / 2.0 * a
    pts, subs = _generate_honeycomb_atoms(-2, 4, -1, n_periods + 1, a=a)
    u = pts[:, 0]
    v = pts[:, 1]
    u_right = 8.5 * a  # clean B-sublattice right zigzag edge
    v_min = 0.0
    v_max = n_periods * (2.0 * h)

    # Smooth staircase TDZ left edge matching reference geometries
    if kind == "zgnr":
        u_left = np.full_like(v, 0.0)
        keep = (u >= u_left - 0.15) & (u <= u_right + 0.15) & (v >= v_min - 0.15) & (v <= v_max + 0.15)
    else:
        period = {"m1": 2.0, "m2": 3.0, "m3": 4.0}[kind] * (2.0 * h)
        phase = {"m1": 0.4, "m2": 0.25, "m3": 0.15}[kind] * (2.0 * h)
        pos = np.mod(v + phase, period) / period
        # Stepped cove notch on left edge
        if kind == "m1":
            u_left = np.where(pos < 0.50, -1.65 * a, -0.08 * a)
        elif kind == "m2":
            u_left = np.where(pos < 0.36, -1.65 * a, np.where(pos < 0.68, -0.10 * a, 1.42 * a))
        else:  # m3
            u_left = np.where(pos < 0.28, -1.65 * a, np.where(pos < 0.54, -0.10 * a,
                              np.where(pos < 0.80, 1.40 * a, -0.10 * a)))
        # Keep straight right boundary, clean stepped left boundary
        keep = (u >= u_left - 0.12) & (u <= u_right + 0.12) & (v >= v_min - 0.12) & (v <= v_max + 0.12)

    pts, subs, edges = _prune_and_bond(pts[keep], subs[keep], a=a, prune_deg1=True, min_keep_deg=2)
    # Center ribbon around its midline so all 4 ribbons align neatly
    u_mid = 0.5 * (0.0 + u_right)
    pts = pts.copy()
    pts[:, 0] -= u_mid
    # Normalize v into [0, 1] scale separately while preserving true aspect ratio inside projection
    return pts, subs, edges, (0.0 - u_mid, u_right - u_mid, v_min, v_max)


def _project_panel_a(u, v, x_center, cam_x=0.50, y_bot=0.692, y_top=0.952,
                     scale_x=0.0185, persp=0.30):
    """
    Gentle one-point perspective projection of parallel vertical ribbons lying on a plane.
    v in [0, 1] runs from front (bottom) to back (top).
    """
    t = np.clip(v, 0.0, 1.0)
    s = 1.0 / (1.0 + persp * t)
    s_norm = (s - 1.0 / (1.0 + persp)) / (1.0 - 1.0 / (1.0 + persp))  # 1 at bottom, 0 at top
    py = y_top - (y_top - y_bot) * s_norm
    wx = x_center + u * scale_x
    px = cam_x + (wx - cam_x) * (0.78 + 0.22 * s_norm)
    atom_scale = 0.72 + 0.28 * s_norm
    return px, py, atom_scale


def _draw_spin_arrow(ax, x, y, direction, color, height=0.040, width=0.0082,
                     tilt_deg=0.0, zorder=25, ring=True, alpha=1.0, glow=True):
    """Draw a stylized 3D glowing spin arrow with crisp orbital collar ring."""
    rad = np.deg2rad(tilt_deg)
    ca, sa = np.cos(rad), np.sin(rad)

    def rot(px, py):
        return x + px * ca - py * sa, y + px * sa + py * ca

    sgn = 1.0 if direction == "up" else -1.0
    shadow_c = _mix(color, "#100818", 0.28)
    hi_c = _mix(color, "#FFFFFF", 0.58)
    glow_c = _mix(color, "#FFFFFF", 0.20)

    # Tight soft aura (avoid big washed-out oval)
    if glow:
        gx, gy = rot(0.0, -0.02 * height * sgn)
        ax.add_patch(Ellipse(
            (gx, gy), width=width * 2.5, height=height * 0.92,
            angle=tilt_deg, facecolor=glow_c, edgecolor="none",
            alpha=0.14 * alpha, zorder=zorder - 2
        ))

    # Shaft coordinates
    hw = width * 0.36
    y_bot = -0.46 * height * sgn
    y_neck = 0.06 * height * sgn
    y_tip = 0.52 * height * sgn

    # Orbital collar ring
    if ring:
        rcx, rcy = rot(0.0, -0.10 * height * sgn)
        ax.add_patch(Ellipse(
            (rcx, rcy), width=width * 1.85, height=height * 0.19,
            angle=tilt_deg, facecolor=_mix(color, "#FFFFFF", 0.55),
            edgecolor=_mix(color, "#FFFFFF", 0.18),
            linewidth=1.35, alpha=0.72 * alpha, zorder=zorder - 1
        ))

    # Shaft body (saturated color + bright highlight strip)
    s_pts = [rot(-hw, y_bot), rot(hw, y_bot), rot(hw, y_neck), rot(-hw, y_neck)]
    ax.add_patch(Polygon(s_pts, closed=True, facecolor=color, edgecolor=shadow_c,
                         linewidth=0.32, alpha=alpha, zorder=zorder))
    hi_pts = [rot(-hw * 0.62, y_bot), rot(-hw * 0.08, y_bot),
              rot(-hw * 0.08, y_neck), rot(-hw * 0.62, y_neck)]
    ax.add_patch(Polygon(hi_pts, closed=True, facecolor=hi_c, edgecolor="none",
                         alpha=0.65 * alpha, zorder=zorder + 0.1))

    # Conical arrowhead (left lit facet, right base facet)
    ahw = width * 1.02
    head_l = [rot(-ahw, y_neck), rot(0.0, y_neck), rot(0.0, y_tip)]
    head_r = [rot(0.0, y_neck), rot(ahw, y_neck), rot(0.0, y_tip)]
    ax.add_patch(Polygon(head_l, closed=True, facecolor=_mix(color, "#FFFFFF", 0.22),
                         edgecolor=shadow_c, linewidth=0.26, alpha=alpha, zorder=zorder + 0.2))
    ax.add_patch(Polygon(head_r, closed=True, facecolor=color,
                         edgecolor=shadow_c, linewidth=0.26, alpha=alpha, zorder=zorder + 0.2))

    # Crisp specular dot on collar
    if ring:
        for dx_r, dy_r in ((-0.76, -0.10), (0.72, -0.11)):
            sx, sy = rot(dx_r * width, dy_r * height * sgn)
            ax.scatter([sx], [sy], s=5.5, color="#FFFFFF", alpha=0.88 * alpha,
                       linewidths=0, zorder=zorder + 0.5)


def _draw_lattice_3d(ax, px, py, subs, edges, atom_scale, theme,
                     base_atom_size=36.0, base_bond_lw=1.75, zorder_base=10,
                     alphas=None):
    """Draw depth-sorted 3D shaded bonds and bipartite glossy metallic spheres."""
    if alphas is None:
        alphas = np.ones(len(px), dtype=float)

    # Bonds sorted back-to-front by average y
    if len(edges):
        p0 = edges[:, 0]
        p1 = edges[:, 1]
        y_mid = 0.5 * (py[p0] + py[p1])
        order_e = np.argsort(-y_mid)  # smaller y drawn last (closer to camera)
        p0, p1 = p0[order_e], p1[order_e]
        segs = np.stack([
            np.column_stack([px[p0], py[p0]]),
            np.column_stack([px[p1], py[p1]]),
        ], axis=1)
        lw_s = base_bond_lw * 0.5 * (atom_scale[p0] + atom_scale[p1])
        al_e = np.clip(0.5 * (alphas[p0] + alphas[p1]), 0.0, 1.0)

        # Build RGBA arrays per segment so edge fading works seamlessly
        def _seg_rgba(hex_c, mult_a=1.0):
            rgb = _hex_to_rgb(hex_c)
            arr = np.zeros((len(segs), 4), dtype=float)
            arr[:, :3] = rgb
            arr[:, 3] = al_e * mult_a
            return arr

        lc_sh = LineCollection(segs, colors=_seg_rgba(theme["bond_shadow"], 0.92),
                               linewidths=lw_s * 1.24, capstyle="round", zorder=zorder_base)
        lc_bd = LineCollection(segs, colors=_seg_rgba(theme["bond_main"], 0.98),
                               linewidths=lw_s * 0.88, capstyle="round", zorder=zorder_base + 0.1)
        segs_hi = segs.copy()
        segs_hi[:, :, 0] -= 0.00055 * lw_s[:, None]
        segs_hi[:, :, 1] += 0.00065 * lw_s[:, None]
        lc_hi = LineCollection(segs_hi, colors=_seg_rgba(theme["bond_hi"], 0.72),
                               linewidths=lw_s * 0.28, capstyle="round", zorder=zorder_base + 0.2)
        ax.add_collection(lc_sh)
        ax.add_collection(lc_bd)
        ax.add_collection(lc_hi)

    # Atoms sorted back-to-front
    order_a = np.argsort(-py)
    px_s, py_s = px[order_a], py[order_a]
    sub_s = subs[order_a]
    sc_s = atom_scale[order_a]
    al_s = alphas[order_a]

    for sub_val, key in ((0, "atom_a"), (1, "atom_b")):
        m = sub_s == sub_val
        if not np.any(m):
            continue
        sh, ba, hi, sp = theme[key]
        xx, yy, ss, aa = px_s[m], py_s[m], sc_s[m], al_s[m]
        sz = base_atom_size * (ss ** 1.85)
        r_off = 0.00145 * np.sqrt(base_atom_size / 36.0) * ss

        def _rgba(hex_c, mult_a=1.0):
            arr = np.zeros((len(xx), 4), dtype=float)
            arr[:, :3] = _hex_to_rgb(hex_c)
            arr[:, 3] = np.clip(aa * mult_a, 0.0, 1.0)
            return arr

        # 1) dark rim shadow
        ax.scatter(xx, yy, s=sz * 1.18, c=_rgba(sh, 0.95), linewidths=0, zorder=zorder_base + 0.5)
        # 2) base sphere body
        ax.scatter(xx - r_off * 0.14, yy + r_off * 0.14, s=sz * 0.92,
                   c=_rgba(ba, 0.99), linewidths=0, zorder=zorder_base + 0.6)
        # 3) diffuse highlight crescent
        ax.scatter(xx - r_off * 0.45, yy + r_off * 0.48, s=sz * 0.42,
                   c=_rgba(hi, 0.78), linewidths=0, zorder=zorder_base + 0.7)
        # 4) specular pinpoint
        ax.scatter(xx - r_off * 0.70, yy + r_off * 0.75, s=sz * 0.11,
                   c=_rgba(sp, 0.90), linewidths=0, zorder=zorder_base + 0.8)


def _draw_3d_slab(ax, corners_xy, face_color, edge_color, thickness=0.0085,
                  alpha_top=0.46, alpha_side=0.58, zorder=5):
    """Draw a thin 3D translucent acrylic highlight slab from 4 (bl, br, tr, tl) corners."""
    bl, br, tr, tl = corners_xy
    # Front face
    front = [bl, br, (br[0], br[1] - thickness), (bl[0], bl[1] - thickness)]
    ax.add_patch(Polygon(front, closed=True, facecolor=_mix(face_color, "#1E2230", 0.16),
                         edgecolor=edge_color, linewidth=0.45, alpha=alpha_side, zorder=zorder))
    # Top face
    ax.add_patch(Polygon([bl, br, tr, tl], closed=True, facecolor=face_color,
                         edgecolor=edge_color, linewidth=0.55, alpha=alpha_top, zorder=zorder + 0.1))


def _draw_panel_a(ax, theme):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.625, 1.00)
    ax.axis("off")

    # Panel label
    ax.text(0.008, 0.985, "a", fontsize=14, fontweight="bold", va="top", ha="left", color="#111111")

    # Top classification brackets (clean separation between JGNR and ZGNR)
    by = 0.974
    ax.annotate("", xy=(0.088, by), xytext=(0.718, by),
                arrowprops=dict(arrowstyle="<|-|>,head_length=0.45,head_width=0.22",
                                color="#1A1A1A", lw=0.90))
    ax.plot([0.088, 0.088], [by - 0.011, by + 0.011], color="#1A1A1A", lw=0.90)
    ax.plot([0.726, 0.726], [by - 0.011, by + 0.011], color="#1A1A1A", lw=0.90)
    ax.text(0.405, by, " 阶梯边界带 ", fontsize=10.2, ha="center", va="center",
            color="#111111", bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=1.5))

    ax.annotate("", xy=(0.734, by), xytext=(0.958, by),
                arrowprops=dict(arrowstyle="<|-|>,head_length=0.42,head_width=0.20",
                                color="#1A1A1A", lw=0.90))
    ax.plot([0.958, 0.958], [by - 0.011, by + 0.011], color="#1A1A1A", lw=0.90)
    ax.text(0.846, by, " 锯齿边界带 ", fontsize=10.2, ha="center", va="center",
            color="#111111", bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=1.5))

    ribbon_specs = [
        ("m1",   0.130, 0, (0.16, 0.30), "dn", "dn", 4, 6),
        ("m2",   0.372, 1, (0.17, 0.36), None, "dn", 0, 6),
        ("m3",   0.625, 2, (0.17, 0.40), "up", "dn", 4, 6),
        ("zgnr", 0.875, 3, (0.24, 0.32), "up", "dn", 6, 6),
    ]

    for kind, xc, slab_idx, (v0, v1), left_spin, right_spin, n_left, n_right in ribbon_specs:
        pts, subs, edges, (umin, umax, vmin, vmax) = _build_panel_a_ribbon(kind, n_periods=11, a=1.0)
        vn = (pts[:, 1] - vmin) / max(vmax - vmin, 1e-6)
        px, py, sc = _project_panel_a(pts[:, 0], vn, x_center=xc, cam_x=0.50,
                                      y_bot=0.692, y_top=0.952, scale_x=0.0172, persp=0.30)

        # Gentle white fade at very top of ribbon
        alphas = np.clip((0.952 - py) / 0.028, 0.12, 1.0)
        alphas = np.where(vn < 0.01, 0.88, alphas)

        # Faint background underlay tint along entire ribbon for m1/m2
        if slab_idx in (0, 1):
            ul_pad, ur_pad = umin - 0.8, umax + 0.8
            bl_b = _project_panel_a(ul_pad, 0.0, xc, 0.50, 0.692, 0.952, 0.0172, 0.30)[:2]
            br_b = _project_panel_a(ur_pad, 0.0, xc, 0.50, 0.692, 0.952, 0.0172, 0.30)[:2]
            tr_b = _project_panel_a(ur_pad, 0.96, xc, 0.50, 0.692, 0.952, 0.0172, 0.30)[:2]
            tl_b = _project_panel_a(ul_pad, 0.96, xc, 0.50, 0.692, 0.952, 0.0172, 0.30)[:2]
            ax.add_patch(Polygon([bl_b, br_b, tr_b, tl_b], closed=True,
                                 facecolor=theme["slab_faint"][0], edgecolor="none",
                                 alpha=0.35, zorder=2))

        # Highlight translucent 3D slab for unit cell
        ul_s = umin - (1.85 if kind != "zgnr" else 0.75)
        ur_s = umax + 0.75
        corners = [
            _project_panel_a(ul_s, v0, xc, 0.50, 0.692, 0.952, 0.0172, 0.30)[:2],
            _project_panel_a(ur_s, v0, xc, 0.50, 0.692, 0.952, 0.0172, 0.30)[:2],
            _project_panel_a(ur_s, v1, xc, 0.50, 0.692, 0.952, 0.0172, 0.30)[:2],
            _project_panel_a(ul_s, v1, xc, 0.50, 0.692, 0.952, 0.0172, 0.30)[:2],
        ]
        _draw_3d_slab(ax, corners, theme["slabs"][slab_idx], theme["slab_edges"][slab_idx],
                      thickness=0.0072, alpha_top=0.46, alpha_side=0.56, zorder=4)

        # Draw 3D honeycomb lattice
        _draw_lattice_3d(ax, px, py, subs, edges, sc, theme,
                         base_atom_size=44.0, base_bond_lw=1.95, zorder_base=10, alphas=alphas)

        # Subtle sheen over unit cell slab so atoms sit inside translucent plate
        ax.add_patch(Polygon(corners, closed=True, facecolor=theme["slabs"][slab_idx],
                             edgecolor="none", alpha=0.11, zorder=13))

        # Spin arrows along right zigzag edge (all pink/magenta DOWN)
        if right_spin is not None:
            r_color = theme["spin_dn"] if right_spin == "dn" else theme["spin_up"]
            vs_r = np.linspace(0.06, 0.89, n_right)
            for vv in vs_r:
                ax_p, ay_p, asc = _project_panel_a(umax + 2.05, vv, xc, 0.50, 0.692, 0.952, 0.0172, 0.30)
                tilt = (xc - 0.50) * (-11.0)
                _draw_spin_arrow(ax, ax_p, ay_p, right_spin, r_color,
                                 height=0.039 * asc, width=0.0085 * asc,
                                 tilt_deg=tilt, zorder=22, ring=True)

        # Spin arrows along left edge
        if left_spin is not None:
            l_color = theme["spin_dn"] if left_spin == "dn" else theme["spin_up"]
            if n_left == 4:
                vs_l = np.linspace(0.07, 0.86, 4)
            else:
                vs_l = np.linspace(0.06, 0.89, n_left)
            for vv in vs_l:
                u_off = umin - (2.85 if kind != "zgnr" else 1.95)
                ax_p, ay_p, asc = _project_panel_a(u_off, vv, xc, 0.50, 0.692, 0.952, 0.0172, 0.30)
                tilt = (xc - 0.50) * (-10.0)
                _draw_spin_arrow(ax, ax_p, ay_p, left_spin, l_color,
                                 height=0.039 * asc, width=0.0085 * asc,
                                 tilt_deg=tilt, zorder=22, ring=True)

    # Bottom formulas aligned strictly beneath each ribbon edge
    eq_y = 0.660
    eq_items = [
        (0.068, r"$Z_{\mathrm{TDZ}} = -\frac{1}{3}L$"),
        (0.205, r"$Z_{\mathrm{zig}} = \frac{2}{3}L$"),
        (0.308, r"$Z_{\mathrm{TDZ}} = 0$"),
        (0.432, r"$Z_{\mathrm{zig}} = L$"),
        (0.562, r"$Z_{\mathrm{TDZ}} = \frac{1}{3}L$"),
        (0.692, r"$Z_{\mathrm{zig}} = \frac{4}{3}L$"),
        (0.818, r"$Z_{\mathrm{zig}} = \frac{1}{3}L$"),
        (0.950, r"$Z_{\mathrm{zig}} = \frac{1}{3}L$"),
    ]
    for ex, txt in eq_items:
        ax.text(ex, eq_y, txt, fontsize=10.6, ha="center", va="center", color="#111111")

    # Soft white top gradient fade veil
    grad_y = np.linspace(0.935, 0.962, 40)
    grad_img = np.ones((40, 2, 4), dtype=float)
    grad_img[:, :, 3] = np.linspace(0.0, 1.0, 40)[:, None]
    ax.imshow(grad_img, extent=[0.0, 1.0, grad_y[0], grad_y[-1]],
              origin="lower", aspect="auto", zorder=30)


def _draw_panel_b(ax, theme):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.34, 0.625)
    ax.axis("off")

    ax.text(0.008, 0.618, "b", fontsize=14, fontweight="bold", va="top", ha="left", color="#111111")

    # Build horizontal ribbon with true regular-hexagon proportions (~23 zigzag periods wide)
    a = 1.0
    pts_raw, subs = _generate_honeycomb_atoms(-2, 4, 0, 23, a=a)
    x_raw = pts_raw[:, 1]
    y_raw = -pts_raw[:, 0]  # top edge = highest y_raw

    x_min_r, x_max_r = x_raw.min(), x_raw.max()
    xn = (x_raw - x_min_r) / (x_max_r - x_min_r)

    # Top straight zigzag edge; bottom edge steps down at m=1, m=2, m=3
    y_top_cut = 3.2
    y_bot_cut = np.where(
        xn < 0.055, -2.5,
        np.where(xn < 0.305, -3.5,
                 np.where(xn < 0.560, -5.0, -6.5)))
    keep = (y_raw <= y_top_cut + 0.1) & (y_raw >= y_bot_cut - 0.1) & (xn >= -0.01) & (xn <= 1.01)
    pts_2d = np.column_stack([x_raw, y_raw])
    pts_k, subs_k, edges = _prune_and_bond(pts_2d[keep], subs[keep], a=a, prune_deg1=True, min_keep_deg=2)

    # Project onto panel b with isotropic display scaling for crisp regular hexagons
    # panel_b width = 10.265 in, height = 2.85 in -> 1 y_data = 10.0 in, 1 x_data = 10.265 in
    px = (pts_k[:, 0] - x_min_r) / (x_max_r - x_min_r)
    in_per_unit = 10.265 / max(x_max_r - x_min_r, 1e-6)
    y_top_data = 0.576
    py = y_top_data - (y_top_cut - pts_k[:, 1]) * (in_per_unit / 10.0) * 0.62
    yn = (py - py.min()) / max(py.max() - py.min(), 1e-6)
    sc = 0.86 + 0.18 * (1.0 - yn)

    # Soft horizontal fade on far left and far right edges
    fade_l = np.clip((px - 0.005) / 0.045, 0.0, 1.0)
    fade_r = np.clip((0.995 - px) / 0.045, 0.0, 1.0)
    haze = 1.0 - 0.85 * np.exp(-0.5 * ((px - 0.822) / 0.025) ** 2)
    alphas = np.minimum(fade_l, fade_r) * haze

    # Four colored translucent highlight slabs hugging exact lattice bounds in each region
    slab_specs = [
        (0.036, 0.118, 0),
        (0.285, 0.405, 1),
        (0.548, 0.696, 2),
        (0.698, 0.960, 3),
    ]
    slab_boxes = []
    for sx0, sx1, idx in slab_specs:
        in_x = (px >= sx0) & (px <= sx1)
        sy0 = float(py[in_x].min()) - 0.009 if np.any(in_x) else 0.445
        sy1 = float(py[in_x].max()) + 0.009 if np.any(in_x) else 0.585
        slab_boxes.append((sx0, sx1, sy0, sy1, idx))
        corners = [(sx0, sy0), (sx1, sy0), (sx1, sy1), (sx0, sy1)]
        _draw_3d_slab(ax, corners, theme["slabs"][idx], theme["slab_edges"][idx],
                      thickness=0.0065, alpha_top=0.42, alpha_side=0.52, zorder=4)

    # Draw 3D honeycomb lattice across full width
    _draw_lattice_3d(ax, px, py, subs_k, edges, sc, theme,
                     base_atom_size=74.0, base_bond_lw=2.55, zorder_base=10, alphas=alphas)

    # Subtle translucent front sheen over slabs
    for sx0, sx1, sy0, sy1, idx in slab_boxes:
        ax.add_patch(Polygon([(sx0, sy0), (sx1, sy0), (sx1, sy1), (sx0, sy1)],
                             closed=True, facecolor=theme["slabs"][idx],
                             edgecolor="none", alpha=0.11, zorder=13))

    # White soft break fog over yellow m->inf region (matching Nature figure)
    y_fog_lo = min(b[2] for b in slab_boxes) - 0.02
    y_fog_hi = max(b[3] for b in slab_boxes) + 0.012
    fog_x = np.linspace(0.75, 0.90, 120)
    fog_a = 0.88 * np.exp(-0.5 * ((fog_x - 0.822) / 0.026) ** 2)
    fog_img = np.ones((2, 120, 4), dtype=float)
    fog_img[:, :, 3] = fog_a[None, :]
    ax.imshow(fog_img, extent=[fog_x[0], fog_x[-1], y_fog_lo, y_fog_hi],
              origin="lower", aspect="auto", zorder=18)

    # Far left/right gentle white veil fade
    for x0, x1, rev in ((0.0, 0.048, True), (0.952, 1.0, False)):
        fx = np.linspace(0.0, 1.0, 30)
        fa = (1.0 - fx) ** 1.6 if rev else fx ** 1.6
        v_img = np.ones((2, 30, 4), dtype=float)
        v_img[:, :, 3] = fa[None, :]
        ax.imshow(v_img, extent=[x0, x1, y_fog_lo - 0.005, y_fog_hi + 0.005],
                  origin="lower", aspect="auto", zorder=19)

    # Bottom measurement arrows & labels: m = 1, m = 2, m = 3, m -> inf
    def _dim_bracket(x0, x1, y, label):
        ax.plot([x0, x0], [y - 0.011, y + 0.011], color="#1A1A1A", lw=0.85)
        ax.plot([x1, x1], [y - 0.011, y + 0.011], color="#1A1A1A", lw=0.85)
        ax.annotate("", xy=(x0, y), xytext=(x1, y),
                    arrowprops=dict(arrowstyle="<|-|>,head_length=0.35,head_width=0.18",
                                    color="#1A1A1A", lw=0.8))
        ax.text(0.5 * (x0 + x1), y, f" {label} ", fontsize=9.8, ha="center", va="center",
                color="#111111", bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=1.2))

    _dim_bracket(0.036, 0.112, 0.408, r"$m = 1$")
    _dim_bracket(0.290, 0.402, 0.408, r"$m = 2$")
    _dim_bracket(0.554, 0.692, 0.408, r"$m = 3$")
    _dim_bracket(0.703, 0.960, 0.408, r"$m \to \infty$")

    # ΔN = 1 annotations centered beneath each stepped slab
    for dx, txt in ((0.074, r"$\Delta N = 1$"), (0.346, r"$\Delta N = 1$"), (0.623, r"$\Delta N = 1$")):
        ax.text(dx, 0.371, txt, fontsize=9.6, ha="center", va="center", color="#3A3A3A")


def _draw_glossy_marker(ax, x, y, triplet, size=76.0, zorder=15):
    sh, ba, hi, sp = triplet
    ax.scatter([x], [y], s=size * 1.12, color=sh, linewidths=0, zorder=zorder)
    ax.scatter([x], [y], s=size * 0.92, color=ba, linewidths=0, zorder=zorder + 0.1)
    # Offset specular dot in data coords via points offset transform
    ax.scatter([x], [y], s=size * 0.36, color=hi, linewidths=0, zorder=zorder + 0.2,
               transform=ax.transData + matplotlib.transforms.ScaledTranslation(
                   -1.1 / 72.0, 1.1 / 72.0, ax.figure.dpi_scale_trans))
    ax.scatter([x], [y], s=size * 0.10, color=sp, linewidths=0, zorder=zorder + 0.3,
               transform=ax.transData + matplotlib.transforms.ScaledTranslation(
                   -1.6 / 72.0, 1.6 / 72.0, ax.figure.dpi_scale_trans))


def _draw_panel_c(ax, fig, theme):
    fig.text(0.008, 0.340, "c", fontsize=14, fontweight="bold", va="top", ha="left", color="#111111")

    m_vals = np.array([1, 2, 3, 4, 5, 6], dtype=float)
    r_vals = (2.0 - m_vals) / (m_vals + 1.0)  # Exact formula R = -Z_TDZ / Z_zig = (2-m)/(m+1)
    x_inf = 6.62
    r_inf = -1.0

    ax.set_xlim(0.5, 7.02)
    ax.set_ylim(-1.10, 0.72)

    # Dashed reference line at R = 0
    ax.axhline(0.0, color="#808080", linestyle="--", linewidth=0.95, zorder=2)

    # Line connecting m = 1..6
    ax.plot(m_vals, r_vals, color="#111111", linewidth=1.65, zorder=5)

    # Light-blue square highlight box around m = 2 transition point
    ax.scatter([2.0], [0.0], s=260, marker="s", facecolors="none",
               edgecolors=theme["box"], linewidths=2.0, zorder=6)

    # Glossy 3D markers
    for m, r in zip(m_vals, r_vals):
        trip = theme["fm"] if m <= 2 else theme["fi"]
        _draw_glossy_marker(ax, m, r, trip, size=78.0, zorder=8)
    _draw_glossy_marker(ax, x_inf, r_inf, theme["af"], size=78.0, zorder=8)

    # Axes spines, ticks, labels
    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_color("#1A1A1A")
        ax.spines[sp].set_linewidth(0.8)

    ax.set_xticks([1, 2, 3, 4, 5, 6, x_inf])
    ax.set_xticklabels(["1", "2", "3", "4", "5", "6", r"$\infty$"], fontsize=9.8)
    ax.set_yticks([0.6, 0.4, 0.2, 0.0, -0.2, -0.4, -0.6, -0.8, -1.0])
    ax.set_yticks(np.arange(-1.0, 0.65, 0.1), minor=True)
    ax.tick_params(axis="both", which="major", labelsize=9.5, length=4.2, width=0.8, direction="out")
    ax.tick_params(axis="y", which="minor", length=2.2, width=0.6, direction="out")

    ax.set_xlabel(r"$m$", fontsize=11.0, labelpad=2.5)
    ax.set_ylabel(r"$R$", fontsize=11.0, labelpad=4.0)

    # Axis break double-slash markers '//' on bottom and top spines between 6 and ∞
    bx = 6.32
    d_x = 0.055
    d_y = 0.025
    for y_sp in (0.0, 1.0):
        trans = ax.get_xaxis_transform()
        ax.plot([bx - d_x * 0.4, bx + d_x * 0.4], [y_sp, y_sp], color="#FFFFFF",
                lw=3.2, transform=trans, clip_on=False, zorder=11)
        ax.plot([bx - d_x, bx + d_x * 0.15], [y_sp - d_y, y_sp + d_y], color="#1A1A1A",
                lw=0.95, transform=trans, clip_on=False, zorder=12)
        ax.plot([bx - d_x * 0.15, bx + d_x], [y_sp - d_y, y_sp + d_y], color="#1A1A1A",
                lw=0.95, transform=trans, clip_on=False, zorder=12)

    # Formulas inside panel c (larger crisp Nature typography)
    ax.text(3.48, 0.46, r"$Z_{\mathrm{TDZ}} = \frac{m - 2}{3}L$", fontsize=12.4,
            ha="center", va="center", color="#111111")
    ax.text(3.48, 0.18, r"$Z_{\mathrm{zig}} = \frac{m + 1}{3}L$", fontsize=12.4,
            ha="center", va="center", color="#111111")
    ax.text(1.75, -0.68, r"$R = -\frac{Z_{\mathrm{TDZ}}}{Z_{\mathrm{zig}}}$", fontsize=12.4,
            ha="center", va="center", color="#111111")

    # Legend with glossy bead markers
    leg_items = [
        (theme["fm"], "铁磁态"),
        (theme["fi"], "亚铁磁态"),
        (theme["af"], "反铁磁态"),
    ]
    y_leg = [0.51, 0.34, 0.17]
    for (trip, label), yl in zip(leg_items, y_leg):
        _draw_glossy_marker(ax, 5.08, yl, trip, size=74.0, zorder=12)
        ax.text(5.26, yl, label, fontsize=10.8, ha="left", va="center", color="#111111")


def _draw_half_paraboloid(ax, x_center, y_ef, side, is_upper, color,
                          width=0.062, height=0.115, gap=0.015, zorder=5):
    """
    Render a smooth 3D-shaded translucent half-paraboloid band lobe.
    side in {'left', 'right'}, is_upper in {True, False}.
    """
    ny, nx = 96, 64
    sgn_x = -1.0 if side == "left" else 1.0
    sgn_y = 1.0 if is_upper else -1.0

    # Local normalized image grid
    u = np.linspace(0.0, 1.0, nx)
    v = np.linspace(0.0, 1.0, ny)
    uu, vv = np.meshgrid(u, v)

    # Paraboloid silhouette width at vertical fraction vv (0 near EF, 1 at rim)
    prof = np.sqrt(np.clip(vv, 0.0, 1.0)) * 0.94 + 0.06 * vv
    mask = uu <= prof
    # Normalized horizontal coordinate on curved front surface (0 at axis, 1 at rim)
    rho = np.clip(uu / np.maximum(prof, 1e-4), 0.0, 1.0)
    # Soft pastel glass-bowl shading: airy bright center, gently tinted outer rim
    base_rgb = _hex_to_rgb(color)
    hi_rgb = np.clip(base_rgb * 0.38 + 0.62, 0.0, 1.0)
    rim_rgb = np.clip(base_rgb * 0.88 + 0.06, 0.0, 1.0)

    img = np.zeros((ny, nx, 4), dtype=float)
    mix_t = np.clip(0.20 + 0.72 * (rho ** 1.35), 0.0, 1.0)
    rgb = hi_rgb[None, None, :] * (1.0 - mix_t[:, :, None]) + rim_rgb[None, None, :] * mix_t[:, :, None]
    # Slight vertical gradient richer near the open rim
    v_shade = 0.96 + 0.04 * vv
    img[:, :, :3] = np.clip(rgb * v_shade[:, :, None], 0.0, 1.0)
    alpha = np.where(mask, 0.24 + 0.34 * (rho ** 1.5) + 0.14 * vv, 0.0)
    alpha *= np.clip(vv / 0.16, 0.0, 1.0) ** 0.65
    img[:, :, 3] = np.clip(alpha, 0.0, 0.72)

    # Flip horizontally / vertically according to quadrant
    if side == "left":
        img = img[:, ::-1, :]
        x0, x1 = x_center - width, x_center
    else:
        x0, x1 = x_center, x_center + width
    if is_upper:
        y0, y1 = y_ef + gap, y_ef + gap + height
    else:
        img = img[::-1, :, :]
        y0, y1 = y_ef - gap - height, y_ef - gap

    ax.imshow(img, extent=[x0, x1, y0, y1], origin="lower", aspect="auto", zorder=zorder)

    # Draw subtle curved elliptical rim cap at open edge
    y_rim = y_ef + gap + height if is_upper else y_ef - gap - height
    theta = np.linspace(-np.pi / 2.0, np.pi / 2.0, 60)
    ex = x_center + sgn_x * width * np.cos(theta)
    ey = y_rim + 0.0085 * np.sin(theta) * (1.0 if is_upper else -1.0)
    ax.plot(ex, ey, color=_mix(color, "#FFFFFF", 0.50), lw=0.75, alpha=0.55, zorder=zorder + 0.2)
    # Very faint rim fill
    cap_pts = np.column_stack([ex, ey])
    ax.add_patch(Polygon(cap_pts, closed=True, facecolor=_mix(color, "#FFFFFF", 0.65),
                         edgecolor="none", alpha=0.22, zorder=zorder + 0.1))


def _draw_panel_d(ax, theme):
    ax.set_xlim(0.515, 1.00)
    ax.set_ylim(0.015, 0.345)
    ax.axis("off")

    ax.text(0.525, 0.340, "d", fontsize=14, fontweight="bold", va="top", ha="left", color="#111111")

    y_ef = 0.152
    x_l = 0.642
    x_r = 0.900

    # --- Left diagram: ZGNR (m -> inf) ---
    ax.text(x_l, 0.312, "锯齿边界带", fontsize=9.8, ha="center", va="center", color="#111111")
    ax.text(x_l, 0.285, r"$m \to \infty$", fontsize=9.6, ha="center", va="center", color="#111111")

    # Four half-paraboloids
    _draw_half_paraboloid(ax, x_l, y_ef, "left", True, theme["band_pink"], zorder=5)
    _draw_half_paraboloid(ax, x_l, y_ef, "right", True, theme["band_blue"], zorder=5)
    _draw_half_paraboloid(ax, x_l, y_ef, "left", False, theme["band_blue"], zorder=5)
    _draw_half_paraboloid(ax, x_l, y_ef, "right", False, theme["band_pink"], zorder=5)

    # Vertical arrow axis & EF dashed line
    ax.annotate("", xy=(x_l, 0.275), xytext=(x_l, 0.032),
                arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.20",
                                color="#1A1A1A", lw=0.95), zorder=15)
    ax.plot([x_l - 0.068, x_l + 0.068], [y_ef, y_ef], color="#1A1A1A",
            linestyle=(0, (5.5, 4.0)), lw=1.6, zorder=16)
    ax.text(x_l - 0.074, y_ef, r"$E_{\mathrm{F}}$", fontsize=10.5, ha="right", va="center", color="#111111")

    # Spin arrows inside each quadrant
    _draw_spin_arrow(ax, x_l - 0.020, y_ef + 0.068, "dn", theme["spin_dn"],
                     height=0.048, width=0.010, zorder=12, ring=True, alpha=0.95)
    _draw_spin_arrow(ax, x_l + 0.020, y_ef + 0.068, "up", theme["spin_up"],
                     height=0.048, width=0.010, zorder=12, ring=True, alpha=0.95)
    _draw_spin_arrow(ax, x_l - 0.020, y_ef - 0.068, "up", theme["spin_up"],
                     height=0.048, width=0.010, zorder=12, ring=True, alpha=0.95)
    _draw_spin_arrow(ax, x_l + 0.020, y_ef - 0.068, "dn", theme["spin_dn"],
                     height=0.048, width=0.010, zorder=12, ring=True, alpha=0.95)

    ax.text(x_l - 0.048, 0.032, "左边界", fontsize=9.8, ha="center", va="center", color="#111111")
    ax.text(x_l + 0.048, 0.032, "右边界", fontsize=9.8, ha="center", va="center", color="#111111")

    # --- Transition cyan arrow between left and right diagrams ---
    ax.annotate("", xy=(0.808, y_ef), xytext=(0.746, y_ef),
                arrowprops=dict(arrowstyle="-|>,head_length=0.50,head_width=0.22",
                                color=theme["arrow"], lw=1.35), zorder=16)

    # --- Right diagram: JGNR (m = 2) ---
    ax.text(x_r, 0.312, "阶梯边界带", fontsize=9.8, ha="center", va="center", color="#111111")
    ax.text(x_r, 0.285, r"$m = 2$", fontsize=9.6, ha="center", va="center", color="#111111")

    # Only right half-paraboloids exist (half-metallic single-edge state)
    _draw_half_paraboloid(ax, x_r, y_ef, "right", True, theme["band_blue"], zorder=5)
    _draw_half_paraboloid(ax, x_r, y_ef, "right", False, theme["band_pink"], zorder=5)

    ax.annotate("", xy=(x_r, 0.275), xytext=(x_r, 0.032),
                arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.20",
                                color="#1A1A1A", lw=0.95), zorder=15)
    ax.plot([x_r - 0.068, x_r + 0.068], [y_ef, y_ef], color="#1A1A1A",
            linestyle=(0, (5.5, 4.0)), lw=1.6, zorder=16)

    _draw_spin_arrow(ax, x_r + 0.020, y_ef + 0.068, "up", theme["spin_up"],
                     height=0.048, width=0.010, zorder=12, ring=True, alpha=0.95)
    _draw_spin_arrow(ax, x_r + 0.020, y_ef - 0.068, "dn", theme["spin_dn"],
                     height=0.048, width=0.010, zorder=12, ring=True, alpha=0.95)

    ax.text(x_r - 0.048, 0.032, "左边界", fontsize=9.8, ha="center", va="center", color="#111111")
    ax.text(x_r + 0.048, 0.032, "右边界", fontsize=9.8, ha="center", va="center", color="#111111")


def main():
    theme = _build_theme()

    # Exact reference aspect ratio 2167 x 2111 -> AR = 1.0265
    fig = plt.figure(figsize=(10.265, 10.0), facecolor="#FFFFFF")

    # Invisible full-canvas corner anchor axes so bbox_inches="tight" locks AR precisely
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.axis("off")
    ax_anchor.scatter([0.002, 0.998], [0.002, 0.998], s=1.0, color="#FEFEFE",
                      linewidths=0, zorder=0)

    # Panel a (top row)
    ax_a = fig.add_axes([0.0, 0.625, 1.0, 0.375])
    _draw_panel_a(ax_a, theme)

    # Panel b (middle row)
    ax_b = fig.add_axes([0.0, 0.340, 1.0, 0.285])
    _draw_panel_b(ax_b, theme)

    # Panel c (bottom-left data plot)
    ax_c = fig.add_axes([0.072, 0.048, 0.432, 0.278])
    _draw_panel_c(ax_c, fig, theme)

    # Panel d (bottom-right conceptual 3D band diagrams)
    ax_d = fig.add_axes([0.515, 0.015, 0.485, 0.330])
    _draw_panel_d(ax_d, theme)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
