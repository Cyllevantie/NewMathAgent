import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.path as mpath
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _expand_palette(colors, n):
    """Interpolate a discrete palette smoothly to n distinct hex colors."""
    if n <= len(colors):
        return list(colors[:n])
    rgb = np.array([mcolors.to_rgb(c) for c in colors], dtype=float)
    xs_src = np.linspace(0.0, 1.0, len(rgb))
    xs_dst = np.linspace(0.0, 1.0, n)
    out = []
    for x in xs_dst:
        r = float(np.interp(x, xs_src, rgb[:, 0]))
        g = float(np.interp(x, xs_src, rgb[:, 1]))
        b = float(np.interp(x, xs_src, rgb[:, 2]))
        out.append(mcolors.to_hex((np.clip(r, 0, 1), np.clip(g, 0, 1), np.clip(b, 0, 1))))
    return out


def _get_colors():
    """Return default reference colors or theme-recolored palettes when requested."""
    default_qq = ["#0072B2", "#009E73", "#E69F00", "#D55E00"]
    default_mh_odd = "#E76155"
    default_mh_even = "#1F466F"
    default_mh_peak = "#FF1A1A"
    default_ring_gray = "#BDBDBD"

    default_traits = [
        "#FA6E3A", "#DE438D", "#9E9314", "#22AEDB", "#35C29B",
        "#8B42BE", "#6742D1", "#2E66D4", "#4D5CE0", "#A4660F",
        "#00A5B8", "#EB8E08", "#C9245B", "#3B87D8", "#25B043",
        "#7933BA", "#ED5E72", "#9E75D6", "#4A801A",
    ]
    default_envs = [
        "#F157A0", "#A54C08", "#056FAB", "#057F2A", "#8E37B9",
        "#06ADB6", "#965909", "#15AFA5", "#467902", "#18B193",
        "#935AE5", "#087D51", "#05AAC8", "#4358D8", "#627205",
        "#D463D7", "#FA5D34", "#1AA6D9", "#DE3A45", "#0264D1",
        "#C88B0C", "#BF1252", "#624CD3", "#736C01", "#E65BBE",
        "#7E6604",
    ]

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if not (pal_env or custom_env or cmap_env):
        return {
            "qq": default_qq,
            "mh_odd": default_mh_odd,
            "mh_even": default_mh_even,
            "mh_peak": default_mh_peak,
            "ring_gray": default_ring_gray,
            "traits": default_traits,
            "envs": default_envs,
        }

    base_pal = get_palette("auto") if (pal_env or custom_env) else None
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        cm_traits = [mcolors.to_hex(cmap(v)) for v in np.linspace(0.06, 0.96, 19)]
        cm_envs = [mcolors.to_hex(cmap(v)) for v in np.linspace(0.94, 0.04, 26)]
    else:
        cm_traits = None
        cm_envs = None

    if base_pal and len(base_pal) >= 2:
        qq_pal = _expand_palette(base_pal, 4)
        mh_odd = base_pal[0]
        mh_even = base_pal[1]
        mh_peak = base_pal[2] if len(base_pal) > 2 else "#FF7F0E"
        trait_pal = _expand_palette(base_pal, 19)
        env_pal = _expand_palette(list(reversed(base_pal)), 26)
        ring_gray = mcolors.to_hex(mcolors.to_rgb(base_pal[min(3, len(base_pal) - 1)]))
    else:
        qq_pal = [mcolors.to_hex(plt.get_cmap(cmap_env)(v)) for v in np.linspace(0.15, 0.9, 4)]
        mh_odd = cm_traits[4]
        mh_even = cm_traits[14]
        mh_peak = cm_traits[-1]
        trait_pal = cm_traits
        env_pal = cm_envs
        ring_gray = "#9AA5B1"

    if cm_traits is not None and base_pal is None:
        trait_pal = cm_traits
        env_pal = cm_envs
    elif cm_traits is not None:
        # Blend palette & cmap when both are specified to maximize contrast
        trait_pal = [mcolors.to_hex(plt.get_cmap(cmap_env)(v)) for v in np.linspace(0.08, 0.95, 19)]
        env_pal = _expand_palette(base_pal, 26)

    return {
        "qq": qq_pal,
        "mh_odd": mh_odd,
        "mh_even": mh_even,
        "mh_peak": mh_peak,
        "ring_gray": ring_gray,
        "traits": trait_pal,
        "envs": env_pal,
    }


