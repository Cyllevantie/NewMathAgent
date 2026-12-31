import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon, Circle, Ellipse, Rectangle
from matplotlib.path import Path as MplPath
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


def _is_recolor_mode():
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )


def _get_theme():
    recolor = _is_recolor_mode()
    custom_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if recolor:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            pal = (pal * 4)[:8]
        theme = {
            "coral": pal[0],
            "gold": pal[1],
            "crimson": pal[2],
            "teal": pal[3],
            "blue": pal[4],
            "purple": pal[5],
            "pink": pal[6],
            "orange": pal[7],
            "olive": pal[1],
            "brown": pal[2],
            "sky": pal[4],
            "lavender": pal[5],
            "green": pal[3],
            "soft_coral": pal[0],
            "soft_gold": pal[1],
            "soft_blue": pal[4],
            "soft_pink": pal[6],
            "soft_green": pal[3],
            "soft_purple": pal[5],
            "bar_top": [pal[1], pal[4], pal[5], pal[2]],
            "bar_bot": [pal[1], pal[3], pal[5], pal[2]],
            "nodes": [pal[2], pal[0], pal[1], pal[6], pal[3], pal[5], pal[4], pal[7]],
        }
    else:
        theme = {
            "coral": "#F18A5E",
            "gold": "#F4CE2A",
            "crimson": "#D94430",
            "teal": "#087E99",
            "blue": "#1F6FA1",
            "purple": "#6B3D99",
            "pink": "#E77FB0",
            "orange": "#EF8622",
            "olive": "#ACA022",
            "brown": "#B57622",
            "sky": "#A8D4EC",
            "lavender": "#A391C8",
            "green": "#9BD182",
            "soft_coral": "#F39D6F",
            "soft_gold": "#F8D36B",
            "soft_blue": "#BFD5ED",
            "soft_pink": "#E9B3D6",
            "soft_green": "#A2D489",
            "soft_purple": "#C394CC",
            "bar_top": ["#F7E428", "#44499A", "#433E85", "#481F5E"],
            "bar_bot": ["#F7E428", "#396D8C", "#463984", "#4A225C"],
            "nodes": [
                "#9C2424",
                "#D94C3D",
                "#E8845B",
                "#F2D755",
                "#E88AB8",
                "#C698CE",
                "#7DBB58",
                "#B59268",
            ],
        }
    if custom_cmap:
        cm = plt.get_cmap(custom_cmap)
        theme["bar_top"] = [cm(0.92), cm(0.62), cm(0.40), cm(0.18)]
        theme["bar_bot"] = [cm(0.92), cm(0.66), cm(0.42), cm(0.16)]
    return theme


def _wave_line(ax, x0, x1, y0, amp=0.45, n_waves=5, color="#F18A5E", lw=1.6, zorder=4):
    xs = np.linspace(x0, x1, 240)
    ys = y0 + amp * np.sin(np.linspace(0, n_waves * 2 * np.pi, 240))
    ax.plot(xs, ys, color=color, lw=lw, solid_capstyle="round", zorder=zorder)


def _draw_node_cluster(ax, cx, cy, colors, scale=1.0, zorder=4):
    offsets = [
        (0.0, 0.0, 2.55, colors[0]),
        (-2.5, 1.8, 2.25, colors[1]),
        (2.4, 2.0, 2.15, colors[2]),
        (3.1, -0.8, 2.10, colors[3]),
        (0.9, -2.5, 2.20, colors[4]),
        (-2.2, -2.1, 2.15, colors[5]),
        (-3.5, -0.1, 2.00, colors[6]),
        (0.1, 2.8, 1.95, colors[7]),
    ]
    for dx, dy, r, col in offsets:
        x, y, rad = cx + dx * scale, cy + dy * scale, r * scale
        ax.add_patch(Circle((x, y), rad, facecolor=col, edgecolor="#FFFFFF", lw=0.7, zorder=zorder, alpha=0.92))
        ax.add_patch(Circle((x, y), rad * 0.48, facecolor="#000000", edgecolor="none", alpha=0.22, zorder=zorder + 0.1))
        ax.add_patch(Circle((x - rad * 0.2, y + rad * 0.2), rad * 0.18, facecolor="#FFFFFF", edgecolor="none", alpha=0.32, zorder=zorder + 0.2))


def _draw_open_layer(ax, x_start, y_center, width, n_cores=3, color="#9D9EA2", linker_color="#8CA4BD", add_taggers=False):
    xs_core = np.linspace(x_start + width * 0.16, x_start + width * 0.84, n_cores)
    # connecting DNA/backbone curve
    xb = np.linspace(x_start, x_start + width, 200)
    yb = y_center + 0.35 * np.sin(np.linspace(0, 3 * np.pi, 200))
    ax.plot(xb, yb, color="#4A4A4D", lw=1.2, zorder=3)
    for xc in xs_core:
        el = Ellipse((xc, y_center), width * 0.21, 2.0, facecolor=color, edgecolor="#555558", lw=0.7, zorder=4)
        ax.add_patch(el)
        # subtle wrap stripes
        for dy in (-0.42, 0.0, 0.42):
            ax.plot([xc - width * 0.09, xc + width * 0.09], [y_center + dy - 0.15, y_center + dy + 0.15],
                    color="#3C3C3F", lw=0.65, zorder=5)
    if add_taggers:
        gaps = [0.5 * (xs_core[i] + xs_core[i + 1]) for i in range(n_cores - 1)]
        for gx in gaps:
            ax.add_patch(Circle((gx - 0.35, y_center - 0.25), 0.72, facecolor=linker_color, edgecolor="#FFFFFF", lw=0.5, alpha=0.85, zorder=6))
            ax.add_patch(Circle((gx + 0.35, y_center + 0.25), 0.72, facecolor=linker_color, edgecolor="#FFFFFF", lw=0.5, alpha=0.85, zorder=6))
            ax.plot([gx - 0.65, gx + 0.65], [y_center - 0.9, y_center + 0.9], color="#3B6998", lw=0.9, zorder=7)


def _draw_well(ax, cx, cy, w=3.2, h=4.8, node_col="#E8845B"):
    pts = [
        (cx - w * 0.52, cy + h * 0.5),
        (cx + w * 0.52, cy + h * 0.5),
        (cx + w * 0.38, cy - h * 0.5),
        (cx - w * 0.38, cy - h * 0.5),
    ]
    ax.add_patch(Polygon(pts, closed=True, facecolor="#E8F1F8", edgecolor="#7E9EB8", lw=0.9, zorder=3))
    # top lip
    ax.plot([cx - w * 0.60, cx + w * 0.60], [cy + h * 0.5, cy + h * 0.5], color="#5B7B96", lw=1.2, zorder=4)
    # liquid surface
    liq_y = cy + h * 0.08
    liq_pts = [
        (cx - w * 0.46, liq_y),
        (cx + w * 0.46, liq_y),
        (cx + w * 0.37, cy - h * 0.48),
        (cx - w * 0.37, cy - h * 0.48),
    ]
    ax.add_patch(Polygon(liq_pts, closed=True, facecolor="#CBE0F0", edgecolor="none", alpha=0.65, zorder=3.5))
    # sample sphere inside
    ax.add_patch(Circle((cx, cy - h * 0.16), 1.05, facecolor=node_col, edgecolor="#FFFFFF", lw=0.5, zorder=5))
    ax.add_patch(Circle((cx, cy - h * 0.16), 0.45, facecolor="#000000", alpha=0.22, edgecolor="none", zorder=5.1))


