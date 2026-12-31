import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle, Wedge
from scipy.ndimage import gaussian_filter1d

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


def _resolve_colors():
    """Return color tokens: exact reference defaults, or strongly recolored under theme env."""
    use_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_pal:
        pal = get_palette("auto")
        c0 = pal[0] if len(pal) > 0 else "#E64B35"
        c1 = pal[1] if len(pal) > 1 else "#4DBBD5"
        c2 = pal[2] if len(pal) > 2 else "#00A087"
        c3 = pal[3] if len(pal) > 3 else "#3C5488"
        c4 = pal[4] if len(pal) > 4 else "#F39B7F"
        c5 = pal[5] if len(pal) > 5 else "#8491B4"

        def _tint(hex_c, frac):
            rgb = np.array(mcolors.to_rgb(hex_c))
            return mcolors.to_hex(rgb * frac + (1.0 - frac))

        hm_cmap = (
            plt.get_cmap(cmap_env)
            if cmap_env
            else mcolors.LinearSegmentedColormap.from_list(
                "recol_div", [c1, "#F7F7F7", c0]
            )
        )
        return {
            "banner_bg": _tint(c3, 0.22),
            "banner_fg": "#1B1F24",
            "proto_bg": _tint(c4, 0.22),
            "inset_bg": _tint(c5, 0.16),
            "purple_beam": c3,
            "green_beam": c2,
            "sensor_node": c2,
            "core_fill": _tint(c3, 0.28),
            "probe_fill": _tint(c5, 0.35),
            "probe_edge": "#6F6869",
            "teal": c1,
            "teal_bar": _tint(c1, 0.85),
            "dark": c3,
            "red_line": c0,
            "red_shade": _tint(c0, 0.28),
            "blue_line": c1,
            "blue_shade": _tint(c1, 0.28),
            "magenta": c4 if c4 != c0 else c2,
            "drop_high": c0,
            "drop_low": _tint(c4, 0.45),
            "pair_line": _tint(c5, 0.55),
            "hm_cmap": hm_cmap,
        }

    # Exact reference palette (Science multi-session figure swatches)
    hm_cmap = (
        plt.get_cmap(cmap_env)
        if cmap_env
        else mcolors.LinearSegmentedColormap.from_list(
            "ref_div",
            [
                (0.00, "#4B9EBD"),
                (0.22, "#95C9DA"),
                (0.375, "#F2F2F2"),
                (0.56, "#E3A7A6"),
                (0.76, "#C94B4B"),
                (1.00, "#751414"),
            ],
        )
    )
    return {
        "banner_bg": "#E7E7E7",
        "banner_fg": "#1A1A1A",
        "proto_bg": "#FCF6E3",
        "inset_bg": "#F4F1F6",
        "purple_beam": "#7B2CBF",
        "green_beam": "#1E9E52",
        "sensor_node": "#4CA36D",
        "core_fill": "#DDD4E3",
        "probe_fill": "#D2C8C9",
        "probe_edge": "#8A7F81",
        "teal": "#1FA39B",
        "teal_bar": "#66C2BD",
        "dark": "#232020",
        "red_line": "#EB2D3A",
        "red_shade": "#F7BCC2",
        "blue_line": "#35A4D8",
        "blue_shade": "#BCE3F4",
        "magenta": "#E1238C",
        "drop_high": "#F06449",
        "drop_low": "#F4C9B8",
        "pair_line": "#9A9A9A",
        "hm_cmap": hm_cmap,
    }


def _draw_drop_icon(ax, cx, cy, rx, ry, color, transform=None):
    """Draw a minimal teardrop marker for intensity conditions."""
    kw = {"transform": transform} if transform is not None else {}
    t = np.linspace(0, 2 * np.pi, 40)
    # Teardrop parametric shape
    x = cx + rx * np.sin(t) * (0.85 - 0.35 * np.cos(t))
    y = cy + ry * np.cos(t)
    # Sharpen top tip
    top_mask = np.cos(t) > 0
    y[top_mask] = cy + ry * (np.cos(t[top_mask]) ** 0.78) * 1.15
    poly = Polygon(np.column_stack([x, y]), closed=True, facecolor=color, edgecolor="none", zorder=5, **kw)
    ax.add_patch(poly)


