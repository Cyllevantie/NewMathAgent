# -*- coding: utf-8 -*-
"""Split overlay_with into overlay_ok / stitch_ok / alternative_of."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "figures" / "data"

# (index, partner id) -> relation.  Everything else in the old overlay_with
# was either a stitch or an alternative; classify explicitly to keep the
# fields unambiguous.
RELATIONS = {
    ("D01", "field_contour"): "alternative_of",
    ("D01", "field_front"): "alternative_of",
    ("D02", "field_heatmap"): "alternative_of",
    ("D02", "field_front"): "alternative_of",
    ("D03", "grouped_bars"): "overlay_ok",
    ("D04", "field_contour"): "alternative_of",
    ("D04", "field_front"): "alternative_of",
    ("D05", "grouped_bars"): "overlay_ok",
    ("D09", "mean_dot_plot"): "overlay_ok",
    ("D13", "distribution_box"): "stitch_ok",
    ("D13", "mean_dot_plot"): "overlay_ok",
    ("D14", "grouped_bars"): "stitch_ok",
    ("D15", "profiles"): "overlay_ok",
    ("D16", "dot_interval"): "stitch_ok",
    ("D16", "multi_series_line"): "overlay_ok",
    ("D20", "correlation_matrix"): "alternative_of",
    ("D20", "histogram_kde"): "stitch_ok",
    ("D21", "regression_scatter"): "stitch_ok",
    ("D22", "roc_curve_ci"): "alternative_of",
    ("D25", "field_contour"): "stitch_ok",
    ("D26", "surface3d"): "stitch_ok",
    ("D26", "field_contour"): "stitch_ok",
    ("D27", "field_heatmap"): "overlay_ok",
    ("D37", "histogram_kde"): "alternative_of",
    ("D41", "field_heatmap"): "overlay_ok",
    ("D41", "field_contour"): "overlay_ok",
    ("D47", "regression_scatter"): "stitch_ok",
    ("D49", "density_scatter_fit"): "alternative_of",
    ("D50", "split_violin_corr_matrix"): "alternative_of",
    ("D50", "corr_mantel"): "alternative_of",
    ("D53", "mean_dot_plot"): "overlay_ok",
    ("D54", "distribution_box"): "stitch_ok",
    ("D54", "ecdf"): "alternative_of",
    ("D58", "histogram_kde"): "alternative_of",
    ("D58", "distribution_box"): "stitch_ok",
    ("D62", "grouped_bars"): "alternative_of",
    ("D63", "dot_interval"): "stitch_ok",
    ("D64", "annotated_heatmap"): "alternative_of",
    ("D65", "regression_scatter"): "alternative_of",
    ("D66", "field_contour"): "alternative_of",
    ("D66", "trajectory"): "overlay_ok",
    ("D66", "field_heatmap"): "alternative_of",
    ("D67", "field_contour"): "alternative_of",
    ("D67", "trajectory"): "overlay_ok",
    ("D68", "dot_interval"): "stitch_ok",
    ("D69", "convergence"): "overlay_ok",
    ("D70", "dot_interval"): "overlay_ok",
    ("D71", "dot_interval"): "overlay_ok",
    ("D72", "multi_series_line"): "overlay_ok",
    ("D78", "grouped_bars"): "stitch_ok",
    ("D78", "multi_series_line"): "overlay_ok",
    ("D97", "field_contour"): "alternative_of",
    ("D97", "density_scatter_fit"): "overlay_ok",
}

FIELDS = ("overlay_ok", "stitch_ok", "alternative_of")


def main() -> int:
    manifests = {}
    ids = set()
    for path in DATA.glob("*/manifest.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        manifests[data["index"]] = (path, data)
        ids.add(data.get("id"))
    missing = []
    for index, (path, data) in sorted(manifests.items()):
        if "overlay_with" not in data:
            continue
        old = data.pop("overlay_with")
        buckets = {field: [] for field in FIELDS}
        for partner in old:
            relation = RELATIONS.get((index, partner))
            if relation is None:
                missing.append((index, partner))
                continue
            if partner not in buckets[relation]:
                buckets[relation].append(partner)
        for field in FIELDS:
            data[field] = buckets[field]
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    counts = {field: sum(1 for _, data in manifests.values() if data.get(field))
              for field in FIELDS}
    print(f"normalized {len(manifests)} manifests; non-empty {counts}")
    if missing:
        print("unmapped old pairs:")
        for item in missing:
            print(" ", item)
        return 1
    unknown = [(index, partner) for index, (_, data) in manifests.items()
               for field in FIELDS for partner in data.get(field, [])
               if partner not in ids]
    if unknown:
        print("unknown partner ids:", unknown)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
