"""Pre-write snapshot store in .workspace/versions/ with millisecond atomic undo."""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable
from zipfile import ZIP_DEFLATED, ZipFile

from core.contracts.schemas import utc_now_iso
from core.workspace.paths import WorkspacePaths
from lib.utils.safe_walk import walk_files
from lib.utils.atomic_write import atomic_write_bytes, atomic_write_json


def _sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


_WORK_SUBDIRS: tuple[str, ...] = (
    "figures/",
    "paper/",
    "code/",
    "reports/",
    "results/",
    "config/",
    "scripts/",
    "tables/",
    "data/",
    "models/",
)


def _canonical_rel_path(rel_path: str, *, schema_version: int | None = None) -> str:
    """Normalize a snapshot entry path to canonical workspace-root-relative POSIX form."""
    clean = str(rel_path or "").strip().replace("\\", "/")
    while clean.startswith("./"):
        clean = clean[2:]
    clean = clean.lstrip("/")
    if not clean:
        return ""
    if schema_version is not None:
        if int(schema_version) <= 1:
            inner = clean[len("work/") :] if clean.startswith("work/") else clean
            return f"work/{inner}" if inner else ""
        return clean
    if clean.startswith("work/"):
        return clean
    if any(clean.startswith(prefix) for prefix in _WORK_SUBDIRS):
        return f"work/{clean}"
    return clean


@dataclass(frozen=True)
class SnapshotRecord:
    """Metadata describing one pre-patch version snapshot."""

    patch_id: str
    snapshot_dir: Path
    files: list[str]
    created_at: str
    label: str = ""


@dataclass(frozen=True)
class UndoResult:
    """Outcome of restoring a previously captured patch snapshot."""

    ok: bool
    patch_id: str
    restored_files: list[str] = field(default_factory=list)
    removed_new_files: list[str] = field(default_factory=list)
    message: str = ""


