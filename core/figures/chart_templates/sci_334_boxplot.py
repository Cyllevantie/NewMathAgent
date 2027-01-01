import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import PathPatch, FancyBboxPatch, Polygon, Rectangle
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D
import numpy as np
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return color dict matching reference image by default, or recolored palette when env hook is set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        p = get_palette("auto")
        if len(p) < 8:
            p = (list(p) * 3)[:8]
        return {
            "a_bar": p[0],
            "a_line": p[1],
            "b_bar1": p[2],
            "b_bar2": p[3],
            "b_hi": p[4],
            "b_mark": p[1],
            "b_trace_A": p[0],
            "b_trace_C": p[2],
            "b_trace_G": "#222222",
            "b_trace_U": p[1],
            "c_low": p[2],
            "c_mid": p[3],
            "c_high": p[1],
            "d_ctrl": p[0],
            "d_pert": p[1],
            "logo_A": p[4],
            "logo_C": p[0],
            "logo_G": p[3],
            "logo_U": p[1],
            "g_blue": p[0],
            "h_obs": p[2],
            "h_n1": p[3],
            "h_n2": p[4],
            "i_low": p[3],
            "i_high": p[0],
            "dot": "#262626",
        }
    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        p = [matplotlib.colors.to_hex(cm(v)) for v in np.linspace(0.12, 0.90, 8)]
        return {
            "a_bar": p[1],
            "a_line": p[6],
            "b_bar1": p[2],
            "b_bar2": p[5],
            "b_hi": p[7],
            "b_mark": p[6],
            "b_trace_A": p[4],
            "b_trace_C": p[2],
            "b_trace_G": p[0],
            "b_trace_U": p[6],
            "c_low": p[1],
            "c_mid": p[4],
            "c_high": p[6],
            "d_ctrl": p[1],
            "d_pert": p[6],
            "logo_A": p[4],
            "logo_C": p[1],
            "logo_G": p[5],
            "logo_U": p[6],
            "g_blue": p[1],
            "h_obs": p[2],
            "h_n1": p[5],
            "h_n2": p[7],
            "i_low": p[6],
            "i_high": p[1],
            "dot": "#262626",
        }

    # Default: exact Nature Cardiovascular Research Fig. 3 palette
    return {
        "a_bar": "#3B70B8",
        "a_line": "#D72D25",
        "b_bar1": "#19BEFA",
        "b_bar2": "#F6A61F",
        "b_hi": "#F8E98A",
        "b_mark": "#CC4F1F",
        "b_trace_A": "#389A3F",
        "b_trace_C": "#3168C4",
        "b_trace_G": "#1A1A1A",
        "b_trace_U": "#DC3227",
        "c_low": "#6E98C9",
        "c_mid": "#F19B71",
        "c_high": "#D85E57",
        "d_ctrl": "#3A72B8",
        "d_pert": "#D7382C",
        "logo_A": "#268A39",
        "logo_C": "#2A58B2",
        "logo_G": "#F0A223",
        "logo_U": "#CE2722",
        "g_blue": "#2741B2",
        "h_obs": "#6BB0E3",
        "h_n1": "#F2BC4D",
        "h_n2": "#65BD5E",
        "i_low": "#ECA825",
        "i_high": "#4D8CC8",
        "dot": "#222422",
    }


def _draw_logo_glyph(ax, letter, x_center, y_bottom, width, height, color):
    """Draw a vector letter scaled to exactly [x_center - width/2, x_center + width/2] x [y_bottom, y_bottom + height]."""
    if height <= 1e-4:
        return
    tp = TextPath((0, 0), letter, size=1.0, prop={"family": "DejaVu Sans", "weight": "bold"})
    bb = tp.get_extents()
    sx = width / max(bb.width, 1e-6)
    sy = height / max(bb.height, 1e-6)
    trans = (
        Affine2D()
        .translate(-bb.x0, -bb.y0)
        .scale(sx, sy)
        .translate(x_center - width / 2.0, y_bottom)
        + ax.transData
    )
    patch = PathPatch(tp, facecolor=color, edgecolor="none", transform=trans, zorder=4)
    ax.add_patch(patch)


def _clean_spines(ax, keep=("left", "bottom")):
    for s in ("top", "right", "left", "bottom"):
        ax.spines[s].set_visible(s in keep)
        if s in keep:
            ax.spines[s].set_linewidth(0.85)
            ax.spines[s].set_color("#222222")
    ax.tick_params(direction="out", length=3.2, width=0.8, colors="#222222")


