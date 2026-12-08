# -*- coding: utf-8 -*-
"""annotated_heatmap — 矩阵不大（默认 10×8 抽样，可自行决定；每格数值是证据）：参数×情景、C×T 粗网格、敏感性表；格子里写数字

All colors, canvas, line widths, colormaps and 3D settings for this figure
live in the STYLE block below.  Font family and font sizes are shared via
styles/typography.py; edit that file if you want to re-font the whole library.
"""
INDEX = "D18"
NAME = "带数字矩阵热力图"

import dataclasses
import os
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[3]
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))
os.environ["FIGURE_DIR"] = str(Path(__file__).resolve().parent)
from atlas_runtime.demo_common import *  # noqa: F401,F403
import atlas_runtime.demo_common as _demo
from styles.typography import TYPOGRAPHY
from atlas_lib.visualization import charts as _charts

# All style settings for this figure live here; edit this block directly.
# Font family and font sizes are the only shared values: TYPOGRAPHY.
STYLE = {'schema_version': 1,
 'palette': {'series': ['#1D4ED8',
                        '#0F766E',
                        '#6D28D9',
                        '#B45309',
                        '#4D7C0F',
                        '#475569',
                        '#60A5FA',
                        '#BE123C'],
             '_series_note': "第 1 色沿用本项目主蓝。后 7 色是低饱和的蓝绿紫赭橄榄灰玫，和主蓝同属'出版级克制'观感。灰度下相邻色可能接近，所以 >=3 "
                             '条序列必须同时用线型或标记区分；颜色不是唯一编码。',
             'semantic': {'ink': '#1F2937',
                          'line': '#475569',
                          'grid': '#E2E8F0',
                          'box': '#CBD5E1',
                          'warn': '#EF4444',
                          'positive': '#15803D',
                          'highlight': '#D97706',
                          'muted': '#94A3B8',
                          'paper': '#FFFFFF',
                          'wet': '#0F4D92',
                          'dry': '#B45309'},
             'quantity': {'temperature': 'inferno',
                          'moisture': 'viridis',
                          'concentration': 'viridis',
                          'diffusivity': 'viridis',
                          'residual': 'Reds',
                          'participation': 'Blues',
                          'axis_ratio': 'YlOrRd'},
             '_quantity_note': '连续量按物理量取色阶，不按审美取。温度=大热亮、水分/浓度=大湿亮、扩散=大快亮、残差=大误差深红。跨图同量同色；未登记的量先去 '
                               'config/visualization.json 的 quantity_cmap 加一行。'},
 'canvas': {'zh': {'width_mm': 160, 'half_width_mm': 80, 'height_mm': 100, 'dpi': 300},
            'en': {'width_mm': 183, 'half_width_mm': 88, 'height_mm': 110, 'dpi': 300},
            },
 'lines': {'markers': ['o', 's', '^', 'D', 'v', 'P', 'X', '*'],
           'linestyles': ['-', '--', ':', '-.', [0, [3, 1, 1, 1, 1, 1]], [0, [6, 1, 1, 1]]],
           '_note': '颜色 + 线型 + 标记三重区分。相邻 series 色在灰度下可能只差一点，不能只靠颜色。'},
 'surface3d': {'edgecolor': '#5A5A5A',
               'linewidth': 0.35,
               'rcount': 37,
               'ccount': 40,
               'zoom': 1.3,
               'view': {'elev': 25, 'azim': 45}},
 'composition': {'panel_title': 'bold',
                 'hero_fraction': [0.4, 0.55],
                 'gutter_mm': 4.0,
                 'margin_mm': 6.0,
                 },
 'export': {'png_dpi': 300,
            'tiff_dpi': 600,
            'formats': ['pdf', 'svg', 'png'],
            'editable_text': True,
            '_note': 'PDF fonttype 42、SVG fonttype none；交付 PDF/SVG/PNG，投稿包另出 600 dpi TIFF。'},
 'bars': {'series': ['#5B8FF9', '#61DDAA', '#F6BD16', '#7262FD', '#78D3F8', '#F08BB4'],
          '_note': '柱状图用浅而鲜艳的科研色：亮蓝/薄荷绿/暖黄/紫/天蓝/粉；不用深绿/深海军蓝。红仍留给阈值/警示。配细描边、无 hatch、墨色数值。'},
 'quantity_cmap': {'temperature': {'cmap': 'inferno',
                                   'direction': '大=热=亮/橙黄，小=冷=暗紫',
                                   'why': "温度与'亮/暖'同向，读数前就能看出哪边热。",
                                   'gamma': 0.6},
                   'moisture': {'cmap': 'viridis',
                                'direction': '大=湿=亮黄，小=干=暗紫',
                                'why': '与 temperature 同族观感（**深底 + 亮前沿**），但色相不同、不会混淆；低端是深紫 ⇒ 白网格线与白虚线天然可见。不用 '
                                       'YlGnBu 的原因：ColorBrewer 顺序色阶的低端**近白**，一大片干区铺开就是米白底，会把白线吃掉。',
                                'gamma': 0.5},
                   'concentration': {'cmap': 'viridis',
                                     'direction': '大=浓=亮黄，小=稀=暗紫',
                                     'why': '与 moisture 同族同向，避免浓度场与水分场同图不同色。',
                                     'gamma': 0.5},
                   'diffusivity': {'cmap': 'viridis',
                                   'direction': '大=扩散快=亮黄，小=扩散慢=暗紫',
                                   'why': '附录 3 的 D(C,T) 随 C 与 T 单调增 ⇒ 与 moisture '
                                          "同向（越湿越暖、扩散越快），同族色阶让'快/慢'与'湿/干'的直觉一致；单开一个键是为了让该量跨图同色，而不是借用 "
                                          'moisture 的语义。',
                                   'gamma': 0.45},
                   'residual': {'cmap': 'Reds',
                                'slice': [0.35, 1.0],
                                'direction': '大=误差大=深红，0=近白',
                                'why': '误差量单向、零值该退成底色；但纯白底会把白网格线吃掉，故低端也裁一点。'},
                   'dry_time': {'cmap': 'YlOrRd',
                                'slice': [0.15, 0.95],
                                'direction': '大=烘干更久（深橙红），小=干得快（浅黄）',
                                'gamma': 0.75,
                                'why': 't_dry 是单向时长量，与 residual 的 Reds 同属暖色但色相不同（YlOrRd 低端偏黄、Reds '
                                       '低端偏粉白）；低端裁到 0.15 让 2×2 里 25 h 那一格仍与白格线分开。'},
                   'participation': {'cmap': 'Blues',
                                     'slice': [0.3, 1.0],
                                     'direction': '大=该模态参与强（|ξ_mn|/max 大）=深蓝；0=无参与=近白（低端已裁到 0.30，防白网格线被吃掉）',
                                     'why': '参与模态集合是「有没有 m≥1 模态」这一维度判据的输入，量纲是**相对幅值比**，只有一端有意义（0 '
                                            '是无参与），故用单向顺序色阶；与 moisture/temperature 的 viridis 族刻意不同色，免得与场图混淆。',
                                     'gamma': 0.7},
                   'axis_ratio': {'cmap': 'YlOrRd',
                                  'slice': [0.3, 1.0],
                                  'direction': '大=相量轴比 σ₂/σ₁ 大（屏上图案用得到二维）=深红；0=退化为线段=近白（低端已裁到 0.30）',
                                  'why': '轴比是「图案是一维线段还是二维图案」的连续度量，判据阈值 1e-3 在低端，故低端必须拉开（gamma<1）且裁掉近白；用暖色阶与 '
                                         'participation 的蓝族区分。',
                                  'gamma': 0.6},
                   'temperature_table': {'cmap': 'hot',
                                         'direction': '大=热=亮黄，小=冷=黑',
                                         'why': '温度矩阵用 hot（黑-红-黄）；与温度场同向，但矩阵没有空间插值，近黑低端仍能读出格子边界。'},
                   'response_surface': {'cmap': 'coolwarm',
                                        'direction': '高=红、低=蓝、中间=白',
                                        'why': '三维响应面用 coolwarm；蓝-白-红在 3D 曲面上比 viridis '
                                               '更能读出高低起伏，也避免整片暗紫。'}}}