def _draw_microtube(ax, cx, cy, angle_deg=-26, scale=1.0, pellet_col="#C63024"):
    th = np.deg2rad(angle_deg)
    ca, sa = np.cos(th), np.sin(th)

    def tr(x, y):
        return (cx + (x * ca - y * sa) * scale, cy + (x * sa + y * ca) * scale)

    body_local = [(-1.35, 3.8), (1.35, 3.8), (1.15, -0.6), (0.35, -3.5), (-0.35, -3.5), (-1.15, -0.6)]
    ax.add_patch(Polygon([tr(x, y) for x, y in body_local], closed=True, facecolor="#F2F2F4", edgecolor="#505055", lw=0.95, zorder=4))
    # liquid
    liq_local = [(-1.12, 0.9), (1.12, 0.9), (1.05, -0.6), (0.32, -3.3), (-0.32, -3.3), (-1.05, -0.6)]
    ax.add_patch(Polygon([tr(x, y) for x, y in liq_local], closed=True, facecolor="#DCDDE2", edgecolor="none", alpha=0.7, zorder=4.2))
    # open cap lid
    cap_local = [(-1.55, 3.8), (1.55, 3.8), (1.45, 4.45), (-1.45, 4.45)]
    ax.add_patch(Polygon([tr(x, y) for x, y in cap_local], closed=True, facecolor="#D6D6DC", edgecolor="#48484D", lw=0.9, zorder=5))
    hinge_local = [(-2.4, 4.8), (-1.2, 4.1), (-1.35, 4.9), (-2.3, 5.4)]
    ax.add_patch(Polygon([tr(x, y) for x, y in hinge_local], closed=True, facecolor="#C8C8D0", edgecolor="#48484D", lw=0.8, zorder=5))
    # pellet beads
    for px, py in [(0.0, -2.65), (-0.38, -2.05), (0.35, -2.05), (-0.15, -1.45), (0.28, -1.38)]:
        ax.add_patch(Circle(tr(px, py), 0.37 * scale, facecolor=pellet_col, edgecolor="#6E140E", lw=0.4, zorder=6))


