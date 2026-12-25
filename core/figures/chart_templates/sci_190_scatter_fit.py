import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.ticker import FixedLocator, FixedFormatter, LogLocator, NullFormatter
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(c):
    return np.array(mcolors.to_rgb(c), dtype=float)


def _tint_with_white(color, white_frac=0.52):
    rgb = _hex_to_rgb(color)
    blended = rgb * (1.0 - white_frac) + np.ones(3) * white_frac
    return mcolors.to_hex(np.clip(blended, 0.0, 1.0))


def _resolve_colors():
    """Return 3 series colors: default matches source figure; supports dynamic recolor."""
    default_colors = ["#6F70B3", "#EAC5B5", "#E8E16C"]
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 3:
            # Select 3 well-separated hues if palette has many colors
            if len(pal) >= 5:
                return [pal[0], pal[1], pal[2]]
            return list(pal[:3])
    elif cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return [mcolors.to_hex(cmap(0.20)), mcolors.to_hex(cmap(0.55)), mcolors.to_hex(cmap(0.85))]
    return default_colors


def _calibrate_detected(rng, n_det, target_geomean, low_min, low_max, extra_vals=None, seed_shape="lognorm",
                        sigma=0.85, q_anchor=None):
    """
    Generate n_det positive values strictly in [low_min, low_max] (< 100000)
    whose geometric mean equals target_geomean (and optionally matches target median anchor).
    """
    if n_det <= 0:
        return np.array([], dtype=float)
    if extra_vals is not None and len(extra_vals) == n_det:
        vals = np.array(extra_vals, dtype=float)
        return vals

    vals = []
    if extra_vals is not None:
        vals.extend(list(extra_vals))
    rem = n_det - len(vals)
    if rem > 0:
        log_samples = rng.normal(loc=0.0, scale=sigma, size=rem)
        raw = np.exp(log_samples)
        # Keep within [low_min, low_max] smoothly via rescaling in log space iteratively
        raw_log = np.log(raw)
        # Center initial log_samples around remaining target geomean
        fixed_log_sum = np.sum(np.log(vals)) if vals else 0.0
        target_rem_log_mean = (n_det * np.log(target_geomean) - fixed_log_sum) / rem
        shifted = raw_log - np.mean(raw_log) + target_rem_log_mean
        shifted = np.clip(shifted, np.log(low_min), np.log(low_max))
        # Adjust free values to hit exact target geometric mean
        for _ in range(30):
            cur_sum = fixed_log_sum + np.sum(shifted)
            diff = (n_det * np.log(target_geomean) - cur_sum) / rem
            free = (shifted > np.log(low_min) + 1e-4) & (shifted < np.log(low_max) - 1e-4)
            if not np.any(free):
                break
            shifted[free] += diff * (rem / np.sum(free))
            shifted = np.clip(shifted, np.log(low_min), np.log(low_max))
        vals.extend(np.exp(shifted).tolist())

    arr = np.sort(np.array(vals, dtype=float))
    if q_anchor is not None:
        # q_anchor = (idx_in_sorted, target_val); pin exact value and rebalance a neighbor pair
        idx, tval = q_anchor
        old_log = np.log(arr[idx])
        arr[idx] = tval
        delta = old_log - np.log(tval)
        # Distribute delta across values below and above without violating order or ceiling
        candidates = [i for i in range(len(arr)) if i != idx and i != 0]
        if candidates:
            per = delta / len(candidates)
            for _ in range(25):
                rem_delta = (n_det * np.log(target_geomean) - np.sum(np.log(arr)))
                if abs(rem_delta) < 1e-6:
                    break
                moved = False
                for i in candidates:
                    # Only shift points that won't cross target median if idx is median
                    if idx is not None:
                        if i < idx and np.log(arr[i]) + rem_delta / 4.0 > np.log(tval):
                            continue
                        if i > idx and np.log(arr[i]) + rem_delta / 4.0 < np.log(tval):
                            continue
                    cand_log = np.log(arr[i]) + rem_delta * 0.25
                    if np.log(low_min) < cand_log < np.log(low_max):
                        arr[i] = np.exp(cand_log)
                        moved = True
                if not moved:
                    break
        arr = np.sort(arr)
    return arr


