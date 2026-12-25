"""d00068: 大尺度区域监测站点空间分布与多指标分级散点地图
1:1 pure-vector Matplotlib replication of Nat Clim Chang Fig (lib1_11858_m01.png).
Supports live NewMathAgent recoloring via NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS.
"""
from __future__ import annotations

import base64
import json
import os
import sys
import zlib
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib.path import Path as MplPath
import numpy as np

# Compatible import of NewMathAgent plot_utils
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    get_palette = None

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Compact 100% self-contained pure-vector coastline, choropleth, border & marker geometry
_VEC_B64 = (
    'eNp1ndmuLbmRnt+lrpcLyZnpVxEODKlVMAS7qwCpbRho6N0d/xdkkOt0983a3MkhmRyCMfwR/Pdf/vXPf/v9f/zlj//z+1//8ct/'
    '/9Pz69P6x35rtt+3++/88fnlj3/57c+/W4k/pc+fWn8+b53lk9K7U+XplmrVUu211JM/Kc/8eUtXbm6WSslqFD0b01LPsFS1GjnV'
    'z5vfvlKpZbWXPq86k1RtvlYt1W6pma2Vlt6datNS/f2k8RRLteeT5vNYato73tx3qje10j/5Gfbsfd9PTurzM5s9S9Pe+yZLNetV'
    'tubzk+1Z7sNSdaz+vdO+TR+T3qEveoelat8pvqhYX2ZVuT69L/bMejV6XuVGLitXfX6rdTL11naKVmwQU3uzxtTqNits76n68mfl'
    '1mEjVKa1VxnTqmf6jqpxqTP5zNSh/nmqKVWbpZg3a7mOqfem/rESqlvt2dQsqKe1v9PfVrt91ptHthp5fWV9i1qx7tY3aQyGvcNa'
    '1UzbO+abVrlZ534210jWaU29WiB1PrQ81ntzrpZiFlR3THuHfeHqc3qqviP5vNVuQzJfW461D83+tNxuL5rTZrp2m9859EW92LNh'
    'C6k2zX7Xd1Cu623NxspS9rZmzc9mE1Wt05ayjGqvW8+ajdDUTy02M7OqL6Syrb+ai1LDniVbXDNrdLPN9Mw2qzVX5WrsvUZJ+xm5'
    'Kpc04knrNNmKrck+wUbEWnls9leqWK8eG8Sqn/loxD1l+6i8+o6nKTWUss+3l+WVmrajhm0VSyWl7DuKfYOl8lzPxngsZbM6Riqr'
    'RreB8Gdt7nLNVliZtiyG1pWXK6/eZutvNNv7RVtyVNsptkItlXteNXKxGjZ7n2GreqUem8Hy2qyOp+qZZYznUTmbc1uDazT6+2rs'
    'bQcM21c2Myl7e9Ue2tvsK211N71XudYo761NvdIQ15ant8zK6ZOVbYPYu2Z11PTpzYgMO6XbCvY12dWArex3p6wbVq5/WsrKHUoZ'
    'HerdNruRpvzpQ6lsHerdaEnTJK8U7y3KtT1jC7Gqxlgpnk2jjvYee/aO9Ww8Nji0N2zfW8oW0ki2MD2VjWI2W3b25bbQV8pmppUy'
    'bAZtPmhv9GR1k62mMdWK3jsm3/FqDdk0tjRYTeqp9swz9DbthWyD3Qor1la2p9R8a1qn2hUrpdGoWpPd1mSz11nKhqQ1IxTTlpOl'
    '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'
)


def _tint(hex_color: str, amount: float = 0.72) -> str:
    """Blend hex_color toward white by amount in [0, 1]."""
    rgb = np.array(mcolors.to_rgb(hex_color))
    blended = rgb * (1.0 - amount) + np.ones(3) * amount
    return mcolors.to_hex(np.clip(blended, 0.0, 1.0))


