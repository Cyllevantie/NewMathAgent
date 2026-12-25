import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap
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


def _get_theme_overrides():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    use_pal = bool(pal_env or cust_env)
    pal = get_palette("auto") if use_pal else None
    custom_cmap = plt.get_cmap(cmap_env) if cmap_env else None
    return pal, custom_cmap


def _make_panel_ab_data(rng, n_rows, n_cols, seed_offset=0):
    """Create diagonal-enriched z-score matrix mimicking reference panels a/b."""
    mat = rng.normal(-0.55, 0.35, size=(n_rows, n_cols))
    # Two primary enriched columns per row along the diagonal
    for r in range(n_rows):
        c0 = 2 * r
        c1 = min(2 * r + 1, n_cols - 1)
        mat[r, c0] = rng.uniform(1.6, 2.75)
        mat[r, c1] = rng.uniform(1.3, 2.55)
        # Mild adjacent spillover / secondary peaks matching reference visual rhythm
        if c0 - 1 >= 0:
            mat[r, c0 - 1] = rng.uniform(-0.1, 0.85)
        if c1 + 1 < n_cols:
            mat[r, c1 + 1] = rng.uniform(0.05, 0.95)
    # Add realistic sparse off-diagonal moderately positive / negative blocks
    for _ in range(n_rows * 2):
        rr = rng.integers(0, n_rows)
        cc = rng.integers(0, n_cols)
        if abs(cc - 2 * rr) > 2:
            mat[rr, cc] = rng.uniform(-1.95, 1.15)
    # Highlight a few strong negative cells matching blue patches in reference
    neg_spots = (
        [(0, 11), (1, 10), (2, 13), (3, 12), (4, 3), (5, 2), (6, 4)]
        if n_rows == 7
        else [(0, 14), (1, 13), (2, 16), (3, 15), (4, 1), (5, 11), (6, 4), (7, 1), (8, 9)]
    )
    for rr, cc in neg_spots:
        if rr < n_rows and cc < n_cols:
            mat[rr, cc] = rng.uniform(-2.1, -1.05)
    # A couple of notable off-diagonal red spots
    pos_spots = (
        [(0, 8), (1, 12), (2, 11), (3, 10), (4, 13), (5, 6), (6, 1)]
        if n_rows == 7
        else [(0, 7), (1, 16), (2, 7), (3, 14), (4, 7), (5, 16), (6, 10), (7, 3), (8, 5)]
    )
    for rr, cc in pos_spots:
        if rr < n_rows and cc < n_cols:
            mat[rr, cc] = rng.uniform(0.55, 1.75)
    return np.clip(mat, -3.0, 3.0)


def _make_panel_c_signals(x):
    """Synthesize 7 smooth signal coverage tracks across [128813058, 128854138]."""
    rng = np.random.default_rng(60203)
    x0 = x[0]
    span = x[-1] - x[0]
    t = (x - x0) / span  # [0, 1]

    def g(mu, sigma, amp):
        return amp * np.exp(-0.5 * ((t - mu) / sigma) ** 2)

    # Peaks concentrated near ~0.35-0.45 (128828000-128832000) and minor peaks at ~0.12, 0.72, 0.88
    tracks = []
    specs = [
        # (peaks list of (mu, sigma, amp), baseline noise amp)
        ([(0.12, 0.015, 0.032), (0.38, 0.012, 0.065), (0.43, 0.018, 0.095), (0.71, 0.014, 0.045), (0.87, 0.010, 0.028)], 0.006),
        ([(0.14, 0.014, 0.022), (0.36, 0.011, 0.055), (0.42, 0.014, 0.162), (0.46, 0.012, 0.072), (0.72, 0.016, 0.038), (0.86, 0.012, 0.020)], 0.006),
        ([(0.11, 0.016, 0.036), (0.37, 0.014, 0.088), (0.42, 0.015, 0.118), (0.58, 0.015, 0.024), (0.72, 0.013, 0.040), (0.88, 0.012, 0.034)], 0.007),
        ([(0.13, 0.014, 0.042), (0.37, 0.013, 0.105), (0.43, 0.016, 0.138), (0.70, 0.015, 0.036), (0.87, 0.012, 0.026)], 0.006),
        ([(0.12, 0.012, 0.052), (0.35, 0.014, 0.078), (0.41, 0.017, 0.146), (0.48, 0.014, 0.068), (0.72, 0.014, 0.058), (0.87, 0.014, 0.048)], 0.007),
        ([(0.13, 0.018, 0.025), (0.37, 0.014, 0.062), (0.43, 0.018, 0.128), (0.71, 0.013, 0.026), (0.86, 0.015, 0.018)], 0.006),
        ([(0.12, 0.015, 0.030), (0.38, 0.015, 0.082), (0.43, 0.016, 0.122), (0.72, 0.016, 0.035), (0.87, 0.012, 0.024)], 0.006),
    ]
    for peaks, namp in specs:
        y = np.zeros_like(t)
        for mu, sig, amp in peaks:
            y += g(mu, sig, amp)
        # Fine jagged texture resembling read pileup tracks
        noise = rng.normal(0, namp, size=t.size)
        kernel = np.array([0.15, 0.25, 0.20, 0.25, 0.15])
        smooth_noise = np.convolve(np.abs(noise), kernel, mode="same")
        y = np.clip(y + smooth_noise * 0.85, 0.0, 0.168)
        tracks.append(y)
    return tracks


