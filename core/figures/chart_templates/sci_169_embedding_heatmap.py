import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.path import Path as MplPath
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _make_themes():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(env_pal or env_custom)
    if recolor:
        pal = get_palette("auto")
        while len(pal) < 6:
            pal = pal + pal
        hist_colors = [pal[0], pal[1], pal[2]]
        lbl_green = pal[2]
        lbl_mag = pal[0]
        lbl_gray = "#6E7378"
        div_cmap = LinearSegmentedColormap.from_list(
            "nma_div", [pal[0], "#F5F5F5", pal[2]], N=256
        )
    else:
        hist_colors = ["#6200A6", "#E76E5A", "#FBD124"]
        lbl_green = "#276419"
        lbl_mag = "#8E0152"
        lbl_gray = "#7D7D7D"
        div_cmap = plt.get_cmap("PiYG")

    if env_cmap:
        hm_cmap = plt.get_cmap(env_cmap)
        if not recolor:
            div_cmap = plt.get_cmap(env_cmap)
    else:
        hm_cmap = plt.get_cmap("gray_r")

    return {
        "hist_colors": hist_colors,
        "lbl_green": lbl_green,
        "lbl_mag": lbl_mag,
        "lbl_gray": lbl_gray,
        "div_cmap": div_cmap,
        "hm_cmap": hm_cmap,
    }


def _polygon_points(verts, n_target, rng, jitter=0.012, border_frac=0.32):
    verts = np.asarray(verts, dtype=float)
    path = MplPath(verts)
    xmin, ymin = verts.min(axis=0)
    xmax, ymax = verts.max(axis=0)
    pts = []
    # Interior stippled points
    n_int = int(n_target * (1.0 - border_frac))
    while len(pts) < n_int:
        cand = np.column_stack([
            rng.uniform(xmin, xmax, size=n_int * 3),
            rng.uniform(ymin, ymax, size=n_int * 3),
        ])
        inside = cand[path.contains_points(cand)]
        pts.extend(inside[: max(0, n_int - len(pts))])
    pts = np.asarray(pts[:n_int], dtype=float)
    # Boundary density points for crisp organic contour
    n_bd = n_target - n_int
    seg_v = np.vstack([verts, verts[0]])
    lens = np.hypot(np.diff(seg_v[:, 0]), np.diff(seg_v[:, 1]))
    cdf = np.concatenate([[0.0], np.cumsum(lens) / lens.sum()])
    u = rng.uniform(0.0, 1.0, size=n_bd)
    idx = np.clip(np.searchsorted(cdf, u, side="right") - 1, 0, len(lens) - 1)
    frac = (u - cdf[idx]) / np.maximum(lens[idx], 1e-9)
    bd = seg_v[idx] + frac[:, None] * (seg_v[idx + 1] - seg_v[idx])
    bd += rng.normal(0.0, jitter, size=bd.shape)
    all_pts = np.vstack([pts, bd])
    return all_pts, path


