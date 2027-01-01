"""
双工况高维流形拟时序演化分支轨迹连续着色联图（Cell 风格 1:1 复刻）
支持 NMA_FIG_CMAP / NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS 实时换色。
"""
import os
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import make_interp_spline
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch

# ------------------------------------------------------------------
# 1. 兼容导入 NewMathAgent 实时换色接口 & 字体配置
# ------------------------------------------------------------------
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


def resolve_colormap():
    """默认 1:1 忠实原图 Plasma 系深靛紫—梅紫—珊瑚红—亮琥珀黄，环境变量存在时切换。"""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        if get_colormap is not None:
            try:
                return get_colormap(env_cmap)
            except Exception:
                pass
        try:
            return plt.get_cmap(env_cmap)
        except Exception:
            pass

    if (env_pal or env_custom) and get_palette is not None:
        try:
            pal = get_palette("auto")
            if pal and len(pal) >= 2:
                return LinearSegmentedColormap.from_list("nma_dynamic_seq", pal[:6], N=256)
        except Exception:
            pass

    # 原图精确采样连续色系（Plasma 系深靛蓝紫 -> 梅紫 -> 珊瑚红 -> 琥珀橙 -> 亮柠檬黄）
    stops = [
        (0.00, "#1A1B66"),
        (0.14, "#3B187D"),
        (0.32, "#7C2488"),
        (0.50, "#BC4474"),
        (0.68, "#E37059"),
        (0.84, "#F5B035"),
        (1.00, "#EDE920"),
    ]
    return LinearSegmentedColormap.from_list("orig_plasma_seq", stops, N=256)


def smooth_curve(pts, n=120, k=3):
    """按弧长参数化平滑插值曲线。"""
    pts = np.asarray(pts, dtype=float)
    segs = np.sqrt(np.sum(np.diff(pts, axis=0) ** 2, axis=1))
    s = np.concatenate([[0.0], np.cumsum(segs)])
    if s[-1] == 0:
        return pts[:, 0], pts[:, 1]
    s /= s[-1]
    kk = min(k, len(pts) - 1)
    s_new = np.linspace(0.0, 1.0, n)
    spl_x = make_interp_spline(s, pts[:, 0], k=kk)
    spl_y = make_interp_spline(s, pts[:, 1], k=kk)
    return spl_x(s_new), spl_y(s_new)


def sample_along_curve(rng, pts, t_start, t_end, n_pts, spread_xy, t_jitter=0.6):
    """沿着平滑分支曲线生成高保真流形散点簇。"""
    cx, cy = smooth_curve(pts, n=200)
    idx = rng.uniform(0, 1, size=n_pts)
    sel = np.clip((idx * (len(cx) - 1)).astype(int), 0, len(cx) - 1)
    sx, sy = spread_xy if isinstance(spread_xy, tuple) else (spread_xy, spread_xy)
    x = cx[sel] + rng.normal(0.0, sx, size=n_pts)
    y = cy[sel] + rng.normal(0.0, sy, size=n_pts)
    t = t_start + idx * (t_end - t_start) + rng.normal(0.0, t_jitter, size=n_pts)
    return x, y, np.clip(t, 0.0, 20.0)


