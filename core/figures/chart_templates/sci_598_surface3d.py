import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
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


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)], dtype=np.float64) / 255.0


def _lerp_rgb(c0, c1, t):
    t = np.clip(t, 0.0, 1.0)[..., None]
    return c0 * (1.0 - t) + c1 * t


def _normalize(v, axis=-1):
    n = np.linalg.norm(v, axis=axis, keepdims=True)
    return v / np.maximum(n, 1e-12)


def _make_camera_rays(cam_pos, target, fov_deg, width, height, up=(0.0, 0.0, 1.0)):
    cam_pos = np.asarray(cam_pos, dtype=np.float64)
    target = np.asarray(target, dtype=np.float64)
    up = np.asarray(up, dtype=np.float64)
    fwd = _normalize(target - cam_pos)
    right = _normalize(np.cross(fwd, up))
    true_up = _normalize(np.cross(right, fwd))

    aspect = width / float(height)
    half_h = np.tan(np.deg2rad(fov_deg) * 0.5)
    half_w = half_h * aspect

    xs = np.linspace(-half_w, half_w, width)
    ys = np.linspace(half_h, -half_h, height)
    gx, gy = np.meshgrid(xs, ys)
    dirs = fwd + gx[..., None] * right + gy[..., None] * true_up
    dirs = _normalize(dirs)
    return cam_pos, dirs


def _solve_quad_all(a, b, c):
    """Solve a*t^2 + b*t + c = 0; returns (t1, t2) with nan where no real root."""
    disc = b * b - 4.0 * a * c
    valid = disc >= 0.0
    sqrt_d = np.sqrt(np.maximum(disc, 0.0))
    safe_a = np.where(np.abs(a) > 1e-12, a, 1.0)
    t1 = np.where(valid & (np.abs(a) > 1e-12), (-b - sqrt_d) / (2.0 * safe_a), np.nan)
    t2 = np.where(valid & (np.abs(a) > 1e-12), (-b + sqrt_d) / (2.0 * safe_a), np.nan)
    # linear fallback
    lin = (np.abs(a) <= 1e-12) & (np.abs(b) > 1e-12)
    t_lin = np.where(lin, -c / np.where(lin, b, 1.0), np.nan)
    t1 = np.where(lin, t_lin, t1)
    t2 = np.where(lin, np.nan, t2)
    return t1, t2


