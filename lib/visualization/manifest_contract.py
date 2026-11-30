# -*- coding: utf-8 -*-
"""DATA_MANIFEST 的结构绑定与 claim 反向登记。

④ 的 ``structures`` 把字段绑到通道；通道名就是字段角色。这里只判
“绑定通道 ↔ fields[].roles”是否相容，以及 claim 的 ``evidence_refs``
是否真的在对应 bundle 的 ``claims`` 里登记。视觉选型仍归 ⑦。
"""
from __future__ import annotations

from collections.abc import Mapping

# 通道 -> 可以承接该通道的字段角色。x/y/z 只认坐标角色；value 兼容矩阵和
# 序列，因为同一个数组既可能画成场值，也可能画成一条线。
ROLE_COMPAT = {
    "x": frozenset({"x", "spatial"}),
    "y": frozenset({"y", "value", "series", "spatial"}),
    "z": frozenset({"z", "value"}),
    "value": frozenset({"value", "z", "matrix", "series"}),
    "field": frozenset({"value", "z", "matrix", "series"}),
    "series": frozenset({"series", "category", "group", "label"}),
    "category": frozenset({"category", "label", "group"}),
    "group": frozenset({"group", "category"}),
    "row": frozenset({"row"}),
    "column": frozenset({"column"}),
    "matrix": frozenset({"matrix", "value"}),
    "geometry": frozenset({"geometry"}),
    "label": frozenset({"label"}),
    "level": frozenset({"level", "value", "category", "group"}),
    "time": frozenset({"time"}),
    "spatial": frozenset({"spatial", "x", "y"}),
}
PAIR_KEYS = frozenset({"a", "b", "values"})
STRUCTURE_META_KEYS = frozenset({"kind", "note"})
KNOWN_ROLES = frozenset().union(*ROLE_COMPAT.values())


def field_roles(fields: Mapping | None) -> dict[str, set[str]]:
    """Normalize ``fields`` metadata to ``name -> roles``."""
    out: dict[str, set[str]] = {}
    for name, meta in (fields or {}).items():
        if isinstance(meta, Mapping):
            roles = meta.get("roles") or []
        else:
            roles = meta or []
        out[str(name)] = {str(role) for role in roles if str(role).strip()}
    return out


def _names(value) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, (list, tuple, set)):
        return [str(item) for item in value if isinstance(item, str)]
    return []


def role_issues(figure_id: str, structures, fields: Mapping | None) -> list[str]:
    """Return structure bindings whose channel is incompatible with the field role."""
    issues: list[str] = []
    roles_by_field = field_roles(fields)
    if not isinstance(structures, list):
        return issues
    for index, structure in enumerate(structures):
        if not isinstance(structure, Mapping):
            continue
        kind = str(structure.get("kind") or "")
        bindings: list[tuple[str, set[str]]] = []
        for key, value in structure.items():
            channel = str(key)
            if channel in STRUCTURE_META_KEYS:
                continue
            names = [name for name in _names(value) if name in roles_by_field]
            if not names:
                continue
            if kind == "paired" and channel in PAIR_KEYS:
                channel = "value"
            allowed = ROLE_COMPAT.get(channel)
            if allowed is None:
                continue
            for name in names:
                roles = roles_by_field[name]
                if roles - KNOWN_ROLES:
                    # 未知角色由 manifest 的词表检查报；这里不重复判兼容性。
                    continue
                if roles.isdisjoint(allowed):
                    issues.append(
                        f"{figure_id}: structures[{index}].{key} 把 {name} 当 {channel} 用，"
                        f"但 fields[{name}].roles={sorted(roles)} 不含 "
                        f"{sorted(allowed)} 中任一角色")
            bindings.append((channel, set(names)))
        if kind == "paired":
            values = {name for channel, names in bindings
                      if channel == "value" for name in names}
            if len(values) < 2:
                issues.append(
                    f"{figure_id}: structures[{index}] 是 paired，必须绑定两个值字段，"
                    f"实际只有 {sorted(values)}")
        if kind == "event" and not any(channel in {"time", "spatial"}
                                       for channel, _ in bindings):
            issues.append(
                f"{figure_id}: structures[{index}] 是 event，但没有 time/spatial 字段绑定")
    return issues
