"""Prepare an isolated figure workspace and run only drawing plus figure review."""
from __future__ import annotations

import argparse
import ast
import asyncio
import hashlib
import inspect
import json
import os
import re
import shutil
import sys
import types
import uuid
from pathlib import Path

import numpy as np

from .review_packet import build_review_packet
from lib.web.kernel import zcode as zcode_kernel

PROJECT = Path(__file__).resolve().parents[2]
FIXTURE = PROJECT / "regression/fixtures/figure_trial"
MARKER = "reports/FIGURE_TRIAL_INPUT.json"
REPORT = "reports/FIGURE_TRIAL_RESULT.json"
STAGES = ("drawio", "figreview")
LIVE_STAGE_CAP_S = 600
MODEL_PROFILE = "config/model_profile.json"
FIXTURE_INPUTS = (
    ("problem.md", "request/problem.md"),
    ("model.md", "reports/ANALYSIS_MODELING_REPORT.md"),
    ("problem_contract.json", "reports/PROBLEM_CONTRACT.json"),
    ("figure_tasks.md", "reports/FIGURE_TASKS.md"),
    ("results_report.md", "reports/RESULTS_REPORT.md"),
)


def _json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _scrub_profile(value):
    secret_names = {"apikey", "api_key", "authtoken", "auth_token", "token", "secret", "password"}
    if isinstance(value, dict):
        return {key: _scrub_profile(item) for key, item in value.items()
                if str(key).replace("-", "_").lower() not in secret_names}
    if isinstance(value, list):
        return [_scrub_profile(item) for item in value]
    return value


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _workspace(path):
    root = Path(path).resolve()
    if root == PROJECT or root.is_relative_to(PROJECT) or PROJECT.is_relative_to(root):
        raise ValueError("试跑工作区必须独立于项目目录")
    return root


