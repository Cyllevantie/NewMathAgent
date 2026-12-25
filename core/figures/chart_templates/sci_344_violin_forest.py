# -*- coding: utf-8 -*-
"""1:1 replication of Nature Medicine Fig 1 (d00344): composite survival, forest & cohort panel."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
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
    """Return exact original colors by default, or recolor when theme env vars are set."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_cust = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_cust:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal.extend(pal)
        return {
            "pie": [pal[0], pal[1], pal[2], pal[3], pal[4]],
            "forest_blue": pal[0],
            "forest_red": pal[1],
            "forest_gray": "#9E9D9F",
            "high": pal[0],
            "mid": pal[3],
            "low": pal[1],
            "bar_high": pal[0],
            "bar_mid": pal[3],
            "bar_low": pal[1],
            "violin_fill": [
                matplotlib.colors.to_rgba(pal[0], 0.30),
                matplotlib.colors.to_rgba(pal[3], 0.30),
                matplotlib.colors.to_rgba(pal[1], 0.30),
            ],
            "violin_box": [
                matplotlib.colors.to_rgba(pal[0], 0.65),
                matplotlib.colors.to_rgba(pal[3], 0.65),
                matplotlib.colors.to_rgba(pal[1], 0.65),
            ],
            "violin_dot": [pal[0], pal[3], pal[1]],
        }

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        cs = [cmap(v) for v in (0.15, 0.38, 0.58, 0.78, 0.92)]
        return {
            "pie": cs,
            "forest_blue": cmap(0.20),
            "forest_red": cmap(0.85),
            "forest_gray": cmap(0.52),
            "high": cmap(0.18),
            "mid": cmap(0.55),
            "low": cmap(0.88),
            "bar_high": cmap(0.18),
            "bar_mid": cmap(0.55),
            "bar_low": cmap(0.88),
            "violin_fill": [
                matplotlib.colors.to_rgba(cmap(0.18), 0.30),
                matplotlib.colors.to_rgba(cmap(0.55), 0.30),
                matplotlib.colors.to_rgba(cmap(0.88), 0.30),
            ],
            "violin_box": [
                matplotlib.colors.to_rgba(cmap(0.18), 0.65),
                matplotlib.colors.to_rgba(cmap(0.55), 0.65),
                matplotlib.colors.to_rgba(cmap(0.88), 0.65),
            ],
            "violin_dot": [cmap(0.18), cmap(0.55), cmap(0.88)],
        }

    return {
        "pie": ["#72C9B3", "#E08791", "#6D2A8A", "#2591CC", "#F9BA81"],
        "forest_blue": "#5A8BB5",
        "forest_red": "#C53E45",
        "forest_gray": "#9E9DA0",
        "high": "#2D93CE",
        "mid": "#F38F28",
        "low": "#CC383A",
        "bar_high": "#1C8FCC",
        "bar_mid": "#F38F28",
        "bar_low": "#CC383A",
        "violin_fill": ["#C8DCF5", "#FCE0C4", "#F4D0CB"],
        "violin_box": ["#73A3DB", "#F8B376", "#E08682"],
        "violin_dot": ["#1B75B5", "#E87A1E", "#C43537"],
    }


def _make_km_curve(anchors, n_steps, censor_times, rng, final_drop=None):
    """Build realistic monotonic step-function Kaplan-Meier curve with censoring ticks."""
    ts_a = np.array([p[0] for p in anchors], dtype=float)
    ys_a = np.array([p[1] for p in anchors], dtype=float)

    t_events = [0.0]
    y_events = [1.0]
    for i in range(len(ts_a) - 1):
        t0, t1 = ts_a[i], ts_a[i + 1]
        y0, y1 = ys_a[i], ys_a[i + 1]
        m = max(1, int(n_steps[i]))
        if m == 1 and abs(y1 - y0) < 1e-6:
            t_events.append(t1)
            y_events.append(y1)
            continue
        sub_t = np.sort(rng.uniform(t0 + 0.08, t1 - 0.05, size=m))
        weights = rng.exponential(1.0, size=m)
        weights /= weights.sum()
        cur_y = y0
        for j in range(m):
            cur_y -= (y0 - y1) * weights[j]
            t_events.append(sub_t[j])
            y_events.append(cur_y)
    t_events.append(ts_a[-1])
    y_events.append(ys_a[-1])

    if final_drop is not None:
        t_events.append(final_drop[0])
        y_events.append(final_drop[1])

    t_arr = np.array(t_events)
    y_arr = np.array(y_events)

    c_x = np.array(censor_times, dtype=float)
    idx = np.searchsorted(t_arr, c_x, side="right") - 1
    idx = np.clip(idx, 0, len(y_arr) - 1)
    c_y = y_arr[idx]
    return t_arr, y_arr, c_x, c_y


