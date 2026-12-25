import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np

# 兼容导入 NewMathAgent 配色工具
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    get_palette = None


def _mix_color(c1: str, c2: str, ratio: float = 0.5) -> str:
    """将两种颜色按比例线性混合，返回 HEX。"""
    rgb1 = np.array(mcolors.to_rgb(c1))
    rgb2 = np.array(mcolors.to_rgb(c2))
    mixed = np.clip((1.0 - ratio) * rgb1 + ratio * rgb2, 0.0, 1.0)
    return mcolors.to_hex(mixed)


def _resolve_colors() -> dict:
    """默认 100% 忠实原图精确采样色；设置 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS 时实时切换。"""
    use_dynamic = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_dynamic and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) >= 4:
            main_c = pal[0]
            traj_c = pal[1]
            alt_c = pal[4] if len(pal) >= 5 else pal[2]
            return {
                "traj_base": _mix_color(traj_c, "#FFFFFF", 0.34),
                "traj_deep": _mix_color(traj_c, "#334155", 0.08),
                "main_line": main_c,
                "main_band": _mix_color(main_c, "#7D7679", 0.36),
                "alt_line": alt_c,
                "alt_band": _mix_color(alt_c, "#8E8782", 0.44),
                "ref_line": "#5B5B5B",
                "spine": "#2E2E2E",
                "text": "#1A1A1A",
            }

    # 原图精确采样主色：
    # ['#B5DBE7', '#D3E5EB', '#CB9598', '#E6F1F5', '#C95477', '#B0AAB1', '#C4C2C4', '#717070']
    return {
        "traj_base": "#B5DBE7",   # 冰蓝细轨迹主色
        "traj_deep": "#A2CFDE",   # 轻柔深一阶冰蓝（保持通透朦胧层次）
        "main_line": "#CA3366",   # 玫瑰洋红粗曲线（源自 #C95477）
        "main_band": "#BF7690",   # 柔和玫瑰灰紫置信带
        "alt_line": "#F09E63",    # 暖杏橙对比粗曲线（忠实原图底部图例线条）
        "alt_band": "#C4B5A5",    # 通透暖沙灰置信带
        "ref_line": "#5B5B5B",    # 零基线参考虚线
        "spine": "#303030",       # 边框线
        "text": "#1A1A1A",        # 正文与刻度文字
    }


