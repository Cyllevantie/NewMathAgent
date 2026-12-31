import os
import sys
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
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


def _lighten(color, amount=0.58):
    r, g, b = mcolors.to_rgb(color)
    return (r + (1.0 - r) * amount, g + (1.0 - g) * amount, b + (1.0 - b) * amount)


def _resolve_colors():
    """Return default Nature colors or theme-recolored palette when env overrides are set."""
    recolor_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    recolor_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    recolor_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor_pal or recolor_custom:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        c_blue = pal[0]
        c_red = pal[1]
        c_orange = pal[2]
        c_purple = pal[3]
        c_gray = "#8C8C8C"
        c_minus = "#1D1D1D"
        # Perturbation groups
        c_c1 = _lighten(c_orange, 0.35)
        c_c2 = c_blue
        c_c3 = _lighten(c_orange, 0.68)
        c_c4 = _lighten(c_blue, 0.58)
        # Time-series line & marker colors
        ts_i_line, ts_i_dot = _lighten(c_orange, 0.42), c_orange
        ts_j_line, ts_j_dot = _lighten(c_purple, 0.42), c_purple
        ts_k_line, ts_k_dot = _lighten(c_red, 0.42), c_red
    elif recolor_cmap:
        cmap = plt.get_cmap(recolor_cmap)
        c_blue = cmap(0.15)
        c_red = cmap(0.85)
        c_orange = cmap(0.62)
        c_purple = cmap(0.38)
        c_gray = "#8C8C8C"
        c_minus = "#1D1D1D"
        c_c1 = _lighten(c_orange, 0.35)
        c_c2 = c_blue
        c_c3 = _lighten(c_orange, 0.68)
        c_c4 = _lighten(c_blue, 0.58)
        ts_i_line, ts_i_dot = _lighten(c_orange, 0.42), c_orange
        ts_j_line, ts_j_dot = _lighten(c_purple, 0.42), c_purple
        ts_k_line, ts_k_dot = _lighten(c_red, 0.42), c_red
    else:
        c_blue = "#0F3AF5"
        c_red = "#F72B12"
        c_orange = "#FA980B"
        c_gray = "#8E8E90"
        c_minus = "#111111"
        c_c1 = "#F8C882"
        c_c2 = "#4A4FF5"
        c_c3 = "#FDE5C6"
        c_c4 = "#C9CDF8"
        ts_i_line, ts_i_dot = "#F8C978", "#FA980B"
        ts_j_line, ts_j_dot = "#C991C9", "#9C2E9D"
        ts_k_line, ts_k_dot = "#F89378", "#F72B12"

    return {
        "blue": c_blue,
        "red": c_red,
        "orange": c_orange,
        "gray": c_gray,
        "minus": c_minus,
        "c1": c_c1,
        "c2": c_c2,
        "c3": c_c3,
        "c4": c_c4,
        "ts_i_line": ts_i_line,
        "ts_i_dot": ts_i_dot,
        "ts_j_line": ts_j_line,
        "ts_j_dot": ts_j_dot,
        "ts_k_line": ts_k_line,
        "ts_k_dot": ts_k_dot,
    }


def _gauss_curve(x, peaks):
    y = np.zeros_like(x, dtype=float)
    for mu, sigma, amp in peaks:
        y += amp * np.exp(-0.5 * ((x - mu) / sigma) ** 2)
    return y


