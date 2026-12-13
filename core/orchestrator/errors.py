"""Shared orchestrator exception types kept leaf-level to avoid intra-package cycles."""

from __future__ import annotations


class UnitCancelledError(RuntimeError):
    """Raised when an active unit execution is stopped by a cancellation request."""
