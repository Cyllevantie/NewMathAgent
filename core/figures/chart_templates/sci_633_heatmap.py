# -*- coding: utf-8 -*-
"""d00633: 时间分辨频谱强度二维热力图（1D 合成频率晶格动力学复刻）."""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle
from scipy.linalg import eigh
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_colormaps():
    """构建默认复刻色图或响应主题换色环境变量."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = (
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )

    if cmap_env:
        base_cmap = plt.get_cmap(cmap_env)
        # 两个子图使用明显区分且与默认色图显著不同的映射
        cmap_top = base_cmap
        cmap_bot = plt.get_cmap(cmap_env + "_r") if not cmap_env.endswith("_r") else plt.get_cmap(cmap_env[:-2])
        return cmap_top, cmap_bot, True

    if pal_env:
        pal = get_palette("auto")
        c0 = pal[0] if len(pal) > 0 else "#E64B35"
        c1 = pal[1] if len(pal) > 1 else "#4DBBD5"
        c2 = pal[2] if len(pal) > 2 else "#00A087"
        c3 = pal[3] if len(pal) > 3 else "#3C5488"
        cmap_top = LinearSegmentedColormap.from_list(
            "nma_top", [c0, "#C99AA0", "#F7F3EE", "#FFFFFF"]
        )
        cmap_bot = LinearSegmentedColormap.from_list(
            "nma_bot", [c3, c2, c1, "#FFFFFF"]
        )
        return cmap_top, cmap_bot, True

    # 原图精确配色：上panel深紫红-藕粉-乳白；下panel深海蓝-电光青-纯白
    cmap_top = LinearSegmentedColormap.from_list(
        "nat_phot_purple",
        [
            (0.00, "#5E0052"),
            (0.16, "#6D1260"),
            (0.36, "#8D4482"),
            (0.58, "#B47EAE"),
            (0.78, "#DABFD5"),
            (0.92, "#F6EEF0"),
            (1.00, "#FFFFFF"),
        ],
    )
    cmap_bot = LinearSegmentedColormap.from_list(
        "nat_phot_cyan",
        [
            (0.00, "#051478"),
            (0.16, "#0825A0"),
            (0.36, "#0B58BD"),
            (0.56, "#0EB6EB"),
            (0.76, "#2CE8FA"),
            (0.91, "#A8F7FC"),
            (1.00, "#FFFFFF"),
        ],
    )
    return cmap_top, cmap_bot, False


def _simulate_spectra():
    """
    基于一维有限合成频率晶格（硬边界+微弱外沿耦合泄露）仿真时间分辨频谱：
    - (i) 弱耗散 (T1 = 10 ps): 明亮光锥在 t≈10 抵达 ±0.55 THz 后形成持久高亮平顶边界与清晰离散水平模+交错网纹
    - (ii) 强耗散/短寿命 (T1 = 0.2 ps): 耀眼白青光锥展开后迅速定型为鲜明高亮的电光青水平离散谱带
    """
    n_modes = 33
    half = n_modes // 2
    m = np.arange(-half, half + 1, dtype=float)
    df_spacing = 0.055  # 频率格点间隔 (THz) -> ±10 格对应 ±0.55 THz
    freqs_modes = m * df_spacing

    # 主晶格区域 [-10, 10] 采用均匀强耦合 M，外沿逐渐衰减形成真实弱泄尾（约 ±0.65 THz）
    M_core = 0.56
    wall = 9.7
    edge_mid = 0.5 * (np.abs(m[:-1]) + np.abs(m[1:]))
    couplings = M_core * (0.16 + 0.84 * 0.5 * (1.0 - np.tanh((edge_mid - wall) / 0.80)))

    # 主模型：轻微二阶/三阶色散微扰使反射条纹产生真实不对称与复杂交织
    D2 = 0.0046
    D3 = -0.00055
    H_top = (
        np.diag(D2 * m**2 + D3 * m**3)
        + np.diag(couplings, 1)
        + np.diag(couplings, -1)
    )
    # 下图对称参考模型（微弱色散，呈现完美水平平顶焦散）
    H_bot = (
        np.diag(0.0014 * m**2)
        + np.diag(couplings, 1)
        + np.diag(couplings, -1)
    )

    evals_t, evecs_t = eigh(H_top)
    evals_b, evecs_b = eigh(H_bot)

    c0 = np.zeros(n_modes)
    c0[half] = 1.0  # t=0 仅激发中心频率模式 m=0

    proj_t = evecs_t.T @ c0
    proj_b = evecs_b.T @ c0

    nt = 420
    t = np.linspace(0.0, 41.0, nt)

    # (i) 弱耗散相干演化 |a_m(t)|^2
    phase_t = np.exp(-1j * np.outer(evals_t, t))
    amp_t = evecs_t @ (proj_t[:, None] * phase_t)
    prob_t = np.abs(amp_t) ** 2

    phase_b = np.exp(-1j * np.outer(evals_b, t))
    amp_b = evecs_b @ (proj_b[:, None] * phase_b)
    prob_b_coh = np.abs(amp_b) ** 2

    # 边界抵达时间（光锥前沿在 t≈10 抵达 ±0.55 THz）
    abs_m = np.abs(m)
    abs_f = np.abs(freqs_modes)
    reach_t = 0.4 + 10.2 * (abs_f / 0.56) ** 1.00

    # 对每个时间列做包络平衡，避免 (0,0) 极亮峰值压暗 t=10..40 的干涉条纹
    row_scale_t = np.maximum(prob_t.max(axis=0, keepdims=True), 0.14)
    prob_t_bal = 0.48 * prob_t + 0.52 * (prob_t / row_scale_t) * 0.42

    # 随时间增强微弱的水平梳齿持续分量，忠实再现原图 (i) 中清晰离散的水平模式与交错藕粉亮纹
    w_arrived = 0.5 * (1.0 + np.tanh((t[None, :] - (reach_t[:, None] + 0.6)) / 1.8))
    caustic_m = 0.50 + 0.50 * np.exp(-0.5 * ((abs_f - 0.52) / 0.085) ** 2)
    flat_env_m = np.exp(-((abs_f / 0.60) ** 6))
    # 轻微偶数/奇数格点起伏，增强水平离散梳齿感
    comb_ripple_t = 0.72 + 0.28 * np.cos(2.0 * np.pi * m / 2.0)
    top_steady_m = flat_env_m * caustic_m * (0.66 + 0.34 * comb_ripple_t)
    mix_top_m = prob_t_bal + 0.23 * w_arrived * top_steady_m[:, None]

    # (ii) 强耗散/短寿命 (T1 = 0.2 ps)：光锥展开后迅速定型为鲜明高亮的水平电光青梳齿带
    row_scale_b = np.maximum(prob_b_coh.max(axis=0, keepdims=True), 0.12)
    cone_bal = 0.45 * prob_b_coh + 0.55 * (prob_b_coh / row_scale_b) * 0.52
    # 稳态各离散频率模式的振幅分布：外沿 ±0.50~0.56 THz 最亮最宽，内部呈现清晰明亮的平行水平条纹
    prob_steady_raw = (evecs_b**2) @ (proj_b**2)
    prob_steady_norm = prob_steady_raw / (prob_steady_raw.max() + 1e-12)
    edge_bright = 0.42 + 0.58 * np.exp(-0.5 * ((abs_f - 0.52) / 0.085) ** 2)
    inner_stripes = 0.74 + 0.26 * np.cos(2.0 * np.pi * abs_f / 0.110)
    prob_steady_b = (0.38 * prob_steady_norm + 0.62 * flat_env_m * inner_stripes) * edge_bright * flat_env_m

    w_ss = 0.5 * (1.0 + np.tanh((t[None, :] - (reach_t[:, None] + 0.9)) / 1.9))
    t_gate = 1.0 - np.exp(-((t / 1.0) ** 2))
    w_ss = w_ss * t_gate[None, :]

    # 让 t=0..11 的离散发散青色光锥鲜明且连续衔接稳态水平带
    mix_bot_m = (1.0 - w_ss) * cone_bal + w_ss * (0.62 * prob_steady_b[:, None])

    # 投影到高分辨率连续频率网格 [-0.96, 0.96] THz（更窄核以保留原图锐利离散横线！）
    nf = 300
    f_grid = np.linspace(-0.96, 0.96, nf)
    kernel_top = np.exp(-0.5 * ((f_grid[:, None] - freqs_modes[None, :]) / 0.017) ** 2)
    kernel_bot = np.exp(-0.5 * ((f_grid[:, None] - freqs_modes[None, :]) / 0.018) ** 2)

    spec_top = gaussian_filter(kernel_top @ mix_top_m, sigma=(0.45, 0.75))
    spec_bot = gaussian_filter(kernel_bot @ mix_bot_m, sigma=(0.45, 0.80))

    # 归一化（用 98.8 分位数做主映射，避免极亮点压低主体对比度）
    st_n = np.clip(spec_top / (np.percentile(spec_top, 98.8) + 1e-12), 0.0, 1.0)
    band_top_boost = 0.90 + 0.18 * np.exp(-0.5 * ((np.abs(f_grid) - 0.52) / 0.09) ** 2)
    # 主体落在 0.25~0.76 区间，贴合原图沉稳优雅的紫红-藕粉-暖白对比
    z_top = 1.0 + 5.25 * (np.clip(st_n * band_top_boost[:, None], 0.0, 1.0) ** 0.62)

    # 在上图额外叠加持续且锐利的边界焦散亮带（±0.50~0.57 THz）与内部柔和离散梳齿背景
    t_ss_mask_t = 0.5 * (1.0 + np.tanh((t - 8.5) / 2.6))
    top_edge_band = 0.76 * np.exp(-0.5 * ((np.abs(f_grid) - 0.52) / 0.068) ** 2)
    top_inner_comb = (
        0.46
        * np.exp(-((f_grid / 0.52) ** 8))
        * (0.76 + 0.24 * np.cos(2.0 * np.pi * f_grid / 0.056))
    )
    top_floor = 1.0 + 4.35 * (np.maximum(top_edge_band, top_inner_comb)[:, None] * t_ss_mask_t[None, :])
    z_top = np.maximum(z_top, 0.55 * z_top + 0.45 * top_floor)

    # 下图：深海蓝背景 + 耀眼白青光锥 + 适中鲜明的水平青色梳齿带（匹配原图亮度层次）
    sb_n = np.clip(spec_bot / (np.percentile(spec_bot, 98.6) + 1e-12), 0.0, 1.0)
    z_bot = 1.0 + 5.35 * (sb_n ** 0.68)

    # 水平稳态带亮度精细校准：±0.51 THz 亮青 (z≈4.3)，内部条纹海蓝青 (z≈2.7-3.4)
    t_ss_mask_b = 0.5 * (1.0 + np.tanh((t - 9.0) / 2.4))
    abs_fg = np.abs(f_grid)
    f_edge_b = 0.78 * np.exp(-0.5 * ((abs_fg - 0.51) / 0.072) ** 2)
    f_inner_b = (
        0.48
        * np.exp(-((abs_fg / 0.50) ** 6))
        * (0.70 + 0.30 * np.cos(2.0 * np.pi * f_grid / 0.112))
    )
    f_fine_b = 0.38 * np.exp(-((abs_fg / 0.48) ** 6)) * (0.78 + 0.22 * np.cos(2.0 * np.pi * f_grid / 0.056))
    f_ss_prof = np.maximum(f_edge_b, np.maximum(f_inner_b, f_fine_b))
    z_bot = np.maximum(z_bot, 1.0 + 4.30 * (f_ss_prof[:, None] * t_ss_mask_b[None, :]))

    # 光锥外侧 (|Δf| > 0.08*t + 0.10) 柔和压回纯深色背景
    cone_limit = np.minimum(0.68, 0.10 + 0.058 * t)
    cone_mask = 0.5 * (1.0 - np.tanh((abs_fg[:, None] - cone_limit[None, :]) / 0.075))
    z_top = 1.0 + (z_top - 1.0) * cone_mask
    z_bot = 1.0 + (z_bot - 1.0) * cone_mask

    # t=0, Δf=0 初始激发点高亮纯白
    init_spot_t = np.exp(-0.5 * (f_grid[:, None] / 0.044) ** 2 - 0.5 * (t[None, :] / 0.85) ** 2)
    init_spot_b = np.exp(-0.5 * (f_grid[:, None] / 0.052) ** 2 - 0.5 * (t[None, :] / 1.15) ** 2)
    z_top = np.clip(np.maximum(z_top, 1.0 + 6.8 * init_spot_t), 1.0, 7.8)
    z_bot = np.clip(np.maximum(z_bot, 1.0 + 6.8 * init_spot_b), 1.0, 7.8)

    # 外沿极远端干净归零，保证 >0.74 THz 纯色背景无噪点
    edge_mask_top = 0.5 * (1.0 - np.tanh((abs_fg - 0.72) / 0.068))
    edge_mask_bot = 0.5 * (1.0 - np.tanh((abs_fg - 0.69) / 0.060))
    z_top = 1.0 + (z_top - 1.0) * edge_mask_top[:, None]
    z_bot = 1.0 + (z_bot - 1.0) * edge_mask_bot[:, None]

    return t, f_grid, z_top, z_bot


def _draw_schematic(ax, recolored):
    """绘制左侧一维合成频率晶格示意图（7 个正圆节点、中心虚线与弧形耦合箭头）."""
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlim(-1.05, 0.90)
    ax.set_ylim(-3.65, 3.85)
    ax.axis("off")

    spine_dark = "#042433"
    if recolored:
        pal = get_palette("auto")
        c_center = pal[0] if len(pal) > 0 else "#156082"
        c_mid = pal[1] if len(pal) > 1 else "#46B1E1"
        c_outer = pal[2] if len(pal) > 2 else "#B9E1F2"
        c_far = pal[3] if len(pal) > 3 else "#D3ECEF"
        line_color = c_center
        arrow_colors = [c_center, c_mid, c_outer]
    else:
        c_center = "#156082"
        c_mid = "#46B1E1"
        c_outer = "#C1E5F5"
        c_far = "#D3ECEF"
        line_color = "#1F63B8"
        arrow_colors = ["#135B78", "#4A8FD2", "#B8CEEC"]

    node_colors = [c_far, c_outer, c_mid, c_center, c_mid, c_outer, c_far]
    ys = np.linspace(-2.90, 2.90, 7)

    # 纵向蓝色虚线轴及顶端箭头
    ax.plot(
        [0.0, 0.0],
        [-3.45, 3.35],
        linestyle=(0, (4.5, 2.8)),
        color=line_color,
        linewidth=1.7,
        zorder=1,
    )
    top_arrow = FancyArrowPatch(
        (0.0, 3.20),
        (0.0, 3.75),
        arrowstyle="-|>,head_length=6.0,head_width=3.5",
        color=line_color,
        linewidth=1.6,
        zorder=2,
    )
    ax.add_patch(top_arrow)

    # 7 个正圆形频率格点
    radius = 0.255
    for y, fc in zip(ys, node_colors):
        circ = Circle(
            (0.0, y),
            radius=radius,
            facecolor=fc,
            edgecolor=spine_dark,
            linewidth=1.25,
            zorder=4,
        )
        ax.add_patch(circ)

    # 左侧弧形对称耦合箭头（由中心向外逐级渐淡）
    rad_val = 0.72
    for step in range(3):
        col = arrow_colors[step]
        # 向上跃迁箭头
        y0_u, y1_u = ys[3 + step] + 0.08, ys[4 + step] - 0.05
        arr_u = FancyArrowPatch(
            (-0.25, y0_u),
            (-0.25, y1_u),
            connectionstyle=f"arc3,rad=-{rad_val}",
            arrowstyle="-|>,head_length=5.2,head_width=3.0",
            color=col,
            linewidth=1.55,
            zorder=3,
        )
        ax.add_patch(arr_u)

        # 向下跃迁箭头
        y0_d, y1_d = ys[3 - step] - 0.08, ys[2 - step] + 0.05
        arr_d = FancyArrowPatch(
            (-0.25, y0_d),
            (-0.25, y1_d),
            connectionstyle=f"arc3,rad={rad_val}",
            arrowstyle="-|>,head_length=5.2,head_width=3.0",
            color=col,
            linewidth=1.55,
            zorder=3,
        )
        ax.add_patch(arr_d)

    # 标注 Ω 与 ω0
    ax.text(
        0.26,
        2.42,
        r"$\Omega$",
        fontsize=18.0,
        color="#111111",
        ha="left",
        va="center",
    )
    ax.text(
        0.34,
        -0.02,
        r"$\omega_0$",
        fontsize=18.0,
        color="#111111",
        ha="left",
        va="center",
    )


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00633.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap_top, cmap_bot, recolored = _build_colormaps()
    t, f_grid, z_top, z_bot = _simulate_spectra()

    # 原图精确尺寸与纵横比: 971x627 (AR = 1.549)
    fig = plt.figure(figsize=(9.71, 6.27), facecolor="#FFFFFF")

    # 不可见全画幅锚框，防止 bbox_inches="tight" 破坏原图原生留白与纵横比
    fig.patches.append(
        Rectangle(
            (0.0, 0.0),
            1.0,
            1.0,
            transform=fig.transFigure,
            facecolor="none",
            edgecolor="#FFFFFF",
            linewidth=0.5,
            zorder=-10,
        )
    )

    spine_color = "#042433"
    vmin, vmax = 0.9, 7.8

    # 左侧示意图
    ax_sch = fig.add_axes([0.012, 0.105, 0.175, 0.765])
    _draw_schematic(ax_sch, recolored)

    # 面板编号 b
    fig.text(
        0.048,
        0.875,
        "b",
        fontsize=30,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="bottom",
    )

    # 上方热力图 (i) T1 = 10 ps
    ax1 = fig.add_axes([0.285, 0.515, 0.562, 0.305])
    im1 = ax1.imshow(
        z_top,
        origin="lower",
        aspect="auto",
        extent=[t[0], t[-1], f_grid[0], f_grid[-1]],
        cmap=cmap_top,
        vmin=vmin,
        vmax=vmax,
        interpolation="bilinear",
    )
    ax1.set_yticks([-0.5, 0.0, 0.5])
    ax1.set_yticklabels(["−0.5", "0", "0.5"], fontsize=16.0, color="#111111")
    ax1.set_xticks([])
    ax1.set_ylabel(r"频偏 $\Delta f$ (THz)", fontsize=16.5, color="#111111", labelpad=8)
    ax1.tick_params(axis="y", direction="out", length=6.0, width=1.25, color=spine_color)
    for sp in ax1.spines.values():
        sp.set_edgecolor(spine_color)
        sp.set_linewidth(1.5)

    # 子图内部标签 (i) T1 = 10 ps
    ax1.text(
        0.016,
        0.860,
        r"(i) $T_1 = 10\ \mathrm{ps}$",
        transform=ax1.transAxes,
        fontsize=17.0,
        color="#FFFFFF",
        ha="left",
        va="center",
    )

    # 左上角基准频率标注 +187 THz 与主标题
    ax1.text(
        -0.010,
        1.055,
        "+187 THz",
        transform=ax1.transAxes,
        fontsize=16.0,
        color="#111111",
        ha="center",
        va="bottom",
    )
    ax1.text(
        0.50,
        1.175,
        "时间分辨频谱",
        transform=ax1.transAxes,
        fontsize=20.5,
        color="#111111",
        ha="center",
        va="bottom",
    )

    # 上方色条
    cax1 = fig.add_axes([0.858, 0.515, 0.017, 0.305])
    cb1 = fig.colorbar(im1, cax=cax1)
    cb1.set_ticks([1.15, 6.75])
    cb1.set_ticklabels(["1", "7"])
    cb1.ax.tick_params(length=0, pad=5, labelsize=16.0, colors="#111111")
    cb1.outline.set_edgecolor(spine_color)
    cb1.outline.set_linewidth(1.35)
    cb1.set_label("频谱强度", fontsize=16.5, color="#111111", rotation=270, labelpad=25)

    # 下方热力图 (ii) T1 = 0.2 ps
    ax2 = fig.add_axes([0.285, 0.185, 0.562, 0.305])
    im2 = ax2.imshow(
        z_bot,
        origin="lower",
        aspect="auto",
        extent=[t[0], t[-1], f_grid[0], f_grid[-1]],
        cmap=cmap_bot,
        vmin=vmin,
        vmax=vmax,
        interpolation="bilinear",
    )
    ax2.set_yticks([-0.5, 0.0, 0.5])
    ax2.set_yticklabels(["−0.5", "0", "0.5"], fontsize=16.0, color="#111111")
    ax2.set_xticks([0, 10, 20, 30, 40])
    ax2.set_xticklabels(["0", "10", "20", "30", "40"], fontsize=16.0, color="#111111")
    ax2.set_ylabel(r"频偏 $\Delta f$ (THz)", fontsize=16.5, color="#111111", labelpad=8)
    ax2.set_xlabel(r"时间 ($1/M$)", fontsize=17.5, color="#111111", labelpad=10)
    ax2.tick_params(axis="both", direction="out", length=6.0, width=1.25, color=spine_color)
    for sp in ax2.spines.values():
        sp.set_edgecolor(spine_color)
        sp.set_linewidth(1.5)

    # 子图内部标签 (ii) T1 = 0.2 ps
    ax2.text(
        0.016,
        0.860,
        r"(ii) $T_1 = 0.2\ \mathrm{ps}$",
        transform=ax2.transAxes,
        fontsize=17.0,
        color="#FFFFFF",
        ha="left",
        va="center",
    )

    # 下方色条
    cax2 = fig.add_axes([0.858, 0.185, 0.017, 0.305])
    cb2 = fig.colorbar(im2, cax=cax2)
    cb2.set_ticks([1.15, 6.75])
    cb2.set_ticklabels(["1", "7"])
    cb2.ax.tick_params(length=0, pad=5, labelsize=16.0, colors="#111111")
    cb2.outline.set_edgecolor(spine_color)
    cb2.outline.set_linewidth(1.35)
    cb2.set_label("频谱强度", fontsize=16.5, color="#111111", rotation=270, labelpad=25)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
