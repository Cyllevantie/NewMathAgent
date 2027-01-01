# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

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
    """Return 4 semantic colors honoring env recolor overrides."""
    default = {
        "main": "#0A455E",       # 统一基座 (deep teal)
        "main_fill": "#B5CBD6",  # 统一基座雷达浅底
        "gen": "#FEA808",        # 通用视觉语言 (amber orange)
        "gen_edge": "#B97D06",
        "gen_radar": "#D9A426",
        "sdl": "#DF4E86",        # 专用深度网络 (rose magenta legend dot)
        "sdl_radar": "#9F4B7A",  # 专用深度网络雷达填充(叠合浅蓝呈梅紫)
        "sdl_edge": "#7D3760",
        "sfm": "#7851A3",        # 专用基座 (violet purple legend dot)
        "sfm_radar": "#6C559A",  # 专用基座雷达填充
        "sfm_edge": "#4B3573",
    }
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_raw = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_name or custom_raw:
        cols = list(get_palette("auto"))
        while len(cols) < 4:
            cols = cols + cols
        return {
            "main": cols[0],
            "main_fill": cols[0],
            "gen": cols[1],
            "gen_edge": cols[1],
            "gen_radar": cols[1],
            "sdl": cols[2],
            "sdl_radar": cols[2],
            "sdl_edge": cols[2],
            "sfm": cols[3],
            "sfm_radar": cols[3],
            "sfm_edge": cols[3],
        }
    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        c0 = matplotlib.colors.to_hex(cm(0.12))
        c1 = matplotlib.colors.to_hex(cm(0.42))
        c2 = matplotlib.colors.to_hex(cm(0.68))
        c3 = matplotlib.colors.to_hex(cm(0.90))
        return {
            "main": c0,
            "main_fill": c0,
            "gen": c1,
            "gen_edge": c1,
            "gen_radar": c1,
            "sdl": c2,
            "sdl_radar": c2,
            "sdl_edge": c2,
            "sfm": c3,
            "sfm_radar": c3,
            "sfm_edge": c3,
        }
    return default


def _draw_radar(ax, labels, main_vals, family_curves, c_main, c_main_fill, c_fam, c_fam_edge,
                fam_alpha=0.14, main_fill_alpha=0.35, label_pad=1.10, top_label_pad=1.18):
    """Draw a 12-spoke polygonal radar chart matching Nat Med styling."""
    n = len(labels)
    angles = np.linspace(0, 2 * np.pi, n, endpoint=False)
    # 90 deg at top, clockwise
    ax.set_theta_offset(np.pi / 2.0)
    ax.set_theta_direction(-1)
    ax.set_ylim(0, 1.0)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.spines["polar"].set_visible(False)
    ax.grid(False)
    ax.set_facecolor("none")

    ang_closed = np.append(angles, angles[0])

    # Concentric dodecagon grid rings & radial spokes
    ring_levels = [0.2, 0.4, 0.6, 0.8, 1.0]
    for r in ring_levels:
        lw = 0.65 if r < 1.0 else 0.75
        col = "#D6D6D4" if r < 1.0 else "#C8C8C6"
        ax.plot(ang_closed, np.full_like(ang_closed, r), color=col, linewidth=lw, zorder=1)
    for ang in angles:
        ax.plot([ang, ang], [0.0, 1.0], color="#DEDEDC", linewidth=0.55, zorder=1)

    # Main baseline polygon (light fill underneath, crisp dark border on top)
    main_closed = np.append(main_vals, main_vals[0])
    ax.fill(ang_closed, main_closed, color=c_main_fill, alpha=main_fill_alpha, zorder=2)

    # Family overlaid polygons
    for curve in family_curves:
        cv = np.append(curve, curve[0])
        ax.fill(ang_closed, cv, color=c_fam, alpha=fam_alpha, linewidth=0.0, zorder=3)
        ax.plot(ang_closed, cv, color=c_fam_edge, alpha=0.45, linewidth=0.58, zorder=4)

    # Main model line & vertex dots on top
    ax.plot(ang_closed, main_closed, color=c_main, linewidth=1.1, zorder=5)
    ax.scatter(angles, main_vals, s=6.5, color=c_main, edgecolors="none", zorder=6)

    # Perimeter labels with adaptive horizontal/vertical alignment
    for i, (ang, lab) in enumerate(zip(angles, labels)):
        rad_deg = np.degrees(ang) % 360.0
        # angle measured clockwise from top (0 = top, 90 = right, 180 = bottom, 270 = left)
        if abs(rad_deg) < 1 or abs(rad_deg - 360) < 1:
            ha, va, r_pos, fs = "center", "bottom", top_label_pad, 8.6
        elif abs(rad_deg - 180) < 1:
            ha, va, r_pos, fs = "center", "top", label_pad + 0.02, 7.1
        elif 0 < rad_deg < 180:
            ha = "left"
            if rad_deg < 60:
                va = "bottom"
            elif rad_deg > 120:
                va = "top"
            else:
                va = "center"
            r_pos, fs = label_pad, 7.1
        else:
            ha = "right"
            if rad_deg > 300:
                va = "bottom"
            elif rad_deg < 240:
                va = "top"
            else:
                va = "center"
            r_pos, fs = label_pad, 7.1
        ax.text(ang, r_pos, lab, ha=ha, va=va, fontsize=fs, color="#222222",
                clip_on=False)


