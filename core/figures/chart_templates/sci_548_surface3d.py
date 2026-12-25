import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patheffects as pe
from matplotlib.patches import FancyArrowPatch
from mpl_toolkits.mplot3d import proj3d
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _make_cmaps():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(env_pal or env_custom or env_cmap)

    if not recolor:
        cmap_a = plt.get_cmap("viridis")
        cmap_b = mcolors.LinearSegmentedColormap.from_list(
            "d00548_blue",
            ["#C2DBFA", "#8FB9F3", "#5895EA", "#2D5FA8", "#103364"],
            N=256,
        )
        cmap_c = mcolors.LinearSegmentedColormap.from_list(
            "d00548_red",
            ["#FCD0D0", "#F8A4A4", "#F27374", "#BE3E3D", "#821212"],
            N=256,
        )
        return cmap_a, cmap_b, cmap_c

    pal = get_palette("auto")
    if len(pal) < 4:
        pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F"]
    cmap_a = mcolors.LinearSegmentedColormap.from_list(
        "d00548_re_a",
        ["#FCEEEB", pal[0], "#5E1410"],
        N=256,
    )
    cmap_b = plt.get_cmap(env_cmap) if env_cmap else mcolors.LinearSegmentedColormap.from_list(
        "d00548_re_b",
        ["#EAF6F9", pal[1], pal[3]],
        N=256,
    )
    cmap_c = mcolors.LinearSegmentedColormap.from_list(
        "d00548_re_c",
        ["#E8F6F2", pal[2], pal[3]],
        N=256,
    )
    return cmap_a, cmap_b, cmap_c


def _style_3d_axes(ax, zlim, zticks, invert_z=False):
    ax.set_facecolor("none")
    ax.view_init(elev=27, azim=-46)
    ax.set_box_aspect((1.0, 1.16, 0.90))
    ax.set_proj_type("ortho")

    ax.set_xlim(0, 150)
    ax.set_ylim(0, 900)
    if invert_z:
        ax.set_zlim(zlim[1], zlim[0])
    else:
        ax.set_zlim(zlim[0], zlim[1])

    # Turn off built-in ticks/labels so we can draw pixel-exact left Z-axis,
    # non-overlapping H/S ticks, and rotated axis titles in figure space.
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_zticks([])
    ax.grid(False)

    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.fill = True
        axis.pane.set_facecolor((1.0, 1.0, 1.0, 0.0))
        axis.pane.set_edgecolor((1.0, 1.0, 1.0, 0.0))
        axis.pane.set_linewidth(0.0)
        axis.line.set_color((1.0, 1.0, 1.0, 0.0))
        axis.line.set_linewidth(0.0)
        axis._axinfo["grid"]["linewidth"] = 0.0
        axis._axinfo["tick"]["linewidth"] = {True: 0.0, False: 0.0}

    x0, x1 = 0.0, 150.0
    y0, y1 = 0.0, 900.0
    zb, zt = (zlim[1], zlim[0]) if invert_z else (zlim[0], zlim[1])
    box_kw = dict(color="#BFC3C6", linewidth=0.65, linestyle="-", zorder=0.5)
    axis_kw = dict(color="#222222", linewidth=0.88, linestyle="-", zorder=6.0)
    dot_kw = dict(color="#8A8D90", linewidth=0.60, linestyle=(0, (1.2, 2.0)), zorder=1.0)

    # Outer wireframe box (back/top edges)
    ax.plot([x0, x1], [y1, y1], [zt, zt], **box_kw)
    ax.plot([x0, x0], [y0, y1], [zt, zt], **box_kw)
    ax.plot([x0, x0], [y1, y1], [zb, zt], **box_kw)
    ax.plot([x1, x1], [y1, y1], [zb, zt], **box_kw)
    # Hidden bottom back edges (lightly dotted)
    ax.plot([x0, x1], [y1, y1], [zb, zb], **dot_kw)
    ax.plot([x0, x0], [y0, y1], [zb, zb], **dot_kw)

    # Active front edges (left Z-axis, front H-axis, front-right S-axis)
    ax.plot([x0, x0], [y0, y0], [zb, zt], **axis_kw)
    ax.plot([x0, x1], [y0, y0], [zb, zb], **axis_kw)
    ax.plot([x1, x1], [y0, y1], [zb, zb], **axis_kw)

    ax.computed_zorder = False


