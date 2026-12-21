"""Application-level path resolver for static assets, runtime bundles, and workspaces."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


def detect_app_root() -> Path:
    """Resolve the repository root from this module location."""
    return Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class AppPaths:
    """Centralized paths for application configuration, runtime binaries, and assets."""

    root: Path

    @classmethod
    def default(cls) -> AppPaths:
        """Build an AppPaths instance anchored at the repository root."""
        return cls(root=detect_app_root())

    @property
    def env_file(self) -> Path:
        return self.root / ".env"

    @property
    def config_dir(self) -> Path:
        return self.root / "config"

    @property
    def model_profile_file(self) -> Path:
        return self.config_dir / "model_profile.json"

    @property
    def model_profile_example_file(self) -> Path:
        return self.config_dir / "model_profile.json.example"

    @property
    def app_settings_file(self) -> Path:
        return self.config_dir / "app_settings.json"

    @property
    def model_cards_file(self) -> Path:
        return self.config_dir / "model_cards.json"

    @property
    def version_state_file(self) -> Path:
        return self.config_dir / "version_state.json"

    @property
    def runtime_dir(self) -> Path:
        return self.root / "runtime" / "zcode-custom"

    @property
    def custom_zcode_entry(self) -> Path:
        return self.runtime_dir / "zcode-nma.cjs"

    @property
    def builtin_provider_config(self) -> Path:
        return self.runtime_dir / "provider" / "zcode-builtin.json"

    @property
    def skills_dir(self) -> Path:
        return self.root / "skills"

    @property
    def templates_dir(self) -> Path:
        return self.root / "templates"

    @property
    def knowledge_dir(self) -> Path:
        return self.root / "knowledge"

    @property
    def workspaces_dir(self) -> Path:
        return self.root / "workspaces"

    @property
    def logs_dir(self) -> Path:
        return self.root / "logs"

    @property
    def app_log_file(self) -> Path:
        return self.logs_dir / "app.log"

    @property
    def web_dist_dir(self) -> Path:
        return self.root / "web" / "dist"

    @property
    def build_tools_dir(self) -> Path:
        return self.root / "tools" / "build_zcode_runtime"

    def contest_template_dir(self, contest_id: str) -> Path:
        """Return the directory for a specific contest template package."""
        cleaned = contest_id.strip().lower()
        if not cleaned or "/" in cleaned or "\\" in cleaned or ".." in cleaned:
            raise ValueError(f"Invalid contest template id: {contest_id!r}")
        return self.templates_dir / cleaned

    def workspace_root(self, project_id: str) -> Path:
        """Return the root folder for a workspace while rejecting traversal ids."""
        cleaned = project_id.strip()
        if not cleaned or "/" in cleaned or "\\" in cleaned or ".." in cleaned:
            raise ValueError(f"Invalid project id: {project_id!r}")
        target = (self.workspaces_dir / cleaned).resolve()
        ws_base = self.workspaces_dir.resolve()
        if target == ws_base or ws_base not in target.parents:
            raise ValueError(f"Project path escapes workspaces root: {project_id!r}")
        return target
