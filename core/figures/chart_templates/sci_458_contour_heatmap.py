import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle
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
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())

    if has_pal:
        pal = get_palette("auto")
        phase_neg = mcolors.to_rgb(pal[0])
        phase_pos = mcolors.to_rgb(pal[1])
    else:
        # 严格还原原图双相柔色：冷薰衣草蓝紫 & 暖鲑鱼珊瑚红
        phase_neg = mcolors.to_rgb("#A7AAD3")
        phase_pos = mcolors.to_rgb("#F2A896")

    if has_cmap:
        wall_cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
    else:
        stops = [
            (0.00, "#004927"),
            (0.15, "#006737"),
            (0.30, "#148E4E"),
            (0.50, "#6BB47C"),
            (0.70, "#B1D094"),
            (0.85, "#E2E8AD"),
            (1.00, "#F4F4D6"),
        ]
        wall_cmap = mcolors.LinearSegmentedColormap.from_list("wall_width_ref", stops, N=512)

    return phase_neg, phase_pos, wall_cmap


def _generate_domain_field(n_grid=720, seed=42):
    rng = np.random.default_rng(seed)
    lin = np.linspace(-1.0, 1.0, n_grid)
    xx, yy = np.meshgrid(lin, lin)
    rr = np.hypot(xx, yy)

    # 傅里叶带通随机场生成迷宫状双相畴及少量孤立椭圆形小岛
    fx = np.fft.fftfreq(n_grid, d=2.0 / n_grid)
    fy = np.fft.fftfreq(n_grid, d=2.0 / n_grid)
    kx, ky = np.meshgrid(fx, fy)
    k = np.hypot(kx, ky)

    # 主波数 ~2.65 cycles/unit (接近原图更舒展的块状迷宫畴)，叠加适度高频尾部形成少量孤立小岛
    band = np.exp(-0.5 * ((k - 2.65) / 0.95) ** 2) + 0.36 * np.exp(-0.5 * ((k - 4.9) / 1.45) ** 2)
    band[0, 0] = 0.0

    white = rng.standard_normal((n_grid, n_grid))
    spec = np.fft.fft2(white) * band
    phi = np.fft.ifft2(spec).real
    phi = (phi - phi.mean()) / (phi.std() + 1e-12)

    # 轻微偏置使珊瑚相略大于半数，并叠加温和非线性与平滑模拟弛豫后的圆润畴界
    phi = gaussian_filter(np.tanh(1.10 * (phi + 0.06)), sigma=3.2)
    # 重新轻度锐化但保留物理界面过渡
    phi = (phi - np.median(phi[rr <= 1.0])) / (phi[rr <= 1.0].std() + 1e-12)

    # 相内微弱斑驳纹理（多尺度低振幅高斯场），增强实测云图质感
    tex_coarse = gaussian_filter(rng.standard_normal((n_grid, n_grid)), sigma=13.0)
    tex_coarse /= (tex_coarse.std() + 1e-12)
    tex_mid = gaussian_filter(rng.standard_normal((n_grid, n_grid)), sigma=5.0)
    tex_mid /= (tex_mid.std() + 1e-12)
    tex = 0.65 * tex_coarse + 0.35 * tex_mid
    tex = np.clip(tex, -2.5, 2.5) / 2.5

    return xx, yy, rr, phi, tex


