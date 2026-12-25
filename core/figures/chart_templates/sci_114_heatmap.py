"""1:1 replicated template d00114 (Nature · data track).

长时序多通道演化热图与同步堆叠谱线联图
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

# Global typography & mathtext setup
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Exact colors sampled from lib1_00661_m02.png
_ORIG_CMAP_STOPS = [
    (0.00, "#492E79"),  # 深靛紫底色
    (0.18, "#4F467E"),  # 暗紫蓝
    (0.36, "#586F8A"),  # 灰青蓝
    (0.54, "#65AA99"),  # 柔和青绿
    (0.70, "#82D793"),  # 薄荷亮绿
    (0.85, "#B3DE67"),  # 嫩黄绿
    (1.00, "#EFE62E"),  # 亮黄峰值
]

_ORIG_CTRL_LINES = ["#AEB706", "#7D9A18", "#3E982E", "#247B52", "#14695C"]
_ORIG_MOD_LINES = ["#92C2E0", "#4292C6", "#2171B5", "#2B6299", "#1C425B"]


def _resolve_styles() -> tuple[mcolors.Colormap, list[str], list[str]]:
    cmap_env = str(os.environ.get("NMA_FIG_CMAP") or "").strip()
    pal_env = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    elif pal_env:
        pal = list(get_palette("auto"))
        cmap = LinearSegmentedColormap.from_list("nma_hm_dyn", pal, N=512) if len(pal) >= 2 else plt.get_cmap("viridis")
    else:
        cmap = LinearSegmentedColormap.from_list("orig_nature_hm", _ORIG_CMAP_STOPS, N=512)

    if pal_env:
        pal = list(get_palette("auto"))
        c0 = pal[0]
        c1 = pal[1] if len(pal) > 1 else "#2e7d6f"
        c2 = pal[2] if len(pal) > 2 else "#c97b3a"
        ctrl_ramp = LinearSegmentedColormap.from_list("ctrl_dyn", ["#d8d8c0", c1, "#1e293b"])
        mod_ramp = LinearSegmentedColormap.from_list("mod_dyn", ["#cfe2f3", c0, c2])
        ctrl_colors = [mcolors.to_hex(ctrl_ramp(x)) for x in np.linspace(0.28, 0.92, 5)]
        mod_colors = [mcolors.to_hex(mod_ramp(x)) for x in np.linspace(0.22, 0.88, 5)]
    else:
        ctrl_colors = list(_ORIG_CTRL_LINES)
        mod_colors = list(_ORIG_MOD_LINES)

    return cmap, ctrl_colors, mod_colors


def _synthesize_heatmaps() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Synthesize physically realistic 2D scattering intensity evolution maps."""
    rng = np.random.default_rng(20250661)
    t = np.linspace(0.0, 180.0, 360)
    q = np.linspace(0.6, 1.4, 260)
    T, Q = np.meshgrid(t, q)

    # --- Top heatmap: 对照组 (Control) ---
    # Peak slightly shifts from 1.042 down to 1.032 with broad diffuse halo at early times
    q0_ctrl = 1.032 + 0.012 * np.exp(-T / 35.0)
    w_ctrl = 0.036 + 0.022 * np.exp(-T / 28.0)
    amp_ctrl = 0.56 + 0.11 * np.exp(-T / 38.0)

    # Broad subtle early-time scattering background halo (lighter violet on left edge)
    bg_ctrl = 0.065 + 0.12 * np.exp(-T / 22.0) * (0.65 + 0.35 * np.exp(-((Q - 1.04) / 0.38) ** 2))
    # Subtle dark trough shoulders just above & below the peak (seen in original)
    dip_ctrl = -0.055 * (
        np.exp(-((Q - 0.93) / 0.055) ** 2) + np.exp(-((Q - 1.15) / 0.055) ** 2)
    ) * (0.55 + 0.45 * np.exp(-T / 60.0))

    # Flat-topped / twin-lobe character at early time smoothly maturing into single band
    core_ctrl = np.exp(-0.5 * np.abs((Q - q0_ctrl) / w_ctrl) ** 2.4)
    shoulder_ctrl = 0.12 * np.exp(-0.5 * ((Q - (q0_ctrl + 0.035)) / 0.045) ** 2) * np.exp(-T / 95.0)
    # Slight smooth early-time modulation
    noise_ctrl = gaussian_filter(rng.normal(0.0, 0.016, size=T.shape), sigma=(1.2, 2.2))

    Z_ctrl = bg_ctrl + dip_ctrl + amp_ctrl * (core_ctrl + shoulder_ctrl) + noise_ctrl
    # Softly lift very left vertical edge (t=0..2 s transient)
    Z_ctrl += 0.05 * np.exp(-(T / 1.8) ** 2)
    Z_ctrl = np.clip(Z_ctrl, 0.02, 0.98)

    # --- Bottom heatmap: 改性组 (Modified / Optimized) ---
    # Rapid transition within 0..30 s into a sharper, much brighter yellow-lime band
    tau_mod = 16.0
    q0_mod = 1.030 + 0.024 * np.exp(-T / tau_mod)
    w_mod = 0.025 + 0.016 * np.exp(-T / 14.0)
    # Dimmer broad start, sharply intensifying after t ~ 15..30 s into bright yellow peak
    amp_mod = 0.89 - 0.19 * np.exp(-T / 22.0)

    # Cleaner darker indigo background with subtle early-time vertical flare at t ~ 0..3 s
    bg_mod = 0.018 + 0.095 * np.exp(-(T / 3.5) ** 2) * np.exp(-((Q - 1.05) / 0.42) ** 2)
    core_mod = np.exp(-0.5 * np.abs((Q - q0_mod) / w_mod) ** 2.15)
    # Soft outer green skirt matching the crisp bright ridge
    skirt_mod = 0.14 * np.exp(-0.5 * ((Q - q0_mod) / (w_mod * 2.1)) ** 2)
    noise_mod = gaussian_filter(rng.normal(0.0, 0.012, size=T.shape), sigma=(1.1, 2.0))

    Z_mod = bg_mod + amp_mod * core_mod + skirt_mod + noise_mod
    # Thin pale highlight strip right at t=0..1.5 s
    Z_mod += 0.08 * np.exp(-(T / 1.2) ** 2)
    Z_mod = np.clip(Z_mod, 0.01, 1.0)

    return t, q, Z_ctrl, Z_mod