def _resolve_colors() -> dict[str, str]:
    custom_mode = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if custom_mode and get_palette is not None:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(["#4E79A7", "#F28E2B", "#59A14F", "#E15759", "#76B7B2", "#B07AA1"])
        return {
            "ocean": _tint(pal[1], 0.80),
            "med_land": _tint(pal[2], 0.35),
            "lgt_land": _tint(pal[2], 0.72),
            "na_land": "#FFFFFF",
            "coast": "#9AA5B1",
            "border": "#B6C0C8",
            "graticule": "#A9B4BE",
            "high": pal[0],
            "med": pal[1],
            "low": pal[3] if len(pal) > 3 else pal[2],
            "ring_perm": "#111315",
            "ring_temp": "#6C7075",
            "ring_cred": "#BCBCBC",
            "ink": "#1C1F24",
        }
    return {
        "ocean": "#DBECFF",
        "med_land": "#A9D18E",
        "lgt_land": "#DCF4D0",
        "na_land": "#FFFFFF",
        "coast": "#B4C0CA",
        "border": "#BCC5CC",
        "graticule": "#B4BFC9",
        "high": "#B7419D",
        "med": "#46B1E1",
        "low": "#F9C552",
        "ring_perm": "#111315",
        "ring_temp": "#747474",
        "ring_cred": "#BCBCBC",
        "ink": "#1C1F24",
    }


def _load_vec_data() -> dict:
    raw = zlib.decompress(base64.b64decode(_VEC_B64.encode("ascii")))
    return json.loads(raw.decode("utf-8"))


def _decode_xy(flat: list[int]) -> np.ndarray:
    return np.asarray(flat, dtype=np.float64).reshape(-1, 2) / 10000.0


def _poly_abs_area(pts: np.ndarray) -> float:
    return float(0.5 * abs(np.sum(pts[:-1, 0] * pts[1:, 1] - pts[1:, 0] * pts[:-1, 1])))


def _draw_region_polys(
    ax: plt.Axes,
    polys: list,
    facecolor: str,
    hole_color: str,
    edgecolor: str = "none",
    lw: float = 0.0,
    zorder: int = 2,
) -> None:
    """Draw nested contour polygons using area-sorted painter order so islands/holes render cleanly."""
    decoded = []
    for sign, flat in polys:
        pts = _decode_xy(flat)
        if len(pts) < 4:
            continue
        decoded.append((_poly_abs_area(pts), sign, pts))
    decoded.sort(key=lambda t: -t[0])
    placed: list[tuple[MplPath, int]] = []
    for _, _, pts in decoded:
        depth = 0
        path_cur = MplPath(pts)
        cx, cy = float(pts[:, 0].mean()), float(pts[:, 1].mean())
        probe = (cx, cy) if path_cur.contains_point((cx, cy)) else (float(pts[0, 0]), float(pts[0, 1]))
        for p_prev, d_prev in placed:
            if p_prev.contains_point(probe):
                depth = max(depth, d_prev + 1)
        fc = facecolor if (depth % 2 == 0) else hole_color
        patch = mpatches.Polygon(
            pts,
            closed=True,
            facecolor=fc,
            edgecolor=edgecolor,
            linewidth=lw,
            joinstyle="round",
            zorder=zorder + depth * 0.02,
        )
        ax.add_patch(patch)
        placed.append((path_cur, depth))


def _draw_borders(ax: plt.Axes, polys: list, color: str, lw: float = 0.40, alpha: float = 0.65, zorder: int = 4) -> None:
    for _, flat in polys:
        pts = _decode_xy(flat)
        if len(pts) < 3:
            continue
        ax.plot(pts[:, 0], pts[:, 1], color=color, linewidth=lw, alpha=alpha, solid_capstyle="round", zorder=zorder)


