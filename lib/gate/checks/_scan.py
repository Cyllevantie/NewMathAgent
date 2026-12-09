# -*- coding: utf-8 -*-
"""检查器共用的扫描面：按目录/后缀取文件，跳过运行期与历史目录。

跳过名单是**固定的**：扫描面一旦依赖调用者的 cwd 或环境，同一个工作区会给出两种结果。
"""
from __future__ import annotations

from pathlib import Path

SKIP_DIRS = {"__pycache__", ".git", "node_modules", "tmp", "_tmp", "cache",
             "vendor", ".venv", "venv", "site-packages"}


def walk(root, patterns, suffixes=None):
    """Yield existing files under root matching any glob, skipping SKIP_DIRS."""
    root = Path(root)
    seen, out = set(), []
    for pattern in patterns:
        for path in root.glob(pattern):
            if not path.is_file():
                continue
            rel = path.relative_to(root)
            if any(part in SKIP_DIRS for part in rel.parts):
                continue
            if suffixes and path.suffix.lower() not in suffixes:
                continue
            key = rel.as_posix()
            if key in seen:
                continue
            seen.add(key)
            out.append(path)
    return sorted(out)
