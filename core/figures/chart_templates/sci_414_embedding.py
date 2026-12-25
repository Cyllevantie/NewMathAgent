import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.lines import Line2D
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return 8 stacked-bar colors and 4 cluster colors (supporting theme recolor hooks)."""
    default_8 = [
        "#FA776E",  # 顶部珊瑚红 (簇群 A)
        "#CD9500",  # 琥珀金
        "#7CB000",  # 橄榄绿 (簇群 B1)
        "#00C06A",  # 翠绿
        "#00C1C5",  # 青色 (簇群 C)
        "#00A9FF",  # 天蓝
        "#C87CFF",  # 丁香紫 (簇群 B2)
        "#FF61CC",  # 玫粉
    ]
    pal_env = (os.environ.get("NMA_FIG_PALETTE") or "").strip()
    custom_env = (os.environ.get("NMA_FIG_CUSTOM_COLORS") or "").strip()
    cmap_env = (os.environ.get("NMA_FIG_CMAP") or "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 8:
            c8 = pal[:8]
        else:
            cmap = plt.get_cmap(cmap_env if cmap_env else "tab10")
            base = list(pal)
            while len(base) < 8:
                base.append(matplotlib.colors.to_hex(cmap(len(base) / 8.0)))
            c8 = base[:8]
        c4 = [c8[0], c8[2], c8[4], c8[6]]
        return c8, c4

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        c8 = [matplotlib.colors.to_hex(cmap(i / 7.0)) for i in range(8)]
        c4 = [c8[0], c8[2], c8[4], c8[6]]
        return c8, c4

    return default_8, [default_8[0], default_8[2], default_8[4], default_8[6]]


def _generate_manifold_data(seed=42):
    """Generate realistic interlocked 2D manifold embeddings for 4 stages and 4 clusters."""
    rng = np.random.default_rng(seed)

    def _sample_blob(n, mean, cov):
        return rng.multivariate_normal(mean, cov, size=n)

    def _sample_cluster_pool(cid, n_pool):
        pts = []
        if cid == 0:
            # 簇群 A (珊瑚红): 右侧大新月穹顶，向下收窄至 (2.2, -1.8)
            n1 = int(n_pool * 0.42)
            n2 = int(n_pool * 0.34)
            n3 = n_pool - n1 - n2
            pts.append(_sample_blob(n1, [4.8, 1.55], [[1.35, -0.25], [-0.25, 0.72]]))
            pts.append(_sample_blob(n2, [4.1, -0.05], [[1.15, 0.42], [0.42, 0.95]]))
            pts.append(_sample_blob(n3, [2.75, -1.25], [[0.45, 0.25], [0.25, 0.45]]))
        elif cid == 1:
            # 簇群 B1 (橄榄绿): 中上部斜置椭圆主团 + 左侧少量边缘点
            n1 = int(n_pool * 0.62)
            n2 = int(n_pool * 0.35)
            n3 = n_pool - n1 - n2
            pts.append(_sample_blob(n1, [0.35, 0.85], [[1.15, 0.45], [0.45, 0.95]]))
            pts.append(_sample_blob(n2, [-0.55, -0.25], [[0.95, 0.22], [0.22, 0.55]]))
            pts.append(_sample_blob(n3, [-3.4, 0.65], [[0.18, 0.08], [0.08, 0.14]]))
        elif cid == 2:
            # 簇群 C (青色): 左侧主团 + 左上饱满肩部 + 右下细尾
            n1 = int(n_pool * 0.56)
            n2 = int(n_pool * 0.30)
            n3 = n_pool - n1 - n2
            pts.append(_sample_blob(n1, [-5.35, -1.25], [[1.15, -0.22], [-0.22, 0.62]]))
            pts.append(_sample_blob(n2, [-6.35, 0.15], [[0.62, -0.05], [-0.05, 0.52]]))
            pts.append(_sample_blob(n3, [-3.45, -1.85], [[0.48, -0.18], [-0.18, 0.36]]))
        else:
            # 簇群 B2 (丁香紫): 底部弯曲口袋
            n1 = int(n_pool * 0.60)
            n2 = int(n_pool * 0.25)
            n3 = n_pool - n1 - n2
            pts.append(_sample_blob(n1, [-0.75, -2.55], [[0.95, -0.10], [-0.10, 0.38]]))
            pts.append(_sample_blob(n2, [0.85, -1.65], [[0.65, 0.22], [0.22, 0.32]]))
            pts.append(_sample_blob(n3, [-1.95, -1.75], [[0.45, -0.18], [-0.18, 0.28]]))
        arr = np.vstack(pts)
        # 温和边界裁剪，塑造紧凑有机外形
        arr[:, 0] = np.clip(arr[:, 0], -7.8, 7.3)
        arr[:, 1] = np.clip(arr[:, 1], -3.75, 3.35)
        return arr

    pools = [_sample_cluster_pool(i, 1200) for i in range(4)]

    # 通过平滑边界重分配形成真实 UMAP 邻接分界
    centers = np.array([
        [4.55, 0.55],   # A
        [0.05, 0.55],   # B1
        [-5.35, -0.95], # C
        [-0.35, -2.45], # B2
    ])
    all_pts = np.vstack(pools)
    raw_lbl = np.concatenate([np.full(len(p), i) for i, p in enumerate(pools)])

    # 软化边界: 计算到各中心的加权距离
    scales = np.array([
        [1.10, 1.35],
        [1.00, 1.05],
        [1.10, 1.15],
        [1.20, 0.72],
    ])
    d2 = np.zeros((len(all_pts), 4))
    for k in range(4):
        diff = (all_pts - centers[k]) / scales[k]
        d2[:, k] = (diff ** 2).sum(axis=1)
    # 轻微扰动保持局部混杂感
    d2 += rng.normal(0, 0.35, size=d2.shape)
    assigned = np.argmin(d2, axis=1)

    # 保留约 12% 原始指状/离群标签使轮廓与原图高度一致
    keep_raw = (
        ((raw_lbl == 1) & (all_pts[:, 0] < -2.6) & (all_pts[:, 1] > 0.2))
        | ((raw_lbl == 2) & (all_pts[:, 1] > -0.2) & (all_pts[:, 0] < -5.8))
        | ((raw_lbl == 0) & (all_pts[:, 0] > 2.3) & (all_pts[:, 1] > -1.8))
    )
    assigned[keep_raw] = raw_lbl[keep_raw]

    # 进一步剔除右上角与左上角多余方角，雕刻肾形包络
    mask_env = np.ones(len(all_pts), dtype=bool)
    x, y = all_pts[:, 0], all_pts[:, 1]
    # 右上圆角
    mask_env &= ~((x > 5.0) & (y > 1.8) & (((x - 5.0) / 2.2) ** 2 + ((y - 1.8) / 1.5) ** 2 > 1.0))
    # 右下削坡
    mask_env &= ~(y < 0.78 * x - 4.35)
    # 左上凹槽 (在 x in [-5.8, -2.5], y > 1.0)
    mask_env &= ~((x > -5.9) & (x < -2.1) & (y > 0.95 + 0.32 * (x + 2.1)))
    # 左下圆弧
    mask_env &= ~((x < -5.5) & (y < -1.8) & (((x + 5.5) / 2.0) ** 2 + ((y + 1.8) / 1.35) ** 2 > 1.0))
    # 底部圆弧
    mask_env &= ~(y < -3.65 + 0.08 * (x + 0.5) ** 2)
    # 左侧极外角
    mask_env &= ~(x < -7.75)
    # 右上远端外角
    mask_env &= ~(x > 7.25)

    all_pts = all_pts[mask_env]
    assigned = assigned[mask_env]

    # 为簇群 A/B1/C/B2 各期抽样数量 (匹配右上方折线图比例与原图密度)
    stage_counts = [
        [98, 2, 1, 5],       # 基线 (稀疏，珊瑚红沿右上外缘分布)
        [52, 215, 335, 72],  # 第5天 (高密，青色左团显著)
        [240, 192, 108, 118],# 第14天 (高密，四簇均衡)
        [278, 98, 9, 48],    # 第28天 (中密，珊瑚红占主导)
    ]

    stage_data = []
    for s_idx, counts in enumerate(stage_counts):
        s_pts, s_lbl = [], []
        for cid, cnt in enumerate(counts):
            cand = all_pts[assigned == cid]
            if s_idx == 0 and cid == 0:
                # 基线期珊瑚红偏向右上外缘弧带
                rim = cand[(cand[:, 0] > 2.8) & (cand[:, 1] > -1.3)]
                rim_w = np.exp(0.35 * rim[:, 1] + 0.25 * (rim[:, 0] - 4.0))
                rim_w /= rim_w.sum()
                pick = rng.choice(len(rim), size=min(cnt, len(rim)), replace=False, p=rim_w)
                chosen = rim[pick]
            elif s_idx == 0 and cid == 2:
                # 基线期单个青色边缘点
                edge = cand[cand[:, 0] < -6.7]
                chosen = edge[rng.choice(len(edge), size=cnt, replace=False)]
            elif s_idx == 0 and cid == 3:
                # 基线期底部少数丁香紫点
                low = cand[cand[:, 1] < -1.9]
                chosen = low[rng.choice(len(low), size=cnt, replace=False)]
            elif s_idx == 3 and cid == 0:
                # 第28天珊瑚红饱满填充右侧
                pick = rng.choice(len(cand), size=min(cnt, len(cand)), replace=False)
                chosen = cand[pick]
            else:
                pick = rng.choice(len(cand), size=min(cnt, len(cand)), replace=False)
                chosen = cand[pick]
            s_pts.append(chosen)
            s_lbl.append(np.full(len(chosen), cid))
        stage_data.append((np.vstack(s_pts), np.concatenate(s_lbl)))

    # 总合并 UMAP 点集
    comb_pts = np.vstack([p for p, _ in stage_data])
    comb_lbl = np.concatenate([l for _, l in stage_data])
    return (comb_pts, comb_lbl), stage_data


def build_figure(out_png: Path):
    c8, c4 = _resolve_colors()
    (comb_pts, comb_lbl), stage_data = _generate_manifold_data(seed=42)

    stages = ["基线", "第5天", "第14天", "第28天"]
    cluster_names = ["簇群 A", "簇群 B1", "簇群 C", "簇群 B2"]

    # Panel B: 8层堆叠百分比 (自顶向下对应 c8[0..7])
    pct_matrix = np.array([
        [34.7,  9.1, 28.4, 37.5],  # c8[0] 珊瑚红
        [11.7,  7.6, 14.7, 12.0],  # c8[1] 琥珀金
        [39.6, 28.1, 21.4, 28.3],  # c8[2] 橄榄绿
        [ 4.4, 10.2, 14.7, 16.8],  # c8[3] 翠绿
        [ 1.3, 17.5,  9.9,  3.9],  # c8[4] 青色
        [ 5.3, 15.4,  5.6,  0.5],  # c8[5] 天蓝
        [ 0.0, 10.1,  3.1,  0.3],  # c8[6] 丁香紫
        [ 2.9,  1.9,  2.3,  0.7],  # c8[7] 玫粉
    ])

    # Panel C 右上折线图占比 (%)
    line_vals = np.array([
        [91.5,  7.8, 35.8, 61.5],  # 簇群 A
        [ 1.4, 31.8, 28.4, 24.3],  # 簇群 B1
        [ 0.9, 49.5, 17.2,  2.1],  # 簇群 C
        [ 6.2, 10.9, 18.6, 12.1],  # 簇群 B2
    ])

    # 严格复刻原图宽高比 1962 / 1409 = 1.3925
    fig = plt.figure(figsize=(9.75, 7.0), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panel B: 堆叠比例柱状图 (精确匹配原图外框 [0.095, 0.341] x [0.104, 0.899])
    # ------------------------------------------------------------------
    ax_b = fig.add_axes([0.095, 0.104, 0.246, 0.795])
    x_pos = np.arange(4)
    bar_w = 0.73

    # 自底向上堆叠
    bottoms = np.zeros(4)
    for row_idx in range(7, -1, -1):
        vals = pct_matrix[row_idx]
        ax_b.bar(
            x_pos, vals, width=bar_w, bottom=bottoms,
            color=c8[row_idx], edgecolor="#1A1A1A", linewidth=0.88,
            zorder=2,
        )
        for col_idx in range(4):
            v = vals[col_idx]
            ym = bottoms[col_idx] + v * 0.5
            # 第28天底部 3 个极窄色块用右侧引线标注
            if col_idx == 3 and row_idx in (5, 6, 7):
                continue
            # 0.0% 无高度不叠印在分界线上，保持零重叠出版质感
            if v < 0.8:
                continue
            if v < 1.6:
                fs = 5.6
            elif v < 2.6:
                fs = 6.6
            elif v < 3.6:
                fs = 7.3
            else:
                fs = 8.2
            ax_b.text(
                x_pos[col_idx], ym, f"{v:.1f}%",
                ha="center", va="center", fontsize=fs, color="#111111",
                zorder=4,
            )
        bottoms += vals

    # 第28天底部极窄色块右侧引线标注 (0.5%, 0.3%, 0.7%)
    callouts = [
        (0.7 + 0.3 + 0.25, 4.6, "0.5%"),
        (0.7 + 0.15,       1.3, "0.3%"),
        (0.35,            -1.9, "0.7%"),
    ]
    for y_src, y_dst, txt in callouts:
        ax_b.plot(
            [3 + bar_w * 0.50, 3.68], [y_src, y_dst],
            color="#111111", linewidth=0.72, clip_on=False, zorder=5,
        )
        ax_b.text(
            3.73, y_dst, txt,
            ha="left", va="center", fontsize=7.0, color="#111111",
            clip_on=False, zorder=5,
        )

    ax_b.set_xlim(-0.62, 3.62)
    ax_b.set_ylim(-5.0, 105.0)
    ax_b.set_xticks(x_pos)
    ax_b.set_xticklabels(stages, fontsize=10.2, color="#111111")
    ax_b.set_yticks([0, 25, 50, 75, 100])
    ax_b.set_yticklabels(["0", "25", "50", "75", "100"], fontsize=9.8, color="#111111")
    ax_b.set_ylabel("占比 (%)", fontsize=11.5, color="#111111", labelpad=4)
    ax_b.tick_params(axis="x", length=3.2, width=1.1, color="#111111", pad=4)
    ax_b.tick_params(axis="y", length=3.2, width=1.1, color="#111111", pad=4)
    for sp in ("top", "right", "bottom", "left"):
        ax_b.spines[sp].set_linewidth(1.5)
        ax_b.spines[sp].set_color("#111111")

    # ------------------------------------------------------------------
    # Panel C 左上: 总合并降维散点图
    # ------------------------------------------------------------------
    ax_c_top = fig.add_axes([0.440, 0.631, 0.233, 0.278])
    order = np.arange(len(comb_pts))
    rng_sh = np.random.default_rng(7)
    rng_sh.shuffle(order)
    ax_c_top.scatter(
        comb_pts[order, 0], comb_pts[order, 1],
        c=[c4[k] for k in comb_lbl[order]],
        s=7.2, linewidths=0, alpha=0.95, rasterized=False, zorder=2,
    )
    label_specs = [
        ("簇群 A",  4.30,  1.20),
        ("簇群 B1", -0.20, 0.72),
        ("簇群 C",  -5.20, -1.25),
        ("簇群 B2", -0.50, -2.75),
    ]
    halo = [pe.withStroke(linewidth=1.3, foreground="#FFFFFF", alpha=0.45)]
    for txt, lx, ly in label_specs:
        ax_c_top.text(
            lx, ly, txt, ha="center", va="center",
            fontsize=10.8, fontweight="normal", color="#0A0A0A",
            path_effects=halo, zorder=5,
        )

    ax_c_top.set_xlim(-8.5, 8.2)
    ax_c_top.set_ylim(-4.2, 3.85)
    ax_c_top.set_xticks([-5, 0, 5])
    ax_c_top.set_xticklabels(["-5", "0", "5"], fontsize=9.2, color="#111111")
    ax_c_top.set_yticks([-4, -2, 0, 2])
    ax_c_top.set_yticklabels(["-4", "-2", "0", "2"], fontsize=9.2, color="#111111")
    ax_c_top.set_xlabel("降维轴 1", fontsize=10.5, color="#111111", labelpad=2)
    ax_c_top.set_ylabel("降维轴 2", fontsize=10.5, color="#111111", labelpad=3)
    ax_c_top.spines["top"].set_visible(False)
    ax_c_top.spines["right"].set_visible(False)
    ax_c_top.spines["left"].set_linewidth(1.5)
    ax_c_top.spines["bottom"].set_linewidth(1.5)
    ax_c_top.tick_params(axis="both", length=3.0, width=1.1, color="#111111", pad=3)

    # ------------------------------------------------------------------
    # Panel C 右上: 分期占比趋势折线图
    # ------------------------------------------------------------------
    ax_line = fig.add_axes([0.728, 0.631, 0.228, 0.278])
    for cid in range(4):
        ax_line.plot(
            x_pos, line_vals[cid],
            color=c4[cid], linewidth=2.0, zorder=3,
        )
        ax_line.scatter(
            x_pos, line_vals[cid],
            color=c4[cid], s=18, zorder=4, linewidths=0,
        )

    handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=c4[i],
               markeredgewidth=0, markersize=7.2, label=cluster_names[i])
        for i in range(4)
    ]
    ax_line.legend(
        handles=handles, loc="upper left", bbox_to_anchor=(0.18, 1.03),
        frameon=False, fontsize=9.6, handletextpad=0.35, labelspacing=0.22,
        borderaxespad=0.2,
    )

    ax_line.set_xlim(-0.35, 3.35)
    ax_line.set_ylim(-4.0, 99.0)
    ax_line.set_xticks(x_pos)
    ax_line.set_xticklabels(stages, fontsize=9.4, color="#111111")
    ax_line.set_yticks([0, 25, 50, 75])
    ax_line.set_yticklabels(["0", "25", "50", "75"], fontsize=9.2, color="#111111")
    ax_line.set_ylabel("占比 (%)", fontsize=10.5, color="#111111", labelpad=2)
    ax_line.spines["top"].set_visible(False)
    ax_line.spines["right"].set_visible(False)
    ax_line.spines["left"].set_linewidth(1.5)
    ax_line.spines["bottom"].set_linewidth(1.5)
    ax_line.tick_params(axis="both", length=3.0, width=1.1, color="#111111", pad=3)

    # ------------------------------------------------------------------
    # Panel C 下方 2x2 分期降维散点子图 (共享左轴与底轴)
    # ------------------------------------------------------------------
    facet_specs = [
        ([0.440, 0.340, 0.238, 0.194], 0, True,  False),  # 基线 (左轴)
        ([0.688, 0.340, 0.238, 0.194], 1, False, False),  # 第5天
        ([0.440, 0.109, 0.238, 0.194], 2, True,  True),   # 第14天 (左轴+底轴)
        ([0.688, 0.109, 0.238, 0.194], 3, False, True),   # 第28天 (底轴)
    ]

    for rect, s_idx, show_y, show_x in facet_specs:
        ax_f = fig.add_axes(rect)
        pts, lbl = stage_data[s_idx]
        ord_f = np.arange(len(pts))
        np.random.default_rng(100 + s_idx).shuffle(ord_f)
        ax_f.scatter(
            pts[ord_f, 0], pts[ord_f, 1],
            c=[c4[k] for k in lbl[ord_f]],
            s=10.5, linewidths=0, alpha=0.95, zorder=2,
        )
        ax_f.set_title(stages[s_idx], fontsize=10.6, color="#111111", pad=3.5)
        ax_f.set_xlim(-8.5, 8.2)
        ax_f.set_ylim(-4.2, 3.85)
        ax_f.spines["top"].set_visible(False)
        ax_f.spines["right"].set_visible(False)

        if show_y:
            ax_f.spines["left"].set_linewidth(1.5)
            ax_f.set_yticks([-4, -2, 0, 2])
            ax_f.set_yticklabels(["-4", "-2", "0", "2"], fontsize=9.2, color="#111111")
            ax_f.tick_params(axis="y", length=3.0, width=1.1, color="#111111", pad=3)
        else:
            ax_f.spines["left"].set_visible(False)
            ax_f.set_yticks([])

        if show_x:
            ax_f.spines["bottom"].set_linewidth(1.5)
            ax_f.set_xticks([-5, 0, 5])
            ax_f.set_xticklabels(["-5", "0", "5"], fontsize=9.2, color="#111111")
            ax_f.tick_params(axis="x", length=3.0, width=1.1, color="#111111", pad=3)
        else:
            ax_f.spines["bottom"].set_visible(False)
            ax_f.set_xticks([])

    # 2x2 共享轴标题 (居中于左侧两行和底部两列)
    fig.text(
        0.398, 0.322, "降维轴 2",
        ha="center", va="center", rotation=90, fontsize=10.5, color="#111111",
    )
    fig.text(
        0.683, 0.056, "降维轴 1",
        ha="center", va="center", fontsize=10.5, color="#111111",
    )

    # ------------------------------------------------------------------
    # 子图面板标签 B, C
    # ------------------------------------------------------------------
    fig.text(0.036, 0.935, "B", fontsize=20, fontweight="bold", color="#000000", ha="left", va="center")
    fig.text(0.382, 0.935, "C", fontsize=20, fontweight="bold", color="#000000", ha="left", va="center")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_path)
