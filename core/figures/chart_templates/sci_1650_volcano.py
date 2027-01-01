import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch
from matplotlib.lines import Line2D
from matplotlib.legend_handler import HandlerBase
from scipy.stats import t as student_t

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


class _TagIconHandler(HandlerBase):
    """Legend icon rendering a rounded square containing a lowercase 'a'."""

    def __init__(self, facecolor, edgecolor, textcolor):
        super().__init__()
        self.facecolor = facecolor
        self.edgecolor = edgecolor
        self.textcolor = textcolor

    def create_artists(self, legend, orig_handle, xdescent, ydescent, width, height, fontsize, trans):
        side = height * 1.15
        cx = xdescent + width * 0.5
        cy = ydescent + height * 0.5
        box = FancyBboxPatch(
            (cx - side * 0.5, cy - side * 0.5),
            side,
            side,
            boxstyle="round,pad=0.02,rounding_size=0.14",
            linewidth=0.95,
            facecolor=self.facecolor,
            edgecolor=self.edgecolor,
            transform=trans,
        )
        txt = plt.Text(
            cx,
            cy - 0.1,
            "a",
            color=self.textcolor,
            fontsize=fontsize * 0.90,
            fontweight="semibold",
            ha="center",
            va="center",
            transform=trans,
        )
        return [box, txt]


