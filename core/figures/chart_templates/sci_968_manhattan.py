# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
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
    """Return palette dictionary honoring NMA_FIG_* recolor env vars."""
    has_discrete = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_discrete:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) * 4
        return {
            "band_odd": pal[0],
            "band_even": pal[1],
            "sig": pal[2],
            "qq_pts": pal[2],
            "qq_line": pal[3],
            "thr": "#222222",
        }
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return {
            "band_odd": cmap(0.22),
            "band_even": cmap(0.55),
            "sig": cmap(0.88),
            "qq_pts": cmap(0.85),
            "qq_line": cmap(0.08),
            "thr": "#222222",
        }
    # Default: exact 1:1 original colors
    return {
        "band_odd": "#B4B6B9",
        "band_even": "#7CC6E8",
        "sig": "#0814D8",
        "qq_pts": "#161B7A",
        "qq_line": "#F0141C",
        "thr": "#1E1E1E",
    }


def _partition_layout():
    """22 sequential partition spans mimicking decreasing segment lengths."""
    raw_widths = np.array(
        [
            2.48, 2.30, 1.90, 1.72, 1.62, 1.56, 1.44, 1.34, 1.24, 1.22,
            1.22, 1.20, 1.04, 0.98, 0.92, 0.86, 0.82, 0.78, 0.72, 0.70,
            0.66, 0.68,
        ],
        dtype=float,
    )
    starts = np.concatenate([[0.0], np.cumsum(raw_widths[:-1])])
    ends = np.cumsum(raw_widths)
    centers = 0.5 * (starts + ends)
    return raw_widths, starts, ends, centers


def _simulate_manhattan_cloud(
    rng,
    starts,
    widths,
    base_max,
    thr_y,
    upper_tail_cap,
    n_base=19000,
    n_peaks=12,
    stray_above=0,
):
    """Generate realistic densely packed Manhattan/Miami background point cloud."""
    total_w = float(starts[-1] + widths[-1])
    x_list = []
    y_list = []
    p_list = []

    # 1) Dense carpet filling [0, ~base_max*0.72] uniformly + gentle taper above
    x_all = rng.uniform(0.0, total_w, n_base)
    part_idx = np.clip(np.searchsorted(starts, x_all, side="right") - 1, 0, len(widths) - 1)

    # Slight partition-dependent ceiling undulation like real clustered data
    part_jitter = rng.normal(0.0, 0.12, size=len(widths))
    y_fill = rng.uniform(0.0, 1.0, n_base) ** 0.96 * (base_max * 0.80) + np.clip(
        part_jitter[part_idx] * 0.45, -0.18, 0.22
    )
    # Mix in exponential tail for realistic fluff above the dense carpet
    n_tail = int(n_base * 0.36)
    x_tail = rng.uniform(0.0, total_w, n_tail)
    part_tail = np.clip(np.searchsorted(starts, x_tail, side="right") - 1, 0, len(widths) - 1)
    y_tail = base_max * 0.56 + rng.exponential(scale=0.58, size=n_tail) + part_jitter[part_tail] * 0.30
    mask_tail = y_tail < upper_tail_cap

    x_list.extend([x_all, x_tail[mask_tail]])
    y_list.extend([np.clip(y_fill, 0.0, upper_tail_cap), y_tail[mask_tail]])
    p_list.extend([part_idx, part_tail[mask_tail]])

    # 2) Subtle localized vertical mini-peaks inside various partitions
    peak_parts = rng.choice(len(widths), size=n_peaks, replace=True)
    for pp in peak_parts:
        px = starts[pp] + rng.uniform(0.12, 0.88) * widths[pp]
        m = int(rng.integers(55, 130))
        dx = rng.normal(0.0, min(0.09, widths[pp] * 0.14), size=m)
        xs = np.clip(px + dx, starts[pp], starts[pp] + widths[pp])
        peak_h = rng.uniform(base_max * 0.95, thr_y - 0.55)
        ys = np.clip(peak_h - np.abs(rng.exponential(0.85, size=m)) - np.abs(dx) * 8.0, 0.4, thr_y - 0.25)
        x_list.append(xs)
        y_list.append(ys)
        p_list.append(np.full(m, pp, dtype=int))

    # 3) A few sparse stray background points near/slightly past the threshold
    if stray_above > 0:
        sp = rng.choice([0, 3, 7, 11, 15, 18], size=stray_above, replace=True)
        sx = np.array([starts[k] + rng.uniform(0.15, 0.85) * widths[k] for k in sp])
        sy = rng.uniform(thr_y + 0.15, thr_y + 1.05, size=stray_above)
        x_list.append(sx)
        y_list.append(sy)
        p_list.append(sp)

    # 4) Occasional isolated mid-high dots between base_max and thr_y
    n_iso = 65
    ix = rng.uniform(0.0, total_w, n_iso)
    ip = np.clip(np.searchsorted(starts, ix, side="right") - 1, 0, len(widths) - 1)
    iy = rng.uniform(base_max * 0.88, thr_y - 0.12, size=n_iso)
    x_list.append(ix)
    y_list.append(iy)
    p_list.append(ip)

    xs_out = np.concatenate(x_list)
    ys_out = np.concatenate(y_list)
    ps_out = np.concatenate(p_list)
    return xs_out, ys_out, ps_out


