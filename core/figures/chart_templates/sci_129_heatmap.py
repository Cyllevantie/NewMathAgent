"""1:1 Replication of Nature Subfigure (d00129):
六面板二维响应强度连续场分布映射热图联图
Supports real-time recoloring via NMA_FIG_CMAP / NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_colormap, get_palette, lighten_hex

# Unified publication typography
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme() -> dict:
    has_pal_override = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    cmap_override = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_override:
        try:
            cmap = plt.get_cmap(cmap_override)
        except Exception:
            cmap = get_colormap()
    else:
        # Exact colorbar gradient sampled from original Nature subfigure:
        # 0.0 royal blue -> cyan -> emerald/forest green -> bright lime -> chartreuse -> pure yellow (1.0)
        cmap = LinearSegmentedColormap.from_list(
            "nature_field_lime",
            [
                (0.00, "#3550EC"),
                (0.14, "#408FE0"),
                (0.28, "#1FA14B"),
                (0.42, "#0B8B12"),
                (0.56, "#46CD14"),
                (0.70, "#8BDF22"),
                (0.82, "#B7EB2E"),
                (0.91, "#ECFA39"),
                (1.00, "#FEFE06"),
            ],
        )

    if has_pal_override:
        pal = list(get_palette("auto"))
        while len(pal) < 5:
            pal.extend(pal)
        layer_top = pal[2]
        layer_ins = lighten_hex(pal[3], 0.35)
        layer_core = pal[0]
        layer_buf = lighten_hex(pal[2], 0.55)
        layer_sub = lighten_hex(pal[4], 0.62)
        accent_arrow = pal[1]
        up_arrow = pal[0]
        down_arrow = pal[2]
    else:
        # Exact layer colors sampled from original cross-section schematic
        layer_top = "#7AA765"
        layer_ins = "#F0AC80"
        layer_core = "#A37472"
        layer_buf = "#C0E0AE"
        layer_sub = "#EDE6AC"
        accent_arrow = "#3C4D63"
        up_arrow = "#D91E1E"
        down_arrow = "#4F7D38"

    return {
        "cmap": cmap,
        "layer_top": layer_top,
        "layer_ins": layer_ins,
        "layer_core": layer_core,
        "layer_buf": layer_buf,
        "layer_sub": layer_sub,
        "accent_arrow": accent_arrow,
        "up_arrow": up_arrow,
        "down_arrow": down_arrow,
        "ink": "#18181B",
    }


def _fbm_noise(ny: int, nx: int, rng: np.random.Generator, sigmas=(18.0, 7.0, 2.2, 0.8), weights=(0.52, 0.28, 0.14, 0.06)) -> np.ndarray:
    """Smooth isotropic multi-scale Gaussian field mimicking physical surface mapping."""
    out = np.zeros((ny, nx), dtype=np.float32)
    for sig, w in zip(sigmas, weights):
        n = gaussian_filter(rng.standard_normal((ny, nx)).astype(np.float32), sigma=sig, mode="reflect")
        n = (n - n.mean()) / (n.std() + 1e-8)
        out += w * n
    return out


def _generate_six_fields(n: int = 240) -> list[np.ndarray]:
    """Synthesize 6 distinct 2D normalized response intensity fields matching original visual patterns."""
    rng = np.random.default_rng(20261224)
    ys = np.linspace(0.0, 1.0, n)
    xs = np.linspace(0.0, 1.0, n)
    X, Y = np.meshgrid(xs, ys)

    # Panel 1: 对照组 (Control) — smooth mid lime-green with broader yellow glow at bottom-center
    f1 = (
        0.74
        + 0.058 * np.exp(-((X - 0.50) ** 2 + (Y - 0.62) ** 2) / 0.16)
        - 0.068 * np.exp(-((X - 0.06) ** 2 + (Y - 0.10) ** 2) / 0.07)
        - 0.048 * np.exp(-((X - 0.90) ** 2 + (Y - 0.88) ** 2) / 0.08)
        + 0.27 * np.exp(-(((X - 0.50) / 0.24) ** 2 + ((Y - 0.05) / 0.16) ** 2))
        + 0.07 * np.exp(-(((X - 0.10) / 0.18) ** 2 + ((Y - 0.92) / 0.12) ** 2))
        + 0.022 * _fbm_noise(n, n, rng)
    )
    f1 += 0.055 * np.exp(-(((X - 0.60) / 0.14) ** 2 + ((Y - 0.14) / 0.10) ** 2))

    # Panel 2: 方案 A (PMMA) — slightly darker green-lime field with organic micro-pin-dots & tiny scratch
    f2 = (
        0.69
        - 0.095 * np.exp(-(((X - 0.92) / 0.34) ** 2 + ((Y - 0.08) / 0.28) ** 2))
        - 0.085 * np.exp(-(((X - 0.88) / 0.32) ** 2 + ((Y - 0.92) / 0.22) ** 2))
        - 0.085 * np.exp(-(((X - 0.06) / 0.20) ** 2 + ((Y - 0.12) / 0.24) ** 2))
        + 0.075 * np.exp(-(((X - 0.42) / 0.28) ** 2 + ((Y - 0.54) / 0.30) ** 2))
        + 0.09 * np.exp(-(((X - 0.46) / 0.08) ** 2 + ((Y - 0.72) / 0.07) ** 2))
        + 0.12 * np.exp(-(((X - 0.18) / 0.07) ** 2 + ((Y - 0.08) / 0.05) ** 2))
        + 0.026 * _fbm_noise(n, n, rng)
    )
    # Scatter subtle fine dark defect speckles matching original PMMA map
    n_dots = 65
    dy_idx = rng.integers(8, n - 8, size=n_dots)
    dx_idx = rng.integers(8, n - 8, size=n_dots)
    dot_layer = np.zeros((n, n), dtype=np.float32)
    for py, px in zip(dy_idx, dx_idx):
        amp = rng.uniform(0.08, 0.26)
        dot_layer[py, px] = amp
    f2 -= gaussian_filter(dot_layer, sigma=1.15) * 4.5
    # Two bright micro-pinholes near upper center
    b_layer = np.zeros((n, n), dtype=np.float32)
    for py, px, amp in [(int(0.75 * n), int(0.45 * n), 0.75), (int(0.70 * n), int(0.49 * n), 0.55), (int(0.62 * n), int(0.42 * n), 0.45)]:
        b_layer[py, px] = amp
    f2 += gaussian_filter(b_layer, sigma=1.8) * 5.0
    # Subtle thin diagonal scratch at mid-left
    scratch = np.exp(-(((Y - (0.50 - 0.08 * (X - 0.25))) / 0.0045) ** 2)) * ((X > 0.18) & (X < 0.34))
    f2 -= 0.11 * scratch

    # Panel 3: 方案 B (EDA) — lime-green field with textured yellow swirl & crisp top crescent (not oversized solid blob)
    dx3, dy3 = X - 0.48, Y - 0.54
    r3 = np.hypot(dx3, dy3) + 1e-6
    ang3 = np.arctan2(dy3, dx3)
    swirl = np.exp(-((r3 - 0.17) ** 2) / 0.011) * np.exp(-((X - 0.48) ** 2) / 0.08)
    n3 = _fbm_noise(n, n, rng, sigmas=(13.0, 5.0, 1.8, 0.7))
    f3 = (
        0.74
        + 0.18 * np.exp(-(((X - 0.50) / 0.16) ** 2 + ((Y - 0.50) / 0.15) ** 2))
        + 0.12 * swirl * (0.45 + 0.55 * np.sin(2.0 * ang3 + 1.1))
        + 0.24 * np.exp(-(((X - 0.56) / 0.10) ** 2 + ((Y - 0.87) / 0.065) ** 2))
        + 0.14 * np.exp(-(((X - 0.10) / 0.16) ** 2 + ((Y - 0.88) / 0.15) ** 2))
        - 0.10 * np.exp(-(((X - 0.88) / 0.26) ** 2 + ((Y - 0.14) / 0.22) ** 2))
        - 0.09 * np.exp(-(((X - 0.24) / 0.10) ** 2 + ((Y - 0.62) / 0.11) ** 2))
        - 0.06 * np.exp(-(((X - 0.90) / 0.18) ** 2 + ((Y - 0.86) / 0.16) ** 2))
        + 0.036 * n3
    )
    # Fine curved bright filaments around central swirl
    arc_mask = np.exp(-((np.hypot(X - 0.52, Y - 0.56) - 0.20) ** 2) / 0.0014) * (Y > 0.46) * (X < 0.62)
    f3 += 0.11 * arc_mask
    # Crisp bright specks inside center
    sp3 = np.zeros((n, n), dtype=np.float32)
    for _ in range(36):
        py = rng.integers(int(0.42 * n), int(0.68 * n))
        px = rng.integers(int(0.38 * n), int(0.64 * n))
        sp3[py, px] = rng.uniform(0.30, 0.72)
    f3 += gaussian_filter(sp3, sigma=1.15) * 1.9

    # Panel 4: 方案 C (F-PEA) — luminous yellow spanning upper-left & top edge, sloping diagonally to green bottom-right
    noise4 = _fbm_noise(n, n, rng, sigmas=(18.0, 8.0, 2.5, 0.9))
    blob4 = (
        1.15 * np.exp(-(((X - 0.32) / 0.38) ** 2 + ((Y - 0.60) / 0.38) ** 2))
        + 0.75 * np.exp(-(((X - 0.12) / 0.26) ** 2 + ((Y - 0.86) / 0.26) ** 2))
        + 0.55 * np.exp(-(((X - 0.46) / 0.24) ** 2 + ((Y - 0.90) / 0.20) ** 2))
        + 0.42 * np.exp(-(((X - 0.20) / 0.22) ** 2 + ((Y - 0.24) / 0.22) ** 2))
        + 0.09 * noise4
    )
    f4 = np.where(blob4 > 0.58, 0.96 + 0.04 * np.clip((blob4 - 0.58) / 0.32, 0.0, 1.0), 0.77 + 0.18 * np.clip(blob4 / 0.58, 0.0, 1.0))
    f4 += 0.07 * np.exp(-(((X - 0.12) / 0.15) ** 2 + ((Y - 0.08) / 0.12) ** 2))
    f4 -= 0.12 * np.exp(-(((X - 0.95) / 0.24) ** 2 + ((Y - 0.10) / 0.26) ** 2))
    f4 = gaussian_filter(f4, sigma=1.6) + 0.014 * _fbm_noise(n, n, rng, sigmas=(6.0, 2.0, 0.7))

    # Panel 5: 方案 D (CF3-PA) — emerald/green flanks warming smoothly to vertical golden-yellow core tongue
    noise5 = _fbm_noise(n, n, rng, sigmas=(16.0, 6.5, 2.0, 0.8))
    tongue = np.exp(-(((X - 0.50 + 0.03 * noise5) / 0.18) ** 2 + ((Y - 0.22) / 0.34) ** 2))
    f5 = (
        0.74
        + 0.26 * tongue
        + 0.08 * np.exp(-(((X - 0.52) / 0.22) ** 2 + ((Y - 0.58) / 0.28) ** 2))
        - 0.14 * np.exp(-(((X - 0.06) / 0.20) ** 2 + ((Y - 0.08) / 0.24) ** 2))
        - 0.095 * np.exp(-(((X - 0.06) / 0.20) ** 2 + ((Y - 0.88) / 0.26) ** 2))
        - 0.065 * np.exp(-(((X - 0.92) / 0.20) ** 2 + ((Y - 0.20) / 0.28) ** 2))
        + 0.025 * noise5
    )
    # Sharper bright peak along vertical core ridge
    ridge5 = np.exp(-(((X - 0.51 + 0.025 * np.sin(Y * 8.5)) / 0.11) ** 2)) * np.exp(-((Y - 0.26) / 0.28) ** 2)
    f5 = np.maximum(f5, 0.87 + 0.13 * np.clip(ridge5 * 1.4, 0.0, 1.0))
    f5 = gaussian_filter(f5, sigma=1.4) + 0.014 * _fbm_noise(n, n, rng, sigmas=(5.5, 1.8, 0.7))

    # Panel 6: 联合方案 C+D (协同增强) — broadest, most uniform brilliant yellow plateau across nearly entire ROI
    noise6 = _fbm_noise(n, n, rng, sigmas=(18.0, 7.0, 2.2, 0.8))
    blob6 = (
        1.05 * np.exp(-(((X - 0.52) / 0.36) ** 2 + ((Y - 0.44) / 0.44) ** 2))
        + 0.55 * np.exp(-(((X - 0.62) / 0.38) ** 2 + ((Y - 0.82) / 0.24) ** 2))
        + 0.32 * np.exp(-(((X - 0.36) / 0.22) ** 2 + ((Y - 0.18) / 0.22) ** 2))
        + 0.06 * noise6
    )
    f6 = np.where(blob6 > 0.54, 0.97 + 0.03 * np.clip((blob6 - 0.54) / 0.35, 0.0, 1.0), 0.82 + 0.14 * np.clip(blob6 / 0.54, 0.0, 1.0))
    f6 -= 0.065 * np.exp(-(((X - 0.05) / 0.14) ** 2 + ((Y - 0.08) / 0.20) ** 2))
    f6 -= 0.045 * np.exp(-(((X - 0.95) / 0.14) ** 2 + ((Y - 0.10) / 0.22) ** 2))
    f6 = gaussian_filter(f6, sigma=1.6) + 0.012 * _fbm_noise(n, n, rng, sigmas=(6.0, 2.0, 0.7))

    return [np.clip(f, 0.0, 1.0) for f in (f1, f2, f3, f4, f5, f6)]


def _draw_layer_schematic(ax, theme: dict):
    """Cross-sectional layered medium schematic on the left matching original Nature proportions."""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    x0, w = 0.14, 0.66
    # Bottom -> Top stack coordinates matching original vertical spacing
    layers = [
        # (y_bottom, height, facecolor, text, text_color, fontsize)
        (0.080, 0.095, theme["layer_sub"], "基底电极", theme["ink"], 11.2),
        (0.192, 0.082, theme["layer_buf"], "界面过渡层", theme["ink"], 10.6),
        (0.292, 0.215, theme["layer_core"], "核心介质层", "#FFFFFF", 11.5),
        (0.515, 0.032, theme["layer_ins"], "", theme["ink"], 9.5),
        (0.556, 0.072, theme["layer_top"], "顶层膜", "#FFFFFF", 11.2),
    ]
    for yb, hh, fc, label, tc, fs in layers:
        rect = Rectangle((x0, yb), w, hh, facecolor=fc, edgecolor="none", zorder=2)
        ax.add_patch(rect)
        if label:
            ax.text(x0 + w / 2.0, yb + hh / 2.0, label, fontsize=fs, color=tc, ha="center", va="center", zorder=4)

    # Probe & emission vertical arrows above top-left of top green layer
    ax.annotate(
        "",
        xy=(x0 + 0.06, 0.732), xytext=(x0 + 0.06, 0.642),
        arrowprops=dict(arrowstyle="-|>", color=theme["up_arrow"], lw=2.3, mutation_scale=11),
        zorder=5,
    )
    ax.annotate(
        "",
        xy=(x0 + 0.19, 0.638), xytext=(x0 + 0.19, 0.728),
        arrowprops=dict(arrowstyle="-|>", color=theme["down_arrow"], lw=2.3, mutation_scale=11),
        zorder=5,
    )
    ax.text(x0 + 0.21, 0.768, "场强映射", fontsize=11.5, color=theme["ink"], ha="center", va="bottom")

    # Right-angle elbow pointer from "插入层" cleanly into the peach insertion layer
    ax.text(0.89, 0.900, "插入层", fontsize=11.5, color=theme["ink"], ha="right", va="bottom")
    px, py = 0.875, 0.880
    iy = 0.515 + 0.016
    ax.plot([px, px], [py, iy], color=theme["accent_arrow"], lw=2.0, solid_capstyle="round", zorder=5)
    ax.annotate(
        "",
        xy=(x0 + w + 0.005, iy), xytext=(px + 0.005, iy),
        arrowprops=dict(arrowstyle="-|>", color=theme["accent_arrow"], lw=2.0, mutation_scale=11),
        zorder=5,
    )


def build_figure() -> plt.Figure:
    theme = _resolve_theme()

    # Exact aspect ratio of original subfigure (1419 x 828, ar = 1.714)
    fig = plt.figure(figsize=(12.0, 7.0), facecolor="#FFFFFF")

    # Left schematic column
    ax_schem = fig.add_axes([0.025, 0.195, 0.195, 0.545])
    _draw_layer_schematic(ax_schem, theme)

    # Bold lowercase panel label tucked just like original
    fig.text(0.036, 0.905, "b", fontsize=17.0, fontweight="bold", ha="left", va="top", color="#111111")

    # 2x3 grid of exact square heatmaps (on figsize 12x7, square means h_frac = w_frac * 12/7)
    w_sq = 0.206
    h_sq = w_sq * (12.0 / 7.0)  # ~0.3531
    x_cols = [0.226, 0.440, 0.654]
    y_rows = [0.512, 0.095]

    titles = [
        "对照组",
        "方案 A",
        "方案 B",
        "方案 C",
        "方案 D",
        "联合方案 C+D\n(协同增强)",
    ]

    fields = _generate_six_fields(n=240)
    norm = Normalize(vmin=0.0, vmax=1.0)

    for idx, field in enumerate(fields):
        row = idx // 3
        col = idx % 3
        ax = fig.add_axes([x_cols[col], y_rows[row], w_sq, h_sq])
        ax.imshow(
            field,
            cmap=theme["cmap"],
            norm=norm,
            origin="lower",
            extent=[0.0, 1.0, 0.0, 1.0],
            interpolation="bilinear",
            aspect="equal",
        )
        # Crisp black dashed ROI rectangle inset symmetrically inside each panel
        roi = Rectangle(
            (0.155, 0.165), 0.690, 0.670,
            fill=False,
            edgecolor="#141414",
            linewidth=2.0,
            linestyle=(0, (6.0, 4.0)),
            zorder=5,
        )
        ax.add_patch(roi)

        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)

        # Centered panel title beneath each heatmap
        y_off = -0.055 if "\n" not in titles[idx] else -0.048
        va_mode = "top"
        ax.text(0.50, y_off, titles[idx], fontsize=12.0, color=theme["ink"], ha="center", va=va_mode, transform=ax.transAxes, linespacing=1.22)

        # Top-left scale bar arrow "1.4 cm"
        if idx == 0:
            ax.annotate(
                "",
                xy=(0.995, 1.045), xytext=(0.005, 1.045),
                xycoords="axes fraction",
                arrowprops=dict(arrowstyle="<->", color=theme["accent_arrow"], lw=1.9, mutation_scale=11),
                clip_on=False,
            )
            ax.text(0.50, 1.078, "1.4 cm", fontsize=11.5, color=theme["ink"], ha="center", va="bottom", transform=ax.transAxes)

    # Tall shared vertical colorbar cleanly to the right of the 2x3 grid
    cb_ax = fig.add_axes([0.896, 0.088, 0.015, 0.722])
    grad = np.linspace(0.0, 1.0, 512)[:, None]
    cb_ax.imshow(grad, aspect="auto", cmap=theme["cmap"], norm=norm, origin="lower", extent=[0, 1, 0, 1])
    cb_ax.set_xticks([])
    cb_ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    cb_ax.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=11.2, color=theme["ink"])
    cb_ax.yaxis.tick_right()
    cb_ax.tick_params(axis="y", length=4.5, width=1.0, pad=5, color=theme["ink"])
    for sp in cb_ax.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(1.1)
        sp.set_color(theme["ink"])

    cb_ax.text(0.50, 1.032, "归一化\n强度", fontsize=12.2, color=theme["ink"], ha="center", va="bottom", transform=cb_ax.transAxes, linespacing=1.18)

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00129.png")
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
