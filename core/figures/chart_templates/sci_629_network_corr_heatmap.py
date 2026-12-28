# -*- coding: utf-8 -*-
"""
d00629: 复合多模态网络与统计验证面板（1:1 复刻，全中文脱敏版）
纯代码生成：numpy + scipy + matplotlib（零外部数据依赖）
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_colors():
    """根据环境变量决定原图精确配色或主题重着色。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_discrete = bool(pal_env or custom_env)
    recolor_cmap = bool(cmap_env)

    if recolor_discrete:
        pal = get_palette("auto")
        if len(pal) < 6:
            pal = list(pal) + ["#2E86AB", "#A23B72", "#F18F01", "#C73E1D", "#3B1F2B", "#44BBA4"]
        hub_color = pal[0]
        cond_colors = {
            "ctrl": pal[0],
            "grpA": pal[1],
            "base": pal[2],
            "grpC": pal[3],
        }
        bar_f_ctrl_edge = pal[0]
        bar_f_ctrl_fill = mcolors.to_hex(np.array(mcolors.to_rgb(pal[0])) * 0.55 + 0.45)
        bar_f_grpa_edge = pal[1]
        bar_f_grpa_fill = mcolors.to_hex(np.array(mcolors.to_rgb(pal[1])) * 0.45 + 0.55)
        bar_g_base_edge = pal[2]
        bar_g_base_fill = mcolors.to_hex(np.array(mcolors.to_rgb(pal[2])) * 0.55 + 0.45)
        bar_g_grpc_edge = pal[3]
        bar_g_grpc_fill = mcolors.to_hex(np.array(mcolors.to_rgb(pal[3])) * 0.45 + 0.55)
    else:
        hub_color = "#6E0B6B"
        cond_colors = {
            "ctrl": "#91298C",
            "grpA": "#DF77B6",
            "base": "#2B74B8",
            "grpC": "#84C5E5",
        }
        bar_f_ctrl_edge = "#7E1F82"
        bar_f_ctrl_fill = "#B775BE"
        bar_f_grpa_edge = "#D193EA"
        bar_f_grpa_fill = "#F0C5FB"
        bar_g_base_edge = "#2E8FA4"
        bar_g_base_fill = "#83BFCA"
        bar_g_grpc_edge = "#99D3DF"
        bar_g_grpc_fill = "#C6E9ED"

    if recolor_cmap:
        base_cmap = plt.get_cmap(cmap_env)
        node_cmap = base_cmap
        hm_cmap = base_cmap
        blot_cmap = base_cmap
    else:
        node_cmap = mcolors.LinearSegmentedColormap.from_list(
            "lfc_green_white_pink",
            ["#5EAE30", "#95CF67", "#F2F2F2", "#EE9FC9", "#D94E96"],
            N=256,
        )
        hm_cmap = mcolors.LinearSegmentedColormap.from_list(
            "var_indigo",
            ["#FFFFFF", "#E6E0F1", "#C5B5DC", "#8C74C1", "#583BA5", "#271494", "#01008A"],
            N=256,
        )
        blot_cmap = plt.get_cmap("gray")

    return {
        "hub": hub_color,
        "cond": cond_colors,
        "node_cmap": node_cmap,
        "hm_cmap": hm_cmap,
        "blot_cmap": blot_cmap,
        "recolor_cmap": recolor_cmap,
        "bar_f": (bar_f_ctrl_edge, bar_f_ctrl_fill, bar_f_grpa_edge, bar_f_grpa_fill),
        "bar_g": (bar_g_base_edge, bar_g_base_fill, bar_g_grpc_edge, bar_g_grpc_fill),
    }