def _proj_to_fig(ax, fig, x, y, z):
    x2, y2, _ = proj3d.proj_transform(x, y, z, ax.get_proj())
    disp = ax.transData.transform((x2, y2))
    return fig.transFigure.inverted().transform(disp)


def _add_colorbar(fig, rect, cmap, norm, label, invert=False):
    cax = fig.add_axes(rect)
    grad = np.linspace(0, 1, 256).reshape(256, 1)
    if invert:
        grad = grad[::-1]
    cax.imshow(
        grad,
        aspect="auto",
        origin="lower",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
    )
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_edgecolor("#222222")
        sp.set_linewidth(0.75)
    cax.set_ylabel(label, fontsize=10.4, color="#111111", labelpad=8.5, linespacing=1.18)
    return cax


def _surface_fields(n_h=120, n_s=120):
    H = np.linspace(0.0, 150.0, n_h)
    S = np.linspace(0.0, 900.0, n_s)
    HH, SS = np.meshgrid(H, S)
    hn = HH / 150.0
    sn = SS / 900.0

    # Panel a: flux/current density (0 to 1.4)
    z0_a = 0.78 * (1.0 - 0.93 * hn ** 1.05)
    z1_a = 1.18 + 0.22 * (hn ** 0.85)
    c_a = 0.10 + 0.37 * (hn ** 1.15)
    f_a = (sn * (1.0 + c_a)) / (sn + c_a)
    Z_a = np.clip(z0_a + (z1_a - z0_a) * f_a, 0.0, 1.40)

    # Panel b: pressure (0 to 7 MPa), drops sharply to 0 near small S and larger H
    z_top_b = 4.35 + 2.65 * ((sn * 1.16) / (sn + 0.16))
    drop_b = 7.15 - 3.90 * (sn ** 0.86)
    Z_b = z_top_b - drop_b * (hn ** 0.60)
    Z_b = np.clip(Z_b, 0.0, 7.0)

    # Panel c: defect/vacancy concentration (10 top to 110 bottom, inverted axis)
    z_top_c = 15.2 - 3.8 * (sn ** 0.82)
    span_c = 104.0 - 42.0 * (sn ** 0.80)
    Z_c = z_top_c + span_c * (hn ** 1.18)
    Z_c = np.clip(Z_c, 10.0, 118.0)

    return H, S, HH, SS, Z_a, Z_b, Z_c


def _shade_colors(Z, cmap, vmin, vmax, light_dir=(-0.45, -0.55, 0.72), ambient=0.76, diffuse=0.28):
    norm = mcolors.Normalize(vmin=vmin, vmax=vmax, clip=True)
    rgba = cmap(norm(Z))
    # Subtle analytical shading so smooth 3D curvature reads like Nature Energy render
    gy, gx = np.gradient(Z)
    z_span = max(vmax - vmin, 1e-6)
    nx = -gx / (z_span * 0.032)
    ny = -gy / (z_span * 0.032)
    nz = np.ones_like(Z)
    nlen = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2) + 1e-12
    ld = np.array(light_dir, dtype=float)
    ld /= np.linalg.norm(ld)
    dot = np.clip((nx * ld[0] + ny * ld[1] + nz * ld[2]) / nlen, 0.0, 1.0)
    shade = np.clip(ambient + diffuse * dot, 0.65, 1.04)
    rgba[..., :3] = np.clip(rgba[..., :3] * shade[..., None], 0.0, 1.0)
    return rgba


