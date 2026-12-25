"""1:1 复刻模板 d00013 — 三维能量地形轨迹与二维投影热点分布图 (Nature 风格).

参考版式: 宽幅横向四段流布局 (左: 骤变激发箭头, 中左: 3D 双能带锥形曲面与简并点,
中: 周期振荡箭头, 右: 2D 能隙热点伪彩分布图 + 简并点标注 + 细色条 + 比例标尺)。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import FancyArrowPatch
from mpl_toolkits.mplot3d import proj3d
import numpy as np

# ── NewMathAgent 调色板钩子 ──────────────────────────────────────────────
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:  # pragma: no cover
    def get_palette(name: str = "auto"):
        return ("#E23101", "#990100", "#FD821E", "#430203", "#595D67", "#95989E")

# ── 中文字体与数学排版 ────────────────────────────────────────────────────
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["font.size"] = 10.0

# 原图精确采样主色 (d00013)
_ORIG_PALETTE = [
    "#E23101",  # 烈焰红
    "#990100",  # 深赤红
    "#FD821E",  # 金橙
    "#430203",  # 暗褐
    "#595D67",  # 3D 上曲面石板灰蓝
    "#95989E",  # 3D 下曲面冷银灰
]


def _resolve_theme():
    """默认 100% 忠实原图烈焰红-暗褐-金橙配色; 支持 NMA_FIG_PALETTE / NMA_FIG_CMAP 实时换色."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP"))

    if has_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.append(_ORIG_PALETTE[len(pal)])
        sphere_mid = pal[1] if len(pal) > 1 else pal[0]
        rgb_s = np.array(mcolors.to_rgb(sphere_mid))
        sphere_hi = mcolors.to_hex(np.clip(rgb_s * 0.35 + 0.65, 0, 1))
        sphere_lo = mcolors.to_hex(np.clip(rgb_s * 0.68, 0, 1))
        upper_base = pal[3] if len(pal) > 3 else "#4A5260"
        lower_base = "#9BA0A7"
        arrow_col = pal[3] if len(pal) > 3 else "#363D49"
    else:
        sphere_mid = "#70A2CC"
        sphere_hi = "#DCEEFB"
        sphere_lo = "#467098"
        upper_base = "#4B5260"
        lower_base = "#9EA3AA"
        arrow_col = "#363C47"

    if has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
    else:
        # 严格对齐原图右面板: 纯黑 -> 暗褐 -> 暗赤红 -> 烈焰红 -> 金橙 -> 暖琥珀黄 (克制不过曝)
        cmap = mcolors.LinearSegmentedColormap.from_list(
            "flame_gap_hot",
            [
                (0.00, "#020000"),
                (0.22, "#240101"),
                (0.42, "#5E0201"),
                (0.60, "#A40700"),
                (0.76, "#DF2F01"),
                (0.90, "#F87D18"),
                (1.00, "#FECD4A"),
            ],
        )

    colors = {
        "sphere_mid": sphere_mid,
        "sphere_hi": sphere_hi,
        "sphere_lo": sphere_lo,
        "upper": upper_base,
        "lower": lower_base,
        "arrow": arrow_col,
    }
    return colors, cmap


def _torus_dist(u, v, u0, v0):
    """u 方向周期 2π 环面距离 + v 方向常规距离."""
    du = np.angle(np.exp(1j * (u - u0)))
    dv = v - v0
    return np.sqrt(du * du + dv * dv)


