import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, Normalize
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


def resolve_colors():
    use_recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_recolor:
        pal = get_palette("auto")
        while len(pal) < 8:
            pal = list(pal) + list(get_palette("auto"))
        c_grp = [pal[0], pal[1], pal[2], pal[3]]
        c_red = pal[4]
        c_orange = pal[5]
        c_edge_solid = pal[6]
        c_edge_dash = pal[7]
    else:
        c_grp = ["#006DB0", "#009A6A", "#D179A9", "#ECE024"]
        c_red = "#9C130D"
        c_orange = "#EAA001"
        c_edge_solid = "#696969"
        c_edge_dash = "#7D8FA0"

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        dot_cmap = plt.get_cmap(cmap_name)
    else:
        dot_cmap = LinearSegmentedColormap.from_list(
            "cell_mauve_indigo",
            [
                (0.00, "#E4D4DA"),
                (0.28, "#C6A4B4"),
                (0.55, "#927BA7"),
                (0.80, "#595591"),
                (1.00, "#2E3A78"),
            ],
        )
    return c_grp, c_red, c_orange, c_edge_solid, c_edge_dash, dot_cmap


def draw_panel_a(ax, c_red, c_orange, c_edge_solid, c_edge_dash):
    ax.set_xlim(-0.04, 1.04)
    ax.set_ylim(-0.02, 1.04)
    ax.axis("off")

    # Nodes: id -> (x, y, label, kind ['red'|'orange'], radius_data, label_offset (dx, dy), ha, va, bold)
    nodes = {
        # Top row single pairs
        "C03": (0.08, 0.96, "C03", "red", 0.011, (0.00, 0.032), "center", "bottom", False),
        "B02": (0.02, 0.85, "B02", "orange", 0.008, (0.00, -0.024), "center", "top", False),

        "A27": (0.35, 0.96, "A27", "orange", 0.010, (0.00, 0.030), "center", "bottom", False),
        "N02": (0.29, 0.85, "N02", "orange", 0.008, (0.00, -0.024), "center", "top", False),

        "T23": (0.52, 0.96, "T23", "orange", 0.010, (0.018, 0.028), "center", "bottom", False),
        "P05": (0.45, 0.87, "P05", "orange", 0.008, (0.00, -0.024), "center", "top", False),

        "D03": (0.70, 0.96, "D03", "orange", 0.010, (0.020, 0.028), "center", "bottom", False),
        "E04": (0.64, 0.86, "E04", "orange", 0.008, (0.00, -0.024), "center", "top", False),

        "S04": (0.90, 0.94, "S04", "orange", 0.010, (0.020, 0.028), "center", "bottom", False),
        "U01": (0.83, 0.82, "U01", "orange", 0.008, (0.00, -0.024), "center", "top", False),

        "C59": (0.71, 0.79, "C59", "orange", 0.010, (0.030, 0.014), "left", "center", False),
        "G68": (0.66, 0.71, "G68", "orange", 0.008, (-0.015, -0.022), "center", "top", False),

        # T06 cluster
        "T06": (0.14, 0.74, "T06", "orange", 0.022, (0.030, 0.004), "left", "center", False),
        "Q05": (0.15, 0.86, "Q05", "orange", 0.008, (0.00, 0.022), "center", "bottom", False),
        "Z03": (0.05, 0.65, "Z03", "orange", 0.008, (-0.012, -0.020), "center", "top", False),
        "Z81": (0.20, 0.67, "Z81", "red", 0.008, (0.018, -0.018), "left", "top", False),

        # P02 cluster
        "P02": (0.42, 0.70, "P02", "orange", 0.033, (0.038, -0.018), "left", "top", False),
        "R02": (0.40, 0.81, "R02", "orange", 0.008, (0.00, 0.022), "center", "bottom", False),
        "Y02": (0.47, 0.77, "Y02", "orange", 0.008, (0.018, 0.012), "left", "bottom", False),
        "L01": (0.33, 0.70, "L01", "orange", 0.008, (-0.018, 0.005), "right", "center", False),
        "C11": (0.48, 0.71, "C11", "orange", 0.008, (0.020, 0.005), "left", "center", False),
        "Z30": (0.37, 0.61, "Z30", "orange", 0.008, (-0.016, -0.014), "right", "top", False),
        "S23": (0.42, 0.59, "S23", "orange", 0.008, (0.008, -0.020), "center", "top", False),

        # M08 + S08 cluster
        "M08": (0.75, 0.59, "M08", "orange", 0.027, (0.032, -0.004), "left", "center", False),
        "P03": (0.77, 0.67, "P03", "red", 0.008, (0.018, 0.00), "left", "center", False),
        "S08": (0.77, 0.74, "S08", "orange", 0.008, (0.00, 0.022), "center", "bottom", True),
        "H07": (0.70, 0.62, "H07", "orange", 0.008, (-0.018, 0.008), "right", "center", False),
        "F03": (0.69, 0.52, "F03", "orange", 0.008, (-0.012, -0.020), "center", "top", False),
        "R03": (0.78, 0.51, "R03", "orange", 0.008, (0.008, -0.020), "center", "top", False),

        # T01 cluster
        "T01": (0.93, 0.49, "T01", "orange", 0.017, (0.026, -0.004), "left", "center", False),
        "C09": (0.94, 0.59, "C09", "orange", 0.008, (-0.008, 0.022), "center", "bottom", False),
        "S16": (0.92, 0.42, "S16", "orange", 0.008, (0.016, -0.012), "left", "center", False),

        # C01 cluster
        "C01": (0.14, 0.51, "C01", "orange", 0.035, (0.042, 0.005), "left", "center", False),
        "I23": (0.15, 0.61, "I23", "orange", 0.008, (0.006, 0.020), "center", "bottom", False),
        "P11": (0.20, 0.58, "P11", "orange", 0.008, (0.016, 0.016), "left", "bottom", False),
        "G07": (0.08, 0.56, "G07", "orange", 0.008, (-0.015, 0.014), "right", "bottom", False),
        "Z01": (0.03, 0.49, "Z01", "orange", 0.008, (-0.016, 0.00), "right", "center", False),
        "H0A": (0.08, 0.43, "H0A", "orange", 0.008, (-0.010, -0.020), "center", "top", False),
        "F10": (0.15, 0.41, "F10", "red", 0.008, (0.00, -0.020), "center", "top", False),
        "Z21": (0.21, 0.46, "Z21", "orange", 0.008, (0.018, -0.010), "left", "top", False),

        # Central super-component: F105, S27, A23
        "F105": (0.48, 0.48, "F105", "red", 0.030, (0.036, 0.006), "left", "center", False),
        "C08": (0.43, 0.55, "C08", "orange", 0.008, (-0.016, 0.014), "right", "bottom", False),
        "P09": (0.52, 0.55, "P09", "orange", 0.008, (0.014, 0.014), "left", "bottom", False),
        "A05": (0.37, 0.51, "A05", "orange", 0.008, (-0.018, 0.006), "right", "center", False),
        "L86": (0.36, 0.44, "L86", "orange", 0.008, (-0.018, 0.00), "right", "center", False),

        "H03": (0.42, 0.39, "H03", "orange", 0.012, (-0.022, 0.004), "right", "center", False),
        "I01": (0.49, 0.37, "I01", "orange", 0.012, (0.005, -0.022), "center", "top", False),

        "S27": (0.57, 0.38, "S27", "orange", 0.027, (0.035, -0.004), "left", "center", True),
        "Z90": (0.61, 0.46, "Z90", "orange", 0.008, (0.016, 0.004), "left", "center", False),
        "A01": (0.65, 0.42, "A01", "orange", 0.008, (0.018, 0.00), "left", "center", False),
        "C02": (0.62, 0.31, "C02", "orange", 0.008, (0.005, -0.022), "center", "top", False),

        "A23": (0.43, 0.29, "A23", "orange", 0.032, (0.035, 0.004), "left", "center", False),
        "G84": (0.36, 0.35, "G84", "orange", 0.008, (-0.016, 0.004), "right", "center", False),
        "P04": (0.33, 0.29, "P04", "orange", 0.008, (-0.018, 0.00), "right", "center", False),
        "S14": (0.37, 0.22, "S14", "orange", 0.008, (-0.015, -0.012), "right", "top", False),
        "P06": (0.41, 0.19, "P06", "orange", 0.008, (-0.012, -0.020), "right", "top", False),
        "A03": (0.46, 0.19, "A03", "orange", 0.008, (0.014, -0.012), "left", "center", False),
        "T04": (0.50, 0.25, "T04", "orange", 0.008, (0.016, -0.012), "left", "top", False),

        # Left lower components
        "N07": (0.16, 0.26, "N07", "red", 0.014, (-0.024, 0.00), "right", "center", False),
        "E02": (0.17, 0.34, "E02", "orange", 0.008, (0.018, 0.00), "left", "center", False),
        "C19": (0.20, 0.18, "C19", "orange", 0.008, (0.00, -0.022), "center", "top", False),

        "T13": (0.04, 0.31, "T13", "orange", 0.009, (0.016, 0.008), "left", "center", False),
        "P10": (0.01, 0.23, "P10", "red", 0.008, (0.00, -0.022), "center", "top", False),

        # Bottom-right components above legend
        "C16": (0.81, 0.26, "C16", "orange", 0.016, (0.024, 0.00), "left", "center", False),
        "D10": (0.82, 0.34, "D10", "orange", 0.008, (0.014, 0.008), "left", "center", False),
        "S10": (0.80, 0.19, "S10", "orange", 0.008, (0.014, -0.006), "left", "center", False),

        "R10": (0.65, 0.13, "R10", "orange", 0.016, (0.024, 0.00), "left", "center", False),
        "H11": (0.66, 0.20, "H11", "orange", 0.008, (0.016, 0.004), "left", "center", False),
        "C17": (0.62, 0.06, "C17", "orange", 0.008, (0.016, -0.008), "left", "center", False),

        # Bottom row small components
        "G10": (0.52, 0.06, "G10", "orange", 0.014, (0.00, -0.026), "center", "top", False),
        "C07": (0.48, 0.11, "C07", "orange", 0.008, (-0.018, 0.00), "right", "center", False),

        "S04b": (0.29, 0.06, "S04", "orange", 0.009, (0.018, 0.00), "left", "center", False),
        "C61": (0.23, 0.09, "C61", "orange", 0.008, (0.00, 0.022), "center", "bottom", False),

        "M03": (0.11, 0.05, "M03", "orange", 0.009, (0.018, 0.00), "left", "center", False),
        "B07": (0.04, 0.09, "B07", "orange", 0.008, (0.00, 0.022), "center", "bottom", False),
    }

    # Edges: (src, dst, style ['solid'|'dash'])
    edges = [
        ("B02", "C03", "solid"),
        ("N02", "A27", "solid"),
        ("P05", "T23", "solid"),
        ("E04", "D03", "solid"),
        ("U01", "S04", "solid"),
        ("G68", "C59", "dash"),

        ("Q05", "T06", "dash"),
        ("Z03", "T06", "dash"),
        ("Z81", "T06", "solid"),

        ("R02", "P02", "solid"),
        ("Y02", "P02", "solid"),
        ("L01", "P02", "solid"),
        ("C11", "P02", "dash"),
        ("Z30", "P02", "dash"),
        ("S23", "P02", "dash"),

        ("S08", "P03", "dash"),
        ("P03", "M08", "solid"),
        ("H07", "M08", "solid"),
        ("F03", "M08", "solid"),
        ("R03", "M08", "solid"),

        ("C09", "T01", "dash"),
        ("S16", "T01", "dash"),

        ("I23", "C01", "dash"),
        ("P11", "C01", "solid"),
        ("G07", "C01", "solid"),
        ("Z01", "C01", "solid"),
        ("H0A", "C01", "solid"),
        ("F10", "C01", "solid"),
        ("Z21", "C01", "solid"),

        ("C08", "F105", "solid"),
        ("P09", "F105", "solid"),
        ("A05", "F105", "solid"),
        ("L86", "F105", "dash"),
        ("H03", "F105", "solid"),
        ("I01", "F105", "solid"),
        ("F105", "S27", "dash"),
        ("Z90", "S27", "dash"),
        ("A01", "S27", "solid"),
        ("C02", "S27", "dash"),
        ("I01", "S27", "solid"),
        ("H03", "A23", "solid"),
        ("I01", "A23", "solid"),
        ("G84", "A23", "dash"),
        ("P04", "A23", "solid"),
        ("S14", "A23", "solid"),
        ("P06", "A23", "dash"),
        ("A03", "A23", "dash"),
        ("T04", "A23", "solid"),

        ("E02", "N07", "dash"),
        ("C19", "N07", "solid"),
        ("P10", "T13", "dash"),

        ("D10", "C16", "dash"),
        ("S10", "C16", "dash"),
        ("H11", "R10", "dash"),
        ("C17", "R10", "dash"),

        ("C07", "G10", "solid"),
        ("C61", "S04b", "dash"),
        ("B07", "M03", "solid"),
    ]

    # Draw edges first so nodes overlay cleanly
    for src, dst, style in edges:
        x1, y1, _, _, r1, *_ = nodes[src]
        x2, y2, _, _, r2, *_ = nodes[dst]
        dx, dy = x2 - x1, y2 - y1
        dist = float(np.hypot(dx, dy))
        if dist < 1e-6:
            continue
        ux, uy = dx / dist, dy / dist
        sx, sy = x1 + ux * (r1 + 0.002), y1 + uy * (r1 + 0.002)
        ex, ey = x2 - ux * (r2 + 0.004), y2 - uy * (r2 + 0.004)
        color = c_edge_solid if style == "solid" else c_edge_dash
        ls = "-" if style == "solid" else (0, (3.2, 2.2))
        arrow = mpatches.FancyArrowPatch(
            (sx, sy), (ex, ey),
            arrowstyle="-|>,head_length=4.0,head_width=2.3",
            linewidth=1.15 if style == "solid" else 1.0,
            linestyle=ls,
            color=color,
            zorder=2,
            mutation_scale=1.0,
        )
        ax.add_patch(arrow)

    # Draw nodes
    for nid, (x, y, label, kind, r, (ox, oy), ha, va, is_bold) in nodes.items():
        fc = c_red if kind == "red" else c_orange
        circ = mpatches.Circle(
            (x, y), radius=r, facecolor=fc, edgecolor="white", linewidth=0.35, zorder=4
        )
        ax.add_patch(circ)
        # Bigger hubs get slightly larger labels
        if is_bold:
            fs, fw = 9.0, "bold"
        elif r >= 0.025:
            fs, fw = 8.4, "normal"
        elif r >= 0.014:
            fs, fw = 8.0, "normal"
        else:
            fs, fw = 7.4, "normal"
        ax.text(
            x + ox, y + oy, label,
            fontsize=fs, fontweight=fw, color="#1F1F1F",
            ha=ha, va=va, zorder=5,
        )

    # Legend box in bottom-right of Panel A
    leg_box = mpatches.FancyBboxPatch(
        (0.755, 0.005), 0.275, 0.165,
        boxstyle="round,pad=0.006,rounding_size=0.010",
        facecolor="#FFFFFF", edgecolor="#C0C0C0", linewidth=0.9, zorder=6,
    )
    ax.add_patch(leg_box)

    # Legend entries
    ly = [0.135, 0.098, 0.060, 0.024]
    # Solid arrow
    a1 = mpatches.FancyArrowPatch(
        (0.770, ly[0]), (0.818, ly[0]),
        arrowstyle="-|>,head_length=4.0,head_width=2.3",
        linewidth=1.3, color=c_edge_solid, zorder=7, mutation_scale=1.0,
    )
    ax.add_patch(a1)
    ax.text(0.830, ly[0], "直接关联", fontsize=8.1, color="#222222", va="center", ha="left", zorder=7)

    # Dashed arrow
    a2 = mpatches.FancyArrowPatch(
        (0.770, ly[1]), (0.818, ly[1]),
        arrowstyle="-|>,head_length=4.0,head_width=2.3",
        linewidth=1.2, linestyle=(0, (3.0, 2.0)), color=c_edge_dash, zorder=7, mutation_scale=1.0,
    )
    ax.add_patch(a2)
    ax.text(0.830, ly[1], "间接映射", fontsize=8.1, color="#222222", va="center", ha="left", zorder=7)

    # Red dot
    ax.add_patch(mpatches.Circle((0.794, ly[2]), radius=0.009, facecolor=c_red, edgecolor="none", zorder=7))
    ax.text(0.830, ly[2], "基准锚定节点", fontsize=8.1, color="#222222", va="center", ha="left", zorder=7)

    # Orange dot
    ax.add_patch(mpatches.Circle((0.794, ly[3]), radius=0.009, facecolor=c_orange, edgecolor="none", zorder=7))
    ax.text(0.830, ly[3], "特异发现节点", fontsize=8.1, color="#222222", va="center", ha="left", zorder=7)


