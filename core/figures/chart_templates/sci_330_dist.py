import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["hatch.linewidth"] = 0.45

# ---------------------------------------------------------------------------
# Color palette & theme recolor hook
# ---------------------------------------------------------------------------
DEFAULT_COLORS = {
    "corundum": "#840D08",
    "hibonite": "#38CA08",
    "grossite": "#F8BAF9",
    "gehlenite": "#3D3A4F",
    "anorthite": "#0E127A",
    "melilite": "#75DCE8",
    "diopside": "#C43118",
    "wollastonite": "#75F2E8",
    "spinel": "#D8F9A6",
    "iron": "#A43EDB",
    "fayalite": "#B8B405",
    "magnetite": "#FA05F5",
    "greenalite": "#0AC82E",
    "wustite": "#B68AE8",
    "troilite": "#68C466",
    "forsterite": "#09661A",
    "lizardite": "#B8AE08",
    "quartz": "#F7E99E",
    "enstatite": "#5C9AFD",
    "water_ice": "#05EC8C",
    "top_rim": "#DC7A28",
    "minor_band": "#9C6E52",
    "minor_light": "#E8E2E6",
    "minor_green": "#39A630",
    "minor_gray": "#8F8A96",
    "minor_dkgreen": "#1F5D2B",
    "dust_line": "#E60808",
}

DEFAULT_HATCHES = {
    "corundum": ("", "#600906"),
    "hibonite": ("ooo", "#C8FFB8"),
    "grossite": ("xxx", "#6E5A70"),
    "gehlenite": ("ooo", "#D5D0DC"),
    "anorthite": ("---", "#CBD0FA"),
    "melilite": ("ooo", "#2A6B78"),
    "diopside": ("***", "#F7E3D8"),
    "wollastonite": ("xxx", "#2A7A76"),
    "spinel": ("ooo", "#5E7042"),
    "iron": ("", "#862AB8"),
    "fayalite": ("", "#8F8A04"),
    "magnetite": ("", "#C704C2"),
    "greenalite": ("", "#089E24"),
    "wustite": ("xxx", "#4B3A63"),
    "troilite": ("ooo", "#2E6A2C"),
    "forsterite": ("ooo", "#B8D9BC"),
    "lizardite": ("+++", "#6D6805"),
    "quartz": ("***", "#C84E2A"),
    "enstatite": ("ooo", "#2E589E"),
    "water_ice": ("///", "#D0FFF0"),
    "top_rim": ("", "#B85E18"),
    "minor_band": ("", "#704E3A"),
    "minor_light": ("---", "#8F8A96"),
    "minor_green": ("ooo", "#1C5C18"),
    "minor_gray": ("ooo", "#EFECEE"),
    "minor_dkgreen": ("ooo", "#A8C9AE"),
}


def _resolve_colors():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if not (env_pal or env_custom or env_cmap):
        return dict(DEFAULT_COLORS), dict(DEFAULT_HATCHES)

    keys = [k for k in DEFAULT_COLORS if k != "dust_line"]
    colors = {}
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        vals = np.linspace(0.06, 0.94, len(keys))
        for i, k in enumerate(keys):
            rgba = cmap(vals[i])
            colors[k] = matplotlib.colors.to_hex(rgba)
    else:
        pal = get_palette("auto")
        if not pal:
            pal = list(DEFAULT_COLORS.values())
        for i, k in enumerate(keys):
            colors[k] = pal[i % len(pal)]

    if env_pal or env_custom:
        pal = get_palette("auto")
        if pal:
            # Blend discrete highlights using palette colors for strong visual distinction
            override_keys = [
                "enstatite",
                "forsterite",
                "iron",
                "diopside",
                "fayalite",
                "grossite",
                "hibonite",
                "corundum",
                "troilite",
                "quartz",
                "lizardite",
                "greenalite",
                "magnetite",
                "wustite",
                "water_ice",
                "spinel",
            ]
            for i, k in enumerate(override_keys):
                if not env_cmap or i % 2 == 0:
                    colors[k] = pal[i % len(pal)]
            colors["dust_line"] = pal[0]
        else:
            colors["dust_line"] = "#1F77B4"
    else:
        colors["dust_line"] = "#FF6B00"

    hatches = {}
    for k, (h, _) in DEFAULT_HATCHES.items():
        hatches[k] = (h, "#222222" if h in ("ooo", "+++", "***", "xxx", "---") else "#EAEAEA")
    return colors, hatches


