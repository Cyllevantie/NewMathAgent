import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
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


def _hex_to_rgb(h: str) -> np.ndarray:
    return np.array(mcolors.to_rgb(h), dtype=float)


def _rgb_to_hex(rgb: np.ndarray) -> str:
    rgb = np.clip(rgb, 0.0, 1.0)
    return mcolors.to_hex(rgb)


def _make_dense_barcode(
    total_k: float,
    bands: list[tuple[float, list[str], tuple[float, float]]],
    seed: int,
) -> list[tuple[float, str]]:
    """Build deterministic high-density vertical stripe segments matching reference rhythm."""
    rng = np.random.default_rng(seed)
    segs: list[tuple[float, str]] = []
    used = 0.0
    for span_k, palette_hex, (w_min, w_max) in bands:
        target = min(total_k, used + span_k)
        while used < target - 1e-6:
            w = float(rng.uniform(w_min, w_max))
            if used + w > target:
                w = target - used
            c = palette_hex[int(rng.integers(0, len(palette_hex)))]
            segs.append((w, c))
            used += w
    return segs


def _build_recolor_mapper():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    active = bool(pal_env or custom_env or cmap_env)
    if not active:
        return None, False

    pal = list(get_palette("auto")) if (pal_env or custom_env) else []
    cmap = plt.get_cmap(cmap_env if cmap_env else "viridis")
    cache: dict[str, str] = {}
    counter = [0]

    def map_color(orig_hex: str, row_idx: int, seg_idx: int, total_segs: int) -> str:
        # Keep near-white divider gaps bright neutral
        r, g, b = mcolors.to_rgb(orig_hex)
        if min(r, g, b) > 0.96 and max(r, g, b) - min(r, g, b) < 0.02:
            return "#FFFFFF"
        if total_segs <= 30 and pal:
            key = f"{row_idx}:{orig_hex.upper()}"
            if key not in cache:
                c = pal[counter[0] % len(pal)]
                counter[0] += 1
                cache[key] = c
            return cache[key]
        # Dense stripes / large uniform blocks use continuous colormap + palette blend
        # Hue-based mapping gives rich contrast across the full figure
        hsv = mcolors.rgb_to_hsv([r, g, b])
        t = (0.65 * hsv[0] + 0.25 * (1.0 - hsv[2]) + 0.10 * (seg_idx / max(total_segs, 1))) % 1.0
        cm_rgb = np.array(cmap(t)[:3], dtype=float)
        if pal:
            p_rgb = np.array(mcolors.to_rgb(pal[(row_idx * 3 + seg_idx) % len(pal)]), dtype=float)
            blended = 0.60 * cm_rgb + 0.40 * p_rgb
            return _rgb_to_hex(blended)
        return _rgb_to_hex(cm_rgb)

    return map_color, True