def _resolve_colors():
    """Return colors matching the original reference unless recolor env vars are set."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        up_color = pal[0]
        down_color = pal[2] if len(pal) >= 4 else pal[1]
        ns_color = "#B7C2C9"
        excl_face = pal[min(3, len(pal) - 1)] if len(pal) >= 4 else pal[0]
        excl_text = "#FFFFFF"
        core_edge = down_color
        return up_color, down_color, ns_color, excl_face, excl_text, core_edge, True
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        up_color = cmap(0.85)
        down_color = cmap(0.15)
        ns_color = "#BCC3C8"
        excl_face = cmap(0.92)
        excl_text = "#FFFFFF"
        core_edge = down_color
        return up_color, down_color, ns_color, excl_face, excl_text, core_edge, True

    return "#FB1E1E", "#2121F6", "#C2BDC0", "#000000", "#FFFFFF", "#000000", False


def _simulate_volcano(seed=202609):
    """Simulate a realistic two-group differential volcano dataset matching the reference density."""
    rng = np.random.default_rng(seed)

    # 1. Central stem / non-significant background (tight pinch near (0, 0))
    n_stem = 1750
    df_stem = 5.0
    fc_stem = rng.normal(0.0, 0.48, size=n_stem)
    # Tight SE scaling so |fc| and -log10(p) form the characteristic narrow V-shape
    se_stem = np.exp(rng.normal(np.log(0.28), 0.24, size=n_stem))
    t_stem = fc_stem / se_stem
    p_stem = 2.0 * student_t.sf(np.abs(t_stem), df=df_stem)
    y_stem = -np.log10(np.clip(p_stem, 1e-8, 1.0))
    # Cap stem points near the significance region so grey points match reference distribution
    mask_stem = (y_stem < 3.4) & (np.abs(fc_stem) < 1.35)
    fc_stem = fc_stem[mask_stem]
    y_stem = y_stem[mask_stem]

    # Extra sparse low-significance points below y=1.3 extending out to x in [-3.5, 3.1]
    n_low_l = 42
    fc_low_l = -rng.uniform(1.02, 3.55, size=n_low_l) ** 1.0
    y_low_l = rng.uniform(0.35, 1.28, size=n_low_l)
    keep_l = rng.random(n_low_l) < np.exp(-(np.abs(fc_low_l) - 1.0) * 0.95)
    fc_low_l, y_low_l = fc_low_l[keep_l], y_low_l[keep_l]

    n_low_r = 35
    fc_low_r = rng.uniform(1.02, 3.15, size=n_low_r)
    y_low_r = rng.uniform(0.35, 1.28, size=n_low_r)
    keep_r = rng.random(n_low_r) < np.exp(-(np.abs(fc_low_r) - 1.0) * 1.05)
    fc_low_r, y_low_r = fc_low_r[keep_r], y_low_r[keep_r]

    # 2. Down-regulated cloud (x < -1, y >= 1.301): dense core in [-3.4, -1.0], tail to -8.2
    n_down_core = 980
    fc_dc = -1.0 - rng.gamma(shape=1.65, scale=0.82, size=n_down_core)
    se_dc = np.exp(rng.normal(np.log(0.42), 0.34, size=n_down_core))
    y_dc = 1.32 + 1.08 * np.abs(fc_dc) / (1.0 + 0.24 * np.abs(fc_dc)) + rng.normal(0.0, 0.92, size=n_down_core)
    # Soft upper ceiling ~ 6.45 matching Benjamini-Hochberg adjusted p-value saturation
    y_dc = np.where(y_dc > 5.8, 5.8 + 0.65 * np.tanh((y_dc - 5.8) / 0.85), y_dc)
    # Shape tighter upper envelope on the left edge so it matches the reference curve
    env_dc = 1.8 + 4.55 * (1.0 - np.exp(-0.62 * (np.abs(fc_dc) - 0.55)))
    y_dc = np.minimum(y_dc, env_dc + rng.uniform(-0.35, 0.30, size=n_down_core))
    keep_dc = (fc_dc < -1.0) & (fc_dc > -8.35) & (y_dc >= 1.305) & (y_dc <= 6.48)
    fc_dc, y_dc = fc_dc[keep_dc], y_dc[keep_dc]

    # Sparse outer-left tail points matching reference (-8.2..-4.5, y=3.0..6.2)
    fc_dt = np.array([
        -8.18, -7.82, -7.65, -7.25, -6.95, -6.78, -6.45, -6.30, -6.12, -5.98,
        -5.85, -5.65, -5.52, -5.42, -5.35, -5.18, -5.05, -4.92, -4.80, -4.62,
        -4.50, -4.38, -4.18, -4.05, -3.92, -3.80,
    ])
    y_dt = np.array([
        5.42, 5.78, 5.65, 5.90, 6.02, 3.01, 4.30, 5.20, 6.12, 4.78,
        3.95, 5.22, 6.05, 3.42, 5.82, 4.18, 5.55, 4.65, 5.10, 3.68,
        4.45, 5.80, 3.85, 4.92, 5.38, 3.12,
    ])

    # Extra dense vertical shoulder right beside x = -1.0 (down cloud)
    n_sh_l = 420
    fc_sh_l = -1.0 - rng.exponential(0.68, size=n_sh_l)
    y_sh_l = rng.uniform(1.31, 4.95, size=n_sh_l)
    y_sh_l = np.minimum(y_sh_l, 1.45 + 2.85 * np.abs(fc_sh_l) + rng.normal(0, 0.35, size=n_sh_l))
    keep_sh_l = (fc_sh_l <= -1.01) & (fc_sh_l >= -4.8) & (y_sh_l >= 1.305)
    fc_sh_l, y_sh_l = fc_sh_l[keep_sh_l], y_sh_l[keep_sh_l]

    # 3. Up-regulated cloud (x > 1, y >= 1.301): dense core + broader high-y lobe out to x=7.6
    n_up_core = 1420
    fc_uc = 1.0 + rng.gamma(shape=1.95, scale=0.98, size=n_up_core)
    y_uc = 1.40 + 1.35 * (fc_uc - 0.5) / (1.0 + 0.20 * fc_uc) + rng.normal(0.0, 1.05, size=n_up_core)
    # Soft upper ceiling ~ 6.6
    y_uc = np.where(y_uc > 5.75, 5.75 + 0.85 * np.tanh((y_uc - 5.75) / 1.05), y_uc)
    # Higher density upper-right lobe matching reference (x=2.5..5.8, y=4.5..6.4)
    keep_uc = (fc_uc > 1.0) & (fc_uc < 7.65) & (y_uc >= 1.305) & (y_uc <= 6.58)
    # Slightly thin out very low-y high-x corner
    prob_uc = np.where((fc_uc > 4.2) & (y_uc < 2.8), 0.14, 1.0)
    keep_uc = keep_uc & (rng.random(n_up_core) < prob_uc)
    fc_uc, y_uc = fc_uc[keep_uc], y_uc[keep_uc]

    # Dense sweeping diagonal band in the upper-right quadrant (matches Nat Mater ref)
    n_lobe = 480
    fc_lobe = rng.normal(3.65, 1.08, size=n_lobe)
    y_lobe = 3.25 + 0.44 * fc_lobe + rng.normal(0.0, 0.72, size=n_lobe)
    y_lobe = np.where(y_lobe > 5.9, 5.9 + 0.65 * np.tanh((y_lobe - 5.9) / 0.85), y_lobe)
    keep_lobe = (fc_lobe >= 1.25) & (fc_lobe <= 6.45) & (y_lobe >= 2.6) & (y_lobe <= 6.55)
    fc_lobe, y_lobe = fc_lobe[keep_lobe], y_lobe[keep_lobe]

    # Dense shoulder beside x = +1.0
    n_sh_r = 450
    fc_sh_r = 1.0 + rng.exponential(0.65, size=n_sh_r)
    y_sh_r = rng.uniform(1.31, 4.95, size=n_sh_r)
    keep_sh_r = (fc_sh_r >= 1.01) & (fc_sh_r <= 4.5) & (y_sh_r >= 1.305)
    fc_sh_r, y_sh_r = fc_sh_r[keep_sh_r], y_sh_r[keep_sh_r]

    # Upper-right and mid-right scattered points matching reference silhouette
    fc_ut = np.array([
        7.55, 7.12, 6.62, 6.52, 6.40, 6.08, 6.32, 7.05, 6.58, 6.18,
        5.82, 5.55, 5.20, 4.85, 6.30, 6.02, 5.65, 4.92, 4.75, 4.48,
        5.40, 5.15, 7.38, 7.12, 6.90, 6.45, 5.95, 5.75,
    ])
    y_ut = np.array([
        6.05, 6.45, 6.55, 6.12, 5.90, 5.62, 5.18, 4.85, 4.92, 5.08,
        5.32, 5.65, 5.95, 6.18, 2.25, 2.70, 3.15, 2.18, 2.95, 3.30,
        4.20, 4.68, 5.45, 5.88, 5.25, 4.48, 4.02, 3.55,
    ])

    # Extra non-significant narrow vertical ridge directly near x = [-1, 1], y in [1.3, 3.2]
    n_mid = 260
    fc_mid = rng.uniform(-0.98, 0.98, size=n_mid)
    y_mid = rng.uniform(1.30, 2.85, size=n_mid)
    # Keep triangular funnel profile
    keep_mid = y_mid < (0.85 + 2.25 * np.abs(fc_mid) + rng.normal(0.0, 0.25, size=n_mid))
    fc_mid, y_mid = fc_mid[keep_mid], y_mid[keep_mid]

    # Tight near-zero tip to ensure dense crisp pinch at (0, 0)
    n_tip = 650
    y_tip = rng.uniform(0.0, 0.95, size=n_tip)
    fc_tip = rng.normal(0.0, 0.04 + 0.34 * y_tip, size=n_tip)
    fc_tip = np.clip(fc_tip, -0.98, 0.98)

    # Combine
    x_all = np.concatenate([fc_stem, fc_low_l, fc_low_r, fc_mid, fc_tip, fc_dc, fc_dt, fc_sh_l, fc_uc, fc_lobe, fc_sh_r, fc_ut])
    y_all = np.concatenate([y_stem, y_low_l, y_low_r, y_mid, y_tip, y_dc, y_dt, y_sh_l, y_uc, y_lobe, y_sh_r, y_ut])

    # Classify strictly by threshold lines: |FC| >= 1.0 and -log10(Padj) >= 1.301
    x_thr = 1.0
    y_thr = -np.log10(0.05)  # ~1.301

    down_mask = (x_all <= -x_thr) & (y_all >= y_thr)
    up_mask = (x_all >= x_thr) & (y_all >= y_thr)
    ns_mask = ~(down_mask | up_mask)

    return (x_all, y_all, down_mask, up_mask, ns_mask, x_thr, y_thr)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    up_color, down_color, ns_color, excl_face, excl_text, core_edge, is_recolor = _resolve_colors()
    x_all, y_all, down_mask, up_mask, ns_mask, x_thr, y_thr = _simulate_volcano()

    # Exact aspect ratio matching 1236 x 863 (AR = 1.432) accounting for tight right legend
    fig, ax = plt.subplots(figsize=(8.95, 6.72), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.105, right=0.815, top=0.925, bottom=0.140)

    # Scatter clouds (grey behind, blue & red on top)
    ax.scatter(
        x_all[ns_mask],
        y_all[ns_mask],
        s=14.5,
        c=[ns_color],
        alpha=0.88,
        linewidths=0,
        zorder=2,
    )
    ax.scatter(
        x_all[down_mask],
        y_all[down_mask],
        s=15.5,
        c=[down_color],
        alpha=0.92,
        linewidths=0,
        zorder=3,
    )
    ax.scatter(
        x_all[up_mask],
        y_all[up_mask],
        s=15.5,
        c=[up_color],
        alpha=0.92,
        linewidths=0,
        zorder=3,
    )

    # Threshold dash-dot lines
    dash_pattern = (0, (5.5, 2.8, 1.1, 2.8))
    ax.axhline(y_thr, color="#111111", linestyle=dash_pattern, linewidth=1.25, zorder=4)
    ax.axvline(-x_thr, color="#111111", linestyle=dash_pattern, linewidth=1.25, zorder=4)
    ax.axvline(x_thr, color="#111111", linestyle=dash_pattern, linewidth=1.25, zorder=4)

    # Domain-desensitized core indicator markers (blue side, white rounded boxes)
    # Format: (label, data_x, data_y, text_x, text_y, ha)
    core_markers = [
        ("核心-01", -5.62, 6.10, -6.30, 6.60, "center"),
        ("标-02", -5.54, 6.01, -4.10, 6.18, "center"),
        ("标-03", -4.48, 5.28, -6.28, 5.66, "center"),
        ("标-04", -4.42, 5.04, -6.62, 5.02, "center"),
        ("特征-05", -3.76, 4.56, -7.02, 4.50, "center"),
        ("标-06", -3.14, 3.83, -6.38, 3.64, "center"),
        ("标-07", -2.72, 2.15, -4.55, 1.98, "center"),
        ("标-08", -2.98, 5.22, -3.55, 5.62, "center"),
        ("标-09", -2.85, 5.28, -1.68, 6.28, "center"),
        ("标-10", -2.56, 4.98, -1.42, 5.46, "center"),
        ("标-11", -2.44, 4.78, -3.78, 4.98, "center"),
        ("标-12", -2.26, 4.56, -1.32, 4.90, "center"),
        ("标-13", -2.14, 4.38, -3.82, 4.46, "center"),
        ("标-14", -2.28, 4.10, -3.75, 3.96, "center"),
        ("标-15", -1.95, 3.92, -1.16, 4.32, "center"),
        ("标-16", -1.52, 3.82, 0.24, 3.82, "center"),
        ("标-17", -1.72, 3.60, -3.65, 3.22, "center"),
        ("标-18", -1.55, 3.42, 0.20, 3.22, "center"),
        ("标-19", -1.76, 2.82, -3.62, 2.64, "center"),
        ("标-20", -1.06, 2.54, 0.16, 2.62, "center"),
    ]

    # Highlight circles for core markers
    cx_core = [m[1] for m in core_markers]
    cy_core = [m[2] for m in core_markers]
    ax.scatter(cx_core, cy_core, s=28, c=[down_color], edgecolors="#111111", linewidths=1.35, zorder=6)

    for label, dx, dy, tx, ty, ha in core_markers:
        ax.plot([dx, tx], [dy, ty], color="#1A1A1A", linewidth=0.72, zorder=5)
        ax.text(
            tx,
            ty,
            label,
            fontsize=6.5,
            fontweight="medium",
            color="#111111",
            ha=ha,
            va="center",
            bbox=dict(
                boxstyle="round,pad=0.22,rounding_size=0.10",
                facecolor="#FFFFFF",
                edgecolor=core_edge,
                linewidth=0.78,
            ),
            zorder=7,
        )

    # Domain-desensitized exclusion indicator markers (red side, black rounded boxes)
    excl_markers = [
        ("排除-01", 4.32, 6.00, 4.78, 6.32, "center"),
        ("排除-02", 4.24, 5.60, 2.82, 5.88, "center"),
        ("排除-03", 1.54, 3.88, 1.48, 4.26, "center"),
        ("排除-04", 7.02, 3.47, 7.02, 3.82, "center"),
        ("排除-05", 1.46, 2.13, 1.48, 2.48, "center"),
        ("排除-06", 2.68, 1.48, 2.68, 1.82, "center"),
    ]

    cx_excl = [m[1] for m in excl_markers]
    cy_excl = [m[2] for m in excl_markers]
    ax.scatter(cx_excl, cy_excl, s=30, c=[up_color], edgecolors="#111111", linewidths=1.5, zorder=6)

    for label, dx, dy, tx, ty, ha in excl_markers:
        ax.plot([dx, tx], [dy, ty], color="#1A1A1A", linewidth=0.72, zorder=5)
        ax.text(
            tx,
            ty,
            label,
            fontsize=6.5,
            fontweight="semibold",
            color=excl_text,
            ha=ha,
            va="center",
            bbox=dict(
                boxstyle="round,pad=0.22,rounding_size=0.10",
                facecolor=excl_face,
                edgecolor=excl_face,
                linewidth=0.75,
            ),
            zorder=7,
        )

    # Axes styling
    ax.set_xlim(-11.0, 11.0)
    ax.set_ylim(-0.35, 7.35)
    ax.set_xticks([-10, -5, 0, 5, 10])
    ax.set_yticks([0, 2, 4, 6])
    ax.tick_params(axis="both", which="major", labelsize=11, length=4.5, width=0.85, color="#111111", pad=5)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(0.85)

    ax.set_xlabel(r"$\log_2$[差异倍数 (复合组/基准组)]", fontsize=13.5, labelpad=8, color="#111111")
    ax.set_ylabel(r"$-\log_{10}(P_{\mathrm{adj}})$", fontsize=13.5, labelpad=8, color="#111111")

    # Panel label 'g' at top-left outside the frame
    fig.text(0.036, 0.935, "g", fontsize=22, fontweight="bold", ha="left", va="top", color="#000000")

    # Right-side custom legend matching reference structure
    h_excl = Line2D([0], [0], linestyle="none")
    h_core = Line2D([0], [0], linestyle="none")
    h_gap = Line2D([0], [0], linestyle="none", marker="", markersize=0)
    h_down = Line2D([0], [0], marker="o", linestyle="none", markersize=5.2, markerfacecolor=down_color, markeredgecolor="none")
    h_ns = Line2D([0], [0], marker="o", linestyle="none", markersize=5.2, markerfacecolor=ns_color, markeredgecolor="none")
    h_up = Line2D([0], [0], marker="o", linestyle="none", markersize=5.2, markerfacecolor=up_color, markeredgecolor="none")

    handles = [h_excl, h_core, h_gap, h_down, h_ns, h_up]
    labels = ["排除特征\n标记项", "核心特征标记项", "", "显著下调", "无显著差异", "显著上调"]

    handler_map = {
        h_excl: _TagIconHandler(facecolor=excl_face, edgecolor=excl_face, textcolor=excl_text),
        h_core: _TagIconHandler(facecolor="#FFFFFF", edgecolor=core_edge, textcolor="#111111"),
    }

    leg = ax.legend(
        handles,
        labels,
        handler_map=handler_map,
        loc="center left",
        bbox_to_anchor=(1.015, 0.50),
        frameon=False,
        fontsize=9.8,
        handletextpad=0.65,
        labelspacing=0.65,
        borderaxespad=0.0,
    )
    for txt in leg.get_texts():
        txt.set_color("#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