# ---------------------------------------------------------------------------
# Smooth curve helpers
# ---------------------------------------------------------------------------
def _sig(x, x0, w):
    z = np.clip((x - x0) / max(w, 1e-6), -40.0, 40.0)
    return 1.0 / (1.0 + np.exp(-z))


def _bump(x, x0, w_l, w_r):
    return _sig(x, x0, w_l) * (1.0 - _sig(x, x0 + w_r, w_l))


def _gauss(x, mu, sigma):
    return np.exp(-0.5 * ((x - mu) / max(sigma, 1e-6)) ** 2)


def _norm_layers(layers, x, total_mask):
    """Ensure layer stack stays clean, non-negative, and matches reference top (~0.985)."""
    arr = np.vstack([np.maximum(0.0, y) for _, y in layers])
    # Tiny deterministic micro-ripple matching equilibrium solver texture
    ripple = 0.003 * np.sin(0.045 * x) + 0.002 * np.cos(0.11 * x)
    target = np.clip(0.985 + ripple, 0.96, 0.996) * total_mask
    s = arr.sum(axis=0)
    valid = s > 1e-5
    arr[:, valid] = arr[:, valid] * (target[valid] / s[valid])
    arr[:, ~valid] = 0.0
    return [(layers[i][0], arr[i]) for i in range(len(layers))]


