# -*- coding: utf-8 -*-
"""
1:1 像素级复刻：d00033（Nature · 双势阱耦合本征模态杂化与局域态密度 LDOS 场分布面板）
脱敏主题：二维晶格中圆形/椭圆势阱的本征模态杂化（s, p_x, p_y -> sp^2）与 LDOS 数值/解析对比
"""
import os
import sys
from pathlib import Path

import numpy as np
from scipy.special import jv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon, Circle
from matplotlib.collections import LineCollection

# 兼容导入 NewMathAgent 调色板工具
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None

# 字体与公式排版设置（零 RuntimeWarning）
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    """默认 100% 忠实原图取色；环境变量存在时切换至实时调色板。"""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP"))

    if has_pal and get_palette is not None:
        pal = get_palette("auto")
        base = ["#0909FC", "#FE2323", "#79937E", "#4CB04A", "#E6DEE8", "#2C2D9E"]
        p = list(pal) + [c for c in base if c not in pal]
        c_dash = p[0]
        c_px = p[0]
        c_py = p[1]
        c_s = "#6E7680"
        c_hyb = p[2]
        c_qd = p[3]
        c_lat_bg = "#F4F1F5"
        c_hex = "#B7BCC2"
    else:
        c_dash = "#0909FC"      # 电光蓝虚线包络
        c_px = "#C2DCF2"        # 柔和浅天蓝 p_x
        c_py = "#F9C6CC"        # 柔和浅樱粉 p_y
        c_s = "#7B7F84"         # 半透明灰 s 轨道
        c_hyb = "#C6D8B4"       # 柔和橄榄鼠尾草绿 sp^2 杂化
        c_qd = "#46B042"        # 鲜明翠绿势阱核心
        c_lat_bg = "#FDF0FA"    # 极浅粉紫晶格底色
        c_hex = "#AFA5B3"       # 浅灰六角晶格线（清晰可见）

    if has_cmap:
        cname = os.environ["NMA_FIG_CMAP"]
        try:
            cmap = plt.get_cmap(cname)
        except Exception:
            cmap = get_colormap(cname) if get_colormap is not None else plt.get_cmap("viridis")
    else:
        # 精确复刻原图电光蓝 -> 柔和浅蓝紫 -> 纯白 -> 浅珊瑚红 -> 电光红 LDOS 色带
        cmap = LinearSegmentedColormap.from_list(
            "nature_elec_ldos",
            [
                (0.00, "#0909FC"),
                (0.16, "#1E25FC"),
                (0.32, "#7A7EFF"),
                (0.49, "#FBFBFF"),
                (0.66, "#FF9494"),
                (0.83, "#FE3B3B"),
                (1.00, "#FE0909"),
            ],
            N=512,
        )

    return {
        "dash": c_dash,
        "px": c_px,
        "py": c_py,
        "s": c_s,
        "hyb": c_hyb,
        "qd": c_qd,
        "lat_bg": c_lat_bg,
        "hex": c_hex,
        "cmap": cmap,
        "has_pal": has_pal,
    }


def make_orbital_lobe(theta_array, angle0, stretch=0.92, sharpness=3.6):
    """生成修长圆润的泪滴形 p 轨道单瓣轮廓（彼此留出干净白隙，无侧向重叠）。"""
    phi = theta_array - angle0
    c = np.maximum(0.0, np.cos(phi))
    r = (c ** sharpness) * stretch
    return np.column_stack([r * np.cos(theta_array), r * np.sin(theta_array)])


def make_sp2_lobe(angle0, main_scale=0.86, back_scale=0.26):
    """生成经典修长叶状 sp^2 杂化轨道（主瓣优雅狭长、背瓣小巧对称，零 RuntimeWarning）。"""
    t = np.linspace(0, 2 * np.pi, 480)
    ct = np.cos(t)
    c_pos = np.maximum(0.0, ct)
    c_neg = np.maximum(0.0, -ct)
    r_pos = (c_pos ** 3.6) * main_scale
    r_neg = (c_neg ** 2.6) * back_scale
    r = np.where(ct >= 0.0, r_pos, r_neg)
    ang = t + angle0
    return np.column_stack([r * np.cos(ang), r * np.sin(ang)])