def _synthesize_spectra() -> tuple[np.ndarray, list[str], list[np.ndarray], list[np.ndarray]]:
    """Synthesize realistic stacked 1D q-profiles at t = 3, 9, 15, 30, 60 s."""
    rng = np.random.default_rng(20250662)
    q = np.linspace(0.80, 1.20, 260)
    labels = ["3 s", "9 s", "15 s", "30 s", "60 s"]

    # Control: broad asymmetric / twin-shoulder peak evolving subtly narrower
    ctrl_specs = [
        # (center, width, amp, right_bump_offset, right_bump_amp)
        (1.030, 0.052, 0.50, 0.038, 0.28),  # 3 s
        (1.034, 0.049, 0.54, 0.035, 0.26),  # 9 s
        (1.036, 0.047, 0.58, 0.032, 0.24),  # 15 s
        (1.038, 0.044, 0.64, 0.026, 0.22),  # 30 s
        (1.035, 0.040, 0.68, 0.021, 0.20),  # 60 s
    ]
    ctrl_curves = []
    for (c, w, a, bo, ba) in ctrl_specs:
        y = (
            a * np.exp(-0.5 * ((q - c) / w) ** 2)
            + ba * np.exp(-0.5 * ((q - (c + bo)) / (w * 0.42)) ** 2)
            - 0.06 * np.exp(-0.5 * ((q - (c - 0.05)) / 0.025) ** 2)
        )
        # Subtle realistic high-frequency sensor ripple
        rip = gaussian_filter(rng.normal(0.0, 0.015, size=q.shape), sigma=1.1)
        y = np.maximum(y + rip, 0.0)
        ctrl_curves.append(y)

    # Modified: sharp tall single peaks shifting gently LEFT from 1.052 -> 1.032
    mod_specs = [
        (1.050, 0.032, 0.90),  # 3 s
        (1.049, 0.029, 0.94),  # 9 s
        (1.046, 0.027, 0.96),  # 15 s
        (1.036, 0.025, 1.02),  # 30 s
        (1.033, 0.023, 1.06),  # 60 s
    ]
    mod_curves = []
    for (c, w, a) in mod_specs:
        # Voigt-like sharp peak (Gaussian + slight Lorentzian tail)
        g = np.exp(-0.5 * ((q - c) / w) ** 2)
        lor = 1.0 / (1.0 + ((q - c) / (w * 1.15)) ** 2)
        y = a * (0.72 * g + 0.28 * lor)
        # Slight asymmetric base ripple near zero
        rip = gaussian_filter(rng.normal(0.0, 0.008, size=q.shape), sigma=1.2)
        y = np.maximum(y + rip, 0.0)
        mod_curves.append(y)

    return q, labels, ctrl_curves, mod_curves


