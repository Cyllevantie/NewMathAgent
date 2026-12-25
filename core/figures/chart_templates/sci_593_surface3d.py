import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.collections import PolyCollection, LineCollection
from matplotlib.patches import FancyArrowPatch, Rectangle
import matplotlib.patheffects as pe
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h):
    return np.array(mcolors.to_rgb(h), dtype=float)


def _resolve_theme():
    """Return theme dictionary matching original by default, or recolored via env hooks."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or custom_env or cmap_env)

    if not recolor:
        # Exact reference palette from lib1_04242_p01.png
        upper_cmap = mcolors.LinearSegmentedColormap.from_list(
            "ref_upper",
            ["#F5C29E", "#E68362", "#C94E46", "#A32226", "#660E14"],
        )
        lower_cmap = mcolors.LinearSegmentedColormap.from_list(
            "ref_lower",
            ["#124570", "#2A6B9C", "#548EB5", "#86BDD9", "#C5E3F2"],
        )
        return {
            "recolor": False,
            "upper_cmap": upper_cmap,
            "lower_cmap": lower_cmap,
            "atom_a": "#B43734",
            "atom_a_hi": "#F8D8D6",
            "atom_a_dk": "#4A1111",
            "atom_b": "#3472A8",
            "atom_b_hi": "#D4ECFC",
            "atom_b_dk": "#15324D",
            "bond": "#4C4852",
            "bond_hi": "#9E9AA4",
            "pulse_pos": "#EA1616",
            "pulse_neg": "#18C5E0",
            "pulse_mid": "#7C6F74",
            "elec_glow": "#0DAEF8",
            "hole_glow": "#F51818",
            "k_text": "#B01A1A",
            "mesh_edge": "#1E191C",
        }

    pal = get_palette("auto")
    if cmap_env:
        base_cmap = plt.get_cmap(cmap_env)
        upper_cmap = mcolors.LinearSegmentedColormap.from_list(
            "rc_upper", [base_cmap(x) for x in np.linspace(0.56, 0.99, 9)]
        )
        lower_cmap = mcolors.LinearSegmentedColormap.from_list(
            "rc_lower", [base_cmap(x) for x in np.linspace(0.02, 0.44, 9)]
        )
        c_pos = mcolors.to_hex(base_cmap(0.92))
        c_neg = mcolors.to_hex(base_cmap(0.16))
        c_mid = mcolors.to_hex(base_cmap(0.50))
        atom_a = mcolors.to_hex(base_cmap(0.84))
        atom_b = mcolors.to_hex(base_cmap(0.22))
        elec = mcolors.to_hex(base_cmap(0.32))
        hole = mcolors.to_hex(base_cmap(0.94))
        k_txt = mcolors.to_hex(base_cmap(0.12))
    else:
        c_a = _hex_to_rgb(pal[0])
        c_b = _hex_to_rgb(pal[1 % len(pal)])
        c_c = _hex_to_rgb(pal[2 % len(pal)])
        c_d = _hex_to_rgb(pal[3 % len(pal)])
        upper_cmap = mcolors.LinearSegmentedColormap.from_list(
            "rc_upper", [np.clip(c_a * 1.25 + 0.25, 0, 1), c_a, c_a * 0.45]
        )
        lower_cmap = mcolors.LinearSegmentedColormap.from_list(
            "rc_lower", [c_d * 0.45, c_b, np.clip(c_b * 1.15 + 0.28, 0, 1)]
        )
        c_pos = pal[0]
        c_neg = pal[1 % len(pal)]
        c_mid = pal[2 % len(pal)]
        atom_a = pal[2 % len(pal)]
        atom_b = pal[3 % len(pal)]
        elec = pal[1 % len(pal)]
        hole = pal[0]
        k_txt = mcolors.to_hex(np.clip(c_c * 0.7, 0, 1))

    rgb_a = _hex_to_rgb(atom_a)
    rgb_b = _hex_to_rgb(atom_b)
    return {
        "recolor": True,
        "upper_cmap": upper_cmap,
        "lower_cmap": lower_cmap,
        "atom_a": atom_a,
        "atom_a_hi": mcolors.to_hex(np.clip(rgb_a * 0.4 + 0.6, 0, 1)),
        "atom_a_dk": mcolors.to_hex(rgb_a * 0.35),
        "atom_b": atom_b,
        "atom_b_hi": mcolors.to_hex(np.clip(rgb_b * 0.4 + 0.6, 0, 1)),
        "atom_b_dk": mcolors.to_hex(rgb_b * 0.35),
        "bond": "#4C5058",
        "bond_hi": "#969AA2",
        "pulse_pos": c_pos,
        "pulse_neg": c_neg,
        "pulse_mid": c_mid,
        "elec_glow": elec,
        "hole_glow": hole,
        "k_text": k_txt,
        "mesh_edge": "#1A1E24",
    }


def _make_sphere_sprite(base_hex, hi_hex, dk_hex, size=64):
    """Create a glossy shaded RGBA sphere image sprite."""
    y, x = np.mgrid[-1:1:complex(size), -1:1:complex(size)]
    r2 = x**2 + y**2
    mask = r2 <= 1.0
    z = np.zeros_like(x)
    z[mask] = np.sqrt(np.clip(1.0 - r2[mask], 0.0, 1.0))

    light = np.array([-0.42, -0.45, 0.79])
    light /= np.linalg.norm(light)
    ndotl = np.clip(x * light[0] + y * light[1] + z * light[2], 0.0, 1.0)

    # Half-vector specular highlight
    view = np.array([0.0, 0.0, 1.0])
    half = light + view
    half /= np.linalg.norm(half)
    spec = np.clip(x * half[0] + y * half[1] + z * half[2], 0.0, 1.0) ** 28

    c_base = _hex_to_rgb(base_hex)
    c_hi = _hex_to_rgb(hi_hex)
    c_dk = _hex_to_rgb(dk_hex)

    img = np.zeros((size, size, 4), dtype=float)
    # Two-tone diffuse blending
    shade = np.clip(0.18 + 0.85 * ndotl, 0.0, 1.0)
    for ch in range(3):
        col = np.where(
            shade < 0.55,
            c_dk[ch] + (c_base[ch] - c_dk[ch]) * (shade / 0.55),
            c_base[ch] + (c_hi[ch] - c_base[ch]) * ((shade - 0.55) / 0.45) * 0.45,
        )
        col = col + spec * (1.0 - col) * 0.85
        img[..., ch] = np.clip(col, 0.0, 1.0)

    # Anti-aliased edge
    r = np.sqrt(r2)
    alpha = np.clip((1.0 - r) / 0.06, 0.0, 1.0)
    img[..., 3] = alpha
    return img


def _make_glow_sprite(color_hex, size=96, core_boost=0.55):
    """Create a soft radial glow RGBA sprite for e- / h+ quasiparticles."""
    y, x = np.mgrid[-1:1:complex(size), -1:1:complex(size)]
    r = np.sqrt(x**2 + y**2)
    core = np.exp(-(r / 0.34) ** 2)
    halo = np.exp(-(r / 0.56) ** 2)
    c = _hex_to_rgb(color_hex)

    img = np.zeros((size, size, 4), dtype=float)
    for ch in range(3):
        # Slightly bright center fading to saturated color in halo
        img[..., ch] = np.clip(c[ch] + (1.0 - c[ch]) * (core ** 2.2) * core_boost, 0.0, 1.0)
    alpha = np.clip(0.95 * core + 0.55 * halo, 0.0, 1.0)
    alpha *= np.clip((1.0 - r) / 0.14, 0.0, 1.0)
    img[..., 3] = alpha
    return img


def _draw_helical_pulse(ax, p0, p1, amp_x, amp_y, n_cycles, theme, zorder_base=20,
                        n_bars=120, lw_bar=1.35, lw_env=1.1, alpha_scale=1.0,
                        phase_offset=0.0, env_center=0.47, env_width=0.25,
                        flip_colors=False, spread_ratio=0.32):
    """Draw a 3D circularly-polarized optical wave packet with red-cyan phase coloring."""
    p0 = np.asarray(p0, dtype=float)
    p1 = np.asarray(p1, dtype=float)
    d = p1 - p0
    L = np.linalg.norm(d)
    u = d / L
    # Perpendicular in 2D data coordinates (aspect=1)
    n1 = np.array([-u[1], u[0]])
    # Oblique second helical axis for 3D twisted appearance
    n2 = np.array([u[0] * spread_ratio, u[1] * spread_ratio]) * 0.55 + np.array([n1[0] * 0.28, -n1[1] * 0.32])

    c_pos = _hex_to_rgb(theme["pulse_pos"] if not flip_colors else theme["pulse_neg"])
    c_neg = _hex_to_rgb(theme["pulse_neg"] if not flip_colors else theme["pulse_pos"])
    c_mid = _hex_to_rgb(theme["pulse_mid"])

    def _phase_color(val, alpha):
        # Smoothly blend neg -> mid -> pos
        t = np.clip(val, -1.0, 1.0)
        if t >= 0:
            rgb = c_mid * (1.0 - t**0.7) + c_pos * (t**0.7)
        else:
            rgb = c_mid * (1.0 - (-t)**0.7) + c_neg * ((-t)**0.7)
        return (rgb[0], rgb[1], rgb[2], alpha)

    s_vals = np.linspace(0.0, 1.0, n_bars)
    env = np.exp(-((s_vals - env_center) / env_width) ** 2)
    # Taper softly at both endpoints
    taper = np.sin(np.pi * s_vals) ** 0.45
    env *= taper
    phi = 2.0 * np.pi * n_cycles * s_vals + phase_offset

    # Spine positions and tip positions
    spine = p0[None, :] + s_vals[:, None] * d[None, :]
    # 3D-projected helical displacement
    cx = np.cos(phi)
    sy = np.sin(phi)
    tips = spine + (env * amp_x * cx)[:, None] * n1[None, :] + (env * amp_y * sy)[:, None] * n2[None, :]

    # Slight vertical-phase color gradient matching red upper / cyan lower
    color_param = 0.72 * cx + 0.42 * sy
    color_param = np.clip(color_param, -1.0, 1.0)

    # Sort bars by sy (depth) so front lobes cleanly overlap back lobes
    order = np.argsort(sy)
    segs = []
    cols = []
    for i in order:
        a = alpha_scale * np.clip(0.32 + 0.68 * (env[i] / (env.max() + 1e-9)) ** 0.45, 0.0, 1.0)
        segs.append([spine[i], tips[i]])
        cols.append(_phase_color(color_param[i], a * 0.92))

    lc = LineCollection(segs, colors=cols, linewidths=lw_bar, capstyle="round", zorder=zorder_base)
    ax.add_collection(lc)

    # Continuous smooth spiral curve connecting tips
    s_fine = np.linspace(0.0, 1.0, 420)
    env_f = np.exp(-((s_fine - env_center) / env_width) ** 2) * (np.sin(np.pi * s_fine) ** 0.45)
    phi_f = 2.0 * np.pi * n_cycles * s_fine + phase_offset
    cx_f = np.cos(phi_f)
    sy_f = np.sin(phi_f)
    tips_f = (
        p0[None, :] + s_fine[:, None] * d[None, :]
        + (env_f * amp_x * cx_f)[:, None] * n1[None, :]
        + (env_f * amp_y * sy_f)[:, None] * n2[None, :]
    )
    cp_f = np.clip(0.72 * cx_f + 0.42 * sy_f, -1.0, 1.0)

    env_segs = np.stack([tips_f[:-1], tips_f[1:]], axis=1)
    env_cols = []
    for i in range(len(s_fine) - 1):
        a = alpha_scale * np.clip(0.38 + 0.62 * (env_f[i] / (env_f.max() + 1e-9)) ** 0.35, 0.0, 1.0)
        env_cols.append(_phase_color(cp_f[i], a * 0.95))
    lc_env = LineCollection(env_segs, colors=env_cols, linewidths=lw_env, capstyle="round", zorder=zorder_base + 0.3)
    ax.add_collection(lc_env)

    # Subtle propagation axis core line
    ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=theme["pulse_mid"], lw=0.7, alpha=0.35 * alpha_scale, zorder=zorder_base - 0.1)


def _draw_panel_a(ax, theme):
    """Draw panel a: 3D perspective honeycomb lattice + soft drop shadow + optical wave packet."""
    # Generate honeycomb lattice coordinates in 2D sheet plane (u, v)
    a0 = 1.0
    a1 = np.array([1.5 * a0, np.sqrt(3) / 2.0 * a0])
    a2 = np.array([1.5 * a0, -np.sqrt(3) / 2.0 * a0])
    basis_b = np.array([a0, 0.0])

    atoms_uv = []
    atom_types = []  # 0 = A (red, slightly larger), 1 = B (blue, slightly smaller)
    seen = {}

    def _add_atom(pos, atype):
        key = (round(float(pos[0]), 4), round(float(pos[1]), 4))
        if key not in seen:
            idx = len(atoms_uv)
            seen[key] = idx
            atoms_uv.append(pos)
            atom_types.append(atype)
        return seen[key]

    # Build a crisp wider hexagonal sheet matching ~9x6 hex rings
    for i in range(-5, 6):
        for j in range(-5, 6):
            r_a = i * a1 + j * a2
            r_b = r_a + basis_b
            if -6.6 <= r_a[0] <= 7.0 and -4.2 <= r_a[1] <= 3.9:
                _add_atom(r_a, 0)
            if -6.6 <= r_b[0] <= 7.0 and -4.2 <= r_b[1] <= 3.9:
                _add_atom(r_b, 1)

    atoms_uv = np.array(atoms_uv)
    atom_types = np.array(atom_types)

    # Center sheet
    atoms_uv -= atoms_uv.mean(axis=0)

    # Build nearest-neighbor bonds (distance ~ a0)
    bonds = []
    for i in range(len(atoms_uv)):
        for j in range(i + 1, len(atoms_uv)):
            dist = np.linalg.norm(atoms_uv[i] - atoms_uv[j])
            if 0.85 * a0 < dist < 1.15 * a0:
                bonds.append((i, j))

    # Tilt the sheet in 3D space so lower-left is closest, upper-right recedes into distance
    # Rotate in-plane first
    ang_plane = np.deg2rad(10.0)
    cp, sp = np.cos(ang_plane), np.sin(ang_plane)
    u0 = atoms_uv[:, 0] * cp - atoms_uv[:, 1] * sp
    v0 = atoms_uv[:, 0] * sp + atoms_uv[:, 1] * cp

    # Camera basis: broader sweeping oblique perspective matching original
    rx = np.deg2rad(-56.0)   # pitch back
    ry = np.deg2rad(14.0)    # roll slightly
    rz = np.deg2rad(35.0)    # orient long axis diagonally lower-left -> upper-right

    # R = Rz * Ry * Rx applied to (u0, v0, 0)
    pts3 = np.stack([u0, v0, np.zeros_like(u0)], axis=1)
    cx, sx = np.cos(rx), np.sin(rx)
    cy, sy = np.cos(ry), np.sin(ry)
    cz, sz = np.cos(rz), np.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    R = Rz @ Ry @ Rx
    p3 = pts3 @ R.T

    # Subtle perspective projection
    cam_dist = 16.5
    depth = cam_dist - p3[:, 2]
    scale = 0.062 * cam_dist / depth
    # Canvas range: x in [0, 2.791], y in [0, 1]
    center_a = np.array([0.895, 0.505])
    px = center_a[0] + p3[:, 0] * scale
    py = center_a[1] + p3[:, 1] * scale
    pz = p3[:, 2]

    # Soft blurred drop shadow beneath the lattice rendered on a low-res RGBA grid
    sx_lo, sx_hi = 0.35, 1.38
    sy_lo, sy_hi = 0.12, 0.88
    gw, gh = 260, 190
    shad = np.zeros((gh, gw), dtype=float)
    dx_sh, dy_sh = 0.016, -0.022

    def _to_grid(xv, yv):
        gx = (xv + dx_sh - sx_lo) / (sx_hi - sx_lo) * (gw - 1)
        gy = (yv + dy_sh - sy_lo) / (sy_hi - sy_lo) * (gh - 1)
        return gx, gy

    # Stamp shadow bonds
    for i, j in bonds:
        x0, y0 = _to_grid(px[i], py[i])
        x1, y1 = _to_grid(px[j], py[j])
        ts = np.linspace(0.0, 1.0, 10)
        ix = np.clip((x0 + (x1 - x0) * ts).astype(int), 0, gw - 1)
        iy = np.clip((y0 + (y1 - y0) * ts).astype(int), 0, gh - 1)
        shad[iy, ix] = np.maximum(shad[iy, ix], 0.55)
    # Stamp shadow atoms
    for i in range(len(px)):
        gx, gy = _to_grid(px[i], py[i])
        ix, iy = int(round(gx)), int(round(gy))
        r_px = 3 if atom_types[i] == 0 else 2
        for oy in range(-r_px, r_px + 1):
            for ox in range(-r_px, r_px + 1):
                if ox * ox + oy * oy <= r_px * r_px:
                    xx = np.clip(ix + ox, 0, gw - 1)
                    yy = np.clip(iy + oy, 0, gh - 1)
                    shad[yy, xx] = np.maximum(shad[yy, xx], 0.72)

    shad_blur = gaussian_filter(shad, sigma=4.2)
    shad_rgba = np.zeros((gh, gw, 4), dtype=float)
    shad_rgba[..., 0] = 0.25
    shad_rgba[..., 1] = 0.25
    shad_rgba[..., 2] = 0.28
    shad_rgba[..., 3] = np.clip(shad_blur * 0.32, 0.0, 0.30)
    ax.imshow(shad_rgba, extent=[sx_lo, sx_hi, sy_lo, sy_hi], origin="lower", aspect="equal", zorder=2, interpolation="bilinear")

    # Draw bonds sorted back-to-front with dark outer + thin bright specular highlight
    bond_depths = [0.5 * (pz[i] + pz[j]) for i, j in bonds]
    bond_order = np.argsort(bond_depths)
    segs = []
    segs_hi = []
    lws = []
    lws_hi = []
    for bi in bond_order:
        i, j = bonds[bi]
        sc_avg = 0.5 * (scale[i] + scale[j]) / 0.062
        segs.append([[px[i], py[i]], [px[j], py[j]]])
        # Slight upward perpendicular offset for glossy cylinder highlight
        dv = np.array([px[j] - px[i], py[j] - py[i]])
        ln = np.linalg.norm(dv) + 1e-9
        perp = np.array([-dv[1] / ln, dv[0] / ln])
        if perp[1] < 0:
            perp = -perp
        off = perp * 0.0018 * sc_avg
        segs_hi.append([[px[i] + off[0], py[i] + off[1]], [px[j] + off[0], py[j] + off[1]]])
        lws.append(2.35 * sc_avg)
        lws_hi.append(0.75 * sc_avg)

    ax.add_collection(LineCollection(segs, colors=theme["bond"], linewidths=lws, capstyle="round", zorder=5))
    ax.add_collection(LineCollection(segs_hi, colors=theme["bond_hi"], linewidths=lws_hi, alpha=0.55, capstyle="round", zorder=5.1))

    # Draw glossy shaded atom spheres sorted back-to-front
    sprite_a = _make_sphere_sprite(theme["atom_a"], theme["atom_a_hi"], theme["atom_a_dk"], size=64)
    sprite_b = _make_sphere_sprite(theme["atom_b"], theme["atom_b_hi"], theme["atom_b_dk"], size=64)

    atom_order = np.argsort(pz)
    for rank, i in enumerate(atom_order):
        sc_i = scale[i] / 0.062
        rad = (0.0195 if atom_types[i] == 0 else 0.0142) * sc_i
        # Draw slight vertical flattening to match the glossy ellipsoid perspective look
        ry_s = rad * (0.90 if atom_types[i] == 0 else 0.94)
        sp = sprite_a if atom_types[i] == 0 else sprite_b
        ax.imshow(
            sp,
            extent=[px[i] - rad, px[i] + rad, py[i] - ry_s, py[i] + ry_s],
            origin="upper",
            aspect="equal",
            zorder=6.0 + 0.002 * rank,
            interpolation="bilinear",
        )

    # Helical optical wave packet entering from top-left toward lattice center
    _draw_helical_pulse(
        ax,
        p0=[0.22, 0.805],
        p1=[0.84, 0.435],
        amp_x=0.145,
        amp_y=0.095,
        n_cycles=14.0,
        theme=theme,
        zorder_base=14,
        n_bars=115,
        lw_bar=2.05,
        lw_env=0.82,
        alpha_scale=0.97,
        phase_offset=0.6,
        env_center=0.45,
        env_width=0.22,
        flip_colors=False,
        spread_ratio=0.34,
    )


def _graphene_energy(kx, ky, t=1.0, gap=0.20):
    """Tight-binding honeycomb dispersion with a small gap separating conduction and valence bands."""
    # Rotated slightly so 6 Dirac points align with left (K), front (K'), right, and back-left
    theta = np.deg2rad(14.0)
    ct, st = np.cos(theta), np.sin(theta)
    u = kx * ct - ky * st
    v = kx * st + ky * ct
    arg_x = 0.5 * np.sqrt(3.0) * u
    arg_y = 0.5 * v
    g = 1.0 + 4.0 * np.cos(arg_x) * np.cos(arg_y) + 4.0 * np.cos(arg_y) ** 2
    g = np.clip(g, 0.0, None)
    e = np.sqrt(gap ** 2 + (t ** 2) * g)
    return e


def _project_3d(pts, origin, scale, azim_deg, elev_deg):
    """Orthographic + gentle perspective 3D projection to 2D canvas coordinates."""
    az = np.deg2rad(azim_deg)
    el = np.deg2rad(elev_deg)
    # Camera looks along direction from az/el toward origin
    ca, sa = np.cos(az), np.sin(az)
    ce, se = np.cos(el), np.sin(el)

    x = pts[..., 0]
    y = pts[..., 1]
    z = pts[..., 2]

    # Screen right vector: (-sin(az), cos(az), 0)
    sx = -sa * x + ca * y
    # Depth vector (toward viewer): (cos(el)*cos(az), cos(el)*sin(az), sin(el))
    depth = ce * (ca * x + sa * y) + se * z
    # Screen up vector: (-sin(el)*cos(az), -sin(el)*sin(az), cos(el))
    sy = -se * (ca * x + sa * y) + ce * z

    cam_d = 24.0
    persp = cam_d / (cam_d - depth)
    px = origin[0] + sx * scale * persp
    py = origin[1] + sy * scale * persp
    return px, py, depth


def _draw_band_surface(ax, kx, ky, z_vals, origin, scale, azim, elev, cmap,
                       vmin, vmax, edge_color, zorder_base=8.0, alpha=0.97, lw=0.35):
    """Render a 3D gridded surface via painter's-algorithm PolyCollection."""
    pts = np.stack([kx, ky, z_vals], axis=-1)
    px, py, depth = _project_3d(pts, origin, scale, azim, elev)

    ny, nx = kx.shape
    # Build quad vertices (ny-1, nx-1, 4, 2)
    q0 = np.stack([px[:-1, :-1], py[:-1, :-1]], axis=-1)
    q1 = np.stack([px[:-1, 1:], py[:-1, 1:]], axis=-1)
    q2 = np.stack([px[1:, 1:], py[1:, 1:]], axis=-1)
    q3 = np.stack([px[1:, :-1], py[1:, :-1]], axis=-1)
    quads = np.stack([q0, q1, q2, q3], axis=2).reshape(-1, 4, 2)

    q_depth = 0.25 * (depth[:-1, :-1] + depth[:-1, 1:] + depth[1:, 1:] + depth[1:, :-1]).ravel()
    q_z = 0.25 * (z_vals[:-1, :-1] + z_vals[:-1, 1:] + z_vals[1:, 1:] + z_vals[1:, :-1]).ravel()

    # Compute simple face normals for subtle top-left directional shading
    v1 = pts[:-1, 1:] - pts[:-1, :-1]
    v2 = pts[1:, :-1] - pts[:-1, :-1]
    normals = np.cross(v1, v2)
    # Orient normals upward in z for upper band or downward for lower band
    n_len = np.linalg.norm(normals, axis=-1, keepdims=True) + 1e-9
    normals = normals / n_len
    light_dir = np.array([-0.35, -0.40, 0.85])
    light_dir /= np.linalg.norm(light_dir)
    shade = np.abs(np.sum(normals * light_dir, axis=-1)).ravel()
    shade = 0.78 + 0.28 * shade

    norm_z = np.clip((q_z - vmin) / (vmax - vmin + 1e-9), 0.0, 1.0)
    face_cols = cmap(norm_z)
    face_cols[:, :3] = np.clip(face_cols[:, :3] * shade[:, None], 0.0, 1.0)
    face_cols[:, 3] = alpha

    order = np.argsort(q_depth)
    pc = PolyCollection(
        quads[order],
        facecolors=face_cols[order],
        edgecolors=edge_color,
        linewidths=lw,
        antialiased=True,
        zorder=zorder_base,
    )
    # Slightly darken mesh edges for crispness
    pc.set_edgecolor((*mcolors.to_rgb(edge_color), 0.62))
    ax.add_collection(pc)


