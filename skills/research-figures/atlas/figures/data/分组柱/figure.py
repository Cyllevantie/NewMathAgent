# -*- coding: utf-8 -*-
"""grouped_bars — 2–12 个类别、2–5 个序列，读者要直接读数

All colors, canvas, line widths, colormaps and 3D settings for this figure
live in the STYLE block below.  Font family and font sizes are shared via
styles/typography.py; edit that file if you want to re-font the whole library.
"""
INDEX = "D16"
NAME = "分组柱"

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

PANEL = {"axes": "ax", "projection": None, "role": "comparison"}

def demo_data():
    # 示例：问题三 / 问题四
    return {
        "categories": ["N 40", "N 80", "N 160", "N 320"],
        "series": {"方案 1": [57.66, 57.40, 57.29, 57.25],
                   "方案 2": [50.97, 50.91, 50.89, 50.88]},
        "ylabel": "干燥时间 / h",
    }

def draw(ax, data, **kwargs):
    """Render one grouped-bar panel into an existing Axes."""
    options = dict(data or {})
    options.update(kwargs)
    categories = options.pop("categories")
    series = options.pop("series")
    ylabel = options.pop("ylabel", ctx.L("value"))
    xlabel = options.pop("xlabel", None)
    value_fmt = options.pop("value_fmt", "{:.2f}")
    horizontal = options.pop("horizontal", False)
    hatches = options.pop("hatches", False)
    value_labels = options.pop("value_labels", True)
    hline = options.pop("hline", None)
    hline_label = options.pop("hline_label", None)
    title = options.pop("title", None)
    rotate_labels = options.pop("rotate_labels", "auto")
    errors = options.pop("errors", None)
    legend = options.pop("legend", True)
    studio.grouped_bars(ax, categories, series, ctx,
                        ylabel=ylabel, xlabel=xlabel, value_fmt=value_fmt,
                        horizontal=bool(horizontal), hatches=bool(hatches),
                        value_labels=bool(value_labels), hline=hline,
                        hline_label=hline_label, errors=errors, title=title,
                        rotate_labels=rotate_labels, **options)
    if legend and isinstance(series, dict) and len(series) > 1:
        # The key belongs to this panel, not to the whole figure.  Three
        # narrow columns keep a nine-heat key inside the panel width; five
        # columns overflow a 47–53 mm panel into the neighbouring column.
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0),
                  ncol=min(len(series), 3), frameon=False,
                  fontsize=6.0 if len(series) > 4 else 7.0,
                  handlelength=1.0, columnspacing=0.6, borderaxespad=0.2)

def demo():
    fig = fig2d(140, 100)
    ax = fig.add_subplot(111)
    draw(ax, demo_data())
    save(fig, "grouped_bars")

if __name__ == "__main__":
    with studio.style(ctx):
        demo()
