import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _smooth(y: np.ndarray, win: int) -> np.ndarray:
    if win <= 1:
        return y.copy()
    k = np.hanning(win + 2)[1:-1]
    k /= k.sum()
    pad = win // 2
    yp = np.pad(y, pad, mode="edge")
    out = np.convolve(yp, k, mode="valid")
    return out[: len(y)]


def _interp_series(x: np.ndarray, pts: list[tuple[float, float]]) -> np.ndarray:
    px = np.array([p[0] for p in pts], dtype=float)
    py = np.array([p[1] for p in pts], dtype=float)
    return np.interp(x, px, py)


def _ou_noise(rng: np.random.Generator, n: int, phi: float, sigma: float) -> np.ndarray:
    out = np.zeros(n, dtype=float)
    scale = sigma * np.sqrt(max(1e-6, 1.0 - phi * phi))
    for i in range(1, n):
        out[i] = phi * out[i - 1] + rng.normal(0.0, scale)
    return out


def _resolve_colors() -> dict[str, str]:
    orig = {
        "band_light": "#E6E6E6",
        "band_dark": "#B3B3B3",
        "a_raw": "#3DD3F8",
        "a_smooth": "#6666CC",
        "b_red": "#FF0000",
        "c_raw": "#33CC33",
        "c_dark": "#006633",
        "d_raw": "#99AEF8",
        "d_smooth": "#0000FF",
        "d_mag": "#FF00FF",
        "e_blue": "#003399",
        "e_black": "#000000",
        "f_orange": "#FF6633",
        "g_purple": "#9900FF",
    }
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if pal_env or cust_env or cmap_env:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            pal = (pal * 3)[:10]
        if cmap_env:
            cm = plt.get_cmap(cmap_env)
            c_raw_a = matplotlib.colors.to_hex(cm(0.75))
            c_raw_d = matplotlib.colors.to_hex(cm(0.65))
        else:
            c_raw_a = pal[4 % len(pal)]
            c_raw_d = pal[5 % len(pal)]
        # Tint bands gently so theme switch is clearly visible while preserving contrast
        b_light = matplotlib.colors.to_hex(
            0.84 * np.array([1.0, 1.0, 1.0]) + 0.16 * np.array(matplotlib.colors.to_rgb(pal[0]))
        )
        b_dark = matplotlib.colors.to_hex(
            0.58 * np.array([1.0, 1.0, 1.0]) + 0.42 * np.array(matplotlib.colors.to_rgb(pal[1 % len(pal)]))
        )
        return {
            "band_light": b_light,
            "band_dark": b_dark,
            "a_raw": c_raw_a,
            "a_smooth": pal[0],
            "b_red": pal[1 % len(pal)],
            "c_raw": pal[2 % len(pal)],
            "c_dark": pal[3 % len(pal)],
            "d_raw": c_raw_d,
            "d_smooth": pal[0],
            "d_mag": pal[4 % len(pal)],
            "e_blue": pal[1 % len(pal)],
            "e_black": pal[5 % len(pal)],
            "f_orange": pal[6 % len(pal)],
            "g_purple": pal[7 % len(pal)],
        }
    return orig


def _style_clean_spine(ax, side: str, offset_pts: float = 0.0) -> None:
    ax.set_facecolor("none")
    for sname in ("top", "bottom", "left", "right"):
        ax.spines[sname].set_visible(sname == side)
    ax.spines[side].set_linewidth(0.8)
    ax.spines[side].set_color("#111111")
    if offset_pts != 0.0:
        ax.spines[side].set_position(("outward", offset_pts))
    ax.set_xticks([])
    ax.tick_params(
        axis="y",
        which="both",
        left=(side == "left"),
        right=(side == "right"),
        labelleft=(side == "left"),
        labelright=(side == "right"),
        length=4.5,
        width=0.75,
        direction="out",
        pad=4,
        labelsize=8.2,
        colors="#111111",
    )


