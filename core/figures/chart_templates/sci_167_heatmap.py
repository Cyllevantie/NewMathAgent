import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_cmap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = (
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if cmap_env:
        return plt.get_cmap(cmap_env)
    if pal_env:
        pal = get_palette("auto")
        stops = ["#FFFFFF"] + list(pal[:5])
        return LinearSegmentedColormap.from_list("nma_custom_seq", stops)
    return plt.get_cmap("gray_r")


def _luminance(rgba):
    r, g, b = rgba[:3]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def build_data():
    rng = np.random.default_rng(20250167)

    x_min, x_max = -0.2557, -0.1057
    y_min, y_max = -1.5, 1.5
    nx, ny = 220, 340

    x = np.linspace(x_min, x_max, nx)
    y = np.linspace(y_min, y_max, ny)
    xx, yy = np.meshgrid(x, y)

    # 两条共振支路：耦合裂距 J(ε) 随失谐参量近似指数增长，含轻微线性中心偏移
    dx = x + 0.15
    y_center = 0.012 + 0.42 * (x + 0.18)
    half_j = 0.248 + 0.558 * np.exp(12.65 * dx)

    y_up = y_center + half_j
    y_lo = y_center - half_j

    # 随失谐微弱演化的线宽与峰值对比度（贴近原图：上支中深灰、下支炭黑更锐）
    t = (x - x_min) / (x_max - x_min)
    sigma_up = 0.041 + 0.005 * t
    sigma_lo = 0.036 + 0.006 * (1.0 - np.abs(t - 0.55))

    amp_up = 0.228 + 0.038 * t + 0.010 * np.sin(20.0 * t + 0.5)
    amp_lo = 0.325 + 0.072 * t + 0.015 * np.sin(26.0 * t + 1.1)

    # 轻微实验相干扰动与原图特征的微弱外侧平行伴线（二级相干条纹）
    ripple_up = 0.010 * np.sin(30.0 * (x - x_min)) * np.exp(-0.5 * ((yy - y_up[None, :]) / (1.8 * sigma_up[None, :])) ** 2)
    ripple_lo = 0.012 * np.cos(35.0 * (x - x_min)) * np.exp(-0.5 * ((yy - y_lo[None, :]) / (1.8 * sigma_lo[None, :])) ** 2)

    band_up = amp_up[None, :] * np.exp(-0.5 * ((yy - y_up[None, :]) / sigma_up[None, :]) ** 2)
    band_lo = amp_lo[None, :] * np.exp(-0.5 * ((yy - y_lo[None, :]) / sigma_lo[None, :]) ** 2)

    # 主带外侧极细弱平行干涉伴条纹（与原图右上/右下微弱双线纹理一致）
    sat_offset = 0.145 + 0.025 * t
    sat_up = (0.022 + 0.020 * t) * np.exp(-0.5 * ((yy - (y_up + sat_offset)[None, :]) / 0.036) ** 2)
    sat_lo = (0.020 + 0.022 * t) * np.exp(-0.5 * ((yy - (y_lo - sat_offset)[None, :]) / 0.034) ** 2)

    halo_up = 0.028 * np.exp(-0.5 * ((yy - y_up[None, :]) / (2.0 * sigma_up[None, :])) ** 2)
    halo_lo = 0.028 * np.exp(-0.5 * ((yy - y_lo[None, :]) / (1.9 * sigma_lo[None, :])) ** 2)

    # 背景底噪：干净细腻的实验底纹 + 极弱垂直扫描条纹
    raw_noise = rng.normal(0.0, 1.0, size=(ny, nx))
    mottle = gaussian_filter(raw_noise, sigma=(1.9, 2.3))
    mottle = mottle / (mottle.std() + 1e-12) * 0.0038

    fine_noise = gaussian_filter(rng.normal(0.0, 1.0, size=(ny, nx)), sigma=(0.8, 1.0))
    fine_noise = fine_noise / (fine_noise.std() + 1e-12) * 0.0022

    col_drift = gaussian_filter(rng.normal(0.0, 1.0, size=nx), sigma=1.4)
    col_drift = col_drift / (col_drift.std() + 1e-12) * 0.0020

    row_drift = gaussian_filter(rng.normal(0.0, 1.0, size=ny), sigma=2.2)
    row_drift = row_drift / (row_drift.std() + 1e-12) * 0.0018

    # 极弱干涉斜条纹底纹
    fringe = 0.0022 * np.sin(2.0 * np.pi * (yy * 1.75 - xx * 10.5))

    z = (
        0.0140
        + band_up
        + band_lo
        + sat_up
        + sat_lo
        + halo_up
        + halo_lo
        + ripple_up
        + ripple_lo
        + mottle
        + fine_noise
        + col_drift[None, :]
        + row_drift[:, None]
        + fringe
    )

    z = gaussian_filter(z, sigma=(0.45, 0.55))
    z = np.clip(z, 0.0, 0.438)

    return x_min, x_max, y_min, y_max, z


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _resolve_cmap()
    vmin, vmax = 0.0, 0.438
    bg_lum = _luminance(cmap(0.035))
    fg_annot = "#FFFFFF" if bg_lum < 0.48 else "#000000"

    x_min, x_max, y_min, y_max, z = build_data()

    # 严格复刻原图 761×894 (ar = 0.851) 布局比例
    fig = plt.figure(figsize=(5.6, 5.6 / 0.851), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.189, 0.149, 0.590, 0.776])
    cax = fig.add_axes([0.803, 0.343, 0.027, 0.389])

    im = ax.imshow(
        z,
        origin="lower",
        extent=[x_min, x_max, y_min, y_max],
        aspect="auto",
        cmap=cmap,
        vmin=vmin,
        vmax=vmax,
        interpolation="bilinear",
    )

    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)

    ax.set_xticks([-0.25, -0.20, -0.15])
    ax.set_xticklabels(["−0.25", "−0.20", "−0.15"], fontsize=10.5, color="#000000")
    ax.set_yticks([-1, 0, 1])
    ax.set_yticklabels(["−1", "0", "1"], fontsize=10.5, color="#000000")

    ax.tick_params(axis="both", which="major", direction="out", length=4.8, width=0.85, color="#000000", pad=4.5)
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(0.85)
        spine.set_color("#000000")

    ax.set_xlabel(r"失谐参量 $\varepsilon$ (V)", fontsize=11.0, color="#000000", labelpad=8)
    ax.set_ylabel("谐振频率 + 38,710 (MHz)", fontsize=11.0, color="#000000", labelpad=8)

    # 图内标注（严格脱敏中文化，保持原图字重与居中排版）
    ax.text(
        -0.197,
        0.99,
        "受控上支\n" + r"$s_1 = \uparrow$",
        ha="center",
        va="center",
        fontsize=10.8,
        color=fg_annot,
        linespacing=1.35,
    )
    ax.text(
        -0.197,
        -0.93,
        "受控下支\n" + r"$s_1 = \downarrow$",
        ha="center",
        va="center",
        fontsize=10.8,
        color=fg_annot,
        linespacing=1.35,
    )
    ax.text(
        -0.197,
        0.05,
        r"耦合裂距 $J$",
        ha="center",
        va="center",
        fontsize=10.8,
        color=fg_annot,
    )

    # 双向裂距指示箭头（位于 x = -0.1556，精确衔接上下两支内沿）
    ax.annotate(
        "",
        xy=(-0.1556, 0.728),
        xytext=(-0.1556, -0.688),
        arrowprops=dict(
            arrowstyle="<|-|>",
            color=fg_annot,
            lw=1.1,
            mutation_scale=11.5,
            shrinkA=0,
            shrinkB=0,
        ),
    )

    # 右侧窄色条（刻度 0, 0.2[无字], 0.4，与原图 1:1 对应）
    cbar = fig.colorbar(im, cax=cax, orientation="vertical")
    cbar.set_ticks([0.0, 0.2, 0.4])
    cbar.set_ticklabels(["0", "", "0.4"])
    cbar.ax.tick_params(axis="y", direction="out", length=5.0, width=0.85, color="#000000", pad=4.0, labelsize=10.5)
    for spine in cbar.ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(0.85)
        spine.set_color("#000000")
    cbar.set_label(r"响应概率 $P(s_2 = \uparrow)$", fontsize=10.8, color="#000000", labelpad=8)

    # 顶刊子图编号 c
    fig.text(0.072, 0.935, "c", fontsize=15.0, fontweight="bold", color="#000000", ha="left", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