def _arc_wedge(theta1_deg, theta2_deg, r_inner, r_outer, n_pts=32):
    """Build a smooth annular sector polygon."""
    t_out = np.deg2rad(np.linspace(theta1_deg, theta2_deg, n_pts))
    t_in = np.deg2rad(np.linspace(theta2_deg, theta1_deg, n_pts))
    xs = np.concatenate([r_outer * np.cos(t_out), r_inner * np.cos(t_in)])
    ys = np.concatenate([r_outer * np.sin(t_out), r_inner * np.sin(t_in)])
    return np.column_stack([xs, ys])


def _chord_ribbon(a1, a2, b1, b2, r=0.935, ctrl_scale=0.14):
    """Build a cubic Bezier chord ribbon connecting two angular arcs."""
    ra1, ra2 = np.deg2rad(a1), np.deg2rad(a2)
    rb1, rb2 = np.deg2rad(b1), np.deg2rad(b2)
    p0 = (r * np.cos(ra1), r * np.sin(ra1))
    p1 = (r * np.cos(ra2), r * np.sin(ra2))
    q0 = (r * np.cos(rb1), r * np.sin(rb1))
    q1 = (r * np.cos(rb2), r * np.sin(rb2))

    # Mid-angles for gentle inward pull toward origin
    ca = (r * ctrl_scale * np.cos(0.5 * (ra1 + ra2)), r * ctrl_scale * np.sin(0.5 * (ra1 + ra2)))
    cb = (r * ctrl_scale * np.cos(0.5 * (rb1 + rb2)), r * ctrl_scale * np.sin(0.5 * (rb1 + rb2)))

    n_arc = 6
    verts = [p0]
    codes = [mpath.Path.MOVETO]

    # Small arc along A
    for t in np.linspace(ra1, ra2, n_arc)[1:]:
        verts.append((r * np.cos(t), r * np.sin(t)))
        codes.append(mpath.Path.LINETO)

    # Curve from p1 to q0
    verts.extend([ca, cb, q0])
    codes.extend([mpath.Path.CURVE4, mpath.Path.CURVE4, mpath.Path.CURVE4])

    # Small arc along B
    for t in np.linspace(rb1, rb2, n_arc)[1:]:
        verts.append((r * np.cos(t), r * np.sin(t)))
        codes.append(mpath.Path.LINETO)

    # Curve from q1 back to p0
    verts.extend([cb, ca, p0])
    codes.extend([mpath.Path.CURVE4, mpath.Path.CURVE4, mpath.Path.CURVE4])

    verts.append(p0)
    codes.append(mpath.Path.CLOSEPOLY)
    return mpath.Path(verts, codes)


