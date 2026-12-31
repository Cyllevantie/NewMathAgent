import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Ellipse, Polygon, Rectangle
import numpy as np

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


def _mix_with_white(hex_color: str, strength: float) -> str:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return "#DCE3DB"
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    r2 = int(round(255 * (1.0 - strength) + r * strength))
    g2 = int(round(255 * (1.0 - strength) + g * strength))
    b2 = int(round(255 * (1.0 - strength) + b * strength))
    return f"#{max(0, min(255, r2)):02X}{max(0, min(255, g2)):02X}{max(0, min(255, b2)):02X}"


def _rgb_to_hex(rgba) -> str:
    r, g, b = rgba[0], rgba[1], rgba[2]
    return f"#{int(round(r * 255)):02X}{int(round(g * 255)):02X}{int(round(b * 255)):02X}"


def _resolve_colors():
    """Return band colors, dot color, line color, and stripe overlay alpha."""
    default_bands = {
        "none": "#FFFFFF",
        "yellow": "#FFF6D5",
        "peach": "#FFE6D5",
        "blue": "#D5F6FF",
        "sage": "#DCE3DB",
    }
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#4C78A8", "#F58518", "#54A24B", "#E45756"]
        bands = {
            "none": "#FFFFFF",
            "yellow": _mix_with_white(pal[0], 0.48),
            "peach": _mix_with_white(pal[1], 0.48),
            "blue": _mix_with_white(pal[2], 0.48),
            "sage": _mix_with_white(pal[3], 0.48),
        }
        dot_color = pal[0]
        line_color = "#5A5D60"
        return bands, dot_color, line_color, 0.095, True

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        cols = [_rgb_to_hex(cmap(v)) for v in (0.18, 0.42, 0.66, 0.88)]
        bands = {
            "none": "#FFFFFF",
            "yellow": _mix_with_white(cols[0], 0.50),
            "peach": _mix_with_white(cols[1], 0.50),
            "blue": _mix_with_white(cols[2], 0.50),
            "sage": _mix_with_white(cols[3], 0.50),
        }
        dot_color = cols[3]
        line_color = "#5A5D60"
        return bands, dot_color, line_color, 0.095, True

    return default_bands, "#0E0E0E", "#7C7E80", 0.092, False