def _place_labels_no_overlap(fig, ax, nodes, fontsize=5.1, pad_px=1.6, fixed_obstacles=None):
    """基于渲染器像素框的确定性多方向非重叠标签布局。"""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    ax_bbox = ax.get_window_extent(renderer=renderer)
    placed_boxes = list(fixed_obstacles) if fixed_obstacles else []

    def _bbox_overlap(b1, b2, pad=pad_px):
        return not (
            b1[2] + pad < b2[0]
            or b1[0] - pad > b2[2]
            or b1[3] + pad < b2[1]
            or b1[1] - pad > b2[3]
        )

    # 优先放置枢纽节点（矩形），再放置叶节点
    order = sorted(range(len(nodes)), key=lambda i: (0 if nodes[i]["shape"] == "s" else 1, -nodes[i]["size"]))
    text_objs = {}

    candidate_offsets = [
        (0, -10, "center", "top"),
        (0, 10, "center", "bottom"),
        (9, 0, "left", "center"),
        (-9, 0, "right", "center"),
        (8, -9, "left", "top"),
        (-8, -9, "right", "top"),
        (8, 9, "left", "bottom"),
        (-8, 9, "right", "bottom"),
        (0, -16, "center", "top"),
        (0, 16, "center", "bottom"),
        (14, -6, "left", "center"),
        (-14, -6, "right", "center"),
        (14, 6, "left", "center"),
        (-14, 6, "right", "center"),
        (0, -23, "center", "top"),
        (0, 23, "center", "bottom"),
        (19, 0, "left", "center"),
        (-19, 0, "right", "center"),
    ]

    for idx in order:
        nd = nodes[idx]
        lbl = nd.get("label", "")
        if not lbl:
            continue
        x, y = nd["x"], nd["y"]
        is_hub = nd["shape"] == "s"
        fs = fontsize + (0.25 if is_hub else 0.0)
        pref_dx, pref_dy, pref_ha, pref_va = nd.get("lpos", (0, -10, "center", "top"))
        # 将首选偏移放在最前面
        opts = [(pref_dx, pref_dy, pref_ha, pref_va)] + [
            o for o in candidate_offsets if o != (pref_dx, pref_dy, pref_ha, pref_va)
        ]

        # 放大偏移以适配大节点
        scale_r = 1.0 + max(0.0, (nd["size"] - 80.0) / 260.0)
        chosen = None
        for dx, dy, ha, va in opts:
            ox, oy = dx * scale_r, dy * scale_r
            t = ax.annotate(
                lbl,
                xy=(x, y),
                xytext=(ox, oy),
                textcoords="offset points",
                fontsize=fs,
                ha=ha,
                va=va,
                color="#141414",
                fontweight="normal",
                linespacing=0.92,
                zorder=8 if is_hub else 7,
                annotation_clip=False,
            )
            bb = t.get_window_extent(renderer=renderer)
            coords = (bb.x0, bb.y0, bb.x1, bb.y1)
            in_bounds = (
                coords[0] >= ax_bbox.x0 + 1
                and coords[2] <= ax_bbox.x1 - 1
                and coords[1] >= ax_bbox.y0 + 1
                and coords[3] <= ax_bbox.y1 - 1
            )
            if in_bounds and not any(_bbox_overlap(coords, pb) for pb in placed_boxes):
                placed_boxes.append(coords)
                text_objs[idx] = t
                chosen = coords
                break
            t.remove()

        if chosen is None:
            # 扩大搜索圈确保零重叠
            for rad in (22, 28, 34):
                found = False
                for ang in np.linspace(0, 2 * np.pi, 16, endpoint=False):
                    ox = rad * np.cos(ang)
                    oy = rad * np.sin(ang) * 0.78
                    ha = "left" if ox > 3 else ("right" if ox < -3 else "center")
                    va = "bottom" if oy > 3 else ("top" if oy < -3 else "center")
                    t = ax.annotate(
                        lbl,
                        xy=(x, y),
                        xytext=(ox, oy),
                        textcoords="offset points",
                        fontsize=fs,
                        ha=ha,
                        va=va,
                        color="#141414",
                        fontweight="normal",
                        linespacing=0.92,
                        zorder=8 if is_hub else 7,
                        annotation_clip=False,
                    )
                    bb = t.get_window_extent(renderer=renderer)
                    coords = (bb.x0, bb.y0, bb.x1, bb.y1)
                    in_bounds = (
                        coords[0] >= ax_bbox.x0 + 1
                        and coords[2] <= ax_bbox.x1 - 1
                        and coords[1] >= ax_bbox.y0 + 1
                        and coords[3] <= ax_bbox.y1 - 1
                    )
                    if in_bounds and not any(_bbox_overlap(coords, pb) for pb in placed_boxes):
                        placed_boxes.append(coords)
                        text_objs[idx] = t
                        found = True
                        break
                    t.remove()
                if found:
                    break
    return text_objs