def _panel_a(fig, theme):
    ax = fig.add_axes([0.012, 0.666, 0.976, 0.318])
    ax.set_xlim(0, 152)
    ax.set_ylim(0, 32.5)
    ax.set_aspect("equal")
    ax.axis("off")

    # 1. Left input icons
    # Perturbation carrier icon (top-left)
    vx, vy = 7.2, 23.0
    for ang in np.linspace(0, 2 * np.pi, 10, endpoint=False):
        x2, y2 = vx + 3.65 * np.cos(ang), vy + 3.65 * np.sin(ang)
        ax.plot([vx + 2.5 * np.cos(ang), x2], [vy + 2.5 * np.sin(ang), y2], color="#555558", lw=1.1, zorder=2)
        ax.add_patch(Circle((x2, y2), 0.36, facecolor=theme["crimson"], edgecolor="#4A4A4D", lw=0.5, zorder=3))
    ax.add_patch(Circle((vx, vy), 2.75, facecolor="#EBEBEF", edgecolor="#555558", lw=1.2, zorder=3))
    ax.add_patch(Circle((vx, vy), 2.1, facecolor="none", edgecolor=theme["crimson"], lw=1.0, zorder=4))
    t_sp = np.linspace(0, 3.2 * np.pi, 80)
    ax.plot(vx + 0.12 * t_sp * np.cos(t_sp), vy + 0.12 * t_sp * np.sin(t_sp), color=theme["crimson"], lw=1.1, zorder=5)
    ax.text(vx, 29.5, "扰动信号\n导入", ha="center", va="center", fontsize=8.8, color="#1F1F1F", linespacing=1.18)

    # Probe molecule schematic (bottom-left) — clean abstract geometric probe
    px, py = 7.2, 8.6
    # pentagon ring
    ang5 = np.linspace(0, 2 * np.pi, 6)[:-1] + np.pi / 2
    pent = [(px - 2.2 + 1.55 * np.cos(a), py - 0.8 + 1.55 * np.sin(a)) for a in ang5]
    ax.add_patch(Polygon(pent, closed=True, facecolor="none", edgecolor="#2E2E30", lw=1.2, zorder=4))
    # hexagon ring linked
    ang6 = np.linspace(0, 2 * np.pi, 7)[:-1] + np.pi / 6
    hexp = [(px + 1.85 + 1.6 * np.cos(a), py + 0.45 + 1.6 * np.sin(a)) for a in ang6]
    ax.add_patch(Polygon(hexp, closed=True, facecolor="none", edgecolor="#2E2E30", lw=1.2, zorder=4))
    ax.plot([pent[4][0], hexp[3][0]], [pent[4][1], hexp[3][1]], color="#2E2E30", lw=1.2, zorder=4)
    # side functional markers
    ax.plot([hexp[1][0], hexp[1][0] + 0.8], [hexp[1][1], hexp[1][1] + 1.2], color="#2E2E30", lw=1.1)
    ax.add_patch(Circle((hexp[1][0] + 0.9, hexp[1][1] + 1.35), 0.38, facecolor=theme["orange"], edgecolor="#2E2E30", lw=0.6, zorder=5))
    ax.plot([hexp[5][0], hexp[5][0] + 0.9], [hexp[5][1], hexp[5][1] - 0.9], color="#2E2E30", lw=1.1)
    ax.add_patch(Circle((hexp[5][0] + 1.05, hexp[5][1] - 1.05), 0.38, facecolor=theme["teal"], edgecolor="#2E2E30", lw=0.6, zorder=5))
    ax.text(px, 2.5, "脉冲标记\n探针注入", ha="center", va="center", fontsize=8.8, color="#1F1F1F", linespacing=1.18)

    # Arrows from icons to big circle
    ax.annotate("", xy=(16.0, 19.6), xytext=(11.5, 22.0), arrowprops=dict(arrowstyle="-|>", color="#1E1E1E", lw=1.3, mutation_scale=11, connectionstyle="arc3,rad=-0.15"))
    ax.annotate("", xy=(16.0, 13.0), xytext=(11.5, 10.2), arrowprops=dict(arrowstyle="-|>", color="#1E1E1E", lw=1.3, mutation_scale=11, connectionstyle="arc3,rad=0.15"))

    # 2. Big state circle
    bcx, bcy, br = 28.8, 16.5, 12.1
    ax.add_patch(Circle((bcx, bcy), br, facecolor="#FAFAFA", edgecolor="#3A3A3D", lw=1.45, zorder=2))
    # Inside: unlabelled stream
    ax.text(bcx, 25.0, "未标记背景序列", ha="center", va="center", fontsize=8.3, color="#222222")
    _wave_line(ax, 20.5, 37.0, 22.6, amp=0.45, n_waves=5.5, color="#8D5836", lw=1.8)
    _wave_line(ax, 22.2, 35.2, 21.0, amp=0.38, n_waves=4.5, color="#A86E48", lw=1.6)
    # Inside: open layer chromatin-like
    ax.text(bcx, 18.6, "开放层结构", ha="center", va="center", fontsize=8.3, color="#222222")
    _draw_open_layer(ax, 19.0, 15.8, 19.8, n_cores=3, color="#B2B3B7")
    # orange tagged strands sprouting
    for tx, ty in [(21.5, 13.2), (27.2, 13.2), (32.8, 13.2)]:
        _wave_line(ax, tx - 1.8, tx + 2.0, ty, amp=0.35, n_waves=2, color=theme["orange"], lw=1.5)
        ax.text(tx + 0.1, ty + 0.9, "M", fontsize=5.8, fontweight="bold", ha="center", va="center", color=theme["crimson"],
                bbox=dict(boxstyle="round,pad=0.12", fc="#FFFFFF", ec="none", alpha=0.85), zorder=6)
    # Inside: labelled stream
    ax.text(bcx, 10.6, "标记动态序列", ha="center", va="center", fontsize=8.3, color="#222222")
    _wave_line(ax, 22.0, 35.6, 8.7, amp=0.32, n_waves=4.5, color=theme["orange"], lw=1.6)
    # Inside: guide control stream
    ax.text(bcx, 6.7, "引导调控序列", ha="center", va="center", fontsize=8.3, color="#222222")
    ax.plot([21.6, 36.0], [5.1, 5.1], color=theme["purple"], lw=2.0, zorder=4)
    ax.plot([26.2, 29.8], [5.1, 5.1], color=theme["lavender"], lw=3.0, zorder=5)
    ax.plot([30.2, 32.8], [5.1, 5.1], color=theme["sky"], lw=3.0, zorder=5)

    # Connector arrow 1
    ax.annotate("", xy=(46.2, 16.5), xytext=(41.8, 16.5), arrowprops=dict(arrowstyle="-|>", color="#1E1E1E", lw=1.45, mutation_scale=12))

    # 3. Step 2: Open layer cleavage & tagging
    s2x = 53.0
    _draw_node_cluster(ax, s2x, 22.8, theme["nodes"], scale=0.92)
    _draw_open_layer(ax, s2x - 7.5, 11.4, 15.0, n_cores=2, color="#B2B3B7", linker_color=theme["blue"], add_taggers=True)
    ax.text(s2x, 3.6, "开放层位点\n切分与加标", ha="center", va="center", fontsize=8.8, color="#1F1F1F", linespacing=1.2)

    # Connector arrow 2
    ax.annotate("", xy=(64.8, 16.5), xytext=(60.6, 16.5), arrowprops=dict(arrowstyle="-|>", color="#1E1E1E", lw=1.45, mutation_scale=12))

    # 4. Step 3: Multimodal reverse coding
    s3x = 71.8
    _draw_node_cluster(ax, s3x, 22.8, theme["nodes"], scale=0.92)
    # 3 tracks with barcode stubs
    _wave_line(ax, s3x - 7.0, s3x + 6.8, 13.8, amp=0.36, n_waves=4.5, color="#8D5836", lw=1.6)
    ax.plot([s3x - 3.6, s3x - 2.3], [12.8, 11.6], color=theme["blue"], lw=1.6)
    ax.text(s3x - 3.2, 12.6, "B1", fontsize=6.4, color="#333333", fontweight="bold")
    ax.plot([s3x + 3.4, s3x + 4.7], [12.8, 11.6], color=theme["blue"], lw=1.6)
    ax.text(s3x + 3.8, 12.6, "B2", fontsize=6.4, color="#333333", fontweight="bold")

    _wave_line(ax, s3x - 6.8, s3x + 6.5, 10.6, amp=0.32, n_waves=4.0, color=theme["orange"], lw=1.6)
    ax.text(s3x - 0.8, 10.8, "M", fontsize=5.8, color=theme["crimson"], fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.1", fc="#FFFFFF", ec="none"))

    ax.plot([s3x - 6.8, s3x + 6.8], [7.8, 7.8], color=theme["purple"], lw=1.9)
    ax.plot([s3x - 2.2, s3x + 1.5], [7.8, 7.8], color=theme["sky"], lw=3.0)
    ax.text(s3x - 0.4, 6.7, "K1", fontsize=6.4, color=theme["blue"], fontweight="bold", ha="center")
    ax.text(s3x, 3.6, "多模态信号\n反向编码", ha="center", va="center", fontsize=8.8, color="#1F1F1F", linespacing=1.2)

    # Connector arrow 3
    ax.annotate("", xy=(83.6, 16.5), xytext=(79.6, 16.5), arrowprops=dict(arrowstyle="-|>", color="#1E1E1E", lw=1.45, mutation_scale=12))

    # 5. Step 4: Split & pool ×2
    s4x = 92.2
    top_cols = [theme["nodes"][1], theme["nodes"][4], theme["nodes"][2], theme["nodes"][3]]
    bot_cols = [theme["nodes"][3], theme["nodes"][4], theme["nodes"][6], theme["nodes"][5]]
    xs_w = np.linspace(s4x - 5.9, s4x + 5.9, 4)
    for xw, c in zip(xs_w, top_cols):
        _draw_well(ax, xw, 22.8, w=3.1, h=4.7, node_col=c)
    # double vertical arrows
    ax.annotate("", xy=(s4x - 0.9, 15.2), xytext=(s4x - 0.9, 19.3), arrowprops=dict(arrowstyle="-|>", color="#222222", lw=1.15, mutation_scale=9))
    ax.annotate("", xy=(s4x + 0.9, 19.3), xytext=(s4x + 0.9, 15.2), arrowprops=dict(arrowstyle="-|>", color="#222222", lw=1.15, mutation_scale=9))
    for xw, c in zip(xs_w, bot_cols):
        _draw_well(ax, xw, 11.7, w=3.1, h=4.7, node_col=c)
    ax.text(s4x, 3.6, "分批拆合与\n双重编码连接 ×2", ha="center", va="center", fontsize=8.6, color="#1F1F1F", linespacing=1.2)

    # Connector arrow 4
    ax.annotate("", xy=(104.2, 16.5), xytext=(100.2, 16.5), arrowprops=dict(arrowstyle="-|>", color="#1E1E1E", lw=1.45, mutation_scale=12))

    # 6. Step 5: Tag conjugation with yellow beads
    s5x = 112.0
    ax.text(s5x + 1.0, 22.8, "捕获标签", ha="center", va="center", fontsize=8.0, color="#222222")
    for ty, bx_list in [(17.4, [s5x - 3.0]), (11.2, [s5x + 0.8, s5x + 3.2])]:
        ax.plot([s5x - 6.2, s5x + 6.0], [ty, ty], color=theme["orange"], lw=1.8, zorder=3)
        ax.plot([s5x - 6.2, s5x + 6.0], [ty - 1.5, ty - 1.5], color=theme["soft_coral"], lw=1.4, zorder=3)
        ax.plot([s5x + 5.1, s5x + 6.4], [ty - 1.5, ty - 2.3], color=theme["blue"], lw=1.4, zorder=4)
        for bx in bx_list:
            ax.plot([bx, bx], [ty + 0.1, ty + 1.9], color="#333333", lw=1.0, zorder=4)
            ax.add_patch(Circle((bx, ty + 2.7), 1.05, facecolor=theme["gold"], edgecolor="#333333", lw=0.8, zorder=5))
            ax.text(bx, ty - 0.15, "M", fontsize=5.8, fontweight="bold", ha="center", va="center", color=theme["crimson"],
                    bbox=dict(boxstyle="round,pad=0.1", fc="#FFFFFF", ec="none"), zorder=6)
    ax.text(s5x, 3.6, "靶向偶联\n磁珠标签修饰", ha="center", va="center", fontsize=8.8, color="#1F1F1F", linespacing=1.2)

    # Connector arrow 5
    ax.annotate("", xy=(122.4, 16.5), xytext=(119.0, 16.5), arrowprops=dict(arrowstyle="-|>", color="#1E1E1E", lw=1.45, mutation_scale=12))

    # 7. Step 6: Microtubes
    s6x = 127.2
    _draw_microtube(ax, s6x - 2.1, 13.8, angle_deg=-26, scale=0.88, pellet_col=theme["crimson"])
    _draw_microtube(ax, s6x + 0.8, 16.4, angle_deg=-26, scale=0.92, pellet_col=theme["crimson"])
    _draw_microtube(ax, s6x + 3.4, 19.6, angle_deg=-26, scale=0.96, pellet_col=theme["crimson"])
    ax.text(s6x + 0.5, 3.6, "通道解离\n亲和捕获分离", ha="center", va="center", fontsize=8.8, color="#1F1F1F", linespacing=1.2)

    # Output branching arrows
    ax.annotate("", xy=(135.4, 24.4), xytext=(131.6, 18.8), arrowprops=dict(arrowstyle="-|>", color="#222222", lw=1.25, mutation_scale=9))
    ax.annotate("", xy=(135.4, 12.6), xytext=(131.6, 16.2), arrowprops=dict(arrowstyle="-|>", color="#222222", lw=1.25, mutation_scale=9))

    ax.text(136.0, 24.6, "捕获\n珠相", ha="left", va="center", fontsize=8.0, color="#1F1F1F", fontweight="bold", linespacing=1.15)
    ax.annotate("", xy=(141.8, 27.6), xytext=(139.0, 25.5), arrowprops=dict(arrowstyle="-|>", color="#333333", lw=1.1, mutation_scale=8))
    ax.annotate("", xy=(141.8, 20.6), xytext=(139.0, 23.6), arrowprops=dict(arrowstyle="-|>", color="#333333", lw=1.1, mutation_scale=8))
    ax.text(142.2, 27.8, "动态信号\n文库构建", ha="left", va="center", fontsize=8.1, color="#1F1F1F", linespacing=1.18)
    ax.text(142.2, 20.4, "引导序列\n文库构建", ha="left", va="center", fontsize=8.1, color="#1F1F1F", linespacing=1.18)

    ax.text(136.0, 12.4, "上清\n液相", ha="left", va="center", fontsize=8.0, color="#1F1F1F", fontweight="bold", linespacing=1.15)
    ax.annotate("", xy=(141.8, 10.6), xytext=(139.0, 11.8), arrowprops=dict(arrowstyle="-|>", color="#333333", lw=1.1, mutation_scale=8))
    ax.annotate("", xy=(141.8, 4.4), xytext=(139.0, 11.2), arrowprops=dict(arrowstyle="-|>", color="#333333", lw=1.1, mutation_scale=8))
    ax.text(142.2, 10.8, "开放度\n文库构建", ha="left", va="center", fontsize=8.1, color="#1F1F1F", linespacing=1.18)
    ax.text(142.2, 4.2, "存量背景\n文库构建", ha="left", va="center", fontsize=8.1, color="#1F1F1F", linespacing=1.18)


def _styled_box(ax, data, positions, colors, width=0.33, flier_size=1.4):
    bp = ax.boxplot(
        data,
        positions=positions,
        widths=width,
        patch_artist=True,
        showfliers=True,
        flierprops=dict(marker="o", markersize=flier_size, markerfacecolor="#1E1E1E", markeredgecolor="none", alpha=0.85),
        medianprops=dict(color="#1A1A1A", lw=1.35),
        whiskerprops=dict(color="#2A2A2A", lw=1.0),
        capprops=dict(color="#2A2A2A", lw=1.0),
    )
    for patch, col in zip(bp["boxes"], colors):
        patch.set_facecolor(col)
        patch.set_edgecolor("#222222")
        patch.set_linewidth(1.0)
    return bp


def _panel_b(fig, theme, rng):
    ax = fig.add_axes([0.048, 0.392, 0.125, 0.215])
    # Unlabelled: near 0.5-1.5% with outliers up to 11
    u_a = np.clip(np.concatenate([rng.normal(1.0, 0.7, 360), rng.uniform(3.5, 11.5, 22)]), 0.0, 12.0)
    u_b = np.clip(np.concatenate([rng.normal(0.7, 0.5, 360), rng.uniform(2.8, 11.8, 25)]), 0.0, 12.0)
    # Labelled: A ~27%, B ~13.5%
    l_a = np.clip(np.concatenate([rng.normal(27.2, 5.2, 360), rng.uniform(3, 10, 18), rng.uniform(41, 44, 6)]), 1.5, 45.0)
    l_b = np.clip(np.concatenate([rng.normal(13.5, 3.0, 360), rng.uniform(2.5, 6, 12), rng.uniform(39, 42, 3)]), 1.5, 43.0)

    c_a, c_b = theme["coral"], theme["pink"]
    _styled_box(ax, [u_a, u_b, l_a, l_b], [0.82, 1.18, 1.82, 2.18], [c_a, c_b, c_a, c_b], width=0.34, flier_size=1.35)

    ax.set_xticks([1.0, 2.0])
    ax.set_xticklabels(["未标记", "已标记"], fontsize=8.8)
    ax.set_yticks([0, 10, 20, 30, 40])
    ax.set_ylim(-1.0, 46.5)
    ax.set_xlim(0.45, 2.55)
    ax.set_ylabel("新增信号占比 (%)", fontsize=9.0, labelpad=3)
    ax.tick_params(axis="both", labelsize=8.3, length=3.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    h1 = mpatches.Patch(facecolor=c_a, edgecolor="#222222", lw=0.9, label="系统A")
    h2 = mpatches.Patch(facecolor=c_b, edgecolor="#222222", lw=0.9, label="系统B")
    ax.legend(handles=[h1, h2], loc="upper center", bbox_to_anchor=(0.48, 1.17), ncol=2, frameon=False, fontsize=8.2, handlelength=1.1, columnspacing=1.0)


def _panel_c(fig, theme, rng):
    ax = fig.add_axes([0.232, 0.392, 0.125, 0.215])
    la = np.clip(np.concatenate([rng.normal(24.0, 4.8, 360), rng.uniform(37, 57, 45)]), 10, 62)
    ua = np.clip(np.concatenate([rng.normal(58.5, 6.2, 360), rng.uniform(22, 42, 38), rng.uniform(76, 84, 6)]), 20, 86)
    lb = np.clip(np.concatenate([rng.normal(29.8, 6.5, 360), rng.uniform(47, 63, 25)]), 10, 66)
    ub = np.clip(np.concatenate([rng.normal(63.2, 4.6, 360), rng.uniform(38, 52, 22)]), 36, 80)

    c_lab, c_unlab = theme["orange"], theme["blue"]
    _styled_box(ax, [la, ua, lb, ub], [0.82, 1.18, 1.82, 2.18], [c_lab, c_unlab, c_lab, c_unlab], width=0.34, flier_size=1.35)

    ax.set_xticks([1.0, 2.0])
    ax.set_xticklabels(["系统A", "系统B"], fontsize=8.8)
    ax.set_yticks([0, 20, 40, 60, 80])
    ax.set_ylim(2, 89)
    ax.set_xlim(0.45, 2.55)
    ax.set_ylabel("核心区信号占比 (%)", fontsize=9.0, labelpad=3)
    ax.tick_params(axis="both", labelsize=8.3, length=3.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    h1 = mpatches.Patch(facecolor=c_lab, edgecolor="#222222", lw=0.9, label="已标记")
    h2 = mpatches.Patch(facecolor=c_unlab, edgecolor="#222222", lw=0.9, label="未标记")
    ax.legend(handles=[h1, h2], loc="upper center", bbox_to_anchor=(0.48, 1.17), ncol=2, frameon=False, fontsize=8.2, handlelength=1.1, columnspacing=1.0)


def _panel_d(fig, theme):
    # Top block
    ax_t = fig.add_axes([0.526, 0.528, 0.094, 0.088])
    labels_t = ["核心耦合活性", "节律稳态调控", "级联转移修饰", "协同调控因子"]
    vals_t = [3.5, 5.1, 5.1, 12.1]
    y_t = np.arange(len(labels_t))
    ax_t.barh(y_t, vals_t, height=0.80, color=theme["bar_top"][::-1], edgecolor="none")
    ax_t.set_yticks(y_t)
    ax_t.set_yticklabels(labels_t, fontsize=8.4, color="#1F1F1F")
    ax_t.set_xticks([0, 5, 10])
    ax_t.set_xlim(0, 12.8)
    ax_t.tick_params(axis="x", labelsize=8.0, length=3)
    ax_t.tick_params(axis="y", length=0, pad=4)
    ax_t.spines["top"].set_visible(False)
    ax_t.spines["right"].set_visible(False)
    ax_t.set_title("高动态信号特征富集", fontsize=8.8, loc="right", x=1.02, pad=7, color="#1F1F1F")

    # Bottom block
    ax_b = fig.add_axes([0.526, 0.386, 0.094, 0.088])
    labels_b = ["能量转换响应", "冗余结构缓冲", "结构骨架组装", "边界锚定结合"]
    vals_b = [2.1, 3.6, 5.2, 10.6]
    y_b = np.arange(len(labels_b))
    ax_b.barh(y_b, vals_b, height=0.80, color=theme["bar_bot"][::-1], edgecolor="none")
    ax_b.set_yticks(y_b)
    ax_b.set_yticklabels(labels_b, fontsize=8.4, color="#1F1F1F")
    ax_b.set_xticks([0, 3, 6, 9])
    ax_b.set_xlim(0, 11.2)
    ax_b.tick_params(axis="x", labelsize=8.0, length=3)
    ax_b.tick_params(axis="y", length=0, pad=4)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.set_title("低动态信号特征富集", fontsize=8.8, loc="right", x=1.02, pad=7, color="#1F1F1F")
    ax_b.set_xlabel(r"$-\log_{10}(\mathrm{FDR})$", fontsize=8.6, labelpad=3)

    # Underline + sub-label on left of bottom axis
    fig.lines.append(
        plt.Line2D([0.402, 0.518], [0.388, 0.388], transform=fig.transFigure, color="#333333", lw=0.8)
    )
    fig.text(0.460, 0.369, "显著富集功能项", ha="center", va="center", fontsize=8.6, color="#1F1F1F")


def _panel_e(fig, theme):
    ax = fig.add_axes([0.672, 0.392, 0.108, 0.215])
    x = np.linspace(-2.0, 2.0, 400)
    # Sharp peak at 0 + right shoulder + smooth tails matching reference
    base = 0.72 + 0.55 * np.exp(-0.5 * (x / 1.15) ** 2)
    main_pk = 3.92 * np.exp(-0.5 * ((x - 0.05) / 0.22) ** 2)
    shoulder_l = 0.70 * np.exp(-0.5 * ((x + 0.55) / 0.35) ** 2)
    shoulder_r = 1.05 * np.exp(-0.5 * ((x - 0.62) / 0.19) ** 2)
    tail_r = 0.65 * np.exp(-0.5 * ((x - 1.05) / 0.32) ** 2)
    y = base + main_pk + shoulder_l + shoulder_r + tail_r
    y += 0.04 * np.sin(9 * x) * np.exp(-x * x * 0.4)

    ax.plot(x, y, color=theme["orange"], lw=2.0, solid_capstyle="round")
    ax.set_xticks([-2.0, 0.0, 2.0])
    ax.set_xticklabels(["-2k", "基准位", "+2k"], fontsize=8.4)
    ax.set_yticks([1, 2, 3, 4, 5])
    ax.set_ylim(0.55, 5.7)
    ax.set_xlim(-2.2, 2.2)
    ax.set_ylabel("标准化开放度信号", fontsize=9.0, labelpad=4)
    ax.tick_params(axis="both", labelsize=8.3, length=3.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def _panel_f(fig, theme, rng):
    # Clean crisp oblique 3D cube in 2D axes for razor-sharp Nature typography
    ax = fig.add_axes([0.800, 0.368, 0.194, 0.254])
    ax.axis("off")

    # Oblique projection: x right, y up-right (gentler slope for clear label separation), z straight up
    def proj(x, y, z):
        px = x + 0.34 * y
        py = 0.38 * y + 0.86 * z
        return px, py

    # Cube faces/edges
    c000 = proj(0, 0, 0)
    c100 = proj(100, 0, 0)
    c110 = proj(100, 100, 0)
    c010 = proj(0, 100, 0)
    c001 = proj(0, 0, 100)
    c101 = proj(100, 0, 100)
    c111 = proj(100, 100, 100)
    c011 = proj(0, 100, 100)

    # Subtle grid lines on back walls (y=100, x=0) and bottom (z=0)
    for v in (20, 40, 60, 80):
        # bottom face grid
        ax.plot(*zip(proj(v, 0, 0), proj(v, 100, 0)), color="#E6E6E6", lw=0.6, zorder=1)
        ax.plot(*zip(proj(0, v, 0), proj(100, v, 0)), color="#E6E6E6", lw=0.6, zorder=1)
        # back face (y=100) grid
        ax.plot(*zip(proj(v, 100, 0), proj(v, 100, 100)), color="#DCDCDC", lw=0.6, zorder=1)
        ax.plot(*zip(proj(0, 100, v), proj(100, 100, v)), color="#DCDCDC", lw=0.6, zorder=1)
        # left face (x=0) grid
        ax.plot(*zip(proj(0, v, 0), proj(0, v, 100)), color="#DCDCDC", lw=0.6, zorder=1)
        ax.plot(*zip(proj(0, 0, v), proj(0, 100, v)), color="#DCDCDC", lw=0.6, zorder=1)

    # Cube outer frame lines
    for a, b in [
        (c000, c100), (c100, c110), (c110, c010), (c010, c000),
        (c001, c101), (c101, c111), (c111, c011), (c011, c001),
        (c000, c001), (c100, c101), (c110, c111), (c010, c011),
    ]:
        ax.plot([a[0], b[0]], [a[1], b[1]], color="#444444", lw=0.8, zorder=2)

    # Dashed diagonal reference line across back/bottom
    ax.plot(*zip(c000, c111), color="#999999", lw=0.75, ls="--", zorder=2)
    ax.plot(*zip(c100, c111), color="#333333", lw=0.75, ls="--", zorder=2)
    ax.plot(*zip(c011, c111), color="#333333", lw=0.75, ls="--", zorder=2)

    # Points
    cl1_x = np.clip(rng.normal(2.2, 2.0, 260), 0.2, 9.0)
    cl1_y = np.clip(rng.normal(2.0, 1.8, 260), 0.2, 8.5)
    cl1_z = np.clip(rng.normal(2.2, 1.8, 260), 0.2, 8.0)
    cl2_x = np.clip(rng.normal(98.0, 1.8, 260), 91.0, 99.8)
    cl2_y = np.clip(rng.normal(98.0, 1.8, 260), 91.0, 99.8)
    cl2_z = np.clip(rng.normal(98.0, 1.8, 260), 91.5, 99.8)
    mix_x = np.array([28, 36, 42, 49, 53, 58, 63, 47, 55, 68, 39, 73], dtype=float)
    mix_y = np.array([72, 65, 58, 62, 51, 69, 44, 79, 38, 61, 48, 52], dtype=float)
    mix_z = np.array([45, 54, 49, 63, 74, 58, 68, 42, 52, 76, 39, 65], dtype=float)

    col_a = "#736EB5" if not _is_recolor_mode() else theme["purple"]
    col_b = "#E62E8B" if not _is_recolor_mode() else theme["pink"]
    col_m = "#E6AE2B" if not _is_recolor_mode() else theme["gold"]

    px1, py1 = proj(cl1_x, cl1_y, cl1_z)
    px2, py2 = proj(cl2_x, cl2_y, cl2_z)
    pxm, pym = proj(mix_x, mix_y, mix_z)

    ax.scatter(px1, py1, s=11, color=col_a, alpha=0.82, edgecolors="none", zorder=4)
    ax.scatter(pxm, pym, s=18, color=col_m, alpha=0.92, edgecolors="#8A6810", linewidths=0.3, zorder=5)
    ax.scatter(px2, py2, s=11, color=col_b, alpha=0.88, edgecolors="none", zorder=6)

    # Ticks on X axis (bottom front)
    for v in (0, 20, 40, 60, 80, 100):
        tx, ty = proj(v, 0, 0)
        ax.plot([tx, tx], [ty, ty - 2.6], color="#333333", lw=0.75)
        ax.text(tx, ty - 5.0, str(v), ha="center", va="top", fontsize=6.8, color="#222222")
    ax.text(50, -17.0, "存量背景占比 (%)", ha="center", va="top", fontsize=8.1, color="#1F1F1F")

    # Ticks on Y axis (right receding edge) — placed cleanly below-right so zero overlap with Z ticks
    for v in (20, 40, 60, 80, 100):
        tx, ty = proj(100, v, 0)
        ax.plot([tx, tx + 1.9], [ty, ty - 1.6], color="#333333", lw=0.75)
        ax.text(tx + 2.4, ty - 2.8, str(v), ha="left", va="top", fontsize=6.5, color="#222222")
    # Clean horizontal two-line Y label positioned below Z=0 and right of Y ticks (zero axis-aligned bbox overlap)
    ax.text(146, 12, "动态信号\n占比 (%)", ha="left", va="center", fontsize=7.6, color="#1F1F1F", linespacing=1.15)

    # Ticks on Z axis (rightmost vertical edge)
    for v in (0, 20, 40, 60, 80, 100):
        tx, ty = proj(100, 100, v)
        ax.plot([tx, tx + 2.6], [ty, ty], color="#333333", lw=0.75)
        ax.text(tx + 4.2, ty, str(v), ha="left", va="center", fontsize=6.6, color="#222222")
    zmx, zmy = proj(100, 100, 50)
    ax.text(zmx + 25.0, zmy, "开放度占比 (%)", ha="center", va="center", fontsize=7.8, color="#1F1F1F", rotation=90)

    # Legend box inside top-left of cube
    handles = [
        plt.Line2D([], [], marker="o", linestyle="None", markersize=4.6, color=col_a, label="簇群甲 (n=778; 45.4%)"),
        plt.Line2D([], [], marker="o", linestyle="None", markersize=4.6, color=col_b, label="簇群乙 (n=924; 53.9%)"),
        plt.Line2D([], [], marker="o", linestyle="None", markersize=4.6, color=col_m, label="混合态 (n=12; 0.7%)"),
    ]
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.01, 0.96), frameon=True,
              facecolor="#FFFFFF", edgecolor="#777777", framealpha=0.95, fontsize=6.5,
              handletextpad=0.35, borderpad=0.38, labelspacing=0.3)

    ax.set_xlim(-6, 178)
    ax.set_ylim(-26, 134)


def _synth_coverage(n, peaks, noise_amp=0.05, rng=None):
    x = np.linspace(0, 1, n)
    y = np.abs(rng.normal(0.0, noise_amp, n))
    for pos, height, width in peaks:
        y += height * np.exp(-0.5 * ((x - pos) / width) ** 2) * (0.65 + 0.55 * rng.random(n))
    return x, np.clip(y, 0.0, None)


def _panel_g(fig, theme, rng):
    left, width = 0.072, 0.358
    bottoms = [0.242, 0.194, 0.146, 0.098, 0.050, 0.008]
    heights = [0.044, 0.044, 0.044, 0.044, 0.044, 0.036]
    # Shift all up slightly to leave clean bottom padding
    bottoms = [b + 0.022 for b in bottoms]

    n = 480
    rna_peaks = [
        (0.04, 0.9, 0.016), (0.09, 0.6, 0.012), (0.14, 0.75, 0.015), (0.19, 0.85, 0.013),
        (0.26, 0.95, 0.018), (0.31, 0.70, 0.015), (0.36, 1.35, 0.006),
        (0.41, 0.55, 0.012), (0.52, 0.90, 0.016), (0.58, 0.62, 0.014), (0.66, 0.45, 0.012),
        (0.79, 0.60, 0.014), (0.90, 0.25, 0.032),
    ]
    atac_peaks = [
        (0.05, 0.65, 0.005), (0.13, 0.35, 0.004), (0.21, 0.48, 0.005), (0.34, 1.05, 0.004),
        (0.46, 0.42, 0.004), (0.58, 0.70, 0.005), (0.66, 0.36, 0.004), (0.76, 0.45, 0.004),
        (0.84, 0.38, 0.004), (0.94, 0.58, 0.004), (0.99, 0.92, 0.003),
    ]

    track_specs = [
        ("本方法\n动态信号", theme["orange"], _synth_coverage(n, rna_peaks, 0.06, rng), True),
        ("本方法\n背景信号", theme["gold"], _synth_coverage(n, [(p, h * 0.88, w) for p, h, w in rna_peaks], 0.05, rng), True),
        ("基线方案\n综合信号", theme["crimson"], _synth_coverage(n, [(p + 0.004, h * 0.85, w * 0.9) for p, h, w in rna_peaks], 0.05, rng), True),
        ("本方法\n开放度", theme["teal"], _synth_coverage(n, atac_peaks, 0.09, rng), False),
        ("基线方案\n开放度", theme["blue"], _synth_coverage(n, [(p + 0.002, h * 0.92, w * 0.85) for p, h, w in atac_peaks], 0.09, rng), False),
    ]

    for i, (label, col, (x, y), shaded) in enumerate(track_specs):
        ax = fig.add_axes([left, bottoms[i], width, heights[i]])
        if shaded:
            ax.axvspan(0.39, 0.44, color="#E2E2E2", zorder=0)
            ax.axvspan(0.85, 0.96, color="#E2E2E2", zorder=0)
        ax.fill_between(x, 0, y, color=col, lw=0.0, alpha=0.95, zorder=2)
        ax.plot(x, y, color=col, lw=0.5, zorder=3)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, max(y.max() * 1.12, 1.0))
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ("top", "right", "left"):
            ax.spines[sp].set_visible(False)
        ax.spines["bottom"].set_linestyle("--")
        ax.spines["bottom"].set_color("#444444")
        ax.spines["bottom"].set_linewidth(0.8)
        ax.text(-0.025, 0.5, label, transform=ax.transAxes, ha="right", va="center", fontsize=7.6, color="#1F1F1F", linespacing=1.15)

    # Bottom reference segment annotation track
    ax_ref = fig.add_axes([left, bottoms[5], width, heights[5]])
    ax_ref.set_xlim(0, 1)
    ax_ref.set_ylim(0, 1)
    ax_ref.axis("off")
    segs = [
        (0.01, 0.11, 0.72, 1, [0.02, 0.04, 0.07, 0.09]),
        (0.15, 0.34, 0.70, -1, [0.16, 0.21, 0.25, 0.29, 0.31, 0.33]),
        (0.36, 0.44, 0.30, -1, [0.37, 0.40, 0.43]),
        (0.49, 0.55, 0.78, 1, [0.50, 0.53]),
        (0.56, 0.63, 0.28, -1, [0.57, 0.59, 0.61]),
        (0.65, 0.69, 0.72, 1, [0.66, 0.68]),
        (0.72, 0.79, 0.28, 1, [0.73, 0.76, 0.78]),
        (0.80, 0.99, 0.70, -1, [0.81, 0.85, 0.89, 0.92, 0.96, 0.98]),
    ]
    ref_col = theme["purple"]
    for x0, x1, ymid, direc, exons in segs:
        ax_ref.plot([x0, x1], [ymid, ymid], color=ref_col, lw=1.0, zorder=2)
        for ex in exons:
            ax_ref.add_patch(Rectangle((ex - 0.007, ymid - 0.16), 0.015, 0.32, facecolor=ref_col, edgecolor="none", zorder=3))
        # tiny direction chevrons
        for cx in np.linspace(x0 + 0.02, x1 - 0.02, max(1, int((x1 - x0) / 0.04))):
            dx = 0.008 * direc
            ax_ref.plot([cx - dx, cx, cx - dx], [ymid + 0.09, ymid, ymid - 0.09], color=ref_col, lw=0.75, zorder=4)
    ax_ref.text(-0.025, 0.5, "参考区段\n注释", transform=ax_ref.transAxes, ha="right", va="center", fontsize=7.6, color="#1F1F1F", linespacing=1.15)


def _arrow_block(ax, x0, x1, y0, h, color, label, text_col="#1F1F1F", fs=8.0, tip=1.8, left_notch=False):
    ym = y0 + h / 2.0
    if left_notch:
        pts = [(x0, y0 + h), (x1 - tip, y0 + h), (x1, ym), (x1 - tip, y0), (x0, y0), (x0 + tip * 0.65, ym)]
    else:
        pts = [(x0, y0 + h), (x1 - tip, y0 + h), (x1, ym), (x1 - tip, y0), (x0, y0)]
    ax.add_patch(Polygon(pts, closed=True, facecolor=color, edgecolor="#FFFFFF", lw=0.6, zorder=3))
    cx = 0.5 * (x0 + x1) - tip * 0.22
    ax.text(cx, ym, label, ha="center", va="center", fontsize=fs, color=text_col, zorder=5)


def _panel_h(fig, theme):
    ax = fig.add_axes([0.450, 0.190, 0.542, 0.118])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 22)
    ax.axis("off")

    # Top construct row
    y1, h1 = 13.8, 5.2
    blocks = [
        (0.0, 9.8, theme["soft_coral"], "起始端", "rect"),
        (9.8, 28.2, theme["brown"], "主启动模块", "arrow"),
        (29.0, 41.2, theme["soft_gold"], "筛选模块", "rect"),
        (41.2, 46.2, theme["coral"], "间隔", "rect"),
        (46.2, 57.6, theme["soft_green"], "报告模块", "rect"),
        (57.6, 70.6, "#DCDCDC", "稳定区", "rect"),
        (70.6, 89.2, theme["gold"], "引导阵列", "rect"),
        (89.2, 99.6, theme["soft_coral"], "终止端", "rect"),
    ]
    for x0, x1, col, lbl, kind in blocks:
        if kind == "arrow":
            _arrow_block(ax, x0, x1, y1, h1, col, lbl, text_col="#FFFFFF", fs=8.0, tip=2.3)
        else:
            ax.add_patch(Rectangle((x0, y1), x1 - x0, h1, facecolor=col, edgecolor="#FFFFFF", lw=0.6, zorder=3))
            if lbl == "引导阵列":
                # subtle colored internal divider ticks
                ax.add_patch(Rectangle((x0 + 0.6, y1), 1.6, h1, facecolor=theme["soft_blue"], edgecolor="none", zorder=3.1))
                ax.add_patch(Rectangle((x0 + 3.0, y1), 2.0, h1, facecolor=theme["lavender"], edgecolor="none", zorder=3.1))
                ax.add_patch(Rectangle((x0 + 13.6, y1), 1.6, h1, facecolor=theme["soft_pink"], edgecolor="none", zorder=3.1))
                ax.add_patch(Rectangle((x0 + 16.0, y1), 1.8, h1, facecolor=theme["soft_purple"], edgecolor="none", zorder=3.1))
                ax.text(0.5 * (x0 + x1), y1 + h1 / 2.0, lbl, ha="center", va="center", fontsize=8.0, color="#1F1F1F", zorder=5,
                        bbox=dict(boxstyle="round,pad=0.1", fc=col, ec="none", alpha=0.72))
            else:
                ax.text(0.5 * (x0 + x1), y1 + h1 / 2.0, lbl, ha="center", va="center", fontsize=7.8, color="#1F1F1F", zorder=5)

    # Bottom zoomed dual-guide vector row
    ax.text(10.0, 7.6, "本方法\n双通道引导载体", ha="center", va="center", fontsize=8.2, color="#1F1F1F", linespacing=1.2)
    y2, h2 = 5.2, 4.9
    _arrow_block(ax, 21.0, 35.8, y2, h2, theme["soft_blue"], "启动器U1", fs=7.8, tip=2.0)
    ax.add_patch(Rectangle((35.8, y2), 10.6, h2, facecolor=theme["sky"], edgecolor="#FFFFFF", lw=0.6, zorder=3))
    ax.text(41.1, y2 + h2 / 2.0, "引导1", ha="center", va="center", fontsize=7.8, color="#1F1F1F", zorder=5)
    ax.add_patch(Rectangle((46.4, y2), 13.0, h2, facecolor=theme["lavender"], edgecolor="#FFFFFF", lw=0.6, zorder=3))
    ax.text(52.9, y2 + h2 / 2.0, "支架1", ha="center", va="center", fontsize=7.8, color="#1F1F1F", zorder=5)

    _arrow_block(ax, 59.4, 74.6, y2, h2, theme["soft_pink"], "启动器H2", fs=7.8, tip=2.0)
    ax.add_patch(Rectangle((74.6, y2), 11.4, h2, facecolor=theme["sky"], edgecolor="#FFFFFF", lw=0.6, zorder=3))
    ax.text(80.3, y2 + h2 / 2.0, "引导2", ha="center", va="center", fontsize=7.8, color="#1F1F1F", zorder=5)
    ax.add_patch(Rectangle((86.0, y2), 13.6, h2, facecolor=theme["soft_purple"], edgecolor="#FFFFFF", lw=0.6, zorder=3))
    ax.text(92.8, y2 + h2 / 2.0, "支架2", ha="center", va="center", fontsize=7.8, color="#1F1F1F", zorder=5)

    # Underline targeting bars
    ax.add_patch(Rectangle((46.6, 3.6), 12.6, 0.85, facecolor=theme["purple"], edgecolor="none", alpha=0.85))
    ax.text(52.9, 1.7, "目标位点1", ha="center", va="center", fontsize=7.4, color="#222222")
    ax.add_patch(Rectangle((86.2, 3.6), 13.2, 0.85, facecolor=theme["purple"], edgecolor="none", alpha=0.85))
    ax.text(92.8, 1.7, "目标位点2（可选）", ha="center", va="center", fontsize=7.4, color="#222222")