def _draw_ridge_hist(ax, layers, x_label, title=None, corner_text=None, base_label=None):
    """Draw stacked FlowJo-style distribution overlays with crisp baselines and arrow tips."""
    x = np.linspace(0.0, 1.0, 320)
    n = len(layers)
    spacing = 1.02
    ymax = n * spacing + 0.30

    for idx, layer in enumerate(layers):
        y0 = idx * spacing
        y = _gauss_curve(x, layer["peaks"])
        col = layer["color"]
        alpha = layer.get("alpha", 0.56)
        lw = layer.get("lw", 0.72)
        ax.plot([0.0, 1.0], [y0, y0], color=col, lw=0.65, alpha=0.85, zorder=idx * 2 + 1)
        ax.fill_between(x, y0, y0 + y, color=col, alpha=alpha, lw=0, zorder=idx * 2 + 2)
        ax.plot(x, y0 + y, color=col, lw=lw, zorder=idx * 2 + 3)

    if base_label:
        ax.text(
            0.46,
            0.14,
            base_label,
            fontsize=7.6,
            color="#222222",
            ha="left",
            va="bottom",
            zorder=20,
        )
    if corner_text:
        ax.text(
            0.05,
            ymax - 0.14,
            corner_text,
            fontsize=8.2,
            color="#111111",
            ha="left",
            va="top",
            zorder=20,
        )

    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, ymax)
    ax.set_yticks([])
    # Log-like minor tick marks without labels
    tick_pos = [0.06, 0.22, 0.35, 0.44, 0.55, 0.65, 0.73, 0.80, 0.86, 0.91]
    ax.set_xticks(tick_pos)
    ax.set_xticklabels([])
    ax.tick_params(axis="x", length=2.0, width=0.6, color="#222222", direction="out", pad=1)

    for spine in ("top", "right", "left", "bottom"):
        ax.spines[spine].set_linewidth(0.75)
        ax.spines[spine].set_color("#222222")

    # Small Nature-style axis arrows outside the bottom-right and top-left corners
    ax.annotate(
        "",
        xy=(1.09, 0.0),
        xytext=(0.98, 0.0),
        xycoords=("axes fraction", "axes fraction"),
        textcoords=("axes fraction", "axes fraction"),
        arrowprops=dict(arrowstyle="-|>", color="#222222", lw=0.75, mutation_scale=7.5),
        annotation_clip=False,
    )
    ax.annotate(
        "",
        xy=(0.0, 1.09),
        xytext=(0.0, 0.98),
        xycoords=("axes fraction", "axes fraction"),
        textcoords=("axes fraction", "axes fraction"),
        arrowprops=dict(arrowstyle="-|>", color="#222222", lw=0.75, mutation_scale=7.5),
        annotation_clip=False,
    )

    ax.set_ylabel("计数", fontsize=8.6, labelpad=3.5, color="#111111")
    ax.set_xlabel(x_label, fontsize=8.4, labelpad=4.0, color="#111111")
    if title:
        ax.set_title(title, fontsize=9.2, pad=9.0, color="#111111")


