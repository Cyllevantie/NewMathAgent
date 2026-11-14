# -*- coding: utf-8 -*-
"""Compose a self-contained figure folder from a blueprint + view + parameters."""
from __future__ import annotations

import argparse
import json
import pprint
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "figures" / "data"
BLUEPRINTS = ROOT / "grammar" / "blueprints"


def _load_blueprints() -> dict:
    out = {}
    for path in BLUEPRINTS.glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        out[data["id"]] = data
    return out


def _manifest_map() -> tuple[dict, dict]:
    by_index, by_folder = {}, {}
    for path in DATA.glob("*/manifest.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        by_index[data.get("index")] = (path.parent, data)
        by_folder[path.parent.name] = (path.parent, data)
    return by_index, by_folder


def _resolve_reference(spec: dict, blueprint: dict, by_index: dict,
                       by_folder: dict) -> Path:
    ref = spec.get("reference")
    if ref:
        if ref in by_index:
            return by_index[ref][0]
        if ref in by_folder:
            return by_folder[ref][0]
        raise SystemExit(f"reference not found: {ref}")
    view = next((item for item in blueprint.get("views", [])
                 if item.get("id") == spec["view"]), None)
    if not view or not view.get("examples"):
        raise SystemExit(
            f"blueprint {blueprint['id']} view {spec['view']} has no example")
    example = view["examples"][0]
    if example not in by_index:
        raise SystemExit(f"example index not found: {example}")
    return by_index[example][0]


def _replace_assignment(text: str, name: str, value: str) -> str:
    pattern = re.compile(rf'^{name}\s*=\s*".*"$', re.M)
    if not pattern.search(text):
        raise SystemExit(f"figure.py has no {name} assignment")
    return pattern.sub(f'{name} = "{value}"', text, count=1)


def _inject_demo(text: str, update: dict) -> str:
    if not update:
        return text
    block = ("STYLE[\"demo\"].update("
             + pprint.pformat(update, width=88, sort_dicts=False) + ")\n\n")
    marker = "\ndef configure()"
    if marker not in text:
        raise SystemExit("figure.py has no configure() marker")
    return text.replace(marker, "\n" + block + marker[1:], 1)


def _write_manifest(ref_manifest: dict, spec: dict, blueprint: dict,
                    view: dict) -> dict:
    manifest = dict(ref_manifest)
    manifest["index"] = spec["index"]
    manifest["name"] = spec["name"]
    manifest["id"] = spec["id"]
    manifest["kind"] = "figure"
    manifest["description"] = spec.get(
        "description", f"{spec['name']}：由 {blueprint['name']} 蓝图生成。")
    manifest["when"] = spec.get("when", manifest.get("when", ""))
    manifest["avoid"] = spec.get("avoid", manifest.get("avoid", ""))
    manifest["demo_function"] = "draw"
    manifest["example"] = "example.png"
    manifest["style_in"] = "figure.py"
    manifest["composition"] = "atomic"
    manifest["drawing_mode"] = spec.get(
        "drawing_mode", view.get("drawing_mode", []))
    manifest["view"] = (spec.get("view_name") or view.get("view")
                        or spec["view"])
    manifest["primitives"] = spec.get(
        "primitives", blueprint.get("primitives", []))
    manifest["style_pack"] = spec.get(
        "style_pack", view.get("style_pack", "mechanism_line"))
    for key in ("requires", "implemented"):
        manifest.pop(key, None)
    return manifest


def _write_readme(folder: Path, spec: dict, blueprint: dict,
                  view: dict) -> None:
    params = spec.get("params", {})
    labels = spec.get("labels", {})
    lines = [f"# {spec['name']}", "",
             spec.get("description", f"{blueprint['name']} / {view['id']}。"),
             "", "## 数据", ""]
    for key, value in params.items():
        lines.append(f"- `{key}`：{value}")
    if labels:
        lines.append("")
        lines.append("## 标签")
        lines.append("")
        for key, value in labels.items():
            lines.append(f"- `{key}`：{value}")
    lines += ["", "## 样式", "",
              f"`{view.get('style_pack', 'mechanism_line')}`；"
              "颜色/线宽/字号在 `figure.py` 的 `STYLE` 里。",
              "", "## 运行", "", "`python figure.py` → `example.png`", ""]
    (folder / "README.md").write_text("\n".join(lines), encoding="utf-8")


def compose(spec_path: Path, out_dir: Path, force: bool) -> Path:
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    blueprints = _load_blueprints()
    if spec["blueprint"] not in blueprints:
        raise SystemExit(f"unknown blueprint: {spec['blueprint']}")
    blueprint = blueprints[spec["blueprint"]]
    view = next((item for item in blueprint.get("views", [])
                 if item.get("id") == spec["view"]), None)
    if not view:
        raise SystemExit(
            f"blueprint {spec['blueprint']} has no view {spec['view']}")
    by_index, by_folder = _manifest_map()
    reference = _resolve_reference(spec, blueprint, by_index, by_folder)
    target = out_dir / spec.get("folder", spec["name"])
    # 目标已存在时拒绝覆盖，避免误删图库条目。
    if target.exists() and not force:
        raise SystemExit(f"target exists: {target} (use --force)")
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)

    source = (reference / "figure.py").read_text(encoding="utf-8")
    source = _replace_assignment(source, "INDEX", spec["index"])
    source = _replace_assignment(source, "NAME", spec["name"])
    update = {}
    update.update(spec.get("params", {}))
    update.update(spec.get("labels", {}))
    # 参数写进 STYLE["demo"]；参考图的 demo_data() 会读它。
    source = _inject_demo(source, update)
    # 输出在 skill 树外时改成绝对路径；树内保持可搬迁的相对路径。
    if not target.resolve().is_relative_to((DATA.resolve())):
        source = source.replace(
            "SKILL = Path(__file__).resolve().parents[3]",
            f'SKILL = Path(r"{ROOT.as_posix()}")', 1)
    (target / "figure.py").write_text(source, encoding="utf-8")

    ref_manifest = json.loads(
        (reference / "manifest.json").read_text(encoding="utf-8"))
    manifest = _write_manifest(ref_manifest, spec, blueprint, view)
    (target / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    _write_readme(target, spec, blueprint, view)

    # 生成后立即运行，失败直接抛出。
    subprocess.run([sys.executable, str(target / "figure.py")],
                   check=True, cwd=target)
    print(f"composed {target}")
    return target


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--spec", type=Path)
    ap.add_argument("--out-dir", type=Path, default=DATA)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--list-blueprints", action="store_true")
    args = ap.parse_args(argv)
    if args.list_blueprints:
        for bid, data in sorted(_load_blueprints().items()):
            views = ", ".join(item["id"] for item in data.get("views", []))
            print(f"{bid:18} {data['name']}  views: {views}")
        return 0
    if not args.spec:
        ap.error("give --spec or --list-blueprints")
    compose(args.spec, args.out_dir, args.force)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