def _generate_qq_series(rng):
    """Synthesize four dense QQ curves matching the silhouette in panel a."""
    n = 1800
    # Log-uniform expected tail density mirroring real GWAS QQ plots
    p_exp = np.linspace(0.5 / n, 1.0 - 0.5 / n, n)
    x_base = -np.log10(p_exp)
    x_sort = np.sort(x_base)
    # Scale tail up to ~7.5
    tail_idx = np.arange(n)
    x_high = 3.2 + 4.25 * (np.linspace(0, 1, 280) ** 1.35)
    x = np.unique(np.sort(np.concatenate([x_sort[x_sort < 3.5], x_high])))

    def make_curve(start, amp, power, jitter_scale, extra_pts):
        y = x.copy()
        m = x > start
        y[m] += amp * ((x[m] - start) ** power)
        y = y + rng.normal(0, jitter_scale, size=len(x)) * (0.15 + 0.85 * np.clip((x - 3.0) / 4.0, 0, 1))
        y = np.maximum.accumulate(np.clip(y, 0.0, 38.0))
        # Add sparse extreme tail points for authentic GWAS look
        ex = np.array([px for px, _ in extra_pts], dtype=float)
        ey = np.array([py for _, py in extra_pts], dtype=float)
        return np.concatenate([x, ex]), np.concatenate([y, ey])

    # M1: Albumin-like (stays low, slight uptick to ~8.8)
    s1 = make_curve(5.6, 0.8, 1.15, 0.08, [(5.7, 6.2), (6.0, 6.5), (6.3, 6.9), (6.7, 7.2), (7.1, 7.8)])
    # M2: TC-like (rises sharply around x=4.5, steps to ~22)
    s2 = make_curve(
        4.35, 3.1, 1.55, 0.14,
        [(4.75, 11.4), (4.9, 13.0), (5.05, 13.8), (5.2, 14.3), (5.45, 15.6),
         (5.65, 18.2), (5.9, 19.3), (6.2, 20.4), (6.6, 22.8), (7.25, 29.8)],
    )
    # Trim continuous base of s2 so upper points look steppy/sparse like reference
    keep2 = (s2[0] <= 5.55) | (s2[1] >= 15.0)
    s2 = (s2[0][keep2], np.minimum(s2[1][keep2], 31.0))

    # M3: PDW-like (moderate rise from x=5.0 to ~16)
    s3 = make_curve(
        5.0, 1.8, 1.35, 0.12,
        [(5.55, 7.4), (5.75, 8.2), (5.95, 8.9), (6.25, 9.7), (6.5, 11.8), (6.9, 14.0), (7.2, 16.5)],
    )
    keep3 = (s3[0] <= 6.2) | (s3[1] >= 9.2)
    s3 = (s3[0][keep3], np.minimum(s3[1][keep3], 22.0))

    # M4: Bilirubin-Tot-like (steep climb at x=4.6 up to ~25)
    s4 = make_curve(
        4.55, 4.1, 1.52, 0.16,
        [(4.9, 12.1), (5.1, 14.4), (5.3, 17.5), (5.5, 18.4), (5.75, 19.1),
         (6.0, 19.8), (6.35, 21.0), (6.8, 22.8), (7.35, 36.2)],
    )
    keep4 = (s4[0] <= 5.85) | (s4[1] >= 18.8)
    s4 = (s4[0][keep4], np.minimum(s4[1][keep4], 37.0))

    return [s1, s2, s3, s4]