def _add_bands(ax, colors: dict[str, str]) -> None:
    ax.axvspan(12900, 14720, facecolor=colors["band_light"], edgecolor="none", zorder=0)
    ax.axvspan(13110, 13320, facecolor=colors["band_dark"], edgecolor="none", zorder=1)
    ax.axvspan(13955, 14090, facecolor=colors["band_dark"], edgecolor="none", zorder=1)


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    rng = np.random.default_rng(411)

    fig = plt.figure(figsize=(8.26, 10.0), facecolor="#FFFFFF")

    # Shared horizontal bounds in figure coordinates so every gray band aligns seamlessly
    x_left = 0.169
    x_width = 0.637
    xlim = (12000.0, 16000.0)

    # Full-height background axis solely for continuous vertical shaded bands + bottom x-axis
    ax_bg = fig.add_axes([x_left, 0.056, x_width, 0.908], zorder=0)
    ax_bg.set_xlim(*xlim)
    ax_bg.set_ylim(0, 1)
    ax_bg.set_facecolor("none")
    _add_bands(ax_bg, colors)
    for sp in ("top", "left", "right"):
        ax_bg.spines[sp].set_visible(False)
    ax_bg.spines["bottom"].set_linewidth(0.8)
    ax_bg.spines["bottom"].set_color("#111111")
    ax_bg.set_yticks([])
    ax_bg.set_xticks([12000, 13000, 14000, 15000, 16000])
    ax_bg.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{int(round(v)):,}"))
    ax_bg.tick_params(axis="x", length=5.0, width=0.8, pad=5, labelsize=8.6, colors="#111111")
    ax_bg.set_xlabel("时间（基准年 b2k）", fontsize=10.2, labelpad=6, color="#111111")

    # Top phase annotations aligned with exact sub-intervals (compact codes avoid narrow-band overlap)
    phases = [
        (12450, "阶段 S1"),
        (12965, "I1-a"),
        (13215, "I1-b"),
        (13640, "I1-c"),
        (14022, "I1-d"),
        (14405, "I1-e"),
        (15360, "阶段 H1"),
    ]
    for px, plabel in phases:
        ax_bg.text(
            px,
            1.012,
            plabel,
            ha="center",
            va="bottom",
            fontsize=8.3,
            color="#111111",
            clip_on=False,
        )

    # ------------------------------------------------------------------
    # Panel a: Reference δ18O (left spine, -48 to -32)
    # ------------------------------------------------------------------
    ax_a = fig.add_axes([x_left, 0.794, x_width, 0.170], zorder=2)
    ax_a.set_xlim(*xlim)
    ax_a.set_ylim(-48.0, -32.0)
    _style_clean_spine(ax_a, "left")
    ax_a.set_yticks([-48, -44, -40, -36, -32])
    ax_a.set_ylabel("参考序列 $\\delta^{18}\\mathrm{O}$ (‰)", fontsize=9.8, labelpad=7, color="#111111")

    xa = np.linspace(12185, 15685, 860)
    a_base = _interp_series(
        xa,
        [
            (12185, -40.4), (12400, -40.8), (12600, -41.3), (12700, -41.5),
            (12850, -39.6), (12960, -38.4), (13060, -39.8), (13190, -40.7),
            (13320, -38.9), (13450, -38.0), (13620, -38.1), (13730, -39.6),
            (13900, -38.3), (14050, -40.4), (14150, -38.0), (14380, -37.2),
            (14550, -36.2), (14640, -36.7), (14715, -41.8), (14920, -42.1),
            (15150, -41.0), (15320, -42.4), (15520, -42.9), (15685, -42.2),
        ],
    )
    a_raw = a_base + _ou_noise(rng, len(xa), 0.25, 1.55) + rng.normal(0.0, 1.35, len(xa))
    a_raw += np.where(rng.random(len(xa)) < 0.04, rng.normal(0.0, 2.2, len(xa)), 0.0)
    a_sm = _smooth(a_raw, 25)
    # Trim smoothed ends gently to mimic running filter
    ax_a.plot(xa, a_raw, color=colors["a_raw"], lw=0.45, alpha=0.92, zorder=3)
    ax_a.plot(xa[10:-10], a_sm[10:-10], color=colors["a_smooth"], lw=2.0, zorder=4)
    ax_a.text(12110, -33.2, "a", fontsize=12.5, fontweight="bold", ha="left", va="center", color="#111111")

    # ------------------------------------------------------------------
    # Panel b: Regional Index CCaT (right spine, 20 to 30)
    # ------------------------------------------------------------------
    ax_b = fig.add_axes([x_left, 0.681, x_width, 0.174], zorder=3)
    ax_b.set_xlim(*xlim)
    ax_b.set_ylim(20.0, 30.0)
    _style_clean_spine(ax_b, "right", offset_pts=6.0)
    ax_b.set_yticks([20, 22, 24, 26, 28, 30])

    xb = np.linspace(12855, 14730, 920)
    b_env = _interp_series(
        xb,
        [
            (12855, 22.8), (12900, 26.2), (13020, 27.6), (13140, 26.8),
            (13220, 25.0), (13310, 26.8), (13480, 28.4), (13580, 27.2),
            (13625, 24.1), (13680, 27.7), (13880, 28.0), (13990, 27.2),
            (14045, 24.4), (14115, 28.5), (14350, 28.8), (14580, 28.9),
            (14665, 28.2), (14710, 25.8), (14730, 23.0),
        ],
    )
    b_var = _interp_series(
        xb,
        [
            (12855, 2.2), (13000, 1.45), (13250, 1.65), (13500, 0.85),
            (13620, 1.55), (13850, 0.90), (14040, 1.65), (14180, 0.50),
            (14620, 0.48), (14730, 1.05),
        ],
    )
    b_y = b_env + rng.normal(0.0, 1.0, len(xb)) * b_var * 0.72 + _ou_noise(rng, len(xb), 0.45, 1.0) * b_var * 0.5
    # Emphasize downward spikes characteristic of CCaT
    down_spikes = np.where(rng.random(len(xb)) < 0.08, -np.abs(rng.normal(0.0, 1.0, len(xb))) * b_var * 1.15, 0.0)
    b_y = np.clip(b_y + down_spikes, 20.4, 29.8)
    b_mean = _smooth(b_y, 17)
    ax_b.plot(xb, b_y, color=colors["b_red"], lw=0.45, alpha=0.92, zorder=3)
    ax_b.plot(xb[6:-6], b_mean[6:-6], color=colors["b_red"], lw=1.25, zorder=4)
    ax_b.text(12110, 28.2, "b", fontsize=12.5, fontweight="bold", ha="left", va="center", color="#111111")

    # Right-side interpretative label & double-headed arrow beside panel b
    ax_b.text(
        1.095, 1.05, "强驱动状态\n低溶氧水平",
        transform=ax_b.transAxes, ha="center", va="bottom",
        fontsize=7.3, linespacing=1.25, color="#111111", clip_on=False,
    )
    ax_b.text(
        1.095, -0.05, "弱驱动状态\n高溶氧水平",
        transform=ax_b.transAxes, ha="center", va="top",
        fontsize=7.3, linespacing=1.25, color="#111111", clip_on=False,
    )
    ax_b.annotate(
        "",
        xy=(1.125, 0.99),
        xytext=(1.125, 0.01),
        xycoords="axes fraction",
        textcoords="axes fraction",
        arrowprops=dict(arrowstyle="<->", lw=1.0, color="#111111"),
        annotation_clip=False,
    )
    ax_b.text(
        1.088, 0.50, "区域综合指数",
        transform=ax_b.transAxes, ha="center", va="center",
        rotation=-90, fontsize=9.0, color="#111111", clip_on=False,
    )

    # ------------------------------------------------------------------
    # Panel c: Dual left y-axes (inner green 0-25, outer dark green -27 to -23)
    # ------------------------------------------------------------------
    ax_c = fig.add_axes([x_left, 0.581, x_width, 0.174], zorder=4)
    ax_c.set_xlim(*xlim)
    ax_c.set_ylim(0.0, 25.0)
    _style_clean_spine(ax_c, "left")
    ax_c.set_yticks([0, 5, 10, 15, 20, 25])
    # Two-color inner y-label
    ax_c.text(-0.088, 0.36, "区域指标", transform=ax_c.transAxes, rotation=90,
              ha="center", va="center", fontsize=8.4, color="#111111", clip_on=False)
    ax_c.text(-0.088, 0.66, "组分 A", transform=ax_c.transAxes, rotation=90,
              ha="center", va="center", fontsize=8.4, color=colors["c_raw"], clip_on=False)

    xc = np.linspace(12150, 15900, 900)
    c_env = _interp_series(
        xc,
        [
            (12150, 9.2), (12650, 8.6), (12850, 10.2), (13020, 13.0),
            (13280, 15.8), (13450, 18.2), (13660, 13.2), (13850, 15.2),
            (14020, 12.8), (14180, 17.6), (14480, 14.5), (14640, 12.5),
            (14710, 2.8), (15150, 2.6), (15600, 3.0), (15900, 2.4),
        ],
    )
    c_noise_scale = _interp_series(
        xc,
        [
            (12150, 1.15), (12780, 1.05), (12920, 2.45), (13480, 3.15),
            (14150, 2.80), (14580, 1.65), (14710, 0.65), (15900, 0.55),
        ],
    )
    c_y = c_env + _ou_noise(rng, len(xc), 0.35, 1.0) * c_noise_scale + rng.normal(0.0, 0.65, len(xc)) * c_noise_scale
    # Add occasional sharp positive peaks in the GI-1 interval
    c_spikes = np.where((xc > 12950) & (xc < 14550) & (rng.random(len(xc)) < 0.06),
                        np.abs(rng.normal(0.0, 3.6, len(xc))), 0.0)
    c_y = np.clip(c_y + c_spikes, 0.6, 24.8)
    # Keep post-14,720 section slightly smoother
    mask_hs = xc >= 14715
    c_y[mask_hs] = _smooth(c_y[mask_hs], 7)
    ax_c.plot(xc, c_y, color=colors["c_raw"], lw=0.6, zorder=3)

    # Secondary outer-left axis for dark green marker series
    ax_c2 = fig.add_axes([x_left, 0.581, x_width, 0.174], zorder=5)
    ax_c2.set_xlim(*xlim)
    ax_c2.set_ylim(-27.0, -23.0)
    _style_clean_spine(ax_c2, "left", offset_pts=50.0)
    ax_c2.set_yticks([-27, -26, -25, -24, -23])
    ax_c2.text(-0.242, 0.34, "区域指标", transform=ax_c2.transAxes, rotation=90,
               ha="center", va="center", fontsize=8.8, color="#111111", clip_on=False)
    ax_c2.text(-0.242, 0.68, "$\\delta^{13}\\mathrm{C}_{31}$ (‰)", transform=ax_c2.transAxes, rotation=90,
               ha="center", va="center", fontsize=8.8, color=colors["c_dark"], clip_on=False)

    c_pts = [
        (12180, -26.32), (12650, -26.00), (12870, -25.30), (13020, -25.00),
        (13200, -24.85), (13490, -24.15), (13660, -25.10), (13930, -24.70),
        (14160, -23.62), (14600, -24.58), (14690, -25.32), (15990, -24.95),
    ]
    cx2 = np.array([p[0] for p in c_pts])
    cy2 = np.array([p[1] for p in c_pts])
    cerr = np.full_like(cy2, 0.16)
    ax_c2.errorbar(cx2, cy2, yerr=cerr, fmt="none", ecolor=colors["c_dark"], elinewidth=0.55, alpha=0.45, zorder=4)
    ax_c2.plot(cx2, cy2, color=colors["c_dark"], lw=2.0, marker="o", markersize=3.8, zorder=5)
    ax_c2.text(12110, -24.35, "c", fontsize=12.5, fontweight="bold", ha="left", va="center", color="#111111")

    # ------------------------------------------------------------------
    # Panel d: Dual right y-axes (inner SST 24-28, outer inverted δD -50 to -10)
    # ------------------------------------------------------------------
    ax_d = fig.add_axes([x_left, 0.392, x_width, 0.232], zorder=6)
    ax_d.set_xlim(*xlim)
    ax_d.set_ylim(24.0, 28.0)
    _style_clean_spine(ax_d, "right", offset_pts=6.0)
    ax_d.set_yticks([24, 25, 26, 27, 28])

    xd = np.linspace(12855, 15360, 640)
    d_env = _interp_series(
        xd,
        [
            (12855, 26.6), (12940, 27.1), (13040, 27.4), (13140, 27.1),
            (13220, 26.7), (13350, 27.0), (13500, 27.2), (13620, 26.9),
            (13750, 27.2), (13900, 26.6), (14020, 26.8), (14180, 27.0),
            (14450, 26.9), (14560, 27.45), (14660, 26.7), (14730, 25.55),
            (14920, 25.40), (15120, 25.52), (15360, 25.30),
        ],
    )
    d_raw = d_env + _ou_noise(rng, len(xd), 0.30, 0.42) + rng.normal(0.0, 0.28, len(xd))
    # Slight drop spikes near the tail past 14,750
    d_raw += np.where((xd > 14750) & (rng.random(len(xd)) < 0.14), -np.abs(rng.normal(0.0, 0.55, len(xd))), 0.0)
    d_raw = np.clip(d_raw, 24.15, 27.95)
    d_sm = _smooth(d_raw, 15)
    ax_d.plot(xd, d_raw, color=colors["d_raw"], lw=0.48, alpha=0.92, zorder=3)
    # Match the smoothed curve terminating around 15,120
    sm_mask = (xd >= 12855) & (xd <= 15125)
    ax_d.plot(xd[sm_mask], d_sm[sm_mask], color=colors["d_smooth"], lw=1.95, zorder=4)

    d_lbl_color = colors["d_smooth"] if colors["d_raw"] == "#99AEF8" else colors["d_raw"]
    ax_d.text(1.095, 0.62, "表层特征", transform=ax_d.transAxes, rotation=-90,
              ha="center", va="center", fontsize=8.6, color="#111111", clip_on=False)
    ax_d.text(1.095, 0.34, "表温 (°C)", transform=ax_d.transAxes, rotation=-90,
              ha="center", va="center", fontsize=8.6, color=d_lbl_color, clip_on=False)

    # Outer right inverted axis for magenta δD
    ax_d2 = fig.add_axes([x_left, 0.392, x_width, 0.232], zorder=7)
    ax_d2.set_xlim(*xlim)
    ax_d2.set_ylim(-10.0, -50.0)  # Inverted: -50 at top, -10 at bottom
    _style_clean_spine(ax_d2, "right", offset_pts=62.0)
    ax_d2.set_yticks([-50, -40, -30, -20, -10])
    ax_d2.text(1.258, 0.63, "区域特征", transform=ax_d2.transAxes, rotation=-90,
               ha="center", va="center", fontsize=8.8, color="#111111", clip_on=False)
    ax_d2.text(1.258, 0.36, "$\\delta\\mathrm{D}$ (‰)", transform=ax_d2.transAxes, rotation=-90,
               ha="center", va="center", fontsize=8.8, color=colors["d_mag"], clip_on=False)

    d_pts = [
        (12180, -39.5), (12650, -38.4), (12870, -38.5), (13020, -44.6),
        (13200, -39.0), (13490, -42.1), (13660, -32.2), (13940, -30.9),
        (14160, -40.1), (14600, -38.6), (14690, -29.0), (15990, -36.5),
    ]
    dx2 = np.array([p[0] for p in d_pts])
    dy2 = np.array([p[1] for p in d_pts])
    derr = np.full_like(dy2, 2.1)
    ax_d2.errorbar(dx2, dy2, yerr=derr, fmt="none", ecolor=colors["d_mag"], elinewidth=0.55, alpha=0.45, zorder=4)
    ax_d2.plot(dx2, dy2, color=colors["d_mag"], lw=1.45, marker="o", markersize=3.8, zorder=5)
    ax_d2.text(12110, -43.0, "d", fontsize=12.5, fontweight="bold", ha="left", va="center", color="#111111")

    # ------------------------------------------------------------------
    # Panel e: Two station δ18O curves (left inverted spine, -10 top to -4 bottom)
    # ------------------------------------------------------------------
    ax_e = fig.add_axes([x_left, 0.316, x_width, 0.175], zorder=5)
    ax_e.set_xlim(*xlim)
    ax_e.set_ylim(-4.0, -10.0)  # Inverted
    _style_clean_spine(ax_e, "left")
    ax_e.set_yticks([-10, -8, -6, -4])
    ax_e.text(-0.145, 0.50, "观测站 1", transform=ax_e.transAxes, rotation=90,
              ha="center", va="center", fontsize=8.8, color="#111111", clip_on=False)
    ax_e.text(-0.114, 0.50, "观测站 2", transform=ax_e.transAxes, rotation=90,
              ha="center", va="center", fontsize=8.8, color=colors["e_blue"], clip_on=False)
    ax_e.text(-0.083, 0.50, "$\\delta^{18}\\mathrm{O}$ (‰)", transform=ax_e.transAxes, rotation=90,
              ha="center", va="center", fontsize=8.8, color="#111111", clip_on=False)

    # Dark blue series (station 2)
    xe1 = np.linspace(12265, 13410, 230)
    e1_b = _interp_series(
        xe1,
        [
            (12265, -8.8), (12310, -6.1), (12420, -4.8), (12560, -5.2),
            (12710, -4.6), (12780, -4.1), (12850, -7.2), (12960, -9.0),
            (13060, -7.8), (13200, -7.1), (13320, -6.9), (13410, -6.3),
        ],
    )
    e1_b += _ou_noise(rng, len(xe1), 0.35, 0.55) + rng.normal(0.0, 0.25, len(xe1))
    e1_b = np.clip(e1_b, -9.15, -3.95)
    # Sparse segment connecting through GI1-c / GI-1e
    xe2 = np.array([
        13460, 13530, 13580, 13650, 13720, 13780, 13840, 13920,
        14020, 14080, 14180, 14250, 14310, 14360, 14410, 14455,
    ])
    e2_b = np.array([
        -6.3, -7.3, -8.1, -6.3, -6.2, -6.9, -6.8, -7.5,
        -6.8, -6.1, -6.6, -6.1, -8.7, -8.6, -8.8, -8.9,
    ])
    xe3 = np.linspace(14460, 15155, 135)
    e3_b = _interp_series(
        xe3,
        [
            (14460, -4.05), (14520, -6.0), (14620, -5.8), (14750, -6.1),
            (14880, -5.5), (14980, -4.8), (15155, -4.6),
        ],
    )
    e3_b += _ou_noise(rng, len(xe3), 0.25, 0.42) + rng.normal(0.0, 0.22, len(xe3))
    e3_b = np.clip(e3_b, -7.0, -3.98)
    xe_all = np.concatenate([xe1, xe2, xe3])
    eb_all = np.concatenate([e1_b, e2_b, e3_b])
    ax_e.plot(xe_all, eb_all, color=colors["e_blue"], lw=1.18, zorder=4)

    # Black series (station 1)
    xek = np.linspace(12240, 15270, 420)
    ek_b = _interp_series(
        xek,
        [
            (12240, -5.5), (12450, -5.3), (12620, -5.8), (12820, -6.7),
            (12960, -7.4), (13040, -8.2), (13140, -7.0), (13280, -6.6),
            (13450, -7.5), (13680, -7.3), (13920, -6.9), (14080, -6.8),
            (14250, -7.3), (14480, -7.1), (14760, -6.5), (15050, -5.9),
            (15270, -5.7),
        ],
    )
    ek_noise_sc = _interp_series(
        xek,
        [(12240, 0.16), (12780, 0.18), (12920, 0.55), (13350, 0.60), (13450, 0.10), (14700, 0.14), (15270, 0.16)],
    )
    ek_y = ek_b + _ou_noise(rng, len(xek), 0.30, 1.0) * ek_noise_sc
    ax_e.plot(xek, ek_y, color=colors["e_black"], lw=1.22, zorder=3)
    ax_e.text(12110, -9.2, "e", fontsize=12.5, fontweight="bold", ha="left", va="center", color="#111111")

    # ------------------------------------------------------------------
    # Panel f: Monitoring site S-ratio (right inverted spine, 0.92 top to 1.00 bottom)
    # ------------------------------------------------------------------
    ax_f = fig.add_axes([x_left, 0.177, x_width, 0.174], zorder=4)
    ax_f.set_xlim(*xlim)
    ax_f.set_ylim(1.00, 0.92)  # Inverted
    _style_clean_spine(ax_f, "right", offset_pts=6.0)
    ax_f.set_yticks([0.92, 0.94, 0.96, 0.98, 1.00])
    ax_f.text(1.095, 0.50, "监测点比值指标", transform=ax_f.transAxes, rotation=-90,
              ha="center", va="center", fontsize=9.2, color="#111111", clip_on=False)

    xf = np.linspace(12130, 15475, 480)
    f_base = _interp_series(
        xf,
        [
            (12130, 0.980), (12350, 0.976), (12540, 0.966), (12760, 0.974),
            (12860, 0.954), (12910, 0.938), (12980, 0.956), (13120, 0.931),
            (13220, 0.945), (13360, 0.930), (13540, 0.933), (13750, 0.940),
            (13950, 0.948), (14070, 0.954), (14190, 0.978), (14360, 0.954),
            (14580, 0.962), (14720, 0.974), (14880, 0.981), (15150, 0.979),
            (15475, 0.980),
        ],
    )
    f_y = f_base + _ou_noise(rng, len(xf), 0.35, 0.0042) + rng.normal(0.0, 0.0022, len(xf))
    f_y = np.clip(f_y, 0.924, 0.987)
    ax_f.plot(xf, f_y, color=colors["f_orange"], lw=1.22, zorder=4)
    ax_f.text(12110, 0.954, "f", fontsize=12.5, fontweight="bold", ha="left", va="center", color="#111111")

    # ------------------------------------------------------------------
    # Panel g: Station 3 δ18O (left inverted spine, -9 top to -5 bottom)
    # ------------------------------------------------------------------
    ax_g = fig.add_axes([x_left, 0.056, x_width, 0.172], zorder=5)
    ax_g.set_xlim(*xlim)
    ax_g.set_ylim(-5.0, -9.0)  # Inverted
    _style_clean_spine(ax_g, "left")
    ax_g.set_yticks([-9, -8, -7, -6, -5])
    ax_g.set_ylabel("观测站 3 $\\delta^{18}\\mathrm{O}$ (‰)", fontsize=9.8, labelpad=7, color="#111111")

    xg = np.linspace(12295, 15820, 620)
    g_base = _interp_series(
        xg,
        [
            (12295, -6.2), (12390, -7.15), (12465, -6.1), (12560, -6.75),
            (12720, -7.3), (12860, -8.0), (12975, -8.62), (13140, -7.85),
            (13240, -7.95), (13340, -8.45), (13560, -8.25), (13780, -8.20),
            (13940, -7.95), (14090, -7.25), (14220, -7.85), (14360, -8.12),
            (14500, -7.50), (14680, -6.65), (14820, -6.05), (15050, -5.70),
            (15240, -5.95), (15460, -5.85), (15600, -6.30), (15710, -5.25),
            (15820, -5.65),
        ],
    )
    g_y = g_base + _ou_noise(rng, len(xg), 0.35, 0.17) + rng.normal(0.0, 0.10, len(xg))
    g_y = np.clip(g_y, -8.78, -5.08)
    ax_g.plot(xg, g_y, color=colors["g_purple"], lw=1.28, zorder=4)
    ax_g.text(12110, -8.2, "g", fontsize=12.5, fontweight="bold", ha="left", va="center", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
