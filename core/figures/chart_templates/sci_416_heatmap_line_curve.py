# -*- coding: utf-8 -*-
"""
d00416 — 双面板声子色散曲线簇（Nature 风格 1:1 复刻）
参考图: lib1_00779_m02.png (651x726, ar=0.897)
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_cmap():
    """默认严格还原参考图 RdBu_r 配色；支持环境变量换色钩子。"""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if env_cmap:
        return plt.get_cmap(env_cmap), False
    if env_pal or env_custom:
        pal = get_palette("auto")
        if pal and len(pal) >= 2:
            return LinearSegmentedColormap.from_list("nma_custom", pal), False
    return plt.get_cmap("RdBu_r"), True


def main():
    cmap, is_default = resolve_cmap()

    # 图幅尺寸严格贴合参考图 651x726 (ar=0.897)
    fig = plt.figure(figsize=(6.51, 7.26), facecolor="#FFFFFF")

    # 主坐标轴位置严格对齐原图边框: x=[76, 526]/651, y=[75, 616]/726
    ax_left = 0.117
    ax_bottom = 0.103
    ax_w = 0.691
    ax_h = 0.745
    ax = fig.add_axes([ax_left, ax_bottom, ax_w, ax_h], facecolor="#FFFFFF")

    # 归一化坐标映射:
    # 上半区 (y_norm in [0.5, 1.0]): 频率 1142 -> 1630 cm^-1 (步长 488)
    # 下半区 (y_norm in [0.0, 0.5]): 频率  387 ->  873 cm^-1 (步长 486)
    Y_HI_MIN, Y_HI_MAX = 1142.0, 1630.0
    Y_LO_MIN, Y_LO_MAX = 387.0, 873.0
    X_G = 0.308

    def map_hi(y):
        return 0.5 + (np.asarray(y) - Y_HI_MIN) / (Y_HI_MAX - Y_HI_MIN) * 0.5

    def map_lo(y):
        return (np.asarray(y) - Y_LO_MIN) / (Y_LO_MAX - Y_LO_MIN) * 0.5

    # 7 条离散 Δd 曲线: +0.5 (深蓝) -> 0 (浅白) -> -0.5 (深红)
    n_curves = 7
    u_vals = np.linspace(-1.0, 1.0, n_curves)  # -1=红 (先画), +1=蓝 (后画置于上层)
    # RdBu_r 端点取 [0.04, 0.96] 严格匹配原图色条两端 RGB (9,53,114) 与 (135,7,16)
    c_pos = np.linspace(0.96, 0.04, n_curves) if is_default else np.linspace(0.98, 0.02, n_curves)
    colors = [cmap(p) for p in c_pos]

    # oTO 起点实测值 (对应 u 从 -1 深红 到 +1 深蓝)
    oto_y0_list = [468.0, 630.0, 657.0, 678.0, 695.0, 706.0, 731.0]
    oto_end_t = [0.515, 0.775, 0.845, 0.885, 0.920, 0.945, 0.970]

    # 横坐标采样
    s = np.linspace(0.0, 1.0, 140)
    x_ag = s * X_G
    t = np.linspace(0.0, 1.0, 320)
    x_gm = X_G + t * (1.0 - X_G)

    lw_main = 2.45
    lw_thin = 2.05

    # ---------------- 逐条绘制 7 组色散曲线 ----------------
    for i, u in enumerate(u_vals):
        col = colors[i]
        # 白色中间曲线稍加灰度/透明度兜底，避免在白底上完全消失（换色模式下用完整色）
        if is_default and abs(u) < 1e-6:
            col = (0.86, 0.90, 0.93, 1.0)
        zo = 2.0 + i * 0.15

        # ===== 1. 上半区 (面内模态) =====
        # A -> Γ: 近似平直的简并带 (~1350 cm^-1)
        y_u_ag = 1349.5 + 3.0 * u - 1.2 * (1.0 - s**2) * (1.0 - u) * 0.5
        ax.plot(x_ag, map_hi(y_u_ag), color=col, lw=lw_thin, solid_capstyle="round", zorder=zo)

        # Γ -> M 分支 U1 (最高 LO 支): Γ 处红高蓝低，中段交叉后 M 处蓝高红低
        u1_start = 1592.0 - 13.0 * u
        u1_mid1 = 1554.0 + 3.0 * u
        u1_mid2 = 1495.0 + 11.0 * u
        u1_end = 1306.0 + 20.0 * u
        f_u1 = PchipInterpolator(
            [0.0, 0.30, 0.60, 0.84, 1.0],
            [u1_start, u1_mid1, u1_mid2, 1396.0 + 16.0 * u, u1_end],
        )
        ax.plot(x_gm, map_hi(f_u1(t)), color=col, lw=lw_main, solid_capstyle="round", zorder=zo)

        # Γ -> M 分支 U2 (中段拱起包络): 蓝高红低，在 t≈0.50 达峰值
        u2_peak = 1442.0 + 32.0 * u - 22.0 * (max(0.0, -u) ** 1.6)
        u2_end = 1296.0 + 22.0 * u - 10.0 * (max(0.0, -u) ** 1.5)
        f_u2 = PchipInterpolator(
            [0.0, 0.12, 0.30, 0.51, 0.73, 0.90, 1.0],
            [
                1350.0 + 2.2 * u,
                1356.0 + 4.5 * u,
                1350.0 + 0.65 * (u2_peak - 1350.0),
                u2_peak,
                1350.0 + 0.70 * (u2_peak - 1350.0) - 18.0,
                u2_end + 56.0 + 8.0 * u,
                u2_end,
            ],
        )
        ax.plot(x_gm, map_hi(f_u2(t)), color=col, lw=lw_main, solid_capstyle="round", zorder=zo)

        # Γ -> M 分支 U3 (平直缓降支): 从 1350 降至断点线 1142 (t≈0.97)
        t_u3 = np.linspace(0.0, 0.985, 220)
        x_u3 = X_G + t_u3 * (1.0 - X_G)
        y_u3 = (1349.5 + 2.0 * u) - (210.0 + 1.5 * u) * (0.72 * t_u3 + 0.28 * t_u3**1.45)
        mask_u3 = y_u3 >= Y_HI_MIN
        ax.plot(x_u3[mask_u3], map_hi(y_u3[mask_u3]), color=col, lw=lw_main, solid_capstyle="round", zorder=zo)

        # ===== 2. 下半区 (面外模态) =====
        # A -> Γ 上支 (oLO 红色上扬分支)
        red_w = max(0.0, -u)
        y_lo_ag_up = (801.0 + 1.5 * u) + 37.0 * (red_w ** 1.05) * np.sin(0.5 * np.pi * s)
        ax.plot(x_ag, map_lo(y_lo_ag_up), color=col, lw=lw_thin, solid_capstyle="round", zorder=zo)

        # A -> Γ 中支 (蓝色/浅色平带)
        y_lo_ag_mid = (801.0 + 1.2 * u) - 4.0 * (1.0 - s) * (0.5 - 0.5 * u)
        ax.plot(x_ag, map_lo(y_lo_ag_mid), color=col, lw=lw_thin, solid_capstyle="round", zorder=zo)

        # A -> Γ 下支 (红色略向下弯折)
        y_lo_ag_dn = (801.0 + 1.2 * u) - 25.0 * (red_w ** 1.05) * np.sin(0.5 * np.pi * s)
        ax.plot(x_ag, map_lo(y_lo_ag_dn), color=col, lw=lw_thin, solid_capstyle="round", zorder=zo)

        # Γ -> M 下半区上支 (从 ~800 滚降至右下底边)
        y_l1_0 = 796.0 + 9.0 * u - 10.0 * (red_w ** 1.6)
        if i == 0:
            # 深红曲线在 x≈0.76, y≈412 处发生显著杂化折返上扬
            t_kink = 0.655
            f_l1_red = PchipInterpolator(
                [0.0, 0.14, 0.30, 0.48, t_kink],
                [y_l1_0, 766.0, 668.0, 520.0, 412.0],
            )
            tk1 = np.linspace(0.0, t_kink, 180)
            ax.plot(X_G + tk1 * (1.0 - X_G), map_lo(f_l1_red(tk1)),
                    color=col, lw=lw_main, solid_capstyle="round", zorder=zo + 0.1)
            # 折返陡升连接至右边界
            tk2 = np.linspace(t_kink, 1.0, 120)
            yk2 = 412.0 + (818.0 - 412.0) * ((tk2 - t_kink) / (1.0 - t_kink)) ** 1.05
            mask_k2 = yk2 <= Y_LO_MAX
            ax.plot(X_G + tk2[mask_k2] * (1.0 - X_G), map_lo(yk2[mask_k2]),
                    color=col, lw=lw_main, solid_capstyle="round", zorder=zo + 0.1)
        else:
            t_l1_end = 0.90 + 0.10 * ((u + 1.0) / 2.0)
            f_l1 = PchipInterpolator(
                [0.0, 0.14, 0.31, 0.55, 0.78, t_l1_end],
                [y_l1_0, y_l1_0 - 11.0 + 4.0 * u, 688.0 + 28.0 * u,
                 552.0 + 38.0 * u, 446.0 + 28.0 * u, Y_LO_MIN - 2.0],
            )
            tl = np.linspace(0.0, t_l1_end, 220)
            yl = f_l1(tl)
            m_l = yl >= Y_LO_MIN
            ax.plot(X_G + tl[m_l] * (1.0 - X_G), map_lo(yl[m_l]),
                    color=col, lw=lw_main, solid_capstyle="round", zorder=zo)

        # Γ -> M 下半区 oTO 软化曲线簇 (仅 Γ 右侧存在，红支大幅软化)
        y0_oto = oto_y0_list[i]
        t_oto_end = oto_end_t[i]
        if i == 0:
            # 最底深红 oTO 支平滑下降至 x≈0.66 出底边
            f_oto = PchipInterpolator(
                [0.0, 0.16, 0.34, t_oto_end],
                [y0_oto, y0_oto - 14.0, y0_oto - 44.0, Y_LO_MIN - 2.0],
            )
        else:
            f_oto = PchipInterpolator(
                [0.0, 0.15, 0.38, 0.65, t_oto_end],
                [
                    y0_oto,
                    y0_oto - 16.0 - 4.0 * u,
                    y0_oto - 84.0 - 18.0 * u,
                    max(Y_LO_MIN + 20.0, y0_oto - 196.0 - 18.0 * u),
                    Y_LO_MIN - 2.0,
                ],
            )
        t_o = np.linspace(0.0, t_oto_end, 200)
        y_o = f_oto(t_o)
        m_o = y_o >= Y_LO_MIN
        ax.plot(X_G + t_o[m_o] * (1.0 - X_G), map_lo(y_o[m_o]),
                color=col, lw=lw_main, solid_capstyle="round", zorder=zo)

        # Γ -> M 右侧陡升折回双带 (从底边 ≈0.775 陡升至 M 断点线)
        # 带 A: 衔接上方 U3 断点
        t_r1_s = 0.668 + 0.014 * ((u + 1.0) / 2.0)
        t_r1_e = 0.962 + 0.024 * ((u + 1.0) / 2.0)
        tr1 = np.linspace(t_r1_s, t_r1_e, 100)
        yr1 = Y_LO_MIN + (Y_LO_MAX - Y_LO_MIN) * ((tr1 - t_r1_s) / (t_r1_e - t_r1_s)) ** 0.96
        ax.plot(X_G + tr1 * (1.0 - X_G), map_lo(yr1),
                color=col, lw=lw_main * 0.92, solid_capstyle="round", zorder=zo)

        # 带 B: 紧邻右侧，升至 M 边框 812~858 cm^-1
        t_r2_s = 0.674 + 0.014 * ((u + 1.0) / 2.0)
        y_r2_end = 838.0 + 22.0 * u
        tr2 = np.linspace(t_r2_s, 1.0, 100)
        yr2 = Y_LO_MIN + (y_r2_end - Y_LO_MIN) * ((tr2 - t_r2_s) / (1.0 - t_r2_s)) ** 0.98
        ax.plot(X_G + tr2 * (1.0 - X_G), map_lo(yr2),
                color=col, lw=lw_main * 0.92, solid_capstyle="round", zorder=zo)

    # ---------------- 参考线、断轴符、高亮框与箭头 ----------------
    # 垂直 Γ 分界线
    ax.axvline(X_G, color="#000000", lw=1.25, zorder=5)

    # 水平灰虚线分隔上下两面板
    ax.axhline(0.5, color="#7A7A7A", lw=1.45, ls=(0, (5, 4)), zorder=6)

    # 左右边框双斜线断轴符 (//)
    gap = 0.0080
    dx_b = 0.021
    dy_b = 0.010
    for xb in (0.0, 1.0):
        # 白色遮挡小缺口
        ax.plot([xb, xb], [0.5 - gap, 0.5 + gap], color="#FFFFFF", lw=3.2,
                clip_on=False, zorder=7)
        for offset in (-gap * 0.95, gap * 0.95):
            ax.plot([xb - dx_b, xb + dx_b],
                    [0.5 + offset - dy_b, 0.5 + offset + dy_b],
                    color="#222222", lw=1.35, clip_on=False, zorder=8)

    # oLO 灰虚线标注框
    rect_x0 = X_G - 0.056
    rect_w = 0.078
    rect_y0 = float(map_lo(799.0))
    rect_h = float(map_lo(847.0)) - rect_y0
    rect = mpatches.Rectangle(
        (rect_x0, rect_y0), rect_w, rect_h,
        linewidth=1.55, edgecolor="#888888", facecolor="none",
        linestyle=(0, (3.2, 2.2)), zorder=7,
    )
    ax.add_patch(rect)

    # oTO 垂直向下黑色箭头
    x_arr = X_G + 0.044
    ax.annotate(
        "",
        xy=(x_arr, float(map_lo(408.0))),
        xytext=(x_arr, float(map_lo(736.0))),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.35,
                        mutation_scale=13, shrinkA=0, shrinkB=0),
        zorder=8,
    )

    # ---------------- 面板内部与四周中文标注 ----------------
    # oLO 与 oTO (保留经典物理符号并配简洁中文)
    ax.text(X_G + 0.036, float(map_lo(818.0)), "纵模 (oLO)",
            fontsize=10.5, color="#111111", va="center", ha="left", zorder=9)
    ax.text(x_arr + 0.022, float(map_lo(548.0)), "横模\n(oTO)",
            fontsize=10.5, color="#111111", va="center", ha="left",
            linespacing=1.18, zorder=9)

    # 坐标范围与边框
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(1.05)

    # 顶部、左侧、底部均无刻度线
    ax.set_xticks([0.0, X_G, 1.0])
    ax.set_xticklabels(["A", r"$\Gamma$", "M"], fontsize=13.5, color="#111111")
    ax.tick_params(axis="x", which="both", length=0, pad=7)

    # 右侧向内刻度: 上半区 1200,1300,1400,1500,1600; 下半区 800
    major_ticks_pos = [
        float(map_hi(1600.0)),
        float(map_hi(1400.0)),
        float(map_hi(1200.0)),
        float(map_lo(800.0)),
    ]
    major_ticks_lbl = ["1,600", "1,400", "1,200", "800"]
    minor_ticks_pos = [
        float(map_hi(1500.0)),
        float(map_hi(1300.0)),
        float(map_lo(600.0)),
    ]
    ax.set_yticks(major_ticks_pos)
    ax.set_yticklabels(major_ticks_lbl, fontsize=12.5, color="#111111")
    ax.set_yticks(minor_ticks_pos, minor=True)
    ax.tick_params(axis="y", which="major", left=False, right=True,
                   labelleft=False, labelright=True, direction="in",
                   length=7.0, width=1.0, pad=6, color="#111111")
    ax.tick_params(axis="y", which="minor", left=False, right=True,
                   labelleft=False, labelright=False, direction="in",
                   length=4.5, width=0.95, color="#111111")

    # 左侧面板分组标签 (面内 / 面外)
    ax.text(-0.048, 0.755, "面内模态", transform=ax.transAxes,
            rotation=90, va="center", ha="center", fontsize=13.0, color="#111111")
    ax.text(-0.048, 0.245, "面外模态", transform=ax.transAxes,
            rotation=90, va="center", ha="center", fontsize=13.0, color="#111111")

    # 右侧纵轴标题 (置于下半区右侧，与原图严格对齐)
    ax.text(1.135, 0.255, r"声子频率 $\omega$ (cm$^{-1}$)", transform=ax.transAxes,
            rotation=90, va="center", ha="center", fontsize=13.0, color="#111111")

    # 顶部水平色条 (无边框, 0.5 深蓝在左 -> -0.5 深红在右)
    cb_left = 0.254
    cb_bottom = 0.869
    cb_w = 0.404
    cb_h = 0.0185
    cax = fig.add_axes([cb_left, cb_bottom, cb_w, cb_h])
    grad = np.linspace(0.03, 0.97, 256).reshape(1, -1) if is_default else np.linspace(0.0, 1.0, 256).reshape(1, -1)
    cax.imshow(grad, aspect="auto", cmap=cmap, origin="lower", interpolation="bicubic")
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_visible(False)

    # 色条标签与标题
    fig.text(cb_left - 0.014, cb_bottom + cb_h * 0.46, "0.5",
             fontsize=12.0, ha="right", va="center", color="#111111")
    fig.text(cb_left + cb_w + 0.014, cb_bottom + cb_h * 0.46, "−0.5",
             fontsize=12.0, ha="left", va="center", color="#111111")
    fig.text(cb_left + cb_w * 0.5, cb_bottom + cb_h + 0.016, r"间距偏移 $\Delta d$ (Å)",
             fontsize=12.5, ha="center", va="bottom", color="#111111")

    # 左上角面板编号 b
    fig.text(0.062, 0.935, "b", fontsize=17.5, fontweight="bold",
             ha="left", va="top", color="#000000")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    # 保持画布精确纵横比，避免 bbox_inches="tight" 裁剪掉顶部/右侧原生留白导致 ar 漂移
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