def _draw_schematic(ax, colors, panel_label, is_variable, is_type_b, rng):
    """Draw desensitized dual-wavelength optical sensing rig & protocol box."""
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Panel letter
    ax.text(0.01, 0.97, panel_label, fontsize=9.8, fontweight="bold", ha="left", va="top", color="#111111")

    # --- Optical bench & fiber path ---
    # Two angled dichroic plates
    ax.plot([0.14, 0.22], [0.85, 0.93], color="#2B2B2B", lw=1.6, solid_capstyle="butt")
    ax.plot([0.14, 0.22], [0.75, 0.83], color="#2B2B2B", lw=1.6, solid_capstyle="butt")

    # Purple beam (415 nm)
    ax.annotate(
        "",
        xy=(0.18, 0.89),
        xytext=(0.30, 0.89),
        arrowprops=dict(arrowstyle="->", color=colors["purple_beam"], lw=1.35, mutation_scale=7),
    )
    ax.text(0.31, 0.89, "415 nm", fontsize=6.4, color=colors["purple_beam"], fontweight="bold", va="center", ha="left")

    # Green beam (500-520 nm)
    ax.annotate(
        "",
        xy=(0.30, 0.79),
        xytext=(0.18, 0.79),
        arrowprops=dict(arrowstyle="->", color=colors["green_beam"], lw=1.35, mutation_scale=7),
    )
    label_green = "500-520 nm (传感)" if not is_type_b else "500-520 nm"
    ax.text(0.31, 0.79, label_green, fontsize=6.2, color=colors["green_beam"], fontweight="bold", va="center", ha="left")

    # Combined vertical fiber cable
    ax.plot([0.185, 0.185], [0.89, 0.62], color="#222222", lw=1.0)
    ax.plot([0.172, 0.172], [0.89, 0.79], color=colors["purple_beam"], lw=0.75, alpha=0.85)
    ax.plot([0.198, 0.198], [0.79, 0.62], color=colors["green_beam"], lw=0.75, alpha=0.85)

    # Fiber coupler block
    ax.add_patch(Rectangle((0.145, 0.595), 0.08, 0.042, facecolor="#363434", edgecolor="#1E1E1E", lw=0.6))
    # Flexible cable down to sensing unit head
    cx_t = np.linspace(0.185, 0.255, 24)
    cy_t = np.linspace(0.595, 0.495, 24) - 0.012 * np.sin(np.linspace(0, np.pi, 24))
    ax.plot(cx_t, cy_t, color="#4A4546", lw=0.8)

    # --- Stylized geometric sensing chassis (replaces animal sketch cleanly) ---
    chassis_pts = [
        (0.12, 0.40),
        (0.18, 0.46),
        (0.27, 0.48),
        (0.33, 0.44),
        (0.34, 0.39),
        (0.26, 0.37),
        (0.16, 0.36),
        (0.08, 0.37),
    ]
    chassis = Polygon(
        chassis_pts,
        closed=True,
        facecolor=colors["probe_fill"],
        edgecolor=colors["probe_edge"],
        lw=0.6,
        alpha=0.85,
        zorder=2,
    )
    ax.add_patch(chassis)
    # Mounting base / housing detail
    ax.add_patch(Rectangle((0.195, 0.462), 0.032, 0.035, facecolor="#585354", edgecolor="none", angle=-20, zorder=3))
    ax.plot([0.16, 0.26], [0.395, 0.405], color="#9E9597", lw=0.55, zorder=3)
    ax.plot([0.19, 0.29], [0.43, 0.438], color="#9E9597", lw=0.5, zorder=3)
    # Port indicator circle
    ax.add_patch(mpatches.Circle((0.295, 0.432), 0.010, facecolor="#6A5D5F", edgecolor="none", zorder=4))
    # Support struts
    ax.plot([0.13, 0.07], [0.37, 0.35], color="#8A7F81", lw=0.6)
    ax.plot([0.13, 0.08], [0.362, 0.342], color="#8A7F81", lw=0.5)

    # Probe spec label above inset
    spec_text = "双模光学探头 B\n高敏阵列表面" if is_type_b else "双模光学探头 A\n多路光纤耦合阵列"
    ax.text(0.67, 0.732, spec_text, fontsize=5.5, color="#2C2C2C", ha="center", va="top", linespacing=1.16)

    if not is_type_b:
        ax.text(0.22, 0.33, "基线校准组 α", fontsize=5.7, color="#333333", style="italic", ha="center", va="top")

    # Dashed zoom lines to inset
    ax.plot([0.275, 0.415], [0.468, 0.610], color="#8D7A72", lw=0.65, ls="--")
    ax.plot([0.275, 0.415], [0.430, 0.382], color="#8D7A72", lw=0.65, ls="--")

    # --- Zoom-in core module inset box ---
    inset_x, inset_y, inset_w, inset_h = 0.415, 0.382, 0.545, 0.228
    ax.add_patch(
        FancyBboxPatch(
            (inset_x, inset_y),
            inset_w,
            inset_h,
            boxstyle="round,pad=0.008,rounding_size=0.025",
            facecolor=colors["inset_bg"],
            edgecolor="#C9C0CC",
            lw=0.65,
            zorder=1,
        )
    )

    # Stylized core region contour (abstract module silhouette)
    mx = inset_x + inset_w * 0.52
    my = inset_y + inset_h * 0.46
    core_w = inset_w * (0.58 if not is_type_b else 0.50)
    core_h = inset_h * (0.68 if not is_type_b else 0.72)
    core_poly = Polygon(
        [
            (mx - core_w * 0.48, my - core_h * 0.22),
            (mx - core_w * 0.28, my + core_h * 0.38),
            (mx + core_w * 0.20, my + core_h * 0.45),
            (mx + core_w * 0.50, my + core_h * 0.12),
            (mx + core_w * 0.38, my - core_h * 0.40),
            (mx - core_w * 0.15, my - core_h * 0.45),
        ],
        closed=True,
        facecolor=colors["core_fill"],
        edgecolor="#B7ACB9",
        lw=0.55,
        zorder=2,
    )
    ax.add_patch(core_poly)

    # Green light cone from optical fiber ferrule
    fx = mx + (0.07 if not is_type_b else 0.03)
    fy_top = inset_y + inset_h + 0.012
    fy_tip = my + core_h * 0.36
    ax.add_patch(Rectangle((fx - 0.012, fy_tip), 0.024, fy_top - fy_tip, facecolor="#5D6B67", edgecolor="none", zorder=5))
    cone = Polygon(
        [(fx - 0.012, fy_tip), (fx + 0.012, fy_tip), (fx + 0.095, my - core_h * 0.35), (fx - 0.095, my - core_h * 0.35)],
        closed=True,
        facecolor=colors["green_beam"],
        alpha=0.22,
        edgecolor="none",
        zorder=3,
    )
    ax.add_patch(cone)

    # Optional micro-dosing nozzle on type B insets (visual match to S, AB)
    if is_type_b:
        ax.plot([mx - 0.16, mx - 0.05], [inset_y + inset_h + 0.01, my + 0.02], color="#5B6E68", lw=2.0, alpha=0.75, zorder=4)
        ax.plot([mx - 0.17, mx - 0.13], [inset_y + inset_h + 0.015, inset_y + inset_h - 0.015], color="#3C4945", lw=1.0, zorder=4)

    # Branching sensor network nodes inside core region
    for _ in range(11):
        nx = mx + rng.uniform(-0.14, 0.14)
        ny = my + rng.uniform(-0.055, 0.045)
        ax.plot(nx, ny, "o", color=colors["sensor_node"], markersize=1.9, alpha=0.85, zorder=4)
        for _ in range(2):
            ang = rng.uniform(0, 2 * np.pi)
            ln = rng.uniform(0.025, 0.065)
            ax.plot(
                [nx, nx + ln * np.cos(ang)],
                [ny, ny + ln * np.sin(ang) * 0.72],
                color=colors["sensor_node"],
                lw=0.45,
                alpha=0.72,
                zorder=3,
            )

    core_name = "核心区 B" if is_type_b else "核心区 A"
    ax.text(mx + (0.01 if not is_type_b else 0.0), inset_y - 0.018, core_name, fontsize=6.4, color="#2D2D2D", ha="center", va="top")

    # --- Protocol box (lower pale-yellow area) ---
    ax.add_patch(Rectangle((0.03, 0.018), 0.94, 0.275, facecolor=colors["proto_bg"], edgecolor="none", zorder=0))

    if not is_variable:
        ax.text(0.50, 0.268, "两段独立 1 h 会话", fontsize=6.2, fontweight="bold", ha="center", va="top", color="#222222")
        # Upper teal block
        ax.add_patch(Rectangle((0.46, 0.180), 0.09, 0.044, facecolor=colors["teal"], edgecolor="#176D68", lw=0.4))
        ax.plot([0.505, 0.505], [0.180, 0.148], color="#555555", lw=0.7)
        ax.plot([0.42, 0.55], [0.148, 0.148], color="#8E8E8E", lw=1.2)
        _draw_drop_icon(ax, 0.35, 0.142, 0.019, 0.021, colors["drop_high"])
        ax.text(0.57, 0.145, "100% 强度", fontsize=6.0, ha="left", va="center", color="#222222")

        # Lower dark block
        ax.add_patch(Rectangle((0.46, 0.075), 0.09, 0.044, facecolor=colors["dark"], edgecolor="#111111", lw=0.4))
        ax.plot([0.505, 0.505], [0.075, 0.046], color="#555555", lw=0.7)
        ax.plot([0.42, 0.55], [0.046, 0.046], color="#8E8E8E", lw=1.2)
        _draw_drop_icon(ax, 0.35, 0.046, 0.019, 0.021, colors["drop_low"])
        ax.text(0.57, 0.046, "20% 强度", fontsize=6.0, ha="left", va="center", color="#222222")
    else:
        ax.text(0.50, 0.272, "2 h 会话内 2 min 交替分块", fontsize=5.8, fontweight="bold", ha="center", va="top", color="#222222")
        # Alternating striped block
        bx, by, bw, bh = 0.44, 0.160, 0.14, 0.052
        n_stripes = 8
        sw = bw / n_stripes
        for i in range(n_stripes):
            sc = colors["dark"] if i % 2 == 0 else colors["teal"]
            ax.add_patch(Rectangle((bx + i * sw, by), sw, bh, facecolor=sc, edgecolor="none"))
        ax.add_patch(Rectangle((bx, by), bw, bh, facecolor="none", edgecolor="#333333", lw=0.45))

        ax.plot([0.51, 0.51], [0.160, 0.065], color="#666666", lw=0.75)
        ax.plot([0.43, 0.58], [0.112, 0.126], color="#A8A8A8", lw=1.2)
        ax.plot([0.43, 0.58], [0.072, 0.060], color="#C4C4C4", lw=1.2)

        _draw_drop_icon(ax, 0.35, 0.124, 0.019, 0.021, colors["drop_high"])
        ax.text(0.59, 0.124, "100% 强度", fontsize=6.0, ha="left", va="center", color="#222222")

        _draw_drop_icon(ax, 0.35, 0.058, 0.019, 0.021, colors["drop_low"])
        ax.text(0.59, 0.058, "20% 强度", fontsize=6.0, ha="left", va="center", color="#222222")


