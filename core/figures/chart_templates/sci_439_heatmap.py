import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import Normalize  # noqa: F401
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return (top_bar_color, top_label_color, bot_bar_color, bot_label_color, cmap)."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
        top_bar = pal[0]
        bot_bar = pal[1] if len(pal) > 1 else pal[0]
        top_lbl = top_bar
        bot_lbl = bot_bar
    else:
        # Exact colors sampled from reference figure
        top_bar = "#66CEF5"
        top_lbl = "#1EA7E1"
        bot_bar = "#F466BA"
        bot_lbl = "#DF3E9B"

    if cmap_env:
        cmap = plt.get_cmap(cmap_env).copy()
    else:
        cmap = plt.get_cmap("viridis").copy()
    cmap.set_bad("#FFFFFF")
    return top_bar, top_lbl, bot_bar, bot_lbl, cmap


def _build_spatial_fields(n=80, seed=42):
    """Synthesize complementary 80x80 spatial topic proportion maps with shared holes."""
    rng = np.random.default_rng(seed)
    rr, cc = np.mgrid[0:n, 0:n]
    u = cc / (n - 1.0)  # 0 left -> 1 right
    v = rr / (n - 1.0)  # 0 top  -> 1 bottom

    # Multi-scale smooth noise for realistic spatial granularity
    n_coarse = gaussian_filter(rng.normal(0.0, 1.0, (n, n)), sigma=4.2)
    n_coarse /= np.std(n_coarse)
    n_mid = gaussian_filter(rng.normal(0.0, 1.0, (n, n)), sigma=1.6)
    n_mid /= np.std(n_mid)
    n_fine = gaussian_filter(rng.normal(0.0, 1.0, (n, n)), sigma=0.7)
    n_fine /= np.std(n_fine)
    n_pix = rng.normal(0.0, 1.0, (n, n))

    # --- Topic 1 curved plume / ridge (hooked upper-right tip curving down) ---
    # Parameterize curve spine across v in [0.32, 0.96]
    ts = np.linspace(0.0, 1.0, 260)
    # Upper hook at (0.41, 0.34) -> bend left-down (0.24, 0.43) -> bulge (0.22, 0.56) -> tail (0.31, 0.92)
    uc_pts = np.interp(
        ts,
        [0.0, 0.10, 0.24, 0.42, 0.62, 0.82, 1.0],
        [0.42, 0.31, 0.23, 0.22, 0.26, 0.29, 0.33],
    )
    vc_pts = np.interp(
        ts,
        [0.0, 0.10, 0.24, 0.42, 0.62, 0.82, 1.0],
        [0.33, 0.36, 0.43, 0.55, 0.69, 0.83, 0.96],
    )
    w_pts = np.interp(
        ts,
        [0.0, 0.12, 0.30, 0.50, 0.78, 1.0],
        [0.026, 0.048, 0.062, 0.055, 0.044, 0.036],
    )
    amp_pts = np.interp(
        ts,
        [0.0, 0.15, 0.38, 0.68, 0.88, 1.0],
        [0.64, 0.94, 1.04, 0.88, 0.78, 0.56],
    )

    plume = np.zeros((n, n), dtype=float)
    for k in range(0, len(ts), 2):
        d2 = (u - uc_pts[k]) ** 2 + (v - vc_pts[k]) ** 2
        val = amp_pts[k] * np.exp(-d2 / (2.0 * w_pts[k] ** 2))
        plume = np.maximum(plume, val)

    # Secondary smaller clusters in upper-left, left-mid, and lower-left
    blobs_t1 = (
        0.58 * np.exp(-((u - 0.06) ** 2 / 0.0045 + (v - 0.05) ** 2 / 0.0035))
        + 0.42 * np.exp(-((u - 0.18) ** 2 / 0.0065 + (v - 0.08) ** 2 / 0.0045))
        + 0.46 * np.exp(-((u - 0.14) ** 2 / 0.0032 + (v - 0.32) ** 2 / 0.0038))
        + 0.48 * np.exp(-((u - 0.11) ** 2 / 0.0065 + (v - 0.77) ** 2 / 0.0110))
        + 0.28 * np.exp(-((u - 0.34) ** 2 / 0.0150 + (v - 0.70) ** 2 / 0.0180))
        + 0.24 * np.exp(-((u - 0.08) ** 2 / 0.0045 + (v - 0.50) ** 2 / 0.0080))
    )

    # Faint scattered speckles near mid/lower-left and right middle
    speckle_zone = (
        0.22 * np.exp(-((u - 0.46) ** 2 / 0.045 + (v - 0.58) ** 2 / 0.045))
        + 0.18 * np.exp(-((u - 0.20) ** 2 / 0.035 + (v - 0.20) ** 2 / 0.030))
        + 0.16 * np.exp(-((u - 0.28) ** 2 / 0.030 + (v - 0.85) ** 2 / 0.020))
    )
    speckles = np.clip((n_mid * 0.65 + n_fine * 0.45 + n_pix * 0.30) * 0.18 + 0.05, -0.08, 0.45)

    z1 = 0.04 + 0.90 * plume + 0.72 * blobs_t1 + speckle_zone * (0.35 + 1.3 * np.maximum(0.0, speckles))
    z1 += 0.075 * n_mid + 0.065 * n_fine + 0.075 * n_pix
    # Keep upper-right and far-right dark purple like reference
    suppress_ur = np.exp(-((u - 0.78) ** 2 / 0.11 + (v - 0.18) ** 2 / 0.08))
    z1 -= 0.12 * suppress_ur
    # Crisp bright core along upper curve bulge
    z1 += 0.16 * np.exp(-((u - 0.27) ** 2 / 0.0038 + (v - 0.46) ** 2 / 0.0055))
    z1 = np.clip(z1, 0.01, 1.0)

    # --- Topic 2 complementary broad tissue map ---
    # Deep valley exactly matching the Topic 1 plume (slightly wider at mid-left)
    valley = np.zeros((n, n), dtype=float)
    for k in range(0, len(ts), 2):
        w_v = w_pts[k] * 1.12
        d2 = (u - uc_pts[k]) ** 2 + (v - vc_pts[k]) ** 2
        val = amp_pts[k] * np.exp(-d2 / (2.0 * w_v ** 2))
        valley = np.maximum(valley, val)

    # Broad elevated regions across right, top, and bottom-center (emerald green range)
    base_t2 = (
        0.53
        + 0.17 * np.exp(-((u - 0.78) ** 2 / 0.09 + (v - 0.20) ** 2 / 0.07))
        + 0.15 * np.exp(-((u - 0.62) ** 2 / 0.07 + (v - 0.48) ** 2 / 0.06))
        + 0.14 * np.exp(-((u - 0.56) ** 2 / 0.06 + (v - 0.75) ** 2 / 0.06))
        + 0.10 * np.exp(-((u - 0.30) ** 2 / 0.08 + (v - 0.12) ** 2 / 0.03))
        + 0.11 * np.exp(-((u - 0.16) ** 2 / 0.03 + (v - 0.86) ** 2 / 0.025))
    )
    # Slightly darker along mid-left border & bottom-right edge
    base_t2 -= 0.22 * np.exp(-((u - 0.05) ** 2 / 0.028 + (v - 0.50) ** 2 / 0.09))
    base_t2 -= 0.21 * np.exp(-((u - 0.88) ** 2 / 0.065 + (v - 0.92) ** 2 / 0.04))
    base_t2 -= 0.14 * np.exp(-((u - 0.85) ** 2 / 0.035 + (v - 0.50) ** 2 / 0.05))
    base_t2 -= 0.18 * np.exp(-((u - 0.12) ** 2 / 0.035 + (v - 0.18) ** 2 / 0.035))

    z2 = base_t2 - 0.70 * valley - 0.14 * blobs_t1 * 0.4
    z2 += 0.065 * n_coarse + 0.075 * n_mid + 0.075 * n_fine + 0.115 * n_pix
    # Sharpen deep purple inside the hook/ridge
    z2 -= 0.10 * np.exp(-((u - 0.27) ** 2 / 0.0045 + (v - 0.47) ** 2 / 0.0070))
    z2 = np.clip(z2, 0.02, 0.95)

    # --- Shared white missing-data hole mask ---
    mask = np.zeros((n, n), dtype=bool)

    # Top-right elongated hole cluster
    tr1 = ((u - 0.725) / 0.055) ** 2 + ((v - 0.055) / 0.036) ** 2 < 1.0
    tr2 = ((u - 0.755) / 0.045) ** 2 + ((v - 0.082) / 0.022) ** 2 < 1.0
    tr3 = ((u - 0.695) / 0.028) ** 2 + ((v - 0.090) / 0.020) ** 2 < 1.0
    tr_hole = tr1 | tr2 | tr3
    # slightly irregular edge erosion using noise
    tr_hole &= (n_fine > -1.35)
    mask |= tr_hole

    # Small notch near top-right corner
    mask |= ((u - 0.96) / 0.025) ** 2 + ((v - 0.025) / 0.020) ** 2 < 1.0
    mask |= ((u - 0.86) / 0.015) ** 2 + ((v - 0.075) / 0.013) ** 2 < 1.0
    mask |= ((u - 0.84) / 0.012) ** 2 + ((v - 0.125) / 0.012) ** 2 < 1.0

    # Bottom-left semicircular notch
    bl_hole = ((u - 0.105) / 0.038) ** 2 + ((v - 0.985) / 0.052) ** 2 < 1.0
    mask |= bl_hole

    # Left-mid jagged holes
    lm1 = ((u - 0.035) / 0.042) ** 2 + ((v - 0.655) / 0.025) ** 2 < 1.0
    lm2 = ((u - 0.085) / 0.024) ** 2 + ((v - 0.642) / 0.016) ** 2 < 1.0
    lm3 = ((u - 0.055) / 0.022) ** 2 + ((v - 0.700) / 0.014) ** 2 < 1.0
    mask |= (lm1 | lm2 | lm3) & (n_fine > -0.95)

    # Small isolated white spots matching reference
    spots = [
        (0.085, 0.385), (0.115, 0.345), (0.138, 0.320), (0.165, 0.295),
        (0.110, 0.145), (0.042, 0.068), (0.075, 0.052), (0.282, 0.030),
        (0.365, 0.015), (0.838, 0.702), (0.548, 0.908), (0.635, 0.018),
        (0.022, 0.362), (0.018, 0.595), (0.102, 0.665), (0.155, 0.225),
        (0.175, 0.352), (0.065, 0.742), (0.088, 0.718), (0.985, 0.042),
        (0.775, 0.018), (0.710, 0.012), (0.915, 0.092), (0.680, 0.045),
    ]
    for su, sv in spots:
        mask[int(round(sv * (n - 1))), int(round(su * (n - 1)))] = True

    z1[mask] = np.nan
    z2[mask] = np.nan
    return z1, z2