def _compute_energy_field(n: int = 260):
    """构造带双非对称锥形简并点 (D1, D2) 的三维双能带与二维能隙热点分布场."""
    u = np.linspace(-np.pi, np.pi, n)
    v = np.linspace(-np.pi, np.pi, n)
    U, V = np.meshgrid(u, v)

    # 2D 热点图中的简并点 (q_y, k_x)
    d1_u, d1_v = -np.pi, 0.56 * np.pi
    d2_u, d2_v = 0.24 * np.pi, -0.78 * np.pi

    r1 = _torus_dist(U, V, d1_u, d1_v)
    r2 = _torus_dist(U, V, d2_u, d2_v)

    cone = np.minimum(r1 / 2.20, r2 / 1.98)

    # 加深顶中与左右下角暗谷，更精确贴合原图黑色轮廓走势
    b_top = 1.12 * np.exp(-0.5 * ((U + 0.02 * np.pi) / (0.48 * np.pi)) ** 2
                          - 0.5 * ((V - 0.64 * np.pi) / (0.42 * np.pi)) ** 2)
    b_bl = 0.88 * np.exp(-0.5 * ((U + 0.72 * np.pi) / (0.40 * np.pi)) ** 2
                         - 0.5 * ((V + 0.68 * np.pi) / (0.44 * np.pi)) ** 2)
    b_br = 0.82 * np.exp(-0.5 * ((U - 0.90 * np.pi) / (0.36 * np.pi)) ** 2
                         - 0.5 * ((V + 0.56 * np.pi) / (0.46 * np.pi)) ** 2)

    def _gauss_seg(u0, v0, u1, v1, width):
        du_s, dv_s = u1 - u0, v1 - v0
        L2 = du_s * du_s + dv_s * dv_s + 1e-12
        t = np.clip(((U - u0) * du_s + (V - v0) * dv_s) / L2, 0.0, 1.0)
        d2 = (U - (u0 + t * du_s)) ** 2 + (V - (v0 + t * dv_s)) ** 2
        return np.exp(-0.5 * d2 / (width * width))

    ridge_l = _gauss_seg(-np.pi, 0.56 * np.pi, 0.14 * np.pi, -0.32 * np.pi, 0.25 * np.pi)
    ridge_r = _gauss_seg(np.pi, 0.56 * np.pi, 0.14 * np.pi, -0.32 * np.pi, 0.25 * np.pi)
    ridge_m = _gauss_seg(0.14 * np.pi, -0.32 * np.pi, d2_u, d2_v, 0.23 * np.pi)
    v_bridge = np.maximum.reduce([ridge_l, ridge_r, ridge_m])

    protect = np.clip(np.minimum(r1, r2) / 0.50, 0.0, 1.0)
    protect = protect * protect * (3.0 - 2.0 * protect)

    gap_2d = (0.36 * cone + 0.90 * (b_top + b_bl + b_br)) * (0.26 + 0.74 * protect)
    gap_2d = gap_2d * (1.0 - 0.50 * v_bridge * protect)
    gap_2d = np.maximum(0.0, gap_2d)

    # 柔和但高对比度的烈焰红-暗褐映射 (亮点暖金橙而不刺眼过曝)
    g_norm = np.clip(gap_2d / 0.92, 0.0, 1.0)
    heat = np.power(np.clip(1.0 - g_norm, 0.0, 1.0), 1.65)
    core = 0.14 * np.exp(-0.5 * (r1 / (0.17 * np.pi)) ** 2) + 0.18 * np.exp(-0.5 * (r2 / (0.18 * np.pi)) ** 2)
    heat = np.clip(heat + core * (1.0 - 0.35 * g_norm), 0.0, 0.99)

    # 3D 双能带曲面: 打造更具张力的双尖峰起伏造型 (对齐原图后峰高耸、前谷舒展、右翼上扬)
    n3 = 112
    u3 = np.linspace(-np.pi, np.pi, n3)
    v3 = np.linspace(-np.pi, np.pi, n3)
    U3, V3 = np.meshgrid(u3, v3)

    # 三个接触简并点 (L: 左前缘, D1: 前中底部, D2: 右后半透明区域)
    p_l = (-0.82 * np.pi, 0.35 * np.pi)
    p_c = (0.15 * np.pi, -0.68 * np.pi)
    p_r = (0.76 * np.pi, 0.16 * np.pi)

    dl = np.hypot(U3 - p_l[0], V3 - p_l[1])
    dc = np.hypot(U3 - p_c[0], V3 - p_c[1])
    dr = np.hypot(U3 - p_r[0], V3 - p_r[1])

    raw_gap = np.minimum.reduce([dl, dc, dr])

    # 在后中 (-0.05π, +0.92π) 和右上角 (+0.95π, +0.92π) 以及左中后 (-0.95π, -0.65π) 添加大幅度峰谷雕刻
    zero_env = np.clip(raw_gap / 0.85, 0.0, 1.0)
    zero_env = zero_env * zero_env * (3.0 - 2.0 * zero_env)

    peak_back = 0.72 * np.exp(-0.5 * ((U3 + 0.08 * np.pi) / (0.46 * np.pi)) ** 2
                              - 0.5 * ((V3 - 0.92 * np.pi) / (0.44 * np.pi)) ** 2)
    peak_right = 0.62 * np.exp(-0.5 * ((U3 - 0.96 * np.pi) / (0.44 * np.pi)) ** 2
                               - 0.5 * ((V3 - 0.86 * np.pi) / (0.50 * np.pi)) ** 2)
    peak_left = 0.38 * np.exp(-0.5 * ((U3 + 0.95 * np.pi) / (0.42 * np.pi)) ** 2
                              - 0.5 * ((V3 + 0.72 * np.pi) / (0.48 * np.pi)) ** 2)

    half_gap = 0.24 * raw_gap + (peak_back + peak_right + peak_left) * zero_env
    # 整体微斜增强纵深感，使右侧 D2 高于前侧 D1
    tilt = 0.14 * (V3 / np.pi) + 0.08 * (U3 / np.pi)

    E_up = tilt + half_gap
    E_dn = tilt - half_gap

    pts_3d = {
        "L": (p_l[0], p_l[1], 0.14 * (p_l[1] / np.pi) + 0.08 * (p_l[0] / np.pi)),
        "D1": (p_c[0], p_c[1], 0.14 * (p_c[1] / np.pi) + 0.08 * (p_c[0] / np.pi)),
        "D2": (p_r[0], p_r[1], 0.14 * (p_r[1] / np.pi) + 0.08 * (p_r[0] / np.pi)),
    }

    return U, V, heat, (d1_u, d1_v), (d2_u, d2_v), U3, V3, E_up, E_dn, pts_3d


