import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.lines import Line2D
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
    use_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_pal:
        pal = get_palette("auto")
        if len(pal) < 6:
            pal = (list(pal) * 3)[:6]
        cat_colors = {
            "ion": pal[0],
            "trans": pal[1],
            "rec": pal[2],
            "ecm": pal[3],
            "adh": pal[4],
            "enz": pal[5],
        }
        title_colors = [pal[2], pal[4], pal[0]]
    else:
        cat_colors = {
            "ion": "#C80000",
            "trans": "#FC5200",
            "rec": "#00AA3D",
            "ecm": "#00CBCD",
            "adh": "#1330B8",
            "enz": "#7C007C",
        }
        title_colors = ["#00A42E", "#1B7FE4", "#720007"]

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        bg_dot_color = cmap(0.72)
    else:
        bg_dot_color = "#C9CACC"

    return cat_colors, title_colors, bg_dot_color


CAT_LABELS = {
    "ion": "通道单元",
    "trans": "输运节点",
    "rec": "传感耦合",
    "ecm": "基体结构",
    "adh": "界面锚定",
    "enz": "催化模块",
}

# Tuple format: (x, y, category, code, is_bold, dx_pts, dy_pts, ha, va)
PANEL_G_DATA = [
    # High top
    (2.05, 7.68, "rec",   "SC-11", False,   5,   0, "left",   "center"),
    (2.14, 6.96, "rec",   "SC-12", False,   5,   3, "left",   "bottom"),
    (3.24, 7.05, "trans", "TR-11", False,   0,   6, "center", "bottom"),
    (2.62, 6.77, "trans", "TR-12", False,   0,   6, "center", "bottom"),
    # Left upper cluster
    (1.44, 6.84, "trans", "TR-13", False,  -5,   5, "right",  "bottom"),
    (1.46, 6.67, "adh",   "AD-11", False,  -5,   0, "right",  "center"),
    (1.53, 6.69, "adh",   "AD-01", True,    4,   6, "left",   "bottom"),
    (1.43, 6.50, "trans", "TR-04", True,   -4,  -4, "right",  "top"),
    (1.92, 6.65, "rec",   "SC-13", False,   5,   0, "left",   "center"),
    # Mid upper
    (2.56, 6.41, "adh",   "AD-12", False,   5,   2, "left",   "center"),
    (2.43, 6.32, "rec",   "SC-04", True,    5,   3, "left",   "bottom"),
    (1.97, 6.26, "enz",   "CT-11", False,   5,   2, "left",   "center"),
    (1.43, 6.02, "trans", "TR-14", False,  -5,   0, "right",  "center"),
    (1.51, 5.95, "trans", "TR-01", True,    5,  -2, "left",   "center"),
    (1.48, 6.08, "rec",   "SC-02", True,    4,   5, "left",   "bottom"),
    (1.41, 5.83, "ecm",   "MX-01", False,  -5,  -1, "right",  "center"),
    (2.01, 6.01, "adh",   "AD-02", True,    5,   2, "left",   "center"),
    (2.08, 5.81, "adh",   "AD-03", True,    5,   0, "left",   "center"),
    (2.42, 6.01, "enz",   "CT-01", True,    5,   2, "left",   "center"),
    (2.60, 5.97, "rec",   "SC-14", False,  -2,  -6, "center", "top"),
    (2.66, 5.95, "rec",   "SC-01", True,    5,  -1, "left",   "center"),
    # Mid cluster
    (1.82, 5.56, "adh",   "AD-04", True,    5,   0, "left",   "center"),
    (2.64, 5.54, "adh",   "AD-05", True,    5,  -3, "left",   "top"),
    (1.55, 5.52, "ecm",   "MX-02", False,  -5,   2, "right",  "center"),
    (1.59, 5.47, "ecm",   "MX-03", False,   5,   3, "left",   "bottom"),
    (1.59, 5.31, "ion",   "CH-01", False,  -5,  -2, "right",  "center"),
    (1.52, 5.18, "adh",   "AD-08", True,   -4,  -6, "right",  "top"),
    (1.82, 5.29, "enz",   "CT-03", True,    5,   0, "left",   "center"),
    (1.84, 5.18, "trans", "TR-02", True,    4,  -6, "left",   "top"),
    # Lower mid
    (1.45, 4.74, "rec",   "SC-03", True,    5,   0, "left",   "center"),
    (1.36, 4.65, "enz",   "CT-02", True,   -4,  -5, "right",  "top"),
    (1.42, 4.49, "ecm",   "MX-04", False,   3,  -6, "left",   "top"),
    (1.85, 4.40, "trans", "TR-03", True,    5,  -3, "left",   "top"),
    (2.53, 4.53, "adh",   "AD-06", True,    5,   2, "left",   "center"),
    # Bottom
    (2.21, 3.85, "adh",   "AD-07", True,    5,   0, "left",   "center"),
    (2.19, 3.55, "rec",   "SC-15", False,   4,  -5, "left",   "top"),
    (3.04, 3.79, "rec",   "SC-05", True,    0,   6, "center", "bottom"),
    (1.69, 3.48, "enz",   "CT-04", True,    0,  -6, "center", "top"),
    (1.91, 2.52, "enz",   "CT-05", True,    2,   6, "left",   "bottom"),
    (1.99, 2.34, "rec",   "SC-16", False,  -4,  -5, "right",  "top"),
]

