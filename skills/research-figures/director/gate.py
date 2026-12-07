# -*- coding: utf-8 -*-
"""One callable gate for 8Figure-gate / server wiring.

Keep this module free of web imports: the production server can import or
subprocess it from the skill path.

Contract: a workspace with neither ``reports/CLAIMS.json`` nor
``reports/figure_map.json`` is a legacy workspace and the gate is skipped.
If either exists, both are required — a half-written map must not pass.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECKERS = ("check_claim_quality", "check_figure_map",
            "check_panel_roles", "check_evidence_registry",
            "check_figure_diversity", "check_adaptation_coverage",
            "check_template_profiles", "check_visual_quality",
            "check_synthesis_ir", "check_synthesis_pool",
            "check_synthesis_budget", "check_synthesis_print",
            "check_synthesis_registry")
CLAIM_NAMES = ("CLAIMS.json", "claims.json")
MAP_NAMES = ("figure_map.json", "FIGURE_MAP.json")


def _find(project_root: Path, names: tuple[str, ...]) -> Path | None:
    """`reports/<name>` first, then the same names under sorted `reports/*/`."""
    reports = project_root / "reports"
    bases = [reports]
    if reports.is_dir():
        bases.extend(sorted(p for p in reports.glob("*") if p.is_dir()))
    for base in bases:
        for name in names:
            path = base / name
            if path.is_file():
                return path
    return None


def _read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _issue_lines(payload: dict) -> list[str]:
    """Flatten a checker's issue objects into actionable one-liners."""
    lines = []
    for issue in payload.get("issues") or []:
        if not isinstance(issue, dict):
            lines.append(str(issue))
            continue
        where = str(issue.get("where") or "").strip()
        message = str(issue.get("message") or issue.get("code") or "").strip()
        code = str(issue.get("code") or "").strip()
        head = f"{where}: " if where else ""
        tail = f" [{code}]" if code and code not in message else ""
        lines.append(f"{head}{message}{tail}".strip())
    return lines