def _generate_synthetic_trajectories(t: np.ndarray, seed: int = 202604):
    """合成多情景个体响应轨迹（整数步长折线），忠实复刻原图分布密度、漏斗骤降与稀疏离群尖峰。"""
    rng = np.random.default_rng(seed)
    n_t = len(t)
    trajs = []
    groups = []  # 0: core, 1: mid, 2: extreme

    # 1) 核心密集主群（340 条）：轻盈柔密冰蓝带，t=0 和 t=1 显著骤降
    n_core = 340
    core_base_profile = np.array([
        -0.4, -0.8, -0.5, -0.2, -0.1, 0.2, -0.3,
        -6.6, -11.4, -2.5, -0.4, 0.8, 0.2, 0.0, -0.2,
    ])
    core_std_profile = np.array([
        2.7, 2.8, 2.7, 2.5, 2.5, 2.6, 2.7,
        5.5, 7.2, 4.4, 3.5, 3.6, 3.1, 3.0, 3.0,
    ])
    for _ in range(n_core):
        eps = rng.normal(0.0, 1.0, size=n_t)
        ar = np.zeros(n_t)
        ar[0] = eps[0]
        rho = rng.uniform(0.18, 0.50)
        for k in range(1, n_t):
            ar[k] = rho * ar[k - 1] + np.sqrt(1.0 - rho**2) * eps[k]
        offset = rng.normal(0.0, 1.2)
        y = core_base_profile + core_std_profile * ar + offset
        if rng.random() < 0.34:
            y[7] -= rng.uniform(3.0, 9.5)
        if rng.random() < 0.40:
            y[8] -= rng.uniform(4.0, 12.5)
        if rng.random() < 0.14:
            y[11] += rng.uniform(3.0, 8.2)
        trajs.append(y)
        groups.append(0)

    # 2) 中等波动与局部下探轨迹（38 条）：轻盈稀疏的垂落细线
    n_mid = 38
    for _ in range(n_mid):
        y = rng.normal(-2.2, 4.1, size=n_t)
        n_dips = rng.integers(1, 3)
        dip_idxs = rng.choice(np.arange(0, 7), size=n_dips, replace=False)
        for idx in dip_idxs:
            y[idx] -= rng.uniform(9.0, 20.0)
        y[7] -= rng.uniform(9.0, 22.0)
        y[8] -= rng.uniform(10.0, 24.0)
        y[9] -= rng.uniform(3.5, 13.0)
        if rng.random() < 0.50:
            y[10] -= rng.uniform(3.0, 9.0)
        if rng.random() < 0.30:
            y[12] -= rng.uniform(3.5, 10.0)
        trajs.append(y)
        groups.append(1)

    # 3) 极端向下离群特征轨迹（8 条）：精确呼应原图稀疏长尾下垂视觉结构
    extreme_downs = [
        np.array([-26.0, -40.5, -39.5, -34.0, -26.5, -22.5, -15.5, -51.0, -48.0, -35.5, -34.8, -35.5, -38.0, -40.5, -47.0]),
        np.array([-21.5, -22.0, -36.5, -16.5, -10.0, -14.5, -29.0, -41.5, -28.0, -14.5, -12.0, -6.5, -13.0, -9.5, -11.0]),
        np.array([-19.5, -37.5, -20.0, -12.0, -25.0, -13.0, -16.5, -35.0, -37.5, -19.5, -16.5, -7.0, -11.0, -8.5, -7.5]),
        np.array([-18.5, -21.5, -21.0, -18.0, -21.5, -24.5, -28.0, -34.0, -32.0, -18.5, -9.0, -4.0, -8.0, -5.0, -4.0]),
        np.array([-12.5, -33.0, -15.0, -8.5, -12.0, -7.0, -13.0, -29.5, -36.0, -27.5, -11.0, -5.0, -4.0, -6.0, -5.0]),
        np.array([-10.0, -27.0, -25.0, -18.0, -15.0, -13.5, -16.0, -24.5, -31.5, -22.0, -11.5, -6.0, -9.5, -6.5, -8.0]),
        np.array([-20.5, -22.5, -17.0, -10.5, -14.5, -12.0, -23.0, -26.5, -29.0, -15.0, -10.5, -15.0, -13.5, -9.0, -10.5]),
        np.array([-14.0, -18.0, -11.5, -9.5, -6.5, -11.0, -19.5, -38.5, -25.0, -12.5, -7.5, -3.5, -15.5, -10.0, -7.0]),
    ]
    for arr in extreme_downs:
        trajs.append(arr)
        groups.append(2)

    # 4) 极端向上离群特征轨迹（6 条）：呼应原图上部稀疏上扬折线
    extreme_ups = [
        np.array([19.2, 19.6, 13.8, 7.2, 8.8, 10.6, 13.8, 15.8, 8.5, 9.8, 11.2, 13.5, 16.0, 20.1, 21.3]),
        np.array([14.2, 8.5, 7.8, 13.0, 9.0, 10.5, 9.2, 4.5, 13.0, 9.5, 16.0, 12.2, 10.0, 18.2, 19.8]),
        np.array([12.8, 7.5, 8.8, 4.0, 11.2, 7.8, 8.6, 6.2, 10.2, 10.8, 9.0, 23.2, 23.1, np.nan, np.nan]),
        np.array([8.5, 6.8, 5.2, 9.5, 6.4, 9.8, 8.1, 9.0, 7.5, 9.2, 14.0, 11.5, 13.8, 10.5, 9.6]),
        np.array([6.5, 5.5, 7.2, 4.8, 8.2, 6.0, 7.5, 10.2, 9.5, 11.0, 8.4, 22.8, 14.5, 11.0, 12.0]),
        np.array([11.0, 8.0, 6.0, 3.8, 5.2, 4.5, 6.8, 5.5, 7.8, 9.5, 11.8, 10.5, 9.0, 14.2, 16.5]),
    ]
    for arr in extreme_ups:
        trajs.append(arr)
        groups.append(2)

    return np.array(trajs, dtype=float), np.array(groups, dtype=int)


