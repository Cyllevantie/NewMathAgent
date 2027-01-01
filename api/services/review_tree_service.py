# -*- coding: utf-8 -*-
"""Aggregate per-stage sub-agent review tree from run.log.jsonl and verdict records.

All facts are derived from persisted logs and persisted verdicts. Historical rounds
without per-track status persistence report track completion plus batch verdict
rather than fabricating per-track pass/fail outcomes.

Incremental cache keeps ONLY aggregated small state in memory and reads appended
log bytes from the previous byte offset, so multi-megabyte run.log files are never
re-read or retained in RAM on every poll.
"""
from __future__ import annotations

from collections import OrderedDict
from datetime import datetime
import json
import logging
from pathlib import Path
import re
import threading
from typing import Any

logger = logging.getLogger(__name__)

TRACK_LABELS: dict[str, str] = {
    "proof_counterexample": "数学推导与反例",
    "task_mechanism": "机理与模型保真",
    "cross_question_symbols": "跨问符号与量纲",
    "code_fidelity_and_handoff": "代码忠实度与交接",
    "transcription_check": "公式转录核验",
    "paper_cross_consistency": "论文数据一致性",
    "style_compliance": "写作规范合规",
    "layout": "排版与版面精修",
    "formula_review": "终稿公式复核",
    "robustness": "稳健性审查",
}

_ROLE_PREFIX_RE = re.compile(r"^\[([^\]\s]{1,80})\]\s?")
_ROUND_RE = re.compile(r"第\s*(\d+)\s*轮")
_WAVE_RE = re.compile(r"第\s*(\d+)\s*组")

_CACHE_LOCK = threading.Lock()
_CACHE: OrderedDict[str, dict[str, Any]] = OrderedDict()
MAX_CACHED_WORKSPACES = 32
MAX_CLOSED_BATCHES_PER_UNIT = 60
MAX_SPECIALIST_RUNS_PER_KEY = 12


def invalidate_review_tree(ws_or_project_id: Any) -> None:
    """Evict cached review-tree state for a deleted or reset workspace."""
    key_prefix = ""
    exact_key = ""
    if hasattr(ws_or_project_id, "run_log_jsonl"):
        exact_key = str(ws_or_project_id.run_log_jsonl)
    else:
        key_prefix = str(ws_or_project_id or "").strip()
    with _CACHE_LOCK:
        if exact_key:
            _CACHE.pop(exact_key, None)
        elif key_prefix:
            for k in [k for k in _CACHE if key_prefix in k]:
                _CACHE.pop(k, None)


def _parse_ts(value: str) -> float | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _parse_role(message: str) -> tuple[str, str, str] | None:
    m = _ROLE_PREFIX_RE.match(message or "")
    if not m:
        return None
    role = m.group(1)
    if role in ("primary", "engine", "system"):
        return None
    if "/" in role:
        head, sub = role.rsplit("/", 1)
        if ":judge" in head:
            return role, sub, "judge"
        return role, sub, "specialist"
    tail = role.split(":", 1)[-1] if ":" in role else role
    if role.startswith(("U1:", "U2:", "U3:", "U4:", "U5:")):
        return role, tail, "specialist"
    return None


def _new_track(key: str, kind: str, ts: str, ts_epoch: float | None) -> dict[str, Any]:
    return {
        "key": key,
        "label": TRACK_LABELS.get(key, key),
        "kind": kind,
        "start_ts": ts,
        "end_ts": ts,
        "_start_epoch": ts_epoch,
        "_end_epoch": ts_epoch,
        "duration_s": 0.0,
        "steps": 0,
        "tools": 0,
        "log_lines": 0,
        "last_message": "",
        "status": "running",
        "summary": "",
        "issues": [],
        "verdict_status": "",
        "reused": False,
    }