def build_ctl_data(rng):
    """构造左图（基准工况）分支骨架与散点分布。"""
    # 根部黑色短尖 -> 主干 -> 分叉
    root_tip = [(0.52, -0.78), (0.56, -0.84), (0.48, -0.86), (0.42, -0.88)]
    trunk = [
        (0.42, -0.88), (0.31, -0.80), (0.28, -0.66), (0.32, -0.50),
        (0.24, -0.34), (0.04, -0.24), (-0.02, -0.06), (0.08, 0.08),
        (0.28, 0.22), (0.30, 0.34), (0.22, 0.46),
    ]
    left_spur = [
        (0.04, -0.24), (-0.12, -0.22), (-0.28, -0.30), (-0.39, -0.38),
        (-0.46, -0.32),
    ]
    upper_left = [
        (0.22, 0.46), (0.14, 0.56), (0.06, 0.72), (0.08, 0.90),
        (0.18, 0.99), (0.30, 1.00), (0.38, 1.06),
    ]
    upper_left_twig = [(0.18, 0.99), (0.12, 1.08), (0.06, 1.09)]
    right_loop = [
        (0.22, 0.46), (0.40, 0.48), (0.58, 0.44), (0.72, 0.32),
        (0.86, 0.28), (0.94, 0.38), (0.92, 0.52),
        (1.06, 0.58), (1.02, 0.74), (0.86, 0.90),
    ]
    right_inner = [(0.92, 0.52), (1.02, 0.46), (1.14, 0.54)]

    branches = [
        (root_tip, 0.0, 0.9, 26, (0.048, 0.036), 0.3),
        (trunk, 0.5, 9.2, 82, (0.056, 0.048), 0.65),
        (left_spur, 3.8, 7.6, 34, (0.052, 0.045), 0.55),
        (upper_left, 8.8, 13.8, 52, (0.056, 0.048), 0.65),
        (upper_left_twig, 13.2, 14.8, 22, (0.046, 0.036), 0.45),
        (right_loop, 9.0, 18.8, 118, (0.078, 0.064), 0.85),
        (right_inner, 16.5, 19.2, 30, (0.052, 0.044), 0.5),
    ]

    xs, ys, ts = [], [], []
    for pts, t0, t1, n, sp, jit in branches:
        x, y, t = sample_along_curve(rng, pts, t0, t1, n, sp, jit)
        xs.append(x)
        ys.append(y)
        ts.append(t)

    # 补充右上角亮黄聚集簇及极少数高值点（精准对应原图顶部黄点）
    xs.append(rng.normal(0.96, 0.11, 30))
    ys.append(rng.normal(0.84, 0.10, 30))
    ts.append(np.clip(rng.normal(19.1, 0.6, 30), 17.5, 20.0))

    xs.append(np.array([0.60, 0.87, 0.88, 0.89, 0.86, 0.86, 0.87]))
    ys.append(np.array([1.28, 1.24, 1.28, 1.21, 1.13, 1.07, 1.01]))
    ts.append(np.array([19.8, 19.9, 19.7, 19.8, 19.6, 19.5, 19.7]))

    # 右下橙色密集过渡云
    xs.append(rng.normal(0.80, 0.12, 38))
    ys.append(rng.normal(0.42, 0.10, 38))
    ts.append(np.clip(rng.normal(14.5, 1.4, 38), 11.4, 17.6))

    # 主干线列表（第一条用黑粗根尖）
    paths = [
        (root_tip, True),
        (trunk, False),
        (left_spur, False),
        (upper_left, False),
        (upper_left_twig, False),
        (right_loop, False),
        (right_inner, False),
    ]
    return np.concatenate(xs), np.concatenate(ys), np.concatenate(ts), paths