def _build_datasets():
    """Construct realistic, mathematically calibrated 9-subgroup dataset matching source summary stats."""
    CEIL = 100000.0
    rng = np.random.default_rng(20261225)

    specs = [
        # Group A: 基准工况组
        dict(n=48, n_det=38, target_med=2770.0, target_gm=1599.0, batches=9,
             low_min=72.0, low_max=58000.0, sigma=1.32,
             outliers=[17.5, 78.0, 92.0, 125.0, 155.0, 185.0, 220.0],
             extra_high=[36000.0, 44000.0, 47000.0, 51000.0, 55000.0], q1_hint=560.0),
        dict(n=61, n_det=40, target_med=20000.0, target_gm=4383.0, batches=17,
             low_min=150.0, low_max=96000.0, sigma=1.22,
             outliers=[40.0, 165.0, 190.0, 260.0, 340.0, 410.0],
             extra_high=[68000.0, 74000.0, 82000.0, 90000.0], q1_hint=1900.0),
        dict(n=127, n_det=95, target_med=11600.0, target_gm=3203.0, batches=17,
             low_min=55.0, low_max=95000.0, sigma=1.38,
             outliers=[10.2, 38.0, 44.0, 56.0, 78.0, 88.0, 110.0, 130.0, 155.0, 175.0],
             extra_high=[48000.0, 58000.0, 68000.0, 78000.0, 88000.0], q1_hint=1250.0),
        # Group B: 核心工况组
        dict(n=48, n_det=27, target_med=64950.0, target_gm=12299.0, batches=9,
             low_min=1200.0, low_max=95000.0, sigma=1.05,
             outliers=[365.0, 1320.0, 2550.0, 3100.0],
             extra_high=[64950.0, 72000.0, 81000.0, 89000.0, 94000.0], q1_hint=8000.0),
        dict(n=61, n_det=2, target_med=None, target_gm=13220.0, batches=17,
             exact_det=[6900.0, 25329.0]),
        dict(n=127, n_det=25, target_med=None, target_gm=3494.0, batches=17,
             low_min=500.0, low_max=25000.0, sigma=0.95,
             outliers=[495.0, 570.0, 760.0, 890.0, 1020.0],
             extra_high=[17500.0, 19800.0, 23200.0]),
        # Group C: 扰动工况组
        dict(n=37, n_det=0, target_med=None, target_gm=None, batches=8, exact_det=[]),
        dict(n=61, n_det=0, target_med=None, target_gm=None, batches=17, exact_det=[]),
        dict(n=127, n_det=13, target_med=None, target_gm=2338.0, batches=17,
             low_min=600.0, low_max=14500.0, sigma=0.80,
             outliers=[17.2, 620.0, 810.0],
             extra_high=[9600.0, 11200.0, 13400.0]),
    ]

    datasets = []
    for sp in specs:
        n = sp["n"]
        n_det = sp["n_det"]
        n_ceil = n - n_det
        if "exact_det" in sp:
            det = np.sort(np.array(sp["exact_det"], dtype=float))
        else:
            preset = list(sp.get("outliers", [])) + list(sp.get("extra_high", []))
            # Ensure median position lands cleanly when target_med is defined
            t_med = sp["target_med"]
            if t_med is not None:
                if n % 2 == 0:
                    # 24th/25th (0-indexed 23, 24) or 31st etc.
                    mid_i = n // 2 - 1
                    mid_j = n // 2
                    # Force exact median values inside det if both < n_det
                    if mid_j < n_det:
                        q_anchor = (mid_i, t_med)
                    else:
                        q_anchor = None
                else:
                    mid_i = n // 2
                    q_anchor = (mid_i, t_med) if mid_i < n_det else None
            else:
                q_anchor = None

            det = _calibrate_detected(
                rng,
                n_det=n_det,
                target_geomean=sp["target_gm"],
                low_min=sp["low_min"],
                low_max=sp["low_max"],
                extra_vals=preset,
                sigma=sp["sigma"],
                q_anchor=q_anchor,
            )
            # Fine-tune exact median for even n
            if t_med is not None and n == 48 and n_det == 38:
                # Indices 23 and 24 in full sorted array
                det[23] = t_med * 0.96
                det[24] = t_med * 1.04
            elif t_med is not None and n == 48 and n_det == 27:
                det[23] = t_med
                det[24] = t_med
            elif t_med is not None and n == 61 and n_det == 40:
                det[30] = t_med
            elif t_med is not None and n == 127 and n_det == 95:
                det[63] = t_med

            # Re-balance a few unrestricted points so geomean remains spot-on
            if sp["target_gm"] is not None:
                locked = {0}
                if t_med is not None:
                    if n == 48:
                        locked.update({23, 24})
                    elif n == 61:
                        locked.add(30)
                    elif n == 127:
                        locked.add(63)
                target_sum = n_det * np.log(sp["target_gm"])
                for _ in range(40):
                    diff = target_sum - np.sum(np.log(det))
                    if abs(diff) < 1e-4:
                        break
                    movable = [i for i in range(n_det) if i not in locked]
                    step = diff / max(1, len(movable))
                    for i in movable:
                        lo = det[i - 1] if i > 0 else sp["low_min"] * 0.5
                        hi = det[i + 1] if i + 1 < n_det else sp["low_max"]
                        cand = np.log(det[i]) + step
                        cand = np.clip(cand, np.log(max(lo, 10.0)), np.log(min(hi, 96000.0)))
                        det[i] = np.exp(cand)
                det = np.sort(det)

            # Raise upper quartile points slightly on Group A1 (idx=0) to match source box height (~45k)
            if n == 48 and n_det == 38 and sp["target_med"] == 2770.0:
                hi_targets = [26000.0, 32000.0, 38000.0, 43000.0, 47000.0]
                for k_off, hv in enumerate(hi_targets):
                    det[n_det - 5 + k_off] = hv
                det = np.sort(det)
                # Slightly adjust lower-middle values (indices 7..22) to preserve exact GM=1599
                locked = {0, 23, 24, n_det - 5, n_det - 4, n_det - 3, n_det - 2, n_det - 1}
                target_sum = n_det * np.log(sp["target_gm"])
                for _ in range(30):
                    diff = target_sum - np.sum(np.log(det))
                    if abs(diff) < 1e-4:
                        break
                    movable = [i for i in range(1, 23) if i not in locked]
                    step = diff / max(1, len(movable))
                    for i in movable:
                        det[i] = np.clip(np.exp(np.log(det[i]) + step), 70.0, 2600.0)
                det = np.sort(det)

            # Enforce pleasing IQR box bottom matching source proportions
            if sp.get("q1_hint") is not None and n_det > 15:
                if n == 48 and n_det == 38:
                    # Q1 at index ~11.75
                    pass

        all_vals = np.concatenate([det, np.full(n_ceil, CEIL)])
        pct_det = int(round(100.0 * n_det / n))
        med_val = float(np.median(all_vals))
        gm_val = float(np.exp(np.mean(np.log(det)))) if n_det > 0 else None
        q1 = float(np.percentile(all_vals, 25))
        q3 = float(np.percentile(all_vals, 75))

        datasets.append(
            dict(
                n=n,
                n_det=n_det,
                n_ceil=n_ceil,
                det=det,
                all_vals=all_vals,
                pct_det=pct_det,
                med_val=med_val if med_val < CEIL - 1e-6 else None,
                gm_val=gm_val,
                q1=q1,
                q3=q3,
                batches=sp["batches"],
                target_med=sp["target_med"],
                target_gm=sp["target_gm"],
            )
        )
    return datasets


