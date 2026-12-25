import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Circle, FancyArrowPatch
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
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


def _resolve_cmaps_and_accents():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        div_cmap = plt.get_cmap(env_cmap)
        heat_cmap = plt.get_cmap(env_cmap)
        up_color = matplotlib.colors.to_hex(div_cmap(0.92))
        dn_color = matplotlib.colors.to_hex(div_cmap(0.08))
    elif env_pal or env_custom:
        pal = get_palette("auto")
        c_low = pal[0]
        c_high = pal[1] if len(pal) > 1 else "#E64B35"
        c_mid = pal[2] if len(pal) > 2 else "#F7F7F7"
        div_cmap = LinearSegmentedColormap.from_list(
            "nma_div", [c_low, "#FFFFFF", c_high], N=256
        )
        heat_cmap = LinearSegmentedColormap.from_list(
            "nma_heat", ["#FFFFFF", c_mid, c_high, c_low], N=256
        )
        up_color = c_high
        dn_color = c_low
    else:
        # Reference exact colormaps:
        # Left colorbar: white/cream -> bright orange -> crimson -> black (gist_heat_r)
        heat_cmap = LinearSegmentedColormap.from_list(
            "ref_heat",
            [
                (0.00, "#FFF6EE"),
                (0.18, "#FFB86C"),
                (0.38, "#FF5E00"),
                (0.62, "#A80800"),
                (0.84, "#3A0000"),
                (1.00, "#050000"),
            ],
            N=256,
        )
        # Right heatmap / colorbar / 3D surface: pure linear blue -> white -> red
        div_cmap = LinearSegmentedColormap.from_list(
            "ref_bwr",
            [
                (0.00, "#0A0AFF"),
                (0.50, "#FFFFFF"),
                (1.00, "#FF0808"),
            ],
            N=256,
        )
        up_color = "#B81414"
        dn_color = "#1B3B9E"

    return heat_cmap, div_cmap, up_color, dn_color


def _compute_3d_surface(n=150):
    """Analytic 2D dressed-band dispersion E(qy, kx) matching reference silhouette.

    With view_init(elev=23, azim=-134):
      Front corner = (KX=-1, QY=-1)
      Left corner  = (KX=-1, QY=+1)  -> high upturned RED wing
      Right corner = (KX=+1, QY=-1)  -> medium-low sloping BLUE face
      Back corner  = (KX=+1, QY=+1)  -> small sharp BLUE corner lip
    """
    kx = np.linspace(-1.0, 1.0, n)
    qy = np.linspace(-1.0, 1.0, n)
    KX, QY = np.meshgrid(kx, qy)

    # Gentle bowl + curved lower-band double-well valley
    base_bowl = 0.24 * (KX ** 2) + 0.22 * (QY ** 2)
    # Soft ridge along front-to-back diagonal
    soc_trough = -0.18 * np.exp(-((KX + 0.12 * QY - 0.05) ** 2) / 0.28)

    # High upturned RED wing at left corner (KX=-1, QY=+1)
    wing_left = 0.44 * np.exp(-((KX + 1.02) ** 2 / 0.22 + (QY - 1.00) ** 2 / 0.22))

    # Rounded RED front lip near front corner (slightly toward front-left/center)
    front_red = 0.34 * np.exp(-((KX + 0.42) ** 2 / 0.14 + (QY + 0.96) ** 2 / 0.13))

    # Deep front-right BLUE trough between front red lip and right blue edge
    valley_right = -0.28 * np.exp(-((KX - 0.25) ** 2 / 0.16 + (QY + 0.78) ** 2 / 0.16))

    # Signature tall sharp BLUE horn/cusp on the right-center (facing front-left)
    r_horn = np.sqrt(((KX - 0.58) / 0.34) ** 2 + ((QY + 0.22) / 0.32) ** 2 + 0.002)
    peak_horn = 0.92 * np.exp(-2.15 * r_horn)

    # Secondary smaller BLUE peak near back-center-left corner
    r_back = np.sqrt(((KX - 0.18) / 0.30) ** 2 + ((QY - 0.96) / 0.28) ** 2 + 0.004)
    peak_back = 0.36 * np.exp(-1.9 * r_back)

    # Gentle right corner taper downward to match reference outer right slope
    right_drop = -0.22 * np.exp(-((KX - 1.00) ** 2 / 0.24 + (QY + 0.92) ** 2 / 0.30))

    Z = (
        base_bowl
        + soc_trough
        + wing_left
        + front_red
        + valley_right
        + peak_horn
        + peak_back
        + right_drop
    )
    Z = (Z - Z.min()) / (Z.max() - Z.min())
    Z = 0.12 + 0.58 * Z

    # Surface spin polarization: red along front-left lobe,
    # crisp soft white diagonal ribbon sweeping right up the left slope of the blue horn
    s_field = -(1.45 * KX - 0.38 * QY + 0.18 * (QY ** 2) - 0.12)
    s_width = 0.30 + 0.15 * np.exp(-((KX - 0.08) ** 2 + QY ** 2) / 0.50)
    C = s_field / np.sqrt(s_field ** 2 + s_width ** 2)
    C = np.clip(0.5 + 0.50 * C, 0.0, 1.0)
    return KX, QY, Z, C


