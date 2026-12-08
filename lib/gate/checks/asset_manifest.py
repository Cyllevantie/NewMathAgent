# -*- coding: utf-8 -*-
r"""资产清单：把「盘上都有」升级成「字节也没变」。

为什么需要：只数文件在不在，改坏一个字节仍然全绿 —— 而 atlas 的 142 个 figure.py 是
手写资产，被顺手改掉不会有任何信号。清单用 sha256 钉住字节，改了就红。

不收录 `example.png`：它是 `figure.py` 用 `savefig` 原地生成的产物，每次合法重绘都会变；
钉住它只会让「正常出图」被误报成「资产被改」。

换行口径：文本文件按 LF 归一后再算哈希（见 TEXT_SUFFIXES）。工作区的 core.autocrlf
会影响 checkout 出来的换行，不归一会让同一份资产在不同机器上得出两个哈希。

用法：
  `python -m lib.gate.checks.asset_manifest --root .`                 校验找到的所有清单
  `python -m lib.gate.checks.asset_manifest --root . --write skills/...`  重写该目录的清单
退出码：0 = 全部对得上；1 = 有缺失/被改；2 = 没有找到 MANIFEST.sha256。
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

from ._scan import SKIP_DIRS

MANIFEST = "MANIFEST.sha256"
TEXT_SUFFIXES = {".py", ".json", ".md", ".tex", ".txt", ".sh", ".cfg", ".yml", ".yaml"}
#: figure.py 的 savefig 会原地重写 example.png（atlas 的 figure.py:195/291 一类写法），
#: 它是**生成物**不是手写资产 —— 钉住它会让每次合法出图都被判「被改过」。
GENERATED_NAMES = {"example.png"}


def digest(path):
    """Return the sha256 of one file, normalizing CRLF for text suffixes."""
    payload = path.read_bytes()
    if path.suffix.lower() in TEXT_SUFFIXES:
        payload = payload.replace(b"\r\n", b"\n")
    return hashlib.sha256(payload).hexdigest()


def entries_of(directory, patterns=("**/*",)):
    """Return {relpath: sha256} for the files this manifest should cover."""
    out = {}
    for pattern in patterns:
        for path in sorted(directory.glob(pattern)):
            if not path.is_file() or path.name == MANIFEST or path.name in GENERATED_NAMES:
                continue
            rel = path.relative_to(directory)
            if any(part in SKIP_DIRS for part in rel.parts):
                continue
            out[rel.as_posix()] = digest(path)
    return out


def write_manifest(directory, patterns=("**/*",)):
    """Write MANIFEST.sha256 into directory; return the number of entries."""
    directory = Path(directory)
    table = entries_of(directory, patterns)
    body = "".join(f"{value}  {key}\n" for key, value in sorted(table.items()))
    (directory / MANIFEST).write_text(body, encoding="utf-8", newline="\n")
    return len(table)


def parse_manifest(path):
    """Return (entries, unreadable lines) for one manifest file."""
    table, bad = {}, []
    for number, line in enumerate(path.read_text(encoding="utf-8", errors="replace").split("\n"), 1):
        if not line.strip():
            continue
        parts = line.split("  ", 1)
        if len(parts) != 2 or len(parts[0]) != 64:
            bad.append(f"第 {number} 行形状不对：{line[:60]}")
            continue
        table[parts[1].strip()] = parts[0].strip().lower()
    return table, bad


def verify(manifest, strict=False):
    """Return (problems, extras) for one manifest against the files beside it.

    extras = 盘上有、清单里没有的文件。默认只提示（新增文件通常是合法的），
    strict 时并入 problems —— 那时清单宣称的是「完备」，多一个就是漂移。
    """
    directory = manifest.parent
    table, bad = parse_manifest(manifest)
    problems = list(bad)
    for rel, want in sorted(table.items()):
        target = directory / rel
        if not target.is_file():
            problems.append(f"缺文件：{rel}")
            continue
        got = digest(target)
        if got != want:
            problems.append(f"被改过：{rel}（期望 {want[:12]}… 实际 {got[:12]}…）")
    covered = set(table)
    extras = [rel for rel in entries_of(directory) if rel not in covered]
    if strict:
        problems.extend(f"清单外的文件：{rel}" for rel in extras)
    return problems, extras


def find_manifests(root):
    """Return every MANIFEST.sha256 under root, skipping runtime and VCS directories."""
    root = Path(root)
    found = []
    for path in sorted(root.rglob(MANIFEST)):
        rel = path.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        found.append(path)
    return found


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="资产清单校验/生成")
    ap.add_argument("--root", default=".", help="项目根")
    ap.add_argument("--write", nargs="+", default=None,
                    help="重写这些目录（相对 --root）的清单；不给 --write 就不写，给了就至少要一个目录")
    ap.add_argument("--strict", action="store_true", help="清单外的文件也算问题")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    if args.write is not None:
        for item in args.write:
            target = (root / item).resolve()
            if not target.is_dir():
                print(f"✗ 不是目录：{target}")
                return 1
            count = write_manifest(target)
            print(f"已写 {target / MANIFEST}（{count} 条）")
        return 0
    manifests = find_manifests(root)
    if not manifests:
        print(f"跳过：{root} 下没有 {MANIFEST}")
        return 2
    failed = 0
    for manifest in manifests:
        rel = manifest.relative_to(root).as_posix()
        try:
            problems, extras = verify(manifest, strict=args.strict)
        except OSError as exc:
            failed += 1
            print(f"✗ {rel}：读不了（{exc}）")
            continue
        if problems:
            failed += 1
            print(f"✗ {rel}：{len(problems)} 条")
            for item in problems[:12]:
                print("    " + item)
        else:
            print(f"✓ {rel}")
        for item in extras:
            print("    · 清单外的文件：" + item)
    if failed:
        print(f"\n{failed} 份清单对不上。修法：确认改动是有意的，再跑 --write <目录> 刷新清单。")
        return 1
    print(f"\n资产清单通过（{len(manifests)} 份）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
