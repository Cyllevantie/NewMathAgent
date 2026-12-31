# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap, ListedColormap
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


# 参考图 10 阶离散光谱配色（0 -> 1）
_REF_COLORS = [
    "#2088BF",
    "#69BFA4",
    "#ADD3A2",
    "#E3E898",
    "#F8F5C0",
    "#FBEFB3",
    "#FFDF8A",
    "#F7AD62",
    "#EE6F46",
    "#D53C4E",
]
_REF_EVENT_COLOR = "#CE404D"


def _resolve_colors():
    """支持环境变量换色（NMA_FIG_CMAP / NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS）。"""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        base_cmap = plt.get_cmap(env_cmap)
        cols = [base_cmap(x) for x in np.linspace(0.06, 0.94, 10)]
        return ListedColormap(cols, name="recolor_cmap"), base_cmap(0.92)

    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) < 2:
            pal = list(_REF_COLORS)
        cont = LinearSegmentedColormap.from_list("recolor_pal", pal, N=256)
        cols = [cont(x) for x in np.linspace(0.0, 1.0, 10)]
        return ListedColormap(cols, name="recolor_pal_disc"), cols[-1]

    return ListedColormap(_REF_COLORS, name="ref_spectral_10"), _REF_EVENT_COLOR


def _gen_sector_heatmap(rng, n_bins, is_special=False):
    """合成单个区段 6 条环形轨道（由内向外：基线态..重构态）的归一化强度场。"""
    t = np.linspace(0.0, 1.0, n_bins)
    tracks = np.zeros((6, n_bins), dtype=float)

    if not is_special:
        # 常规区段 1..8：基线态/早/中/后/重构态以低值蓝青为主，峰值态以中高值暖黄橙为主
        # 构造共享低频结构与局部细密尖峰（贴合原图细腻高频条纹质感）
        shared_wave = (
            0.030 * np.sin(2.0 * np.pi * (rng.uniform(1.5, 4.0) * t + rng.uniform()))
            + 0.020 * np.cos(2.0 * np.pi * (rng.uniform(5.0, 9.0) * t + rng.uniform()))
        )
        spike_mask = np.zeros(n_bins, dtype=float)
        n_spikes = max(4, n_bins // 42)
        for _ in range(n_spikes):
            c = rng.integers(0, n_bins)
            w = int(rng.integers(1, 3))
            spike_mask[max(0, c - w):min(n_bins, c + w + 1)] += rng.uniform(0.18, 0.36)
        cluster_mask = np.zeros(n_bins, dtype=float)
        for _ in range(max(1, n_bins // 130)):
            c = rng.integers(0, n_bins)
            w = int(rng.integers(2, 6))
            cluster_mask[max(0, c - w):min(n_bins, c + w + 1)] += rng.uniform(0.12, 0.24)

        for k in (0, 1, 2, 3, 5):
            base = 0.048 if k in (0, 5) else 0.058
            noise = rng.normal(0.0, 0.056, n_bins)
            hf = (rng.random(n_bins) < 0.065) * rng.uniform(0.16, 0.42, n_bins)
            hot = (rng.random(n_bins) < 0.012) * rng.uniform(0.45, 0.72, n_bins)
            vals = base + 0.50 * shared_wave + 0.55 * spike_mask + 0.42 * cluster_mask + noise + hf + hot
            tracks[k] = np.clip(vals, 0.01, 0.99)

        # 峰值态（轨道 4）：柔和暖黄/浅橙为主，夹杂细密橙红与微浅青黄条纹
        peak_base = rng.uniform(0.56, 0.62)
        peak_noise = rng.normal(0.0, 0.115, n_bins)
        peak_red = (rng.random(n_bins) < 0.11) * rng.uniform(0.14, 0.28, n_bins)
        peak_dip = (rng.random(n_bins) < 0.032) * rng.uniform(0.16, 0.30, n_bins)
        peak_wave = 0.045 * np.sin(2.0 * np.pi * (rng.uniform(1.0, 2.5) * t + rng.uniform()))
        tracks[4] = np.clip(
            peak_base + peak_wave + 0.26 * spike_mask + 0.12 * cluster_mask + peak_noise + peak_red - peak_dip,
            0.10,
            0.99,
        )
    else:
        # 附加域（对应最左侧短区段）：外侧区间高值赤红密集，峰值态相对偏黄绿/橙，内侧稍偏黄绿与橙红交错
        grad = np.clip((t - 0.12) / 0.55, 0.0, 1.0)
        for k in (0, 1, 2, 3, 5):
            base = 0.68 + 0.24 * grad
            noise = rng.normal(0.0, 0.11, n_bins)
            cool_slit = (rng.random(n_bins) < (0.18 * (1.0 - 0.65 * grad))) * rng.uniform(0.28, 0.52, n_bins)
            tracks[k] = np.clip(base + noise - cool_slit, 0.08, 0.99)
        # 峰值态在附加域中相对略低（黄/浅绿/浅橙条纹混杂）
        peak_base = 0.44 + 0.14 * grad
        peak_noise = rng.normal(0.0, 0.14, n_bins)
        tracks[4] = np.clip(peak_base + peak_noise, 0.10, 0.95)
        # 最左端近 0 处留一小段略浅过渡
        head = max(4, int(0.14 * n_bins))
        tracks[4, :head] = np.clip(rng.uniform(0.35, 0.68, head), 0.15, 0.85)
        tracks[5, :head] = np.clip(rng.uniform(0.55, 0.92, head), 0.25, 0.98)

    return tracks


def _gen_event_positions(rng, length, is_special=False):
    """生成外圈高频事件带（重复段）的径向线段相对位置。"""
    if is_special:
        # 附加域事件带非常密集（接近连续红块，留细微白缝）
        n_lines = int(length * 16.5)
        pos = np.sort(rng.uniform(0.01, 0.99, n_lines))
        # 在靠起点少量位置略疏
        keep = ~((pos < 0.18) & (rng.random(n_lines) < 0.25))
        return pos[keep]
    # 常规区段 1..8：轻盈稀疏簇状红细线
    n_lines = int(length * rng.uniform(3.8, 5.2))
    # 叠加均匀随机与局部聚簇
    n_unif = int(n_lines * 0.62)
    n_clust = n_lines - n_unif
    pts = [rng.uniform(0.008, 0.992, n_unif)]
    n_centers = max(3, int(length * 0.35))
    centers = rng.uniform(0.04, 0.96, n_centers)
    for _ in range(n_clust):
        c = centers[rng.integers(0, n_centers)]
        pts.append(np.array([np.clip(c + rng.normal(0.0, 0.025), 0.008, 0.992)]))
    return np.sort(np.concatenate(pts))


def _nice_radial_rot(ang_deg):
    """刻度标签径向朝外排布并自动翻转避免倒置。"""
    rot = 90.0 - ang_deg
    while rot <= -90.0:
        rot += 180.0
    while rot > 90.0:
        rot -= 180.0
    return rot


def _nice_tangent_rot(ang_deg):
    """区段名称沿圆弧切向排布并保持易读朝向。"""
    if ang_deg < 100.0 or ang_deg > 270.0:
        rot = -ang_deg
        while rot <= -180.0:
            rot += 360.0
        while rot > 180.0:
            rot -= 360.0
        return rot
    return 180.0 - ang_deg


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, event_color = _resolve_colors()
    norm = BoundaryNorm(np.linspace(0.0, 1.0, 11), ncolors=10, clip=True)

    rng = np.random.default_rng(20250845)

    # 画布纵横比对齐原图 1135x1139 (AR=0.9965)
    fig = plt.figure(figsize=(8.0, 8.03), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("equal")
    ax.axis("off")

    # 隐形对角锚点锁定画布范围，防止 bbox_inches="tight" 裁切导致纵横比偏移
    ax.plot([0.002, 0.998], [0.002, 0.998], linestyle="none", marker=".", markersize=0.5, color="#FFFFFF", alpha=0.01)

    cx, cy = 0.500, 0.496

    # 7 条环形轨道半径（内->外：6 条热图轨道 + 1 条事件带轨道）
    r_hole = 0.088
    track_w = 0.0350
    gap_w = 0.0058
    pitch = track_w + gap_w
    track_radii = [(r_hole + i * pitch, r_hole + i * pitch + track_w) for i in range(7)]
    r_axis = track_radii[-1][1] + 0.0065
    r_tick_minor = r_axis + 0.006
    r_tick_mid = r_axis + 0.010
    r_tick_major = r_axis + 0.014
    r_tick_lbl = r_axis + 0.026
    r_sec_lbl = r_axis + 0.094

    # 9 个区段定义（名称，数据长度，是否附加域）
    sectors_meta = [
        ("区段1", 34.5, False),
        ("区段2", 26.5, False),
        ("区段3", 24.5, False),
        ("区段4", 23.5, False),
        ("区段5", 27.5, False),
        ("区段6", 25.5, False),
        ("区段7", 24.0, False),
        ("区段8", 21.5, False),
        ("附加域", 7.0, True),
    ]

    gap_deg = 2.3
    sum_1_to_8 = sum(s[1] for s in sectors_meta[:8])
    deg_per_unit = (270.0 - 7.0 * gap_deg) / sum_1_to_8

    cur_ang = 0.0  # 12 点钟方向为 0°，顺时针递增
    for idx, (sec_name, sec_len, is_special) in enumerate(sectors_meta):
        ang_start = cur_ang
        ang_end = cur_ang + sec_len * deg_per_unit
        ang_mid = 0.5 * (ang_start + ang_end)
        cur_ang = ang_end + gap_deg

        n_bins = max(120, int(round(sec_len * 18)))
        theta_edges = np.linspace(ang_start, ang_end, n_bins + 1)
        th_rad = np.deg2rad(theta_edges)
        sin_th = np.sin(th_rad)
        cos_th = np.cos(th_rad)

        # 绘制 6 条环形热图轨道
        hm_data = _gen_sector_heatmap(rng, n_bins, is_special=is_special)
        for k in range(6):
            r_in, r_out = track_radii[k]
            rs = np.array([r_in, r_out])
            X = cx + np.outer(rs, sin_th)
            Y = cy + np.outer(rs, cos_th)
            ax.pcolormesh(
                X,
                Y,
                hm_data[k : k + 1, :],
                cmap=cmap,
                norm=norm,
                shading="flat",
                edgecolors="face",
                linewidth=0.22,
                antialiased=False,
                zorder=2,
            )

        # 绘制第 7 条外圈高频事件带（重复段）
        r_ev_in, r_ev_out = track_radii[6]
        ev_pos = _gen_event_positions(rng, sec_len, is_special=is_special)
        ev_ang = np.deg2rad(ang_start + ev_pos * (ang_end - ang_start))
        ev_segs = np.stack(
            [
                np.column_stack([cx + r_ev_in * np.sin(ev_ang), cy + r_ev_in * np.cos(ev_ang)]),
                np.column_stack([cx + r_ev_out * np.sin(ev_ang), cy + r_ev_out * np.cos(ev_ang)]),
            ],
            axis=1,
        )
        lc_ev = LineCollection(
            ev_segs,
            colors=event_color,
            linewidths=0.58 if is_special else 0.42,
            alpha=0.92 if is_special else 0.85,
            zorder=3,
        )
        ax.add_collection(lc_ev)

        # 绘制外弧坐标轴线
        arc_ang = np.deg2rad(np.linspace(ang_start, ang_end, 80))
        ax.plot(
            cx + r_axis * np.sin(arc_ang),
            cy + r_axis * np.cos(arc_ang),
            color="#1A1A1A",
            linewidth=0.85,
            solid_capstyle="butt",
            zorder=4,
        )

        # 绘制主/次刻度线与刻度标签
        max_tick = int(np.floor(sec_len))
        tick_segs = []
        for tv in range(0, max_tick + 1):
            t_deg = ang_start + tv * deg_per_unit
            t_rad = np.deg2rad(t_deg)
            if tv % 10 == 0:
                r_t = r_tick_major
            elif tv % 5 == 0:
                r_t = r_tick_mid
            else:
                r_t = r_tick_minor
            tick_segs.append(
                [
                    (cx + r_axis * np.sin(t_rad), cy + r_axis * np.cos(t_rad)),
                    (cx + r_t * np.sin(t_rad), cy + r_t * np.cos(t_rad)),
                ]
            )
            if tv % 10 == 0:
                ax.text(
                    cx + r_tick_lbl * np.sin(t_rad),
                    cy + r_tick_lbl * np.cos(t_rad),
                    f"{tv}",
                    fontsize=10.0,
                    color="#111111",
                    ha="center",
                    va="center",
                    rotation=_nice_radial_rot(t_deg),
                    rotation_mode="anchor",
                    zorder=5,
                )
        ax.add_collection(LineCollection(tick_segs, colors="#1A1A1A", linewidths=0.75, zorder=4))

        # 绘制外圈区段名称
        sm_rad = np.deg2rad(ang_mid)
        ax.text(
            cx + r_sec_lbl * np.sin(sm_rad),
            cy + r_sec_lbl * np.cos(sm_rad),
            sec_name,
            fontsize=16.0,
            fontweight="normal",
            color="#111111",
            ha="center",
            va="center",
            rotation=_nice_tangent_rot(ang_mid),
            rotation_mode="anchor",
            zorder=5,
        )

    # 左上象限轨道中文标签（右对齐于 12 点钟起始线左侧）
    track_labels = ["基线态", "早期态", "中期态", "后期态", "峰值态", "重构态", "重复段"]
    lbl_x = cx - 0.016
    for k, lbl in enumerate(track_labels):
        r_mid = 0.5 * (track_radii[k][0] + track_radii[k][1])
        ax.text(
            lbl_x,
            cy + r_mid,
            lbl,
            fontsize=17.0,
            fontweight="normal",
            color="#111111",
            ha="right",
            va="center",
            zorder=6,
        )

    # 圆心指标名称
    ax.text(
        cx,
        cy,
        "指标G",
        fontsize=19.5,
        fontweight="normal",
        color="#111111",
        ha="center",
        va="center",
        zorder=6,
    )

    # 左上角面板标识
    ax.text(
        0.052,
        0.942,
        "D",
        fontsize=29.0,
        fontweight="bold",
        color="#111111",
        ha="left",
        va="center",
        zorder=6,
    )

    # 左上象限垂直离散色条（对齐原图位置）
    cax = fig.add_axes([0.214, 0.710, 0.018, 0.140])
    grad = np.linspace(0.05, 0.95, 10)[:, None]
    cax.imshow(
        grad,
        aspect="auto",
        origin="lower",
        cmap=cmap,
        norm=norm,
        extent=[0.0, 1.0, 0.0, 1.0],
        interpolation="nearest",
    )
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_visible(False)

    ax.text(0.206, 0.842, "1", fontsize=14.5, color="#111111", ha="right", va="center", zorder=6)
    ax.text(0.206, 0.718, "0", fontsize=14.5, color="#111111", ha="right", va="center", zorder=6)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
