import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib.offsetbox import AnnotationBbox, OffsetImage
from matplotlib.patches import FancyArrowPatch, Rectangle
from matplotlib.ticker import FuncFormatter
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _mix_hex(hex_color, target_rgb, factor):
    rgb = np.array(mcolors.to_rgb(hex_color), dtype=float)
    tgt = np.array(target_rgb, dtype=float)
    mixed = np.clip(rgb * (1.0 - factor) + tgt * factor, 0.0, 1.0)
    return mcolors.to_hex(mixed)


def _lighten(hex_color, factor=0.5):
    return _mix_hex(hex_color, (1.0, 1.0, 1.0), factor)


def _darken(hex_color, factor=0.22):
    return _mix_hex(hex_color, (0.0, 0.0, 0.0), factor)


def _resolve_colors():
    pal_active = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_active:
        pal = list(get_palette("auto"))
        if len(pal) < 5:
            for c in ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F"]:
                if len(pal) < 5:
                    pal.append(c)
        c3 = pal[0]
        c4 = pal[1]
        c0 = pal[2]
        cmol = pal[3]
        cmu = pal[4]
        colors = {
            "3hb_line": _darken(c3, 0.22),
            "3hb_marker": c3,
            "3hb_fill": _lighten(c3, 0.50),
            "4hb_line": _darken(c4, 0.22),
            "4hb_marker": c4,
            "4hb_fill": _lighten(c4, 0.50),
            "0hb_line": _darken(c0, 0.22),
            "0hb_marker": c0,
            "0hb_fill": _lighten(c0, 0.52),
            "mol_core": cmol,
            "mu_arrow": cmu,
            "surface": _lighten(pal[4], 0.65),
            "raw": "#4C4D4D",
            "fit": "#111111",
        }
        if cmap_name:
            cm = plt.get_cmap(cmap_name)
            colors["3hb_fill"] = mcolors.to_hex(cm(0.28))
            colors["4hb_fill"] = mcolors.to_hex(cm(0.60))
            colors["0hb_fill"] = mcolors.to_hex(cm(0.84))
            colors["surface"] = mcolors.to_hex(cm(0.76))
        return colors

    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        c3 = mcolors.to_hex(cm(0.25))
        c4 = mcolors.to_hex(cm(0.58))
        c0 = mcolors.to_hex(cm(0.82))
        return {
            "3hb_line": _darken(c3, 0.22),
            "3hb_marker": c3,
            "3hb_fill": _lighten(c3, 0.45),
            "4hb_line": _darken(c4, 0.22),
            "4hb_marker": c4,
            "4hb_fill": _lighten(c4, 0.45),
            "0hb_line": _darken(c0, 0.22),
            "0hb_marker": c0,
            "0hb_fill": _lighten(c0, 0.45),
            "mol_core": mcolors.to_hex(cm(0.92)),
            "mu_arrow": mcolors.to_hex(cm(0.12)),
            "surface": mcolors.to_hex(cm(0.72)),
            "raw": "#4C4D4D",
            "fit": "#111111",
        }

    # Exact default colors matched to reference figure
    return {
        "3hb_line": "#5A8EC8",
        "3hb_marker": "#75A7DC",
        "3hb_fill": "#C9DBEE",
        "4hb_line": "#8D8D85",
        "4hb_marker": "#B6B6AC",
        "4hb_fill": "#DBDCD7",
        "0hb_line": "#7D8A93",
        "0hb_marker": "#96A6B2",
        "0hb_fill": "#CBD5DD",
        "mol_core": "#D0504F",
        "mu_arrow": "#2A7E3B",
        "surface": "#E6D8C0",
        "raw": "#4C4D4D",
        "fit": "#141414",
    }