def draw_panel_b(ax, c_grp):
    items = [
        ("S1 主导型", 37500, 0),
        ("S2 稳态型", 28288, 0),
        ("R1 协同型", 19293, 2),
        ("S3 多向型", 13509, 0),
        ("B1 细支型", 11040, 1),
        ("S4 基底型", 6697, 0),
        ("R2 调控型", 5053, 2),
        ("B2 回流型", 4144, 1),
        ("P1 支撑型", 3153, 3),
        ("S5 轻载型", 2885, 0),
        ("B3 主干型", 2230, 1),
        ("R3 瞬态型", 2028, 2),
        ("S6 缓存型", 1784, 0),
        ("R4 单核型", 1677, 2),
        ("B4 成熟型", 1513, 1),
    ]
    labels = [it[0] for it in items]
    counts = np.array([it[1] for it in items], dtype=float)
    total = counts.sum()
    freqs = counts / total * 100.0
    colors = [c_grp[it[2]] for it in items]

    x = np.arange(len(items))
    bars = ax.bar(x, freqs, width=0.72, color=colors, edgecolor="none", zorder=3)

    for b, cnt in zip(bars, counts):
        ax.text(
            b.get_x() + b.get_width() / 2.0,
            b.get_height() + 0.35,
            f"{int(cnt)}",
            ha="center", va="bottom",
            fontsize=6.4, color="#222222",
        )

    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=90, ha="center", va="top", fontsize=7.4, color="#222222")
    ax.set_ylabel("簇群占比 (%)", fontsize=10.0, color="#1F1F1F", labelpad=5)
    ax.set_xlabel("簇群类别", fontsize=10.0, color="#1F1F1F", labelpad=5)
    ax.set_yticks([0, 5, 10, 15, 20, 25])
    ax.set_ylim(0, 28.6)
    ax.set_xlim(-0.75, len(items) - 0.25)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.9)
    ax.spines["bottom"].set_linewidth(0.9)
    ax.tick_params(axis="both", length=3.5, width=0.8, labelsize=8.0, color="#222222")

    grp_names = ["表层簇群", "边界簇群", "响应簇群", "支撑簇群"]
    handles = [
        mpatches.Patch(facecolor=c_grp[i], edgecolor="none", label=grp_names[i])
        for i in range(4)
    ]
    leg = ax.legend(
        handles=handles,
        loc="upper right",
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#C8C8C8",
        fontsize=8.2,
        handlelength=1.15,
        handleheight=1.15,
        borderpad=0.6,
        labelspacing=0.45,
        bbox_to_anchor=(0.99, 0.99),
    )
    leg.get_frame().set_linewidth(0.9)


