# -*- coding: utf-8 -*-
"""Materialize a colour family into a figure.py STYLE block.

The default writes a copy; --in-place edits the library figure.  The generated
block contains literal values, so the delivered figure stays self-contained and
does not import the colour-family JSON at runtime.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "figures" / "data"
sys.path.insert(0, str(ROOT / "tools"))
from color_family_lib import get_profile, resolve  # noqa: E402

BEGIN = "# BEGIN color-family (generated)"
END = "# END color-family (generated)"
SKILL_LINE = "SKILL = Path(__file__).resolve().parents[3]"


def _figure_dir(token: str) -> Path:
    token = token.strip().strip('"')
    path = Path(token)
    if path.is_dir():
        return path.resolve()
    if token.upper().startswith("D") and token[1:].isdigit():
        for manifest in DATA.glob("*/manifest.json"):
            data = json.loads(manifest.read_text(encoding="utf-8"))
            if data.get("index") == token.upper():
                return manifest.parent
    candidate = DATA / token
    if candidate.is_dir():
        return candidate
    raise SystemExit(f"figure not found: {token}")


def _find_style(tree: ast.AST):
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "STYLE"
                for target in node.targets):
            return node
    return None


def _literal_style(source: str):
    tree = ast.parse(source)
    node = _find_style(tree)
    if node is None:
        raise ValueError("STYLE assignment not found")
    return ast.literal_eval(node.value), node.end_lineno


def _import_style(figure_py: Path):
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    module_name = f"_color_style_{figure_py.parent.name}_{abs(hash(str(figure_py)))}"
    spec = importlib.util.spec_from_file_location(module_name, figure_py)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    style = getattr(module, "STYLE", None)
    if not isinstance(style, dict):
        raise ValueError("module has no STYLE dict")
    return style


def _style_and_end(source: str, figure_py: Path):
    try:
        return _literal_style(source)
    except (ValueError, SyntaxError):
        style = _import_style(figure_py)
        # Re-parse only to find the assignment end line.
        tree = ast.parse(source)
        node = _find_style(tree)
        return style, (node.end_lineno if node else 1)


def _remove_generated(lines: list[str]) -> list[str]:
    out = []
    skipping = False
    for line in lines:
        if line.strip().startswith(BEGIN):
            skipping = True
            continue
        if skipping:
            if line.strip().startswith(END):
                skipping = False
            continue
        out.append(line)
    return out


def _assignment(path: str, value) -> str:
    lhs = "STYLE" + "".join(f"[{json.dumps(part)}]" for part in path.split("."))
    return f"{lhs} = {json.dumps(value, ensure_ascii=False)}"


def _fix_skill_path(source: str, target: Path) -> str:
    if target.resolve().is_relative_to(DATA.resolve()):
        return source
    absolute = json.dumps(str(ROOT), ensure_ascii=False)
    return source.replace(SKILL_LINE, f"SKILL = Path({absolute})")


def _render(target: Path) -> int:
    figure_py = target / "figure.py"
    proc = subprocess.run([sys.executable, str(figure_py)], cwd=target,
                          capture_output=True, text=True)
    if proc.returncode != 0:
        print(proc.stdout)
        print(proc.stderr, file=sys.stderr)
        return proc.returncode
    return 0


def materialize(source_dir: Path, family: str, out_dir: Path,
                render: bool = True, force: bool = False) -> int:
    index = _index_of(source_dir)
    profile = get_profile(index)
    style, end_line = _style_and_end(
        (source_dir / "figure.py").read_text(encoding="utf-8"),
        source_dir / "figure.py")
    updates, warnings = resolve(index, family, style)
    for warning in warnings:
        print("WARN", warning)
    if (profile.get("scope") in {"category", "series"}
            and family != "C1" and not updates):
        print(f"ERROR {index}: family {family} matched no STYLE paths; "
              "check color_bindings.json before rendering")
        return 1

    if out_dir.resolve() != source_dir.resolve():
        if out_dir.exists():
            if not force:
                print(f"ERROR {out_dir} exists; pass --force to replace it")
                return 1
            shutil.rmtree(out_dir)
        shutil.copytree(source_dir, out_dir,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    text = (out_dir / "figure.py").read_text(encoding="utf-8")
    lines = _remove_generated(text.splitlines())
    if updates:
        block = [BEGIN + f": {family}"]
        block += [_assignment(path, value) for path, value in sorted(updates.items())]
        block.append(END)
        tree = ast.parse("\n".join(lines))
        node = _find_style(tree)
        insert_at = node.end_lineno if node else 1
        lines = lines[:insert_at] + block + lines[insert_at:]
    text = "\n".join(lines) + "\n"
    text = _fix_skill_path(text, out_dir)
    (out_dir / "figure.py").write_text(text, encoding="utf-8")

    manifest_path = out_dir / "manifest.json"
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        digest_payload = json.dumps(
            {"family": family, "updates": updates},
            ensure_ascii=False, sort_keys=True)
        manifest["color_family"] = family
        manifest["color_scope"] = profile.get("scope")
        manifest["color_digest"] = hashlib.sha256(
            digest_payload.encode("utf-8")).hexdigest()[:16]
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")

    print(f"{source_dir.name} -> {out_dir} family={family} "
          f"updates={len(updates)} scope={profile.get('scope')}")
    if render:
        return _render(out_dir)
    return 0


def _index_of(folder: Path) -> str:
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    return manifest.get("index", folder.name)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("figure", help="D index, folder path, or folder name")
    ap.add_argument("--family", required=True, help="C1..C10 or generated id")
    ap.add_argument("--out", help="output folder; default assets/color_variants/<index>/<family>")
    ap.add_argument("--in-place", action="store_true",
                    help="edit the library figure in place (dangerous)")
    ap.add_argument("--force", action="store_true",
                    help="replace an existing --out directory")
    ap.add_argument("--no-render", action="store_true")
    args = ap.parse_args(argv)

    source = _figure_dir(args.figure)
    index = _index_of(source)
    if args.in_place:
        out = source
    elif args.out:
        out = Path(args.out)
    else:
        out = ROOT / "assets" / "color_variants" / index / args.family
    return materialize(source, args.family, out, render=not args.no_render,
                       force=args.force)


if __name__ == "__main__":
    raise SystemExit(main())
