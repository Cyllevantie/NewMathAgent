import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.patches import Rectangle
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


def _blend_with_white(color, alpha):
    rgb = np.array(mcolors.to_rgb(color))
    return tuple((1.0 - alpha) * 1.0 + alpha * rgb)


def _resolve_theme():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if not env_pal and not env_custom and not env_cmap:
        return {
            "recolor": False,
            "bg": "#FFFFFF",
            "stripe": "#EEF2F3",
            "summary_stripe": "#EEF2F3",
            "header_bg": "#FFFFFF",
            "header_text": "#111111",
            "header_rule": "#D0D2D2",
            "text": "#151515",
            "marker": "#000000",
            "whisker": "#111111",
            "ref_line": "#222222",
            "axis": "#111111",
        }

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        c_main = mcolors.to_hex(cmap(0.75))
        c_alt = mcolors.to_hex(cmap(0.30))
    else:
        pal = get_palette("auto")
        c_main = pal[0]
        c_alt = pal[1] if len(pal) > 1 else pal[0]

    return {
        "recolor": True,
        "bg": "#FFFFFF",
        "stripe": _blend_with_white(c_main, 0.42),
        "summary_stripe": _blend_with_white(c_alt, 0.50),
        "header_bg": _blend_with_white(c_alt, 0.30),
        "header_text": c_main,
        "header_rule": c_main,
        "text": "#151515",
        "marker": c_main,
        "whisker": c_main,
        "ref_line": c_alt,
        "axis": c_main,
    }


# ---------------------------------------------------------------------------
# Data rows (37 rows, domain-desensitized & Chinese-localized 1:1 counterpart)
# Tuple format: (kind, label, grp_a, grp_b, rr, lo, hi, p_inter)
# kind: "summary" | "header" | "item"
# ---------------------------------------------------------------------------
ROWS = [
    ("summary", "全部样本", "590/1564 (37.7)", "319/960 (33.2)", 1.19, 1.06, 1.33, None),
    ("header", "运行周期，月", None, None, None, None, None, "0.66"),
    ("item", "≤72", "402/857 (46.9)", "188/422 (44.5)", 1.20, 1.05, 1.36, None),
    ("item", ">72", "188/707 (26.6)", "131/538 (24.3)", 1.18, 0.97, 1.45, None),
    ("header", "节点类别", None, None, None, None, None, "1.00"),
    ("item", "类别 A", "231/664 (34.8)", "124/415 (29.9)", 1.15, 0.95, 1.38, None),
    ("item", "类别 B", "359/900 (39.9)", "195/545 (35.8)", 1.21, 1.05, 1.39, None),
    ("header", "高负载状态", None, None, None, None, None, "0.72"),
    ("item", "否", "480/1228 (39.1)", "251/737 (34.1)", 1.17, 1.03, 1.32, None),
    ("item", "是", "110/336 (32.7)", "68/223 (30.5)", 1.26, 0.98, 1.61, None),
    ("header", "间歇性波动", None, None, None, None, None, "0.54"),
    ("item", "否", "326/817 (39.9)", "212/590 (35.9)", 1.15, 1.00, 1.33, None),
    ("item", "是", "264/747 (35.3)", "107/370 (28.9)", 1.20, 1.01, 1.44, None),
    ("header", "基线复杂度评分", None, None, None, None, None, "0.45"),
    ("item", "≤13", "393/777 (50.6)", "259/616 (42.0)", 1.15, 1.02, 1.30, None),
    ("item", ">13", "197/787 (25.0)", "60/344 (17.4)", 1.28, 0.99, 1.66, None),
    ("header", "初始稳定性等级", None, None, None, None, None, "0.34"),
    ("item", "0", "565/1456 (38.8)", "308/896 (34.4)", 1.18, 1.05, 1.32, None),
    ("item", "1", "25/108 (23.1)", "11/64 (17.2)", 1.76, 0.87, 3.54, None),
    ("header", "基线完整性指数", None, None, None, None, None, "0.32"),
    ("item", "≤14", "389/1175 (33.1)", "194/649 (29.9)", 1.17, 1.01, 1.35, None),
    ("item", ">14", "201/389 (51.7)", "125/311 (40.2)", 1.20, 1.02, 1.43, None),
    ("header", "异常响应至检测时延，min", None, None, None, None, None, "0.78"),
    ("item", "≤286", "329/838 (39.3)", "152/426 (35.7)", 1.19, 1.02, 1.38, None),
    ("item", ">286", "261/726 (36.0)", "167/534 (31.3)", 1.23, 1.05, 1.44, None),
    ("header", "成因分型", None, None, None, None, None, "0.33"),
    ("item", "主干型 (T1)", "171/429 (39.9)", "116/289 (40.1)", 1.05, 0.87, 1.26, None),
    ("item", "级联型 (T2)", "302/814 (37.1)", "117/403 (29.0)", 1.26, 1.06, 1.50, None),
    ("item", "其他或未知", "117/321 (36.4)", "86/268 (32.1)", 1.32, 1.03, 1.69, None),
    ("header", "阻塞位置", None, None, None, None, None, "0.59"),
    ("item", "节点 M2", "361/964 (37.4)", "144/461 (31.2)", 1.19, 1.02, 1.39, None),
    ("item", "节点 M3/4", "103/280 (36.8)", "57/145 (39.3)", 0.98, 0.76, 1.27, None),
    ("item", "链路 A", "83/208 (39.9)", "58/180 (32.2)", 1.31, 1.00, 1.72, None),
    ("item", "链路 B", "43/112 (38.4)", "60/174 (34.5)", 1.32, 0.96, 1.82, None),
    ("header", "前置预处理", None, None, None, None, None, "<0.01"),
    ("item", "否", "389/1040 (37.4)", "187/638 (29.3)", 1.34, 1.16, 1.55, None),
    ("item", "是", "201/524 (38.4)", "132/322 (41.0)", 1.00, 0.85, 1.19, None),
]


