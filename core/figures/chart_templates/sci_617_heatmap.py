import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, to_hex
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=float)


def _blend_hex(c1: str, c2: str, t: float) -> str:
    rgb = (1.0 - t) * _hex_to_rgb(c1) + t * _hex_to_rgb(c2)
    return to_hex(np.clip(rgb, 0.0, 1.0))


def _resolve_colors():
    """Return MIC level color map dict, inactive color, and HC50 gradient cmap."""
    # Exact reference colors sampled from 11716_matter_Fig3.jpg & swatches
    mic_levels = [32, 48, 64, 96, 128, 192, 256, 384, 512, "inactive"]
    default_mic = {
        32: "#A5C832",
        48: "#87C75A",
        64: "#0EA65A",
        96: "#1A8B7A",
        128: "#336B87",
        192: "#2E4E96",
        256: "#43387C",
        384: "#421B57",
        512: "#050505",
        "inactive": "#8E8E8E",
    }
    default_hc_top = "#FFFFFF"
    default_hc_mid = "#E5A69D"
    default_hc_bot = "#CB4C3A"

    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if not (env_pal or env_custom or env_cmap):
        hc_cmap = LinearSegmentedColormap.from_list(
            "hc_default", [default_hc_top, default_hc_mid, default_hc_bot], N=256
        )
        return mic_levels, default_mic, hc_cmap

    # Theme recolor mode (ensures strong contrast diff >= 0.15)
    pal = list(get_palette("auto"))
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        vals = np.linspace(0.95, 0.06, 9)
        mic_colors = {lvl: to_hex(cmap(v)) for lvl, v in zip(mic_levels[:9], vals)}
        mic_colors["inactive"] = to_hex(cmap(0.28)) if len(pal) < 8 else _blend_hex(pal[3], "#DCE3EA", 0.55)
        hc_end = pal[0] if pal else to_hex(cmap(0.88))
        # Ensure HC50 end hue differs strongly from default coral red #CB4C3A
        if np.linalg.norm(_hex_to_rgb(hc_end) - _hex_to_rgb(default_hc_bot)) < 0.25 and len(pal) > 1:
            hc_end = pal[1]
        hc_cmap = LinearSegmentedColormap.from_list(
            "hc_recolor", ["#FFFFFF", _blend_hex("#FFFFFF", hc_end, 0.45), hc_end], N=256
        )
    else:
        ext = pal
        while len(ext) < 10:
            ext = ext + pal
        mic_colors = {lvl: ext[i] for i, lvl in enumerate(mic_levels)}
        hc_end = ext[1] if len(ext) > 1 else ext[0]
        hc_cmap = LinearSegmentedColormap.from_list(
            "hc_recolor_pal", ["#FFFFFF", _blend_hex("#FFFFFF", hc_end, 0.45), hc_end], N=256
        )
    return mic_levels, mic_colors, hc_cmap


def _fmt_formula(text: str, bold: bool = False) -> str:
    """Convert compact composition string like 'Gea40Olam10Mo50' into upright sans-serif subscript mathtext."""
    out = []
    i = 0
    n = len(text)
    while i < n:
        if text[i].isdigit():
            j = i
            while j < n and text[j].isdigit():
                j += 1
            if bold:
                out.append(rf"_{{\mathbf{{{text[i:j]}}}}}")
            else:
                out.append(f"_{{{text[i:j]}}}")
            i = j
        else:
            j = i
            while j < n and not text[j].isdigit():
                j += 1
            chunk = text[i:j]
            if bold:
                out.append(rf"\mathbf{{{chunk}}}")
            else:
                out.append(rf"\mathrm{{{chunk}}}")
            i = j
    return f"${''.join(out)}$"


