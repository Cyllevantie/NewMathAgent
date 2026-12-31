# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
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


def _build_colormap():
    """Return continuous colormap supporting theme recolor env vars."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        base_cmap = plt.get_cmap(cmap_env)
        return LinearSegmentedColormap.from_list(
            "recolor_seq", base_cmap(np.linspace(0.08, 0.96, 256))
        )

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or cust_env:
        pal = get_palette("auto")
        if len(pal) >= 3:
            stops = [pal[0], pal[1], pal[2]]
        elif len(pal) == 2:
            stops = [pal[0], pal[1]]
        else:
            stops = ["#D8E2EC", pal[0]]
        return LinearSegmentedColormap.from_list("palette_seq", stops, N=256)

    # Exact reference muted light-gray -> soft lavender -> dusty-violet ramp
    return LinearSegmentedColormap.from_list(
        "ref_purple",
        [
            (0.00, "#E0DFE2"),
            (0.24, "#D7D0DE"),
            (0.45, "#C3B4D3"),
            (0.66, "#A38CC2"),
            (0.84, "#7C62AD"),
            (1.00, "#5C439A"),
        ],
        N=256,
    )


def _sample_embedding(rng, n_target=3400):
    """Synthesize a crisp 2D manifold point cloud matching the reference silhouette."""
    # (cx, cy, sx, sy, angle_deg, weight)
    blobs = [
        # Left bulbous lobe (fuller top-left & softer eyelet near (0.20, 0.59))
        (0.155, 0.740, 0.072, 0.056, 10, 0.95),
        (0.258, 0.770, 0.064, 0.052, -6, 0.85),
        (0.095, 0.615, 0.042, 0.078, -5, 0.82),
        (0.150, 0.500, 0.058, 0.048, -14, 0.80),
        (0.285, 0.650, 0.054, 0.068, 16, 0.88),
        (0.320, 0.555, 0.046, 0.064, 22, 0.65),
        # Neck / bridge into main dome
        (0.388, 0.745, 0.064, 0.068, 8, 1.18),
        (0.420, 0.600, 0.056, 0.070, 10, 1.05),
        (0.460, 0.460, 0.052, 0.058, -18, 0.92),
        # Upper-central and upper-right dome (full & rounded)
        (0.525, 0.828, 0.088, 0.066, 4, 1.72),
        (0.648, 0.780, 0.090, 0.076, -16, 1.80),
        (0.760, 0.675, 0.078, 0.078, -30, 1.55),
        # Central & right body
        (0.578, 0.590, 0.090, 0.086, -10, 1.85),
        (0.708, 0.515, 0.092, 0.084, -12, 1.90),
        (0.828, 0.495, 0.068, 0.082, -8, 1.48),
        # Far-right flank bulge
        (0.895, 0.465, 0.038, 0.074, 8, 0.78),
        (0.848, 0.365, 0.052, 0.060, 26, 0.80),
        # Lower central-right lobe / peninsula
        (0.572, 0.365, 0.068, 0.068, -22, 1.28),
        (0.678, 0.300, 0.074, 0.062, 14, 1.32),
        (0.762, 0.278, 0.050, 0.048, 22, 0.72),
        (0.602, 0.208, 0.056, 0.048, -14, 0.92),
        (0.688, 0.198, 0.046, 0.040, 16, 0.65),
        # Bottom narrow rim
        (0.610, 0.140, 0.040, 0.026, 0, 0.30),
    ]
    weights = np.array([b[5] for b in blobs], dtype=float)
    weights /= weights.sum()

    pts_x, pts_y = [], []
    while len(pts_x) < n_target:
        idx = rng.choice(len(blobs), size=1000, p=weights)
        u = rng.normal(size=1000)
        v = rng.normal(size=1000)
        bx = np.array([blobs[i][0] for i in idx])
        by = np.array([blobs[i][1] for i in idx])
        sx = np.array([blobs[i][2] for i in idx])
        sy = np.array([blobs[i][3] for i in idx])
        ang = np.deg2rad(np.array([blobs[i][4] for i in idx]))

        dx = u * sx
        dy = v * sy
        x = bx + dx * np.cos(ang) - dy * np.sin(ang)
        y = by + dx * np.sin(ang) + dy * np.cos(ang)

        # Gentle nonlinear warp for organic manifold feel
        x = x + 0.012 * np.sin(y * 7.2 + 0.4)
        y = y + 0.010 * np.cos(x * 6.5 - 0.3)

        # Bounds check
        keep = (x > 0.028) & (x < 0.968) & (y > 0.095) & (y < 0.955)

        # Carve concave lower-left bay ("gulf")
        gulf = ((x - 0.300) / 0.165) ** 2 + ((y - 0.268) / 0.195) ** 2
        keep &= gulf > 1.0

        # Subtle airy eyelet inside left wing (softer than hard hole)
        eye = ((x - 0.205) / 0.048) ** 2 + ((y - 0.590) / 0.044) ** 2
        eye_prob = np.clip((eye - 0.20) / 0.90, 0.0, 1.0)
        keep &= rng.random(len(x)) < eye_prob

        # Soft upper-left & upper-right silhouette trim
        ul = ((x - 0.23) / 0.20) ** 2 + ((y - 0.72) / 0.21) ** 2
        top_cut = (x < 0.34) & (y > 0.80) & (ul > 0.96)
        keep &= ~top_cut

        ur = ((x - 0.905) / 0.13) ** 2 + ((y - 0.87) / 0.20) ** 2
        keep &= ur > 0.88

        # Gentle shallow dip between left wing and upper dome
        saddle = ((x - 0.325) / 0.056) ** 2 + ((y - 0.955) / 0.095) ** 2
        keep &= saddle > 1.0

        # Keep lower-left edge of right tail crisply scalloped
        tail_left = (y < 0.39) & (x < 0.435 + 0.27 * (0.39 - y))
        keep &= ~tail_left

        # Soft outer bottom-right slope
        br_slope = (y < 0.26) & (x > 0.74 + 0.52 * (y - 0.13))
        keep &= ~br_slope

        pts_x.extend(x[keep].tolist())
        pts_y.extend(y[keep].tolist())

    x_arr = np.array(pts_x[:n_target], dtype=float)
    y_arr = np.array(pts_y[:n_target], dtype=float)

    # Add sparse dangling bottom stem + a handful of isolated outliers
    n_stem = 26
    stem_y = rng.uniform(0.012, 0.118, size=n_stem)
    stem_x = rng.normal(0.618, 0.022, size=n_stem) + 0.020 * (stem_y - 0.06)
    out_x = np.array([0.365, 0.388, 0.425, 0.482, 0.535, 0.558, 0.692, 0.645, 0.175, 0.280, 0.352, 0.505])
    out_y = np.array([0.215, 0.178, 0.115, 0.065, 0.028, 0.105, 0.072, 0.032, 0.402, 0.398, 0.362, 0.092])

    x_all = np.concatenate([x_arr, stem_x, out_x])
    y_all = np.concatenate([y_arr, stem_y, out_y])
    return x_all, y_all


def _gauss2d(x, y, cx, cy, sx, sy, amp=1.0, angle_deg=0.0):
    ang = np.deg2rad(angle_deg)
    dx = x - cx
    dy = y - cy
    xr = dx * np.cos(ang) + dy * np.sin(ang)
    yr = -dx * np.sin(ang) + dy * np.cos(ang)
    return amp * np.exp(-0.5 * ((xr / sx) ** 2 + (yr / sy) ** 2))


def _make_panel_signals(x, y, seed=107):
    """Create 15 distinct spatial expression patterns matching the reference 3x5 grid."""
    rng = np.random.default_rng(seed)

    def finalize(field, dropout=0.32, noise_sd=0.22, gamma=1.0, floor=0.0, scale=1.0, base_bias=0.0):
        # Continuous intensity + realistic sparse dropout so low points remain soft gray
        raw = base_bias + field * scale + rng.normal(0.0, noise_sd, size=x.shape)
        val = np.clip(raw, 0.0, 1.0) ** gamma
        # Higher-signal zones are less likely to drop out
        keep_prob = np.clip((1.0 - dropout) + 0.58 * val, 0.08, 0.98)
        mask = rng.random(x.shape) < keep_prob
        out = np.where(mask, val, rng.uniform(0.0, 0.10, size=x.shape))
        if floor > 0.0:
            out = np.clip(floor + (1.0 - floor) * out, 0.0, 1.0)
        return np.clip(out, 0.0, 1.0)

    panels = [
        # Row 1
        ("抑制响应", finalize(
            _gauss2d(x, y, 0.63, 0.62, 0.23, 0.22, 0.90)
            + _gauss2d(x, y, 0.21, 0.68, 0.14, 0.13, 0.68)
            + _gauss2d(x, y, 0.66, 0.31, 0.14, 0.14, 0.62)
            + _gauss2d(x, y, 0.84, 0.45, 0.10, 0.15, 0.45),
            dropout=0.28, noise_sd=0.24, gamma=0.95, scale=0.88, base_bias=0.04
        )),
        ("记忆稳态", finalize(
            _gauss2d(x, y, 0.56, 0.20, 0.085, 0.085, 0.82)
            + _gauss2d(x, y, 0.29, 0.62, 0.075, 0.075, 0.28)
            + _gauss2d(x, y, 0.68, 0.62, 0.16, 0.16, 0.16),
            dropout=0.68, noise_sd=0.21, gamma=1.15, scale=0.95
        )),
        ("主频增益", finalize(
            _gauss2d(x, y, 0.58, 0.76, 0.19, 0.16, 0.95, -18)
            + _gauss2d(x, y, 0.21, 0.69, 0.15, 0.14, 0.78)
            + _gauss2d(x, y, 0.75, 0.54, 0.14, 0.15, 0.42),
            dropout=0.28, noise_sd=0.22, gamma=0.92, scale=0.92, base_bias=0.02
        )),
        ("累积偏移", finalize(
            _gauss2d(x, y, 0.63, 0.66, 0.22, 0.20, 0.72)
            + _gauss2d(x, y, 0.20, 0.66, 0.14, 0.13, 0.66)
            + _gauss2d(x, y, 0.57, 0.25, 0.12, 0.11, 0.78)
            + _gauss2d(x, y, 0.84, 0.47, 0.10, 0.14, 0.48),
            dropout=0.38, noise_sd=0.25, gamma=1.00, scale=0.86
        )),
        ("热耗散项", finalize(
            _gauss2d(x, y, 0.82, 0.38, 0.10, 0.14, 1.05, 18)
            + _gauss2d(x, y, 0.68, 0.23, 0.11, 0.10, 0.78)
            + _gauss2d(x, y, 0.21, 0.67, 0.14, 0.13, 0.72)
            + _gauss2d(x, y, 0.47, 0.74, 0.12, 0.12, 0.56)
            - _gauss2d(x, y, 0.70, 0.70, 0.13, 0.12, 0.38),
            dropout=0.32, noise_sd=0.23, gamma=0.96, scale=0.94
        )),
        # Row 2
        ("衰减速率", finalize(
            _gauss2d(x, y, 0.69, 0.67, 0.18, 0.16, 0.92, -28)
            + _gauss2d(x, y, 0.80, 0.44, 0.11, 0.14, 0.76)
            + _gauss2d(x, y, 0.21, 0.66, 0.13, 0.13, 0.60),
            dropout=0.36, noise_sd=0.23, gamma=0.98, scale=0.90
        )),
        ("基态势能", finalize(
            _gauss2d(x, y, 0.56, 0.19, 0.088, 0.082, 1.00, -15)
            + _gauss2d(x, y, 0.28, 0.62, 0.068, 0.058, 0.56)
            + _gauss2d(x, y, 0.63, 0.07, 0.045, 0.060, 0.62),
            dropout=0.66, noise_sd=0.20, gamma=1.10, scale=0.98
        )),
        ("输出幅值", finalize(
            _gauss2d(x, y, 0.62, 0.74, 0.20, 0.17, 0.95, -20)
            + _gauss2d(x, y, 0.80, 0.48, 0.12, 0.16, 0.88)
            + _gauss2d(x, y, 0.22, 0.68, 0.14, 0.13, 0.78)
            + _gauss2d(x, y, 0.69, 0.30, 0.11, 0.11, 0.50),
            dropout=0.28, noise_sd=0.22, gamma=0.92, scale=0.92, base_bias=0.02
        )),
        ("耦合负荷", finalize(
            _gauss2d(x, y, 0.66, 0.69, 0.18, 0.16, 0.72, -18)
            + _gauss2d(x, y, 0.82, 0.48, 0.11, 0.13, 0.70)
            + _gauss2d(x, y, 0.20, 0.65, 0.13, 0.13, 0.68)
            - _gauss2d(x, y, 0.56, 0.24, 0.14, 0.12, 0.36),
            dropout=0.40, noise_sd=0.24, gamma=1.02, scale=0.90
        )),
        ("阈值漂移", finalize(
            _gauss2d(x, y, 0.61, 0.68, 0.14, 0.14, 0.66)
            + _gauss2d(x, y, 0.22, 0.65, 0.12, 0.12, 0.34)
            + _gauss2d(x, y, 0.65, 0.34, 0.12, 0.12, 0.24),
            dropout=0.52, noise_sd=0.24, gamma=1.12, scale=0.92
        )),
        # Row 3
        ("周期模态", finalize(
            _gauss2d(x, y, 0.145, 0.625, 0.108, 0.155, 1.12, -10)
            + _gauss2d(x, y, 0.250, 0.735, 0.088, 0.085, 0.76)
            + _gauss2d(x, y, 0.165, 0.495, 0.085, 0.070, 0.68)
            + _gauss2d(x, y, 0.55, 0.48, 0.18, 0.18, 0.06),
            dropout=0.64, noise_sd=0.20, gamma=1.08, scale=0.96
        )),
        ("长程记忆", finalize(
            _gauss2d(x, y, 0.73, 0.36, 0.14, 0.16, 0.68, 12)
            + _gauss2d(x, y, 0.63, 0.22, 0.12, 0.11, 0.64)
            + _gauss2d(x, y, 0.21, 0.64, 0.13, 0.13, 0.38)
            + _gauss2d(x, y, 0.85, 0.47, 0.10, 0.12, 0.44),
            dropout=0.46, noise_sd=0.26, gamma=1.08, scale=0.88
        )),
        ("边界梯度", finalize(
            _gauss2d(x, y, 0.63, 0.175, 0.125, 0.060, 0.96, -8)
            + _gauss2d(x, y, 0.75, 0.255, 0.085, 0.070, 0.60)
            + _gauss2d(x, y, 0.20, 0.60, 0.13, 0.12, 0.40),
            dropout=0.58, noise_sd=0.23, gamma=1.10, scale=0.94
        )),
        ("瞬态抑制", finalize(
            _gauss2d(x, y, 0.65, 0.25, 0.12, 0.10, 0.88, -8)
            + _gauss2d(x, y, 0.77, 0.39, 0.10, 0.12, 0.56)
            + _gauss2d(x, y, 0.19, 0.64, 0.12, 0.12, 0.46)
            + _gauss2d(x, y, 0.53, 0.44, 0.12, 0.11, 0.30),
            dropout=0.46, noise_sd=0.23, gamma=1.02, scale=0.92
        )),
        ("脉冲响应", finalize(
            _gauss2d(x, y, 0.915, 0.455, 0.042, 0.078, 1.05)
            + _gauss2d(x, y, 0.62, 0.16, 0.065, 0.055, 0.66)
            + _gauss2d(x, y, 0.20, 0.67, 0.070, 0.060, 0.28),
            dropout=0.76, noise_sd=0.18, gamma=1.22, scale=1.00
        )),
    ]
    return panels


def build_figure():
    # Match reference image aspect ratio 1513 x 962 (AR = 1.573)
    fig = plt.figure(figsize=(10.0, 10.0 * 962.0 / 1513.0), facecolor="#FFFFFF")

    # Invisible full-canvas anchor axis to lock bbox_inches="tight" aspect ratio
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    bg_ax.set_xlim(0.0, 1.0)
    bg_ax.set_ylim(0.0, 1.0)
    bg_ax.set_xticks([])
    bg_ax.set_yticks([])
    bg_ax.add_patch(
        Rectangle((0.0, 0.0), 1.0, 1.0, fill=False, edgecolor="#FFFFFF", linewidth=0.2)
    )

    cmap = _build_colormap()
    rng = np.random.default_rng(42)
    x, y = _sample_embedding(rng, n_target=3400)
    panels = _make_panel_signals(x, y, seed=2026)

    # Top header & horizontal gradient colorbar (positioned right-of-center)
    bg_ax.text(
        0.748,
        0.924,
        "基准/对比组，指标响应强度",
        ha="right",
        va="center",
        fontsize=15.5,
        color="#111111",
    )
    bg_ax.text(
        0.793,
        0.924,
        "低",
        ha="right",
        va="center",
        fontsize=13.5,
        color="#111111",
    )
    cax = fig.add_axes([0.797, 0.905, 0.088, 0.036])
    grad = np.linspace(0.0, 1.0, 256).reshape(1, -1)
    cax.imshow(grad, aspect="auto", cmap=cmap, vmin=0.0, vmax=1.0, interpolation="bicubic")
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_visible(False)

    bg_ax.text(
        0.889,
        0.924,
        "高",
        ha="left",
        va="center",
        fontsize=13.5,
        color="#111111",
    )

    # 3 x 5 scatter grid
    nrows, ncols = 3, 5
    left = 0.042
    right = 0.958
    hgap = 0.006
    ax_w = (right - left - (ncols - 1) * hgap) / ncols

    row_bottoms = [0.614, 0.354, 0.094]
    ax_h = 0.224

    for idx, (title, vals) in enumerate(panels):
        r = idx // ncols
        c = idx % ncols
        ax_x = left + c * (ax_w + hgap)
        ax_y = row_bottoms[r]

        ax = fig.add_axes([ax_x, ax_y, ax_w, ax_h])
        ax.set_facecolor("none")

        # Draw low-expression background points first, high-expression points on top
        order = np.argsort(vals)
        ax.scatter(
            x[order],
            y[order],
            c=vals[order],
            cmap=cmap,
            vmin=0.0,
            vmax=1.0,
            s=2.7,
            linewidths=0.0,
            edgecolors="none",
            alpha=0.88,
            rasterized=False,
        )

        ax.set_xlim(0.015, 0.985)
        ax.set_ylim(0.0, 0.975)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)

        # Panel title centered right above cloud
        ax.set_title(title, fontsize=14.0, color="#111111", pad=2.0)

    # Bottom axis rule and label
    bg_ax.plot([0.044, 0.956], [0.092, 0.092], color="#111111", linewidth=1.6, solid_capstyle="butt")
    bg_ax.text(
        0.50,
        0.047,
        "嵌入维度 1",
        ha="center",
        va="center",
        fontsize=14.5,
        color="#111111",
    )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