# ---------------------------------------------------------------------------
# Synthetic thermodynamic equilibrium phase profiles for all 6 panels
# ---------------------------------------------------------------------------
def _build_panel_data(panel_id):
    t = np.linspace(130.0, 2000.0, 560)

    if panel_id == "a":
        tmax = 1730.0
        alive = (t <= tmax).astype(float)
        # Transition around 1320 - 1730 K
        low_t = 1.0 - _sig(t, 1380.0, 26.0)
        mid_t = _sig(t, 1365.0, 22.0) * (1.0 - _sig(t, 1520.0, 20.0))
        hi_t = _sig(t, 1490.0, 22.0) * (1.0 - _sig(t, 1665.0, 14.0))
        cor = _sig(t, 1668.0, 8.0) * (t <= tmax)

        ice = 0.34 * (1.0 - _sig(t, 182.0, 8.0))
        diop = 0.068 * (1.0 - _sig(t, 1340.0, 20.0)) + 0.03 * _gauss(t, 1370.0, 28.0)
        spin = 0.036 * (1.0 - _sig(t, 1345.0, 22.0)) + 0.015 * _gauss(t, 1380.0, 35.0)
        iron = 0.315 * (1.0 - _sig(t, 1365.0, 24.0)) * (1.0 - 0.55 * (1.0 - _sig(t, 180.0, 8.0)))
        forst = 0.195 * (1.0 - _sig(t, 1385.0, 24.0)) * (1.0 - 0.30 * (1.0 - _sig(t, 182.0, 8.0)))
        enst = 0.345 * (1.0 - _sig(t, 1350.0, 24.0)) * (1.0 - 0.32 * (1.0 - _sig(t, 182.0, 8.0)))
        gehl = 0.62 * _gauss(t, 1425.0, 40.0) * _sig(t, 1355.0, 18.0) * (1.0 - _sig(t, 1525.0, 16.0))
        gross = (
            0.34 * _sig(t, 1390.0, 25.0) * (1.0 - _sig(t, 1625.0, 18.0))
            + 0.45 * _sig(t, 1530.0, 18.0) * (1.0 - _sig(t, 1658.0, 12.0))
        )
        hib = 0.85 * _sig(t, 1440.0, 18.0) * (1.0 - _sig(t, 1658.0, 12.0))
        m_gray = 0.012 * low_t
        m_green = 0.014 * low_t + 0.06 * _gauss(t, 1630.0, 24.0) * (1.0 - _sig(t, 1665.0, 10.0))
        rim = 0.005 * low_t + 0.005 * hi_t
        layers = [
            ("minor_light", m_gray),
            ("diopside", diop),
            ("spinel", spin),
            ("minor_green", m_green),
            ("water_ice", ice * 0.55),
            ("iron", iron),
            ("gehlenite", gehl),
            ("grossite", gross),
            ("forsterite", forst),
            ("enstatite", enst),
            ("water_ice", ice * 0.45),
            ("hibonite", hib),
            ("top_rim", rim),
            ("corundum", cor),
        ]
        # Dust:gas ratio curve
        log_d = (
            -2.10 * (1.0 - _sig(t, 185.0, 8.0))
            + (-2.42) * _sig(t, 185.0, 8.0)
            - 1.05 * _sig(t, 1385.0, 24.0)
            - 0.45 * _sig(t, 1540.0, 48.0)
            - 0.25 * _sig(t, 1680.0, 18.0)
            + 0.05 * np.sin(0.08 * t) * _sig(t, 1500.0, 30.0)
            - 2.6 * _sig(t, 1726.0, 4.0)
        )
        dust = np.where(t <= tmax + 10, 10.0**log_d, np.nan)
        labels = [
            ("顽火辉石", 720, 0.83, "white", "#1D3B6E", 0),
            ("镁橄榄石", 720, 0.56, "white", "#04330C", 0),
            ("单质铁", 720, 0.31, "white", "#4E176B", 0),
            ("尖晶石", 720, 0.122, "#1A1A1A", "white", 0),
            ("透辉石", 720, 0.052, "white", "#5A1208", 0),
            ("钙铝黄长石", 1425, 0.38, "white", "#1D1B28", 90),
            ("钙铝石", 1565, 0.70, "#111111", "white", 90),
        ]
        type_lbl = "A型"

    elif panel_id == "d":
        tmax = 1650.0
        alive = (t <= tmax).astype(float)
        low_t = 1.0 - _sig(t, 1310.0, 26.0)
        hi_t = _sig(t, 1380.0, 22.0) * (1.0 - _sig(t, 1605.0, 14.0))
        cor = _sig(t, 1608.0, 8.0) * (t <= tmax)

        ice = 0.58 * (1.0 - _sig(t, 178.0, 7.0))
        woll = 0.032 * (1.0 - _sig(t, 1380.0, 28.0)) + 0.05 * _gauss(t, 1420.0, 42.0)
        diop = 0.046 * (1.0 - _sig(t, 1335.0, 24.0))
        spin = 0.016 * (1.0 - _sig(t, 1345.0, 22.0))
        iron = 0.33 * (1.0 - _sig(t, 1340.0, 24.0)) * (1.0 - 0.65 * (1.0 - _sig(t, 176.0, 7.0)))
        forst = 0.32 * (1.0 - _sig(t, 1345.0, 22.0)) * (1.0 - 0.55 * (1.0 - _sig(t, 176.0, 7.0)))
        quartz = 0.118 * (1.0 - _sig(t, 1215.0, 26.0)) * _sig(t, 178.0, 7.0)
        enst = 0.068 * (1.0 - _sig(t, 1280.0, 22.0)) * (1.0 - 0.45 * (1.0 - _sig(t, 176.0, 7.0)))
        mel = 0.14 * _gauss(t, 1410.0, 32.0) * (1.0 - _sig(t, 1490.0, 18.0))
        gross = 0.25 * _sig(t, 1410.0, 24.0) * (1.0 - _sig(t, 1605.0, 14.0)) + 0.52 * _sig(t, 1525.0, 20.0) * (1.0 - _sig(t, 1605.0, 14.0))
        hib = 0.78 * _sig(t, 1415.0, 18.0) * (1.0 - _sig(t, 1602.0, 12.0))
        gehl = 0.12 * _gauss(t, 1480.0, 35.0) * (1.0 - _sig(t, 1565.0, 18.0))
        rim = 0.005 * low_t + 0.005 * hi_t
        layers = [
            ("wollastonite", woll),
            ("minor_green", 0.022 * low_t),
            ("water_ice", ice),
            ("iron", iron),
            ("melilite", mel),
            ("grossite", gross),
            ("gehlenite", gehl),
            ("forsterite", forst),
            ("quartz", quartz),
            ("enstatite", enst),
            ("diopside", diop * 0.45),
            ("spinel", spin),
            ("hibonite", hib),
            ("top_rim", rim),
            ("corundum", cor),
        ]
        log_d = (
            -2.12 * (1.0 - _sig(t, 180.0, 8.0))
            + (-2.44) * _sig(t, 180.0, 8.0)
            - 1.15 * _sig(t, 1380.0, 26.0)
            - 0.38 * _sig(t, 1515.0, 45.0)
            - 0.22 * _sig(t, 1610.0, 18.0)
            + 0.06 * np.sin(0.09 * t) * _sig(t, 1460.0, 28.0)
            - 2.7 * _sig(t, 1646.0, 4.0)
        )
        dust = np.where(t <= tmax + 10, 10.0**log_d, np.nan)
        labels = [
            ("石英", 600, 0.835, "#1A1A1A", "white", 0),
            ("水冰", 168, 0.50, "#111111", "#D8FFF0", 90),
            ("硅灰石", 570, 0.025, "#111111", "white", 0),
        ]
        type_lbl = "A型"

    elif panel_id == "b":
        tmax = 1590.0
        alive = (t <= tmax).astype(float)
        low_t = 1.0 - _sig(t, 1220.0, 42.0)
        cor = _sig(t, 1515.0, 12.0) * (t <= tmax)

        gross = 0.022 * low_t + 0.52 * _sig(t, 1265.0, 32.0) * (1.0 - _sig(t, 1510.0, 16.0))
        diop = 0.062 * (1.0 - _sig(t, 1295.0, 32.0))
        minor_dk = 0.026 * (1.0 - _sig(t, 1290.0, 30.0))
        iron = 0.165 * (1.0 - _sig(t, 1260.0, 30.0))
        fay = 0.155 * (1.0 - _sig(t, 1105.0, 28.0)) * _sig(t, 168.0, 9.0)
        troil = 0.068 * (1.0 - _sig(t, 1100.0, 26.0))
        forst = 0.29 * (1.0 - _sig(t, 1265.0, 26.0))
        enst = 0.24 * (1.0 - _sig(t, 1225.0, 26.0))
        gehl = 0.34 * _gauss(t, 1345.0, 40.0) * (1.0 - _sig(t, 1435.0, 18.0))
        mel = 0.12 * _gauss(t, 1300.0, 30.0) * (1.0 - _sig(t, 1385.0, 18.0))
        hib = 0.62 * _sig(t, 1315.0, 22.0) * (1.0 - _sig(t, 1510.0, 14.0))
        ice = 0.14 * (1.0 - _sig(t, 158.0, 7.0))
        spin = 0.022 * low_t
        rim = 0.004 * (1.0 - _sig(t, 1510.0, 14.0))
        layers = [
            ("minor_light", 0.018 * low_t),
            ("grossite", gross),
            ("diopside", diop),
            ("minor_dkgreen", minor_dk),
            ("iron", iron),
            ("fayalite", fay),
            ("troilite", troil),
            ("forsterite", forst),
            ("melilite", mel),
            ("gehlenite", gehl),
            ("enstatite", enst),
            ("hibonite", hib),
            ("water_ice", ice),
            ("spinel", spin),
            ("top_rim", rim),
            ("corundum", cor),
        ]
        log_d = (
            -2.18 * (1.0 - _sig(t, 168.0, 7.0))
            + (-2.46) * _sig(t, 168.0, 7.0)
            - 0.85 * _sig(t, 1185.0, 52.0)
            - 0.72 * _sig(t, 1385.0, 55.0)
            - 0.45 * _sig(t, 1510.0, 30.0)
            - 2.2 * _sig(t, 1558.0, 14.0)
        )
        dust = np.where(t <= tmax + 10, 10.0**log_d, np.nan)
        labels = [
            ("陨硫铁", 530, 0.455, "#111111", "white", 0),
            ("铁橄榄石", 560, 0.345, "white", "#595702", 0),
            ("黑铝钙石", 1455, 0.48, "#111111", "white", 90),
        ]
        type_lbl = "B型"

    elif panel_id == "e":
        tmax = 1585.0
        alive = (t <= tmax).astype(float)
        low_t = 1.0 - _sig(t, 1160.0, 40.0)
        cor = _sig(t, 1410.0, 48.0) * (t <= tmax)

        minor_l = 0.025 * low_t
        gross = 0.022 * low_t + 0.38 * _sig(t, 1230.0, 30.0) * (1.0 - _sig(t, 1485.0, 22.0))
        diop = 0.048 * (1.0 - _sig(t, 1200.0, 34.0))
        iron = 0.16 * (1.0 - _sig(t, 1185.0, 32.0))
        fay = 0.095 * (1.0 - _sig(t, 1055.0, 32.0))
        troil = 0.145 * (1.0 - _sig(t, 1060.0, 28.0))
        forst = 0.24 * (1.0 - _sig(t, 1175.0, 28.0))
        quartz = 0.04 * (1.0 - _sig(t, 1125.0, 24.0))
        enst = 0.22 * (1.0 - _sig(t, 1170.0, 26.0))
        gehl = 0.22 * _gauss(t, 1285.0, 34.0) * (1.0 - _sig(t, 1385.0, 18.0))
        mel = 0.12 * _gauss(t, 1320.0, 28.0) * (1.0 - _sig(t, 1410.0, 18.0))
        anorth = 0.06 * _gauss(t, 1295.0, 24.0)
        hib = 0.45 * _sig(t, 1275.0, 24.0) * (1.0 - _sig(t, 1475.0, 20.0))
        spin = 0.024 * _sig(t, 1230.0, 22.0) * (1.0 - _sig(t, 1410.0, 20.0))
        rim = 0.004 * (1.0 - _sig(t, 1485.0, 16.0))
        layers = [
            ("minor_light", minor_l),
            ("grossite", gross),
            ("diopside", diop),
            ("minor_gray", 0.02 * low_t),
            ("iron", iron),
            ("fayalite", fay),
            ("troilite", troil),
            ("forsterite", forst),
            ("quartz", quartz),
            ("enstatite", enst),
            ("anorthite", anorth),
            ("melilite", mel),
            ("gehlenite", gehl),
            ("hibonite", hib),
            ("spinel", spin),
            ("top_rim", rim),
            ("corundum", cor),
        ]
        log_d = (
            -2.16 * (1.0 - _sig(t, 162.0, 7.0))
            + (-2.48) * _sig(t, 162.0, 7.0)
            - 0.90 * _sig(t, 1145.0, 48.0)
            - 0.72 * _sig(t, 1335.0, 50.0)
            - 0.48 * _sig(t, 1480.0, 32.0)
            - 2.2 * _sig(t, 1555.0, 14.0)
        )
        dust = np.where(t <= tmax + 10, 10.0**log_d, np.nan)
        labels = [
            ("刚玉", 1505, 0.42, "white", "#450502", 90),
        ]
        type_lbl = "B型"

    elif panel_id == "c":
        tmax = 1550.0
        alive = (t <= tmax).astype(float)
        low_t = 1.0 - _sig(t, 1140.0, 52.0)
        cor = _sig(t, 1468.0, 14.0) * (t <= tmax)

        gross = 0.022 * low_t + 0.56 * _sig(t, 1150.0, 62.0) * (1.0 - _sig(t, 1465.0, 18.0))
        diop = 0.068 * (1.0 - _sig(t, 1215.0, 48.0))
        minor_gr = 0.032 * (1.0 - _sig(t, 1215.0, 44.0))
        iron = 0.06 * (1.0 - _sig(t, 1180.0, 48.0))
        fay = 0.145 * _sig(t, 640.0, 120.0) * (1.0 - _sig(t, 1145.0, 44.0)) + 0.095 * (1.0 - _sig(t, 680.0, 120.0))
        mag = 0.065 * (1.0 - _sig(t, 690.0, 110.0))
        grn = 0.075 * (1.0 - _sig(t, 760.0, 110.0))
        wust = 0.065 * (1.0 - _sig(t, 920.0, 95.0))
        troil = 0.055 * (1.0 - _sig(t, 1060.0, 55.0))
        forst = 0.21 * (1.0 - _sig(t, 1205.0, 38.0))
        liz = 0.088 * (1.0 - _sig(t, 895.0, 85.0))
        enst = 0.145 * (1.0 - _sig(t, 1185.0, 35.0))
        gehl = 0.22 * _gauss(t, 1300.0, 38.0) * (1.0 - _sig(t, 1395.0, 18.0))
        mel = 0.12 * _gauss(t, 1280.0, 36.0) * (1.0 - _sig(t, 1380.0, 18.0))
        hib = 0.56 * _sig(t, 1265.0, 32.0) * (1.0 - _sig(t, 1465.0, 18.0))
        ice = 0.018 * (1.0 - _sig(t, 960.0, 55.0))
        rim = 0.004 * (1.0 - _sig(t, 1465.0, 18.0))
        layers = [
            ("minor_light", 0.018 * low_t),
            ("grossite", gross),
            ("diopside", diop),
            ("minor_gr", minor_gr),
            ("iron", iron),
            ("fayalite", fay),
            ("magnetite", mag),
            ("greenalite", grn),
            ("wustite", wust),
            ("troilite", troil),
            ("forsterite", forst),
            ("lizardite", liz),
            ("enstatite", enst),
            ("melilite", mel),
            ("gehlenite", gehl),
            ("hibonite", hib),
            ("water_ice", ice),
            ("top_rim", rim),
            ("corundum", cor),
        ]
        # Replace minor_gr key cleanly
        layers = [(k if k != "minor_gr" else "minor_green", v) for k, v in layers]
        log_d = (
            -2.44
            - 0.25 * _sig(t, 760.0, 150.0)
            - 0.95 * _sig(t, 1120.0, 75.0)
            - 0.90 * _sig(t, 1320.0, 62.0)
            - 1.6 * _sig(t, 1485.0, 22.0)
        )
        dust = np.where(t <= tmax + 10, 10.0**log_d, np.nan)
        labels = [
            ("利蛇纹石", 450, 0.785, "white", "#595402", 0),
            ("方铁矿", 435, 0.445, "white", "#4E2E70", 0),
        ]
        type_lbl = "C型"

    else:  # panel_id == "f"
        tmax = 1525.0
        alive = (t <= tmax).astype(float)
        low_t = 1.0 - _sig(t, 1080.0, 56.0)
        cor = _sig(t, 1350.0, 62.0) * (t <= tmax)

        gross = 0.020 * low_t + 0.34 * _sig(t, 1180.0, 52.0) * (1.0 - _sig(t, 1445.0, 24.0))
        diop = 0.048 * (1.0 - _sig(t, 1135.0, 55.0))
        iron = 0.065 * (1.0 - _sig(t, 1085.0, 52.0))
        fay = 0.115 * _sig(t, 640.0, 110.0) * (1.0 - _sig(t, 1085.0, 48.0)) + 0.08 * (1.0 - _sig(t, 660.0, 110.0))
        mag = 0.068 * (1.0 - _sig(t, 760.0, 95.0))
        grn = 0.11 * (1.0 - _sig(t, 820.0, 95.0))
        wust = 0.08 * (1.0 - _sig(t, 920.0, 95.0))
        troil = 0.065 * (1.0 - _sig(t, 1020.0, 55.0))
        forst = 0.18 * (1.0 - _sig(t, 1125.0, 42.0))
        liz = 0.10 * (1.0 - _sig(t, 880.0, 75.0))
        quartz = 0.045 * (1.0 - _sig(t, 1080.0, 48.0))
        enst = 0.125 * (1.0 - _sig(t, 1140.0, 38.0))
        anorth = 0.16 * _gauss(t, 1280.0, 38.0) * (1.0 - _sig(t, 1380.0, 20.0))
        gehl = 0.24 * _gauss(t, 1245.0, 42.0) * (1.0 - _sig(t, 1360.0, 22.0))
        mel = 0.14 * _gauss(t, 1245.0, 38.0) * (1.0 - _sig(t, 1365.0, 20.0))
        hib = 0.48 * _sig(t, 1240.0, 34.0) * (1.0 - _sig(t, 1445.0, 20.0))
        ice = 0.025 * (1.0 - _sig(t, 920.0, 55.0))
        spin = 0.024 * _sig(t, 1185.0, 28.0) * (1.0 - _sig(t, 1385.0, 22.0))
        rim = 0.004 * (1.0 - _sig(t, 1445.0, 20.0))
        layers = [
            ("minor_light", 0.018 * low_t),
            ("grossite", gross),
            ("diopside", diop),
            ("minor_gray", 0.022 * low_t),
            ("iron", iron),
            ("fayalite", fay),
            ("magnetite", mag),
            ("greenalite", grn),
            ("wustite", wust),
            ("troilite", troil),
            ("forsterite", forst),
            ("lizardite", liz),
            ("quartz", quartz),
            ("enstatite", enst),
            ("gehlenite", gehl),
            ("anorthite", anorth),
            ("melilite", mel),
            ("hibonite", hib),
            ("spinel", spin),
            ("water_ice", ice),
            ("top_rim", rim),
            ("corundum", cor),
        ]
        log_d = (
            -2.46
            - 0.28 * _sig(t, 720.0, 140.0)
            - 0.98 * _sig(t, 1085.0, 70.0)
            - 0.92 * _sig(t, 1275.0, 62.0)
            - 1.6 * _sig(t, 1435.0, 24.0)
        )
        dust = np.where(t <= tmax + 10, 10.0**log_d, np.nan)
        labels = [
            ("绿蛇纹石", 455, 0.355, "white", "#045C14", 0),
            ("磁铁矿", 435, 0.285, "white", "#7A0278", 0),
            ("钙长石", 1285, 0.625, "white", "#090B4D", 90),
        ]
        type_lbl = "C型"

    normed = _norm_layers(layers, t, alive)
    return t, normed, dust, labels, type_lbl


