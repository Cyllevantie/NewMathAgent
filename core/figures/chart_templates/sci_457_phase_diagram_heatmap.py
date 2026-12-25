# -*- coding: utf-8 -*-
"""d00457: 二维相图热图与堆叠能谱曲线（1:1 Nature 顶刊复刻，中文化与去专词化）."""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from scipy.ndimage import gaussian_filter1d

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_colormaps():
    """构建默认原图精确双极色谱，并支持环境变量换色钩子。"""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = (
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )

    if env_cmap:
        base_cmap = plt.get_cmap(env_cmap)
        line_cmap = base_cmap
        heat_cmap = base_cmap
        spec_cmap = base_cmap
        return line_cmap, heat_cmap, spec_cmap

    if env_pal:
        pal = get_palette("auto")
        if len(pal) >= 3:
            c = mcolors.LinearSegmentedColormap.from_list("nma_custom", pal[:6], N=256)
            return c, c, c

    # 原图精确采样色谱（Nature coolwarm 风格：深靛蓝 -> 浅蓝 -> 灰白 -> 桃橙 -> 砖红 -> 深绯红）
    line_stops = [
        (0.00, "#384CC2"),
        (0.16, "#5C80F2"),
        (0.32, "#9CC0FD"),
        (0.50, "#D8D6D8"),
        (0.68, "#F2BA9D"),
        (0.84, "#DF6751"),
        (1.00, "#A90723"),
    ]
    heat_stops = [
        (0.00, "#384EC2"),
        (0.14, "#5E84F3"),
        (0.28, "#8FB4FD"),
        (0.42, "#C8D0EA"),
        (0.50, "#DBDBDF"),
        (0.60, "#EDCBBB"),
        (0.73, "#EC8C6F"),
        (0.86, "#D85849"),
        (1.00, "#BD2D32"),
    ]
    spec_stops = [
        (0.00, "#3A52C4"),
        (0.17, "#648EEF"),
        (0.35, "#A5C7FA"),
        (0.52, "#E3D6CD"),
        (0.68, "#F4B091"),
        (0.84, "#EA745B"),
        (1.00, "#AE0B26"),
    ]
    line_cmap = mcolors.LinearSegmentedColormap.from_list("ref_line", line_stops, N=256)
    heat_cmap = mcolors.LinearSegmentedColormap.from_list("ref_heat", heat_stops, N=256)
    spec_cmap = mcolors.LinearSegmentedColormap.from_list("ref_spec", spec_stops, N=256)
    return line_cmap, heat_cmap, spec_cmap


def _tc_onset_data():
    """Panel c 起始转变温度数据点。"""
    xs = np.array([
        0.100, 0.140, 0.160, 0.165, 0.170, 0.180, 0.200, 0.220,
        0.240, 0.260, 0.280, 0.300, 0.320, 0.330, 0.340, 0.360,
        0.380, 0.400, 0.450,
    ])
    tcs = np.array([
        15.0, 22.8, 24.7, 26.2, 28.1, 26.1, 34.0, 34.4,
        27.6, 26.7, 25.4, 22.8, 20.3, 19.8, 18.0, 15.6,
        13.3, 8.6, 2.0,
    ])
    return xs, tcs


def _t_upturn_data():
    """Panel c 回升温度数据点。"""
    xs = np.array([0.450, 0.500, 0.550, 0.600])
    tus = np.array([11.2, 12.6, 10.6, 10.5])
    return xs, tus


def _synthesize_rho_curve(T, x, tc=0.0, slope_pow=1.18, r0=0.25, upturn_amp=0.0,
                          upturn_T=16.0, trans_w=2.0, drop_to_zero=True):
    """生成物理一致的归一化电阻率曲线 rho(T)/rho(300K)。"""
    t = T / 300.0
    base = r0 + (1.0 - r0) * (t ** slope_pow)
    if upturn_amp > 0:
        # 低温回升特征（近似对数/指数增强）
        up = upturn_amp * np.exp(-T / upturn_T) * (1.0 - np.exp(-(300.0 - T) / 40.0))
        base = base + up
    if drop_to_zero and tc > 0:
        # 平滑 Sigmoid 转变
        sw = 0.5 * (1.0 + np.tanh((T - (tc - 1.5)) / trans_w))
        base = base * sw
    # 严格归一化到 T=300K 处为 1.0
    norm_val = base[-1] if base[-1] > 1e-9 else 1.0
    return base / norm_val