def _extract_contour_points(xx, yy, phi, spacing=0.0145, seed=7):
    rng = np.random.default_rng(seed)
    tmp_fig = plt.figure(figsize=(4, 4))
    tmp_ax = tmp_fig.add_axes([0, 0, 1, 1])
    cs = tmp_ax.contour(xx, yy, phi, levels=[0.0])
    segs = cs.allsegs[0] if hasattr(cs, "allsegs") and len(cs.allsegs) > 0 else []
    plt.close(tmp_fig)

    pts_x, pts_y, widths = [], [], []
    # 沿轮廓线进行等弧长重采样并赋予物理相关（局部曲率+相关起伏+颗粒噪声）的畴壁宽度
    for seg in segs:
        if len(seg) < 6:
            continue
        diffs = np.diff(seg, axis=0)
        ds = np.hypot(diffs[:, 0], diffs[:, 1])
        s = np.concatenate([[0.0], np.cumsum(ds)])
        total_len = s[-1]
        if total_len < spacing * 1.5:
            continue

        n_pts = max(3, int(round(total_len / spacing)))
        s_new = np.linspace(0.0, total_len, n_pts, endpoint=False)
        xs = np.interp(s_new, s, seg[:, 0])
        ys = np.interp(s_new, s, seg[:, 1])

        # 计算局部切向与曲率
        dx = np.gradient(xs)
        dy = np.gradient(ys)
        norm = np.hypot(dx, dy) + 1e-12
        tx, ty = dx / norm, dy / norm
        nx, ny = -ty, tx
        ddx = np.gradient(tx)
        ddy = np.gradient(ty)
        curv = np.hypot(ddx, ddy) / (spacing + 1e-12)
        curv_sm = gaussian_filter(curv, sigma=2.2, mode="nearest")
        curv_norm = np.clip((curv_sm - 2.0) / 8.0, 0.0, 1.0)

        # 沿弧长平滑随机起伏 + 细微单点波动，使宽度分布呈自然斑珠状渐变
        n_wave = rng.standard_normal(n_pts)
        wave_long = gaussian_filter(n_wave, sigma=3.8, mode="wrap")
        wave_long /= (wave_long.std() + 1e-12)
        wave_short = gaussian_filter(rng.standard_normal(n_pts), sigma=1.1, mode="wrap")
        wave_short /= (wave_short.std() + 1e-12)
        grain = rng.standard_normal(n_pts)

        # 基准分布集中在 13.0–18.8 nm，极值覆盖 7.6–21.9 nm，与原图翠绿-浅黄绿主色调一致
        w_val = 15.55 - 1.35 * curv_norm + 2.65 * wave_long + 1.30 * wave_short + 1.15 * grain
        w_val = np.clip(w_val, 7.6, 21.9)

        # 极微小的切/法向抖动，还原离散采样像素感
        jx = nx * rng.normal(0.0, 0.0028, size=n_pts) + tx * rng.normal(0.0, 0.0018, size=n_pts)
        jy = ny * rng.normal(0.0, 0.0028, size=n_pts) + ty * rng.normal(0.0, 0.0018, size=n_pts)

        xs_j = xs + jx
        ys_j = ys + jy
        inside = np.hypot(xs_j, ys_j) <= 0.990
        if np.any(inside):
            pts_x.append(xs_j[inside])
            pts_y.append(ys_j[inside])
            widths.append(w_val[inside])

    return np.concatenate(pts_x), np.concatenate(pts_y), np.concatenate(widths)


