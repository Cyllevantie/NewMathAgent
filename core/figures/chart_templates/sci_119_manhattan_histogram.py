"""Replication of Nature Fig. 1 (d00119):
多区段显著性峰值曼哈顿散点扫描与频数分布统计复合面板。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np

# 兼容导入 NewMathAgent 实时换色工具
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_colormap, get_palette
except Exception:  # pragma: no cover - fallback when standalone
    def get_palette(name: str = "auto"):
        return ("#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4")

    def get_colormap():
        return plt.get_cmap("viridis")


# 字体与排版配置
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _darken(hex_color: str, factor: float = 0.72) -> str:
    rgb = np.array(mcolors.to_rgb(hex_color))
    return mcolors.to_hex(np.clip(rgb * factor, 0.0, 1.0))


def _resolve_colors() -> dict[str, str]:
    """默认 100% 忠实原图精确采样色；设置 NMA_FIG_* 环境变量时实时换色。"""
    use_custom = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    use_cmap = bool(os.environ.get("NMA_FIG_CMAP"))

    if not use_custom and not use_cmap:
        return {
            "a_green": "#1BBF48",
            "a_blue": "#6BA2FF",
            "a_grey": "#D4D4D4",
            "b_bar": "#FF6666",
            "c_bar": "#00AFBB",
            "d_peak": "#B22222",
            "d_thresh": "#FF492E",
            "d_odd": "#7D7D7D",
            "d_even": "#BABABA",
        }

    pal = list(get_palette("auto"))
    while len(pal) < 6:
        pal.extend(pal)

    if use_cmap:
        try:
            cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        except Exception:
            cmap = get_colormap()
        if not use_custom:
            return {
                "a_green": mcolors.to_hex(cmap(0.28)),
                "a_blue": mcolors.to_hex(cmap(0.72)),
                "a_grey": "#D4D4D4",
                "b_bar": mcolors.to_hex(cmap(0.82)),
                "c_bar": mcolors.to_hex(cmap(0.38)),
                "d_peak": mcolors.to_hex(cmap(0.18)),
                "d_thresh": mcolors.to_hex(cmap(0.88)),
                "d_odd": "#7D7D7D",
                "d_even": "#BABABA",
            }

    return {
        "a_green": pal[2],
        "a_blue": pal[3],
        "a_grey": "#D4D4D4",
        "b_bar": pal[0],
        "c_bar": pal[1],
        "d_peak": _darken(pal[0], 0.78),
        "d_thresh": pal[4],
        "d_odd": "#7D7D7D",
        "d_even": "#BABABA",
    }


# 22 个不等宽区段的相对长度（模拟真实长短交替分布）
_SEG_LENGTHS = np.array(
    [249, 243, 198, 190, 181, 171, 159, 145, 138, 133, 135,
     133, 114, 107, 102, 90, 83, 80, 59, 64, 47, 51],
    dtype=float,
)


def _segment_layout(gap: float = 0.0):
    starts = np.zeros(len(_SEG_LENGTHS))
    ends = np.zeros(len(_SEG_LENGTHS))
    cur = 0.0
    for i, length in enumerate(_SEG_LENGTHS):
        starts[i] = cur
        ends[i] = cur + length
        cur = ends[i] + gap
    centers = 0.5 * (starts + ends)
    return starts, ends, centers, cur - gap


def _make_tower(rng: np.random.Generator, x0: float, h_max: float,
                width: float = 3.2, n_pts: int = 85, y_min: float = 1.0):
    """生成紧致、笔直、顶部渐疏的真实散点信号塔。"""
    u = rng.random(n_pts)
    ys = y_min + (h_max - y_min) * (u ** 0.80)
    if n_pts > 0:
        ys[0] = h_max
    # 垂直紧凑、极小水平抖动，复刻原图锐利立柱感
    xs = x0 + rng.normal(0.0, width * 0.28, size=n_pts)
    spread = 0.42 + 0.58 * (1.0 - np.clip(ys / max(h_max, 1.0), 0, 1))
    xs = x0 + (xs - x0) * spread
    return xs, ys


def _build_panel_a_data(rng: np.random.Generator):
    starts, ends, centers, total_w = _segment_layout(gap=0.0)

    # 灰色背景高峰 (seg_idx 1-based, rel_pos in [0,1], height, width, n_pts)
    grey_specs = [
        (1, 0.22, 216, 3.6, 75),
        (1, 0.46, 212, 3.4, 65),
        (1, 0.24, 125, 4.5, 45),
        (1, 0.86, 56, 4.0, 28),
        (2, 0.08, 150, 5.2, 95),
        (2, 0.14, 158, 3.8, 65),
        (2, 0.24, 42, 3.5, 22),
        (2, 0.66, 134, 3.4, 52),
        (2, 0.81, 300, 3.6, 145),
        (3, 0.55, 62, 3.5, 28),
        (3, 0.84, 118, 3.5, 45),
        (4, 0.36, 150, 3.4, 50),
        (4, 0.41, 136, 3.4, 45),
        (4, 0.46, 154, 3.2, 45),
        (4, 0.88, 108, 4.0, 50),
        (5, 0.14, 70, 3.6, 28),
        (5, 0.88, 106, 3.4, 42),
        (6, 0.42, 162, 3.4, 58),
        (6, 0.90, 92, 3.8, 42),
        (7, 0.20, 90, 3.4, 35),
        (7, 0.42, 62, 3.4, 24),
        (7, 0.95, 202, 3.6, 90),
        (8, 0.18, 140, 3.5, 48),
        (8, 0.68, 90, 3.5, 32),
        (9, 0.82, 68, 3.4, 28),
        (10, 0.72, 112, 3.4, 42),
        (10, 0.92, 84, 3.4, 34),
        (11, 0.54, 300, 3.8, 165),
        (11, 0.92, 298, 3.8, 165),
        (12, 0.38, 192, 3.5, 72),
        (12, 0.72, 144, 3.5, 58),
        (13, 0.45, 28, 3.4, 16),
        (14, 0.52, 62, 3.4, 26),
        (15, 0.32, 300, 3.8, 165),
        (15, 0.58, 165, 3.5, 65),
        (16, 0.34, 214, 3.6, 92),
        (16, 0.58, 132, 3.4, 54),
        (16, 0.86, 58, 3.4, 25),
        (17, 0.58, 72, 3.5, 30),
        (18, 0.40, 34, 3.2, 18),
        (19, 0.14, 212, 3.6, 90),
        (19, 0.55, 300, 3.8, 165),
        (19, 0.82, 92, 3.4, 36),
        (20, 0.32, 122, 3.4, 48),
        (21, 0.50, 46, 3.2, 20),
        (22, 0.45, 66, 3.4, 30),
    ]

    gx_list, gy_list = [], []
    # 全区段低层稀疏灰点基底
    n_base = 1100
    gx_list.append(rng.uniform(0, total_w, n_base))
    gy_list.append(rng.exponential(1.7, n_base) + 0.4)
    for seg, rel, h, w, n_pts in grey_specs:
        x0 = starts[seg - 1] + rel * _SEG_LENGTHS[seg - 1]
        xs, ys = _make_tower(rng, x0, h, width=w, n_pts=n_pts, y_min=1.0)
        gx_list.append(np.clip(xs, starts[seg - 1], ends[seg - 1]))
        gy_list.append(ys)
    gx = np.concatenate(gx_list)
    gy = np.concatenate(gy_list)

    # 奇偶交替高亮绿色（奇）/蓝色（偶）中低显著峰
    color_specs = [
        (1, 0.10, 22), (1, 0.16, 18), (1, 0.32, 26), (1, 0.50, 16),
        (1, 0.72, 14), (1, 0.84, 24), (1, 0.94, 22),
        (2, 0.18, 12), (2, 0.36, 14), (2, 0.74, 30), (2, 0.83, 18), (2, 0.92, 14),
        (3, 0.16, 14), (3, 0.52, 24), (3, 0.64, 18), (3, 0.82, 22), (3, 0.95, 36),
        (4, 0.38, 16), (4, 0.60, 14), (4, 0.90, 28),
        (5, 0.22, 46), (5, 0.34, 24), (5, 0.52, 18), (5, 0.78, 16),
        (6, 0.12, 32), (6, 0.19, 26), (6, 0.28, 16), (6, 0.62, 14), (6, 0.88, 18),
        (7, 0.26, 20), (7, 0.44, 28), (7, 0.72, 14),
        (8, 0.24, 16), (8, 0.66, 22), (8, 0.78, 14), (8, 0.92, 16),
        (9, 0.22, 16), (9, 0.62, 14), (9, 0.86, 18),
        (10, 0.42, 14), (10, 0.72, 36), (10, 0.88, 18),
        (11, 0.24, 38), (11, 0.38, 18), (11, 0.76, 16), (11, 0.90, 28),
        (12, 0.14, 16), (12, 0.42, 34), (12, 0.78, 14),
        (13, 0.32, 16), (13, 0.74, 14),
        (14, 0.20, 14), (14, 0.62, 18), (14, 0.88, 32),
        (15, 0.34, 16), (15, 0.62, 14),
        (16, 0.42, 18), (16, 0.82, 16),
        (17, 0.28, 22), (17, 0.56, 54), (17, 0.78, 24), (17, 0.92, 16),
        (18, 0.36, 14), (18, 0.72, 14),
        (19, 0.24, 18), (19, 0.58, 16),
        (20, 0.30, 18), (20, 0.64, 14),
        (21, 0.48, 14),
        (22, 0.35, 16), (22, 0.75, 14),
    ]

    odd_x, odd_y, even_x, even_y = [], [], [], []
    # 每区段少量低位着色点
    for s in range(1, 23):
        n_low = int(max(12, _SEG_LENGTHS[s - 1] * 0.22))
        xl = rng.uniform(starts[s - 1], ends[s - 1], n_low)
        yl = rng.exponential(2.6, n_low) + 0.5
        if s % 2 == 1:
            odd_x.append(xl)
            odd_y.append(yl)
        else:
            even_x.append(xl)
            even_y.append(yl)

    for seg, rel, h in color_specs:
        x0 = starts[seg - 1] + rel * _SEG_LENGTHS[seg - 1]
        n_pts = int(12 + h * 0.78)
        xs, ys = _make_tower(rng, x0, h, width=3.8, n_pts=n_pts, y_min=0.8)
        xs = np.clip(xs, starts[seg - 1], ends[seg - 1])
        if seg % 2 == 1:
            odd_x.append(xs)
            odd_y.append(ys)
        else:
            even_x.append(xs)
            even_y.append(ys)

    return (
        starts, ends, centers, total_w,
        gx, np.clip(gy, 0.0, 300.0),
        np.concatenate(odd_x), np.clip(np.concatenate(odd_y), 0.0, 300.0),
        np.concatenate(even_x), np.clip(np.concatenate(even_y), 0.0, 300.0),
    )


def _build_hist_data():
    """精确复刻原图 b 和 c 的离散长尾直方图分布。"""
    b_counts = {
        1: 19, 2: 9, 3: 11, 4: 6, 5: 3, 6: 2, 7: 2, 8: 4, 9: 1,
        12: 2, 13: 5, 14: 2, 15: 3, 16: 2, 17: 1, 18: 1, 20: 2, 21: 3,
        24: 1, 25: 1, 26: 1, 28: 1, 29: 1, 30: 1, 33: 1, 34: 1, 35: 2,
        37: 1, 38: 1, 42: 2, 43: 2, 46: 1, 47: 1, 51: 2, 52: 4, 53: 1,
        56: 1, 57: 1, 65: 2, 66: 1, 69: 1, 70: 1, 71: 1, 75: 1, 79: 1,
        80: 1, 84: 2, 103: 2, 111: 1, 115: 1, 119: 1, 120: 1, 121: 1,
        132: 1, 133: 1, 146: 1, 147: 1, 160: 2, 178: 1, 179: 1, 183: 1,
        184: 1, 196: 1, 197: 1, 205: 1, 214: 1,
    }
    c_counts = {
        1: 67, 2: 15, 3: 7, 4: 3, 5: 4, 6: 2, 7: 3, 8: 2, 9: 1,
        12: 2, 16: 1, 27: 1, 30: 1, 42: 1, 50: 1, 55: 1, 74: 1,
        76: 1, 79: 1, 85: 1, 114: 1, 124: 2, 139: 1, 150: 1,
    }
    return b_counts, c_counts


def _build_panel_d_data(rng: np.random.Generator, thresh: float = 7.3):
    # 区段间留极小缝隙，与原图中心带视觉对齐
    starts, ends, centers, total_w = _segment_layout(gap=10.0)

    def _base_cloud(is_top: bool):
        ox, oy, ex, ey = [], [], [], []
        for s in range(1, 23):
            seg_len = _SEG_LENGTHS[s - 1]
            # 自然起伏的灰带基底（模拟真实 -log10(P) 噪声上包络）
            n_pts = int(seg_len * 20)
            xs = rng.uniform(starts[s - 1], ends[s - 1], n_pts)
            rel_x = (xs - starts[s - 1]) / seg_len
            wave = 4.6 + 1.05 * np.sin(rel_x * 19.0 + s * 1.7) + 0.55 * np.cos(rel_x * 43.0 + s)
            wave = np.clip(wave, 3.2, 6.4)
            ys = (rng.beta(1.05, 1.55, n_pts) ** 0.72) * wave
            # 极少数中心微缺口（模拟原图区段内的窄白缝）
            if s in (1, 2, 9, 13, 14, 15, 21, 22):
                c0 = starts[s - 1] + seg_len * 0.48
                mask = np.abs(xs - c0) > 2.2
                xs, ys = xs[mask], ys[mask]
            if s % 2 == 1:
                ox.append(xs)
                oy.append(ys)
            else:
                ex.append(xs)
                ey.append(ys)
        return (
            np.concatenate(ox), np.concatenate(oy),
            np.concatenate(ex), np.concatenate(ey),
        )

    top_base = _base_cloud(True)
    bot_base = _base_cloud(False)

    # 上面板 16 个显著信号峰:
    # (label, seg, rel_x, peak_h, x_text_off, y_text, leader_mode, gap_top_dot, ha)
    top_peaks = [
        ("峰A1", 2, 0.13, 13.5, -34.0, 17.5, False, None, "center"),
        ("峰B2", 2, 0.72, 86.0, 0.0, 90.0, False, None, "center"),
        ("峰C1", 3, 0.56, 10.5, -48.0, 16.0, False, None, "center"),
        ("峰D1", 4, 0.05, 11.2, 24.0, 16.0, False, None, "center"),
        ("峰G1", 7, 0.54, 24.5, -42.0, 29.0, False, None, "center"),
        ("峰G2", 7, 0.86, 30.0, 10.0, 35.5, False, None, "center"),
        ("峰H1", 8, 0.72, 12.0, -4.0, 17.5, False, None, "center"),
        ("峰J1", 9, 0.18, 17.5, -2.0, 29.5, False, None, "center"),
        ("峰J2", 9, 0.55, 15.0, 12.0, 18.5, False, None, "center"),
        ("峰K1", 10, 0.90, 19.5, -46.0, 25.5, True, None, "right"),
        ("峰L1", 11, 0.15, 12.8, -82.0, 43.0, True, None, "right"),
        ("峰L2", 11, 0.42, 12.2, -96.0, 77.0, True, None, "right"),
        ("峰L3", 11, 0.48, 11.5, -104.0, 61.0, True, None, "right"),
        ("峰L4", 11, 0.88, 58.0, 18.0, 90.0, False, 86.0, "center"),
        ("峰M1", 12, 0.22, 12.0, 56.0, 17.5, False, None, "center"),
        ("峰P1", 15, 0.48, 11.2, -16.0, 17.5, False, None, "center"),
    ]

    # 下面板 3 个主显著信号峰（其余仅零星越线）
    bot_peaks = [
        ("峰B2", 2, 0.72, 33.5, 0.0, 42.5, False, None, "center"),
        ("峰D1", 4, 0.05, 12.2, 14.0, 21.0, False, None, "center"),
        ("峰G2", 7, 0.86, 13.8, -4.0, 22.5, False, None, "center"),
    ]
    bot_minor = [
        (2, 0.13, 8.5), (3, 0.56, 8.1), (7, 0.54, 8.6), (8, 0.72, 8.2),
        (9, 0.18, 8.8), (9, 0.55, 8.4), (10, 0.90, 8.7), (11, 0.15, 8.5),
        (11, 0.45, 8.9), (11, 0.88, 9.2), (12, 0.22, 8.4), (15, 0.48, 8.3),
    ]

    def _build_peak_pts(specs, minors=()):
        px, py = [], []
        for _, seg, rel, h, _, _, _, top_dot, _ in specs:
            x0 = starts[seg - 1] + rel * _SEG_LENGTHS[seg - 1]
            n_pts = int(18 + h * 1.15)
            ys = thresh + (h - thresh) * (rng.random(n_pts) ** 0.88)
            ys[0] = h
            if h > 60:
                # 高峰上部略微稀疏，呈现原图清晰的颗粒感
                keep = rng.random(len(ys)) < np.where(ys > 42, 0.48, 1.0)
                ys = ys[keep]
                ys = np.append(ys, [h, h * 0.88, h * 0.74, h * 0.62])
            if top_dot is not None:
                ys = np.append(ys, [top_dot])
            xs = x0 + rng.normal(0.0, 1.15, size=len(ys))
            px.append(xs)
            py.append(ys)
        for seg, rel, h in minors:
            x0 = starts[seg - 1] + rel * _SEG_LENGTHS[seg - 1]
            ys = np.linspace(thresh - 0.1, h, 7)
            xs = x0 + rng.normal(0.0, 1.0, size=len(ys))
            px.append(xs)
            py.append(ys)
        return np.concatenate(px), np.concatenate(py)

    top_red = _build_peak_pts(top_peaks)
    bot_red = _build_peak_pts(bot_peaks, bot_minor)

    return starts, ends, centers, total_w, top_base, bot_base, top_red, bot_red, top_peaks, bot_peaks


def build_figure() -> plt.Figure:
    colors = _resolve_colors()
    rng = np.random.default_rng(20261225)

    # 精确匹配原图 1404 x 1395 (ar = 1.0065)
    fig = plt.figure(figsize=(10.0, 9.936), facecolor="#FFFFFF")

    # ==========================================================
    # Panel a: 全宽多区段曼哈顿扫描图
    # ==========================================================
    ax_a = fig.add_axes([0.072, 0.788, 0.914, 0.194])
    (
        starts_a, ends_a, centers_a, total_wa,
        gx, gy, ox, oy, ex, ey,
    ) = _build_panel_a_data(rng)

    ax_a.scatter(gx, gy, s=3.9, c=colors["a_grey"], linewidths=0, alpha=0.96,
                 rasterized=True, zorder=1)
    ax_a.scatter(ox, oy, s=4.1, c=colors["a_green"], linewidths=0, alpha=0.95,
                 rasterized=True, zorder=2)
    ax_a.scatter(ex, ey, s=4.1, c=colors["a_blue"], linewidths=0, alpha=0.95,
                 rasterized=True, zorder=2)

    ax_a.set_xlim(0.0, total_wa)
    ax_a.set_ylim(0.0, 306.0)
    ax_a.set_xticks(centers_a)
    ax_a.set_xticklabels([str(i) for i in range(1, 23)], fontsize=9.1, color="#111111")
    ax_a.set_yticks([50, 100, 150, 200, 250, 300])
    ax_a.tick_params(axis="x", length=0, pad=5)
    ax_a.tick_params(axis="y", length=4.5, width=0.85, labelsize=9.8, colors="#111111")
    ax_a.set_ylabel(r"$-\log_{10}$($P$ 值)", fontsize=10.8, color="#111111", labelpad=5)
    ax_a.set_xlabel("区段编号", fontsize=10.8, color="#111111", labelpad=4)
    for sp in ax_a.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.85)
        sp.set_color("#222222")

    # ==========================================================
    # Panels b & c: 并排离散长尾直方图
    # ==========================================================
    b_counts, c_counts = _build_hist_data()

    # Panel b
    ax_b = fig.add_axes([0.074, 0.436, 0.382, 0.284])
    bx = np.array(sorted(b_counts.keys()), dtype=float)
    bh = np.array([b_counts[int(k)] for k in bx], dtype=float)
    ax_b.bar(bx, bh, width=1.12, color=colors["b_bar"], edgecolor="#222222",
             linewidth=0.32, align="center", zorder=3)
    ax_b.plot([-2.0, 222.0], [0.0, 0.0], color="#222222", linewidth=0.45, zorder=2)

    ax_b.set_xlim(-10.5, 230.0)
    ax_b.set_ylim(-0.95, 21.0)
    ax_b.set_xticks([0, 50, 100, 150, 200])
    ax_b.set_yticks([0, 5, 10, 15, 20])
    ax_b.tick_params(axis="both", length=4.2, width=0.9, labelsize=9.8, colors="#111111")
    ax_b.set_ylabel("信号区段数量", fontsize=10.8, color="#111111", labelpad=6)
    ax_b.set_xlabel("主导指标属于主类特征的\n区段关联特征数量",
                    fontsize=10.6, color="#111111", labelpad=6, linespacing=1.25)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.95)
    ax_b.spines["bottom"].set_linewidth(0.95)

    # Panel c
    ax_c = fig.add_axes([0.573, 0.436, 0.383, 0.284])
    cx = np.array(sorted(c_counts.keys()), dtype=float)
    ch = np.array([c_counts[int(k)] for k in cx], dtype=float)
    ax_c.bar(cx, ch, width=1.08, color=colors["c_bar"], edgecolor="#222222",
             linewidth=0.32, align="center", zorder=3)
    ax_c.plot([-1.5, 158.0], [0.0, 0.0], color="#222222", linewidth=0.45, zorder=2)

    ax_c.set_xlim(-8.0, 168.0)
    ax_c.set_ylim(-3.1, 71.0)
    ax_c.set_xticks([0, 50, 100, 150])
    ax_c.set_yticks([0, 20, 40, 60])
    ax_c.tick_params(axis="both", length=4.2, width=0.9, labelsize=9.8, colors="#111111")
    ax_c.set_ylabel("信号区段数量", fontsize=10.8, color="#111111", labelpad=6)
    ax_c.set_xlabel("主导指标属于非主类特征的\n区段关联特征数量",
                    fontsize=10.6, color="#111111", labelpad=6, linespacing=1.25)
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.95)
    ax_c.spines["bottom"].set_linewidth(0.95)

    # ==========================================================
    # Panel d: 上下镜像双向迈阿密扫描图
    # ==========================================================
    thresh = 7.3
    (
        starts_d, ends_d, centers_d, total_wd,
        top_base, bot_base, top_red, bot_red,
        top_peaks, bot_peaks,
    ) = _build_panel_d_data(rng, thresh=thresh)

    d_left, d_width = 0.060, 0.928
    ax_dt = fig.add_axes([d_left, 0.188, d_width, 0.146])
    ax_dm = fig.add_axes([d_left, 0.168, d_width, 0.020], sharex=ax_dt)
    ax_db = fig.add_axes([d_left, 0.024, d_width, 0.144], sharex=ax_dt)

    # 上子图
    t_ox, t_oy, t_ex, t_ey = top_base
    ax_dt.scatter(t_ox, t_oy, s=2.6, c=colors["d_odd"], linewidths=0,
                  alpha=0.92, rasterized=True, zorder=1)
    ax_dt.scatter(t_ex, t_ey, s=2.6, c=colors["d_even"], linewidths=0,
                  alpha=0.92, rasterized=True, zorder=1)
    ax_dt.axhline(thresh, color=colors["d_thresh"], linestyle=(0, (5.2, 2.8)),
                  linewidth=1.45, zorder=2)
    ax_dt.scatter(top_red[0], top_red[1], s=5.8, c=colors["d_peak"], linewidths=0,
                  alpha=0.96, rasterized=True, zorder=3)

    ax_dt.set_xlim(-6.0, total_wd + 6.0)
    ax_dt.set_ylim(0.0, 106.0)
    ax_dt.set_yticks([20, 40, 60, 80])
    ax_dt.tick_params(axis="x", bottom=False, labelbottom=False)
    ax_dt.tick_params(axis="y", length=4.0, width=0.85, labelsize=9.5, colors="#111111")
    ax_dt.set_ylabel(r"$-\log_{10}$($P$ 值)", fontsize=10.6, color="#111111", labelpad=5)
    ax_dt.set_title("稳态工况", fontsize=10.8, color="#111111", pad=5)
    for sp in ax_dt.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.85)
        sp.set_color("#222222")

    # 显著峰注释与独立引线（上面板，零文字重叠、零引线穿越文字）
    for label, seg, rel, peak_h, dx_text, y_text, use_leader, _, ha in top_peaks:
        x0 = starts_d[seg - 1] + rel * _SEG_LENGTHS[seg - 1]
        tx = x0 + dx_text
        if use_leader:
            lx_end = tx + 6.0 if ha == "right" else tx
            ly_end = y_text + 2.5 if ha == "right" else y_text - 1.5
            ax_dt.plot(
                [x0, lx_end],
                [peak_h + 1.8, ly_end],
                color="#111111",
                linewidth=0.95,
                solid_capstyle="round",
                zorder=4,
            )
        ax_dt.text(
            tx, y_text, label,
            ha=ha, va="bottom",
            fontsize=8.9, color="#111111", zorder=5,
        )

    # 中间区段编号条
    ax_dm.set_ylim(0.0, 1.0)
    ax_dm.axis("off")
    for i, xc in enumerate(centers_d, start=1):
        ax_dm.text(xc, 0.50, str(i), ha="center", va="center",
                   fontsize=9.1, color="#111111")

    # 下子图（倒置 Y 轴）
    b_ox, b_oy, b_ex, b_ey = bot_base
    ax_db.scatter(b_ox, b_oy, s=2.6, c=colors["d_odd"], linewidths=0,
                  alpha=0.92, rasterized=True, zorder=1)
    ax_db.scatter(b_ex, b_ey, s=2.6, c=colors["d_even"], linewidths=0,
                  alpha=0.92, rasterized=True, zorder=1)
    ax_db.axhline(thresh, color=colors["d_thresh"], linestyle=(0, (5.2, 2.8)),
                  linewidth=1.45, zorder=2)
    ax_db.scatter(bot_red[0], bot_red[1], s=5.8, c=colors["d_peak"], linewidths=0,
                  alpha=0.96, rasterized=True, zorder=3)

    ax_db.set_ylim(106.0, 0.0)
    ax_db.set_yticks([20, 40, 60, 80])
    ax_db.tick_params(axis="x", bottom=False, labelbottom=False)
    ax_db.tick_params(axis="y", length=4.0, width=0.85, labelsize=9.5, colors="#111111")
    ax_db.set_ylabel(r"$-\log_{10}$($P$ 值)", fontsize=10.6, color="#111111", labelpad=5)
    ax_db.set_xlabel("扰动工况", fontsize=10.8, color="#111111", labelpad=5)
    for sp in ax_db.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.85)
        sp.set_color("#222222")

    # 显著峰注释（下面板）
    for label, seg, rel, peak_h, dx_text, y_text, _, _, ha in bot_peaks:
        x0 = starts_d[seg - 1] + rel * _SEG_LENGTHS[seg - 1]
        ax_db.text(
            x0 + dx_text, y_text, label,
            ha=ha, va="top",
            fontsize=8.9, color="#111111", zorder=5,
        )

    # ==========================================================
    # Nature 风格粗体面板标签 a, b, c, d
    # ==========================================================
    fig.text(0.008, 0.985, "a", fontsize=15.0, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.008, 0.728, "b", fontsize=15.0, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.506, 0.728, "c", fontsize=15.0, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.008, 0.346, "d", fontsize=15.0, fontweight="bold", va="top", ha="left", color="#111111")

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "out.png"
    )
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
