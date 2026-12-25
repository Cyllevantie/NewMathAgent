import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from matplotlib.patches import Rectangle, Polygon, FancyBboxPatch, Circle
from matplotlib.collections import LineCollection
from mpl_toolkits.mplot3d.art3d import Line3DCollection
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
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 10:
            pal = pal + pal
        reg_colors = [pal[0], pal[2], pal[1]]
        s1_color = pal[0]
        s2_color = pal[1]
        cluster_colors = [
            pal[0],
            pal[4] if len(pal) > 4 else "#F29E4C",
            pal[5] if len(pal) > 5 else "#E6D835",
            pal[2],
            "#B0B5BA",
            pal[1],
            pal[3] if len(pal) > 3 else "#6A4C93",
        ]
        pie_exc = pal[4] if len(pal) > 4 else pal[0]
        pie_inh = pal[1]
        pie_none = "#D5DBE0"
        dist_color = pal[3] if len(pal) > 3 else pal[0]
        s1_grad = LinearSegmentedColormap.from_list("s1g", ["#F7C6C0", s1_color, "#3A0D0A"])
        s2_grad = LinearSegmentedColormap.from_list("s2g", ["#C7DFEA", s2_color, "#0E283A"])
    else:
        reg_colors = ["#DF3582", "#2D9B45", "#EA7D1E"]
        s1_color = "#EE1C25"
        s2_color = "#4B6EE8"
        cluster_colors = [
            "#F00000",  # 1 red
            "#FF8C00",  # 2 orange
            "#EBE800",  # 3 yellow
            "#A5ED32",  # 4 lime
            "#ADADAD",  # 5 gray
            "#0092FF",  # 6 blue
            "#4801FD",  # 7 violet
        ]
        pie_exc = "#F7F418"
        pie_inh = "#00EFFF"
        pie_none = "#DCDCDC"
        dist_color = "#9E1FB8"
        s1_grad = LinearSegmentedColormap.from_list("s1g", ["#FF9AA0", "#F03030", "#7A0000"])
        s2_grad = LinearSegmentedColormap.from_list("s2g", ["#A8C0FF", "#4868E8", "#121E7A"])

    if cmap_env:
        hm_cmap = plt.get_cmap(cmap_env)
        if has_pal:
            s1_grad = LinearSegmentedColormap.from_list("s1g", [hm_cmap(0.85), s1_color, "#2A1010"])
            s2_grad = LinearSegmentedColormap.from_list("s2g", [hm_cmap(0.20), s2_color, "#102030"])
    else:
        hm_cmap = LinearSegmentedColormap.from_list(
            "cyan_black_yellow",
            [(0.0, "#00FFFF"), (0.35, "#006B6B"), (0.5, "#000000"), (0.65, "#6B6B00"), (1.0, "#FFFF00")],
        )

    return {
        "reg": reg_colors,
        "s1": s1_color,
        "s2": s2_color,
        "cluster": cluster_colors,
        "pie_exc": pie_exc,
        "pie_inh": pie_inh,
        "pie_none": pie_none,
        "dist": dist_color,
        "hm_cmap": hm_cmap,
        "s1_grad": s1_grad,
        "s2_grad": s2_grad,
    }