def _compute_spin_polarization_map(nq=360, nk=360):
    """2D spin polarization P(q_y, k_x) matching the soft V-shape, chalice neck, and bottom blue spike."""
    qy = np.linspace(-1.0, 1.0, nq)
    ky = np.linspace(0.0, 1.0, nk)
    QY, KY = np.meshgrid(qy, ky)

    abs_q = np.abs(QY)

    # V-shaped zero contour: narrow stem plunging near bottom center (0, 0.13),
    # curving gently into straight diagonal arms hitting |q_y|=1 at k_x=0.81
    v_curve = 0.12 + 0.69 * (abs_q ** 1.04) - 0.03 * np.exp(-(abs_q / 0.14) ** 2)

    # Soft wide glowing white transition in the chalice neck, thinning smoothly to sharp edges at |q_y|->1
    width = (
        0.048
        + 0.18 * np.exp(-(abs_q / 0.42) ** 1.35) * np.exp(-((KY - 0.25) / 0.40) ** 2)
        + 0.065 * np.exp(-((KY - v_curve) / 0.18) ** 2) * (1.0 - 0.68 * abs_q)
    )

    delta_eff = KY - v_curve
    P = delta_eff / np.sqrt(delta_eff ** 2 + width ** 2)

    # Soften slight saturation in mid-red/mid-blue body so colors match airy Nature aesthetic
    P = 0.88 * P

    # Crisp narrow deep-blue wedge right at the bottom center (q_y ~ 0, k_x < 0.14)
    notch = np.exp(-((abs_q / 0.038) ** 2 + (np.maximum(KY, 0.0) / 0.115) ** 2))
    P = P - 0.85 * notch * (KY < 0.18)

    # Slightly richer red near top edge & deeper blue near bottom corners
    top_boost = 0.18 * np.clip((KY - 0.72) / 0.28, 0.0, 1.0)
    bot_boost = -0.18 * np.clip((0.18 - KY) / 0.18, 0.0, 1.0) * (abs_q > 0.08)
    P = np.clip(P + top_boost + bot_boost, -1.0, 1.0)

    return 0.5 + 0.5 * P


def _draw_spin_symbol(fig, cx, cy, direction, color, r_y=0.030):
    """Draw hollow circle with vertical arrow (spin up / spin down) in figure coords."""
    fig_w, fig_h = fig.get_size_inches()
    r_x = r_y * (fig_h / fig_w)
    ax_s = fig.add_axes([cx - 2.3 * r_x, cy - 2.8 * r_y, 4.6 * r_x, 5.6 * r_y])
    ax_s.set_xlim(-2.3, 2.3)
    ax_s.set_ylim(-2.8, 2.8)
    ax_s.set_aspect("equal")
    ax_s.axis("off")

    circ = Circle(
        (0.0, -0.35 if direction == "up" else 0.35),
        radius=0.88,
        facecolor="none",
        edgecolor=color,
        linewidth=1.8,
    )
    ax_s.add_patch(circ)
    if direction == "up":
        ax_s.annotate(
            "",
            xy=(0.0, 2.25),
            xytext=(0.0, 0.46),
            arrowprops=dict(arrowstyle="-|>", color=color, lw=1.7, mutation_scale=9.5, shrinkA=0, shrinkB=0),
        )
    else:
        ax_s.annotate(
            "",
            xy=(0.0, -2.25),
            xytext=(0.0, -0.46),
            arrowprops=dict(arrowstyle="-|>", color=color, lw=1.7, mutation_scale=9.5, shrinkA=0, shrinkB=0),
        )


