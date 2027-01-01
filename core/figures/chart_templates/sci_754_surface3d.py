# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LightSource, LinearSegmentedColormap, Normalize
from matplotlib.colorbar import ColorbarBase
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
import numpy as np
from scipy.ndimage import gaussian_filter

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


def _build_colormap():
    """构建默认 AFM 暗红棕-金黄-浅奶油色图，并在换色模式下显著切换。"""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        return plt.get_cmap(cmap_name)

    has_palette = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if has_palette:
        pal = get_palette("auto")
        if pal and len(pal) >= 2:
            # 将离散色板扩展为高对比连续色图，确保换色差异充足
            return LinearSegmentedColormap.from_list("nma_theme_cmap", pal, N=256)

    # 精准匹配原图色标（-4.2 nm ~ 7.1 nm），中低段保持深酒红棕，高段过渡琥珀金与浅奶油黄
    stops = [
        (0.000, "#030000"),
        (0.160, "#1A0202"),
        (0.270, "#310304"),
        (0.350, "#460909"),  # -0.4 nm 处深酒红棕
        (0.455, "#5A1811"),  # 0.9 nm 附近深赤红棕
        (0.545, "#744425"),  # 2.0 nm 附近古铜棕
        (0.664, "#AD7F2F"),  # 3.3 nm 处暖琥珀金
        (0.815, "#CEB44B"),  # 5.0 nm 附近明黄铜金
        (0.925, "#E9DF7E"),  # 6.3 nm 附近浅暖黄
        (1.000, "#F4F1B2"),  # 7.1 nm 处奶油浅黄
    ]
    return LinearSegmentedColormap.from_list("afm_mahogany_gold", stops, N=512)


