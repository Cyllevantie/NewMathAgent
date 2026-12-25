import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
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


def _is_recolor_mode():
    return bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))


def _expand_palette(base_colors, n):
    """Expand a palette smoothly to n distinct hex colors when recoloring."""
    if n <= len(base_colors):
        return list(base_colors[:n])
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [matplotlib.colors.to_hex(cmap(i / max(1, n - 1))) for i in range(n)]
    out = []
    rgb = [np.array(matplotlib.colors.to_rgb(c)) for c in base_colors]
    for i in range(n):
        pos = i * (len(rgb) - 1) / max(1, n - 1)
        lo = int(np.floor(pos))
        hi = min(len(rgb) - 1, lo + 1)
        t = pos - lo
        out.append(matplotlib.colors.to_hex((1 - t) * rgb[lo] + t * rgb[hi]))
    return out


def _get_colors():
    recolor = _is_recolor_mode()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact reference colors (default mode)
    phylum_default = [
        "#439A86",  # 主类群 A (teal green)
        "#1A5C6A",  # 主类群 B (dark slate teal)
        "#C75890",  # 主类群 C (rose magenta)
        "#83394D",  # 主类群 D (maroon plum)
        "#9F9025",  # 主类群 E (olive gold)
    ]
    # 17 fine categories (bottom -> top; top is 其他)
    sub_default = [
        "#F4CE52",  # 亚类 S01
        "#F47B7B",  # 亚类 S02
        "#9CCAE4",  # 亚类 S03
        "#48A49B",  # 亚类 S04
        "#CCA148",  # 亚类 S05
        "#A6B848",  # 亚类 S06
        "#E87F54",  # 亚类 S07
        "#A89D72",  # 亚类 S08
        "#C66591",  # 亚类 S09
        "#7A288A",  # 亚类 S10
        "#2E88A6",  # 亚类 S11
        "#D34B01",  # 亚类 S12
        "#8F914C",  # 亚类 S13
        "#614676",  # 亚类 S14
        "#469E85",  # 亚类 S15
        "#E2730A",  # 亚类 S16
        "#BAB9BF",  # 其他
    ]
    # 12 regimes ordered by descending 综合评分
    regime_default = {
        "高载模式": "#EF8631",
        "强扰模式": "#D12F53",
        "均衡模式": "#9B253A",
        "偏置模式": "#E45EA1",
        "低耗模式": "#CEB1D4",
        "混合模式": "#9358A6",
        "基础模式": "#9EB1D4",
        "缓冲模式": "#3785B8",
        "轻载模式": "#1B4D89",
        "稳态模式": "#387C44",
        "阻尼模式": "#4C9A52",
        "精调模式": "#A5D194",
    }
    lda_high_default = "#011893"
    lda_low_default = "#C8C8C8"
    ctrl_gray = "#999999"

    if not recolor and not cmap_env:
        return phylum_default, sub_default, regime_default, lda_high_default, lda_low_default, ctrl_gray

    if recolor:
        pal = list(get_palette("auto"))
    else:
        cmap = plt.get_cmap(cmap_env)
        pal = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, 10)]

    phylum_c = _expand_palette(pal, 5)
    sub_c = _expand_palette(pal, 16) + ["#C0C4CC"]
    reg_keys = list(regime_default.keys())
    reg_vals = _expand_palette(pal, len(reg_keys))
    regime_c = dict(zip(reg_keys, reg_vals))
    lda_high_c = pal[0]
    lda_low_c = pal[1] if len(pal) > 1 else "#B8BEC8"
    if cmap_env and not recolor:
        cmap = plt.get_cmap(cmap_env)
        phylum_c = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.1, 0.9, 5)]
        lda_high_c = matplotlib.colors.to_hex(cmap(0.15))
        lda_low_c = matplotlib.colors.to_hex(cmap(0.85))
    return phylum_c, sub_c, regime_c, lda_high_c, lda_low_c, ctrl_gray