def _make_glossy_sphere_rgba(mid_hex: str, hi_hex: str, lo_hex: str, size: int = 112) -> np.ndarray:
    """生成带柔和左上镜面高光的 3D 透明蓝球贴图."""
    yy, xx = np.mgrid[-1.0:1.0:complex(size), -1.0:1.0:complex(size)]
    rr = np.hypot(xx, yy)
    alpha = np.clip((1.0 - rr) / 0.045, 0.0, 1.0)
    nz = np.sqrt(np.maximum(0.0, 1.0 - np.minimum(rr, 1.0) ** 2))

    c_mid = np.array(mcolors.to_rgb(mid_hex))
    c_hi = np.array(mcolors.to_rgb(hi_hex))
    c_lo = np.array(mcolors.to_rgb(lo_hex))

    lx, ly, lz = -0.42, -0.45, 0.79
    nd = np.clip(xx * lx + yy * ly + nz * lz, 0.0, 1.0)
    hx, hy, hz = -0.25, -0.28, 0.927
    hl = np.hypot(hx, np.hypot(hy, hz))
    sp = np.power(np.clip((xx * hx + yy * hy + nz * hz) / hl, 0.0, 1.0), 15.0)

    rgb = c_lo[None, None, :] * (1.0 - nd[:, :, None]) + c_mid[None, None, :] * nd[:, :, None]
    rgb = rgb + (c_hi - rgb) * (0.70 * sp[:, :, None] + 0.14 * np.power(nd, 2.0)[:, :, None])
    rgb = np.clip(rgb, 0.0, 1.0)

    rgba = np.zeros((size, size, 4), dtype=np.float32)
    rgba[:, :, :3] = rgb
    rgba[:, :, 3] = alpha
    return rgba