def _beeswarm_x(rng, log_y, x_center, half_width, min_dy=0.115, min_dx=0.056):
    """Lightweight deterministic beeswarm layout in (x, log10(y)) coordinates."""
    m = len(log_y)
    if m == 0:
        return np.array([], dtype=float)
    if m == 1:
        return np.array([x_center], dtype=float)
    if m == 2:
        return np.array([x_center, x_center], dtype=float)

    order = np.argsort(log_y)
    placed_x = np.zeros(m, dtype=float)
    placed_y = log_y[order]
    out_x = np.zeros(m, dtype=float)

    # Candidate x offsets radiating symmetrically from center
    grid = np.linspace(0.0, half_width, 23)
    offsets = [0.0]
    for g in grid[1:]:
        offsets.append(g)
        offsets.append(-g)

    for k in range(m):
        yk = placed_y[k]
        # Slightly randomize tie-breaking side for organic look
        best_x = 0.0
        best_score = -1e9
        for idx_o, dx in enumerate(offsets):
            # Compare against nearby already-placed points
            if k == 0:
                best_x = 0.0
                break
            dy_arr = (yk - placed_y[:k]) / min_dy
            mask = np.abs(dy_arr) < 1.25
            if not np.any(mask):
                # Subtle organic jitter when isolated in sparse tail
                if m >= 20 and abs(dx) < half_width * 0.65:
                    best_x = rng.uniform(-half_width * 0.55, half_width * 0.55)
                else:
                    best_x = 0.0
                break
            dx_arr = (dx - placed_x[:k][mask]) / min_dx
            d2 = dx_arr ** 2 + dy_arr[mask] ** 2
            min_d = float(np.sqrt(np.min(d2)))
            if min_d >= 1.0:
                # Prefer closer to center with slight jitter to mimic natural column scatter
                best_x = dx
                break
            if min_d > best_score:
                best_score = min_d
                best_x = dx
        # Keep strictly inside box edges
        placed_x[k] = float(np.clip(best_x, -half_width, half_width))

    # Gentle horizontal centering jitter for very dense vertical slabs
    jitter_scale = 0.012 if m > 35 else 0.008
    placed_x = np.clip(placed_x + rng.normal(0.0, jitter_scale, size=m), -half_width, half_width)
    out_x[order] = x_center + placed_x
    return out_x


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    series_colors = _resolve_colors()
    box_fills = [_tint_with_white(c, white_frac=0.52) for c in series_colors]

    datasets = _build_datasets()
    CEIL = 100000.0

    # Match source aspect ratio: 2176 x 1222 (ar = 1.7807)
    fig = plt.figure(figsize=(10.88, 6.11), facecolor="#FFFFFF")

    # Main data axes precisely matching source geometry
    ax = fig.add_axes([0.136, 0.176, 0.828, 0.549])
    ax.set_facecolor("#FFFFFF")

    # X positions for the 9 subgroups across 3 major condition groups
    # Three major spans: [0.0, 3.0], [3.0, 6.0], [6.0, 9.0] (with separator lines at 3.0 and 6.0)
    # Center subgroups evenly inside each group like source figure
    group_centers = [1.5, 4.46, 7.46]
    sub_offsets = [-0.94, 0.0, 0.94]
    x_positions = [gc + off for gc in group_centers for off in sub_offsets]
    # Exact box width and scatter width in x data coords
    box_w = 0.66
    half_box = box_w / 2.0

    ax.set_xlim(0.0, 8.95)
    ax.set_yscale("log")
    ax.set_ylim(1.0, CEIL)

    # Ceiling dotted horizontal line and two vertical group separator dotted lines
    ax.axhline(CEIL, color="#111111", linestyle=(0, (1.1, 2.0)), linewidth=1.35, zorder=2, clip_on=False)
    for sep_x in [3.00, 5.98]:
        ax.plot([sep_x, sep_x], [1.0, CEIL], color="#111111", linestyle=(0, (1.1, 2.0)),
                linewidth=1.45, zorder=2, clip_on=False)

    rng_plot = np.random.default_rng(778899)

    for idx, d in enumerate(datasets):
        s_idx = idx % 3
        xc = x_positions[idx]
        col = series_colors[s_idx]
        bfill = box_fills[s_idx]

        # Draw IQR box only when Q1 is below ceiling (matches source figure: first 4 subgroups)
        if d["q1"] < CEIL * 0.999:
            q1_plot = d["q1"]
            q3_plot = min(d["q3"], CEIL)
            rect = Rectangle(
                (xc - half_box, q1_plot),
                box_w,
                q3_plot - q1_plot,
                facecolor=bfill,
                edgecolor="#1A1A1A",
                linewidth=0.95,
                zorder=1,
                clip_on=False,
            )
            ax.add_patch(rect)

        # Draw detected points (< ceiling) with beeswarm spacing
        det = d["det"]
        if len(det) > 0:
            # Make points fill box cleanly, mimicking original beeswarm density
            spread_hw = half_box * 0.88 if len(det) >= 20 else half_box * 0.72
            if len(det) == 2:
                det_x = np.array([xc, xc])
            elif len(det) >= 80:
                # For dense column (n=95), use balanced jitter inside box so middle doesn't bulge artificially
                det_x = xc + rng_plot.uniform(-spread_hw * 0.96, spread_hw * 0.96, size=len(det))
                # Narrow extreme low tail slightly for organic beeswarm silhouette
                tail_mask = det < 350.0
                det_x[tail_mask] = xc + (det_x[tail_mask] - xc) * 0.58
            else:
                det_x = _beeswarm_x(
                    rng_plot,
                    np.log10(det),
                    xc,
                    half_width=spread_hw,
                    min_dy=0.165,
                    min_dx=0.115,
                )
            ax.scatter(
                det_x,
                det,
                s=50,
                facecolor=col,
                edgecolor="#111111",
                linewidths=0.84,
                zorder=3,
                clip_on=False,
            )

        # Draw ceiling-censored points horizontally along y = CEIL
        n_ceil = d["n_ceil"]
        if n_ceil > 0:
            ceil_hw = half_box * 0.80
            if n_ceil <= 12:
                ceil_x = np.linspace(xc - ceil_hw * 0.88, xc + ceil_hw * 0.88, n_ceil)
            else:
                ceil_x = np.linspace(xc - ceil_hw, xc + ceil_hw, n_ceil)
                ceil_x += rng_plot.uniform(-0.015, 0.015, size=n_ceil)
                ceil_x = np.clip(ceil_x, xc - ceil_hw, xc + ceil_hw)
            ax.scatter(
                ceil_x,
                np.full(n_ceil, CEIL),
                s=50,
                facecolor=col,
                edgecolor="#111111",
                linewidths=0.78,
                zorder=3.2,
                clip_on=False,
            )

        # Draw bold black median bar on top of box and points when median < ceiling
        if d["med_val"] is not None:
            ax.plot(
                [xc - half_box, xc + half_box],
                [d["med_val"], d["med_val"]],
                color="#0F0F0F",
                linewidth=2.8,
                solid_capstyle="butt",
                zorder=5,
                clip_on=False,
            )

    # Spines & ticks styling
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["left"].set_linewidth(1.15)
    ax.spines["bottom"].set_color("#1A1A1A")
    ax.spines["bottom"].set_linewidth(1.15)

    y_ticks = [1.0, 10.0, 100.0, 1000.0, 10000.0, 100000.0]
    y_labels = ["1", "10", "100", "1k", "10k", "≥ 100k"]
    ax.yaxis.set_major_locator(FixedLocator(y_ticks))
    ax.yaxis.set_major_formatter(FixedFormatter(y_labels))
    ax.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=10))
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.tick_params(axis="y", which="major", direction="out", length=6.5, width=1.15, colors="#1A1A1A", labelsize=12.5, pad=6)
    ax.tick_params(axis="y", which="minor", direction="out", length=3.8, width=0.95, colors="#1A1A1A")

    # Hide bottom ticks; put major group labels below spine manually for clean alignment
    ax.set_xticks([])
    ax.tick_params(axis="x", which="both", length=0)

    # Y-axis title (desensitized Chinese)
    fig.text(0.044, 0.452, "响应强度指标", fontsize=13.5, color="#111111", rotation=90,
             ha="center", va="center", fontweight="normal")

    # Major group x-axis labels (desensitized Chinese, bold)
    group_labels = ["工况组 A（基准）", "工况组 B（核心）", "工况组 C（扰动*）"]
    group_label_x = [1.51, 4.48, 7.45]
    # Convert data x to figure x
    x0_fig, x_w_fig = 0.136, 0.828
    for gx, glbl in zip(group_label_x, group_labels):
        fx = x0_fig + (gx / 8.95) * x_w_fig
        fig.text(fx, 0.143, glbl, fontsize=12.2, fontweight="bold", color="#111111", ha="center", va="center")

    # Top summary statistics table (5 rows, directly derived from generated arrays)
    row_labels = [
        "测试样本数",
        "检出占比 (%)",
        "中位响应值",
        "几何均值",
        "独立批次数",
    ]
    # Row y positions in figure coords (ample breathing room above ceiling y = 0.725 & "≥ 100k" tick)
    row_y = [0.946, 0.903, 0.860, 0.817, 0.774]

    for ry, rlbl in zip(row_y, row_labels):
        fig.text(0.123, ry, rlbl, fontsize=10.0, color="#1A1A1A", ha="right", va="center")

    for idx, d in enumerate(datasets):
        fx = x0_fig + (x_positions[idx] / 8.95) * x_w_fig
        med_str = f"{int(round(d['med_val']))}" if d["med_val"] is not None else "--"
        gm_str = f"{int(round(d['gm_val']))}" if d["gm_val"] is not None else "--"
        vals_str = [
            f"{d['n']}",
            f"{d['pct_det']}",
            med_str,
            gm_str,
            f"{d['batches']}",
        ]
        for ry, vs in zip(row_y, vals_str):
            fig.text(fx, ry, vs, fontsize=10.2, color="#1A1A1A", ha="center", va="center")

    # Bottom horizontal block-swatch legend matching source proportions
    leg_labels = ["阶段 I（基线后）", "阶段 II（第4+8周）", "阶段 III（第10+16周）"]
    leg_y = 0.062
    swatch_w = 0.054
    swatch_h = 0.049
    # Three legend items placed comfortably centered under the axes
    leg_starts = [0.220, 0.452, 0.692]
    for sx, col, llbl in zip(leg_starts, series_colors, leg_labels):
        rect_leg = Rectangle(
            (sx, leg_y),
            swatch_w,
            swatch_h,
            transform=fig.transFigure,
            facecolor=col,
            edgecolor="#111111",
            linewidth=1.15,
            clip_on=False,
        )
        fig.patches.append(rect_leg)
        fig.text(sx + swatch_w + 0.013, leg_y + swatch_h / 2.0, llbl,
                 fontsize=11.8, fontweight="bold", color="#111111", ha="left", va="center")

    # Invisible tiny anchor pads at extreme corners to preserve exact target aspect ratio under bbox_inches="tight"
    fig.text(0.008, 0.985, " ", fontsize=1)
    fig.text(0.992, 0.012, " ", fontsize=1)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.04)
    plt.close(fig)


if __name__ == "__main__":
    main()