def draw_probe_tip(ax, angle_deg, r_inner=1.04, r_outer=1.36, half_w=0.105):
    """绘制面板 b 外侧三个渐变微扰探针楔形箭头（光滑灰白渐变）。"""
    ang = np.deg2rad(angle_deg)
    u = np.array([np.cos(ang), np.sin(ang)])
    v = np.array([-np.sin(ang), np.cos(ang)])
    n_seg = 24
    for i in range(n_seg):
        t0 = i / n_seg
        t1 = (i + 1) / n_seg
        rr0 = r_inner + (r_outer - r_inner) * t0
        rr1 = r_inner + (r_outer - r_inner) * t1
        hw0 = 0.012 + half_w * t0
        hw1 = 0.012 + half_w * t1
        pts = np.array([
            rr0 * u - hw0 * v,
            rr0 * u + hw0 * v,
            rr1 * u + hw1 * v,
            rr1 * u - hw1 * v,
        ])
        shade = 0.58 + 0.30 * t0
        ax.add_patch(Polygon(pts, closed=True, facecolor=(shade, shade, shade), edgecolor="none", zorder=2))


def draw_hex_lattice(ax, xmin, xmax, ymin, ymax, radius=0.145, color="#BFB6C2", lw=0.68):
    """在指定矩形域内绘制精确等比例蜂窝六角晶格。"""
    dx = 1.5 * radius
    dy = np.sqrt(3.0) * radius
    angles = np.deg2rad(np.arange(0, 360, 60))
    vx = radius * np.cos(angles)
    vy = radius * np.sin(angles)

    segs = []
    cols = int((xmax - xmin) / dx) + 4
    rows = int((ymax - ymin) / dy) + 4
    x0 = xmin - dx
    y0 = ymin - dy

    for c in range(cols):
        cx = x0 + c * dx
        y_shift = 0.5 * dy if (c % 2 == 1) else 0.0
        for r in range(rows):
            cy = y0 + r * dy + y_shift
            for k in range(3):
                p1 = (cx + vx[k], cy + vy[k])
                p2 = (cx + vx[(k + 1) % 6], cy + vy[(k + 1) % 6])
                segs.append([p1, p2])

    lc = LineCollection(segs, colors=color, linewidths=lw, alpha=0.82, zorder=1)
    ax.add_collection(lc)


def draw_green_well(ax, rx, ry, qd_hex="#46B042", res=320):
    """绘制边界清晰、中央深邃且带柔光亮环的绿色圆形/椭圆势阱。"""
    x = np.linspace(-rx * 1.08, rx * 1.08, res)
    y = np.linspace(-ry * 1.08, ry * 1.08, res)
    X, Y = np.meshgrid(x, y)
    R = np.sqrt((X / rx) ** 2 + (Y / ry) ** 2)

    h = qd_hex.lstrip("#")
    rgb = np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])
    bright = np.clip(rgb * 1.18 + 0.24, 0.0, 1.0)
    deep = np.clip(rgb * 0.68, 0.0, 1.0)

    rgba = np.zeros((res, res, 4))
    shade = np.clip(R ** 1.4, 0.0, 1.0)[..., None]
    col = deep * (1.0 - 0.62 * shade) + bright * (0.62 * shade)
    rgba[..., :3] = col

    # 清晰饱满的圆形/椭圆轮廓 + 极短平滑边缘过渡
    alpha = np.where(R <= 0.94, 0.78 - 0.14 * (R ** 2), 0.0)
    edge = (R > 0.94) & (R <= 1.04)
    alpha[edge] = (0.78 - 0.14 * (0.94 ** 2)) * (np.clip((1.04 - R[edge]) / 0.10, 0.0, 1.0) ** 1.5)
    rgba[..., 3] = alpha

    ax.imshow(
        rgba,
        extent=[-rx * 1.08, rx * 1.08, -ry * 1.08, ry * 1.08],
        origin="lower",
        interpolation="bilinear",
        zorder=2,
    )


