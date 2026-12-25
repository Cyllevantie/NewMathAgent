import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import Polygon, Circle, Rectangle, PathPatch
from matplotlib.path import Path as MplPath
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return 4 activity colors: [衰减, 接收, 生成, 传输]."""
    default_colors = ["#00411E", "#006B9A", "#D1974F", "#75A189"]
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if pal_env or cust_env:
        pal = get_palette("auto")
        if len(pal) >= 4:
            return [pal[0], pal[1], pal[2], pal[3]]
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return [matplotlib.colors.to_hex(cmap(v)) for v in (0.12, 0.38, 0.65, 0.90)]
    return default_colors


# ---------------------------------------------------------------------------
# 1:1 extracted bubble matrix (9 rows x 103 cols)
# Each entry: (col_idx, radius_px_in_ref, category_idx)
# Categories: 0=衰减 (dark green), 1=接收 (blue), 2=生成 (amber), 3=传输 (sage)
# ---------------------------------------------------------------------------
N_ROWS = 9
N_COLS = 103

MATRIX_DATA = [
    [(0, 3.2, 2), (1, 2.9, 3), (2, 2.9, 3), (4, 4.0, 0), (5, 6.7, 1), (6, 4.1, 1), (11, 8.9, 1), (12, 6.1, 1), (13, 6.6, 1), (14, 5.8, 1), (18, 4.1, 2), (19, 4.1, 2), (20, 4.2, 2), (21, 4.1, 2), (22, 4.1, 2), (23, 3.2, 2), (24, 4.5, 3), (28, 2.9, 3), (29, 6.0, 3), (30, 3.0, 3), (34, 4.2, 1), (35, 5.2, 1), (36, 4.0, 1), (38, 5.8, 1), (39, 5.3, 1), (40, 3.2, 1), (41, 5.3, 1), (42, 4.1, 1), (46, 4.2, 2), (47, 3.2, 2), (48, 3.2, 2), (49, 4.7, 2), (50, 3.2, 2), (52, 3.2, 2), (53, 3.1, 2), (54, 3.2, 2), (55, 4.0, 0), (57, 3.9, 3), (59, 4.4, 3), (60, 3.0, 3), (63, 5.2, 1), (69, 3.2, 1), (70, 3.2, 1), (71, 5.8, 1), (72, 4.8, 1), (73, 5.3, 1), (74, 4.1, 2), (75, 4.1, 2), (76, 3.2, 2), (77, 3.0, 3), (78, 3.0, 3), (79, 3.1, 2), (80, 3.2, 2), (81, 4.1, 2), (83, 5.9, 3), (84, 3.9, 3), (85, 3.0, 3), (86, 2.9, 3), (87, 3.0, 3), (88, 7.7, 1), (89, 6.3, 1), (90, 4.8, 1), (91, 3.1, 1), (92, 3.2, 2), (93, 6.0, 3), (94, 5.8, 1), (95, 3.2, 2), (96, 3.2, 2), (97, 4.0, 0), (98, 3.1, 0), (99, 3.0, 3), (101, 3.8, 3)],
    [(0, 3.1, 2), (2, 5.6, 3), (4, 9.8, 0), (5, 6.6, 1), (6, 7.4, 1), (10, 7.2, 1), (11, 8.9, 1), (12, 5.4, 1), (13, 11.4, 1), (14, 6.3, 1), (18, 3.2, 2), (19, 4.1, 2), (20, 4.0, 2), (21, 4.0, 2), (22, 3.3, 2), (23, 3.2, 2), (24, 4.4, 3), (25, 2.9, 3), (27, 2.9, 3), (28, 3.8, 3), (29, 4.5, 3), (30, 3.0, 3), (31, 4.0, 1), (32, 3.2, 1), (33, 4.2, 1), (34, 3.2, 1), (35, 4.7, 1), (36, 4.7, 1), (38, 4.8, 1), (39, 4.0, 1), (40, 3.3, 1), (41, 5.7, 1), (42, 4.1, 1), (44, 3.3, 1), (46, 3.2, 2), (47, 3.1, 2), (48, 3.4, 2), (49, 8.4, 2), (50, 4.2, 2), (52, 6.5, 2), (53, 13.1, 2), (54, 7.2, 2), (55, 6.9, 0), (56, 3.0, 0), (59, 3.0, 3), (60, 3.0, 3), (62, 3.2, 1), (63, 4.0, 1), (69, 4.0, 1), (70, 3.2, 1), (71, 4.1, 1), (73, 3.3, 1), (74, 4.0, 2), (75, 3.2, 2), (76, 3.2, 2), (77, 3.0, 3), (78, 4.5, 3), (79, 3.2, 2), (80, 3.1, 2), (81, 4.7, 2), (82, 3.9, 3), (83, 3.0, 3), (84, 3.0, 3), (85, 3.8, 3), (86, 3.0, 3), (87, 3.0, 3), (88, 4.1, 1), (89, 10.1, 1), (90, 3.3, 1), (91, 3.2, 1), (92, 3.3, 2), (93, 4.0, 3), (94, 8.9, 1), (95, 3.4, 2), (96, 3.2, 2), (97, 3.1, 0), (98, 4.0, 0), (101, 3.9, 3)],
    [(0, 3.2, 2), (1, 3.0, 3), (2, 3.0, 3), (4, 5.1, 0), (9, 3.1, 1), (11, 7.7, 1), (12, 7.7, 1), (13, 7.5, 1), (14, 3.3, 1), (15, 4.1, 1), (18, 4.7, 2), (20, 3.1, 2), (21, 4.7, 2), (22, 4.1, 2), (23, 3.1, 2), (24, 4.4, 3), (25, 3.0, 3), (28, 5.5, 3), (29, 2.9, 3), (30, 5.5, 3), (32, 3.1, 1), (34, 3.1, 1), (35, 3.2, 1), (36, 3.2, 1), (39, 4.1, 1), (40, 3.2, 1), (41, 3.1, 1), (46, 3.1, 2), (47, 3.2, 2), (48, 3.1, 2), (50, 4.0, 2), (51, 4.1, 2), (52, 3.2, 2), (57, 3.0, 3), (58, 3.0, 3), (60, 3.0, 3), (61, 3.2, 1), (62, 3.1, 1), (63, 4.1, 1), (64, 4.7, 1), (66, 4.1, 1), (68, 3.2, 1), (70, 3.1, 1), (71, 3.2, 1), (72, 3.1, 1), (73, 3.2, 1), (75, 3.2, 2), (76, 3.1, 2), (77, 3.0, 3), (78, 3.0, 3), (79, 3.1, 2), (85, 3.0, 3), (86, 3.0, 3), (88, 4.1, 1), (89, 3.1, 1), (90, 5.2, 1), (91, 4.1, 1), (92, 3.2, 2), (95, 3.1, 2), (97, 3.1, 0), (98, 3.1, 0)],
    [(0, 3.2, 2), (1, 3.0, 3), (2, 2.9, 3), (4, 4.0, 0), (11, 6.2, 1), (12, 4.7, 1), (14, 3.2, 1), (15, 3.2, 1), (17, 3.1, 1), (18, 3.2, 2), (19, 3.2, 2), (20, 3.2, 2), (21, 4.1, 2), (22, 3.2, 2), (23, 3.2, 2), (24, 2.9, 3), (25, 3.4, 3), (26, 9.8, 3), (28, 4.0, 3), (29, 2.9, 3), (30, 3.0, 3), (31, 3.1, 1), (34, 3.2, 1), (38, 7.3, 1), (39, 4.1, 1), (40, 3.2, 1), (41, 3.1, 1), (46, 3.2, 2), (47, 3.2, 2), (48, 3.2, 2), (50, 4.1, 2), (51, 4.1, 2), (52, 3.2, 2), (53, 4.1, 2), (54, 3.2, 2), (57, 3.9, 3), (58, 3.0, 3), (60, 3.0, 3), (61, 3.2, 1), (62, 3.2, 1), (63, 3.1, 1), (64, 3.1, 1), (65, 4.7, 1), (66, 3.2, 1), (67, 4.1, 1), (68, 3.1, 1), (70, 3.2, 1), (71, 4.1, 1), (72, 4.1, 1), (73, 3.2, 1), (74, 4.1, 2), (75, 3.2, 2), (76, 3.2, 2), (77, 3.0, 3), (78, 3.0, 3), (79, 3.2, 2), (82, 3.0, 3), (86, 3.0, 3), (87, 3.0, 3), (88, 4.1, 1), (89, 3.2, 1), (90, 3.2, 1), (91, 3.1, 1), (92, 3.2, 2), (94, 4.1, 1), (95, 3.2, 2), (97, 3.1, 0), (98, 3.0, 0), (100, 3.0, 3), (102, 5.9, 3)],
    [(0, 3.2, 2), (1, 3.0, 3), (2, 6.4, 3), (4, 5.7, 0), (6, 3.2, 1), (7, 11.2, 1), (8, 8.7, 1), (9, 9.4, 1), (10, 5.1, 1), (11, 7.4, 1), (12, 4.0, 1), (13, 8.0, 1), (14, 3.5, 1), (15, 3.2, 1), (17, 9.2, 1), (18, 5.0, 2), (19, 4.1, 2), (20, 3.2, 2), (21, 4.0, 2), (22, 3.2, 2), (23, 4.7, 2), (24, 3.8, 3), (25, 3.0, 3), (26, 3.0, 3), (28, 3.0, 3), (29, 5.5, 3), (30, 3.8, 3), (31, 4.0, 1), (32, 4.0, 1), (33, 8.0, 1), (34, 3.5, 1), (35, 3.2, 1), (36, 3.2, 1), (38, 3.1, 1), (39, 5.3, 1), (40, 3.3, 1), (41, 3.2, 1), (42, 3.1, 1), (43, 4.0, 1), (44, 5.7, 1), (46, 3.2, 2), (47, 3.2, 2), (48, 3.2, 2), (49, 4.0, 2), (50, 4.7, 2), (51, 3.2, 2), (52, 3.2, 2), (54, 3.3, 2), (55, 5.2, 0), (57, 3.8, 3), (58, 3.0, 3), (59, 3.0, 3), (60, 3.0, 3), (61, 4.1, 1), (62, 3.2, 1), (63, 3.2, 1), (64, 4.0, 1), (65, 4.0, 1), (66, 3.2, 1), (67, 3.2, 1), (68, 3.2, 1), (70, 3.2, 1), (71, 3.1, 1), (72, 4.7, 1), (73, 3.3, 1), (74, 3.2, 2), (75, 3.1, 2), (76, 3.2, 2), (77, 3.0, 3), (78, 3.9, 3), (79, 4.0, 2), (81, 4.0, 2), (82, 3.0, 3), (84, 3.8, 3), (85, 3.0, 3), (86, 3.0, 3), (87, 3.0, 3), (88, 6.7, 1), (89, 3.2, 1), (90, 4.7, 1), (91, 3.2, 1), (92, 4.7, 2), (93, 7.8, 3), (94, 7.0, 1), (95, 3.2, 2), (96, 3.2, 2), (97, 3.1, 0), (98, 3.1, 0), (99, 5.5, 3), (100, 7.2, 3)],
    [(0, 3.1, 2), (1, 2.9, 3), (2, 5.5, 3), (3, 3.8, 3), (4, 4.0, 0), (7, 4.7, 1), (8, 5.3, 1), (9, 4.1, 1), (10, 6.1, 1), (11, 7.4, 1), (12, 4.0, 1), (13, 8.1, 1), (14, 3.5, 1), (15, 3.1, 1), (17, 9.5, 1), (18, 3.8, 2), (19, 4.8, 2), (20, 4.1, 2), (21, 4.0, 2), (22, 4.6, 2), (23, 3.1, 2), (24, 6.4, 3), (25, 3.8, 3), (28, 3.0, 3), (29, 5.9, 3), (30, 5.5, 3), (31, 5.7, 1), (32, 6.6, 1), (33, 5.2, 1), (34, 4.1, 1), (35, 3.2, 1), (36, 4.1, 1), (38, 4.7, 1), (39, 5.3, 1), (40, 3.2, 1), (41, 4.1, 1), (42, 4.1, 1), (44, 4.1, 1), (46, 3.1, 2), (47, 3.1, 2), (48, 4.1, 2), (50, 4.0, 2), (51, 3.1, 2), (52, 4.0, 2), (53, 4.7, 2), (54, 3.2, 2), (55, 4.0, 0), (56, 4.6, 0), (57, 5.0, 3), (58, 3.0, 3), (59, 2.9, 3), (60, 3.0, 3), (61, 3.1, 1), (62, 3.1, 1), (63, 4.1, 1), (64, 3.2, 1), (65, 3.1, 1), (66, 3.1, 1), (68, 4.7, 1), (70, 3.1, 1), (71, 3.1, 1), (72, 5.3, 1), (73, 3.2, 1), (74, 4.6, 2), (75, 4.1, 2), (76, 3.1, 2), (77, 3.0, 3), (78, 3.8, 3), (79, 4.1, 2), (80, 3.1, 2), (82, 2.9, 3), (84, 2.9, 3), (85, 3.0, 3), (86, 3.0, 3), (87, 5.5, 3), (88, 4.6, 1), (89, 4.1, 1), (91, 3.1, 1), (92, 3.2, 2), (93, 5.1, 3), (94, 10.2, 1), (95, 4.0, 2), (96, 3.2, 2), (97, 3.1, 0), (98, 3.9, 0), (99, 6.0, 3), (100, 8.4, 3)],
    [(0, 3.2, 2), (1, 3.0, 3), (2, 5.5, 3), (3, 3.0, 3), (4, 6.5, 0), (6, 3.3, 1), (7, 11.1, 1), (8, 7.4, 1), (9, 8.3, 1), (10, 4.7, 1), (11, 8.0, 1), (12, 4.3, 1), (13, 5.2, 1), (14, 3.2, 1), (15, 3.2, 1), (16, 3.2, 1), (18, 4.1, 2), (19, 3.2, 2), (20, 4.7, 2), (21, 4.1, 2), (22, 3.2, 2), (23, 5.3, 2), (24, 3.9, 3), (25, 3.0, 3), (27, 3.9, 3), (28, 4.0, 3), (29, 4.4, 3), (30, 5.1, 3), (31, 3.2, 1), (32, 4.1, 1), (33, 6.7, 1), (34, 4.1, 1), (35, 3.2, 1), (36, 3.2, 1), (38, 5.3, 1), (39, 5.2, 1), (40, 3.1, 1), (41, 4.0, 1), (42, 3.2, 1), (43, 4.7, 1), (44, 5.2, 1), (46, 3.2, 2), (48, 3.2, 2), (50, 5.2, 2), (51, 3.2, 2), (52, 3.2, 2), (53, 4.7, 2), (54, 3.1, 2), (55, 4.0, 0), (56, 4.1, 0), (57, 3.9, 3), (59, 3.1, 3), (60, 3.0, 3), (61, 7.7, 1), (62, 3.4, 1), (63, 4.1, 1), (64, 4.1, 1), (65, 3.2, 1), (66, 3.2, 1), (68, 3.2, 1), (69, 3.2, 1), (70, 4.1, 1), (71, 4.1, 1), (72, 4.1, 1), (73, 3.5, 1), (74, 9.4, 2), (76, 3.2, 2), (78, 3.8, 3), (79, 5.2, 2), (80, 3.2, 2), (81, 4.1, 2), (82, 3.9, 3), (84, 3.0, 3), (85, 2.8, 3), (86, 4.4, 3), (87, 3.8, 3), (88, 4.1, 1), (89, 4.1, 1), (91, 3.1, 1), (93, 3.9, 3), (94, 7.0, 1), (95, 3.2, 2), (96, 4.1, 2), (97, 3.1, 0), (98, 3.0, 0), (99, 5.0, 3), (100, 4.4, 3), (102, 3.0, 3)],
    [(0, 3.1, 2), (1, 2.9, 3), (2, 2.9, 3), (3, 3.8, 3), (4, 7.2, 0), (7, 9.2, 1), (8, 7.9, 1), (9, 6.6, 1), (10, 5.3, 1), (11, 5.7, 1), (12, 5.3, 1), (13, 5.8, 1), (14, 3.1, 1), (15, 3.1, 1), (16, 3.2, 1), (17, 3.2, 1), (19, 3.1, 2), (20, 4.1, 2), (21, 4.0, 2), (22, 4.1, 2), (23, 4.1, 2), (24, 3.0, 3), (26, 2.9, 3), (27, 3.8, 3), (28, 3.9, 3), (29, 5.0, 3), (31, 3.2, 1), (32, 6.6, 1), (33, 4.7, 1), (34, 3.1, 1), (35, 4.0, 1), (36, 4.1, 1), (37, 3.1, 1), (38, 4.8, 1), (39, 4.1, 1), (40, 3.2, 1), (41, 5.7, 1), (42, 4.7, 1), (43, 5.3, 1), (44, 5.3, 1), (45, 3.2, 1), (46, 3.1, 2), (47, 4.0, 2), (48, 4.1, 2), (49, 3.2, 2), (50, 4.0, 2), (51, 3.1, 2), (52, 3.1, 2), (53, 5.7, 2), (54, 3.2, 2), (55, 4.0, 0), (56, 4.0, 0), (57, 4.5, 3), (58, 3.0, 3), (59, 3.9, 3), (60, 3.8, 3), (61, 3.1, 1), (62, 3.1, 1), (63, 4.7, 1), (64, 4.0, 1), (65, 4.1, 1), (66, 3.1, 1), (67, 3.1, 1), (68, 3.2, 1), (69, 3.2, 1), (70, 3.1, 1), (71, 4.1, 1), (72, 4.6, 1), (73, 3.2, 1), (74, 3.1, 2), (75, 3.1, 2), (76, 3.1, 2), (77, 2.9, 3), (78, 2.9, 3), (79, 3.1, 2), (80, 3.1, 2), (82, 3.8, 3), (84, 3.0, 3), (85, 5.0, 3), (86, 4.5, 3), (87, 2.9, 3), (88, 6.6, 1), (89, 4.8, 1), (91, 3.1, 1), (92, 3.2, 2), (93, 3.8, 3), (94, 7.1, 1), (95, 3.1, 2), (96, 3.2, 2), (97, 3.0, 0), (98, 3.9, 0), (99, 4.4, 3), (100, 4.5, 3), (102, 3.8, 3)],
    [(0, 3.2, 2), (1, 2.9, 3), (2, 3.0, 3), (3, 3.0, 3), (4, 3.9, 0), (7, 10.4, 1), (8, 8.0, 1), (9, 7.4, 1), (10, 4.1, 1), (11, 5.7, 1), (12, 3.3, 1), (13, 6.6, 1), (14, 4.1, 1), (15, 3.2, 1), (16, 3.2, 1), (17, 4.0, 1), (19, 3.2, 2), (20, 4.6, 2), (21, 4.0, 2), (22, 3.2, 2), (23, 6.6, 2), (24, 3.0, 3), (25, 3.0, 3), (26, 3.9, 3), (27, 4.5, 3), (28, 3.8, 3), (29, 5.5, 3), (30, 3.0, 3), (31, 3.2, 1), (32, 7.0, 1), (33, 4.1, 1), (34, 3.2, 1), (35, 3.2, 1), (36, 4.0, 1), (37, 3.2, 1), (38, 5.8, 1), (39, 4.6, 1), (40, 3.3, 1), (41, 4.1, 1), (42, 4.1, 1), (43, 5.8, 1), (44, 4.1, 1), (45, 4.0, 1), (46, 3.2, 2), (47, 4.1, 2), (48, 3.2, 2), (49, 3.2, 2), (50, 3.2, 2), (51, 3.2, 2), (52, 3.2, 2), (53, 6.2, 2), (54, 3.3, 2), (55, 4.0, 0), (56, 4.5, 0), (57, 4.4, 3), (58, 3.0, 3), (59, 2.9, 3), (60, 3.0, 3), (61, 3.1, 1), (62, 3.2, 1), (63, 4.0, 1), (64, 4.0, 1), (65, 4.0, 1), (66, 3.2, 1), (67, 4.0, 1), (68, 3.2, 1), (69, 3.2, 1), (70, 3.1, 1), (71, 4.8, 1), (72, 3.2, 1), (73, 4.0, 1), (74, 3.2, 2), (75, 3.1, 2), (76, 3.1, 2), (77, 3.8, 3), (78, 3.9, 3), (79, 3.2, 2), (80, 4.1, 2), (81, 3.2, 2), (82, 5.0, 3), (84, 3.8, 3), (85, 3.9, 3), (86, 3.8, 3), (87, 3.0, 3), (88, 4.7, 1), (89, 3.1, 1), (91, 3.2, 1), (92, 3.3, 2), (93, 3.8, 3), (94, 8.0, 1), (95, 3.2, 2), (96, 3.2, 2), (97, 3.1, 0), (98, 4.5, 0), (99, 4.4, 3), (100, 3.8, 3), (102, 4.5, 3)],
]

# Desensitized Chinese system terminology (generic control/signal/module labels)
GROUPS = [
    (0, 17, "通道族 A"),
    (18, 45, "通道族 B"),
    (46, 73, "通道族 C"),
    (74, 91, "通道族 D"),
    (92, 93, "子族 E"),
    (94, 102, "通道族 F"),
]

COL_LABELS = [
    # Group A (18)
    "GnA1", "TrA1", "TrA2", "TrA3", "DcA1", "RxA1", "RxA2", "ChA1", "ChA2", "ChA3",
    "ChA4", "NdA1", "NdA2", "InA1", "FbA1", "FbA2", "FbA3", "FbA4",
    # Group B (28)
    "GnB1", "GnB2", "GnB3", "GnB4", "GnB5", "GnB6", "TrB1", "TrB2", "TrB_M", "TrB3",
    "TrB4", "TrB5", "TrB6", "TrB7", "RxB1", "RxB2", "RxB3", "RxB4", "RxB5", "RxB6",
    "LkB1", "AmB1", "MdB1", "MdB2", "MdB3", "CpB1", "CpB2", "DlB1",
    # Group C (28)
    "GnC1", "GnC2", "GnC3", "GnC4", "GnC5", "GnC6", "GnC7", "GnC8", "GnC9", "DcC1",
    "DcC2", "TrC1", "TrC2", "TrC3", "TrC4", "RxC1", "RxC2", "RxC3", "NdC1", "NdC2",
    "NdC3", "NdC4", "NdC5", "FbC1", "FbC2", "FbC3", "FbC4", "CpC1",
    # Group D (18)
    "GnD1", "GnD2", "GnD3", "TrD1", "TrD2", "GnD4", "GnD5", "GnD6", "TrD3", "BfD_N",
    "BfD7", "BfD9", "BfD10", "BfD11", "RxD1", "RxD2", "RxD3", "StD1",
    # Group E (2)
    "GnE1", "TrE1",
    # Group F (9)
    "RxF1", "GnF1", "GnF2", "DcF1", "DcF2", "TrF1", "TrF2", "TrF3", "TrF4",
]

ROW_LABELS = [
    ("基准节点", "架构 S1"),
    ("分支节点 B", "架构 S2"),
    ("分支节点 C", "架构 S3"),
    ("分支节点 D", "架构 S4"),
    ("分支节点 E", "架构 S5"),
    ("分支节点 F", "架构 S6"),
    ("分支节点 G", "架构 S7"),
    ("分支节点 H", "架构 S8"),
    ("终端节点", "架构 S9"),
]

ACTIVITY_NAMES = ["衰减", "接收", "生成", "传输"]


def _draw_node_glyph(ax, cx, cy, s, idx, color="#181A18"):
    """Draw sleek monochrome geometric topology icons matching reference ink weight."""
    if idx == 0:
        # Stacked vertical core pillar (dual-link tower)
        ax.add_patch(Circle((cx, cy + 0.62 * s), 0.22 * s, facecolor=color, edgecolor="none", zorder=5))
        ax.add_patch(Polygon([
            (cx - 0.16 * s, cy + 0.36 * s), (cx + 0.16 * s, cy + 0.36 * s),
            (cx + 0.24 * s, cy - 0.08 * s), (cx - 0.24 * s, cy - 0.08 * s),
        ], closed=True, facecolor=color, edgecolor="none", zorder=5))
        ax.plot([cx - 0.14 * s, cx - 0.20 * s], [cy - 0.08 * s, cy - 0.72 * s], color=color, lw=1.6, solid_capstyle="round", zorder=5)
        ax.plot([cx + 0.14 * s, cx + 0.20 * s], [cy - 0.08 * s, cy - 0.72 * s], color=color, lw=1.6, solid_capstyle="round", zorder=5)
        ax.plot([cx - 0.18 * s, cx - 0.34 * s], [cy + 0.28 * s, cy - 0.18 * s], color=color, lw=1.2, solid_capstyle="round", zorder=5)
        ax.plot([cx + 0.18 * s, cx + 0.34 * s], [cy + 0.28 * s, cy - 0.18 * s], color=color, lw=1.2, solid_capstyle="round", zorder=5)
    elif idx == 1:
        # Tapered diagonal shuttle prism
        ax.add_patch(Polygon([
            (cx - 0.85 * s, cy - 0.24 * s), (cx + 0.80 * s, cy + 0.26 * s),
            (cx + 0.88 * s, cy + 0.08 * s), (cx - 0.75 * s, cy - 0.42 * s),
        ], closed=True, facecolor=color, edgecolor="none", zorder=5))
    elif idx == 2:
        # Smooth S-wave conduit
        t = np.linspace(0, 1, 30)
        xs = cx + (t - 0.5) * 1.65 * s
        ys = cy + 0.38 * s * np.sin(2.0 * np.pi * t - 0.6)
        ax.plot(xs, ys, color=color, lw=2.3, solid_capstyle="round", zorder=5)
        ax.add_patch(Circle((xs[-1], ys[-1]), 0.12 * s, facecolor=color, edgecolor="none", zorder=5))
    elif idx == 3:
        # Winged diamond router
        ax.add_patch(Polygon([
            (cx - 0.82 * s, cy + 0.42 * s), (cx - 0.08 * s, cy + 0.08 * s),
            (cx - 0.72 * s, cy - 0.36 * s),
        ], closed=True, facecolor=color, edgecolor="none", alpha=0.88, zorder=5))
        ax.add_patch(Polygon([
            (cx + 0.82 * s, cy + 0.42 * s), (cx + 0.08 * s, cy + 0.08 * s),
            (cx + 0.72 * s, cy - 0.36 * s),
        ], closed=True, facecolor=color, edgecolor="none", alpha=0.88, zorder=5))
        ax.add_patch(patches.Ellipse((cx, cy + 0.02 * s), 0.32 * s, 0.92 * s, facecolor=color, edgecolor="none", zorder=6))
        ax.plot([cx, cx - 0.32 * s], [cy + 0.40 * s, cy + 0.68 * s], color=color, lw=0.9, zorder=5)
        ax.plot([cx, cx + 0.32 * s], [cy + 0.40 * s, cy + 0.68 * s], color=color, lw=0.9, zorder=5)
    elif idx == 4:
        # Multi-pin diagonal bus array
        p0 = np.array([cx - 0.62 * s, cy - 0.68 * s])
        p1 = np.array([cx + 0.62 * s, cy + 0.68 * s])
        ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=color, lw=3.6, solid_capstyle="round", zorder=5)
        perp = np.array([-0.71, 0.71])
        for f in np.linspace(0.12, 0.88, 7):
            m = p0 + f * (p1 - p0)
            ax.plot([m[0] - 0.30 * s * perp[0], m[0] + 0.30 * s * perp[0]],
                    [m[1] - 0.30 * s * perp[1], m[1] + 0.30 * s * perp[1]],
                    color=color, lw=1.0, solid_capstyle="round", zorder=4)
    elif idx == 5:
        # Suspended capsule sensor
        ax.plot([cx, cx], [cy - 0.78 * s, cy + 0.05 * s], color=color, lw=1.5, solid_capstyle="round", zorder=5)
        ax.add_patch(patches.Ellipse((cx, cy + 0.38 * s), 0.50 * s, 0.86 * s, facecolor=color, edgecolor="none", zorder=5))
    elif idx == 6:
        # Streamlined wedge relay
        ax.add_patch(Polygon([
            (cx - 0.90 * s, cy - 0.14 * s), (cx - 0.18 * s, cy + 0.30 * s),
            (cx + 0.72 * s, cy + 0.24 * s), (cx + 0.92 * s, cy - 0.04 * s),
            (cx + 0.48 * s, cy - 0.28 * s), (cx - 0.45 * s, cy - 0.28 * s),
        ], closed=True, facecolor=color, edgecolor="none", zorder=5))
        ax.plot([cx + 0.74 * s, cx + 0.94 * s], [cy + 0.20 * s, cy + 0.48 * s], color=color, lw=1.0, zorder=5)
        ax.plot([cx + 0.62 * s, cx + 0.80 * s], [cy + 0.24 * s, cy + 0.54 * s], color=color, lw=1.0, zorder=5)
    elif idx == 7:
        # Radial multi-port hub (6 curved links)
        ax.add_patch(Circle((cx, cy + 0.24 * s), 0.36 * s, facecolor=color, edgecolor="none", zorder=6))
        for ang_deg in (-160, -125, -90, -55, -20, 15):
            ang = np.deg2rad(ang_deg)
            t = np.linspace(0, 1, 16)
            rx = cx + 0.26 * s * np.cos(ang) + 0.72 * s * t * np.cos(ang) + 0.14 * s * np.sin(np.pi * t) * (-np.sin(ang))
            ry = cy + 0.14 * s + 0.26 * s * np.sin(ang) + 0.68 * s * t * np.sin(ang) + 0.14 * s * np.sin(np.pi * t) * np.cos(ang)
            ax.plot(rx, ry, color=color, lw=1.6 - 0.7 * t.mean(), solid_capstyle="round", zorder=5)
    elif idx == 8:
        # Twin-fin beacon node
        ax.add_patch(patches.Ellipse((cx, cy + 0.10 * s), 0.68 * s, 0.76 * s, facecolor=color, edgecolor="none", zorder=6))
        ax.add_patch(patches.Ellipse((cx - 0.36 * s, cy + 0.26 * s), 0.28 * s, 0.40 * s, angle=25, facecolor=color, edgecolor="none", zorder=5))
        ax.add_patch(patches.Ellipse((cx + 0.36 * s, cy + 0.26 * s), 0.28 * s, 0.40 * s, angle=-25, facecolor=color, edgecolor="none", zorder=5))
        for dx in (-0.22, -0.07, 0.07, 0.22):
            ax.plot([cx + dx * s, cx + 1.55 * dx * s], [cy - 0.20 * s, cy - 0.72 * s],
                    color=color, lw=1.35, solid_capstyle="round", zorder=5)


def build_figure(out_png: Path):
    colors = _resolve_colors()

    # Exact aspect ratio of reference: 2301 x 905 = 2.54254
    fig_w = 11.505
    fig_h = 4.525
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Main heatmap axes matching reference pixel box: x=[77,1913], y=[113,659]
    ax_left = 0.032
    ax_bottom = 0.270
    ax_width = 0.794
    ax_height = 0.605
    ax = fig.add_axes([ax_left, ax_bottom, ax_width, ax_height])
    ax.set_facecolor("#FFFFFF")

    # Coordinate space: x in [-0.65, N_COLS - 0.35], y in [-0.65, N_ROWS - 0.35] (row 0 at top)
    ax.set_xlim(-0.62, N_COLS - 0.38)
    ax.set_ylim(N_ROWS - 0.38, -0.62)

    # Subtle internal grid lines matching reference
    for ci in range(N_COLS):
        ax.axvline(ci, color="#EAECEC", lw=0.45, zorder=0)
    for ri in range(N_ROWS):
        ax.axhline(ri, color="#EAECEC", lw=0.45, zorder=0)

    # Linear area scaling matching reference:
    # In reference (2301x905), box is 1836x546 px, legend areas: 10->127, 20->229, 30->332, 40->439 px.
    # At fig_w=11.505 in, 1 in = 200 ref-px -> 1 ref-px = 72/200 = 0.36 pt.
    # Matplotlib scatter s is area in pt^2: s = area_px * (0.36 ** 2) = area_px * 0.1296.
    px_to_pt = 72.0 / 200.0
    xs_all, ys_all, ss_all, cs_all = [], [], [], []
    for ri, row_entries in enumerate(MATRIX_DATA):
        for ci, rad_px, cat in row_entries:
            xs_all.append(ci)
            ys_all.append(ri)
            area_pt2 = np.pi * (rad_px * px_to_pt) ** 2
            ss_all.append(area_pt2)
            cs_all.append(colors[cat])

    ax.scatter(
        xs_all, ys_all,
        s=ss_all,
        c=cs_all,
        edgecolors="none",
        linewidths=0,
        zorder=3,
    )

    # Crisp dark outer frame
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_edgecolor("#2A2C2B")
        spine.set_linewidth(0.85)

    # Bottom ticks & vertical rotated x labels
    ax.set_xticks(range(N_COLS))
    ax.set_xticklabels(COL_LABELS, rotation=90, fontsize=5.3, color="#222422", va="top", ha="center")
    ax.tick_params(axis="x", which="both", bottom=True, top=False, length=3.0, width=0.55, color="#2A2C2B", pad=2.0)

    # Right ticks only (labels drawn cleanly in overlay axes)
    ax.set_yticks(range(N_ROWS))
    ax.set_yticklabels([])
    ax.tick_params(axis="y", which="both", left=False, right=True, length=3.2, width=0.55, color="#2A2C2B")

    # Overlay axes spanning full figure for top group headers, row labels, icons, dendrogram, legends
    ax_ov = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_ov.set_xlim(0.0, 1.0)
    ax_ov.set_ylim(0.0, 1.0)
    ax_ov.set_xticks([])
    ax_ov.set_yticks([])

    def data_x_to_fig(cx):
        return ax_left + ax_width * (cx - (-0.62)) / (N_COLS - 0.38 - (-0.62))

    def data_y_to_fig(ry):
        # ry=0 is top, ry=N_ROWS-1 is bottom
        return ax_bottom + ax_height * ((N_ROWS - 0.38) - ry) / ((N_ROWS - 0.38) - (-0.62))

    # Panel label "g" top-left
    ax_ov.text(
        ax_left, 0.903, "g",
        fontsize=12.5, fontweight="bold", color="#111211",
        ha="left", va="bottom",
    )

    # Top group bars & centered Chinese headers
    bar_y = ax_bottom + ax_height + 0.015
    txt_y = bar_y + 0.013
    for c0, c1, title in GROUPS:
        x0 = data_x_to_fig(c0 - 0.32)
        x1 = data_x_to_fig(c1 + 0.32)
        ax_ov.plot([x0, x1], [bar_y, bar_y], color="#1E201E", lw=1.0, solid_capstyle="butt")
        ax_ov.text(
            0.5 * (x0 + x1), txt_y, title,
            fontsize=8.6, color="#1D1F1D", ha="center", va="bottom",
        )

    # Right-side row labels, geometric topology icons, and exact dendrogram
    # Check aspect ratio correction for circular icons in ax_ov
    aspect_fig = fig_w / fig_h  # ~2.5425

    def draw_icon_fig(fx, fy, radius_y, idx):
        # Local transform helper drawing in isotropic units via dedicated tiny axes
        w_ax = (radius_y * 2.3) / aspect_fig
        h_ax = radius_y * 2.3
        ia = fig.add_axes([fx - w_ax / 2, fy - h_ax / 2, w_ax, h_ax], frameon=False)
        ia.set_xlim(-1.05, 1.05)
        ia.set_ylim(-1.05, 1.05)
        ia.set_aspect("equal")
        ia.set_xticks([])
        ia.set_yticks([])
        _draw_node_glyph(ia, 0.0, 0.0, 0.96, idx, color="#1A1C1A")

    label_x = ax_left + ax_width + 0.008
    icon_x = 0.896
    tree_x0 = 0.909  # start of leaf horizontal branches

    for ri, (line1, line2) in enumerate(ROW_LABELS):
        ry = data_y_to_fig(ri)
        ax_ov.text(
            label_x, ry + 0.013, line1,
            fontsize=7.3, color="#181A18", ha="left", va="center",
        )
        ax_ov.text(
            label_x, ry - 0.015, line2,
            fontsize=6.5, style="italic", color="#3A3C3A", ha="left", va="center",
        )
        draw_icon_fig(icon_x, ry, 0.022, ri)

    # Exact orthogonal dendrogram matching reference topology:
    # (((0, 1)), ((2, 3), ((4, 5), (6, (7, 8)))))
    y_leaf = [data_y_to_fig(ri) for ri in range(N_ROWS)]
    tx_d1 = 0.922
    tx_d2 = 0.935
    tx_d3 = 0.948
    tx_d4 = 0.961
    tx_d5 = 0.974
    tree_lw = 0.85
    tree_col = "#222422"

    def join_pair(x_l1, y1, x_l2, y2, x_join):
        ax_ov.plot([x_l1, x_join], [y1, y1], color=tree_col, lw=tree_lw, solid_capstyle="projecting")
        ax_ov.plot([x_l2, x_join], [y2, y2], color=tree_col, lw=tree_lw, solid_capstyle="projecting")
        ax_ov.plot([x_join, x_join], [min(y1, y2), max(y1, y2)], color=tree_col, lw=tree_lw, solid_capstyle="projecting")
        return 0.5 * (y1 + y2)

    # Level 1 clades
    y_01 = join_pair(tree_x0, y_leaf[0], tree_x0, y_leaf[1], tx_d1)
    y_23 = join_pair(tree_x0, y_leaf[2], tree_x0, y_leaf[3], tx_d1)
    y_45 = join_pair(tree_x0, y_leaf[4], tree_x0, y_leaf[5], tx_d1)
    y_78 = join_pair(tree_x0, y_leaf[7], tree_x0, y_leaf[8], tx_d1)

    # Level 2: (6, (7,8))
    y_678 = join_pair(tree_x0, y_leaf[6], tx_d1, y_78, tx_d2)

    # Level 3: ((4,5), (6,(7,8)))
    y_45678 = join_pair(tx_d1, y_45, tx_d2, y_678, tx_d3)

    # Level 4: ((2,3), ((4,5), (6,(7,8))))
    y_2345678 = join_pair(tx_d1, y_23, tx_d3, y_45678, tx_d4)

    # Level 5 (root): ((0,1), rest)
    join_pair(tx_d1, y_01, tx_d4, y_2345678, tx_d5)

    # Bottom legends (Activity + Size) centered below heatmap
    leg_y = 0.095
    ax_leg = fig.add_axes([0.14, 0.04, 0.62, 0.11], frameon=False)
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.set_xticks([])
    ax_leg.set_yticks([])

    # Activity legend
    ax_leg.text(0.075, 0.50, "功能类型：", fontsize=8.3, color="#1D1F1D", ha="left", va="center")
    act_xs = [0.200, 0.302, 0.404, 0.506]
    for xi, name, col in zip(act_xs, ACTIVITY_NAMES, colors):
        ax_leg.scatter([xi], [0.50], s=32.0, c=[col], edgecolors="none", zorder=4)
        ax_leg.text(xi + 0.014, 0.50, name, fontsize=8.3, color="#1D1F1D", ha="left", va="center")

    # Size legend (exact proportional areas matching reference: 10->127, 20->229, 30->332, 40->439 ref-px^2)
    ax_leg.text(0.622, 0.50, "特征\n数量", fontsize=8.1, color="#1D1F1D", ha="left", va="center", linespacing=1.22)
    sz_vals = [10, 20, 30, 40]
    sz_area_px = [127.0, 229.0, 332.0, 439.0]
    sz_xs = [0.715, 0.785, 0.860, 0.940]
    for xi, val, apx in zip(sz_xs, sz_vals, sz_area_px):
        s_pt2 = apx * (px_to_pt ** 2)
        ax_leg.scatter([xi], [0.50], s=s_pt2, c=["#1F211F"], edgecolors="none", zorder=4)
        ax_leg.text(xi + 0.020, 0.50, str(val), fontsize=8.3, color="#1D1F1D", ha="left", va="center")

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    build_figure(out_png)


if __name__ == "__main__":
    main()
