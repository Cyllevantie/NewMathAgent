"""Tests for rotating file logging, request ID correlation, and exception tracebacks."""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi.testclient import TestClient

from api.app import create_app
from core.contracts.app_paths import AppPaths
from core.logging_setup import close_logging_handlers, configure_logging


def test_exception_writes_traceback_to_rotating_app_log(tmp_path: Path, monkeypatch) -> None:
    """Triggering an exception in api/core writes a traceback entry into logs/app.log with request ID."""
    monkeypatch.setenv("NMA_LOG_LEVEL", "DEBUG")
    paths = AppPaths(root=tmp_path / "app")
    app = create_app(paths)
    try:
        with TestClient(app) as client:
            # Trigger model_config/test failure through HTTP so request ID and traceback land in logs/app.log.
            class _Boom:
                def __init__(self, *args, **kwargs):
                    raise RuntimeError("boom_for_log_verification")

            monkeypatch.setattr("core.runner.zcode_runner.ZCodeRunner", _Boom)
            resp = client.post(
                "/api/model_config/test",
                headers={"X-Request-ID": "req-log-test-1"},
                json={
                    "baseUrl": "https://api.example.com",
                    "apiType": "anthropic-messages",
                    "modelId": "claude-sonnet-5",
                    "apiKey": "sk-test",
                },
            )
            assert resp.status_code == 200
            assert resp.headers.get("X-Request-ID") == "req-log-test-1"

        assert paths.app_log_file.is_file()
        log_text = paths.app_log_file.read_text(encoding="utf-8")
        assert "[req=req-log-test-1]" in log_text
        assert "Traceback (most recent call last):" in log_text
        assert "boom_for_log_verification" in log_text
    finally:
        close_logging_handlers()


def test_logging_rotates_when_max_bytes_exceeded(tmp_path: Path) -> None:
    """RotatingFileHandler rotates logs/app.log into app.log.1 once max_bytes is exceeded."""
    paths = AppPaths(root=tmp_path / "rot")
    log_path = configure_logging(paths, level="INFO", max_bytes=1024, backup_count=2)
    try:
        log = logging.getLogger("core.test_rotation")
        for i in range(40):
            log.info("rotation payload line %03d %s", i, "x" * 80)
        assert log_path.is_file()
        assert log_path.with_name("app.log.1").is_file()
    finally:
        close_logging_handlers()
