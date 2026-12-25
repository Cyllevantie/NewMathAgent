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

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_pal = bool(pal_env or custom_env)

    if recolor_pal:
        raw_pal = list(get_palette("auto"))
        if len(raw_pal) < 7:
            raw_pal = (raw_pal * ((7 // max(1, len(raw_pal))) + 1))[:7]
        stage_header_colors = [raw_pal[i] for i in range(5)]
        pca_colors = [raw_pal[i] for i in range(5)]
        line_colors = [raw_pal[0], raw_pal[1]]
        bg_color = "#F4F6F8"
        label_stripe_alt = "#D9DFE6"
        label_stripe_light = "#EEF1F5"
    else:
        # Original faithful palette matching reference swatches
        stage_header_colors = ["#F4E157", "#E69B42", "#DC5326", "#D83F32", "#BF292B"]
        pca_colors = ["#EFE897", "#E5C15C", "#E77F31", "#E03B2C", "#B42225"]
        line_colors = ["#1E9D9B", "#ECA835"]
        bg_color = "#EAEAE8"
        label_stripe_alt = "#CAC9C8"
        label_stripe_light = "#E2E2E0"

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    else:
        cmap = LinearSegmentedColormap.from_list(
            "d00252_orig",
            [
                (0.00, "#413166"),
                (0.13, "#3F4A7D"),
                (0.26, "#28748D"),
                (0.39, "#3C9073"),
                (0.54, "#6FB55E"),
                (0.70, "#B9D14B"),
                (0.84, "#EBDE39"),
                (1.00, "#FAE736"),
            ],
        )

    return {
        "stage_header_colors": stage_header_colors,
        "pca_colors": pca_colors,
        "line_colors": line_colors,
        "cmap": cmap,
        "bg_color": bg_color,
        "label_stripe_alt": label_stripe_alt,
        "label_stripe_light": label_stripe_light,
    }


def _generate_heatmap_data(seed=42):
    rng = np.random.default_rng(seed)

    labels_l = [
        "C21:0", "C22:0", "C22:1", "9-C23:1", "7-C23:1", "5-C23:1", "C23:0",
        "C24:1", "C24:0", "9-C25:1", "7-C25:1", "5-C25:1", "C25:2", "C25:0",
        "meC24:0", "C26:2", "C26:0", "C27:1", "C27:2", "C27:0", "meC26:0",
    ]
    labels_hl = [
        "C29:1 (A)", "C29:1 (B)", "C29:1 (C)", "C29:2", "C29:0", "meC28:0",
        "C30:1", "C31:1 (A)", "C31:1 (B)", "C31:1 (C)", "C31:2", "C31:0",
        "meC30:0", "C32:1", "C32:2", "C33:1", "C33:2", "meC32:0", "C35:1",
        "C35:2", "C37:2",
    ]
    labels = labels_l + labels_hl
    n_rows = len(labels)  # 42

    n_stage1 = 10
    n_stage2 = 10
    n_bin = 10  # 10 samples per time point

    # Helper to populate a row across 5 time bins
    def fill_block(base_vals, noise=0.09):
        arr = np.zeros((n_rows, 5 * n_bin), dtype=float)
        for r in range(n_rows):
            for b in range(5):
                mu = base_vals[r, b]
                vals = mu + rng.normal(0.0, noise if mu > 0.25 else 0.035, size=n_bin)
                arr[r, b * n_bin : (b + 1) * n_bin] = np.clip(vals, 0.0, 2.38)
        return arr

    # Stage I & Stage II: near-zero baseline
    s1 = np.clip(0.04 + rng.normal(0.0, 0.025, size=(n_rows, n_stage1)), 0.0, 0.16)
    s1[26, -2:] = [0.65, 0.88]  # subtle teal accent in meC28:0 matching original

    s2 = np.clip(0.04 + rng.normal(0.0, 0.025, size=(n_rows, n_stage2)), 0.0, 0.16)

    # Group A (5 bins: 0h, 6h, 1d, 3d, 7d)
    mu_a = np.full((n_rows, 5), 0.05, dtype=float)
    # L group rows (0..20)
    l_profile_a = {
        0:  [0.04, 0.04, 0.05, 0.05, 0.05],   # C21:0
        1:  [0.04, 0.04, 0.22, 0.12, 0.06],   # C22:0
        2:  [0.04, 0.04, 0.06, 0.06, 0.06],   # C22:1
        3:  [0.05, 0.05, 1.30, 1.25, 1.22],   # 9-C23:1
        4:  [0.05, 0.06, 1.48, 1.56, 1.52],   # 7-C23:1
        5:  [0.05, 0.05, 1.22, 1.20, 1.18],   # 5-C23:1
        6:  [0.05, 0.05, 1.10, 1.15, 1.12],   # C23:0
        7:  [0.04, 0.05, 0.88, 0.80, 0.72],   # C24:1
        8:  [0.04, 0.04, 0.14, 0.12, 0.10],   # C24:0
        9:  [0.05, 0.05, 1.28, 1.24, 1.20],   # 9-C25:1
        10: [0.05, 0.05, 1.38, 1.40, 1.36],   # 7-C25:1
        11: [0.05, 0.05, 1.18, 1.15, 1.14],   # 5-C25:1
        12: [0.04, 0.04, 0.08, 0.07, 0.07],   # C25:2
        13: [0.05, 0.05, 1.00, 1.08, 1.10],   # C25:0
        14: [0.04, 0.04, 0.06, 0.05, 0.05],   # meC24:0
        15: [0.04, 0.04, 0.06, 0.05, 0.05],   # C26:2
        16: [0.04, 0.04, 0.06, 0.05, 0.05],   # C26:0
        17: [0.05, 0.05, 1.18, 1.35, 1.42],   # C27:1
        18: [0.05, 0.06, 1.42, 1.88, 2.08],   # C27:2
        19: [0.16, 0.08, 1.14, 1.22, 1.18],   # C27:0
        20: [0.04, 0.04, 0.06, 0.05, 0.05],   # meC26:0
    }
    hl_profile_a = {
        21: [1.15, 1.18, 1.14, 1.06, 0.96],   # C29:1 (A)
        22: [1.10, 1.12, 1.10, 0.98, 0.08],   # C29:1 (B)
        23: [1.22, 1.24, 1.20, 0.92, 0.06],   # C29:1 (C)
        24: [0.06, 0.06, 0.14, 0.10, 0.06],   # C29:2
        25: [0.92, 0.96, 1.05, 1.10, 1.08],   # C29:0
        26: [1.68, 1.72, 1.85, 1.80, 1.72],   # meC28:0
        27: [1.38, 1.40, 1.36, 1.28, 1.18],   # C30:1
        28: [1.28, 1.32, 1.28, 1.18, 0.92],   # C31:1 (A)
        29: [1.32, 1.34, 1.26, 0.92, 0.07],   # C31:1 (B)
        30: [1.30, 1.32, 1.22, 0.85, 0.06],   # C31:1 (C)
        31: [1.46, 1.48, 1.42, 1.32, 1.18],   # C31:2
        32: [0.85, 0.88, 0.82, 0.72, 0.56],   # C31:0
        33: [0.05, 0.05, 0.05, 0.05, 0.05],   # meC30:0
        34: [1.14, 1.18, 1.12, 0.92, 0.06],   # C32:1
        35: [1.24, 1.28, 1.22, 0.98, 0.06],   # C32:2
        36: [1.22, 1.25, 1.20, 0.95, 0.06],   # C33:1
        37: [1.56, 1.60, 1.54, 1.34, 0.07],   # C33:2
        38: [1.18, 1.22, 1.16, 0.96, 0.06],   # meC32:0
        39: [1.26, 1.30, 1.24, 0.88, 0.06],   # C35:1
        40: [1.28, 1.30, 1.22, 0.92, 0.06],   # C35:2
        41: [1.22, 1.25, 1.18, 0.78, 0.05],   # C37:2
    }
    for k, v in l_profile_a.items():
        mu_a[k, :] = v
    for k, v in hl_profile_a.items():
        mu_a[k, :] = v

    grp_a = fill_block(mu_a, noise=0.10)
    # Fine realistic speckles matching original visual texture
    grp_a[1, 22:29] = rng.uniform(0.18, 0.65, size=7)
    grp_a[19, 0] = 0.92
    grp_a[22, 34:39] = rng.uniform(0.04, 0.12, size=5)
    grp_a[23, 35:40] = rng.uniform(0.04, 0.12, size=5)
    grp_a[27, 33] = 0.15
    grp_a[37, 38:40] = rng.uniform(0.05, 0.15, size=2)
    grp_a[40, 38:40] = rng.uniform(0.05, 0.14, size=2)
    grp_a[41, 35:40] = rng.uniform(0.05, 0.14, size=5)
    grp_a[33, 20:50] = np.clip(0.04 + rng.normal(0.0, 0.02, size=30), 0.0, 0.12)
    grp_a[24, 2:10] = rng.uniform(0.03, 0.12, size=8)

    # Group B (5 bins: 0h, 6h, 1d, 3d, 7d)
    mu_b = np.full((n_rows, 5), 0.05, dtype=float)
    l_profile_b = {
        0:  [0.04, 0.04, 0.05, 0.05, 0.05],   # C21:0
        1:  [0.04, 0.04, 0.10, 0.06, 0.05],   # C22:0
        2:  [0.04, 0.04, 0.05, 0.05, 0.05],   # C22:1
        3:  [0.05, 0.05, 1.38, 1.48, 1.50],   # 9-C23:1
        4:  [0.05, 0.05, 1.66, 1.92, 2.04],   # 7-C23:1
        5:  [0.05, 0.05, 1.32, 1.40, 1.42],   # 5-C23:1
        6:  [0.05, 0.05, 1.18, 1.24, 1.26],   # C23:0
        7:  [0.04, 0.05, 0.90, 0.72, 0.54],   # C24:1
        8:  [0.04, 0.04, 0.08, 0.06, 0.06],   # C24:0
        9:  [0.05, 0.05, 1.36, 1.38, 1.40],   # 9-C25:1
        10: [0.05, 0.05, 1.48, 1.52, 1.54],   # 7-C25:1
        11: [0.05, 0.05, 1.24, 1.26, 1.28],   # 5-C25:1
        12: [0.04, 0.04, 0.06, 0.05, 0.05],   # C25:2
        13: [0.05, 0.05, 1.14, 1.24, 1.28],   # C25:0
        14: [0.04, 0.04, 0.05, 0.05, 0.05],   # meC24:0
        15: [0.04, 0.04, 0.05, 0.05, 0.05],   # C26:2
        16: [0.04, 0.04, 0.05, 0.05, 0.05],   # C26:0
        17: [0.05, 0.05, 0.85, 0.35, 0.14],   # C27:1
        18: [0.05, 0.05, 0.42, 0.08, 0.05],   # C27:2
        19: [0.08, 0.06, 1.12, 1.22, 1.24],   # C27:0
        20: [0.04, 0.04, 0.05, 0.05, 0.05],   # meC26:0
    }
    hl_profile_b = {
        21: [1.14, 1.16, 1.06, 0.10, 0.05],   # C29:1 (A)
        22: [1.10, 1.14, 1.04, 0.16, 0.05],   # C29:1 (B)
        23: [1.20, 1.22, 1.08, 0.62, 0.06],   # C29:1 (C)
        24: [0.06, 0.06, 0.10, 0.06, 0.05],   # C29:2
        25: [0.92, 0.96, 1.02, 1.04, 0.98],   # C29:0
        26: [1.66, 1.70, 1.76, 1.72, 1.66],   # meC28:0
        27: [1.34, 1.38, 1.28, 1.14, 1.04],   # C30:1
        28: [1.26, 1.28, 1.18, 0.38, 0.06],   # C31:1 (A)
        29: [1.28, 1.32, 1.16, 0.35, 0.05],   # C31:1 (B)
        30: [1.26, 1.30, 1.12, 0.25, 0.05],   # C31:1 (C)
        31: [1.44, 1.48, 1.38, 1.24, 1.12],   # C31:2
        32: [0.84, 0.88, 0.78, 0.45, 0.14],   # C31:0
        33: [0.05, 0.05, 0.05, 0.05, 0.05],   # meC30:0
        34: [1.14, 1.16, 0.88, 0.06, 0.05],   # C32:1
        35: [1.22, 1.24, 1.08, 0.07, 0.05],   # C32:2
        36: [1.20, 1.22, 1.06, 0.06, 0.05],   # C33:1
        37: [1.52, 1.56, 1.44, 0.82, 0.06],   # C33:2
        38: [1.16, 1.20, 1.08, 0.06, 0.05],   # meC32:0
        39: [1.24, 1.28, 1.12, 0.06, 0.05],   # C35:1
        40: [1.26, 1.30, 1.12, 0.06, 0.05],   # C35:2
        41: [1.18, 1.22, 1.04, 0.05, 0.05],   # C37:2
    }
    for k, v in l_profile_b.items():
        mu_b[k, :] = v
    for k, v in hl_profile_b.items():
        mu_b[k, :] = v

    grp_b = fill_block(mu_b, noise=0.10)
    # Fine patchy variation at 3d matching original
    grp_b[17, 30:40] = rng.uniform(0.05, 0.65, size=10)
    grp_b[17, 11:19] = rng.uniform(0.05, 0.45, size=8)
    grp_b[18, 22:28] = rng.uniform(0.05, 0.35, size=6)
    grp_b[22, 31:38] = rng.uniform(0.05, 0.82, size=7)
    grp_b[28, 30:38] = rng.uniform(0.08, 0.85, size=8)
    grp_b[29, 30:37] = rng.uniform(0.06, 0.78, size=7)
    grp_b[30, 32:37] = rng.uniform(0.05, 0.55, size=5)
    grp_b[34, 28:30] = rng.uniform(0.06, 0.14, size=2)
    grp_b[37, 30:39] = rng.uniform(0.55, 1.15, size=9)
    grp_b[37, 39] = 0.06
    grp_b[35, 36] = 0.62
    grp_b[36, 36] = 0.52

    return labels, labels_l, labels_hl, s1, s2, grp_a, grp_b


def _generate_pca_data(seed=7):
    rng = np.random.default_rng(seed)
    # Group A (circles)
    centers_a = [
        (-3.20, -0.35, 0.16, 0.12),   # 0 h
        (-2.55, -0.15, 0.18, 0.12),   # 6 h
        (-0.88, -0.34, 0.12, 0.14),   # 24 h
        (2.05,  -2.55, 0.22, 0.20),   # 3 d
        (2.75,  -2.52, 0.24, 0.22),   # 7 d
    ]
    # Group B (triangles)
    centers_b = [
        (-3.08, -0.30, 0.20, 0.13),   # 0 h
        (-2.35, -0.05, 0.20, 0.12),   # 6 h
        (-0.12,  0.82, 0.12, 0.12),   # 24 h
        (2.68,   1.76, 0.22, 0.16),   # 3 d
        (3.05,   1.96, 0.16, 0.14),   # 7 d
    ]
    pts_a = [
        np.column_stack([
            rng.normal(cx, sx, 10),
            rng.normal(cy, sy, 10),
        ])
        for cx, cy, sx, sy in centers_a
    ]
    pts_b = [
        np.column_stack([
            rng.normal(cx, sx, 10),
            rng.normal(cy, sy, 10),
        ])
        for cx, cy, sx, sy in centers_b
    ]
    return pts_a, pts_b


def build_figure(out_png: Path):
    theme = _resolve_theme()
    bg = theme["bg_color"]
    cmap = theme["cmap"]
    norm = Normalize(vmin=0.0, vmax=2.12)

    # Exact aspect ratio 1600x2286 -> 0.700
    fig = plt.figure(figsize=(7.0, 10.0), facecolor=bg)
    # Full-figure background rect so savefig(..., facecolor="#FFFFFF") retains exact #EAEAE8 canvas
    fig.patches.append(
        mpatches.Rectangle(
            (0.0, 0.0), 1.0, 1.0,
            transform=fig.transFigure,
            facecolor=bg, edgecolor="none", zorder=-10,
        )
    )

    labels, labels_l, labels_hl, s1, s2, grp_a, grp_b = _generate_heatmap_data(seed=42)
    n_rows = len(labels)  # 42

    # ==========================
    # PANEL A: Heatmap
    # ==========================
    # Panel A vertical span in figure coords
    hm_bottom = 0.356
    hm_top = 0.870
    hm_h = hm_top - hm_bottom
    row_h = hm_h / n_rows

    # Horizontal block layout (figure coordinates)
    x_s1 = (0.188, 0.244)
    x_s2 = (0.268, 0.324)
    x_ga = (0.352, 0.638)
    x_gb = (0.654, 0.940)

    # Panel A title label and top banner
    fig.text(0.012, 0.978, "A", fontsize=13.5, fontweight="bold", color="#111111", va="center", ha="left")
    banner_x0, banner_x1 = 0.048, 0.962
    banner_y = 0.966
    banner_h = 0.022
    fig.patches.append(
        mpatches.Rectangle(
            (banner_x0, banner_y), banner_x1 - banner_x0, banner_h,
            transform=fig.transFigure,
            facecolor="none", edgecolor="#222222", linewidth=0.9, zorder=3,
        )
    )
    fig.text(
        0.5 * (banner_x0 + banner_x1), banner_y + 0.5 * banner_h,
        "表面组分特征谱",
        fontsize=9.6, color="#111111", va="center", ha="center",
    )

    # Group headers for A group and B group
    hdr_y = 0.935
    hdr_h = 0.022
    for (x0, x1), gname in [(x_ga, "工况 A 组"), (x_gb, "工况 B 组")]:
        fig.patches.append(
            mpatches.Rectangle(
                (x0, hdr_y), x1 - x0, hdr_h,
                transform=fig.transFigure,
                facecolor="none", edgecolor="#222222", linewidth=0.8, zorder=3,
            )
        )
        fig.text(0.5 * (x0 + x1), hdr_y + 0.5 * hdr_h, gname, fontsize=9.0, color="#111111", va="center", ha="center")

    # Stage I & II headers
    fig.text(0.5 * (x_s1[0] + x_s1[1]), 0.903, "阶段 I", fontsize=9.0, color="#111111", va="center", ha="center")
    fig.text(0.5 * (x_s2[0] + x_s2[1]), 0.903, "阶段 II", fontsize=9.0, color="#111111", va="center", ha="center")

    # Time-point colored sub-headers under A group and B group
    time_labels = ["0 h", "6 h", "1 天", "3 天", "7 天"]
    sub_y = 0.874
    sub_h = 0.056
    for x0, x1 in (x_ga, x_gb):
        bw = (x1 - x0) / 5.0
        for i, (tl, tc) in enumerate(zip(time_labels, theme["stage_header_colors"])):
            fig.patches.append(
                mpatches.Rectangle(
                    (x0 + i * bw, sub_y), bw, sub_h,
                    transform=fig.transFigure,
                    facecolor=tc, edgecolor="none", zorder=2,
                )
            )
            txt_col = "#1A1A1A" if i <= 1 else "#FFFFFF"
            fig.text(
                x0 + (i + 0.5) * bw, sub_y + 0.5 * sub_h,
                tl, fontsize=8.4, color=txt_col,
                va="center", ha="center",
            )

    # Left group brackets & vertical labels (L group & HL group)
    l_top = hm_top - 0.001
    l_bot = hm_top - 21 * row_h + 0.001
    hl_top = hm_top - 21 * row_h - 0.001
    hl_bot = hm_bottom + 0.001
    bx_left, bx_right = 0.008, 0.032
    for y_lo, y_hi, lbl in [
        (l_bot, l_top, "低分子量组分 (L)"),
        (hl_bot, hl_top, "高分子量组分 (HL)"),
    ]:
        fig.patches.append(
            mpatches.Rectangle(
                (bx_left, y_lo), bx_right - bx_left, y_hi - y_lo,
                transform=fig.transFigure,
                facecolor="none", edgecolor="#222222", linewidth=0.85, zorder=3,
            )
        )
        fig.text(
            0.5 * (bx_left + bx_right), 0.5 * (y_lo + y_hi),
            lbl, fontsize=9.0, color="#111111",
            rotation=90, va="center", ha="center",
        )

    # Row labels with subtle alternating shaded bands
    rx0, rx1 = 0.044, 0.180
    for r, rlabel in enumerate(labels):
        y_hi = hm_top - r * row_h
        y_lo = y_hi - row_h
        stripe_col = theme["label_stripe_light"] if r % 2 == 0 else theme["label_stripe_alt"]
        fig.patches.append(
            mpatches.Rectangle(
                (rx0, y_lo), rx1 - rx0, row_h,
                transform=fig.transFigure,
                facecolor=stripe_col, edgecolor="none", zorder=1,
            )
        )
        fig.text(
            0.5 * (rx0 + rx1), 0.5 * (y_lo + y_hi),
            rlabel, fontsize=7.6, color="#1A1A1A",
            va="center", ha="center",
        )

    # Subtle separator line between L and HL row labels
    sep_y = hm_top - 21 * row_h
    fig.add_artist(
        Line2D([0.044, 0.180], [sep_y, sep_y], transform=fig.transFigure, color="#222222", lw=0.65, zorder=4)
    )

    # Helper to draw a heatmap axes block cleanly
    def draw_hm_block(x0, x1, data, n_dividers=0):
        ax = fig.add_axes([x0, hm_bottom, x1 - x0, hm_h])
        ax.imshow(
            data, aspect="auto", interpolation="nearest",
            cmap=cmap, norm=norm, origin="upper",
        )
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_color("#222222")
            sp.set_linewidth(0.55)
        # Thin horizontal gridlines between every row
        for r in range(1, n_rows):
            ax.axhline(r - 0.5, color="#1E1E1E", linewidth=0.38, zorder=3)
        # Slightly bolder divider between L and HL (row 21)
        ax.axhline(20.5, color="#111111", linewidth=0.75, zorder=4)
        # Optional vertical dividers between time bins
        if n_dividers > 0:
            step = data.shape[1] / (n_dividers + 1)
            for d in range(1, n_dividers + 1):
                ax.axvline(d * step - 0.5, color="#222222", linewidth=0.45, alpha=0.85, zorder=3)
        return ax

    draw_hm_block(x_s1[0], x_s1[1], s1, n_dividers=0)
    draw_hm_block(x_s2[0], x_s2[1], s2, n_dividers=0)
    draw_hm_block(x_ga[0], x_ga[1], grp_a, n_dividers=4)
    draw_hm_block(x_gb[0], x_gb[1], grp_b, n_dividers=4)

    # Colorbar on the right side of Panel A (aligned with upper ~36% of heatmap like original)
    cax = fig.add_axes([0.948, 0.728, 0.014, 0.146])
    grad = np.linspace(0.0, 2.12, 256).reshape(-1, 1)
    cax.imshow(
        grad, aspect="auto", origin="lower",
        cmap=cmap, norm=norm, extent=[0, 1, 0.0, 2.12],
    )
    cax.set_xticks([])
    cax.yaxis.tick_right()
    cax.set_yticks([0.0, 0.6, 1.0, 2.0])
    cax.set_yticklabels(["0.0", "0.6", "1.0", "2.0"], fontsize=8.0, color="#1A1A1A")
    cax.tick_params(axis="y", length=2.0, width=0.55, pad=2.5, color="#555555")
    for sp in cax.spines.values():
        sp.set_visible(False)

    # ==========================
    # PANEL B: PCA Scatter Plot
    # ==========================
    fig.text(0.012, 0.304, "B", fontsize=13.5, fontweight="bold", color="#111111", va="center", ha="left")
    ax_b = fig.add_axes([0.070, 0.056, 0.326, 0.236], facecolor="#E3E3E1")
    ax_b.set_axisbelow(True)
    ax_b.grid(True, which="major", color="#FFFFFF", linewidth=0.95)
    ax_b.grid(True, which="minor", color="#FFFFFF", linewidth=0.45, alpha=0.75)
    ax_b.minorticks_on()

    ax_b.axvline(0.0, color="#222222", linestyle=(0, (4, 3)), linewidth=1.0, zorder=2)
    ax_b.axhline(0.0, color="#222222", linestyle=(0, (4, 3)), linewidth=1.0, zorder=2)

    pts_a, pts_b = _generate_pca_data(seed=7)
    for i in range(5):
        col = theme["pca_colors"][i]
        ax_b.scatter(
            pts_a[i][:, 0], pts_a[i][:, 1],
            s=28, marker="o", color=col, edgecolors="none", alpha=0.95, zorder=4,
        )
        ax_b.scatter(
            pts_b[i][:, 0], pts_b[i][:, 1],
            s=36, marker="^", color=col, edgecolors="none", alpha=0.95, zorder=4,
        )

    ax_b.set_xlim(-3.85, 3.65)
    ax_b.set_ylim(-3.35, 2.35)
    ax_b.set_xticks([-2, 0, 2])
    ax_b.set_yticks([-3, -2, -1, 0, 1, 2])
    ax_b.tick_params(axis="both", which="major", labelsize=8.4, colors="#222222", length=3.2, width=0.65, pad=2.5)
    ax_b.tick_params(axis="both", which="minor", length=0)
    ax_b.set_xlabel("PC1 (61.7%)", fontsize=9.4, color="#111111", labelpad=3.5)
    ax_b.set_ylabel("PC2 (23.1%)", fontsize=9.4, color="#111111", labelpad=2.5)
    for sp in ax_b.spines.values():
        sp.set_visible(False)

    # Panel B Dual Legends cleanly outside the gray grid box on the right
    shape_handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#111111", markersize=5.2, label="工况 A 组"),
        Line2D([0], [0], marker="^", color="none", markerfacecolor="#111111", markersize=5.8, label="工况 B 组"),
    ]
    leg_shape = ax_b.legend(
        handles=shape_handles,
        loc="upper left",
        bbox_to_anchor=(1.03, 0.88),
        frameon=False,
        fontsize=8.0,
        handletextpad=0.35,
        labelspacing=0.52,
        borderaxespad=0.0,
    )
    ax_b.add_artist(leg_shape)

    time_legend_labels = ["0 h", "6 h", "24 h", "3 天", "7 天"]
    color_handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=theme["pca_colors"][i], markersize=5.5, label=time_legend_labels[i])
        for i in range(5)
    ]
    ax_b.legend(
        handles=color_handles,
        loc="upper left",
        bbox_to_anchor=(1.03, 0.57),
        frameon=False,
        fontsize=8.0,
        handletextpad=0.35,
        labelspacing=0.45,
        borderaxespad=0.0,
    )

    # ==========================
    # PANEL C: Time Series Ratio Curve
    # ==========================
    fig.text(0.526, 0.304, "C", fontsize=13.5, fontweight="bold", color="#111111", va="center", ha="left")
    ax_c = fig.add_axes([0.602, 0.088, 0.330, 0.204], facecolor=bg)

    ax_c.axhline(0.0, color="#A8A7A6", linestyle=(0, (1.5, 2.5)), linewidth=0.95, zorder=1)

    t_vals = np.array([0.0, 6.0, 24.0, 72.0, 168.0])
    y_a = np.array([7.2, 7.6, 0.9, -1.3, -1.8])
    e_a = np.array([0.28, 0.30, 0.28, 0.24, 0.22])

    y_b = np.array([7.2, 6.8, -0.4, -5.6, -7.5])
    e_b = np.array([0.25, 0.32, 0.36, 0.68, 0.28])

    col_a, col_b = theme["line_colors"][0], theme["line_colors"][1]
    ax_c.fill_between(t_vals, y_a - e_a, y_a + e_a, color=col_a, alpha=0.22, edgecolor="none", zorder=2)
    ax_c.plot(t_vals, y_a, color=col_a, linewidth=1.35, marker="o", markersize=3.4, zorder=4)

    ax_c.fill_between(t_vals, y_b - e_b, y_b + e_b, color=col_b, alpha=0.22, edgecolor="none", zorder=2)
    ax_c.plot(t_vals, y_b, color=col_b, linewidth=1.35, marker="o", markersize=3.4, zorder=3)

    ax_c.set_xlim(-6.0, 178.0)
    ax_c.set_ylim(-8.9, 9.2)
    ax_c.set_yticks([-8, -6, -4, -2, 0, 2, 4, 6, 8])
    ax_c.set_xticks([0, 6, 24, 72, 168])
    ax_c.set_xticklabels(["", "", "", "", ""])
    ax_c.tick_params(axis="y", labelsize=8.4, colors="#1A1A1A", length=3.0, width=0.65, pad=3.0)
    ax_c.tick_params(axis="x", length=3.0, width=0.65, colors="#1A1A1A")

    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_color("#222222")
    ax_c.spines["left"].set_linewidth(0.8)
    ax_c.spines["bottom"].set_color("#222222")
    ax_c.spines["bottom"].set_linewidth(0.8)

    ax_c.set_ylabel(r"$\mathrm{Log}_2$ (HL/L 组分比)", fontsize=9.2, color="#111111", labelpad=3.0)

    # Custom dual-row x-axis tick labels with generous spacing (zero overlap)
    x_pos_hr = [-2.5, 9.5, 24.0, 72.0, 168.0]
    hr_txts = ["0", "6", "24", "72", "168"]
    for xp, ht in zip(x_pos_hr, hr_txts):
        ax_c.text(
            xp, -9.85, ht,
            fontsize=7.9, color="#111111",
            ha="center", va="top", clip_on=False,
        )
    ax_c.text(182.0, -9.85, "小时", fontsize=7.9, color="#111111", ha="left", va="top", clip_on=False)

    # Second row in dark red (days) aligned under 0, 24, 72, 168
    day_pairs = [(0.0, "0"), (24.0, "1"), (72.0, "3"), (168.0, "7")]
    for xp, dt in day_pairs:
        ax_c.text(
            xp, -12.35, dt,
            fontsize=7.9, color="#B42225",
            ha="center", va="top", clip_on=False,
        )
        # Short subtle dotted red divider above day number
        ax_c.plot(
            [xp - 5.5, xp + 5.5], [-11.85, -11.85],
            color="#B42225", linestyle=":", linewidth=0.75, clip_on=False,
        )
    ax_c.text(182.0, -12.35, "天", fontsize=7.9, color="#B42225", ha="left", va="top", clip_on=False)

    fig.text(0.767, 0.017, "运行时间", fontsize=9.4, color="#111111", ha="center", va="center")

    # Legend with subtle translucent band swatch behind line + marker (ggplot2 style)
    leg_x = 112.0
    for ly, lc, ltxt in [(6.2, col_a, "工况 A 组"), (3.7, col_b, "工况 B 组")]:
        ax_c.add_patch(
            mpatches.Rectangle(
                (leg_x - 10.0, ly - 0.85), 20.0, 1.70,
                facecolor=lc, alpha=0.22, edgecolor="none", zorder=2,
            )
        )
        ax_c.plot([leg_x - 8.5, leg_x + 8.5], [ly, ly], color=lc, lw=1.35, zorder=3)
        ax_c.scatter([leg_x], [ly], color=lc, s=13, zorder=4)
        ax_c.text(leg_x + 14.0, ly, ltxt, fontsize=8.3, color="#1A1A1A", va="center", ha="left")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
