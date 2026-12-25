"""多集合交集 UpSet 矩阵点阵、柱状统计与多变量堆叠复合面板 (d00159)

1:1 复刻顶刊复合数据图布局与配色：
- 顶部面板：左侧集合规模水平条形图 + 右侧 8×13 UpSet 交集矩阵点阵与行色带
- 左下面板 b：三组双叶对称拓扑网络示意图 + 对应回归散点与虚线拟合图（含统计量标注）
- 右下面板 c：五列双状态堆叠比例柱状图（深藏蓝 / 冰蓝经典配色）
支持 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP 实时换色。
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, FancyBboxPatch, PathPatch, Rectangle
from matplotlib.path import Path as MplPath
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend_with_white(color, white_frac=0.78):
    rgb = np.array(mcolors.to_rgb(color))
    return tuple(rgb * (1.0 - white_frac) + white_frac)


def _darken(color, factor=0.55):
    rgb = np.array(mcolors.to_rgb(color))
    return tuple(np.clip(rgb * factor, 0.0, 1.0))


def _resolve_colors():
    """默认严格复刻原图配色；环境变量触发换色时联动切换离散/连续色板。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or custom_env or cmap_env)

    if not recolor:
        return {
            "recolor": False,
            "bar_dark": "#1C2366",
            "bar_light": "#9FCEE9",
            "reg_line": "#F21E90",
            "pt_pos": "#FFD400",
            "pt_neg": "#8A1454",
            "arrow_pos": "#E8C620",
            "arrow_neg": "#962060",
            "node_gold": "#E6B640",
            "node_mag": "#C63890",
            "node_coral": "#C86E6E",
            "set_bar": "#4E4E4E",
            "set_bg": "#EFEFEF",
            "dot_active": "#232630",
            "dot_inactive": "#AEAFB6",
            "dot_edge": "#666167",
            "stripes": [
                "#E6EFF8",  # 指标A_全局 (蓝)
                "#FBF1CE",  # 指标B_次级 (米黄)
                "#F0C5DA",  # 指标C_复合 (粉)
                "#DDDCE8",  # 指标D_存在 (淡紫灰)
                "#DAE9E1",  # 指标E_错配 (薄荷绿)
                "#F8E2C7",  # 多模态耦合 (浅橙)
                "#C1C3DB",  # 指标F_过渡 (雾蓝紫)
                "#E3E5F0",  # 单一基态 (浅灰蓝)
            ],
        }

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
    else:
        cmap = plt.get_cmap(cmap_env)
        pal = [mcolors.to_hex(cmap(v)) for v in np.linspace(0.12, 0.90, 8)]

    while len(pal) < 8:
        pal = pal + pal

    c_dark = pal[0]
    c_light = pal[1]
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        if not (pal_env or custom_env):
            c_dark = mcolors.to_hex(cmap(0.18))
            c_light = mcolors.to_hex(cmap(0.78))
    return {
        "recolor": True,
        "bar_dark": c_dark,
        "bar_light": c_light,
        "reg_line": pal[2],
        "pt_pos": pal[3],
        "pt_neg": pal[4],
        "arrow_pos": pal[3],
        "arrow_neg": pal[4],
        "node_gold": pal[3],
        "node_mag": pal[2],
        "node_coral": pal[4],
        "set_bar": _darken(pal[0], 0.85),
        "set_bg": _blend_with_white(pal[1], 0.86),
        "dot_active": _darken(pal[0], 0.65),
        "dot_inactive": "#B8BBC2",
        "dot_edge": _darken(pal[0], 0.9),
        "stripes": [_blend_with_white(pal[i % len(pal)], 0.72) for i in range(8)],
    }


def _draw_lobe_path(side=1, cx=0.0, cy=0.0, sx=0.36, sy=0.92):
    """构建对称双叶拓扑网络外轮廓路径（纯矢量几何曲面，非解剖图）。"""
    # 右半叶 (side=+1) 轮廓控制点（底部微圆、中下部饱满、顶部圆润收口）
    pts_local = [
        (0.05, -0.82),
        (0.32, -0.88),
        (0.76, -0.68),
        (0.98, -0.26),
        (1.02, 0.14),
        (0.94, 0.48),
        (0.78, 0.74),
        (0.46, 0.90),
        (0.14, 0.88),
        (0.03, 0.62),
        (0.02, 0.05),
        (0.03, -0.58),
        (0.05, -0.82),
    ]
    verts = [(cx + side * x * sx, cy + y * sy) for x, y in pts_local]
    codes = [MplPath.MOVETO] + [MplPath.CURVE3] * (len(verts) - 1)
    # 改用平滑闭合多边形样条 (通过 Catmull-Rom / 贝塞尔简化)
    t_raw = np.linspace(0, 1, len(verts))
    arr = np.array(verts)
    # 用周期性/闭合细分让轮廓柔和圆润
    from scipy.interpolate import make_interp_spline
    t_dense = np.linspace(0, 1, 140)
    spl = make_interp_spline(t_raw, arr, k=3, bc_type="periodic")
    smooth = spl(t_dense)
    return MplPath(smooth)


