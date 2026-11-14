#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Retired: the bundle -> starter-spec path is gone.

④ delivers facts and structures (``DATA_MANIFEST v2`` + ``CLAIMS``); ⑦ builds
specs from ``figure_map`` through ``director/build_specs.py``.  Keeping a second
starter path made the old ④-owned visual contract the easier route, so callers
now get a hard error instead of a silently regenerated legacy spec.
"""
from __future__ import annotations

import sys

MESSAGE = ("旧 bundle→spec 路径已退役：④ 只交 DATA_MANIFEST v2 / CLAIMS；"
           "⑦ 用 director/build_specs.py 从 figure_map 生成 spec")


def build(*args, **kwargs):
    raise RuntimeError(MESSAGE)


def ensure_spec(*args, **kwargs):
    raise RuntimeError(MESSAGE)


def spec_from_entry(*args, **kwargs):
    raise RuntimeError(MESSAGE)


def main(argv=None) -> int:
    print(MESSAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
