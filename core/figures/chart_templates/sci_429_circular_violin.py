import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.path import Path as MplPath
import matplotlib.colors as mcolors
import numpy as np
from scipy.stats import gaussian_kde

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


def _lighten(hex_color: str, factor: float) -> str:
    """Blend hex_color with white (factor > 0) or black (factor < 0)."""
    r, g, b = mcolors.to_rgb(hex_color)
    if factor >= 0:
        r = r + (1.0 - r) * factor
        g = g + (1.0 - g) * factor
        b = b + (1.0 - b) * factor
    else:
        f = 1.0 + factor
        r, g, b = r * f, g * f, b * f
    return mcolors.to_hex((np.clip(r, 0, 1), np.clip(g, 0, 1), np.clip(b, 0, 1)))


def _resolve_colors():
    """Return exact reference colors by default, or themed colors when env vars are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    has_recolor = bool(pal_env or custom_env or cmap_env)

    if not has_recolor:
        return {
            "a_gray": "#D9D9D9",
            "a_purple": "#BFBBDC",
            "inner": {
                "soft": "#F6968A",
                "bone": "#B8BCDA",
                "brain": "#B892C3",
                "germ": "#8EB4CE",
                "kidney": "#7EC8BE",
                "liver": "#B6DA7D",
                "lymph": "#CBE4CC",
                "nerve": "#F5F2B1",
                "eye": "#F8B984",
            },
            "outer_override": {
                # Exact graded hues matching reference image
                "外围子簇-其他 (n=2)": "#FBD6AC",
                "成像子簇 (n=7)": "#F8B984",
                "A型结构簇 (n=3)": "#FAF1EA",
                "连接子簇 (n=1)": "#FCE5DF",
                "B型结构簇 (n=4)": "#F9C5BF",
                "支撑簇-E (n=12)": "#E8E8F1",
                "承重簇-O (n=11)": "#C3C3DC",
                "异态复合簇 (n=2)": "#F3ECF6",
                "脉络子簇 (n=1)": "#EDE2F2",
                "弥散簇-II型 (n=1)": "#E9D9EE",
                "中线偏移簇 (n=8)": "#E1CBE7",
                "通道壁簇 (n=4)": "#D9BEE2",
                "耦合节点簇 (n=6)": "#D1B0DC",
                "高阶离散簇-IV型 (n=3)": "#C8A3D5",
                "中心聚合簇 (n=19)": "#C097CF",
                "外膜包覆簇 (n=5)": "#BC8FCB",
                "通路簇-1型 (n=3)": "#C8A0D2",
                "通路簇-2型 (n=1)": "#D0ACD9",
                "其他基础簇 (n=4)": "#D8B9DF",
                "主干稳态簇-I型 (n=26)": "#B892C3",
                "源态簇-A (n=1)": "#A7C4D8",
                "源态簇-B (n=1)": "#8AB0CA",
                "复合源簇 (n=2)": "#719DBC",
                "滤波主力簇 (n=18)": "#7EC8BE",
                "初级调度簇 (n=1)": "#CCE4A3",
                "高频调度簇 (n=3)": "#B6DA7D",
                "异常调度簇 (n=2)": "#9FC962",
                "重型中继簇-A+ (n=1)": "#E6F2E5",
                "中继簇-B (n=1)": "#DCECD9",
                "突发中继簇 (n=1)": "#D1E7CF",
                "主干中继簇 (n=13)": "#CBE4CC",
                "边缘中继簇-T (n=1)": "#B4DAB6",
                "高速中继簇-T (n=3)": "#9FD1A2",
                "边缘核心簇 (n=20)": "#F5F2BE",
            },
            "violins": [
                "#F8B984",  # 0 成像子簇
                "#6A4B9F",  # 1 脉络子簇 (single dot)
                "#F5F2B1",  # 2 边缘核心簇
                "#A9D697",  # 3 通道壁簇
                "#7EC8BE",  # 4 过滤单元簇
                "#F6968A",  # 5 柔性构件簇
                "#8AB0CA",  # 6 基础源态簇
                "#F49D9C",  # 7 耦合与混合簇
                "#D5D6D8",  # 8 核心基础簇
                "#B0D676",  # 9 调度单元簇
                "#C2B0D4",  # 10 主干稳态簇
                "#F4C5DD",  # 11 弥散与离散簇
                "#A2CBE0",  # 12 外膜包覆簇
                "#C83E3B",  # 13 罕见异常簇 (2 dots)
                "#B7B6D7",  # 14 主干架构簇
                "#C7E3C6",  # 15 通信中继簇
            ],
            "a_edge": "#666666",
            "recolor": False,
        }

    # Theme recolor mode
    pal = list(get_palette("auto"))
    if len(pal) < 9:
        pal = (pal * 3)[:9]
    cmap = plt.get_cmap(cmap_env if cmap_env else "viridis")

    keys = ["soft", "bone", "brain", "germ", "kidney", "liver", "lymph", "nerve", "eye"]
    inner = {}
    for i, k in enumerate(keys):
        if cmap_env and i % 2 == 1:
            inner[k] = mcolors.to_hex(cmap(0.15 + 0.72 * i / (len(keys) - 1)))
        else:
            inner[k] = pal[i % len(pal)]

    violins = [
        mcolors.to_hex(cmap(0.08 + 0.84 * i / 15.0)) if (cmap_env and i % 2 == 0) else pal[i % len(pal)]
        for i in range(16)
    ]
    return {
        "a_gray": pal[1 % len(pal)],
        "a_purple": pal[0 % len(pal)],
        "inner": inner,
        "outer_override": None,
        "violins": violins,
        "a_edge": "#444444",
        "recolor": True,
    }


def _draw_panel_b_icon(ax, kind: str, cx: float, cy: float, size: float, color: str = "#FFFFFF"):
    """Draw clean domain-neutral geometric white silhouettes inside sunburst inner wedges."""
    s = size
    if kind == "bone":
        # Structural X-truss / double-capped beam
        for ang in (36, -36):
            rad = np.deg2rad(ang)
            ca, sa = np.cos(rad), np.sin(rad)
            dx, dy = 0.78 * s * ca, 0.78 * s * sa
            ax.plot([cx - dx, cx + dx], [cy - dy, cy + dy], color=color, lw=7.0, solid_capstyle="round", zorder=6)
            for end in (-1, 1):
                ex, ey = cx + end * dx, cy + end * dy
                nx, ny = -sa * 0.22 * s, ca * 0.22 * s
                for side in (-1, 1):
                    ax.add_patch(mpatches.Circle((ex + side * nx, ey + side * ny), 0.20 * s, fc=color, ec="none", zorder=6))
    elif kind == "brain":
        # Multi-lobed symmetric central core labyrinth
        lobes = [
            (-0.55, 0.35, 0.42), (-0.15, 0.52, 0.45), (0.32, 0.48, 0.42), (0.68, 0.22, 0.38),
            (-0.72, -0.05, 0.38), (-0.30, 0.05, 0.46), (0.18, 0.05, 0.46), (0.62, -0.15, 0.38),
            (-0.42, -0.35, 0.38), (0.02, -0.32, 0.40), (0.42, -0.45, 0.34),
        ]
        for lx, ly, lr in lobes:
            ax.add_patch(mpatches.Circle((cx + lx * s, cy + ly * s), lr * s, fc=color, ec="none", zorder=6))
        # Subtle base stem
        stem = mpatches.FancyBboxPatch(
            (cx + 0.08 * s, cy - 0.92 * s), 0.24 * s, 0.45 * s,
            boxstyle="round,pad=0.04", fc=color, ec="none", zorder=6,
        )
        t = matplotlib.transforms.Affine2D().rotate_deg_around(cx + 0.2 * s, cy - 0.65 * s, -22) + ax.transData
        stem.set_transform(t)
        ax.add_patch(stem)
        # Carve delicate internal circuit curves matching reference silhouette texture
        bg = ax._bg_brain_color
        curves = [
            [(-0.75, 0.08), (-0.35, 0.22), (0.05, 0.14), (0.48, 0.32)],
            [(-0.55, -0.25), (-0.15, -0.12), (0.25, -0.22), (0.65, -0.05)],
            [(-0.18, 0.62), (-0.08, 0.28), (-0.28, -0.02)],
            [(0.32, 0.56), (0.26, 0.22), (0.44, -0.08)],
            [(0.06, -0.16), (0.08, -0.52)],
        ]
        for pts in curves:
            xs = [cx + p[0] * s for p in pts]
            ys = [cy + p[1] * s for p in pts]
            ax.plot(xs, ys, color=bg, lw=2.3, solid_capstyle="round", solid_joinstyle="round", zorder=7)
    elif kind == "kidney":
        # Twin symmetric bean-shaped filter units
        for side in (-1, 1):
            ex, ey = cx + side * 0.48 * s, cy + 0.02 * s
            e = mpatches.Ellipse((ex, ey), 0.52 * s, 0.86 * s, angle=side * -14, fc=color, ec="none", zorder=6)
            ax.add_patch(e)
            bg = ax._bg_kidney_color
            ax.add_patch(mpatches.Ellipse((ex - side * 0.16 * s, ey - 0.02 * s), 0.22 * s, 0.30 * s, fc=bg, ec="none", zorder=7))
            ax.plot(
                [ex - side * 0.12 * s, cx + side * 0.12 * s, cx + side * 0.12 * s],
                [ey - 0.05 * s, ey - 0.20 * s, ey - 0.88 * s],
                color=color, lw=2.4, solid_capstyle="round", zorder=8,
            )
    elif kind == "liver":
        # Sleek dual-lobe wedge silhouette
        verts = [
            (cx - 0.90 * s, cy - 0.38 * s),
            (cx - 0.30 * s, cy + 0.32 * s),
            (cx + 0.88 * s, cy + 0.38 * s),
            (cx + 0.80 * s, cy + 0.02 * s),
            (cx + 0.28 * s, cy - 0.18 * s),
            (cx - 0.22 * s, cy - 0.48 * s),
        ]
        codes = [MplPath.MOVETO, MplPath.CURVE3, MplPath.CURVE3, MplPath.CURVE3, MplPath.CURVE3, MplPath.CLOSEPOLY]
        p = mpatches.PathPatch(MplPath(verts, codes), fc=color, ec="none", zorder=6)
        ax.add_patch(p)
        ax.plot([cx - 0.10 * s, cx + 0.14 * s], [cy - 0.38 * s, cy + 0.26 * s], color=ax._bg_liver_color, lw=1.8, zorder=7)
    elif kind == "lymph":
        # Branching relay tree topology
        pts = [
            ((0.0, -0.78), (0.0, 0.15)),
            ((0.0, -0.25), (-0.52, 0.38)),
            ((0.0, -0.10), (0.50, 0.42)),
            ((0.0, 0.15), (-0.18, 0.72)),
            ((0.0, 0.15), (0.22, 0.72)),
            ((-0.26, 0.06), (-0.64, -0.05)),
            ((0.25, 0.14), (0.64, 0.06)),
        ]
        for (x1, y1), (x2, y2) in pts:
            ax.plot([cx + x1 * s, cx + x2 * s], [cy + y1 * s, cy + y2 * s], color=color, lw=2.3, solid_capstyle="round", zorder=6)
        for nx, ny, nr in [(0.0, -0.35, 0.14), (-0.42, 0.28, 0.12), (0.38, 0.30, 0.12), (-0.10, 0.48, 0.13), (0.52, 0.08, 0.10), (-0.50, -0.02, 0.10)]:
            ax.add_patch(mpatches.Circle((cx + nx * s, cy + ny * s), nr * s, fc=color, ec="none", zorder=7))
    elif kind == "nerve":
        # Star-hub peripheral node icon
        hub_x, hub_y = cx - 0.18 * s, cy + 0.16 * s
        rays = [
            (-0.78, 0.45), (-0.30, 0.78), (0.18, 0.65),
            (-0.82, -0.05), (-0.48, -0.45), (0.10, -0.15),
        ]
        for rx, ry in rays:
            ax.plot([hub_x, cx + rx * s], [hub_y, cy + ry * s], color=color, lw=2.1, solid_capstyle="round", zorder=6)
        ax.add_patch(mpatches.Circle((hub_x, hub_y), 0.24 * s, fc=color, ec="none", zorder=7))
        # Axon tail
        ax.plot(
            [hub_x + 0.12 * s, cx + 0.28 * s, cx + 0.56 * s, cx + 0.78 * s],
            [hub_y - 0.12 * s, cy - 0.24 * s, cy - 0.54 * s, cy - 0.78 * s],
            color=color, lw=3.0, solid_capstyle="round", zorder=6,
        )
        for tx, ty in [(0.82, -0.64), (0.64, -0.84)]:
            ax.plot([cx + 0.66 * s, cx + tx * s], [cy - 0.66 * s, cy + ty * s], color=color, lw=1.8, zorder=6)
    elif kind == "eye":
        # Sleek almond aperture/lens icon
        verts = [
            (cx - 0.85 * s, cy),
            (cx, cy + 0.70 * s),
            (cx + 0.85 * s, cy),
            (cx, cy - 0.70 * s),
            (cx - 0.85 * s, cy),
        ]
        codes = [MplPath.MOVETO, MplPath.CURVE3, MplPath.CURVE3, MplPath.CURVE3, MplPath.CLOSEPOLY]
        ax.add_patch(mpatches.PathPatch(MplPath(verts, codes), fc=color, ec="none", zorder=6))
        ax.add_patch(mpatches.Circle((cx, cy), 0.27 * s, fc=ax._bg_eye_color, ec="none", zorder=7))
        ax.add_patch(mpatches.Circle((cx, cy), 0.12 * s, fc=color, ec="none", zorder=8))


def _solve_vertical_positions(targets, min_gap, y_min, y_max):
    """Push 1D label y-positions apart cleanly while preserving vertical order."""
    n = len(targets)
    if n == 0:
        return []
    pos = np.array(targets, dtype=float)
    # Forward pass (top to bottom -> descending y)
    for _ in range(18):
        for i in range(1, n):
            if pos[i - 1] - pos[i] < min_gap:
                mid = 0.5 * (pos[i - 1] + pos[i])
                pos[i - 1] = mid + 0.5 * min_gap
                pos[i] = mid - 0.5 * min_gap
        # Clamp top & bottom
        if pos[0] > y_max:
            pos[0] = y_max
            for i in range(1, n):
                if pos[i - 1] - pos[i] < min_gap:
                    pos[i] = pos[i - 1] - min_gap
        if pos[-1] < y_min:
            pos[-1] = y_min
            for i in range(n - 2, -1, -1):
                if pos[i] - pos[i + 1] < min_gap:
                    pos[i] = pos[i + 1] + min_gap
    return pos.tolist()


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    rng = np.random.default_rng(42)

    # Exact aspect ratio 3377 x 3204 = 1.054
    fig = plt.figure(figsize=(14.0, 13.28), facecolor="#FFFFFF")

    # =====================================================================
    # PANEL A: Horizontal stacked bar chart (top-left)
    # =====================================================================
    ax_a = fig.add_axes([0.042, 0.490, 0.126, 0.478])
    ax_a.set_facecolor("#FFFFFF")

    # Exact discrete counts per cycle (ages 1..18; row 0 holds the legend box)
    cycles = np.arange(1, 19)
    grp_a = np.array([11.5, 5.0, 6.0, 5.0, 4.0, 5.0, 6.0, 5.0, 1.0, 7.0, 5.0, 3.0, 5.0, 7.0, 6.0, 2.0, 4.0, 0.0])
    grp_b = np.array([8.5,  3.0, 13.0, 3.0, 11.0, 5.5, 4.5, 3.0, 5.0, 3.5, 3.0, 2.0, 6.0, 5.0, 6.0, 2.0, 2.0, 2.0])

    # Legend bar in row 0
    leg_h = 0.86
    ax_a.barh(0, 10.6, height=leg_h, color=colors["a_gray"], edgecolor=colors["a_edge"], linewidth=0.55)
    ax_a.barh(0, 9.4, left=10.6, height=leg_h, color=colors["a_purple"], edgecolor=colors["a_edge"], linewidth=0.55)
    ax_a.text(5.3, 0, "甲组", ha="center", va="center", fontsize=11.0, fontweight="bold", color="#1A1A1A")
    ax_a.text(15.3, 0, "乙组", ha="center", va="center", fontsize=11.0, fontweight="bold", color="#1A1A1A")

    ax_a.barh(cycles, grp_a, height=leg_h, color=colors["a_gray"], edgecolor=colors["a_edge"], linewidth=0.55)
    ax_a.barh(cycles, grp_b, left=grp_a, height=leg_h, color=colors["a_purple"], edgecolor=colors["a_edge"], linewidth=0.55)

    ax_a.set_xlim(0, 20.6)
    ax_a.set_ylim(18.6, -0.65)
    ax_a.xaxis.tick_top()
    ax_a.xaxis.set_label_position("top")
    ax_a.set_xticks([0, 5, 10, 15, 20])
    ax_a.set_xticklabels(["0", "5", "10", "15", "20"], fontsize=11.0)
    ax_a.set_xlabel("样本数量", fontsize=12.5, fontweight="bold", labelpad=8)
    ax_a.set_yticks(np.arange(0, 19))
    ax_a.set_yticklabels([str(i) for i in range(19)], fontsize=10.5)
    ax_a.set_ylabel("观测周期 (年)", fontsize=12.5, fontweight="bold", labelpad=8)
    ax_a.tick_params(axis="x", length=3.0, width=0.8, pad=3, color="#222222")
    ax_a.tick_params(axis="y", length=3.0, width=0.8, pad=3, color="#222222")
    for sp in ("top", "right", "bottom", "left"):
        ax_a.spines[sp].set_visible(False)

    # =====================================================================
    # PANEL B: Two-ring sunburst / nested donut chart (top-right)
    # =====================================================================
    ax_b = fig.add_axes([0.188, 0.460, 0.798, 0.525])
    ax_b.set_facecolor("#FFFFFF")
    ax_b.set_aspect("equal")
    ax_b.axis("off")

    # Inner groups and exact sub-category counts (CW from ~11:28 / 348 deg)
    # Ordered to match reference layout 1:1
    groups = [
        ("soft", "柔性\n构件", None, [
            ("A型结构簇 (n=3)", 3, "A型结构簇 (n=3)"),
            ("连接子簇 (n=1)", 1, "连接子簇 (n=1)"),
            ("B型结构簇 (n=4)", 4, "B型结构簇 (n=4)"),
        ]),
        ("bone", "主干架构", "bone", [
            ("支撑簇-E (n=12)", 12, "支撑簇-E (n=12)"),
            ("承重簇-O (n=11)", 11, "承重簇-O (n=11)"),
        ]),
        ("brain", "核心中枢", "brain", [
            ("异态复合簇 (n=2)", 2, "异态复合簇 (n=2)"),
            ("脉络子簇 (n=1)", 1, "脉络子簇 (n=1)"),
            ("弥散簇-II型 (n=1)", 1, "弥散簇-II型 (n=1)"),
            ("中线偏移簇 (n=8)", 8, "中线偏移簇\n(含基线型变异) (n=8)"),
            ("通道壁簇 (n=4)", 4, "通道壁簇 (n=4)"),
            ("耦合节点簇 (n=6)", 6, "耦合节点簇 (n=6)"),
            ("高阶离散簇-IV型 (n=3)", 3, "高阶离散簇\n(IV型) (n=3)"),
            ("中心聚合簇 (n=19)", 19, "中心聚合簇 (n=19)"),
            ("外膜包覆簇 (n=5)", 5, "外膜包覆簇 (n=5)"),
            ("通路簇-1型 (n=3)", 3, "通路簇-1型 (n=3)"),
            ("通路簇-2型 (n=1)", 1, "通路簇-2型 (n=1)"),
            ("其他基础簇 (n=4)", 4, "其他基础簇 (n=4)"),
            ("主干稳态簇-I型 (n=26)", 26, "主干稳态簇-I型 (n=26)"),
        ]),
        ("germ", "", None, [
            ("复合源簇 (n=2)", 2, "复合源簇 (n=2)"),
            ("源态簇-B (n=1)", 1, "源态簇-B (n=1)"),
            ("源态簇-A (n=1)", 1, "源态簇-A (n=1)"),
        ]),
        ("kidney", "过滤单元", "kidney", [
            ("滤波主力簇 (n=18)", 18, "滤波主力簇 (n=18)"),
        ]),
        ("liver", "调度单元", "liver", [
            ("初级调度簇 (n=1)", 1, "初级调度簇 (n=1)"),
            ("高频调度簇 (n=3)", 3, "高频调度簇 (n=3)"),
            ("异常调度簇 (n=2)", 2, "异常调度簇 (n=2)"),
        ]),
        ("lymph", "通信链路", "lymph", [
            ("重型中继簇-A+ (n=1)", 1, "重型中继簇-A+ (n=1)"),
            ("中继簇-B (n=1)", 1, "中继簇-B (n=1)"),
            ("突发中继簇 (n=1)", 1, "突发中继簇 (n=1)"),
            ("主干中继簇 (n=13)", 13, "主干中继簇 (n=13)"),
            ("边缘中继簇-T (n=1)", 1, "边缘中继簇-T (n=1)"),
            ("高速中继簇-T (n=3)", 3, "高速中继簇-T (n=3)"),
        ]),
        ("nerve", "边缘节点", "nerve", [
            ("边缘核心簇 (n=20)", 20, "边缘核心簇 (n=20)"),
        ]),
        ("eye", "感知模块", "eye", [
            ("外围子簇-其他 (n=2)", 2, "外围子簇\n其他 (n=2)"),
            ("成像子簇 (n=7)", 7, "成像子簇 (n=7)"),
        ]),
    ]

    total_n = sum(sum(sub[1] for sub in g[3]) for g in groups)  # 191
    r_hole = 0.305
    r_inner = 0.805
    r_outer = 1.000
    gap_r = 0.012

    # Start Soft tissue slightly left of 12 o'clock (90 + 15 = 105 deg in matplotlib CCW polar)
    # Wait: moving CW means subtracting degrees!
    theta_cur = 105.0
    label_items = []

    # Cache colors on ax_b for silhouette cutouts
    ax_b._bg_brain_color = colors["inner"]["brain"]
    ax_b._bg_kidney_color = colors["inner"]["kidney"]
    ax_b._bg_liver_color = colors["inner"]["liver"]
    ax_b._bg_eye_color = colors["inner"]["eye"]

    for g_key, g_label, icon_kind, subs in groups:
        g_sum = sum(sub[1] for sub in subs)
        g_span = 360.0 * g_sum / total_n
        t_start = theta_cur
        t_end = theta_cur - g_span
        t_mid = 0.5 * (t_start + t_end)
        g_color = colors["inner"][g_key]

        # Inner ring wedge
        w_in = mpatches.Wedge(
            (0, 0), r_inner, t_end, t_start, width=(r_inner - r_hole),
            fc=g_color, ec="#FFFFFF", lw=1.7, zorder=2,
        )
        ax_b.add_patch(w_in)

        # Inner text & vector icon
        rad_m = np.deg2rad(t_mid)
        if g_key == "brain":
            ax_b.text(0.55 * np.cos(rad_m) + 0.03, 0.55 * np.sin(rad_m) + 0.14, g_label,
                      ha="center", va="center", fontsize=11.0, color="#1A1A1A", zorder=9)
            _draw_panel_b_icon(ax_b, icon_kind, 0.50 * np.cos(rad_m) + 0.01, 0.50 * np.sin(rad_m) - 0.10, 0.21)
        elif g_key == "bone":
            ax_b.text(0.68 * np.cos(rad_m), 0.68 * np.sin(rad_m), g_label,
                      ha="center", va="center", fontsize=10.5, color="#1A1A1A", zorder=9)
            _draw_panel_b_icon(ax_b, icon_kind, 0.49 * np.cos(rad_m), 0.49 * np.sin(rad_m) - 0.02, 0.14)
        elif g_key == "kidney":
            ax_b.text(0.58 * np.cos(rad_m) - 0.01, 0.58 * np.sin(rad_m) - 0.08, g_label,
                      ha="center", va="center", fontsize=10.2, color="#1A1A1A", zorder=9)
            _draw_panel_b_icon(ax_b, icon_kind, 0.52 * np.cos(rad_m) + 0.05, 0.52 * np.sin(rad_m) + 0.07, 0.13)
        elif g_key == "liver":
            ax_b.text(0.58 * np.cos(rad_m) - 0.04, 0.58 * np.sin(rad_m) - 0.06, g_label,
                      ha="center", va="center", fontsize=9.8, color="#1A1A1A", zorder=9)
            _draw_panel_b_icon(ax_b, icon_kind, 0.57 * np.cos(rad_m) + 0.01, 0.57 * np.sin(rad_m) + 0.03, 0.095)
        elif g_key == "lymph":
            ax_b.text(0.57 * np.cos(rad_m) - 0.02, 0.57 * np.sin(rad_m) - 0.06, g_label,
                      ha="center", va="center", fontsize=9.8, color="#1A1A1A", zorder=9)
            _draw_panel_b_icon(ax_b, icon_kind, 0.58 * np.cos(rad_m) + 0.01, 0.58 * np.sin(rad_m) + 0.07, 0.12)
        elif g_key == "nerve":
            ax_b.text(0.57 * np.cos(rad_m), 0.57 * np.sin(rad_m) - 0.06, g_label,
                      ha="center", va="center", fontsize=9.8, color="#1A1A1A", zorder=9)
            _draw_panel_b_icon(ax_b, icon_kind, 0.56 * np.cos(rad_m) + 0.03, 0.56 * np.sin(rad_m) + 0.09, 0.115)
        elif g_key == "eye":
            ax_b.text(0.71 * np.cos(rad_m), 0.71 * np.sin(rad_m) + 0.01, g_label,
                      ha="center", va="center", fontsize=8.8, color="#1A1A1A", zorder=9)
            _draw_panel_b_icon(ax_b, icon_kind, 0.51 * np.cos(rad_m), 0.51 * np.sin(rad_m) - 0.02, 0.095)
        elif g_key == "soft":
            ax_b.text(0.67 * np.cos(rad_m), 0.67 * np.sin(rad_m), g_label,
                      ha="center", va="center", fontsize=8.8, color="#1A1A1A", linespacing=1.05, zorder=9)

        # Outer ring sub-wedges
        sub_cur = t_start
        n_sub = len(subs)
        for j, (sub_key, sub_n, sub_disp) in enumerate(subs):
            sub_span = 360.0 * sub_n / total_n
            st_start = sub_cur
            st_end = sub_cur - sub_span
            st_mid = 0.5 * (st_start + st_end)
            sub_cur = st_end

            if colors["outer_override"] is not None:
                s_color = colors["outer_override"][sub_key]
            else:
                if n_sub == 1:
                    s_color = g_color
                else:
                    # Smooth tinted gradient around inner color
                    frac = -0.18 + 0.72 * (j / max(1, n_sub - 1))
                    s_color = _lighten(g_color, frac)

            w_out = mpatches.Wedge(
                (0, 0), r_outer, st_end, st_start, width=(r_outer - r_inner - gap_r),
                fc=s_color, ec="#FFFFFF", lw=0.45 if n_sub > 1 else 0.0, zorder=2,
            )
            ax_b.add_patch(w_out)

            rad_s = np.deg2rad(st_mid)
            label_items.append({
                "key": sub_key,
                "text": sub_disp,
                "angle": st_mid,
                "ax": r_outer * np.cos(rad_s),
                "ay": r_outer * np.sin(rad_s),
                "cx": np.cos(rad_s),
                "cy": np.sin(rad_s),
            })

        theta_cur = t_end

    # White separator stroke between outer and inner groups at group boundaries
    theta_cur = 105.0
    for g_key, g_label, icon_kind, subs in groups:
        g_span = 360.0 * sum(sub[1] for sub in subs) / total_n
        rad = np.deg2rad(theta_cur)
        ax_b.plot([r_hole * np.cos(rad), r_outer * np.cos(rad)],
                  [r_hole * np.sin(rad), r_outer * np.sin(rad)],
                  color="#FFFFFF", lw=1.7, zorder=4)
        theta_cur -= g_span

    # Central white disk label
    ax_b.add_patch(mpatches.Circle((0, 0), r_hole, fc="#FFFFFF", ec="none", zorder=5))
    ax_b.text(0, 0, "样本总集", ha="center", va="center", fontsize=14.0, fontweight="bold", color="#111111", zorder=10)

    # Smart non-overlapping leader labels using explicit top/bottom key routing
    top_explicit = {
        "A型结构簇 (n=3)": (-0.36, 1.15, "right"),
        "连接子簇 (n=1)":  (-0.07, 1.24, "center"),
        "B型结构簇 (n=4)": (0.14,  1.17, "left"),
        "支撑簇-E (n=12)": (0.48,  1.09, "left"),
    }
    bot_explicit = {
        "复合源簇 (n=2)":     (-0.48, -1.10, "right"),
        "源态簇-B (n=1)":     (-0.26, -1.20, "right"),
        "源态簇-A (n=1)":     (-0.04, -1.28, "center"),
        "主干稳态簇-I型 (n=26)": (0.28, -1.11, "left"),
    }

    top_items = [d for d in label_items if d["key"] in top_explicit]
    bot_items = [d for d in label_items if d["key"] in bot_explicit]
    top_keys = set(top_explicit.keys())
    bot_keys = set(bot_explicit.keys())
    right_items = sorted([d for d in label_items if d["key"] not in top_keys and d["key"] not in bot_keys and d["ax"] >= 0],
                         key=lambda d: -d["ay"])
    left_items = sorted([d for d in label_items if d["key"] not in top_keys and d["key"] not in bot_keys and d["ax"] < 0],
                        key=lambda d: -d["ay"])

    # Plot TOP fan (Soft tissue + Ewing)
    for d in top_items:
        tx, ty, ha = top_explicit[d["key"]]
        if d["key"] == "连接子簇 (n=1)":
            ax_b.plot([d["ax"], tx], [d["ay"], ty - 0.025], color="#333333", lw=0.85, zorder=10)
        else:
            ax_b.plot([d["ax"], d["ax"] * 1.08, tx], [d["ay"], ty - 0.025, ty - 0.025],
                      color="#333333", lw=0.85, zorder=10)
        ax_b.text(tx, ty, d["text"], ha=ha, va="bottom", fontsize=9.2, color="#111111", zorder=11)

    # Plot BOTTOM fan (Pilocytic + Germ cell trio)
    for d in bot_items:
        tx, ty, ha = bot_explicit[d["key"]]
        ax_b.plot([d["ax"], d["ax"] * 1.04, tx], [d["ay"], ty + 0.025, ty + 0.025],
                  color="#333333", lw=0.85, zorder=10)
        ax_b.text(tx, ty, d["text"], ha=ha, va="top", fontsize=9.1, color="#111111", zorder=11)

    # Right side vertical solver
    r_targets = [d["ay"] * 1.10 for d in right_items]
    r_ys = _solve_vertical_positions(r_targets, min_gap=0.115, y_min=-1.04, y_max=0.98)
    for i in range(1, len(right_items)):
        extra = 0.045 if ("\n" in right_items[i - 1]["text"] or "\n" in right_items[i]["text"]) else 0.0
        if r_ys[i - 1] - r_ys[i] < 0.112 + extra:
            r_ys[i] = r_ys[i - 1] - (0.112 + extra)
    for d, ty in zip(right_items, r_ys):
        x_elbow = max(1.06, abs(d["ax"]) + 0.09) if abs(ty) < 0.85 else d["ax"] * 1.08
        x_text = max(1.11, x_elbow + 0.04)
        ax_b.plot([d["ax"], x_elbow, x_text - 0.015], [d["ay"], ty, ty], color="#333333", lw=0.85, zorder=10)
        ax_b.text(x_text, ty, d["text"], ha="left", va="center", fontsize=9.2, color="#111111", linespacing=1.08, zorder=11)

    # Left side vertical solver
    l_targets = [d["ay"] * 1.10 for d in left_items]
    l_ys = _solve_vertical_positions(l_targets, min_gap=0.104, y_min=-0.98, y_max=1.06)
    for d, ty in zip(left_items, l_ys):
        x_elbow = min(-1.05, d["ax"] - 0.09) if abs(ty) < 0.85 else d["ax"] * 1.08
        x_text = min(-1.10, x_elbow - 0.04)
        ax_b.plot([d["ax"], x_elbow, x_text + 0.015], [d["ay"], ty, ty], color="#333333", lw=0.85, zorder=10)
        ax_b.text(x_text, ty, d["text"], ha="right", va="center", fontsize=9.2, color="#111111", linespacing=1.08, zorder=11)

    ax_b.set_xlim(-1.90, 1.92)
    ax_b.set_ylim(-1.31, 1.33)

    # Panel B title on upper-left of sunburst area (clear of top-left labels)
    fig.text(0.270, 0.958, "多域系统队列\n总体分布", ha="center", va="top",
             fontsize=14.8, fontweight="bold", color="#111111", linespacing=1.24)

    # =====================================================================
    # PANEL C: Half-violin + strip scatter + median bars (bottom full-width)
    # =====================================================================
    ax_c = fig.add_axes([0.105, 0.130, 0.875, 0.295])
    ax_c.set_facecolor("#FFFFFF")

    # 16 categories in ascending median order matching reference image exact distributions
    c_specs = [
        ("成像子簇",     np.array([2, 5, 7, 9, 11, 15, 26])),
        ("脉络子簇",     np.array([22.0])),
        ("边缘核心簇",   np.array([2, 5, 7, 9, 11, 14, 17, 19, 21, 24, 28, 32, 37, 45, 58, 72, 85, 96, 101, 108])),
        ("通道壁簇",     np.array([21, 32, 43, 62])),
        ("过滤单元簇",   np.array([11, 14, 18, 22, 26, 30, 34, 38, 41, 45, 48, 52, 58, 65, 72, 82, 95, 126])),
        ("柔性构件簇",   np.array([12, 25, 39, 46, 56, 78, 92, 118])),
        ("基础源态簇",   np.array([28, 44, 66, 174])),
        ("耦合与混合簇", np.array([18, 34, 48, 66, 124, 184])),
        ("核心基础簇",   np.array([2, 6, 12, 19, 28, 35, 42, 48, 55, 62, 68, 72, 74, 78, 86, 95, 108, 122, 134, 148, 162, 176, 189, 198, 212])),
        ("调度单元簇",   np.array([6, 22, 48, 156, 168, 208])),
        ("主干稳态簇",   np.array([18, 38, 42, 46, 52, 60, 68, 76, 84, 90, 96, 101, 104, 108, 116, 122, 128, 134, 141, 148, 156, 165, 174, 181, 188, 198])),
        ("弥散与离散簇", np.array([34, 48, 78, 92, 104, 116, 126, 138, 152, 168, 178, 194])),
        ("外膜包覆簇",   np.array([92, 115, 133, 154, 178])),
        ("罕见异常簇",   np.array([132.0, 186.0])),
        ("主干架构簇",   np.array([14, 22, 26, 88, 102, 114, 122, 131, 142, 151, 158, 161, 164, 168, 174, 179, 184, 191, 196, 201, 206, 212, 218])),
        ("通信中继簇",   np.array([58, 74, 102, 128, 136, 144, 156, 162, 166, 170, 172, 176, 181, 186, 191, 196, 201, 206, 211, 216])),
    ]

    x_centers = np.arange(len(c_specs), dtype=float)
    y_grid = np.linspace(-75, 310, 260)

    for i, (label, vals) in enumerate(c_specs):
        col = colors["violins"][i]
        med = float(np.median(vals))

        if len(vals) >= 3:
            # Left half-violin via Gaussian KDE
            kde = gaussian_kde(vals, bw_method=0.45 if len(vals) < 10 else 0.36)
            dens = kde(y_grid)
            # Clip extremely tiny tails for crisp appearance
            dmax = dens.max()
            if dmax > 0:
                widths = 0.46 * (dens / dmax)
                mask = widths >= 0.002
                ys_v = y_grid[mask]
                ws_v = widths[mask]
                xs_poly = np.concatenate([[i], i - ws_v, [i]])
                ys_poly = np.concatenate([[ys_v[0]], ys_v, [ys_v[-1]]])
                ax_c.fill(xs_poly, ys_poly, facecolor=col, edgecolor="none", alpha=0.95, zorder=2)

            # Thick black median bar spanning across violin + center
            ax_c.plot([i - 0.37, i + 0.08], [med, med], color="#000000", lw=2.6, solid_capstyle="butt", zorder=5)

            # Deterministic strip jitter points on right edge of violin
            n_pts = len(vals)
            jit = rng.uniform(-0.16, 0.03, size=n_pts)
            ax_c.scatter(
                i + jit, vals, s=26, facecolor=col, edgecolor="#3D3D3D",
                linewidths=0.65, alpha=0.88, zorder=4,
            )
        else:
            # Single-point or two-point category: flat median line + bold colored marker(s)
            ax_c.plot([i - 0.37, i + 0.08], [med, med], color="#000000", lw=2.6, solid_capstyle="butt", zorder=5)
            ax_c.scatter(
                np.full(len(vals), i + 0.09), vals, s=36, facecolor=col,
                edgecolor="#222222", linewidths=0.55, zorder=6,
            )

    ax_c.set_xlim(-0.75, len(c_specs) - 0.35)
    ax_c.set_ylim(-65, 315)
    ax_c.set_yticks([0, 100, 200, 300])
    ax_c.set_yticklabels(["0", "100", "200", "300"], fontsize=11.0)
    ax_c.set_ylabel("触发时长 (月)", fontsize=12.5, fontweight="bold", labelpad=8)
    ax_c.set_xticks(x_centers)
    ax_c.set_xticklabels([s[0] for s in c_specs], rotation=40, ha="right", rotation_mode="anchor", fontsize=10.5)
    ax_c.tick_params(axis="y", length=3.2, width=0.8, pad=4, color="#222222")
    ax_c.tick_params(axis="x", length=0, pad=5)
    for sp in ("top", "right", "bottom", "left"):
        ax_c.spines[sp].set_visible(False)

    # Panel C title
    ax_c.text(0.0, 1.03, "首次触发时长分布", transform=ax_c.transAxes,
              ha="left", va="bottom", fontsize=14.8, fontweight="bold", color="#111111")

    # =====================================================================
    # Panel letters (A, B, C)
    # =====================================================================
    fig.text(0.008, 0.985, "A", fontsize=17.0, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.186, 0.985, "B", fontsize=17.0, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.008, 0.448, "C", fontsize=17.0, fontweight="bold", va="top", ha="left", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