def _add_topic_colorbar(fig, rect, cmap):
    """Draw a tickless vertical colorbar with internal white 低/高 and side label 主题占比."""
    ax_cb = fig.add_axes(rect)
    grad = np.linspace(0.0, 1.0, 256).reshape(256, 1)
    ax_cb.imshow(grad, aspect="auto", origin="lower", cmap=cmap, extent=[0, 1, 0, 1])
    ax_cb.set_xticks([])
    ax_cb.set_yticks([])
    for sp in ax_cb.spines.values():
        sp.set_visible(False)

    # White bold labels inside bottom (低) and top (高)
    ax_cb.text(
        0.5, 0.035, "低",
        transform=ax_cb.transAxes, ha="center", va="bottom",
        color="#FFFFFF", fontsize=13.5, fontweight="bold",
    )
    ax_cb.text(
        0.5, 0.965, "高",
        transform=ax_cb.transAxes, ha="center", va="top",
        color="#FFFFFF", fontsize=13.5, fontweight="bold",
    )
    # Left-side vertical title
    fig.text(
        rect[0] - 0.015, rect[1] + rect[3] / 2.0, "主题占比",
        ha="center", va="center", rotation=90,
        fontsize=14.5, color="#111111",
    )


def _style_bar_ax(ax, values, labels, bar_color, show_xlabel=False):
    """Format one horizontal enrichment bar panel matching the reference style."""
    y = np.arange(len(values))[::-1]
    ax.barh(y, values, height=0.84, color=bar_color, edgecolor="none", zorder=2)

    for yi, lab in zip(y, labels):
        ax.text(
            0.26, yi, lab,
            ha="left", va="center",
            fontsize=13.8, fontweight="bold", color="#3A3A3B",
            clip_on=False, zorder=4,
        )

    ax.set_xlim(0, 22.0)
    ax.set_ylim(-0.56, len(values) - 0.26)
    ax.set_xticks([0, 5, 10, 15, 20])
    ax.set_xticklabels(["0", "5", "10", "15", "20"], fontsize=13.5, color="#111111")
    ax.set_yticks([])

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.5)
    ax.spines["bottom"].set_linewidth(1.5)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")
    ax.tick_params(axis="x", which="major", direction="out", length=4.8, width=1.5, color="#111111", pad=5)

    ax.set_title("过程特征富集分析", fontsize=18.0, color="#111111", pad=5)
    if show_xlabel:
        ax.set_xlabel(r"$-\log_{10}$(校正 $p$ 值)", fontsize=16.5, color="#111111", labelpad=8)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    top_bar_col, top_lbl_col, bot_bar_col, bot_lbl_col, cmap = _resolve_colors()

    # Figure matches reference 1485x1092 (AR = 1.360)
    fig = plt.figure(figsize=(11.0, 8.09), facecolor="#FFFFFF")

    # Panel letters
    fig.text(0.036, 0.902, "I", fontsize=27, fontweight="bold", color="#000000", ha="left", va="center")
    fig.text(0.564, 0.902, "K", fontsize=27, fontweight="bold", color="#000000", ha="left", va="center")

    # --- Left Column: Enrichment Horizontal Bar Charts ---
    top_vals = [20.6, 18.85, 17.28, 14.52, 14.12, 12.10]
    top_labels = [
        "基础运行过程调控",
        "外部激励响应特征",
        "系统稳态防护机制",
        "高负荷应力响应",
        "异常状态防护响应",
        "单元间协同通信",
    ]

    bot_vals = [9.03, 6.82, 6.62, 6.58, 6.24, 6.14]
    bot_labels = [
        "中间态基础单元分化与演化调控",
        "辅助支撑节点状态分化",
        "刚性结构单元分化正向调控",
        "未定态基础单元分化正向调控",
        "脱附失稳退出过程调控",
        "主驱动模块周期性收缩调控",
    ]

    ax1 = fig.add_axes([0.080, 0.532, 0.354, 0.296])
    _style_bar_ax(ax1, top_vals, top_labels, top_bar_col, show_xlabel=False)
    fig.text(
        0.060, 0.532 + 0.296 / 2.0, "C1 + C2",
        ha="center", va="center", rotation=90,
        fontsize=14.0, color=top_lbl_col,
    )

    ax2 = fig.add_axes([0.080, 0.138, 0.354, 0.296])
    _style_bar_ax(ax2, bot_vals, bot_labels, bot_bar_col, show_xlabel=True)
    fig.text(
        0.060, 0.138 + 0.296 / 2.0, "C0 + C3 + C4 + C5",
        ha="center", va="center", rotation=90,
        fontsize=14.0, color=bot_lbl_col,
    )

    # --- Right Column: Spatial Topic Proportion Heatmaps (80x80 grid) ---
    z1, z2 = _build_spatial_fields(n=80, seed=42)

    hm1_rect = [0.618, 0.496, 0.262, 0.356]
    hm2_rect = [0.618, 0.069, 0.262, 0.356]

    for rect, z, title in [
        (hm1_rect, z1, "高敏效应簇（主题 1）"),
        (hm2_rect, z2, "主体状态簇（主题 2）"),
    ]:
        ax_hm = fig.add_axes(rect)
        ax_hm.set_facecolor("#FFFFFF")
        ax_hm.pcolormesh(
            z[::-1],
            cmap=cmap,
            vmin=0.0,
            vmax=1.0,
            edgecolors="#FFFFFF",
            linewidth=0.30,
            antialiased=False,
        )
        ax_hm.set_xlim(0, z.shape[1])
        ax_hm.set_ylim(0, z.shape[0])
        ax_hm.set_xticks([])
        ax_hm.set_yticks([])
        for sp in ax_hm.spines.values():
            sp.set_visible(False)
        ax_hm.set_title(title, fontsize=18.0, color="#111111", pad=7)

    _add_topic_colorbar(fig, [0.910, 0.496, 0.032, 0.220], cmap)
    _add_topic_colorbar(fig, [0.910, 0.069, 0.032, 0.220], cmap)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
