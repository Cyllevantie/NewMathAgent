# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
import numpy as np
from scipy.cluster.hierarchy import linkage, dendrogram
from scipy.spatial.distance import pdist

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors_and_cmaps():
    """Return cluster colors and colormaps, honoring NMA_FIG_* theme overrides."""
    has_pal_override = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_override = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal_override:
        pal = get_palette("auto")
        while len(pal) < 4:
            pal = list(pal) + list(pal)
        cluster_colors = [pal[0], pal[1], pal[2]]
    else:
        cluster_colors = ["#F41E1A", "#5B18A8", "#0909FF"]

    if cmap_override:
        base_cmap = plt.get_cmap(cmap_override)
        sig_cmap = base_cmap
        auc_cmap = base_cmap
        lat_cmap = base_cmap
        # Build panel-b cmap from active cmap
        b_bg = base_cmap(0.18)
        b_lo = base_cmap(0.32)
        b_hi = base_cmap(0.92)
        b_cmap = LinearSegmentedColormap.from_list("b_theme", [b_lo, b_bg, b_hi], N=256)
    elif has_pal_override:
        c0, c1, c2 = cluster_colors[0], cluster_colors[1], cluster_colors[2]
        sig_cmap = LinearSegmentedColormap.from_list("sig_pal", [c2, "#FFFFFF", c0], N=256)
        auc_cmap = LinearSegmentedColormap.from_list("auc_pal", [c2, "#EEF2F7", c0], N=256)
        lat_cmap = LinearSegmentedColormap.from_list("lat_pal", ["#1D1528", c1, c0, "#FCE8C5"], N=256)
        b_cmap = LinearSegmentedColormap.from_list("b_pal", [c2, "#ECEAF2", c0], N=256)
    else:
        sig_cmap = LinearSegmentedColormap.from_list(
            "sig_ref",
            ["#0909FF", "#5A58F5", "#BDB9F5", "#FFFFFF", "#F8B4AE", "#F5746C", "#F41E1A"],
            N=256,
        )
        b_cmap = LinearSegmentedColormap.from_list(
            "b_ref",
            ["#676BAE", "#D9B7DE", "#E8DDEC", "#E8DDEC", "#F47E78", "#F41E1A"],
            N=256,
        )
        lat_cmap = LinearSegmentedColormap.from_list(
            "lat_ref",
            ["#1C1222", "#512468", "#9D3B7B", "#DE6D68", "#F5A882", "#FCEFD9"],
            N=256,
        )
        auc_cmap = LinearSegmentedColormap.from_list(
            "auc_ref",
            [
                (0.00, "#102870"),
                (0.16, "#2C64B0"),
                (0.32, "#74A8D6"),
                (0.45, "#CFE5F2"),
                (0.55, "#F9F3C5"),
                (0.70, "#F9B87A"),
                (0.85, "#E8563A"),
                (1.00, "#C41818"),
            ],
            N=256,
        )

    return cluster_colors, sig_cmap, b_cmap, lat_cmap, auc_cmap


def _draw_left_dendrogram(ax, mat, row_order_out=False, lw=0.72, color="#1A1A1A"):
    """Draw a crisp horizontal left-facing hierarchical dendrogram aligned to heatmap rows."""
    dists = pdist(mat, metric="euclidean")
    dists = np.nan_to_num(dists, nan=0.0)
    Z = linkage(dists, method="ward")
    ddata = dendrogram(
        Z,
        orientation="left",
        no_plot=True,
        color_threshold=0,
        above_threshold_color=color,
    )
    leaves = ddata["leaves"]
    n = mat.shape[0]
    for xs, ys in zip(ddata["dcoord"], ddata["icoord"]):
        # Note: imshow origin="upper" puts row 0 at top; dendrogram maps leaves 0..n-1 to y = 5, 15, ..., 10n-5
        ax.plot(xs, ys, color=color, linewidth=lw, solid_capstyle="round")
    max_x = max(max(xs) for xs in ddata["dcoord"]) if ddata["dcoord"] else 1.0
    ax.set_xlim(max_x * 1.08, 0.0)
    ax.set_ylim(0.0, 10.0 * n)
    ax.invert_yaxis()
    ax.axis("off")
    if row_order_out:
        return leaves
    return None