def _draw_donut_marker(
    ax: plt.Axes,
    x: float,
    y: float,
    r_out: float,
    cls_idx: int,
    p_perm: float,
    p_temp: float,
    p_cred: float,
    angle0: float,
    colors: dict[str, str],
    zorder: int = 10,
) -> None:
    """Draw a multi-ring pie/donut station marker with outer strategy wedges and inner tier dot."""
    total = p_perm + p_temp + p_cred
    if total <= 1e-6:
        p_perm, p_temp, p_cred = 0.34, 0.33, 0.33
        total = 1.0
    fracs = [
        (p_perm / total, colors["ring_perm"]),
        (p_temp / total, colors["ring_temp"]),
        (p_cred / total, colors["ring_cred"]),
    ]
    theta = float(angle0)
    r_in = r_out * 0.62
    for frac, col in fracs:
        if frac <= 0.01:
            continue
        dtheta = frac * 360.0
        wedge = mpatches.Wedge(
            (x, y),
            r_out,
            theta,
            theta + dtheta,
            width=r_out - r_in,
            facecolor=col,
            edgecolor=colors["ring_perm"],
            linewidth=0.55,
            zorder=zorder,
        )
        ax.add_patch(wedge)
        theta += dtheta

    rim = mpatches.Circle((x, y), r_out, facecolor="none", edgecolor=colors["ring_perm"], linewidth=0.72, zorder=zorder + 0.1)
    ax.add_patch(rim)

    halo = mpatches.Circle((x, y), r_in, facecolor="#FFFFFF", edgecolor=colors["ring_perm"], linewidth=0.45, zorder=zorder + 0.2)
    ax.add_patch(halo)

    inner_col = [colors["high"], colors["med"], colors["low"]][cls_idx]
    dot = mpatches.Circle((x, y), r_out * 0.45, facecolor=inner_col, edgecolor="none", zorder=zorder + 0.3)
    ax.add_patch(dot)