def main() -> None:
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans CJK SC",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["mathtext.fontset"] = "stix"

    colors = _resolve_colors()
    t = np.arange(-7, 8, dtype=float)
    trajs, groups = _generate_synthetic_trajectories(t, seed=202604)

    # 序列 B：玫瑰洋红主曲线（复合扰动情景均值）与 95% 置信区间
    main_mean = np.array([
        -1.1, -3.1, -1.9, -1.0, -1.2, -0.3, -0.7,
        -7.8, -16.3, -5.2, -1.9, 0.2, 0.9, 0.4, -0.5,
    ])
    main_low = np.array([
        -3.2, -5.2, -4.0, -3.0, -3.2, -2.3, -2.8,
        -11.9, -23.9, -9.8, -5.4, -2.3, -1.8, -2.3, -3.2,
    ])
    main_high = np.array([
        1.1, -0.8, 0.3, 1.0, 0.9, 1.7, 1.4,
        -3.5, -8.8, -0.8, 1.5, 2.6, 3.4, 3.0, 2.2,
    ])

    # 序列 A：暖杏橙对比曲线（单次极端扰动事件均值）与 95% 置信区间
    alt_mean = np.array([
        -1.2, -1.6, -1.2, -0.5, -0.2, -0.5, -1.2,
        -8.9, -5.6, -2.2, -0.6, 0.0, -1.0, -0.8, -0.4,
    ])
    alt_low = np.array([
        -3.2, -3.6, -3.1, -2.2, -1.9, -2.1, -3.2,
        -13.2, -9.9, -5.5, -3.8, -2.3, -3.9, -3.8, -3.5,
    ])
    alt_high = np.array([
        0.9, 0.6, 0.8, 1.2, 1.5, 1.3, 0.9,
        -4.5, -1.5, 1.4, 2.1, 2.2, 1.5, 1.7, 2.1,
    ])

    # 精确匹配原图 806x699 (纵横比 1.153)，保留典雅克制的出版级白边呼吸感
    fig = plt.figure(figsize=(6.45, 5.59), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.178, 0.245, 0.770, 0.625])
    ax.set_facecolor("#FFFFFF")

    # 1. 大量轻盈冰蓝个体细轨迹线（zorder=1）
    rng_style = np.random.default_rng(77)
    for i in range(trajs.shape[0]):
        y = trajs[i]
        grp = groups[i]
        if grp == 0:
            use_deep = rng_style.random() < 0.16
            c = colors["traj_deep"] if use_deep else colors["traj_base"]
            alpha = rng_style.uniform(0.28, 0.45)
            lw = 0.66
        elif grp == 1:
            c = colors["traj_base"]
            alpha = rng_style.uniform(0.32, 0.46)
            lw = 0.62
        else:
            c = colors["traj_deep"]
            alpha = rng_style.uniform(0.42, 0.54)
            lw = 0.72
        ax.plot(
            t,
            y,
            color=c,
            alpha=alpha,
            linewidth=lw,
            solid_capstyle="butt",
            solid_joinstyle="round",
            zorder=1,
        )

    # 2. 玫瑰红与暖杏橙置信区间阴影带（通透半透明叠合，zorder=2）
    ax.fill_between(
        t,
        main_low,
        main_high,
        color=colors["main_band"],
        alpha=0.50,
        linewidth=0,
        edgecolor="none",
        zorder=2.0,
    )
    ax.fill_between(
        t,
        alt_low,
        alt_high,
        color=colors["alt_band"],
        alpha=0.47,
        linewidth=0,
        edgecolor="none",
        zorder=2.1,
    )

    # 3. 零轴与冲击时刻参考虚线（zorder=3，位于粗线下方、细轨迹与阴影上方）
    ax.axhline(
        0,
        color=colors["ref_line"],
        linestyle=(0, (3.2, 2.5)),
        linewidth=1.35,
        zorder=3,
    )
    ax.axvline(
        0,
        color=colors["ref_line"],
        linestyle=(0, (3.2, 2.5)),
        linewidth=1.35,
        zorder=3,
    )

    # 4. 粗汇总曲线（zorder=4）
    (line_alt,) = ax.plot(
        t,
        alt_mean,
        color=colors["alt_line"],
        linewidth=2.15,
        solid_capstyle="round",
        solid_joinstyle="round",
        label="单次极端扰动事件均值",
        zorder=4.0,
    )
    (line_main,) = ax.plot(
        t,
        main_mean,
        color=colors["main_line"],
        linewidth=2.15,
        solid_capstyle="round",
        solid_joinstyle="round",
        label="复合扰动情景均值",
        zorder=4.1,
    )

    # 坐标轴范围与刻度
    ax.set_xlim(-7.0, 7.0)
    ax.set_ylim(-55.0, 33.5)
    ax.set_xticks([-4, 0, 4])
    ax.set_yticks([-50, -25, 0, 25])
    ax.set_xticklabels(["−4", "0", "4"], fontsize=12.0, color=colors["text"])
    ax.set_yticklabels(["−50", "−25", "0", "25"], fontsize=12.0, color=colors["text"])

    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=4.5,
        width=0.85,
        color=colors["spine"],
        pad=5.5,
    )

    # 四边细黑框线
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(0.80)
        spine.set_color(colors["spine"])

    # 中文化轴标签
    ax.set_xlabel("扰动响应周期（天）", fontsize=13.0, color=colors["text"], labelpad=10)
    ax.set_ylabel("相对基线偏离（%）", fontsize=13.0, color=colors["text"], labelpad=9)

    # 左上角面板序号（克制比例，留白舒适）
    fig.text(
        0.055,
        0.920,
        "d",
        fontsize=20.5,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="center",
    )

    # 底部单行极简无框图例（置于舒适呼吸区）
    fig.legend(
        handles=[line_alt, line_main],
        labels=["单次极端扰动事件均值", "复合扰动情景均值"],
        loc="lower center",
        bbox_to_anchor=(0.563, 0.068),
        ncol=2,
        frameon=False,
        fontsize=11.0,
        handlelength=2.1,
        handletextpad=0.6,
        columnspacing=1.7,
        labelcolor=colors["text"],
    )

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00026.png"
    )
    out_dir = Path(out_path).parent
    if str(out_dir):
        out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(
        out_path,
        dpi=240,
        bbox_inches="tight",
        pad_inches=0.22,
        facecolor="#FFFFFF",
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