def _despine(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")
    ax.tick_params(axis="both", width=0.95, length=3.2, labelsize=8.1, colors="#111111", pad=2.6)


def _bracket(ax, x1, x2, y, label, yspan, fs=7.2, lw=0.88):
    ax.plot([x1, x2], [y, y], color="#111111", lw=lw, clip_on=False)
    ax.text(
        0.5 * (x1 + x2),
        y + yspan * 0.018,
        label,
        ha="center",
        va="bottom",
        fontsize=fs,
        color="#111111",
        clip_on=False,
    )


def _plot_dot_group(ax, groups, colors, yticks, yticklabels, ylabel, ylim, brackets, rng, dot_size=26, mean_half=0.22):
    for i, (vals, col) in enumerate(zip(groups, colors)):
        arr = np.asarray(vals, dtype=float)
        n = len(arr)
        # Symmetric deterministic jitter keeping points tightly clustered around x=i
        offsets = rng.uniform(-0.18, 0.18, size=n)
        if n >= 8:
            order = np.argsort(arr)
            # Spread dense mid-cluster horizontally
            for k in range(n):
                if k % 2 == 0:
                    offsets[order[k]] = -abs(offsets[order[k]])
                else:
                    offsets[order[k]] = abs(offsets[order[k]])
        ax.scatter(
            np.full(n, i) + offsets,
            arr,
            s=dot_size,
            color=col,
            edgecolors="#111111",
            linewidths=0.62,
            zorder=4,
            clip_on=False,
        )
        mean = float(np.mean(arr))
        sem = float(np.std(arr, ddof=1) / np.sqrt(n)) if n > 1 else 0.0
        ax.plot([i - mean_half, i + mean_half], [mean, mean], color="#111111", lw=1.15, zorder=5)
        ax.errorbar(
            [i],
            [mean],
            yerr=[sem],
            color="#111111",
            elinewidth=0.82,
            capsize=2.4,
            capthick=0.82,
            fmt="none",
            zorder=5,
        )

    ax.set_xlim(-0.58, len(groups) - 0.42)
    ax.set_ylim(*ylim)
    ax.set_yticks(yticks)
    ax.set_yticklabels(yticklabels)
    ax.set_ylabel(ylabel, fontsize=8.6, labelpad=3.2, color="#111111")
    ax.set_xticks([])
    _despine(ax)

    yspan = ylim[1] - ylim[0]
    for x1, x2, yb, txt in brackets:
        _bracket(ax, x1, x2, yb, txt, yspan)


def _draw_condition_matrix(ax):
    """Draw the 3-row condition table below 4-group perturbation scatter plots (d, e, f)."""
    rows = [
        ("工况:", ["−", "−", "+", "+"]),
        ("对照输入:", ["+", "−", "+", "−"]),
        ("目标输入:", ["−", "+", "−", "+"]),
    ]
    y_positions = [-0.088, -0.180, -0.272]
    for (name, syms), yp in zip(rows, y_positions):
        ax.text(
            -0.66,
            yp,
            name,
            transform=ax.get_xaxis_transform(),
            ha="right",
            va="center",
            fontsize=7.1,
            color="#111111",
            clip_on=False,
        )
        for xi, sym in enumerate(syms):
            ax.text(
                xi,
                yp,
                sym,
                transform=ax.get_xaxis_transform(),
                ha="center",
                va="center",
                fontsize=7.8,
                color="#111111",
                clip_on=False,
            )


def _draw_source_legend(fig, x_left, y_top, colors, title="样本来源"):
    """Draw compact stacked circular legend matching panels a, g, h."""
    items = [
        ("对照样本组", colors["blue"]),
        ("工况异常组", colors["red"]),
        ("主线监测组", colors["orange"]),
    ]
    fig.text(x_left, y_top, title, fontsize=8.4, color="#111111", ha="left", va="center")
    ax_leg = fig.add_axes([x_left, y_top - 0.138, 0.078, 0.126], frameon=False)
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")
    ys = [0.80, 0.48, 0.16]
    for y, (lbl, col) in zip(ys, items):
        ax_leg.scatter([0.07], [y], s=42, color=col, edgecolors="#111111", linewidths=0.72, zorder=3)
        ax_leg.text(0.19, y, lbl, fontsize=7.8, color="#111111", ha="left", va="center")


def _plot_timeseries(ax, means, sems, line_col, dot_col, yticks, yticklabels, ylim, title, ylabel=None):
    xs = np.array([0, 1, 2, 3], dtype=float)
    ax.plot(
        xs,
        means,
        color=line_col,
        lw=4.2,
        solid_capstyle="round",
        solid_joinstyle="round",
        zorder=2,
    )
    ax.errorbar(
        xs,
        means,
        yerr=sems,
        fmt="none",
        ecolor="#111111",
        elinewidth=0.95,
        capsize=2.6,
        capthick=0.95,
        zorder=3,
    )
    ax.scatter(
        xs,
        means,
        s=42,
        color=dot_col,
        edgecolors="#111111",
        linewidths=0.75,
        zorder=4,
    )
    ax.set_xlim(-0.48, 3.48)
    ax.set_ylim(*ylim)
    ax.set_xticks(xs)
    ax.set_xticklabels(["0", "7", "14", "28"])
    ax.set_yticks(yticks)
    ax.set_yticklabels(yticklabels)
    ax.set_xlabel("时间 (天)", fontsize=8.6, labelpad=3.2, color="#111111")
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=8.6, labelpad=3.4, color="#111111")
    ax.set_title(title, fontsize=9.0, pad=6.8, color="#111111")
    _despine(ax)


