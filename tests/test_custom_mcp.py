"""Regression coverage for local MCP imports and stage routing."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

from api.app import create_app
from core.contracts.app_paths import AppPaths
from core.mcp_bridge.server import build_zcode_mcp_entry
from core.runner.custom_mcp import load_servers

BASE = "/api/studio/mcp"


def _send_file(client, endpoint, name, text, revision=None):
    return client.post(
        BASE + endpoint,
        files={"file": (name, text.encode("utf-8"))},
        data={"revision": revision} if revision is not None else None,
    )


def test_import_does_not_replace_or_enable_existing_services(tmp_path: Path):
    paths = AppPaths(tmp_path)
    client = TestClient(create_app(paths))
    existing = {"name": "research", "type": "stdio", "command": "python", "env": {"TOKEN": "saved-private-value"}}
    assert client.post(BASE, json={"revision": 0, "server": existing}).status_code == 200

    content = """
    {
      // VS Code-style config
      "servers": {
        "Research": {"command": "npx", "args": ["replace"]},
        "matlab": {"command": "program"},
        "local-data": {"command": "python", "args": ["-m", "files", "foo//bar", ","], "enabled": true,},
        "remote-data": {
          "type": "streamable-http",
          "url": "https://example.test/mcp",
          "headers": {"Authorization": "Bearer private-value"}
        },
      },
    }
    """
    preview = _send_file(client, "/import/preview", "mcp.jsonc", content)
    assert preview.is_success, preview.text
    assert "private-value" not in preview.text
    assert [x["name"] for x in preview.json()["servers"]] == ["local-data", "remote-data"]
    assert {x["name"] for x in preview.json()["issues"]} == {"matlab", "Research"}
    assert load_servers(paths).revision == 1
    result = _send_file(client, "/import", "mcp.jsonc", content, preview.json()["revision"])
    assert result.is_success, result.text
    assert result.json()["imported"] == 2
    assert not any(row["enabled"] for row in result.json()["servers"])
    assert "private-value" not in result.text
    assert load_servers(paths).servers[1].args == ["-m", "files", "foo//bar", ","]
    assert load_servers(paths).servers[0].env["TOKEN"] == "saved-private-value"
    assert _send_file(client, "/import", "mcp.jsonc", content, 1).status_code == 409
    assert _send_file(client, "/import/preview", "mcp.json", '{"servers":{"duplicate":{}, "duplicate":{}}}').status_code == 422


def test_toml_credentials_and_stages_reach_runtime(tmp_path: Path, monkeypatch):
    paths = AppPaths(tmp_path)
    client = TestClient(create_app(paths))
    work = paths.workspaces_dir / "sandbox"
    content = '\ufeff[mcp_servers.lab]\nurl = "http://127.0.0.1:8765/mcp"\nbearer_token_env_var = "QA_MCP_TOKEN"\n'
    result = _send_file(client, "/import", "config.toml", content, 0)
    assert result.is_success, result.text
    assert result.json()["servers"][0]["headers"] == {"Authorization": None}
    change = {"revision": 1, "enabled": True}
    monkeypatch.delenv("QA_MCP_TOKEN", raising=False)
    assert client.put(BASE + "/lab/enabled", json=change).status_code == 422
    monkeypatch.setenv("QA_MCP_TOKEN", "example-token")
    assert client.put(BASE + "/lab/enabled", json=change).is_success
    for stage in ["U1", "U2", "U3", "U4", "U5"]:
        entries = build_zcode_mcp_entry(unit=stage, workspace_root=work, app_paths=paths)
        assert f"nma_{stage.lower()}" in entries
        assert ("lab" in entries) == (stage == "U3")
        if stage == "U3":
            assert entries["lab"]["headers"] == {"Authorization": "Bearer example-token"}
    entries = build_zcode_mcp_entry(unit="U3", workspace_root=work, app_paths=paths, include_custom=False)
    assert "lab" not in entries
    assert client.delete(BASE + "/lab?revision=2").is_success
    assert load_servers(paths).servers == []


def test_change_endpoint_requires_credential_replacement_and_disables_connection(tmp_path: Path):
    paths = AppPaths(tmp_path)
    client = TestClient(create_app(paths))
    server = {"name": "remote", "type": "http", "url": "https://old.example/mcp", "headers": {"Authorization": "saved"}}
    assert client.post(BASE, json={"revision": 0, "server": server}).is_success
    assert client.put(BASE + "/remote/enabled", json={"revision": 1, "enabled": True}).is_success
    stored = client.get(BASE).json()["servers"][0]
    stored.pop("enabled")
    stage_edit = {"revision": 2, "server": {**stored, "stages": ["U1", "U4"]}}
    assert client.put(BASE + "/remote", json=stage_edit).json()["servers"][0]["enabled"]
    replacement = {"revision": 3, "server": {**stored, "url": "https://new.example/mcp"}}
    assert client.put(BASE + "/remote", json=replacement).status_code == 422
    assert load_servers(paths).servers[0].headers == {"Authorization": "saved"}
    replacement["server"]["headers"] = {"Authorization": "new"}
    result = client.put(BASE + "/remote", json=replacement)
    assert result.is_success, result.text
    assert result.json()["servers"][0]["enabled"] is False
    assert load_servers(paths).servers[0].headers == {"Authorization": "new"}


def test_malformed_config_is_preserved_and_builtin_bridge_still_operates(tmp_path: Path):
    paths = AppPaths(tmp_path)
    client = TestClient(create_app(paths))
    paths.config_dir.mkdir(exist_ok=True)
    file = paths.config_dir / "mcp_servers.json"
    file.write_text(json.dumps({"servers": [{"name": "unknown"}]}), encoding="utf-8")
    snapshot = file.read_bytes()
    assert client.get(BASE).status_code == 409
    assert set(build_zcode_mcp_entry(unit="U4", workspace_root=tmp_path, app_paths=paths)) == {"nma_u4"}
    assert file.read_bytes() == snapshot
