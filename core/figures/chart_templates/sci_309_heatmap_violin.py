import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle, Ellipse, Polygon, Rectangle, PathPatch
from matplotlib.path import Path as MplPath
from matplotlib.colors import LinearSegmentedColormap, to_rgb, to_hex
import numpy as np
from scipy import stats

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _is_recolor_mode():
    return bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))


def _expand_palette(base_hexes, n):
    """Expand or interpolate a list of hex colors to n distinct colors."""
    rgbs = [np.array(to_rgb(c)) for c in base_hexes]
    if n <= len(rgbs):
        return [to_hex(rgbs[i]) for i in range(n)]
    out = []
    for i in range(n):
        pos = i * (len(rgbs) - 1) / (n - 1)
        idx = int(np.floor(pos))
        frac = pos - idx
        if idx >= len(rgbs) - 1:
            col = rgbs[-1]
        else:
            col = (1.0 - frac) * rgbs[idx] + frac * rgbs[idx + 1]
        out.append(to_hex(np.clip(col, 0, 1)))
    return out


def _get_colors():
    """Return all figure colors: exact original Nature palette by default, or themed palette on recolor."""
    recolor = _is_recolor_mode()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if recolor:
        p = get_palette("auto")
        if not p or len(p) < 4:
            p = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4", "#91D1C2", "#DC0000"]
        p_ext = _expand_palette(p, 12)
        c_dict = {
            "recolor": True,
            "crowd": _expand_palette(p, 14),
            "modules": _expand_palette(p, 12),
            "ring_cols": _expand_palette(p, 10),
            "ribbon": p_ext[0],
            "ribbon_edge": "#3A3A3A",
            "donor_mix": _expand_palette(p, 12),
            "major": {
                "模块A": p_ext[3],
                "接口组": p_ext[4],
                "调节群": p_ext[1],
                "核心群": p_ext[2],
                "监控群": p_ext[7],
                "缓存群": p_ext[5],
                "辅助群": p_ext[0],
            },
            "sub_d": _expand_palette(p, 9),
            "sub_e": _expand_palette(p[::-1], 8),
            "f_blocks": [p_ext[2], p_ext[0], p_ext[3]],
            "h_dot": p_ext[0],
            "ctrl": p_ext[2],
            "case": p_ext[0],
            "heatmap_cmap": plt.get_cmap(env_cmap) if env_cmap else plt.get_cmap("viridis"),
            "f_grad_cmap": LinearSegmentedColormap.from_list("f_grad", ["#FFFFFF", p_ext[3]]),
        }
    else:
        c_dict = {
            "recolor": False,
            "crowd": [
                "#E89EB8", "#E6B8D4", "#B7A6DA", "#8FB4E6", "#7CC8C4",
                "#A6D696", "#E6CF86", "#F0AE8A", "#D98CB3", "#97A8D9",
                "#6CC2B0", "#B5CE6E", "#E8B768", "#C895C9",
            ],
            "modules": [
                "#7E5FA6", "#5DA6B8", "#9EC468", "#D975A6", "#B39CC9",
                "#70B89E", "#6FA3D9", "#B8B85C", "#CC839C", "#5E96B8",
                "#8FC285", "#9B7EB5",
            ],
            "ring_cols": [
                "#4B7CB8", "#E06D6D", "#58AE8A", "#8B72BE", "#E3A852",
                "#D175A6", "#64B4C8", "#96BA59", "#B88464", "#7E8FC4",
            ],
            "ribbon": "#B6CBD6",
            "ribbon_edge": "#6F8A96",
            "donor_mix": [
                "#7C787D", "#9B8D96", "#6E7B7F", "#8E9386", "#A49DA3",
                "#5D5B61", "#8C747E", "#697D75", "#998F7C", "#787D91",
                "#B0A6AE", "#6E686D",
            ],
            "major": {
                "模块A": "#4C9BE8",
                "接口组": "#F28CB1",
                "调节群": "#52BCE6",
                "核心群": "#43B2AB",
                "监控群": "#B5C255",
                "缓存群": "#9C9AE6",
                "辅助群": "#7D95DE",
            },
            "sub_d": [
                "#A5EB9D",  # S2/3 pale green
                "#7AAAD9",  # S4 blue
                "#78B8BC",  # S5 teal
                "#98B86A",  # S6 olive
                "#60B2DF",  # S6-C cyan
                "#7088B8",  # S6-B slate
                "#9E8AD4",  # S6-P purple
                "#5896C0",  # S5-E blue
                "#94B57E",  # S5/6 sage
            ],
            "sub_e": [
                "#C2275E",  # R1 PVALB crimson-magenta
                "#F59E6E",  # R2 SST orange
                "#D46C3B",  # R2-X burnt orange
                "#DC8DF0",  # R3 VIP lilac-purple
                "#BA85E0",  # R4 MEIS2 violet
                "#A83B55",  # R5 SNCG maroon-red
                "#F26EA0",  # R6 LAMP5 rose pink
                "#CF2E6E",  # top-left crimson cluster
            ],
            "f_blocks": ["#4CA39C", "#D66858", "#5E73BF"],
            "h_dot": "#2B7EC1",
            "ctrl": "#54B88E",
            "case": "#988AC4",
            "heatmap_cmap": plt.get_cmap(env_cmap) if env_cmap else plt.get_cmap("viridis"),
            "f_grad_cmap": LinearSegmentedColormap.from_list("f_grad", ["#FFFFFF", "#1F1F1F"]),
        }
    return c_dict


