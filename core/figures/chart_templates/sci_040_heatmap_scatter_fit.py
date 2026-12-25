"""d00040 — 多条件重复实验 SuperPlot 散点均值对比图（1:1 复刻 Nat Cell Biol）."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
import numpy as np
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    def get_palette(name: str = "auto"):
        return ("#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4")

# --- 字体与渲染设置 ---
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _mix_hex(hex_a: str, hex_b: str, t: float) -> str:
    """按比例 t 混合两个 HEX 颜色（t=0 为 a，t=1 为 b）。"""
    ra, ga, ba = to_rgb(hex_a)
    rb, gb, bb = to_rgb(hex_b)
    r = ra + (rb - ra) * t
    g = ga + (gb - ga) * t
    b = ba + (bb - ba) * t
    return f"#{int(round(r * 255)):02X}{int(round(g * 255)):02X}{int(round(b * 255)):02X}"


def _resolve_colors() -> dict[str, str]:
    """默认 100% 忠实原图森林绿/暖灰配色；环境变量触发 NewMathAgent 实时换色。"""
    use_dynamic = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_dynamic:
        pal = get_palette("auto")
        c1 = pal[0]
        c2 = pal[1] if len(pal) > 1 else pal[0]
        c3 = pal[2] if len(pal) > 2 else c1
        return {
            "raw_dots": _mix_hex(c2, "#D2D4D1", 0.62),
            "raw_dots_alt": _mix_hex(c3, "#BFC2BE", 0.68),
            "batch_dots": c1,
            "batch_edge": _mix_hex(c1, "#1F1F1F", 0.25),
            "mean_bar": _mix_hex(c1, "#111111", 0.68),
            "spine": "#1A1A1A",
            "text": "#111111",
            "bracket": "#1A1A1A",
        }
    return {
        "raw_dots": "#C2C4C1",
        "raw_dots_alt": "#B7BAB6",
        "batch_dots": "#4D8E42",
        "batch_edge": "#3F7736",
        "mean_bar": "#1A1A1A",
        "spine": "#111111",
        "text": "#111111",
        "bracket": "#111111",
    }


def _density_jitter_x(
    y: np.ndarray,
    rng: np.random.Generator,
    max_half_width: float = 0.36,
    bw_factor: float = 0.28,
    power: float = 0.72,
    min_width: float = 0.015,
) -> np.ndarray:
    """按核密度估计缩放水平抖动，复刻 Prism/SuperPlot 有机锥形蜂群轮廓。"""
    kde = gaussian_kde(y, bw_method=bw_factor)
    dens = kde(y)
    d_norm = np.clip(dens / (dens.max() + 1e-12), 0.0, 1.0)
    half_w = min_width + (max_half_width - min_width) * (d_norm ** power)
    # 使用混合分布让核心区饱满且边缘自然收窄，避免生硬矩形边界
    u = rng.uniform(-1.0, 1.0, size=y.shape[0])
    u_edge = np.sign(u) * (np.abs(u) ** 0.78)
    return u_edge * half_w


def _beeswarm_batch_x(
    y_batch: np.ndarray,
    y_raw: np.ndarray,
    rng: np.random.Generator,
    max_half_width: float = 0.33,
    y_tol: float = 0.24,
    min_dx: float = 0.095,
    bw_factor: float = 0.26,
) -> np.ndarray:
    """对批次均值点做按局部密度包络约束的轻量排斥排布，防止高尾点悬空漂出云团。"""
    kde = gaussian_kde(y_raw, bw_method=bw_factor)
    d_max = float(kde(y_raw).max()) + 1e-12
    d_batch = np.clip(kde(y_batch) / d_max, 0.0, 1.0)
    local_hw = 0.03 + (max_half_width - 0.03) * (d_batch ** 0.58)

    order = np.argsort(y_batch)
    xs = np.zeros_like(y_batch, dtype=float)
    placed_x: list[float] = []
    placed_y: list[float] = []

    for idx in order:
        yi = float(y_batch[idx])
        hw = float(local_hw[idx])
        best_x = 0.0
        best_score = 1e9
        candidates = np.linspace(-hw, hw, 37)
        rng.shuffle(candidates)
        for xc in candidates:
            collision = False
            min_dist = 1e9
            for px, py in zip(placed_x, placed_y):
                dy = (yi - py) / y_tol
                dx = (xc - px) / min_dx
                d2 = dx * dx + dy * dy
                if d2 < 1.0:
                    collision = True
                    break
                if d2 < min_dist:
                    min_dist = d2
            score = abs(xc) * 1.15 - (0.04 * min(min_dist, 9.0))
            if not collision and score < best_score:
                best_score = score
                best_x = float(xc)
        if best_score > 1e8:
            best_x = float(rng.uniform(-hw * 0.85, hw * 0.85))
        xs[idx] = best_x
        placed_x.append(best_x)
        placed_y.append(yi)
    return xs


def _generate_superplot_data(seed: int = 202405) -> tuple[list[np.ndarray], list[np.ndarray], list[float]]:
    """合成 5 组多条件观测底层散点与批次均值点，精准复现原图颗粒密度、腰宽与极值。"""
    rng = np.random.default_rng(seed)

    # 5 个条件：高密度细颗粒底层散点（~820-980 点/组），贴合原图水晶瓶式轮廓
    raw_c0 = np.concatenate([
        rng.lognormal(mean=-0.05, sigma=0.35, size=480),
        rng.lognormal(mean=0.58, sigma=0.45, size=310),
        rng.uniform(3.2, 6.82, size=65),
    ])
    raw_c0 = np.clip(raw_c0, 0.18, 6.80)

    raw_c1 = np.concatenate([
        rng.lognormal(mean=-0.10, sigma=0.28, size=520),
        rng.lognormal(mean=0.40, sigma=0.36, size=220),
        rng.lognormal(mean=1.08, sigma=0.26, size=110),
        rng.uniform(3.4, 5.02, size=26),
    ])
    raw_c1 = np.clip(raw_c1, 0.20, 5.00)

    raw_c2 = np.concatenate([
        rng.normal(loc=2.55, scale=0.86, size=390),
        rng.lognormal(mean=0.42, sigma=0.50, size=240),
        rng.lognormal(mean=1.22, sigma=0.29, size=170),
        rng.uniform(4.7, 8.12, size=48),
    ])
    raw_c2 = np.clip(raw_c2, 0.30, 8.10)

    raw_c3 = np.concatenate([
        rng.lognormal(mean=0.32, sigma=0.54, size=430),
        rng.normal(loc=2.35, scale=0.90, size=340),
        rng.lognormal(mean=1.25, sigma=0.33, size=160),
        rng.uniform(4.7, 9.24, size=54),
    ])
    raw_c3 = np.clip(raw_c3, 0.20, 9.22)

    raw_c4 = np.concatenate([
        rng.lognormal(mean=0.14, sigma=0.34, size=510),
        rng.normal(loc=1.42, scale=0.36, size=220),
        rng.uniform(2.2, 4.20, size=52),
    ])
    raw_c4 = np.clip(raw_c4, 0.20, 4.18)

    raw_groups = [raw_c0, raw_c1, raw_c2, raw_c3, raw_c4]

    # 27–28 个批次均值点（绿色大点），分布区间与均值水平严格对应原图黑色横线
    target_means = [1.95, 1.32, 2.91, 2.86, 1.47]

    batch_c0 = np.array([
        0.86, 0.94, 1.05, 1.12, 1.16, 1.24, 1.33, 1.42, 1.50, 1.58,
        1.64, 1.72, 1.78, 1.88, 1.96, 2.08, 2.18, 2.34, 2.39, 2.52,
        2.62, 2.86, 2.98, 3.04, 3.12, 3.16, 4.10,
    ])
    batch_c1 = np.array([
        0.74, 0.78, 0.82, 0.85, 0.88, 0.91, 0.94, 0.96, 0.98, 1.00,
        1.02, 1.04, 1.06, 1.08, 1.10, 1.13, 1.16, 1.20, 1.24, 1.29,
        1.35, 1.46, 1.62, 1.74, 2.00, 2.96, 3.18,
    ])
    batch_c2 = np.array([
        1.22, 1.48, 1.68, 2.08, 2.14, 2.19, 2.28, 2.36, 2.42, 2.49,
        2.54, 2.59, 2.64, 2.71, 2.85, 2.98, 3.14, 3.24, 3.29, 3.35,
        3.40, 3.55, 3.60, 3.68, 4.12, 4.74, 4.77,
    ])
    batch_c3 = np.array([
        1.38, 1.52, 1.62, 1.68, 1.76, 1.86, 2.04, 2.12, 2.32, 2.40,
        2.44, 2.52, 2.58, 2.68, 2.80, 2.94, 3.02, 3.18, 3.32, 3.44,
        3.56, 3.64, 3.92, 4.16, 4.35, 4.48, 6.18,
    ])
    batch_c4 = np.array([
        1.08, 1.12, 1.15, 1.18, 1.22, 1.26, 1.30, 1.34, 1.38, 1.41,
        1.44, 1.46, 1.48, 1.50, 1.52, 1.55, 1.58, 1.60, 1.62, 1.65,
        1.68, 1.72, 1.75, 1.78, 1.81, 1.84,
    ])

    raw_batches = [batch_c0, batch_c1, batch_c2, batch_c3, batch_c4]
    batch_groups: list[np.ndarray] = []
    for b, mu_t in zip(raw_batches, target_means):
        jitter = rng.normal(0.0, 0.015, size=b.shape[0])
        b_adj = b + jitter
        b_adj = b_adj - b_adj.mean() + mu_t
        batch_groups.append(b_adj)

    return raw_groups, batch_groups, target_means


def build_figure() -> plt.Figure:
    colors = _resolve_colors()
    rng = np.random.default_rng(7712)
    raw_groups, batch_groups, group_means = _generate_superplot_data(seed=202405)

    # 匹配原图 500x695 (ar = 0.719)
    fig = plt.figure(figsize=(5.0, 6.95), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.385, 0.285, 0.540, 0.562])
    ax.set_facecolor("#FFFFFF")

    max_hw_list = [0.39, 0.34, 0.40, 0.41, 0.33]
    batch_hw_list = [0.35, 0.29, 0.37, 0.37, 0.28]

    for i, (y_raw, y_batch, mu) in enumerate(zip(raw_groups, batch_groups, group_means)):
        # 1) 底层高密度细颗粒灰点（陡峭尾收窄，忠实原图沙粒式蜂群纹理）
        x_raw = i + _density_jitter_x(
            y_raw, rng, max_half_width=max_hw_list[i], bw_factor=0.22, power=0.96, min_width=0.005
        )
        split = int(len(y_raw) * 0.70)
        ax.scatter(
            x_raw[:split], y_raw[:split],
            s=4.4, c=colors["raw_dots"], alpha=0.88,
            edgecolors="none", linewidths=0, zorder=1, rasterized=False,
        )
        ax.scatter(
            x_raw[split:], y_raw[split:],
            s=4.0, c=colors["raw_dots_alt"], alpha=0.78,
            edgecolors="none", linewidths=0, zorder=1, rasterized=False,
        )

        # 2) 中层大号批次均值点（受局部密度包络约束，无高尾点飘离）
        x_batch = i + _beeswarm_batch_x(
            y_batch, y_raw, rng, max_half_width=batch_hw_list[i], y_tol=0.22, min_dx=0.095, bw_factor=0.25
        )
        ax.scatter(
            x_batch, y_batch,
            s=23.5, c=colors["batch_dots"], alpha=0.95,
            edgecolors=colors["batch_edge"], linewidths=0.25,
            zorder=3,
        )

        # 3) 顶层组均值水平实线（与原图一致，无冗余误差帽）
        ax.plot(
            [i - 0.33, i + 0.33], [mu, mu],
            color=colors["mean_bar"], linewidth=1.35,
            solid_capstyle="butt", zorder=4,
        )

    # 4) 显著性检验水平括号（严格无垂脚，优化 NS 与顶线呼吸间距）
    brackets = [
        (-0.04, 1.06, 7.45, "$P$ = 0.014", 0.16),
        (-0.04, 2.02, 8.48, "$P$ = 0.001", 0.16),
        (0.96, 3.00, 9.39, "$P$ < 0.0001", 0.16),
        (1.96, 3.00, 10.12, "NS", 0.12),
        (1.96, 4.00, 10.86, "$P$ = 0.002", 0.16),
    ]
    for x0, x1, y_b, label, text_pad in brackets:
        ax.plot(
            [x0, x1], [y_b, y_b],
            color=colors["bracket"], linewidth=0.95,
            solid_capstyle="butt", clip_on=False, zorder=5,
        )
        ax.text(
            (x0 + x1) * 0.5, y_b + text_pad, label,
            ha="center", va="bottom",
            fontsize=10.6, color=colors["text"],
            clip_on=False, zorder=5,
        )

    # 5) 坐标轴与刻度（经典 Nature 极简风）
    ax.set_xlim(-0.62, 4.62)
    ax.set_ylim(0.0, 10.0)
    ax.set_xticks([0, 1, 2, 3, 4])
    ax.set_xticklabels(["", "", "", "", ""])
    ax.set_yticks([0, 2, 4, 6, 8, 10])
    ax.set_yticklabels(["0", "2", "4", "6", "8", "10"], fontsize=14.0, color=colors["text"])

    ax.set_ylabel("周期内特征位移 (μm)", fontsize=14.8, color=colors["text"], labelpad=11)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.15)
    ax.spines["bottom"].set_linewidth(1.15)
    ax.spines["left"].set_color(colors["spine"])
    ax.spines["bottom"].set_color(colors["spine"])

    ax.tick_params(axis="y", direction="out", length=6.8, width=1.15, colors=colors["spine"], pad=6)
    ax.tick_params(axis="x", direction="out", length=6.8, width=1.15, colors=colors["spine"], pad=0)

    # 6) 底部 4 行条件矩阵（脱敏通用实验因子符号）
    cond_rows = [
        ("基准项:", ["+", "+", "+", "+", "+"]),
        ("调控 A:", ["−", "+", "−", "+", "−"]),
        ("调控 B:", ["−", "−", "+", "+", "+"]),
        ("约束 C:", ["−", "−", "−", "−", "+"]),
    ]
    y_start = -0.090
    y_step = 0.088
    for r_idx, (row_label, signs) in enumerate(cond_rows):
        y_pos = y_start - r_idx * y_step
        ax.text(
            -0.66, y_pos, row_label,
            transform=ax.get_xaxis_transform(),
            ha="right", va="center",
            fontsize=13.0, color=colors["text"],
            clip_on=False,
        )
        for c_idx, sign in enumerate(signs):
            ax.text(
                c_idx, y_pos, sign,
                transform=ax.get_xaxis_transform(),
                ha="center", va="center",
                fontsize=13.2, color=colors["text"],
                clip_on=False,
            )

    # 7) 左上角子图标识（保持原图顶刊版式重心与纵横比）
    fig.text(
        0.075, 0.942, "a",
        ha="left", va="top",
        fontsize=23.5, fontweight="bold", color=colors["text"],
    )

    # 透明定位角点，稳定画布边界与纵横比
    fig.text(0.01, 0.01, " ", fontsize=1)
    fig.text(0.99, 0.99, " ", fontsize=1)

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
