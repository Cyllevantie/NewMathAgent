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
from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import atomic_write_text
from lib.utils.safe_walk import walk_files
from lib.utils.upload_guard import MAX_FILE_BYTES, MAX_FILES, MAX_TOTAL_BYTES, UploadRejected, plan_inbox

logger = logging.getLogger(__name__)


def _rmtree_force(root: Path) -> None:
    """Delete a tree, handling Windows long paths and legacy restricted ACLs."""
    target = str(root)
    if os.name == "nt":
        absolute = os.path.abspath(target)
        if not absolute.startswith("\\\\?\\"):
            target = ("\\\\?\\UNC\\" + absolute[2:]) if absolute.startswith("\\\\") else ("\\\\?\\" + absolute)

    def _recover(func: Callable[[str], object], path: str, exc: BaseException) -> None:
        if not isinstance(exc, PermissionError):
            raise exc
        try:
            os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
            if os.name == "nt":
                subprocess.run(
                    ["icacls", path, "/reset"],
                    capture_output=True,
                    check=False,
                    timeout=15,
                )
        except OSError:
            pass
        func(path)

    if sys.version_info >= (3, 12):
        shutil.rmtree(target, onexc=_recover)
    else:
        shutil.rmtree(target, onerror=lambda func, path, info: _recover(func, path, info[1]))

DEFAULT_CONTEST_PROFILES: dict[str, ContestProfile] = {
    "cumcm": ContestProfile(
        contest_id="cumcm",
        name="CUMCM 全国大学生数学建模竞赛",
        lang="zh",
        page_width_mm=160.0,
        page_limit=25,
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
    ) -> ProjectMeta:
        """Create one isolated workspace folder, validate and lock raw uploads, and seed state files."""
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Workspace name must not be empty.")

        contest_profile = self.resolve_contest_profile(contest)
        pid = project_id.strip() if project_id else _slugify_project_id(clean_name)
        ws = self.workspace_paths(pid)
        if ws.root.exists():
            raise FileExistsError(f"Workspace already exists: {pid}")

        files = list(uploaded_files or [])
        kept_map: dict[str, UploadedFile] = {}
        if files:
            rels = [item.relative_path for item in files]
            sizes = [item.byte_size() for item in files]
            keep_rels, _skipped = plan_inbox(rels, sizes=sizes)
            keep_set = set(keep_rels)
            # Match normalized paths back to original upload items in order.
            from lib.utils.upload_guard import safe_rel_path

            for item in files:
                norm = safe_rel_path(item.relative_path)
                if norm in keep_set:
                    kept_map[norm] = item

        ws.ensure_dirs(ai_statement_mode=contest_profile.ai_statement_mode)

        manifest: list[RawDataFileEntry] = []
        for rel_path, item in sorted(kept_map.items()):
            dest = ws.ensure_within_dir(rel_path, ws.deliverable_raw_data_dir)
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
        cleaned_out = output_dir.strip()
        if cleaned_out.startswith("\\\\") or cleaned_out.startswith("//"):
            raise ValueError("UNC network paths are not permitted as output_dir.")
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
        )

        _atomic_write_text(ws.project_json, meta.model_dump_json(indent=2))
        _atomic_write_text(ws.dep_graph_json, DepGraph().model_dump_json(indent=2))
        _atomic_write_text(ws.session_registry_json, SessionRegistryData().model_dump_json(indent=2))
        _atomic_write_text(ws.decisions_json, DecisionsLedger().model_dump_json(indent=2))
        _atomic_write_text(ws.pin_anchors_json, PinAnchors().model_dump_json(indent=2))
        return meta

    def import_workspace_zip(
        self,
        zip_path: Path | str,
        name: str,
        contest: str = "cumcm",
        u1_confirm_mode: ConfirmMode = "manual",
        *,
        category: WorkspaceCategory | None = None,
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
        )

    def get_workspace(self, project_id: str) -> ProjectMeta:
        """Load `.workspace/project.json` for one workspace."""
        ws = self.workspace_paths(project_id)
        if not ws.project_json.is_file():
            raise FileNotFoundError(f"Workspace not found: {project_id}")
        return ProjectMeta.model_validate_json(ws.project_json.read_text(encoding="utf-8-sig"))

    def update_workspace_meta(
        self,
        project_id: str,
        *,
        output_dir: str | None = None,
        status: str | None = None,
        current_unit: str | None = None,
    ) -> ProjectMeta:
        """Atomically update mutable metadata fields in `.workspace/project.json`."""
        meta = self.get_workspace(project_id)
        ws = self.workspace_paths(project_id)
        updates: dict[str, object] = {"updated_at": utc_now_iso()}
        if output_dir is not None:
            cleaned = output_dir.strip()
            if cleaned.startswith("\\\\") or cleaned.startswith("//"):
                raise ValueError("UNC network paths are not permitted as output_dir.")
            updates["output_dir"] = cleaned
        if status is not None:
            updates["status"] = status
        if current_unit is not None:
            updates["current_unit"] = current_unit
        updated = meta.model_copy(update=updates)
        _atomic_write_text(ws.project_json, updated.model_dump_json(indent=2))
        return updated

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
            if not child.is_dir():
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
            items.append(meta)

        if sort == "name":
            items.sort(key=lambda m: m.name.lower())
        else:
            items.sort(key=lambda m: m.updated_at, reverse=True)
        return items

    def delete_workspace(self, project_id: str) -> None:
        """Remove one workspace folder completely."""
        ws = self.workspace_paths(project_id)
        if not ws.root.is_dir():
            raise FileNotFoundError(f"Workspace not found: {project_id}")
        _rmtree_force(ws.root)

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


def mirror_deliverables_to_output_dir(ws: WorkspacePaths, output_dir: str) -> Path:
    """Copy `产物/` into `<output_dir>/<project_id>/` without modifying unrelated files."""
    raw = output_dir.strip()
    if not raw:
        raise ValueError("output_dir must not be empty.")
    if raw.startswith("\\\\") or raw.startswith("//"):
        raise ValueError("UNC network paths are not permitted.")
    base = Path(raw).expanduser().resolve()
    target = (base / ws.root.name).resolve()
    if target != base and base not in target.parents:
        raise ValueError("Resolved mirror path escaped output_dir.")
    target.mkdir(parents=True, exist_ok=True)
    if ws.deliverables_dir.is_dir():
        for src, rel in walk_files(ws.deliverables_dir):
            safe_src = ws.ensure_within_dir(src, ws.deliverables_dir)
            dst = (target / rel).resolve()
            if dst != target and target not in dst.parents:
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(safe_src, dst)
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
