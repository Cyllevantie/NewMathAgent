import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PolyCollection
from matplotlib.patches import Rectangle
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h):
    return np.array(mcolors.to_rgb(h), dtype=float)


def _blend_stops(vals, stop_pos, stop_colors):
    """Interpolate RGB colors smoothly for an array of scalar values in [0, 1]."""
    v = np.clip(vals, 0.0, 1.0)
    rgb_stops = np.array([_hex_to_rgb(c) for c in stop_colors], dtype=float)
    out = np.empty((len(v), 3), dtype=float)
    for ch in range(3):
        out[:, ch] = np.interp(v, stop_pos, rgb_stops[:, ch])
    return np.clip(out, 0.0, 1.0)


def _smooth_curve(ctrl_pts, x_eval):
    pts = np.asarray(ctrl_pts, dtype=float)
    interp = PchipInterpolator(pts[:, 0], pts[:, 1])
    return interp(x_eval)


def _build_ribbon_quads(xs, y_bot, y_top, bar_w, color_fn, n_seg=10):
    """Build crisp vertical bar rectangles subdivided vertically for smooth gradient fill."""
    n_bars = len(xs)
    half_w = 0.5 * bar_w
    verts = []
    colors = []
    for i in range(n_bars):
        x0 = xs[i] - half_w
        x1 = xs[i] + half_w
        yb = y_bot[i]
        yt = y_top[i]
        if yt <= yb + 1e-4:
            continue
        edges = np.linspace(yb, yt, n_seg + 1)
        mids = 0.5 * (edges[:-1] + edges[1:])
        cols = color_fn(xs[i], yb, yt, mids)
        for j in range(n_seg):
            y0, y1 = edges[j], edges[j + 1]
            verts.append([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
            colors.append(cols[j])
    return verts, colors


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Check theme recolor hooks
    pal_env = (os.environ.get("NMA_FIG_PALETTE") or "").strip()
    custom_env = (os.environ.get("NMA_FIG_CUSTOM_COLORS") or "").strip()
    cmap_env = (os.environ.get("NMA_FIG_CMAP") or "").strip()
    is_recolor = bool(pal_env or custom_env or cmap_env)

    if is_recolor:
        pal = list(get_palette("auto"))
        while len(pal) < 5:
            pal.extend(pal)
        c_clim_tab = pal[0]
        c_soc_tab = pal[1]
        c_econ_tab = pal[2]
        c_fish_tab = pal[3]
        c_accent = pal[4] if len(pal) > 4 else pal[0]
        cm = plt.get_cmap(cmap_env) if cmap_env else None
    else:
        c_clim_tab = "#E56A13"
        c_soc_tab = "#7CB044"
        c_econ_tab = "#4288C6"
        c_fish_tab = "#274F77"
        c_accent = "#BE1522"
        cm = None

    # Exact aspect ratio matching 2161 x 1432 (ar = 1.509)
    fig = plt.figure(figsize=(10.563, 7.0), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Smooth ribbon envelope control points (x in [0.019, 0.947], y in [0, 1])
    # 1. Climate (warm amber-brown -> taupe-grey)
    clim_top_pts = [
        (0.019, 0.688), (0.048, 0.691), (0.075, 0.671), (0.105, 0.618),
        (0.135, 0.565), (0.165, 0.532), (0.205, 0.525), (0.250, 0.532),
        (0.295, 0.556), (0.335, 0.585), (0.370, 0.592), (0.398, 0.612),
        (0.425, 0.676), (0.460, 0.701), (0.495, 0.694), (0.528, 0.668),
        (0.558, 0.612), (0.590, 0.582), (0.625, 0.642), (0.662, 0.678),
        (0.705, 0.675), (0.748, 0.660), (0.785, 0.620), (0.818, 0.480),
        (0.848, 0.520), (0.880, 0.552), (0.918, 0.550), (0.947, 0.542),
    ]
    clim_bot_pts = [
        (0.019, 0.558), (0.048, 0.562), (0.075, 0.542), (0.105, 0.490),
        (0.135, 0.440), (0.165, 0.415), (0.205, 0.415), (0.250, 0.425),
        (0.295, 0.455), (0.335, 0.480), (0.370, 0.482), (0.398, 0.502),
        (0.425, 0.562), (0.460, 0.588), (0.495, 0.578), (0.528, 0.548),
        (0.558, 0.495), (0.590, 0.465), (0.625, 0.520), (0.662, 0.558),
        (0.705, 0.555), (0.748, 0.540), (0.785, 0.500), (0.818, 0.375),
        (0.848, 0.412), (0.880, 0.440), (0.918, 0.438), (0.947, 0.432),
    ]

    # 2. Economy (cerulean blue peak -> pale ice-blue troughs)
    econ_top_pts = [
        (0.019, 0.480), (0.060, 0.506), (0.105, 0.556), (0.155, 0.602),
        (0.205, 0.626), (0.245, 0.624), (0.285, 0.580), (0.315, 0.465),
        (0.350, 0.482), (0.388, 0.552), (0.430, 0.545), (0.475, 0.505),
        (0.520, 0.458), (0.562, 0.415), (0.600, 0.438), (0.635, 0.565),
        (0.665, 0.728), (0.695, 0.822), (0.722, 0.835), (0.750, 0.788),
        (0.778, 0.675), (0.805, 0.495), (0.835, 0.388), (0.875, 0.358),
        (0.915, 0.354), (0.947, 0.354),
    ]
    econ_bot_pts = [
        (0.019, 0.352), (0.060, 0.376), (0.105, 0.428), (0.155, 0.478),
        (0.205, 0.502), (0.245, 0.498), (0.285, 0.452), (0.315, 0.348),
        (0.350, 0.365), (0.388, 0.432), (0.430, 0.425), (0.475, 0.382),
        (0.520, 0.338), (0.562, 0.296), (0.600, 0.316), (0.635, 0.425),
        (0.665, 0.578), (0.695, 0.680), (0.722, 0.692), (0.750, 0.635),
        (0.778, 0.495), (0.805, 0.345), (0.835, 0.268), (0.875, 0.245),
        (0.915, 0.242), (0.947, 0.242),
    ]

    # 3. Social (fresh olive-lime green ribbon)
    soc_top_pts = [
        (0.019, 0.460), (0.065, 0.492), (0.115, 0.524), (0.165, 0.556),
        (0.215, 0.576), (0.270, 0.580), (0.330, 0.568), (0.390, 0.548),
        (0.450, 0.522), (0.505, 0.505), (0.552, 0.515), (0.595, 0.592),
        (0.638, 0.692), (0.678, 0.754), (0.718, 0.760), (0.754, 0.718),
        (0.784, 0.595), (0.812, 0.430), (0.842, 0.358), (0.880, 0.342),
        (0.918, 0.340), (0.947, 0.340),
    ]
    soc_bot_pts = [
        (0.019, 0.348), (0.065, 0.376), (0.115, 0.405), (0.165, 0.436),
        (0.215, 0.458), (0.270, 0.464), (0.330, 0.454), (0.390, 0.434),
        (0.450, 0.412), (0.505, 0.395), (0.552, 0.398), (0.595, 0.462),
        (0.638, 0.552), (0.678, 0.618), (0.718, 0.625), (0.754, 0.572),
        (0.784, 0.435), (0.812, 0.295), (0.842, 0.246), (0.880, 0.238),
        (0.918, 0.236), (0.947, 0.236),
    ]

    # 4. Fishery (deep slate navy blue ribbon)
    fish_top_pts = [
        (0.019, 0.358), (0.060, 0.358), (0.105, 0.382), (0.155, 0.425),
        (0.205, 0.495), (0.250, 0.512), (0.305, 0.514), (0.365, 0.516),
        (0.425, 0.518), (0.485, 0.508), (0.545, 0.492), (0.598, 0.468),
        (0.638, 0.452), (0.670, 0.560), (0.700, 0.728), (0.728, 0.764),
        (0.756, 0.720), (0.785, 0.575), (0.815, 0.418), (0.848, 0.358),
        (0.885, 0.348), (0.920, 0.346), (0.947, 0.346),
    ]
    fish_bot_pts = [
        (0.019, 0.250), (0.060, 0.250), (0.105, 0.268), (0.155, 0.308),
        (0.205, 0.362), (0.250, 0.398), (0.305, 0.408), (0.365, 0.408),
        (0.425, 0.410), (0.485, 0.402), (0.545, 0.385), (0.598, 0.345),
        (0.638, 0.312), (0.670, 0.398), (0.700, 0.558), (0.728, 0.602),
        (0.756, 0.550), (0.785, 0.405), (0.815, 0.285), (0.848, 0.246),
        (0.885, 0.238), (0.920, 0.236), (0.947, 0.236),
    ]

    # Sample discrete vertical barcode columns across the timeline
    n_bars = 120
    x_start, x_end = 0.021, 0.945
    dx = (x_end - x_start) / (n_bars - 1)
    bar_w = 0.255 * dx

    base_xs = np.linspace(x_start, x_end, n_bars)
    x_clim = np.clip(base_xs + 0.00 * dx, 0.020, 0.946)
    x_econ = np.clip(base_xs + 0.24 * dx, 0.020, 0.946)
    x_soc = np.clip(base_xs + 0.48 * dx, 0.020, 0.946)
    x_fish = np.clip(base_xs + 0.72 * dx, 0.020, 0.946)

    # Color mapping functions (vertical + horizontal nuance in default mode; vivid theme recolor when env set)
    def clim_color_fn(x, yb, yt, mids):
        if is_recolor:
            c0 = _hex_to_rgb(c_clim_tab)[None, :]
            if cm is None:
                hi = np.clip(c0 * 0.92, 0, 1)
                lo = np.clip(c0 * 0.48 + 0.52, 0, 1)
                t = np.clip((mids - 0.38) / 0.32, 0, 1)[:, None]
                return lo + t * (hi - lo)
            cm_rgb = np.asarray(cm(np.clip((mids - 0.35) / 0.40, 0.10, 0.95)))[:, :3]
            return 0.42 * c0 + 0.58 * cm_rgb
        # Warm amber at higher/warmer zones, cool pale taupe at troughs & far right
        cool_fade = np.clip((x - 0.78) / 0.06, 0.0, 1.0)
        left_warm = np.clip(1.0 - (x - 0.02) / 0.14, 0.0, 1.0) * 0.18
        level = np.clip((mids - 0.43) / 0.28 + left_warm, 0.0, 1.0) * (1.0 - 0.65 * cool_fade)
        return _blend_stops(level, [0.0, 0.35, 0.70, 1.0], ["#C9C3B9", "#CBB394", "#D69049", "#E2761B"])

    def econ_color_fn(x, yb, yt, mids):
        if is_recolor:
            base = _hex_to_rgb(c_econ_tab)[None, :]
            t = np.clip((mids - 0.26) / 0.55, 0.0, 1.0)[:, None]
            lo = np.clip(base * 0.45 + 0.55, 0, 1)
            hi = np.clip(base * 0.96, 0, 1)
            rgb = lo + t * (hi - lo)
            if cm is not None:
                cm_rgb = np.asarray(cm(np.clip((mids - 0.25) / 0.60, 0.05, 0.95)))[:, :3]
                rgb = 0.50 * rgb + 0.50 * cm_rgb
            return rgb
        level = np.clip((mids - 0.25) / 0.56, 0.0, 1.0)
        return _blend_stops(level, [0.0, 0.28, 0.62, 1.0], ["#A9CADC", "#8BB8D6", "#5898CE", "#3C82C2"])

    def soc_color_fn(x, yb, yt, mids):
        if is_recolor:
            base = _hex_to_rgb(c_soc_tab)[None, :]
            t = np.clip((mids - 0.24) / 0.52, 0.0, 1.0)[:, None]
            lo = np.clip(base * 0.52 + 0.48, 0, 1)
            hi = np.clip(base * 0.94, 0, 1)
            rgb = lo + t * (hi - lo)
            if cm is not None:
                cm_rgb = np.asarray(cm(np.clip((mids - 0.24) / 0.54, 0.05, 0.95)))[:, :3]
                rgb = 0.55 * rgb + 0.45 * cm_rgb
            return rgb
        level = np.clip((mids - 0.24) / 0.52, 0.0, 1.0)
        return _blend_stops(level, [0.0, 0.45, 1.0], ["#97BF72", "#84B254", "#6FA33D"])

    def fish_color_fn(x, yb, yt, mids):
        if is_recolor:
            base = _hex_to_rgb(c_fish_tab)[None, :]
            t = np.clip((mids - 0.24) / 0.52, 0.0, 1.0)[:, None]
            lo = np.clip(base * 0.62 + 0.38, 0, 1)
            hi = np.clip(base * 0.90, 0, 1)
            rgb = lo + t * (hi - lo)
            if cm is not None:
                cm_rgb = np.asarray(cm(np.clip((mids - 0.24) / 0.54, 0.05, 0.95)))[:, :3]
                rgb = 0.60 * rgb + 0.40 * cm_rgb
            return rgb
        level = np.clip((mids - 0.24) / 0.52, 0.0, 1.0)
        return _blend_stops(level, [0.0, 0.5, 1.0], ["#466E93", "#33597D", "#234668"])

    # Build and add ribbon PolyCollections in layered depth order
    specs = [
        (x_clim, clim_bot_pts, clim_top_pts, clim_color_fn, 2.0),
        (x_econ, econ_bot_pts, econ_top_pts, econ_color_fn, 3.0),
        (x_soc, soc_bot_pts, soc_top_pts, soc_color_fn, 4.0),
        (x_fish, fish_bot_pts, fish_top_pts, fish_color_fn, 5.0),
    ]
    for xs, b_pts, t_pts, cfn, zord in specs:
        yb = _smooth_curve(b_pts, xs)
        yt = _smooth_curve(t_pts, xs)
        verts, cols = _build_ribbon_quads(xs, yb, yt, bar_w, cfn, n_seg=10)
        pc = PolyCollection(verts, facecolors=cols, edgecolors="none", linewidths=0.0, zorder=zord, antialiased=True)
        ax.add_collection(pc)

    # Left vertical colored category tabs
    tab_w = 0.0155
    tabs = [
        (0.568, 0.678, c_clim_tab, "气候"),
        (0.402, 0.498, c_soc_tab, "社会"),
        (0.296, 0.398, c_econ_tab, "经济"),
        (0.200, 0.293, c_fish_tab, "渔业"),
    ]
    for y0, y1, color, label in tabs:
        ax.add_patch(Rectangle((0.0, y0), tab_w, y1 - y0, facecolor=color, edgecolor="none", zorder=8))
        ax.text(
            0.5 * tab_w,
            0.5 * (y0 + y1),
            label,
            color="#FFFFFF",
            fontsize=10.0,
            fontweight="normal",
            rotation=90,
            ha="center",
            va="center",
            zorder=9,
        )

    # Red dotted vertical & dog-leg phase dividers
    dot_kw = dict(color=c_accent, linewidth=2.0, linestyle=(0, (0.65, 2.35)), dash_capstyle="round", zorder=10)
    ax.plot([0.019, 0.019], [0.080, 0.848], **dot_kw)
    ax.plot([0.242, 0.242], [0.112, 0.848], **dot_kw)
    # Iconic dog-leg divider separating stagnation and boom phases
    ax.plot([0.565, 0.565, 0.656, 0.656], [0.012, 0.282, 0.282, 0.848], **dot_kw)
    ax.plot([0.806, 0.806], [0.004, 0.848], **dot_kw)
    ax.plot([0.947, 0.947], [0.080, 0.848], **dot_kw)

    # Solid red milestone pins & dots
    pin_kw = dict(color=c_accent, linewidth=2.5, solid_capstyle="round", zorder=11)
    # Pin 1: 1315
    ax.plot([0.214, 0.214], [0.514, 0.820], **pin_kw)
    ax.scatter([0.214], [0.514], s=76, color=c_accent, edgecolors="none", zorder=12)
    ax.text(
        0.203,
        0.812,
        "扩张阶段结束\n1315",
        color="#1A1A1A",
        fontsize=11.0,
        ha="right",
        va="top",
        linespacing=1.28,
        zorder=13,
    )

    # Pin 2: 1520
    ax.plot([0.623, 0.623], [0.502, 0.870], **pin_kw)
    ax.scatter([0.623], [0.502], s=76, color=c_accent, edgecolors="none", zorder=12)
    ax.text(
        0.612,
        0.862,
        "停滞阶段结束\n1520",
        color="#1A1A1A",
        fontsize=11.0,
        ha="right",
        va="top",
        linespacing=1.28,
        zorder=13,
    )

    # Pin 3: 1570
    ax.plot([0.734, 0.734], [0.774, 0.996], **pin_kw)
    ax.scatter([0.734], [0.774], s=76, color=c_accent, edgecolors="none", zorder=12)
    ax.text(
        0.723,
        0.986,
        "繁荣阶段结束\n1570",
        color="#1A1A1A",
        fontsize=11.0,
        ha="right",
        va="top",
        linespacing=1.28,
        zorder=13,
    )

    # Pin 4: Bent pointer line to collapse summary block
    ax.plot([0.776, 0.835, 0.835], [0.495, 0.602, 0.828], **pin_kw)
    ax.scatter([0.776], [0.495], s=76, color=c_accent, edgecolors="none", zorder=12)
    ax.text(
        0.846,
        0.825,
        "过度开发自然资源，\n叠加环境变化与社会\n经济压力，导致资源\n系统崩溃，并产生巨\n大而深远的后果。",
        color="#1A1A1A",
        fontsize=10.6,
        ha="left",
        va="top",
        linespacing=1.45,
        bbox=dict(facecolor="#FFFFFF", alpha=0.90, edgecolor="none", pad=1.2),
        zorder=13,
    )

    # Bottom phase driver bullet lists (no overlap, authentic grouped spacing)
    def draw_text_block(x, y_top, lines, gaps=None, fontsize=9.8, step=0.0255):
        y = y_top
        gaps = gaps or {}
        for idx, line in enumerate(lines):
            if idx in gaps:
                y -= gaps[idx]
            ax.text(
                x,
                y,
                line,
                color="#1A1A1A",
                fontsize=fontsize,
                ha="left",
                va="top",
                zorder=13,
            )
            y -= step

    draw_text_block(
        0.030,
        0.200,
        ["气候转冷", "产量提升", "需求增长", "盐源充足", "劳动力灵活"],
        gaps={1: 0.006, 2: 0.007, 4: 0.005},
        fontsize=9.9,
        step=0.025,
    )

    draw_text_block(
        0.253,
        0.268,
        ["气候多变", "产出停滞", "灾荒/脆弱性/重大危机", "经济萧条", "货币短缺", "战乱频仍"],
        gaps={1: 0.006, 2: 0.006, 3: 0.007, 5: 0.006},
        fontsize=9.9,
        step=0.0245,
    )

    draw_text_block(
        0.576,
        0.260,
        [
            "气候转暖",
            "产量增长",
            "人口规模扩张",
            "需求上升",
            "经济增长",
            "贵金属流入",
            "信用工具创新",
            "劳动力灵活",
            "贸易与盐源便利",
            "和平稳定",
        ],
        gaps={1: 0.005, 2: 0.005, 3: 0.005, 7: 0.006, 9: 0.006},
        fontsize=9.6,
        step=0.0222,
    )

    draw_text_block(
        0.818,
        0.199,
        [
            "气候转冷",
            "系统崩溃",
            "沙丘迁移",
            "基础设施受损",
            "劳动力流失",
            "区域产区兴起",
            "产区缺乏竞争力",
            "高效海域系统成型",
        ],
        gaps={1: 0.005, 2: 0.005, 4: 0.005, 5: 0.006},
        fontsize=9.6,
        step=0.0220,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
