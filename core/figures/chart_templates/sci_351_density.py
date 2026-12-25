# -*- coding: utf-8 -*-
"""1:1 replicated Nature-style high-density swimmer timeline plot (d00351)."""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.patheffects as pe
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


def _build_colors():
    """Return color mapping; respects NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(env_pal or env_custom or env_cmap)

    if not recolor:
        return {
            "bg_band": "#EFEFEF",
            "tri_init": "#1E78B4",
            "tri_post": "#A61C2E",
            "plan_base": "#A4A8A6",
            "plan_combo": "#29ABE2",
            "channel_syn": "#1B75BC",
            "plan_aux": "#58595B",
            "reg_a": "#1B6B3A",
            "reg_b": "#8CC63F",
            "reg_c": "#00A99D",
            "struct_a": "#F7941D",
            "struct_b": "#8E2D8C",
            "ev_revert": "#F05A28",
            "ev_stop": "#3C3E40",
            "badge_pr": "#2F78A8",
            "badge_sd": "#4C7D9B",
            "badge_pd": "#C84B3E",
            "badge_cr": "#3B627E",
            "line_col": "#3D3F41",
            "text_col": "#1A1A1A",
        }

    # Theme recolor mode: swap all discrete hues (and tint band bg slightly if cmap given)
    pal = list(get_palette("auto"))
    if len(pal) < 10:
        if env_cmap:
            cm = plt.get_cmap(env_cmap)
            pal = [matplotlib.colors.to_hex(cm(v)) for v in np.linspace(0.08, 0.92, 12)]
        else:
            pal = (pal * 3)[:12]
    cm_bg = plt.get_cmap(env_cmap) if env_cmap else None
    band_col = matplotlib.colors.to_hex(cm_bg(0.18)) if cm_bg is not None else pal[0]
    # Blend band_col softly with white so bars remain legible while shifting hue clearly
    rgb = np.array(matplotlib.colors.to_rgb(band_col)) * 0.24 + 0.76
    band_hex = matplotlib.colors.to_hex(rgb)

    return {
        "bg_band": band_hex,
        "tri_init": pal[0],
        "tri_post": pal[3],
        "plan_base": pal[2],
        "plan_combo": pal[1],
        "channel_syn": pal[4],
        "plan_aux": pal[5],
        "reg_a": pal[6],
        "reg_b": pal[7],
        "reg_c": pal[8 % len(pal)],
        "struct_a": pal[9 % len(pal)],
        "struct_b": pal[0],
        "ev_revert": pal[3],
        "ev_stop": pal[5],
        "badge_pr": pal[4],
        "badge_sd": pal[6],
        "badge_pd": pal[0],
        "badge_cr": pal[2],
        "line_col": pal[5],
        "text_col": "#141414",
    }


# Schema per row:
# (id, end_x, dashed, bars, events, tris, badges)
# bar: (start, end, key)
# event: (x, key)   key in {"ev_revert", "ev_stop"}
# tri: (x, key)     key in {"tri_init", "tri_post"}
# badge: (x, text, badge_key)
LEFT_GROUPS = [
    (
        "数据缺失组",
        [
            ("S02513", 38, True, [(10, 34, "plan_base")], [], [(5, "tri_init"), (24, "tri_post"), (32, "tri_post")], []),
            ("S02806", 92, True, [(12, 30, "plan_base"), (38, 72, "plan_base")], [], [(4, "tri_init")], []),
        ],
    ),
    (
        "间隔 < 45 天",
        [
            ("S03199", 118, False, [(0, 10, "struct_b")], [(118, "ev_stop")], [(5, "tri_post")], []),
            ("S02500", 38, False, [(8, 22, "plan_base")], [(14, "ev_revert"), (38, "ev_stop")], [(5, "tri_init"), (12, "tri_post")], []),
            ("S02525", 52, False, [(8, 28, "plan_base")], [(52, "ev_stop")], [(4, "tri_init"), (16, "tri_init"), (22, "tri_post")], []),
            ("S02608", 48, False, [(5, 22, "plan_base")], [(48, "ev_stop")], [(3, "tri_init"), (13, "tri_post"), (21, "tri_post")], []),
            ("S02782", 198, True, [(10, 88, "plan_base"), (116, 168, "plan_aux")], [(109, "ev_revert")], [(98, "tri_post"), (108, "tri_post")], [(54, "偏离", "badge_pd")]),
            ("S02917", 405, False, [(8, 98, "plan_base"), (198, 322, "channel_syn")], [(122, "ev_revert"), (405, "ev_stop")], [(6, "tri_init")], [(82, "偏离", "badge_pd")]),
            ("S03213", 144, False, [(16, 106, "plan_combo"), (108, 118, "channel_syn")], [(108, "ev_revert"), (144, "ev_stop")], [(5, "tri_init"), (113, "tri_post")], [(68, "偏离", "badge_pd")]),
            ("S02790", 130, False, [(25, 110, "plan_base")], [(38, "ev_revert"), (130, "ev_stop")], [(0, "tri_init"), (32, "tri_init")], [(78, "偏离", "badge_pd")]),
            ("S02751", 285, True, [(92, 185, "plan_base"), (204, 222, "channel_syn")], [(194, "ev_revert")], [(6, "tri_init"), (212, "tri_post")], [(138, "达/偏", "badge_pr")]),
            ("S02764", 452, False, [(36, 170, "plan_base"), (198, 222, "channel_syn")], [(170, "ev_revert"), (305, "ev_revert"), (452, "ev_stop")], [(6, "tri_init"), (328, "tri_post")], [(122, "偏离", "badge_pd"), (212, "达标", "badge_pr")]),
            ("S02841", 122, False, [(18, 42, "plan_combo"), (42, 92, "plan_base"), (98, 112, "channel_syn")], [(122, "ev_stop")], [(16, "tri_init"), (30, "tri_init")], [(68, "偏离", "badge_pd")]),
            ("S02769", 325, True, [(22, 122, "plan_base"), (142, 165, "reg_a"), (182, 222, "reg_b")], [(124, "ev_revert")], [(8, "tri_init"), (280, "tri_post")], [(88, "偏离", "badge_pd")]),
        ],
    ),
    (
        "间隔 < 90 天",
        [
            ("S02718", 228, False, [(22, 178, "plan_base"), (188, 200, "channel_syn")], [(164, "ev_revert"), (228, "ev_stop")], [(6, "tri_init"), (195, "tri_post")], [(98, "达/偏", "badge_pr")]),
            ("S02562", 408, False, [(20, 172, "plan_base"), (202, 368, "channel_syn"), (380, 386, "reg_a")], [(176, "ev_revert"), (408, "ev_stop")], [(2, "tri_init"), (302, "tri_post"), (312, "tri_post")], [(122, "达标", "badge_pr"), (278, "达标", "badge_pr")]),
            ("S02730", 312, False, [(22, 180, "plan_base"), (200, 290, "plan_aux")], [(178, "ev_revert"), (312, "ev_stop")], [(4, "tri_init"), (24, "tri_init")], [(102, "达标", "badge_pr")]),
            ("S02671", 168, True, [(22, 95, "plan_base"), (95, 118, "reg_b"), (126, 136, "reg_a"), (148, 162, "reg_a")], [(136, "ev_revert"), (156, "ev_stop")], [(142, "tri_post"), (149, "tri_post")], [(62, "达/偏", "badge_pr")]),
            ("S02658", 188, False, [(25, 158, "plan_base")], [(188, "ev_stop")], [(6, "tri_init"), (20, "tri_init")], [(98, "达/偏", "badge_pr")]),
            ("S02521", 282, False, [(18, 148, "plan_combo"), (215, 248, "reg_b"), (248, 260, "reg_a")], [(195, "ev_revert"), (282, "ev_stop")], [(5, "tri_init"), (18, "tri_init")], [(126, "达标", "badge_pr")]),
            ("S03116", 435, True, [(18, 182, "plan_base"), (198, 338, "channel_syn"), (365, 412, "plan_aux")], [(182, "ev_revert")], [(5, "tri_init")], [(110, "达标", "badge_pr"), (222, "偏离", "badge_pd")]),
            ("S02725", 330, False, [(15, 175, "plan_base"), (208, 232, "reg_b"), (242, 248, "reg_a"), (282, 294, "channel_syn"), (298, 308, "plan_aux"), (312, 318, "channel_syn")], [(182, "ev_revert"), (330, "ev_stop")], [(262, "tri_post")], [(136, "达/偏", "badge_pr")]),
            ("S03325", 592, True, [(0, 170, "plan_base"), (185, 205, "reg_b"), (282, 578, "channel_syn")], [(165, "ev_revert")], [(-4, "tri_init")], [(88, "达标", "badge_pr"), (228, "偏离", "badge_pd"), (345, "达标", "badge_pr")]),
            ("S03727", 490, True, [(10, 118, "plan_base"), (124, 156, "reg_b"), (238, 358, "plan_aux"), (450, 465, "channel_syn")], [(168, "ev_revert")], [(178, "tri_post"), (188, "tri_post")], [(68, "达标", "badge_pr"), (332, "达标", "badge_pr")]),
            ("S02741", 242, False, [(12, 145, "plan_base"), (170, 198, "channel_syn")], [(155, "ev_revert"), (242, "ev_stop")], [(4, "tri_init"), (185, "tri_post")], [(62, "达/偏", "badge_pr")]),
            ("S02469", 250, False, [(12, 184, "plan_base")], [(194, "ev_revert"), (250, "ev_stop")], [(4, "tri_init"), (190, "tri_post")], [(105, "达标", "badge_pr")]),
            ("S03405", 312, True, [(12, 142, "plan_combo"), (52, 68, "reg_b"), (142, 178, "reg_a"), (205, 240, "channel_syn")], [(195, "ev_revert")], [], [(112, "偏离", "badge_pd")]),
            ("S02883", 240, True, [(10, 130, "plan_base"), (160, 182, "reg_b"), (185, 192, "struct_a")], [(180, "ev_revert")], [(195, "tri_post")], [(72, "达标", "badge_pr")]),
            ("S02699", 405, True, [(12, 222, "plan_base"), (268, 315, "channel_syn"), (348, 360, "channel_syn")], [(238, "ev_revert")], [(245, "tri_post"), (342, "tri_post")], [(130, "稳态", "badge_sd"), (292, "偏离", "badge_pd")]),
            ("S03744", 222, False, [(12, 132, "plan_combo"), (168, 184, "reg_b"), (180, 184, "struct_a"), (186, 194, "reg_a")], [(192, "ev_revert"), (222, "ev_stop")], [(4, "tri_init"), (192, "tri_post")], [(98, "达标", "badge_pr")]),
            ("S02551", 388, False, [(12, 92, "plan_base"), (178, 300, "plan_aux"), (322, 332, "plan_aux")], [(170, "ev_revert"), (388, "ev_stop")], [(176, "tri_init")], [(62, "达标", "badge_pr")]),
            ("S02722", 342, False, [(8, 42, "plan_base"), (42, 68, "reg_a"), (125, 148, "reg_b"), (240, 272, "channel_syn"), (272, 282, "plan_aux")], [(342, "ev_stop")], [(12, "tri_init"), (238, "tri_post")], [(96, "达标", "badge_pr")]),
            ("S02714", 228, False, [(20, 140, "plan_base"), (172, 196, "reg_b"), (198, 208, "struct_a"), (208, 220, "reg_a")], [(200, "ev_revert"), (228, "ev_stop")], [(208, "tri_post")], [(95, "稳态", "badge_sd")]),
        ],
    ),
]

RIGHT_GROUPS = [
    (
        "间隔 < 180 天",
        [
            ("S02496", 220, False, [(10, 135, "plan_base"), (162, 192, "reg_b"), (195, 204, "reg_a")], [(195, "ev_revert"), (220, "ev_stop")], [(0, "tri_init")], [(72, "稳态", "badge_sd")]),
            ("S02881", 240, False, [(12, 138, "plan_base"), (168, 222, "plan_aux")], [(162, "ev_revert"), (240, "ev_stop")], [(0, "tri_init")], [(72, "达标", "badge_pr")]),
            ("S02774", 450, False, [(8, 178, "plan_base"), (48, 72, "reg_b"), (388, 420, "channel_syn"), (432, 444, "plan_aux")], [(228, "ev_revert"), (328, "ev_revert"), (450, "ev_stop")], [(0, "tri_init"), (315, "tri_post")], [(128, "达标", "badge_pr"), (358, "偏离", "badge_pd")]),
            ("S02544", 455, False, [(0, 14, "reg_a"), (25, 190, "plan_base"), (318, 420, "plan_aux"), (438, 444, "reg_a")], [(225, "ev_revert"), (322, "ev_revert"), (455, "ev_stop")], [(332, "tri_post")], [(138, "达标", "badge_pr")]),
            ("S03032", 260, False, [(12, 32, "reg_b"), (32, 178, "plan_base"), (220, 232, "reg_a")], [(232, "ev_revert"), (260, "ev_stop")], [(2, "tri_init"), (240, "tri_post")], [(105, "达标", "badge_pr")]),
            ("S02563", 380, False, [(25, 212, "plan_base"), (216, 250, "reg_a"), (282, 312, "reg_b"), (365, 372, "struct_a")], [(278, "ev_revert"), (380, "ev_stop")], [(0, "tri_init"), (368, "tri_post")], [(135, "达标", "badge_pr")]),
            ("S03324", 342, False, [(12, 165, "plan_base"), (168, 200, "reg_b"), (216, 252, "reg_a"), (265, 305, "plan_aux")], [(215, "ev_revert"), (342, "ev_stop")], [(222, "tri_post")], [(122, "达标", "badge_pr")]),
            ("S02991", 370, False, [(12, 192, "plan_base"), (225, 342, "channel_syn")], [(215, "ev_revert"), (370, "ev_stop")], [(252, "tri_post")], [(92, "达标", "badge_pr")]),
            ("S02724", 358, False, [(12, 170, "plan_base"), (175, 210, "reg_a"), (285, 318, "channel_syn")], [(278, "ev_revert"), (358, "ev_stop")], [(2, "tri_init"), (288, "tri_post")], [(132, "达标", "badge_pr")]),
            ("S03119", 345, True, [(12, 185, "plan_base"), (285, 312, "channel_syn")], [(288, "ev_revert")], [(2, "tri_init"), (292, "tri_post")], [(128, "达标", "badge_pr")]),
            ("S02707", 295, False, [(12, 132, "plan_base"), (235, 265, "channel_syn")], [(205, "ev_revert"), (295, "ev_stop")], [(218, "tri_post")], [(62, "达标", "badge_pr")]),
            ("S02990", 565, True, [(12, 130, "plan_base"), (130, 140, "reg_b"), (302, 545, "channel_syn")], [(282, "ev_revert")], [(-2, "tri_init"), (295, "tri_post")], [(82, "达标", "badge_pr")]),
            ("S03144", 375, True, [(12, 182, "plan_base"), (302, 325, "channel_syn")], [(295, "ev_revert")], [(0, "tri_init"), (302, "tri_post")], [(125, "达标", "badge_pr")]),
            ("S02732", 422, False, [(12, 118, "plan_base"), (255, 298, "channel_syn"), (332, 392, "plan_aux")], [(228, "ev_revert"), (422, "ev_stop")], [(295, "tri_post")], [(62, "达标", "badge_pr"), (276, "偏离", "badge_pd")]),
            ("S03056", 582, False, [(12, 165, "plan_base"), (175, 188, "reg_a"), (328, 535, "plan_base"), (565, 578, "channel_syn")], [(262, "ev_revert"), (542, "ev_revert"), (582, "ev_stop")], [(555, "tri_post"), (568, "tri_post")], [(92, "达标", "badge_pr"), (420, "达标", "badge_pr")]),
            ("S03106", 680, False, [(12, 145, "plan_base"), (162, 182, "reg_b"), (290, 312, "reg_a"), (315, 680, "channel_syn")], [(285, "ev_revert")], [(295, "tri_post")], [(110, "达标", "badge_pr")]),
        ],
    ),
    (
        "间隔 > 180 天",
        [
            ("S02906", 598, False, [(12, 175, "plan_base"), (182, 200, "reg_b"), (302, 412, "plan_aux"), (412, 442, "channel_syn")], [(302, "ev_revert"), (598, "ev_stop")], [], [(95, "达标", "badge_pr"), (402, "达标", "badge_pr")]),
            ("S02731", 748, True, [(12, 65, "plan_base"), (65, 88, "reg_a"), (142, 170, "reg_b"), (472, 705, "channel_syn")], [(368, "ev_revert")], [(-2, "tri_init"), (368, "tri_post"), (462, "tri_post")], [(114, "达标", "badge_pr"), (412, "稳态", "badge_sd")]),
            ("S02618", 445, False, [(0, 195, "plan_base"), (202, 212, "reg_a"), (222, 232, "reg_b"), (380, 410, "plan_aux"), (425, 438, "plan_aux")], [(368, "ev_revert"), (445, "ev_stop")], [(378, "tri_post"), (392, "tri_post")], [(128, "稳态", "badge_sd")]),
            ("S02896", 488, False, [(12, 152, "plan_base"), (152, 222, "reg_a"), (228, 240, "reg_b"), (292, 318, "reg_a"), (385, 415, "plan_aux"), (458, 466, "plan_aux")], [(285, "ev_revert"), (488, "ev_stop")], [(368, "tri_post"), (385, "tri_post")], [(118, "稳态", "badge_sd")]),
            ("S02976", 422, False, [(12, 138, "plan_base"), (138, 165, "reg_a"), (298, 322, "reg_b"), (392, 412, "channel_syn")], [(338, "ev_revert"), (422, "ev_stop")], [(-4, "tri_init"), (355, "tri_post")], [(72, "达标", "badge_pr")]),
            ("S03104", 742, False, [(12, 172, "plan_base"), (182, 190, "reg_b"), (345, 515, "plan_base"), (648, 728, "channel_syn")], [(338, "ev_revert"), (742, "ev_stop")], [(648, "tri_post")], [(132, "达标", "badge_pr"), (542, "达标", "badge_pr")]),
            ("S02912", 822, False, [(12, 152, "plan_base"), (185, 225, "reg_a"), (495, 508, "struct_b"), (565, 588, "reg_b"), (668, 682, "reg_c"), (802, 810, "channel_syn")], [(482, "ev_revert"), (822, "ev_stop")], [(502, "tri_post")], [(82, "达标", "badge_pr")]),
            ("S02775", 1148, False, [(12, 108, "plan_base"), (118, 130, "reg_a"), (565, 578, "channel_syn")], [(542, "ev_revert"), (1148, "ev_stop")], [(565, "tri_post"), (788, "tri_post"), (815, "tri_post")], [(62, "全优", "badge_cr"), (590, "达标", "badge_pr")]),
            ("S02784", 1092, False, [(12, 72, "plan_base"), (72, 82, "reg_a"), (100, 112, "reg_b"), (692, 712, "reg_a"), (870, 972, "channel_syn")], [(675, "ev_revert"), (1092, "ev_stop")], [(860, "tri_post")], [(54, "达标", "badge_pr")]),
        ],
    ),
    (
        "主区调整组",
        [
            ("S03105", 58, True, [(0, 8, "struct_a")], [], [(-6, "tri_init")], []),
            ("S03017", 82, True, [(0, 10, "struct_a")], [], [(-2, "tri_init")], []),
            ("S02783", 662, False, [(0, 122, "plan_base"), (158, 168, "struct_a"), (238, 285, "plan_base"), (305, 342, "reg_a"), (355, 365, "reg_a"), (462, 562, "channel_syn")], [(445, "ev_revert"), (662, "ev_stop")], [(162, "tri_post"), (452, "tri_post"), (458, "tri_post")], []),
            ("S03205", 995, False, [(15, 160, "plan_base"), (25, 35, "reg_b"), (55, 65, "reg_b"), (352, 360, "struct_a"), (368, 380, "struct_b")], [(348, "ev_revert"), (995, "ev_stop")], [(768, "tri_post")], []),
            ("S02814", 968, True, [(0, 12, "struct_a"), (35, 192, "plan_base"), (428, 438, "reg_b"), (492, 562, "channel_syn"), (625, 705, "plan_base"), (845, 922, "plan_base")], [(422, "ev_revert"), (562, "ev_revert")], [(492, "tri_post"), (578, "tri_post")], [(538, "稳态", "badge_sd"), (665, "达标", "badge_pr"), (908, "偏离", "badge_pd")]),
            ("S02706", 888, True, [(12, 55, "plan_base"), (205, 222, "reg_a"), (222, 245, "reg_b"), (612, 650, "plan_base"), (720, 795, "channel_syn"), (805, 812, "channel_syn")], [(675, "ev_revert")], [(112, "tri_post"), (712, "tri_post")], []),
            ("S03207", 1235, False, [(12, 20, "struct_a"), (42, 175, "plan_base"), (175, 245, "reg_b"), (995, 1005, "reg_a"), (1012, 1022, "struct_b"), (1035, 1045, "struct_a")], [(990, "ev_revert"), (1205, "ev_revert"), (1235, "ev_stop")], [(1012, "tri_post")], []),
        ],
    ),
]


def _draw_panel(ax, groups, x_min, x_max, ticks, tick_labels, x_label, colors, id_x, group_x, dash_len):
    total_rows = sum(len(rows) for _, rows in groups)
    gap_units = 0.22
    top_pad = 0.55
    bot_pad = 0.55
    total_h = total_rows + gap_units * (len(groups) - 1) + top_pad + bot_pad

    ax.set_xlim(x_min, x_max)
    ax.set_ylim(0, total_h)
    ax.set_facecolor("#FFFFFF")

    # Compute y positions from top downward
    cur_y = total_h - top_pad - 0.5
    bar_h = 0.60
    thin_h = 0.62

    for gi, (gname, rows) in enumerate(groups):
        n_r = len(rows)
        band_top = cur_y + 0.52
        band_bot = cur_y - (n_r - 1) - 0.52
        rect = mpatches.Rectangle(
            (x_min, band_bot),
            x_max - x_min,
            band_top - band_bot,
            facecolor=colors["bg_band"],
            edgecolor="none",
            zorder=0,
        )
        ax.add_patch(rect)

        # Group label at right top of band
        ax.text(
            group_x,
            band_top - 0.44,
            gname,
            ha="right",
            va="center",
            fontsize=7.6,
            color=colors["text_col"],
            zorder=6,
        )

        for rid, end_x, is_dashed, bars, events, tris, badges in rows:
            y = cur_y
            # Sample ID inside grey band, right-aligned left of x=0
            ax.text(
                id_x,
                y,
                rid,
                ha="right",
                va="center",
                fontsize=6.8,
                color=colors["text_col"],
                zorder=5,
            )

            # Baseline timeline
            solid_end = max(end_x - dash_len, 0) if is_dashed else end_x
            ax.plot([0, solid_end], [y, y], color=colors["line_col"], linewidth=0.76, zorder=1)
            if is_dashed:
                ax.plot(
                    [solid_end, end_x],
                    [y, y],
                    color=colors["line_col"],
                    linewidth=0.76,
                    linestyle=(0, (2.0, 1.5)),
                    zorder=1,
                )

            # Treatment/intervention bars
            for bx0, bx1, bkey in bars:
                bh = thin_h if bkey in ("struct_a", "struct_b", "reg_c") else bar_h
                # Ensure minimum visible width for narrow markers on wide axes
                bw = max(bx1 - bx0, (x_max - x_min) * 0.0044)
                b_rect = mpatches.Rectangle(
                    (bx0, y - bh / 2.0),
                    bw,
                    bh,
                    facecolor=colors[bkey],
                    edgecolor="none",
                    zorder=2,
                )
                ax.add_patch(b_rect)

            # Events (circles on timeline)
            for ex, ekey in events:
                ax.scatter(
                    [ex],
                    [y],
                    s=21,
                    color=colors[ekey],
                    edgecolors="none",
                    zorder=4,
                )

            # Sample triangles (pointing downward onto top of bar)
            for tx, tkey in tris:
                ax.scatter(
                    [tx],
                    [y + 0.35],
                    marker="v",
                    s=25,
                    color=colors[tkey],
                    edgecolors="none",
                    zorder=5,
                )

            # Response/state text badges
            for lx, ltxt, lkey in badges:
                ax.text(
                    lx,
                    y,
                    ltxt,
                    ha="center",
                    va="center",
                    fontsize=5.6,
                    fontweight="bold",
                    color="#FFFFFF",
                    path_effects=[pe.withStroke(linewidth=1.65, foreground=colors[lkey])],
                    zorder=7,
                )

            cur_y -= 1.0

        cur_y -= gap_units

    # Clean spines: bottom axis spans 0 .. right edge of grey band
    for sp in ("top", "left", "right", "bottom"):
        ax.spines[sp].set_visible(False)

    ax.plot([ticks[0], x_max], [0.0, 0.0], color="#1A1A1A", linewidth=0.9, clip_on=False)
    for tv, tl in zip(ticks, tick_labels):
        ax.plot([tv, tv], [0.0, -0.22], color="#1A1A1A", linewidth=0.85, clip_on=False)
        ax.text(tv, -0.50, tl, ha="center", va="top", fontsize=7.4, color="#1A1A1A")

    ax.set_xticks([])
    ax.set_yticks([])
    ax.text(
        (ticks[0] + ticks[-1]) / 2.0,
        -1.38,
        x_label,
        ha="center",
        va="top",
        fontsize=8.2,
        color="#1A1A1A",
    )


def _draw_legend(fig, colors):
    # Legend aligned cleanly above both panels
    ax_leg = fig.add_axes([0.055, 0.902, 0.915, 0.068])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")

    cols = [
        # (x_anchor, row1_item, row2_item)
        (0.015, ("tri", "tri_init", "采样点：初始状态"), ("tri", "tri_post", "采样点：干预后")),
        (0.185, ("sq", "plan_base", "基础调控方案"), ("sq", "plan_combo", "基础+协同方案")),
        (0.355, ("sq", "channel_syn", "协同增强通道"), ("sq", "plan_aux", "辅助调控方案")),
        (0.515, ("sq", "reg_a", "区域干预 A"), ("sq", "reg_b", "区域干预 B")),
        (0.655, ("sq", "reg_c", "区域干预 C"), None),
        (0.785, ("sq", "struct_a", "结构调整 A"), ("sq", "struct_b", "结构调整 B")),
        (0.910, ("dot", "ev_revert", "状态回退"), ("dot", "ev_stop", "周期终止")),
    ]

    for xc, r1, r2 in cols:
        for yc, item in ((0.70, r1), (0.28, r2)):
            if item is None:
                continue
            kind, ckey, label = item
            col = colors[ckey]
            if kind == "tri":
                ax_leg.scatter([xc + 0.002], [yc], marker="v", s=34, color=col, edgecolors="none", zorder=3)
            elif kind == "sq":
                ax_leg.add_patch(
                    mpatches.Rectangle(
                        (xc - 0.0025, yc - 0.14),
                        0.009,
                        0.28,
                        facecolor=col,
                        edgecolor="none",
                        zorder=3,
                    )
                )
            elif kind == "dot":
                ax_leg.scatter([xc + 0.002], [yc], marker="o", s=26, color=col, edgecolors="none", zorder=3)

            ax_leg.text(
                xc + 0.012,
                yc,
                label,
                ha="left",
                va="center",
                fontsize=7.3,
                color="#1A1A1A",
            )


def main():
    colors = _build_colors()
    fig = plt.figure(figsize=(11.365, 7.835), dpi=240, facecolor="#FFFFFF")

    # Top-left panel tag matching Nature reference
    fig.text(0.032, 0.946, "b", fontsize=12.5, fontweight="bold", ha="left", va="center", color="#000000")

    _draw_legend(fig, colors)

    # Left panel: 33 rows, x = 0..600 days
    ax_left = fig.add_axes([0.066, 0.096, 0.304, 0.798])
    _draw_panel(
        ax_left,
        LEFT_GROUPS,
        x_min=-122,
        x_max=615,
        ticks=[0, 100, 200, 300, 400, 500, 600],
        tick_labels=["0", "100", "200", "300", "400", "500", "600"],
        x_label="运行周期（天）",
        colors=colors,
        id_x=-18,
        group_x=600,
        dash_len=45,
    )

    # Right panel: 32 rows, x = 0..1200 days
    ax_right = fig.add_axes([0.390, 0.096, 0.574, 0.798])
    _draw_panel(
        ax_right,
        RIGHT_GROUPS,
        x_min=-135,
        x_max=1285,
        ticks=[0, 200, 400, 600, 800, 1000, 1200],
        tick_labels=["0", "200", "400", "600", "800", "1,000", "1,200"],
        x_label="运行周期（天）",
        colors=colors,
        id_x=-20,
        group_x=1262,
        dash_len=70,
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.08)
    plt.close(fig)


if __name__ == "__main__":
    main()
