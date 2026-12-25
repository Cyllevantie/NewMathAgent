# -*- coding: utf-8 -*-
"""1:1 Replication of Nature Fig. 1 (d00124):
全球多区域观测站点分布地图、流程汇总示意图与双向持续时长瀑布统计复合面板
Desensitized for general mathematical modeling / engineering / systems monitoring.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import (
    Circle,
    FancyBboxPatch,
    FancyArrowPatch,
    Polygon,
    Rectangle,
    Wedge,
)
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch
from matplotlib.lines import Line2D

# ---------------------------------------------------------------------------
# NewMathAgent palette hook
# ---------------------------------------------------------------------------
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

# ---------------------------------------------------------------------------
# Typography & Matplotlib global config
# ---------------------------------------------------------------------------
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors() -> dict[str, str]:
    """Use exact original Nature palette by default; switch when env vars are set."""
    use_env = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_env:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"])
        c_a = pal[0]
        c_b = pal[1]
        c_yellow = pal[4] if len(pal) > 4 else "#F2DA7C"
        c_a_vivid = pal[0]
        c_b_vivid = pal[1]
        c_ev_blue = pal[3]
        c_ev_red = pal[0]
        c_ev_amber = pal[4]
        c_ev_green = pal[2]
        c_yellow_edge = pal[4]
    else:
        c_a = "#84507C"        # Muted plum (map / schematic Type A)
        c_b = "#549C9C"        # Muted teal (map / schematic Type B)
        c_a_vivid = "#8C267A"  # Vivid plum (panel c Type A bars / median)
        c_b_vivid = "#009E9E"  # Vivid teal (panel c Type B bars / median)
        c_yellow = "#F7E173"   # Warm academic yellow band
        c_yellow_edge = "#F0C814"
        c_ev_blue = "#2B7CD3"
        c_ev_red = "#D63333"
        c_ev_amber = "#F0B92E"
        c_ev_green = "#2E9D46"

    return {
        "a": c_a,
        "b": c_b,
        "a_vivid": c_a_vivid,
        "b_vivid": c_b_vivid,
        "yellow": c_yellow,
        "yellow_edge": c_yellow_edge,
        "gray_band": "#CBCED0",
        "gray_edge": "#8A8D91",
        "map_line": "#7E8287",
        "ev_blue": c_ev_blue,
        "ev_red": c_ev_red,
        "ev_amber": c_ev_amber,
        "ev_green": c_ev_green,
        "tier": ["#E4E6E8", "#9EA3A8", "#5A5F66", "#1F2328"],
    }


def _hex_blend(c1: str, c2: str, t: float) -> tuple[float, float, float]:
    a = np.array(mcolors.to_rgb(c1))
    b = np.array(mcolors.to_rgb(c2))
    return tuple(((1.0 - t) * a + t * b).tolist())


# ---------------------------------------------------------------------------
# Compact offline world country / continent polygons (lon, lat)
# Cropped nicely to lon [-168, 178], lat [-52, 78] (no Antarctica)
# ---------------------------------------------------------------------------
def _world_polygons() -> list[list[tuple[float, float]]]:
    return [
        # Alaska
        [(-166, 60), (-164, 64), (-167, 66), (-162, 70), (-155, 71.2), (-148, 70.5),
         (-141, 69.6), (-141, 60.2), (-144, 60), (-148, 60.5), (-152, 59), (-156, 57),
         (-161, 55.5), (-164, 55), (-162, 58), (-165, 59)],
        # Canada mainland
        [(-141, 69.6), (-135, 69), (-128, 70.2), (-120, 69.5), (-113, 68), (-105, 68),
         (-95, 69.5), (-87, 69.5), (-82, 66), (-86, 63), (-90, 63), (-94, 59.5),
         (-92, 57), (-85, 55), (-80, 51.5), (-79, 55), (-77, 58), (-78, 62.5),
         (-71, 62), (-65, 60), (-60, 55), (-55.5, 52), (-59, 49.5), (-65, 50),
         (-61, 46), (-64, 44.5), (-67, 45.2), (-69, 47.5), (-73, 45), (-75, 45),
         (-79, 43.5), (-83, 42), (-84.5, 46.5), (-89, 48), (-95, 49), (-123, 49),
         (-126, 51), (-130, 54), (-134, 57), (-139, 59.5), (-141, 60.2)],
        # Canadian Arctic Islands (Baffin, Victoria, Ellesmere)
        [(-84, 73), (-78, 72.5), (-70, 70), (-64, 66.5), (-66, 62.5), (-72, 63.5),
         (-77, 66.5), (-80, 70)],
        [(-118, 72.5), (-108, 73.5), (-101, 71), (-105, 69), (-115, 69.5)],
        [(-95, 76), (-85, 81), (-72, 81.5), (-68, 79), (-78, 76.5), (-88, 75.5)],
        [(-124, 74), (-116, 76), (-112, 74), (-120, 72)],
        # Greenland
        [(-52, 60), (-44, 60), (-39, 65), (-29, 68), (-21, 72), (-18, 77), (-25, 81.5),
         (-38, 82.5), (-54, 81.5), (-64, 79), (-70, 76), (-58, 74), (-52, 70), (-53, 65)],
        # Iceland
        [(-24, 64), (-23, 66), (-16, 66.3), (-13.5, 65), (-16, 63.5), (-21, 63.5)],
        # Contiguous USA
        [(-123, 49), (-95, 49), (-89, 48), (-84.5, 46.5), (-83, 42), (-79, 43.5),
         (-75, 45), (-73, 45), (-69, 47.5), (-67, 45.2), (-70.5, 42.5), (-70.5, 41.2),
         (-74, 40.5), (-75.5, 38), (-76, 35.5), (-80.5, 32), (-80, 27), (-81, 25),
         (-82.5, 27.5), (-84.5, 30), (-88.5, 30.2), (-90, 29), (-94, 29.7), (-97, 26),
         (-99, 27), (-103, 29), (-106.5, 31.8), (-111, 31.3), (-114.7, 32.5), (-117, 32.5),
         (-120.5, 34.5), (-122.5, 37.8), (-124.2, 41.5), (-124, 45.5), (-124.7, 48.3)],
        # Mexico
        [(-117, 32.5), (-114.7, 32.5), (-111, 31.3), (-106.5, 31.8), (-103, 29),
         (-99, 27), (-97, 26), (-97.5, 22), (-95, 18.5), (-91, 18.5), (-88.5, 21.5),
         (-87, 21), (-88, 18), (-90, 16), (-92.2, 14.6), (-96, 15.8), (-101, 17.5),
         (-105.5, 20.5), (-107, 24), (-110, 27), (-113, 30.5), (-114.5, 31.5),
         (-112, 26.5), (-109.5, 23), (-111.5, 24.5), (-114, 28), (-116.5, 31)],
        # Central America
        [(-92.2, 14.6), (-90, 16), (-88, 18), (-88.5, 15.8), (-84, 15.5), (-83.2, 11.5),
         (-81.5, 9), (-77.5, 8.2), (-78.5, 7.2), (-81.5, 7.5), (-83.5, 8.5), (-86, 11),
         (-89, 13.5)],
        # Cuba & Hispaniola
        [(-84.5, 21.8), (-82, 23), (-77.5, 22), (-74.2, 20.1), (-77, 19.8), (-81.5, 21.4)],
        [(-74, 19), (-71, 19.8), (-68.4, 18.6), (-71.2, 17.8)],
        # South America: Colombia / Venezuela / Guianas
        [(-77.5, 8.2), (-75, 10.5), (-72, 11.8), (-71, 10), (-67, 10.8), (-62, 10.5),
         (-59, 8.5), (-54, 5.5), (-51.5, 4), (-52.5, 2), (-57, 1.8), (-61, 1.5),
         (-67, 1.5), (-70, 0), (-75, -1), (-78, 1.5), (-78.5, 5)],
        # Ecuador & Peru
        [(-78, 1.5), (-75, -1), (-70, 0), (-70, -4), (-74, -8), (-70, -11), (-69, -17.5),
         (-71, -18), (-76, -14), (-80, -7), (-81, -4.5), (-79.5, -1)],
        # Brazil
        [(-67, 1.5), (-61, 1.5), (-57, 1.8), (-52.5, 2), (-51.5, 4), (-49, 0.5), (-44, -2.5),
         (-38.5, -3.5), (-35, -6), (-35, -9), (-38.5, -13), (-39, -17), (-41, -22),
         (-44, -23.5), (-48, -25.5), (-49.5, -29), (-53.5, -33.5), (-54, -29), (-57, -27),
         (-55, -22), (-58, -20), (-58, -16), (-60, -13.5), (-65, -10.5), (-70, -11),
         (-74, -8), (-70, -4), (-70, 0)],
        # Bolivia & Paraguay
        [(-69, -17.5), (-70, -11), (-65, -10.5), (-60, -13.5), (-58, -16), (-58, -20),
         (-60.5, -20.5), (-62.5, -22), (-68, -22.5)],
        [(-58, -20), (-55, -22), (-57, -27), (-59, -25), (-62.5, -22), (-60.5, -20.5)],
        # Chile, Argentina & Uruguay
        [(-71, -18), (-69, -17.5), (-68, -22.5), (-69, -29), (-70.5, -35), (-71.5, -43),
         (-72, -50), (-74, -52.5), (-75.5, -47), (-74, -40), (-72, -33), (-71, -25)],
        [(-68, -22.5), (-62.5, -22), (-59, -25), (-57, -27), (-54, -29), (-53.5, -33.5),
         (-58, -34.5), (-57.5, -38), (-63, -41), (-65, -44), (-67, -48), (-69, -52.5),
         (-72, -50), (-71.5, -43), (-70.5, -35), (-69, -29)],
        [(-58, -34.5), (-53.5, -33.5), (-54, -29.5), (-57.5, -30.5)],
        # UK & Ireland
        [(-5.5, 50.2), (-2, 50.6), (1.5, 51.2), (1.2, 52.8), (-0.5, 54.5), (-2, 57.5),
         (-4, 58.6), (-5.8, 57.2), (-5, 55), (-3.5, 53.3), (-5, 52)],
        [(-10, 51.8), (-9.5, 54.3), (-6.8, 55.2), (-6, 53.2), (-7, 52)],
        # Iberia (Spain & Portugal)
        [(-9, 37), (-9, 43), (-2, 43.3), (3, 42.4), (0, 39.2), (-1, 37), (-5.5, 36)],
        # France & Benelux
        [(-2, 43.3), (-4.5, 48), (1.5, 50.8), (4, 51.5), (6.5, 53.3), (7.5, 51.5),
         (6.2, 49.5), (7.6, 47.6), (6.8, 45.8), (7.5, 43.8), (3, 42.4)],
        # Italy
        [(7.5, 43.8), (6.8, 45.8), (12.5, 46.2), (13.8, 45.6), (12.5, 44), (16, 41.8),
         (18.4, 40.2), (16.5, 38), (15.5, 38.2), (13.5, 40.8), (10.5, 43.5)],
        [(13, 37.5), (15.5, 38), (15, 36.8), (12.5, 37.5)],  # Sicily
        # Germany, Poland & Central Europe
        [(6.5, 53.3), (8.5, 54.8), (11, 54.2), (14.2, 53.8), (19, 54.4), (23, 54),
         (24, 50), (22, 49), (17.5, 48.2), (16, 46.8), (13.8, 45.6), (12.5, 46.2),
         (7.6, 47.6), (6.2, 49.5), (7.5, 51.5)],
        # Scandinavia & Finland
        [(5, 59), (5.5, 62), (9.5, 64.5), (14, 67.5), (20, 70), (28, 71), (31, 69.5),
         (28, 66), (30, 62), (26.5, 60.2), (22, 60.5), (21, 64), (24, 66), (21, 65),
         (19, 63), (18, 59.5), (16, 56.2), (13, 55.8), (11, 58.8), (8.5, 58)],
        [(8.5, 54.8), (8.3, 57), (10.5, 57.6), (11, 55), (10, 54.6)],  # Denmark
        # Eastern Europe / Balkans / Greece
        [(16, 46.8), (17.5, 48.2), (22, 49), (24, 50), (29, 46), (28.5, 42.5),
         (26.5, 40.8), (24, 40.5), (23, 37.5), (21, 38.5), (19.5, 42), (16.5, 43.5)],
        [(23, 54), (19, 54.4), (21, 57), (25, 59.5), (29, 60), (31, 55), (29, 51), (24, 50)],
        [(29, 46), (34, 46.5), (39, 47.5), (40, 51), (33, 52), (29, 51), (24, 50)],
        # Turkey
        [(26.5, 40.8), (30, 41.5), (36, 41.8), (41.5, 41.5), (44.5, 39.5), (42, 37.2),
         (36, 36.2), (32, 36.2), (27.5, 37), (26.5, 39.5)],
        # Russia / Northern Eurasia
        [(28, 66), (31, 69.5), (39, 68), (44, 66.5), (52, 68.5), (60, 69.5), (68, 72),
         (76, 73), (88, 74.5), (104, 77), (118, 74.5), (132, 72.5), (146, 72), (160, 70),
         (175, 67), (170, 63), (162, 59), (160, 52), (156, 51), (154, 58), (144, 59),
         (141, 54), (138, 47), (131, 42.5), (129, 46), (133, 49), (124, 53), (116, 49.5),
         (105, 51.5), (92, 50.5), (84, 50), (76, 54), (66, 54), (58, 51), (50, 48.5),
         (46, 46), (40, 44), (39, 47.5), (34, 46.5), (29, 46), (29, 51), (31, 55),
         (29, 60), (26.5, 60.2), (30, 62)],
        # Middle East (Arabia, Iraq, Syria, Iran)
        [(36, 36.2), (42, 37.2), (48, 30), (49, 27), (53, 24), (59.5, 22.5), (54, 16.5),
         (44, 12.6), (42.5, 16), (39.5, 21), (36, 27), (35, 30), (35.5, 34)],
        [(44.5, 39.5), (48.5, 38.5), (54, 37.5), (61, 36), (62.5, 31), (61.5, 25.5),
         (56.5, 26.8), (50, 29.8), (48, 30), (42, 37.2)],
        # Central Asia (Kazakhstan + neighbors)
        [(50, 48.5), (58, 51), (66, 54), (76, 54), (84, 50), (80, 43), (74, 40),
         (70, 38), (62, 38), (54, 40), (50, 44)],
        # India & Pakistan & Sri Lanka
        [(61.5, 25.5), (62.5, 31), (69, 34.5), (74, 36), (78, 34), (80, 30), (85, 27),
         (89, 27), (92, 26), (94, 24), (92, 22), (88.5, 22), (85, 20), (80.5, 14),
         (79, 9.5), (77, 8), (74, 14), (72.5, 20), (69, 22.5), (66.5, 25)],
        [(80, 9), (81.8, 7.5), (80.5, 6), (79.8, 7.5)],  # Sri Lanka
        # China & Mongolia
        [(84, 50), (92, 50.5), (105, 51.5), (116, 49.5), (120, 46), (114, 43),
         (105, 42), (96, 43), (88, 46)],  # Mongolia
        [(74, 36), (80, 43), (88, 46), (96, 43), (105, 42), (114, 43), (120, 46),
         (116, 49.5), (124, 53), (133, 49), (129, 46), (131, 42.5), (124, 40),
         (121, 39), (118, 38.5), (122, 37), (120, 34.5), (122, 31.5), (121.5, 28),
         (118.5, 24.5), (114, 22.2), (109, 21), (107, 21.8), (102, 22.5), (97.5, 24),
         (94, 27.5), (89, 27), (85, 27), (80, 30), (78, 34)],
        # Korea
        [(124, 40), (129, 41), (129.5, 35.5), (126.5, 34.5), (126, 37.5)],
        # Japan (Honshu, Hokkaido, Kyushu)
        [(130, 31.2), (131.5, 33.5), (130.5, 34), (129.5, 32.5)],
        [(131, 34), (135, 34), (139, 35.2), (141, 36.5), (142, 39.5), (141, 41.2),
         (139.5, 39), (136.5, 36.8), (133, 35.5)],
        [(140.5, 41.8), (145, 43.2), (144, 44.8), (141.5, 45), (140, 43)],
        # Taiwan
        [(120.2, 22), (121.6, 25.2), (122, 24.5), (121, 22)],
        # SE Asia (Myanmar, Thailand, Vietnam, Laos, Cambodia, Malaysia)
        [(92, 22), (94, 24), (97.5, 24), (102, 22.5), (107, 21.8), (108.5, 19),
         (109.5, 14), (107, 10), (104, 10.5), (101, 13.5), (100, 10), (103, 2),
         (101.5, 1.8), (99, 7), (98, 13), (95, 16), (94, 19)],
        # Indonesia & Philippines & New Guinea
        [(95.5, 5.5), (102, 1), (105.5, -5.5), (104, -5.5), (99, -0.5)],  # Sumatra
        [(106, -6), (114.5, -8.2), (114, -8.8), (106, -7)],  # Java
        [(109.5, 1.5), (114.5, 4.5), (118, 6.5), (118, 1), (116, -3.5), (110, -2.5)],  # Borneo
        [(119, -5), (121, -2), (124.5, 1), (123.5, 1.2), (120, -1), (119.5, -3)],  # Sulawesi
        [(120, 18.5), (122.5, 17), (126, 8), (124, 6), (121.5, 11), (120, 14.5)],  # Philippines
        [(131.5, -1.5), (138, -2), (144, -4), (150, -10.5), (147, -10), (141, -8.5), (134, -4)],  # New Guinea
        # Africa: North (Morocco, Algeria, Tunisia, Libya, Egypt)
        [(-10, 30), (-6, 35.8), (10, 37), (11, 33), (15, 32), (20, 32.5), (25, 31.5),
         (32.5, 31.5), (34, 28), (37, 22), (38, 18), (35, 18), (25, 22), (10, 23),
         (-2, 27), (-8.5, 27.5)],
        # Africa: West & Central & Horn
        [(-16.5, 15), (-14, 21), (-10, 30), (-8.5, 27.5), (-2, 27), (10, 23),
         (15, 20), (14, 13), (10, 5), (5, 4.5), (0, 5.5), (-7, 4.5), (-12, 7.5), (-16, 11.5)],
        [(14, 13), (15, 20), (25, 22), (35, 18), (38, 18), (43, 12), (51, 11.5),
         (48, 5), (41, -1.5), (39, -5), (34, -4), (29, -3), (24, -4), (16, -2), (12, 2), (10, 5)],
        # Africa: South (DRC/Angola/Namibia/South Africa/Mozambique/Tanzania)
        [(12, 2), (16, -2), (24, -4), (29, -3), (34, -4), (39, -5), (40.5, -11),
         (38.5, -18), (35.5, -23), (32.8, -26.5), (30.5, -30), (26, -33.5), (20, -34.8),
         (18, -32), (15, -25), (12, -17), (13, -10), (12, -4)],
        # Madagascar
        [(44.5, -25), (47, -24.5), (49.5, -14), (49.5, -12), (46.5, -16), (44, -20.5)],
        # Australia & Tasmania
        [(114, -22), (118, -20), (122.5, -17), (127, -14), (131, -12), (136.5, -12),
         (136, -15.5), (141, -16.5), (142.5, -11), (146, -17), (150, -22), (153.5, -27.5),
         (151, -34), (149, -37.5), (145, -38.5), (140, -37.5), (136, -35), (131, -32),
         (124, -33.5), (115.5, -34), (114, -28)],
        [(145, -40.8), (148, -41.5), (147.2, -43.3), (145.5, -43)],
        # New Zealand
        [(173, -35), (175.5, -36.5), (178, -38), (175, -41.2), (174, -39.5)],
        [(172.5, -40.8), (174, -41.8), (170.5, -45.5), (167.5, -45.5), (169, -43)],
    ]


def _africa_internal_borders() -> list[list[tuple[float, float]]]:
    """Open polylines for clean internal African country boundaries."""
    return [
        [(-8.5, 27.5), (10, 23), (10, 37)],
        [(10, 23), (25, 22), (25, 31.5)],
        [(-10, 30), (-2, 27), (0, 20), (0, 5.5)],
        [(14, 13), (15, 20), (25, 22), (25, 12), (14, 13)],
        [(25, 12), (35, 12), (43, 12)],
        [(24, -4), (24, 4), (16, 3), (14, 13)],
        [(13, -18), (21, -18), (25, -16), (34, -15), (40.5, -11)],
        [(15, -28), (22, -28), (27, -25), (32.8, -26.5)],
        [(29, -3), (29, -10), (24, -12), (24, -4)],
        [(34, -4), (34, 5), (41, 4), (41, -1.5)],
    ]


def _draw_pie_bubble(ax, x, y, radius, frac_a, color_a, color_b, lw=0.75, zorder=10):
    """Draw a two-slice pie marker (plum Type A, teal Type B) with crisp black outline."""
    theta_split = 90.0 - 360.0 * frac_a
    if frac_a > 0.0:
        w_a = Wedge(
            (x, y),
            radius,
            theta_split,
            90.0 if frac_a < 1.0 else 450.0,
            facecolor=color_a,
            edgecolor="#1F1F1F",
            linewidth=lw,
            zorder=zorder,
        )
        ax.add_patch(w_a)
    if frac_a < 1.0:
        w_b = Wedge(
            (x, y),
            radius,
            90.0,
            theta_split + 360.0 if theta_split <= 90.0 else theta_split,
            facecolor=color_b,
            edgecolor="#1F1F1F",
            linewidth=lw,
            zorder=zorder,
        )
        ax.add_patch(w_b)


def _draw_manifold_node(ax, cx, cy, sx, sy, accent_color, ring_color="#1A1A1A", lw=1.0, flip=False):
    """Draw a stylized dual-lobe organic topology silhouette (non-biomedical)."""
    s = -1.0 if flip else 1.0
    # Outer organic contour (clean side-profile lobed manifold)
    pts = [
        (-1.00, 0.05), (-0.98, 0.42), (-0.78, 0.72), (-0.40, 0.90),
        (0.08, 0.92), (0.55, 0.80), (0.90, 0.50), (1.02, 0.10),
        (0.92, -0.32), (0.62, -0.58), (0.35, -0.64), (0.20, -0.82),
        (-0.08, -0.86), (-0.28, -0.66), (-0.52, -0.62), (-0.76, -0.45),
        (-0.94, -0.22),
    ]
    poly = [(cx + s * px * sx, cy + py * sy) for px, py in pts]
    ax.add_patch(
        Polygon(poly, closed=True, facecolor="#FFFFFF", edgecolor=ring_color, linewidth=lw, zorder=4)
    )
    # Subtle internal fold lines (clean topological contours)
    folds = [
        [(-0.70, 0.30), (-0.45, 0.48), (-0.15, 0.38)],
        [(0.18, 0.56), (0.45, 0.62), (0.68, 0.42)],
        [(-0.62, -0.18), (-0.30, -0.34), (0.05, -0.22)],
        [(0.28, -0.28), (0.56, -0.22), (0.76, -0.02)],
        [(-0.22, -0.60), (-0.02, -0.48), (0.16, -0.64)],
    ]
    for f in folds:
        xs = [cx + s * px * sx for px, _ in f]
        ys = [cy + py * sy for _, py in f]
        ax.plot(xs, ys, color="#3A3D40", linewidth=0.55, zorder=5)

    # Highlighted focal cluster (scalloped polygon matching accent color)
    th = np.linspace(0, 2 * np.pi, 36, endpoint=False)
    r_mod = 0.36 + 0.05 * np.sin(6 * th)
    fx = cx + s * (-0.08 + r_mod * np.cos(th)) * sx
    fy = cy + (0.18 + r_mod * np.sin(th) * 0.92) * sy
    ax.add_patch(
        Polygon(
            list(zip(fx, fy)),
            closed=True,
            facecolor=mcolors.to_rgba(accent_color, 0.30),
            edgecolor=accent_color,
            linewidth=1.6,
            zorder=6,
        )
    )
    # Dashed inner contour
    r_in = 0.22 + 0.03 * np.cos(5 * th)
    ax.plot(
        cx + s * (-0.08 + r_in * np.cos(th)) * sx,
        cy + (0.18 + r_in * np.sin(th) * 0.92) * sy,
        color=accent_color,
        linewidth=0.75,
        linestyle="--",
        zorder=7,
    )


def _draw_helix_icon(ax, cx, cy, length, width, angle_deg, color_a, color_b):
    """Draw a compact tilted dual-strand signal/sequence icon."""
    t = np.linspace(-1.0, 1.0, 60)
    ang = np.deg2rad(angle_deg)
    ca, sa = np.cos(ang), np.sin(ang)

    def _rot(u, v):
        return cx + u * ca - v * sa, cy + u * sa + v * ca

    u = t * (length / 2.0)
    v1 = np.sin(t * np.pi * 1.45) * (width / 2.0)
    v2 = -v1

    # Rungs
    for ti in np.linspace(-0.88, 0.88, 11):
        ui = ti * (length / 2.0)
        vi = np.sin(ti * np.pi * 1.45) * (width / 2.0)
        x1, y1 = _rot(ui, -vi)
        x2, y2 = _rot(ui, vi)
        col_r = color_a if (int((ti + 1) * 5) % 2 == 0) else color_b
        ax.plot([x1, x2], [y1, y2], color=col_r, linewidth=0.95, alpha=0.88, zorder=5)

    x1, y1 = _rot(u, v1)
    x2, y2 = _rot(u, v2)
    ax.plot(x1, y1, color=color_a, linewidth=1.7, solid_capstyle="round", zorder=6)
    ax.plot(x2, y2, color=color_b, linewidth=1.7, solid_capstyle="round", zorder=6)


def _draw_gradient_arrow(ax, x0, x1, y_mid, half_h, head_len, color_target):
    """Horizontal gradient arrow fading from pale tint on left to solid color on right."""
    n_seg = 48
    shaft_end = x1 - head_len
    xs = np.linspace(x0, shaft_end, n_seg + 1)
    for i in range(n_seg):
        t = i / n_seg
        col = _hex_blend("#FFFFFF", color_target, 0.14 + 0.72 * t)
        ax.add_patch(
            Rectangle(
                (xs[i], y_mid - half_h),
                xs[i + 1] - xs[i] + 0.08,
                2 * half_h,
                facecolor=col,
                edgecolor="none",
                zorder=3,
            )
        )
    # Arrowhead
    head = [
        (shaft_end, y_mid - half_h * 1.85),
        (x1, y_mid),
        (shaft_end, y_mid + half_h * 1.85),
    ]
    ax.add_patch(
        Polygon(head, closed=True, facecolor=color_target, edgecolor="none", zorder=3)
    )
    # Crisp dark outline
    outline = [
        (x0, y_mid - half_h),
        (shaft_end, y_mid - half_h),
        (shaft_end, y_mid - half_h * 1.85),
        (x1, y_mid),
        (shaft_end, y_mid + half_h * 1.85),
        (shaft_end, y_mid + half_h),
        (x0, y_mid + half_h),
    ]
    ax.add_patch(
        Polygon(
            outline,
            closed=True,
            facecolor="none",
            edgecolor=color_target,
            linewidth=1.1,
            zorder=4,
        )
    )


def _build_panel_a(ax, colors):
    ax.set_facecolor("#FFFFFF")
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])

    # Site pie bubbles: (lon, lat, n_sites, frac_type_a)
    # Radius scaled with sqrt(n) for perceptual accuracy, bold matching original
    sites = [
        # North America cluster (matching original dense overlapping cluster)
        (-121.5, 38.0, 50, 0.54),
        (-102.0, 34.0, 38, 0.44),
        (-95.0, 41.5, 16, 0.35),
        (-86.0, 36.5, 10, 0.52),
        (-80.5, 43.0, 15, 0.65),
        (-73.5, 41.0, 16, 0.48),
        (-78.5, 38.0, 9, 0.60),
        (-112.0, 39.5, 6, 0.50),
        (-90.0, 44.5, 5, 0.30),
        (-70.5, 42.3, 4, 0.70),
        # Europe cluster
        (-1.8, 52.5, 7, 0.42),
        (2.3, 48.8, 11, 0.55),
        (5.5, 52.0, 16, 0.52),
        (8.5, 49.0, 5, 0.62),
        (10.0, 47.0, 3, 0.33),
        # South America
        (-46.6, -23.5, 5, 0.78),
        # East Asia
        (127.0, 37.5, 12, 0.62),
        (139.0, 36.5, 17, 0.48),
        (114.2, 22.3, 6, 0.75),
        # Oceania
        (145.5, -37.8, 6, 0.45),
    ]

    def _rad(n):
        return 2.0 + np.sqrt(n) * 1.95

    y_scale = 1.28
    for poly in _world_polygons():
        spoly = [(x, y * y_scale) for x, y in poly]
        ax.add_patch(
            Polygon(
                spoly,
                closed=True,
                facecolor="#FFFFFF",
                edgecolor=colors["map_line"],
                linewidth=0.78,
                joinstyle="round",
                zorder=2,
            )
        )
    for line in _africa_internal_borders():
        xs = [x for x, _ in line]
        ys = [y * y_scale for _, y in line]
        ax.plot(xs, ys, color=colors["map_line"], linewidth=0.58, solid_capstyle="round", zorder=2)

    ax.set_xlim(-171, 182)
    ax.set_ylim(-64 * y_scale, 83 * y_scale)
    ax.set_aspect("equal")

    # Sort largest first so smaller overlapping pies stay visible on top
    for lon, lat, n, frac_a in sorted(sites, key=lambda d: -d[2]):
        _draw_pie_bubble(
            ax,
            lon,
            lat * y_scale,
            _rad(n),
            frac_a,
            colors["a"],
            colors["b"],
            lw=0.82,
            zorder=10 + (100 - n) * 0.01,
        )

    # Bottom-left size legend inside open South Pacific ocean (zero overlap with SA!)
    leg_x = -148.0
    leg_items = [(50, 2.0), (15, -16.0), (5, -29.0), (1, -39.0)]
    for val, ly in leg_items:
        r = _rad(val)
        circ = Circle(
            (leg_x, ly * y_scale),
            r,
            facecolor="#FFFFFF",
            edgecolor="#1F1F1F",
            linewidth=0.95,
            zorder=15,
        )
        ax.add_patch(circ)
        ax.text(
            leg_x + 19.5,
            ly * y_scale,
            f"{val} 站点",
            va="center",
            ha="left",
            fontsize=8.3,
            color="#222222",
            zorder=15,
        )

    # Two category color swatches cleanly underneath in open Pacific space
    swatch_w, swatch_h = 22.0, 8.2
    for idx, (col, label) in enumerate(
        [(colors["a"], "A 类演化模态"), (colors["b"], "B 类稳态模态")]
    ):
        sy = (-49.5 - idx * 9.2) * y_scale
        ax.add_patch(
            Rectangle(
                (leg_x - 10.5, sy - swatch_h / 2.0),
                swatch_w,
                swatch_h,
                facecolor=col,
                edgecolor="#1F1F1F",
                linewidth=0.9,
                zorder=15,
            )
        )
        ax.text(
            leg_x + 16.5,
            sy,
            label,
            va="center",
            ha="left",
            fontsize=8.4,
            color="#222222",
            zorder=15,
        )


def _build_panel_b(ax, colors):
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.set_aspect("auto")
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])

    # Top labels
    ax.text(8.0, 96.5, "初始阶段", ha="center", va="center", fontsize=8.5, color="#222222")
    ax.text(90.0, 96.5, "复现阶段", ha="center", va="center", fontsize=8.5, color="#222222")

    # Four stylized dual-lobe topology nodes
    _draw_manifold_node(ax, 8.2, 82.0, 6.7, 11.8, colors["a"], flip=False)
    _draw_manifold_node(ax, 19.2, 66.2, 6.7, 11.8, colors["b"], flip=False)
    _draw_manifold_node(ax, 90.0, 82.0, 6.7, 11.8, colors["a"], flip=True)
    _draw_manifold_node(ax, 78.6, 66.2, 6.7, 11.8, colors["b"], flip=True)

    # Central horizontal wide gradient arrows
    _draw_gradient_arrow(ax, 23.5, 75.5, 81.8, 3.0, 5.2, colors["a"])
    ax.text(
        48.5, 88.2, "A 类演化模态", ha="center", va="center", fontsize=8.7, color="#222222"
    )
    ax.text(
        48.5, 72.2, "主流程 ± 辅助干预 ± 协同调控", ha="center", va="center", fontsize=8.3, color="#222222"
    )
    _draw_gradient_arrow(ax, 28.5, 72.0, 63.0, 3.0, 5.2, colors["b"])
    ax.text(
        48.5, 55.6, "B 类稳态模态", ha="center", va="center", fontsize=8.7, color="#222222"
    )

    # Clean interlocking L/U ribbons using single smooth MplPath outlines (zero internal seams!)
    # 1) Gray left ribbon: wraps left side card and rises up behind 115/124 center boxes
    gray_verts = [
        (35.0, 49.0), (61.2, 49.0), (61.2, 3.0),
        (2.0, 3.0), (2.0, 28.0), (35.0, 28.0), (35.0, 49.0),
    ]
    gray_codes = [MplPath.MOVETO] + [MplPath.LINETO] * 5 + [MplPath.CLOSEPOLY]
    ax.add_patch(
        PathPatch(
            MplPath(gray_verts, gray_codes),
            facecolor=colors["gray_band"],
            edgecolor=colors["gray_edge"],
            linewidth=2.1,
            joinstyle="round",
            zorder=1,
        )
    )

    # 2) Yellow right U-ribbon: sweeps straight down behind 124 box, smooth curve at bottom center, right around card
    th_curve = np.linspace(np.pi, 1.5 * np.pi, 24)
    rc = 13.0
    cx_u, cy_u = 37.8 + rc, 3.0 + rc
    curve_pts = [(cx_u + rc * np.cos(t), cy_u + rc * np.sin(t)) for t in th_curve]
    yellow_verts = [
        (37.8, 49.0),
        (63.2, 49.0),
        (63.2, 28.0),
        (98.2, 28.0),
        (98.2, 3.0),
    ] + curve_pts[::-1] + [
        (37.8, 49.0),
    ]
    yellow_codes = [MplPath.MOVETO] + [MplPath.LINETO] * (len(yellow_verts) - 2) + [MplPath.CLOSEPOLY]
    ax.add_patch(
        PathPatch(
            MplPath(yellow_verts, yellow_codes),
            facecolor=mcolors.to_rgba(colors["yellow"], 0.68),
            edgecolor=colors["yellow_edge"],
            linewidth=2.1,
            joinstyle="round",
            zorder=3,
        )
    )

    # Two center summary boxes (teal left, plum right)
    ax.add_patch(
        Rectangle(
            (31.5, 31.8), 17.0, 17.0, facecolor="#FFFFFF", edgecolor=colors["b"], linewidth=1.6, zorder=7
        )
    )
    ax.text(
        40.0, 42.6, "115 样本", ha="center", va="center", fontsize=8.3, fontweight="bold", color="#222222", zorder=8
    )
    ax.text(
        40.0, 37.2, "304 次观测", ha="center", va="center", fontsize=8.1, color="#222222", zorder=8
    )

    ax.add_patch(
        Rectangle(
            (48.8, 31.8), 17.0, 17.0, facecolor="#FFFFFF", edgecolor=colors["a"], linewidth=1.6, zorder=7
        )
    )
    ax.text(
        57.3, 42.6, "124 样本", ha="center", va="center", fontsize=8.3, fontweight="bold", color="#222222", zorder=8
    )
    ax.text(
        57.3, 37.2, "277 次观测", ha="center", va="center", fontsize=8.1, color="#222222", zorder=8
    )

    # Orthogonal connector arrows from topology nodes to summary boxes
    # Left teal -> left box
    ax.annotate(
        "",
        xy=(31.3, 43.2),
        xytext=(18.8, 55.2),
        arrowprops=dict(
            arrowstyle="-|>,head_width=0.25,head_length=0.45",
            color=colors["b"],
            lw=1.5,
            connectionstyle="angle,angleA=-90,angleB=180,rad=0",
        ),
        zorder=5,
    )
    # Left plum -> left box
    ax.annotate(
        "",
        xy=(31.3, 34.5),
        xytext=(8.0, 70.6),
        arrowprops=dict(
            arrowstyle="-|>,head_width=0.25,head_length=0.45",
            color=colors["a"],
            lw=1.5,
            connectionstyle="angle,angleA=-90,angleB=180,rad=0",
        ),
        zorder=5,
    )
    # Right teal -> right box
    ax.annotate(
        "",
        xy=(66.0, 43.2),
        xytext=(78.6, 55.2),
        arrowprops=dict(
            arrowstyle="-|>,head_width=0.25,head_length=0.45",
            color=colors["b"],
            lw=1.5,
            connectionstyle="angle,angleA=-90,angleB=0,rad=0",
        ),
        zorder=5,
    )
    # Right plum -> right box
    ax.annotate(
        "",
        xy=(66.0, 34.5),
        xytext=(90.0, 70.6),
        arrowprops=dict(
            arrowstyle="-|>,head_width=0.25,head_length=0.45",
            color=colors["a"],
            lw=1.5,
            connectionstyle="angle,angleA=-90,angleB=0,rad=0",
        ),
        zorder=5,
    )

    # Four miniature dual-helix feature icons
    _draw_helix_icon(ax, 27.2, 48.0, 15.0, 4.4, -74, colors["b"], "#1E6E6E")
    _draw_helix_icon(ax, 24.5, 36.2, 14.5, 4.4, 52, colors["a"], "#5B2E56")
    _draw_helix_icon(ax, 70.0, 48.0, 15.0, 4.4, 74, colors["b"], "#1E6E6E")
    _draw_helix_icon(ax, 73.0, 36.2, 14.5, 4.4, -52, colors["a"], "#5B2E56")

    # Left inner white card: 时序统计数据
    ax.add_patch(
        Rectangle(
            (13.2, 6.2), 20.8, 18.8, facecolor="#FFFFFF", edgecolor=colors["gray_edge"], linewidth=1.25, zorder=8
        )
    )
    ax.text(23.6, 20.8, "时序统计数据", ha="center", va="center", fontsize=8.5, color="#222222", zorder=9)
    ax.text(20.6, 14.8, "112", ha="right", va="center", fontsize=8.2, fontweight="bold", color=colors["b"], zorder=9)
    ax.text(21.2, 14.8, "/", ha="center", va="center", fontsize=8.2, color="#222222", zorder=9)
    ax.text(21.8, 14.8, "119", ha="left", va="center", fontsize=8.2, fontweight="bold", color=colors["a"], zorder=9)
    ax.text(26.5, 14.8, "样本", ha="left", va="center", fontsize=8.1, color="#222222", zorder=9)

    ax.text(19.6, 9.7, "292", ha="right", va="center", fontsize=8.2, fontweight="bold", color=colors["b"], zorder=9)
    ax.text(20.2, 9.7, "/", ha="center", va="center", fontsize=8.2, color="#222222", zorder=9)
    ax.text(20.8, 9.7, "262", ha="left", va="center", fontsize=8.2, fontweight="bold", color=colors["a"], zorder=9)
    ax.text(25.5, 9.7, "次观测", ha="left", va="center", fontsize=8.1, color="#222222", zorder=9)

    # Mini curve icon card on far left
    ax.add_patch(
        Rectangle((3.6, 6.2), 7.8, 18.8, facecolor="#FFFFFF", edgecolor="#6B7280", linewidth=1.0, zorder=8)
    )
    ax.plot([4.6, 4.6, 10.6], [22.8, 8.6, 8.6], color="#374151", linewidth=0.9, zorder=9)
    tx = np.linspace(4.7, 10.4, 24)
    y_hi = 10.0 + 11.5 * np.exp(-0.32 * (tx - 4.7))
    y_lo = 9.0 + 11.5 * np.exp(-0.78 * (tx - 4.7))
    ax.plot(tx, y_hi, color=colors["b"], linewidth=1.35, zorder=10)
    ax.plot(tx, y_lo, color=colors["a"], linewidth=1.35, zorder=10)

    # Right inner white card: 多维特征数据
    ax.add_patch(
        Rectangle(
            (65.8, 6.2), 20.8, 18.8, facecolor="#FFFFFF", edgecolor=colors["yellow_edge"], linewidth=1.25, zorder=8
        )
    )
    ax.text(76.2, 20.8, "多维特征数据", ha="center", va="center", fontsize=8.5, color="#222222", zorder=9)
    ax.text(73.6, 14.8, "89", ha="right", va="center", fontsize=8.2, fontweight="bold", color=colors["b"], zorder=9)
    ax.text(74.2, 14.8, "/", ha="center", va="center", fontsize=8.2, color="#222222", zorder=9)
    ax.text(74.8, 14.8, "94", ha="left", va="center", fontsize=8.2, fontweight="bold", color=colors["a"], zorder=9)
    ax.text(78.5, 14.8, "样本", ha="left", va="center", fontsize=8.1, color="#222222", zorder=9)

    ax.text(72.2, 9.7, "178", ha="right", va="center", fontsize=8.2, fontweight="bold", color=colors["b"], zorder=9)
    ax.text(72.8, 9.7, "/", ha="center", va="center", fontsize=8.2, color="#222222", zorder=9)
    ax.text(73.4, 9.7, "188", ha="left", va="center", fontsize=8.2, fontweight="bold", color=colors["a"], zorder=9)
    ax.text(78.1, 9.7, "次观测", ha="left", va="center", fontsize=8.1, color="#222222", zorder=9)

    # Mini matrix/oncoprint icon card on far right
    ax.add_patch(
        Rectangle((88.4, 6.2), 8.2, 18.8, facecolor="#FFFFFF", edgecolor="#6B7280", linewidth=1.0, zorder=8)
    )
    ax.add_patch(
        Rectangle((89.3, 20.4), 3.1, 2.7, facecolor=colors["b"], edgecolor="#333333", linewidth=0.5, zorder=9)
    )
    ax.add_patch(
        Rectangle((92.6, 20.4), 3.1, 2.7, facecolor=colors["a"], edgecolor="#333333", linewidth=0.5, zorder=9)
    )
    ax.plot([92.5, 92.5], [7.8, 19.6], color="#9CA3AF", linewidth=0.6, zorder=9)
    for ry in [17.0, 14.0, 11.0, 8.8]:
        ax.plot([89.2, 95.8], [ry, ry], color="#E5E7EB", linewidth=0.55, zorder=8)
    dots_a = [(89.8, 17.0, "#F97316"), (91.4, 14.0, "#EF4444"), (90.5, 11.0, "#6B7280"),
              (93.4, 17.0, "#6B7280"), (94.8, 14.0, "#F97316"), (93.8, 11.0, "#EF4444"),
              (95.0, 8.8, "#6B7280"), (89.9, 8.8, "#F97316")]
    for dx, dy, dc in dots_a:
        ax.plot(dx, dy, marker="o", markersize=2.2, color=dc, zorder=10)


def _generate_swimmer_cohort(rng, n, durations_sorted, censor_prob_fn, density_factor=1.0):
    """Synthesize realistic multi-event timeline data per sample."""
    samples = []
    for i, dur in enumerate(durations_sorted):
        frac = i / max(1, n - 1)
        is_ongoing = rng.random() < censor_prob_fn(frac, dur)
        # Age/tier ordinal index 0..3
        tier = int(rng.choice([0, 1, 2, 3], p=[0.12, 0.42, 0.34, 0.12]))
        events = []
        # Baseline sampling ticks (1 to 4 events)
        n_base = int(rng.choice([1, 2, 3, 4], p=[0.18, 0.42, 0.28, 0.12]))
        base_ts = [0.0]
        if n_base > 1 and dur > 1.8:
            extra = np.sort(rng.uniform(0.6, dur * 0.88, size=n_base - 1))
            base_ts.extend(extra.tolist())
        for bt in base_ts:
            events.append(("base", float(bt)))
        # Auxiliary interventions along bar
        n_aux = int(np.clip(rng.poisson(1.5 * density_factor + 0.11 * dur), 0, 8))
        for _ in range(n_aux):
            t_ev = float(rng.uniform(0.3, max(0.5, dur * 0.94)))
            etype = str(
                rng.choice(
                    ["ev1", "ev2", "ev3", "ev4", "ev5", "ev6"],
                    p=[0.19, 0.16, 0.23, 0.25, 0.06, 0.11],
                )
            )
            events.append((etype, t_ev))
        samples.append({"dur": float(dur), "ongoing": bool(is_ongoing), "tier": tier, "events": events})
    return samples


def _draw_waterfall(ax, samples, main_color, colors, show_ylabel=False, annotation_lines=None, align_right=False):
    ax.set_facecolor("#FFFFFF")
    n = len(samples)
    xs = np.arange(n)

    # Bar width cleanly shows thin white-filled colored-outline columns
    bar_w = 0.76
    for i, s in enumerate(samples):
        dur = s["dur"]
        # Vertical bar from 0 downward
        ax.add_patch(
            Rectangle(
                (i - bar_w / 2.0, 0.0),
                bar_w,
                dur,
                facecolor=mcolors.to_rgba(main_color, 0.05),
                edgecolor=main_color,
                linewidth=0.72,
                zorder=2,
            )
        )
        # Top ordinal tier dot
        ax.plot(
            i,
            -0.68,
            marker="o",
            markersize=3.5,
            markerfacecolor=colors["tier"][s["tier"]],
            markeredgecolor="#4B5563",
            markeredgewidth=0.35,
            zorder=5,
        )
        # Ongoing / active downward arrow
        if s["ongoing"]:
            arrow_len = 1.25
            ax.annotate(
                "",
                xy=(i, dur + arrow_len),
                xytext=(i, dur - 0.05),
                arrowprops=dict(
                    arrowstyle="->,head_width=0.15,head_length=0.24",
                    color=main_color,
                    lw=0.95,
                ),
                zorder=4,
            )
        # Overlaid event markers along bar
        for etype, tev in s["events"]:
            if etype == "base":
                ax.plot([i - 0.44, i + 0.44], [tev, tev], color="#111827", linewidth=0.98, zorder=6)
            elif etype == "ev1":  # blue diamond
                ax.plot(
                    i, tev, marker="D", markersize=3.5,
                    markerfacecolor="#E0F2FE", markeredgecolor=colors["ev_blue"],
                    markeredgewidth=0.92, zorder=7,
                )
            elif etype == "ev2":  # red diamond
                ax.plot(
                    i, tev, marker="D", markersize=3.5,
                    markerfacecolor="#FEE2E2", markeredgecolor=colors["ev_red"],
                    markeredgewidth=0.92, zorder=7,
                )
            elif etype == "ev3":  # red inverted triangle
                ax.plot(
                    i, tev, marker="v", markersize=4.0,
                    markerfacecolor="#FFFFFF", markeredgecolor=colors["ev_red"],
                    markeredgewidth=0.90, zorder=7,
                )
            elif etype == "ev4":  # red upward triangle
                ax.plot(
                    i, tev, marker="^", markersize=4.0,
                    markerfacecolor="#FFFFFF", markeredgecolor=colors["ev_red"],
                    markeredgewidth=0.90, zorder=7,
                )
            elif etype == "ev5":  # amber square
                ax.plot(
                    i, tev, marker="s", markersize=3.5,
                    markerfacecolor=colors["ev_amber"], markeredgecolor=colors["ev_amber"],
                    markeredgewidth=0.5, zorder=7,
                )
            elif etype == "ev6":  # green cross
                ax.plot(
                    i, tev, marker="x", markersize=3.6,
                    color=colors["ev_green"], markeredgewidth=0.95, zorder=7,
                )

    # Crisp black y=0 baseline
    ax.axhline(0.0, color="#1F2937", linewidth=0.85, zorder=3)

    # Axis limits & inverted y-axis matching Nature Fig. 1c
    ax.set_xlim(-1.4, n + 0.4)
    ax.set_ylim(35.3, -1.6)
    ax.set_yticks([0, 5, 10, 15, 20, 25, 30, 35])
    ax.tick_params(axis="y", labelsize=8.5, colors="#1F2937", length=3.2, width=0.8)
    ax.set_xticks([])
    for sp in ("top", "right", "bottom"):
        ax.spines[sp].set_visible(False)
    ax.spines["left"].set_color("#374151")
    ax.spines["left"].set_linewidth(0.85)
    if show_ylabel:
        ax.set_ylabel("观测持续时长（年）", fontsize=9.5, color="#111827", labelpad=5)

    # Median horizontal dash-dot line & annotation text
    if annotation_lines:
        txt = "\n".join(annotation_lines)
        if align_right:
            ax.text(
                0.985,
                0.042,
                txt,
                transform=ax.transAxes,
                ha="right",
                va="bottom",
                fontsize=8.9,
                color="#1F2937",
                linespacing=1.38,
            )
        else:
            ax.text(
                0.015,
                0.042,
                txt,
                transform=ax.transAxes,
                ha="left",
                va="bottom",
                fontsize=8.9,
                color="#1F2937",
                linespacing=1.38,
            )


def _build_panel_c_legend(ax, colors):
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 10)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])

    # Three cleanly spaced legend columns matching original Fig. 1c
    col1 = [
        ("dash", "#111827", "基准采样"),
        ("blue_d", colors["ev_blue"], "一级调控"),
        ("red_d", colors["ev_red"], "联合调控 A"),
        ("red_v", colors["ev_red"], "持续调控 B"),
    ]
    col2 = [
        ("arrow", "#111827", "末次仍活跃"),
        ("red_u", colors["ev_red"], "强化干预 C"),
        ("amber_s", colors["ev_amber"], "辅助干预 D"),
        ("green_x", colors["ev_green"], "其他策略"),
    ]
    col3 = [
        ("dot", colors["tier"][0], "<25 分位等级"),
        ("dot", colors["tier"][1], "25–39 分位等级"),
        ("dot", colors["tier"][2], "40–55 分位等级"),
        ("dot", colors["tier"][3], ">55 分位等级"),
    ]

    ys = [8.1, 5.8, 3.5, 1.2]
    for (x0, items) in [(12.8, col1), (42.5, col2), (75.5, col3)]:
        for (kind, col, label), y in zip(items, ys):
            if kind == "dash":
                ax.plot([x0 - 0.7, x0 + 0.7], [y, y], color=col, linewidth=1.3)
            elif kind == "blue_d":
                ax.plot(x0, y, marker="D", markersize=5.4, markerfacecolor="#E0F2FE",
                        markeredgecolor=col, markeredgewidth=1.2)
            elif kind == "red_d":
                ax.plot(x0, y, marker="D", markersize=5.4, markerfacecolor="#FEE2E2",
                        markeredgecolor=col, markeredgewidth=1.2)
            elif kind == "red_v":
                ax.plot(x0, y, marker="v", markersize=6.0, markerfacecolor="#FFFFFF",
                        markeredgecolor=col, markeredgewidth=1.2)
            elif kind == "red_u":
                ax.plot(x0, y, marker="^", markersize=6.0, markerfacecolor="#FFFFFF",
                        markeredgecolor=col, markeredgewidth=1.2)
            elif kind == "amber_s":
                ax.plot(x0, y, marker="s", markersize=5.6, markerfacecolor=col,
                        markeredgecolor=col, markeredgewidth=0.6)
            elif kind == "green_x":
                ax.plot(x0, y, marker="x", markersize=5.8, color=col, markeredgewidth=1.4)
            elif kind == "arrow":
                ax.annotate(
                    "", xy=(x0 + 0.85, y), xytext=(x0 - 0.85, y),
                    arrowprops=dict(arrowstyle="->,head_width=0.22,head_length=0.32", color=col, lw=1.1),
                )
            elif kind == "dot":
                ax.plot(x0, y, marker="o", markersize=5.6, markerfacecolor=col,
                        markeredgecolor="#4B5563", markeredgewidth=0.55)
            ax.text(x0 + 1.9, y, label, ha="left", va="center", fontsize=8.8, color="#1F2937")


def main() -> None:
    colors = _resolve_colors()
    rng = np.random.default_rng(42)

    # Exact aspect ratio matching original 2166x1661 (ar=1.304)
    fig = plt.figure(figsize=(13.04, 10.0), facecolor="#FFFFFF")

    # Panel axes laid out to match original Fig. 1 proportions
    ax_a = fig.add_axes([0.008, 0.594, 0.422, 0.390])
    ax_b = fig.add_axes([0.432, 0.600, 0.558, 0.386])
    ax_leg = fig.add_axes([0.02, 0.492, 0.96, 0.095])
    ax_c1 = fig.add_axes([0.052, 0.024, 0.448, 0.460])
    ax_c2 = fig.add_axes([0.532, 0.024, 0.456, 0.460])

    # Panel letters a, b, c
    fig.text(0.008, 0.986, "a", fontsize=12.8, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.435, 0.986, "b", fontsize=12.8, fontweight="bold", color="#111111", va="top", ha="left")
    fig.text(0.008, 0.584, "c", fontsize=12.8, fontweight="bold", color="#111111", va="top", ha="left")

    # Build Panel a & b
    _build_panel_a(ax_a, colors)
    _build_panel_b(ax_b, colors)

    # Build Panel c Legend
    _build_panel_c_legend(ax_leg, colors)

    # Synthesize ascending durations for B (n=112) & descending durations for A (n=119)
    u_b = np.linspace(0, 1, 112)
    dur_b = 1.9 + 16.5 * (u_b ** 0.85) + 14.4 * (u_b ** 4.8) + rng.normal(0, 0.22, size=112)
    dur_b = np.sort(np.clip(dur_b, 1.5, 33.4))
    samples_b = _generate_swimmer_cohort(
        rng, 112, dur_b, lambda f, d: 0.72 + 0.14 * (1 - abs(f - 0.5)), density_factor=1.05
    )

    u_a = np.linspace(0, 1, 119)
    dur_a = 1.1 + 11.2 * ((1.0 - u_a) ** 1.15) + 16.2 * ((1.0 - u_a) ** 8.5) + rng.normal(0, 0.18, size=119)
    dur_a = np.sort(np.clip(dur_a, 0.9, 28.8))[::-1]
    samples_a = _generate_swimmer_cohort(
        rng, 119, dur_a, lambda f, d: 0.28 + 0.42 * f, density_factor=1.0
    )

    _draw_waterfall(
        ax_c1,
        samples_b,
        colors["b_vivid"],
        colors,
        show_ylabel=True,
        annotation_lines=[
            "B 类稳态模态样本 ($n$ = 112)",
            "中位时长 = 21.4 年",
            "95% CI [16.8–未达到]",
        ],
        align_right=False,
    )
    ax_c1.axhline(21.4, color=colors["b_vivid"], linestyle="-.", linewidth=1.35, zorder=5)

    _draw_waterfall(
        ax_c2,
        samples_a,
        colors["a_vivid"],
        colors,
        show_ylabel=False,
        annotation_lines=[
            "A 类演化模态样本 ($n$ = 119)",
            "中位时长 = 7.8 年",
            "95% CI [6.8–10.2]",
        ],
        align_right=True,
    )
    ax_c2.axhline(7.8, color=colors["a_vivid"], linestyle="-.", linewidth=1.35, zorder=5)

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00124.png"
    )
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
