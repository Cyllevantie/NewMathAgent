import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, FancyArrowPatch, Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(hx):
    hx = hx.lstrip("#")
    return np.array([int(hx[i:i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def _rgb_to_hex(rgb):
    rgb = np.clip(rgb, 0.0, 1.0)
    return "#{:02X}{:02X}{:02X}".format(
        int(round(rgb[0] * 255)),
        int(round(rgb[1] * 255)),
        int(round(rgb[2] * 255)),
    )


def _blend(hex_c, target_rgb, alpha):
    c = _hex_to_rgb(hex_c)
    return _rgb_to_hex((1.0 - alpha) * c + alpha * np.array(target_rgb, dtype=float))


def _lighten(hex_c, frac):
    return _blend(hex_c, [1.0, 1.0, 1.0], frac)


def _darken(hex_c, frac):
    return _blend(hex_c, [0.0, 0.0, 0.0], frac)


def _resolve_colors():
    recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor:
        pal = list(get_palette("auto"))
        if len(pal) < 5:
            pal = (pal * 3)[:6]
        c0, c1, c2, c3, c4 = pal[0], pal[1], pal[2], pal[3], pal[4]
        cmap = plt.get_cmap(cmap_name) if cmap_name else None
        if cmap is not None:
            cm_a = _rgb_to_hex(cmap(0.22)[:3])
            cm_b = _rgb_to_hex(cmap(0.75)[:3])
            cm_bg = _rgb_to_hex(cmap(0.55)[:3])
        else:
            cm_a, cm_b, cm_bg = c1, c3, c2
        return {
            "recolor": True,
            # Panel a dishes
            "dish_ctrl": _lighten(c3, 0.35),
            "dish_ctrl_edge": _darken(c3, 0.25),
            "dish_stim": _lighten(c0, 0.28),
            "dish_stim_edge": _darken(c0, 0.25),
            "arrow_ctrl": _darken(c3, 0.28),
            "arrow_stim": _darken(c0, 0.22),
            # Panel b grouped stacked bars
            "b_direct_dark": _darken(c1, 0.22),
            "b_direct_light": _lighten(c1, 0.12),
            "b_lib_dark": c3,
            "b_lib_light": _lighten(c3, 0.42),
            "b_pts": _darken(c4, 0.15),
            "b_leg_mean": _lighten(c4, 0.55),
            "b_leg_valid": _darken(c1, 0.42),
            # Panel c density curves
            "c_direct": _darken(cm_a, 0.10),
            "c_lib": _lighten(cm_b, 0.08),
            "c_shared": _lighten(cm_bg, 0.55),
            # Panel d completeness bars
            "d_full_d": c3,
            "d_full_l": _lighten(c3, 0.40),
            "d_cond_d": c2,
            "d_cond_l": _lighten(c2, 0.38),
            "d_part_d": _darken(c0, 0.12),
            "d_part_l": _lighten(c0, 0.28),
            "d_leg_direct": _darken(c1, 0.35),
            "d_leg_lib": _lighten(c4, 0.45),
            # Panel e volcano scatter
            "v_bg": _lighten(cm_bg, 0.62),
            "v_mid": _lighten(c1, 0.42),
            "v_teal_d": _darken(c3, 0.10),
            "v_teal_l": _lighten(c3, 0.20),
            "v_amber_d": c2,
            "v_amber_l": _lighten(c2, 0.28),
            "v_rose_d": _darken(c0, 0.12),
            "v_rose_l": _lighten(c0, 0.24),
            "v_thresh": "#1F1F1F",
            "v_text": "#1D1D1D",
        }

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_lo = _rgb_to_hex(cmap(0.20)[:3])
        c_mi = _rgb_to_hex(cmap(0.55)[:3])
        c_hi = _rgb_to_hex(cmap(0.84)[:3])
        return {
            "recolor": True,
            "dish_ctrl": _lighten(c_mi, 0.38),
            "dish_ctrl_edge": _darken(c_mi, 0.25),
            "dish_stim": _lighten(c_hi, 0.30),
            "dish_stim_edge": _darken(c_hi, 0.25),
            "arrow_ctrl": _darken(c_mi, 0.25),
            "arrow_stim": _darken(c_hi, 0.25),
            "b_direct_dark": _darken(c_lo, 0.12),
            "b_direct_light": _lighten(c_lo, 0.18),
            "b_lib_dark": c_mi,
            "b_lib_light": _lighten(c_mi, 0.42),
            "b_pts": "#6E6E6E",
            "b_leg_mean": _lighten(c_mi, 0.62),
            "b_leg_valid": _darken(c_lo, 0.35),
            "c_direct": c_lo,
            "c_lib": c_mi,
            "c_shared": _lighten(c_hi, 0.58),
            "d_full_d": c_lo,
            "d_full_l": _lighten(c_lo, 0.38),
            "d_cond_d": c_hi,
            "d_cond_l": _lighten(c_hi, 0.35),
            "d_part_d": _darken(c_mi, 0.12),
            "d_part_l": _lighten(c_mi, 0.32),
            "d_leg_direct": "#4D4D4D",
            "d_leg_lib": "#BDBDBD",
            "v_bg": _lighten(c_mi, 0.68),
            "v_mid": _lighten(c_lo, 0.48),
            "v_teal_d": c_lo,
            "v_teal_l": _lighten(c_lo, 0.24),
            "v_amber_d": c_hi,
            "v_amber_l": _lighten(c_hi, 0.26),
            "v_rose_d": _darken(c_mi, 0.10),
            "v_rose_l": _lighten(c_mi, 0.28),
            "v_thresh": "#1F1F1F",
            "v_text": "#1D1D1D",
        }

    # Original Morandi rose / crimson / sage-teal palette
    return {
        "recolor": False,
        "dish_ctrl": "#B8E1D9",
        "dish_ctrl_edge": "#6E8582",
        "dish_stim": "#EE9D93",
        "dish_stim_edge": "#8A6D6A",
        "arrow_ctrl": "#4C7073",
        "arrow_stim": "#AE5063",
        "b_direct_dark": "#4A6C6F",
        "b_direct_light": "#6C969B",
        "b_lib_dark": "#90B4B2",
        "b_lib_light": "#B3E1D7",
        "b_pts": "#858585",
        "b_leg_mean": "#D2D5D4",
        "b_leg_valid": "#4D4D4D",
        "c_direct": "#4C7073",
        "c_lib": "#9FD2C8",
        "c_shared": "#D3D6D6",
        "d_full_d": "#6A9599",
        "d_full_l": "#AED9D0",
        "d_cond_d": "#E5B559",
        "d_cond_l": "#F1CE82",
        "d_part_d": "#AE4C62",
        "d_part_l": "#D87186",
        "d_leg_direct": "#4E4E4E",
        "d_leg_lib": "#BDBFBF",
        "v_bg": "#D9DDDC",
        "v_mid": "#9EA9A8",
        "v_teal_d": "#578487",
        "v_teal_l": "#80AFA9",
        "v_amber_d": "#E2AB3C",
        "v_amber_l": "#F3CE79",
        "v_rose_d": "#AC435E",
        "v_rose_l": "#D86A85",
        "v_thresh": "#222222",
        "v_text": "#222222",
    }


def _draw_panel_a(ax, colors):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Dashed outer border matching original workflow box
    box = Rectangle(
        (0.04, 0.02),
        0.92,
        0.96,
        fill=False,
        edgecolor="#8B8D8D",
        linewidth=1.25,
        linestyle=(0, (6, 5)),
    )
    ax.add_patch(box)

    # Desensitized workflow metadata lines
    blocks = [
        (0.905, "样本类型：\n基准系统 A"),
        (0.775, "工况处理：\n响应激励 B"),
        (0.655, "重复批次：\n5"),
        (0.545, "扫描梯度：\n80–120 档/日"),
        (0.435, "输入负载：\n20, 10, 5, 1 单位"),
        (0.325, "解算引擎：\n算法模块 V4"),
    ]
    for y, txt in blocks:
        ax.text(
            0.50,
            y,
            txt,
            ha="center",
            va="center",
            fontsize=8.7,
            color="#202020",
            linespacing=1.28,
        )

    # Two stacks of 5 cylindrical dishes (control vs stimulus)
    ax.text(0.245, 0.218, "对照", ha="center", va="bottom", fontsize=8.4, color="#222222")
    ax.text(0.755, 0.218, "激励", ha="center", va="bottom", fontsize=8.4, color="#222222")

    # Curved arrows from labels down to top dishes
    arr_l = FancyArrowPatch(
        (0.185, 0.210),
        (0.165, 0.165),
        connectionstyle="arc3,rad=0.28",
        arrowstyle="-|>,head_length=3.5,head_width=2.2",
        color=colors["arrow_ctrl"],
        linewidth=1.0,
    )
    arr_r = FancyArrowPatch(
        (0.815, 0.210),
        (0.835, 0.165),
        connectionstyle="arc3,rad=-0.28",
        arrowstyle="-|>,head_length=3.5,head_width=2.2",
        color=colors["arrow_stim"],
        linewidth=1.0,
    )
    ax.add_patch(arr_l)
    ax.add_patch(arr_r)

    # Diagonal separator
    ax.plot([0.455, 0.545], [0.055, 0.210], color="#333333", linewidth=0.95)

    for cx, fc, ec in (
        (0.275, colors["dish_ctrl"], colors["dish_ctrl_edge"]),
        (0.725, colors["dish_stim"], colors["dish_stim_edge"]),
    ):
        base_ys = np.linspace(0.068, 0.156, 5)
        w, h = 0.30, 0.048
        for idx, by in enumerate(base_ys):
            # Side wall of shallow dish
            wall = Rectangle(
                (cx - w / 2.0, by - 0.011),
                w,
                0.011,
                facecolor=_darken(fc, 0.06),
                edgecolor=ec,
                linewidth=0.65,
                zorder=2 + idx * 2,
            )
            ax.add_patch(wall)
            # Bottom arc
            bot = Ellipse(
                (cx, by - 0.011),
                w,
                h * 0.85,
                facecolor=_darken(fc, 0.05),
                edgecolor=ec,
                linewidth=0.65,
                zorder=1 + idx * 2,
            )
            ax.add_patch(bot)
            # Top rim
            top = Ellipse(
                (cx, by),
                w,
                h,
                facecolor=fc,
                edgecolor=ec,
                linewidth=0.72,
                zorder=3 + idx * 2,
            )
            ax.add_patch(top)
            # Subtle inner ring on top dish
            if idx == 4:
                inner = Ellipse(
                    (cx, by),
                    w * 0.84,
                    h * 0.72,
                    fill=False,
                    edgecolor=_lighten(fc, 0.45),
                    linewidth=0.75,
                    zorder=3 + idx * 2 + 0.5,
                )
                ax.add_patch(inner)


def _draw_panel_b(ax, colors, rng):
    loads = ["1", "5", "10", "20"]
    x = np.arange(len(loads), dtype=float)
    w = 0.34
    gap = 0.032

    # Lower segments (4/5 valid values) and total mean counts (exact original values)
    d_low = np.array([10111, 16388, 17878, 17420], dtype=float)
    d_tot = np.array([11620, 19020, 20480, 19980], dtype=float)
    l_low = np.array([11932, 19583, 20869, 20347], dtype=float)
    l_tot = np.array([14480, 23680, 25050, 24560], dtype=float)

    d_top = d_tot - d_low
    l_top = l_tot - l_low

    # Direct mode bars (left)
    ax.bar(
        x - w / 2 - gap / 2,
        d_low,
        width=w,
        color=colors["b_direct_dark"],
        edgecolor="none",
        zorder=2,
    )
    ax.bar(
        x - w / 2 - gap / 2,
        d_top,
        bottom=d_low,
        width=w,
        color=colors["b_direct_light"],
        edgecolor="none",
        zorder=2,
    )

    # Library mode bars (right)
    ax.bar(
        x + w / 2 + gap / 2,
        l_low,
        width=w,
        color=colors["b_lib_dark"],
        edgecolor="none",
        zorder=2,
    )
    ax.bar(
        x + w / 2 + gap / 2,
        l_top,
        bottom=l_low,
        width=w,
        color=colors["b_lib_light"],
        edgecolor="none",
        zorder=2,
    )

    # Vertical numeric labels inside lower segments
    for i in range(len(loads)):
        ax.text(
            x[i] - w / 2 - gap / 2,
            d_low[i] * 0.62 if i == 0 else d_low[i] * 0.80,
            f"{int(d_low[i]):,}",
            ha="center",
            va="center",
            rotation=90,
            fontsize=8.2,
            color="#FFFFFF",
            zorder=4,
        )
        ax.text(
            x[i] + w / 2 + gap / 2,
            l_low[i] * 0.72 if i == 0 else l_low[i] * 0.80,
            f"{int(l_low[i]):,}",
            ha="center",
            va="center",
            rotation=90,
            fontsize=8.2,
            color="#1E2424",
            zorder=4,
        )

    # 5 replicate jitter dots around bar tops
    d_spread = [420, 380, 260, 220]
    l_spread = [950, 720, 560, 480]
    for i in range(len(loads)):
        xd = (x[i] - w / 2 - gap / 2) + rng.normal(0.0, 0.032, size=5)
        yd = d_tot[i] + rng.uniform(-d_spread[i], d_spread[i] * 1.1, size=5)
        ax.scatter(xd, yd, s=8, color=colors["b_pts"], edgecolor="none", alpha=0.88, zorder=5)

        xl = (x[i] + w / 2 + gap / 2) + rng.normal(0.0, 0.032, size=5)
        yl = l_tot[i] + rng.uniform(-l_spread[i], l_spread[i] * 1.1, size=5)
        ax.scatter(xl, yl, s=8, color=colors["b_pts"], edgecolor="none", alpha=0.88, zorder=5)

    ax.set_xticks(x)
    ax.set_xticklabels(loads, fontsize=9.0, color="#222222")
    ax.set_yticks([0, 10000, 20000])
    ax.set_yticklabels(["0", "10,000", "20,000"], fontsize=9.0, color="#222222")
    ax.set_ylim(0, 27600)
    ax.set_xlim(-0.56, 3.56)
    ax.set_xlabel("输入负载 (单位)", fontsize=9.6, labelpad=6, color="#1D1D1D")
    ax.set_ylabel("有效特征数", fontsize=9.6, labelpad=6, color="#1D1D1D")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["left"].set_color("#2A2A2A")
    ax.spines["bottom"].set_color("#2A2A2A")
    ax.tick_params(axis="both", length=3.5, width=0.85, color="#2A2A2A")

    # Clean 2x2 legend below x-axis
    handles = [
        Rectangle((0, 0), 1, 1, facecolor=colors["b_direct_light"], edgecolor="none"),
        Rectangle((0, 0), 1, 1, facecolor=colors["b_lib_light"], edgecolor="none"),
        Rectangle((0, 0), 1, 1, facecolor=colors["b_leg_mean"], edgecolor="none"),
        Rectangle((0, 0), 1, 1, facecolor=colors["b_leg_valid"], edgecolor="none"),
    ]
    labels = ["直扫模式", "建库模式", "均值特征数", "至少 4/5 有效观测"]
    ax.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.48, -0.155),
        ncol=2,
        frameon=False,
        fontsize=8.3,
        handlelength=1.05,
        handleheight=1.05,
        columnspacing=1.6,
        labelspacing=0.65,
        handletextpad=0.55,
    )


def _skew_bell(x, mu, sigma_l, sigma_r, amp):
    y = np.zeros_like(x, dtype=float)
    left = x <= mu
    y[left] = np.exp(-0.5 * ((x[left] - mu) / sigma_l) ** 2)
    y[~left] = np.exp(-0.5 * ((x[~left] - mu) / sigma_r) ** 2)
    return amp * y


def _draw_panel_c(axes_c, colors):
    x = np.linspace(0.0, 22.0, 320)
    loads = ["20 单位", "10 单位", "5 单位", "1 单位"]

    # Parameters matching exact visual shape of original density ridges
    shared_params = [
        (11.3, 2.2, 3.6, 2650, 8.9, 1.1, 1.6, 650),
        (10.8, 2.2, 3.5, 2550, 8.6, 1.2, 1.6, 620),
        (10.1, 2.1, 3.3, 2320, 8.1, 1.2, 1.5, 520),
        (9.0, 2.0, 3.1, 1650, 7.2, 1.1, 1.3, 300),
    ]
    direct_params = [
        (8.6, 1.4, 2.2, 620),
        (8.4, 1.5, 2.3, 720),
        (8.0, 1.4, 2.1, 560),
        (7.1, 1.4, 1.8, 340),
    ]
    lib_params = [
        (9.3, 1.2, 2.4, 1780),
        (8.9, 1.2, 2.4, 1880),
        (8.4, 1.2, 2.3, 1680),
        (7.5, 1.1, 2.0, 1080),
    ]

    for r in range(4):
        sp = shared_params[r]
        y_shared = _skew_bell(x, sp[0], sp[1], sp[2], sp[3]) + _skew_bell(x, sp[4], sp[5], sp[6], sp[7])
        # Subtle right tail ripple
        y_shared = y_shared * (1.0 - 0.04 * np.exp(-0.5 * ((x - 14.5) / 1.8) ** 2))

        dp = direct_params[r]
        y_direct = _skew_bell(x, dp[0], dp[1], dp[2], dp[3])
        lp = lib_params[r]
        y_lib = _skew_bell(x, lp[0], lp[1], lp[2], lp[3])

        for col in range(2):
            ax = axes_c[r, col]
            ax.fill_between(x, 0, y_shared, color=colors["c_shared"], alpha=0.88, linewidth=0, zorder=1)
            if col == 0:
                ax.fill_between(x, 0, y_direct, color=colors["c_direct"], alpha=0.92, linewidth=0, zorder=2)
            else:
                ax.fill_between(x, 0, y_lib, color=colors["c_lib"], alpha=0.90, linewidth=0, zorder=2)

            ax.set_xlim(0.0, 22.0)
            ax.set_ylim(0.0, 3380.0)
            ax.set_yticks([0, 1000, 2000, 3000])
            if col == 0:
                ax.set_yticklabels(["0", "1,000", "2,000", "3,000"], fontsize=8.3, color="#222222")
                ax.tick_params(axis="y", length=3.0, width=0.75, color="#2A2A2A")
            else:
                ax.set_yticklabels([])
                ax.tick_params(axis="y", length=0)

            ax.set_xticks([0, 5, 10, 15, 20])
            if r == 3:
                ax.set_xticklabels(["0", "5", "10", "15", "20"], fontsize=8.3, color="#222222")
                ax.tick_params(axis="x", length=3.0, width=0.75, color="#2A2A2A")
            else:
                ax.set_xticklabels([])
                ax.tick_params(axis="x", length=0)

            for sname in ("top", "right", "left", "bottom"):
                ax.spines[sname].set_linewidth(0.75)
                ax.spines[sname].set_color("#2A2A2A")

            ax.text(
                0.94,
                0.80,
                loads[r],
                transform=ax.transAxes,
                ha="right",
                va="center",
                fontsize=8.2,
                color="#222222",
            )

            if r == 0:
                title = "直扫模式" if col == 0 else "建库模式"
                ax.set_title(title, fontsize=9.4, pad=7, color="#1D1D1D")


def _draw_panel_d(ax, colors):
    loads = ["1", "5", "10", "20"]
    x = np.arange(len(loads), dtype=float)
    w = 0.36
    gap = 0.045

    # [Fully observed, Missing in condition, Partially missing] summing to 100
    d_full = np.array([50.8, 53.0, 52.7, 51.4])
    d_cond = np.array([10.3, 9.0, 9.1, 8.9])
    d_part = 100.0 - d_full - d_cond

    l_full = np.array([43.7, 46.5, 47.4, 46.3])
    l_cond = np.array([15.2, 13.0, 12.6, 12.8])
    l_part = 100.0 - l_full - l_cond

    xl = x - w / 2 - gap / 2
    xr = x + w / 2 + gap / 2

    ax.bar(xl, d_full, width=w, color=colors["d_full_d"], edgecolor="none")
    ax.bar(xl, d_cond, bottom=d_full, width=w, color=colors["d_cond_d"], edgecolor="none")
    ax.bar(xl, d_part, bottom=d_full + d_cond, width=w, color=colors["d_part_d"], edgecolor="none")

    ax.bar(xr, l_full, width=w, color=colors["d_full_l"], edgecolor="none")
    ax.bar(xr, l_cond, bottom=l_full, width=w, color=colors["d_cond_l"], edgecolor="none")
    ax.bar(xr, l_part, bottom=l_full + l_cond, width=w, color=colors["d_part_l"], edgecolor="none")

    ax.set_xticks(x)
    ax.set_xticklabels(loads, fontsize=8.8, color="#222222")
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_yticklabels(["0", "20", "40", "60", "80", "100"], fontsize=8.8, color="#222222")
    ax.set_ylim(0, 100)
    ax.set_xlim(-0.56, 3.56)
    ax.set_xlabel("输入负载 (单位)", fontsize=9.4, labelpad=6, color="#1D1D1D")
    ax.set_ylabel("完整度占比 (%)", fontsize=9.4, labelpad=5, color="#1D1D1D")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["left"].set_color("#2A2A2A")
    ax.spines["bottom"].set_color("#2A2A2A")
    ax.tick_params(axis="both", length=3.5, width=0.85, color="#2A2A2A")


def _draw_panel_e(axes_e, colors, rng):
    loads = ["1 单位", "5 单位", "10 单位", "20 单位"]
    mode_names = ["直扫模式", "建库模式"]

    # Predefined coordinates for two highlighted benchmark markers per subplot
    # (x_1172, y_1172, text_dx, text_dy, ha), (x_1110, y_1110, text_dx, text_dy, ha)
    marker_specs = [
        [
            ((6.95, 5.55, -1.8, 2.15, "center"), (4.92, 4.10, 0.2, -1.65, "center")),
            ((5.02, 5.58, -0.3, 2.25, "center"), (4.05, 2.95, 1.0, -0.55, "left")),
            ((5.72, 4.45, -1.1, 2.15, "center"), (3.15, 1.80, 1.0, -0.95, "left")),
            ((6.10, 4.95, -1.4, 2.15, "center"), (4.65, 3.05, -0.4, -1.65, "center")),
        ],
        [
            ((5.85, 5.15, -1.5, 1.65, "center"), (4.20, 3.15, 0.9, -0.25, "left")),
            ((5.15, 9.05, -1.0, 0.95, "center"), (4.85, 5.05, 0.5, 0.85, "left")),
            ((5.30, 6.20, -0.5, 2.10, "center"), (4.10, 5.75, 0.7, -1.15, "left")),
            ((5.55, 6.02, -0.8, 1.85, "center"), (4.30, 5.20, 0.5, -0.85, "left")),
        ],
    ]

    for r in range(2):
        teal_c = colors["v_teal_d"] if r == 0 else colors["v_teal_l"]
        amber_c = colors["v_amber_d"] if r == 0 else colors["v_amber_l"]
        rose_c = colors["v_rose_d"] if r == 0 else colors["v_rose_l"]

        for c in range(4):
            ax = axes_e[r, c]
            n_bg = 1850 + c * 220 + r * 300

            # Background volcano plume (subtle right shoulder matching original)
            mag = rng.beta(1.5, 4.2, size=n_bg)
            y_bg = rng.exponential(scale=1.65 + 0.18 * c, size=n_bg)
            y_bg = np.clip(y_bg + mag * 3.8, 0.05, 10.2)
            # Couple x spread with y so it forms classic volcano wings
            x_spread = 0.65 + 0.30 * y_bg + rng.uniform(0.0, 0.95, size=n_bg)
            x_bg = rng.normal(loc=0.18 + 0.06 * y_bg, scale=x_spread)
            x_bg = np.clip(x_bg, -9.8, 9.6)
            # Mask extreme bottom outer corners
            keep = (np.abs(x_bg) < 5.5 + 0.45 * y_bg) & (y_bg < 9.9)
            ax.scatter(
                x_bg[keep],
                y_bg[keep],
                s=5.5,
                color=colors["v_bg"],
                edgecolor="none",
                alpha=0.58,
                rasterized=True,
                zorder=1,
            )

            # Secondary inner density plume (mid grey-sage)
            n_mid = 320 + c * 40
            y_mid = np.clip(rng.gamma(2.2, 1.35 + 0.12 * c, size=n_mid), 0.15, 9.2)
            x_mid = np.clip(rng.normal(0.55 + 0.18 * y_mid, 0.85 + 0.15 * y_mid), -4.5, 6.2)
            ax.scatter(
                x_mid,
                y_mid,
                s=7.5,
                color=colors["v_mid"],
                edgecolor="none",
                alpha=0.35,
                rasterized=True,
                zorder=2,
            )

            # Highlighted clusters
            # 1) Teal cluster (central-high)
            nt = 28 + c * 7
            yt = np.clip(rng.uniform(0.3, 8.8, size=nt) + (0.4 if c >= 2 else 0.0), 0.2, 9.4)
            xt = np.clip(rng.normal(1.2, 1.05, size=nt), -1.8, 4.3)
            ax.scatter(xt, yt, s=16, color=teal_c, edgecolor="none", alpha=0.92, zorder=3)

            # 2) Amber cluster (right-mid)
            na = 20 + c * 5
            ya = np.clip(rng.uniform(0.8, 6.8, size=na), 0.4, 7.6)
            xa = np.clip(rng.normal(3.6, 1.65, size=na) + 0.12 * ya, -1.0, 7.8)
            ax.scatter(xa, ya, s=16, color=amber_c, edgecolor="none", alpha=0.92, zorder=4)

            # 3) Rose/crimson cluster (scattered low to mid-high right)
            nr = 22 + c * 4
            yr_low = rng.uniform(0.1, 1.6, size=nr // 2)
            xr_low = rng.normal(0.2, 1.5, size=nr // 2)
            yr_hi = rng.uniform(1.8, 6.2, size=nr - nr // 2)
            xr_hi = rng.normal(3.4, 1.4, size=nr - nr // 2)
            ax.scatter(
                np.concatenate([xr_low, xr_hi]),
                np.concatenate([yr_low, yr_hi]),
                s=17,
                color=rose_c,
                edgecolor="none",
                alpha=0.93,
                zorder=5,
            )

            # Significance threshold dashed line at y = 2.0
            ax.axhline(
                2.0,
                color=colors["v_thresh"],
                linewidth=0.95,
                linestyle=(0, (6, 5)),
                zorder=6,
            )

            # Labeled key nodes with fine leader lines
            spec1, spec2 = marker_specs[r][c]
            for (mx, my, dx, dy, ha), lbl, mcol in (
                (spec1, "节点 A_1172", amber_c if (r == 0 and c == 0) else rose_c),
                (spec2, "节点 A_1110", rose_c if (r == 0 and c == 1) else amber_c),
            ):
                ax.scatter([mx], [my], s=24, color=mcol, edgecolor="#FFFFFF", linewidth=0.35, zorder=7)
                ax.annotate(
                    lbl,
                    xy=(mx, my),
                    xytext=(mx + dx, my + dy),
                    ha=ha,
                    va="center",
                    fontsize=6.6,
                    color=colors["v_text"],
                    arrowprops=dict(arrowstyle="-", color="#3A3A3A", linewidth=0.65, shrinkA=0.5, shrinkB=2.0),
                    zorder=8,
                )

            ax.set_xlim(-10.8, 10.8)
            ax.set_ylim(-0.35, 10.95)
            ax.set_yticks([0.0, 2.5, 5.0, 7.5, 10.0])
            ax.set_xticks([-10, -5, 0, 5, 10])

            if c == 0:
                ax.set_yticklabels(["0.0", "2.5", "5.0", "7.5", "10.0"], fontsize=8.4, color="#222222")
                ax.tick_params(axis="y", length=3.2, width=0.8, color="#2A2A2A")
                ax.set_ylabel(r"$-\log_{10}$" + "(q 值)", fontsize=9.2, labelpad=4, color="#1D1D1D")
                ax.text(
                    0.06,
                    0.91,
                    mode_names[r],
                    transform=ax.transAxes,
                    ha="left",
                    va="center",
                    fontsize=8.5,
                    color="#1D1D1D",
                    bbox=dict(facecolor="#FFFFFF", alpha=0.65, edgecolor="none", pad=0.8),
                )
            else:
                ax.set_yticklabels([])
                ax.tick_params(axis="y", length=0)

            if r == 1:
                ax.set_xticklabels(["-10", "-5", "0", "5", "10"], fontsize=7.8, color="#222222")
                ax.tick_params(axis="x", length=3.2, width=0.8, color="#2A2A2A")
            else:
                ax.set_xticklabels([])
                ax.tick_params(axis="x", length=0)

            if r == 0:
                ax.set_title(loads[c], fontsize=9.3, pad=6, color="#1D1D1D")

            for sname in ("top", "right", "left", "bottom"):
                ax.spines[sname].set_linewidth(0.75)
                ax.spines[sname].set_color("#2A2A2A")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    rng = np.random.default_rng(20250412)

    # Exact target aspect ratio 2167 / 1664 = 1.3023
    fig = plt.figure(figsize=(13.0, 9.98), facecolor="#FFFFFF")

    # ---- Manual exact axes geometry (cleaner than nested GridSpec for zero overlap) ----
    # Panel a: workflow box
    ax_a = fig.add_axes([0.042, 0.562, 0.165, 0.398])
    _draw_panel_a(ax_a, colors)

    # Panel b: grouped stacked bar chart
    ax_b = fig.add_axes([0.295, 0.562, 0.285, 0.398])
    _draw_panel_b(ax_b, colors, rng)

    # Panel c: 4x2 density ridge plots
    c_left, c_bottom, c_w_total, c_h_total = 0.692, 0.562, 0.276, 0.380
    c_wgap, c_hgap = 0.012, 0.008
    cw = (c_w_total - c_wgap) / 2.0
    ch = (c_h_total - 3.0 * c_hgap) / 4.0
    axes_c = np.empty((4, 2), dtype=object)
    for r in range(4):
        for col in range(2):
            bx = c_left + col * (cw + c_wgap)
            by = c_bottom + (3 - r) * (ch + c_hgap)
            axes_c[r, col] = fig.add_axes([bx, by, cw, ch])
    _draw_panel_c(axes_c, colors)

    # Shared labels & legend for panel c
    fig.text(c_left - 0.048, c_bottom + c_h_total / 2.0, "计数", rotation=90, ha="center", va="center", fontsize=9.6, color="#1D1D1D")
    fig.text(c_left + c_w_total / 2.0, c_bottom - 0.044, r"$\log_2$" + "(幅值)", ha="center", va="center", fontsize=9.6, color="#1D1D1D")
    c_handles = [
        Rectangle((0, 0), 1, 1, facecolor=colors["c_direct"], edgecolor="none"),
        Rectangle((0, 0), 1, 1, facecolor=colors["c_lib"], edgecolor="none"),
        Rectangle((0, 0), 1, 1, facecolor=colors["c_shared"], edgecolor="none"),
    ]
    fig.legend(
        c_handles,
        ["仅直扫模式", "仅建库模式", "共有"],
        loc="upper center",
        bbox_to_anchor=(c_left + c_w_total / 2.0, c_bottom - 0.072),
        ncol=3,
        frameon=False,
        fontsize=8.3,
        handlelength=1.05,
        handleheight=1.05,
        columnspacing=1.25,
        handletextpad=0.5,
    )

    # Panel d: completeness 100% stacked bars
    ax_d = fig.add_axes([0.046, 0.215, 0.168, 0.278])
    _draw_panel_d(ax_d, colors)

    # Panel d custom dual-swatch legend placed cleanly below ax_d
    ly_x = 0.046
    sw = 0.0125
    sh = 0.0155
    gap_sw = 0.0022
    leg_rows = [
        (0.130, colors["d_part_d"], colors["d_part_l"], "部分缺失"),
        (0.105, colors["d_cond_d"], colors["d_cond_l"], "单工况缺失"),
        (0.080, colors["d_full_d"], colors["d_full_l"], "完全观测"),
    ]
    for ry, cd, cl, txt in leg_rows:
        fig.patches.append(Rectangle((ly_x, ry), sw, sh, facecolor=cd, edgecolor="none", transform=fig.transFigure))
        fig.patches.append(Rectangle((ly_x + sw + gap_sw, ry), sw, sh, facecolor=cl, edgecolor="none", transform=fig.transFigure))
        fig.text(ly_x + 2 * sw + gap_sw + 0.008, ry + sh / 2.0, txt, ha="left", va="center", fontsize=8.4, color="#222222")

    for ry, col_s, txt in (
        (0.054, colors["d_leg_direct"], "直扫模式"),
        (0.030, colors["d_leg_lib"], "建库模式"),
    ):
        fig.patches.append(Rectangle((ly_x + sw + gap_sw, ry), sw, sh, facecolor=col_s, edgecolor="none", transform=fig.transFigure))
        fig.text(ly_x + 2 * sw + gap_sw + 0.008, ry + sh / 2.0, txt, ha="left", va="center", fontsize=8.4, color="#222222")

    # Panel e: 2x4 volcano scatter grid
    e_left, e_bottom, e_w_total, e_h_total = 0.285, 0.070, 0.684, 0.348
    e_wgap, e_hgap = 0.0085, 0.011
    ew = (e_w_total - 3.0 * e_wgap) / 4.0
    eh = (e_h_total - e_hgap) / 2.0
    axes_e = np.empty((2, 4), dtype=object)
    for r in range(2):
        for col in range(4):
            bx = e_left + col * (ew + e_wgap)
            by = e_bottom + (1 - r) * (eh + e_hgap)
            axes_e[r, col] = fig.add_axes([bx, by, ew, eh])
    _draw_panel_e(axes_e, colors, rng)

    fig.text(
        e_left + e_w_total / 2.0,
        0.032,
        r"$\log_2$" + "(激励 − 对照)",
        ha="center",
        va="center",
        fontsize=9.8,
        color="#1D1D1D",
    )

    # Panel letters (bold lowercase matching Nature Structural & Molecular Biology)
    panel_labels = [
        (0.008, 0.968, "a"),
        (0.228, 0.968, "b"),
        (0.625, 0.968, "c"),
        (0.008, 0.502, "d"),
        (0.236, 0.438, "e"),
    ]
    for px, py, pl in panel_labels:
        fig.text(px, py, pl, ha="left", va="top", fontsize=14.5, fontweight="bold", color="#111111")

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