def compute_ldos_fields(N=300):
    """用精确贝塞尔本征函数与干涉叠加合成 8 幅饱满高保真 LDOS 场分布图（充盈方框约 82%）。"""
    lim = 1.18
    x = np.linspace(-lim, lim, N)
    y = np.linspace(-lim, lim, N)
    X, Y = np.meshgrid(x, y)
    R = np.hypot(X, Y)
    TH = np.arctan2(Y, X)

    # ---------- 面板 e: 圆形势阱本征模态（宽厚饱满红环 + 柔白过渡环 + 深电光蓝底） ----------
    # 1) psi_(0,2) 数值解：弱浅蓝白内凹核 + 鲜明厚实外红环
    ring_e1_n = 1.02 * np.exp(-(((R - 0.68) / 0.225) ** 2))
    core_e1_n = 0.44 * np.exp(-((R / 0.23) ** 2.0))
    f_e1_num = (ring_e1_n + core_e1_n) * np.exp(-((R / 1.04) ** 6.5))
    f_e1_num = np.clip(f_e1_num - 0.09 * np.exp(-((R / 0.11) ** 2)), 0.0, 1.0)
    f_e1_num = np.clip(f_e1_num / 0.94, 0.0, 1.0)

    # 2) psi_(0,2) 解析解：高亮红核 + 洁白过渡环 + 柔和珊瑚红宽外环
    j0 = jv(0, 5.52 * R / 1.00)
    ring_e1_a = 0.72 * np.exp(-(((R - 0.69) / 0.22) ** 2))
    core_e1_a = 0.98 * np.exp(-((R / 0.26) ** 2.3))
    f_e1_ana = (ring_e1_a + core_e1_a + 0.16 * (j0 ** 2)) * np.exp(-((R / 1.06) ** 6.0))
    f_e1_ana = np.clip((f_e1_ana - 0.03) / 0.95, 0.0, 1.0)

    # 3) psi_(2,1) 数值解：极鲜艳宽厚外红环 + 浅紫蓝内环晕
    ring_e2_n = 1.04 * np.exp(-(((R - 0.69) / 0.235) ** 2))
    inner_e2_n = 0.34 * np.exp(-((R / 0.34) ** 2.0))
    f_e2_num = (ring_e2_n + inner_e2_n) * np.exp(-((R / 1.06) ** 6.5))
    f_e2_num = np.clip(f_e2_num - 0.07 * np.exp(-(((R - 0.19) / 0.10) ** 2)), 0.0, 1.0)
    f_e2_num = np.clip(f_e2_num / 0.98, 0.0, 1.0)

    # 4) psi_(2,1) 解析解：饱满红环 + 柔和浅蓝白内芯
    j2 = jv(2, 5.13 * R / 1.00)
    ring_e2_a = 0.90 * np.exp(-(((R - 0.69) / 0.225) ** 2))
    f_e2_ana = (ring_e2_a + 0.32 * (j2 ** 2) * np.exp(-((R / 1.02) ** 4)) + 0.26 * np.exp(-((R / 0.28) ** 2.2))) * np.exp(-((R / 1.05) ** 6.2))
    f_e2_ana = np.clip(f_e2_ana / 0.93, 0.0, 1.0)

    # ---------- 面板 f: 椭圆势阱杂化模态（竖向沙漏 & 横向双环，尺寸丰满匹配原图） ----------
    Re = np.hypot(X / 0.68, Y / 0.98)

    # 1) f1_num: 竖向花生/沙漏（柔和连通外晕 + 中央红腰带 + 上下淡蓝小眼 + 两端红色极帽）
    waist_n = 0.94 * np.exp(-((X / 0.35) ** 2 + (Y / 0.16) ** 2))
    caps_n = 0.80 * (np.exp(-((X / 0.27) ** 2 + ((Y - 0.63) / 0.16) ** 2)) +
                     np.exp(-((X / 0.27) ** 2 + ((Y + 0.63) / 0.16) ** 2)))
    halo_n = 0.58 * np.exp(-((X / 0.43) ** 2 + (Y / 0.80) ** 2))
    nodes_n = 0.44 * (np.exp(-((X / 0.23) ** 2 + ((Y - 0.34) / 0.105) ** 2)) +
                      np.exp(-((X / 0.23) ** 2 + ((Y + 0.34) / 0.105) ** 2)))
    f_f1_num = np.clip((waist_n + caps_n + halo_n - nodes_n) * np.exp(-(Re / 1.24) ** 4.2), 0.0, 1.0)

    # 2) f1_ana: 解析杂化（饱满亮红中心块 + 深蓝夹腰凹坑 + 上下鲜红月牙帽 + 清晰圆角白色包络）
    psi02 = jv(0, 5.2 * Re) * np.exp(-(Re ** 3.2))
    psi21 = jv(2, 5.4 * Re) * np.cos(2.0 * TH) * np.exp(-(Re ** 3.2))
    mix1 = 0.60 * psi02 - 0.50 * psi21
    f_f1_ana_raw = (
        1.14 * np.exp(-((X / 0.40) ** 2 + (Y / 0.22) ** 2))
        + 0.94 * (np.exp(-((X / 0.32) ** 2 + ((Y - 0.68) / 0.16) ** 2))
                  + np.exp(-((X / 0.32) ** 2 + ((Y + 0.68) / 0.16) ** 2)))
        + 0.54 * np.exp(-(np.abs(X / 0.49) ** 4.0 + np.abs(Y / 0.86) ** 4.0))
        - 0.72 * (np.exp(-((X / 0.27) ** 2 + ((Y - 0.40) / 0.10) ** 2))
                  + np.exp(-((X / 0.27) ** 2 + ((Y + 0.40) / 0.10) ** 2)))
        + 0.18 * (mix1 ** 2)
    )
    f_f1_ana = np.clip(f_f1_ana_raw * np.exp(-(Re / 1.18) ** 5.0), 0.0, 1.0)

    # 3) f2_num: 丰满横向椭圆红环 + 左右并列两个圆润浅蓝节点
    Rh = np.hypot(X / 0.64, Y / 0.50)
    outer_h = 0.98 * np.exp(-(((Rh - 0.92) / 0.34) ** 2))
    center_bridge = 0.58 * np.exp(-((X / 0.56) ** 2 + (Y / 0.42) ** 2))
    dip_lr = 0.62 * (np.exp(-(((X - 0.24) / 0.145) ** 2 + (Y / 0.145) ** 2)) +
                     np.exp(-(((X + 0.24) / 0.145) ** 2 + (Y / 0.145) ** 2)))
    f_f2_num = np.clip((outer_h + center_bridge - dip_lr) * np.exp(-(Rh / 1.48) ** 4.2), 0.0, 1.0)

    # 4) f2_ana: 横向双瓣 —— 左右丰满鲜红月牙侧瓣 + 柔和内环 + 清晰中央淡蓝竖缝（使用 abs 杜绝 NaN）
    lobes_lr = 1.12 * (np.exp(-(((X - 0.58) / 0.22) ** 2 + (Y / 0.45) ** 2)) +
                       np.exp(-(((X + 0.58) / 0.22) ** 2 + (Y / 0.45) ** 2)))
    inner_lr = 0.70 * (np.exp(-(((X - 0.23) / 0.14) ** 2 + (Y / 0.36) ** 2)) +
                       np.exp(-(((X + 0.23) / 0.14) ** 2 + (Y / 0.36) ** 2)))
    bridge_tb = 0.54 * (np.exp(-((X / 0.54) ** 2 + ((Y - 0.46) / 0.17) ** 2)) +
                        np.exp(-((X / 0.54) ** 2 + ((Y + 0.46) / 0.17) ** 2)))
    slit_mid = 0.62 * np.exp(-((X / 0.095) ** 2 + (Y / 0.40) ** 2))
    slit_lr = 0.46 * (np.exp(-(((X - 0.39) / 0.085) ** 2 + (Y / 0.38) ** 2)) +
                      np.exp(-(((X + 0.39) / 0.085) ** 2 + (Y / 0.38) ** 2)))
    env_h = np.exp(-(np.abs(X / 0.88) ** 4.2 + np.abs(Y / 0.72) ** 4.2))
    f_f2_ana = np.clip((lobes_lr + inner_lr + bridge_tb - slit_mid - slit_lr) * env_h, 0.0, 1.0)

    return {
        "e1_num": f_e1_num,
        "e1_ana": f_e1_ana,
        "e2_num": f_e2_num,
        "e2_ana": f_e2_ana,
        "f1_num": f_f1_num,
        "f1_ana": f_f1_ana,
        "f2_num": f_f2_num,
        "f2_ana": f_f2_ana,
    }


