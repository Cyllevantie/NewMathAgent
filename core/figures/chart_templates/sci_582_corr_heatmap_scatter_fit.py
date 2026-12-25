import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Circle, Rectangle, FancyBboxPatch
from matplotlib.lines import Line2D
import numpy as np
from scipy.stats import pearsonr

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _expand_palette(base_colors, n=26):
    """Expand a discrete palette into n visually distinct hex colors."""
    out = []
    rgb_base = [mcolors.to_rgb(c) for c in base_colors]
    for i in range(n):
        c = rgb_base[i % len(rgb_base)]
        cycle = i // len(rgb_base)
        if cycle == 0:
            out.append(mcolors.to_hex(c))
        elif cycle == 1:
            # lighter tint
            out.append(mcolors.to_hex(tuple(min(1.0, x * 0.65 + 0.35) for x in c)))
        elif cycle == 2:
            # darker shade
            out.append(mcolors.to_hex(tuple(x * 0.68 for x in c)))
        else:
            # blended midtone with next color
            c2 = rgb_base[(i + 1) % len(rgb_base)]
            out.append(mcolors.to_hex(tuple(0.5 * x + 0.5 * y for x, y in zip(c, c2))))
    return out


def _darken_for_text(hex_col):
    """Slightly darken very bright yellow/cyan colors for white-background text."""
    r, g, b = mcolors.to_rgb(hex_col)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    if lum > 0.72:
        f = 0.68
        return (r * f, g * f, b * f)
    return (r, g, b)