class _StageAccumulator:
    """State machine fed one log entry at a time; bounded retained batch count."""

    def __init__(self, unit: str) -> None:
        self.unit = unit
        self.closed_batches: list[dict[str, Any]] = []
        self.open_batch: dict[str, Any] | None = None
        self.specialists: dict[str, list[dict[str, Any]]] = {}
        self.review_seq = 0

    def _touch_track(self, track: dict[str, Any], ts: str, ts_epoch: float | None, entry: dict[str, Any]) -> None:
        track["end_ts"] = ts
        track["_end_epoch"] = ts_epoch
        s, e = track["_start_epoch"], track["_end_epoch"]
        track["duration_s"] = round(max(0.0, e - s), 1) if (s and e) else 0.0
        track["log_lines"] += 1
        tag = str(entry.get("tag") or "")
        if tag == "model_step":
            track["steps"] += 1
        elif tag.startswith("tool:"):
            track["tools"] += 1
        msg = str(entry.get("message") or "")
        if tag == "think" and msg and len(msg) > 24 and not track["last_message"]:
            track["last_message"] = msg[:180]
        elif entry.get("level") == "error" and tag == "turn_failed":
            track["had_error"] = True

    def _seal_batch(self, batch: dict[str, Any], *, status: str, verdict_label: str) -> dict[str, Any]:
        out_tracks: list[dict[str, Any]] = []
        for tr in batch["tracks"].values():
            t = {k: v for k, v in tr.items() if not k.startswith("_")}
            if t["log_lines"] == 0:
                t["status"] = "reused"
                t["reused"] = True
            elif status == "running":
                last_epoch = batch["_last_epoch"] or batch["_start_epoch"] or 0
                tr_end = tr["_end_epoch"] or tr["_start_epoch"] or 0
                t["status"] = "running" if (last_epoch - tr_end) < 45 else "completed"
            else:
                t["status"] = "completed"
            out_tracks.append(t)
        b = {k: v for k, v in batch.items() if not k.startswith("_") and k != "tracks"}
        b["tracks"] = out_tracks
        b["status"] = status
        b["verdict_label"] = verdict_label
        b["ended_at"] = batch.get("ended_at") or batch["started_at"]
        return b

    def _close_batch(self, ts: str, ts_epoch: float | None, *, status: str, verdict_label: str, interrupted: bool = False) -> None:
        batch = self.open_batch
        if batch is None:
            return
        batch["ended_at"] = ts
        batch["_end_epoch"] = ts_epoch
        s, e = batch["_start_epoch"], ts_epoch
        batch["duration_s"] = round(max(0.0, (e or 0) - (s or 0)), 1)
        sealed = self._seal_batch(batch, status=status, verdict_label=verdict_label)
        self.closed_batches.append(sealed)
        if len(self.closed_batches) > MAX_CLOSED_BATCHES_PER_UNIT:
            self.closed_batches = self.closed_batches[-MAX_CLOSED_BATCHES_PER_UNIT:]
        self.open_batch = None

    def feed(self, entry: dict[str, Any]) -> None:
        unit = str(entry.get("unit") or self.unit).upper()
        if unit != self.unit:
            return
        tag = str(entry.get("tag") or "")
        msg = str(entry.get("message") or "")
        ts = str(entry.get("timestamp") or "")
        ts_epoch = _parse_ts(ts)
        role_info = _parse_role(msg)

        if tag == "judge_started":
            for b in self.closed_batches:
                rep = b.get("repair")
                if isinstance(rep, dict) and not rep.get("_done"):
                    rep["_done"] = True
            if self.open_batch is not None:
                self._close_batch(ts, ts_epoch, status="completed", verdict_label="评审已结束", interrupted=True)
            self.review_seq += 1
            wave_m = _WAVE_RE.search(msg)
            self.open_batch = {
                "id": f"{self.unit.lower()}-b{self.review_seq}",
                "seq": self.review_seq,
                "wave": int(wave_m.group(1)) if wave_m else 0,
                "started_at": ts,
                "ended_at": "",
                "_start_epoch": ts_epoch,
                "_last_epoch": ts_epoch,
                "duration_s": 0.0,
                "status": "running",
                "verdict_label": "",
                "issues_count": 0,
                "issue_codes": [],
                "summary": "",
                "tracks": {},
                "repair": None,
            }
            return

        if tag == "judge_verdict" and self.open_batch is not None:
            if "未完成" in msg:
                st, lbl = "unavailable", msg
            elif "未通过" in msg:
                st, lbl = "verified_failure", msg
            elif "有建议" in msg:
                st, lbl = "advisory", msg
            elif "通过" in msg:
                st, lbl = "pass", msg
            else:
                st, lbl = "completed", msg
            self._close_batch(ts, ts_epoch, status=st, verdict_label=lbl)
            return

        if tag in ("u2_review", "stage_review"):
            if "沿用相同材料的评审记录" in msg and self.closed_batches:
                # A reused-verdict batch has no per-track logs; represent reused tracks explicitly.
                prev = self.closed_batches[-2] if len(self.closed_batches) >= 2 and not self.closed_batches[-1].get("tracks") else self.closed_batches[-1]
                curr = self.closed_batches[-1]
                if not curr.get("tracks"):
                    for prev_tr in prev.get("tracks", []):
                        rt = dict(prev_tr)
                        rt["status"] = "reused"
                        rt["reused"] = True
                        rt["duration_s"] = 0.0
                        rt["steps"] = 0
                        rt["summary"] = f"沿用第 {prev.get('seq')} 次评审的相同材料结论"
                        rt["issues"] = list(prev_tr.get("issues") or [])
                        rt["verdict_status"] = prev_tr.get("verdict_status") or ""
                        curr["tracks"].append(rt)
            if "定向返修" in msg:
                count_m = re.search(r"（(\d+)\s*项）", msg)
                for b in reversed(self.closed_batches):
                    if b.get("repair") is None:
                        b["repair"] = {
                            "issue_count": int(count_m.group(1)) if count_m else 0,
                            "summary": msg[:200],
                            "started_at": ts,
                            "ended_at": ts,
                            "_start_epoch": ts_epoch,
                            "_end_epoch": ts_epoch,
                            "duration_s": 0.0,
                            "steps": 0,
                        }
                        break
            return

        if role_info is not None:
            _role_raw, key, kind = role_info
            if kind == "judge" and self.open_batch is not None:
                batch = self.open_batch
                tr = batch["tracks"].get(key)
                if tr is None:
                    tr = _new_track(key, kind, ts, ts_epoch)
                    batch["tracks"][key] = tr
                self._touch_track(tr, ts, ts_epoch, entry)
                batch["_last_epoch"] = ts_epoch
                batch["ended_at"] = ts
            elif kind == "specialist":
                runs = self.specialists.setdefault(key, [])
                last = runs[-1] if runs else None
                last_end = (last.get("_end_epoch") or 0) if last else 0
                is_fresh = (
                    last is None
                    or last.get("closed")
                    or (last_end and ts_epoch and ts_epoch - last_end > 600)
                )
                if is_fresh:
                    if last is not None:
                        last["status"] = "completed"
                        last["closed"] = True
                    tr = _new_track(key, "specialist", ts, ts_epoch)
                    runs.append(tr)
                    last = tr
                self._touch_track(last, ts, ts_epoch, entry)
                if len(runs) > MAX_SPECIALIST_RUNS_PER_KEY:
                    self.specialists[key] = runs[-MAX_SPECIALIST_RUNS_PER_KEY:]
            return

        if msg.startswith("[primary]"):
            # Close any dangling specialist runs older than 5 min or when primary starts a new turn.
            for runs in self.specialists.values():
                last = runs[-1] if runs else None
                if last and not last.get("closed") and last_end_ok(last, ts_epoch):
                    last["status"] = "completed"
                    last["closed"] = True
            for b in reversed(self.closed_batches):
                rep = b.get("repair")
                if rep and not rep.get("_done"):
                    rep["ended_at"] = ts
                    rep["_end_epoch"] = ts_epoch
                    rep["duration_s"] = round(max(0.0, (ts_epoch or 0) - (rep["_start_epoch"] or 0)), 1)
                    if tag == "model_step":
                        rep["steps"] += 1
                    # Once judge_started begins a new batch, repair is done (handled on next judge_started).
                    break

    def export_batches(self) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        closed = []
        for b in self.closed_batches:
            clean_rep = None
            if b.get("repair"):
                clean_rep = {k: v for k, v in b["repair"].items() if not k.startswith("_")}
            b_out = {k: v for k, v in b.items() if k != "repair"}
            b_out["repair"] = clean_rep
            closed.append(b_out)
        if self.open_batch is not None:
            self.open_batch["duration_s"] = round(
                max(0.0, (self.open_batch["_last_epoch"] or 0) - (self.open_batch["_start_epoch"] or 0)), 1
            )
            b_open = self._seal_batch(
                self.open_batch,
                status="running",
                verdict_label=self.open_batch.get("verdict_label") or "子代理审查中",
            )
            closed.append(b_open)

        sp_list: list[dict[str, Any]] = []
        for runs in self.specialists.values():
            for r in runs:
                out = {k: v for k, v in r.items() if not k.startswith("_") and k != "closed" and k != "had_error"}
                if out["status"] == "running":
                    out["status"] = "completed"
                sp_list.append(out)
        sp_list.sort(key=lambda r: r.get("start_ts") or "")
        return closed, sp_list


