"""1:1 像素级复刻 Nature 顶刊相图：高压多区相态演化相图与相界判定 (data 轨道).

支持 NewMathAgent 实时换色环境变量：
- 默认使用原图精确采样的 HEX 调色板；
- 当设置 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS 时自动切换至 get_palette("auto")；
- 当设置 NMA_FIG_CMAP 时自动切换至 get_colormap() 派生相区渐变色。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

# 兼容导入 NewMathAgent 配色工具
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).exists():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_colormap, get_palette
except Exception:  # pragma: no cover
    def get_palette(name: str = "auto", *, config_dir=None):
        return ("#4FCBDD", "#95E75D", "#FFEB4E", "#117AF2", "#00BA12", "#D6CE15")

    def get_colormap(name: str | None = None, *, config_dir=None):
        return matplotlib.colormaps["viridis"]

# 字体与公式排版设置
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(hex_color: str) -> np.ndarray:
    return np.array(mcolors.to_rgb(hex_color), dtype=float)


def _blend_with_white(hex_color: str, alpha: float) -> np.ndarray:
    c = _hex_to_rgb(hex_color)
    return alpha * c + (1.0 - alpha) * np.ones(3)


def _resolve_colors() -> dict[str, object]:
    """默认 100% 忠实原图精确 HEX；环境变量存在时无缝切换主题色."""
    has_palette_env = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    has_cmap_env = bool(os.environ.get("NMA_FIG_CMAP"))

    if has_palette_env:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        c_liq = _blend_with_white(pal[0], 0.58)
        c_grn = _blend_with_white(pal[1], 0.55)
        c_yel = _blend_with_white(pal[2], 0.52)
        m_blue = pal[0]
        m_green = pal[1]
        m_yellow = pal[2]
        dashed_color = "#FFFFFF"
    else:
        # 原图精确采样色
        c_liq = _hex_to_rgb("#4FCBDD")
        c_grn = _hex_to_rgb("#95E75D")
        c_yel = _hex_to_rgb("#FFEB4E")
        m_blue = "#117AF2"
        m_green = "#00BA12"
        m_yellow = "#D6CE15"
        dashed_color = "#FFFFFF"

    if has_cmap_env:
        cm = get_colormap(os.environ.get("NMA_FIG_CMAP"))
        c_liq = np.array(cm(0.18)[:3], dtype=float)
        c_grn = np.array(cm(0.56)[:3], dtype=float)
        c_yel = np.array(cm(0.90)[:3], dtype=float)

    return {
        "c_liq": c_liq,
        "c_grn": c_grn,
        "c_yel": c_yel,
        "c_vi": _hex_to_rgb("#FFFFFF"),
        "m_blue": m_blue,
        "m_green": m_green,
        "m_yellow": m_yellow,
        "dashed": dashed_color,
        "line": "#000000",
        "err": "#4A4A4A",
    }


# ---------------------------------------------------------------------------
# 精确拟合原图的各条相界曲线方程
# ---------------------------------------------------------------------------
def t_vi_liquid(p: np.ndarray | float) -> np.ndarray | float:
    """左下 VI - 液态区 实线边界 T(P)."""
    return -9.628 * p**2 + 74.881 * p + 236.446


def p_vi_vii(t: np.ndarray | float) -> np.ndarray | float:
    """左下 VI - 相区 VII 近竖直实线边界 P(T)."""
    return 0.001143 * t + 1.8072


def t_lower_solid(p: np.ndarray | float) -> np.ndarray | float:
    """液态区 - 相区 VII 实线边界 T(P), 从 (2.21, 355) 到 (2.93, 412)."""
    return -19.608 * p**2 + 180.609 * p + 51.470


def t_upper_solid(p: np.ndarray | float) -> np.ndarray | float:
    """液态区 - 过渡区 右上黑色实线边界 T(P), 经过 (3.73, 464) 至 (7.0, 599.2)."""
    return -2.952 * p**2 + 73.038 * p + 232.573


def p_left_dashed(t: np.ndarray | float) -> np.ndarray | float:
    """左上白色虚线 P(T): 亚稳扩展/动力学前驱界线."""
    # 微调常数使 T=408 时恰好接近汇合点 P~2.82，T=600 时 P~4.10
    p_vals = np.array([405.0, 425.0, 445.0, 465.0, 490.0, 520.0, 550.0, 580.0, 600.0])
    x_vals = np.array([2.815, 2.865, 2.938, 3.032, 3.189, 3.442, 3.691, 3.934, 4.102])
    coef = np.polyfit(p_vals, x_vals, 3)
    return np.polyval(coef, t)


def t_right_dashed(p: np.ndarray | float) -> np.ndarray | float:
    """右下白色虚线 T(P): 相区 VII - 过渡区 起始边界."""
    return -1.083 * p**2 + 31.842 * p + 326.523


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -40.0, 40.0)))


def build_phase_field_rgb(colors: dict[str, object], nx: int = 1050, ny: int = 1050) -> np.ndarray:
    """构建高分辨率光滑渐变相场 RGB 图像 (对应 P in [0,7], T in [310,600])."""
    p = np.linspace(0.0, 7.0, nx)
    t = np.linspace(310.0, 600.0, ny)
    P, T = np.meshgrid(p, t)

    c_liq = np.asarray(colors["c_liq"])
    c_grn = np.asarray(colors["c_grn"])
    c_yel = np.asarray(colors["c_yel"])
    c_vi = np.asarray(colors["c_vi"])

    # 1. 右上过渡区与相区 VII 的平滑过渡 (黄 -> 绿)
    # 采样对齐：P=5.0 时约 473K 为半过渡(#D9E953)，P=6.5 时约 488K 为半过渡(#C3E856)
    t_wr = t_right_dashed(P)
    t_yel_center = t_wr + 16.0 * _sigmoid((P - 3.35) / 0.55)
    w_yg = 2.6 + 4.4 * np.clip((P - 2.82) / 3.2, 0.0, 1.2)
    alpha_green_over_yel = _sigmoid((T - t_yel_center) / w_yg)
    right_col = (
        c_yel[None, None, :] * (1.0 - alpha_green_over_yel[:, :, None])
        + c_grn[None, None, :] * alpha_green_over_yel[:, :, None]
    )

    # 2. 液态区与右上过渡区 (青蓝 -> 绿/黄)
    # 沿黑实线 t_upper_solid(P) 两侧柔和渐变；P=5.0 处半宽约 10.8 K，左下尖点收紧
    t_up = t_upper_solid(P)
    dist_p = np.clip((P - 2.82) / 2.2, 0.0, 1.5)
    w_lg = 0.55 + 10.2 * (dist_p ** 1.25)
    alpha_liq_to_green = _sigmoid((t_up - T) / w_lg)

    # 3. 连续统一的左下-右下底界：P < 2.82 用 t_lower_solid，P >= 2.82 用 t_right_dashed
    # 避免 P=2.82 附近出现任何阶跃小尖角接缝！
    rgb = np.empty((ny, nx, 3), dtype=float)
    rgb[:, :] = c_liq

    # 右上扇区混合 (青蓝 -> 过渡绿/黄)
    fan_rgb = (
        c_liq[None, None, :] * (1.0 - alpha_liq_to_green[:, :, None])
        + right_col * alpha_liq_to_green[:, :, None]
    )
    # 平滑开启右扇区：在 P=2.82 左侧迅速归零，右侧完整显现
    gate_p = _sigmoid((P - 2.825) / 0.025)
    mask_above_dash = T >= t_wr - 4.0
    rgb_upper = c_liq[None, None, :] * (1.0 - gate_p[:, :, None]) + fan_rgb * gate_p[:, :, None]
    rgb[mask_above_dash] = rgb_upper[mask_above_dash]

    # 右下相区 VII 硬边界（在 P<=2.82 沿 t_lower_solid；P>2.82 沿 t_wr）
    t_vii_top = np.where(P <= 2.82, t_lower_solid(P), t_wr)
    mask_vii = T < t_vii_top
    rgb[mask_vii] = c_yel

    # 4. 在左白虚线右上区域确保与左下纯青蓝无多余偏色，且 VI 区为纯白
    mask_vi = (P >= 1.15) & (P <= p_vi_vii(T)) & (T <= t_vi_liquid(P))
    rgb[mask_vi] = c_vi

    return np.clip(rgb, 0.0, 1.0)


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "pilot_d02.png")
    colors = _resolve_colors()

    # 精确匹配原图整图纵横比 (1184 x 1240, aspect = 0.9548) 与主框纵横比 (0.9390)
    fig = plt.figure(figsize=(6.84, 7.16), facecolor="#FFFFFF")
    ax = fig.add_axes([0.132, 0.096, 0.822, 0.847])

    # 1. 绘制高分辨率连续梯度相场背景
    rgb = build_phase_field_rgb(colors, nx=1050, ny=1050)
    ax.imshow(
        rgb,
        origin="lower",
        extent=[0.0, 7.0, 310.0, 600.0],
        aspect="auto",
        interpolation="bilinear",
        zorder=0,
    )

    # 2. 绘制所有相界曲线 (黑色实线 + 白色虚线)
    # 2a. VI - 液态区
    p_vil = np.linspace(1.16, 2.211, 200)
    ax.plot(p_vil, t_vi_liquid(p_vil), color=colors["line"], lw=1.35, solid_capstyle="round", zorder=2)

    # 2b. VI - 相区 VII
    t_viv = np.linspace(310.0, 355.0, 120)
    ax.plot(p_vi_vii(t_viv), t_viv, color=colors["line"], lw=1.35, solid_capstyle="round", zorder=2)

    # 2c. 液态区 - 相区 VII 实线 (至 (2.82, 405) 并略微上探到 2.93 附近与原图一致)
    p_low = np.linspace(2.211, 2.835, 160)
    ax.plot(p_low, t_lower_solid(p_low), color=colors["line"], lw=1.35, solid_capstyle="round", zorder=2)
    # 原图在 405K~415K 有一小段延伸到蓝圆 (2.93, 423) 左下方
    p_low_ext = np.linspace(2.835, 2.95, 60)
    ax.plot(p_low_ext, t_lower_solid(p_low_ext), color=colors["line"], lw=1.25, zorder=2)

    # 2d. 右上 液态区 - 过渡区 黑色实线
    p_up = np.linspace(3.76, 7.0, 260)
    ax.plot(p_up, t_upper_solid(p_up), color=colors["line"], lw=1.35, solid_capstyle="round", zorder=2)

    # 2e. 左上 白色虚线
    t_wl = np.linspace(406.5, 600.0, 260)
    ax.plot(
        p_left_dashed(t_wl),
        t_wl,
        color=colors["dashed"],
        lw=1.55,
        linestyle=(0, (3.8, 2.2)),
        zorder=2.5,
    )

    # 2f. 右下 白色虚线
    p_wr = np.linspace(2.82, 7.0, 260)
    ax.plot(
        p_wr,
        t_right_dashed(p_wr),
        color=colors["dashed"],
        lw=1.55,
        linestyle=(0, (3.8, 2.2)),
        zorder=2.5,
    )

    # 3. 精确绘制误差棒 (在数据点之下)
    err_items = [
        (3.73, 443.0, 0.10),
        (5.90, 450.0, 0.50),
    ]
    for x, y, dx in err_items:
        ax.errorbar(
            x,
            y,
            xerr=dx,
            fmt="none",
            ecolor=colors["err"],
            elinewidth=1.2,
            capsize=4.8,
            capthick=1.1,
            zorder=3,
        )

    # 4. 绘制阶梯状状态演化路径箭头 (短段精准控制 shrink 与箭簇尺度)
    arrow_steps = [
        ((2.62, 343.0), (2.62, 403.0), 10.5, 6.2, 6.5),
        ((2.62, 403.0), (2.93, 403.0), 7.2, 5.8, 5.8),
        ((2.93, 403.0), (2.93, 423.0), 8.6, 5.8, 6.0),
        ((2.93, 423.0), (3.26, 423.0), 7.8, 5.8, 6.0),
        ((3.26, 423.0), (3.26, 443.0), 8.6, 5.8, 6.0),
        ((3.26, 443.0), (3.73, 443.0), 9.0, 6.0, 6.2),
        ((3.73, 443.0), (3.73, 470.5), 9.5, 6.2, 6.5),
        ((3.73, 470.5), (4.58, 470.5), 10.5, 6.5, 6.8),
        ((4.58, 470.5), (5.50, 470.5), 10.5, 6.5, 6.8),
        ((5.50, 470.5), (5.50, 503.0), 10.0, 6.4, 6.6),
        ((5.50, 503.0), (5.50, 518.0), 7.6, 5.8, 5.8),
        ((5.50, 518.0), (5.50, 533.0), 7.6, 5.8, 5.8),
        ((5.50, 533.0), (5.50, 553.0), 9.0, 6.0, 6.2),
    ]
    for (x0, y0), (x1, y1), mscale, sa, sb in arrow_steps:
        ax.annotate(
            "",
            xy=(x1, y1),
            xytext=(x0, y0),
            arrowprops=dict(
                arrowstyle="-|>,head_length=0.52,head_width=0.22",
                color="#000000",
                lw=1.08,
                shrinkA=sa,
                shrinkB=sb,
                mutation_scale=mscale,
            ),
            zorder=4,
        )

    # 5. 高亮白框 (围绕 (5.90, 523) 的绿色圆点，与数据点尺寸等比例协调)
    rect_w, rect_h = 0.235, 9.4
    highlight_box = mpatches.Rectangle(
        (5.90 - rect_w / 2.0, 523.0 - rect_h / 2.0),
        rect_w,
        rect_h,
        linewidth=1.55,
        edgecolor="#FFFFFF",
        facecolor="none",
        zorder=4.5,
    )
    ax.add_patch(highlight_box)

    # 6. 精确绘制全部数据点
    blue_circles = np.array([
        [0.20, 333.0],
        [0.20, 373.0],
        [1.10, 373.0],
        [2.30, 373.0],
        [2.62, 403.0],
        [2.93, 423.0],
        [3.26, 443.0],
        [3.73, 470.5],
        [5.50, 553.0],
        [5.90, 570.0],
    ])
    blue_squares = np.array([
        [0.80, 400.0],
        [1.20, 400.0],
        [1.50, 400.0],
        [1.90, 400.0],
        [0.80, 450.0],
        [1.30, 450.0],
        [1.80, 450.0],
        [2.70, 450.0],
    ])
    green_circles = np.array([
        [4.58, 470.5],
        [5.50, 503.0],
        [5.50, 518.0],
        [5.50, 533.0],
        [5.90, 480.0],
        [5.90, 500.0],
        [5.90, 523.0],
    ])
    yellow_circles = np.array([
        [2.62, 343.0],
        [2.93, 403.0],
        [3.26, 423.0],
        [3.73, 443.0],
        [5.50, 470.5],
        [5.90, 323.0],
        [5.90, 450.0],
    ])

    marker_edge = "#111111"
    ax.scatter(
        blue_circles[:, 0], blue_circles[:, 1],
        s=76, marker="o", facecolor=colors["m_blue"], edgecolor=marker_edge, linewidths=0.95, zorder=5,
    )
    ax.scatter(
        blue_squares[:, 0], blue_squares[:, 1],
        s=78, marker="s", facecolor=colors["m_blue"], edgecolor=marker_edge, linewidths=0.95, zorder=5,
    )
    ax.scatter(
        green_circles[:, 0], green_circles[:, 1],
        s=76, marker="o", facecolor=colors["m_green"], edgecolor=marker_edge, linewidths=0.95, zorder=5,
    )
    ax.scatter(
        yellow_circles[:, 0], yellow_circles[:, 1],
        s=76, marker="o", facecolor=colors["m_yellow"], edgecolor=marker_edge, linewidths=0.95, zorder=5,
    )

    # 7. 相区文字标注（脱敏通用高压热力学中文术语，匹配原图位置与字号）
    ax.text(1.33, 529.0, "液态区", fontsize=13.5, color="#000000", ha="center", va="center", zorder=6)
    ax.text(5.36, 383.0, "相区 VII", fontsize=13.5, color="#000000", ha="center", va="center", zorder=6)
    ax.text(1.79, 321.5, "VI", fontsize=13.0, color="#000000", ha="center", va="center", zorder=6)

    # 8. 坐标轴范围、刻度与边框样式
    ax.set_xlim(0.0, 7.0)
    ax.set_ylim(310.0, 600.0)
    ax.set_xticks(np.arange(0, 8, 1))
    ax.set_yticks(np.arange(350, 601, 50))
    ax.tick_params(
        axis="both",
        which="major",
        direction="in",
        length=4.8,
        width=0.9,
        top=False,
        right=False,
        labelsize=12.0,
        pad=5.5,
        colors="#111111",
    )
    ax.set_xlabel("压力 (GPa)", fontsize=13.0, labelpad=7.0, color="#111111")
    ax.set_ylabel("温度 (K)", fontsize=13.0, labelpad=8.5, color="#111111")

    for spine in ax.spines.values():
        spine.set_linewidth(0.9)
        spine.set_color("#222222")

    # 9. 左上角子图序号 a
    fig.text(0.056, 0.941, "a", fontsize=15.5, fontweight="bold", ha="left", va="center", color="#000000")

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