def _panel_i(fig, theme, rng):
    left, width = 0.482, 0.125
    b_ntc, b_ko, b_ref = 0.106, 0.062, 0.028
    h_trk = 0.036

    x = np.linspace(0, 1, 200)
    # NTC has strong peak at ~0.62 and low bump at 0.28
    y_ntc = 0.12 + 1.05 * np.exp(-0.5 * ((x - 0.62) / 0.055) ** 2) + 0.28 * np.exp(-0.5 * ((x - 0.28) / 0.07) ** 2)
    y_ntc *= 0.82 + 0.25 * rng.random(200)
    # Perturbed has suppressed signal
    y_ko = 0.05 + 0.14 * np.exp(-0.5 * ((x - 0.62) / 0.05) ** 2)
    y_ko *= 0.75 + 0.35 * rng.random(200)

    ax1 = fig.add_axes([left, b_ntc, width, h_trk])
    ax1.fill_between(x, 0, y_ntc, color=theme["brown"], lw=0.0, alpha=0.95)
    ax1.set_xlim(0, 1)
    ax1.set_ylim(0, 1.4)
    ax1.set_xticks([])
    ax1.set_yticks([])
    for sp in ("top", "right", "left"):
        ax1.spines[sp].set_visible(False)
    ax1.spines["bottom"].set_linestyle("--")
    ax1.spines["bottom"].set_color("#444444")
    ax1.text(-0.08, 0.45, "对照", transform=ax1.transAxes, ha="right", va="center", fontsize=8.1, color="#1F1F1F")

    # Legend swatches above top track
    fig.patches.append(Rectangle((left + 0.002, b_ntc + h_trk + 0.011), 0.013, 0.016, transform=fig.transFigure, facecolor=theme["brown"], edgecolor="none"))
    fig.patches.append(Rectangle((left + 0.018, b_ntc + h_trk + 0.011), 0.013, 0.016, transform=fig.transFigure, facecolor=theme["olive"], edgecolor="none"))
    fig.text(left + 0.036, b_ntc + h_trk + 0.019, "开放度", ha="left", va="center", fontsize=8.0, color="#1F1F1F")

    ax2 = fig.add_axes([left, b_ko, width, h_trk])
    ax2.fill_between(x, 0, y_ko, color=theme["olive"], lw=0.0, alpha=0.95)
    ax2.set_xlim(0, 1)
    ax2.set_ylim(0, 1.4)
    ax2.set_xticks([])
    ax2.set_yticks([])
    for sp in ("top", "right", "left"):
        ax2.spines[sp].set_visible(False)
    ax2.spines["bottom"].set_linestyle("--")
    ax2.spines["bottom"].set_color("#444444")
    ax2.text(-0.08, 0.45, "扰动A", transform=ax2.transAxes, ha="right", va="center", fontsize=8.1, color="#1F1F1F")

    ax3 = fig.add_axes([left, b_ref, width, 0.030])
    ax3.set_xlim(0, 1)
    ax3.set_ylim(0, 1)
    ax3.axis("off")
    ax3.plot([0.0, 0.56], [0.70, 0.70], color=theme["purple"], lw=1.1)
    for cx in (0.12, 0.25, 0.39, 0.51):
        ax3.plot([cx + 0.02, cx, cx + 0.02], [0.80, 0.70, 0.60], color=theme["purple"], lw=0.8)
    ax3.text(0.60, 0.70, "目标区段A", ha="left", va="center", fontsize=7.6, color=theme["purple"], fontweight="bold")
    ax3.plot([0.58, 0.99], [0.22, 0.22], color=theme["purple"], lw=1.1)
    ax3.add_patch(Rectangle((0.68, 0.08), 0.06, 0.28, facecolor=theme["purple"], edgecolor="none"))
    ax3.text(-0.08, 0.5, "参考区段\n注释", transform=ax3.transAxes, ha="right", va="center", fontsize=7.5, color="#1F1F1F", linespacing=1.15)


