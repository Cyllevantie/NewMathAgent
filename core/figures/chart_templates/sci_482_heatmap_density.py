import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_cmap():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if pal_env or custom_env:
        if cmap_env and cmap_env.lower() != "viridis":
            return plt.get_cmap(cmap_env)
        pal = get_palette("auto")
        if len(pal) >= 3:
            return LinearSegmentedColormap.from_list("nma_theme_seq", pal[:6], N=256)
        return plt.get_cmap("plasma")
    if cmap_env:
        return plt.get_cmap(cmap_env)
    return plt.get_cmap("viridis")


# Periodic table elements: (row_idx, col_idx, symbol, display_count, norm_t)
# row_idx 0..6 = periods 1..7; row_idx 7 = lanthanides; row_idx 8 = actinides
# norm_t in [0, 1] matches the exact visual color position on the log-scale viridis colorbar (None = missing gray)
ELEMENTS = [
    # Period 1
    (0, 0, "H", "81K", 0.840),
    (0, 17, "He", "8", 0.185),
    # Period 2
    (1, 0, "Li", "68K", 0.825),
    (1, 1, "Be", "3K", 0.590),
    (1, 12, "B", "24K", 0.725),
    (1, 13, "C", "32K", 0.730),
    (1, 14, "N", "38K", 0.775),
    (1, 15, "O", "710K", 0.995),
    (1, 16, "F", "65K", 0.815),
    (1, 17, "Ne", "1", 0.000),
    # Period 3
    (2, 0, "Na", "20K", 0.760),
    (2, 1, "Mg", "20K", 0.825),
    (2, 12, "Al", "25K", 0.735),
    (2, 13, "Si", "30K", 0.745),
    (2, 14, "P", "47K", 0.785),
    (2, 15, "S", "51K", 0.990),
    (2, 16, "Cl", "27K", 0.805),
    (2, 17, "Ar", "2", 0.055),
    # Period 4
    (3, 0, "K", "16K", 0.715),
    (3, 1, "Ca", "17K", 0.725),
    (3, 2, "Sc", "5K", 0.630),
    (3, 3, "Ti", "17K", 0.750),
    (3, 4, "V", "21K", 0.745),
    (3, 5, "Cr", "14K", 0.710),
    (3, 6, "Mn", "34K", 0.775),
    (3, 7, "Fe", "37K", 0.785),
    (3, 8, "Co", "29K", 0.765),
    (3, 9, "Ni", "24K", 0.750),
    (3, 10, "Cu", "22K", 0.735),
    (3, 11, "Zn", "13K", 0.700),
    (3, 12, "Ga", "13K", 0.705),
    (3, 13, "Ge", "13K", 0.705),
    (3, 14, "As", "9K", 0.680),
    (3, 15, "Se", "24K", 0.735),
    (3, 16, "Br", "12K", 0.695),
    (3, 17, "Kr", "26", 0.265),
    # Period 5
    (4, 0, "Rb", "9K", 0.680),
    (4, 1, "Sr", "16K", 0.715),
    (4, 2, "Y", "9K", 0.680),
    (4, 3, "Zr", "8K", 0.665),
    (4, 4, "Nb", "11K", 0.690),
    (4, 5, "Mo", "13K", 0.700),
    (4, 6, "Tc", "1K", 0.515),
    (4, 7, "Ru", "5K", 0.630),
    (4, 8, "Rh", "6K", 0.640),
    (4, 9, "Pd", "7K", 0.655),
    (4, 10, "Ag", "8K", 0.665),
    (4, 11, "Cd", "7K", 0.655),
    (4, 12, "In", "8K", 0.665),
    (4, 13, "Sn", "12K", 0.695),
    (4, 14, "Sb", "12K", 0.695),
    (4, 15, "Te", "13K", 0.705),
    (4, 16, "I", "12K", 0.695),
    (4, 17, "Xe", "302", 0.415),
    # Period 6
    (5, 0, "Cs", "7K", 0.655),
    (5, 1, "Ba", "18K", 0.715),
    (5, 3, "Hf", "4K", 0.615),
    (5, 4, "Ta", "6K", 0.645),
    (5, 5, "W", "9K", 0.670),
    (5, 6, "Re", "3K", 0.595),
    (5, 7, "Os", "2K", 0.565),
    (5, 8, "Ir", "4K", 0.620),
    (5, 9, "Pt", "5K", 0.630),
    (5, 10, "Au", "5K", 0.625),
    (5, 11, "Hg", "5K", 0.630),
    (5, 12, "Tl", "5K", 0.635),
    (5, 13, "Pb", "7K", 0.655),
    (5, 14, "Bi", "11K", 0.695),
    (5, 15, "Po", "-", None),
    (5, 16, "At", "-", None),
    (5, 17, "Rn", "-", None),
    # Period 7
    (6, 0, "Fr", "-", None),
    (6, 1, "Ra", "-", None),
    (6, 3, "Rf", "-", None),
    (6, 4, "Db", "-", None),
    (6, 5, "Sg", "-", None),
    (6, 6, "Bh", "-", None),
    (6, 7, "Hs", "-", None),
    (6, 8, "Mt", "-", None),
    (6, 9, "Ds", "-", None),
    (6, 10, "Rg", "-", None),
    (6, 11, "Cn", "-", None),
    (6, 12, "Nh", "-", None),
    (6, 13, "Fl", "-", None),
    (6, 14, "Mc", "-", None),
    (6, 15, "Lv", "-", None),
    (6, 16, "Ts", "-", None),
    (6, 17, "Og", "-", None),
    # Lanthanides (cols 2..16)
    (7, 2, "La", "12K", 0.695),
    (7, 3, "Ce", "6K", 0.640),
    (7, 4, "Pr", "6K", 0.645),
    (7, 5, "Nd", "7K", 0.650),
    (7, 6, "Pm", "803", 0.485),
    (7, 7, "Sm", "6K", 0.640),
    (7, 8, "Eu", "4K", 0.620),
    (7, 9, "Gd", "3K", 0.600),
    (7, 10, "Tb", "4K", 0.615),
    (7, 11, "Dy", "4K", 0.615),
    (7, 12, "Ho", "4K", 0.620),
    (7, 13, "Er", "5K", 0.625),
    (7, 14, "Tm", "3K", 0.595),
    (7, 15, "Yb", "-", None),
    (7, 16, "Lu", "3K", 0.595),
    # Actinides (cols 2..16)
    (8, 2, "Ac", "475", 0.450),
    (8, 3, "Th", "2K", 0.580),
    (8, 4, "Pa", "361", 0.425),
    (8, 5, "U", "4K", 0.615),
    (8, 6, "Np", "570", 0.465),
    (8, 7, "Pu", "731", 0.480),
    (8, 8, "Am", "-", None),
    (8, 9, "Cm", "-", None),
    (8, 10, "Bk", "-", None),
    (8, 11, "Cf", "-", None),
    (8, 12, "Es", "-", None),
    (8, 13, "Fm", "-", None),
    (8, 14, "Md", "-", None),
    (8, 15, "No", "-", None),
    (8, 16, "Lr", "-", None),
]