def _contour_curve_on_s(H, S, Z, level, target="first"):
    """Extract a smooth (h, s, z) curve along the surface where Z == level."""
    hs, ss, zs = [], [], []
    if target == "along_H":
        # For each H, find S crossing
        for j in range(len(H)):
            col = Z[:, j]
            diff = col - level
            idx = np.where(np.diff(np.signbit(diff)))[0]
            if len(idx) > 0:
                i = idx[0]
                t = (level - col[i]) / (col[i + 1] - col[i] + 1e-12)
                t = float(np.clip(t, 0.0, 1.0))
                s_val = S[i] + t * (S[i + 1] - S[i])
                hs.append(H[j])
                ss.append(s_val)
                zs.append(level)
    else:
        # For each S, find H crossing
        for i in range(len(S)):
            row = Z[i, :]
            diff = row - level
            idx = np.where(np.diff(np.signbit(diff)))[0]
            if len(idx) > 0:
                j = idx[0]
                t = (level - row[j]) / (row[j + 1] - row[j] + 1e-12)
                t = float(np.clip(t, 0.0, 1.0))
                h_val = H[j] + t * (H[j + 1] - H[j])
                hs.append(h_val)
                ss.append(S[i])
                zs.append(level)
    return np.array(hs), np.array(ss), np.array(zs)