def _sample_violin(n, q1, med, q3, vmax, rng, shape_power=1.25):
    """Generate smooth bounded positive distribution matching exact quartiles and range."""
    # Piecewise Beta/uniform mapping over 4 quantile bins
    n1 = n // 4
    n2 = n // 4
    n3 = n // 4
    n4 = n - (n1 + n2 + n3)
    s1 = q1 * (rng.beta(1.5, 1.3, size=n1))
    s2 = rng.uniform(q1, med, size=n2)
    s3 = rng.uniform(med, q3, size=n3)
    tail = rng.beta(1.15, 2.3 * shape_power, size=n4)
    s4 = q3 + (vmax - q3) * tail
    data = np.concatenate([s1, s2, s3, s4])
    data = np.clip(data, 1.2, vmax)
    return data


def _plot_kde_violin(ax, pos, data, fill_color, box_color, dot_color, rng, width=0.39):
    """Draw symmetric KDE violin with embedded boxplot and jittered points."""
    from scipy.stats import gaussian_kde

    y_min, y_max = float(np.min(data)), float(np.max(data))
    y_grid = np.linspace(max(0.0, y_min - 2.0), min(88.0, y_max + 2.0), 220)
    kde = gaussian_kde(data, bw_method=0.34)
    dens = kde(y_grid)
    dens_scaled = dens / dens.max() * width

    # Clip tails strictly to data range
    mask = (y_grid >= max(0.0, y_min - 0.8)) & (y_grid <= y_max + 0.8)
    yg = y_grid[mask]
    dg = dens_scaled[mask]
    # Close ends cleanly
    yg = np.concatenate([[yg[0]], yg, [yg[-1]]])
    dg = np.concatenate([[0.0], dg, [0.0]])

    ax.fill_betweenx(yg, pos - dg, pos + dg, facecolor=fill_color, edgecolor="#333333",
                     linewidth=0.85, zorder=2)

    q1, med, q3 = np.percentile(data, [25, 50, 75])
    iqr = q3 - q1
    w_lo = max(y_min, q1 - 1.5 * iqr)
    w_hi = min(y_max, q3 + 1.5 * iqr)

    # Whiskers
    ax.plot([pos, pos], [w_lo, q1], color="#222222", linewidth=0.95, zorder=3)
    ax.plot([pos, pos], [q3, w_hi], color="#222222", linewidth=0.95, zorder=3)

    # Box
    box_w = 0.44
    rect = mpatches.Rectangle((pos - box_w / 2, q1), box_w, q3 - q1,
                              facecolor=box_color, edgecolor="#222222",
                              linewidth=0.9, zorder=4)
    ax.add_patch(rect)
    ax.plot([pos - box_w / 2, pos + box_w / 2], [med, med],
            color="#1A1A1A", linewidth=1.8, zorder=5)

    # Jitter points proportional to local violin half-width
    d_at_pts = kde(data) / dens.max() * width
    jitter = rng.uniform(-0.72, 0.72, size=len(data)) * np.maximum(d_at_pts, 0.05)
    ax.scatter(pos + jitter, data, s=3.6, color=dot_color, edgecolors="none",
               alpha=0.80, zorder=4.5, rasterized=True)


