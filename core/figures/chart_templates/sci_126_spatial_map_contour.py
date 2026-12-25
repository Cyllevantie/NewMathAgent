"""d00126 — 极地海冰空间分区地图与多情景质量演化趋势预测复合面板 (Nature Geoscience Fig.1 1:1 复刻)"""

from __future__ import annotations

import os
import sys
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.lines as mlines
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.ndimage import gaussian_filter

warnings.filterwarnings("ignore", category=RuntimeWarning)

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    """默认严格忠实原图配色；检测到 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP 时实时切换。"""
    use_nma = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_nma and get_palette is not None:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        c_ssp1 = pal[0]
        c_ssp1_line = pal[0]
        c_ssp2 = pal[1]
        c_ssp2_line = pal[1]
        c_ssp5 = pal[2]
        c_ssp5_line = pal[2]
        c_mh = pal[3]
        c_marker = pal[4]
    else:
        c_ssp1 = "#1E72B4"
        c_ssp1_line = "#0A188E"
        c_ssp2 = "#F5A60A"
        c_ssp2_line = "#F57E0E"
        c_ssp5 = "#D42A2F"
        c_ssp5_line = "#8B0B0F"
        c_mh = "#5B1A96"
        c_marker = "#FAD20A"

    cmap_name = os.environ.get("NMA_FIG_CMAP")
    if cmap_name:
        if get_colormap is not None:
            try:
                cmap = get_colormap(cmap_name)
            except Exception:
                cmap = plt.get_cmap(cmap_name)
        else:
            cmap = plt.get_cmap(cmap_name)
    else:
        cmap = LinearSegmentedColormap.from_list(
            "arctic_ice",
            [
                (0.00, "#FFFFFF"),
                (0.18, "#E8F0F8"),
                (0.42, "#8BB7DD"),
                (0.68, "#2A6BB0"),
                (0.88, "#0F4182"),
                (1.00, "#08295E"),
            ],
        )

    return {
        "ssp1_box": c_ssp1,
        "ssp1_line": c_ssp1_line,
        "ssp1_med": "#0D3A66" if not use_nma else c_ssp1_line,
        "ssp2_box": c_ssp2,
        "ssp2_line": c_ssp2_line,
        "ssp2_med": "#BA6D00" if not use_nma else c_ssp2_line,
        "ssp5_box": c_ssp5,
        "ssp5_line": c_ssp5_line,
        "ssp5_med": "#861215" if not use_nma else c_ssp5_line,
        "mh": c_mh,
        "marker": c_marker,
        "cmap": cmap,
    }


# ---------------------------------------------------------------------------
# 纯矢量离线北极海岸线多边形（经纬度 -> 极地平面投影）
# ---------------------------------------------------------------------------
def ll_to_xy(lon_deg, lat_deg):
    """北极极射赤面简化投影：0° 朝右下 (-75°)，90°E 朝右上 (+15°)，180° 朝左上 (+105°)，90°W 朝左下 (-165°)。"""
    r = 90.0 - np.asarray(lat_deg, dtype=float)
    theta = np.deg2rad(np.asarray(lon_deg, dtype=float) - 75.0)
    return r * np.cos(theta), r * np.sin(theta)


