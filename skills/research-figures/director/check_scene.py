# -*- coding: utf-8 -*-
"""Validate a Scene JSON before it reaches a figure: compile, derive, audit.

The compiler resolves relations (farthest pair, coverage circle, boolean
regions) and returns the derived numbers; the design audit reports layout
defects.  A non-zero exit means at least one hard issue.

Usage:
    python skills/research-figures/director/check_scene.py \
        --scene figures/scenes/foo.json --width-mm 80
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from geom_design import audit_spec  # noqa: E402
from scene_compiler import compile_scene  # noqa: E402


def check(scene: dict, *, width_mm: float | None = None) -> dict:
    """Compile one scene and return derived relations plus design issues."""
    spec = compile_scene(scene, width_mm=width_mm)
    issues = audit_spec(spec, width_mm=width_mm)
    return {
        "derived": spec.get("_derived") or {},
        "issues": issues,
        "design_ok": not any(issue.get("severity") == "hard"
                             for issue in issues),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", required=True)
    parser.add_argument("--width-mm", type=float, default=None)
    args = parser.parse_args(argv)
    scene = json.loads(Path(args.scene).read_text(encoding="utf-8-sig"))
    result = check(scene, width_mm=args.width_mm)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["design_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
