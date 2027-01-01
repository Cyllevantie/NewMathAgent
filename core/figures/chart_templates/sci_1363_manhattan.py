import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_hex, to_rgb
import numpy as np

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


def _mix(hex_color, target_rgb, factor):
    r, g, b = to_rgb(hex_color)
    tr, tg, tb = target_rgb
    return to_hex((
        np.clip(r + (tr - r) * factor, 0.0, 1.0),
        np.clip(g + (tg - g) * factor, 0.0, 1.0),
        np.clip(b + (tb - b) * factor, 0.0, 1.0),
    ))


def _resolve_colors():
    # Exact colors extracted from the reference figure (R X11 tones)
    default_top = ("#A6A6A6", "#505050")
    default_top_badge = "#A9A9A9"
    default_panels = {
        "A": {"badge": "#EEC591", "light": "#F1CA9B", "dark": "#836848"},
        "B": {"badge": "#4EEE94", "light": "#5BF29F", "dark": "#20824B"},
        "C": {"badge": "#00B2EE", "light": "#39C1F4", "dark": "#005E83"},
        "D": {"badge": "#EE2C2C", "light": "#F04A4A", "dark": "#820C0C"},
        "E": {"badge": "#EEAD0E", "light": "#F2BA33", "dark": "#835B01"},
        "F": {"badge": "#EE1289", "light": "#F03F9F", "dark": "#830244"},
        "G": {"badge": "#B23AEE", "light": "#BE5BF2", "dark": "#5D1180"},
    }
    default_highlight = "#FF0000"
    default_thresh = "#FF0000"

    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if not has_pal and not cmap_name:
        return default_top, default_top_badge, default_panels, default_highlight, default_thresh

    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            pal = (pal * ((8 // max(len(pal), 1)) + 1))[:8]
    else:
        cmap = plt.get_cmap(cmap_name)
        pal = [to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, 8)]

    top_base = pal[7]
    top_pair = (_mix(top_base, (1.0, 1.0, 1.0), 0.25), _mix(top_base, (0.0, 0.0, 0.0), 0.35))
    top_badge = _mix(top_base, (1.0, 1.0, 1.0), 0.18)

    keys = ["A", "B", "C", "D", "E", "F", "G"]
    panels = {}
    for i, k in enumerate(keys):
        base = pal[i % len(pal)]
        panels[k] = {
            "badge": base,
            "light": _mix(base, (1.0, 1.0, 1.0), 0.16),
            "dark": _mix(base, (0.0, 0.0, 0.0), 0.42),
        }
    highlight = pal[0]
    thresh = _mix(pal[0], (0.0, 0.0, 0.0), 0.15)
    return top_pair, top_badge, panels, highlight, thresh


# 22 segment lengths proportional to classic 1..22 relative partition layout
SEG_LENGTHS = np.array([
    249, 243, 198, 191, 181, 171, 159, 146, 141, 135, 135,
    133, 115, 107, 102, 90, 81, 78, 59, 63, 48, 51,
], dtype=float)
SEG_STARTS = np.concatenate(([0.0], np.cumsum(SEG_LENGTHS[:-1])))
SEG_ENDS = np.cumsum(SEG_LENGTHS)
SEG_CENTERS = 0.5 * (SEG_STARTS + SEG_ENDS)
TOTAL_LEN = float(SEG_ENDS[-1])


def _seg_x(seg_idx, frac):
    """Map 1-based segment index and relative position [0, 1] to global x."""
    i = seg_idx - 1
    return SEG_STARTS[i] + frac * SEG_LENGTHS[i]


def _generate_half(rng, peaks, base_n_per_seg=185, sign=1, dense_scale=1.0):
    """Generate baseline band + vertical skyscraper peaks for one half of a mirrored plot."""
    xs_list, ys_list, segs_list = [], [], []

    # Baseline band hugging y = 0
    for s_idx in range(1, 23):
        n_base = int(base_n_per_seg * (SEG_LENGTHS[s_idx - 1] / 140.0) * dense_scale)
        n_base = max(n_base, 65)
        fx = rng.uniform(0.01, 0.99, size=n_base)
        bx = SEG_STARTS[s_idx - 1] + fx * SEG_LENGTHS[s_idx - 1]
        # Exponentially decaying density above threshold
        by = rng.exponential(scale=2.85, size=n_base) + rng.uniform(0.15, 1.3, size=n_base)
        # Add sparse mid-level scatter up to ~18
        n_mid = max(int(n_base * 0.10), 6)
        mx = SEG_STARTS[s_idx - 1] + rng.uniform(0.02, 0.98, size=n_mid) * SEG_LENGTHS[s_idx - 1]
        my = rng.uniform(2.5, 15.0, size=n_mid) * rng.beta(0.85, 2.2, size=n_mid) + 2.0

        xs_list.extend([bx, mx])
        ys_list.extend([by * sign, my * sign])
        segs_list.extend([np.full(n_base, s_idx), np.full(n_mid, s_idx)])

    # Locus skyscraper peaks: (seg_idx, frac, height, n_pts, spread_frac)
    for seg_idx, frac, height, n_pts, spread in peaks:
        cx = _seg_x(seg_idx, frac)
        seg_w = SEG_LENGTHS[seg_idx - 1]
        sigma = max(spread * seg_w, 1.2)
        px = np.clip(rng.normal(cx, sigma * 0.36, size=n_pts), SEG_STARTS[seg_idx - 1] + 0.5, SEG_ENDS[seg_idx - 1] - 0.5)
        # Create vertical trail + clustered middle + summit
        u = rng.beta(0.95, 1.25, size=n_pts)
        # Pull extreme points closer to peak center
        dist = np.abs(px - cx) / max(sigma * 1.4, 1.0)
        envelope = np.exp(-0.5 * (dist ** 2))
        py = height * envelope * (0.18 + 0.82 * u)
        # Ensure summit point sits cleanly at peak
        px[0] = cx
        py[0] = height
        if n_pts > 4:
            px[1] = cx + rng.normal(0, 0.35)
            py[1] = height * rng.uniform(0.88, 0.97)
        xs_list.append(px)
        ys_list.append(py * sign)
        segs_list.append(np.full(n_pts, seg_idx))

    return np.concatenate(xs_list), np.concatenate(ys_list), np.concatenate(segs_list)


def _position(u):
    """横轴全长归一为千分位，左右各留出约 4.5% 空白。"""
    return (u * .0011 - .05) * TOTAL_LEN


def _add_callouts(ax, items, color_highlight):
    # 编号、标记横坐标、上部峰值及标签位置、下部峰值及标签位置
    for idx, x, y1, u1, v1, y2, u2, v2 in items:
        for y, u, v in [(y1, u1, v1), (-y2, u2, -v2)]:
            ax.scatter(_position(x), y, s=8, color=color_highlight, linewidths=0, zorder=7)
            ax.plot([_position(x), _position(u)], [y, v], color="#222222",
                    linewidth=.58, zorder=6.5)
            ax.text(_position(u), v, f"指标{idx:02}",
                        ha="center", va="center", fontsize=8.1, color="#111111",
                        bbox=dict(boxstyle="round,pad=.14", facecolor="white",
                                  edgecolor="#888888", linewidth=.42),
                        zorder=9)


def _draw_panel(ax, letter, bot_badge_label, top_data, bot_data, top_colors, top_badge,
                bot_style, highlight_color, thresh_color, calls,
                is_wide=False):
    tx, ty, ts = top_data
    bx, by, bs = bot_data
    s_pt = 4.7

    # Alternating odd (light) / even (dark) segments
    top_odd = (ts % 2) == 1
    top_even = ~top_odd
    bot_odd = (bs % 2) == 1
    bot_even = ~bot_odd

    ax.scatter(tx[top_odd], ty[top_odd], s=s_pt, c=top_colors[0], edgecolors="none",
               alpha=0.92, zorder=2, linewidths=0)
    ax.scatter(tx[top_even], ty[top_even], s=s_pt, c=top_colors[1], edgecolors="none",
               alpha=0.92, zorder=2, linewidths=0)
    ax.scatter(bx[bot_odd], by[bot_odd], s=s_pt, c=bot_style["light"], edgecolors="none",
               alpha=0.92, zorder=2, linewidths=0)
    ax.scatter(bx[bot_even], by[bot_even], s=s_pt, c=bot_style["dark"], edgecolors="none",
               alpha=0.92, zorder=2, linewidths=0)

    # Central horizontal zero line and dashed significance thresholds
    ax.axhline(0.0, color="#1F1F1F", linewidth=0.95, zorder=4)
    ax.axhline(2.6, color=thresh_color, linestyle=(0, (4,4)), linewidth=0.78, alpha=0.95, zorder=6)
    ax.axhline(-2.6, color=thresh_color, linestyle=(0, (4,4)), linewidth=0.78, alpha=0.95, zorder=6)

    # Highlight dots and callout labels
    _add_callouts(ax, calls, highlight_color)

    # Pill badges inside left corners
    badge_fs = 8.0
    ax.text(
        0.023 if is_wide else 0.009, 0.973,
        "基准组",
        transform=ax.transAxes,
        ha="left", va="top",
        fontsize=badge_fs, fontweight="bold", color="#111111",
        bbox=dict(boxstyle="round,pad=0.20", facecolor=top_badge,
                  edgecolor="#1A1A1A", linewidth=0.75),
        zorder=10,
    )
    ax.text(
        0.034 if is_wide else 0.011, 0.027,
        bot_badge_label,
        transform=ax.transAxes,
        ha="left", va="bottom",
        fontsize=badge_fs, fontweight="bold", color="#111111",
        bbox=dict(boxstyle="round,pad=0.20", facecolor=bot_style["badge"],
                  edgecolor="#1A1A1A", linewidth=0.75),
        zorder=10,
    )

    # Axes styling
    ax.set_xlim(-0.05 * TOTAL_LEN, 1.05 * TOTAL_LEN)
    ax.set_ylim(-148, 148)
    ax.set_yticks([-100, -50, 0, 50, 100])
    ax.set_yticklabels(["100", "50", "0", "50", "100"], fontsize=5.65, color="#222222")
    ax.set_ylabel(r"$-\log_{10}(p)$", fontsize=8.6 if is_wide else 8.0, labelpad=2.5, color="#111111")

    ax.set_xticks(SEG_CENTERS)
    if is_wide:
        x_labels = [str(i) for i in range(1, 23)]
        ax.set_xticklabels(x_labels, fontsize=5.65, color="#222222")
    else:
        # Compact labels to guarantee zero tick overlap on narrow panels (19-22)
        x_labels = [str(i) for i in range(1, 23)]
        ax.set_xticklabels(x_labels, fontsize=4.7, color="#222222")
    ax.set_xlabel("序列位置（分段编号）", fontsize=8.5 if is_wide else 7.9, labelpad=2.0, color="#111111")

    ax.tick_params(axis="both", which="major", length=2.8, width=0.75, color="#222222", pad=2.0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.82)
    ax.spines["bottom"].set_linewidth(0.82)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")

    # Panel letter outside upper-left corner
    ax.text(
        -0.040 if is_wide else -0.083, 1.014,
        letter,
        transform=ax.transAxes,
        ha="left", va="top",
        fontsize=15.5, fontweight="bold", color="#111111",
        clip_on=False,
    )


def build_figure():
    rng = np.random.default_rng(20260401)
    top_colors, top_badge, panel_colors, hl_color, thresh_color = _resolve_colors()

    # 峰位和高度控制轮廓，峰内点及低值带以固定种子模拟。
    def peaks(profile):
        result = []
        for u, h in profile:
            x = _position(u)
            i = np.searchsorted(SEG_ENDS, x)
            frac = (x - SEG_STARTS[i]) / SEG_LENGTHS[i]
            result.append((i + 1, frac, h, max(10, int(h * 1.12)), .018))
        return result

    upper = [(48,19),(65,11),(81,16),(94,68),(97,59),(111,36),(128,10),
             (145,18),(150,25),(155,24),(166,12),(174,19),(189,10),
             (201,18),(217,15),(236,18),(263,12),(269,19),(288,11),
             (315,10),(323,24),(353,13),(372,35),(383,16),(392,70),
             (398,18),(415,12),(438,8),(461,32),(469,43),(500,13),
             (524,10),(533,14),(559,15),(575,23),(593,52),(609,29),
             (620,17),(643,30),(656,22),(665,18),(681,15),(697,35),
             (731,13),(753,27),(772,37),(797,47),(804,26),(828,11),
             (844,39),(856,57),(868,66),(886,22),(901,77),(918,23),(940,14)]
    top_data = _generate_half(rng, peaks(upper), base_n_per_seg=235)
    # 三处离散的高值群在全部子图共享
    for u, levels in [(323,[40,42,44,56,59,67]),(643,[48,54,58,60,61,64,70,73,75,87,89,129,133]),
                      (901,[111])]:
        x = _position(u)
        top_data = tuple(np.append(a,b) for a,b in zip(top_data, (
            np.full(len(levels),x), levels, np.full(len(levels),1+np.searchsorted(SEG_ENDS,x)))))

    lower = {
        "A":[(81,25),(93,71),(100,65),(118,48),(150,34),(178,24),(217,60),
             (265,54),(288,63),(349,36),(383,90),(392,84),(440,83),(461,65),
             (469,92),(494,38),(516,74),(568,76),(593,57),(624,67),(664,49),
             (700,38),(772,65),(797,74),(813,88),(887,68),(903,53),(938,31)],
        "B":[(53,34),(93,57),(127,32),(169,41),(196,27),(257,34),(288,89),
             (383,77),(392,75),(433,30),(469,41),(516,26),(618,33),(664,54),
             (716,31),(769,68),(797,31),(898,59),(946,35)],
        "C":[(51,56),(93,48),(149,62),(173,45),(225,41),(288,39),(357,37),
             (392,71),(395,101),(469,76),(516,34),(641,47),(717,33),(763,39),
             (797,69),(855,64),(903,49),(946,68)],
        "D":[(93,48),(137,45),(173,61),(197,32),(236,44),(294,29),(371,29),
             (383,63),(392,77),(469,71),(494,27),(548,54),(618,35),(716,31),
             (797,49),(844,31),(945,31)],
        "E":[(64,49),(149,64),(173,92),(240,63),(288,56),(317,27),(392,83),
             (469,43),(539,31),(602,44),(658,31),(744,37),(790,56),(845,36),(910,49)],
        "F":[(53,48),(93,73),(137,55),(173,39),(214,27),(288,85),(359,81),
             (383,75),(392,99),(469,51),(570,95),(602,115),(618,50),(664,54),
             (797,53),(868,44),(946,49)],
        "G":[(63,71),(93,64),(149,41),(173,88),(236,27),(288,61),(359,50),
             (392,78),(469,48),(570,35),(602,114),(618,40),(664,38),(797,57),
             (868,47),(946,36)]
    }
    calls = {
        "A":[(1,97,41,124,51,4,65,14),(2,236,18,201,29,6,201,17),
             (3,269,4,295,15,6,295,15),(4,323,7,346,15,8,346,15),
             (5,392,70,365,63,67,418,60),(6,469,5,502,15,3,438,14),
             (7,562,4,552,16,4,585,14),(8,593,52,566,46,57,620,50),
             (9,804,26,777,18,4,777,14),(10,938,7,966,17,6,907,16)],
        "B":[(11,97,59,64,73,6,64,31),(1,97,41,163,34,3,64,11),
             (12,188,10,256,13,9,232,23),(13,393,60,438,74,35,350,49),
             (14,495,9,454,23,3,540,17),(15,797,47,748,60,31,745,44),
             (16,900,13,865,51,9,811,15),(17,901,4,823,21,47,850,66),
             (18,943,12,941,31,21,941,42),(10,936,7,940,10,21,924,14)],
        "C":[(19,93,25,122,40,31,62,43),(20,97,8,61,16,7,62,18),
             (21,155,10,209,16,5,195,18),(22,173,33,220,47,37,221,51),
             (23,392,14,347,26,3,433,17),(5,392,70,438,83,59,438,47),
             (24,641,5,598,18,5,568,14),(25,643,133,703,135,48,689,35),
             (15,797,47,745,42,38,791,57),(26,821,5,801,19,29,865,17)],
        "D":[(27,155,25,104,39,22,110,38),(12,188,10,100,13,8,81,13),
             (28,201,18,224,37,4,249,13),(29,294,6,333,35,28,249,42),
             (30,373,9,365,12,13,358,20),(5,392,70,436,83,60,349,73),
             (31,392,18,475,20,38,435,41),(32,841,12,790,30,18,789,24),
             (33,868,66,824,54,9,887,12),(34,948,18,940,32,16,940,32)],
        "E":[(1,97,41,63,54,5,134,18),(35,97,8,62,13,3,61,39),
             (36,217,18,155,29,29,258,43),(37,317,8,262,12,27,357,29),
             (5,392,70,438,83,64,446,52),(38,468,32,425,45,6,455,14),
             (39,539,5,578,19,20,578,34),(24,641,5,687,19,4,687,18),
             (33,868,66,911,79,4,822,19),(40,897,4,944,18,12,941,26)],
        "F":[(41,64,10,69,43,7,69,29),(42,134,9,174,20,8,181,20),
             (22,173,33,190,47,39,148,48),(43,214,6,290,32,8,270,43),
             (44,294,9,361,11,15,356,19),(5,392,70,436,83,79,436,66),
             (45,664,6,621,19,5,621,17),(46,822,6,773,19,3,773,17),
             (47,856,56,899,69,5,931,11),(48,856,16,899,31,8,899,35)],
        "G":[(11,97,59,64,46,10,138,14),(49,53,5,61,24,3,61,33),
             (50,149,12,177,31,16,75,56),(51,175,7,168,10,10,195,35),
             (52,200,10,275,22,4,274,14),(53,406,11,449,30,7,449,21),
             (54,602,17,560,31,114,560,127),(55,649,12,701,12,5,604,25),
             (56,840,6,793,29,5,793,21),(16,903,13,939,26,6,939,17)]
    }

    # Exact aspect ratio matching 2905 x 3732 (AR = 0.7784)
    fig = plt.figure(figsize=(10.5, 13.36), facecolor="#FFFFFF")

    # Manual axes coordinates measured directly from reference image with clean row gaps
    row_y = [0.770, 0.520, 0.270, 0.020]
    ax_h = 0.221
    ax_a = fig.add_axes([0.044, row_y[0], 0.944, ax_h])
    for i, letter in enumerate("ABCDEFG"):
        ax = ax_a if i == 0 else fig.add_axes(
            [0.044 if i % 2 else 0.543, row_y[(i+1)//2], 0.445, ax_h])
        bot_data = _generate_half(rng, peaks(lower[letter]), base_n_per_seg=215, sign=-1)
        _draw_panel(ax, letter, f"分组{i+1}", top_data, bot_data, top_colors, top_badge,
                    panel_colors[letter], hl_color, thresh_color, calls[letter], is_wide=i == 0)

    return fig


def main():
    fig = build_figure()
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