def _build_panel_a_data():
    """构建面板A（组别A vs 组别C）高密度异构网络数据，1:1 复刻原图左/中/右三簇拓扑。"""
    rng = np.random.default_rng(42)

    # 核心通路枢纽（紫色方块）
    hubs = [
        # (id, x, y, padj, label, lpos)
        ("H01", 0.085, 0.80, 0.032, "清除通路", (0, -10, "center", "top")),
        ("H02", 0.165, 0.90, 0.029, "衰变调控", (0, -10, "center", "top")),
        ("H03", 0.270, 0.72, 0.040, "退行级联\n网络通路", (0, -11, "center", "top")),
        ("H04", 0.055, 0.34, 0.035, "结构重构\n调控通路", (0, -10, "center", "top")),
        ("H05", 0.175, 0.31, 0.038, "离子平衡\n信号通路", (0, -10, "center", "top")),
        ("H06", 0.338, 0.13, 0.033, "受体互动\n耦合通路", (0, -10, "center", "top")),
        ("H07", 0.402, 0.85, 0.031, "氧化转换", (0, -10, "center", "top")),
        ("H08", 0.502, 0.79, 0.036, "核心失稳\n通路", (0, -10, "center", "top")),
        ("H09", 0.610, 0.90, 0.028, "环路代谢", (0, -10, "center", "top")),
        ("H10", 0.422, 0.60, 0.030, "稳态响应\n通路", (0, -10, "center", "top")),
        ("H11", 0.578, 0.59, 0.034, "负载适应\n通路", (0, -10, "center", "top")),
        ("H12", 0.648, 0.69, 0.032, "能量生成", (0, -10, "center", "top")),
        ("H13", 0.478, 0.49, 0.033, "动态激活", (0, -10, "center", "top")),
        ("H14", 0.426, 0.39, 0.034, "节点传感\n信号通路", (0, -10, "center", "top")),
        ("H15", 0.426, 0.25, 0.029, "释放调控", (0, -10, "center", "top")),
        ("H16", 0.525, 0.28, 0.030, "缓冲拆解", (0, -10, "center", "top")),
        ("H17", 0.618, 0.38, 0.031, "核苷循环", (0, -10, "center", "top")),
        ("H18", 0.680, 0.35, 0.032, "缺氧响应\n通路", (0, -10, "center", "top")),
        ("H19", 0.605, 0.20, 0.034, "门控调节\n介质通路", (0, -10, "center", "top")),
        ("H20", 0.694, 0.19, 0.036, "辅因子\n合成通路", (0, -10, "center", "top")),
        ("H21", 0.878, 0.54, 0.040, "综合代谢\n主干通路", (0, -11, "center", "top")),
        ("H22", 0.282, 0.45, 0.029, "节律循环", (0, -10, "center", "top")),
    ]

    nodes = []
    node_idx = {}
    for hid, x, y, padj, lbl, lpos in hubs:
        node_idx[hid] = len(nodes)
        nodes.append({
            "id": hid, "x": x, "y": y, "shape": "s",
            "lfc": 0.0, "size": 120 + padj * 4200, "padj": padj,
            "label": lbl, "lpos": lpos,
        })

    # 叶节点分布（与原图左/中/右稀疏和致密区 1:1 对齐）
    # (x, y, shape, lfc, padj, label, hub_links)
    leaf_specs = [
        # 左上簇
        (0.030, 0.87, "o", 0.9, 0.015, "项A01", ["H01"]),
        (0.046, 0.72, "o", 0.5, 0.016, "项A02", ["H01"]),
        (0.118, 0.88, "o", 0.7, 0.014, "项A03", ["H01", "H02"]),
        (0.088, 0.66, "o", -0.3, 0.018, "项A04", ["H01", "H03"]),
        (0.145, 0.75, "o", -0.2, 0.012, "项A05", ["H01", "H03"]),
        (0.032, 0.61, "o", -0.6, 0.020, "项A06", ["H01"]),
        (0.104, 0.54, "o", -0.4, 0.016, "项A07", ["H03"]),
        (0.220, 0.89, "o", -1.4, 0.022, "项A08", ["H02", "H03"]),
        (0.244, 0.84, "o", -0.5, 0.015, "项A09", ["H02", "H03"]),
        (0.296, 0.88, "o", -1.2, 0.024, "项A10", ["H03", "H07"]),
        (0.336, 0.82, "o", 0.3, 0.017, "项A11", ["H03", "H07"]),
        (0.194, 0.66, "o", 1.1, 0.019, "项A12", ["H03"]),
        (0.222, 0.60, "o", -1.1, 0.021, "项A13", ["H03"]),
        (0.168, 0.57, "o", -1.6, 0.030, "项A14", ["H03"]),
        (0.228, 0.50, "o", -1.8, 0.025, "项A15", ["H03", "H22"]),
        # 左下簇
        (0.018, 0.25, "o", -0.5, 0.014, "项B01", ["H04"]),
        (0.044, 0.16, "o", -0.9, 0.018, "项B02", ["H04"]),
        (0.100, 0.16, "o", -1.1, 0.022, "项B03", ["H04", "H05"]),
        (0.130, 0.11, "o", 0.4, 0.019, "项B04", ["H05"]),
        (0.112, 0.37, "o", 0.6, 0.015, "项B05", ["H04", "H05"]),
        (0.155, 0.41, "o", -0.8, 0.024, "项B06", ["H05", "H22"]),
        (0.198, 0.12, "o", -1.4, 0.026, "项B07", ["H05"]),
        (0.244, 0.15, "o", -0.9, 0.021, "项B08", ["H05", "H06"]),
        (0.268, 0.25, "o", 0.8, 0.016, "项B09", ["H05", "H06"]),
        (0.295, 0.32, "o", -0.6, 0.020, "项B10", ["H05", "H22"]),
        (0.252, 0.36, "o", -1.0, 0.023, "项B11", ["H05", "H22"]),
        (0.214, 0.39, "o", 0.5, 0.015, "项B12", ["H05"]),
        (0.266, 0.06, "d", 1.1, 0.020, "组B13", ["H06"]),
        (0.326, 0.20, "d", 1.3, 0.023, "组B14", ["H06", "H15"]),
        (0.378, 0.07, "o", -1.7, 0.025, "项B15", ["H06"]),
        (0.410, 0.14, "o", 0.9, 0.018, "项B16", ["H06", "H15"]),
        (0.448, 0.10, "o", -0.8, 0.017, "项B17", ["H06", "H15"]),
        # 中央密网区
        (0.354, 0.72, "o", -0.4, 0.015, "项C01", ["H03", "H07", "H08"]),
        (0.442, 0.73, "o", 0.7, 0.016, "项C02", ["H07", "H08"]),
        (0.478, 0.91, "o", -0.5, 0.018, "项C03", ["H07", "H08", "H09"]),
        (0.530, 0.89, "o", 0.6, 0.016, "项C04", ["H08", "H09"]),
        (0.558, 0.76, "o", 1.2, 0.017, "项C05", ["H08", "H12"]),
        (0.650, 0.83, "^", -1.1, 0.024, "出C06", ["H09", "H21"]),
        (0.706, 0.80, "o", -1.0, 0.020, "项C07", ["H09", "H21"]),
        (0.382, 0.56, "o", 0.5, 0.016, "项C08", ["H03", "H10", "H14"]),
        (0.340, 0.45, "o", -0.7, 0.019, "项C09", ["H03", "H14", "H22"]),
        (0.384, 0.43, "o", -0.9, 0.017, "项C10", ["H10", "H14"]),
        (0.464, 0.62, "o", 0.8, 0.015, "项C11", ["H10", "H11", "H13"]),
        (0.515, 0.63, "o", -0.3, 0.018, "项C12", ["H08", "H10", "H11"]),
        (0.554, 0.69, "o", 0.4, 0.016, "项C13", ["H08", "H11", "H12"]),
        (0.606, 0.49, "d", 0.9, 0.018, "组C14", ["H11", "H12", "H17"]),
        (0.654, 0.52, "o", -0.8, 0.017, "项C15", ["H12", "H18", "H21"]),
        (0.506, 0.41, "o", 0.6, 0.015, "项C16", ["H13", "H14", "H16"]),
        (0.560, 0.41, "o", 1.1, 0.020, "项C17", ["H13", "H16", "H17"]),
        (0.468, 0.34, "^", 1.3, 0.028, "出C18", ["H13", "H14", "H15", "H16"]),
        (0.354, 0.31, "o", -0.6, 0.016, "项C19", ["H14", "H15", "H22"]),
        (0.530, 0.16, "o", -0.9, 0.019, "项C20", ["H16", "H19"]),
        (0.566, 0.27, "o", 0.7, 0.016, "项C21", ["H16", "H19"]),
        (0.648, 0.08, "d", 1.1, 0.022, "组C22", ["H19", "H20"]),
        (0.706, 0.06, "o", 1.2, 0.021, "项C23", ["H20"]),
        # 右侧综合代谢大簇
        (0.768, 0.87, "o", -1.2, 0.022, "项D01", ["H21"]),
        (0.834, 0.90, "o", -0.8, 0.018, "项D02", ["H21"]),
        (0.888, 0.88, "o", -0.6, 0.019, "项D03", ["H21"]),
        (0.946, 0.86, "o", -1.1, 0.021, "项D04", ["H21"]),
        (0.758, 0.72, "o", -0.4, 0.018, "项D05", ["H21", "H12"]),
        (0.816, 0.74, "o", -1.3, 0.023, "项D06", ["H21"]),
        (0.862, 0.72, "o", 0.9, 0.016, "项D07", ["H21"]),
        (0.922, 0.73, "o", 1.1, 0.017, "项D08", ["H21"]),
        (0.970, 0.68, "o", -0.7, 0.018, "项D09", ["H21"]),
        (0.732, 0.56, "o", -1.0, 0.020, "项D10", ["H18", "H21"]),
        (0.790, 0.59, "o", -0.5, 0.017, "项D11", ["H21"]),
        (0.958, 0.52, "o", -0.8, 0.019, "项D12", ["H21"]),
        (0.934, 0.42, "o", -1.1, 0.018, "项D13", ["H21"]),
        (0.970, 0.36, "o", -0.4, 0.016, "项D14", ["H21"]),
        (0.892, 0.34, "o", 1.2, 0.021, "项D15", ["H21"]),
        (0.818, 0.41, "o", -0.9, 0.018, "项D16", ["H21", "H18"]),
        (0.768, 0.34, "o", -0.7, 0.020, "项D17", ["H18", "H21"]),
        (0.744, 0.14, "o", 1.8, 0.024, "项D18", ["H20", "H21"]),
        (0.798, 0.17, "o", 1.5, 0.020, "项D19", ["H21"]),
        (0.846, 0.14, "o", -1.2, 0.022, "项D20", ["H21"]),
        (0.898, 0.16, "o", -1.3, 0.025, "项D21", ["H21"]),
        (0.946, 0.22, "o", -0.8, 0.019, "项D22", ["H21"]),
    ]

    edges = []
    for i, (x, y, shp, lfc, padj, lbl, links) in enumerate(leaf_specs):
        nid = f"L{i:02d}"
        node_idx[nid] = len(nodes)
        nodes.append({
            "id": nid, "x": x, "y": y, "shape": shp,
            "lfc": lfc, "size": 65 + padj * 6200, "padj": padj,
            "label": lbl, "lpos": (0, -8, "center", "top"),
        })
        for h in links:
            edges.append((node_idx[nid], node_idx[h]))

    # 增加少量无标签背景节点（维持与原图 1:1 的致密视觉纹理和连线网感）
    bg_hubs = ["H01", "H02", "H03", "H04", "H05", "H06", "H07", "H08", "H09",
               "H10", "H11", "H12", "H13", "H14", "H15", "H16", "H17", "H18",
               "H19", "H20", "H21", "H22"]
    for _ in range(38):
        hid = bg_hubs[int(rng.integers(0, len(bg_hubs)))]
        hx, hy = nodes[node_idx[hid]]["x"], nodes[node_idx[hid]]["y"]
        x = float(np.clip(hx + rng.normal(0, 0.068), 0.02, 0.98))
        y = float(np.clip(hy + rng.normal(0, 0.075), 0.06, 0.94))
        shp = ["o", "o", "o", "d", "^"][int(rng.integers(0, 5))]
        lfc = float(rng.uniform(-2.6, 2.6))
        padj = float(rng.uniform(0.005, 0.028))
        new_i = len(nodes)
        nodes.append({
            "id": f"BG{new_i}", "x": x, "y": y, "shape": shp,
            "lfc": lfc, "size": 45 + padj * 4600, "padj": padj,
            "label": "", "lpos": (0, -8, "center", "top"),
        })
        edges.append((new_i, node_idx[hid]))
        # 偶发跨枢纽连线
        if rng.random() < 0.45:
            h2 = bg_hubs[int(rng.integers(0, len(bg_hubs)))]
            if h2 != hid:
                d = np.hypot(nodes[node_idx[h2]]["x"] - x, nodes[node_idx[h2]]["y"] - y)
                if d < 0.34:
                    edges.append((new_i, node_idx[h2]))

    # 增加枢纽间的淡灰关联边，形成与 Neuron Fig4A 一致的立体网状背景
    for i in range(len(hubs)):
        for j in range(i + 1, len(hubs)):
            d = np.hypot(hubs[i][1] - hubs[j][1], hubs[i][2] - hubs[j][2])
            if d < 0.24:
                edges.append((i, j))

    return nodes, edges