def build_stroke_data(rng):
    """构造右图（扰动工况）分支骨架与散点分布。"""
    root_tip = [(0.52, -0.82), (0.55, -0.88), (0.48, -0.90), (0.42, -0.92)]
    trunk = [
        (0.42, -0.92), (0.36, -0.78), (0.40, -0.58), (0.46, -0.40),
        (0.56, -0.22), (0.60, -0.02), (0.76, 0.08), (0.94, 0.18),
        (0.96, 0.34), (0.86, 0.44),
    ]
    left_branch = [
        (0.40, -0.58), (0.22, -0.48), (0.04, -0.34), (-0.12, -0.30),
        (-0.26, -0.36), (-0.42, -0.30), (-0.52, -0.20),
    ]
    left_twig1 = [(0.04, -0.34), (0.02, -0.18), (-0.08, -0.08)]
    left_twig2 = [(-0.26, -0.36), (-0.28, -0.52)]

    # 中部宽大左弧 -> 左上橙簇 -> 顶部高耸黄拱
    mid_to_left = [
        (0.86, 0.44), (0.66, 0.44), (0.44, 0.38), (0.22, 0.40),
        (0.10, 0.56), (0.14, 0.78), (0.34, 0.90), (0.46, 0.96),
    ]
    top_arch = [
        (0.46, 0.96), (0.54, 1.04), (0.62, 1.24), (0.72, 1.38),
        (0.88, 1.38), (1.02, 1.28), (1.06, 1.16),
    ]
    left_orange_tip = [(0.46, 0.96), (0.34, 0.98), (0.22, 1.02)]

    # 右侧饱满卷曲环（TRM / 稳态分支 B）
    right_branch = [
        (0.86, 0.44), (1.04, 0.46), (1.22, 0.48), (1.36, 0.60),
        (1.38, 0.76), (1.28, 0.88), (1.12, 0.88), (0.98, 0.84),
    ]

    branches = [
        (root_tip, 0.0, 0.9, 28, (0.052, 0.038), 0.3),
        (trunk, 0.5, 9.5, 92, (0.062, 0.054), 0.75),
        (left_branch, 2.8, 7.6, 62, (0.058, 0.050), 0.65),
        (left_twig1, 4.4, 7.0, 24, (0.048, 0.045), 0.5),
        (left_twig2, 5.2, 7.4, 14, (0.042, 0.038), 0.45),
        (mid_to_left, 8.8, 15.8, 82, (0.068, 0.062), 0.78),
        (left_orange_tip, 14.8, 16.8, 36, (0.058, 0.050), 0.55),
        (top_arch, 15.8, 20.0, 32, (0.036, 0.032), 0.45),
        (right_branch, 9.2, 14.5, 108, (0.076, 0.068), 0.82),
    ]

    xs, ys, ts = [], [], []
    for pts, t0, t1, n, sp, jit in branches:
        x, y, t = sample_along_curve(rng, pts, t0, t1, n, sp, jit)
        xs.append(x)
        ys.append(y)
        ts.append(t)

    # 补充右上及中部粉红/珊瑚散点云，紧致饱满
    xs.append(rng.normal(1.12, 0.16, 48))
    ys.append(rng.normal(0.36, 0.10, 48))
    ts.append(np.clip(rng.normal(9.8, 1.2, 48), 6.8, 12.8))

    xs.append(rng.normal(1.16, 0.12, 36))
    ys.append(rng.normal(0.84, 0.10, 36))
    ts.append(np.clip(rng.normal(14.2, 1.0, 36), 12.0, 16.4))

    xs.append(rng.normal(0.24, 0.10, 30))
    ys.append(rng.normal(0.98, 0.07, 30))
    ts.append(np.clip(rng.normal(16.6, 0.7, 30), 14.8, 18.4))

    paths = [
        (root_tip, True),
        (trunk, False),
        (left_branch, False),
        (left_twig1, False),
        (left_twig2, False),
        (mid_to_left, False),
        (left_orange_tip, False),
        (top_arch, False),
        (right_branch, False),
    ]
    return np.concatenate(xs), np.concatenate(ys), np.concatenate(ts), paths


