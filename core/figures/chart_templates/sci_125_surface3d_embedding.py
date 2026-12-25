"""1:1 publication-grade replication of d00125 (Nature 3D PCA multi-cluster scatter plot).

Original reference: lib1_00775_p02.png (907x806, ar=1.125)
Desensitized theme: 三维主成分分析（PCA）多簇群高维散点聚类分布图（簇群 A–G）
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402


# Exact default palette sampled from original Nature figure (lib1_00775_p02.png)
_DEFAULT_COLORS = {
    "A": "#E8873E",  # 琥珀橙 — upper-back plume
    "B": "#8D1F28",  # 暗绯红 — lower-right dual-lobe cluster
    "C": "#AC7E36",  # 沙金褐 — isolated front-bottom-left cluster
    "D": "#24B5C8",  # 湖青蓝 — central-right ridge & ascending spray
    "E": "#BBC349",  # 橄榄黄 — central-lower sheet
    "F": "#4F81B8",  # 钢青蓝 — upper-left wingtip
    "G": "#9576B0",  # 暮光紫 — central-upper core
    "H": "#F2C84B",  # 浅金黄 — mid-left flare
    "I": "#4AA67A",  # 青苔绿 — inner transition band
    "J": "#9EA7AA",  # 浅岩灰 — background sparse scatter
}


def _resolve_colors() -> dict[str, str]:
    """Use original Nature colors by default; switch to NewMathAgent palette on env override."""
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if not pal:
            return dict(_DEFAULT_COLORS)
        keys = ["A", "D", "C", "B", "G", "F", "E", "H", "I", "J"]
        out: dict[str, str] = {}
        for i, k in enumerate(keys):
            out[k] = pal[i % len(pal)]
        base = np.array(to_rgb(pal[-1]))
        out["J"] = tuple(np.clip(0.55 * base + 0.45 * 0.72, 0.0, 1.0))  # type: ignore[assignment]
        return out
    return dict(_DEFAULT_COLORS)


def _generate_pca_clusters(seed: int = 20260417) -> dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """Synthesize high-fidelity 3D PCA manifold & isolated clusters matching original geometry.

    Axes convention (matches original exactly under azim=29, elev=26):
      X = PC1 in [-0.042, 0.002]   (front corner is 0, back-right corner is -0.04)
      Y = PC2 in [-0.0092, 0.0092] (left corner is -0.008, right corner is +0.008)
      Z = PC3 in [-0.036, 0.0075]  (bottom is -0.03, top is 0+)
    """
    rng = np.random.default_rng(seed)

    # 1. Cluster A (琥珀橙): slender, tall tilted plume near back-upper-right + sparse descending cascade
    n_a_core = 580
    t_a = rng.normal(0.0, 1.0, n_a_core)
    pc1_a = -0.0258 - 0.0018 * t_a + rng.normal(0, 0.00095, n_a_core)
    pc2_a = 0.0014 + 0.00020 * t_a + rng.normal(0, 0.00032, n_a_core)
    pc3_a = 0.0030 + 0.0023 * t_a + rng.normal(0, 0.00088, n_a_core)
    pc3_a = np.clip(pc3_a, -0.0028, 0.0072)

    n_a_tail = 78
    u_a = rng.beta(1.25, 2.2, n_a_tail)
    pc1_at = -0.0252 + rng.normal(0, 0.0017, n_a_tail)
    pc2_at = 0.0012 - 0.0008 * u_a + rng.normal(0, 0.00065, n_a_tail)
    pc3_at = -0.0015 - 0.0085 * u_a + rng.normal(0, 0.0011, n_a_tail)
    pc1_a = np.concatenate([pc1_a, pc1_at, [-0.013, -0.006, -0.021, -0.026]])
    pc2_a = np.concatenate([pc2_a, pc2_at, [-0.0005, -0.0022, 0.0022, 0.0001]])
    pc3_a = np.concatenate([pc3_a, pc3_at, [-0.0285, -0.0045, -0.0110, -0.0065]])

    # 2. Cluster B (暗绯红): crisp compact dual-lobe cluster cleanly separated below right manifold tip
    n_b1, n_b2 = 210, 310
    pc1_b1 = rng.normal(-0.0172, 0.0010, n_b1)
    pc2_b1 = rng.normal(0.0024, 0.00038, n_b1)
    pc3_b1 = rng.normal(-0.0238, 0.00065, n_b1)
    pc1_b2 = rng.normal(-0.0205, 0.0011, n_b2)
    pc2_b2 = rng.normal(0.0040, 0.00040, n_b2)
    pc3_b2 = rng.normal(-0.0216, 0.00068, n_b2)
    pc1_b = np.concatenate([pc1_b1, pc1_b2])
    pc2_b = np.concatenate([pc2_b1, pc2_b2])
    pc3_b = np.concatenate([pc3_b1, pc3_b2])

    # 3. Cluster C (沙金褐): tight isolated cluster tucked at bottom-front-left corner
    n_c = 340
    pc1_c = rng.normal(-0.0016, 0.00085, n_c)
    pc2_c = rng.normal(-0.0079, 0.00030, n_c)
    pc3_c = rng.normal(-0.0322, 0.00085, n_c)

    # Central curved manifold (sleek twisted wing/ribbon matching original silhouette)
    def manifold_pts(n: int, u_mu: float, u_sd: float, v_mu: float, v_sd: float,
                     z_off: float = 0.0, z_sd: float = 0.0008) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        u = np.clip(rng.normal(u_mu, u_sd, n), -1.16, 1.16)
        v = np.clip(rng.normal(v_mu, v_sd, n), -1.0, 1.0)
        # u sweeps from upper-left tip (-1) to lower-right front ridge (+1)
        pc2 = -0.0015 + 0.0053 * u + 0.00055 * v + rng.normal(0, 0.00024, n)
        pc1 = -0.0094 - 0.0044 * (1.0 - 0.55 * u**2) - 0.0030 * v - 0.0016 * u + rng.normal(0, 0.0010, n)
        pc3 = (
            -0.0102
            - 0.0031 * u
            + 0.0016 * u**2
            - 0.0016 * v
            + 0.0011 * (u * v)
            + z_off
            + rng.normal(0, z_sd, n)
        )
        return pc1, pc2, pc3

    # 4. Cluster D (湖青蓝): sleek front-right ridge + ascending spray toward cluster A
    p1_d1, p2_d1, p3_d1 = manifold_pts(500, u_mu=0.58, u_sd=0.35, v_mu=0.05, v_sd=0.36, z_off=0.0004, z_sd=0.00082)
    n_d_spray = 185
    s_d = rng.beta(1.15, 2.0, n_d_spray)
    p1_d2 = -0.0162 - 0.0068 * s_d + rng.normal(0, 0.0019, n_d_spray)
    p2_d2 = 0.0005 + 0.0007 * s_d + rng.normal(0, 0.00062, n_d_spray)
    p3_d2 = -0.0118 + 0.0094 * s_d + rng.normal(0, 0.0013, n_d_spray)
    pc1_d = np.concatenate([p1_d1, p1_d2])
    pc2_d = np.concatenate([p2_d1, p2_d2])
    pc3_d = np.concatenate([p3_d1, p3_d2])

    # 5. Cluster E (橄榄黄): broad lower-right underside of the ribbon
    pc1_e, pc2_e, pc3_e = manifold_pts(640, u_mu=0.40, u_sd=0.42, v_mu=0.42, v_sd=0.36, z_off=-0.0023, z_sd=0.00088)

    # 6. Cluster F (钢青蓝): slender upper-left wingtip curving down into central band
    p1_f1, p2_f1, p3_f1 = manifold_pts(290, u_mu=-0.76, u_sd=0.22, v_mu=-0.25, v_sd=0.26, z_off=0.0020, z_sd=0.00068)
    p1_f2, p2_f2, p3_f2 = manifold_pts(260, u_mu=-0.08, u_sd=0.42, v_mu=-0.12, v_sd=0.34, z_off=0.0003, z_sd=0.00085)
    pc1_f = np.concatenate([p1_f1, p1_f2])
    pc2_f = np.concatenate([p2_f1, p2_f2])
    pc3_f = np.concatenate([p3_f1, p3_f2])

    # 7. Cluster G (暮光紫): central-upper core + light upward mist
    p1_g1, p2_g1, p3_g1 = manifold_pts(380, u_mu=0.20, u_sd=0.32, v_mu=-0.06, v_sd=0.32, z_off=0.0005, z_sd=0.00088)
    n_g_sp = 90
    s_g = rng.beta(1.2, 2.3, n_g_sp)
    p1_g2 = -0.0155 + rng.normal(0, 0.0023, n_g_sp)
    p2_g2 = -0.0008 + rng.normal(0, 0.0008, n_g_sp)
    p3_g2 = -0.0102 + 0.0092 * s_g + rng.normal(0, 0.0012, n_g_sp)
    pc1_g = np.concatenate([p1_g1, p1_g2])
    pc2_g = np.concatenate([p2_g1, p2_g2])
    pc3_g = np.concatenate([p3_g1, p3_g2])

    # 8. Cluster H (浅金黄): delicate lower-left wing flare
    p1_h1, p2_h1, p3_h1 = manifold_pts(290, u_mu=-0.70, u_sd=0.22, v_mu=0.35, v_sd=0.26, z_off=-0.0018, z_sd=0.00080)
    p1_h2, p2_h2, p3_h2 = manifold_pts(150, u_mu=-0.42, u_sd=0.20, v_mu=0.58, v_sd=0.22, z_off=-0.0034, z_sd=0.00095)
    pc1_h = np.concatenate([p1_h1, p1_h2])
    pc2_h = np.concatenate([p2_h1, p2_h2])
    pc3_h = np.concatenate([p3_h1, p3_h2])

    # 9. Cluster I (青苔绿): mid-left & inner sheet transition
    pc1_i, pc2_i, pc3_i = manifold_pts(320, u_mu=-0.22, u_sd=0.36, v_mu=0.18, v_sd=0.32, z_off=-0.0008, z_sd=0.00082)

    # 10. Cluster J (浅岩灰): sparse background scatter + dangling downward outliers
    p1_j1, p2_j1, p3_j1 = manifold_pts(280, u_mu=-0.12, u_sd=0.56, v_mu=0.06, v_sd=0.48, z_off=-0.0004, z_sd=0.00125)
    n_j_out = 55
    p1_j2 = rng.uniform(-0.020, -0.006, n_j_out)
    p2_j2 = rng.uniform(-0.0045, 0.0020, n_j_out)
    p3_j2 = rng.uniform(-0.026, -0.013, n_j_out)
    pc1_j = np.concatenate([p1_j1, p1_j2])
    pc2_j = np.concatenate([p2_j1, p2_j2])
    pc3_j = np.concatenate([p3_j1, p3_j2])

    return {
        "J": (pc1_j, pc2_j, pc3_j),
        "E": (pc1_e, pc2_e, pc3_e),
        "H": (pc1_h, pc2_h, pc3_h),
        "I": (pc1_i, pc2_i, pc3_i),
        "F": (pc1_f, pc2_f, pc3_f),
        "G": (pc1_g, pc2_g, pc3_g),
        "D": (pc1_d, pc2_d, pc3_d),
        "B": (pc1_b, pc2_b, pc3_b),
        "C": (pc1_c, pc2_c, pc3_c),
        "A": (pc1_a, pc2_a, pc3_a),
    }


def _style_3d_axes(ax) -> None:
    """Replicate Nature's ultra-clean white-pane, crisp-light-grid 3D cube."""
    # Exact bounds matching original ticks (ascending X & Y so PC2 is -0.008->0.008 left->right!)
    ax.set_xlim(-0.042, 0.002)
    ax.set_ylim(-0.0092, 0.0092)
    ax.set_zlim(-0.036, 0.0075)
    ax.set_box_aspect((1.06, 1.04, 0.92))
    ax.set_proj_type("persp", focal_length=0.95)

    # Exact camera matched to original: PC1 0(front)->-0.04(back-right), PC2 -0.008(left)->0.008(right)
    ax.view_init(elev=25, azim=29)

    # Pure white panes with delicate light-gray outer cube edges
    for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
        pane.fill = True
        pane.set_facecolor((1.0, 1.0, 1.0, 1.0))
        pane.set_edgecolor("#DCE0E3")
        pane.set_linewidth(0.95)

    # Subtle crisp grid lines matching original Nature style
    grid_kw = {"color": "#CFD3D7", "linewidth": 0.85, "linestyle": "-"}
    ax.xaxis._axinfo["grid"].update(grid_kw)
    ax.yaxis._axinfo["grid"].update(grid_kw)
    ax.zaxis._axinfo["grid"].update(grid_kw)

    # Crisp thin dark primary axis lines & outward ticks
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.line.set_color("#22262A")
        axis.line.set_linewidth(0.95)
        axis._axinfo["tick"]["inward_factor"] = 0.0
        axis._axinfo["tick"]["outward_factor"] = 0.22
        axis._axinfo["tick"]["color"] = "#22262A"
        axis._axinfo["tick"]["linewidth"] = {True: 0.85, False: 0.5}

    ax.set_xticks([0, -0.01, -0.02, -0.03, -0.04])
    ax.set_xticklabels(["0", "−0.01", "−0.02", "−0.03", "−0.04"], fontsize=9.0, color="#1F2429")
    ax.set_yticks([-0.008, -0.004, 0, 0.004, 0.008])
    ax.set_yticklabels(["−0.008", "−0.004", "0", "0.004", "0.008"], fontsize=9.0, color="#1F2429")
    ax.set_zticks([-0.03, -0.02, -0.01, 0])
    ax.set_zticklabels(["−0.03", "−0.02", "−0.01", "0"], fontsize=9.0, color="#1F2429")

    ax.tick_params(axis="x", pad=1)
    ax.tick_params(axis="y", pad=1)
    ax.tick_params(axis="z", pad=3)

    ax.set_xlabel("PC1", fontsize=10.8, labelpad=6, color="#111827")
    ax.set_ylabel("PC2", fontsize=10.8, labelpad=6, color="#111827")
    ax.set_zlabel("PC3", fontsize=10.8, labelpad=6, color="#111827")