# (group_label, band_color_key, x_band_start, rows)
# Each row: (display_label, icon_kind, (c1_count, c2_count, c3_present, c4_present))
GROUPS = [
    (
        "基底簇群",
        "none",
        0.0,
        [
            ("原始基线节点 B0", "drop", (None, None, False, False)),
        ],
    ),
    (
        "缓冲簇群",
        "none",
        0.0,
        [
            ("多态缓冲节点 P0", "pebble", (None, None, False, False)),
        ],
    ),
    (
        "分支簇群 A",
        "yellow",
        0.0,
        [
            ("放射主节点 A-01", "starburst", (None, None, False, False)),
            ("簇枝扩展型 A-02", "treefan", (2, None, False, False)),
            ("双臂镜像型 A-03", "bowtie", (1, None, False, False)),
            ("多叉分枝型 A-04", "coral", (None, None, False, False)),
            ("聚拢星簇型 A-05", "cloud", (None, None, False, False)),
            ("致密网格型 A-06", "pebble", (None, None, False, False)),
            ("单轴辐射型 A-07", "pin", (1, None, False, False)),
            ("对称悬臂型 A-08", "pin", (1, None, False, False)),
            ("紧凑球瓣型 A-09", "fan", (1, None, False, False)),
        ],
    ),
    (
        "主流簇群 B",
        "peach",
        0.0,
        [
            ("线型序列节点 B-01", "worm", (None, None, False, False)),
            ("壳体阵列型 B-02", "crest", (1, None, False, False)),
            ("分段平铺型 B-03", "pill", (1, None, False, False)),
            ("等宽层叠型 B-04", "pill", (1, None, False, False)),
            ("双钳宽体节点 B-05", "crab", (1, 1, False, False)),
            ("长尾多臂型 B-06", "shrimp", (1, 2, False, False)),
            ("流线滑移型 B-07", "dart", (1, 1, False, False)),
            ("双翼轻载型 B-08", "wing", (None, None, False, False)),
            ("弯弧串接型 B-09", "hook", (None, None, False, False)),
            ("双瓣对称型 B-10", "spoon", (2, None, False, False)),
            ("扇面宽口型 B-11", "shell", (3, None, False, False)),
            ("厚壳钝角型 B-12", "cloud", (2, None, False, False)),
            ("斜楔闭合型 B-13", "oval", (2, None, False, False)),
        ],
    ),
    (
        "协同簇群 C",
        "blue",
        0.0,
        [
            ("环口柱体节点 C-01", "drop", (1, None, False, False)),
            ("折线传导型 C-02", "zigzag", (2, None, False, False)),
            ("三叉羽簇型 C-03", "plume", (2, 1, False, False)),
            ("五角星阵型 C-04", "star5", (4, None, False, False)),
            ("多棘辐射型 C-05", "starburst", (7, None, False, False)),
            ("短翼星核型 C-06", "star5", (10, None, False, False)),
            ("长梭平卧型 C-07", "bar", (2, None, False, False)),
            ("高频棘轮型 C-08", "gear", (4, 1, False, False)),
            ("密齿圆环型 C-09", "gear", (5, None, False, False)),
            ("匀称棘盘型 C-10", "gear", (5, None, False, False)),
        ],
    ),
    (
        "过渡簇群 D",
        "sage",
        0.0,
        [
            ("双阀管状节点 D-01", "twin", (None, None, False, False)),
            ("扁平集群节点 D-02", "oval", (None, None, False, False)),
        ],
    ),
    (
        "主干簇群 E",
        "yellow",
        0.0,
        [
            ("狭长梭形节点 E-01", "needle", (1, None, False, False)),
            ("高速流线型 E-02", "needle", (1, None, False, False)),
            ("低阻长刃型 E-03", "needle", (1, None, False, False)),
        ],
    ),
    (
        "基础簇群 F",
        "peach",
        0.0,
        [
            ("柔弧长轴节点 F-01", "bar", (2, 1, False, False)),
            ("平滑带状型 F-02", "bar", (2, 1, False, False)),
            ("S弯回环型 F-03", "scurve", (2, 1, False, False)),
            ("双折传导型 F-04", "scurve", (2, 1, False, False)),
        ],
    ),
    (
        "强化簇群 G",
        "blue",
        0.0,
        [
            ("锐角尾翼节点 G-01", "fish_a", (1, None, True, False)),
            ("宽翼扁平型 G-02", "ray", (1, None, True, False)),
            ("长喙尖锋型 G-03", "sawfish", (1, None, True, False)),
            ("对称流线型 G-04", "shark", (1, None, True, False)),
            ("修长尾舵型 G-05", "shark2", (1, None, True, False)),
        ],
    ),
    (
        "复合簇群 H",
        "sage",
        0.0,
        [
            ("多段脊柱节点 H-01", "bar", (1, None, True, False)),
            ("梭身长吻型 H-02", "shark", (1, None, True, False)),
            ("细长直轴型 H-03", "sawfish", (1, None, True, False)),
            ("短尾椭圆型 H-04", "pill", (1, None, True, False)),
            ("偏轴厚尾型 H-05", "fish_a", (1, None, True, False)),
            ("长条波浪型 H-06", "bar", (1, None, True, False)),
            ("标准基准型 H-07", "fish_a", (1, 1, True, False)),
            ("紧致方圆型 H-08", "oval", (1, None, True, False)),
            ("平尾楔形型 H-09", "dart", (1, None, True, False)),
            ("重型宽舵型 H-10", "fish_b", (1, None, True, False)),
            ("长尾分叶型 H-11", "fish_b", (1, None, True, False)),
        ],
    ),
    (
        "高阶子群 H1",
        "yellow",
        0.132,
        [
            ("环弯高阶节点 T-01", "arch", (None, 1, True, False)),
            ("拱桥双段型 T-02", "arch", (None, 1, True, False)),
            ("四足平衡型 T-03", "quad", (None, None, True, False)),
            ("紧凑块状型 T-04", "pebble", (None, None, True, False)),
            ("竖尾立式型 T-05", "crest", (None, None, True, False)),
            ("斜倾长轴型 T-06", "lizard", (None, None, True, False)),
            ("双频终端型 T-07", "quad2", (None, None, True, True)),
            ("核心基准终端 T-08", "upright", (None, None, True, True)),
        ],
    ),
]