STYLE["typography"] = TYPOGRAPHY
STYLE["surface"] = STYLE.get("surface3d", {})
STYLE["warn"] = STYLE.get("palette", {}).get("semantic", {}).get("warn", "#EF4444")
STYLE["lines"].update({"width": 1.2, "marker_size": 4.5, "tick_width": 0.8, "spine_width": 0.8})

ctx = dataclasses.replace(studio.context(SKILL), tokens=STYLE)
_charts.set_default_settings(STYLE)
_demo.ctx = ctx

PANEL = {"axes": "ax", "projection": None, "role": "hero"}

def demo_data():
    rows = ["0 h", "12 h", "24 h", "48 h"]
    cols = ["r 0.2", "r 0.6", "r 1.0", "r 1.4", "r 1.8"]
    vals = np.array([[0.05 + 2.5 * np.exp(-((float(c[2:]) - 2.0) ** 2) / 0.55)
                      * np.exp(-float(rr[:-2]) / 32.0) for c in cols] for rr in rows])
    return {"rows": rows, "cols": cols, "vals": vals}

def draw(ax, data, **kwargs):
    """Render one annotated-heatmap panel into an existing Axes."""
    options = dict(kwargs)
    values = data.get("vals", data.get("matrix", data.get("values")))
    cols = data.get("cols", data.get("columns"))
    rows = data.get("rows")
    if values is None or cols is None or rows is None:
        raise ValueError("D18 needs rows + cols/columns + vals/matrix")
    rows, cols = list(rows), list(cols)
    kind = str(options.pop("kind", data.get("kind", "auto")))
    table_mode = kind == "table"
    # The legacy table_heatmap alias draws the full matrix even when small;
    # the adapter marks that case explicitly instead of switching to a table.
    allow_small = bool(options.pop("allow_small",
                                   data.get("allow_small", False)))
    if (not table_mode and not allow_small
            and (len(rows) < 2 or len(cols) < 2
                 or len(rows) * len(cols) < 6)):
        raise ValueError(
            f"D18 只有 {len(rows)}×{len(cols)} = {len(rows) * len(cols)} 格；"
            "少于 6 格或单维 <2，不适合画热力图。改用 grouped_bars"
            "（每个组合一根柱）或 kind=\"table\" 的表格。")
    values = np.asarray(values, float)
    if values.shape == (len(cols), len(rows)) and             values.shape != (len(rows), len(cols)):
        values = values.T
    if values.shape != (len(rows), len(cols)):
        raise ValueError(
            f"D18 matrix shape {values.shape} does not match rows/cols "
            f"({len(rows)}, {len(cols)})")
    value_fmt = str(options.pop("value_fmt", data.get("value_fmt", "{:.3g}")))
    if table_mode:
        ax.axis("off")
        bbox = options.pop("table_bbox", data.get("table_bbox"))
        corner = options.pop("corner_label", data.get("corner_label"))
        if corner is not None:
            # Put row labels inside the grid; matplotlib's rowLabels sit
            # outside and leave a blank corner that reads as a broken table.
            kwargs = {"cellText": [[str(label)] +
                                   [value_fmt.format(float(v)) for v in row]
                                   for label, row in zip(rows, values)],
                      "colLabels": [str(corner)] + cols,
                      "cellLoc": "center"}
        else:
            kwargs = {"cellText": [[value_fmt.format(float(v)) for v in row]
                                   for row in values],
                      "rowLabels": rows, "colLabels": cols,
                      "cellLoc": "center"}
        if bbox is not None:
            kwargs["bbox"] = [float(v) for v in bbox]
        else:
            kwargs["loc"] = "center"
        table = ax.table(**kwargs)
        table.auto_set_font_size(False)
        table.set_fontsize(mpl.rcParams["axes.labelsize"] * 1.05)
        for cell in table.get_celld().values():
            cell.set_edgecolor("#B8C4D0")
            cell.set_linewidth(0.8)
        title = options.pop("table_title", data.get("table_title"))
        if title and bbox is not None:
            ax.text(0.5, float(bbox[1]) + float(bbox[3]) + 0.03, str(title),
                    transform=ax.transAxes, ha="center", va="bottom",
                    fontsize=mpl.rcParams["axes.labelsize"] * 1.0,
                    fontweight="bold", color="#1F2937")
        note = options.pop("table_note", data.get("table_note"))
        if note:
            y = (float(bbox[1]) - 0.03) if bbox is not None else 0.10
            ax.text(0.5, y, str(note), transform=ax.transAxes,
                    ha="center", va="top",
                    fontsize=mpl.rcParams["axes.labelsize"] * 0.95,
                    color="#475569")
        return ax
    # The legacy annotated_heatmap recipe defaults to a readable 10x8 sample;
    # keep that contract unless the caller explicitly overrides it.
    max_rows = options.pop("max_rows", data.get("max_rows", 10))
    max_cols = options.pop("max_cols", data.get("max_cols", 8))

    def _even(n, k):
        k = max(1, min(int(k), n))
        return sorted(set(np.linspace(0, n - 1, k).round().astype(int).tolist()))

    ri = _even(len(rows), max_rows)
    ci = _even(len(cols), max_cols)
    values = values[np.ix_(ri, ci)]
    rows = [rows[i] for i in ri]
    cols = [cols[i] for i in ci]
    quantity = options.pop("quantity", data.get("quantity", "moisture"))
    colorbar_label = options.pop(
        "colorbar_label", data.get("colorbar_label", ctx.L("value")))
    cmap = options.pop("cmap", data.get("cmap"))
    annotate = options.pop("annotate", data.get("annotate", True))
    label_rotation = options.pop("label_rotation", data.get("label_rotation", 45.0))
    contour = options.pop("contour", data.get("contour"))
    studio.heatmap_panel(ax, values, rows, cols, ctx,
                         quantity=quantity, colorbar_label=colorbar_label,
                         annotate=(None if annotate is None else bool(annotate)),
                         label_rotation=float(label_rotation),
                         fmt=str(value_fmt), cmap=cmap, kind=kind,
                         contour=(None if contour is None else bool(contour)),
                         **options)

def demo():
    fig = fig2d(140, 100)
    ax = fig.add_subplot(111)
    draw(ax, demo_data())
    save(fig, "annotated_heatmap")

if __name__ == "__main__":
    with studio.style(ctx):
        demo()
