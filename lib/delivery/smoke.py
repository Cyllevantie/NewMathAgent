"""Run a declared small case from an isolated copy of the submission package."""
from __future__ import annotations

import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath, PureWindowsPath

from lib.result_contract.primitives import pointer

from .core import OTHER_DIR, SUPPORT_DIR
from .safe_walk import is_reparse_point

MANIFEST = f"{OTHER_DIR}/内部报告/SUBMISSION_MANIFEST.json"


def _resolve_package_and_work_roots(root: Path) -> tuple[Path, Path]:
    """Resolve (package_root, support_root) for flat `产物/` or direct legacy dirs."""
    manifest_direct = root / MANIFEST
    if manifest_direct.is_file():
        support = root / SUPPORT_DIR
        return root, (support if support.is_dir() else root)
    if root.name == SUPPORT_DIR and (root.parent / MANIFEST).is_file():
        return root.parent, root
    return root, root


def _resolve_work_file(pkg_root: Path, work_root: Path, rel: str) -> Path:
    """Resolve a relative smoke asset inside work_root (fallback to pkg_root)."""
    cand = _path(work_root, rel)
    if cand.is_file() or work_root == pkg_root:
        return cand
    fallback = _path(pkg_root, rel)
    return fallback if fallback.is_file() else cand


def _json(path):
    def reject(value):
        raise ValueError(f"JSON contains non-finite value: {value}")
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_constant=reject)


def _relative(value):
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise ValueError("smoke path must be a nonempty relative path")
    value = value.replace("\\", "/")
    path = PurePosixPath(value)
    if path.is_absolute() or PureWindowsPath(value).drive or ".." in path.parts:
        raise ValueError(f"smoke path must stay inside the package: {value}")
    return path.as_posix()


def _path(root, value):
    path = root / _relative(value)
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"smoke path escapes package: {value}")
    return path


def _snapshot(output_dir):
    root = Path(output_dir).resolve()
    if not root.is_dir() or is_reparse_point(output_dir):
        raise ValueError("submission package is missing or is a link")
    files, stack = {}, [root]
    while stack:
        for path in sorted(stack.pop().iterdir()):
            if is_reparse_point(path):
                raise ValueError(f"submission package contains a link: {path.name}")
            if path.is_dir():
                stack.append(path)
            elif path.is_file():
                digest = hashlib.sha256()
                with path.open("rb") as handle:
                    for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                        digest.update(chunk)
                files[path.relative_to(root).as_posix()] = digest.hexdigest()
    return files


