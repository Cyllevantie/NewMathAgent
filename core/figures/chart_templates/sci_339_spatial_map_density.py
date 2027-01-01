import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.collections import PatchCollection
from matplotlib.patches import Polygon
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _albers_conus(lon, lat):
    """Albers Equal Area Conic projection centered on the contiguous US."""
    phi1 = np.radians(29.5)
    phi2 = np.radians(45.5)
    phi0 = np.radians(37.5)
    lam0 = np.radians(-96.0)
    n = 0.5 * (np.sin(phi1) + np.sin(phi2))
    c = np.cos(phi1) ** 2 + 2.0 * n * np.sin(phi1)
    rho0 = np.sqrt(c - 2.0 * n * np.sin(phi0)) / n

    phi = np.radians(np.asarray(lat, dtype=float))
    lam = np.radians(np.asarray(lon, dtype=float))
    theta = n * (lam - lam0)
    rho = np.sqrt(c - 2.0 * n * np.sin(phi)) / n
    x = rho * np.sin(theta)
    y = rho0 - rho * np.cos(theta)
    return x, y


def _build_conus_states():
    """Shared-vertex topological polygons for the 48 contiguous US states."""
    # Named corner vertices & waypoints (lon, lat)
    V = {
        # Pacific & West corners
        "WA_NW": (-124.73, 48.38), "WA_SJF": (-123.50, 48.15), "WA_PS": (-122.40, 47.60),
        "WA_BC_W": (-122.76, 49.00), "WA_ID_N": (-117.03, 49.00),
        "OR_NW": (-124.08, 46.25), "WA_OR_C1": (-123.10, 46.15), "WA_OR_C2": (-122.35, 45.56),
        "WA_OR_C3": (-121.20, 45.64), "WA_OR_C4": (-119.30, 45.93), "WA_OR_ID": (-116.92, 46.00),
        "OR_ID_1": (-116.47, 45.56), "OR_ID_2": (-117.18, 44.62), "OR_ID_3": (-117.02, 43.80),
        "ID_MT_W": (-116.05, 49.00), "ID_MT_1": (-116.05, 47.55), "ID_MT_2": (-115.60, 46.95),
        "ID_MT_3": (-114.62, 46.52), "ID_MT_4": (-114.40, 45.65), "ID_MT_5": (-113.55, 45.05),
        "ID_MT_6": (-112.90, 44.50), "ID_MT_WY": (-111.05, 44.47),
        "ID_NV_UT": (-114.04, 42.00), "ID_OR_NV": (-117.02, 42.00), "ID_WY_UT": (-111.05, 42.00),
        "CA_OR_W": (-124.21, 42.00), "CA_NV_N": (-120.00, 42.00), "CA_NV_T": (-120.00, 39.00),
        "CA_NV_AZ": (-114.63, 35.00), "CA_AZ_S": (-114.72, 32.72),
        "NV_UT_AZ": (-114.04, 37.00), "NV_AZ_1": (-114.04, 36.12), "NV_AZ_2": (-114.72, 35.98),
        "MT_ND_N": (-104.05, 49.00), "MT_SD_ND": (-104.05, 45.94), "MT_WY_E": (-104.05, 45.00),
        "WY_CO_UT": (-109.05, 41.00), "WY_NE_SD": (-104.05, 43.00), "WY_NE_CO": (-104.05, 41.00),
        "UT_WY_CO": (-111.05, 41.00), "FC": (-109.05, 37.00),  # Four Corners
        "CO_NE_KS": (-102.05, 40.00), "CO_NE_W": (-102.05, 41.00), "CO_KS_OK": (-102.05, 37.00),
        "CO_OK_NM": (-103.00, 37.00),
        "AZ_MX_W": (-111.07, 31.33), "AZ_NM_MX": (-109.05, 31.33),
        "NM_TX_MX": (-106.53, 31.78), "NM_TX_SW": (-106.64, 32.00), "NM_TX_E": (-103.06, 32.00),
        "NM_OK_TX": (-103.00, 36.50),
        # Plains
        "ND_MN_N": (-97.23, 49.00), "ND_MN_1": (-96.83, 48.00), "ND_MN_2": (-96.76, 46.85),
        "ND_SD_MN": (-96.56, 45.94),
        "SD_MN_IA": (-96.45, 43.50), "SD_IA_NE": (-96.48, 42.49), "SD_NE_1": (-97.60, 42.85),
        "SD_NE_2": (-98.50, 43.00),
        "NE_IA_MO": (-95.77, 40.58), "NE_IA_1": (-96.15, 41.60), "NE_IA_2": (-95.92, 41.20),
        "NE_KS_MO": (-95.31, 40.00),
        "KS_MO_1": (-94.88, 39.50), "KS_MO_2": (-94.62, 39.12), "KS_OK_MO": (-94.62, 37.00),
        "OK_MO_AR": (-94.62, 36.50), "OK_AR_TX": (-94.48, 33.64),
        "OK_TX_1": (-100.00, 36.50), "OK_TX_2": (-100.00, 34.56), "OK_TX_3": (-99.10, 34.25),
        "OK_TX_4": (-98.10, 34.12), "OK_TX_5": (-97.10, 33.85), "OK_TX_6": (-96.15, 33.88),
        "OK_TX_7": (-95.25, 33.90),
        "TX_AR_LA": (-94.04, 33.02), "TX_LA_1": (-94.04, 31.99), "TX_LA_2": (-93.70, 31.30),
        "TX_LA_3": (-93.72, 30.65), "TX_LA_G": (-93.84, 29.72),
        # Upper Midwest & Great Lakes
        "MN_CA_1": (-95.15, 49.38), "MN_CA_2": (-94.60, 48.72), "MN_CA_3": (-93.40, 48.62),
        "MN_CA_4": (-92.40, 48.20), "MN_CA_5": (-91.10, 48.08), "MN_CA_6": (-89.55, 47.99),
        "MN_WI_LS": (-92.10, 46.75), "MN_WI_1": (-92.29, 46.66), "MN_WI_2": (-92.75, 45.75),
        "MN_WI_3": (-92.76, 44.75), "MN_WI_4": (-91.95, 44.28), "MN_WI_IA": (-91.22, 43.50),
        "IA_WI_IL": (-90.64, 42.51), "IA_IL_1": (-90.15, 42.08), "IA_IL_2": (-90.55, 41.52),
        "IA_IL_3": (-91.05, 41.15), "IA_IL_MO": (-91.42, 40.38),
        "MO_IL_1": (-91.38, 39.75), "MO_IL_2": (-90.65, 38.92), "MO_IL_3": (-90.15, 38.62),
        "MO_IL_4": (-90.28, 38.05), "MO_IL_5": (-89.50, 37.55), "MO_IL_KY": (-89.14, 36.99),
        "MO_KY_TN": (-89.30, 36.50), "MO_AR_1": (-90.15, 36.50), "MO_AR_2": (-90.38, 36.00),
        "MO_AR_TN": (-89.60, 36.00),
        "WI_MI_LS": (-90.42, 46.56), "WI_MI_1": (-89.95, 46.22), "WI_MI_2": (-88.65, 46.02),
        "WI_MI_3": (-87.95, 45.75), "WI_MI_4": (-87.65, 45.10), "WI_IL_LM": (-87.80, 42.49),
        "IL_IN_LM": (-87.52, 41.76), "IL_IN_1": (-87.52, 39.35), "IL_IN_2": (-87.65, 38.75),
        "IL_IN_KY": (-88.03, 37.80), "IL_KY_1": (-88.50, 37.45),
        "IN_MI_LM": (-86.62, 41.76), "IN_MI_OH": (-84.81, 41.76),
        "IN_OH_KY": (-84.81, 39.10), "IN_KY_1": (-85.40, 38.68), "IN_KY_2": (-85.75, 38.26),
        "IN_KY_3": (-86.50, 37.98), "IN_KY_4": (-87.25, 37.90),
        "MI_OH_LE": (-83.45, 41.73),
        "OH_PA_LE": (-80.52, 41.98), "OH_PA_WV": (-80.52, 40.64),
        "OH_WV_1": (-80.82, 39.75), "OH_WV_2": (-81.55, 39.35), "OH_WV_3": (-82.12, 38.95),
        "OH_WV_KY": (-82.59, 38.42), "OH_KY_1": (-83.10, 38.68), "OH_KY_2": (-83.90, 38.72),
        "OH_KY_3": (-84.48, 39.10),
        # South Central
        "AR_TN_1": (-90.15, 35.15), "AR_TN_MS": (-90.31, 35.00),
        "AR_MS_1": (-90.75, 34.45), "AR_MS_2": (-91.15, 33.75), "AR_MS_LA": (-91.17, 33.00),
        "LA_MS_1": (-91.22, 32.30), "LA_MS_2": (-91.62, 31.35), "LA_MS_3": (-91.64, 31.00),
        "LA_MS_4": (-89.74, 31.00), "LA_MS_5": (-89.76, 30.50), "LA_MS_G": (-89.52, 30.18),
        "MS_AL_TN": (-88.20, 35.00), "MS_AL_1": (-88.15, 34.00), "MS_AL_2": (-88.47, 31.85),
        "MS_AL_G": (-88.42, 30.25),
        "AL_TN_GA": (-85.61, 34.99), "AL_GA_1": (-85.18, 32.87), "AL_GA_2": (-84.97, 32.30),
        "AL_GA_FL": (-85.00, 31.00), "AL_FL_1": (-87.60, 31.00), "AL_FL_G": (-87.52, 30.28),
        "KY_TN_W": (-89.30, 36.50), "KY_TN_1": (-88.05, 36.68), "KY_TN_2": (-86.60, 36.64),
        "KY_TN_3": (-85.20, 36.62), "KY_TN_VA": (-83.68, 36.60),
        "KY_VA_1": (-82.90, 36.95), "KY_VA_WV": (-81.97, 37.54),
        "TN_VA_NC": (-81.68, 36.59), "TN_NC_1": (-82.35, 36.12), "TN_NC_2": (-83.15, 35.75),
        "TN_NC_3": (-83.95, 35.48), "TN_NC_GA": (-84.32, 34.99),
        # Southeast & Mid-Atlantic
        "GA_FL_1": (-82.22, 30.57), "GA_FL_2": (-82.00, 30.80), "GA_FL_A": (-81.45, 30.72),
        "GA_SC_NC": (-83.11, 35.00), "GA_SC_1": (-82.65, 34.35), "GA_SC_2": (-81.92, 33.48),
        "GA_SC_3": (-81.32, 32.55), "GA_SC_A": (-80.88, 32.04),
        "SC_NC_1": (-80.78, 35.12), "SC_NC_2": (-79.68, 34.80), "SC_NC_A": (-78.55, 33.86),
        "NC_VA_1": (-81.68, 36.59), "NC_VA_A": (-75.86, 36.55),
        "VA_WV_1": (-81.35, 37.25), "VA_WV_2": (-80.42, 37.48), "VA_WV_3": (-79.75, 38.30),
        "VA_WV_4": (-79.15, 38.95), "VA_WV_MD": (-77.72, 39.32),
        "VA_MD_1": (-77.45, 39.02), "VA_MD_2": (-77.04, 38.80), "VA_MD_3": (-76.35, 38.04),
        "VA_MD_A": (-75.25, 38.02),
        "WV_MD_PA": (-79.48, 39.72), "WV_PA_1": (-80.52, 39.72),
        "MD_PA_DE": (-75.79, 39.72), "MD_DE_1": (-75.79, 38.45), "MD_DE_A": (-75.05, 38.45),
        "DE_PA_NJ": (-75.56, 39.84), "DE_NJ_1": (-75.50, 39.50),
        "PA_NJ_NY": (-74.69, 41.36), "PA_NJ_1": (-75.15, 40.95), "PA_NJ_2": (-74.76, 40.22),
        "PA_NJ_3": (-75.16, 39.95), "PA_NY_LE": (-79.76, 42.27), "PA_NY_1": (-79.76, 42.00),
        "PA_NY_2": (-75.36, 42.00),
        # Northeast
        "NY_NJ_A": (-74.02, 40.68), "NY_CT_1": (-73.66, 41.02), "NY_CT_MA": (-73.49, 42.05),
        "NY_MA_VT": (-73.27, 42.75), "NY_VT_CA": (-73.34, 45.01),
        "VT_NH_CA": (-71.50, 45.01), "VT_NH_1": (-71.95, 44.32), "VT_NH_2": (-72.32, 43.65),
        "VT_NH_MA": (-72.46, 42.73),
        "NH_ME_CA": (-71.08, 45.30), "NH_ME_1": (-70.98, 43.75), "NH_ME_A": (-70.70, 43.07),
        "MA_NH_A": (-70.82, 42.88), "MA_CT_RI": (-71.80, 42.02), "MA_RI_A": (-71.12, 41.50),
        "CT_RI_A": (-71.86, 41.32),
    }

    def p(*keys_or_pts):
        out = []
        for item in keys_or_pts:
            if isinstance(item, str):
                out.append(V[item])
            else:
                out.append(item)
        return out

    states = {}

    states["WA"] = p(
        "WA_BC_W", "WA_ID_N", "WA_OR_ID", "WA_OR_C4", "WA_OR_C3", "WA_OR_C2", "WA_OR_C1",
        "OR_NW", (-124.22, 46.95), (-124.70, 47.90), "WA_NW", "WA_SJF", (-122.75, 48.10),
        "WA_PS", (-122.42, 48.35), (-122.65, 48.75),
    )
    states["OR"] = p(
        "OR_NW", "WA_OR_C1", "WA_OR_C2", "WA_OR_C3", "WA_OR_C4", "WA_OR_ID",
        "OR_ID_1", "OR_ID_2", "OR_ID_3", "ID_OR_NV", "CA_NV_N", "CA_OR_W",
        (-124.55, 42.85), (-124.18, 43.95), (-124.06, 45.10),
    )
    states["CA"] = p(
        "CA_OR_W", "CA_NV_N", "CA_NV_T", "CA_NV_AZ", "CA_AZ_S",
        (-117.12, 32.53), (-117.40, 33.15), (-118.42, 33.90), (-119.55, 34.42),
        (-120.62, 34.56), (-121.45, 35.85), (-122.42, 37.35), (-122.52, 37.78),
        (-123.35, 38.65), (-123.80, 39.55), (-124.40, 40.42), (-124.15, 41.25),
    )
    states["ID"] = p(
        "WA_ID_N", "ID_MT_W", "ID_MT_1", "ID_MT_2", "ID_MT_3", "ID_MT_4", "ID_MT_5",
        "ID_MT_6", "ID_MT_WY", "ID_WY_UT", "ID_NV_UT", "ID_OR_NV", "OR_ID_3",
        "OR_ID_2", "OR_ID_1", "WA_OR_ID",
    )
    states["NV"] = p(
        "CA_NV_N", "ID_OR_NV", "ID_NV_UT", "NV_UT_AZ", "NV_AZ_1", "NV_AZ_2",
        "CA_NV_AZ", "CA_NV_T",
    )
    states["MT"] = p(
        "ID_MT_W", "MT_ND_N", "MT_SD_ND", "MT_WY_E", "ID_MT_WY", "ID_MT_6", "ID_MT_5",
        "ID_MT_4", "ID_MT_3", "ID_MT_2", "ID_MT_1",
    )
    states["WY"] = p(
        "ID_MT_WY", "MT_WY_E", "WY_NE_SD", "WY_NE_CO", "WY_CO_UT", "UT_WY_CO", "ID_WY_UT",
    )
    states["UT"] = p(
        "ID_NV_UT", "ID_WY_UT", "UT_WY_CO", "WY_CO_UT", "FC", "NV_UT_AZ",
    )
    states["AZ"] = p(
        "NV_UT_AZ", "FC", "AZ_NM_MX", "AZ_MX_W", "CA_AZ_S", "CA_NV_AZ", "NV_AZ_2", "NV_AZ_1",
    )
    states["CO"] = p(
        "WY_CO_UT", "WY_NE_CO", "CO_NE_W", "CO_NE_KS", "CO_KS_OK", "CO_OK_NM", "FC",
    )
    states["NM"] = p(
        "FC", "CO_OK_NM", "NM_OK_TX", "NM_TX_E", "NM_TX_SW", "NM_TX_MX", "AZ_NM_MX",
    )
    states["ND"] = p(
        "MT_ND_N", "ND_MN_N", "ND_MN_1", "ND_MN_2", "ND_SD_MN", "MT_SD_ND",
    )
    states["SD"] = p(
        "MT_SD_ND", "ND_SD_MN", "SD_MN_IA", "SD_IA_NE", "SD_NE_1", "SD_NE_2",
        "WY_NE_SD", "MT_WY_E",
    )
    states["NE"] = p(
        "WY_NE_SD", "SD_NE_2", "SD_NE_1", "SD_IA_NE", "NE_IA_1", "NE_IA_2",
        "NE_IA_MO", "NE_KS_MO", "CO_NE_KS", "CO_NE_W", "WY_NE_CO",
    )
    states["KS"] = p(
        "CO_NE_KS", "NE_KS_MO", "KS_MO_1", "KS_MO_2", "KS_OK_MO", "CO_KS_OK",
    )
    states["OK"] = p(
        "CO_KS_OK", "KS_OK_MO", "OK_MO_AR", "OK_AR_TX", "OK_TX_7", "OK_TX_6",
        "OK_TX_5", "OK_TX_4", "OK_TX_3", "OK_TX_2", "OK_TX_1", "NM_OK_TX", "CO_OK_NM",
    )
    states["TX"] = p(
        "NM_OK_TX", "OK_TX_1", "OK_TX_2", "OK_TX_3", "OK_TX_4", "OK_TX_5",
        "OK_TX_6", "OK_TX_7", "OK_AR_TX", "TX_AR_LA", "TX_LA_1", "TX_LA_2",
        "TX_LA_3", "TX_LA_G", (-94.75, 29.32), (-95.40, 28.92), (-96.45, 28.48),
        (-97.10, 27.95), (-97.25, 26.85), (-97.15, 25.96), (-98.35, 26.25),
        (-99.50, 27.52), (-100.40, 28.70), (-101.40, 29.75), (-102.40, 29.76),
        (-103.30, 29.00), (-104.70, 29.95), (-105.60, 31.10), "NM_TX_MX",
        "NM_TX_SW", "NM_TX_E",
    )
    states["MN"] = p(
        "ND_MN_N", "MN_CA_1", "MN_CA_2", "MN_CA_3", "MN_CA_4", "MN_CA_5", "MN_CA_6",
        (-90.45, 47.42), (-91.45, 47.00), "MN_WI_LS", "MN_WI_1", "MN_WI_2",
        "MN_WI_3", "MN_WI_4", "MN_WI_IA", "SD_MN_IA", "ND_SD_MN", "ND_MN_2", "ND_MN_1",
    )
    states["IA"] = p(
        "SD_MN_IA", "MN_WI_IA", "IA_WI_IL", "IA_IL_1", "IA_IL_2", "IA_IL_3",
        "IA_IL_MO", "NE_IA_MO", "NE_IA_2", "NE_IA_1", "SD_IA_NE",
    )
    states["MO"] = p(
        "NE_IA_MO", "IA_IL_MO", "MO_IL_1", "MO_IL_2", "MO_IL_3", "MO_IL_4",
        "MO_IL_5", "MO_IL_KY", "MO_KY_TN", "MO_AR_TN", "MO_AR_2", "MO_AR_1",
        "OK_MO_AR", "KS_OK_MO", "KS_MO_2", "KS_MO_1", "NE_KS_MO",
    )
    states["AR"] = p(
        "OK_MO_AR", "MO_AR_1", "MO_AR_2", "MO_AR_TN", "AR_TN_1", "AR_TN_MS",
        "AR_MS_1", "AR_MS_2", "AR_MS_LA", "TX_AR_LA", "OK_AR_TX",
    )
    states["LA"] = p(
        "TX_AR_LA", "AR_MS_LA", "LA_MS_1", "LA_MS_2", "LA_MS_3", "LA_MS_4",
        "LA_MS_5", "LA_MS_G", (-89.18, 29.88), (-89.38, 29.22), (-89.85, 29.28),
        (-90.45, 29.15), (-91.32, 29.38), (-92.20, 29.55), (-93.15, 29.74),
        "TX_LA_G", "TX_LA_3", "TX_LA_2", "TX_LA_1",
    )
    states["WI"] = p(
        "MN_WI_LS", "WI_MI_LS", "WI_MI_1", "WI_MI_2", "WI_MI_3", "WI_MI_4",
        (-87.75, 44.50), (-87.12, 45.28), (-87.50, 44.20), (-87.72, 43.35),
        "WI_IL_LM", "IA_WI_IL", "MN_WI_IA", "MN_WI_4", "MN_WI_3", "MN_WI_2", "MN_WI_1",
    )
    states["IL"] = p(
        "IA_WI_IL", "WI_IL_LM", "IL_IN_LM", "IL_IN_1", "IL_IN_2", "IL_IN_KY",
        "IL_KY_1", "MO_IL_KY", "MO_IL_5", "MO_IL_4", "MO_IL_3", "MO_IL_2",
        "MO_IL_1", "IA_IL_MO", "IA_IL_3", "IA_IL_2", "IA_IL_1",
    )
    states["MI"] = p(
        # Lower Peninsula (mainland)
        "IN_MI_LM", "IN_MI_OH", "MI_OH_LE", (-83.10, 42.32), (-82.42, 42.98),
        (-82.65, 43.62), (-82.95, 44.05), (-83.85, 43.65), (-83.48, 44.45),
        (-83.42, 45.05), (-84.08, 45.55), (-84.72, 45.80), (-85.30, 45.32),
        (-85.95, 44.92), (-86.42, 44.05), (-86.48, 43.10), (-86.25, 42.35),
    )
    states["MI_UP"] = p(
        "WI_MI_LS", (-89.20, 46.85), (-88.10, 47.42), (-88.40, 46.92),
        (-87.40, 46.55), (-85.95, 46.72), (-84.70, 46.48), (-84.18, 46.12),
        (-85.15, 46.02), (-86.20, 45.95), (-87.05, 45.58), "WI_MI_4",
        "WI_MI_3", "WI_MI_2", "WI_MI_1",
    )
    states["IN"] = p(
        "IL_IN_LM", "IN_MI_LM", "IN_MI_OH", "IN_OH_KY", "IN_KY_1", "IN_KY_2",
        "IN_KY_3", "IN_KY_4", "IL_IN_KY", "IL_IN_2", "IL_IN_1",
    )
    states["OH"] = p(
        "IN_MI_OH", "MI_OH_LE", (-82.60, 41.48), (-81.68, 41.52), "OH_PA_LE",
        "OH_PA_WV", "OH_WV_1", "OH_WV_2", "OH_WV_3", "OH_WV_KY", "OH_KY_1",
        "OH_KY_2", "OH_KY_3", "IN_OH_KY",
    )
    states["KY"] = p(
        "MO_IL_KY", "IL_KY_1", "IL_IN_KY", "IN_KY_4", "IN_KY_3", "IN_KY_2",
        "IN_KY_1", "IN_OH_KY", "OH_KY_3", "OH_KY_2", "OH_KY_1", "OH_WV_KY",
        "KY_VA_WV", "KY_VA_1", "KY_TN_VA", "KY_TN_3", "KY_TN_2", "KY_TN_1",
        "KY_TN_W",
    )
    states["TN"] = p(
        "MO_KY_TN", "KY_TN_W", "KY_TN_1", "KY_TN_2", "KY_TN_3", "KY_TN_VA",
        "TN_VA_NC", "TN_NC_1", "TN_NC_2", "TN_NC_3", "TN_NC_GA", "AL_TN_GA",
        "MS_AL_TN", "AR_TN_MS", "AR_TN_1", "MO_AR_TN",
    )
    states["MS"] = p(
        "AR_TN_MS", "MS_AL_TN", "MS_AL_1", "MS_AL_2", "MS_AL_G", (-89.05, 30.32),
        "LA_MS_G", "LA_MS_5", "LA_MS_4", "LA_MS_3", "LA_MS_2", "LA_MS_1",
        "AR_MS_LA", "AR_MS_2", "AR_MS_1",
    )
    states["AL"] = p(
        "MS_AL_TN", "AL_TN_GA", "AL_GA_1", "AL_GA_2", "AL_GA_FL", "AL_FL_1",
        "AL_FL_G", (-87.95, 30.32), "MS_AL_G", "MS_AL_2", "MS_AL_1",
    )
    states["GA"] = p(
        "AL_TN_GA", "TN_NC_GA", "GA_SC_NC", "GA_SC_1", "GA_SC_2", "GA_SC_3",
        "GA_SC_A", (-81.20, 31.35), "GA_FL_A", "GA_FL_2", "GA_FL_1", "AL_GA_FL",
        "AL_GA_2", "AL_GA_1",
    )
    states["FL"] = p(
        "AL_FL_1", "AL_GA_FL", "GA_FL_1", "GA_FL_2", "GA_FL_A", (-81.28, 29.70),
        (-80.52, 28.45), (-80.05, 26.85), (-80.18, 25.75), (-80.42, 25.18),
        (-81.12, 25.18), (-81.78, 25.95), (-82.22, 26.75), (-82.68, 27.65),
        (-82.78, 28.45), (-83.22, 29.35), (-84.02, 30.08), (-84.88, 29.68),
        (-85.68, 30.15), (-86.65, 30.38), "AL_FL_G",
    )
    states["SC"] = p(
        "GA_SC_NC", "SC_NC_1", "SC_NC_2", "SC_NC_A", (-79.22, 33.25),
        (-79.92, 32.78), "GA_SC_A", "GA_SC_3", "GA_SC_2", "GA_SC_1",
    )
    states["NC"] = p(
        "TN_VA_NC", "NC_VA_A", (-75.60, 35.65), (-76.10, 35.20), (-77.20, 34.62),
        (-77.95, 33.90), "SC_NC_A", "SC_NC_2", "SC_NC_1", "GA_SC_NC",
        "TN_NC_GA", "TN_NC_3", "TN_NC_2", "TN_NC_1",
    )
    states["VA"] = p(
        "KY_VA_1", "KY_VA_WV", "VA_WV_1", "VA_WV_2", "VA_WV_3", "VA_WV_4",
        "VA_WV_MD", "VA_MD_1", "VA_MD_2", "VA_MD_3", (-76.25, 37.30),
        (-75.98, 36.92), "NC_VA_A", "NC_VA_1", "TN_VA_NC", "KY_TN_VA",
    )
    states["WV"] = p(
        "OH_WV_KY", "OH_WV_3", "OH_WV_2", "OH_WV_1", "OH_PA_WV", "WV_PA_1",
        "WV_MD_PA", (-78.90, 39.55), "VA_WV_MD", "VA_WV_4", "VA_WV_3",
        "VA_WV_2", "VA_WV_1", "KY_VA_WV",
    )
    states["MD"] = p(
        "WV_MD_PA", "MD_PA_DE", "MD_DE_1", "MD_DE_A", "VA_MD_A", (-76.15, 38.25),
        "VA_MD_3", "VA_MD_2", "VA_MD_1", "VA_WV_MD", (-78.90, 39.55),
    )
    states["DE"] = p(
        "MD_PA_DE", "DE_PA_NJ", "DE_NJ_1", (-75.20, 38.92), "MD_DE_A", "MD_DE_1",
    )
    states["PA"] = p(
        "PA_NY_LE", "PA_NY_1", "PA_NY_2", "PA_NJ_NY", "PA_NJ_1", "PA_NJ_2",
        "PA_NJ_3", "DE_PA_NJ", "MD_PA_DE", "WV_MD_PA", "WV_PA_1", "OH_PA_WV",
        "OH_PA_LE",
    )
    states["NJ"] = p(
        "PA_NJ_NY", "NY_NJ_A", (-74.00, 40.20), (-74.38, 39.42), (-74.92, 38.94),
        "DE_NJ_1", "DE_PA_NJ", "PA_NJ_3", "PA_NJ_2", "PA_NJ_1",
    )
    states["NY"] = p(
        "PA_NY_LE", (-78.92, 42.90), (-78.00, 43.35), (-76.48, 43.48),
        (-76.22, 44.12), (-74.85, 44.98), "NY_VT_CA", "NY_MA_VT", "NY_CT_MA",
        "NY_CT_1", (-72.10, 41.00), (-73.30, 40.68), "NY_NJ_A", "PA_NJ_NY",
        "PA_NY_2", "PA_NY_1",
    )
    states["VT"] = p(
        "NY_VT_CA", "VT_NH_CA", "VT_NH_1", "VT_NH_2", "VT_NH_MA", "NY_MA_VT",
    )
    states["NH"] = p(
        "VT_NH_CA", "NH_ME_CA", "NH_ME_1", "NH_ME_A", "MA_NH_A", "VT_NH_MA",
        "VT_NH_2", "VT_NH_1",
    )
    states["ME"] = p(
        "NH_ME_CA", (-70.20, 46.20), (-69.25, 47.42), (-67.92, 47.18),
        (-67.78, 45.75), (-66.96, 44.82), (-67.95, 44.38), (-69.05, 43.92),
        (-70.18, 43.55), "NH_ME_A", "NH_ME_1",
    )
    states["MA"] = p(
        "NY_MA_VT", "VT_NH_MA", "MA_NH_A", (-70.58, 42.62), (-70.95, 42.32),
        (-70.48, 41.98), (-69.96, 41.72), (-70.65, 41.55), "MA_RI_A",
        "MA_CT_RI", "NY_CT_MA",
    )
    states["RI"] = p(
        "MA_CT_RI", "MA_RI_A", "CT_RI_A",
    )
    states["CT"] = p(
        "NY_CT_MA", "MA_CT_RI", "CT_RI_A", "NY_CT_1",
    )

    return states