def render_saddle_panel(width=880, height=820, cmap_override=None):
    """Exact analytical ray-traced 2D saddle Fermi surface E = a*x^2 - b*y^2."""
    cam_pos, D = _make_camera_rays(
        cam_pos=(2.05, -4.10, 1.12),
        target=(0.04, 0.0, -0.02),
        fov_deg=34.5,
        width=width,
        height=height,
    )
    O = cam_pos
    ax_c = 1.18
    ay_c = 0.90

    # z = ax_c*x^2 - ay_c*y^2  =>  ax_c*(O_x+tD_x)^2 - ay_c*(O_y+tD_y)^2 - (O_z+tD_z) = 0
    A = ax_c * D[..., 0] ** 2 - ay_c * D[..., 1] ** 2
    B = 2.0 * (ax_c * O[0] * D[..., 0] - ay_c * O[1] * D[..., 1]) - D[..., 2]
    C = ax_c * O[0] ** 2 - ay_c * O[1] ** 2 - O[2]

    t1, t2 = _solve_quad_all(A, B, C)

    best_t = np.full((height, width), np.inf, dtype=np.float64)
    for t in (t1, t2):
        ok = np.isfinite(t) & (t > 1e-3) & (t < best_t)
        px = O[0] + t * D[..., 0]
        py = O[1] + t * D[..., 1]
        in_dom = ok & (np.abs(px) <= 1.0) & (np.abs(py) <= 1.0)
        best_t = np.where(in_dom, t, best_t)

    hit = np.isfinite(best_t)
    img = np.ones((height, width, 3), dtype=np.float64)

    if not np.any(hit):
        return img

    t_h = best_t[hit]
    dh = D[hit]
    px = O[0] + t_h * dh[:, 0]
    py = O[1] + t_h * dh[:, 1]
    pz = O[2] + t_h * dh[:, 2]

    # Upper normal: grad(z - ax*x^2 + ay*y^2) = (-2*ax*x, +2*ay*y, +1)
    n_up = _normalize(np.stack([-2.0 * ax_c * px, 2.0 * ay_c * py, np.ones_like(px)], axis=-1))
    to_cam = -dh
    dot_v = np.sum(n_up * to_cam, axis=-1)
    is_front = dot_v >= 0.0
    n_face = np.where(is_front[:, None], n_up, -n_up)

    u = (px + 1.0) * 0.5  # [0, 1] left -> right
    z_norm = np.clip((pz + ay_c) / (ax_c + ay_c), 0.0, 1.0)

    if cmap_override is not None:
        cm = plt.get_cmap(cmap_override)
        base_f = cm(np.clip(0.55 * u + 0.45 * z_norm, 0.0, 1.0))[:, :3]
        base_b = cm(np.clip(0.84 - 0.34 * (1.0 - z_norm), 0.0, 1.0))[:, :3]
        base = np.where(is_front[:, None], base_f, base_b)
    else:
        # Match Nature Materials exact luminous saddle palette
        c_pink = _hex_to_rgb("#FDC6FD")
        c_lav = _hex_to_rgb("#B69BFF")
        c_blue = _hex_to_rgb("#525CF9")
        c_violet = _hex_to_rgb("#4832CE")
        c_cream = _hex_to_rgb("#FFF5E6")
        c_cyan = _hex_to_rgb("#B9EEFF")
        c_red_hi = _hex_to_rgb("#EA5475")
        c_red_lo = _hex_to_rgb("#CC395F")

        # Horizontal color sweep along u (left pink -> lavender -> cobalt -> violet)
        base_f = np.where(
            (u < 0.36)[:, None],
            _lerp_rgb(c_pink, c_lav, u / 0.36),
            np.where(
                (u < 0.70)[:, None],
                _lerp_rgb(c_lav, c_blue, (u - 0.36) / 0.34),
                _lerp_rgb(c_blue, c_violet, (u - 0.70) / 0.30),
            ),
        )
        # Luminous warm cream glow across upper-left peak
        w_cream = np.exp(-((u - 0.14) / 0.32) ** 2) * np.clip((z_norm - 0.34) / 0.48, 0.0, 1.0)
        base_f = _lerp_rgb(base_f, c_cream, 0.96 * w_cream)
        # Smooth icy sky-cyan sheen over the saddle center
        w_cyan = np.exp(-((u - 0.45) / 0.21) ** 2) * np.clip((z_norm - 0.32) / 0.42, 0.0, 1.0)
        base_f = _lerp_rgb(base_f, c_cyan, 0.90 * w_cyan)
        # Soft pastel pink blush on lower-left flank
        w_fl = np.exp(-((u - 0.08) / 0.26) ** 2) * (1.0 - z_norm)
        base_f = _lerp_rgb(base_f, _hex_to_rgb("#FDBFF5"), 0.55 * w_fl)

        # Back/underside vivid rose-crimson gradient
        base_b = _lerp_rgb(c_red_lo, c_red_hi, np.clip(0.25 + 0.75 * z_norm, 0.0, 1.0))
        base = np.where(is_front[:, None], base_f, base_b)

    # Luminous velvety studio lighting (prevents muddy/grey tones)
    l1 = _normalize(np.array([-0.45, -0.60, 0.65]))
    l2 = _normalize(np.array([0.72, -0.42, 0.45]))
    diff1 = np.maximum(np.sum(n_face * l1, axis=-1), 0.0)
    diff2 = np.maximum(np.sum(n_face * l2, axis=-1), 0.0)
    shade = np.where(
        is_front,
        0.92 + 0.14 * diff1 + 0.06 * diff2,
        0.90 + 0.14 * diff2 + 0.06 * diff1,
    )
    col = np.clip(base * shade[:, None], 0.0, 1.0)

    # Ultra-crisp delicate black wireframe grid (6 intervals per direction)
    n_div = 6.0
    gx_dist = np.abs(((px + 1.0) * 0.5 * n_div) - np.round((px + 1.0) * 0.5 * n_div)) / (n_div * 0.5)
    gy_dist = np.abs(((py + 1.0) * 0.5 * n_div) - np.round((py + 1.0) * 0.5 * n_div)) / (n_div * 0.5)
    lw_x = 0.0046
    lw_y = 0.0042
    line_x = np.clip(1.0 - (gx_dist - lw_x * 0.35) / (lw_x * 0.75), 0.0, 1.0)
    line_y = np.clip(1.0 - (gy_dist - lw_y * 0.35) / (lw_y * 0.75), 0.0, 1.0)
    line_alpha = np.maximum(line_x, line_y)
    on_border = (np.abs(px) > 0.992) | (np.abs(py) > 0.992)
    line_alpha = np.where(on_border, 0.14 * line_alpha, 0.85 * line_alpha)
    line_col = _hex_to_rgb("#181220")
    col = _lerp_rgb(col, line_col, line_alpha)

    img[hit] = col
    return img


