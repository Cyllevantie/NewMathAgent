# -*- coding: utf-8 -*-
"""内核体检：把「换内核之后到底对齐了没有」问清楚，且**不花一分钱模型费**。

它做三件事：
  1. 报出驱动会用的启动器、argv、以及隔离用的环境变量（与 _call 同一条路径）；
  2. 用 CLI 自己的**本地命令**核对扩展面：doctor / skills list / hooks trust status；
  3. --live 可选：真跑一次极短 prompt，把事件流里的工具名与子 agent 事件打出来
     （这一步会花 token，默认关闭）。

为什么需要它：换内核的失败大多不是「报错」，而是「某个能力静默没了」——
比如技能发现路径变了、项目 Hook 没被信任、子 agent 角色没注册。
这些都要有人**问一句**才看得见。

用法：
    python runtime/kernel_probe.py                # 只做本地核对
    python runtime/kernel_probe.py --live         # 另跑一次极短 prompt（花 token）
    python runtime/kernel_probe.py --kernel claude
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _kernel(kernel_name):
    from lib.web import kernel as K
    k, note = K.choose(kernel_name, allow_fallback=False)
    return K, k, note


def _run(argv, cwd, env, timeout=120):
    """跑一条本地命令，返回 (rc, stdout+stderr)。不经过 shell。"""
    try:
        proc = subprocess.run(argv, cwd=str(cwd), env=env, capture_output=True, timeout=timeout)
    except Exception as exc:
        return -1, "%s: %s" % (type(exc).__name__, exc)
    out = (proc.stdout or b"").decode("utf-8", "replace") + (proc.stderr or b"").decode("utf-8", "replace")
    return proc.returncode, out


def main(argv=None):
    ap = argparse.ArgumentParser(description="内核体检（默认不花模型费）")
    ap.add_argument("--kernel", default=None, help="zcode / claude，缺省读 FMA_KERNEL")
    ap.add_argument("--live", action="store_true", help="另跑一次极短 prompt（会花 token）")
    args = ap.parse_args(argv)

    K, k, note = _kernel(args.kernel)
    print("=== 内核 ===")
    print("  选择:", k.name, "(%s)" % k.display, ("；" + note) if note else "")
    launcher = getattr(k, "_resolve_launcher", None)
    print("  启动器:", launcher() if callable(launcher) else k.find_executable())
    print("  waits_for_background:", getattr(k, "waits_for_background", None))

    sys.path.insert(0, str(ROOT / "lib" / "web"))
    spec = K.base.CallSpec(prompt="(probe)", sid="probe", cwd=ROOT, root=ROOT)
    try:
        k.prepare(spec)
    except Exception as exc:
        print("  prepare 失败:", type(exc).__name__, exc)
    env = dict(os.environ)
    env.update(k.env_overrides(spec))
    # 只报**我们额外注入**的键：把继承来的 USERPROFILE 一起打印会让人以为驱动设了它。
    injected = {x: env[x] for x in k.env_overrides(spec)}
    print("  注入 env:", injected or "（无：未隔离 —— 通常因为 model_profile 里没有 apiKeyEnv 的有效值）")
    argv_list = k.build_argv(spec)
    print("  argv:", argv_list[:6], "..." if len(argv_list) > 6 else "")

    if k.name != "zcode":
        print("\n（claude 内核没有这几条本地子命令，跳过扩展面核对）")
        return 0

    cli = list(launcher()) if callable(launcher) else [k.find_executable()]
    print("\n=== 本地命令核对（不花模型费）===")
    rc, out = _run(cli + ["doctor", "--json"], ROOT, env)
    print("  doctor --json  rc=%s" % rc)

    # skills list：只关心「发现了几个、有没有诊断」——零个通常意味着 features.skill=false
    rc, out = _run(cli + ["skills", "list", "--json"], ROOT, env)
    try:
        data = json.loads(out)
        skills = data.get("skills") if isinstance(data, dict) else None
        diags = data.get("diagnostics") if isinstance(data, dict) else None
        print("  skills list    rc=%s  skills=%s  diagnostics=%s" % (
            rc, len(skills) if isinstance(skills, list) else skills,
            len(diags) if isinstance(diags, list) else diags))
    except Exception:
        print("  skills list    rc=%s  （非 JSON，前 120 字）%s" % (rc, out[:120]))

    # hooks trust：项目 Hook 默认**未信任**，不授权就静默不执行（本驱动改写在用户级配置里绕开它）
    rc, out = _run(cli + ["hooks", "trust", "status", "--workspace", str(ROOT), "--json"], ROOT, env)
    try:
        data = json.loads(out)
        keys = ("trusted", "trustedDigests", "pending", "status", "hookCount")
        brief = {x: data.get(x) for x in keys if x in data} if isinstance(data, dict) else data
        print("  hooks trust    rc=%s  %s" % (rc, json.dumps(brief, ensure_ascii=False)[:200]))
    except Exception:
        print("  hooks trust    rc=%s  （非 JSON，前 120 字）%s" % (rc, out[:120]))

    print("\n=== 角色文件（我们自己的，不依赖 CLI 发现）===")
    agents = sorted((ROOT / ".zcode" / "agents").glob("*.md"))
    print("  .zcode/agents/*.md:", len(agents), "个")

    if not args.live:
        print("\n（--live 才会跑真 prompt；那一步会花 token）")
        return 0

    print("\n=== live：真跑一次极短 prompt ===")
    work = ROOT / "_tmp" / "kernel-probe"
    work.mkdir(parents=True, exist_ok=True)
    live = K.base.CallSpec(prompt="只回两个字：可以", sid="probe-live", cwd=work, root=work)
    try:
        k.prepare(live)
    except Exception:
        pass
    lenv = dict(os.environ)
    lenv.update(k.env_overrides(live))
    proc = subprocess.Popen(k.build_argv(live), cwd=str(work), env=lenv,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    import io as _io
    kinds, tools = {}, []
    for raw in _io.TextIOWrapper(proc.stdout, encoding="utf-8", errors="replace"):
        line = raw.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        n = k.parse_line(obj)
        if n is None:
            continue
        kinds[n.kind] = kinds.get(n.kind, 0) + 1
        if n.kind == K.base.KIND_TOOL:
            tools.append(n.data)
    proc.wait()
    print("  exit:", proc.returncode, "| kinds:", kinds)
    print("  工具调用:", tools or "（无）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