def _render_sphere_rgba(canvas, cx, cy, radius, base_rgb, light_dir=(-0.38, 0.42, 0.82)):
    """Composite a 3D Phong-shaded sphere onto an RGBA float canvas (origin bottom-left)."""
    h, w, _ = canvas.shape
    x0 = max(0, int(np.floor(cx - radius - 2)))
    x1 = min(w, int(np.ceil(cx + radius + 2)))
    y0 = max(0, int(np.floor(cy - radius - 2)))
    y1 = min(h, int(np.ceil(cy + radius + 2)))
    if x1 <= x0 or y1 <= y0:
        return

    yy, xx = np.mgrid[y0:y1, x0:x1]
    dx = (xx - cx) / radius
    dy = (yy - cy) / radius
    r2 = dx * dx + dy * dy
    dist = np.sqrt(r2)
    # Anti-aliased coverage
    edge_px = 1.3 / max(radius, 1.0)
    alpha = np.clip((1.0 + edge_px * 0.5 - dist) / edge_px, 0.0, 1.0)
    if not np.any(alpha > 0):
        return

    nz = np.sqrt(np.clip(1.0 - r2, 0.0, 1.0))
    lx, ly, lz = light_dir
    ln = np.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / ln, ly / ln, lz / ln

    ndotl = np.clip(dx * lx + dy * ly + nz * lz, 0.0, 1.0)
    # Halfway vector with view dir (0, 0, 1)
    hx, hy, hz = lx, ly, lz + 1.0
    hn = np.sqrt(hx * hx + hy * hy + hz * hz)
    ndoth = np.clip((dx * hx + dy * hy + nz * hz) / hn, 0.0, 1.0)

    ambient = 0.28
    diffuse = 0.72 * ndotl
    spec = 0.65 * (ndoth ** 24)
    rim = 0.14 * ((1.0 - nz) ** 2)

    base = np.asarray(base_rgb, dtype=float)
    rgb = np.zeros((y1 - y0, x1 - x0, 3), dtype=float)
    for k in range(3):
        rgb[:, :, k] = base[k] * (ambient + diffuse + rim * 0.3) + spec
    rgb = np.clip(rgb, 0.0, 1.0)

    dst = canvas[y0:y1, x0:x1]
    out_a = alpha + dst[:, :, 3] * (1.0 - alpha)
    safe_a = np.where(out_a > 1e-6, out_a, 1.0)
    for k in range(3):
        dst[:, :, k] = (rgb[:, :, k] * alpha + dst[:, :, k] * dst[:, :, 3] * (1.0 - alpha)) / safe_a
    dst[:, :, 3] = out_a


def _draw_dashed_segment(canvas, p0, p1, color_rgb=(0.45, 0.45, 0.45), width=3.2, dash=10.0, gap=6.5, alpha_val=0.88):
    """Draw a smooth anti-aliased dashed line segment onto RGBA canvas."""
    h, w, _ = canvas.shape
    x0, y0 = p0
    x1, y1 = p1
    vx, vy = x1 - x0, y1 - y0
    length = float(np.hypot(vx, vy))
    if length < 1e-3:
        return
    ux, uy = vx / length, vy / length

    pad = width + 2
    xmin = max(0, int(np.floor(min(x0, x1) - pad)))
    xmax = min(w, int(np.ceil(max(x0, x1) + pad)))
    ymin = max(0, int(np.floor(min(y0, y1) - pad)))
    ymax = min(h, int(np.ceil(max(y0, y1) + pad)))
    if xmax <= xmin or ymax <= ymin:
        return

    yy, xx = np.mgrid[ymin:ymax, xmin:xmax]
    px, py = xx - x0, yy - y0
    t = px * ux + py * uy
    perp = np.abs(px * (-uy) + py * ux)

    period = dash + gap
    in_dash = (t >= 0) & (t <= length) & ((t % period) <= dash)
    cov = np.clip((width * 0.5 + 0.6 - perp) / 1.2, 0.0, 1.0) * in_dash * alpha_val
    if not np.any(cov > 0):
        return

    dst = canvas[ymin:ymax, xmin:xmax]
    out_a = cov + dst[:, :, 3] * (1.0 - cov)
    safe_a = np.where(out_a > 1e-6, out_a, 1.0)
    for k in range(3):
        dst[:, :, k] = (color_rgb[k] * cov + dst[:, :, k] * dst[:, :, 3] * (1.0 - cov)) / safe_a
    dst[:, :, 3] = out_a


