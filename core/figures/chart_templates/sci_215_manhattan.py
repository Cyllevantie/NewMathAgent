import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h: str) -> tuple[float, float, float]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _mix_rgb(c1: tuple[float, float, float], c2: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return tuple(c1[i] * (1.0 - t) + c2[i] * t for i in range(3))


def _rgb_to_hex(c: tuple[float, float, float]) -> str:
    return "#{:02X}{:02X}{:02X}".format(
        int(round(max(0.0, min(1.0, c[0])) * 255)),
        int(round(max(0.0, min(1.0, c[1])) * 255)),
        int(round(max(0.0, min(1.0, c[2])) * 255)),
    )


def _resolve_colors() -> dict:
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact reference palette (default)
    colors = {
        "odd": "#ABABAB",
        "even": "#383838",
        "line_a": "#DA4167",
        "dia_a_prim_fc": "#E24D6D",
        "dia_a_prim_ec": "#1B1B1B",
        "dia_a_sec_fc": "#DC5F7E",
        "dia_a_sec_ec": "#A89FA2",
        "text_a": "#B4346F",
        "line_b": "#4498C9",
        "dia_b_fc": "#3B8DC2",
        "dia_b_ec": "#106E7D",
        "text_b": "#106E7D",
        "leader": "#1F1F1F",
    }

    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) >= 4:
            # Blend with neutral luminance so alternating Manhattan bands stay
            # highly readable while producing strong theme recolor shift.
            c_odd = _mix_rgb(_hex_to_rgb(pal[1]), (0.85, 0.85, 0.85), 0.18)
            c_even = _mix_rgb(_hex_to_rgb(pal[3]), (0.08, 0.08, 0.08), 0.25)
            c_prim = _hex_to_rgb(pal[0])
            c_sec = _hex_to_rgb(pal[2])
            c_b = _hex_to_rgb(pal[4 % len(pal)])
            colors.update({
                "odd": _rgb_to_hex(c_odd),
                "even": _rgb_to_hex(c_even),
                "line_a": _rgb_to_hex(c_prim),
                "dia_a_prim_fc": _rgb_to_hex(c_prim),
                "dia_a_sec_fc": _rgb_to_hex(c_sec),
                "text_a": _rgb_to_hex(_mix_rgb(c_prim, (0.0, 0.0, 0.0), 0.22)),
                "line_b": _rgb_to_hex(c_b),
                "dia_b_fc": _rgb_to_hex(c_b),
                "dia_b_ec": _rgb_to_hex(_mix_rgb(c_b, (0.0, 0.0, 0.0), 0.35)),
                "text_b": _rgb_to_hex(_mix_rgb(c_b, (0.0, 0.0, 0.0), 0.30)),
            })
    elif cmap_name:
        cm = plt.get_cmap(cmap_name)
        c_odd = cm(0.68)[:3]
        c_even = cm(0.22)[:3]
        c_prim = cm(0.92)[:3]
        c_b = cm(0.45)[:3]
        colors.update({
            "odd": _rgb_to_hex(c_odd),
            "even": _rgb_to_hex(c_even),
            "line_a": _rgb_to_hex(c_prim),
            "dia_a_prim_fc": _rgb_to_hex(c_prim),
            "dia_a_sec_fc": _rgb_to_hex(cm(0.80)[:3]),
            "text_a": _rgb_to_hex(_mix_rgb(c_prim, (0.0, 0.0, 0.0), 0.30)),
            "line_b": _rgb_to_hex(c_b),
            "dia_b_fc": _rgb_to_hex(c_b),
            "dia_b_ec": _rgb_to_hex(_mix_rgb(c_b, (0.0, 0.0, 0.0), 0.35)),
            "text_b": _rgb_to_hex(_mix_rgb(c_b, (0.0, 0.0, 0.0), 0.30)),
        })

    return colors