def _build_panel_b_data():
    """构建面板B（组别A vs 对照组）网络数据，1:1 复刻原图稀疏清晰拓扑。"""
    hubs = [
        ("H01", 0.178, 0.67, 0.032, "综合代谢\n主干通路", (0, -10, "center", "top")),
        ("H02", 0.440, 0.77, 0.033, "结构重构\n调控通路", (0, -10, "center", "top")),
        ("H03", 0.610, 0.56, 0.034, "退行级联\n通路", (0, -10, "center", "top")),
        ("H04", 0.855, 0.72, 0.030, "离子平衡\n通路", (0, -10, "center", "top")),
        ("H05", 0.918, 0.60, 0.032, "受体互动\n耦合通路", (0, -10, "center", "top")),
        ("H06", 0.525, 0.39, 0.035, "核心失稳\n通路", (0, -10, "center", "top")),
        ("H07", 0.700, 0.46, 0.033, "节点传感\n通路", (0, -10, "center", "top")),
        ("H08", 0.800, 0.42, 0.031, "动态耦合\n通路", (0, -10, "center", "top")),
        ("H09", 0.818, 0.21, 0.030, "清除通路", (0, -10, "center", "top")),
        ("H10", 0.715, 0.23, 0.029, "辅因子\n合成通路", (0, -10, "center", "top")),
        ("H11", 0.600, 0.18, 0.031, "负载重构\n通路", (0, -10, "center", "top")),
        ("H12", 0.502, 0.15, 0.030, "环路代谢", (0, -10, "center", "top")),
        ("H13", 0.400, 0.15, 0.032, "缺氧响应\n通路", (0, -10, "center", "top")),
    ]
    nodes = []
    idx = {}
    for hid, x, y, padj, lbl, lpos in hubs:
        idx[hid] = len(nodes)
        nodes.append({
            "id": hid, "x": x, "y": y, "shape": "s",
            "lfc": 0.0, "size": 125 + padj * 4200, "padj": padj,
            "label": lbl, "lpos": lpos,
        })

    leaves = [
        (0.105, 0.82, "o", -1.1, 0.020, "项M01", ["H01"]),
        (0.200, 0.89, "o", -0.8, 0.022, "项M02", ["H01"]),
        (0.305, 0.88, "o", -1.3, 0.024, "项M03", ["H01", "H02"]),
        (0.388, 0.84, "o", -0.9, 0.019, "项M04", ["H02"]),
        (0.456, 0.90, "o", 1.2, 0.021, "项M05", ["H02"]),
        (0.512, 0.88, "o", 1.5, 0.024, "项M06", ["H02"]),
        (0.580, 0.78, "o", -1.1, 0.022, "项M07", ["H02", "H03"]),
        (0.660, 0.84, "o", 0.6, 0.018, "项M08", ["H03"]),
        (0.778, 0.70, "o", 2.1, 0.026, "项M09", ["H03", "H04", "H05"]),
        (0.922, 0.82, "o", 1.3, 0.022, "项M10", ["H05"]),
        (0.960, 0.67, "o", 1.7, 0.019, "项M11", ["H05"]),
        (0.088, 0.62, "o", 1.4, 0.023, "项M12", ["H01"]),
        (0.075, 0.44, "^", -0.4, 0.017, "出M13", ["H01"]),
        (0.180, 0.42, "^", 0.5, 0.018, "出M14", ["H01"]),
        (0.118, 0.24, "o", 1.9, 0.024, "项M15", ["H01"]),
        (0.244, 0.14, "o", 1.6, 0.028, "项M16", ["H01", "H13"]),
        (0.278, 0.30, "d", 1.4, 0.024, "组M17", ["H01", "H13"]),
        (0.320, 0.44, "o", 1.1, 0.022, "项M18", ["H01", "H06"]),
        (0.395, 0.35, "^", -0.6, 0.018, "出M19", ["H01", "H06", "H12"]),
        (0.506, 0.56, "o", 0.9, 0.020, "项M20", ["H01", "H03", "H06"]),
        (0.610, 0.32, "^", 1.2, 0.026, "出M21", ["H03", "H06", "H07", "H08", "H11", "H12"]),
        (0.740, 0.60, "o", 1.8, 0.023, "项M22", ["H03", "H07"]),
        (0.896, 0.34, "o", -1.1, 0.022, "项M23", ["H08", "H09"]),
        (0.928, 0.22, "o", -0.9, 0.020, "项M24", ["H09"]),
        (0.808, 0.09, "o", 1.5, 0.024, "项M25", ["H09", "H10"]),
        (0.692, 0.10, "o", -0.6, 0.018, "项M26", ["H10", "H11"]),
    ]

    edges = []
    for i, (x, y, shp, lfc, padj, lbl, links) in enumerate(leaves):
        nid = f"BL{i:02d}"
        idx[nid] = len(nodes)
        nodes.append({
            "id": nid, "x": x, "y": y, "shape": shp,
            "lfc": lfc, "size": 80 + padj * 6200, "padj": padj,
            "label": lbl, "lpos": (0, -8, "center", "top"),
        })
        for h in links:
            edges.append((idx[nid], idx[h]))

    # 补充少量枢纽连接边
    hub_links = [("H01", "H03"), ("H02", "H03"), ("H03", "H06"), ("H06", "H07"),
                 ("H07", "H08"), ("H03", "H07"), ("H04", "H05"), ("H10", "H11"), ("H11", "H12")]
    for a, b in hub_links:
        edges.append((idx[a], idx[b]))

    return nodes, edges