def _generate_surface(n=260, seed=42):
    """合成 3.0 x 3.0 μm 微纳薄膜表面形貌数据（目标 Rq ≈ 0.71 nm）。"""
    rng = np.random.default_rng(seed)
    u = np.linspace(0.0, 3.0, n)
    v = np.linspace(0.0, 3.0, n)
    X, Y = np.meshgrid(u, v)

    # 多尺度颗粒状基底粗糙度（高密度细微深红棕晶粒起伏）
    n_coarse = gaussian_filter(rng.normal(0.0, 1.0, (n, n)), sigma=8.5)
    n_mid = gaussian_filter(rng.normal(0.0, 1.0, (n, n)), sigma=3.0)
    n_fine = gaussian_filter(rng.normal(0.0, 1.0, (n, n)), sigma=1.15)
    n_micro = rng.normal(0.0, 1.0, (n, n))

    def _norm(arr):
        return (arr - arr.mean()) / (arr.std() + 1e-12)

    base = (
        0.15 * _norm(n_coarse)
        + 0.25 * _norm(n_mid)
        + 0.34 * _norm(n_fine)
        + 0.18 * _norm(n_micro)
    )
    granules = np.maximum(0.0, _norm(gaussian_filter(rng.normal(0.0, 1.0, (n, n)), sigma=1.3)) - 0.65)
    base += 0.24 * granules

    # 先将基底控制在较紧凑的暗红棕范围（std ≈ 0.48 nm），再叠加纤细锐利尖峰
    base = _norm(base) * 0.48 - 0.10

    Z = base.copy()
    # 锐利针状尖峰（映射坐标系：左角 (3,0), 右角 (0,3), 前角 (3,3), 后角 (0,0)）
    # (x_p, y_p, height_nm, sigma_um)
    major_peaks = [
        # 后角附近双高纤细尖峰
        (0.38, 0.34, 6.8, 0.022),
        (0.44, 0.40, 6.1, 0.020),
        (0.72, 0.58, 4.4, 0.022),
        (0.28, 0.56, 3.8, 0.019),
        # 前左中显著乳白尖峰
        (2.08, 1.50, 6.9, 0.023),
        (2.00, 1.58, 4.3, 0.019),
        # 右侧簇状高尖峰
        (1.06, 2.36, 6.6, 0.023),
        (1.13, 2.28, 5.2, 0.020),
        (1.20, 2.44, 4.4, 0.019),
        (0.86, 2.12, 3.9, 0.019),
        # 左缘中前侧尖峰
        (2.14, 0.72, 5.4, 0.021),
        (1.62, 0.52, 4.6, 0.020),
        (1.30, 0.90, 4.8, 0.021),
        # 中央区域分布细尖峰
        (1.14, 1.44, 4.3, 0.019),
        (1.40, 1.78, 4.9, 0.020),
        (1.74, 1.24, 3.8, 0.019),
        (1.00, 1.16, 4.1, 0.019),
        (0.90, 1.60, 4.2, 0.019),
        (1.58, 2.06, 3.8, 0.019),
        (0.68, 1.25, 4.2, 0.019),
        (0.82, 0.92, 4.5, 0.020),
        # 前角附近细尖峰
        (2.58, 2.12, 5.3, 0.021),
        (2.40, 2.48, 4.4, 0.020),
        (2.74, 2.58, 3.7, 0.019),
        (2.26, 2.72, 3.6, 0.018),
        (2.46, 1.78, 4.1, 0.019),
        (2.80, 1.88, 3.5, 0.018),
        (1.94, 2.28, 4.6, 0.020),
        (1.78, 2.52, 3.9, 0.019),
    ]
    for px, py, h, sig in major_peaks:
        r2 = (X - px) ** 2 + (Y - py) ** 2
        cone = np.exp(-np.sqrt(r2 + 1e-7) / (sig * 0.95))
        gauss = np.exp(-r2 / (2.0 * (sig * 0.72) ** 2))
        Z += h * (0.44 * cone + 0.56 * gauss)

    # 随机补充中小细针，增强真实微纳颗粒尖锐度
    n_minor = 62
    m_x = rng.uniform(0.14, 2.88, n_minor)
    m_y = rng.uniform(0.14, 2.88, n_minor)
    m_h = rng.uniform(1.4, 3.6, n_minor)
    m_s = rng.uniform(0.015, 0.024, n_minor)
    for px, py, h, sig in zip(m_x, m_y, m_h, m_s):
        r2 = (X - px) ** 2 + (Y - py) ** 2
        Z += h * np.exp(-np.sqrt(r2 + 1e-7) / sig)

    # 控制整体基底深暗酒红且最大峰接近 7.1 nm，同时保持标称 Rq ≈ 0.71 nm
    Z_final = np.clip(Z, -3.8, 7.1)
    rq_disp = 0.71
    return X, Y, Z_final, rq_disp


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _build_colormap()
    vmin, vmax = -4.2, 7.1
    norm = Normalize(vmin=vmin, vmax=vmax)

    X, Y, Z, rq_val = _generate_surface(n=260, seed=42)

    # 按高度着色，并叠加定向微浮雕光照（保持深暗酒红基底与乳白高尖峰反差）
    rgb = cmap(norm(Z))[..., :3]
    ls = LightSource(azdeg=315, altdeg=40)
    shade_intensity = ls.hillshade(Z, vert_exag=0.25, dx=3.0 / 259.0, dy=3.0 / 259.0)
    factor = 0.42 + 0.74 * shade_intensity
    peak_boost = np.clip((Z - 2.4) / 4.7, 0.0, 1.0)
    factor = factor * (1.0 - 0.60 * peak_boost) + 1.08 * (0.60 * peak_boost)
    facecolors = np.clip(rgb * factor[..., None], 0.0, 1.0)

    # 参考图尺寸 1062 x 677 (AR = 1.5687)
    fig = plt.figure(figsize=(10.62, 6.77), dpi=240, facecolor="#FFFFFF")

    # 隐形全画幅锚点，锁定 tight 裁剪后的精确纵横比（AR ≈ 1.569）
    ax_anchor = fig.add_axes([0.002, 0.002, 0.996, 0.996], zorder=0)
    ax_anchor.set_axis_off()
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.plot([0.0, 1.0], [0.0, 1.0], color="#FFFFFF", alpha=0.002, lw=0.2)

    # 三维主轴（紧凑居中于左侧 80% 区域，与原图构图尺寸 1:1 对齐）
    ax = fig.add_axes([-0.015, -0.02, 0.875, 1.07], projection="3d", facecolor="#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    ax.set_proj_type("persp", focal_length=0.58)

    # 绘制 3D 表面（无网格线以呈现致密光滑纳米膜质感）
    ax.plot_surface(
        X,
        Y,
        Z,
        facecolors=facecolors,
        rstride=1,
        cstride=1,
        linewidth=0,
        antialiased=False,
        shade=False,
    )

    # 视角：左角 (3,0)，右角 (0,3)，前角 (3,3)，后角 (0,0)
    ax.set_xlim(0.0, 3.0)
    ax.set_ylim(0.0, 3.0)
    ax.set_zlim(-1.8, 7.6)
    ax.set_box_aspect((1.0, 1.0, 0.35))
    ax.view_init(elev=30, azim=40)

    # 关闭默认 3D 网格/背景板/坐标轴，手动绘制出版级 crisp 边框与刻度
    ax.set_axis_off()

    z_base = -1.15
    # 前左轴：(3.0, 0.0) -> (3.0, 3.0)（刻度标签 3.0, 2.4, 1.8, 1.2, 0.6）
    ax.plot([3.0, 3.0], [0.0, 3.0], [z_base, z_base], color="#111111", lw=0.95, zorder=20)
    # 前右轴：(3.0, 3.0) -> (0.0, 3.0)（刻度标签 0.6, 1.2, 1.8, 2.4, 3.0）
    ax.plot([3.0, 0.0], [3.0, 3.0], [z_base, z_base], color="#111111", lw=0.95, zorder=20)
    # 左侧竖直 Z 轴：(3.0, 0.0, z_base) -> (3.0, 0.0, 7.1)
    ax.plot([3.0, 3.0], [0.0, 0.0], [z_base, 7.1], color="#111111", lw=0.95, zorder=20)

    tick_len = 0.14
    # 前左轴刻度（沿着 +x 方向向外伸出）
    left_ticks = [(0.0, "3.0"), (0.6, "2.4"), (1.2, "1.8"), (1.8, "1.2"), (2.4, "0.6")]
    for yv, lab in left_ticks:
        ax.plot([3.0, 3.0 + tick_len], [yv, yv], [z_base, z_base], color="#111111", lw=0.85, zorder=20)
        ax.text(
            3.0 + 0.37,
            yv,
            z_base - 0.16,
            lab,
            fontsize=15.5,
            color="#111111",
            ha="center",
            va="center",
            zorder=25,
        )

    # 前右轴刻度（沿着 +y 方向向外伸出）
    right_ticks = [(2.4, "0.6"), (1.8, "1.2"), (1.2, "1.8"), (0.6, "2.4"), (0.0, "3.0")]
    for xv, lab in right_ticks:
        ax.plot([xv, xv], [3.0, 3.0 + tick_len], [z_base, z_base], color="#111111", lw=0.85, zorder=20)
        ax.text(
            xv,
            3.0 + 0.39,
            z_base - 0.16,
            lab,
            fontsize=15.5,
            color="#111111",
            ha="center",
            va="center",
            zorder=25,
        )

    # X/Y 轴单位 μm（水平放置，字号与原图匹配）
    ax.text(
        3.0 + 0.80,
        1.55,
        z_base - 0.25,
        "μm",
        fontsize=17.5,
        color="#111111",
        ha="center",
        va="center",
        zorder=25,
    )
    ax.text(
        1.35,
        3.0 + 0.82,
        z_base - 0.25,
        "μm",
        fontsize=17.5,
        color="#111111",
        ha="center",
        va="center",
        zorder=25,
    )

    # 左侧竖直 Z 轴刻度（底角、中点、顶部 7.1 nm）
    z_tick_dx = 0.095
    z_tick_dy = -0.105
    for zv in (z_base, 2.0, 7.1):
        ax.plot(
            [3.0, 3.0 + z_tick_dx],
            [0.0, z_tick_dy],
            [zv, zv],
            color="#111111",
            lw=0.85,
            zorder=20,
        )
    ax.text(
        3.0 + 0.04,
        -0.05,
        7.85,
        "7.1 nm",
        fontsize=16.0,
        color="#111111",
        ha="center",
        va="bottom",
        zorder=25,
    )

    # 顶部脱敏中文标题与均方根粗糙度标注
    fig.text(
        0.415,
        0.915,
        "复合薄膜表面 A",
        fontsize=19.0,
        color="#111111",
        ha="center",
        va="center",
    )
    fig.text(
        0.145,
        0.820,
        rf"$R_q = {rq_val:.2f}\ \mathrm{{nm}}$",
        fontsize=18.0,
        color="#111111",
        ha="center",
        va="center",
    )

    # 右侧独立纤细竖直色条
    cax = fig.add_axes([0.840, 0.082, 0.026, 0.836])
    cb = ColorbarBase(cax, cmap=cmap, norm=norm, orientation="vertical")
    cb.outline.set_linewidth(0.95)
    cb.outline.set_edgecolor("#111111")

    cb_ticks = [-4.2, -0.4, 3.3, 7.1]
    cb.set_ticks(cb_ticks)
    cb.set_ticklabels(["−4.2", "−0.4", "3.3", "7.1"])
    cax.tick_params(
        axis="y",
        which="major",
        direction="in",
        length=4.5,
        width=0.9,
        color="#111111",
        pad=6,
        labelsize=16.5,
        right=True,
        left=False,
    )
    for lbl in cax.get_yticklabels():
        lbl.set_color("#111111")

    # 色条单位 nm 放置在 −0.4 与 3.3 中间右侧
    fig.text(
        0.902,
        0.500,
        "nm",
        fontsize=17.0,
        color="#111111",
        ha="left",
        va="center",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
