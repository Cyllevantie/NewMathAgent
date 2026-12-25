"""Standalone 1:1 pure-code replication of d00607 (Multi-panel Mutation Waterfall,
Lollipop Domains, Forest Plot, and Cohort Stacked Bar Chart — Nature style).
Chinese-localized and domain-desensitized.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.gridspec import GridSpec
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["font.size"] = 7.5


# ---------------------------------------------------------------------------
# Color palette & theme recolor hook
# ---------------------------------------------------------------------------
_PAL_ENV = os.environ.get("NMA_FIG_PALETTE", "").strip()
_CUSTOM_ENV = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
_CMAP_ENV = os.environ.get("NMA_FIG_CMAP", "").strip()
_USE_RECOLOR = bool(_PAL_ENV or _CUSTOM_ENV)


def _build_colors():
    """Return all categorical color dicts and continuous age colormap."""
    # Exact sampled reference hex colors
    cons = {
        "missense": "#30A048",    # 单点偏移
        "fs_ins": "#683C98",      # 移位插入
        "fs_del": "#1878B4",      # 移位缺失
        "inframe_del": "#B05828", # 内部缺失
        "nonsense": "#E01C24",    # 截断异常
        "splice": "#F47C20",      # 边界异常
        "multihit": "#201C20",    # 多重异常
        "hom_del": "#A4ACBC",     # 完全缺失
    }
    cls_col = {
        "M03": "#F498A0",      # pink
        "M02": "#D090B8",      # mauve/purple
        "M04": "#A4D070",      # lime green
        "M01": "#7CC4CC",      # cyan/teal
        "Multihit": "#FCD454", # yellow
        "QWT": "#D0D0D0",      # light gray
    }
    stype_col = {
        "primary": "#A7CEE3",
        "meta": "#1A79B5",
        "recur": "#32A148",
    }
    stage_col = {
        "0": "#FCF8D8",
        "I": "#B0CCE0",
        "II": "#8C94C4",
        "III": "#8854A0",
        "IV": "#7C2478",
    }
    sex_col = {
        "A": "#109C78",
        "B": "#D86024",
    }
    ulc_col = {
        "abn": "#E01C24",
        "norm": "#80C47C",
        "unk": "#A8A8A8",
    }
    site_col = {
        "R1": "#81C77F",
        "R2": "#BEAED5",
        "R3": "#FCC086",
    }
    spec_col = {
        "S1": "#883C2C",  # brown (dominant, C>T)
        "S2": "#788888",  # slate gray (C>G)
        "S3": "#6C90C8",  # blue (C>A)
        "S4": "#F89C78",  # peach (T>A)
        "S5": "#208C40",  # green (T>C)
        "S6": "#CC1874",  # magenta (T>G)
    }
    dom_col = {
        "D1": "#7CC4CC",
        "D2": "#7C98C8",
        "D3": "#D89464",
        "D4": "#FCE8A0",
        "D5": "#80C47C",
        "D6": "#BCACD4",
        "back": "#B4B0B4",
    }
    age_cmap = LinearSegmentedColormap.from_list(
        "age_ref",
        ["#FDFCE6", "#FCE595", "#FDD26E", "#F68620", "#D75A27", "#B44425", "#65280F"],
    )

    if _USE_RECOLOR:
        p = get_palette("auto")
        # Ensure we have plenty of distinct colors by cycling
        def pk(i):
            return p[i % len(p)]
        cons = {
            "missense": pk(0),
            "fs_ins": pk(1),
            "fs_del": pk(2),
            "inframe_del": pk(3),
            "nonsense": pk(4),
            "splice": pk(5),
            "multihit": pk(6),
            "hom_del": pk(7),
        }
        cls_col = {
            "M03": pk(0),
            "M02": pk(1),
            "M04": pk(2),
            "M01": pk(3),
            "Multihit": pk(4),
            "QWT": pk(8),
        }
        stype_col = {"primary": pk(2), "meta": pk(0), "recur": pk(3)}
        stage_col = {"0": pk(7), "I": pk(2), "II": pk(1), "III": pk(4), "IV": pk(5)}
        sex_col = {"A": pk(1), "B": pk(4)}
        ulc_col = {"abn": pk(0), "norm": pk(2), "unk": pk(7)}
        site_col = {"R1": pk(3), "R2": pk(5), "R3": pk(6)}
        spec_col = {
            "S1": pk(1),
            "S2": pk(3),
            "S3": pk(0),
            "S4": pk(4),
            "S5": pk(2),
            "S6": pk(5),
        }
        dom_col = {
            "D1": pk(0), "D2": pk(1), "D3": pk(2),
            "D4": pk(3), "D5": pk(4), "D6": pk(5),
            "back": "#C8CFD6",
        }
    if _CMAP_ENV:
        age_cmap = plt.get_cmap(_CMAP_ENV)

    return cons, cls_col, stype_col, stage_col, sex_col, ulc_col, site_col, spec_col, dom_col, age_cmap


# ---------------------------------------------------------------------------
# Deterministic faithful dataset matching the Nature Fig. 1 structure
# ---------------------------------------------------------------------------
N_SAMPLES = 52
SAMPLE_IDS = [
    # M01 (KIT) group: 15
    "SP41017a", "SP40965a", "SP41930d", "SP41928d", "SP40966a",
    "SP40983a", "SP40984a", "SP41011a", "SP41036a", "SP41039d",
    "SP41906a", "SP41910a", "SP41912a", "SP51940d", "SP51972a",
    # M03 (BRAF) group: 12
    "SP40963a", "SP41002a", "SP41004a", "SP41020a", "SP41025a",
    "SP41027a", "SP41895a", "SP41909a", "SP41913a", "SP41928a",
    "SP51929a", "SP51951a",
    # M02 (NRAS) group: 12
    "SP40956d", "SP40961a", "SP40972a", "SP40985a", "SP40987a",
    "SP40997a", "SP41033a", "SP41043a", "SP41901a", "SP41905a",
    "SP41915c", "SP51930a",
    # M04 (NF1) group: 7
    "SP40952a", "SP40962a", "SP40994a", "SP41032a", "SP41927d",
    "SP51932a", "SP51969a",
    # M05 (HRAS) group: 3
    "SP40974a", "SP41932d", "SP41979a",
    # M06 (SPRED1) group: 1
    "SP41900a",
    # M07 (TP53) group: 2
    "SP41046a", "SP41920a",
]
assert len(SAMPLE_IDS) == N_SAMPLES

MODULES = ["M01", "M02", "M03", "M04", "M05", "M06", "M07"]
MOD_PCT = ["16%", "14%", "13%", "9%", "4%", "3%", "3%"]


def _build_oncoprint_data():
    rng = np.random.default_rng(607)
    # 7 x 52 matrix of consequence keys ("" = unaltered)
    mat = [["" for _ in range(N_SAMPLES)] for _ in range(7)]
    # M01 (row 0): 15 samples (0..14) -> 13 missense + 2 inframe_del (split visual)
    for c in range(15):
        mat[0][c] = "missense"
    # M01 dual-color cells at cols 10, 11 (inframe_del + missense)
    dual_cells = {(0, 10): ("missense", "inframe_del"), (0, 11): ("missense", "inframe_del")}

    # M02 (row 1): col 0 + cols 27..38 (13 missense)
    mat[1][0] = "missense"
    for c in range(27, 39):
        mat[1][c] = "missense"

    # M03 (row 2): cols 15..26 (12 missense)
    for c in range(15, 27):
        mat[2][c] = "missense"

    # M04 (row 3): col 0 (nonsense) + cols 39..45
    mat[3][0] = "nonsense"
    nf1_seq = ["fs_ins", "hom_del", "fs_del", "fs_del", "fs_ins", "hom_del", "multihit"]
    for i, k in enumerate(nf1_seq):
        mat[3][39 + i] = k

    # M05 (row 4): col 39 + cols 46..48 (4 missense)
    mat[4][39] = "missense"
    for c in range(46, 49):
        mat[4][c] = "missense"

    # M06 (row 5): col 1 (fs_ins), col 39 (fs_ins), col 49 (fs_del)
    mat[5][1] = "fs_ins"
    mat[5][39] = "fs_ins"
    mat[5][49] = "fs_del"

    # M07 (row 6): col 3 (splice), col 50 (fs_del), col 51 (missense)
    mat[6][3] = "splice"
    mat[6][50] = "fs_del"
    mat[6][51] = "missense"

    # Top TMB stacked bar counts per sample (matching Fig 1 profile, max 97)
    tmb_total = np.array([
        52, 50, 32, 39, 25, 42, 23, 25, 23, 72, 92, 66, 26, 97, 46,  # 0..14 (KIT)
        23, 19, 28, 22, 16, 12, 16, 15, 31, 61, 14, 15,              # 15..26 (BRAF)
        32, 46, 54, 12, 22, 35, 30, 26, 30, 12, 14, 14,              # 27..38 (NRAS)
        29, 27, 24, 52, 25, 32, 20,                                  # 39..45 (NF1)
        19, 17, 15, 35, 25, 29,                                      # 46..51 (others)
    ], dtype=float)
    # Decompose TMB into consequences (mostly missense, small splice/nonsense/fs_del/inframe_del)
    tmb_parts = {}
    tmb_parts["fs_del"] = np.clip(rng.poisson(1.5, N_SAMPLES), 0, 5).astype(float)
    tmb_parts["inframe_del"] = np.clip(rng.poisson(0.8, N_SAMPLES), 0, 3).astype(float)
    tmb_parts["fs_ins"] = np.clip(rng.poisson(0.5, N_SAMPLES), 0, 2).astype(float)
    tmb_parts["nonsense"] = np.clip(rng.poisson(2.0, N_SAMPLES), 0, 7).astype(float)
    tmb_parts["splice"] = np.clip(rng.poisson(1.0, N_SAMPLES), 0, 4).astype(float)
    non_miss = sum(tmb_parts.values())
    tmb_parts["missense"] = np.maximum(tmb_total - non_miss, 5.0)
    # Normalize exact peak to 97
    scale = 97.0 / (sum(tmb_parts.values())[13])
    for k in tmb_parts:
        tmb_parts[k] = tmb_parts[k] * scale

    # Clinical tracks (7 x 52)
    cls_row = (["M01"] * 15) + (["M03"] * 12) + (["M02"] * 12) + (["M04"] * 7) + (["QWT"] * 6)
    # Sample type: mostly primary, some meta (blue), few recur (green)
    stype_row = ["primary"] * N_SAMPLES
    for i in [5, 13, 21, 28, 30, 31, 35, 36, 40, 44, 48, 51]:
        stype_row[i] = "meta"
    for i in [14, 27]:
        stype_row[i] = "recur"
    # Stage: mix of 0, I, II, III, IV
    stage_choices = ["0", "I", "II", "III", "IV"]
    stage_row = list(rng.choice(stage_choices, size=N_SAMPLES, p=[0.06, 0.14, 0.24, 0.36, 0.20]))
    stage_row[0], stage_row[1], stage_row[2] = "III", "III", "II"
    stage_row[13], stage_row[14] = "III", "II"
    stage_row[26], stage_row[27] = "III", "III"
    # Sex: A (teal) / B (orange)
    sex_row = list(rng.choice(["A", "B"], size=N_SAMPLES, p=[0.63, 0.37]))
    # Age: 30..95
    age_row = rng.uniform(35, 92, size=N_SAMPLES)
    age_row[[3, 7, 13, 19, 25, 34, 41, 49]] = np.array([88, 91, 85, 90, 86, 89, 84, 87])
    age_row[[5, 16, 22, 30, 38, 45]] = np.array([38, 35, 42, 39, 34, 41])
    # Ulceration: abn (red), norm (green), unk (gray)
    ulc_row = list(rng.choice(["abn", "norm", "unk"], size=N_SAMPLES, p=[0.38, 0.48, 0.14]))
    # Site: R1 (green), R2 (purple), R3 (orange)
    site_row = list(rng.choice(["R1", "R2", "R3"], size=N_SAMPLES, p=[0.68, 0.20, 0.12]))

    # Mutation spectra (6 SNV classes summing to 1.0 per sample, S1 dominant)
    spec_mat = np.zeros((6, N_SAMPLES))
    for j in range(N_SAMPLES):
        s1 = rng.uniform(0.32, 0.62)
        if j in [10, 11, 13, 15, 24]:
            s1 = rng.uniform(0.55, 0.72)
        rem = 1.0 - s1
        w = rng.dirichlet([1.6, 1.9, 1.0, 2.2, 1.1])
        spec_mat[0, j] = s1
        spec_mat[1:, j] = rem * w

    return mat, dual_cells, tmb_parts, cls_row, stype_row, stage_row, sex_row, age_row, ulc_row, site_row, spec_mat


def _draw_lollipop(ax, title, ref_id, xmax, xticks, ymax, yticks, domains, lollipops, cons, dom_col, note=None):
    """Draw one crisp Nature-style domain lollipop subplot."""
    ax.set_xlim(-xmax * 0.04, xmax * 1.04)
    ax.set_ylim(-ymax * 0.36, ymax * 1.24)

    # Backbone gray bar
    bar_y, bar_h = 0.0, ymax * 0.13
    ax.add_patch(mpatches.Rectangle((0, bar_y - bar_h / 2), xmax, bar_h,
                                    facecolor=dom_col["back"], edgecolor="#333333", lw=0.6, zorder=2))

    # Colored domains
    for d_start, d_end, d_key, d_label, d_fs in domains:
        h_dom = bar_h * 1.55
        ax.add_patch(mpatches.Rectangle((d_start, bar_y - h_dom / 2), d_end - d_start, h_dom,
                                        facecolor=dom_col[d_key], edgecolor="#333333", lw=0.6, zorder=3))
        if d_label:
            ax.text((d_start + d_end) / 2, bar_y, d_label, ha="center", va="center",
                    fontsize=d_fs, color="#1A1A1A", zorder=4)

    # Lollipop stems, circles, and leader labels
    for x, y, c_key, label, dx_lbl, dy_lbl, ha_lbl, txt_color in lollipops:
        ax.plot([x, x], [bar_y + bar_h * 0.77, y], color="#666666", lw=0.65, zorder=1)
        ax.scatter([x], [y], s=18, facecolor=cons[c_key], edgecolor="#222222", lw=0.45, zorder=5)
        if label:
            lx = x + dx_lbl * xmax
            ly = y + dy_lbl * ymax
            if abs(dx_lbl) > 0.015 or abs(dy_lbl) > 0.04:
                ax.plot([x, lx], [y, ly], color="#555555", lw=0.45, zorder=4)
            ax.text(lx, ly, label, ha=ha_lbl, va="center", fontsize=5.8,
                    color=txt_color, zorder=6)

    # Title (left-aligned above)
    ax.text(0.0, 1.03, f"$\\mathit{{{title}}}$  ({ref_id})", transform=ax.transAxes,
            ha="left", va="bottom", fontsize=7.6, color="#111111")
    if note:
        ax.text(0.99, 0.99, note, transform=ax.transAxes,
                ha="right", va="top", fontsize=5.9, color="#333333")

    # Axes styling: crisp bottom and left spines offset slightly
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.75)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_linewidth(0.75)
    ax.spines["bottom"].set_color("#222222")
    ax.spines["left"].set_bounds(1, ymax)
    ax.spines["bottom"].set_bounds(0, xmax)
    ax.spines["bottom"].set_position(("data", -ymax * 0.14))

    ax.set_yticks(yticks)
    ax.set_yticklabels([str(t) for t in yticks], fontsize=6.8)
    ax.set_xticks(xticks)
    ax.set_xticklabels([f"{t:,}" for t in xticks], fontsize=6.6, rotation=40, ha="right")
    ax.tick_params(axis="both", length=2.8, width=0.7, pad=2, color="#222222")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00607.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cons, cls_col, stype_col, stage_col, sex_col, ulc_col, site_col, spec_col, dom_col, age_cmap = _build_colors()
    (mat, dual_cells, tmb_parts, cls_row, stype_row, stage_row,
     sex_row, age_row, ulc_row, site_row, spec_mat) = _build_oncoprint_data()

    # Exact aspect ratio of reference 2168 x 1776 = 1.2207
    fig = plt.figure(figsize=(12.207, 10.0), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Manual normalized coordinates for pixel-accurate 1:1 Nature layout
    # ------------------------------------------------------------------
    # Panel a horizontal bounds
    ax_left = 0.056
    ax_w = 0.718
    rbar_left = ax_left + ax_w + 0.025
    rbar_w = 0.172

    # Panel a vertical bounds (from top to bottom)
    tmb_y, tmb_h = 0.900, 0.062
    mat_y, mat_h = 0.772, 0.123
    clin_y, clin_h = 0.634, 0.127
    spec_y, spec_h = 0.554, 0.068

    # Panel a label
    fig.text(0.012, 0.984, "a", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    # ----- 1) Top TMB stacked bar plot -----
    ax_tmb = fig.add_axes([ax_left, tmb_y, ax_w, tmb_h])
    xs = np.arange(N_SAMPLES)
    bottom = np.zeros(N_SAMPLES)
    tmb_order = ["fs_del", "inframe_del", "fs_ins", "missense", "nonsense", "splice"]
    for k in tmb_order:
        vals = tmb_parts[k]
        ax_tmb.bar(xs, vals, bottom=bottom, width=0.84, color=cons[k], edgecolor="none", linewidth=0)
        bottom += vals
    ax_tmb.set_xlim(-0.55, N_SAMPLES - 0.45)
    ax_tmb.set_ylim(0, 106)
    ax_tmb.set_yticks([0, 97])
    ax_tmb.set_yticklabels(["0", "97"], fontsize=7.0)
    ax_tmb.set_xticks([])
    ax_tmb.spines["top"].set_visible(False)
    ax_tmb.spines["right"].set_visible(False)
    ax_tmb.spines["bottom"].set_visible(False)
    ax_tmb.spines["left"].set_linewidth(0.75)
    ax_tmb.spines["left"].set_bounds(0, 97)
    ax_tmb.tick_params(axis="y", length=2.6, width=0.7, pad=2)
    ax_tmb.text(0.0, 1.05, "非同义扰动负荷", transform=ax_tmb.transAxes,
                ha="left", va="bottom", fontsize=7.6, color="#111111")

    # ----- 2) OncoPrint Matrix (7 x 52) -----
    ax_mat = fig.add_axes([ax_left, mat_y, ax_w, mat_h])
    ax_mat.set_xlim(-0.5, N_SAMPLES - 0.5)
    ax_mat.set_ylim(6.5, -0.5)
    for r in range(7):
        for c in range(N_SAMPLES):
            if (r, c) in dual_cells:
                c_top, c_bot = dual_cells[(r, c)]
                ax_mat.add_patch(mpatches.Rectangle((c - 0.44, r - 0.48), 0.88, 0.48,
                                                    facecolor=cons[c_top], edgecolor="none"))
                ax_mat.add_patch(mpatches.Rectangle((c - 0.44, r), 0.88, 0.48,
                                                    facecolor=cons[c_bot], edgecolor="none"))
            elif mat[r][c]:
                ax_mat.add_patch(mpatches.Rectangle((c - 0.44, r - 0.48), 0.88, 0.96,
                                                    facecolor=cons[mat[r][c]], edgecolor="none"))
    ax_mat.set_yticks(np.arange(7))
    ax_mat.set_yticklabels([f"$\\mathit{{{m}}}$" for m in MODULES], fontsize=7.8, color="#111111")
    ax_mat.set_xticks([])
    ax_mat.tick_params(axis="y", length=0, pad=3)
    for sp in ax_mat.spines.values():
        sp.set_visible(False)
    fig.text(0.015, mat_y + mat_h / 2, "核心节点", fontsize=7.8, rotation=90,
             ha="center", va="center", color="#111111")

    # ----- 3) Right stacked horizontal bar chart (consequences + spectra) -----
    ax_rb = fig.add_axes([rbar_left, mat_y, rbar_w, mat_h])
    ax_rb.set_xlim(0, 15.2)
    ax_rb.set_ylim(6.5, -0.5)
    # Per-row consequences breakdown (total = [15, 13, 12, 8, 4, 3, 3])
    row_cons = [
        [("inframe_del", 2), ("missense", 12), ("fs_del", 1)],
        [("missense", 13)],
        [("missense", 12)],
        [("nonsense", 1), ("fs_ins", 2), ("fs_del", 2), ("hom_del", 2), ("multihit", 1)],
        [("missense", 4)],
        [("fs_ins", 2), ("fs_del", 1)],
        [("splice", 1), ("fs_del", 1), ("missense", 1)],
    ]
    # Per-row spectra breakdown (lower thin sub-bar matching exact widths)
    row_spec = [
        [("S1", 2.0), ("S4", 2.8), ("S5", 5.2), ("S6", 1.8), ("S2", 1.2), ("S3", 1.2), ("fs_del", 0.8)],
        [("S1", 5.0), ("S4", 1.2), ("S1", 1.8), ("S5", 4.0), ("S3", 1.0)],
        [("S1", 4.8), ("S4", 5.4), ("S5", 1.8)],
        [("S1", 1.4), ("S4", 1.4), ("S5", 1.8), ("S3", 1.4), ("fs_del", 2.0)],
        [("S1", 1.6), ("S5", 2.4)],
        [("S1", 1.2), ("S3", 0.8), ("fs_ins", 1.0)],
        [("S1", 1.0), ("S4", 1.0), ("S5", 1.0)],
    ]
    for r in range(7):
        left = 0.0
        for ck, w in row_cons[r]:
            ax_rb.barh(r - 0.22, w, left=left, height=0.43, color=cons[ck], edgecolor="none")
            if r == 3 and ck == "hom_del":
                ax_rb.text(left + 0.5, r - 0.22, "*", ha="center", va="center", fontsize=8.0, color="#111111")
                ax_rb.text(left + 1.5, r - 0.22, "*", ha="center", va="center", fontsize=8.0, color="#111111")
            left += w
        left = 0.0
        for sk, w in row_spec[r]:
            col = spec_col[sk] if sk in spec_col else cons[sk]
            ax_rb.barh(r + 0.22, w, left=left, height=0.41, color=col, edgecolor="none")
            left += w

    ax_rb.set_yticks(np.arange(7))
    ax_rb.set_yticklabels(MOD_PCT, fontsize=7.4, color="#111111")
    ax_rb.tick_params(axis="y", length=0, pad=2.5)
    ax_rb.xaxis.tick_top()
    ax_rb.set_xticks([0, 15])
    ax_rb.set_xticklabels(["0", "15"], fontsize=7.2)
    ax_rb.tick_params(axis="x", length=0, pad=2)
    for sp in ax_rb.spines.values():
        sp.set_visible(False)

    # Header text above right bar
    fig.text(rbar_left + rbar_w * 0.44, tmb_y + tmb_h + 0.005, "样本数量",
             ha="center", va="bottom", fontsize=7.8, color="#111111")
    fig.text(rbar_left + rbar_w * 0.44, tmb_y + tmb_h * 0.50,
             "上条：变异后果类型\n下条：事件频谱分布",
             ha="center", va="center", fontsize=6.7, color="#222222", linespacing=1.35)

    # Mini "事件频谱" legend tucked cleanly in the bottom-right empty space of ax_rb
    spec_mini_items = [
        ("谱A", spec_col["S1"]), ("谱D", spec_col["S4"]), ("缺失", cons["hom_del"]),
        ("谱B", spec_col["S2"]), ("谱E", spec_col["S5"]), ("插入", cons["fs_ins"]),
        ("谱C", spec_col["S3"]), ("谱F", spec_col["S6"]),
    ]
    sm_x0 = rbar_left + 0.044
    sm_y0 = mat_y + 0.036
    fig.text(sm_x0, sm_y0 + 0.002, "事件频谱", fontsize=6.6, color="#111111", ha="left", va="bottom")
    for idx, (lbl, col) in enumerate(spec_mini_items):
        ci, ri = divmod(idx, 3)
        xp = sm_x0 + ci * 0.045
        yp = sm_y0 - (ri + 1) * 0.0138
        fig.patches.append(mpatches.Rectangle((xp, yp), 0.0082, 0.0102, transform=fig.transFigure,
                                              facecolor=col, edgecolor="#333333", lw=0.35))
        fig.text(xp + 0.011, yp + 0.0051, lbl, fontsize=5.9, va="center", ha="left", color="#222222")

    # ----- 4) 7 Clinical annotation tracks -----
    ax_cl = fig.add_axes([ax_left, clin_y, ax_w, clin_h])
    ax_cl.set_xlim(-0.5, N_SAMPLES - 0.5)
    ax_cl.set_ylim(7, 0)
    norm_age = Normalize(vmin=30, vmax=95)
    for c in range(N_SAMPLES):
        ax_cl.add_patch(mpatches.Rectangle((c - 0.48, 0), 0.96, 0.97, facecolor=cls_col[cls_row[c]], edgecolor="none"))
        ax_cl.add_patch(mpatches.Rectangle((c - 0.48, 1), 0.96, 0.97, facecolor=stype_col[stype_row[c]], edgecolor="none"))
        ax_cl.add_patch(mpatches.Rectangle((c - 0.48, 2), 0.96, 0.97, facecolor=stage_col[stage_row[c]], edgecolor="none"))
        ax_cl.add_patch(mpatches.Rectangle((c - 0.48, 3), 0.96, 0.97, facecolor=sex_col[sex_row[c]], edgecolor="none"))
        ax_cl.add_patch(mpatches.Rectangle((c - 0.48, 4), 0.96, 0.97, facecolor=age_cmap(norm_age(age_row[c])), edgecolor="none"))
        ax_cl.add_patch(mpatches.Rectangle((c - 0.48, 5), 0.96, 0.97, facecolor=ulc_col[ulc_row[c]], edgecolor="none"))
        ax_cl.add_patch(mpatches.Rectangle((c - 0.48, 6), 0.96, 0.97, facecolor=site_col[site_row[c]], edgecolor="none"))

    ax_cl.set_xticks([])
    ax_cl.yaxis.tick_right()
    ax_cl.set_yticks(np.arange(7) + 0.5)
    ax_cl.set_yticklabels([
        "扰动亚型分类",
        "样本来源类型",
        "运行阶段分级",
        "属性分组",
        "检测周期(年)",
        "表面状态",
        "初始部署位置",
    ], fontsize=7.4, color="#111111")
    ax_cl.tick_params(axis="y", length=0, pad=5)
    for sp in ax_cl.spines.values():
        sp.set_visible(False)

    # ----- 5) Mutation spectra (SNVs) 100% stacked bar -----
    ax_sp = fig.add_axes([ax_left, spec_y, ax_w, spec_h])
    b = np.zeros(N_SAMPLES)
    # Stack bottom-to-top: S3 (blue), S2 (gray), S1 (brown), S4 (peach), S5 (green), S6 (magenta)
    sp_order = ["S3", "S2", "S1", "S4", "S5", "S6"]
    sp_idx = {"S1": 0, "S2": 1, "S3": 2, "S4": 3, "S5": 4, "S6": 5}
    for sk in sp_order:
        vals = spec_mat[sp_idx[sk]]
        ax_sp.bar(xs, vals, bottom=b, width=0.84, color=spec_col[sk], edgecolor="none")
        b += vals
    ax_sp.set_xlim(-0.55, N_SAMPLES - 0.45)
    ax_sp.set_ylim(0, 1.0)
    ax_sp.set_yticks([])
    ax_sp.set_xticks(xs)
    ax_sp.set_xticklabels(SAMPLE_IDS, rotation=90, fontsize=5.8, color="#222222")
    ax_sp.tick_params(axis="x", length=0, pad=2.5)
    for sp in ax_sp.spines.values():
        sp.set_visible(False)

    # Spectra legend directly right of ax_sp
    sp_leg_x = ax_left + ax_w + 0.008
    sp_leg_y = spec_y + spec_h
    fig.text(sp_leg_x, sp_leg_y - 0.002, "特征谱分布 (单点)", fontsize=7.4, ha="left", va="top", color="#111111")
    sp_leg_items = [
        ("谱A", spec_col["S1"]), ("谱D", spec_col["S4"]),
        ("谱B", spec_col["S2"]), ("谱E", spec_col["S5"]),
        ("谱C", spec_col["S3"]), ("谱F", spec_col["S6"]),
    ]
    for idx, (lbl, col) in enumerate(sp_leg_items):
        ci, ri = divmod(idx, 3)
        xp = sp_leg_x + ci * 0.048
        yp = sp_leg_y - 0.029 - ri * 0.0155
        fig.patches.append(mpatches.Rectangle((xp, yp), 0.009, 0.0115, transform=fig.transFigure,
                                              facecolor=col, edgecolor="#333333", lw=0.35))
        fig.text(xp + 0.012, yp + 0.0058, lbl, fontsize=6.5, va="center", ha="left", color="#222222")
    fig.text(sp_leg_x, spec_y - 0.026, "样本编号", fontsize=7.4, ha="left", va="top", color="#111111")

    # ----- 6) Legend strip below panel a -----
    leg_y = 0.472
    def draw_leg_block(x0, title, items, ncols=1, col_w=0.068):
        fig.text(x0, leg_y, title, fontsize=7.2, color="#111111", ha="left", va="bottom")
        for idx, (lbl, col) in enumerate(items):
            nrows = (len(items) + ncols - 1) // ncols
            ci = idx // nrows
            ri = idx % nrows
            xp = x0 + ci * col_w
            yp = leg_y - 0.016 - ri * 0.0148
            fig.patches.append(mpatches.Rectangle((xp, yp), 0.0082, 0.0108, transform=fig.transFigure,
                                                  facecolor=col, edgecolor="#333333", lw=0.45))
            fig.text(xp + 0.011, yp + 0.0054, lbl, fontsize=6.4, va="center", ha="left", color="#222222")

    draw_leg_block(0.012, "扰动亚型分类", [
        ("M03", cls_col["M03"]), ("M02", cls_col["M02"]), ("M04", cls_col["M04"]),
        ("M01", cls_col["M01"]), ("复合型", cls_col["Multihit"]), ("基线型", cls_col["QWT"]),
    ], ncols=2, col_w=0.056)

    draw_leg_block(0.145, "变异后果类型", [
        ("移位插入", cons["fs_ins"]), ("内部缺失", cons["inframe_del"]),
        ("移位缺失", cons["fs_del"]), ("单点偏移", cons["missense"]),
        ("截断异常", cons["nonsense"]), ("边界异常", cons["splice"]),
        ("多重异常", cons["multihit"]), ("完全缺失", cons["hom_del"]),
    ], ncols=2, col_w=0.095)

    draw_leg_block(0.365, "样本来源类型", [
        ("原始样本", stype_col["primary"]),
        ("次级迁移", stype_col["meta"]),
        ("复发周期", stype_col["recur"]),
    ], ncols=1)

    draw_leg_block(0.468, "运行阶段分级", [
        ("阶段0", stage_col["0"]), ("阶段I", stage_col["I"]), ("阶段II", stage_col["II"]),
        ("阶段III", stage_col["III"]), ("阶段IV", stage_col["IV"]),
    ], ncols=2, col_w=0.056)

    draw_leg_block(0.592, "属性分组", [
        ("A组", sex_col["A"]), ("B组", sex_col["B"]),
    ], ncols=1)

    draw_leg_block(0.668, "表面状态", [
        ("异常态", ulc_col["abn"]), ("正常态", ulc_col["norm"]), ("未知态", ulc_col["unk"]),
    ], ncols=1)

    draw_leg_block(0.758, "初始部署位置", [
        ("区域一", site_col["R1"]), ("区域二", site_col["R2"]), ("区域三", site_col["R3"]),
    ], ncols=1)

    # Centered Age colorbar below legend strip
    cb_ax = fig.add_axes([0.395, 0.396, 0.275, 0.014])
    grad = np.linspace(0, 1, 256).reshape(1, -1)
    cb_ax.imshow(grad, aspect="auto", cmap=age_cmap)
    cb_ax.set_xticks([])
    cb_ax.set_yticks([])
    for sp in cb_ax.spines.values():
        sp.set_linewidth(0.6)
        sp.set_color("#444444")
    fig.text(0.362, 0.403, "检测周期(年)", fontsize=7.0, ha="right", va="center", color="#111111")
    fig.text(0.390, 0.403, "30", fontsize=7.0, ha="right", va="center", color="#111111")
    fig.text(0.675, 0.403, "95", fontsize=7.0, ha="left", va="center", color="#111111")

    # ==================================================================
    # Panel b: 2x2 Lollipop Domain Diagrams (bottom-left)
    # ==================================================================
    fig.text(0.012, 0.368, "b", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    # M01 (KIT)
    ax_b1 = fig.add_axes([0.042, 0.242, 0.192, 0.095])
    _draw_lollipop(
        ax_b1, "M01", "REF-001", 976, [0, 200, 400, 600, 800, 976], 5, [1, 5],
        domains=[
            (30, 118, "D1", "D1", 5.6),
            (215, 305, "D2", "D2", 5.6),
            (315, 405, "D3", "D3", 5.5),
            (415, 505, "D4", "D4", 5.6),
            (555, 760, "D5", "核心功能区 K", 4.7),
            (765, 935, "D6", "催化亚区", 4.7),
        ],
        lollipops=[
            (559, 1.35, "missense", "P559", -0.06, 0.02, "right", "#111111"),
            (565, 2.05, "inframe_del", "Δ560-758", -0.06, 0.09, "right", "#111111"),
            (576, 5.0, "missense", "P576", -0.03, 0.0, "right", "#111111"),
            (579, 3.05, "inframe_del", "Δ579", 0.04, 0.03, "left", "#111111"),
            (634, 1.45, "missense", "P634", 0.05, 0.04, "left", "#111111"),
            (642, 5.0, "missense", "P642", 0.03, 0.0, "left", "#111111"),
            (820, 1.45, "missense", "P820", 0.04, 0.02, "left", "#111111"),
        ],
        cons=cons, dom_col=dom_col,
    )

    # M02 (NRAS)
    ax_b2 = fig.add_axes([0.278, 0.242, 0.192, 0.095])
    _draw_lollipop(
        ax_b2, "M02", "REF-002", 189, [0, 50, 100, 150, 189], 5, [1, 5],
        domains=[
            (5, 165, "D5", "主控响应域", 5.8),
        ],
        lollipops=[
            (12, 3.0, "missense", "P12a", -0.02, 0.10, "center", "#111111"),
            (12.8, 2.2, "missense", "P12b", 0.03, 0.02, "left", "#111111"),
            (13.6, 1.35, "missense", "P13", 0.03, 0.0, "left", "#111111"),
            (61, 5.0, "missense", "P61a", 0.03, 0.0, "left", "#111111"),
            (61, 2.4, "missense", "P61b", 0.03, 0.0, "left", "#111111"),
            (61, 1.35, "missense", "P61c", 0.03, 0.0, "left", "#111111"),
        ],
        cons=cons, dom_col=dom_col,
    )

    # M03 (BRAF)
    ax_b3 = fig.add_axes([0.042, 0.088, 0.192, 0.095])
    _draw_lollipop(
        ax_b3, "M03", "REF-003", 766, [0, 200, 400, 600, 766], 11, [1, 11],
        domains=[
            (155, 225, "D3", "结合", 4.9),
            (235, 285, "D4", "C1", 5.2),
            (460, 718, "D6", "调节催化复合域", 5.4),
        ],
        lollipops=[
            (597, 1.8, "missense", "P597", 0.04, 0.02, "left", "#111111"),
            (600, 11.0, "missense", "P600", 0.04, 0.0, "left", "#111111"),
        ],
        cons=cons, dom_col=dom_col,
    )

    # M04 (NF1)
    ax_b4 = fig.add_axes([0.278, 0.088, 0.192, 0.095])
    _draw_lollipop(
        ax_b4, "M04", "REF-004", 2839, [0, 500, 1000, 1500, 2000, 2500, 2839], 5, [1, 5],
        domains=[
            (1200, 1560, "D5", "调节区", 4.8),
            (1590, 1740, "D6", "S4", 4.6),
        ],
        lollipops=[
            (240, 2.0, "splice", "边界异常", -0.02, 0.25, "center", "#4A48A8"),
            (340, 1.8, "fs_del", "I340*", 0.04, 0.18, "left", "#111111"),
            (395, 1.4, "nonsense", "K395*", 0.06, 0.0, "left", "#111111"),
            (1186, 1.8, "fs_del", "P1186*", 0.02, 0.24, "center", "#111111"),
            (1292, 1.8, "fs_ins", "P1292*", 0.06, 0.0, "left", "#4A48A8"),
            (2207, 1.6, "nonsense", "P2207*", -0.03, 0.18, "right", "#111111"),
            (2341, 1.8, "fs_del", "P2341*", 0.03, 0.22, "left", "#111111"),
        ],
        cons=cons, dom_col=dom_col, note="*两处完全缺失",
    )

    # Panel b legend centered underneath 2x2 grid
    fig.text(0.055, 0.031, "异常类型图例", fontsize=7.0, ha="left", va="center", color="#111111")
    b_leg = [
        ("单点偏移", cons["missense"]), ("边界异常", cons["splice"]),
        ("移位缺失", cons["fs_del"]), ("截断异常", cons["nonsense"]),
        ("内部缺失", cons["inframe_del"]), ("移位插入", cons["fs_ins"]),
    ]
    for idx, (lbl, col) in enumerate(b_leg):
        ci, ri = divmod(idx, 2)
        xp = 0.145 + ci * 0.105
        yp = 0.031 - ri * 0.017
        fig.patches.append(mpatches.Circle((xp, yp), radius=0.0036, transform=fig.transFigure,
                                           facecolor=col, edgecolor="#222222", lw=0.45))
        fig.text(xp + 0.0085, yp, lbl, fontsize=6.5, va="center", ha="left", color="#222222")

    # ==================================================================
    # Panel c: Forest Plot (bottom-middle)
    # ==================================================================
    fig.text(0.494, 0.368, "c", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    ax_c = fig.add_axes([0.525, 0.105, 0.118, 0.232])
    f_labels = ["M03", "M01", "M04", "M02"]  # bottom to top
    f_est = [5.8, 2.2, 1.5, 2.0]
    f_lo = [1.5, -1.6, -2.5, -2.4]
    f_hi = [10.1, 6.0, 5.5, 6.4]
    f_pval = ["P = 0.02", "P = 0.36", "P = 0.33", "P = 0.50"]

    ax_c.axvline(0, color="#666666", lw=0.8, zorder=1)
    for i in range(4):
        ax_c.plot([f_lo[i], f_hi[i]], [i, i], color="#111111", lw=1.2, zorder=2)
        ax_c.scatter([f_est[i]], [i], s=14, color="#111111", zorder=3)
        ax_c.text(max(f_est[i], 3.1), i + 0.23, f_pval[i], ha="center", va="bottom",
                  fontsize=6.5, color="#111111")

    ax_c.set_yticks(np.arange(4))
    ax_c.set_yticklabels([f"$\\mathit{{{m}}}$" for m in f_labels], fontsize=7.6)
    ax_c.set_ylim(-0.55, 3.6)
    ax_c.set_xlim(-6.5, 11.2)
    ax_c.set_xticks([-5, 0, 5, 10])
    ax_c.set_xticklabels(["-5", "0", "5", "10"], fontsize=7.0)
    ax_c.set_xlabel("对数优势估计值\n与置信区间", fontsize=7.2, labelpad=4)
    ax_c.set_title("A组基准队列", fontsize=7.6, pad=6, color="#111111")
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.75)
    ax_c.spines["bottom"].set_linewidth(0.75)
    ax_c.tick_params(axis="both", length=2.6, width=0.7, pad=2)

    # ==================================================================
    # Panel d: Diverging Stacked Horizontal Bar Chart (bottom-right)
    # ==================================================================
    fig.text(0.672, 0.368, "d", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    ax_d = fig.add_axes([0.754, 0.105, 0.220, 0.232])

    cohorts = [
        "研究队列 A (2012)",
        "基准集 B (2015)",
        "研究队列 C (2017)",
        "研究队列 D (2019)",
        "研究队列 E (2020)",
        "研究队列 F (2022)",
        "研究队列 G (2024)",
        "本研究",
    ]
    # Breakdown order from zero outward: [QWT, Multihit, M01, M04, M02, M03]
    d_order = ["QWT", "Multihit", "M01", "M04", "M02", "M03"]
    left_data = np.array([
        [9, 0, 2, 1, 2, 3],       # A (2012)
        [0, 0, 0, 0, 0, 0],       # TCGA (2015)
        [15, 2, 2, 4, 5, 7],      # C (2017)
        [42, 4, 15, 9, 25, 27],   # D (2019)
        [30, 3, 14, 7, 17, 16],   # E (2020)
        [52, 4, 18, 12, 21, 18],  # F (2022)
        [68, 2, 10, 8, 14, 11],   # G (2024)
        [41, 4, 15, 8, 13, 12],   # This study
    ], dtype=float)
    right_data = np.array([
        [20, 2, 1, 10, 22, 41],   # A (2012)
        [45, 18, 2, 28, 76, 147], # TCGA (2015)
        [18, 3, 3, 12, 41, 63],   # C (2017)
        [0, 0, 0, 0, 0, 0],       # D (2019)
        [0, 0, 0, 0, 0, 0],       # E (2020)
        [21, 5, 12, 18, 34, 45],  # F (2022)
        [0, 0, 0, 0, 0, 0],       # G (2024)
        [0, 0, 0, 0, 0, 0],       # This study
    ], dtype=float)

    ys = np.arange(len(cohorts))
    l_off = np.zeros(len(cohorts))
    r_off = np.zeros(len(cohorts))
    for k_i, k in enumerate(d_order):
        lv = left_data[:, k_i]
        rv = right_data[:, k_i]
        ax_d.barh(ys, -lv, left=-l_off, height=0.80, color=cls_col[k],
                  edgecolor="#222222", linewidth=0.55)
        ax_d.barh(ys, rv, left=r_off, height=0.80, color=cls_col[k],
                  edgecolor="#222222", linewidth=0.55)
        l_off += lv
        r_off += rv

    ax_d.axvline(0, color="#111111", lw=0.9, zorder=5)
    ax_d.set_yticks(ys)
    ax_d.set_yticklabels(cohorts, fontsize=7.1, color="#111111")
    ax_d.set_xlim(-145, 340)
    ax_d.set_xticks([-100, 0, 100, 200, 300])
    ax_d.set_xticklabels(["100", "0", "100", "200", "300"], fontsize=7.0)
    ax_d.set_xlabel("样本数量", fontsize=7.3, labelpad=4)
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_visible(False)
    ax_d.spines["bottom"].set_linewidth(0.75)
    ax_d.tick_params(axis="y", length=0, pad=4)
    ax_d.tick_params(axis="x", length=2.6, width=0.7, pad=2)

    # Top labels flanking zero line
    ax_d.text(-12, 7.72, "工况队列A", ha="right", va="bottom", fontsize=7.2, color="#111111")
    ax_d.text(12, 7.72, "工况队列B", ha="left", va="bottom", fontsize=7.2, color="#111111")

    # Panel d legend centered underneath
    d_leg = [
        ("M03", cls_col["M03"]), ("M02", cls_col["M02"]), ("M04", cls_col["M04"]),
        ("M01", cls_col["M01"]), ("复合型", cls_col["Multihit"]), ("基线型", cls_col["QWT"]),
    ]
    fig.text(0.674, 0.036, "亚型分类", fontsize=7.0, ha="left", va="center", color="#111111")
    for idx, (lbl, col) in enumerate(d_leg):
        xp = 0.735 + idx * 0.041
        fig.patches.append(mpatches.Rectangle((xp, 0.0305), 0.0085, 0.011, transform=fig.transFigure,
                                              facecolor=col, edgecolor="#333333", lw=0.45))
        fig.text(xp + 0.011, 0.036, lbl, fontsize=6.4, va="center", ha="left", color="#222222")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.12, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