def get_arctic_land_polygons():
    """纯矢量离线北极陆地多边形：欧亚大陆、北美/阿拉斯加/哈得孙湾、格陵兰、加北群岛、新地岛、斯瓦尔巴、北地群岛、新西伯利亚群岛、冰岛、不列颠。"""
    # 欧亚大陆北岸（经度从 -10°E 经北欧、巴伦支海、喀拉海、拉普捷夫海、东西伯利亚海至白令海峡 190°E）
    # 后缘沿 lat=38° 密集插值，确保多边形完全绕行圆盘外侧而不横穿北极点！
    eurasia_coast = [
        (-10, 50), (-4, 51), (2, 51), (5, 53.2), (8.5, 54), (9.5, 56), (11, 55),
        (10.5, 58), (8, 58.2), (5.5, 59.5), (5.0, 62.2), (8.5, 63.8), (12.5, 66.2),
        (15.5, 68.5), (19.0, 69.8), (24.0, 70.8), (28.5, 70.8), (32.0, 69.6),
        (36.0, 69.0), (41.0, 67.2), (38.5, 65.0), (35.0, 64.5), (37.5, 66.0),
        (41.5, 66.8), (44.0, 67.2), (46.5, 68.3), (52.0, 68.6), (57.5, 68.4),
        (60.5, 69.6), (65.0, 67.8), (67.5, 70.2), (69.0, 72.6), (72.5, 72.8),
        (73.8, 70.0), (76.5, 72.6), (80.5, 73.2), (84.0, 73.6), (88.0, 74.8),
        (94.0, 76.2), (101.0, 77.4), (106.0, 77.3), (113.0, 75.5), (109.5, 73.5),
        (115.0, 73.2), (122.0, 73.8), (127.0, 73.2), (132.0, 71.8), (139.0, 72.6),
        (146.0, 72.1), (152.0, 71.2), (159.0, 70.2), (165.0, 69.8), (171.0, 69.6),
        (178.0, 68.8), (185.0, 67.4), (190.5, 66.0), (186.0, 64.0), (180.0, 62.5),
        (174.0, 61.5), (168.0, 59.8), (163.5, 56.5), (160.0, 52.0), (156.0, 50.0),
    ]
    eurasia_back = [(lon, 38.0) for lon in np.linspace(156.0, -10.0, 26)]
    eurasia = eurasia_coast + eurasia_back

    # 北美大陆北岸（经度从白令海峡 -168° 经阿拉斯加、波弗特海、哈得孙湾、拉布拉多至 -55°）
    # 后缘沿 lat=38° 密集插值，避免弦切穿北极！
    na_coast = [
        (-168.0, 65.5), (-166.5, 68.2), (-162.5, 70.1), (-156.5, 71.2), (-151.0, 70.6),
        (-145.0, 70.1), (-139.0, 69.6), (-133.0, 69.4), (-128.0, 70.0), (-123.0, 69.5),
        (-116.0, 68.8), (-110.0, 68.4), (-103.0, 68.0), (-96.5, 68.5), (-93.5, 70.6),
        (-91.5, 68.5), (-87.5, 67.0), (-84.0, 65.8), (-88.0, 63.0), (-92.5, 59.5),
        (-91.0, 56.8), (-85.5, 55.2), (-79.5, 52.2), (-76.5, 56.0), (-78.0, 61.0),
        (-74.0, 62.3), (-69.5, 60.8), (-64.5, 60.0), (-60.5, 56.5), (-56.5, 52.5),
        (-59.0, 48.0), (-64.0, 44.5),
    ]
    na_back = [(lon, 38.0) for lon in np.linspace(-64.0, -168.0, 22)]
    north_america = na_coast + na_back

    # 格陵兰岛（经典楔形轮廓）
    greenland = [
        (-44.0, 60.0), (-48.5, 61.2), (-51.8, 64.5), (-53.6, 68.2), (-56.0, 71.8),
        (-61.0, 75.0), (-67.5, 77.2), (-72.0, 79.0), (-66.0, 81.2), (-56.0, 82.6),
        (-42.0, 83.2), (-30.0, 82.6), (-20.0, 81.2), (-18.0, 77.8), (-20.5, 74.0),
        (-22.5, 70.2), (-27.0, 67.5), (-34.0, 65.6), (-39.5, 62.5),
    ]
    baffin = [
        (-65.5, 62.8), (-73.0, 64.8), (-78.5, 67.2), (-82.5, 70.0), (-86.0, 72.4),
        (-81.0, 73.6), (-73.5, 71.5), (-67.0, 68.5), (-62.5, 65.8),
    ]
    ellesmere = [
        (-82.0, 76.4), (-88.0, 78.2), (-85.5, 81.2), (-74.0, 82.8), (-63.0, 81.8),
        (-68.0, 79.4), (-74.5, 77.4),
    ]
    devon = [
        (-92.0, 74.8), (-88.0, 75.6), (-81.0, 75.5), (-82.5, 74.4), (-90.0, 74.3),
    ]
    victoria = [
        (-118.5, 70.4), (-116.0, 72.8), (-109.0, 73.2), (-103.0, 71.6),
        (-102.0, 69.8), (-108.5, 68.9), (-115.0, 69.2),
    ]
    banks = [
        (-125.5, 71.6), (-124.0, 74.0), (-118.5, 74.3), (-116.8, 72.2), (-120.5, 71.2),
    ]
    novaya_zemlya = [
        (53.5, 70.8), (55.5, 72.4), (58.5, 74.2), (63.5, 76.0), (68.5, 76.8),
        (69.2, 76.0), (64.5, 74.2), (59.5, 72.4), (56.5, 70.6),
    ]
    svalbard = [
        (11.0, 76.8), (15.0, 77.6), (19.0, 78.8), (24.0, 79.8), (20.0, 80.5),
        (14.5, 79.8), (11.2, 78.4),
    ]
    severnaya = [
        (93.5, 78.4), (97.5, 80.4), (103.5, 80.8), (106.0, 79.5), (101.0, 78.2),
    ]
    new_sib = [
        (137.0, 74.8), (143.5, 76.0), (150.5, 75.4), (147.0, 74.0), (139.0, 74.2),
    ]
    wrangel = [
        (178.0, 70.8), (182.5, 71.5), (183.0, 70.6), (178.5, 70.5),
    ]
    iceland = [
        (-24.2, 64.0), (-23.5, 66.0), (-18.5, 66.4), (-14.2, 65.2),
        (-16.0, 63.6), (-21.0, 63.5),
    ]
    uk = [
        (-5.5, 50.3), (-5.0, 54.5), (-5.5, 58.3), (-2.0, 57.8),
        (1.6, 52.8), (-1.2, 50.4),
    ]
    return [
        eurasia, north_america, greenland, baffin, ellesmere, devon,
        victoria, banks, novaya_zemlya, svalbard, severnaya,
        new_sib, wrangel, iceland, uk,
    ]