# ---------------------------------------------------------------------------
# Main rendering
# ---------------------------------------------------------------------------
def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors, hatches = _resolve_colors()

    # Exact aspect ratio matching reference (1813 x 2054, ar = 0.8827)
    fig = plt.figure(figsize=(10.0, 11.33), facecolor="#FFFFFF")

    panel_order = [
        ("a", 0, 0),
        ("d", 0, 1),
        ("b", 1, 0),
        ("e", 1, 1),
        ("c", 2, 0),
        ("f", 2, 1),
    ]

    left_cols = [0.068, 0.580]
    bottom_rows = [0.708, 0.382, 0.056]
    ax_w = 0.345
    ax_h = 0.252

    for pid, row, col in panel_order:
        ax = fig.add_axes([left_cols[col], bottom_rows[row], ax_w, ax_h])
        ax.set_facecolor("#FFFFFF")
        t, normed, dust, labels, type_lbl = _build_panel_data(pid)

        y_base = np.zeros_like(t)
        for key, y_val in normed:
            y_top = y_base + y_val
            if np.max(y_val) > 0.002:
                h_pat, h_ec = hatches.get(key, ("", "#333333"))
                fc = colors.get(key, "#999999")
                poly = ax.fill_between(
                    t,
                    y_base,
                    y_top,
                    facecolor=fc,
                    edgecolor=h_ec if h_pat else fc,
                    hatch=h_pat,
                    linewidth=0.18,
                    zorder=2,
                )
                if h_pat:
                    poly.set_edgecolor(h_ec)
            y_base = y_top

        # Baseline tail from condensation cutoff to 2000 K
        tail_color = "#C94CE0" if pid in ("c", "f") else "#B37A3F"
        tmax_map = {"a": 1730.0, "d": 1650.0, "b": 1590.0, "e": 1585.0, "c": 1550.0, "f": 1525.0}
        ax.plot([tmax_map[pid], 2000.0], [0.0, 0.0], color=tail_color, linewidth=0.75, zorder=3)

        # Right y-axis: dust:gas ratio on log scale
        ax2 = ax.twinx()
        ax2.set_yscale("log")
        ax2.plot(
            t,
            dust,
            color=colors["dust_line"],
            linewidth=2.0,
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=8,
        )

        # Axes limits & ticks
        ax.set_xlim(40, 2100)
        ax.set_ylim(-0.02, 1.03)
        ax.set_xticks([500, 1000, 1500, 2000])
        ax.set_xticklabels(["500", "1,000", "1,500", "2,000"], fontsize=9.8)
        ax.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
        ax.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=9.8)

        ax2.set_ylim(1e-6, 1.5e-1)
        ax2.set_yticks([1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 1e-1])
        ax2.yaxis.set_major_formatter(mticker.LogFormatterMathtext(base=10.0))
        ax2.yaxis.set_minor_locator(mticker.NullLocator())
        ax2.tick_params(axis="y", labelsize=9.8, direction="in", length=3.5, pad=3)

        ax.tick_params(axis="both", direction="in", length=3.5, pad=3)
        for sp in ("top", "bottom", "left", "right"):
            ax.spines[sp].set_linewidth(0.85)
            ax.spines[sp].set_color("#222222")
            ax2.spines[sp].set_linewidth(0.85)
            ax2.spines[sp].set_color("#222222")

        ax.set_xlabel("温度 (K)", fontsize=10.8, labelpad=3)
        ax.set_ylabel("质量分数", fontsize=10.8, labelpad=4)
        ax2.set_ylabel("尘气比", fontsize=10.8, labelpad=6)

        # Panel letter
        ax.text(
            -0.125,
            1.015,
            pid,
            transform=ax.transAxes,
            fontsize=13.5,
            fontweight="bold",
            va="bottom",
            ha="left",
            color="#000000",
        )

        # Vertical Type label in right whitespace
        ax.text(
            1880,
            0.50,
            type_lbl,
            fontsize=11.0,
            color="#6F6F6F",
            rotation=90,
            va="center",
            ha="center",
            zorder=9,
        )

        # In-band mineral labels
        for txt, tx, ty, fg, stroke_c, rot in labels:
            fs = 9.5 if rot == 0 else 8.8
            ax.text(
                tx,
                ty,
                txt,
                fontsize=fs,
                color=fg,
                rotation=rot,
                va="center",
                ha="center",
                zorder=10,
                path_effects=[pe.withStroke(linewidth=2.0, foreground=stroke_c, alpha=0.82)],
            )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