class VersionStore:
    """Captures pre-write file bytes into .workspace/versions/<patch_id>/ and restores on undo."""

    def __init__(self, ws: WorkspacePaths) -> None:
        self.ws = ws

    def _safe_id(self, patch_id: str) -> str:
        cleaned = "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in patch_id.strip())
        if not cleaned:
            raise ValueError("patch_id must be non-empty.")
        return cleaned

    def snapshot_dir(self, patch_id: str) -> Path:
        """Return the isolated snapshot directory for one patch_id."""
        safe = self._safe_id(patch_id)
        return self.ws.ensure_within_dir(self.ws.versions_dir / safe, self.ws.versions_dir)

    def create_snapshot(
        self,
        patch_id: str,
        work_rel_paths: Iterable[str],
        *,
        label: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> SnapshotRecord:
        """Capture exact bytes of all target work/ files prior to applying a localized patch."""
        snap_dir = self.snapshot_dir(patch_id)
        files_dir = snap_dir / "files"
        files_dir.mkdir(parents=True, exist_ok=True)

        entries: list[dict[str, Any]] = []
        recorded_paths: list[str] = []
        for raw_rel in sorted(set(str(p).strip() for p in work_rel_paths if str(p).strip())):
            no_frag = raw_rel.split("#", 1)[0].strip()
            cleaned = no_frag[len("work/") :] if no_frag.startswith("work/") else no_frag
            if not cleaned or cleaned in recorded_paths:
                continue
            target = self.ws.ensure_within_work(cleaned)
            recorded_paths.append(cleaned)
            if target.is_file():
                data = target.read_bytes()
                backup = self.ws.ensure_within_dir(files_dir / cleaned, files_dir)
                backup.parent.mkdir(parents=True, exist_ok=True)
                backup.write_bytes(data)
                entries.append(
                    {
                        "rel_path": cleaned,
                        "existed": True,
                        "sha256": _sha256_bytes(data),
                        "size_bytes": len(data),
                    }
                )
            else:
                entries.append({"rel_path": cleaned, "existed": False, "sha256": "", "size_bytes": 0})

        created_at = utc_now_iso()
        created_at_ns = time.time_ns()
        next_seq = max((int(s.get("seq") or 0) for s in self.list_snapshots()), default=0) + 1
        manifest = {
            "schema_version": 1,
            "patch_id": self._safe_id(patch_id),
            "label": label,
            "created_at": created_at,
            "created_at_ns": created_at_ns,
            "seq": next_seq,
            "undone_at": "",
            "metadata": dict(metadata or {}),
            "files": entries,
        }
        manifest_path = snap_dir / "manifest.json"
        atomic_write_json(manifest_path, manifest)

        return SnapshotRecord(
            patch_id=manifest["patch_id"],
            snapshot_dir=snap_dir,
            files=recorded_paths,
            created_at=created_at,
            label=label,
        )

    def _patch_files(self) -> dict[str, Path]:
        """Track editable outputs, delivery files and checkpoints, excluding runtime logs and symlinks."""
        ws = self.ws
        files = {}
        for root in (ws.work_dir, ws.deliverables_dir, ws.meta_dir / "verdicts"):
            if not root.is_dir():
                continue
            for path, _ in walk_files(root):
                if path.is_relative_to(ws.deliverable_raw_data_dir):
                    continue
                try:
                    safe = ws.ensure_within_dir(path, root)
                except ValueError:
                    continue
                files[safe.relative_to(ws.root).as_posix()] = safe
        for path in (ws.dep_graph_json, ws.pin_anchors_json, ws.meta_dir / "unit_ledger.json"):
            if path.is_file():
                files[path.relative_to(ws.root).as_posix()] = path
        return files

    def begin_patch(self, patch_id: str, *, label: str, metadata: dict[str, Any]) -> None:
        """Capture aggregate artifacts that cannot be predicted from graph paths."""
        snapshot = self.create_snapshot(patch_id, [], label=label, metadata=metadata)
        with ZipFile(snapshot.snapshot_dir / "before.zip", "w", compression=ZIP_DEFLATED) as archive:
            for name, path in self._patch_files().items():
                archive.write(path, name)
        manifest_path = snapshot.snapshot_dir / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest.update(schema_version=2, status="preparing", files=[])
        atomic_write_json(manifest_path, manifest)

    def finish_patch(self, patch_id: str) -> None:
        """Record only changed entries so undo leaves independent later edits alone."""
        directory = self.snapshot_dir(patch_id)
        manifest_file = directory / "manifest.json"
        manifest = json.loads(manifest_file.read_text(encoding="utf8"))
        current = self._patch_files()
        entries = []
        with ZipFile(directory / "before.zip") as archive:
            previous = set(archive.namelist())
            for name in sorted(previous.union(current)):
                before = _sha256_bytes(archive.read(name)) if name in previous else ""
                after = _sha256_bytes(current[name].read_bytes()) if name in current else ""
                if before != after:
                    entries.append({"rel_path": name, "sha256": before, "after": after})
        after_zip = directory / "after.zip"
        with ZipFile(after_zip, "w", compression=ZIP_DEFLATED) as archive:
            for item in entries:
                name = item["rel_path"]
                if item["after"] and name in current:
                    archive.write(current[name], name)
        manifest.update(schema_version=2, status="ready", files=entries)
        atomic_write_json(manifest_file, manifest)

    def _newer_snapshot_touches(
        self,
        patch_id: str,
        created_at: str,
        rel_paths: Iterable[str],
        *,
        schema_version: int | None = None,
        seq: int = 0,
        created_at_ns: int = 0,
    ) -> bool:
        """Return True if a newer non-undone snapshot touched any of the same paths."""
        wanted = {
            norm
            for p in rel_paths
            if (norm := _canonical_rel_path(str(p), schema_version=schema_version))
        }
        if not wanted:
            return False
        target_order = (str(created_at or ""), int(seq or 0), int(created_at_ns or 0))
        for other in self.list_snapshots():
            other_id = str(other.get("patch_id") or "")
            if other_id == patch_id or other.get("undone_at"):
                continue
            other_order = (
                str(other.get("created_at") or ""),
                int(other.get("seq") or 0),
                int(other.get("created_at_ns") or 0),
            )
            if other_order <= target_order:
                continue
            other_version = int(other.get("schema_version") or 1)
            other_files = {
                norm
                for f in (other.get("files") or [])
                if isinstance(f, dict)
                and (norm := _canonical_rel_path(str(f.get("rel_path") or ""), schema_version=other_version))
            }
            if wanted & other_files:
                return True
        return False

    def _restore_patch(self, snapshot: Path, manifest: dict) -> UndoResult:
        patch_id = manifest["patch_id"]
        if manifest.get("status") != "ready":
            return UndoResult(False, patch_id, message="快照尚未完成准备，无法撤销")
        if manifest["undone_at"]:
            return UndoResult(False, patch_id, message="本次修改已撤销")
        restored, removed = [], []
        targets: dict[str, tuple[Path, bool, bytes]] = {}
        with ZipFile(snapshot / "before.zip") as archive:
            for item in manifest["files"]:
                name = item["rel_path"]
                target = self.ws.ensure_within_workspace(name)
                actual = _sha256_bytes(target.read_bytes()) if target.is_file() else ""
                if actual != item["after"]:
                    return UndoResult(False, patch_id, message=f"文件在修改后发生变化，无法撤销 {name}")
                if item["sha256"] and _sha256_bytes(archive.read(name)) != item["sha256"]:
                    return UndoResult(False, patch_id, message=f"快照校验失败 {name}")
                targets[name] = (target, bool(item["sha256"]), archive.read(name) if item["sha256"] else b"")
        if self._newer_snapshot_touches(
            patch_id,
            str(manifest.get("created_at") or ""),
            targets.keys(),
            schema_version=int(manifest.get("schema_version") or 2),
            seq=int(manifest.get("seq") or 0),
            created_at_ns=int(manifest.get("created_at_ns") or 0),
        ):
            return UndoResult(False, patch_id, message="存在更新的修订快照，无法撤销历史版本")
        originals: dict[str, tuple[bool, bytes]] = {
            name: (target.is_file(), target.read_bytes() if target.is_file() else b"")
            for name, (target, _existed, _data) in targets.items()
        }
        try:
            for name, (target, existed, before_bytes) in targets.items():
                if existed:
                    atomic_write_bytes(target, before_bytes)
                    restored.append(name)
                else:
                    target.unlink(missing_ok=True)
                    removed.append(name)
            manifest["undone_at"] = utc_now_iso()
            atomic_write_json(snapshot / "manifest.json", manifest)
        except OSError:
            for name, (target, existed, _data) in targets.items():
                was_present, original_bytes = originals[name]
                try:
                    if was_present:
                        atomic_write_bytes(target, original_bytes)
                    else:
                        target.unlink(missing_ok=True)
                except OSError:
                    pass
            return UndoResult(False, patch_id, message="撤销写入失败，已回滚本次撤销操作")
        return UndoResult(True, patch_id, restored_files=restored, removed_new_files=removed)

    def undo_patch(self, patch_id: str) -> UndoResult:
        """Atomically restore all files captured in a patch snapshot and delete newly added targets."""
        snap_dir = self.snapshot_dir(patch_id)
        manifest_path = snap_dir / "manifest.json"
        if not manifest_path.is_file():
            return UndoResult(ok=False, patch_id=patch_id, message=f"Snapshot not found: {patch_id}")

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if int(manifest.get("schema_version") or 1) >= 2:
            return self._restore_patch(snap_dir, manifest)
        if manifest.get("undone_at"):
            return UndoResult(ok=False, patch_id=patch_id, message="本次修改已撤销")
        files_dir = snap_dir / "files"
        entries = [item for item in (manifest.get("files") or []) if isinstance(item, dict) and item.get("rel_path")]
        rel_paths = [str(item.get("rel_path")) for item in entries]
        if self._newer_snapshot_touches(
            patch_id,
            str(manifest.get("created_at") or ""),
            rel_paths,
            schema_version=int(manifest.get("schema_version") or 1),
            seq=int(manifest.get("seq") or 0),
            created_at_ns=int(manifest.get("created_at_ns") or 0),
        ):
            return UndoResult(ok=False, patch_id=patch_id, message="存在更新的修订快照，无法撤销历史版本")
        restored: list[str] = []
        removed: list[str] = []
        targets: dict[str, tuple[Path, bool, bytes]] = {}
        for item in entries:
            rel = str(item.get("rel_path") or "")
            target = self.ws.ensure_within_work(rel)
            existed = bool(item.get("existed"))
            if existed:
                backup = self.ws.ensure_within_dir(files_dir / rel, files_dir)
                if not backup.is_file():
                    return UndoResult(ok=False, patch_id=patch_id, message=f"Backup blob missing: {rel}")
                data = backup.read_bytes()
            else:
                data = b""
            targets[rel] = (target, existed, data)
        originals = {
            rel: (target.is_file(), target.read_bytes() if target.is_file() else b"")
            for rel, (target, _existed, _data) in targets.items()
        }
        try:
            for rel, (target, existed, data) in targets.items():
                if existed:
                    atomic_write_bytes(target, data)
                    restored.append(f"work/{rel}")
                elif target.is_file():
                    target.unlink()
                    removed.append(f"work/{rel}")
            manifest["undone_at"] = utc_now_iso()
            atomic_write_json(manifest_path, manifest)
        except OSError:
            for rel, (target, _existed, _data) in targets.items():
                was_present, original_bytes = originals[rel]
                try:
                    if was_present:
                        atomic_write_bytes(target, original_bytes)
                    else:
                        target.unlink(missing_ok=True)
                except OSError:
                    pass
            return UndoResult(ok=False, patch_id=patch_id, message="撤销写入失败，已回滚本次撤销操作")

        return UndoResult(
            ok=True,
            patch_id=manifest["patch_id"],
            restored_files=restored,
            removed_new_files=removed,
            message=f"Restored {len(restored)} file(s) and removed {len(removed)} new file(s).",
        )

    def list_snapshots(self) -> list[dict[str, Any]]:
        """List available patch snapshots ordered newest first."""
        if not self.ws.versions_dir.is_dir():
            return []
        records: list[dict[str, Any]] = []
        for sub in sorted(self.ws.versions_dir.iterdir()):
            manifest_path = sub / "manifest.json"
            if sub.is_dir() and manifest_path.is_file():
                try:
                    data = json.loads(manifest_path.read_text(encoding="utf-8"))
                    if isinstance(data, dict):
                        records.append(data)
                except (OSError, ValueError):
                    continue
        records.sort(
            key=lambda r: (
                str(r.get("created_at") or ""),
                int(r.get("seq") or 0),
                int(r.get("created_at_ns") or 0),
            ),
            reverse=True,
        )
        return records

    def list_revisions_with_diffs(self, *, max_preview_chars: int = 4000) -> list[dict[str, Any]]:
        """List patch snapshots enriched with before/after text previews and figure template metadata."""
        text_exts = {".md", ".markdown", ".txt", ".tex", ".py", ".json", ".csv", ".yaml", ".yml", ".html"}
        revisions: list[dict[str, Any]] = []

        for manifest in self.list_snapshots():
            patch_id = str(manifest.get("patch_id") or "")
            if not patch_id:
                continue
            snap_dir = self.snapshot_dir(patch_id)
            meta = manifest.get("metadata") if isinstance(manifest.get("metadata"), dict) else {}
            files = manifest.get("files") if isinstance(manifest.get("files"), list) else []
            schema_v = int(manifest.get("schema_version") or 1)

            primary_rel = ""
            before_text: str | None = None
            after_text: str | None = None

            def _decode_preview(raw: bytes) -> str:
                txt = raw.decode("utf-8", errors="replace").replace("\r\n", "\n")
                if len(txt) > max_preview_chars:
                    return txt[:max_preview_chars] + "\n…（内容已截断）"
                return txt

            for item in files:
                if not isinstance(item, dict):
                    continue
                rel = str(item.get("rel_path") or "").strip()
                if not rel:
                    continue
                if not primary_rel:
                    primary_rel = rel
                if Path(rel).suffix.lower() not in text_exts or before_text is not None:
                    continue
                primary_rel = rel
                try:
                    if schema_v == 2 and (snap_dir / "before.zip").is_file():
                        with ZipFile(snap_dir / "before.zip") as archive:
                            before_text = _decode_preview(archive.read(rel)) if rel in archive.namelist() else ""
                        after_zip = snap_dir / "after.zip"
                        if after_zip.is_file():
                            with ZipFile(after_zip) as archive:
                                after_text = _decode_preview(archive.read(rel)) if rel in archive.namelist() else ""
                        else:
                            cur_target = self.ws.ensure_within_workspace(rel)
                            after_text = _decode_preview(cur_target.read_bytes()) if cur_target.is_file() else ""
                    else:
                        files_dir = snap_dir / "files"
                        backup = self.ws.ensure_within_dir(files_dir / rel, files_dir)
                        before_text = _decode_preview(backup.read_bytes()) if backup.is_file() else ""
                        cur_target = self.ws.ensure_within_work(rel)
                        after_text = _decode_preview(cur_target.read_bytes()) if cur_target.is_file() else ""
                except (OSError, ValueError, KeyError):
                    continue

            stage = str(meta.get("stage") or meta.get("unit") or "局部修订")
            if meta.get("kind") == "figure_redraw":
                stage = "论文配图"

            src_region = meta.get("source_region") if isinstance(meta.get("source_region"), dict) else None
            region_label = str(meta.get("region_label") or (src_region.get("region_label") if src_region else "") or "") or None
            revisions.append(
                {
                    "id": patch_id,
                    "patch_id": patch_id,
                    "created_at": str(manifest.get("created_at") or ""),
                    "stage": stage,
                    "source_file": str(meta.get("source_file") or primary_rel),
                    "summary": str(manifest.get("label") or meta.get("instruction") or f"修订 {primary_rel or patch_id}"),
                    "undone": bool(manifest.get("undone_at")),
                    "files": [str(f.get("rel_path") or "") for f in files if isinstance(f, dict) and f.get("rel_path")],
                    "before_content": before_text,
                    "after_content": after_text,
                    "fig_id": str(meta.get("fig_id") or "") or None,
                    "region_label": region_label,
                    "source_region": src_region,
                    "before_tpl_id": str(meta.get("before_tpl_id") or "") or None,
                    "before_palette": str(meta.get("before_palette") or "") or None,
                    "after_tpl_id": str(meta.get("after_tpl_id") or "") or None,
                    "after_palette": str(meta.get("after_palette") or "") or None,
                    "before_caption": meta.get("before_caption") if isinstance(meta.get("before_caption"), str) else None,
                    "after_caption": meta.get("after_caption") if isinstance(meta.get("after_caption"), str) else None,
                }
            )
        return revisions