def _panel_j(fig, theme):
    ax = fig.add_axes([0.678, 0.044, 0.118, 0.105])
    # Top pair (labelled): NTC=1.0, Perturbed=0.13
    # Bottom pair (unlabelled): NTC=1.0, Perturbed=0.14
    y_pos = [0.2, 1.0, 2.2, 3.0]
    vals = [0.14, 1.00, 0.13, 1.00]
    cols = [theme["gold"], theme["gold"], theme["coral"], theme["coral"]]
    ax.barh(y_pos, vals, height=0.72, color=cols, edgecolor="none")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(["扰动A", "对照", "扰动A", "对照"], fontsize=8.0, color="#1F1F1F")
    ax.set_xticks([0, 0.5, 1.0])
    ax.set_xticklabels(["0", "0.5", "1"], fontsize=8.0)
    ax.set_xlim(0, 1.05)
    ax.set_ylim(-0.35, 3.55)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=4)
    ax.tick_params(axis="x", length=3)
    ax.set_xlabel("目标区段A归一化值", fontsize=8.2, labelpad=3)

    h1 = mpatches.Patch(facecolor=theme["coral"], edgecolor="none", label="动态信号")
    h2 = mpatches.Patch(facecolor=theme["gold"], edgecolor="none", label="背景信号")
    ax.legend(handles=[h1, h2], loc="upper center", bbox_to_anchor=(0.45, 1.32), ncol=2, frameon=False,
              fontsize=7.9, handlelength=1.0, handleheight=1.0, columnspacing=1.0)


