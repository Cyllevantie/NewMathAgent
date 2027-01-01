"""Static AST architectural boundary checks enforcing one-way layering and import purity."""

from __future__ import annotations

import ast
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAYER_RANK = {"lib": 0, "core": 1, "api": 2, "runtime": 3}


def _absolute_imports(path: Path) -> list[tuple[int, str]]:
    tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.append((node.lineno, alias.name))
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.append((node.lineno, node.module))
    return found


def test_one_way_layer_dependencies() -> None:
    """Enforce strictly one-way imports: lib <- core <- api <- runtime."""
    violations: list[str] = []
    for layer, rank in LAYER_RANK.items():
        layer_dir = ROOT / layer
        for py_file in sorted(layer_dir.rglob("*.py")):
            rel = py_file.relative_to(ROOT).as_posix()
            for lineno, module in _absolute_imports(py_file):
                top = module.split(".", 1)[0]
                if top in LAYER_RANK and LAYER_RANK[top] > rank:
                    violations.append(f"{rel}:{lineno} -> {module}")
    assert violations == [], "Cross-layer dependency violations:\n" + "\n".join(violations)


def test_orchestrator_gates_has_no_lifecycle_or_engine_cycle() -> None:
    """Keep gates.py free of reverse imports back into lifecycle.py or engine.py."""
    gates_path = ROOT / "core" / "orchestrator" / "gates.py"
    forbidden = {"core.orchestrator.lifecycle", "core.orchestrator.engine"}
    hits = [
        f"gates.py:{lineno} -> {mod}"
        for lineno, mod in _absolute_imports(gates_path)
        if mod in forbidden
    ]
    assert hits == [], "Orchestrator cycle detected:\n" + "\n".join(hits)


def test_importing_api_app_has_no_module_side_effects(tmp_path: Path) -> None:
    """Importing api.app must not instantiate FastAPI or create logs/ as an import side-effect."""
    probe = tmp_path / "isolated_root"
    probe.mkdir()
    script = (
        "import api.app as m; "
        "assert not hasattr(m, 'app'), 'api.app must not bind module-level app instance'; "
        "assert callable(m.create_app)"
    )
    env = {**os.environ, "NMA_APP_ROOT": str(probe), "PYTHONPATH": str(ROOT), "PYTHONUTF8": "1"}
    proc = subprocess.run(
        [sys.executable, "-c", script],
        cwd=str(probe),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout
    assert not (probe / "logs").exists(), "Importing api.app unexpectedly created logs/"


def test_no_handrolled_json_tmp_os_replace_in_core_or_api() -> None:
    """Ensure file writers delegate to lib.utils.atomic_write instead of raw os.replace() / Path.replace()."""
    allowed_os_replace = {
        "lib/utils/atomic_write.py",
        "core/figures/html_export.py",
        "core/runner/keepalive.py",
    }
    # Intentional non-atomic-write path moves (quarantine relocation / pre-delete detach).
    allowed_path_replace = {
        "lib/utils/atomic_write.py",
        "core/orchestrator/upstream_guard.py",
        "core/workspace/manager.py",
    }
    offenders: list[str] = []
    for layer in ("lib", "core", "api", "runtime"):
        for py_file in sorted((ROOT / layer).rglob("*.py")):
            if "zcode-custom" in py_file.parts:
                continue
            rel = py_file.relative_to(ROOT).as_posix()
            text = py_file.read_text(encoding="utf-8-sig")
            if rel not in allowed_os_replace and "os.replace(" in text:
                offenders.append(f"{rel} (os.replace)")
            if rel not in allowed_path_replace:
                tree = ast.parse(text, filename=str(py_file))
                for node in ast.walk(tree):
                    if (
                        isinstance(node, ast.Call)
                        and isinstance(node.func, ast.Attribute)
                        and node.func.attr == "replace"
                        and len(node.args) == 1
                        and not node.keywords
                    ):
                        offenders.append(f"{rel}:{node.lineno} (Path.replace)")
    assert offenders == [], (
        "Unexpected direct os.replace() / Path.replace() outside canonical atomic_write:\n"
        + "\n".join(offenders)
    )


def test_no_python_import_cycles() -> None:
    """Ensure the static Python module import graph across lib/core/api/runtime is acyclic."""
    mod_files: dict[str, Path] = {}
    for layer in ("lib", "core", "api", "runtime"):
        for py_file in sorted((ROOT / layer).rglob("*.py")):
            rel = py_file.relative_to(ROOT).with_suffix("")
            parts = list(rel.parts)
            if parts[-1] == "__init__":
                parts = parts[:-1]
            mod_files[".".join(parts)] = py_file

    graph: dict[str, set[str]] = {m: set() for m in mod_files}
    for mod, path in mod_files.items():
        pkg_parts = mod.split(".") if path.name == "__init__.py" else mod.split(".")[:-1]
        tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
        for node in ast.walk(tree):
            targets: list[str] = []
            if isinstance(node, ast.Import):
                targets = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                if node.level > 0:
                    up = node.level - 1
                    base = pkg_parts[: len(pkg_parts) - up] if up <= len(pkg_parts) else []
                    prefix = ".".join(base)
                    if node.module:
                        targets.append(f"{prefix}.{node.module}" if prefix else node.module)
                    else:
                        for alias in node.names:
                            targets.append(f"{prefix}.{alias.name}" if prefix else alias.name)
                elif node.module:
                    targets.append(node.module)
            for target in targets:
                cur = target
                while cur:
                    if cur in mod_files and cur != mod:
                        graph[mod].add(cur)
                        break
                    cur = cur.rsplit(".", 1)[0] if "." in cur else ""

    index = 0
    indices: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    cycles: list[list[str]] = []

    def strongconnect(v: str) -> None:
        nonlocal index
        indices[v] = lowlink[v] = index
        index += 1
        stack.append(v)
        on_stack.add(v)
        for w in sorted(graph[v]):
            if w not in indices:
                strongconnect(w)
                lowlink[v] = min(lowlink[v], lowlink[w])
            elif w in on_stack:
                lowlink[v] = min(lowlink[v], indices[w])
        if lowlink[v] == indices[v]:
            comp: list[str] = []
            while True:
                w = stack.pop()
                on_stack.remove(w)
                comp.append(w)
                if w == v:
                    break
            if len(comp) > 1:
                cycles.append(sorted(comp))

    for mod in sorted(graph):
        if mod not in indices:
            strongconnect(mod)

    assert cycles == [], "Python import cycles detected:\n" + "\n".join(" <-> ".join(c) for c in cycles)