def _draw_network(fig, ax, nodes, edges, colors, title, panel_lbl, title_x, lbl_x, lbl_y, fontsize=5.0):
    """绘制异构多类型网络图并确保标签零重叠。"""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # 边
    for u, v in edges:
        x1, y1 = nodes[u]["x"], nodes[u]["y"]
        x2, y2 = nodes[v]["x"], nodes[v]["y"]
        ax.plot([x1, x2], [y1, y2], color="#A6A6A6", linewidth=0.58, alpha=0.62, zorder=1)

    norm = mcolors.Normalize(vmin=-3.5, vmax=3.5)
    cmap = colors["node_cmap"]

    # 先画叶节点（圆、三角、菱形），再画枢纽方块
    for shp in ("o", "^", "d"):
        sub = [n for n in nodes if n["shape"] == shp]
        if not sub:
            continue
        xs = [n["x"] for n in sub]
        ys = [n["y"] for n in sub]
        sz = [n["size"] for n in sub]
        fc = [cmap(norm(n["lfc"])) for n in sub]
        ax.scatter(
            xs, ys, s=sz, marker=shp, c=fc,
            edgecolors="#FFFFFF", linewidths=0.45, alpha=0.95, zorder=3,
        )

    hubs = [n for n in nodes if n["shape"] == "s"]
    ax.scatter(
        [n["x"] for n in hubs],
        [n["y"] for n in hubs],
        s=[n["size"] for n in hubs],
        marker="s",
        c=colors["hub"],
        edgecolors="#3B0639" if not os.environ.get("NMA_FIG_PALETTE") else "#222222",
        linewidths=0.55,
        alpha=0.98,
        zorder=5,
    )

    # 标题与面板字母
    fig.text(lbl_x, lbl_y, panel_lbl, fontsize=14.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(title_x, lbl_y, title, fontsize=13.5, fontweight="bold", ha="center", va="center", color="#111111")

    _place_labels_no_overlap(fig, ax, nodes, fontsize=fontsize)


def _draw_legend_block(fig, colors):
    """在面板B右侧绘制 1:1 对齐的配色条、尺寸图例、形状图例。"""
    ax_leg = fig.add_axes([0.692, 0.440, 0.296, 0.228])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")

    ax_leg.text(0.50, 0.905, "节点填充色：对数变化", fontsize=11.0, ha="center", va="center", color="#111111")

    # 渐变色条
    cax = fig.add_axes([0.706, 0.608, 0.264, 0.022])
    grad = np.linspace(-3.5, 3.5, 256).reshape(1, -1)
    cax.imshow(grad, aspect="auto", cmap=colors["node_cmap"], extent=[-3.5, 3.5, 0, 1])
    cax.set_yticks([])
    cax.set_xticks([-3.5, -1.7, 0, 1.7, 3.5])
    cax.set_xticklabels(["-3.5", "-1.7", "0", "1.7", "3.5"], fontsize=9.8)
    for sp in cax.spines.values():
        sp.set_linewidth(0.6)
        sp.set_color("#555555")
    cax.tick_params(axis="x", length=2.5, pad=3)

    # 尺寸图例
    ax_leg.text(0.50, 0.625, "节点大小：校正P值", fontsize=11.0, ha="center", va="center", color="#111111")
    size_vals = [0.0, 0.01, 0.02, 0.04]
    size_xs = [0.16, 0.34, 0.56, 0.81]
    size_pt = [12, 85, 195, 370]
    for sx, sv, sp in zip(size_xs, size_vals, size_pt):
        ax_leg.text(sx, 0.535, f"{sv:g}", fontsize=9.8, ha="center", va="center", color="#111111")
        ax_leg.scatter([sx], [0.435], s=sp, color="#868686", edgecolors="#1A1A1A", linewidths=1.0, zorder=4)

    # 形状图例
    shapes = [
        ("s", "核心通路", 0.285),
        ("o", "特征项", 0.200),
        ("^", "输出项", 0.115),
        ("d", "组件项", 0.030),
    ]
    for shp, txt, yy in shapes:
        ax_leg.scatter([0.33], [yy], s=110, marker=shp, color="#000000", edgecolors="#000000", zorder=4)
        ax_leg.text(0.41, yy, txt, fontsize=10.2, ha="left", va="center", color="#111111")


def _draw_panel_c_heatmap(fig, colors):
    """绘制面板C：多模态方差解释率热图。"""
    ax = fig.add_axes([0.072, 0.268, 0.228, 0.138])
    fig.text(0.016, 0.414, "C", fontsize=14.5, fontweight="bold", ha="left", va="center", color="#111111")

    # 行从下往上：因子1..因子5；列：模态A, 模态B, 模态C
    data = np.array([
        [9.0, 31.0, 0.6],   # 因子1
        [24.0, 9.5, 0.6],   # 因子2
        [0.5, 0.5, 19.0],   # 因子3
        [10.2, 8.2, 0.6],   # 因子4
        [9.8, 4.4, 0.6],    # 因子5
    ])
    im = ax.imshow(data, cmap=colors["hm_cmap"], vmin=0, vmax=31, aspect="auto", origin="lower")

    # 网格分割线
    ax.set_xticks(np.arange(3))
    ax.set_xticklabels(["模态A", "模态B", "模态C"], fontsize=8.8)
    ax.set_yticks(np.arange(5))
    ax.set_yticklabels(["因子1", "因子2", "因子3", "因子4", "因子5"], fontsize=8.8)
    ax.set_xticks(np.arange(-0.5, 3, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, 5, 1), minor=True)
    ax.grid(which="minor", color="#888888", linestyle="-", linewidth=0.6)
    ax.tick_params(which="minor", bottom=False, left=False)
    ax.tick_params(axis="x", length=0, pad=4)
    ax.tick_params(axis="y", length=0, pad=4)
    for sp in ax.spines.values():
        sp.set_linewidth(0.7)
        sp.set_color("#444444")

    cax = fig.add_axes([0.320, 0.292, 0.014, 0.068])
    cb = fig.colorbar(im, cax=cax)
    cb.set_ticks([0, 10, 20, 30])
    cb.ax.tick_params(labelsize=7.8, length=2, pad=2)
    cb.outline.set_linewidth(0.6)
    cax.set_title("方差 (%)", fontsize=7.8, pad=6, loc="left", x=-0.35)


def _draw_panel_d_scatter(fig, colors):
    """绘制面板D：因子1 vs 因子2 散点分布与工况图例。"""
    ax = fig.add_axes([0.056, 0.036, 0.240, 0.186])
    fig.text(0.016, 0.232, "D", fontsize=14.5, fontweight="bold", ha="left", va="center", color="#111111")

    cc = colors["cond"]
    pts = [
        # (x, y, group, label, dy)
        (-1.82, -0.22, "ctrl", "对照 5", 6),
        (-0.32, -0.72, "ctrl", "对照 4", 6),
        (1.88, -0.76, "ctrl", "对照 1", 6),
        (-1.72, 0.68, "grpA", "组A 2", 6),
        (-0.88, 1.00, "grpA", "组A 3", 6),
        (0.12, 1.02, "grpA", "组A 1", 6),
        (-0.78, 0.15, "base", "基准 3", 6),
        (0.95, -1.16, "base", "基准 2", 6),
        (1.12, 0.60, "grpC", "组C 1", 6),
        (1.82, -0.02, "grpC", "组C 3", 6),
        (0.92, -0.44, "grpC", "组C 2", 6),
    ]

    for x, y, grp, lbl, dy in pts:
        ax.scatter([x], [y], s=26, color=cc[grp], zorder=4)
        ha = "right" if x > 1.75 else ("left" if x < -1.65 else "center")
        ax.annotate(
            lbl, xy=(x, y), xytext=(0, dy),
            textcoords="offset points", fontsize=7.5,
            color=cc[grp], ha=ha, va="bottom",
        )

    ax.set_xlim(-2.05, 2.15)
    ax.set_ylim(-1.32, 1.28)
    ax.set_xticks([-2, -1, 0, 1, 2])
    ax.set_yticks([-1.0, -0.5, 0.0, 0.5, 1.0])
    ax.tick_params(labelsize=7.8, length=2.5, pad=3)
    ax.set_xlabel("因子 1", fontsize=8.8, labelpad=3)
    ax.set_ylabel("因子 2", fontsize=8.8, labelpad=3)
    for sp in ax.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#222222")

    # 右侧工况图例
    handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=cc["ctrl"], markersize=5.8, label="对照组"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=cc["grpA"], markersize=5.8, label="组别A"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=cc["base"], markersize=5.8, label="基准组"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=cc["grpC"], markersize=5.8, label="组别C"),
    ]
    leg = ax.legend(
        handles=handles, title="工况", loc="center left",
        bbox_to_anchor=(1.02, 0.48), frameon=False,
        fontsize=7.6, title_fontsize=8.2, handletextpad=0.35, labelspacing=0.42,
    )
    leg._legend_box.align = "left"