def _draw_miami_panel(
    ax,
    xs,
    ys,
    ps,
    starts,
    widths,
    centers,
    thr_y,
    y_lim,
    y_ticks,
    sig_items,
    colors,
    inverted=False,
    show_xticks=False,
    fdr_x_pos=1.25,
    fdr_va=None,
    fdr_dy=0.0,
):
    """Draw one half (upper or inverted lower) of a Miami plot."""
    total_w = float(starts[-1] + widths[-1])
    odd_mask = (ps % 2) == 0
    even_mask = ~odd_mask

    ax.scatter(
        xs[odd_mask],
        ys[odd_mask],
        s=3.1,
        c=[colors["band_odd"]],
        linewidths=0,
        edgecolors="none",
        rasterized=True,
        zorder=1,
    )
    ax.scatter(
        xs[even_mask],
        ys[even_mask],
        s=3.1,
        c=[colors["band_even"]],
        linewidths=0,
        edgecolors="none",
        rasterized=True,
        zorder=1,
    )

    # Dashed FDR threshold line
    ax.axhline(thr_y, color=colors["thr"], linestyle=(0, (4.5, 3.0)), linewidth=0.95, zorder=2)

    # FDR = 0.05 label positioned like the original
    if fdr_va is None:
        fdr_va = "bottom" if inverted else "top"
    ax.text(
        fdr_x_pos,
        thr_y + fdr_dy,
        "FDR = 0.05",
        fontsize=8.1,
        color="#1A1A1A",
        ha="left",
        va=fdr_va,
        zorder=4,
    )

    # Highlighted significant dots and annotations
    for item in sig_items:
        part_1idx, frac, yv, label, text_dx, text_dy, ha, va, has_arrow = item
        px = starts[part_1idx - 1] + frac * widths[part_1idx - 1]
        ax.scatter(
            [px],
            [yv],
            s=22,
            c=[colors["sig"]],
            linewidths=0,
            edgecolors="none",
            zorder=5,
        )
        if label:
            tx = px + text_dx
            ty = yv + text_dy
            if has_arrow:
                ax.annotate(
                    label,
                    xy=(px, yv),
                    xytext=(tx, ty),
                    fontsize=7.9,
                    color=colors["sig"],
                    ha=ha,
                    va=va,
                    arrowprops=dict(
                        arrowstyle="-",
                        color="#222222",
                        lw=0.80,
                        shrinkA=1.2,
                        shrinkB=2.5,
                    ),
                    zorder=6,
                )
            else:
                ax.text(
                    tx,
                    ty,
                    label,
                    fontsize=7.9,
                    color=colors["sig"],
                    ha=ha,
                    va=va,
                    bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.22, alpha=0.82),
                    zorder=6,
                )

    pad_x = total_w * 0.044
    ax.set_xlim(-pad_x, total_w + pad_x)
    if inverted:
        ax.set_ylim(y_lim[1], y_lim[0])
    else:
        ax.set_ylim(y_lim[0], y_lim[1])

    ax.set_yticks(y_ticks)
    ax.set_yticklabels([f"{t:g}" for t in y_ticks], fontsize=8.4, color="#1A1A1A")
    ax.set_ylabel(r"$-\log_{10}(P)$", fontsize=9.2, color="#1A1A1A", labelpad=5)

    if show_xticks:
        ax.set_xticks(centers)
        ax.set_xticklabels([str(i) for i in range(1, 23)], fontsize=7.6, color="#1A1A1A")
        ax.tick_params(axis="x", which="both", length=3.0, width=0.70, pad=2.8, colors="#222222")
    else:
        ax.set_xticks([])
        ax.tick_params(axis="x", which="both", length=0)

    ax.tick_params(axis="y", which="both", length=3.2, width=0.70, pad=3.2, colors="#222222")
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.7)
        sp.set_color("#2A2A2A")


