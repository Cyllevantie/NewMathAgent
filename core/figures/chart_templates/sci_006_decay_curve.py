"""Joule Fig. 2 replication: Multi-stage capacity degradation and incremental capacity analysis panel."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle, ConnectionPatch, FancyArrowPatch

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    def get_palette(name="auto"):
        return ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]


def _tint(hex_color: str, amount: float = 0.88) -> str:
    """Blend hex_color with white; amount=1 is pure white."""
    rgb = np.array(mcolors.to_rgb(hex_color))
    mixed = rgb * (1.0 - amount) + np.ones(3) * amount
    return mcolors.to_hex(np.clip(mixed, 0.0, 1.0))


def _resolve_colors() -> dict[str, str]:
    use_dynamic = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_dynamic:
        pal = list(get_palette("auto"))
        while len(pal) < 4:
            pal.extend(pal)
        c_red = pal[0]
        c_blue = pal[1]
        c_purple = pal[2]
        c_exp = pal[0]
        c_sim = pal[3] if len(pal) > 3 else pal[1]
        c_rose_bg = _tint(c_red, 0.86)
        c_blue_bg = _tint(c_blue, 0.86)
        c_si_fill = _tint(c_blue, 0.82)
        c_red_fill = _tint(c_red, 0.88)
    else:
        c_red = "#9E4237"
        c_blue = "#4581A5"
        c_purple = "#6F5B7B"
        c_exp = "#BC653F"
        c_sim = "#2A6384"
        c_rose_bg = "#F5ECEB"
        c_blue_bg = "#EEF2F7"
        c_si_fill = "#DCE8F0"
        c_red_fill = "#F3E4E2"

    return {
        "red": c_red,
        "blue": c_blue,
        "purple": c_purple,
        "exp": c_exp,
        "sim": c_sim,
        "rose_bg": c_rose_bg,
        "blue_bg": c_blue_bg,
        "si_fill": c_si_fill,
        "red_fill": c_red_fill,
        "banner": "#CECECE",
        "black": "#1C1C1C",
        "gr": "#94979B",
        "gr_light": "#B8BBC0",
        "dqdv_fill": "#DDDDE2",
        "dqdv_edge": "#6E7075",
        "dash": "#5F6166",
    }


def _gauss(x: np.ndarray, mu: float, sigma: float, amp: float) -> np.ndarray:
    return amp * np.exp(-0.5 * ((x - mu) / sigma) ** 2)


def _vp_curve(q: np.ndarray, q_end: float) -> np.ndarray:
    """Positive electrode potential Vp rising gently across balancing range."""
    t = (q + 1.1) / (q_end + 1.1)
    t = np.clip(t, 0.0, 1.05)
    return 3.55 + 0.25 * t + 0.42 * (t ** 2.3) + 0.025 * np.sin(np.pi * t * 1.4)


def _vn_bol(q: np.ndarray, q_scale: float = 2.5) -> np.ndarray:
    """Negative electrode potential Vn (BOL reference)."""
    u = np.clip(q / q_scale, 0.0, 1.0)
    # Steep drop near u=0, gentle sloped region, small step drop near u=1
    val = (
        0.045
        + 0.44 * np.exp(-u / 0.055)
        + 0.23 * np.exp(-u / 0.24)
        + 0.095 * (1.0 - u)
        - 0.032 * np.tanh((u - 0.96) / 0.025)
        + 0.012 * np.sin(u * 13.0) * (1.0 - u)
    )
    return np.clip(val, 0.02, 0.92)


def _si_ocp(x: np.ndarray, shift: float = 0.0, droop: float = 0.0) -> np.ndarray:
    """Classic smooth S-shaped open-circuit potential for component A."""
    y = (
        0.25
        + 0.25 * np.exp(-x / 0.032)
        + 0.075 * np.exp(-x / 0.14)
        - 0.19 * (x ** 1.08)
        - 0.058 * np.exp(-(1.0 - x) / 0.03)
        + 0.012 * np.sin(2 * np.pi * (x - 0.45)) * np.sin(np.pi * x)
    )
    y = y + shift - droop * np.sin(np.pi * x) ** 0.75 * np.exp(-((x - 0.25) / 0.42) ** 2)
    return np.clip(y, 0.02, 0.50)


def _smooth_interp(s: np.ndarray, xp: list[float], yp: list[float], sigma_pts: float = 1.6) -> np.ndarray:
    """Smooth piecewise interpolation preserving sharp transitions."""
    from scipy.ndimage import gaussian_filter1d
    y = np.interp(s, xp, yp)
    return gaussian_filter1d(y, sigma=sigma_pts)


def _build_ica_row(row_idx: int, s: np.ndarray) -> dict[str, np.ndarray]:
    """Generate realistic, high-density incremental capacity curves for rows A-D."""
    low_ripple = (
        _gauss(s, 1.5, 0.85, 11.0)
        - _gauss(s, 3.2, 0.75, 13.0)
        + _gauss(s, 5.2, 1.0, 8.0)
        - _gauss(s, 7.6, 0.85, 6.5)
    )
    if row_idx == 0:
        # Row A: BOL, split at 48%
        si_dq = (
            _gauss(s, 19.5, 10.0, 2.35)
            + _gauss(s, 32, 4.2, 0.75)
            + _gauss(s, 45.5, 6.8, 2.25)
            + _gauss(s, 66, 9.5, 0.92)
            + _gauss(s, 90, 11.0, 0.32)
        )
        gr_dq = (
            _gauss(s, 11, 2.0, 0.42)
            + _gauss(s, 28, 2.2, 2.05)
            + _gauss(s, 37, 4.0, 0.82)
            + _gauss(s, 56, 6.5, 0.95)
            + _gauss(s, 76.5, 5.2, 1.68)
            + _gauss(s, 88, 6.5, 1.98)
            + _gauss(s, 97, 3.2, 0.72)
        )
        tot_dq = si_dq + gr_dq * 0.95
        tot_ref = tot_dq * 1.09 + _gauss(s, 45, 5.5, 0.58)
        xp = [0, 3, 6, 10, 16, 22, 24.5, 26.5, 29, 34, 39, 44, 46.5, 49, 54, 60, 68, 72.5, 76, 82, 90, 96, 100]
        yp = [65, 78, 76, 92, 96, 94, 86, 42, 48, 68, 71, 90, 88, 52, 28, 24, 38, 50, 4, 2, 3, 9, 18]
        si_pct = _smooth_interp(s, xp, yp, sigma_pts=1.4) + low_ripple * np.exp(-s / 9.5)
        si_pct = np.clip(si_pct, 1.0, 97.5)
        return {"si_dq": si_dq, "gr_dq": gr_dq, "tot_dq": tot_dq, "tot_ref": tot_ref, "si_pct": si_pct}

    if row_idx == 1:
        # Row B: 70% SoH (LLI), split at 73%
        si_dq = (
            _gauss(s, 23, 12.2, 2.85)
            + _gauss(s, 40, 5.5, 1.25)
            + _gauss(s, 63, 14.0, 1.48)
            + _gauss(s, 84, 14.0, 0.45)
        )
        gr_dq = (
            _gauss(s, 43.5, 2.2, 1.95)
            + _gauss(s, 57, 7.0, 0.55)
            + _gauss(s, 80, 10.0, 0.65)
            + _gauss(s, 96, 6.0, 0.55)
        )
        tot_dq = si_dq + gr_dq * 0.92
        tot_ref = tot_dq * 1.13 + _gauss(s, 60, 15.0, 0.45)
        xp = [0, 3, 6, 11, 18, 28, 36, 40.5, 43.8, 47, 54, 62, 69, 73, 76, 80, 86, 94, 100]
        yp = [62, 82, 74, 91, 95, 96, 96, 92, 23, 55, 76, 83, 81, 66, 24, 21, 27, 34, 46]
        si_pct = _smooth_interp(s, xp, yp, sigma_pts=1.5) + low_ripple * 1.1 * np.exp(-s / 8.8)
        si_pct = np.clip(si_pct, 2.0, 97.5)
        return {"si_dq": si_dq, "gr_dq": gr_dq, "tot_dq": tot_dq, "tot_ref": tot_ref, "si_pct": si_pct}

    if row_idx == 2:
        # Row C: 70% SoH (LAM-Si), split at 33%
        si_dq = (
            _gauss(s, 11.5, 3.0, 1.28)
            + _gauss(s, 28, 6.0, 1.22)
            + _gauss(s, 42, 6.0, 0.30)
            + _gauss(s, 61, 2.8, 0.38)
        )
        gr_dq = (
            _gauss(s, 11, 2.2, 2.15)
            + _gauss(s, 22, 4.5, 0.42)
            + _gauss(s, 39.5, 5.2, 2.85)
            + _gauss(s, 52, 7.5, 1.95)
            + _gauss(s, 68, 5.8, 2.35)
            + _gauss(s, 84, 9.5, 2.05)
            + _gauss(s, 96, 5.5, 1.05)
        )
        tot_dq = si_dq + gr_dq * 0.96
        tot_ref = gr_dq * 1.07 + si_dq * 0.92 + _gauss(s, 42, 6.0, 0.48)
        xp_aged = [0, 3, 6, 9, 11.5, 14, 18, 23, 29.5, 33, 38, 43, 50, 56, 61.5, 66, 75, 90, 100]
        yp_aged = [14, 34, 28, 52, 69, 44, 19, 44, 67, 46, 20, 10, 9, 11, 21, 3, 1, 1, 4]
        si_pct_aged = _smooth_interp(s, xp_aged, yp_aged, sigma_pts=1.6)
        xp_bol = [0, 2.5, 5, 7.5, 9.5, 13, 16, 22, 29, 34, 41, 49, 57, 61.5, 66, 75, 90, 100]
        yp_bol = [10, 44, 32, 74, 83, 66, 6, 28, 40, 20, 8, 7, 13, 26, 4, 1, 1, 4]
        si_pct_bol = _smooth_interp(s, xp_bol, yp_bol, sigma_pts=1.4)
        return {
            "si_dq": si_dq,
            "gr_dq": gr_dq,
            "tot_dq": tot_dq,
            "tot_ref": tot_ref,
            "si_pct": np.clip(si_pct_aged, 0.5, 95.0),
            "si_pct_bol": np.clip(si_pct_bol, 0.5, 95.0),
        }

    # Row D: 70% SoH (LAM-Si / LAM-Gr / LLI), split at 38%
    si_dq = (
        _gauss(s, 9.5, 3.0, 1.95)
        + _gauss(s, 23, 6.2, 1.15)
        + _gauss(s, 34.5, 4.6, 1.68)
        + _gauss(s, 52, 7.2, 0.25)
        + _gauss(s, 65, 3.0, 0.40)
    )
    gr_dq = (
        _gauss(s, 14.5, 2.1, 2.20)
        + _gauss(s, 27, 4.5, 0.65)
        + _gauss(s, 45, 5.5, 2.25)
        + _gauss(s, 57, 7.5, 1.85)
        + _gauss(s, 72, 6.0, 2.35)
        + _gauss(s, 86, 8.8, 2.00)
        + _gauss(s, 97, 4.5, 0.90)
    )
    tot_dq = si_dq + gr_dq * 0.95
    tot_ref = gr_dq * 1.06 + si_dq * 0.90 + _gauss(s, 42, 6.0, 0.55)
    xp = [0, 2.5, 4.5, 7, 10, 12.5, 15.5, 19, 23.5, 28, 34, 38, 42, 47, 54, 60, 64.5, 69, 78, 92, 100]
    yp = [44, 52, 42, 82, 88, 66, 26, 54, 62, 56, 73, 46, 22, 10, 8, 9, 21, 2, 1, 2, 11]
    si_pct = _smooth_interp(s, xp, yp, sigma_pts=1.4) + low_ripple * 0.55 * np.exp(-s / 8.0)
    si_pct = np.clip(si_pct, 0.8, 96.0)
    return {"si_dq": si_dq, "gr_dq": gr_dq, "tot_dq": tot_dq, "tot_ref": tot_ref, "si_pct": si_pct}


def main() -> None:
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans CJK SC",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["mathtext.fontset"] = "stix"

    c = _resolve_colors()

    # Exact Joule aspect ratio: 3332 / 2480 = 1.3435
    fig = plt.figure(figsize=(13.44, 10.0), facecolor="#FFFFFF")

    # Fractional geometry measured directly from original figure
    col_x = [
        (0.130, 0.156),  # Col 1: Voltage Analysis
        (0.376, 0.276),  # Col 2: Incremental Capacity Analysis
        (0.730, 0.106),  # Col 3: Si OCP Change
        (0.882, 0.104),  # Col 4: Material Lithiation Q
    ]
    row_y = [
        (0.777, 0.191),  # Row A
        (0.539, 0.191),  # Row B
        (0.296, 0.191),  # Row C
        (0.052, 0.191),  # Row D
    ]
    banner_spans = [
        (0.758, 0.214),
        (0.520, 0.214),
        (0.278, 0.214),
        (0.032, 0.214),
    ]

    # Column titles above Row A
    col_titles = [
        ("端电压演化分析", col_x[0][0] + col_x[0][1] / 2),
        ("增量容量微分分析", col_x[1][0] + col_x[1][1] / 2),
        ("组元A开路电位", col_x[2][0] + col_x[2][1] / 2),
        ("组元嵌入容量 Q", col_x[3][0] + col_x[3][1] / 2),
    ]
    for title, tx in col_titles:
        fig.text(
            tx,
            0.983,
            title,
            ha="center",
            va="center",
            fontsize=11.5,
            fontweight="bold",
            color=c["black"],
        )

    splits = [48.0, 73.0, 33.0, 38.0]
    ica_axes = []

    banner_meta = [
        ("A", "初始态", "2.5 Ah", "实验数据", c["exp"]),
        ("B", "70% 健康度", "(活性损失)", "仿真分析", c["sim"]),
        ("C", "70% 健康度", "(组元A失活)", "仿真分析", c["sim"]),
        ("D", "70% 健康度", "MULTI", "实验数据", c["exp"]),
    ]

    for r in range(4):
        yb, yh = row_y[r]
        by, bh = banner_spans[r]

        # Left gray banner
        fig.add_artist(
            Rectangle(
                (0.002, by),
                0.086,
                bh,
                transform=fig.transFigure,
                facecolor=c["banner"],
                edgecolor="none",
                zorder=1,
            )
        )
        letter, l1, l2, tag, tag_color = banner_meta[r]
        fig.text(
            0.008,
            by + bh - 0.012,
            letter,
            ha="left",
            va="top",
            fontsize=14,
            fontweight="bold",
            color=c["black"],
            zorder=2,
        )
        cx_b = 0.045
        cy_b = by + bh * 0.48
        if l2 == "MULTI":
            fig.text(cx_b, cy_b + 0.048, l1, ha="center", va="center", fontsize=10.2, fontweight="bold", color=c["black"], zorder=2)
            # Tall vector parentheses matching Joule Row D
            fig.text(cx_b - 0.032, cy_b - 0.004, "(", ha="center", va="center", fontsize=34, fontfamily="DejaVu Sans", fontweight="normal", color=c["black"], zorder=2)
            fig.text(cx_b + 0.032, cy_b - 0.004, ")", ha="center", va="center", fontsize=34, fontfamily="DejaVu Sans", fontweight="normal", color=c["black"], zorder=2)
            fig.text(cx_b, cy_b + 0.016, "A失活", ha="center", va="center", fontsize=9.0, fontweight="bold", color=c["black"], zorder=2)
            fig.text(cx_b, cy_b - 0.003, "B失活", ha="center", va="center", fontsize=9.0, fontweight="bold", color=c["black"], zorder=2)
            fig.text(cx_b, cy_b - 0.022, "活性损失", ha="center", va="center", fontsize=8.8, fontweight="bold", color=c["black"], zorder=2)
            fig.text(cx_b, cy_b - 0.056, tag, ha="center", va="center", fontsize=10.0, fontweight="bold", color=tag_color, zorder=2)
        else:
            fig.text(cx_b, cy_b + 0.028, l1, ha="center", va="center", fontsize=10.8, fontweight="bold", color=c["black"], zorder=2)
            fig.text(cx_b, cy_b - 0.003, l2, ha="center", va="center", fontsize=10.2, fontweight="bold", color=c["black"], zorder=2)
            fig.text(cx_b, cy_b - 0.036, tag, ha="center", va="center", fontsize=10.0, fontweight="bold", color=tag_color, zorder=2)

        # =====================================================================
        # Column 1: Voltage Analysis (dual y-axis)
        # =====================================================================
        ax1 = fig.add_axes([col_x[0][0], yb, col_x[0][1], yh])
        ax1_r = ax1.twinx()

        if r == 0:
            xlim, xticks, q_end, vnr_max, vnr_ticks = (-0.25, 2.75), [0, 1, 2], 2.5, 0.8, [0, 0.2, 0.4, 0.6, 0.8]
        elif r == 1:
            xlim, xticks, q_end, vnr_max, vnr_ticks = (-1.1, 2.5), [-1, 0, 1, 2], 1.75, 0.8, [0, 0.2, 0.4, 0.6, 0.8]
        elif r == 2:
            xlim, xticks, q_end, vnr_max, vnr_ticks = (-0.85, 1.82), [-0.5, 0, 0.5, 1, 1.5], 1.75, 1.0, [0, 0.2, 0.4, 0.6, 0.8, 1.0]
        else:
            xlim, xticks, q_end, vnr_max, vnr_ticks = (-1.1, 1.82), [-1, 0, 1], 1.75, 0.8, [0, 0.2, 0.4, 0.6, 0.8]

        q_vp = np.linspace(xlim[0] + 0.05 if r > 0 else -0.05, q_end, 160)
        q_v = np.linspace(0.0, q_end, 160)
        vp = _vp_curve(q_vp, q_end)
        vn_ref = _vn_bol(q_v, q_scale=2.5 if r == 0 else q_end)
        if r == 0:
            vn_main = vn_ref
            v_cell = np.interp(q_v, q_vp, vp) - vn_main
        elif r == 1:
            q_ext = np.linspace(0.0, 2.42, 180)
            vn_main = _vn_bol(q_ext, q_scale=2.45) + 0.025 * np.sin(np.pi * np.clip(q_ext / 2.4, 0, 1))
            vn_bol_show = _vn_bol(q_v, q_scale=1.78) - 0.02 * (q_v / 1.75)
            v_cell = np.interp(q_v, q_vp, vp) - np.interp(q_v, q_ext, vn_main)
        elif r == 2:
            vn_main = _vn_bol(q_v, q_scale=1.78) - 0.045 * np.exp(-((q_v - 0.55) / 0.55) ** 2)
            vn_main = vn_main + 0.08 * np.exp(-q_v / 0.04)
            vn_bol_show = _vn_bol(q_v, q_scale=1.78) + 0.025 * np.sin(np.pi * q_v / 1.75)
            v_cell = np.interp(q_v, q_vp, vp) - vn_main
        else:
            vn_main = _vn_bol(q_v, q_scale=1.78) - 0.048 * np.exp(-((q_v - 0.6) / 0.55) ** 2)
            vn_bol_show = _vn_bol(q_v, q_scale=1.78) + 0.015 * np.sin(np.pi * q_v / 1.75)
            v_cell = np.interp(q_v, q_vp, vp) - vn_main

        # Ensure realistic voltage range
        v_cell = np.clip(v_cell, 2.95, 4.28)
        ax1.plot(q_vp, vp, color=c["purple"], lw=1.2, zorder=3)
        ax1.plot(q_v, v_cell, color=c["black"], lw=1.25, zorder=4)
        if r == 0:
            ax1_r.plot(q_v, vn_main, color=c["blue"], lw=1.25, zorder=3)
        elif r == 1:
            ax1_r.plot(q_v, vn_bol_show, color=c["blue"], lw=1.0, ls="--", alpha=0.85, zorder=2)
            ax1_r.plot(q_ext, vn_main, color=c["blue"], lw=1.25, zorder=3)
        else:
            ax1_r.plot(q_v, vn_bol_show, color=c["blue"], lw=0.95, ls="--", alpha=0.8, zorder=2)
            ax1_r.plot(q_v, vn_main, color=c["blue"], lw=1.25, zorder=3)

        # Vertical dotted active range markers
        ax1.axvline(0.0, color="#6D6E71", ls=(0, (2, 3)), lw=0.9, zorder=1)
        ax1.axvline(q_end, color="#6D6E71", ls=(0, (2, 3)), lw=0.9, zorder=1)

        if r in (0, 1, 3):
            arr_y = 4.74
            ax1.annotate(
                "",
                xy=(q_end, arr_y),
                xytext=(0.0, arr_y),
                arrowprops=dict(arrowstyle="<->", color="#333333", lw=1.0, shrinkA=0, shrinkB=0),
            )
            if r == 0:
                ax1.text(q_end / 2.0, 4.50, "有效区间: 2.5 Ah", ha="center", va="center", fontsize=8.3, color=c["black"])
            else:
                ax1.text(q_end / 2.0, 4.44, "有效区间\n1.75 Ah", ha="center", va="center", fontsize=7.6, color=c["black"], linespacing=1.18)

        if r == 0:
            ax1.text(0.88, 4.02, "Vp", color=c["purple"], fontsize=10.5, fontweight="bold", ha="center")
            ax1.text(1.48, 3.55, "V", color=c["black"], fontsize=10.5, fontweight="bold", ha="center")
            ax1_r.text(2.18, 0.14, "Vn", color=c["blue"], fontsize=10.5, fontweight="bold", ha="center")
            # Small directional guide arrows
            ax1.annotate("", xy=(0.15, 4.04), xytext=(0.68, 4.04), arrowprops=dict(arrowstyle="->", color="#7A7C80", lw=0.9))
            ax1.annotate("", xy=(0.25, 3.45), xytext=(0.82, 3.45), arrowprops=dict(arrowstyle="->", color="#7A7C80", lw=0.9))
            ax1_r.annotate("", xy=(2.58, 0.16), xytext=(2.22, 0.16), arrowprops=dict(arrowstyle="->", color="#7A7C80", lw=0.9))
        elif r == 1:
            ax1_r.text(1.22, 0.36, "老化态", color=c["blue"], fontsize=9.0, fontweight="bold", ha="center")
            ax1_r.text(0.45, 0.13, "初始态", color=c["blue"], fontsize=8.8, ha="center")
        elif r == 2:
            ax1_r.text(0.95, 0.25, "初始态", color=c["blue"], fontsize=8.8, ha="center")
            ax1_r.text(0.32, 0.12, "老化态", color=c["blue"], fontsize=9.0, fontweight="bold", ha="center")
        else:
            ax1_r.text(1.02, 0.24, "初始态", color=c["blue"], fontsize=8.8, ha="center")
            ax1_r.text(0.28, 0.10, "老化态", color=c["blue"], fontsize=9.0, fontweight="bold", ha="center")

        ax1.set_xlim(*xlim)
        ax1.set_ylim(2.0, 5.0)
        ax1.set_xticks(xticks)
        ax1.set_xticklabels([f"{t:g}" for t in xticks], fontsize=9.0)
        ax1.set_yticks([2, 3, 4, 5])
        ax1.set_yticklabels(["2", "3", "4", "5"], fontsize=9.0)
        ax1.set_ylabel("电压与电位 [V]", fontsize=9.5, color=c["black"], labelpad=3)
        ax1_r.set_ylim(0.0, vnr_max)
        ax1_r.set_yticks(vnr_ticks)
        ax1_r.set_yticklabels([f"{t:g}" for t in vnr_ticks], fontsize=8.6, color=c["blue"])
        ax1_r.set_ylabel("电位 [V]", fontsize=9.5, color=c["blue"], labelpad=4)
        ax1_r.spines["right"].set_color(c["blue"])
        ax1_r.tick_params(axis="y", colors=c["blue"], direction="in", length=3)
        ax1.tick_params(axis="both", direction="in", length=3, top=True)
        for sp in ("top", "bottom", "left"):
            ax1.spines[sp].set_color("#222222")
        ax1.spines["right"].set_visible(False)
        ax1_r.spines["top"].set_visible(False)
        ax1_r.spines["left"].set_visible(False)
        ax1_r.spines["bottom"].set_visible(False)
        if r == 3:
            ax1.set_xlabel("容量 [Ah]", fontsize=9.8, color=c["black"], labelpad=3)

        # =====================================================================
        # Column 2: Incremental Capacity Analysis (dual y-axis + zone shading)
        # =====================================================================
        ax2 = fig.add_axes([col_x[1][0], yb, col_x[1][1], yh])
        ax2_r = ax2.twinx()
        ica_axes.append(ax2)

        sp_x = splits[r]
        # Background shading MUST live on the lower-zorder axis (ax2_r) so dQ/dV curves show cleanly
        ax2_r.axvspan(0, sp_x, color=c["rose_bg"], zorder=0)
        ax2_r.axvspan(sp_x, 100, color=c["blue_bg"], zorder=0)
        ax2_r.axvline(sp_x, color=c["dash"], ls="--", lw=1.0, zorder=2)

        s = np.linspace(0, 100, 420)
        ica = _build_ica_row(r, s)

        # Total dQ/dV filled silhouette, reference outline, Si & Gr contributions on ax2_r
        ax2_r.fill_between(s, 0, ica["tot_dq"], color=c["dqdv_fill"], alpha=0.88, zorder=1)
        ax2_r.plot(s, ica["tot_ref"], color=c["gr_light"], lw=0.95, zorder=2)
        ax2_r.plot(s, ica["tot_dq"], color=c["dqdv_edge"], lw=0.9, zorder=3)
        ax2_r.plot(s, ica["gr_dq"], color=c["gr"], lw=1.1, zorder=4)
        ax2_r.fill_between(s, 0, ica["si_dq"], color=c["si_fill"], alpha=0.45, zorder=2)
        ax2_r.plot(s, ica["si_dq"], color=c["blue"], lw=1.2, zorder=5)

        # Si% thick red curve + light transparent rose veil on left axis (ax2 above ax2_r)
        ax2.fill_between(s, 0, ica["si_pct"], color=c["red_fill"], alpha=0.22, zorder=2)
        if r == 2:
            ax2.plot(s, ica["si_pct_bol"], color=c["red"], lw=1.2, ls=":", zorder=5, label="初始态A电位")
            ax2.plot(s, ica["si_pct"], color=c["red"], lw=1.75, zorder=6, label="老化态A电位")
        else:
            ax2.plot(s, ica["si_pct"], color=c["red"], lw=1.75, zorder=6)

        # Annotations matching Joule Fig 2
        if r in (0, 1, 3):
            ay = 84.5
            ax2.annotate(
                "",
                xy=(max(sp_x - 20, 4), ay),
                xytext=(min(sp_x + 20, 96), ay),
                arrowprops=dict(arrowstyle="<->", color="#4B4C50", lw=1.4),
                zorder=8,
            )
            ax2.scatter([sp_x], [ay], s=34, facecolors="#FFFFFF", edgecolors="#222222", lw=1.1, zorder=9)
            ax2.text(sp_x - 3.0, ay + 8.0, "高组元A", ha="right", va="center", fontsize=8.8, fontweight="bold", color=c["red"], zorder=9)
            ax2.text(sp_x + 3.0, ay + 8.0, "低组元A", ha="left", va="center", fontsize=8.8, fontweight="bold", color=c["blue"], zorder=9)
            ax2.text(sp_x + 2.0, ay - 9.0, f"{int(sp_x)}%", ha="left", va="center", fontsize=9.2, color=c["black"], zorder=9)

        if r == 0:
            ax2.text(10.5, 68, "A%", color=c["red"], fontsize=10.5, fontweight="bold", ha="center", zorder=9)
            ax2_r.text(18, 1.05, "A", color=c["blue"], fontsize=10.5, fontweight="bold", ha="center", zorder=9)
            ax2_r.text(85, 1.05, "B", color="#5F6166", fontsize=10.5, fontweight="bold", ha="center", zorder=9)
        elif r == 1:
            ax2.text(26, 72, "A%", color=c["red"], fontsize=10.5, fontweight="bold", ha="center", zorder=9)
        elif r == 2:
            ax2.text(39.5, 81, "33%", ha="center", va="center", fontsize=9.4, color=c["black"], zorder=9)
            ax2.text(69, 86, "A%", color=c["red"], fontsize=9.6, fontweight="bold", ha="center", zorder=9)
            ax2.plot([61, 66.5], [76.5, 76.5], color=c["red"], ls=":", lw=1.2)
            ax2.text(68.5, 76.5, "初始态A电位", color=c["red"], fontsize=8.2, va="center", ha="left")
            ax2.plot([61, 66.5], [66.5, 66.5], color=c["red"], ls="-", lw=1.75)
            ax2.text(68.5, 66.5, "老化态A电位", color=c["red"], fontsize=8.2, va="center", ha="left")
            ax2.text(23, 68, "延迟", color=c["black"], fontsize=8.4, ha="center", va="center", zorder=9)
            ax2.annotate("", xy=(19, 48), xytext=(12, 66), arrowprops=dict(arrowstyle="->", color="#222222", lw=1.0), zorder=9)
        else:
            ax2.text(24.5, 72, "A%", color=c["red"], fontsize=10.0, fontweight="bold", ha="center", zorder=9)

        ax2.set_xlim(0, 100)
        ax2.set_ylim(0, 100)
        ax2.set_xticks([0, 20, 40, 60, 80, 100])
        ax2.set_xticklabels(["0", "20", "40", "60", "80", "100"], fontsize=8.8)
        ax2.set_yticks([0, 20, 40, 60, 80, 100])
        ax2.set_yticklabels(["0", "20", "40", "60", "80", "100"], fontsize=8.8, color=c["red"])
        ax2.set_ylabel("组元A电流占比 [%]", fontsize=9.5, color=c["red"], labelpad=3)
        ax2.spines["left"].set_color(c["red"])
        ax2.tick_params(axis="y", colors=c["red"], direction="in", length=3, pad=3)
        ax2.tick_params(axis="x", direction="in", length=3, top=True, pad=5)

        ax2_r.set_ylim(0, 8)
        ax2_r.set_yticks([0, 2, 4, 6, 8])
        ax2_r.set_yticklabels(["0", "2", "4", "6", "8"], fontsize=8.8, color=c["black"])
        ax2_r.set_ylabel("dQ/dV [Ah/V]", fontsize=9.5, color=c["black"], labelpad=4)
        ax2_r.tick_params(axis="y", colors=c["black"], direction="in", length=3, pad=4)
        for sp in ("top", "bottom"):
            ax2.spines[sp].set_color("#222222")
        ax2.spines["right"].set_visible(False)
        ax2_r.spines["top"].set_visible(False)
        ax2_r.spines["left"].set_visible(False)
        ax2_r.spines["bottom"].set_visible(False)
        ax2_r.spines["right"].set_color("#222222")
        # Ensure red curve renders above twinx fills
        ax2.set_zorder(ax2_r.get_zorder() + 1)
        ax2.patch.set_visible(False)
        if r == 3:
            ax2.set_xlabel("荷电状态 [%]", fontsize=9.8, color=c["black"], labelpad=3)

        # =====================================================================
        # Column 3: Si OCP Change
        # =====================================================================
        ax3 = fig.add_axes([col_x[2][0], yb, col_x[2][1], yh])
        xs = np.linspace(0, 1, 160)
        ocp_bol = _si_ocp(xs, shift=0.0, droop=0.0)
        if r == 0:
            ax3.plot(xs, ocp_bol, color=c["blue"], lw=1.35)
            ax3.text(0.62, 0.25, "初始态", color=c["blue"], fontsize=9.0, fontweight="bold", ha="center")
        elif r == 1:
            ocp_aged = _si_ocp(xs, shift=0.015, droop=-0.012)
            ax3.plot(xs, ocp_bol, color=c["blue"], lw=1.0, ls="--", alpha=0.85)
            ax3.plot(xs, ocp_aged, color=c["blue"], lw=1.35)
            ax3.text(0.66, 0.28, "老化态", color=c["blue"], fontsize=9.0, fontweight="bold", ha="center")
            ax3.text(0.32, 0.14, "初始态", color=c["blue"], fontsize=8.8, ha="center")
        else:
            droop_val = 0.056 if r == 2 else 0.044
            ocp_aged = _si_ocp(xs, shift=-0.008, droop=droop_val)
            ax3.plot(xs, ocp_bol, color=c["blue"], lw=1.0, ls="--", alpha=0.85)
            ax3.plot(xs, ocp_aged, color=c["blue"], lw=1.35)
            ax3.text(0.55, 0.29, "初始态", color=c["blue"], fontsize=8.8, ha="center")
            ax3.text(0.52, 0.10, "老化态", color=c["blue"], fontsize=9.0, fontweight="bold", ha="center")
            ax3.annotate(
                "",
                xy=(0.18, ocp_aged[29] - 0.005),
                xytext=(0.18, ocp_bol[29] + 0.005),
                arrowprops=dict(arrowstyle="->", color="#222222", lw=1.1),
            )

        ax3.set_xlim(0, 1)
        ax3.set_ylim(0, 0.5)
        ax3.set_xticks([0, 0.5, 1])
        ax3.set_xticklabels(["0", "0.5", "1"], fontsize=9.0)
        ax3.set_yticks([0, 0.1, 0.2, 0.3, 0.4, 0.5])
        ax3.set_yticklabels(["0", "0.1", "0.2", "0.3", "0.4", "0.5"], fontsize=8.8)
        ax3.set_ylabel("电位 [V]", fontsize=9.5, color=c["black"], labelpad=3)
        ax3.tick_params(axis="both", direction="in", length=3, top=True, right=True)
        for sp in ("top", "right", "bottom", "left"):
            ax3.spines[sp].set_color("#222222")
        if r == 3:
            ax3.set_xlabel("化学计量比 [-]", fontsize=9.8, color=c["black"], labelpad=3)

        # =====================================================================
        # Column 4: Material Lithiation Q
        # =====================================================================
        ax4 = fig.add_axes([col_x[3][0], yb, col_x[3][1], yh])
        sq = np.linspace(0, 100, 160)
        if r == 0:
            q_si = np.interp(sq, [0, 12, 24, 34, 48, 60, 74, 100], [0, 0.23, 0.52, 0.64, 0.87, 0.94, 1.07, 1.09])
            q_gr = np.interp(sq, [0, 14, 28, 40, 52, 68, 78, 90, 100], [0, 0.06, 0.12, 0.29, 0.38, 0.69, 0.84, 1.18, 1.42])
            ax4.plot(sq, q_si, color=c["blue"], lw=1.35)
            ax4.plot(sq, q_gr, color=c["gr_light"], lw=1.25)
            ax4.text(32, 0.86, "A", color=c["blue"], fontsize=10.5, fontweight="bold", ha="center")
            ax4.text(78, 0.52, "B", color="#8A8D91", fontsize=10.5, fontweight="bold", ha="center")
            ax4.set_ylim(0, 1.5)
            ax4.set_yticks([0, 0.5, 1, 1.5])
            ax4.set_yticklabels(["0", "0.5", "1", "1.5"], fontsize=8.8)
        elif r == 1:
            q_si = np.interp(sq, [0, 20, 42, 58, 74, 100], [0, 0.30, 0.63, 0.82, 1.04, 1.13])
            q_gr = np.interp(sq, [0, 20, 42, 58, 74, 88, 100], [0, 0.04, 0.09, 0.19, 0.28, 0.46, 0.63])
            ax4.plot(sq, q_si, color=c["blue"], lw=1.35)
            ax4.plot(sq, q_gr, color=c["gr_light"], lw=1.25)
            ax4.text(32, 0.78, "A", color=c["blue"], fontsize=10.5, fontweight="bold", ha="center")
            ax4.text(76, 0.18, "B", color="#8A8D91", fontsize=10.5, fontweight="bold", ha="center")
            ax4.set_ylim(0, 1.18)
            ax4.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
            ax4.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1"], fontsize=8.8)
        elif r == 2:
            q_si_bol = np.interp(sq, [0, 10, 20, 32, 48, 70, 100], [0, 0.14, 0.25, 0.31, 0.34, 0.35, 0.35])
            q_si_aged = np.interp(sq, [0, 12, 22, 34, 52, 70, 100], [0, 0.07, 0.19, 0.29, 0.33, 0.34, 0.35])
            q_gr = np.interp(sq, [0, 14, 30, 48, 70, 100], [0, 0.12, 0.31, 0.60, 0.94, 1.42])
            ax4.plot(sq, q_si_bol, color=c["blue"], lw=1.0, ls="--", alpha=0.85, label="初始态 A")
            ax4.plot(sq, q_si_aged, color=c["blue"], lw=1.35, label="老化态 A")
            ax4.plot(sq, q_gr, color=c["gr_light"], lw=1.25)
            ax4.text(76, 0.78, "B", color="#8A8D91", fontsize=10.5, fontweight="bold", ha="center")
            ax4.text(44, 0.16, "延迟", color=c["black"], fontsize=8.6, ha="center", va="center")
            ax4.annotate("", xy=(25, 0.16), xytext=(2, 0.16), arrowprops=dict(arrowstyle="->", color="#222222", lw=1.1))
            leg = ax4.legend(loc="upper left", frameon=False, fontsize=8.2, handlelength=1.4, borderaxespad=0.35, labelspacing=0.25)
            for txt in leg.get_texts():
                txt.set_color(c["blue"])
            ax4.set_ylim(0, 1.5)
            ax4.set_yticks([0, 0.5, 1, 1.5])
            ax4.set_yticklabels(["0", "0.5", "1", "1.5"], fontsize=8.8)
        else:
            q_si = np.interp(sq, [0, 16, 30, 44, 65, 100], [0, 0.16, 0.30, 0.42, 0.45, 0.46])
            q_gr = np.interp(sq, [0, 15, 32, 48, 70, 100], [0, 0.08, 0.24, 0.48, 0.82, 1.29])
            ax4.plot(sq, q_si, color=c["blue"], lw=1.35)
            ax4.plot(sq, q_gr, color=c["gr_light"], lw=1.25)
            ax4.text(68, 0.28, "A", color=c["blue"], fontsize=10.5, fontweight="bold", ha="center")
            ax4.text(70, 0.96, "B", color="#8A8D91", fontsize=10.5, fontweight="bold", ha="center")
            ax4.set_ylim(0, 1.5)
            ax4.set_yticks([0, 0.5, 1, 1.5])
            ax4.set_yticklabels(["0", "0.5", "1", "1.5"], fontsize=8.8)

        ax4.set_xlim(0, 100)
        ax4.set_xticks([0, 50, 100])
        ax4.set_xticklabels(["0", "50", "100"], fontsize=9.0)
        ax4.set_ylabel("Q [Ah]", fontsize=9.5, color=c["black"], labelpad=3)
        ax4.tick_params(axis="both", direction="in", length=3, top=True, right=True)
        for sp in ("top", "right", "bottom", "left"):
            ax4.spines[sp].set_color("#222222")
        if r == 3:
            ax4.set_xlabel("荷电状态 [%]", fontsize=9.8, color=c["black"], labelpad=3)

    # =========================================================================
    # Continuous stepped dashed gray connector across ICA rows A -> B -> C -> D
    # =========================================================================
    for r in range(3):
        ax_top = ica_axes[r]
        ax_bot = ica_axes[r + 1]
        x_top = splits[r]
        x_bot = splits[r + 1]
        p_top = ax_top.transData.transform((x_top, 0.0))
        p_bot = ax_bot.transData.transform((x_bot, 100.0))
        inv = fig.transFigure.inverted()
        ft = inv.transform(p_top)
        fb = inv.transform(p_bot)
        ymid = 0.5 * (ft[1] + fb[1])
        line = plt.Line2D(
            [ft[0], ft[0], fb[0], fb[0]],
            [ft[1], ymid, ymid, fb[1]],
            transform=fig.transFigure,
            color=c["dash"],
            ls="--",
            lw=1.0,
            zorder=15,
        )
        fig.add_artist(line)

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "out.png"
    )
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