def _gen_heatmap_data(counts, region_idx, rng, nt=240):
    t = np.linspace(-20, 40, nt)
    n_total = sum(counts)
    s1 = rng.normal(0.0, 0.85, (n_total, nt))
    s2 = rng.normal(0.0, 0.85, (n_total, nt))

    # Subtle baseline & slow drift speckles
    for m in (s1, s2):
        drift = rng.normal(0, 0.45, (n_total, 1))
        m += drift * 0.25

    mask_on = (t >= 0) & (t < 20)
    mask_early = (t >= 0) & (t < 5)
    mask_onset = (t >= 0) & (t < 1.2)
    mask_off = (t >= 20) & (t < 21.5)
    mask_post = t >= 20

    # Build cluster slices top to bottom
    idx = 0
    bounds = []
    for c_idx, cnt in enumerate(counts):
        sl = slice(idx, idx + cnt)
        bounds.append((idx, idx + cnt, c_idx))
        idx += cnt
        if cnt == 0:
            continue
        row_scale = np.linspace(1.15, 0.78, cnt)[:, None]

        if region_idx == 0:  # SysA
            if c_idx == 0:
                s1[sl, mask_on] += (5.8 * np.exp(-0.07 * t[mask_on])[None, :] + 3.2) * row_scale
                s1[sl, mask_onset] += 3.5
                s1[sl, mask_off] += 3.0 * row_scale
                s2[sl, mask_onset] += 3.2 * row_scale
                s2[sl, mask_on] += 1.4 * np.exp(-0.18 * t[mask_on])[None, :] * row_scale
            elif c_idx == 1:
                s1[sl, mask_on] += 4.2 * np.exp(-0.04 * t[mask_on])[None, :] * row_scale
                s1[sl, mask_onset] += 2.6
                s2[sl, mask_onset] += 1.8 * row_scale
                s2[sl, (t >= 1) & (t < 8)] -= 1.2
            elif c_idx == 2:
                s1[sl, mask_on] += 2.0 * np.exp(-0.05 * t[mask_on])[None, :] + rng.normal(0.5, 1.0, (cnt, mask_on.sum()))
                s2[sl, mask_on] += 1.6 * np.exp(-0.06 * t[mask_on])[None, :] + rng.normal(0.3, 0.9, (cnt, mask_on.sum()))
            elif c_idx == 3:
                s1[sl, mask_onset] -= 2.2
                s1[sl, mask_on] += rng.normal(0.4, 1.2, (cnt, mask_on.sum()))
                s2[sl, mask_early] -= 3.8 * np.exp(-0.22 * t[mask_early])[None, :]
            elif c_idx == 4:
                # Neutral mixed with sparse vertical onset & subtle horizontal streaks
                streak = rng.normal(0, 1.15, (cnt, 1))
                s1[sl, mask_on] += streak * 0.55 + rng.normal(0, 0.6, (cnt, mask_on.sum()))
                s1[sl, mask_onset] += rng.normal(0.8, 1.8, (cnt, mask_onset.sum()))
                s2[sl, mask_on] += streak * 0.5 + rng.normal(0, 0.55, (cnt, mask_on.sum()))
                s2[sl, mask_onset] += rng.normal(-0.5, 1.6, (cnt, mask_onset.sum()))
                # Slight cyan band near bottom of C5
                if cnt > 20:
                    s1[idx - 22 : idx, mask_on] -= 1.2
                    s2[idx - 22 : idx, mask_on] -= 1.8
            elif c_idx == 5:
                s1[sl, mask_on] -= 2.0 * row_scale
                s1[sl, mask_off] -= 1.6
                s2[sl, mask_on] -= 3.8 * row_scale
                s2[sl, mask_post] -= 2.2 * np.exp(-0.08 * (t[mask_post] - 20))[None, :]
            elif c_idx == 6:
                s1[sl, mask_on] += rng.normal(-0.6, 1.4, (cnt, mask_on.sum()))
                s2[sl, mask_on] -= 2.2
                s2[sl, mask_post] += rng.normal(-0.5, 1.4, (cnt, mask_post.sum()))

        elif region_idx == 1:  # SysB
            if c_idx == 0:
                s1[sl, mask_on] += 6.2 * np.exp(-0.03 * t[mask_on])[None, :] * row_scale
                s1[sl, mask_onset] += 2.8
                s2[sl, mask_onset] += 1.5
            elif c_idx == 1:
                s1[sl, mask_on] += 3.6 * row_scale
                s2[sl, mask_on] += 1.2
            elif c_idx == 2:
                ramp = (t[mask_on] / 20.0)[None, :]
                s1[sl, mask_on] += (1.2 + 2.6 * ramp) * row_scale + rng.normal(0, 0.9, (cnt, mask_on.sum()))
                s2[sl, mask_on] += rng.normal(-0.3, 1.1, (cnt, mask_on.sum()))
                s2[sl, mask_early] -= 1.4
            elif c_idx == 3:
                # Iconic crisp cyan horizontal band in S2
                s1[sl, mask_on] -= 1.4
                s2[sl, mask_on] -= 5.8 * np.exp(-0.06 * t[mask_on])[None, :] + 1.4
                s2[sl, mask_onset] -= 2.8
            elif c_idx == 4:
                streak = rng.normal(0, 1.05, (cnt, 1))
                s1[sl, mask_on] += streak * 0.55 + rng.normal(0, 0.55, (cnt, mask_on.sum()))
                s1[sl, mask_onset] += rng.normal(0.1, 1.4, (cnt, mask_onset.sum()))
                s2[sl, mask_on] += streak * 0.50 + rng.normal(0, 0.55, (cnt, mask_on.sum()))
                s2[sl, mask_early] -= 0.7 * np.exp(-0.25 * t[mask_early])[None, :]
                if cnt > 25:
                    s2[idx - 25 : idx, mask_on] -= 1.6 * np.exp(-0.08 * t[mask_on])[None, :]
            elif c_idx == 5:
                s1[sl, mask_on] -= 1.5
                s2[sl, mask_on] -= 3.6 * np.exp(-0.05 * t[mask_on])[None, :] + 0.8
                s2[sl, mask_post] -= 1.1 * np.exp(-0.09 * (t[mask_post] - 20))[None, :]
            elif c_idx == 6:
                s1[sl, mask_on] -= 2.6 * row_scale
                s2[sl, mask_on] -= 2.5 * row_scale

        else:  # SysC
            if c_idx == 0:
                s1[sl, mask_on] += 4.2 * np.exp(-0.06 * t[mask_on])[None, :]
                s2[sl, mask_onset] += 2.2
            elif c_idx == 1:
                s1[sl, mask_on] += 2.4
                s2[sl, mask_onset] += 1.4
            elif c_idx == 2:
                s1[sl, mask_on] += 1.3 + rng.normal(0, 1.0, (cnt, mask_on.sum()))
                s2[sl, mask_on] += 0.9 + rng.normal(0, 1.0, (cnt, mask_on.sum()))
            elif c_idx == 3:
                s1[sl, mask_early] -= 1.8
                s2[sl, mask_early] -= 3.2 * np.exp(-0.18 * t[mask_early])[None, :]
            elif c_idx == 4:
                streak = rng.normal(0, 0.95, (cnt, 1))
                s1[sl, mask_on] += streak * 0.45 + rng.normal(0, 0.5, (cnt, mask_on.sum()))
                s2[sl, mask_on] += streak * 0.55 + rng.normal(0, 0.55, (cnt, mask_on.sum()))
                s2[sl, mask_onset] += rng.normal(0.5, 1.4, (cnt, mask_onset.sum()))
            elif c_idx == 5:
                # Iconic rich yellow sustained band in S2
                s1[sl, mask_on] += rng.normal(0.4, 0.9, (cnt, mask_on.sum()))
                active = rng.uniform(0.35, 1.15, (cnt, 1))
                s2[sl, mask_on] += active * (3.2 + 2.4 * np.exp(-0.04 * t[mask_on])[None, :])
                s2[sl, mask_post] += active * 2.1 * np.exp(-0.06 * (t[mask_post] - 20))[None, :]
                # Sparse bright sub-bands
                bright = rng.random(cnt) < 0.35
                s2[sl][bright, :] += 2.2 * ((t >= 0) & (t < 32))[None, :]
            elif c_idx == 6:
                s1[sl, mask_on] -= 1.2
                s2[sl, mask_on] += 5.4 * row_scale
                s2[sl, mask_post] += 3.2 * np.exp(-0.05 * (t[mask_post] - 20))[None, :]

    # Subtle sparse horizontal flicker stripes matching real spike heatmaps
    for m in (s1, s2):
        spike_mask = rng.random(m.shape) < 0.015
        m[spike_mask] += rng.choice([-4.5, 4.5], size=spike_mask.sum())

    return np.clip(s1, -10, 10), np.clip(s2, -10, 10), bounds, t


