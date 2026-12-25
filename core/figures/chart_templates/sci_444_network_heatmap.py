import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Polygon, FancyArrowPatch, Rectangle
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if recolor:
        pal = get_palette("auto")
        c_e = pal[1] if len(pal) > 1 else "#2B78C5"
        c_i = pal[0] if len(pal) > 0 else "#E53E3E"
        c_exc = pal[2] if len(pal) > 2 else "#00A087"
        c_ray1 = pal[4] if len(pal) > 4 else "#F39B7F"
        c_ray2 = pal[5] if len(pal) > 5 else "#8491B4"
        c_ray3 = pal[2] if len(pal) > 2 else "#00A087"
        c_plane_e = matplotlib.colors.to_rgba(c_e, alpha=0.22)
        c_plane_i = matplotlib.colors.to_rgba(c_i, alpha=0.22)
        c_box_bg = matplotlib.colors.to_rgba(pal[3] if len(pal) > 3 else c_e, alpha=0.14)
    else:
        c_e = "#2B78C5"
        c_i = "#E53E3E"
        c_exc = "#B38A00"
        c_ray1 = "#E6A800"
        c_ray2 = "#A64D8D"
        c_ray3 = "#5AA85B"
        c_plane_e = "#D9E8F6"
        c_plane_i = "#F9D8E0"
        c_box_bg = "#EFEFEF"

    if cmap_env:
        pinwheel_cmap = plt.get_cmap(cmap_env)
        img_cmap = plt.get_cmap(cmap_env)
    else:
        pinwheel_cmap = plt.get_cmap("hsv")
        img_cmap = plt.get_cmap("gray")

    return {
        "recolor": recolor,
        "c_e": c_e,
        "c_i": c_i,
        "c_exc": c_exc,
        "c_ray1": c_ray1,
        "c_ray2": c_ray2,
        "c_ray3": c_ray3,
        "c_plane_e": c_plane_e,
        "c_plane_i": c_plane_i,
        "c_box_bg": c_box_bg,
        "pinwheel_cmap": pinwheel_cmap,
        "img_cmap": img_cmap,
    }


def _make_natural_texture(seed, size=128):
    rng = np.random.default_rng(seed)
    base = rng.standard_normal((size, size))
    # Multi-scale filtered noise resembling natural bark/foliage texture
    s1 = gaussian_filter(base, sigma=1.2)
    s2 = gaussian_filter(base, sigma=3.5)
    s3 = gaussian_filter(base, sigma=9.0)
    tex = 0.45 * s1 + 0.35 * s2 + 0.25 * s3
    # Add subtle high-contrast vertical/diagonal structure
    yy, xx = np.mgrid[0:size, 0:size]
    ridge = np.sin(xx * 0.14 + 1.8 * s2) * 0.25 + np.cos(yy * 0.09 + 1.2 * s3) * 0.2
    img = tex + ridge
    img = (img - np.percentile(img, 3)) / (np.percentile(img, 97) - np.percentile(img, 3) + 1e-8)
    return np.clip(img, 0.0, 1.0)


def _make_pinwheel(seed, size=128, n_waves=18, k_mag=4.2, blur_sigma=0.0):
    rng = np.random.default_rng(seed)
    y = np.linspace(0, 2 * np.pi, size, endpoint=False)
    x = np.linspace(0, 2 * np.pi, size, endpoint=False)
    xx, yy = np.meshgrid(x, y)
    z = np.zeros((size, size), dtype=np.complex128)
    angles = np.linspace(0, np.pi, n_waves, endpoint=False) + rng.uniform(-0.08, 0.08, n_waves)
    for ang in angles:
        phase = rng.uniform(0, 2 * np.pi)
        sign = rng.choice([-1.0, 1.0])
        km = k_mag * rng.uniform(0.85, 1.15)
        z += np.exp(1j * (sign * km * (xx * np.cos(ang) + yy * np.sin(ang)) + phase))
    if blur_sigma > 0:
        zr = gaussian_filter(z.real, sigma=blur_sigma, mode="wrap")
        zi = gaussian_filter(z.imag, sigma=blur_sigma, mode="wrap")
        z = zr + 1j * zi
    # Orientation angle mapped to [0, 1]
    ori = (np.angle(z) + np.pi) / (2 * np.pi)
    return ori


def _draw_shadow_rect(ax, x, y, w, h, fc="#FFFFFF", ec="#808080", lw=1.2, zorder=3):
    shadow = Rectangle((x + 0.0035, y - 0.007), w, h, facecolor="#000000", alpha=0.14, edgecolor="none", zorder=zorder - 1)
    ax.add_patch(shadow)
    rect = Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, linewidth=lw, zorder=zorder)
    ax.add_patch(rect)
    return rect


