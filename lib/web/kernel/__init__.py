# -*- coding: utf-8 -*-
"""The project's ZCode CLI integration."""
from __future__ import annotations

from . import base
from .zcode import ZCodeKernel


def get_kernel() -> ZCodeKernel:
    """Create the only supported model-execution kernel."""
    return ZCodeKernel()


def available() -> dict:
    """Report the ZCode launcher available to this project."""
    kernel = get_kernel()
    try:
        executable = kernel.find_executable()
    except Exception as exc:  # noqa: BLE001 - diagnostics must remain reportable
        return {"zcode": {"ok": False, "exe": None,
                          "error": f"{type(exc).__name__}: {exc}"}}
    resolver = getattr(kernel, "_resolve_launcher", None)
    row = {"ok": bool(executable), "exe": executable}
    if callable(resolver):
        try:
            row["launcher"] = [str(item) for item in resolver()]
        except Exception:
            pass
    return {"zcode": row}


__all__ = ["base", "ZCodeKernel", "get_kernel", "available"]