def build_panel_c_data():
    rows = [
        "A27", "A23", "C59", "C16", "C03", "C01", "D03", "F105", "G10", "M03",
        "M08", "N07", "P02", "R10", "S08", "S27", "S04", "T06", "T13", "T23",
    ]
    # 24 columns grouped: 7 + 6 + 7 + 4
    cols = [
        "表层-基底", "表层-多向", "表层-稳态", "表层-主导", "表层-缓存", "表层-轻载", "表层-稀疏",
        "边界-细支", "边界-主干", "边界-成熟", "边界-回流", "边界-分化", "边界-增扩",
        "响应-协同", "响应-调控", "响应-聚合", "响应-单核", "响应-驻留", "响应-瞬态", "响应-传感",
        "支撑-基础", "支撑-应激", "支撑-强化", "支撑-特化",
    ]
    groups = [
        (0, 6, "表层簇群", 0),
        (7, 12, "边界簇群", 1),
        (13, 19, "响应簇群", 2),
        (20, 23, "支撑簇群", 3),
    ]

    rng = np.random.default_rng(2026)
    n_r, n_c = len(rows), len(cols)
    # Default low baseline matching the sparse dots in the reference
    pct = rng.uniform(1.0, 5.5, size=(n_r, n_c))
    expr = rng.uniform(-0.8, 0.25, size=(n_r, n_c))

    def boost(r_idx, c_idx, p_val, e_val):
        pct[r_idx, c_idx] = p_val
        expr[r_idx, c_idx] = e_val

    # Row 0: A27
    for c, p, e in [(0, 6, 0.2), (1, 10, 0.8), (3, 7, 0.3), (6, 16, 1.5), (10, 6, 0.6), (11, 11, 1.2), (12, 14, 1.7), (19, 13, 1.3)]:
        boost(0, c, p, e)
    # Row 1: A23
    for c, p, e in [(1, 12, 0.8), (3, 7, 0.3), (4, 17, 1.2), (6, 28, 1.6), (14, 19, 1.4), (15, 17, 1.2), (18, 8, 0.6), (19, 8, 0.5)]:
        boost(1, c, p, e)
    # Row 2: C59 (iconic horizontal band!)
    c59_vals = [
        (0, 34, 0.6), (1, 74, 1.0), (2, 29, 0.1), (3, 46, 0.3), (4, 52, 0.5), (5, 36, 0.2), (6, 56, 0.6),
        (7, 42, 0.8), (8, 52, 0.7), (9, 76, 1.0), (10, 79, 1.1), (11, 44, 0.6), (12, 86, 1.2),
        (13, 28, -0.3), (14, 7, -0.9), (15, 4, -1.0), (16, 10, -0.7), (17, 11, -0.8), (18, 8, -0.8), (19, 12, -0.6),
        (20, 38, 0.3), (21, 59, 0.6), (22, 42, 0.4), (23, 40, 0.5),
    ]
    for c, p, e in c59_vals:
        boost(2, c, p, e)
    # Row 3: C16
    for c, p, e in [(0, 6, 0.4), (1, 26, 2.0), (3, 8, 0.6), (6, 16, 1.7), (12, 11, 1.2)]:
        boost(3, c, p, e)
    # Row 4: C03
    for c, p, e in [(1, 8, 1.1), (6, 10, 1.3), (12, 7, 0.8)]:
        boost(4, c, p, e)
    # Row 5: C01
    for c, p, e in [(1, 8, 0.6), (3, 14, 1.4), (6, 14, 1.2), (13, 18, 1.3), (14, 14, 1.4), (17, 12, 1.2), (18, 14, 1.5), (19, 10, 1.0)]:
        boost(5, c, p, e)
    # Row 6: D03
    for c, p, e in [(1, 11, 1.0), (3, 9, 0.8), (6, 15, 1.4), (11, 7, 0.7), (12, 12, 1.1), (20, 7, 0.4)]:
        boost(6, c, p, e)
    # Row 7: F105
    for c, p, e in [(0, 8, 0.3), (1, 19, 0.7), (2, 14, 0.5), (3, 25, 1.0), (5, 9, 0.3), (6, 22, 1.4), (12, 14, 0.9), (13, 8, 0.3), (20, 8, 0.2)]:
        boost(7, c, p, e)
    # Row 8: G10
    for c, p, e in [(0, 9, 0.4), (1, 11, 0.7), (2, 8, 0.3), (3, 9, 0.5), (6, 13, 1.2), (11, 7, 0.6), (12, 11, 1.0), (13, 9, 0.6)]:
        boost(8, c, p, e)
    # Row 9: M03
    for c, p, e in [(1, 8, 0.9), (6, 11, 1.3), (12, 6, 0.6)]:
        boost(9, c, p, e)
    # Row 10: M08
    for c, p, e in [(6, 7, 0.7), (13, 8, 0.9), (15, 15, 1.7), (16, 12, 1.5), (19, 19, 1.6)]:
        boost(10, c, p, e)
    # Row 11: N07
    for c, p, e in [(5, 29, 1.8), (6, 13, 1.0), (13, 18, 1.2), (16, 14, 1.2), (19, 21, 1.5)]:
        boost(11, c, p, e)
    # Row 12: P02 (broad visible row)
    for c in range(n_c):
        pct[12, c] = rng.uniform(7.5, 14.5)
        expr[12, c] = rng.uniform(0.1, 0.85)
    for c, p, e in [(1, 18, 1.0), (3, 16, 0.8), (6, 28, 1.6), (12, 20, 1.1), (13, 15, 0.8), (19, 19, 1.1), (21, 15, 0.9), (22, 17, 1.0), (23, 16, 0.9)]:
        boost(12, c, p, e)
    # Row 13: R10 (big dark dot at col 2!)
    for c, p, e in [(1, 8, 0.7), (2, 46, 2.2), (3, 14, 1.2), (6, 9, 0.9)]:
        boost(13, c, p, e)
    # Row 14: S08 (bold! big dark dots at col 3 and col 13)
    for c, p, e in [(3, 41, 2.1), (6, 23, 1.5), (12, 10, 0.8), (13, 39, 2.0), (20, 8, 0.3), (22, 7, 0.2)]:
        boost(14, c, p, e)
    # Row 15: S27 (bold!)
    for c, p, e in [(3, 21, 1.7), (6, 11, 1.0), (9, 16, 1.8), (11, 18, 1.9), (12, 21, 1.8), (13, 16, 1.2)]:
        boost(15, c, p, e)
    # Row 16: S04
    for c, p, e in [(1, 11, 0.7), (3, 12, 0.6), (6, 17, 1.3), (9, 9, 0.6), (11, 14, 1.1), (12, 18, 1.5), (20, 10, 0.5), (21, 11, 0.6), (22, 12, 0.7), (23, 10, 0.6)]:
        boost(16, c, p, e)
    # Row 17: T06
    for c, p, e in [(1, 8, 0.7), (6, 12, 1.3), (12, 10, 1.0), (19, 8, 0.7)]:
        boost(17, c, p, e)
    # Row 18: T13
    for c, p, e in [(1, 26, 1.8), (6, 9, 0.8), (12, 24, 1.8)]:
        boost(18, c, p, e)
    # Row 19: T23
    for c, p, e in [(6, 7, 0.6), (12, 7, 0.6), (19, 14, 1.6)]:
        boost(19, c, p, e)

    return rows, cols, groups, pct, expr


