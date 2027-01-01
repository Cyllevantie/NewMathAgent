import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _mix_hex(hex_a: str, hex_b: str, weight_b: float) -> str:
    ra, ga, ba = mcolors.to_rgb(hex_a)
    rb, gb, bb = mcolors.to_rgb(hex_b)
    return mcolors.to_hex((
        ra * (1.0 - weight_b) + rb * weight_b,
        ga * (1.0 - weight_b) + gb * weight_b,
        ba * (1.0 - weight_b) + bb * weight_b,
    ))


def _resolve_colors():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    themed = bool(pal_env or custom_env or cmap_env)
    if not themed:
        return {
            "themed": False,
            "cmap": None,
            "down_dot": "#406EC9",
            "down_text": "#1737F5",
            "up_dot": "#E64A21",
            "up_text": "#F02E0B",
            "neutral": "#CECECE",
            "box_face": "#FDF0E4",
            "leader": "#A6A6A6",
        }

    cmap = plt.get_cmap(cmap_env) if cmap_env else None
    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 2:
            pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
        up_dot = pal[0]
        down_dot = pal[1]
        neutral = _mix_hex(pal[2] if len(pal) > 2 else "#B8B8B8", "#E6E6E6", 0.72)
    else:
        down_dot = mcolors.to_hex(cmap(0.22))
        up_dot = mcolors.to_hex(cmap(0.84))
        neutral = "#CFCFCF"

    if cmap is not None and (pal_env or custom_env):
        # Blend lightly toward continuous cmap endpoints for clear theme contrast
        down_dot = _mix_hex(down_dot, mcolors.to_hex(cmap(0.28)), 0.35)
        up_dot = _mix_hex(up_dot, mcolors.to_hex(cmap(0.82)), 0.35)

    down_text = _mix_hex(down_dot, "#000000", 0.15)
    up_text = _mix_hex(up_dot, "#000000", 0.08)
    box_face = _mix_hex(up_dot, "#FFFFFF", 0.80)
    if cmap is not None:
        box_face = _mix_hex(mcolors.to_hex(cmap(0.88)), "#FFFFFF", 0.76)

    return {
        "themed": True,
        "cmap": cmap,
        "down_dot": down_dot,
        "down_text": down_text,
        "up_dot": up_dot,
        "up_text": up_text,
        "neutral": neutral,
        "box_face": box_face,
        "leader": "#9E9E9E",
    }