def _build_data():
    rng = np.random.default_rng(20250589)

    regimes = [
        "高载模式", "强扰模式", "均衡模式", "偏置模式",
        "低耗模式", "混合模式", "基础模式", "缓冲模式",
        "轻载模式", "稳态模式", "阻尼模式", "精调模式",
    ]
    abbr = {
        "高载模式": "高载", "强扰模式": "强扰", "均衡模式": "均衡", "偏置模式": "偏置",
        "低耗模式": "低耗", "混合模式": "混合", "基础模式": "基础", "缓冲模式": "缓冲",
        "轻载模式": "轻载", "稳态模式": "稳态", "阻尼模式": "阻尼", "精调模式": "精调",
    }

    # Panel a: 36 stacked samples (12 regimes x 3 replicates), 5 major groups
    # Columns: [主类群A(teal), 主类群B(dteal), 主类群C(pink), 主类群D(maroon), 主类群E(olive)]
    phylum_means = np.array([
        [88.0, 1.0,  9.5, 0.8, 0.7],  # 高载
        [84.0, 2.0, 12.0, 1.0, 1.0],  # 强扰
        [63.0, 4.5, 22.0, 4.0, 6.5],  # 均衡
        [69.0, 2.0, 20.5, 2.5, 6.0],  # 偏置
        [75.0, 2.0, 18.0, 2.5, 2.5],  # 低耗
        [82.0, 1.5, 13.0, 1.5, 2.0],  # 混合
        [74.0, 2.0, 20.5, 2.0, 1.5],  # 基础
        [56.0, 3.0, 32.0, 6.0, 3.0],  # 缓冲
        [79.0, 6.5, 11.0, 2.0, 1.5],  # 轻载
        [76.0, 7.5, 11.5, 3.0, 2.0],  # 稳态
        [54.0, 9.5, 26.0, 7.5, 3.0],  # 阻尼
        [66.0, 9.0, 18.0, 4.5, 2.5],  # 精调
    ])
    phylum_data = []
    for i in range(12):
        for r in range(3):
            v = phylum_means[i] + rng.normal(0, [3.2, 1.0, 2.5, 0.8, 0.8])
            v = np.clip(v, 0.4, None)
            if i == 2 and r == 0:
                v[0] = 56.0; v[4] = 9.0
            if i == 7 and r == 1:
                v[2] = 36.0; v[3] = 7.5
            if i == 10 and r == 1:
                v[1] = 13.0; v[2] = 30.0
            phylum_data.append(100.0 * v / v.sum())
    phylum_data = np.array(phylum_data)  # (36, 5)

    # Panel b: 36 stacked samples, 17 fine categories (matches visual dominant blocks of reference)
    # idx: 0=S01(yellow), 1=S02(coral), 2=S03(sky), 3=S04(teal), 4=S05(ochre),
    #      5=S06(olive), 6=S07(coral-orange), 7=S08(sage), 8=S09(rose), 9=S10(purple),
    #      10=S11(cyan), 11=S12(rust), 12=S13(olive-brown), 13=S14(m-purple),
    #      14=S15(teal2), 15=S16(bright-orange), 16=其他(gray)
    sub_means = np.zeros((12, 17))
    sub_means[:] = [6, 12, 2, 10, 2, 4, 2, 2, 2, 2, 1.5, 2, 3, 2, 1.5, 1.5, 12]
    # Customize profiles per regime to echo the exact visual rhythm of Fig 2b
    sub_means[0]  = [14, 24, 1,  8, 1,  2, 1, 1, 1, 11, 2, 3, 4, 2, 13, 1, 11]  # 高载
    sub_means[1]  = [11, 20, 1,  8, 2,  3, 1, 2, 1,  9, 2, 4, 5, 2, 12, 1, 16]  # 强扰
    sub_means[2]  = [21,  6, 2, 16, 10, 5, 3, 2, 2,  2, 1, 1, 5, 2,  2, 3, 17]  # 均衡
    sub_means[3]  = [18, 10, 2, 13, 10, 4, 2, 2, 3,  2, 1, 2, 5, 3,  2, 3, 18]  # 偏置
    sub_means[4]  = [16, 18, 1, 12, 4,  5, 2, 3, 3,  3, 1, 2, 6, 3,  3, 2, 16]  # 低耗
    sub_means[5]  = [12, 26, 2, 10, 3,  3, 1, 2, 2, 10, 1, 2, 4, 2,  4, 2, 14]  # 混合
    sub_means[6]  = [ 6, 38, 1, 16, 2,  5, 2, 3, 2,  1, 1, 1, 3, 2,  1, 2, 14]  # 基础
    sub_means[7]  = [ 9, 10, 2, 22, 3, 11, 3, 2, 2,  1, 1, 1, 3, 2,  1, 8, 19]  # 缓冲
    sub_means[8]  = [32,  9, 5, 11, 2,  3, 7, 2, 1,  3, 1, 1, 2, 2,  1, 2, 16]  # 轻载
    sub_means[9]  = [34,  8, 6, 12, 2,  2, 6, 2, 1,  4, 1, 1, 2, 2,  1, 3, 13]  # 稳态
    sub_means[10] = [19, 11, 8, 18, 3,  5, 9, 2, 1,  2, 1, 1, 2, 1,  1, 5, 11]  # 阻尼
    sub_means[11] = [28,  7, 9, 14, 2,  3, 8, 2, 1,  2, 1, 1, 3, 1,  1, 4, 13]  # 精调
    sub_data = []
    for i in range(12):
        for r in range(3):
            v = sub_means[i] * rng.uniform(0.75, 1.28, size=17)
            v = np.clip(v, 0.3, None)
            sub_data.append(100.0 * v / v.sum())
    sub_data = np.array(sub_data)

    # Panel c: PCA clusters (3 points per regime, faithful positions matching Fig 2c)
    pca_centers = {
        "高载模式": (0.14, -0.21),
        "强扰模式": (0.21, -0.17),
        "均衡模式": (-0.18, 0.16),
        "偏置模式": (-0.14, -0.24),
        "低耗模式": (0.14, -0.05),
        "混合模式": (-0.09, -0.29),
        "基础模式": (0.43, 0.17),
        "缓冲模式": (-0.02, 0.25),
        "轻载模式": (-0.16, 0.05),
        "稳态模式": (-0.13, -0.02),
        "阻尼模式": (-0.04, 0.09),
        "精调模式": (-0.18, -0.02),
    }
    pca_pts = {}
    for k, (cx, cy) in pca_centers.items():
        if k == "高载模式":
            pts = np.array([[0.10, -0.15], [0.11, -0.22], [0.16, -0.24]])
        elif k == "强扰模式":
            pts = np.array([[0.22, -0.18], [0.23, -0.21], [0.25, -0.13]])
        elif k == "均衡模式":
            pts = np.array([[-0.22, 0.18], [-0.18, 0.14], [-0.15, 0.11]])
        elif k == "偏置模式":
            pts = np.array([[-0.12, -0.20], [-0.15, -0.26], [-0.11, -0.28]])
        elif k == "低耗模式":
            pts = np.array([[0.11, -0.07], [0.13, -0.04], [0.21, -0.05]])
        elif k == "混合模式":
            pts = np.array([[-0.08, -0.28], [-0.13, -0.29], [-0.07, -0.25]])
        elif k == "基础模式":
            pts = np.array([[0.36, 0.18], [0.43, 0.17], [0.51, 0.15]])
        elif k == "缓冲模式":
            pts = np.array([[-0.08, 0.28], [-0.01, 0.23], [0.05, 0.24]])
        elif k == "轻载模式":
            pts = np.array([[-0.19, 0.09], [-0.16, 0.04], [-0.12, 0.02]])
        elif k == "稳态模式":
            pts = np.array([[-0.17, -0.04], [-0.11, -0.03], [-0.09, -0.07]])
        elif k == "阻尼模式":
            pts = np.array([[-0.08, 0.05], [-0.03, 0.07], [0.01, 0.11]])
        else:  # 精调
            pts = np.array([[-0.22, 0.01], [-0.19, 0.04], [-0.15, -0.01]])
        pca_pts[k] = pts

    # Offset tweaks for crisp zero-overlap cluster labels in panel c
    pca_label_pos = {
        "高载模式": (0.165, -0.305),
        "强扰模式": (0.285, -0.145),
        "均衡模式": (-0.310, 0.165),
        "偏置模式": (-0.270, -0.255),
        "低耗模式": (0.275, -0.050),
        "混合模式": (-0.105, -0.365),
        "基础模式": (0.435, 0.075),
        "缓冲模式": (0.045, 0.305),
        "轻载模式": (-0.300, 0.068),
        "稳态模式": (-0.225, -0.115),
        "阻尼模式": (-0.015, -0.075),
        "精调模式": (-0.315, -0.038),
    }

    # Panel d: 17 features (ordered top->bottom in display, reversed for barh y=0..16)
    # Top 8 = positive gray (低综合评分), Bottom 9 = negative navy (高综合评分)
    d_features = [
        ("C_类群01",  2.65, 0),
        ("S_亚类02",  2.55, 0),
        ("*S_亚类03", 2.40, 1),
        ("*C_类群04", 2.40, 1),
        ("*S_亚类05", 2.00, 3),
        ("*C_类群06", 2.00, 3),
        ("*S_亚类07", 2.00, 0),
        ("C_类群08",  1.80, 2),
        ("S_亚类09", -1.90, 4),  # Wait: in original Bacteroides is gray positive (+1.8), Akkermansia is navy (-2.0)
    ]
    # Exact 17 rows top-to-bottom matching reference Fig 2d: 9 positive gray, 8 negative navy
    d_features = [
        ("C_类群01",  2.68, 0),  # 主类群 A (teal)
        ("S_亚类02",  2.56, 0),
        ("*S_亚类03", 2.43, 1),  # 主类群 B (dark teal)
        ("*C_类群04", 2.42, 1),
        ("*S_亚类05", 2.02, 3),  # 主类群 D (maroon)
        ("*C_类群06", 2.02, 3),
        ("*S_亚类07", 1.98, 0),
        ("C_类群08",  1.95, 2),  # 主类群 C (pink)
        ("S_亚类09",  1.82, 2),
        ("S_亚类10", -1.96, 4),  # 主类群 E (olive)
        ("C_类群11", -2.14, 4),
        ("*S_亚类12",-2.36, 0),
        ("*C_类群13",-2.38, 0),
        ("*C_类群14",-2.42, 0),
        ("*S_亚类15",-2.46, 0),
        ("*S_亚类16",-2.52, 0),
        ("*C_类群17",-2.60, 0),
    ]
    # Abundance matrix (17 x 12) mimicking the dot sizes across high (0..5) vs low (6..11)
    abund = np.zeros((17, 12))
    for r in range(17):
        _, lda, p_idx = d_features[r]
        if lda > 0:
            # higher on low-score side (cols 6..11)
            abund[r, :6] = rng.uniform(0.3, 10.0, 6)
            abund[r, 6:] = rng.uniform(5.0, 48.0, 6)
            if r in (7,):  # C_类群08 Muribaculaceae prominent everywhere
                abund[r, :] = rng.uniform(16.0, 62.0, 12)
            if r in (2, 3):  # Bifido stronger on cols 8..11
                abund[r, :6] = rng.uniform(0.2, 2.8, 6)
                abund[r, 6:] = rng.uniform(10.0, 45.0, 6)
            if r in (4, 5):  # Sutterellaceae stronger on cols 6..11
                abund[r, :6] = rng.uniform(0.3, 4.5, 6)
                abund[r, 6:] = rng.uniform(10.0, 38.0, 6)
        else:
            # higher on high-score side (cols 0..5)
            abund[r, :6] = rng.uniform(8.0, 42.0, 6)
            abund[r, 6:] = rng.uniform(0.2, 9.0, 6)
            if r in (9, 10):  # Akkermansia peak at cols 2, 3, 4
                abund[r, :] = [4, 5, 55, 36, 22, 8, 5, 11, 6, 7, 6, 5]
            if r in (11, 12, 13, 14):  # Lactococcus / Strep peak at cols 0, 1
                abund[r, :] = [46, 32, 2, 1.5, 1.2, 10, 0.5, 4, 1.2, 1.5, 0.6, 0.4]
            if r in (15, 16):  # Lactobacillus strong at 0,1,5 and moderate at 8..11
                abund[r, :] = [42, 18, 8, 12, 6, 42, 1.2, 2.5, 14, 18, 12, 10]

    # Panel f: 12 time-series curves (Control vs Intervention)
    f_specs = [
        # (regime, x_days, y_ctrl, y_trt, y_max, y_ticks, pvals)
        ("缓冲模式", [7,9,11,13,15,17,19,21],
         [0.05,0.12,0.22,0.38,0.58,0.88,1.30,1.48],
         [0.05,0.11,0.24,0.44,0.82,1.38,2.08,2.85],
         4.3, [0,1,2,3,4], []),
        ("均衡模式", [7,9,11,13,15,17,19],
         [0.05,0.16,0.28,0.42,0.68,1.52,2.42],
         [0.06,0.24,0.45,0.68,1.24,1.82,2.56],
         4.2, [0,1,2,3,4], []),
        ("精调模式", [7,10,12,14,16,18,20,22,23,24],
         [0.05,0.12,0.20,0.30,0.46,0.72,1.10,1.62,2.30,3.02],
         [0.05,0.14,0.22,0.32,0.52,0.78,1.08,1.52,2.05,2.56],
         4.2, [0,1,2,3,4], []),
        ("低耗模式", [7,9,11,13,15,17,19,21],
         [0.08,0.22,0.36,0.54,0.86,1.32,1.98,2.80],
         [0.08,0.22,0.34,0.48,0.70,0.92,1.26,1.72],
         4.2, [0,1,2,3,4], []),
        ("基础模式", [8,10,12,14,16,18,20,22,23],
         [0.14,0.22,0.35,0.55,0.82,1.05,1.32,1.68,2.02],
         [0.12,0.18,0.25,0.30,0.38,0.54,0.72,0.98,1.28],
         3.2, [0,1,2,3], []),
        ("阻尼模式", [7,9,11,13,15,17,19,20,22,23],
         [0.03,0.06,0.12,0.18,0.32,0.54,0.76,0.94,1.18,1.42],
         [0.03,0.07,0.18,0.28,0.42,0.58,0.56,0.74,0.80,0.82],
         1.95, [0,0.5,1.0,1.5], []),
        ("轻载模式", [7,9,11,13,15,17,19,20,22,23,24],
         [0.02,0.06,0.14,0.28,0.42,0.58,0.78,0.98,1.18,1.42,1.68],
         [0.02,0.06,0.14,0.24,0.34,0.28,0.38,0.42,0.54,0.68,0.96],
         2.55, [0,0.5,1.0,1.5,2.0,2.5], []),
        ("强扰模式", [7,9,11,13,15,17,19,20,22,23],
         [0.03,0.07,0.14,0.26,0.38,0.56,0.72,0.95,1.18,1.32],
         [0.03,0.08,0.14,0.28,0.32,0.34,0.36,0.46,0.74,0.98],
         1.75, [0,0.5,1.0,1.5], [(17, 0.72, "0.032"), (19, 1.05, "0.016")]),
        ("稳态模式", [7,9,11,13,15,17,19,20,22,23],
         [0.04,0.08,0.12,0.16,0.34,0.68,1.02,1.48,2.14,2.68],
         [0.04,0.09,0.14,0.18,0.28,0.36,0.42,0.54,0.88,0.68],
         3.65, [0,1,2,3], [(23, 3.10, "0.016")]),
        ("混合模式", [10,12,14,16,18,19,21],
         [0.14,0.22,0.52,0.92,1.36,1.98,2.38],
         [0.14,0.20,0.44,0.58,0.82,0.90,0.74],
         3.15, [0,1,2], [(17.6, 2.02, "0.032"), (19.0, 2.38, "0.032"), (21.0, 2.75, "0.016")]),
        ("偏置模式", [10,12,14,16,18,19,21,23],
         [0.14,0.22,0.48,0.82,1.32,1.92,2.24,2.68],
         [0.14,0.20,0.46,0.68,1.04,1.22,1.34,1.32],
         3.25, [0,1,2], [(21.0, 2.66, "0.032"), (23.0, 3.04, "0.008")]),
        ("高载模式", [7,9,11,13,15,17,19,20,22],
         [0.02,0.08,0.20,0.36,0.62,1.02,1.34,1.64,2.34],
         [0.02,0.10,0.24,0.34,0.48,0.58,0.62,0.78,1.02],
         3.05, [0,1,2], [(17.0, 1.46, "0.032"), (19.0, 1.76, "0.016"), (22.0, 2.74, "0.032")]),
    ]

    # Panel g: ICI sensitivity score (ordered lowest -> highest)
    g_order = [
        ("缓冲模式", [-2.2, -1.9, -1.5, 0.2, 1.2]),
        ("均衡模式", [-0.6, -0.4, 0.0, 0.2, 0.5]),
        ("精调模式", [-0.6, -0.2, 0.4, 1.0, 1.1]),
        ("低耗模式", [-0.1, 0.4, 0.6, 1.7, 1.8]),
        ("阻尼模式", [-0.3, 0.1, 0.8, 1.4, 1.6]),
        ("基础模式", [-0.7, 0.3, 0.8, 1.2, 1.9]),
        ("轻载模式", [0.4, 0.8, 1.2, 2.5, 2.8]),
        ("强扰模式", [-1.1, 0.8, 1.3, 2.2, 3.7]),
        ("稳态模式", [0.9, 1.2, 1.6, 2.0]),
        ("混合模式", [1.0, 2.5, 3.0, 3.3]),
        ("偏置模式", [1.8, 2.9, 3.0, 4.9, 5.1]),
        ("高载模式", [0.8, 2.7, 4.9, 5.5, 6.4]),
    ]

    return regimes, abbr, phylum_data, sub_data, pca_pts, pca_label_pos, d_features, abund, f_specs, g_order