def _synth_heatmap(n_rows, n_cols, dur_curve, amp, noise_sd, bg_level, persist, rng):
    """Synthesize realistic trial-by-time Z-score heatmap sorted by event duration."""
    t = np.linspace(-5.0, 20.0, n_cols)
    mat = rng.normal(bg_level, noise_sd, size=(n_rows, n_cols))
    # Slight temporal smoothing so texture mimics real photometry/sensor heatmaps
    mat = gaussian_filter1d(mat, sigma=1.1, axis=1)

    for i in range(n_rows):
        d = dur_curve[i]
        # Onset transient around t=0
        onset = amp * 0.85 * np.exp(-0.5 * ((t - 0.7) / 0.9) ** 2)
        # Sustained plateau inside [0, d]
        in_mask = (t >= 0.0) & (t <= d)
        ramp = 1.0 - np.exp(-np.clip(t, 0, None) / 0.65)
        decay = np.exp(-np.clip(t - 0.5, 0, None) / max(persist, 1.5))
        sustain = np.where(in_mask, amp * ramp * (0.45 + 0.55 * decay), 0.0)
        # Slow fade after event end
        post_mask = t > d
        tail = np.where(post_mask, amp * 0.25 * np.exp(-(t - d) / 2.2), 0.0)
        # Row-specific gain variation
        gain = np.clip(rng.normal(1.0, 0.35), 0.2, 2.2)
        mat[i] += gain * (onset * 0.45 + sustain + tail)
    return t, mat


