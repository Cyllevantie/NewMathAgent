"""Stable continuous palettes keyed by physical quantity and recorded unit."""
from __future__ import annotations

import hashlib
import re
import unicodedata
from collections import Counter
from collections.abc import Mapping

import matplotlib as mpl
import numpy as np


SEQUENTIAL = ("viridis", "cividis", "plasma", "magma", "inferno", "YlGnBu",
              "YlOrRd", "Blues", "Greens", "Reds", "Purples", "Oranges")
DIVERGING = ("RdBu_r", "BrBG", "PuOr", "PRGn", "coolwarm")
GENERIC = {"", "value", "field", "response_surface", "值", "数值"}
SIGNED = {"difference", "delta", "anomaly", "signed_change", "signed_residual",
          "residual_signed", "correlation", "差值", "有符号残差", "相关系数"}
_REPEATED_DEFAULTS = {"concentration": ("viridis", "cividis"),
                      "diffusivity": ("viridis", "magma")}
_NOMINAL_UNITS = {"temperature": "°C", "moisture": "kg/kg",
                  "concentration": "kg/kg", "diffusivity": "m²/s",
                  "effect_ratio": "1"}


def normalize_unit(unit: object) -> str:
    """Normalize notation only; percent, ratios and affine units stay distinct."""
    text = unicodedata.normalize("NFKC", str(unit or "")).strip()
    text = re.sub(r"\\(?:mathrm|textrm|text)\{([^{}]*)\}", r"\1", text)
    text = re.sub(r"\^\{?(-?\d+)\}?", r"\1", text)
    return re.sub(r"\s+", "", text.replace("$", "").replace("−", "-"))


def identity(quantity: object, unit: object = "", label: object = "") -> tuple[str, str]:
    """Use the label only when the quantity is a generic plotting role."""
    name = unicodedata.normalize("NFKC", str(quantity or "")).strip()
    text = unicodedata.normalize("NFKC", str(label or "")).strip()
    parts = re.split(r"\s+/\s+", text, maxsplit=1)
    if name in GENERIC and parts[0] and parts[0] not in GENERIC:
        name = parts[0]
    if not unit and len(parts) == 2:
        unit = parts[1]
    return re.sub(r"\s+", " ", name), normalize_unit(unit)


def _entry(quantity, name, registry):
    entry = registry.get(name)
    if entry is None and not (str(quantity or "") in GENERIC and name not in GENERIC):
        entry = registry.get(str(quantity or ""))
    return entry


def _pick(pool, key):
    return pool[int.from_bytes(hashlib.sha256(key).digest()[:8], "big") % len(pool)]


def _preferred(quantity, name, normalized_unit, entry):
    preset = entry.get("cmap") if isinstance(entry, Mapping) else entry
    key = f"{name}\0{normalized_unit}".encode("utf-8")
    signed = name in SIGNED or (isinstance(entry, Mapping)
                                and entry.get("scale_kind") == "diverging")
    if isinstance(entry, Mapping) and entry.get("scale_kind") == "sequential":
        signed = False
    if name in _REPEATED_DEFAULTS:
        old, replacement = _REPEATED_DEFAULTS[name]
        if preset == old:
            preset = replacement
    if name in GENERIC or preset is None:
        pool = DIVERGING if signed else SEQUENTIAL
        preset = _pick(pool, key)
    elif signed and preset in SEQUENTIAL:
        preset = _pick(DIVERGING, key)
    # A response surface describes a layout, not a signed physical quantity.
    if not signed and preset in DIVERGING and str(quantity or "") in GENERIC:
        preset = _pick(SEQUENTIAL, key)
    pool = DIVERGING if signed or preset in DIVERGING else SEQUENTIAL
    nominal = (entry.get("unit") if isinstance(entry, Mapping) else None)
    nominal = normalize_unit(nominal if nominal is not None else _NOMINAL_UNITS.get(name))
    if normalized_unit and normalized_unit != nominal and isinstance(entry, Mapping):
        alternatives = tuple(value for value in pool if value != preset)
        preset = _pick(alternatives, key)
    return preset, pool


def resolve(quantity: object, *, unit: object = "", label: object = "",
            registry: Mapping | None = None, cmap=None, planned=None):
    """Resolve an explicit map, planned preset or deterministic fallback."""
    if cmap is not None:
        return cmap
    name, normalized_unit = identity(quantity, unit, label)
    entry = _entry(quantity, name, registry or {})
    preset = planned or _preferred(quantity, name, normalized_unit, entry)[0]
    segment = entry.get("slice") if isinstance(entry, Mapping) else None
    if not segment:
        return preset
    lo, hi = map(float, segment)
    base = mpl.colormaps[preset]
    return mpl.colors.LinearSegmentedColormap.from_list(
        f"{preset}[{lo:g}-{hi:g}]", base(np.linspace(lo, hi, 256)))


def plan(identities, registry: Mapping | None = None, *,
         fixed: Mapping | None = None) -> dict[tuple[str, str], str]:
    """Allocate new field identities around the paper’s fixed assignments."""
    registry = registry or {}
    entries = {}
    for item in identities:
        if isinstance(item, Mapping):
            quantity = item.get("quantity") or item.get("field") or "value"
            unit, label = item.get("unit", ""), item.get("label", "")
        else:
            quantity, unit = item
            label = ""
        key = identity(quantity, unit, label)
        entry = _entry(quantity, key[0], registry)
        entries[key] = (quantity, entry)
    def priority(key):
        quantity, entry = entries[key]
        nominal = entry.get("unit") if isinstance(entry, Mapping) else None
        nominal = normalize_unit(nominal if nominal is not None else _NOMINAL_UNITS.get(key[0]))
        return entry is None, bool(key[1] and key[1] != nominal), key
    allocated = dict(fixed or {})
    used = Counter(allocated.values())
    for key in sorted(entries.keys() - allocated.keys(), key=priority):
        quantity, entry = entries[key]
        preferred, pool = _preferred(quantity, *key, entry)
        candidates = tuple(dict.fromkeys((preferred, *pool)))
        minimum = min(used[preset] for preset in candidates)
        choices = tuple(preset for preset in candidates if used[preset] == minimum)
        token = f"{key[0]}\0{key[1]}".encode("utf-8")
        chosen = preferred if preferred in choices else _pick(choices, token)
        allocated[key] = chosen
        used[chosen] += 1
    return {key: allocated[key] for key in sorted(allocated)}