def _smooth_closed_curve(ctrl, samples_per_seg=18):
    ctrl = np.asarray(ctrl, dtype=float)
    n = len(ctrl)
    out = []
    for i in range(n):
        p0 = ctrl[(i - 1) % n]
        p1 = ctrl[i]
        p2 = ctrl[(i + 1) % n]
        p3 = ctrl[(i + 2) % n]
        t = np.linspace(0.0, 1.0, samples_per_seg, endpoint=False)[:, None]
        t2 = t * t
        t3 = t2 * t
        seg = 0.5 * (
            (2 * p1)
            + (-p0 + p2) * t
            + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
            + (-p0 + 3 * p1 - 3 * p2 + p3) * t3
        )
        out.append(seg)
    return np.vstack(out)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20260417)
    theme = _make_themes()
    div_cmap = theme["div_cmap"]
    hm_cmap = theme["hm_cmap"]
    hist_colors = theme["hist_colors"]
    norm01 = Normalize(vmin=0.0, vmax=1.0)

    fig = plt.figure(figsize=(11.0, 6.22), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # PANEL a: PCA horseshoe embedding + principal curve + colorbar
    # ------------------------------------------------------------------
    ax_a = fig.add_axes([0.008, 0.575, 0.194, 0.388])
    ax_a.set_facecolor("#FFFFFF")
    n_pca = 1750
    # Parameter t in [0, 1]: 0 = magenta (right arm), 1 = green (left arm)
    # Match original: GREEN on LEFT arm, WHITE on TOP arch, MAGENTA on RIGHT arm
    t_raw = rng.beta(0.90, 0.90, size=n_pca)
    theta = t_raw * np.pi * 1.12 - 0.06 * np.pi
    r_base = 0.98 + 0.04 * np.sin(theta * 2.0)
    r_noise = rng.normal(0.0, 0.18, size=n_pca)
    r = r_base + np.where(np.sin(theta) > 0.25, r_noise * 0.88, r_noise * 1.12)
    x_a = 1.00 * r * np.cos(theta) + rng.normal(0.0, 0.055, size=n_pca)
    y_a = 1.18 * r * np.sin(theta) + rng.normal(0.0, 0.055, size=n_pca)
    # Slight downward sweep of outer arms matching original arch silhouette
    y_a -= 0.16 * (x_a < -0.45) * np.abs(x_a + 0.45)
    # Sparse inner dots inside arch cavity
    n_sub = 95
    t_sub = rng.uniform(0.06, 0.94, size=n_sub)
    th_sub = t_sub * np.pi * 1.06 - 0.03 * np.pi
    r_sub = rng.uniform(0.46, 0.80, size=n_sub)
    x_a = np.concatenate([x_a, 0.92 * r_sub * np.cos(th_sub)])
    y_a = np.concatenate([y_a, 0.98 * r_sub * np.sin(th_sub)])
    t_all = np.concatenate([t_raw, t_sub])
    t_col = np.clip((t_all - 0.04) / 0.92, 0.0, 1.0)
    order = rng.permutation(len(x_a))
    ax_a.scatter(
        x_a[order], y_a[order],
        c=t_col[order], cmap=div_cmap, norm=norm01,
        s=9.0, edgecolors="#252525", linewidths=0.35, alpha=0.95, zorder=2
    )
    # Principal curve (black smooth arch inside the cloud)
    t_c = np.linspace(0.05, 0.97, 180)
    th_c = t_c * np.pi * 1.08 - 0.04 * np.pi
    xc = 0.80 * np.cos(th_c) - 0.04
    yc = 1.00 * np.sin(th_c) - 0.10
    ax_a.plot(xc, yc, color="#111111", lw=1.25, solid_capstyle="round", zorder=4)
    ax_a.set_xlim(-1.42, 1.56)
    ax_a.set_ylim(-0.76, 1.52)
    ax_a.set_xticks([])
    ax_a.set_yticks([])
    ax_a.set_aspect("equal", adjustable="box")
    ax_a.axis("off")

    # Small L-shaped PC1 / PC2 axes in bottom-right of panel a
    ox, oy, al = 0.56, -0.56, 0.44
    ax_a.plot([ox, ox + al], [oy, oy], color="#1A1A1A", lw=1.15, zorder=5)
    ax_a.plot([ox + al, ox + al], [oy, oy + al], color="#1A1A1A", lw=1.15, zorder=5)
    ax_a.text(ox + al * 0.5, oy - 0.07, "主成分 1", ha="center", va="top", fontsize=7.6, color="#1A1A1A")
    ax_a.text(ox + al + 0.09, oy + al * 0.5, "主成分 2", ha="left", va="center", rotation=90, fontsize=7.6, color="#1A1A1A")

    # Colorbar under panel a
    ax_cb_a = fig.add_axes([0.040, 0.556, 0.096, 0.019])
    grad = np.linspace(0, 1, 256).reshape(1, -1)
    ax_cb_a.imshow(grad, aspect="auto", cmap=div_cmap, norm=norm01, extent=[0, 1, 0, 1])
    for sp in ax_cb_a.spines.values():
        sp.set_edgecolor("#333333")
        sp.set_linewidth(0.75)
    ax_cb_a.set_xticks([0, 1])
    ax_cb_a.set_xticklabels(["0", "1"], fontsize=8.0, color="#111111")
    ax_cb_a.set_yticks([])
    ax_cb_a.tick_params(axis="x", length=0, pad=2.5)
    ax_cb_a.set_xlabel("伪空间坐标", fontsize=8.5, color="#111111", labelpad=1.5)

    # ------------------------------------------------------------------
    # Silhouette definitions shared between panels c and e
    # ------------------------------------------------------------------
    cor_ctrl = [
        (-0.18, 0.92), (0.04, 0.96), (0.20, 0.72), (0.22, 0.35),
        (0.28, -0.02), (0.16, -0.35), (0.05, -0.78), (-0.18, -0.82),
        (-0.32, -0.45), (-0.30, -0.10), (-0.42, 0.16), (-0.28, 0.42),
        (-0.24, 0.70),
    ]
    sag_ctrl = [
        (-0.22, 0.96), (0.02, 0.95), (0.16, 0.62), (0.20, 0.36),
        (0.42, 0.24), (0.64, 0.26), (0.58, 0.04), (0.36, -0.14),
        (0.16, -0.42), (-0.02, -0.66), (-0.24, -0.68), (-0.32, -0.36),
        (-0.48, -0.16), (-0.36, 0.12), (-0.46, 0.38), (-0.54, 0.56),
        (-0.30, 0.62),
    ]
    cor_poly = _smooth_closed_curve(cor_ctrl, samples_per_seg=14)
    sag_poly = _smooth_closed_curve(sag_ctrl, samples_per_seg=14)
    cor_mesh, cor_path = _polygon_points(cor_poly, 1450, rng, jitter=0.010, border_frac=0.35)
    sag_mesh, sag_path = _polygon_points(sag_poly, 1750, rng, jitter=0.010, border_frac=0.35)

    # ------------------------------------------------------------------
    # PANEL c: Spatial projections (Coronal / Sagittal -> 正视图 / 侧视图)
    # ------------------------------------------------------------------
    ax_cc = fig.add_axes([0.200, 0.562, 0.146, 0.365])
    ax_cs = fig.add_axes([0.338, 0.562, 0.146, 0.365])

    for ax_s, mesh, poly, title_txt, mode in [
        (ax_cc, cor_mesh, cor_poly, "正视图", "cor"),
        (ax_cs, sag_mesh, sag_poly, "侧视图", "sag"),
    ]:
        ax_s.set_facecolor("#FFFFFF")
        ax_s.scatter(mesh[:, 0], mesh[:, 1], s=0.9, c="#9E9E9E", alpha=0.55, edgecolors="none", zorder=1)
        ax_s.plot(poly[:, 0], poly[:, 1], color="#AAAAAA", lw=0.45, alpha=0.6, zorder=1)
        if mode == "cor":
            xc_pts = rng.normal(-0.04, 0.125, size=620)
            yc_pts = rng.normal(0.14, 0.40, size=620)
            xl_tail = rng.normal(-0.36, 0.22, size=85)
            yl_tail = rng.normal(-0.30, 0.26, size=85)
            xp = np.concatenate([xc_pts, xl_tail])
            yp = np.concatenate([yc_pts, yl_tail])
            val = np.clip(0.50 + 0.44 * yp + rng.normal(0.0, 0.13, size=len(yp)), 0.0, 1.0)
            keep = (np.abs(xp) < 0.88) & (yp > -0.82) & (yp < 1.06)
            xp, yp, val = xp[keep], yp[keep], val[keep]
            ax_s.scatter(
                xp, yp, s=6.5, facecolors=div_cmap(norm01(val)),
                edgecolors="#303030", linewidths=0.35, alpha=0.9, zorder=3
            )
            ax_s.set_xlim(-0.98, 0.72)
            ax_s.set_ylim(-1.14, 1.12)
            ax_s.plot([-0.88, -0.35], [-0.90, -0.90], color="#111111", lw=1.4, solid_capstyle="butt", zorder=5)
            ax_s.text(-0.615, -0.98, "0.5 单位", ha="center", va="top", fontsize=8.0, color="#111111")
        else:
            xs_out = rng.normal(-0.10, 0.17, size=220)
            ys_out = np.concatenate([
                rng.normal(0.68, 0.16, size=105),
                rng.normal(-0.46, 0.19, size=115),
            ])
            val_out = np.clip(0.50 + 0.56 * ys_out + rng.normal(0.0, 0.11, size=len(ys_out)), 0.0, 1.0)
            keep_o = (np.abs(xs_out) < 0.72) & (ys_out > -0.82) & (ys_out < 1.06)
            ax_s.scatter(
                xs_out[keep_o], ys_out[keep_o], s=6.5,
                facecolors=div_cmap(norm01(val_out[keep_o])),
                edgecolors="#303030", linewidths=0.35, alpha=0.9, zorder=2
            )
            xs_core = rng.normal(-0.10, 0.15, size=580)
            ys_core = rng.uniform(-0.34, 0.62, size=580)
            mask_c = np.abs(xs_core + 0.08) < (0.25 + 0.07 * np.sin((ys_core + 0.3) * 3.0))
            xs_core = xs_core[mask_c]
            ys_core = ys_core[mask_c]
            xs_core = xs_core - 0.12 * (ys_core > 0.32) * (ys_core - 0.32)
            ax_s.scatter(
                xs_core, ys_core, s=5.4,
                facecolors="#FFFFFF", edgecolors="#0F0F0F",
                linewidths=0.72, alpha=0.96, zorder=3
            )
            ax_s.set_xlim(-0.85, 0.85)
            ax_s.set_ylim(-1.14, 1.12)

        ax_s.set_xticks([])
        ax_s.set_yticks([])
        ax_s.set_aspect("equal", adjustable="box")
        ax_s.axis("off")
        ax_s.set_title(title_txt, fontsize=9.2, color="#111111", pad=5)

    # Colorbar under panel c (centered between both subviews)
    ax_cb_c = fig.add_axes([0.296, 0.556, 0.094, 0.019])
    ax_cb_c.imshow(grad, aspect="auto", cmap=div_cmap, norm=norm01, extent=[0, 1, 0, 1])
    for sp in ax_cb_c.spines.values():
        sp.set_edgecolor("#333333")
        sp.set_linewidth(0.75)
    ax_cb_c.set_xticks([0, 1])
    ax_cb_c.set_xticklabels(["0", "1"], fontsize=8.0, color="#111111")
    ax_cb_c.set_yticks([])
    ax_cb_c.tick_params(axis="x", length=0, pad=2.5)
    ax_cb_c.set_xlabel("伪空间坐标\n(插值估计)", fontsize=8.1, color="#111111", labelpad=1.5, linespacing=1.12)

    # ------------------------------------------------------------------
    # PANEL d: Vertical pseudospace ribbon + 3 density histograms
    # ------------------------------------------------------------------
    ax_ds = fig.add_axes([0.526, 0.598, 0.056, 0.308])
    ax_ds.set_facecolor("#FFFFFF")
    n_rib = 1900
    y_rib = rng.uniform(0.01, 0.99, size=n_rib)
    width_env = 0.19 + 0.12 * np.exp(-((y_rib - 0.90) / 0.10) ** 2) + 0.16 * np.exp(-((y_rib - 0.06) / 0.09) ** 2)
    x_rib = rng.normal(0.0, width_env * 0.62, size=n_rib)
    x_rib = np.clip(x_rib, -width_env * 1.40, width_env * 1.40)
    ord_r = rng.permutation(n_rib)
    ax_ds.scatter(
        x_rib[ord_r], y_rib[ord_r],
        c=y_rib[ord_r], cmap=div_cmap, norm=norm01,
        s=6.0, edgecolors="#222222", linewidths=0.28, alpha=0.95, zorder=2
    )
    ax_ds.set_xlim(-0.62, 0.62)
    ax_ds.set_ylim(-0.02, 1.03)
    ax_ds.set_yticks([0, 1])
    ax_ds.set_yticklabels(["0", "1"], fontsize=8.2, color="#111111")
    ax_ds.set_xticks([])
    ax_ds.spines["top"].set_visible(False)
    ax_ds.spines["right"].set_visible(False)
    ax_ds.spines["bottom"].set_visible(False)
    ax_ds.spines["left"].set_linewidth(0.8)
    ax_ds.spines["left"].set_color("#222222")
    ax_ds.tick_params(axis="y", length=3, width=0.8, pad=2.5)
    ax_ds.set_ylabel("伪空间坐标", fontsize=8.8, color="#111111", labelpad=1.0)
    ax_ds.set_xlabel("距主轴\n距离", fontsize=8.1, color="#111111", labelpad=4.0, linespacing=1.15)

    # 3 horizontal histograms sharing y = [0, 1]
    bins = np.linspace(0.0, 1.0, 56)
    centers = 0.5 * (bins[:-1] + bins[1:])
    bh = bins[1] - bins[0]

    s_a = rng.beta(3.4, 2.0, size=1400) * 0.72 + 0.27
    s_a = s_a[(s_a >= 0.27) & (s_a <= 0.96)]
    h_a, _ = np.histogram(s_a, bins=bins, density=True)
    h_a = h_a * (4.1 / max(h_a.max(), 1e-6))

    s_b = np.concatenate([
        rng.beta(2.3, 4.2, size=1100) * 0.85 + 0.10,
        rng.uniform(0.14, 0.95, size=220),
    ])
    s_b = s_b[(s_b >= 0.10) & (s_b <= 0.97)]
    h_b, _ = np.histogram(s_b, bins=bins, density=True)
    h_b = h_b * (3.7 / max(h_b.max(), 1e-6))

    s_c = np.concatenate([
        rng.gamma(shape=1.8, scale=0.055, size=1400) + 0.015,
        rng.uniform(0.15, 0.88, size=130),
    ])
    s_c = s_c[(s_c >= 0.01) & (s_c <= 0.92)]
    h_c, _ = np.histogram(s_c, bins=bins, density=True)
    h_c = h_c * (5.0 / max(h_c.max(), 1e-6))

    hist_specs = [
        ("子区 A", h_a, hist_colors[0], 0.610, True),
        ("子区 B", h_b, hist_colors[1], 0.672, False),
        ("子区 C", h_c, hist_colors[2], 0.734, False),
    ]
    for title_h, vals, col_h, left_x, show_scale in hist_specs:
        ax_h = fig.add_axes([left_x, 0.598, 0.056, 0.308])
        ax_h.set_facecolor("#FFFFFF")
        ax_h.barh(centers, vals, height=bh * 1.02, color=col_h, edgecolor="none", align="center")
        ax_h.set_xlim(0, 5.4)
        ax_h.set_ylim(-0.02, 1.03)
        ax_h.set_yticks([])
        ax_h.spines["top"].set_visible(False)
        ax_h.spines["right"].set_visible(False)
        ax_h.spines["left"].set_visible(False)
        if show_scale:
            ax_h.spines["bottom"].set_visible(True)
            ax_h.spines["bottom"].set_color("#222222")
            ax_h.spines["bottom"].set_linewidth(0.8)
            ax_h.spines["bottom"].set_bounds(0, 5)
            ax_h.set_xticks([0, 5])
            ax_h.set_xticklabels(["0", "5"], fontsize=8.0, color="#111111")
            ax_h.tick_params(axis="x", length=3, direction="in", width=0.8, pad=3.5)
            ax_h.set_xlabel("分布密度", fontsize=8.3, color="#111111", labelpad=3.0)
        else:
            ax_h.spines["bottom"].set_visible(False)
            ax_h.set_xticks([])
        ax_h.set_title(title_h, fontsize=8.6, color="#111111", pad=5.0)

    fig.text(0.698, 0.946, "主干网络输出至：", ha="center", va="center", fontsize=8.8, color="#111111")

    # ------------------------------------------------------------------
    # PANEL e: Dual silhouettes with directional gradient vectors & ellipses
    # ------------------------------------------------------------------
    ax_ec = fig.add_axes([0.800, 0.590, 0.098, 0.330])
    ax_es = fig.add_axes([0.892, 0.590, 0.104, 0.330])

    # Left view (front/coronal)
    ax_ec.set_facecolor("#FFFFFF")
    ax_ec.scatter(cor_mesh[:, 0], cor_mesh[:, 1], s=0.9, c="#8F8F8F", alpha=0.58, edgecolors="none", zorder=1)
    ax_ec.plot(cor_poly[:, 0], cor_poly[:, 1], color="#9B9B9B", lw=0.45, alpha=0.7, zorder=1)
    origin_c = np.array([-0.08, 0.02])
    # Black vector (nearly vertical)
    tip_c1 = np.array([-0.13, 1.06])
    # Gray vector (tilted right)
    tip_c2 = np.array([0.19, 0.90])
    # Faint uncertainty cones
    ax_ec.plot([origin_c[0], tip_c1[0] - 0.10], [origin_c[1], tip_c1[1]], color="#111111", lw=0.35, alpha=0.32, zorder=2)
    ax_ec.plot([origin_c[0], tip_c1[0] + 0.10], [origin_c[1], tip_c1[1]], color="#111111", lw=0.35, alpha=0.32, zorder=2)
    ax_ec.plot([origin_c[0], tip_c2[0] - 0.13], [origin_c[1], tip_c2[1] - 0.03], color="#666666", lw=0.35, alpha=0.32, zorder=2)
    ax_ec.plot([origin_c[0], tip_c2[0] + 0.14], [origin_c[1], tip_c2[1] + 0.02], color="#666666", lw=0.35, alpha=0.32, zorder=2)
    ax_ec.annotate(
        "", xy=tip_c1, xytext=origin_c,
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.25, mutation_scale=10, shrinkA=0, shrinkB=0),
        zorder=4
    )
    ax_ec.annotate(
        "", xy=tip_c2, xytext=origin_c,
        arrowprops=dict(arrowstyle="-|>", color="#7D7D7D", lw=1.25, mutation_scale=10, shrinkA=0, shrinkB=0),
        zorder=3
    )
    e_c1 = patches.Ellipse(tip_c1, width=0.22, height=0.055, angle=4, facecolor="#111111", edgecolor="none", zorder=5)
    e_c2 = patches.Ellipse(tip_c2, width=0.36, height=0.145, angle=-10, facecolor="#8C8C8C", edgecolor="none", alpha=0.95, zorder=4)
    ax_ec.add_patch(e_c1)
    ax_ec.add_patch(e_c2)
    ax_ec.set_xlim(-0.58, 0.56)
    ax_ec.set_ylim(-0.92, 1.24)
    ax_ec.set_xticks([])
    ax_ec.set_yticks([])
    ax_ec.set_aspect("equal", adjustable="box")
    ax_ec.axis("off")

    # Right view (side/sagittal)
    ax_es.set_facecolor("#FFFFFF")
    ax_es.scatter(sag_mesh[:, 0], sag_mesh[:, 1], s=0.9, c="#8F8F8F", alpha=0.58, edgecolors="none", zorder=1)
    ax_es.plot(sag_poly[:, 0], sag_poly[:, 1], color="#9B9B9B", lw=0.45, alpha=0.7, zorder=1)
    origin_s = np.array([-0.08, 0.00])
    tip_s1 = np.array([0.08, 0.96])
    tip_s2 = np.array([0.27, 0.80])
    ax_es.annotate(
        "", xy=tip_s1, xytext=origin_s,
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.25, mutation_scale=10, shrinkA=0, shrinkB=0),
        zorder=4
    )
    ax_es.annotate(
        "", xy=tip_s2, xytext=origin_s,
        arrowprops=dict(arrowstyle="-|>", color="#7D7D7D", lw=1.25, mutation_scale=10, shrinkA=0, shrinkB=0),
        zorder=3
    )
    e_s1 = patches.Ellipse(tip_s1, width=0.22, height=0.04, angle=-16, facecolor="#111111", edgecolor="none", zorder=5)
    e_s2 = patches.Ellipse(tip_s2, width=0.33, height=0.095, angle=-26, facecolor="#8C8C8C", edgecolor="none", alpha=0.95, zorder=4)
    ax_es.add_patch(e_s1)
    ax_es.add_patch(e_s2)
    ax_es.set_xlim(-0.68, 0.78)
    ax_es.set_ylim(-0.92, 1.24)
    ax_es.set_xticks([])
    ax_es.set_yticks([])
    ax_es.set_aspect("equal", adjustable="box")
    ax_es.axis("off")
    # Scale bar under right silhouette
    ax_es.plot([0.08, 0.66], [-0.74, -0.74], color="#111111", lw=1.4, solid_capstyle="butt", zorder=5)
    ax_es.text(0.37, -0.84, "0.5 单位", ha="center", va="top", fontsize=8.0, color="#111111")

    # ------------------------------------------------------------------
    # PANEL b: Full-width heatmap (48 indicators x 80 pseudospace bins)
    # ------------------------------------------------------------------
    n_cols = 48
    n_rows = 80
    ys = np.linspace(0.0, 1.0, n_rows)  # bottom=0, top=1
    mat = np.zeros((n_rows, n_cols), dtype=float)

    # Columns 0..19: high-phase (dark at top y=1, light at bottom y=0)
    centers_g = np.array([
        0.44, 0.52, 0.42, 0.49, 0.55, 0.59, 0.57, 0.62, 0.66, 0.63,
        0.69, 0.64, 0.75, 0.70, 0.74, 0.76, 0.74, 0.77, 0.82, 0.85,
    ])
    widths_g = np.array([
        0.22, 0.21, 0.18, 0.20, 0.20, 0.22, 0.19, 0.19, 0.20, 0.18,
        0.18, 0.17, 0.17, 0.16, 0.15, 0.16, 0.14, 0.13, 0.11, 0.09,
    ])
    for j in range(20):
        col = 1.0 / (1.0 + np.exp(-(ys - centers_g[j]) / widths_g[j]))
        col = np.clip((col - 0.12) / 0.80, 0.0, 1.0)
        if j >= 12:
            col = col * 0.94 + 0.08 * np.exp(-((ys - 0.97) / 0.04) ** 2)
        if j <= 2:
            col = np.clip(col + 0.08 * (1.0 - ys), 0, 1)
        mat[:, j] = col

    # Columns 20..27: transition (pale middle, crisp dark edge caps at top & bottom)
    for k, j in enumerate(range(20, 28)):
        base = 0.05 + 0.10 * (1.0 - np.abs(ys - 0.50) * 1.6)
        base = np.clip(base, 0.02, 0.16)
        if k in (0, 2, 3, 5):
            rim_top = 0.82 * np.exp(-((ys - 0.99) / 0.028) ** 2)
            rim_bot = 0.82 * np.exp(-((ys - 0.01) / 0.028) ** 2)
            col = np.clip(base + rim_top + rim_bot, 0.0, 1.0)
        elif k == 6:
            rim_top = 0.92 * np.exp(-((ys - 0.985) / 0.032) ** 2)
            rim_bot = 0.90 * np.exp(-((ys - 0.015) / 0.032) ** 2)
            col = np.clip(base * 0.7 + rim_top + rim_bot, 0.0, 1.0)
        elif k == 7:
            col = np.clip(0.10 + 0.28 * np.exp(-((ys - 0.02) / 0.10) ** 2), 0.0, 0.52)
        else:
            rim_top = 0.68 * np.exp(-((ys - 0.99) / 0.028) ** 2)
            rim_bot = 0.58 * np.exp(-((ys - 0.01) / 0.028) ** 2)
            col = np.clip(base * 0.6 + rim_top + rim_bot, 0.0, 1.0)
        mat[:, j] = col

    # Columns 28..47: low-phase (dark at bottom y=0, light at top y=1)
    centers_m = np.array([
        0.04, 0.07, 0.14, 0.20, 0.24, 0.26, 0.29, 0.28, 0.31, 0.33,
        0.37, 0.35, 0.33, 0.38, 0.42, 0.44, 0.43, 0.46, 0.50, 0.52,
    ])
    widths_m = np.array([
        0.09, 0.10, 0.12, 0.12, 0.14, 0.13, 0.14, 0.15, 0.13, 0.14,
        0.16, 0.16, 0.15, 0.18, 0.18, 0.19, 0.20, 0.20, 0.20, 0.21,
    ])
    for k, j in enumerate(range(28, 48)):
        col = 1.0 / (1.0 + np.exp((ys - centers_m[k]) / widths_m[k]))
        col = np.clip((col - 0.10) / 0.80, 0.0, 1.0)
        if k <= 2:
            col = col * 0.60 + 0.03
        elif k <= 8:
            col = np.clip(col + 0.22 * np.exp(-((ys - 0.02) / 0.06) ** 2), 0.0, 1.0)
        else:
            col = np.clip(col + 0.12 * np.exp(-((ys - 0.03) / 0.08) ** 2), 0.0, 1.0)
        mat[:, j] = col

    # Add realistic subtle row-band texture
    noise = rng.normal(0.0, 0.022, size=mat.shape)
    row_drift = rng.normal(0.0, 0.014, size=(n_rows, 1))
    mat = np.clip(mat + noise + row_drift, 0.0, 1.0)

    # Desensitized Chinese technical indicator names (48 total: 20 high, 8 transition, 20 low)
    labels_b = (
        [f"高相A{i:02d}" for i in range(1, 21)]
        + [f"过渡M{i:02d}" for i in range(1, 9)]
        + [f"低相B{i:02d}" for i in range(1, 21)]
    )
    label_colors = (
        [theme["lbl_green"]] * 20
        + [theme["lbl_gray"]] * 8
        + [theme["lbl_mag"]] * 20
    )

    ax_b = fig.add_axes([0.044, 0.145, 0.890, 0.270])
    ax_b.imshow(
        mat, origin="lower", aspect="auto", cmap=hm_cmap, norm=norm01,
        interpolation="nearest", extent=[-0.5, n_cols - 0.5, 0.0, 1.0]
    )
    ax_b.set_yticks([0.0, 1.0])
    ax_b.set_yticklabels(["0", "1"], fontsize=8.4, color="#111111")
    ax_b.set_ylabel("伪空间坐标", fontsize=9.0, color="#111111", labelpad=4.0)
    ax_b.set_xticks(np.arange(n_cols))
    ax_b.set_xticklabels(labels_b, rotation=90, ha="center", va="top", fontsize=7.5)
    for tick_lbl, col_t in zip(ax_b.get_xticklabels(), label_colors):
        tick_lbl.set_color(col_t)
    ax_b.tick_params(axis="x", length=3.0, width=0.7, color="#333333", pad=4.0)
    ax_b.tick_params(axis="y", length=3.0, width=0.7, color="#333333", pad=3.0)
    for sp in ax_b.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor("#444444")
        sp.set_linewidth(0.75)

    # Vertical colorbar on the right of panel b (label on left, ticks on right)
    ax_cb_b = fig.add_axes([0.960, 0.145, 0.011, 0.270])
    vgrad = np.linspace(0, 1, 256).reshape(-1, 1)
    ax_cb_b.imshow(vgrad, origin="lower", aspect="auto", cmap=hm_cmap, norm=norm01, extent=[0, 1, 0, 1])
    for sp in ax_cb_b.spines.values():
        sp.set_edgecolor("#333333")
        sp.set_linewidth(0.75)
    ax_cb_b.set_xticks([])
    ax_cb_b.set_yticks([0.0, 1.0])
    ax_cb_b.set_yticklabels(["0", "1"], fontsize=8.2, color="#111111")
    ax_cb_b.yaxis.tick_right()
    ax_cb_b.tick_params(axis="y", length=0, pad=2.5)
    ax_cb_b.set_ylabel("相对特征强度", fontsize=8.5, color="#111111", labelpad=5.0)
    ax_cb_b.yaxis.set_label_position("left")

    # ------------------------------------------------------------------
    # Panel labels (Nature bold lowercase)
    # ------------------------------------------------------------------
    panel_labels = [
        ("a", 0.008, 0.966),
        ("b", 0.008, 0.432),
        ("c", 0.214, 0.966),
        ("d", 0.500, 0.966),
        ("e", 0.818, 0.966),
    ]
    for ch, px, py in panel_labels:
        fig.text(px, py, ch, fontsize=12.5, fontweight="bold", ha="left", va="center", color="#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