def issues(project_root: str | Path) -> list[str]:
    """Return hard issues from director checkers + spec ownership."""
    root = Path(project_root)
    claims = _find(root, CLAIM_NAMES)
    figure_map = _find(root, MAP_NAMES)
    if claims is None and figure_map is None:
        return []
    out: list[str] = []
    if claims is None:
        out.append("CLAIMS.json 缺失：④ 必须先写 reports/CLAIMS.json；⑦ 只读它并分组出图")
    if figure_map is None:
        out.append("figure_map.json 缺失：⑦ 必须先写 reports/figure_map.json 再生成 spec")
    if out:
        return out

    panel_plan = _find(root, ("panel_plan.json",))
    visual_review = _find(root, ("VISUAL_REVIEW.md",))

    with tempfile.TemporaryDirectory(prefix="director_gate_") as tmp:
        for checker in CHECKERS:
            out_json = Path(tmp) / f"{checker}.json"
            try:
                proc = subprocess.run(
                    [sys.executable, str(HERE / f"{checker}.py"),
                     "--claims", str(claims), "--map", str(figure_map),
                     "--out", str(out_json), "--quiet"],
                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                    timeout=120,
                )
            except Exception as exc:      # noqa: BLE001 - one checker must not hide the rest
                out.append(f"{checker}: {type(exc).__name__}: {exc}")
                continue
            payload = _read_json(out_json) if out_json.is_file() else {}
            if not payload:
                out.append(f"{checker}: rc={proc.returncode} "
                           f"{(proc.stdout or proc.stderr).strip()[-400:]}")
                continue
            for line in _issue_lines(payload):
                out.append(f"{checker}: {line}")

        applicability = root / "config" / "atlas_applicability.json"
        if applicability.is_file():
            try:
                from check_atlas_applicability import check as applicability_check
            except ModuleNotFoundError:
                from director.check_atlas_applicability import check as applicability_check
            try:
                app = applicability_check(root)
            except Exception as exc:  # noqa: BLE001 - gate must still report
                app = {"ok": False,
                       "issues": [f"{type(exc).__name__}: {exc}"]}
            if not app.get("ok"):
                for line in app.get("issues") or []:
                    out.append(f"check_atlas_applicability: {line}")

        taxonomy = root / "skills" / "research-figures" / "atlas" / "taxonomy.json"
        if taxonomy.is_file():
            try:
                from check_atlas_reachability import check as reachability_check
            except ModuleNotFoundError:
                from director.check_atlas_reachability import check as reachability_check
            try:
                reach = reachability_check(root)
            except Exception as exc:      # noqa: BLE001 - gate must still report
                reach = {"ok": False, "gaps": [],
                         "error": f"{type(exc).__name__}: {exc}"}
            if not reach.get("ok"):
                for gap in reach.get("gaps") or []:
                    out.append(f"check_atlas_reachability: {gap['atlas']} "
                               f"{gap.get('name')} ({gap.get('medium')}) 不可绑定")
                if not reach.get("gaps"):
                    out.append("check_atlas_reachability: "
                               + str(reach.get("error") or "auto + wrapper != 模板总数"))

        if panel_plan is None:
            out.append("panel_plan.json 缺失：⑦ 必须先写 reports/panel_plan.json")
        else:
            out_json = Path(tmp) / "check_panel_plan.json"
            try:
                proc = subprocess.run(
                    [sys.executable, str(HERE / "check_panel_plan.py"),
                     "--map", str(figure_map), "--plan", str(panel_plan),
                     "--out", str(out_json)],
                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                    timeout=120,
                )
            except Exception as exc:      # noqa: BLE001
                out.append(f"check_panel_plan: {type(exc).__name__}: {exc}")
            else:
                payload = _read_json(out_json) if out_json.is_file() else {}
                if not payload:
                    out.append(f"check_panel_plan: rc={proc.returncode} "
                               f"{(proc.stdout or proc.stderr).strip()[-400:]}")
                else:
                    for line in _issue_lines(payload):
                        out.append(f"check_panel_plan: {line}")

        if visual_review is None:
            out.append("VISUAL_REVIEW.md 缺失：⑦ 必须先写 reports/VISUAL_REVIEW.md")
        else:
            out_json = Path(tmp) / "check_visual_review.json"
            try:
                proc = subprocess.run(
                    [sys.executable, str(HERE / "check_visual_review.py"),
                     "--map", str(figure_map), "--review", str(visual_review),
                     *(["--plan", str(panel_plan)] if panel_plan else []),
                     "--out", str(out_json)],
                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                    timeout=120,
                )
            except Exception as exc:      # noqa: BLE001
                out.append(f"check_visual_review: {type(exc).__name__}: {exc}")
            else:
                payload = _read_json(out_json) if out_json.is_file() else {}
                if not payload:
                    out.append(f"check_visual_review: rc={proc.returncode} "
                               f"{(proc.stdout or proc.stderr).strip()[-400:]}")
                else:
                    for line in _issue_lines(payload):
                        out.append(f"check_visual_review: {line}")

        # Static check: the old-recipe -> atlas D table must cover every
        # recipe/alias.  Skip on an older skill copy without the table.
        atlas_map = HERE.parent / "data-figures" / "assets" / "recipe_atlas_map.json"
        if atlas_map.is_file():
            out_json = Path(tmp) / "check_recipe_atlas.json"
            try:
                subprocess.run(
                    [sys.executable,
                     str(HERE.parent / "data-figures" / "scripts" / "check_recipe_atlas.py"),
                     "--root", str(HERE.parent), "--json", "--out", str(out_json)],
                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                    timeout=120,
                )
            except Exception as exc:      # noqa: BLE001
                out.append(f"check_recipe_atlas: {type(exc).__name__}: {exc}")
            else:
                payload = _read_json(out_json) if out_json.is_file() else {}
                if not payload:
                    out.append("check_recipe_atlas: 没有输出，映射表检查未运行")
                else:
                    for line in _issue_lines(payload):
                        out.append(f"check_recipe_atlas: {line}")

    spec_dir = root / "figures" / "spec"
    if spec_dir.is_dir():
        mapped = {str(f.get("figure_id")) for f in
                  _read_json(figure_map).get("figures", [])
                  if isinstance(f, dict) and f.get("figure_id") is not None}
        stale = sorted(p.stem for p in spec_dir.glob("*.json") if p.stem not in mapped)
        if stale:
            out.append(f"spec without figure_map owner: {stale}")
    design_dir = root / "figures" / "design"
    if design_dir.is_dir() and any(design_dir.glob("*.json")):
        try:
            from render_figure import stale_figure_designs
        except ModuleNotFoundError:
            from director.render_figure import stale_figure_designs
        stale_designs = stale_figure_designs(root, map_path=figure_map, plan_path=panel_plan)
        for fid in stale_designs:
            out.append(f"figure_design stale: {fid}（figures/design/{fid}.json 与当前 figure_map/panel_plan 不一致，请重渲该图）")
    from lib.visualization.explanation import coverage
    for figure in _read_json(figure_map).get("figures", []):
        if isinstance(figure, dict) and "explanation" in figure:
            result = coverage(figure, root)
            if result["status"] not in {"PASS", "NOT_APPLICABLE"}:
                out.extend(f"explanation {figure.get('figure_id')}: {message}"
                           for message in result["issues"])
    return out


def panel_aspect_advisories(project_root: str | Path) -> dict:
    """Return soft aspect advisories from ``check_panel_aspect`` (never raises)."""
    root = Path(project_root)
    figure_map = _find(root, MAP_NAMES)
    panel_plan = _find(root, ("panel_plan.json",))
    if figure_map is None or panel_plan is None:
        return {"status": "NOT_APPLICABLE", "advisories": []}
    try:
        try:
            import check_panel_aspect
        except ModuleNotFoundError:
            from director import check_panel_aspect
        tax_root = root if (root / "skills" / "research-figures" / "atlas" / "taxonomy.json").is_file() else HERE.parents[2]
        family_of = check_panel_aspect._taxonomy(tax_root)
        res = check_panel_aspect.check(_read_json(figure_map), _read_json(panel_plan), family_of)
        return {"status": "OK", "advisories": list(res.get("advisories") or []),
                "counts": res.get("counts") or {}}
    except Exception as exc:  # noqa: BLE001
        return {"status": "ERROR", "advisories": [], "error": f"{type(exc).__name__}: {exc}"}


def _utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


if __name__ == "__main__":
    _utf8_stdio()
    project = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    if str(HERE.parents[2]) not in sys.path:
        sys.path.insert(0, str(HERE.parents[2]))
    from lib.visualization.polish_queue import check as check_polish_queue
    # ASCII-escaped JSON survives any Windows console code page; the server
    # decodes it back to Chinese before showing the issue list.
    print(json.dumps({
        "checker": "director_gate",
        "issues": issues(project),
        "polish_queue": check_polish_queue(project),
        "panel_aspect": panel_aspect_advisories(project),
    }, ensure_ascii=True, indent=2))