def _draw_dual_manifold(ax, arrow_mode="pos_low", colors=None):
    """绘制左下方三组双叶对称网络拓扑示意面板，含柔光褶皱纹理、枢纽节点与有向连接箭头。"""
    ax.set_xlim(-0.60, 0.60)
    ax.set_ylim(-0.98, 0.98)
    ax.set_aspect("equal")
    ax.axis("off")

    rng = np.random.default_rng(1042)
    base_surf = "#E5E6EA" if not colors["recolor"] else _blend_with_white(colors["bar_light"], 0.80)
    ridge_col = "#CBCBD2" if not colors["recolor"] else _blend_with_white(colors["bar_dark"], 0.76)
    crease_col = "#B1B2BA" if not colors["recolor"] else _blend_with_white(colors["bar_dark"], 0.62)

    for side in (-1, 1):
        path = _draw_lobe_path(side=side, cx=0.0, cy=0.0, sx=0.51, sy=0.90)
        # 主体填充 + 外轮廓
        patch = PathPatch(path, facecolor=base_surf, edgecolor="#C0C2C8", linewidth=0.95, zorder=1)
        ax.add_patch(patch)

        # 内部柔和立体阴影层
        inner_path = _draw_lobe_path(side=side, cx=0.0, cy=0.02, sx=0.44, sy=0.81)
        inner_patch = PathPatch(inner_path, facecolor="#F2F2F4", edgecolor="none", alpha=0.72, zorder=2)
        ax.add_patch(inner_patch)

        # 裁剪在叶片内的等高流线纹路，模拟 3D 曲面质感
        for k in range(14):
            yk = -0.68 + k * 0.106
            xs = np.linspace(0.04, 0.48, 30) * side
            phase = rng.uniform(0, 2 * np.pi)
            ys = yk + 0.048 * np.sin(xs * 12.0 + phase) + 0.026 * np.cos(xs * 20.0 - k)
            line, = ax.plot(xs, ys, color=ridge_col, linewidth=3.0, solid_capstyle="round", alpha=0.58, zorder=3)
            line.set_clip_path(patch)
            line2, = ax.plot(xs, ys - 0.017, color=crease_col, linewidth=0.8, alpha=0.68, zorder=3)
            line2.set_clip_path(patch)

        # 纵沟纹理
        for xoff in (0.14, 0.27, 0.39):
            ys = np.linspace(-0.72, 0.72, 32)
            xs = side * (xoff + 0.036 * np.sin(ys * 7.2 + xoff * 8.5))
            gl, = ax.plot(xs, ys, color=crease_col, linewidth=0.85, alpha=0.48, zorder=3)
            gl.set_clip_path(patch)

        # 背景微型网络节点 (淡紫/淡黄/灰)
        n_small = 26
        sx_pts = side * rng.uniform(0.05, 0.42, n_small)
        sy_pts = rng.uniform(-0.70, 0.70, n_small)
        sc_cols = rng.choice(
            [colors["node_mag"], colors["node_gold"], colors["node_coral"], "#B8BDC6"],
            size=n_small, p=[0.22, 0.22, 0.16, 0.40],
        )
        sc_sizes = rng.uniform(6.0, 20.0, n_small)
        scat = ax.scatter(sx_pts, sy_pts, s=sc_sizes, c=sc_cols, edgecolors="#55555A",
                          linewidths=0.35, alpha=0.68, zorder=4)
        scat.set_clip_path(patch)

    # 对称主枢纽节点 (6个核心球形节点，带高光点营造立体感)
    hubs = [
        # (x, y, radius, color)
        (-0.31, 0.47, 0.062, colors["node_coral"]),   # 左上
        (0.31, 0.47, 0.062, colors["node_coral"]),    # 右上
        (-0.38, -0.02, 0.066, colors["node_gold"]),   # 左中
        (0.38, -0.02, 0.066, colors["node_gold"]),    # 右中
        (-0.15, -0.54, 0.064, colors["node_mag"]),    # 左下
        (0.15, -0.54, 0.064, colors["node_mag"]),     # 右下
    ]
    for hx, hy, hr, hcol in hubs:
        # 投影暗边
        ax.add_patch(Circle((hx + 0.010, hy - 0.014), hr * 1.04, facecolor="#202028",
                            edgecolor="none", alpha=0.22, zorder=5))
        # 主体球
        ax.add_patch(Circle((hx, hy), hr, facecolor=hcol, edgecolor="#544442",
                            linewidth=0.5, alpha=0.94, zorder=6))
        # 高光点
        ax.add_patch(Circle((hx - hr * 0.28, hy + hr * 0.30), hr * 0.26, facecolor="#FFFFFF",
                            edgecolor="none", alpha=0.62, zorder=7))

    # 小型辅助关键点
    aux = [(-0.11, 0.16, 0.025), (0.11, 0.16, 0.025), (-0.21, -0.24, 0.027), (0.21, -0.24, 0.027)]
    for ax_x, ax_y, ar in aux:
        ax.add_patch(Circle((ax_x, ax_y), ar, facecolor=colors["node_gold"], edgecolor="#55555A",
                            linewidth=0.35, alpha=0.85, zorder=5))

    # 有向连接箭头
    if arrow_mode == "pos_low":
        # 下右 -> 中右 (金黄正向增强)
        arr = FancyArrowPatch(
            (0.17, -0.46), (0.36, -0.10),
            arrowstyle="-|>,head_length=6.2,head_width=3.6",
            color=colors["arrow_pos"], linewidth=2.3, zorder=8,
        )
        ax.add_patch(arr)
    elif arrow_mode == "pos_high":
        # 下右 -> 上右 (金黄正向增强)
        arr = FancyArrowPatch(
            (0.16, -0.46), (0.30, 0.39),
            arrowstyle="-|>,head_length=6.2,head_width=3.6",
            color=colors["arrow_pos"], linewidth=2.3, zorder=8,
        )
        ax.add_patch(arr)
    elif arrow_mode == "neg":
        # 上右 -> 中右 (洋红负向减弱)
        arr = FancyArrowPatch(
            (0.32, 0.39), (0.38, 0.07),
            arrowstyle="-|>,head_length=6.2,head_width=3.6",
            color=colors["arrow_neg"], linewidth=2.3, zorder=8,
        )
        ax.add_patch(arr)


