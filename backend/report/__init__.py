"""Module Report (F15) : generation du rapport d'inspection PDF (tuiles signalees, notes, priorite, planning, sources)."""

from backend.report.e3_blocks import (
    e3_report_blocks,
    extraction_report_block,
    planning_report_block,
    priority_report_block,
)

__all__ = [
    "e3_report_blocks",
    "extraction_report_block",
    "planning_report_block",
    "priority_report_block",
]