def build_figure(out_png: Path):
    rng = np.random.default_rng(20260344)
    C = _resolve_colors()

    fig = plt.figure(figsize=(10.0, 12.48), facecolor="#FFFFFF")
    fig.patch.set_facecolor("#FFFFFF")

    # -------------------------------------------------------------------------
    # Panel a: Cohort Composition Pie Chart
    # -------------------------------------------------------------------------
    fig.text(0.012, 0.968, "a", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    ax_a = fig.add_axes([0.025, 0.785, 0.275, 0.175])
    ax_a.set_aspect("equal")
    sizes = [225, 166, 37, 124, 28]
    labels_leg = [
        ("组别 A", "三级高载工况"),
        ("组别 B", "二级标准工况"),
        ("组别 C", "一级高风险工况"),
        ("组别 D", "稳态子工况 1"),
        ("组别 E", "稳态子工况 2"),
    ]
    wedges, _ = ax_a.pie(
        sizes,
        colors=C["pie"],
        startangle=90,
        counterclock=False,
        radius=1.0,
        wedgeprops=dict(linewidth=0.0, edgecolor="none"),
    )
    ax_a.text(0.0, 1.12, r"$N = 580$", ha="center", va="bottom", fontsize=8.5, color="#111111")

    total = sum(sizes)
    angle = 90.0
    label_r = [0.60, 0.62, 0.72, 0.66, 0.78]
    txt_colors = ["#FFFFFF", "#FFFFFF", "#FFFFFF", "#FFFFFF", "#222222"]
    for val, r, tc in zip(sizes, label_r, txt_colors):
        sweep = val / total * 360.0
        mid = np.deg2rad(angle - sweep / 2.0)
        ax_a.text(r * np.cos(mid), r * np.sin(mid), str(val),
                  ha="center", va="center", fontsize=8.0, fontweight="medium", color=tc)
        angle -= sweep

    # Vertical legend to the right of pie
    leg_x = 0.315
    leg_ys = [0.922, 0.880, 0.838, 0.796, 0.754]
    for (title, sub), col, ly in zip(labels_leg, C["pie"], leg_ys):
        patch = mpatches.Rectangle((leg_x, ly + 0.008), 0.013, 0.010,
                                   facecolor=col, edgecolor="none", transform=fig.transFigure)
        fig.patches.append(patch)
        fig.text(leg_x + 0.018, ly + 0.013, title, fontsize=7.8, va="center", ha="left", color="#111111")
        fig.text(leg_x + 0.008, ly - 0.004, sub, fontsize=7.5, va="center", ha="left", color="#222222")

    # -------------------------------------------------------------------------
    # Panel b: Forest Plot + -log10(P) + -log10(FDR)
    # -------------------------------------------------------------------------
    fig.text(0.492, 0.968, "b", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    features = [
        ("特征 A 占比",       0.66, 0.56, 0.78, 5.75, 4.70, "blue"),
        ("特征 A 计数",       0.74, 0.63, 0.87, 3.62, 2.95, "blue"),
        ("特征 B 占比",       0.79, 0.68, 0.92, 2.75, 2.15, "blue"),
        ("特征 B 计数",       0.84, 0.73, 0.96, 1.92, 1.38, "blue"),
        ("特征 C 占比",       0.92, 0.80, 1.05, 0.72, 0.42, "gray"),
        ("特征 D 占比",       0.96, 0.84, 1.09, 0.40, 0.22, "gray"),
        ("特征 E 计数",       0.97, 0.85, 1.11, 0.30, 0.16, "gray"),
        ("特征 F 计数",       0.98, 0.85, 1.12, 0.12, 0.06, "gray"),
        ("特征 G 计数",       0.99, 0.86, 1.13, 0.05, 0.02, "gray"),
        ("特征 H 计数",       1.00, 0.87, 1.14, 0.04, 0.02, "gray"),
        ("特征 I 计数",       1.01, 0.88, 1.16, 0.14, 0.07, "gray"),
        ("特征 J 占比",       1.03, 0.90, 1.18, 0.26, 0.14, "gray"),
        ("指标比值 E/G",      1.05, 0.91, 1.21, 0.36, 0.20, "gray"),
        ("特征 J 计数",       1.07, 0.93, 1.23, 0.42, 0.25, "gray"),
        ("特征 K 计数",       1.21, 1.05, 1.40, 1.72, 1.28, "red"),
        ("特征 L 占比",       1.29, 1.11, 1.50, 2.38, 1.88, "red"),
        ("特征 L 计数",       1.39, 1.19, 1.62, 3.82, 3.02, "red"),
    ]
    n_feat = len(features)
    y_pos = np.arange(n_feat)[::-1]  # top feature at y=16

    ax_b1 = fig.add_axes([0.625, 0.742, 0.106, 0.205])
    ax_b2 = fig.add_axes([0.746, 0.742, 0.098, 0.205])
    ax_b3 = fig.add_axes([0.858, 0.742, 0.098, 0.205])

    color_map = {"blue": C["forest_blue"], "gray": C["forest_gray"], "red": C["forest_red"]}

    ax_b1.axvline(1.0, color="#222222", linestyle=(0, (3, 3)), linewidth=0.9, zorder=1)
    for y, (name, hr, lo, hi, lp, lf, grp) in zip(y_pos, features):
        col = color_map[grp]
        ax_b1.plot([lo, hi], [y, y], color="#222222", linewidth=0.95, zorder=2)
        ax_b1.scatter([hr], [y], s=19, color=col, edgecolors="none", zorder=3)
        ax_b2.barh(y, lp, height=0.72, color=col, edgecolor="none", zorder=2)
        ax_b3.barh(y, lf, height=0.72, color=col, edgecolor="none", zorder=2)

    ax_b1.set_yticks(y_pos)
    ax_b1.set_yticklabels([f[0] for f in features], fontsize=7.0, color="#111111")
    ax_b1.set_ylabel("系统特征指标", fontsize=8.0, labelpad=6, color="#111111")
    ax_b1.set_ylim(-0.7, n_feat - 0.3)
    ax_b1.set_xlim(0.42, 2.08)
    ax_b1.set_xticks([0.5, 1.0, 1.5, 2.0])
    ax_b1.set_xticklabels(["0.5", "1.0", "1.5", "2.0"], fontsize=7.2)
    ax_b1.set_xlabel("风险比 HR (95% CI)", fontsize=7.8, labelpad=3, color="#111111")
    ax_b1.tick_params(axis="y", length=2.8, width=0.7, pad=3)
    ax_b1.tick_params(axis="x", length=2.8, width=0.7, pad=2)
    ax_b1.spines["top"].set_visible(False)
    ax_b1.spines["right"].set_visible(False)
    for sp in ("left", "bottom"):
        ax_b1.spines[sp].set_linewidth(0.75)
        ax_b1.spines[sp].set_color("#222222")
    ax_b1.text(1.0, n_feat - 0.05, r"$N = 580$", ha="center", va="bottom", fontsize=7.6, color="#111111")

    # Arrows below forest plot ("高值更优" / "低值更优")
    ax_b1.annotate("", xy=(0.45, -3.95), xytext=(0.98, -3.95), annotation_clip=False,
                   arrowprops=dict(arrowstyle="->", color=C["forest_blue"], lw=1.6, shrinkA=0, shrinkB=0))
    ax_b1.text(0.71, -4.60, "高值更优", ha="center", va="top", fontsize=6.9, color="#111111", clip_on=False)
    ax_b1.annotate("", xy=(1.98, -3.95), xytext=(1.04, -3.95), annotation_clip=False,
                   arrowprops=dict(arrowstyle="->", color=C["forest_red"], lw=1.6, shrinkA=0, shrinkB=0))
    ax_b1.text(1.51, -4.60, "低值更优", ha="center", va="top", fontsize=6.9, color="#111111", clip_on=False)

    p05 = -np.log10(0.05)   # 1.301
    p001 = -np.log10(0.001) # 3.000
    for ax, xlabel, p_prefix in [
        (ax_b2, r"$-\log_{10}(P)$", r"$P$"),
        (ax_b3, r"$-\log_{10}(\mathrm{FDR})$", r"$P_{\mathrm{adj}}$"),
    ]:
        ax.axvline(p05, color="#222222", linestyle=(0, (3, 3)), linewidth=0.85, zorder=3)
        ax.axvline(p001, color="#222222", linestyle=(0, (3, 3)), linewidth=0.85, zorder=3)
        ax.set_yticks([])
        ax.set_ylim(-0.7, n_feat - 0.3)
        ax.set_xlim(-0.2, 6.2)
        ax.set_xticks([0, 2, 4, 6])
        ax.set_xticklabels(["0", "2", "4", "6"], fontsize=7.2)
        ax.set_xlabel(xlabel, fontsize=7.8, labelpad=3, color="#111111")
        ax.tick_params(axis="x", length=2.8, width=0.7, pad=2)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_linewidth(0.75)
            ax.spines[sp].set_color("#222222")
        # Staggered top dashed-line annotations with thin guide lines
        ax.plot([p05, 0.72], [n_feat - 0.25, n_feat + 0.38], color="#444444",
                linewidth=0.65, clip_on=False)
        ax.text(0.68, n_feat + 0.45, p_prefix + r"$=0.05$", ha="center", va="bottom",
                fontsize=6.6, color="#111111", clip_on=False)
        ax.plot([p001, 3.85], [n_feat - 0.25, n_feat + 0.38], color="#444444",
                linewidth=0.65, clip_on=False)
        ax.text(4.02, n_feat + 0.45, p_prefix + r"$=0.001$", ha="center", va="bottom",
                fontsize=6.6, color="#111111", clip_on=False)

    # -------------------------------------------------------------------------
    # Panel c: Main Kaplan-Meier Curve + Number at Risk Table
    # -------------------------------------------------------------------------
    fig.text(0.112, 0.672, "c", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    ax_c = fig.add_axes([0.195, 0.422, 0.625, 0.210])
    ax_c_tbl = fig.add_axes([0.195, 0.312, 0.625, 0.050])

    # KM anchors matching visual curves closely
    anc_hi_c = [(0, 1.00), (3, 0.96), (4.5, 0.80), (10, 0.75), (20, 0.67),
                (35, 0.635), (50, 0.61), (65, 0.58), (82.5, 0.58)]
    anc_md_c = [(0, 1.00), (3.5, 0.75), (6.5, 0.64), (15, 0.56), (25, 0.515),
                (40, 0.48), (55, 0.455), (65, 0.40), (82.5, 0.37)]
    anc_lo_c = [(0, 1.00), (3.5, 0.65), (6.5, 0.51), (15, 0.425), (25, 0.40),
                (40, 0.36), (55, 0.34), (78, 0.34), (82.5, 0.28)]

    cens_hi_c = np.concatenate([rng.uniform(4, 22, 16), rng.uniform(22, 55, 22), rng.uniform(55, 81, 14)])
    cens_md_c = np.concatenate([rng.uniform(4, 22, 18), rng.uniform(22, 55, 24), rng.uniform(55, 81, 12)])
    cens_lo_c = np.concatenate([rng.uniform(4, 22, 12), rng.uniform(22, 55, 16), rng.uniform(55, 81, 9)])

    t_hi, y_hi, cx_hi, cy_hi = _make_km_curve(anc_hi_c, [2, 6, 4, 8, 6, 5, 4, 2], cens_hi_c, rng)
    t_md, y_md, cx_md, cy_md = _make_km_curve(anc_md_c, [8, 7, 10, 8, 7, 6, 5, 4], cens_md_c, rng, final_drop=(82.8, 0.01))
    t_lo, y_lo, cx_lo, cy_lo = _make_km_curve(anc_lo_c, [9, 6, 7, 5, 5, 4, 2, 3], cens_lo_c, rng)

    for (tx, ty, cx, cy, col) in [
        (t_lo, y_lo, cx_lo, cy_lo, C["low"]),
        (t_md, y_md, cx_md, cy_md, C["mid"]),
        (t_hi, y_hi, cx_hi, cy_hi, C["high"]),
    ]:
        ax_c.step(tx, ty, where="post", color=col, linewidth=1.8, zorder=3)
        ax_c.vlines(cx, cy - 0.004, cy + 0.018, colors=col, linewidth=0.75, zorder=4)

    # Right-side endpoint labels
    ax_c.text(83.8, 0.58, ">37.7%", color=C["high"], fontsize=7.1, va="center", ha="left")
    ax_c.text(83.8, 0.37, "12.2–37.7%", color=C["mid"], fontsize=7.1, va="center", ha="left")
    ax_c.text(83.8, 0.28, "≤12.2%", color=C["low"], fontsize=7.1, va="center", ha="left")

    # Legend above Panel c
    fig.text(0.508, 0.665, "特征 A 占比 (%) 分层", ha="center", va="center", fontsize=8.8, color="#111111")
    leg_handles = [
        Line2D([0], [0], color=C["low"], lw=2.0, label="低组"),
        Line2D([0], [0], color=C["mid"], lw=2.0, label="中组"),
        Line2D([0], [0], color=C["high"], lw=2.0, label="高组"),
    ]
    ax_c.legend(handles=leg_handles, loc="lower center", bbox_to_anchor=(0.5, 1.008),
                ncol=3, frameon=False, fontsize=8.0, handlelength=1.1, columnspacing=1.3,
                handletextpad=0.45)

    # Statistics inside Panel c
    ax_c.text(68.2, 0.90, r"比例风险 $P = 1.3 \times 10^{-6}$", fontsize=7.5, ha="right", va="center", color="#111111")
    ax_c.text(68.2, 0.82, r"对数秩 $P = 1.1 \times 10^{-5}$", fontsize=7.5, ha="right", va="center", color="#111111")

    ax_c.text(1.5, 0.175, r"高组 vs 低组, HR (95% CI) = 0.46 (0.31–0.68), $P = 9.8 \times 10^{-5}$",
              fontsize=7.2, ha="left", va="center", color="#111111")
    ax_c.text(1.5, 0.105, r"高组 vs 中组, HR (95% CI) = 0.57 (0.41–0.79), $P = 6.4 \times 10^{-4}$",
              fontsize=7.2, ha="left", va="center", color="#111111")
    ax_c.text(1.5, 0.035, r"中组 vs 低组, HR (95% CI) = 0.70 (0.54–0.92), $P = 8.9 \times 10^{-3}$",
              fontsize=7.2, ha="left", va="center", color="#111111")

    ax_c.set_xlim(-3.5, 84.5)
    ax_c.set_ylim(-0.04, 1.05)
    ax_c.set_xticks([0, 20, 40, 60, 80])
    ax_c.set_yticks([0.00, 0.25, 0.50, 0.75, 1.00])
    ax_c.set_yticklabels(["0", "0.25", "0.50", "0.75", "1.00"], fontsize=7.8)
    ax_c.tick_params(axis="x", labelsize=7.8, length=3, width=0.75, pad=2)
    ax_c.tick_params(axis="y", labelsize=7.8, length=3, width=0.75, pad=3)
    ax_c.set_xlabel("运行时间 (月)", fontsize=8.4, labelpad=3, color="#111111")
    ax_c.set_ylabel("无失效概率", fontsize=8.4, labelpad=6, color="#111111")
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    for sp in ("left", "bottom"):
        ax_c.spines[sp].set_linewidth(0.8)
        ax_c.spines[sp].set_color("#222222")

    # Number at risk table for c
    risk_cols = [0, 20, 40, 60, 80]
    risk_c = [
        ("低组", C["low"],  [147, 56, 46, 24, 3]),
        ("中组", C["mid"],  [288, 148, 108, 37, 3]),
        ("高组", C["high"], [145, 91, 50, 10, 2]),
    ]
    ax_c_tbl.set_title("在险样本数", fontsize=8.2, pad=5, color="#111111")
    for r_idx, (lbl, col, vals) in enumerate(risk_c):
        ry = 2 - r_idx
        for xv, v in zip(risk_cols, vals):
            ax_c_tbl.text(xv, ry, str(v), ha="center", va="center", fontsize=7.7, color="#111111")
    ax_c_tbl.set_xlim(-3.5, 84.5)
    ax_c_tbl.set_ylim(-0.55, 2.55)
    ax_c_tbl.set_xticks(risk_cols)
    ax_c_tbl.set_yticks([0, 1, 2])
    ax_c_tbl.set_yticklabels(["高组", "中组", "低组"], fontsize=7.8)
    for tick_lbl, col in zip(ax_c_tbl.get_yticklabels(), [C["high"], C["mid"], C["low"]]):
        tick_lbl.set_color(col)
    ax_c_tbl.set_ylabel("分层", fontsize=8.2, labelpad=6, color="#111111")
    ax_c_tbl.set_xlabel("运行时间 (月)", fontsize=8.2, labelpad=3, color="#111111")
    ax_c_tbl.tick_params(axis="x", labelsize=7.7, length=3, width=0.75, pad=2)
    ax_c_tbl.tick_params(axis="y", length=3, width=0.75, pad=3)
    ax_c_tbl.spines["top"].set_visible(False)
    ax_c_tbl.spines["right"].set_visible(False)
    for sp in ("left", "bottom"):
        ax_c_tbl.spines[sp].set_linewidth(0.8)
        ax_c_tbl.spines[sp].set_color("#222222")

    # -------------------------------------------------------------------------
    # Panel d: Ongoing Stability Rate Bar Chart
    # -------------------------------------------------------------------------
    fig.text(0.012, 0.258, "d", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    ax_d = fig.add_axes([0.062, 0.056, 0.246, 0.184])
    bar_x = np.array([0, 1, 2])
    bar_h = [59.3, 41.7, 29.2]
    bar_lbls = ["高组", "中组", "低组"]
    bar_fracs = ["80/135", "113/271", "40/137"]
    bar_cols = [C["bar_high"], C["bar_mid"], C["bar_low"]]

    bars = ax_d.bar(bar_x, bar_h, width=0.88, color=bar_cols, edgecolor="none", zorder=2)
    for bx, bh, bf in zip(bar_x, bar_h, bar_fracs):
        ax_d.text(bx, bh + 5.6, f"{bh:.1f}%", ha="center", va="bottom", fontsize=7.5, color="#111111")
        ax_d.text(bx, bh + 1.4, bf, ha="center", va="bottom", fontsize=7.3, color="#111111")

    ax_d.set_ylim(0, 72)
    ax_d.set_xlim(-0.58, 2.58)
    ax_d.set_xticks(bar_x)
    ax_d.set_xticklabels(bar_lbls, fontsize=7.9, color="#111111")
    ax_d.set_yticks([0, 10, 20, 30, 40, 50, 60, 70])
    ax_d.set_yticklabels(["0", "10", "20", "30", "40", "50", "60", "70"], fontsize=7.6)
    ax_d.set_xlabel("特征 A 占比 (%) 分层", fontsize=8.1, labelpad=4, color="#111111")
    ax_d.set_ylabel("持续稳态率 (%)", fontsize=8.1, labelpad=5, color="#111111")
    ax_d.tick_params(axis="both", length=3, width=0.75, pad=3)
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    for sp in ("left", "bottom"):
        ax_d.spines[sp].set_linewidth(0.8)
        ax_d.spines[sp].set_color("#222222")

    # -------------------------------------------------------------------------
    # Panel e: Subset KM Curve + Risk Table
    # -------------------------------------------------------------------------
    fig.text(0.326, 0.258, "e", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    ax_e = fig.add_axes([0.392, 0.130, 0.278, 0.104])
    ax_e_tbl = fig.add_axes([0.392, 0.044, 0.278, 0.036])

    fig.text(0.531, 0.256, "稳态子集中按特征 A 分层的无失效曲线", ha="center", va="center", fontsize=7.5, color="#111111")

    anc_hi_e = [(0, 1.00), (4, 0.94), (10, 0.87), (25, 0.785), (45, 0.745), (60, 0.708), (82.5, 0.708)]
    anc_md_e = [(0, 1.00), (4, 0.88), (12, 0.78), (28, 0.71), (45, 0.65), (60, 0.56), (78, 0.525), (82.5, 0.01)]
    anc_lo_e = [(0, 1.00), (4, 0.85), (12, 0.69), (28, 0.635), (45, 0.57), (60, 0.535), (78, 0.44), (82.5, 0.44)]

    th_e, yh_e, _, _ = _make_km_curve(anc_hi_e, [2, 5, 5, 4, 3, 1], [], rng)
    tm_e, ym_e, _, _ = _make_km_curve(anc_md_e, [4, 7, 7, 6, 5, 4, 2], [], rng)
    tl_e, yl_e, _, _ = _make_km_curve(anc_lo_e, [5, 5, 4, 4, 3, 2, 1], [], rng)

    ax_e.step(tl_e, yl_e, where="post", color=C["low"], linewidth=1.35, zorder=3)
    ax_e.step(tm_e, ym_e, where="post", color=C["mid"], linewidth=1.35, zorder=3)
    ax_e.step(th_e, yh_e, where="post", color=C["high"], linewidth=1.35, zorder=3)

    leg_e = [
        Line2D([0], [0], color=C["low"], lw=1.6, label="低组"),
        Line2D([0], [0], color=C["mid"], lw=1.6, label="中组"),
        Line2D([0], [0], color=C["high"], lw=1.6, label="高组"),
    ]
    ax_e.legend(handles=leg_e, loc="lower center", bbox_to_anchor=(0.5, 0.99),
                ncol=3, frameon=False, fontsize=7.0, handlelength=1.0, columnspacing=1.0,
                handletextpad=0.35)

    ax_e.text(82.5, 0.905, r"比例风险 $P = 8.5 \times 10^{-3}$", fontsize=6.2, ha="right", va="center", color="#111111")
    ax_e.text(82.5, 0.805, r"对数秩 $P = 3.6 \times 10^{-2}$", fontsize=6.2, ha="right", va="center", color="#111111")

    ax_e.text(-1.2, 0.255, r"高组 vs 低组, HR (95% CI) = 0.61 (0.35–1.09), $P = 9.3 \times 10^{-2}$",
              fontsize=5.2, ha="left", va="center", color="#111111")
    ax_e.text(-1.2, 0.160, r"高组 vs 中组, HR (95% CI) = 0.62 (0.39–0.97), $P = 3.6 \times 10^{-2}$",
              fontsize=5.2, ha="left", va="center", color="#111111")
    ax_e.text(-1.2, 0.065, r"中组 vs 低组, HR (95% CI) = 0.75 (0.50–1.13), $P = 1.7 \times 10^{-1}$",
              fontsize=5.2, ha="left", va="center", color="#111111")

    ax_e.set_xlim(-7.5, 84.5)
    ax_e.set_ylim(-0.04, 1.05)
    ax_e.set_xticks([0, 20, 40, 60, 80])
    ax_e.set_yticks([0.00, 0.25, 0.50, 0.75, 1.00])
    ax_e.set_yticklabels(["0", "0.25", "0.50", "0.75", "1.00"], fontsize=6.9)
    ax_e.tick_params(axis="x", labelsize=6.9, length=2.5, width=0.7, pad=2)
    ax_e.tick_params(axis="y", labelsize=6.9, length=2.5, width=0.7, pad=2)
    ax_e.set_xlabel("运行时间 (月)", fontsize=7.3, labelpad=2, color="#111111")
    ax_e.set_ylabel("无失效概率", fontsize=7.6, labelpad=4, color="#111111")
    ax_e.spines["top"].set_visible(False)
    ax_e.spines["right"].set_visible(False)
    for sp in ("left", "bottom"):
        ax_e.spines[sp].set_linewidth(0.75)
        ax_e.spines[sp].set_color("#222222")

    risk_e = [
        ("低组", C["low"],  [81, 51, 42, 22, 3]),
        ("中组", C["mid"],  [198, 143, 105, 36, 3]),
        ("高组", C["high"], [113, 88, 50, 10, 2]),
    ]
    ax_e_tbl.set_title("在险样本数", fontsize=7.2, pad=3.5, color="#111111")
    for r_idx, (lbl, col, vals) in enumerate(risk_e):
        ry = 2 - r_idx
        for xv, v in zip(risk_cols, vals):
            ax_e_tbl.text(xv, ry, str(v), ha="center", va="center", fontsize=6.8, color="#111111")
    ax_e_tbl.set_xlim(-7.5, 84.5)
    ax_e_tbl.set_ylim(-0.55, 2.55)
    ax_e_tbl.set_xticks(risk_cols)
    ax_e_tbl.set_yticks([0, 1, 2])
    ax_e_tbl.set_yticklabels(["高组", "中组", "低组"], fontsize=6.8)
    for tick_lbl, col in zip(ax_e_tbl.get_yticklabels(), [C["high"], C["mid"], C["low"]]):
        tick_lbl.set_color(col)
    ax_e_tbl.set_ylabel("分层", fontsize=7.4, labelpad=4, color="#111111")
    ax_e_tbl.set_xlabel("运行时间 (月)", fontsize=7.3, labelpad=2, color="#111111")
    ax_e_tbl.tick_params(axis="x", labelsize=6.8, length=2.5, width=0.7, pad=2)
    ax_e_tbl.tick_params(axis="y", length=2.5, width=0.7, pad=2)
    ax_e_tbl.spines["top"].set_visible(False)
    ax_e_tbl.spines["right"].set_visible(False)
    for sp in ("left", "bottom"):
        ax_e_tbl.spines[sp].set_linewidth(0.75)
        ax_e_tbl.spines[sp].set_color("#222222")

    # -------------------------------------------------------------------------
    # Panel f: Violin + Box + Jittered Scatter Plot
    # -------------------------------------------------------------------------
    fig.text(0.692, 0.258, "f", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    ax_f = fig.add_axes([0.742, 0.056, 0.240, 0.184])
    d_ong = _sample_violin(233, 14.8, 27.5, 45.0, 81.5, rng, shape_power=1.05)
    d_rel = _sample_violin(233, 11.2, 21.3, 35.8, 79.0, rng, shape_power=1.18)
    d_non = _sample_violin(77,   7.5, 14.8, 29.8, 75.5, rng, shape_power=1.35)

    for idx_v, (arr, n_txt) in enumerate([(d_ong, "233"), (d_rel, "233"), (d_non, "77")]):
        _plot_kde_violin(
            ax_f, idx_v, arr,
            C["violin_fill"][idx_v], C["violin_box"][idx_v], C["violin_dot"][idx_v],
            rng, width=0.37
        )
        ax_f.text(idx_v, 83.2 if idx_v < 2 else 79.8, rf"$N = {n_txt}$",
                  ha="center", va="bottom", fontsize=7.0, color="#111111")

    ax_f.text(1.0, 95.8, r"$\rho = 0.23, P = 5.2 \times 10^{-8}$",
              ha="center", va="center", fontsize=7.3, color="#111111")
    ax_f.text(1.0, 90.0, r"Kruskal–Wallis, $P = 5.2 \times 10^{-7}$",
              ha="center", va="center", fontsize=7.3, color="#111111")

    ax_f.set_xlim(-0.56, 2.56)
    ax_f.set_ylim(-1.0, 99.0)
    ax_f.set_xticks([0, 1, 2])
    ax_f.set_xticklabels(["持续稳态", "波动回退", "未达标"], fontsize=7.8, color="#111111")
    ax_f.set_yticks([0, 25, 50, 75])
    ax_f.set_yticklabels(["0", "25", "50", "75"], fontsize=7.6)
    ax_f.set_xlabel("稳态响应状态", fontsize=8.1, labelpad=4, color="#111111")
    ax_f.set_ylabel("特征 A 占比 (%)", fontsize=8.1, labelpad=5, color="#111111")
    ax_f.tick_params(axis="both", length=3, width=0.75, pad=3)
    ax_f.spines["top"].set_visible(False)
    ax_f.spines["right"].set_visible(False)
    for sp in ("left", "bottom"):
        ax_f.spines[sp].set_linewidth(0.8)
        ax_f.spines[sp].set_color("#222222")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.10, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