def render_3d_fermi_panel(width=840, height=820, palette_override=None):
    """Exact analytical ray-traced 3D Lifshitz Fermi surfaces inside a translucent cylinder."""
    cam_pos, D = _make_camera_rays(
        cam_pos=(0.0, -6.10, 0.88),
        target=(0.0, 0.0, 0.0),
        fov_deg=26.5,
        width=width,
        height=height,
    )
    O = cam_pos
    H = 1.15
    R_cyl = 1.045
    y_cut = -0.02

    # Distinct Lifshitz family slopes so all three shells separate clearly like Nat Mater
    # Pink 1-sheet hyperboloid: wide sweeping rose wings & clean waist hollow!
    ap = 0.90
    ap2 = ap * ap
    kp_in, kp_out = 0.068, 0.098

    # Green double cone: razor-sharp Dirac X-pinpoint at (0,0,0)!
    ag = 0.855
    ag2 = ag * ag
    dg_out, dg_in = 0.007, 0.007

    # Blue 2-sheet hyperboloid: cutaway open in front showing cream back wall!
    ab = 0.825
    ab2 = ab * ab
    kb_out, kb_in = -0.155, -0.200  # vertex at z = +-sqrt(0.155)/0.825 = +-0.477

    if palette_override is not None:
        c_blue = _hex_to_rgb(palette_override[0])
        c_pink = _hex_to_rgb(palette_override[1])
        c_green = _hex_to_rgb(palette_override[2])
        c_cyl = _lerp_rgb(np.array([0.93, 0.92, 0.88]), c_blue, np.array(0.08))
    else:
        c_blue = _hex_to_rgb("#8DA5DE")
        c_pink = _hex_to_rgb("#DF9DB5")
        c_green = _hex_to_rgb("#AAE18E")
        c_cyl = _hex_to_rgb("#ECEAD9")

    best_t = np.full((height, width), np.inf, dtype=np.float64)
    best_id = np.zeros((height, width), dtype=np.int32)  # 0=bg, 1=pink, 2=green, 3=blue, 4=pink_cut, 5=green_cut, 6=blue_cut
    best_n = np.zeros((height, width, 3), dtype=np.float64)
    best_p = np.zeros((height, width, 3), dtype=np.float64)

    def _update(t_cand, mask, sid, nx, ny, nz):
        nonlocal best_t, best_id, best_n, best_p
        ok = mask & np.isfinite(t_cand) & (t_cand > 1e-3) & (t_cand < best_t)
        if not np.any(ok):
            return
        best_t = np.where(ok, t_cand, best_t)
        best_id = np.where(ok, sid, best_id)
        for j, comp in enumerate((nx, ny, nz)):
            best_n[..., j] = np.where(ok, comp, best_n[..., j])
        for j in range(3):
            best_p[..., j] = np.where(ok, O[j] + t_cand * D[..., j], best_p[..., j])

    def _hit_quadric(a_val2, k, sid, outward_sign, cut_half=True, clip_z=H, clip_r=R_cyl):
        A_q = D[..., 0] ** 2 + D[..., 1] ** 2 - a_val2 * D[..., 2] ** 2
        B_q = 2.0 * (O[0] * D[..., 0] + O[1] * D[..., 1] - a_val2 * O[2] * D[..., 2])
        C_q = O[0] ** 2 + O[1] ** 2 - a_val2 * O[2] ** 2 - k
        t1, t2 = _solve_quad_all(A_q, B_q, C_q)
        for t in (t1, t2):
            px = O[0] + t * D[..., 0]
            py = O[1] + t * D[..., 1]
            pz = O[2] + t * D[..., 2]
            r2 = px * px + py * py
            m = (np.abs(pz) <= clip_z) & (r2 <= clip_r * clip_r)
            if cut_half:
                m = m & (py >= y_cut)
            _update(t, m, sid, outward_sign * px, outward_sign * py, -outward_sign * a_val2 * pz)

    # Pink 1-sheet hyperboloid (outer & inner walls, cutaway, slightly shorter so green rim peeks out)
    _hit_quadric(ap2, kp_out, 1, +1.0, cut_half=True, clip_z=H * 0.965, clip_r=R_cyl * 0.992)
    _hit_quadric(ap2, kp_in, 1, -1.0, cut_half=True, clip_z=H * 0.965, clip_r=R_cyl * 0.992)

    # Blue 2-sheet hyperboloid (CUTAWAY y >= y_cut so lower hollow arch + cream back wall show!)
    _hit_quadric(ab2, kb_out, 3, -1.0, cut_half=True, clip_z=H, clip_r=R_cyl * 0.992)
    _hit_quadric(ab2, kb_in, 3, +1.0, cut_half=True, clip_z=H, clip_r=R_cyl * 0.992)

    # Green double cone with uniform radial thickness: r = ag*|z| + delta
    def _hit_cone(delta, sid, outward_sign, cut_half=True):
        for sgn in (1.0, -1.0):
            ca = D[..., 0] ** 2 + D[..., 1] ** 2 - ag2 * D[..., 2] ** 2
            cb = 2.0 * (O[0] * D[..., 0] + O[1] * D[..., 1] - (ag * sgn * O[2] + delta) * ag * sgn * D[..., 2])
            cc = O[0] ** 2 + O[1] ** 2 - (ag * sgn * O[2] + delta) ** 2
            t1, t2 = _solve_quad_all(ca, cb, cc)
            for t in (t1, t2):
                px = O[0] + t * D[..., 0]
                py = O[1] + t * D[..., 1]
                pz = O[2] + t * D[..., 2]
                r_req = ag * sgn * pz + delta
                m = (sgn * pz >= 0.0) & (r_req >= 0.0) & (np.abs(pz) <= H) & (px * px + py * py <= R_cyl * R_cyl * 0.998)
                if cut_half:
                    m = m & (py >= y_cut)
                nx = outward_sign * px
                ny = outward_sign * py
                nz = -outward_sign * r_req * ag * sgn
                _update(t, m, sid, nx, ny, nz)

    _hit_cone(dg_out, 2, +1.0, cut_half=True)
    _hit_cone(-dg_in, 2, -1.0, cut_half=True)

    # Flat cut plane y = y_cut for ALL THREE shell cross-sections
    dy_safe = np.where(np.abs(D[..., 1]) > 1e-12, D[..., 1], 1.0)
    t_cut = np.where(np.abs(D[..., 1]) > 1e-12, (y_cut - O[1]) / dy_safe, np.nan)
    px_c = O[0] + t_cut * D[..., 0]
    pz_c = O[2] + t_cut * D[..., 2]
    r2_c = px_c * px_c + y_cut * y_cut
    r_c = np.sqrt(r2_c)
    in_cyl_c = r2_c <= R_cyl * R_cyl * 0.995

    val_p_c = r2_c - ap2 * pz_c * pz_c
    m_pink_cut = in_cyl_c & (np.abs(pz_c) <= H * 0.965) & (val_p_c >= kp_in) & (val_p_c <= kp_out)
    _update(t_cut, m_pink_cut, 4, np.zeros_like(t_cut), -np.ones_like(t_cut), np.zeros_like(t_cut))

    r_g_out = ag * np.abs(pz_c) + dg_out
    r_g_in = np.maximum(0.0, ag * np.abs(pz_c) - dg_in)
    m_green_cut = in_cyl_c & (np.abs(pz_c) <= H) & (r_c >= r_g_in) & (r_c <= r_g_out)
    _update(t_cut, m_green_cut, 5, np.zeros_like(t_cut), -np.ones_like(t_cut), np.zeros_like(t_cut))

    val_b_c = r2_c - ab2 * pz_c * pz_c
    m_blue_cut = in_cyl_c & (np.abs(pz_c) <= H) & (val_b_c >= kb_in) & (val_b_c <= kb_out)
    _update(t_cut, m_blue_cut, 6, np.zeros_like(t_cut), -np.ones_like(t_cut), np.zeros_like(t_cut))

    # Flat top & bottom ring caps
    dz_safe = np.where(np.abs(D[..., 2]) > 1e-12, D[..., 2], 1.0)
    for z_cap, nz_cap in ((H * 0.965, 1.0), (-H * 0.965, -1.0)):
        t_cap = np.where(np.abs(D[..., 2]) > 1e-12, (z_cap - O[2]) / dz_safe, np.nan)
        px_k = O[0] + t_cap * D[..., 0]
        py_k = O[1] + t_cap * D[..., 1]
        r2_k = px_k * px_k + py_k * py_k
        vp_k = r2_k - ap2 * z_cap * z_cap
        _update(t_cap, (r2_k <= R_cyl * R_cyl * 0.992) & (py_k >= y_cut) & (vp_k >= kp_in) & (vp_k <= kp_out), 4, 0.0, 0.0, nz_cap)

    for z_cap, nz_cap in ((H, 1.0), (-H, -1.0)):
        t_cap = np.where(np.abs(D[..., 2]) > 1e-12, (z_cap - O[2]) / dz_safe, np.nan)
        px_k = O[0] + t_cap * D[..., 0]
        py_k = O[1] + t_cap * D[..., 1]
        r2_k = px_k * px_k + py_k * py_k
        r_k = np.sqrt(r2_k)
        vb_k = r2_k - ab2 * z_cap * z_cap
        in_r_k = r2_k <= R_cyl * R_cyl * 0.998
        rg_o = ag * abs(z_cap) + dg_out
        rg_i = max(0.0, ag * abs(z_cap) - dg_in)
        _update(t_cap, in_r_k & (py_k >= y_cut) & (r_k >= rg_i) & (r_k <= rg_o), 5, 0.0, 0.0, nz_cap)
        _update(t_cap, in_r_k & (py_k >= y_cut) & (vb_k >= kb_in) & (vb_k <= kb_out), 6, 0.0, 0.0, nz_cap)

    # Shade opaque hits
    img = np.ones((height, width, 3), dtype=np.float64)
    hit = best_id > 0

    if np.any(hit):
        sid = best_id[hit]
        n = _normalize(best_n[hit])
        d_h = D[hit]
        p = best_p[hit]

        dot_v = np.sum(n * (-d_h), axis=-1)
        is_outer = dot_v >= 0.0
        n = np.where(is_outer[:, None], n, -n)

        l1 = _normalize(np.array([-0.38, -0.78, 0.50]))
        l2 = _normalize(np.array([0.62, -0.58, 0.35]))
        l3 = _normalize(np.array([0.0, -0.55, -0.82]))
        d1 = np.maximum(np.sum(n * l1, axis=-1), 0.0)
        d2 = np.maximum(np.sum(n * l2, axis=-1), 0.0)
        d3 = np.maximum(np.sum(n * l3, axis=-1), 0.0)

        r_dist = np.sqrt(p[:, 0] ** 2 + p[:, 1] ** 2)
        z_abs = np.abs(p[:, 2])

        base = np.zeros((len(sid), 3), dtype=np.float64)
        base[sid == 1] = c_pink
        base[sid == 2] = c_green
        base[sid == 3] = c_blue
        base[sid == 4] = c_pink * 0.99
        base[sid == 5] = c_green * 0.99
        base[sid == 6] = c_blue * 0.99

        ao_waist = 0.78 + 0.22 * np.clip(z_abs / 0.50, 0.0, 1.0)
        ao_radial = 0.80 + 0.20 * np.clip(r_dist / 0.75, 0.0, 1.0)

        shade = np.ones(len(sid), dtype=np.float64)

        m_p = sid == 1
        shade[m_p] = (0.68 + 0.26 * d1[m_p] + 0.12 * d2[m_p]) * (0.80 + 0.20 * np.clip(z_abs[m_p] / 0.72, 0.0, 1.0))

        m_g = sid == 2
        g_shadow = np.where(p[m_g, 2] >= 0.0, 0.95, 0.82)
        shade[m_g] = (0.70 + 0.24 * d1[m_g] + 0.12 * d2[m_g]) * g_shadow * ao_waist[m_g]

        m_b = sid == 3
        upper_b = p[m_b, 2] >= 0.0
        sh_b_up = 0.82 + 0.18 * d1[m_b] + 0.10 * d2[m_b]
        sh_b_lo = 0.44 + 0.28 * d3[m_b] + 0.16 * d1[m_b] + 0.14 * (1.0 - np.clip(z_abs[m_b] / H, 0.0, 1.0))
        shade[m_b] = np.where(upper_b, sh_b_up, sh_b_lo) * (0.85 + 0.15 * ao_radial[m_b])

        m_cut = (sid == 4) | (sid == 5) | (sid == 6)
        shade[m_cut] = 0.92 + 0.08 * d1[m_cut]

        col = np.clip(base * shade[:, None], 0.0, 1.0)
        if palette_override is None:
            m_waist = (sid == 1) & (z_abs < 0.42)
            col[m_waist] = _lerp_rgb(col[m_waist], _hex_to_rgb("#8F6472"), 0.40 * (1.0 - z_abs[m_waist] / 0.42))
            m_b_dark = (sid == 3) & (p[:, 2] < -0.50) & (r_dist < 0.72)
            col[m_b_dark] = _lerp_rgb(col[m_b_dark], _hex_to_rgb("#3C4658"), 0.42 * (1.0 - r_dist[m_b_dark] / 0.72))

        img[hit] = col

    # Analytical translucent outer cylinder (warm cream-beige enclosing all shells!)
    H_cyl_top = 1.055
    H_cyl_bot = H
    A_cy = D[..., 0] ** 2 + D[..., 1] ** 2
    B_cy = 2.0 * (O[0] * D[..., 0] + O[1] * D[..., 1])
    C_cy = O[0] ** 2 + O[1] ** 2 - R_cyl * R_cyl
    tc1, tc2 = _solve_quad_all(A_cy, B_cy, C_cy)

    # Back cylinder wall behind opaque objects (clear warm cream tint)
    pz_b = O[2] + tc2 * D[..., 2]
    m_back = np.isfinite(tc2) & (tc2 > 1e-3) & (pz_b <= H_cyl_top) & (pz_b >= -H_cyl_bot) & (tc2 < best_t)
    if np.any(m_back):
        img[m_back] = img[m_back] * 0.36 + c_cyl * 0.64

    # Front cylinder wall (light subtle veil, slightly stronger at silhouette edges)
    pz_f = O[2] + tc1 * D[..., 2]
    m_front = np.isfinite(tc1) & (tc1 > 1e-3) & (pz_f <= H_cyl_top) & (pz_f >= -H_cyl_bot) & (tc1 < best_t)
    if np.any(m_front):
        px_f = O[0] + tc1[m_front] * D[m_front, 0]
        py_f = O[1] + tc1[m_front] * D[m_front, 1]
        nf = _normalize(np.stack([px_f, py_f, np.zeros_like(px_f)], axis=-1))
        ndv = np.abs(np.sum(nf * (-D[m_front]), axis=-1))
        alpha_f = 0.13 + 0.28 * ((1.0 - ndv) ** 2.2)
        cyl_tint = c_cyl * (0.95 + 0.06 * ndv)[:, None]
        img[m_front] = img[m_front] * (1.0 - alpha_f[:, None]) + np.clip(cyl_tint, 0.0, 1.0) * alpha_f[:, None]
        rim = np.clip((0.09 - ndv) / 0.09, 0.0, 1.0) * 0.16
        img[m_front] = _lerp_rgb(img[m_front], _hex_to_rgb("#8C8A82"), rim)

    return img


