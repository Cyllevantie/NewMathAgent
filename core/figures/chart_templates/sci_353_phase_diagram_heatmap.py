# -*- coding: utf-8 -*-
"""
d00353: 温度-压力相图与超导区域 (Nature 1:1 复刻)
Reference: lib1_03829_p01.png (1431x1087, ar=1.316)
"""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch
from matplotlib.ticker import MultipleLocator
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb01(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=float)


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # 检测是否处于主题换色模式
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_discrete = bool(pal_env or custom_env)
    recolor_cmap = bool(cmap_env)

    # 配色方案
    if recolor_discrete:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
        c_tc = pal[0]
        c_tcz = pal[2] if len(pal) > 2 else pal[1]
        c_tn = pal[1]
        c_band = pal[3] if len(pal) > 3 else "#B0BEC5"
        c_sdw_base = _hex_to_rgb01(pal[4] if len(pal) > 4 else pal[0])
        c_band_alpha = 0.42
    else:
        c_tc = "#F40000"        # 超导转变温度主红
        c_tcz = "#AD5CF8"       # 零电阻温度紫
        c_tn = "#66B5FF"        # 磁有序转变温度天蓝
        c_band = "#D8E0E8"      # 结构相变区蓝灰 (匹配 swatch #DDE5EB)
        c_sdw_base = _hex_to_rgb01("#EDC7F6")
        c_band_alpha = 0.92

    if recolor_cmap:
        active_cmap = plt.get_cmap(cmap_env)
    else:
        active_cmap = None

    # ------------------------------------------------------------------
    # 画布与坐标轴设置 (原图 1431x1087, ar=1.316)
    # ------------------------------------------------------------------
    fig = plt.figure(figsize=(7.2, 5.47), facecolor="#FFFFFF")
    ax = fig.add_axes([0.122, 0.124, 0.826, 0.784])
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0, 70)
    ax.set_ylim(0, 150)

    # ------------------------------------------------------------------
    # 背景渐变区域构建 (高分辨率平滑栅格)
    # ------------------------------------------------------------------
    nx, ny = 560, 480
    p_grid = np.linspace(0, 70, nx)
    t_grid = np.linspace(0, 150, ny)
    P, T = np.meshgrid(p_grid, t_grid)

    # 1) 奇异金属相 (P > 16.7, 随温度和压力柔和渐变的浅青色背景)
    metal_rgba = np.zeros((ny, nx, 4), dtype=float)
    if active_cmap is not None:
        # 换色模式下对连续场施加明显色图渐变，确保主题差异显著
        field = np.clip(0.55 * (P / 70.0) + 0.45 * (T / 150.0), 0.0, 1.0)
        mapped = active_cmap(field)
        mask_right = P >= 16.7
        metal_rgba[..., :3] = mapped[..., :3]
        metal_rgba[..., 3] = np.where(mask_right, 0.36 + 0.22 * (T / 150.0), 0.0)
    else:
        # 原图极其克制的淡青-白渐变 (右上最清澈淡青 #E1F9FB)
        frac_p = np.clip((P - 10.0) / 60.0, 0.0, 1.0)
        frac_t = np.clip(T / 150.0, 0.0, 1.0)
        intensity = np.clip(0.28 * frac_p + 0.72 * frac_t, 0.0, 1.0)
        # 在 P<16.7 左侧基本纯白，P>=16.7 呈现柔和淡青
        smooth_step = np.clip((P - 16.0) / 2.0, 0.0, 1.0)
        cyan_col = _hex_to_rgb01("#DCF8FA")
        metal_rgba[..., :3] = cyan_col
        metal_rgba[..., 3] = smooth_step * (0.12 + 0.68 * intensity)

    ax.imshow(
        metal_rgba,
        origin="lower",
        extent=[0, 70, 0, 150],
        aspect="auto",
        zorder=0.5,
        interpolation="bilinear",
    )

    # 2) 体超导相穹顶区域 (右下黄绿柔和渐变)
    # 平滑上边界曲线 T_sc_dome(P)
    dome_pts_p = np.array([7.5, 11.5, 16.7, 23.0, 30.0, 38.0, 46.0, 54.0, 62.0, 70.0])
    dome_pts_t = np.array([0.0, 4.0, 9.5, 13.5, 16.5, 20.5, 24.5, 27.5, 29.8, 31.2])
    t_dome = np.interp(P, dome_pts_p, dome_pts_t)
    sc_rgba = np.zeros((ny, nx, 4), dtype=float)
    # 边界柔和羽化
    in_dome = np.clip((t_dome - T) / 4.0 + 0.45, 0.0, 1.0)
    sc_strength = np.clip((P - 10.0) / 60.0, 0.0, 1.0) ** 1.35
    depth = np.clip((t_dome - T) / np.maximum(t_dome, 1.0), 0.0, 1.0)
    if active_cmap is not None:
        sc_field = np.clip(0.15 + 0.75 * sc_strength * (0.4 + 0.6 * depth), 0.0, 1.0)
        sc_mapped = active_cmap(1.0 - sc_field)
        sc_rgba[..., :3] = sc_mapped[..., :3]
        sc_rgba[..., 3] = in_dome * (0.25 + 0.55 * sc_strength)
    else:
        # 从极浅奶油黄过渡至右下明亮柔嫩黄绿 (#E3EE62)
        c_light = _hex_to_rgb01("#FAFCE2")
        c_rich = _hex_to_rgb01("#E3EE60")
        blend = np.clip(0.20 * sc_strength + 0.80 * (sc_strength * depth), 0.0, 1.0)
        for ch in range(3):
            sc_rgba[..., ch] = c_light[ch] * (1.0 - blend) + c_rich[ch] * blend
        sc_rgba[..., 3] = in_dome * np.clip(0.10 + 0.84 * (sc_strength ** 0.92), 0.0, 0.92)

    ax.imshow(
        sc_rgba,
        origin="lower",
        extent=[0, 70, 0, 150],
        aspect="auto",
        zorder=1.0,
        interpolation="bilinear",
    )

    # 3) 左侧自旋密度波 (SDW) 楔形渐变区
    wedge_verts = [(0.0, 0.0), (7.6, 0.0), (0.65, 150.0), (0.0, 150.0), (0.0, 0.0)]
    wedge_patch = PathPatch(MplPath(wedge_verts), facecolor="none", edgecolor="none", transform=ax.transData)
    ax.add_patch(wedge_patch)

    sdw_rgba = np.zeros((ny, nx, 4), dtype=float)
    # 沿 x 从左向右柔和衰减，沿 y 略微变浅
    p_edge = 7.6 - (6.95 / 150.0) * T
    dist_frac = np.clip(P / np.maximum(p_edge, 0.2), 0.0, 1.0)
    if active_cmap is not None:
        sdw_field = np.clip(0.85 - 0.65 * dist_frac, 0.0, 1.0)
        sdw_rgba[..., :3] = active_cmap(sdw_field)[..., :3]
        sdw_rgba[..., 3] = 0.58 * (1.0 - 0.55 * dist_frac)
    else:
        sdw_rgba[..., :3] = c_sdw_base
        sdw_rgba[..., 3] = (0.58 - 0.14 * (T / 150.0)) * (1.0 - 0.72 * (dist_frac ** 1.25))

    im_sdw = ax.imshow(
        sdw_rgba,
        origin="lower",
        extent=[0, 70, 0, 150],
        aspect="auto",
        zorder=1.2,
        interpolation="bilinear",
    )
    im_sdw.set_clip_path(wedge_patch)

    # 4) P2_1/a ↔ I4/mmm 结构相变垂直过渡带
    ax.axvspan(11.7, 16.7, color=c_band, alpha=c_band_alpha, linewidth=0, zorder=1.8)

    # ------------------------------------------------------------------
    # 实验数据点 (严格按原图坐标精准录入)
    # ------------------------------------------------------------------
    # (1) T_N 活塞圆筒腔: 黑边天蓝实心菱形 + 黑色十字
    tn_piston = np.array([
        [0.20, 135.2],
        [0.35, 131.5],
        [0.55, 128.5],
        [0.95, 127.0],
        [1.20, 121.0],
        [1.60, 118.5],
        [1.85, 113.5],
    ])
    ax.scatter(
        tn_piston[:, 0], tn_piston[:, 1],
        s=58, marker="D", facecolor=c_tn, edgecolor="#111111", linewidth=0.95, zorder=6
    )
    ax.scatter(
        tn_piston[:, 0], tn_piston[:, 1],
        s=36, marker="+", color="#111111", linewidth=0.9, zorder=7
    )

    # (2) T_N He压腔 S3: 空心天蓝菱形 + 天蓝十字
    tn_he_s3 = np.array([[3.0, 77.0]])
    ax.scatter(
        tn_he_s3[:, 0], tn_he_s3[:, 1],
        s=66, marker="D", facecolor="none", edgecolor=c_tn, linewidth=1.05, zorder=6
    )
    ax.scatter(
        tn_he_s3[:, 0], tn_he_s3[:, 1],
        s=58, marker="+", color=c_tn, linewidth=1.0, zorder=7
    )

    # (3) T_c KBr压腔 S1 (空心红圆)
    tc_kbr_s1_open = np.array([
        [2.10, 3.0],
        [4.60, 10.0],
        [6.70, 16.8],
        [9.60, 19.8],
        [13.00, 20.1],
        [16.70, 20.6],
        [24.60, 19.7],
        [38.60, 123.5],
    ])
    ax.scatter(
        tc_kbr_s1_open[:, 0], tc_kbr_s1_open[:, 1],
        s=66, marker="o", facecolor="#FFFFFF", edgecolor=c_tc, linewidth=1.0, zorder=5
    )

    # (4) T_c KBr压腔 S2 (空心红六边形)
    tc_kbr_s2_open = np.array([
        [2.30, 3.1],
        [4.60, 3.3],
        [38.60, 114.0],
    ])
    ax.scatter(
        tc_kbr_s2_open[:, 0], tc_kbr_s2_open[:, 1],
        s=76, marker="h", facecolor="#FFFFFF", edgecolor=c_tc, linewidth=1.0, zorder=4.8
    )

    # (5) T_c KBr压腔 S1 (实心红圆)
    tc_kbr_s1 = np.array([
        [38.0, 24.5],
        [48.0, 27.6],
        [57.0, 27.5],
    ])
    ax.scatter(
        tc_kbr_s1[:, 0], tc_kbr_s1[:, 1],
        s=66, marker="o", facecolor=c_tc, edgecolor=c_tc, linewidth=0.5, zorder=5.4
    )

    # (6) T_c KBr压腔 S2 (实心红六边形)
    tc_kbr_s2 = np.array([
        [52.6, 28.4],
        [57.0, 28.4],
        [61.0, 28.4],
        [69.0, 30.1],
    ])
    ax.scatter(
        tc_kbr_s2[:, 0], tc_kbr_s2[:, 1],
        s=78, marker="h", facecolor=c_tc, edgecolor=c_tc, linewidth=0.5, zorder=5.5
    )

    # (7) T_c He压腔 S3 (实心红上三角)
    tc_he_s3 = np.array([
        [15.5, 4.8],
        [23.0, 13.0],
        [28.0, 15.0],
        [35.0, 17.0],
        [43.0, 21.0],
        [48.0, 23.8],
        [53.0, 27.8],
        [57.0, 29.6],
        [63.0, 30.5],
    ])
    ax.scatter(
        tc_he_s3[:, 0], tc_he_s3[:, 1],
        s=78, marker="^", facecolor=c_tc, edgecolor=c_tc, linewidth=0.5, zorder=5.6
    )

    # (8) T_c He压腔 S4 (实心红方块)
    tc_he_s4 = np.array([
        [20.0, 10.6],
        [25.0, 11.2],
        [30.0, 10.0],
        [35.0, 13.4],
        [40.0, 17.8],
        [45.0, 21.0],
        [50.0, 23.0],
        [55.0, 24.8],
        [60.0, 26.4],
        [65.0, 28.0],
        [70.0, 29.3],
    ])
    ax.scatter(
        tc_he_s4[:, 0], tc_he_s4[:, 1],
        s=58, marker="s", facecolor=c_tc, edgecolor=c_tc, linewidth=0.5, zorder=5.3
    )

    # (9) T_c^zero He压腔 S3 (实心紫下三角)
    tcz_he_s3 = np.array([
        [43.0, 3.2],
        [48.0, 3.8],
        [53.0, 6.2],
        [57.0, 7.2],
        [63.0, 7.8],
    ])
    ax.scatter(
        tcz_he_s3[:, 0], tcz_he_s3[:, 1],
        s=76, marker="v", facecolor=c_tcz, edgecolor=c_tcz, linewidth=0.5, zorder=5.5
    )

    # (10) T_c^zero He压腔 S4 (实心紫五边形)
    tcz_he_s4 = np.array([
        [45.0, 3.0],
        [50.0, 4.8],
        [55.0, 7.9],
        [60.0, 9.8],
        [65.0, 10.3],
        [70.0, 11.2],
    ])
    ax.scatter(
        tcz_he_s4[:, 0], tcz_he_s4[:, 1],
        s=78, marker="p", facecolor=c_tcz, edgecolor=c_tcz, linewidth=0.5, zorder=5.5
    )

    # ------------------------------------------------------------------
    # 区域文本标注 (精准中文化，保留晶体空间群标准符号)
    # ------------------------------------------------------------------
    ax.text(6.2, 138.0, r"$P2_1/a$", fontsize=11.0, ha="center", va="center", color="#111111", zorder=8)
    ax.text(26.2, 138.0, r"$I4/mmm$", fontsize=11.0, ha="center", va="center", color="#111111", zorder=8)
    ax.text(2.85, 37.5, "自旋\n密度波", fontsize=8.4, ha="center", va="center", color="#111111",
            linespacing=1.18, zorder=8)
    ax.text(56.5, 45.8, "奇异金属相", fontsize=11.0, ha="center", va="center", color="#111111", zorder=8)
    ax.text(53.5, 15.5, "体超导相", fontsize=11.0, ha="center", va="center", color="#111111", zorder=8)

    # ------------------------------------------------------------------
    # 右上三列对齐自定义图例 (复刻 Nature 原生排版)
    # ------------------------------------------------------------------
    legend_rows = [
        ("^", c_tc, c_tc, 78, None, r"$T_{\mathrm{c}}$", "He 压腔 S3"),
        ("s", c_tc, c_tc, 56, None, r"$T_{\mathrm{c}}$", "He 压腔 S4"),
        ("o", c_tc, c_tc, 64, None, r"$T_{\mathrm{c}}$", "KBr 压腔 S1"),
        ("h", c_tc, c_tc, 76, None, r"$T_{\mathrm{c}}$", "KBr 压腔 S2"),
        ("v", c_tcz, c_tcz, 74, None, r"$T_{\mathrm{c}}^{\mathrm{zero}}$", "He 压腔 S3"),
        ("p", c_tcz, c_tcz, 76, None, r"$T_{\mathrm{c}}^{\mathrm{zero}}$", "He 压腔 S4"),
        ("D", c_tn, "#111111", 56, "#111111", r"$T_{\mathrm{N}}$", "活塞圆筒腔"),
        ("D", "none", c_tn, 62, c_tn, r"$T_{\mathrm{N}}$", "He 压腔 S3"),
    ]
    y_positions = np.linspace(142.2, 74.8, len(legend_rows))
    px_sym, px_sym_lbl, px_desc = 43.3, 45.3, 50.8

    for y, (mk, fc, ec, sz, cross_c, metric_lbl, desc_lbl) in zip(y_positions, legend_rows):
        ax.scatter(
            [px_sym], [y],
            s=sz, marker=mk, facecolor=fc, edgecolor=ec,
            linewidth=0.95 if fc != ec else 0.5, zorder=9
        )
        if cross_c is not None:
            ax.scatter(
                [px_sym], [y],
                s=36 if cross_c == "#111111" else 54,
                marker="+", color=cross_c, linewidth=0.95, zorder=10
            )
        ax.text(px_sym_lbl, y, metric_lbl, fontsize=10.0, ha="left", va="center", color="#111111", zorder=9)
        ax.text(px_desc, y, desc_lbl, fontsize=9.8, ha="left", va="center", color="#111111", zorder=9)

    # ------------------------------------------------------------------
    # 坐标轴刻度、标签与边框样式
    # ------------------------------------------------------------------
    ax.xaxis.set_major_locator(MultipleLocator(10))
    ax.xaxis.set_minor_locator(MultipleLocator(5))
    ax.yaxis.set_major_locator(MultipleLocator(30))
    ax.yaxis.set_minor_locator(MultipleLocator(15))

    ax.tick_params(axis="both", which="major", direction="in", length=5.5, width=1.0,
                   top=False, right=False, labelsize=10.0, pad=5, colors="#111111")
    ax.tick_params(axis="both", which="minor", direction="in", length=3.0, width=0.85,
                   top=False, right=False, colors="#111111")

    ax.set_xlabel(r"压力 $P$ (GPa)", fontsize=10.8, labelpad=6, color="#111111")
    ax.set_ylabel(r"温度 $T$ (K)", fontsize=10.8, labelpad=6, color="#111111")

    for spine in ("top", "bottom", "left", "right"):
        ax.spines[spine].set_linewidth(1.0)
        ax.spines[spine].set_color("#111111")

    # 子图标注 a
    fig.text(0.052, 0.946, "a", fontsize=13.5, fontweight="bold", ha="left", va="top", color="#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