PANEL_H_DATA = [
    # High top
    (2.03, 7.25, "enz",   "CT-01", True,    3,   6, "left",   "bottom"),
    (2.11, 6.75, "adh",   "AD-05", True,    5,   3, "left",   "bottom"),
    (2.50, 6.76, "trans", "TR-01", True,    5,   0, "left",   "center"),
    (2.92, 6.21, "rec",   "SC-01", True,   -5,   0, "right",  "center"),
    (2.66, 5.51, "adh",   "AD-06", True,    0,  -6, "center", "top"),
    # Upper-mid column
    (1.34, 6.84, "adh",   "AD-01", True,   -5,   1, "right",  "center"),
    (1.34, 6.76, "adh",   "AD-02", True,    5,   1, "left",   "center"),
    (1.46, 6.45, "rec",   "SC-17", False,   5,   3, "left",   "bottom"),
    (1.54, 6.13, "rec",   "SC-18", False,   5,   2, "left",   "center"),
    (1.37, 6.01, "adh",   "AD-04", True,    5,   0, "left",   "center"),
    (1.30, 5.83, "enz",   "CT-12", False,  -4,   5, "right",  "bottom"),
    (1.24, 5.83, "rec",   "SC-19", False,  -5,  -1, "right",  "center"),
    (1.06, 5.66, "trans", "TR-15", False,  -5,   1, "right",  "center"),
    (1.23, 5.68, "enz",   "CT-13", False,   0,  -6, "center", "top"),
    (1.36, 5.79, "trans", "TR-03", True,    5,  -2, "left",   "center"),
    # Middle dense zone
    (0.95, 5.42, "ion",   "CH-02", False,  -5,   0, "right",  "center"),
    (1.12, 5.28, "rec",   "SC-20", False,   0,  -6, "center", "top"),
    (1.30, 5.40, "rec",   "SC-03", True,    5,   2, "left",   "center"),
    (1.39, 5.26, "trans", "TR-04", True,    5,  -2, "left",   "center"),
    (1.58, 4.94, "adh",   "AD-03", True,    5,   0, "left",   "center"),
    (0.94, 5.05, "rec",   "SC-21", False,  -5,   0, "right",  "center"),
    (1.25, 4.96, "adh",   "AD-13", False,   0,  -6, "center", "top"),
    (1.06, 4.58, "rec",   "SC-02", True,   -5,   0, "right",  "center"),
    (1.28, 4.38, "adh",   "AD-08", True,    0,   6, "center", "bottom"),
    (1.64, 4.37, "rec",   "SC-05", True,    0,   6, "center", "bottom"),
    (1.72, 4.37, "adh",   "AD-14", False,   5,   0, "left",   "center"),
    (0.96, 4.34, "ion",   "CH-03", False,  -5,  -2, "right",  "center"),
    (1.01, 4.24, "enz",   "CT-14", False,   4,  -5, "left",   "top"),
    (1.38, 4.24, "adh",   "AD-07", True,    5,  -3, "left",   "top"),
    (0.94, 4.06, "trans", "TR-16", False,  -4,  -6, "right",  "top"),
    (1.36, 4.09, "rec",   "SC-22", False,   0,  -6, "center", "top"),
    # Lower zone
    (1.44, 3.55, "rec",   "SC-15", False,   5,   0, "left",   "center"),
    (2.00, 3.56, "rec",   "SC-04", True,    5,   0, "left",   "center"),
    (1.00, 3.31, "trans", "TR-02", True,    5,   0, "left",   "center"),
    (1.95, 2.78, "enz",   "CT-03", True,    5,   2, "left",   "center"),
    (0.95, 2.65, "enz",   "CT-02", True,    5,   0, "left",   "center"),
    (2.38, 2.42, "enz",   "CT-05", True,    5,   0, "left",   "center"),
    (0.97, 1.71, "adh",   "AD-12", False,   0,   6, "center", "bottom"),
    (1.30, 1.76, "enz",   "CT-04", True,    5,   1, "left",   "center"),
    (0.93, 1.38, "trans", "TR-17", False,   5,  -2, "left",   "center"),
]

