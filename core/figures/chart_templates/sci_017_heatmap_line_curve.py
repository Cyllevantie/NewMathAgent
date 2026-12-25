"""多阶段循环工况曲线与二维高频谱响应热图面板 (1:1 复刻自 Nat. Nanotechnol. Fig.1)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch
from matplotlib.lines import Line2D
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

try:
    from core.figures.plot_utils import get_colormap  # noqa: E402
except Exception:
    get_colormap = None

# 中文学术字体与排版契约
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.linewidth"] = 0.85


def _resolve_colors_and_cmap():
    """默认 100% 忠实原图精确采样色；当设置环境变量时无缝切换 NewMathAgent 主题。"""
    use_theme = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_theme:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        colors = {
            "curve_gray": "#596068",
            "state_init": pal[0],
            "state_341": pal[1],
            "state_380": pal[2],
            "state_405": pal[3],
            "state_450": pal[4],
            "arrow_purple": pal[5],
            "ef_arrow": pal[4],
        }
    else:
        colors = {
            "curve_gray": "#666666",
            "state_init": "#E51E1E",
            "state_341": "#EF6A15",
            "state_380": "#12B66D",
            "state_405": "#0A7FA0",
            "state_450": "#141D91",
            "arrow_purple": "#9E37E2",
            "ef_arrow": "#6A5AE0",
        }

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        try:
            cmap = plt.get_cmap(cmap_name)
        except Exception:
            cmap = get_colormap() if callable(get_colormap) else plt.get_cmap("viridis")
    else:
        # 精确还原原图 RIXS 伪彩：深紫黑 -> 湛蓝 -> 青绿 -> 亮黄绿 -> 炽橙 -> 深绛红
        rixs_stops = [
            (0.00, "#31163E"),
            (0.06, "#351740"),
            (0.14, "#2F43A3"),
            (0.24, "#3AA0F2"),
            (0.35, "#2AE5E0"),
            (0.47, "#4DE488"),
            (0.58, "#A6F346"),
            (0.68, "#F2E12E"),
            (0.78, "#EE8426"),
            (0.89, "#E33A14"),
            (1.00, "#8B0B09"),
        ]
        cmap = LinearSegmentedColormap.from_list("rixs_orig", rixs_stops, N=256)

    return colors, cmap


def _gauss(x: np.ndarray, mu: float, sigma: float, amp: float) -> np.ndarray:
    return amp * np.exp(-0.5 * ((x - mu) / sigma) ** 2)


def _lorentz_gauss(x: np.ndarray, mu: float, sigma: float, gamma: float, amp: float) -> np.ndarray:
    g = np.exp(-0.5 * ((x - mu) / sigma) ** 2)
    l = 1.0 / (1.0 + ((x - mu) / gamma) ** 2)
    return amp * (0.62 * g + 0.38 * l)


def _voltage_curve():
    """合成多阶段循环工况曲线 (比容量 mAh/g vs 工作电压 V)."""
    q = np.linspace(0.0, 150.0, 600)
    # 陡升段 -> 3.45 V 平台 -> 阶跃至 4.08 V 平台 -> 尾端升至 4.50 V
    v = (
        1.55
        + 1.90 * (1.0 - np.exp(-q / 0.85))
        + 0.09 * (q / 55.0) ** 1.4 * (q < 68.0)
        + 0.56 * 0.5 * (1.0 + np.tanh((q - 60.5) / 3.8))
        + 0.04 * np.clip((q - 68.0) / 68.0, 0.0, 1.0)
        + 0.40 * 0.5 * (1.0 + np.tanh((q - 140.5) / 2.6))
    )
    # 平滑修正中间平台过渡
    v = np.where(q < 146.0, v, 4.50)
    v = np.clip(v, 1.55, 4.50)
    # 精确校准 4 个联动标记点坐标
    pts = {
        "3.41 V": (4.2, float(np.interp(4.2, q, v))),
        "3.80 V": (59.6, float(np.interp(59.6, q, v))),
        "4.05 V": (65.2, float(np.interp(65.2, q, v))),
        "4.50 V": (144.0, float(np.interp(144.0, q, v))),
    }
    return q, v, pts


def _make_1d_spectra(energy: np.ndarray):
    """合成 5 个工况阶段的 1D 共振光谱曲线及仿真曲线."""
    # 实验 1D 基础成分 A (低阶模态，主峰 706.0) 与成分 B (高阶模态，主峰 708.0)
    def comp_a(e):
        return (
            _lorentz_gauss(e, 706.00, 0.58, 0.68, 0.92)
            + _gauss(e, 704.90, 0.55, 0.16)
            + _gauss(e, 706.75, 0.36, 0.25)
            + _lorentz_gauss(e, 708.05, 0.55, 0.75, 0.42)
            + _gauss(e, 709.60, 1.30, 0.12)
            + 0.025
        )

    def comp_b(e):
        return (
            _lorentz_gauss(e, 706.35, 0.38, 0.48, 0.32)
            + _lorentz_gauss(e, 707.98, 0.46, 0.56, 1.00)
            + _gauss(e, 709.05, 0.55, 0.16)
            + _gauss(e, 710.20, 1.40, 0.11)
            + 0.015
        )

    s_init = comp_a(energy)
    # 按工况逐步从低阶模态演化至高阶模态 (匹配原图峰高演化比例)
    weights = [0.00, 0.11, 0.25, 0.68, 0.96]
    states = []
    for w in weights:
        y = (1.0 - w) * comp_a(energy) + w * comp_b(energy)
        y = y / np.max(y) * (0.98 if w < 0.5 else 1.00)
        # 轻微微小实验起伏
        states.append(y)

    # Panel b 仿真锐利曲线 (峰位微左偏，底线更低)
    sim_a = (
        _gauss(energy, 705.62, 0.29, 0.64)
        + _gauss(energy, 704.92, 0.28, 0.19)
        + _gauss(energy, 706.68, 0.30, 0.35)
        + _gauss(energy, 708.15, 0.36, 0.14)
        + _gauss(energy, 709.50, 0.75, 0.02)
    )
    sim_b = (
        _gauss(energy, 706.32, 0.29, 0.17)
        + _gauss(energy, 707.82, 0.31, 0.76)
        + _gauss(energy, 709.00, 0.38, 0.14)
        + _gauss(energy, 709.85, 0.36, 0.12)
        + _gauss(energy, 711.95, 0.55, 0.05)
    )
    # 细密实验 "+" 数据点
    exp_e = np.linspace(703.2, 711.9, 68)
    rng = np.random.default_rng(42)
    exp_a = comp_a(exp_e)
    exp_a = exp_a / np.max(exp_a) * 0.96 + rng.normal(0.0, 0.008, exp_e.size)
    exp_b = comp_b(exp_e)
    exp_b = exp_b / np.max(exp_b) * 0.98 + rng.normal(0.0, 0.006, exp_e.size)
    exp_a = np.clip(exp_a, 0.01, 1.05)
    exp_b = np.clip(exp_b, 0.01, 1.05)

    return s_init / np.max(s_init) * 0.98, states, exp_e, exp_a, exp_b, sim_a, sim_b


def _make_2d_rixs_map(energy: np.ndarray, be: np.ndarray, stage_idx: int, rng: np.random.Generator) -> np.ndarray:
    """合成高保真二维 RIXS / 频谱响应热图 (结合能 0-12 eV × 激励能量 703-712 eV)."""
    E, B = np.meshgrid(energy, be)

    # 低阶/高阶演化权重 (严格控制峰值不截断，保留鲜明的橙-黄-绿-青-湛蓝多层等势过渡)
    a_weights = [1.00, 0.96, 0.92, 0.44, 0.18]
    b_weights = [0.16, 0.22, 0.34, 0.88, 0.96]
    a_amp = a_weights[stage_idx]
    b_amp = b_weights[stage_idx]

    # 1. 上方隔离小峰 (y ~ 2.0 eV, x ~ 706.0 eV)，随阶段演化显著衰减
    upper_lobe_amp = [17.5, 16.5, 15.8, 9.2, 3.0][stage_idx]
    upper_lobe = upper_lobe_amp * np.exp(-0.5 * ((E - 705.98) / 0.56) ** 2 - 0.5 * ((B - 2.02) / 0.42) ** 2)

    # 2. 价带主共振纤细垂向核心 (严格避免相加溢出平顶红块)
    ridge_a = (
        50.0 * a_amp * np.exp(-0.5 * ((E - 706.00) / 0.46) ** 2 - 0.5 * ((B - 5.55) / 1.45) ** 2)
        + 24.0 * a_amp * np.exp(-0.5 * ((E - 706.02) / 0.62) ** 2 - 0.5 * ((B - 8.40) / 2.65) ** 2)
        + 14.0 * a_amp * np.exp(-0.5 * ((E - 705.75) / 0.95) ** 2 - 0.5 * ((B - 7.10) / 3.40) ** 2)
    )
    ridge_b = (
        46.0 * b_amp * np.exp(-0.5 * ((E - 708.02) / 0.42) ** 2 - 0.5 * ((B - 7.80) / 2.35) ** 2)
        + 22.0 * b_amp * np.exp(-0.5 * ((E - 707.98) / 0.60) ** 2 - 0.5 * ((B - 5.50) / 1.55) ** 2)
        + 16.0 * b_amp * np.exp(-0.5 * ((E - 708.15) / 0.80) ** 2 - 0.5 * ((B - 10.30) / 2.15) ** 2)
    )
    # 706->708 之间轻微能量耦合桥 (低强度黄绿)
    bridge = 10.5 * (0.55 + 0.45 * b_amp) * np.exp(-0.5 * ((E - 706.95) / 1.15) ** 2 - 0.5 * ((B - 7.60) / 3.20) ** 2)

    # 3. 右侧宽带与全谱连续背景 (确保 703-705 左侧保持明亮湛蓝，709-712 保持清爽青绿-薄荷绿)
    broad_bg = (
        25.0 * np.exp(-0.5 * ((B - 7.80) / 3.85) ** 2) * (0.78 + 0.22 * np.tanh((E - 705.2) / 1.4))
        + 12.5 * np.exp(-0.5 * ((B - 10.60) / 3.10) ** 2)
        + 8.0 * np.exp(-0.5 * ((E - 709.6) / 1.85) ** 2 - 0.5 * ((B - 7.8) / 3.4) ** 2)
        + 6.5 * np.exp(-0.5 * ((B - 7.5) / 4.2) ** 2)
    )
    # 轻微宽带横向/斜向条纹 + 细致垂直条纹 (模拟真实 RIXS 探测器纹理)
    stripe_tex = (
        2.1 * np.sin(B * 2.25 + E * 0.55) * np.exp(-0.5 * ((B - 7.8) / 3.9) ** 2)
        + 1.6 * np.sin((E - 706.0) * 6.8) * np.exp(-0.5 * ((B - 7.8) / 3.6) ** 2)
    )

    # 4. 价带起始边界 (顶部深紫真空隙，706附近在早期向 y=1.35 凸起，后期拉平至 ~2.9)
    bump_h = [1.55, 1.48, 1.48, 0.72, 0.14][stage_idx]
    onset_b = 3.20 - 0.25 * np.exp(-0.5 * ((E - 708.1) / 2.0) ** 2) - bump_h * np.exp(-0.5 * ((E - 705.98) / 0.88) ** 2)
    onset_b += 0.25 * np.clip((E - 709.0) / 3.0, 0.0, 1.0) - 0.25 * np.exp(-0.5 * ((E - 704.2) / 1.1) ** 2)
    gap_mask = 0.5 * (1.0 + np.tanh((B - onset_b) / 0.22))

    # 上峰与价带之间在 y ~ 2.75 处压暗一点点，还原原图孤立蓝青小岛感
    dip_factor = 1.0 - 0.36 * np.exp(-0.5 * ((B - 2.72) / 0.30) ** 2) * (1.0 if stage_idx < 3 else 0.55)

    # 叠加核心与背景，并用软上限平滑避免大片死红截断
    core = ridge_a + ridge_b + bridge
    raw = (core + broad_bg + stripe_tex) * gap_mask * dip_factor + upper_lobe * (
        0.5 * (1.0 + np.tanh((B - (onset_b - 0.08)) / 0.18))
    )

    # 轻微仪器二维噪声
    noise = rng.normal(0.0, 2.2, raw.shape)
    noise = gaussian_filter(noise, sigma=(0.85, 1.05))
    Z = raw + noise * gap_mask

    # 顶部绝对归零保持干净深紫底
    Z = np.where(B < onset_b - 0.45, 0.0, Z)
    Z = gaussian_filter(Z, sigma=(0.55, 0.55))
    return np.clip(Z, 0.0, 96.0)


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00017.png")
    colors, cmap = _resolve_colors_and_cmap()

    # 纵横比 2156 / 1913 = 1.127
    fig = plt.figure(figsize=(11.27, 10.0), facecolor="#FFFFFF")

    # ---------------- 顶部区域: Panel a (左) + Panel b (右) ----------------
    ax_a = fig.add_axes([0.075, 0.585, 0.515, 0.365])
    ax_b_top = fig.add_axes([0.695, 0.785, 0.235, 0.145])
    ax_b_bot = fig.add_axes([0.695, 0.585, 0.235, 0.145])

    # ---------------- 底部区域: Row c (5小谱图) + Row d (5热图) + 色条 ----------------
    left_x = 0.075
    col_w = 0.151
    col_gap = 0.0205
    c_bottom, c_h = 0.362, 0.098
    d_bottom, d_h = 0.058, 0.288

    axes_c = []
    axes_d = []
    for i in range(5):
        x0 = left_x + i * (col_w + col_gap)
        axes_c.append(fig.add_axes([x0, c_bottom, col_w, c_h]))
        axes_d.append(fig.add_axes([x0, d_bottom, col_w, d_h]))

    cbar_ax = fig.add_axes([left_x + 5 * col_w + 4 * col_gap + 0.022, d_bottom + 0.032, 0.015, d_h - 0.064])

    # ---------------- 绘制 Panel a: 循环工况曲线 ----------------
    q, v, pts = _voltage_curve()
    ax_a.plot(q, v, color=colors["curve_gray"], lw=2.3, zorder=2)

    dot_specs = [
        ("3.41 V", colors["state_341"], (14, -22), "left"),
        ("3.80 V", colors["state_380"], (12, -24), "left"),
        ("4.05 V", colors["state_405"], (-12, 16), "right"),
        ("4.50 V", colors["state_450"], (-12, 0), "right"),
    ]
    for label, col, offset, ha in dot_specs:
        qx, vy = pts[label]
        ax_a.scatter([qx], [vy], s=145, facecolor=col, edgecolor="#111827", linewidth=0.9, zorder=5)
        ax_a.annotate(
            label,
            xy=(qx, vy),
            xytext=offset,
            textcoords="offset points",
            color=col,
            fontsize=10.5,
            fontweight="normal",
            ha=ha,
            va="center",
        )

    ax_a.text(26, 3.74, "低阶态 | 高阶态", fontsize=10.5, color="#111827", ha="center", va="center")
    ax_a.text(30, 2.52, "模态A / 低阶", fontsize=10.5, color="#111827", ha="center", va="center")
    ax_a.text(104, 3.55, "模态B / 高阶", fontsize=10.5, color="#111827", ha="center", va="center")

    # 紫色弯曲箭头 (完全对应原图位置与弧度)
    arr1 = FancyArrowPatch(
        (33.5, 2.66), (25.5, 3.22),
        connectionstyle="arc3,rad=0.28",
        arrowstyle="-|>,head_length=6.5,head_width=3.8",
        color=colors["arrow_purple"], lw=2.1, zorder=4,
    )
    arr2 = FancyArrowPatch(
        (103.0, 3.68), (70.5, 3.92),
        connectionstyle="arc3,rad=-0.22",
        arrowstyle="-|>,head_length=6.5,head_width=3.8",
        color=colors["arrow_purple"], lw=2.1, zorder=4,
    )
    ax_a.add_patch(arr1)
    ax_a.add_patch(arr2)

    ax_a.set_xlim(-3, 151)
    ax_a.set_ylim(1.42, 4.70)
    ax_a.set_xticks([0, 20, 40, 60, 80, 100, 120, 140])
    ax_a.set_yticks([1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5])
    ax_a.set_xlabel("比容量 (mAh g$^{-1}$)", fontsize=11, labelpad=6)
    ax_a.set_ylabel("工作电压 (V)", fontsize=11, labelpad=7)
    ax_a.tick_params(axis="both", direction="in", length=4, width=0.8, labelsize=9.8)

    # ---------------- 绘制 Panel b: 实验 "+" 与仿真曲线 ----------------
    energy = np.linspace(703.0, 712.0, 220)
    s_init, states, exp_e, exp_a, exp_b, sim_a, sim_b = _make_1d_spectra(energy)

    # Panel b 顶部总标题与横向图例
    fig.text(0.8125, 0.962, "主共振边", fontsize=11.5, ha="center", va="center", color="#111827")
    leg_handles = [
        Line2D([0], [0], marker="+", color="#111827", linestyle="None", markersize=7.5, markeredgewidth=1.4, label="观测数据"),
        Line2D([0], [0], color="#111827", lw=1.4, label="仿真模型"),
    ]
    fig.legend(
        handles=leg_handles,
        loc="center",
        bbox_to_anchor=(0.8125, 0.941),
        ncol=2,
        frameon=False,
        fontsize=9.6,
        handletextpad=0.35,
        columnspacing=1.5,
    )

    # Top subplot (初始态)
    ax_b_top.plot(exp_e, exp_a, marker="+", linestyle="None", color=colors["state_init"], markersize=6.2, markeredgewidth=0.95)
    ax_b_top.plot(energy, sim_a, color=colors["state_init"], lw=1.35)
    ax_b_top.text(0.92, 0.80, "模态A", transform=ax_b_top.transAxes, color=colors["state_init"], fontsize=10.2, ha="right", va="center")
    ax_b_top.text(0.92, 0.62, "初始态", transform=ax_b_top.transAxes, color="#111827", fontsize=10.2, ha="right", va="center")
    ax_b_top.set_xlim(702.9, 712.1)
    ax_b_top.set_ylim(-0.02, 1.13)
    ax_b_top.set_xticks([704, 706, 708, 710, 712])
    ax_b_top.set_yticks([])
    ax_b_top.set_xlabel("激励能量 (eV)", fontsize=10.2, labelpad=4)
    ax_b_top.set_ylabel("响应强度 (arb. units)", fontsize=10.0, labelpad=6)
    ax_b_top.tick_params(axis="x", direction="in", length=3.5, width=0.8, labelsize=9.2)

    # Bottom subplot (4.5 V)
    ax_b_bot.plot(exp_e, exp_b, marker="+", linestyle="None", color=colors["state_450"], markersize=6.2, markeredgewidth=0.95)
    ax_b_bot.plot(energy, sim_b, color=colors["state_450"], lw=1.35)
    ax_b_bot.text(0.92, 0.80, "模态B", transform=ax_b_bot.transAxes, color=colors["state_450"], fontsize=10.2, ha="right", va="center")
    ax_b_bot.text(0.92, 0.62, "4.5 V", transform=ax_b_bot.transAxes, color="#111827", fontsize=10.2, ha="right", va="center")
    ax_b_bot.set_xlim(702.9, 712.1)
    ax_b_bot.set_ylim(-0.02, 1.13)
    ax_b_bot.set_xticks([704, 706, 708, 710, 712])
    ax_b_bot.set_yticks([])
    ax_b_bot.set_xlabel("激励能量 (eV)", fontsize=10.2, labelpad=4)
    ax_b_bot.set_ylabel("响应强度 (arb. units)", fontsize=10.0, labelpad=6)
    ax_b_bot.tick_params(axis="x", direction="in", length=3.5, width=0.8, labelsize=9.2)

    # ---------------- 绘制 Row c: 5 列 1D 光谱演化 ----------------
    stage_labels = ["初始态", "3.41 V", "3.80 V", "4.05 V", "4.50 V"]
    stage_colors = [
        colors["state_init"],
        colors["state_341"],
        colors["state_380"],
        colors["state_405"],
        colors["state_450"],
    ]
    label_x_pos = [0.40, 0.52, 0.52, 0.60, 0.60]

    for i, ax in enumerate(axes_c):
        if i > 0:
            ax.plot(energy, s_init, color="#9CA3AF", lw=1.2, ls="--", zorder=2)
        ax.plot(energy, states[i], color=stage_colors[i], lw=1.45, zorder=3)
        ax.text(label_x_pos[i], 0.16, stage_labels[i], transform=ax.transAxes,
                color=stage_colors[i], fontsize=9.8, ha="center", va="center")
        ax.set_xlim(703.0, 712.0)
        ax.set_ylim(-0.02, 1.12)
        ax.set_xticks([704, 706, 708, 710, 712])
        ax.set_yticks([])
        ax.xaxis.tick_top()
        ax.xaxis.set_label_position("top")
        ax.set_xlabel("激励能量 (eV)", fontsize=10.0, labelpad=6)
        ax.tick_params(axis="x", top=True, bottom=False, direction="in", length=3.2, width=0.75, labelsize=9.0)

    # ---------------- 绘制 Row d: 5 列二维高频谱响应热图 ----------------
    be = np.linspace(0.0, 12.2, 180)
    energy_2d = np.linspace(703.0, 712.0, 150)
    rng = np.random.default_rng(2025)
    im_handle = None

    for i, ax in enumerate(axes_d):
        Z = _make_2d_rixs_map(energy_2d, be, i, rng)
        im_handle = ax.imshow(
            Z,
            extent=[energy_2d[0], energy_2d[-1], be[-1], be[0]],
            aspect="auto",
            cmap=cmap,
            vmin=0.0,
            vmax=96.0,
            interpolation="bilinear",
            origin="upper",
        )
        ax.set_xlim(703.0, 712.0)
        ax.set_ylim(12.2, 0.0)
        ax.set_xticks([704, 706, 708, 710, 712])
        ax.set_yticks([0, 2, 4, 6, 8, 10, 12])
        ax.set_xlabel("激励能量 (eV)", fontsize=10.0, labelpad=5)
        ax.tick_params(axis="x", direction="in", length=3.5, width=0.8, labelsize=9.0, color="#FFFFFF", labelcolor="#111827")

        if i == 0:
            ax.set_ylabel("结合能 (eV)", fontsize=10.6, labelpad=6)
            ax.tick_params(axis="y", direction="in", length=3.5, width=0.8, labelsize=9.5, color="#FFFFFF", labelcolor="#111827")
        else:
            ax.tick_params(axis="y", direction="in", length=3.5, width=0.8, color="#FFFFFF", labelleft=False)

        # 微调底部刻度线在亮黄绿处用深色可见，右侧保持洁净
        for spine in ax.spines.values():
            spine.set_linewidth(0.75)
            spine.set_color("#111827")

    # Col 1 内部白色标注
    ax_d0 = axes_d[0]
    ax_d0.text(706.0, 0.85, "价带区", color="#FFFFFF", fontsize=9.8, ha="center", va="center")
    ax_d0.annotate(
        "主能级",
        xy=(706.9, 2.15), xytext=(709.1, 2.15),
        color="#FFFFFF", fontsize=9.5, va="center", ha="left",
        arrowprops=dict(arrowstyle="-|>", color="#FFFFFF", lw=1.2, shrinkA=1, shrinkB=2),
    )
    ax_d0.annotate(
        "主能级",
        xy=(706.6, 5.65), xytext=(708.9, 5.65),
        color="#FFFFFF", fontsize=9.5, va="center", ha="left",
        arrowprops=dict(arrowstyle="-|>", color="#FFFFFF", lw=1.2, shrinkA=1, shrinkB=2),
    )

    # Col 4 内部衰减标注 (S形上拱弯箭)
    ax_d3 = axes_d[3]
    ax_d3.text(707.2, 0.72, "高阶峰衰减", color="#FFFFFF", fontsize=9.6, ha="center", va="center")
    arr_loss = FancyArrowPatch(
        (708.8, 1.38), (706.15, 2.08),
        connectionstyle="arc3,rad=0.45",
        arrowstyle="-|>,head_length=5.5,head_width=3.2",
        color="#FFFFFF", lw=1.45, zorder=6,
    )
    ax_d3.add_patch(arr_loss)

    # Col 5 右侧 E_F 指示箭头
    fig.text(0.960, d_bottom + d_h - 0.002, r"$E_{\mathrm{F}}$", fontsize=11.0, color=colors["ef_arrow"], ha="left", va="center")
    ef_arr = FancyArrowPatch(
        (0.955, d_bottom + d_h - 0.002),
        (left_x + 5 * col_w + 4 * col_gap + 0.004, d_bottom + d_h - 0.002),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=5.5,head_width=3.2",
        color=colors["ef_arrow"], lw=1.55,
    )
    fig.add_artist(ef_arr)

    # 右侧独立色条
    cb = fig.colorbar(im_handle, cax=cbar_ax, ticks=[0, 20, 40, 60, 80])
    cb.outline.set_linewidth(0.8)
    cb.ax.tick_params(labelsize=9.5, length=3.2, width=0.75)
    cb.set_label(r"强度 ($\times 10^{3}$ arb. units)", fontsize=10.5, rotation=270, labelpad=16)

    # ---------------- Nature 风格面板角标 a, b, c, d ----------------
    fig.text(0.015, 0.968, "a", fontsize=15, fontweight="bold", ha="left", va="center", color="#111827")
    fig.text(0.658, 0.968, "b", fontsize=15, fontweight="bold", ha="left", va="center", color="#111827")
    fig.text(0.015, 0.488, "c", fontsize=15, fontweight="bold", ha="left", va="center", color="#111827")
    fig.text(0.015, 0.352, "d", fontsize=15, fontweight="bold", ha="left", va="center", color="#111827")

    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.06)
    plt.close(fig)


if __name__ == "__main__":
    main()