def make_molecule_sprite(mode, core_hex, size=240):
    """Create a glossy 3D molecular-state icon sprite (4hb / 3hb / 0hb / 3hb_surf / 4hb_surf)."""
    canvas = np.zeros((size, size, 4), dtype=float)
    cx = cy = size * 0.50
    r_core = size * 0.145
    r_sat = size * 0.072
    bond_len = size * 0.175
    core_rgb = mcolors.to_rgb(core_hex)
    sat_rgb = (0.94, 0.94, 0.93)
    dash_rgb = (0.48, 0.48, 0.48)

    if mode == "4hb":
        # 4 dashed coordination lines, 2 satellites upper-left / upper-right
        s1 = (cx + bond_len * np.cos(np.deg2rad(28)), cy + bond_len * np.sin(np.deg2rad(28)))
        s2 = (cx + bond_len * np.cos(np.deg2rad(160)), cy + bond_len * np.sin(np.deg2rad(160)))
        # Draw dashed rays behind
        rays = [
            (s1, (cx + size * 0.44 * np.cos(np.deg2rad(28)), cy + size * 0.44 * np.sin(np.deg2rad(28)))),
            (s2, (cx + size * 0.44 * np.cos(np.deg2rad(160)), cy + size * 0.44 * np.sin(np.deg2rad(160)))),
            ((cx, cy), (cx + size * 0.43 * np.cos(np.deg2rad(110)), cy + size * 0.43 * np.sin(np.deg2rad(110)))),
            ((cx, cy), (cx + size * 0.43 * np.cos(np.deg2rad(-82)), cy + size * 0.43 * np.sin(np.deg2rad(-82)))),
        ]
        for p0, p1 in rays:
            _draw_dashed_segment(canvas, p0, p1, dash_rgb, width=3.4, dash=10.5, gap=7.0)
        _render_sphere_rgba(canvas, s2[0], s2[1], r_sat, sat_rgb)
        _render_sphere_rgba(canvas, cx, cy, r_core, core_rgb)
        _render_sphere_rgba(canvas, s1[0], s1[1], r_sat, sat_rgb)

    elif mode == "3hb":
        # 3 dashed coordination lines (classic 3-HB tilted water icon)
        s1 = (cx + bond_len * np.cos(np.deg2rad(32)), cy + bond_len * np.sin(np.deg2rad(32)))
        s2 = (cx + bond_len * np.cos(np.deg2rad(-115)), cy + bond_len * np.sin(np.deg2rad(-115)))
        rays = [
            (s1, (cx + size * 0.45 * np.cos(np.deg2rad(32)), cy + size * 0.45 * np.sin(np.deg2rad(32)))),
            ((cx, cy), (cx + size * 0.43 * np.cos(np.deg2rad(152)), cy + size * 0.43 * np.sin(np.deg2rad(152)))),
            (s2, (cx + size * 0.44 * np.cos(np.deg2rad(-100)), cy + size * 0.44 * np.sin(np.deg2rad(-100)))),
        ]
        for p0, p1 in rays:
            _draw_dashed_segment(canvas, p0, p1, dash_rgb, width=3.4, dash=10.5, gap=7.0)
        _render_sphere_rgba(canvas, s2[0], s2[1], r_sat, sat_rgb)
        _render_sphere_rgba(canvas, cx, cy, r_core, core_rgb)
        _render_sphere_rgba(canvas, s1[0], s1[1], r_sat, sat_rgb)

    elif mode == "0hb":
        # Free state: core + 2 small satellites pointing downward, no dashed bonds
        s1 = (cx + bond_len * np.cos(np.deg2rad(-122)), cy + bond_len * np.sin(np.deg2rad(-122)))
        s2 = (cx + bond_len * np.cos(np.deg2rad(-22)), cy + bond_len * np.sin(np.deg2rad(-22)))
        _render_sphere_rgba(canvas, s1[0], s1[1], r_sat, sat_rgb)
        _render_sphere_rgba(canvas, cx, cy, r_core, core_rgb)
        _render_sphere_rgba(canvas, s2[0], s2[1], r_sat, sat_rgb)

    elif mode in ("3hb_surf", "4hb_surf"):
        # Interface orientation icon for panel c: two downward-angled satellites, dashed rays up-left/up-right
        s1 = (cx + bond_len * np.cos(np.deg2rad(-130)), cy + bond_len * np.sin(np.deg2rad(-130)))
        s2 = (cx + bond_len * np.cos(np.deg2rad(-50)), cy + bond_len * np.sin(np.deg2rad(-50)))
        rays = [
            ((cx, cy), (cx + size * 0.45 * np.cos(np.deg2rad(145)), cy + size * 0.45 * np.sin(np.deg2rad(145)))),
            ((cx, cy), (cx + size * 0.45 * np.cos(np.deg2rad(35)), cy + size * 0.45 * np.sin(np.deg2rad(35)))),
        ]
        if mode == "4hb_surf":
            rays.append(((cx, cy), (cx, cy + size * 0.42)))
        for p0, p1 in rays:
            _draw_dashed_segment(canvas, p0, p1, dash_rgb, width=3.4, dash=10.5, gap=7.0)
        _render_sphere_rgba(canvas, s1[0], s1[1], r_sat, sat_rgb)
        _render_sphere_rgba(canvas, s2[0], s2[1], r_sat, sat_rgb)
        _render_sphere_rgba(canvas, cx, cy, r_core, core_rgb)

    return np.flipud(canvas)


