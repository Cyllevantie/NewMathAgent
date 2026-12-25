"""
d00630 — 模块富集山脊密度分布图（Nature 风格 1:1 纯代码复刻）
参考原图：lib1_08738_p05_s05.png (574x689, AR=0.833)
所有术语已完成脱敏与精准中文化。
"""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.ticker import FixedLocator
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_colormap():
    """构建连续配色映射：默认严格还原原图红-玫瑰紫-蓝渐变；支持主题换色钩子。"""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        return plt.get_cmap(env_cmap)
    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            return LinearSegmentedColormap.from_list("nma_custom_ridge", pal[:5])
        if len(pal) == 2:
            return LinearSegmentedColormap.from_list("nma_custom_ridge", pal)

    # 原图 ggplot2 Lab 感官渐变采样（P_adj 小=鲜红，中=豆沙紫，大=亮蓝）
    stops = [
        (0.00, "#E41A1C"),
        (0.22, "#CE3E3D"),
        (0.42, "#B35661"),
        (0.58, "#9B6276"),
        (0.76, "#786D93"),
        (1.00, "#1F78B4"),
    ]
    return LinearSegmentedColormap.from_list("ref_ridge_grad", stops)


def _eval_ridge(x: np.ndarray, components: list[tuple[float, float, float]]) -> np.ndarray:
    """由多高斯核参数叠加生成平滑山脊密度曲线。"""
    y = np.zeros_like(x, dtype=float)
    for mu, sigma, amp in components:
        y += amp * np.exp(-0.5 * ((x - mu) / sigma) ** 2)
    # 轻微压平极小尾迹，保持与 ggridges 基线贴合的干净视觉效果
    y[y < 0.003] = 0.0
    return y


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00630.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _build_colormap()
    vmin, vmax = 0.003, 0.047
    norm = Normalize(vmin=vmin, vmax=vmax)

    # 6 个脱敏功能簇群（自下而上对应 y = 0..5）
    ridges = [
        {
            "label": "β 增益信号\n负反馈抑制",
            "p_adj": 0.005,
            "components": [
                (0.72, 0.24, 0.34),
                (1.38, 0.26, 0.96),
                (2.34, 0.23, 0.31),
            ],
        },
        {
            "label": "双节点传感\n响应网络",
            "p_adj": 0.046,
            "components": [
                (-0.34, 0.24, 0.43),
                (0.92, 0.25, 0.42),
                (1.31, 0.24, 0.81),
            ],
        },
        {
            "label": "多阈值触发\n响应网络",
            "p_adj": 0.011,
            "components": [
                (-0.34, 0.23, 0.34),
                (0.92, 0.26, 0.67),
                (1.27, 0.25, 0.64),
            ],
        },
        {
            "label": "β 增益调控信号",
            "p_adj": 0.007,
            "components": [
                (0.51, 0.26, 0.64),
                (1.36, 0.27, 0.72),
                (2.32, 0.24, 0.26),
            ],
        },
        {
            "label": "δ 耦合响应信号",
            "p_adj": 0.029,
            "components": [
                (0.35, 0.25, 0.66),
                (1.39, 0.27, 0.99),
            ],
        },
        {
            "label": "α 级联调控信号",
            "p_adj": 0.004,
            "components": [
                (1.38, 0.24, 1.79),
            ],
        },
    ]

    # 画布尺寸严格匹配参考图 574 x 689 (AR = 0.833)
    fig = plt.figure(figsize=(4.783, 5.742), dpi=240, facecolor="#FFFFFF")

    # 主图区坐标严格对齐原图探测比例
    # left=0.664, right=0.929, bottom=0.183, top=0.888
    ax = fig.add_axes([0.658, 0.182, 0.272, 0.708], facecolor="#FFFFFF")

    x = np.linspace(-1.12, 3.12, 500)
    # 先画高 y（位于后方），后画低 y（位于前方遮挡）
    for i in range(len(ridges) - 1, -1, -1):
        item = ridges[i]
        base = float(i)
        curve = _eval_ridge(x, item["components"])
        fill_color = cmap(norm(item["p_adj"]))
        # 白色底衬避免前山脊半透明或轮廓透出后山脊
        ax.fill_between(
            x,
            base,
            base + curve,
            color="#FFFFFF",
            linewidth=0,
            zorder=2 * (len(ridges) - i),
        )
        ax.fill_between(
            x,
            base,
            base + curve,
            color=fill_color,
            alpha=0.98,
            linewidth=0,
            zorder=2 * (len(ridges) - i) + 0.2,
        )
        ax.plot(
            x,
            base + curve,
            color="#0B0B0B",
            linewidth=1.25,
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=2 * (len(ridges) - i) + 0.4,
        )

    # 坐标范围与刻度（严格对照原图测量：xlim=(-1.32, 3.34), y_base=[0.082..0.757]）
    # 0..5 共 5 个间距对应 0.675 高度 => 整个 y 轴高度 = 5 / 0.675 = 7.407
    # bottom=0.0823 => ymin = -0.0823 * 7.407 = -0.610, ymax = 6.797
    ax.set_xlim(-1.32, 3.34)
    ax.set_ylim(-0.61, 6.80)

    ax.set_xticks([-1, 0, 1, 2, 3])
    ax.set_xticklabels(["−1", "0", "1", "2", "3"], fontsize=10.5, color="#111111")
    ax.set_yticks(np.arange(len(ridges)))
    ax.set_yticklabels(
        [r["label"] for r in ridges],
        fontsize=10.0,
        color="#111111",
        linespacing=1.18,
    )

    ax.tick_params(axis="x", which="major", direction="out", length=4.5, width=0.9, pad=4, color="#111111")
    ax.tick_params(axis="y", which="major", direction="out", length=4.5, width=0.9, pad=6, color="#111111")

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(1.0)

    ax.set_xlabel("特征富集\n得分", fontsize=11.0, color="#111111", labelpad=6, linespacing=1.22)

    # 顶部子图字母标签 f
    fig.text(
        0.070, 0.946, "f",
        fontsize=16.5, fontweight="bold", color="#000000",
        ha="left", va="top",
    )

    # 左上标题块（3行，常规字重，左对齐）
    fig.text(
        0.116, 0.892,
        "系统机制库\n目标特征富集\n青绿特征簇",
        fontsize=10.6, color="#111111",
        ha="left", va="top", linespacing=1.36,
    )

    # 左侧连续色条（位置：left=0.117, width=0.054, bottom=0.492, height=0.228）
    cax = fig.add_axes([0.117, 0.492, 0.054, 0.228])
    grad = np.linspace(vmin, vmax, 256).reshape(256, 1)
    cax.imshow(
        grad,
        aspect="auto",
        cmap=cmap,
        vmin=vmin,
        vmax=vmax,
        origin="upper",
        extent=[0.0, 1.0, vmax, vmin],
    )
    cax.set_xlim(0.0, 1.0)
    cax.set_ylim(vmax, vmin)
    cax.set_xticks([])
    tick_vals = [0.01, 0.02, 0.03, 0.04]
    cax.yaxis.set_major_locator(FixedLocator(tick_vals))
    cax.yaxis.tick_right()
    cax.set_yticklabels([f"{v:.2f}" for v in tick_vals], fontsize=10.0, color="#111111")
    cax.tick_params(axis="y", which="major", length=0, pad=6)

    for spine in cax.spines.values():
        spine.set_visible(False)

    # 复刻原图色条左右两侧的白色短刻度缺口
    for tv in tick_vals:
        cax.plot([0.0, 0.19], [tv, tv], color="#FFFFFF", linewidth=1.1, clip_on=False)
        cax.plot([0.81, 1.0], [tv, tv], color="#FFFFFF", linewidth=1.1, clip_on=False)

    # 色条上方数学标签 P_adj
    cax.text(
        0.0, 1.045, r"$P_{\mathrm{adj}}$",
        transform=cax.transAxes,
        fontsize=10.8, color="#111111",
        ha="left", va="bottom",
    )

    # 保存输出（使用固定画布尺寸保留原图精确留白与纵横比）
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