def _draw_inhibitory_conn(ax, p0, p1, color, lw=1.4, rad=0.0, t_size=0.009, zorder=5):
    if abs(rad) > 1e-6:
        arr = FancyArrowPatch(
            p0, p1,
            connectionstyle=f"arc3,rad={rad}",
            arrowstyle="-",
            color=color, linewidth=lw, zorder=zorder
        )
        ax.add_patch(arr)
        # Approximate tangent at end using quadratic bezier midpoint
        mx = 0.5 * (p0[0] + p1[0]) - rad * (p1[1] - p0[1]) * 0.5
        my = 0.5 * (p0[1] + p1[1]) + rad * (p1[0] - p0[0]) * 0.5
        dx, dy = p1[0] - mx, p1[1] - my
    else:
        ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=color, lw=lw, zorder=zorder)
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    norm = (dx * dx + dy * dy) ** 0.5 + 1e-9
    # Adjust for figure aspect ratio (2.157) so perpendicular bar looks visually orthogonal
    ar = 1501.0 / 696.0
    vx, vy = (dx * ar) / norm, dy / norm
    vn = (vx * vx + vy * vy) ** 0.5 + 1e-9
    px, py = (-vy / vn) / ar * t_size, (vx / vn) * t_size
    ax.plot([p1[0] - px, p1[0] + px], [p1[1] - py, p1[1] + py], color=color, lw=lw + 0.3, zorder=zorder)


