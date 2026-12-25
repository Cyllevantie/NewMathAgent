import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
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


def _resolve_colors():
    """Return node color dictionary, honoring NMA_FIG_* theme recolor hooks."""
    base = {
        "sv": "#44733B",   # 主源输入 (通道 A) - dark forest green
        "op": "#EEE800",   # 预处理层 - vivid yellow
        "asc": "#6EB6F6",  # 上行汇聚 - sky blue
        "so": "#44733B",   # 辅助输入 (通道 B) - dark forest green
        "vp": "#E6A01E",   # 特征映射模块 - golden amber
        "cen": "#F9574E",  # 核心枢纽 - coral red
        "end": "#8973B2",  # 全局调控 - muted violet
        "mot": "#B48667",  # 执行输出 - warm taupe
        "dsc": "#803D3D",  # 下行分发 - deep maroon
        "vc": "#ACF02E",   # 反馈回环 - bright lime green
        "leg": "#595959",  # 图例方块 - charcoal gray
    }

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) < 9:
            pal = list(pal) + list(get_palette("npg"))
        keys = ["op", "asc", "vp", "cen", "vc", "sv", "dsc", "mot", "end"]
        for i, k in enumerate(keys):
            base[k] = pal[i % len(pal)]
        base["so"] = base["sv"]
    elif cmap_env:
        cmap = plt.get_cmap(cmap_env)
        keys = ["sv", "op", "asc", "vp", "cen", "end", "mot", "dsc", "vc"]
        vals = np.linspace(0.08, 0.92, len(keys))
        for k, v in zip(keys, vals):
            base[k] = matplotlib.colors.to_hex(cmap(v))
        base["so"] = base["sv"]

    return base


def _draw_ribbon(ax, x0, y0_top, y0_bot, x1, y1_top, y1_bot, color, alpha=0.50,
                 tension=0.50, zorder=2, n_pts=80):
    """Draw a smooth cubic-Bezier Sankey ribbon (top & bottom curves)."""
    t = np.linspace(0.0, 1.0, n_pts)
    dx = (x1 - x0) * tension

    def _cubic(p0, p1, p2, p3):
        u = 1.0 - t
        return (u**3) * p0 + 3 * (u**2) * t * p1 + 3 * u * (t**2) * p2 + (t**3) * p3

    xt = _cubic(x0, x0 + dx, x1 - dx, x1)
    yt = _cubic(y0_top, y0_top, y1_top, y1_top)
    xb = _cubic(x0, x0 + dx, x1 - dx, x1)[::-1]
    yb = _cubic(y0_bot, y0_bot, y1_bot, y1_bot)[::-1]

    xs = np.concatenate([xt, xb])
    ys = np.concatenate([yt, yb])
    verts = np.column_stack([xs, ys])
    poly = mpatches.Polygon(verts, closed=True, facecolor=color, edgecolor="none",
                            alpha=alpha, zorder=zorder, linewidth=0)
    ax.add_patch(poly)


