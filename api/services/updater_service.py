"""GitHub branch update checker and safe in-place updater that preserves workspaces and configs."""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx

from core.contracts.app_paths import AppPaths
from core.contracts.schemas import ProxyConfig, utc_now_iso
from core.runner.profile_router import apply_proxy_env, load_model_profile
from core.runner.subprocess_utils import run_cancellable_subprocess
from lib.utils.atomic_write import atomic_write_bytes, atomic_write_json

logger = logging.getLogger(__name__)

DEFAULT_REPO_URL = "https://github.com/Cyllevantie/NewMathAgent.git"
DEFAULT_BRANCH = "main"
MAX_UPDATE_BACKUPS = 3
_CHECK_CACHE_TTL_S = 45.0
_GITHUB_URL_RE = re.compile(
    r"(?:github\.com[:/])([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$",
    re.IGNORECASE,
)
_COMMIT_SHA_RE = re.compile(r"^[0-9a-fA-F]{40}$")

# Directories and files strictly preserved during in-place updates (never overwritten or removed).
PROTECTED_TOP_LEVEL: frozenset[str] = frozenset(
    {
        ".env",
        ".env.local",
        "config",
        "workspaces",
        "logs",
        ".venv",
        ".git",
        ".nma_update_backups",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        "work",
        ".workspace",
        ".nma_monitor",
    }
)
PROTECTED_REL_PREFIXES: tuple[str, ...] = (
    "web/node_modules",
)
REQUIRED_REPO_SENTINELS: tuple[str, ...] = (
    "api/app.py",
    "core/contracts/app_paths.py",
    "web/package.json",
)

_UPDATE_LOCK = threading.Lock()
_CACHE_LOCK = threading.Lock()
_CHECK_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}


class ActiveTaskConflictError(RuntimeError):
    """Raised when an update is requested while workspace runs or operations are still active."""

    def __init__(self, active_tasks: list[dict[str, Any]]) -> None:
        self.active_tasks = list(active_tasks)
        labels = [
            (f"{t.get('project_name') or t.get('project_id')}({t.get('kind')})" if t.get("project_id") else str(t.get("kind")))
            for t in active_tasks[:4]
        ]
        summary = "、".join(labels) if labels else "后台任务"
        super().__init__(f"检测到有进行中的任务（{summary}），请先暂停或等待任务完成后再更新。")


def _is_protected_rel(rel_posix: str) -> bool:
    norm = rel_posix.strip().lstrip("/").replace("\\", "/")
    if not norm:
        return True
    first = norm.split("/", 1)[0]
    if first in PROTECTED_TOP_LEVEL:
        return True
    for prefix in PROTECTED_REL_PREFIXES:
        if norm == prefix or norm.startswith(prefix + "/"):
            return True
    return False


def _parse_github_slug(remote_url: str) -> tuple[str, str]:
    m = _GITHUB_URL_RE.search(str(remote_url or "").strip())
    if not m:
        return "Cyllevantie", "NewMathAgent"
    return m.group(1), m.group(2)


def _git_bin() -> str | None:
    return shutil.which("git.exe") or shutil.which("git")


def _run_git(
    args: list[str],
    cwd: Path,
    *,
    proxy: ProxyConfig | None = None,
    timeout_s: float = 30.0,
) -> subprocess.CompletedProcess[str]:
    git = _git_bin()
    if not git:
        raise FileNotFoundError("git executable not found")
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    if proxy is not None:
        env = apply_proxy_env(env, proxy)
    # On timeout the whole git process tree must be terminated; plain subprocess.run
    # leaves git-remote-https children running as orphans long after the check fails.
    rc, stdout_text, stderr_text = run_cancellable_subprocess(
        [git, *args],
        cwd=cwd,
        env=env,
        timeout_s=timeout_s,
        cancel_message="更新检查已取消",
    )
    return subprocess.CompletedProcess([git, *args], rc, stdout_text, stderr_text)