def build_figure(out_png: Path):
    colors = _resolve_colors()

    # 原图 1948 x 1594, ar = 1.222
    fig = plt.figure(figsize=(12.22, 10.0), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # 1. 顶部面板：UpSet 集合规模水平条形图 + 8×13 交集矩阵点阵
    # ------------------------------------------------------------------
    row_labels = [
        "指标A_全局",
        "指标B_次级",
        "指标C_复合",
        "指标D_存在",
        "指标E_错配",
        "多模态耦合",
        "指标F_过渡",
        "单一基态",
    ]
    set_sizes = [20, 17, 17, 14, 12, 11, 6, 2]
    n_rows = len(row_labels)

    # 8×13 交集矩阵 (1=实心激活, 0=空心灰圆)
    upset_mat = np.array([
        [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],  # 指标A_全局 (N=20)
        [1, 0, 1, 1, 1, 1, 0, 1, 1, 1, 1, 0, 0],  # 指标B_次级 (N=17)
        [1, 1, 1, 1, 1, 0, 0, 0, 1, 1, 1, 1, 1],  # 指标C_复合 (N=17)
        [1, 1, 1, 1, 0, 0, 1, 0, 1, 1, 0, 0, 0],  # 指标D_存在 (N=14)
        [1, 0, 1, 1, 0, 1, 0, 0, 0, 1, 0, 0, 0],  # 指标E_错配 (N=12)
        [0, 1, 1, 1, 1, 0, 0, 1, 1, 0, 1, 0, 0],  # 多模态耦合 (N=11)
        [0, 1, 0, 0, 0, 0, 0, 1, 0, 1, 0, 1, 0],  # 指标F_过渡 (N=6)
        [0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0],  # 单一基态 (N=2)
    ])
    n_cols = upset_mat.shape[1]

    # 左侧条形图轴 (向右对齐0，向左延伸到20)
    ax_bar = fig.add_axes([0.042, 0.822, 0.145, 0.125])
    y_pos = np.arange(n_rows)[::-1]  # 顶部 row 0 -> y=7
    ax_bar.barh(y_pos, [20] * n_rows, height=0.80, color=colors["set_bg"], edgecolor="none", zorder=1)
    ax_bar.barh(y_pos, set_sizes, height=0.58, color=colors["set_bar"], edgecolor="none", zorder=2)
    ax_bar.set_xlim(21.2, -0.3)
    ax_bar.set_ylim(-0.6, n_rows - 0.4)
    ax_bar.set_xticks([20, 15, 10, 5, 0])
    ax_bar.set_xticklabels(["20", "15", "10", "5", "0"], fontsize=8.8, color="#222222")
    ax_bar.set_yticks([])
    ax_bar.tick_params(axis="x", length=0, pad=5)
    for sp in ax_bar.spines.values():
        sp.set_visible(False)
    ax_bar.set_xlabel("集合规模", fontsize=10.5, labelpad=6, color="#111111")

    # 中右部 UpSet 点阵轴（含行标签左移与右侧 N = xx）
    ax_mat = fig.add_axes([0.285, 0.822, 0.635, 0.125])
    ax_mat.set_xlim(-0.55, n_cols - 0.45)
    ax_mat.set_ylim(-0.58, n_rows - 0.42)
    ax_mat.axis("off")

    for r in range(n_rows):
        yr = y_pos[r]
        # 行色带背景（与原图极浅柔彩一致）
        ax_mat.add_patch(Rectangle(
            (-0.50, yr - 0.46), n_cols - 0.0, 0.92,
            facecolor=colors["stripes"][r], edgecolor="none", zorder=0,
        ))
        # 左侧行名 (紧贴矩阵左外侧，右对齐)
        ax_mat.text(
            -0.68, yr, row_labels[r],
            ha="right", va="center", fontsize=9.2, color="#222222",
            clip_on=False,
        )
        # 右侧 N = xx
        ax_mat.text(
            n_cols - 0.30, yr, f"$N = {set_sizes[r]}$",
            ha="left", va="center", fontsize=9.2, color="#111111",
            clip_on=False,
        )

    # 先画每列的竖向连线（连接最上与最下激活点）
    for c in range(n_cols):
        active_rows = np.where(upset_mat[:, c] == 1)[0]
        if len(active_rows) >= 2:
            y_top = y_pos[active_rows[0]]
            y_bot = y_pos[active_rows[-1]]
            ax_mat.plot([c, c], [y_bot, y_top], color=colors["dot_active"], linewidth=1.45, zorder=2)

    # 再画全部点阵 (注意在figure物理尺寸中维持正圆，用 scatter 按 points 尺寸绘制)
    for c in range(n_cols):
        for r in range(n_rows):
            yr = y_pos[r]
            if upset_mat[r, c] == 1:
                ax_mat.scatter(
                    [c], [yr], s=58, facecolor=colors["dot_active"],
                    edgecolor="#14161D", linewidths=0.55, zorder=3,
                )
            else:
                ax_mat.scatter(
                    [c], [yr], s=54, facecolor=colors["dot_inactive"],
                    edgecolor=colors["dot_edge"], linewidths=0.55, alpha=0.88, zorder=3,
                )

    # ------------------------------------------------------------------
    # 2. 面板标签 b 与 c
    # ------------------------------------------------------------------
    fig.text(0.032, 0.742, "b", fontsize=14.5, fontweight="bold", color="#111111")
    fig.text(0.644, 0.788, "c", fontsize=14.5, fontweight="bold", color="#111111")

    # ------------------------------------------------------------------
    # 3. 左下面板 b：3 组双叶拓扑网络 + 回归散点图
    # ------------------------------------------------------------------
    row_specs = [
        {
            "y0": 0.578, "h": 0.168,
            "arrow": "pos_low",
            "title": "正向增强",
            "ylabel": "通道 R-I",
            "xlabel": "指标C_复合",
            "stat_line1": r"$P = 0.003$, $p_{\mathrm{FDR}} = 0.015$,",
            "stat_line2": r"$t = 3.7$; $r = 0.44$",
            "pt_color": colors["pt_pos"],
            "yticks": [0, 1, 2, 3, 4, 5],
            "ylim": (-0.20, 5.30),
            "xlim": (-0.42, 8.85),
            "line_x": np.array([0.0, 8.05]),
            "line_y": np.array([0.52, 3.25]),
            "pts": np.array([
                [0.04, 1.72], [0.04, 0.18], [0.82, 1.38], [1.14, 1.22],
                [1.30, 0.74], [1.86, 0.76], [2.60, 1.68], [2.75, 0.18],
                [3.06, 2.38], [3.10, 1.35], [3.20, 0.62], [3.60, 1.05],
                [4.62, 1.48], [4.76, 4.92], [5.05, 1.10], [5.15, 1.85],
                [5.80, 2.15], [8.26, 2.82], [8.35, 3.55],
            ]),
            "stat_pos": (0.99, 0.99),
        },
        {
            "y0": 0.326, "h": 0.168,
            "arrow": "pos_high",
            "title": "",
            "ylabel": "通道 R-P",
            "xlabel": "指标C_复合",
            "stat_line1": r"$P = 0.005$, $p_{\mathrm{FDR}} = 0.015$,",
            "stat_line2": r"$t = 2.4$; $r = 0.61$",
            "pt_color": colors["pt_pos"],
            "yticks": [0, 1, 2, 3, 4],
            "ylim": (-0.15, 4.95),
            "xlim": (-0.42, 8.75),
            "line_x": np.array([0.0, 8.05]),
            "line_y": np.array([0.58, 2.55]),
            "pts": np.array([
                [0.00, 1.92], [0.06, 0.22], [0.16, 0.88], [0.70, 0.74],
                [0.80, 0.70], [0.96, 0.42], [1.30, 0.72], [2.78, 1.12],
                [2.82, 1.22], [3.00, 1.94], [3.05, 0.68], [3.28, 1.20],
                [3.95, 0.96], [4.85, 1.65], [4.92, 1.28], [5.20, 2.34],
                [5.24, 1.40], [6.40, 2.20], [7.85, 1.15], [8.35, 4.66],
            ]),
            "stat_pos": (0.98, 0.86),
        },
        {
            "y0": 0.075, "h": 0.168,
            "arrow": "neg",
            "title": "负向减弱",
            "ylabel": "通道 P-I",
            "xlabel": "指标C_复合",
            "stat_line1": r"$P = 0.04$, $p_{\mathrm{FDR}} = 0.05$,",
            "stat_line2": r"$t = -2.15$; $r = -0.45$",
            "pt_color": colors["pt_neg"],
            "yticks": [0, 1, 2],
            "ylim": (-0.52, 2.55),
            "xlim": (-0.78, 8.55),
            "line_x": np.array([0.0, 8.02]),
            "line_y": np.array([1.48, -0.18]),
            "pts": np.array([
                [-0.38, 0.82], [0.00, 2.32], [0.22, 0.90], [0.90, 1.66],
                [0.92, 0.10], [0.96, 1.50], [1.80, 0.12], [2.72, 0.98],
                [2.75, 0.02], [2.80, 0.96], [3.08, 1.30], [3.12, -0.10],
                [3.35, -0.36], [3.80, -0.20], [4.88, 1.28], [4.98, 1.26],
                [5.02, -0.36], [5.18, 0.85], [5.92, 1.42], [7.60, -0.20],
                [7.95, -0.32],
            ]),
            "stat_pos": (0.99, 0.97),
        },
    ]

    for spec in row_specs:
        # 左侧双叶拓扑网络示意
        ax_topo = fig.add_axes([0.068, spec["y0"] - 0.022, 0.148, spec["h"] + 0.044])
        _draw_dual_manifold(ax_topo, arrow_mode=spec["arrow"], colors=colors)

        # 右侧散点回归图
        ax_sc = fig.add_axes([0.258, spec["y0"], 0.362, spec["h"]])
        pts = spec["pts"]

        # 虚线拟合线
        ax_sc.plot(
            spec["line_x"], spec["line_y"],
            linestyle=(0, (4.2, 2.8)), color=colors["reg_line"],
            linewidth=2.8, zorder=2,
        )
        # 散点
        ax_sc.scatter(
            pts[:, 0], pts[:, 1],
            s=36, facecolor=spec["pt_color"], edgecolor="#181818",
            linewidths=0.95, zorder=3,
        )

        ax_sc.set_xlim(*spec["xlim"])
        ax_sc.set_ylim(*spec["ylim"])
        ax_sc.set_xticks([0, 2, 4, 6, 8])
        ax_sc.set_yticks(spec["yticks"])
        ax_sc.tick_params(axis="both", labelsize=9.2, colors="#222222", length=4.2, width=0.8)
        ax_sc.spines["top"].set_visible(False)
        ax_sc.spines["right"].set_visible(False)
        ax_sc.spines["left"].set_linewidth(0.8)
        ax_sc.spines["bottom"].set_linewidth(0.8)
        ax_sc.spines["left"].set_color("#222222")
        ax_sc.spines["bottom"].set_color("#222222")

        ax_sc.set_ylabel(spec["ylabel"], fontsize=10.2, color="#111111", labelpad=5)
        ax_sc.set_xlabel(spec["xlabel"], fontsize=10.2, color="#111111", labelpad=4)

        if spec["title"]:
            ax_sc.text(
                0.08, 1.01, spec["title"],
                transform=ax_sc.transAxes,
                ha="left", va="bottom", fontsize=10.8, color="#111111",
            )

        sx, sy = spec["stat_pos"]
        ax_sc.text(
            sx, sy, spec["stat_line1"] + "\n" + spec["stat_line2"],
            transform=ax_sc.transAxes,
            ha="right", va="top", fontsize=9.5, color="#111111",
            linespacing=1.35,
            zorder=5,
        )

    # ------------------------------------------------------------------
    # 4. 右下面板 c：五列双状态堆叠比例柱状图 (深藏蓝 / 冰蓝)
    # ------------------------------------------------------------------
    ax_stk = fig.add_axes([0.675, 0.068, 0.242, 0.718])
    ax_stk.set_xlim(0.0, 1.0)
    ax_stk.set_ylim(0.0, 1.0)
    ax_stk.axis("off")

    # (x0, width, dark_h, gap_h, light_h)  —— 直接映射探针精准比例
    bars_spec = [
        (0.008, 0.180, 0.778, 0.022, 0.190),  # 第 1 列: 否 ~79%, 是 ~21%
        (0.209, 0.180, 0.000, 0.020, 0.970),  # 第 2 列: 否 0% (虚线底), 是 100%
        (0.410, 0.180, 0.632, 0.022, 0.336),  # 第 3 列: 否 ~65%, 是 ~35%
        (0.611, 0.180, 0.924, 0.006, 0.060),  # 第 4 列: 否 ~94%, 是 ~6%
        (0.812, 0.180, 0.680, 0.022, 0.288),  # 第 5 列: 否 ~70%, 是 ~30%
    ]

    edge_c = "#1A1A1A"
    for bx, bw, dh, gh, lh in bars_spec:
        y_base = 0.005
        if dh > 0:
            ax_stk.add_patch(Rectangle(
                (bx, y_base), bw, dh,
                facecolor=colors["bar_dark"], edgecolor=edge_c, linewidth=1.15, zorder=2,
            ))
            y_light = y_base + dh + gh
        else:
            # 第 2 列底部 0% 虚线指示
            ax_stk.plot(
                [bx + 0.006, bx + bw - 0.006], [y_base, y_base],
                color=edge_c, linewidth=1.35, linestyle=(0, (4.5, 2.8)), zorder=2,
            )
            y_light = y_base + gh

        ax_stk.add_patch(Rectangle(
            (bx, y_light), bw, lh,
            facecolor=colors["bar_light"], edgecolor=edge_c, linewidth=1.15, zorder=2,
        ))

    # 右侧悬浮图例 ("是" / "否")，严格对齐上下色块重心
    ax_stk.add_patch(Rectangle(
        (1.032, 0.840), 0.056, 0.023,
        facecolor=colors["bar_light"], edgecolor="none", clip_on=False, zorder=3,
    ))
    ax_stk.text(
        1.108, 0.8515, "是",
        ha="left", va="center", fontsize=10.5, color="#111111", clip_on=False,
    )

    ax_stk.add_patch(Rectangle(
        (1.032, 0.302), 0.056, 0.023,
        facecolor=colors["bar_dark"], edgecolor="none", clip_on=False, zorder=3,
    ))
    ax_stk.text(
        1.108, 0.3135, "否",
        ha="left", va="center", fontsize=10.5, color="#111111", clip_on=False,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
