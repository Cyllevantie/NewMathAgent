# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_background_gradient(width: int = 512) -> np.ndarray:
    """Build horizontal diverging background RGBA array (left->center->right)."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    x = np.linspace(-8.3, 7.6, width)
    zero_pos = (0.0 - x[0]) / (x[-1] - x[0])
    t = np.linspace(0.0, 1.0, width)

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        # Keep vivid saturation across both sides so recolor diff is strong
        rgb = cmap(t)[:, :3]
        # Blend gently near center x=0 to preserve volcano valley silhouette
        center_blend = np.exp(-((t - zero_pos) / 0.055) ** 2)[:, None] * 0.55
        rgb = rgb * (1.0 - center_blend) + np.ones_like(rgb) * center_blend
        return rgb[None, :, :]

    if pal_env or custom_env:
        pal = get_palette("auto")
        left_rgb = np.array(mcolors.to_rgb(pal[0]))
        right_rgb = np.array(mcolors.to_rgb(pal[1] if len(pal) > 1 else pal[0]))
        left_cmap = mcolors.LinearSegmentedColormap.from_list(
            "left_recolor", [left_rgb, left_rgb * 0.35 + 0.65, (1.0, 1.0, 1.0)]
        )
        right_cmap = mcolors.LinearSegmentedColormap.from_list(
            "right_recolor", [(1.0, 1.0, 1.0), right_rgb * 0.35 + 0.65, right_rgb]
        )
    else:
        # Exact reference palette swatches
        left_cmap = mcolors.LinearSegmentedColormap.from_list(
            "ref_left",
            ["#FDE86E", "#FEEE91", "#FBF5C8", "#FCFBE9", "#FFFFFF"],
        )
        right_cmap = mcolors.LinearSegmentedColormap.from_list(
            "ref_right",
            ["#FFFFFF", "#EFF2DC", "#C2D6C2", "#83BF89", "#64A66A"],
        )

    rgb = np.ones((width, 3), dtype=float)
    left_mask = x <= 0.0
    right_mask = x > 0.0

    # Nonlinear easing mirrors the soft bright center & saturated wings
    u_left = (x[left_mask] - x[0]) / (0.0 - x[0])
    rgb[left_mask] = left_cmap(np.clip(u_left ** 1.08, 0.0, 1.0))[:, :3]

    u_right = x[right_mask] / x[-1]
    rgb[right_mask] = right_cmap(np.clip(u_right ** 0.92, 0.0, 1.0))[:, :3]

    return rgb[None, :, :]


def _sample_volcano_points(rng: np.random.Generator, target_pts: list[tuple[float, float]]) -> tuple[np.ndarray, np.ndarray]:
    """Generate realistic volcano distribution matching reference density & silhouette."""
    xs_list = []
    ys_list = []

    def add_wing(sign: float, n_core: int, n_mid: int, n_high: int, n_tail: int, n_cap: int, x_scale: float) -> None:
        # 1. Dense base core near x ~ 0.1..2.0, y ~ 0..45
        y_c = rng.exponential(scale=16.0, size=n_core)
        y_c = np.clip(y_c, 0.3, 140.0)
        x_mag_c = 0.09 + rng.gamma(shape=1.65, scale=0.42 * x_scale, size=n_core) / (1.0 + y_c / 55.0)
        xs_list.append(sign * x_mag_c)
        ys_list.append(y_c)

        # 2. Mid-range broad scatter curving out along volcano flanks
        y_m = rng.gamma(shape=2.1, scale=22.0, size=n_mid)
        y_m = np.clip(y_m, 1.5, 220.0)
        x_mag_m = 0.18 + rng.exponential(scale=0.95 * x_scale, size=n_mid) * np.exp(-y_m / 185.0) + 0.12 * rng.random(n_mid)
        xs_list.append(sign * x_mag_m)
        ys_list.append(y_m)

        # 3. Tall narrow plume reaching y ~ 120..295
        y_h = rng.uniform(55.0, 297.0, size=n_high)
        spread = 0.45 + 1.35 * (1.0 - y_h / 320.0)
        x_mag_h = 0.38 + np.abs(rng.normal(0.0, spread * 0.58 * x_scale, size=n_high))
        xs_list.append(sign * np.clip(x_mag_h, 0.25, 3.6))
        ys_list.append(y_h)

        # 4. Sparse far-wing outliers (reaching |x| ~ 7.5 at low y)
        y_t = rng.exponential(scale=24.0, size=n_tail)
        y_t = np.clip(y_t, 1.0, 110.0)
        x_mag_t = rng.uniform(2.6, 7.5, size=n_tail) * (1.0 - 0.35 * (y_t / 130.0))
        xs_list.append(sign * x_mag_t)
        ys_list.append(y_t)

        # 5. Horizontal ceiling cap at y = 300
        if sign < 0:
            x_cap = rng.uniform(-2.15, -0.95, size=n_cap)
        else:
            x_cap = rng.uniform(1.18, 3.15, size=n_cap)
        xs_list.append(x_cap)
        ys_list.append(np.full(n_cap, 300.0))

    # Slightly asymmetric wings matching the original figure
    add_wing(-1.0, n_core=1550, n_mid=520, n_high=145, n_tail=36, n_cap=22, x_scale=1.08)
    add_wing(1.0, n_core=1500, n_mid=500, n_high=165, n_tail=34, n_cap=24, x_scale=0.98)

    # Extra low-significance dense rim at y in [0, 16] for velvety base
    for sign in (-1.0, 1.0):
        y_low = rng.uniform(0.2, 16.0, size=440)
        x_low = 0.09 + rng.gamma(shape=1.35, scale=0.66 if sign < 0 else 0.54, size=440)
        xs_list.append(sign * np.clip(x_low, 0.09, 4.4))
        ys_list.append(y_low)

    # Extra mid-height dots matching reference clusters around x in [-3.5, -1.5], y in [40, 160]
    y_cl = rng.uniform(35.0, 165.0, size=110)
    x_cl = rng.normal(-1.85, 0.85, size=110)
    xs_list.append(np.clip(x_cl, -4.1, -0.22))
    ys_list.append(y_cl)

    y_cr = rng.uniform(35.0, 155.0, size=110)
    x_cr = rng.normal(1.25, 0.72, size=110)
    xs_list.append(np.clip(x_cr, 0.22, 3.6))
    ys_list.append(y_cr)

    # Ensure every annotation target lands directly on a real plotted point
    tx = np.array([p[0] for p in target_pts], dtype=float)
    ty = np.array([p[1] for p in target_pts], dtype=float)
    xs_list.append(tx)
    ys_list.append(ty)

    xs = np.concatenate(xs_list)
    ys = np.concatenate(ys_list)

    # Remove any accidental points inside the crisp central valley
    keep = (np.abs(xs) >= 0.085) & (xs >= -8.1) & (xs <= 7.55) & (ys >= 0.2) & (ys <= 300.0)
    return xs[keep], ys[keep]


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20260720)

    # Domain-desensitized Chinese labels mirroring exact reference layout
    # Tuple: (label_text, target_xy, text_xy, ha)
    left_annotations = [
        ("特征A1", (-1.10, 252.0), (-3.15, 286.0), "right"),
        ("通道B2", (-0.88, 160.0), (-3.05, 259.0), "right"),
        ("节点C3", (-1.75, 118.0), (-3.30, 232.0), "right"),
        ("因子D1", (-0.95, 86.0), (-3.75, 205.0), "right"),
        ("指标E4", (-2.50, 92.0), (-5.20, 178.0), "right"),
        ("模块F2", (-2.95, 68.0), (-5.35, 150.0), "right"),
        ("特征G5", (-3.85, 37.0), (-4.70, 108.0), "right"),
        ("链路H3", (-2.60, 36.0), (-4.80, 74.0), "right"),
        ("序列J6", (-2.95, 35.0), (-4.95, 42.0), "right"),
        ("信号K2", (-1.80, 17.0), (-4.90, 14.0), "right"),
    ]

    right_annotations = [
        ("特征P2", (2.22, 272.0), (3.45, 285.0), "left"),
        ("节点Q5", (2.30, 221.0), (4.45, 258.0), "left"),
        ("节点Q1", (1.28, 152.0), (4.35, 231.0), "left"),
        ("指标R4", (1.22, 139.0), (4.25, 204.0), "left"),
        ("因子S9", (0.72, 131.0), (4.35, 177.0), "left"),
        ("模块T2", (1.82, 124.0), (5.05, 150.0), "left"),
        ("序列U1", (2.10, 74.0), (4.45, 122.0), "left"),
        ("链路V1", (0.82, 71.0), (3.30, 96.0), "left"),
        ("链路V2", (2.15, 55.0), (5.25, 83.0), "left"),
        ("信号W7", (3.00, 44.0), (4.55, 58.0), "left"),
        ("通道X1", (1.42, 38.0), (5.35, 38.0), "left"),
        ("组件Y1", (1.45, 28.0), (2.85, 29.0), "left"),
        ("组件Y2", (1.25, 25.0), (5.25, 11.0), "left"),
        ("变量Z4", (1.32, 18.0), (2.40, 10.0), "left"),
    ]

    all_annotations = left_annotations + right_annotations
    target_pts = [item[1] for item in all_annotations]
    xs, ys = _sample_volcano_points(rng, target_pts)

    # Exact figure size matching reference 596x541 (AR = 1.102)
    fig = plt.figure(figsize=(5.96, 5.41), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.214, 0.204, 0.716, 0.592], facecolor="#FFFFFF")

    # Background gradient layer spanning y=[0, 300] so narrow white band shows above bottom spine
    grad_rgb = _build_background_gradient(width=640)
    ax.imshow(
        grad_rgb,
        extent=[-8.3, 7.6, 0.0, 306.0],
        aspect="auto",
        interpolation="bilinear",
        zorder=0,
    )

    # Volcano scatter cloud
    dot_color = "#070707"
    ax.scatter(
        xs,
        ys,
        s=2.6,
        c=dot_color,
        edgecolors="none",
        linewidths=0.0,
        alpha=0.89,
        rasterized=True,
        zorder=2,
    )

    # Separate leader lines (ax.plot) and labels (ax.text) so text bboxes exclude arrow spans
    for text, target_xy, text_xy, ha in all_annotations:
        ax.plot(
            [target_xy[0], text_xy[0]],
            [target_xy[1], text_xy[1]],
            color="#070707",
            linewidth=0.92,
            solid_capstyle="round",
            zorder=4,
        )
        ax.text(
            text_xy[0],
            text_xy[1],
            text,
            ha=ha,
            va="center",
            fontsize=8.3,
            color="#2F322C",
            zorder=5,
            bbox=dict(
                boxstyle="round,pad=0.14",
                facecolor="#FFFFFF",
                edgecolor="none",
                alpha=0.92,
            ),
        )

    # Axes limits, ticks, spines
    ax.set_xlim(-8.3, 7.6)
    ax.set_ylim(-4.0, 306.0)
    ax.set_xticks([-8, -4, 0, 4])
    ax.set_yticks([0, 100, 200, 300])
    ax.set_xticklabels(["−8", "−4", "0", "4"], fontsize=11.0, color="#070707")
    ax.set_yticklabels(["0", "100", "200", "300"], fontsize=11.0, color="#070707")

    ax.tick_params(axis="both", which="major", direction="out", length=5.2, width=1.0, color="#070707", pad=5.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["bottom"].set_linewidth(1.0)
    ax.spines["left"].set_color("#070707")
    ax.spines["bottom"].set_color("#070707")

    # Subtle bottom-center divider gap at x=0 for faithful valley styling
    ax.plot([0.0, 0.0], [0.0, 2.5], color="#FFFFFF", linewidth=1.2, zorder=3)

    # Chinese-localized axis titles (strictly $...$ math mode)
    ax.set_xlabel(r"$\log_{2}$ 倍数变化", fontsize=12.0, color="#070707", labelpad=8.5)
    ax.set_ylabel(r"显著性 ($-\log_{10}\, P_{\mathrm{adj}}$)", fontsize=12.0, color="#070707", labelpad=8.5)

    # Panel label matching top-left bold sans-serif 'j'
    fig.text(0.068, 0.870, "j", fontsize=18.5, fontweight="bold", color="#070707", ha="left", va="bottom")

    # Invisible corner anchors to lock exact 596:541 canvas aspect under bbox_inches="tight"
    fig.lines.append(
        plt.Line2D(
            [0.002, 0.998],
            [0.002, 0.998],
            color="#FFFFFF",
            linewidth=0.2,
            alpha=0.05,
            transform=fig.transFigure,
        )
    )
    fig.lines.append(
        plt.Line2D(
            [0.002, 0.998],
            [0.998, 0.002],
            color="#FFFFFF",
            linewidth=0.2,
            alpha=0.05,
            transform=fig.transFigure,
        )
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