def _build_httpx_client(proxy: ProxyConfig | None, timeout_s: float = 15.0) -> httpx.Client:
    kwargs: dict[str, Any] = {
        "timeout": timeout_s,
        "follow_redirects": True,
        "headers": {
            "Accept": "application/vnd.github+json",
            "User-Agent": "NewMathAgent-Updater/1.0",
        },
    }
    if proxy is None or proxy.mode == "system":
        kwargs["trust_env"] = True
    elif proxy.mode == "direct":
        kwargs["trust_env"] = False
    else:
        kwargs["trust_env"] = False
        mounts: dict[str, httpx.HTTPTransport] = {}
        if proxy.http_proxy:
            mounts["http://"] = httpx.HTTPTransport(proxy=proxy.http_proxy)
        if proxy.https_proxy:
            mounts["https://"] = httpx.HTTPTransport(proxy=proxy.https_proxy)
        if mounts:
            kwargs["mounts"] = mounts
    return httpx.Client(**kwargs)


def _load_version_state(paths: AppPaths) -> dict[str, Any]:
    if not paths.version_state_file.is_file():
        return {}
    try:
        raw = json.loads(paths.version_state_file.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except (OSError, ValueError):
        return {}


def _detect_local_repo_info(paths: AppPaths) -> dict[str, Any]:
    state = _load_version_state(paths)
    is_git = bool(_git_bin() and (paths.root / ".git").exists())
    branch = str(state.get("branch") or DEFAULT_BRANCH).strip() or DEFAULT_BRANCH
    remote_url = str(state.get("repo_url") or DEFAULT_REPO_URL).strip() or DEFAULT_REPO_URL
    local_sha = str(state.get("commit_sha") or "").strip()
    local_date = str(state.get("updated_at") or "").strip()
    local_message = str(state.get("commit_message") or "").strip()

    if is_git:
        r_branch = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], paths.root, timeout_s=10)
        if r_branch.returncode == 0:
            b = r_branch.stdout.strip()
            if b and b != "HEAD":
                branch = b
        r_remote = _run_git(["remote", "get-url", "origin"], paths.root, timeout_s=10)
        if r_remote.returncode == 0 and r_remote.stdout.strip():
            remote_url = r_remote.stdout.strip()
        r_head = _run_git(["log", "-1", "--format=%H%x1f%cI%x1f%s"], paths.root, timeout_s=10)
        if r_head.returncode == 0 and "\x1f" in r_head.stdout:
            parts = r_head.stdout.strip().split("\x1f", 2)
            if len(parts) == 3:
                local_sha, local_date, local_message = parts[0].strip(), parts[1].strip(), parts[2].strip()

    owner, repo = _parse_github_slug(remote_url)
    return {
        "is_git_repo": is_git,
        "branch": branch,
        "remote_url": remote_url,
        "owner": owner,
        "repo": repo,
        "repo_slug": f"{owner}/{repo}",
        "local_sha": local_sha,
        "local_short_sha": local_sha[:7] if local_sha else "",
        "local_date": local_date,
        "local_message": local_message,
    }


def _fetch_github_latest_commit(
    owner: str,
    repo: str,
    branch: str,
    proxy: ProxyConfig | None,
    *,
    ref: str = "",
) -> tuple[str, str]:
    """Resolve (commit_sha, first_line_message) for a branch or commit ref via GitHub API, best-effort."""
    url = f"https://api.github.com/repos/{owner}/{repo}/commits"
    target_ref = str(ref or branch).strip() or branch
    try:
        with _build_httpx_client(proxy, timeout_s=15.0) as client:
            resp = client.get(url, params={"sha": target_ref, "per_page": 1})
            if resp.status_code != 200:
                return "", ""
            payload = resp.json()
    except Exception:
        logger.debug("Could not fetch GitHub commit metadata for %s/%s@%s", owner, repo, target_ref, exc_info=True)
        return "", ""
    top: Any = payload[0] if isinstance(payload, list) and payload else payload
    if not isinstance(top, dict):
        return "", ""
    sha = str(top.get("sha") or "").strip()
    commit_obj = top.get("commit") or {}
    msg = str(commit_obj.get("message") or "").splitlines()[0].strip() if isinstance(commit_obj, dict) else ""
    return sha, msg