def _gen_traces(region_idx, rng, nt=360):
    t = np.linspace(-20, 40, nt)
    noise1 = rng.normal(0, 0.14, nt)
    noise2 = rng.normal(0, 0.14, nt)

    if region_idx == 0:  # SysA
        y1 = np.zeros_like(t)
        m1 = (t >= 0) & (t < 20)
        y1[m1] = 1.9 + 0.55 * np.exp(-0.22 * t[m1]) - 0.12 * (t[m1] / 20.0)
        y1 += 3.3 * np.exp(-((t - 0.25) / 0.35) ** 2)
        y1 += 2.9 * np.exp(-((t - 20.05) / 0.32) ** 2)
        y1[t >= 20.3] += 0.22 * np.exp(-0.18 * (t[t >= 20.3] - 20.3))
        y1 += noise1
        sem1 = 0.12 + 0.26 * m1 + 0.45 * np.exp(-((t - 0.25) / 0.5) ** 2) + 0.35 * np.exp(-((t - 20.05) / 0.4) ** 2)

        y2 = np.zeros_like(t)
        y2 += 5.1 * np.exp(-((t - 0.22) / 0.32) ** 2)
        y2 -= 0.75 * np.exp(-((t - 1.6) / 0.9) ** 2)
        y2 += 0.85 * np.exp(-((t - 7.0) / 3.2) ** 2)
        y2 += noise2 * 0.9
        sem2 = 0.11 + 0.20 * ((t >= 0) & (t < 15)) + 0.48 * np.exp(-((t - 0.22) / 0.45) ** 2)
        tri1, tri2 = 5.0, 4.9

    elif region_idx == 1:  # SysB
        y1 = np.zeros_like(t)
        m1 = (t >= 0) & (t < 20)
        y1[m1] = 0.15 + 1.45 * (t[m1] / 18.0) ** 0.85
        y1 -= 0.85 * np.exp(-((t - 20.4) / 0.8) ** 2)
        y1 += 0.28 * np.exp(-((t - 0.3) / 0.4) ** 2)
        y1 += noise1 * 0.95
        sem1 = 0.10 + 0.24 * m1

        y2 = np.zeros_like(t)
        m2 = t >= 0
        y2 += 1.6 * np.exp(-((t - 0.2) / 0.35) ** 2)
        y2[m2] -= 1.35 * np.exp(-0.075 * t[m2]) * (1 - np.exp(-1.1 * t[m2]))
        y2[t >= 20] += 0.15 * (1 - np.exp(-0.15 * (t[t >= 20] - 20)))
        y2 += noise2 * 0.85
        sem2 = 0.10 + 0.18 * ((t >= 0) & (t < 22)) + 0.20 * np.exp(-((t - 0.2) / 0.45) ** 2)
        tri1, tri2 = 0.45, 1.55

    else:  # SysC
        y1 = np.zeros_like(t)
        m1 = (t >= 0) & (t < 20)
        y1 += 1.1 * np.exp(-((t - 0.25) / 0.35) ** 2)
        y1[m1] += 0.35 * np.exp(-0.05 * t[m1]) + 0.12
        y1 -= 0.65 * np.exp(-((t - 20.3) / 0.55) ** 2)
        y1 += noise1 * 0.9
        sem1 = 0.10 + 0.16 * m1

        y2 = np.zeros_like(t)
        m2 = t >= 0
        y2 += 1.7 * np.exp(-((t - 0.25) / 0.35) ** 2)
        y2[m2] += 0.55 + 0.85 * np.exp(-0.25 * t[m2]) - 0.20 * (t[m2] / 40.0)
        y2 += noise2 * 0.9
        sem2 = 0.11 + 0.17 * m2
        tri1, tri2 = 1.25, 1.95

    return t, y1, sem1, y2, sem2, tri1, tri2


def _add_dashed_box(fig, x0, y0, w, h, color, title, lw=1.35):
    rect = Rectangle(
        (x0, y0), w, h,
        transform=fig.transFigure,
        fill=False, edgecolor=color, linestyle=(0, (2.6, 2.0)), linewidth=lw, zorder=1
    )
    fig.add_artist(rect)
    fig.text(
        x0 + w / 2.0, y0 + h, f" {title} ",
        ha="center", va="center", fontsize=10.5, fontweight="bold",
        color=color, bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=1.8), zorder=5
    )