def _make_blob_cloud(rng, cx, cy, rx, ry, n_pts, angle=0.0, bend=0.0, pinch=0.0, tail=(0, 0), spread=1.0):
    """Generate an organic UMAP-like manifold cluster with smooth lobes and density core."""
    r = rng.beta(1.6, 1.35, n_pts) ** 0.85 * spread
    th = rng.uniform(0, 2 * np.pi, n_pts)
    # Multi-harmonic organic contour
    mod = (
        1.0
        + 0.22 * np.sin(2 * th + 0.6)
        + 0.14 * np.cos(3 * th - 0.8)
        + 0.08 * np.sin(4 * th + 1.4)
    )
    x = r * np.cos(th) * rx * mod
    y = r * np.sin(th) * ry * mod
    if bend != 0.0:
        y = y + bend * (x / max(rx, 1e-6)) ** 2 * ry
    if pinch != 0.0:
        x = x * (1.0 - pinch * np.clip(y / max(ry, 1e-6), -1, 1))
    # Optional tail extrusion
    tx, ty = tail
    if tx != 0 or ty != 0:
        mask = rng.uniform(0, 1, n_pts) < 0.18
        u = rng.beta(1.5, 2.2, mask.sum())
        x[mask] = x[mask] * 0.45 + u * tx
        y[mask] = y[mask] * 0.45 + u * ty
    # Rotate
    ca, sa = np.cos(angle), np.sin(angle)
    xr = x * ca - y * sa + cx
    yr = x * sa + y * ca + cy
    # Subtle jitter
    xr += rng.normal(0, rx * 0.035, n_pts)
    yr += rng.normal(0, ry * 0.035, n_pts)
    return xr, yr


def _draw_avatar(ax, x, y, scale, color):
    """Draw a clean rounded unit silhouette (head + rounded shoulders/torso + compact legs)."""
    head = Circle((x, y + 0.36 * scale), 0.24 * scale, facecolor=color, edgecolor="none", zorder=3)
    body = FancyBboxPatch(
        (x - 0.31 * scale, y - 0.22 * scale),
        0.62 * scale, 0.44 * scale,
        boxstyle=f"round,pad=0.0,rounding_size={0.18 * scale}",
        facecolor=color, edgecolor="none", zorder=3,
    )
    leg_l = FancyBboxPatch((x - 0.19 * scale, y - 0.56 * scale), 0.16 * scale, 0.38 * scale,
                           boxstyle=f"round,pad=0.0,rounding_size={0.05 * scale}",
                           facecolor=color, edgecolor="none", zorder=2.9)
    leg_r = FancyBboxPatch((x + 0.03 * scale, y - 0.56 * scale), 0.16 * scale, 0.38 * scale,
                           boxstyle=f"round,pad=0.0,rounding_size={0.05 * scale}",
                           facecolor=color, edgecolor="none", zorder=2.9)
    ax.add_patch(leg_l)
    ax.add_patch(leg_r)
    ax.add_patch(body)
    ax.add_patch(head)


def _draw_module_icon(ax, x, y, w, h, color):
    """Draw a stylized rounded multi-lobe system module icon (resembles abstract segmented folded shape)."""
    # Outer soft rounded-cloud contour
    t = np.linspace(0, 2 * np.pi, 48)
    rx = w * 0.48 * (1.0 + 0.10 * np.sin(2 * t + 0.4) - 0.08 * np.cos(t) + 0.06 * np.sin(3 * t))
    ry = h * 0.46 * (1.0 - 0.12 * np.sin(t) + 0.09 * np.cos(2 * t - 0.3))
    pts = np.column_stack([x + rx * np.cos(t), y + ry * np.sin(t)])
    poly = Polygon(pts, closed=True, facecolor=color, edgecolor="#4C4C4C", linewidth=0.5, alpha=0.88, zorder=3)
    ax.add_patch(poly)
    # Subtle internal fold curves (abstract circuit/module ridges)
    for dy, amp, ph in [(0.12, 0.08, 0.2), (-0.08, 0.09, 1.4)]:
        xs = np.linspace(x - w * 0.28, x + w * 0.28, 20)
        ys = y + dy * h + amp * h * np.sin(np.linspace(0, 2.2 * np.pi, 20) + ph)
        ax.plot(xs, ys, color="#FFFFFF", linewidth=0.55, alpha=0.65, zorder=4)
    # Small bottom-right tab
    tab = Ellipse((x + w * 0.22, y - h * 0.28), w * 0.28, h * 0.20, facecolor=color, edgecolor="#4C4C4C", linewidth=0.45, alpha=0.92, zorder=3.5)
    ax.add_patch(tab)


