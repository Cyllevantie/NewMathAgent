"""Run selected ⑤ probes and bind the measured execution to its declared inputs."""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

try:
    from workflow_quality import fingerprint
except ImportError:  # pragma: no cover - package import path
    from lib.web.workflow_quality import fingerprint

WRITER = "implementation_audit_runner"
STRENGTHS = ("primary", "strong", "supporting")
PROBE_TIMEOUT_SECONDS = 20
TOTAL_TIMEOUT_SECONDS = 60
OUTPUT_LIMIT = 2400


def selected(entry):
    return entry.get("strength") in STRENGTHS[:2]


def _file(root, name):
    if not isinstance(name, str) or not name.strip():
        raise ValueError("探针路径必须是非空的工作区相对路径")
    relative = Path(name)
    path = (root / relative).resolve()
    if relative.is_absolute() or not path.is_relative_to(root) or not path.is_file():
        raise ValueError(f"探针输入不存在或超出工作区：{name}")
    with path.open("rb") as stream:
        return path.relative_to(root).as_posix(), hashlib.file_digest(stream, "sha256").hexdigest()


def binding(root, row, contract_rel, audit_rel):
    script, script_sha256 = _file(root, row.get("independent_probe"))
    if Path(script).suffix.lower() != ".py":
        raise ValueError(f"独立探针必须是 .py：{script}")
    inputs = row.get("probe_inputs")
    if not isinstance(inputs, list):
        raise ValueError("声明 probe_inputs 文件列表。只读代码的短探针填空列表")
    files = dict(_file(root, name) for name in inputs)
    if len(files) != len(inputs) or audit_rel in files:
        raise ValueError("probe_inputs 须用不重复的实际输入，且不能包含审计文件本身")
    return {"script": script, "script_sha256": script_sha256,
            "inputs": files, "contract_sha256": _file(root, contract_rel)[1],
            "code_fingerprint": fingerprint(root, ["code"], exclude=("code/outputs",))[:12]}


def _excerpt(output):
    if isinstance(output, bytes):
        output = output.decode("utf-8", errors="replace")
    return (output or "")[-OUTPUT_LIMIT:]


def execute(root, entry_id, row, contract_rel, audit_rel, remaining):
    """Measure one short probe. This receipt records execution, not mathematical validity."""
    before = binding(root, row, contract_rel, audit_rel)
    command = [sys.executable, "-B", str(root / before["script"])]
    receipt = {"schema_version": 1, "writer": WRITER, "execution_id": uuid4().hex,
               "entry_id": entry_id, "binding": before, "argv": command,
               "started_at": datetime.now(timezone.utc).isoformat(),
               "status": "UNVERIFIED", "returncode": None, "stdout": "", "stderr": ""}

    if remaining <= 0:
        receipt["error"] = "⑤关键探针总时限已到，本项未执行"
    else:
        try:
            completed = subprocess.run(command, cwd=root, capture_output=True, text=True,
                                       encoding="utf-8", errors="replace",
                                       env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                                       timeout=min(PROBE_TIMEOUT_SECONDS, remaining))
            receipt.update(returncode=completed.returncode, stdout=_excerpt(completed.stdout),
                           stderr=_excerpt(completed.stderr))
            if binding(root, row, contract_rel, audit_rel) != before:
                receipt["error"] = "探针运行时脚本、代码、契约或声明输入变动"
            elif completed.returncode != 0:
                receipt.update(status="FAIL", error=f"探针退出码 {completed.returncode}")
            elif not receipt["stdout"].strip():
                receipt["error"] = "探针未输出可复核的实测证据"
            else:
                receipt["status"] = "PASS"
        except subprocess.TimeoutExpired as exc:
            receipt.update(error="独立探针超时", stdout=_excerpt(exc.stdout), stderr=_excerpt(exc.stderr))
        except (OSError, ValueError) as exc:
            receipt["error"] = f"无法执行或复核独立探针：{exc}"
    receipt["finished_at"] = datetime.now(timezone.utc).isoformat()
    return receipt


def _same_script(actual, declared):
    """Match a recorded probe by relative path; its absolute root may have moved."""
    actual = str(actual or "").replace("\\", "/")
    declared = str(declared or "").replace("\\", "/").lstrip("./")
    if not actual or not declared:
        return False
    return actual == declared or actual.endswith("/" + declared)


def receipt_issue(root, receipt, entry_id, current):
    if (not isinstance(receipt, dict) or receipt.get("writer") != WRITER
            or type(receipt.get("schema_version")) is not int or receipt["schema_version"] != 1
            or receipt.get("entry_id") != entry_id
            or not re.fullmatch(r"[0-9a-f]{32}", str(receipt.get("execution_id") or ""))):
        return "缺驱动生成的关键探针执行回执"
    if receipt.get("binding") != current:
        return "探针、代码、契约或声明输入已变化，回执已过期"
    argv = receipt.get("argv")
    if (not isinstance(argv, list) or len(argv) != 3 or not isinstance(argv[0], str) or not argv[0]
            or argv[1] != "-B" or not _same_script(argv[2], current["script"])):
        return "回执的实际执行命令与声明探针不一致"
    if receipt.get("status") != "PASS" or type(receipt.get("returncode")) is not int or receipt["returncode"] != 0:
        return str(receipt.get("error") or "关键探针没有成功执行")
    try:
        start = datetime.fromisoformat(receipt["started_at"])
        end = datetime.fromisoformat(receipt["finished_at"])
        if end < start:
            raise ValueError("回执时间倒置")
    except (KeyError, ValueError, TypeError):
        return "关键探针回执缺少有效执行时间"
    if not isinstance(receipt.get("stdout"), str) or not receipt["stdout"].strip():
        return "关键探针回执缺少实际输出"
    return ""
