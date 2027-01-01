"""
d08937: Multi-panel high-density proteomics-style workflow, bar, PCA, violin & heatmap figure.
1:1 pure-code Matplotlib replication, Chinese-localized & domain-desensitized.
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon, Circle, Ellipse, Rectangle, Wedge
from matplotlib.colors import LinearSegmentedColormap, to_rgba
import numpy as np
from scipy.stats import gaussian_kde

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _is_recolor_mode():
    return bool(
        os.environ.get("NMA_FIG_PALETTE")
        or os.environ.get("NMA_FIG_CUSTOM_COLORS")
        or os.environ.get("NMA_FIG_CMAP")
    )


def _tint(hex_color, alpha=0.22):
    r, g, b, _ = to_rgba(hex_color)
    return (1 - alpha + alpha * r, 1 - alpha + alpha * g, 1 - alpha + alpha * b, 1.0)


def _get_colors():
    recolor = _is_recolor_mode()
    if recolor:
        raw_pal = list(get_palette("auto"))
        while len(raw_pal) < 8:
            raw_pal = raw_pal + raw_pal
        pal = raw_pal[:8]
        cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
        if cmap_name:
            cmap = plt.get_cmap(cmap_name)
        else:
            cmap = LinearSegmentedColormap.from_list("recolor_div", [pal[1], "#F7F7F7", pal[0]], N=256)
        return {
            "recolor": True,
            "pal": pal,
            "card_edge": pal[0],
            "card_face": _tint(pal[0], 0.06),
            "arrow": pal[0],
            "bar_face": _tint(pal[2], 0.35),
            "bar_edge": pal[0],
            "accent_rose": pal[3],
            "accent_dark": pal[1],
            "accent_mid": pal[2],
            "highlight_letter": pal[0],
            "pca": {
                "簇1": pal[2],
                "簇2": pal[1],
                "簇3": pal[4],
                "态A": pal[3],
                "态B": pal[5],
                "核心": pal[0],
            },
            "violin": [pal[1], pal[3], pal[5], pal[0]],
            "cmap": cmap,
            "seq_ribbon": pal[2],
            "inst_body": _tint(pal[1], 0.25),
            "inst_side": _tint(pal[2], 0.45),
            "inst_dark": pal[1],
            "dot_dark": pal[1],
        }

    # Exact default reference palette
    cmap_default = LinearSegmentedColormap.from_list(
        "ref_bwr",
        [
            (0.00, "#2B66AE"),
            (0.25, "#6E98CB"),
            (0.50, "#F5F5F7"),
            (0.75, "#DC7C75"),
            (1.00, "#C42A27"),
        ],
        N=256,
    )
    return {
        "recolor": False,
        "pal": ["#E7A6A2", "#F0F0F2", "#E4E3E5", "#CFCFD3", "#B7B7B9", "#9FA0A3", "#898488", "#555152"],
        "card_edge": "#898488",
        "card_face": "#FFFFFF",
        "arrow": "#898488",
        "bar_face": "#EFEFF1",
        "bar_edge": "#2B2B2B",
        "accent_rose": "#E7A6A2",
        "accent_dark": "#555152",
        "accent_mid": "#9FA0A3",
        "highlight_letter": "#D62728",
        "pca": {
            "簇1": "#78B7B9",
            "簇2": "#0E2D59",
            "簇3": "#2B83C2",
            "态A": "#2EA02C",
            "态B": "#7B2D8E",
            "核心": "#E31A1C",
        },
        "violin": ["#3F63B5", "#2EA02C", "#833899", "#E52B25"],
        "cmap": cmap_default,
        "seq_ribbon": "#1D88DF",
        "inst_body": "#D9DDE2",
        "inst_side": "#B7BCC3",
        "inst_dark": "#5D6673",
        "dot_dark": "#1F1F1F",
    }


def _draw_panel_label(fig, x, y, text):
    fig.text(x, y, text, fontsize=15.5, fontweight="bold", ha="left", va="top", color="#111111")


def _draw_bullet(ax, x, y, color="#111111", r=0.008):
    ax.add_patch(Circle((x, y), r, facecolor=color, edgecolor="none", zorder=5))


def _draw_device_icon(ax, cx, cy, s, c_dark, c_accent):
    """Left icon of Card 1: sleek dark-charcoal modular sensor/test rig unit (non-biological)."""
    # Base shadow
    ax.add_patch(Ellipse((cx, cy - 0.105 * s), 0.34 * s, 0.042 * s, facecolor="#E6E6E8", edgecolor="none", zorder=1))
    # Main rounded chassis
    body = FancyBboxPatch(
        (cx - 0.14 * s, cy - 0.078 * s),
        0.28 * s,
        0.155 * s,
        boxstyle=f"round,pad={0.006 * s},rounding_size={0.025 * s}",
        facecolor=c_dark,
        edgecolor="#2D2A2B",
        linewidth=0.9,
        zorder=3,
    )
    ax.add_patch(body)
    # Top antenna / probe module cap
    ax.add_patch(
        FancyBboxPatch(
            (cx - 0.085 * s, cy + 0.082 * s),
            0.17 * s,
            0.032 * s,
            boxstyle=f"round,pad=0,rounding_size={0.012 * s}",
            facecolor=c_accent,
            edgecolor="#4A3F40",
            linewidth=0.7,
            zorder=4,
        )
    )
    # Twin vertical sensor rods
    for dx in (-0.055, 0.055):
        ax.plot([cx + dx * s, cx + dx * s], [cy + 0.114 * s, cy + 0.145 * s], color="#4A3F40", linewidth=1.2, zorder=3)
        ax.add_patch(Circle((cx + dx * s, cy + 0.148 * s), 0.011 * s, facecolor=c_accent, edgecolor="#4A3F40", linewidth=0.6, zorder=5))
    # Front display bezel + waveform bar
    ax.add_patch(
        FancyBboxPatch(
            (cx - 0.112 * s, cy + 0.004 * s),
            0.135 * s,
            0.055 * s,
            boxstyle=f"round,pad=0,rounding_size={0.008 * s}",
            facecolor="#F0F0F2" if not _is_recolor_mode() else _tint(c_accent, 0.45),
            edgecolor="#2D2A2B",
            linewidth=0.6,
            zorder=4,
        )
    )
    wt = np.linspace(0, 1, 24)
    ax.plot(
        cx + (-0.102 + 0.115 * wt) * s,
        cy + (0.031 + 0.016 * np.sin(wt * 3.0 * np.pi)) * s,
        color=c_accent,
        linewidth=1.3,
        zorder=5,
    )
    # Right cooling vents
    for dy in (-0.048, -0.024, 0.0, 0.024, 0.048):
        ax.plot([cx + 0.048 * s, cx + 0.112 * s], [cy + dy * s, cy + dy * s], color="#A6A3A5", linewidth=1.1, solid_capstyle="round", zorder=4)
    # Lower control port strip & LEDs
    for i, dx in enumerate((-0.095, -0.055, -0.015)):
        ax.add_patch(Circle((cx + dx * s, cy - 0.036 * s), 0.012 * s, facecolor=c_accent if i == 0 else "#CFCFD3", edgecolor="#2D2A2B", linewidth=0.5, zorder=5))
    # Stabilizer feet
    for dx in (-0.095, 0.095):
        ax.add_patch(Rectangle((cx + (dx - 0.022) * s, cy - 0.100 * s), 0.044 * s, 0.020 * s, facecolor=c_accent, edgecolor="#4A3F40", linewidth=0.6, zorder=2))


def _draw_module_icon(ax, cx, cy, s, c_rose, c_dark):
    """Right icon of Card 1: symmetric rose dual-channel PCB/matrix module (non-biological)."""
    # Base bus connector
    ax.add_patch(
        FancyBboxPatch(
            (cx - 0.032 * s, cy - 0.112 * s),
            0.064 * s,
            0.032 * s,
            boxstyle=f"round,pad=0,rounding_size={0.008 * s}",
            facecolor=_tint(c_rose, 0.72),
            edgecolor="#9E6E6B",
            linewidth=0.75,
            zorder=2,
        )
    )
    # Central bridge bar connecting twin channels
    ax.add_patch(Rectangle((cx - 0.030 * s, cy - 0.008 * s), 0.060 * s, 0.072 * s, facecolor=_tint(c_rose, 0.75), edgecolor="#9E6E6B", linewidth=0.75, zorder=2))
    # Main twin rounded matrix plates
    for sign in (-1, 1):
        px = cx + (sign * 0.064 - 0.046) * s
        plate = FancyBboxPatch(
            (px, cy - 0.065 * s),
            0.092 * s,
            0.182 * s,
            boxstyle=f"round,pad=0,rounding_size={0.020 * s}",
            facecolor=c_rose,
            edgecolor="#9E6E6B",
            linewidth=0.85,
            zorder=3,
        )
        ax.add_patch(plate)
        # Inner crisp circuit matrix grid & nodes
        for gy in (-0.030, 0.015, 0.060, 0.092):
            ax.plot([px + 0.016 * s, px + 0.076 * s], [cy + gy * s, cy + gy * s], color="#FFFFFF", alpha=0.65, linewidth=0.85, zorder=4)
        for gx in (0.026, 0.066):
            ax.plot([px + gx * s, px + gx * s], [cy - 0.038 * s, cy + 0.096 * s], color="#8C5956", alpha=0.45, linewidth=0.7, zorder=4)
        for gx in (0.026, 0.066):
            for gy in (-0.028, 0.028, 0.082):
                ax.add_patch(Circle((px + gx * s, cy + gy * s), 0.0085 * s, facecolor="#FFFFFF", edgecolor="#9E6E6B", linewidth=0.55, zorder=5))
    # Vertical connector trace to base bus
    ax.plot([cx, cx], [cy - 0.080 * s, cy + 0.025 * s], color="#9E6E6B", linewidth=0.9, zorder=4)


def _draw_instrument_icon(ax, cx, cy, s, c_body, c_side, c_dark, c_accent):
    """Bottom-right of Card 3: sleek 3D isometric analytical instrument rack."""
    # Left main analyzer tower (isometric box)
    # Front face
    ax.add_patch(
        Polygon(
            [
                (cx - 0.18 * s, cy - 0.13 * s),
                (cx - 0.02 * s, cy - 0.13 * s),
                (cx - 0.02 * s, cy + 0.14 * s),
                (cx - 0.18 * s, cy + 0.14 * s),
            ],
            closed=True,
            facecolor=c_body,
            edgecolor="#555A61",
            linewidth=0.75,
            zorder=3,
        )
    )
    # Side face
    ax.add_patch(
        Polygon(
            [
                (cx - 0.02 * s, cy - 0.13 * s),
                (cx + 0.05 * s, cy - 0.09 * s),
                (cx + 0.05 * s, cy + 0.18 * s),
                (cx - 0.02 * s, cy + 0.14 * s),
            ],
            closed=True,
            facecolor=c_side,
            edgecolor="#555A61",
            linewidth=0.75,
            zorder=2,
        )
    )
    # Top face
    ax.add_patch(
        Polygon(
            [
                (cx - 0.18 * s, cy + 0.14 * s),
                (cx - 0.11 * s, cy + 0.18 * s),
                (cx + 0.05 * s, cy + 0.18 * s),
                (cx - 0.02 * s, cy + 0.14 * s),
            ],
            closed=True,
            facecolor="#ECEFF3",
            edgecolor="#555A61",
            linewidth=0.75,
            zorder=3,
        )
    )
    # Front screen & recessed ion port
    ax.add_patch(Rectangle((cx - 0.155 * s, cy + 0.045 * s), 0.11 * s, 0.068 * s, facecolor="#FFFFFF", edgecolor="#777E88", linewidth=0.6, zorder=4))
    ax.add_patch(Rectangle((cx - 0.155 * s, cy + 0.025 * s), 0.11 * s, 0.015 * s, facecolor=c_accent, edgecolor="none", zorder=4))
    ax.add_patch(Rectangle((cx - 0.145 * s, cy - 0.095 * s), 0.09 * s, 0.105 * s, facecolor=c_dark, edgecolor="#3B4149", linewidth=0.6, zorder=4))
    ax.add_patch(Circle((cx - 0.10 * s, cy - 0.042 * s), 0.028 * s, facecolor="#C8CDD5", edgecolor="#3B4149", linewidth=0.6, zorder=5))
    ax.add_patch(Circle((cx - 0.10 * s, cy - 0.042 * s), 0.012 * s, facecolor="#2C3036", edgecolor="none", zorder=6))

    # Right stacked module rack (4 drawers)
    rx0, rx1 = cx + 0.085 * s, cx + 0.215 * s
    for idx in range(4):
        yb = cy - 0.125 * s + idx * 0.068 * s
        h = 0.060 * s
        ax.add_patch(Rectangle((rx0, yb), rx1 - rx0, h, facecolor=c_body, edgecolor="#555A61", linewidth=0.65, zorder=3))
        ax.add_patch(
            Polygon(
                [(rx1, yb), (rx1 + 0.04 * s, yb + 0.025 * s), (rx1 + 0.04 * s, yb + h + 0.025 * s), (rx1, yb + h)],
                closed=True,
                facecolor=c_side,
                edgecolor="#555A61",
                linewidth=0.65,
                zorder=2,
            )
        )
        # Drawer stripe & indicator LED
        ax.add_patch(Rectangle((rx0 + 0.012 * s, yb + 0.018 * s), (rx1 - rx0) - 0.024 * s, 0.022 * s, facecolor=c_dark if idx % 2 == 0 else "#8F9AA8", edgecolor="none", zorder=4))
        ax.add_patch(Circle((rx1 - 0.018 * s, yb + 0.047 * s), 0.006 * s, facecolor=c_accent, edgecolor="none", zorder=5))
    # Top cap of right stack
    yb_top = cy - 0.125 * s + 3 * 0.068 * s + 0.060 * s
    ax.add_patch(
        Polygon(
            [(rx0, yb_top), (rx0 + 0.04 * s, yb_top + 0.025 * s), (rx1 + 0.04 * s, yb_top + 0.025 * s), (rx1, yb_top)],
            closed=True,
            facecolor="#ECEFF3",
            edgecolor="#555A61",
            linewidth=0.65,
            zorder=3,
        )
    )
    # Connector conduit between towers
    ax.plot([cx + 0.05 * s, rx0], [cy + 0.03 * s, cy + 0.05 * s], color="#555A61", linewidth=1.2, zorder=4)
    ax.plot([cx + 0.05 * s, rx0], [cy - 0.01 * s, cy - 0.02 * s], color=c_accent, linewidth=1.0, zorder=4)


def _draw_panel_a(fig, colors):
    """Top workflow row with 4 rounded cards and connecting arrows."""
    _draw_panel_label(fig, 0.004, 0.992, "A")
    rng = np.random.default_rng(101)
    y0, h = 0.722, 0.252
    card_specs = [
        (0.026, 0.214),
        (0.264, 0.220),
        (0.508, 0.220),
        (0.752, 0.230),
    ]

    # Full-width invisible background axes for crisp vector card drawing
    ax = fig.add_axes([0.0, 0.705, 1.0, 0.295])
    ax.set_xlim(0, 1)
    ax.set_ylim(0.705, 1.0)
    ax.axis("off")

    for x0, w in card_specs:
        card = FancyBboxPatch(
            (x0, y0),
            w,
            h,
            boxstyle="round,pad=0.002,rounding_size=0.028",
            facecolor=colors["card_face"],
            edgecolor=colors["card_edge"],
            linewidth=1.15,
            zorder=1,
        )
        ax.add_patch(card)

    # Arrows between cards
    for i in range(3):
        x_start = card_specs[i][0] + card_specs[i][1] + 0.003
        x_end = card_specs[i + 1][0] - 0.003
        yc = y0 + h * 0.5
        ax.add_patch(
            FancyArrowPatch(
                (x_start, yc),
                (x_end, yc),
                arrowstyle="-|>,head_length=5,head_width=3",
                linewidth=1.2,
                color=colors["arrow"],
                zorder=4,
            )
        )

    # --- Card 1: 基准实验平台 ---
    cx1 = card_specs[0][0] + card_specs[0][1] * 0.5
    x1l = card_specs[0][0] + 0.016
    ax.text(cx1, 0.955, "基准实验平台", fontsize=11.0, fontweight="bold", ha="center", va="center", color="#111111")
    ax.text(x1l, 0.918, "工况：WT、S1、S2", fontsize=8.8, ha="left", va="center", color="#1F1F1F")
    ax.text(x1l, 0.885, "阶段：初期、中期、后期", fontsize=8.8, ha="left", va="center", color="#1F1F1F")
    ax.text(x1l, 0.852, r"重复样本：$n \approx 6$", fontsize=8.8, ha="left", va="center", color="#1F1F1F")
    _draw_device_icon(ax, 0.095, 0.778, 0.28, colors["accent_dark"], colors["accent_rose"])
    _draw_module_icon(ax, 0.193, 0.778, 0.29, colors["accent_rose"], colors["accent_dark"])

    # --- Card 2: 分群样本分离 ---
    cx2 = card_specs[1][0] + card_specs[1][1] * 0.5
    x2l = card_specs[1][0] + 0.015
    ax.text(cx2, 0.955, "分群样本分离", fontsize=11.0, fontweight="bold", ha="center", va="center", color="#111111")
    ax.text(x2l, 0.920, "多维流式分选：", fontsize=8.6, ha="left", va="center", color="#1F1F1F")
    _draw_bullet(ax, x2l + 0.008, 0.892, color="#222222", r=0.0022)
    ax.text(x2l + 0.017, 0.892, "簇1、簇2、簇3、态A、态B", fontsize=8.3, ha="left", va="center", color="#1F1F1F")
    ax.text(x2l, 0.858, "邻近标记采集：", fontsize=8.6, ha="left", va="center", color="#1F1F1F")
    _draw_bullet(ax, x2l + 0.008, 0.831, color="#222222", r=0.0022)
    ax.text(x2l + 0.017, 0.831, "核心", fontsize=8.3, ha="left", va="center", color="#1F1F1F")

    # Mini flow-density scatter plot (bottom left of Card 2)
    ax_flow = fig.add_axes([0.282, 0.733, 0.095, 0.088])
    ax_flow.set_facecolor("none")
    c_f1 = colors["pal"][0] if colors["recolor"] else "#29A8DF"
    c_f2 = colors["pal"][1] if colors["recolor"] else "#E6553A"
    c_f3 = colors["pal"][3] if colors["recolor"] else "#9E6CB8"
    px1 = rng.normal(0.62, 0.11, 140)
    py1 = rng.normal(0.58, 0.14, 140)
    px2 = rng.normal(0.45, 0.12, 110)
    py2 = rng.normal(0.28, 0.10, 110)
    ax_flow.scatter(px1, py1, s=1.2, c=c_f1, alpha=0.65, edgecolors="none")
    ax_flow.scatter(px2, py2, s=1.2, c=c_f2, alpha=0.55, edgecolors="none")
    for r_e, col_e in [(0.16, c_f3), (0.11, c_f2), (0.065, "#F2B63D")]:
        ax_flow.add_patch(Ellipse((0.23, 0.30), r_e * 1.15, r_e * 1.8, angle=18, fill=False, edgecolor=col_e, linewidth=0.9))
    ax_flow.set_xlim(0, 1)
    ax_flow.set_ylim(0, 1)
    ax_flow.set_xticks([])
    ax_flow.set_yticks([])
    for sp in ("top", "right"):
        ax_flow.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_flow.spines[sp].set_color("#909094")
        ax_flow.spines[sp].set_linewidth(0.8)

    # Mini radial hub topology (bottom right of Card 2)
    c_node = colors["pal"][5] if colors["recolor"] else "#A9638E"
    hx, hy = 0.433, 0.778
    angles = np.linspace(0, 2 * np.pi, 7, endpoint=False) + 0.3
    for i_a, ang in enumerate(angles):
        r_len = 0.028 if i_a != 5 else 0.044
        ex, ey = hx + r_len * np.cos(ang), hy + r_len * np.sin(ang) * 1.12
        ax.plot([hx, ex], [hy, ey], color=c_node, linewidth=1.1, zorder=3)
        ax.add_patch(Circle((ex, ey), 0.0028, facecolor=c_node, edgecolor="none", zorder=4))
        for sub in (-0.35, 0.35):
            sx, sy = ex + 0.014 * np.cos(ang + sub), ey + 0.015 * np.sin(ang + sub)
            ax.plot([ex, sx], [ey, sy], color=c_node, linewidth=0.7, alpha=0.85, zorder=3)
    ax.add_patch(Circle((hx, hy), 0.0085, facecolor=_tint(c_node, 0.65), edgecolor=c_node, linewidth=0.9, zorder=5))
    ax.add_patch(Circle((hx, hy), 0.0038, facecolor="#FFFFFF", edgecolor="none", zorder=6))

    # --- Card 3: 高通量谱分析 ---
    cx3 = card_specs[2][0] + card_specs[2][1] * 0.5
    ax.text(cx3, 0.955, "高通量谱分析", fontsize=11.0, fontweight="bold", ha="center", va="center", color="#111111")
    ax.text(cx3, 0.916, "288 份样本，640 次运行", fontsize=8.8, ha="center", va="center", color="#1F1F1F")
    ax.text(cx3, 0.878, ">13,000 项特征指标", fontsize=8.8, ha="center", va="center", color="#1F1F1F")

    # Left wave ribbon + label
    ax.text(0.558, 0.822, "标记信号\n序列", fontsize=8.3, ha="center", va="center", color="#1F1F1F", linespacing=1.15)
    wt = np.linspace(0, 1, 80)
    wx = 0.525 + 0.068 * wt
    wy = 0.772 + 0.016 * np.sin(wt * 2.1 * np.pi)
    ax.plot(wx, wy, color=colors["seq_ribbon"], linewidth=2.6, solid_capstyle="round", zorder=4)
    ax.plot([0.525, 0.525], [0.772, 0.790], color=colors["highlight_letter"], linewidth=1.2, zorder=3)
    ax.add_patch(Circle((0.525, 0.793), 0.0042, facecolor=colors["accent_rose"], edgecolor=colors["highlight_letter"], linewidth=0.6, zorder=5))

    # Right 3D instrument rack
    _draw_instrument_icon(ax, 0.658, 0.785, 0.25, colors["inst_body"], colors["inst_side"], colors["inst_dark"], colors["seq_ribbon"])

    # --- Card 4: 综合数据分析 + 空间场域验证 ---
    cx4 = card_specs[3][0] + card_specs[3][1] * 0.5
    # Horizontal dashed separator inside Card 4
    ax.plot([card_specs[3][0] + 0.008, card_specs[3][0] + card_specs[3][1] - 0.008], [0.850, 0.850],
            color="#B5B5BA", linestyle="--", linewidth=0.95, zorder=2)

    ax.text(cx4, 0.955, "综合数据分析", fontsize=10.8, fontweight="bold", ha="center", va="center", color="#111111")
    mini_titles = ["差异特征", "聚类网络", "关联拓扑", "协同交互"]
    mini_xs = [0.761, 0.816, 0.871, 0.926]
    for mx, mt in zip(mini_xs, mini_titles):
        ax.text(mx + 0.022, 0.923, mt, fontsize=7.6, ha="center", va="center", color="#1F1F1F")

    # Mini 1: Volcano scatter
    ax_m1 = fig.add_axes([0.760, 0.863, 0.044, 0.044])
    vx = rng.normal(0, 1.0, 55)
    vy = np.abs(vx) * 1.15 + rng.uniform(0.05, 0.9, 55)
    vcol = np.where(vx > 0.7, colors["pal"][0] if colors["recolor"] else "#E6553A",
                    np.where(vx < -0.7, colors["pal"][2] if colors["recolor"] else "#3D73B7", "#2A2A2A"))
    ax_m1.scatter(vx, vy, s=1.8, c=vcol, edgecolors="none")
    ax_m1.set_xticks([])
    ax_m1.set_yticks([])
    for sp in ("top", "right"):
        ax_m1.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_m1.spines[sp].set_linewidth(0.6)

    # Mini 2: Multi-line trend module plot
    ax_m2 = fig.add_axes([0.815, 0.863, 0.044, 0.044])
    tx = np.linspace(0, 1, 10)
    for j in range(12):
        ty = 0.25 + 0.35 * tx + rng.normal(0, 0.12, 10)
        ax_m2.plot(tx, ty, color="#A8A8AD", linewidth=0.45)
    ax_m2.plot(tx, 0.30 + 0.45 * tx, color=colors["pal"][2] if colors["recolor"] else "#3D73B7", linewidth=1.2)
    ax_m2.plot(tx, 0.65 - 0.30 * tx, color=colors["pal"][0] if colors["recolor"] else "#E67E22", linewidth=1.2)
    ax_m2.set_xticks([])
    ax_m2.set_yticks([])
    for sp in ("top", "right"):
        ax_m2.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_m2.spines[sp].set_linewidth(0.6)

    # Mini 3: Bipartite hub-and-spoke network
    ax_m3 = fig.add_axes([0.870, 0.863, 0.044, 0.044])
    ax_m3.axis("off")
    n3_pts = [(0.20, 0.30), (0.50, 0.78), (0.80, 0.28), (0.48, 0.42), (0.28, 0.68), (0.76, 0.65)]
    edges3 = [(0, 1), (1, 2), (0, 3), (2, 3), (1, 3), (0, 4), (2, 5), (3, 4), (3, 5)]
    for i1, i2 in edges3:
        ax_m3.plot([n3_pts[i1][0], n3_pts[i2][0]], [n3_pts[i1][1], n3_pts[i2][1]], color="#7D7D82", linewidth=0.7)
    for k, (px, py) in enumerate(n3_pts):
        col = (colors["pal"][0] if colors["recolor"] else "#E53935") if k in (0, 2) else (colors["pal"][2] if colors["recolor"] else "#2B7BB9")
        ax_m3.scatter([px], [py], s=18 if k < 3 else 9, c=col, zorder=4)
    ax_m3.set_xlim(0, 1)
    ax_m3.set_ylim(0, 1)

    # Mini 4: Circular chord interaction graph
    ax_m4 = fig.add_axes([0.925, 0.863, 0.044, 0.044])
    ax_m4.axis("off")
    ang4 = np.linspace(0, 2 * np.pi, 7, endpoint=False)
    r4 = 0.38
    cx4m, cy4m = 0.5, 0.5
    c4_cols = colors["pal"][:7] if colors["recolor"] else ["#E53935", "#FB8C00", "#43A047", "#1E88E5", "#8E24AA", "#00ACC1", "#F06292"]
    for i1 in range(7):
        for i2 in range(i1 + 1, 7):
            if (i1 + i2) % 2 == 0 or abs(i1 - i2) == 1:
                x1m, y1m = cx4m + r4 * np.cos(ang4[i1]), cy4m + r4 * np.sin(ang4[i1])
                x2m, y2m = cx4m + r4 * np.cos(ang4[i2]), cy4m + r4 * np.sin(ang4[i2])
                ax_m4.plot([x1m, x2m], [y1m, y2m], color=c4_cols[i1], alpha=0.6, linewidth=0.75)
    for i1 in range(7):
        ax_m4.scatter([cx4m + r4 * np.cos(ang4[i1])], [cy4m + r4 * np.sin(ang4[i1])], s=12, c=c4_cols[i1], zorder=4)
    ax_m4.set_xlim(0, 1)
    ax_m4.set_ylim(0, 1)

    # Bottom half of Card 4: 空间场域验证
    ax.text(cx4, 0.830, "空间场域验证", fontsize=10.6, fontweight="bold", ha="center", va="center", color="#111111")

    # Left bottom mini: Micro-zone slide sampling
    slide = Polygon(
        [(0.775, 0.783), (0.818, 0.805), (0.850, 0.790), (0.807, 0.768)],
        closed=True,
        facecolor=_tint(colors["seq_ribbon"], 0.25),
        edgecolor="#5A6E82",
        linewidth=0.75,
        zorder=3,
    )
    ax.add_patch(slide)
    # Beam cone from top-left
    ax.add_patch(
        Polygon([(0.811, 0.816), (0.802, 0.791), (0.822, 0.791)], closed=True, facecolor="#8ED8F8", alpha=0.55, edgecolor="none", zorder=2)
    )
    ax.scatter([0.806, 0.818, 0.828], [0.785, 0.791, 0.782], s=10, c=[colors["pal"][0] if colors["recolor"] else "#E53935",
               colors["pal"][3] if colors["recolor"] else "#43A047", colors["pal"][5] if colors["recolor"] else "#8E24AA"], zorder=5)
    ax.text(0.812, 0.745, "微区采样分析\n" + r"($n \approx 100$)", fontsize=7.6, ha="center", va="center", color="#1F1F1F", linespacing=1.15)

    # Right bottom mini: Spatial field map
    ax_sp = fig.add_axes([0.880, 0.766, 0.088, 0.048])
    ax_sp.set_facecolor("#EFEFF2")
    gx = rng.uniform(0.05, 0.95, 180)
    gy = rng.uniform(0.05, 0.95, 180)
    # Stylish curved boundary mask
    mask = (gy < 0.88 - 0.55 * np.maximum(gx - 0.35, 0) ** 1.3) & (gx > 0.06)
    gx, gy = gx[mask], gy[mask]
    gval = np.sin(gx * 5.0) + np.cos(gy * 4.5)
    sp_cmap = colors["cmap"] if colors["recolor"] else plt.get_cmap("plasma")
    ax_sp.scatter(gx, gy, c=gval, s=3.5, cmap=sp_cmap, edgecolors="none", alpha=0.88)
    ax_sp.set_xlim(0, 1)
    ax_sp.set_ylim(0, 1)
    ax_sp.set_xticks([])
    ax_sp.set_yticks([])
    for sp in ax_sp.spines.values():
        sp.set_edgecolor("#7F7F85")
        sp.set_linewidth(0.7)
    ax.text(0.924, 0.745, "空间场域\n分布映射", fontsize=7.6, ha="center", va="center", color="#1F1F1F", linespacing=1.15)


def _draw_panel_b(fig, colors):
    """Panel B: Feature count bar chart."""
    _draw_panel_label(fig, 0.008, 0.692, "B")
    ax = fig.add_axes([0.078, 0.422, 0.185, 0.222])
    labels = ["簇1", "簇2", "簇3", "态A", "态B", "核心"]
    values = [8220, 9179, 9821, 7947, 5520, 10950]
    x = np.arange(len(labels))
    bars = ax.bar(x, values, width=0.58, color=colors["bar_face"], edgecolor=colors["bar_edge"], linewidth=0.85, zorder=3)
    if colors["recolor"]:
        for i, b in enumerate(bars):
            b.set_facecolor(_tint(colors["pal"][i % 6], 0.48))
    for xi, val in zip(x, values):
        ax.text(xi, val + 260, f"{val:,}", ha="center", va="bottom", fontsize=7.3, color="#111111")
    ax.set_title("特征指标计数", fontsize=11.0, fontweight="bold", pad=10, color="#111111")
    ax.set_ylabel("指标数量", fontsize=9.5, color="#111111")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.0, color="#111111")
    ax.set_yticks([0, 4000, 8000, 12000])
    ax.set_yticklabels(["0", "4,000", "8,000", "12,000"], fontsize=8.3, color="#111111")
    ax.set_ylim(0, 12500)
    ax.set_xlim(-0.62, 5.62)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.tick_params(length=3.5, width=0.85, pad=3)


def _draw_panel_c(fig, colors):
    """Panel C: Condition-specific signal intensity bar+dot+error plot."""
    _draw_panel_label(fig, 0.285, 0.692, "C")
    rng = np.random.default_rng(202)
    ax = fig.add_axes([0.362, 0.422, 0.348, 0.212])

    means_l = [19.6, 21.4, 18.7, 15.6, 12.1, 16.6]
    stds_l = [1.0, 2.3, 1.3, 2.7, 0.9, 1.3]
    means_r = [14.9, 15.7, 15.0, 15.2, 15.3, 0.0]
    stds_r = [1.1, 0.9, 0.9, 1.0, 1.0, 0.0]
    n_pts = [16, 16, 16, 13, 14, 7]

    x_l = np.arange(6)
    x_r = np.arange(6) + 6.7
    all_x = np.concatenate([x_l, x_r])
    all_m = means_l + means_r

    bars = ax.bar(all_x, all_m, width=0.58, color=colors["bar_face"], edgecolor=colors["bar_edge"], linewidth=0.8, zorder=2)
    if colors["recolor"]:
        for i, b in enumerate(bars):
            b.set_facecolor(_tint(colors["pal"][i % 6], 0.40))

    # Jittered points and error bars
    for i in range(6):
        pts_l = rng.normal(means_l[i], stds_l[i] * 0.85, n_pts[i])
        sem_l = np.std(pts_l, ddof=1) / np.sqrt(len(pts_l))
        ax.errorbar(x_l[i], np.mean(pts_l), yerr=sem_l, fmt="none", ecolor="#1A1A1A", elinewidth=0.95, capsize=3.5, capthick=0.9, zorder=4)
        jx = x_l[i] + rng.uniform(-0.14, 0.14, len(pts_l))
        ax.scatter(jx, pts_l, s=9.0, c=colors["dot_dark"], alpha=0.86, edgecolors="none", zorder=5)

    for i in range(5):
        pts_r = rng.normal(means_r[i], stds_r[i] * 0.85, n_pts[i])
        sem_r = np.std(pts_r, ddof=1) / np.sqrt(len(pts_r))
        ax.errorbar(x_r[i], np.mean(pts_r), yerr=sem_r, fmt="none", ecolor="#1A1A1A", elinewidth=0.95, capsize=3.5, capthick=0.9, zorder=4)
        jx = x_r[i] + rng.uniform(-0.14, 0.14, len(pts_r))
        ax.scatter(jx, pts_r, s=9.0, c=colors["dot_dark"], alpha=0.86, edgecolors="none", zorder=5)

    ax.text(x_r[5], 1.1, "NA", ha="center", va="bottom", fontsize=8.0, color="#111111")
    ax.axvline(5.85, color="#333333", linestyle=(0, (2.2, 2.2)), linewidth=0.95, ymin=0.0, ymax=0.95, zorder=1)

    # Group bracket headers above plot (single clean text artist each to prevent overlap)
    ax.plot([-0.35, 5.45], [26.8, 26.8], color="#222222", linewidth=0.95, clip_on=False)
    ax.plot([6.35, 12.15], [26.8, 26.8], color="#222222", linewidth=0.95, clip_on=False)
    ax.text(2.55, 28.0, "SEQ-A(E)VGSK (S1)", ha="center", va="bottom", fontsize=8.2, color="#111111", clip_on=False)
    ax.text(9.25, 28.0, "SEQ-A(G)VGSK (S2)", ha="center", va="bottom", fontsize=8.2, color="#111111", clip_on=False)
    # Subtle red accent bar beneath the variant position marker
    ax.plot([2.02, 2.28], [27.55, 27.55], color=colors["highlight_letter"], linewidth=1.8, clip_on=False)
    ax.plot([8.72, 8.98], [27.55, 27.55], color=colors["highlight_letter"], linewidth=1.8, clip_on=False)

    ax.set_title("工况特异信号强度", fontsize=11.0, fontweight="bold", pad=22, color="#111111")
    ax.set_ylabel(r"$\mathrm{Log}_2$ 强度", fontsize=9.5, color="#111111")
    ax.set_xticks(all_x)
    ax.set_xticklabels(["a", "b", "c", "d", "e", "f"] * 2, fontsize=8.4, color="#111111")
    ax.set_yticks([0, 10, 20])
    ax.set_yticklabels(["0", "10", "20"], fontsize=8.3, color="#111111")
    ax.set_ylim(0, 26.5)
    ax.set_xlim(-0.7, 12.45)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.tick_params(length=3.5, width=0.85, pad=3)
    fig.text(0.536, 0.382, "a: 簇1,  b: 簇2,  c: 簇3,  d: 态A,  e: 态B,  f: 核心",
             ha="center", va="center", fontsize=7.9, color="#222222")


def _draw_panel_d(fig, colors):
    """Panel D: PCA distribution scatter plot."""
    _draw_panel_label(fig, 0.735, 0.692, "D")
    rng = np.random.default_rng(303)
    ax = fig.add_axes([0.808, 0.422, 0.172, 0.222])

    clusters = [
        ("簇1", -4.5, -8.0, 2.8, 4.2, 42, (9.5, -6.5)),
        ("簇2", -10.5, -22.5, 2.8, 2.8, 38, (6.5, -23.5)),
        ("簇3", -20.5, -20.8, 2.9, 3.0, 38, (-20.0, -10.5)),
        ("态A", 5.5, 61.5, 3.2, 5.8, 42, (19.0, 59.5)),
        ("态B", 82.0, -14.5, 4.6, 5.5, 36, (72.0, -0.5)),
        ("核心", -4.5, 37.5, 0.85, 0.85, 18, (10.5, 37.5)),
    ]
    for name, mx, my, sx, sy, n, (lx, ly) in clusters:
        px = rng.normal(mx, sx, n)
        py = rng.normal(my, sy, n)
        ax.scatter(px, py, s=8.5, c=colors["pca"][name], alpha=0.88, edgecolors="none", zorder=3)
        ax.text(lx, ly, name, fontsize=8.0, color="#111111", ha="center", va="center", zorder=5)

    ax.set_title("主成分分布", fontsize=11.0, fontweight="bold", pad=10, color="#111111")
    ax.set_xlabel("PC1 (30%)", fontsize=9.2, color="#111111")
    ax.set_ylabel("PC2 (24%)", fontsize=9.2, color="#111111")
    ax.set_xlim(-31, 95)
    ax.set_ylim(-31, 76)
    ax.set_xticks([0, 50])
    ax.set_yticks([-25, 0, 25, 50, 75])
    ax.tick_params(labelsize=8.2, length=3.5, width=0.85, pad=3)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)


def _draw_panel_e(fig, colors):
    """Panel E: Vertical marker-selection pipeline diagram."""
    _draw_panel_label(fig, 0.008, 0.340, "E")
    ax = fig.add_axes([0.015, 0.032, 0.258, 0.305])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    top_groups = ["簇1", "簇2", "簇3", "态A", "态B", "核心"]
    xs = np.linspace(0.08, 0.92, 6)
    for xi, grp in zip(xs, top_groups):
        ax.text(xi, 0.895, grp, ha="center", va="center", fontsize=8.9, color="#111111")
    ax.plot([0.04, 0.96], [0.835, 0.835], color="#222222", linewidth=0.95)

    steps = [
        (0.670, "13,411 项特征指标"),
        (0.455, "特征尺度归一化"),
        (0.240, "参考基准数据比对"),
        (0.045, "Top 30 代表性特征"),
    ]
    arrow_spans = [
        (0.818, 0.715),
        (0.625, 0.502),
        (0.408, 0.285),
        (0.195, 0.088),
    ]
    for y_hi, y_lo in arrow_spans:
        ax.add_patch(
            FancyArrowPatch(
                (0.5, y_hi),
                (0.5, y_lo),
                arrowstyle="-|>,head_length=5,head_width=3",
                linewidth=1.05,
                color=colors["arrow"] if colors["recolor"] else "#222222",
            )
        )
    for sy, txt in steps:
        ax.text(0.5, sy, txt, ha="center", va="center", fontsize=9.2, color="#111111")


def _draw_panel_f(fig, colors):
    """Panel F: Multi-group violin + micro-dot enrichment chart."""
    _draw_panel_label(fig, 0.285, 0.340, "F")
    rng = np.random.default_rng(404)
    ax = fig.add_axes([0.362, 0.072, 0.382, 0.222])

    # 4 sections x 6 groups = 24 violins
    # (high_mean, high_std, low_mean, low_std) per section
    profiles = [
        ("簇群特征", [21.2, 20.6, 21.0, 9.6, 5.2, 11.4], [2.2, 1.8, 2.2, 1.5, 1.6, 1.6]),
        ("态A特征", [8.5, 9.2, 8.6, 21.4, 5.0, 10.6], [1.6, 1.6, 1.7, 2.4, 1.5, 1.8]),
        ("态B特征", [8.4, 8.8, 8.4, 9.2, 23.8, 12.6], [1.7, 1.6, 1.7, 1.7, 2.9, 1.8]),
        ("核心特征", [8.6, 8.8, 8.3, 9.4, 4.9, 22.8], [1.6, 1.5, 1.5, 1.4, 1.5, 2.0]),
    ]

    x_positions = []
    x_labels = []
    sub_letters = ["a", "b", "c", "d", "e", "f"]
    for s_idx, (s_title, means, stds) in enumerate(profiles):
        col = colors["violin"][s_idx]
        x_base = s_idx * 6.55
        if s_idx > 0:
            ax.axvline(x_base - 0.78, color="#333333", linestyle=(0, (2.2, 2.2)), linewidth=0.95, zorder=1)
        ax.text(x_base + 2.5, 41.2, s_title, ha="center", va="bottom", fontsize=8.4, color="#111111")
        for g_idx in range(6):
            xg = x_base + g_idx
            x_positions.append(xg)
            x_labels.append(sub_letters[g_idx])
            m, sd = means[g_idx], stds[g_idx]
            # Mix core distribution with a few vertical tail outliers like the reference
            core_pts = rng.normal(m, sd, 26)
            tail_pts = rng.uniform(max(1.5, m - 2.6 * sd), min(38.0, m + 5.2 * sd), 4)
            pts = np.concatenate([core_pts, tail_pts])
            kde = gaussian_kde(pts, bw_method=0.72)
            yg = np.linspace(max(1.0, pts.min() - 1.2), min(39.0, pts.max() + 1.2), 90)
            dens = kde(yg)
            dens = dens / (dens.max() + 1e-12) * 0.30
            face_c = _tint(col, 0.25) if colors["recolor"] else "#FFFFFF"
            ax.fill_betweenx(yg, xg - dens, xg + dens, facecolor=face_c, edgecolor=col, linewidth=0.80, zorder=2)
            # Crisp thin scatter dots along center spine
            jx = xg + rng.uniform(-0.08, 0.08, len(pts))
            ax.scatter(jx, pts, s=2.6, c=col, alpha=0.82, edgecolors="none", zorder=3)

    ax.set_title("各簇代表性特征富集", fontsize=11.0, fontweight="bold", pad=16, color="#111111")
    ax.set_ylabel(r"$\mathrm{Log}_2$ 强度", fontsize=9.5, color="#111111")
    ax.set_xticks(x_positions)
    ax.set_xticklabels(x_labels, fontsize=7.6, color="#111111")
    ax.set_yticks([0, 10, 20, 30, 40])
    ax.set_yticklabels(["0", "10", "20", "30", "40"], fontsize=8.3, color="#111111")
    ax.set_ylim(0, 40.8)
    ax.set_xlim(-0.85, 3 * 6.55 + 5.75)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.tick_params(length=3.0, width=0.8, pad=2.5)
    fig.text(0.553, 0.025, "a: 簇1,  b: 簇2,  c: 簇3,  d: 态A,  e: 态B,  f: 核心",
             ha="center", va="center", fontsize=7.9, color="#222222")


def _draw_panel_g(fig, colors):
    """Panel G: 16x6 diverging heatmap of representative features."""
    _draw_panel_label(fig, 0.768, 0.340, "G")
    ax = fig.add_axes([0.836, 0.072, 0.098, 0.224])

    rows = [
        "特征A1", "特征A2", "特征A3", "特征A4",
        "特征B1", "特征B2", "特征B3", "特征B4",
        "特征C1", "特征C2", "特征C3", "特征C4",
        "特征D1", "特征D2", "特征D3", "特征D4",
    ]
    cols = ["簇1", "簇2", "簇3", "态A", "态B", "核心"]

    # Carefully structured 16x6 matrix matching reference intensity blocks
    data = np.array([
        [7.2,  6.8,  5.6, -5.2, -10.8, -4.1],
        [7.8,  6.1,  5.0, -5.0, -10.2, -3.5],
        [6.5,  5.8,  5.4, -4.8,  -9.6, -3.2],
        [6.9,  6.4,  5.9, -4.4,  -8.9, -2.8],
        [-3.2, -2.8, -2.5, 11.4, -4.5, -0.5],
        [-2.9, -2.5, -2.2, 10.6,  1.2,  0.2],
        [-2.4, -2.1, -1.9,  9.2,  6.8,  0.8],
        [-2.0, -1.8, -1.6,  8.6,  5.4,  0.4],
        [-2.6, -2.4, -2.8, -2.5,  6.2, -1.2],
        [-2.2, -2.0, -2.4, -2.2,  6.8, -1.0],
        [-1.9, -1.7, -2.1, -1.9,  7.4, -0.8],
        [-2.3, -2.1, -2.6, -2.4,  7.9, -1.1],
        [-1.8, -1.6, -1.9, -2.1, -7.8, 12.6],
        [-1.5, -1.4, -1.7, -1.8, -6.9, 10.8],
        [-1.4, -1.3, -1.6, -1.7, -5.8,  9.2],
        [-1.2, -1.1, -1.5, -1.5, -5.2,  8.4],
    ], dtype=float)

    im = ax.imshow(data, cmap=colors["cmap"], vmin=-15, vmax=15, aspect="auto", interpolation="nearest")
    ax.set_title("典型特征响应热图", fontsize=10.8, fontweight="bold", pad=12, color="#111111")
    ax.set_xticks(np.arange(len(cols)))
    ax.set_xticklabels(cols, rotation=90, fontsize=8.0, color="#111111")
    ax.set_yticks(np.arange(len(rows)))
    ax.set_yticklabels(rows, fontsize=7.6, color="#111111")
    ax.tick_params(length=0, pad=3)

    # Thin white grid lines between cells
    ax.set_xticks(np.arange(-0.5, len(cols), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(rows), 1), minor=True)
    ax.grid(which="minor", color="#FFFFFF", linestyle="-", linewidth=0.55)
    ax.tick_params(which="minor", bottom=False, left=False)
    for sp in ax.spines.values():
        sp.set_edgecolor("#CCCCCC")
        sp.set_linewidth(0.6)

    # Right colorbar
    cax = fig.add_axes([0.962, 0.140, 0.011, 0.088])
    cbar = fig.colorbar(im, cax=cax)
    cbar.set_ticks([-15, 0, 15])
    cbar.set_ticklabels(["-15", "0", "15"])
    cbar.ax.tick_params(labelsize=7.4, length=2.0, width=0.6, pad=2)
    cbar.outline.set_linewidth(0.6)
    cbar.outline.set_edgecolor("#888888")
    cbar.ax.yaxis.set_label_position("left")
    cbar.set_label("相对强度", fontsize=7.6, labelpad=4, color="#111111")


def build_figure():
    colors = _get_colors()
    fig = plt.figure(figsize=(11.59, 10.0), facecolor="#FFFFFF")
    _draw_panel_a(fig, colors)
    _draw_panel_b(fig, colors)
    _draw_panel_c(fig, colors)
    _draw_panel_d(fig, colors)
    _draw_panel_e(fig, colors)
    _draw_panel_f(fig, colors)
    _draw_panel_g(fig, colors)
    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