def _draw_bracket_label(fig, x_line, y0, y1, text, x_text=None, fontsize=7.5, lw=0.85):
    """Draw a vertical bracket bar with a rotated Chinese group label to its left."""
    line = Line2D(
        [x_line, x_line],
        [y0, y1],
        transform=fig.transFigure,
        color="#1A1A1A",
        linewidth=lw,
        clip_on=False,
    )
    fig.add_artist(line)
    tx = x_text if x_text is not None else x_line - 0.011
    fig.text(
        tx,
        0.5 * (y0 + y1),
        text,
        rotation=90,
        ha="center",
        va="center",
        fontsize=fontsize,
        color="#1A1A1A",
    )


def _generate_data():
    rng = np.random.default_rng(692)

    # Three sample clusters matching exact column proportions in reference (A : B : C ≈ 36 : 62 : 24)
    nA, nB, nC = 36, 62, 24
    # Latent time profiles matching the top color strip visually
    tA = np.linspace(0.06, 0.72, nA) + rng.normal(0, 0.025, nA)
    tA = np.clip(tA, 0.02, 0.85)
    tB_raw = np.concatenate([
        np.linspace(0.76, 0.56, 20),
        np.linspace(0.56, 0.34, 24),
        np.linspace(0.34, 0.80, 18),
    ])
    tB = np.clip(tB_raw + rng.normal(0, 0.03, nB), 0.15, 0.90)
    tC = np.clip(np.linspace(0.38, 0.96, nC) + rng.normal(0, 0.025, nC), 0.20, 0.99)

    # Panel a: 30 continuous feature rows, 3 coherent modules (soft violet-blue negative, crisp coral-red positive)
    mA_top = np.column_stack([
        rng.normal(-0.46, 0.20, (10, nA)),
        rng.normal(-0.44, 0.22, (10, nB)),
        rng.normal(1.28, 0.34, (10, nC)) + np.linspace(-0.22, 0.32, nC),
    ])
    mA_mid = np.column_stack([
        rng.normal(1.24, 0.38, (10, nA)) + np.linspace(0.24, -0.32, nA),
        rng.normal(-0.44, 0.20, (10, nB)),
        rng.normal(-0.48, 0.18, (10, nC)),
    ])
    mA_bot = np.column_stack([
        rng.normal(0.05, 0.45, (10, nA)),
        rng.normal(0.32, 0.46, (10, nB)),
        rng.normal(-0.54, 0.26, (10, nC)),
    ])
    mat_a = np.vstack([mA_top, mA_mid, mA_bot])
    for r in range(10, 20):
        fade = np.linspace(1.0, 0.30, nA)
        mat_a[r, :nA] = mat_a[r, :nA] * fade + rng.normal(0, 0.24, nA)
    for r in range(20, 30):
        wave = np.linspace(-0.42, 0.85, nB)
        mat_a[r, nA:nA + nB] = wave + rng.normal(0, 0.42, nB)
        mat_a[r, :nA] = np.linspace(-0.62, 0.52, nA) + rng.normal(0, 0.40, nA)
        mat_a[r, nA + nB:] = rng.normal(-0.68, 0.24, nC)
    mat_a = np.clip(mat_a + rng.normal(0, 0.10, mat_a.shape), -1.35, 1.90)

    # Panel b: 30 sparse/binary-like region rows (clean lilac base + crisp red vertical ticks)
    mat_b = np.full((30, nA + nB + nC), 0.0)
    for r in range(30):
        if r < 15:
            pA, pB, pC = 0.22 + 0.07 * (r % 3), 0.08, 0.03
        else:
            pA, pB, pC = 0.04, 0.07, 0.24 + 0.07 * (r % 3)
        spikes_A = rng.random(nA) < pA
        spikes_B = rng.random(nB) < pB
        spikes_C = rng.random(nC) < pC
        if r < 15:
            spikes_A[:nA // 2] |= (rng.random(nA // 2) < 0.11)
        else:
            spikes_C[nC // 3:] |= (rng.random(nC - nC // 3) < 0.13)
        row = np.concatenate([spikes_A, spikes_B, spikes_C]).astype(float)
        vals = np.where(row > 0.5, rng.uniform(0.78, 1.0, row.shape), rng.uniform(-0.18, -0.06, row.shape))
        dips = (row < 0.5) & (rng.random(row.shape) < 0.025)
        vals[dips] = rng.uniform(-0.48, -0.28, np.sum(dips))
        mat_b[r] = vals

    # Panel c: 50 pathway/term rows (soft cream-white -> peach -> warm coral-orange gradient)
    n_c_rows = 50
    mat_c = np.zeros((n_c_rows, nA + nB + nC))
    for r in range(n_c_rows):
        if r < 4:
            a_vals = rng.normal(1.05 - 0.16 * r, 0.20, nA)
            b_vals = rng.normal(0.06, 0.14, nB)
            c_vals = rng.normal(-0.02, 0.12, nC)
        elif r < 14:
            a_vals = rng.normal(0.00, 0.09, nA)
            b_vals = np.linspace(0.18, 0.72, nB) + rng.normal(0.0, 0.16, nB)
            c_vals = rng.normal(0.55, 0.20, nC)
        elif r < 30:
            a_vals = rng.normal(0.02, 0.08, nA)
            b_vals = np.linspace(0.28, 0.92, nB) + rng.normal(0.0, 0.15, nB)
            c_vals = np.linspace(0.92, 0.60, nC) + rng.normal(0.0, 0.18, nC)
        else:
            a_vals = rng.normal(0.01, 0.08, nA)
            b_vals = np.linspace(0.16, 1.02, nB) + rng.normal(0.0, 0.16, nB)
            c_vals = np.linspace(1.08, 0.78, nC) + rng.normal(0.0, 0.18, nC)
        row = np.concatenate([a_vals, b_vals, c_vals])
        k = np.array([0.20, 0.60, 0.20])
        row[:nA] = np.convolve(row[:nA], k, mode="same")
        row[nA:nA + nB] = np.convolve(row[nA:nA + nB], k, mode="same")
        row[nA + nB:] = np.convolve(row[nA + nB:], k, mode="same")
        mat_c[r] = np.clip(row, -0.35, 1.45)

    # Panel e: 27 Activator ("正向调控") + 3 Repressor ("负向调控") rows × 3 clusters
    # Carefully crafted to mirror the striking blue-yellow-red color blocks & dot sizes in ref panel e
    act_auc = np.array([
        [0.08, 0.22, 0.96],
        [0.10, 0.26, 0.95],
        [0.06, 0.24, 0.97],
        [0.12, 0.28, 0.98],
        [0.11, 0.30, 0.92],
        [0.14, 0.31, 0.90],
        [0.09, 0.35, 0.94],
        [0.07, 0.25, 0.96],
        [0.24, 0.93, 0.18],
        [0.20, 0.95, 0.16],
        [0.52, 0.96, 0.08],
        [0.44, 0.94, 0.10],
        [0.32, 0.97, 0.06],
        [0.26, 0.91, 0.14],
        [0.28, 0.89, 0.22],
        [0.30, 0.92, 0.20],
        [0.22, 0.90, 0.16],
        [0.95, 0.28, 0.24],
        [0.97, 0.22, 0.20],
        [0.96, 0.20, 0.18],
        [0.98, 0.18, 0.12],
        [0.95, 0.21, 0.16],
        [0.93, 0.26, 0.19],
        [0.94, 0.24, 0.14],
        [0.96, 0.19, 0.22],
        [0.92, 0.15, 0.28],
        [0.94, 0.27, 0.24],
    ])
    act_dot = np.array([
        [0.18, 0.30, 0.94],
        [0.15, 0.24, 0.92],
        [0.20, 0.28, 0.95],
        [0.16, 0.32, 0.88],
        [0.22, 0.20, 0.82],
        [0.25, 0.24, 0.86],
        [0.20, 0.22, 0.90],
        [0.14, 0.18, 0.92],
        [0.26, 0.90, 0.22],
        [0.24, 0.88, 0.20],
        [0.42, 0.95, 0.28],
        [0.38, 0.92, 0.26],
        [0.34, 0.96, 0.24],
        [0.30, 0.94, 0.26],
        [0.32, 0.88, 0.36],
        [0.28, 0.92, 0.34],
        [0.26, 0.90, 0.30],
        [0.88, 0.30, 0.24],
        [0.94, 0.44, 0.22],
        [0.92, 0.56, 0.18],
        [0.96, 0.62, 0.20],
        [0.90, 0.58, 0.22],
        [0.86, 0.60, 0.18],
        [0.92, 0.64, 0.20],
        [0.90, 0.52, 0.24],
        [0.88, 0.38, 0.32],
        [0.94, 0.26, 0.28],
    ])
    rep_auc = np.array([
        [0.16, 0.32, 0.91],
        [0.12, 0.36, 0.90],
        [0.14, 0.26, 0.88],
    ])
    rep_dot = np.array([
        [0.62, 0.88, 0.24],
        [0.54, 0.84, 0.20],
        [0.42, 0.78, 0.22],
    ])

    return (
        nA, nB, nC,
        tA, tB, tC,
        mat_a, mat_b, mat_c,
        act_auc, act_dot, rep_auc, rep_dot,
    )


def _draw_top_heatmap_panel(
    fig,
    x_dend,
    w_dend,
    x_hm,
    w_hm,
    y_hm,
    h_hm,
    mat,
    nA, nB, nC,
    tA, tB, tC,
    row_labels,
    cluster_colors,
    hm_cmap,
    lat_cmap,
    vmin,
    vmax,
    panel_label,
    label_x,
    show_strip_labels=True,
    row_fontsize=6.2,
    row_gap_indices=(),
):
    """Draw a clustered multi-block heatmap panel with dendrogram and 2 top annotation bars."""
    fig.text(label_x, 0.991, panel_label, fontsize=12.0, fontweight="bold", ha="left", va="top", color="#111111")

    gap = 0.0028
    total_n = nA + nB + nC
    w_usable = w_hm - 2.0 * gap
    wA = w_usable * (nA / total_n)
    wB = w_usable * (nB / total_n)
    wC = w_usable * (nC / total_n)
    xs = [x_hm, x_hm + wA + gap, x_hm + wA + wB + 2.0 * gap]
    ws = [wA, wB, wC]
    slices = [(0, nA), (nA, nA + nB), (nA + nB, total_n)]
    ts = [tA, tB, tC]

    y_cluster = y_hm + h_hm + 0.035
    h_cluster = 0.025
    y_lat = y_hm + h_hm + 0.005
    h_lat = 0.026

    # Dendrogram ordering (preserve module coherence by running Ward on the full matrix)
    ax_d = fig.add_axes([x_dend, y_hm, w_dend, h_hm])
    leaves = _draw_left_dendrogram(ax_d, mat, row_order_out=True, lw=0.68, color="#1A1A1A")
    mat_ord = mat[leaves]
    labels_ord = [row_labels[i] for i in leaves]

    # Top annotation bars & heatmap blocks
    for idx, (xb, wb, (s0, s1), tb) in enumerate(zip(xs, ws, slices, ts)):
        # Cluster bar
        ax_c = fig.add_axes([xb, y_cluster, wb, h_cluster])
        ax_c.add_patch(mpatches.Rectangle((0, 0), 1, 1, facecolor=cluster_colors[idx], edgecolor="none"))
        ax_c.set_xlim(0, 1)
        ax_c.set_ylim(0, 1)
        ax_c.axis("off")

        # Latent time bar
        ax_t = fig.add_axes([xb, y_lat, wb, h_lat])
        ax_t.imshow(
            tb.reshape(1, -1),
            aspect="auto",
            cmap=lat_cmap,
            vmin=0.0,
            vmax=1.0,
            interpolation="nearest",
            origin="lower",
        )
        ax_t.set_xticks([])
        ax_t.set_yticks([])
        for sp in ax_t.spines.values():
            sp.set_visible(False)

        # Heatmap block
        ax_m = fig.add_axes([xb, y_hm, wb, h_hm])
        ax_m.imshow(
            mat_ord[:, s0:s1],
            aspect="auto",
            cmap=hm_cmap,
            vmin=vmin,
            vmax=vmax,
            interpolation="nearest",
            origin="upper",
        )
        for rg in row_gap_indices:
            ax_m.axhline(rg - 0.5, color="#FFFFFF", linewidth=1.2)
        ax_m.set_xticks([])
        ax_m.set_yticks([])
        for sp in ax_m.spines.values():
            sp.set_visible(False)

        # Row labels attached only to the rightmost block
        if idx == 2:
            ax_m.set_yticks(np.arange(len(labels_ord)))
            ax_m.set_yticklabels(labels_ord, fontsize=row_fontsize, color="#1A1A1A")
            ax_m.yaxis.tick_right()
            ax_m.tick_params(axis="y", which="both", length=0, pad=2.5)

    if show_strip_labels:
        rx = xs[2] + ws[2] + 0.004
        fig.text(rx, y_cluster + 0.5 * h_cluster, "簇群", fontsize=6.8, ha="left", va="center", color="#1A1A1A")
        fig.text(rx, y_lat + 0.5 * h_lat, "演化进度", fontsize=6.8, ha="left", va="center", color="#1A1A1A")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cluster_colors, sig_cmap, b_cmap, lat_cmap, auc_cmap = _resolve_colors_and_cmaps()

    (
        nA, nB, nC,
        tA, tB, tC,
        mat_a, mat_b, mat_c,
        act_auc, act_dot, rep_auc, rep_dot,
    ) = _generate_data()

    # Exact reference aspect ratio: 2167 / 1896 = 1.1429
    fig = plt.figure(figsize=(13.5, 11.81), facecolor="#FFFFFF")

    # Invisible white corner anchors lock tight bbox to exact figure aspect ratio
    fig.text(0.001, 0.001, ".", color="#FFFFFF", fontsize=1, ha="left", va="bottom")
    fig.text(0.999, 0.999, ".", color="#FFFFFF", fontsize=1, ha="right", va="top")

    # Desensitized Chinese labels
    labels_a = [
        "特征 C01", "特征 C02", "特征 C03", "特征 C04", "特征 C05",
        "特征 C06", "特征 C07", "特征 C08", "特征 C09", "特征 C10",
        "特征 A01", "特征 A02", "特征 A03", "特征 A04", "特征 A05",
        "特征 A06", "特征 A07", "特征 A08", "特征 A09", "特征 A10",
        "特征 B01", "特征 B02", "特征 B03", "特征 B04", "特征 B05",
        "特征 B06", "特征 B07", "特征 B08", "特征 B09", "特征 B10",
    ]
    labels_b = [
        "区域 R01", "区域 R02", "区域 R03", "区域 R04", "区域 R05, R06",
        "区域 R07, R08", "区域 R09", "区域 R10", "区域 R11", "区域 R12",
        "区域 R13", "区域 R14", "区域 R15", "区域 R16, R17", "区域 R18",
        "区域 R19", "区域 R20", "区域 R21, R22", "区域 R23", "区域 R24",
        "区域 R25", "区域 R26", "区域 R27", "区域 R28", "区域 R29",
        "区域 R30, R31", "区域 R32", "区域 R33", "区域 R34", "区域 R35",
    ]
    labels_c = [
        "边界接口响应", "耦合连接绑定", "负向反馈通路", "稳态增益调节", "排斥边界约束",
        "远端引导路由", "邻接节点耦合", "多体关联矩阵", "信号接收灵敏度", "二级缓存调度",
        "拓扑结构重组", "自适应参数收敛", "历史状态记忆", "梯度传输路径", "中心节点聚合",
        "局部密度峰值", "分支扩散网络", "后端接口映射", "主干链路衰减", "传递速率调控",
        "节点互联构建", "互联正向增益", "前端激活边界", "门控阈值绑定", "高频链路增强",
        "峰值脉冲响应", "全局稳态运行", "协议帧解析", "终端缓冲队列", "数据包异步发送",
        "权重动态可塑性", "源端激活分区", "双向传递调控", "通道协同增广", "缓存容器封装",
        "前端边界约束", "分支主干结构", "主流信号通路", "通道级联路由", "选择性滤波阵列",
        "终端出口端口", "下游电位调控", "脉冲幅值校正", "基线漂移抑制", "频域通带调控",
        "负载电流响应", "高压阈值门控", "起始触发段", "中继跳转节点", "跨层接口催化",
    ]

    # Top row heatmaps: a, b, c
    y_top_hm = 0.506
    h_top_hm = 0.422

    _draw_top_heatmap_panel(
        fig,
        x_dend=0.008, w_dend=0.036,
        x_hm=0.045, w_hm=0.192,
        y_hm=y_top_hm, h_hm=h_top_hm,
        mat=mat_a, nA=nA, nB=nB, nC=nC, tA=tA, tB=tB, tC=tC,
        row_labels=labels_a, cluster_colors=cluster_colors,
        hm_cmap=sig_cmap, lat_cmap=lat_cmap,
        vmin=-2.0, vmax=2.0,
        panel_label="a", label_x=0.006,
        show_strip_labels=True, row_fontsize=6.6,
    )

    _draw_top_heatmap_panel(
        fig,
        x_dend=0.300, w_dend=0.036,
        x_hm=0.337, w_hm=0.192,
        y_hm=y_top_hm, h_hm=h_top_hm,
        mat=mat_b, nA=nA, nB=nB, nC=nC, tA=tA, tB=tB, tC=tC,
        row_labels=labels_b, cluster_colors=cluster_colors,
        hm_cmap=b_cmap, lat_cmap=lat_cmap,
        vmin=-1.0, vmax=1.0,
        panel_label="b", label_x=0.298,
        show_strip_labels=True, row_fontsize=6.4,
    )

    _draw_top_heatmap_panel(
        fig,
        x_dend=0.614, w_dend=0.034,
        x_hm=0.649, w_hm=0.128,
        y_hm=y_top_hm, h_hm=h_top_hm,
        mat=mat_c, nA=nA, nB=nB, nC=nC, tA=tA, tB=tB, tC=tC,
        row_labels=labels_c, cluster_colors=cluster_colors,
        hm_cmap=sig_cmap, lat_cmap=lat_cmap,
        vmin=-2.0, vmax=2.0,
        panel_label="c", label_x=0.612,
        show_strip_labels=True, row_fontsize=5.8,
    )

    # Top-row shared right-side legends (aligned to match reference column)
    # 1. Signature colorbar
    cax_sig = fig.add_axes([0.916, 0.870, 0.015, 0.082])
    cb_sig = fig.colorbar(
        plt.cm.ScalarMappable(norm=Normalize(-2, 2), cmap=sig_cmap),
        cax=cax_sig,
    )
    cb_sig.set_ticks([-2, -1, 0, 1, 2])
    cb_sig.ax.tick_params(labelsize=6.6, length=2.0, pad=2.5, width=0.6)
    cb_sig.outline.set_linewidth(0.45)
    fig.text(0.916, 0.962, "特征值", fontsize=7.6, fontweight="bold", ha="left", va="bottom", color="#1A1A1A")

    # 2. Cluster discrete legend
    fig.text(0.916, 0.838, "簇群", fontsize=7.6, fontweight="bold", ha="left", va="bottom", color="#1A1A1A")
    cluster_names = ["簇群 A", "簇群 B", "簇群 C"]
    for i, (cname, ccol) in enumerate(zip(cluster_names, cluster_colors)):
        yy = 0.818 - i * 0.020
        rect = mpatches.Rectangle(
            (0.916, yy), 0.013, 0.014,
            transform=fig.transFigure,
            facecolor=ccol,
            edgecolor="none",
        )
        fig.add_artist(rect)
        fig.text(0.935, yy + 0.007, cname, fontsize=6.8, ha="left", va="center", color="#1A1A1A")

    # 3. Latent time colorbar
    fig.text(0.916, 0.742, "演化进度", fontsize=7.6, fontweight="bold", ha="left", va="bottom", color="#1A1A1A")
    cax_lat = fig.add_axes([0.916, 0.652, 0.015, 0.082])
    cb_lat = fig.colorbar(
        plt.cm.ScalarMappable(norm=Normalize(0.0, 1.0), cmap=lat_cmap),
        cax=cax_lat,
    )
    cb_lat.set_ticks([0.0, 0.5, 1.0])
    cb_lat.set_ticklabels(["0.0", "0.5", "1.0"])
    cb_lat.ax.tick_params(labelsize=6.6, length=2.0, pad=2.5, width=0.6)
    cb_lat.outline.set_linewidth(0.45)

    # =====================================================================
    # Panel d: Two grouped horizontal bar charts (q value & log2 enrichment)
    # =====================================================================
    fig.text(0.006, 0.468, "d", fontsize=12.0, fontweight="bold", ha="left", va="top", color="#111111")

    g1_labels = ["因子 K4", "因子 K5A–K5B", "因子 K5B", "因子 K3", "因子 K5A", "因子 P1", "因子 N2"]
    g1_neglogq = np.array([2.68, 2.08, 2.06, 1.38, 1.32, 1.24, 1.22])
    g1_log2fc = np.array([1.68, 1.65, 1.64, 1.51, 1.48, 1.11, 1.08])

    g2_labels = ["因子 R2", "因子 F1–J1", "因子 E2", "因子 M2", "因子 B2"]
    g2_neglogq = np.array([14.2, 5.05, 3.55, 1.52, 1.50])
    g2_log2fc = np.array([1.01, 1.00, 0.96, 0.98, 0.98])

    y_d_g1, h_d_g1 = 0.236, 0.205
    y_d_g2, h_d_g2 = 0.076, 0.146

    def _build_bar_pair(x_ax, w_ax, vals_g1, vals_g2, xlim, xticks, xticklabels, xlabel, show_labels=True, rot_x=0):
        # Top group (Cluster A)
        ax1 = fig.add_axes([x_ax, y_d_g1, w_ax, h_d_g1])
        pos1 = np.arange(len(g1_labels))
        ax1.barh(pos1, vals_g1, height=0.84, color=cluster_colors[0], edgecolor="none")
        ax1.set_yticks(pos1)
        ax1.set_yticklabels(g1_labels if show_labels else [], fontsize=7.4, color="#1A1A1A")
        ax1.invert_yaxis()
        ax1.set_xlim(*xlim)
        ax1.set_ylim(len(g1_labels) - 0.38, -0.62)
        ax1.set_xticks([])
        ax1.spines["top"].set_visible(False)
        ax1.spines["right"].set_visible(False)
        ax1.spines["bottom"].set_visible(False)
        ax1.spines["left"].set_linewidth(0.8)
        ax1.tick_params(axis="y", length=3.0, width=0.7, pad=3.0)

        # Bottom group (Cluster C)
        ax2 = fig.add_axes([x_ax, y_d_g2, w_ax, h_d_g2])
        pos2 = np.arange(len(g2_labels))
        ax2.barh(pos2, vals_g2, height=0.84, color=cluster_colors[2], edgecolor="none")
        ax2.set_yticks(pos2)
        ax2.set_yticklabels(g2_labels if show_labels else [], fontsize=7.4, color="#1A1A1A")
        ax2.invert_yaxis()
        ax2.set_xlim(*xlim)
        ax2.set_ylim(len(g2_labels) - 0.38, -0.62)
        ax2.set_xticks(xticks)
        if rot_x:
            ax2.set_xticklabels(xticklabels, fontsize=7.0, color="#1A1A1A", rotation=rot_x, ha="right", rotation_mode="anchor")
        else:
            ax2.set_xticklabels(xticklabels, fontsize=7.2, color="#1A1A1A")
        ax2.set_xlabel(xlabel, fontsize=8.2, labelpad=5.0, color="#1A1A1A")
        ax2.spines["top"].set_visible(False)
        ax2.spines["right"].set_visible(False)
        ax2.spines["left"].set_linewidth(0.8)
        ax2.spines["bottom"].set_linewidth(0.8)
        ax2.tick_params(axis="y", length=3.0, width=0.7, pad=3.0)
        ax2.tick_params(axis="x", length=3.0, width=0.7, pad=2.5)
        return ax1, ax2

    q_ticks = [0, 2, 4, 6, 8, 10, 12, 14]
    q_ticklabels = ["$10^{0}$", "$10^{-2}$", "$10^{-4}$", "$10^{-6}$", "$10^{-8}$", "$10^{-10}$", "$10^{-12}$", "$10^{-14}$"]
    _build_bar_pair(
        x_ax=0.128, w_ax=0.146,
        vals_g1=g1_neglogq, vals_g2=g2_neglogq,
        xlim=(0.0, 15.0),
        xticks=q_ticks, xticklabels=q_ticklabels,
        xlabel="调整显著性 $q$",
        rot_x=40,
    )
    _draw_bracket_label(fig, 0.056, y_d_g1 + 0.008, y_d_g1 + h_d_g1 - 0.008, "簇群 A", x_text=0.043, fontsize=7.8)
    _draw_bracket_label(fig, 0.056, y_d_g2 + 0.008, y_d_g2 + h_d_g2 - 0.008, "簇群 C", x_text=0.043, fontsize=7.8)

    _build_bar_pair(
        x_ax=0.428, w_ax=0.146,
        vals_g1=g1_log2fc, vals_g2=g2_log2fc,
        xlim=(0.0, 1.80),
        xticks=[0.0, 0.5, 1.0, 1.5], xticklabels=["0", "0.5", "1.0", "1.5"],
        xlabel=r"$\log_{2}$[富集倍率]",
    )
    _draw_bracket_label(fig, 0.356, y_d_g1 + 0.008, y_d_g1 + h_d_g1 - 0.008, "簇群 A", x_text=0.343, fontsize=7.8)
    _draw_bracket_label(fig, 0.356, y_d_g2 + 0.008, y_d_g2 + h_d_g2 - 0.008, "簇群 C", x_text=0.343, fontsize=7.8)

    # =====================================================================
    # Panel e: Grouped AUC heatmap + overlaid dot-size matrix
    # =====================================================================
    fig.text(0.612, 0.468, "e", fontsize=12.0, fontweight="bold", ha="left", va="top", color="#111111")

    act_labels = [f"因子 T{i:02d}$^{{+/+}}$" for i in range(1, 28)]
    rep_labels = [f"因子 N{i:02d}$^{{-/-}}$" for i in range(1, 4)]

    x_e, w_e = 0.706, 0.088
    row_h_e = 0.0131
    h_act = row_h_e * len(act_labels)
    h_rep = row_h_e * len(rep_labels)
    y_rep = 0.062
    y_act = y_rep + h_rep + 0.008

    # Exact dot sizing matching visual reference (area proportional to dot_val^2)
    def _draw_dot_heatmap(ax, auc_mat, dot_mat, ylabels, show_x=False):
        n_r, n_c = auc_mat.shape
        ax.imshow(
            auc_mat,
            aspect="auto",
            cmap=auc_cmap,
            vmin=0.0,
            vmax=1.0,
            interpolation="nearest",
            origin="upper",
        )
        # Overlay centered black circles sized by second AUC metric
        xs_grid, ys_grid = np.meshgrid(np.arange(n_c), np.arange(n_r))
        sizes = np.clip(dot_mat, 0.0, 1.0) ** 2.0 * 138.0
        ax.scatter(
            xs_grid.ravel(),
            ys_grid.ravel(),
            s=sizes.ravel(),
            c="#000000",
            edgecolors="none",
            zorder=3,
        )
        ax.set_yticks(np.arange(n_r))
        ax.set_yticklabels(ylabels, fontsize=6.6, color="#1A1A1A")
        ax.tick_params(axis="y", length=2.5, width=0.65, pad=2.5)
        if show_x:
            ax.set_xticks(np.arange(n_c))
            ax.set_xticklabels(["簇群 A", "簇群 B", "簇群 C"], rotation=90, fontsize=7.6, color="#1A1A1A")
            ax.tick_params(axis="x", length=2.5, width=0.65, pad=3.0)
        else:
            ax.set_xticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)

    ax_ea = fig.add_axes([x_e, y_act, w_e, h_act])
    _draw_dot_heatmap(ax_ea, act_auc, act_dot, act_labels, show_x=False)

    ax_er = fig.add_axes([x_e, y_rep, w_e, h_rep])
    _draw_dot_heatmap(ax_er, rep_auc, rep_dot, rep_labels, show_x=True)

    _draw_bracket_label(fig, 0.642, y_act + 0.006, y_act + h_act - 0.006, "正向调控", x_text=0.629, fontsize=7.8)
    _draw_bracket_label(fig, 0.642, y_rep + 0.002, y_rep + h_rep - 0.002, "负向调控", x_text=0.629, fontsize=7.6)

    # Panel e legends (right side)
    fig.text(0.818, 0.398, "特征关联 AUC", fontsize=8.0, fontweight="bold", ha="left", va="bottom", color="#1A1A1A")
    cax_auc = fig.add_axes([0.820, 0.264, 0.024, 0.124])
    cb_auc = fig.colorbar(
        plt.cm.ScalarMappable(norm=Normalize(0.0, 1.0), cmap=auc_cmap),
        cax=cax_auc,
    )
    cb_auc.set_ticks([0.0, 0.25, 0.50, 0.75, 1.00])
    cb_auc.set_ticklabels(["0", "0.25", "0.50", "0.75", "1.00"])
    cb_auc.ax.tick_params(labelsize=7.2, length=2.4, pad=3.0, width=0.65)
    cb_auc.outline.set_linewidth(0.45)

    # Dot-size legend
    fig.text(0.818, 0.218, "区域关联 AUC", fontsize=8.0, fontweight="bold", ha="left", va="bottom", color="#1A1A1A")
    ax_dot_leg = fig.add_axes([0.818, 0.086, 0.078, 0.124])
    leg_vals = [0.0, 0.25, 0.50, 0.75, 1.00]
    leg_labels = ["0", "0.25", "0.50", "0.75", "1.00"]
    for i, (lv, llab) in enumerate(zip(leg_vals, leg_labels)):
        yy = 1.0 - (i + 0.5) / len(leg_vals)
        sz = max(2.2, (lv ** 2.0) * 138.0) if lv > 0 else 2.2
        ax_dot_leg.scatter([0.16], [yy], s=sz, c="#000000", edgecolors="none")
        ax_dot_leg.text(0.40, yy, llab, fontsize=7.2, ha="left", va="center", color="#1A1A1A")
    ax_dot_leg.set_xlim(0, 1)
    ax_dot_leg.set_ylim(0, 1)
    ax_dot_leg.axis("off")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