def _draw_panel_b(ax, theme):
    """Draw panel b: 3D Dirac-cone electronic bands, axes, optical pulse, and glowing e-/h+ markers."""
    origin = np.array([2.065, 0.448])
    scale = 0.0725
    azim = 26.0
    elev = 15.0

    # Build a crisp Cartesian grid masked symmetrically to flare the 6 Dirac cone tips
    n_xy = 60
    xg = np.linspace(-4.95, 4.95, n_xy)
    yg = np.linspace(-4.95, 4.95, n_xy)
    KXc, KYc = np.meshgrid(xg, yg)
    ang_c = np.arctan2(KYc, KXc)
    rad_c = np.sqrt(KXc**2 + KYc**2)

    Ec = _graphene_energy(KXc, KYc, t=0.95, gap=0.14)
    # Wider clean band gap matching the original Nature figure
    z_gap = 0.82
    z_up_c = Ec * 0.72 + z_gap
    z_dn_c = -Ec * 0.72 - z_gap

    # Six-fold clipped domain slightly outside the Dirac points (r_K = 4.19)
    theta_rot = np.deg2rad(14.0)
    # Use a crisp hexagon/scalloped petal boundary so the flared cone tips look sharp
    valid = rad_c <= (4.95 + 0.34 * np.cos(6 * (ang_c - theta_rot)))

    # Project and draw lower band first, then e-/h+ back glows, axes, upper band, front glows
    def _draw_masked_band(z_arr, cmap, vmin, vmax, zorder_val):
        pts = np.stack([KXc, KYc, z_arr], axis=-1)
        px, py, depth = _project_3d(pts, origin, scale, azim, elev)
        quads = []
        q_depth = []
        q_z = []
        q_shade = []
        light_dir = np.array([-0.38, -0.45, 0.81])
        light_dir /= np.linalg.norm(light_dir)

        for j in range(n_xy - 1):
            for i in range(n_xy - 1):
                if valid[j, i] and valid[j, i + 1] and valid[j + 1, i + 1] and valid[j + 1, i]:
                    quads.append([
                        [px[j, i], py[j, i]],
                        [px[j, i + 1], py[j, i + 1]],
                        [px[j + 1, i + 1], py[j + 1, i + 1]],
                        [px[j + 1, i], py[j + 1, i]],
                    ])
                    q_depth.append(0.25 * (depth[j, i] + depth[j, i + 1] + depth[j + 1, i + 1] + depth[j + 1, i]))
                    q_z.append(0.25 * (z_arr[j, i] + z_arr[j, i + 1] + z_arr[j + 1, i + 1] + z_arr[j + 1, i]))
                    v1 = pts[j, i + 1] - pts[j, i]
                    v2 = pts[j + 1, i] - pts[j, i]
                    n = np.cross(v1, v2)
                    nl = np.linalg.norm(n) + 1e-9
                    sh = abs(float(np.dot(n / nl, light_dir)))
                    q_shade.append(0.80 + 0.25 * sh)

        quads = np.array(quads)
        q_depth = np.array(q_depth)
        q_z = np.array(q_z)
        q_shade = np.array(q_shade)

        norm_z = np.clip((q_z - vmin) / (vmax - vmin + 1e-9), 0.0, 1.0)
        face_cols = cmap(norm_z)
        face_cols[:, :3] = np.clip(face_cols[:, :3] * q_shade[:, None], 0.0, 1.0)
        face_cols[:, 3] = 0.98

        order = np.argsort(q_depth)
        pc = PolyCollection(
            quads[order],
            facecolors=face_cols[order],
            edgecolors=(*mcolors.to_rgb(theme["mesh_edge"]), 0.50),
            linewidths=0.28,
            antialiased=True,
            zorder=zorder_val,
        )
        ax.add_collection(pc)

    # Locate the 6 exact Dirac points in (KX, KY)
    k_d = 4.0 * np.pi / 3.0
    dirac_uv = np.array([
        [0.0, k_d],
        [0.0, -k_d],
        [k_d * np.sqrt(3) / 2.0, k_d / 2.0],
        [k_d * np.sqrt(3) / 2.0, -k_d / 2.0],
        [-k_d * np.sqrt(3) / 2.0, k_d / 2.0],
        [-k_d * np.sqrt(3) / 2.0, -k_d / 2.0],
    ])
    ct, st = np.cos(-theta_rot), np.sin(-theta_rot)
    dirac_kx = dirac_uv[:, 0] * ct - dirac_uv[:, 1] * st
    dirac_ky = dirac_uv[:, 0] * st + dirac_uv[:, 1] * ct
    dirac_pts_up = np.stack([dirac_kx, dirac_ky, np.full(6, 0.14 * 0.72 + z_gap)], axis=1)
    dirac_pts_dn = np.stack([dirac_kx, dirac_ky, np.full(6, -0.14 * 0.72 - z_gap)], axis=1)

    up_px, up_py, up_dp = _project_3d(dirac_pts_up, origin, scale, azim, elev)
    dn_px, dn_py, dn_dp = _project_3d(dirac_pts_dn, origin, scale, azim, elev)

    # Identify key visible valleys by screen x/depth
    idx_left = int(np.argmin(up_px))
    idx_right = int(np.argmax(up_px))
    mid_candidates = [i for i in range(6) if i not in (idx_left, idx_right)]
    idx_front = max(mid_candidates, key=lambda i: dn_dp[i])
    back_candidates = [i for i in mid_candidates if i != idx_front]
    idx_back_l = min(back_candidates, key=lambda i: up_px[i])

    # Glow sprites
    glow_e = _make_glow_sprite(theme["elec_glow"], size=96, core_boost=0.58)
    glow_h = _make_glow_sprite(theme["hole_glow"], size=96, core_boost=0.52)

    def _stamp_glow(sprite, cx, cy, rad, zord, alpha=1.0):
        ax.imshow(
            sprite,
            extent=[cx - rad, cx + rad, cy - rad, cy + rad],
            origin="lower",
            aspect="equal",
            zorder=zord,
            alpha=alpha,
            interpolation="bilinear",
        )

    # Back-side cyan electron halos behind upper band rim
    _stamp_glow(glow_e, up_px[idx_back_l], up_py[idx_back_l] + 0.008, 0.072, zord=10.2, alpha=0.88)
    _stamp_glow(glow_e, up_px[idx_right] - 0.008, up_py[idx_right] + 0.015, 0.076, zord=10.8, alpha=0.92)
    _stamp_glow(glow_e, up_px[idx_left] + 0.008, up_py[idx_left] + 0.016, 0.068, zord=10.4, alpha=0.78)

    # Draw lower valence band (blue) and upper conduction band (red)
    _draw_masked_band(z_dn_c, theme["lower_cmap"], float(z_dn_c[valid].min()), float(z_dn_c[valid].max()), zorder_val=8.0)
    _draw_masked_band(z_up_c, theme["upper_cmap"], float(z_up_c[valid].min()), float(z_up_c[valid].max()), zorder_val=12.0)

    # Draw crisp 3D coordinate axes emerging from origin (0,0,0) right in the wide open gap
    axis_E_top = _project_3d(np.array([0.0, 0.0, 4.35]), origin, scale, azim, elev)
    axis_kx_end = _project_3d(np.array([8.45, 0.0, 0.0]), origin, scale, azim, elev)
    # Slight upward nudge keeps ky horizontal-right right through the gap matching reference
    axis_ky_end = (origin[0] + 0.445, origin[1] + 0.018)

    arrow_kw = dict(arrowstyle="-|>,head_length=0.55,head_width=0.30", color="#000000", lw=1.45, mutation_scale=11)
    ax.add_patch(FancyArrowPatch((origin[0], origin[1]), (axis_E_top[0], axis_E_top[1]), zorder=13.5, **arrow_kw))
    ax.add_patch(FancyArrowPatch((origin[0], origin[1]), axis_ky_end, zorder=13.5, **arrow_kw))
    ax.add_patch(FancyArrowPatch((origin[0], origin[1]), (axis_kx_end[0], axis_kx_end[1]), zorder=13.5, **arrow_kw))

    # Front glowing quasiparticles cleanly placed inside the open gap & on valley rims
    # Left K valley h+ (where pulse strikes)
    lx, ly = dn_px[idx_left] + 0.012, dn_py[idx_left] + 0.048
    _stamp_glow(glow_h, lx, ly, 0.078, zord=14.6, alpha=1.0)
    ax.text(lx, ly, r"$\mathrm{h}^+$", color="#FFFFFF", fontsize=9.6, fontweight="bold",
            ha="center", va="center", zorder=15.4)

    # Front-center K' valley: upper e- glow + lower h+ glow clearly separated from E axis
    fx_e, fy_e = origin[0] + 0.068, origin[1] + 0.044
    _stamp_glow(glow_e, fx_e, fy_e, 0.076, zord=14.6, alpha=1.0)
    ax.text(fx_e, fy_e, r"$\mathrm{e}^-$", color="#FFFFFF", fontsize=9.6, fontweight="bold",
            ha="center", va="center", zorder=15.4)

    fx_h, fy_h = origin[0] + 0.068, origin[1] - 0.076
    _stamp_glow(glow_h, fx_h, fy_h, 0.078, zord=14.6, alpha=1.0)
    ax.text(fx_h, fy_h, r"$\mathrm{h}^+$", color="#FFFFFF", fontsize=9.6, fontweight="bold",
            ha="center", va="center", zorder=15.4)

    # Right valley: lower h+ glow clearly visible right above ky arrow
    rx_h, ry_h = dn_px[idx_right] - 0.048, origin[1] + 0.048
    _stamp_glow(glow_h, rx_h, ry_h, 0.080, zord=14.6, alpha=1.0)
    ax.text(rx_h, ry_h, r"$\mathrm{h}^+$", color="#FFFFFF", fontsize=9.6, fontweight="bold",
            ha="center", va="center", zorder=15.4)

    # Axis labels (Chinese localized energy label + math symbols)
    ax.text(
        axis_E_top[0] + 0.015, axis_E_top[1] + 0.018,
        r"能量 $E$ (eV)", color="#000000", fontsize=11.0,
        ha="center", va="bottom", zorder=16.0,
    )
    ax.text(
        axis_ky_end[0] + 0.025, axis_ky_end[1] - 0.008,
        r"$k_y$", color="#000000", fontsize=12.0,
        ha="left", va="center", zorder=16.0,
    )
    ax.text(
        axis_kx_end[0] - 0.022, axis_kx_end[1] - 0.016,
        r"$k_x$", color="#000000", fontsize=12.0,
        ha="right", va="top", zorder=16.0,
    )

    # K and K' valley labels with crisp white halo and wide clearance from kx
    halo_eff = [pe.withStroke(linewidth=2.8, foreground="#FFFFFF", alpha=0.95)]
    ax.text(
        lx - 0.032, ly - 0.118,
        r"$\mathrm{K}$", color=theme["k_text"], fontsize=13.0, fontweight="bold",
        ha="center", va="center", path_effects=halo_eff, zorder=16.0,
    )
    ax.text(
        fx_h - 0.010, fy_h - 0.130,
        r"$\mathrm{K}'$", color=theme["k_text"], fontsize=13.0, fontweight="bold",
        ha="center", va="center", path_effects=halo_eff, zorder=16.0,
    )

    # Helical optical pulse coming from lower-left upward-right into the left K valley
    _draw_helical_pulse(
        ax,
        p0=[1.30, 0.215],
        p1=[lx + 0.045, ly + 0.048],
        amp_x=0.148,
        amp_y=0.095,
        n_cycles=13.0,
        theme=theme,
        zorder_base=16.5,
        n_bars=112,
        lw_bar=2.05,
        lw_env=0.82,
        alpha_scale=0.97,
        phase_offset=1.1,
        env_center=0.45,
        env_width=0.23,
        flip_colors=False,
        spread_ratio=0.36,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    theme = _resolve_theme()

    # Exact aspect ratio of lib1_04242_p01.png (1136 x 407 -> AR = 2.79115)
    ar = 1136.0 / 407.0
    fig = plt.figure(figsize=(11.36, 4.07), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, ar)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("equal")
    ax.axis("off")

    # Anchor white canvas patch so bbox_inches="tight" preserves exact aspect ratio
    ax.add_patch(Rectangle((0.0, 0.0), ar, 1.0, facecolor="#FFFFFF", edgecolor="none", zorder=0))

    # Draw panels a and b
    _draw_panel_a(ax, theme)
    _draw_panel_b(ax, theme)

    # Nature-style bold lowercase panel letters matching original positions
    ax.text(0.100, 0.875, "a", fontsize=20, fontweight="bold", color="#000000", ha="left", va="center", zorder=20)
    ax.text(1.440, 0.875, "b", fontsize=20, fontweight="bold", color="#000000", ha="left", va="center", zorder=20)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