def build_figure():
    rng = np.random.default_rng(42)
    C = _resolve_colors()

    fig = plt.figure(figsize=(16.8, 7.46), facecolor="#FFFFFF")

    # =========================================================================
    # Panel letters (a–k) positioned to match Nature reference grid
    # =========================================================================
    panel_labels = [
        ("a", 0.008, 0.968),
        ("b", 0.308, 0.968),
        ("c", 0.436, 0.968),
        ("d", 0.742, 0.968),
        ("e", 0.008, 0.625),
        ("f", 0.244, 0.625),
        ("g", 0.474, 0.625),
        ("h", 0.742, 0.625),
        ("i", 0.008, 0.278),
        ("j", 0.352, 0.278),
        ("k", 0.692, 0.278),
    ]
    for ch, lx, ly in panel_labels:
        fig.text(lx, ly, ch, fontsize=14.2, fontweight="bold", color="#111111", ha="left", va="center")

    # =========================================================================
    # Row 1: a, b, c, d  (y=0.715, h=0.195)
    # =========================================================================
    r1_y, r1_h = 0.712, 0.195

    # Panel a: stacked ridge histogram + 3-group dot plot + source legend
    ax_a_hist = fig.add_axes([0.022, r1_y, 0.088, r1_h])
    _draw_ridge_hist(
        ax_a_hist,
        layers=[
            {"color": C["gray"], "alpha": 0.50, "peaks": [(0.34, 0.045, 1.32), (0.40, 0.025, 0.32)]},
            {"color": C["blue"], "alpha": 0.55, "peaks": [(0.52, 0.022, 1.05), (0.48, 0.018, 0.25)]},
            {"color": C["red"], "alpha": 0.54, "peaks": [(0.38, 0.036, 1.15), (0.44, 0.022, 0.38)]},
            {"color": C["orange"], "alpha": 0.56, "peaks": [(0.36, 0.034, 1.18), (0.43, 0.030, 0.42)]},
        ],
        x_label="通道 A (500/510)",
        title="基准通道筛选簇",
        base_label="空白基准",
    )

    ax_a_dot = fig.add_axes([0.160, r1_y, 0.056, r1_h])
    a_blue = [1080, 1210, 1340, 1450, 1620, 2120, 3050, 3380, 4420, 4880, 5240]
    a_red = [360, 440, 510, 590, 680, 740, 820, 960, 1080, 1210, 1430, 1520]
    a_orange = [320, 380, 460, 520, 640, 720, 850, 1180]
    _plot_dot_group(
        ax_a_dot,
        groups=[a_blue, a_red, a_orange],
        colors=[C["blue"], C["red"], C["orange"]],
        yticks=[0, 1000, 2000, 3000, 4000, 5000],
        yticklabels=["0", "1,000", "2,000", "3,000", "4,000", "5,000"],
        ylabel="信号 A 强度",
        ylim=(0, 5600),
        brackets=[
            (0, 1, 5220, "<0.0001"),
            (0, 2, 5880, "<0.0001"),
            (1, 2, 1980, "0.7763"),
        ],
        rng=rng,
        dot_size=31,
    )
    _draw_source_legend(fig, 0.222, 0.905, C)

    # Panel b: paired dot-line plot
    ax_b = fig.add_axes([0.366, r1_y, 0.048, r1_h])
    b_minus = np.array([1340, 1380, 1420, 1480, 1510, 1570, 1610], dtype=float)
    b_plus = np.array([190, 380, 420, 490, 530, 560, 980], dtype=float)
    for m_val, p_val in zip(b_minus, b_plus):
        ax_b.plot([0, 1], [m_val, p_val], color="#111111", lw=0.88, zorder=2)
    ax_b.scatter(np.zeros(len(b_minus)), b_minus, s=34, color=C["minus"], edgecolors="#111111", linewidths=0.60, zorder=4)
    ax_b.scatter(np.ones(len(b_plus)), b_plus, s=34, color=C["red"], edgecolors="#111111", linewidths=0.65, zorder=4)
    ax_b.set_xlim(-0.55, 1.55)
    ax_b.set_ylim(0, 2000)
    ax_b.set_yticks([0, 500, 1000, 1500, 2000])
    ax_b.set_yticklabels(["0", "500", "1,000", "1,500", "2,000"])
    ax_b.set_xticks([0, 1])
    ax_b.set_xticklabels(["−", "+"], fontsize=8.8)
    ax_b.set_ylabel("信号 A 强度", fontsize=8.6, labelpad=3.2, color="#111111")
    ax_b.text(-0.52, -0.095, "工况", transform=ax_b.get_xaxis_transform(), fontsize=7.9, fontweight="bold", ha="right", va="center")
    _despine(ax_b)
    _bracket(ax_b, 0, 1, 2000, "0.0002", 2000)

    # Panel c: 3 bar+dot plots (指标 M1, M2, M3)
    c_specs = [
        (
            0.496,
            "指标 M1",
            [0.118, 0.125, 0.130, 0.136, 0.195],
            [0.068, 0.072, 0.076, 0.079, 0.083],
            [0, 0.05, 0.10, 0.15, 0.20],
            ["0", "0.05", "0.10", "0.15", "0.20"],
            (0, 0.205),
            "0.0037",
            "相对响应比值",
        ),
        (
            0.596,
            "指标 M2",
            [0.24e-5, 0.28e-5, 0.45e-5, 0.61e-5, 0.72e-5, 1.56e-5],
            [0.03e-5, 0.06e-5, 0.35e-5, 0.46e-5, 0.61e-5, 0.90e-5],
            [0, 0.5e-5, 1.0e-5, 1.5e-5, 2.0e-5],
            ["0", "0.5", "1.0", "1.5", "2.0"],
            (0, 2.05e-5),
            "0.4334",
            r"比值 ($\times 10^{-5}$)",
        ),
        (
            0.692,
            "指标 M3",
            [0.09e-5, 0.22e-5, 0.26e-5, 0.38e-5, 0.85e-5, 1.72e-5],
            [0.04e-5, 0.08e-5, 0.13e-5, 0.18e-5, 0.21e-5, 0.64e-5],
            [0, 0.5e-5, 1.0e-5, 1.5e-5, 2.0e-5],
            ["0", "0.5", "1.0", "1.5", "2.0"],
            (0, 2.05e-5),
            "0.2165",
            r"比值 ($\times 10^{-5}$)",
        ),
    ]
    for cx, title, d_minus, d_plus, yt, ytl, yl, ptxt, yl_txt in c_specs:
        ax_c = fig.add_axes([cx, r1_y, 0.043, r1_h])
        means = [np.mean(d_minus), np.mean(d_plus)]
        sems = [
            np.std(d_minus, ddof=1) / np.sqrt(len(d_minus)),
            np.std(d_plus, ddof=1) / np.sqrt(len(d_plus)),
        ]
        ax_c.bar([0, 1], means, width=0.58, facecolor="#FFFFFF", edgecolor="#111111", linewidth=0.95, zorder=2)
        ax_c.errorbar(
            [0, 1],
            means,
            yerr=sems,
            fmt="none",
            ecolor="#111111",
            elinewidth=0.9,
            capsize=2.6,
            capthick=0.9,
            zorder=3,
        )
        for xi, (arr, col) in enumerate([(d_minus, C["minus"]), (d_plus, C["red"])]):
            jit = rng.uniform(-0.12, 0.12, size=len(arr))
            ax_c.scatter(np.full(len(arr), xi) + jit, arr, s=28, color=col, edgecolors="#111111", linewidths=0.55, zorder=4)
        ax_c.set_xlim(-0.58, 1.58)
        ax_c.set_ylim(*yl)
        ax_c.set_yticks(yt)
        ax_c.set_yticklabels(ytl)
        ax_c.set_xticks([0, 1])
        ax_c.set_xticklabels(["−", "+"], fontsize=8.8)
        ax_c.set_ylabel(yl_txt, fontsize=8.0, labelpad=2.8, color="#111111")
        ax_c.set_title(title, fontsize=9.0, pad=14.5, color="#111111")
        ax_c.text(0.5, yl[1] * 1.015, ptxt, ha="center", va="bottom", fontsize=7.2, color="#111111", clip_on=False)
        _despine(ax_c)
        if cx < 0.52:
            ax_c.text(-0.54, -0.095, "工况", transform=ax_c.get_xaxis_transform(), fontsize=7.7, ha="right", va="center")

    # Panel d: stacked ridge histogram (总量) + 4-group dot plot
    ax_d_hist = fig.add_axes([0.783, r1_y, 0.074, r1_h])
    _draw_ridge_hist(
        ax_d_hist,
        layers=[
            {"color": C["gray"], "alpha": 0.52, "peaks": [(0.22, 0.024, 1.38)]},
            {"color": C["c2"], "alpha": 0.85, "peaks": [(0.74, 0.026, 1.38)]},
            {"color": C["c1"], "alpha": 0.58, "peaks": [(0.59, 0.030, 1.18)]},
            {"color": C["c3"], "alpha": 0.65, "peaks": [(0.56, 0.026, 1.18)]},
            {"color": C["c4"], "alpha": 0.72, "peaks": [(0.71, 0.026, 1.32)]},
        ],
        x_label="通道 B 响应",
        title="目标通道筛选",
        corner_text="总量",
        base_label="背景对照",
    )

    ax_d_dot = fig.add_axes([0.916, r1_y, 0.068, r1_h])
    d_c1 = [3850, 4120, 4280, 4560, 4720]
    d_c2 = [7980, 8620, 8950, 9120, 9450]
    d_c3 = [3080, 3420, 3680, 3910, 4210]
    d_c4 = [7020, 7680, 8150, 8450, 8920]
    _plot_dot_group(
        ax_d_dot,
        groups=[d_c1, d_c2, d_c3, d_c4],
        colors=[C["c1"], C["c2"], C["c3"], C["c4"]],
        yticks=[0, 2500, 5000, 7500, 10000],
        yticklabels=["0", "2,500", "5,000", "7,500", "10,000"],
        ylabel="总信号 B 强度",
        ylim=(0, 10200),
        brackets=[
            (0, 1, 10050, "<0.0001"),
            (0, 2, 5450, "0.0732"),
            (1, 3, 10950, "0.0117"),
            (2, 3, 9750, "<0.0001"),
            (0, 3, 12180, "<0.0001"),
        ],
        rng=rng,
        dot_size=30,
    )
    _draw_condition_matrix(ax_d_dot)

    # =========================================================================
    # Row 2: e, f, g, h  (y=0.382, h=0.188)
    # =========================================================================
    r2_y, r2_h = 0.382, 0.188

    # Panel e
    ax_e_hist = fig.add_axes([0.022, r2_y, 0.088, r2_h])
    _draw_ridge_hist(
        ax_e_hist,
        layers=[
            {"color": C["gray"], "alpha": 0.52, "peaks": [(0.26, 0.042, 1.32)]},
            {"color": C["c1"], "alpha": 0.68, "peaks": [(0.38, 0.036, 1.25)]},
            {"color": C["c2"], "alpha": 0.85, "peaks": [(0.62, 0.056, 1.28)]},
            {"color": C["c3"], "alpha": 0.68, "peaks": [(0.30, 0.032, 1.25)]},
            {"color": C["c4"], "alpha": 0.72, "peaks": [(0.31, 0.036, 1.22)]},
        ],
        x_label="通道 A (500/510)",
        title="目标通道筛选",
        base_label="空白基准",
    )

    ax_e_dot = fig.add_axes([0.160, r2_y, 0.068, r2_h])
    e_c1 = [1060, 1280, 1340, 1520, 1580]
    e_c2 = [2120, 2680, 2890, 2960, 3410]
    e_c3 = [90, 120, 150, 190, 210]
    e_c4 = [170, 230, 260, 320, 360]
    _plot_dot_group(
        ax_e_dot,
        groups=[e_c1, e_c2, e_c3, e_c4],
        colors=[C["c1"], C["c2"], C["c3"], C["c4"]],
        yticks=[0, 1000, 2000, 3000, 4000],
        yticklabels=["0", "1,000", "2,000", "3,000", "4,000"],
        ylabel="信号 A 强度",
        ylim=(0, 4150),
        brackets=[
            (0, 1, 3820, "<0.0001"),
            (0, 2, 4340, "<0.0001"),
            (1, 3, 4860, "<0.0001"),
            (0, 3, 5360, "0.0010"),
            (2, 3, 620, "0.6805"),
        ],
        rng=rng,
        dot_size=30,
    )
    _draw_condition_matrix(ax_e_dot)

    # Panel f
    ax_f_hist = fig.add_axes([0.258, r2_y, 0.088, r2_h])
    _draw_ridge_hist(
        ax_f_hist,
        layers=[
            {"color": C["gray"], "alpha": 0.52, "peaks": [(0.24, 0.025, 1.32)]},
            {"color": C["c1"], "alpha": 0.65, "peaks": [(0.56, 0.042, 1.18)]},
            {"color": C["c2"], "alpha": 0.85, "peaks": [(0.68, 0.036, 1.28)]},
            {"color": C["c3"], "alpha": 0.65, "peaks": [(0.53, 0.044, 1.15)]},
            {"color": C["c4"], "alpha": 0.72, "peaks": [(0.56, 0.042, 1.18)]},
        ],
        x_label="通道 B 响应",
        title="目标通道筛选",
        corner_text="表层",
        base_label="背景对照",
    )

    ax_f_dot = fig.add_axes([0.394, r2_y, 0.068, r2_h])
    f_c1 = [1150, 2580, 2940, 3260, 3440]
    f_c2 = [4420, 4610, 4780, 4960, 5140]
    f_c3 = [1920, 2240, 2480, 2580, 2720]
    f_c4 = [2080, 2380, 2560, 2810, 2980]
    _plot_dot_group(
        ax_f_dot,
        groups=[f_c1, f_c2, f_c3, f_c4],
        colors=[C["c1"], C["c2"], C["c3"], C["c4"]],
        yticks=[0, 2000, 4000, 6000],
        yticklabels=["0", "2,000", "4,000", "6,000"],
        ylabel="表层信号 B 强度",
        ylim=(0, 6100),
        brackets=[
            (0, 1, 5600, "<0.0001"),
            (0, 1.92, 3680, "0.8259"),
            (2.08, 3, 3680, "0.9835"),
            (1, 3, 6280, "<0.0001"),
            (0, 3, 7020, "0.9582"),
        ],
        rng=rng,
        dot_size=30,
    )
    _draw_condition_matrix(ax_f_dot)

    # Panel g
    ax_g_hist = fig.add_axes([0.488, r2_y, 0.088, r2_h])
    _draw_ridge_hist(
        ax_g_hist,
        layers=[
            {"color": C["gray"], "alpha": 0.52, "peaks": [(0.31, 0.056, 1.18)]},
            {"color": C["blue"], "alpha": 0.54, "peaks": [(0.62, 0.045, 1.05)]},
            {"color": C["red"], "alpha": 0.54, "peaks": [(0.39, 0.068, 1.12)]},
            {"color": C["orange"], "alpha": 0.56, "peaks": [(0.36, 0.072, 1.10)]},
        ],
        x_label="通道 B 响应",
        title="基准通道筛选簇",
        corner_text="表层",
        base_label="背景对照",
    )

    ax_g_dot = fig.add_axes([0.618, r2_y, 0.054, r2_h])
    g_blue = [1180, 1280, 1340, 1460, 1520, 1650, 1780, 2080, 2450, 3620]
    g_red = [280, 340, 410, 490, 560, 620, 710, 820, 960, 1020]
    g_orange = [400, 460, 510, 560, 610, 680]
    _plot_dot_group(
        ax_g_dot,
        groups=[g_blue, g_red, g_orange],
        colors=[C["blue"], C["red"], C["orange"]],
        yticks=[0, 1000, 2000, 3000, 4000],
        yticklabels=["0", "1,000", "2,000", "3,000", "4,000"],
        ylabel="表层信号 B 强度",
        ylim=(0, 4100),
        brackets=[
            (0, 1, 3860, "<0.0001"),
            (0, 2, 4390, "<0.0001"),
            (1, 2, 1340, "0.9464"),
        ],
        rng=rng,
        dot_size=30,
    )
    _draw_source_legend(fig, 0.676, 0.562, C)

    # Panel h
    ax_h_hist = fig.add_axes([0.758, r2_y, 0.088, r2_h])
    _draw_ridge_hist(
        ax_h_hist,
        layers=[
            {"color": C["gray"], "alpha": 0.52, "peaks": [(0.24, 0.025, 1.32)]},
            {"color": C["blue"], "alpha": 0.54, "peaks": [(0.59, 0.044, 1.15)]},
            {"color": C["red"], "alpha": 0.54, "peaks": [(0.57, 0.046, 1.15)]},
            {"color": C["orange"], "alpha": 0.56, "peaks": [(0.57, 0.042, 1.15)]},
        ],
        x_label="通道 B 响应",
        title="基准通道筛选簇",
        corner_text="总量",
        base_label="背景对照",
    )

    ax_h_dot = fig.add_axes([0.884, r2_y, 0.052, r2_h])
    h_blue = [3550, 4120, 4680, 4950, 5120, 5880, 6420, 7250, 8120, 8680]
    h_red = [3620, 4280, 4560, 4920, 5350, 5980, 6820, 7450, 8820, 10850]
    h_orange = [4650, 4980, 5210, 5580, 6120, 6680]
    _plot_dot_group(
        ax_h_dot,
        groups=[h_blue, h_red, h_orange],
        colors=[C["blue"], C["red"], C["orange"]],
        yticks=[0, 5000, 10000, 15000],
        yticklabels=["0", "5,000", "10,000", "15,000"],
        ylabel="总信号 B 强度",
        ylim=(0, 15500),
        brackets=[
            (0, 1, 12900, "0.8443"),
            (1, 2, 11400, "0.6578"),
            (0, 2, 15100, "0.9153"),
        ],
        rng=rng,
        dot_size=30,
    )
    _draw_source_legend(fig, 0.940, 0.562, C)

    # =========================================================================
    # Row 3: i, j, k  (y=0.072, h=0.165)
    # =========================================================================
    r3_y, r3_h = 0.072, 0.165

    # Panel i
    ax_i1 = fig.add_axes([0.058, r3_y, 0.095, r3_h])
    _plot_timeseries(
        ax_i1,
        means=[2000, 4000, 3420, 1750],
        sems=[160, 320, 260, 360],
        line_col=C["ts_i_line"],
        dot_col=C["ts_i_dot"],
        yticks=[0, 1000, 2000, 3000, 4000, 5000],
        yticklabels=["0", "1,000", "2,000", "3,000", "4,000", "5,000"],
        ylim=(0, 5100),
        title="采样区 I",
        ylabel="表层信号 B 强度",
    )
    ax_i2 = fig.add_axes([0.206, r3_y, 0.095, r3_h])
    _plot_timeseries(
        ax_i2,
        means=[2350, 7250, 4020, 2120],
        sems=[360, 2120, 1280, 410],
        line_col=C["ts_i_line"],
        dot_col=C["ts_i_dot"],
        yticks=[0, 2000, 4000, 6000, 8000, 10000],
        yticklabels=["0", "2,000", "4,000", "6,000", "8,000", "10,000"],
        ylim=(0, 10200),
        title="采样区 II",
    )

    # Panel j
    ax_j1 = fig.add_axes([0.398, r3_y, 0.095, r3_h])
    _plot_timeseries(
        ax_j1,
        means=[5420, 5440, 8980, 11350],
        sems=[240, 260, 360, 620],
        line_col=C["ts_j_line"],
        dot_col=C["ts_j_dot"],
        yticks=[0, 5000, 10000, 15000],
        yticklabels=["0", "5,000", "10,000", "15,000"],
        ylim=(0, 15200),
        title="采样区 I",
        ylabel="总信号 B 强度",
    )
    ax_j2 = fig.add_axes([0.548, r3_y, 0.095, r3_h])
    _plot_timeseries(
        ax_j2,
        means=[9350, 5120, 9320, 12680],
        sems=[3100, 520, 610, 1850],
        line_col=C["ts_j_line"],
        dot_col=C["ts_j_dot"],
        yticks=[0, 5000, 10000, 15000, 20000],
        yticklabels=["0", "5,000", "10,000", "15,000", "20,000"],
        ylim=(0, 20200),
        title="采样区 II",
    )

    # Panel k
    ax_k1 = fig.add_axes([0.740, r3_y, 0.095, r3_h])
    _plot_timeseries(
        ax_k1,
        means=[3360, 790, 640, 190],
        sems=[260, 110, 95, 70],
        line_col=C["ts_k_line"],
        dot_col=C["ts_k_dot"],
        yticks=[0, 1000, 2000, 3000, 4000],
        yticklabels=["0", "1,000", "2,000", "3,000", "4,000"],
        ylim=(0, 4100),
        title="采样区 I",
        ylabel="信号 A 强度",
    )
    ax_k2 = fig.add_axes([0.888, r3_y, 0.095, r3_h])
    _plot_timeseries(
        ax_k2,
        means=[590, 1240, 630, 210],
        sems=[80, 310, 175, 65],
        line_col=C["ts_k_line"],
        dot_col=C["ts_k_dot"],
        yticks=[0, 500, 1000, 1500, 2000],
        yticklabels=["0", "500", "1,000", "1,500", "2,000"],
        ylim=(0, 2040),
        title="采样区 II",
    )

    # Subtle invisible corner anchors to lock exact aspect ratio with bbox_inches="tight"
    fig.text(0.002, 0.004, " ", fontsize=1, alpha=0.0)
    fig.text(0.998, 0.994, " ", fontsize=1, alpha=0.0)

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d08949.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
