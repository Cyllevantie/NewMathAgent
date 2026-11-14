# -*- coding: utf-8 -*-
"""Atlas-side shim for the canonical data-figures composites module.

The implementation lives in ``data-figures/scripts/composites.py``.  Keeping a
second full copy here let ``import composites`` resolve to a stale module when
the atlas path came first on ``sys.path``; this shim makes both import paths
return the same module object and the same gallery bindings.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_IMPL_PATH = (Path(__file__).resolve().parents[1]
              / "data-figures" / "scripts" / "composites.py")
_spec = importlib.util.spec_from_file_location("_figure_composites_impl", _IMPL_PATH)
_impl = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("_figure_composites_impl", _impl)
_spec.loader.exec_module(_impl)

# Import machinery returns the module stored under this name; hand back the
# shared implementation so atlas callers and render_composites see one state.
sys.modules[__name__] = _impl

if __name__ == "__main__":
    raise SystemExit(_impl.main())
