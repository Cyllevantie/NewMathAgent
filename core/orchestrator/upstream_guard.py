"""Out-of-process byte snapshot guard that protects locked upstream artifacts and 产物/原始数据/."""

from __future__ import annotations

import hashlib
import re
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from core.workspace.paths import WorkspacePaths
from lib.utils.atomic_write import replace_with_retry
from lib.utils.safe_walk import walk_files
from lib.validators.derivation_evidence import EQUATION_ID, derivation_hashes

_ZH_DIGITS = {"零": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
_SEG_QUESTION_RE = re.compile(
    r"^(?:q|p|problem[_-]?|task[_-]?|sub[_-]?|model[_-]?)(\d+)(?:[_\-.].*)?$",
    re.IGNORECASE,
)
_MD_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
_HEADING_EN_Q_RE = re.compile(
    r"(?:^|[\s(\[【（:#.\-])(?:q|question|problem|task|sub[\s_-]*problem)[\s._-]*(\d+)\b",
    re.IGNORECASE,
)
_HEADING_EN_P_RE = re.compile(
    r"(?:^|[\s(\[【（#])p(\d+)(?:$|[\s:：.\-)\]])",
    re.IGNORECASE,
)
_HEADING_ZH_NUM_RE = re.compile(r"(?:子?问题|题目|任务)\s*(\d+)|第\s*(\d+)\s*问")
_HEADING_ZH_HAN_RE = re.compile(r"(?:子?问题|题目|任务)\s*([一二三四五六七八九十]+)|第\s*([一二三四五六七八九十]+)\s*问")


def _zh_numeral_to_int(token: str) -> int | None:
    s = str(token or "").strip()
    if not s:
        return None
    if s == "十":
        return 10
    if "十" in s:
        left, _, right = s.partition("十")
        tens = _ZH_DIGITS.get(left, 1) if left else 1
        ones = _ZH_DIGITS.get(right, 0) if right else 0
        if (left and left not in _ZH_DIGITS) or (right and right not in _ZH_DIGITS):
            return None
        return tens * 10 + ones
    if len(s) == 1 and s in _ZH_DIGITS and _ZH_DIGITS[s] > 0:
        return _ZH_DIGITS[s]
    return None


def _segment_question_number(seg: str) -> int | None:
    m = _SEG_QUESTION_RE.fullmatch(str(seg or "").strip())
    return int(m.group(1)) if m else None


def _heading_question_number(heading: str) -> int | None:
    text = str(heading or "").strip()
    if not text:
        return None
    for rx in (_HEADING_EN_Q_RE, _HEADING_EN_P_RE):
        m = rx.search(text)
        if m:
            return int(m.group(1))
    m = _HEADING_ZH_NUM_RE.search(text)
    if m:
        raw = m.group(1) or m.group(2)
        return int(raw) if raw else None
    m = _HEADING_ZH_HAN_RE.search(text)
    if m:
        raw = m.group(1) or m.group(2)
        return _zh_numeral_to_int(raw) if raw else None
    return None


def _scoped_derivation_blocks(target: Path, scope: str) -> dict[str, str]:
    """Match equation blocks belonging to a derivation fragment scope (e.g. 'q1') by eq_id segment or heading."""
    hashes = derivation_hashes(target)
    if not hashes:
        return {}
    scope_low = scope.strip().lower()
    if not scope_low:
        return {}
    scope_q = _segment_question_number(scope_low)
    matched: dict[str, str] = {}

    for key, value in hashes.items():
        seg = key.split(":")[1].lower()
        if seg == scope_low or seg.startswith((f"{scope_low}_", f"{scope_low}-", f"{scope_low}.")):
            matched[key] = value
        elif scope_q is not None and _segment_question_number(seg) == scope_q:
            matched[key] = value

    if scope_q is not None:
        try:
            source = target.read_text(encoding="utf-8-sig")
        except OSError:
            source = ""
        active_by_level: dict[int, int] = {}
        for line in source.splitlines():
            hm = _MD_HEADING_RE.match(line)
            if hm:
                level = len(hm.group(1))
                for lvl in [k for k in active_by_level if k >= level]:
                    del active_by_level[lvl]
                q_num = _heading_question_number(hm.group(2))
                if q_num is not None:
                    active_by_level[level] = q_num
                continue
            if not active_by_level:
                continue
            active_q = active_by_level[max(active_by_level)]
            if active_q != scope_q:
                continue
            for em in EQUATION_ID.finditer(line):
                eq_id = em.group()
                if eq_id in hashes and eq_id not in matched:
                    explicit_q = _segment_question_number(eq_id.split(":")[1].lower())
                    if explicit_q is None or explicit_q == scope_q:
                        matched[eq_id] = hashes[eq_id]
    return matched


def _sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


@dataclass
class GuardSnapshot:
    """Captured exact bytes and SHA256 hashes of protected files before a unit turn executes."""

    unit: str
    protected_files: dict[str, tuple[str, bytes]] = field(default_factory=dict)
    fragments: dict[str, dict[str, str]] = field(default_factory=dict)
    raw_data_files: dict[str, tuple[str, bytes]] = field(default_factory=dict)
    protected_absent: set[str] = field(default_factory=set)


@dataclass(frozen=True)
class GuardReport:
    """Result of verifying protected files after a unit turn, with automatic byte restoration."""

    ok: bool
    restored: list[str] = field(default_factory=list)
    removed_extra_raw: list[str] = field(default_factory=list)
    violations: list[str] = field(default_factory=list)


class UpstreamGuard:
    """Snapshots locked upstream files and 产物/原始数据/ and restores tampered bytes out-of-process."""

    def __init__(self, ws: WorkspacePaths) -> None:
        self.ws = ws

    def prepare_unit(
        self,
        unit: str,
        *,
        protected_work_paths: Iterable[str] = (),
    ) -> GuardSnapshot:
        """Capture exact bytes for all protected work/ files and everything under 产物/原始数据/."""
        snap = GuardSnapshot(unit=unit)

        paths = {
            str(p).strip().replace("\\", "/").removeprefix("work/")
            for p in protected_work_paths
            if str(p).strip()
        }
        for rel in sorted(paths):
            no_frag = rel.split("#", 1)[0].strip()
            cleaned = no_frag[len("work/") :] if no_frag.startswith("work/") else no_frag
            if not cleaned:
                continue
            target = self.ws.ensure_within_work(cleaned)
            if target.is_file():
                if cleaned == "reports/DERIVATION_LEDGER.md" and cleaned not in paths:
                    # Always register fragment-lock mode so zero matched blocks never silently
                    # escalates into a whole-file byte lock that rolls back unlocked questions.
                    snap.fragments.setdefault(cleaned, {})
                    scope = rel.partition("#")[2].strip().lower()
                    if scope:
                        blocks = _scoped_derivation_blocks(target, scope)
                        if blocks:
                            snap.fragments[cleaned].update(blocks)
                raw = target.read_bytes()
                snap.protected_files[cleaned] = (_sha256_bytes(raw), raw)
            else:
                snap.protected_absent.add(cleaned)

        raw_root = self.ws.deliverable_raw_data_dir
        if raw_root.is_dir():
            for path, rel in walk_files(raw_root):
                raw = path.read_bytes()
                snap.raw_data_files[rel] = (_sha256_bytes(raw), raw)

        return snap

    def verify_and_restore(self, snapshot: GuardSnapshot, *, read_only: bool = False) -> GuardReport:
        """Detect any out-of-scope mutation or deletion and immediately restore original bytes."""
        restored: list[str] = []
        removed_extra: list[str] = []
        violations: list[str] = []

        for rel in sorted(snapshot.protected_absent):
            target = self.ws.ensure_within_work(rel)
            if target.exists():
                quarantine = self.ws.tmp_dir / f"guard-{uuid.uuid4().hex}"
                quarantine.parent.mkdir(parents=True, exist_ok=True)
                if target.is_dir():
                    import shutil

                    shutil.move(str(target), str(quarantine))
                else:
                    replace_with_retry(target, quarantine)
                violations.append(f"Locked absent path was created and quarantined: work/{rel}")

        if read_only:
            for path, rel in walk_files(self.ws.work_dir):
                if rel not in snapshot.protected_files:
                    quarantine = self.ws.tmp_dir / f"review-{uuid.uuid4().hex}"
                    quarantine.parent.mkdir(parents=True, exist_ok=True)
                    replace_with_retry(path, quarantine)
                    violations.append(f"File added during read-only review: work/{rel}")

        for rel, (expected_sha, original_bytes) in sorted(snapshot.protected_files.items()):
            target = self.ws.ensure_within_work(rel)
            if not target.is_file():
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(original_bytes)
                if rel == "reports/LITERATURE_LEDGER.json":
                    from core.workspace.citation_versions import rollback_verified_append
                    rollback_verified_append(self.ws, expected_sha)
                restored.append(f"work/{rel}")
                violations.append(f"Protected upstream file deleted and restored: work/{rel}")
            else:
                curr = target.read_bytes()
                if rel in snapshot.fragments:
                    current = derivation_hashes(target)
                    if all(current.get(key) == value for key, value in snapshot.fragments[rel].items()):
                        continue
                if _sha256_bytes(curr) != expected_sha:
                    if rel == "reports/LITERATURE_LEDGER.json":
                        from core.workspace.citation_versions import (
                            is_verified_append,
                            rollback_verified_append,
                        )
                        if is_verified_append(self.ws, expected_sha, curr):
                            continue
                        target.write_bytes(original_bytes)
                        rollback_verified_append(self.ws, expected_sha)
                    else:
                        target.write_bytes(original_bytes)
                    restored.append(f"work/{rel}")
                    violations.append(f"Protected upstream file tampered and restored: work/{rel}")

        raw_root = self.ws.deliverable_raw_data_dir
        for rel, (expected_sha, original_bytes) in sorted(snapshot.raw_data_files.items()):
            target = self.ws.ensure_within_dir(rel, raw_root)
            if not target.is_file():
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(original_bytes)
                restored.append(f"产物/原始数据/{rel}")
                violations.append(f"Immutable raw data deleted and restored: 产物/原始数据/{rel}")
            else:
                curr = target.read_bytes()
                if _sha256_bytes(curr) != expected_sha:
                    target.write_bytes(original_bytes)
                    restored.append(f"产物/原始数据/{rel}")
                    violations.append(f"Immutable raw data tampered and restored: 产物/原始数据/{rel}")

        # Remove unauthorized files dropped inside 产物/原始数据/.
        if raw_root.is_dir():
            for path, rel in walk_files(raw_root):
                if rel not in snapshot.raw_data_files:
                    path.unlink(missing_ok=True)
                    removed_extra.append(f"产物/原始数据/{rel}")
                    violations.append(f"Unauthorized file removed from immutable raw data: 产物/原始数据/{rel}")

        return GuardReport(
            ok=len(violations) == 0,
            restored=restored,
            removed_extra_raw=removed_extra,
            violations=violations,
        )
