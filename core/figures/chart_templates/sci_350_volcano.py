"""1:1 replication of d00350: multi-pathway highlighted volcano plot (Nat Cell Biol style).

All domain-specific terms are localized into Chinese and generalized into generic
system / metric / operating-condition / module terminology.
"""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib.offsetbox import AnchoredOffsetbox, HPacker, TextArea
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _darken(hex_color, factor=0.68):
    rgb = np.array(mcolors.to_rgb(hex_color))
    return mcolors.to_hex(np.clip(rgb * factor, 0.0, 1.0))


def _lighten(hex_color, factor=0.72):
    rgb = np.array(mcolors.to_rgb(hex_color))
    return mcolors.to_hex(np.clip(rgb + (1.0 - rgb) * factor, 0.0, 1.0))


def _build_colors():
    """Return original swatches by default, or active palette/cmap when env hooks are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or custom_env or cmap_env)

    if not recolor:
        return {
            "recolor": False,
            "bg_vlight": "#E3E4E4",
            "bg_light": "#CDC9CD",
            "bg_mid": "#B5B2B6",
            "bg_mdark": "#919093",
            "bg_dark": "#6D6B70",
            "overlap": "#3E4A4D",
            "legend_box": "#3B494C",
            "legend_text": "#FFFFFF",
            "xlabel_hi": "#D42A2F",
            "cats": {
                "R": {"dot": "#EA797D", "txt": "#CC292F", "pill": "#FDDAD2", "name": "响应调控"},
                "Q": {"dot": "#7AB8F5", "txt": "#6EA8EC", "pill": "#B5D6FA", "name": "稳态质控"},
                "T": {"dot": "#96E190", "txt": "#25B025", "pill": "#D2F2E0", "name": "转运通道"},
                "E": {"dot": "#C77CD8", "txt": "#9130A2", "pill": "#DFC2F2", "name": "能量模块"},
            },
        }

    # Recolor mode: respond strongly to NMA_FIG_PALETTE / CUSTOM_COLORS / CMAP
    pal = get_palette("auto")
    if len(pal) < 6:
        pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        c_vlight = mcolors.to_hex(cm(0.88))
        c_light = mcolors.to_hex(cm(0.72))
        c_mid = mcolors.to_hex(cm(0.56))
        c_mdark = mcolors.to_hex(cm(0.40))
        c_dark = mcolors.to_hex(cm(0.24))
        c_overlap = mcolors.to_hex(cm(0.10))
        c_box = mcolors.to_hex(cm(0.14))
    else:
        c_vlight = _lighten(pal[1], 0.78)
        c_light = _lighten(pal[3], 0.60)
        c_mid = _lighten(pal[2], 0.42)
        c_mdark = _lighten(pal[4], 0.22)
        c_dark = _darken(pal[3], 0.78)
        c_overlap = _darken(pal[3], 0.52)
        c_box = _darken(pal[3], 0.58)

    return {
        "recolor": True,
        "bg_vlight": c_vlight,
        "bg_light": c_light,
        "bg_mid": c_mid,
        "bg_mdark": c_mdark,
        "bg_dark": c_dark,
        "overlap": c_overlap,
        "legend_box": c_box,
        "legend_text": "#FFFFFF",
        "xlabel_hi": pal[0],
        "cats": {
            "R": {"dot": pal[0], "txt": _darken(pal[0], 0.78), "pill": _lighten(pal[0], 0.72), "name": "响应调控"},
            "Q": {"dot": pal[1], "txt": _darken(pal[1], 0.72), "pill": _lighten(pal[1], 0.68), "name": "稳态质控"},
            "T": {"dot": pal[2], "txt": _darken(pal[2], 0.72), "pill": _lighten(pal[2], 0.70), "name": "转运通道"},
            "E": {"dot": pal[3], "txt": _darken(pal[3], 0.72), "pill": _lighten(pal[3], 0.72), "name": "能量模块"},
        },
    }


def _generate_volcano_data(rng):
    """Synthesize realistic volcano scatter layers matching the exact density silhouette."""
    # 1) Dense central stalk & lower-cloud base (lightest gray)
    x_stalk = np.concatenate([
        rng.normal(0.0, 0.36, 1300),
        rng.normal(0.0, 0.78, 700),
        rng.normal(0.0, 1.35, 360),
    ])
    y_stalk = np.concatenate([
        rng.beta(1.35, 2.7, 1300) * 5.2 - 0.08,
        rng.beta(1.25, 3.0, 700) * 4.2 - 0.06,
        rng.beta(1.15, 3.8, 360) * 3.1 - 0.04,
    ])
    mask_s = (np.abs(x_stalk) < 17.2) & (y_stalk > -0.15) & (y_stalk < 6.0)
    x_stalk, y_stalk = x_stalk[mask_s], y_stalk[mask_s]

    # Split central stalk into vlight (inner / low) and light (slightly wider)
    inner_mask = (np.abs(x_stalk) < 0.62) | (y_stalk < 0.95)
    x_vl = x_stalk[inner_mask]
    y_vl = y_stalk[inner_mask]

    # 2) Symmetric flared lower wings (light gray), with heavier right wing tail to x~16.5
    n_lw = 380
    u_l = rng.beta(1.0, 2.4, n_lw)
    x_lw = -(0.6 + u_l * 6.5 + rng.normal(0, 0.55, n_lw))
    y_lw = 0.08 + 1.55 * np.exp(-0.55 * np.abs(x_lw)) + np.abs(rng.normal(0, 0.38, n_lw)) * np.exp(-0.12 * np.abs(x_lw))
    y_lw = np.clip(y_lw, 0.02, 2.35)

    n_rw = 640
    u_r = rng.beta(1.05, 1.85, n_rw)
    x_rw = 0.6 + u_r * 16.0 + rng.normal(0, 0.65, n_rw)
    # Right wing stays horizontally broad around y ~ 0.4..1.3 even out to x ~ 15
    y_rw = 0.25 + 1.45 * np.exp(-0.36 * x_rw) + 0.48 * np.exp(-0.08 * (x_rw - 9.0) ** 2) + np.abs(rng.normal(0, 0.36, n_rw)) * (0.65 + 0.35 * np.exp(-0.15 * x_rw))
    # Add low scatter tail out to x=16
    x_tail = rng.uniform(4.5, 16.5, 130)
    y_tail = rng.normal(0.75, 0.24, 130) - 0.022 * (x_tail - 5.0)
    x_wings = np.concatenate([x_lw, x_rw, x_tail])
    y_wings = np.concatenate([y_lw, y_rw, np.clip(y_tail, 0.08, 1.45)])

    # Sparse extreme left outliers matching the reference
    x_l_out = np.array([-13.5, -11.9, -13.7, -13.0, -9.8, -8.2, -7.4, -6.7, -6.0, -5.2])
    y_l_out = np.array([3.72, 2.88, 0.54, 1.92, 0.56, 0.72, 1.22, 0.58, 1.48, 1.15])
    # Sparse high right outliers matching the reference
    x_r_out = np.array([14.3, 12.1, 13.8, 15.8, 11.4, 10.6, 8.9])
    y_r_out = np.array([3.66, 2.75, 3.05, 1.88, 1.62, 1.38, 1.54])

    x_lt = np.concatenate([x_stalk[~inner_mask], x_wings, x_l_out, x_r_out])
    y_lt = np.concatenate([y_stalk[~inner_mask], y_wings, y_l_out, y_r_out])

    # 3) Medium gray points (mid-significance shoulders around |x| in [0.6, 4.2], y in [1.3, 4.6])
    x_mid_l = -rng.lognormal(mean=-0.05, sigma=0.62, size=140)
    y_mid_l = 1.25 + rng.gamma(shape=1.6, scale=0.85, size=140)
    x_mid_r = rng.lognormal(mean=0.18, sigma=0.58, size=185)
    y_mid_r = 1.25 + rng.gamma(shape=1.7, scale=0.92, size=185)
    x_mid = np.concatenate([x_mid_l, x_mid_r])
    y_mid = np.concatenate([y_mid_l, y_mid_r])
    mm = (np.abs(x_mid) > 0.55) & (np.abs(x_mid) < 6.5) & (y_mid > 1.22) & (y_mid < 5.6)
    x_mid, y_mid = x_mid[mm], y_mid[mm]
    # Add two prominent left high-mid dots (near x=-2.2, y=5.78 and y=4.3)
    x_mid = np.concatenate([x_mid, np.array([-2.22, -2.35, -3.55, 3.85, 5.15])])
    y_mid = np.concatenate([y_mid, np.array([5.78, 4.30, 3.25, 4.02, 2.55])])

    # 4) Medium-dark gray points (scattered significant near center-right & left edge)
    x_md = np.concatenate([
        rng.normal(-1.05, 0.42, 48),
        rng.normal(1.25, 0.55, 78),
    ])
    y_md = np.concatenate([
        1.35 + rng.gamma(1.6, 0.72, 48),
        1.35 + rng.gamma(1.8, 0.78, 78),
    ])
    mmd = (np.abs(x_md) > 0.58) & (np.abs(x_md) < 4.5) & (y_md > 1.30) & (y_md < 5.4)
    x_md, y_md = x_md[mmd], y_md[mmd]

    # 5) Dark gray + Charcoal overlap points (双集交集) clustered mostly x in [0.62, 2.5], y in [1.3, 6.9]
    x_dk = np.concatenate([
        rng.normal(1.02, 0.35, 38),
        rng.normal(-0.98, 0.32, 16),
        np.array([13.2, 13.8, 14.0, 12.6, 11.4, 9.8, 3.2, 4.2, -1.78, -1.12]),
    ])
    y_dk = np.concatenate([
        1.35 + rng.gamma(2.0, 0.75, 38),
        1.40 + rng.gamma(1.6, 0.65, 16),
        np.array([2.62, 1.56, 2.13, 1.48, 2.28, 1.42, 1.66, 2.02, 1.92, 3.84]),
    ])
    mdk = (np.abs(x_dk) > 0.58) & (y_dk > 1.30) & (y_dk < 6.5)
    x_dk, y_dk = x_dk[mdk], y_dk[mdk]

    # Charcoal overlap subset (exact high-value points matching original silhouette)
    x_ov = np.array([
        0.92, 0.78, 1.38, 1.42, 1.48, 0.88, 1.15, 0.75, 1.25, 1.62,
        1.88, 2.12, 1.55, 1.05, 0.82, 0.68, 0.96, 1.32, 1.72, 1.95,
        0.72, 0.84, 1.18, 1.45, 0.90, 1.12, 1.52, 0.78, 0.95, 1.28,
        1.08, 1.36, 0.82, 1.64, 0.74, 1.16, 1.40, 0.88, 1.58, 0.92,
        2.38, 2.85, 3.65, 1.85, 2.25, 1.92, 13.02, 13.85, 13.80, 11.42,
        -0.78, -0.84, -0.92, -1.05, -0.72, -1.78,
    ])
    y_ov = np.array([
        6.86, 6.22, 5.78, 5.18, 4.92, 4.66, 4.48, 4.30, 4.18, 3.92,
        3.62, 3.35, 3.08, 2.95, 2.75, 2.58, 2.46, 2.38, 2.26, 2.18,
        2.06, 1.94, 1.82, 1.72, 1.64, 1.56, 1.48, 1.42, 1.36, 1.32,
        5.55, 4.72, 3.92, 3.12, 3.38, 2.72, 2.12, 1.82, 1.54, 1.46,
        1.64, 1.92, 2.12, 1.40, 1.48, 2.96, 2.62, 2.14, 1.56, 2.32,
        2.78, 2.56, 2.34, 2.12, 1.76, 1.92,
    ])

    return {
        "vlight": (x_vl, y_vl),
        "light": (x_lt, y_lt),
        "mid": (x_mid, y_mid),
        "mdark": (x_md, y_md),
        "dark": (x_dk, y_dk),
        "overlap": (x_ov, y_ov),
    }


def _annotated_features():
    """Return list of (x_dot, y_dot, x_txt, y_txt, ha, cat, code)."""
    return [
        # Left side (3)
        (-0.80, 2.66, -2.60, 2.86, "right", "R", "R01"),
        (-2.10, 2.49, -3.65, 2.42, "right", "R", "R02"),
        (-0.78, 1.68, -2.95, 1.50, "right", "E", "E01"),
        # Top-center cluster (4)
        (0.95, 4.60, 1.55, 6.26, "left", "Q", "Q01"),
        (1.18, 4.46, 2.80, 5.88, "left", "T", "T01"),
        (1.45, 3.63, 3.55, 5.50, "left", "T", "T02"),
        (2.55, 4.04, 3.95, 5.10, "left", "R", "R03"),
        # Upper-right diagonal fan (12) — monotonic y-slots, outer column
        (2.10, 3.80, 10.20, 6.02, "left", "Q", "Q02"),
        (1.90, 3.74, 10.65, 5.66, "left", "Q", "Q03"),
        (1.72, 3.65, 10.90, 5.30, "left", "Q", "Q04"),
        (2.65, 3.45, 10.85, 4.94, "left", "E", "E02"),
        (1.10, 2.86, 10.60, 4.58, "left", "R", "R04"),
        (1.72, 2.86, 10.35, 4.22, "left", "Q", "Q05"),
        (1.42, 2.66, 9.95, 3.86, "left", "R", "R05"),
        (0.92, 2.52, 9.50, 3.50, "left", "R", "R06"),
        (1.22, 2.38, 9.15, 3.14, "left", "Q", "Q06"),
        (1.48, 2.36, 9.20, 2.78, "left", "E", "E03"),
        (2.05, 2.24, 9.55, 2.42, "left", "T", "T03"),
        (1.82, 2.12, 11.75, 2.24, "left", "T", "T06"),
        # Mid-right cluster (7) — non-crossing horizontal clearance above y=1.30
        (1.55, 2.15, 5.20, 2.48, "left", "T", "T04"),
        (1.20, 2.08, 7.80, 2.04, "left", "T", "T05"),
        (0.95, 2.02, 4.40, 1.88, "left", "R", "R07"),
        (1.05, 1.93, 4.65, 1.48, "left", "T", "T07"),
        (1.12, 1.88, 9.55, 1.82, "left", "R", "R08"),
        (1.38, 1.82, 7.25, 1.66, "left", "R", "R09"),
        (1.62, 1.70, 9.55, 1.42, "left", "Q", "Q07"),
        # Lower fan below threshold (9) — stacked cleanly below R13 leader line
        (1.28, 1.66, 3.95, 0.94, "left", "R", "R10"),
        (2.92, 1.39, 5.85, 0.68, "left", "R", "R11"),
        (2.25, 1.35, 7.25, 0.40, "left", "R", "R12"),
        (2.65, 1.32, 12.95, 0.16, "left", "R", "R13"),
        (1.42, 1.35, 8.20, 0.16, "left", "E", "E04"),
        (1.18, 1.38, 7.05, -0.18, "left", "Q", "Q08"),
        (0.95, 1.42, 2.85, 0.24, "left", "E", "E05"),
        (0.85, 1.40, 2.15, -0.05, "left", "T", "T08"),
        (0.76, 1.35, 1.35, -0.31, "left", "R", "R14"),
    ]


def _draw_legend_box(ax, colors):
    """Draw the dark charcoal multi-pathway legend card inside the upper-left quadrant."""
    bx0, by0, bw, bh = -17.15, 5.00, 14.35, 2.74
    card = mpatches.Rectangle(
        (bx0, by0), bw, bh,
        facecolor=colors["legend_box"],
        edgecolor="none",
        zorder=10,
    )
    ax.add_patch(card)

    cx = bx0 + bw / 2.0
    ax.text(
        cx, by0 + 2.40, "双集交集",
        color=colors["legend_text"],
        fontsize=10.6,
        fontweight="bold",
        ha="center", va="center",
        zorder=11,
    )

    rows = [
        ("R", 11.9, by0 + 1.72),
        ("Q", 8.6, by0 + 1.24),
        ("T", 11.2, by0 + 0.76),
        ("E", 11.6, by0 + 0.28),
    ]
    pill_h = 0.36
    for key, pw, py in rows:
        info = colors["cats"][key]
        rect = mpatches.Rectangle(
            (cx - pw / 2.0, py - pill_h / 2.0), pw, pill_h,
            facecolor=info["pill"],
            edgecolor="none",
            zorder=11,
        )
        ax.add_patch(rect)
        ax.text(
            cx, py, info["name"],
            color="#111111",
            fontsize=9.6,
            fontweight="normal",
            ha="center", va="center",
            zorder=12,
        )


def _draw_mixed_xlabel(ax, colors):
    """Render centered mixed-color x-axis label matching log₂ (工况A/基准)."""
    base_kw = {"fontsize": 11.5, "fontweight": "normal"}
    t1 = TextArea(r"$\log_2$ (", textprops={**base_kw, "color": "#111111"})
    t2 = TextArea("工况A", textprops={**base_kw, "color": colors["xlabel_hi"]})
    t3 = TextArea("/基准)", textprops={**base_kw, "color": "#111111"})
    packed = HPacker(children=[t1, t2, t3], align="baseline", pad=0, sep=0.5)
    box = AnchoredOffsetbox(
        loc="upper center",
        child=packed,
        pad=0.0,
        frameon=False,
        bbox_to_anchor=(0.5, -0.095),
        bbox_transform=ax.transAxes,
        borderpad=0.0,
    )
    ax.add_artist(box)


def build_figure():
    rng = np.random.default_rng(202505)
    colors = _build_colors()
    layers = _generate_volcano_data(rng)
    features = _annotated_features()

    # Reference dimensions: 908 x 939 (ar = 0.967)
    fig = plt.figure(figsize=(6.80, 7.03), facecolor="#FFFFFF")
    ax = fig.add_axes([0.145, 0.120, 0.815, 0.795])
    ax.set_facecolor("#FFFFFF")

    # Background volcano scatter layers (bottom to top)
    ax.scatter(*layers["vlight"], s=14, c=colors["bg_vlight"], edgecolors="none", alpha=0.92, zorder=1, rasterized=False)
    ax.scatter(*layers["light"], s=15, c=colors["bg_light"], edgecolors="none", alpha=0.92, zorder=2, rasterized=False)
    ax.scatter(*layers["mid"], s=16, c=colors["bg_mid"], edgecolors="none", alpha=0.94, zorder=3, rasterized=False)
    ax.scatter(*layers["mdark"], s=17, c=colors["bg_mdark"], edgecolors="none", alpha=0.94, zorder=4, rasterized=False)
    ax.scatter(*layers["dark"], s=18, c=colors["bg_dark"], edgecolors="none", alpha=0.94, zorder=5, rasterized=False)
    ax.scatter(*layers["overlap"], s=20, c=colors["overlap"], edgecolors="none", alpha=0.96, zorder=6, rasterized=False)

    # Dashed significance and fold-change thresholds
    dash_kw = {"color": "#111111", "linewidth": 1.15, "linestyle": (0, (4.2, 3.0)), "zorder": 7}
    ax.axvline(-0.6, **dash_kw)
    ax.axvline(0.6, **dash_kw)
    ax.axhline(1.30, **dash_kw)

    # Highlighted pathway points & dashed leader-line annotations
    # Draw leader lines with ax.plot (separate from ax.text) so text extents stay exact
    # (ax.annotate with arrowprops inflates its window extent over the entire arrow span).
    pt_per_dx = (6.80 * 0.815 * 72.0) / 36.0
    pt_per_dy = (7.03 * 0.795 * 72.0) / 8.5
    for x_d, y_d, x_t, y_t, ha, cat, code in features:
        info = colors["cats"][cat]
        ax.scatter(
            [x_d], [y_d],
            s=28,
            c=info["dot"],
            edgecolors="#222222",
            linewidths=0.55,
            zorder=9,
        )
        dx_pt = (x_t - x_d) * pt_per_dx
        dy_pt = (y_t - y_d) * pt_per_dy
        dist_pt = float(np.hypot(dx_pt, dy_pt))
        if dist_pt > 8.0:
            ux, uy = dx_pt / dist_pt, dy_pt / dist_pt
            sx = x_d + (ux * 3.8) / pt_per_dx
            sy = y_d + (uy * 3.8) / pt_per_dy
            ex = x_t - (ux * 3.0) / pt_per_dx
            ey = y_t - (uy * 3.0) / pt_per_dy
            ax.plot(
                [sx, ex], [sy, ey],
                color="#1A1A1A",
                linewidth=0.70,
                linestyle=(0, (3.2, 2.2)),
                solid_capstyle="butt",
                zorder=8,
            )
        ax.text(
            x_t, y_t, code,
            ha=ha,
            va="center",
            fontsize=8.8,
            fontweight="normal",
            color=info["txt"],
            zorder=10,
        )

    # Legend card
    _draw_legend_box(ax, colors)

    # Limits, ticks, spines
    ax.set_xlim(-18.0, 18.0)
    ax.set_ylim(-0.5, 8.0)
    ax.set_xticks([-15, -10, -5, 0, 5, 10, 15])
    ax.set_yticks([0, 1, 2, 3, 4, 5, 6, 7, 8])
    ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=1.0, labelsize=10.2, colors="#111111", pad=4.5)
    for spine in ax.spines.values():
        spine.set_linewidth(1.0)
        spine.set_color("#111111")

    # Axis labels, title, and panel tag
    ax.set_ylabel(r"显著性 ($-\log_{10}(P$ 值))", fontsize=11.5, color="#111111", labelpad=8)
    _draw_mixed_xlabel(ax, colors)
    ax.set_title(r"C14$^+$ 特征指标分析", fontsize=11.6, fontweight="normal", color="#111111", pad=11)
    fig.text(0.036, 0.942, "g", fontsize=16.5, fontweight="bold", color="#000000", ha="left", va="center")

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
