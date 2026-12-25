import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.collections import LineCollection
from matplotlib.patches import Polygon
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return palette colors; faithfully match reference by default, recolor under env overrides."""
    has_palette = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_palette or cmap_name:
        pal = get_palette("auto")
        cmap = plt.get_cmap(cmap_name) if cmap_name else None
        if cmap is not None:
            elastic_base = mcolors.to_hex(cmap(0.18))
            elastic_top = mcolors.to_hex(cmap(0.88))
            qens_fill = mcolors.to_hex(cmap(0.55))
            curve_dark = mcolors.to_hex(cmap(0.05))
            curve_mid = mcolors.to_hex(cmap(0.32))
            pt_color = mcolors.to_hex(cmap(0.10))
            elastic_edge = mcolors.to_hex(cmap(0.75))
        else:
            elastic_base = pal[0]
            elastic_top = "#FFFFFF"
            qens_fill = pal[1] if len(pal) > 1 else "#00A087"
            curve_dark = pal[2] if len(pal) > 2 else "#3C5488"
            curve_mid = pal[3] if len(pal) > 3 else "#7E6148"
            pt_color = pal[0]
            elastic_edge = pal[4] if len(pal) > 4 else pal[0]
        if has_palette and cmap is not None:
            # Blend palette and cmap strongly for unmistakable theme switching
            elastic_base = pal[0]
            qens_fill = pal[1] if len(pal) > 1 else mcolors.to_hex(cmap(0.62))
            elastic_top = mcolors.to_hex(cmap(0.90))
            curve_dark = pal[3] if len(pal) > 3 else "#223355"
            curve_mid = pal[2] if len(pal) > 2 else "#008877"
            pt_color = pal[0]
            elastic_edge = pal[1] if len(pal) > 1 else elastic_base
        return {
            "elastic_base": elastic_base,
            "elastic_top": elastic_top,
            "elastic_edge": elastic_edge,
            "qens_fill": qens_fill,
            "curve_dark": curve_dark,
            "curve_mid": curve_mid,
            "pt_color": pt_color,
            "err_color": pt_color,
            "recolored": True,
        }

    # Exact reference colors sampled from lib1_02978_p03.png
    return {
        "elastic_base": "#FFF54E",
        "elastic_top": "#FFFFFF",
        "elastic_edge": "#FFF54E",
        "qens_fill": "#7EE85E",
        "curve_dark": "#1B1B1B",
        "curve_mid": "#858585",
        "pt_color": "#4A4A4A",
        "err_color": "#4A4A4A",
        "recolored": False,
    }


def _make_projector():
    """
    Mild perspective projection from data coords (E, Q, I) to 2D canvas coords (X, Y).
    Matches the reference oblique-perspective camera angle:
      - E runs front-left to front-right (slightly downward-right)
      - Q runs front to back-right (upward-right)
      - I runs straight upward
    """
    # Normalize each axis to [0, 1]
    e_min, e_max = -1.62, 1.62
    q_min, q_max = 0.45, 1.65

    def project(E, Q, I):
        E = np.asarray(E, dtype=float)
        Q = np.asarray(Q, dtype=float)
        I = np.asarray(I, dtype=float)
        u = (E - e_min) / (e_max - e_min)  # 0 (left) .. 1 (right)
        v = (Q - q_min) / (q_max - q_min)  # 0 (front) .. 1 (back)

        # Gentle perspective foreshortening along Q (back slices slightly narrower & shorter)
        persp = 1.0 - 0.125 * v

        # Origin of front-left corner (E=-1.62, Q=0.45, I=0)
        x0, y0 = 0.125, 0.215
        # Axis vectors in normalized canvas space [0,1]x[0,1]
        ex, ey = 0.340, -0.095   # E direction (downward-right)
        qx, qy = 0.415, 0.340    # Q direction (upward-right)
        iz = 0.154               # I scale per unit (matches original headroom)

        # Anchor Q progression with mild perspective spacing
        v_p = v * (1.0 - 0.055 * v) / 0.945

        X = x0 + u * ex * persp + v_p * qx + 0.062 * v_p * (1.0 - u)
        # Re-tune horizontal squeeze so vertical gridlines on left wall stay vertical
        X = x0 + u * ex * persp + v_p * qx
        Y = y0 + u * ey * persp + v_p * qy + I * iz * (1.0 - 0.08 * v)
        return X, Y

    return project


def _lorentzian(x, amp, gamma):
    return amp / (1.0 + (x / gamma) ** 2)


def _elastic_profile(x, amp_g, sigma_g, amp_l, gamma_l):
    g = amp_g * np.exp(-0.5 * (x / sigma_g) ** 2)
    l = amp_l / (1.0 + (x / gamma_l) ** 2)
    return g + l


def _build_spectrum_params():
    """Parameters tuned to match the 5 Q-slices of lib1_02978_p03.png 1:1."""
    return [
        # Q,     clip_I,  el_ag, el_sg, el_al, el_gl, qens_amp, qens_gamma, bg,    noise_scale
        (0.45,   3.14,    14.5,  0.056, 1.35,  0.088, 0.25,     0.28,       0.012, 0.036),
        (0.75,   3.14,    14.2,  0.060, 1.55,  0.098, 0.49,     0.33,       0.014, 0.044),
        (1.05,   3.14,    14.8,  0.063, 1.70,  0.106, 0.48,     0.35,       0.015, 0.048),
        (1.35,   3.14,    14.5,  0.062, 1.65,  0.102, 0.45,     0.34,       0.015, 0.048),
        (1.65,   3.14,    14.0,  0.058, 1.50,  0.096, 0.37,     0.32,       0.014, 0.046),
    ]


def _draw_gradient_filled_slice(ax, X, Y_base, Y_top, base_hex, top_hex, fade_start=0.52, alpha=1.0, zorder=2):
    """Fill the polygon between (X, Y_base) and (X, Y_top) with a smooth vertical gradient fading to top_hex."""
    ymin = float(np.min(Y_base))
    ymax = float(np.max(Y_top))
    if ymax <= ymin:
        return

    # Construct clip polygon path
    px = np.concatenate([X, X[::-1]])
    py = np.concatenate([Y_base, Y_top[::-1]])
    verts = np.column_stack([px, py])
    clip_path = MplPath(verts)
    patch = PathPatch(clip_path, facecolor="none", edgecolor="none", zorder=zorder)
    ax.add_patch(patch)

    # Create RGBA vertical gradient image: solid base_hex up to fade_start, then smooth blend to top_hex
    n_rows = 256
    t = np.linspace(0.0, 1.0, n_rows)
    c0 = np.array(mcolors.to_rgb(base_hex))
    c1 = np.array(mcolors.to_rgb(top_hex))
    blend = np.clip((t - fade_start) / max(1e-6, 1.0 - fade_start), 0.0, 1.0)
    # Smooth ease-in-out fade
    blend = blend * blend * (3.0 - 2.0 * blend)
    # Keep slight transparency near very top so underlying grid barely dissolves like the reference
    a_col = np.full(n_rows, alpha, dtype=float)
    grad_rgb = (1.0 - blend[:, None]) * c0[None, :] + blend[:, None] * c1[None, :]
    img = np.ones((n_rows, 4, 4), dtype=float)
    img[:, :, :3] = grad_rgb[:, None, :]
    img[:, :, 3] = a_col[:, None]

    xmin, xmax = float(np.min(X)), float(np.max(X))
    im = ax.imshow(
        img,
        origin="lower",
        extent=[xmin, xmax, ymin, ymax],
        aspect="auto",
        interpolation="bilinear",
        zorder=zorder,
    )
    im.set_clip_path(patch)


def _draw_depth_colored_curve(ax, X, Y, I_vals, dark_hex, mid_hex, lw=1.35, zorder=5):
    """Stroke curve dark on the lower wings and medium grey on the steep elastic peak sides."""
    c_dark = np.array(mcolors.to_rgb(dark_hex))
    c_mid = np.array(mcolors.to_rgb(mid_hex))
    segs = np.stack([np.column_stack([X[:-1], Y[:-1]]), np.column_stack([X[1:], Y[1:]])], axis=1)
    i_mid = 0.5 * (I_vals[:-1] + I_vals[1:])
    t = np.clip((i_mid - 0.18) / 0.55, 0.0, 1.0)
    colors = (1.0 - t[:, None]) * c_dark[None, :] + t[:, None] * c_mid[None, :]
    lc = LineCollection(segs, colors=colors, linewidths=lw, capstyle="round", joinstyle="round", zorder=zorder)
    ax.add_collection(lc)


def _make_figure():
    colors = _resolve_colors()
    project = _make_projector()
    rng = np.random.default_rng(20260498)

    # Match reference aspect ratio 765 x 714 = 1.0714
    fig = plt.figure(figsize=(6.40, 5.97), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    e_lo, e_hi = -1.62, 1.62
    q_vals = [0.45, 0.75, 1.05, 1.35, 1.65]
    q_lo, q_hi = 0.45, 1.65
    z_max_axis = 3.12

    # --- 1. Faint 3D background gridlines (left wall, back wall, floor) ---
    grid_kw = dict(color="#DCDCDC", linestyle=(0, (1.2, 2.2)), linewidth=0.60, zorder=0.5)

    # Left wall (E = e_lo): vertical lines at each Q, horizontal lines at I = 0, 1, 2, 3
    for q in q_vals:
        xs, ys = project([e_lo, e_lo], [q, q], [0.0, z_max_axis])
        ax.plot(xs, ys, **grid_kw)
    for z in [1.0, 2.0, 3.0]:
        xs, ys = project([e_lo, e_lo], [q_lo, q_hi], [z, z])
        ax.plot(xs, ys, **grid_kw)

    # Floor plane (I = 0): lines along E at each Q, lines along Q at E = -1, 0, 1
    for q in q_vals:
        xs, ys = project([e_lo, e_hi], [q, q], [0.0, 0.0])
        ax.plot(xs, ys, **grid_kw)
    for e_tick in [-1.0, 0.0, 1.0]:
        xs, ys = project([e_tick, e_tick], [q_lo, q_hi], [0.0, 0.0])
        ax.plot(xs, ys, **grid_kw)

    # Subtle back wall vertical lines at Q = q_hi for E = -1, 0, 1
    for e_tick in [-1.0, 0.0]:
        xs, ys = project([e_tick, e_tick], [q_hi, q_hi], [0.0, z_max_axis])
        ax.plot(xs, ys, **grid_kw)
    xs, ys = project([e_lo, e_hi], [q_hi, q_hi], [3.0, 3.0])
    ax.plot(xs, ys, **grid_kw)

    # --- 2. Draw 5 waterfall slices from back (Q=1.65) to front (Q=0.45) ---
    params = _build_spectrum_params()
    E_dense = np.linspace(-1.46, 1.46, 900)

    # Render back-to-front so front curves cleanly occlude back ones
    for idx in range(len(params) - 1, -1, -1):
        Q, clip_I, el_ag, el_sg, el_al, el_gl, q_amp, q_gam, bg, nscale = params[idx]
        z_base = 10 + (len(params) - 1 - idx) * 10

        y_qens = _lorentzian(E_dense, q_amp, q_gam) + bg
        y_el = _elastic_profile(E_dense, el_ag, el_sg, el_al, el_gl)
        y_tot = y_el + y_qens

        # Clip total curve cleanly at clip_I (open-top peak cut just above Z=3)
        y_tot_clip = np.minimum(y_tot, clip_I)
        y_el_only_clip = np.minimum(y_el + bg, clip_I)
        y_qens_clip = np.minimum(y_qens, clip_I)

        X_b, Y_b = project(E_dense, np.full_like(E_dense, Q), np.zeros_like(E_dense))
        X_t, Y_t = project(E_dense, np.full_like(E_dense, Q), y_tot_clip)
        X_q, Y_q = project(E_dense, np.full_like(E_dense, Q), y_qens_clip)
        X_e, Y_e = project(E_dense, np.full_like(E_dense, Q), y_el_only_clip)

        # (a) Subtle opaque white backing behind the lower part of the curve so slices read cleanly
        poly_bg = Polygon(
            np.column_stack([np.concatenate([X_b, X_t[::-1]]), np.concatenate([Y_b, Y_t[::-1]])]),
            closed=True,
            facecolor="#FFFFFF",
            edgecolor="none",
            alpha=0.88 if idx < 4 else 0.96,
            zorder=z_base,
        )
        ax.add_patch(poly_bg)

        # (b) Elastic peak fill (yellow -> smooth fade to white at top)
        _draw_gradient_filled_slice(
            ax, X_t, Y_b, Y_t,
            base_hex=colors["elastic_base"],
            top_hex=colors["elastic_top"],
            fade_start=0.56,
            alpha=0.98,
            zorder=z_base + 1,
        )

        # (c) Quasielastic Lorentzian fill (bright green) sitting over the bottom
        poly_q = Polygon(
            np.column_stack([np.concatenate([X_b, X_q[::-1]]), np.concatenate([Y_b, Y_q[::-1]])]),
            closed=True,
            facecolor=colors["qens_fill"],
            edgecolor="none",
            alpha=0.95,
            zorder=z_base + 2,
        )
        ax.add_patch(poly_q)

        # (d) Thin yellow curve tracing the elastic component wings inside the green hump (split left/right!)
        left_wing = (E_dense < 0.0) & ((y_el + bg) <= (clip_I * 0.88))
        right_wing = (E_dense > 0.0) & ((y_el + bg) <= (clip_I * 0.88))
        ax.plot(
            X_e[left_wing], Y_e[left_wing],
            color=colors["elastic_edge"],
            linewidth=0.78,
            alpha=0.94,
            zorder=z_base + 3,
        )
        ax.plot(
            X_e[right_wing], Y_e[right_wing],
            color=colors["elastic_edge"],
            linewidth=0.78,
            alpha=0.94,
            zorder=z_base + 3,
        )

        # (e) Total model envelope: draw left and right branches separately so there is NO flat horizontal top cap!
        above = y_tot >= clip_I
        # Find leftmost and rightmost indices reaching clip_I
        if np.any(above):
            i_l = int(np.argmax(above))
            i_r = len(above) - 1 - int(np.argmax(above[::-1]))
            _draw_depth_colored_curve(
                ax, X_t[:i_l + 1], Y_t[:i_l + 1], y_tot_clip[:i_l + 1],
                dark_hex=colors["curve_dark"], mid_hex=colors["curve_mid"],
                lw=1.42, zorder=z_base + 4,
            )
            _draw_depth_colored_curve(
                ax, X_t[i_r:], Y_t[i_r:], y_tot_clip[i_r:],
                dark_hex=colors["curve_dark"], mid_hex=colors["curve_mid"],
                lw=1.42, zorder=z_base + 4,
            )
        else:
            _draw_depth_colored_curve(
                ax, X_t, Y_t, y_tot_clip,
                dark_hex=colors["curve_dark"], mid_hex=colors["curve_mid"],
                lw=1.42, zorder=z_base + 4,
            )

        # (f) Experimental scatter points with vertical error bars
        # Denser sampling on wings & shoulders, realistic missing points inside the very top of elastic spike
        e_left = np.linspace(-1.42, -0.10, 26)
        e_right = np.linspace(0.10, 1.42, 26)
        e_pts = np.concatenate([e_left, e_right])
        e_pts += rng.uniform(-0.014, 0.014, size=e_pts.size)
        e_pts = np.clip(e_pts, -1.44, 1.44)

        y_true = _elastic_profile(e_pts, el_ag, el_sg, el_al, el_gl) + _lorentzian(e_pts, q_amp, q_gam) + bg
        # Keep only points below ~1.65 (matching reference where peak points stop around I ~ 1.4-1.8)
        keep = y_true < (1.68 + 0.14 * idx)
        e_pts = e_pts[keep]
        y_true = y_true[keep]

        # Asymmetric slight tail scatter (slightly noisier on +E side, just like reference)
        asym = np.where(e_pts > 0.50, 1.65, 0.85)
        y_err = nscale * asym * (0.78 + 0.92 * np.sqrt(np.maximum(y_true, 0.03)))
        y_obs = y_true + rng.normal(0.0, y_err * 0.72)
        y_obs = np.maximum(y_obs, 0.0)

        # Project data points and error bar tips into 2D
        Xp, Yp = project(e_pts, np.full_like(e_pts, Q), y_obs)
        _, Ylo = project(e_pts, np.full_like(e_pts, Q), np.maximum(y_obs - y_err, 0.0))
        _, Yhi = project(e_pts, np.full_like(e_pts, Q), y_obs + y_err)

        # Draw error bars with tiny crisp caps
        err_segs = np.stack([np.column_stack([Xp, Ylo]), np.column_stack([Xp, Yhi])], axis=1)
        cap_w = 0.0044 * (1.0 - 0.10 * idx)
        cap_lo = np.stack([np.column_stack([Xp - cap_w, Ylo]), np.column_stack([Xp + cap_w, Ylo])], axis=1)
        cap_hi = np.stack([np.column_stack([Xp - cap_w, Yhi]), np.column_stack([Xp + cap_w, Yhi])], axis=1)
        ax.add_collection(LineCollection(err_segs, colors=colors["err_color"], linewidths=0.72, zorder=z_base + 5))
        ax.add_collection(LineCollection(cap_lo, colors=colors["err_color"], linewidths=0.72, zorder=z_base + 5))
        ax.add_collection(LineCollection(cap_hi, colors=colors["err_color"], linewidths=0.72, zorder=z_base + 5))

        ax.scatter(
            Xp, Yp,
            s=11.0 * (1.0 - 0.05 * idx),
            facecolor=colors["pt_color"],
            edgecolor="#222222" if not colors["recolored"] else colors["curve_dark"],
            linewidths=0.35,
            zorder=z_base + 6,
        )

    # --- 3. Front solid axes spines, ticks, and Chinese-localized labels ---
    axis_kw = dict(color="#111111", linewidth=0.95, solid_capstyle="round", zorder=80)

    # Vertical intensity axis at (E = e_lo, Q = q_lo)
    xs, ys = project([e_lo, e_lo], [q_lo, q_lo], [0.0, z_max_axis])
    ax.plot(xs, ys, **axis_kw)
    for z_tk in [0, 1, 2, 3]:
        xt, yt = project(e_lo, q_lo, float(z_tk))
        ax.plot([xt - 0.0085, xt + 0.004], [yt, yt], color="#111111", linewidth=0.9, zorder=81)
        ax.text(
            xt - 0.017, yt, f"{z_tk}",
            ha="right", va="center", fontsize=13.5, color="#111111", zorder=82,
        )

    # Front E-axis at (Q = q_lo, I = 0)
    xs, ys = project([e_lo, e_hi], [q_lo, q_lo], [0.0, 0.0])
    ax.plot(xs, ys, **axis_kw)
    for e_tk, lbl in [(-1.0, "−1"), (0.0, "0"), (1.0, "1")]:
        x0_t, y0_t = project(e_tk, q_lo, 0.0)
        x1_t, y1_t = project(e_tk, q_lo - 0.052, 0.0)
        ax.plot([x0_t, x1_t], [y0_t, y1_t], color="#111111", linewidth=0.9, zorder=81)
        ax.text(
            x1_t - 0.008, y1_t - 0.015, lbl,
            ha="center", va="top", fontsize=13.5, color="#111111", zorder=82,
        )

    # E-axis title (Chinese-localized, placed cleanly under the front axis)
    xe_mid, ye_mid = project(0.0, q_lo - 0.21, 0.0)
    ax.text(
        xe_mid - 0.008, ye_mid - 0.018, r"能量 $E$ (meV)",
        ha="center", va="top", fontsize=12.8, color="#111111", zorder=82,
    )

    # Right Q-axis at (E = e_hi, I = 0)
    xs, ys = project([e_hi, e_hi], [q_lo, q_hi], [0.0, 0.0])
    ax.plot(xs, ys, **axis_kw)
    for q_tk in q_vals:
        x0_t, y0_t = project(e_hi, q_tk, 0.0)
        x1_t, y1_t = project(e_hi + 0.09, q_tk, 0.0)
        ax.plot([x0_t, x1_t], [y0_t, y1_t], color="#111111", linewidth=0.9, zorder=81)
        ax.text(
            x1_t + 0.012, y1_t - 0.008, f"{q_tk:.2f}",
            ha="left", va="top", fontsize=12.8, color="#111111", zorder=82,
        )

    # Q-axis title (Chinese-localized, placed cleanly outside tick labels with generous clearance)
    xq_mid, yq_mid = project(e_hi + 0.90, 0.98, 0.0)
    ax.text(
        xq_mid + 0.105, yq_mid - 0.048, r"波矢 $Q$ ($\mathrm{\AA}^{-1}$)",
        ha="center", va="top", fontsize=12.8, color="#111111", zorder=82,
    )

    # --- 4. Panel label & condition annotation ---
    ax.text(
        0.052, 0.892, "c",
        fontsize=19.0, fontweight="bold", ha="left", va="top", color="#000000", zorder=90,
    )
    ax.text(
        0.132, 0.876, "523 K，5.9 GPa",
        fontsize=13.5, fontweight="normal", ha="left", va="top", color="#111111", zorder=90,
    )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = _make_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
