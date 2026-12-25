import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyArrowPatch, Polygon, Arc
from matplotlib.ticker import LogLocator, NullFormatter, FuncFormatter
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _make_theme():
    """Return color configuration respecting NMA theme-recolor env hooks."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or custom_env or cmap_env)

    if not recolor:
        return {
            "recolor": False,
            "c_countries": ["#0281BE", "#F80102", "#A44BA9", "#01B23A"],
            "c_orange": "#FF8557",
            "c_scatter": "#BCC8DB",
            "c_scatter_edge": "#161920",
            "c_hist": "#D1D1D1",
            "c_hist_edge": "#1F1F1F",
            "c_bg_line": "#B8B8B8",
            "c_bg_dot_edge": "#8A8A8A",
            "c_inset_dot": "#1A1A1A",
            "c_nyc": "#C4C6CA",
            "c_accent_arrow": "#E02020",
            "cmap": None,
            "c_text_num": "#FF8557",
            "c_bg_tint": "#FFFFFF",
        }

    pal = list(get_palette("auto"))
    while len(pal) < 8:
        pal = pal + pal
    cmap = plt.get_cmap(cmap_env) if cmap_env else plt.get_cmap("viridis")
    return {
        "recolor": True,
        "c_countries": [pal[0], pal[1], pal[2], pal[3]],
        "c_orange": pal[4] if cmap_env == "" else matplotlib.colors.to_hex(cmap(0.85)),
        "c_scatter": pal[0],
        "c_scatter_edge": "#161920",
        "c_hist": pal[1],
        "c_hist_edge": "#1F1F1F",
        "c_bg_line": pal[2],
        "c_bg_dot_edge": pal[3],
        "c_inset_dot": pal[0],
        "c_nyc": pal[5],
        "c_accent_arrow": pal[1],
        "cmap": cmap,
        "c_text_num": pal[4],
        "c_bg_tint": "#FFFFFF",
    }


def _generate_data(seed=20250515):
    """Generate statistically faithful urban built-mass scaling dataset (n = 3,588)."""
    rng = np.random.default_rng(seed)

    # 1. Featured countries with exact visual hierarchy in panel a (log10 space)
    # y = log10(M0) + beta * log10(N) — calibrated so lines end cleanly inside 10^10
    featured = [
        # name, beta, log10(M0), log10(N) min, log10(N) max, n_cities
        ("美国", 0.92, 3.24, 4.70, 7.08, 220),
        ("中国", 0.90, 3.01, 4.70, 7.42, 460),
        ("印度尼西亚", 0.91, 2.71, 4.70, 7.26, 120),
        ("印度", 0.89, 2.55, 4.70, 7.22, 360),
    ]

    # 2. Construct country-level beta and M0 distributions matching histograms
    # Left inset beta: mean = 0.88, range ~[0.64, 1.05], peaked around 0.86-0.96
    betas_base = np.concatenate([
        rng.normal(0.86, 0.025, 22),
        rng.normal(0.95, 0.032, 18),
        rng.normal(0.79, 0.022, 12),
        np.array([0.66, 0.69, 0.70, 0.75, 0.82, 0.90, 0.92, 0.99, 1.01, 1.04]),
    ])
    # Exact target mean 0.88
    betas_bg = betas_base - betas_base.mean() + 0.88
    betas_bg = np.clip(betas_bg, 0.63, 1.05)

    # Right inset M0 (log-normal): geometric/log-weighted center ~886 (mean ~ 886 in display)
    log_m0_bg = np.concatenate([
        rng.normal(np.log10(886.0), 0.36, 46),
        rng.normal(np.log10(240.0), 0.22, 8),
        rng.normal(np.log10(4200.0), 0.34, 8),
    ])
    log_m0_bg = np.clip(log_m0_bg, 1.65, 4.35)
    m0_bg = 10.0 ** log_m0_bg

    # Build background countries (use a subset of 58 countries with cities summing to 3588 - featured)
    n_featured = sum(f[5] for f in featured)
    n_bg_total = 3588 - n_featured
    n_bg_countries = len(betas_bg)

    # Skewed city counts per country (realistic Zipf-like)
    raw_counts = rng.lognormal(mean=3.3, sigma=0.8, size=n_bg_countries)
    counts = np.maximum(5, np.round(raw_counts / raw_counts.sum() * n_bg_total).astype(int))
    diff = n_bg_total - counts.sum()
    counts[0] += diff

    all_log_n = []
    all_log_m = []
    all_cent_n = []
    all_cent_m = []
    bg_country_lines = []
    featured_data = []

    def sample_city_log_n(n_pts, lo, hi, large_tail_frac=0.14):
        # Majority clustered near smaller urban populations (log10 N ~ 4.7..5.6)
        n_small = int(n_pts * (1.0 - large_tail_frac))
        n_big = n_pts - n_small
        u = rng.beta(1.15, 3.6, size=n_small)
        x_small = lo + u * (hi - lo) * 0.72
        x_big = lo + 0.15 * (hi - lo) + rng.beta(1.6, 2.2, size=n_big) * (hi - lo) * 0.85
        vals = np.concatenate([x_small, x_big])
        return np.clip(vals, lo, hi)

    for idx, (name, beta, log_m0, lo, hi, n_c) in enumerate(featured):
        ln = sample_city_log_n(n_c, lo, hi, large_tail_frac=0.22 if name in ("中国", "美国") else 0.15)
        if name == "美国":
            # Include a very large metro (New York City) near log10 N ~ 7.28
            ln[-1] = 7.28
        noise_scale = 0.085 if name != "中国" else 0.095
        lm = log_m0 + beta * ln + rng.normal(0.0, noise_scale, size=n_c)
        if name == "美国":
            lm[-1] = log_m0 + beta * ln[-1] - 0.08
        # Centered coordinates relative to country-specific regression intercept & city mean
        c_n = ln - np.mean(ln)
        c_m = lm - np.mean(lm)
        # Ensure global pooled slope is ~0.90 visually matching panel b
        featured_data.append((name, beta, log_m0, lo, hi, ln, lm, c_n, c_m))
        all_log_n.append(ln)
        all_log_m.append(lm)

    # Background countries
    for i in range(n_bg_countries):
        n_c = counts[i]
        beta = betas_bg[i]
        # Keep lines within realistic vertical envelope of panel a matching reference
        log_m0_raw = log_m0_bg[i]
        log_m0_line = 2.86 + (log_m0_raw - 2.95) * 0.45
        y_at_left = log_m0_line + beta * 4.70
        if y_at_left < 6.50:
            log_m0_line += (6.50 - y_at_left)
        elif y_at_left > 7.52:
            log_m0_line -= (y_at_left - 7.52)

        hi = rng.uniform(5.55, 6.72)
        if rng.random() < 0.14:
            hi = rng.uniform(6.72, 7.12)
        lo = 4.70
        ln = sample_city_log_n(n_c, lo, hi, large_tail_frac=0.15)
        noise = rng.normal(0.0, rng.uniform(0.065, 0.115), size=n_c)
        lm = log_m0_line + beta * ln + noise
        bg_country_lines.append((lo, hi, log_m0_line, beta))
        all_log_n.append(ln)
        all_log_m.append(lm)

    all_log_n = np.concatenate(all_log_n)
    all_log_m = np.concatenate(all_log_m)

    # Synthesize centered log population & centered log mass (n = 3,588) for panel b
    # Exact visual distribution from reference panel b:
    # dense cluster around (-0.45..0.0), tighter tapering tail up to x=2.3, slope beta=0.90, R2=0.91
    n_b = 3588
    n_core = 2620
    n_mid = 760
    n_tail = n_b - n_core - n_mid

    x_core = rng.normal(-0.26, 0.16, size=n_core)
    x_core = np.clip(x_core, -0.74, 0.35)
    x_mid = rng.gamma(shape=2.1, scale=0.27, size=n_mid) + 0.02
    x_mid = np.clip(x_mid, -0.1, 1.52)
    x_tail = rng.uniform(0.85, 2.33, size=n_tail)
    x_b = np.concatenate([x_core, x_mid, x_tail])

    # Place NYC explicitly around (1.92, 1.655)
    nyc_x = 1.92
    nyc_y = 1.655
    x_b[-1] = nyc_x
    # Add one farthest point near (2.33, 2.21) matching top-right corner of reference
    x_b[-2] = 2.33

    # Heteroscedastic spread: slightly tighter overall so zero bottom clipping and crisp tapering tail
    sigma = 0.135 * np.exp(-0.55 * np.maximum(x_b + 0.25, 0.0)) + 0.056
    eps = rng.normal(0.0, sigma, size=n_b)
    y_b = 0.90 * x_b + eps
    y_b = np.clip(y_b, -1.03, 2.28)
    y_b[-1] = nyc_y
    y_b[-2] = 2.21

    # Re-center tiny offset so fitted intercept is ~0.00
    slope_b, intercept_b = np.polyfit(x_b, y_b, 1)
    y_b = y_b - intercept_b
    # Re-pin NYC and far point
    y_b[-1] = nyc_y
    y_b[-2] = 2.21
    slope_b, intercept_b = np.polyfit(x_b, y_b, 1)
    ss_res = np.sum((y_b - (slope_b * x_b + intercept_b)) ** 2)
    ss_tot = np.sum((y_b - np.mean(y_b)) ** 2)
    r2_b = 1.0 - ss_res / ss_tot

    return {
        "featured": featured_data,
        "bg_lines": bg_country_lines,
        "all_log_n": all_log_n,
        "all_log_m": all_log_m,
        "betas_hist": betas_bg,
        "m0_hist": m0_bg,
        "x_b": x_b,
        "y_b": y_b,
        "nyc": (nyc_x, nyc_y),
        "slope_b": slope_b,
        "intercept_b": intercept_b,
        "r2_b": r2_b,
    }


def _draw_city_icon(ax, color="#050505"):
    """Draw a crisp monochrome city skyline + perspective bridge icon in axes-fraction coordinates."""
    # Use inset axes in upper-left of panel a so proportions never distort with log axes
    ix = ax.inset_axes([0.055, 0.675, 0.165, 0.255])
    ix.set_xlim(0, 100)
    ix.set_ylim(0, 100)
    ix.axis("off")
    ix.set_patch_artist = False
    ix.patch.set_alpha(0.0)

    # Tall central spire skyscraper
    skyline_polys = [
        # Left low buildings
        [(10, 42), (10, 62), (19, 64), (19, 42)],
        [(15, 42), (15, 70), (22, 71), (22, 42)],
        [(21, 42), (21, 56), (30, 56), (30, 42)],
        # Tall iconic spire tower
        [(28, 42), (28, 72), (31, 72), (31, 83), (33.5, 83), (34.5, 96), (35.5, 83), (38, 83), (38, 72), (41, 72), (41, 42)],
        # Mid-left block
        [(40, 42), (40, 66), (48, 68), (48, 42)],
        [(47, 42), (47, 74), (56, 70), (56, 42)],
        # Mid-right stepped tower
        [(55, 42), (55, 79), (66, 76), (66, 42)],
        [(65, 42), (65, 63), (73, 62), (73, 42)],
        # Right buildings
        [(71, 42), (71, 72), (82, 70), (82, 42)],
        [(81, 42), (81, 61), (90, 58), (90, 42)],
    ]
    for poly in skyline_polys:
        ix.add_patch(Polygon(poly, closed=True, facecolor=color, edgecolor="none", zorder=2))

    # Crisp white vertical window striations on towers for authentic woodcut look
    window_stripes = [
        (13, 46, 13, 59, 1.3),
        (18, 46, 18, 66, 1.2),
        (31, 46, 31, 70, 1.3),
        (35, 46, 35, 79, 1.4),
        (38.5, 46, 38.5, 70, 1.2),
        (43.5, 46, 43.5, 64, 1.3),
        (50.5, 46, 50.5, 69, 1.5),
        (53.5, 46, 53.5, 67, 1.2),
        (58.5, 46, 58.5, 74, 1.4),
        (62.5, 46, 62.5, 73, 1.4),
        (68.5, 46, 68.5, 60, 1.3),
        (74.5, 46, 74.5, 67, 1.4),
        (78.5, 46, 78.5, 66, 1.4),
        (85.0, 46, 85.0, 57, 1.3),
    ]
    for x1, y1, x2, y2, lw in window_stripes:
        ix.plot([x1, x2], [y1, y2], color="#FFFFFF", linewidth=lw, zorder=3)

    # Horizontal window bands on a few buildings
    for y_w in [50, 56, 62, 68]:
        ix.plot([56, 65], [y_w, y_w - 0.8], color="#FFFFFF", linewidth=0.9, zorder=3)
        ix.plot([72, 81], [y_w - 2, y_w - 2.6], color="#FFFFFF", linewidth=0.9, zorder=3)

    # Bridge / elevated viaduct deck
    deck = Polygon([(2, 34), (96, 39), (96, 43), (2, 39)], closed=True, facecolor=color, edgecolor="none", zorder=4)
    ix.add_patch(deck)
    ix.plot([2, 96], [39.6, 43.6], color="#FFFFFF", linewidth=1.2, zorder=5)
    ix.plot([2, 96], [41.2, 45.2], color=color, linewidth=1.8, zorder=5)

    # Viaduct support pillars
    for px, pw, py_top in [(14, 3.6, 35.2), (24, 3.2, 35.8), (64, 3.4, 37.8), (74, 3.8, 38.2), (83, 4.0, 38.6)]:
        ix.add_patch(Polygon([(px, 12), (px + pw, 12), (px + pw, py_top), (px, py_top)],
                             closed=True, facecolor=color, edgecolor="none", zorder=3))
        ix.plot([px + pw * 0.45, px + pw * 0.45], [15, py_top - 1], color="#FFFFFF", linewidth=0.8, zorder=4)

    # Perspective road / railway tracks converging beneath the viaduct
    ix.add_patch(Polygon([(18, 4), (72, 4), (56, 36.5), (39, 35.6)], closed=True, facecolor="#FFFFFF", edgecolor="none", zorder=4))
    rail_left = [(23, 4), (42, 35.8)]
    rail_right = [(67, 4), (53, 36.3)]
    for (x1, y1), (x2, y2) in [(rail_left[0], rail_left[1]), (rail_right[0], rail_right[1])]:
        ix.plot([x1, x2], [y1, y2], color=color, linewidth=2.6, zorder=5)
    # Inner median lines
    ix.plot([36, 46], [4, 36.0], color=color, linewidth=1.3, zorder=5)
    ix.plot([54, 49.5], [4, 36.2], color=color, linewidth=1.3, zorder=5)
    # Railroad ties / highway dashes in perspective
    for t in np.linspace(0.05, 0.90, 8):
        xl = 23 + t * (42 - 23)
        xr = 67 + t * (53 - 67)
        y_t = 4 + t * (36.0 - 4)
        ix.plot([xl, xr], [y_t, y_t + 0.3], color=color, linewidth=2.2 * (1.15 - 0.65 * t), zorder=5)

    # Curved left & right foreground arch shadows
    ix.plot([2, 16], [11, 34], color=color, linewidth=2.0, zorder=4)
    ix.plot([82, 95], [38, 12], color=color, linewidth=2.0, zorder=4)


def _draw_slope_icon(ax, arrow_color="#E02020"):
    """Small schematic icon inside left inset showing varying slope beta."""
    ic = ax.inset_axes([0.02, 0.49, 0.31, 0.42])
    ic.set_xlim(-0.08, 1.15)
    ic.set_ylim(-0.08, 1.12)
    ic.axis("off")
    # Axes arrows
    ic.annotate("", xy=(1.08, 0), xytext=(0, 0), arrowprops=dict(arrowstyle="->", lw=1.0, color="#111111"))
    ic.annotate("", xy=(0, 1.05), xytext=(0, 0), arrowprops=dict(arrowstyle="->", lw=1.0, color="#111111"))
    # Three rays from origin
    ic.plot([0, 0.95], [0, 0.28], color="#111111", lw=1.1)
    ic.plot([0, 0.90], [0, 0.56], color="#111111", lw=1.1)
    ic.plot([0, 0.72], [0, 0.88], color="#111111", lw=1.1)
    # Curved red double-headed arrow across rays
    arc_arrow = FancyArrowPatch(
        (0.86, 0.28), (0.68, 0.86),
        connectionstyle="arc3,rad=0.25",
        arrowstyle="<->", mutation_scale=7, lw=1.15, color=arrow_color,
    )
    ic.add_patch(arc_arrow)


def _draw_intercept_icon(ax, arrow_color="#E02020"):
    """Small schematic icon inside right inset showing varying intercept M0."""
    ic = ax.inset_axes([0.01, 0.50, 0.27, 0.40])
    ic.set_xlim(-0.20, 1.15)
    ic.set_ylim(-0.08, 1.15)
    ic.axis("off")
    ic.annotate("", xy=(1.08, 0), xytext=(0, 0), arrowprops=dict(arrowstyle="->", lw=1.0, color="#111111"))
    ic.annotate("", xy=(0, 1.08), xytext=(0, 0), arrowprops=dict(arrowstyle="->", lw=1.0, color="#111111"))
    # Three parallel lines
    for y0 in [0.18, 0.42, 0.66]:
        ic.plot([0, 0.88], [y0, y0 + 0.34], color="#111111", lw=1.1)
    # Vertical red double-headed arrow at left of lines
    ic.annotate("", xy=(-0.10, 0.72), xytext=(-0.10, 0.14),
                arrowprops=dict(arrowstyle="<->", lw=1.15, color=arrow_color, mutation_scale=7))


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    theme = _make_theme()
    data = _generate_data()

    # Exact aspect ratio 1831 / 738 = 2.481
    fig = plt.figure(figsize=(12.405, 5.0), dpi=240, facecolor="#FFFFFF")

    # Panel positions matching reference spines exactly (left, bottom, width, height)
    ax_a = fig.add_axes([0.062, 0.125, 0.433, 0.822])
    ax_b = fig.add_axes([0.562, 0.125, 0.428, 0.822])

    # ==================== PANEL A ====================
    ax_a.set_xscale("log")
    ax_a.set_yscale("log")
    ax_a.set_xlim(4.4e4, 4.4e7)
    ax_a.set_ylim(1.8e5, 1.55e10)

    # Background city hollow circles
    all_n = 10.0 ** data["all_log_n"]
    all_m = 10.0 ** data["all_log_m"]
    if theme["recolor"] and theme["cmap"] is not None:
        norm_c = (data["all_log_n"] - data["all_log_n"].min()) / (np.ptp(data["all_log_n"]) + 1e-9)
        bg_edge_colors = theme["cmap"](norm_c)
        ax_a.scatter(all_n, all_m, s=11, facecolors="none", edgecolors=bg_edge_colors,
                     linewidths=0.45, alpha=0.48, zorder=1)
    else:
        ax_a.scatter(all_n, all_m, s=11, facecolors="none", edgecolors=theme["c_bg_dot_edge"],
                     linewidths=0.42, alpha=0.45, zorder=1)

    # Background country OLS lines
    for lo, hi, log_m0, beta in data["bg_lines"]:
        xx = np.array([10.0 ** lo, 10.0 ** hi])
        yy = 10.0 ** (log_m0 + beta * np.array([lo, hi]))
        ax_a.plot(xx, yy, color=theme["c_bg_line"], linewidth=0.75, alpha=0.62, zorder=2)

    # Featured country scatter & thick regression lines
    label_offsets = {
        "美国": (1.03, 1.08, "left", "bottom"),
        "中国": (0.82, 0.77, "left", "top"),
        "印度尼西亚": (0.83, 0.90, "left", "top"),
        "印度": (1.02, 0.85, "left", "center"),
    }
    label_anchors = {
        "美国": (1.05e7, 9.6e9, "center"),
        "中国": (1.85e7, 4.1e9, "left"),
        "印度尼西亚": (1.55e7, 2.0e9, "left"),
        "印度": (1.72e7, 9.1e8, "left"),
    }

    for idx, (name, beta, log_m0, lo, hi, ln, lm, _, _) in enumerate(data["featured"]):
        c = theme["c_countries"][idx]
        # Slightly darker cluster markers for featured countries
        ax_a.scatter(10.0 ** ln, 10.0 ** lm, s=9, facecolors="none",
                     edgecolors=c if theme["recolor"] else "#4D4D4D",
                     linewidths=0.4, alpha=0.32, zorder=3)
        xx = np.array([10.0 ** lo, 10.0 ** hi])
        yy = 10.0 ** (log_m0 + beta * np.array([lo, hi]))
        ax_a.plot(xx, yy, color=c, linewidth=2.1, alpha=0.95, zorder=5)

        lx, ly, ha_align = label_anchors[name]
        txt_color = c if theme["recolor"] else "#111111"
        ax_a.text(lx, ly, name, color=txt_color, fontsize=10.5, ha=ha_align, va="center", zorder=8)

    # City skyline + bridge icon in upper-left of Panel a
    _draw_city_icon(ax_a, color="#050505")

    # Axis ticks & labels
    ax_a.set_xticks([1e5, 1e6, 1e7])
    ax_a.set_xticklabels([r"$10^5$", r"$10^6$", r"$10^7$"], fontsize=10.8)
    ax_a.set_yticks([1e6, 1e8, 1e10])
    ax_a.set_yticklabels([r"$10^6$", r"$10^8$", r"$10^{10}$"], fontsize=10.8)
    ax_a.xaxis.set_minor_locator(LogLocator(base=10.0, subs=(), numticks=10))
    ax_a.yaxis.set_minor_locator(LogLocator(base=10.0, subs=(), numticks=10))
    ax_a.xaxis.set_minor_formatter(NullFormatter())
    ax_a.yaxis.set_minor_formatter(NullFormatter())
    ax_a.tick_params(axis="both", which="major", length=5, width=0.9, pad=5, color="#111111")
    ax_a.set_xlabel("城市人口", fontsize=12.5, labelpad=7, color="#111111")
    ax_a.set_ylabel("总建成质量（吨）", fontsize=12.5, labelpad=7, color="#111111")

    for sp in ax_a.spines.values():
        sp.set_linewidth(0.95)
        sp.set_color("#111111")

    # Panel a - Left inset: Histogram of country-specific beta
    in_a1 = ax_a.inset_axes([0.245, 0.155, 0.345, 0.238])
    in_a1.set_facecolor("#FFFFFF")
    bins_beta = np.linspace(0.62, 1.07, 19)
    in_a1.hist(data["betas_hist"], bins=bins_beta, color=theme["c_hist"],
               edgecolor=theme["c_hist_edge"], linewidth=0.75, zorder=2)
    in_a1.axvline(0.88, color=theme["c_orange"], linewidth=2.3, zorder=4)
    in_a1.axvline(1.00, color="#111111", linestyle="--", linewidth=1.3, zorder=3)
    in_a1.set_xlim(0.58, 1.11)
    in_a1.set_ylim(0, 12.2)
    in_a1.set_xticks([0.6, 0.7, 0.8, 0.9, 1.0, 1.1])
    in_a1.set_xticklabels(["0.6", "0.7", "0.8", "0.9", "1.0", "1.1"], fontsize=8.8)
    in_a1.set_yticks([])
    in_a1.tick_params(axis="x", length=3, width=0.8, pad=2.5)
    for sp in ("top", "right", "left"):
        in_a1.spines[sp].set_visible(False)
    in_a1.spines["bottom"].set_linewidth(0.9)
    in_a1.set_title("均值 = 0.88", fontsize=10.5, pad=3, color="#111111")
    in_a1.set_xlabel(r"各国特定指数 $\beta$", fontsize=10.2, labelpad=3, color="#111111")
    _draw_slope_icon(in_a1, arrow_color=theme["c_accent_arrow"])

    # Panel a - Right inset: Log-x histogram of country-specific M0
    in_a2 = ax_a.inset_axes([0.635, 0.155, 0.345, 0.238])
    in_a2.set_facecolor("#FFFFFF")
    log_bins_m0 = np.linspace(1.55, 4.45, 16)
    in_a2.hist(data["m0_hist"], bins=10.0 ** log_bins_m0, color=theme["c_hist"],
               edgecolor=theme["c_hist_edge"], linewidth=0.75, zorder=2)
    in_a2.axvline(886.0, color=theme["c_orange"], linewidth=2.3, zorder=4)
    in_a2.set_xscale("log")
    in_a2.set_xlim(22, 3.8e4)
    in_a2.set_ylim(0, 13.6)
    in_a2.set_xticks([1e2, 1e3, 1e4])
    in_a2.set_xticklabels([r"$10^2$", r"$10^3$", r"$10^4$"], fontsize=8.8)
    in_a2.xaxis.set_minor_locator(LogLocator(base=10.0, subs=(), numticks=10))
    in_a2.xaxis.set_minor_formatter(NullFormatter())
    in_a2.set_yticks([])
    in_a2.tick_params(axis="x", length=3, width=0.8, pad=2.5)
    for sp in ("top", "right", "left"):
        in_a2.spines[sp].set_visible(False)
    in_a2.spines["bottom"].set_linewidth(0.9)
    in_a2.set_title("均值 = 886", fontsize=10.5, pad=3, color="#111111")
    in_a2.set_xlabel("各国特定系数 $M_0$\n(吨/人均$^\\beta$)", fontsize=9.8, labelpad=2.5, color="#111111")
    _draw_intercept_icon(in_a2, arrow_color=theme["c_accent_arrow"])

    # ==================== PANEL B ====================
    x_b = data["x_b"]
    y_b = data["y_b"]
    nyc_x, nyc_y = data["nyc"]

    ax_b.set_xlim(-0.92, 2.42)
    ax_b.set_ylim(-1.12, 2.38)

    # Scatter of n = 3,588 cities
    if theme["recolor"] and theme["cmap"] is not None:
        norm_b = (x_b - x_b.min()) / (np.ptp(x_b) + 1e-9)
        ax_b.scatter(x_b, y_b, s=16, c=norm_b, cmap=theme["cmap"],
                     edgecolors=theme["c_scatter_edge"], linewidths=0.45, alpha=0.82, zorder=2)
    else:
        ax_b.scatter(x_b, y_b, s=15, facecolor=theme["c_scatter"],
                     edgecolors=theme["c_scatter_edge"], linewidths=0.52, alpha=0.72, zorder=2)

    # Reference line: beta = 1, linear scaling
    x_ref = np.array([-0.92, 2.32])
    ax_b.plot(x_ref, x_ref, color="#111111", linestyle=(0, (4.5, 3.2)), linewidth=1.6, zorder=4)

    # Empirical regression line: beta = 0.90
    x_fit = np.array([-0.82, 2.31])
    ax_b.plot(x_fit, 0.90 * x_fit, color=theme["c_orange"], linewidth=2.0, zorder=5)

    # Highlight New York City
    ax_b.scatter([nyc_x], [nyc_y], s=58, facecolor=theme["c_nyc"],
                 edgecolors="#111111", linewidths=1.35, zorder=7)
    ax_b.annotate("纽约市", xy=(nyc_x + 0.01, nyc_y - 0.08), xytext=(1.96, 1.15),
                  ha="center", va="top", fontsize=10.5, color="#111111",
                  arrowprops=dict(arrowstyle="->", color="#111111", lw=1.25, shrinkA=2, shrinkB=2),
                  zorder=8)

    # Reference line annotation
    ax_b.annotate("参考线\n$\\beta = 1$，线性标度",
                  xy=(1.68, 1.69), xytext=(1.26, 2.08),
                  ha="center", va="center", fontsize=10.2, color="#111111",
                  arrowprops=dict(arrowstyle="->", color="#111111", lw=1.15, shrinkA=3, shrinkB=2),
                  zorder=8)

    # Regression equation in upper-left with colored 0.9
    eq_x, eq_y = -0.68, 1.82
    ax_b.text(eq_x, eq_y, r"$\log M = \log M_0 +$", fontsize=11.2, color="#111111",
              ha="left", va="center", zorder=8)
    ax_b.text(eq_x + 0.72, eq_y, "0.9", fontsize=11.2, color=theme["c_text_num"],
              fontweight="bold", ha="left", va="center", zorder=8)
    ax_b.text(eq_x + 0.91, eq_y, r"$\log N$", fontsize=11.2, color="#111111",
              ha="left", va="center", zorder=8)
    ax_b.text(eq_x, eq_y - 0.21, r"$n = 3,588$", fontsize=11.0, color="#111111",
              ha="left", va="center", zorder=8)
    ax_b.text(eq_x, eq_y - 0.42, r"$R^2 = 0.91$", fontsize=11.0, color="#111111",
              ha="left", va="center", zorder=8)

    # Main panel b ticks & labels
    ax_b.set_xticks([0, 1, 2])
    ax_b.set_xticklabels(["0", "1", "2"], fontsize=10.8)
    ax_b.set_yticks([-1, 0, 1, 2])
    ax_b.set_yticklabels(["-1", "0", "1", "2"], fontsize=10.8)
    ax_b.tick_params(axis="both", which="major", length=5, width=0.9, pad=5, color="#111111")
    ax_b.set_xlabel("中心化对数人口", fontsize=12.5, labelpad=7, color="#111111")
    ax_b.set_ylabel("中心化对数质量", fontsize=12.5, labelpad=7, color="#111111")

    for sp in ax_b.spines.values():
        sp.set_linewidth(0.95)
        sp.set_color("#111111")

    # Panel b - Inset: per capita mass residual (log M - log N) vs centered log pop
    # Subtle opaque white backing patch under inset + its axis labels for crisp legibility
    ax_b.add_patch(patches.Rectangle((0.435, 0.004), 0.560, 0.422, transform=ax_b.transAxes,
                                     facecolor="#FFFFFF", edgecolor="none", zorder=5.2))
    in_b = ax_b.inset_axes([0.535, 0.075, 0.455, 0.345], zorder=6)
    in_b.set_facecolor("#FFFFFF")
    y_pc = y_b - x_b
    if theme["recolor"] and theme["cmap"] is not None:
        in_b.scatter(x_b, y_pc, s=6.5, facecolors="none", edgecolors=theme["cmap"](norm_b),
                     linewidths=0.35, alpha=0.40, zorder=2)
    else:
        in_b.scatter(x_b, y_pc, s=6.5, facecolors="none", edgecolors=theme["c_inset_dot"],
                     linewidths=0.38, alpha=0.13, zorder=2)

    # Dashed beta = 0 reference line
    in_b.axhline(0.0, color="#111111", linestyle=(0, (4.2, 3.0)), linewidth=1.35, zorder=3)
    # Orange beta = -0.1 fit line
    in_b.plot(np.array([-0.82, 2.34]), -0.10 * np.array([-0.82, 2.34]),
              color=theme["c_orange"], linewidth=1.85, zorder=4)
    # NYC highlight in inset
    in_b.scatter([nyc_x], [nyc_y - nyc_x], s=42, facecolor=theme["c_nyc"],
                 edgecolors="#111111", linewidths=1.2, zorder=6)

    in_b.text(1.52, 0.12, r"$\beta = 0$", fontsize=10.5, color="#111111", ha="center", va="bottom", zorder=7)
    in_b.text(1.06, -0.32, r"$\beta = -0.1$", fontsize=10.5, color=theme["c_text_num"],
              fontweight="bold", ha="center", va="top", zorder=7)

    in_b.set_xlim(-0.85, 2.42)
    in_b.set_ylim(-0.62, 0.56)
    in_b.set_xticks([])
    in_b.set_yticks([])
    for sp in ("top", "right"):
        in_b.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        in_b.spines[sp].set_linewidth(0.85)
        in_b.spines[sp].set_color("#111111")
    in_b.set_xlabel("对数人口（中心化）", fontsize=10.0, labelpad=4, color="#111111")
    in_b.set_ylabel("人均对数质量\n（中心化）", fontsize=9.8, labelpad=4, color="#111111")

    # ==================== PANEL LABELS ====================
    fig.text(0.011, 0.962, "a", fontsize=14.5, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.510, 0.962, "b", fontsize=14.5, fontweight="bold", ha="left", va="top", color="#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