def build_figure():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    use_recolor = bool(pal_env or custom_env)
    cmap_override = cmap_env if cmap_env else None
    palette_override = None
    if use_recolor:
        p = get_palette("auto")
        if len(p) >= 3:
            palette_override = list(p[:3])
    elif cmap_override is not None:
        cm = plt.get_cmap(cmap_override)
        palette_override = [
            matplotlib.colors.to_hex(cm(0.18)),
            matplotlib.colors.to_hex(cm(0.55)),
            matplotlib.colors.to_hex(cm(0.86)),
        ]

    # Exact aspect ratio matching reference image 1109 x 564 (AR = 1.9663)
    fig = plt.figure(figsize=(11.09, 5.64), facecolor="#FFFFFF")

    # Render panel f (2D saddle surface) and panel g (3D Lifshitz Fermi surfaces)
    img_f = render_saddle_panel(width=880, height=820, cmap_override=cmap_override)
    img_g = render_3d_fermi_panel(width=840, height=820, palette_override=palette_override)

    ax_f = fig.add_axes([0.100, 0.115, 0.465, 0.845])
    ax_f.imshow(img_f, interpolation="bilinear")
    ax_f.set_axis_off()

    ax_g = fig.add_axes([0.578, 0.090, 0.415, 0.875])
    ax_g.imshow(img_g, interpolation="bilinear")
    ax_g.set_axis_off()

    # Overlay crisp panel labels, Chinese titles, and 3D coordinate triads on one transparent axes
    ov = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False, xticks=[], yticks=[])
    ov.set_xlim(0.0, 1.0)
    ov.set_ylim(0.0, 1.0)
    ov.patch.set_alpha(0.0)

    ov.text(0.088, 0.898, "f", fontsize=22, fontweight="bold", ha="left", va="center", color="#000000")
    ov.text(0.578, 0.898, "g", fontsize=22, fontweight="bold", ha="left", va="center", color="#000000")

    ov.text(0.345, 0.064, "二维费米面", fontsize=17.5, ha="center", va="center", color="#111111")
    ov.text(0.788, 0.064, "三维费米面", fontsize=17.5, ha="center", va="center", color="#111111")

    arrow_kw = dict(arrowstyle="-|>,head_length=0.46,head_width=0.26", lw=1.4, color="#111111", shrinkA=0, shrinkB=0)
    for (ox, oy), z_lbl, r_lbl, x_lbl in (
        ((0.089, 0.190), "$E$", "$k_z$", "$k_x$"),
        ((0.585, 0.190), "$k_z$", "$k_y$", "$k_x$"),
    ):
        ov.annotate("", xy=(ox, oy + 0.125), xytext=(ox, oy), arrowprops=arrow_kw)
        ov.annotate("", xy=(ox + 0.056, oy), xytext=(ox, oy), arrowprops=arrow_kw)
        ov.annotate("", xy=(ox - 0.036, oy - 0.048), xytext=(ox, oy), arrowprops=arrow_kw)
        ov.text(ox, oy + 0.143, z_lbl, fontsize=16, ha="center", va="bottom", color="#111111")
        ov.text(ox + 0.050, oy - 0.022, r_lbl, fontsize=16, ha="center", va="top", color="#111111")
        ov.text(ox - 0.038, oy - 0.062, x_lbl, fontsize=16, ha="center", va="top", color="#111111")

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