def _sample_buyout_points():
    """Return realistic buyout cluster (lon, lat, count) matching Panel A."""
    rng = np.random.default_rng(42)

    # Major real-world flood buyout hubs seen in the reference
    hubs = [
        # Giant NY/NJ hub
        (-74.16, 40.57, 1650), (-74.26, 40.46, 980), (-73.92, 40.66, 520),
        (-73.55, 40.66, 360), (-74.55, 40.52, 280), (-74.40, 40.92, 220),
        # Giant Houston/Galveston TX hub
        (-95.36, 29.76, 1050), (-95.08, 29.60, 420), (-95.62, 29.88, 300),
        (-94.92, 29.30, 210), (-94.15, 30.08, 190),
        # Giant New Orleans / Gulf Coast LA-MS hub
        (-90.07, 29.95, 1180), (-89.70, 30.15, 340), (-90.42, 30.02, 280),
        (-91.15, 30.45, 220), (-89.10, 30.38, 180), (-92.02, 30.22, 160),
        (-90.75, 29.62, 170),
        # Upper Plains / Grand Forks
        (-97.03, 47.92, 440), (-96.79, 46.88, 160), (-97.45, 48.05, 120),
        # Midwest major hubs
        (-90.20, 38.63, 290), (-90.52, 38.80, 170), (-89.59, 40.69, 220),
        (-87.65, 41.88, 240), (-87.92, 43.04, 260), (-88.40, 43.78, 150),
        (-93.62, 41.59, 260), (-91.66, 41.98, 230), (-90.58, 41.52, 170),
        (-95.94, 41.26, 160), (-94.60, 39.10, 180), (-93.30, 37.21, 140),
        # Ohio / KY / TN / IN / MI
        (-85.76, 38.25, 290), (-84.51, 39.10, 220), (-83.00, 39.96, 170),
        (-86.16, 39.77, 190), (-85.67, 42.96, 250), (-83.05, 42.33, 180),
        (-83.42, 37.38, 240), (-82.65, 37.55, 170), (-81.63, 38.35, 180),
        (-86.78, 36.16, 280), (-88.81, 35.61, 140), (-83.92, 35.96, 170),
        (-87.55, 33.21, 340), (-86.80, 33.52, 210), (-86.30, 32.37, 190),
        # Southeast / NC / GA / FL
        (-77.40, 35.61, 290), (-78.00, 35.38, 210), (-78.64, 35.78, 180),
        (-80.84, 35.23, 170), (-84.15, 31.58, 260), (-84.39, 33.75, 190),
        (-81.66, 30.33, 170), (-80.19, 26.12, 260), (-80.42, 27.62, 180),
        (-82.46, 27.95, 160), (-87.22, 30.42, 150),
        # Texas interior
        (-96.80, 32.78, 290), (-97.33, 32.75, 220), (-97.74, 30.27, 250),
        (-98.49, 29.42, 210), (-97.10, 31.55, 160), (-99.10, 29.75, 140),
        # Mid-Atlantic & Northeast
        (-75.91, 42.10, 240), (-75.88, 41.25, 220), (-76.88, 40.27, 210),
        (-79.99, 40.44, 190), (-72.58, 44.26, 150), (-71.06, 42.36, 160),
        (-70.25, 43.66, 120), (-77.43, 37.54, 140), (-76.29, 36.85, 160),
        # West
        (-122.33, 47.61, 210), (-122.44, 47.25, 170), (-122.68, 45.52, 150),
        (-121.49, 38.58, 130), (-120.42, 37.30, 120), (-118.24, 34.05, 140),
        (-112.07, 33.45, 130), (-105.00, 39.74, 190), (-105.27, 40.02, 160),
        (-104.61, 38.25, 140), (-108.55, 39.06, 130), (-106.65, 35.08, 110),
        (-116.20, 43.62, 120), (-114.00, 46.87, 100), (-110.50, 46.00, 90),
    ]

    # Regional scatter clouds (lon_mean, lat_mean, lon_std, lat_std, n, count_range)
    clouds = [
        (-89.0, 40.0, 3.6, 2.2, 46, (8, 80)),      # IL/IN/OH/IA/MO
        (-84.5, 37.8, 2.7, 1.6, 30, (8, 70)),      # KY/WV/OH/TN
        (-87.0, 33.2, 2.2, 1.5, 22, (8, 65)),      # AL/MS/GA/TN
        (-91.5, 30.8, 2.5, 1.1, 26, (8, 70)),      # LA/MS/AR
        (-96.2, 31.2, 2.2, 1.6, 20, (8, 60)),      # E TX
        (-76.8, 40.8, 2.0, 1.5, 26, (8, 75)),      # PA/NY/NJ/MD
        (-79.2, 35.4, 1.8, 1.0, 16, (8, 60)),      # NC/SC/VA
        (-94.2, 42.5, 2.3, 1.5, 18, (8, 55)),      # IA/MN/WI
        (-82.5, 28.5, 1.2, 1.4, 10, (8, 55)),      # FL
        (-72.0, 43.0, 1.4, 1.3, 12, (6, 45)),      # New England
        (-98.0, 45.8, 2.0, 1.6, 12, (6, 50)),      # ND/SD/MN
        (-95.8, 36.8, 2.0, 1.4, 12, (6, 45)),      # OK/KS/MO
        (-105.5, 39.2, 2.0, 1.4, 8, (6, 45)),      # CO
        (-122.4, 46.8, 0.9, 1.4, 8, (6, 45)),      # WA/OR
        (-120.5, 37.5, 1.5, 2.2, 8, (6, 40)),      # CA
    ]

    pts = list(hubs)
    for lm, am, ls, as_, n, (cmin, cmax) in clouds:
        lons = rng.normal(lm, ls, n)
        lats = rng.normal(am, as_, n)
        # Keep strictly inside rough CONUS envelope
        lons = np.clip(lons, -124.0, -68.0)
        lats = np.clip(lats, 25.5, 48.8)
        cnts = rng.exponential((cmax - cmin) * 0.35, n) + cmin
        cnts = np.clip(cnts, cmin, cmax)
        for lo, la, ct in zip(lons, lats, cnts):
            pts.append((float(lo), float(la), float(ct)))
    return pts


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Theme / recolor hook support
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    use_recolor = bool(env_pal or env_custom)
    pal = get_palette("auto") if use_recolor else []

    if env_cmap:
        map_cmap = plt.get_cmap(env_cmap)
    elif use_recolor and len(pal) >= 3:
        map_cmap = mcolors.LinearSegmentedColormap.from_list("recolor_map", [pal[2], pal[1], pal[0]])
    else:
        # Reference exact Match rate colormap: 0.25 cream-yellow -> 0.50 pale lime-green -> 0.75 sage -> 1.00 deep sage-teal
        map_cmap = mcolors.LinearSegmentedColormap.from_list(
            "match_rate_sage",
            [
                (0.00, "#FAFBE0"),
                (0.30, "#D9EBC5"),
                (0.65, "#9BC4A8"),
                (1.00, "#6BA58B"),
            ],
        )

    def _pick(idx, default):
        if use_recolor and pal:
            return pal[idx % len(pal)]
        return default

    # Colors matched to original Science Advances Fig 1
    col_b_light = _pick(0, "#E0DCC4")     # Initially approved -> closed
    col_b_dark = _pick(1, "#AC9C68")      # Disaster -> closed
    col_c_hist = _pick(2, "#7C7CFC")      # Distance histogram
    col_c_line = _pick(3, "#00B6E4")      # Median / Mean vertical lines
    col_d_pre = _pick(4, "#E0CCCC")       # Flood zone prebuyout
    col_d_post = _pick(5, "#AC646C")      # Flood zone postbuyout
    col_e_non = _pick(6, "#BCE0EC")       # Credit balance non-movers
    col_e_mov = _pick(7, "#00ACE0")       # Credit balance movers
    col_f_non = _pick(8, "#A8A4D8")       # VantageScore non-movers
    col_f_mov = _pick(9, "#6850A0")       # VantageScore movers

    # Exact reference aspect ratio: 1600 / 1457 = 1.098
    fig = plt.figure(figsize=(13.2, 12.02), facecolor="#FFFFFF")

    # =========================================================================
    # PANEL A: Contiguous US State Choropleth + Buyout Bubbles
    # =========================================================================
    ax_a = fig.add_axes([0.008, 0.562, 0.680, 0.422])
    ax_a.set_facecolor("#FFFFFF")

    match_rates = {
        "WA": 0.62, "OR": 0.72, "CA": 0.69, "ID": 0.84, "NV": 0.60,
        "MT": 0.64, "WY": 0.62, "UT": 0.27, "AZ": 0.54, "CO": 0.73, "NM": 0.78,
        "ND": 0.48, "SD": 0.34, "NE": 0.40, "KS": 0.38, "OK": 0.58, "TX": 0.61,
        "MN": 0.28, "IA": 0.41, "MO": 0.48, "AR": 0.69, "LA": 0.55,
        "WI": 0.39, "IL": 0.45, "MI": 0.59, "MI_UP": 0.59, "IN": 0.49, "OH": 0.41,
        "KY": 0.61, "TN": 0.52, "MS": 0.53, "AL": 0.50, "GA": 0.56, "FL": 0.70,
        "SC": 0.55, "NC": 0.51, "VA": 0.47, "WV": 0.58,
        "MD": 0.53, "DE": 0.55, "PA": 0.44, "NJ": 0.61, "NY": 0.33,
        "VT": 0.48, "NH": 0.56, "ME": 0.52, "MA": 0.38, "RI": 0.44, "CT": 0.47,
    }

    states = _build_conus_states()
    norm = mcolors.Normalize(vmin=0.25, vmax=1.00)
    patches = []
    face_colors = []
    all_x, all_y = [], []
    for st, lonlat in states.items():
        lons = [p[0] for p in lonlat]
        lats = [p[1] for p in lonlat]
        xs, ys = _albers_conus(lons, lats)
        all_x.extend(xs)
        all_y.extend(ys)
        patches.append(Polygon(np.column_stack([xs, ys]), closed=True))
        val = match_rates.get(st, 0.5)
        face_colors.append(map_cmap(norm(val)))

    pc = PatchCollection(
        patches,
        facecolors=face_colors,
        edgecolors="#263029",
        linewidths=0.65,
        zorder=2,
    )
    ax_a.add_collection(pc)

    # Buyout proportional circles clipped strictly inside US state polygons
    from matplotlib.path import Path as MplPath
    state_paths = [MplPath(p.get_xy()) for p in patches]
    pts = _sample_buyout_points()
    kept = []
    for lo, la, ct in pts:
        px, py = _albers_conus(lo, la)
        if any(sp.contains_point((px, py)) for sp in state_paths):
            kept.append((float(px), float(py), float(ct)))
    bx = np.array([p[0] for p in kept])
    by = np.array([p[1] for p in kept])
    b_cnt = np.array([p[2] for p in kept])
    # Sort descending so small dark dots sit cleanly on top of large semi-transparent circles
    order = np.argsort(-b_cnt)
    bubble_scale = 0.42  # area pt^2 per buyout
    ax_a.scatter(
        bx[order],
        by[order],
        s=b_cnt[order] * bubble_scale,
        color="#1A201D" if not use_recolor else "#1D1D1D",
        alpha=0.58,
        edgecolors="#0B0E0C",
        linewidths=0.32,
        zorder=4,
    )

    pad_x = (max(all_x) - min(all_x)) * 0.015
    pad_y = (max(all_y) - min(all_y)) * 0.025
    ax_a.set_xlim(min(all_x) - pad_x, max(all_x) + pad_x)
    ax_a.set_ylim(min(all_y) - pad_y, max(all_y) + pad_y)
    ax_a.set_aspect("equal")
    ax_a.axis("off")

    # Bubble size legend below map (left-center)
    ax_leg_a = fig.add_axes([0.115, 0.506, 0.240, 0.072])
    ax_leg_a.set_facecolor("#FFFFFF")
    ax_leg_a.set_xlim(0, 1)
    ax_leg_a.set_ylim(0, 1)
    ax_leg_a.axis("off")
    ax_leg_a.text(0.46, 0.80, "收购项目数量", ha="center", va="center", fontsize=11.0, color="#1A1A1A")
    leg_specs = [(0.08, 500, "500"), (0.37, 1000, "1000"), (0.71, 1500, "1500")]
    for lx, val, txt in leg_specs:
        ax_leg_a.scatter([lx], [0.34], s=val * bubble_scale * 0.65, color="#555A57", alpha=0.88, edgecolors="none")
        ax_leg_a.text(lx + 0.075 + (val / 1500) * 0.045, 0.34, txt, ha="left", va="center", fontsize=10.5, color="#1A1A1A")

    # Colorbar below map (right-center) - reversed: 1.00 on left, 0.25 on right
    ax_cb = fig.add_axes([0.425, 0.528, 0.145, 0.024])
    grad = np.linspace(1.0, 0.0, 256).reshape(1, -1)
    ax_cb.imshow(grad, aspect="auto", cmap=map_cmap, extent=[0, 1, 0, 1])
    ax_cb.set_yticks([])
    ax_cb.set_xticks([0.0, 1 / 3, 2 / 3, 1.0])
    ax_cb.set_xticklabels(["1.00", "0.75", "0.50", "0.25"], fontsize=10.2, color="#1A1A1A")
    ax_cb.tick_params(axis="x", length=0, pad=5)
    for sp in ax_cb.spines.values():
        sp.set_visible(False)
    ax_cb.set_title("匹配率", fontsize=11.0, pad=7, color="#1A1A1A")

    # =========================================================================
    # PANEL B: Overlapping Histograms of Buyout Duration (Years)
    # =========================================================================
    ax_b = fig.add_axes([0.718, 0.588, 0.268, 0.388])
    edges_b = np.arange(-4, 17, 1)  # 20 bins
    centers_b = edges_b[:-1]
    frac_approved = np.array([
        0.000, 0.001, 0.001, 0.003,
        0.030, 0.015, 0.075, 0.145,
        0.186, 0.125, 0.115, 0.080,
        0.048, 0.035, 0.032, 0.025,
        0.022, 0.076, 0.048, 0.002,
    ])
    frac_disaster = np.array([
        0.000, 0.000, 0.000, 0.000,
        0.002, 0.002, 0.013, 0.045,
        0.126, 0.205, 0.125, 0.118,
        0.105, 0.050, 0.026, 0.028,
        0.016, 0.048, 0.054, 0.002,
    ])

    ax_b.bar(centers_b, frac_approved, width=1.0, align="edge", color=col_b_light, alpha=0.82, edgecolor="none", label="初审通过至结案年数")
    ax_b.bar(centers_b, frac_disaster, width=1.0, align="edge", color=col_b_dark, alpha=0.88, edgecolor="none", label="灾害发生至结案年数")

    ax_b.set_xlim(-5.2, 16.5)
    ax_b.set_ylim(0, 0.232)
    ax_b.set_xticks([-5, 0, 5, 10, 15])
    ax_b.set_yticks([0, 0.05, 0.1, 0.15, 0.2])
    ax_b.set_yticklabels(["0", "0.05", "0.1", "0.15", "0.2"], rotation=90, va="center", fontsize=10.5)
    ax_b.set_xlabel("年数", fontsize=11.5, labelpad=6)
    ax_b.set_ylabel("收购项目占比", fontsize=11.5, labelpad=6)
    ax_b.tick_params(axis="x", labelsize=10.5, length=4)
    ax_b.tick_params(axis="y", length=4, pad=4)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(1.0)
    ax_b.spines["bottom"].set_linewidth(1.0)

    leg_b = ax_b.legend(
        loc="upper center",
        bbox_to_anchor=(0.45, -0.155),
        ncol=2,
        frameon=False,
        fontsize=10.2,
        handlelength=1.8,
        handleheight=0.9,
        columnspacing=1.2,
    )
    for t in leg_b.get_texts():
        t.set_linespacing(1.2)

    # =========================================================================
    # PANEL C: Mover Distance Histogram (0 - 1000 km)
    # =========================================================================
    ax_c = fig.add_axes([0.055, 0.095, 0.215, 0.355])
    edges_c = np.arange(0, 1025, 25)
    n_c = len(edges_c) - 1
    vals_c = np.zeros(n_c)
    vals_c[0] = 0.0282
    vals_c[1] = 0.0038
    vals_c[2] = 0.00105
    vals_c[3] = 0.00052
    vals_c[4] = 0.00036
    vals_c[5] = 0.00028
    for i in range(6, n_c - 1):
        vals_c[i] = max(0.00004, 0.00026 * np.exp(-0.08 * (i - 5)))
    vals_c[-1] = 0.0029

    ax_c.bar(edges_c[:-1], vals_c, width=25.0, align="edge", color=col_c_hist, edgecolor="none", alpha=0.95)
    ax_c.plot([10, 10], [0, 0.0312], color=col_c_line, linewidth=2.0, zorder=5)
    ax_c.plot([234, 234], [0, 0.0252], color=col_c_line, linewidth=2.0, zorder=5)
    ax_c.text(28, 0.0315, "中位数 = 10", color=col_c_line, fontsize=11.5, fontweight="medium", va="bottom", ha="left")
    ax_c.text(234, 0.0260, "均值 = 234", color=col_c_line, fontsize=11.5, fontweight="medium", va="bottom", ha="center")

    ax_c.set_xlim(-25, 1025)
    ax_c.set_ylim(0, 0.0325)
    ax_c.set_xticks([0, 200, 400, 600, 800, 1000])
    ax_c.set_yticks([0, 0.01, 0.02, 0.03])
    ax_c.set_yticklabels(["0", "0.01", "0.02", "0.03"], rotation=90, va="center", fontsize=10.2)
    ax_c.set_xlabel("迁移者原址至目的地\n距离 (km)", fontsize=11.2, labelpad=6)
    ax_c.set_ylabel("迁移受助者占比", fontsize=11.2, labelpad=6)
    ax_c.tick_params(axis="x", labelsize=9.8, length=4)
    ax_c.tick_params(axis="y", length=4, pad=4)
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(1.0)
    ax_c.spines["bottom"].set_linewidth(1.0)

    # =========================================================================
    # PANEL D: Flood Area Transition (Grouped Bar)
    # =========================================================================
    ax_d = fig.add_axes([0.328, 0.095, 0.242, 0.355])
    cats_d = ["洪泛区\n外", "极低概率\n洪泛区", "0.2%年概率\n洪泛区", "1%年概率\n洪泛区"]
    pre_d = np.array([0.048, 0.145, 0.072, 0.718])
    post_d = np.array([0.062, 0.706, 0.056, 0.158])

    xd = np.arange(len(cats_d))
    wd = 0.35
    ax_d.bar(xd - wd / 2, pre_d, width=wd, color=col_d_pre, edgecolor="none", label="收购前")
    ax_d.bar(xd + wd / 2, post_d, width=wd, color=col_d_post, edgecolor="none", label="收购后\n(已迁移)")

    ax_d.set_xlim(-0.58, 3.58)
    ax_d.set_ylim(0, 0.785)
    ax_d.set_xticks(xd)
    ax_d.set_xticklabels(cats_d, fontsize=9.8)
    ax_d.set_yticks([0, 0.2, 0.4, 0.6])
    ax_d.set_yticklabels(["0", "0.2", "0.4", "0.6"], rotation=90, va="center", fontsize=10.2)
    ax_d.set_ylabel("迁移受助者占比", fontsize=11.2, labelpad=6)
    ax_d.tick_params(axis="x", length=0, pad=7)
    ax_d.tick_params(axis="y", length=4, pad=4)
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_linewidth(1.0)
    ax_d.spines["bottom"].set_linewidth(1.0)
    ax_d.legend(
        loc="upper left",
        frameon=False,
        fontsize=10.2,
        handlelength=1.4,
        handletextpad=0.6,
        borderaxespad=0.35,
    )

    # =========================================================================
    # PANEL E: Credit Card Balance (Grouped Bar)
    # =========================================================================
    ax_e = fig.add_axes([0.625, 0.095, 0.165, 0.355])
    # Two groups: Prebuyout, Postbuyout; each with Non-movers & Movers
    xe = np.array([0.0, 0.94, 2.28, 3.22])
    we = 0.76
    vals_e = [10080, 12780, 10080, 11650]
    colors_e = [col_e_non, col_e_mov, col_e_non, col_e_mov]

    ax_e.bar(xe, vals_e, width=we, color=colors_e, edgecolor="none")
    ax_e.set_xlim(-0.56, 3.78)
    ax_e.set_ylim(0, 15600)
    ax_e.set_xticks(xe)
    ax_e.set_xticklabels(["未迁移者", "迁移者", "未迁移者", "迁移者"], fontsize=8.0)
    ax_e.set_yticks([0, 5000, 10000, 15000])
    ax_e.set_yticklabels(["0", "5000", "10000", "15000"], rotation=90, va="center", fontsize=10.0)
    ax_e.set_ylabel("信用卡余额 (美元)", fontsize=11.2, labelpad=6)
    ax_e.tick_params(axis="x", length=0, pad=7)
    ax_e.tick_params(axis="y", length=4, pad=4)
    ax_e.spines["top"].set_visible(False)
    ax_e.spines["right"].set_visible(False)
    ax_e.spines["left"].set_linewidth(1.0)
    ax_e.spines["bottom"].set_linewidth(1.0)
    ax_e.text(0.47, -0.105, "收购前", transform=ax_e.get_xaxis_transform(), ha="center", va="top", fontsize=10.2)
    ax_e.text(2.75, -0.105, "收购后", transform=ax_e.get_xaxis_transform(), ha="center", va="top", fontsize=10.2)

    # =========================================================================
    # PANEL F: Credit Score (VantageScore 4.0) with Error Bars
    # =========================================================================
    ax_f = fig.add_axes([0.836, 0.095, 0.156, 0.355])
    xf = np.array([0.0, 0.94, 2.28, 3.22])
    wf = 0.76
    vals_f = np.array([673, 713, 681, 718], dtype=float)
    err_low = np.array([218, 208, 218, 188], dtype=float)
    err_high = np.array([212, 205, 214, 188], dtype=float)
    colors_f = [col_f_non, col_f_mov, col_f_non, col_f_mov]

    ax_f.bar(xf, vals_f, width=wf, color=colors_f, edgecolor="none", zorder=2)
    for xi, yi, lo, hi, ci in zip(xf, vals_f, err_low, err_high, colors_f):
        ax_f.errorbar(
            [xi], [yi], yerr=[[lo], [hi]],
            fmt="none", ecolor=ci, elinewidth=1.4, capsize=2.8, capthick=1.2, zorder=4,
        )
        ax_f.text(xi, 948, f"{int(yi)}", ha="center", va="bottom", fontsize=10.4, color="#1A1A1A")

    ax_f.set_xlim(-0.56, 3.78)
    ax_f.set_ylim(0, 1020)
    ax_f.set_xticks(xf)
    ax_f.set_xticklabels(["未迁移者", "迁移者", "未迁移者", "迁移者"], fontsize=8.0)
    ax_f.set_yticks([0, 200, 400, 600, 800, 1000])
    ax_f.set_yticklabels(["0", "200", "400", "600", "800", "1000"], rotation=90, va="center", fontsize=10.0)
    ax_f.set_ylabel("信用评分 (VantageScore 4.0)", fontsize=11.0, labelpad=6)
    ax_f.tick_params(axis="x", length=0, pad=7)
    ax_f.tick_params(axis="y", length=4, pad=4)
    ax_f.spines["top"].set_visible(False)
    ax_f.spines["right"].set_visible(False)
    ax_f.spines["left"].set_linewidth(1.0)
    ax_f.spines["bottom"].set_linewidth(1.0)
    ax_f.text(0.47, -0.105, "收购前", transform=ax_f.get_xaxis_transform(), ha="center", va="top", fontsize=10.2)
    ax_f.text(2.75, -0.105, "收购后", transform=ax_f.get_xaxis_transform(), ha="center", va="top", fontsize=10.2)

    # =========================================================================
    # Panel Labels (A - F)
    # =========================================================================
    panel_labels = [
        (0.008, 0.988, "A"),
        (0.684, 0.988, "B"),
        (0.008, 0.456, "C"),
        (0.282, 0.456, "D"),
        (0.584, 0.456, "E"),
        (0.798, 0.456, "F"),
    ]
    for lx, ly, txt in panel_labels:
        fig.text(lx, ly, txt, fontsize=15.0, fontweight="bold", ha="left", va="top", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