# Recursive phylogenetic tree matching exact topology of reference (leaf indices 0..66)
TREE = (
    0,  # 基底簇群
    (
        1,  # 缓冲簇群
        (
            # 分支簇群 A (2..10)
            (
                2,
                (
                    (3, 4),
                    (
                        (5, (6, 7)),
                        (8, (9, 10)),
                    ),
                ),
            ),
            # 主体分支 (11..66)
            (
                # 主流簇群 B (11..23)
                (
                    (
                        11,
                        (
                            (
                                12,
                                (
                                    (13, 14),
                                    (15, (16, 17)),
                                ),
                            ),
                            18,
                        ),
                    ),
                    (
                        19,
                        (
                            20,
                            (21, (22, 23)),
                        ),
                    ),
                ),
                # 协同簇群 C + 脊柱支系 (24..66)
                (
                    # 协同簇群 C (24..33)
                    (
                        (24, 25),
                        (
                            26,
                            (
                                (27, (28, 29)),
                                (30, (31, (32, 33))),
                            ),
                        ),
                    ),
                    # D + E + F + G + H + H1 (34..66)
                    (
                        (34, 35),  # 过渡簇群 D
                        (
                            (36, (37, 38)),  # 主干簇群 E
                            (
                                ((39, 40), (41, 42)),  # 基础簇群 F
                                (
                                    (43, (44, (45, (46, 47)))),  # 强化簇群 G
                                    (
                                        (
                                            48,
                                            (
                                                49,
                                                (
                                                    (50, 51),
                                                    (
                                                        (52, 53),
                                                        (54, (55, 56)),
                                                    ),
                                                ),
                                            ),
                                        ),
                                        (
                                            57,
                                            (
                                                58,
                                                (
                                                    ((59, 60), (61, 62)),
                                                    ((63, 64), (65, 66)),
                                                ),
                                            ),
                                        ),
                                    ),
                                ),
                            ),
                        ),
                    ),
                ),
            ),
        ),
    ),
)


def _node_depth(node) -> int:
    if isinstance(node, int):
        return 0
    return 1 + max(_node_depth(c) for c in node)


def _node_x_position(node, x_min: float, x_max: float, max_depth: int) -> float:
    """Cladogram horizontal coordinate spaced proportionally to subtree depth."""
    if isinstance(node, int):
        return x_max
    d = _node_depth(node)
    # Use a gentle curve matching the airy left backbone and crisp tight tip forks
    t = 1.0 - (d / max_depth) ** 1.06
    return x_min + (x_max - x_min) * t


