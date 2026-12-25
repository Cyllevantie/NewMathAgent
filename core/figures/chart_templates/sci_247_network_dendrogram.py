"""
d00247 — 有向因果网络与响应矩阵热图 (Nature Sustainability Fig. 3 style)
1:1 standalone Matplotlib replication with localized, domain-neutral system terminology.
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import (
    Arc,
    Circle,
    FancyArrowPatch,
    FancyBboxPatch,
    PathPatch,
    Polygon,
    Rectangle,
    Wedge,
)
from matplotlib.path import Path as MplPath

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# Color / theme hook
# ---------------------------------------------------------------------------
def _resolve_theme():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    recolor = bool(env_pal or env_custom or env_cmap)
    if env_pal or env_custom:
        pal = get_palette("auto")
    else:
        pal = ["#C21322", "#355A7D", "#D46C74", "#788795", "#414141"]

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        neg_edge = cmap(0.12)
        pos_edge = cmap(0.88)
        node_edge = pal[1] if len(pal) > 1 else cmap(0.85)
    elif env_pal or env_custom:
        c_neg = pal[0]
        c_pos = pal[1] if len(pal) > 1 else "#2A6F97"
        cmap = LinearSegmentedColormap.from_list("nma_div", [c_neg, "#FFFFFF", c_pos], N=256)
        neg_edge = c_neg
        pos_edge = c_pos
        node_edge = c_pos
    else:
        # Exact reference crimson-white-steel blue diverging colormap
        cmap = LinearSegmentedColormap.from_list("ref_div", ["#C21322", "#FFFFFF", "#355A7D"], N=256)
        neg_edge = "#C21322"
        pos_edge = "#355A7D"
        node_edge = "#111111"

    return cmap, neg_edge, pos_edge, node_edge, recolor


# ---------------------------------------------------------------------------
# Vector icon drawer (monochrome, crisp geometric silhouettes)
# ---------------------------------------------------------------------------
def _draw_icon(ax, key, cx, cy, s, color="#0D0D0D", bg="#FFFFFF"):
    """Draw a clean, bold, domain-neutral geometric icon centered at (cx, cy) with half-size s."""
    lw = max(0.8, s * 3.8)
    if key == "CC":
        # Thermal gauge / thermometer
        ax.add_patch(Circle((cx, cy - 0.36 * s), 0.27 * s, facecolor=color, edgecolor="none", zorder=5))
        ax.add_patch(
            FancyBboxPatch(
                (cx - 0.145 * s, cy - 0.20 * s),
                0.29 * s,
                0.78 * s,
                boxstyle=f"round,pad=0,rounding_size={0.14 * s}",
                facecolor="none",
                edgecolor=color,
                linewidth=lw * 1.15,
                zorder=5,
            )
        )
        ax.add_patch(
            Rectangle((cx - 0.055 * s, cy - 0.30 * s), 0.11 * s, 0.52 * s, facecolor=color, edgecolor="none", zorder=5)
        )
        ax.add_patch(Circle((cx, cy - 0.36 * s), 0.16 * s, facecolor=color, edgecolor="none", zorder=6))
        # Subtle white ring inside bulb for crisp contrast
        ax.add_patch(Circle((cx, cy - 0.36 * s), 0.095 * s, facecolor="none", edgecolor=bg, linewidth=lw * 0.45, zorder=6))

    elif key == "AG":
        # Operator / capacity node (bold cap + silhouette + vertical tool bars)
        ax.add_patch(
            Wedge((cx + 0.05 * s, cy + 0.26 * s), 0.27 * s, 0, 180, facecolor=color, edgecolor="none", zorder=5)
        )
        ax.add_patch(
            FancyBboxPatch(
                (cx - 0.32 * s, cy + 0.20 * s),
                0.74 * s,
                0.10 * s,
                boxstyle=f"round,pad=0,rounding_size={0.045 * s}",
                facecolor=color,
                edgecolor="none",
                zorder=5,
            )
        )
        ax.add_patch(Circle((cx + 0.05 * s, cy + 0.10 * s), 0.185 * s, facecolor=color, edgecolor="none", zorder=5))
        torso = [
            (cx - 0.30 * s, cy - 0.56 * s),
            (cx - 0.28 * s, cy - 0.12 * s),
            (cx - 0.10 * s, cy - 0.03 * s),
            (cx + 0.20 * s, cy - 0.03 * s),
            (cx + 0.38 * s, cy - 0.12 * s),
            (cx + 0.40 * s, cy - 0.56 * s),
        ]
        ax.add_patch(Polygon(torso, closed=True, facecolor=color, edgecolor="none", zorder=5))
        ax.add_patch(
            Polygon(
                [(cx - 0.06 * s, cy - 0.03 * s), (cx + 0.16 * s, cy - 0.03 * s), (cx + 0.05 * s, cy - 0.30 * s)],
                closed=True,
                facecolor=bg,
                edgecolor="none",
                zorder=6,
            )
        )
        ax.plot([cx - 0.14 * s, cx - 0.14 * s], [cy - 0.56 * s, cy - 0.10 * s], color=bg, lw=lw * 0.58, zorder=6)
        ax.plot([cx + 0.24 * s, cx + 0.24 * s], [cy - 0.56 * s, cy - 0.10 * s], color=bg, lw=lw * 0.58, zorder=6)
        tx = cx - 0.46 * s
        ax.plot([tx, tx], [cy - 0.56 * s, cy + 0.16 * s], color=color, lw=lw * 1.15, solid_capstyle="round", zorder=5)
        ax.plot([tx - 0.13 * s, tx + 0.13 * s], [cy - 0.04 * s, cy - 0.04 * s], color=color, lw=lw * 0.95, zorder=5)
        for dx in (-0.13, 0.0, 0.13):
            ax.plot([tx + dx * s, tx + dx * s], [cy - 0.04 * s, cy + 0.22 * s], color=color, lw=lw * 0.85, zorder=5)

    elif key == "HS":
        # Streamline / horizontal stock capsule silhouette (fuller body)
        verts = [
            (cx - 0.60 * s, cy + 0.02 * s),
            (cx - 0.32 * s, cy + 0.36 * s),
            (cx + 0.14 * s, cy + 0.27 * s),
            (cx + 0.38 * s, cy + 0.09 * s),
            (cx + 0.62 * s, cy + 0.28 * s),
            (cx + 0.52 * s, cy + 0.00 * s),
            (cx + 0.62 * s, cy - 0.26 * s),
            (cx + 0.36 * s, cy - 0.09 * s),
            (cx + 0.06 * s, cy - 0.30 * s),
            (cx - 0.36 * s, cy - 0.28 * s),
            (cx - 0.60 * s, cy + 0.02 * s),
        ]
        ax.add_patch(Polygon(verts, closed=True, facecolor=color, edgecolor="none", zorder=5))
        ax.add_patch(Circle((cx - 0.38 * s, cy + 0.06 * s), 0.06 * s, facecolor=bg, edgecolor="none", zorder=6))
        ax.plot([cx - 0.22 * s, cx + 0.12 * s], [cy + 0.02 * s, cy + 0.02 * s], color=bg, lw=lw * 0.45, zorder=6)

    elif key == "PO":
        # Dense cluster of load unit silhouettes
        positions = [
            (-0.42, -0.06, 0.78),
            (0.42, -0.06, 0.78),
            (-0.23, -0.02, 0.92),
            (0.23, -0.02, 0.92),
            (0.0, 0.06, 1.04),
            (-0.12, -0.22, 0.80),
            (0.12, -0.22, 0.80),
        ]
        for dx, dy, sc in positions:
            px = cx + dx * s
            py = cy + dy * s
            w = 0.20 * s * sc
            h = 0.44 * s * sc
            ax.add_patch(Circle((px, py + h * 0.64), 0.11 * s * sc, facecolor=color, edgecolor=bg, lw=lw * 0.28, zorder=6))
            ax.add_patch(
                FancyBboxPatch(
                    (px - w / 2, py - h * 0.78),
                    w,
                    h * 1.24,
                    boxstyle=f"round,pad=0,rounding_size={0.05 * s * sc}",
                    facecolor=color,
                    edgecolor=bg,
                    linewidth=lw * 0.24,
                    zorder=5 if sc < 0.9 else 6,
                )
            )
        ax.plot([cx - 0.50 * s, cx + 0.50 * s], [cy - 0.52 * s, cy - 0.52 * s], color=bg, lw=lw * 0.35, zorder=7)

    elif key == "WF":
        # Dual horizontal flow channels + curved collector loop on right
        for oy, ox, sc in [(0.16, -0.18, 0.56), (-0.18, -0.24, 0.52)]:
            fx, fy = cx + ox * s, cy + oy * s
            pts = [
                (fx - 0.50 * s * sc, fy),
                (fx - 0.18 * s * sc, fy + 0.26 * s * sc),
                (fx + 0.20 * s * sc, fy + 0.08 * s * sc),
                (fx + 0.44 * s * sc, fy + 0.22 * s * sc),
                (fx + 0.36 * s * sc, fy),
                (fx + 0.44 * s * sc, fy - 0.22 * s * sc),
                (fx + 0.20 * s * sc, fy - 0.08 * s * sc),
                (fx - 0.18 * s * sc, fy - 0.24 * s * sc),
            ]
            ax.add_patch(Polygon(pts, closed=True, facecolor=color, edgecolor="none", zorder=5))
        # Curved flow hook / valve on right
        hx = cx + 0.36 * s
        ax.plot([hx, hx], [cy + 0.50 * s, cy - 0.18 * s], color=color, lw=lw * 1.15, solid_capstyle="round", zorder=5)
        ax.add_patch(
            Arc((hx - 0.14 * s, cy - 0.18 * s), 0.28 * s, 0.34 * s, theta1=180, theta2=360, color=color, lw=lw * 1.15, zorder=5)
        )
        ax.add_patch(Polygon([(hx - 0.28 * s, cy - 0.18 * s), (hx - 0.34 * s, cy - 0.05 * s), (hx - 0.20 * s, cy - 0.08 * s)], closed=True, facecolor=color, zorder=5))

    elif key == "HA":
        # Output tray / collector hopper with grid lattice & stacked items
        # Top arched items inside tray
        for ox, oy, rx in [(-0.26, 0.06, 0.22), (0.04, 0.10, 0.25), (0.28, 0.04, 0.18)]:
            ax.add_patch(Wedge((cx + ox * s, cy + oy * s), rx * s, 0, 180, facecolor=color, edgecolor=bg, lw=lw * 0.3, zorder=4))
        # Tray body (trapezoid)
        tray = [
            (cx - 0.50 * s, cy + 0.06 * s),
            (cx + 0.50 * s, cy + 0.06 * s),
            (cx + 0.38 * s, cy - 0.42 * s),
            (cx - 0.38 * s, cy - 0.42 * s),
        ]
        ax.add_patch(Polygon(tray, closed=True, facecolor=color, edgecolor=color, lw=lw * 0.6, zorder=5))
        # White diagonal mesh window
        mesh = [
            (cx - 0.38 * s, cy - 0.02 * s),
            (cx + 0.38 * s, cy - 0.02 * s),
            (cx + 0.30 * s, cy - 0.34 * s),
            (cx - 0.30 * s, cy - 0.34 * s),
        ]
        ax.add_patch(Polygon(mesh, closed=True, facecolor=bg, edgecolor="none", zorder=6))
        for k in np.linspace(-0.28, 0.28, 5):
            ax.plot([cx + (k - 0.09) * s, cx + (k + 0.09) * s], [cy - 0.34 * s, cy - 0.02 * s], color=color, lw=lw * 0.45, zorder=7)
            ax.plot([cx + (k - 0.09) * s, cx + (k + 0.09) * s], [cy - 0.02 * s, cy - 0.34 * s], color=color, lw=lw * 0.45, zorder=7)
        # Rim bar
        ax.plot([cx - 0.56 * s, cx + 0.56 * s], [cy + 0.06 * s, cy + 0.06 * s], color=color, lw=lw * 1.15, solid_capstyle="round", zorder=8)

    elif key == "DE":
        # Control panel / regulator sign silhouette
        # Sign board upper-left
        ax.add_patch(
            FancyBboxPatch(
                (cx - 0.46 * s, cy + 0.14 * s),
                0.56 * s,
                0.38 * s,
                boxstyle=f"round,pad=0,rounding_size={0.03 * s}",
                facecolor=color,
                edgecolor="none",
                zorder=5,
            )
        )
        # Sign inner white slider bars
        for dx in (-0.30, -0.18, -0.06):
            ax.plot([cx + dx * s, cx + dx * s], [cy + 0.20 * s, cy + 0.46 * s], color=bg, lw=lw * 0.65, zorder=6)
        # Pole from sign down
        ax.plot([cx - 0.18 * s, cx - 0.18 * s], [cy - 0.10 * s, cy + 0.16 * s], color=color, lw=lw * 1.0, zorder=5)
        # Regulator node figure on right
        ax.add_patch(Circle((cx + 0.16 * s, cy + 0.02 * s), 0.13 * s, facecolor=color, edgecolor="none", zorder=5))
        body = [
            (cx + 0.02 * s, cy - 0.52 * s),
            (cx + 0.02 * s, cy - 0.13 * s),
            (cx + 0.30 * s, cy - 0.13 * s),
            (cx + 0.30 * s, cy - 0.52 * s),
        ]
        ax.add_patch(Polygon(body, closed=True, facecolor=color, edgecolor="none", zorder=5))
        # Raised arm holding sign pole
        ax.plot([cx + 0.04 * s, cx - 0.18 * s], [cy - 0.16 * s, cy - 0.02 * s], color=color, lw=lw * 1.15, solid_capstyle="round", zorder=5)
        ax.plot([cx + 0.29 * s, cx + 0.36 * s], [cy - 0.18 * s, cy - 0.36 * s], color=color, lw=lw * 0.9, solid_capstyle="round", zorder=5)

    elif key == "WA":
        # Bold crossed impulse bars / disturbance X-emblem
        for sign in (1, -1):
            ux, uy = sign * 0.7071, 0.7071
            nx_, ny_ = -uy, ux
            # Thick tapered bar polygon
            tip = (cx + ux * 0.54 * s, cy + uy * 0.54 * s)
            sh_l = (cx + ux * 0.40 * s + nx_ * 0.095 * s, cy + uy * 0.40 * s + ny_ * 0.095 * s)
            sh_r = (cx + ux * 0.40 * s - nx_ * 0.095 * s, cy + uy * 0.40 * s - ny_ * 0.095 * s)
            bs_l = (cx - ux * 0.24 * s + nx_ * 0.085 * s, cy - uy * 0.24 * s + ny_ * 0.085 * s)
            bs_r = (cx - ux * 0.24 * s - nx_ * 0.085 * s, cy - uy * 0.24 * s - ny_ * 0.085 * s)
            ax.add_patch(Polygon([bs_l, sh_l, tip, sh_r, bs_r], closed=True, facecolor=color, edgecolor="none", zorder=5))
            # White centerline groove
            ax.plot(
                [cx - ux * 0.14 * s, cx + ux * 0.38 * s],
                [cy - uy * 0.14 * s, cy + uy * 0.38 * s],
                color=bg,
                lw=lw * 0.30,
                zorder=6,
            )
            # Crossguard bar
            gx, gy = cx - ux * 0.26 * s, cy - uy * 0.26 * s
            ax.plot(
                [gx - nx_ * 0.18 * s, gx + nx_ * 0.18 * s],
                [gy - ny_ * 0.18 * s, gy + ny_ * 0.18 * s],
                color=color,
                lw=lw * 1.65,
                solid_capstyle="round",
                zorder=7,
            )
            # Handle + pommel dot
            ax.plot(
                [gx, cx - ux * 0.46 * s],
                [gy, cy - uy * 0.46 * s],
                color=color,
                lw=lw * 1.35,
                solid_capstyle="round",
                zorder=6,
            )
            ax.add_patch(Circle((cx - ux * 0.50 * s, cy - uy * 0.50 * s), 0.095 * s, facecolor=color, edgecolor="none", zorder=7))

    elif key == "EC":
        # Dual interlocking gears with efficiency symbol
        def _gear(gx, gy, r_out, r_in, n_teeth=8):
            pts = []
            for i in range(n_teeth):
                a0 = 2 * np.pi * i / n_teeth
                da = 2 * np.pi / n_teeth
                for frac, rr in [(0.0, r_in), (0.18, r_out), (0.48, r_out), (0.66, r_in)]:
                    ang = a0 + frac * da
                    pts.append((gx + rr * np.cos(ang), gy + rr * np.sin(ang)))
            ax.add_patch(Polygon(pts, closed=True, facecolor=color, edgecolor="none", zorder=5))

        _gear(cx - 0.10 * s, cy + 0.06 * s, 0.47 * s, 0.36 * s, n_teeth=8)
        ax.add_patch(Circle((cx - 0.10 * s, cy + 0.06 * s), 0.24 * s, facecolor=bg, edgecolor="none", zorder=6))
        ax.text(
            cx - 0.10 * s,
            cy + 0.06 * s,
            r"$\eta$",
            ha="center",
            va="center",
            fontsize=max(6.0, s * 39),
            fontweight="bold",
            color=color,
            zorder=7,
        )
        _gear(cx + 0.35 * s, cy - 0.29 * s, 0.27 * s, 0.19 * s, n_teeth=7)
        ax.add_patch(Circle((cx + 0.35 * s, cy - 0.29 * s), 0.095 * s, facecolor=bg, edgecolor="none", zorder=6))


# ---------------------------------------------------------------------------
# Panel a helpers: directed signed edges & self-loops
# ---------------------------------------------------------------------------
def _unit(vx, vy):
    d = np.hypot(vx, vy)
    return vx / d, vy / d


def _draw_edge_line(ax, p0, p1, r, sign="+", color="#111111", lw=1.35):
    ux, uy = _unit(p1[0] - p0[0], p1[1] - p0[1])
    start = (p0[0] + ux * r, p0[1] + uy * r)
    end_pad = r + (0.045 if sign == "-" else 0.015)
    end = (p1[0] - ux * end_pad, p1[1] - uy * end_pad)
    if sign == "+":
        arr = FancyArrowPatch(
            start,
            (p1[0] - ux * r, p1[1] - uy * r),
            arrowstyle="-|>,head_length=5.5,head_width=2.8",
            linewidth=lw,
            color=color,
            mutation_scale=1.0,
            zorder=3,
        )
        ax.add_patch(arr)
    else:
        ax.plot([start[0], end[0]], [start[1], end[1]], color=color, lw=lw, zorder=3)
        dot_pos = (p1[0] - ux * (r + 0.036), p1[1] - uy * (r + 0.036))
        ax.add_patch(Circle(dot_pos, 0.040, facecolor=color, edgecolor="none", zorder=4))


def _draw_curved_edge(ax, p_start, p_ctrl1, p_ctrl2, p_end, sign="+", color="#111111", lw=1.35):
    verts = [p_start, p_ctrl1, p_ctrl2, p_end]
    codes = [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4]
    path = MplPath(verts, codes)
    if sign == "+":
        ax.add_patch(PathPatch(path, facecolor="none", edgecolor=color, lw=lw, zorder=3))
        # Compute tangent at t=1
        tx, ty = 3 * (p_end[0] - p_ctrl2[0]), 3 * (p_end[1] - p_ctrl2[1])
        ux, uy = _unit(tx, ty)
        tip = p_end
        base = (p_end[0] - ux * 0.14, p_end[1] - uy * 0.14)
        ax.add_patch(
            FancyArrowPatch(
                base,
                tip,
                arrowstyle="-|>,head_length=5.5,head_width=2.8",
                linewidth=lw,
                color=color,
                mutation_scale=1.0,
                zorder=4,
            )
        )
    else:
        # Shorten end slightly along tangent so filled dot sits cleanly at node rim
        tx, ty = 3 * (p_end[0] - p_ctrl2[0]), 3 * (p_end[1] - p_ctrl2[1])
        ux, uy = _unit(tx, ty)
        end_line = (p_end[0] - ux * 0.032, p_end[1] - uy * 0.032)
        path_s = MplPath([p_start, p_ctrl1, p_ctrl2, end_line], codes)
        ax.add_patch(PathPatch(path_s, facecolor="none", edgecolor=color, lw=lw, zorder=3))
        ax.add_patch(Circle(end_line, 0.040, facecolor=color, edgecolor="none", zorder=4))


def _draw_self_loop(ax, cx, cy, r, color="#111111", lw=1.3):
    # Right-side negative self-loop exiting at +18° and returning at -18° with black dot
    a1, a2 = np.deg2rad(16), np.deg2rad(-19)
    p0 = (cx + r * np.cos(a1), cy + r * np.sin(a1))
    p_dot = (cx + (r + 0.036) * np.cos(a2), cy + (r + 0.036) * np.sin(a2))
    c1 = (cx + r + 0.44, cy + 0.28)
    c2 = (cx + r + 0.44, cy - 0.30)
    verts = [p0, c1, c2, p_dot]
    codes = [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4]
    ax.add_patch(PathPatch(MplPath(verts, codes), facecolor="none", edgecolor=color, lw=lw, zorder=3))
    ax.add_patch(Circle(p_dot, 0.038, facecolor=color, edgecolor="none", zorder=4))


# ---------------------------------------------------------------------------
# Dendrogram helper
# ---------------------------------------------------------------------------
def _draw_dendrogram_bracket(ax, x1, x2, y1, y2, y_join, lw=1.0, color="#111111", horizontal=False):
    if not horizontal:
        ax.plot([x1, x1, x2, x2], [y1, y_join, y_join, y2], color=color, lw=lw, solid_capstyle="projecting", zorder=3)
    else:
        ax.plot([y1, y_join, y_join, y2], [x1, x1, x2, x2], color=color, lw=lw, solid_capstyle="projecting", zorder=3)


# ---------------------------------------------------------------------------
# Main figure builder
# ---------------------------------------------------------------------------
def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, neg_edge, pos_edge, node_edge, recolor = _resolve_theme()

    # Exact aspect ratio of reference (1826 x 1017 => 1.7955)
    fig = plt.figure(figsize=(12.2, 6.8), facecolor="#FFFFFF")

    # Domain-neutral localized labels (2-char Chinese matching 2-letter original footprint)
    labels = {
        "CC": "热场",
        "AG": "产能",
        "HS": "存量",
        "PO": "负载",
        "WF": "流量",
        "HA": "输出",
        "DE": "调控",
        "WA": "扰动",
        "EC": "效率",
    }

    # -----------------------------------------------------------------------
    # PANEL a: Directed Causal Loop Network
    # -----------------------------------------------------------------------
    ax_a = fig.add_axes([0.002, 0.022, 0.435, 0.948], facecolor="none")
    ax_a.set_xlim(0, 5.307)   # 0.435 * 12.2
    ax_a.set_ylim(0, 6.446)   # 0.948 * 6.8
    ax_a.set_aspect("equal")
    ax_a.axis("off")

    nodes = {
        "CC": (0.54, 5.65),
        "AG": (2.56, 5.65),
        "HS": (0.54, 3.86),
        "PO": (2.56, 3.86),
        "WF": (4.58, 3.86),
        "HA": (0.54, 2.08),
        "DE": (2.56, 2.08),
        "WA": (4.58, 2.08),
        "EC": (2.56, 0.49),
    }
    R = 0.45
    edge_col = "#111111"

    # Negative self-loops on all 9 nodes
    for k, (nx, ny) in nodes.items():
        _draw_self_loop(ax_a, nx, ny, R, color=edge_col, lw=1.28)

    # Straight directed edges
    _draw_edge_line(ax_a, nodes["AG"], nodes["CC"], R, sign="-", color=edge_col, lw=1.35)
    _draw_edge_line(ax_a, nodes["CC"], nodes["HS"], R, sign="-", color=edge_col, lw=1.35)
    _draw_edge_line(ax_a, nodes["HS"], nodes["HA"], R, sign="+", color=edge_col, lw=1.35)
    _draw_edge_line(ax_a, nodes["AG"], nodes["PO"], R, sign="+", color=edge_col, lw=1.35)
    _draw_edge_line(ax_a, nodes["PO"], nodes["WF"], R, sign="+", color=edge_col, lw=1.35)
    _draw_edge_line(ax_a, nodes["WF"], nodes["HA"], R, sign="+", color=edge_col, lw=1.35)
    _draw_edge_line(ax_a, nodes["WA"], nodes["AG"], R, sign="-", color=edge_col, lw=1.35)
    _draw_edge_line(ax_a, nodes["WA"], nodes["EC"], R, sign="-", color=edge_col, lw=1.35)
    _draw_edge_line(ax_a, nodes["EC"], nodes["HA"], R, sign="+", color=edge_col, lw=1.35)
    _draw_edge_line(ax_a, nodes["EC"], nodes["DE"], R, sign="+", color=edge_col, lw=1.35)
    _draw_edge_line(ax_a, nodes["DE"], nodes["HA"], R, sign="+", color=edge_col, lw=1.35)

    # Curved edge 1: AG -> DE (dot at DE top, arcing slightly right around PO)
    p_ag = (nodes["AG"][0] + R * np.cos(np.deg2rad(-65)), nodes["AG"][1] + R * np.sin(np.deg2rad(-65)))
    p_de_top = (nodes["DE"][0], nodes["DE"][1] + R)
    _draw_curved_edge(
        ax_a,
        p_ag,
        (nodes["PO"][0] + 0.72, nodes["PO"][1] + 0.76),
        (nodes["PO"][0] + 0.72, nodes["PO"][1] - 0.68),
        p_de_top,
        sign="-",
        color=edge_col,
        lw=1.35,
    )

    # Curved edge 2: PO -> EC (arrow at EC top-right, arcing smoothly right of DE)
    p_po = (nodes["PO"][0] + R * np.cos(np.deg2rad(-56)), nodes["PO"][1] + R * np.sin(np.deg2rad(-56)))
    p_ec_tr = (nodes["EC"][0] + R * np.cos(np.deg2rad(65)), nodes["EC"][1] + R * np.sin(np.deg2rad(65)))
    _draw_curved_edge(
        ax_a,
        p_po,
        (nodes["DE"][0] + 0.80, nodes["DE"][1] + 0.70),
        (nodes["DE"][0] + 0.80, nodes["DE"][1] - 0.62),
        p_ec_tr,
        sign="+",
        color=edge_col,
        lw=1.35,
    )

    # Curved edge 3: WA -> HA (arrow at HA upper-right, arching smoothly above DE)
    p_wa = (nodes["WA"][0] + R * np.cos(np.deg2rad(164)), nodes["WA"][1] + R * np.sin(np.deg2rad(164)))
    p_ha_ur = (nodes["HA"][0] + R * np.cos(np.deg2rad(14)), nodes["HA"][1] + R * np.sin(np.deg2rad(14)))
    _draw_curved_edge(
        ax_a,
        p_wa,
        (nodes["DE"][0] + 0.90, nodes["DE"][1] + 0.76),
        (nodes["DE"][0] - 0.90, nodes["DE"][1] + 0.76),
        p_ha_ur,
        sign="+",
        color=edge_col,
        lw=1.35,
    )

    # Draw node circles, monochrome icons, and localized labels
    for k, (nx, ny) in nodes.items():
        ax_a.add_patch(
            Circle((nx, ny), R, facecolor="#FFFFFF", edgecolor=node_edge, linewidth=1.45, zorder=4)
        )
        _draw_icon(ax_a, k, nx, ny, s=0.365, color="#0B0B0B", bg="#FFFFFF")
        ax_a.text(
            nx,
            ny - R - 0.125,
            labels[k],
            ha="center",
            va="top",
            fontsize=11.2,
            color="#111111",
            fontweight="normal",
        )

    # -----------------------------------------------------------------------
    # PANEL b: Clustered Response Matrix Heatmap
    # -----------------------------------------------------------------------
    hm_x0, hm_w = 0.556, 0.374
    hm_y0, hm_h = 0.105, 0.671  # (0.374*12.2)=4.56in, (0.671*6.8)=4.56in => square cells!

    rows = ["EC", "PO", "AG", "WF", "HA", "DE", "HS", "CC", "WA"]
    cols = ["HS", "WA", "CC", "DE", "HA", "WF", "EC", "AG", "PO"]

    # Exact qualitative response strength matrix in [-100, +100]
    M = np.array(
        [
            [-100, -100,   0,  80, 100,  100,  100,  100,  100],  # EC
            [-100, -100,   0,  80, 100,  100,  100,  100,  100],  # PO
            [ -40, -100,   0, -40,  60,  100,  100,  100,  100],  # AG
            [-100,    0,   0,   0, 100,  100,    0,    0,    0],  # WF
            [-100,    0,   0,   0, 100,    0,    0,    0,    0],  # HA
            [-100,    0,   0, 100, 100,    0,    0,    0,    0],  # DE
            [ 100,    0,   0,   0, 100,    0,    0,    0,    0],  # HS
            [  20,  100, 100,  40, -60, -100, -100, -100, -100],  # CC
            [ 100,  100,   0, -20, -80, -100, -100, -100, -100],  # WA
        ],
        dtype=float,
    )

    txt_mat = [
        ["−",  "−",  "0", "+",  "+",  "+", "+", "+", "+"],
        ["−",  "−",  "0", "+",  "+",  "+", "+", "+", "+"],
        ["?−", "−",  "0", "?−", "?+", "+", "+", "+", "+"],
        ["−",  "0",  "0", "0",  "+",  "+", "0", "0", "0"],
        ["−",  "0",  "0", "0",  "+",  "0", "0", "0", "0"],
        ["−",  "0",  "0", "+",  "+",  "0", "0", "0", "0"],
        ["+",  "0",  "0", "0",  "+",  "0", "0", "0", "0"],
        ["0*", "+",  "+", "?+", "−",  "−", "−", "−", "−"],
        ["+",  "+",  "0", "0*", "−",  "−", "−", "−", "−"],
    ]

    ax_hm = fig.add_axes([hm_x0, hm_y0, hm_w, hm_h], facecolor="#FFFFFF")
    ax_hm.set_xlim(0, 9)
    ax_hm.set_ylim(9, 0)  # row 0 at top
    ax_hm.axis("off")

    norm = Normalize(vmin=-100, vmax=100)

    # Render each cell with crisp diagonal white stripes matching the reference
    hatch_lw = 0.64
    hatch_alpha = 0.78
    for r in range(9):
        for c in range(9):
            val = M[r, c]
            lbl = txt_mat[r][c]
            fc = cmap(norm(val))
            rect = Rectangle((c, r), 1.0, 1.0, facecolor=fc, edgecolor="none", zorder=1)
            ax_hm.add_patch(rect)

            if val != 0:
                # Diagonal white stripe pattern clipped to this cell
                clip_rect = Rectangle((c, r), 1.0, 1.0, transform=ax_hm.transData)
                step = 0.22
                if val < 0:
                    # Top-left to bottom-right diagonal hatch
                    for off in np.arange(-1.0, 1.01, step):
                        ln, = ax_hm.plot(
                            [c + off, c + off + 1.0],
                            [r, r + 1.0],
                            color="#FFFFFF",
                            lw=hatch_lw,
                            alpha=hatch_alpha,
                            zorder=2,
                        )
                        ln.set_clip_path(clip_rect)
                else:
                    # Bottom-left to top-right diagonal hatch
                    for off in np.arange(0.0, 2.01, step):
                        ln, = ax_hm.plot(
                            [c + off - 1.0, c + off],
                            [r + 1.0, r],
                            color="#FFFFFF",
                            lw=hatch_lw,
                            alpha=hatch_alpha,
                            zorder=2,
                        )
                        ln.set_clip_path(clip_rect)

            # Text contrast
            lum = 0.299 * fc[0] + 0.587 * fc[1] + 0.114 * fc[2]
            if val == 0 or lbl == "0*":
                tc = "#111111" if lum > 0.55 else "#FFFFFF"
                pe_eff = None
            elif lum > 0.58:
                tc = "#FFFFFF"
                pe_eff = [pe.withStroke(linewidth=0.45, foreground="#444444", alpha=0.30)]
            else:
                tc = "#FFFFFF"
                pe_eff = None

            fs = 12.6 if lbl in ("+", "−", "0") else 11.8
            t = ax_hm.text(
                c + 0.5,
                r + 0.5,
                lbl,
                ha="center",
                va="center",
                fontsize=fs,
                color=tc,
                fontweight="normal",
                zorder=4,
            )
            if pe_eff:
                t.set_path_effects(pe_eff)

    # -----------------------------------------------------------------------
    # Top column dendrogram
    # -----------------------------------------------------------------------
    ax_top = fig.add_axes([hm_x0, hm_y0 + hm_h, hm_w, 0.172], facecolor="none")
    ax_top.set_xlim(0, 9)
    ax_top.set_ylim(0, 1.05)
    ax_top.axis("off")

    # Leaves centered at i + 0.5 for i=0..8 (HS, WA, CC, DE, HA, WF, EC, AG, PO)
    _draw_dendrogram_bracket(ax_top, 0.5, 1.5, 0.0, 0.0, 0.35, lw=1.05)       # HS-WA
    _draw_dendrogram_bracket(ax_top, 2.5, 3.5, 0.0, 0.0, 0.35, lw=1.05)       # CC-DE
    _draw_dendrogram_bracket(ax_top, 1.0, 3.0, 0.35, 0.35, 0.62, lw=1.05)     # (HS,WA)-(CC,DE)

    _draw_dendrogram_bracket(ax_top, 7.5, 8.5, 0.0, 0.0, 0.07, lw=1.05)       # AG-PO
    _draw_dendrogram_bracket(ax_top, 6.5, 8.0, 0.0, 0.07, 0.11, lw=1.05)      # EC-(AG,PO)
    _draw_dendrogram_bracket(ax_top, 5.5, 7.25, 0.0, 0.11, 0.18, lw=1.05)     # WF-(EC,AG,PO)
    _draw_dendrogram_bracket(ax_top, 4.5, 6.375, 0.0, 0.18, 0.62, lw=1.05)    # HA-(WF,EC,AG,PO)

    _draw_dendrogram_bracket(ax_top, 2.0, 5.4375, 0.62, 0.62, 0.99, lw=1.05)  # root

    # -----------------------------------------------------------------------
    # Left row dendrogram
    # -----------------------------------------------------------------------
    ax_left = fig.add_axes([0.448, hm_y0, hm_x0 - 0.448, hm_h], facecolor="none")
    ax_left.set_xlim(-1.05, 0.0)
    ax_left.set_ylim(9, 0)  # row 0 at top
    ax_left.axis("off")

    # Leaves centered at r + 0.5 for r=0..8 (EC, PO, AG, WF, HA, DE, HS, CC, WA)
    _draw_dendrogram_bracket(ax_left, 0.5, 1.5, 0.0, 0.0, -0.05, lw=1.05, horizontal=True)     # EC-PO
    _draw_dendrogram_bracket(ax_left, 1.0, 2.5, -0.05, 0.0, -0.16, lw=1.05, horizontal=True)   # (EC,PO)-AG

    _draw_dendrogram_bracket(ax_left, 3.5, 4.5, 0.0, 0.0, -0.05, lw=1.05, horizontal=True)     # WF-HA
    _draw_dendrogram_bracket(ax_left, 4.0, 5.5, -0.05, 0.0, -0.09, lw=1.05, horizontal=True)   # (WF,HA)-DE
    _draw_dendrogram_bracket(ax_left, 4.75, 6.5, -0.09, 0.0, -0.19, lw=1.05, horizontal=True)  # (WF,HA,DE)-HS

    _draw_dendrogram_bracket(ax_left, 1.75, 5.625, -0.16, -0.19, -0.58, lw=1.05, horizontal=True)  # R1-R2
    _draw_dendrogram_bracket(ax_left, 7.5, 8.5, 0.0, 0.0, -0.18, lw=1.05, horizontal=True)          # CC-WA
    _draw_dendrogram_bracket(ax_left, 3.6875, 8.0, -0.58, -0.18, -0.99, lw=1.05, horizontal=True)   # root

    # -----------------------------------------------------------------------
    # Row icons & labels (right of heatmap)
    # -----------------------------------------------------------------------
    ax_ricons = fig.add_axes([hm_x0 + hm_w + 0.004, hm_y0, 0.068, hm_h], facecolor="none")
    ax_ricons.set_xlim(0, 0.068 * 12.2)
    ax_ricons.set_ylim(hm_h * 6.8, 0)
    ax_ricons.set_aspect("equal")
    ax_ricons.axis("off")

    cell_h_in = (hm_h * 6.8) / 9.0
    for r, key in enumerate(rows):
        yc = (r + 0.5) * cell_h_in
        _draw_icon(ax_ricons, key, 0.185, yc, s=0.165, color="#0D0D0D", bg="#FFFFFF")
        ax_ricons.text(
            0.395,
            yc,
            labels[key],
            ha="left",
            va="center",
            fontsize=11.0,
            color="#111111",
        )

    # -----------------------------------------------------------------------
    # Column icons & labels (below heatmap)
    # -----------------------------------------------------------------------
    ax_cicons = fig.add_axes([hm_x0, 0.008, hm_w, hm_y0 - 0.010], facecolor="none")
    ax_cicons.set_xlim(0, hm_w * 12.2)
    ax_cicons.set_ylim(0, (hm_y0 - 0.010) * 6.8)
    ax_cicons.set_aspect("equal")
    ax_cicons.axis("off")

    cell_w_in = (hm_w * 12.2) / 9.0
    for c, key in enumerate(cols):
        xc = (c + 0.5) * cell_w_in
        _draw_icon(ax_cicons, key, xc, 0.455, s=0.165, color="#0D0D0D", bg="#FFFFFF")
        ax_cicons.text(
            xc,
            0.145,
            labels[key],
            ha="center",
            va="center",
            fontsize=11.0,
            color="#111111",
        )

    # -----------------------------------------------------------------------
    # Colorbar (top-left of Panel b, above left dendrogram)
    # -----------------------------------------------------------------------
    ax_cb = fig.add_axes([0.448, 0.870, 0.104, 0.048], facecolor="#FFFFFF")
    grad = np.linspace(-100, 100, 256).reshape(1, -1)
    ax_cb.imshow(grad, extent=[-100, 100, 0, 1], aspect="auto", cmap=cmap, norm=norm, zorder=1)
    # Diagonal white hatch overlay on colorbar matching heatmap
    for off in np.arange(-120, 10, 13):
        ln, = ax_cb.plot([off, off + 34], [0, 1], color="#FFFFFF", lw=0.60, alpha=0.65, zorder=2)
        ln.set_clip_box(ax_cb.bbox)
    for off in np.arange(-12, 130, 13):
        ln, = ax_cb.plot([off - 34, off], [0, 1], color="#FFFFFF", lw=0.60, alpha=0.65, zorder=2)
        ln.set_clip_box(ax_cb.bbox)
    ax_cb.set_xlim(-100, 100)
    ax_cb.set_ylim(0, 1)
    ax_cb.set_yticks([])
    ax_cb.set_xticks([-100, 0, 100])
    ax_cb.set_xticklabels(["−100", "0", "100"], fontsize=9.2, color="#111111")
    ax_cb.tick_params(axis="x", length=0, pad=3)
    for sp in ax_cb.spines.values():
        sp.set_visible(False)
    ax_cb.text(0, -0.92, "响应强度", ha="center", va="top", fontsize=11.0, color="#111111", transform=ax_cb.transData)

    # -----------------------------------------------------------------------
    # Panel labels "a" and "b"
    # -----------------------------------------------------------------------
    fig.text(0.008, 0.972, "a", fontsize=16.5, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.436, 0.972, "b", fontsize=16.5, fontweight="bold", ha="left", va="top", color="#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.04)
    plt.close(fig)


if __name__ == "__main__":
    main()
