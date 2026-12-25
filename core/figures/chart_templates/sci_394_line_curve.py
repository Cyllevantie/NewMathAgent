import os
import sys
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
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
    """Return theme colors: exact reference colors by default, dynamic palette on env override."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
        col_a = pal[0]
        col_b = pal[1] if len(pal) > 1 else "#BE515E"
        col_hl1 = pal[2] if len(pal) > 2 else "#E5B418"
        col_hl2 = pal[3] if len(pal) > 3 else "#7FB948"
        col_cap = pal[4] if len(pal) > 4 else "#D93025"
        # Lighter muted fills for density tracks (blend with white)
        col_a_fill = _blend_white(col_a, 0.20)
        col_b_fill = _blend_white(col_b, 0.20)
        col_line_a = _darken(col_a, 0.55)
        col_line_b = _darken(col_b, 0.55)
    elif cmap_env:
        cm = plt.get_cmap(cmap_env)
        col_a = matplotlib.colors.to_hex(cm(0.22))
        col_b = matplotlib.colors.to_hex(cm(0.78))
        col_hl1 = matplotlib.colors.to_hex(cm(0.55))
        col_hl2 = matplotlib.colors.to_hex(cm(0.92))
        col_cap = "#E03A2E"
        col_a_fill = _blend_white(col_a, 0.20)
        col_b_fill = _blend_white(col_b, 0.20)
        col_line_a = _darken(col_a, 0.55)
        col_line_b = _darken(col_b, 0.55)
    else:
        col_a = "#296AA8"
        col_a_fill = "#5B8DC0"
        col_b = "#AC1F31"
        col_b_fill = "#BD5864"
        col_hl1 = "#F2B705"
        col_hl2 = "#8DC250"
        col_cap = "#D93025"
        col_line_a = "#3B4A59"
        col_line_b = "#53393D"

    return {
        "a": col_a,
        "a_fill": col_a_fill,
        "b": col_b,
        "b_fill": col_b_fill,
        "hl1": col_hl1,
        "hl2": col_hl2,
        "cap": col_cap,
        "line_a": col_line_a,
        "line_b": col_line_b,
    }


def _blend_white(hex_col, frac=0.2):
    r, g, b = matplotlib.colors.to_rgb(hex_col)
    r = r + (1.0 - r) * frac
    g = g + (1.0 - g) * frac
    b = b + (1.0 - b) * frac
    return (r, g, b)


def _darken(hex_col, factor=0.55):
    r, g, b = matplotlib.colors.to_rgb(hex_col)
    return (r * factor, g * factor, b * factor)


def _make_peak_positions(rng):
    # Shared anchor ticks (coordinate in k)
    shared = np.array([
        61355, 61555, 61574, 61590, 61662, 61678, 61712, 61722, 61818, 61828,
        61862, 61890, 61905, 61918, 61990, 62004, 62080, 62170, 62192, 62210,
        62222, 62245, 62268, 62295, 62344, 62351, 62362, 62394, 62401, 62426,
        62472, 62516, 62534, 62580, 62594,
    ], dtype=float)
    specific_a = np.array([
        61322, 61450, 61515, 61612, 61760, 61844, 61942, 62035, 62120, 62238,
        62308, 62332, 62450, 62495, 62560,
    ], dtype=float) + rng.uniform(-2, 2, 15)
    specific_b = np.array([
        61324, 61422, 61522, 61630, 61755, 61846, 61882, 61934, 62052, 62155,
        62216, 62236, 62278, 62312, 62330, 62392, 62432, 62530, 62578,
    ], dtype=float) + rng.uniform(-2, 2, 19)
    return np.sort(np.concatenate([shared, specific_a])), np.sort(np.concatenate([shared, specific_b]))


def _gen_openness_signal(x, peaks, rng, group="a"):
    y = np.abs(rng.normal(0.015, 0.020, size=len(x)))
    y = np.clip(y, 0.0, 0.11)
    # Key prominent anchors
    major = {
        61355: (0.58 if group == "a" else 0.96, 2.2),
        61555: (1.06 if group == "a" else 1.05, 1.8),
        61590: (0.46 if group == "a" else 0.42, 2.0),
        61990: (0.72 if group == "a" else 0.88, 2.1),
        62222: (0.78 if group == "a" else 0.92, 2.0),
        62344: (1.07 if group == "a" else 1.08, 1.9),
        62351: (1.06 if group == "a" else 1.05, 1.9),
        62580: (0.94 if group == "a" else 0.90, 2.0),
    }
    for p in peaks:
        key = min(major.keys(), key=lambda k: abs(k - p))
        if abs(key - p) < 4.5:
            amp, w = major[key]
        else:
            amp = rng.uniform(0.10, 0.42)
            w = rng.uniform(1.3, 2.6)
        y += amp * np.exp(-0.5 * ((x - p) / w) ** 2)
    return y


def _gen_mod_signal(x, rng, group="a"):
    # Dense high-level signal with jagged top and crisp dips at key anchors
    base = rng.uniform(0.79, 0.97, size=len(x))
    # Slight smooth modulation
    base -= 0.04 * np.sin((x - 61320) / 140.0)
    # Sharp unmethylated valleys at major peaks
    valleys = [
        (61355, 0.35, 3.0),
        (61555, 0.72, 4.2),
        (61590, 0.25, 2.5),
        (61990, 0.38, 3.2),
        (62222, 0.42, 3.5),
        (62344, 0.65, 3.8),
        (62351, 0.58, 3.4),
        (62472, 0.28, 3.0),
        (62580, 0.48, 3.5),
    ]
    for pos, depth, w in valleys:
        if group == "b":
            depth *= 0.95
        base -= depth * np.exp(-0.5 * ((x - pos) / w) ** 2)
    base = np.clip(base, 0.08, 0.98)

    # Secondary dark thin baseline curve hovering ~0.12-0.25
    trend = 0.17 + 0.04 * np.sin((x - 61320) / 60.0) + rng.normal(0.0, 0.028, size=len(x))
    # Smooth slightly with moving average
    kernel = np.ones(7) / 7.0
    trend = np.convolve(trend, kernel, mode="same")
    trend -= 0.09 * np.exp(-0.5 * ((x - 61555) / 5.0) ** 2)
    trend -= 0.07 * np.exp(-0.5 * ((x - 62348) / 5.0) ** 2)
    trend = np.clip(trend, 0.04, 0.34)

    # A few crisp white unmapped gaps like the reference
    if group == "a":
        gaps = [61508, 61890, 62010, 62260, 62286, 62486]
    else:
        gaps = [61392, 61504, 61845, 62010, 62286]
    for g in gaps:
        mask = np.abs(x - g) < 1.3
        base[mask] = np.nan
        trend[mask] = np.nan

    return base, trend


def _gen_arcs(rng, group="a"):
    """Generate list of (x1, x2, depth, lw) tuples for chromatin interaction arcs."""
    arcs = []
    anchor_tss = 61555.0
    anchor_mid = 62210.0
    anchor_h1 = 62345.0
    anchor_h2 = 62352.0

    # 1) Far-left arcs leaving the left viewport edge from TSS anchor
    left_targets = np.array([61060, 61130, 61195, 61240, 61280]) if group == "a" else np.array(
        [61020, 61090, 61150, 61200, 61240, 61275, 61305]
    )
    for t in left_targets:
        span = anchor_tss - t
        depth = np.clip(0.18 + 0.00072 * span + rng.uniform(-0.02, 0.03), 0.16, 0.56)
        arcs.append((t, anchor_tss, depth, rng.uniform(0.85, 1.30)))

    # 2) Huge sweeping main ribbon from TSS (61,555k) across middle to 61,800k-62,360k
    if group == "a":
        targets_a = np.concatenate([
            rng.uniform(61780, 62010, 26),
            rng.uniform(62110, 62265, 28),
            rng.uniform(62295, 62362, 26),
        ])
    else:
        targets_a = np.concatenate([
            rng.uniform(61760, 62020, 26),
            rng.uniform(62090, 62260, 22),
            rng.uniform(62300, 62365, 20),
        ])
    for t in targets_a:
        span = t - anchor_tss
        depth = np.clip(0.20 + 0.00092 * span + rng.uniform(-0.025, 0.035), 0.22, 0.94)
        arcs.append((anchor_tss + rng.uniform(-2.0, 2.0), t, depth, rng.uniform(0.68, 1.18)))

    # A couple very deep standout arcs from TSS to H1/H2
    for d in [0.95, 0.99] if group == "a" else [0.93, 0.98]:
        arcs.append((anchor_tss, anchor_h1 + rng.uniform(0, 7), d, 1.15))

    # 3) Secondary hub arcs from 62,180k-62,240k rightward to 62,340k-62,560k
    n_sec = 26 if group == "a" else 22
    for _ in range(n_sec):
        s = anchor_mid + rng.uniform(-28, 25)
        t = rng.uniform(62310, 62555)
        span = t - s
        depth = np.clip(0.14 + 0.00105 * span + rng.uniform(-0.025, 0.03), 0.16, 0.48)
        arcs.append((s, t, depth, rng.uniform(0.65, 1.05)))

    # 4) Rightmost hub arcs radiating from H1/H2 (62,345k-62,355k) to 62,400k-62,585k
    n_right = 28 if group == "a" else 22
    for _ in range(n_right):
        s = rng.choice([anchor_h1, anchor_h2]) + rng.uniform(-4, 4)
        t = rng.uniform(62395, 62585)
        span = t - s
        depth = np.clip(0.13 + 0.00125 * span + rng.uniform(-0.02, 0.03), 0.16, 0.42)
        arcs.append((s, t, depth, rng.uniform(0.65, 1.05)))

    # 5) Local bridge arcs between 62,220k and 62,348k
    for _ in range(12 if group == "a" else 10):
        s = rng.uniform(62175, 62265)
        t = rng.uniform(62315, 62356)
        span = t - s
        depth = np.clip(0.15 + 0.0012 * span + rng.uniform(-0.02, 0.02), 0.17, 0.36)
        arcs.append((s, t, depth, rng.uniform(0.65, 1.00)))

    return arcs


def _draw_arcs(ax, arcs, color, x_min, x_max):
    t = np.linspace(0.0, 1.0, 64)
    for x1, x2, depth, lw in arcs:
        xs = x1 + (x2 - x1) * t
        # Smooth downward parabolic arch anchored at y=1.0
        ys = 1.0 - depth * 4.0 * t * (1.0 - t)
        ax.plot(xs, ys, color=color, linewidth=lw, alpha=0.88, solid_capstyle="round")
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(0.0, 1.02)
    ax.axis("off")


def _gen_rna(x, rng, group="a"):
    plus = np.zeros_like(x)
    minus = np.zeros_like(x)

    # Module A (61,555k - 62,280k) on '+' strand
    m_a = (x >= 61555) & (x <= 62280)
    xa = x[m_a]
    prog = (xa - 61555) / (62280 - 61555)
    scale = 1.65 if group == "a" else 2.25
    # Characteristic step-up at 61,740k then gentle exponential taper
    env = np.where(xa < 61740, 0.46 * np.exp(-1.7 * prog), 0.68 * np.exp(-1.9 * (prog - 0.25)))
    env = np.clip(env, 0.08, 1.0)
    noise = np.abs(rng.normal(0.62, 0.30, size=len(xa)))
    val = scale * env * noise
    # Tall crisp terminal exon spike near 62,275k
    val += scale * 0.50 * np.exp(-0.5 * ((xa - 62275) / 2.2) ** 2)
    # Small exon-level peaks
    for ep in [61565, 61600, 61745, 61780, 61815, 61860, 61995, 62210]:
        val += scale * rng.uniform(0.14, 0.30) * np.exp(-0.5 * ((xa - ep) / 2.8) ** 2)
    plus[m_a] = val

    # Tiny isolated patch near Module B (62,295k - 62,312k)
    m_b = (x >= 62296) & (x <= 62312)
    if group == "b":
        plus[m_b] = rng.uniform(0.06, 0.22, size=m_b.sum())
    else:
        plus[m_b] = rng.uniform(0.01, 0.08, size=m_b.sum())

    # Minimal background noise elsewhere (keep flat near zero)
    plus += np.where(np.abs(rng.normal(0.0, 1.0, size=len(x))) > 2.2, 0.04, 0.0)

    # Module C (62,345k - 62,356k) sharp spike on '-' strand
    m_c_peak = (0.72 if group == "a" else 0.78) * np.exp(-0.5 * ((x - 62348) / 2.2) ** 2)
    minus += m_c_peak
    # Module D (62,370k - 62,598k) low jagged signal on '-' strand
    m_d = (x >= 62370) & (x <= 62598)
    xd = x[m_d]
    minus_d = (0.14 if group == "a" else 0.14) * np.abs(rng.normal(0.50, 0.42, size=len(xd)))
    for ep in [62395, 62440, 62480, 62520, 62555]:
        minus_d += (0.20 if group == "a" else 0.12) * np.exp(-0.5 * ((xd - ep) / 3.5) ** 2)
    minus[m_d] += minus_d
    minus += np.where(np.abs(rng.normal(0.0, 1.0, size=len(x))) > 2.3, 0.03, 0.0)

    return plus, minus


def _draw_feature_track(ax, x_min, x_max):
    """Draw 4 desensitized structural module diagrams (sub-regions A, B, C, D) with direction arrows."""
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Module A: forward strand (61,555k - 62,276k)
    y_a = 0.68
    ax.plot([61555, 62276], [y_a, y_a], color="#111111", lw=0.85, zorder=2)
    exons_a = [
        61556, 61598, 61736, 61755, 61808, 61845, 61898, 61922, 61982, 62000,
        62042, 62072, 62095, 62122, 62140, 62154, 62168, 62184, 62196, 62208,
        62224, 62238, 62252, 62264, 62273,
    ]
    for ex in exons_a:
        w = 4.8 if ex in (61556, 61982, 62140, 62208, 62264, 62273) else 2.8
        ax.add_patch(mpatches.Rectangle((ex - w / 2, y_a - 0.13), w, 0.26, facecolor="#000000", edgecolor="none", zorder=3))
    for xa in np.arange(61568, 62270, 15.0):
        ax.plot(xa, y_a, marker=">", color="#000000", markersize=3.1, markeredgewidth=0, zorder=4)
    ax.text(61542, y_a - 0.01, "子区 A", ha="right", va="center", fontsize=8.8, fontstyle="italic", color="#111111")

    # Module B: compact unit (62,294k - 62,316k)
    y_b = 0.25
    ax.plot([62294, 62316], [y_b, y_b], color="#111111", lw=0.85, zorder=2)
    for ex, w in [(62296, 5.2), (62304, 3.6), (62313, 3.6)]:
        ax.add_patch(mpatches.Rectangle((ex - w / 2, y_b - 0.12), w, 0.24, facecolor="#000000", edgecolor="none", zorder=3))
    ax.text(62290, y_b, "子区 B", ha="right", va="center", fontsize=8.2, fontstyle="italic", color="#111111")

    # Module C: compact unit near highlights (62,347k - 62,358k)
    y_c = 0.20
    ax.add_patch(mpatches.Rectangle((62346, y_c - 0.12), 4.6, 0.24, facecolor="#000000", edgecolor="none", zorder=3))
    ax.plot([62352, 62358], [y_c, y_c], color="#111111", lw=0.8, zorder=2)
    ax.plot(62354, y_c, marker="<", color="#000000", markersize=3.1, markeredgewidth=0, zorder=4)
    ax.text(62362, y_c, "子区 C", ha="left", va="center", fontsize=8.2, fontstyle="italic", color="#111111")

    # Module D: reverse strand (62,374k - 62,598k)
    y_d = 0.68
    ax.plot([62374, 62598], [y_d, y_d], color="#111111", lw=0.85, zorder=2)
    exons_d = [
        62378, 62404, 62418, 62432, 62448, 62458, 62470, 62486, 62498, 62512,
        62526, 62540, 62554, 62568, 62584,
    ]
    for ex in exons_d:
        w = 5.6 if ex in (62448, 62486, 62512, 62554) else 3.0
        ax.add_patch(mpatches.Rectangle((ex - w / 2, y_d - 0.13), w, 0.26, facecolor="#000000", edgecolor="none", zorder=3))
    for xa in np.arange(62386, 62596, 15.0):
        ax.plot(xa, y_d, marker="<", color="#000000", markersize=3.1, markeredgewidth=0, zorder=4)
    ax.text(62488, y_d - 0.34, "子区 D", ha="center", va="top", fontsize=8.8, fontstyle="italic", color="#111111")


def _style_mini_yaxis(ax, y_top, labels, x_min, x_max, tick_len=6.0):
    """Draw a minimal crisp left y-axis bracket matching Nature genome browser style."""
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(0.0, y_top)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_color("#222222")
    ax.spines["left"].set_linewidth(0.75)
    ax.set_xticks([])
    ax.set_yticks([0.0, y_top])
    ax.set_yticklabels(labels, fontsize=6.2, color="#111111")
    ax.tick_params(axis="y", length=3.0, width=0.72, pad=2.2, color="#222222")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(394)
    cols = _resolve_colors()

    x_min, x_max = 61320.0, 62600.0
    x_grid = np.linspace(x_min, x_max, 1100)

    peaks_a, peaks_b = _make_peak_positions(rng)
    atac_a = _gen_openness_signal(x_grid, peaks_a, rng, "a")
    atac_b = _gen_openness_signal(x_grid, peaks_b, rng, "b")
    mod_a, mod_line_a = _gen_mod_signal(x_grid, rng, "a")
    mod_b, mod_line_b = _gen_mod_signal(x_grid, rng, "b")
    arcs_a = _gen_arcs(rng, "a")
    arcs_b = _gen_arcs(rng, "b")
    rna_a_pos, rna_a_neg = _gen_rna(x_grid, rng, "a")
    rna_b_pos, rna_b_neg = _gen_rna(x_grid, rng, "b")

    # Match reference aspect ratio 1676/785 = 2.135
    fig = plt.figure(figsize=(10.5, 4.92), facecolor="#FFFFFF")

    # Panel letter 'f'
    fig.text(0.043, 0.908, "f", fontsize=14.2, fontweight="bold", ha="left", va="center", color="#000000")

    # Shared horizontal span of tracks
    lx = 0.175
    rx = 0.930
    w = rx - lx

    # Helper to convert data x coordinate to figure x coordinate
    def x_to_fig(xd):
        return lx + (xd - x_min) / (x_max - x_min) * w

    # Vertical coordinate axis ticks at top (no axis line, crisp Nature layout)
    fig.text(lx - 0.002, 0.882, "区段 3", ha="right", va="center", fontsize=9.0, color="#111111")
    for tk in [61400, 61700, 62000, 62300, 62600]:
        fig.text(x_to_fig(tk), 0.882, f"{tk:,}k", ha="center", va="center", fontsize=9.0, color="#111111")

    # Feature structure track (top)
    ax_feat = fig.add_axes([lx, 0.794, w, 0.068], facecolor="none")
    _draw_feature_track(ax_feat, x_min, x_max)

    def _add_track_block(top_y, color_main, color_fill, color_line, peaks, atac, mod, mod_line, arcs, rna_pos, rna_neg, is_bottom=False):
        label_x = lx - 0.055

        # 1) Candidate regions (cCREs -> 候选区)
        h_ccre = 0.021
        y_ccre = top_y - h_ccre
        ax_c = fig.add_axes([lx, y_ccre, w, h_ccre], facecolor="none")
        ax_c.vlines(peaks, 0.06, 0.94, color=color_main, linewidth=0.88, alpha=0.95)
        ax_c.set_xlim(x_min, x_max)
        ax_c.set_ylim(0.0, 1.0)
        ax_c.axis("off")
        fig.text(label_x, y_ccre + h_ccre / 2, "候选区", ha="right", va="center", fontsize=8.4, color="#111111")

        # 2) Openness signal (ATAC -> 开放度)
        h_atac = 0.036
        y_atac = y_ccre - 0.008 - h_atac
        ax_a = fig.add_axes([lx, y_atac, w, h_atac], facecolor="none")
        ax_a.fill_between(x_grid, 0.0, np.clip(atac, 0.0, 1.0), color=color_main, linewidth=0.0, alpha=0.96)
        ax_a.plot(x_grid, np.zeros_like(x_grid), color=color_main, linewidth=0.65)
        # Tiny vertical red clip caps ONLY on peaks exceeding 1.0 (no horizontal connector line!)
        clipped = atac > 1.005
        if np.any(clipped):
            ax_a.vlines(x_grid[clipped], 0.91, 1.0, color=cols["cap"], linewidth=1.35, zorder=5)
        _style_mini_yaxis(ax_a, 1.0, ["0", "1.0"], x_min, x_max)
        fig.text(label_x, y_atac + h_atac / 2, "开放度", ha="right", va="center", fontsize=8.4, color="#111111")

        # 3) Modification level (mCG -> 修饰度)
        h_mod = 0.035
        y_mod = y_atac - 0.024 - h_mod
        ax_m = fig.add_axes([lx, y_mod, w, h_mod], facecolor="none")
        ax_m.fill_between(x_grid, 0.0, mod, color=color_fill, linewidth=0.0, alpha=0.96)
        ax_m.plot(x_grid, mod_line, color=color_line, linewidth=0.45, alpha=0.92)
        _style_mini_yaxis(ax_m, 1.0, ["0", "1.0"], x_min, x_max)
        fig.text(label_x, y_mod + h_mod / 2, "修饰度", ha="right", va="center", fontsize=8.4, color="#111111")

        # 4) Long-range interaction arcs (Chromatin interactions -> 远端耦合弧)
        h_arc = 0.083
        y_arc = y_mod - 0.004 - h_arc
        ax_arc = fig.add_axes([lx, y_arc, w, h_arc], facecolor="none")
        _draw_arcs(ax_arc, arcs, color_main, x_min, x_max)
        fig.text(label_x, y_arc + h_arc / 2, "远端\n耦合弧", ha="right", va="center", fontsize=8.4, linespacing=1.12, color="#111111")

        # 5) Response spectrum (RNA -> 响应谱, + and - tracks)
        if not is_bottom:
            h_rp = 0.021
            h_rn = 0.021
            gap_top = 0.033
            gap_pm = 0.016
            y_rp = y_arc - gap_top - h_rp
            y_rn = y_rp - gap_pm - h_rn
            ylim_rna = 2.0
            lbls = ["0", ""]
        else:
            h_rp = 0.031
            h_rn = 0.029
            gap_top = 0.026
            gap_pm = 0.015
            y_rp = y_arc - gap_top - h_rp
            y_rn = y_rp - gap_pm - h_rn
            ylim_rna = 2.0
            lbls = ["0", "2.0"]

        ax_rp = fig.add_axes([lx, y_rp, w, h_rp], facecolor="none")
        ax_rp.fill_between(x_grid, 0.0, np.clip(rna_pos, 0.0, ylim_rna), color=color_main, linewidth=0.0, alpha=0.96)
        _style_mini_yaxis(ax_rp, ylim_rna, lbls, x_min, x_max)

        ax_rn = fig.add_axes([lx, y_rn, w, h_rn], facecolor="none")
        ax_rn.fill_between(x_grid, 0.0, np.clip(rna_neg, 0.0, ylim_rna), color=color_main, linewidth=0.0, alpha=0.96)
        _style_mini_yaxis(ax_rn, ylim_rna, lbls, x_min, x_max)

        # Strand labels '+' and '-' and track label
        strand_x = lx - 0.041
        fig.text(strand_x, y_rp + h_rp / 2, "+", ha="center", va="center", fontsize=8.8, color="#111111")
        fig.text(strand_x, y_rn + h_rn / 2, "−", ha="center", va="center", fontsize=8.8, color="#111111")
        fig.text(label_x, (y_rn + y_rp + h_rp) / 2, "响应谱", ha="right", va="center", fontsize=8.4, color="#111111")

        return y_atac + h_atac, y_rn, y_arc

    # Group 1 (State A)
    top_atac_a, bot_a, y_arc_a = _add_track_block(
        top_y=0.794,
        color_main=cols["a"],
        color_fill=cols["a_fill"],
        color_line=cols["line_a"],
        peaks=peaks_a,
        atac=atac_a,
        mod=mod_a,
        mod_line=mod_line_a,
        arcs=arcs_a,
        rna_pos=rna_a_pos,
        rna_neg=rna_a_neg,
        is_bottom=False,
    )

    # Highlight anchor labels in the spacious gap between Group 1 arcs and Group 1 RNA+
    fig.text(x_to_fig(62333), y_arc_a - 0.008, "锚点 1", ha="right", va="center", fontsize=9.0, color=cols["hl1"])
    fig.text(x_to_fig(62362), y_arc_a - 0.025, "锚点 2", ha="left", va="center", fontsize=9.0, color=cols["hl2"])

    # Group 2 (State B)
    _, bot_b, _ = _add_track_block(
        top_y=bot_a - 0.024,
        color_main=cols["b"],
        color_fill=cols["b_fill"],
        color_line=cols["line_b"],
        peaks=peaks_b,
        atac=atac_b,
        mod=mod_b,
        mod_line=mod_line_b,
        arcs=arcs_b,
        rna_pos=rna_b_pos,
        rna_neg=rna_b_neg,
        is_bottom=True,
    )

    # Translucent vertical highlight bands spanning exactly from Group 1 ATAC top to Group 2 RNA- bottom
    for xd, hcol in [(62344.5, cols["hl1"]), (62351.8, cols["hl2"])]:
        bx = x_to_fig(xd)
        bw = 0.0028
        fig.patches.append(
            mpatches.Rectangle(
                (bx - bw / 2, bot_b),
                bw,
                top_atac_a - bot_b,
                transform=fig.transFigure,
                facecolor=hcol,
                edgecolor="none",
                alpha=0.28,
                zorder=1,
            )
        )

    # Bottom centered legend (under the track panel area)
    leg_ax = fig.add_axes([lx, max(0.032, bot_b - 0.088), w, 0.048], facecolor="none")
    leg_ax.axis("off")
    handles = [
        mpatches.Patch(facecolor=cols["a"], edgecolor="none", label="状态 A"),
        mpatches.Patch(facecolor=cols["b"], edgecolor="none", label="状态 B"),
    ]
    leg_ax.legend(
        handles=handles,
        loc="center",
        ncol=2,
        frameon=False,
        fontsize=9.6,
        handlelength=1.15,
        handleheight=1.15,
        handletextpad=0.55,
        columnspacing=1.6,
    )

    # Invisible full-canvas margin anchors so bbox_inches="tight" preserves the exact 1:1 framing and aspect ratio
    fig.patches.append(
        mpatches.Rectangle((0.0, 0.0), 1.0, 1.0, transform=fig.transFigure, facecolor="none", edgecolor="none")
    )
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