def _draw_icon(ax, kind: str, cx: float, cy: float, color: str):
    """Draw compact minimalist geometric vector glyph (aspect-corrected for AR=0.648)."""
    # Data scale correction: figure width/height = 0.648, x and y both in [0, 1]
    # So 1 unit in y equals 1/0.648 = 1.543 units in x physically.
    ar = 0.648
    ry = 0.0046
    rx = ry / ar  # makes circles visually round

    def poly(pts):
        xy = [(cx + px * rx, cy + py * ry) for px, py in pts]
        ax.add_patch(Polygon(xy, closed=True, facecolor=color, edgecolor="none", zorder=5))

    def ell(dx, dy, w, h, angle=0.0):
        ax.add_patch(
            Ellipse(
                (cx + dx * rx, cy + dy * ry),
                width=w * rx,
                height=h * ry,
                angle=angle,
                facecolor=color,
                edgecolor="none",
                zorder=5,
            )
        )

    def line(pts, lw=0.85):
        xs = [cx + px * rx for px, py in pts]
        ys = [cy + py * ry for px, py in pts]
        ax.plot(xs, ys, color=color, lw=lw, solid_capstyle="round", solid_joinstyle="round", zorder=5)

    if kind == "drop":
        poly([(0.0, -1.0), (0.65, -0.2), (0.45, 0.85), (0.0, 1.05), (-0.45, 0.85), (-0.65, -0.2)])
    elif kind == "pebble":
        ell(0.0, 0.0, 1.85, 1.25, angle=10)
        ell(0.55, 0.2, 0.9, 0.75)
    elif kind == "starburst":
        pts = []
        for i in range(14):
            ang = i * np.pi / 7.0
            rad = 1.05 if i % 2 == 0 else 0.36
            pts.append((rad * np.cos(ang), rad * np.sin(ang)))
        poly(pts)
    elif kind == "gear":
        pts = []
        for i in range(16):
            ang = i * np.pi / 8.0
            rad = 0.95 if i % 2 == 0 else 0.56
            pts.append((rad * np.cos(ang), rad * np.sin(ang)))
        poly(pts)
    elif kind == "star5":
        pts = []
        for i in range(10):
            ang = i * np.pi / 5.0 - np.pi / 2.0
            rad = 1.0 if i % 2 == 0 else 0.38
            pts.append((rad * np.cos(ang), rad * np.sin(ang)))
        poly(pts)
    elif kind == "treefan":
        line([(0.0, 0.95), (0.0, -0.35)], lw=1.2)
        for dx, dy in [(-0.85, -0.3), (-0.5, -0.85), (0.0, -0.95), (0.55, -0.8), (0.85, -0.25)]:
            line([(0.0, -0.15), (dx, dy)], lw=1.05)
        ell(0.0, -0.45, 1.5, 0.9)
    elif kind == "bowtie":
        poly([(-0.9, -0.6), (0.0, 0.1), (0.9, -0.6), (0.75, 0.5), (0.0, 0.15), (-0.75, 0.5)])
    elif kind == "coral":
        line([(0.0, 0.9), (0.0, -0.2)], lw=1.15)
        line([(0.0, 0.25), (-0.85, -0.45)], lw=1.0)
        line([(0.0, 0.25), (0.85, -0.55)], lw=1.0)
        line([(-0.4, -0.1), (-0.65, -0.85)], lw=0.9)
        line([(0.35, -0.05), (0.45, -0.85)], lw=0.9)
    elif kind == "cloud":
        ell(-0.45, 0.15, 1.15, 1.0)
        ell(0.15, -0.15, 1.25, 1.1)
        ell(0.6, 0.2, 1.0, 0.9)
    elif kind == "pin":
        line([(0.0, 0.95), (0.0, -0.35)], lw=1.05)
        for dx in (-0.6, -0.25, 0.15, 0.55):
            line([(0.0, -0.35), (dx, -0.85)], lw=0.8)
    elif kind == "fan":
        ell(0.0, -0.25, 1.25, 0.9)
        poly([(-0.35, 0.1), (0.35, 0.1), (0.5, 0.95), (-0.5, 0.95)])
    elif kind == "worm":
        line([(-1.1, -0.2), (-0.4, 0.35), (0.4, 0.25), (1.1, -0.35)], lw=1.05)
    elif kind == "crest":
        poly([(-0.7, 0.8), (-0.55, -0.25), (0.0, -0.95), (0.55, -0.25), (0.7, 0.8)])
    elif kind == "pill":
        ell(0.0, 0.1, 2.0, 0.85)
        for dx in (-0.65, -0.2, 0.25, 0.65):
            line([(dx, 0.45), (dx, 0.78)], lw=0.75)
    elif kind == "crab":
        ell(0.0, 0.05, 1.55, 0.95)
        for sy in (-0.25, 0.25, 0.6):
            line([(-0.65, sy - 0.1), (-1.25, sy + 0.15)], lw=0.85)
            line([(0.65, sy - 0.1), (1.25, sy + 0.15)], lw=0.85)
    elif kind == "shrimp":
        line([(-1.25, 0.1), (-0.4, -0.25), (0.65, -0.15), (1.25, 0.3)], lw=1.45)
        line([(-0.8, 0.0), (-1.35, -0.55)], lw=0.75)
        line([(0.2, -0.15), (0.45, 0.5)], lw=0.75)
    elif kind == "dart":
        poly([(-1.25, 0.0), (0.15, -0.45), (1.25, -0.2), (0.85, 0.4), (-0.4, 0.35)])
    elif kind == "wing":
        ell(0.0, 0.0, 1.5, 0.45)
        ell(0.0, -0.35, 0.85, 0.85)
        ell(0.0, 0.35, 0.85, 0.85)
    elif kind == "hook":
        line([(-0.9, -0.55), (-0.35, -0.65), (0.1, -0.15), (0.05, 0.55), (0.65, 0.65), (0.95, 0.2)], lw=0.95)
    elif kind == "spoon":
        ell(-0.35, 0.0, 1.05, 0.8)
        line([(0.15, 0.0), (1.15, 0.05)], lw=1.0)
    elif kind == "shell":
        poly([(-0.95, 0.6), (-1.05, -0.2), (-0.4, -0.85), (0.4, -0.85), (1.05, -0.2), (0.95, 0.6), (0.3, 0.85), (-0.3, 0.85)])
    elif kind == "oval":
        ell(0.0, 0.05, 2.0, 1.05)
    elif kind == "zigzag":
        line([(-1.05, 0.35), (-0.45, 0.35), (-0.2, -0.45), (0.35, -0.45), (0.55, 0.35), (1.05, 0.35)], lw=1.05)
    elif kind == "plume":
        line([(0.0, 0.85), (0.0, 0.1)], lw=1.1)
        for dx in (-0.75, -0.35, 0.0, 0.35, 0.75):
            line([(0.0, 0.15), (dx, -0.85)], lw=0.9)
    elif kind == "bar":
        ell(0.0, 0.0, 2.4, 0.42)
    elif kind == "twin":
        ell(-0.35, 0.0, 0.7, 1.35)
        ell(0.35, -0.05, 0.65, 1.25)
    elif kind == "needle":
        poly([(-1.55, 0.0), (0.0, -0.26), (1.55, 0.0), (0.0, 0.26)])
    elif kind == "scurve":
        line([(-1.25, -0.2), (-0.55, 0.35), (0.25, 0.35), (0.65, -0.3), (1.25, -0.15)], lw=1.35)
    elif kind == "fish_a":
        poly([(-1.25, 0.0), (-0.25, -0.42), (0.75, -0.2), (1.25, -0.58), (1.05, 0.0), (1.25, 0.58), (0.75, 0.2), (-0.25, 0.42)])
    elif kind == "fish_b":
        poly([(-1.25, 0.05), (-0.2, -0.5), (0.75, -0.22), (1.3, -0.55), (1.1, 0.0), (1.3, 0.55), (0.75, 0.22), (-0.2, 0.5)])
    elif kind == "ray":
        poly([(-1.15, 0.0), (-0.2, -0.72), (0.35, 0.0), (1.35, 0.05), (0.35, 0.12), (-0.2, 0.72)])
    elif kind == "sawfish":
        poly([(-1.6, 0.0), (-0.85, -0.12), (-0.25, -0.45), (0.85, -0.18), (1.35, -0.55), (1.1, 0.0), (1.35, 0.55), (0.85, 0.18), (-0.25, 0.45), (-0.85, 0.12)])
    elif kind == "shark":
        poly([(-1.35, 0.05), (-0.35, -0.36), (-0.15, -0.78), (0.15, -0.3), (0.95, -0.18), (1.35, -0.62), (1.1, 0.05), (1.3, 0.45), (0.9, 0.18), (-0.35, 0.34)])
    elif kind == "shark2":
        poly([(-1.25, 0.0), (-0.25, -0.35), (0.05, -0.62), (0.35, -0.25), (1.35, -0.12), (1.15, 0.15), (-0.25, 0.32)])
    elif kind == "arch":
        line([(-1.0, 0.45), (-0.55, -0.45), (0.15, -0.55), (0.65, 0.1), (1.05, 0.45)], lw=1.25)
    elif kind == "quad":
        poly([(-1.0, -0.2), (-0.3, -0.42), (0.6, -0.2), (1.1, 0.0), (0.5, 0.32), (-0.55, 0.28)])
        line([(-0.4, 0.2), (-0.6, 0.72)], lw=0.95)
        line([(0.35, 0.2), (0.55, 0.72)], lw=0.95)
    elif kind == "lizard":
        line([(-1.25, -0.2), (-0.2, 0.05), (0.65, 0.25), (1.3, 0.45)], lw=1.25)
        line([(-0.35, 0.05), (-0.55, 0.55)], lw=0.85)
        line([(0.35, 0.15), (0.2, 0.65)], lw=0.85)
    elif kind == "quad2":
        poly([(-0.85, -0.25), (-0.15, -0.48), (0.55, -0.15), (0.45, 0.35), (-0.6, 0.32)])
        line([(0.5, 0.05), (1.15, 0.25)], lw=0.8)
        line([(-0.4, 0.25), (-0.55, 0.68)], lw=0.85)
        line([(0.25, 0.25), (0.4, 0.68)], lw=0.85)
    elif kind == "upright":
        ell(0.0, -0.68, 0.58, 0.52)
        poly([(-0.28, -0.36), (0.28, -0.36), (0.34, 0.3), (-0.34, 0.3)])
        line([(-0.18, 0.28), (-0.22, 0.9)], lw=1.0)
        line([(0.18, 0.28), (0.22, 0.9)], lw=1.0)
    else:
        ell(0.0, 0.0, 1.0, 1.0)