def _draw_score_wedge(fig, rect, label="综合评分"):
    ax = fig.add_axes(rect)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    poly = patches.Polygon([[0, 0], [0, 1], [1, 0]], closed=True,
                           facecolor="#D5D5D5", edgecolor="none")
    ax.add_patch(poly)
    ax.text(0.015, 0.42, label, fontsize=7.6, color="#222222", va="center", ha="left")
    ax.axis("off")


def _draw_stacked_bars(ax, data, colors, regimes, show_ylabel=True):
    # 36 bars grouped in 12 groups of 3 with slight gap between groups
    xs = []
    pos = 0.0
    for i in range(12):
        for r in range(3):
            xs.append(pos)
            pos += 0.92
        pos += 0.45
    xs = np.array(xs)
    w = 0.84

    bottom = np.zeros(36)
    for k in range(data.shape[1]):
        ax.bar(xs, data[:, k], width=w, bottom=bottom, color=colors[k],
               edgecolor="white", linewidth=0.22, align="edge")
        bottom += data[:, k]

    # Group centers for x labels
    centers = [xs[i * 3] + (xs[i * 3 + 2] - xs[i * 3] + w) / 2.0 for i in range(12)]
    ax.set_xticks(centers)
    ax.set_xticklabels(regimes, rotation=90, fontsize=6.9, color="#1A1A1A")
    ax.tick_params(axis="x", length=0, pad=2.5)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_yticklabels(["0", "20", "40", "60", "80", "100"], fontsize=6.9)
    ax.tick_params(axis="y", length=2.8, width=0.7, pad=2)
    ax.set_xlim(-0.25, pos - 0.15)
    ax.set_ylim(0, 100.5)
    if show_ylabel:
        ax.set_ylabel("相对占比 (%)", fontsize=7.8, labelpad=2.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.75)
    ax.spines["bottom"].set_linewidth(0.75)


