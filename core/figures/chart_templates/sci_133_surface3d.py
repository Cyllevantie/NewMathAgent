# -*- coding: utf-8 -*-
"""
d00133 — 三维盘面翘曲变形曲面、极坐标网格线与空间参考坐标系物理场图
1:1 复刻自 Nat Astron 风格三维翘曲圆盘散点与极坐标网格图 (data 轨)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.cm import ScalarMappable
from matplotlib import patheffects as pe

# ---- 兼容导入 NewMathAgent 配色工具 ----
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None

# ---- 中文字体与数学排版 ----
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["figure.facecolor"] = "#FFFFFF"
plt.rcParams["savefig.facecolor"] = "#FFFFFF"

# 原图精确采样主色与发散高度色阶 (深蓝 -> 天蓝 -> 淡米黄 -> 暖桃橙 -> 暗红 -> 勃艮第红)
DEFAULT_DIVERGING_COLORS = [
    "#203A87",
    "#3B6EB5",
    "#7CB5DC",
    "#D6EAF4",
    "#FFF9CC",
    "#F5DDA8",
    "#EE9B67",
    "#D34E36",
    "#B02F3F",
    "#8A0E24",
]


def _build_colormap():
    """构建默认原图发散色阶，并实时响应 NMA_FIG_CMAP / NMA_FIG_PALETTE。"""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = (
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )

    if cmap_env:
        if get_colormap is not None:
            try:
                return get_colormap(cmap_env)
            except Exception:
                pass
        try:
            return plt.get_cmap(cmap_env)
        except Exception:
            pass

    if pal_env and get_palette is not None:
        try:
            pal = list(get_palette("auto"))
            if len(pal) >= 2:
                return LinearSegmentedColormap.from_list(
                    "nma_pal_div", [pal[1], "#F6F6F0", pal[0]], N=256
                )
        except Exception:
            pass

    return LinearSegmentedColormap.from_list(
        "orig_warp_div", DEFAULT_DIVERGING_COLORS, N=256
    )


def _warp_height(r: np.ndarray, phi: np.ndarray) -> np.ndarray:
    """
    平滑三维盘面翘曲高度场 Z(R, phi):
    在 phi ≈ -45° ~ +65° (顶部至左侧外缘, phi_1..phi_12) 显著抬升至 +0.65 ~ +1.05，
    在 phi ≈ +85° ~ +150° (前下及右前外缘, phi_13..phi_15) 下凹至 -0.55 ~ -0.85。
    """
    r_onset = 6.2
    r_norm = np.clip((r - r_onset) / (22.5 - r_onset), 0.0, 1.35)
    # 节点线约在 phi ≈ 86° (左下) 与 -94° (右上)，峰值在 -4° (左上抬升)
    phi_peak = np.deg2rad(-4.0)
    primary = 0.85 * (r_norm ** 1.25) * np.cos(phi - phi_peak)
    # 轻微偏斜谐波贴合原图左上翘曲更高、右侧平稳过渡的形态
    asym = 0.16 * (r_norm ** 1.45) * np.cos(2.0 * (phi - np.deg2rad(16.0)))
    return primary + asym


def _generate_sample_points(rng: np.random.Generator):
    """
    合成贴合原图空间密度的观测点云：
    仅分布在朝向左上-前下的半环带 (phi_1 至 phi_15 扇区, 约 -52° 至 +122°)，
    沿典型径向扇区形成聚类条带，并在 phi_13~phi_14 外侧呈现下垂蓝点群。
    """
    phi_start_deg = -52.0
    phi_end_deg = 122.0
    phi_edges_deg = np.linspace(phi_start_deg, phi_end_deg, 16)
    r_inner, r_outer = 6.5, 22.5

    xs, ys, zs = [], [], []

    # 1) 半环带稀疏基底散点（保留清晰的径向扇区条带空隙，贴合原图）
    n_base = 95
    u_r = rng.beta(1.05, 1.55, size=n_base)
    r_b = r_inner + (r_outer - r_inner) * u_r
    phi_b = np.deg2rad(rng.uniform(phi_start_deg + 2.0, phi_end_deg - 2.0, size=n_base))
    z_b = _warp_height(r_b, phi_b) + rng.normal(0.0, 0.045 + 0.065 * u_r, size=n_base)
    xs.append(r_b * np.cos(phi_b))
    ys.append(r_b * np.sin(phi_b))
    zs.append(z_b)

    # 2) 按原图视觉分布的 15 个扇区径向聚类点带（略收紧角向标准差，还原辐射状条带感）
    sector_weights = [
        18, 10, 14, 28, 36,   # phi_1 .. phi_5 (顶上至左上抬升暗红区)
        20, 34, 34, 22, 32,   # phi_6 .. phi_10 (左侧暗红-橙红条带)
        24, 16, 22, 16, 18,   # phi_11 .. phi_15 (左下过渡至前下深蓝区)
    ]
    for i, cnt in enumerate(sector_weights):
        a0, a1 = phi_edges_deg[i], phi_edges_deg[i + 1]
        center_deg = 0.5 * (a0 + a1)
        phi_s = np.deg2rad(np.clip(rng.normal(center_deg, 1.95, size=cnt), a0 - 1.0, a1 + 1.0))
        if i in (0, 3, 4, 6, 7, 9, 10, 12, 14):
            t = rng.uniform(0.08, 1.00, size=cnt)
        else:
            t = rng.uniform(0.04, 0.88, size=cnt)
        r_s = r_inner + (r_outer - r_inner) * t
        z_mean = _warp_height(r_s, phi_s)

        # 微调局部高差以强化左上红峰与前下蓝谷的层次感
        extra = 0.0
        if i in (3, 4, 5, 6, 7, 8, 9, 10):
            extra = 0.14 * (t ** 1.15)
        elif i == 11:
            extra = -0.06 * (t ** 1.3)
        elif i == 12:
            extra = -0.25 * (t ** 1.35)
        elif i == 13:
            extra = -0.36 * (t ** 1.25)
        elif i == 14:
            extra = -0.28 * (t ** 1.2)

        noise = rng.normal(0.0, 0.065 + 0.095 * t, size=cnt)
        z_s = z_mean + extra + noise
        xs.append(r_s * np.cos(phi_s))
        ys.append(r_s * np.sin(phi_s))
        zs.append(z_s)

    # 3) 在 phi_13 ~ phi_14 外缘下方追加标志性蓝点下垂群（贴合原图）
    phi_dip = np.deg2rad(rng.uniform(82.0, 114.0, size=22))
    r_dip = rng.uniform(17.0, 23.2, size=22)
    z_dip = rng.uniform(-1.12, -0.38, size=22)
    xs.append(r_dip * np.cos(phi_dip))
    ys.append(r_dip * np.sin(phi_dip))
    zs.append(z_dip)

    # 4) 在观测点内侧弧带补充暖黄过渡点
    phi_in = np.deg2rad(rng.uniform(-32.0, 88.0, size=34))
    r_in = rng.uniform(6.2, 10.6, size=34)
    z_in = rng.normal(0.02, 0.04, size=34)
    xs.append(r_in * np.cos(phi_in))
    ys.append(r_in * np.sin(phi_in))
    zs.append(z_in)

    return np.concatenate(xs), np.concatenate(ys), np.concatenate(zs)


def build_figure():
    rng = np.random.default_rng(202504)
    cmap = _build_colormap()
    norm = Normalize(vmin=-0.50, vmax=0.50)

    # 原图 1043 x 902, ar = 1.156
    fig = plt.figure(figsize=(7.8, 6.75), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_subplot(111, projection="3d")
    ax.set_position([0.02, 0.08, 0.94, 0.90])

    # ---- 坐标系边界与视角（对齐原图左侧 Z 轴、左前 X 轴、右前 Y 轴）----
    ax.set_xlim(-24.0, 24.0)
    ax.set_ylim(-24.0, 24.0)
    ax.set_zlim(-1.45, 2.25)
    ax.set_box_aspect((1.0, 1.0, 0.50), zoom=1.10)
    ax.view_init(elev=30.0, azim=122.0)

    # 强制将 Z 轴放在左侧立柱（与原图 100% 一致）
    ax.zaxis._axinfo["juggled"] = (1, 2, 0)

    # 纯白底面 + 极浅灰细网格
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.set_pane_color((1.0, 1.0, 1.0, 1.0))
        axis.line.set_color("#CCCCCC")
        axis.line.set_linewidth(0.85)
        axis._axinfo["grid"]["color"] = "#E4E4E4"
        axis._axinfo["grid"]["linewidth"] = 0.65
        axis._axinfo["grid"]["linestyle"] = "-"
        axis._axinfo["tick"]["inward_factor"] = 0.0
        axis._axinfo["tick"]["outward_factor"] = 0.0

    # ---- 背景参考水平黑线（Z = 0 在两块可见后侧立面上的投影）----
    ax.plot([24.0, 24.0], [24.0, -24.0], [0.0, 0.0], color="#111111", lw=1.1, zorder=1)
    ax.plot([24.0, -24.0], [-24.0, -24.0], [0.0, 0.0], color="#111111", lw=1.1, zorder=1)

    # ---- 极坐标翘曲网格线 (9 个同心环带 + 30 条等距方位射线) ----
    r_inner, r_outer = 6.5, 22.5
    n_rings = 9  # 10 条圆周线界定 9 个环带 (R1..R9)
    r_edges = np.linspace(r_inner, r_outer, n_rings + 1)
    n_sectors = 30
    phi_dense = np.linspace(0.0, 2.0 * np.pi, 260)

    for r_val in r_edges:
        r_arr = np.full_like(phi_dense, r_val)
        xg = r_arr * np.cos(phi_dense)
        yg = r_arr * np.sin(phi_dense)
        zg = _warp_height(r_arr, phi_dense)
        ax.plot(xg, yg, zg, color="#151515", lw=0.72, alpha=0.95, zorder=2)

    r_dense = np.linspace(r_inner, r_outer, 60)
    phi_rays = np.deg2rad(np.linspace(0.0, 360.0, n_sectors, endpoint=False))
    for phi_val in phi_rays:
        phi_arr = np.full_like(r_dense, phi_val)
        xg = r_dense * np.cos(phi_arr)
        yg = r_dense * np.sin(phi_arr)
        zg = _warp_height(r_dense, phi_arr)
        ax.plot(xg, yg, zg, color="#151515", lw=0.68, alpha=0.92, zorder=2)

    # ---- 基准子午绿色虚线 (对应原图观测点至 phi_13-14 间的节点参考线) ----
    phi_ref = np.deg2rad(96.0)
    r_ref = np.linspace(7.8, 22.5, 40)
    ax.plot(
        r_ref * np.cos(phi_ref),
        r_ref * np.sin(phi_ref),
        _warp_height(r_ref, np.full_like(r_ref, phi_ref)) - 0.03,
        color="#2E7D32",
        lw=1.25,
        ls=(0, (2.2, 2.6)),
        alpha=0.9,
        zorder=3,
    )

    # ---- 三维散点数据 (按 Z 值着色) ----
    px, py, pz = _generate_sample_points(rng)
    ax.scatter(
        px, py, pz,
        c=pz,
        cmap=cmap,
        norm=norm,
        s=19.5,
        alpha=0.95,
        edgecolors="none",
        depthshade=False,
        zorder=5,
    )

    # ---- 中心参考点与标注 (脱敏为中文数理/工程术语) ----
    halo = [pe.withStroke(linewidth=2.6, foreground="#FFFFFF", alpha=0.90)]

    # 中心原点 O (原 GC)
    ax.scatter([0.0], [0.0], [0.0], color="#6C6B70", s=20, edgecolors="none",
               depthshade=False, zorder=7)
    ax.text(
        -0.4, -1.9, 0.14, "中心 O",
        fontsize=11.5, color="#111111", ha="left", va="center",
        path_effects=halo, zorder=12,
    )

    # 基准观测点 (原 Sun，位于内环空腔左下侧)
    sun_r, sun_phi = 7.4, np.deg2rad(56.0)
    sun_x, sun_y = sun_r * np.cos(sun_phi), sun_r * np.sin(sun_phi)
    ax.scatter([sun_x], [sun_y], [0.04], color="#D9A31E", s=16,
               edgecolors="#5C4408", linewidths=0.4, depthshade=False, zorder=7)
    ax.text(
        4.6 * np.cos(np.deg2rad(68.0)), 4.6 * np.sin(np.deg2rad(68.0)), 0.08, "基准点",
        fontsize=10.8, color="#111111", ha="center", va="center",
        path_effects=halo, zorder=12,
    )

    # 环带标签 R_1 与 R_9 (位于前下内缘与外缘，与原图位置一致)
    r_lbl_phi = np.deg2rad(142.0)
    ax.text(
        8.2 * np.cos(r_lbl_phi), 8.2 * np.sin(r_lbl_phi), -0.10, r"$R_1$",
        fontsize=12.0, color="#111111", ha="center", va="center",
        path_effects=halo, zorder=12,
    )
    ax.text(
        20.6 * np.cos(np.deg2rad(152.0)), 20.6 * np.sin(np.deg2rad(152.0)), -0.30, r"$R_9$",
        fontsize=12.5, color="#111111", ha="center", va="center",
        path_effects=halo, zorder=12,
    )

    # 方位角扇区标签 \phi_1 .. \phi_15 (围绕顶部至左下外缘逐一排布，避开参考黑线)
    phi_label_angles = np.linspace(-46.0, 118.0, 15)
    for idx, ang_deg in enumerate(phi_label_angles, start=1):
        ang = np.deg2rad(ang_deg)
        r_lbl = 24.9 if idx <= 12 else 25.3
        z_lbl = _warp_height(np.array([22.5]), np.array([ang]))[0]
        if idx <= 8:
            z_lbl += 0.30
        elif idx == 9:
            z_lbl += 0.34
        elif idx <= 12:
            z_lbl += 0.14
        elif idx == 13:
            z_lbl -= 0.18
        else:
            z_lbl -= 0.28
        ax.text(
            r_lbl * np.cos(ang),
            r_lbl * np.sin(ang),
            z_lbl,
            rf"$\phi_{{{idx}}}$",
            fontsize=12.0,
            color="#111111",
            ha="center",
            va="center",
            path_effects=halo,
            zorder=12,
        )

    # ---- 刻度与轴标题 ----
    xy_ticks = [24, 16, 8, 0, -8, -16, -24]
    ax.set_xticks(xy_ticks)
    ax.set_yticks(xy_ticks)
    ax.set_zticks([-1, 0, 1, 2])

    ax.tick_params(axis="x", labelsize=10.0, pad=2, colors="#222222")
    ax.tick_params(axis="y", labelsize=10.0, pad=3, colors="#222222")
    ax.tick_params(axis="z", labelsize=10.0, pad=5, colors="#222222")

    ax.set_xlabel("X (mm)", fontsize=12.5, labelpad=11, color="#111111")
    ax.set_ylabel("Y (mm)", fontsize=12.5, labelpad=12, color="#111111")
    ax.set_zlabel("Z (mm)", fontsize=12.5, labelpad=9, color="#111111")

    # ---- 左上角子图标签 "a" ----
    fig.text(
        0.028, 0.935, "a",
        fontsize=20.0, fontweight="bold", color="#0A0A0A",
        ha="left", va="center",
    )

    # ---- 左下角横向发散色条 ----
    cax = fig.add_axes([0.135, 0.082, 0.195, 0.025])
    sm = ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="horizontal")
    cb.set_ticks([-0.50, -0.25, 0.0, 0.25, 0.50])
    cb.set_ticklabels(["-0.50", "-0.25", "0", "0.25", "0.50"])
    cb.ax.tick_params(labelsize=9.5, length=2.5, width=0.75, pad=3, colors="#111111")
    for lbl in cb.ax.get_xticklabels():
        lbl.set_rotation(42)
        lbl.set_horizontalalignment("right")
    for sp in cb.ax.spines.values():
        sp.set_edgecolor("#222222")
        sp.set_linewidth(0.8)

    fig.text(
        0.123, 0.095, "Z (mm)",
        fontsize=11.5, color="#111111", ha="right", va="center",
    )

    return fig


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00133.png"
    )
    out_dir = Path(out_path).parent
    if str(out_dir):
        out_dir.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