def build_figure(out_png: Path):
    phase_neg, phase_pos, wall_cmap = _resolve_colors()
    xx, yy, rr, phi, tex = _generate_domain_field(n_grid=720, seed=42)
    bx, by, bw = _extract_contour_points(xx, yy, phi, spacing=0.0170, seed=19)

    # 精确匹配参考图 900x765 (AR = 1.1765)
    fig_w, fig_h = 7.5, 6.375
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # 锚定完整画布，确保 bbox_inches="tight" 时严格锁定纵横比
    fig.patches.append(
        Rectangle((0.0, 0.0), 1.0, 1.0, transform=fig.transFigure, facecolor="#FFFFFF", edgecolor="none", zorder=-10)
    )

    # 圆形主视图轴：cx=0.4306, cy=0.5000, rx=0.3794, ry=0.4464
    ax_w = 0.3794 * 2.0
    ax_h = 0.4464 * 2.0
    ax_l = 0.4306 - 0.3794
    ax_b = 0.5000 - 0.4464
    ax = fig.add_axes([ax_l, ax_b, ax_w, ax_h])
    ax.set_facecolor("#FFFFFF")
    ax.set_aspect("equal")
    ax.set_xlim(-1.005, 1.005)
    ax.set_ylim(-1.005, 1.005)
    ax.axis("off")

    # 合成双相底图（平滑畴界过渡 + 细微相内斑驳 + 圆边缘抗锯齿柔化）
    c_neg = np.array(phase_neg, dtype=float)
    c_pos = np.array(phase_pos, dtype=float)
    white = np.array([1.0, 1.0, 1.0], dtype=float)

    # 平滑相序变量 alpha ∈ [0, 1]
    t = 0.5 * (1.0 + np.tanh(phi / 0.065))
    rgb = (1.0 - t[..., None]) * c_neg + t[..., None] * c_pos

    # 畴界附近略微泛白的柔和过渡带（模拟实测场成像界面扩散感）
    wall_band = np.exp(-0.5 * (phi / 0.068) ** 2)
    rgb = rgb * (1.0 - 0.44 * wall_band[..., None]) + white * (0.44 * wall_band[..., None])

    # 相内轻微斑驳纹理（暖相略强，冷相柔和）
    mod_amp = 0.024 * (1.0 - t) + 0.042 * t
    delta = (tex * mod_amp)[..., None]
    rgb = np.clip(rgb + delta, 0.0, 1.0)

    # 圆形外边缘柔和抗锯齿 + 极细浅白边过渡
    edge_alpha = np.clip((1.0 - rr) / 0.009, 0.0, 1.0)
    rim_fade = np.clip((rr - 0.985) / 0.016, 0.0, 1.0)
    rgb = rgb * (1.0 - 0.25 * rim_fade[..., None]) + white * (0.25 * rim_fade[..., None])

    rgba = np.ones((rgb.shape[0], rgb.shape[1], 4), dtype=float)
    rgba[..., :3] = rgb
    rgba[..., 3] = edge_alpha

    im = ax.imshow(
        rgba,
        extent=[-1.0, 1.0, -1.0, 1.0],
        origin="lower",
        interpolation="bilinear",
        zorder=1,
    )

    clip_circle = Circle((0.0, 0.0), 0.996, transform=ax.transData)
    im.set_clip_path(clip_circle)

    # 沿双相畴界绘制离散斑珠状畴壁宽度散点
    vmin, vmax = 7.5, 22.0
    norm = mcolors.Normalize(vmin=vmin, vmax=vmax)
    rng_s = np.random.default_rng(2026)
    sizes = rng_s.uniform(9.5, 16.5, size=bx.size)
    order = rng_s.permutation(bx.size)

    sc = ax.scatter(
        bx[order],
        by[order],
        c=bw[order],
        cmap=wall_cmap,
        norm=norm,
        s=sizes[order],
        marker="o",
        linewidths=0.0,
        alpha=0.96,
        zorder=3,
    )
    sc.set_clip_path(clip_circle)

    # 右侧连续色标：x=(0.8333, 0.8667), y=(0.2536, 0.7464)
    cax = fig.add_axes([0.8333, 0.2536, 0.0320, 0.4928])
    grad = np.linspace(vmin, vmax, 512).reshape(-1, 1)
    cax.imshow(
        grad,
        aspect="auto",
        origin="lower",
        extent=[0.0, 1.0, vmin, vmax],
        cmap=wall_cmap,
        vmin=vmin,
        vmax=vmax,
    )
    cax.set_xticks([])
    cax.set_yticks([10, 15, 20])
    cax.yaxis.tick_right()
    cax.yaxis.set_label_position("right")
    cax.tick_params(axis="y", direction="in", length=5.0, width=0.8, pad=5.0, labelsize=13.0, colors="#1A1A1A")
    cax.set_ylabel("畴壁宽度 $w$ (nm)", rotation=-90, labelpad=18.5, fontsize=14.0, color="#1A1A1A")
    for spine in cax.spines.values():
        spine.set_edgecolor("#222222")
        spine.set_linewidth(0.85)

    # 左上角子图标号 b
    fig.text(
        0.044,
        0.946,
        "b",
        fontsize=24.5,
        fontweight="bold",
        color="#141414",
        va="top",
        ha="left",
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
