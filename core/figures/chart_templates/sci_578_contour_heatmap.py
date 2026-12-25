"""1:1 复刻 d00578：台球系统规则/混沌轨迹、器件示意图、局域态密度与二阶微分谱热图 (Nature)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, PathPatch, Polygon, Rectangle
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.special import j0

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _is_recolor_mode():
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )


def _get_colors():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if _is_recolor_mode():
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal = pal + pal
        colors = {
            "billiard_ray": pal[0],
            "billiard_wall": pal[1],
            "layer_base": "#7F8C8D",
            "layer_base_side": "#5F6A6A",
            "layer_diel": pal[2],
            "layer_diel_side": pal[3],
            "layer_ins": pal[4],
            "layer_ins_side": pal[5],
            "lattice_line": pal[1],
            "p_region": pal[0],
            "contact_top": pal[6],
            "contact_side": pal[7],
            "inset_body": pal[1],
            "inset_line": pal[6],
            "dashed_wall": pal[0],
            "edge_dot": "#111111",
        }
    else:
        colors = {
            "billiard_ray": "#FF1010",
            "billiard_wall": "#0000F0",
            "layer_base": "#8E8E8E",
            "layer_base_side": "#737373",
            "layer_diel": "#9435F5",
            "layer_diel_side": "#6D1FC7",
            "layer_ins": "#1EA3FF",
            "layer_ins_side": "#107ED0",
            "lattice_line": "#00469A",
            "p_region": "#D13B42",
            "contact_top": "#F5F52C",
            "contact_side": "#C4C415",
            "inset_body": "#367CC8",
            "inset_line": "#FFFF00",
            "dashed_wall": "#FF1414",
            "edge_dot": "#050505",
        }

    if cmap_env:
        cmap_ldos = plt.get_cmap(cmap_env)
        cmap_div = plt.get_cmap(cmap_env)
    else:
        cmap_ldos = LinearSegmentedColormap.from_list(
            "ldos_nature",
            [
                (0.00, "#000000"),
                (0.18, "#0000B0"),
                (0.36, "#0812F0"),
                (0.54, "#5E5EE0"),
                (0.70, "#D4D23C"),
                (0.86, "#FFF250"),
                (1.00, "#FFFFFF"),
            ],
        )
        cmap_div = LinearSegmentedColormap.from_list(
            "div_rwb",
            [
                (0.00, "#FF0000"),
                (0.35, "#FF2626"),
                (0.50, "#FFFFFF"),
                (0.65, "#2626FF"),
                (1.00, "#0000FF"),
            ],
        )
    return colors, cmap_ldos, cmap_div


def _stadium_boundary(half_len, radius, n_arc=120):
    t_right = np.linspace(-np.pi / 2, np.pi / 2, n_arc)
    t_left = np.linspace(np.pi / 2, 3 * np.pi / 2, n_arc)
    xs = np.concatenate([half_len + radius * np.cos(t_right), -half_len + radius * np.cos(t_left), [half_len]])
    ys = np.concatenate([radius * np.sin(t_right), radius * np.sin(t_left), [-radius]])
    return xs, ys


def _trace_stadium_billiard(half_len=1.0, radius=1.0, n_bounces=460):
    x, y = 0.14, -0.22
    angle = 0.6180339887 * np.pi * 0.62
    vx, vy = np.cos(angle), np.sin(angle)
    pts_x, pts_y = [x], [y]
    eps = 1e-8

    for _ in range(n_bounces):
        best_t = np.inf
        best_n = (0.0, 1.0)

        # Horizontal flat walls
        if abs(vy) > 1e-12:
            for wall_y, ny in ((radius, -1.0), (-radius, 1.0)):
                t = (wall_y - y) / vy
                if t > eps and t < best_t:
                    xh = x + t * vx
                    if -half_len <= xh <= half_len:
                        best_t = t
                        best_n = (0.0, ny)

        # Semicircle end caps
        for cx, side in ((-half_len, -1.0), (half_len, 1.0)):
            dx = x - cx
            b = 2.0 * (dx * vx + y * vy)
            c = dx * dx + y * y - radius * radius
            disc = b * b - 4.0 * c
            if disc >= 0.0:
                sd = np.sqrt(disc)
                for t in ((-b - sd) * 0.5, (-b + sd) * 0.5):
                    if t > eps and t < best_t:
                        xh = x + t * vx
                        yh = y + t * vy
                        if (side < 0 and xh <= -half_len + 1e-9) or (side > 0 and xh >= half_len - 1e-9):
                            best_t = t
                            nx = -(xh - cx) / radius
                            ny = -yh / radius
                            best_n = (nx, ny)

        if not np.isfinite(best_t):
            break

        x = x + best_t * vx
        y = y + best_t * vy
        pts_x.append(x)
        pts_y.append(y)

        nx, ny = best_n
        dot = vx * nx + vy * ny
        vx = vx - 2.0 * dot * nx
        vy = vy - 2.0 * dot * ny
        norm = np.hypot(vx, vy)
        vx /= norm
        vy /= norm

    return np.asarray(pts_x), np.asarray(pts_y)


def _draw_panel_a(fig, colors):
    ax = fig.add_axes([0.008, 0.625, 0.165, 0.295])
    theta = np.linspace(0, 2 * np.pi, 360)
    ax.plot(np.cos(theta), np.sin(theta), color=colors["billiard_wall"], lw=1.6, zorder=4)

    n_pts = 53
    step = 22
    angles = np.array([(k * step) % n_pts for k in range(n_pts + 1)]) * (2.0 * np.pi / n_pts) + np.pi / 2.0
    ax.plot(np.cos(angles), np.sin(angles), color=colors["billiard_ray"], lw=0.68, alpha=0.93, zorder=2)

    ax.set_xlim(-1.05, 1.05)
    ax.set_ylim(-1.05, 1.05)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.text(0.090, 0.935, "规则轨迹", ha="center", va="bottom", fontsize=11.5, color="#111111")


def _draw_panel_b(fig, colors):
    ax = fig.add_axes([0.214, 0.625, 0.326, 0.295])
    half_len, radius = 1.0, 1.0
    px, py = _trace_stadium_billiard(half_len=half_len, radius=radius, n_bounces=560)
    ax.plot(px, py, color=colors["billiard_ray"], lw=0.45, alpha=0.86, zorder=2)

    bx, by = _stadium_boundary(half_len, radius, n_arc=150)
    ax.plot(bx, by, color=colors["billiard_wall"], lw=1.65, zorder=4)

    ax.set_xlim(-2.05, 2.05)
    ax.set_ylim(-1.05, 1.05)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.text(0.377, 0.935, "混沌轨迹", ha="center", va="bottom", fontsize=11.5, color="#111111")


def _build_ldos_field(half_len=0.50, radius=1.02):
    rng = np.random.default_rng(20250578)
    nx, ny = 520, 310
    xs = np.linspace(-2.12, 2.12, nx)
    ys = np.linspace(-1.08, 1.18, ny)
    X, Y = np.meshgrid(xs, ys)

    # Slight shift downward/left to mirror composition with bottom-right scale bar
    Xs = X + 0.02
    Ys = Y + 0.05
    dx_rect = np.maximum(np.abs(Xs) - half_len, 0.0)
    r_wall = np.hypot(dx_rect, Ys)
    d_st = r_wall - radius

    # High-frequency concentric target rings around left and right stadium foci
    rL = np.hypot(Xs + half_len * 1.10, Ys)
    rR = np.hypot(Xs - half_len * 1.10, Ys)
    lobe_L = (0.70 * np.cos(40.0 * rL) + 0.35 * np.cos(22.0 * rL)) * j0(10.0 * rL) * np.exp(-((rL - 0.12) / 0.56) ** 2)
    lobe_R = (0.70 * np.cos(40.0 * rR) + 0.35 * np.cos(22.0 * rR)) * j0(10.0 * rR) * np.exp(-((rR - 0.12) / 0.56) ** 2)

    # Fine vertical standing-wave fringes across central neck
    center_env = np.exp(-(Xs / 0.44) ** 2) * np.exp(-(Ys / 0.94) ** 2)
    center_stripes = (
        0.78 * np.cos(44.0 * Xs + 0.25)
        + 0.32 * np.cos(21.0 * Xs)
    ) * (0.72 + 0.28 * np.cos(17.0 * Ys))

    # Chaotic random-wave superposition inside cavity (higher k for fine granular texture)
    k_wave = 31.0
    berry = np.zeros_like(X)
    n_waves = 30
    angles = rng.uniform(0, 2 * np.pi, n_waves)
    phases = rng.uniform(0, 2 * np.pi, n_waves)
    amps = rng.uniform(0.55, 1.25, n_waves)
    for ang, ph, amp in zip(angles, phases, amps):
        berry += amp * np.cos(k_wave * (Xs * np.cos(ang) + Ys * np.sin(ang)) + ph)
    berry /= np.sqrt(n_waves)

    # Bright whispering-gallery glowing yellow-white rim right inside the stadium wall
    rim_glow = np.exp(-((d_st + 0.11) / 0.16) ** 2) * (0.82 + 0.18 * np.cos(34.0 * Xs + 0.3))
    inner_core = 0.55 * (lobe_L + lobe_R) + 0.95 * center_env * center_stripes + 0.48 * berry + 1.05 * rim_glow

    # Subtle top-bottom bright yellow arcs mirroring the real LDOS map
    top_bot_arc = 0.55 * np.exp(-((Xs / 0.95) ** 2)) * (
        np.exp(-((Ys - 0.72) / 0.22) ** 2) + np.exp(-((Ys + 0.72) / 0.22) ** 2)
    )

    micro = 0.08 * rng.normal(size=X.shape)
    micro_smooth = 0.55 * micro + 0.45 * np.roll(micro, 1, axis=1)
    inside_val = 0.62 + 0.28 * np.tanh(1.15 * inner_core) + 0.14 * top_bot_arc + 0.06 * micro_smooth

    # External evanescent ripples outside the stadium
    ext_ripples = (
        0.16 * np.exp(-np.maximum(d_st, 0.0) / 0.56) * (0.55 + 0.45 * np.cos(28.0 * d_st))
        + 0.07 * np.exp(-np.maximum(d_st, 0.0) / 1.10) * (0.5 + 0.5 * np.cos(18.0 * Xs) * np.cos(11.0 * Ys))
        + 0.025 * np.abs(micro_smooth)
    )
    mask = 1.0 / (1.0 + np.exp(d_st / 0.048))
    field = mask * inside_val + (1.0 - mask) * (0.14 + ext_ripples)
    # Bright central vertical neck double-scar enhancement
    scar = 0.22 * np.exp(-((Xs / 0.24) ** 2 + (Ys / 0.80) ** 2)) * (0.55 + 0.45 * np.cos(44.0 * Xs))
    field = np.clip(field + mask * scar, 0.0, 1.0)
    return xs, ys, field, half_len, radius


def _draw_panel_d(fig, colors, cmap_ldos):
    xs, ys, field, half_len, radius = _build_ldos_field()
    ax = fig.add_axes([0.600, 0.630, 0.315, 0.275])
    im = ax.imshow(
        field,
        extent=[xs[0], xs[-1], ys[0], ys[-1]],
        origin="lower",
        cmap=cmap_ldos,
        vmin=0.04,
        vmax=0.94,
        aspect="auto",
        interpolation="bilinear",
    )

    bx, by = _stadium_boundary(half_len, radius, n_arc=150)
    ax.plot(bx - 0.02, by - 0.05, color=colors["dashed_wall"], lw=1.75, ls=(0, (3.2, 2.2)), zorder=4)

    # Translucent corner condition tags
    tag_kw = dict(
        fontsize=10.2,
        color="#111111",
        bbox=dict(boxstyle="square,pad=0.25", facecolor="#D2CFE8", edgecolor="none", alpha=0.66),
        zorder=6,
    )
    ax.text(-2.02, 0.89, r"$V_{\mathrm{S}} = -18\ \mathrm{mV}$", ha="left", va="center", **tag_kw)
    ax.text(2.02, 0.89, r"$V_{\mathrm{G}} = 0\ \mathrm{V}$", ha="right", va="center", **tag_kw)

    # White scale bar (100 nm)
    ax.plot([0.98, 2.02], [-0.95, -0.95], color="#FFFFFF", lw=4.2, solid_capstyle="butt", zorder=6)
    ax.text(1.50, -0.84, "100 nm", color="#FFFFFF", fontsize=10.2, ha="center", va="bottom", zorder=6)

    ax.set_xlim(xs[0], xs[-1])
    ax.set_ylim(ys[0], ys[-1])
    ax.axis("off")

    # Top horizontal colorbar
    cax = fig.add_axes([0.654, 0.919, 0.195, 0.028])
    cb = fig.colorbar(im, cax=cax, orientation="horizontal")
    cb.set_ticks([])
    cb.outline.set_visible(False)
    fig.text(0.7515, 0.953, r"$\mathrm{d}I/\mathrm{d}V_{\mathrm{S}}$", ha="center", va="bottom", fontsize=11.0, color="#111111")
    fig.text(0.647, 0.9325, "低", ha="right", va="center", fontsize=10.5, color="#111111")
    fig.text(0.856, 0.9325, "高", ha="left", va="center", fontsize=10.5, color="#111111")


def _iso(u, v, z):
    """Project local slab coordinates (u, v, z) to isometric 2D view."""
    x = u + 0.36 * v
    y = z + 0.25 * v
    return x, y


def _draw_panel_c(fig, colors):
    ax = fig.add_axes([0.002, 0.048, 0.456, 0.485])
    ax.set_xlim(-0.02, 2.12)
    ax.set_ylim(-0.02, 1.08)
    ax.set_aspect("equal")
    ax.axis("off")

    # Layered slab: p-Si / SiO2 / hBN
    layers = [
        (0.00, 0.145, colors["layer_base"], colors["layer_base_side"], "p-Si"),
        (0.145, 0.235, colors["layer_diel"], colors["layer_diel_side"], r"$\mathrm{SiO}_2$"),
        (0.235, 0.305, colors["layer_ins"], colors["layer_ins_side"], "hBN"),
    ]
    u0, u1 = 0.02, 0.98
    v0, v1 = 0.02, 0.94

    for z0, z1, c_front, c_side, label in layers:
        front = Polygon(
            [_iso(u0, v0, z0), _iso(u1, v0, z0), _iso(u1, v0, z1), _iso(u0, v0, z1)],
            closed=True, facecolor=c_front, edgecolor="none", zorder=2,
        )
        side = Polygon(
            [_iso(u1, v0, z0), _iso(u1, v1, z0), _iso(u1, v1, z1), _iso(u1, v0, z1)],
            closed=True, facecolor=c_side, edgecolor="none", zorder=2,
        )
        ax.add_patch(front)
        ax.add_patch(side)
        lx, ly = _iso(0.50, v0, 0.5 * (z0 + z1))
        ax.text(lx, ly, label, ha="center", va="center", fontsize=10.5, color="#111111", zorder=5)

    # Top surface cyan sheet
    z_top = 0.305
    top_corners = [_iso(u0, v0, z_top), _iso(u1, v0, z_top), _iso(u1, v1, z_top), _iso(u0, v1, z_top)]
    top_poly = Polygon(top_corners, closed=True, facecolor="#24ADFF", edgecolor="none", zorder=3)
    ax.add_patch(top_poly)

    # Clipped honeycomb lattice across top sheet
    clip_patch = Polygon(top_corners, closed=True, facecolor="none", edgecolor="none")
    ax.add_patch(clip_patch)
    r_hex = 0.022
    du = 1.5 * r_hex
    dv = np.sqrt(3.0) * r_hex
    hx_ang = np.linspace(0, 2 * np.pi, 7)
    hx_u = r_hex * np.cos(hx_ang)
    hx_v = r_hex * np.sin(hx_ang)
    segs_x, segs_y = [], []
    cols = int((u1 - u0) / du) + 3
    rows = int((v1 - v0) / dv) + 3
    for ic in range(cols):
        cu = u0 - 0.02 + ic * du
        v_shift = 0.5 * dv if (ic % 2 == 1) else 0.0
        for ir in range(rows):
            cv = v0 - 0.02 + ir * dv + v_shift
            pu, pv = cu + hx_u, cv + hx_v
            px, py = _iso(pu, pv, z_top)
            segs_x.extend(px)
            segs_x.append(np.nan)
            segs_y.extend(py)
            segs_y.append(np.nan)
    (mesh_line,) = ax.plot(segs_x, segs_y, color=colors["lattice_line"], lw=0.45, alpha=0.80, zorder=4.2)
    mesh_line.set_clip_path(clip_patch)

    # Soft red stadium-shaped p-region overlay placed *beneath* the honeycomb mesh so lattice stays crisp
    uu = np.linspace(u0, u1, 200)
    vv = np.linspace(v0, v1, 200)
    UU, VV = np.meshgrid(uu, vv)
    dx_p = np.maximum(np.abs(UU - 0.48) - 0.14, 0.0)
    dy_p = (VV - 0.48) * 1.15
    d_p = np.hypot(dx_p, dy_p)
    alpha_p = 0.85 * np.exp(-((np.maximum(d_p - 0.11, 0.0)) / 0.125) ** 2)
    alpha_p = np.where(d_p < 0.11, 0.85, alpha_p)
    XX, YY = _iso(UU, VV, z_top)
    levels = np.linspace(0.08, 0.84, 14)
    for idx_l in range(len(levels)):
        cf = ax.contourf(
            XX, YY, alpha_p,
            levels=[levels[idx_l], 1.0],
            colors=[colors["p_region"]],
            alpha=0.068,
            zorder=3.4,
        )
        cf.set_edgecolor("none")

    px_txt, py_txt = _iso(0.50, 0.43, z_top)
    nx_txt, ny_txt = _iso(0.16, 0.36, z_top)
    ax.text(px_txt, py_txt, "p", ha="center", va="center", fontsize=11.0, color="#FFFFFF", fontweight="bold", zorder=5)
    ax.text(nx_txt, ny_txt, "n", ha="center", va="center", fontsize=11.0, color="#FFFFFF", fontweight="bold", zorder=5)

    # Yellow Cr/Au contact strip along right edge
    cu0, cu1 = 0.835, 0.99
    cv0, cv1 = 0.03, 0.95
    cz0, cz1 = z_top, z_top + 0.018
    c_top = Polygon(
        [_iso(cu0, cv0, cz1), _iso(cu1, cv0, cz1), _iso(cu1, cv1, cz1), _iso(cu0, cv1, cz1)],
        closed=True, facecolor=colors["contact_top"], edgecolor="#8E8E10", lw=0.4, zorder=4.5,
    )
    c_front = Polygon(
        [_iso(cu0, cv0, cz0), _iso(cu1, cv0, cz0), _iso(cu1, cv0, cz1), _iso(cu0, cv0, cz1)],
        closed=True, facecolor=colors["contact_side"], edgecolor="none", zorder=4.5,
    )
    c_side = Polygon(
        [_iso(cu1, cv0, cz0), _iso(cu1, cv1, cz0), _iso(cu1, cv1, cz1), _iso(cu1, cv0, cz1)],
        closed=True, facecolor=colors["contact_side"], edgecolor="none", zorder=4.5,
    )
    ax.add_patch(c_front)
    ax.add_patch(c_side)
    ax.add_patch(c_top)
    clx, cly = _iso(0.912, 0.49, cz1)
    tilt_deg = np.degrees(np.arctan2(0.25, 0.36))
    ax.text(clx, cly, "Cr/Au 电极", ha="center", va="center", fontsize=8.8, color="#111111", rotation=tilt_deg, zorder=5.2)

    # Metallic conical probe (STM 探针) above p-region
    tip_x, tip_y = _iso(0.55, 0.42, z_top + 0.025)
    cone_h = 0.46
    half_w = 0.125
    top_y = tip_y + cone_h
    cone_verts = [(tip_x, tip_y), (tip_x + half_w, top_y), (tip_x - half_w, top_y)]
    cone_clip = Polygon(cone_verts, closed=True, facecolor="none", edgecolor="#6B6B6B", lw=0.5, zorder=6.5)
    # Build smooth horizontal cylindrical gradient inside bounding box
    gx = np.linspace(-1.0, 1.0, 160)
    prof = 0.42 + 0.50 * np.exp(-((gx + 0.15) / 0.42) ** 2) - 0.18 * (gx ** 2)
    prof = np.clip(prof, 0.25, 0.96)
    grad_img = np.tile(prof[np.newaxis, :], (40, 1))
    im_cone = ax.imshow(
        grad_img,
        extent=[tip_x - half_w, tip_x + half_w, tip_y, top_y],
        origin="lower",
        cmap="gray",
        vmin=0.0,
        vmax=1.0,
        aspect="auto",
        zorder=6.0,
    )
    ax.add_patch(cone_clip)
    im_cone.set_clip_path(cone_clip)
    ax.plot([tip_x, tip_x - half_w, tip_x + half_w, tip_x], [tip_y, top_y, top_y, tip_y], color="#666666", lw=0.55, zorder=6.6)
    ax.text(tip_x, top_y - 0.12, "探针", ha="center", va="center", fontsize=10.5, color="#111111", zorder=7.0)

    # Right-side electrical circuit
    lw_wire = 1.25
    wire_c = "#111111"
    x_bus = 1.56
    x_gnd = 1.98
    y_top = 1.02
    y_contact = _iso(cu1, 0.49, cz1)[1] + 0.01
    x_contact = _iso(cu1, 0.49, cz1)[0] - 0.01
    y_bot = 0.075
    x_bot_in = _iso(u1, 0.46, 0.072)[0]

    # Top bus from probe to ground
    ax.plot([tip_x, tip_x, x_gnd, x_gnd], [top_y, y_top, y_top, 0.87], color=wire_c, lw=lw_wire, zorder=3)
    # Ground symbol
    for gw, gy in ((0.11, 0.87), (0.07, 0.835), (0.032, 0.80)):
        ax.plot([x_gnd - gw, x_gnd + gw], [gy, gy], color=wire_c, lw=lw_wire + 0.15, zorder=3)

    # Branch down through V_S -> V_ac -> contact node -> V_G -> p-Si
    ax.plot([x_bus, x_bus], [y_top, 0.84], color=wire_c, lw=lw_wire, zorder=3)
    # V_S battery symbol
    ax.plot([x_bus - 0.09, x_bus + 0.09], [0.84, 0.84], color=wire_c, lw=1.2, zorder=3)
    ax.plot([x_bus - 0.045, x_bus + 0.045], [0.805, 0.805], color=wire_c, lw=2.3, zorder=3)
    ax.text(x_bus - 0.12, 0.822, r"$V_{\mathrm{S}}$", ha="right", va="center", fontsize=11.0, color="#111111")

    ax.plot([x_bus, x_bus], [0.805, 0.705], color=wire_c, lw=lw_wire, zorder=3)
    # AC modulation source
    ac_cy = 0.640
    ac_r = 0.065
    ac_circ = Circle((x_bus, ac_cy), ac_r, facecolor="#FFFFFF", edgecolor=wire_c, lw=lw_wire, zorder=4)
    ax.add_patch(ac_circ)
    sx = np.linspace(-0.042, 0.042, 60)
    sy = ac_cy + 0.022 * np.sin(sx / 0.042 * np.pi)
    ax.plot(x_bus + sx, sy, color=wire_c, lw=1.2, zorder=5)
    ax.text(x_bus - 0.10, ac_cy, r"$V_{\mathrm{a.c.}}$", ha="right", va="center", fontsize=10.5, color="#111111")

    ax.plot([x_bus, x_bus], [ac_cy - ac_r, 0.345], color=wire_c, lw=lw_wire, zorder=3)
    # Wire to Cr/Au contact
    ax.plot([x_contact, x_bus], [y_contact, y_contact], color=wire_c, lw=lw_wire, zorder=3)

    # V_G battery symbol
    ax.plot([x_bus - 0.09, x_bus + 0.09], [0.345, 0.345], color=wire_c, lw=1.2, zorder=3)
    ax.plot([x_bus - 0.045, x_bus + 0.045], [0.310, 0.310], color=wire_c, lw=2.3, zorder=3)
    ax.text(x_bus - 0.12, 0.328, r"$V_{\mathrm{G}}$", ha="right", va="center", fontsize=11.0, color="#111111")

    ax.plot([x_bus, x_bus, x_bot_in], [0.310, y_bot, y_bot], color=wire_c, lw=lw_wire, zorder=3)


def _edge_e(d):
    return 140.0 + 226.0 * 0.5 * (1.0 - np.tanh((np.abs(d) - 134.0) / 22.0))


def _edge_f(d):
    return 366.0 - 202.0 * (d / 98.0) ** 2


def _build_sts_map(d_vals, v_vals, edge_func, seed=101, span_d=200.0):
    rng = np.random.default_rng(seed)
    D, V = np.meshgrid(d_vals, v_vals)
    V_edge = edge_func(D)
    u = np.abs(D) / span_d

    # Speckled experimental noise field with crisp grain
    raw_n = rng.normal(0.0, 1.0, size=D.shape)
    corr_n = 0.72 * raw_n + 0.18 * np.roll(raw_n, 1, axis=1) + 0.10 * np.roll(raw_n, 1, axis=0)

    # Diagonal/curved standing-wave interference striations matching real STS map
    striations = 0.12 * np.sin(0.068 * V - 4.2 * u * u) + 0.07 * np.cos(14.0 * u)

    # Above +105 mV: mottled pale-red dome below V_edge, mottled light-blue/white -> darker blue above
    mask_high = 1.0 / (1.0 + np.exp(-(V - 102.0) / 6.5))
    delta = V - V_edge
    # Pale gap/transition right above V_edge so black dots clearly separate red & blue
    dome_core = -0.34 - 0.16 * np.exp(-((delta + 22.0) / 36.0) ** 2) - 0.24 * np.exp(-((V - 122.0) / 28.0) ** 2)
    # Above V_edge: pale white-blue band fading into stronger saturated blue near top corners
    top_rise = 0.16 + 0.56 * np.clip((V - 340.0) / 330.0, 0.0, 1.0) ** 1.05
    corner_blue = 0.24 * (u ** 1.4) * np.clip((V - 220.0) / 350.0, 0.0, 1.0)
    # Pale curved V-ridge descending from upper-middle toward mid-sides
    v_ridge = 0.24 * np.exp(-((V - (395.0 + 180.0 * (u - 0.35) ** 2)) / 55.0) ** 2)
    above_core = top_rise + corner_blue - v_ridge
    val_high = np.where(delta < 0.0, dome_core, above_core)
    # Smooth transition across delta=0
    blend = 1.0 / (1.0 + np.exp(-delta / 14.0))
    val_high = (1.0 - blend) * dome_core + blend * above_core + 0.36 * corr_n + striations

    # Below -105 mV: mottled pink-red near -130..-220 fading gently toward pale red/white at -500 mV
    mask_low = 1.0 / (1.0 + np.exp((V + 105.0) / 8.0))
    low_base = -0.46 * np.exp(-((V + 140.0) / 250.0) ** 2) - 0.10
    low_stripe = 0.10 * np.sin(0.052 * V + 2.8 * u * u)
    val_low = low_base + 0.36 * corr_n + low_stripe

    # Mid-bias inelastic spectrum region (-105 to +102 mV)
    mask_mid = np.clip(1.0 - mask_high - mask_low, 0.0, 1.0)
    val_mid = 0.12 * corr_n

    field = mask_high * val_high + mask_low * val_low + mask_mid * val_mid

    # Enforce signature crisp horizontal blue peak (+72 mV), white zero gap (+8 mV), red dip (-58 mV)
    mid_blue = np.exp(-((V - 72.0) / 22.0) ** 2)
    mid_red = np.exp(-((V + 58.0) / 27.0) ** 2)
    zero_gap = np.exp(-((V - 10.0) / 17.0) ** 2)
    lower_gap = 0.55 * np.exp(-((V + 114.0) / 13.0) ** 2)
    field = field * (1.0 - 0.88 * mid_blue) + 0.96 * mid_blue
    field = field * (1.0 - 0.88 * mid_red) - 0.96 * mid_red
    field = field * (1.0 - 0.92 * zero_gap)
    field = field * (1.0 - 0.55 * lower_gap)

    return np.clip(field, -1.0, 1.0)


def _add_stadium_inset(fig, rect, colors, orientation="horizontal"):
    ax_in = fig.add_axes(rect)
    half_len, radius = 0.95, 1.0
    bx, by = _stadium_boundary(half_len, radius, n_arc=100)
    poly = Polygon(np.column_stack([bx, by]), closed=True, facecolor=colors["inset_body"], edgecolor="none", zorder=2)
    ax_in.add_patch(poly)
    if orientation == "horizontal":
        ax_in.plot([-(half_len + radius), half_len + radius], [0.0, 0.0], color=colors["inset_line"], lw=3.0, solid_capstyle="butt", zorder=4)
    else:
        ax_in.plot([0.0, 0.0], [-radius, radius], color=colors["inset_line"], lw=3.0, solid_capstyle="butt", zorder=4)
    ax_in.set_xlim(-2.05, 2.05)
    ax_in.set_ylim(-1.10, 1.10)
    ax_in.set_aspect("equal")
    ax_in.axis("off")


def _draw_div_colorbar(fig, rect, cmap_div):
    cax = fig.add_axes(rect)
    grad = np.linspace(-1.0, 1.0, 256)[np.newaxis, :]
    cax.imshow(grad, extent=[-1, 1, 0, 1], origin="lower", cmap=cmap_div, aspect="auto")
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_edgecolor("#222222")
        sp.set_linewidth(0.8)
    cx = rect[0] + rect[2] * 0.5
    cy_mid = rect[1] + rect[3] * 0.5
    fig.text(cx, rect[1] + rect[3] + 0.006, r"$\mathrm{d}^2I/\mathrm{d}V_{\mathrm{S}}^2$", ha="center", va="bottom", fontsize=10.5, color="#111111")
    fig.text(rect[0] - 0.006, cy_mid, r"$-$", ha="right", va="center", fontsize=11.0, color="#111111")
    fig.text(rect[0] + rect[2] + 0.006, cy_mid, "+", ha="left", va="center", fontsize=11.0, color="#111111")
    fig.text(cx, rect[1] - 0.005, "0", ha="center", va="top", fontsize=9.8, color="#111111")


def _draw_panel_e(fig, colors, cmap_div):
    ax = fig.add_axes([0.528, 0.078, 0.248, 0.412])
    d_vals = np.linspace(-200.0, 200.0, 360)
    v_vals = np.linspace(-500.0, 700.0, 360)
    field = _build_sts_map(d_vals, v_vals, _edge_e, seed=57801, span_d=200.0)
    ax.imshow(
        field,
        extent=[-200.0, 200.0, -500.0, 700.0],
        origin="lower",
        cmap=cmap_div,
        vmin=-0.98,
        vmax=0.98,
        aspect="auto",
        interpolation="nearest",
    )

    dots_d = np.linspace(-194.0, 194.0, 27)
    ax.scatter(dots_d, _edge_e(dots_d), s=13, color=colors["edge_dot"], edgecolors="none", zorder=5)

    ax.text(
        -190.0, 622.0, r"$V_{\mathrm{G}} = -19\ \mathrm{V}$",
        ha="left", va="center", fontsize=10.5, color="#111111",
        bbox=dict(boxstyle="square,pad=0.22", facecolor="#D9D3E8", edgecolor="none", alpha=0.58),
        zorder=6,
    )

    ax.set_xlim(-200.0, 200.0)
    ax.set_ylim(-500.0, 700.0)
    ax.set_xticks([-200, -100, 0, 100, 200])
    ax.set_yticks([-400, -200, 0, 200, 400, 600])
    ax.set_xlabel(r"$d$ (nm)", fontsize=10.8, labelpad=3)
    ax.set_ylabel(r"$V_{\mathrm{S}}$ (mV)", fontsize=10.8, labelpad=2)
    ax.tick_params(labelsize=9.6, length=3.0, direction="out", pad=2.5)
    for sp in ax.spines.values():
        sp.set_linewidth(0.85)
        sp.set_edgecolor("#222222")

    _add_stadium_inset(fig, [0.533, 0.112, 0.104, 0.095], colors, orientation="horizontal")
    _draw_div_colorbar(fig, [0.580, 0.514, 0.125, 0.017], cmap_div)


def _draw_panel_f(fig, colors, cmap_div):
    ax = fig.add_axes([0.862, 0.078, 0.124, 0.412])
    d_vals = np.linspace(-100.0, 100.0, 180)
    v_vals = np.linspace(-500.0, 700.0, 360)
    field = _build_sts_map(d_vals, v_vals, _edge_f, seed=57802, span_d=100.0)
    ax.imshow(
        field,
        extent=[-100.0, 100.0, -500.0, 700.0],
        origin="lower",
        cmap=cmap_div,
        vmin=-0.98,
        vmax=0.98,
        aspect="auto",
        interpolation="nearest",
    )

    dots_d = np.linspace(-95.0, 95.0, 17)
    ax.scatter(dots_d, _edge_f(dots_d), s=13, color=colors["edge_dot"], edgecolors="none", zorder=5)

    ax.text(
        -93.0, 622.0, r"$V_{\mathrm{G}} = -19\ \mathrm{V}$",
        ha="left", va="center", fontsize=10.0, color="#111111",
        bbox=dict(boxstyle="square,pad=0.20", facecolor="#D9D3E8", edgecolor="none", alpha=0.58),
        zorder=6,
    )

    ax.set_xlim(-100.0, 100.0)
    ax.set_ylim(-500.0, 700.0)
    ax.set_xticks([-100, -50, 0, 50, 100])
    ax.set_yticks([-400, -200, 0, 200, 400, 600])
    ax.set_xlabel(r"$d$ (nm)", fontsize=10.8, labelpad=3)
    ax.set_ylabel(r"$V_{\mathrm{S}}$ (mV)", fontsize=10.8, labelpad=2)
    ax.tick_params(labelsize=9.6, length=3.0, direction="out", pad=2.5)
    for sp in ax.spines.values():
        sp.set_linewidth(0.85)
        sp.set_edgecolor("#222222")

    _add_stadium_inset(fig, [0.873, 0.112, 0.102, 0.095], colors, orientation="vertical")
    _draw_div_colorbar(fig, [0.858, 0.514, 0.122, 0.017], cmap_div)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors, cmap_ldos, cmap_div = _get_colors()
    fig = plt.figure(figsize=(12.5, 7.0), facecolor="#FFFFFF")

    _draw_panel_a(fig, colors)
    _draw_panel_b(fig, colors)
    _draw_panel_d(fig, colors, cmap_ldos)
    _draw_panel_c(fig, colors)
    _draw_panel_e(fig, colors, cmap_div)
    _draw_panel_f(fig, colors, cmap_div)

    # Panel letters (bold lowercase Nature style)
    label_kw = dict(fontsize=14.0, fontweight="bold", color="#000000", ha="left", va="top")
    fig.text(0.005, 0.985, "a", **label_kw)
    fig.text(0.211, 0.985, "b", **label_kw)
    fig.text(0.598, 0.985, "d", **label_kw)
    fig.text(0.005, 0.556, "c", **label_kw)
    fig.text(0.502, 0.556, "e", **label_kw)
    fig.text(0.822, 0.556, "f", **label_kw)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
