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
    # root 必须是**仓库根**（`load_model_profile(root)` 从 root/config 读档案），
    #   只有 cwd 用临时目录。写错这一处会让 prepare() 读不到档案 ⇒ 不隔离 ⇒
    #   用回用户真实配置 ⇒ 打到内置 provider（实测表现为 GLM 套餐到期，很难归因）。
    live = K.base.CallSpec(prompt="只回两个字：可以", sid="probe-live", cwd=work, root=ROOT)
    try:
        k.prepare(live)
    except Exception:
        pass
    lenv = dict(os.environ)
    lenv.update(k.env_overrides(live))
    proc = subprocess.Popen(k.build_argv(live), cwd=str(work), env=lenv,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    import io as _io
    kinds, tools, nonjson = {}, [], []
    for raw in _io.TextIOWrapper(proc.stdout, encoding="utf-8", errors="replace"):
        line = raw.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except Exception:
            # 非 JSON 行是**唯一**能看到真实错因的地方（实测：GLM 1309、Select a model 都在这里）
            if any(k2 in line for k2 in ("Error", "error", "错误", "失败", "denied")):
                nonjson.append(line[:220])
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
    for line in nonjson[:5]:
        print("  ⚠ 非JSON:", line)
    # ── 判据：成功回合 = exit 0 且同时见到 turn_end 与 result ──
    #   只看 exit 不够：CLI 对「回合失败」也常返回非 0 就不说了，更麻烦的是有些失败
    #   仍返回 0。真机遇到过两种"看起来像成功"的形态（GLM 1309、Select a model），
    #   都只体现在非 JSON 行里。所以这里额外把非 JSON 诊断行打出来。
    ok = (proc.returncode == 0
          and kinds.get(K.base.KIND_TURN_END)
          and kinds.get(K.base.KIND_RESULT))
    print("  判定:", "✅ 成功回合（turn_end + result 齐全）" if ok
          else "❌ 未拿到成功回合（看上面的非 JSON 行与 kinds）")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