def _draw_top_block(fig, box, title, reg_label, n_label, counts, enrich, enrich_sig, reg_idx, colors, rng):
    x0, y0, w, h = box
    reg_col = colors["reg"][reg_idx]
    _add_dashed_box(fig, x0, y0, w, h, reg_col, title, lw=1.35)

    # Panel letter F, G, H and I/J, K/L, M/N
    hm_letter = ["F", "G", "H"][reg_idx]
    tr_letter = ["I", "K", "M"][reg_idx]
    en_letter = ["J", "L", "N"][reg_idx]
    fig.text(x0 + 0.008, y0 + h - 0.022, hm_letter, fontsize=15, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(x0 + 0.008, y0 + 0.264, tr_letter, fontsize=15, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(x0 + w * 0.790, y0 + 0.264, en_letter, fontsize=15, fontweight="bold", va="top", ha="left", color="#111111")

    # Coordinates inside box
    hm_y = y0 + 0.285
    hm_h = 0.212
    tr_y = y0 + 0.048
    tr_h = 0.205
    pw = w * 0.292
    px1 = x0 + w * 0.145
    px2 = x0 + w * 0.486
    strip_x = x0 + w * 0.812
    strip_w = w * 0.036

    # Heatmap data
    s1, s2, bounds, t_hm = _gen_heatmap_data(counts, reg_idx, rng)
    n_total = sum(counts)

    # Condition headers (colored bars above heatmaps)
    hdr_h = 0.019
    for px, lbl, col in [(px1, "扰动 S1", colors["s1"]), (px2, "激励 S2", colors["s2"])]:
        bar = Rectangle((px, hm_y + hm_h + 0.003), pw, hdr_h, transform=fig.transFigure,
                        facecolor=col, edgecolor="none", zorder=3)
        fig.add_artist(bar)
        fig.text(px + pw / 2.0, hm_y + hm_h + 0.003 + hdr_h / 2.0, lbl,
                 ha="center", va="center", fontsize=8.8, fontweight="bold", color="#FFFFFF", zorder=4)

    # Heatmaps
    for idx_m, (px, mat) in enumerate([(px1, s1), (px2, s2)]):
        ax = fig.add_axes([px, hm_y, pw, hm_h])
        ax.imshow(mat, aspect="auto", cmap=colors["hm_cmap"], vmin=-10, vmax=10,
                  extent=[-20, 40, n_total, 0], interpolation="nearest")
        ax.axvline(0, color="#FFFFFF", ls="--", lw=0.85, alpha=0.85)
        for (_, b_end, _) in bounds[:-1]:
            ax.axhline(b_end, color="#FFFFFF", ls="--", lw=0.65, alpha=0.75)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)

    # Colorbar to the left of heatmap 1 (lower portion)
    cb_w = w * 0.022
    cb_h = hm_h * 0.36
    cb_x = x0 + w * 0.072
    cb_y = hm_y + 0.006
    ax_cb = fig.add_axes([cb_x, cb_y, cb_w, cb_h])
    grad = np.linspace(10, -10, 256)[:, None]
    ax_cb.imshow(grad, aspect="auto", cmap=colors["hm_cmap"], extent=[0, 1, -10, 10])
    ax_cb.set_xticks([])
    ax_cb.set_yticks([-10, 10])
    ax_cb.tick_params(axis="y", labelsize=7.2, length=0, pad=1.5)
    for sp in ax_cb.spines.values():
        sp.set_linewidth(0.5)
        sp.set_edgecolor("#444444")
    ax_cb.set_ylabel("Z 分数", fontsize=7.6, labelpad=-2)
    fig.text(x0 + w * 0.068, hm_y + hm_h * 0.72, n_label,
             rotation=90, ha="center", va="center", fontsize=8.3, color="#111111", linespacing=1.15)

    # Cluster vertical strip
    ax_st = fig.add_axes([strip_x, hm_y, strip_w, hm_h])
    ax_st.set_xlim(0, 1)
    ax_st.set_ylim(n_total, 0)
    for b_start, b_end, c_idx in bounds:
        ax_st.add_patch(Rectangle((0, b_start), 1, b_end - b_start,
                                  facecolor=colors["cluster"][c_idx], edgecolor="#222222", lw=0.4))
    ax_st.set_xticks([])
    ax_st.set_yticks([])
    for sp in ax_st.spines.values():
        sp.set_visible(False)
    fig.text(strip_x + strip_w / 2.0, hm_y + hm_h + 0.013, "簇群",
             ha="center", va="center", fontsize=8.8, color="#111111")

    # Cluster number labels 1..7 on right of strip (guaranteed non-overlapping vertical positions)
    raw_ys = [hm_y + hm_h * (1.0 - (b_start + b_end) / (2.0 * n_total)) for b_start, b_end, _ in bounds]
    min_gap = 0.022
    adj_ys = list(raw_ys)
    for i in range(1, len(adj_ys)):
        if adj_ys[i - 1] - adj_ys[i] < min_gap:
            adj_ys[i] = adj_ys[i - 1] - min_gap
    # Clamp bottom and push upward if needed
    if adj_ys[-1] < hm_y + 0.004:
        shift = (hm_y + 0.004) - adj_ys[-1]
        adj_ys = [v + shift for v in adj_ys]
    if adj_ys[0] > hm_y + hm_h - 0.002:
        adj_ys = list(np.linspace(hm_y + hm_h - 0.004, hm_y + 0.006, len(adj_ys)))
    for c_idx, cy in enumerate(adj_ys):
        col_txt = colors["cluster"][c_idx]
        if col_txt.upper() in ("#EBE800", "#F7F418"):
            col_txt = "#C8BD00"
        fig.text(strip_x + strip_w + 0.006, cy, str(c_idx + 1),
                 ha="left", va="center", fontsize=7.8, fontweight="bold", color=col_txt)

    # Line plots (I/K/M)
    t_tr, y1, sem1, y2, sem2, tri1, tri2 = _gen_traces(reg_idx, rng)
    for idx_m, (px, y, sem, col, cond_lbl, tri_y) in enumerate([
        (px1, y1, sem1, colors["s1"], "扰动 S1", tri1),
        (px2, y2, sem2, colors["s2"], "激励 S2", tri2),
    ]):
        ax = fig.add_axes([px, tr_y, pw, tr_h])
        ax.axhline(0, color="#B0B0B0", ls="--", lw=0.8, zorder=1)
        ax.axvline(0, color="#9A9A9A", ls="--", lw=0.85, zorder=1)
        ax.fill_between(t_tr, y - sem, y + sem, color=col, alpha=0.22, lw=0, zorder=2)
        ax.plot(t_tr, y, color=col, lw=0.95, zorder=3)
        ax.plot(-3.2, tri_y, marker=">", color=col, markersize=4.8, zorder=4)
        ax.set_xlim(-20, 40)
        ax.set_ylim(-2, 6)
        ax.set_xticks([-20, 0, 20, 40])
        ax.set_yticks([-2, 0, 2, 4, 6])
        ax.tick_params(axis="both", labelsize=7.6, length=2.8, pad=2.0)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.8)
        ax.spines["bottom"].set_linewidth(0.8)
        ax.text(0.05, 0.90, reg_label, transform=ax.transAxes, fontsize=8.4,
                fontweight="bold", color=reg_col, va="top", ha="left")
        ax.text(0.04, 0.05, cond_lbl, transform=ax.transAxes, fontsize=7.6,
                color=col, va="bottom", ha="left")
        ax.set_xlabel("相对触发时间 (s)", fontsize=7.8, labelpad=2.0)
        if idx_m == 0:
            ax.set_ylabel("平均 Z 分数", fontsize=8.1, labelpad=1.5)

    # Cluster Enrichment horizontal diverging bar chart (J/L/N)
    en_x = x0 + w * 0.824
    en_w = w * 0.122
    en_y = y0 + 0.048
    en_h = 0.148
    ax_en = fig.add_axes([en_x, en_y, en_w, en_h])
    y_pos = np.arange(7)[::-1]
    for c_idx in range(7):
        val = enrich[c_idx]
        sig = enrich_sig[c_idx]
        c_col = colors["cluster"][c_idx]
        alpha = 0.95 if sig else 0.36
        ec = "#222222" if sig else "#888888"
        lw = 0.75 if sig else 0.35
        ax_en.barh(y_pos[c_idx], val, height=0.68, color=c_col, alpha=alpha,
                   edgecolor=ec, linewidth=lw, zorder=3)
    ax_en.axvline(0, color="#666666", lw=0.6, zorder=2)
    ax_en.set_xlim(-105, 105)
    ax_en.set_ylim(-0.6, 6.6)
    ax_en.xaxis.tick_top()
    ax_en.set_xticks([-100, 100])
    ax_en.set_xticklabels(["-100%", "100%"], fontsize=6.6)
    ax_en.tick_params(axis="x", length=2.0, pad=1.0)
    ax_en.set_yticks([])
    ax_en.spines["bottom"].set_visible(False)
    ax_en.spines["left"].set_visible(False)
    ax_en.spines["right"].set_visible(False)
    ax_en.spines["top"].set_linewidth(0.7)
    ax_en.set_title("簇群\n富集度", fontsize=7.6, pad=11, color="#111111", linespacing=1.05)
    for c_idx in range(7):
        col_txt = colors["cluster"][c_idx]
        if col_txt.upper() in ("#EBE800", "#F7F418"):
            col_txt = "#C8BD00"
        ax_en.text(114, y_pos[c_idx], str(c_idx + 1), ha="left", va="center",
                   fontsize=7.3, fontweight="bold", color=col_txt, clip_on=False)


