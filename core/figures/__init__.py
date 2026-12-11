"""Three-track academic figure factory, template matching, visual inspection, and single-figure custody."""

from core.figures.checker import FigureCheckResult, inspect_figure
from core.figures.custody import SandboxRedrawHandle, adopt_sandbox_figure, start_figure_sandbox
from core.figures.figure_match import TemplateMatch, load_recipes, load_templates, rank_templates
from core.figures.html_export import HtmlExportResult, check_pdf_geometry, export_html_to_pdf
from core.figures.plot_utils import (
    ACADEMIC_PALETTES,
    auto_extrema,
    auto_legend,
    auto_stat_note,
    auto_zoom,
    declutter_axes,
    get_palette,
    highlight_method,
    save_academic_figure,
    set_paper_placement,
    threshold_band,
    vector_heatmap,
)
from core.figures.vision_ledger import VisionLedger

__all__ = [
    "ACADEMIC_PALETTES",
    "FigureCheckResult",
    "HtmlExportResult",
    "SandboxRedrawHandle",
    "TemplateMatch",
    "VisionLedger",
    "adopt_sandbox_figure",
    "auto_extrema",
    "auto_legend",
    "auto_stat_note",
    "auto_zoom",
    "check_pdf_geometry",
    "declutter_axes",
    "export_html_to_pdf",
    "get_palette",
    "highlight_method",
    "inspect_figure",
    "load_recipes",
    "load_templates",
    "rank_templates",
    "save_academic_figure",
    "set_paper_placement",
    "start_figure_sandbox",
    "threshold_band",
    "vector_heatmap",
]