def main() -> None:
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["mathtext.fontset"] = "stix"

    colors = _resolve_colors()
    clusters = _generate_pca_clusters()

    # Exact aspect ratio ~1.125 (907x806) with crisp white margin padding
    fig = plt.figure(figsize=(7.6, 6.75), facecolor="#FFFFFF")
    ax = fig.add_axes([0.042, 0.015, 0.915, 0.895], projection="3d", facecolor="#FFFFFF")
    _style_3d_axes(ax)

    # Fine Nature-grade scatter dot sizes and translucent blending
    draw_specs = [
        ("J", 8.8, 0.56),
        ("E", 9.0, 0.60),
        ("H", 9.0, 0.64),
        ("I", 8.8, 0.58),
        ("F", 9.0, 0.64),
        ("G", 8.8, 0.56),
        ("D", 9.2, 0.64),
        ("B", 9.6, 0.74),
        ("C", 9.6, 0.78),
        ("A", 9.4, 0.66),
    ]

    for key, size, alpha in draw_specs:
        x, y, z = clusters[key]
        ax.scatter(
            x, y, z,
            s=size,
            c=[colors[key]],
            alpha=alpha,
            edgecolors="none",
            depthshade=False,
            rasterized=False,
        )

    # Anchor figure canvas corners cleanly so bbox_inches="tight" preserves exact 1.125 aspect ratio
    fig.patches.extend([])
    fig.text(0.015, 0.01, " ", fontsize=1)
    fig.text(0.985, 0.985, " ", fontsize=1)

    # Top-left bold panel label + compact Chinese title & single-row cluster legend
    fig.text(
        0.042, 0.946,
        "b",
        fontsize=16.5, fontweight="bold", color="#111827", va="center", ha="left",
    )
    fig.text(
        0.086, 0.948,
        "三维主成分分析（PCA）多簇群高维散点聚类分布",
        fontsize=11.0, fontweight="bold", color="#1F2937", va="center", ha="left",
    )

    legend_items = [
        ("A", "簇群 A"),
        ("B", "簇群 B"),
        ("C", "簇群 C"),
        ("D", "簇群 D"),
        ("E", "簇群 E"),
        ("F", "簇群 F"),
        ("G", "簇群 G"),
    ]
    handles = [
        plt.Line2D([0], [0], marker="o", linestyle="none", markersize=5.6,
                   markerfacecolor=colors[k], markeredgecolor="none", alpha=0.88, label=lbl)
        for k, lbl in legend_items
    ]
    fig.legend(
        handles=handles,
        loc="upper left",
        bbox_to_anchor=(0.080, 0.928),
        ncol=7,
        frameon=False,
        fontsize=8.2,
        handletextpad=0.22,
        columnspacing=0.95,
        borderpad=0.05,
    )

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00125.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
