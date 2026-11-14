# -*- coding: utf-8 -*-
"""Generic, contract-driven checks for coordinates, events, delivery, claims,
physical constraints and figure semantics.  Problem-specific values live in
``reports/PROBLEM_CONTRACT.json``; see docs/PROBLEM_CONTRACT.md."""
from .core import (CONTRACT_REL, ENABLED_REL, STAGES, enabled, floor,
                   hard_problems, load, paper_text, problems, validate)

__all__ = ["CONTRACT_REL", "ENABLED_REL", "STAGES", "enabled", "floor",
           "hard_problems", "load", "paper_text", "problems", "validate"]