def _shade_facecolors(facecolors, Z):
    """Apply subtle diffuse surface lighting along Z gradients so 3D ridges pop smoothly."""
    gy, gx = np.gradient(Z)
    # Light coming from front-left-above
    nx, ny, nz = -gx * 16.0, -gy * 16.0, np.ones_like(Z)
    norm = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    nx, ny, nz = nx / norm, ny / norm, nz / norm
    lx, ly, lz = -0.38, 0.42, 0.82
    ln = np.sqrt(lx ** 2 + ly ** 2 + lz ** 2)
    dot = np.clip((nx * lx + ny * ly + nz * lz) / ln, 0.0, 1.0)
    # Gentle ambient-dominant lighting matching Nature figure
    shade = 0.84 + 0.24 * dot
    out = facecolors.copy()
    out[..., :3] = np.clip(out[..., :3] * shade[..., None], 0.0, 1.0)
    return out


def build_figure():
    heat_cmap, div_cmap, up_color, dn_color = _resolve_cmaps_and_accents()

    # Exact aspect ratio of reference: 1283 x 435 = 2.9494
    fig = plt.figure(figsize=(11.8, 4.0), facecolor="#FFFFFF")

    # Invisible full-bleed anchor so bbox_inches="tight" preserves exact aspect ratio
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_bg.set_xlim(0, 1)
    ax_bg.set_ylim(0, 1)
    ax_bg.set_xticks([])
    ax_bg.set_yticks([])
    ax_bg.plot([0.005, 0.995], [0.008, 0.992], alpha=0.0)

    # Shared vertical span for colorbars and heatmap (larger visual weight matching ref)
    cb_y = 0.198
    cb_h = 0.602

    # ------------------------------------------------------------------
    # 1. Left vertical intensity colorbar (Low -> High)
    # ------------------------------------------------------------------
    ax_lcb = fig.add_axes([0.042, cb_y, 0.019, cb_h])
    grad_l = np.linspace(0.0, 1.0, 256).reshape(256, 1)
    ax_lcb.imshow(grad_l, aspect="auto", origin="lower", cmap=heat_cmap, vmin=0.0, vmax=1.0)
    ax_lcb.set_xticks([])
    ax_lcb.set_yticks([])
    for sp in ax_lcb.spines.values():
        sp.set_edgecolor("#1A1A1A")
        sp.set_linewidth(1.15)

    fig.text(0.072, cb_y + cb_h - 0.032, "高", fontsize=17.5, color="#111111", va="center", ha="left")
    fig.text(0.072, cb_y + 0.032, "低", fontsize=17.5, color="#111111", va="center", ha="left")

    # ------------------------------------------------------------------
    # 2. First transition label + arrow ("绝热加载")
    # ------------------------------------------------------------------
    fig.text(
        0.173,
        0.665,
        "绝热\n加载",
        fontsize=17.0,
        color="#111111",
        ha="center",
        va="center",
        linespacing=1.24,
    )
    arr1 = FancyArrowPatch(
        (0.149, 0.495),
        (0.198, 0.495),
        transform=fig.transFigure,
        arrowstyle="-|>",
        mutation_scale=13.0,
        linewidth=1.35,
        color="#1C242B",
    )
    fig.patches.append(arr1)

    # ------------------------------------------------------------------
    # 3. Middle 3D dressed-band energy surface
    # ------------------------------------------------------------------
    ax3d = fig.add_axes([0.195, 0.068, 0.345, 0.900], projection="3d")
    ax3d.set_facecolor("none")

    KX, QY, Z, C = _compute_3d_surface(n=145)
    facecolors = _shade_facecolors(div_cmap(C), Z)
    ax3d.plot_surface(
        KX,
        QY,
        Z,
        facecolors=facecolors,
        rstride=1,
        cstride=1,
        linewidth=0.0,
        antialiased=True,
        shade=False,
    )

    ax3d.set_xlim(-1.08, 1.08)
    ax3d.set_ylim(-1.08, 1.08)
    ax3d.set_zlim(0.0, 0.95)
    ax3d.set_box_aspect((1.0, 1.0, 0.84))
    ax3d.view_init(elev=23, azim=-134)

    # Subtle translucent light-gray cube panes matching reference
    pane_rgb = (0.945, 0.945, 0.948, 0.72)
    edge_rgb = (0.855, 0.855, 0.862, 0.95)
    for axis in (ax3d.xaxis, ax3d.yaxis, ax3d.zaxis):
        axis.set_pane_color(pane_rgb)
        axis.line.set_color(edge_rgb)
        axis.line.set_linewidth(0.8)
        axis._axinfo["grid"]["linewidth"] = 0.0
        axis.set_ticks([])

    ax3d.grid(False)
    ax3d.set_xticks([])
    ax3d.set_yticks([])
    ax3d.set_zticks([])

    # Front-left and front-right axis labels (close along bottom box edges)
    fig.text(0.285, 0.165, r"$q_y$", fontsize=19.5, color="#111111", ha="center", va="center")
    fig.text(0.453, 0.165, r"$k_x$", fontsize=19.5, color="#111111", ha="center", va="center")

    # ------------------------------------------------------------------
    # 4. Second transition label + arrow ("平衡态")
    # ------------------------------------------------------------------
    fig.text(
        0.576,
        0.592,
        "平衡态",
        fontsize=17.0,
        color="#111111",
        ha="center",
        va="center",
    )
    arr2 = FancyArrowPatch(
        (0.553, 0.495),
        (0.601, 0.495),
        transform=fig.transFigure,
        arrowstyle="-|>",
        mutation_scale=13.0,
        linewidth=1.35,
        color="#1C242B",
    )
    fig.patches.append(arr2)

    # ------------------------------------------------------------------
    # 5. Right 2D spin polarization heatmap (square aspect)
    # ------------------------------------------------------------------
    hm_h = cb_h
    hm_w = hm_h / 2.95
    hm_x = 0.642
    hm_y = cb_y
    ax_hm = fig.add_axes([hm_x, hm_y, hm_w, hm_h])

    P_norm = _compute_spin_polarization_map(nq=360, nk=360)
    ax_hm.imshow(
        P_norm,
        extent=[-1.0, 1.0, 0.0, 1.0],
        origin="lower",
        aspect="auto",
        cmap=div_cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
    )

    # Three horizontal white dashed reference slices
    for y_dash in (0.056, 0.500, 0.942):
        ax_hm.axhline(
            y_dash,
            color="#FFFFFF",
            linestyle=(0, (3.2, 2.1)),
            linewidth=2.5,
            zorder=5,
        )

    ax_hm.set_xticks([])
    ax_hm.set_yticks([])
    for sp in ax_hm.spines.values():
        sp.set_edgecolor("#0D0D0D")
        sp.set_linewidth(2.15)

    # Heatmap title & axis labels
    fig.text(
        hm_x + 0.5 * hm_w,
        hm_y + hm_h + 0.062,
        "自旋极化度",
        fontsize=19.0,
        color="#111111",
        ha="center",
        va="center",
    )
    fig.text(
        hm_x - 0.022,
        hm_y + 0.5 * hm_h,
        r"$k_x$",
        fontsize=19.5,
        color="#111111",
        ha="center",
        va="center",
    )
    fig.text(
        hm_x + 0.5 * hm_w,
        hm_y - 0.060,
        r"$q_y$",
        fontsize=19.5,
        color="#111111",
        ha="center",
        va="center",
    )

    # Vertical double-headed detuning arrow (proportional to delta)
    arr_delta_x = hm_x + hm_w + 0.017
    arr_delta = FancyArrowPatch(
        (arr_delta_x, hm_y + 0.006),
        (arr_delta_x, hm_y + hm_h - 0.006),
        transform=fig.transFigure,
        arrowstyle="<|-|>",
        mutation_scale=12.5,
        linewidth=1.25,
        color="#111111",
    )
    fig.patches.append(arr_delta)
    fig.text(
        arr_delta_x + 0.023,
        hm_y + 0.5 * hm_h,
        r"$\propto \delta$",
        fontsize=17.5,
        color="#111111",
        ha="center",
        va="center",
    )

    # ------------------------------------------------------------------
    # 6. Far-right spin polarization colorbar + spin-up/down symbols
    # ------------------------------------------------------------------
    rcb_x = 0.914
    rcb_w = 0.019
    ax_rcb = fig.add_axes([rcb_x, hm_y, rcb_w, hm_h])
    grad_r = np.linspace(0.0, 1.0, 256).reshape(256, 1)
    ax_rcb.imshow(grad_r, aspect="auto", origin="lower", cmap=div_cmap, vmin=0.0, vmax=1.0)
    ax_rcb.set_xticks([])
    ax_rcb.set_yticks([])
    for sp in ax_rcb.spines.values():
        sp.set_edgecolor("#1A1A1A")
        sp.set_linewidth(1.15)

    _draw_spin_symbol(fig, rcb_x + rcb_w + 0.023, hm_y + hm_h - 0.075, "up", up_color, r_y=0.030)
    _draw_spin_symbol(fig, rcb_x + rcb_w + 0.023, hm_y + 0.075, "down", dn_color, r_y=0.030)

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