def draw_panel_c(ax, c_grp, dot_cmap, fig):
    rows, cols, groups, pct, expr = build_panel_c_data()
    n_r, n_c = len(rows), len(cols)
    norm = Normalize(vmin=-1.2, vmax=2.2)

    # Marker area scaling matching reference: 0 -> ~1, 20 -> ~40, 40 -> ~85, 60 -> ~140, 80 -> ~200
    def pct_to_size(p):
        return 1.5 + 2.4 * np.power(np.clip(p, 0, 100), 1.0)

    xs, ys = np.meshgrid(np.arange(n_c), np.arange(n_r))
    ax.scatter(
        xs.ravel(),
        ys.ravel(),
        s=pct_to_size(pct.ravel()),
        c=expr.ravel(),
        cmap=dot_cmap,
        norm=norm,
        edgecolors="none",
        zorder=3,
    )

    ax.set_xlim(-0.8, n_c - 0.2)
    ax.set_ylim(n_r - 0.35, -0.85)  # row 0 at top

    ax.set_xticks(np.arange(n_c))
    ax.set_xticklabels(cols, rotation=90, ha="center", va="top", fontsize=7.8, color="#1F1F1F")
    ax.set_yticks(np.arange(n_r))
    yt_labels = ax.set_yticklabels(rows, fontsize=8.6, color="#1F1F1F")
    for lbl, name in zip(yt_labels, rows):
        if name in ("S08", "S27"):
            lbl.set_fontweight("bold")
        else:
            lbl.set_fontstyle("italic")

    ax.set_ylabel("核心关联指标", fontsize=10.5, color="#1F1F1F", labelpad=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.9)
    ax.spines["bottom"].set_linewidth(0.9)
    ax.tick_params(axis="both", length=3.5, width=0.8, color="#222222")

    # Top colored group bars + titles above Panel C
    for c0, c1, title, gi in groups:
        bar_rect = mpatches.Rectangle(
            (c0 - 0.36, -1.60),
            (c1 - c0) + 0.72,
            0.46,
            facecolor=c_grp[gi],
            edgecolor="none",
            clip_on=False,
            zorder=4,
        )
        ax.add_patch(bar_rect)
        ax.text(
            (c0 + c1) / 2.0,
            -1.92,
            title,
            ha="center", va="bottom",
            fontsize=9.8, fontweight="normal", color="#1F1F1F",
            clip_on=False,
        )

    # Right-side legends: Colorbar + Size legend
    pos = ax.get_position()
    leg_x = pos.x1 + 0.025

    # Colorbar
    cbar_h = pos.height * 0.23
    cbar_y = pos.y0 + pos.height * 0.50
    cax = fig.add_axes([leg_x, cbar_y, 0.017, cbar_h])
    sm = plt.cm.ScalarMappable(cmap=dot_cmap, norm=norm)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax)
    cb.outline.set_visible(False)
    cb.set_ticks([-1, 0, 1, 2])
    cb.ax.tick_params(labelsize=8.0, length=2.5, width=0.7, color="#333333")
    fig.text(leg_x, cbar_y + cbar_h + 0.014, "均值强度", fontsize=8.8, color="#1F1F1F", ha="left", va="bottom")

    # Size legend
    sz_vals = [0, 20, 40, 60, 80]
    sz_handles = [
        Line2D(
            [0], [0],
            marker="o", color="none",
            markerfacecolor="#111111", markeredgecolor="none",
            markersize=float(np.sqrt(pct_to_size(v))),
            label=str(v),
        )
        for v in sz_vals
    ]
    sz_leg = fig.legend(
        handles=sz_handles,
        title="覆盖比例 (%)",
        title_fontsize=8.8,
        fontsize=8.0,
        loc="upper left",
        bbox_to_anchor=(leg_x - 0.008, pos.y0 + pos.height * 0.42),
        frameon=False,
        labelspacing=0.65,
        handletextpad=0.6,
        borderaxespad=0.0,
    )
    sz_leg._legend_box.align = "left"


def main():
    c_grp, c_red, c_orange, c_edge_solid, c_edge_dash, dot_cmap = resolve_colors()

    # Exact aspect ratio of reference (3333 x 3677 -> AR = 0.9064)
    fig = plt.figure(figsize=(10.8, 11.91), facecolor="#FFFFFF")

    # Precise manual panel layout matching reference geometry
    ax_a = fig.add_axes([0.025, 0.525, 0.555, 0.440])
    ax_b = fig.add_axes([0.648, 0.600, 0.328, 0.362])
    ax_c = fig.add_axes([0.095, 0.105, 0.750, 0.355])

    draw_panel_a(ax_a, c_red, c_orange, c_edge_solid, c_edge_dash)
    draw_panel_b(ax_b, c_grp)
    draw_panel_c(ax_c, c_grp, dot_cmap, fig)

    # Panel labels A, B, C
    fig.text(0.015, 0.972, "A", fontsize=14.5, fontweight="bold", color="#111111", ha="left", va="top")
    fig.text(0.592, 0.972, "B", fontsize=14.5, fontweight="bold", color="#111111", ha="left", va="top")
    fig.text(0.015, 0.502, "C", fontsize=14.5, fontweight="bold", color="#111111", ha="left", va="top")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