def main():
    rng = np.random.default_rng(2026122)
    cmap = resolve_colormap()

    # 比例 1.471（精准匹配原图 1259x856）
    fig = plt.figure(figsize=(10.5, 7.14), facecolor="#FFFFFF")

    # 两个紧凑并排子图（无轴无边框），为右侧文字与色条预留充足舒适间距
    ax_l = fig.add_axes([0.032, 0.065, 0.355, 0.725])
    ax_r = fig.add_axes([0.382, 0.065, 0.435, 0.725])
    cax = fig.add_axes([0.896, 0.555, 0.022, 0.195])

    x_l, y_l, t_l, paths_l = build_ctl_data(rng)
    x_r, y_r, t_r, paths_r = build_stroke_data(rng)

    # 动态衍生协调的箭头与文字色，保证换色时整体和谐统一
    arrow_color = cmap(0.84)
    col_branch_c = cmap(0.32)
    col_end_a = cmap(0.66)
    col_end_b = cmap(0.56)
    col_init_s = cmap(0.14)

    for ax, x, y, t, paths, title, xlim, ylim in [
        (ax_l, x_l, y_l, t_l, paths_l, "基准工况", (-0.60, 1.28), (-1.00, 1.42)),
        (ax_r, x_r, y_r, t_r, paths_r, "扰动工况", (-0.66, 1.92), (-1.02, 1.46)),
    ]:
        ax.set_facecolor("#FFFFFF")
        ax.scatter(
            x, y, c=t, cmap=cmap, vmin=0.0, vmax=20.0,
            s=38, alpha=0.95, linewidths=0.0, zorder=3, rasterized=False,
        )
        for pts, is_root in paths:
            sx, sy = smooth_curve(pts, n=120, k=3)
            ax.plot(
                sx, sy,
                color="#0F0F12" if is_root else "#464648",
                linewidth=5.4 if is_root else 4.9,
                solid_capstyle="round",
                solid_joinstyle="round",
                zorder=5 if is_root else 4,
            )
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.axis("off")
        ax.text(
            0.50 if ax is ax_l else 0.42, 1.03, title,
            transform=ax.transAxes, ha="center", va="bottom",
            fontsize=22, fontweight="normal", color="#1A1A1D",
        )

    # 左图弧形方向箭头（右下 -> 中上）
    arr_l = FancyArrowPatch(
        (0.45, -0.62), (0.14, -0.02),
        connectionstyle="arc3,rad=0.28",
        arrowstyle="-|>,head_length=15,head_width=11",
        linewidth=6.4,
        color=arrow_color,
        zorder=6,
    )
    ax_l.add_patch(arr_l)

    # 右图弧形方向箭头（底部右侧 -> 中间偏上）
    arr_r = FancyArrowPatch(
        (0.58, -0.62), (0.94, 0.04),
        connectionstyle="arc3,rad=-0.26",
        arrowstyle="-|>,head_length=15,head_width=11",
        linewidth=6.4,
        color=arrow_color,
        zorder=6,
    )
    ax_r.add_patch(arr_r)

    # 右图清晰脱敏标注（字长与位置精准贴合原图，零重叠）
    ax_r.text(-0.46, -0.02, "分叉支路 C", fontsize=16.5, fontweight="normal", color=col_branch_c, ha="center", va="center")
    ax_r.text(-0.18, 1.18, "演化终态 A", fontsize=16.5, fontweight="normal", color=col_end_a, ha="center", va="center")
    ax_r.text(1.56, 0.56, "稳态分支 B", fontsize=16.5, fontweight="normal", color=col_end_b, ha="left", va="center")
    ax_r.text(0.68, -0.68, r"初始高态群 $S^{\mathrm{high}}$", fontsize=16.0, fontweight="bold", color=col_init_s, ha="left", va="center")

    # 左上角面板标识（1:1 呼应原图左上角锚点）
    fig.text(0.038, 0.908, "H", fontsize=30, fontweight="bold", color="#2B2B2E", ha="left", va="top")

    # 右侧极简垂直色条
    sm = mpl.cm.ScalarMappable(norm=mpl.colors.Normalize(vmin=0, vmax=20), cmap=cmap)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical")
    cb.outline.set_visible(False)
    cb.set_ticks([0, 10, 20])
    cb.ax.tick_params(length=3.5, width=1.1, labelsize=14.0, pad=3, color="#333333", labelcolor="#1E1E22")
    cax.text(0.5, 1.08, "拟时序", transform=cax.transAxes, ha="center", va="bottom", fontsize=16.0, color="#1A1A1D")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