def _draw_panel_o(fig, colors):
    fig.text(0.014, 0.388, "O", fontsize=15, fontweight="bold", va="top", ha="left", color="#111111")
    ax = fig.add_axes([0.044, 0.072, 0.276, 0.192])

    # Data: [S1 phasic, S1 sust, S2 phasic, S2 sust] x [SysA, SysB, SysC]
    means = np.array([
        [5.32, 0.42, 1.12],
        [1.92, 0.96, 0.24],
        [5.12, 1.65, 1.10],
        [0.16, -0.56, 0.62],
    ])
    errs = np.array([
        [0.52, 0.22, 0.34],
        [0.34, 0.24, 0.18],
        [0.58, 0.48, 0.28],
        [0.18, 0.22, 0.22],
    ])
    sigs = [
        ("****", "****"),
        ("*", "****"),
        ("****", "****"),
        ("***", "****"),
    ]

    group_centers = np.array([0.8, 2.35, 4.10, 5.65])
    bar_w = 0.34
    offsets = np.array([-0.37, 0.0, 0.37])
    reg_names = ["A", "B", "C"]

    ax.axhline(0, color="#222222", lw=0.85, zorder=1)
    for g in range(4):
        gx = group_centers[g]
        for r in range(3):
            bx = gx + offsets[r]
            m = means[g, r]
            e = errs[g, r]
            col = colors["reg"][r]
            ax.bar(bx, m, width=bar_w, facecolor="#FFFFFF", edgecolor=col, linewidth=1.35, zorder=2)
            ax.plot([bx, bx], [m - e, m + e], color=col, lw=1.25, zorder=3)
            # Small colored label under axis at y=-1.35
            ax.text(bx, -1.32, reg_names[r], ha="center", va="top", fontsize=7.6,
                    fontweight="bold", color=col, clip_on=False)

        # Significance brackets (A vs B, A vs C) cleanly below subgroup headers
        s_ab, s_ac = sigs[g]
        x_a, x_b, x_c = gx + offsets[0], gx + offsets[1], gx + offsets[2]
        y_l1, y_l2 = 6.28, 7.02
        ax.plot([x_a, x_b], [y_l1, y_l1], color="#222222", lw=0.9, clip_on=False)
        ax.text((x_a + x_b) / 2, y_l1 + 0.04, s_ab, ha="center", va="bottom",
                fontsize=7.8 if "*" in s_ab else 7.0, fontweight="bold", clip_on=False)
        ax.plot([x_a, x_c], [y_l2, y_l2], color="#222222", lw=0.9, clip_on=False)
        ax.text((x_a + x_c) / 2, y_l2 + 0.04, s_ac, ha="center", va="bottom",
                fontsize=7.8 if "*" in s_ac else 7.0, fontweight="bold", clip_on=False)

    ax.set_xlim(0.10, 6.35)
    ax.set_ylim(-1.0, 6.0)
    ax.set_xticks([])
    ax.set_yticks([-1, 0, 1, 2, 3, 4, 5, 6])
    ax.tick_params(axis="y", labelsize=8.0, length=3.0)
    ax.set_ylabel("平均 Z 分数", fontsize=8.8, labelpad=3)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)

    # Top legends: 扰动 S1 / 激励 S2 with dashed horizontal brackets and subgroup subtitles
    sub_labels = ["瞬态响应\n(0–100 ms)", "持续响应\n(100 ms–19 s)", "瞬态响应\n(0–100 ms)", "持续响应\n(100 ms–19 s)"]
    for g, lbl in enumerate(sub_labels):
        xf = 0.044 + 0.276 * (group_centers[g] - 0.10) / (6.35 - 0.10)
        fig.text(xf, 0.348, lbl, ha="center", va="center", fontsize=7.6, color="#111111", linespacing=1.15)

    for (g_l, g_r, lbl, col) in [
        (0, 1, "扰动 S1", colors["s1"]),
        (2, 3, "激励 S2", colors["s2"]),
    ]:
        xl = 0.044 + 0.276 * (group_centers[g_l] - 0.55 - 0.10) / (6.35 - 0.10)
        xr = 0.044 + 0.276 * (group_centers[g_r] + 0.55 - 0.10) / (6.35 - 0.10)
        fig.lines.append(matplotlib.lines.Line2D([xl, xr], [0.376, 0.376], transform=fig.transFigure,
                                                  color=col, ls=(0, (2.2, 1.8)), lw=1.15))
        fig.text((xl + xr) / 2, 0.376, f" {lbl} ", ha="center", va="center", fontsize=8.3,
                 fontweight="bold", color=col, bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=1.2))

    # Mini color key at very bottom of panel O (widely spaced centers, zero overlap)
    fig.text(0.125, 0.018, "A: SysA", ha="center", va="center", fontsize=7.5, fontweight="bold", color=colors["reg"][0])
    fig.text(0.182, 0.018, "B: SysB", ha="center", va="center", fontsize=7.5, fontweight="bold", color=colors["reg"][1])
    fig.text(0.239, 0.018, "C: SysC", ha="center", va="center", fontsize=7.5, fontweight="bold", color=colors["reg"][2])