def _draw_panel_e_blot(fig, colors):
    """绘制面板E：合成灰度条带图（脱敏替代原始条带扫描图）。"""
    fig.text(0.398, 0.414, "E", fontsize=14.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.450, 0.382, "指标M", fontsize=12.5, ha="right", va="center", color="#111111")

    rng = np.random.default_rng(123)

    def _make_strip(lanes_specs, width=220, height=56):
        img = np.full((height, width), 0.90, dtype=float)
        # 轻度背景颗粒与横向扫描纹理
        img += gaussian_filter(rng.normal(0, 0.030, (height, width)), sigma=(0.8, 1.5))
        img += rng.normal(0, 0.013, (height, width))
        # 上下边缘微暗阴影
        img[:4, :] -= 0.04
        img[-4:, :] -= 0.03
        y_grid, x_grid = np.mgrid[0:height, 0:width]
        for cx, cy, sx, sy, amp in lanes_specs:
            blob = amp * np.exp(-(((x_grid - cx) / sx) ** 2 + ((y_grid - cy) / sy) ** 2) * 0.5)
            img -= blob
        return np.clip(img, 0.08, 0.98)

    # 左条带：对照组（微弱）vs 组别A（较深双带）
    left_img = _make_strip([
        (56, 30, 32, 4.5, 0.14),
        (164, 24, 34, 3.8, 0.25),
        (164, 38, 34, 4.2, 0.31),
    ])
    ax1 = fig.add_axes([0.460, 0.362, 0.244, 0.040])
    ax1.imshow(left_img, cmap=colors["blot_cmap"], vmin=0.0, vmax=1.0, aspect="auto")
    ax1.set_xticks([])
    ax1.set_yticks([])
    for sp in ax1.spines.values():
        sp.set_linewidth(1.1)
        sp.set_color("#111111")
    ax1.text(0.25, 1.18, "对照组", transform=ax1.transAxes, fontsize=11.0, ha="center", va="bottom")
    ax1.text(0.75, 1.18, "组别A", transform=ax1.transAxes, fontsize=11.0, ha="center", va="bottom")

    # 右条带：基准组（强单带）vs 组别C（略弥散较弱）
    right_img = _make_strip([
        (56, 17, 30, 4.8, 0.45),
        (56, 30, 26, 4.5, 0.12),
        (164, 20, 32, 4.4, 0.35),
        (164, 34, 31, 4.2, 0.10),
    ])
    ax2 = fig.add_axes([0.714, 0.362, 0.244, 0.040])
    ax2.imshow(right_img, cmap=colors["blot_cmap"], vmin=0.0, vmax=1.0, aspect="auto")
    ax2.set_xticks([])
    ax2.set_yticks([])
    for sp in ax2.spines.values():
        sp.set_linewidth(1.1)
        sp.set_color("#111111")
    ax2.text(0.25, 1.18, "基准组", transform=ax2.transAxes, fontsize=11.0, ha="center", va="bottom")
    ax2.text(0.75, 1.18, "组别C", transform=ax2.transAxes, fontsize=11.0, ha="center", va="bottom")