def _check_via_github_api(
    owner: str,
    repo: str,
    branch: str,
    local_sha: str,
    proxy: ProxyConfig | None,
) -> dict[str, Any]:
    url = f"https://api.github.com/repos/{owner}/{repo}/commits"
    with _build_httpx_client(proxy, timeout_s=15.0) as client:
        resp = client.get(url, params={"sha": branch, "per_page": 10})
        if resp.status_code != 200:
            raise RuntimeError(f"GitHub API 返回 HTTP {resp.status_code}")
        items = resp.json()
        if not isinstance(items, list) or not items:
            raise RuntimeError(f"未在远程分支 {branch} 找到提交记录")

    top = items[0]
    remote_sha = str(top.get("sha") or "").strip()
    top_commit = top.get("commit") or {}
    remote_message = str(top_commit.get("message") or "").splitlines()[0].strip()
    remote_date = str(((top_commit.get("committer") or {}).get("date")) or ((top_commit.get("author") or {}).get("date")) or "").strip()

    commits: list[dict[str, str]] = []
    found_local = False
    for entry in items:
        sha = str(entry.get("sha") or "").strip()
        if local_sha and sha == local_sha:
            found_local = True
            break
        c = entry.get("commit") or {}
        commits.append(
            {
                "sha": sha,
                "short_sha": sha[:7],
                "message": str(c.get("message") or "").splitlines()[0].strip(),
                "author": str(((c.get("author") or {}).get("name")) or "").strip(),
                "date": str(((c.get("committer") or {}).get("date")) or "").strip(),
            }
        )

    has_update = bool(remote_sha and remote_sha != local_sha)
    behind_count = len(commits) if has_update else 0
    if has_update and local_sha and not found_local:
        behind_count = max(behind_count, len(commits))

    return {
        "remote_sha": remote_sha,
        "remote_short_sha": remote_sha[:7],
        "remote_date": remote_date,
        "remote_message": remote_message,
        "has_update": has_update,
        "behind_count": behind_count,
        "ahead_count": 0,
        "commits": commits[:8],
    }


def _check_via_git(
    paths: AppPaths,
    info: dict[str, Any],
    proxy: ProxyConfig | None,
) -> dict[str, Any]:
    branch = info["branch"]
    local_sha = info["local_sha"]
    ls = _run_git(["ls-remote", "--heads", "origin", branch], paths.root, proxy=proxy, timeout_s=18.0)
    if ls.returncode != 0:
        raise RuntimeError((ls.stderr or ls.stdout or "git ls-remote 失败").strip()[:240])
    remote_sha = ""
    for line in ls.stdout.splitlines():
        parts = line.strip().split()
        if len(parts) >= 2 and parts[1].endswith(f"refs/heads/{branch}"):
            remote_sha = parts[0].strip()
            break
    if not remote_sha:
        raise RuntimeError(f"远程 origin 未找到分支 {branch}")

    if local_sha and remote_sha == local_sha:
        return {
            "remote_sha": remote_sha,
            "remote_short_sha": remote_sha[:7],
            "remote_date": info["local_date"],
            "remote_message": info["local_message"],
            "has_update": False,
            "behind_count": 0,
            "ahead_count": 0,
            "commits": [],
        }

    # Fetch remote branch metadata read-only into FETCH_HEAD (does NOT touch working tree).
    fetch = _run_git(["fetch", "--no-tags", "origin", branch], paths.root, proxy=proxy, timeout_s=35.0)
    if fetch.returncode != 0:
        raise RuntimeError((fetch.stderr or fetch.stdout or "git fetch 失败").strip()[:240])

    r_top = _run_git(["log", "-1", "FETCH_HEAD", "--format=%H%x1f%cI%x1f%s"], paths.root, timeout_s=10)
    remote_date = ""
    remote_message = ""
    if r_top.returncode == 0 and "\x1f" in r_top.stdout:
        parts = r_top.stdout.strip().split("\x1f", 2)
        if len(parts) == 3:
            remote_sha, remote_date, remote_message = parts[0].strip(), parts[1].strip(), parts[2].strip()

    behind_count = 0
    ahead_count = 0
    if local_sha:
        cnt = _run_git(["rev-list", "--left-right", "--count", "HEAD...FETCH_HEAD"], paths.root, timeout_s=10)
        if cnt.returncode == 0:
            nums = cnt.stdout.strip().split()
            if len(nums) == 2 and nums[0].isdigit() and nums[1].isdigit():
                ahead_count = int(nums[0])
                behind_count = int(nums[1])
    else:
        behind_count = 1

    commits: list[dict[str, str]] = []
    if behind_count > 0:
        log_range = f"HEAD..FETCH_HEAD" if local_sha else "FETCH_HEAD"
        r_log = _run_git(["log", log_range, "--format=%H%x1f%s%x1f%an%x1f%cI", "-n", "8"], paths.root, timeout_s=10)
        if r_log.returncode == 0:
            for line in r_log.stdout.splitlines():
                parts = line.split("\x1f")
                if len(parts) == 4:
                    commits.append(
                        {
                            "sha": parts[0].strip(),
                            "short_sha": parts[0].strip()[:7],
                            "message": parts[1].strip(),
                            "author": parts[2].strip(),
                            "date": parts[3].strip(),
                        }
                    )

    return {
        "remote_sha": remote_sha,
        "remote_short_sha": remote_sha[:7],
        "remote_date": remote_date,
        "remote_message": remote_message,
        "has_update": behind_count > 0,
        "behind_count": behind_count,
        "ahead_count": ahead_count,
        "commits": commits,
    }


