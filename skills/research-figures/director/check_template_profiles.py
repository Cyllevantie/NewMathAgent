#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Check that ``config/template_profiles.json`` is fresh and complete.

The profile file is generated from the atlas, the adaptation registry and the
draw implementations.  A hand edit or an upstream change that was not
regenerated must fail here: the synthesizer may trust the profiles, so a stale
dictionary would silently plan against the wrong slot contract.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import build_template_profiles as B  # noqa: E402

STATUSES = {"recipe", "bind", "needs_model", "geometry", "figure_only"}
WAVES = {"mvp", "category", "later", "p4", "excluded"}
BINDINGS = {"recipe", "data", "single", "positional", "none"}
ROLES = {
    "position", "value", "series", "group", "matrix", "matrix_axis", "label",
    "panel", "network", "model", "geometry", "scalar", "option", "bundle",
    "points", "vector", "trajectory", "event", "boundary", "encoding",
    "identifier", "interval", "other",
}
KINDS = {"array", "collection", "matrix", "scalar", "text", "object", "flag"}


def _load(path: Path) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _diff(expected: dict, actual: dict) -> list[str]:
    exp = expected.get("profiles") or {}
    got = actual.get("profiles") or {}
    out = []
    missing = sorted(set(exp) - set(got))
    extra = sorted(set(got) - set(exp))
    if missing:
        out.append("缺少画像: " + ",".join(missing[:8]))
    if extra:
        out.append("多出画像: " + ",".join(extra[:8]))
    changed = [atlas for atlas in sorted(set(exp) & set(got))
               if exp[atlas] != got[atlas]]
    if changed:
        out.append("画像过期: " + ",".join(changed[:8])
                   + (f" 等 {len(changed)} 个" if len(changed) > 8 else ""))
    if expected.get("excluded_figure_only") != actual.get("excluded_figure_only"):
        out.append("excluded_figure_only 与 atlas 不一致")
    if expected.get("summary") != actual.get("summary"):
        out.append("summary 与重新生成的结果不一致")
    return out


def _check_profile(atlas: str, profile: dict) -> list[str]:
    issues = []
    where = f"{atlas}: "
    if not isinstance(profile, dict):
        return [where + "画像不是对象"]
    if str(profile.get("atlas") or "") != atlas:
        issues.append(where + "atlas 字段与键不一致")
    if profile.get("medium") not in ("panel", "subfigure"):
        issues.append(where + f"medium={profile.get('medium')!r}")
    if not profile.get("family"):
        issues.append(where + "缺 family")
    if not str(profile.get("purpose") or "").strip():
        issues.append(where + "缺 purpose")
    slots = profile.get("slots")
    if not isinstance(slots, dict):
        issues.append(where + "缺 slots")
        slots = {}
    core = slots.get("core") if isinstance(slots.get("core"), list) else []
    optional = slots.get("optional") if isinstance(slots.get("optional"), list) else []
    seen = set()
    for slot in core + optional:
        if not isinstance(slot, dict):
            issues.append(where + "槽位不是对象")
            continue
        name = str(slot.get("name") or "")
        if not name:
            issues.append(where + "槽位缺 name")
            continue
        if slot in core and name in seen:
            issues.append(where + f"核心槽位重复 {name}")
        seen.add(name)
        if slot.get("role") not in ROLES:
            issues.append(where + f"{name}: role={slot.get('role')!r}")
        if slot.get("kind") not in KINDS:
            issues.append(where + f"{name}: kind={slot.get('kind')!r}")
        if not slot.get("source"):
            issues.append(where + f"{name}: 缺 source")
    adaptation = profile.get("adaptation") or {}
    if adaptation.get("status") not in STATUSES:
        issues.append(where + f"status={adaptation.get('status')!r}")
    binding = profile.get("binding") or {}
    if binding.get("kind") not in BINDINGS:
        issues.append(where + f"binding={binding.get('kind')!r}")
    synthesis = profile.get("synthesis") or {}
    if synthesis.get("wave") not in WAVES:
        issues.append(where + f"wave={synthesis.get('wave')!r}")
    if not isinstance(synthesis.get("eligible"), bool):
        issues.append(where + "synthesis.eligible 不是布尔值")
    if not str(synthesis.get("reason") or "").strip():
        issues.append(where + "synthesis 缺 reason")
    if synthesis.get("eligible"):
        if synthesis.get("wave") not in {"mvp", "category"}:
            issues.append(where + "eligible 但不在 mvp/category 波次")
        if adaptation.get("status") not in ("bind", "recipe"):
            issues.append(where + "eligible 但 status 不可直接/配方适配")
        if not core:
            issues.append(where + "eligible 但没有核心槽位")
    if not isinstance(profile.get("tags"), dict):
        issues.append(where + "tags 不是对象")
    if not isinstance(profile.get("options"), list):
        issues.append(where + "options 不是列表")
    if not isinstance(profile.get("bundle_keys"), list):
        issues.append(where + "bundle_keys 不是列表")
    return issues