def main():
    bands_palette, dot_color, line_color, stripe_alpha, is_recolored = _resolve_colors()

    fig = plt.figure(figsize=(6.48, 10.0), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(1.0, 0.0)  # top-to-bottom coordinates
    ax.set_axis_off()
    ax.set_facecolor("#FFFFFF")

    # Compute exact row y centers and band rectangles (67 rows across [0.032, 0.996])
    row_step = 0.01325
    band_pad_top = 0.0020
    band_pad_bot = 0.0020
    inter_band_gap = [
        0.0020,  # after 基底簇群
        0.0055,  # after 缓冲簇群
        0.0062,  # after 分支簇群 A
        0.0062,  # after 主流簇群 B
        0.0062,  # after 协同簇群 C
        0.0062,  # after 过渡簇群 D
        0.0062,  # after 主干簇群 E
        0.0062,  # after 基础簇群 F
        0.0062,  # after 强化簇群 G
        0.0024,  # after 复合簇群 H (nested Tetrapoda band flush below!)
        0.0,
    ]

    cur_y = 0.029
    row_ys = []
    flat_rows = []
    band_rects = []

    for gi, (g_label, color_key, x_start, rows) in enumerate(GROUPS):
        n = len(rows)
        y0 = cur_y
        y_first_center = y0 + band_pad_top + row_step * 0.5
        for k, row in enumerate(rows):
            ry = y_first_center + k * row_step
            row_ys.append(ry)
            flat_rows.append(row)
        y1 = y0 + band_pad_top + n * row_step + band_pad_bot
        band_rects.append((g_label, color_key, x_start, y0, y1, y_first_center))
        cur_y = y1 + inter_band_gap[gi]

    # Rescale smoothly to fill down to y=0.998 exactly
    total_used = cur_y
    scale = (0.998 - 0.029) / (total_used - 0.029)
    def sy(y):
        return 0.029 + (y - 0.029) * scale

    row_ys = [sy(y) for y in row_ys]
    band_rects = [(g, ck, xs, sy(y0), sy(y1), sy(yc)) for (g, ck, xs, y0, y1, yc) in band_rects]

    # 1. Draw full-bleed background horizontal clade bands
    for gi, (g_label, color_key, x_start, y0, y1, yc) in enumerate(band_rects):
        fc = bands_palette[color_key]
        if gi == len(band_rects) - 1:
            # Nested sub-group (高阶子群 H1): left margin stays parent sage color
            parent_fc = bands_palette["sage"]
            ax.add_patch(Rectangle((0.0, y0), x_start, y1 - y0, facecolor=parent_fc, edgecolor="none", zorder=0))
            ax.add_patch(Rectangle((x_start, y0), 1.0 - x_start, y1 - y0, facecolor=fc, edgecolor="none", zorder=0))
        elif color_key != "none":
            ax.add_patch(Rectangle((0.0, y0), 1.0, y1 - y0, facecolor=fc, edgecolor="none", zorder=0))

    # 2. Draw vertical alternating column shading stripes (Col 2 & Col 4)
    col_bounds = [
        (0.713, 0.785),
        (0.785, 0.857),
        (0.857, 0.931),
        (0.931, 1.000),
    ]
    for ci in (1, 3):
        x0, x1 = col_bounds[ci]
        ax.add_patch(
            Rectangle(
                (x0, 0.0),
                x1 - x0,
                1.0,
                facecolor="#000000",
                edgecolor="none",
                alpha=stripe_alpha,
                zorder=1,
            )
        )

    # 3. Draw group labels on the left margin
    for gi, (g_label, color_key, x_start, y0, y1, yc) in enumerate(band_rects):
        tx = x_start + 0.011 if gi == len(band_rects) - 1 else 0.011
        ax.text(
            tx,
            yc,
            g_label,
            ha="left",
            va="center",
            fontsize=7.6,
            fontweight="normal",
            color="#1F1F1F",
            zorder=4,
        )

    # 4. Draw column headers at the top
    headers = [
        "核心接口\n含校验层",
        "核心接口\n无校验层",
        "扩展通道\nB型",
        "扩展通道\nA型",
    ]
    for ci, htext in enumerate(headers):
        cx = 0.5 * (col_bounds[ci][0] + col_bounds[ci][1])
        ax.text(
            cx,
            0.0155,
            htext,
            ha="center",
            va="center",
            fontsize=6.5,
            linespacing=1.18,
            color="#1A1A1A",
            fontweight="bold" if is_recolored else "normal",
            zorder=4,
        )

    # 5. Draw cladogram tree lines
    x_tree_min = 0.124
    x_tree_tip = 0.398
    max_d = _node_depth(TREE)

    def draw_tree(node):
        if isinstance(node, int):
            return row_ys[node], x_tree_tip
        child_ys = []
        child_xs = []
        for ch in node:
            cy, cx = draw_tree(ch)
            child_ys.append(cy)
            child_xs.append(cx)
        my = 0.5 * (min(child_ys) + max(child_ys))
        nx = _node_x_position(node, x_tree_min, x_tree_tip, max_d)
        # Ensure strictly left of children
        nx = min(nx, min(child_xs) - 0.010)
        # Vertical connector
        ax.plot(
            [nx, nx],
            [min(child_ys), max(child_ys)],
            color=line_color,
            lw=1.28,
            solid_capstyle="butt",
            zorder=3,
        )
        # Horizontal branches to children
        for cy, cx in zip(child_ys, child_xs):
            ax.plot(
                [nx, cx],
                [cy, cy],
                color=line_color,
                lw=1.28,
                solid_capstyle="projecting",
                zorder=3,
            )
        return my, nx

    root_y, root_x = draw_tree(TREE)
    # Short root stem going left
    ax.plot(
        [root_x - 0.018, root_x],
        [root_y, root_y],
        color=line_color,
        lw=1.28,
        solid_capstyle="butt",
        zorder=3,
    )

    # 6. Draw leaf labels, then measure their exact bounding boxes for crisp inline icons
    x_label = x_tree_tip + 0.011
    label_artists = []
    for idx, (label, icon_kind, counts) in enumerate(flat_rows):
        t = ax.text(
            x_label,
            row_ys[idx],
            label,
            ha="left",
            va="center",
            fontsize=6.9,
            color="#161616",
            zorder=4,
        )
        label_artists.append((t, icon_kind, row_ys[idx]))

    # Render once to measure exact text widths in data coords
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    inv_trans = ax.transData.inverted()

    for t, icon_kind, ry in label_artists:
        bb = t.get_window_extent(renderer=renderer)
        p1 = inv_trans.transform((bb.x1, 0.5 * (bb.y0 + bb.y1)))
        x_icon = min(p1[0] + 0.020, 0.678)
        _draw_icon(ax, icon_kind, x_icon, ry, "#161616")

    # 7. Draw presence/absence dot matrix + copy counts
    col_dot_x = [0.739, 0.811, 0.894, 0.966]
    col_num_x = [0.753, 0.825]
    dot_ry = 0.00385
    dot_rx = dot_ry / 0.648

    for idx, (_, _, (c1, c2, c3, c4)) in enumerate(flat_rows):
        ry = row_ys[idx]
        if c1 is not None:
            ax.add_patch(
                Ellipse(
                    (col_dot_x[0], ry),
                    width=2 * dot_rx,
                    height=2 * dot_ry,
                    facecolor=dot_color,
                    edgecolor="none",
                    zorder=5,
                )
            )
            ax.text(
                col_num_x[0],
                ry + 0.0004,
                str(c1),
                ha="left",
                va="center",
                fontsize=6.9,
                color="#141414",
                zorder=5,
            )
        if c2 is not None:
            ax.add_patch(
                Ellipse(
                    (col_dot_x[1], ry),
                    width=2 * dot_rx,
                    height=2 * dot_ry,
                    facecolor=dot_color,
                    edgecolor="none",
                    zorder=5,
                )
            )
            ax.text(
                col_num_x[1],
                ry + 0.0004,
                str(c2),
                ha="left",
                va="center",
                fontsize=6.9,
                color="#141414",
                zorder=5,
            )
        if c3:
            ax.add_patch(
                Ellipse(
                    (col_dot_x[2], ry),
                    width=2 * dot_rx,
                    height=2 * dot_ry,
                    facecolor=dot_color,
                    edgecolor="none",
                    zorder=5,
                )
            )
        if c4:
            ax.add_patch(
                Ellipse(
                    (col_dot_x[3], ry),
                    width=2 * dot_rx,
                    height=2 * dot_ry,
                    facecolor=dot_color,
                    edgecolor="none",
                    zorder=5,
                )
            )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
