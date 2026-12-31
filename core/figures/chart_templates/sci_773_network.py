# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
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


def _blend_with_white(hex_color: str, alpha: float) -> str:
    """Blend a hex color toward white for pale secondary annotation states."""
    hc = hex_color.lstrip("#")
    r, g, b = int(hc[0:2], 16), int(hc[2:4], 16), int(hc[4:6], 16)
    rn = int(round(r * alpha + 255 * (1.0 - alpha)))
    gn = int(round(g * alpha + 255 * (1.0 - alpha)))
    bn = int(round(b * alpha + 255 * (1.0 - alpha)))
    return f"#{rn:02X}{gn:02X}{bn:02X}"


def _build_colors():
    """Return original reference colors unless NMA theme recolor env vars are set."""
    recolor_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    recolor_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor_cmap:
        cmap = plt.get_cmap(recolor_cmap)
        stops = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.12, 0.90, 11)]
        return {
            "arm_l": stops[0],
            "arm_r": stops[8],
            "site_main": stops[5],
            "site_alt": _blend_with_white(stops[5], 0.30),
            "resp_main": stops[7],
            "resp_alt": _blend_with_white(stops[7], 0.35),
            "bg": _blend_with_white(stops[4], 0.16),
            "events": {
                "P": stops[1],
                "Y": stops[9],
                "O": stops[6],
                "Pk": stops[4],
                "K": "#1A1A1A",
                "B": stops[2],
                "G": stops[3],
                "R": stops[10],
            },
        }

    if recolor_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 10:
            pal.extend(pal)
        return {
            "arm_l": pal[0],
            "arm_r": pal[1],
            "site_main": pal[2],
            "site_alt": _blend_with_white(pal[2], 0.28),
            "resp_main": pal[3],
            "resp_alt": _blend_with_white(pal[3], 0.34),
            "bg": _blend_with_white(pal[4], 0.14),
            "events": {
                "P": pal[0],
                "Y": pal[5],
                "O": pal[3],
                "Pk": pal[2],
                "K": pal[6],
                "B": pal[1],
                "G": pal[4],
                "R": pal[7],
            },
        }

    return {
        "arm_l": "#17682D",
        "arm_r": "#2E529E",
        "site_main": "#F29DB4",
        "site_alt": "#FCE0DD",
        "resp_main": "#F7B55B",
        "resp_alt": "#FCE4A0",
        "bg": "#E5E5E5",
        "events": {
            "P": "#94509B",
            "Y": "#F3E72F",
            "O": "#F07E1B",
            "Pk": "#EA82B3",
            "K": "#000000",
            "B": "#294C9B",
            "G": "#4FAF4B",
            "R": "#E41E1F",
        },
    }


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Exact column split from reference: 35 left + 15 right = 50 samples
    n_left = 35
    n_right = 15
    n_total = n_left + n_right

    # Top annotation tracks (1 = alternate/pale state, 0 = main state)
    # Track 1: Arm (0 = left arm green, 1 = right arm blue)
    arm_state = [0] * n_left + [1] * n_right

    # Track 2: Sampling site (1 = alternate pale pink)
    site_state = [0] * n_total
    for idx in (14, 18, 28, n_left + 11):
        site_state[idx] = 1

    # Track 3: Response status (1 = alternate pale yellow)
    resp_state = [0] * n_total
    left_alt = [2, 3, 8, 9, 23, 28, 31, 32]
    right_alt = [0, 2, 4, 9, 10]
    for idx in left_alt:
        resp_state[idx] = 1
    for idx in right_alt:
        resp_state[n_left + idx] = 1

    # 6 functional groups, 18 desensitized features (exact sparse event map verified from reference)
    # Each entry: (group_label, [(feature_name, pct_label, {col_idx: event_code}), ...])
    groups = [
        (
            "通路 A",
            [
                ("特征 A1", "18%", {2: "P", 3: "P", 12: "P", 13: "P", 14: "P", 15: "P", 20: "P", 21: "P", 44: "P"}),
                ("特征 A2", "14%", {17: "Pk", 22: "Y", 23: "P", 24: "G", 35: "Y", 37: "P", 41: "G"}),
            ],
        ),
        (
            "通路 B",
            [
                ("特征 B1", "8%", {17: "Pk", 22: "Pk", 25: "Y", 26: "O"}),
                ("特征 B2", "4%", {25: "Y", 44: "Y"}),
                ("特征 B3", "2%", {45: "Pk"}),
                ("特征 B4", "2%", {29: "Pk"}),
            ],
        ),
        (
            "通路 C",
            [
                ("特征 C1", "2%", {0: "O"}),
                ("特征 C2", "2%", {5: "K"}),
            ],
        ),
        (
            "周期调控",
            [
                (
                    "核心 D1",
                    "36%",
                    {
                        0: "P", 1: "P", 2: "P", 3: "P", 4: "O", 5: "K",
                        6: "P", 7: "P", 8: "P", 9: "K", 10: "O", 11: "P",
                        35: "O", 36: "Y", 37: "P", 38: "P", 39: "O", 40: "B",
                    },
                ),
                ("核心 D2", "2%", {6: "Y"}),
                ("核心 D3", "2%", {30: "R"}),
                ("核心 D4", "2%", {6: "B"}),
            ],
        ),
        (
            "通道 P",
            [
                ("节点 P1", "18%", {2: "P", 3: "Y", 4: "K", 17: "B", 18: "P", 19: "B", 36: "Y", 42: "P", 43: "P"}),
                ("节点 P2", "4%", {20: "P", 28: "P"}),
                ("节点 P3", "2%", {12: "P"}),
                ("节点 P4", "2%", {4: "R"}),
            ],
        ),
        (
            "通道 W",
            [
                ("因子 W1", "18%", {0: "O", 1: "Pk", 12: "Y", 13: "Y", 14: "O", 15: "Pk", 16: "Y", 35: "O", 41: "Y"}),
                ("因子 W2", "6%", {5: "P", 20: "P", 27: "P"}),
            ],
        ),
    ]

    # Reference geometry (1549 x 830 pixels, AR = 1.866)
    fig_w, fig_h = 15.49, 8.30
    ref_w, ref_h = 1549.0, 830.0
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Full-canvas axes in pixel coordinates (y=0 at top, y=ref_h at bottom)
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax.set_xlim(0.0, ref_w)
    ax.set_ylim(ref_h, 0.0)
    ax.set_xticks([])
    ax.set_yticks([])

    # Invisible corner anchors to lock aspect ratio when bbox_inches="tight" is used
    ax.plot([0.5, ref_w - 0.5], [0.5, ref_h - 0.5], alpha=0.0, lw=0)

    colors = _build_colors()

    # Exact horizontal geometry from reference
    lx0, lx1 = 298.0, 1015.0
    rx0, rx1 = 1022.0, 1331.0
    col_step_l = (lx1 - lx0) / n_left
    col_step_r = (rx1 - rx0) / n_right
    tile_gap_x = 4.2
    tile_w_l = col_step_l - tile_gap_x
    tile_w_r = col_step_r - tile_gap_x

    def col_x_bar(i: int):
        if i < n_left:
            return lx0 + i * col_step_l, col_step_l + 0.15
        j = i - n_left
        return rx0 + j * col_step_r, col_step_r + 0.15

    def col_x_tile(i: int):
        if i < n_left:
            return lx0 + i * col_step_l + tile_gap_x * 0.5, tile_w_l
        j = i - n_left
        return rx0 + j * col_step_r + tile_gap_x * 0.5, tile_w_r

    # Top panel tag "e"
    ax.text(
        76.0, 74.0, "e",
        fontsize=22, fontweight="bold", color="#111111",
        ha="center", va="center",
    )

    # Top 3 contiguous annotation bars (total height 80..159)
    bar_y0 = 80.0
    bar_h = 26.5
    for i in range(n_total):
        bx, bw = col_x_bar(i)
        c_arm = colors["arm_l"] if arm_state[i] == 0 else colors["arm_r"]
        c_site = colors["site_main"] if site_state[i] == 0 else colors["site_alt"]
        c_resp = colors["resp_main"] if resp_state[i] == 0 else colors["resp_alt"]
        ax.add_patch(Rectangle((bx, bar_y0), bw, bar_h, facecolor=c_arm, edgecolor="none", lw=0))
        ax.add_patch(Rectangle((bx, bar_y0 + bar_h), bw, bar_h, facecolor=c_site, edgecolor="none", lw=0))
        ax.add_patch(Rectangle((bx, bar_y0 + 2.0 * bar_h), bw, bar_h, facecolor=c_resp, edgecolor="none", lw=0))

    # Annotation bar labels (right side)
    label_x_right = 1350.0
    ax.text(label_x_right, bar_y0 + 0.5 * bar_h, "分组", fontsize=15.2, color="#111111", ha="left", va="center")
    ax.text(label_x_right, bar_y0 + 1.5 * bar_h, "采样位点", fontsize=15.2, color="#111111", ha="left", va="center")
    ax.text(label_x_right, bar_y0 + 2.5 * bar_h, "完全响应", fontsize=15.2, color="#111111", ha="left", va="center")

    # Matrix rows
    cur_y = 171.0
    row_h = 23.8
    row_gap = 6.9
    group_gap = 16.5
    pct_x = 289.0
    group_label_x = 240.0

    ev_colors = colors["events"]
    for gi, (g_name, rows) in enumerate(groups):
        g_start = cur_y
        for r_idx, (feat_name, pct_str, events) in enumerate(rows):
            ym = cur_y + 0.5 * row_h

            # Background tiles + event overlays
            for ci in range(n_total):
                tx, tw = col_x_tile(ci)
                code = events.get(ci)
                fc = ev_colors[code] if code is not None else colors["bg"]
                ax.add_patch(Rectangle((tx, cur_y), tw, row_h, facecolor=fc, edgecolor="none", lw=0))

            # Left percentage label
            ax.text(
                pct_x, ym, pct_str,
                fontsize=13.4, color="#111111",
                ha="right", va="center",
            )
            # Right feature label
            ax.text(
                label_x_right, ym, feat_name,
                fontsize=14.8, color="#111111",
                ha="left", va="center",
            )

            cur_y += row_h
            if r_idx < len(rows) - 1:
                cur_y += row_gap

        g_end = cur_y
        ax.text(
            group_label_x, 0.5 * (g_start + g_end), g_name,
            fontsize=15.2, color="#111111",
            ha="right", va="center",
        )
        if gi < len(groups) - 1:
            cur_y += group_gap

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