def _draw_feedback_loop(ax, x_right, y_r_top, y_r_bot, x_left, y_l_top, y_l_bot,
                        y_bottom_outer, color, alpha=0.45, zorder=1.5):
    """Draw the smooth bottom U-turn feedback ribbon from VC right edge to Optic left edge."""
    thick_r = y_r_bot - y_r_top
    thick_l = y_l_bot - y_l_top
    thick_b = 0.5 * (thick_r + thick_l)
    y_bottom_inner = y_bottom_outer - thick_b

    # Right semicircle outer and inner radii (centered vertically between entry top and bottom outer)
    ry_c_r = 0.5 * (y_r_top + y_bottom_outer)
    r_out_r = 0.5 * (y_bottom_outer - y_r_top)
    r_in_r = max(2.0, r_out_r - thick_r)
    cy_in_r = 0.5 * (y_r_bot + y_bottom_inner)
    rx_scale_r = 0.96

    # Left semicircle outer and inner radii
    ry_c_l = 0.5 * (y_l_top + y_bottom_outer)
    r_out_l = 0.5 * (y_bottom_outer - y_l_top)
    r_in_l = max(2.0, r_out_l - thick_l)
    cy_in_l = 0.5 * (y_l_bot + y_bottom_inner)
    rx_scale_l = 0.96

    th_r = np.linspace(-np.pi / 2.0, np.pi / 2.0, 64)
    th_l = np.linspace(np.pi / 2.0, 3.0 * np.pi / 2.0, 64)

    # Outer boundary: right-top -> right arc -> bottom -> left arc -> left-top
    xo_r = x_right + r_out_r * rx_scale_r * np.cos(th_r)
    yo_r = ry_c_r + r_out_r * np.sin(th_r)
    xo_l = x_left + r_out_l * rx_scale_l * np.cos(th_l)
    yo_l = ry_c_l + r_out_l * np.sin(th_l)

    # Inner boundary (reversed): left-bot -> left inner arc -> bottom inner -> right inner arc -> right-bot
    xi_l = x_left + r_in_l * rx_scale_l * np.cos(th_l[::-1])
    yi_l = cy_in_l + r_in_l * np.sin(th_l[::-1])
    xi_r = x_right + r_in_r * rx_scale_r * np.cos(th_r[::-1])
    yi_r = cy_in_r + r_in_r * np.sin(th_r[::-1])

    xs = np.concatenate([xo_r, xo_l, xi_l, xi_r])
    ys = np.concatenate([yo_r, yo_l, yi_l, yi_r])
    verts = np.column_stack([xs, ys])
    poly = mpatches.Polygon(verts, closed=True, facecolor=color, edgecolor="none",
                            alpha=alpha, zorder=zorder, linewidth=0)
    ax.add_patch(poly)


