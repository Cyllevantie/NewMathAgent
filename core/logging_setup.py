"""Structured application logging with rotating file output and per-request correlation IDs."""

from __future__ import annotations

import contextvars
import logging
import os
import threading
from logging.handlers import RotatingFileHandler
from pathlib import Path

from core.contracts.app_paths import AppPaths

request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("nma_request_id", default="-")

_MANAGED_LOGGERS: tuple[str, ...] = ("api", "core", "runtime")
_HANDLER_MARKER = "_nma_rotating_handler"
_CONFIG_LOCK = threading.Lock()
_ACTIVE_HANDLERS: list[RotatingFileHandler] = []


class _RequestIdFilter(logging.Filter):
    """Attach the active request or run correlation ID to every log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        if not hasattr(record, "request_id"):
            record.request_id = request_id_var.get()
        return True


def _resolve_level(level: str | int | None) -> int:
    if isinstance(level, int):
        return level
    raw = str(level or os.environ.get("NMA_LOG_LEVEL") or "INFO").strip().upper()
    return getattr(logging, raw, logging.INFO)


def close_logging_handlers() -> None:
    """Detach and close all managed rotating file handlers."""
    with _CONFIG_LOCK:
        for name in _MANAGED_LOGGERS:
            logger = logging.getLogger(name)
            for handler in list(logger.handlers):
                if getattr(handler, _HANDLER_MARKER, False):
                    logger.removeHandler(handler)
        for handler in _ACTIVE_HANDLERS:
            try:
                handler.flush()
                handler.close()
            except OSError:
                pass
        _ACTIVE_HANDLERS.clear()


def configure_logging(
    app_paths: AppPaths | None = None,
    *,
    level: str | int | None = None,
    max_bytes: int = 5 * 1024 * 1024,
    backup_count: int = 5,
) -> Path:
    """Configure RotatingFileHandler at logs/app.log for api/core/runtime loggers."""
    paths = app_paths or AppPaths.default()
    log_file = paths.app_log_file
    log_file.parent.mkdir(parents=True, exist_ok=True)
    numeric_level = _resolve_level(level)

    with _CONFIG_LOCK:
        for name in _MANAGED_LOGGERS:
            logger = logging.getLogger(name)
            for existing in list(logger.handlers):
                if getattr(existing, _HANDLER_MARKER, False):
                    logger.removeHandler(existing)
        for old in _ACTIVE_HANDLERS:
            try:
                old.flush()
                old.close()
            except OSError:
                pass
        _ACTIVE_HANDLERS.clear()

        handler = RotatingFileHandler(
            str(log_file),
            maxBytes=max(1024, int(max_bytes)),
            backupCount=max(1, int(backup_count)),
            encoding="utf-8",
            delay=True,
        )
        setattr(handler, _HANDLER_MARKER, True)
        handler.setLevel(numeric_level)
        handler.setFormatter(
            logging.Formatter(
                fmt="%(asctime)s %(levelname)s [%(name)s] [req=%(request_id)s] %(message)s",
                datefmt="%Y-%m-%dT%H:%M:%S%z",
            )
        )
        handler.addFilter(_RequestIdFilter())
        _ACTIVE_HANDLERS.append(handler)

        for name in _MANAGED_LOGGERS:
            logger = logging.getLogger(name)
            logger.setLevel(numeric_level)
            logger.addHandler(handler)

    return log_file
