import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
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


def _make_hourglass_marker():
    verts = [
        (-0.5, -0.5),
        (0.5, -0.5),
        (-0.5, 0.5),
        (0.5, 0.5),
        (-0.5, -0.5),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.LINETO,
        MplPath.LINETO,
        MplPath.LINETO,
        MplPath.CLOSEPOLY,
    ]
    return MplPath(verts, codes)


def _make_asterisk_marker():
    # 8-ray filled starburst approximating the reference marker for density 0.02
    n = 8
    angles = np.linspace(0, 2 * np.pi, 2 * n, endpoint=False)
    radii = np.array([1.0 if i % 2 == 0 else 0.42 for i in range(2 * n)])
    verts = np.column_stack([radii * np.cos(angles), radii * np.sin(angles)])
    verts = np.vstack([verts, verts[0]])
    codes = [MplPath.MOVETO] + [MplPath.LINETO] * (len(verts) - 2) + [MplPath.CLOSEPOLY]
    return MplPath(verts, codes)


HOURGLASS_MARKER = _make_hourglass_marker()
ASTERISK_MARKER = _make_asterisk_marker()


def _resolve_colors():
    default_colors = [
        "#1A1A1A",  # 状态 M1 (dark charcoal/black)
        "#138E47",  # 状态 M2 (green)
        "#8F4F92",  # 状态 M3 (purple)
        "#9EC7E6",  # 低密区 (light blue)
        "#F2CFD5",  # 无偏组 (light pink)
        "#006BB2",  # 主区段 (blue)
        "#B22026",  # 状态 M4 (crimson red)
        "#F4C71E",  # 间区段 (gold/yellow)
        "#B8B8BA",  # 起始区 (neutral gray)
    ]
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 9:
            return pal[:9]
        # Expand deterministically while keeping strong visual shift
        out = []
        for i in range(9):
            base = pal[i % len(pal)]
            if i < len(pal):
                out.append(base)
            else:
                rgb = np.array(mcolors.to_rgb(base))
                factor = 0.72 if (i // len(pal)) % 2 == 1 else 1.18
                out.append(mcolors.to_hex(np.clip(rgb * factor, 0.0, 1.0)))
        return out
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return [mcolors.to_hex(cmap(v)) for v in np.linspace(0.05, 0.95, 9)]
    return default_colors


def _plot_marker(ax, x, y, color, spec, scale=1.0, alpha=1.0, zorder=3, lw_scale=1.0):
    marker, filled, base_size, lw = spec
    size = base_size * scale
    if marker in ("+", "x"):
        ax.scatter(
            x, y,
            marker=marker,
            s=size,
            color=color,
            linewidths=lw * lw_scale,
            alpha=alpha,
            zorder=zorder,
        )
    elif filled:
        ax.scatter(
            x, y,
            marker=marker,
            s=size,
            facecolors=color,
            edgecolors=color,
            linewidths=0.35 * lw_scale,
            alpha=alpha,
            zorder=zorder,
        )
    else:
        ax.scatter(
            x, y,
            marker=marker,
            s=size,
            facecolors="none",
            edgecolors=color,
            linewidths=lw * lw_scale,
            alpha=alpha,
            zorder=zorder,
        )


def build_figure():
    rng = np.random.default_rng(20260403)
    colors = _resolve_colors()
    is_recolored = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        or os.environ.get("NMA_FIG_CMAP", "").strip()
    )
    fit_color = "#1F242B" if not is_recolored else "#1A1A1A"

    # 9 de-biologized regime/category labels matching original 2-row layout (5 + 4)
    cat_labels = [
        "状态 M1", "状态 M2", "状态 M3", "低密区", "无偏组",
        "主区段", "状态 M4", "间区段", "起始区",
    ]

    # 18 density levels and marker specs: (marker, filled, size_pt2, linewidth)
    density_vals = [
        "0.007", "0.009", "0.011", "0.012", "0.014", "0.015", "0.017", "0.018",
        "0.02",  "0.021", "0.023", "0.025", "0.028", "0.032", "0.036", "0.044",
        "0.058", "0.081",
    ]
    marker_specs = [
        ("s", False, 24, 1.05),            # 0.007 hollow square
        ("o", False, 24, 1.05),            # 0.009 hollow circle
        ("^", False, 26, 1.05),            # 0.011 hollow triangle up
        ("+", True,  34, 1.20),            # 0.012 plus
        ("x", True,  26, 1.20),            # 0.014 cross
        ("D", False, 21, 1.05),            # 0.015 hollow diamond
        ("v", False, 26, 1.05),            # 0.017 hollow triangle down
        ("s", True,  24, 0.4),             # 0.018 filled square
        (ASTERISK_MARKER, True, 34, 0.4),  # 0.02 filled asterisk
        ("D", True,  24, 0.4),             # 0.021 filled diamond
        ("o", True,  24, 0.4),             # 0.023 filled circle
        (HOURGLASS_MARKER, True, 24, 0.4), # 0.025 filled hourglass
        ("s", True,  18, 0.4),             # 0.028 filled square (medium)
        ("s", True,  14, 0.35),            # 0.032 filled square (small)
        ("s", True,  17, 0.35),            # 0.036 filled square (small-med)
        ("s", True,  10, 0.30),            # 0.044 filled square (tiny)
        ("o", True,  10, 0.30),            # 0.058 filled circle (tiny)
        ("^", True,  13, 0.30),            # 0.081 filled triangle up (tiny)
    ]

    # Reference aspect ratio: 1135 / 1038 = 1.093
    fig = plt.figure(figsize=(6.8, 6.22), facecolor="#FFFFFF")

    # Main axis positioned to mirror original proportions and top legend header
    ax = fig.add_axes([0.145, 0.130, 0.775, 0.638])
    ax.set_xlim(-0.026, 0.556)
    ax.set_ylim(-0.011, 0.209)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#333333")
    ax.spines["bottom"].set_color("#333333")
    ax.spines["left"].set_linewidth(0.8)
    ax.spines["bottom"].set_linewidth(0.8)

    ax.set_xticks([0, 0.2, 0.4])
    ax.set_xticklabels(["0", "0.2", "0.4"], fontsize=10.5, color="#222222")
    ax.set_yticks([0, 0.05, 0.10, 0.15, 0.20])
    ax.set_yticklabels(["0", "0.05", "0.10", "0.15", "0.20"], fontsize=10.5, color="#222222")
    ax.tick_params(axis="both", which="major", direction="out", length=6.0, width=0.8,
                   color="#333333", pad=5)

    ax.set_xlabel("标度时间, $\\tau$", fontsize=12.5, labelpad=8, color="#222222")
    ax.set_ylabel("响应概率增量, $m(\\tau) - m(0)$", fontsize=12.5, labelpad=8, color="#222222")

    # ---------------------------------------------------------
    # Generate synthetic collapsed data along y = tau^(5/2)
    # ---------------------------------------------------------
    # (cat_idx, tau_ranges_with_counts_and_noise, marker_idx_range)
    main_specs = [
        # 状态 M1 (black): concentrated at low tau, some medium, up to ~0.44
        (0, [(0.00, 0.08, 55, 0.0020), (0.14, 0.28, 22, 0.0028), (0.35, 0.45, 16, 0.0032)], (0, 18)),
        # 状态 M2 (green): mostly low tau and sparse mid-low
        (1, [(0.00, 0.08, 40, 0.0018), (0.10, 0.23, 18, 0.0028), (0.24, 0.36, 8, 0.0028)], (0, 16)),
        # 状态 M3 (purple): low to mid tau
        (2, [(0.00, 0.08, 46, 0.0018), (0.10, 0.22, 24, 0.0027), (0.24, 0.37, 16, 0.0031)], (0, 18)),
        # 低密区 (light blue): dense low + mid-high scatter
        (3, [(0.00, 0.08, 62, 0.0018), (0.09, 0.24, 48, 0.0030), (0.26, 0.45, 32, 0.0032)], (0, 16)),
        # 无偏组 (light pink): broad coverage up to 0.48
        (4, [(0.00, 0.08, 48, 0.0019), (0.11, 0.26, 42, 0.0031), (0.27, 0.48, 38, 0.0034)], (0, 16)),
        # 主区段 (blue): spans full curve, very dense at high tau (0.24 - 0.525)
        (5, [(0.00, 0.08, 52, 0.0019), (0.14, 0.27, 50, 0.0033), (0.27, 0.43, 68, 0.0034), (0.43, 0.525, 86, 0.0039)], (0, 15)),
        # 状态 M4 (red): mostly near tau = 0..0.08, few mid
        (6, [(0.00, 0.08, 50, 0.0018), (0.09, 0.19, 14, 0.0026), (0.20, 0.31, 6, 0.0028)], (0, 18)),
        # 间区段 (yellow): spans full curve, very dense at high tau (0.28 - 0.528)
        (7, [(0.00, 0.08, 48, 0.0018), (0.12, 0.27, 44, 0.0031), (0.27, 0.43, 62, 0.0034), (0.43, 0.528, 82, 0.0038)], (0, 14)),
        # 起始区 (gray): dense low-mid, some up to 0.42
        (8, [(0.00, 0.08, 46, 0.0018), (0.10, 0.25, 28, 0.0028), (0.26, 0.42, 18, 0.0030)], (0, 18)),
    ]

    # Collect points so we can shuffle drawing order for natural interleaving
    main_points = []
    for cat_idx, blocks, (m_lo, m_hi) in main_specs:
        c = colors[cat_idx]
        for t_lo, t_hi, count, sigma in blocks:
            ts = rng.uniform(t_lo, t_hi, count)
            ys = ts ** 2.5 + rng.normal(0.0, sigma, count)
            # Tight flat band at y=0 for very low tau matching reference
            ys = np.where(ts < 0.06, np.clip(ys, -0.0018, 0.0065), ys)
            # Clip overall within plot range
            ys = np.clip(ys, -0.0022, 0.201)
            m_choices = rng.integers(m_lo, m_hi, count)
            for t_val, y_val, m_idx in zip(ts, ys, m_choices):
                main_points.append((m_idx, cat_idx, c, t_val, y_val))

    # Shuffle lightly across categories while keeping marker groups batched for speed
    grouped = {}
    for m_idx, cat_idx, c, t_val, y_val in main_points:
        key = (m_idx, cat_idx)
        grouped.setdefault(key, []).append((t_val, y_val))

    keys = list(grouped.keys())
    rng.shuffle(keys)
    # Put high-density blue/yellow and black slightly mixed across z-order
    for z_step, (m_idx, cat_idx) in enumerate(keys):
        pts = np.array(grouped[(m_idx, cat_idx)])
        _plot_marker(
            ax, pts[:, 0], pts[:, 1], colors[cat_idx], marker_specs[m_idx],
            scale=0.92, alpha=0.98, zorder=2.0 + 0.01 * (z_step % 40), lw_scale=0.98,
        )

    # Thick dashed power-law fit curve on top: tau^(5/2)
    tau_fit = np.linspace(0.0, 0.528, 300)
    y_fit = tau_fit ** 2.5
    fit_line, = ax.plot(
        tau_fit, y_fit,
        linestyle=(0, (6.5, 5.2)),
        linewidth=3.2,
        color=fit_color,
        solid_capstyle="butt",
        zorder=10,
    )

    # In-panel fit legend at lower right matching reference placement
    ax.plot(
        [0.343, 0.426], [0.0190, 0.0190],
        linestyle=(0, (5.2, 4.0)),
        linewidth=3.1,
        color=fit_color,
        solid_capstyle="butt",
        zorder=10,
    )
    ax.text(
        0.433, 0.0190, "$\\tau^{5/2 \\pm 0.0002}$",
        fontsize=12.8, va="center", ha="left", color="#1A1A1A", zorder=10,
    )

    # ---------------------------------------------------------
    # Inset axis: raw time series m(t) vs Time t (h)
    # ---------------------------------------------------------
    ax_in = fig.add_axes([0.268, 0.464, 0.398, 0.308], facecolor="none")
    ax_in.set_xlim(-2.2, 58.6)
    ax_in.set_ylim(-0.028, 0.610)

    ax_in.spines["top"].set_visible(False)
    ax_in.spines["right"].set_visible(False)
    ax_in.spines["left"].set_color("#333333")
    ax_in.spines["bottom"].set_color("#333333")
    ax_in.spines["left"].set_linewidth(0.7)
    ax_in.spines["bottom"].set_linewidth(0.7)

    ax_in.set_xticks([0, 20, 40])
    ax_in.set_xticklabels(["0", "20", "40"], fontsize=9.8, color="#222222")
    ax_in.set_yticks([0, 0.2, 0.4, 0.6])
    ax_in.set_yticklabels(["0", "0.2", "0.4", "0.6"], fontsize=9.8, color="#222222")
    ax_in.tick_params(axis="both", which="major", direction="out", length=4.5, width=0.7,
                      color="#333333", pad=4)

    ax_in.set_xlabel("时间, $t$ (h)", fontsize=11.4, labelpad=4.5, color="#222222")
    ax_in.set_ylabel("响应概率, $m(t)$", fontsize=11.4, labelpad=4.5, color="#222222")

    # Three sampling windows mirroring reference structure
    t_win1 = np.array([0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.2])
    t_win2 = np.array([24.0, 24.5, 25.0, 25.5, 26.0, 26.5, 27.0, 27.5, 28.0, 29.8, 31.6])
    t_win3 = np.array([48.0, 48.5, 49.0, 49.5, 50.0, 50.5, 51.0, 51.5, 53.6, 56.5])

    def _sample_window(t_grid, n_pts, y_lo, y_hi, y_bias=0.0, tail_n=0, tail_hi=0.35):
        tx = rng.choice(t_grid, size=n_pts, replace=True) + rng.normal(0.0, 0.14, n_pts)
        yy = rng.uniform(y_lo, y_hi, n_pts) + y_bias
        if tail_n > 0:
            tx_t = rng.choice(t_grid, size=tail_n, replace=True) + rng.normal(0.0, 0.14, tail_n)
            # Skew upper tail gently downward so high outliers stay sparse like the reference
            u = rng.random(tail_n) ** 1.75
            yy_t = y_hi + u * (tail_hi - y_hi)
            tx = np.concatenate([tx, tx_t])
            yy = np.concatenate([yy, yy_t])
        return tx, yy

    # Ordered back-to-front so layering mirrors the reference inset:
    # red dense core clearly dominates middle bands; pink sits as crisp ribbon near top edge of red
    inset_layers = [
        # (cat_idx, win1_params, win2_params, win3_params, z_base)
        # 主区段/间区段/状态 M1 subtle low-mid points behind
        (5, (24, 0.015, 0.062, 0, 0, 0.0), (18, 0.024, 0.082, 0, 0, 0.0), (18, 0.052, 0.145, 0, 0, 0.0), 1.5),
        (7, (24, 0.015, 0.062, 0, 0, 0.0), (18, 0.024, 0.082, 0, 0, 0.0), (18, 0.052, 0.145, 0, 0, 0.0), 1.6),
        (0, (22, 0.020, 0.068, 0, 0, 0.0), (16, 0.030, 0.090, 0, 0, 0.0), (16, 0.062, 0.155, 0, 0, 0.0), 1.7),
        # 状态 M4 (red): broad dense core across all three windows with sparse upper tail
        (6, (390, 0.052, 0.128, 0, 40, 0.285), (240, 0.070, 0.158, 0, 28, 0.305), (255, 0.130, 0.265, 0, 32, 0.425), 3.1),
        # 状态 M2 (green)
        (1, (105, 0.038, 0.072, 0, 4, 0.095), (72, 0.052, 0.108, 0, 6, 0.145), (85, 0.092, 0.180, 0, 7, 0.225), 3.4),
        # 状态 M3 (purple)
        (2, (110, 0.028, 0.058, 0, 0, 0.0), (76, 0.036, 0.082, 0, 0, 0.0), (80, 0.055, 0.125, 0, 4, 0.15), 3.7),
        # 无偏组 (light pink): crisp narrower ribbon riding along upper edge of red core
        (4, (145, 0.118, 0.148, 0, 0, 0.0), (95, 0.128, 0.178, 0, 5, 0.198), (95, 0.215, 0.305, 0, 8, 0.335), 2.8),
        # 起始区 (gray)
        (8, (120, 0.008, 0.040, 0, 0, 0.0), (78, 0.012, 0.050, 0, 0, 0.0), (82, 0.016, 0.082, 0, 0, 0.0), 4.0),
        # 低密区 (light blue): bright base strip across all three windows
        (3, (165, 0.006, 0.034, 0, 0, 0.0), (102, 0.010, 0.044, 0, 0, 0.0), (108, 0.014, 0.068, 0, 0, 0.0), 4.3),
    ]

    for cat_idx, w1, w2, w3, z_base in inset_layers:
        c = colors[cat_idx]
        xs_all, ys_all = [], []
        for t_grid, params in ((t_win1, w1), (t_win2, w2), (t_win3, w3)):
            tx, yy = _sample_window(t_grid, *params)
            xs_all.append(tx)
            ys_all.append(yy)
        tx = np.concatenate(xs_all)
        yy = np.concatenate(ys_all)
        # Distribute markers across the 18 density symbols
        m_ids = rng.integers(0, 18, len(tx))
        for m_idx in range(18):
            mask = m_ids == m_idx
            if not np.any(mask):
                continue
            _plot_marker(
                ax_in, tx[mask], yy[mask], c, marker_specs[m_idx],
                scale=0.44, alpha=0.95, zorder=z_base, lw_scale=0.88,
            )

    # Characteristic isolated outlier points visible in reference inset
    _plot_marker(ax_in, [0.4], [0.590], colors[6], marker_specs[4], scale=0.60, zorder=5.0, lw_scale=1.1)   # red x near 0.6
    _plot_marker(ax_in, [25.8], [0.398], colors[8], marker_specs[1], scale=0.52, zorder=5.0, lw_scale=1.0)  # gray o near 0.4
    _plot_marker(ax_in, [53.6], [0.002], colors[8], marker_specs[1], scale=0.48, zorder=5.0, lw_scale=0.9)  # gray o near 0.0

    # ---------------------------------------------------------
    # Panel label 'd' and two compact header legends (fig coords)
    # ---------------------------------------------------------
    fig.text(0.042, 0.935, "d", fontsize=17, fontweight="bold", ha="left", va="center", color="#111111")

    # Legend 1: 9 category colors in 2 rows (5 + 4)
    row1_x = [0.165, 0.295, 0.425, 0.555, 0.678]
    row1_y = 0.916
    row2_x = [0.165, 0.295, 0.425, 0.555]
    row2_y = 0.875

    for idx, (lx, label) in enumerate(zip(row1_x, cat_labels[:5])):
        ax_leg_dot = fig.add_axes([lx - 0.011, row1_y - 0.012, 0.022, 0.024], frameon=False)
        ax_leg_dot.set_xlim(-1, 1)
        ax_leg_dot.set_ylim(-1, 1)
        ax_leg_dot.set_xticks([])
        ax_leg_dot.set_yticks([])
        ax_leg_dot.scatter([0], [0], s=42, color=colors[idx], edgecolors="none")
        fig.text(lx + 0.016, row1_y, label, fontsize=9.8, va="center", ha="left", color="#222222")

    for offset, (lx, label) in enumerate(zip(row2_x, cat_labels[5:])):
        idx = 5 + offset
        ax_leg_dot = fig.add_axes([lx - 0.011, row2_y - 0.012, 0.022, 0.024], frameon=False)
        ax_leg_dot.set_xlim(-1, 1)
        ax_leg_dot.set_ylim(-1, 1)
        ax_leg_dot.set_xticks([])
        ax_leg_dot.set_yticks([])
        ax_leg_dot.scatter([0], [0], s=42, color=colors[idx], edgecolors="none")
        fig.text(lx + 0.016, row2_y, label, fontsize=9.8, va="center", ha="left", color="#222222")

    # Legend 2: 特征密度 markers (3 rows: 8 + 8 + 2)
    fig.text(0.200, 0.834, "特征密度:", fontsize=9.2, va="center", ha="left", color="#222222")
    leg_m_rows = [
        (0.834, 0.00, 8, [0.305, 0.388, 0.471, 0.554, 0.637, 0.720, 0.803, 0.886]),
        (0.808, 0.00, 8, [0.305, 0.388, 0.471, 0.554, 0.637, 0.720, 0.803, 0.886]),
        (0.782, 0.00, 2, [0.305, 0.388]),
    ]
    m_cursor = 0
    for ry, _, n_cols, xs in leg_m_rows:
        for lx in xs[:n_cols]:
            ax_m = fig.add_axes([lx - 0.010, ry - 0.011, 0.020, 0.022], frameon=False)
            ax_m.set_xlim(-1, 1)
            ax_m.set_ylim(-1, 1)
            ax_m.set_xticks([])
            ax_m.set_yticks([])
            _plot_marker(
                ax_m, [0], [0], "#1A1A1A", marker_specs[m_cursor],
                scale=0.68 if m_cursor < 16 else 0.78, lw_scale=0.95,
            )
            fig.text(lx + 0.012, ry, density_vals[m_cursor], fontsize=8.4, va="center", ha="left", color="#222222")
            m_cursor += 1

    # Invisible full-figure bounds anchor so tight bounding box keeps exact target aspect ratio
    fig.patches.extend([
        matplotlib.patches.Rectangle(
            (0.0, 0.0), 1.0, 1.0,
            transform=fig.transFigure, facecolor="none", edgecolor="none", zorder=0,
        )
    ])

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