def build_figure(out_png: Path):
    col = _resolve_colors()
    ar = 1501.0 / 696.0
    fig = plt.figure(figsize=(15.01, 6.96), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Invisible border anchors to lock exact aspect ratio under bbox_inches="tight"
    ax.plot([0.002, 0.998], [0.002, 0.998], alpha=0.0)

    # =========================================================
    # PANEL LABELS (a, b, c, d, e)
    # =========================================================
    panel_font = dict(fontsize=14, fontweight="bold", color="#111111", va="top", ha="left")
    ax.text(0.011, 0.972, "a", **panel_font)
    ax.text(0.011, 0.585, "b", **panel_font)
    ax.text(0.011, 0.355, "c", **panel_font)
    ax.text(0.318, 0.972, "d", **panel_font)
    ax.text(0.731, 0.972, "e", **panel_font)

    # =========================================================
    # LEFT GRAY LABEL BOXES (a, b, c)
    # =========================================================
    box_kw = dict(facecolor=col["c_box_bg"], edgecolor="none", zorder=1)
    ax.add_patch(Rectangle((0.009, 0.768), 0.097, 0.104, **box_kw))
    ax.text(0.0575, 0.820, "图像集合:\n512×512×160", fontsize=11.0, fontweight="bold",
            color="#111111", ha="center", va="center", linespacing=1.4)

    ax.add_patch(Rectangle((0.009, 0.436), 0.097, 0.098, **box_kw))
    ax.text(0.0575, 0.485, "批次大小:\n100", fontsize=11.0, fontweight="bold",
            color="#111111", ha="center", va="center", linespacing=1.4)

    ax.add_patch(Rectangle((0.009, 0.184), 0.097, 0.128, **box_kw))
    ax.text(0.0575, 0.248, "激励与抑制\n单元群", fontsize=11.0, fontweight="bold",
            color="#111111", ha="center", va="center", linespacing=1.4)

    # =========================================================
    # PANEL a: Image Stack & Overlap Zoom
    # =========================================================
    img_w = 0.068
    img_h = img_w * ar  # visually square (~0.147)
    stack_origins = [(0.163, 0.762), (0.171, 0.749), (0.179, 0.736)]
    for idx, (ox, oy) in enumerate(stack_origins):
        tex = _make_natural_texture(seed=40 + idx * 17, size=96)
        ax.imshow(tex, cmap=col["img_cmap"], extent=(ox, ox + img_w, oy, oy + img_h),
                  origin="lower", aspect="auto", zorder=2 + idx, interpolation="bilinear")
        ax.add_patch(Rectangle((ox, oy), img_w, img_h, fill=False, edgecolor="#222222", lw=0.8, zorder=2.5 + idx))

    # White dashed ROI on front image
    fx, fy = stack_origins[-1]
    roi_x, roi_y, roi_w, roi_h = fx + 0.015, fy + 0.036, 0.038, 0.038 * ar
    ax.add_patch(Rectangle((roi_x, roi_y), roi_w, roi_h, fill=False, edgecolor="#FFFFFF",
                           lw=1.1, linestyle="-", zorder=6))
    # Tiny colored overlapping squares inside ROI
    s_w, s_h = 0.011, 0.011 * ar
    p1 = (roi_x + 0.012, roi_y + 0.029)
    p2 = (roi_x + 0.016, roi_y + 0.033)
    p3 = (roi_x + 0.015, roi_y + 0.024)
    ax.add_patch(Rectangle(p1, s_w, s_h, facecolor="#FFFFFF", alpha=0.35, edgecolor=col["c_ray1"], lw=1.0, zorder=7))
    ax.add_patch(Rectangle(p2, s_w, s_h, facecolor="#FFFFFF", alpha=0.35, edgecolor=col["c_ray3"], lw=1.0, zorder=7.2))
    ax.add_patch(Rectangle(p3, s_w, s_h, facecolor="#FFFFFF", alpha=0.35, edgecolor=col["c_ray2"], lw=1.0, zorder=7.4))

    # Dimension arrows around stack
    arr_kw = dict(arrowstyle="<->", color="#222222", lw=0.8, mutation_scale=8)
    ax.annotate("", xy=(fx, fy + img_h + 0.022), xytext=(fx + img_w, fy + img_h + 0.022), arrowprops=arr_kw)
    ax.text(fx + img_w / 2, fy + img_h + 0.031, "512 像素", fontsize=9.0, ha="center", va="bottom", color="#111111")

    ax.annotate("", xy=(fx - 0.020, fy), xytext=(fx - 0.020, fy + img_h), arrowprops=arr_kw)
    ax.text(fx - 0.025, fy + img_h / 2, "512\n像素", fontsize=8.5, ha="right", va="center", color="#111111", linespacing=1.15)

    ax.annotate("", xy=(0.145, 0.908), xytext=(0.168, 0.875), arrowprops=arr_kw)
    ax.text(0.143, 0.892, "160 张图像", fontsize=8.3, ha="right", va="center", color="#111111")
    ax.text(0.168, 0.905, r"$\vdots$", fontsize=11, ha="center", va="center", color="#333333")

    # Overlap zoom pill on right
    pill = FancyBboxPatch((0.258, 0.766), 0.100, 0.106, boxstyle="round,pad=0.004,rounding_size=0.026",
                          facecolor="#F6F6F6", edgecolor="none", zorder=1)
    ax.add_patch(pill)
    # Dashed faint connecting arrow from ROI to pill
    ax.annotate("", xy=(0.264, 0.819), xytext=(roi_x + roi_w, roi_y + roi_h / 2),
                arrowprops=dict(arrowstyle="->", color="#999999", lw=0.8, ls=(0, (2, 2)), mutation_scale=8), zorder=5)
    # Three hatched dashed squares inside pill
    ow, oh = 0.017, 0.017 * ar
    ax.add_patch(Rectangle((0.270, 0.806), ow, oh, facecolor="#FFFFFF", edgecolor=col["c_ray1"],
                           lw=1.1, ls=(0, (2, 1.5)), hatch="////", zorder=3))
    ax.add_patch(Rectangle((0.276, 0.812), ow, oh, facecolor="#FFFFFF", alpha=0.75, edgecolor=col["c_ray3"],
                           lw=1.1, ls=(0, (2, 1.5)), zorder=3.2))
    ax.add_patch(Rectangle((0.275, 0.799), ow, oh, facecolor="#FFFFFF", alpha=0.75, edgecolor=col["c_ray2"],
                           lw=1.1, ls=(0, (2, 1.5)), zorder=3.4))
    ax.text(0.283, 0.858, r"$\vdots$", fontsize=10, ha="center", va="center", color="#222222")
    ax.text(0.283, 0.779, r"$\vdots$", fontsize=10, ha="center", va="center", color="#222222")
    ax.text(0.302, 0.818, r"$\cdots$", fontsize=10, ha="center", va="center", color="#222222")
    ax.text(0.264, 0.818, r"$\cdots$", fontsize=9, ha="center", va="center", color="#222222")
    ax.text(0.331, 0.819, "重叠", fontsize=10.5, ha="center", va="center", color="#111111")

    # =========================================================
    # DOWN ARROW a -> b
    # =========================================================
    ax.annotate("", xy=(0.207, 0.618), xytext=(0.207, 0.768),
                arrowprops=dict(arrowstyle="-|>", color="#8A8A8A", lw=2.6, mutation_scale=13), zorder=8)
    ax.text(0.220, 0.680, "从 160 张图像中\n抽取 100 个局部块", fontsize=8.8, ha="left", va="center",
            color="#111111", linespacing=1.25)

    # =========================================================
    # PANEL b: Batch of 100 patches
    # =========================================================
    pw, ph = 0.015, 0.015 * ar
    for i in range(6):
        px = 0.165 + i * 0.0038
        py = 0.576 - i * 0.012
        ax.add_patch(Rectangle((px, py), pw, ph, facecolor="#EEEEEE", edgecolor="#B8B8B8", lw=0.7, zorder=2 + i))
    ax.text(0.197, 0.509, "●", fontsize=4.2, ha="center", va="center", color="#222222")
    for i in range(6):
        px = 0.197 + i * 0.0038
        py = 0.478 - i * 0.012
        fc = "#FFFFFF" if i == 5 else "#EEEEEE"
        ec = "#808080" if i == 5 else "#B8B8B8"
        ax.add_patch(Rectangle((px, py), pw, ph, facecolor=fc, edgecolor=ec, lw=0.75, zorder=10 + i))

    # Left diagonal arrow "100 个局部块"
    ax.annotate("", xy=(0.157, 0.572), xytext=(0.203, 0.436),
                arrowprops=dict(arrowstyle="<->", color="#222222", lw=0.8, mutation_scale=7))
    ax.text(0.166, 0.492, "100 个\n局部块", fontsize=8.3, ha="right", va="center", color="#111111", linespacing=1.15)

    # Right small dimension arrows "1 个局部块"
    ax.annotate("", xy=(0.214, 0.412), xytext=(0.233, 0.412),
                arrowprops=dict(arrowstyle="<->", color="#222222", lw=0.7, mutation_scale=6))
    ax.annotate("", xy=(0.237, 0.416), xytext=(0.237, 0.450),
                arrowprops=dict(arrowstyle="<->", color="#222222", lw=0.7, mutation_scale=6))
    ax.text(0.242, 0.432, "1 个局部块", fontsize=8.2, ha="left", va="center", color="#111111")

    # =========================================================
    # DOWN ARROW b -> c
    # =========================================================
    ax.annotate("", xy=(0.207, 0.340), xytext=(0.207, 0.402),
                arrowprops=dict(arrowstyle="-|>", color="#8A8A8A", lw=2.6, mutation_scale=13), zorder=8)
    ax.text(0.197, 0.376, r"$\mathrm{FF}(\mathrm{HO}_1)$", fontsize=9.8, ha="right", va="center", color="#111111")
    ax.text(0.218, 0.376, "每个局部块\n输入 100 ms", fontsize=8.4, ha="left", va="center",
            color="#111111", linespacing=1.18)

    # =========================================================
    # PANEL c: E & I Neuron Groups
    # =========================================================
    bw, bh = 0.056, 0.114
    ex, ey = 0.146, 0.180
    ix, iy = 0.233, 0.180
    _draw_shadow_rect(ax, ex, ey, bw, bh, fc="#FFFFFF", ec="#808080", lw=1.2)
    _draw_shadow_rect(ax, ix, iy, bw, bh, fc="#FFFFFF", ec="#808080", lw=1.2)
    ax.text(ex + bw / 2, ey + bh / 2, "E", fontsize=17, ha="center", va="center", color="#111111")
    ax.text(ix + bw / 2, iy + bh / 2, "I", fontsize=17, ha="center", va="center", color="#111111")

    # Self-excitation ear-loop on E (HO2)
    e_loop = FancyArrowPatch((ex + 0.011, ey + bh + 0.002), (ex - 0.003, ey + bh - 0.022),
                             connectionstyle="arc3,rad=1.55", arrowstyle="-|>",
                             color=col["c_exc"], lw=1.45, mutation_scale=10, zorder=6)
    ax.add_patch(e_loop)
    ax.text(ex + 0.036, ey + bh + 0.010, r"$\mathrm{HO}_2$", fontsize=9.5, ha="center", va="bottom", color="#111111")

    # Self-inhibition ear-loop on I (CM3)
    i_loop = FancyArrowPatch((ix + bw - 0.010, iy + bh + 0.002), (ix + bw + 0.005, iy + bh - 0.022),
                             connectionstyle="arc3,rad=-1.55", arrowstyle="-",
                             color=col["c_exc"], lw=1.45, zorder=6)
    ax.add_patch(i_loop)
    ax.plot([ix + bw + 0.002, ix + bw + 0.009], [iy + bh - 0.029, iy + bh - 0.015],
            color=col["c_exc"], lw=1.7, zorder=6)
    ax.text(ix + 0.021, iy + bh + 0.010, r"$\mathrm{CM}_3$", fontsize=9.5, ha="center", va="bottom", color="#111111")

    # I -> E inhibition (CM1)
    _draw_inhibitory_conn(ax, (ix - 0.001, ey + 0.072), (ex + bw + 0.006, ey + 0.072),
                          color=col["c_exc"], lw=1.45, t_size=0.013, zorder=6)
    ax.text(0.2175, ey + 0.088, r"$\mathrm{CM}_1$", fontsize=9.2, ha="center", va="bottom", color="#111111")

    # E -> I excitation (CM2)
    ax.annotate("", xy=(ix - 0.001, ey + 0.038), xytext=(ex + bw + 0.001, ey + 0.038),
                arrowprops=dict(arrowstyle="-|>", color=col["c_exc"], lw=1.45, mutation_scale=10), zorder=6)
    ax.text(0.2175, ey + 0.018, r"$\mathrm{CM}_2$", fontsize=9.2, ha="center", va="top", color="#111111")

    ax.text(0.2175, 0.145, "单元群组", fontsize=11.0, ha="center", va="center", color="#111111")

    # =========================================================
    # BOTTOM-LEFT DASHED LEGEND BOX
    # =========================================================
    leg_box = Rectangle((0.009, 0.025), 0.470, 0.088, fill=True, facecolor="#FFFFFF",
                        edgecolor="#222222", lw=0.9, ls=(0, (2.2, 1.8)), zorder=2)
    ax.add_patch(leg_box)

    # Col 1: E-unit & I-unit
    ax.scatter([0.024], [0.086], marker="^", s=50, color=col["c_e"], edgecolor="none", zorder=4)
    ax.text(0.036, 0.086, "E 单元", fontsize=10.2, ha="left", va="center", color="#111111")
    ax.scatter([0.024], [0.050], marker="o", s=46, color=col["c_i"], edgecolor="none", zorder=4)
    ax.text(0.036, 0.050, "I 单元", fontsize=10.2, ha="left", va="center", color="#111111")

    # Col 2: Excitatory & Inhibitory connections
    ax.annotate("", xy=(0.128, 0.086), xytext=(0.102, 0.086),
                arrowprops=dict(arrowstyle="->", color=col["c_exc"], lw=1.45, mutation_scale=10), zorder=4)
    ax.text(0.135, 0.086, "激励连接", fontsize=10.2, ha="left", va="center", color="#111111")
    _draw_inhibitory_conn(ax, (0.103, 0.050), (0.126, 0.050), color=col["c_exc"], lw=1.45, t_size=0.011, zorder=4)
    ax.text(0.135, 0.050, "抑制连接", fontsize=10.2, ha="left", va="center", color="#111111")

    # Col 3: HO & CM rules
    ax.text(0.214, 0.086,
            r"HO 规则: $FF^{(\mathrm{E}\leftarrow\mathrm{im})}$ 与 $W^{(\mathrm{E}\leftarrow\mathrm{E})}$",
            fontsize=10.2, ha="left", va="center", color="#111111")
    ax.text(0.214, 0.050,
            r"CM 规则: $W^{(\mathrm{I}\leftarrow\mathrm{E})}$、$W^{(\mathrm{E}\leftarrow\mathrm{I})}$ 与 $W^{(\mathrm{I}\leftarrow\mathrm{I})}$",
            fontsize=10.2, ha="left", va="center", color="#111111")

    # =========================================================
    # PANEL d: Self-evolving spiking neural network (3D planes)
    # =========================================================
    ax.text(0.493, 0.935, "自演化脉冲网络", fontsize=12.8, ha="center", va="center", color="#111111")

    # Top tilted image patch (perspective trapezoid matching reference)
    top_poly = np.array([[0.453, 0.812], [0.533, 0.812], [0.552, 0.742], [0.434, 0.742]])
    tex_top = _make_natural_texture(seed=91, size=80)
    patch_clip = Polygon(top_poly, closed=True, facecolor="none", edgecolor="#666666", lw=0.7, zorder=4)
    ax.add_patch(patch_clip)
    im_top = ax.imshow(tex_top, cmap=col["img_cmap"], extent=(0.434, 0.552, 0.742, 0.812),
                       origin="lower", aspect="auto", zorder=3, interpolation="bilinear")
    im_top.set_clip_path(patch_clip)
    roi_poly = np.array([[0.471, 0.793], [0.515, 0.793], [0.525, 0.758], [0.461, 0.758]])
    ax.add_patch(Polygon(roi_poly, closed=True, fill=False, edgecolor="#FFFFFF", lw=1.0, zorder=5))
    ax.add_patch(Polygon([[0.483, 0.782], [0.495, 0.782], [0.496, 0.771], [0.482, 0.771]],
                         closed=True, facecolor="#FFFFFF", alpha=0.4, edgecolor=col["c_ray1"], lw=0.9, zorder=6))
    ax.add_patch(Polygon([[0.488, 0.785], [0.501, 0.785], [0.502, 0.773], [0.487, 0.773]],
                         closed=True, facecolor="#FFFFFF", alpha=0.35, edgecolor=col["c_ray2"], lw=0.9, zorder=6.2))
    ax.add_patch(Polygon([[0.493, 0.780], [0.505, 0.780], [0.506, 0.768], [0.492, 0.768]],
                         closed=True, facecolor="#FFFFFF", alpha=0.35, edgecolor=col["c_ray3"], lw=0.9, zorder=6.4))

    # Bottom I-plane (pink parallelogram)
    i_plane = np.array([[0.340, 0.195], [0.558, 0.195], [0.608, 0.342], [0.390, 0.342]])
    ax.add_patch(Polygon(i_plane, closed=True, facecolor=col["c_plane_i"], edgecolor="none", alpha=0.68, zorder=1))

    # Top E-plane (blue parallelogram)
    e_plane = np.array([[0.340, 0.305], [0.558, 0.305], [0.608, 0.452], [0.390, 0.452]])
    ax.add_patch(Polygon(e_plane, closed=True, facecolor=col["c_plane_e"], edgecolor="none", alpha=0.68, zorder=3))

    # Node coordinates on E-plane (3 rows x 6 cols perspective lattice)
    def _plane_pt(u, v, y0):
        # u in [0,1] left->right, v in [0,1] back->front
        x_back = 0.390 + u * 0.218
        x_front = 0.340 + u * 0.218
        x = (1 - v) * x_back + v * x_front
        y = y0 + (1 - v) * 0.147
        return x, y

    e_nodes = {}
    for r, v in enumerate([0.22, 0.54, 0.86]):
        for c_idx, u in enumerate([0.08, 0.25, 0.42, 0.59, 0.76, 0.92]):
            if r == 2 and c_idx == 5:
                continue
            e_nodes[(r, c_idx)] = _plane_pt(u, v, 0.305)

    # Recurrent blue arcs radiating from hub j = (1, 2)
    jx, jy = e_nodes[(1, 2)]
    ix_n, iy_n = e_nodes[(1, 1)]
    kx_n, ky_n = e_nodes[(2, 2)]
    for key, (nx, ny) in e_nodes.items():
        if key == (1, 2):
            continue
        r, c_idx = key
        # Connect to neighbors in clean curving style matching reference
        if abs(c_idx - 2) <= 2 or r == 0:
            rad = -0.26 if c_idx >= 2 else 0.26
            if r == 2:
                rad = -rad * 0.8
            arr = FancyArrowPatch((jx, jy), (nx, ny),
                                  connectionstyle=f"arc3,rad={rad}",
                                  arrowstyle="-|>", color=col["c_e"], alpha=0.62,
                                  lw=0.85, mutation_scale=7, shrinkA=3, shrinkB=5, zorder=4)
            ax.add_patch(arr)
    # Periodic dashed hints extending off E-plane left/right edges
    for r, v in enumerate([0.22, 0.54, 0.86]):
        lx, ly = _plane_pt(0.01, v, 0.305)
        rx, ry = _plane_pt(0.99, v, 0.305)
        ax.plot([lx - 0.015, lx + 0.008], [ly, ly], ls="--", color=col["c_e"], alpha=0.55, lw=0.9, zorder=4)
        ax.plot([rx - 0.008, rx + 0.015], [ry, ry], ls="--", color=col["c_e"], alpha=0.55, lw=0.9, zorder=4)

    # Draw E-plane blue triangles
    for key, (nx, ny) in e_nodes.items():
        sz = 46 if key in [(1, 1), (1, 2), (2, 2)] else 36
        ax.scatter([nx], [ny], marker="^", s=sz, color=col["c_e"], edgecolor="none", zorder=6)

    # Highlighted labels i, j, k
    ax.text(ix_n - 0.004, iy_n - 0.022, "$i$", fontsize=11.5, ha="right", va="top", color="#111111", zorder=8)
    ax.text(jx + 0.002, jy - 0.022, "$j$", fontsize=11.5, ha="center", va="top", color="#111111", zorder=8)
    ax.text(kx_n - 0.009, ky_n - 0.004, "$k$", fontsize=11.5, ha="right", va="center", color="#111111", zorder=8)

    # Node coordinates on I-plane (row of 4 prominent red circles)
    i_nodes = [_plane_pt(u, 0.62, 0.195) for u in [0.14, 0.38, 0.63, 0.88]]
    i_nodes.append(_plane_pt(0.84, 0.28, 0.195))
    # Recurrent red/coral arcs from I-plane nodes to E-plane blue triangles
    for idx_i, (rx, ry) in enumerate(i_nodes[:4]):
        targets = [e_nodes[(1, min(5, idx_i + 1))], e_nodes[(2, min(4, idx_i))], e_nodes[(0, min(5, idx_i + 2))]]
        for tx, ty in targets:
            rad = 0.22 if tx >= rx else -0.22
            arr = FancyArrowPatch((rx, ry), (tx, ty),
                                  connectionstyle=f"arc3,rad={rad}",
                                  arrowstyle="-|>", color=col["c_i"], alpha=0.42,
                                  lw=0.75, mutation_scale=6, shrinkA=3, shrinkB=5, zorder=2.5)
            ax.add_patch(arr)
        # Lateral I-I dashed arcs
        if idx_i < 3:
            nx, ny = i_nodes[idx_i + 1]
            arr = FancyArrowPatch((rx, ry), (nx, ny),
                                  connectionstyle="arc3,rad=-0.22",
                                  arrowstyle="-|>", color=col["c_i"], alpha=0.55,
                                  lw=0.75, mutation_scale=6, shrinkA=3, shrinkB=4, zorder=2.6)
            ax.add_patch(arr)
    # Rightmost back I node to back E nodes
    rx, ry = i_nodes[4]
    for target in [e_nodes[(0, 4)], e_nodes[(0, 5)], e_nodes[(1, 5)]]:
        ax.add_patch(FancyArrowPatch((rx, ry), target, connectionstyle="arc3,rad=-0.2",
                                     arrowstyle="-|>", color=col["c_i"], alpha=0.45,
                                     lw=0.75, mutation_scale=6, shrinkA=3, shrinkB=5, zorder=2.5))
    for rx, ry in i_nodes:
        ax.scatter([rx], [ry], marker="o", s=34, color=col["c_i"], edgecolor="none", zorder=5)

    # Three Feedforward rays from top image patch down to E-plane
    # Yellow/gold ray -> lateral/near node i
    r1_start, r1_end = (0.489, 0.766), (ix_n + 0.008, iy_n + 0.015)
    ax.annotate("", xy=r1_end, xytext=r1_start,
                arrowprops=dict(arrowstyle="-|>", color=col["c_ray1"], lw=1.3, mutation_scale=8), zorder=7)
    # Purple ray -> node k
    r2_start, r2_end = (0.494, 0.769), (kx_n, ky_n + 0.006)
    ax.annotate("", xy=r2_end, xytext=r2_start,
                arrowprops=dict(arrowstyle="-|>", color=col["c_ray2"], lw=1.3, mutation_scale=8), zorder=7)
    # Green ray -> node j
    r3_start, r3_end = (0.499, 0.763), (jx, jy + 0.006)
    ax.annotate("", xy=r3_end, xytext=r3_start,
                arrowprops=dict(arrowstyle="-|>", color=col["c_ray3"], lw=1.3, mutation_scale=8), zorder=7)

    # Feedforward annotation on right
    ax.text(0.555, 0.658, "前馈连接\n" + r"$FF_{ij}^{(\mathrm{E}\leftarrow\mathrm{im})}$",
            fontsize=10.5, ha="left", va="center", color="#111111", linespacing=1.35)
    for tx, ty in [(0.475, 0.650), (0.485, 0.668), (0.495, 0.684)]:
        ax.annotate("", xy=(tx, ty), xytext=(0.551, 0.662),
                    arrowprops=dict(arrowstyle="->", color="#222222", lw=0.85, ls=(0, (2.5, 2)), mutation_scale=8), zorder=8)

    # Lateral connection annotation on left
    ax.text(0.398, 0.515, "侧向连接\n" + r"$W_{ij}^{\mathrm{E}\leftarrow\mathrm{E}}$",
            fontsize=10.5, ha="center", va="center", color="#111111", linespacing=1.35)
    ax.annotate("", xy=(ix_n + 0.015, iy_n + 0.022), xytext=(0.415, 0.478),
                arrowprops=dict(arrowstyle="->", color="#222222", lw=0.85, ls=(0, (2.5, 2)), mutation_scale=8), zorder=8)

    # Dashed curved arrow from Panel c to Panel d
    c_to_d = FancyArrowPatch((0.296, 0.212), (0.362, 0.214),
                             connectionstyle="arc3,rad=0.14",
                             arrowstyle="-|>", color="#222222", lw=1.0,
                             ls=(0, (2.5, 2)), mutation_scale=9, zorder=7)
    ax.add_patch(c_to_d)

    ax.text(0.476, 0.145, "循环连接", fontsize=11.0, ha="center", va="center", color="#111111")

    # =========================================================
    # PERIODIC BOUNDARY CONDITION INSET (right of panel d)
    # =========================================================
    pbc_x, pbc_y = 0.625, 0.258
    pbc_w = 0.072
    pbc_h = pbc_w * ar  # visually square (~0.155)
    ax.add_patch(Rectangle((pbc_x, pbc_y), pbc_w, pbc_h, facecolor="#FFFFFF", edgecolor="#111111", lw=1.2, zorder=3))

    # 6x6 blue triangles + 5x5 red circles inside
    gx = np.linspace(pbc_x + 0.008, pbc_x + pbc_w - 0.008, 6)
    gy = np.linspace(pbc_y + 0.016, pbc_y + pbc_h - 0.016, 6)
    gxx, gyy = np.meshgrid(gx, gy)
    ax.scatter(gxx.ravel(), gyy.ravel(), marker="^", s=9, color=col["c_e"], edgecolor="none", zorder=4)
    rx_g = (gx[:-1] + gx[1:]) / 2
    ry_g = (gy[:-1] + gy[1:]) / 2
    rxx, ryy = np.meshgrid(rx_g, ry_g)
    ax.scatter(rxx.ravel(), ryy.ravel(), marker="o", s=6.5, color=col["c_i"], edgecolor="none", zorder=4)

    # Periodic wrap arrows (top & bottom olive-gold upward)
    c_wrap_tb = "#A6A832" if not col["recolor"] else col["c_exc"]
    for x_a in np.linspace(pbc_x + 0.011, pbc_x + pbc_w - 0.011, 5):
        ax.annotate("", xy=(x_a, pbc_y + pbc_h + 0.030), xytext=(x_a, pbc_y + pbc_h + 0.004),
                    arrowprops=dict(arrowstyle="->", color=c_wrap_tb, lw=1.0, mutation_scale=7))
        ax.annotate("", xy=(x_a, pbc_y - 0.004), xytext=(x_a, pbc_y - 0.030),
                    arrowprops=dict(arrowstyle="->", color=c_wrap_tb, lw=1.0, mutation_scale=7))
    # Periodic wrap arrows (left & right alternating blue/pink rightward)
    c_wl = "#6BAED6" if not col["recolor"] else col["c_e"]
    c_wp = "#F4A6B8" if not col["recolor"] else col["c_i"]
    for idx_y, y_a in enumerate(np.linspace(pbc_y + 0.018, pbc_y + pbc_h - 0.018, 5)):
        cc = c_wl if idx_y % 2 == 0 else c_wp
        ax.annotate("", xy=(pbc_x - 0.003, y_a), xytext=(pbc_x - 0.016, y_a),
                    arrowprops=dict(arrowstyle="->", color=cc, lw=1.0, mutation_scale=7))
        ax.annotate("", xy=(pbc_x + pbc_w + 0.016, y_a), xytext=(pbc_x + pbc_w + 0.003, y_a),
                    arrowprops=dict(arrowstyle="->", color=cc, lw=1.0, mutation_scale=7))

    # Curved gray arrow from E-plane to PBC inset
    e_to_pbc = FancyArrowPatch((0.592, 0.456), (pbc_x + pbc_w / 2, pbc_y + pbc_h + 0.042),
                               connectionstyle="arc3,rad=-0.42",
                               arrowstyle="-|>", color="#808080", lw=2.0, mutation_scale=11, zorder=5)
    ax.add_patch(e_to_pbc)
    ax.text(pbc_x + pbc_w / 2, pbc_y - 0.056, "周期性边界\n条件", fontsize=9.8,
            ha="center", va="top", color="#111111", linespacing=1.25)

    # =========================================================
    # PANEL e: Spatial self-organization (2x2 pinwheel maps)
    # =========================================================
    ax.text(0.863, 0.935, "空间自组织", fontsize=12.8, ha="center", va="center", color="#111111")

    mw = 0.104
    mh = mw * ar  # visually exact square (~0.224)
    x_c1, x_c2 = 0.742, 0.880
    y_r1, y_r2 = 0.562, 0.232

    rng_rand = np.random.default_rng(123)
    m_rand = rng_rand.random((72, 72))
    m_sesnn = _make_pinwheel(seed=7, size=144, n_waves=22, k_mag=4.3, blur_sigma=1.0)
    m_ref = _make_pinwheel(seed=23, size=144, n_waves=24, k_mag=4.8, blur_sigma=0.7)
    m_ei = _make_pinwheel(seed=51, size=144, n_waves=14, k_mag=2.2, blur_sigma=1.6)

    maps_spec = [
        (x_c1, y_r1, m_rand, "随机初态", "nearest"),
        (x_c2, y_r1, m_sesnn, "SESNN 风车场", "bilinear"),
        (x_c1, y_r2, m_ref, "参考基准涡旋", "bilinear"),
        (x_c2, y_r2, m_ei, "EI 模型（基线模型）", "bilinear"),
    ]
    for mx, my, data, title, interp in maps_spec:
        ax.imshow(data, cmap=col["pinwheel_cmap"], vmin=0.0, vmax=1.0,
                  extent=(mx, mx + mw, my, my + mh), origin="lower", aspect="auto",
                  interpolation=interp, zorder=2)
        ax.add_patch(Rectangle((mx, my), mw, mh, fill=False, edgecolor="#111111", lw=1.4, zorder=4))
        ax.text(mx + mw / 2, my + mh + 0.020, title, fontsize=10.8, ha="center", va="bottom", color="#111111")

    # Right arrow between top maps
    ax.annotate("", xy=(x_c2 - 0.008, y_r1 + mh / 2), xytext=(x_c1 + mw + 0.008, y_r1 + mh / 2),
                arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.2, mutation_scale=10), zorder=5)

    # Scale bars below top-right and bottom-left maps
    ax.plot([x_c2 + 0.036, x_c2 + 0.068], [y_r1 - 0.030, y_r1 - 0.030], color="#111111", lw=1.8)
    ax.plot([x_c1 + 0.036, x_c1 + 0.068], [y_r2 - 0.036, y_r2 - 0.036], color="#111111", lw=1.8)
    ax.text(x_c1 + 0.052, y_r2 - 0.062, "1 mm", fontsize=10.0, ha="center", va="top", color="#111111")

    # Oriented color bar glyphs below bottom-right map
    bar_angles = [0, 30, 60, 90, 120, 150, 180]
    bar_xs = np.linspace(x_c2 + 0.006, x_c2 + mw - 0.006, len(bar_angles))
    bar_y = y_r2 - 0.052
    bar_len = 0.0068
    for bx, ang_deg in zip(bar_xs, bar_angles):
        ang = np.deg2rad(ang_deg)
        dx = bar_len * np.cos(ang)
        dy = bar_len * ar * np.sin(ang)
        cc = col["pinwheel_cmap"](ang_deg / 180.0)
        ax.plot([bx - dx, bx + dx], [bar_y - dy, bar_y + dy], color=cc, lw=4.2, solid_capstyle="butt", zorder=4)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