def _project_3d_to_fig(ax3, fig, pt):
    """将 3D 数据坐标精准投影到整幅图归一化坐标 (0..1, 0..1)."""
    x2, y2, _ = proj3d.proj_transform(pt[0], pt[1], pt[2], ax3.get_proj())
    disp = ax3.transData.transform((x2, y2))
    fx, fy = fig.transFigure.inverted().transform(disp)
    return float(fx), float(fy)


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00013.png")
    colors, cmap = _resolve_theme()

    # 严格贴合原图宽幅纵横比: 1038 x 484 (ar = 2.145)
    fig = plt.figure(figsize=(10.38, 4.84), dpi=240, facecolor="#FFFFFF")

    U, V, heat, (d1_u, d1_v), (d2_u, d2_v), U3, V3, E_up, E_dn, pts_3d = _compute_energy_field(260)

    # ── 1) 中左: 3D 双能带能量地形曲面 (极简浅灰半透明盒体) ───────────────
    ax3 = fig.add_axes([0.118, 0.06, 0.382, 0.88], projection="3d")
    ax3.set_facecolor("none")

    c_lo = np.array(mcolors.to_rgb(colors["lower"]))
    c_up = np.array(mcolors.to_rgb(colors["upper"]))

    ls = mcolors.LightSource(azdeg=225, altdeg=38)
    rgb_dn = ls.shade_rgb(np.broadcast_to(c_lo, (*E_dn.shape, 3)).copy(), E_dn, vert_exag=1.5, blend_mode="soft")
    rgb_up = ls.shade_rgb(np.broadcast_to(c_up, (*E_up.shape, 3)).copy(), E_up, vert_exag=1.8, blend_mode="soft")

    rgba_dn = np.concatenate([np.clip(rgb_dn * 1.12, 0, 1), np.full((*E_dn.shape, 1), 0.90)], axis=2)
    rgba_up = np.concatenate([np.clip(rgb_up * 1.02, 0, 1), np.full((*E_up.shape, 1), 0.76)], axis=2)

    # 下层冷银灰光滑曲面 (无杂乱网格线)
    ax3.plot_surface(
        U3, V3, E_dn,
        facecolors=rgba_dn,
        rstride=2, cstride=2,
        linewidth=0.0, edgecolor="none",
        shade=False, antialiased=True,
    )
    # 上层石板灰蓝细腻网格半透明曲面
    ax3.plot_surface(
        U3, V3, E_up,
        facecolors=rgba_up,
        rstride=2, cstride=2,
        linewidth=0.14, edgecolor="#3B424F",
        shade=False, antialiased=True,
    )

    ax3.set_xlim(-np.pi - 0.10, np.pi + 0.10)
    ax3.set_ylim(-np.pi - 0.10, np.pi + 0.10)
    ax3.set_zlim(-1.12, 1.38)
    ax3.view_init(elev=19, azim=-50)
    ax3.set_box_aspect((1.12, 1.0, 0.78))

    pane_rgba = (0.955, 0.957, 0.962, 0.86)
    for axis in (ax3.xaxis, ax3.yaxis, ax3.zaxis):
        axis.pane.fill = True
        axis.pane.set_facecolor(pane_rgba)
        axis.pane.set_edgecolor((0.92, 0.925, 0.935, 0.55))
        axis.line.set_color((0, 0, 0, 0))
        axis.set_ticks([])
    ax3.grid(False)

    ax3.text(-0.1, -np.pi - 0.75, -1.06, r"$q_y$", fontsize=16.5, color="#14181C", ha="center", va="center")
    ax3.text(np.pi + 0.75, 0.0, -1.06, r"$k_x$", fontsize=16.5, color="#14181C", ha="center", va="center")

    # ── 2) 右侧: 2D 能隙热点伪彩分布图 + 简并点立体圆球 + 细色条 + ∝δ 标尺 ──
    hm_h = 0.605
    hm_w = hm_h * (4.84 / 10.38)
    hm_x = 0.632
    hm_y = 0.200
    ax_hm = fig.add_axes([hm_x, hm_y, hm_w, hm_h])

    im = ax_hm.imshow(
        heat,
        extent=(-np.pi, np.pi, -np.pi, np.pi),
        origin="lower",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="bicubic",
        aspect="auto",
    )

    sphere_img = _make_glossy_sphere_rgba(colors["sphere_mid"], colors["sphere_hi"], colors["sphere_lo"], 112)
    r_dot = 0.34
    for cx, cy in ((d1_u, d1_v), (-d1_u, d1_v), (d2_u, d2_v)):
        ax_hm.imshow(
            sphere_img,
            extent=(cx - r_dot, cx + r_dot, cy - r_dot, cy + r_dot),
            origin="upper",
            interpolation="bilinear",
            zorder=5,
            clip_on=True,
        )

    ax_hm.set_xlim(-np.pi, np.pi)
    ax_hm.set_ylim(-np.pi, np.pi)
    ax_hm.set_xticks([])
    ax_hm.set_yticks([])
    for sp in ax_hm.spines.values():
        sp.set_linewidth(1.15)
        sp.set_color("#121519")
        sp.set_zorder(10)

    ax_hm.set_title("能隙分布", fontsize=15.0, color="#14181C", pad=10.0, fontweight="normal")
    ax_hm.text(-np.pi - 0.42, 0.0, r"$k_x$", fontsize=16.5, color="#14181C", ha="right", va="center")
    ax_hm.text(0.0, -np.pi - 0.46, r"$q_y$", fontsize=16.5, color="#14181C", ha="center", va="top")

    ax_hm.text(d1_u + 0.44, d1_v - 0.03, r"$D_1$", fontsize=15.5, color="#FFFFFF", ha="left", va="center", zorder=8)
    ax_hm.text(d2_u + 0.44, d2_v - 0.03, r"$D_2$", fontsize=15.5, color="#FFFFFF", ha="left", va="center", zorder=8)

    # 纤细垂直色条
    cax = fig.add_axes([hm_x + hm_w + 0.016, hm_y, 0.012, hm_h])
    cb = fig.colorbar(im, cax=cax)
    cb.set_ticks([0.0, 1.0])
    cb.set_ticklabels(["高", "低"])
    cb.ax.tick_params(labelsize=9.0, length=2.0, width=0.7, pad=2.2)
    cb.outline.set_linewidth(0.8)
    cb.outline.set_edgecolor("#181C20")
    cb.set_label("能隙大小", fontsize=9.8, labelpad=3.5, color="#262A30")

    # ── 3) 全局前景层: 精准投影的 3D 简并点立体蓝球 + 标签 + 流程箭头 ──────
    # 先触发 draw 以获得精确 3D 投影矩阵
    fig.canvas.draw()
    ax_ov = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_ov.set_xlim(0.0, 1.0)
    ax_ov.set_ylim(0.0, 1.0)
    ax_ov.axis("off")

    # 将 3 个 3D 简并点立体蓝球精确叠放在 3D 接触顶点 (零深度遮挡错误)
    ar_fig = 10.38 / 4.84
    r_ov_y = 0.022
    r_ov_x = r_ov_y / ar_fig
    sphere_configs = [
        ("L", 1.00, None, None),
        ("D1", 1.00, r"$D_1$", (0.022, 0.002, "#353C46", 1.00)),
        ("D2", 0.66, r"$D_2$", (0.022, 0.006, "#636A75", 0.85)),
    ]
    for key, s_alpha, lbl, lcfg in sphere_configs:
        fx, fy = _project_3d_to_fig(ax3, fig, pts_3d[key])
        ax_ov.imshow(
            sphere_img,
            extent=(fx - r_ov_x, fx + r_ov_x, fy - r_ov_y, fy + r_ov_y),
            origin="upper",
            alpha=s_alpha,
            interpolation="bilinear",
            aspect="auto",
            zorder=15,
        )
        if lbl is not None:
            dx, dy, lc, la = lcfg
            ax_ov.text(fx + dx, fy + dy, lbl, fontsize=15.5, color=lc, alpha=la,
                       ha="left", va="center", zorder=16)

    # 最右侧双向标尺箭头 ∝ δ
    scale_x = hm_x + hm_w + 0.072
    arr_scale = FancyArrowPatch(
        (scale_x, hm_y), (scale_x, hm_y + hm_h),
        arrowstyle="<|-|>,head_length=5.5,head_width=3.2",
        linewidth=1.1,
        color="#181C20",
        mutation_scale=1.0,
    )
    ax_ov.add_patch(arr_scale)
    ax_ov.text(scale_x + 0.012, hm_y + 0.5 * hm_h, r"$\propto \delta$", fontsize=15.5,
               color="#14181C", ha="left", va="center")

    # 左上粗体面板标签 a
    ax_ov.text(0.024, 0.88, "a", fontsize=18.0, fontweight="bold", color="#0F1215", ha="left", va="center")

    # 左流程箭头: 骤变激发 (留足与左侧 3D 曲面边距，绝不触碰)
    ax_ov.text(0.062, 0.625, "骤变激发", fontsize=13.5, color="#14181C", ha="center", va="bottom")
    arr_l = FancyArrowPatch(
        (0.032, 0.555), (0.092, 0.555),
        arrowstyle="-|>,head_length=5.2,head_width=3.0",
        linewidth=1.25,
        color=colors["arrow"],
        mutation_scale=1.0,
    )
    ax_ov.add_patch(arr_l)

    # 中流程箭头: 周期振荡 (留出充足左右呼吸空间，绝不压框)
    ax_ov.text(0.548, 0.625, "周期振荡", fontsize=13.5, color="#14181C", ha="center", va="bottom")
    arr_m = FancyArrowPatch(
        (0.518, 0.555), (0.578, 0.555),
        arrowstyle="-|>,head_length=5.2,head_width=3.0",
        linewidth=1.25,
        color=colors["arrow"],
        mutation_scale=1.0,
    )
    ax_ov.add_patch(arr_m)

    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