def _draw_node_icon(ax, x, y, scale=1.0):
    """Minimal geometric black test-unit/sensor rig icon (replaces bio mouse silhouette)."""
    # Body capsule
    body = patches.FancyBboxPatch((x - 0.042 * scale, y - 0.045 * scale),
                                  0.088 * scale, 0.095 * scale,
                                  boxstyle="round,pad=0.01,rounding_size=0.035",
                                  facecolor="#1F1F1F", edgecolor="none", transform=ax.transAxes)
    ax.add_patch(body)
    # Top antenna/sensor tabs
    ax.add_patch(patches.Circle((x - 0.018 * scale, y + 0.068 * scale), 0.022 * scale,
                                facecolor="#1F1F1F", transform=ax.transAxes))
    ax.add_patch(patches.Circle((x + 0.032 * scale, y + 0.062 * scale), 0.020 * scale,
                                facecolor="#1F1F1F", transform=ax.transAxes))
    # Indicator dot
    ax.add_patch(patches.Circle((x + 0.028 * scale, y + 0.008 * scale), 0.011 * scale,
                                facecolor="#FFFFFF", transform=ax.transAxes))
    # Base rail
    ax.plot([x - 0.075 * scale, x - 0.042 * scale], [y - 0.02 * scale, y - 0.02 * scale],
            color="#1F1F1F", lw=1.6, transform=ax.transAxes, solid_capstyle="round")
    ax.plot([x - 0.065 * scale, x + 0.055 * scale], [y - 0.065 * scale, y - 0.065 * scale],
            color="#1F1F1F", lw=1.8, transform=ax.transAxes, solid_capstyle="round")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    phylum_c, sub_c, regime_c, lda_high_c, lda_low_c, ctrl_gray = _get_colors()
    (regimes, abbr, phylum_data, sub_data, pca_pts, pca_label_pos,
     d_features, abund, f_specs, g_order) = _build_data()

    # Panel c: slightly brighter/darker label tint helper handles readability
    fig = plt.figure(figsize=(11.6, 14.59), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panel letters (Nature bold lowercase)
    # ------------------------------------------------------------------
    for letter, (lx, ly) in [
        ("a", (0.010, 0.986)),
        ("b", (0.498, 0.986)),
        ("c", (0.010, 0.766)),
        ("d", (0.304, 0.766)),
        ("e", (0.010, 0.542)),
        ("f", (0.010, 0.452)),
        ("g", (0.692, 0.452)),
    ]:
        fig.text(lx, ly, letter, fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")

    # ------------------------------------------------------------------
    # Panel a: Major group stacked bar chart
    # ------------------------------------------------------------------
    ax_a = fig.add_axes([0.056, 0.864, 0.295, 0.108])
    _draw_stacked_bars(ax_a, phylum_data, phylum_c, regimes, show_ylabel=True)
    _draw_score_wedge(fig, [0.056, 0.975, 0.295, 0.0135], "综合评分")

    phylum_names = ["主类群 A", "主类群 B", "主类群 C", "主类群 D", "主类群 E"]
    handles_a = [patches.Patch(facecolor=phylum_c[k], edgecolor="none", label=phylum_names[k])
                 for k in range(4, -1, -1)]
    ax_a.legend(handles=handles_a, loc="lower left", bbox_to_anchor=(1.02, 0.04),
                frameon=False, fontsize=7.0, handlelength=1.15, handleheight=0.75,
                labelspacing=0.40, borderaxespad=0.0)

    # ------------------------------------------------------------------
    # Panel b: Fine sub-category stacked bar chart (17 entries)
    # ------------------------------------------------------------------
    ax_b = fig.add_axes([0.538, 0.864, 0.280, 0.108])
    _draw_stacked_bars(ax_b, sub_data, sub_c, regimes, show_ylabel=True)
    _draw_score_wedge(fig, [0.538, 0.975, 0.280, 0.0135], "综合评分")

    sub_names = [f"亚类 S{i+1:02d}" for i in range(16)] + ["其他"]
    handles_b = [patches.Patch(facecolor=sub_c[k], edgecolor="none", label=sub_names[k])
                 for k in range(16, -1, -1)]
    ax_b.legend(handles=handles_b, loc="upper left", bbox_to_anchor=(1.025, 1.13),
                frameon=False, fontsize=6.2, handlelength=1.08, handleheight=0.60,
                labelspacing=0.21, borderaxespad=0.0)

    # ------------------------------------------------------------------
    # Panel c: PCA scatter plot (第 15 周期)
    # ------------------------------------------------------------------
    ax_c = fig.add_axes([0.056, 0.598, 0.194, 0.154])
    ax_c.axhline(0, color="#888888", lw=0.75, ls="--", zorder=1)
    ax_c.axvline(0, color="#888888", lw=0.75, ls="--", zorder=1)
    for k in regimes:
        pts = pca_pts[k]
        ax_c.scatter(pts[:, 0], pts[:, 1], s=46, color=regime_c[k],
                     edgecolors="#111111", linewidths=0.75, zorder=3)
        lx, ly = pca_label_pos[k]
        # Darken ultra-light colors slightly for crisp text legibility
        tc = regime_c[k]
        if k == "精调模式" and not _is_recolor_mode():
            tc = "#6FA85B"
        elif k == "低耗模式" and not _is_recolor_mode():
            tc = "#A382AA"
        ax_c.text(lx, ly, abbr[k], fontsize=6.6, color=tc, fontweight="normal",
                  ha="center", va="center", zorder=4)

    ax_c.set_xlim(-0.56, 0.66)
    ax_c.set_ylim(-0.42, 0.40)
    ax_c.set_xticks([-0.5, 0, 0.5])
    ax_c.set_yticks([-0.4, -0.2, 0, 0.2, 0.4])
    ax_c.set_xticklabels(["-0.5", "0", "0.5"], fontsize=7.0)
    ax_c.set_yticklabels(["-0.4", "-0.2", "0", "0.2", "0.4"], fontsize=7.0)
    ax_c.set_xlabel("PC1 (19%)", fontsize=7.8, labelpad=3)
    ax_c.set_ylabel("PC2 (17%)", fontsize=7.8, labelpad=2)
    ax_c.set_title("第 15 周期", fontsize=8.2, pad=5, fontweight="normal")
    for sp in ax_c.spines.values():
        sp.set_linewidth(0.75)
        sp.set_color("#222222")
    ax_c.tick_params(length=2.8, width=0.7, pad=2)

    # ------------------------------------------------------------------
    # Panel d: Combined diverging LDA bar chart + bubble matrix
    # ------------------------------------------------------------------
    ax_dl = fig.add_axes([0.422, 0.510, 0.214, 0.236])
    ax_dr = fig.add_axes([0.640, 0.510, 0.244, 0.236], sharey=ax_dl)

    n_feat = len(d_features)
    ys = np.arange(n_feat)[::-1]  # row 0 at top, row 16 at bottom
    lda_vals = np.array([f[1] for f in d_features])
    bar_colors = [lda_low_c if v > 0 else lda_high_c for v in lda_vals]

    ax_dl.barh(ys, lda_vals, height=0.66, color=bar_colors, edgecolor="#222222", linewidth=0.55)
    ax_dl.axvline(0, color="#222222", lw=0.7)
    ax_dl.set_xlim(-3.0, 3.15)
    ax_dl.set_ylim(-0.65, n_feat - 0.35)
    ax_dl.set_xticks([-3, -2, -1, 0, 1, 2, 3])
    ax_dl.set_xticklabels(["-3", "-2", "-1", "0", "1", "2", "3"], fontsize=7.0)
    ax_dl.set_yticks(ys)
    ax_dl.set_yticklabels([f[0] for f in d_features], fontsize=6.7, color="#1A1A1A")
    ax_dl.set_xlabel("LDA 评分", fontsize=7.8, labelpad=3)
    ax_dl.tick_params(axis="y", length=0, pad=5)
    ax_dl.tick_params(axis="x", length=2.8, width=0.7, pad=2)
    for sp in ["left", "right", "top", "bottom"]:
        ax_dl.spines[sp].set_linewidth(0.7)
        ax_dl.spines[sp].set_color("#222222")

    # Legend above diverging bar chart
    h_high = patches.Patch(facecolor=lda_high_c, edgecolor="#222222", lw=0.6, label="高综合评分")
    h_low = patches.Patch(facecolor=lda_low_c, edgecolor="#222222", lw=0.6, label="低综合评分")
    ax_dl.legend(handles=[h_high, h_low], loc="lower center", bbox_to_anchor=(0.50, 1.03),
                 ncol=2, frameon=False, fontsize=7.1, handlelength=1.1, handleheight=0.85,
                 columnspacing=1.0)

    # Right bubble matrix (17 x 12)
    for r in range(n_feat):
        p_idx = d_features[r][2]
        c_col = phylum_c[p_idx]
        for j in range(12):
            val = abund[r, j]
            # Area scaling for clear visual hierarchy: <=1 tiny, 10 medium, 100 large
            sz = max(3.5, 1.9 * val + 2.2 * np.sqrt(val))
            sz = min(sz, 105.0)
            ax_dr.scatter(j, ys[r], s=sz, color=c_col, edgecolors="none", alpha=0.95, zorder=3)

    ax_dr.axvline(5.5, color="#B8B8B8", lw=0.65, ls="-", zorder=1)
    ax_dr.set_xlim(-0.7, 11.7)
    ax_dr.set_xticks(range(12))
    ax_dr.set_xticklabels([abbr[r] for r in regimes], rotation=48, ha="left", va="bottom", fontsize=6.5, color="#1A1A1A")
    ax_dr.xaxis.tick_top()
    ax_dr.tick_params(axis="x", length=0, pad=18)
    ax_dr.tick_params(axis="y", left=False, labelleft=False)
    for sp in ["left", "right", "top", "bottom"]:
        ax_dr.spines[sp].set_linewidth(0.7)
        ax_dr.spines[sp].set_color("#222222")

    # Grouping arrows just above the matrix border (between matrix top and rotated labels)
    ax_dr.annotate("", xy=(0.0, 1.022), xytext=(5.35, 1.022),
                   xycoords=("data", "axes fraction"), textcoords=("data", "axes fraction"),
                   arrowprops=dict(arrowstyle="<->", color="#222222", lw=0.75))
    ax_dr.text(2.68, 1.036, "高综合评分", transform=ax_dr.get_xaxis_transform(),
               fontsize=6.5, ha="center", va="bottom", color="#222222")

    ax_dr.annotate("", xy=(5.65, 1.022), xytext=(11.0, 1.022),
                   xycoords=("data", "axes fraction"), textcoords=("data", "axes fraction"),
                   arrowprops=dict(arrowstyle="<->", color="#222222", lw=0.75))
    ax_dr.text(8.32, 1.036, "低综合评分", transform=ax_dr.get_xaxis_transform(),
               fontsize=6.5, ha="center", va="bottom", color="#222222")

    # Right legend for bubble matrix (size + 主类群)
    leg_ax = fig.add_axes([0.892, 0.540, 0.100, 0.205])
    leg_ax.set_xlim(0, 1)
    leg_ax.set_ylim(0, 1)
    leg_ax.axis("off")

    leg_ax.text(0.02, 0.94, "相对占比 (%)", fontsize=7.2, color="#1A1A1A", va="center")
    for yy, sz, lbl in [(0.83, 6.0, "≤1.00"), (0.74, 24.0, "10.00"), (0.63, 78.0, "100.00")]:
        leg_ax.scatter(0.16, yy, s=sz, color="#111111", edgecolors="none")
        leg_ax.text(0.36, yy, lbl, fontsize=6.6, va="center", color="#222222")

    leg_ax.text(0.02, 0.49, "主类群", fontsize=7.2, color="#1A1A1A", va="center")
    for k, (yy, name) in enumerate(zip([0.39, 0.30, 0.21, 0.12, 0.03],
                                       ["主类群 A", "主类群 E", "主类群 C", "主类群 D", "主类群 B"])):
        idx = [0, 4, 2, 3, 1][k]
        leg_ax.scatter(0.16, yy, s=36, color=phylum_c[idx], edgecolors="none")
        leg_ax.text(0.34, yy, name, fontsize=6.6, va="center", color="#222222")

    # ------------------------------------------------------------------
    # Panel e: Experimental / Sampling Timeline Diagram
    # ------------------------------------------------------------------
    ax_e = fig.add_axes([0.014, 0.460, 0.282, 0.084])
    ax_e.set_xlim(0, 1)
    ax_e.set_ylim(0, 1)
    ax_e.axis("off")

    _draw_node_icon(ax_e, 0.105, 0.56, scale=1.08)
    ax_e.text(0.105, 0.22, "初始基准\n阶段", fontsize=6.6, ha="center", va="center", color="#222222")

    # Main arrow line
    ax_e.annotate("", xy=(0.97, 0.46), xytext=(0.19, 0.46),
                  arrowprops=dict(arrowstyle="-|>", lw=1.1, color="#1A1A1A", mutation_scale=10))
    ax_e.text(0.245, 0.62, "工况启动", fontsize=6.6, ha="center", va="bottom", color="#222222")

    milestones = [
        (0.39, "第 0 天",    "特征信号\n模块触发"),
        (0.62, "第 7–10 天", "对照或策略\n每 3 天一次"),
        (0.85, "第 20–24 天","状态与特征\n联合采集"),
    ]
    for mx, sub_lbl, top_lbl in milestones:
        ax_e.plot([mx, mx], [0.40, 0.51], color="#1A1A1A", lw=0.95)
        ax_e.text(mx, 0.60, top_lbl, fontsize=6.5, ha="center", va="bottom", color="#1A1A1A", linespacing=1.18)
        ax_e.text(mx, 0.26, sub_lbl, fontsize=6.4, ha="center", va="center", color="#222222")
    ax_e.text(0.255, 0.26, "15 周期", fontsize=6.3, ha="center", va="center", color="#444444")

    # ------------------------------------------------------------------
    # Panel f: 3 x 4 Grid of Time-Series Response Curves
    # ------------------------------------------------------------------
    left_edges = [0.048, 0.214, 0.380, 0.546]
    bottom_edges = [0.324, 0.178, 0.036]
    w_f, h_f = 0.132, 0.110

    rng_err = np.random.default_rng(7711)
    for idx, (reg, xd, yc, yt, ymax, yticks, pvals) in enumerate(f_specs):
        r, c = divmod(idx, 4)
        ax = fig.add_axes([left_edges[c], bottom_edges[r], w_f, h_f])
        xd = np.array(xd, dtype=float)
        yc = np.array(yc, dtype=float)
        yt = np.array(yt, dtype=float)
        ec = np.clip(0.06 + 0.14 * yc * rng_err.uniform(0.75, 1.25, len(yc)), 0.03, 0.58)
        et = np.clip(0.05 + 0.15 * yt * rng_err.uniform(0.75, 1.25, len(yt)), 0.03, 0.62)

        ax.errorbar(xd, yc, yerr=ec, fmt="-o", color=ctrl_gray, ecolor=ctrl_gray,
                    markersize=3.4, lw=1.1, elinewidth=0.75, capsize=1.8, capthick=0.7,
                    label="对照组", zorder=2)
        ax.errorbar(xd, yt, yerr=et, fmt="-o", color=regime_c[reg], ecolor=regime_c[reg],
                    markersize=3.4, lw=1.2, elinewidth=0.8, capsize=1.8, capthick=0.75,
                    label="干预组", zorder=3)

        for px, py, plbl in pvals:
            ax.text(px, py, plbl, fontsize=5.8, ha="center", va="bottom", color="#1A1A1A")

        ax.set_title(reg, fontsize=7.6, pad=4, fontweight="normal", color="#1A1A1A")
        ax.set_ylim(-0.04 * ymax, ymax)
        ax.set_yticks(yticks)
        ax.set_yticklabels([f"{v:g}" for v in yticks], fontsize=6.6)
        x_step = 2
        xt = np.arange(int(xd.min()), int(xd.max()) + 1, x_step)
        ax.set_xticks(xt)
        ax.set_xticklabels([str(int(v)) for v in xt], fontsize=6.5)
        ax.set_xlim(xd.min() - 0.7, xd.max() + 0.7)
        ax.tick_params(length=2.4, width=0.65, pad=2)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.7)
        ax.spines["bottom"].set_linewidth(0.7)

        if c == 0:
            ax.set_ylabel("响应规模 (a.u.)", fontsize=7.2, labelpad=2.5)

        ax.legend(loc="upper left", frameon=False, fontsize=6.2,
                  handlelength=1.4, handletextpad=0.45, borderpad=0.15, labelspacing=0.30)

    fig.text(0.362, 0.009, "注入后时间 (天)", fontsize=7.8, ha="center", va="center", color="#111111")

    # ------------------------------------------------------------------
    # Panel g: Strategy Sensitivity Score (scatter + mean ± SEM)
    # ------------------------------------------------------------------
    ax_g = fig.add_axes([0.735, 0.300, 0.190, 0.136])
    ax_g.set_title("策略敏感性评分", fontsize=8.0, pad=5, fontweight="normal", color="#1A1A1A")

    rng_g = np.random.default_rng(909)
    x_pos = np.arange(len(g_order))
    for i, (reg, vals) in enumerate(g_order):
        vals = np.array(vals, dtype=float)
        jitter = rng_g.uniform(-0.14, 0.14, size=len(vals))
        ax_g.scatter(np.full_like(vals, i) + jitter, vals, s=25,
                     color=regime_c[reg], edgecolors="#1A1A1A", linewidths=0.58, zorder=3)
        mu = vals.mean()
        sem = vals.std(ddof=1) / np.sqrt(len(vals))
        ax_g.plot([i - 0.28, i + 0.28], [mu, mu], color="#222222", lw=0.95, zorder=4)
        ax_g.errorbar(i, mu, yerr=sem, fmt="none", ecolor="#222222",
                      elinewidth=0.75, capsize=2.0, capthick=0.7, zorder=2)

    ax_g.set_xticks(x_pos)
    ax_g.set_xticklabels([abbr[x[0]] for x in g_order], rotation=48, ha="right",
                         rotation_mode="anchor", fontsize=6.4, color="#1A1A1A")
    ax_g.set_yticks([-3, 0, 3, 6])
    ax_g.set_yticklabels(["-3", "0", "3", "6"], fontsize=6.8)
    ax_g.set_ylabel("z 分数", fontsize=7.5, labelpad=2.5)
    ax_g.set_xlim(-0.7, len(g_order) - 0.3)
    ax_g.set_ylim(-3.1, 7.2)
    ax_g.tick_params(axis="x", length=0, pad=2.5)
    ax_g.tick_params(axis="y", length=2.6, width=0.7, pad=2)
    ax_g.spines["top"].set_visible(False)
    ax_g.spines["right"].set_visible(False)
    ax_g.spines["left"].set_linewidth(0.75)
    ax_g.spines["bottom"].set_linewidth(0.75)

    # Vertical arrow "响应率" on the right of panel g
    ax_g.annotate("", xy=(1.045, 0.96), xytext=(1.045, 0.04),
                  xycoords="axes fraction", textcoords="axes fraction",
                  arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=0.9, mutation_scale=9))
    ax_g.text(1.095, 0.50, "响应率", transform=ax_g.transAxes,
              rotation=90, va="center", ha="left", fontsize=7.2, color="#1A1A1A")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