def _voigt_approx(x, x0, sigma, gamma):
    """伪 Voigt 线型（无需额外依赖）。"""
    g = np.exp(-0.5 * ((x - x0) / sigma) ** 2)
    l = 1.0 / (1.0 + ((x - x0) / gamma) ** 2)
    return 0.45 * g + 0.55 * l


def _build_spectrum(E, peak_shift, amp_scale, noise_rng, noise_lvl=0.0025):
    """生成单条 M5/M4 吸收边多峰谱线。"""
    # M5 主峰及两侧多重态肩峰（相对 1121.0 eV 定义）
    m5_center = 1121.0 + peak_shift
    y = np.zeros_like(E)
    m5_components = [
        (-4.5, 0.085, 0.65, 0.70),
        (-3.2, 0.130, 0.85, 0.90),
        (-1.6, 0.145, 0.75, 0.80),
        (0.0,  0.920, 0.62, 0.72),
        (1.4,  0.140, 0.65, 0.70),
        (3.1,  0.220, 0.68, 0.78),
        (4.8,  0.075, 0.95, 1.05),
        (6.4,  0.032, 1.20, 1.30),
    ]
    for dE, a, sig, gam in m5_components:
        y += a * _voigt_approx(E, m5_center + dE, sig, gam)

    # M4 次峰及伴峰（相对 1147.3 eV 定义，峰高约为 M5 的 0.30 倍以严格对齐原图）
    m4_center = 1147.3 + peak_shift * 0.88
    m4_components = [
        (-2.6, 0.042, 0.80, 0.90),
        (-1.1, 0.095, 0.90, 1.00),
        (0.0,  0.245, 0.95, 1.15),
        (1.4,  0.062, 1.10, 1.20),
        (3.5,  0.050, 0.95, 1.10),
        (5.4,  0.022, 1.20, 1.35),
    ]
    for dE, a, sig, gam in m4_components:
        y += a * _voigt_approx(E, m4_center + dE, sig, gam)

    # 边缘台阶背景
    y += 0.028 * (0.5 * (1.0 + np.tanh((E - m5_center) / 1.5)))
    y += 0.015 * (0.5 * (1.0 + np.tanh((E - m4_center) / 2.2)))

    # 归一化主峰高并加微弱实验噪声
    y = y * amp_scale
    y += noise_rng.normal(0.0, noise_lvl, size=E.shape)
    return y


