# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Arc, FancyArrowPatch, Circle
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


def _build_cmap_and_colors():
    """返回连续色图以及布洛赫球箭头/轮廓配色，兼容环境变量换色。"""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    # 默认严格复刻参考图配色（含提取色块）
    default_cmap = LinearSegmentedColormap.from_list(
        "nature_wigner_ref",
        [
            (0.00, "#0A3A5C"),
            (0.16, "#1F6FA3"),
            (0.32, "#6AAED0"),
            (0.45, "#CFE2EC"),
            (0.50, "#F0EDEA"),
            (0.56, "#F5D5C5"),
            (0.70, "#EB9A86"),
            (0.85, "#BC353A"),
            (1.00, "#6E0B14"),
        ],
        N=256,
    )
    sphere_color = "#9A9A9B"
    arrow_x_color = "#6870A3"   # 纵向 X 轴反转箭头（蓝紫）
    arrow_z_color = "#C8282C"   # 横向 Z 轴相位箭头（绯红）

    if pal_env or cust_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            arrow_x_color = pal[0]
            arrow_z_color = pal[1]
            sphere_color = pal[2] if len(pal) >= 3 else "#7A828A"
            if not cmap_env:
                cmap = LinearSegmentedColormap.from_list(
                    "theme_div_wigner",
                    [pal[0], "#F0EDEA", pal[1]],
                    N=256,
                )
                return cmap, sphere_color, arrow_x_color, arrow_z_color

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        if not (pal_env or cust_env):
            arrow_x_color = cmap(0.18)
            arrow_z_color = cmap(0.82)
        return cmap, sphere_color, arrow_x_color, arrow_z_color

    return default_cmap, sphere_color, arrow_x_color, arrow_z_color


def _wigner_parity(x_grid, y_grid, state, alpha0=1.95, fringe_vis=0.68, noise_std=0.048, seed=723):
    """计算四组相干态/叠加态的归一化 Wigner 准概率（奇偶值 P ∈ [-1, 1]）。"""
    rng = np.random.default_rng(seed)
    g_pos = np.exp(-2.0 * ((x_grid - alpha0) ** 2 + y_grid ** 2))
    g_neg = np.exp(-2.0 * ((x_grid + alpha0) ** 2 + y_grid ** 2))
    g_mid = np.exp(-2.0 * (x_grid ** 2 + y_grid ** 2))
    # 匹配参考图的条纹间距（y≈±0.46 第一旁瓣，y≈±0.92 第二旁瓣）
    cos_term = np.cos(6.85 * y_grid)
    norm_exp = np.exp(-2.0 * alpha0 ** 2)

    if state == "0":
        data = g_pos
    elif state == "1":
        data = g_neg
    elif state == "+":
        # 同相叠加：中心为正条纹，两侧为负条纹
        data = (0.52 * (g_pos + g_neg) + fringe_vis * g_mid * cos_term) / (1.0 + norm_exp)
    elif state == "-":
        # 反相叠加：中心为负条纹，两侧为正条纹
        data = (0.52 * (g_pos + g_neg) - fringe_vis * g_mid * cos_term) / (1.0 - norm_exp)
    else:
        raise ValueError(f"Unknown state: {state}")

    # 模拟实验层析采集像素噪声
    noise = rng.normal(0.0, noise_std, size=data.shape)
    return np.clip(data + noise, -1.0, 1.0)


