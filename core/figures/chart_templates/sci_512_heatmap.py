# -*- coding: utf-8 -*-
"""
Replication of d00512: Coupled-cavity schematic diagram & three 2D phase spectra
with Lorentzian cross-section insets (Nature Materials style).
Pure matplotlib + numpy implementation, Chinese-localized and domain-desensitized.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyBboxPatch
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _make_default_cmap():
    """Original Nature Materials diverging blue-black-white phase colormap.
    Zero phase sits at fractional position ~0.455 (#4D79BA).
    """
    stops = [
        (0.00, "#090B0F"),
        (0.14, "#102135"),
        (0.28, "#214066"),
        (0.455, "#4D79BA"),
        (0.58, "#5A84C2"),
        (0.74, "#8CA9D4"),
        (0.88, "#C6D1E2"),
        (1.00, "#F5F6F8"),
    ]
    return LinearSegmentedColormap.from_list("natmat_phase", stops, N=512)


def _resolve_theme():
    """Return (cmap, pill_colors, bg_inset, line_inset, line_connect)."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
    else:
        cmap = _make_default_cmap()

    if env_pal or env_custom:
        pal = get_palette("auto")
        c_top = pal[2] if len(pal) > 2 else pal[0]
        c_bl = pal[0]
        c_br = pal[1] if len(pal) > 1 else "#222222"
        bg_inset = cmap(0.455)
        line_inset = "#F2F4F8"
        txt_top = "#FFFFFF"
        txt_bl = "#FFFFFF"
        txt_br = "#FFFFFF"
        line_connect = pal[3] if len(pal) > 3 else "#6E747C"
    else:
        c_top = "#A6B2C6"
        c_bl = "#36629B"
        c_br = "#050608"
        bg_inset = "#4D79BA"
        line_inset = "#E4E8EF"
        txt_top = "#FFFFFF"
        txt_bl = "#FFFFFF"
        txt_br = "#FFFFFF"
        line_connect = "#8E9196"

    return {
        "cmap": cmap,
        "c_top": c_top,
        "c_bl": c_bl,
        "c_br": c_br,
        "txt_top": txt_top,
        "txt_bl": txt_bl,
        "txt_br": txt_br,
        "bg_inset": bg_inset,
        "line_inset": line_inset,
        "line_connect": line_connect,
    }


def _gen_panel_b_data(rng):
    """Multi-mode coupled dispersion fan with crisp horizontal banding & sharp anti-crossing ripples."""
    nx, ny = 420, 420
    B = np.linspace(0.0, 0.48, nx)
    fq = np.linspace(22.0, 23.6, ny)
    BB, FF = np.meshgrid(B, fq)

    # Subtle background cavity striations (matching original horizontal bands)
    Z = np.zeros_like(BB)
    striations = [
        (23.54, 0.045, 0.07),
        (23.38, 0.075, 0.05),
        (23.16, 0.060, 0.08),
        (23.07, 0.026, 0.13),
        (22.97, 0.028, -0.22),
        (22.87, 0.040, 0.05),
        (22.72, 0.055, -0.04),
        (22.58, 0.045, -0.08),
        (22.42, 0.042, -0.06),
        (22.25, 0.036, -0.05),
        (22.12, 0.028, -0.05),
    ]
    for f0, w, amp in striations:
        Z += amp * np.exp(-0.5 * ((FF - f0) / w) ** 2)

    # Very subtle horizontal + vertical scan texture (fine, crisp)
    row_noise = rng.normal(0.0, 0.028, size=(ny, 1))
    col_noise = rng.normal(0.0, 0.026, size=(1, nx))
    Z += row_noise + col_noise + rng.normal(0.0, 0.022, size=Z.shape)

    # Sharp nested fan of downward-curving dispersive modes
    # (f0, coeff, power, width, amp_dip, amp_peak)
    modes = [
        (23.58, 4.4, 1.38, 0.011, -0.30, 0.22),
        (23.45, 5.8, 1.48, 0.010, -0.36, 0.20),
        (23.34, 7.2, 1.56, 0.009, -0.42, 0.22),
        (23.25, 8.8, 1.62, 0.009, -0.46, 0.24),
        (23.17, 10.6, 1.68, 0.009, -0.52, 0.26),
        (23.11, 12.2, 1.72, 0.0085, -0.58, 0.28),
        (23.05, 14.4, 1.76, 0.0085, -0.54, 0.25),
        (22.99, 16.8, 1.80, 0.009, -0.56, 0.24),
        (22.92, 19.6, 1.84, 0.009, -0.50, 0.20),
        (22.84, 22.8, 1.87, 0.0095, -0.44, 0.17),
        (22.75, 26.2, 1.90, 0.0095, -0.42, 0.15),
        (22.64, 30.5, 1.93, 0.010, -0.38, 0.14),
        (22.52, 35.5, 1.95, 0.010, -0.36, 0.13),
        (22.39, 41.0, 1.97, 0.010, -0.34, 0.12),
        (22.25, 48.0, 1.99, 0.010, -0.32, 0.12),
        (22.13, 56.0, 2.00, 0.010, -0.28, 0.11),
    ]

    for i, (f0, a, p, w, ad, ap) in enumerate(modes):
        fc = f0 - a * (BB ** p)
        df = FF - fc
        # Crisp narrow dispersive Fano profile
        lor_dip = ad / (1.0 + (df / w) ** 2)
        disp = ap * (df / (w * 1.15)) / (1.0 + (df / (w * 1.15)) ** 2)
        # Keep lower-left clean (fade strongly beyond B=0.22 for lower modes)
        b_center = 0.08 + 0.06 * max(0.0, (f0 - 22.8))
        env_b = np.exp(-((BB - b_center) / 0.18) ** 2) * 0.78 + 0.14
        if f0 < 22.75:
            env_b *= np.exp(-((BB) / 0.24) ** 2)
        # Crisp nodal beating along curves in B > 0.13
        beat = 1.0 - 0.72 * (1.0 / (1.0 + np.exp(-(BB - 0.15) / 0.018))) * (
            0.5 + 0.5 * np.sin(2.0 * np.pi * (BB * 68.0 + i * 0.91))
        )
        Z += (lor_dip + disp) * env_b * beat

    # Crisp fine anti-crossing interference dashes (narrow vertical/diagonal ticks, NOT round blobs)
    mode_zone = np.exp(-((BB - 0.255) / 0.075) ** 2) * np.exp(-((FF - 22.92) / 0.28) ** 2)
    # Intersecting standing-wave lattice modulated into sharp dashed pixels
    lat_1 = np.sin(2.0 * np.pi * (BB * 52.0 - FF * 3.8))
    lat_2 = np.sin(2.0 * np.pi * (BB * 18.0 + FF * 14.5))
    interference = lat_1 * lat_2
    sharp_mask = np.sign(interference) * (np.abs(interference) ** 2.6)
    Z += 0.42 * mode_zone * sharp_mask

    # Fine vertical scan-step dropouts in the interference zone (classic 2D sweep signature)
    for col_idx in rng.integers(145, 315, size=26):
        r0 = rng.integers(140, 320)
        rh = rng.integers(3, 11)
        amp = rng.choice([-1.0, 1.0]) * rng.uniform(0.20, 0.44)
        Z[r0:min(ny, r0 + rh), col_idx:min(nx, col_idx + 2)] += amp

    # Faint secondary diagonal comb near bottom-left
    for j in range(4):
        f_sub = 22.40 - 0.095 * j - (18.0 + 5.0 * j) * (BB ** 1.75)
        Z += -0.22 / (1.0 + ((FF - f_sub) / 0.008) ** 2) * np.exp(-((BB - 0.05) / 0.11) ** 2)

    # Characteristic sharp vertical bright flare near B=0.064, fq=22.0..22.13
    flare1 = 1.05 * np.exp(-0.5 * ((BB - 0.064) / 0.0026) ** 2) * np.exp(-((FF - 22.0) / 0.11) ** 2)
    flare2 = 0.28 * np.exp(-0.5 * ((BB - 0.064) / 0.0050) ** 2) * np.exp(-((FF - 22.0) / 0.22) ** 2)
    # Subtle faint streak near B=0.468
    streak = 0.26 * np.exp(-0.5 * ((BB - 0.468) / 0.0024) ** 2) * (0.45 + 0.55 * np.exp(-((FF - 22.0) / 0.30) ** 2))
    Z += flare1 + flare2 + streak

    # Gentle overall offset so background sits right on steel blue #4E78B4
    Z = np.clip(Z + 0.03, -1.0, 1.2)
    return B, fq, Z


def _gen_panel_c_data(rng):
    """Single crisp downward-curving dark m(2,0) mode with clean steel-blue background."""
    nx, ny = 440, 440
    B = np.linspace(0.0, 0.8, nx)
    fq = np.linspace(8.9, 13.0, ny)
    BB, FF = np.meshgrid(B, fq)

    Z = rng.normal(0.0, 0.045, size=BB.shape)
    Z += rng.normal(0.0, 0.03, size=(ny, 1)) + rng.normal(0.0, 0.025, size=(1, nx))
    # Very faint background ridge near the top
    Z += 0.05 * np.sin(2.0 * np.pi * FF * 1.15) * 0.4

    # Smooth downward arc: B=0 -> 12.49, B=0.27 -> 12.37, B=0.53 -> 11.68, B=0.76 -> 9.45
    fc = 12.52 - 0.14 * BB - 2.95 * ((BB / 0.76) ** 3.15)
    df = FF - fc

    # Razor-thin dark Lorentzian dip; finely dotted/segmented as slope steepens
    width = 0.0085 + 0.0035 * np.exp(-((BB - 0.25) / 0.24) ** 2)
    dip = -4.9 / (1.0 + (df / width) ** 2)
    # Tiny bright edge very faintly above the dark line
    wing = 0.30 * (df / 0.018) * np.exp(-0.5 * (df / 0.018) ** 2)

    # Gap around B=0.048..0.078 (matching reference)
    gap = 1.0 - 0.90 * np.exp(-0.5 * ((BB - 0.062) / 0.015) ** 2)
    # Finely segmented tail beyond B=0.52 (pixelated sampling effect)
    tail_mod = np.where(
        BB > 0.52,
        0.45 + 0.55 * np.sign(np.sin(2.0 * np.pi * BB * 44.0)),
        1.0,
    )
    tail_mod = np.clip(tail_mod, 0.06, 1.0)
    # Slight fade near B=0.77
    end_fade = 1.0 / (1.0 + np.exp((BB - 0.770) / 0.014))

    Z += (dip + wing) * gap * tail_mod * end_fade
    Z = np.clip(Z, -5.0, 6.0)
    return B, fq, Z


def _gen_panel_d_data(rng):
    """Single crisp upward-curving bright m(2,0) mode at high field."""
    nx, ny = 440, 440
    B = np.linspace(1.4, 2.5, nx)
    fq = np.linspace(8.9, 13.0, ny)
    BB, FF = np.meshgrid(B, fq)

    Z = rng.normal(0.0, 0.08, size=BB.shape)
    Z += rng.normal(0.0, 0.06, size=(ny, 1)) + rng.normal(0.0, 0.05, size=(1, nx))

    # Upward arc flattening toward 12.48 GHz
    fc = 12.51 - 1.42 * np.exp(-(BB - 1.40) / 0.34)
    df = FF - fc

    width = 0.0095
    peak = 10.8 / (1.0 + (df / width) ** 2)
    # Very slight dark undershoot below the bright curve
    undershoot = -1.2 * np.exp(-0.5 * ((df + 0.016) / 0.010) ** 2)

    # Smooth brightness envelope: faint at far left, crisp white at B=1.8..2.2, tapering softly right
    amp_env = 0.22 + 0.82 * np.exp(-0.5 * ((BB - 2.02) / 0.36) ** 2)
    # Gentle fragmentation at low-field end
    frag = np.where(BB < 1.65, 0.65 + 0.35 * np.sin(2.0 * np.pi * BB * 32.0), 1.0)

    Z += (peak + undershoot) * amp_env * frag
    Z = np.clip(Z, -10.0, 12.0)
    return B, fq, Z


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00512.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20240512)
    theme = _resolve_theme()
    cmap = theme["cmap"]

    # Match reference image aspect ratio: 1056 x 996 (AR = 1.0602)
    fig = plt.figure(figsize=(7.92, 7.47), dpi=240, facecolor="#FFFFFF")

    # Exact fractional panel positions (derived from reference pixels)
    ax_a = fig.add_axes([0.090, 0.607, 0.377, 0.340])
    ax_b = fig.add_axes([0.600, 0.607, 0.377, 0.340])
    ax_c = fig.add_axes([0.090, 0.088, 0.377, 0.340])
    ax_d = fig.add_axes([0.600, 0.088, 0.377, 0.340])

    # Panel labels (bold lowercase a, b, c, d aligned cleanly at top of each row's colorbar)
    fig.text(0.008, 0.992, "a", fontsize=17.5, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.506, 0.992, "b", fontsize=17.5, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.008, 0.476, "c", fontsize=17.5, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.506, 0.476, "d", fontsize=17.5, fontweight="bold", ha="left", va="top", color="#000000")

    # =========================================================================
    # Panel a: Coupled 3-node schematic diagram (pill boxes inside thin border)
    # =========================================================================
    ax_a.set_xlim(0.0, 1.0)
    ax_a.set_ylim(0.0, 1.0)
    ax_a.set_xticks([])
    ax_a.set_yticks([])
    for sp in ax_a.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(0.85)
    ax_a.set_facecolor("#FFFFFF")

    # Node centers & pill dimensions (symmetric triangle)
    p_top = (0.50, 0.725)
    p_bl = (0.205, 0.275)
    p_br = (0.795, 0.275)
    pw, ph = 0.365, 0.255

    # Connecting triangle edges (behind pills)
    for p1, p2 in [(p_top, p_bl), (p_top, p_br), (p_bl, p_br)]:
        ax_a.plot(
            [p1[0], p2[0]],
            [p1[1], p2[1]],
            color=theme["line_connect"],
            linewidth=1.35,
            zorder=1,
            solid_capstyle="round",
        )

    # Pill boxes (use mutation_aspect to produce true semicircular capsule ends)
    ax_pos = ax_a.get_position()
    fig_w, fig_h = fig.get_size_inches()
    box_aspect = (ax_pos.width * fig_w) / (ax_pos.height * fig_h)
    nodes = [
        (p_top, theme["c_top"], "腔模\na", theme["txt_top"]),
        (p_bl, theme["c_bl"], "回路\nq", theme["txt_bl"]),
        (p_br, theme["c_br"], "振子\nm(n,l)", theme["txt_br"]),
    ]
    for (cx, cy), fc, label, tc in nodes:
        pill = FancyBboxPatch(
            (cx - pw / 2.0, cy - ph / 2.0),
            pw,
            ph,
            boxstyle=f"round,pad=0.0,rounding_size={ph * 0.50:.4f}",
            mutation_aspect=box_aspect,
            facecolor=fc,
            edgecolor="none",
            zorder=2,
        )
        ax_a.add_patch(pill)
        ax_a.text(
            cx,
            cy,
            label,
            color=tc,
            fontsize=12.0,
            fontweight="normal",
            ha="center",
            va="center",
            linespacing=1.24,
            zorder=3,
        )

    # Coupling strength labels
    ax_a.text(0.275, 0.542, r"$K_{\mathrm{aq}}$", fontsize=12.0, ha="center", va="center", color="#111111")
    ax_a.text(0.725, 0.542, r"$K_{\mathrm{am}}$", fontsize=12.0, ha="center", va="center", color="#111111")
    ax_a.text(0.500, 0.192, r"$K_{\mathrm{qm}}$", fontsize=12.0, ha="center", va="center", color="#111111")

    # =========================================================================
    # Helper to attach crisp horizontal colorbar above a heatmap panel
    # =========================================================================
    def _add_top_colorbar(parent_ax, mappable, ticks, tick_labels):
        pos = parent_ax.get_position()
        cb_w = pos.width * 0.625
        cb_h = 0.0155
        cb_x = pos.x0 + pos.width - cb_w
        cb_y = pos.y1 + 0.0110
        cax = fig.add_axes([cb_x, cb_y, cb_w, cb_h])
        cb = fig.colorbar(mappable, cax=cax, orientation="horizontal")
        cb.outline.set_linewidth(0.8)
        cb.outline.set_edgecolor("#111111")
        cb.set_ticks(ticks)
        cb.set_ticklabels(tick_labels)
        cax.xaxis.set_ticks_position("top")
        cax.tick_params(axis="x", which="major", direction="out", length=2.8, width=0.8, pad=1.8, labelsize=10.2)
        # Label Delta phi (°) cleanly to the left of the colorbar
        fig.text(cb_x - 0.012, cb_y + cb_h * 0.5, r"$\Delta\phi$ (°)", fontsize=10.8, ha="right", va="center", color="#000000")
        return cb

    # Helper to style main heatmap axes identically
    def _style_map_ax(ax, xticks, xlabels, yticks, ylabels):
        ax.set_xticks(xticks)
        ax.set_xticklabels(xlabels, fontsize=10.5)
        ax.set_yticks(yticks)
        ax.set_yticklabels(ylabels, fontsize=10.5)
        ax.set_xlabel(r"场强 $B_0$ (T)", fontsize=11.5, labelpad=6)
        ax.set_ylabel(r"频率 $f_{\mathrm{q}}$ (GHz)", fontsize=11.5, labelpad=6)
        ax.tick_params(axis="both", which="major", direction="out", length=4.0, width=0.85, pad=4.0, colors="#000000")
        for sp in ax.spines.values():
            sp.set_color("#111111")
            sp.set_linewidth(0.85)

    # =========================================================================
    # Panel b: High-frequency multi-mode phase spectrum
    # =========================================================================
    Bb, fb, Zb = _gen_panel_b_data(rng)
    im_b = ax_b.imshow(
        Zb,
        origin="lower",
        extent=[Bb[0], Bb[-1], fb[0], fb[-1]],
        aspect="auto",
        cmap=cmap,
        vmin=-1.0,
        vmax=1.2,
        interpolation="bilinear",
    )
    _style_map_ax(
        ax_b,
        xticks=[0.0, 0.16, 0.32, 0.48],
        xlabels=["0", "0.16", "0.32", "0.48"],
        yticks=[22.0, 22.5, 23.1, 23.6],
        ylabels=["22.0", "22.5", "23.1", "23.6"],
    )
    ax_b.text(0.76, 0.77, r"$m(n,l)$", transform=ax_b.transAxes, fontsize=12.0, color="#FFFFFF", ha="center", va="center")
    _add_top_colorbar(ax_b, im_b, [-1.0, -0.3, 0.5, 1.2], ["−1.0", "−0.3", "0.5", "1.2"])

    # =========================================================================
    # Panel c: Low-field m(2,0) phase spectrum + negative Lorentzian dip inset
    # =========================================================================
    Bc, fc_axis, Zc = _gen_panel_c_data(rng)
    im_c = ax_c.imshow(
        Zc,
        origin="lower",
        extent=[Bc[0], Bc[-1], fc_axis[0], fc_axis[-1]],
        aspect="auto",
        cmap=cmap,
        vmin=-5.0,
        vmax=6.0,
        interpolation="bilinear",
    )
    _style_map_ax(
        ax_c,
        xticks=[0.0, 0.27, 0.53, 0.8],
        xlabels=["0", "0.27", "0.53", "0.8"],
        yticks=[8.9, 10.0, 11.0, 12.0, 13.0],
        ylabels=["8.9", "10", "11", "12", "13"],
    )
    ax_c.text(0.77, 0.78, r"$\mathrm{m}_{(2,0)}$", transform=ax_c.transAxes, fontsize=12.0, color="#FFFFFF", ha="center", va="center")
    _add_top_colorbar(ax_c, im_c, [-5.0, -1.3, 2.3, 6.0], ["−5.0", "−1.3", "2.3", "6.0"])

    # Inset for panel c: B0 = 0 T Lorentzian dip
    ins_c = ax_c.inset_axes([0.146, 0.177, 0.498, 0.445])
    ins_c.set_facecolor(theme["bg_inset"])
    fx_c = np.linspace(11.98, 12.52, 600)
    dip_c = -7.05 / (1.0 + ((fx_c - 12.212) / 0.0042) ** 2) + rng.normal(0.0, 0.075, size=fx_c.shape)
    ins_c.plot(fx_c, dip_c, color=theme["line_inset"], linewidth=1.35)
    ins_c.set_xlim(11.98, 12.52)
    ins_c.set_ylim(-7.5, 0.65)
    ins_c.set_xticks([12.0, 12.2, 12.3, 12.5])
    ins_c.set_xticklabels(["12.0", "12.2", "12.3", "12.5"], fontsize=7.0, color="#FFFFFF")
    ins_c.set_yticks([-7.1, -4.7, -2.3, 0.1])
    ins_c.set_yticklabels(["−7.1", "−4.7", "−2.3", "0.1"], fontsize=7.0, color="#FFFFFF")
    ins_c.set_xlabel(r"$f_{\mathrm{q}}$ (GHz)", fontsize=7.8, color="#FFFFFF", labelpad=2.2)
    ins_c.set_ylabel(r"$\Delta\phi$ (°)", fontsize=7.8, color="#FFFFFF", labelpad=3.2)
    ins_c.tick_params(axis="both", which="major", direction="out", length=2.4, width=0.65, pad=1.8, colors="#FFFFFF")
    for sp in ins_c.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(0.75)
    ins_c.text(0.92, 0.11, r"$B_0 = 0\ \mathrm{T}$", transform=ins_c.transAxes, fontsize=8.8, color="#FFFFFF", ha="right", va="bottom")

    # =========================================================================
    # Panel d: High-field m(2,0) phase spectrum + positive Lorentzian peak inset
    # =========================================================================
    Bd, fd_axis, Zd = _gen_panel_d_data(rng)
    im_d = ax_d.imshow(
        Zd,
        origin="lower",
        extent=[Bd[0], Bd[-1], fd_axis[0], fd_axis[-1]],
        aspect="auto",
        cmap=cmap,
        vmin=-10.0,
        vmax=12.0,
        interpolation="bilinear",
    )
    _style_map_ax(
        ax_d,
        xticks=[1.4, 1.8, 2.1, 2.5],
        xlabels=["1.4", "1.8", "2.1", "2.5"],
        yticks=[8.9, 10.0, 11.0, 12.0, 13.0],
        ylabels=["8.9", "10", "11", "12", "13"],
    )
    ax_d.text(0.25, 0.81, r"$\mathrm{m}_{(2,0)}$", transform=ax_d.transAxes, fontsize=12.0, color="#FFFFFF", ha="center", va="center")
    _add_top_colorbar(ax_d, im_d, [-10.0, -2.7, 4.7, 12.0], ["−10.0", "−2.7", "4.7", "12.0"])

    # Inset for panel d: B0 = 2.4 T Lorentzian peak
    ins_d = ax_d.inset_axes([0.447, 0.177, 0.498, 0.445])
    ins_d.set_facecolor(theme["bg_inset"])
    fx_d = np.linspace(11.98, 12.52, 600)
    peak_d = 4.45 / (1.0 + ((fx_d - 12.105) / 0.0046) ** 2) + rng.normal(0.0, 0.055, size=fx_d.shape)
    ins_d.plot(fx_d, peak_d, color=theme["line_inset"], linewidth=1.35)
    ins_d.set_xlim(11.98, 12.52)
    ins_d.set_ylim(-0.45, 4.75)
    ins_d.set_xticks([12.0, 12.2, 12.3, 12.5])
    ins_d.set_xticklabels(["12.0", "12.2", "12.3", "12.5"], fontsize=7.0, color="#FFFFFF")
    ins_d.set_yticks([-0.2, 1.4, 2.9, 4.4])
    ins_d.set_yticklabels(["−0.2", "1.4", "2.9", "4.4"], fontsize=7.0, color="#FFFFFF")
    ins_d.set_xlabel(r"$f_{\mathrm{q}}$ (GHz)", fontsize=7.8, color="#FFFFFF", labelpad=2.2)
    ins_d.set_ylabel(r"$\Delta\phi$ (°)", fontsize=7.8, color="#FFFFFF", labelpad=3.2)
    ins_d.tick_params(axis="both", which="major", direction="out", length=2.4, width=0.65, pad=1.8, colors="#FFFFFF")
    for sp in ins_d.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(0.75)
    ins_d.text(0.92, 0.87, r"$B_0 = 2.4\ \mathrm{T}$", transform=ins_d.transAxes, fontsize=8.8, color="#FFFFFF", ha="right", va="top")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