def _add_clean_colorbar(fig: plt.Figure, rect: list[float], cmap: mcolors.Colormap, label: str) -> None:
    cax = fig.add_axes(rect)
    grad = np.linspace(0.0, 1.0, 256).reshape(256, 1)
    cax.imshow(grad, origin="lower", aspect="auto", cmap=cmap, extent=[0, 1, 0, 1])
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#111827")
    # Tiny black floor bar matching Nature original (2.0 × 10² threshold cap)
    cax.axhspan(0.0, 0.024, color="#000000", linewidth=0)

    # Top/bottom scientific notation text aligned cleanly above/below colorbar without touching '180'
    fig.text(rect[0] - 0.002, rect[1] + rect[3] + 0.015, r"$5.2\times 10^{4}$", ha="left", va="bottom", fontsize=10.6, color="#111827")
    fig.text(rect[0] - 0.002, rect[1] - 0.016, r"$2.0\times 10^{2}$", ha="left", va="top", fontsize=10.6, color="#111827")
    fig.text(rect[0] + rect[2] + 0.026, rect[1] + rect[3] * 0.5, label, ha="center", va="center", rotation=-90, fontsize=11.4, color="#111827")


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00114.png")
    cmap, ctrl_colors, mod_colors = _resolve_styles()
    t, q_hm, Z_ctrl, Z_mod = _synthesize_heatmaps()
    q_sp, sp_labels, ctrl_curves, mod_curves = _synthesize_spectra()

    # Exact aspect ratio calibrated to lib1_00661_m02.png (1331x927 -> ar = 1.436)
    fig = plt.figure(figsize=(10.2, 7.10), dpi=240, facecolor="#FFFFFF")

    # Left column: two aligned 2D evolution heatmaps (panel c)
    hm_left, hm_w, hm_h = 0.112, 0.496, 0.308
    ax_top = fig.add_axes([hm_left, 0.556, hm_w, hm_h])
    ax_bot = fig.add_axes([hm_left, 0.174, hm_w, hm_h])

    # Top heatmap: 对照组
    ax_top.imshow(
        Z_ctrl,
        origin="lower",
        extent=[float(t.min()), float(t.max()), float(q_hm.min()), float(q_hm.max())],
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
    )
    ax_top.axvline(60.0, color="#FFFFFF", linestyle="--", linewidth=1.35, alpha=0.95)
    ax_top.annotate(
        "",
        xy=(60.0, 1.428),
        xytext=(0.0, 1.428),
        xycoords="data",
        textcoords="data",
        annotation_clip=False,
        arrowprops=dict(arrowstyle="-|>", color="#111827", lw=1.15, mutation_scale=11, shrinkA=0, shrinkB=0),
    )
    ax_top.text(0.965, 0.915, "对照组", transform=ax_top.transAxes, ha="right", va="top", fontsize=12.5, color="#FFFFFF", fontweight="normal")

    # Bottom heatmap: 改性组
    ax_bot.imshow(
        Z_mod,
        origin="lower",
        extent=[float(t.min()), float(t.max()), float(q_hm.min()), float(q_hm.max())],
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
    )
    ax_bot.axvline(30.0, color="#FFFFFF", linestyle="--", linewidth=1.35, alpha=0.95)
    ax_bot.annotate(
        "",
        xy=(30.0, 1.428),
        xytext=(0.0, 1.428),
        xycoords="data",
        textcoords="data",
        annotation_clip=False,
        arrowprops=dict(arrowstyle="-|>", color="#111827", lw=1.15, mutation_scale=11, shrinkA=0, shrinkB=0),
    )
    ax_bot.text(0.965, 0.915, "改性组", transform=ax_bot.transAxes, ha="right", va="top", fontsize=12.5, color="#FFFFFF", fontweight="normal")

    for ax_hm, show_x in [(ax_top, False), (ax_bot, True)]:
        for sp in ax_hm.spines.values():
            sp.set_visible(True)
            sp.set_linewidth(0.9)
            sp.set_color("#111827")
        ax_hm.set_xlim(0, 180)
        ax_hm.set_ylim(0.6, 1.4)
        ax_hm.set_yticks([0.6, 0.8, 1.0, 1.2, 1.4])
        ax_hm.set_yticks([0.7, 0.9, 1.1, 1.3], minor=True)
        ax_hm.set_xticks([0, 30, 60, 90, 120, 150, 180])
        ax_hm.tick_params(axis="both", which="major", direction="out", length=4.5, width=0.85, labelsize=11.0, colors="#111827")
        ax_hm.tick_params(axis="y", which="minor", direction="out", length=2.6, width=0.75, colors="#111827")
        if not show_x:
            ax_hm.set_xticklabels([])

    ax_bot.set_xlabel("演化时间 (s)", fontsize=12.0, color="#111827", labelpad=6)
    fig.text(0.050, 0.519, r"特征波矢 $q$ ($\mathrm{\AA}^{-1}$)", rotation=90, ha="center", va="center", fontsize=12.2, color="#111827")

    # Independent slim colorbars aligned cleanly with each heatmap
    _add_clean_colorbar(fig, [0.635, 0.556, 0.013, 0.256], cmap, "强度 (a.u.)")
    _add_clean_colorbar(fig, [0.635, 0.174, 0.013, 0.256], cmap, "强度 (a.u.)")

    # Right column: two stacked 1D spectral waterfall panels (panel d)
    sp_left, sp_w, sp_h = 0.778, 0.176, 0.328
    ax_sp_top = fig.add_axes([sp_left, 0.556, sp_w, sp_h])
    ax_sp_bot = fig.add_axes([sp_left, 0.156, sp_w, sp_h])

    offsets = [5.00, 3.80, 2.60, 1.40, 0.20]
    for ax_sp, curves, colors, group_label in [
        (ax_sp_top, ctrl_curves, ctrl_colors, "对照组"),
        (ax_sp_bot, mod_curves, mod_colors, "改性组"),
    ]:
        for idx, (y_raw, col, lbl) in enumerate(zip(curves, colors, sp_labels)):
            off = offsets[idx]
            ax_sp.plot(q_sp, y_raw + off, color=col, linewidth=2.2, solid_capstyle="round")
            ax_sp.text(0.818, off + 0.16, lbl, ha="left", va="bottom", fontsize=10.6, color="#111827")

        ax_sp.text(0.06, 0.965, group_label, transform=ax_sp.transAxes, ha="left", va="top", fontsize=11.6, color="#111827")
        ax_sp.set_xlim(0.80, 1.20)
        ax_sp.set_ylim(-0.25, 7.15)
        ax_sp.set_yticks([])
        ax_sp.set_xticks([0.8, 1.0, 1.2])
        ax_sp.set_xticks([0.9, 1.1], minor=True)
        ax_sp.spines["top"].set_visible(False)
        ax_sp.spines["right"].set_visible(False)
        ax_sp.spines["left"].set_linewidth(0.9)
        ax_sp.spines["bottom"].set_linewidth(0.9)
        ax_sp.spines["left"].set_color("#111827")
        ax_sp.spines["bottom"].set_color("#111827")
        ax_sp.tick_params(axis="x", which="major", direction="out", length=4.5, width=0.85, labelsize=11.0, colors="#111827")
        ax_sp.tick_params(axis="x", which="minor", direction="out", length=2.6, width=0.75, colors="#111827")

    ax_sp_top.set_xticklabels([])
    ax_sp_bot.set_xlabel(r"特征波矢 $q$ ($\mathrm{\AA}^{-1}$)", fontsize=12.0, color="#111827", labelpad=6)
    fig.text(0.752, 0.519, "谱线强度 (a.u.)", rotation=90, ha="center", va="center", fontsize=12.2, color="#111827")

    # Bold panel tags matching Nature typography + concise Chinese title
    fig.text(0.042, 0.928, "c", fontsize=18.0, fontweight="bold", color="#000000", ha="left", va="center")
    fig.text(0.068, 0.928, "长时序多通道演化热图", fontsize=12.8, fontweight="bold", color="#111827", ha="left", va="center")
    fig.text(0.742, 0.928, "d", fontsize=18.0, fontweight="bold", color="#000000", ha="left", va="center")
    fig.text(0.768, 0.928, "同步堆叠谱线", fontsize=12.8, fontweight="bold", color="#111827", ha="left", va="center")

    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
