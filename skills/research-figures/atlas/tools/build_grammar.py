# -*- coding: utf-8 -*-
"""Build grammar/index.json from manifests; mechanism tags win over family defaults."""
from __future__ import annotations

import json
from pathlib import Path

try:
    from PIL import Image
except ImportError:  # pragma: no cover - Pillow is present in this project
    Image = None

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "figures" / "data"
OUT = ROOT / "grammar" / "index.json"
PACKS = ROOT / "grammar" / "style_packs"
PANEL_RULES = json.loads(
    (ROOT / "grammar" / "panel_rules.json").read_text(encoding="utf-8"))
COLOR_PROFILES = json.loads(
    (ROOT / "grammar" / "color_profiles.json").read_text(
        encoding="utf-8")).get("figures", {})

FAMILY_DEFAULTS = {
    "line": {
        "drawing_mode": ["line"], "view": "2d",
        "primitives": ["line", "axis", "annotation"],
        "style_pack": "statistical",
    },
    "distribution": {
        "drawing_mode": ["distribution"], "view": "2d",
        "primitives": ["distribution_shape", "axis", "annotation"],
        "style_pack": "statistical",
    },
    "category": {
        "drawing_mode": ["category"], "view": "2d",
        "primitives": ["bars", "axis", "annotation"],
        "style_pack": "statistical",
    },
    "matrix": {
        "drawing_mode": ["matrix"], "view": "matrix",
        "primitives": ["heatmap", "grid", "annotation"],
        "style_pack": "statistical",
    },
    "field3d": {
        "drawing_mode": ["field"], "view": "2d",
        "primitives": ["field", "colorbar", "annotation"],
        "style_pack": "statistical",
    },
    "circular": {
        "drawing_mode": ["polar_ring"], "view": "radial",
        "primitives": ["polar_grid", "ring", "annotation"],
        "style_pack": "statistical",
    },
    "mechanism": {
        "drawing_mode": ["schematic_2d"], "view": "2d",
        "primitives": [],
        "style_pack": "mechanism_line",
    },
}

NETWORK_KEYS = ("network", "arc", "chord", "tree")


def _defaults(family: str, fig_id: str) -> dict:
    base = dict(FAMILY_DEFAULTS.get(family, FAMILY_DEFAULTS["mechanism"]))
    if family == "field3d" and ("3d" in fig_id or "surface" in fig_id):
        base.update(drawing_mode=["surface3d"], view="3d",
                    primitives=["surface", "mesh", "colorbar"])
    if family == "circular" and any(key in fig_id for key in NETWORK_KEYS):
        base.update(drawing_mode=["network"], view="network",
                    primitives=["node_link", "edge", "annotation"])
    return base


def _image_profile(example: Path) -> tuple[float | None, list[int] | None]:
    if Image is None or not example.is_file():
        return None, None
    try:
        with Image.open(example) as image:
            width, height = image.size
    except OSError:
        return None, None
    if not width or not height:
        return None, None
    return round(width / height, 3), [width, height]


def _aspect_class(aspect_ratio: float | None) -> str:
    if aspect_ratio is None:
        return "unknown"
    if aspect_ratio >= PANEL_RULES["aspect"]["flat_min"]:
        return "flat"
    if aspect_ratio < PANEL_RULES["aspect"]["tall_max"]:
        return "tall"
    return "square"


def _min_mm(value) -> list[int] | None:
    if isinstance(value, dict):
        width, height = value.get("width"), value.get("height")
    elif isinstance(value, (list, tuple)) and len(value) == 2:
        width, height = value
    else:
        return None
    if isinstance(width, (int, float)) and isinstance(height, (int, float)):
        return [int(width), int(height)]
    return None


def main() -> int:
    figures = []
    needs_review = []
    pack_names = {path.stem for path in PACKS.glob("*.json")}
    for manifest_path in sorted(DATA.glob("*/manifest.json")):
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        family = data.get("family", "")
        fig_id = data.get("id") or manifest_path.parent.name
        explicit = "drawing_mode" in data
        tags = {key: data.get(key) for key in
                ("drawing_mode", "view", "primitives", "style_pack")}
        if not explicit:
            tags = _defaults(family, fig_id)
        weight = data.get("weight") or ""
        aspect_ratio, image_px = _image_profile(manifest_path.parent / "example.png")
        standard_min = PANEL_RULES["min_panel_mm"]["standard"].get(weight)
        compact_min = PANEL_RULES["min_panel_mm"]["compact"].get(weight)
        min_panel_mm = _min_mm(data.get("min_panel_mm")) or standard_min
        color_profile = COLOR_PROFILES.get(data.get("index"), {})
        tags.update({
            "overlay_ok": data.get("overlay_ok") or [],
            "stitch_ok": data.get("stitch_ok") or [],
            "alternative_of": data.get("alternative_of") or [],
            "weight": weight,
            "stitch_role": data.get("stitch_role") or "",
            "aspect": _aspect_class(aspect_ratio),
            "aspect_ratio": aspect_ratio,
            "image_px": image_px,
            "min_panel_mm": min_panel_mm,
            "min_panel_mm_compact": _min_mm(data.get("min_panel_mm")) or compact_min,
            "color_scope": color_profile.get("scope"),
            "color_families": color_profile.get("families") or [],
            "color_default": color_profile.get("default"),
        })
        tags["tag_source"] = "manifest" if explicit else "family-default"
        if family == "mechanism" and not explicit:
            needs_review.append(data.get("index"))
        pack = tags.get("style_pack")
        if pack and pack not in pack_names:
            needs_review.append(f"{data.get('index')}:missing-pack:{pack}")
        figures.append({
            "index": data.get("index"),
            "name": data.get("name"),
            "id": fig_id,
            "family": family,
            "folder": f"figures/data/{manifest_path.parent.name}",
            "example": f"figures/data/{manifest_path.parent.name}/example.png",
            **tags,
        })
    figures.sort(key=lambda item: int((item.get("index") or "D999")[1:]))
    counts: dict[str, int] = {}
    for item in figures:
        counts[item.get("tag_source", "?")] = counts.get(
            item.get("tag_source", "?"), 0) + 1
    family_counts: dict[str, int] = {}
    aspect_counts: dict[str, int] = {}
    weight_counts: dict[str, int] = {}
    color_counts: dict[str, int] = {}
    for item in figures:
        family_counts[item["family"]] = family_counts.get(item["family"], 0) + 1
        aspect_counts[item["aspect"]] = aspect_counts.get(item["aspect"], 0) + 1
        weight_counts[item["weight"]] = weight_counts.get(item["weight"], 0) + 1
        color_counts[item.get("color_scope") or "unknown"] = (
            color_counts.get(item.get("color_scope") or "unknown", 0) + 1)
    OUT.write_text(json.dumps({
        "schema_version": 1,
        "source": "figure manifests; defaults by family; aspect from example.png",
        "counts": {"total": len(figures), "tag_source": counts,
                   "by_family": family_counts, "by_aspect": aspect_counts,
                   "by_weight": weight_counts, "by_color_scope": color_counts},
        "needs_review": sorted(set(item for item in needs_review if item)),
        "figures": figures,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT} figures={len(figures)} tag_source={counts}")
    if needs_review:
        print("needs_review:", sorted(set(needs_review)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