PANEL_I_DATA = [
    # High top right
    (2.21, 7.52, "enz",   "CT-01", True,   -4,   6, "right",  "bottom"),
    (2.25, 7.42, "adh",   "AD-06", True,    5,   0, "left",   "center"),
    (2.21, 7.26, "rec",   "SC-01", True,    2,  -6, "center", "top"),
    (1.87, 7.08, "adh",   "AD-05", True,    0,   6, "center", "bottom"),
    # Upper-mid band
    (1.49, 6.13, "enz",   "CT-13", False,   0,   6, "center", "bottom"),
    (1.57, 6.10, "adh",   "AD-08", True,    3,   6, "left",   "bottom"),
    (1.86, 6.11, "adh",   "AD-13", False,   5,   0, "left",   "center"),
    (1.57, 5.99, "adh",   "AD-04", True,    5,   0, "left",   "center"),
    (1.40, 6.11, "rec",   "SC-03", True,   -4,   4, "right",  "bottom"),
    (1.42, 6.01, "rec",   "SC-15", False,  -5,  -2, "right",  "center"),
    (1.16, 5.92, "adh",   "AD-03", True,   -5,   2, "right",  "center"),
    (0.99, 5.71, "trans", "TR-02", True,   -5,   2, "right",  "bottom"),
    # Mid band
    (1.29, 5.59, "adh",   "AD-01", True,   -5,   0, "right",  "center"),
    (1.47, 5.64, "enz",   "CT-15", False,   5,   1, "left",   "center"),
    (1.68, 5.45, "enz",   "CT-12", False,  -4,   4, "right",  "bottom"),
    (1.81, 5.41, "trans", "TR-01", True,    5,   0, "left",   "center"),
    (1.68, 5.34, "rec",   "SC-20", False,   5,  -4, "left",   "top"),
    (1.22, 5.34, "rec",   "SC-18", False,   5,   0, "left",   "center"),
    (0.84, 5.14, "rec",   "SC-23", False,  -4,   5, "center", "bottom"),
    (1.18, 5.04, "ecm",   "MX-05", False,   5,   1, "left",   "center"),
    (1.14, 4.98, "rec",   "SC-14", False,  -5,   0, "right",  "center"),
    (1.53, 4.88, "enz",   "CT-02", True,    5,   0, "left",   "center"),
    (1.42, 4.74, "adh",   "AD-02", True,   -4,  -4, "right",  "top"),
    (0.88, 4.73, "rec",   "SC-24", False,  -5,   1, "right",  "center"),
    (0.93, 4.65, "rec",   "SC-02", True,    5,   0, "left",   "center"),
    (1.45, 4.55, "enz",   "CT-05", True,    5,   0, "left",   "center"),
    (1.26, 4.39, "trans", "TR-03", True,   -5,  -1, "right",  "center"),
    (1.28, 4.32, "rec",   "SC-17", False,   4,  -6, "left",   "top"),
    # Lower band
    (1.55, 4.08, "rec",   "SC-04", True,    5,   0, "left",   "center"),
    (1.06, 4.01, "ecm",   "MX-06", False,  -5,   1, "right",  "center"),
    (1.09, 3.91, "adh",   "AD-07", True,    5,   2, "left",   "center"),
    (1.10, 3.84, "adh",   "AD-15", False,   4,  -5, "left",   "top"),
    (0.95, 3.36, "trans", "TR-04", True,    0,  -6, "center", "top"),
    (1.23, 3.31, "adh",   "AD-16", False,   5,   0, "left",   "center"),
    (1.35, 2.49, "adh",   "AD-14", False,   5,   0, "left",   "center"),
    (0.94, 2.21, "rec",   "SC-25", False,   5,   0, "left",   "center"),
    (1.45, 2.04, "enz",   "CT-03", True,    5,   0, "left",   "center"),
    (0.94, 1.60, "rec",   "SC-05", True,    0,   6, "center", "bottom"),
    (1.13, 1.40, "enz",   "CT-04", True,    5,   1, "left",   "center"),
]