def _style_bar_ax(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#333333")
    ax.spines["bottom"].set_color("#333333")
    ax.spines["left"].set_linewidth(0.8)
    ax.spines["bottom"].set_linewidth(0.8)
    ax.tick_params(axis="both", colors="#222222", labelsize=7.5, length=2.8, width=0.75, pad=2.5)
    ax.set_facecolor("none")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cols = _resolve_colors()
    rng = np.random.default_rng(20250979)

    # Target source aspect ratio: 2002 / 2704 = 0.7404
    fig_w, fig_h = 10.0, 13.507
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Invisible tiny corner markers so bbox_inches="tight" preserves exact aspect ratio
    fig.text(0.002, 0.998, ".", color="#FFFFFF", fontsize=1, alpha=0.01)
    fig.text(0.998, 0.002, ".", color="#FFFFFF", fontsize=1, alpha=0.01)

    # ---------------- Panel labels ----------------
    label_style = dict(fontsize=14, fontweight="bold", color="#111111", ha="left", va="top")
    fig.text(0.016, 0.986, "a", **label_style)
    fig.text(0.016, 0.768, "b", **label_style)
    fig.text(0.016, 0.548, "c", **label_style)
    fig.text(0.016, 0.394, "d", **label_style)
    fig.text(0.016, 0.252, "e", **label_style)

    # ---------------- Rows a & b: Radar Charts ----------------
    radar_labels = [
        "任务A", "均值", "任务B", "模态C", "模态D", "基准E",
        "区域F", "序列G", "特征H", "分布I", "簇群J", "采样K",
    ]

    # Row a main (deep teal)
    main_a = np.array([0.93, 0.94, 0.93, 0.98, 0.96, 0.87, 0.90, 0.94, 0.91, 0.98, 0.88, 0.93])

    def _make_family_curves(base, count, jitter_low, jitter_high, extra_dips=None):
        curves = []
        for idx in range(count):
            scale = rng.uniform(jitter_low, jitter_high)
            noise = rng.normal(0.0, 0.035, size=len(base))
            cv = np.clip(base * scale + noise, 0.18, 0.98)
            if extra_dips is not None and idx < len(extra_dips):
                dip_mask, dip_factor = extra_dips[idx]
                cv = np.where(dip_mask, cv * dip_factor, cv)
            curves.append(np.clip(cv, 0.16, 0.98))
        return curves

    # Row a families
    gen_a_base = np.array([0.89, 0.91, 0.90, 0.96, 0.94, 0.82, 0.85, 0.90, 0.87, 0.96, 0.84, 0.89])
    gen_a_curves = _make_family_curves(
        gen_a_base, 11, 0.65, 1.00,
        extra_dips=[
            (np.array([0, 0, 1, 0, 0, 1, 1, 0, 1, 0, 1, 0], dtype=bool), 0.72),
            (np.array([1, 0, 0, 0, 1, 1, 0, 1, 0, 0, 1, 1], dtype=bool), 0.76),
            (np.array([0, 1, 1, 0, 0, 0, 1, 0, 0, 0, 0, 1], dtype=bool), 0.80),
        ],
    )
    # Add one near-outer curve so the amber mass fills cleanly
    gen_a_curves.append(np.clip(gen_a_base * 0.99, 0.2, 0.97))

    sdl_a_base = np.array([0.92, 0.93, 0.92, 0.97, 0.95, 0.85, 0.88, 0.93, 0.90, 0.97, 0.86, 0.91])
    sdl_a_curves = _make_family_curves(
        sdl_a_base, 16, 0.76, 1.01,
        extra_dips=[
            (np.array([0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0], dtype=bool), 0.68),
            (np.array([0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 1, 0], dtype=bool), 0.74),
            (np.array([1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1], dtype=bool), 0.78),
        ],
    )
    sdl_a_curves.append(np.clip(sdl_a_base * 1.00, 0.2, 0.97))

    sfm_a_base = np.array([0.92, 0.94, 0.93, 0.97, 0.95, 0.87, 0.90, 0.94, 0.91, 0.98, 0.88, 0.92])
    sfm_a_curves = _make_family_curves(sfm_a_base, 13, 0.85, 1.01)
    sfm_a_curves.append(np.clip(sfm_a_base * 1.00, 0.2, 0.98))

    # Row b main (deep teal, wider variation)
    main_b = np.array([0.84, 0.88, 0.77, 0.94, 0.88, 0.59, 0.71, 0.88, 0.82, 0.97, 0.72, 0.79])

    def _make_b_curves(base, count, jitter_low, jitter_high, noise_std=0.068, floor_val=0.18):
        curves = []
        for idx in range(count):
            scale = rng.uniform(jitter_low, jitter_high)
            noise = rng.normal(0.0, noise_std, size=len(base))
            cv = base * scale + noise
            # Random 1-3 weaker spokes per model for authentic web overlap
            n_dips = rng.integers(1, 4)
            dip_idx = rng.choice([1, 2, 5, 6, 8, 10, 11], size=n_dips, replace=False)
            cv[dip_idx] *= rng.uniform(0.55, 0.85, size=n_dips)
            curves.append(np.clip(cv, floor_val, 0.97))
        curves.append(np.clip(base, floor_val, 0.97))
        return curves

    gen_b_base = np.array([0.82, 0.69, 0.63, 0.92, 0.87, 0.42, 0.56, 0.86, 0.50, 0.95, 0.44, 0.54])
    gen_b_curves = _make_b_curves(gen_b_base, 11, 0.68, 1.01, noise_std=0.065, floor_val=0.20)

    sdl_b_base = np.array([0.84, 0.81, 0.70, 0.93, 0.87, 0.50, 0.64, 0.87, 0.60, 0.96, 0.56, 0.66])
    sdl_b_curves = _make_b_curves(sdl_b_base, 16, 0.72, 1.02, noise_std=0.062, floor_val=0.22)

    sfm_b_base = np.array([0.84, 0.84, 0.74, 0.94, 0.88, 0.52, 0.67, 0.87, 0.66, 0.97, 0.61, 0.71])
    sfm_b_curves = _make_b_curves(sfm_b_base, 13, 0.77, 1.02, noise_std=0.052, floor_val=0.28)

    radar_w, radar_h = 0.232, 0.166
    radar_xs = [0.048, 0.382, 0.716]
    radar_y_a = 0.794
    radar_y_b = 0.580

    fam_specs = [
        (cols["gen_radar"], cols["gen_edge"], 0.17, gen_a_curves, gen_b_curves),
        (cols["sdl_radar"], cols["sdl_edge"], 0.15, sdl_a_curves, sdl_b_curves),
        (cols["sfm_radar"], cols["sfm_edge"], 0.16, sfm_a_curves, sfm_b_curves),
    ]
    for col_idx, (c_fam, c_edge, alpha_f, curves_a, curves_b) in enumerate(fam_specs):
        ax_a = fig.add_axes([radar_xs[col_idx], radar_y_a, radar_w, radar_h], projection="polar")
        _draw_radar(
            ax_a, radar_labels, main_a, curves_a,
            cols["main"], cols["main_fill"], c_fam, c_edge,
            fam_alpha=alpha_f, main_fill_alpha=0.38,
            label_pad=1.08, top_label_pad=1.13,
        )
        ax_b = fig.add_axes([radar_xs[col_idx], radar_y_b, radar_w, radar_h], projection="polar")
        _draw_radar(
            ax_b, radar_labels, main_b, curves_b,
            cols["main"], cols["main_fill"], c_fam, c_edge,
            fam_alpha=alpha_f, main_fill_alpha=0.42,
            label_pad=1.08, top_label_pad=1.12,
        )

    # ---------------- Rows c & d: Single-Series Bar Charts ----------------
    model_names = ["模型A", "模型B", "模型C", "模型D", "模型E", "主模型"]
    bar_colors = [cols["gen"]] * 5 + [cols["main"]]
    x_cd = np.arange(len(model_names))

    row_c_data = [
        ("问答集-A", [64, 21, 47, 77, 70, 88], [0, 25, 50, 75], 95),
        ("问答集-B", [72, 38, 46, 81, 80, 88], [0, 25, 50, 75], 95),
        ("问答集-C", [47, 54, 55, 86, 85, 88], [0, 25, 50, 75], 95),
    ]
    row_d_data = [
        ("问答集-A", [37, 63, 26, 38, 53, 82], [0, 20, 40, 60, 80], 89),
        ("问答集-B", [76, 80, 27, 74, 77, 87], [0, 25, 50, 75], 94),
        ("问答集-C", [2.8, 37.2, 6.5, 33.4, 15.6, 20.8], [0, 10, 20, 30], 41),
    ]

    cd_xs = [0.062, 0.264, 0.466]
    cd_w, cd_h = 0.162, 0.088
    cd_y_c = 0.438
    cd_y_d = 0.288

    for idx, (title, vals, yticks, ymax) in enumerate(row_c_data):
        ax = fig.add_axes([cd_xs[idx], cd_y_c, cd_w, cd_h])
        ax.bar(x_cd, vals, width=0.86, color=bar_colors, edgecolor="none", zorder=3)
        ax.set_title(title, fontsize=9.5, color="#1A1A1A", pad=5)
        ax.set_xticks(x_cd)
        ax.set_xticklabels(model_names, rotation=52, ha="right", rotation_mode="anchor",
                           fontsize=6.9, color="#222222")
        ax.set_yticks(yticks)
        ax.set_ylim(0, ymax)
        ax.set_xlim(-0.58, 5.58)
        _style_bar_ax(ax)

    for idx, (title, vals, yticks, ymax) in enumerate(row_d_data):
        ax = fig.add_axes([cd_xs[idx], cd_y_d, cd_w, cd_h])
        ax.bar(x_cd, vals, width=0.86, color=bar_colors, edgecolor="none", zorder=3)
        ax.set_title(title, fontsize=9.5, color="#1A1A1A", pad=5)
        ax.set_xticks(x_cd)
        ax.set_xticklabels(model_names, rotation=52, ha="right", rotation_mode="anchor",
                           fontsize=6.9, color="#222222")
        ax.set_yticks(yticks)
        ax.set_ylim(0, ymax)
        ax.set_xlim(-0.58, 5.58)
        _style_bar_ax(ax)

    # ---------------- Shared Large Dot Legend beside c & d ----------------
    leg_ax = fig.add_axes([0.668, 0.288, 0.275, 0.165])
    leg_ax.axis("off")
    leg_items = [
        ("统一基座", cols["main"]),
        ("通用视觉语言", cols["gen"]),
        ("专用深度网络", cols["sdl"]),
        ("专用基座", cols["sfm"]),
    ]
    handles = [
        Line2D([0], [0], marker="o", linestyle="none", markersize=18,
               markerfacecolor=c, markeredgecolor="none", label=lab)
        for lab, c in leg_items
    ]
    leg = leg_ax.legend(
        handles=handles,
        loc="center left",
        frameon=False,
        labelspacing=1.55,
        handletextpad=1.0,
        borderaxespad=0.2,
        fontsize=10.5,
    )
    for txt in leg.get_texts():
        txt.set_color("#1A1A1A")

    # ---------------- Row e: 2x5 Grouped Bar Charts ----------------
    metrics = ["精度@0.1", "精度@0.3", "精度@0.5", "交并比"]
    x_e = np.arange(len(metrics))
    bw = 0.42

    row_e_top = [
        ("模态A", [0.92, 0.91, 0.85, 0.68], [1.00, 1.00, 0.96, 0.77], [0.00, 0.25, 0.50, 0.75, 1.00], 1.06),
        ("模态B", [0.88, 0.79, 0.67, 0.60], [0.98, 0.89, 0.75, 0.68], [0.00, 0.25, 0.50, 0.75], 1.04),
        ("模态C", [0.91, 0.91, 0.90, 0.76], [1.00, 1.00, 1.00, 0.85], [0.00, 0.25, 0.50, 0.75, 1.00], 1.06),
        ("模态D", [0.81, 0.72, 0.63, 0.57], [0.91, 0.83, 0.75, 0.66], [0.00, 0.25, 0.50, 0.75], 0.97),
        ("均值",  [0.87, 0.81, 0.75, 0.64], [0.96, 0.90, 0.84, 0.73], [0.00, 0.25, 0.50, 0.75], 1.02),
    ]
    row_e_bot = [
        ("模态E", [0.89, 0.86, 0.78, 0.66], [0.97, 0.94, 0.86, 0.73], [0.00, 0.25, 0.50, 0.75], 1.03),
        ("模态F", [0.88, 0.76, 0.64, 0.52], [0.96, 0.85, 0.71, 0.60], [0.00, 0.25, 0.50, 0.75], 1.02),
        ("模态G", [0.71, 0.61, 0.52, 0.50], [0.80, 0.70, 0.61, 0.59], [0.0, 0.2, 0.4, 0.6, 0.8], 0.85),
        ("模态H", [0.91, 0.90, 0.88, 0.74], [1.00, 0.99, 0.97, 0.82], [0.00, 0.25, 0.50, 0.75, 1.00], 1.06),
        ("模态I", [0.90, 0.89, 0.87, 0.84], [0.99, 0.98, 0.96, 0.92], [0.00, 0.25, 0.50, 0.75, 1.00], 1.05),
    ]

    e_xs = [0.056, 0.246, 0.438, 0.630, 0.822]
    e_w, e_h = 0.148, 0.086
    e_y_top = 0.148
    e_y_bot = 0.036

    for r_idx, (row_data, y_pos, show_xlabel) in enumerate([
        (row_e_top, e_y_top, False),
        (row_e_bot, e_y_bot, True),
    ]):
        for c_idx, (title, vals_gen, vals_main, yticks, ymax) in enumerate(row_data):
            ax = fig.add_axes([e_xs[c_idx], y_pos, e_w, e_h])
            ax.bar(x_e - bw / 2, vals_gen, width=bw, color=cols["gen"], edgecolor="none", zorder=3)
            ax.bar(x_e + bw / 2, vals_main, width=bw, color=cols["main"], edgecolor="none", zorder=3)
            ax.set_title(title, fontsize=9.5, color="#1A1A1A", pad=4)
            ax.set_yticks(yticks)
            if title == "模态G":
                ax.set_yticklabels([f"{v:.1f}" for v in yticks])
            else:
                ax.set_yticklabels([f"{v:.2f}" for v in yticks])
            ax.set_ylim(0, ymax)
            ax.set_xlim(-0.56, 3.56)
            ax.set_xticks(x_e)
            if show_xlabel:
                ax.set_xticklabels(metrics, rotation=42, ha="right", fontsize=7.6, color="#222222")
            else:
                ax.set_xticklabels([])
                ax.tick_params(axis="x", length=0)
            _style_bar_ax(ax)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
