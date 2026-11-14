# -*- coding: utf-8 -*-
"""渲染后检查两类会误导读者的轴编码。

只提示，不拦截：自定义面板不受 atlas applicability 表约束，模板选项也可能
把柱状图放到对数轴上。两条规则：

- 对数轴柱状图：柱高被读成比例，1→10 与 10→100 看起来一样；
- 色标未覆盖数据：极端值被截断，读者看不到真实范围。

图表类型是否贴合 claim 不在这里判断，交给 ``check_atlas_applicability``
和视觉复核。
"""
from __future__ import annotations

import numpy as np
from matplotlib import colors as mcolors
from matplotlib.patches import Rectangle


def _is_bar(patch) -> bool:
    """只认有非零长宽的矩形；图例色块不在 ``ax.patches`` 里。"""
    if not isinstance(patch, Rectangle):
        return False
    try:
        return bool(patch.get_width()) or bool(patch.get_height())
    except (AttributeError, TypeError, ValueError):
        return False


def _colorbars(fig):
    """兼容 ``ax._colorbar`` 与 ``fig.colorbars`` 两种取法。"""
    seen: set[int] = set()
    for ax in getattr(fig, "axes", []):
        bar = getattr(ax, "_colorbar", None)
        if bar is not None and id(bar) not in seen:
            seen.add(id(bar))
            yield bar
    for bar in getattr(fig, "colorbars", []) or []:
        if id(bar) not in seen:
            seen.add(id(bar))
            yield bar


def _clipped_colorbar(bar):
    """返回 ``(data_min, data_max, clim_lo, clim_hi)``；没截断就返回 None。"""
    mappable = getattr(bar, "mappable", None)
    norm = getattr(mappable, "norm", None)
    if mappable is None or norm is None:
        return None
    # BoundaryNorm/LogNorm 的区间不是线性数据界，直接比较会误报。
    if isinstance(norm, (mcolors.BoundaryNorm, mcolors.LogNorm)):
        return None
    try:
        array = mappable.get_array()
    except (AttributeError, TypeError, ValueError):
        return None
    if array is None:
        return None
    values = np.asarray(np.ma.filled(array, np.nan), dtype=float).ravel()
    values = values[np.isfinite(values)]
    if values.size == 0:
        return None
    try:
        lo, hi = mappable.get_clim()
    except (AttributeError, TypeError, ValueError):
        return None
    if not (np.isfinite(lo) and np.isfinite(hi)) or hi <= lo:
        return None
    span = hi - lo
    tol = 1e-6 * max(abs(span), 1e-12)
    data_min, data_max = float(values.min()), float(values.max())
    if data_min < lo - tol or data_max > hi + tol:
        return data_min, data_max, float(lo), float(hi)
    return None


def issues(fig) -> list[str]:
    """返回一行的提示；正常图不应抛异常。"""
    out: list[str] = []
    for index, ax in enumerate(getattr(fig, "axes", []), start=1):
        if getattr(ax, "_colorbar", None) is not None:
            continue
        bars = [patch for patch in getattr(ax, "patches", []) if _is_bar(patch)]
        if len(bars) < 3:
            continue
        if ax.get_yscale() == "log":
            out.append(
                f"面板 {index} 的 y 轴是对数轴且有 {len(bars)} 个柱：柱高不表示比例，"
                "改用点线图/热图；若确为数量级对比，在图注写明")
        if ax.get_xscale() == "log":
            out.append(
                f"面板 {index} 的 x 轴是对数轴且有 {len(bars)} 个柱：柱长不表示比例，"
                "改用点线图/热图；若确为数量级对比，在图注写明")
    for bar in _colorbars(fig):
        clipped = _clipped_colorbar(bar)
        if clipped is None:
            continue
        data_min, data_max, lo, hi = clipped
        label = ""
        try:
            label = bar.ax.get_ylabel() or bar.ax.get_xlabel() or ""
        except (AttributeError, TypeError, ValueError):
            pass
        suffix = f"（{label}）" if label else ""
        out.append(
            f"色标范围 [{lo:g}, {hi:g}] 未覆盖数据 [{data_min:g}, {data_max:g}]{suffix}："
            "极端值被截断；扩色标，或在图注写明截断规则")
    return out