def _build_chord_data(rng):
    """Build exact 18 nodes, 19 indicators, 26 conditions, and 135 interaction pairs."""
    nodes = [
        ("节点01", 14, [(1, 11), (5, 2), (2, 1)]),
        ("节点02", 4, [(2, 2), (16, 1), (18, 1)]),
        ("节点03", 2, [(18, 1), (1, 1)]),
        ("节点04", 11, [(4, 9), (1, 1), (3, 1)]),
        ("节点05", 10, [(7, 7), (8, 2), (4, 1)]),
        ("节点06", 4, [(12, 3), (3, 1)]),
        ("节点07", 13, [(3, 12), (4, 1)]),
        ("节点08", 3, [(14, 2), (9, 1)]),
        ("节点09", 3, [(9, 2), (14, 1)]),
        ("节点10", 4, [(10, 3), (17, 1)]),
        ("节点11", 2, [(15, 1), (17, 1)]),
        ("节点12", 2, [(17, 1), (15, 1)]),
        ("节点13", 22, [(0, 18), (6, 2), (2, 1), (11, 1)]),
        ("节点14", 3, [(2, 2), (6, 1)]),
        ("节点15", 9, [(2, 7), (5, 2)]),
        ("节点16", 18, [(2, 6), (5, 5), (18, 3), (0, 2), (11, 2)]),
        ("节点17", 6, [(11, 4), (0, 1), (13, 1)]),
        ("节点18", 5, [(13, 3), (16, 2)]),
    ]
    # Verify exact sum = 135
    total_pairs = sum(cnt for _, cnt, _ in nodes)
    assert total_pairs == 135, f"Expected 135 pairs, got {total_pairs}"

    env_names = [
        "基准周期", "载荷等级 A", "模式 B1", "输入源 C", "能耗比 D",
        "观测频次", "巡检速率", "波动指标", "切换时长", "终端负载",
        "协同次数", "静默时段", "基础配比", "冷却流量", "高强度态",
        "峰值流量", "区域指数", "启动响应", "通信占比", "常规配比",
        "爬坡工况", "干态系数", "高频交互", "中等强度", "稳态时长",
        "热态输入",
    ]
    # Counts descending-ish like reference (sum = 135)
    env_counts = [
        18, 10, 9, 8, 7, 6, 6, 6, 6, 5,
        5, 5, 5, 5, 5, 5, 4, 4, 3, 3,
        3, 2, 2, 1, 1, 1,
    ]
    assert sum(env_counts) == 135, f"Expected 135 env pairs, got {sum(env_counts)}"

    trait_names = [
        "指标 M1", "指标 M2", "指标 M3", "指标 M4", "指标 M5",
        "指标 M6", "指标 M7", "指标 M8", "指标 M9", "指标 M10",
        "指标 M11", "指标 M12", "指标 M13", "指标 M14", "指标 M15",
        "指标 M16", "指标 M17", "指标 M18", "指标 M19",
    ]

    # Build flat list of (node_idx, node_slot, trait_idx)
    node_slots = []
    for ni, (_, _, t_specs) in enumerate(nodes):
        slot = 0
        for t_idx, cnt in t_specs:
            for _ in range(cnt):
                node_slots.append((ni, slot, t_idx))
                slot += 1

    # Assign each pair to an environment slot evenly / pseudorandomly
    env_pool = []
    for ei, ec in enumerate(env_counts):
        env_pool.extend([ei] * ec)
    rng.shuffle(env_pool)

    # Track slot index within each env sector
    env_next = [0] * len(env_counts)
    pairs = []
    for (ni, n_slot, t_idx), ei in zip(node_slots, env_pool):
        e_slot = env_next[ei]
        env_next[ei] += 1
        pairs.append((ni, n_slot, ei, e_slot, t_idx))

    return nodes, env_names, env_counts, trait_names, pairs


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20250411)
    pal = _get_colors()

    fig = plt.figure(figsize=(10.5, 8.42), dpi=240, facecolor="#FFFFFF")

    # =========================================================================
    # Panel a: QQ Plot (top-left)
    # =========================================================================
    ax_a = fig.add_axes([0.072, 0.728, 0.244, 0.242], facecolor="#FFFFFF")
    # Confidence band around y=x
    x_ci = np.linspace(0.0, 7.6, 200)
    ci_half = 0.04 + 0.015 * x_ci + 0.045 * np.maximum(0.0, x_ci - 4.2) ** 1.95
    ax_a.fill_between(x_ci, x_ci - ci_half * 0.55, x_ci + ci_half * 1.15, color="#E2E2E2", alpha=0.95, zorder=1)
    ax_a.plot([0, 8.0], [0, 8.0], linestyle="--", color="#000000", linewidth=1.25, zorder=2)

    qq_series = _generate_qq_series(rng)
    qq_labels = ["指标 M1", "指标 M5", "指标 M13", "指标 M9"]
    for idx, ((qx, qy), lbl) in enumerate(zip(qq_series, qq_labels)):
        ax_a.scatter(qx, qy, s=4.8, color=pal["qq"][idx], edgecolors="none", alpha=0.95, zorder=3 + idx * 0.1, rasterized=False)

    ax_a.set_xlim(-0.15, 8.15)
    ax_a.set_ylim(-0.2, 38.5)
    ax_a.set_xticks([0, 2, 4, 6, 8])
    ax_a.set_yticks([0, 10, 20, 30])
    ax_a.set_xlabel(r"理论期望 $-\log_{10}(P)$", fontsize=8.8, labelpad=3.5)
    ax_a.set_ylabel(r"实测观测 $-\log_{10}(P)$", fontsize=8.8, labelpad=4.0)
    ax_a.tick_params(axis="both", labelsize=7.5, length=3, width=0.8, pad=2.5)
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_linewidth(0.85)
    ax_a.spines["bottom"].set_linewidth(0.85)

    # Custom legend in upper-left of panel a
    leg_handles_a = [
        Line2D([0], [0], color="#000000", lw=1.25, ls="--", label="零假设 ($y = x$)"),
        mpatches.Patch(facecolor="#E2E2E2", edgecolor="#C4C4C4", lw=0.6, label="95% 置信区间"),
    ]
    for idx, lbl in enumerate(qq_labels):
        leg_handles_a.append(
            Line2D([0], [0], marker="o", color="none", markerfacecolor=pal["qq"][idx],
                   markersize=4.6, label=lbl)
        )
    ax_a.legend(
        handles=leg_handles_a, loc="upper left", frameon=False,
        fontsize=7.0, handlelength=1.7, handletextpad=0.5, labelspacing=0.32,
        borderaxespad=0.35,
    )

    # =========================================================================
    # Panel b: Manhattan Plot (top-right)
    # =========================================================================
    ax_b = fig.add_axes([0.418, 0.728, 0.562, 0.242], facecolor="#FFFFFF")

    seg_lengths = np.array([
        245, 240, 198, 189, 179, 169, 158, 145, 136, 133,
        134, 132, 112, 105, 99, 89, 82, 79, 59, 63, 47, 50,
    ], dtype=float)
    seg_starts = np.concatenate([[0.0], np.cumsum(seg_lengths[:-1])])
    seg_centers = seg_starts + seg_lengths * 0.5
    total_len = float(np.sum(seg_lengths))

    # Background dense points for each segment (solid alternating bands like reference)
    bg_x_odd, bg_y_odd = [], []
    bg_x_even, bg_y_even = [], []
    for s_idx in range(22):
        n_pts = int(seg_lengths[s_idx] * 4.5)
        px = seg_starts[s_idx] + rng.uniform(0.5, seg_lengths[s_idx] - 0.5, size=n_pts)
        # Exponential null distribution with dense lower band up to ~7.5
        py = rng.exponential(scale=1.25, size=n_pts)
        py = np.clip(py, 0.0, 7.65)
        if s_idx % 2 == 0:
            bg_x_odd.append(px)
            bg_y_odd.append(py)
        else:
            bg_x_even.append(px)
            bg_y_even.append(py)

    # Extra minor sub-threshold bumps along segments
    sub_peaks = [(2, 10.5), (5, 12.2), (8, 9.8), (11, 14.5), (12, 15.8), (14, 11.4), (15, 12.0), (17, 9.2), (20, 10.2)]
    sub_peak_x, sub_peak_y = [], []
    for s_idx, ph in sub_peaks:
        cx = seg_starts[s_idx] + rng.uniform(0.25, 0.75) * seg_lengths[s_idx]
        cnt = rng.integers(5, 10)
        sub_peak_x.append(cx + rng.normal(0, 2.2, size=cnt))
        sub_peak_y.append(np.linspace(4.5, ph, cnt) + rng.normal(0, 0.4, size=cnt))

    ax_b.scatter(np.concatenate(bg_x_odd), np.concatenate(bg_y_odd), s=4.0,
                 color=pal["mh_odd"], edgecolors="none", alpha=0.95, zorder=2)
    ax_b.scatter(np.concatenate(bg_x_even), np.concatenate(bg_y_even), s=4.0,
                 color=pal["mh_even"], edgecolors="none", alpha=0.95, zorder=2)

    # Plot sub-peaks above threshold in peak color
    spx = np.concatenate(sub_peak_x)
    spy = np.concatenate(sub_peak_y)
    m_above_sub = spy >= 8.0
    ax_b.scatter(spx[m_above_sub], spy[m_above_sub], s=2.8, color=pal["mh_peak"], edgecolors="none", zorder=4)

    # 18 main labeled signal spikes matching exact Manhattan silhouette
    # (label, seg_idx_1based, frac_in_seg, max_y, dx_text, dy_text, use_leader, rot_deg)
    spikes = [
        ("节点01", 1, 0.25, 29.0, 0, 1.5, True, 90),
        ("节点02", 1, 0.47, 13.5, 18, 3.0, True, 90),
        ("节点03", 1, 0.68, 11.2, 65, 3.2, True, 90),
        ("节点04", 2, 0.85, 60.5, -55, 8.2, True, 90),
        ("节点05", 2, 0.96, 30.8, 35, 3.5, False, 90),
        ("节点06", 3, 0.65, 15.8, 40, 4.0, True, 90),
        ("节点07", 4, 0.36, 56.2, 0, 6.2, True, 90),
        ("节点08", 6, 0.82, 46.5, 0, 7.2, True, 90),
        ("节点09", 9, 0.68, 19.2, 0, 4.8, True, 90),
        ("节点10", 10, 0.42, 23.8, 2, 5.2, True, 90),
        ("节点11", 11, 0.82, 13.0, 8, 5.2, True, 90),
        ("节点12", 16, 0.28, 16.2, -165, 9.5, True, 90),
        ("节点13", 17, 0.60, 60.2, -150, 9.5, True, 90),
        ("节点14", 17, 0.72, 17.5, -26, 4.2, True, 90),
        ("节点15", 19, 0.42, 16.8, -50, 5.8, True, 90),
        ("节点16", 19, 0.62, 40.2, -62, 4.5, True, 90),
        ("节点17", 19, 0.78, 37.5, 18, 4.8, True, 90),
        ("节点18", 22, 0.30, 23.0, -35, 6.2, True, 90),
    ]

    pk_x_all, pk_y_all = [], []
    for lbl, seg1, frac, max_y, dx, dy, use_leader, rot in spikes:
        cx = seg_starts[seg1 - 1] + frac * seg_lengths[seg1 - 1]
        # Dense vertical spike tower
        n_sp = int(max_y * 1.15)
        ys = np.concatenate([
            rng.uniform(8.05, max_y * 0.78, size=max(5, int(n_sp * 0.7))),
            np.linspace(max_y * 0.78, max_y, max(4, int(n_sp * 0.3))),
        ])
        xs = cx + rng.normal(0.0, 1.8, size=len(ys))
        xs[-1] = cx
        ys[-1] = max_y
        pk_x_all.append(xs)
        pk_y_all.append(ys)

        tx = cx + dx
        ty = max_y + dy
        if use_leader:
            ax_b.annotate(
                lbl, xy=(cx, max_y + 0.6), xytext=(tx, ty),
                rotation=rot, ha="center", va="bottom",
                fontsize=6.6, color="#111111",
                arrowprops=dict(arrowstyle="-", color="#333333", lw=0.6, shrinkA=1.0, shrinkB=0.5),
                zorder=6,
            )
        else:
            ax_b.text(tx, ty, lbl, rotation=rot, ha="center", va="bottom", fontsize=6.6, color="#111111", zorder=6)

    ax_b.scatter(np.concatenate(pk_x_all), np.concatenate(pk_y_all), s=3.4,
                 color=pal["mh_peak"], edgecolors="none", alpha=0.95, zorder=5)

    # Significance threshold line
    ax_b.axhline(8.0, color="#000000", linestyle="-.", linewidth=0.95, zorder=4)

    tick_nums = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 16, 18, 20]
    ax_b.set_xticks([seg_centers[k - 1] for k in tick_nums])
    ax_b.set_xticklabels([str(k) for k in tick_nums], fontsize=7.4)
    ax_b.set_yticks([0, 20, 40, 60])
    ax_b.set_yticklabels(["0", "20", "40", "60"], fontsize=7.4)
    ax_b.set_xlim(-18, total_len + 18)
    ax_b.set_ylim(0, 75.5)
    ax_b.set_xlabel("分段编号", fontsize=8.8, labelpad=3.5)
    ax_b.set_ylabel(r"$-\log_{10}(P)$", fontsize=8.8, labelpad=4.0)
    ax_b.tick_params(axis="both", length=3, width=0.8, pad=2.5)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.85)
    ax_b.spines["bottom"].set_linewidth(0.85)

    # =========================================================================
    # Panel c: Chord Diagram (bottom)
    # =========================================================================
    ax_c = fig.add_axes([0.162, 0.008, 0.562, 0.662], facecolor="#FFFFFF")
    ax_c.set_aspect("equal")
    ax_c.axis("off")

    nodes, env_names, env_counts, trait_names, pairs = _build_chord_data(rng)

    # Angular spans matching reference upper (nodes) & lower (environments) semicircles
    upper_start, upper_end = 179.0, 1.0  # clockwise
    upper_gap = 0.85
    n_nodes = len(nodes)
    upper_avail = (upper_start - upper_end) - upper_gap * (n_nodes - 1)
    upper_unit = upper_avail / 135.0

    node_arcs = []  # (start_deg_hi, end_deg_lo)
    node_slot_angles = []  # per node: list of (a_hi, a_lo)
    cur = upper_start
    for lbl, cnt, t_specs in nodes:
        span = cnt * upper_unit
        a_hi, a_lo = cur, cur - span
        node_arcs.append((a_hi, a_lo, lbl, t_specs))
        # Divide into cnt sub-slots
        sub = []
        s_cur = a_hi
        for _ in range(cnt):
            sub.append((s_cur, s_cur - upper_unit))
            s_cur -= upper_unit
        node_slot_angles.append(sub)
        cur = a_lo - upper_gap

    lower_start, lower_end = 183.0, 357.0  # counter-clockwise
    lower_gap = 0.42
    n_envs = len(env_counts)
    lower_avail = (lower_end - lower_start) - lower_gap * (n_envs - 1)
    lower_unit = lower_avail / 135.0

    env_arcs = []
    env_slot_angles = []
    cur = lower_start
    for ei, ec in enumerate(env_counts):
        span = ec * lower_unit
        e_lo, e_hi = cur, cur + span
        env_arcs.append((e_lo, e_hi))
        sub = []
        s_cur = e_lo
        for _ in range(ec):
            sub.append((s_cur, s_cur + lower_unit))
            s_cur += lower_unit
        env_slot_angles.append(sub)
        cur = e_hi + lower_gap

    # 1. Draw ribbons first (behind inner ring edges)
    # Shuffle draw order slightly so colors interweave authentically
    draw_order = np.arange(len(pairs))
    rng.shuffle(draw_order)
    for idx in draw_order:
        ni, n_slot, ei, e_slot, t_idx = pairs[idx]
        a1, a2 = node_slot_angles[ni][n_slot]
        b1, b2 = env_slot_angles[ei][e_slot]
        # Inset slightly inside slot to keep crisp ribbon edges
        path = _chord_ribbon(a1, a2, b1, b2, r=0.935, ctrl_scale=0.16)
        patch = mpatches.PathPatch(
            path,
            facecolor=pal["traits"][t_idx],
            edgecolor=pal["traits"][t_idx],
            linewidth=0.22,
            alpha=0.88,
            zorder=1,
        )
        ax_c.add_patch(patch)

    # 2. Draw upper semicircle outer gray ring + inner trait-colored ring + radial labels
    for ni, (a_hi, a_lo, lbl, t_specs) in enumerate(node_arcs):
        # Outer gray band
        gray_poly = _arc_wedge(a_lo, a_hi, 1.015, 1.055, n_pts=max(12, int((a_hi - a_lo) * 2.0)))
        ax_c.add_patch(mpatches.Polygon(gray_poly, closed=True, facecolor=pal["ring_gray"], edgecolor="none", zorder=3))

        # Inner trait-stacked segments
        s_cur = a_hi
        for t_idx, cnt in t_specs:
            t_span = cnt * upper_unit
            t_lo = s_cur - t_span
            seg_poly = _arc_wedge(t_lo, s_cur, 0.932, 0.996, n_pts=max(8, int(t_span * 1.8)))
            ax_c.add_patch(mpatches.Polygon(seg_poly, closed=True, facecolor=pal["traits"][t_idx], edgecolor="none", zorder=3))
            s_cur = t_lo

        # Radial label outside gray band with clean non-overlapping angular targets
        mid_deg = 0.5 * (a_hi + a_lo)
        target_angles = {
            1: 161.2, 2: 154.0,
            7: 104.5, 8: 98.5, 9: 92.8, 10: 87.2, 11: 81.5,
            16: mid_deg - 0.5, 17: mid_deg - 1.0,
        }
        lbl_deg = target_angles.get(ni, mid_deg)
        rad = np.deg2rad(lbl_deg)
        r_lbl = 1.082
        lx, ly = r_lbl * np.cos(rad), r_lbl * np.sin(rad)
        if lbl_deg > 118.0:
            rot = lbl_deg - 180.0
            ha = "right"
        else:
            rot = lbl_deg
            ha = "left"
        ax_c.text(
            lx, ly, lbl, rotation=rot, rotation_mode="anchor",
            ha=ha, va="center", fontsize=6.9, color="#1D1D1D", zorder=4,
        )

    # 3. Draw lower semicircle environment ring
    for ei, (e_lo, e_hi) in enumerate(env_arcs):
        env_poly = _arc_wedge(e_lo, e_hi, 0.932, 1.002, n_pts=max(8, int((e_hi - e_lo) * 1.6)))
        ax_c.add_patch(mpatches.Polygon(env_poly, closed=True, facecolor=pal["envs"][ei], edgecolor="none", zorder=3))

    ax_c.set_xlim(-1.34, 1.34)
    ax_c.set_ylim(-1.08, 1.36)

    # =========================================================================
    # Panel Letters (a, b, c) & Left Summary Annotations
    # =========================================================================
    fig.text(0.012, 0.978, "a", fontsize=13.5, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.362, 0.978, "b", fontsize=13.5, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.012, 0.680, "c", fontsize=13.5, fontweight="bold", ha="left", va="top", color="#000000")

    fig.text(0.014, 0.525, "18 个关键节点\n19 项响应指标", fontsize=8.8, ha="left", va="center",
             linespacing=1.45, color="#1A1A1A")
    fig.text(0.014, 0.255, "135 组节点-工况\n交互对", fontsize=8.8, ha="left", va="center",
             linespacing=1.45, color="#1A1A1A")
    fig.text(0.014, 0.036, "26 项外部工况", fontsize=8.8, ha="left", va="center", color="#1A1A1A")

    # =========================================================================
    # Right Two-Column Legends for Panel c (Traits & Environments)
    # =========================================================================
    ax_leg = fig.add_axes([0.742, 0.045, 0.246, 0.605], facecolor="none")
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.axis("off")

    # Column 1: 响应指标 (19)
    ax_leg.text(0.04, 0.972, "响应指标", fontsize=9.8, ha="left", va="top", color="#000000")
    y_top = 0.916
    y_step = 0.0322
    sw_w, sw_h = 0.056, 0.0235
    for i, t_name in enumerate(trait_names):
        y0 = y_top - i * y_step
        ax_leg.add_patch(mpatches.Rectangle((0.04, y0), sw_w, sw_h, facecolor=pal["traits"][i], edgecolor="none"))
        ax_leg.text(0.112, y0 + sw_h * 0.48, t_name, fontsize=7.6, ha="left", va="center", color="#1A1A1A")

    # Column 2: 外部工况 (26)
    ax_leg.text(0.515, 0.972, "外部工况", fontsize=9.6, ha="left", va="top", color="#000000")
    for i, e_name in enumerate(env_names):
        y0 = y_top - i * y_step
        ax_leg.add_patch(mpatches.Rectangle((0.515, y0), sw_w, sw_h, facecolor=pal["envs"][i], edgecolor="none"))
        ax_leg.text(0.587, y0 + sw_h * 0.48, e_name, fontsize=7.6, ha="left", va="center", color="#1A1A1A")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