def _style_wigner_ax(ax, show_labels=False):
    ax.set_xlim(-4.0, 4.0)
    ax.set_ylim(-1.25, 1.25)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xticks([-3, 0, 3])
    ax.set_yticks([-1, 0, 1])
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=3.0,
        width=0.8,
        colors="#2B2B2D",
        pad=3.0,
        labelsize=9.5,
    )
    if not show_labels:
        ax.set_xticklabels([])
        ax.set_yticklabels([])
    for spine in ax.spines.values():
        spine.set_linewidth(0.85)
        spine.set_color("#2B2B2D")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, sphere_color, arrow_x_color, arrow_z_color = _build_cmap_and_colors()

    # 画布尺寸严格匹配参考图纵横比 749/605 = 1.238
    fig_w, fig_h = 6.20, 5.00
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # 隐形全画幅锚点，锁定 tight 裁剪后的纵横比
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.plot([0.002, 0.998], [0.002, 0.998], linestyle="none", marker=".", markersize=0.5, color="#FFFFFF", alpha=0.01)
    ax_anchor.axis("off")

    # 左上角面板序号（保持简洁出版级风格）
    fig.text(0.055, 0.922, "e", fontsize=17.5, fontweight="bold", color="#1A1A1A", ha="left", va="top")

    # 相空间像素网格（匹配原图实验层析像素感）
    nx, ny = 56, 20
    x_edges = np.linspace(-4.0, 4.0, nx + 1)
    y_edges = np.linspace(-1.25, 1.25, ny + 1)
    xc = 0.5 * (x_edges[:-1] + x_edges[1:])
    yc = 0.5 * (y_edges[:-1] + y_edges[1:])
    X, Y = np.meshgrid(xc, yc)

    # 中心布洛赫球坐标与半径（在 figure 归一化坐标系中等比绘制）
    cx, cy = 0.500, 0.532
    rx = 0.156
    ry = rx * (fig_w / fig_h)  # 保证正圆

    ax_sph = fig.add_axes([cx - rx * 1.08, cy - ry * 1.08, 2.16 * rx, 2.16 * ry])
    ax_sph.set_xlim(-1.08, 1.08)
    ax_sph.set_ylim(-1.08, 1.08)
    ax_sph.set_aspect("equal")
    ax_sph.axis("off")

    # 赤道椭圆（完整平滑灰线，匹配参考图扁平视角）
    eq_h = 0.26
    eq_back = Arc((0.0, 0.0), width=2.0, height=eq_h, angle=0.0, theta1=0.0, theta2=180.0,
                  color=sphere_color, linewidth=2.1, capstyle="round", zorder=2)
    eq_front = Arc((0.0, 0.0), width=2.0, height=eq_h, angle=0.0, theta1=180.0, theta2=360.0,
                   color=sphere_color, linewidth=2.1, capstyle="round", zorder=4)
    ax_sph.add_patch(eq_back)
    ax_sph.add_patch(eq_front)

    # 外球轮廓圆
    outer = Circle((0.0, 0.0), radius=1.0, facecolor="none", edgecolor=sphere_color, linewidth=2.3, zorder=5)
    ax_sph.add_patch(outer)

    # 纵向弯曲双箭头（对应 X 翻转操作）
    arrow_x = FancyArrowPatch(
        (0.0, -0.82), (0.0, 0.82),
        connectionstyle="arc3,rad=-0.10",
        arrowstyle="-|>,head_length=5.5,head_width=2.6",
        color=arrow_x_color,
        linewidth=1.55,
        zorder=3,
    )
    ax_sph.add_patch(arrow_x)
    arrow_x_rev = FancyArrowPatch(
        (0.0, 0.82), (0.0, -0.82),
        connectionstyle="arc3,rad=0.10",
        arrowstyle="-|>,head_length=5.5,head_width=2.6",
        color=arrow_x_color,
        linewidth=1.55,
        zorder=3,
    )
    ax_sph.add_patch(arrow_x_rev)

    # 横向赤道弯曲双箭头（对应 Z 相位翻转操作，置于蓝箭头上方）
    arrow_z = FancyArrowPatch(
        (-0.92, 0.025), (0.92, 0.025),
        connectionstyle="arc3,rad=0.085",
        arrowstyle="-|>,head_length=5.5,head_width=2.6",
        color=arrow_z_color,
        linewidth=1.55,
        zorder=6,
    )
    ax_sph.add_patch(arrow_z)
    arrow_z_rev = FancyArrowPatch(
        (0.92, 0.025), (-0.92, 0.025),
        connectionstyle="arc3,rad=-0.085",
        arrowstyle="-|>,head_length=5.5,head_width=2.6",
        color=arrow_z_color,
        linewidth=1.55,
        zorder=6,
    )
    ax_sph.add_patch(arrow_z_rev)

    # 球内操作轴标记 X / Z
    ax_sph.text(-0.42, 0.44, r"$X$", fontsize=15.0, color="#1D1D1F", ha="center", va="center", zorder=7)
    ax_sph.text(-0.47, -0.40, r"$Z$", fontsize=15.0, color="#1D1D1F", ha="center", va="center", zorder=7)

    # 四个 Wigner 准概率图统一尺寸（数据长宽比 8.0 / 2.5 = 3.20）
    hm_w = 0.258
    hm_h = hm_w * (fig_w / fig_h) / 3.20  # 0.09998

    # 面板几何位置（左右对称，垂直以球赤道对齐）
    positions = {
        "0": (cx - hm_w / 2.0, cy + ry + 0.032, hm_w, hm_h),
        "1": (cx - hm_w / 2.0, cy - ry - 0.082 - hm_h, hm_w, hm_h),
        "-": (cx - rx - 0.025 - hm_w, cy - hm_h / 2.0, hm_w, hm_h),
        "+": (cx + rx + 0.025, cy - hm_h / 2.0, hm_w, hm_h),
    }

    titles = {
        "0": r"基态 $|0\rangle \simeq |\alpha\rangle$",
        "1": r"基态 $|1\rangle \simeq |-\alpha\rangle$",
        "-": r"反相态 $|-\rangle \propto |\alpha\rangle - |-\alpha\rangle$",
        "+": r"同相态 $|+\rangle \propto |\alpha\rangle + |-\alpha\rangle$",
    }

    seeds = {"0": 7231, "1": 7232, "-": 7233, "+": 7234}
    im_ref = None

    for key in ("0", "1", "-", "+"):
        ax = fig.add_axes(positions[key])
        data = _wigner_parity(X, Y, key, seed=seeds[key])
        im = ax.imshow(
            data,
            extent=[-4.0, 4.0, -1.25, 1.25],
            origin="lower",
            cmap=cmap,
            vmin=-1.0,
            vmax=1.0,
            interpolation="nearest",
            aspect="equal",
        )
        if key == "1":
            im_ref = im
        _style_wigner_ax(ax, show_labels=(key == "1"))

        if key == "1":
            ax.set_xlabel(r"实部 $\mathrm{Re}(\alpha)$", fontsize=10.5, color="#1D1D1F", labelpad=4.0)
            ax.set_ylabel(r"虚部 $\mathrm{Im}(\alpha)$", fontsize=10.5, color="#1D1D1F", labelpad=4.0)

        ax.set_title(titles[key], fontsize=11.0, color="#1A1A1A", pad=7.0)

    # 底部色条（紧邻基态 |1⟩ 右侧，高度与热图完全一致）
    x1, y1, w1, h1 = positions["1"]
    cax = fig.add_axes([x1 + w1 + 0.017, y1, 0.0135, h1])
    cbar = fig.colorbar(im_ref, cax=cax, orientation="vertical")
    cbar.set_ticks([-1, 0, 1])
    cbar.set_ticklabels(["−1", "0", "1"])
    cbar.ax.tick_params(length=2.8, width=0.8, labelsize=9.5, pad=3.0, colors="#2B2B2D")
    cbar.outline.set_linewidth(0.85)
    cbar.outline.set_edgecolor("#2B2B2D")
    cax.set_title(r"准概率 $P$", fontsize=9.5, color="#1D1D1F", pad=5.5, x=1.25, ha="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
