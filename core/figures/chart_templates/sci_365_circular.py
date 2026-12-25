# -*- coding: utf-8 -*-
"""Template d00365: Nat Mach Intell | 分布对比与统计 | 晶系与空间群双层旭日环形图."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend_with_white(hex_color: str, alpha: float = 0.42) -> str:
    """Blend a color toward pure white for outer ring harmony."""
    rgb = np.array(mcolors.to_rgb(hex_color), dtype=float)
    mixed = rgb * (1.0 - alpha) + np.ones(3) * alpha
    return mcolors.to_hex(np.clip(mixed, 0.0, 1.0))


def _resolve_colors(n: int):
    """Return (inner_colors, outer_colors) respecting NMA theme recolor env vars."""
    ref_inner = [
        "#3366CC",  # 单斜晶系 Monoclinic
        "#DD3912",  # 正交晶系 Orthorhombic
        "#F39803",  # 立方晶系 Cubic
        "#3D9717",  # 三斜晶系 Triclinic
        "#990199",  # 四方晶系 Tetragonal
        "#3E99C6",  # 三方晶系 Trigonal
        "#DD4477",  # 六方晶系 Hexagonal
    ]
    ref_outer = [
        "#85A3E0",
        "#EB8871",
        "#F8C168",
        "#8BC174",
        "#C267C2",
        "#8BC2DD",
        "#EB8FAD",
    ]

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < n:
            pal = (pal * ((n // len(pal)) + 1))[:n]
        inner = [mcolors.to_hex(c) for c in pal[:n]]
        outer = [_blend_with_white(c, 0.40) for c in inner]
        return inner, outer
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        inner = [mcolors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, n)]
        outer = [_blend_with_white(c, 0.38) for c in inner]
        return inner, outer
    return ref_inner, ref_outer


def _radial_angle(mid_deg: float) -> float:
    """Keep radial text upright across all four quadrants (matches reference)."""
    m = mid_deg % 360.0
    if m <= 90.0:
        return m
    if m < 270.0:
        return m - 180.0
    return m - 360.0


def build_figure():
    # Exact hierarchy and percentages from reference (sum = 100.0%)
    # Order starts at 0 deg (3 o'clock) going counter-clockwise.
    data = [
        (
            "单斜晶系",
            23.4,
            [
                ("其他", 7.5, False),
                (r"$P2_1/c$", 6.9, False),
                ("C2/m", 3.6, False),
                ("C2/c", 3.4, False),
                ("Cm", 2.0, False),
            ],
        ),
        (
            "正交晶系",
            22.0,
            [
                ("其他", 13.3, False),
                ("Pnma", 4.5, False),
                ("Immm", 2.2, False),
                ("Amm2", 2.0, False),
            ],
        ),
        (
            "立方晶系",
            14.1,
            [
                ("Fm-3m", 6.4, True),
                ("其他", 5.5, False),
                ("Pm-3m", 2.2, False),
            ],
        ),
        (
            "三斜晶系",
            13.3,
            [
                ("P1", 7.2, False),
                ("P-1", 6.1, False),
            ],
        ),
        (
            "四方晶系",
            11.6,
            [
                ("其他", 6.7, False),
                ("P4/mmm", 2.6, False),
                ("I4/mmm", 2.3, False),
            ],
        ),
        (
            "三方晶系",
            8.3,
            [
                ("其他", 8.3, False),
            ],
        ),
        (
            "六方晶系",
            7.3,
            [
                ("其他", 4.8, False),
                (r"$P6_3/mmc$", 2.5, False),
            ],
        ),
    ]

    inner_colors, outer_colors = _resolve_colors(len(data))

    fig = plt.figure(figsize=(5.5, 5.5), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.045, 0.045, 0.91, 0.91], facecolor="#FFFFFF")
    ax.set_xlim(-1.02, 1.02)
    ax.set_ylim(-1.02, 1.02)
    ax.set_aspect("equal")
    ax.axis("off")

    r_inner = 0.502
    r_outer = 1.000
    lw_sep = 1.85

    theta_in = 0.0
    for idx, (sys_name, sys_pct, children) in enumerate(data):
        span_in = sys_pct * 3.6
        t0, t1 = theta_in, theta_in + span_in
        mid_in = 0.5 * (t0 + t1)

        # Draw inner wedge
        w_in = Wedge(
            (0.0, 0.0),
            r_inner,
            t0,
            t1,
            facecolor=inner_colors[idx],
            edgecolor="#FFFFFF",
            linewidth=lw_sep,
            zorder=2,
        )
        ax.add_patch(w_in)

        # Place inner label radially
        rot_in = _radial_angle(mid_in)
        rad_in = np.deg2rad(mid_in)
        if sys_pct >= 20.0:
            r_lbl_in = 0.305
            fs_in = 9.5
        elif sys_pct >= 11.0:
            r_lbl_in = 0.320
            fs_in = 8.9
        else:
            r_lbl_in = 0.345
            fs_in = 7.9

        tx = r_lbl_in * np.cos(rad_in)
        ty = r_lbl_in * np.sin(rad_in)
        ax.text(
            tx,
            ty,
            f"{sys_name}\n{sys_pct:.1f}%",
            ha="center",
            va="center",
            rotation=rot_in,
            rotation_mode="anchor",
            fontsize=fs_in,
            color="#0A0A0A",
            linespacing=1.18,
            zorder=5,
        )

        # Draw outer wedges
        theta_out = t0
        for child_name, child_pct, is_italic in children:
            span_out = child_pct * 3.6
            c0, c1 = theta_out, theta_out + span_out
            mid_out = 0.5 * (c0 + c1)

            w_out = Wedge(
                (0.0, 0.0),
                r_outer,
                c0,
                c1,
                width=(r_outer - r_inner),
                facecolor=outer_colors[idx],
                edgecolor="#FFFFFF",
                linewidth=lw_sep,
                zorder=2,
            )
            ax.add_patch(w_out)

            # Adaptive radius and font size for narrow outer sectors
            rot_out = _radial_angle(mid_out)
            rad_out = np.deg2rad(mid_out)
            ls_out = 1.15
            if child_name == "Immm":
                r_lbl_out = 0.885
                fs_out = 6.2
                ls_out = 1.05
            elif child_name == "Amm2":
                r_lbl_out = 0.725
                fs_out = 6.0
                ls_out = 1.05
            elif child_name == "P4/mmm":
                r_lbl_out = 0.710
                fs_out = 6.2
                ls_out = 1.05
            elif child_name == "I4/mmm":
                r_lbl_out = 0.885
                fs_out = 6.0
                ls_out = 1.05
            elif child_pct >= 6.0:
                r_lbl_out = 0.765
                fs_out = 9.4
            elif child_pct >= 4.0:
                r_lbl_out = 0.785
                fs_out = 8.9
            elif child_pct >= 3.0:
                r_lbl_out = 0.805
                fs_out = 8.3
            elif child_pct >= 2.4:
                r_lbl_out = 0.825
                fs_out = 7.4
            else:
                r_lbl_out = 0.835
                fs_out = 6.7

            ox = r_lbl_out * np.cos(rad_out)
            oy = r_lbl_out * np.sin(rad_out)
            label_str = f"{child_name}\n{child_pct:.1f}%"
            ax.text(
                ox,
                oy,
                label_str,
                ha="center",
                va="center",
                rotation=rot_out,
                rotation_mode="anchor",
                fontsize=fs_out,
                fontstyle="italic" if is_italic else "normal",
                color="#0A0A0A",
                linespacing=ls_out,
                zorder=5,
            )

            theta_out = c1

        theta_in = t1

    # Subfigure label 'c' matching Nature Machine Intelligence style
    ax.text(
        -0.865,
        0.925,
        "c",
        fontsize=16.5,
        fontweight="bold",
        color="#000000",
        ha="center",
        va="center",
        zorder=10,
    )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.30, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