def last_end_ok(track: dict[str, Any], ts_epoch: float | None) -> bool:
    le = track.get("_end_epoch")
    if le and ts_epoch:
        return ts_epoch - le > 120
    return True


def _read_history_verdicts(verdicts_dir: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    hp = verdicts_dir / "history.jsonl"
    if hp.is_file():
        try:
            with hp.open("r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        d = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(d, dict):
                        records.append(d)
        except OSError:
            pass
    if verdicts_dir.is_dir():
        for p in sorted(verdicts_dir.glob("*.verdict.json")):
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if isinstance(d, dict) and d.get("track_statuses"):
                created = str(d.get("created_at") or "")
                if any(r.get("gate_name") == d.get("gate_name") and r.get("created_at") == created for r in records):
                    continue
                issues_by_track: dict[str, list[dict[str, Any]]] = {}
                for iss in d.get("issues") or []:
                    if isinstance(iss, dict):
                        t = str(iss.get("track") or "")
                        bucket = issues_by_track.setdefault(t, [])
                        if len(bucket) < 8:
                            bucket.append({
                                "code": iss.get("code", ""),
                                "severity": iss.get("severity", "major"),
                                "description": str(iss.get("description") or "")[:220],
                            })
                records.append({
                    "gate_name": d.get("gate_name", ""),
                    "unit": d.get("unit", ""),
                    "status": d.get("status", ""),
                    "round_index": d.get("round_index", 1),
                    "created_at": created,
                    "track_statuses": d.get("track_statuses", {}),
                    "track_summaries": {k: (v or "")[:600] for k, v in (d.get("track_summaries") or {}).items()},
                    "issues_by_track": issues_by_track,
                    "reused_tracks": [],
                })
    return records


def _apply_verdicts(batches: list[dict[str, Any]], verdict_recs: list[dict[str, Any]], unit: str) -> None:
    used: set[int] = set()
    # First pass: exact track-set + timestamp proximity matching (prefer latest verdict records).
    for b in reversed(batches):
        if b.get("status") == "running":
            continue
        b_end = _parse_ts(str(b.get("ended_at") or "")) or 0
        b_start = _parse_ts(str(b.get("started_at") or "")) or 0
        b_keys = {t["key"] for t in b["tracks"]}
        best_idx = None
        best_score = 1e12
        for idx, rec in enumerate(verdict_recs):
            if idx in used or str(rec.get("unit") or "").upper() != unit:
                continue
            r_end = _parse_ts(str(rec.get("created_at") or ""))
            if r_end is None:
                continue
            r_keys = set((rec.get("track_statuses") or {}).keys())
            if r_keys and b_keys and not (r_keys & b_keys):
                continue
            # Verdict written at or slightly before judge_verdict batch end, never before the judge batch started.
            if r_end < b_start - 10 or r_end > b_end + 300:
                continue
            wave = int(rec.get("_wave") or 0)
            b_wave = int(b.get("wave") or 0)
            wave_penalty = 0 if (not wave or not b_wave or wave == b_wave) else 10000
            score = wave_penalty + abs(b_end - r_end)
            if score < best_score:
                best_score = score
                best_idx = idx
        if best_idx is None:
            continue
        used.add(best_idx)
        rec = verdict_recs[best_idx]
        ts_map = rec.get("track_statuses") or {}
        sums = rec.get("track_summaries") or {}
        issues = rec.get("issues_by_track") or {}
        for key, st in ts_map.items():
            found = next((t for t in b["tracks"] if t["key"] == key), None)
            if found is None:
                b["tracks"].append({
                    "key": key,
                    "label": TRACK_LABELS.get(key, key),
                    "kind": "judge",
                    "start_ts": b["started_at"],
                    "end_ts": b["ended_at"],
                    "duration_s": 0.0,
                    "steps": 0,
                    "tools": 0,
                    "log_lines": 0,
                    "last_message": "",
                    "status": "reused",
                    "summary": str(sums.get(key) or ""),
                    "issues": issues.get(key, []),
                    "verdict_status": st,
                    "reused": True,
                })
            else:
                found["verdict_status"] = st
                found["summary"] = str(sums.get(key) or "")
                found["issues"] = issues.get(key, [])
        codes: list[str] = []
        total_issues = 0
        for its in issues.values():
            total_issues += len(its)
            for it in its:
                if isinstance(it, dict) and it.get("code"):
                    codes.append(str(it["code"]))
        b["issue_codes"] = codes[:12]
        b["issues_count"] = int(b.get("repair", {}).get("issue_count") or 0) if b.get("repair") else max(total_issues, len(codes))


def build_review_tree(ws: Any) -> dict[str, Any]:
    log_path: Path = ws.run_log_jsonl
    verdicts_dir: Path = ws.verdicts_dir
    cache_key = str(log_path)
    try:
        st_size = log_path.stat().st_size if log_path.is_file() else 0
    except OSError:
        st_size = 0

    with _CACHE_LOCK:
        state = _CACHE.get(cache_key)
        if state is None or st_size < state["offset"]:
            state = {
                "offset": 0,
                "last_seq": 0,
                "accs": {u: _StageAccumulator(u) for u in ("U1", "U2", "U3", "U4", "U5")},
            }
            _CACHE[cache_key] = state
            while len(_CACHE) > MAX_CACHED_WORKSPACES:
                _CACHE.popitem(last=False)
        else:
            _CACHE.move_to_end(cache_key)

        if st_size > state["offset"]:
            try:
                with log_path.open("rb") as fh:
                    fh.seek(state["offset"])
                    chunk = fh.read(st_size - state["offset"])
            except OSError:
                chunk = b""
            # Only consume complete lines; leave partial trailing line for next call.
            last_nl = chunk.rfind(b"\n")
            if last_nl >= 0:
                complete = chunk[: last_nl + 1]
                state["offset"] += len(complete)
                for raw_line in complete.splitlines():
                    if not raw_line.strip():
                        continue
                    try:
                        entry = json.loads(raw_line.decode("utf-8", errors="replace"))
                    except ValueError:
                        continue
                    if not isinstance(entry, dict):
                        continue
                    seq = int(entry.get("seq") or 0)
                    if seq and seq <= state["last_seq"]:
                        continue
                    state["last_seq"] = max(state["last_seq"], seq)
                    u = str(entry.get("unit") or "").upper()
                    acc = state["accs"].get(u)
                    if acc is not None:
                        acc.feed(entry)

        verdict_recs = _read_history_verdicts(verdicts_dir)
        stages_out: dict[str, Any] = {}
        for unit, acc in state["accs"].items():
            batches, specialists = acc.export_batches()
            _apply_verdicts(batches, verdict_recs, unit)
            # Group sequential waves of the same review round (e.g. U5 Wave 1 -> Wave 2 -> one repair dispatch)
            # into one round node with secondary wave branches, matching the user-visible round numbers.
            rounds: list[dict[str, Any]] = []
            for b in batches:
                rep = b.get("repair")
                if int(b.get("wave") or 0) >= 2 and rounds and not rounds[-1].get("repair"):
                    # Wave 2 of the same review round joins Wave 1 as a parallel branch under one round.
                    grp = rounds[-1]
                    grp["waves"].append(b)
                    grp["ended_at"] = b.get("ended_at") or grp["ended_at"]
                    ranks = {"verified_failure": 4, "unavailable": 3, "advisory": 2, "pass": 1, "running": 0}
                    prev_status = str(grp.get("status") or "")
                    b_status = str(b.get("status") or "")
                    if ranks.get(b_status, 0) > ranks.get(prev_status, 0):
                        grp["status"] = b_status
                        if b.get("verdict_label"):
                            grp["verdict_label"] = b["verdict_label"]
                    else:
                        grp["verdict_label"] = grp.get("verdict_label") or b.get("verdict_label") or ""
                    grp["tracks"].extend(b.get("tracks") or [])
                    grp["issues_count"] = int(grp.get("issues_count") or 0) + int(b.get("issues_count") or 0)
                    merged_codes = list(grp.get("issue_codes") or [])
                    for code in b.get("issue_codes") or []:
                        if code and code not in merged_codes:
                            merged_codes.append(code)
                    grp["issue_codes"] = merged_codes[:12]
                    if b.get("repair"):
                        grp["repair"] = b["repair"]
                    continue
                rounds.append({
                    "id": f"{unit.lower()}-r{len(rounds) + 1}",
                    "seq": len(rounds) + 1,
                    "started_at": b["started_at"],
                    "ended_at": b.get("ended_at") or "",
                    "duration_s": b.get("duration_s") or 0,
                    "status": b["status"],
                    "verdict_label": b.get("verdict_label") or "",
                    "issues_count": b.get("issues_count") or 0,
                    "issue_codes": b.get("issue_codes") or [],
                    "repair": rep,
                    "tracks": list(b.get("tracks") or []),
                    "waves": [b],
                })
            for r in rounds:
                if r.get("waves") and len(r["waves"]) > 1:
                    r["duration_s"] = round(sum(w.get("duration_s") or 0 for w in r["waves"]), 1)
            active_reviews = sum(1 for r in rounds if r.get("status") == "running")
            latest = rounds[-1] if rounds else None
            stages_out[unit] = {
                "review_count": len(rounds),
                "active_reviews": active_reviews,
                "latest_status": latest.get("status") if latest else "",
                "batches": rounds,
                "specialists": specialists,
            }
        return {"stages": stages_out}
