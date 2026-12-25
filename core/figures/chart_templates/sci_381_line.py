import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import ConnectionPatch, Ellipse
import numpy as np
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    has_palette = bool(os.environ.get("NMA_FIG_PALETTE", "").strip())
    has_custom = bool(os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_palette or has_custom:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            cmap = plt.get_cmap(cmap_name or "viridis")
            pal = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, 6)]
        return {
            "ref_sno2": pal[0],
            "ref_sno": pal[1],
            "tga": pal[2],
            "ma": pal[3],
            "pa": pal[4],
            "sa": pal[5],
            "arrow": pal[5],
            "guide": pal[3],
        }

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        vals = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.10, 0.90, 6)]
        return {
            "ref_sno2": vals[0],
            "ref_sno": vals[1],
            "tga": vals[2],
            "ma": vals[3],
            "pa": vals[4],
            "sa": vals[5],
            "arrow": vals[5],
            "guide": "#8C9094",
        }

    # Exact reference colors sampled from lib1_00984_m06.png
    return {
        "ref_sno2": "#9CB3BB",  # dashed pale slate blue-gray
        "ref_sno": "#C8CCB6",   # dashed pale sage gray
        "tga": "#264E6C",       # solid deep steel navy
        "ma": "#4A6C84",        # solid muted steel blue
        "pa": "#B77C73",        # solid dusty rose-brown
        "sa": "#91443E",        # solid deep brick brown
        "arrow": "#9B4B44",     # muted brick arrow
        "guide": "#9DA1A4",     # dashed zoom circle and connector lines
    }


def _build_spectrum(x_eval, anchors):
    pts = np.asarray(anchors, dtype=float)
    interp = PchipInterpolator(pts[:, 0], pts[:, 1])
    y = interp(x_eval)
    # Gentle light Gaussian-like kernel smoothing on interior to remove any piecewise corner
    kernel = np.array([0.06, 0.24, 0.40, 0.24, 0.06])
    pad = len(kernel) // 2
    y_pad = np.pad(y, pad, mode="edge")
    return np.convolve(y_pad, kernel, mode="valid")


