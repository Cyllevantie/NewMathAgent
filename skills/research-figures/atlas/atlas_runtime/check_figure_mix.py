# -*- coding: utf-8 -*-
"""Compatibility wrapper for the data-figures figure-mix checker."""
from __future__ import annotations

import importlib.util
from pathlib import Path

_MAIN = (Path(__file__).resolve().parents[2]
         / "data-figures" / "scripts" / "check_figure_mix.py")


def _load():
    spec = importlib.util.spec_from_file_location("_fma_check_figure_mix", _MAIN)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_impl = _load()


def __getattr__(name):
    return getattr(_impl, name)


def check(root):
    return _impl.check(root)


def duplicate_ids(root):
    return _impl.duplicate_ids(root)


def duplicate_panel_map(root):
    return _impl.duplicate_panel_map(root)


def main(argv=None):
    return _impl.main(argv)


if __name__ == "__main__":
    raise SystemExit(_impl.main())
