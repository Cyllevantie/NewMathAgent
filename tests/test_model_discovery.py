"""Tests for 5-protocol model discovery without disk persistence."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from api.app import create_app
from api.services.model_discovery import discover_models
from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ProxyConfig


class _MultiProtocolMockServer:
    """Local HTTP server simulating OpenAI, Anthropic (Bearer-only relay), and Gemini model endpoints."""

    def __init__(self, *, anthropic_require_bearer: bool = False) -> None:
        self.anthropic_require_bearer = anthropic_require_bearer
        self.calls: list[dict[str, Any]] = []
        self._lock = threading.Lock()
        outer = self

        class _H(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
                hdrs = {k.lower(): v for k, v in self.headers.items()}
                with outer._lock:
                    outer.calls.append({"path": self.path, "headers": hdrs})

                if self.path == "/v1/models":
                    if "anthropic-version" in hdrs:
                        if outer.anthropic_require_bearer and not hdrs.get("authorization", "").startswith("Bearer "):
                            self._send(401, {"error": "bearer required"})
                            return
                        self._send(
                            200,
                            {
                                "data": [
                                    {"id": "deepseek-v4.1-flash", "display_name": "DeepSeek V4.1 Flash"},
                                    {"id": "claude-sonnet-5", "display_name": "Claude Sonnet 5"},
                                ]
                            },
                        )
                        return
                    if hdrs.get("authorization") != "Bearer sk-test-key":
                        self._send(401, {"error": "unauthorized"})
                        return
                    self._send(200, {"data": [{"id": "gpt-5.6"}, {"id": "deepseek-v4.1-flash"}]})
                    return

                if self.path == "/v1beta/models":
                    if "key=" in self.path:
                        self._send(400, {"error": "key must not be in query string"})
                        return
                    if hdrs.get("x-goog-api-key") != "sk-test-key":
                        self._send(401, {"error": "missing x-goog-api-key"})
                        return
                    self._send(
                        200,
                        {
                            "models": [
                                {"name": "models/gemini-4-neon", "displayName": "Gemini 4 Neon"},
                                {"name": "models/gemini-4-carbon", "displayName": "Gemini 4 Carbon"},
                            ]
                        },
                    )
                    return

                self._send(404, {"error": f"unexpected path {self.path}"})

            def _send(self, code: int, body: dict[str, Any]) -> None:
                raw = json.dumps(body).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                return

        self._srv = ThreadingHTTPServer(("127.0.0.1", 0), _H)
        self.base_url = f"http://127.0.0.1:{self._srv.server_address[1]}"
        self._thread = threading.Thread(target=self._srv.serve_forever, daemon=True)

    def __enter__(self) -> _MultiProtocolMockServer:
        self._thread.start()
        return self

    def __exit__(self, *args: object) -> None:
        self._srv.shutdown()
        self._srv.server_close()


def test_discover_models_all_five_protocols_and_url_normalization() -> None:
    """Verify OpenAI, Anthropic (with Bearer fallback), and Gemini protocols plus /v1 deduplication."""
    direct = ProxyConfig(mode="direct")

    with _MultiProtocolMockServer(anthropic_require_bearer=True) as srv:
        # 1. OpenAI chat completions (even when base_url already ends with /v1 -> no /v1/v1)
        r_chat = discover_models(
            base_url=f"{srv.base_url}/v1",
            api_type="openai-chat-completions",
            api_key="sk-test-key",
            proxy=direct,
        )
        assert r_chat.ok is True
        assert r_chat.endpoint == f"{srv.base_url}/v1/models"
        assert [m.id for m in r_chat.models] == ["deepseek-v4.1-flash", "gpt-5.6"]
        ds = next(m for m in r_chat.models if m.id == "deepseek-v4.1-flash")
        assert ds.supported_levels == ["disabled", "low", "high", "max"]

        # 2. OpenAI responses
        r_resp = discover_models(
            base_url=srv.base_url,
            api_type="openai-responses",
            api_key="sk-test-key",
            proxy=direct,
        )
        assert r_resp.ok is True
        assert len(r_resp.models) == 2

        # 3. Anthropic messages: x-api-key fails 401 -> automatic Bearer fallback succeeds
        r_anth = discover_models(
            base_url=srv.base_url,
            api_type="anthropic-messages",
            api_key="sk-test-key",
            proxy=direct,
        )
        assert r_anth.ok is True
        assert r_anth.auth_mode == "bearer_fallback"
        assert [m.id for m in r_anth.models] == ["claude-sonnet-5", "deepseek-v4.1-flash"]

        # 4 & 5. Google generative AI & interactions: key via x-goog-api-key header only
        for proto in ("google-generative-ai", "google-interactions"):
            r_g = discover_models(
                base_url=srv.base_url,
                api_type=proto,  # type: ignore[arg-type]
                api_key="sk-test-key",
                proxy=direct,
            )
            assert r_g.ok is True
            assert [m.id for m in r_g.models] == ["gemini-4-carbon", "gemini-4-neon"]

        # Verify no request ever put an API key in the query string
        assert all("sk-test-key" not in c["path"] for c in srv.calls)


def test_discover_models_endpoint_never_writes_env_or_profile(tmp_path: Path) -> None:
    """Verify POST /api/model_config/models leaves .env and model_profile.json untouched."""
    paths = AppPaths(root=tmp_path)
    app = create_app(paths)
    client = TestClient(app)

    with _MultiProtocolMockServer(anthropic_require_bearer=False) as srv:
        resp = client.post(
            "/api/model_config/models",
            json={
                "baseUrl": srv.base_url,
                "apiType": "anthropic-messages",
                "apiKey": "sk-ephemeral-never-save",
                "proxy": {"mode": "direct"},
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["ok"] is True
        assert body["auth_mode"] == "x-api-key"
        assert any(m["id"] == "deepseek-v4.1-flash" for m in body["models"])

    assert not paths.env_file.exists()
    assert not paths.model_profile_file.exists()


def test_discover_models_anthropic_subpath_404_falls_back_to_same_origin_v1_models() -> None:
    """When /anthropic/v1/models returns 404 (e.g. DeepSeek Anthropic adapter), fall back to same-origin /v1/models."""
    direct = ProxyConfig(mode="direct")
    with _MultiProtocolMockServer(anthropic_require_bearer=False) as srv:
        # _MultiProtocolMockServer returns 404 for /anthropic/v1/models and 200 for /v1/models with Bearer auth.
        result = discover_models(
            base_url=f"{srv.base_url}/anthropic",
            api_type="anthropic-messages",
            api_key="sk-test-key",
            proxy=direct,
        )
        assert result.ok is True
        assert result.endpoint == f"{srv.base_url}/v1/models"
        assert result.auth_mode == "bearer_sibling_fallback"
        assert [m.id for m in result.models] == ["deepseek-v4.1-flash", "gpt-5.6"]
        assert [c["path"] for c in srv.calls] == ["/anthropic/v1/models", "/v1/models"]