def _draw_panel_p(fig, colors):
    fig.text(0.328, 0.388, "P", fontsize=15, fontweight="bold", va="top", ha="left", color="#111111")

    # (exc_n, inh_n, none_n, exc_pct, inh_pct, none_pct)
    pie_data = [
        # SysA (n=193)
        [(58, 3, 132, 30, 2, 68), (50, 1, 142, 26, 1, 73), (62, 14, 117, 32, 7, 61), (11, 8, 174, 6, 4, 90)],
        # SysB (n=212)
        [(7, 2, 203, 3, 1, 96), (38, 5, 169, 18, 2, 80), (22, 8, 182, 10, 4, 86), (7, 27, 178, 3, 13, 84)],
        # SysC (n=145)
        [(14, 5, 126, 10, 3, 87), (13, 4, 128, 9, 3, 88), (18, 6, 121, 12, 4, 84), (25, 7, 113, 17, 5, 78)],
    ]

    col_xs = [0.402, 0.491, 0.580, 0.669]
    row_ys = [0.268, 0.166, 0.064]
    pw, ph = 0.062, 0.088  # figure coords box for pie axis

    # Top dashed headers
    sub_labels = ["瞬态响应\n(0–100 ms)", "持续响应\n(100 ms–19 s)", "瞬态响应\n(0–100 ms)", "持续响应\n(100 ms–19 s)"]
    for cx, lbl in zip(col_xs, sub_labels):
        fig.text(cx, 0.348, lbl, ha="center", va="center", fontsize=7.6, color="#111111", linespacing=1.15)
    for (xl, xr, lbl, col) in [
        (col_xs[0] - 0.032, col_xs[1] + 0.032, "扰动 S1", colors["s1"]),
        (col_xs[2] - 0.032, col_xs[3] + 0.032, "激励 S2", colors["s2"]),
    ]:
        fig.lines.append(matplotlib.lines.Line2D([xl, xr], [0.376, 0.376], transform=fig.transFigure,
                                                  color=col, ls=(0, (2.2, 1.8)), lw=1.15))
        fig.text((xl + xr) / 2, 0.376, f" {lbl} ", ha="center", va="center", fontsize=8.3,
                 fontweight="bold", color=col, bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=1.2))

    # Row labels on left (pulled cleanly clear of col 0 significance brackets)
    for r, (ry, rlbl) in enumerate(zip(row_ys, ["SysA", "SysB", "SysC"])):
        col = colors["reg"][r]
        fig.lines.append(matplotlib.lines.Line2D([0.351, 0.351], [ry - 0.034, ry + 0.034],
                                                 transform=fig.transFigure, color=col, ls=(0, (2.0, 1.6)), lw=1.15))
        fig.text(0.348, ry, rlbl, ha="right", va="center", fontsize=8.0, fontweight="bold", color=col)

    # Vertical significance comparisons between rows (ample clearance from neighboring pie labels)
    sig_pairs = {
        (0, 0, 1): ("***", 0.374),
        (0, 1, 2): ("**", 0.374),
        (0, 0, 2): ("***", 0.365),
        (1, 0, 1): ("ns(0.11)", 0.464),
        (1, 1, 2): ("ns(0.11)", 0.464),
        (1, 0, 2): ("**", 0.455),
        (2, 0, 1): ("***", 0.551),
        (2, 1, 2): ("**", 0.551),
        (3, 0, 1): ("***", 0.640),
        (3, 1, 2): ("***", 0.640),
    }
    for (c, r1, r2), (txt, xbar) in sig_pairs.items():
        y1 = row_ys[r1] - 0.004
        y2 = row_ys[r2] + 0.004
        fig.lines.append(matplotlib.lines.Line2D([xbar, xbar], [y1, y2],
                                                 transform=fig.transFigure, color="#222222", lw=0.85))
        fs = 5.6 if "ns" in txt else 7.2
        fig.text(xbar - 0.0025, (y1 + y2) / 2, txt, rotation=90, ha="right", va="center",
                 fontsize=fs, fontweight="bold" if "ns" not in txt else "normal", color="#111111")

    # Draw 12 pies
    for r in range(3):
        for c in range(4):
            exc_n, inh_n, none_n, exc_p, inh_p, none_p = pie_data[r][c]
            ax = fig.add_axes([col_xs[c] - pw / 2, row_ys[r] - ph / 2, pw, ph])
            ax.set_aspect("equal")
            vals = [exc_n, inh_n, none_n]
            cols = [colors["pie_exc"], colors["pie_inh"], colors["pie_none"]]
            start_ang = 55.0
            ax.pie(
                vals, colors=cols, startangle=start_ang, counterclock=True,
                radius=0.80, wedgeprops=dict(edgecolor="#222222", linewidth=0.72)
            )
            ax.set_xlim(-1.42, 1.48)
            ax.set_ylim(-1.10, 1.28)

            # Angles for label placement
            tot = sum(vals)
            ang_none = np.deg2rad(start_ang + 360.0 * (exc_n + inh_n) / tot + 180.0 * none_n / tot)

            # Exc label above
            ax.text(0.14, 0.88, f"{exc_p}% 增强\nn={exc_n}", ha="center", va="bottom",
                    fontsize=5.5, color="#111111", linespacing=1.05)

            # Inh label to right (compact, clear of next column's sig bracket)
            ix = 0.90
            iy = -0.05 if c == 3 else 0.08
            if r == 0 and c == 0:
                iy = -0.22
            elif r == 0 and c == 2:
                iy = -0.10
            elif r == 1 and c == 3:
                iy = 0.24
            ax.text(ix, iy, f"{inh_p}% 抑制\nn={inh_n}", ha="left", va="center",
                    fontsize=5.1, color="#0B5F66" if not os.environ.get("NMA_FIG_PALETTE") else "#222222",
                    linespacing=1.05)

            # None label inside gray slice
            nx = 0.28 * np.cos(ang_none) - 0.05
            ny = 0.28 * np.sin(ang_none) - 0.04
            ax.text(nx, ny, f"{none_p}%\nn={none_n}", ha="center", va="center",
                    fontsize=5.5, color="#333333", linespacing=1.02)
            ax.axis("off")


