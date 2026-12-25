import math
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Circle, PathPatch, Wedge
from matplotlib.path import Path as MplPath
import numpy as np

# Compatibility import for NewMathAgent live palette/colormap switching
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    def get_palette(name="auto", n=6):
        return ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]
    def get_colormap(name=None):
        return plt.get_cmap(name or "viridis")

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_sector_colors():
    """Default: exact colors sampled from original Cell Chem Biol figure.
    Switches dynamically when NMA_FIG_PALETTE or NMA_FIG_CUSTOM_COLORS is set."""
    default_colors = [
        "#EB685D",  # Coral Red (Top-Right)
        "#B8A209",  # Mustard Gold (Right)
        "#08BC4F",  # Emerald Green (Bottom-Right)
        "#0BBFC0",  # Turquoise Teal (Bottom-Left)
        "#5D9BFA",  # Cobalt / Sky Blue (Left)
        "#E66CF0",  # Orchid Magenta (Top-Left)
    ]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        try:
            pal = list(get_palette("auto"))
            if len(pal) >= 6:
                return pal[:6]
            return [pal[i % len(pal)] for i in range(6)]
        except Exception:
            pass
    return default_colors


def resolve_node_cmap():
    """Default: vivid blue -> pure white -> vivid scarlet red diverging cmap.
    Switches dynamically when NMA_FIG_CMAP is set."""
    cmap_name = os.environ.get("NMA_FIG_CMAP")
    if cmap_name:
        try:
            return plt.get_cmap(cmap_name)
        except Exception:
            try:
                return get_colormap()
            except Exception:
                pass
    return LinearSegmentedColormap.from_list(
        "orig_div_bwr",
        [
            (0.00, "#0A0AFF"),
            (0.18, "#4A48FF"),
            (0.36, "#B2A4FF"),
            (0.50, "#FFFFFF"),
            (0.65, "#FFCABF"),
            (0.84, "#FF6956"),
            (1.00, "#EA1608"),
        ],
        N=256,
    )