def draw_polar_map(ax, scenario: str, colors: dict, title: str, title_color: str,
                   R_max: float = 36.0, show_markers: bool = False):
    """绘制单个极地海冰覆盖概率圆盘图。"""
    ax.set_aspect("equal")
    ax.set_xlim(-R_max * 1.03, R_max * 1.03)
    ax.set_ylim(-R_max * 1.03, R_max * 1.03)
    ax.axis("off")

    # 海洋网格（用于计算海冰覆盖概率 P(ice) 与等值线）
    n = 190
    gx = np.linspace(-R_max, R_max, n)
    gy = np.linspace(-R_max, R_max, n)
    XX, YY = np.meshgrid(gx, gy)
    RR = np.hypot(XX, YY)
    TH = np.arctan2(YY, XX)
    lon = (np.rad2deg(TH) + 75.0) % 360.0
    lon_rad = np.deg2rad(lon)

    # 构造随场景变化的真实北极海冰分布场
    # 沿经度调制冰缘半径：白令/鄂霍次克、格陵兰西侧/巴芬湾延展，挪威海/巴伦支海暖流凹进
    lobe = (
        5.5 * np.exp(-((lon - 172.0 + 180) % 360 - 180) ** 2 / 700.0)   # 白令海舌状延展
        + 4.8 * np.exp(-((lon - 305.0 + 180) % 360 - 180) ** 2 / 900.0) # 巴芬湾/拉布拉多舌状延展
        + 2.4 * np.exp(-((lon - 280.0 + 180) % 360 - 180) ** 2 / 600.0) # 哈得孙湾
        - 3.8 * np.exp(-((lon - 20.0 + 180) % 360 - 180) ** 2 / 800.0)  # 挪威海凹进
        + 1.1 * np.sin(2.0 * lon_rad - 0.5)
    )
    if scenario == "MH":
        r_edge = 18.6 + 1.05 * lobe
        sharp = 0.36
        core = 0.98
        r_edge = r_edge + 2.2 * np.exp(-((lon - 170 + 180) % 360 - 180) ** 2 / 650.0)
        r_edge = r_edge + 1.5 * np.exp(-((lon - 332 + 180) % 360 - 180) ** 2 / 500.0)
    elif scenario == "HIST":
        r_edge = 15.6 + 0.98 * lobe
        sharp = 0.39
        core = 1.00
    else:  # SSP5
        r_edge = 11.8 + 0.80 * lobe
        sharp = 0.33
        core = 0.86

    dist = (r_edge - RR) * sharp
    p_ice = core / (1.0 + np.exp(-dist))
    # 内部轻微空间纹理
    rng = np.random.default_rng({"MH": 11, "HIST": 22, "SSP5": 33}[scenario])
    noise = gaussian_filter(rng.normal(0, 0.14, (n, n)), sigma=4.2)
    p_ice = np.clip(p_ice + noise * (p_ice > 0.08), 0.0, 1.0)
    p_ice = gaussian_filter(p_ice, sigma=1.1)

    # 圆形裁切路径
    circle_clip = mpatches.Circle((0, 0), R_max, transform=ax.transData,
                                  facecolor="#FFFFFF", edgecolor="none", zorder=0)
    ax.add_patch(circle_clip)

    # 渲染海冰概率场
    im = ax.pcolormesh(XX, YY, np.where(RR <= R_max, p_ice, np.nan),
                       cmap=colors["cmap"], vmin=0.0, vmax=1.0,
                       shading="gouraud", rasterized=True, zorder=1)
    im.set_clip_path(circle_clip)

    # 陆地多边形（盖在海冰上方）
    polys = get_arctic_land_polygons()
    land_mask = np.zeros_like(RR, dtype=bool)
    pts = np.column_stack([XX.ravel(), YY.ravel()])
    for poly in polys:
        lons = [p[0] for p in poly]
        lats = [p[1] for p in poly]
        px, py = ll_to_xy(lons, lats)
        patch = mpatches.Polygon(
            np.column_stack([px, py]), closed=True,
            facecolor="#D4D5D7", edgecolor="#7B7E82", linewidth=0.75, zorder=3,
        )
        ax.add_patch(patch)
        patch.set_clip_path(circle_clip)
        mp = MplPath(np.column_stack([px, py]))
        land_mask |= mp.contains_points(pts).reshape(RR.shape)

    # 等值线 P = 0.15（仅海洋区域）
    p_ocean = np.where(land_mask | (RR > R_max - 0.5), np.nan, p_ice)
    if scenario == "MH":
        cs = ax.contour(XX, YY, p_ocean, levels=[0.15], colors=[colors["mh"]],
                        linewidths=1.85, zorder=4)
        for col in cs.collections if hasattr(cs, "collections") else []:
            col.set_clip_path(circle_clip)
    elif scenario == "HIST":
        # 观测边界（黑色粗线，略带随机起伏）
        obs_field = 1.0 / (1.0 + np.exp(-(r_edge + 1.0 * np.sin(5 * lon_rad) - RR) * 0.42))
        obs_ocean = np.where(land_mask | (RR > R_max - 0.5), np.nan, obs_field)
        cs_mmm = ax.contour(XX, YY, p_ocean, levels=[0.15], colors=["#7D8085"],
                            linewidths=1.5, zorder=4)
        cs_obs = ax.contour(XX, YY, obs_ocean, levels=[0.15], colors=["#111111"],
                            linewidths=2.0, zorder=5)
        for c in (cs_mmm, cs_obs):
            for col in c.collections if hasattr(c, "collections") else []:
                col.set_clip_path(circle_clip)
    else:
        cs = ax.contour(XX, YY, p_ocean, levels=[0.15], colors=[colors["ssp5_line"]],
                        linewidths=1.8, zorder=4)
        for col in cs.collections if hasattr(cs, "collections") else []:
            col.set_clip_path(circle_clip)

    # MH 观测代理站点散点（黄圆与黄三角，贴合北极陆架海冰边缘）
    if show_markers:
        circle_sites = [
            (-170, 62), (-166, 70), (-150, 72), (-132, 71), (-118, 73),
            (-96, 70), (-82, 72), (-68, 75), (-56, 67), (-57, 62),
            (-26, 68), (-14, 71), (-4, 74), (10, 76), (18, 72),
            (32, 72), (56, 74), (108, 78), (138, 75), (168, 72),
        ]
        tri_sites = [
            (-136, 75), (-72, 79), (-42, 63), (48, 70), (124, 74),
        ]
        cx, cy = ll_to_xy([s[0] for s in circle_sites], [s[1] for s in circle_sites])
        tx, ty = ll_to_xy([s[0] for s in tri_sites], [s[1] for s in tri_sites])
        ax.scatter(cx, cy, s=78, marker="o", facecolor=colors["marker"],
                   edgecolor="#111111", linewidth=0.9, zorder=7)
        ax.scatter(tx, ty, s=86, marker="^", facecolor=colors["marker"],
                   edgecolor="#111111", linewidth=0.9, zorder=7)

    # 黑色圆盘外框
    outer = mpatches.Circle((0, 0), R_max, transform=ax.transData,
                            facecolor="none", edgecolor="#1A1A1A", linewidth=1.2, zorder=8)
    ax.add_patch(outer)

    # 经度标注（180°, 90° E, 0°, 90° W）
    for lon_lbl, txt in [(180, "180°"), (90, "90° E"), (0, "0°"), (-90, "90° W")]:
        th = np.deg2rad(lon_lbl - 75.0)
        lx = (R_max + 3.2) * np.cos(th)
        ly = (R_max + 3.2) * np.sin(th)
        ha = "center"
        va = "center"
        if lon_lbl == 90:
            ha = "left"
        elif lon_lbl == -90:
            ha = "right"
        ax.text(lx, ly, txt, fontsize=8.8, color="#1F2429", ha=ha, va=va, clip_on=False)

    # 子图标题（置于圆盘正上方）
    ax.text(0, R_max + 6.4, title, fontsize=11.0,
            fontweight="bold" if scenario in ("MH", "SSP5") else "normal",
            color=title_color, ha="center", va="bottom", clip_on=False)


