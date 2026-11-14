# -*- coding: utf-8 -*-
"""Infer a template field_map from a derived view's field names.

``derive_views`` emits canonical containers: ``x`` + ``profile_i`` + ``label_i``
for profiles, ``points`` for point clouds, ``group``/``value`` for groups and
``panel``/``label``/``value`` for panel lists.  This module maps them onto an
atlas template's required fields, so a derived view can be bound without a
hand-written field_map.
"""
from __future__ import annotations

from pathlib import Path

from bind_panel import atlas_manifest, required_fields

# Some manifests leave required_fields empty although their draw() needs a
# container; name the container explicitly rather than guessing from the name.
FIELD_ALIASES = {
    "events": "event",
    "times": "time",
    "categories": "label",
    "values": "value",
}

ATLAS_VIEW_HINTS = {
    "D05": "series",
    "D12": "groups",
    "D37": "groups",
    "D68": "panels",
    "D96": "series",
    "D97": "points",
}


def infer_field_map(root: str | Path, atlas: str, fields) -> dict:
    fields = {str(x) for x in fields}
    manifest = atlas_manifest(root, atlas)
    required = set(required_fields(manifest))
    hint = ATLAS_VIEW_HINTS.get(str(atlas))
    if hint:
        required.add(hint)
    profiles = [name for name in sorted(fields) if name.startswith("profile_")]
    labels = [name for name in sorted(fields) if name.startswith("label_")]
    out: dict = {}
    if "series" in required and profiles and "x" in fields:
        out["series"] = {"form": "list", "x": "x", "y": profiles,
                         "label": labels if len(labels) == len(profiles) else profiles}
    if "points" in required and "points" in fields:
        out["points"] = "points"
    if "groups" in required and {"group", "value"} <= fields:
        out["groups"] = {"group": "group", "value": "value"}
    if "panels" in required and {"panel", "label", "value"} <= fields:
        out["panels"] = {"panel": "panel", "labels": "label", "values": "value"}
    if "events" in required and {"event", "time"} <= fields:
        out["events"] = {"labels": "event", "times": "time"}
    for name in required:
        if name in out:
            continue
        if name in fields:
            out[name] = name
        elif FIELD_ALIASES.get(name) in fields:
            out[name] = FIELD_ALIASES[name]
    return out


def missing_fields(root: str | Path, atlas: str, fields) -> list[str]:
    manifest = atlas_manifest(root, atlas)
    wanted = set(required_fields(manifest))
    hint = ATLAS_VIEW_HINTS.get(str(atlas))
    if hint:
        wanted.add(hint)
    return sorted(wanted - set(infer_field_map(root, atlas, fields)))