def _build_group_layout():
    """Return 23 group segments matching the reference horizontal proportions."""
    # (group_id, width, internal_gap_tuple or None)
    # internal_gap_tuple = (rel_start, rel_end) mimicking sparse/missing sub-intervals
    specs = [
        (1, 0.079, (0.50, 0.56)),
        (2, 0.083, None),
        (3, 0.068, None),
        (4, 0.064, None),
        (5, 0.060, None),
        (6, 0.058, None),
        (7, 0.054, None),
        (8, 0.049, None),
        (9, 0.045, (0.31, 0.42)),
        (10, 0.046, None),
        (11, 0.045, None),
        (12, 0.044, None),
        (13, 0.036, (0.00, 0.08)),
        (14, 0.034, (0.00, 0.08)),
        (15, 0.031, (0.00, 0.08)),
        (16, 0.030, (0.43, 0.49)),
        (17, 0.028, None),
        (18, 0.028, None),
        (19, 0.020, None),
        (20, 0.022, None),
        (21, 0.015, (0.00, 0.14)),
        (22, 0.016, (0.00, 0.14)),
        (23, 0.050, (0.38, 0.42)),
    ]
    inter_gap = 0.0022
    groups = []
    cur = 0.0
    for gid, w, igap in specs:
        x0 = cur
        x1 = cur + w
        # Adjust visual center for groups with leading empty sub-interval
        if igap is not None and igap[0] == 0.0:
            xc = x0 + (igap[1] + 1.0) * 0.5 * w
        else:
            xc = 0.5 * (x0 + x1)
        groups.append({"id": gid, "x0": x0, "x1": x1, "xc": xc, "w": w, "igap": igap})
        cur = x1 + inter_gap
    total_x = cur - inter_gap
    # Normalize to [0, 1]
    for g in groups:
        g["x0"] /= total_x
        g["x1"] /= total_x
        g["xc"] /= total_x
        g["w"] /= total_x
    return groups


def _sample_x_in_group(rng: np.random.Generator, g: dict, n: int) -> np.ndarray:
    if g["igap"] is None:
        return rng.uniform(g["x0"], g["x1"], size=n)
    a, b = g["igap"]
    if a == 0.0:
        return rng.uniform(g["x0"] + b * g["w"], g["x1"], size=n)
    left_w = a
    right_w = 1.0 - b
    p_left = left_w / (left_w + right_w)
    is_left = rng.random(n) < p_left
    n_l = int(is_left.sum())
    out = np.empty(n, dtype=float)
    out[is_left] = rng.uniform(g["x0"], g["x0"] + a * g["w"], size=n_l)
    out[~is_left] = rng.uniform(g["x0"] + b * g["w"], g["x1"], size=n - n_l)
    return out


def _make_tower(rng: np.random.Generator, x_pos: float, y_top: float, n_pts: int,
                y_base: float = 1.25, spread: float = 0.00055, sparse_top: bool = True):
    """Create a realistic correlated signal spire leading up to a peak."""
    if n_pts <= 0:
        return np.array([]), np.array([])
    u = rng.random(n_pts)
    if sparse_top:
        # Denser at bottom, sparser near the peak
        log_y = np.log10(y_base) + (np.log10(y_top) - np.log10(y_base)) * (u ** 0.72)
    else:
        log_y = np.log10(y_base) + (np.log10(y_top) - np.log10(y_base)) * u
    ys = 10.0 ** log_y
    # Slight broadening near the base
    frac = (np.log10(y_top) - log_y) / max(1e-6, np.log10(y_top) - np.log10(y_base))
    xs = x_pos + rng.normal(0.0, spread * (0.35 + 1.15 * frac), size=n_pts)
    return xs, ys


