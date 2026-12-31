# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Rectangle, Polygon, Circle
import numpy as np
from scipy import stats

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


def _resolve_colors():
    """Return exact reference palette by default, or strongly recolored palette in theme mode."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        raw = list(get_palette("auto"))
        if len(raw) < 8:
            raw = raw + [raw[i % len(raw)] for i in range(8 - len(raw))]
        c_truncal = raw[0]
        c_shared = raw[1]
        c_met = raw[2]
        c_prim = raw[3]
        c_amp = raw[4]
        c_loh = raw[5]
        c_mut = raw[6]
        c_hist_a = raw[4]
        c_hist_b = raw[3]
        c_hist_o = raw[0]
        c_tx_no = raw[7]
        c_tx_yes = raw[2]
        c_dot = raw[2]
        c_dot_dark = raw[7]
        c_ci = raw[1]
        c_sig_yes = raw[4]
        c_sig_no = raw[0]
        c_rib_g = raw[2]
        c_rib_k = raw[0]
    elif cmap_env:
        cmap = plt.get_cmap(cmap_env)
        cols = [matplotlib.colors.to_hex(cmap(v)) for v in (0.10, 0.25, 0.42, 0.58, 0.72, 0.85, 0.95, 0.18)]
        c_truncal = cols[0]
        c_shared = cols[2]
        c_met = cols[5]
        c_prim = cols[3]
        c_amp = cols[6]
        c_loh = cols[1]
        c_mut = cols[4]
        c_hist_a = cols[6]
        c_hist_b = cols[1]
        c_hist_o = cols[2]
        c_tx_no = cols[0]
        c_tx_yes = cols[5]
        c_dot = cols[5]
        c_dot_dark = cols[0]
        c_ci = cols[2]
        c_sig_yes = cols[6]
        c_sig_no = cols[1]
        c_rib_g = cols[5]
        c_rib_k = cols[2]
    else:
        # Exact colors sampled from reference image
        c_truncal = "#B0B3B5"
        c_shared = "#96CBDB"
        c_met = "#17A66B"
        c_prim = "#33668C"
        c_amp = "#991646"
        c_loh = "#0567AE"
        c_mut = "#51AE94"
        c_hist_a = "#660122"
        c_hist_b = "#1A3A68"
        c_hist_o = "#B0B3B5"
        c_tx_no = "#4E060B"
        c_tx_yes = "#E75632"
        c_dot = "#E65632"
        c_dot_dark = "#3B0A0A"
        c_ci = "#C0C0C1"
        c_sig_yes = "#CA2988"
        c_sig_no = "#C3C5C4"
        c_rib_g = "#BFE5D3"
        c_rib_k = "#D8DADB"

    return {
        "empty": "#EEF0F1",
        "truncal": c_truncal,
        "shared": c_shared,
        "met": c_met,
        "prim": c_prim,
        "amp": c_amp,
        "loh": c_loh,
        "mut": c_mut,
        "hist_a": c_hist_a,
        "hist_b": c_hist_b,
        "hist_o": c_hist_o,
        "tx_no": c_tx_no,
        "tx_yes": c_tx_yes,
        "dot": c_dot,
        "dot_dark": c_dot_dark,
        "ci": c_ci,
        "sig_yes": c_sig_yes,
        "sig_no": c_sig_no,
        "rib_g": c_rib_g,
        "rib_k": c_rib_k,
        "is_recolored": bool(pal_env or custom_env or cmap_env),
    }


def _build_matrix_data(n_cols=24):
    """Build deterministic 102x24 event matrix matching Nature Fig 2 density and structure.

    Event codes: 0=empty, 1=truncal, 2=shared subclonal, 3=met-unique, 4=primary-unique
    """
    rng = np.random.default_rng(20260809)

    n_amp, n_loh, n_mut = 19, 46, 37
    labels_amp = [f"特征A{i:02d}" for i in range(1, n_amp + 1)]
    labels_loh = [f"特征B{i:02d}" for i in range(1, n_loh + 1)]
    labels_mut = [f"特征C{i:02d}" for i in range(1, n_mut + 1)]

    # Target non-empty counts per row matching reference right-hand barplot silhouette
    counts_amp = [12, 10, 10, 6, 5, 4, 4, 3, 2, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1]
    counts_loh = [
        18, 17, 17, 17, 16, 15, 16, 15, 15, 14, 15, 15, 14, 13, 13, 12, 12, 12, 12,
        12, 12, 11, 11, 11, 11, 10, 10, 10, 10, 9, 9, 9, 9, 8, 8, 8, 7, 7, 7, 7, 6,
        5, 4, 4, 3, 2,
    ]
    counts_mut = [
        23, 8, 7, 6, 6, 5, 5, 8, 4, 4, 4, 4, 3, 3, 3, 3, 3, 2, 2, 2, 2, 2, 2, 2, 2,
        2, 2, 2, 2, 2, 1, 1, 1, 1, 1, 1, 1,
    ]

    # Sample column weighting so left/middle columns are slightly denser (matching reference)
    col_w = np.array([
        1.15, 1.15, 1.25, 1.25, 1.30, 1.45, 1.15, 1.30, 1.25, 1.20, 1.15, 1.20,
        1.25, 0.95, 1.00, 0.95, 0.90, 0.95, 1.00, 0.95, 0.90, 0.95, 0.95, 0.65,
    ])
    col_w /= col_w.sum()

    def _fill_section(row_counts, probs, force_first_row_truncal=False):
        mat = np.zeros((len(row_counts), n_cols), dtype=int)
        for r, cnt in enumerate(row_counts):
            cols = rng.choice(n_cols, size=cnt, replace=False, p=col_w)
            if force_first_row_truncal and r == 0:
                ev = rng.choice([1, 2, 3, 4], size=cnt, p=[0.83, 0.04, 0.13, 0.00])
            else:
                ev = rng.choice([1, 2, 3, 4], size=cnt, p=probs)
            mat[r, cols] = ev
        return mat

    mat_amp = _fill_section(counts_amp, [0.42, 0.19, 0.20, 0.19])
    mat_loh = _fill_section(counts_loh, [0.33, 0.16, 0.36, 0.15])
    mat_mut = _fill_section(counts_mut, [0.44, 0.10, 0.31, 0.15], force_first_row_truncal=True)

    # Make row 8 (index 7, analogous to KRAS) mostly truncal gray
    nz = np.where(mat_mut[7] > 0)[0]
    for i, c in enumerate(nz):
        mat_mut[7, c] = 1 if i < len(nz) - 1 else 3

    # Biallelic hit markers inside Mut section (circle dot inside cell)
    hit_mut = np.zeros_like(mat_mut, dtype=bool)
    for r in range(n_mut):
        nz = np.where(mat_mut[r] > 0)[0]
        if len(nz) == 0:
            continue
        if r == 0:
            # First row nearly all biallelic hits
            chosen = rng.choice(nz, size=max(1, len(nz) - 4), replace=False)
            hit_mut[r, chosen] = True
        elif r < 7:
            k = max(1, int(round(len(nz) * 0.55)))
            hit_mut[r, rng.choice(nz, size=k, replace=False)] = True
        elif r == 7:
            continue  # KRAS-like row has no circle markers
        elif r < 18:
            if rng.random() < 0.65:
                hit_mut[r, rng.choice(nz, size=1, replace=False)] = True
        else:
            if rng.random() < 0.30:
                hit_mut[r, rng.choice(nz, size=1, replace=False)] = True

    return (labels_amp, mat_amp), (labels_loh, mat_loh), (labels_mut, mat_mut, hit_mut)


def _draw_callout_ribbon(ax, x0, y0_bot, y0_top, x1, y1_bot, y1_top, color, alpha=0.55):
    """Draw a smooth tapered bezier-like ribbon connecting bar segment to text callout."""
    t = np.linspace(0, 1, 40)
    s = 3 * t**2 - 2 * t**3  # smoothstep
    xs = x0 + (x1 - x0) * t
    ys_bot = y0_bot + (y1_bot - y0_bot) * s
    ys_top = y0_top + (y1_top - y0_top) * s
    verts = np.vstack([
        np.column_stack([xs, ys_top]),
        np.column_stack([xs[::-1], ys_bot[::-1]]),
    ])
    ax.add_patch(Polygon(verts, closed=True, facecolor=color, edgecolor="none", alpha=alpha, zorder=1))


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    C = _resolve_colors()
    ev_colors = {
        0: C["empty"],
        1: C["truncal"],
        2: C["shared"],
        3: C["met"],
        4: C["prim"],
    }

    # Exact reference aspect ratio: 2164 / 2267 = 0.95456
    fig = plt.figure(figsize=(9.0, 9.43), dpi=240, facecolor="#FFFFFF")

    # Invisible corner anchors to lock aspect ratio under bbox_inches='tight'
    fig.text(0.001, 0.001, ".", fontsize=0.5, color="#FFFFFF", alpha=0.01)
    fig.text(0.999, 0.999, ".", fontsize=0.5, color="#FFFFFF", alpha=0.01)

    # Panel labels (Nature bold lowercase)
    fig.text(0.010, 0.992, "a", fontsize=13.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.625, 0.992, "b", fontsize=13.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.625, 0.688, "c", fontsize=13.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.625, 0.370, "d", fontsize=13.5, fontweight="bold", ha="left", va="top", color="#111111")

    # =========================================================================
    # PANEL A: Alteration matrix + colored class sidebars + right barplot
    # =========================================================================
    sample_ids = [
        "样本3207", "样本1584", "样本8433", "样本0712", "样本2037", "样本8172",
        "样本7741", "样本4761", "样本4715", "样本3358", "样本2757", "样本6672",
        "样本6590", "样本9145", "样本2432", "样本0294", "样本3581", "样本8780",
        "样本3371", "样本9506", "样本7216", "样本7127", "样本9198", "样本4213",
    ]
    n_cols = len(sample_ids)

    # O=Other, S=Subtype2, A=Subtype1 (exact sequence from reference)
    hist_seq = list("OOSSSOOSSASSASOSASAAAAAA")
    hist_map = {"A": C["hist_a"], "S": C["hist_b"], "O": C["hist_o"]}

    # 0=NoTx, 1=Tx
    tx_seq = [0, 1, 1, 0, 0, 1, 1, 1, 1, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 1]
    tx_map = {0: C["tx_no"], 1: C["tx_yes"]}

    (labels_amp, mat_amp), (labels_loh, mat_loh), (labels_mut, mat_mut, hit_mut) = _build_matrix_data(n_cols)

    # Vertical layout in figure coordinates (matches reference proportions exactly)
    y_top = 0.974
    y_bot = 0.088
    sec_gap = 0.0040
    total_rows = len(labels_amp) + len(labels_loh) + len(labels_mut)
    row_h = (y_top - y_bot - 2 * sec_gap) / total_rows

    x_bar_left = 0.032
    x_bar_w = 0.015
    x_mat_left = 0.123
    x_mat_right = 0.512
    x_mat_w = x_mat_right - x_mat_left
    col_step = x_mat_w / n_cols
    cell_w = col_step * 0.885
    cell_h = row_h * 0.80

    x_hist_left = 0.517
    x_hist_w = 0.056

    ax_a = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=0)
    ax_a.set_xlim(0.0, 1.0)
    ax_a.set_ylim(0.0, 1.0)
    ax_a.axis("off")

    sections = [
        ("增益", C["amp"], labels_amp, mat_amp, None),
        ("缺失", C["loh"], labels_loh, mat_loh, None),
        ("变异", C["mut"], labels_mut, mat_mut, hit_mut),
    ]

    cur_y = y_top
    for sec_name, sec_col, labels, mat, hit in sections:
        n_r = len(labels)
        sec_h = n_r * row_h
        y_sec_bot = cur_y - sec_h

        # Left vertical group color bar
        ax_a.add_patch(Rectangle(
            (x_bar_left, y_sec_bot + row_h * 0.10),
            x_bar_w,
            sec_h - row_h * 0.20,
            facecolor=sec_col,
            edgecolor="none",
        ))
        ax_a.text(
            x_bar_left - 0.005,
            y_sec_bot + sec_h * 0.5,
            sec_name,
            fontsize=8.0,
            color="#222222",
            rotation=90,
            ha="right",
            va="center",
        )

        # Draw each row
        for r in range(n_r):
            yc = cur_y - (r + 0.5) * row_h
            yr_bot = yc - cell_h * 0.5

            # Row label (right-aligned next to matrix)
            ax_a.text(
                x_mat_left - 0.006,
                yc,
                labels[r],
                fontsize=4.6,
                color="#1E1E1E",
                ha="right",
                va="center",
                fontstyle="italic",
            )

            # Cells
            for c in range(n_cols):
                ev = mat[r, c]
                xc_left = x_mat_left + c * col_step + (col_step - cell_w) * 0.5
                ax_a.add_patch(Rectangle(
                    (xc_left, yr_bot),
                    cell_w,
                    cell_h,
                    facecolor=ev_colors[ev],
                    edgecolor="none",
                ))
                if hit is not None and hit[r, c]:
                    ax_a.add_patch(Circle(
                        (xc_left + cell_w * 0.5, yc),
                        radius=min(cell_w, cell_h) * 0.34,
                        facecolor=ev_colors[ev],
                        edgecolor="#1A1A1A",
                        linewidth=0.58,
                        zorder=3,
                    ))

            # Right-hand stacked horizontal bar for this row
            x_acc = x_hist_left
            bar_max_val = 20.0
            for ev_code in (1, 2, 3, 4):
                cnt = int(np.sum(mat[r] == ev_code))
                if cnt > 0:
                    seg_w = (cnt / bar_max_val) * x_hist_w
                    ax_a.add_patch(Rectangle(
                        (x_acc, yr_bot + cell_h * 0.08),
                        seg_w,
                        cell_h * 0.84,
                        facecolor=ev_colors[ev_code],
                        edgecolor="none",
                    ))
                    x_acc += seg_w

        cur_y = y_sec_bot - sec_gap

    # Top x-axis for right-hand barplot (0, 5, 10, 15)
    bar_axis_y = y_top + 0.0025
    ax_a.plot([x_hist_left, x_hist_left + (15.0 / 20.0) * x_hist_w], [bar_axis_y, bar_axis_y],
              color="#333333", lw=0.7)
    for tv in (0, 5, 10, 15):
        xt = x_hist_left + (tv / 20.0) * x_hist_w
        ax_a.plot([xt, xt], [bar_axis_y, bar_axis_y + 0.0045], color="#333333", lw=0.7)
        ax_a.text(xt, bar_axis_y + 0.006, str(tv), fontsize=6.6, color="#222222", ha="center", va="bottom")

    # Bottom annotation tracks: Subtype (亚型) & Treatment (干预)
    y_hist_row = y_bot - 0.0112
    y_tx_row = y_bot - 0.0235
    anno_h = 0.0072
    for c in range(n_cols):
        xc_left = x_mat_left + c * col_step + (col_step - cell_w) * 0.5
        ax_a.add_patch(Rectangle((xc_left, y_hist_row), cell_w, anno_h,
                                 facecolor=hist_map[hist_seq[c]], edgecolor="none"))
        ax_a.add_patch(Rectangle((xc_left, y_tx_row), cell_w, anno_h,
                                 facecolor=tx_map[tx_seq[c]], edgecolor="none"))
        # Rotated sample ID labels
        ax_a.text(
            xc_left + cell_w * 0.5,
            y_tx_row - 0.0040,
            sample_ids[c],
            fontsize=6.2,
            color="#1D1D1D",
            rotation=90,
            ha="center",
            va="top",
        )

    ax_a.text(x_mat_right + 0.006, y_hist_row + anno_h * 0.5, "亚型", fontsize=6.0, color="#1D1D1D",
              ha="left", va="center")
    ax_a.text(x_mat_right + 0.006, y_tx_row + anno_h * 0.5, "干预", fontsize=6.0, color="#1D1D1D",
              ha="left", va="center")

    # =========================================================================
    # PANEL B: Stacked bar chart of alteration fractions (%) + callout ribbons
    # =========================================================================
    ax_b = fig.add_axes([0.680, 0.728, 0.295, 0.242])
    cats = ["增益", "缺失", "变异"]
    totals = [59, 453, 196]
    # Bottom-to-top: Truncal, Shared subclonal, Primary-unique, Met-unique
    f_truncal = np.array([42.5, 32.5, 49.5])
    f_shared = np.array([18.5, 16.5, 9.0])
    f_prim = np.array([18.5, 15.0, 14.0])
    f_met = np.array([20.5, 36.0, 27.5])

    bx = np.arange(3)
    bw = 0.72
    b0 = np.zeros(3)
    ax_b.bar(bx, f_truncal, width=bw, bottom=b0, color=C["truncal"], edgecolor="none")
    b1 = b0 + f_truncal
    ax_b.bar(bx, f_shared, width=bw, bottom=b1, color=C["shared"], edgecolor="none")
    b2 = b1 + f_shared
    ax_b.bar(bx, f_prim, width=bw, bottom=b2, color=C["prim"], edgecolor="none")
    b3 = b2 + f_prim
    ax_b.bar(bx, f_met, width=bw, bottom=b3, color=C["met"], edgecolor="none")

    # Totals above bars
    for i, tot in enumerate(totals):
        ax_b.text(bx[i], 102.0, str(tot), fontsize=7.6, ha="center", va="bottom", color="#1D1D1D")

    # Highlight black boxes on the Mut bar (x=2)
    ax_b.add_patch(Rectangle((2 - bw / 2, 97.6), bw, 2.4, fill=False, edgecolor="#111111", linewidth=1.7, zorder=5))
    ax_b.add_patch(Rectangle((2 - bw / 2, 44.5), bw, 5.0, fill=False, edgecolor="#111111", linewidth=1.7, zorder=5))

    # Tapered callout ribbons
    _draw_callout_ribbon(ax_b, 2 + bw / 2, 97.6, 100.0, 3.05, 90.0, 104.5, C["rib_g"], alpha=0.85)
    _draw_callout_ribbon(ax_b, 2 + bw / 2, 44.5, 49.5, 3.05, 30.0, 63.0, C["rib_k"], alpha=0.85)

    # Callout labels (desensitized + Chinese)
    ax_b.text(3.12, 97.0, "特征C12 (E1083)", fontsize=6.8, ha="left", va="center", color="#1D1D1D")
    callout_lines = (
        "特征C12 (X813, E1061)\n"
        "特征C14 (G719, 片段A)\n"
        "特征C15 (片段B)\n"
        "特征C08 (G12C, G12D)"
    )
    ax_b.text(3.12, 47.0, callout_lines, fontsize=6.6, ha="left", va="center", color="#1D1D1D", linespacing=1.42)

    ax_b.set_xlim(-0.55, 6.20)
    ax_b.set_ylim(0, 108)
    ax_b.set_xticks(bx)
    ax_b.set_xticklabels(cats, fontsize=7.6, color="#1D1D1D")
    ax_b.set_yticks([0, 25, 50, 75, 100])
    ax_b.set_yticklabels(["0", "25", "50", "75", "100"], fontsize=7.2, color="#1D1D1D")
    ax_b.set_ylabel("事件占比 (%)", fontsize=8.0, color="#1D1D1D", labelpad=4)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_bounds(0, 100)
    ax_b.spines["bottom"].set_bounds(-0.52, 2.52)
    ax_b.spines["left"].set_color("#333333")
    ax_b.spines["bottom"].set_color("#333333")
    ax_b.spines["left"].set_linewidth(0.75)
    ax_b.spines["bottom"].set_linewidth(0.75)
    ax_b.tick_params(axis="both", length=3.0, width=0.75, color="#333333", pad=3)

    # =========================================================================
    # PANEL C: Scatter plot with linear regression & 95% confidence band
    # =========================================================================
    ax_c = fig.add_axes([0.680, 0.442, 0.285, 0.228])

    # (x, y, label, is_dark, dx, dy, ha, va)
    pts = [
        (1035, 6.0, "S3358", False, 14, 14, "left", "bottom"),
        (925,  6.0, "S0294", False, -14, 0, "right", "center"),
        (650,  5.0, "S6590", False, -14, 0, "right", "center"),
        (715,  5.0, "S2037", False, 14, 0, "left", "center"),
        (560,  4.0, "S4715", False, -14, 0, "right", "center"),
        (750,  4.0, "S9145", False, 10, 12, "left", "bottom"),
        (565,  3.0, "S3581", False, -12, 16, "center", "bottom"),
        (1200, 3.0, "S8433", False, -16, 0, "right", "center"),
        (100,  2.0, "S7127", False, 0, 14, "center", "bottom"),
        (415,  2.0, "S8172", False, -6, 16, "center", "bottom"),
        (540,  2.0, "S4761", False, 18, 16, "left", "bottom"),
        (390,  2.0, "S2757", False, 12, -16, "left", "top"),
        (610,  2.0, "S3371", False, 14, -10, "left", "top"),
        (85,   1.0, "S8780", False, 0, 22, "left", "bottom"),
        (290,  1.0, "S1584", False, 20, 12, "left", "bottom"),
        (505,  1.0, "S0712", False, 16, 6, "left", "bottom"),
        (665,  1.0, "S2432", False, 16, -2, "left", "center"),
        (165,  1.0, "S4213", True, 20, -14, "left", "top"),
        (295,  1.0, "S7741", False, 22, -26, "left", "top"),
        (35,   1.0, "S6672", False, 0, -22, "left", "top"),
        (535,  0.0, "S9198", False, 16, 6, "left", "bottom"),
        (160,  0.0, "S9506", True, 26, 0, "left", "center"),
        (40,   0.0, "S7216", False, 0, -18, "left", "top"),
        (250,  0.0, "S3207", False, 10, -26, "left", "top"),
    ]

    xs = np.array([p[0] for p in pts], dtype=float)
    ys = np.array([p[1] for p in pts], dtype=float)
    res = stats.linregress(xs, ys)
    x_grid = np.linspace(0, 1200, 120)
    y_fit = res.slope * x_grid + res.intercept
    n = len(xs)
    dof = n - 2
    y_hat = res.slope * xs + res.intercept
    s_err = np.sqrt(np.sum((ys - y_hat) ** 2) / dof)
    t_val = stats.t.ppf(0.975, dof)
    ci = t_val * s_err * np.sqrt(1.0 / n + (x_grid - xs.mean()) ** 2 / np.sum((xs - xs.mean()) ** 2))

    ax_c.fill_between(x_grid, y_fit - ci, y_fit + ci, color=C["ci"], alpha=0.80, edgecolor="none", zorder=1)
    ax_c.plot(x_grid, y_fit, color="#1F1F1F", lw=0.95, zorder=2)

    for x, y, lbl, is_dark, dx, dy, ha, va in pts:
        col = C["dot_dark"] if is_dark else C["dot"]
        ax_c.scatter([x], [y], s=26, color=col, edgecolor="none", zorder=4)

    # Carefully placed non-overlapping annotations with short leader lines where helpful
    manual_text_pos = {
        "S3358": (1110, 6.22, "center", "bottom", False),
        "S0294": (885,  6.00, "right",  "center", False),
        "S6590": (612,  5.00, "right",  "center", False),
        "S2037": (758,  5.00, "left",   "center", False),
        "S4715": (520,  4.00, "right",  "center", False),
        "S9145": (758,  4.32, "center", "bottom", False),
        "S3581": (535,  3.28, "center", "bottom", False),
        "S8433": (1152, 3.00, "right",  "center", False),
        "S7127": (100,  2.28, "center", "bottom", False),
        "S8172": (415,  2.36, "center", "bottom", False),
        "S4761": (605,  2.34, "left",   "bottom", True),
        "S2757": (468,  1.68, "left",   "center", True),
        "S3371": (668,  1.76, "left",   "center", False),
        "S8780": (-8,   1.48, "left",   "bottom", True),
        "S1584": (300,  1.38, "left",   "bottom", True),
        "S0712": (568,  1.24, "left",   "center", True),
        "S2432": (712,  0.88, "left",   "center", False),
        "S4213": (155,  1.64, "center", "bottom", True),
        "S7741": (362,  0.56, "left",   "center", True),
        "S6672": (-15,  0.48, "left",   "center", True),
        "S9198": (582,  0.14, "left",   "center", False),
        "S9506": (248,  0.18, "left",   "center", True),
        "S7216": (-12, -0.48, "left",   "center", False),
        "S3207": (312, -0.58, "left",   "center", True),
    }

    for x, y, lbl, is_dark, *_ in pts:
        tx, ty, ha, va, use_arrow = manual_text_pos[lbl]
        if use_arrow:
            ax_c.annotate(
                lbl,
                xy=(x, y),
                xytext=(tx, ty),
                fontsize=5.5,
                color="#1E1E1E",
                ha=ha,
                va=va,
                arrowprops=dict(arrowstyle="-", color="#555555", lw=0.45, shrinkA=1.0, shrinkB=2.5),
                zorder=5,
            )
        else:
            ax_c.text(tx, ty, lbl, fontsize=5.5, color="#1E1E1E", ha=ha, va=va, zorder=5)

    mant, exp = f"{res.pvalue:.1e}".split("e")
    ax_c.text(
        0.06, 0.94,
        rf"$R = {res.rvalue:.1f},\ P = {mant} \times 10^{{{int(exp)}}}$",
        transform=ax_c.transAxes,
        fontsize=7.3,
        color="#1D1D1D",
        ha="left",
        va="top",
    )

    ax_c.set_xlim(-50, 1280)
    ax_c.set_ylim(-0.88, 6.95)
    ax_c.set_xticks([0, 250, 500, 750, 1000, 1250])
    ax_c.set_xticklabels(["0", "250", "500", "750", "1,000", "1,250"], fontsize=7.0, color="#1D1D1D")
    ax_c.set_yticks([0, 2, 4, 6])
    ax_c.set_yticklabels(["0", "2", "4", "6"], fontsize=7.0, color="#1D1D1D")
    ax_c.set_xlabel("次级特有变异数", fontsize=7.9, color="#1D1D1D", labelpad=4)
    ax_c.set_ylabel("次级特有关键数", fontsize=7.9, color="#1D1D1D", labelpad=4)
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_color("#333333")
    ax_c.spines["bottom"].set_color("#333333")
    ax_c.spines["left"].set_linewidth(0.75)
    ax_c.spines["bottom"].set_linewidth(0.75)
    ax_c.tick_params(axis="both", length=3.0, width=0.75, color="#333333", pad=3)

    # =========================================================================
    # PANEL D: Horizontal stacked bar chart of signature fractions
    # =========================================================================
    ax_d = fig.add_axes([0.680, 0.214, 0.295, 0.106])

    d_labels = ["包含关键\n驱动特征", "不含关键\n驱动特征"]
    cnt_yes = np.array([11, 31], dtype=float)
    cnt_no = np.array([12, 112], dtype=float)
    d_tot = cnt_yes + cnt_no
    pct_yes = cnt_yes / d_tot * 100.0
    pct_no = cnt_no / d_tot * 100.0

    dy = np.array([0, 1])
    bh = 0.90
    ax_d.barh(dy, pct_yes, height=bh, color=C["sig_yes"], edgecolor="none")
    ax_d.barh(dy, pct_no, left=pct_yes, height=bh, color=C["sig_no"], edgecolor="none")

    for i in range(2):
        ax_d.text(pct_yes[i] * 0.5, dy[i], f"{int(cnt_yes[i])}", fontsize=7.5, color="#111111",
                  ha="center", va="center")
        ax_d.text(pct_yes[i] + pct_no[i] * 0.5, dy[i], f"{int(cnt_no[i])}", fontsize=7.5, color="#111111",
                  ha="center", va="center")

    # White thin divider between the two bars (matches reference crisp separation)
    ax_d.axhline(0.5, color="#FFFFFF", lw=1.2, zorder=3)

    # Legend above panel d bars
    ax_d.text(0.0, 1.48, "特征签名", transform=ax_d.transAxes, fontsize=7.1, color="#1D1D1D", ha="left", va="bottom")
    h_no = mpatches.Patch(facecolor=C["sig_no"], edgecolor="none", label="缺失特征签名")
    h_yes = mpatches.Patch(facecolor=C["sig_yes"], edgecolor="none", label="存在特征签名")
    ax_d.legend(
        handles=[h_no, h_yes],
        loc="lower left",
        bbox_to_anchor=(-0.02, 1.08),
        frameon=False,
        fontsize=6.9,
        handlelength=1.05,
        handleheight=1.05,
        handletextpad=0.5,
        labelspacing=0.25,
    )

    # P-value text on top-right
    ax_d.text(0.57, 1.06, "$P = 0.01557$", transform=ax_d.transAxes, fontsize=7.1, color="#1D1D1D",
              ha="center", va="bottom")

    ax_d.set_xlim(0, 100)
    ax_d.set_ylim(-0.48, 1.48)
    ax_d.set_xticks([0, 25, 50, 75, 100])
    ax_d.set_xticklabels(["0", "25", "50", "75", "100"], fontsize=7.0, color="#1D1D1D")
    ax_d.set_yticks(dy)
    ax_d.set_yticklabels(d_labels, fontsize=7.1, color="#1D1D1D", linespacing=1.18)
    ax_d.set_xlabel("亚群占比 (%)", fontsize=7.9, color="#1D1D1D", labelpad=4)
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_color("#333333")
    ax_d.spines["bottom"].set_color("#333333")
    ax_d.spines["left"].set_linewidth(0.75)
    ax_d.spines["bottom"].set_linewidth(0.75)
    ax_d.tick_params(axis="x", length=3.0, width=0.75, color="#333333", pad=3)
    ax_d.tick_params(axis="y", length=0, pad=5)

    # =========================================================================
    # BOTTOM-RIGHT UNIFIED LEGEND (3 clean columns matching reference)
    # =========================================================================
    ax_l = ax_a  # reuse full-figure clean overlay axes
    sw = 0.0128
    sh = 0.0120
    ls = 0.0150

    # Column 1: 变异类型 + 亚型分类
    lx1 = 0.606
    ly = 0.148
    ax_l.text(lx1, ly, "变异类型", fontsize=7.0, color="#1D1D1D", ha="left", va="bottom")
    for idx, (lbl, col) in enumerate([("增益", C["amp"]), ("缺失", C["loh"]), ("变异", C["mut"])]):
        yy = ly - 0.017 - idx * ls
        ax_l.add_patch(Rectangle((lx1, yy), sw, sh, facecolor=col, edgecolor="none"))
        ax_l.text(lx1 + sw + 0.0055, yy + sh * 0.48, lbl, fontsize=6.7, color="#1D1D1D", ha="left", va="center")

    ly1b = 0.072
    ax_l.text(lx1, ly1b, "亚型分类", fontsize=7.0, color="#1D1D1D", ha="left", va="bottom")
    for idx, (lbl, col) in enumerate([("亚型一", C["hist_a"]), ("亚型二", C["hist_b"]), ("其他", C["hist_o"])]):
        yy = ly1b - 0.017 - idx * ls
        ax_l.add_patch(Rectangle((lx1, yy), sw, sh, facecolor=col, edgecolor="none"))
        ax_l.text(lx1 + sw + 0.0055, yy + sh * 0.48, lbl, fontsize=6.7, color="#1D1D1D", ha="left", va="center")

    # Column 2: 事件来源 (4 solid + 4 biallelic circle markers)
    lx2 = 0.686
    ax_l.text(lx2, ly, "事件来源", fontsize=7.0, color="#1D1D1D", ha="left", va="bottom")
    ev_legend = [
        ("主干共享", C["truncal"], False),
        ("亚群共享", C["shared"], False),
        ("次级特有", C["met"], False),
        ("基线特有", C["prim"], False),
        ("主干双位点事件", C["truncal"], True),
        ("亚群双位点事件", C["shared"], True),
        ("次级双位点事件", C["met"], True),
        ("基线双位点事件", C["prim"], True),
    ]
    for idx, (lbl, col, is_dot) in enumerate(ev_legend):
        yy = ly - 0.017 - idx * ls
        if is_dot:
            ax_l.add_patch(Circle((lx2 + sw * 0.5, yy + sh * 0.5), radius=sw * 0.34,
                                  facecolor=col, edgecolor="#1A1A1A", linewidth=0.75))
        else:
            ax_l.add_patch(Rectangle((lx2, yy), sw, sh, facecolor=col, edgecolor="none"))
        ax_l.text(lx2 + sw + 0.0055, yy + sh * 0.48, lbl, fontsize=6.6, color="#1D1D1D", ha="left", va="center")

    # Column 3: 干预状态 + 关键可干预性
    lx3 = 0.856
    ax_l.text(lx3, ly, "干预状态", fontsize=7.0, color="#1D1D1D", ha="left", va="bottom")
    for idx, (lbl, col) in enumerate([("无后续干预", C["tx_no"]), ("有后续干预", C["tx_yes"])]):
        yy = ly - 0.017 - idx * ls
        ax_l.add_patch(Rectangle((lx3, yy), sw, sh, facecolor=col, edgecolor="none"))
        ax_l.text(lx3 + sw + 0.0055, yy + sh * 0.48, lbl, fontsize=6.6, color="#1D1D1D", ha="left", va="center")

    ly3b = 0.095
    ax_l.text(lx3, ly3b, "关键属性", fontsize=7.0, color="#1D1D1D", ha="left", va="bottom")
    yy_k = ly3b - 0.017
    ax_l.add_patch(Rectangle((lx3, yy_k), sw, sh, facecolor="#FFFFFF", edgecolor="#111111", linewidth=1.25))
    ax_l.text(lx3 + sw + 0.0055, yy_k + sh * 0.48, "关键可干预项", fontsize=6.6, color="#1D1D1D", ha="left", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