def build_figure(out_png: Path):
    cmap_a, cmap_b, cmap_c = _make_cmaps()

    # Exact reference aspect ratio: 1684 / 1432 = 1.176
    fig = plt.figure(figsize=(10.0, 8.50), facecolor="#FFFFFF")

    H, S, HH, SS, Z_a, Z_b, Z_c = _surface_fields(n_h=96, n_s=96)

    # Panel positions carefully matched to reference layout
    rect_ax_a = [0.092, 0.545, 0.395, 0.415]
    rect_ax_b = [0.575, 0.545, 0.395, 0.415]
    rect_ax_c = [0.328, 0.042, 0.395, 0.415]

    # ---------- Panel a ----------
    ax_a = fig.add_axes(rect_ax_a, projection="3d")
    zticks_a = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4]
    zlabels_a = ["0", "0.2", "0.4", "0.6", "0.8", "1.0", "1.2", "1.4"]
    _style_3d_axes(ax_a, zlim=(0.0, 1.4), zticks=zticks_a)
    fc_a = _shade_colors(Z_a, cmap_a, 0.0, 1.4, light_dir=(-0.35, -0.55, 0.75), ambient=0.84, diffuse=0.20)
    ax_a.plot_surface(
        HH, SS, Z_a,
        facecolors=fc_a,
        rstride=1, cstride=1,
        linewidth=0,
        antialiased=True,
        shade=False,
        zorder=2,
    )
    ha, sa, za = _contour_curve_on_s(H, S, Z_a, 1.0, target="along_H")
    ax_a.plot(ha, sa, za + 0.025, color="#FFFFFF", linewidth=1.6, linestyle=(0, (1.1, 1.2)), zorder=8)

    # ---------- Panel b ----------
    ax_b = fig.add_axes(rect_ax_b, projection="3d")
    zticks_b = [0, 1, 2, 3, 4, 5, 6, 7]
    zlabels_b = ["0", "1", "2", "3", "4", "5", "6", "7"]
    _style_3d_axes(ax_b, zlim=(0.0, 7.0), zticks=zticks_b)
    fc_b = _shade_colors(Z_b, cmap_b, 0.0, 7.0, light_dir=(-0.45, -0.45, 0.77), ambient=0.86, diffuse=0.18)
    Z_b_plot = np.where(Z_b > 0.01, Z_b, 0.02)
    ax_b.plot_surface(
        HH, SS, Z_b_plot,
        facecolors=fc_b,
        rstride=1, cstride=1,
        linewidth=0,
        antialiased=True,
        shade=False,
        zorder=2,
    )
    hb_list, sb_list, zb_list = [], [], []
    for j in range(len(H)):
        if Z_b[0, j] <= 0.16:
            hb_list.append(H[j])
            sb_list.append(S[0])
            zb_list.append(0.10)
    for i in range(len(S)):
        if Z_b[i, -1] <= 0.25:
            hb_list.append(H[-1])
            sb_list.append(S[i])
            zb_list.append(0.10)
    if hb_list:
        ax_b.plot(hb_list, sb_list, zb_list, color="#FFFFFF", linewidth=1.4,
                  linestyle=(0, (1.1, 1.4)), alpha=0.92, zorder=8)

    # ---------- Panel c ----------
    ax_c = fig.add_axes(rect_ax_c, projection="3d")
    zticks_c = [10, 30, 50, 70, 90, 110]
    zlabels_c = ["10", "30", "50", "70", "90", "110"]
    _style_3d_axes(ax_c, zlim=(6.0, 116.0), zticks=zticks_c, invert_z=True)
    fc_c = _shade_colors(Z_c, cmap_c, 10.0, 112.0, light_dir=(-0.4, -0.5, 0.77), ambient=0.86, diffuse=0.18)
    ax_c.plot_surface(
        HH, SS, Z_c,
        facecolors=fc_c,
        rstride=1, cstride=1,
        linewidth=0,
        antialiased=True,
        shade=False,
        zorder=2,
    )
    hc, sc, zc = _contour_curve_on_s(H, S, Z_c, 28.0, target="along_S")
    ax_c.plot(hc, sc, zc - 1.2, color="#151515", linewidth=1.5, linestyle=(0, (1.2, 1.3)), zorder=8)

    # Panel labels a, b, c
    fig.text(0.036, 0.928, "a", fontsize=16.5, fontweight="bold", color="#000000", ha="left", va="bottom")
    fig.text(0.520, 0.928, "b", fontsize=16.5, fontweight="bold", color="#000000", ha="left", va="bottom")
    fig.text(0.262, 0.425, "c", fontsize=16.5, fontweight="bold", color="#000000", ha="left", va="bottom")

    # Force a draw so 3D projection matrices are finalized before placing razor-sharp 2D axes/colorbars/arrows
    fig.canvas.draw()

    def draw_custom_axes(ax, zticks, zlabels, zb_edge, cb_cmap, cb_label, cb_invert=False, ztick_gap=0.008, cb_gap=0.044):
        # Left Z-axis ticks & labels at (0, 0, z)
        p_bot = _proj_to_fig(ax, fig, 0.0, 0.0, zticks[0])
        p_top = _proj_to_fig(ax, fig, 0.0, 0.0, zticks[-1])
        for zv, lbl in zip(zticks, zlabels):
            pt = _proj_to_fig(ax, fig, 0.0, 0.0, zv)
            # Tiny horizontal tick line pointing left
            tick_ln = plt.Line2D([pt[0] - 0.0045, pt[0]], [pt[1], pt[1]],
                                 transform=fig.transFigure, color="#222222", linewidth=0.85, zorder=12)
            fig.add_artist(tick_ln)
            fig.text(pt[0] - ztick_gap, pt[1], lbl, fontsize=8.8, color="#111111",
                     ha="right", va="center", zorder=12)

        # Vertically align colorbar directly to the Z-axis tick span
        y0_cb = min(p_bot[1], p_top[1])
        h_cb = abs(p_top[1] - p_bot[1])
        x0_cb = p_bot[0] - cb_gap
        _add_colorbar(fig, [x0_cb, y0_cb, 0.0115, h_cb], cb_cmap,
                      mcolors.Normalize(0.0, 1.0), cb_label, invert=cb_invert)

        # H-axis ticks (0..150) along front-left edge (H, 0, zb_edge)
        p_h0 = _proj_to_fig(ax, fig, 0.0, 0.0, zb_edge)
        p_h1 = _proj_to_fig(ax, fig, 150.0, 0.0, zb_edge)
        dx_h, dy_h = p_h1[0] - p_h0[0], p_h1[1] - p_h0[1]
        ang_h = np.degrees(np.arctan2(dy_h, dx_h))
        # Outward normal pointing down-left
        len_h = np.hypot(dx_h, dy_h)
        nx_h, ny_h = dy_h / len_h, -dx_h / len_h
        for hv in [30, 60, 90, 120, 150]:
            pt = _proj_to_fig(ax, fig, float(hv), 0.0, zb_edge)
            t_ln = plt.Line2D([pt[0], pt[0] + nx_h * 0.0055], [pt[1], pt[1] + ny_h * 0.0055],
                              transform=fig.transFigure, color="#222222", linewidth=0.82, zorder=12)
            fig.add_artist(t_ln)
            fig.text(pt[0] + nx_h * 0.0155, pt[1] + ny_h * 0.0155, f"{hv}",
                     fontsize=8.6, color="#111111", ha="center", va="center", zorder=12)
        # H-axis label cleanly separated below tick labels
        p_hmid = _proj_to_fig(ax, fig, 75.0, 0.0, zb_edge)
        fig.text(p_hmid[0] + nx_h * 0.068, p_hmid[1] + ny_h * 0.068,
                 "峰高 H (μm)", fontsize=9.6, color="#111111",
                 ha="center", va="center", rotation=ang_h, zorder=12)

        # S-axis ticks (0..900) along front-right edge (150, S, zb_edge)
        p_s0 = _proj_to_fig(ax, fig, 150.0, 0.0, zb_edge)
        p_s1 = _proj_to_fig(ax, fig, 150.0, 900.0, zb_edge)
        dx_s, dy_s = p_s1[0] - p_s0[0], p_s1[1] - p_s0[1]
        ang_s = np.degrees(np.arctan2(dy_s, dx_s))
        len_s = np.hypot(dx_s, dy_s)
        nx_s, ny_s = dy_s / len_s, -dx_s / len_s
        for sv in [0, 150, 300, 450, 600, 750, 900]:
            pt = _proj_to_fig(ax, fig, 150.0, float(sv), zb_edge)
            t_ln = plt.Line2D([pt[0], pt[0] + nx_s * 0.0055], [pt[1], pt[1] + ny_s * 0.0055],
                              transform=fig.transFigure, color="#222222", linewidth=0.82, zorder=12)
            fig.add_artist(t_ln)
            shift = 0.025 if sv == 0 else 0.0175
            fig.text(pt[0] + nx_s * shift, pt[1] + ny_s * shift, f"{sv}",
                     fontsize=8.6, color="#111111", ha="center", va="center", zorder=12)
        p_smid = _proj_to_fig(ax, fig, 150.0, 450.0, zb_edge)
        fig.text(p_smid[0] + nx_s * 0.072, p_smid[1] + ny_s * 0.072,
                 "峰间距 S (μm)", fontsize=9.6, color="#111111",
                 ha="center", va="center", rotation=ang_s, zorder=12)

    draw_custom_axes(ax_a, zticks_a, zlabels_a, 0.0, cmap_a,
                     "谷底通量密度\n" + r"($\mathrm{mA\,cm^{-2}}$)", cb_invert=False, ztick_gap=0.007, cb_gap=0.048)
    draw_custom_axes(ax_b, zticks_b, zlabels_b, 0.0, cmap_b,
                     "谷底压强\n(MPa)", cb_invert=False, ztick_gap=0.007, cb_gap=0.036)
    draw_custom_axes(ax_c, zticks_c, zlabels_c, 116.0, cmap_c,
                     "谷底缺陷浓度\n" + r"($\mathrm{mol\,m^{-3}}$)", cb_invert=True, ztick_gap=0.007, cb_gap=0.049)

    # Helper to draw 2D arrow in figure space from two 3D points
    def add_3d_arrow(ax, p0, p1, color="#FFFFFF", lw=1.6, head=9.5, zorder=15):
        f0 = _proj_to_fig(ax, fig, *p0)
        f1 = _proj_to_fig(ax, fig, *p1)
        arr = FancyArrowPatch(
            f0, f1,
            transform=fig.transFigure,
            arrowstyle="-|>,head_length=0.55,head_width=0.32",
            mutation_scale=head,
            linewidth=lw,
            color=color,
            shrinkA=0,
            shrinkB=0,
            zorder=zorder,
        )
        fig.add_artist(arr)

    def _interp_z(H_arr, S_arr, Z_arr, hq, sq):
        j = int(np.argmin(np.abs(H_arr - hq)))
        i = int(np.argmin(np.abs(S_arr - sq)))
        return float(Z_arr[i, j])

    # Panel a arrows pointing downward-left from Z=1.0 contour
    for h_pt in (20.0, 74.0, 128.0):
        idx = int(np.argmin(np.abs(ha - h_pt)))
        if 0 <= idx < len(ha):
            s_start = sa[idx]
            z_start = za[idx] + 0.025
            h_end = min(h_pt + 4.0, 148.0)
            s_end = max(s_start - 95.0, 10.0)
            z_end = _interp_z(H, S, Z_a, h_end, s_end) + 0.025
            add_3d_arrow(ax_a, (h_pt, s_start, z_start), (h_end, s_end, z_end),
                         color="#FFFFFF", lw=1.55, head=9.2)

    p_txt_a = _proj_to_fig(ax_a, fig, 82.0, 108.0, 0.48)
    fig.text(
        p_txt_a[0], p_txt_a[1],
        "低于基准\n几何通量",
        fontsize=9.8,
        color="#FFFFFF",
        ha="center",
        va="center",
        linespacing=1.20,
        path_effects=[pe.withStroke(linewidth=1.1, foreground="#2D2D5A", alpha=0.35)],
        zorder=20,
    )

    # Panel b arrows pointing vertically upward from Z=0 contour
    for (hb, sb) in [(32.0, 22.0), (88.0, 18.0), (144.0, 95.0)]:
        add_3d_arrow(ax_b, (hb, sb, 0.10), (hb, sb, 0.96),
                     color="#FFFFFF", lw=1.55, head=9.2)

    p_txt_b = _proj_to_fig(ax_b, fig, 88.0, 82.0, 1.48)
    fig.text(
        p_txt_b[0], p_txt_b[1],
        "高于 0 MPa",
        fontsize=10.2,
        color="#FFFFFF",
        ha="center",
        va="center",
        path_effects=[pe.withStroke(linewidth=1.1, foreground="#2E5F9E", alpha=0.28)],
        zorder=20,
    )

    # Panel c arrows pointing upward-left toward lower concentration (smaller H)
    for s_pt in (180.0, 450.0, 720.0):
        idx = int(np.argmin(np.abs(sc - s_pt)))
        if 0 <= idx < len(sc):
            h_start = hc[idx]
            z_start = zc[idx] - 1.2
            h_end = max(h_start - 18.0, 2.0)
            z_end = _interp_z(H, S, Z_c, h_end, s_pt) - 1.2
            add_3d_arrow(ax_c, (h_start, s_pt, z_start), (h_end, s_pt, z_end),
                         color="#111111", lw=1.55, head=9.2)

    # Angled annotation aligned cleanly parallel to panel c's top-left surface edge
    p_e0 = _proj_to_fig(ax_c, fig, 0.0, 0.0, 12.0)
    p_e1 = _proj_to_fig(ax_c, fig, 0.0, 900.0, 12.0)
    ang_c = np.degrees(np.arctan2(p_e1[1] - p_e0[1], p_e1[0] - p_e0[0]))
    p_txt_c = _proj_to_fig(ax_c, fig, -8.0, 390.0, 6.0)
    fig.text(
        p_txt_c[0], p_txt_c[1],
        "低于无轮廓基准的\n缺陷浓度",
        fontsize=9.6,
        color="#111111",
        ha="center",
        va="bottom",
        rotation=ang_c,
        linespacing=1.18,
        zorder=20,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