def _generate_curves():
    x = np.linspace(29165.0, 29350.0, 900)

    # 1. Ref. SnO2 (dashed light blue-gray): highest white line, deepest dip ~29248, trough ~29319
    ref_sno2 = _build_spectrum(x, [
        (29165.0, 0.004), (29176.0, 0.012), (29186.0, 0.030), (29195.0, 0.068),
        (29202.0, 0.135), (29207.5, 0.275), (29211.0, 0.420), (29213.6, 0.560),
        (29216.2, 0.800), (29218.5, 1.150), (29220.6, 1.445), (29222.3, 1.555),
        (29223.8, 1.520), (29226.2, 1.320), (29229.5, 1.100), (29233.5, 0.965),
        (29238.5, 0.895), (29244.0, 0.822), (29248.2, 0.788), (29253.0, 0.818),
        (29258.5, 0.890), (29264.5, 0.992), (29270.0, 1.045), (29276.5, 1.036),
        (29283.5, 1.030), (29291.0, 1.005), (29299.5, 0.962), (29309.0, 0.938),
        (29319.0, 0.922), (29329.5, 0.956), (29339.5, 0.994), (29350.0, 1.012),
    ])

    # 2. Ref. SnO (dashed pale sage): earliest edge, lowest white line ~1.33 at 29217.5, broad bump ~29252
    ref_sno = _build_spectrum(x, [
        (29165.0, 0.006), (29176.0, 0.020), (29186.0, 0.052), (29194.5, 0.118),
        (29200.5, 0.220), (29205.5, 0.370), (29208.2, 0.500), (29210.8, 0.680),
        (29213.2, 0.950), (29215.5, 1.215), (29217.5, 1.332), (29219.2, 1.300),
        (29221.5, 1.185), (29224.8, 1.060), (29229.0, 0.975), (29234.5, 0.910),
        (29240.0, 0.878), (29244.5, 0.915), (29248.5, 0.978), (29252.5, 0.996),
        (29256.5, 0.976), (29261.0, 1.012), (29266.8, 1.068), (29273.0, 1.042),
        (29280.5, 0.990), (29288.0, 0.952), (29297.0, 0.968), (29307.0, 0.990),
        (29319.0, 0.998), (29332.0, 1.016), (29342.0, 1.018), (29350.0, 1.015),
    ])

    # 3. TGA-SnO2 (solid dark navy): sharp peak ~1.525 at 29222.0, slightly higher post-edge oscillation
    tga = _build_spectrum(x, [
        (29165.0, 0.004), (29176.0, 0.014), (29186.0, 0.036), (29195.0, 0.078),
        (29202.0, 0.155), (29207.2, 0.295), (29210.4, 0.440), (29212.8, 0.560),
        (29215.2, 0.780), (29217.5, 1.120), (29219.7, 1.410), (29221.8, 1.525),
        (29223.4, 1.495), (29225.8, 1.330), (29229.0, 1.135), (29233.0, 1.020),
        (29238.0, 0.945), (29243.5, 0.870), (29247.5, 0.838), (29252.0, 0.862),
        (29257.5, 0.918), (29263.5, 0.995), (29269.5, 1.052), (29277.0, 1.069),
        (29285.5, 1.048), (29294.5, 0.995), (29303.5, 0.955), (29313.5, 0.948),
        (29323.5, 0.968), (29334.0, 1.000), (29342.5, 1.016), (29350.0, 1.020),
    ])

    # 4. MA-SnO2 (solid medium steel blue): slightly left of TGA on rising edge, peak ~1.455
    ma = _build_spectrum(x, [
        (29165.0, 0.005), (29176.0, 0.015), (29186.0, 0.038), (29195.0, 0.084),
        (29201.8, 0.168), (29206.7, 0.305), (29209.7, 0.440), (29212.1, 0.560),
        (29214.6, 0.800), (29217.0, 1.135), (29219.2, 1.390), (29221.1, 1.455),
        (29222.8, 1.425), (29225.4, 1.255), (29228.8, 1.080), (29233.0, 0.978),
        (29238.0, 0.915), (29243.5, 0.855), (29247.3, 0.832), (29251.8, 0.855),
        (29257.5, 0.910), (29263.5, 0.988), (29269.5, 1.036), (29277.0, 1.052),
        (29285.5, 1.038), (29294.5, 0.990), (29303.5, 0.952), (29314.0, 0.946),
        (29324.0, 0.964), (29334.0, 0.996), (29342.5, 1.012), (29350.0, 1.016),
    ])

    # 5. PA-SnO2 (solid dusty rose-brown): slightly left of MA on rising edge, peak ~1.448
    pa = _build_spectrum(x, [
        (29165.0, 0.005), (29176.0, 0.016), (29186.0, 0.041), (29194.8, 0.090),
        (29201.4, 0.178), (29206.3, 0.312), (29209.2, 0.440), (29211.7, 0.560),
        (29214.2, 0.820), (29216.6, 1.150), (29218.8, 1.390), (29220.8, 1.448),
        (29222.6, 1.412), (29225.2, 1.240), (29228.7, 1.072), (29233.0, 0.972),
        (29238.0, 0.912), (29243.5, 0.854), (29247.3, 0.830), (29251.8, 0.852),
        (29257.5, 0.908), (29263.5, 0.985), (29269.5, 1.032), (29277.0, 1.046),
        (29285.5, 1.032), (29294.5, 0.986), (29303.5, 0.948), (29314.0, 0.942),
        (29324.0, 0.960), (29334.0, 0.992), (29342.5, 1.008), (29350.0, 1.012),
    ])

    # 6. SA-SnO2 (solid deep brick brown): leftmost of the 4 treated samples, peak ~1.462
    sa = _build_spectrum(x, [
        (29165.0, 0.006), (29176.0, 0.017), (29186.0, 0.043), (29194.6, 0.094),
        (29201.0, 0.184), (29206.0, 0.318), (29209.0, 0.440), (29211.2, 0.560),
        (29213.9, 0.830), (29216.3, 1.165), (29218.6, 1.405), (29220.6, 1.462),
        (29222.4, 1.428), (29225.0, 1.250), (29228.5, 1.076), (29232.8, 0.974),
        (29238.0, 0.914), (29243.5, 0.858), (29247.3, 0.834), (29251.8, 0.856),
        (29257.5, 0.912), (29263.5, 0.987), (29269.5, 1.033), (29277.0, 1.049),
        (29285.5, 1.034), (29294.5, 0.988), (29303.5, 0.950), (29314.0, 0.944),
        (29324.0, 0.962), (29334.0, 0.994), (29342.5, 1.010), (29350.0, 1.014),
    ])

    return x, {
        "ref_sno2": ref_sno2,
        "ref_sno": ref_sno,
        "tga": tga,
        "ma": ma,
        "pa": pa,
        "sa": sa,
    }


