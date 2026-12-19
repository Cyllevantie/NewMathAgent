"""Regression: layout-only float glue must not count as numeric prose drift.

U5's layout pass legitimately adds ``\\needspace`` before an equation and
rebalances float-page glue with ``\\@fptop``/``\\@fpsep``.  The drift checker
used to keep those commands in the normalized text, so any digit in them was
reported as a ``numeric_literal`` change and ``layout_drift_diff`` failed.
"""

from __future__ import annotations

from lib.publication.layout_review import _tex_normal_form

BASE = r"""\begin{equation}
x = 1
\end{equation}
"""

LAYOUT_ONLY = BASE + r"""
\makeatletter
\setlength{\@fptop}{0pt}
\setlength{\@fpsep}{\floatsep}
\makeatother
\needspace{7\baselineskip}
"""


def test_float_glue_and_needspace_are_layout() -> None:
    assert _tex_normal_form(BASE) == _tex_normal_form(LAYOUT_ONLY)


def test_real_numeric_edit_still_differs() -> None:
    changed = BASE.replace("x = 1", "x = 2") + LAYOUT_ONLY
    assert _tex_normal_form(BASE) != _tex_normal_form(changed)