def _draw_heatmap(ax, cax, spec, colors, panel_label, is_top, rng):
    n_rows = spec["n_rows"]
    n_cols = 125
    u = np.linspace(0, 1, n_rows)
    # Match original concave-up sorted duration curves
    p = spec["dur_power"]
    d_max = spec["dur_max"]
    dur = 0.4 + (d_max - 0.4) * (u**p)
    dur_noisy = np.sort(np.clip(dur + rng.normal(0, 0.35, n_rows), 0.35, 20.0))

    t, mat = _synth_heatmap(
        n_rows=n_rows,
        n_cols=n_cols,
        dur_curve=dur_noisy,
        amp=spec["hm_amp"],
        noise_sd=spec["hm_noise"],
        bg_level=spec["hm_bg"],
        persist=spec["hm_persist"],
        rng=rng,
    )

    im = ax.imshow(
        mat,
        aspect="auto",
        cmap=colors["hm_cmap"],
        vmin=-1.5,
        vmax=2.5,
        extent=[-5.0, 20.0, n_rows, 0],
        interpolation="nearest",
    )
    ax.axvline(0.0, color="#2C2C2C", ls="--", lw=0.65, alpha=0.85)
    # Black curve tracing event end times
    ax.plot(dur_noisy, np.arange(n_rows), color="#111111", lw=0.85)

    ax.set_xlim(-5, 20)
    ax.set_xticks([-5, 0, 10, 20])
    ax.tick_params(axis="both", labelsize=5.9, length=2.0, width=0.55, pad=1.5)
    ax.set_yticks(spec["yticks"])
    ax.set_ylabel("事件数", fontsize=6.4, labelpad=1.5)
    if not is_top:
        ax.set_xlabel("时间 (s)", fontsize=6.4, labelpad=1.5)

    ax.set_title("触发起点", fontsize=6.3, pad=2.5, color="#1A1A1A")
    ax.text(-0.68, 1.24, panel_label, transform=ax.transAxes, fontsize=9.2, fontweight="bold", ha="left", va="top")

    # Condition tag (20% / 100%) + tiny drop icon left of title
    tag = "20%" if is_top else "100%"
    dcol = colors["drop_low"] if is_top else colors["drop_high"]
    ax.text(-0.28, 1.15, tag, transform=ax.transAxes, fontsize=5.8, ha="left", va="top", color="#222222")
    _draw_drop_icon(ax, -0.02, 1.075, 0.030, 0.064, dcol, transform=ax.transAxes)

    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_linewidth(0.55)
        ax.spines[sp].set_color("#333333")

    # Compact colorbar
    cb = plt.colorbar(im, cax=cax)
    cb.set_ticks([0, 2])
    cb.ax.tick_params(labelsize=5.7, length=1.8, width=0.5, pad=1.2)
    cb.outline.set_linewidth(0.45)
    cax.set_title("Z 值", fontsize=5.8, pad=3.0, color="#222222")


def _draw_trace(ax, spec, colors, panel_label, is_top, show_legend, rng):
    t = np.linspace(-5.0, 20.0, 120)
    mean_y = spec["mean_fn"](t)
    within_end = spec.get("within_end", 20.0)
    mask_w = t <= within_end
    t_w = t[mask_w]
    within_y = spec["within_fn"](t_w)

    # Subtle SEM ribbons
    sem_m = spec["sem_m"] * (0.55 + 0.45 * (t > 0))
    sem_w = spec["sem_w"] * (0.4 + 0.6 * np.clip((t_w + 1.0) / 14.0, 0, 1.4))

    ax.axhline(0.0, color="#666666", ls="--", lw=0.55, zorder=1)
    ax.axvline(0.0, color="#666666", ls="--", lw=0.55, zorder=1)

    ax.fill_between(t, mean_y - sem_m, mean_y + sem_m, color=colors["blue_shade"], alpha=0.58, lw=0, zorder=2)
    ax.plot(t, mean_y, color=colors["blue_line"], lw=1.05, label="均值响应", zorder=3)

    ax.fill_between(t_w, within_y - sem_w, within_y + sem_w, color=colors["red_shade"], alpha=0.58, lw=0, zorder=4)
    ax.plot(t_w, within_y, color=colors["red_line"], lw=1.05, label="段内响应", zorder=5)

    ax.set_xlim(-5, 20)
    ax.set_xticks([-5, 0, 5, 10, 15, 20])
    ax.set_ylim(spec["ylim"])
    ax.set_yticks(spec["yticks"])
    ax.tick_params(axis="both", labelsize=5.8, length=2.0, width=0.55, pad=1.5)
    ax.set_ylabel("Z 分数", fontsize=6.4, labelpad=1.5)
    if not is_top:
        ax.set_xlabel("时间 (s)", fontsize=6.4, labelpad=1.5)
    ax.set_title("触发起点", fontsize=6.3, pad=2.5, color="#1A1A1A")
    ax.text(-0.34, 1.24, panel_label, transform=ax.transAxes, fontsize=9.2, fontweight="bold", ha="left", va="top")

    if show_legend:
        handles, labels = ax.get_legend_handles_labels()
        # Show "段内响应" on top to mirror reference
        ax.legend(
            handles[::-1],
            labels[::-1],
            frameon=False,
            fontsize=5.5,
            loc="upper right",
            bbox_to_anchor=(1.04, 1.04),
            handlelength=1.1,
            handletextpad=0.35,
            labelspacing=0.22,
        )

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.55)
    ax.spines["bottom"].set_linewidth(0.55)