def make_figure(out_png: Path):
    colors = _resolve_colors()
    x, ymap = _generate_curves()

    # Exact aspect ratio matching 693 x 552 reference
    fig = plt.figure(figsize=(6.93, 5.52), dpi=240, facecolor="#FFFFFF")
    # Main axes matching reference pixel box: x=[144,615]/693, y=[153,511]/552
    ax = fig.add_axes([0.198, 0.272, 0.695, 0.652], facecolor="#FFFFFF")

    series = [
        ("ref_sno2", r"参比 $\mathrm{SnO_2}$", "--", 1.75, 1.5),
        ("ref_sno",  r"参比 $\mathrm{SnO}$",   "--", 1.75, 1.6),
        ("tga",      r"$\mathrm{TGA\text{-}SnO_2}$", "-", 1.85, 2.2),
        ("ma",       r"$\mathrm{MA\text{-}SnO_2}$",  "-", 1.70, 2.4),
        ("pa",       r"$\mathrm{PA\text{-}SnO_2}$",  "-", 1.70, 2.6),
        ("sa",       r"$\mathrm{SA\text{-}SnO_2}$",  "-", 1.80, 2.8),
    ]

    handles = []
    labels = []
    for key, label, ls, lw, z in series:
        dashes = (3.6, 1.9) if ls == "--" else ()
        line, = ax.plot(
            x, ymap[key],
            color=colors[key],
            linestyle=ls,
            linewidth=lw,
            dashes=dashes if dashes else (None, None),
            solid_capstyle="round",
            dash_capstyle="round",
            label=label,
            zorder=z,
        )
        handles.append(line)
        labels.append(label)

    # Axis limits & ticks
    ax.set_xlim(29165.0, 29350.0)
    ax.set_ylim(-0.10, 1.80)

    ax.set_xticks([29200, 29250, 29300, 29350])
    ax.set_xticklabels(["29,200", "29,250", "29,300", "29,350"], fontsize=13.0, color="#111111")
    ax.set_xticks([29175, 29225, 29275, 29325], minor=True)

    ax.set_yticks([0.0, 0.4, 0.8, 1.2, 1.6])
    ax.set_yticklabels(["0.0", "0.4", "0.8", "1.2", "1.6"], fontsize=13.0, color="#111111")
    ax.set_yticks([0.2, 0.6, 1.0, 1.4], minor=True)

    ax.tick_params(axis="both", which="major", direction="in", length=5.8, width=1.15, pad=6.5, color="#1A1A1A")
    ax.tick_params(axis="both", which="minor", direction="in", length=3.4, width=0.95, color="#1A1A1A")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.15)
    ax.spines["bottom"].set_linewidth(1.15)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["bottom"].set_color("#1A1A1A")

    # Axis labels
    ax.set_xlabel("光子能量 (eV)", fontsize=14.0, labelpad=10, color="#111111")
    ax.set_ylabel(r"归一化吸收强度 ($\mathrm{a.u.}$)", fontsize=13.5, labelpad=8, color="#111111")

    # Top-left edge title
    ax.text(
        0.042, 0.905,
        "Sn K-边",
        transform=ax.transAxes,
        fontsize=13.5,
        color="#111111",
        va="center",
        ha="left",
    )

    # Legend (2 columns, 3 rows, exact layout in upper-right area)
    leg = ax.legend(
        handles, labels,
        loc="upper right",
        bbox_to_anchor=(1.09, 0.995),
        ncol=2,
        frameon=False,
        fontsize=11.8,
        handlelength=1.45,
        handletextpad=0.52,
        columnspacing=1.05,
        labelspacing=0.38,
    )
    for text in leg.get_texts():
        text.set_color("#111111")

    # Dashed ellipse highlighting absorption edge shift region on main axes
    cx, cy = 29211.0, 0.515
    ell_w, ell_h = 15.8, 0.205
    ellipse = Ellipse(
        (cx, cy), width=ell_w, height=ell_h,
        fill=False, edgecolor=colors["guide"],
        linewidth=1.15, linestyle=(0, (3.2, 2.0)),
        zorder=4,
    )
    ax.add_patch(ellipse)

    # Leftward shift arrow inside the dashed ellipse on main plot
    ax.annotate(
        "",
        xy=(29204.2, 0.515),
        xytext=(29218.2, 0.515),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.42,head_width=0.22",
            color=colors["arrow"],
            lw=1.7,
        ),
        zorder=5,
    )

    # Inset zoom axes matching exact pixel bounds: x=[385,578], y=[223,379]
    ix0 = (385 - 144) / (615 - 144)   # 0.5117
    iw = (578 - 385) / (615 - 144)    # 0.4098
    iy0 = (399 - 379) / (399 - 41)    # 0.0559
    ih = (379 - 223) / (399 - 41)     # 0.4358
    axins = ax.inset_axes([ix0, iy0, iw, ih], facecolor="#FFFFFF", zorder=6)

    for key, _, ls, lw, z in series:
        dashes = (3.8, 2.0) if ls == "--" else ()
        axins.plot(
            x, ymap[key],
            color=colors[key],
            linestyle=ls,
            linewidth=lw * 0.98,
            dashes=dashes if dashes else (None, None),
            solid_capstyle="round",
            dash_capstyle="round",
            zorder=z,
        )

    # Zoomed edge window reproducing exact diagonal concave-up curvature of the reference inset
    axins.set_xlim(29201.6, 29215.5)
    axins.set_ylim(0.27, 0.56)
    axins.set_xticks([])
    axins.set_yticks([])
    for spine in axins.spines.values():
        spine.set_linewidth(1.05)
        spine.set_edgecolor("#222222")

    # Leftward shift arrow inside inset
    axins.annotate(
        "",
        xy=(29206.3, 0.415),
        xytext=(29212.8, 0.415),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.58,head_width=0.30",
            color=colors["arrow"],
            lw=1.75,
        ),
        zorder=5,
    )

    # Two dashed connector lines from top/bottom of ellipse to left corners of inset
    p_top = (cx + 1.0, cy + ell_h * 0.495)
    p_bot = (cx + 1.0, cy - ell_h * 0.495)
    for p_src, dst_corner in [(p_top, (0.0, 1.0)), (p_bot, (0.0, 0.0))]:
        con = ConnectionPatch(
            xyA=p_src, coordsA=ax.transData,
            xyB=dst_corner, coordsB=axins.transAxes,
            color=colors["guide"],
            linewidth=1.15,
            linestyle=(0, (3.2, 2.0)),
            zorder=3,
        )
        fig.add_artist(con)

    # Bottom-left bold panel label 'h' matching Nature template style
    fig.text(0.052, 0.115, "h", fontsize=19.0, fontweight="bold", color="#000000", ha="left", va="center")

    # Invisible corner anchors to guarantee exact output aspect ratio with bbox_inches="tight"
    fig.text(0.0, 0.0, " ", fontsize=1)
    fig.text(1.0, 1.0, " ", fontsize=1)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    make_figure(out_png)


if __name__ == "__main__":
    main()