def _panel_k(fig, theme, rng):
    c1 = theme["soft_blue"]
    c2 = theme["sky"]
    # log-scale positive distributions around 40-60
    s1 = np.exp(rng.normal(np.log(58), 0.50, 320))
    d1 = np.exp(rng.normal(np.log(41), 0.54, 320))
    d2 = np.exp(rng.normal(np.log(56), 0.52, 320))

    ax1 = fig.add_axes([0.862, 0.044, 0.046, 0.105])
    _styled_box(ax1, [s1], [1.0], [c1], width=0.58, flier_size=1.25)
    ax1.set_yscale("log")
    ax1.set_ylim(9, 320)
    ax1.set_yticks([10, 50, 300])
    ax1.set_yticklabels(["10", "50", "300"], fontsize=7.8)
    ax1.set_xticks([1.0])
    ax1.set_xticklabels(["引导1"], fontsize=8.0, rotation=40, ha="right")
    ax1.set_ylabel("单单元引导\n序列计数", fontsize=8.1, labelpad=2, linespacing=1.15)
    ax1.set_title("单通道\n捕获", fontsize=8.1, pad=5, linespacing=1.12)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.tick_params(axis="y", which="minor", length=0)

    ax2 = fig.add_axes([0.922, 0.044, 0.068, 0.105])
    _styled_box(ax2, [d1, d2], [1.0, 2.0], [c1, c2], width=0.68, flier_size=1.25)
    ax2.set_yscale("log")
    ax2.set_ylim(9, 320)
    ax2.set_yticks([])
    ax2.set_xticks([1.0, 2.0])
    ax2.set_xticklabels(["引导1", "引导2"], fontsize=8.0, rotation=40, ha="right")
    ax2.set_title("双通道\n捕获", fontsize=8.1, pad=5, linespacing=1.12)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.tick_params(axis="y", which="minor", length=0)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(42)
    theme = _get_theme()

    fig = plt.figure(figsize=(15.0, 10.0), facecolor="#FFFFFF")

    _panel_a(fig, theme)
    _panel_b(fig, theme, rng)
    _panel_c(fig, theme, rng)
    _panel_d(fig, theme)
    _panel_e(fig, theme)
    _panel_f(fig, theme, rng)
    _panel_g(fig, theme, rng)
    _panel_h(fig, theme)
    _panel_i(fig, theme, rng)
    _panel_j(fig, theme)
    _panel_k(fig, theme, rng)

    # Panel letters a-k
    letters = [
        ("a", 0.008, 0.980),
        ("b", 0.008, 0.630),
        ("c", 0.194, 0.630),
        ("d", 0.376, 0.630),
        ("e", 0.638, 0.630),
        ("f", 0.806, 0.630),
        ("g", 0.008, 0.304),
        ("h", 0.444, 0.304),
        ("i", 0.444, 0.168),
        ("j", 0.626, 0.168),
        ("k", 0.818, 0.168),
    ]
    for ch, lx, ly in letters:
        fig.text(lx, ly, ch, fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