def _draw_scatter(ax, spec, colors, panel_label, is_top, rng):
    n = spec["n_pts"]
    x_max = spec["x_max"]
    # Right-skewed event duration distribution
    x = rng.gamma(shape=spec["x_shape"], scale=spec["x_scale"], size=n)
    x = np.clip(x, 0.5, x_max)
    slope = spec["slope"]
    intercept = spec.get("intercept", 0.0)
    noise = spec["sc_noise"] * (0.55 + 0.025 * x)
    y = intercept + slope * x + rng.normal(0.0, noise, size=n)
    y = np.clip(y, spec["ylim"][0] + 2.0, spec["ylim"][1] - 2.0)

    dot_color = colors["dark"] if is_top else colors["teal"]
    ax.scatter(x, y, s=2.6, color=dot_color, edgecolors="none", alpha=0.82, zorder=2, rasterized=False)

    # Regression line spanning data range
    lx = np.linspace(0, min(60.0, x_max * 1.02), 40)
    ly = intercept + slope * lx
    ax.plot(lx, ly, color=colors["magenta"], lw=1.15, zorder=4)

    ax.set_xlim(0, 62)
    ax.set_xticks([0, 20, 40, 60])
    ax.set_ylim(spec["ylim"])
    ax.set_yticks(spec["yticks"])
    ax.tick_params(axis="both", labelsize=5.8, length=2.0, width=0.55, pad=1.5)
    ax.set_ylabel("AUC", fontsize=6.4, labelpad=1.5)
    if not is_top:
        ax.set_xlabel("事件持续时间 (s)", fontsize=6.3, labelpad=1.5)

    r_val = spec["r_val"]
    sig = spec["sig"]
    ax.text(
        0.54,
        1.27,
        f"R = {r_val:.2f}\n斜率 = {slope:.2f}",
        transform=ax.transAxes,
        fontsize=5.6,
        ha="center",
        va="top",
        linespacing=1.12,
        color="#1A1A1A",
    )
    ax.text(
        0.54,
        0.92,
        sig,
        transform=ax.transAxes,
        fontsize=6.5 if sig != "ns" else 5.9,
        fontweight="bold" if sig != "ns" else "normal",
        ha="center",
        va="top",
        color="#1A1A1A",
    )
    ax.text(-0.38, 1.24, panel_label, transform=ax.transAxes, fontsize=9.2, fontweight="bold", ha="left", va="top")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.55)
    ax.spines["bottom"].set_linewidth(0.55)


def _draw_paired_bar(ax, spec, colors, panel_label, rng):
    m1, m2 = spec["means"]
    s1, s2 = spec["sems"]
    n_subj = spec.get("n_subj", 11)

    v1 = rng.normal(m1, s1 * np.sqrt(n_subj) * 0.65, size=n_subj)
    v2 = rng.normal(m2, s2 * np.sqrt(n_subj) * 0.85, size=n_subj)
    # Shift samples so visual mean aligns nicely with bar height
    v1 += m1 - np.mean(v1)
    v2 += m2 - np.mean(v2)

    xs = [0.35, 1.15]
    ax.bar(xs[0], m1, width=0.52, color=colors["dark"], edgecolor="none", zorder=2)
    ax.bar(xs[1], m2, width=0.52, color=colors["teal_bar"], edgecolor="none", zorder=2)

    for a, b in zip(v1, v2):
        ax.plot(xs, [a, b], color=colors["pair_line"], lw=0.6, alpha=0.82, zorder=3)

    ax.errorbar(
        xs,
        [m1, m2],
        yerr=[s1, s2],
        fmt="none",
        ecolor="#1A1A1A",
        elinewidth=0.75,
        capsize=2.2,
        capthick=0.7,
        zorder=4,
    )

    if spec["ylim"][0] < 0:
        ax.axhline(0.0, color="#222222", lw=0.55, zorder=1)

    ax.set_xlim(-0.08, 1.58)
    ax.set_xticks(xs)
    ax.set_xticklabels(["20%", "100%"], fontsize=5.8)
    ax.set_ylim(spec["ylim"])
    ax.set_yticks(spec["yticks"])
    ax.tick_params(axis="y", labelsize=5.7, length=1.8, width=0.55, pad=1.3)
    ax.tick_params(axis="x", length=0, pad=2.0)
    ax.set_ylabel(spec["ylabel"], fontsize=6.1, labelpad=1.2)

    # Significance mark centered above bars
    ax.text(0.50, 0.96, spec["sig"], transform=ax.transAxes, fontsize=7.0, fontweight="bold", ha="center", va="top", color="#1A1A1A")
    ax.text(-0.56, 1.24, panel_label, transform=ax.transAxes, fontsize=9.2, fontweight="bold", ha="left", va="top")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.55)
    ax.spines["bottom"].set_linewidth(0.55)