def _draw_panel_q(fig, colors, rng):
    fig.text(0.715, 0.388, "Q", fontsize=15, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.739, 0.385, "SysA 状态空间轨迹：", fontsize=9.2, fontweight="bold",
             va="top", ha="left", color=colors["reg"][0])

    ax = fig.add_axes([0.708, 0.082, 0.264, 0.300], projection="3d")
    ax.set_facecolor("none")

    # Build smooth 3D PCA trajectories (pre: -20..0, active: 0..20, post: 20..40)
    t_pre = np.linspace(-20, 0, 60)
    t_act = np.linspace(0, 20, 140)
    t_post = np.linspace(20, 40, 80)

    # Origin cloud near (1.5, -0.5, 0.25)
    pre_x1 = 1.5 + rng.normal(0, 0.16, 60).cumsum() * 0.10
    pre_y1 = -0.5 + rng.normal(0, 0.12, 60).cumsum() * 0.08
    pre_z1 = 0.25 + rng.normal(0, 0.05, 60).cumsum() * 0.06
    pre_x1 -= pre_x1[-1] - 1.5
    pre_y1 -= pre_y1[-1] - (-0.5)
    pre_z1 -= pre_z1[-1] - 0.25

    pre_x2 = 1.5 + rng.normal(0, 0.15, 60).cumsum() * 0.09
    pre_y2 = -0.5 + rng.normal(0, 0.11, 60).cumsum() * 0.07
    pre_z2 = 0.25 + rng.normal(0, 0.05, 60).cumsum() * 0.05
    pre_x2 -= pre_x2[-1] - 1.5
    pre_y2 -= pre_y2[-1] - (-0.5)
    pre_z2 -= pre_z2[-1] - 0.25

    # S1 active: dramatic soaring arch to PC3~2.65 then descending to PC1~4.7, PC2~-0.6, PC3~-0.25
    u = np.linspace(0, 1, len(t_act))
    s1_x = 1.5 + 3.1 * u + 1.3 * np.sin(np.pi * u) + 0.05 * np.sin(10 * u)
    s1_y = -0.5 - 0.9 * np.sin(np.pi * u) - 0.15 * u + 0.04 * np.cos(12 * u)
    s1_z = 0.25 + 2.60 * np.sin(np.pi * (u ** 0.72)) - 0.52 * (u ** 1.8) + 0.04 * np.sin(16 * u)

    # S1 post: looping maroon return cluster
    v = np.linspace(0, 1, len(t_post))
    s1p_x = s1_x[-1] + 0.45 * np.sin(3.2 * np.pi * v) + 0.22 * v + rng.normal(0, 0.05, len(v))
    s1p_y = s1_y[-1] - 0.65 * v + 0.35 * np.cos(4.0 * np.pi * v) - 0.35 + rng.normal(0, 0.04, len(v))
    s1p_z = s1_z[-1] + 0.20 * np.sin(5.0 * np.pi * v) - 0.10 * v + rng.normal(0, 0.03, len(v))

    # S2 active: loops out right/back in blue then returns to center-right
    s2_x = 1.5 - 1.15 * np.sin(np.pi * u) + 0.35 * u + 0.05 * np.sin(11 * u)
    s2_y = -0.5 - 0.55 * np.sin(1.4 * np.pi * u) + 0.20 * u + 0.04 * np.cos(9 * u)
    s2_z = 0.25 - 0.48 * np.sin(np.pi * u) - 0.08 * u + 0.03 * np.sin(14 * u)

    # S2 post: drifts smoothly back to origin
    s2p_x = s2_x[-1] + (1.55 - s2_x[-1]) * v + 0.12 * np.sin(3 * np.pi * v)
    s2p_y = s2_y[-1] + (-0.42 - s2_y[-1]) * v + 0.08 * np.cos(3 * np.pi * v)
    s2p_z = s2_z[-1] + (0.28 - s2_z[-1]) * v + 0.04 * np.sin(4 * np.pi * v)

    # Plot baseline dashed clouds
    ax.plot(pre_x1, pre_y1, pre_z1, color="#BBBBBB", ls=":", lw=1.0, zorder=1)
    ax.plot(pre_x2, pre_y2, pre_z2, color="#CCCC99", ls=":", lw=1.0, zorder=1)

    # Gradient 3D lines for S1 & S2
    def _plot_grad_3d(x, y, z, cmap, lw=2.0, z_start=0.0, z_end=1.0):
        pts = np.array([x, y, z]).T.reshape(-1, 1, 3)
        segs = np.concatenate([pts[:-1], pts[1:]], axis=1)
        cols = cmap(np.linspace(z_start, z_end, len(segs)))
        lc = Line3DCollection(segs, colors=cols, linewidths=lw, zorder=3)
        ax.add_collection3d(lc)

    _plot_grad_3d(s1_x, s1_y, s1_z, colors["s1_grad"], lw=2.2, z_start=0.05, z_end=0.80)
    _plot_grad_3d(s1p_x, s1p_y, s1p_z, colors["s1_grad"], lw=1.6, z_start=0.80, z_end=1.0)
    _plot_grad_3d(s2_x, s2_y, s2_z, colors["s2_grad"], lw=2.2, z_start=0.05, z_end=0.80)
    _plot_grad_3d(s2p_x, s2p_y, s2p_z, colors["s2_grad"], lw=1.6, z_start=0.80, z_end=1.0)

    # Key event markers (start circle, onset triangle, end square)
    ax.scatter([pre_x1[0]], [pre_y1[0]], [pre_z1[0]], s=52, facecolors="none",
               edgecolors=colors["s1"], linewidths=1.3, marker="o", zorder=5)
    ax.scatter([pre_x2[0]], [pre_y2[0]], [pre_z2[0]], s=52, facecolors="none",
               edgecolors=colors["s2"], linewidths=1.3, marker="o", zorder=5)
    ax.scatter([s1_x[0]], [s1_y[0]], [s1_z[0]], s=65, facecolors="#FFFFFF",
               edgecolors=colors["s1"], linewidths=1.4, marker="^", zorder=6)
    ax.scatter([s2_x[0]], [s2_y[0]], [s2_z[0]], s=65, facecolors="#FFFFFF",
               edgecolors=colors["s2"], linewidths=1.4, marker="^", zorder=6)
    ax.scatter([s1_x[-1]], [s1_y[-1]], [s1_z[-1]], s=56, facecolors="none",
               edgecolors=colors["s1_grad"](0.95), linewidths=1.4, marker="s", zorder=6)
    ax.scatter([s2_x[-1]], [s2_y[-1]], [s2_z[-1]], s=56, facecolors="none",
               edgecolors=colors["s2_grad"](0.95), linewidths=1.4, marker="s", zorder=6)

    ax.set_xlim(-0.3, 6.3)
    ax.set_ylim(-2.1, 0.25)
    ax.set_zlim(-0.7, 2.75)
    ax.view_init(elev=22, azim=42)
    ax.set_xticks([0, 1, 2, 3, 4, 5, 6])
    ax.set_yticks([-2.0, -1.5, -1.0, -0.5, 0.0])
    ax.set_zticks([-0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 2.5])
    ax.tick_params(axis="x", labelsize=7.0, pad=-2)
    ax.tick_params(axis="y", labelsize=7.0, pad=-2)
    ax.tick_params(axis="z", labelsize=7.0, pad=-1)
    ax.set_xlabel("PC1", fontsize=8.0, labelpad=-3)
    ax.set_ylabel("PC2", fontsize=8.0, labelpad=-3)
    ax.set_zlabel("PC3", fontsize=8.0, labelpad=-2)

    # Clean white panes with subtle gray grid
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.set_pane_color((1.0, 1.0, 1.0, 0.0))
        axis._axinfo["grid"]["color"] = (0.86, 0.86, 0.86, 0.8)
        axis._axinfo["grid"]["linewidth"] = 0.55

    # Top-right inset: Euclidean distance between trajectories
    ax_in = fig.add_axes([0.916, 0.295, 0.072, 0.078])
    td = np.linspace(-20, 40, 220)
    dist = 1.65 + rng.normal(0, 0.18, len(td))
    m_on = (td >= 0) & (td < 20)
    dist[m_on] += 5.4 * np.exp(-0.032 * td[m_on]) + 0.9 * np.exp(-0.35 * td[m_on])
    dist[td >= 20] += 0.35 * np.exp(-0.20 * (td[td >= 20] - 20))
    ax_in.axhline(1.65, color="#AAAAAA", ls="--", lw=0.7)
    ax_in.plot(td, dist, color=colors["dist"], lw=0.85)
    ax_in.set_xlim(-20, 40)
    ax_in.set_ylim(0, 9.2)
    ax_in.set_xticks([0, 20])
    ax_in.set_yticks([0, 2, 4, 6, 8])
    ax_in.tick_params(axis="both", labelsize=6.2, length=2.0, pad=1.2)
    ax_in.spines["top"].set_visible(False)
    ax_in.spines["right"].set_visible(False)
    ax_in.spines["left"].set_linewidth(0.7)
    ax_in.spines["bottom"].set_linewidth(0.7)
    ax_in.set_title("S1 与 S2 距离", fontsize=6.4, color=colors["dist"], pad=2.5)
    ax_in.set_ylabel("欧氏距离", fontsize=6.4, labelpad=1.0)
    ax_in.set_xlabel("相对触发时间 (s)", fontsize=6.2, labelpad=1.0)

    # Bottom gradient timeline legend inside Q
    ax_lg = fig.add_axes([0.720, 0.008, 0.258, 0.068])
    ax_lg.set_xlim(0, 10)
    ax_lg.set_ylim(0, 2.2)
    ax_lg.axis("off")

    for y_row, lbl, col, cmap in [
        (1.65, "扰动 S1", colors["s1"], colors["s1_grad"]),
        (1.05, "激励 S2", colors["s2"], colors["s2_grad"]),
    ]:
        ax_lg.text(1.55, y_row, lbl, ha="right", va="center", fontsize=7.6, fontweight="bold", color=col)
        # Pre dashed segments
        for xs in [2.35, 3.05, 3.75]:
            ax_lg.add_patch(Rectangle((xs, y_row - 0.13), 0.55, 0.26, facecolor="#D6D6D6", edgecolor="#777777", lw=0.45))
        # Active gradient bar
        n_g = 60
        gx = np.linspace(4.45, 7.15, n_g + 1)
        for k in range(n_g):
            ax_lg.add_patch(Rectangle((gx[k], y_row - 0.13), gx[k + 1] - gx[k] + 0.005, 0.26,
                                      facecolor=cmap(k / (n_g - 1)), edgecolor="none"))
        ax_lg.add_patch(Rectangle((4.45, y_row - 0.13), 2.70, 0.26, facecolor="none", edgecolor="#555555", lw=0.45))
        # Post dashed segments
        for xs in [7.30, 8.00, 8.70]:
            ax_lg.add_patch(Rectangle((xs, y_row - 0.13), 0.55, 0.26, facecolor="#D6D6D6", edgecolor="#777777", lw=0.45))
        # Markers: circle, triangle, square
        ax_lg.plot(2.00, y_row, marker="o", markersize=6.8, markerfacecolor="#FFFFFF",
                   markeredgecolor=col, markeredgewidth=1.25, zorder=5)
        ax_lg.plot(4.45, y_row, marker=">", markersize=7.2, markerfacecolor="#FFFFFF",
                   markeredgecolor=col, markeredgewidth=1.25, zorder=5)
        ax_lg.plot(7.15, y_row, marker="s", markersize=6.6, markerfacecolor="#FFFFFF",
                   markeredgecolor=cmap(0.95), markeredgewidth=1.25, zorder=5)

    for tx, tlbl in [
        (2.00, "起点\n(-20 s)"),
        (4.45, "触发\n(0 s)"),
        (7.15, "结束\n(+20 s)"),
        (9.35, "终点\n(+40 s)"),
    ]:
        ax_lg.text(tx, 0.56, tlbl, ha="center", va="top", fontsize=6.4, color="#333333", linespacing=1.08)


