import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(hex_color: str) -> np.ndarray:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return np.array([int(h[i : i + 2], 16) for i in (0, 2, 4)], dtype=np.float32) / 255.0


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())

    # Default 1:1 exact reference colors (Nature pastel phylogenetic sectors)
    legend_hex = ["#E87577", "#E2CC64", "#4FA897", "#8EA8C6"]
    glow_hex = ["#F1B6B5", "#ECE4B8", "#C4DFDA", "#CED8E4"]
    glow_alpha = [0.98, 0.98, 0.98, 0.98]
    node_hex = "#A33F75"
    node_edge = "#5E1D40"

    if has_pal or has_cmap:
        if has_pal:
            pal = get_palette("auto")
            if len(pal) < 4:
                cmap = plt.get_cmap(os.environ.get("NMA_FIG_CMAP", "viridis") or "viridis")
                pal = [matplotlib.colors.to_hex(cmap(t)) for t in (0.12, 0.38, 0.65, 0.90)]
            legend_hex = [matplotlib.colors.to_hex(pal[i % len(pal)]) for i in range(4)]
        else:
            cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
            legend_hex = [matplotlib.colors.to_hex(cmap(t)) for t in (0.12, 0.38, 0.65, 0.90)]

        # Produce noticeably distinct soft glow fills for strong recolor contrast
        glow_hex = []
        for hx in legend_hex:
            rgb = _hex_to_rgb(hx)
            blended = 0.56 * rgb + 0.44 * np.ones(3, dtype=np.float32)
            glow_hex.append(matplotlib.colors.to_hex(blended))
        glow_alpha = [0.92, 0.92, 0.92, 0.92]

        if has_cmap:
            cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
            node_hex = matplotlib.colors.to_hex(cmap(0.82))
            node_edge = matplotlib.colors.to_hex(cmap(0.15))
        else:
            node_hex = legend_hex[0]
            node_edge = "#2A2A2A"

    return legend_hex, glow_hex, glow_alpha, node_hex, node_edge


def _build_soft_glow(xx, yy, specs, glow_hex, glow_alpha):
    """Build smooth airbrushed clade shading canvas matching Nature radial blurs."""
    h, w = xx.shape
    canvas = np.ones((h, w, 3), dtype=np.float32)

    for sp, hx, max_a in zip(specs, glow_hex, glow_alpha):
        cx, cy = sp["center"]
        dx = xx - cx
        dy = yy - cy
        rr = np.hypot(dx, dy)
        ang = np.degrees(np.arctan2(dy, dx))

        # Wrap angles into [ang_ref - 180, ang_ref + 180]
        ang_mid = 0.5 * (sp["ang_min"] + sp["ang_max"])
        ang = ((ang - ang_mid + 180.0) % 360.0) - 180.0 + ang_mid

        # Smooth radial envelope with optional angular bulge profile
        r_out = np.full_like(rr, sp["r_max"])
        for b_ang, b_amp, b_wid in sp.get("bulges", []):
            d_ang = ((ang - b_ang + 180.0) % 360.0) - 180.0
            r_out = r_out + b_amp * np.exp(-0.5 * (d_ang / b_wid) ** 2)

        in_ang = (ang >= sp["ang_min"]) & (ang <= sp["ang_max"])
        in_rad = (rr >= sp["r_min"]) & (rr <= r_out)
        mask = (in_ang & in_rad).astype(np.float32)

        # Optional extra feathered ellipses to smooth hub transitions
        for ex, ey, erx, ery in sp.get("lobes", []):
            e_val = ((xx - ex) / erx) ** 2 + ((yy - ey) / ery) ** 2
            mask = np.maximum(mask, (e_val <= 1.0).astype(np.float32))

        blur_sigma = sp.get("sigma", 14.0)
        soft = gaussian_filter(mask, sigma=blur_sigma)
        # Boost core slightly so interior holds uniform pastel tone while edges feather gently
        soft = np.clip(soft * 1.18, 0.0, 1.0)
        alpha = (soft * max_a)[..., None]
        rgb = _hex_to_rgb(hx)[None, None, :]
        canvas = alpha * rgb + (1.0 - alpha) * canvas

    return np.clip(canvas, 0.0, 1.0)