def build_figure():
    rng = np.random.default_rng(334)
    col = _resolve_colors()

    # Exact aspect ratio of reference: 2166 / 1817 = 1.192
    fig = plt.figure(figsize=(11.92, 10.0), facecolor="#FFFFFF")

    # =========================================================================
    # Panel a: Probability Histogram + Cumulative Percentile Curve
    # =========================================================================
    ax_a = fig.add_axes([0.058, 0.778, 0.168, 0.180])
    x_bins = np.linspace(0.50, 1.00, 101)
    x_mid = 0.5 * (x_bins[:-1] + x_bins[1:])
    frac = 0.0020 + 0.0018 * np.exp((x_mid - 1.0) * 18.0) + rng.uniform(0.0, 0.0012, len(x_mid))
    # Sharp peak right at 1.0
    frac[-6:] = np.array([0.007, 0.011, 0.017, 0.028, 0.055, 0.425])
    # Smooth percentile curve climbing steadily to ~50 at 0.97 then shooting to ~74 at 1.0
    t = (x_mid - 0.50) / 0.50
    pct = 48.0 * (t ** 0.78) + 27.0 * np.exp(-((1.0 - x_mid) / 0.016) ** 1.35)
    pct = np.clip(pct, 0.0, 74.0)
    pct[0] = 0.0

    ax_a.bar(x_mid, frac, width=0.0046, color=col["a_bar"], edgecolor="none", alpha=0.92, zorder=2)
    ax_a.set_xlim(0.485, 1.015)
    ax_a.set_ylim(0.0, 0.43)
    ax_a.set_xticks([0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    ax_a.set_yticks([0.0, 0.1, 0.2, 0.3, 0.4])
    ax_a.set_yticklabels(["0", "0.1", "0.2", "0.3", "0.4"], fontsize=7.8)
    ax_a.set_xticklabels(["0.5", "0.6", "0.7", "0.8", "0.9", "1.0"], fontsize=7.8)
    ax_a.set_xlabel("置信概率", fontsize=8.8, labelpad=3)
    ax_a.set_ylabel("占比", fontsize=8.8, color=col["a_bar"], labelpad=3)
    _clean_spines(ax_a, keep=("left", "bottom"))

    ax_a2 = ax_a.twinx()
    ax_a2.plot(x_mid, pct, color=col["a_line"], linewidth=1.85, zorder=4)
    ax_a2.set_ylim(0.0, 76.0)
    ax_a2.set_yticks([0, 20, 40, 60])
    ax_a2.set_yticklabels(["0", "20", "40", "60"], fontsize=7.8)
    ax_a2.set_ylabel("百分位", fontsize=8.8, color=col["a_line"], rotation=270, labelpad=11)
    for s in ("top", "left", "bottom"):
        ax_a2.spines[s].set_visible(False)
    ax_a2.spines["right"].set_visible(True)
    ax_a2.spines["right"].set_linewidth(0.85)
    ax_a2.spines["right"].set_color("#222222")
    ax_a2.tick_params(direction="out", length=3.2, width=0.8, colors="#222222")

    # =========================================================================
    # Panel b: Sequence Alignment, Ruler, Track Blocks & Chromatogram Trace
    # =========================================================================
    ax_b = fig.add_axes([0.282, 0.742, 0.702, 0.222])
    seq_len = 107
    ax_b.set_xlim(0.2, seq_len + 0.8)
    ax_b.set_ylim(0.0, 1.0)
    ax_b.axis("off")

    # Ruler background strip
    ax_b.add_patch(Rectangle((0.5, 0.86), seq_len, 0.068, facecolor="#EAEAEB", edgecolor="none", zorder=1))
    for pos in range(1, seq_len + 1):
        if pos % 10 == 0:
            ax_b.plot([pos, pos], [0.86, 0.905], color="#7A7A7D", lw=0.75, zorder=2)
            ax_b.text(pos, 0.892, str(pos), ha="center", va="bottom", fontsize=6.2, color="#666668", zorder=3)
        elif pos % 5 == 0:
            ax_b.plot([pos, pos], [0.86, 0.890], color="#8E8E92", lw=0.6, zorder=2)
        else:
            ax_b.plot([pos, pos], [0.86, 0.878], color="#A8A8AC", lw=0.45, zorder=2)

    # Vertical yellow highlight bands at pos 24 and pos 74
    hi_positions = [(24, "17%"), (74, "50%")]
    for hp, _ in hi_positions:
        ax_b.add_patch(Rectangle((hp - 0.65, 0.04), 1.3, 0.74, facecolor=col["b_hi"], edgecolor="none", alpha=0.55, zorder=0))

    # Top sequence string (generic 4-symbol sequence, monospace crisp alignment)
    base_seq1 = (
        "TCACAGTCATCCGTGGCTGGAAACTCTTCTACAACTACGCACTGGTCATCTTCGAGATGACCAATCTCAAGGATATTGGGCTTTATAATCTGAGGAACATTACTCGG"
    )[:seq_len]
    # Converted reference sequence (keep C and T so chromatogram shows vibrant 4-color peaks)
    base_seq2_list = list(base_seq1.replace("A", "G"))
    base_seq2_list[23] = "G"
    base_seq2_list[73] = "G"
    s2 = "".join(base_seq2_list)
    s3_list = list(s2)
    s3_list[73] = "A"
    s3 = "".join(s3_list)

    xs_seq = np.arange(1, seq_len + 1)
    for idx, ch in enumerate(base_seq1):
        ax_b.text(xs_seq[idx], 0.768, ch, ha="center", va="center", fontsize=5.35, family="DejaVu Sans Mono", color="#1A1A1A", zorder=4)
    for idx, ch in enumerate(s2):
        ax_b.text(xs_seq[idx], 0.548, ch, ha="center", va="center", fontsize=5.35, family="DejaVu Sans Mono", color="#1A1A1A", zorder=4)
    for idx, ch in enumerate(s3):
        ax_b.text(xs_seq[idx], 0.415, ch, ha="center", va="center", fontsize=5.35, family="DejaVu Sans Mono", color="#1A1A1A", zorder=4)

    # Track 1 bar (cyan-blue)
    ax_b.add_patch(Rectangle((0.6, 0.684), seq_len - 0.2, 0.056, facecolor=col["b_bar1"], edgecolor="#111111", linewidth=1.0, zorder=3))
    ax_b.text(seq_len / 2.0 + 0.5, 0.712, "序列通道 S1", ha="center", va="center", fontsize=7.0, fontweight="bold", color="#111111", zorder=4)

    # Track 2 bar (orange)
    ax_b.add_patch(Rectangle((0.6, 0.456), seq_len - 0.2, 0.056, facecolor=col["b_bar2"], edgecolor="#111111", linewidth=1.0, zorder=3))
    ax_b.text(seq_len / 2.0 + 0.5, 0.484, "序列通道 S1_基准", ha="center", va="center", fontsize=6.8, fontweight="bold", color="#111111", zorder=4)

    # Highlight markers & callout text between the two tracks
    for hp, pct_txt in hi_positions:
        ax_b.add_patch(Rectangle((hp - 0.48, 0.635), 0.96, 0.048, facecolor=col["b_mark"], edgecolor="none", zorder=4))
        ax_b.add_patch(Rectangle((hp - 0.62, 0.525), 1.24, 0.045, facecolor="none", edgecolor=col["b_mark"], linewidth=0.9, zorder=5))
        ax_b.text(hp + 1.2, 0.605, f"特征位点 (平均占比 = {pct_txt})", ha="left", va="center", fontsize=6.4, color="#222222", zorder=5)
    # Extra outline box on second locus bottom sequence
    ax_b.add_patch(Rectangle((73.38, 0.392), 1.24, 0.048, facecolor="none", edgecolor=col["b_mark"], linewidth=0.9, zorder=5))

    # Chromatogram vertical dashed grid lines
    for pos in range(10, seq_len, 10):
        ax_b.plot([pos, pos], [0.04, 0.35], linestyle="--", linewidth=0.75, color="#BDBDC2", zorder=1)

    # Chromatogram baseline
    ax_b.plot([0.5, seq_len + 0.5], [0.04, 0.04], color="#333333", linewidth=0.9, zorder=3)

    # Generate realistic chromatogram Gaussian peaks aligned with s2
    x_fine = np.linspace(0.5, seq_len + 0.5, 950)
    traces = {
        "A": np.zeros_like(x_fine),
        "C": np.zeros_like(x_fine),
        "G": np.zeros_like(x_fine),
        "U": np.zeros_like(x_fine),
    }
    sigma = 0.29
    for idx, ch in enumerate(s2):
        pos = idx + 1.0
        amp = rng.uniform(0.11, 0.23)
        if pos in (24, 74):
            # Dual overlapping peak (green + black/red) at highlighted loci
            amp_a = 0.055 if pos == 24 else 0.115
            traces["G"] += amp * 0.85 * np.exp(-0.5 * ((x_fine - pos) / sigma) ** 2)
            traces["A"] += amp_a * np.exp(-0.5 * ((x_fine - pos) / sigma) ** 2)
        elif ch == "T":
            traces["U"] += amp * np.exp(-0.5 * ((x_fine - pos) / sigma) ** 2)
        elif ch in traces:
            traces[ch] += amp * np.exp(-0.5 * ((x_fine - pos) / sigma) ** 2)
        # Subtle baseline ripple
        minor_ch = rng.choice(["A", "C", "G", "U"])
        traces[minor_ch] += rng.uniform(0.002, 0.015) * np.exp(-0.5 * ((x_fine - pos) / (sigma * 1.1)) ** 2)

    trace_order = [("A", col["b_trace_A"]), ("C", col["b_trace_C"]), ("U", col["b_trace_U"]), ("G", col["b_trace_G"])]
    for ch, c_hex in trace_order:
        ax_b.plot(x_fine, 0.04 + traces[ch], color=c_hex, linewidth=0.95, zorder=3 if ch == "G" else 2)

    # =========================================================================
    # Panel c: Log2 Histogram of Average Modification Level
    # =========================================================================
    ax_c = fig.add_axes([0.058, 0.445, 0.230, 0.232])
    edges = np.linspace(0.01, 1.00, 100)
    mids = 0.5 * (edges[:-1] + edges[1:])
    w = edges[1] - edges[0]

    # Log2 height profile matching reference: sharp decay from 16.3 at 0.01 to 12.1 at 0.10, gradual to 9.9 at 0.40, flat ~9.4 to 1.0
    d_low = np.maximum(0.10 - mids, 0.0) / 0.09
    d_mid = np.maximum(0.40 - mids, 0.0) / 0.30
    y_log2 = np.where(
        mids < 0.10,
        12.1 + 4.3 * (d_low ** 1.45),
        np.where(
            mids < 0.40,
            9.8 + 2.3 * (d_mid ** 1.55),
            9.4 + 0.35 * ((mids - 0.40) / 0.60 - 0.5) ** 2 + 0.15 * np.sin(mids * 12.0),
        ),
    )
    y_log2 += rng.normal(0.0, 0.08, len(mids))
    y_log2 = np.clip(y_log2, 8.8, 16.5)
    y_vals = 2.0 ** y_log2

    m_low = mids < 0.10
    m_mid = (mids >= 0.10) & (mids < 0.40)
    m_high = mids >= 0.40

    ax_c.bar(mids[m_low], y_vals[m_low], width=w * 0.92, color=col["c_low"], edgecolor="none", label="低调制", zorder=2)
    ax_c.bar(mids[m_mid], y_vals[m_mid], width=w * 0.92, color=col["c_mid"], edgecolor="none", label="中调制", zorder=2)
    ax_c.bar(mids[m_high], y_vals[m_high], width=w * 0.92, color=col["c_high"], edgecolor="none", label="高调制", zorder=2)

    ax_c.set_yscale("log", base=2)
    ax_c.set_xlim(0.0, 1.01)
    ax_c.set_ylim(2 ** 0, 2 ** 16.8)
    ax_c.set_xticks([0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    ax_c.set_xticklabels(["0", "0.1", "0.2", "0.3", "0.4", "0.5", "0.6", "0.7", "0.8", "0.9", "1.0"], fontsize=7.5)
    yticks_c = [2 ** k for k in range(0, 17, 2)]
    ax_c.set_yticks(yticks_c)
    ax_c.set_yticklabels([f"$2^{{{k}}}$" for k in range(0, 17, 2)], fontsize=7.6)
    ax_c.set_xlabel("平均调制水平", fontsize=8.8, labelpad=4)
    ax_c.set_ylabel("计数", fontsize=8.8, labelpad=4)
    ax_c.legend(frameon=False, loc="upper right", bbox_to_anchor=(0.98, 0.96), fontsize=8.0, handlelength=1.1, handleheight=0.55)
    _clean_spines(ax_c, keep=("left", "bottom"))

    # =========================================================================
    # Panel d: Dot Plot — Pattern Family M1 (18 rows)
    # =========================================================================
    ax_d = fig.add_axes([0.422, 0.425, 0.155, 0.262])
    m1_labels = [
        "GG[x]CU", "GG[x]CA", "GA[x]CU", "AG[x]CU", "GG[x]CC", "UG[x]CU",
        "AA[x]CU", "GA[x]CA", "AG[x]CA", "UA[x]CU", "AG[x]CC", "GA[x]CC",
        "UG[x]CA", "AA[x]CA", "UG[x]CC", "UA[x]CA", "AA[x]CC", "UA[x]CC",
    ]
    m1_ctrl = np.array([
        0.327, 0.148, 0.144, 0.132, 0.078, 0.068,
        0.036, 0.025, 0.017, 0.011, 0.008, 0.006,
        0.005, 0.004, 0.003, 0.003, 0.002, 0.002,
    ])
    m1_pert = m1_ctrl + np.array([
        -0.004, 0.004, -0.002, -0.001, -0.002, 0.001,
        -0.002, -0.001, 0.001, 0.000, 0.001, 0.001,
        0.000, 0.000, 0.000, 0.000, 0.000, 0.000,
    ])
    m1_err = np.linspace(0.006, 0.001, len(m1_labels))
    y_d = np.arange(len(m1_labels))

    ax_d.errorbar(m1_ctrl, y_d - 0.12, xerr=m1_err * 0.7, fmt="o", markersize=4.1, color=col["d_ctrl"],
                  elinewidth=0.9, capsize=1.6, label="基准组", zorder=3)
    ax_d.errorbar(m1_pert, y_d + 0.12, xerr=m1_err * 0.7, fmt="o", markersize=4.1, color=col["d_pert"],
                  elinewidth=0.9, capsize=1.6, label="扰动组", zorder=4)
    ax_d.set_yticks(y_d)
    ax_d.set_yticklabels(m1_labels, fontsize=6.4, family="DejaVu Sans Mono")
    ax_d.set_xlim(-0.005, 0.405)
    ax_d.set_ylim(-0.6, len(m1_labels) - 0.4)
    ax_d.set_xticks([0.0, 0.1, 0.2, 0.3, 0.4])
    ax_d.set_xticklabels(["0", "0.1", "0.2", "0.3", "0.4"], fontsize=7.6)
    ax_d.set_ylabel("模式族 M1", fontsize=8.8, labelpad=4)
    ax_d.set_xlabel("高调制位点 / (高调制 + 低调制)", fontsize=8.0, labelpad=4)
    ax_d.legend(frameon=False, loc="upper right", bbox_to_anchor=(1.02, 1.02), fontsize=7.8, handletextpad=0.3)
    _clean_spines(ax_d, keep=("left", "bottom"))

    # =========================================================================
    # Panel e: Dot Plot — Pattern Family M2 (16 rows)
    # =========================================================================
    ax_e = fig.add_axes([0.758, 0.425, 0.155, 0.262])
    m2_labels = [
        "UGG[x]CUG", "CGG[x]CUU", "UGG[x]CUC", "UGG[x]CUU",
        "CGG[x]CUG", "AGG[x]CUG", "CGG[x]CUC", "AGG[x]CUC",
        "UGG[x]CUA", "CGG[x]CUA", "AGG[x]CUU", "GGG[x]CUG",
        "GGG[x]CUU", "GGG[x]CUC", "GGG[x]CUA", "AGG[x]CUA",
    ]
    m2_ctrl = np.array([
        0.422, 0.415, 0.405, 0.398,
        0.395, 0.342, 0.336, 0.326,
        0.318, 0.330, 0.292, 0.285,
        0.268, 0.266, 0.208, 0.208,
    ])
    m2_pert = np.array([
        0.426, 0.410, 0.392, 0.398,
        0.401, 0.345, 0.335, 0.329,
        0.313, 0.318, 0.294, 0.288,
        0.264, 0.268, 0.208, 0.205,
    ])
    m2_err_c = rng.uniform(0.004, 0.011, len(m2_labels))
    m2_err_p = rng.uniform(0.004, 0.011, len(m2_labels))
    y_e = np.arange(len(m2_labels))

    ax_e.errorbar(m2_ctrl, y_e - 0.12, xerr=m2_err_c, fmt="o", markersize=4.1, color=col["d_ctrl"],
                  elinewidth=0.9, capsize=1.6, label="基准组", zorder=3)
    ax_e.errorbar(m2_pert, y_e + 0.12, xerr=m2_err_p, fmt="o", markersize=4.1, color=col["d_pert"],
                  elinewidth=0.9, capsize=1.6, label="扰动组", zorder=4)
    ax_e.set_yticks(y_e)
    ax_e.set_yticklabels(m2_labels, fontsize=6.2, family="DejaVu Sans Mono")
    ax_e.set_xlim(0.0, 0.505)
    ax_e.set_ylim(-0.6, len(m2_labels) - 0.4)
    ax_e.set_xticks([0.0, 0.1, 0.2, 0.3, 0.4, 0.5])
    ax_e.set_xticklabels(["0", "0.1", "0.2", "0.3", "0.4", "0.5"], fontsize=7.6)
    ax_e.set_ylabel("模式族 M2", fontsize=8.8, labelpad=4)
    ax_e.set_xlabel("高调制位点 / (高调制 + 低调制)", fontsize=8.0, labelpad=4)
    ax_e.legend(frameon=False, loc="upper right", bbox_to_anchor=(1.02, 1.02), fontsize=7.8, handletextpad=0.3)
    _clean_spines(ax_e, keep=("left", "bottom"))

    # =========================================================================
    # Panel f: Sequence Probability Logo (7 positions)
    # =========================================================================
    ax_f = fig.add_axes([0.058, 0.262, 0.205, 0.082])
    # Each position: list of (letter, probability) sorted ascending so tallest sits on top
    logo_data = [
        [("C", 0.06), ("G", 0.16), ("A", 0.31), ("U", 0.47)],
        [("C", 0.03), ("A", 0.08), ("U", 0.02), ("G", 0.87)],
        [("C", 0.02), ("U", 0.02), ("A", 0.08), ("G", 0.88)],
        [("U", 0.02), ("G", 0.02), ("C", 0.02), ("A", 0.94)],
        [("U", 0.02), ("G", 0.02), ("A", 0.03), ("C", 0.93)],
        [("C", 0.06), ("G", 0.05), ("A", 0.14), ("U", 0.75)],
        [("A", 0.09), ("C", 0.18), ("G", 0.29), ("U", 0.44)],
    ]
    l_colors = {"A": col["logo_A"], "C": col["logo_C"], "G": col["logo_G"], "U": col["logo_U"]}
    ax_f.set_xlim(0.45, 7.55)
    ax_f.set_ylim(0.0, 1.04)
    for i, col_stack in enumerate(logo_data, start=1):
        y_cur = 0.0
        for ch, h in col_stack:
            _draw_logo_glyph(ax_f, ch, i, y_cur, 0.86, h, l_colors[ch])
            y_cur += h
    ax_f.set_xticks([1, 2, 3, 4, 5, 6, 7])
    ax_f.set_xticklabels(["1", "2", "3", "核心", "5", "6", "7"], fontsize=7.6)
    ax_f.set_yticks([0.0, 0.25, 0.50, 0.75, 1.00])
    ax_f.set_yticklabels(["0", "0.25", "0.50", "0.75", "1.00"], fontsize=7.3)
    ax_f.set_ylabel("概率", fontsize=8.6, labelpad=4)
    _clean_spines(ax_f, keep=("left", "bottom"))

    # =========================================================================
    # Panel g: Genome-style Signal Track + Zoomed Inset
    # =========================================================================
    # Overview track axes
    ax_gt = fig.add_axes([0.015, 0.145, 0.305, 0.062])
    ax_gt.set_xlim(0.0, 100.0)
    ax_gt.set_ylim(0.0, 1.0)
    ax_gt.axis("off")

    # Baseline signal + right-end spike cluster
    ax_gt.plot([1.0, 99.0], [0.58, 0.58], color="#C8C8CC", linewidth=1.0, zorder=1)
    spike_xs = np.array([92.2, 92.6, 93.0, 93.4, 93.7, 94.0, 94.3, 94.7, 95.1, 95.5])
    spike_hs = np.array([0.08, 0.26, 0.22, 0.15, 0.28, 0.09, 0.24, 0.12, 0.19, 0.06])
    for sx, sh in zip(spike_xs, spike_hs):
        ax_gt.plot([sx, sx], [0.58, 0.58 + sh], color=col["g_blue"], linewidth=1.0, zorder=2)

    # Schematic horizontal line with right chevrons + solid right block
    ax_gt.plot([1.0, 99.0], [0.22, 0.22], color=col["g_blue"], linewidth=1.0, zorder=2)
    for cx in np.linspace(5.0, 90.0, 18):
        ax_gt.plot([cx - 0.5, cx + 0.3, cx - 0.5], [0.265, 0.22, 0.175], color=col["g_blue"], linewidth=0.85, zorder=3)
    ax_gt.add_patch(Rectangle((91.8, 0.16), 4.0, 0.12, facecolor=col["g_blue"], edgecolor="none", zorder=3))
    ax_gt.text(46.0, 0.01, "信号轨迹 T2", ha="center", va="center", fontsize=8.0, style="italic", color="#222222")

    # Zoomed inset box
    ax_gi = fig.add_axes([0.072, 0.056, 0.245, 0.070])
    ax_gi.set_xlim(0.0, 100.0)
    ax_gi.set_ylim(-24.0, 122.0)
    for s in ("top", "right", "left", "bottom"):
        ax_gi.spines[s].set_visible(True)
        ax_gi.spines[s].set_linewidth(0.85)
        ax_gi.spines[s].set_color("#222222")

    # Zoomed spikes on left half
    z_xs = np.array([
        5.5, 6.8, 7.6, 8.9, 9.7, 10.6, 11.4, 12.2, 13.5, 16.0, 18.2, 20.5, 22.8,
        24.6, 26.8, 28.0, 29.8, 32.0, 34.4, 38.2, 41.0, 42.2, 44.5, 45.6, 46.8, 49.0, 51.5
    ])
    z_hs = np.array([
        18, 52, 72, 68, 92, 86, 45, 34, 26, 30, 16, 56, 18,
        14, 78, 84, 50, 74, 42, 72, 34, 76, 46, 30, 76, 18, 44
    ])
    for zx, zh in zip(z_xs, z_hs):
        ax_gi.plot([zx, zx], [0, zh], color=col["g_blue"], linewidth=1.15, zorder=2)

    # Bottom schematic bar inside inset
    ax_gi.add_patch(Rectangle((4.5, -18), 26.0, 11, facecolor=col["g_blue"], edgecolor="none", zorder=2))
    ax_gi.add_patch(Rectangle((30.5, -15), 67.5, 6.5, facecolor=col["g_blue"], edgecolor="none", zorder=2))
    for cx in [7.5, 12.5, 17.5, 22.5, 27.5]:
        ax_gi.plot([cx - 0.8, cx + 0.5, cx - 0.8], [-10.0, -12.5, -15.0], color="#FFFFFF", linewidth=0.75, zorder=3)

    # Scale bar top right inside inset
    ax_gi.plot([72.0, 97.0], [82.0, 82.0], color="#333333", linewidth=0.85, zorder=3)
    ax_gi.plot([72.0, 72.0], [82.0, 92.0], color="#333333", linewidth=0.85, zorder=3)
    ax_gi.plot([97.0, 97.0], [82.0, 92.0], color="#333333", linewidth=0.85, zorder=3)
    ax_gi.text(84.5, 96.0, "1,000 单元", ha="center", va="bottom", fontsize=6.6, color="#222222")

    ax_gi.set_xticks([])
    ax_gi.set_yticks([0, 50, 100])
    ax_gi.set_yticklabels(["0%", "50%", "100%"], fontsize=7.0)
    ax_gi.set_ylabel("调制水平", fontsize=7.6, labelpad=3)
    ax_gi.tick_params(axis="y", direction="out", length=2.8, width=0.75)

    # Dashed zoom connectors in figure coordinates linking right block of ax_gt to top corners of ax_gi
    fig.add_artist(
        plt.Line2D([0.015 + 0.305 * 0.918, 0.072], [0.145 + 0.062 * 0.16, 0.056 + 0.070],
                   transform=fig.transFigure, linestyle="--", linewidth=0.9, color="#333333", zorder=5)
    )
    fig.add_artist(
        plt.Line2D([0.015 + 0.305 * 0.958, 0.072 + 0.245], [0.145 + 0.062 * 0.16, 0.056 + 0.070],
                   transform=fig.transFigure, linestyle="--", linewidth=0.9, color="#333333", zorder=5)
    )

    # =========================================================================
    # Panel h: Nearest-Neighbor Distance Boxplot + Dense Jittered Scatter
    # =========================================================================
    ax_h = fig.add_axes([0.398, 0.112, 0.262, 0.228])
    n_pts = 950
    # Observed: heavily concentrated low (~10-400) with long sparse tail up to 3500
    d_obs = np.concatenate([
        rng.lognormal(mean=4.95, sigma=0.82, size=int(n_pts * 0.85)),
        rng.uniform(400, 3550, size=int(n_pts * 0.15)),
    ])
    d_obs = np.clip(d_obs, 8, 3600)
    # Null (random): median ~720, IQR ~430–1130, tail to 3550
    d_n1 = np.concatenate([
        rng.lognormal(mean=6.55, sigma=0.66, size=int(n_pts * 0.90)),
        rng.uniform(1200, 3550, size=int(n_pts * 0.10)),
    ])
    d_n1 = np.clip(d_n1, 120, 3600)
    # Null (fixed pattern): median ~700, IQR ~370–1200, tail to 3720
    d_n2 = np.concatenate([
        rng.lognormal(mean=6.50, sigma=0.78, size=int(n_pts * 0.88)),
        rng.uniform(1300, 3720, size=int(n_pts * 0.12)),
    ])
    d_n2 = np.clip(d_n2, 30, 3720)

    groups = [d_obs, d_n1, d_n2]
    box_colors = [col["h_obs"], col["h_n1"], col["h_n2"]]

    bp = ax_h.boxplot(
        groups,
        positions=[1, 2, 3],
        widths=0.52,
        patch_artist=True,
        showfliers=False,
        medianprops={"color": "#111111", "linewidth": 1.35},
        whiskerprops={"color": "#222222", "linewidth": 0.95},
        capprops={"color": "#222222", "linewidth": 0.95},
        boxprops={"edgecolor": "#222222", "linewidth": 0.95},
        zorder=2,
    )
    for patch, fc in zip(bp["boxes"], box_colors):
        patch.set_facecolor(fc)
        patch.set_alpha(0.88)

    for idx, vals in enumerate(groups, start=1):
        jx = rng.uniform(-0.115, 0.115, size=len(vals))
        ax_h.scatter(idx + jx, vals, s=2.2, color=col["dot"], alpha=0.40, linewidths=0, zorder=3)

    # Significance brackets
    ax_h.plot([1, 2], [3560, 3560], color="#333333", linewidth=0.85, zorder=4)
    ax_h.text(1.5, 3600, "<0.001", ha="center", va="bottom", fontsize=7.6, color="#222222")
    ax_h.plot([1, 3], [3810, 3810], color="#333333", linewidth=0.85, zorder=4)
    ax_h.text(2.0, 3850, "<0.001", ha="center", va="bottom", fontsize=7.6, color="#222222")

    ax_h.set_xlim(0.35, 3.65)
    ax_h.set_ylim(-50, 4080)
    ax_h.set_yticks([0, 1000, 2000, 3000])
    ax_h.set_yticklabels(["0", "1,000", "2,000", "3,000"], fontsize=7.8)
    ax_h.set_xticks([1, 2, 3])
    ax_h.set_xticklabels(["观测值", "零模型 (随机)", "零模型 (固定模式)"], rotation=38, ha="right", fontsize=8.0)
    ax_h.set_ylabel("最近邻距离 (单元)", fontsize=8.8, labelpad=4)
    _clean_spines(ax_h, keep=("left", "bottom"))

    # =========================================================================
    # Panel i: Overlapping KDE Density Curves
    # =========================================================================
    ax_i = fig.add_axes([0.722, 0.158, 0.258, 0.184])
    # Skewed distributions matching peaks near -13.5 (low) and -12.0 (high)
    s_low = np.concatenate([
        rng.normal(-13.2, 4.6, 2200),
        rng.normal(-19.5, 5.2, 600),
    ])
    s_high = np.concatenate([
        rng.normal(-11.8, 4.4, 2200),
        rng.normal(-17.8, 5.0, 500),
    ])
    s_low = np.clip(s_low, -42.0, -0.5)
    s_high = np.clip(s_high, -40.0, -0.2)

    xg = np.linspace(-45.0, 0.0, 320)
    kde_low = gaussian_kde(s_low, bw_method=0.35)(xg)
    kde_high = gaussian_kde(s_high, bw_method=0.35)(xg)
    # Slight smooth zeroing at x=0 boundary
    fade = np.clip((-xg) / 1.5, 0.0, 1.0)
    kde_low *= fade
    kde_high *= fade
    # Normalize peak height to ~0.078 matching reference
    kde_low *= 0.076 / max(kde_low.max(), 1e-6)
    kde_high *= 0.078 / max(kde_high.max(), 1e-6)

    ax_i.fill_between(xg, 0, kde_low, color=col["i_low"], alpha=0.40, zorder=2)
    ax_i.plot(xg, kde_low, color=col["i_low"], linewidth=1.6, label="低调制位点", zorder=3)
    ax_i.fill_between(xg, 0, kde_high, color=col["i_high"], alpha=0.40, zorder=2)
    ax_i.plot(xg, kde_high, color=col["i_high"], linewidth=1.6, label="高调制位点", zorder=3)

    # Peak shift arrow + p-value label
    ax_i.annotate(
        "",
        xy=(-10.6, 0.0825),
        xytext=(-14.8, 0.0825),
        arrowprops={"arrowstyle": "->", "color": "#222222", "lw": 1.0},
        zorder=4,
    )
    ax_i.text(-12.7, 0.0845, "<0.001", ha="center", va="bottom", fontsize=7.6, color="#222222")

    ax_i.set_xlim(-45.5, 0.5)
    ax_i.set_ylim(0.0, 0.094)
    ax_i.set_xticks([-40, -30, -20, -10, 0])
    ax_i.set_xticklabels(["-40", "-30", "-20", "-10", "0"], fontsize=7.8)
    ax_i.set_yticks([0.0, 0.02, 0.04, 0.06, 0.08])
    ax_i.set_yticklabels(["0", "0.02", "0.04", "0.06", "0.08"], fontsize=7.8)
    ax_i.set_xlabel("折叠能量指标 (a.u.)", fontsize=8.8, labelpad=4)
    ax_i.set_ylabel("密度", fontsize=8.8, labelpad=4)
    ax_i.legend(frameon=False, loc="upper left", bbox_to_anchor=(0.02, 0.96), fontsize=8.0, handlelength=1.1, handleheight=0.8)
    _clean_spines(ax_i, keep=("left", "bottom"))

    # =========================================================================
    # Panel Labels (a–i)
    # =========================================================================
    panel_labels = [
        ("a", 0.012, 0.968),
        ("b", 0.268, 0.968),
        ("c", 0.012, 0.698),
        ("d", 0.340, 0.698),
        ("e", 0.676, 0.698),
        ("f", 0.012, 0.352),
        ("g", 0.012, 0.214),
        ("h", 0.340, 0.352),
        ("i", 0.676, 0.352),
    ]
    for lbl, lx, ly in panel_labels:
        fig.text(lx, ly, lbl, fontsize=12.5, fontweight="bold", ha="left", va="center", color="#111111")

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