def _draw_qq_panel(ax, rng, lambda_val, y_ticks, y_max, tail_lift, colors, n_pts=4500):
    """Draw a calibrated QQ plot with upper-tail inflation matching the source panel."""
    # Expected quantiles from uniform ranks (dense lower body + clean upper tail)
    ranks = np.concatenate(
        [
            np.linspace(1.0, 420.0, 420),
            np.geomspace(421.0, 2.0e6, n_pts - 420),
        ]
    )
    ranks = np.sort(ranks)
    max_exp = 6.25
    exp_all = np.sort(max_exp - np.log10(ranks))
    exp_all = np.clip(exp_all, 0.0, max_exp)

    # Observed: gentle upward inflation proportional to lambda_val + smooth tail curve
    infl = (lambda_val - 1.0) * 1.15
    u = exp_all / max_exp
    obs_curve = (
        exp_all * (1.0 + infl * 0.85)
        + tail_lift * (u ** 2.65)
        + 0.35 * tail_lift * (u ** 4.4)
    )
    # Add realistic fine step jitter only in the very upper tail
    jitter = np.zeros_like(obs_curve)
    tail_mask = exp_all > 3.6
    jitter[tail_mask] = rng.normal(0.0, 0.045, size=np.sum(tail_mask)) * ((exp_all[tail_mask] - 3.5) / 2.75)
    # Slight empirical bumps in extreme tail
    extreme_idx = np.where(exp_all > 5.0)[0]
    if len(extreme_idx) > 0:
        jitter[extreme_idx] += np.linspace(0.0, 0.22, len(extreme_idx)) * rng.uniform(0.3, 1.2, len(extreme_idx))

    obs_all = np.sort(np.clip(obs_curve + jitter, 0.0, y_max * 0.965))
    # Force strictly a handful of isolated top dots like a real QQ plot
    top_n = 12
    top_exp = np.sort(rng.uniform(4.85, 6.20, size=top_n))
    top_obs = np.sort(
        np.interp(top_exp, exp_all, obs_all) + np.linspace(0.04, 0.28, top_n)
    )
    top_obs = np.clip(top_obs, 0.0, y_max * 0.955)

    body_mask = exp_all <= 4.85
    x_plot = np.concatenate([exp_all[body_mask], top_exp])
    y_plot = np.concatenate([obs_all[body_mask], top_obs])

    # Red expected diagonal line (drawn underneath)
    diag_x = np.array([-0.35, 6.65])
    ax.plot(diag_x, diag_x, color=colors["qq_line"], linewidth=1.85, zorder=2)

    # Observed QQ points
    ax.scatter(
        x_plot,
        y_plot,
        s=4.2,
        c=[colors["qq_pts"]],
        linewidths=0,
        edgecolors="none",
        rasterized=True,
        zorder=3,
    )

    ax.set_xlim(-0.28, 6.50)
    ax.set_ylim(-0.35, y_max)
    ax.set_xticks([0, 2, 4, 6])
    ax.set_xticklabels(["0", "2", "4", "6"], fontsize=8.4, color="#1A1A1A")
    ax.set_yticks(y_ticks)
    ax.set_yticklabels([f"{t:g}" for t in y_ticks], fontsize=8.4, color="#1A1A1A")
    ax.tick_params(axis="both", which="both", length=3.2, width=0.70, pad=3.2, colors="#222222")

    ax.set_xlabel(r"$-\log_{10}(P)$（期望值）", fontsize=9.0, color="#1A1A1A", labelpad=3.5)
    ax.set_ylabel(r"$-\log_{10}(P)$（观测值）", fontsize=9.0, color="#1A1A1A", labelpad=4.0)
    ax.set_title(
        rf"$\lambda_{{\mathrm{{corr}}}} = {lambda_val:.2f}$",
        fontsize=9.6,
        color="#1A1A1A",
        pad=5.5,
    )

    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.7)
        sp.set_color("#2A2A2A")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    rng = np.random.default_rng(20260968)
    widths, starts, _ends, centers = _partition_layout()

    # Exact figure aspect ratio matching 2168 x 1886 (AR = 1.150)
    fig = plt.figure(figsize=(11.5, 10.0), dpi=240, facecolor="#FFFFFF")

    # Invisible full-canvas overlay to lock bbox_inches="tight" to exact figsize AR
    ax_lock = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False, zorder=-10)
    ax_lock.set_xlim(0.0, 1.0)
    ax_lock.set_ylim(0.0, 1.0)
    ax_lock.set_xticks([])
    ax_lock.set_yticks([])
    ax_lock.scatter([0.001, 0.999], [0.001, 0.999], s=0.1, color="#FFFFFF", alpha=0.01)

    # Row specifications (desensitized generic signal/metric tags)
    # sig tuple: (part_1idx, frac, y, label, text_dx, text_dy, ha, va, has_arrow)
    rows = [
        {
            "panel": "a",
            "y_lo": 0.718,
            "up_base": 3.30,
            "up_thr": 6.50,
            "up_lim": (0.0, 8.20),
            "up_ticks": [0, 2, 4, 6],
            "up_stray": 0,
            "up_sig": [
                (7, 0.36, 6.55, "信号A1", 0.14, -0.32, "left", "top", False),
                (17, 0.72, 7.82, "信号A2", -0.35, -0.05, "right", "center", False),
                (20, 0.55, 7.18, "信号A3", -1.15, -1.05, "right", "top", True),
                (22, 0.86, 6.65, "信号A4", 0.28, -0.58, "right", "top", False),
            ],
            "lo_base": 3.90,
            "lo_thr": 6.35,
            "lo_lim": (0.0, 9.25),
            "lo_ticks": [0, 3, 6, 9],
            "lo_stray": 0,
            "lo_sig": [
                (5, 0.56, 6.52, "指标B1", 0.0, -0.58, "center", "bottom", False),
                (10, 0.82, 6.95, "指标B2", 0.0, -0.92, "center", "bottom", False),
                (12, 0.42, 8.75, "指标B3", 0.0, -0.36, "center", "bottom", False),
                (14, 0.25, 7.55, "指标B4", 0.0, -0.20, "center", "bottom", False),
                (17, 0.42, 7.92, "指标B5", 0.0, -0.36, "center", "bottom", False),
            ],
            "qq_lambda": 1.01,
            "qq_ticks": [0, 2.5, 5.0, 7.5],
            "qq_ymax": 9.10,
            "qq_lift": 1.75,
        },
        {
            "panel": "b",
            "y_lo": 0.382,
            "up_base": 3.00,
            "up_thr": 5.55,
            "up_lim": (0.0, 7.65),
            "up_ticks": [0, 2, 4, 6],
            "up_stray": 0,
            "up_sig": [
                (22, 0.96, 6.85, "信号C1", -0.15, -0.40, "right", "top", False),
            ],
            "lo_base": 4.05,
            "lo_thr": 5.40,
            "lo_lim": (0.0, 9.20),
            "lo_ticks": [0, 3, 6, 9],
            "lo_stray": 0,
            "lo_sig": [
                (1, 0.52, 8.48, "指标D1", -0.05, -0.34, "center", "bottom", False),
                (1, 0.58, 7.15, "指标D2", -0.05, -0.34, "center", "bottom", False),
                (2, 0.72, 7.05, "指标D3", 0.0, -0.34, "center", "bottom", False),
                (5, 0.58, 6.72, "指标D4", 0.0, 0.34, "center", "top", False),
                (9, 0.85, 6.78, "指标D5", -0.10, 0.34, "center", "top", False),
                (10, 0.42, 7.02, "指标D6", 0.35, 0.28, "left", "top", False),
                (14, 0.55, 6.78, "指标D7", 0.0, 0.34, "center", "top", False),
                (20, 0.82, 7.35, "指标D8", -0.25, 0.30, "right", "top", False),
                (22, 0.82, 6.52, "指标D9", -0.02, 0.34, "center", "top", False),
            ],
            "qq_lambda": 1.02,
            "qq_ticks": [0, 2, 4, 6, 8],
            "qq_ymax": 8.85,
            "qq_lift": 1.72,
        },
        {
            "panel": "c",
            "y_lo": 0.046,
            "up_base": 3.30,
            "up_thr": 5.55,
            "up_lim": (0.0, 10.25),
            "up_ticks": [0, 3, 6, 9],
            "up_stray": 3,
            "up_sig": [
                (8, 0.56, 9.68, "信号E1", -0.40, -0.22, "right", "center", True),
                (8, 0.56, 8.70, "", 0.0, 0.0, "right", "center", False),
                (10, 0.72, 8.05, "信号E2", 0.0, -0.48, "center", "top", False),
                (16, 0.65, 7.80, "信号E3", 0.0, -0.46, "center", "top", False),
            ],
            "lo_base": 4.10,
            "lo_thr": 5.45,
            "lo_lim": (0.0, 9.65),
            "lo_ticks": [0, 3, 6, 9],
            "lo_stray": 3,
            "lo_sig": [
                (1, 0.16, 7.45, "指标F1", 0.0, -0.36, "center", "bottom", False),
                (1, 0.58, 9.30, "指标F2", 0.0, -0.38, "center", "bottom", False),
                (10, 0.72, 7.22, "指标F3", 0.0, -0.36, "center", "bottom", False),
                (16, 0.75, 7.55, "指标F4", -0.36, 0.05, "right", "center", True),
                (17, 0.35, 7.12, "指标F5", 0.0, -0.34, "center", "bottom", False),
                (17, 0.45, 7.42, "指标F6", 0.45, 0.05, "left", "center", True),
            ],
            "qq_lambda": 1.06,
            "qq_ticks": [0, 2.5, 5.0, 7.5],
            "qq_ymax": 9.95,
            "qq_lift": 2.35,
        },
    ]

    miami_left = 0.048
    miami_w = 0.652
    panel_h = 0.109
    mid_gap = 0.032

    qq_left = 0.764
    qq_w = 0.222
    qq_h = 2 * panel_h + mid_gap

    for r in rows:
        y_lo = r["y_lo"]
        y_up = y_lo + panel_h + mid_gap

        # Panel letter a, b, c
        fig.text(
            0.008,
            y_up + panel_h + 0.009,
            r["panel"],
            fontsize=12.5,
            fontweight="bold",
            color="#0A0A0A",
            ha="left",
            va="bottom",
        )

        # Upper Manhattan half
        ax_up = fig.add_axes([miami_left, y_up, miami_w, panel_h])
        xu, yu, pu = _simulate_manhattan_cloud(
            rng,
            starts,
            widths,
            base_max=r["up_base"],
            thr_y=r["up_thr"],
            upper_tail_cap=r["up_thr"] - 0.12,
            n_base=26000,
            n_peaks=12,
            stray_above=r["up_stray"],
        )
        _draw_miami_panel(
            ax_up,
            xu,
            yu,
            pu,
            starts,
            widths,
            centers,
            thr_y=r["up_thr"],
            y_lim=r["up_lim"],
            y_ticks=r["up_ticks"],
            sig_items=r["up_sig"],
            colors=colors,
            inverted=False,
            show_xticks=True,
            fdr_x_pos=starts[0] + 0.45,
            fdr_va="top",
            fdr_dy=-0.16,
        )

        # Add secondary leader line for row c upper stacked dots
        if r["panel"] == "c":
            px_s = starts[7] + 0.56 * widths[7]
            ax_up.annotate(
                "",
                xy=(px_s, 8.70),
                xytext=(px_s - 0.36, 9.40),
                arrowprops=dict(arrowstyle="-", color="#222222", lw=0.75, shrinkA=1.0, shrinkB=2.4),
                zorder=4,
            )

        # Lower (inverted) Manhattan half
        ax_lo = fig.add_axes([miami_left, y_lo, miami_w, panel_h])
        xl, yl, pl = _simulate_manhattan_cloud(
            rng,
            starts,
            widths,
            base_max=r["lo_base"],
            thr_y=r["lo_thr"],
            upper_tail_cap=r["lo_thr"] - 0.12,
            n_base=26000,
            n_peaks=12,
            stray_above=r["lo_stray"],
        )
        _draw_miami_panel(
            ax_lo,
            xl,
            yl,
            pl,
            starts,
            widths,
            centers,
            thr_y=r["lo_thr"],
            y_lim=r["lo_lim"],
            y_ticks=r["lo_ticks"],
            sig_items=r["lo_sig"],
            colors=colors,
            inverted=True,
            show_xticks=False,
            fdr_x_pos=starts[0] + 0.45,
            fdr_va="bottom",
            fdr_dy=-0.16,
        )

        # Right-side QQ plot
        ax_qq = fig.add_axes([qq_left, y_lo, qq_w, qq_h])
        _draw_qq_panel(
            ax_qq,
            rng,
            lambda_val=r["qq_lambda"],
            y_ticks=r["qq_ticks"],
            y_max=r["qq_ymax"],
            tail_lift=r["qq_lift"],
            colors=colors,
        )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