def build_figure():
    theme = _resolve_theme()
    n_rows = len(ROWS)

    # Match reference image aspect ratio 3333 / 3147 = 1.0591
    fig_w, fig_h = 11.11, 10.49
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor=theme["bg"])

    # Full-canvas background & table layer
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor=theme["bg"])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Vertical layout fractions
    rows_top = 0.942
    rows_bot = 0.056
    rh = (rows_top - rows_bot) / n_rows

    # Horizontal column anchors (aligned to reference proportions)
    x_sub = 0.008
    x_sub_ind = 0.022
    x_grp_a = 0.384
    x_grp_b = 0.500
    x_rr = 0.623
    x_p = 0.955

    # Forest plot horizontal extent (log scale 0.5 .. 2.0, 1.0 at ~0.799)
    fp_x0 = 0.690
    fp_x1 = 0.908
    xmin, xmax = 0.5, 2.0

    # Subtle header shading in recolor mode only
    if theme["recolor"]:
        ax.add_patch(
            Rectangle(
                (0.0, rows_top),
                1.0,
                1.0 - rows_top,
                facecolor=theme["header_bg"],
                edgecolor="none",
                zorder=0,
            )
        )
        ax.plot([0.0, 1.0], [rows_top, rows_top], color=theme["header_rule"], lw=1.0, zorder=2)

    # Header labels
    hdr_y = rows_top + (0.996 - rows_top) * 0.48
    hdr_kw = dict(
        fontsize=10.2,
        fontweight="bold",
        color=theme["header_text"],
        va="center",
        linespacing=1.22,
        zorder=3,
    )
    ax.text(x_sub, hdr_y, "分层亚组", ha="left", **hdr_kw)
    ax.text(x_grp_a, hdr_y, "增强策略\n干预组", ha="center", **hdr_kw)
    ax.text(x_grp_b, hdr_y, "标准方案\n对照组", ha="center", **hdr_kw)
    ax.text(x_rr, hdr_y, "校正相对风险比\n(95% CI)", ha="center", **hdr_kw)
    ax.text(x_p, hdr_y, "交互效应\nP 值", ha="center", **hdr_kw)

    # Alternating row stripes & tabular text
    txt_kw = dict(
        fontsize=9.7,
        fontweight="normal",
        color=theme["text"],
        va="center",
        zorder=3,
    )

    for i, (kind, label, grp_a, grp_b, rr, lo, hi, p_inter) in enumerate(ROWS):
        y_top = rows_top - i * rh
        y_bot = y_top - rh
        y_mid = 0.5 * (y_top + y_bot)

        # Even-indexed rows are shaded (#EEF2F3 in default mode)
        if i % 2 == 0:
            fc = theme["summary_stripe"] if kind == "summary" else theme["stripe"]
            ax.add_patch(
                Rectangle(
                    (0.0, y_bot),
                    1.0,
                    rh,
                    facecolor=fc,
                    edgecolor="none",
                    zorder=0,
                )
            )

        # Subgroup label
        if kind == "item":
            ax.text(x_sub_ind, y_mid, label, ha="left", **txt_kw)
        else:
            ax.text(x_sub, y_mid, label, ha="left", **txt_kw)

        # Numeric table columns
        if grp_a is not None:
            ax.text(x_grp_a, y_mid, grp_a, ha="center", **txt_kw)
        if grp_b is not None:
            ax.text(x_grp_b, y_mid, grp_b, ha="center", **txt_kw)
        if rr is not None:
            ci_str = f"{rr:.2f} ({lo:.2f} – {hi:.2f})"
            ax.text(x_rr, y_mid, ci_str, ha="center", **txt_kw)
        if p_inter is not None:
            ax.text(x_p, y_mid, p_inter, ha="center", **txt_kw)

    # Dedicated forest plot axes aligned exactly with the table rows
    ax_fp = fig.add_axes(
        [fp_x0, rows_bot, fp_x1 - fp_x0, rows_top - rows_bot],
        facecolor="none",
    )
    ax_fp.set_xscale("log")
    ax_fp.set_xlim(xmin, xmax)
    ax_fp.set_ylim(n_rows - 0.5, -0.5)

    # Hide top, left, right spines; keep bottom spine crisp
    ax_fp.spines["top"].set_visible(False)
    ax_fp.spines["left"].set_visible(False)
    ax_fp.spines["right"].set_visible(False)
    ax_fp.spines["bottom"].set_color(theme["axis"])
    ax_fp.spines["bottom"].set_linewidth(0.95)
    ax_fp.set_yticks([])

    # Reference vertical dashed line at RR = 1.0
    ax_fp.plot(
        [1.0, 1.0],
        [-0.5, n_rows - 0.5],
        linestyle=(0, (3.2, 2.8)),
        linewidth=0.85,
        color=theme["ref_line"],
        zorder=2,
        clip_on=False,
    )

    # Forest plot markers, CI whiskers, caps, and right-truncation arrow
    cap_half = 0.20
    sq_size = 5.9
    lw_bar = 1.05
    for i, (kind, label, grp_a, grp_b, rr, lo, hi, p_inter) in enumerate(ROWS):
        if rr is None:
            continue
        y = float(i)
        clipped_hi = hi > xmax
        x_lo = max(lo, xmin)
        x_hi = xmax if clipped_hi else hi

        # Horizontal CI line
        ax_fp.plot(
            [x_lo, x_hi],
            [y, y],
            color=theme["whisker"],
            linewidth=lw_bar,
            zorder=3,
            solid_capstyle="butt",
        )

        # Left cap
        if lo >= xmin:
            ax_fp.plot(
                [lo, lo],
                [y - cap_half, y + cap_half],
                color=theme["whisker"],
                linewidth=lw_bar,
                zorder=3,
            )

        # Right cap or arrow
        if not clipped_hi:
            ax_fp.plot(
                [hi, hi],
                [y - cap_half, y + cap_half],
                color=theme["whisker"],
                linewidth=lw_bar,
                zorder=3,
            )
        else:
            ax_fp.annotate(
                "",
                xy=(xmax * 1.012, y),
                xytext=(xmax * 0.96, y),
                arrowprops=dict(
                    arrowstyle="->",
                    color=theme["whisker"],
                    lw=lw_bar,
                    mutation_scale=9.5,
                    shrinkA=0,
                    shrinkB=0,
                ),
                zorder=3,
                annotation_clip=False,
            )

        # Point estimate solid square
        ax_fp.plot(
            rr,
            y,
            marker="s",
            markersize=sq_size,
            color=theme["marker"],
            markeredgecolor=theme["marker"],
            markeredgewidth=0.6,
            zorder=4,
        )

    # Exact log ticks matching reference: major [0.5, 1, 2], minor [0.6, 0.7, 0.8, 0.9]
    ax_fp.xaxis.set_major_locator(mticker.FixedLocator([0.5, 1.0, 2.0]))
    ax_fp.xaxis.set_major_formatter(mticker.FixedFormatter(["0.5", "1", "2"]))
    ax_fp.xaxis.set_minor_locator(mticker.FixedLocator([0.6, 0.7, 0.8, 0.9]))
    ax_fp.xaxis.set_minor_formatter(mticker.NullFormatter())

    ax_fp.tick_params(
        axis="x",
        which="major",
        direction="out",
        length=6.0,
        width=0.95,
        pad=4.0,
        color=theme["axis"],
        labelcolor=theme["text"],
        labelsize=9.7,
    )
    ax_fp.tick_params(
        axis="x",
        which="minor",
        direction="out",
        length=3.6,
        width=0.85,
        color=theme["axis"],
    )

    ax_fp.set_xlabel(
        "校正相对风险比 (95% CI)",
        fontsize=10.3,
        color=theme["text"],
        labelpad=5.0,
    )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
