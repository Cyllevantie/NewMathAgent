"""Thin compatibility facade re-exporting figure history, mechanism dual-vector studio, and single-figure regeneration."""

from __future__ import annotations

from core.figures.figure_history import (
    _figure_state_lock,
    candidates_root,
    ensure_initial_history_snapshot,
    list_figure_candidates,
    paper_look_path,
    record_workbench_history_version,
    studio_root,
    switch_figure_candidate,
)
from core.figures.figure_regen import (
    _is_diagram_figure,
    _regenerate_standard_matplotlib_version,
    regenerate_single_figure_version,
)
from core.figures.mechanism_studio import (
    ARTIST_DISALLOWED_TOOLS,
    _model_id_has_strong_vision,
    _model_id_supports_vision,
    _route_has_strong_vision,
    _route_supports_vision_image,
    run_mechanism_parallel,
    run_parallel_artists,
)

__all__ = [
    "ARTIST_DISALLOWED_TOOLS",
    "_figure_state_lock",
    "_is_diagram_figure",
    "_model_id_has_strong_vision",
    "_model_id_supports_vision",
    "_regenerate_standard_matplotlib_version",
    "_route_has_strong_vision",
    "_route_supports_vision_image",
    "candidates_root",
    "ensure_initial_history_snapshot",
    "list_figure_candidates",
    "paper_look_path",
    "record_workbench_history_version",
    "regenerate_single_figure_version",
    "run_mechanism_parallel",
    "run_parallel_artists",
    "studio_root",
    "switch_figure_candidate",
]