def main() -> None:
    colors = resolve_colors()
    fig = plt.figure(figsize=(11.96, 8.0), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # 1. 顶部三个极地海冰空间分布圆盘图（精心排布确保四周经度标注零碰撞）
    # ------------------------------------------------------------------
    ax_mh = fig.add_axes([0.042, 0.598, 0.194, 0.290])
    draw_polar_map(ax_mh, "MH", colors, "全新世中期 (MH)", colors["mh"], show_markers=True)

    ax_hist = fig.add_axes([0.312, 0.514, 0.192, 0.287])
    draw_polar_map(ax_hist, "HIST", colors, "历史基准期", "#5B6066", show_markers=False)

    ax_ssp5 = fig.add_axes([0.550, 0.625, 0.194, 0.290])
    draw_polar_map(ax_ssp5, "SSP5", colors, "高排放情景 (SSP5)", colors["ssp5_line"], show_markers=False)

    # 水平色条 P(冰层覆盖)
    ax_cb = fig.add_axes([0.232, 0.908, 0.114, 0.015])
    cb_grad = np.linspace(0, 1, 256).reshape(1, -1)
    ax_cb.imshow(cb_grad, aspect="auto", cmap=colors["cmap"], vmin=0, vmax=1, extent=[0, 1, 0, 1])
    ax_cb.set_yticks([])
    ax_cb.set_xticks([0, 0.5, 1.0])
    ax_cb.set_xticklabels(["0", "0.5", "1.0"], fontsize=9.5, color="#1F2429")
    ax_cb.xaxis.tick_top()
    ax_cb.tick_params(axis="x", length=3, pad=3, width=0.8)
    for sp in ax_cb.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#2B2F33")
    fig.text(0.289, 0.960, "覆盖概率 $P$(冰层)", ha="center", va="bottom",
             fontsize=10.5, color="#11151A")

    # 顶部等值线图例
    top_handles = [
        mlines.Line2D([], [], color="#7D8085", lw=1.9, label="模式均值 $P$ = 0.15"),
        mlines.Line2D([], [], color="#111111", lw=2.0, label="观测海冰边界 (SIE)"),
    ]
    fig.legend(handles=top_handles, loc="upper left", bbox_to_anchor=(0.388, 0.968),
               frameon=False, fontsize=9.8, handlelength=1.8, labelspacing=0.4)

    # MH 站点图例
    mh_handles = [
        mlines.Line2D([], [], marker="o", color="none", markerfacecolor=colors["marker"],
                      markeredgecolor="#111111", markersize=8.5, markeredgewidth=0.9,
                      label=r"双指标观测站点 ($\ln P_B$ 与 $\ln P_D$)"),
        mlines.Line2D([], [], marker="^", color="none", markerfacecolor=colors["marker"],
                      markeredgecolor="#111111", markersize=9.0, markeredgewidth=0.9,
                      label=r"单指标观测站点 (仅 $\ln P_B$)"),
    ]
    fig.legend(handles=mh_handles, loc="upper left", bbox_to_anchor=(0.032, 0.562),
               frameon=False, fontsize=9.2, handletextpad=0.35, labelspacing=0.42)

    # ------------------------------------------------------------------
    # 2. 左下：全新世辐射强迫与温室气体强迫 (12 -> 0 ka BP)
    # ------------------------------------------------------------------
    ax_f_left = fig.add_axes([0.075, 0.073, 0.228, 0.365])
    ax_f_left.set_xlim(12.0, 0.0)
    ax_f_left.set_ylim(-2.0, 8.0)
    ax_f_left.set_xticks([12.0, 6.0])
    ax_f_left.set_xticklabels(["12", "6"], fontsize=10.2)
    ax_f_left.set_yticks([-2, 0, 2, 4, 6, 8])
    ax_f_left.set_yticklabels(["−2", "0", "2", "4", "6", "8"], fontsize=10.2)
    ax_f_left.set_ylabel("强迫变化 Δ$F$ (W m$^{-2}$)", fontsize=11.0, labelpad=6)
    ax_f_left.set_xlabel("演化时间 (ka BP)", fontsize=11.0, labelpad=7)
    ax_f_left.spines["top"].set_visible(False)
    ax_f_left.spines["right"].set_visible(False)
    ax_f_left.spines["left"].set_linewidth(0.9)
    ax_f_left.spines["bottom"].set_linewidth(0.9)
    ax_f_left.tick_params(direction="out", length=4, width=0.85)

    t_ka = np.linspace(12.0, 0.0, 260)
    insol_ka = 4.25 * np.exp(-((t_ka - 9.4) / 6.3) ** 2) - 0.12
    insol_ka = insol_ka - (insol_ka[-1] - 0.0) * (1.0 - t_ka / 12.0) ** 1.4
    rng = np.random.default_rng(7)
    ghg_ka = -0.82 + 0.26 * np.sin((t_ka - 3.5) * 0.45) + 0.04 * np.sin(t_ka * 3.1)
    ghg_ka += rng.normal(0, 0.055, size=t_ka.size)
    ghg_ka = np.where(t_ka > 11.4, -1.85 + (12.0 - t_ka) * 1.1, ghg_ka)
    # 全新世末期快速抬升
    ghg_ka += 1.45 * np.exp(-((t_ka) / 0.28) ** 2)
    ax_f_left.plot(t_ka, insol_ka, color="#B8BCC0", ls="--", lw=2.0, zorder=2)
    ax_f_left.plot(t_ka, ghg_ka, color="#7A7E84", ls="-", lw=2.1, zorder=3)

    # ------------------------------------------------------------------
    # 3. 右下：历史至未来强迫演变 (1950 -> 2100 CE，共享底部坐标轴)
    # ------------------------------------------------------------------
    ax_f_right = fig.add_axes([0.313, 0.073, 0.463, 0.365])
    ax_f_right.set_xlim(1950, 2100)
    ax_f_right.set_ylim(-2.0, 8.0)
    ax_f_right.set_xticks([1975, 2000, 2025, 2050, 2075, 2100])
    ax_f_right.set_xticklabels(["1975", "2000", "2025", "2050", "2075", "2100"], fontsize=10.2)
    ax_f_right.set_yticks([])
    ax_f_right.set_xlabel("模拟年份 (CE)", fontsize=11.0, labelpad=7)
    ax_f_right.patch.set_alpha(0.0)
    for sp in ("top", "right", "left"):
        ax_f_right.spines[sp].set_visible(False)
    ax_f_right.spines["bottom"].set_linewidth(0.9)
    ax_f_right.tick_params(axis="x", direction="out", length=4, width=0.85)

    # 断轴斜杠标记 "//"
    fig.text(0.304, 0.073, "/", fontsize=14, ha="center", va="center", color="#1A1A1A", fontweight="normal")
    fig.text(0.312, 0.073, "/", fontsize=14, ha="center", va="center", color="#1A1A1A", fontweight="normal")

    t_hist = np.linspace(1950, 2015, 66)
    t_fut = np.linspace(2015, 2100, 86)
    u = (t_fut - 2015.0) / 85.0

    # 高纬平均日照（近乎平坦）
    ax_f_right.plot([1950, 2100], [-0.08, -0.16], color="#B8BCC0", ls="--", lw=2.0, zorder=2)

    # 历史 GHG 强迫
    f_hist = 1.25 + 1.92 * ((t_hist - 1950.0) / 65.0) ** 1.05 + 0.05 * np.sin((t_hist - 1950) * 0.25)
    f_end = f_hist[-1]
    ax_f_right.plot(t_hist, f_hist, color="#7A7E84", lw=2.15, zorder=3)

    # 未来三情景强迫分支
    f_ssp5 = f_end + 3.25 * (u ** 1.10) - 0.15 * np.sin(np.pi * u) * u
    f_ssp2 = f_end + 0.65 * np.sin(0.5 * np.pi * u) + 0.08 * (1 - np.exp(-3 * u))
    f_ssp2 = f_end + 0.72 * (1 - (1 - u) ** 2.4)
    f_ssp1 = f_end + 0.28 * np.sin(np.pi * u) - 0.92 * (u ** 1.55)
    ax_f_right.plot(t_fut, f_ssp5, color=colors["ssp5_line"], lw=2.3, zorder=4)
    ax_f_right.plot(t_fut, f_ssp2, color=colors["ssp2_line"], lw=2.3, zorder=4)
    ax_f_right.plot(t_fut, f_ssp1, color=colors["ssp1_line"], lw=2.3, zorder=4)

    # ------------------------------------------------------------------
    # 4. 中上：历史观测与多情景三月海冰范围（共享 1950-2100 横轴，对齐右侧 21..3 倒序轴）
    # ------------------------------------------------------------------
    ax_sie = fig.add_axes([0.313, 0.210, 0.463, 0.735])
    ax_sie.set_xlim(1950, 2100)
    ax_sie.set_ylim(21.0, 3.0)
    ax_sie.patch.set_alpha(0.0)
    ax_sie.axis("off")

    t_obs = np.arange(1950, 2026)
    rng2 = np.random.default_rng(42)
    obs_smooth = 15.10 + 0.28 * np.sin((t_obs - 1950) / 14.0) - 1.45 * ((t_obs - 1950) / 75.0) ** 2.1
    obs_annual = obs_smooth + rng2.normal(0, 0.40, size=t_obs.size)
    # 模拟 1968-1975 波动特征
    obs_annual[16:22] += np.array([-0.3, 0.2, 0.82, -0.48, 0.35, -0.38])

    mmm_hist = 16.05 + 0.08 * np.sin((t_hist - 1950) / 12.0) - 1.40 * ((t_hist - 1950) / 65.0) ** 2.0
    m_end = mmm_hist[-1]

    # 未来海冰范围（倒序轴上数值越小位置越高）
    sie_ssp1 = m_end + (14.68 - m_end) * (1.0 - (1.0 - u) ** 1.9)
    sie_ssp2 = m_end + (13.48 - m_end) * (1.0 - (1.0 - u) ** 1.55)
    sie_ssp5 = m_end + (10.30 - m_end) * (0.68 * u + 0.32 * u ** 2.8) + 0.25 * np.sin(2.0 * np.pi * u) * (1 - u)

    ax_sie.plot(t_obs, obs_annual, color="#1A1A1A", lw=0.95, zorder=2)
    ax_sie.plot(t_obs, obs_smooth, color="#111111", lw=2.35, zorder=4)
    ax_sie.plot(t_hist, mmm_hist, color="#7A7E84", lw=2.15, zorder=3)
    ax_sie.plot(t_fut, sie_ssp5, color=colors["ssp5_line"], lw=2.35, zorder=5)
    ax_sie.plot(t_fut, sie_ssp2, color=colors["ssp2_line"], lw=2.35, zorder=5)
    ax_sie.plot(t_fut, sie_ssp1, color=colors["ssp1_line"], lw=2.35, zorder=5)

    # 曲线旁标注
    sie_handles = [
        mlines.Line2D([], [], color="#1A1A1A", lw=1.0, label="年度值"),
        mlines.Line2D([], [], color="#111111", lw=2.4, label="30 年平滑"),
    ]
    fig.legend(handles=sie_handles, loc="upper left", bbox_to_anchor=(0.155, 0.502),
               frameon=False, fontsize=9.8, handlelength=1.9, labelspacing=0.35)
    fig.text(0.305, 0.448, "观测值", fontsize=9.8, style="italic", color="#111111", ha="right", va="center")
    fig.text(0.305, 0.411, "模式均值", fontsize=9.8, style="italic", color="#44484D", ha="right", va="center")

    # ------------------------------------------------------------------
    # 5. 右侧：2090–2099 多情景三月海冰范围箱线图（共享倒序右 Y 轴）
    # ------------------------------------------------------------------
    ax_box = fig.add_axes([0.780, 0.210, 0.145, 0.735])
    ax_box.set_xlim(0.2, 3.85)
    ax_box.set_ylim(21.0, 3.0)
    ax_box.set_xticks([])
    ax_box.yaxis.tick_right()
    ax_box.yaxis.set_label_position("right")
    ax_box.set_yticks([3, 6, 9, 12, 15, 18, 21])
    ax_box.set_yticklabels(["3", "6", "9", "12", "15", "18", "21"], fontsize=10.2)
    ax_box.set_ylabel("三月海冰范围 (百万 km$^2$)", fontsize=11.0, rotation=270, labelpad=18)
    for sp in ("top", "left", "bottom"):
        ax_box.spines[sp].set_visible(False)
    ax_box.spines["right"].set_linewidth(0.95)
    ax_box.tick_params(axis="y", direction="out", length=4, width=0.85, pad=4)

    box_specs = [
        # (x, q1, med, q3, wlo, whi, face, med_col, label)
        (0.90, 13.4, 14.55, 16.65, 11.6, 20.5, colors["ssp1_box"], colors["ssp1_med"], "情景1"),
        (1.90, 12.25, 13.70, 15.55, 10.25, 18.4, colors["ssp2_box"], colors["ssp2_med"], "情景2"),
        (2.90, 8.90, 11.40, 13.50, 3.70, 17.15, colors["ssp5_box"], colors["ssp5_med"], "情景3"),
    ]
    bw = 0.56
    for bx, q1, med, q3, wlo, whi, fcol, mcol, lbl in box_specs:
        # 须线（注意倒序轴：数值小在上，数值大在下）
        ax_box.plot([bx, bx], [wlo, q1], color=fcol, lw=1.25, zorder=2)
        ax_box.plot([bx, bx], [q3, whi], color=fcol, lw=1.25, zorder=2)
        ax_box.plot([bx - 0.19, bx + 0.19], [wlo, wlo], color=fcol, lw=1.25, zorder=2)
        ax_box.plot([bx - 0.19, bx + 0.19], [whi, whi], color=fcol, lw=1.25, zorder=2)
        # 箱体
        rect = mpatches.Rectangle(
            (bx - bw / 2.0, q1), bw, q3 - q1,
            facecolor=fcol, edgecolor=mcol, linewidth=0.95, zorder=3,
        )
        ax_box.add_patch(rect)
        # 中位线
        ax_box.plot([bx - bw / 2.0, bx + bw / 2.0], [med, med],
                    color=mcol, lw=1.45, zorder=4)
        # 顶部彩色情景标签
        ax_box.text(bx, 2.55, lbl, color=fcol, fontsize=10.8, fontweight="bold",
                    ha="center", va="bottom", clip_on=False)

    ax_box.text(3.38, 2.55, "(2090–2099)", color="#1A1A1A", fontsize=9.8,
                ha="left", va="bottom", clip_on=False)

    # 右下强迫曲线图例
    frc_handles = [
        mlines.Line2D([], [], color="#7A7E84", lw=2.3, ls="-", label="温室效应强迫"),
        mlines.Line2D([], [], color="#B8BCC0", lw=2.3, ls="--", label=">65°N 平均日照"),
    ]
    fig.legend(handles=frc_handles, loc="lower left", bbox_to_anchor=(0.786, 0.055),
               frameon=False, fontsize=9.5, handlelength=1.7, labelspacing=0.45)

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00126.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