def build_figure(out_png: Path):
    W, H = 681.0, 511.0
    fig = plt.figure(figsize=(W / 100.0, H / 100.0), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, W)
    ax.set_ylim(H, 0.0)
    ax.set_aspect("equal")
    ax.axis("off")

    c = _resolve_colors()

    # Invisible full-canvas anchor to lock aspect ratio cleanly with bbox_inches="tight"
    ax.add_patch(mpatches.Rectangle((0, 0), W, H, facecolor="#FFFFFF", edgecolor="none", zorder=0))

    # Node rectangles: (x0, x1, y0, y1) in top-down reference coordinates
    nodes = {
        "sv":  (51.0,  69.0,  211.0, 222.0),  # 主源输入 (通道 A)
        "op":  (145.0, 163.0, 217.0, 375.0),  # 预处理层
        "asc": (280.0, 298.0, 60.0,  104.0),  # 上行汇聚
        "so":  (280.0, 298.0, 111.0, 139.0),  # 辅助输入 (通道 B)
        "vp":  (280.0, 298.0, 145.0, 314.0),  # 特征映射模块
        "cen": (448.0, 466.0, 150.0, 285.0),  # 核心枢纽
        "end": (616.0, 634.0, 72.0,  75.5),   # 全局调控
        "mot": (615.0, 634.0, 113.0, 120.0),  # 执行输出
        "dsc": (616.0, 634.0, 188.0, 259.0),  # 下行分发
        "vc":  (568.0, 586.0, 340.0, 388.0),  # 反馈回环
    }

    # --- 1. Bottom feedback loop (Visual centrifugal -> Optic) ---
    _draw_feedback_loop(
        ax,
        x_right=nodes["vc"][1], y_r_top=345.0, y_r_bot=387.0,
        x_left=nodes["op"][0],  y_l_top=326.0, y_l_bot=368.0,
        y_bottom_outer=429.0,
        color=c["vc"], alpha=0.40, zorder=1.2,
    )

    # --- 2. Primary input flows ---
    # 主源输入 (通道 A) -> 预处理层
    _draw_ribbon(ax, nodes["sv"][1], 211.0, 222.0, nodes["op"][0], 217.0, 228.0,
                 color=c["sv"], alpha=0.46, tension=0.48, zorder=2.0)

    # 预处理层 -> 特征映射模块 (massive yellow flow)
    _draw_ribbon(ax, nodes["op"][1], 217.0, 375.0, nodes["vp"][0], 145.0, 307.0,
                 color=c["op"], alpha=0.45, tension=0.48, zorder=2.0)

    # --- 3. Ascending (上行汇聚) outgoing flows ---
    ax0 = nodes["asc"][1]
    # -> 全局调控 (thin top strand)
    _draw_ribbon(ax, ax0, 60.5, 62.5, nodes["end"][0], 72.0, 73.1,
                 color=c["asc"], alpha=0.58, tension=0.52, zorder=2.2)
    # -> 执行输出 (thin strand)
    _draw_ribbon(ax, ax0, 63.0, 66.0, nodes["mot"][0], 113.0, 115.2,
                 color=c["asc"], alpha=0.55, tension=0.52, zorder=2.2)
    # -> 下行分发 (medium sweeping strand)
    _draw_ribbon(ax, ax0, 68.0, 76.0, nodes["dsc"][0], 188.0, 196.0,
                 color=c["asc"], alpha=0.48, tension=0.50, zorder=2.1)
    # -> 核心枢纽 (main blue ribbon)
    _draw_ribbon(ax, ax0, 76.0, 102.0, nodes["cen"][0], 150.0, 180.0,
                 color=c["asc"], alpha=0.50, tension=0.52, zorder=2.2)
    # -> 反馈回环 (thin diagonal strand dropping behind Central)
    _draw_ribbon(ax, ax0, 102.0, 104.0, nodes["vc"][0], 343.0, 346.0,
                 color=c["asc"], alpha=0.48, tension=0.46, zorder=1.8)

    # --- 4. Sensory other (辅助输入) outgoing flows ---
    sx0 = nodes["so"][1]
    # -> 全局调控 (thin rising strand)
    _draw_ribbon(ax, sx0, 111.0, 112.6, nodes["end"][0], 73.1, 74.1,
                 color=c["so"], alpha=0.55, tension=0.48, zorder=2.4)
    # -> 执行输出 (thin horizontal strand)
    _draw_ribbon(ax, sx0, 112.8, 115.2, nodes["mot"][0], 115.2, 117.2,
                 color=c["so"], alpha=0.55, tension=0.50, zorder=2.4)
    # -> 下行分发 (thin descending strand)
    _draw_ribbon(ax, sx0, 115.5, 118.2, nodes["dsc"][0], 196.0, 199.0,
                 color=c["so"], alpha=0.48, tension=0.50, zorder=2.3)
    # -> 核心枢纽 (broad green ribbon overlapping blue)
    _draw_ribbon(ax, sx0, 118.2, 136.2, nodes["cen"][0], 180.0, 206.0,
                 color=c["so"], alpha=0.44, tension=0.50, zorder=2.3)
    # -> 反馈回环 (thin sweeping strand)
    _draw_ribbon(ax, sx0, 136.2, 138.8, nodes["vc"][0], 346.0, 348.5,
                 color=c["so"], alpha=0.44, tension=0.46, zorder=1.9)

    # --- 5. Visual projection (特征映射模块) outgoing flows ---
    vx0 = nodes["vp"][1]
    # -> 全局调控 (thin rising orange arc)
    _draw_ribbon(ax, vx0, 223.5, 225.2, nodes["end"][0], 74.1, 74.9,
                 color=c["vp"], alpha=0.52, tension=0.48, zorder=2.6)
    # -> 执行输出 (thin orange arc)
    _draw_ribbon(ax, vx0, 225.5, 227.6, nodes["mot"][0], 117.2, 118.7,
                 color=c["vp"], alpha=0.52, tension=0.48, zorder=2.6)
    # -> 下行分发 (slender ribbon crossing Central)
    _draw_ribbon(ax, vx0, 227.8, 232.0, nodes["dsc"][0], 199.0, 204.2,
                 color=c["vp"], alpha=0.55, tension=0.50, zorder=2.6)
    # -> 核心枢纽 (massive amber flow)
    _draw_ribbon(ax, vx0, 232.5, 307.0, nodes["cen"][0], 208.5, 283.0,
                 color=c["vp"], alpha=0.45, tension=0.50, zorder=2.5)
    # -> 反馈回环 (thin bottom amber arc)
    _draw_ribbon(ax, vx0, 307.5, 313.5, nodes["vc"][0], 348.5, 354.5,
                 color=c["vp"], alpha=0.50, tension=0.50, zorder=2.1)

    # --- 6. Central (核心枢纽) outgoing flows ---
    cx0 = nodes["cen"][1]
    # -> 全局调控 (slender coral arc up)
    _draw_ribbon(ax, cx0, 150.0, 152.5, nodes["end"][0], 74.9, 75.8,
                 color=c["cen"], alpha=0.52, tension=0.50, zorder=2.8)
    # -> 执行输出 (medium-slender coral arc up)
    _draw_ribbon(ax, cx0, 152.5, 160.0, nodes["mot"][0], 118.2, 120.2,
                 color=c["cen"], alpha=0.48, tension=0.50, zorder=2.8)
    # -> 下行分发 (massive coral-pink flow)
    _draw_ribbon(ax, cx0, 160.0, 217.0, nodes["dsc"][0], 203.0, 259.0,
                 color=c["cen"], alpha=0.42, tension=0.50, zorder=2.7)
    # -> 反馈回环 (smooth descending coral arc)
    _draw_ribbon(ax, cx0, 213.0, 226.0, nodes["vc"][0], 338.0, 350.0,
                 color=c["cen"], alpha=0.45, tension=0.62, zorder=2.7)

    # --- 7. Draw crisp solid node bars on top ---
    for key, (x0, x1, y0, y1) in nodes.items():
        rect = mpatches.Rectangle(
            (x0, y0), x1 - x0, y1 - y0,
            facecolor=c[key], edgecolor="none", zorder=4.0, linewidth=0
        )
        ax.add_patch(rect)

    # --- 8. Typography (100% Chinese localized & domain-desensitized) ---
    txt_kw = dict(color="#111111", zorder=5.0)

    # Panel identifier
    ax.text(39.0, 56.0, "f", fontsize=17.5, fontweight="bold",
            ha="left", va="center", **txt_kw)

    # Node labels
    ax.text(68.0, 198.0, "主源输入\n(通道 A)", fontsize=12.0, ha="center", va="bottom",
            linespacing=1.18, **txt_kw)
    ax.text(135.0, 296.0, "预处理层", fontsize=12.0, ha="right", va="center", **txt_kw)
    ax.text(271.0, 81.0, "上行汇聚", fontsize=12.0, ha="right", va="center", **txt_kw)
    ax.text(271.0, 125.0, "辅助输入\n(通道 B)", fontsize=11.5, ha="right", va="center",
            linespacing=1.15, **txt_kw)
    ax.text(289.0, 326.0, "特征映射\n模块", fontsize=12.0, ha="center", va="top",
            linespacing=1.18, **txt_kw)
    ax.text(457.0, 295.0, "核心枢纽", fontsize=12.0, ha="center", va="top", **txt_kw)
    ax.text(612.0, 62.0, "全局调控", fontsize=12.0, ha="right", va="bottom", **txt_kw)
    ax.text(616.0, 134.0, "执行输出", fontsize=12.0, ha="right", va="top", **txt_kw)
    ax.text(628.0, 270.0, "下行分发", fontsize=12.0, ha="right", va="top", **txt_kw)
    ax.text(566.0, 444.0, "反馈回环", fontsize=12.0, ha="center", va="top", **txt_kw)

    # Scale bar / legend square
    ax.add_patch(mpatches.Rectangle(
        (153.0, 452.0), 15.5, 13.5,
        facecolor=c["leg"], edgecolor="none", zorder=4.0, linewidth=0
    ))
    ax.text(177.0, 459.0, "400,000 条连接", fontsize=12.0, ha="left", va="center", **txt_kw)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    build_figure(out_png)


if __name__ == "__main__":
    main()
