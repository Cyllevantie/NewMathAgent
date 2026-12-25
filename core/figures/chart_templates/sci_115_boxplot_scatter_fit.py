import os
import sys
from pathlib import Path
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec

# 兼容导入 NewMathAgent 调色板工具
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette

# 中文字体与学术排版规范
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["mathtext.default"] = "regular"


def resolve_colors():
    """默认 100% 忠实原图配色；当设置 NMA_FIG_PALETTE 或 NMA_FIG_CUSTOM_COLORS 时实时切换。"""
    default_6 = [
        "#2E74A8",  # θ  钢蓝
        "#DC7E2C",  # α  琥珀橙
        "#367C36",  # β1 森林绿（主色）
        "#C43E3F",  # β2 砖红
        "#8B67A8",  # Lγ 柔和紫
        "#68504A",  # Hγ 深灰棕（主色）
    ]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * ((6 // max(len(pal), 1)) + 1))[:6]
        return pal[:6], pal[0]
    return default_6, "#5B9AC4"


def gen_exact_box_sample(rng, n, q25, med, q75, whisker_top, top_max, extra_top=None):
    """生成严格命中目标 Q1 / Median / Q3 / 上须顶 / 离群点分布的高仿真样本。"""
    # 严格以全样本 n 划分四等分，确保 boxplot 计算的 Q1 / Med / Q3 / upper whisker 精准贴合原图
    q1_n = n // 4
    q2_n = n // 4
    q3_n = n // 4
    q4_n = n - (q1_n + q2_n + q3_n)

    # 下半箱与下须
    lo_min = max(0.0002, q25 * 0.02)
    s1 = rng.uniform(lo_min, q25, size=q1_n)
    s1[-1] = q25
    s2 = rng.uniform(q25, med, size=q2_n)
    s2[0] = q25
    s2[-1] = med
    s3 = rng.uniform(med, q75, size=q3_n)
    s3[0] = med
    s3[-1] = q75

    # 上须与离群点（严格区分 whisker_top 以下的须内点与以上长尾点）
    n_out = max(3, int(round(q4_n * 0.36))) if top_max > whisker_top * 1.04 else 0
    if extra_top:
        n_out = max(n_out, len(extra_top))
    n_in = max(2, q4_n - n_out)

    u_in = rng.beta(1.05, 1.85, size=n_in)
    s4_in = q75 + (whisker_top - q75) * u_in
    s4_in[-1] = whisker_top

    parts = [s1, s2, s3, s4_in]
    if n_out > 0:
        u_out = rng.beta(0.82, 2.0, size=n_out)
        s4_out = whisker_top * 1.015 + (top_max - whisker_top * 1.015) * u_out
        if extra_top:
            s4_out = np.sort(s4_out)
            s4_out[-len(extra_top):] = np.array(extra_top)
        parts.append(s4_out)

    vals = np.concatenate(parts)
    rng.shuffle(vals)
    return vals


def draw_box_jitter(ax, data_list, colors, box_width=0.70, jitter_scale=0.095,
                    dot_size=11.0, dot_alpha=0.58, edge_lw=0.52, box_lw=2.0,
                    cap_ratio=0.52, rng=None):
    """绘制箱线图 + 窄带抖动散点（原图经典高密度学术样式）。"""
    if rng is None:
        rng = np.random.default_rng(42)

    positions = np.arange(len(data_list))
    bp = ax.boxplot(
        data_list,
        positions=positions,
        widths=box_width,
        patch_artist=True,
        showfliers=False,
        whis=1.5,
        zorder=2,
        medianprops=dict(color="#2c2c2c", linewidth=box_lw),
        whiskerprops=dict(color="#363636", linewidth=box_lw * 0.85),
        capprops=dict(color="#363636", linewidth=box_lw * 0.92),
        boxprops=dict(edgecolor="#363636", linewidth=box_lw),
    )

    for patch, col in zip(bp["boxes"], colors):
        patch.set_facecolor(col)
        patch.set_alpha(0.96)

    half_cap = box_width * cap_ratio * 0.5
    for i, cap in enumerate(bp["caps"]):
        pos = positions[i // 2]
        cap.set_xdata([pos - half_cap, pos + half_cap])

    for pos, vals, col in zip(positions, data_list, colors):
        norm = vals / (np.max(vals) + 1e-9)
        spread = jitter_scale * (1.22 - 0.58 * norm)
        xj = pos + rng.uniform(-1.0, 1.0, size=len(vals)) * spread
        ax.scatter(
            xj,
            vals,
            s=dot_size,
            color=col,
            alpha=dot_alpha,
            edgecolors="#0b0b0b",
            linewidths=edge_lw,
            zorder=3,
            rasterized=False,
        )


def draw_bracket(ax, x1, x2, y, h, text, fontsize=11.0, lw=0.85, text_pad=0.001):
    """绘制顶部显著性星号/P值横线括号。"""
    ax.plot([x1, x1, x2, x2], [y - h, y, y, y - h], color="#222222", linewidth=lw, clip_on=False)
    ax.text(
        (x1 + x2) / 2.0,
        y + text_pad,
        text,
        ha="center",
        va="bottom",
        fontsize=fontsize,
        color="#181818",
        linespacing=1.20,
    )


def style_axes(ax, yticks, yticklabels, ylim, xlabels):
    """统一学术无上右边框样式。"""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#2e2e2e")
    ax.spines["bottom"].set_color("#2e2e2e")
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)

    ax.set_ylim(ylim)
    ax.set_yticks(yticks)
    ax.set_yticklabels(yticklabels, fontsize=10.2, color="#222222")
    ax.set_xticks(np.arange(len(xlabels)))
    ax.set_xticklabels(xlabels, fontsize=12.5, color="#1a1a1a")
    ax.tick_params(axis="y", length=4.2, width=0.85, color="#2e2e2e", pad=4)
    ax.tick_params(axis="x", length=4.2, width=0.85, color="#2e2e2e", pad=5)
    ax.set_xlim(-0.56, len(xlabels) - 0.44)


def main():
    rng = np.random.default_rng(20250517)
    colors_6, title_blue = resolve_colors()

    # ========= 严格分位校准合成数据（1:1 匹配原图三面板四分位与散点密度） =========
    # 左面板 a：双组大样本对照（β1 vs Hγ）
    a_b1 = gen_exact_box_sample(
        rng, 320, q25=0.020, med=0.047, q75=0.094, whisker_top=0.195, top_max=0.268,
        extra_top=[0.244, 0.251, 0.262, 0.266, 0.268]
    )
    a_hg = gen_exact_box_sample(
        rng, 320, q25=0.017, med=0.042, q75=0.106, whisker_top=0.233, top_max=0.573,
        extra_top=[0.427, 0.483, 0.501, 0.511, 0.533, 0.573]
    )

    # 中面板 b：六频带/模态大样本对比（θ, α, β1, β2, Lγ, Hγ）
    b_th = gen_exact_box_sample(
        rng, 290, q25=0.0020, med=0.0054, q75=0.0108, whisker_top=0.023, top_max=0.112,
        extra_top=[0.060, 0.071, 0.085, 0.112]
    )
    b_al = gen_exact_box_sample(
        rng, 290, q25=0.0022, med=0.0062, q75=0.0135, whisker_top=0.028, top_max=0.132,
        extra_top=[0.090, 0.100, 0.102, 0.114, 0.132]
    )
    b_b1 = gen_exact_box_sample(
        rng, 290, q25=0.0040, med=0.0120, q75=0.0320, whisker_top=0.072, top_max=0.189,
        extra_top=[0.138, 0.150, 0.167, 0.178, 0.189]
    )
    b_b2 = gen_exact_box_sample(
        rng, 290, q25=0.0028, med=0.0080, q75=0.0190, whisker_top=0.043, top_max=0.165,
        extra_top=[0.134, 0.139, 0.152, 0.155, 0.165]
    )
    b_lg = gen_exact_box_sample(
        rng, 290, q25=0.0017, med=0.0044, q75=0.0100, whisker_top=0.022, top_max=0.083,
        extra_top=[0.056, 0.068, 0.070, 0.083]
    )
    b_hg = gen_exact_box_sample(
        rng, 290, q25=0.0027, med=0.0082, q75=0.0220, whisker_top=0.049, top_max=0.100,
        extra_top=[0.072, 0.088, 0.090, 0.091, 0.100]
    )

    # 右面板 c：双组精简样本高分辨对照（β1 vs Hγ）
    c_b1 = gen_exact_box_sample(
        rng, 56, q25=0.0085, med=0.0230, q75=0.0420, whisker_top=0.091, top_max=0.138,
        extra_top=[0.102, 0.121, 0.126, 0.137, 0.138]
    )
    c_hg = gen_exact_box_sample(
        rng, 56, q25=0.0042, med=0.0130, q75=0.0265, whisker_top=0.053, top_max=0.091,
        extra_top=[0.072, 0.082, 0.089, 0.091]
    )

    # ========= 创建三面板画布（精确匹配原图 1492×824, ar=1.811） =========
    fig = plt.figure(figsize=(10.2, 5.63), facecolor="#FFFFFF")
    gs = GridSpec(
        1, 3,
        width_ratios=[1.04, 2.96, 1.04],
        wspace=0.33,
        left=0.078,
        right=0.976,
        top=0.805,
        bottom=0.115,
    )

    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[0, 2])

    # --------- 面板 a ---------
    pair_colors = [colors_6[2], colors_6[5]]
    draw_box_jitter(
        ax_a, [a_b1, a_hg], pair_colors,
        box_width=0.72, jitter_scale=0.105, dot_size=11.0,
        dot_alpha=0.58, edge_lw=0.50, box_lw=2.1, cap_ratio=0.56, rng=rng
    )
    style_axes(
        ax_a,
        yticks=[0, 0.1, 0.2, 0.3, 0.4, 0.5],
        yticklabels=["0", "0.100", "0.200", "0.300", "0.400", "0.500"],
        ylim=(-0.006, 0.592),
        xlabels=[r"$\beta_1$", r"H$\gamma$"],
    )
    draw_bracket(ax_a, 0, 1, y=0.584, h=0.015, text="NS\n" + r"$\mathit{P} = 0.9620$",
                 fontsize=10.6, lw=0.85, text_pad=0.007)

    # --------- 面板 b ---------
    draw_box_jitter(
        ax_b, [b_th, b_al, b_b1, b_b2, b_lg, b_hg], colors_6,
        box_width=0.70, jitter_scale=0.095, dot_size=10.5,
        dot_alpha=0.58, edge_lw=0.50, box_lw=2.0, cap_ratio=0.55, rng=rng
    )
    style_axes(
        ax_b,
        yticks=[0, 0.05, 0.10, 0.15, 0.20],
        yticklabels=["0", "0.050", "0.100", "0.150", "0.200"],
        ylim=(-0.0025, 0.246),
        xlabels=[r"$\theta$", r"$\alpha$", r"$\beta_1$", r"$\beta_2$", r"L$\gamma$", r"H$\gamma$"],
    )
    ax_b.set_ylabel(r"基准回归模型 ($R^2$)", fontsize=11.8, color="#1f1f1f", labelpad=8)

    # 顶部淡蓝任务标题
    ax_b.text(
        0.58, 1.115, "多频带特征响应建模任务",
        transform=ax_b.transAxes,
        ha="center", va="bottom",
        fontsize=12.0, color=title_blue, fontweight="normal",
    )

    # 9 条阶梯显著性括号（1:1 复刻原图拓扑）
    hb = 0.0062
    draw_bracket(ax_b, 4.0, 5.0, y=0.171, h=hb, text="***", fontsize=12.2, lw=0.85, text_pad=-0.0004)
    draw_bracket(ax_b, 3.0, 5.0, y=0.185, h=hb, text="NS", fontsize=10.2, lw=0.85, text_pad=0.0014)

    draw_bracket(ax_b, 1.0, 1.92, y=0.197, h=hb, text="****", fontsize=12.2, lw=0.85, text_pad=-0.0004)
    draw_bracket(ax_b, 2.08, 3.0, y=0.197, h=hb, text="****", fontsize=12.2, lw=0.85, text_pad=-0.0004)

    draw_bracket(ax_b, 0.0, 1.92, y=0.211, h=hb, text="****", fontsize=12.2, lw=0.85, text_pad=-0.0004)
    draw_bracket(ax_b, 2.08, 4.0, y=0.211, h=hb, text="****", fontsize=12.2, lw=0.85, text_pad=-0.0004)

    draw_bracket(ax_b, 2.08, 5.0, y=0.223, h=hb, text="**", fontsize=12.2, lw=0.85, text_pad=-0.0004)
    draw_bracket(ax_b, 1.0, 5.0, y=0.236, h=hb, text="NS", fontsize=10.2, lw=0.85, text_pad=0.0012)
    draw_bracket(ax_b, 0.0, 5.0, y=0.249, h=hb, text="**", fontsize=12.2, lw=0.85, text_pad=-0.0004)

    # --------- 面板 c ---------
    draw_box_jitter(
        ax_c, [c_b1, c_hg], pair_colors,
        box_width=0.72, jitter_scale=0.105, dot_size=14.5,
        dot_alpha=0.58, edge_lw=0.60, box_lw=2.1, cap_ratio=0.56, rng=rng
    )
    style_axes(
        ax_c,
        yticks=[0, 0.02, 0.04, 0.06, 0.08, 0.10, 0.12, 0.14],
        yticklabels=["0", "0.020", "0.040", "0.060", "0.080", "0.100", "0.120", "0.140"],
        ylim=(-0.0015, 0.150),
        xlabels=[r"$\beta_1$", r"H$\gamma$"],
    )
    draw_bracket(ax_c, 0, 1, y=0.1478, h=0.0038, text="**\n" + r"$\mathit{P} = 0.0012$",
                 fontsize=10.6, lw=0.85, text_pad=0.0020)

    # ========= 子图面板编号（粗体小写 a / b / c，匹配原图左上定位） =========
    fig.text(0.014, 0.905, "a", fontsize=15.5, fontweight="bold", color="#111111", va="top")
    fig.text(0.236, 0.905, "b", fontsize=15.5, fontweight="bold", color="#111111", va="top")
    fig.text(0.766, 0.905, "c", fontsize=15.5, fontweight="bold", color="#111111", va="top")

    # 输出契约（不使用过度 tight 裁剪以严格守住原图 ar=1.811）
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    fig.savefig(out_path, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
