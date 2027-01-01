"""One-folder-per-workspace lifecycle manager with upload validation and raw-data SHA256 lock."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shutil
import stat
import subprocess
import sys
import uuid
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable, Sequence

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import (
    ConfirmMode,
    ContestProfile,
    DecisionsLedger,
    DepGraph,
    PinAnchors,
    ProjectMeta,
    RawDataFileEntry,
    SessionRegistryData,
    WorkspaceCategory,
    utc_now_iso,
)
from core.contracts.state_io import backup_corrupt_file
from core.workspace.latex_packages import normalize_latex_packages, write_latex_package_config
from core.workspace.locks import workspace_lock_for
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_copy_file, atomic_write_text
from lib.utils.safe_walk import walk_files, windows_long_path
from lib.utils.upload_guard import MAX_FILE_BYTES, MAX_FILES, MAX_TOTAL_BYTES, UploadRejected, plan_inbox

logger = logging.getLogger(__name__)


def _repair_tree_permissions(path: str) -> list[tuple[str, BaseException]]:
    """Repair owner permissions for one path and report stage-level errors without aborting."""
    errors: list[tuple[str, BaseException]] = []
    mode = stat.S_IRWXU if os.path.isdir(path) else (stat.S_IREAD | stat.S_IWRITE)
    try:
        os.chmod(path, mode)
    except OSError as exc:
        errors.append(("chmod", exc))
    if os.name == "nt":
        try:
            result = subprocess.run(
                ["icacls", path, "/reset"],
                capture_output=True,
                text=True,
                encoding="oem",
                errors="replace",
                check=False,
                timeout=15,
            )
            if result.returncode != 0:
                detail = (result.stderr or result.stdout or "").strip()
                errors.append(("icacls", RuntimeError(f"icacls exited {result.returncode}: {detail}")))
        except (OSError, subprocess.TimeoutExpired) as exc:
            errors.append(("icacls", exc))
    return errors


def _rmtree_force(root: Path) -> None:
    """Delete a tree with bounded permission and long-path recovery; raises after retries."""
    target = windows_long_path(root)
    last_exc: BaseException | None = None
    for _attempt in range(4):
        stage_errors: list[tuple[str, BaseException]] = []

        def _collect(_func: Callable[[str], object], path: str, exc: BaseException) -> None:
            nonlocal last_exc
            if not isinstance(exc, (PermissionError, OSError)):
                raise exc
            last_exc = exc
            stage_errors.extend(_repair_tree_permissions(path))

        try:
            if sys.version_info >= (3, 12):
                shutil.rmtree(target, onexc=_collect)
            else:
                shutil.rmtree(target, onerror=lambda _func, path, info: _collect(_func, path, info[1]))
        except (PermissionError, OSError) as exc:
            last_exc = exc
        if not os.path.exists(target):
            return
        if not stage_errors and last_exc is not None and not isinstance(last_exc, PermissionError):
            break
    if last_exc is not None:
        raise last_exc
    raise PermissionError(f"Unable to remove workspace tree: {root}")

DEFAULT_CONTEST_PROFILES: dict[str, ContestProfile] = {
    "cumcm": ContestProfile(
        contest_id="cumcm",
        name="CUMCM 全国大学生数学建模竞赛",
        lang="zh",
        page_width_mm=160.0,
        page_limit=30,
        ai_statement_mode="standalone_pdf",
        code_comment_lang="zh",
        category="competition",
    ),
    "mcm": ContestProfile(
        contest_id="mcm",
        name="MCM/ICM Mathematical Contest in Modeling",
        lang="en",
        page_width_mm=159.3,
        page_limit=25,
        ai_statement_mode="in_paper",
        code_comment_lang="en",
        category="competition",
    ),
    "apmcm": ContestProfile(
        contest_id="apmcm",
        name="APMCM 亚太地区大学生数学建模竞赛",
        lang="en",
        page_width_mm=146.3,
        page_limit=25,
        ai_statement_mode="standalone_pdf",
        code_comment_lang="en",
        category="competition",
    ),
}


@dataclass(frozen=True)
class UploadedFile:
    """In-memory or on-disk file submitted during workspace creation."""

    relative_path: str
    content: bytes | None = None
    source_path: Path | None = None

    def read_bytes(self) -> bytes:
        if self.content is not None:
            return self.content
        if self.source_path is not None:
            return self.source_path.read_bytes()
        raise ValueError(f"UploadedFile has neither content nor source_path: {self.relative_path!r}")

    def byte_size(self) -> int:
        if self.content is not None:
            return len(self.content)
        if self.source_path is not None:
            return self.source_path.stat().st_size
        return 0


@dataclass(frozen=True)
class RawDataIntegrityResult:
    """Result of verifying `产物/原始数据/` against `.workspace/project.json` SHA256 lock."""

    ok: bool
    missing: list[str]
    tampered: list[str]
    extra: list[str]


class WorkspaceMetadataCorruptError(ValueError):
    """Raised when project.json exists but cannot be parsed, after preserving a backup copy."""

    def __init__(self, project_id: str, path: Path, backup: Path | None, cause: Exception) -> None:
        self.project_id = project_id
        self.path = path
        self.backup_path = backup
        self.cause = cause
        message = f"工作区元数据损坏，已保留备份：{path.name}"
        if backup is not None:
            message += f"（备份：{backup.name}）"
        super().__init__(message)


def _atomic_write_text(path: Path, text: str) -> None:
    atomic_write_text(path, text)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_output_dir(output_dir: str | None) -> str:
    """Validate an external mirror directory shared by project create/update and settings."""
    cleaned = (output_dir or "").strip()
    if not cleaned:
        return ""
    if cleaned.startswith("\\\\") or cleaned.startswith("//"):
        raise ValueError("UNC network paths are not permitted as output_dir.")
    candidate = Path(cleaned).expanduser()
    try:
        resolved = candidate.resolve()
    except OSError as exc:
        raise ValueError(f"Invalid output_dir: {cleaned}") from exc
    anchor = Path(resolved.anchor)
    if resolved == anchor:
        raise ValueError("The filesystem root cannot be used as output_dir.")
    if candidate.exists() and not candidate.is_dir():
        raise ValueError(f"output_dir must be a directory: {cleaned}")
    return cleaned


def _slugify_project_id(name: str) -> str:
    stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", name.strip()).strip("_").lower()[:32]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    suffix = uuid.uuid4().hex[:6]
    prefix = stem or "ws"
    return f"{prefix}_{stamp}_{suffix}"


class WorkspaceManager:
    """Creates, lists, validates, imports, and removes isolated project workspaces."""

    def __init__(self, app_paths: AppPaths | None = None) -> None:
        self.app_paths = app_paths or AppPaths.default()
        self.app_paths.workspaces_dir.mkdir(parents=True, exist_ok=True)

    def resolve_contest_profile(self, contest: str) -> ContestProfile:
        """Load `templates/<contest>/profile.json` if present, otherwise use built-in defaults."""
        key = contest.strip().lower()
        profile_path = self.app_paths.contest_template_dir(key) / "profile.json"
        if profile_path.is_file():
            data = json.loads(profile_path.read_text(encoding="utf-8-sig"))
            profile = ContestProfile.model_validate(data)
            if profile.contest_id != key:
                raise ValueError(f"Contest profile does not match the requested package: {key}")
            if key not in DEFAULT_CONTEST_PROFILES:
                from lib.paper_structure import StructureError, build_plan, load_profile, load_roles

                root = self.app_paths.root
                package = profile_path.parent
                for rel in ("latex/main.tex", "writing_guide.md"):
                    if not (package / rel).is_file():
                        raise ValueError(f"Contest package {key} is missing {rel}.")
                try:
                    roles, _ = load_roles(root, key)
                    structure, source = load_profile(root, key, None)
                    build_plan(root, key, roles, structure, source)
                except StructureError as exc:
                    raise ValueError(f"Invalid contest package {key}: {exc}") from exc
            return profile
        if key in DEFAULT_CONTEST_PROFILES:
            return DEFAULT_CONTEST_PROFILES[key]
        raise ValueError(f"Unknown contest package: {contest!r}")

    def workspace_paths(self, project_id: str) -> WorkspacePaths:
        """Return the WorkspacePaths resolver for one project_id."""
        return WorkspacePaths(self.app_paths.workspace_root(project_id))

    def create_workspace(
        self,
        name: str,
        contest: str = "cumcm",
        u1_confirm_mode: ConfirmMode = "manual",
        uploaded_files: Sequence[UploadedFile] | None = None,
        *,
        category: WorkspaceCategory | None = None,
        project_id: str | None = None,
        output_dir: str = "",
        latex_packages: Sequence[str] | str | None = None,
        team_number: str = "",
    ) -> ProjectMeta:
        """Create one isolated workspace folder, validate and lock raw uploads, and seed state files."""
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Workspace name must not be empty.")
        clean_team = re.sub(r"[^A-Za-z0-9_-]", "", str(team_number or "").strip())[:32]

        contest_profile = self.resolve_contest_profile(contest)
        selected_packages = normalize_latex_packages(latex_packages)
        cleaned_out = validate_output_dir(output_dir)
        pid = project_id.strip() if project_id else _slugify_project_id(clean_name)
        ws = self.workspace_paths(pid)
        if ws.root.exists():
            raise FileExistsError(f"Workspace already exists: {pid}")

        files = list(uploaded_files or [])
        if not files:
            raise UploadRejected("必须上传题目附件才能创建工作区", "请至少选择一个题目文件（PDF/文本/表格，或单个 .zip 赛题包）")
        kept_map: dict[str, UploadedFile] = {}
        if files:
            rels = [item.relative_path for item in files]
            sizes = [item.byte_size() for item in files]
            keep_rels, _skipped = plan_inbox(rels, sizes=sizes)
            keep_set = set(keep_rels)
            from lib.utils.upload_guard import safe_rel_path

            for item in files:
                norm = safe_rel_path(item.relative_path)
                if norm in keep_set:
                    kept_map[norm] = item

        staging = self.app_paths.workspaces_dir / f".creating_{pid}_{uuid.uuid4().hex[:8]}"
        staging_ws = WorkspacePaths(staging)
        try:
            staging_ws.ensure_dirs(ai_statement_mode=contest_profile.ai_statement_mode)
            write_latex_package_config(staging_ws, selected_packages, contest=contest_profile.contest_id)
            manifest: list[RawDataFileEntry] = []
            for rel_path, item in sorted(kept_map.items()):
                dest = staging_ws.ensure_within_dir(rel_path, staging_ws.deliverable_raw_data_dir)
                dest.parent.mkdir(parents=True, exist_ok=True)
                raw_bytes = item.read_bytes()
                dest.write_bytes(raw_bytes)
                manifest.append(
                    RawDataFileEntry(
                        relative_path=rel_path,
                        size_bytes=len(raw_bytes),
                        sha256=_sha256_bytes(raw_bytes),
                    )
                )

            now = utc_now_iso()
            meta = ProjectMeta(
                project_id=pid,
                name=clean_name,
                contest=contest_profile.contest_id,
                category=category or contest_profile.category,
                u1_confirm_mode=u1_confirm_mode,
                output_dir=cleaned_out,
                status="created",
                current_unit=None,
                created_at=now,
                updated_at=now,
                raw_data_manifest=manifest,
                contest_profile=contest_profile,
                latex_packages=selected_packages,
                team_number=clean_team,
            )

            _atomic_write_text(staging_ws.project_json, meta.model_dump_json(indent=2))
            _atomic_write_text(staging_ws.dep_graph_json, DepGraph().model_dump_json(indent=2))
            _atomic_write_text(staging_ws.session_registry_json, SessionRegistryData().model_dump_json(indent=2))
            _atomic_write_text(staging_ws.decisions_json, DecisionsLedger().model_dump_json(indent=2))
            _atomic_write_text(staging_ws.pin_anchors_json, PinAnchors().model_dump_json(indent=2))
            staging.rename(ws.root)
            return meta
        except Exception:
            if staging.exists():
                _rmtree_force(staging)
            raise

    def import_workspace_zip(
        self,
        zip_path: Path | str,
        name: str,
        contest: str = "cumcm",
        u1_confirm_mode: ConfirmMode = "manual",
        *,
        category: WorkspaceCategory | None = None,
        latex_packages: Sequence[str] | str | None = None,
        output_dir: str = "",
        team_number: str = "",
    ) -> ProjectMeta:
        """Safely import a `.zip` archive into a new workspace after zip-slip and size checks."""
        archive = Path(zip_path).resolve()
        if not archive.is_file():
            raise FileNotFoundError(f"Zip archive not found: {archive}")
        uploads: list[UploadedFile] = []
        total_uncompressed = 0
        with zipfile.ZipFile(archive, "r") as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                if ((info.external_attr >> 16) & 0o170000) == 0o120000:
                    raise UploadRejected(
                        f"压缩包包含不允许的符号链接条目：{info.filename}",
                        "请移除符号链接后重新打包",
                    )
                if len(uploads) >= MAX_FILES:
                    raise UploadRejected(
                        f"压缩包内文件数量超过上限（{MAX_FILES} 个）",
                        "请精简无关文件后重新打包",
                    )
                chunks: list[bytes] = []
                entry_bytes = 0
                with zf.open(info, "r") as entry_fp:
                    while True:
                        chunk = entry_fp.read(65_536)
                        if not chunk:
                            break
                        entry_bytes += len(chunk)
                        total_uncompressed += len(chunk)
                        if entry_bytes > MAX_FILE_BYTES:
                            raise UploadRejected(
                                f"压缩包内单文件超过上限（{MAX_FILE_BYTES // (1024 * 1024)} MiB）：{info.filename}",
                                "请精简超大文件后重新打包",
                            )
                        if total_uncompressed > MAX_TOTAL_BYTES:
                            raise UploadRejected(
                                f"压缩包解压总体积超过上限（{MAX_TOTAL_BYTES // (1024 * 1024)} MiB）",
                                "请精简无关大文件后重新打包",
                            )
                        chunks.append(chunk)
                uploads.append(UploadedFile(relative_path=info.filename, content=b"".join(chunks)))
        if not uploads:
            raise UploadRejected("压缩包内没有有效文件", "请确认压缩包包含赛题或数据文件")
        return self.create_workspace(
            name=name,
            contest=contest,
            u1_confirm_mode=u1_confirm_mode,
            uploaded_files=uploads,
            category=category,
            latex_packages=latex_packages,
            output_dir=output_dir,
            team_number=team_number,
        )

    def get_workspace(self, project_id: str) -> ProjectMeta:
        """Load `.workspace/project.json` for one workspace."""
        ws = self.workspace_paths(project_id)
        if not ws.project_json.is_file():
            raise FileNotFoundError(f"Workspace not found: {project_id}")
        try:
            return ProjectMeta.model_validate_json(ws.project_json.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            backup = backup_corrupt_file(ws.project_json)
            raise WorkspaceMetadataCorruptError(project_id, ws.project_json, backup, exc) from exc

    @staticmethod
    def derive_effective_meta(meta: ProjectMeta, ws: WorkspacePaths) -> ProjectMeta:
        """Derive list/detail/SSE status from the unit ledger so all read APIs agree."""
        from core.orchestrator.ledger import UnitLedger

        try:
            ledger = UnitLedger(ws).load()
        except Exception:
            return meta
        units = ledger.units
        order = ("U1", "U2", "U3", "U4", "U5")
        running = [u for u in order if u in units and units[u].status == "running"]
        paused = [u for u in order if u in units and units[u].status == "paused_confirm"]
        failed = [u for u in order if u in units and units[u].status in ("failed", "unavailable")]
        if running:
            return meta.model_copy(update={"status": "running", "current_unit": running[-1]})
        if paused:
            return meta.model_copy(update={"status": "paused", "current_unit": paused[0]})
        if failed:
            return meta.model_copy(update={"status": "failed", "current_unit": failed[0]})
        if units and all(u in units and units[u].status == "passed" for u in order):
            return meta.model_copy(update={"status": "completed", "current_unit": None})
        if units and any(units[u].status not in ("pending",) for u in units):
            return meta.model_copy(update={"status": "paused", "current_unit": meta.current_unit})
        return meta

    def list_corrupt_workspaces(self) -> list[dict[str, object]]:
        """Return structured descriptors for workspace folders whose project.json is unreadable."""
        out: list[dict[str, object]] = []
        for child in sorted(self.app_paths.workspaces_dir.iterdir()):
            if not child.is_dir() or child.name.startswith("."):
                continue
            meta_file = child / ".workspace" / "project.json"
            if not meta_file.is_file():
                continue
            try:
                ProjectMeta.model_validate_json(meta_file.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError) as exc:
                backup = backup_corrupt_file(meta_file)
                out.append(
                    {
                        "project_id": child.name,
                        "name": child.name,
                        "contest": "unknown",
                        "category": "competition",
                        "status": "failed",
                        "current_unit": None,
                        "degraded": True,
                        "corrupt": True,
                        "corrupt_info": {
                            "file": meta_file.name,
                            "backup": backup.name if backup else "",
                            "message": f"工作区元数据损坏，已保存备份：{exc.__class__.__name__}",
                        },
                    }
                )
        return out

    def update_workspace_meta(
        self,
        project_id: str,
        *,
        output_dir: str | None = None,
        status: str | None = None,
        current_unit: str | None = None,
        team_number: str | None = None,
    ) -> ProjectMeta:
        """Atomically update mutable metadata fields in `.workspace/project.json`."""
        ws = self.workspace_paths(project_id)
        with workspace_lock_for(ws.root):
            meta = self.get_workspace(project_id)
            updates: dict[str, object] = {"updated_at": utc_now_iso()}
            if output_dir is not None:
                updates["output_dir"] = validate_output_dir(output_dir)
            if status is not None:
                updates["status"] = status
            if current_unit is not None:
                updates["current_unit"] = current_unit
            if team_number is not None:
                updates["team_number"] = re.sub(r"[^A-Za-z0-9_-]", "", str(team_number or "").strip())[:32]
            updated = meta.model_copy(update=updates)
            _atomic_write_text(ws.project_json, updated.model_dump_json(indent=2))
            return updated

    def update_workspace_latex_packages(
        self, project_id: str, selected: Sequence[str] | str | None
    ) -> tuple[ProjectMeta, list[str]]:
        """Persist optional LaTeX package selection for an existing workspace.

        Updates `project.json`, `work/config/latex_packages.{json,tex,md}` and mirrors TeX flags
        into `work/paper/{_base,base}/latex_packages.tex` so U5 prompt fingerprints, mechanical
        package checks, and `mcp_compile_tex` all read the exact same set.
        """
        ws = self.workspace_paths(project_id)
        with workspace_lock_for(ws.root):
            meta = self.get_workspace(project_id)
            normalized = write_latex_package_config(ws, selected, contest=meta.contest)
            updated = meta.model_copy(update={"latex_packages": normalized, "updated_at": utc_now_iso()})
            _atomic_write_text(ws.project_json, updated.model_dump_json(indent=2))
            return updated, normalized

    def list_workspaces(
        self,
        *,
        q: str = "",
        category: WorkspaceCategory | None = None,
        sort: str = "recent",
    ) -> list[ProjectMeta]:
        """List all valid workspaces with optional keyword search, category filter, and sorting."""
        items: list[ProjectMeta] = []
        query = q.strip().lower()
        for child in sorted(self.app_paths.workspaces_dir.iterdir()):
            if not child.is_dir() or child.name.startswith("."):
                continue
            meta_file = child / ".workspace" / "project.json"
            if not meta_file.is_file():
                continue
            try:
                meta = ProjectMeta.model_validate_json(meta_file.read_text(encoding="utf-8-sig"))
            except Exception:
                logger.warning("Skipping unreadable workspace metadata at %s", meta_file, exc_info=True)
                continue
            if category and meta.category != category:
                continue
            if query:
                haystack = f"{meta.project_id} {meta.name} {meta.contest}".lower()
                if query not in haystack:
                    continue
            items.append(self.derive_effective_meta(meta, self.workspace_paths(meta.project_id)))

        if sort == "name":
            items.sort(key=lambda m: m.name.lower())
        else:
            items.sort(key=lambda m: m.updated_at, reverse=True)
        return items

    def _validated_delete_target(self, project_id: str) -> tuple[Path, WorkspacePaths]:
        """Validate that project_id identifies one direct workspace child (including corrupt ones)."""
        clean = project_id.strip()
        if (
            not clean
            or clean != project_id
            or clean in (".", "..")
            or clean.startswith(".")
            or "/" in clean
            or "\\" in clean
        ):
            raise ValueError(f"Invalid project id for deletion: {project_id!r}")
        base = self.app_paths.workspaces_dir.resolve()
        candidate = base / clean
        if candidate.is_symlink() or not candidate.is_dir():
            raise FileNotFoundError(f"Workspace not found: {project_id}")
        ws = WorkspacePaths(candidate)
        resolved = ws.ensure_within_dir(candidate, base)
        if resolved.parent != base or resolved.name != clean:
            raise ValueError(f"Refusing to delete path outside workspaces root: {project_id!r}")
        meta_dir = resolved / ".workspace"
        meta_file = meta_dir / "project.json"
        if not meta_file.is_file() and not meta_dir.is_dir():
            raise ValueError(f"Workspace metadata is missing: {project_id}")
        if meta_file.is_file():
            try:
                meta = ProjectMeta.model_validate_json(meta_file.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                logger.warning("Allowing deletion of workspace %s with corrupt project.json", clean)
            else:
                if meta.project_id != clean:
                    raise ValueError(f"Workspace metadata id mismatch for {project_id!r}")
        return resolved, ws

    def detach_workspace_for_delete(self, project_id: str) -> Path:
        """Atomically move a validated workspace into a trash sibling before runtime cleanup."""
        root, _ws = self._validated_delete_target(project_id)
        trash_dir = self.app_paths.workspaces_dir / ".trash"
        trash_dir.mkdir(parents=True, exist_ok=True)
        detached = trash_dir / f"{project_id}_{uuid.uuid4().hex[:8]}"
        root.replace(detached)
        return detached

    def finish_delete_workspace(self, detached: Path) -> None:
        """Remove a previously detached workspace directory from the trash area."""
        if Path(detached).exists():
            _rmtree_force(Path(detached))
        trash_dir = self.app_paths.workspaces_dir / ".trash"
        try:
            if trash_dir.is_dir() and not any(trash_dir.iterdir()):
                trash_dir.rmdir()
        except OSError:
            pass

    def delete_workspace(self, project_id: str) -> None:
        """Remove one validated workspace folder completely."""
        detached = self.detach_workspace_for_delete(project_id)
        self.finish_delete_workspace(detached)

    def verify_raw_data_integrity(self, project_id: str) -> RawDataIntegrityResult:
        """Verify every file in `产物/原始数据/` against the recorded SHA256 lock."""
        meta = self.get_workspace(project_id)
        ws = self.workspace_paths(project_id)
        raw_root = ws.deliverable_raw_data_dir

        expected: dict[str, str] = {entry.relative_path: entry.sha256 for entry in meta.raw_data_manifest}
        missing: list[str] = []
        tampered: list[str] = []

        for rel, expected_sha in sorted(expected.items()):
            target = ws.ensure_within_dir(rel, raw_root)
            if not target.is_file():
                missing.append(rel)
            elif _sha256_file(target) != expected_sha:
                tampered.append(rel)

        actual_rels: set[str] = set()
        if raw_root.is_dir():
            for path in raw_root.rglob("*"):
                if path.is_file():
                    actual_rels.add(path.relative_to(raw_root).as_posix())
        extra = sorted(actual_rels - set(expected.keys()))

        ok = not missing and not tampered and not extra
        return RawDataIntegrityResult(ok=ok, missing=missing, tampered=tampered, extra=extra)


def is_workspace_self_mirror(ws: WorkspacePaths, output_dir: str) -> bool:
    """A mirror target that resolves to this workspace itself is a no-op, not an external sync.

    The Studio default output_dir is the workspaces root, so <output_dir>/<project_id> equals
    ws.root. Mirroring there would copy 产物/ onto the workspace root (colliding with its own
    files and every sibling directory), so callers must treat it as "keep deliverables local".
    """
    raw = (output_dir or "").strip()
    if not raw or raw.startswith("\\\\") or raw.startswith("//"):
        return False
    try:
        target = (Path(raw).expanduser().resolve() / ws.root.name).resolve()
    except OSError:
        return False
    return target == ws.root.resolve()


def mirror_deliverables_to_output_dir(ws: WorkspacePaths, output_dir: str) -> Path:
    """Copy `产物/` into `<output_dir>/<project_id>/` and remove untouched stale managed files."""
    raw = output_dir.strip()
    if not raw:
        raise ValueError("output_dir must not be empty.")
    if raw.startswith("\\\\") or raw.startswith("//"):
        raise ValueError("UNC network paths are not permitted.")
    base = Path(raw).expanduser().resolve()
    target = (base / ws.root.name).resolve()
    if target != base and base not in target.parents:
        raise ValueError("Resolved mirror path escaped output_dir.")
    source_root = ws.deliverables_dir.resolve()
    if target.is_relative_to(source_root) or source_root.is_relative_to(target):
        raise ValueError("外部同步目录不能与工作区产物目录重叠。")
    target.mkdir(parents=True, exist_ok=True)
    manifest_path = target / ".nma_mirror_manifest.json"
    previous: dict[str, str] = {}
    if manifest_path.is_file():
        try:
            loaded = json.loads(manifest_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(loaded.get("files"), dict):
                previous = {str(k): str(v) for k, v in loaded["files"].items()}
        except (OSError, ValueError):
            previous = {}
    current: dict[str, str] = {}
    copies: list[tuple[Path, Path, str, str | None]] = []
    conflicts = []
    if ws.deliverables_dir.is_dir():
        for src, rel in walk_files(ws.deliverables_dir):
            safe_src = ws.ensure_within_dir(src, ws.deliverables_dir)
            dst = (target / rel).resolve()
            if dst != target and target not in dst.parents:
                continue
            current[rel] = _sha256_file(safe_src)
            existing = _sha256_file(dst) if dst.is_file() else None
            if existing == current[rel]:
                continue
            if dst.exists() and (existing is None or previous.get(rel) != existing):
                conflicts.append(rel)
            else:
                copies.append((safe_src, dst, rel, existing))
    if conflicts:
        raise ValueError("外部目录存在人工修改或同名文件，已停止同步并保留原件。" + "、".join(conflicts[:8]))
    for src, dst, rel, expected in copies:
        if (_sha256_file(dst) if dst.is_file() else None) != expected:
            raise ValueError(f"外部文件在同步期间发生变化，已停止同步。{rel}")
        atomic_copy_file(src, dst)
    stale = sorted(set(previous) - set(current))
    for rel in stale:
        candidate = (target / rel).resolve()
        if candidate == target or target not in candidate.parents or not candidate.is_file():
            continue
        try:
            if _sha256_file(candidate) == previous[rel]:
                candidate.unlink()
                parent = candidate.parent
                while parent != target and parent.is_dir() and not any(parent.iterdir()):
                    parent.rmdir()
                    parent = parent.parent
        except OSError:
            continue
    atomic_write_text(manifest_path, json.dumps({"files": current}, ensure_ascii=False, indent=2) + "\n")
    return target


def iter_workspace_artifacts(ws: WorkspacePaths) -> Iterable[dict[str, object]]:
    """Yield flat deliverable entries under `产物/` for API listing and archive export."""
    root = ws.deliverables_dir
    if not root.is_dir():
        return
    for path, rel in walk_files(root):
        try:
            safe_path = ws.ensure_within_dir(path, root)
            stat = safe_path.stat()
        except (OSError, ValueError):
            continue
        yield {
            "relative_path": rel,
            "folder": rel.split("/", 1)[0] if "/" in rel else "",
            "name": safe_path.name,
            "ext": safe_path.suffix.lower(),
            "size_bytes": stat.st_size,
            "mtime": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
        }