def _draw_graticule(ax: plt.Axes, color: str, zorder: float = 3.5) -> None:
    """Draw gently curved Lambert-style dashed latitude/longitude graticule lines."""
    t = np.linspace(0.056, 0.962, 160)
    lat_ys = [0.955, 0.892, 0.829, 0.766, 0.703, 0.640, 0.577, 0.514, 0.451, 0.388, 0.325, 0.262, 0.199, 0.136, 0.073]
    for y0 in lat_ys:
        dx = t - 0.56
        y_arc = y0 + 0.155 * (dx ** 2) - 0.045 * dx - 0.055
        mask = (y_arc >= 0.045) & (y_arc <= 0.968)
        if np.any(mask):
            ax.plot(t[mask], y_arc[mask], linestyle=(0, (4, 3.5)), color=color, linewidth=0.55, alpha=0.68, zorder=zorder)

    merid_xs = [0.09, 0.18, 0.27, 0.36, 0.46, 0.56, 0.66, 0.76, 0.86, 0.95]
    s = np.linspace(0.045, 0.965, 100)
    for x_bot in merid_xs:
        slope = (0.48 - x_bot) * 0.28
        x_line = x_bot + slope * (s - 0.05)
        mask = (x_line >= 0.056) & (x_line <= 0.962)
        if np.any(mask):
            ax.plot(x_line[mask], s[mask], linestyle=(0, (4, 3.5)), color=color, linewidth=0.52, alpha=0.62, zorder=zorder)


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00068.png")
    colors = _resolve_colors()
    data = _load_vec_data()

    # Exact aspect ratio matching lib1_11858_m01.png (2063 x 2083, ar = 0.990)
    fig = plt.figure(figsize=(8.0, 8.08), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_axis_off()
    ax.set_facecolor("#FFFFFF")

    mx0, my_bot, mx1, my_top = data["main_bounds"]
    ax.add_patch(mpatches.Rectangle((mx0, my_bot), mx1 - mx0, my_top - my_bot, facecolor=colors["na_land"], edgecolor="none", zorder=0))

    # 1. Ocean polygons (light sky blue) with crisp islands
    _draw_region_polys(ax, data["ocean"], facecolor=colors["ocean"], hole_color=colors["na_land"], edgecolor=colors["coast"], lw=0.45, zorder=1.0)
    # 2. Medium sage green countries
    _draw_region_polys(ax, data["med"], facecolor=colors["med_land"], hole_color=colors["ocean"], edgecolor=colors["coast"], lw=0.38, zorder=2.0)
    # 3. Pale mint green countries
    _draw_region_polys(ax, data["lgt"], facecolor=colors["lgt_land"], hole_color=colors["ocean"], edgecolor=colors["coast"], lw=0.38, zorder=2.4)
    # 4. Internal country borders
    _draw_borders(ax, data["borders"], color=colors["border"], lw=0.48, alpha=0.78, zorder=3.2)
    # 5. Subtle curved dashed graticule
    _draw_graticule(ax, color=colors["graticule"], zorder=3.6)

    # Clean white backdrop behind right-hand legend so text stays razor crisp
    ax.add_patch(mpatches.Rectangle((0.718, 0.478), 0.240, 0.422, facecolor="#FFFFFF", edgecolor="none", alpha=0.90, zorder=4.8))

    # 6. Zoom rectangle frames (i)-(iv) on the main map
    zoom_boxes = [
        ("i", 0.4087, 0.3520, 0.5541 - 0.4087, 0.4499 - 0.3520),
        ("ii", 0.4521, 0.6123, 0.5137 - 0.4521, 0.6718 - 0.6123),
        ("iii", 0.5668, 0.7494, 0.6279 - 0.5668, 0.8085 - 0.7494),
        ("iv", 0.3397, 0.4825, 0.4381 - 0.3397, 0.5809 - 0.4825),
    ]
    for label, zx, zy, zw, zh in zoom_boxes:
        zrect = mpatches.Rectangle((zx, zy), zw, zh, facecolor="none", edgecolor=colors["ink"], linewidth=1.22, zorder=7.5)
        ax.add_patch(zrect)
        ax.text(zx + 0.002, zy + zh + 0.006, f"({label})", fontsize=8.8, color=colors["ink"], ha="left", va="bottom", zorder=8.0)

    # 7. All 98 main-map multi-ring donut markers
    for mx_q, my_q, cls_idx, pb, pd, pl, ang in data["markers"]:
        _draw_donut_marker(
            ax,
            mx_q / 10000.0,
            my_q / 10000.0,
            r_out=0.0112,
            cls_idx=cls_idx,
            p_perm=pb / 100.0,
            p_temp=pd / 100.0,
            p_cred=pl / 100.0,
            angle0=ang,
            colors=colors,
            zorder=9.0,
        )

    # 8. Four high-resolution magnified inset maps (i)-(iv)
    for key in ["i", "ii", "iii", "iv"]:
        info = data["insets"][key]
        ix, iy, iw, ih = info["box"]
        ax.add_patch(mpatches.Rectangle((ix, iy), iw, ih, facecolor=colors["na_land"], edgecolor="none", zorder=12.0))
        _draw_region_polys(ax, info["ocean"], facecolor=colors["ocean"], hole_color=colors["na_land"], edgecolor=colors["coast"], lw=0.45, zorder=12.5)
        _draw_region_polys(ax, info["med"], facecolor=colors["med_land"], hole_color=colors["ocean"], edgecolor=colors["coast"], lw=0.4, zorder=13.0)
        _draw_region_polys(ax, info["lgt"], facecolor=colors["lgt_land"], hole_color=colors["ocean"], edgecolor=colors["coast"], lw=0.4, zorder=13.3)
        for mx_q, my_q, cls_idx, pb, pd, pl, ang in info["markers"]:
            _draw_donut_marker(
                ax,
                mx_q / 10000.0,
                my_q / 10000.0,
                r_out=0.0114,
                cls_idx=cls_idx,
                p_perm=pb / 100.0,
                p_temp=pd / 100.0,
                p_cred=pl / 100.0,
                angle0=ang,
                colors=colors,
                zorder=14.0,
            )
        ax.add_patch(mpatches.Rectangle((ix, iy), iw, ih, facecolor="none", edgecolor=colors["ink"], linewidth=1.45, zorder=15.0))
        if key == "iv":
            ax.text(ix - 0.006, iy + ih - 0.002, f"({key})", fontsize=9.0, color=colors["ink"], ha="right", va="top", zorder=15.5)
        else:
            ax.text(ix + 0.001, iy + ih + 0.007, f"({key})", fontsize=9.0, color=colors["ink"], ha="left", va="bottom", zorder=15.5)

    # Clean white outer margin strips
    for rx, ry, rw, rh in [
        (0.0, 0.0, mx0, 1.0),
        (mx1, 0.0, 1.0 - mx1, 1.0),
        (0.0, 0.0, 1.0, my_bot),
        (0.0, my_top, 1.0, 1.0 - my_top),
    ]:
        ax.add_patch(mpatches.Rectangle((rx, ry), rw, rh, facecolor="#FFFFFF", edgecolor="none", zorder=16.0))

    # 9. Panel label "a" (separated cleanly from 64° N)
    ax.text(0.020, 0.978, "a", fontsize=14.5, fontweight="bold", color=colors["ink"], ha="left", va="top", zorder=18.0)

    # 10. Left latitude ticks (64° N down to 28° N) & bottom longitude ticks
    lat_vals = list(range(64, 26, -2))
    lat_ys = np.linspace(0.946, 0.056, len(lat_vals))
    for ly, ldeg in zip(lat_ys, lat_vals):
        ax.text(0.050, float(ly), f"{ldeg}° N", fontsize=6.5, color="#7E8A94", rotation=90, ha="right", va="center", zorder=18.0)
    for lx, ltxt in [(0.652, "20° E"), (0.755, "25° E"), (0.858, "30° E")]:
        ax.text(lx, 0.036, ltxt, fontsize=7.6, color="#7E8A94", ha="center", va="top", zorder=18.0)

    # 11. Right-hand multi-group legend (desensitized Chinese academic terminology)
    lx0 = 0.728
    ax.text(lx0, 0.888, "目标期残余强度指标", fontsize=9.0, fontweight="normal", color=colors["ink"], ha="left", va="top", zorder=18.0)
    ax.text(lx0, 0.865, "(综合指数)：内圆颜色", fontsize=8.4, color=colors["ink"], ha="left", va="top", zorder=18.0)
    for i, (lbl, ckey) in enumerate([("高水平 (>1.0)", "high"), ("中水平 (0.5–1.0)", "med"), ("低水平 (<0.5)", "low")]):
        yy = 0.835 - i * 0.025
        ax.add_patch(mpatches.Circle((lx0 + 0.011, yy), 0.0056, facecolor=colors[ckey], edgecolor="none", zorder=18.0))
        ax.text(lx0 + 0.028, yy, lbl, fontsize=8.3, color=colors["ink"], ha="left", va="center", zorder=18.0)

    ax.text(lx0, 0.768, "调节配置策略", fontsize=9.0, fontweight="normal", color=colors["ink"], ha="left", va="top", zorder=18.0)
    _draw_donut_marker(ax, lx0 + 0.019, 0.733, r_out=0.0125, cls_idx=1, p_perm=0.42, p_temp=0.33, p_cred=0.25, angle0=20, colors=colors, zorder=18.0)
    ax.text(lx0 + 0.041, 0.733, "外环构成占比", fontsize=8.3, color=colors["ink"], ha="left", va="center", zorder=18.0)
    for i, (lbl, ckey) in enumerate([("临时调节机制", "ring_temp"), ("长效调节机制", "ring_perm"), ("补偿配额机制", "ring_cred")]):
        yy = 0.696 - i * 0.026
        ax.add_patch(mpatches.Rectangle((lx0 + 0.005, yy - 0.0075), 0.015, 0.015, facecolor=colors[ckey], edgecolor=colors["ink"], linewidth=0.7, zorder=18.0))
        ax.text(lx0 + 0.028, yy, lbl, fontsize=8.3, color=colors["ink"], ha="left", va="center", zorder=18.0)

    ax.text(lx0, 0.618, "区域类型：背景填充", fontsize=9.0, fontweight="normal", color=colors["ink"], ha="left", va="top", zorder=18.0)
    for i, (lbl, ckey, ec) in enumerate([
        ("长效 + 临时协同", "med_land", "none"),
        ("仅临时调节策略", "lgt_land", "none"),
        ("数据缺失/无站点", "na_land", "#C9D1D8"),
    ]):
        yy = 0.578 - i * 0.026
        ax.add_patch(mpatches.Rectangle((lx0, yy - 0.0075), 0.030, 0.015, facecolor=colors[ckey], edgecolor=ec, linewidth=0.65, zorder=18.0))
        ax.text(lx0 + 0.038, yy, lbl, fontsize=8.2, color=colors["ink"], ha="left", va="center", zorder=18.0)

    ax.text(lx0, 0.506, "注：研究区内无仅采用", fontsize=8.0, color="#4A5158", ha="left", va="top", zorder=18.0)
    ax.text(lx0, 0.486, "单一长效机制的区域", fontsize=8.0, color="#4A5158", ha="left", va="top", zorder=18.0)

    # 12. Bottom-right crisp scale bar (500 km)
    ax.plot([0.844, 0.948], [0.052, 0.052], color=colors["ink"], linewidth=2.6, solid_capstyle="butt", zorder=18.0)
    ax.text(0.896, 0.060, "500 km", fontsize=8.8, color=colors["ink"], ha="center", va="bottom", zorder=18.0)

    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