def package_hash(output_dir):
    """Hash package file paths and bytes without reading a development workspace."""
    content = json.dumps(_snapshot(output_dir), sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(content).hexdigest()


def receipt_status(output_dir, receipt=None):
    """Return a prior execution receipt only while its package input is unchanged."""
    unverified = {"schema_version": 1, "status": "UNVERIFIED", "reason": "not_run",
                  "checks": [], "reused": False}
    if not isinstance(receipt, dict):
        return unverified
    required = ("package_hash", "python", "argv", "returncode", "checks")
    if (type(receipt.get("schema_version")) is not int or receipt["schema_version"] != 1
            or receipt.get("status") not in {"PASS", "FAIL", "UNVERIFIED"}
            or any(key not in receipt for key in required)
            or (receipt["status"] != "UNVERIFIED" and "finished_at" not in receipt)):
        return dict(unverified, reason="invalid_receipt")
    if receipt["status"] == "PASS" and (
            type(receipt["returncode"]) is not int or receipt["returncode"] != 0
            or not isinstance(receipt["python"], str) or not receipt["python"]
            or not isinstance(receipt["argv"], list) or not receipt["argv"]
            or receipt["argv"][0] != receipt["python"]
            or not isinstance(receipt["checks"], list) or not receipt["checks"]
            or any(not isinstance(item, dict) or item.get("status") != "PASS" for item in receipt["checks"])):
        return dict(unverified, reason="invalid_receipt")
    try:
        current = package_hash(output_dir)
    except (OSError, ValueError) as exc:
        return dict(unverified, reason="package_unreadable", evidence=str(exc))
    if current != receipt["package_hash"]:
        return dict(unverified, reason="package_changed")
    return dict(receipt, reused=receipt["status"] != "UNVERIFIED")


def _compare(actual, expected, atol, location="value"):
    if isinstance(expected, bool) or expected is None:
        if actual is not expected:
            raise ValueError(f"{location}: expected {expected!r}, got {actual!r}")
    elif isinstance(expected, (int, float)):
        if (isinstance(actual, bool) or not isinstance(actual, (int, float))
                or not math.isfinite(actual) or not math.isfinite(expected)
                or abs(actual - expected) > atol):
            raise ValueError(f"{location}: numeric mismatch {actual!r} != {expected!r}")
    elif isinstance(expected, list):
        if not isinstance(actual, list) or len(actual) != len(expected):
            raise ValueError(f"{location}: array shape mismatch")
        for index, (left, right) in enumerate(zip(actual, expected)):
            _compare(left, right, atol, f"{location}[{index}]")
    elif isinstance(expected, dict):
        if not isinstance(actual, dict) or actual.keys() != expected.keys():
            raise ValueError(f"{location}: object keys mismatch")
        for key in expected:
            _compare(actual[key], expected[key], atol, f"{location}.{key}")
    elif type(actual) is not type(expected) or actual != expected:
        raise ValueError(f"{location}: mismatch {actual!r} != {expected!r}")


def _declaration(pkg_root, work_root=None):
    work_root = work_root or pkg_root
    spec = _json(_path(pkg_root, MANIFEST))
    if not isinstance(spec, dict):
        raise ValueError("packaged submission manifest must be an object")
    plan = spec.get("smoke")
    if plan is None:
        return None
    if not isinstance(plan, dict) or type(plan.get("schema_version")) is not int or plan["schema_version"] != 1:
        raise ValueError("smoke.schema_version must be integer 1")
    manual = plan.get("manual")
    if (not isinstance(manual, dict) or not isinstance(manual.get("quote"), str)
            or not manual["quote"].strip()):
        raise ValueError("smoke.manual needs file and a nonempty quote")
    text = _resolve_work_file(pkg_root, work_root, manual.get("file")).read_text(encoding="utf-8-sig")
    if manual["quote"] not in text:
        raise ValueError("smoke.manual.quote is absent from packaged instructions")
    command = plan.get("command")
    if (not isinstance(command, list) or len(command) < 2 or command[0] != "{python}"
            or any(not isinstance(arg, str) or not arg or "\0" in arg for arg in command)):
        raise ValueError("smoke.command must be an argv beginning with {python}")
    displayed = subprocess.list2cmdline(["python"] + command[1:])
    if manual["quote"].strip() != displayed:
        raise ValueError(f"smoke.manual.quote must identify the executed command: {displayed}")
    script_at = 1
    while script_at < len(command) and command[script_at] in {"-B", "-u"}:
        script_at += 1
    if script_at == len(command) or not command[script_at].lower().endswith(".py"):
        raise ValueError("smoke.command must execute a packaged Python script")
    script = _resolve_work_file(pkg_root, work_root, command[script_at])
    if not script.is_file():
        raise ValueError("smoke script is missing from package")
    for arg in command[script_at + 1:]:
        value = arg.split("=", 1)[-1]
        _relative(value)
    checks = plan.get("expected")
    if not isinstance(checks, list) or not checks:
        raise ValueError("smoke.expected must contain result checks")
    for check in checks:
        if not isinstance(check, dict) or "value" not in check or not isinstance(check.get("pointer"), str):
            raise ValueError("each smoke expected check needs artifact, pointer and value")
        artifact = _relative(check.get("artifact"))
        if not artifact.lower().endswith(".json") or artifact == MANIFEST:
            raise ValueError("smoke expected artifacts must be output JSON files")
        tolerance = check.get("atol", 0)
        if isinstance(tolerance, bool) or not isinstance(tolerance, (int, float)) or not math.isfinite(tolerance) or tolerance < 0:
            raise ValueError("smoke expected atol must be finite and nonnegative")
        _compare(check["value"], check["value"], tolerance)
    timeout = plan.get("timeout", 30)
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or not 0 < timeout <= 60:
        raise ValueError("smoke.timeout must be in (0, 60] seconds")
    return plan


def smoke(output_dir, *, python=None):
    """Execute the packaged small case and compare fresh JSON outputs in a temporary copy."""
    raw_root = Path(output_dir).resolve()
    root, work_root = _resolve_package_and_work_roots(raw_root)
    work_rel = work_root.relative_to(root) if work_root != root else None
    receipt = {"schema_version": 1, "status": "UNVERIFIED", "reason": "not_run",
               "checks": [], "python": str(Path(python or sys.executable).resolve()),
               "argv": [], "returncode": None, "reused": False}
    try:
        receipt["package_hash"] = package_hash(root)
        plan = _declaration(root, work_root)
        if plan is None:
            return dict(receipt, reason="not_declared")
        receipt["started_at"] = datetime.now(timezone.utc).isoformat()
        with tempfile.TemporaryDirectory(prefix="fma_submission_smoke_") as temp:
            copied = Path(temp) / "submission"
            shutil.copytree(root, copied)
            if package_hash(copied) != receipt["package_hash"]:
                raise ValueError("package changed while preparing the smoke copy")
            run_cwd = (copied / work_rel) if work_rel is not None else copied
            if work_rel is not None:
                script_at = 1
                while script_at < len(plan["command"]) and plan["command"][script_at] in {"-B", "-u"}:
                    script_at += 1
                if not _path(run_cwd, plan["command"][script_at]).is_file():
                    run_cwd = copied
            for rel in {check["artifact"] for check in plan["expected"]}:
                # A no-op must not pass by reading outputs already present in the package.
                _path(run_cwd, rel).unlink(missing_ok=True)
            argv = [receipt["python"], "-B"] + plan["command"][1:]
            receipt["argv"] = argv
            receipt["cwd"] = str(run_cwd)
            env = {key: value for key, value in os.environ.items()
                   if key.upper() not in {"PYTHONPATH", "PYTHONSTARTUP", "PYTHONUSERBASE"}
                   and not key.upper().startswith("FMA_")}
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            env["PYTHONNOUSERSITE"] = "1"
            proc = subprocess.run(argv, cwd=run_cwd, env=env, capture_output=True,
                                  text=True, encoding="utf-8", errors="replace", timeout=plan.get("timeout", 30))
            receipt.update(returncode=proc.returncode, stdout=proc.stdout[-4000:], stderr=proc.stderr[-4000:])
            if proc.returncode:
                return dict(receipt, status="FAIL", reason="execution_failed",
                            finished_at=datetime.now(timezone.utc).isoformat())
            for expected in plan["expected"]:
                result = {"artifact": expected["artifact"], "pointer": expected["pointer"], "status": "PASS"}
                try:
                    value = pointer(_json(_path(run_cwd, expected["artifact"])), expected["pointer"])
                    _compare(value, expected["value"], expected.get("atol", 0))
                except (OSError, ValueError, KeyError, TypeError, IndexError, OverflowError) as exc:
                    result.update(status="FAIL", evidence=str(exc))
                receipt["checks"].append(result)
        receipt.update(status="FAIL" if any(item["status"] == "FAIL" for item in receipt["checks"]) else "PASS",
                       reason="result_mismatch" if any(item["status"] == "FAIL" for item in receipt["checks"]) else "executed",
                       finished_at=datetime.now(timezone.utc).isoformat())
        if package_hash(root) != receipt["package_hash"]:
            receipt.update(status="UNVERIFIED", reason="package_changed_during_run")
        return receipt
    except (OSError, ValueError, KeyError, TypeError, OverflowError, subprocess.TimeoutExpired) as exc:
        return dict(receipt, status="FAIL", reason="smoke_error", evidence=str(exc),
                    finished_at=datetime.now(timezone.utc).isoformat())