def check(root: str | Path = ".") -> dict:
    root = Path(root)
    expected = B.build(root)
    actual = _load(root / B.OUT_REL)
    issues: list[str] = []
    advisories: list[str] = []

    if not actual:
        issues.append(f"{B.OUT_REL} 缺失或不是 JSON 对象")
        profiles = {}
    else:
        if actual.get("schema_version") != B.PROFILE_VERSION:
            issues.append(f"schema_version={actual.get('schema_version')!r}")
        profiles = actual.get("profiles") if isinstance(
            actual.get("profiles"), dict) else {}
        if len(profiles) != 134:
            issues.append(f"画像数 {len(profiles)} != 134")
        if set(profiles) != set(expected.get("profiles") or {}):
            issues.append("画像集合与 atlas 的 panel/subfigure 集合不一致")
        diffs = _diff(expected, actual)
        issues.extend("配置过期：" + line for line in diffs)
        for atlas, profile in sorted(profiles.items()):
            issues.extend(_check_profile(atlas, profile))
        if actual.get("summary") != expected.get("summary"):
            # _diff already reports it; keep the structural checks above the
            # actionable detail and do not duplicate the same line.
            pass

    if actual:
        for atlas, profile in sorted(profiles.items()):
            for gap in profile.get("gaps") or []:
                advisories.append(f"{atlas}: {gap}")
        eligible = sum(1 for profile in profiles.values()
                       if (profile.get("synthesis") or {}).get("eligible"))
        counts = {
            "templates": len(profiles),
            "eligible": eligible,
            "families": expected.get("summary", {}).get("families", {}),
            "waves": expected.get("summary", {}).get("waves", {}),
            "statuses": expected.get("summary", {}).get("statuses", {}),
            "gaps": {key: len(value) for key, value in
                     (expected.get("summary", {}).get("gaps") or {}).items()},
        }
    else:
        counts = {"templates": 0, "eligible": 0}

    return {
        "checker": "template_profiles",
        "issues": issues,
        "advisories": advisories,
        "counts": counts,
        "issue_count": len(issues),
        "ok": not issues,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=".")
    ap.add_argument("--claims", help="ignored; gate passes a common CLI")
    ap.add_argument("--map", dest="map_path", help="ignored; gate passes a common CLI")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    root = Path(args.root)
    # The gate has one CLI for every checker and does not pass --root.  The
    # claims path is under <project>/reports, so it still names the workspace.
    if args.root == ".":
        anchor = args.claims or args.map_path
        if anchor:
            p = Path(anchor).resolve()
            if p.parent.name.lower() in {"reports", "figures"}:
                root = p.parent.parent
            elif p.parent.parent.name.lower() in {"reports", "figures"}:
                root = p.parent.parent.parent
            else:
                for parent in p.parents:
                    if (parent / "config/template_profiles.json").is_file() or (parent / "reports").is_dir():
                        root = parent
                        break
    result = check(root)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    elif not args.quiet:
        print(text)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
