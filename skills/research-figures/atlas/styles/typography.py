# -*- coding: utf-8 -*-
"""The only shared style file: font family and font sizes.

Every figure keeps colors, line widths, canvas, colormaps and 3D settings in
its own ``figure.py``.  Typography is shared so the whole library can be
re-fonted in one place.
"""
from __future__ import annotations

import json
from pathlib import Path

_PATH = Path(__file__).resolve().with_name("typography.json")
TYPOGRAPHY = json.loads(_PATH.read_text(encoding="utf-8-sig"))
