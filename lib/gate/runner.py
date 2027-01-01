# -*- coding: utf-8 -*-
"""把登记表里的检查器一条条跑出来，并交给 `classify` 归一。

三条硬约束：
  · **串行**：检查器会写工作区文件（`reports/*`），并发会互相踩；
  · **脚本位置与 cwd 分开**：脚本按代码根找，工作目录固定在 `--root`，不靠调用者的 cwd；
  · **输出完整保留**：超 64 KiB 才截断并置 `truncated`，不吞诊断行。
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

from .classify import classify as _classify_fn, five_state_of as _five_state_of
from .specs import CHECKER_SPECS, TOOL, steps as all_steps

OUTPUT_LIMIT = 64 * 1024


def context(root=None, python=None):
    """Return the run context: project root, interpreter, and a UTF-8 environment.

    `--root` 可以是别的工作区；检查器模块（lib.gate.checks / lib.web / lib.*）
    必须从**本仓库代码根**导入，所以把代码根固定塞进 PYTHONPATH，不能靠 cwd。
    """
    code_root = Path(__file__).resolve().parents[2]
    root = Path(root or code_root).resolve()
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env.pop("PYTHONHOME", None)
    previous = env.get("PYTHONPATH")
    env["PYTHONPATH"] = str(code_root) + ((os.pathsep + previous) if previous else "")
    return {"root": root, "code_root": code_root,
            "python": str(python or sys.executable), "env": env}


def command_of(spec, ctx):
    """Render the argv this spec runs, for logging and for the report.

    Script paths are relative to the **code root**, never to the work root:
    `--root` can point at another workspace while `lib/validators/check_skeleton.py`
    still lives beside this package.
    """
    argv = list(spec.argv)
    if spec.name == "delivery_check" and ctx.get("delivery_dir"):
        argv[-1:-1] = ["--output-dir", str(ctx["delivery_dir"])]
    if argv and argv[0].endswith(".py") and not Path(argv[0]).is_absolute():
        argv[0] = str(Path(ctx["code_root"]) / argv[0])
    return [ctx["python"], *argv]


def _clip(text):
    """Keep the tail of long output: the verdict line is at the end, diagnostics at the head."""
    if text is None:
        return "", False
    if len(text) <= OUTPUT_LIMIT:
        return text, False
    head = OUTPUT_LIMIT // 4
    tail = OUTPUT_LIMIT - head
    return text[:head] + "\n…（截断）…\n" + text[-tail:], True


def absent_objects(spec, root):
    """Return the reason this spec has no object to check, or None.

    只看**输入在不在**，不预判结论：对象不在就不跑，报 needs-input —— 而不是让检查器
    在「零对象」的工作区上自述 PASS（那是最难发现的一类假绿）。
    """
    wanted = tuple(getattr(spec, "requires", ()) or ())
    if not wanted:
        return None
    root = Path(root)
    if all((root / item).exists() for item in wanted):
        return None
    return "对象不存在：" + "、".join(wanted)


def run_one(spec, ctx):
    """Run one spec and return its normalized row, never raising on checker failure."""
    started = time.time()
    row = {"name": spec.name, "step": spec.step, "command": command_of(spec, ctx),
           "mutates": bool(spec.mutates), "blocking": bool(spec.blocking)}
    absent = absent_objects(spec, ctx["root"])
    if absent:
        requires_kind = getattr(spec, "requires_kind", "needs-input")
        row.update({"status": "skipped", "skip_kind": requires_kind, "reason": absent})
        row["five_state"] = _five_state_of(row)
        row.update(code=None, stdout="", stderr="", truncated=False, duration_ms=0)
        return row
    if not spec.enabled or not spec.invocable:
        row.update(_classify_fn(spec, 0), code=None, stdout="", stderr="",
                   truncated=False, duration_ms=0)
        return row
    kwargs = {}
    if os.name == "nt":
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        done = subprocess.run(command_of(spec, ctx), cwd=str(ctx["root"]), env=ctx["env"],
                              stdin=subprocess.DEVNULL, capture_output=True,
                              timeout=spec.timeout, **kwargs)
        code, out, err = done.returncode, done.stdout, done.stderr
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout if isinstance(exc.stdout, bytes) else b""
        err = exc.stderr if isinstance(exc.stderr, bytes) else b""
        row.update(_classify_fn(spec, -1, _dec(out), _dec(err), timed_out=True))
        row.update(code=None, stdout=_clip(_dec(out))[0], stderr=_clip(_dec(err))[0],
                   truncated=False, duration_ms=int((time.time() - started) * 1000))
        return row
    except OSError as exc:
        row.update(_classify_fn(spec, -1, spawn_error=exc))
        row.update(code=None, stdout="", stderr="", truncated=False,
                   duration_ms=int((time.time() - started) * 1000))
        return row
    text_out, cut_out = _clip(_dec(out))
    text_err, cut_err = _clip(_dec(err))
    row.update(_classify_fn(spec, code, _dec(out), _dec(err)))
    row["five_state"] = _five_state_of(row)
    row.update(code=code, stdout=text_out, stderr=text_err,
               truncated=bool(cut_out or cut_err),
               duration_ms=int((time.time() - started) * 1000))
    return row


def _dec(raw):
    """Decode subprocess bytes without trusting the console code page."""
    if raw is None:
        return ""
    if isinstance(raw, str):
        return raw
    return raw.decode("utf-8", errors="replace")


def run_step(step, ctx=None, *, include_mutating=False, specs=None, phase=None):
    """Run every enabled spec of one step in order; return (rows, mutating_skipped)."""
    ctx = ctx or context()
    if specs is not None:
        picked = [s for s in specs if s.step == step]
    else:
        picked = [
            s for s in CHECKER_SPECS
            if s.step == step and s.enabled and (phase is None or s.phase == phase)
        ]
    rows, skipped_mutating = [], []
    for spec in picked:
        if spec.mutates and not include_mutating:
            skipped_mutating.append(spec.name)
            continue
        rows.append(run_one(spec, ctx))
    return rows, skipped_mutating


def candidate_deprecated_for_step(step: str) -> list[str]:
    """Return names of disabled candidate-deprecated specs registered under a step."""
    return [s.name for s in CHECKER_SPECS if s.step == step and not s.enabled]


def run_all(ctx=None, *, include_mutating=False, steps=None):
    """Run every registered step; returns a dict keyed by step id."""
    ctx = ctx or context()
    wanted = list(steps) if steps else [s for s in all_steps() if s != TOOL]
    return {step: run_step(step, ctx, include_mutating=include_mutating) for step in wanted}
