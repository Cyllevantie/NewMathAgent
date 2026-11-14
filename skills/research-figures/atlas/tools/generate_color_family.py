# -*- coding: utf-8 -*-
"""Generate a constrained colour family from one of the C1–C10 references.

This is the only sanctioned way for an agent to create a new family.  It
rotates the reference anchors within ±30°, swaps in a vetted categorical base,
then validates contrast/separation/grayscale before writing.
"""
from __future__ import annotations

import argparse
import colorsys
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from color_family_lib import get_family, load_families  # noqa: E402
from check_color_families import BAD_CMAPS, check_family, contrast  # noqa: E402

OUT = ROOT / "grammar" / "color_families" / "generated"
BASES = {
    "okabe": ["#0072B2", "#D55E00", "#009E73", "#CC79A7",
              "#E69F00", "#56B4E9", "#F0E442", "#000000"],
    "tableau": ["#1F77B4", "#FF7F0E", "#2CA02C", "#D62728",
                "#9467BD", "#8C564B", "#E377C2", "#7F7F7F"],
    "dark2": ["#1B9E77", "#D95F02", "#7570B3", "#E7298A",
              "#66A61E", "#E6AB02", "#A6761D", "#666666"],
    "set2": ["#66C2A5", "#FC8D62", "#8DA0CB", "#E78AC3",
             "#A6D854", "#FFD92F", "#E5C494", "#B3B3B3"],
    "brewer": ["#E41A1C", "#377EB8", "#4DAF4A", "#984EA3",
               "#FF7F00", "#FFFF33", "#A65628", "#F781BF"],
}
GOOD_CMAPS = {"viridis", "cividis", "inferno", "plasma", "magma",
              "YlOrRd", "YlGnBu", "Blues", "Reds", "Greens", "PuBu",
              "PuBuGn", "OrRd", "BuGn", "BuPu"}


def _rotate(hex_color: str, degrees: float) -> str:
    r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    h = (h + degrees / 360.0) % 1.0
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return "#" + "".join(f"{round(c * 255):02X}" for c in (r, g, b))


def _dedupe(colors: list[str], length: int = 8) -> list[str]:
    seen, out = set(), []
    for color in colors:
        key = color.upper()
        if key not in seen:
            seen.add(key)
            out.append(color)
        if len(out) >= length:
            break
    while len(out) < length:
        out.append(colors[len(out) % len(colors)])
    return out[:length]


def _slug(text: str) -> str:
    value = re.sub(r"[^0-9A-Za-z]+", "_", text).strip("_")
    return value or "family"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", required=True,
                    help="seed family; its anchors must pass 3:1 (C1–C6, C8)")
    ap.add_argument("--id", required=True, help="new id, e.g. C11")
    ap.add_argument("--label", required=True)
    ap.add_argument("--rotation", type=float, default=0.0,
                    help="anchor hue rotation in degrees, -30..30")
    ap.add_argument("--categorical-base", default="okabe", choices=sorted(BASES))
    ap.add_argument("--sequential", help="override seed sequential")
    ap.add_argument("--diverging", help="override seed diverging")
    ap.add_argument("--surface", help="override seed surface")
    ap.add_argument("--paper-id", default="")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)

    if abs(args.rotation) > 30:
        raise SystemExit("rotation must be within ±30°")
    if not re.fullmatch(r"C[0-9]+", args.id):
        raise SystemExit("id must look like C6, C7, ...")
    existing = load_families().get(args.id)
    if existing:
        if existing.get("role") == "reference":
            raise SystemExit(f"{args.id} is a reference family; choose a new id")
        if not args.force:
            raise SystemExit(f"{args.id} already exists; use --force")
    seed = get_family(args.seed)
    sequential = args.sequential or seed["sequential"]
    diverging = args.diverging or seed["diverging"]
    surface = args.surface or seed["surface"]
    if sequential in BAD_CMAPS or sequential not in GOOD_CMAPS:
        raise SystemExit(f"sequential {sequential!r} is not in the vetted set")
    if diverging not in {"RdBu_r", "RdYlBu_r", "coolwarm", "Spectral_r",
                         "PuOr_r", "RdYlGn_r", "seismic"}:
        raise SystemExit(f"diverging {diverging!r} is not in the vetted set")
    anchors = [_rotate(color, args.rotation) for color in seed["anchor_pair"]]
    fill_anchors = [_rotate(color, args.rotation) for color in seed["anchor_pair_fill"]]
    base = BASES[args.categorical_base]
    line_base = [color for color in base if contrast(color) >= 3.0]
    line = _dedupe(anchors + line_base + ["#0F766E", "#6D28D9", "#475569", "#B45309"], 8)
    fill = _dedupe(fill_anchors + base, 8)
    data = {
        "schema_version": 1,
        "id": args.id,
        "label": args.label,
        "role": "generated",
        "description": f"从 {args.seed} 旋转 {args.rotation:+.0f}° 生成的受控家族。",
        "source": f"generate_color_family.py seed={args.seed}",
        "anchor_pair": anchors,
        "anchor_pair_fill": fill_anchors,
        "categorical_line": line,
        "categorical_fill": fill,
        "bar_series": fill[:6],
        "semantic": dict(seed["semantic"]),
        "sequential": sequential,
        "diverging": diverging,
        "surface": surface,
        "provenance": {
            "seed": args.seed,
            "rotation_deg": args.rotation,
            "categorical_base": args.categorical_base,
            "paper_id": args.paper_id,
        },
        "notes": [
            "生成后必须过 check_color_families.py；不允许手改生成结果。",
            "连续量仍按物理量取 cmap；本家族只改分类/序列色。",
        ],
    }
    issues, warnings = check_family(data)
    if issues:
        for issue in issues:
            print("FAIL", issue)
        print("refused: generated family does not pass validation")
        return 1
    for warning in warnings:
        print("WARN", warning)
    OUT.mkdir(parents=True, exist_ok=True)
    if existing and existing.get("role") == "generated":
        for old in OUT.glob("*.json"):
            try:
                old_data = json.loads(old.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if old_data.get("id") == args.id:
                old.unlink()
    path = OUT / f"{args.id}_{_slug(args.label)}.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    print("wrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