def _make_bg_cloud(rng, xlim, ylim, n_dense, n_mid, n_sparse, x_peak, y_lo, y_hi):
    """Generate realistic volcano-tail background gray scatter points."""
    x0, x1 = xlim
    y0, y1 = ylim
    span_x = x1 - x0
    # Dense left-side cloud
    u = rng.beta(1.5, 5.2, size=n_dense)
    xs_d = x_peak + u * span_x * 0.42
    ys_d = rng.uniform(y_lo, y_hi - 1.5, size=n_dense)
    # Mid sparse points spreading up and right
    xs_m = x_peak + rng.beta(1.6, 3.2, size=n_mid) * span_x * 0.68
    ys_m = rng.uniform(y0 + 0.5, y1 - 0.15, size=n_mid)
    # Few upper/right background dots
    xs_s = x0 + rng.uniform(0.32, 0.85, size=n_sparse) * span_x
    ys_s = rng.uniform(y0 + 1.8, y1 - 0.1, size=n_sparse)
    xs = np.concatenate([xs_d, xs_m, xs_s])
    ys = np.concatenate([ys_d, ys_m, ys_s])
    mask = (xs > x0 + 0.015 * span_x) & (xs < x1 - 0.02 * span_x) & (ys > y0 + 0.05) & (ys < y1 - 0.08)
    return xs[mask], ys[mask]


def _deoverlap_labels(fig, ax, records, cat_colors, fontsize=7.3, pad_px=2.0):
    """Place labels with initial offsets and deterministically resolve any bbox collisions."""
    renderer = fig.canvas.get_renderer()
    ax_bb = ax.get_window_extent(renderer=renderer)
    halo = [pe.withStroke(linewidth=1.7, foreground="#FFFFFF", alpha=0.88)]

    texts = []
    anchors = []
    init_offsets = []
    for x, y, cat, code, is_bold, dx, dy, ha, va in records:
        weight = "bold" if is_bold else "normal"
        t = ax.annotate(
            code,
            xy=(x, y),
            xytext=(dx, dy),
            textcoords="offset points",
            color=cat_colors[cat],
            fontsize=fontsize,
            fontweight=weight,
            ha=ha,
            va=va,
            zorder=6,
            annotation_clip=False,
            path_effects=halo,
        )
        texts.append(t)
        anchors.append((x, y, cat, is_bold))
        init_offsets.append((dx, dy))

    fig.canvas.draw()
    # Repulsion passes in display pixels
    pts_per_px = 72.0 / fig.dpi
    dot_bbs = []
    for x, y, _, _ in anchors:
        px, py = ax.transData.transform((x, y))
        r = 3.2 / pts_per_px
        dot_bbs.append((px - r, py - r, px + r, py + r))

    def _get_bb(t):
        bb = t.get_window_extent(renderer=renderer)
        return [bb.x0, bb.y0, bb.x1, bb.y1]

    def _shift(t, dpx_x, dpx_y):
        ox, oy = t.get_position()
        t.set_position((ox + dpx_x * pts_per_px, oy + dpx_y * pts_per_px))

    def _overlap_area(a, b, p=pad_px):
        ox = min(a[2] + p, b[2] + p) - max(a[0] - p, b[0] - p)
        oy = min(a[3] + p, b[3] + p) - max(a[1] - p, b[1] - p)
        return (ox, oy) if (ox > 0 and oy > 0) else (0.0, 0.0)

    n = len(texts)
    for _ in range(80):
        bbs = [_get_bb(t) for t in texts]
        moved = False
        # Text vs text
        for i in range(n):
            for j in range(i + 1, n):
                ox, oy = _overlap_area(bbs[i], bbs[j], pad_px)
                if ox > 0 and oy > 0:
                    moved = True
                    ci_x = 0.5 * (bbs[i][0] + bbs[i][2])
                    cj_x = 0.5 * (bbs[j][0] + bbs[j][2])
                    ci_y = 0.5 * (bbs[i][1] + bbs[i][3])
                    cj_y = 0.5 * (bbs[j][1] + bbs[j][3])
                    if oy <= ox * 1.15:
                        sgn = -1.0 if ci_y < cj_y else 1.0
                        push = 0.55 * oy + 0.8
                        _shift(texts[i], 0.0, sgn * push)
                        _shift(texts[j], 0.0, -sgn * push)
                        bbs[i][1] += sgn * push; bbs[i][3] += sgn * push
                        bbs[j][1] -= sgn * push; bbs[j][3] -= sgn * push
                    else:
                        sgn = -1.0 if ci_x < cj_x else 1.0
                        push = 0.55 * ox + 0.8
                        _shift(texts[i], sgn * push, 0.0)
                        _shift(texts[j], -sgn * push, 0.0)
                        bbs[i][0] += sgn * push; bbs[i][2] += sgn * push
                        bbs[j][0] -= sgn * push; bbs[j][2] -= sgn * push
        # Keep inside axes horizontal bounds (with small right margin tolerance) and above x-axis
        for i in range(n):
            bb = _get_bb(texts[i])
            if bb[0] < ax_bb.x0 + 4:
                _shift(texts[i], (ax_bb.x0 + 4) - bb[0], 0.0)
                moved = True
            if bb[2] > ax_bb.x1 + 10:
                _shift(texts[i], (ax_bb.x1 + 10) - bb[2], 0.0)
                moved = True
            if bb[1] < ax_bb.y0 + 3:
                _shift(texts[i], 0.0, (ax_bb.y0 + 3) - bb[1])
                moved = True
            if bb[3] > ax_bb.y1 - 2:
                _shift(texts[i], 0.0, (ax_bb.y1 - 2) - bb[3])
                moved = True
        if not moved:
            break

    # Draw subtle leader lines only for labels pushed noticeably far from their anchor
    for i, t in enumerate(texts):
        x, y, cat, _ = anchors[i]
        ox, oy = t.get_position()
        dist_pt = float(np.hypot(ox - init_offsets[i][0], oy - init_offsets[i][1]))
        total_pt = float(np.hypot(ox, oy))
        if dist_pt > 6.5 and total_pt > 10.5:
            t.arrow_patch = None
            ax.annotate(
                "",
                xy=(x, y),
                xytext=(ox * 0.72, oy * 0.72),
                textcoords="offset points",
                arrowprops=dict(arrowstyle="-", color=cat_colors[cat], lw=0.45, alpha=0.55, shrinkA=0, shrinkB=2.4),
                zorder=4,
            )