def main():
    rng = np.random.default_rng(42)

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )

    # Theme / recolor hooks
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    use_recolor = bool(pal_env or custom_env)

    # Reference 26 cluster colors sampled directly from Panel C strip
    ref_strip_colors = [
        "#FA0DFC", "#F8E316", "#735414", "#1DB7F8", "#FBA604",
        "#044E79", "#F87F75", "#1DFD0E", "#F9162A", "#861564",
        "#A75DD3", "#F4B3B7", "#614A57", "#31930D", "#B6F110",
        "#C1BDDE", "#2B68F8", "#0AE1F3", "#F7621F", "#F702A8",
        "#E2E4A4", "#15FCB8", "#FC7AE0", "#145538", "#A606F0",
        "#D30155",
    ]
    # 27 legend entries (A..Y, MX1, MX2)
    legend_entries = [
        ("A", "基准组 A1", "#8E93A6"),
        ("B", "样本簇 B2", "#9A1C9E"),
        ("C", "样本簇 C3", "#E8CC0A"),
        ("D", "样本簇 D4", "#2B313B"),
        ("E", "初始态 E1", "#20B6E8"),
        ("F", "核心态 F1", "#6D5417"),
        ("G", "稳态群 G1", "#0C4E78"),
        ("H", "稳态群 H2", "#F17F73"),
        ("I", "触发簇 I1", "#1CD112"),
        ("J", "耦合簇 J1", "#E61B2E"),
        ("K", "支撑簇 K1", "#5E4858"),
        ("L", "边界簇 L1", "#A85BD4"),
        ("M", "过渡态 M1", "#DFB5B9"),
        ("N", "响应簇 N1", "#A7E012"),
        ("O", "通用簇 O1", "#BFC3D9"),
        ("P", "信号簇 P1", "#2B68F8"),
        ("Q", "信号簇 Q2", "#0FC9DB"),
        ("R", "信号簇 R3", "#F25D24"),
        ("S", "高频簇 S1", "#EB08A0"),
        ("T", "衍生簇 T1", "#C6C97A"),
        ("U", "衍生簇 U2", "#14CE96"),
        ("V", "衍生簇 V3", "#E66AC8"),
        ("W", "锚点群 W1", "#18593B"),
        ("X", "归档样 X1", "#9C0DE0"),
        ("Y", "归档样 Y2", "#C40A56"),
        ("MX1", "混合-1 (D, C, B)", "#357B32"),
        ("MX2", "混合-2 (D, C, B, S)", "#2F9621"),
    ]

    if use_recolor:
        auto_pal = get_palette("auto")
        cluster_colors = _expand_palette(auto_pal, len(ref_strip_colors))
        plat_colors = [auto_pal[0], auto_pal[1 % len(auto_pal)]]
        rep_colors = [auto_pal[2 % len(auto_pal)], auto_pal[3 % len(auto_pal)]]
        sub_colors = [auto_pal[4 % len(auto_pal)], auto_pal[5 % len(auto_pal)]]
        venn_c1, venn_c2 = auto_pal[0], auto_pal[1 % len(auto_pal)]
        bar_color = auto_pal[0]
        bar_color2 = auto_pal[1 % len(auto_pal)]
        uniq_yes_color = auto_pal[0]
        uniq_no_color = "#C8CCD2"
        # Update legend colors too
        leg_cols_ext = _expand_palette(auto_pal, len(legend_entries))
        legend_entries = [
            (k, name, leg_cols_ext[i]) for i, (k, name, _) in enumerate(legend_entries)
        ]
    else:
        cluster_colors = ref_strip_colors
        plat_colors = ["#3880B5", "#4DAF4A"]       # 平台-C blue, 平台-X green
        rep_colors = ["#1E6699", "#3AA65B"]        # replicate track
        sub_colors = ["#8F22AA", "#3E9B47"]        # sub-platform track
        venn_c1, venn_c2 = "#6FD95E", "#C6D9EA"    # Venn left green, right soft blue
        bar_color = "#595959"
        bar_color2 = "#595959"
        uniq_yes_color = "#9E1B1B"
        uniq_no_color = "#C9C9C9"

    if cmap_env:
        hm_cmap = plt.get_cmap(cmap_env)
        g_cmap = plt.get_cmap(cmap_env)
    else:
        hm_cmap = mcolors.LinearSegmentedColormap.from_list(
            "cell_cor",
            ["#4575B4", "#74ADD1", "#B8D6E8", "#EAE5D0", "#FDD984", "#F46D43", "#D73027"],
            N=256,
        )
        g_cmap = plt.get_cmap("viridis")

    # Exact reference aspect ratio: 2854 x 4151 -> 0.6875
    fig = plt.figure(figsize=(10.5, 15.27), facecolor="#FFFFFF")

    def panel_label(x, y, text):
        fig.text(x, y, text, fontsize=14.5, fontweight="bold", ha="left", va="top", color="#111111")

    # =========================================================================
    # PANEL A: 4 slide layouts + desensitized cluster legend
    # =========================================================================
    panel_label(0.015, 0.988, "A")

    slides_c = [
        ("阵列-C 批次1", [0.042, 0.855, 0.088, 0.120], [
            ["A", "G", "M", "S"],
            ["B", "H", "N", "T"],
            ["C", "I", "O", "U"],
            ["D", "J", "P", "V"],
            ["E", "K", "Q", "W"],
            ["F", "L", "R", "MX1"],
        ]),
        ("阵列-C 批次2", [0.150, 0.855, 0.088, 0.120], [
            ["A", "G", "M", "S"],
            ["B", "H", "N", "T"],
            ["C", "I", "O", "U"],
            ["D", "J", "P", "V"],
            ["E", "K", "Q", "X"],
            ["F", "L", "R", "Y"],
        ]),
    ]
    slides_x = [
        ("阵列-X 批次1", [0.042, 0.720, 0.088, 0.120], [
            ["A", "H", "O"],
            ["B", "I", "P"],
            ["C", "J", "S"],
            ["D", "K", "MX2"],
            ["E", "L", "T"],
            ["F", "M", "U"],
            ["G", "N", "V"],
        ]),
        ("阵列-X 批次2", [0.150, 0.720, 0.088, 0.120], [
            ["A", "H", "O"],
            ["B", "I", "P"],
            ["C", "J", "S"],
            ["D", "K", "MX2"],
            ["E", "L", "T"],
            ["F", "M", "U"],
            ["G", "N", "V"],
        ]),
    ]

    for title, rect, grid in slides_c:
        ax = fig.add_axes(rect)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_linewidth(1.4)
            sp.set_edgecolor("#111111")
        ax.text(0.5, 0.89, title, ha="center", va="center", fontsize=8.0, color="#111111")
        # Inner green ROI box
        ax.add_patch(Rectangle((0.15, 0.12), 0.70, 0.56, fill=False, ec="#5AA85A", lw=0.8))
        nrows, ncols = len(grid), len(grid[0])
        from matplotlib.patches import Ellipse
        rx = 0.074
        ry = rx * (rect[2] * 10.5) / (rect[3] * 15.27)
        for r in range(nrows):
            for c in range(ncols):
                cx = 0.255 + c * (0.49 / (ncols - 1))
                cy = 0.61 - r * (0.42 / (nrows - 1))
                lbl = grid[r][c]
                ax.add_patch(Ellipse((cx, cy), rx * 2, ry * 2, fc="#EEF2F5", ec="#2A2A2A", lw=0.55))
                fs = 4.0 if len(lbl) > 2 else 5.5
                ax.text(cx, cy, lbl, ha="center", va="center", fontsize=fs, color="#111111")

    for title, rect, grid in slides_x:
        ax = fig.add_axes(rect)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_linewidth(1.4)
            sp.set_edgecolor("#111111")
        ax.text(0.5, 0.11, title, ha="center", va="center", fontsize=8.0, color="#111111")
        ax.add_patch(Rectangle((0.20, 0.23), 0.60, 0.63, fill=False, ec="#5AA85A", lw=0.8))
        nrows, ncols = len(grid), len(grid[0])
        from matplotlib.patches import Ellipse
        rx = 0.076
        ry = rx * (rect[2] * 10.5) / (rect[3] * 15.27)
        for r in range(nrows):
            for c in range(ncols):
                cx = 0.31 + c * (0.38 / (ncols - 1))
                cy = 0.79 - r * (0.49 / (nrows - 1))
                lbl = grid[r][c]
                ax.add_patch(Ellipse((cx, cy), rx * 2, ry * 2, fc="#EEF2F5", ec="#2A2A2A", lw=0.55))
                fs = 3.9 if len(lbl) > 2 else 5.5
                ax.text(cx, cy, lbl, ha="center", va="center", fontsize=fs, color="#111111")

    # Legend list next to slides
    ax_leg = fig.add_axes([0.258, 0.718, 0.190, 0.260])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")
    ax_leg.text(0.02, 0.968, "样本簇群编号", fontsize=8.8, fontweight="bold", ha="left", va="center", color="#111111")
    ax_leg.plot([0.02, 0.54], [0.946, 0.946], color="#111111", lw=0.9)
    y_positions = np.linspace(0.916, 0.028, len(legend_entries))
    for (code, name, col), yy in zip(legend_entries, y_positions):
        ax_leg.text(0.02, yy, f"{code} = ", fontsize=6.4, fontweight="bold", ha="left", va="center", color="#1A1A1A")
        x_off = 0.175 if len(code) > 1 else 0.125
        ax_leg.text(x_off, yy, name, fontsize=6.4, ha="left", va="center", color=_darken_for_text(col))

    # =========================================================================
    # PANEL B: 2x3 scatter correlation grid
    # =========================================================================
    panel_label(0.455, 0.988, "B")

    b_cols = [
        ("总计数量", (250, 2200), [500, 1000, 1500, 2000], (750, 2200), [800, 1200, 1600, 2000]),
        ("特征维度", (150, 1280), [300, 600, 900, 1200], (480, 1040), [600, 800, 1000]),
        ("单元面积 (μm²)", (145, 290), [150, 200, 250], (55, 255), [100, 150, 200, 250]),
    ]
    b_stats = [
        [("0.96", "3.8e-12"), ("0.95", "2.1e-11"), ("0.98", "<2.2e-16")],
        [("0.93", "1e-09"),   ("0.94", "3.5e-10"), ("0.94", "5.2e-10")],
    ]
    b_noise = [[0.065, 0.072, 0.048], [0.088, 0.082, 0.085]]
    b_lefts = [0.508, 0.674, 0.840]
    b_bottoms = [0.858, 0.728]
    b_w, b_h = 0.128, 0.095
    n_pts = 21
    dot_cols = cluster_colors[:n_pts]

    for row in range(2):
        for col in range(3):
            ax = fig.add_axes([b_lefts[col], b_bottoms[row], b_w, b_h])
            title, xlim0, ticks0, xlim1, ticks1 = b_cols[col]
            lim = xlim0 if row == 0 else xlim1
            tks = ticks0 if row == 0 else ticks1

            span = lim[1] - lim[0]
            x = np.linspace(lim[0] + 0.08 * span, lim[1] - 0.06 * span, n_pts)
            x += rng.normal(0, 0.025 * span, n_pts)
            x = np.clip(x, lim[0] + 0.04 * span, lim[1] - 0.04 * span)
            y = x + rng.normal(0, b_noise[row][col] * span, n_pts)
            y = np.clip(y, lim[0] + 0.03 * span, lim[1] - 0.03 * span)

            # Linear regression + 95% CI band
            p_fit = np.polyfit(x, y, 1)
            xg = np.linspace(x.min(), x.max(), 80)
            yg = np.polyval(p_fit, xg)
            resid = y - np.polyval(p_fit, x)
            s_err = np.sqrt(np.sum(resid ** 2) / (n_pts - 2))
            x_mean = x.mean()
            se_line = s_err * np.sqrt(1.0 / n_pts + (xg - x_mean) ** 2 / np.sum((x - x_mean) ** 2))
            ci = 2.09 * se_line

            ax.fill_between(xg, yg - ci, yg + ci, color="#C8C8C8", alpha=0.65, lw=0, zorder=1)
            ax.plot(xg, yg, color="#111111", lw=1.4, zorder=2)
            ax.scatter(x, y, s=22, c=dot_cols, edgecolors="none", zorder=3, alpha=0.95)

            r_str, p_str = b_stats[row][col]
            p_disp = f"p {p_str}" if p_str.startswith("<") else f"p = {p_str}"
            ax.text(0.05, 0.92, f"R = {r_str}, {p_disp}", transform=ax.transAxes,
                    fontsize=6.5, ha="left", va="top", color="#111111")

            ax.set_xticks(tks)
            ax.set_yticks(tks)
            ax.tick_params(labelsize=6.2, length=2.2, pad=2)
            ax.set_xlim(lim[0], lim[1])
            ax.set_ylim(lim[0], lim[1])
            ax.spines["top"].set_linewidth(0.75)
            ax.spines["right"].set_linewidth(0.75)
            ax.spines["left"].set_linewidth(0.75)
            ax.spines["bottom"].set_linewidth(0.75)
            ax.spines["top"].set_color("#333333")
            ax.spines["right"].set_color("#333333")
            ax.spines["left"].set_color("#333333")
            ax.spines["bottom"].set_color("#333333")

            if row == 0:
                ax.set_title(title, fontsize=10.0, pad=7, color="#111111")
            if col == 0:
                ylab = "平台-C 重复2" if row == 0 else "平台-X 重复2"
                ax.set_ylabel(ylab, fontsize=8.4, labelpad=4, color="#111111")

    fig.text(0.744, 0.832, "平台-C 重复1", ha="center", va="top", fontsize=8.4, color="#111111")
    fig.text(0.744, 0.703, "平台-X 重复1", ha="center", va="top", fontsize=8.4, color="#111111")

    # =========================================================================
    # PANEL C: 86x86 block-structured correlation heatmap
    # =========================================================================
    panel_label(0.015, 0.688, "C")

    block_sizes = [4] * 12 + [1, 2] + [4] * 3 + [2, 2] + [4] * 4 + [1, 1, 1]
    n_blk = len(block_sizes)
    n_tot = sum(block_sizes)  # 86

    # Build realistic symmetric correlation matrix matching visual block structure
    block_starts = np.cumsum([0] + block_sizes[:-1])
    block_base = np.full((n_blk, n_blk), 0.30)
    # Slightly varied cool-to-warm background across blocks
    bg_noise = rng.normal(0, 0.11, (n_blk, n_blk))
    bg_noise = 0.5 * (bg_noise + bg_noise.T)
    block_base = np.clip(block_base + bg_noise, 0.08, 0.58)
    # Strong correlated cluster families visible in reference
    strong_pairs = [
        (0, 13, 0.64), (0, 19, 0.66),
        (5, 6, 0.74), (5, 7, 0.72), (6, 7, 0.76), (5, 19, 0.65),
        (8, 9, 0.72), (9, 10, 0.68), (8, 10, 0.65),
        (1, 10, 0.66), (2, 10, 0.62), (4, 19, 0.68),
        (12, 13, 0.74), (13, 19, 0.76), (12, 19, 0.68),
        (14, 15, 0.70), (14, 21, 0.66),
        (16, 17, 0.80), (16, 18, 0.78), (17, 18, 0.82),
        (20, 21, 0.78), (20, 22, 0.76), (21, 22, 0.80),
        (3, 15, 0.60), (4, 20, 0.62), (4, 21, 0.60),
    ]
    for i, j, val in strong_pairs:
        block_base[i, j] = val
        block_base[j, i] = val
    # Some cooler blocks (deep blue bands)
    for idx in [11, 23, 24, 25]:
        block_base[idx, :] = np.clip(block_base[idx, :] - 0.12, 0.04, 0.52)
        block_base[:, idx] = block_base[idx, :]
    np.fill_diagonal(block_base, 0.90)

    # Expand to 86x86 with subtle within-block variation + exact diagonal 1.0
    mat = np.zeros((n_tot, n_tot))
    row_blk = np.zeros(n_tot, dtype=int)
    row_sub = np.zeros(n_tot, dtype=int)
    row_rep = np.zeros(n_tot, dtype=int)
    for b, sz in enumerate(block_sizes):
        s = block_starts[b]
        row_blk[s:s + sz] = b
        for k in range(sz):
            row_sub[s + k] = 0 if k < max(1, sz // 2) else 1
            row_rep[s + k] = k % 2
    for i in range(n_tot):
        for j in range(i, n_tot):
            bi, bj = row_blk[i], row_blk[j]
            v = block_base[bi, bj] + rng.normal(0, 0.045)
            # Same-platform slightly higher within block
            if bi == bj and row_sub[i] == row_sub[j]:
                v += 0.04
            v = float(np.clip(v, 0.02, 0.98))
            mat[i, j] = v
            mat[j, i] = v
    np.fill_diagonal(mat, 1.0)

    # Map matrix into coordinates with small white gaps between blocks
    gap = 0.72
    coords = []
    cur = 0.0
    for b, sz in enumerate(block_sizes):
        for k in range(sz):
            coords.append(cur)
            cur += 1.0
        if b < n_blk - 1:
            cur += gap
    tot_len = cur

    ax_hm = fig.add_axes([0.068, 0.312, 0.525, 0.340])
    ax_hm.set_xlim(-0.08, tot_len + 0.08)
    ax_hm.set_ylim(tot_len + 0.08, -0.08)
    ax_hm.axis("off")

    # Fast image rendering using an RGBA array with white gaps between blocks
    # Use small grid per cell so white cell borders are super crisp at 240 dpi
    px_cell = 9
    res_pos = []
    cur_p = 0
    for b, sz in enumerate(block_sizes):
        for k in range(sz):
            res_pos.append(cur_p)
            cur_p += px_cell + 1
        if b < n_blk - 1:
            cur_p += 4
    img_sz = cur_p - 1
    rgba = np.ones((img_sz, img_sz, 4), dtype=float)
    lut = hm_cmap(np.clip(mat, 0.0, 1.0))
    for i in range(n_tot):
        yi = res_pos[i]
        for j in range(n_tot):
            xj = res_pos[j]
            rgba[yi:yi + px_cell, xj:xj + px_cell] = lut[i, j]
    ax_hm.imshow(rgba, extent=[0, tot_len, tot_len, 0], interpolation="nearest", aspect="auto")

    # Top annotation strip (3 rows: cluster color, sub-platform, replicate)
    ax_top = fig.add_axes([0.068, 0.654, 0.525, 0.024])
    ax_top.set_xlim(0, tot_len)
    ax_top.set_ylim(0, 3.35)
    ax_top.axis("off")
    for b, sz in enumerate(block_sizes):
        s = block_starts[b]
        x0 = coords[s]
        x1 = coords[s + sz - 1] + 1.0
        ax_top.add_patch(Rectangle((x0, 2.28), x1 - x0, 0.96, fc=cluster_colors[b], ec="none"))
        for k in range(sz):
            cx = coords[s + k]
            ax_top.add_patch(Rectangle((cx, 1.18), 0.90, 0.88, fc=sub_colors[row_sub[s + k]], ec="none"))
            ax_top.add_patch(Rectangle((cx, 0.12), 0.90, 0.88, fc=rep_colors[row_rep[s + k]], ec="none"))

    # Left annotation strip (3 cols: cluster color, sub-platform, replicate)
    ax_left = fig.add_axes([0.032, 0.312, 0.033, 0.340])
    ax_left.set_xlim(0, 3.35)
    ax_left.set_ylim(tot_len, 0)
    ax_left.axis("off")
    for b, sz in enumerate(block_sizes):
        s = block_starts[b]
        y0 = coords[s]
        y1 = coords[s + sz - 1] + 1.0
        ax_left.add_patch(Rectangle((0.08, y0), 0.96, y1 - y0, fc=cluster_colors[b], ec="none"))
        for k in range(sz):
            cy = coords[s + k]
            ax_left.add_patch(Rectangle((1.22, cy), 0.88, 0.90, fc=sub_colors[row_sub[s + k]], ec="none"))
            ax_left.add_patch(Rectangle((2.28, cy), 0.88, 0.90, fc=rep_colors[row_rep[s + k]], ec="none"))

    # Compact legend next to top annotation bar
    ax_tleg = fig.add_axes([0.598, 0.651, 0.068, 0.030])
    ax_tleg.set_xlim(0, 1)
    ax_tleg.set_ylim(0, 1)
    ax_tleg.axis("off")
    ax_tleg.add_patch(Rectangle((0.02, 0.56), 0.05, 0.32, fc=sub_colors[0], ec="none"))
    ax_tleg.add_patch(Rectangle((0.10, 0.56), 0.05, 0.32, fc=sub_colors[1], ec="none"))
    ax_tleg.text(0.20, 0.72, "子平台", fontsize=6.4, va="center", ha="left", color="#111111")
    ax_tleg.add_patch(Rectangle((0.02, 0.12), 0.05, 0.32, fc=rep_colors[0], ec="none"))
    ax_tleg.add_patch(Rectangle((0.10, 0.12), 0.05, 0.32, fc=rep_colors[1], ec="none"))
    ax_tleg.text(0.20, 0.28, "重复批次", fontsize=6.4, va="center", ha="left", color="#111111")

    # Colorbar for heatmap C
    ax_cb = fig.add_axes([0.602, 0.430, 0.014, 0.150])
    sm_hm = plt.cm.ScalarMappable(cmap=hm_cmap, norm=mcolors.Normalize(0, 1))
    cb = fig.colorbar(sm_hm, cax=ax_cb)
    cb.outline.set_visible(False)
    cb.set_ticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    cb.set_ticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1"])
    cb.ax.tick_params(labelsize=7.5, length=2.2, color="#FFFFFF", pad=3)

    # =========================================================================
    # PANEL D: Venn diagram
    # =========================================================================
    panel_label(0.678, 0.688, "D")

    ax_v = fig.add_axes([0.675, 0.548, 0.285, 0.122])
    ax_v.set_xlim(-1.42, 1.50)
    ax_v.set_ylim(-0.92, 1.05)
    ax_v.set_aspect("equal")
    ax_v.axis("off")

    c_left = Circle((-0.46, 0.0), 0.78, fc=venn_c1, ec="none", alpha=0.80)
    c_right = Circle((0.46, 0.0), 0.78, fc=venn_c2, ec="none", alpha=0.72)
    ax_v.add_patch(c_left)
    ax_v.add_patch(c_right)

    ax_v.text(-0.56, 0.89, "平台-X", ha="center", va="bottom", fontsize=11.0, color="#111111")
    ax_v.text(0.56, 0.89, "平台-C", ha="center", va="bottom", fontsize=11.0, color="#111111")
    ax_v.text(-0.68, 0.02, "2449\n(28.4%)", ha="center", va="center", fontsize=8.8, color="#111111", linespacing=1.25)
    ax_v.text(0.0, 0.02, "2552\n(29.6%)", ha="center", va="center", fontsize=8.8, color="#111111", linespacing=1.25)
    ax_v.text(0.68, 0.02, "3623\n(42.0%)", ha="center", va="center", fontsize=8.8, color="#111111", linespacing=1.25)

    # =========================================================================
    # PANEL E: 3x2 PCA / HARMONY scatter embeddings
    # =========================================================================
    panel_label(0.678, 0.542, "E")

    n_e = 4800
    # Generate 24 cluster centers arranged in a dense organic kidney-bean cloud
    k_e = 24
    ang = np.linspace(0, 2 * np.pi, k_e, endpoint=False)
    rad = 2.6 + 2.2 * rng.random(k_e)
    cx_h = rad * np.cos(ang) * 1.15 + rng.normal(0, 0.9, k_e)
    cy_h = rad * np.sin(ang) * 1.25 + rng.normal(0, 0.9, k_e)
    e_cid = rng.integers(0, k_e, size=n_e)
    e_plat = rng.integers(0, 2, size=n_e)  # 0=C, 1=X

    # Harmony coordinates: well-mixed platforms, preserved clusters
    hx = cx_h[e_cid] + rng.normal(0, 1.35, n_e)
    hy = cy_h[e_cid] + rng.normal(0, 1.35, n_e)
    hx = np.clip(hx, -9.8, 9.8)
    hy = np.clip(hy, -9.8, 9.8)

    # PCA coordinates: shifted bimodal platform separation (left blue, right green)
    px = hx * 0.65 + np.where(e_plat == 0, -2.8, 3.0) + rng.normal(0, 0.75, n_e)
    py = hy * 0.72 + np.where(e_plat == 0, 0.9, -0.6) + rng.normal(0, 0.75, n_e)
    px = np.clip(px, -9.8, 9.8)
    py = np.clip(py, -9.8, 9.8)

    # Unique across replicates mask (~6% concentrated mostly on outer rim)
    dist_p = np.hypot(px + 2.2, py - 2.2)
    uniq_prob = np.clip(0.025 + 0.14 * np.exp(-(dist_p / 4.2) ** 2), 0.015, 0.18)
    is_uniq = rng.random(n_e) < uniq_prob

    e_lefts = [0.715, 0.858]
    e_bottoms = [0.464, 0.391, 0.318]
    e_w, e_h = 0.098, 0.063

    e_cluster_cols = [cluster_colors[i % len(cluster_colors)] for i in e_cid]
    e_plat_cols = [plat_colors[p] for p in e_plat]
    # Shuffle draw order for top & bottom rows so colors blend realistically
    perm = rng.permutation(n_e)

    for row in range(3):
        for col in range(2):
            ax = fig.add_axes([e_lefts[col], e_bottoms[row], e_w, e_h])
            ex = px if col == 0 else hx
            ey = py if col == 0 else hy

            if row == 0:
                ax.scatter(ex[perm], ey[perm], s=0.9, c=np.array(e_plat_cols)[perm],
                           alpha=0.58, edgecolors="none", rasterized=True)
            elif row == 1:
                no_idx = np.where(~is_uniq)[0]
                yes_idx = np.where(is_uniq)[0]
                ax.scatter(ex[no_idx], ey[no_idx], s=0.85, c=uniq_no_color,
                           alpha=0.65, edgecolors="none", rasterized=True)
                ax.scatter(ex[yes_idx], ey[yes_idx], s=1.1, c=uniq_yes_color,
                           alpha=0.85, edgecolors="none", rasterized=True)
            else:
                ax.scatter(ex[perm], ey[perm], s=0.9, c=np.array(e_cluster_cols)[perm],
                           alpha=0.62, edgecolors="none", rasterized=True)

            ax.set_xlim(-11.5, 11.5)
            ax.set_ylim(-11.5, 11.5)
            ax.set_xticks([-10, -5, 0, 5, 10])
            ax.set_yticks([-10, -5, 0, 5, 10])
            ax.tick_params(labelsize=6.0, length=2.0, pad=1.8)
            for sp in ax.spines.values():
                sp.set_linewidth(0.75)
                sp.set_color("#333333")

            if row == 2:
                ax.set_xlabel("PC1" if col == 0 else "协调-1", fontsize=8.8, labelpad=2.5, color="#111111")
            if row == 1:
                ax.set_ylabel("PC2" if col == 0 else "协调-2", fontsize=8.8, labelpad=2.5, color="#111111")

            if row == 1 and col == 1:
                handles = [
                    Line2D([0], [0], marker="o", color="w", label="是",
                           markerfacecolor=uniq_yes_color, markersize=4.5),
                    Line2D([0], [0], marker="o", color="w", label="否",
                           markerfacecolor=uniq_no_color, markersize=4.5),
                ]
                leg = ax.legend(
                    handles=handles, title="跨批次\n唯一",
                    loc="center left", bbox_to_anchor=(1.04, 0.5),
                    frameon=False, fontsize=6.4, title_fontsize=6.8,
                    handletextpad=0.35, labelspacing=0.35,
                )
                leg.get_title().set_multialignment("center")

    # =========================================================================
    # PANEL F: Dual bar charts (Platform & Replicate mixing score)
    # =========================================================================
    panel_label(0.015, 0.285, "F")

    f_specs = [
        ("平台维度", [0.056, 0.088, 0.045, 0.168], [1.05, 1.88], [0.0, 1.0, 1.9], 2.0),
        ("批次维度", [0.138, 0.088, 0.045, 0.168], [1.85, 3.28], [0.0, 1.5, 3.3], 3.45),
    ]
    for idx_f, (title, rect, vals, ytks, ylim_top) in enumerate(f_specs):
        ax = fig.add_axes(rect)
        cols = [bar_color, bar_color2]
        ax.bar([0, 1], vals, width=0.72, color=cols, edgecolor="none")
        ax.set_title(title, fontsize=8.4, pad=5, color="#111111")
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["PCA", "协调"], rotation=50, ha="right", fontsize=7.6, color="#111111")
        ax.set_yticks(ytks)
        ax.set_yticklabels([f"{v:.1f}" for v in ytks], fontsize=6.8, color="#111111")
        ax.set_ylim(0, ylim_top)
        ax.set_xlim(-0.55, 1.55)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.75)
        ax.spines["bottom"].set_linewidth(0.75)
        ax.tick_params(length=2.2, pad=2)
        if idx_f == 0:
            ax.set_ylabel("混合度评分", fontsize=8.8, labelpad=4, color="#111111")

    # =========================================================================
    # PANEL G: Spatial 3x7 circular grid maps with continuous colorbar
    # =========================================================================
    panel_label(0.228, 0.285, "G")

    # Horizontal colorbar centered above both frames
    ax_gcb = fig.add_axes([0.335, 0.262, 0.135, 0.009])
    sm_g = plt.cm.ScalarMappable(cmap=g_cmap, norm=mcolors.Normalize(0.0, 0.6))
    gcb = fig.colorbar(sm_g, cax=ax_gcb, orientation="horizontal")
    gcb.outline.set_visible(False)
    gcb.set_ticks([0.0, 0.2, 0.4, 0.6])
    gcb.set_ticklabels(["0.0", "0.2", "0.4", "0.6"])
    gcb.ax.invert_xaxis()
    gcb.ax.tick_params(labelsize=6.5, length=0, pad=2)
    gcb.ax.xaxis.tick_top()
    fig.text(0.402, 0.287, "特征通路激活评分", ha="center", va="bottom", fontsize=7.6, color="#111111")

    # Mean activation scores per spot (3 cols x 7 rows): top-left strongly activated (~0.42)
    spot_means_1 = np.array([
        [0.42, 0.07, 0.06],
        [0.09, 0.05, 0.06],
        [0.04, 0.05, 0.05],
        [0.04, 0.02, 0.04],
        [0.04, 0.03, 0.05],
        [0.04, 0.05, 0.05],
        [0.06, 0.05, 0.07],
    ])
    spot_means_2 = np.clip(spot_means_1 + rng.normal(0, 0.015, spot_means_1.shape), 0.02, 0.44)
    spot_means_2[0, 0] = 0.41
    # Sparse density factor for middle-right spot (row 3, col 1) matching visual look
    spot_density = np.ones((7, 3))
    spot_density[3, 1] = 0.30
    spot_density[4, 1] = 0.45
    spot_density[5, 0] = 0.55

    g_frames = [
        ("平台-X 重复1", [0.258, 0.052, 0.138, 0.188], spot_means_1),
        ("平台-X 重复2", [0.408, 0.052, 0.138, 0.188], spot_means_2),
    ]
    for title, rect, means in g_frames:
        ax = fig.add_axes(rect)
        ax.set_xlim(0, 3.32)
        ax.set_ylim(7.32, 0)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_linewidth(0.85)
            sp.set_color("#222222")
        ax.set_title(title, fontsize=9.0, pad=5, color="#111111")

        for r in range(7):
            for c in range(3):
                cx = 0.61 + c * 1.05
                cy = 0.60 + r * 1.01
                n_dot = int(680 * spot_density[r, c])
                rr = 0.43 * np.sqrt(rng.random(n_dot))
                th = 2 * np.pi * rng.random(n_dot)
                xd = cx + rr * np.cos(th)
                yd = cy + rr * np.sin(th)
                vals = np.clip(means[r, c] + rng.normal(0, 0.055, n_dot), 0.0, 0.6)
                ax.scatter(xd, yd, s=0.95, c=vals, cmap=g_cmap, vmin=0.0, vmax=0.6,
                           edgecolors="none", alpha=0.90, rasterized=True)

    # =========================================================================
    # PANEL H: Bubble scatter with rounded non-overlapping callout boxes
    # =========================================================================
    panel_label(0.588, 0.285, "H")

    ax_h = fig.add_axes([0.652, 0.045, 0.328, 0.195])
    ax_h.grid(True, color="#E4E4E4", lw=0.6, zorder=0)
    ax_h.set_axisbelow(True)

    # (x, y, size_val, color_idx, label, dx, dy, ha)
    h_data = [
        (0.062, 0.129, 0.21, 8,  "耦合簇 J1",    -0.002, -0.004, "center"),
        (0.116, 0.115, 0.22, 6,  "稳态群 H2",    -0.003,  0.004, "center"),
        (0.095, 0.107, 0.23, 10, "边界簇 L1",    -0.006,  0.004, "center"),
        (0.101, 0.104, 0.19, 9,  "支撑簇 K1",     0.005, -0.005, "center"),
        (0.065, 0.104, 0.24, 19, "样本簇 B2",     0.002,  0.005, "center"),
        (0.066, 0.096, 0.16, 13, "混合-1",       -0.004,  0.004, "center"),
        (0.075, 0.094, 0.14, 20, "衍生簇 T1",     0.007, -0.003, "left"),
        (0.041, 0.089, 0.15, 14, "通用簇 O1",    -0.006,  0.003, "center"),
        (0.069, 0.084, 0.17, 4,  "样本簇 C3",     0.005,  0.003, "center"),
        (0.050, 0.086, 0.22, 2,  "样本簇 D4",     0.002,  0.004, "center"),
        (0.050, 0.084, 0.18, 12, "过渡态 M1",    -0.007, -0.001, "center"),
        (0.052, 0.081, 0.16, 17, "信号簇 Q2",     0.007, -0.002, "left"),
        (0.111, 0.085, 0.17, 22, "衍生簇 V3",    -0.002, -0.005, "center"),
        (0.045, 0.078, 0.19, 7,  "触发簇 I1",    -0.005,  0.003, "center"),
        (0.051, 0.075, 0.15, 13, "混合-2",        0.011,  0.001, "left"),
        (0.046, 0.074, 0.17, 1,  "高频簇 S1",    -0.005,  0.000, "right"),
        (0.031, 0.071, 0.16, 14, "响应簇 N1",     0.000,  0.004, "center"),
        (0.036, 0.070, 0.18, 5,  "稳态群 G1",     0.008, -0.001, "left"),
        (0.056, 0.069, 0.14, 3,  "初始态 E1",     0.006, -0.003, "left"),
        (0.032, 0.067, 0.14, 16, "信号簇 P1",    -0.001, -0.004, "center"),
        (0.095, 0.063, 0.13, 21, "衍生簇 U2",     0.004,  0.003, "center"),
        (0.040, 0.058, 0.16, 4,  "核心态 F1",     0.004, -0.004, "center"),
        (0.060, 0.050, 0.19, 15, "基准组 A1",     0.003,  0.004, "center"),
        (0.040, 0.046, 0.10, 18, "信号簇 R3",    -0.004,  0.004, "center"),
        (0.048, 0.042, 0.10, 25, "归档样 Y2",    -0.008,  0.000, "right"),
        (0.049, 0.042, 0.10, 24, "归档样 X1",     0.007, -0.001, "left"),
        (0.038, 0.040, 0.11, 23, "锚点群 W1",    -0.003, -0.003, "center"),
    ]

    for x, y, sz, cidx, lbl, dx, dy, ha in h_data:
        ax_h.scatter(x, y, s=sz * 580, color=cluster_colors[cidx % len(cluster_colors)],
                     alpha=0.90, edgecolors="white", linewidths=0.4, zorder=3)

    # Carefully placed non-overlapping callout boxes (label absolute coords)
    callouts = [
        (0.062, 0.129, 0.053, 0.129, "耦合簇 J1", "right"),
        (0.116, 0.115, 0.114, 0.123, "稳态群 H2", "center"),
        (0.095, 0.107, 0.091, 0.115, "边界簇 L1", "center"),
        (0.101, 0.104, 0.108, 0.097, "支撑簇 K1", "center"),
        (0.065, 0.104, 0.065, 0.112, "样本簇 B2", "center"),
        (0.066, 0.096, 0.055, 0.102, "混合-1", "right"),
        (0.075, 0.094, 0.082, 0.093, "衍生簇 T1", "left"),
        (0.041, 0.089, 0.030, 0.096, "通用簇 O1", "center"),
        (0.069, 0.084, 0.080, 0.085, "样本簇 C3", "left"),
        (0.050, 0.086, 0.052, 0.093, "样本簇 D4", "center"),
        (0.050, 0.084, 0.039, 0.089, "过渡态 M1", "right"),
        (0.052, 0.081, 0.063, 0.079, "信号簇 Q2", "left"),
        (0.111, 0.085, 0.111, 0.077, "衍生簇 V3", "center"),
        (0.045, 0.078, 0.037, 0.082, "触发簇 I1", "right"),
        (0.051, 0.075, 0.063, 0.073, "混合-2", "left"),
        (0.046, 0.074, 0.040, 0.074, "高频簇 S1", "right"),
        (0.031, 0.071, 0.022, 0.076, "响应簇 N1", "left"),
        (0.036, 0.070, 0.043, 0.067, "稳态群 G1", "left"),
        (0.056, 0.069, 0.065, 0.066, "初始态 E1", "left"),
        (0.032, 0.067, 0.031, 0.060, "信号簇 P1", "center"),
        (0.095, 0.063, 0.098, 0.070, "衍生簇 U2", "center"),
        (0.040, 0.058, 0.044, 0.052, "核心态 F1", "left"),
        (0.060, 0.050, 0.067, 0.055, "基准组 A1", "center"),
        (0.040, 0.046, 0.022, 0.049, "信号簇 R3", "left"),
        (0.048, 0.042, 0.042, 0.043, "归档样 Y2", "right"),
        (0.049, 0.042, 0.058, 0.040, "归档样 X1", "left"),
        (0.038, 0.040, 0.022, 0.038, "锚点群 W1", "left"),
    ]
    for px, py, tx, ty, lbl, ha in callouts:
        ax_h.annotate(
            lbl,
            xy=(px, py),
            xytext=(tx, ty),
            ha=ha,
            va="center",
            fontsize=5.0,
            color="#111111",
            bbox=dict(boxstyle="round,pad=0.16", fc="#FFFFFF", ec="#666666", lw=0.55, alpha=0.95),
            arrowprops=dict(arrowstyle="-", color="#555555", lw=0.55, shrinkA=1, shrinkB=2),
            zorder=5,
        )

    ax_h.set_xlim(0.020, 0.123)
    ax_h.set_ylim(0.034, 0.135)
    ax_h.set_xticks([0.025, 0.050, 0.075, 0.100])
    ax_h.set_yticks([0.04, 0.06, 0.08, 0.10, 0.12])
    ax_h.tick_params(labelsize=7.0, length=2.2, pad=2.5)
    ax_h.set_xlabel("特征指标 X", fontsize=9.8, labelpad=4, color="#111111")
    ax_h.set_ylabel("特征指标 Y", fontsize=9.8, labelpad=4, color="#111111")
    for sp in ax_h.spines.values():
        sp.set_linewidth(0.75)
        sp.set_color("#333333")

    # Bubble size legend above Panel H
    ax_hleg = fig.add_axes([0.665, 0.246, 0.285, 0.032])
    ax_hleg.set_xlim(0, 1)
    ax_hleg.set_ylim(0, 1)
    ax_hleg.axis("off")
    ax_hleg.text(0.50, 0.80, "综合响应强度", ha="center", va="center", fontsize=8.8, color="#111111")
    for xs, sz_val, lbl in [(0.26, 0.1, "0.1"), (0.48, 0.2, "0.2"), (0.71, 0.3, "0.3")]:
        ax_hleg.scatter(xs, 0.26, s=sz_val * 520, color="#111111", edgecolors="none")
        ax_hleg.text(xs + 0.048, 0.26, lbl, ha="left", va="center", fontsize=7.6, color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
