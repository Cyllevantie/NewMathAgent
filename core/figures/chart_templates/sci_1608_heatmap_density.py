"""
流式伪彩密度双门控图（中文脱敏 1:1 复刻模板，源自 d09163）。
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, Polygon
from matplotlib.path import Path as MplPath
from scipy.ndimage import gaussian_filter

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _biexp_transform(val: np.ndarray, cofactor: float = 180.0, vmin: float = -800.0, vmax: float = 350000.0) -> np.ndarray:
    """平滑双指数（arcsinh）坐标映射至 [0, 1]，还原典型检测仪坐标刻度分布。"""
    t = np.arcsinh(val / cofactor)
    t_min = np.arcsinh(vmin / cofactor)
    t_max = np.arcsinh(vmax / cofactor)
    return (t - t_min) / (t_max - t_min)


def _biexp_ticks(cofactor: float = 180.0, vmin: float = -800.0, vmax: float = 350000.0):
    """生成主刻度与次刻度（覆盖负过渡区、零点过渡带及对数数量级区间）。"""
    majors_val = np.array([-500.0, 0.0, 1e3, 1e4, 1e5])
    # 负区与零点附近过渡刻度，再衔接标准 10^2, 10^3, 10^4, 10^5 对数次刻度
    minors_list = [
        np.array([-700, -600, -400, -300, -200, -100]),
        np.arange(100, 1000, 100, dtype=float),
        np.arange(2000, 10000, 1000, dtype=float),
        np.arange(20000, 100000, 10000, dtype=float),
        np.array([200000.0, 300000.0]),
    ]
    minors_val = np.concatenate(minors_list)
    majors_pos = _biexp_transform(majors_val, cofactor, vmin, vmax)
    minors_pos = _biexp_transform(minors_val, cofactor, vmin, vmax)
    majors_pos = majors_pos[(majors_pos >= 0.0) & (majors_pos <= 1.0)]
    minors_pos = minors_pos[(minors_pos >= 0.0) & (minors_pos <= 1.0)]
    return majors_pos, minors_pos


def _sample_gaussian(rng: np.random.Generator, n: int, mean, cov) -> np.ndarray:
    return rng.multivariate_normal(mean=np.asarray(mean, dtype=float), cov=np.asarray(cov, dtype=float), size=n)


def _cov_from_std_angle(sx: float, sy: float, angle_deg: float) -> np.ndarray:
    theta = np.deg2rad(angle_deg)
    c, s = np.cos(theta), np.sin(theta)
    rot = np.array([[c, -s], [s, c]])
    diag = np.diag([sx * sx, sy * sy])
    return rot @ diag @ rot.T


def _generate_events(seed: int = 42):
    """合成具有双主簇群及稀疏离群背景的二维观测样本（单位化至 [0,1]^2 展示域）。"""
    rng = np.random.default_rng(seed)

    # 簇群 A（左上主门控区，占比精确约 48%）：紧凑椭圆核 + 右肩扩展 + 下沿微垂
    pop_a_parts = [
        # 高密核心（略向右上方倾斜，峰值呈金黄橙色）
        _sample_gaussian(rng, 6850, [0.312, 0.598], _cov_from_std_angle(0.036, 0.042, -22.0)),
        # 中密主体环绕层（加宽青绿-翠绿过渡光晕）
        _sample_gaussian(rng, 6350, [0.335, 0.592], _cov_from_std_angle(0.066, 0.070, -16.0)),
        # 上部与左上饱满弧顶
        _sample_gaussian(rng, 1800, [0.355, 0.672], _cov_from_std_angle(0.085, 0.040, 6.0)),
        # 右肩延伸区（靠近门控右侧边界）
        _sample_gaussian(rng, 1950, [0.470, 0.652], _cov_from_std_angle(0.065, 0.046, -12.0)),
        # 左下垂叶与微缺口过渡
        _sample_gaussian(rng, 1250, [0.278, 0.452], _cov_from_std_angle(0.034, 0.048, -28.0)),
        # 下中过渡轮廓
        _sample_gaussian(rng, 700, [0.380, 0.495], _cov_from_std_angle(0.048, 0.034, 18.0)),
        # 簇群 A 右上极稀疏尾迹
        _sample_gaussian(rng, 85, [0.585, 0.695], _cov_from_std_angle(0.095, 0.082, 8.0)),
    ]
    pop_a = np.vstack(pop_a_parts)

    # 簇群 B（右下主门控区，占比精确约 51%）：水平扁平高密赤红脊 + 左端小肩峰 + 实心山峰羽翼
    pop_b_parts = [
        # 极高密扁平核心（形成鲜明水平红橙核）
        _sample_gaussian(rng, 6150, [0.625, 0.132], _cov_from_std_angle(0.072, 0.0112, 0.5)),
        # 水平基底主带（向左右延展）
        _sample_gaussian(rng, 5450, [0.595, 0.135], _cov_from_std_angle(0.114, 0.022, 0.0)),
        # 右侧基底收束
        _sample_gaussian(rng, 1750, [0.785, 0.145], _cov_from_std_angle(0.046, 0.025, 4.0)),
        # 左侧零点过渡堆积及小隆起
        _sample_gaussian(rng, 560, [0.312, 0.142], _cov_from_std_angle(0.036, 0.022, -6.0)),
        _sample_gaussian(rng, 210, [0.272, 0.175], _cov_from_std_angle(0.020, 0.019, -18.0)),
        # 实心山峰状上扬羽翼（填充右中部，杜绝空洞；顶峰留出右上 51% 标注空间）
        _sample_gaussian(rng, 1650, [0.580, 0.255], _cov_from_std_angle(0.095, 0.056, 20.0)),
        _sample_gaussian(rng, 1450, [0.725, 0.255], _cov_from_std_angle(0.068, 0.055, -5.0)),
        _sample_gaussian(rng, 1250, [0.665, 0.345], _cov_from_std_angle(0.082, 0.052, 10.0)),
        _sample_gaussian(rng, 720, [0.705, 0.415], _cov_from_std_angle(0.054, 0.036, -10.0)),
        _sample_gaussian(rng, 540, [0.580, 0.335], _cov_from_std_angle(0.052, 0.036, 26.0)),
        _sample_gaussian(rng, 560, [0.790, 0.245], _cov_from_std_angle(0.044, 0.054, -4.0)),
    ]
    pop_b = np.vstack(pop_b_parts)

    # 门控间及外周极稀疏单点背景（约 1%，清爽克制）
    bg_parts = [
        _sample_gaussian(rng, 65, [0.335, 0.265], _cov_from_std_angle(0.055, 0.038, 10.0)),
        _sample_gaussian(rng, 45, [0.660, 0.565], _cov_from_std_angle(0.105, 0.068, 18.0)),
        _sample_gaussian(rng, 35, [0.460, 0.420], _cov_from_std_angle(0.068, 0.038, 26.0)),
        rng.uniform(low=[0.22, 0.12], high=[0.86, 0.86], size=(30, 2)),
    ]
    bg = np.vstack(bg_parts)

    pts = np.vstack([pop_a, pop_b, bg])
    pts[:, 0] = np.clip(pts[:, 0], 0.03, 0.96)
    pts[:, 1] = np.clip(pts[:, 1], 0.06, 0.95)
    return pts


def _build_colormap_and_label_colors():
    """默认还原原图经典伪彩渐变；检测到换色环境变量时自动切换至目标色板/色图。"""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    has_pal = bool(pal_env or custom_env)

    if cmap_env:
        base = plt.get_cmap(cmap_env)
        stops = base(np.linspace(0.12, 0.98, 256))
        cmap = LinearSegmentedColormap.from_list("nma_env_cmap", stops)
        c_left = base(0.45)
        c_right = base(0.85)
    elif has_pal:
        pal = get_palette("auto")
        if len(pal) >= 4:
            cmap = LinearSegmentedColormap.from_list("nma_env_pal", pal[: min(len(pal), 6)])
        elif len(pal) >= 2:
            cmap = LinearSegmentedColormap.from_list("nma_env_pal", [pal[0], pal[1]])
        else:
            cmap = plt.get_cmap("viridis")
        c_left = pal[0]
        c_right = pal[1] if len(pal) > 1 else pal[0]
    else:
        # 严格贴合参考图 swatches（#1A50A2 → #018FC2 → #16AE69 → #E6A224 → 橙红峰核）
        colors = [
            (0.00, "#1A50A2"),
            (0.18, "#1564B2"),
            (0.32, "#018FC2"),
            (0.47, "#16AE69"),
            (0.60, "#4EC44A"),
            (0.71, "#F1D41E"),
            (0.81, "#E6A224"),
            (0.90, "#F06019"),
            (1.00, "#E3241B"),
        ]
        cmap = LinearSegmentedColormap.from_list("flow_pseudocolor", colors, N=512)
        c_left = "#1A9E49"
        c_right = "#1A4798"

    cmap.set_bad((1.0, 1.0, 1.0, 0.0))
    return cmap, c_left, c_right


def _make_figure():
    fig = plt.figure(figsize=(5.84, 6.39), dpi=240, facecolor="#FFFFFF")
    # 保持绘图区近似正方形，留足左/下/上文字空间以严格匹配 584x639 (AR=0.914)
    ax = fig.add_axes([0.175, 0.165, 0.755, 0.700])
    ax.set_facecolor("#FFFFFF")

    # 双门控多边形顶点（严格对齐原图几何形态与中间白缝）
    gate_a_verts = np.array([
        [0.062, 0.878],
        [0.918, 0.900],
        [0.918, 0.722],
        [0.888, 0.715],
        [0.358, 0.340],
        [0.062, 0.340],
    ])
    gate_b_verts = np.array([
        [0.350, 0.030],
        [0.350, 0.296],
        [0.930, 0.692],
        [0.970, 0.692],
        [0.970, 0.030],
    ])

    pts = _generate_events(seed=42)

    # 统计实际落入双门控的占比，确认接近 48% 与 51%
    pct_a = int(round(100.0 * MplPath(gate_a_verts).contains_points(pts).mean()))
    pct_b = int(round(100.0 * MplPath(gate_b_verts).contains_points(pts).mean()))

    # 二维直方图 + 多尺度高斯核平滑，生成连续伪彩密度场
    bins = 320
    H, _, _ = np.histogram2d(pts[:, 0], pts[:, 1], bins=bins, range=[[0.0, 1.0], [0.0, 1.0]])
    H_s = gaussian_filter(H.T, sigma=3.5)
    D = H_s / (H_s.max() + 1e-12)

    # 轻微幂律压缩，让次高峰（簇群 A）呈丰满绿-黄-橙核，主高峰（簇群 B 水平核）达到赤红区
    D_vis = np.power(np.clip(D, 0.0, 1.0), 0.46)

    # 仅将极低密度阈值以下的点做稀疏抽样，以干净锐利的黑色单点形式绘于外缘
    ix = np.clip((pts[:, 0] * (bins - 1)).astype(int), 0, bins - 1)
    iy = np.clip((pts[:, 1] * (bins - 1)).astype(int), 0, bins - 1)
    local_d = D_vis[iy, ix]
    sparse_idx = np.flatnonzero(local_d < 0.145)
    keep_rng = np.random.default_rng(123)
    if sparse_idx.size > 0:
        sparse_idx = keep_rng.choice(sparse_idx, size=max(1, int(sparse_idx.size * 0.34)), replace=False)
    ax.scatter(
        pts[sparse_idx, 0],
        pts[sparse_idx, 1],
        s=1.1,
        c="#242424",
        marker=".",
        linewidths=0,
        alpha=0.80,
        zorder=1,
        rasterized=True,
    )

    # 阈值裁切低于 0.105 的背景区域为透明，保留洁白底色
    thresh = 0.105
    D_plot = np.where(D_vis >= thresh, (D_vis - thresh) / (1.0 - thresh), np.nan)
    cmap, c_left, c_right = _build_colormap_and_label_colors()
    ax.imshow(
        D_plot,
        origin="lower",
        extent=[0.0, 1.0, 0.0, 1.0],
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
        zorder=2,
    )

    # 绘制双门控折线边框
    gate_style = dict(closed=True, facecolor="none", edgecolor="#303030", linewidth=1.65, joinstyle="miter", zorder=4)
    ax.add_patch(Polygon(gate_a_verts, **gate_style))
    ax.add_patch(Polygon(gate_b_verts, **gate_style))

    # 门控占比标注（严格位于门控内部留白角，零接触门控线与密度云）
    ax.text(
        0.090,
        0.792,
        f"{pct_a}%",
        color=c_left,
        fontsize=21.5,
        fontweight="bold",
        ha="left",
        va="center",
        zorder=5,
    )
    ax.text(
        0.865,
        0.520,
        f"{pct_b}%",
        color=c_right,
        fontsize=21.5,
        fontweight="bold",
        ha="center",
        va="center",
        zorder=5,
    )

    # 设置双指数坐标刻度（精确对齐零点过渡密集带与对数区间）
    majors_x, minors_x = _biexp_ticks(cofactor=400.0, vmin=-1800.0, vmax=500000.0)
    majors_y, minors_y = _biexp_ticks(cofactor=450.0, vmin=-1000.0, vmax=600000.0)
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xticks(majors_x)
    ax.set_xticks(minors_x, minor=True)
    ax.set_yticks(majors_y)
    ax.set_yticks(minors_y, minor=True)
    ax.set_xticklabels([])
    ax.set_yticklabels([])

    ax.tick_params(axis="both", which="major", direction="out", length=6.5, width=1.15, colors="#222222", top=False, right=False)
    ax.tick_params(axis="both", which="minor", direction="out", length=3.8, width=0.95, colors="#222222", top=False, right=False)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#222222")
        spine.set_linewidth(1.15)

    # 中文脱敏标题与坐标轴标签
    fig.text(
        0.552,
        0.905,
        "无干预对照组",
        fontsize=20.0,
        fontweight="normal",
        color="#222222",
        ha="center",
        va="center",
    )
    fig.text(
        0.552,
        0.092,
        "通道B响应强度（指标M2）",
        fontsize=18.5,
        fontweight="normal",
        color="#222222",
        ha="center",
        va="center",
    )
    fig.text(
        0.092,
        0.460,
        "通道A响应强度（指标M1）",
        fontsize=18.5,
        fontweight="normal",
        color="#222222",
        ha="center",
        va="center",
        rotation=90,
    )

    # 纵轴上方实心黑色向上指示箭头（矢量绘制，避免缺字风险）
    arrow = FancyArrowPatch(
        posA=(0.092, 0.720),
        posB=(0.092, 0.875),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=10.5,head_width=6.2",
        linewidth=2.3,
        color="#222222",
        mutation_scale=1.0,
        zorder=6,
    )
    fig.add_artist(arrow)

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = _make_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
