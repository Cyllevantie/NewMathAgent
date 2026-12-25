import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_cone_colors():
    """Return base RGB colors for (upper_cone, lower_cone), honoring theme recolor env vars."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 2:
            return np.array(to_rgb(pal[0]), dtype=np.float64), np.array(to_rgb(pal[1]), dtype=np.float64)
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return np.array(cmap(0.82)[:3], dtype=np.float64), np.array(cmap(0.25)[:3], dtype=np.float64)

    # Exact reference terracotta-orange and sky-blue base albedos
    upper_rgb = np.array(to_rgb("#EB8B5D"), dtype=np.float64)
    lower_rgb = np.array(to_rgb("#72B0E8"), dtype=np.float64)
    return upper_rgb, lower_rgb


def _shade_hyperboloid(
    u_grid,
    v_grid,
    sign,
    base_rgb,
    *,
    R=1.0,
    height=1.22,
    delta=0.17,
    elev_deg=15.0,
    light_dir=(0.86, 0.25, 0.44),
    ambient=0.30,
    diffuse=0.72,
    specular=0.22,
    shininess=14.0,
    inner_boost=0.14,
):
    """Exact analytical ray-cast and double-sided Phong shading of a rounded Dirac cone.

    Surface: z = z0 + sign * s * (sqrt(x^2 + y^2 + delta^2) - delta), r <= R.
    For sign=+1 (upper cone), z0 is shifted so z in [0, height].
    For sign=-1 (lower cone), z0 is shifted so z in [-height, 0].
    Screen coords: u = x_screen (right), v = y_screen (up).
    Returns RGBA float64 array of shape (H, W, 4).
    """
    theta = np.deg2rad(elev_deg)
    st, ct = np.sin(theta), np.cos(theta)

    s = height / (np.sqrt(R * R + delta * delta) - delta)
    # Place center of vertical extent at z=0
    z0 = -0.5 * sign * height

    # Ray parametrization in world coords:
    # x_w = u
    # y_w = -v * st + w * ct
    # z_w =  v * ct + w * st
    # Condition: A = sign*(z_w - z0)/s + delta >= delta, A^2 = u^2 + y_w^2 + delta^2
    c0 = sign * (v_grid * ct - z0) / s + delta
    c1 = sign * st / s
    y0 = -v_grid * st
    y1 = ct

    qa = c1 * c1 - y1 * y1
    qb = 2.0 * (c0 * c1 - y0 * y1)
    qc = c0 * c0 - y0 * y0 - u_grid * u_grid - delta * delta

    disc = qb * qb - 4.0 * qa * qc
    valid_disc = disc >= 0.0
    sqrt_disc = np.sqrt(np.maximum(disc, 0.0))

    # Since qa is always negative (c1^2 < y1^2 for modest elev), solve both roots
    w1 = np.where(valid_disc, (-qb - sqrt_disc) / (2.0 * qa), -1e9)
    w2 = np.where(valid_disc, (-qb + sqrt_disc) / (2.0 * qa), -1e9)

    def _check_root(w):
        y_w = y0 + y1 * w
        A = c0 + c1 * w
        r2 = u_grid * u_grid + y_w * y_w
        return valid_disc & (A >= delta - 1e-6) & (r2 <= R * R)

    ok1 = _check_root(w1)
    ok2 = _check_root(w2)

    # Pick closest hit to viewer (maximum w)
    w_hit = np.full_like(u_grid, -1e9)
    w_hit = np.where(ok1, np.maximum(w_hit, w1), w_hit)
    w_hit = np.where(ok2, np.maximum(w_hit, w2), w_hit)
    hit = ok1 | ok2

    rgba = np.zeros((*u_grid.shape, 4), dtype=np.float64)
    if not np.any(hit):
        return rgba

    xh = u_grid[hit]
    yh = (y0 + y1 * w_hit)[hit]
    den = np.sqrt(xh * xh + yh * yh + delta * delta)

    # Outward-ish gradient of F = sign*(z - z0) - s*(sqrt(r^2+d^2)-d) = 0
    # grad F = (-s*x/den, -s*y/den, sign)
    nx = -s * xh / den
    ny = -s * yh / den
    nz = np.full_like(xh, float(sign))
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= nlen
    ny /= nlen
    nz /= nlen

    # Rotate normal into camera coords (u, v, w)
    nu = nx
    nv = -ny * st + nz * ct
    nw = ny * ct + nz * st

    # Identify inner vs outer face before flipping toward camera
    is_inner = nw < 0.0
    if sign < 0:
        is_inner = ~is_inner

    # Flip normal to always face the viewer (double-sided lighting)
    flip = np.where(nw < 0.0, -1.0, 1.0)
    nu *= flip
    nv *= flip
    nw *= flip

    L = np.array(light_dir, dtype=np.float64)
    L /= np.linalg.norm(L)
    ndotl = nu * L[0] + nv * L[1] + nw * L[2]

    # Smooth wrap diffuse so shadows stay soft and sculptural
    wrap = np.clip((ndotl + 0.14) / 1.14, 0.0, 1.0)
    lambert = np.clip(ndotl, 0.0, 1.0)
    diff = 0.55 * lambert + 0.45 * wrap

    # Blinn-Phong specular toward viewer (0, 0, 1)
    H = L + np.array([0.0, 0.0, 1.0])
    H /= np.linalg.norm(H)
    ndoth = np.clip(nu * H[0] + nv * H[1] + nw * H[2], 0.0, 1.0)
    spec = specular * np.power(ndoth, shininess)

    # Combine ambient + diffuse per channel; brighten inner cup slightly like reference
    inner_add = np.where((sign > 0) & (flip > 0), inner_boost * np.clip(ndotl + 0.30, 0.0, 1.0), 0.0)

    # Slight warm/cool tinting toward white on bright lit zones
    shade = ambient + diffuse * diff
    rgb = base_rgb[None, :] * shade[:, None]
    # Add subtle highlight lifted toward white/pastel
    lift = spec[:, None] + inner_add[:, None]
    rgb = rgb + (1.0 - rgb) * np.clip(lift, 0.0, 0.65)

    # Deepen far shadow edge slightly for 3D crispness
    deep_shadow = np.clip(-ndotl - 0.12, 0.0, 1.0) * 0.24
    rgb *= (1.0 - deep_shadow)[:, None]

    rgb = np.clip(rgb, 0.0, 1.0)
    rgba[hit, :3] = rgb
    rgba[hit, 3] = 1.0
    return rgba


def _composite_over(dst_rgb, src_rgba, alpha_scale=1.0):
    """Alpha-composite premultiplied-straight src_rgba scaled by alpha_scale over opaque dst_rgb."""
    a = src_rgba[..., 3:4] * alpha_scale
    return src_rgba[..., :3] * a + dst_rgb * (1.0 - a)


def _render_cone_layer(canvas_w, canvas_h, ss, cx, cy, half_w, sign, base_rgb, *, elev_deg=13.5, height=1.15, delta=0.21):
    """Render one cone centered at (cx, cy) in output pixel coords into a supersampled RGBA patch."""
    R = 1.0
    scale = half_w  # world radius R=1 maps to half_w pixels
    pad_y = half_w * 1.15
    x0 = max(0, int(np.floor((cx - half_w - 4) * ss)))
    x1 = min(canvas_w * ss, int(np.ceil((cx + half_w + 4) * ss)))
    y0 = max(0, int(np.floor((cy - pad_y - 4) * ss)))
    y1 = min(canvas_h * ss, int(np.ceil((cy + pad_y + 4) * ss)))

    xs = (np.arange(x0, x1, dtype=np.float64) + 0.5) / ss
    ys = (np.arange(y0, y1, dtype=np.float64) + 0.5) / ss
    XX, YY = np.meshgrid(xs, ys)

    # Compensate slight vertical projection shift so bbox center sits cleanly at cy
    theta = np.deg2rad(elev_deg)
    v_shift = 0.5 * np.sin(theta) * sign
    u_grid = (XX - cx) / scale
    v_grid = (cy - YY) / scale + v_shift

    rgba = _shade_hyperboloid(
        u_grid,
        v_grid,
        sign=sign,
        base_rgb=base_rgb,
        R=R,
        height=height,
        delta=delta,
        elev_deg=elev_deg,
        light_dir=(0.88, 0.14, 0.45),
        ambient=0.40 if sign > 0 else 0.34,
        diffuse=0.78 if sign > 0 else 0.74,
        specular=0.24,
        shininess=12.0,
        inner_boost=0.26 if sign > 0 else 0.0,
    )
    return (y0, y1, x0, x1), rgba


def _paste_cone(canvas_ss, bounds, cone_rgba, alpha_scale=1.0):
    y0, y1, x0, x1 = bounds
    canvas_ss[y0:y1, x0:x1] = _composite_over(canvas_ss[y0:y1, x0:x1], cone_rgba, alpha_scale=alpha_scale)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00218.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Exact reference canvas size (570 x 515, ar = 1.1068)
    W, H = 570, 515
    ss = 3  # 3x supersampling for crisp publication-grade anti-aliased rims

    upper_rgb, lower_rgb = _resolve_cone_colors()

    canvas_ss = np.ones((H * ss, W * ss, 3), dtype=np.float64)

    # Geometry fitted directly to reference bounding boxes:
    # Left column: x=[0.217, 0.531] (cx=213.2 px, half_w=89.5 px)
    #   TL upper cone: y=[0.190, 0.437] (y_top=97.9, y_bot=225.1, cy=161.5)
    #   BL lower cone: y=[0.666, 0.912] (y_top=343.0, y_bot=469.7, cy=406.4)
    # Right column: x=[0.604, 0.928] (cx=436.6 px, half_w=92.3 px)
    #   TR pair: y=[0.190, 0.542] (upper y=[97.9, 225.1], lower y=[152.5, 279.2])
    #   BR pair: y=[0.556, 0.922] (upper y=[286.3, 413.5], lower y=[348.0, 474.8])

    cx_L = 0.374 * W
    hw_L = 0.156 * W
    cx_R = 0.766 * W
    hw_R = 0.161 * W

    # Exact bounding-box vertical centers matching reference proportions + clean white gap between TR & BR
    cone_params = dict(elev_deg=13.5, height=1.15, delta=0.21)
    # Approximate half-height in pixels for each column: 0.5 * (height*cos + sin) * hw
    hh_L = 0.5 * (cone_params["height"] * np.cos(np.deg2rad(cone_params["elev_deg"])) + np.sin(np.deg2rad(cone_params["elev_deg"]))) * hw_L
    hh_R = 0.5 * (cone_params["height"] * np.cos(np.deg2rad(cone_params["elev_deg"])) + np.sin(np.deg2rad(cone_params["elev_deg"]))) * hw_R

    y_top_row = 0.190 * H
    y_bot_row = 0.916 * H

    cy_TL = y_top_row + hh_L
    cy_BL = y_bot_row - hh_L

    # Right column: TR spans [0.190, 0.542], BR spans [0.562, 0.916] -> clean ~10 px white gap
    y_tr_bot = 0.542 * H
    y_br_top = 0.562 * H

    cy_TR_u = y_top_row + hh_R
    cy_TR_l = y_tr_bot - hh_R

    cy_BR_u = y_br_top + hh_R
    cy_BR_l = y_bot_row - hh_R

    # 1. Top-left: opaque upper cone
    b_tl, c_tl = _render_cone_layer(W, H, ss, cx_L, cy_TL, hw_L, +1, upper_rgb, **cone_params)
    _paste_cone(canvas_ss, b_tl, c_tl, alpha_scale=1.0)

    # 2. Bottom-left: opaque lower cone
    b_bl, c_bl = _render_cone_layer(W, H, ss, cx_L, cy_BL, hw_L, -1, lower_rgb, **cone_params)
    _paste_cone(canvas_ss, b_bl, c_bl, alpha_scale=1.0)

    # 3. Top-right: semi-transparent lower cone first, then semi-transparent upper cone on top
    b_tr_l, c_tr_l = _render_cone_layer(W, H, ss, cx_R, cy_TR_l, hw_R, -1, lower_rgb, **cone_params)
    b_tr_u, c_tr_u = _render_cone_layer(W, H, ss, cx_R, cy_TR_u, hw_R, +1, upper_rgb, **cone_params)
    _paste_cone(canvas_ss, b_tr_l, c_tr_l, alpha_scale=0.72)
    _paste_cone(canvas_ss, b_tr_u, c_tr_u, alpha_scale=0.68)

    # 4. Bottom-right: semi-transparent upper cone first, then semi-transparent lower cone on top
    b_br_u, c_br_u = _render_cone_layer(W, H, ss, cx_R, cy_BR_u, hw_R, +1, upper_rgb, **cone_params)
    b_br_l, c_br_l = _render_cone_layer(W, H, ss, cx_R, cy_BR_l, hw_R, -1, lower_rgb, **cone_params)
    _paste_cone(canvas_ss, b_br_u, c_br_u, alpha_scale=0.68)
    _paste_cone(canvas_ss, b_br_l, c_br_l, alpha_scale=0.80)

    # Keep full high-res 3x supersampled array (1710x1545) for laser-sharp rims at 240 dpi
    canvas = np.clip(canvas_ss, 0.0, 1.0)

    fig = plt.figure(figsize=(W / 100.0, H / 100.0), dpi=100, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.imshow(canvas, interpolation="bilinear", extent=[0, W, H, 0], aspect="auto")
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")

    # Panel label 'd' matching reference position and bold sans-serif style
    ax.text(
        0.068 * W,
        0.078 * H,
        "d",
        fontsize=23.0,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
        family="DejaVu Sans",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