def _build_rows_data() -> list[dict]:
    """Exact segment widths (in thousands) and colors calibrated to the Cell reference figure."""
    px_per_k = 4.1467  # 50k ticks spaced at 207.33 px

    def from_px(pairs: list[tuple[float, str]]) -> list[tuple[float, str]]:
        return [(w / px_per_k, c) for w, c in pairs]

    # Row 0: 21 - 超类群 (total ~167.1k, 693 px)
    row0 = from_px([
        (28, "#C5E8BE"),
        (57, "#3E007D"),
        (40, "#06519A"),
        (28, "#FE9829"),
        (371, "#FCC24E"),
        (6, "#A55526"),
        (20, "#E4F3DE"),
        (134, "#54268E"),
        (9, "#006D2B"),
    ])

    # Row 1: 21 - 主类别 (total ~26.8k, 111 px)
    row1 = from_px([
        (25, "#4191C4"),
        (7, "#367DB7"),
        (12, "#EA6F14"),
        (11, "#BBBCDA"),
        (6, "#D9D9EA"),
        (8, "#98989A"),
        (16, "#238A45"),
        (6, "#EB6F13"),
        (2, "#448FC6"),
        (12, "#EB6F13"),
        (3, "#01431F"),
        (3, "#C7E8BD"),
    ])

    # Row 2: 49 - 子类别 (total ~22.2k, 92 px)
    row2 = from_px([
        (3, "#46A85D"), (1, "#94D696"), (2, "#56268A"), (2, "#857DB7"),
        (2, "#8BB863"), (2, "#93C5DE"), (9, "#EEEDF6"), (3, "#A2CBE2"),
        (5, "#C5DAEC"), (12, "#BABBDB"), (4, "#EB741C"), (3, "#CECCE4"),
        (5, "#367DB6"), (4, "#EAF2EA"), (8, "#FEFE32"), (13, "#6BADD4"),
        (6, "#9BC8E0"), (2, "#C6CF90"), (6, "#016D2B"),
    ])

    # Row 3: 1,925 - 超型簇 (total ~34.2k, 142 px, dense muted vertical stripes)
    row3_pal_a = ["#9F9E95", "#BFC2BC", "#A6A27C", "#97B8A3", "#8D8B7E", "#B19C87", "#A48FB6", "#B1C1D1", "#8C7563", "#7E8C7D"]
    row3_pal_dark = ["#235334", "#434841", "#5C7866", "#A57958", "#C8C8C4", "#9F9E95", "#3E473D"]
    row3_pal_b = ["#C2CCB8", "#E2E5E4", "#A4B29D", "#9F9E95", "#B1B8C8", "#B5B5A2", "#8E9C8E", "#9DA8BC", "#C7C3B6", "#7969AB"]
    row3 = _make_dense_barcode(
        34.2,
        [
            (15.0, row3_pal_a, (0.25, 0.70)),
            (7.5, row3_pal_dark, (0.22, 0.60)),
            (11.7, row3_pal_b, (0.28, 0.75)),
        ],
        seed=48503,
    )

    # Row 4: 11,710 - 细型簇 (total ~163.7k, 679 px, rich colorful barcode with key landmark bands)
    row4_pal_start = ["#FEF6C2", "#3D9362", "#4191C4", "#7969AB", "#9F9E95", "#BFC2BC", "#238A45", "#652506", "#EB6F13", "#E2E5E4"]
    row4_pal_mid1 = ["#238A45", "#65B868", "#C5E8BE", "#93C5DE", "#B86135", "#FCC24E", "#7969AB", "#98989A", "#E2E5E4", "#D47B9E", "#4191C4"]
    row4_pal_green = ["#006D2C", "#137D3B", "#238A45", "#46A85D", "#6BB875", "#9EDA9E", "#C5E8BE", "#015A24"]
    row4_pal_purple = ["#3E007D", "#54268E", "#6A3A9D", "#7969AB", "#BBBCDA"]
    row4_pal_cool = ["#C5DAEC", "#93C5DE", "#4191C4", "#E2E5E4", "#238A45", "#9EDA9E", "#BFC2BC", "#9F9E95", "#FCC24E", "#FE9829", "#5C7866", "#B19C87"]
    row4_pal_warm = ["#9F9E95", "#A57958", "#B86135", "#FCC24E", "#6BADD4", "#46A85D", "#C8B69E", "#BFC2BC", "#7969AB", "#D47B39", "#93C5DE"]
    row4_pal_brown = ["#652506", "#8E431E", "#A55526", "#C87A45", "#E2E5E4", "#BFC2BC"]
    row4_pal_grey = ["#9F9E95", "#B0B0A9", "#8E8F8A", "#C4C5BE", "#7969AB", "#A2A2B5", "#8B958C", "#B8A89A", "#D8DAD6", "#6D6E6A"]
    row4_pal_end = ["#238A45", "#46A85D", "#9EDA9E", "#4191C4", "#93C5DE", "#D98CB3", "#FCC24E", "#9F9E95", "#5C7866", "#434841", "#BFC2BC"]

    row4 = _make_dense_barcode(
        163.7,
        [
            (9.0, row4_pal_start, (0.35, 1.05)),
            (2.8, ["#652506", "#3E2618", "#FCC24E"], (0.5, 1.2)),
            (5.5, ["#E2E5E4", "#C5E8BE", "#238A45", "#434841", "#9F9E95"], (0.5, 1.4)),
            (19.0, row4_pal_mid1, (0.32, 1.15)),
            (8.5, row4_pal_green, (0.45, 1.60)),
            (6.0, ["#C5DAEC", "#93C5DE", "#4191C4", "#9F9E95"], (0.45, 1.30)),
            (4.8, row4_pal_purple, (0.55, 1.50)),
            (27.0, row4_pal_cool, (0.40, 1.45)),
            (22.5, row4_pal_warm, (0.30, 1.05)),
            (4.5, row4_pal_brown, (0.55, 1.45)),
            (4.5, ["#E2E5E4", "#F4F4EE", "#BFC2BC"], (0.6, 1.6)),
            (23.5, row4_pal_grey, (0.28, 0.90)),
            (26.1, row4_pal_end, (0.30, 1.10)),
        ],
        seed=48504,
    )

    # Row 5: 250 - 分支组 (total ~51.8k, 215 px, colorful barcode with pale mint bands)
    row5_pal = ["#46A85D", "#367DB6", "#7969AB", "#A55526", "#EB6F13", "#FCC24E", "#D47B9E", "#9F9E95", "#C5DAEC", "#54268E", "#E1191A", "#006D2C"]
    row5_mint = ["#D5EDCD", "#C5E8BE", "#E4F3DE"]
    row5 = _make_dense_barcode(
        51.8,
        [
            (14.5, row5_pal, (0.30, 0.85)),
            (4.5, row5_mint, (0.90, 1.80)),
            (2.2, ["#3E007D", "#46A85D", "#B86135", "#238A45"], (0.40, 0.75)),
            (3.0, row5_mint, (0.80, 1.60)),
            (27.6, row5_pal, (0.28, 0.92)),
        ],
        seed=48505,
    )

    # Row 6: 3 - 侧向 (total ~166.6k, 691 px, crisp brown | thin white | dark green)
    row6 = from_px([
        (349, "#652506"),
        (2, "#FFFFFF"),
        (340, "#006D2C"),
    ])

    # Row 7: 20 - 结构节段 (total ~21.9k, 91 px)
    row7 = from_px([
        (3, "#CB4B00"),
        (17, "#C5E7BD"),
        (20, "#3E007D"),
        (18, "#53268D"),
        (3, "#238A41"),
        (6, "#E1191A"),
        (4, "#2775B5"),
        (9, "#54268E"),
        (3, "#61B675"),
        (3, "#6A3A9D"),
        (5, "#7F7DB9"),
    ])

    # Row 8: 7 - 信号类型 (total ~164.0k, 680 px)
    row8 = from_px([
        (33, "#54278D"),
        (122, "#EDEDF5"),
        (92, "#974DA2"),
        (433, "#FEF6BA"),
    ])

    # Row 9: 4 - 二元模态 (total ~2.7k, 11 px)
    row9 = from_px([
        (4.5, "#FE9629"),
        (6.5, "#377DB6"),
    ])

    return [
        {"count": "21", "label": "超类群", "segs": row0, "bracket": "below"},
        {"count": "21", "label": "主类别", "segs": row1, "bracket": None},
        {"count": "49", "label": "子类别", "segs": row2, "bracket": None},
        {"count": "1,925", "label": "超型簇", "segs": row3, "bracket": None},
        {"count": "11,710", "label": "细型簇", "segs": row4, "bracket": "above"},
        {"count": "250", "label": "分支组", "segs": row5, "bracket": None},
        {"count": "3", "label": "侧向", "segs": row6, "bracket": "above"},
        {"count": "20", "label": "结构节段", "segs": row7, "bracket": None},
        {"count": "7", "label": "信号类型", "segs": row8, "bracket": "below"},
        {"count": "4", "label": "二元模态", "segs": row9, "bracket": None},
    ]


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rows = _build_rows_data()
    recolor_fn, recolor_active = _build_recolor_mapper()

    # Exact reference aspect ratio: 931 x 961 (AR = 0.9688)
    fig = plt.figure(figsize=(6.2, 6.4), facecolor="#FFFFFF")
    ax = fig.add_axes([0.177, 0.088, 0.770, 0.770])
    ax.set_facecolor("#FFFFFF")

    bar_h = 0.892
    x_right_limits = []

    for r_idx, row in enumerate(rows):
        segs = row["segs"]
        n_segs = len(segs)
        patches = []
        colors = []
        x_cur = 0.0
        for s_idx, (w_k, orig_hex) in enumerate(segs):
            c = recolor_fn(orig_hex, r_idx, s_idx, n_segs) if recolor_active else orig_hex
            patches.append(Rectangle((x_cur, r_idx - bar_h / 2.0), w_k, bar_h))
            colors.append(c)
            x_cur += w_k
        pc = PatchCollection(patches, facecolors=colors, edgecolors="none", linewidths=0.0, antialiased=False)
        ax.add_collection(pc)
        x_right_limits.append(x_cur)

    # Coordinate frame matching reference geometry
    ax.set_xlim(-1.8, 173.5)
    ax.set_ylim(9.58, -0.58)

    # Top x-axis spine and ticks
    ax.xaxis.tick_top()
    ax.xaxis.set_label_position("top")
    ax.set_xticks([0, 50, 100, 150])
    ax.set_xticklabels(["0", "50k", "100k", "150k"], fontsize=13.5, color="#111111")
    ax.set_xlabel("单元数量", fontsize=15.0, color="#111111", labelpad=8)

    # Left y-axis labels (counts of unique annotation categories)
    ax.set_yticks(list(range(len(rows))))
    ax.set_yticklabels([r["count"] for r in rows], fontsize=13.0, color="#111111")
    ax.tick_params(axis="x", which="major", direction="out", length=4.5, width=1.4, color="#111111", pad=3)
    ax.tick_params(axis="y", which="major", length=0, pad=6)

    # Spines: only top (bounded at 150k tick) and left (bounded at bottom of row 9)
    ax.spines["top"].set_visible(True)
    ax.spines["top"].set_color("#111111")
    ax.spines["top"].set_linewidth(1.5)
    ax.spines["top"].set_bounds(-1.8, 150.0)
    ax.spines["left"].set_visible(True)
    ax.spines["left"].set_color("#111111")
    ax.spines["left"].set_linewidth(1.5)
    ax.spines["left"].set_bounds(-0.58, 9.45)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_visible(False)

    # Right-side row annotations & grey elbow brackets
    arrow_color = "#8A8D8F"
    label_color = "#111111"

    for r_idx, row in enumerate(rows):
        lbl = row["label"]
        x_end = x_right_limits[r_idx]
        brk = row["bracket"]

        if brk is None:
            # Placed cleanly to the right of the bar end
            gap = 4.5 if r_idx != 9 else 3.8
            ax.text(
                x_end + gap,
                r_idx,
                lbl,
                ha="left",
                va="center",
                fontsize=14.2,
                color=label_color,
            )
        elif brk == "below":
            # Positioned right-aligned in the whitespace directly below the bar
            y_txt = r_idx + 0.72
            x_txt = x_end - 2.5
            x_elbow = max(x_end + 4.8, 171.2)
            ax.text(
                x_txt,
                y_txt,
                lbl,
                ha="right",
                va="center",
                fontsize=14.2,
                color=label_color,
            )
            ax.plot(
                [x_txt + 2.2, x_elbow, x_elbow],
                [y_txt, y_txt, r_idx],
                color=arrow_color,
                linewidth=1.05,
                solid_capstyle="butt",
                clip_on=False,
            )
            ax.annotate(
                "",
                xy=(x_end + 0.6, r_idx),
                xytext=(x_elbow, r_idx),
                arrowprops=dict(
                    arrowstyle="-|>",
                    color=arrow_color,
                    lw=1.05,
                    mutation_scale=8.5,
                    shrinkA=0,
                    shrinkB=0,
                ),
                annotation_clip=False,
                clip_on=False,
            )
        elif brk == "above":
            # Positioned right-aligned in the whitespace directly above the bar
            y_txt = r_idx - 0.72
            x_txt = x_end - 1.5
            x_elbow = max(x_end + 5.0, 171.2)
            ax.text(
                x_txt,
                y_txt,
                lbl,
                ha="right",
                va="center",
                fontsize=14.2,
                color=label_color,
            )
            ax.plot(
                [x_txt + 2.2, x_elbow, x_elbow],
                [y_txt, y_txt, r_idx],
                color=arrow_color,
                linewidth=1.05,
                solid_capstyle="butt",
                clip_on=False,
            )
            ax.annotate(
                "",
                xy=(x_end + 0.6, r_idx),
                xytext=(x_elbow, r_idx),
                arrowprops=dict(
                    arrowstyle="-|>",
                    color=arrow_color,
                    lw=1.05,
                    mutation_scale=8.5,
                    shrinkA=0,
                    shrinkB=0,
                ),
                annotation_clip=False,
                clip_on=False,
            )

    # Bottom-left L-arrow pointing up to the y-axis unique annotation counts
    ax.plot(
        [-5.6, 22.0],
        [9.92, 9.92],
        color="#111111",
        linewidth=1.35,
        clip_on=False,
    )
    ax.annotate(
        "",
        xy=(-5.6, 9.28),
        xytext=(-5.6, 9.92),
        arrowprops=dict(
            arrowstyle="-|>",
            color="#111111",
            lw=1.35,
            mutation_scale=10.0,
            shrinkA=0,
            shrinkB=0,
        ),
        annotation_clip=False,
        clip_on=False,
    )
    ax.text(
        25.5,
        9.92,
        "独立标注类别数",
        ha="left",
        va="center",
        fontsize=13.2,
        color="#111111",
        clip_on=False,
    )

    # Panel letter F (top-left)
    fig.text(0.068, 0.946, "F", fontsize=26, fontweight="bold", ha="left", va="top", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