def draw_curved_text(ax, text, radius, start_deg, end_deg, color, fontsize=12.2, flip=False, weight="bold"):
    """Draw Chinese/ASCII label smoothly curved along a circular arc."""
    chars = list(text)
    n = len(chars)
    if n == 0:
        return
    weights = [1.55 if ord(c) > 127 else 0.78 for c in chars]
    total_w = sum(weights)
    deg_per_unit = 3.2
    span = min(abs(end_deg - start_deg) * 0.94, total_w * deg_per_unit)
    mid = 0.5 * (start_deg + end_deg)

    if not flip:
        cur = mid + span * 0.5
        for ch, w in zip(chars, weights):
            step = span * (w / total_w)
            ang_deg = cur - step * 0.5
            ang_rad = math.radians(ang_deg)
            x = radius * math.cos(ang_rad)
            y = radius * math.sin(ang_rad)
            ax.text(
                x, y, ch,
                color=color,
                fontsize=fontsize,
                fontweight=weight,
                ha="center", va="center",
                rotation=ang_deg - 90.0,
                rotation_mode="anchor",
            )
            cur -= step
    else:
        cur = mid - span * 0.5
        for ch, w in zip(chars, weights):
            step = span * (w / total_w)
            ang_deg = cur + step * 0.5
            ang_rad = math.radians(ang_deg)
            x = radius * math.cos(ang_rad)
            y = radius * math.sin(ang_rad)
            ax.text(
                x, y, ch,
                color=color,
                fontsize=fontsize,
                fontweight=weight,
                ha="center", va="center",
                rotation=ang_deg + 90.0,
                rotation_mode="anchor",
            )
            cur += step


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00077_out.png")

    rng = np.random.default_rng(42)
    sector_colors = resolve_sector_colors()
    node_cmap = resolve_node_cmap()
    norm = Normalize(vmin=-20.0, vmax=20.0)

    # 6 sectors matching original clockwise layout, counts, angles, and reading direction
    sectors = [
        {
            "name": "动态耦合模块",
            "start": 83.0, "end": 34.0, "n": 11, "flip": False,
            "codes": ["M-A1", "C-08", "D-K2", "E-F4", "F-R1", "G-H5", "H-L2", "J-P6", "K-T1", "L-N4", "M-Q2"],
        },
        {
            "name": "稳态约束集合",
            "start": 25.0, "end": -44.0, "n": 15, "flip": False,
            "codes": ["S-01", "B-S2", "F-L4", "G-S3", "I-T1", "J-U2", "M-K2", "P-H4", "P-C2", "P-K1", "P-B5", "R-38", "R-13", "R-17", "T-L1"],
        },
        {
            "name": "鲁棒调控簇群",
            "start": -53.0, "end": -91.0, "n": 8, "flip": True,
            "codes": ["V-M1", "A-10", "C-D1", "C-M9", "M-F2", "P-S5", "P-M7", "P-D7"],
        },
        {
            "name": "局部协同簇群",
            "start": -100.0, "end": -162.0, "n": 13, "flip": True,
            "codes": ["A-C1", "A-F6", "A-P3", "C-N1", "F-T1", "F-T2", "G-13", "H-S5", "H-S8", "L-C1", "N-P1", "P-L4", "P-D3"],
        },
        {
            "name": "时序传递通道",
            "start": -171.0, "end": -226.0, "n": 12, "flip": False,
            "codes": ["R-18", "V-S2", "A-B1", "D-M1", "D-M3", "F-X2", "N-G1", "P-H5", "P-X4", "R-P1", "S-27", "S-T1"],
        },
        {
            "name": "核心特征簇群",
            "start": 126.0, "end": 91.0, "n": 8, "flip": False,
            "codes": ["Y-W1", "A-R8", "C-63", "E-29", "H-X3", "P-D4", "R-5C", "T-B4"],
        },
    ]

    # Strong diverging nodes mirroring exact visual accents in original
    strong_val_set = {
        (0, 0): 14.5, (0, 1): -19.2, (0, 6): 12.2, (0, 8): 14.8,
        (1, 3): 6.5, (1, 10): 7.2,
        (3, 12): -19.4,  # Deep cobalt bead on lower-left
        (4, 1): 18.8, (4, 2): 17.5, (4, 5): 18.4, (4, 6): 19.3, (4, 10): 18.2,
        (5, 4): 19.1, (5, 6): 18.6, (5, 7): 17.4,
    }

    r_node = 0.875
    r_arc_in = 0.855
    r_arc_out = 0.968
    r_label_sector = 1.032
    node_radius = 0.0335

    nodes = []
    node_global_idx = 0
    for s_idx, sec in enumerate(sectors):
        n = sec["n"]
        angs = np.linspace(sec["start"], sec["end"], n)
        for j, ang_deg in enumerate(angs):
            ang_rad = math.radians(ang_deg)
            x = r_node * math.cos(ang_rad)
            y = r_node * math.sin(ang_rad)
            if (s_idx, j) in strong_val_set:
                val = strong_val_set[(s_idx, j)]
            else:
                val = float(np.clip(rng.normal(0.6, 2.7), -7.5, 8.5))
            nodes.append({
                "idx": node_global_idx,
                "sector": s_idx,
                "j": j,
                "ang_deg": ang_deg,
                "ang_rad": ang_rad,
                "x": x,
                "y": y,
                "val": val,
                "code": sec["codes"][j],
            })
            node_global_idx += 1

    total_nodes = len(nodes)

    # Exact target aspect ratio matching original 1166 x 1377 (0.8468)
    fig = plt.figure(figsize=(8.468, 10.0), facecolor="#FFFFFF")
    # Main square polar axes positioned identically to original proportions
    ax = fig.add_axes([0.025, 0.112, 0.95, 0.745], facecolor="#FFFFFF")
    ax.set_xlim(-1.105, 1.105)
    ax.set_ylim(-1.105, 1.105)
    ax.set_aspect("equal")
    ax.axis("off")

    # 1. Internal translucent network lattice (dense subtle chords matching original)
    weights = np.array([1.9 if abs(nd["val"]) > 10 else 1.0 for nd in nodes])
    weights /= weights.sum()
    edge_pairs = set()
    while len(edge_pairs) < 340:
        u = int(rng.choice(total_nodes, p=weights))
        v = int(rng.integers(0, total_nodes))
        if u == v:
            continue
        pair = (min(u, v), max(u, v))
        if pair in edge_pairs:
            continue
        dist = math.hypot(nodes[u]["x"] - nodes[v]["x"], nodes[u]["y"] - nodes[v]["y"])
        if dist < 0.36 and rng.random() < 0.72:
            continue
        edge_pairs.add(pair)

    for u, v in edge_pairs:
        x1, y1 = nodes[u]["x"], nodes[u]["y"]
        x2, y2 = nodes[v]["x"], nodes[v]["y"]
        if rng.random() < 0.25:
            mx, my = 0.5 * (x1 + x2) * 0.78, 0.5 * (y1 + y2) * 0.78
            verts = [(x1, y1), (mx, my), (x2, y2)]
            codes = [MplPath.MOVETO, MplPath.CURVE3, MplPath.CURVE3]
            patch = PathPatch(
                MplPath(verts, codes),
                facecolor="none",
                edgecolor="#9A9A9A",
                linewidth=float(rng.uniform(0.85, 1.55)),
                alpha=float(rng.uniform(0.11, 0.21)),
                zorder=1,
            )
            ax.add_patch(patch)
        else:
            ax.plot(
                [x1, x2], [y1, y2],
                color="#A0A0A0",
                linewidth=float(rng.uniform(0.85, 1.65)),
                alpha=float(rng.uniform(0.11, 0.22)),
                solid_capstyle="round",
                zorder=1,
            )

    # 2. Outer colored sector arcs cradling the outer rim of the circular beads
    for s_idx, sec in enumerate(sectors):
        theta1 = min(sec["start"], sec["end"])
        theta2 = max(sec["start"], sec["end"])
        pad = 2.0
        wedge = Wedge(
            (0, 0),
            r_arc_out,
            theta1 - pad,
            theta2 + pad,
            width=(r_arc_out - r_arc_in),
            facecolor=sector_colors[s_idx],
            edgecolor="none",
            zorder=2,
        )
        ax.add_patch(wedge)
        draw_curved_text(
            ax,
            sec["name"],
            radius=r_label_sector,
            start_deg=sec["start"] + (2.0 if sec["start"] > sec["end"] else -2.0),
            end_deg=sec["end"] - (2.0 if sec["start"] > sec["end"] else -2.0),
            color=sector_colors[s_idx],
            fontsize=12.6,
            flip=sec["flip"],
            weight="bold",
        )

    # 3. Ring of spherical nodes with subtle sheen & crisp non-overlapping code labels
    for nd in nodes:
        col = node_cmap(norm(nd["val"]))
        circ = Circle(
            (nd["x"], nd["y"]),
            radius=node_radius,
            facecolor=col,
            edgecolor="#262626",
            linewidth=0.85,
            zorder=4,
        )
        ax.add_patch(circ)
        sheen = Circle(
            (nd["x"] - node_radius * 0.22, nd["y"] + node_radius * 0.22),
            radius=node_radius * 0.42,
            facecolor="#FFFFFF",
            edgecolor="none",
            alpha=0.22,
            zorder=5,
        )
        ax.add_patch(sheen)

        ang_d = nd["ang_deg"] % 360.0
        if 72 <= ang_d <= 116:
            rot = 90.0
        elif 244 <= ang_d <= 296:
            rot = 90.0
        else:
            rot = 0.0

        text_col = "#FFFFFF" if nd["val"] < -15.0 else "#141414"
        ax.text(
            nd["x"], nd["y"], nd["code"],
            fontsize=5.6,
            fontweight="normal",
            color=text_col,
            ha="center", va="center",
            rotation=rot,
            zorder=6,
        )

    # 4. Panel tag 'B' and centered 3-line title with clean vertical gap above top arcs
    fig.text(0.055, 0.948, "B", fontsize=25, fontweight="bold", color="#0F0F0F", ha="left", va="top")
    fig.text(
        0.50, 0.948,
        "多组特征响应谱\n策略 M1-基准 ($\\Delta T$ 对比)\n全局关联网络",
        fontsize=16.5,
        fontweight="normal",
        color="#111111",
        ha="center", va="top",
        linespacing=1.28,
    )

    # 5. Bottom horizontal diverging colorbar (ggplot2-style white inner tick marks)
    cb_ax = fig.add_axes([0.38, 0.052, 0.32, 0.034])
    grad = np.linspace(0, 1, 256).reshape(1, -1)
    cb_ax.imshow(grad, aspect="auto", cmap=node_cmap, extent=[-20, 20, 0, 1])
    cb_ax.set_yticks([])
    cb_ax.set_xticks([-20, -10, 0, 10, 20])
    cb_ax.set_xticklabels(["−20", "−10", "0", "10", "20"], fontsize=10.5, color="#1A1A1A")
    cb_ax.tick_params(axis="x", length=0, pad=5)
    for sp in cb_ax.spines.values():
        sp.set_visible(False)
    for tv in [-20, -10, 0, 10, 20]:
        cb_ax.plot([tv, tv], [0.0, 0.23], color="#FFFFFF", linewidth=1.25)
        cb_ax.plot([tv, tv], [0.77, 1.0], color="#FFFFFF", linewidth=1.25)
    fig.text(0.365, 0.069, "相对增益 $\\Delta z$", fontsize=12.2, color="#141414", ha="right", va="center")

    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.14)
    plt.close(fig)


if __name__ == "__main__":
    main()
