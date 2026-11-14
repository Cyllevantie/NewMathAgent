# -*- coding: utf-8 -*-
"""Classify the 122 atlas templates for the director.

panel      : draw(ax, data) -> can sit in one Axes cell
subfigure  : draw(fig, data) -> can be embedded with Figure.add_subfigure
figure     : draw(fig, ...) with a bespoke signature -> standalone only
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

# pre-existing draw(fig) templates whose signature is not data-dict based
FIGURE_ONLY = {"D30", "D50", "D32", "D61", "D80", "D33", "D81", "D79"}


def _panel_dict(tree):
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name) and target.id == "PANEL":
                try:
                    return ast.literal_eval(node.value)
                except Exception:
                    return {}
    return {}


def build(atlas_root: str | Path) -> dict:
    root = Path(atlas_root)
    out = {}
    for p in sorted((root / "figures" / "data").glob("*/figure.py")):
        tree = ast.parse(p.read_text(encoding="utf-8"))
        funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
        manifest = json.loads((p.parent / "manifest.json").read_text(encoding="utf-8"))
        panel = _panel_dict(tree)
        axes = panel.get("axes")
        if not axes and "draw" in funcs:
            args = [a.arg for a in funcs["draw"].args.args]
            axes = {"ax": "ax", "axes": "ax", "fig": "fig", "figure": "fig"}.get(
                args[0] if args else "", "unknown")
        index = manifest.get("index", "")
        if axes == "ax":
            medium = "panel"
        elif axes == "fig" and index not in FIGURE_ONLY:
            medium = "subfigure"
        else:
            medium = "figure"
        out[p.parent.name] = {
            "index": index,
            "name": manifest.get("name"),
            "axes": axes,
            "projection": panel.get("projection") if panel.get("projection") not in ("none", "None") else None,
            "medium": medium,
            "figure_level": "candidate",
            "role": panel.get("role") or "",
            "required_margins_mm": (
                {"left": 12, "right": 6, "bottom": 10, "top": 6}
                if medium == "panel" else {"left": 0, "right": 0, "bottom": 0, "top": 0}
            ),
        }
    return out


def write(atlas_root: str | Path, out_path: str | Path | None = None) -> dict:
    data = build(atlas_root)
    target = Path(out_path) if out_path else Path(atlas_root) / "panel_registry.json"
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return data


if __name__ == "__main__":
    import sys
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    data = write(root)
    from collections import Counter
    print(Counter(v["medium"] for v in data.values()), "total", len(data))