def _draw_bar_panel(fig, rect, panel_lbl, lbl_pos, xlabels, vals1, vals2,
                    edge1, fill1, edge2, fill2, ylabel, ylim, yticks, sig=None):
    """绘制带误差棒和个体配对散点的出版级柱状图。"""
    ax = fig.add_axes(rect)
    fig.text(lbl_pos[0], lbl_pos[1], panel_lbl, fontsize=14.5, fontweight="bold", ha="left", va="center", color="#111111")

    m1, m2 = float(np.mean(vals1)), float(np.mean(vals2))
    s1 = float(np.std(vals1, ddof=1) / np.sqrt(len(vals1))) if len(vals1) > 1 else 0.0
    s2 = float(np.std(vals2, ddof=1) / np.sqrt(len(vals2))) if len(vals2) > 1 else 0.0

    xs = [0.0, 1.0]
    ax.bar(xs[0], m1, width=0.62, facecolor=fill1, edgecolor=edge1, linewidth=1.6, zorder=2)
    ax.bar(xs[1], m2, width=0.62, facecolor=fill2, edgecolor=edge2, linewidth=1.6, zorder=2)

    if s1 > 1e-6:
        ax.errorbar(xs[0], m1, yerr=s1, fmt="none", ecolor=edge1, elinewidth=1.2, capsize=5, capthick=1.1, zorder=3)
    if s2 > 1e-6:
        ax.errorbar(xs[1], m2, yerr=s2, fmt="none", ecolor=edge2, elinewidth=1.2, capsize=5, capthick=1.1, zorder=3)

    markers = ["s", "^", "o", "D"]
    offsets = [-0.14, 0.0, 0.14, -0.05]
    for k, v in enumerate(vals1):
        ax.scatter(
            [xs[0] + offsets[k % len(offsets)]], [v],
            s=28, marker=markers[k % len(markers)],
            facecolor="#FFFFFF", edgecolor="#111111", linewidths=1.0, zorder=5,
        )
    for k, v in enumerate(vals2):
        ax.scatter(
            [xs[1] + offsets[k % len(offsets)]], [v],
            s=28, marker=markers[k % len(markers)],
            facecolor="#FFFFFF", edgecolor="#111111", linewidths=1.0, zorder=5,
        )

    if sig:
        top_y = ylim[1] * 0.90
        ax.plot([0.0, 1.0], [top_y, top_y], color="#111111", linewidth=1.1, clip_on=False)
        ax.text(0.5, top_y + ylim[1] * 0.015, sig, ha="center", va="bottom", fontsize=12.5, fontweight="bold")

    ax.set_xlim(-0.52, 1.52)
    ax.set_ylim(ylim)
    ax.set_xticks(xs)
    ax.set_xticklabels(xlabels, fontsize=8.4)
    ax.set_yticks(yticks)
    ax.tick_params(axis="y", labelsize=8.0, length=3, pad=3)
    ax.tick_params(axis="x", length=0, pad=5)
    ax.set_ylabel(ylabel, fontsize=9.2, labelpad=4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["bottom"].set_linewidth(1.0)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _build_colors()
    # 原图尺寸 2914x4151 (AR = 0.7020)
    fig = plt.figure(figsize=(10.0, 14.245), facecolor="#FFFFFF")

    # Panel A: 高密度网络
    ax_a = fig.add_axes([0.014, 0.696, 0.972, 0.270])
    nodes_a, edges_a = _build_panel_a_data()
    _draw_network(fig, ax_a, nodes_a, edges_a, colors, "组别A vs 组别C", "A", 0.50, 0.016, 0.978, fontsize=5.2)

    # Panel B: 中密度网络 + 右侧图例
    ax_b = fig.add_axes([0.014, 0.440, 0.662, 0.228])
    nodes_b, edges_b = _build_panel_b_data()
    _draw_network(fig, ax_b, nodes_b, edges_b, colors, "组别A vs 对照组", "B", 0.365, 0.016, 0.676, fontsize=5.6)
    _draw_legend_block(fig, colors)

    # Panel C: 热图
    _draw_panel_c_heatmap(fig, colors)

    # Panel D: 因子散点
    _draw_panel_d_scatter(fig, colors)

    # Panel E: 合成灰度条带
    _draw_panel_e_blot(fig, colors)

    # Panels F, H, J (第一排柱图: 对照组 vs 组别A)
    e1, f1, e2, f2 = colors["bar_f"]
    _draw_bar_panel(
        fig, [0.464, 0.214, 0.094, 0.116], "F", (0.392, 0.340),
        ["对照组", "组别A"], [0.056, 0.059, 0.060], [0.092, 0.145, 0.168],
        e1, f1, e2, f2, "指标M 相对水平\n归一化至基准项", (0.0, 0.20), [0.00, 0.05, 0.10, 0.15, 0.20], sig="*",
    )
    _draw_bar_panel(
        fig, [0.668, 0.214, 0.094, 0.116], "H", (0.594, 0.340),
        ["对照组", "组别A"], [1.00, 1.00, 1.00], [1.24, 1.27, 1.33],
        e1, f1, e2, f2, "指标M 响应强度\n相对对照组倍数", (0.0, 1.5), [0.0, 0.5, 1.0, 1.5], sig="**",
    )
    _draw_bar_panel(
        fig, [0.872, 0.214, 0.094, 0.116], "J", (0.798, 0.340),
        ["对照组", "组别A"], [1.00, 1.00, 1.00, 1.00], [1.13, 1.42, 1.72, 2.18],
        e1, f1, e2, f2, "介质输出量\n相对对照组倍数", (0.0, 2.5), [0.0, 0.5, 1.0, 1.5, 2.0, 2.5], sig="*",
    )

    # Panels G, I, K (第二排柱图: 基准组 vs 组别C)
    e1, f1, e2, f2 = colors["bar_g"]
    _draw_bar_panel(
        fig, [0.464, 0.036, 0.094, 0.116], "G", (0.392, 0.162),
        ["基准组", "组别C"], [0.053, 0.068, 0.077], [0.047, 0.054, 0.070],
        e1, f1, e2, f2, "指标M 相对水平\n归一化至基准项", (0.0, 0.10), [0.00, 0.02, 0.04, 0.06, 0.08, 0.10], sig=None,
    )
    _draw_bar_panel(
        fig, [0.668, 0.036, 0.094, 0.116], "I", (0.594, 0.162),
        ["基准组", "组别C"], [1.00, 1.00, 1.00], [0.27, 0.83, 1.13],
        e1, f1, e2, f2, "指标M 响应强度\n相对对照组倍数", (0.0, 1.5), [0.0, 0.5, 1.0, 1.5], sig=None,
    )
    _draw_bar_panel(
        fig, [0.872, 0.036, 0.094, 0.116], "K", (0.798, 0.162),
        ["基准组", "组别C"], [1.00, 1.00, 1.00, 1.00], [0.95, 0.96, 1.02, 1.37],
        e1, f1, e2, f2, "介质输出量\n相对对照组倍数", (0.0, 1.5), [0.0, 0.5, 1.0, 1.5], sig=None,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
