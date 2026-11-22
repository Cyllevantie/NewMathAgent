"""Normalize schematic scale options and record existing scientific components."""
from __future__ import annotations

from functools import wraps

from matplotlib.collections import PathCollection
from matplotlib.patches import Circle, Rectangle, Wedge
from matplotlib.text import Text

from .render_facts import record_object


def scientific_component(name):
    """Add common display-scale options while retaining each component's drawing API."""
    def decorate(draw):
        @wraps(draw)
        def wrapped(ax, ctx, *args, **kwargs):
            actual = kwargs.pop("n_actual", None)
            display = kwargs.pop("n_display", None)
            schematic = kwargs.pop("schematic", True)
            annotations = kwargs.pop("label_annotations", {}) or {}
            if not isinstance(schematic, bool) or not isinstance(annotations, dict):
                raise ValueError("schematic 必须是布尔值，label_annotations 必须是对象")
            for value in (actual, display):
                if value is not None and (type(value) is not int or value < 1):
                    raise ValueError("n_actual/n_display 必须是正整数")
            if display is not None:
                minimum = 4 if name == "radial_control_volumes" else 6
                if display < minimum:
                    raise ValueError(f"n_display 至少为 {minimum}")
                if name in {"radial_control_volumes", "radial_fv_pair"}:
                    kwargs["n_rings"] = display
                if name in {"radial_fv_strip", "radial_fv_pair"}:
                    kwargs["n_cells"] = display
            counts = ([max(4, int(kwargs.get("n_rings", 10)))] if name == "radial_control_volumes"
                      else [max(6, int(kwargs.get("n_cells", 20)))])
            if name == "radial_fv_pair":
                counts.insert(0, max(4, int(kwargs.get("n_rings", 10))))
            count = "/".join(str(n) for n in dict.fromkeys(counts))
            if actual is not None and not schematic and any(n != actual for n in counts):
                raise ValueError("非示意图的实际规模与展示规模必须一致")
            before = {id(item) for item in ax.findobj()}
            result = draw(ax, ctx, *args, **kwargs)
            artists = [item for item in ax.findobj() if id(item) not in before]
            if actual is not None and schematic and any(n != actual for n in counts):
                note = (f"实际离散数 {actual}；图示 {count}" if ctx.language == "zh"
                        else f"Actual discretization {actual}; shown {count}")
                artists.append(ax.text(0.5, -0.02, note, transform=ax.transAxes,
                                       ha="center", va="top", fontsize=7.5))
            record_object(ax, name, artists)
            if name == "radial_control_volumes":
                circles = [a for a in artists if isinstance(a, Circle)]
                wedges = sorted((a for a in artists if isinstance(a, Wedge)), key=lambda a: a.r)
                if circles:
                    record_object(ax, "center_cv", [min(circles, key=lambda a: a.radius)])
                    record_object(ax, "ring_grid", circles)
                if wedges:
                    record_object(ax, "interior_cv", [wedges[0]])
                    record_object(ax, "surface_cv", [wedges[-1]])
            elif name == "radial_fv_strip":
                record_object(ax, "unwrapped_grid", [a for a in artists if isinstance(a, Rectangle)])
                record_object(ax, "cell_nodes", [a for a in artists if isinstance(a, PathCollection)])
                faces = [a for a in artists if hasattr(a, "get_xdata") and len(a.get_xdata()) == 2
                         and a.get_xdata()[0] == a.get_xdata()[1] and a.get_linewidth() >= 1]
                record_object(ax, "cell_faces", faces)
            labels = kwargs.get("labels") or {}
            for key, metadata in annotations.items():
                wanted = labels.get(key)
                if not wanted or not isinstance(metadata, dict):
                    raise ValueError(f"label_annotations.{key} 必须对应 labels 中的实际标签")
                texts = [a for a in artists if isinstance(a, Text) and a.get_text() == wanted]
                if not texts:
                    raise ValueError(f"标签 {key} 未由组件实际绘制")
                record_object(ax, f"label:{key}", texts,
                              label={**metadata, "text": wanted})
            return result
        return wrapped
    return decorate