def _draw_panel_a(fig, C):
    ax = fig.add_axes([0.015, 0.745, 0.97, 0.235])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 26)
    ax.axis("off")

    rng = np.random.default_rng(101)
    # 1. Left crowd of colorful unit silhouettes (dense cohesive oval cluster)
    crowd_rows = [
        (5, 22.0), (7, 20.6), (9, 19.2), (10, 17.8),
        (10, 16.4), (10, 15.0), (9, 13.6), (8, 12.2), (6, 10.8),
    ]
    c_idx = 0
    for count, yy in crowd_rows:
        xs = np.linspace(9.5 - (count - 1) * 0.72, 9.5 + (count - 1) * 0.72, count)
        for xx in xs:
            col = C["crowd"][(c_idx * 3 + int(yy)) % len(C["crowd"])]
            _draw_avatar(ax, xx, yy, 1.32, col)
            c_idx += 1

    ax.text(9.5, 6.2, "191 个样本单元", ha="center", va="center", fontsize=8.0, color="#1A1A1A")
    ax.text(9.5, 3.2, "97 个基准组\n+\n94 个异常组", ha="center", va="center", fontsize=7.6, color="#222222", linespacing=1.18)

    # Bifurcating arrows from crowd to mid-left
    ax.plot([19.2, 20.6, 20.6], [15.5, 15.5, 21.0], color="#1A1A1A", lw=1.05, zorder=2)
    ax.plot([20.6, 20.6], [15.5, 9.2], color="#1A1A1A", lw=1.05, zorder=2)
    ax.annotate("", xy=(22.9, 21.0), xytext=(20.6, 21.0), arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.25", color="#1A1A1A", lw=1.05))
    ax.annotate("", xy=(22.9, 9.2), xytext=(20.6, 9.2), arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.25", color="#1A1A1A", lw=1.05))

    # 2a. Top-mid-left: sampling tube + feature array plate
    # Tube
    tube = FancyBboxPatch((30.0, 18.6), 1.3, 5.3, boxstyle="round,pad=0.0,rounding_size=0.45", facecolor="#F4F6F8", edgecolor="#3A3A3A", lw=0.85, zorder=3)
    ax.add_patch(tube)
    fluid = Rectangle((30.12, 18.72), 1.06, 2.8, facecolor="#D6C698" if not C["recolor"] else C["crowd"][1], edgecolor="none", zorder=3.1)
    ax.add_patch(fluid)
    cap = Rectangle((29.85, 23.7), 1.6, 0.85, facecolor="#D8B349" if not C["recolor"] else C["crowd"][0], edgecolor="#3A3A3A", lw=0.75, zorder=3.5)
    ax.add_patch(cap)
    # Array plate
    plate = FancyBboxPatch((34.4, 18.4), 3.6, 6.2, boxstyle="round,pad=0.0,rounding_size=0.2", facecolor="#22252A", edgecolor="#111111", lw=0.8, zorder=3)
    ax.add_patch(plate)
    for ry in np.linspace(19.0, 24.0, 6):
        for rx in np.linspace(34.85, 37.55, 2):
            cell = Rectangle((rx - 0.30, ry - 0.25), 0.60, 0.50, facecolor="#6E7884", edgecolor="none", zorder=3.5)
            ax.add_patch(cell)
            for dx in (-0.15, 0.0, 0.15):
                ax.plot([rx + dx, rx + dx], [ry - 0.20, ry + 0.20], color="#2C323B", lw=0.4, zorder=3.6)

    ax.text(34.0, 16.0, "特征阵列采样编码", ha="center", va="center", fontsize=8.0, color="#1A1A1A")

    # 2b. Bottom-mid-left: 4x4 grid of stylized module icons
    m_idx = 0
    for r in range(4):
        for c in range(4):
            mx = 26.2 + c * 5.2
            my = 12.9 - r * 2.55
            col = C["modules"][m_idx % len(C["modules"])]
            _draw_module_icon(ax, mx, my, 4.45, 2.25, col)
            m_idx += 1
    ax.text(34.0, 2.0, "分批处理观测单元（区域 M46）\n每批 10 基准 + 10 异常", ha="center", va="center", fontsize=7.8, color="#1A1A1A", linespacing=1.22)

    # Arrows mid-left -> mid-right
    ax.annotate("", xy=(48.6, 21.0), xytext=(45.2, 21.0), arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.25", color="#1A1A1A", lw=1.05))
    ax.annotate("", xy=(48.6, 9.2), xytext=(45.2, 9.2), arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.25", color="#1A1A1A", lw=1.05))

    # 3a. Top-mid-right: 6 unit icons above 6x6 binary genotype matrix
    cols_6 = C["crowd"][:6]
    mat_x0, mat_y0 = 53.2, 16.0
    cw, ch = 2.05, 1.15
    for j in range(6):
        _draw_avatar(ax, mat_x0 + (j + 0.5) * cw, mat_y0 + 6 * ch + 1.4, 1.55, cols_6[j])

    pattern = np.array([
        [0, 1, 0, 0, 1, 0],
        [1, 0, 0, 1, 0, 1],
        [1, 0, 1, 0, 0, 1],
        [0, 1, 1, 1, 0, 0],
        [0, 0, 1, 0, 1, 0],
        [0, 1, 0, 0, 0, 1],
    ])
    for i in range(6):
        for j in range(6):
            rx = mat_x0 + j * cw
            ry = mat_y0 + (5 - i) * ch
            bg = Rectangle((rx + 0.14, ry + 0.08), cw - 0.28, ch - 0.16, facecolor="#E8E8F4", edgecolor="#C8C8DC", lw=0.45, zorder=2)
            ax.add_patch(bg)
            if pattern[i, j] == 1:
                # Two-bar or solid dark block
                if (i + j) % 2 == 0:
                    ax.add_patch(Rectangle((rx + 0.24, ry + 0.18), cw - 0.48, ch - 0.36, facecolor="#141414", edgecolor="none", zorder=3))
                else:
                    ax.add_patch(Rectangle((rx + 0.24, ry + 0.56), cw - 0.48, 0.30, facecolor="#141414", edgecolor="none", zorder=3))
                    ax.add_patch(Rectangle((rx + 0.24, ry + 0.18), cw - 0.48, 0.22, facecolor="#141414", edgecolor="none", zorder=3))

    ax.text(51.4, mat_y0 + 3 * ch, "特征位", ha="center", va="center", rotation=90, fontsize=8.0, color="#1A1A1A")
    ax.text(mat_x0 + 3 * cw, 13.7, "每个单元的唯一\n特征编码组合", ha="center", va="center", fontsize=7.8, color="#1A1A1A", linespacing=1.18)

    # 3b. Bottom-mid-right: box of isolated concentric ring sub-units
    box = Rectangle((51.4, 4.9), 15.6, 7.0, facecolor="#FFFFFF", edgecolor="#3A3A3A", lw=0.85, zorder=2)
    ax.add_patch(box)
    ring_xy = [
        (53.0, 10.6), (55.5, 10.9), (58.0, 10.4), (60.6, 10.8), (63.1, 10.3), (65.4, 10.8),
        (52.8, 8.6), (55.1, 8.9), (57.3, 8.4), (59.5, 8.8), (61.9, 8.3), (64.4, 8.8),
        (53.6, 6.5), (56.2, 6.8), (58.7, 6.2), (61.2, 6.7), (63.7, 6.3), (65.6, 6.8),
        (54.5, 9.7), (59.2, 9.6), (62.8, 9.5), (56.8, 7.5), (60.4, 7.6), (64.8, 7.7),
    ]
    for k, (rx, ry) in enumerate(ring_xy):
        rc = C["ring_cols"][k % len(C["ring_cols"])]
        outer = Circle((rx, ry), 0.56, facecolor="#FFFFFF", edgecolor="#4D4D4D", lw=0.65, zorder=3)
        inner = Circle((rx, ry), 0.34, facecolor=rc, edgecolor="none", zorder=3.5)
        core = Circle((rx, ry), 0.13, facecolor="#FFFFFF", edgecolor="none", alpha=0.55, zorder=3.8)
        ax.add_patch(outer)
        ax.add_patch(inner)
        ax.add_patch(core)

    ax.text(59.2, 2.0, "聚合提取子单元\n并执行高维谱采集", ha="center", va="center", fontsize=7.8, color="#1A1A1A", linespacing=1.22)

    # Converging bracket right -> panel a rightmost section
    ax.plot([71.2, 72.6, 72.6], [21.0, 21.0, 9.2], color="#1A1A1A", lw=1.05, zorder=2)
    ax.plot([71.2, 72.6], [9.2, 9.2], color="#1A1A1A", lw=1.05, zorder=2)
    ax.annotate("", xy=(75.0, 15.2), xytext=(72.6, 15.2), arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.25", color="#1A1A1A", lw=1.05))

    # 4. Right: 3 wavy signal ribbons with tagged feature boxes
    ribbon_specs = [
        (21.8, 77.2, 93.0, 86.2, "A/B", "来自指标 X 的序列"),
        (15.2, 75.8, 89.2, 81.2, "C/D", "来自指标 Y 的序列"),
        (9.2, 77.6, 92.2, 81.8, "A/C", "来自指标 Z 的序列"),
    ]
    for ry, x0, x1, tag_x, tag_txt, label in ribbon_specs:
        xs = np.linspace(x0, x1, 80)
        ys = ry + 0.36 * np.sin((xs - x0) * 0.95)
        ax.plot(xs, ys, color=C["ribbon_edge"], lw=4.0, solid_capstyle="round", zorder=2.8)
        ax.plot(xs, ys, color=C["ribbon"], lw=2.9, solid_capstyle="round", zorder=3.0)
        # Small tag box
        tbox = FancyBboxPatch(
            (tag_x - 1.9, ry - 0.85), 3.8, 1.75,
            boxstyle="round,pad=0.0,rounding_size=0.25",
            facecolor="#DCE4EC", edgecolor="#4A5560", lw=0.75, zorder=4.0,
        )
        ax.add_patch(tbox)
        ax.text(tag_x, ry + 0.02, tag_txt, ha="center", va="center", fontsize=7.0, fontweight="bold", color="#1A1A1A", zorder=4.5)
        ax.text(x1 + 0.4, ry + 0.02, "TTTTTTT", ha="left", va="center", fontsize=6.6, color="#222222", family="DejaVu Sans")
        ax.text((x0 + x1) * 0.5 + 3.8, ry - 2.1, label, ha="center", va="center", fontsize=7.8, color="#1A1A1A")

    ax.text(87.0, 2.5, "利用编码特征位\n追溯每个子单元的\n原始样本来源", ha="center", va="center", fontsize=7.8, color="#1A1A1A", linespacing=1.22)

    # Panel label a
    fig.text(0.015, 0.972, "a", fontsize=12.5, fontweight="bold", color="#000000", ha="left", va="top")


def _generate_bc_clouds(rng, C):
    """Generate the shared fragmented multi-cluster manifold used in panels b and c."""
    # Exact visual geometry matching original Fig 1b/1c (normalized around [0..10, 0..10])
    specs = [
        # (cx, cy, rx, ry, n, angle, bend, pinch, tail, major_key)
        (4.1, 8.6, 1.05, 0.72, 1600, 0.15, 0.12, 0.1, (0.5, 0.1), "模块A"),
        (3.8, 7.6, 0.55, 0.45, 500, -0.3, 0.0, 0.0, (0, 0), "模块A"),
        (5.5, 6.2, 0.75, 0.95, 1100, -0.25, 0.08, 0.15, (0.2, 0.5), "接口组"),
        (4.9, 5.2, 0.52, 0.35, 450, 0.3, 0.0, 0.0, (0, 0), "接口组"),
        # GABAergic-like scattered arcs (right)
        (7.2, 7.8, 0.95, 0.52, 1100, -0.45, -0.15, 0.1, (0.4, -0.3), "调节群"),
        (8.4, 6.1, 0.85, 0.42, 950, 0.25, 0.1, 0.0, (-0.3, 0.2), "调节群"),
        (9.3, 4.9, 0.58, 0.32, 480, 0.4, 0.0, 0.0, (0, 0), "调节群"),
        (6.7, 5.6, 0.38, 0.45, 400, 0.1, 0.0, 0.0, (0, 0), "调节群"),
        # Oligodendrocytes-like left lobes
        (1.1, 6.3, 0.58, 0.92, 1000, -0.22, -0.12, 0.0, (0, -0.4), "缓存群"),
        (2.3, 2.7, 1.45, 0.85, 2200, -0.42, 0.18, 0.15, (-0.6, 0.4), "缓存群"),
        (3.4, 1.1, 0.78, 0.32, 500, 0.12, 0.0, 0.0, (0, 0), "缓存群"),
        # Microglia-like upper-left oval
        (2.6, 4.8, 0.55, 0.48, 600, 0.2, 0.0, 0.0, (0, 0), "监控群"),
        # Polydendrocytes-like left wedge
        (2.9, 6.1, 0.65, 0.42, 650, -0.15, 0.05, 0.0, (0, 0), "辅助群"),
        # Glutamatergic-like central-bottom sweeping clouds
        (6.4, 3.8, 1.25, 0.92, 2400, -0.35, -0.18, 0.1, (0.9, -0.3), "核心群"),
        (7.9, 3.0, 0.95, 0.55, 1300, 0.55, 0.12, 0.0, (0.5, 0.6), "核心群"),
        (5.5, 2.1, 0.58, 0.75, 900, 0.18, 0.08, 0.0, (0, -0.3), "核心群"),
        (6.7, 0.9, 0.78, 0.30, 520, -0.08, 0.0, 0.0, (0, 0), "核心群"),
        (5.2, 6.6, 0.32, 0.42, 320, 0.2, 0.0, 0.0, (0, 0), "核心群"),
    ]
    pts = []
    for sp in specs:
        cx, cy, rx, ry, n, ang, bend, pinch, tail, key = sp
        xr, yr = _make_blob_cloud(rng, cx, cy, rx, ry, int(n * 1.45), angle=ang, bend=bend, pinch=pinch, tail=tail)
        pts.append((xr, yr, key))
    return pts


def _draw_row2_manifolds(fig, C):
    rng = np.random.default_rng(202)
    bc_pts = _generate_bc_clouds(rng, C)

    # Panel b: Donor / 来源单元 (silky multi-donor blended speckles)
    ax_b = fig.add_axes([0.018, 0.525, 0.228, 0.175])
    donor_cols = C["donor_mix"]
    for idx, (xr, yr, key) in enumerate(bc_pts):
        n = len(xr)
        rad = np.sqrt((xr - xr.mean()) ** 2 + (yr - yr.mean()) ** 2)
        ang = np.arctan2(yr - yr.mean(), xr - xr.mean())
        c_idx = (np.floor((ang + np.pi) / (2 * np.pi) * len(donor_cols)).astype(int) + idx) % len(donor_cols)
        rgb_arr = np.array([to_rgb(donor_cols[i]) for i in c_idx])
        rn = rad / (rad.max() + 1e-6)
        fade = np.clip(0.66 + 0.36 * rn, 0.52, 1.04)[:, None]
        if not C["recolor"]:
            # Soft pale luminous interior fading into muted slate-plum-olive rim
            rgb_arr = np.clip(rgb_arr * (0.72 + 0.52 * (1.0 - rn[:, None])) + 0.12 * (1.0 - rn[:, None]), 0.18, 0.94)
        else:
            rgb_arr = np.clip(rgb_arr * fade, 0.08, 0.98)
        ax_b.scatter(xr, yr, s=2.4, c=rgb_arr, alpha=0.62, edgecolors="none", rasterized=True)
    ax_b.set_xlim(-0.2, 10.3)
    ax_b.set_ylim(0.1, 10.0)
    ax_b.set_title("来源单元", fontsize=8.8, pad=4, color="#1A1A1A")
    ax_b.axis("off")

    # Panel c: 7 major clusters
    ax_c = fig.add_axes([0.248, 0.525, 0.242, 0.175])
    for xr, yr, key in bc_pts:
        col = C["major"][key]
        ax_c.scatter(xr, yr, s=2.3, c=col, alpha=0.80, edgecolors="none", rasterized=True)
    c_labels = [
        (4.1, 9.45, "模块A"),
        (8.05, 8.15, "调节群"),
        (4.1, 7.05, "接口组"),
        (1.35, 6.25, "辅助群"),
        (2.85, 4.75, "监控群"),
        (1.95, 2.55, "缓存群"),
        (6.75, 2.85, "核心群"),
    ]
    for lx, ly, txt in c_labels:
        ax_c.text(lx, ly, txt, ha="center", va="center", fontsize=7.2, color="#111111",
                  bbox=dict(boxstyle="round,pad=0.12", facecolor="#FFFFFF", edgecolor="none", alpha=0.58))
    ax_c.set_xlim(-0.4, 10.5)
    ax_c.set_ylim(0.1, 10.2)
    ax_c.axis("off")

    # Panel d: Sub-clusters of 核心群
    ax_d = fig.add_axes([0.495, 0.525, 0.242, 0.175])
    d_specs = [
        (3.2, 2.8, 1.85, 1.55, 4800, -0.25, 0.12, 0.10, (-0.5, -0.8), 0),   # S2/3 big pale green
        (5.1, 4.9, 0.65, 0.62, 1300, 0.2, 0.0, 0.0, (0, 0), 1),             # S4
        (7.7, 5.2, 1.15, 0.78, 2500, 0.35, 0.08, 0.0, (0.4, 0.5), 2),      # S5
        (5.8, 7.3, 0.62, 0.58, 1250, -0.1, 0.0, 0.0, (0, 0), 3),            # S6
        (5.2, 8.9, 0.58, 0.38, 860, 0.05, 0.0, 0.0, (0, 0), 4),            # S6-C
        (3.9, 8.4, 0.35, 0.24, 340, 0.2, 0.0, 0.0, (0, 0), 5),             # S6-B
        (1.6, 7.1, 0.32, 0.22, 260, -0.2, 0.0, 0.0, (0, 0), 6),            # S6-P
        (7.8, 7.3, 0.26, 0.35, 320, 0.15, 0.0, 0.0, (0, 0), 7),            # S5-E
        (8.9, 2.4, 0.34, 0.42, 460, -0.1, 0.0, 0.0, (0, 0), 8),            # S5/6
    ]
    for cx, cy, rx, ry, n, ang, bend, pinch, tail, ci in d_specs:
        xr, yr = _make_blob_cloud(rng, cx, cy, rx, ry, n, angle=ang, bend=bend, pinch=pinch, tail=tail)
        ax_d.scatter(xr, yr, s=2.4, c=C["sub_d"][ci % len(C["sub_d"])], alpha=0.72, edgecolors="none", rasterized=True)
    # Small detached blue core near bottom center of d
    xr, yr = _make_blob_cloud(rng, 6.2, 4.7, 0.48, 0.38, 650, angle=0.3)
    ax_d.scatter(xr, yr, s=2.2, c=C["sub_d"][1], alpha=0.78, edgecolors="none", rasterized=True)

    d_labels = [
        (1.6, 7.1, "S6-P"),
        (3.8, 8.4, "S6-B"),
        (5.2, 8.95, "S6-C"),
        (5.8, 7.15, "S6"),
        (7.85, 7.35, "S5-E"),
        (4.8, 5.05, "S4"),
        (7.65, 5.15, "S5"),
        (3.15, 2.85, "S2/3"),
        (9.05, 2.45, "S5/6"),
    ]
    for lx, ly, txt in d_labels:
        ax_d.text(lx, ly, txt, ha="center", va="center", fontsize=7.0, color="#111111",
                  bbox=dict(boxstyle="round,pad=0.08", facecolor="#FFFFFF", edgecolor="none", alpha=0.45))
    ax_d.set_xlim(0.2, 10.2)
    ax_d.set_ylim(0.5, 9.8)
    ax_d.axis("off")

    # Panel e: Sub-clusters of 调节群
    ax_e = fig.add_axes([0.742, 0.525, 0.242, 0.175])
    e_specs = [
        (2.3, 4.6, 1.35, 1.15, 3600, 0.35, 0.14, 0.1, (-0.5, -0.4), 0),    # R1 PVALB
        (2.9, 2.7, 1.22, 1.05, 3100, -0.22, -0.08, 0.0, (-0.4, -0.4), 1),  # R2 SST
        (4.8, 1.8, 0.42, 0.28, 450, 0.15, 0.0, 0.0, (0, 0), 2),            # R2-X SST-CHODL
        (7.6, 2.6, 1.25, 1.15, 3500, 0.18, 0.1, 0.0, (0.5, 0.6), 3),       # R3 VIP
        (6.7, 4.7, 0.52, 0.45, 720, -0.2, 0.0, 0.0, (0, 0), 4),            # R4 MEIS2
        (8.4, 5.7, 0.85, 0.58, 1450, -0.35, 0.08, 0.0, (0.4, 0.2), 5),     # R5 SNCG
        (6.6, 6.9, 1.05, 0.65, 2000, 0.22, 0.0, 0.0, (0.3, -0.2), 6),      # R6 LAMP5
        (3.4, 8.7, 0.72, 0.58, 1250, 0.3, 0.0, 0.0, (-0.2, 0.3), 7),        # upper crimson cluster
    ]
    for cx, cy, rx, ry, n, ang, bend, pinch, tail, ci in e_specs:
        xr, yr = _make_blob_cloud(rng, cx, cy, rx, ry, n, angle=ang, bend=bend, pinch=pinch, tail=tail)
        ax_e.scatter(xr, yr, s=2.4, c=C["sub_e"][ci % len(C["sub_e"])], alpha=0.72, edgecolors="none", rasterized=True)
    # Bridge rose cluster
    xr, yr = _make_blob_cloud(rng, 5.1, 6.6, 0.52, 0.65, 900, angle=0.2)
    ax_e.scatter(xr, yr, s=2.2, c=C["sub_e"][6], alpha=0.70, edgecolors="none", rasterized=True)

    e_labels = [
        (2.3, 4.9, "R1"),
        (2.85, 2.6, "R2"),
        (4.85, 1.85, "R2-X"),
        (7.75, 2.55, "R3"),
        (6.65, 4.65, "R4"),
        (8.45, 5.65, "R5"),
        (7.2, 6.95, "R6"),
    ]
    for lx, ly, txt in e_labels:
        ax_e.text(lx, ly, txt, ha="center", va="center", fontsize=7.2, color="#111111",
                  bbox=dict(boxstyle="round,pad=0.10", facecolor="#FFFFFF", edgecolor="none", alpha=0.52))
    ax_e.set_xlim(0.2, 10.2)
    ax_e.set_ylim(0.5, 9.8)
    ax_e.axis("off")

    # Panel letters b, c, d, e
    fig.text(0.015, 0.715, "b", fontsize=12.5, fontweight="bold", color="#000000", ha="left", va="top")
    fig.text(0.244, 0.715, "c", fontsize=12.5, fontweight="bold", color="#000000", ha="left", va="top")
    fig.text(0.492, 0.715, "d", fontsize=12.5, fontweight="bold", color="#000000", ha="left", va="top")
    fig.text(0.738, 0.715, "e", fontsize=12.5, fontweight="bold", color="#000000", ha="left", va="top")


def _draw_panel_f(fig, C):
    ax = fig.add_axes([0.015, 0.275, 0.46, 0.215])
    ax.set_xlim(0, 48)
    ax.set_ylim(0, 24)
    ax.axis("off")

    ax.text(15.2, 22.8, "样本单元", ha="center", va="center", fontsize=8.4, color="#1A1A1A")
    col_xs = [11.2, 13.4, 15.6, 17.8, 20.0]
    col_lbls = ["1", "2", "3", "...", "X"]
    for cx, lbl in zip(col_xs, col_lbls):
        ax.text(cx, 21.1, lbl, ha="center", va="center", fontsize=7.8, color="#1A1A1A")

    blocks = [
        ("核心群", 15.4, C["f_blocks"][0], [
            [0.65, 0.22, 0.85, None, 0.55],
            [0.95, 0.40, 0.28, None, 0.72],
            [None, None, None, None, None],
            [0.35, 0.82, 0.70, None, 0.48],
        ]),
        ("接口组", 9.6, C["f_blocks"][1], [
            [0.45, 0.88, 0.30, None, 0.62],
            [0.35, 0.65, 0.92, None, 0.22],
            [None, None, None, None, None],
            [0.62, 0.42, 0.58, None, 0.88],
        ]),
        ("缓存群", 3.8, C["f_blocks"][2], [
            [0.75, 0.92, 0.52, None, 0.40],
            [0.58, 0.85, 0.72, None, 0.88],
            [None, None, None, None, None],
            [0.42, 0.80, 0.65, None, 0.30],
        ]),
    ]
    row_lbls = ["指标 1", "指标 2", "...", "指标 n"]
    for b_name, y_top, base_hex, mat in blocks:
        base_rgb = np.array(to_rgb(base_hex))
        ax.text(0.4, y_top + 1.9, b_name, ha="left", va="center", fontsize=8.0, color="#1A1A1A")
        for r_i, vals in enumerate(mat):
            ry = y_top + (3 - r_i) * 1.25
            ax.text(9.6, ry + 0.42, row_lbls[r_i], ha="right", va="center", fontsize=7.4, color="#222222")
            for c_i, v in enumerate(vals):
                cx = col_xs[c_i]
                if v is None:
                    if c_i in (0, 1, 2, 4):
                        ax.text(cx, ry + 0.42, "...", ha="center", va="center", fontsize=7.5, color="#555555")
                else:
                    col = (1.0 - v) * np.array([1.0, 1.0, 1.0]) + v * base_rgb
                    rect = Rectangle((cx - 0.82, ry + 0.04), 1.64, 0.94, facecolor=col, edgecolor="#D0D0D0", lw=0.35, zorder=2)
                    ax.add_patch(rect)

    # Vertical ellipses below last block (drawn as dots to avoid missing font glyph)
    for dy in (1.9, 2.35, 2.8):
        ax.scatter([1.6, 15.6], [dy, dy], s=3.2, color="#333333", edgecolors="none", zorder=3)

    # Color intensity bar
    ax.text(7.6, 0.7, "表达强度", ha="center", va="center", fontsize=7.8, color="#1A1A1A")
    grad = np.linspace(0, 1, 100)[None, :]
    ax.imshow(grad, extent=[10.8, 20.6, 0.25, 1.1], aspect="auto", cmap=C["f_grad_cmap"], zorder=2)
    ax.add_patch(Rectangle((10.8, 0.25), 9.8, 0.85, facecolor="none", edgecolor="#222222", lw=0.7, zorder=3))

    # Arrow from matrix to LF explanation
    ax.annotate("", xy=(25.8, 17.5), xytext=(21.8, 17.5), arrowprops=dict(arrowstyle="-|>,head_length=0.5,head_width=0.28", color="#1A1A1A", lw=1.05))
    ax.text(35.0, 17.4, "隐因子 (LF) 分析\n识别跨样本单元同步\n出现的指标变化组合", ha="center", va="center", fontsize=8.0, color="#1A1A1A", linespacing=1.3)

    # Arrow down to outputs
    ax.annotate("", xy=(35.0, 10.6), xytext=(35.0, 14.3), arrowprops=dict(arrowstyle="-|>,head_length=0.5,head_width=0.28", color="#1A1A1A", lw=1.05))
    ax.text(35.0, 9.0, "每个隐因子的输出：", ha="center", va="center", fontsize=8.0, color="#1A1A1A")
    ax.text(27.2, 6.0, "• 指标×簇群贡献权重\n• 各样本单元表达强度", ha="left", va="center", fontsize=7.7, color="#222222", linespacing=1.45)

    fig.text(0.015, 0.495, "f", fontsize=12.5, fontweight="bold", color="#000000", ha="left", va="top")


def _draw_panel_g(fig, C):
    ax_g = fig.add_axes([0.625, 0.312, 0.335, 0.156])
    data = np.array([
        [120, 75, 110, 195, 90, 105, 80, 115, 860, 710],   # 模块A
        [25, 18, 12, 85, 35, 240, 55, 38, 60, 48],         # 接口组
        [195, 140, 175, 255, 85, 125, 160, 112, 175, 285], # 调节群
        [790, 880, 950, 675, 85, 285, 82, 625, 108, 118],  # 核心群
        [22, 12, 10, 12, 115, 92, 12, 28, 78, 98],         # 监控群
        [12, 10, 10, 10, 88, 78, 10, 26, 48, 76],          # 缓存群
        [18, 10, 10, 10, 112, 142, 18, 38, 62, 104],       # 辅助群
    ], dtype=float)

    im = ax_g.imshow(data, cmap=C["heatmap_cmap"], aspect="auto", vmin=0, vmax=950, interpolation="nearest")
    ax_g.xaxis.tick_top()
    ax_g.xaxis.set_label_position("top")
    ax_g.set_xticks(range(10))
    ax_g.set_xticklabels([str(i) for i in range(1, 11)], fontsize=7.6)
    ax_g.set_xlabel("LF", fontsize=8.8, labelpad=4)

    rows = ["模块A", "接口组", "调节群", "核心群", "监控群", "缓存群", "辅助群"]
    ax_g.set_yticks(range(7))
    ax_g.set_yticklabels(rows, fontsize=7.8)
    for sp in ax_g.spines.values():
        sp.set_visible(False)
    ax_g.tick_params(length=2.5, width=0.7, pad=2.5)

    # Bottom horizontal colorbar
    cax = fig.add_axes([0.66, 0.278, 0.255, 0.008])
    cb = fig.colorbar(im, cax=cax, orientation="horizontal")
    cb.set_ticks([0, 250, 500, 750])
    cb.ax.tick_params(labelsize=7.4, length=0, pad=2)
    cb.outline.set_visible(False)
    cax.set_title("指标数量", fontsize=8.0, pad=3, color="#1A1A1A")

    fig.text(0.492, 0.495, "g", fontsize=12.5, fontweight="bold", color="#000000", ha="left", va="top")


def _draw_row4_stats(fig, C):
    rng = np.random.default_rng(404)

    # Panel h: QQ-plot
    ax_h = fig.add_axes([0.075, 0.068, 0.245, 0.165])
    ax_h.plot([0, 5], [0, 5], color="#000000", lw=1.2, zorder=1)
    exp_p = np.array([0.05, 0.10, 0.18, 0.28, 0.38, 0.50, 0.62, 0.72, 0.80, 1.05])
    obs_p = np.array([0.04, 0.11, 0.22, 0.29, 0.36, 0.46, 0.60, 0.76, 0.88, 4.30])
    ax_h.scatter(exp_p, obs_p, s=62, color=C["h_dot"], alpha=0.92, edgecolors="#FFFFFF", linewidths=0.5, zorder=3)
    ax_h.text(1.30, 4.28, "LF4", fontsize=8.2, va="center", ha="left", color="#1A1A1A")
    ax_h.set_xlim(0, 5)
    ax_h.set_ylim(0, 5)
    ax_h.set_xticks([0, 1, 2, 3, 4, 5])
    ax_h.set_yticks([0, 1, 2, 3, 4, 5])
    ax_h.tick_params(labelsize=7.8, width=0.8)
    ax_h.set_xlabel(r"期望 $-\mathrm{log}_{10}[P]$", fontsize=8.2, labelpad=3)
    ax_h.set_ylabel(r"观测 $-\mathrm{log}_{10}[P]$", fontsize=8.2, labelpad=3)
    ax_h.set_title("与异常状态的关联性", fontsize=8.5, pad=5, color="#1A1A1A")
    ax_h.spines["top"].set_visible(False)
    ax_h.spines["right"].set_visible(False)
    ax_h.spines["left"].set_linewidth(0.85)
    ax_h.spines["bottom"].set_linewidth(0.85)

    # Panel i: Scatter + linear regression + 95% CI bands
    ax_i = fig.add_axes([0.445, 0.068, 0.280, 0.165])
    n_ctrl, n_case = 97, 94
    x_ctrl = np.clip(rng.normal(63, 13.5, n_ctrl), 32, 95)
    y_ctrl = 1.65 - 0.022 * x_ctrl + rng.normal(0, 0.85, n_ctrl)
    x_case = np.clip(rng.normal(64, 15.0, n_case), 22, 98)
    y_case = 1.15 - 0.023 * x_case + rng.normal(0, 0.86, n_case)

    ax_i.scatter(x_ctrl, y_ctrl, s=26, color=C["ctrl"], alpha=0.68, edgecolors="none", label="基准组", zorder=2)
    ax_i.scatter(x_case, y_case, s=26, color=C["case"], alpha=0.68, edgecolors="none", label="异常组", zorder=2)

    for xv, yv, col in [(x_ctrl, y_ctrl, C["ctrl"]), (x_case, y_case, C["case"])]:
        slope, intercept, r_val, p_val, std_err = stats.linregress(xv, yv)
        xs = np.linspace(xv.min(), xv.max(), 80)
        ys = intercept + slope * xs
        y_hat = intercept + slope * xv
        s_res = np.sqrt(np.sum((yv - y_hat) ** 2) / (len(xv) - 2))
        t_val = stats.t.ppf(0.975, len(xv) - 2)
        se_line = s_res * np.sqrt(1.0 / len(xv) + (xs - xv.mean()) ** 2 / np.sum((xv - xv.mean()) ** 2))
        ax_i.plot(xs, ys, color=col, lw=1.6, zorder=4)
        ax_i.fill_between(xs, ys - t_val * se_line, ys + t_val * se_line, color=col, alpha=0.20, edgecolor="none", zorder=1.5)

    # Stats annotation block matching original layout
    ax_i.text(0.54, 0.94, r"总体: $\rho = -0.26,\ P = 5.3 \times 10^{-4}$",
              transform=ax_i.transAxes, ha="center", va="top", fontsize=7.2, color="#111111")
    leg_handles = [
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=C["ctrl"], markersize=5.8,
                   label=r"基准组: $\rho = -0.27,\ P = 8.2 \times 10^{-3}$"),
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=C["case"], markersize=5.8,
                   label=r"异常组: $\rho = -0.33,\ P = 1.8 \times 10^{-3}$"),
    ]
    ax_i.legend(handles=leg_handles, loc="upper center", bbox_to_anchor=(0.51, 0.87),
                frameon=False, fontsize=6.7, handletextpad=0.35, labelspacing=0.28)

    ax_i.set_xlim(18, 102)
    ax_i.set_ylim(-2.6, 4.9)
    ax_i.set_xticks([20, 40, 60, 80, 100])
    ax_i.set_yticks([-2, 0, 2, 4])
    ax_i.tick_params(labelsize=7.8, width=0.8)
    ax_i.set_xlabel("样本年限（年）", fontsize=8.2, labelpad=3)
    ax_i.set_ylabel("LF4 强度", fontsize=8.2, labelpad=3)
    ax_i.spines["top"].set_visible(False)
    ax_i.spines["right"].set_visible(False)
    ax_i.spines["left"].set_linewidth(0.85)
    ax_i.spines["bottom"].set_linewidth(0.85)

    # Panel j: Violin + boxplot + jitter points
    ax_j = fig.add_axes([0.842, 0.068, 0.135, 0.165])
    # Adjusted distributions matching original
    v_ctrl = np.clip(rng.normal(0.32, 0.88, 97), -2.0, 2.55)
    v_case = np.clip(rng.normal(-0.34, 0.82, 94), -2.35, 1.95)
    data_j = [v_ctrl, v_case]
    cols_j = [C["ctrl"], C["case"]]

    vp = ax_j.violinplot(data_j, positions=[1, 2], widths=0.72, showmeans=False, showmedians=False, showextrema=False)
    for body, col in zip(vp["bodies"], cols_j):
        body.set_facecolor(col)
        body.set_edgecolor(col)
        body.set_alpha(0.08)
        body.set_linewidth(1.5)
    # Crisp colored outlines on top
    vp2 = ax_j.violinplot(data_j, positions=[1, 2], widths=0.72, showmeans=False, showmedians=False, showextrema=False)
    for body, col in zip(vp2["bodies"], cols_j):
        body.set_facecolor("none")
        body.set_edgecolor(col)
        body.set_linewidth(1.35)

    for idx, (arr, col) in enumerate(zip(data_j, cols_j), start=1):
        jitter = rng.normal(0, 0.085, len(arr))
        ax_j.scatter(np.full_like(arr, idx) + jitter, arr, s=7, color=col, alpha=0.45, edgecolors="none", zorder=2)
        q1, med, q3 = np.percentile(arr, [25, 50, 75])
        iqr = q3 - q1
        lo = np.min(arr[arr >= q1 - 1.5 * iqr])
        hi = np.max(arr[arr <= q3 + 1.5 * iqr])
        ax_j.plot([idx, idx], [lo, hi], color=col, lw=1.0, zorder=3)
        rect = Rectangle((idx - 0.11, q1), 0.22, q3 - q1, facecolor="#FFFFFF", edgecolor=col, lw=1.1, zorder=3.5)
        ax_j.add_patch(rect)
        ax_j.plot([idx - 0.11, idx + 0.11], [med, med], color=col, lw=1.4, zorder=4)

    ax_j.text(1.5, 2.75, r"$P = 9.9 \times 10^{-6}$", ha="center", va="center", fontsize=7.2, color="#111111")
    ax_j.set_xlim(0.42, 2.58)
    ax_j.set_ylim(-2.55, 3.15)
    ax_j.set_xticks([1, 2])
    ax_j.set_xticklabels(["基准组", "异常组"], fontsize=7.8)
    ax_j.set_yticks([-2, 0, 2])
    ax_j.tick_params(labelsize=7.8, width=0.8)
    ax_j.set_ylabel("LF4 强度\n（校正后）", fontsize=8.0, labelpad=2)
    ax_j.spines["top"].set_visible(False)
    ax_j.spines["right"].set_visible(False)
    ax_j.spines["left"].set_linewidth(0.85)
    ax_j.spines["bottom"].set_linewidth(0.85)

    # Panel letters h, i, j
    fig.text(0.015, 0.258, "h", fontsize=12.5, fontweight="bold", color="#000000", ha="left", va="top")
    fig.text(0.382, 0.258, "i", fontsize=12.5, fontweight="bold", color="#000000", ha="left", va="top")
    fig.text(0.778, 0.258, "j", fontsize=12.5, fontweight="bold", color="#000000", ha="left", va="top")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    fig = plt.figure(figsize=(8.4, 11.46), facecolor="#FFFFFF")
    C = _get_colors()

    _draw_panel_a(fig, C)
    _draw_row2_manifolds(fig, C)
    _draw_panel_f(fig, C)
    _draw_panel_g(fig, C)
    _draw_row4_stats(fig, C)

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF", pad_inches=0.05)
    plt.close(fig)


if __name__ == "__main__":
    main()