def main():
    rng = np.random.default_rng(279)
    colors = _resolve_colors()

    fig = plt.figure(figsize=(17.36, 8.90), facecolor="#FFFFFF")

    # Top three composite subsystem blocks: (F/I/J), (G/K/L), (H/M/N)
    boxes = [
        (0.012, 0.420, 0.326, 0.542),
        (0.351, 0.420, 0.308, 0.542),
        (0.672, 0.420, 0.314, 0.542),
    ]
    titles = [
        "过渡子系统 (SysA)",
        "边缘子系统 (SysB)",
        "核心子系统 (SysC)",
    ]
    reg_labels = ["SysA", "SysB", "SysC"]
    n_labels = ["SysA 节点\n(n=193)", "SysB 节点\n(n=212)", "SysC 节点\n(n=145)"]
    counts_list = [
        [29, 10, 13, 8, 110, 16, 7],    # sum=193
        [9, 4, 34, 11, 134, 16, 4],     # sum=212
        [5, 4, 6, 4, 73, 46, 7],        # sum=145
    ]
    enrich_list = [
        [92, 32, -18, -52, 0, -24, -14],
        [-48, -10, 56, 68, 0, 12, -62],
        [-58, -32, -30, -48, 0, 92, 82],
    ]
    enrich_sig_list = [
        [True, True, False, False, False, False, False],
        [False, False, True, True, False, False, False],
        [False, False, False, False, False, True, True],
    ]

    for i in range(3):
        _draw_top_block(
            fig, boxes[i], titles[i], reg_labels[i], n_labels[i],
            counts_list[i], enrich_list[i], enrich_sig_list[i], i, colors, rng
        )

    # Bottom three panels: O (bars), P (pies), Q (3D PCA trajectories)
    _draw_panel_o(fig, colors)
    _draw_panel_p(fig, colors)
    _draw_panel_q(fig, colors, rng)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
