# -*- coding: utf-8 -*-
"""把仓库 `skills/*/SKILL.md` 注册成 Claude Code 的**项目级技能**。

为什么需要这一层：
  · Claude Code 只从 `.claude/skills/` 发现项目技能；仓库的真实源文件在 `skills/`，
    两者之间没有桥时，阶段 agent 只能靠 Read 文件（驱动确实是这么做的），
    而人工/交互会话里的 Skill 工具看不到项目技能，反而会看到用户级 `~/.claude/skills`。
  · 别的 agent 项目（Airflow / skillcaddy 等）的通用做法是：真实文件只放一处，
    `.claude/skills/<name>` 用**相对链接**指过去；Windows 不支持链接时退化为副本。

本脚本生成的是**本地投影**，不提交：
  · POSIX / 开发者模式 Windows：相对 symlink；
  · 链接失败：复制目录（忽略 `__pycache__` / `*.pyc`）；
  · 台账 `.claude/skills/.sync.json` 记录源路径、方式与内容哈希；
  · `--check` 只读，发现缺项/漂移返回 1；`--write` 重建；`--clean` 删除投影。

用法：
    python runtime/sync_project_skills.py --write
    python runtime/sync_project_skills.py --check
    python runtime/sync_project_skills.py --clean
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = ROOT / "skills"
TARGET_DIR = ROOT / ".claude" / "skills"
LEDGER = TARGET_DIR / ".sync.json"
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc")


def _say(msg):
    try:
        print(msg, flush=True)
    except Exception:                       # noqa: BLE001 —— 启动器里 stdout 被重定向也不该炸
        pass


def skill_sources(root=None):
    """所有带 `SKILL.md` 的一级技能目录（按名字排序）。"""
    base = Path(root or ROOT) / "skills"
    if not base.is_dir():
        return []
    return sorted(p for p in base.iterdir()
                  if p.is_dir() and (p / "SKILL.md").is_file())


def _digest(path):
    """目录内容哈希；跳过解释器缓存。"""
    h = hashlib.sha256()
    path = Path(path)
    for p in sorted(path.rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts or p.suffix == ".pyc":
            continue
        rel = p.relative_to(path).as_posix().encode("utf-8")
        h.update(rel)
        h.update(b"\0")
        h.update(p.read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def _is_link(path):
    try:
        return os.path.islink(path)
    except OSError:
        return False


def _remove(path):
    path = Path(path)
    if _is_link(path):
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()


def _create(source, target):
    """优先相对 symlink；失败则复制。返回实际方式。"""
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() or _is_link(target):
        _remove(target)
    try:
        rel = os.path.relpath(source, target.parent)
        os.symlink(rel, target, target_is_directory=True)
        return "symlink"
    except OSError:
        pass
    shutil.copytree(source, target, ignore=IGNORE)
    return "copy"


def _ledger(target=None):
    path = Path(target or TARGET_DIR) / ".sync.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return {}


def _write_ledger(rows, target=None):
    target_dir = Path(target or TARGET_DIR)
    target_dir.mkdir(parents=True, exist_ok=True)
    (target_dir / ".sync.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sync(root=None, write=False):
    """检查/重建项目技能投影。返回问题列表；空列表 = 通过。"""
    root = Path(root or ROOT)
    source_root = root / "skills"
    target = root / ".claude" / "skills"
    sources = skill_sources(root)
    issues = []
    if not sources:
        return [f"找不到任何技能源：{source_root}"]

    if write:
        target.mkdir(parents=True, exist_ok=True)
        rows = {}
        wanted = {p.name for p in sources}
        # 先清掉台账里已不存在的旧条目（不动 .sync.json 本身）
        for p in sorted(target.iterdir()):
            if p.name.startswith("."):
                continue
            if p.name not in wanted:
                _remove(p)
        for src in sources:
            dst = target / src.name
            want = _digest(src)
            if dst.exists() or _is_link(dst):
                try:
                    same = _digest(dst) == want
                except OSError:
                    same = False
                if not same:
                    _remove(dst)
            if not (dst.exists() or _is_link(dst)):
                method = _create(src, dst)
            else:
                method = "symlink" if _is_link(dst) else "copy"
            rows[src.name] = {
                "source": f"skills/{src.name}",
                "method": method,
                "digest": want,
            }
        _write_ledger(rows, target)
        return []

    # check

    if not target.is_dir():
        return [f"缺项目技能目录：{target}（跑 --write）"]
    ledger = _ledger(target)
    wanted = {p.name for p in sources}
    for src in sources:
        dst = target / src.name
        if not (dst.exists() or _is_link(dst)):
            issues.append(f"缺技能：{dst.relative_to(root)}")
            continue
        want = _digest(src)
        try:
            got = _digest(dst)
        except OSError as exc:
            issues.append(f"读不了技能投影：{dst.relative_to(root)}（{exc}）")
            continue
        if got != want:
            issues.append(f"技能投影已漂移：{dst.relative_to(root)}（跑 --write）")
        rec = ledger.get(src.name) or {}
        if rec.get("digest") != want:
            issues.append(f"台账未更新：{src.name}（跑 --write）")
    for p in sorted(target.iterdir()):
        if p.name.startswith("."):
            continue
        if p.name not in wanted:
            issues.append(f"多余技能投影：{p.relative_to(root)}（跑 --write 或 --clean）")
    if not (target / ".sync.json").is_file():
        issues.append(f"缺台账：{(target / '.sync.json').relative_to(root)}（跑 --write）")
    return issues


def clean(root=None):
    target = Path(root or ROOT) / ".claude" / "skills"
    if target.exists():
        shutil.rmtree(target)
        return True
    return False


def main(argv=None):
    ap = argparse.ArgumentParser(description="同步项目技能到 .claude/skills")
    ap.add_argument("--write", action="store_true", help="重建投影")
    ap.add_argument("--check", action="store_true", help="只检查（默认）")
    ap.add_argument("--clean", action="store_true", help="删除投影")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--kernel-agnostic", action="store_true",
                    help="不判断内核（默认会按 FMA_KERNEL 决定是否跳过）")
    a = ap.parse_args(argv)
    # 内核是 ZCode 时这层投影是**空转**：ZCode 不从 .claude/skills 发现技能
    #   （它读 .zcode/skills、.agents/skills，见 docs/usage/08-skills.md），
    #   而驱动本来就是直读 skills/<name>/SKILL.md。留着它只会让人以为「已经注册过了」。
    #   `--kernel-agnostic` 是给「两个内核都要用」的场景留的出口。
    if not a.kernel_agnostic and (os.environ.get("FMA_KERNEL") or "zcode").strip().lower() == "zcode":
        result = {"status": "skipped",
                  "reason": "FMA_KERNEL=zcode：ZCode 不从 .claude/skills 发现技能，投影无意义"}
        if a.json:
            _say(json.dumps(result, ensure_ascii=False))
        else:
            _say("跳过：FMA_KERNEL=zcode（要用 Claude 内核时设 FMA_KERNEL=claude 或加 --kernel-agnostic）")
        return 0
    if a.clean:
        removed = clean()
        result = {"status": "cleaned" if removed else "absent"}
        _say(json.dumps(result, ensure_ascii=False))
        return 0
    issues = sync(write=a.write)
    result = {"status": "OK" if not issues else "FAIL", "written": bool(a.write),
              "issues": issues}
    _say(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not issues else 1


if __name__ == "__main__":
    raise SystemExit(main())