def _generate_volcano_data(seed: int = 42):
    rng = np.random.default_rng(seed)

    # Key anchored points for down-regulated (left, blue) wing
    down_anchors = np.array([
        [-3.48, 61.2],   # M-104
        [-2.82, 56.1],
        [-2.35, 47.9],
        [-1.92, 40.3],   # M-082
        [-2.44, 34.4],   # M-067
        [-2.20, 30.8],   # M-055
        [-1.90, 22.8],   # M-041
        [-1.78, 18.2],   # M-033
        [-1.66, 13.7],   # M-028
        [-1.55, 7.6],    # M-019
        [-7.52, 4.9],
        [-7.20, 4.1],
        [-6.60, 3.8],
        [-6.05, 3.4],
        [-5.35, 5.2],
        [-4.90, 2.2],
        [-4.40, 2.6],
        [-3.75, 2.1],
        [-2.62, 36.2],
        [-2.52, 31.8],
        [-2.08, 30.0],
        [-1.85, 30.4],
    ])

    # Generate remaining down-regulated points so total == 434
    n_down_rem = 434 - len(down_anchors)
    n_d_core = 265
    n_d_mid = 115
    n_d_tail = n_down_rem - n_d_core - n_d_mid

    dx_core = -1.0 - rng.gamma(1.6, 0.24, n_d_core)
    dy_core = 1.35 + rng.exponential(5.6, n_d_core)
    dx_core = np.clip(dx_core, -2.55, -1.02)
    dy_core = np.clip(dy_core, 1.35, 24.5)

    dx_mid = -1.0 - rng.gamma(2.2, 0.34, n_d_mid)
    dy_mid = 1.35 + rng.gamma(2.1, 6.2, n_d_mid)
    # Taper height slightly near edges to form the steep volcano plume
    dy_mid = dy_mid * np.exp(-0.28 * np.maximum(0.0, (-dx_mid - 1.55)))
    dx_mid = np.clip(dx_mid, -3.6, -1.02)
    dy_mid = np.clip(dy_mid, 1.35, 31.5)

    dx_tail = -1.8 - rng.exponential(1.45, n_d_tail)
    dy_tail = 1.35 + rng.exponential(1.5, n_d_tail)
    dx_tail = np.clip(dx_tail, -7.2, -1.15)
    dy_tail = np.clip(dy_tail, 1.35, 7.2)

    down_pts = np.vstack([
        down_anchors,
        np.column_stack([dx_core, dy_core]),
        np.column_stack([dx_mid, dy_mid]),
        np.column_stack([dx_tail, dy_tail]),
    ])

    # Key anchored points for up-regulated (right, red-orange) wing
    up_anchors = np.array([
        [5.48, 127.2],
        [3.42, 99.8],
        [6.14, 88.5],
        [3.16, 82.5],
        [2.54, 79.8],
        [3.56, 66.8],
        [2.24, 61.9],    # S-201
        [4.10, 57.5],
        [2.48, 53.2],
        [2.64, 52.8],
        [2.34, 42.6],
        [2.38, 36.8],    # S-184
        [4.54, 40.3],
        [4.38, 34.5],    # S-165
        [2.96, 33.8],    # S-172
        [2.80, 33.6],
        [3.80, 37.4],
        [3.28, 17.2],    # S-158
        [3.90, 17.1],    # S-149
        [4.75, 20.5],
        [2.72, 17.1],    # S-128
        [1.76, 22.8],    # S-136
        [1.46, 14.5],    # S-112
        [3.04, 19.6],
        [3.68, 22.1],
        [7.48, 7.6],     # S-105
        [7.78, 6.2],
        [7.98, 7.4],
        [8.40, 7.6],
        [10.98, 16.5],
        [6.55, 6.4],
        [7.15, 4.6],
        [6.85, 4.2],
        [5.12, 10.6],
        [4.95, 5.9],
        [4.35, 6.2],
        [2.05, 36.6],
    ])

    # Generate remaining up-regulated points so total == 554
    n_up_rem = 554 - len(up_anchors)
    n_u_core = 345
    n_u_mid = 122
    n_u_tail = n_up_rem - n_u_core - n_u_mid

    ux_core = 1.0 + rng.gamma(1.6, 0.30, n_u_core)
    uy_core = 1.35 + rng.exponential(6.4, n_u_core)
    ux_core = np.clip(ux_core, 1.02, 2.85)
    uy_core = np.clip(uy_core, 1.35, 26.0)

    ux_mid = 1.0 + rng.gamma(2.1, 0.42, n_u_mid)
    uy_mid = 1.35 + rng.gamma(2.2, 6.8, n_u_mid)
    uy_mid = uy_mid * np.exp(-0.26 * np.maximum(0.0, ux_mid - 1.75))
    ux_mid = np.clip(ux_mid, 1.02, 3.95)
    uy_mid = np.clip(uy_mid, 1.35, 34.5)

    ux_tail = 2.0 + rng.exponential(1.45, n_u_tail)
    uy_tail = 1.35 + rng.exponential(1.85, n_u_tail)
    ux_tail = np.clip(ux_tail, 1.25, 7.6)
    uy_tail = np.clip(uy_tail, 1.35, 10.5)

    up_pts = np.vstack([
        up_anchors,
        np.column_stack([ux_core, uy_core]),
        np.column_stack([ux_mid, uy_mid]),
        np.column_stack([ux_tail, uy_tail]),
    ])

    # Neutral (non-significant) gray central funnel + low floor
    n_n_left = 440
    nx_l = -rng.uniform(0.0, 1.0, n_n_left) ** 0.52
    ny_l = (np.abs(nx_l) ** 2.3) * 14.5 * rng.uniform(0.05, 0.98, n_n_left)
    ny_l = np.clip(ny_l, 0.02, 14.2)

    n_n_right = 440
    nx_r = rng.uniform(0.0, 1.0, n_n_right) ** 0.52
    ny_r = (np.abs(nx_r) ** 2.3) * 14.5 * rng.uniform(0.05, 0.98, n_n_right)
    ny_r = np.clip(ny_r, 0.02, 14.2)

    # Low floor points below significance line (y < 1.3)
    n_n_floor = 260
    nx_f = rng.normal(0.0, 2.25, n_n_floor)
    nx_f = np.clip(nx_f, -6.4, 7.9)
    ny_f = rng.uniform(0.02, 1.24, n_n_floor)

    neutral_pts = np.vstack([
        np.column_stack([nx_l, ny_l]),
        np.column_stack([nx_r, ny_r]),
        np.column_stack([nx_f, ny_f]),
    ])

    return neutral_pts, down_pts, up_pts


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c = _resolve_colors()
    neutral_pts, down_pts, up_pts = _generate_volcano_data(seed=42)

    # Match reference 815x727 (ar = 1.121)
    fig = plt.figure(figsize=(6.4, 5.71), facecolor="#FFFFFF")
    ax = fig.add_axes([0.165, 0.135, 0.785, 0.715])
    ax.set_facecolor("#FFFFFF")

    # 1. Inset rounded peach box in axes-fraction coords for uniform circular corners
    # Matches data coords: x in [-6.05, 9.95], y in [87.5, 154.0]
    box = mpatches.FancyBboxPatch(
        (0.0975, 0.625),
        0.80,
        0.475,
        boxstyle="round,pad=0.0,rounding_size=0.072",
        mutation_aspect=1.18,
        transform=ax.transAxes,
        facecolor=c["box_face"],
        edgecolor="none",
        clip_on=False,
        zorder=1,
    )
    ax.add_patch(box)

    # 2. Neutral gray points
    ax.scatter(
        neutral_pts[:, 0],
        neutral_pts[:, 1],
        s=13.5,
        c=c["neutral"],
        alpha=0.80,
        edgecolors="none",
        linewidths=0,
        zorder=2,
    )

    # 3. Horizontal dashed significance threshold line at y = 1.301 (-log10(0.05))
    ax.plot(
        [-8.0, 12.0],
        [1.301, 1.301],
        color="#111111",
        linewidth=1.1,
        linestyle=(0, (8.5, 5.5)),
        zorder=2.5,
    )

    # 4. Down-regulated and up-regulated scatter clouds
    if c["cmap"] is not None:
        # Continuous mapping by signed strength when NMA_FIG_CMAP is active
        d_norm = np.clip(0.36 - 0.24 * (down_pts[:, 1] / 65.0), 0.05, 0.42)
        u_norm = np.clip(0.62 + 0.34 * (up_pts[:, 1] / 85.0), 0.56, 0.97)
        down_colors = c["cmap"](d_norm)
        up_colors = c["cmap"](u_norm)
        ax.scatter(
            down_pts[:, 0],
            down_pts[:, 1],
            s=15.0,
            c=down_colors,
            alpha=0.86,
            edgecolors="none",
            linewidths=0,
            zorder=3,
        )
        ax.scatter(
            up_pts[:, 0],
            up_pts[:, 1],
            s=15.0,
            c=up_colors,
            alpha=0.86,
            edgecolors="none",
            linewidths=0,
            zorder=3,
        )
    else:
        ax.scatter(
            down_pts[:, 0],
            down_pts[:, 1],
            s=15.0,
            c=c["down_dot"],
            alpha=0.86,
            edgecolors="none",
            linewidths=0,
            zorder=3,
        )
        ax.scatter(
            up_pts[:, 0],
            up_pts[:, 1],
            s=15.0,
            c=c["up_dot"],
            alpha=0.86,
            edgecolors="none",
            linewidths=0,
            zorder=3,
        )

    # 5. Embedded experimental timeline inside rounded box
    y_tl = 138.8
    tick_half = 3.2
    x_t0, x_t1, x_t2 = -2.85, 1.75, 6.35

    for xt in (x_t0, x_t1, x_t2):
        ax.plot(
            [xt, xt],
            [y_tl - tick_half, y_tl + tick_half],
            color="#111111",
            linewidth=1.35,
            clip_on=False,
            zorder=4,
        )

    arrow = mpatches.FancyArrowPatch(
        (x_t0, y_tl),
        (x_t2, y_tl),
        arrowstyle="-|>,head_length=5.5,head_width=3.2",
        color="#111111",
        linewidth=1.35,
        mutation_scale=1.0,
        shrinkA=0,
        shrinkB=0.5,
        clip_on=False,
        zorder=4,
    )
    ax.add_patch(arrow)

    ax.text(
        x_t0,
        145.6,
        "激励 A + B",
        ha="center",
        va="bottom",
        fontsize=11.0,
        color="#111111",
        clip_on=False,
        zorder=5,
    )
    ax.text(
        x_t2,
        145.6,
        "采样",
        ha="center",
        va="bottom",
        fontsize=11.0,
        color="#111111",
        clip_on=False,
        zorder=5,
    )

    for xt, tlabel in ((x_t0, "0 h"), (x_t1, "48 h"), (x_t2, "96 h")):
        ax.text(
            xt,
            132.5,
            tlabel,
            ha="center",
            va="top",
            fontsize=11.0,
            color="#111111",
            clip_on=False,
            zorder=5,
        )

    # 6. Summary statistics blocks inside rounded box
    x_left_stat = -5.05
    ax.text(
        x_left_stat, 120.2, "显著下调",
        ha="left", va="center", fontsize=12.0, fontweight="medium",
        color=c["down_text"], clip_on=False, zorder=5,
    )
    ax.text(
        x_left_stat, 111.5, "434 项指标",
        ha="left", va="center", fontsize=10.8, color="#111111",
        clip_on=False, zorder=5,
    )
    ax.text(
        x_left_stat, 102.8, "倍比 > 2",
        ha="left", va="center", fontsize=10.8, color="#111111",
        clip_on=False, zorder=5,
    )
    ax.text(
        x_left_stat, 94.1, "FDR < 0.0001",
        ha="left", va="center", fontsize=10.8, color="#111111",
        clip_on=False, zorder=5,
    )

    x_right_stat = 3.95
    ax.text(
        x_right_stat, 120.2, "显著上调",
        ha="left", va="center", fontsize=12.0, fontweight="medium",
        color=c["up_text"], clip_on=False, zorder=5,
    )
    ax.text(
        x_right_stat, 111.5, "554 项指标",
        ha="left", va="center", fontsize=10.8, color="#111111",
        clip_on=False, zorder=5,
    )
    ax.text(
        x_right_stat, 102.8, "倍比 ≥ 2",
        ha="left", va="center", fontsize=10.8, color="#111111",
        clip_on=False, zorder=5,
    )
    ax.text(
        x_right_stat, 94.1, "FDR ≤ 0.0001",
        ha="left", va="center", fontsize=10.8, color="#111111",
        clip_on=False, zorder=5,
    )

    # 7. Leader-line callout labels (desensitized metric IDs, well separated)
    # Format: (label, (px, py), (tx, ty), ha, va)
    callouts = [
        # Left (down-regulated)
        ("M-104", (-3.48, 61.2), (-4.05, 65.5), "right", "center"),
        ("M-082", (-1.92, 40.3), (-1.90, 46.5), "center", "bottom"),
        ("M-067", (-2.44, 34.4), (-3.15, 38.8), "right", "center"),
        ("M-055", (-2.20, 30.8), (-3.65, 32.8), "right", "center"),
        ("M-041", (-1.90, 22.8), (-3.20, 26.8), "right", "center"),
        ("M-033", (-1.78, 18.2), (-3.85, 20.8), "right", "center"),
        ("M-028", (-1.66, 13.7), (-3.85, 14.8), "right", "center"),
        ("M-019", (-1.55, 7.6), (-3.85, 8.8), "right", "center"),
        # Right (up-regulated)
        ("S-201", (2.24, 61.9), (2.78, 72.0), "left", "center"),
        ("S-184", (2.38, 36.8), (3.30, 48.5), "left", "center"),
        ("S-172", (2.96, 33.8), (3.80, 42.8), "left", "center"),
        ("S-165", (4.38, 34.5), (5.40, 42.2), "left", "center"),
        ("S-158", (3.28, 17.2), (5.58, 34.2), "left", "center"),
        ("S-136", (1.76, 22.8), (0.85, 29.2), "right", "center"),
        ("S-128", (2.72, 17.1), (3.20, 27.6), "left", "center"),
        ("S-112", (1.46, 14.5), (0.55, 20.5), "right", "center"),
        ("S-149", (3.90, 17.1), (4.70, 24.5), "left", "center"),
        ("S-105", (7.48, 7.6), (8.25, 13.8), "left", "center"),
    ]

    for lbl, (px, py), (tx, ty), ha, va in callouts:
        # Subtle offset so line starts nicely clear of text bbox
        dx = tx - px
        dy = ty - py
        dist = float(np.hypot(dx, dy))
        if dist > 0:
            sx = px + 0.14 * (dx / dist)
            sy = py + 1.0 * (dy / dist)
            ex = tx - (0.08 if ha == "left" else (-0.08 if ha == "right" else 0.0))
            ey = ty - (0.85 if va == "bottom" else 0.0)
        else:
            sx, sy, ex, ey = px, py, tx, ty

        ax.plot(
            [sx, ex],
            [sy, ey],
            color=c["leader"],
            linewidth=1.05,
            solid_capstyle="round",
            zorder=4,
        )
        ax.text(
            tx,
            ty,
            lbl,
            ha=ha,
            va=va,
            fontsize=8.6,
            fontstyle="italic",
            color="#111111",
            zorder=5,
        )

    # 8. Axes limits, ticks, spines, labels
    ax.set_xlim(-8.0, 12.0)
    ax.set_ylim(0.0, 140.0)
    ax.set_xticks(np.arange(-8, 13, 2))
    ax.set_yticks(np.arange(0, 141, 20))
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=4.2,
        width=0.95,
        labelsize=10.8,
        color="#111111",
        labelcolor="#111111",
        pad=5,
    )

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")

    ax.set_xlabel(
        r"$\log_2$ [变化倍数（工况 / 基准）]",
        fontsize=12.0,
        color="#111111",
        labelpad=8,
    )
    ax.set_ylabel(
        r"$-\log_{10}$($P$ 值)",
        fontsize=12.0,
        color="#111111",
        labelpad=8,
    )

    # Panel letter (top-left)
    fig.text(
        0.048,
        0.935,
        "h",
        fontsize=16.5,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.20, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