def build_figure():
    cat_colors, title_colors, bg_dot_color = _resolve_colors()
    rng = np.random.default_rng(20260539)

    # Match reference aspect ratio 2056 / 869 = 2.3659
    fig = plt.figure(figsize=(13.6, 5.75), facecolor="#FFFFFF")

    panel_specs = [
        dict(
            rect=[0.052, 0.156, 0.285, 0.696],
            letter="G",
            title="初始阶段",
            title_color=title_colors[0],
            xlim=(0.82, 3.55),
            ylim=(2.0, 8.0),
            xticks=[1.0, 1.5, 2.0, 2.5, 3.0, 3.5],
            yticks=[2.0, 4.0, 6.0, 8.0],
            data=PANEL_G_DATA,
            bg_cfg=(135, 38, 12, 0.85, 2.1, 7.6),
        ),
        dict(
            rect=[0.362, 0.156, 0.285, 0.696],
            letter="H",
            title="稳态阶段",
            title_color=title_colors[1],
            xlim=(0.32, 3.05),
            ylim=(1.0, 8.0),
            xticks=[0.5, 1.0, 1.5, 2.0, 2.5, 3.0],
            yticks=[2.0, 4.0, 6.0, 8.0],
            data=PANEL_H_DATA,
            bg_cfg=(195, 50, 14, 0.36, 1.1, 7.8),
        ),
        dict(
            rect=[0.672, 0.156, 0.285, 0.696],
            letter="I",
            title="衰变阶段",
            title_color=title_colors[2],
            xlim=(0.60, 2.55),
            ylim=(1.0, 8.0),
            xticks=[1.0, 1.5, 2.0, 2.5],
            yticks=[2.0, 4.0, 6.0, 8.0],
            data=PANEL_I_DATA,
            bg_cfg=(155, 42, 12, 0.61, 1.1, 7.6),
        ),
    ]

    spine_color = "#6E7073"
    tick_color = "#555759"
    label_gray = "#525457"

    axes = []
    for spec in panel_specs:
        ax = fig.add_axes(spec["rect"], facecolor="#FFFFFF")
        axes.append(ax)

        # Spines: left & bottom only, subtle dark gray
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(spine_color)
        ax.spines["bottom"].set_color(spine_color)
        ax.spines["left"].set_linewidth(0.85)
        ax.spines["bottom"].set_linewidth(0.85)

        ax.set_xlim(*spec["xlim"])
        ax.set_ylim(*spec["ylim"])
        ax.set_xticks(spec["xticks"])
        ax.set_yticks(spec["yticks"])
        ax.set_xticklabels([f"{v:.1f}" for v in spec["xticks"]], fontsize=7.6, color=tick_color)
        ax.set_yticklabels([f"{v:.1f}" for v in spec["yticks"]], fontsize=7.6, color=tick_color)
        ax.tick_params(axis="both", which="major", direction="out", length=2.4, width=0.75, pad=2.0, color=spine_color)

        # Background gray cloud
        n_d, n_m, n_s, x_pk, y_lo, y_hi = spec["bg_cfg"]
        bx, by = _make_bg_cloud(rng, spec["xlim"], spec["ylim"], n_d, n_m, n_s, x_pk, y_lo, y_hi)
        ax.scatter(bx, by, s=11, c=[bg_dot_color], alpha=0.88, edgecolors="none", zorder=2)

        # Highlighted points
        for x, y, cat, code, is_bold, *_ in spec["data"]:
            sz = 25 if is_bold else 20
            ax.scatter(
                [x], [y],
                s=sz,
                c=[cat_colors[cat]],
                edgecolors="#FFFFFF",
                linewidths=0.35,
                zorder=5 if is_bold else 4,
            )

        # Inside-axis labels matching Science style
        ax.text(
            0.018, 0.985,
            r"$-\log_{10}(p$" + " 值)",
            transform=ax.transAxes,
            rotation=90,
            ha="left",
            va="top",
            fontsize=9.8,
            color=label_gray,
            zorder=7,
            path_effects=[pe.withStroke(linewidth=1.5, foreground="#FFFFFF", alpha=0.85)],
        )
        ax.text(
            0.992, 0.018,
            r"$\log_2(+\mathrm{S}/-\mathrm{S})$ 变化倍数",
            transform=ax.transAxes,
            ha="right",
            va="bottom",
            fontsize=9.1,
            color=label_gray,
            zorder=7,
            path_effects=[pe.withStroke(linewidth=1.5, foreground="#FFFFFF", alpha=0.85)],
        )

        # Panel letter + colored Chinese title above left spine
        x0, y0, w, h = spec["rect"]
        fig.text(
            x0 - 0.013, y0 + h + 0.025,
            spec["letter"],
            fontsize=15.0,
            fontweight="bold",
            color="#111111",
            ha="left",
            va="bottom",
        )
        fig.text(
            x0 + 0.011, y0 + h + 0.025,
            spec["title"],
            fontsize=14.0,
            fontweight="normal",
            color=spec["title_color"],
            ha="left",
            va="bottom",
        )

    # Initial draw so renderer knows text extents, then resolve collisions cleanly
    fig.canvas.draw()
    for ax, spec in zip(axes, panel_specs):
        _deoverlap_labels(fig, ax, spec["data"], cat_colors, fontsize=7.3, pad_px=1.9)

    # Bottom horizontal legend row matching original spacing & dot style
    cat_order = ["ion", "trans", "rec", "ecm", "adh", "enz"]
    x_positions = [0.056, 0.171, 0.286, 0.401, 0.516, 0.631]
    y_leg = 0.054
    for xp, key in zip(x_positions, cat_order):
        col = cat_colors[key]
        fig.add_artist(
            Line2D(
                [xp], [y_leg],
                marker="o",
                markersize=8.6,
                markerfacecolor=col,
                markeredgecolor="none",
                linestyle="none",
                transform=fig.transFigure,
            )
        )
        fig.text(
            xp + 0.013, y_leg,
            CAT_LABELS[key],
            fontsize=11.0,
            color=col,
            ha="left",
            va="center",
        )

    fig.text(
        0.772, y_leg,
        "加粗",
        fontsize=10.5,
        fontweight="bold",
        color="#3D3F42",
        ha="left",
        va="center",
    )
    fig.text(
        0.806, y_leg,
        "跨阶段共有指标",
        fontsize=10.5,
        fontweight="normal",
        color="#3D3F42",
        ha="left",
        va="center",
    )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