def _copy_tools(root):
    """Copy a credential-free framework snapshot without runtime state or papers."""
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", ".git", ".env*", "*.local.json", "mcp")
    for name in ("lib", "config", "docs", "skills/7Route-diagram",
                 "skills/8Figure-gate", "skills/research-figures", "skills/_references"):
        shutil.copytree(PROJECT / name, root / name, ignore=ignore, dirs_exist_ok=True)
    for name in ("AGENTS.md", "README.md"):
        shutil.copy2(PROJECT / name, root / name)
    profile_path = root / "config" / "model_profile.json"
    if profile_path.is_file():
        try:
            profile = json.loads(profile_path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            profile_path.unlink()
        else:
            if isinstance(profile, dict):
                _json(profile_path, _scrub_profile(profile))
    hook_source = PROJECT / "runtime/hooks"
    if hook_source.is_dir():
        shutil.copytree(hook_source, root / "runtime/hooks", ignore=ignore)
    _json(root / "config/runtime.local.json", {
        "python": sys.executable, "tool_directories": [],
    })


def prepare_workspace(path, *, with_tools=False):
    """Create real v2 data locks and a freeze from a small non-FV input case."""
    root = _workspace(path)
    if root.exists() and any(root.iterdir()):
        raise ValueError("试跑目录必须为空，不能覆盖已有工作区")
    root.mkdir(parents=True, exist_ok=True)
    if with_tools:
        _copy_tools(root)
        _copy_current_model_profile(root)
    (root / "config").mkdir(exist_ok=True)
    for name in ("visualization.json", "figure_contract.json", "problem_contract.json"):
        shutil.copy2(PROJECT / "config" / name, root / "config" / name)
    immutable = []
    for name, target in FIXTURE_INPUTS:
        dst = root / target
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(FIXTURE / name, dst)
        immutable.append(target)
    case = json.loads((FIXTURE / "case.json").read_text(encoding="utf-8"))
    _json(root / "results/trial_inputs.json", case)
    scripts = PROJECT / "skills/research-figures/data-figures/scripts"
    if str(scripts) not in sys.path:
        sys.path.insert(0, str(scripts))
    import studio
    studio.save_claims(root, case["claims"])
    immutable.extend(["results/trial_inputs.json", "reports/CLAIMS.json"])
    for bundle in case["bundles"]:
        arrays = {name: np.asarray(values) for name, values in bundle["arrays"].items()}
        result = studio.save_data(
            root, bundle["id"], arrays, claims=bundle["claims"],
            sources=["results/trial_inputs.json"], structures=bundle["structures"],
            field_roles=bundle["field_roles"], units=bundle["units"],
            statistics={"unit": bundle["statistics_unit"]})
        immutable.extend([result["data"], result["lock"]])
    immutable.append("figures/DATA_MANIFEST.json")
    _json(root / "figures/DATA_FREEZE.json", {
        "schema_version": 1, "owner": "6Robustness",
        "source_hash": {name: _sha(root / name) for name in immutable},
        "claims": [claim["claim_id"] for claim in case["claims"]],
        "derived_contract": {}, "transform_code": {},
    })
    immutable.append("figures/DATA_FREEZE.json")
    _json(root / MARKER, {
        "schema_version": 1, "case": case["id"], "with_tools": bool(with_tools),
        "stages": list(STAGES), "immutable": {name: _sha(root / name) for name in immutable},
        "reference_images_provided": False,
    })
    return root


def _load_project_environment():
    """Read the project dotenv with the same parser used by the web driver."""
    source = PROJECT / "lib" / "web" / "server.py"
    if not source.is_file():
        source = Path(__file__).resolve().parents[2] / "lib" / "web" / "server.py"
    tree = ast.parse(source.read_text(encoding="utf-8-sig"))
    loader = next((node for node in tree.body
                   if isinstance(node, ast.FunctionDef) and node.name == "_load_dotenv"), None)
    if loader is None:
        raise RuntimeError("无法从 ZCode 驱动读取 .env 解析器")
    environment = dict(os.environ)
    environment.setdefault("USERPROFILE", str(PROJECT))
    environment.setdefault("HOME", str(PROJECT))
    namespace = {
        "Path": Path,
        "os": types.SimpleNamespace(environ=environment),
        "re": re,
    }
    module = ast.Module(body=[loader], type_ignores=[])
    exec(compile(ast.fix_missing_locations(module), str(source), "exec"), namespace)
    loaded, _bad = namespace["_load_dotenv"](PROJECT / ".env")
    return environment, loaded


def _copy_current_model_profile(root, project=None):
    """Copy only the non-secret live model profile into a trial snapshot."""
    source_root = Path(project or PROJECT)
    profile = zcode_kernel.load_model_profile(source_root)
    source = Path(str(profile.get("_source") or ""))
    if source.name != "model_profile.json" or not source.is_file():
        return False
    destination = Path(root) / "config" / "model_profile.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        data = json.loads(source.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return False
    if not isinstance(data, dict):
        return False
    destination.write_text(json.dumps(_scrub_profile(data), ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8")
    return True


def _activate_environment(values, loaded):
    """Apply only values loaded from the source .env and return the old values."""
    previous = {}
    for name in loaded:
        previous[name] = os.environ.get(name)
        value = values.get(name)
        if value:
            os.environ[name] = value
    return previous


def _restore_environment(previous):
    for name, value in previous.items():
        if value is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = value


def _load_driver(root, *, live=False):
    """Load the actual run_stage implementation with isolated bootstrap paths."""
    web = PROJECT / "lib/web"
    if str(web) not in sys.path:
        sys.path.insert(0, str(web))
    (root / "lib/web/static").mkdir(parents=True, exist_ok=True)
    source = PROJECT / "lib/web/server.py"
    tree = ast.parse(source.read_text(encoding="utf-8-sig"))
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        names = [target.id for target in node.targets if isinstance(target, ast.Name)]
        if "ROOT" in names:
            node.value = ast.parse(f"Path({str(root)!r})", mode="eval").body
    driver = types.ModuleType("figure_trial_driver_" + uuid.uuid4().hex)
    driver.__file__ = str(source)
    exec(compile(ast.fix_missing_locations(tree), str(source), "exec"), driver.__dict__)
    driver.emit = lambda *args, **kwargs: None
    driver._collect_outputs = lambda *args, **kwargs: True
    driver.AUTO_RETRY_ENV_ERROR = False
    if live:
        # The trial has no web panel to resolve overtime. Reuse the driver's
        # watchdog, which terminates only the process tree started for this call.
        driver.OVERTIME_KILL = True
    return driver


def _input_changes(root, expected):
    return [name for name, digest in expected.items()
            if not (root / name).is_file() or _sha(root / name) != digest]


async def run_trial(path, *, live=False, runner=None):
    """Run a bounded offline orchestration test or an explicit live figure trial."""
    root = _workspace(path)
    marker = json.loads((root / MARKER).read_text(encoding="utf-8"))
    if marker.get("schema_version") != 1 or marker.get("stages") != list(STAGES):
        raise ValueError("不是受支持的隔离作图工作区")
    expected = marker.get("immutable")
    if (not isinstance(expected, dict)
            or any(target not in expected for _, target in FIXTURE_INPUTS)
            or _input_changes(root, expected)):
        raise ValueError("试跑源材料已改变，请重新准备独立工作区")
    if live:
        if runner is not None or not marker.get("with_tools"):
            raise ValueError("真实试跑需要工具快照，且不能混用离线runner")
        tools = ("skills/7Route-diagram/SKILL.md", "skills/8Figure-gate/SKILL.md",
                 "skills/research-figures/data-figures/scripts/studio.py",
                 "config/runtime.local.json")
        if any(not (root / name).is_file() for name in tools):
            raise ValueError("真实试跑工具快照不完整，请使用--with-tools重新准备")
        if not (root / MODEL_PROFILE).is_file() and not _copy_current_model_profile(root):
            raise ValueError("真实试跑需要 config/model_profile.json 中的 ZCode 模型档案")
        environment, loaded = _load_project_environment()
        status = zcode_kernel.ZCodeKernel.configuration_status(root, environ=environment)
        if not status.get("configured"):
            missing = "、".join(status.get("missing") or [])
            raise ValueError("真实试跑的 ZCode 配置不可用" + (f"：{missing}" if missing else ""))
        previous = _activate_environment(environment, loaded)
    else:
        environment, loaded, previous = {}, [], {}
    try:
        driver = _load_driver(root, live=live)
        if live:
            driver.ZCODE_MODE = "edit"
    except Exception:
        if live:
            _restore_environment(previous)
        raise
    original_call = driver._call
    calls = []

    async def bounded_call(prompt, sid, cap=None):
        if sid not in STAGES or sid in calls:
            raise RuntimeError("超出本次两阶段、每阶段一次的调用边界")
        calls.append(sid)
        if live:
            return await original_call(prompt, sid, cap=min(cap or LIVE_STAGE_CAP_S,
                                                            LIVE_STAGE_CAP_S))
        if runner is not None:
            result = runner(root, prompt, sid)
            return await result if inspect.isawaitable(result) else result
        stage = next(item for item in driver.STAGES if item["id"] == sid)
        (root / "reports" / stage["report"]).write_text(
            "# Offline boundary test\n" + "No model or visual review was performed.\n" * 4,
            encoding="utf-8")
        return 0, "offline boundary only", False

    driver._call = bounded_call
    driver.state["run_id"] = "figure-trial-" + uuid.uuid4().hex[:8]
    driver.state["running"] = True
    rows = []
    changed = []
    decision = None
    error = None
    try:
        for sid in STAGES:
            stage = next(item for item in driver.STAGES if item["id"] == sid)
            outcome = await driver.run_stage(stage)
            rows.append({"stage": sid, "execution": outcome})
            changed = _input_changes(root, expected)
            if (outcome != "ok" or changed
                    or (root / "reports/HANDBACK_REQUEST.md").exists()):
                break
        if live and len(rows) == 2 and all(item["execution"] == "ok" for item in rows):
            decision = driver._gate_decision(stage)
    except Exception as exc:
        error = type(exc).__name__
        changed = _input_changes(root, expected)
    finally:
        driver.state["running"] = False
        if live:
            _restore_environment(previous)
    complete = (len(rows) == 2 and all(item["execution"] == "ok" for item in rows)
                and not changed and error is None
                and not (root / "reports/HANDBACK_REQUEST.md").exists())
    visual_passed = bool(live and complete and decision
                         and decision.get("status") in {"PASS", "APPROVED", "CLEAN"})
    payload = {
        "schema_version": 1, "mode": "live" if live else "offline",
        "validation_scope": "unreferenced_figure_trial" if live else "stage_boundary_only",
        "ok": visual_passed if live else complete, "stage_executions": rows,
        "stage_calls": calls, "model_stage_calls": len(calls) if live else 0,
        "model_api_calls": None if live else 0,
        "model_stage_cap_seconds": LIVE_STAGE_CAP_S if live else None,
        "figure_review_passed": visual_passed,
        "reference_images_provided": False,
        "input_changes": changed, "error": error, "decision": decision,
        "stopped_after": rows[-1]["stage"] if rows else None,
    }
    if (root / "figures/manifest.json").is_file():
        packet = build_review_packet(root)
        payload["review_packet_summary"] = {
            "ok": packet["ok"],
            "figure_count": len(packet["figures"]),
            "packet_flags": packet["packet_flags"],
        }
    _json(root / REPORT, payload)
    return payload


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    prepare = sub.add_parser("prepare")
    prepare.add_argument("--workspace", required=True)
    prepare.add_argument("--with-tools", action="store_true")
    run = sub.add_parser("run")
    run.add_argument("--workspace", required=True)
    run.add_argument("--live", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "prepare":
        root = prepare_workspace(args.workspace, with_tools=args.with_tools)
        print(json.dumps({"workspace": str(root), "prepared": True}, ensure_ascii=False))
        return 0
    result = asyncio.run(run_trial(args.workspace, live=args.live))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