def _add_sprite(ax, sprite, xy, zoom=0.18, zorder=7):
    im = OffsetImage(sprite, zoom=zoom, interpolation="bilinear")
    ab = AnnotationBbox(im, xy, frameon=False, pad=0.0, zorder=zorder)
    ax.add_artist(ab)


def _gaussian(x, amp, center, sigma):
    return amp * np.exp(-0.5 * ((x - center) / sigma) ** 2)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00606.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    C = _resolve_colors()
    rng = np.random.default_rng(42)

    # Exact aspect ratio matching reference (1814 x 920 -> AR = 1.972)
    fig = plt.figure(figsize=(12.2, 6.18), facecolor="#FFFFFF")

    # Explicit panel geometry matching original proportions
    ax_a = fig.add_axes([0.015, 0.105, 0.210, 0.855])
    ax_b = fig.add_axes([0.340, 0.105, 0.285, 0.855])
    ax_c = fig.add_axes([0.725, 0.105, 0.262, 0.855])

    # Pre-generate 3D sprites
    sp_4hb = make_molecule_sprite("4hb", C["mol_core"], size=240)
    sp_3hb = make_molecule_sprite("3hb", C["mol_core"], size=240)
    sp_0hb = make_molecule_sprite("0hb", C["mol_core"], size=240)
    sp_3hb_surf = make_molecule_sprite("3hb_surf", C["mol_core"], size=240)
    sp_4hb_surf = make_molecule_sprite("4hb_surf", C["mol_core"], size=240)

    # =========================================================================
    # Panel a: Stacked deconvolved spectral ridge plot
    # =========================================================================
    x = np.linspace(2980, 3760, 720)
    # Ordered bottom -> top
    spectra_cfg = [
        {
            "label": r"0.0005 $\mathrm{A\,cm^{-2}}$",
            "g4": (0.40, 3218, 102),
            "g3": (0.50, 3432, 98),
            "g0": (0.21, 3532, 78),
            "noise": 0.015,
            "ly": 0.76,
        },
        {
            "label": r"0.001 $\mathrm{A\,cm^{-2}}$",
            "g4": (0.41, 3224, 106),
            "g3": (0.49, 3434, 96),
            "g0": (0.26, 3525, 80),
            "noise": 0.008,
            "ly": 0.89,
        },
        {
            "label": r"0.01 $\mathrm{A\,cm^{-2}}$",
            "g4": (0.37, 3255, 114),
            "g3": (0.72, 3460, 104),
            "g0": None,
            "noise": 0.007,
            "ly": 0.74,
        },
        {
            "label": r"0.025 $\mathrm{A\,cm^{-2}}$",
            "g4": (0.30, 3241, 108),
            "g3": (0.80, 3455, 108),
            "g0": None,
            "noise": 0.011,
            "ly": 0.74,
        },
        {
            "label": r"0.05 $\mathrm{A\,cm^{-2}}$",
            "g4": (0.21, 3230, 102),
            "g3": (0.83, 3455, 114),
            "g0": None,
            "noise": 0.009,
            "ly": 0.74,
        },
        {
            "label": r"0.1 $\mathrm{A\,cm^{-2}}$",
            "g4": (0.17, 3212, 98),
            "g3": (0.83, 3433, 124),
            "g0": None,
            "noise": 0.011,
            "ly": 0.74,
        },
        {
            "label": r"0.15 $\mathrm{A\,cm^{-2}}$",
            "g4": (0.18, 3210, 98),
            "g3": (0.82, 3420, 124),
            "g0": None,
            "noise": 0.015,
            "ly": 0.74,
        },
        {
            "label": r"0.2 $\mathrm{A\,cm^{-2}}$",
            "g4": (0.24, 3208, 104),
            "g3": (0.71, 3425, 118),
            "g0": None,
            "noise": 0.088,
            "ly": 0.74,
        },
    ]

    spacing = 1.05
    for idx, cfg in enumerate(spectra_cfg):
        y0 = idx * spacing
        y4 = _gaussian(x, *cfg["g4"])
        y3 = _gaussian(x, *cfg["g3"])
        y0h = _gaussian(x, *cfg["g0"]) if cfg["g0"] is not None else np.zeros_like(x)
        ytot = y4 + y3 + y0h

        # Raw spectrum with realistic amplitude-dependent noise (top trace visibly noisy)
        noise_env = cfg["noise"] * (0.35 + 0.65 * np.clip(ytot / max(ytot.max(), 1e-6), 0.15, 1.0))
        if idx == 7:
            # High-frequency spiky raw signal matching top trace of original
            raw_noise = rng.normal(0.0, noise_env, size=x.size)
            raw_noise += 0.025 * np.sin(np.linspace(0, 130, x.size)) * np.clip(ytot, 0.1, 1.0)
            y_raw = ytot + raw_noise
            ax_a.plot(x, y0 + y_raw, color=C["raw"], lw=0.38, alpha=0.88, zorder=2)
        else:
            y_raw = ytot + rng.normal(0.0, noise_env, size=x.size)
            ax_a.plot(x, y0 + y_raw, color=C["raw"], lw=0.45, alpha=0.72, zorder=2)

        # Baseline
        ax_a.plot([x[0], x[-1]], [y0, y0], color="#555555", lw=0.65, zorder=1)

        # Shaded deconvolved peaks (matching solid soft pastel look)
        ax_a.fill_between(x, y0, y0 + y4, color=C["4hb_fill"], alpha=0.78, lw=0, zorder=3)
        ax_a.fill_between(x, y0, y0 + y3, color=C["3hb_fill"], alpha=0.78, lw=0, zorder=3.2)
        if cfg["g0"] is not None:
            ax_a.fill_between(x, y0, y0 + y0h, color=C["0hb_fill"], alpha=0.72, lw=0, zorder=3.4)

        # Component peak outlines
        ax_a.plot(x, y0 + y4, color=C["4hb_line"], lw=1.05, zorder=4)
        ax_a.plot(x, y0 + y3, color=C["3hb_line"], lw=1.05, zorder=4.2)
        if cfg["g0"] is not None:
            ax_a.plot(x, y0 + y0h, color=C["0hb_line"], lw=1.05, zorder=4.4)

        # Fitted total envelope
        ax_a.plot(x, y0 + ytot, color=C["fit"], lw=0.95, zorder=5)

        # Right-side current density label
        ax_a.text(
            3766, y0 + cfg["ly"], cfg["label"],
            fontsize=8.6, color="#1A1A1A", ha="right", va="center", zorder=6,
        )

    # Top-left electrolyte annotation (desensitized + localized)
    ax_a.text(3000, 7 * spacing + 0.74, "1 M 基准电解液", fontsize=8.8, color="#1A1A1A", ha="left", va="center")

    # Component labels & tiny 3D icons on 2nd spectrum from bottom (idx=1)
    y_lbl_base = 1 * spacing
    # 4-HB left
    ax_a.text(3068, y_lbl_base + 0.60, "四氢键态", fontsize=8.0, color="#1A1A1A", ha="center", va="bottom", zorder=8)
    ax_a.annotate(
        "", xy=(3158, y_lbl_base + 0.24), xytext=(3082, y_lbl_base + 0.58),
        arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.18", color="#6F6F6F", lw=0.75),
        zorder=7,
    )
    _add_sprite(ax_a, sp_4hb, (3026, y_lbl_base + 0.30), zoom=0.10, zorder=8)

    # 3-HB center-left
    ax_a.text(3332, y_lbl_base + 0.80, "三氢键态", fontsize=8.0, color="#1A1A1A", ha="center", va="bottom", zorder=8)
    ax_a.annotate(
        "", xy=(3418, y_lbl_base + 0.44), xytext=(3345, y_lbl_base + 0.78),
        arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.18", color="#6F6F6F", lw=0.75),
        zorder=7,
    )
    _add_sprite(ax_a, sp_3hb, (3258, y_lbl_base + 0.74), zoom=0.10, zorder=8)

    # 0-HB right (well below 0.001 label at y0 + 0.89)
    ax_a.text(3690, y_lbl_base + 0.50, "无氢键态", fontsize=8.0, color="#1A1A1A", ha="center", va="bottom", zorder=8)
    ax_a.annotate(
        "", xy=(3578, y_lbl_base + 0.22), xytext=(3662, y_lbl_base + 0.48),
        arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.18", color="#6F6F6F", lw=0.75),
        zorder=7,
    )
    _add_sprite(ax_a, sp_0hb, (3730, y_lbl_base + 0.22), zoom=0.095, zorder=8)

    ax_a.set_xlim(2965, 3780)
    ax_a.set_ylim(-0.04, 7 * spacing + 0.92)
    ax_a.set_xticks([3000, 3200, 3400, 3600])
    ax_a.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v):,}"))
    ax_a.set_yticks([])
    ax_a.set_xlabel(r"拉曼频移 ($\mathrm{cm}^{-1}$)", fontsize=11.4, labelpad=6, color="#111111")
    ax_a.tick_params(axis="x", labelsize=9.8, length=3.8, width=0.8, direction="out", colors="#111111")
    for s in ("top", "right", "left"):
        ax_a.spines[s].set_visible(False)
    ax_a.spines["bottom"].set_linewidth(0.85)
    ax_a.spines["bottom"].set_color("#111111")

    # =========================================================================
    # Panel b: Population fraction vs Current density
    # =========================================================================
    cd = np.array([0.0005, 0.001, 0.01, 0.025, 0.05, 0.1, 0.15, 0.2])
    y_3hb = np.array([45.3, 41.0, 63.8, 73.2, 81.8, 84.3, 83.5, 74.8])
    e_3hb = np.array([1.0, 1.0, 0.9, 0.8, 1.0, 1.1, 1.3, 1.2])

    y_4hb = np.array([38.0, 36.3, 36.5, 27.0, 18.3, 15.7, 16.4, 25.4])
    e_4hb = np.array([0.9, 0.8, 0.8, 1.0, 1.3, 1.1, 1.4, 1.4])

    cd_0hb = cd[:2]
    y_0hb = np.array([16.7, 22.9])
    e_0hb = np.array([0.9, 1.8])

    # Connecting lines
    ax_b.plot(cd, y_3hb, color=C["3hb_line"], lw=1.35, zorder=2)
    ax_b.plot(cd, y_4hb, color=C["4hb_line"], lw=1.35, zorder=2)
    ax_b.plot(cd_0hb, y_0hb, color=C["0hb_line"], lw=1.35, zorder=2)

    # Error bars + filled circle markers
    eb_kw = dict(ecolor="#1A1A1A", elinewidth=0.75, capsize=2.0, capthick=0.75, linestyle="none", zorder=3)
    ax_b.errorbar(cd, y_3hb, yerr=e_3hb, **eb_kw)
    ax_b.errorbar(cd, y_4hb, yerr=e_4hb, **eb_kw)
    ax_b.errorbar(cd_0hb, y_0hb, yerr=e_0hb, **eb_kw)

    mk_kw = dict(s=68, linewidths=0.75, edgecolors="#1A1A1A", zorder=4)
    ax_b.scatter(cd, y_3hb, facecolor=C["3hb_marker"], **mk_kw)
    ax_b.scatter(cd, y_4hb, facecolor=C["4hb_marker"], **mk_kw)
    ax_b.scatter(cd_0hb, y_0hb, facecolor=C["0hb_marker"], **mk_kw)

    # Embedded glossy 3D state icons + Chinese labels
    _add_sprite(ax_b, sp_3hb, (0.123, 74.5), zoom=0.22, zorder=6)
    ax_b.text(0.123, 64.2, "三氢键态", fontsize=9.8, color="#1A1A1A", ha="center", va="center")

    _add_sprite(ax_b, sp_4hb, (0.160, 35.8), zoom=0.22, zorder=6)
    ax_b.text(0.160, 26.0, "四氢键态", fontsize=9.8, color="#1A1A1A", ha="center", va="center")

    _add_sprite(ax_b, sp_0hb, (0.017, 13.0), zoom=0.19, zorder=6)
    ax_b.text(0.032, 6.8, "无氢键态", fontsize=9.8, color="#1A1A1A", ha="center", va="center")

    ax_b.set_xlim(-0.006, 0.226)
    ax_b.set_ylim(3.5, 93.5)
    ax_b.set_xticks([0, 0.05, 0.1, 0.15, 0.2])
    ax_b.set_xticklabels(["0", "0.05", "0.1", "0.15", "0.2"])
    ax_b.set_yticks([20, 40, 60, 80])
    ax_b.set_xlabel(r"电流密度 ($\mathrm{A\,cm^{-2}}$)", fontsize=11.4, labelpad=6, color="#111111")
    ax_b.set_ylabel("结构占比 (%)", fontsize=11.4, labelpad=6, color="#111111")
    ax_b.tick_params(axis="both", labelsize=9.8, length=3.8, width=0.8, direction="out", colors="#111111")
    for s in ("top", "right", "bottom", "left"):
        ax_b.spines[s].set_linewidth(0.85)
        ax_b.spines[s].set_color("#111111")

    # =========================================================================
    # Panel c: Peak center (Raman shift) vs Current density
    # =========================================================================
    s_3hb = np.array([3428, 3433, 3462, 3455, 3455, 3433, 3421, 3425], dtype=float)
    se_3hb = np.array([2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5])

    s_4hb = np.array([3221, 3249, 3256, 3241, 3231, 3212, 3209, 3207], dtype=float)
    se_4hb = np.array([2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5])

    s_0hb = np.array([3532, 3527], dtype=float)
    se_0hb = np.array([3.0, 3.0])

    ax_c.plot(cd, s_3hb, color=C["3hb_line"], lw=1.35, zorder=2)
    ax_c.plot(cd, s_4hb, color=C["4hb_line"], lw=1.35, zorder=2)
    ax_c.plot(cd_0hb, s_0hb, color=C["0hb_line"], lw=1.35, zorder=2)

    ax_c.errorbar(cd, s_3hb, yerr=se_3hb, **eb_kw)
    ax_c.errorbar(cd, s_4hb, yerr=se_4hb, **eb_kw)
    ax_c.errorbar(cd_0hb, s_0hb, yerr=se_0hb, **eb_kw)

    ax_c.scatter(cd, s_3hb, facecolor=C["3hb_marker"], **mk_kw)
    ax_c.scatter(cd, s_4hb, facecolor=C["4hb_marker"], **mk_kw)
    ax_c.scatter(cd_0hb, s_0hb, facecolor=C["0hb_marker"], **mk_kw)

    # Upper schematic (larger distance d2)
    surf_x = 0.040
    surf_w = 0.028
    surf_y_top = 3482
    rect_top = Rectangle(
        (surf_x - surf_w / 2, surf_y_top), surf_w, 4.5,
        facecolor=C["surface"], edgecolor="#555555", lw=0.7, zorder=4,
    )
    ax_c.add_patch(rect_top)
    ax_c.plot([surf_x, surf_x], [surf_y_top + 4.5, 3526], ls="--", color="#7A7A7A", lw=0.95, zorder=3)
    _add_sprite(ax_c, sp_3hb_surf, (surf_x, 3530), zoom=0.19, zorder=6)

    # Dipole arrow mu (upper)
    ax_c.add_patch(FancyArrowPatch(
        (0.023, 3486), (0.023, 3516),
        arrowstyle="<|-|>,head_length=3.6,head_width=2.1",
        color=C["mu_arrow"], lw=1.15, mutation_scale=1.0, zorder=5,
    ))
    ax_c.text(0.014, 3501, r"$\boldsymbol{\mu}$", fontsize=11.0, color="#111111", ha="center", va="center")

    # Distance arrow d2 (upper)
    ax_c.add_patch(FancyArrowPatch(
        (0.056, 3487), (0.056, 3516),
        arrowstyle="<|-|>,head_length=3.6,head_width=2.1",
        color="#7A7A7A", lw=1.0, mutation_scale=1.0, zorder=5,
    ))
    ax_c.text(0.065, 3501, r"$d_2$", fontsize=10.5, color="#6A6A6A", ha="center", va="center")

    # Lower schematic (smaller distance d1)
    surf_y_bot = 3272
    rect_bot = Rectangle(
        (surf_x - surf_w / 2, surf_y_bot), surf_w, 4.5,
        facecolor=C["surface"], edgecolor="#555555", lw=0.7, zorder=4,
    )
    ax_c.add_patch(rect_bot)
    ax_c.plot([surf_x, surf_x], [surf_y_bot + 4.5, 3304], ls="--", color="#7A7A7A", lw=0.95, zorder=3)
    _add_sprite(ax_c, sp_4hb_surf, (surf_x, 3308), zoom=0.19, zorder=6)

    # Dipole arrow mu (lower)
    ax_c.add_patch(FancyArrowPatch(
        (0.023, 3276), (0.023, 3302),
        arrowstyle="<|-|>,head_length=3.6,head_width=2.1",
        color=C["mu_arrow"], lw=1.15, mutation_scale=1.0, zorder=5,
    ))
    ax_c.text(0.014, 3289, r"$\boldsymbol{\mu}$", fontsize=11.0, color="#111111", ha="center", va="center")

    # Distance arrow d1 (lower)
    ax_c.add_patch(FancyArrowPatch(
        (0.056, 3277), (0.056, 3297),
        arrowstyle="<|-|>,head_length=3.6,head_width=2.1",
        color="#7A7A7A", lw=1.0, mutation_scale=1.0, zorder=5,
    ))
    ax_c.text(0.065, 3287, r"$d_1$", fontsize=10.5, color="#6A6A6A", ha="center", va="center")

    # Inequality annotations
    ax_c.text(0.044, 3433, r"$d_1 < d_2$", fontsize=10.5, color="#111111", ha="center", va="center")
    ax_c.text(0.194, 3447, r"$d_1 = d_2$", fontsize=10.5, color="#111111", ha="center", va="center")

    ax_c.set_xlim(-0.006, 0.226)
    ax_c.set_ylim(3155, 3600)
    ax_c.set_xticks([0, 0.05, 0.1, 0.15, 0.2])
    ax_c.set_xticklabels(["0", "0.05", "0.1", "0.15", "0.2"])
    ax_c.set_yticks([3200, 3300, 3400, 3500, 3600])
    ax_c.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v):,}"))
    ax_c.set_xlabel(r"电流密度 ($\mathrm{A\,cm^{-2}}$)", fontsize=11.4, labelpad=6, color="#111111")
    ax_c.set_ylabel(r"拉曼频移 ($\mathrm{cm}^{-1}$)", fontsize=11.4, labelpad=6, color="#111111")
    ax_c.tick_params(axis="both", labelsize=9.8, length=3.8, width=0.8, direction="out", colors="#111111")
    for s in ("top", "right", "bottom", "left"):
        ax_c.spines[s].set_linewidth(0.85)
        ax_c.spines[s].set_color("#111111")

    # Panel letters a, b, c (Nature bold lowercase)
    fig.text(0.004, 0.964, "a", fontsize=15.0, fontweight="bold", color="#111111", ha="left", va="bottom")
    fig.text(0.285, 0.964, "b", fontsize=15.0, fontweight="bold", color="#111111", ha="left", va="bottom")
    fig.text(0.660, 0.964, "c", fontsize=15.0, fontweight="bold", color="#111111", ha="left", va="bottom")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
