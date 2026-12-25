"""
Template d00306: Nat Clim Chang | 时序趋势与多曲线 | 极端降水趋势与多模型山脊图
1:1 standalone Matplotlib replication with localized Chinese annotations
and theme-recolor hooks (NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP).
"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.gridspec as gridspec
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend_with_white(color, alpha=0.38):
    rgb = np.array(mcolors.to_rgb(color))
    return tuple(rgb * (1.0 - alpha) + np.ones(3) * alpha)


def _resolve_colors():
    use_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    cmap = plt.get_cmap(cmap_name) if cmap_name else None

    if use_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        c_base = pal[0]
        c_warm = pal[1]
        c_red = pal[2] if len(pal) > 2 else pal[1]
        c_ridge = pal[3] if len(pal) > 3 else pal[0]
        c_box = _blend_with_white(c_ridge, 0.38)
        c_bg_line = _blend_with_white(pal[0], 0.72)
        c_cone = _blend_with_white(pal[1], 0.80)
        c_main_line = "#1F2429"
    else:
        c_base = "#5598F4"
        c_warm = "#C48A18"
        c_red = "#DC594B"
        c_ridge = "#F08B81"
        c_box = "#F2B5AE"
        c_bg_line = "#DCDCDC"
        c_cone = "#EBEBEB"
        c_main_line = "#000000"

    if cmap is not None and not use_pal:
        c_base = mcolors.to_hex(cmap(0.22))
        c_warm = mcolors.to_hex(cmap(0.75))
        c_red = mcolors.to_hex(cmap(0.88))
        c_ridge = mcolors.to_hex(cmap(0.55))
        c_box = _blend_with_white(c_ridge, 0.38)

    return {
        "base": c_base,
        "warm": c_warm,
        "red": c_red,
        "ridge": c_ridge,
        "box": c_box,
        "bg_line": c_bg_line,
        "cone": c_cone,
        "main_line": c_main_line,
        "cmap": cmap,
        "use_pal": use_pal,
    }


def _generate_synthetic_data():
    rng = np.random.default_rng(20260306)

    years = np.arange(1990, 2101)
    n_years = len(years)
    # Baseline: 1990-2029 (40 years), +3C window for ACCESS-CM2: 2053-2072 (20 years)
    base_mask = (years >= 1990) & (years <= 2029)
    warm_mask = (years >= 2053) & (years <= 2072)

    # Background ensemble runs (~95 thin grey trajectories for silky wash)
    n_runs = 95
    bg_runs = np.zeros((n_runs, n_years))
    trend = np.linspace(0.0, 28.0, n_years)
    for i in range(n_runs):
        scale = rng.uniform(22.0, 42.0)
        vals = rng.gamma(shape=1.15, scale=scale, size=n_years) + 0.45 * trend
        # Add realistic rare extremes
        spike_mask = rng.random(n_years) < 0.032
        vals[spike_mask] += rng.uniform(55.0, 140.0, size=spike_mask.sum())
        bg_runs[i] = np.clip(vals, 0.0, 295.0)

    # Example model ACCESS-CM2 shaped to match iconic silhouette of reference panel a
    ex = np.zeros(n_years)
    # Base noise shaped with gamma-like spiky fluctuations
    ex = rng.gamma(shape=1.35, scale=22.0, size=n_years) + np.linspace(0.0, 18.0, n_years)
    ex = np.clip(ex, 0.0, 118.0)

    # Sculpt key features to faithfully match the reference visual rhythm
    yr_idx = {int(y): i for i, y in enumerate(years)}
    # Baseline period (1990-2029): values mostly 0..85 with average ~25.5
    base_vals = np.array([
        20, 28, 12, 3, 21, 41, 22, 16, 40, 25,
        2, 1, 27, 45, 29, 10, 12, 52, 16, 36,
        75, 21, 14, 78, 39, 10, 27, 84, 58, 8,
        5, 31, 4, 2, 19, 44, 34, 27, 1, 2,
    ], dtype=float)
    # Ensure baseline average ~25.5 mm
    base_vals = base_vals * (25.5 / base_vals.mean())
    ex[base_mask] = base_vals

    # Middle transition 2030-2052
    mid_vals = np.array([
        55, 1, 31, 14, 25, 15, 38, 112, 52, 30,
        85, 10, 74, 23, 35, 62, 17, 12, 48, 32,
        15, 42, 74,
    ], dtype=float)
    ex[(years >= 2030) & (years <= 2052)] = mid_vals

    # +3C window 2053-2072 (exact iconic peaks: 2058 ~131, 2061 ~101, 2067 ~152)
    warm_vals = np.array([
        77, 18, 56, 63, 72, 131, 51, 64, 101, 64,
        29, 36, 86, 22, 152, 19, 51, 57, 85, 4,
    ], dtype=float)
    ex[warm_mask] = warm_vals

    # Late period 2073-2100 with signature spike around 2080 reaching ~222
    late_vals = np.array([
        6, 68, 89, 82, 30, 14, 15, 222, 142, 42,
        46, 52, 40, 32, 85, 28, 118, 19, 34, 72,
        18, 41, 29, 64, 38, 14, 88, 118,
    ], dtype=float)
    ex[years >= 2073] = late_vals

    # Damage linear relationship in panel b: slope = -0.0256 (% per mm)
    slope = -0.0256

    # 26 CMIP6 models with respective +3C windows (top to bottom)
    models = [
        ("ACCESS-CM2", "(2053–2072)", -0.45, 0.24, 0.88, 0.08, 0.16),
        ("ACCESS-ESM1-5", "(2060–2079)", -0.42, 0.30, 1.38, 0.10, 0.24),
        ("BCC-CSM2-MR", "(2065–2084)", -0.38, 0.22, 0.72, 0.07, 0.14),
        ("CanESM5", "(2034–2053)", -0.35, 0.21, 0.76, 0.08, 0.18),
        ("CESM2-LE", "(动态)", -0.30, 0.22, 2.15, 0.14, 0.32),
        ("CESM2-WACCM", "(2054–2073)", -0.29, 0.25, 0.78, 0.11, 0.18),
        ("CMCC-CM2-SR5", "(2054–2073)", -0.18, 0.28, 0.76, 0.16, 0.28),
        ("CNRM-CM6-1", "(2057–2076)", -0.33, 0.21, 0.65, 0.05, 0.12),
        ("CNRM-ESM2-1", "(2063–2082)", -0.31, 0.21, 0.72, 0.08, 0.16),
        ("EC-Earth3-AerChem", "(2057–2076)", -0.34, 0.26, 0.78, 0.09, 0.15),
        ("EC-Earth3-Veg-LR", "(2057–2076)", -0.52, 0.32, 1.05, 0.06, 0.15),
        ("EC-Earth3-Veg", "(2048–2067)", -0.42, 0.30, 0.92, 0.08, 0.16),
        ("EC-Earth3", "(2054–2073)", -0.38, 0.26, 0.85, 0.07, 0.15),
        ("FGOALS-g3", "(2075–2094)", -0.42, 0.26, 1.18, 0.06, 0.14),
        ("GFDL-ESM4", "(2074–2093)", -0.23, 0.16, 0.42, 0.12, 0.20),
        ("INM-CM4-8", "(2074–2093)", -0.26, 0.18, 0.56, 0.10, 0.18),
        ("INM-CM5-0", "(2075–2094)", -0.25, 0.18, 0.48, 0.10, 0.16),
        ("IPSL-CM6A-LR", "(2046–2065)", -0.32, 0.25, 0.88, 0.08, 0.16),
        ("KACE-1-0-G", "(2037–2056)", -0.38, 0.28, 0.85, 0.08, 0.16),
        ("MIROC-ES2L", "(2075–2094)", -0.27, 0.20, 0.52, 0.08, 0.16),
        ("MPI-ESM1-2-HR", "(2072–2091)", -0.38, 0.28, 1.32, 0.12, 0.28),
        ("MPI-ESM1-2-LR", "(动态)", -0.28, 0.21, 2.38, 0.12, 0.26),
        ("MRI-ESM2-0", "(2064–2083)", -0.35, 0.28, 1.25, 0.06, 0.14),
        ("NorESM2-MM", "(2081–2100)", -0.24, 0.17, 0.92, 0.07, 0.14),
        ("TaiESM1", "(2052–2071)", -0.26, 0.28, 0.72, 0.14, 0.24),
        ("UKESM1-0-LL", "(2041–2060)", -0.25, 0.24, 1.05, 0.08, 0.18),
    ]

    model_samples = []
    for name, win, med, iqr, tail_len, pos_prob, pos_max in models:
        # Skewed normal-gamma mixture to emulate realistic extreme-precipitation damage distributions
        n = 260 if "动态" in win else 70
        core = rng.normal(loc=med, scale=iqr * 0.72, size=int(n * 0.78))
        # Left tail outliers
        left_n = max(4, int(n * 0.16))
        left_tail = med - rng.exponential(scale=tail_len * 0.42, size=left_n)
        left_tail = np.clip(left_tail, med - tail_len, med)
        # Slight right shoulder/secondary bump near 0 or slightly positive
        right_n = n - len(core) - len(left_tail)
        right_bump = rng.normal(loc=0.02 if pos_prob > 0.1 else -0.06, scale=0.065, size=max(1, right_n))
        right_bump = np.clip(right_bump, -0.3, pos_max)
        s = np.concatenate([core, left_tail, right_bump])
        # Anchor exact long tails for the two large-ensemble rows
        if name == "CESM2-LE":
            s = np.append(s, -2.42)
        elif name == "MPI-ESM1-2-LR":
            s = np.append(s, -2.62)
        elif name == "ACCESS-ESM1-5":
            s = np.append(s, -1.88)
        elif name == "MPI-ESM1-2-HR":
            s = np.append(s, -1.80)
        elif name == "MRI-ESM2-0":
            s = np.append(s, -1.68)
        elif name == "FGOALS-g3":
            s = np.append(s, -1.58)
        elif name == "NorESM2-MM":
            s = np.append(s, -1.20)
        model_samples.append((name, win, s))

    return years, base_mask, warm_mask, bg_runs, ex, slope, model_samples


def build_figure(out_png: Path):
    col = _resolve_colors()
    years, base_mask, warm_mask, bg_runs, ex, slope, model_samples = _generate_synthetic_data()

    fig = plt.figure(figsize=(13.55, 9.0), facecolor="#FFFFFF")
    # Match original 2-column proportion: left (a, b) ~47%, right (c) ~33% with label margin
    gs = gridspec.GridSpec(
        2,
        2,
        figure=fig,
        width_ratios=[1.16, 0.96],
        height_ratios=[1.0, 1.0],
        left=0.072,
        right=0.978,
        top=0.955,
        bottom=0.085,
        wspace=0.38,
        hspace=0.25,
    )

    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[1, 0])
    ax_c = fig.add_subplot(gs[:, 1])

    # ------------------------------------------------------------------
    # Panel a: Time series
    # ------------------------------------------------------------------
    for i in range(bg_runs.shape[0]):
        ax_a.plot(
            years,
            bg_runs[i],
            color=col["bg_line"],
            linewidth=0.52,
            alpha=0.26,
            zorder=1,
        )

    # Vertical dashed period boundaries
    for xv in (1990, 2030):
        ax_a.axvline(xv, color=col["base"], linestyle=(0, (5, 3)), linewidth=1.25, zorder=2)
    for xv in (2053, 2072):
        ax_a.axvline(xv, color=col["warm"], linestyle=(0, (5, 3)), linewidth=1.25, zorder=2)

    # Example model trajectory
    ax_a.plot(years, ex, color=col["main_line"], linewidth=1.75, zorder=3)

    # Highlighted scatter dots for baseline and +3C window
    ax_a.scatter(
        years[base_mask],
        ex[base_mask],
        s=36,
        color=col["base"],
        edgecolors="none",
        zorder=4,
    )
    ax_a.scatter(
        years[warm_mask],
        ex[warm_mask],
        s=36,
        color=col["warm"],
        edgecolors="none",
        zorder=4,
    )

    # In-panel annotations
    ax_a.text(
        2010,
        270,
        "基准时期\n(+0.84 °C)",
        color=col["base"],
        fontsize=9.5,
        ha="center",
        va="center",
        linespacing=1.28,
    )
    ax_a.text(
        2062.5,
        270,
        "+3 °C 目标\n升温工况",
        color=col["warm"],
        fontsize=9.5,
        ha="center",
        va="center",
        linespacing=1.28,
    )
    ax_a.text(
        2082.5,
        205,
        "示例模型\n(ACCESS-CM2)",
        color=col["main_line"],
        fontsize=8.8,
        ha="left",
        va="center",
        linespacing=1.25,
    )
    ax_a.text(
        2086,
        -5,
        "其余多模型\n模拟序列",
        color="#9E9E9E",
        fontsize=8.3,
        ha="center",
        va="top",
        linespacing=1.18,
    )

    ax_a.set_xlim(1984, 2103)
    ax_a.set_ylim(-38, 315)
    ax_a.set_xticks([2010, 2040, 2070, 2100])
    ax_a.set_yticks([0, 100, 200, 300])
    ax_a.set_xlabel("年份", fontsize=11, labelpad=6)
    ax_a.set_ylabel("SSP3-7.0 情景下区域极端降水 (mm)", fontsize=10.5, labelpad=7)
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_linewidth(0.85)
    ax_a.spines["bottom"].set_linewidth(0.85)
    ax_a.tick_params(axis="both", labelsize=9.6, width=0.85, length=4)

    # ------------------------------------------------------------------
    # Panel b: Linear response + uncertainty cone + example year callout
    # ------------------------------------------------------------------
    x_line = np.linspace(0, 155, 200)
    y_line = slope * x_line
    # Fan cone around line starting at (0, 0)
    cone_half = 0.0114 * x_line
    ax_b.fill_between(
        x_line,
        y_line - cone_half,
        y_line + cone_half,
        color=col["cone"],
        edgecolor="none",
        zorder=1,
    )
    ax_b.plot(x_line, y_line, color="#3B3B3A", linewidth=1.85, zorder=2)

    x_base = ex[base_mask]
    y_base = slope * x_base
    x_warm = ex[warm_mask]
    y_warm = slope * x_warm

    ax_b.scatter(x_base, y_base, s=34, color=col["base"], edgecolors="none", zorder=3)
    ax_b.scatter(x_warm, y_warm, s=34, color=col["warm"], edgecolors="none", zorder=3)

    x_bmean = float(np.mean(x_base))
    y_bmean = slope * x_bmean
    ax_b.scatter(
        [x_bmean],
        [y_bmean],
        s=155,
        marker="D",
        color=col["base"],
        edgecolors="none",
        zorder=5,
    )

    # Callout for example year 2061 (x = 101 mm)
    x_ex = 101.0
    y_ex = slope * x_ex
    diff_pct = y_ex - y_bmean  # ~ -1.93%

    ax_b.plot(
        [x_bmean, x_ex + 2.5],
        [y_bmean, y_bmean],
        color="#BDBDBD",
        linestyle=(0, (4, 3)),
        linewidth=1.15,
        zorder=2,
    )
    # Red vertical interval bar with small caps
    cap_w = 2.0
    ax_b.plot([x_ex, x_ex], [y_bmean, y_ex], color=col["red"], linewidth=1.55, zorder=4)
    ax_b.plot([x_ex - cap_w, x_ex + cap_w], [y_bmean, y_bmean], color=col["red"], linewidth=1.55, zorder=4)
    ax_b.plot([x_ex - cap_w, x_ex + cap_w], [y_ex, y_ex], color=col["red"], linewidth=1.55, zorder=4)

    ax_b.text(
        x_ex + 4.5,
        0.5 * (y_bmean + y_ex),
        f"示例年份 (2061)\n预估损失：{diff_pct:.1f}%",
        color=col["red"],
        fontsize=9.3,
        ha="left",
        va="center",
        linespacing=1.3,
    )

    legend_handles = [
        Line2D([0], [0], marker="D", color="none", markerfacecolor=col["base"], markeredgecolor="none", markersize=9.8, label="基准期均值"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=col["base"], markeredgecolor="none", markersize=6.4, label="基准时期"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=col["warm"], markeredgecolor="none", markersize=6.4, label="+3 °C 升温工况"),
    ]
    ax_b.legend(
        handles=legend_handles,
        loc="lower left",
        bbox_to_anchor=(0.04, 0.16),
        frameon=False,
        fontsize=9.5,
        handletextpad=0.6,
        labelspacing=0.65,
    )

    ax_b.set_xlim(-8, 160)
    ax_b.set_ylim(-6.05, 0.25)
    ax_b.set_xticks([0, 50, 100, 150])
    ax_b.set_yticks([-6, -4, -2, 0])
    ax_b.set_xlabel("SSP3-7.0 情景下区域极端降水 (mm)", fontsize=10.5, labelpad=7)
    ax_b.set_ylabel("经济产出变化率 (%)", fontsize=10.5, labelpad=7)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.85)
    ax_b.spines["bottom"].set_linewidth(0.85)
    ax_b.tick_params(axis="both", labelsize=9.6, width=0.85, length=4)

    # ------------------------------------------------------------------
    # Panel c: 26-model raincloud / half-violin + boxplot ridge chart
    # ------------------------------------------------------------------
    n_models = len(model_samples)
    y_positions = np.arange(n_models)[::-1]  # top model at y = 25, bottom at y = 0

    ax_c.axvline(0.0, color="#B2B2B2", linestyle=(0, (4, 3)), linewidth=1.15, zorder=0)

    cmap = col["cmap"]
    for idx, ((name, win, s), y0) in enumerate(zip(model_samples, y_positions)):
        if cmap is not None and not col["use_pal"]:
            t = 0.15 + 0.72 * (idx / max(1, n_models - 1))
            ridge_c = mcolors.to_hex(cmap(t))
            box_c = _blend_with_white(ridge_c, 0.36)
        elif col["use_pal"]:
            pal = list(get_palette("auto"))
            ridge_c = pal[idx % len(pal)]
            box_c = _blend_with_white(ridge_c, 0.40)
        else:
            ridge_c = col["ridge"]
            box_c = col["box"]

        # Half-KDE density ridge above baseline
        s_min, s_max = float(np.min(s)), float(np.max(s))
        xs = np.linspace(max(-2.75, s_min - 0.12), min(0.42, s_max + 0.12), 200)
        kde = gaussian_kde(s, bw_method=0.26)
        dens = kde(xs)
        dens_max = float(np.max(dens))
        if dens_max > 0:
            dens_norm = dens / dens_max * 0.48
        else:
            dens_norm = np.zeros_like(xs)

        base_y = y0 + 0.08
        ax_c.fill_between(
            xs,
            base_y,
            base_y + dens_norm,
            color=ridge_c,
            alpha=0.88,
            edgecolor="#3B3B3A",
            linewidth=0.52,
            zorder=2,
        )

        # Horizontal boxplot beneath the density baseline (no end caps)
        q25, q50, q75 = np.percentile(s, [25, 50, 75])
        iqr = q75 - q25
        w_lo = max(s_min, q25 - 1.5 * iqr)
        w_hi = min(s_max, q75 + 1.5 * iqr)
        # Keep full dramatic tail for large-ensemble models as in reference
        if name in ("CESM2-LE", "MPI-ESM1-2-LR", "ACCESS-ESM1-5", "MPI-ESM1-2-HR", "MRI-ESM2-0", "FGOALS-g3", "NorESM2-MM"):
            w_lo = s_min

        box_yc = y0 - 0.14
        box_h = 0.24
        ax_c.plot([w_lo, q25], [box_yc, box_yc], color="#222222", linewidth=0.65, zorder=2)
        ax_c.plot([q75, w_hi], [box_yc, box_yc], color="#222222", linewidth=0.65, zorder=2)
        rect = Rectangle(
            (q25, box_yc - box_h / 2),
            max(q75 - q25, 0.01),
            box_h,
            facecolor=box_c,
            edgecolor="#222222",
            linewidth=0.65,
            zorder=3,
        )
        ax_c.add_patch(rect)
        ax_c.plot(
            [q50, q50],
            [box_yc - box_h / 2, box_yc + box_h / 2],
            color="#111111",
            linewidth=1.15,
            zorder=4,
        )

    ax_c.set_xlim(-2.82, 0.48)
    ax_c.set_ylim(-0.78, n_models - 0.15)
    ax_c.set_xticks([-2.0, -1.0, 0.0])
    ax_c.set_xticklabels(["-2.0", "-1.0", "0"])
    ax_c.set_yticks(y_positions)
    ax_c.set_yticklabels([f"{name}\n{win}" for name, win, _ in model_samples], fontsize=8.1, linespacing=1.06)
    ax_c.set_xlabel("+3 °C 窗口内极端降水所致综合损失预估 (%)", fontsize=10.5, labelpad=7)
    ax_c.set_ylabel("多模型集合（及对应 +3 °C 窗口）", fontsize=10.5, labelpad=8)
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.85)
    ax_c.spines["bottom"].set_linewidth(0.85)
    ax_c.tick_params(axis="x", labelsize=9.6, width=0.85, length=4)
    ax_c.tick_params(axis="y", width=0.8, length=3.5, pad=4)

    # ------------------------------------------------------------------
    # Panel letters a, b, c (exact bold lowercase Nature style)
    # ------------------------------------------------------------------
    fig.text(0.014, 0.968, "a", fontsize=15, fontweight="bold", ha="left", va="top")
    fig.text(0.014, 0.468, "b", fontsize=15, fontweight="bold", ha="left", va="top")
    fig.text(0.506, 0.968, "c", fontsize=15, fontweight="bold", ha="left", va="top")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_path)