def _blend_soft(rgba, strength=0.0):
    if strength <= 0:
        return rgba
    r, g, b, a = rgba
    gray = 0.299 * r + 0.587 * g + 0.114 * b
    return (
        r * (1 - strength) + gray * strength,
        g * (1 - strength) + gray * strength,
        b * (1 - strength) + gray * strength,
        a,
    )


def build_figure():
    W, H = 1475.0, 845.0
    fig = plt.figure(figsize=(W / 100.0, H / 100.0), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, W)
    ax.set_ylim(H, 0.0)
    ax.axis("off")

    # Full-canvas white background preserves exact 1475x845 aspect ratio with bbox_inches="tight"
    ax.add_patch(Rectangle((0.0, 0.0), W, H, facecolor="#FFFFFF", edgecolor="none", zorder=0))

    cmap = _resolve_cmap()
    is_default = (
        not os.environ.get("NMA_FIG_PALETTE", "").strip()
        and not os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        and not os.environ.get("NMA_FIG_CMAP", "").strip()
    )
    desat = 0.08 if is_default else 0.0

    # Grid geometry measured from reference (px)
    x0 = 78.5
    pitch_x = 74.41
    cell_w = 69.8

    y0 = 113.0
    pitch_y = 70.6
    cell_h = 68.1
    fblock_offset = 37.0

    border_color = "#848484"
    missing_color = "#D6D6D6"

    for r_idx, c_idx, sym, label, norm_t in ELEMENTS:
        cx = x0 + c_idx * pitch_x
        cy = y0 + r_idx * pitch_y + (fblock_offset if r_idx >= 7 else 0.0)
        if norm_t is None:
            fc = missing_color
        else:
            fc = _blend_soft(cmap(norm_t), strength=desat)

        ax.add_patch(
            Rectangle(
                (cx, cy),
                cell_w,
                cell_h,
                facecolor=fc,
                edgecolor=border_color,
                linewidth=2.2,
                joinstyle="miter",
                zorder=2,
            )
        )
        # Element symbol (bold)
        ax.text(
            cx + cell_w * 0.50,
            cy + cell_h * 0.33,
            sym,
            ha="center",
            va="center",
            fontsize=15.5,
            fontweight="bold",
            color="#000000",
            zorder=3,
        )
        # Count label (regular)
        ax.text(
            cx + cell_w * 0.50,
            cy + cell_h * 0.74,
            label,
            ha="center",
            va="center",
            fontsize=12.0,
            fontweight="normal",
            color="#000000",
            zorder=3,
        )

    # Panel label 'b'
    ax.text(
        60.0,
        55.0,
        "b",
        ha="left",
        va="top",
        fontsize=28.0,
        fontweight="bold",
        color="#000000",
        zorder=4,
    )

    # Colorbar geometry (cols 3..10, rows 1..2 blank zone)
    cb_x0 = 298.0
    cb_x1 = 881.0
    cb_w = cb_x1 - cb_x0
    cb_y0 = 204.0
    cb_y1 = 241.0

    # Title above colorbar (Chinese-localized & domain-safe)
    ax.text(
        (cb_x0 + cb_x1) * 0.50,
        173.0,
        "约简配方中的元素分布（142,899 种组分）",
        ha="center",
        va="center",
        fontsize=18.5,
        fontweight="normal",
        color="#000000",
        zorder=4,
    )

    # Gradient image for colorbar
    grad_t = np.linspace(0.0, 1.0, 512)
    grad_rgba = np.array([_blend_soft(cmap(t), strength=desat) for t in grad_t], dtype=float)
    grad_img = np.broadcast_to(grad_rgba[np.newaxis, :, :3], (8, 512, 3))
    ax.imshow(
        grad_img,
        extent=(cb_x0, cb_x1, cb_y1, cb_y0),
        aspect="auto",
        interpolation="bilinear",
        zorder=2,
    )
    ax.add_patch(
        Rectangle(
            (cb_x0, cb_y0),
            cb_w,
            cb_y1 - cb_y0,
            facecolor="none",
            edgecolor="#000000",
            linewidth=1.1,
            zorder=3,
        )
    )

    # Log10 scale ticks from 1 to 710K
    log_max = float(np.log10(710000.0))
    major_vals = [1, 10, 100, 1000, 10000, 100000]
    major_labels = ["1", "10", "100", "1K", "10K", "100K"]
    for val, txt in zip(major_vals, major_labels):
        tx = cb_x0 + (np.log10(val) / log_max) * cb_w
        ax.plot([tx, tx], [cb_y1, cb_y1 + 5.8], color="#000000", linewidth=1.1, zorder=4)
        ax.text(
            tx,
            cb_y1 + 13.0,
            txt,
            ha="center",
            va="top",
            fontsize=15.0 if val != 1 else 15.5,
            fontweight="bold" if val == 1 else "normal",
            color="#000000",
            zorder=4,
        )

    # Minor log ticks
    for exp in range(0, 6):
        base = 10 ** exp
        for mult in range(2, 10):
            v = base * mult
            if v > 710000:
                continue
            tx = cb_x0 + (np.log10(v) / log_max) * cb_w
            ax.plot([tx, tx], [cb_y1, cb_y1 + 3.2], color="#000000", linewidth=0.75, zorder=4)

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
