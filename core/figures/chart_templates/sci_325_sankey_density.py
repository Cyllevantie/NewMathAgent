import os
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _cubic_bezier_ribbon(x0, y0_bot, y0_top, x1, y1_bot, y1_top, n=56):
    t = np.linspace(0.0, 1.0, n)
    s = 3.0 * t**2 - 2.0 * t**3
    xm = 0.5 * (x0 + x1)
    u = 1.0 - t
    x = u**3 * x0 + 3.0 * u**2 * t * xm + 3.0 * u * t**2 * xm + t**3 * x1
    y_top = y0_top + (y1_top - y0_top) * s
    y_bot = y0_bot + (y1_bot - y0_bot) * s
    xs = np.concatenate([x, x[::-1]])
    ys = np.concatenate([y_top, y_bot[::-1]])
    return np.column_stack([xs, ys])


def _layout_nodes(values, y_top, y_bottom, gaps):
    total_val = float(np.sum(values))
    total_gap = float(np.sum(gaps))
    avail_h = (y_top - y_bottom) - total_gap
    scale = avail_h / total_val
    coords = []
    cur_top = y_top
    for i, v in enumerate(values):
        h = v * scale
        coords.append((cur_top - h, cur_top))
        cur_top -= h
        if i < len(gaps):
            cur_top -= gaps[i]
    return coords, scale