def check_for_updates(
    paths: AppPaths,
    *,
    coordinator: Any | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Check whether the tracked GitHub branch has newer commits than the local installation."""
    active_tasks = coordinator.list_active_tasks() if coordinator is not None and hasattr(coordinator, "list_active_tasks") else []
    cache_key = str(paths.root.resolve())
    now_mono = time.monotonic()

    if not force:
        with _CACHE_LOCK:
            cached = _CHECK_CACHE.get(cache_key)
            if cached and (now_mono - cached[0]) < _CHECK_CACHE_TTL_S:
                snap = dict(cached[1])
                snap["active_tasks"] = active_tasks
                snap["can_update"] = len(active_tasks) == 0
                return snap

    profile = load_model_profile(paths)
    info = _detect_local_repo_info(paths)
    remote_result: dict[str, Any] | None = None
    err_msg = ""

    if info["is_git_repo"]:
        try:
            remote_result = _check_via_git(paths, info, profile.proxy)
        except Exception as exc:
            err_msg = str(exc)
            logger.debug("git update check failed; falling back to GitHub API: %s", exc)

    if remote_result is None:
        try:
            remote_result = _check_via_github_api(
                info["owner"],
                info["repo"],
                info["branch"],
                info["local_sha"],
                profile.proxy,
            )
            err_msg = ""
            if info["is_git_repo"] and info["local_sha"] and remote_result.get("has_update"):
                remote_sha = str(remote_result.get("remote_sha") or "").strip()
                if remote_sha and _COMMIT_SHA_RE.fullmatch(remote_sha):
                    try:
                        anc = _run_git(
                            ["merge-base", "--is-ancestor", remote_sha, "HEAD"],
                            paths.root,
                            timeout_s=10.0,
                        )
                        if anc.returncode == 0:
                            ahead_count = 0
                            cnt = _run_git(
                                ["rev-list", "--count", f"{remote_sha}..HEAD"],
                                paths.root,
                                timeout_s=10.0,
                            )
                            if cnt.returncode == 0 and cnt.stdout.strip().isdigit():
                                ahead_count = int(cnt.stdout.strip())
                            remote_result = {
                                **remote_result,
                                "has_update": False,
                                "behind_count": 0,
                                "ahead_count": ahead_count,
                                "commits": [],
                            }
                    except Exception:
                        logger.debug("Local git ancestor check failed for %s", remote_sha, exc_info=True)
        except Exception as exc:
            err_msg = err_msg or str(exc)

    checked_at = utc_now_iso()
    if remote_result is None:
        return {
            "ok": False,
            "branch": info["branch"],
            "repo_url": info["remote_url"],
            "repo_slug": info["repo_slug"],
            "install_dir": str(paths.root.resolve()),
            "is_git_repo": info["is_git_repo"],
            "local_sha": info["local_sha"],
            "local_short_sha": info["local_short_sha"],
            "local_date": info["local_date"],
            "local_message": info["local_message"],
            "remote_sha": "",
            "remote_short_sha": "",
            "remote_date": "",
            "remote_message": "",
            "has_update": False,
            "behind_count": 0,
            "ahead_count": 0,
            "commits": [],
            "active_tasks": active_tasks,
            "can_update": len(active_tasks) == 0,
            "checked_at": checked_at,
            "error": f"检查更新失败：{err_msg or '无法连接 GitHub'}",
        }

    payload: dict[str, Any] = {
        "ok": True,
        "branch": info["branch"],
        "repo_url": info["remote_url"],
        "repo_slug": info["repo_slug"],
        "install_dir": str(paths.root.resolve()),
        "is_git_repo": info["is_git_repo"],
        "local_sha": info["local_sha"],
        "local_short_sha": info["local_short_sha"],
        "local_date": info["local_date"],
        "local_message": info["local_message"],
        **remote_result,
        "active_tasks": active_tasks,
        "can_update": len(active_tasks) == 0,
        "checked_at": checked_at,
        "error": "",
    }
    with _CACHE_LOCK:
        _CHECK_CACHE[cache_key] = (now_mono, dict(payload))
    return payload


def _snapshot_user_config(paths: AppPaths, backup_dir: Path) -> None:
    """Create a safety snapshot of config/ and .env before applying an update."""
    backup_dir.mkdir(parents=True, exist_ok=True)
    if paths.env_file.is_file():
        shutil.copy2(paths.env_file, backup_dir / ".env")
    if paths.config_dir.is_dir():
        shutil.copytree(paths.config_dir, backup_dir / "config", dirs_exist_ok=True)


def _prune_old_update_backups(
    backup_root: Path,
    *,
    keep: int = MAX_UPDATE_BACKUPS,
    protect: Path | None = None,
) -> list[Path]:
    """Retain only the newest `keep` backup directories under `backup_root`.

    Removing stale snapshots caps plaintext `.env` backup accumulation on disk
    without ever failing an update when a Windows file lock prevents deletion.
    """
    if not backup_root.is_dir():
        return []
    limit = max(0, int(keep))
    try:
        candidates = [p for p in backup_root.iterdir() if p.is_dir() and not p.is_symlink()]
    except OSError:
        logger.warning("Could not list update backup directory %s", backup_root, exc_info=True)
        return []
    if len(candidates) <= limit:
        return []

    def _sort_key(path: Path) -> tuple[int, str]:
        try:
            mtime_ns = path.stat().st_mtime_ns
        except OSError:
            mtime_ns = 0
        return (mtime_ns, path.name)

    ordered = sorted(candidates, key=_sort_key, reverse=True)
    protected_resolved = protect.resolve() if protect is not None else None
    kept: list[Path] = []
    if protected_resolved is not None and limit > 0:
        for path in ordered:
            if path.resolve() == protected_resolved:
                kept.append(path)
                break
    for path in ordered:
        if len(kept) >= limit:
            break
        if path not in kept:
            kept.append(path)
    kept_set = set(kept)
    removed: list[Path] = []
    for old_dir in ordered:
        if old_dir in kept_set:
            continue
        try:
            shutil.rmtree(old_dir)
            removed.append(old_dir)
        except OSError:
            logger.warning("Could not remove old update backup %s", old_dir, exc_info=True)
    return removed


def _clone_branch_to_staging(
    remote_url: str,
    owner: str,
    repo: str,
    branch: str,
    staging_root: Path,
    proxy: ProxyConfig | None,
) -> tuple[Path, str, str]:
    """Clone the target GitHub branch (or download its zip archive) into staging_root."""
    clone_dir = staging_root / "repo"
    git = _git_bin()
    if git:
        proc = _run_git(
            ["clone", "--depth", "1", "--branch", branch, "--single-branch", remote_url, str(clone_dir)],
            staging_root,
            proxy=proxy,
            timeout_s=180.0,
        )
        if proc.returncode == 0 and clone_dir.is_dir():
            r_sha = _run_git(["log", "-1", "--format=%H%x1f%s"], clone_dir, timeout_s=10)
            sha, msg = "", ""
            if r_sha.returncode == 0 and "\x1f" in r_sha.stdout:
                sha, msg = r_sha.stdout.strip().split("\x1f", 1)
            return clone_dir, sha.strip(), msg.strip()
        logger.warning("git clone failed (%s), falling back to GitHub zip archive", (proc.stderr or proc.stdout).strip()[:200])

    zip_url = f"https://github.com/{owner}/{repo}/archive/refs/heads/{branch}.zip"
    zip_path = staging_root / "archive.zip"
    with _build_httpx_client(proxy, timeout_s=120.0) as client:
        resp = client.get(zip_url)
        if resp.status_code != 200:
            raise RuntimeError(f"下载 GitHub 分支压缩包失败（HTTP {resp.status_code}）")
        zip_path.write_bytes(resp.content)

    zip_sha = ""
    extract_root = staging_root / "extracted"
    extract_root.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        raw_comment = (zf.comment or b"").decode("utf-8", errors="ignore").strip()
        if _COMMIT_SHA_RE.fullmatch(raw_comment):
            zip_sha = raw_comment.lower()
        for member in zf.infolist():
            member_path = Path(member.filename)
            if member_path.is_absolute() or ".." in member_path.parts:
                raise RuntimeError(f"压缩包包含非法路径：{member.filename}")
        zf.extractall(extract_root)

    top_dirs = [p for p in extract_root.iterdir() if p.is_dir()]
    if len(top_dirs) != 1:
        raise RuntimeError("GitHub 分支压缩包目录结构异常，已取消覆盖。")
    if not zip_sha:
        m_dir = re.search(r"-([0-9a-fA-F]{40})$", top_dirs[0].name)
        if m_dir:
            zip_sha = m_dir.group(1).lower()
    api_sha, api_msg = _fetch_github_latest_commit(owner, repo, branch, proxy, ref=zip_sha or branch)
    resolved_sha = zip_sha or api_sha
    resolved_msg = api_msg
    return top_dirs[0], resolved_sha, resolved_msg


def _rebuild_frontend_bundle(
    app_root: Path,
    *,
    proxy: ProxyConfig | None = None,
    cancel_event: threading.Event | None = None,
    on_process_start: Any = None,
    on_process_exit: Any = None,
) -> tuple[bool, str]:
    """Rebuild web/dist when pnpm or npm is available so updated frontend takes effect immediately."""
    web_dir = app_root / "web"
    if not (web_dir / "package.json").is_file():
        return False, "未找到 web/package.json"
    pm_candidates = (
        ("pnpm", ("pnpm.cmd", "pnpm") if os.name == "nt" else ("pnpm",)),
        ("npm", ("npm.cmd", "npm") if os.name == "nt" else ("npm",)),
    )
    pm_exe = ""
    pm_name = ""
    for name, bins in pm_candidates:
        for b in bins:
            found = shutil.which(b)
            if found:
                pm_exe = found
                pm_name = name
                break
        if pm_exe:
            break
    if not pm_exe:
        return False, "未检测到 pnpm/npm，重启 launcher 时将自动构建前端"

    modules = web_dir / "node_modules"
    try:
        manifest = json.loads((web_dir / "package.json").read_text(encoding="utf-8-sig"))
        deps = {**manifest.get("dependencies", {}), **manifest.get("devDependencies", {})}
        needs_install = not modules.is_dir() or any(not (modules / name / "package.json").is_file() for name in deps)
    except (OSError, ValueError):
        needs_install = not modules.is_dir()

    env = dict(os.environ)
    if proxy is not None:
        env = apply_proxy_env(env, proxy)

    if needs_install:
        install_cmd = [pm_exe, "install"]
        if pm_name == "pnpm" and (web_dir / "pnpm-lock.yaml").is_file():
            install_cmd.append("--frozen-lockfile")
        try:
            rc_inst, _out_inst, _err_inst = run_cancellable_subprocess(
                install_cmd,
                cwd=web_dir,
                env=env,
                timeout_s=300.0,
                cancel_event=cancel_event,
                on_process_start=on_process_start,
                on_process_exit=on_process_exit,
                cancel_message="前端依赖安装已取消",
            )
        except subprocess.TimeoutExpired:
            return False, f"{pm_name} install 超时（300 秒）"
        except OSError as exc:
            return False, f"{pm_name} install 启动失败：{exc}"
        if rc_inst != 0:
            return False, f"{pm_name} install 失败（退出码 {rc_inst}）"

    try:
        rc_build, _out_build, _err_build = run_cancellable_subprocess(
            [pm_exe, "run", "build"],
            cwd=web_dir,
            env=env,
            timeout_s=300.0,
            cancel_event=cancel_event,
            on_process_start=on_process_start,
            on_process_exit=on_process_exit,
            cancel_message="前端构建已取消",
        )
    except subprocess.TimeoutExpired:
        return False, f"{pm_name} run build 超时（300 秒）"
    except OSError as exc:
        return False, f"{pm_name} run build 启动失败：{exc}"
    if rc_build != 0:
        return False, f"{pm_name} run build 失败（退出码 {rc_build}）"
    return True, f"已使用 {pm_name} 重新构建前端静态产物"


def apply_update(
    paths: AppPaths,
    *,
    coordinator: Any | None = None,
    rebuild_web: bool = True,
) -> dict[str, Any]:
    """Clone latest GitHub branch and sync files in-place while strictly preserving workspaces and configs."""
    if not _UPDATE_LOCK.acquire(blocking=False):
        raise RuntimeError("已有更新任务正在执行，请稍候。")

    op = None
    try:
        if coordinator is not None:
            if hasattr(coordinator, "begin_global_exclusive_operation"):
                op, active_tasks = coordinator.begin_global_exclusive_operation("system_update", emit_sse=False)
                if active_tasks:
                    raise ActiveTaskConflictError(active_tasks)
            else:
                active_tasks = (
                    coordinator.list_active_tasks()
                    if hasattr(coordinator, "list_active_tasks")
                    else []
                )
                if active_tasks:
                    raise ActiveTaskConflictError(active_tasks)
                if hasattr(coordinator, "begin_operation"):
                    op = coordinator.begin_operation("__global__", "system_update", exclusive=True, emit_sse=False)

        profile = load_model_profile(paths)
        info = _detect_local_repo_info(paths)
        branch = info["branch"]
        remote_url = info["remote_url"]
        old_sha = info["local_sha"]

        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        backup_root = paths.root / ".nma_update_backups"
        backup_dir = backup_root / stamp
        _snapshot_user_config(paths, backup_dir)
        _prune_old_update_backups(backup_root, keep=MAX_UPDATE_BACKUPS, protect=backup_dir)

        old_tracked: set[str] = set()
        if info["is_git_repo"]:
            r_ls = _run_git(["ls-tree", "-r", "--name-only", "HEAD"], paths.root, timeout_s=15)
            if r_ls.returncode == 0:
                old_tracked = {line.strip().replace("\\", "/") for line in r_ls.stdout.splitlines() if line.strip()}
            # Back up any uncommitted tracked diff before syncing
            r_diff = _run_git(["diff", "HEAD"], paths.root, timeout_s=20)
            if r_diff.returncode == 0 and r_diff.stdout.strip():
                atomic_write_bytes(backup_dir / "local_tracked.patch", r_diff.stdout.encode("utf-8"))

        updated_files = 0
        removed_files = 0
        new_sha = ""
        new_message = ""
        web_changed = False

        with tempfile.TemporaryDirectory(prefix="nma_update_clone_") as tmp_str:
            staging_root = Path(tmp_str)
            cloned_repo, clone_sha, clone_msg = _clone_branch_to_staging(
                remote_url,
                info["owner"],
                info["repo"],
                branch,
                staging_root,
                profile.proxy,
            )
            for sentinel in REQUIRED_REPO_SENTINELS:
                if not (cloned_repo / sentinel).is_file():
                    raise RuntimeError(f"克隆内容校验失败：缺少关键文件 {sentinel}，已中止更新。")

            new_sha = clone_sha
            new_message = clone_msg

            new_rel_files: set[str] = set()
            for src in cloned_repo.rglob("*"):
                if not src.is_file():
                    continue
                rel_posix = src.relative_to(cloned_repo).as_posix()
                if _is_protected_rel(rel_posix):
                    continue
                new_rel_files.add(rel_posix)
                dest = paths.root / Path(*rel_posix.split("/"))
                src_bytes = src.read_bytes()
                if dest.is_file():
                    try:
                        if dest.read_bytes() == src_bytes:
                            continue
                    except OSError:
                        pass
                atomic_write_bytes(dest, src_bytes)
                updated_files += 1
                if rel_posix.startswith("web/"):
                    web_changed = True

            # Remove obsolete tracked files that were deleted upstream (never touching protected or untracked files).
            for old_rel in sorted(old_tracked - new_rel_files):
                if _is_protected_rel(old_rel):
                    continue
                stale_path = paths.root / Path(*old_rel.split("/"))
                if stale_path.is_file():
                    try:
                        stale_path.unlink()
                        removed_files += 1
                    except OSError:
                        logger.warning("Could not remove obsolete file %s", stale_path)

        # Synchronize git HEAD/index cleanly to the exact copied commit without touching ignored workspaces/config/.env.
        if info["is_git_repo"]:
            r_fetch = _run_git(["fetch", "--no-tags", "origin", branch], paths.root, proxy=profile.proxy, timeout_s=45.0)
            if r_fetch.returncode == 0:
                target_ref = ""
                if clone_sha:
                    r_verify = _run_git(["cat-file", "-e", f"{clone_sha}^{{commit}}"], paths.root, timeout_s=10.0)
                    if r_verify.returncode == 0:
                        target_ref = clone_sha
                    else:
                        r_fetch_sha = _run_git(
                            ["fetch", "--no-tags", "origin", clone_sha],
                            paths.root,
                            proxy=profile.proxy,
                            timeout_s=45.0,
                        )
                        if r_fetch_sha.returncode == 0:
                            r_verify2 = _run_git(
                                ["cat-file", "-e", f"{clone_sha}^{{commit}}"], paths.root, timeout_s=10.0
                            )
                            if r_verify2.returncode == 0:
                                target_ref = clone_sha
                else:
                    r_fh = _run_git(["rev-parse", "--verify", "FETCH_HEAD^{commit}"], paths.root, timeout_s=10.0)
                    if r_fh.returncode == 0 and r_fh.stdout.strip():
                        target_ref = r_fh.stdout.strip()
                if target_ref:
                    r_reset = _run_git(["reset", "--mixed", target_ref], paths.root, timeout_s=20.0)
                    if r_reset.returncode == 0:
                        r_head = _run_git(["log", "-1", "--format=%H%x1f%s"], paths.root, timeout_s=10)
                        if r_head.returncode == 0 and "\x1f" in r_head.stdout:
                            new_sha, new_message = [p.strip() for p in r_head.stdout.strip().split("\x1f", 1)]

        if not new_sha:
            fb_sha, fb_msg = _fetch_github_latest_commit(info["owner"], info["repo"], branch, profile.proxy)
            if fb_sha:
                new_sha = fb_sha
                if not new_message:
                    new_message = fb_msg
        if not new_sha:
            with _CACHE_LOCK:
                cached = _CHECK_CACHE.get(str(paths.root.resolve()))
            if cached and isinstance(cached[1], dict) and cached[1].get("branch") == branch:
                cached_sha = str(cached[1].get("remote_sha") or "").strip()
                if cached_sha:
                    new_sha = cached_sha
                    if not new_message:
                        new_message = str(cached[1].get("remote_message") or "").strip()
        if not new_sha and old_sha:
            new_sha = old_sha
            if not new_message:
                new_message = info["local_message"]

        atomic_write_json(
            paths.version_state_file,
            {
                "branch": branch,
                "repo_url": remote_url,
                "commit_sha": new_sha,
                "commit_message": new_message,
                "previous_sha": old_sha,
                "updated_at": utc_now_iso(),
            },
        )

        web_rebuilt = False
        web_note = ""
        if rebuild_web and (web_changed or not (paths.web_dist_dir / "index.html").is_file()):
            web_rebuilt, web_note = _rebuild_frontend_bundle(
                paths.root,
                proxy=profile.proxy,
                cancel_event=op.cancel_event if op is not None else None,
                on_process_start=op.register_pid if op is not None else None,
                on_process_exit=op.unregister_pid if op is not None else None,
            )

        with _CACHE_LOCK:
            _CHECK_CACHE.pop(str(paths.root.resolve()), None)

        if coordinator is not None and op is not None:
            coordinator.end_operation(op, ok=True, emit_sse=False)
            op = None

        return {
            "ok": True,
            "branch": branch,
            "install_dir": str(paths.root.resolve()),
            "old_sha": old_sha,
            "old_short_sha": old_sha[:7] if old_sha else "",
            "new_sha": new_sha,
            "new_short_sha": new_sha[:7] if new_sha else "",
            "new_message": new_message,
            "updated_files": updated_files,
            "removed_files": removed_files,
            "web_rebuilt": web_rebuilt,
            "web_note": web_note,
            "preserved": ["workspaces/", "config/", ".env"],
            "backup_dir": str(backup_dir),
            "restart_recommended": True,
            "message": (
                f"已从分支 {branch} 更新完成（更新 {updated_files} 个文件），旧工作区与配置已完整保留。"
                "刷新页面即可加载最新前端；重启本地服务后后端变更全部生效。"
            ),
        }
    except Exception:
        if coordinator is not None and op is not None:
            coordinator.end_operation(op, ok=False, emit_sse=False)
            op = None
        raise
    finally:
        if coordinator is not None and op is not None:
            coordinator.end_operation(op, ok=False, emit_sse=False)
        _UPDATE_LOCK.release()
