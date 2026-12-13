"""Compatibility factory mounting WorkflowService and RunCoordinator onto FastAPI app.state."""

from __future__ import annotations

from typing import Any

from api.services.run_coordinator import DEFAULT_CONFIRM_TIMEOUT_S, RunCoordinator
from api.services.sse_hub import SSEHub
from api.services.workflow_service import WorkflowService
from core.contracts.app_paths import AppPaths
from core.orchestrator.engine import OrchestratorEngine
from core.patch.assistant import WorkspaceAssistant
from core.patch.discussion_agent import DiscussionSubAgent
from core.patch.focus_patch import FocusPatchEngine
from core.workspace.manager import WorkspaceManager


def build_workflow_service(
    app_paths: AppPaths,
    workspace_manager: WorkspaceManager,
    sse_hub: SSEHub,
    *,
    confirm_timeout_s: float = DEFAULT_CONFIRM_TIMEOUT_S,
) -> WorkflowService:
    """Create a typed WorkflowService wired to a RunCoordinator with patchable factories."""
    coordinator = RunCoordinator(workspace_manager, sse_hub, confirm_timeout_s=confirm_timeout_s)
    return WorkflowService(
        app_paths,
        workspace_manager,
        sse_hub,
        coordinator=coordinator,
        engine_factory=lambda: OrchestratorEngine,
        focus_patch_factory=lambda: FocusPatchEngine,
        assistant_factory=lambda: WorkspaceAssistant,
        discussion_factory=lambda: DiscussionSubAgent,
    )


def build_default_workflow_hooks(
    app_paths: AppPaths,
    workspace_manager: WorkspaceManager,
    sse_hub: SSEHub,
) -> dict[str, Any]:
    """Build workflow hook callbacks backed by WorkflowService for app.state.workflow_hooks."""
    service = build_workflow_service(app_paths, workspace_manager, sse_hub)
    hooks = service.as_hook_dict()
    hooks["_service"] = service
    return hooks


__all__ = [
    "DiscussionSubAgent",
    "FocusPatchEngine",
    "OrchestratorEngine",
    "RunCoordinator",
    "WorkspaceAssistant",
    "WorkflowService",
    "build_default_workflow_hooks",
    "build_workflow_service",
]