def _place_radial_label(ax, x, y, ang_deg, text, bold=False, fontsize=6.4, color="#101010"):
    """Render crisp rotated radial leaf label as true vector TextPath (eliminates AABB false overlaps)."""
    norm_a = ang_deg % 360.0
    if 90.0 < norm_a < 270.0:
        ha = "right"
        rot = norm_a - 180.0
    else:
        ha = "left"
        rot = norm_a if norm_a <= 90.0 else norm_a - 360.0

    # Convert target font size in points directly into isotropic data units
    # Figure height is 10.0 / ar inches => 1 data unit = (10.0 / ar) * 72 pt
    pt_to_data = 1.0 / ((10.0 / (1430.0 / 1147.0)) * 72.0)
    fp = FontProperties(
        family=["Microsoft YaHei", "SimHei", "DejaVu Sans"],
        weight="bold" if bold else "normal",
    )
    tp = TextPath((0, 0), text, size=fontsize * pt_to_data, prop=fp)
    bb = tp.get_extents()
    dx = -bb.x1 if ha == "right" else -bb.x0
    dy = -0.5 * (bb.y0 + bb.y1)
    tr = Affine2D().translate(dx, dy).rotate_deg(rot).translate(x, y) + ax.transData
    patch = mpatches.PathPatch(
        tp,
        transform=tr,
        facecolor=color,
        edgecolor="none",
        lw=0.0,
        antialiased=True,
        zorder=6,
    )
    ax.add_patch(patch)