def main():
    # Check theme recolor mode
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    is_recolor = bool(pal_env or custom_env or cmap_env)

    # Original sampled vertical bar colors
    orig_left_colors = ["#05AD63", "#8DC540", "#AEB5DB", "#966AA3", "#D56F7E"]
    orig_mid_colors = ["#A18ABA", "#F89F1E", "#F16523", "#97A1D0", "#7A8F72"]
    orig_right_colors = ["#376840", "#B9354D", "#83AA70", "#41632F"]

    if is_recolor:
        if pal_env or custom_env:
            pal = list(get_palette("auto"))
            while len(pal) < 14:
                pal = pal + pal
            left_colors = pal[0:5]
            mid_colors = pal[2:7]
            right_colors = pal[4:8]
            flow_left_colors = pal[0:5]
            flow_mid_colors = pal[2:7]
            flow_alpha = 0.45
        else:
            cmap = plt.get_cmap(cmap_env)
            left_colors = [cmap(v) for v in np.linspace(0.12, 0.88, 5)]
            mid_colors = [cmap(v) for v in np.linspace(0.18, 0.84, 5)]
            right_colors = [cmap(v) for v in np.linspace(0.15, 0.90, 4)]
            flow_left_colors = left_colors
            flow_mid_colors = mid_colors
            flow_alpha = 0.48
        if cmap_env and (pal_env or custom_env):
            cmap = plt.get_cmap(cmap_env)
            flow_left_colors = [cmap(v) for v in np.linspace(0.15, 0.85, 5)]
            flow_mid_colors = [cmap(v) for v in np.linspace(0.20, 0.88, 5)]
            flow_alpha = 0.45
    else:
        left_colors = orig_left_colors
        mid_colors = orig_mid_colors
        right_colors = orig_right_colors
        flow_left_colors = ["#666666"] * 5
        flow_mid_colors = ["#666666"] * 5
        flow_alpha = 0.39

    # Domain-agnostic Chinese labels & exact conservation flow matrices (total = 518)
    left_labels = ["区域 A: 238", "区域 B: 149", "区域 C: 57", "区域 D: 43", "其他: 31"]
    mid_labels = ["主簇群 I: 327", "簇群 II: 69", "簇群 III: 55", "簇群 IV: 45", "簇群 V: 22"]
    right_labels = ["无响应: 169", "1 次: 69", "2–9 次: 218", "10+ 次: 62"]

    L2M = np.array([
        [190, 41,  0,  7,  0],  # 238
        [ 66,  4, 48, 29,  2],  # 149
        [ 27, 10,  3,  5, 12],  # 57
        [ 26, 12,  2,  2,  1],  # 43
        [ 18,  2,  2,  2,  7],  # 31
    ], dtype=float)

    M2R = np.array([
        [138, 36, 131, 22],  # 327
        [ 11, 11,  37, 10],  # 69
        [  8,  9,  29,  9],  # 55
        [ 10,  9,  15, 11],  # 45
        [  2,  4,   6, 10],  # 22
    ], dtype=float)

    left_vals = L2M.sum(axis=1)
    mid_vals = L2M.sum(axis=0)
    right_vals = M2R.sum(axis=0)

    # Coordinate frame matches reference 577 x 529 (y increases upward)
    W, H = 577.0, 529.0
    fig = plt.figure(figsize=(5.77, 5.29), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")

    # Invisible full-canvas anchor to lock aspect ratio under bbox_inches="tight"
    ax.add_patch(Rectangle((0, 0), W, H, facecolor="#FFFFFF", edgecolor="none", zorder=0))

    # Column bar positions (matching sampled pixel centers: 134, 279, 424)
    x_left, x_mid, x_right = 134.0, 279.0, 424.0
    bar_w = 3.2
    half_w = bar_w * 0.5

    # Exact top/bottom y-range (ref image y=124..488 in top-down -> 41..405 in bottom-up)
    y_top = H - 124.0
    y_bot = H - 488.0

    # Exact visual gaps between nodes in each column
    left_gaps = [11.0, 12.0, 13.0, 12.0]
    mid_gaps = [12.0, 11.0, 13.0, 11.0]
    right_gaps = [13.0, 16.0, 17.0]

    left_coords, _ = _layout_nodes(left_vals, y_top, y_bot, left_gaps)
    mid_coords, _ = _layout_nodes(mid_vals, y_top, y_bot, mid_gaps)
    right_coords, _ = _layout_nodes(right_vals, y_top, y_bot, right_gaps)

    # Track outgoing/incoming vertical cursors (top -> bottom)
    l_out = [c[1] for c in left_coords]
    m_in = [c[1] for c in mid_coords]

    # Draw Left -> Middle ribbons
    for i in range(len(left_vals)):
        for j in range(len(mid_vals)):
            v = L2M[i, j]
            if v <= 0:
                continue
            lh = v * ((left_coords[i][1] - left_coords[i][0]) / left_vals[i])
            mh = v * ((mid_coords[j][1] - mid_coords[j][0]) / mid_vals[j])
            y0_top, y0_bot = l_out[i], l_out[i] - lh
            y1_top, y1_bot = m_in[j], m_in[j] - mh
            l_out[i] = y0_bot
            m_in[j] = y1_bot
            pts = _cubic_bezier_ribbon(x_left + half_w, y0_bot, y0_top, x_mid - half_w, y1_bot, y1_top)
            ax.add_patch(Polygon(
                pts, closed=True, facecolor=flow_left_colors[i],
                edgecolor="none", alpha=flow_alpha, linewidth=0.0, zorder=2
            ))

    # Draw Middle -> Right ribbons
    m_out = [c[1] for c in mid_coords]
    r_in = [c[1] for c in right_coords]

    for i in range(len(mid_vals)):
        for j in range(len(right_vals)):
            v = M2R[i, j]
            if v <= 0:
                continue
            mh = v * ((mid_coords[i][1] - mid_coords[i][0]) / mid_vals[i])
            rh = v * ((right_coords[j][1] - right_coords[j][0]) / right_vals[j])
            y0_top, y0_bot = m_out[i], m_out[i] - mh
            y1_top, y1_bot = r_in[j], r_in[j] - rh
            m_out[i] = y0_bot
            r_in[j] = y1_bot
            pts = _cubic_bezier_ribbon(x_mid + half_w, y0_bot, y0_top, x_right - half_w, y1_bot, y1_top)
            ax.add_patch(Polygon(
                pts, closed=True, facecolor=flow_mid_colors[i],
                edgecolor="none", alpha=flow_alpha, linewidth=0.0, zorder=2
            ))

    # Draw vertical colored node bars
    for (yb, yt), col in zip(left_coords, left_colors):
        ax.add_patch(Rectangle((x_left - half_w, yb), bar_w, yt - yb,
                               facecolor=col, edgecolor="none", zorder=4))
    for (yb, yt), col in zip(mid_coords, mid_colors):
        ax.add_patch(Rectangle((x_mid - half_w, yb), bar_w, yt - yb,
                               facecolor=col, edgecolor="none", zorder=4))
    for (yb, yt), col in zip(right_coords, right_colors):
        ax.add_patch(Rectangle((x_right - half_w, yb), bar_w, yt - yb,
                               facecolor=col, edgecolor="none", zorder=4))

    # Labels
    for (yb, yt), lbl in zip(left_coords, left_labels):
        yc = 0.5 * (yb + yt)
        ax.text(x_left - 8.5, yc, lbl, ha="right", va="center",
                fontsize=10.8, color="#111111", zorder=6)

    for idx, ((yb, yt), lbl) in enumerate(zip(mid_coords, mid_labels)):
        yc = 0.5 * (yb + yt)
        # Keep label nicely vertically centered inside bar, nudged slightly only if tight
        ax.text(x_mid + 5.5, yc, lbl, ha="left", va="center",
                fontsize=10.2, color="#111111", zorder=6)

    for (yb, yt), lbl in zip(right_coords, right_labels):
        yc = 0.5 * (yb + yt)
        ax.text(x_right + 8.5, yc, lbl, ha="left", va="center",
                fontsize=10.8, color="#111111", zorder=6)

    # Column headers
    header_y = y_top + 13.0
    ax.text(x_left, header_y, "来源\n区域", ha="center", va="bottom",
            fontsize=12.4, color="#111111", linespacing=1.18, zorder=6)
    ax.text(x_mid, header_y, "特征簇群", ha="center", va="bottom",
            fontsize=12.4, color="#111111", zorder=6)
    ax.text(x_right, header_y, "响应\n次数", ha="center", va="bottom",
            fontsize=12.4, color="#111111", linespacing=1.18, zorder=6)

    # Panel label 'b'
    ax.text(39.0, H - 51.0, "b", ha="left", va="center",
            fontsize=24.0, fontweight="bold", color="#000000", zorder=6)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
