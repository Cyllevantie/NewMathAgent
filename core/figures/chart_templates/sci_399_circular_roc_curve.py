import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    """Return exact reference colors by default; override when theme env vars are set."""
    defaults = {
        "bar_pos": "#C18081",
        "bar_neg": "#685969",
        "polar_hi": "#EDC0A1",
        "polar_lo": "#615062",
        "ridge_top": "#EEB75F",
        "ridge_bot": "#ED7A5D",
    }
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 4:
            return {
                "bar_pos": pal[0],
                "bar_neg": pal[1],
                "polar_hi": pal[2],
                "polar_lo": pal[1],
                "ridge_top": pal[3 % len(pal)],
                "ridge_bot": pal[0],
            }
    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        return {
            "bar_pos": cm(0.75),
            "bar_neg": cm(0.20),
            "polar_hi": cm(0.85),
            "polar_lo": cm(0.25),
            "ridge_top": cm(0.68),
            "ridge_bot": cm(0.35),
        }
    return defaults


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = resolve_colors()

    # Reference dimensions: 1743 x 1786 (aspect ratio = 0.9759)
    fig = plt.figure(figsize=(8.0, 8.20), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panel a: Horizontal enrichment bar chart (top-left)
    # ------------------------------------------------------------------
    ax_a = fig.add_axes([0.335, 0.578, 0.212, 0.398])
    ax_a.set_facecolor("#FFFFFF")

    labels_a = [
        "序列末端封装处理",
        "终端节点触发级联",
        "多路 M 类信号传导",
        "M4 与 M13 协同通路",
        "链式节点 Z 端修正",
        "反馈抑制 P1 通路",
        "增益接口信号传导",
        "通道 M35 信号调控",
        "通道 M2 信号调控",
        "M20 族系协同传导",
        "通道 M6 信号调控",
        "适配节点 H-C 传导",
        "全局稳态失衡工况",
        "级联特征关联异常态",
        "枢纽节点介导非经典通路",
        "主控因子与接口结合",
        "M3/M5 与 G 类通路",
        "定向接口耦合响应",
        "M2 族系协同传导",
        "通道 M10 信号调控",
    ]
    # Exact proportions measured from reference (bar 0 bottom neg, bars 1..19 top pos)
    scores_a = np.array([
        -3.05,
        2.16, 2.16, 2.17, 2.17,
        2.18, 2.18, 2.19, 2.20,
        2.20, 2.21, 2.22, 2.22,
        2.23, 2.24, 2.25, 2.26,
        2.27, 2.28, 2.29,
    ])
    y_pos = np.arange(len(labels_a))
    bar_colors_a = [colors["bar_neg"] if v < 0 else colors["bar_pos"] for v in scores_a]

    ax_a.grid(axis="x", color="#ECECEC", linewidth=0.7, zorder=0)
    ax_a.grid(axis="y", color="#ECECEC", linewidth=0.5, zorder=0)
    ax_a.axvline(0, color="#999999", linewidth=0.6, zorder=1)
    ax_a.barh(y_pos, scores_a, height=0.84, color=bar_colors_a, edgecolor="none", zorder=2)

    ax_a.set_yticks(y_pos)
    ax_a.set_yticklabels(labels_a, fontsize=8.4, color="#222222")
    ax_a.set_xlim(-3.35, 2.58)
    ax_a.set_ylim(-0.65, len(labels_a) - 0.35)
    ax_a.set_xticks([-3, -2, -1, 0, 1, 2])
    ax_a.tick_params(axis="x", labelsize=8.0, colors="#222222", length=3.2, width=0.65)
    ax_a.tick_params(axis="y", length=3.2, width=0.65, colors="#222222", pad=4)
    ax_a.set_xlabel("归一化富集得分", fontsize=9.2, color="#222222", labelpad=5)

    for spine in ax_a.spines.values():
        spine.set_color("#444444")
        spine.set_linewidth(0.7)

    # ------------------------------------------------------------------
    # Panel c: Stacked ridgeline density plot (top-right)
    # ------------------------------------------------------------------
    ax_c = fig.add_axes([0.665, 0.594, 0.318, 0.390])
    ax_c.set_facecolor("#FFFFFF")

    rng = np.random.default_rng(42)
    # Permuted (top ridge at y=1.0): centered ~0.75, spread ~0.042
    perm_samples = np.concatenate([
        rng.normal(0.748, 0.036, 1800),
        rng.normal(0.785, 0.025, 320),
        rng.normal(0.700, 0.026, 260),
    ])
    # Original (bottom ridge at y=0.0): tall narrow peak at ~0.976 + tiny bump at ~0.948
    orig_samples = np.concatenate([
        rng.normal(0.976, 0.0095, 2400),
        rng.normal(0.949, 0.0038, 65),
    ])

    xs = np.linspace(0.57, 1.005, 600)

    kde_perm = gaussian_kde(perm_samples, bw_method=0.18)
    y_perm = kde_perm(xs)
    y_perm = y_perm / y_perm.max() * 0.51
    y_perm[xs < 0.61] = 0.0
    y_perm[xs > 0.88] = 0.0

    kde_orig = gaussian_kde(orig_samples, bw_method=0.19)
    y_orig = kde_orig(xs)
    y_orig = y_orig / y_orig.max() * 1.80
    y_orig[xs < 0.93] = 0.0
    y_orig[xs > 1.002] = 0.0

    ax_c.grid(axis="x", color="#ECECEC", linewidth=0.7, zorder=0)
    ax_c.grid(axis="y", color="#ECECEC", linewidth=0.7, zorder=0)

    # Permuted ridge (upper, drawn behind Original peak if they overlapped)
    ax_c.fill_between(xs, 1.0, 1.0 + y_perm, color=colors["ridge_top"], alpha=0.95, zorder=2)
    ax_c.plot(xs, 1.0 + y_perm, color="#1A1A1A", linewidth=1.6, zorder=3)

    # Original ridge (lower, tall narrow peak extending up to top border)
    ax_c.fill_between(xs, 0.0, y_orig, color=colors["ridge_bot"], alpha=0.95, zorder=4)
    ax_c.plot(xs, y_orig, color="#1A1A1A", linewidth=1.6, zorder=5)

    ax_c.set_xlim(0.55, 1.022)
    ax_c.set_ylim(-0.70, 1.80)
    ax_c.set_xticks([0.6, 0.7, 0.8, 0.9, 1.0])
    ax_c.set_yticks([0.0, 1.0])
    ax_c.set_yticklabels(["原始网络", "置换随机"], fontsize=8.4, color="#222222")
    ax_c.set_xlabel("训练集 ROC-AUC", fontsize=9.2, color="#222222", labelpad=5)
    ax_c.set_ylabel("网络拓扑结构", fontsize=9.2, color="#222222", labelpad=6)
    ax_c.tick_params(axis="both", labelsize=8.0, colors="#222222", length=3.2, width=0.65)

    for spine in ax_c.spines.values():
        spine.set_color("#444444")
        spine.set_linewidth(0.7)

    # ------------------------------------------------------------------
    # Panel b: Circular / radial barplot (bottom-left)
    # ------------------------------------------------------------------
    # Physical square axes so circle stays perfectly round (fig is 8.0 x 8.2)
    polar_side_in = 3.45
    pw = polar_side_in / 8.0
    ph = polar_side_in / 8.20
    ax_b = fig.add_axes([0.300 - pw / 2, 0.256 - ph / 2, pw, ph], projection="polar")
    ax_b.set_facecolor("#FFFFFF")
    ax_b.set_theta_zero_location("N")
    ax_b.set_theta_direction(-1)

    # 28 wedges + 1 gap slot at ~12 o'clock (29 equal slots total)
    # Ordered clockwise starting right after the gap (slot 1 = 调控网络)
    polar_items = [
        ("调控网络", 0.0312, True),
        ("自反馈态", 0.0218, True),
        ("调节单元群", 0.0176, True),
        ("功能型节点", 0.0150, True),
        ("批量序列谱", 0.0135, True),
        ("主响应簇", 0.0124, False),
        ("失调型\n节点", 0.0122, False),
        ("效应单元 C8", 0.0122, False),
        ("辅助单元 C4", 0.0122, False),
        ("参数扰动", 0.0122, False),
        ("类主动清除单元", 0.0122, False),
        ("抑制型主簇", 0.0122, False),
        ("副本数偏移特征", 0.0122, False),
        ("逆向抑制\n主簇", 0.0122, False),
        ("扩增态\n单元", 0.0122, False),
        ("定向干预", 0.0122, False),
        ("成熟型节点", 0.0122, False),
        ("枢纽节点", 0.0122, False),
        ("特征标签组", 0.0122, False),
        ("主控单元", 0.0122, False),
        ("初始态单元", 0.0122, False),
        ("基态/稳态簇", 0.0122, False),
        ("负向节点 M", 0.0122, False),
        ("记忆态 C4", 0.0122, False),
        ("前驱型节点", 0.0122, False),
        ("效应态 C8", 0.0122, False),
        ("终端耗竭态", 0.0122, False),
        ("离散特征点", 0.0122, False),
    ]
    n_slots = len(polar_items) + 1  # 29 slots including the empty radial-tick gap
    slot_w = 2.0 * np.pi / n_slots
    gap_offset = 0.11  # align last bar right edge near 12:00 and gap cleanly at ~6 deg

    thetas = gap_offset + (np.arange(len(polar_items)) + 1.0) * slot_w
    vals = np.array([v for _, v, _ in polar_items])
    bar_cols_b = [colors["polar_hi"] if hi else colors["polar_lo"] for _, _, hi in polar_items]

    r_hole = 0.0102
    r_max = 0.0435

    # Faint gray radial spokes converging to center (one per slot including gap)
    all_thetas = gap_offset + np.arange(n_slots) * slot_w
    for th in all_thetas:
        ax_b.plot([th, th], [0.0, r_max], color="#E5E5E5", linewidth=0.9, zorder=0)

    # Subtle outer white background mask & draw bars
    ax_b.bar(
        thetas,
        vals,
        width=slot_w * 0.89,
        bottom=r_hole,
        color=bar_cols_b,
        edgecolor="#FFFFFF",
        linewidth=0.55,
        zorder=2,
    )

    # Clean up polar chrome
    ax_b.set_ylim(0.0, r_max)
    ax_b.set_yticks([])
    ax_b.set_xticks([])
    ax_b.grid(False)
    ax_b.spines["polar"].set_visible(False)

    # Radial scale ticks inside the gap (0.01, 0.02, 0.03)
    gap_theta = gap_offset
    tick_offsets = {0.01: 0.01, 0.02: -0.02, 0.03: -0.05}
    for tv in [0.01, 0.02, 0.03]:
        ax_b.text(
            gap_theta + tick_offsets[tv],
            r_hole + tv - 0.0005,
            f"{tv:.2f}",
            fontsize=8.3,
            color="#222222",
            ha="center",
            va="center",
            zorder=5,
        )

    # Place category labels cleanly outside the radial spoke ring
    label_nudges = {
        "逆向抑制\n主簇": (-0.020, 0.0020),
        "扩增态\n单元": (0.035, 0.0010),
        "调控网络": (0.025, 0.0010),
        "副本数偏移特征": (-0.015, 0.0015),
    }
    for th, (lab, _, _) in zip(thetas, polar_items):
        dth, dr = label_nudges.get(lab, (0.0, 0.0))
        th_lbl = th + dth
        ux = np.sin(th_lbl)
        uy = np.cos(th_lbl)
        r_lab = r_max + 0.0032 + dr
        if abs(ux) < 0.14:
            ha = "center"
        elif ux > 0:
            ha = "left"
        else:
            ha = "right"
        if abs(uy) < 0.18:
            va = "center"
        elif uy > 0:
            va = "bottom"
        else:
            va = "top"
        ax_b.text(
            th_lbl,
            r_lab,
            lab,
            fontsize=8.1,
            color="#222222",
            ha=ha,
            va=va,
            clip_on=False,
            linespacing=1.05,
        )

    # ------------------------------------------------------------------
    # Panel letters a, b, c
    # ------------------------------------------------------------------
    fig.text(0.010, 0.985, "a", fontsize=14.5, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.578, 0.985, "c", fontsize=14.5, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.010, 0.500, "b", fontsize=14.5, fontweight="bold", color="#111111", va="top", ha="left")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