def _make_panel_d_data():
    """Create 71x63 normalized occupancy matrix closely matching Nature Fig3d blocks."""
    rng = np.random.default_rng(60204)
    n_rows = 71
    # 8 cluster groups: A(9), B(9), C(9), D(9), E(9), F(9), G(6), H(3) -> 63 cols
    group_sizes = [9, 9, 9, 9, 9, 9, 6, 3]
    starts = np.cumsum([0] + group_sizes[:-1])
    ends = np.cumsum(group_sizes)
    n_cols = sum(group_sizes)

    mat = np.zeros((n_rows, n_cols), dtype=float)

    def set_block(r_slice, g_idx, lo, hi, row_jitter=0.05):
        c0, c1 = starts[g_idx], ends[g_idx]
        if isinstance(r_slice, int):
            rs = [r_slice]
        else:
            rs = list(range(r_slice.start, r_slice.stop))
        for r in rs:
            base = rng.uniform(lo, hi)
            vals = base + rng.normal(0, row_jitter, size=(c1 - c0))
            mat[r, c0:c1] = np.clip(vals, 0.0, 1.0)

    # Row-by-row macro patterns across the 8 groups [A, B, C, D, E, F, G, H]
    # Derived carefully from visual inspection of reference Fig3d
    profiles = [
        # (r_start, r_end, list of (lo, hi) per group A..H)
        # Top row (FT01): bright yellow in C, dark red elsewhere
        (0, 1, [(0.15, 0.25), (0.04, 0.09), (0.88, 1.00), (0.48, 0.62), (0.08, 0.16), (0.10, 0.18), (0.35, 0.50), (0.30, 0.45)]),
        # FT02..FT09: globally bright yellow/orange band
        (1, 9, [(0.62, 0.96), (0.42, 0.72), (0.72, 0.98), (0.68, 0.95), (0.68, 0.96), (0.65, 0.94), (0.58, 0.92), (0.68, 0.95)]),
        # FT10..FT13: dark dips in G, bright in A, C, D, H
        (9, 13, [(0.75, 0.98), (0.55, 0.78), (0.70, 0.96), (0.62, 0.92), (0.55, 0.80), (0.50, 0.76), (0.04, 0.22), (0.62, 0.90)]),
        # FT14..FT22: strong in A,C,D,H; medium red/orange in B,E,F,G
        (13, 22, [(0.38, 0.86), (0.28, 0.64), (0.52, 0.96), (0.58, 0.96), (0.36, 0.68), (0.34, 0.66), (0.22, 0.56), (0.35, 0.82)]),
        # FT23..FT29: broad golden-yellow signature band (especially C, D, B, H)
        (22, 29, [(0.58, 0.96), (0.55, 0.94), (0.72, 0.98), (0.68, 0.98), (0.34, 0.68), (0.38, 0.72), (0.48, 0.95), (0.62, 0.96)]),
        # FT30..FT34: stark dark horizontal trench in B, C, D, E, F, G; orange/yellow in A & H
        (29, 34, [(0.42, 0.92), (0.01, 0.08), (0.03, 0.26), (0.02, 0.14), (0.02, 0.12), (0.03, 0.18), (0.04, 0.22), (0.28, 0.68)]),
        # FT35..FT47: rich red-orange middle matrix, moderate peaks in A, C, D, E, F
        (34, 47, [(0.36, 0.86), (0.22, 0.62), (0.32, 0.76), (0.36, 0.82), (0.34, 0.76), (0.30, 0.74), (0.26, 0.72), (0.24, 0.68)]),
        # FT48..FT60: signature blazing yellow vertical stripe in B (group 1), dark/black elsewhere
        (47, 60, [(0.05, 0.24), (0.86, 1.00), (0.03, 0.16), (0.02, 0.14), (0.02, 0.12), (0.02, 0.12), (0.03, 0.22), (0.08, 0.35)]),
        # FT61..FT69: heterogeneous lower bright block (strong A, C, D, G, H)
        (60, 69, [(0.32, 0.88), (0.16, 0.56), (0.38, 0.88), (0.36, 0.88), (0.26, 0.68), (0.28, 0.72), (0.34, 0.90), (0.48, 0.95)]),
    ]

    for r0, r1, g_ranges in profiles:
        for gi, (lo, hi) in enumerate(g_ranges):
            set_block(slice(r0, r1), gi, lo, hi, row_jitter=0.045)

    # Extra distinctive stripes matching reference visual anchors
    # Bright rows in group A within 34..47
    for r in [36, 40, 44]:
        set_block(r, 0, 0.82, 0.98, 0.03)
    # Dark rows in group A near bottom (FT66, FT68, FT69)
    for r in [66, 68]:
        set_block(r, 0, 0.02, 0.08, 0.02)
        set_block(r, 1, 0.04, 0.12, 0.02)
    # Bright yellow band at FT61, FT62 in B, C, D
    set_block(60, 1, 0.78, 0.96, 0.03)
    set_block(61, 2, 0.80, 0.98, 0.03)
    # Distinct bright red/yellow patch in group G around rows 45-47
    set_block(45, 6, 0.75, 0.95, 0.04)
    # Distinct dark streak in group E/F inside rows 48-58
    for r in [49, 51, 52, 54, 56, 57]:
        set_block(r, 4, 0.01, 0.06, 0.015)
        set_block(r, 5, 0.01, 0.06, 0.015)
        set_block(r, 2, 0.01, 0.07, 0.015)
        set_block(r, 3, 0.01, 0.07, 0.015)
    # Row 52-55 slight yellow hint in group G & H
    set_block(55, 6, 0.02, 0.12, 0.02)
    # Row 67-68 bright yellow in C, D, H
    set_block(67, 2, 0.72, 0.95, 0.04)
    set_block(68, 7, 0.86, 0.99, 0.02)
    # Subtle within-group sub-block variation (3 sampling regions)
    for r in range(n_rows - 2):
        for gi, gsz in enumerate(group_sizes):
            c0 = starts[gi]
            if gsz == 9:
                for s in range(3):
                    delta = rng.uniform(-0.07, 0.07)
                    mat[r, c0 + 3 * s : c0 + 3 * s + 3] += delta
            elif gsz == 6:
                for s in range(3):
                    delta = rng.uniform(-0.06, 0.06)
                    mat[r, c0 + 2 * s : c0 + 2 * s + 2] += delta
        mat[r] = np.clip(mat[r], 0.0, 1.0)
        # Normalize each non-zero row by its row maximum (exact figure definition!)
        rmax = mat[r].max()
        if rmax > 0:
            mat[r] = mat[r] / rmax

    # Last two rows are identically zero (solid black, max = 0)
    mat[69, :] = 0.0
    mat[70, :] = 0.0

    # Exact numeric max values matching visual table (with desensitized IDs)
    max_vals = [
        10.38, 28.83, 17.3, 24.67, 9.3, 22.04, 3.67, 6.79, 14.91, 13.11,
        30.74, 5.5, 11.82, 4.78, 4.26, 5.8, 7.04, 8.9, 5.46, 4.91,
        5.37, 23.86, 14.97, 3, 4.43, 3.02, 3.94, 4.85, 1.55, 1.76,
        5.83, 3.74, 7.87, 8.11, 12.76, 6.37, 2.91, 3.96, 8.35, 5.54,
        4.91, 3.09, 11.89, 8.12, 6.18, 8.65, 28.27, 12.94, 16.27, 9.34,
        21.03, 20.29, 17.51, 6.78, 29.91, 14.54, 7.89, 8.97, 7.43, 4.36,
        5.9, 8.48, 9.02, 9.21, 6.92, 10.57, 9.58, 5.31, 10.07, 0, 0,
    ]
    row_labels = [f"$\\it{{FT{i+1:02d}}}$ (最大强度 = {v})" for i, v in enumerate(max_vals)]
    return mat, row_labels, group_sizes, starts, ends


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    pal, custom_cmap = _get_theme_overrides()
    rng = np.random.default_rng(60201)

    # Colormaps
    if custom_cmap is not None:
        cmap_ab = custom_cmap
        cmap_d = custom_cmap
    else:
        cmap_ab = LinearSegmentedColormap.from_list(
            "ref_bwr",
            ["#0000FF", "#5555FF", "#C2C2FF", "#F5F5FF", "#FFE2E2", "#FF6666", "#FF0000"],
            N=256,
        )
        cmap_d = LinearSegmentedColormap.from_list(
            "ref_hot",
            [
                (0.00, "#000000"),
                (0.18, "#4A0000"),
                (0.36, "#B80000"),
                (0.55, "#FF2200"),
                (0.75, "#FF8C00"),
                (0.92, "#FFE600"),
                (1.00, "#FFFA00"),
            ],
            N=256,
        )

    # Discrete palettes (Panel c tracks & Panel d annotations)
    if pal is not None and len(pal) >= 7:
        track_colors = [pal[i % len(pal)] for i in range(7)]
        region_colors = [pal[0], pal[1], pal[2]]
        group_colors = [pal[3], pal[4], pal[5]]
        peak_color = pal[6]
        gene_color = pal[0]
    else:
        # Sampled directly from reference Nature Fig3
        track_colors = [
            "#272E6A",  # Track 0: deep navy
            "#208A42",  # Track 1: forest green
            "#E8844A",  # Track 2: warm orange
            "#E5C200",  # Track 3: rich gold yellow
            "#6F88C4",  # Track 4: slate blue
            "#DE7A82",  # Track 5: muted rose
            "#5D5D5D",  # Track 6: neutral gray
        ]
        region_colors = ["#00EE00", "#0000FF", "#9532D6"]  # AC, DLPFC, STG -> 分区A/B/C
        group_colors = ["#52D2C6", "#C8932E", "#A93B5E"]   # AA, L, W -> 组别I/II/III
        peak_color = "#D62728"
        gene_color = "#D62728"

    # Match reference aspect ratio: 2181 / 2683 = 0.8129
    fig = plt.figure(figsize=(13.5, 16.6), facecolor="#FFFFFF")

    # =========================================================================
    # PANEL A (Top-Left): 7 x 14 z-score heatmap + Total sites + colorbar
    # =========================================================================
    a_rows = [
        "群A_亚型1_H1",
        "群A_亚型2_H2",
        "群A_亚型3_H3",
        "群A_分区C_H4",
        "群A_分区C_H5",
        "群A_亚型4",
        "群A_分区A_H6",
    ]
    a_cols = [
        "C2: 148881316–148882916",
        "C1: 628744–633132",
        "C7: 128833059–128834138",
        "C9: 121325748–121326845",
        "C11: 43941910–43942944",
        "C2: 1744159–1745340",
        "C20: 56924978–56926048",
        "C17: 11239992–11241719",
        "C21: 33069740–33070625",
        "C21: 33022532–33024133",
        "C8: 57209563–57210574",
        "C5: 49659524–49660422",
        "C10: 117131025–117132052",
        "C10: 117162654–117163700",
    ]
    a_sites = ["601", "6,131", "1,080", "1,755", "4,021", "412", "6,668"]
    mat_a = _make_panel_ab_data(rng, 7, 14, seed_offset=1)

    ax_a = fig.add_axes([0.118, 0.892, 0.145, 0.085])
    im_a = ax_a.imshow(mat_a, cmap=cmap_ab, vmin=-3, vmax=3, aspect="auto", interpolation="nearest")
    ax_a.set_yticks(np.arange(len(a_rows)))
    ax_a.set_yticklabels(a_rows, fontsize=7.8)
    ax_a.set_xticks(np.arange(len(a_cols)))
    ax_a.set_xticklabels(a_cols, rotation=90, fontsize=6.4, ha="center", va="top")
    ax_a.tick_params(axis="both", which="both", length=2.0, pad=2.5, width=0.6, color="#444444")
    for sp in ax_a.spines.values():
        sp.set_visible(False)

    # Panel a Total sites column (right of heatmap)
    ax_a_sites = fig.add_axes([0.264, 0.892, 0.048, 0.085])
    ax_a_sites.set_xlim(0, 1)
    ax_a_sites.set_ylim(len(a_rows) - 0.5, -0.5)
    ax_a_sites.axis("off")
    ax_a_sites.text(0.5, -0.78, "总位点数", ha="center", va="bottom", fontsize=7.8)
    for i, val in enumerate(a_sites):
        ax_a_sites.text(0.5, i, val, ha="center", va="center", fontsize=7.8, color="#111111")

    # Subtle axis label "特征区间" left of rotated tick labels in panel a
    fig.text(0.088, 0.858, "特征\n区间", ha="center", va="center", fontsize=7.4, color="#111111")
    fig.text(0.012, 0.985, "a", ha="left", va="top", fontsize=13.5, fontweight="bold", color="#000000")

    # Panel a/b shared Z-score colorbar placed below Panel a's Total sites column
    fig.text(0.303, 0.870, r"$\log_{10}$(归一化值 + 1)" + "\n的 Z 分数", ha="center", va="center", fontsize=7.2, linespacing=1.18)
    cax_ab = fig.add_axes([0.296, 0.816, 0.010, 0.042])
    cb_ab = fig.colorbar(im_a, cax=cax_ab, orientation="vertical")
    cb_ab.set_ticks([-3, -2, -1, 0, 1, 2, 3])
    cb_ab.ax.tick_params(labelsize=6.6, length=2.0, pad=2.0, width=0.5)
    cb_ab.outline.set_linewidth(0.4)

    # =========================================================================
    # PANEL B (Top-Middle): 9 x 18 z-score heatmap + Total sites
    # =========================================================================
    b_rows = [
        "群B_信号1",
        "群B_信号2_S2",
        "群B_信号3_S3",
        "群B_信号4",
        "群B_信号5",
        "群B_信号6",
        "群B_信号7",
        "群B_信号8",
        "群B_信号9",
    ]
    b_cols = [
        "C5: 172886917–172888266",
        "C4: 83284166–83285132",
        "C17: 22520840–22522036",
        "C14: 99792876–99793821",
        "C17: 83199247–83200983",
        "C12: 52050785–52051701",
        "C3: 24493947–24495588",
        "C17: 83199247–83200983",
        "C19: 78359744–78360619",
        "C19: 44747077–44748022",
        "C11: 115504045–115504972",
        "C17: 81345770–81346716",
        "C5: 49601267–49602132",
        "C3: 93470137–93471059",
        "C6: 27892712–27893719",
        "C6: 31739479–31740380",
        "C22: 41925810–41926896",
        "C20: 24469040–24470070",
    ]
    b_sites = ["55", "7", "387", "117", "78", "66", "443", "79", "294"]
    mat_b = _make_panel_ab_data(rng, 9, 18, seed_offset=2)

    ax_b = fig.add_axes([0.411, 0.892, 0.236, 0.085])
    ax_b.imshow(mat_b, cmap=cmap_ab, vmin=-3, vmax=3, aspect="auto", interpolation="nearest")
    ax_b.set_yticks(np.arange(len(b_rows)))
    ax_b.set_yticklabels(b_rows, fontsize=7.8)
    ax_b.set_xticks(np.arange(len(b_cols)))
    ax_b.set_xticklabels(b_cols, rotation=90, fontsize=6.4, ha="center", va="top")
    ax_b.tick_params(axis="both", which="both", length=2.0, pad=2.5, width=0.6, color="#444444")
    for sp in ax_b.spines.values():
        sp.set_visible(False)

    ax_b_sites = fig.add_axes([0.648, 0.892, 0.036, 0.085])
    ax_b_sites.set_xlim(0, 1)
    ax_b_sites.set_ylim(len(b_rows) - 0.5, -0.5)
    ax_b_sites.axis("off")
    ax_b_sites.text(0.5, -0.82, "总位点数", ha="center", va="bottom", fontsize=7.8)
    for i, val in enumerate(b_sites):
        ax_b_sites.text(0.5, i, val, ha="center", va="center", fontsize=7.8, color="#111111")

    fig.text(0.391, 0.858, "特征\n区间", ha="center", va="center", fontsize=7.4, color="#111111")
    fig.text(0.340, 0.985, "b", ha="left", va="top", fontsize=13.5, fontweight="bold", color="#000000")

    # =========================================================================
    # PANEL C (Top-Right): 7 signal coverage tracks + Peaks + Structure tracks
    # =========================================================================
    x_min, x_max = 128813058, 128854138
    x_vals = np.linspace(x_min, x_max, 420)
    signals = _make_panel_c_signals(x_vals)

    c_x0 = 0.735
    c_w = 0.160
    strip_w = 0.095
    track_top = 0.972
    track_h = 0.0175
    track_gap = 0.0008

    fig.text(0.706, 0.985, "c", ha="left", va="top", fontsize=13.5, fontweight="bold", color="#000000")
    fig.text(c_x0, 0.977, "通道7: 128813058–128854138", ha="left", va="bottom", fontsize=8.0, color="#111111")

    for i in range(7):
        y0 = track_top - (i + 1) * track_h - i * track_gap
        ax_t = fig.add_axes([c_x0, y0, c_w, track_h])
        ax_t.fill_between(x_vals, 0, signals[i], color=track_colors[i], linewidth=0.35, edgecolor=track_colors[i])
        ax_t.set_xlim(x_min, x_max)
        ax_t.set_ylim(0, 0.175)
        ax_t.set_yticks([])
        for sp in ax_t.spines.values():
            sp.set_visible(True)
            sp.set_linewidth(0.65)
            sp.set_color("#222222")
        if i < 6:
            ax_t.set_xticks([])
        else:
            ax_t.set_xticks([128820000, 128830000, 128840000, 128850000])
            ax_t.set_xticklabels(["128820000", "128830000", "128840000", "128850000"], fontsize=6.4)
            ax_t.tick_params(axis="x", length=2.2, pad=2.0, width=0.6)

        # Shaded right strip for track name
        ax_lbl = fig.add_axes([c_x0 + c_w, y0, strip_w, track_h])
        ax_lbl.set_facecolor("#DADADA")
        ax_lbl.set_xticks([])
        ax_lbl.set_yticks([])
        for sp in ax_lbl.spines.values():
            sp.set_visible(True)
            sp.set_linewidth(0.65)
            sp.set_color("#222222")
        ax_lbl.text(0.5, 0.5, a_rows[i], ha="center", va="center", fontsize=6.8, color="#111111")

    # Left vertical y-axis label spanning the 7 tracks
    tracks_mid_y = track_top - 3.5 * track_h - 3.0 * track_gap
    fig.text(
        0.719,
        tracks_mid_y,
        "信号覆盖度\n（基准归一化区间 0–0.17）",
        ha="center",
        va="center",
        rotation=90,
        fontsize=6.9,
        linespacing=1.18,
        color="#111111",
    )

    # Peaks & Structure domain box below tracks
    ax_pg = fig.add_axes([c_x0, 0.785, c_w, 0.044])
    ax_pg.set_xlim(x_min, x_max)
    ax_pg.set_ylim(0, 1)
    ax_pg.set_xticks([])
    ax_pg.set_yticks([])
    for sp in ax_pg.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.65)
        sp.set_color("#222222")

    # Peak intervals (upper band y ~ 0.80)
    peak_ivs = [
        (128817800, 128818400),
        (128827600, 128828400),
        (128828900, 128829600),
        (128830000, 128831800),
        (128832100, 128832600),
        (128834200, 128834600),
        (128842500, 128843000),
    ]
    for s0, s1 in peak_ivs:
        ax_pg.add_patch(patches.Rectangle((s0, 0.79), s1 - s0, 0.09, facecolor=peak_color, edgecolor="none"))

    # Structure track 1: S-07 (long multi-exon structure on right, y ~ 0.45)
    y_s1 = 0.46
    ax_pg.plot([128829800, 128852400], [y_s1, y_s1], color=gene_color, lw=0.9, solid_capstyle="butt")
    exons_1 = [
        (128829800, 350), (128830800, 260), (128831500, 300), (128832400, 260),
        (128833200, 280), (128834100, 320), (128835100, 250), (128836000, 260),
        (128837100, 280), (128838100, 290), (128839200, 260), (128840300, 280),
        (128841400, 310), (128842600, 280), (128843900, 270), (128845000, 310),
        (128846200, 280), (128847300, 260), (128848500, 300), (128849600, 320),
        (128850900, 360), (128851800, 580),
    ]
    for ex_s, ex_w in exons_1:
        ax_pg.add_patch(patches.Rectangle((ex_s, y_s1 - 0.085), ex_w, 0.17, facecolor=gene_color, edgecolor="none"))
    ax_pg.text(
        128828900,
        y_s1,
        "S-07",
        ha="right",
        va="center",
        fontsize=6.4,
        color=gene_color,
        bbox=dict(boxstyle="round,pad=0.14", fc="#FFFFFF", ec=gene_color, lw=0.55),
    )

    # Structure track 2: shorter segment on left (y ~ 0.19)
    y_s2 = 0.20
    ax_pg.plot([128816500, 128826200], [y_s2, y_s2], color=gene_color, lw=0.9)
    for ex_s, ex_w in [(128816500, 550), (128818200, 380), (128821900, 420), (128825300, 900)]:
        ax_pg.add_patch(patches.Rectangle((ex_s, y_s2 - 0.085), ex_w, 0.17, facecolor=gene_color, edgecolor="none"))

    fig.text(c_x0 + c_w + 0.048, 0.822, "峰值区", ha="center", va="center", fontsize=7.6, color="#111111")
    fig.text(c_x0 + c_w + 0.048, 0.799, "结构域", ha="center", va="center", fontsize=7.6, color="#111111")

    # =========================================================================
    # PANEL D (Bottom Main): 71 x 63 heatmap + 2 annotation bars + legends
    # =========================================================================
    mat_d, row_labels_d, group_sizes, g_starts, g_ends = _make_panel_d_data()
    n_rows_d, n_cols_d = mat_d.shape

    d_x0 = 0.065
    d_w = 0.667
    d_y0 = 0.075
    d_h = 0.677
    bar_h = 0.0095
    bar_gap = 0.0014

    fig.text(0.012, 0.779, "d", ha="left", va="top", fontsize=13.5, fontweight="bold", color="#000000")

    # Build annotation arrays (1x63 RGB indices)
    region_idx = np.zeros(n_cols_d, dtype=int)
    group_idx = np.zeros(n_cols_d, dtype=int)
    for gi, gsz in enumerate(group_sizes):
        c0 = g_starts[gi]
        if gsz == 9:
            # 3 regions (each 3 cols), inside each region 3 groups (0, 1, 2)
            for s in range(3):
                region_idx[c0 + 3 * s : c0 + 3 * s + 3] = s
                group_idx[c0 + 3 * s : c0 + 3 * s + 3] = [0, 1, 2]
        elif gsz == 6:
            # 3 regions (each 2 cols), cycling groups
            for s in range(3):
                region_idx[c0 + 2 * s : c0 + 2 * s + 2] = s
                group_idx[c0 + 2 * s : c0 + 2 * s + 2] = [0, 2] if s % 2 == 0 else [1, 2]
        else:
            # Ependymal-like compact cluster (3 cols: 3 regions, 3 groups)
            region_idx[c0 : c0 + 3] = [0, 1, 2]
            group_idx[c0 : c0 + 3] = [0, 1, 2]

    def idx_to_rgb_row(idxs, palette_hex):
        rgb_list = [matplotlib.colors.to_rgb(h) for h in palette_hex]
        return np.array([[rgb_list[k] for k in idxs]], dtype=float)

    # Top annotation bar 1: 采样分区
    ax_bar1 = fig.add_axes([d_x0, d_y0 + d_h + bar_gap * 2 + bar_h, d_w, bar_h])
    ax_bar1.imshow(idx_to_rgb_row(region_idx, region_colors), aspect="auto", interpolation="nearest")
    ax_bar1.set_xticks([])
    ax_bar1.set_yticks([])
    for sp in ax_bar1.spines.values():
        sp.set_visible(False)
    # Faint white vertical borders between annotation cells matching reference crispness
    for c in range(1, n_cols_d):
        ax_bar1.axvline(c - 0.5, color="#FFFFFF", lw=0.25, alpha=0.65)
    for b_edge in g_ends[:-1]:
        ax_bar1.axvline(b_edge - 0.5, color="#FFFFFF", lw=0.95)
    ax_bar1.text(n_cols_d - 0.1, 0.0, "  采样分区", ha="left", va="center", fontsize=8.0, color="#111111", transform=ax_bar1.transData)

    # Top annotation bar 2: 样本分组
    ax_bar2 = fig.add_axes([d_x0, d_y0 + d_h + bar_gap, d_w, bar_h])
    ax_bar2.imshow(idx_to_rgb_row(group_idx, group_colors), aspect="auto", interpolation="nearest")
    ax_bar2.set_xticks([])
    ax_bar2.set_yticks([])
    for sp in ax_bar2.spines.values():
        sp.set_visible(False)
    for c in range(1, n_cols_d):
        ax_bar2.axvline(c - 0.5, color="#FFFFFF", lw=0.25, alpha=0.65)
    for b_edge in g_ends[:-1]:
        ax_bar2.axvline(b_edge - 0.5, color="#FFFFFF", lw=0.95)
    ax_bar2.text(n_cols_d - 0.1, 0.0, "  样本分组", ha="left", va="center", fontsize=8.0, color="#111111", transform=ax_bar2.transData)

    # Main Panel d heatmap
    ax_d = fig.add_axes([d_x0, d_y0, d_w, d_h])
    im_d = ax_d.imshow(mat_d, cmap=cmap_d, vmin=0.0, vmax=1.0, aspect="auto", interpolation="nearest")
    ax_d.set_xticks([])
    ax_d.set_yticks(np.arange(n_rows_d))
    ax_d.yaxis.tick_right()
    ax_d.set_yticklabels(row_labels_d, fontsize=7.55, color="#111111")
    ax_d.tick_params(axis="y", length=0, pad=4.0)
    for sp in ax_d.spines.values():
        sp.set_visible(False)

    # Subtle vertical grid separators between cluster groups
    for b_edge in g_ends[:-1]:
        ax_d.axvline(b_edge - 0.5, color="#FFFFFF", lw=0.35, alpha=0.28)

    # Bottom cluster bracket lines & labels (8 clusters)
    cluster_names = ["簇群A", "簇群B", "簇群C", "簇群D", "簇群E", "簇群F", "簇群G", "簇群H"]
    ax_bot = fig.add_axes([d_x0, d_y0 - 0.025, d_w, 0.025])
    ax_bot.set_xlim(-0.5, n_cols_d - 0.5)
    ax_bot.set_ylim(0, 1)
    ax_bot.axis("off")
    for gi, cname in enumerate(cluster_names):
        c0 = g_starts[gi] - 0.35
        c1 = g_ends[gi] - 0.65
        mid = 0.5 * (c0 + c1)
        ax_bot.plot([c0, c1], [0.80, 0.80], color="#222222", lw=0.85, solid_capstyle="butt")
        # Stagger label H slightly lower only if needed; here 3 cols is wide enough for 簇群H
        y_txt = 0.58 if gi < 7 else 0.58
        ax_bot.text(mid, y_txt, cname, ha="center", va="top", fontsize=7.8, color="#111111")

    # Right discrete annotation legends (aligned right of row labels, around y = 0.64..0.72)
    leg_x = 0.905
    # Legend 1: 采样分区
    handles_reg = [
        patches.Patch(facecolor=region_colors[0], edgecolor="none", label="分区A"),
        patches.Patch(facecolor=region_colors[1], edgecolor="none", label="分区B"),
        patches.Patch(facecolor=region_colors[2], edgecolor="none", label="分区C"),
    ]
    leg1 = fig.legend(
        handles=handles_reg,
        title="采样分区",
        loc="upper left",
        bbox_to_anchor=(leg_x, 0.720),
        frameon=False,
        fontsize=8.0,
        title_fontsize=8.2,
        handlelength=1.15,
        handleheight=1.15,
        labelspacing=0.35,
        handletextpad=0.5,
        borderaxespad=0.0,
    )
    leg1._legend_box.align = "left"

    # Legend 2: 样本分组
    handles_grp = [
        patches.Patch(facecolor=group_colors[0], edgecolor="none", label="组别I"),
        patches.Patch(facecolor=group_colors[1], edgecolor="none", label="组别II"),
        patches.Patch(facecolor=group_colors[2], edgecolor="none", label="组别III"),
    ]
    leg2 = fig.legend(
        handles=handles_grp,
        title="样本分组",
        loc="upper left",
        bbox_to_anchor=(leg_x, 0.642),
        frameon=False,
        fontsize=8.0,
        title_fontsize=8.2,
        handlelength=1.15,
        handleheight=1.15,
        labelspacing=0.35,
        handletextpad=0.5,
        borderaxespad=0.0,
    )
    leg2._legend_box.align = "left"

    # Bottom horizontal colorbar for Panel d
    fig.text(
        d_x0 + d_w * 0.5,
        0.036,
        "归一化占有度（样本中位数归一化强度，\n按行最大值缩放）",
        ha="center",
        va="center",
        fontsize=8.2,
        linespacing=1.18,
        color="#111111",
    )
    cax_d = fig.add_axes([d_x0 + d_w * 0.440, 0.014, d_w * 0.120, 0.009])
    cb_d = fig.colorbar(im_d, cax=cax_d, orientation="horizontal")
    cb_d.set_ticks([0.0, 0.5, 1.0])
    cb_d.set_ticklabels(["0", "0.5", "1.0"])
    cb_d.ax.tick_params(labelsize=7.8, length=2.0, pad=2.0, width=0.55)
    cb_d.outline.set_linewidth(0.45)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