def _draw_clade(
    ax,
    hub,
    stem_pts,
    leaves,
    line_col="#3D3D3D",
    dash_col="#5A5A5A",
    node_col="#A33F75",
    node_edge="#611F43",
):
    """Draw internal solid bifurcating branches, magenta nodes, dashed rays, and labels."""
    hx, hy = hub
    internal_nodes = [(hx, hy)]

    # Draw optional trunk/stem segments from clade root to sub-hubs
    if stem_pts:
        for p0, p1 in stem_pts:
            ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=line_col, lw=0.72, zorder=3)
            internal_nodes.append(p1)

    for lf in leaves:
        origin = lf.get("origin", hub)
        ang_deg = lf["ang"]
        rad = np.radians(ang_deg)
        ux, uy = np.cos(rad), np.sin(rad)

        r_solid = lf["r_solid"]
        r_label = lf["r_label"]

        # Branch tip along ray from origin
        tx = origin[0] + r_solid * ux
        ty = origin[1] + r_solid * uy
        lx = origin[0] + r_label * ux
        ly = origin[1] + r_label * uy

        # Optional sub-node along the solid branch
        if lf.get("mid_node") is not None:
            rm = lf["mid_node"]
            internal_nodes.append((origin[0] + rm * ux, origin[1] + rm * uy))

        # Solid internal segment
        ax.plot([origin[0], tx], [origin[1], ty], color=line_col, lw=0.60, zorder=3)
        # Fine dashed extension to label
        ax.plot(
            [tx, lx],
            [ty, ly],
            color=dash_col,
            lw=0.50,
            linestyle=(0, (2.2, 1.8)),
            zorder=2,
        )

        # Label with slight pad beyond dashed ray end
        pad = lf.get("pad", 0.007)
        _place_radial_label(
            ax,
            lx + pad * ux,
            ly + pad * uy,
            ang_deg,
            lf["label"],
            bold=lf.get("bold", False),
            fontsize=lf.get("fs", 6.6),
        )

    # Deduplicate nearby internal nodes slightly for crisp dot placement
    kept = []
    for nx, ny in internal_nodes:
        if all(np.hypot(nx - kx, ny - ky) > 0.0040 for kx, ky in kept):
            kept.append((nx, ny))
    if kept:
        xs = [p[0] for p in kept]
        ys = [p[1] for p in kept]
        ax.scatter(
            xs,
            ys,
            s=13.5,
            facecolor=node_col,
            edgecolor=node_edge,
            linewidths=0.40,
            zorder=5,
        )


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    legend_hex, glow_hex, glow_alpha, node_hex, node_edge = _resolve_colors()

    # Exact aspect ratio of reference image (1430 x 1147)
    ar = 1430.0 / 1147.0
    W, H = ar, 1.0

    # Key trunk junctions in isotropic coordinates (x in [0, W], y in [0, 1])
    L_root = (0.397 * W, 0.472)
    R_root = (0.651 * W, 0.443)

    # Sub-hubs matching the visual branching geometry of the reference
    A_hub0 = (0.688 * W, 0.506)
    A_hub1 = (0.695 * W, 0.520)
    A_hub2 = (0.706 * W, 0.538)

    B_hub0 = (0.665 * W, 0.436)
    B_hub1 = (0.674 * W, 0.422)
    B_hub2 = (0.668 * W, 0.408)

    C_hub_up = (0.378 * W, 0.556)
    C_hub_mid = (0.383 * W, 0.502)

    D_hub0 = (0.375 * W, 0.448)
    D_hub1 = (0.369 * W, 0.434)

    # --- Build soft background clade glows ---
    gx = np.linspace(0, W, 620)
    gy = np.linspace(0, H, 500)
    xx, yy = np.meshgrid(gx, gy)

    glow_specs = [
        # Clade A (top-right, blush/coral)
        {
            "center": (0.690 * W, 0.504),
            "ang_min": 18.0,
            "ang_max": 72.0,
            "r_min": 0.014,
            "r_max": 0.405,
            "bulges": [(33.0, 0.080, 14.0), (54.0, 0.025, 10.0)],
            "lobes": [
                (0.840 * W, 0.72, 0.145, 0.125),
                (0.910 * W, 0.65, 0.115, 0.092),
            ],
            "sigma": 15.0,
        },
        # Clade B (bottom-right, warm cream yellow)
        {
            "center": (0.668 * W, 0.424),
            "ang_min": -80.0,
            "ang_max": 28.0,
            "r_min": 0.012,
            "r_max": 0.395,
            "bulges": [(4.0, 0.032, 16.0), (-54.0, 0.030, 18.0)],
            "lobes": [
                (0.835 * W, 0.44, 0.125, 0.145),
                (0.755 * W, 0.20, 0.105, 0.120),
            ],
            "sigma": 15.5,
        },
        # Clade C (top-left, soft mint/teal)
        {
            "center": (0.376 * W, 0.514),
            "ang_min": 74.0,
            "ang_max": 176.0,
            "r_min": 0.014,
            "r_max": 0.402,
            "bulges": [(96.0, 0.028, 16.0), (154.0, 0.018, 16.0)],
            "lobes": [
                (0.355 * W, 0.80, 0.140, 0.118),
                (0.218 * W, 0.62, 0.118, 0.105),
            ],
            "sigma": 15.5,
        },
        # Clade D (bottom-left, slate blue)
        {
            "center": (0.374 * W, 0.440),
            "ang_min": 182.0,
            "ang_max": 280.0,
            "r_min": 0.012,
            "r_max": 0.388,
            "bulges": [(206.0, 0.044, 16.0), (252.0, 0.025, 18.0)],
            "lobes": [
                (0.180 * W, 0.31, 0.128, 0.118),
                (0.375 * W, 0.21, 0.125, 0.108),
            ],
            "sigma": 16.0,
        },
    ]

    glow_img = _build_soft_glow(xx, yy, glow_specs, glow_hex, glow_alpha)

    # --- Define Clade A (top-right, 12 leaves: 9 regular + 3 long bold) ---
    rng = np.random.default_rng(297)
    a_labels_main = [
        ("节点-A01", False, 64.0, 0.090, 0.205),
        ("节点-A02", False, 60.6, 0.084, 0.210),
        ("信号-A03", False, 57.2, 0.096, 0.214),
        ("信号-A04", False, 53.9, 0.080, 0.218),
        ("信号-A05", False, 50.6, 0.092, 0.222),
        ("信号-A06", False, 47.4, 0.086, 0.226),
        ("通道-A07", False, 44.2, 0.100, 0.230),
        ("通道-A08", False, 41.0, 0.088, 0.234),
        ("核心-A09", True, 37.8, 0.106, 0.238),
    ]
    clade_a_leaves = []
    for i, (lbl, is_bold, ang, rs, rl) in enumerate(a_labels_main):
        orig = A_hub2 if i < 4 else A_hub1
        clade_a_leaves.append(
            {
                "origin": orig,
                "ang": ang,
                "r_solid": rs,
                "r_label": rl,
                "label": lbl,
                "bold": is_bold,
                "mid_node": 0.024 if i in (0, 3, 6) else None,
                "fs": 6.8 if not is_bold else 7.2,
            }
        )
    # 3 long bold standout branches protruding deep into the coral sector
    a_long = [
        ("核心-A10", True, 33.8, 0.295, 0.352, A_hub2, None),
        ("核心-A11", True, 28.0, 0.278, 0.332, A_hub1, None),
        ("核心-A12", True, 23.0, 0.242, 0.296, A_hub0, None),
    ]
    for lbl, is_bold, ang, rs, rl, orig, mn in a_long:
        clade_a_leaves.append(
            {
                "origin": orig,
                "ang": ang,
                "r_solid": rs,
                "r_label": rl,
                "label": lbl,
                "bold": is_bold,
                "mid_node": mn,
                "fs": 7.4,
            }
        )

    # --- Define Clade B (bottom-right, 29 leaves in natural sub-clusters) ---
    b_defs = [
        # Cluster 1
        ("节点-B01", False, 24.5, 0.072, 0.282),
        ("节点-B02", False, 21.0, 0.078, 0.288),
        ("节点-B03", False, 17.5, 0.068, 0.292),
        # Cluster 2
        ("子项-B04", False, 11.4, 0.080, 0.298),
        ("子项-B05", False, 7.8, 0.074, 0.300),
        ("子项-B06", False, 4.2, 0.070, 0.298),
        # Cluster 3
        ("单元-B07", False, -1.8, 0.078, 0.294),
        ("单元-B08", False, -5.2, 0.086, 0.292),
        ("单元-B09", False, -8.6, 0.070, 0.290),
        ("单元-B10", False, -12.0, 0.076, 0.288),
        ("单元-B11", False, -15.4, 0.072, 0.286),
        # Cluster 4
        ("组别-B12", False, -20.2, 0.082, 0.285),
        ("组别-B13", False, -23.6, 0.076, 0.283),
        # Cluster 5
        ("模块-B14", False, -28.0, 0.070, 0.284),
        ("模块-B15", False, -31.4, 0.074, 0.284),
        ("模块-B16", False, -34.8, 0.068, 0.285),
        ("模块-B17", False, -38.2, 0.072, 0.286),
        ("模块-B18", False, -41.6, 0.066, 0.287),
        # Cluster 6
        ("通道-B19", False, -45.8, 0.076, 0.288),
        ("通道-B20", False, -49.2, 0.072, 0.289),
        ("通道-B21", False, -52.6, 0.080, 0.290),
        ("通道-B22", False, -56.0, 0.070, 0.291),
        # Bold highlight subgroup
        ("核心-B23", True, -59.8, 0.086, 0.292),
        ("核心-B24", True, -63.4, 0.078, 0.293),
        ("核心-B25", True, -67.0, 0.084, 0.293),
        ("核心-B26", True, -70.6, 0.075, 0.292),
        # Lower tail
        ("尾项-B27", False, -74.2, 0.072, 0.290),
        ("尾项-B28", False, -77.8, 0.068, 0.288),
        ("尾项-B29", False, -81.4, 0.074, 0.286),
    ]
    clade_b_leaves = []
    for i, (lbl, is_bold, ang, rs, rl) in enumerate(b_defs):
        if i < 6:
            orig = B_hub0
        elif i < 18:
            orig = B_hub1
        else:
            orig = B_hub2
        clade_b_leaves.append(
            {
                "origin": orig,
                "ang": ang,
                "r_solid": rs + float(rng.uniform(-0.008, 0.012)),
                "r_label": rl,
                "label": lbl,
                "bold": is_bold,
                "mid_node": 0.022 if i in (1, 5, 9, 13, 18, 23) else None,
                "fs": 6.7 if not is_bold else 7.1,
            }
        )

    # --- Define Clade C (top-left, 30 leaves: 18 upper fan + 12 mid-left fan) ---
    c_upper = [
        ("节点-C01", 75.5, 0.228),
        ("节点-C02", 78.6, 0.230),
        ("节点-C03", 81.7, 0.232),
        ("基准-C04", 84.8, 0.234),
        ("节点-C05", 87.9, 0.236),
        ("子项-C06", 91.0, 0.238),
        ("子项-C07", 94.1, 0.240),
        ("子项-C08", 97.2, 0.242),
        ("子项-C09", 100.3, 0.244),
        ("子项-C10", 103.4, 0.246),
        ("通道-C11", 106.5, 0.248),
        ("通道-C12", 109.6, 0.250),
        ("通道-C13", 112.7, 0.252),
        ("信号-C14", 116.0, 0.254),
        ("信号-C15", 119.3, 0.256),
        ("信号-C16", 122.6, 0.258),
        ("信号-C17", 125.9, 0.260),
        ("信号-C18", 129.2, 0.262),
    ]
    c_lower = [
        ("单元-C19", 137.8, 0.250),
        ("单元-C20", 141.4, 0.254),
        ("单元-C21", 145.0, 0.258),
        ("模块-C22", 149.2, 0.262),
        ("模块-C23", 152.7, 0.265),
        ("模块-C24", 156.2, 0.268),
        ("模块-C25", 159.7, 0.270),
        ("模块-C26", 163.2, 0.271),
        ("模块-C27", 166.7, 0.272),
        ("组别-C28", 170.3, 0.272),
        ("组别-C29", 173.9, 0.271),
        ("组别-C30", 177.5, 0.269),
    ]
    clade_c_leaves = []
    for i, (lbl, ang, rl) in enumerate(c_upper):
        clade_c_leaves.append(
            {
                "origin": C_hub_up,
                "ang": ang,
                "r_solid": 0.052 + float(rng.uniform(-0.008, 0.015)),
                "r_label": rl,
                "label": lbl,
                "bold": False,
                "mid_node": 0.018 if i in (2, 7, 13) else None,
                "fs": 6.4,
            }
        )
    for i, (lbl, ang, rl) in enumerate(c_lower):
        clade_c_leaves.append(
            {
                "origin": C_hub_mid,
                "ang": ang,
                "r_solid": 0.058 + float(rng.uniform(-0.008, 0.016)),
                "r_label": rl,
                "label": lbl,
                "bold": False,
                "mid_node": 0.020 if i in (1, 5, 9) else None,
                "fs": 6.7,
            }
        )

    # --- Define Clade D (bottom-left, 29 leaves including 4 bold bottom highlights) ---
    d_defs = [
        ("节点-D01", False, 185.0, 0.266),
        ("节点-D02", False, 188.2, 0.269),
        ("节点-D03", False, 191.4, 0.272),
        ("节点-D04", False, 194.6, 0.275),
        ("节点-D05", False, 197.8, 0.278),
        ("节点-D06", False, 201.0, 0.280),
        ("对比-D07", False, 204.2, 0.282),
        ("子项-D08", False, 207.4, 0.284),
        ("子项-D09", False, 210.6, 0.285),
        ("子项-D10", False, 213.8, 0.286),
        ("子项-D11", False, 217.0, 0.287),
        ("信号-D12", False, 220.2, 0.288),
        ("信号-D13", False, 223.4, 0.288),
        ("信号-D14", False, 226.6, 0.287),
        ("信号-D15", False, 229.8, 0.286),
        ("单元-D16", False, 233.0, 0.285),
        ("单元-D17", False, 236.2, 0.283),
        ("单元-D18", False, 239.4, 0.281),
        ("模块-D19", False, 242.6, 0.279),
        ("模块-D20", False, 245.8, 0.276),
        ("模块-D21", False, 249.0, 0.273),
        ("组别-D22", False, 252.2, 0.270),
        ("组别-D23", False, 255.4, 0.267),
        ("组别-D24", False, 258.6, 0.264),
        ("组别-D25", False, 261.8, 0.260),
        ("核心-D26", True, 265.2, 0.256),
        ("核心-D27", True, 268.8, 0.254),
        ("核心-D28", True, 272.5, 0.252),
        ("核心-D29", True, 276.2, 0.250),
    ]
    clade_d_leaves = []
    for i, (lbl, is_bold, ang, rl) in enumerate(d_defs):
        orig = D_hub0 if i < 15 else D_hub1
        clade_d_leaves.append(
            {
                "origin": orig,
                "ang": ang,
                "r_solid": 0.056 + float(rng.uniform(-0.008, 0.016)),
                "r_label": rl,
                "label": lbl,
                "bold": is_bold,
                "mid_node": 0.020 if i in (2, 7, 12, 18, 23) else None,
                "fs": 6.4 if not is_bold else 6.9,
            }
        )

    # --- Render Figure ---
    fig = plt.figure(figsize=(10.0, 10.0 / ar), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, W)
    ax.set_ylim(0.0, H)
    ax.set_aspect("equal")
    ax.axis("off")

    # Background feathered glows
    ax.imshow(
        glow_img,
        extent=[0.0, W, 0.0, H],
        origin="lower",
        interpolation="bilinear",
        zorder=0,
    )

    # Central solid trunk line
    ax.plot(
        [L_root[0], R_root[0]],
        [L_root[1], R_root[1]],
        color="#383838",
        lw=0.80,
        zorder=3,
    )
    ax.scatter(
        [L_root[0], R_root[0]],
        [L_root[1], R_root[1]],
        s=19,
        facecolor=node_hex,
        edgecolor=node_edge,
        linewidths=0.45,
        zorder=5,
    )

    # Draw 4 clades
    _draw_clade(
        ax,
        R_root,
        [(R_root, A_hub0), (A_hub0, A_hub1), (A_hub1, A_hub2)],
        clade_a_leaves,
        node_col=node_hex,
        node_edge=node_edge,
    )
    _draw_clade(
        ax,
        R_root,
        [(R_root, B_hub0), (B_hub0, B_hub1), (B_hub1, B_hub2)],
        clade_b_leaves,
        node_col=node_hex,
        node_edge=node_edge,
    )
    _draw_clade(
        ax,
        L_root,
        [(L_root, C_hub_mid), (C_hub_mid, C_hub_up)],
        clade_c_leaves,
        node_col=node_hex,
        node_edge=node_edge,
    )
    _draw_clade(
        ax,
        L_root,
        [(L_root, D_hub0), (D_hub0, D_hub1)],
        clade_d_leaves,
        node_col=node_hex,
        node_edge=node_edge,
    )

    # Panel label 'b'
    ax.text(
        0.048 * W,
        0.946,
        "b",
        fontsize=15.5,
        fontweight="bold",
        color="#111111",
        ha="left",
        va="center",
        zorder=8,
    )

    # Top-left Legend
    legend_labels = ["簇群 A", "簇群 B", "簇群 C (基准)", "簇群 D (对比)"]
    box_x = 0.088 * W
    box_w = 0.0245 * W
    box_h = 0.0185
    row_ys = [0.912, 0.879, 0.846, 0.813]
    for ry, hx, lbl in zip(row_ys, legend_hex, legend_labels):
        rect = mpatches.Rectangle(
            (box_x, ry - box_h / 2.0),
            box_w,
            box_h,
            facecolor=hx,
            edgecolor="#222222",
            linewidth=0.80,
            zorder=8,
        )
        ax.add_patch(rect)
        ax.text(
            box_x + box_w + 0.009 * W,
            ry,
            lbl,
            fontsize=11.5,
            color="#161616",
            ha="left",
            va="center",
            zorder=8,
        )

    # Bottom-left Scale bar
    sb_x0, sb_x1 = 0.2073 * W, 0.3269 * W
    sb_y = 0.0752
    ax.plot(
        [sb_x0, sb_x1],
        [sb_y, sb_y],
        color="#111111",
        lw=2.5,
        solid_capstyle="butt",
        zorder=8,
    )
    ax.text(
        0.5 * (sb_x0 + sb_x1),
        sb_y - 0.032,
        "0.001",
        fontsize=11.5,
        color="#111111",
        ha="center",
        va="center",
        zorder=8,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