def draw_ldos_panel_pair(fig, x0, y0, w_each, h_each, gap, img_left, img_right, cmap, formula_text, show_col_titles=False):
    """绘制一对并排 LDOS 场图 + 上方居中水平色条 + 下方共有公式标签。"""
    ax_l = fig.add_axes([x0, y0, w_each, h_each])
    ax_l.imshow(img_left, origin="lower", cmap=cmap, vmin=0.0, vmax=1.0, interpolation="bilinear", extent=[-1, 1, -1, 1])
    ax_l.set_xticks([])
    ax_l.set_yticks([])
    for sp in ax_l.spines.values():
        sp.set_linewidth(0.95)
        sp.set_color("#111111")
    ax_l.plot([0.54, 0.89], [-0.87, -0.87], color="#FFFFFF", linewidth=2.6, solid_capstyle="butt")

    ax_r = fig.add_axes([x0 + w_each + gap, y0, w_each, h_each])
    ax_r.imshow(img_right, origin="lower", cmap=cmap, vmin=0.0, vmax=1.0, interpolation="bilinear", extent=[-1, 1, -1, 1])
    ax_r.set_xticks([])
    ax_r.set_yticks([])
    for sp in ax_r.spines.values():
        sp.set_linewidth(0.95)
        sp.set_color("#111111")
    ax_r.plot([0.54, 0.89], [-0.87, -0.87], color="#FFFFFF", linewidth=2.6, solid_capstyle="butt")

    if show_col_titles:
        fig.text(x0 + w_each * 0.5, y0 + h_each + 0.056, "数值求解", ha="center", va="bottom", fontsize=12.5, color="#111111")
        fig.text(x0 + w_each + gap + w_each * 0.5, y0 + h_each + 0.056, "解析求解", ha="center", va="bottom", fontsize=12.5, color="#111111")

    cb_w = 0.088
    cb_h = 0.014
    cb_x = x0 + w_each + gap * 0.5 - cb_w * 0.5
    cb_y = y0 + h_each + 0.008
    ax_cb = fig.add_axes([cb_x, cb_y, cb_w, cb_h])
    grad = np.linspace(0, 1, 256).reshape(1, -1)
    ax_cb.imshow(grad, aspect="auto", cmap=cmap, vmin=0.0, vmax=1.0)
    ax_cb.set_xticks([])
    ax_cb.set_yticks([])
    for sp in ax_cb.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#111111")
    fig.text(cb_x + cb_w * 0.5, cb_y + cb_h + 0.006, "LDOS", ha="center", va="bottom", fontsize=11.5, color="#111111")
    fig.text(cb_x - 0.007, cb_y + cb_h * 0.45, "低", ha="right", va="center", fontsize=11.0, color="#111111")
    fig.text(cb_x + cb_w + 0.007, cb_y + cb_h * 0.45, "高", ha="left", va="center", fontsize=11.0, color="#111111")

    fig.text(x0 + w_each + gap * 0.5, y0 - 0.016, formula_text, ha="center", va="top", fontsize=13.5, color="#111111")


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    colors = resolve_colors()

    # 精确匹配原图纵横比 1639/1112 = 1.474
    fig = plt.figure(figsize=(11.8, 8.0), facecolor="#FFFFFF")

    # ================= PANEL A: 初始本征模态 =================
    ax_a = fig.add_axes([0.032, 0.562, 0.295, 0.405])
    ax_a.set_xlim(-1.24, 1.24)
    ax_a.set_ylim(-1.32, 1.16)
    ax_a.set_aspect("equal")
    ax_a.axis("off")

    t = np.linspace(0, 2 * np.pi, 480)
    circle_r = 1.02
    ax_a.plot(circle_r * np.cos(t), circle_r * np.sin(t), linestyle=(0, (3.2, 2.0)), color=colors["dash"], linewidth=2.0, zorder=1)

    # p_x 水平泪滴双瓣（修长优雅）
    for ang0 in (0.0, np.pi):
        pts = make_orbital_lobe(t, ang0, stretch=0.92, sharpness=3.6)
        ax_a.add_patch(Polygon(pts, closed=True, facecolor=colors["px"], edgecolor="#111111", linewidth=1.05, alpha=0.88, zorder=2))

    # p_y 垂直泪滴双瓣（修长优雅）
    for ang0 in (np.pi / 2, 3 * np.pi / 2):
        pts = make_orbital_lobe(t, ang0, stretch=0.92, sharpness=3.6)
        ax_a.add_patch(Polygon(pts, closed=True, facecolor=colors["py"], edgecolor="#111111", linewidth=1.05, alpha=0.88, zorder=3))

    # s 中心圆轨道（半透明叠加）
    ax_a.add_patch(Circle((0, 0), 0.30, facecolor=colors["s"], edgecolor="#111111", linewidth=1.05, alpha=0.56, zorder=4))
    for ang0 in (0.0, np.pi, np.pi / 2, 3 * np.pi / 2):
        pts = make_orbital_lobe(t, ang0, stretch=0.92, sharpness=3.6)
        ax_a.add_patch(Polygon(pts, closed=True, facecolor="none", edgecolor="#111111", linewidth=0.95, zorder=5))

    ax_a.text(0.0, 0.59, r"$p_y$", ha="center", va="center", fontsize=14, color="#111111", zorder=6)
    ax_a.text(0.60, 0.0, r"$p_x$", ha="center", va="center", fontsize=14, color="#111111", zorder=6)
    ax_a.text(0.35, 0.34, r"$s$", ha="center", va="center", fontsize=14, color="#111111", zorder=6)
    ax_a.text(0.0, -1.24, "初始本征模态", ha="center", va="center", fontsize=13.5, color="#111111")

    # ================= PANEL B: sp^2 杂化模态 =================
    ax_b = fig.add_axes([0.008, 0.025, 0.343, 0.455])
    ax_b.set_xlim(-1.42, 1.42)
    ax_b.set_ylim(-1.38, 1.38)
    ax_b.set_aspect("equal")
    ax_b.axis("off")

    for adeg in (90, 210, 330):
        draw_probe_tip(ax_b, adeg, r_inner=1.05, r_outer=1.36, half_w=0.105)

    r_tri = 0.89 * (1.0 + 0.145 * np.cos(3.0 * (t - np.pi / 2)))
    ax_b.plot(r_tri * np.cos(t), r_tri * np.sin(t), linestyle=(0, (3.2, 2.0)), color=colors["dash"], linewidth=2.0, zorder=2)

    for adeg in (90, 210, 330):
        pts = make_sp2_lobe(np.deg2rad(adeg), main_scale=0.86, back_scale=0.26)
        ax_b.add_patch(Polygon(pts, closed=True, facecolor=colors["hyb"], edgecolor="#111111", linewidth=1.0, alpha=0.76, zorder=3))
    for adeg in (90, 210, 330):
        pts = make_sp2_lobe(np.deg2rad(adeg), main_scale=0.86, back_scale=0.26)
        ax_b.add_patch(Polygon(pts, closed=True, facecolor="none", edgecolor="#111111", linewidth=0.95, zorder=4))

    ax_b.text(0.0, -1.24, r"$sp^2$ 杂化模态", ha="center", va="center", fontsize=13.5, color="#111111")

    # ================= PANEL C: 圆形势阱（严格等比例正圆与正六角晶格） =================
    ax_c = fig.add_axes([0.365, 0.715, 0.287, 0.215])
    # 严格匹配物理纵横比：w*11.8 / (h*8.0) = (0.287*11.8)/(0.215*8.0) = 1.969
    ax_c.set_xlim(-1.45, 1.45)
    ax_c.set_ylim(-0.736, 0.736)
    ax_c.set_aspect("equal")
    ax_c.set_facecolor(colors["lat_bg"])
    ax_c.set_xticks([])
    ax_c.set_yticks([])
    for sp in ax_c.spines.values():
        sp.set_visible(False)

    draw_hex_lattice(ax_c, -1.55, 1.55, -0.90, 0.90, radius=0.145, color=colors["hex"], lw=0.82)
    draw_green_well(ax_c, rx=0.58, ry=0.58, qd_hex=colors["qd"])

    ax_c.annotate("", xy=(0.0, 0.58), xytext=(0.0, 0.0),
                  arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.25, mutation_scale=11), zorder=5)
    ax_c.annotate("", xy=(0.58, 0.0), xytext=(0.0, 0.0),
                  arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.25, mutation_scale=11), zorder=5)
    ax_c.text(0.15, 0.27, r"$r_0$", ha="center", va="center", fontsize=13.5, color="#111111", zorder=6)
    ax_c.text(0.0, -0.32, "势阱", ha="center", va="center", fontsize=12.5, color="#111111", zorder=6)
    ax_c.text(-1.38, -0.58, "二维晶格", ha="left", va="center", fontsize=12.0, color="#111111", zorder=6)
    fig.text(0.365 + 0.287 * 0.5, 0.944, "圆形势阱", ha="center", va="bottom", fontsize=13.5, color="#111111")

    # ================= PANEL D: 椭圆势阱（严格等比例正六角晶格） =================
    ax_d = fig.add_axes([0.688, 0.715, 0.287, 0.215])
    ax_d.set_xlim(-1.45, 1.45)
    ax_d.set_ylim(-0.736, 0.736)
    ax_d.set_aspect("equal")
    ax_d.set_facecolor(colors["lat_bg"])
    ax_d.set_xticks([])
    ax_d.set_yticks([])
    for sp in ax_d.spines.values():
        sp.set_visible(False)

    draw_hex_lattice(ax_d, -1.55, 1.55, -0.90, 0.90, radius=0.145, color=colors["hex"], lw=0.82)
    draw_green_well(ax_d, rx=0.40, ry=0.67, qd_hex=colors["qd"])

    ax_d.annotate("", xy=(0.0, 0.67), xytext=(0.0, 0.0),
                  arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.25, mutation_scale=11), zorder=5)
    ax_d.annotate("", xy=(0.40, 0.0), xytext=(0.0, 0.0),
                  arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.25, mutation_scale=11), zorder=5)
    ax_d.text(0.15, 0.33, r"$r_2$", ha="center", va="center", fontsize=13.5, color="#111111", zorder=6)
    ax_d.text(0.18, -0.14, r"$r_1$", ha="center", va="center", fontsize=13.5, color="#111111", zorder=6)
    ax_d.text(0.0, -0.40, "势阱", ha="center", va="center", fontsize=12.5, color="#111111", zorder=6)
    ax_d.text(-1.38, -0.58, "二维晶格", ha="left", va="center", fontsize=12.0, color="#111111", zorder=6)
    fig.text(0.688 + 0.287 * 0.5, 0.944, "椭圆势阱", ha="center", va="bottom", fontsize=13.5, color="#111111")

    # ================= PANELS E & F: 8 幅 LDOS 场分布 =================
    fields = compute_ldos_fields(N=300)
    w_sq = 0.140
    h_sq = 0.140 * (11.8 / 8.0)
    gap_sq = 0.008

    draw_ldos_panel_pair(
        fig, 0.365, 0.396, w_sq, h_sq, gap_sq,
        fields["e1_num"], fields["e1_ana"], colors["cmap"],
        r"$\psi_{(0,2)}$", show_col_titles=True,
    )
    draw_ldos_panel_pair(
        fig, 0.365, 0.045, w_sq, h_sq, gap_sq,
        fields["e2_num"], fields["e2_ana"], colors["cmap"],
        r"$\psi_{(2,1)}$", show_col_titles=False,
    )

    draw_ldos_panel_pair(
        fig, 0.688, 0.396, w_sq, h_sq, gap_sq,
        fields["f1_num"], fields["f1_ana"], colors["cmap"],
        r"$\psi_{(0,2)} + \alpha\psi_{(2,1)}$", show_col_titles=True,
    )
    draw_ldos_panel_pair(
        fig, 0.688, 0.045, w_sq, h_sq, gap_sq,
        fields["f2_num"], fields["f2_ana"], colors["cmap"],
        r"$-\alpha\psi_{(0,2)} + \psi_{(2,1)}$", show_col_titles=False,
    )

    # ================= 子图标号 a-f（粗体 Nature 规范） =================
    fig.text(0.012, 0.960, "a", fontsize=17.5, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.012, 0.478, "b", fontsize=17.5, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.365, 0.960, "c", fontsize=17.5, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.688, 0.960, "d", fontsize=17.5, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.365, 0.686, "e", fontsize=17.5, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.688, 0.686, "f", fontsize=17.5, fontweight="bold", va="top", ha="left", color="#000000")

    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.10, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
