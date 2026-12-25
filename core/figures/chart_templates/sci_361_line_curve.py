# -*- coding: utf-8 -*-
"""1:1 复刻 d00361: 中新世地质年代双轴氧碳同位素时序曲线 (Sci Adv 风格)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _lighten(color_hex: str, amount: float = 0.68) -> str:
    rgb = np.array(mcolors.to_rgb(color_hex))
    white = np.ones(3)
    return mcolors.to_hex(rgb * (1.0 - amount) + white * amount)


def _get_colors():
    use_recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if use_recolor:
        pal = get_palette("auto")
        # Ensure enough distinct entries
        while len(pal) < 8:
            pal = list(pal) + list(pal)
        return {
            "epoch_bg": _lighten(pal[4], 0.45),
            "stage_bg": _lighten(pal[4], 0.65),
            "mcie_bg": _lighten(pal[0], 0.62),
            "mmct_bg": _lighten(pal[1], 0.62),
            "mco_bg": _lighten(pal[2], 0.72),
            "vbar_bg": pal[5],
            "c13_line": pal[0],
            "o18_line": pal[3],
            "arrow_green": pal[2],
            "arrow_green_edge": "#1F2933",
            "arrow_red": pal[6],
            "msr_text": pal[2],
            "bottom_text": pal[3],
        }
    return {
        "epoch_bg": "#F6EC65",
        "stage_bg": "#FFE799",
        "mcie_bg": "#FEC1B1",
        "mmct_bg": "#BDD7EE",
        "mco_bg": "#FFF3CD",
        "vbar_bg": "#FFD966",
        "c13_line": "#C00207",
        "o18_line": "#182E4F",
        "arrow_green": "#528335",
        "arrow_green_edge": "#2F4E1E",
        "arrow_red": "#FE0100",
        "msr_text": "#2E5E1E",
        "bottom_text": "#1B5E90",
    }


def _generate_isotopes(seed: int = 20260361):
    """合成高分辨率中新世 δ13Cb 与 δ18Ob 时序序列 (12.5–20.0 Ma)."""
    rng = np.random.default_rng(seed)
    x = np.arange(12.5, 20.0001, 0.0035)
    n = len(x)

    # ---------- δ13Cb (‰) ----------
    c13_nodes = [
        (12.50, 0.72), (12.75, 0.68), (13.00, 0.66), (13.20, 0.80),
        (13.40, 0.96), (13.55, 1.05), (13.64, 0.96), (13.73, 1.48),
        (13.80, 1.38), (13.88, 1.00), (13.97, 1.18), (14.05, 1.38),
        (14.16, 1.12), (14.32, 1.35), (14.52, 1.50), (14.70, 1.35),
        (14.82, 1.18), (14.95, 1.30), (15.10, 1.18), (15.22, 1.36),
        (15.38, 1.52), (15.55, 1.38), (15.70, 1.50), (15.86, 1.54),
        (16.02, 1.38), (16.14, 1.44), (16.30, 1.24), (16.45, 1.14),
        (16.58, 1.22), (16.69, 0.85), (16.82, 0.72), (17.00, 0.86),
        (17.25, 0.74), (17.50, 0.60), (17.70, 0.42), (17.95, 0.56),
        (18.25, 0.48), (18.55, 0.55), (18.80, 0.52), (19.05, 0.72),
        (19.32, 0.84), (19.50, 0.78), (19.65, 0.52), (19.82, 0.78),
        (20.00, 0.56),
    ]
    cx, cy = zip(*c13_nodes)
    c13_base = np.interp(x, cx, cy)

    # Orbital multi-frequency pacing + AR(1) + high-freq spikes
    orbital = (
        0.065 * np.sin(2 * np.pi * (x - 12.5) / 0.405 + 0.3)
        + 0.055 * np.sin(2 * np.pi * (x - 12.5) / 0.105 + 1.1)
        + 0.045 * np.sin(2 * np.pi * (x - 12.5) / 0.041 + 0.7)
        + 0.030 * np.sin(2 * np.pi * (x - 12.5) / 0.023 + 2.0)
    )
    ar_c = np.zeros(n)
    white_c = rng.normal(0.0, 1.0, n)
    for i in range(1, n):
        ar_c[i] = 0.58 * ar_c[i - 1] + 0.81 * white_c[i]
    # Envelope: higher variance during MCIE (13.6–16.6 Ma)
    mcie_env = 0.115 + 0.072 * np.exp(-((x - 14.9) / 1.45) ** 2)
    c13 = c13_base + orbital + ar_c * mcie_env

    # Characteristic sharp dips/peaks matching visual cues in reference
    c13 -= 0.36 * np.exp(-((x - 17.64) / 0.020) ** 2)
    c13 -= 0.30 * np.exp(-((x - 19.67) / 0.022) ** 2)
    c13 += 0.25 * np.exp(-((x - 13.72) / 0.040) ** 2)
    c13 += 0.20 * np.exp(-((x - 15.86) / 0.045) ** 2)
    c13 = np.clip(c13, 0.01, 1.84)

    # ---------- δ18Ob (‰, inverted axis in plot) ----------
    o18_nodes = [
        (12.50, 2.18), (12.82, 2.30), (13.05, 2.12), (13.30, 1.98),
        (13.55, 2.02), (13.78, 2.10), (13.84, 1.96), (13.89, 1.62),
        (13.98, 1.54), (14.20, 1.58), (14.48, 1.45), (14.70, 1.42),
        (14.95, 1.38), (15.20, 1.32), (15.45, 1.42), (15.68, 1.46),
        (15.90, 1.35), (16.15, 1.30), (16.40, 1.24), (16.70, 1.20),
        (16.92, 1.26), (17.00, 1.62), (17.25, 1.56), (17.55, 1.54),
        (17.90, 1.58), (18.25, 1.54), (18.60, 1.58), (18.95, 1.60),
        (19.25, 1.72), (19.45, 1.88), (19.68, 1.64), (19.90, 1.74),
        (20.00, 1.68),
    ]
    ox, oy = zip(*o18_nodes)
    o18_base = np.interp(x, ox, oy)

    orbital_o = (
        0.075 * np.sin(2 * np.pi * (x - 12.5) / 0.100 + 0.8)
        + 0.085 * np.sin(2 * np.pi * (x - 12.5) / 0.041 + 1.4)
        + 0.055 * np.sin(2 * np.pi * (x - 12.5) / 0.023 + 0.2)
    )
    ar_o = np.zeros(n)
    white_o = rng.normal(0.0, 1.0, n)
    for i in range(1, n):
        ar_o[i] = 0.50 * ar_o[i - 1] + 0.86 * white_o[i]
    # Larger high-freq variability inside MMCT/MCO (13.9–16.0 Ma)
    o_env = 0.170 + 0.095 * np.exp(-((x - 14.9) / 1.15) ** 2)
    o18 = o18_base + orbital_o + ar_o * o_env

    # Iconic warm spike at ~15.58 Ma and heavy spike at ~19.42 Ma
    o18 -= 0.78 * np.exp(-((x - 15.58) / 0.016) ** 2)
    o18 -= 0.42 * np.exp(-((x - 15.20) / 0.018) ** 2)
    o18 -= 0.36 * np.exp(-((x - 14.84) / 0.018) ** 2)
    o18 += 0.65 * np.exp(-((x - 19.42) / 0.018) ** 2)
    o18 = np.clip(o18, 0.42, 2.75)

    return x, c13, o18


def _double_arrow_poly(x0, x1, y_center, half_h, head_w, head_h):
    """生成水平双向箭头顶点 (data coords)."""
    return [
        (x0, y_center),
        (x0 + head_w, y_center + head_h),
        (x0 + head_w, y_center + half_h),
        (x1 - head_w, y_center + half_h),
        (x1 - head_w, y_center + head_h),
        (x1, y_center),
        (x1 - head_w, y_center - head_h),
        (x1 - head_w, y_center - half_h),
        (x0 + head_w, y_center - half_h),
        (x0 + head_w, y_center - head_h),
    ]


def _up_arrow_poly(x_center, y_bot, y_top, shaft_hw, head_hw, head_len):
    """生成垂直向上箭头顶点 (data coords)."""
    y_neck = y_top - head_len
    return [
        (x_center - shaft_hw, y_bot),
        (x_center + shaft_hw, y_bot),
        (x_center + shaft_hw, y_neck),
        (x_center + head_hw, y_neck),
        (x_center, y_top),
        (x_center - head_hw, y_neck),
        (x_center - shaft_hw, y_neck),
    ]


def make_figure(out_png: Path):
    col = _get_colors()
    x, c13, o18 = _generate_isotopes()

    # Exact aspect ratio matching reference (1534 x 1508, ar = 1.0172)
    fig_w, fig_h = 8.0, 7.86
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")
    # Unified canvas spanning entire figure with exact margins
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Coordinate mappers matching measured reference fractions (y=0 bottom, y=1 top)
    X_LEFT = 0.1970
    X_RIGHT = 0.9065
    X_MIN, X_MAX = 12.5, 20.0

    def mx(ma):
        return X_LEFT + (ma - X_MIN) / (X_MAX - X_MIN) * (X_RIGHT - X_LEFT)

    # Top axis (δ13Cb): 2.0 at y_fig = 1 - 0.1910 = 0.8090, 0.0 at y_fig = 1 - 0.4595 = 0.5405
    Y_C13_2 = 0.8090
    Y_C13_0 = 0.5405

    def my_c13(val):
        return Y_C13_0 + (val / 2.0) * (Y_C13_2 - Y_C13_0)

    # Bottom axis (δ18Ob inverted): 3.0 at y_fig = 1 - 0.8100 = 0.1900, 0.0 at y_fig = 1 - 0.4120 = 0.5880
    Y_O18_3 = 0.1900
    Y_O18_0 = 0.5880

    def my_o18(val):
        return Y_O18_0 - (val / 3.0) * (Y_O18_0 - Y_O18_3)

    # ---------- 1. Shaded event bands (behind curves) ----------
    # MCIE pink box (top from Stage bottom to δ13Cb=0)
    Y_STAGE_BOT = 1.0 - 0.1220
    Y_STAGE_MID = 1.0 - 0.0855
    Y_EPOCH_TOP = 1.0 - 0.0460
    Y_BAND_BOT = 1.0 - 0.8630

    mcie_rect = mpatches.Rectangle(
        (mx(13.40), Y_C13_0),
        mx(16.87) - mx(13.40),
        Y_STAGE_BOT - Y_C13_0,
        facecolor=col["mcie_bg"],
        edgecolor="none",
        zorder=1,
    )
    ax.add_patch(mcie_rect)

    # MMCT light-blue box
    mmct_rect = mpatches.Rectangle(
        (mx(12.86), Y_BAND_BOT),
        mx(14.67) - mx(12.86),
        Y_C13_0 - Y_BAND_BOT,
        facecolor=col["mmct_bg"],
        edgecolor="none",
        zorder=1,
    )
    ax.add_patch(mmct_rect)

    # MCO light-cream box
    mco_rect = mpatches.Rectangle(
        (mx(14.67), Y_BAND_BOT),
        mx(17.00) - mx(14.67),
        Y_C13_0 - Y_BAND_BOT,
        facecolor=col["mco_bg"],
        edgecolor="none",
        zorder=1,
    )
    ax.add_patch(mco_rect)

    # ---------- 2. Isotope curves ----------
    ax.plot(mx(x), my_c13(c13), color=col["c13_line"], lw=0.88, zorder=4)
    ax.plot(mx(x), my_o18(o18), color=col["o18_line"], lw=0.88, zorder=4)

    # ---------- 3. Vertical yellow transition bar (with black border) ----------
    vbar_x0, vbar_x1 = mx(13.80), mx(13.94)
    vbar = mpatches.Rectangle(
        (vbar_x0, Y_BAND_BOT),
        vbar_x1 - vbar_x0,
        Y_STAGE_BOT - Y_BAND_BOT,
        facecolor=col["vbar_bg"],
        edgecolor="#000000",
        linewidth=1.55,
        zorder=5,
    )
    ax.add_patch(vbar)

    # ---------- 4. Geological Epoch & Stage bars ----------
    # Epoch: 中新世
    ax.add_patch(
        mpatches.Rectangle(
            (mx(12.5), Y_STAGE_MID),
            mx(20.0) - mx(12.5),
            Y_EPOCH_TOP - Y_STAGE_MID,
            facecolor=col["epoch_bg"],
            edgecolor="#000000",
            linewidth=1.35,
            zorder=6,
        )
    )
    ax.text(
        mx(16.25),
        0.5 * (Y_EPOCH_TOP + Y_STAGE_MID),
        "中新世",
        ha="center",
        va="center",
        fontsize=11.5,
        fontweight="bold",
        color="#000000",
        zorder=7,
    )

    # Stages: 塞拉瓦阶, 兰海阶, 布尔迪加阶 (divider flush with yellow bar left edge)
    stages = [
        (12.50, 13.80, "塞拉瓦阶"),
        (13.80, 16.00, "兰海阶"),
        (16.00, 20.00, "布尔迪加阶"),
    ]
    for s0, s1, label in stages:
        ax.add_patch(
            mpatches.Rectangle(
                (mx(s0), Y_STAGE_BOT),
                mx(s1) - mx(s0),
                Y_STAGE_MID - Y_STAGE_BOT,
                facecolor=col["stage_bg"],
                edgecolor="#000000",
                linewidth=1.35,
                zorder=6,
            )
        )
        ax.text(
            mx(0.5 * (s0 + s1)),
            0.5 * (Y_STAGE_MID + Y_STAGE_BOT),
            label,
            ha="center",
            va="center",
            fontsize=10.5,
            color="#000000",
            zorder=7,
        )

    ax.text(
        mx(12.5) - 0.012,
        0.5 * (Y_EPOCH_TOP + Y_STAGE_MID),
        "世",
        ha="right",
        va="center",
        fontsize=11.0,
        color="#000000",
        zorder=7,
    )
    ax.text(
        mx(12.5) - 0.012,
        0.5 * (Y_STAGE_MID + Y_STAGE_BOT),
        "阶",
        ha="right",
        va="center",
        fontsize=11.0,
        color="#000000",
        zorder=7,
    )

    # Panel label "B"
    ax.text(
        0.042,
        0.962,
        "B",
        ha="left",
        va="top",
        fontsize=21,
        fontweight="bold",
        color="#000000",
        zorder=10,
    )

    # ---------- 5. Top Age (Ma) horizontal axis & Right δ13Cb axis ----------
    ax.plot([mx(12.5), mx(20.0)], [Y_C13_2, Y_C13_2], color="#000000", lw=1.25, zorder=7)
    for t in np.arange(12.5, 20.01, 0.1):
        t = round(t, 1)
        is_major = abs((t * 2) - round(t * 2)) < 1e-6
        tl = 0.0046 if is_major else 0.0024
        ax.plot([mx(t), mx(t)], [Y_C13_2 - tl, Y_C13_2 + tl], color="#000000", lw=1.05 if is_major else 0.65, zorder=7)
        if is_major:
            lbl = f"{int(t)}" if abs(t - round(t)) < 1e-6 else f"{t:.1f}"
            ax.text(mx(t), Y_C13_2 + 0.013, lbl, ha="center", va="bottom", fontsize=7.8, color="#000000", zorder=7)
    ax.text(mx(16.25), Y_C13_2 + 0.036, "年龄 (Ma)", ha="center", va="bottom", fontsize=9.2, color="#000000", zorder=7)

    # Right δ13Cb spine
    ax.plot([mx(20.0), mx(20.0)], [Y_C13_0, Y_C13_2], color="#000000", lw=1.25, zorder=7)
    for v in [0.0, 0.5, 1.0, 1.5, 2.0]:
        yv = my_c13(v)
        ax.plot([mx(20.0) - 0.005, mx(20.0) + 0.005], [yv, yv], color="#000000", lw=1.1, zorder=7)
        lbl = f"{int(v)}" if abs(v - round(v)) < 1e-6 else f"{v:.1f}"
        ax.text(mx(20.0) + 0.012, yv, lbl, ha="left", va="center", fontsize=8.0, color="#000000", zorder=7)
    ax.text(
        mx(20.0) + 0.044,
        my_c13(1.0),
        r"$\delta^{13}\mathrm{C}_b$ (‰) 综合序列",
        ha="center",
        va="center",
        rotation=270,
        fontsize=9.2,
        color="#000000",
        zorder=7,
    )

    # ---------- 6. Bottom Age (Ma) horizontal axis & Left δ18Ob axis ----------
    ax.plot([mx(12.5), mx(20.0)], [Y_O18_3, Y_O18_3], color="#000000", lw=1.25, zorder=7)
    for t in np.arange(12.5, 20.01, 0.1):
        t = round(t, 1)
        is_major = abs((t * 2) - round(t * 2)) < 1e-6
        tl = 0.0046 if is_major else 0.0024
        ax.plot([mx(t), mx(t)], [Y_O18_3 - tl, Y_O18_3 + tl], color="#000000", lw=1.05 if is_major else 0.65, zorder=7)
        if is_major:
            lbl = f"{int(t)}" if abs(t - round(t)) < 1e-6 else f"{t:.1f}"
            ax.text(mx(t), Y_O18_3 - 0.013, lbl, ha="center", va="top", fontsize=7.8, color="#000000", zorder=7)
    ax.text(mx(16.25), Y_O18_3 - 0.036, "年龄 (Ma)", ha="center", va="top", fontsize=9.2, color="#000000", zorder=7)

    # Left δ18Ob spine (inverted: 0 top, 3 bottom)
    ax.plot([mx(12.5), mx(12.5)], [Y_O18_3, Y_O18_0], color="#000000", lw=1.25, zorder=7)
    for v in [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0]:
        yv = my_o18(v)
        ax.plot([mx(12.5) - 0.005, mx(12.5) + 0.005], [yv, yv], color="#000000", lw=1.1, zorder=7)
        lbl = f"{int(v)}" if abs(v - round(v)) < 1e-6 else f"{v:.1f}"
        ax.text(mx(12.5) - 0.012, yv, lbl, ha="right", va="center", fontsize=8.0, color="#000000", zorder=7)
    ax.text(
        mx(12.5) - 0.046,
        my_o18(1.5),
        r"$\delta^{18}\mathrm{O}_b$ (‰) 综合序列",
        ha="center",
        va="center",
        rotation=90,
        fontsize=9.2,
        color="#000000",
        zorder=7,
    )

    # ---------- 7. Event codes & vertical CM labels ----------
    cm_labels = [
        (13.63, 0.56, "CM-6b"),
        (13.73, 1.07, "CM-6a"),
        (14.08, 0.72, "CM-5b"),
        (14.62, 0.72, "CM-5a"),
        (14.97, 0.72, "CM-4b"),
        (15.38, 0.96, "CM-4a"),
        (15.83, 1.03, "CM-3"),
        (16.09, 1.03, "CM-2"),
        (16.56, 0.56, "CM-1"),
    ]
    for ma_pos, c13_pos, txt in cm_labels:
        ax.text(
            mx(ma_pos),
            my_c13(c13_pos),
            txt,
            ha="center",
            va="center",
            rotation=90,
            fontsize=8.2,
            color="#000000",
            zorder=8,
        )

    # MCIE, MMCT, MCO bold labels
    ax.text(
        mx(15.16),
        my_c13(0.30),
        "MCIE",
        ha="center",
        va="center",
        fontsize=12.5,
        fontweight="bold",
        color="#000000",
        zorder=8,
    )
    ax.text(
        mx(13.76),
        my_o18(2.81),
        "MMCT",
        ha="center",
        va="center",
        fontsize=12.5,
        fontweight="bold",
        color="#000000",
        zorder=8,
    )
    ax.text(
        mx(15.63),
        my_o18(2.81),
        "MCO",
        ha="center",
        va="center",
        fontsize=12.5,
        fontweight="bold",
        color="#000000",
        zorder=8,
    )

    # ---------- 8. MSR green double-headed arrows & labels ----------
    y_msr = 1.0 - 0.4730
    ax.text(
        mx(13.20),
        y_msr,
        "MSR-2",
        ha="center",
        va="center",
        fontsize=12.0,
        fontweight="bold",
        color=col["msr_text"],
        zorder=8,
    )
    a2_pts = _double_arrow_poly(mx(13.66), mx(13.97), y_msr, 0.0052, 0.0115, 0.0115)
    ax.add_patch(
        mpatches.Polygon(
            a2_pts,
            closed=True,
            facecolor=col["arrow_green"],
            edgecolor=col["arrow_green_edge"],
            linewidth=0.9,
            zorder=8,
        )
    )

    ax.text(
        mx(18.54),
        y_msr,
        "MSR-1",
        ha="center",
        va="center",
        fontsize=12.0,
        fontweight="bold",
        color=col["msr_text"],
        zorder=8,
    )
    a1_pts = _double_arrow_poly(mx(19.04), mx(19.88), y_msr, 0.0052, 0.0125, 0.0125)
    ax.add_patch(
        mpatches.Polygon(
            a1_pts,
            closed=True,
            facecolor=col["arrow_green"],
            edgecolor=col["arrow_green_edge"],
            linewidth=0.9,
            zorder=8,
        )
    )

    # ---------- 9. Bottom red upward arrow & annotation ----------
    x_mid_bar = 0.5 * (vbar_x0 + vbar_x1)
    y_arr_bot = 1.0 - 0.9275
    y_arr_top = 1.0 - 0.8660
    r_pts = _up_arrow_poly(x_mid_bar, y_arr_bot, y_arr_top, 0.0070, 0.0135, 0.0185)
    ax.add_patch(
        mpatches.Polygon(
            r_pts,
            closed=True,
            facecolor=col["arrow_red"],
            edgecolor="#B00000",
            linewidth=0.5,
            zorder=8,
        )
    )
    ax.text(
        x_mid_bar,
        1.0 - 0.948,
        "南极冰盖扩张",
        ha="center",
        va="center",
        fontsize=14.5,
        fontweight="bold",
        color=col["bottom_text"],
        zorder=8,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    make_figure(out_png)


if __name__ == "__main__":
    main()
