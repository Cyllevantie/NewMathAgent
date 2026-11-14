# -*- coding: utf-8 -*-
"""Atlas adapter for the single studio implementation.

The 122 templates and the data-figures scripts share one 4k-line studio.  The
implementation lives in ``data-figures/scripts/studio.py``; this module binds
the atlas visualization backend (``atlas_lib``) and the atlas style assets at
import time, then re-exports the same module object.

Keep new drawing code in the shared implementation, not here.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_ATLAS_ROOT = Path(__file__).resolve().parents[1]          # .../atlas
_IMPL_PATH = _ATLAS_ROOT.parent / "data-figures" / "scripts" / "studio.py"

for _path in (str(_ATLAS_ROOT), str(_IMPL_PATH.parent)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

_spec = importlib.util.spec_from_file_location("_figure_studio_impl", _IMPL_PATH)
_impl = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("_figure_studio_impl", _impl)
_spec.loader.exec_module(_impl)

from atlas_lib.visualization import charts as _atlas_charts  # noqa: E402
from atlas_lib.visualization.export import export as _atlas_export  # noqa: E402
from atlas_runtime import resolve_context as _atlas_context  # noqa: E402

_impl.charts = _atlas_charts
_impl._export = _atlas_export
_impl._resolve = _atlas_context.resolve
_impl.PROJECT_ROOT = _ATLAS_ROOT


def _atlas_asset_sources(ctx):
    """The atlas backend used these assets, not the data-figures copies."""
    return (
        "skills/research-figures/atlas/atlas_runtime/studio.py",
        "skills/research-figures/atlas/atlas_runtime/resolve_context.py",
        "skills/research-figures/atlas/atlas_lib/visualization/charts.py",
        "skills/research-figures/atlas/config/visualization.json",
        "skills/research-figures/atlas/assets/style.tokens.json",
        f"skills/research-figures/atlas/assets/labels.{ctx.language}.json",
    )


_impl._asset_sources = _atlas_asset_sources

# Import machinery returns the module stored under this name; hand back the
# shared implementation so atlas templates and director.render_panels see one
# module state (including FIGURE_VARIANT and charts._DEFAULT_SETTINGS).
sys.modules[__name__] = _impl