def main():
    rng = np.random.default_rng(20260405)
    colors = _resolve_colors()
    groups = _build_group_layout()
    gmap = {g["id"]: g for g in groups}

    def gx(gid: int, rel: float) -> float:
        g = gmap[gid]
        return g["x0"] + rel * g["w"]

    # ------------------------------------------------------------------
    # Peak definitions (Panel a) — exact relative locations from ref
    # (gid, rel_x, y_val, is_primary, tower_n, label, text_xy_offset, ha, va, use_line, rad)
    # ------------------------------------------------------------------
    peaks_a = [
        # Labeled peaks (desensitized general indicator codes)
        (1, 0.39, 15.2, False, 30, "F-A1", (0.008, 2.0), "center", "bottom", False, 0.0),
        (2, 0.05, 14.8, True, 45, "M-B102", (0.006, 12.0), "center", "bottom", True, 0.0),
        (2, 0.96, 154.0, True, 180, "S-B09", (0.006, 22.0), "center", "bottom", False, 0.0),
        (4, 0.09, 8.7, True, 35, "T-D04", (0.000, 7.6), "center", "bottom", True, 0.0),
        (6, 0.17, 63.0, True, 165, "H-F01", (-0.004, 10.0), "center", "bottom", False, 0.0),
        (6, 0.17, 49.0, True, 50, None, None, None, None, False, 0.0),
        (6, 0.27, 13.7, True, 50, "C-F12", (-0.050, 3.2), "center", "bottom", True, -0.15),
        (6, 0.58, 24.4, True, 85, "S-F19", (0.004, 7.2), "center", "bottom", True, 0.0),
        (6, 0.79, 15.4, True, 45, "R-F24", (0.030, 6.4), "center", "bottom", True, 0.0),
        (7, 0.11, 13.5, False, 36, "M-G03", (0.048, 1.8), "center", "bottom", True, 0.0),
        (8, 0.52, 22.4, True, 75, "M-H08", (0.003, 5.2), "center", "bottom", False, 0.0),
        (9, 0.42, 11.4, False, 34, "N-I05", (0.002, 2.2), "center", "bottom", False, 0.0),
        (11, 0.85, 10.3, False, 28, "A-K11", (0.000, 2.0), "center", "bottom", False, 0.0),
        (16, 0.30, 7.8, True, 24, "L-P02", (-0.025, 3.4), "center", "bottom", True, 0.0),
        (16, 0.57, 13.6, True, 44, None, None, None, None, False, 0.0),
        (17, 0.18, 11.1, False, 32, "P-Q01", (-0.004, 6.6), "center", "bottom", True, 0.0),
        (17, 0.85, 11.4, False, 30, "K-Q07", (0.048, 4.4), "center", "bottom", True, 0.0),
        (23, 0.39, 60.0, False, 115, "K-W04", (-0.042, 7.0), "center", "bottom", False, 0.0),
        (23, 0.78, 41.0, False, 85, "P-W09", (-0.012, 24.0), "center", "bottom", True, 0.0),
    ]

    # Smaller secondary threshold-crossing diamonds (unlabeled, matching ref)
    sub_peaks_a = [
        (1, 0.13, 7.5, False, 18),
        (2, 0.88, 8.2, True, 25),
        (3, 0.21, 9.2, False, 20),
        (3, 0.27, 8.2, False, 16),
        (4, 0.02, 8.4, False, 15),
        (4, 0.99, 10.2, True, 28),
        (5, 0.52, 10.2, False, 25),
        (6, 0.08, 8.6, True, 22),
        (6, 0.14, 9.7, True, 22),
        (6, 0.18, 11.6, True, 28),
        (6, 0.69, 13.6, True, 35),
        (6, 0.73, 8.9, True, 22),
        (6, 0.87, 8.5, True, 22),
        (8, 0.12, 8.5, True, 25),
        (12, 0.07, 8.3, True, 24),
        (13, 0.20, 8.2, False, 18),
        (19, 0.66, 7.5, False, 14),
        (19, 0.88, 8.4, False, 22),
        (20, 0.42, 7.6, True, 22),
        (23, 0.34, 9.1, False, 20),
        (23, 0.44, 7.8, False, 16),
    ]

    # ------------------------------------------------------------------
    # Simulate dense Panel a background points + organic minor spikes
    # ------------------------------------------------------------------
    n_total_a = 165000
    odd_xa, odd_ya = [], []
    even_xa, even_ya = [], []

    for g in groups:
        gid = g["id"]
        ng = max(1800, int(n_total_a * g["w"]))
        xs = _sample_x_in_group(rng, g, ng)
        # Single smooth continuous distribution (zero horizontal cutoff artifacts)
        ys = 1.06 + rng.exponential(scale=0.82, size=ng)
        ys = np.clip(ys, 1.06, 6.95)

        # Add subtle background mini-spires (correlative clusters)
        n_mini = max(2, int(round(g["w"] * 170)))
        mx_list, my_list = [xs], [ys]
        for _ in range(n_mini):
            cx = float(_sample_x_in_group(rng, g, 1)[0])
            top_y = float(rng.uniform(4.4, 6.95))
            tx, ty = _make_tower(rng, cx, top_y, int(rng.integers(10, 26)), y_base=2.6, spread=0.0005)
            mx_list.append(tx)
            my_list.append(ty)

        gx_all = np.concatenate(mx_list)
        gy_all = np.concatenate(my_list)
        if gid % 2 == 1:
            odd_xa.append(gx_all)
            odd_ya.append(gy_all)
        else:
            even_xa.append(gx_all)
            even_ya.append(gy_all)

    # Add towers for labeled & sub peaks
    for gid, rel_x, y_val, is_prim, tn, *_ in peaks_a:
        tx, ty = _make_tower(rng, gx(gid, rel_x), y_val * 0.96, tn, y_base=1.8, spread=0.00055)
        if gid % 2 == 1:
            odd_xa.append(tx)
            odd_ya.append(ty)
        else:
            even_xa.append(tx)
            even_ya.append(ty)

    for gid, rel_x, y_val, is_prim, tn in sub_peaks_a:
        tx, ty = _make_tower(rng, gx(gid, rel_x), y_val * 0.96, tn, y_base=2.2, spread=0.00048)
        if gid % 2 == 1:
            odd_xa.append(tx)
            odd_ya.append(ty)
        else:
            even_xa.append(tx)
            even_ya.append(ty)

    # Extra crisp narrow spire in chr 2 right-ish next to SP140L and chr 6 cluster
    for gid, rx, ty_top, tn in [(2, 0.25, 6.8, 18), (6, 0.16, 29.0, 42), (6, 0.44, 6.8, 18),
                                (6, 0.62, 11.5, 22), (8, 0.34, 6.6, 15), (16, 0.61, 8.2, 16)]:
        tx, ty = _make_tower(rng, gx(gid, rx), ty_top, tn, y_base=2.2, spread=0.0005)
        if gid % 2 == 1:
            odd_xa.append(tx)
            odd_ya.append(ty)
        else:
            even_xa.append(tx)
            even_ya.append(ty)

    odd_xa = np.concatenate(odd_xa)
    odd_ya = np.concatenate(odd_ya)
    even_xa = np.concatenate(even_xa)
    even_ya = np.concatenate(even_ya)

    # ------------------------------------------------------------------
    # Simulate sparse inverted Panel b background points
    # ------------------------------------------------------------------
    n_total_b = 22000
    odd_xb, odd_yb = [], []
    even_xb, even_yb = [], []

    for g in groups:
        gid = g["id"]
        ng = max(260, int(n_total_b * g["w"]))
        xs = _sample_x_in_group(rng, g, ng)
        # Inverted exponential + tiny heavy tail down to ~4.8
        u = rng.random(ng)
        ys = np.empty(ng, dtype=float)
        m1 = u < 0.72
        m2 = (u >= 0.72) & (u < 0.96)
        m3 = u >= 0.96
        ys[m1] = rng.exponential(0.32, size=int(m1.sum()))
        ys[m2] = 0.45 + rng.exponential(0.75, size=int(m2.sum()))
        ys[m3] = 1.6 + rng.exponential(0.95, size=int(m3.sum()))
        ys = np.clip(ys, 0.0, 5.15)
        if gid % 2 == 1:
            odd_xb.append(xs)
            odd_yb.append(ys)
        else:
            even_xb.append(xs)
            even_yb.append(ys)

    odd_xb = np.concatenate(odd_xb)
    odd_yb = np.concatenate(odd_yb)
    even_xb = np.concatenate(even_xb)
    even_yb = np.concatenate(even_yb)

    # ------------------------------------------------------------------
    # Create Figure with exact aspect ratio 1415 / 1144 = 1.237
    # ------------------------------------------------------------------
    fig = plt.figure(figsize=(10.6, 8.57), facecolor="#FFFFFF")
    # Manual axes placement matching reference proportions tightly
    ax_a = fig.add_axes([0.068, 0.425, 0.916, 0.525])
    ax_b = fig.add_axes([0.068, 0.036, 0.916, 0.312])

    # Panel a background Manhattan points
    ax_a.scatter(odd_xa, odd_ya, s=1.4, c=colors["odd"], marker="o", linewidths=0,
                 alpha=0.95, rasterized=True, zorder=2)
    ax_a.scatter(even_xa, even_ya, s=1.4, c=colors["even"], marker="o", linewidths=0,
                 alpha=0.95, rasterized=True, zorder=2)

    # Panel a significance threshold line: -log10(5e-8) = 7.301
    ax_a.axhline(7.301, color=colors["line_a"], linestyle=(0, (5.5, 4.0)), linewidth=1.35, zorder=3)

    # Panel a diamond highlights (secondary first, primary on top)
    def _draw_diamond(ax, x, y, is_prim: bool, size: float = 40.0):
        fc = colors["dia_a_prim_fc"] if is_prim else colors["dia_a_sec_fc"]
        ec = colors["dia_a_prim_ec"] if is_prim else colors["dia_a_sec_ec"]
        lw = 1.05 if is_prim else 0.95
        ax.scatter([x], [y], s=size, marker="D", facecolors=fc, edgecolors=ec,
                   linewidths=lw, zorder=6 if is_prim else 5)

    for gid, rel_x, y_val, is_prim, _ in sub_peaks_a:
        _draw_diamond(ax_a, gx(gid, rel_x), y_val, is_prim, size=34.0)

    for gid, rel_x, y_val, is_prim, _tn, label, offset, ha, va, use_line, rad in peaks_a:
        px = gx(gid, rel_x)
        _draw_diamond(ax_a, px, y_val, is_prim, size=44.0)
        if label is not None:
            dx, dy = offset
            tx = px + dx
            ty = y_val + dy
            # Use multiplicative offset for nice visual clearance on log scale
            if dy > 0:
                if label == "M-B102":
                    ty = 31.5
                elif label == "S-B09":
                    ty = 172.0
                elif label == "T-D04":
                    ty = 16.5
                elif label == "H-F01":
                    ty = 72.0
                elif label == "C-F12":
                    ty = 17.5
                elif label == "S-F19":
                    ty = 36.5
                elif label == "R-F24":
                    ty = 23.0
                elif label == "M-G03":
                    ty = 14.5
                elif label == "M-H08":
                    ty = 26.8
                elif label == "N-I05":
                    ty = 13.5
                elif label == "A-K11":
                    ty = 12.1
                elif label == "L-P02":
                    ty = 11.4
                elif label == "P-Q01":
                    ty = 19.5
                elif label == "K-Q07":
                    ty = 15.8
                elif label == "K-W04":
                    ty = 64.0
                elif label == "P-W09":
                    ty = 108.0
                elif label == "F-A1":
                    ty = 17.5

            if use_line:
                conn_style = f"arc3,rad={rad}" if rad != 0.0 else "arc3,rad=0.0"
                # Special bent leader line for C-F12 mimicking CENPQ elbow
                if label == "C-F12":
                    ax_a.plot([px - 0.006, px - 0.022, tx + 0.008], [y_val, y_val, ty - 1.2],
                              color=colors["leader"], linewidth=0.85, zorder=4)
                    ax_a.text(tx, ty, label, color=colors["text_a"], fontsize=9.8,
                              fontstyle="italic", ha=ha, va=va, zorder=7)
                else:
                    ax_a.annotate(
                        label,
                        xy=(px, y_val * 1.07 if label != "S-F19" else y_val * 1.06),
                        xytext=(tx, ty),
                        color=colors["text_a"],
                        fontsize=9.8,
                        fontstyle="italic",
                        ha=ha,
                        va=va,
                        arrowprops=dict(
                            arrowstyle="-",
                            color=colors["leader"],
                            lw=0.85,
                            shrinkA=1.0,
                            shrinkB=3.5,
                            connectionstyle=conn_style,
                        ),
                        zorder=7,
                    )
            else:
                ax_a.text(tx, ty, label, color=colors["text_a"], fontsize=9.8,
                          fontstyle="italic", ha=ha, va=va, zorder=7)

    # Panel a axes formatting (pure log scale matching reference tick spacing)
    ax_a.set_yscale("log")
    ax_a.set_xlim(-0.006, 1.006)
    ax_a.set_ylim(0.92, 228.0)
    major_ticks_a = [2, 4, 6, 10, 15, 20, 30, 40, 60, 100, 150]
    minor_ticks_a = [8, 50, 80, 120]
    ax_a.yaxis.set_major_locator(mticker.FixedLocator(major_ticks_a))
    ax_a.yaxis.set_major_formatter(mticker.FixedFormatter([str(t) for t in major_ticks_a]))
    ax_a.yaxis.set_minor_locator(mticker.FixedLocator(minor_ticks_a))
    ax_a.yaxis.set_minor_formatter(mticker.NullFormatter())
    ax_a.tick_params(axis="y", which="major", labelsize=10.2, length=3.8, width=1.0, pad=3.5, color="#1A1A1A")
    ax_a.tick_params(axis="y", which="minor", length=2.8, width=0.9, color="#1A1A1A")

    ax_a.set_xticks([g["xc"] for g in groups])
    ax_a.set_xticklabels([str(g["id"]) for g in groups], fontsize=9.5, color="#1A1A1A")
    # Rotate only crowded rightmost labels if needed? Actually all fit cleanly horizontally except maybe 19-22;
    # replicate the reference's crisp vertical orientation for 1..23!
    for lbl in ax_a.get_xticklabels():
        lbl.set_rotation(90)
        lbl.set_verticalalignment("top")
        lbl.set_horizontalalignment("center")
    ax_a.tick_params(axis="x", which="major", length=3.2, width=0.9, pad=3.0, color="#1A1A1A")

    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_linewidth(0.95)
    ax_a.spines["bottom"].set_linewidth(0.95)
    ax_a.spines["left"].set_color("#1A1A1A")
    ax_a.spines["bottom"].set_color("#1A1A1A")

    ax_a.set_ylabel(r"$-\log_{10}(P)$", fontsize=11.0, labelpad=6, color="#1A1A1A")
    ax_a.set_xlabel("分组编号", fontsize=11.2, labelpad=5.5, color="#1A1A1A")
    ax_a.set_title("常见特征全局关联分析", fontsize=11.8, pad=6.0, color="#1A1A1A")

    # ------------------------------------------------------------------
    # Panel b: Inverted sparse anomaly Manhattan plot
    # ------------------------------------------------------------------
    ax_b.scatter(odd_xb, odd_yb, s=1.55, c=colors["odd"], marker="o", linewidths=0,
                 alpha=0.95, rasterized=True, zorder=2)
    ax_b.scatter(even_xb, even_yb, s=1.55, c=colors["even"], marker="o", linewidths=0,
                 alpha=0.95, rasterized=True, zorder=2)

    # Panel b significance threshold line: y = 5.93
    ax_b.axhline(5.93, color=colors["line_b"], linestyle=(0, (5.5, 4.0)), linewidth=1.35, zorder=3)

    # Two highlighted rare/sparse anomaly signals at group 9 left-edge (matching FBXO10)
    bx_sig = gx(9, 0.08)
    by_top = 6.13
    by_bot = 6.75

    ax_b.scatter([bx_sig], [by_top], s=50.0, marker="D",
                 facecolors=colors["dia_b_fc"], edgecolors=colors["dia_b_ec"], linewidths=1.0, zorder=6)
    ax_b.scatter([bx_sig], [by_bot], s=32.0, marker="D",
                 facecolors=colors["dia_b_fc"], edgecolors=colors["dia_b_ec"], linewidths=0.9, zorder=6)

    ax_b.annotate(
        r"$\it{X\text{-}I10}$ (高阶偏移)",
        xy=(bx_sig + 0.004, by_top + 0.05),
        xytext=(bx_sig + 0.020, by_top + 0.30),
        color=colors["text_b"],
        fontsize=9.8,
        ha="left",
        va="center",
        arrowprops=dict(arrowstyle="-", color=colors["leader"], lw=0.85, shrinkA=1.0, shrinkB=2.5),
        zorder=7,
    )
    ax_b.annotate(
        r"$\it{X\text{-}I10}$ (重度失稳)",
        xy=(bx_sig - 0.004, by_bot),
        xytext=(bx_sig - 0.028, by_bot),
        color=colors["text_b"],
        fontsize=9.8,
        ha="right",
        va="center",
        arrowprops=dict(arrowstyle="-", color=colors["leader"], lw=0.85, shrinkA=1.0, shrinkB=2.5),
        zorder=7,
    )

    ax_b.set_xlim(-0.006, 1.006)
    ax_b.set_ylim(7.28, -0.34)
    ax_b.set_yticks([1, 2, 3, 4, 5, 6, 7])
    ax_b.set_yticklabels(["1", "2", "3", "4", "5", "6", "7"], fontsize=10.2, color="#1A1A1A")
    ax_b.tick_params(axis="y", which="major", length=3.8, width=1.0, pad=3.5, color="#1A1A1A")
    ax_b.set_xticks([])

    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["bottom"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.95)
    ax_b.spines["left"].set_color("#1A1A1A")

    ax_b.set_ylabel(r"$-\log_{10}(P)$", fontsize=11.0, labelpad=6, color="#1A1A1A")
    ax_b.text(0.5, -0.04, "稀疏异常全局关联分析", transform=ax_b.transAxes,
              fontsize=11.2, ha="center", va="top", color="#1A1A1A")

    # Bold panel labels 'a' and 'b' at top-left matching Nature typography
    fig.text(0.012, 0.968, "a", fontsize=15.0, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.012, 0.362, "b", fontsize=15.0, fontweight="bold", ha="left", va="top", color="#000000")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