def _build_panel_c_field(xs_dense, T_dense):
    """基于物理一致样本浓度构建二维归一化电阻率热图场。"""
    tc_xs, tc_vals = _tc_onset_data()
    tu_xs, tu_vals = _t_upturn_data()

    # 与原图一致的离散样品浓度采样列（产生自然纵向渐变条纹）
    sample_x = np.array([
        0.100, 0.122, 0.140, 0.155, 0.160, 0.165, 0.170, 0.180,
        0.200, 0.220, 0.240, 0.260, 0.280, 0.300, 0.320, 0.330,
        0.340, 0.360, 0.380, 0.400, 0.425, 0.450, 0.500, 0.550, 0.600,
    ])
    # 每列对应的 (r0, slope_pow, tc_edge, trans_w, upturn_amp, upturn_T)
    # r0 控制 30K 附近低温残余相对电阻率，slope_pow 控制中高温色深
    params = {
        0.100: (0.48, 0.65, 10.0, 3.8, 0.06, 18.0),
        0.122: (0.37, 0.72, 11.5, 4.8, 0.09, 22.0),
        0.140: (0.26, 0.76, 19.5, 3.6, 0.05, 22.0),
        0.155: (0.52, 0.88, 20.5, 2.8, 0.00, 15.0),
        0.160: (0.56, 0.94, 19.5, 2.6, 0.00, 15.0),
        0.165: (0.56, 0.98, 22.0, 2.4, 0.00, 15.0),
        0.170: (0.54, 1.02, 24.5, 2.2, 0.00, 15.0),
        0.180: (0.55, 1.04, 24.0, 2.4, 0.00, 15.0),
        0.200: (0.53, 1.00, 28.5, 2.6, 0.00, 15.0),
        0.220: (0.54, 1.03, 29.0, 2.4, 0.00, 15.0),
        0.240: (0.52, 1.06, 23.0, 2.6, 0.00, 15.0),
        0.260: (0.53, 1.03, 22.5, 2.5, 0.00, 15.0),
        0.280: (0.51, 1.00, 21.0, 2.5, 0.00, 15.0),
        0.300: (0.50, 1.06, 18.5, 2.6, 0.00, 15.0),
        0.320: (0.49, 1.10, 16.5, 2.5, 0.00, 15.0),
        0.330: (0.48, 1.13, 15.5, 2.4, 0.00, 15.0),
        0.340: (0.49, 1.16, 14.0, 2.4, 0.00, 15.0),
        0.360: (0.47, 1.10, 11.5, 2.6, 0.00, 15.0),
        0.380: (0.46, 1.06,  9.2, 2.4, 0.00, 15.0),
        0.400: (0.46, 1.10,  0.0, 2.0, 0.03, 16.0),
        0.425: (0.44, 1.16,  0.0, 2.0, 0.04, 16.0),
        0.450: (0.43, 1.24,  0.0, 2.0, 0.05, 16.0),
        0.500: (0.44, 1.28,  0.0, 2.0, 0.05, 16.0),
        0.550: (0.42, 1.32,  0.0, 2.0, 0.05, 15.0),
        0.600: (0.43, 1.26,  0.0, 2.0, 0.06, 16.0),
    }

    mat_samples = np.zeros((len(T_dense), len(sample_x)))
    for j, x in enumerate(sample_x):
        r0, sp, tc_edge, tw, ua, uT = params[x]
        # 相对于 150 K 处归一化
        t150 = T_dense / 150.0
        vals = r0 + (1.0 - r0) * (t150 ** sp)
        if ua > 0:
            vals = vals + ua * np.exp(-T_dense / uT) * (1.0 - t150)
        # 0.14 处低温略带浅蓝晕影（还原原图细节，延伸至 ~65K）
        if abs(x - 0.140) < 1e-4:
            vals = vals - 0.17 * np.exp(-((T_dense - 40.0) / 24.0) ** 2)
        elif abs(x - 0.122) < 1e-4:
            vals = vals - 0.09 * np.exp(-((T_dense - 34.0) / 20.0) ** 2)
        # 转变穹顶区平滑骤降
        if tc_edge > 0:
            # 对穹顶内部制造紧凑深蓝基底
            sw = 0.5 * (1.0 + np.tanh((T_dense - tc_edge) / tw))
            vals = vals * sw
        else:
            # 非超导区（x >= 0.425）底部保持柔和浅灰蓝过渡
            low_t_dip = 0.04 * np.exp(-T_dense / 28.0)
            vals = vals - low_t_dip
        # 严格归一化到 T=150K 为 1.0
        vals = np.clip(vals / vals[-1], 0.0, 1.0)
        mat_samples[:, j] = vals

    # 对样品列在 x 方向线性插值得到密集二维场
    field = np.zeros((len(T_dense), len(xs_dense)))
    for i in range(len(T_dense)):
        field[i, :] = np.interp(xs_dense, sample_x, mat_samples[i, :])

    # 沿 x 方向极轻微平滑以消除硬折角同时保留纵向特征条纹
    field = gaussian_filter1d(field, sigma=1.1, axis=1)
    # 低温转变穹顶边界处适当增强对比度，使其贴合原始相图锐利蓝色穹顶
    dome_top = np.interp(xs_dense, tc_xs, tc_vals)
    # 仅在 x <= 0.39 范围内，低于 (dome_top - 6K) 的深蓝核保持浓郁蓝色
    X_grid, T_grid = np.meshgrid(xs_dense, T_dense)
    core_mask = (X_grid >= 0.12) & (X_grid <= 0.388) & (T_grid <= dome_top - 7.5)
    # 略微柔化边缘
    field = np.where(core_mask, field * 0.65, field)
    # 重新按行轻微平滑
    field = gaussian_filter1d(field, sigma=0.8, axis=0)
    field = np.clip(field, 0.0, 1.0)
    return field


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    line_cmap, heat_cmap, spec_cmap = _build_colormaps()
    rng = np.random.default_rng(42)

    # 精确匹配原图 1511x2324 (AR = 0.6502) 纵横比与分栏几何位置
    fig = plt.figure(figsize=(6.5, 10.0), facecolor="#FFFFFF")

    # =========================================================================
    # Panel a: 归一化电阻率-温度曲线族
    # =========================================================================
    ax_a = fig.add_axes([0.072, 0.520, 0.278, 0.455])
    T_a = np.linspace(2.0, 300.0, 420)

    # 两条低温发散的绝缘曲线 (x=0, 0.03)
    ins_1 = 1.0 + 1.05 * ((300.0 - T_a) / 300.0) ** 3.8 + 0.08 * ((300.0 - T_a) / 300.0)
    ins_1 = np.where(T_a > 210, 1.0 + 0.38 * ((300.0 - T_a) / 85.0) ** 1.4, np.nan)
    ins_2 = 1.0 + 0.32 * (np.exp((300.0 - T_a) / 100.0) - 1.0) * 0.065
    # 重新构造一条平滑上扬、在 T≈65K 处超过 1.32 的曲线
    ins_2 = 1.0 + 0.35 * ((300.0 - T_a) / 235.0) ** 3.2
    ax_a.plot(T_a, ins_1, color=line_cmap(0.00), lw=1.05, zorder=2)
    ax_a.plot(T_a, ins_2, color=line_cmap(0.08), lw=1.05, zorder=2)

    # 过渡区含微弱回升后骤降的超导曲线 (x≈0.08)
    y_008 = _synthesize_rho_curve(
        T_a, 0.08, tc=11.0, slope_pow=1.22, r0=0.45, upturn_amp=0.11, upturn_T=28.0, trans_w=2.5
    )
    ax_a.plot(T_a, y_008, color=line_cmap(0.13), lw=1.0, zorder=3)

    # 一批不同浓度下的超导曲线（蓝 -> 浅蓝 -> 灰白）
    sc_configs = [
        (0.12, 13.5, 1.15, 0.39, 0.00, 18.0, 1.8),
        (0.15, 19.0, 1.35, 0.14, 0.00, 18.0, 2.0),
        (0.17, 24.5, 1.25, 0.34, 0.00, 18.0, 1.8),
        (0.19, 27.5, 1.18, 0.37, 0.00, 18.0, 1.7),
        (0.22, 30.5, 1.16, 0.39, 0.00, 18.0, 1.7),
        (0.25, 25.0, 1.12, 0.36, 0.00, 18.0, 1.8),
        (0.28, 22.0, 1.14, 0.33, 0.00, 18.0, 1.9),
        (0.31, 18.5, 1.20, 0.30, 0.00, 18.0, 2.0),
        (0.34, 15.0, 1.25, 0.28, 0.00, 18.0, 2.0),
        (0.37, 11.5, 1.28, 0.26, 0.00, 18.0, 2.0),
        (0.40,  7.0, 1.30, 0.24, 0.03, 14.0, 1.8),
    ]
    for x_val, tc, sp, r0, ua, uT, tw in sc_configs:
        y = _synthesize_rho_curve(
            T_a, x_val, tc=tc, slope_pow=sp, r0=r0, upturn_amp=ua, upturn_T=uT, trans_w=tw
        )
        # 按原图视觉稍作区分：较低 x 在蓝区，靠近 0.40 过渡至浅橙
        c_pos = np.clip(x_val / 0.60, 0.0, 1.0)
        ax_a.plot(T_a, y, color=line_cmap(c_pos), lw=0.95, zorder=4)

    # 一条较浅蓝、在 T=20K 附近较快归零的曲线（还原原图最左侧淡蓝落差）
    y_dip = _synthesize_rho_curve(T_a, 0.14, tc=27.0, slope_pow=1.18, r0=0.43, trans_w=1.3)
    ax_a.plot(T_a, y_dip, color=line_cmap(0.22), lw=0.9, alpha=0.85, zorder=3)

    # 高浓度区呈现低温轻微回升的橙-红-深红曲线 (x=0.43 ~ 0.60)
    up_configs = [
        (0.43, 1.18, 0.34, 0.08, 18.0),
        (0.47, 1.25, 0.28, 0.06, 16.0),
        (0.51, 1.30, 0.26, 0.06, 16.0),
        (0.55, 1.36, 0.23, 0.06, 15.0),
        (0.60, 1.42, 0.20, 0.06, 13.0),
    ]
    for x_val, sp, r0, ua, uT in up_configs:
        y = _synthesize_rho_curve(
            T_a, x_val, tc=0.0, slope_pow=sp, r0=r0, upturn_amp=ua, upturn_T=uT, drop_to_zero=False
        )
        c_pos = np.clip(x_val / 0.60, 0.0, 1.0)
        lw = 1.20 if x_val >= 0.59 else 1.00
        ax_a.plot(T_a, y, color=line_cmap(c_pos), lw=lw, zorder=5)

    # 额外两条贴近 0.40 的橙色回升过渡曲线（复刻原图 y≈0.25-0.37 处交叉束）
    y_extra1 = _synthesize_rho_curve(
        T_a, 0.45, tc=0.0, slope_pow=1.28, r0=0.36, upturn_amp=0.07, upturn_T=20.0, drop_to_zero=False
    )
    y_extra2 = _synthesize_rho_curve(
        T_a, 0.41, tc=0.0, slope_pow=1.18, r0=0.25, upturn_amp=0.07, upturn_T=17.0, drop_to_zero=False
    )
    ax_a.plot(T_a, y_extra1, color=line_cmap(0.75), lw=0.95, zorder=4)
    ax_a.plot(T_a, y_extra2, color=line_cmap(0.65), lw=0.95, zorder=4)

    ax_a.set_xlim(0, 300)
    ax_a.set_ylim(0, 1.32)
    ax_a.set_xticks([0, 100, 200, 300])
    ax_a.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2])
    ax_a.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0", "1.2"])
    ax_a.set_xlabel(r"$T\ (\mathrm{K})$", fontsize=8.5, labelpad=4)
    ax_a.set_ylabel(r"$\rho/\rho_{300\mathrm{K}}$", fontsize=8.5, labelpad=4)
    ax_a.tick_params(axis="both", which="major", direction="in", length=3.5, width=0.65, labelsize=8.0)
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_linewidth(0.7)
    ax_a.spines["bottom"].set_linewidth(0.7)

    # Panel a 内部迷你竖直色条
    cax_a = ax_a.inset_axes([0.725, 0.042, 0.102, 0.232])
    norm_a = mcolors.Normalize(vmin=0.0, vmax=0.60)
    sm_a = plt.cm.ScalarMappable(cmap=line_cmap, norm=norm_a)
    sm_a.set_array([])
    cb_a = fig.colorbar(sm_a, cax=cax_a, orientation="vertical")
    cb_a.set_ticks([0.0, 0.60])
    cb_a.set_ticklabels(["0", "0.60"])
    cb_a.ax.tick_params(axis="y", length=0, pad=3.0, labelsize=8.0)
    cb_a.outline.set_linewidth(0.65)
    cb_a.outline.set_edgecolor("#222222")
    cax_a.set_title(r"组分 $x$", fontsize=8.2, pad=7.0, loc="center")

    # =========================================================================
    # Panel b: 堆叠吸收边能谱曲线 + 右上角峰位趋势插图
    # =========================================================================
    ax_b = fig.add_axes([0.440, 0.520, 0.528, 0.455])
    E = np.linspace(1110.0, 1160.0, 750)

    # 7 条堆叠谱线（x, 基线偏移, 峰位偏移, 振幅系数, 噪声）
    spectra_cfg = [
        (0.00, 0.045,  0.60, 0.000, 0.0020),
        (0.10, 0.130,  0.48, 0.415, 0.0028),
        (0.22, 0.250,  0.30, 0.435, 0.0028),
        (0.32, 0.375,  0.17, 0.445, 0.0028),
        (0.40, 0.495, -0.10, 0.450, 0.0028),
        (0.50, 0.618, -0.22, 0.460, 0.0028),
        (0.60, 0.742, -0.39, 0.465, 0.0028),
    ]

    for x_val, offset, pshift, ascale, nlvl in spectra_cfg:
        if ascale == 0.0:
            y = np.full_like(E, offset) + rng.normal(0.0, nlvl, size=E.shape)
            # 略带极微弱缓慢漂移
            y += 0.003 * np.sin((E - 1110.0) * 0.12)
        else:
            y = offset + _build_spectrum(E, pshift, ascale, rng, nlvl)
        c_pos = np.clip(x_val / 0.60, 0.0, 1.0)
        ax_b.plot(E, y, color=spec_cmap(c_pos), lw=1.35, zorder=3 + int(x_val * 10))

        # 右侧尾端浓度标注（避开曲线尾端）
        lbl_y = offset + (0.018 if x_val == 0.0 else 0.042 if x_val < 0.60 else 0.056)
        if x_val == 0.0:
            ax_b.text(1156.2, offset + 0.020, "0", fontsize=8.0, ha="center", va="bottom", color="#1A1A1A")
        elif x_val == 0.60:
            ax_b.text(1156.2, offset + 0.045, "$x = 0.60$", fontsize=8.0, ha="center", va="bottom", color="#1A1A1A")
            ax_b.text(1156.2, offset + 0.105, r"$\mathrm{SCE}_x$", fontsize=8.2, ha="center", va="bottom", color="#1A1A1A")
        else:
            ax_b.text(1156.2, offset + 0.040, f"{x_val:.2f}", fontsize=8.0, ha="center", va="bottom", color="#1A1A1A")

    # 谱峰与吸收边文字标注
    ax_b.text(1111.3, 1.66, r"Eu-$M$ 吸收边", fontsize=8.6, ha="left", va="center", color="#1A1A1A")
    ax_b.text(1120.7, 1.21, r"Eu-$M_5$", fontsize=8.6, ha="center", va="bottom", color="#1A1A1A")
    ax_b.text(1142.3, 0.89, r"Eu-$M_4$", fontsize=8.6, ha="center", va="bottom", color="#1A1A1A")

    ax_b.set_xlim(1110, 1160)
    ax_b.set_ylim(-0.04, 1.76)
    ax_b.set_xticks([1110, 1120, 1130, 1140, 1150, 1160])
    ax_b.set_xticklabels(["1,110", "1,120", "1,130", "1,140", "1,150", "1,160"])
    ax_b.set_yticks([0.0, 0.35, 0.70, 1.05, 1.40, 1.75])
    ax_b.set_yticklabels([])
    ax_b.set_xlabel("光子能量 (eV)", fontsize=8.5, labelpad=4)
    ax_b.set_ylabel("强度 (a.u.)", fontsize=8.5, labelpad=4)
    ax_b.tick_params(axis="both", which="major", direction="in", length=3.5, width=0.65, labelsize=8.0)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.7)
    ax_b.spines["bottom"].set_linewidth(0.7)

    # Panel b 右上角插图：M5 峰位随浓度 x 变化趋势
    ax_ins = ax_b.inset_axes([0.505, 0.708, 0.475, 0.258])
    ins_x = np.array([0.10, 0.22, 0.32, 0.40, 0.50, 0.60])
    ins_y = np.array([1121.46, 1121.29, 1121.18, 1120.89, 1120.79, 1120.61])
    ins_err = np.array([0.14, 0.08, 0.06, 0.10, 0.06, 0.05])

    ax_ins.plot(ins_x, ins_y, color="#262626", lw=0.95, zorder=2)
    for xv, yv, ev in zip(ins_x, ins_y, ins_err):
        col = spec_cmap(np.clip(xv / 0.60, 0.0, 1.0))
        ax_ins.errorbar(
            xv, yv, yerr=ev, fmt="o", markersize=4.6,
            mfc="#FFFFFF", mec=col, mew=1.15,
            ecolor=col, elinewidth=0.95, capsize=1.8, capthick=0.85, zorder=4
        )

    ax_ins.set_xlim(0.0, 0.64)
    ax_ins.set_ylim(1120.0, 1121.95)
    ax_ins.set_xticks([0.0, 0.10, 0.20, 0.30, 0.40, 0.50, 0.60])
    ax_ins.set_xticklabels(["0", "0.10", "0.20", "0.30", "0.40", "0.50", "0.60"], rotation=45, ha="right", rotation_mode="anchor")
    ax_ins.set_yticks([1120, 1121])
    ax_ins.set_yticklabels(["1,120", "1,121"])
    ax_ins.set_xlabel(r"掺杂浓度 $x$", fontsize=7.8, labelpad=3.0)
    ax_ins.set_ylabel("峰位 (eV)", fontsize=7.8, labelpad=2.5)
    ax_ins.tick_params(axis="x", which="major", direction="in", length=3.0, width=0.65, labelsize=7.4, pad=4.0)
    ax_ins.tick_params(axis="y", which="major", direction="in", length=3.0, width=0.65, labelsize=7.4, pad=3.0)
    ax_ins.spines["top"].set_visible(False)
    ax_ins.spines["right"].set_visible(False)
    ax_ins.spines["left"].set_linewidth(0.65)
    ax_ins.spines["bottom"].set_linewidth(0.65)
    ax_ins.patch.set_alpha(0.0)

    leg_ins = [
        Line2D([0], [0], color="#262626", lw=0.95, marker="o", markersize=4.5,
               mfc="#FFFFFF", mec="#262626", mew=0.9, label=r"Eu-$M_5$")
    ]
    ax_ins.legend(handles=leg_ins, loc="upper left", bbox_to_anchor=(0.02, 1.03),
                  frameon=False, fontsize=7.8, handlelength=1.7, handletextpad=0.45)

    # =========================================================================
    # Panel c: 二维相图热图与特征温度标记
    # =========================================================================
    ax_c = fig.add_axes([0.075, 0.042, 0.803, 0.406])
    xs_dense = np.linspace(0.10, 0.60, 420)
    T_dense = np.linspace(0.0, 150.0, 320)
    field = _build_panel_c_field(xs_dense, T_dense)

    im = ax_c.imshow(
        field,
        origin="lower",
        aspect="auto",
        extent=[0.10, 0.60, 0.0, 150.0],
        cmap=heat_cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
        zorder=1,
    )

    tc_xs, tc_vals = _tc_onset_data()
    tu_xs, tu_vals = _t_upturn_data()

    # 起始转变温度：黑边白心大圆点（clip_on=False 保持边界圆完整）
    ax_c.scatter(
        tc_xs, tc_vals, s=78, facecolor="#FFFFFF", edgecolor="#000000",
        linewidth=1.50, zorder=5, clip_on=False, label=r"起始温度 $T_{\mathrm{c,onset}}$"
    )
    # 回升温度：浅蓝边白心六边形
    ax_c.scatter(
        tu_xs, tu_vals, s=100, marker="h", facecolor="#FFFFFF", edgecolor="#9CD0F8",
        linewidth=1.60, zorder=5, clip_on=False, label=r"回升温度 $T_{\mathrm{upturn}}$"
    )

    ax_c.set_xlim(0.10, 0.60)
    ax_c.set_ylim(0.0, 150.0)
    ax_c.set_xticks([0.10, 0.20, 0.30, 0.40, 0.50, 0.60])
    ax_c.set_xticklabels(["0.10", "0.20", "0.30", "0.40", "0.50", "0.60"])
    ax_c.set_yticks([0, 30, 60, 90, 120, 150])
    ax_c.set_yticklabels(["0", "30", "60", "90", "120", "150"])
    ax_c.set_xlabel(r"掺杂浓度 $x$", fontsize=8.5, labelpad=4)
    ax_c.set_ylabel(r"温度 $T\ (\mathrm{K})$", fontsize=8.5, labelpad=4)
    ax_c.tick_params(axis="both", which="major", direction="in", length=3.8, width=0.7, labelsize=8.0,
                     top=False, right=False)
    for sp in ax_c.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.75)
        sp.set_edgecolor("#1A1A1A")

    # Panel c 图例（位于右上深红空白区，白色字体）
    leg_c = ax_c.legend(
        loc="upper right",
        bbox_to_anchor=(0.985, 0.975),
        frameon=False,
        fontsize=8.2,
        labelspacing=0.65,
        handletextpad=0.35,
        markerscale=0.95,
    )
    for txt in leg_c.get_texts():
        txt.set_color("#FFFFFF")

    # Panel c 右侧独立竖直色条
    cax_c = fig.add_axes([0.903, 0.042, 0.030, 0.406])
    cb_c = fig.colorbar(im, cax=cax_c, orientation="vertical")
    cb_c.set_ticks([0.0, 0.5, 1.0])
    cb_c.set_ticklabels(["0", "0.5", "1.0"])
    cb_c.ax.tick_params(axis="y", direction="in", length=3.0, width=0.65, pad=3.0, labelsize=8.0)
    cb_c.outline.set_linewidth(0.75)
    cb_c.outline.set_edgecolor("#1A1A1A")
    cax_c.set_title(r"$\rho/\rho_{150\mathrm{K}}$", fontsize=8.5, pad=6.0, loc="center")

    # =========================================================================
    # 顶刊子图编号 a / b / c
    # =========================================================================
    fig.text(0.008, 0.982, "a", fontsize=11.5, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.398, 0.982, "b", fontsize=11.5, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.008, 0.456, "c", fontsize=11.5, fontweight="bold", ha="left", va="top", color="#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