def build_sections():
    """Define the 4 sections mirroring d08945 structure & statistics."""
    return [
        # --- Section 1: Constant sessions, Channel A ---
        {
            "banner": "通道 A 节点在恒定激励会话下的响应动态",
            "sch_label": "A",
            "is_variable": False,
            "is_type_b": False,
            "hm_top": dict(label="B", n_rows=720, yticks=[200, 400, 600], dur_power=2.9, dur_max=20.0, hm_amp=0.38, hm_noise=0.68, hm_bg=-0.04, hm_persist=2.0),
            "hm_bot": dict(label="C", n_rows=450, yticks=[100, 200, 300, 400], dur_power=1.65, dur_max=20.0, hm_amp=0.68, hm_noise=0.70, hm_bg=0.0, hm_persist=7.5),
            "tr_top": dict(
                label="D",
                show_legend=True,
                ylim=(-0.5, 1.5),
                yticks=[-0.5, 0.0, 0.5, 1.0, 1.5],
                sem_m=0.06,
                sem_w=0.10,
                mean_fn=lambda t: np.where(t > 0, 0.58 * np.exp(-t / 1.4) * (1 - np.exp(-t / 0.25)) + 0.03 * np.exp(-t / 12.0), 0.0),
                within_fn=lambda t: np.where(
                    t > 0,
                    0.56 * np.exp(-t / 1.3) * (1 - np.exp(-t / 0.25))
                    + 0.14 * (1 - np.exp(-t / 2.0))
                    + 0.06 * np.sin(t * 0.85)
                    + 0.16 * np.exp(-0.5 * ((t - 18.2) / 1.6) ** 2),
                    0.0,
                ),
            ),
            "tr_bot": dict(
                label="E",
                show_legend=False,
                ylim=(-0.5, 1.5),
                yticks=[-0.5, 0.0, 0.5, 1.0, 1.5],
                sem_m=0.07,
                sem_w=0.14,
                mean_fn=lambda t: np.where(t > 0, 0.72 * np.exp(-t / 2.6) * (1 - np.exp(-t / 0.28)) + 0.19 * (1 - np.exp(-t / 1.5)), 0.0),
                within_fn=lambda t: np.where(
                    t > 0,
                    0.62 * np.exp(-t / 1.6) * (1 - np.exp(-t / 0.28))
                    + 0.74 * (1 - np.exp(-t / 3.8))
                    + 0.07 * np.sin(t * 0.55)
                    - 0.18 * np.exp(-0.5 * ((t - 20.0) / 1.5) ** 2),
                    0.0,
                ),
            ),
            "sc_top": dict(label="F", n_pts=380, x_shape=1.6, x_scale=5.8, x_max=58, slope=0.17, intercept=0.2, sc_noise=7.0, r_val=0.48, sig="***", ylim=(-20, 42), yticks=[-20, 0, 20, 40]),
            "sc_bot": dict(label="G", n_pts=280, x_shape=2.0, x_scale=6.2, x_max=56, slope=0.55, intercept=-0.3, sc_noise=5.8, r_val=0.78, sig="***", ylim=(-20, 42), yticks=[-20, 0, 20, 40]),
            "bar_top": dict(label="H", means=(1.3, 7.6), sems=(0.55, 1.15), ylim=(-2, 16), yticks=[0, 4, 8, 12], ylabel="AUC", sig="**"),
            "bar_bot": dict(label="I", means=(0.18, 0.76), sems=(0.07, 0.10), ylim=(-0.2, 2.0), yticks=[0, 1, 2], ylabel="斜率", sig="**"),
        },
        # --- Section 2: Variable sessions, Channel A ---
        {
            "banner": "通道 A 节点在交替激励会话下的响应动态",
            "sch_label": "J",
            "is_variable": True,
            "is_type_b": False,
            "hm_top": dict(label="K", n_rows=230, yticks=[50, 100, 150, 200], dur_power=2.6, dur_max=20.0, hm_amp=0.40, hm_noise=0.74, hm_bg=-0.03, hm_persist=1.9),
            "hm_bot": dict(label="L", n_rows=220, yticks=[50, 100, 150, 200], dur_power=1.55, dur_max=20.0, hm_amp=0.70, hm_noise=0.76, hm_bg=0.02, hm_persist=8.0),
            "tr_top": dict(
                label="M",
                show_legend=False,
                ylim=(-0.5, 1.5),
                yticks=[-0.5, 0.0, 0.5, 1.0, 1.5],
                sem_m=0.07,
                sem_w=0.11,
                within_end=8.0,
                mean_fn=lambda t: np.where(t > 0, 0.65 * np.exp(-t / 1.45) * (1 - np.exp(-t / 0.25)) - 0.12 * (1 - np.exp(-t / 3.0)) * np.exp(-np.clip(t - 9, 0, None) / 8.0), 0.0),
                within_fn=lambda t: np.where(t > 0, 0.58 * np.exp(-t / 1.5) * (1 - np.exp(-t / 0.25)) + 0.22 * np.exp(-0.5 * ((t - 5.2) / 1.2) ** 2), 0.0),
            ),
            "tr_bot": dict(
                label="N",
                show_legend=False,
                ylim=(-0.5, 1.5),
                yticks=[-0.5, 0.0, 0.5, 1.0, 1.5],
                sem_m=0.08,
                sem_w=0.16,
                mean_fn=lambda t: np.where(t > 0, 0.65 * np.exp(-t / 3.2) * (1 - np.exp(-t / 0.28)) + 0.30 * (1 - np.exp(-t / 2.2)), 0.0),
                within_fn=lambda t: np.where(t > 0, 0.55 * np.exp(-t / 1.8) * (1 - np.exp(-t / 0.28)) + 0.72 * (1 - np.exp(-t / 2.6)) + 0.14 * np.exp(-0.5 * ((t - 6.0) / 2.0) ** 2) + 0.06 * np.sin(t * 0.65), 0.0),
            ),
            "sc_top": dict(label="O", n_pts=140, x_shape=1.4, x_scale=4.2, x_max=34, slope=0.02, intercept=0.1, sc_noise=5.2, r_val=0.11, sig="ns", ylim=(-20, 42), yticks=[-20, 0, 20, 40]),
            "sc_bot": dict(label="P", n_pts=150, x_shape=2.0, x_scale=7.5, x_max=58, slope=0.71, intercept=-1.5, sc_noise=7.8, r_val=0.62, sig="***", ylim=(-20, 42), yticks=[-20, 0, 20, 40]),
            "bar_top": dict(label="Q", means=(1.1, 12.2), sems=(0.45, 1.15), ylim=(-2, 18), yticks=[0, 5, 10, 15], ylabel="AUC", sig="***"),
            "bar_bot": dict(label="R", means=(-0.08, 0.90), sems=(0.08, 0.12), ylim=(-1.0, 2.0), yticks=[-1, 0, 1, 2], ylabel="斜率", sig="**"),
        },
        # --- Section 3: Constant sessions, Channel B ---
        {
            "banner": "通道 B 节点在恒定激励会话下的响应动态",
            "sch_label": "S",
            "is_variable": False,
            "is_type_b": True,
            "hm_top": dict(label="T", n_rows=550, yticks=[100, 200, 300, 400, 500], dur_power=2.6, dur_max=20.0, hm_amp=0.58, hm_noise=0.58, hm_bg=-0.02, hm_persist=4.0),
            "hm_bot": dict(label="U", n_rows=350, yticks=[100, 200, 300], dur_power=1.8, dur_max=20.0, hm_amp=1.08, hm_noise=0.64, hm_bg=0.02, hm_persist=9.5),
            "tr_top": dict(
                label="V",
                show_legend=True,
                ylim=(-0.5, 3.0),
                yticks=[0, 1, 2, 3],
                sem_m=0.08,
                sem_w=0.14,
                mean_fn=lambda t: np.where(t > 0, 0.68 * np.exp(-t / 4.2) * (1 - np.exp(-t / 0.35)) + 0.12 * (1 - np.exp(-t / 1.8)), 0.0),
                within_fn=lambda t: np.where(t > 0, 0.56 * np.exp(-t / 2.2) * (1 - np.exp(-t / 0.35)) + 0.52 * (1 - np.exp(-t / 3.0)) + 0.12 * np.exp(-0.5 * ((t - 15.5) / 2.2) ** 2), 0.0),
            ),
            "tr_bot": dict(
                label="W",
                show_legend=False,
                ylim=(-0.5, 3.0),
                yticks=[0, 1, 2, 3],
                sem_m=0.10,
                sem_w=0.19,
                mean_fn=lambda t: np.where(t > 0, 1.05 * np.exp(-t / 5.0) * (1 - np.exp(-t / 0.35)) + 0.42 * (1 - np.exp(-t / 1.5)), 0.0),
                within_fn=lambda t: np.where(t > 0, 0.92 * np.exp(-t / 2.0) * (1 - np.exp(-t / 0.35)) + 1.58 * (1 - np.exp(-t / 3.2)) + 0.12 * np.sin(t * 0.52), 0.0),
            ),
            "sc_top": dict(label="X", n_pts=340, x_shape=1.7, x_scale=5.8, x_max=55, slope=0.36, intercept=1.2, sc_noise=11.0, r_val=0.71, sig="***", ylim=(-20, 102), yticks=[-20, 0, 20, 40, 60, 80, 100]),
            "sc_bot": dict(label="Y", n_pts=260, x_shape=2.0, x_scale=6.4, x_max=58, slope=1.17, intercept=1.5, sc_noise=11.5, r_val=0.78, sig="***", ylim=(-20, 102), yticks=[-20, 0, 20, 40, 60, 80, 100]),
            "bar_top": dict(label="Z", means=(3.8, 20.5), sems=(1.2, 3.2), ylim=(-5, 95), yticks=[0, 20, 40, 60, 80], ylabel="AUC", sig="*"),
            "bar_bot": dict(label="AA", means=(0.35, 1.48), sems=(0.09, 0.19), ylim=(-0.5, 4.0), yticks=[0, 1, 2, 3, 4], ylabel="斜率", sig="**"),
        },
        # --- Section 4: Variable sessions, Channel B ---
        {
            "banner": "通道 B 节点在交替激励会话下的响应动态",
            "sch_label": "AB",
            "is_variable": True,
            "is_type_b": True,
            "hm_top": dict(label="AC", n_rows=350, yticks=[100, 200, 300], dur_power=2.8, dur_max=20.0, hm_amp=0.82, hm_noise=0.64, hm_bg=0.0, hm_persist=3.2),
            "hm_bot": dict(label="AD", n_rows=330, yticks=[100, 200, 300], dur_power=1.55, dur_max=20.0, hm_amp=1.72, hm_noise=0.68, hm_bg=0.10, hm_persist=12.5),
            "tr_top": dict(
                label="AE",
                show_legend=False,
                ylim=(-0.5, 3.0),
                yticks=[0, 1, 2, 3],
                sem_m=0.10,
                sem_w=0.16,
                within_end=18.2,
                mean_fn=lambda t: np.where(t > 0, 1.92 * np.exp(-t / 3.6) * (1 - np.exp(-t / 0.35)) - 0.18 * (1 - np.exp(-t / 5.0)), 0.0),
                within_fn=lambda t: np.where(
                    t > 0,
                    1.85 * np.exp(-t / 3.1) * (1 - np.exp(-t / 0.35))
                    + 0.42 * (1 - np.exp(-t / 2.2))
                    + 1.08 * np.exp(-0.5 * ((t - 15.0) / 1.45) ** 2),
                    0.0,
                ),
            ),
            "tr_bot": dict(
                label="AF",
                show_legend=False,
                ylim=(-0.5, 3.0),
                yticks=[0, 1, 2, 3],
                sem_m=0.11,
                sem_w=0.22,
                mean_fn=lambda t: np.where(t > 0, 1.42 * np.exp(-t / 7.5) * (1 - np.exp(-t / 0.35)) + 0.92 * (1 - np.exp(-t / 2.4)), 0.0),
                within_fn=lambda t: np.where(t > 0, 1.25 * np.exp(-t / 2.8) * (1 - np.exp(-t / 0.35)) + 2.52 * (1 - np.exp(-t / 2.9)) - 0.25 * np.exp(-0.5 * ((t - 20.0) / 3.0) ** 2), 0.0),
            ),
            "sc_top": dict(label="AG", n_pts=180, x_shape=1.4, x_scale=3.8, x_max=25, slope=1.22, intercept=0.8, sc_noise=10.2, r_val=0.61, sig="***", ylim=(-20, 102), yticks=[-20, 0, 20, 40, 60, 80, 100]),
            "sc_bot": dict(label="AH", n_pts=240, x_shape=1.9, x_scale=6.8, x_max=45, slope=2.36, intercept=-0.8, sc_noise=12.5, r_val=0.84, sig="***", ylim=(-20, 102), yticks=[-20, 0, 20, 40, 60, 80, 100]),
            "bar_top": dict(label="AI", means=(4.2, 51.0), sems=(1.3, 6.2), ylim=(-5, 102), yticks=[0, 20, 40, 60, 80], ylabel="AUC", sig="***"),
            "bar_bot": dict(label="AJ", means=(1.22, 2.20), sems=(0.14, 0.16), ylim=(0, 3.5), yticks=[0, 1, 2, 3], ylabel="斜率", sig="***"),
        },
    ]


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    rng = np.random.default_rng(202612)

    # Exact target aspect ratio: 735 / 1050 = 0.700
    fig = plt.figure(figsize=(7.35, 10.50), facecolor="#FFFFFF")

    sections = build_sections()
    sec_y0s = [0.756, 0.516, 0.276, 0.036]
    sec_h = 0.232

    for idx, (sec, y0) in enumerate(zip(sections, sec_y0s)):
        # --- Full-width section header banner ---
        banner_ax = fig.add_axes([0.008, y0 + sec_h - 0.022, 0.984, 0.022])
        banner_ax.set_xlim(0, 1)
        banner_ax.set_ylim(0, 1)
        banner_ax.axis("off")
        banner_ax.add_patch(Rectangle((0, 0), 1, 1, facecolor=colors["banner_bg"], edgecolor="none"))
        banner_ax.text(
            0.50,
            0.48,
            sec["banner"],
            fontsize=8.6,
            fontweight="bold",
            color=colors["banner_fg"],
            ha="center",
            va="center",
        )

        # --- Column 1: Schematic + Protocol box ---
        sch_ax = fig.add_axes([0.008, y0 + 0.002, 0.256, sec_h - 0.028])
        _draw_schematic(
            sch_ax,
            colors=colors,
            panel_label=sec["sch_label"],
            is_variable=sec["is_variable"],
            is_type_b=sec["is_type_b"],
            rng=rng,
        )

        # Row geometry inside each section
        top_y, bot_y, row_h = y0 + 0.122, y0 + 0.020, 0.062

        # --- Column 2: Heatmaps + compact colorbars ---
        hm_top_ax = fig.add_axes([0.332, top_y, 0.092, row_h])
        cb_top_ax = fig.add_axes([0.431, top_y + 0.012, 0.010, row_h - 0.022])
        _draw_heatmap(hm_top_ax, cb_top_ax, sec["hm_top"], colors, sec["hm_top"]["label"], is_top=True, rng=rng)

        hm_bot_ax = fig.add_axes([0.332, bot_y, 0.092, row_h])
        cb_bot_ax = fig.add_axes([0.431, bot_y + 0.012, 0.010, row_h - 0.022])
        _draw_heatmap(hm_bot_ax, cb_bot_ax, sec["hm_bot"], colors, sec["hm_bot"]["label"], is_top=False, rng=rng)

        # --- Column 3: Mean & within-event time-series ---
        tr_top_ax = fig.add_axes([0.520, top_y, 0.124, row_h])
        _draw_trace(tr_top_ax, sec["tr_top"], colors, sec["tr_top"]["label"], is_top=True, show_legend=sec["tr_top"]["show_legend"], rng=rng)

        tr_bot_ax = fig.add_axes([0.520, bot_y, 0.124, row_h])
        _draw_trace(tr_bot_ax, sec["tr_bot"], colors, sec["tr_bot"]["label"], is_top=False, show_legend=sec["tr_bot"]["show_legend"], rng=rng)

        # --- Column 4: Scatter + linear fit ---
        sc_top_ax = fig.add_axes([0.718, top_y, 0.120, row_h])
        _draw_scatter(sc_top_ax, sec["sc_top"], colors, sec["sc_top"]["label"], is_top=True, rng=rng)

        sc_bot_ax = fig.add_axes([0.718, bot_y, 0.120, row_h])
        _draw_scatter(sc_bot_ax, sec["sc_bot"], colors, sec["sc_bot"]["label"], is_top=False, rng=rng)

        # --- Column 5: Paired bar plots ---
        bar_top_ax = fig.add_axes([0.916, top_y, 0.068, row_h])
        _draw_paired_bar(bar_top_ax, sec["bar_top"], colors, sec["bar_top"]["label"], rng=rng)

        bar_bot_ax = fig.add_axes([0.916, bot_y, 0.068, row_h])
        _draw_paired_bar(bar_bot_ax, sec["bar_bot"], colors, sec["bar_bot"]["label"], rng=rng)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