def build_figure(out_png: Path) -> None:
    mic_levels, mic_colors, hc_cmap = _resolve_colors()

    # Data rows: (group_name, formula, mic_level, hc_intensity [0=white >4000, 1=deep red <500], is_bold)
    groups = [
        (
            "多样性\n样本",
            [
                ("Gea40Olam10Mo50", "inactive", 0.56, False),
                ("Gea80Phe5Mo15", "inactive", 0.96, False),
                ("Gea5Phe25Mo50Mep20", "inactive", 0.30, False),
                ("Tma50Do5Mo40Mep5", "inactive", 0.0, False),
                ("Tma70Phe20Olam5Mep5", 128, 0.0, False),
            ],
        ),
        (
            "不确定性\n样本\n(第1轮)",
            [
                ("Tma75Do25", 64, 0.0, True),
                ("Gea10Olam30Mo60", "inactive", 0.0, False),
                ("Tma55Ni25Phe20", "inactive", 0.0, False),
                ("Tma55Bam40Oct5", 32, 0.96, False),
                ("Tma17Phe23Oct5Mo55", "inactive", 0.0, False),
                ("Tma45Gea10Phe20Olam25", "inactive", 0.50, False),
                ("Tma35Gea20Ni35Tmb10", 64, 0.90, False),
                ("Tma35Phe35Olam10Mo20", 128, 0.0, False),
                ("Tma38Gea17Tmb8Mo37", 256, 0.96, False),
                ("Tma30Gea20Ni20Olam25Mo5", 256, 0.0, False),
            ],
        ),
        (
            "不确定性\n样本\n(第2轮)",
            [
                ("Tma90Do10", 256, 0.0, False),
                ("Tma80Phe15Do5", 256, 0.0, False),
                ("Tma85Gea5Phe5Olam5", 128, 0.0, False),
                ("Tma70Ni20Do5Mep5", 192, 0.0, False),
                ("Tma60Phe20Olam5Mo15", 128, 0.0, False),
                ("Tma40Phe5Do5Mo50", "inactive", 0.0, False),
                ("Tma70Gea10Oct15Tmb5", 192, 0.96, False),
                ("Tma65Do5Bam5Mo20", 256, 0.0, False),
                ("Tma25Gea5Phe15Bam30Mo25", 512, 0.0, False),
                ("Tma70Phe5Olam10Bmam10Mep5", 64, 0.0, False),
            ],
        ),
        (
            "开发优化\n样本",
            [
                ("Tma55Phe15Oct15Olam10Mep5", 64, 0.0, False),
                ("Tma60Phe20Oct10Olam10", 48, 0.0, False),
                ("Tma55Gea5Phe15Oct5Olam10Mo10", 48, 0.0, False),
                ("Tma45Gea15Phe25Olam10Mo5", 48, 0.30, False),
                ("Tma30Gea15Phe25Oct10Olam10Mo10", 48, 0.0, False),
                ("Tma65Phe25Olam10", 64, 0.0, False),
                ("Tma50Phe30Oct5Olam10Mo5", 48, 0.0, False),
                ("Tma40Gea10Phe30Oct5Olam10Mo5", 64, 0.0, False),
                ("Tma60Gea5Phe15Oct5Olam10Mo5", 64, 0.0, False),
                ("Tma40Gea15Phe25Oct5Olam15", 64, 0.0, False),
            ],
        ),
    ]

    total_rows = sum(len(items) for _, items in groups)  # 35

    # Match exact reference aspect ratio: 2947 x 3502 -> AR = 0.8415
    fig = plt.figure(figsize=(8.415, 10.0), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Reference geometry (normalized to figure)
    x_tbl_l = 0.115
    x_lbl_r = 0.478
    x_mic_r = 0.632
    x_hc_r = 0.786

    y_top = 0.960
    y_bot = 0.014
    row_h = (y_top - y_bot) / total_rows

    # Draw column headers
    hdr_y = y_top + 0.010
    ax.text(
        (x_lbl_r + x_mic_r) / 2.0,
        hdr_y,
        "阈值指标 (M1)",
        ha="center",
        va="bottom",
        fontsize=13.2,
        fontweight="bold",
        color="#111111",
    )
    ax.text(
        (x_mic_r + x_hc_r) / 2.0,
        hdr_y,
        r"$\mathbf{S_{50}}$",
        ha="center",
        va="bottom",
        fontsize=14.2,
        fontweight="bold",
        color="#111111",
        math_fontfamily="dejavusans",
    )

    # Populate heatmap rows and labels
    r_idx = 0
    divider_ys = [y_top]
    for g_label, items in groups:
        g_start = r_idx
        for formula, mic_val, hc_val, is_bold in items:
            y1 = y_top - r_idx * row_h
            y0 = y1 - row_h
            ym = 0.5 * (y0 + y1)

            # MIC cell
            m_col = mic_colors[mic_val]
            ax.add_patch(
                mpatches.Rectangle(
                    (x_lbl_r, y0),
                    x_mic_r - x_lbl_r,
                    row_h + 0.0003,
                    facecolor=m_col,
                    edgecolor="none",
                    zorder=2,
                )
            )

            # HC50 cell
            h_col = "#FFFFFF" if hc_val <= 0.0 else to_hex(hc_cmap(hc_val))
            ax.add_patch(
                mpatches.Rectangle(
                    (x_mic_r, y0),
                    x_hc_r - x_mic_r,
                    row_h + 0.0003,
                    facecolor=h_col,
                    edgecolor="none",
                    zorder=2,
                )
            )

            # Row formula label (right aligned, upright sans-serif subscripts)
            lbl = _fmt_formula(formula, bold=is_bold)
            ax.text(
                x_lbl_r - 0.011,
                ym,
                lbl,
                ha="right",
                va="center",
                fontsize=12.2 if is_bold else 11.9,
                fontweight="bold" if is_bold else "normal",
                color="#000000" if is_bold else "#111111",
                math_fontfamily="dejavusans",
                zorder=4,
            )
            r_idx += 1

        g_end = r_idx
        gy_top = y_top - g_start * row_h
        gy_bot = y_top - g_end * row_h
        divider_ys.append(gy_bot)

        # Group label on the far left
        ax.text(
            x_tbl_l * 0.49,
            0.5 * (gy_top + gy_bot),
            g_label,
            ha="center",
            va="center",
            fontsize=11.8,
            color="#111111",
            linespacing=1.30,
            zorder=4,
        )

    # Crisp table grid borders (outer box, vertical column dividers, horizontal group dividers)
    lw_border = 1.25
    for y_div in divider_ys:
        ax.plot([x_tbl_l, x_hc_r], [y_div, y_div], color="#111111", linewidth=lw_border, zorder=5)
    for x_v in (x_tbl_l, x_lbl_r, x_mic_r, x_hc_r):
        ax.plot([x_v, x_v], [y_bot, y_top], color="#111111", linewidth=lw_border, zorder=5)

    # Subtle outer frame for colorbars
    cb_x0 = 0.882
    cb_w = 0.036

    # Top colorbar: discrete MIC (M1)
    mic_cb_top = 0.905
    mic_cb_bot = 0.490
    mic_cb_h = mic_cb_top - mic_cb_bot
    swatch_h = mic_cb_h / len(mic_levels)

    ax.text(
        cb_x0 + cb_w * 0.85,
        mic_cb_top + 0.015,
        "M1 (μg/mL)",
        ha="center",
        va="bottom",
        fontsize=12.0,
        color="#111111",
    )

    for i, lvl in enumerate(mic_levels):
        sy1 = mic_cb_top - i * swatch_h
        sy0 = sy1 - swatch_h
        ax.add_patch(
            mpatches.Rectangle(
                (cb_x0, sy0),
                cb_w,
                swatch_h + 0.0003,
                facecolor=mic_colors[lvl],
                edgecolor="none",
                zorder=2,
            )
        )
        lbl_str = "无响应" if lvl == "inactive" else str(lvl)
        ax.text(
            cb_x0 + cb_w + 0.009,
            0.5 * (sy0 + sy1),
            lbl_str,
            ha="left",
            va="center",
            fontsize=11.4,
            color="#111111",
        )

    ax.add_patch(
        mpatches.Rectangle(
            (cb_x0, mic_cb_bot),
            cb_w,
            mic_cb_h,
            facecolor="none",
            edgecolor="#111111",
            linewidth=1.15,
            zorder=5,
        )
    )

    # Bottom colorbar: continuous HC50 (S50)
    hc_cb_top = 0.415
    hc_cb_bot = 0.018
    hc_cb_h = hc_cb_top - hc_cb_bot

    ax.text(
        cb_x0 + cb_w * 0.85,
        hc_cb_top + 0.015,
        r"$\mathrm{S_{50}}$ (μg/mL)",
        ha="center",
        va="bottom",
        fontsize=12.0,
        color="#111111",
        math_fontfamily="dejavusans",
    )

    # Draw smooth vertical gradient with imshow inside figure-exact extent
    grad = np.linspace(0.0, 1.0, 256).reshape(256, 1)
    ax.imshow(
        grad,
        aspect="auto",
        cmap=hc_cmap,
        vmin=0.0,
        vmax=1.0,
        extent=[cb_x0, cb_x0 + cb_w, hc_cb_bot, hc_cb_top],
        origin="upper",
        zorder=2,
    )
    ax.add_patch(
        mpatches.Rectangle(
            (cb_x0, hc_cb_bot),
            cb_w,
            hc_cb_h,
            facecolor="none",
            edgecolor="#111111",
            linewidth=1.15,
            zorder=5,
        )
    )

    ax.text(
        cb_x0 + cb_w + 0.009,
        hc_cb_top - 0.004,
        ">4000",
        ha="left",
        va="center",
        fontsize=11.4,
        color="#111111",
    )
    ax.text(
        cb_x0 + cb_w + 0.009,
        0.5 * (hc_cb_bot + hc_cb_top),
        "2000",
        ha="left",
        va="center",
        fontsize=11.4,
        color="#111111",
    )
    ax.text(
        cb_x0 + cb_w + 0.009,
        hc_cb_bot + 0.004,
        "<500",
        ha="left",
        va="center",
        fontsize=11.4,
        color="#111111",
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.03, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    build_figure(out_png)


if __name__ == "__main__":
    main()
