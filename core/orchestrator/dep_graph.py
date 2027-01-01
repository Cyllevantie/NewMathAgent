"""Fine-grained entity dependency graph with SHA256 hashing and BFS dirty-subgraph derivation."""

from __future__ import annotations

import hashlib
import json
import re
from collections import deque
from pathlib import Path
from typing import Iterable

from core.contracts.schemas import DepGraph, DepNode
from core.contracts.state_io import load_validated_json, save_validated_json
from core.workspace.locks import workspace_lock_for
from core.workspace.paths import WorkspacePaths


def _strip_fragment(rel_path: str) -> str:
    return rel_path.split("#", 1)[0].strip()


def _normalize_work_rel(rel_path: str) -> str:
    cleaned = _strip_fragment(rel_path).replace("\\", "/")
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    if cleaned.startswith("work/"):
        cleaned = cleaned[len("work/") :]
    return cleaned


_FIG_NUM_PREFIX_RE = re.compile(r"^fig(?:\d+_+|_+)", re.IGNORECASE)


def _hash_paths(ws: WorkspacePaths, paths: Iterable[str]) -> str:
    h = hashlib.sha256()
    any_found = False
    for raw in sorted(set(_strip_fragment(p) for p in paths if _strip_fragment(p))):
        candidate = ws.work_dir / raw
        if candidate.is_file():
            any_found = True
            h.update(raw.encode("utf-8"))
            h.update(b"\x00")
            with candidate.open("rb") as fh:
                for chunk in iter(lambda: fh.read(65_536), b""):
                    h.update(chunk)
    return f"sha256:{h.hexdigest()}" if any_found else ""


def default_problem_dep_graph(problem_count: int = 2) -> DepGraph:
    """Create the baseline 5-shared-root + per-question dependency graph skeleton."""
    nodes: dict[str, DepNode] = {
        "shared:contract": DepNode(paths=["reports/TASK_CONTRACT.json"], deps=[]),
        "shared:literature": DepNode(paths=["reports/LITERATURE_LEDGER.json"], deps=["shared:contract"]),
        "shared:symbols": DepNode(paths=["reports/models/shared_symbols.md"], deps=["shared:contract"]),
        "shared:assumptions": DepNode(paths=["reports/models/shared_assumptions.md"], deps=["shared:contract"]),
        "shared:preprocess": DepNode(paths=["code/preprocess.py", "results/clean_data.npz"], deps=["shared:contract"]),
    }
    code_ids: list[str] = []
    for idx in range(1, max(1, problem_count) + 1):
        q = f"q{idx}"
        nodes[f"model:{q}"] = DepNode(
            paths=[f"reports/models/{q}.md", f"reports/DERIVATION_LEDGER.md#{q}"],
            deps=["shared:symbols", "shared:assumptions"],
        )
        nodes[f"code:{q}"] = DepNode(
            paths=[f"code/problem_{idx}.py", f"results/{q}.json"],
            deps=[f"model:{q}", "shared:preprocess"],
        )
        nodes[f"fig:{q}_main"] = DepNode(
            paths=[f"figures/fig_{q}_main.pdf", f"figures/fig_{q}_main.png"],
            src=f"figures/gen_fig_{q}_main.py",
            deps=[f"code:{q}"],
        )
        nodes[f"tex:{q}"] = DepNode(
            paths=[f"paper/sections/5_problem{idx}.tex"],
            deps=[f"model:{q}", f"code:{q}", f"fig:{q}_main"],
        )
        code_ids.append(f"code:{q}")
    nodes["tex:abstract"] = DepNode(paths=["paper/blocks/abstract.tex"], deps=code_ids)
    return DepGraph(schema_version=2, nodes=nodes)


class DepGraphManager:
    """Read, update, hash, and derive BFS dirty subgraphs from .workspace/dep_graph.json."""

    def __init__(self, ws: WorkspacePaths) -> None:
        self.ws = ws

    def load(self) -> DepGraph:
        """Load .workspace/dep_graph.json, failing closed if the existing file is corrupt."""
        return load_validated_json(self.ws.dep_graph_json, DepGraph, default_factory=DepGraph)

    def save(self, graph: DepGraph) -> Path:
        """Atomically persist .workspace/dep_graph.json."""
        return save_validated_json(self.ws.dep_graph_json, graph)

    def upsert_node(self, node_id: str, node: DepNode) -> DepGraph:
        """Insert or replace one dependency node and persist under workspace lock."""
        with workspace_lock_for(self.ws.root):
            graph = self.load()
            graph.nodes[node_id] = node
            self.save(graph)
            return graph

    def find_figure_node(self, fig_id: str, graph: DepGraph | None = None) -> str | None:
        """Locate an existing dep_graph figure node matching fig_id by node key or owned paths."""
        raw = str(fig_id or "").strip()
        if raw.startswith("fig:"):
            raw = raw[4:].strip()
        if not raw:
            return None
        loaded = graph if graph is not None else self.load()
        exact = f"fig:{raw}"
        if exact in loaded.nodes:
            return exact
        low = raw.lower()
        for nid, node in loaded.nodes.items():
            if not nid.startswith("fig:"):
                continue
            for p in node.paths:
                norm = _normalize_work_rel(p)
                if Path(norm).stem.lower() == low:
                    return nid
        return None

    def ensure_figure_node(self, fig_id: str) -> str | None:
        """Ensure an existing workspace figure has a dedicated fig:<fig_id> dep_graph node."""
        raw = str(fig_id or "").strip()
        if raw.startswith("fig:"):
            raw = raw[4:].strip()
        if not raw:
            return None
        with workspace_lock_for(self.ws.root):
            graph = self.load()
            existing = self.find_figure_node(raw, graph=graph)
            if existing is not None:
                node = graph.nodes[existing]
                node.hash = _hash_paths(self.ws, [*node.paths, node.src or ""])
                self.save(graph)
                return existing

            rec: dict[str, object] = {}
            if self.ws.figures_registry_json.is_file():
                try:
                    loaded = json.loads(self.ws.figures_registry_json.read_text(encoding="utf-8-sig"))
                    figs = loaded.get("figures") if isinstance(loaded, dict) else None
                    if isinstance(figs, dict) and isinstance(figs.get(raw), dict):
                        rec = figs[raw]
                    elif isinstance(figs, list):
                        for item in figs:
                            if isinstance(item, dict) and str(item.get("fig_id") or "").strip() == raw:
                                rec = item
                                break
                except (OSError, ValueError):
                    rec = {}

            paths: list[str] = []
            src = ""

            def _add_path(val: object) -> None:
                if not isinstance(val, str) or not val.strip():
                    return
                norm = _normalize_work_rel(val)
                if norm and norm not in paths:
                    paths.append(norm)

            for key in ("pdf_path", "png_path"):
                _add_path(rec.get(key))
            for key in ("src_path", "html_path"):
                val = rec.get(key)
                if isinstance(val, str) and val.strip() and not src:
                    src = _normalize_work_rel(val)

            if self.ws.figures_dir.is_dir():
                for ext in (".pdf", ".png", ".svg", ".jpg", ".jpeg", ".webp", ".scene.json", ".overlay.json"):
                    cand = self.ws.figures_dir / f"{raw}{ext}"
                    if cand.is_file():
                        _add_path(f"figures/{cand.name}")
                if not src:
                    short_stem = _FIG_NUM_PREFIX_RE.sub("", raw)
                    src_stems = [raw, f"gen_{raw}"]
                    if short_stem and short_stem != raw:
                        src_stems.extend([f"gen_{short_stem}", short_stem])
                    for stem in src_stems:
                        for ext in (".html", ".py"):
                            cand = self.ws.figures_dir / f"{stem}{ext}"
                            if cand.is_file():
                                src = f"figures/{cand.name}"
                                break
                        if src:
                            break

            if not paths and not src:
                return None

            node_id = f"fig:{raw}"
            node = DepNode(
                paths=paths or ([src] if src else []),
                src=src,
                deps=[],
                hash=_hash_paths(self.ws, [*paths, src]),
            )
            graph.nodes[node_id] = node
            self.save(graph)
            return node_id

    def ensure_questions(self, count: int) -> None:
        """Populate the baseline after intake, preserving declared custom dependencies."""
        with workspace_lock_for(self.ws.root):
            graph = self.load()
            base = default_problem_dep_graph(count)
            prior_count = sum(k.startswith("model:q") and k[7:].isdigit() for k in graph.nodes)
            if prior_count and prior_count != count:
                previous = default_problem_dep_graph(prior_count)
                for key in previous.nodes.keys() - base.nodes.keys():
                    graph.nodes.pop(key, None)
                for key, node in graph.nodes.items():
                    node.deps = [dep for dep in node.deps if dep in graph.nodes]
                    if key == "tex:abstract":
                        node.deps = sorted(set(node.deps + base.nodes[key].deps))
            for key, node in base.nodes.items():
                graph.nodes.setdefault(key, node)
            self.save(graph)

    def refresh_hashes(self, node_ids: Iterable[str] | None = None) -> DepGraph:
        """Recompute SHA256 content hashes for selected (or all) nodes and save."""
        with workspace_lock_for(self.ws.root):
            graph = self.load()
            targets = list(node_ids) if node_ids is not None else list(graph.nodes.keys())
            for nid in targets:
                node = graph.nodes.get(nid)
                if node is not None:
                    node.hash = _hash_paths(self.ws, [*node.paths, node.src or ""])
            self.save(graph)
            return graph

    def dirty_subgraph(self, start_nodes: Iterable[str]) -> tuple[list[str], list[str]]:
        """Derive topologically ordered dirty nodes via BFS and return (dirty_nodes, locked_nodes)."""
        graph = self.load()
        seeds = [n for n in start_nodes if n in graph.nodes]
        if not seeds:
            return [], sorted(graph.nodes.keys())

        dependents: dict[str, list[str]] = {nid: [] for nid in graph.nodes}
        for nid, node in graph.nodes.items():
            for dep in node.deps:
                if dep in dependents:
                    dependents[dep].append(nid)

        dirty_set: set[str] = set()
        queue: deque[str] = deque(seeds)
        while queue:
            cur = queue.popleft()
            if cur in dirty_set:
                continue
            dirty_set.add(cur)
            for nxt in sorted(dependents.get(cur, [])):
                if nxt not in dirty_set:
                    queue.append(nxt)

        # Kahn topological sort restricted to dirty_set for deterministic execution order.
        indegree: dict[str, int] = {}
        for nid in dirty_set:
            indegree[nid] = sum(1 for d in graph.nodes[nid].deps if d in dirty_set)

        def _priority(node_id: str) -> tuple[int, str]:
            if node_id == "tex:abstract":
                return (7, node_id)
            if node_id in ("shared:contract", "shared:literature"):
                return (0, node_id)
            if node_id in ("shared:symbols", "shared:assumptions"):
                return (1, node_id)
            if node_id == "shared:preprocess":
                return (3, node_id)
            prefix_rank = {"shared": 0, "model": 2, "code": 4, "fig": 5, "tex": 6}
            prefix = node_id.split(":", 1)[0]
            return (prefix_rank.get(prefix, 8), node_id)

        ready_list = sorted((n for n, deg in indegree.items() if deg == 0), key=_priority)
        ordered_dirty: list[str] = []
        while ready_list:
            cur = ready_list.pop(0)
            ordered_dirty.append(cur)
            for nxt in sorted(dependents.get(cur, [])):
                if nxt in indegree:
                    indegree[nxt] -= 1
                    if indegree[nxt] == 0:
                        ready_list.append(nxt)
                        ready_list.sort(key=_priority)

        # Reject dependency cycles instead of silently executing them in arbitrary order.
        if len(ordered_dirty) != len(dirty_set):
            remaining = sorted(dirty_set - set(ordered_dirty))

            def _find_cycle() -> list[str]:
                visiting: list[str] = []
                visited: set[str] = set()

                def dfs(node: str) -> list[str]:
                    if node in visiting:
                        idx = visiting.index(node)
                        return visiting[idx:] + [node]
                    if node in visited:
                        return []
                    visiting.append(node)
                    for dep in graph.nodes[node].deps:
                        if dep in dirty_set:
                            found = dfs(dep)
                            if found:
                                return found
                    visiting.pop()
                    visited.add(node)
                    return []

                for item in remaining:
                    found = dfs(item)
                    if found:
                        return found
                return remaining

            cycle = _find_cycle()
            raise ValueError("依赖图存在循环依赖，无法按普通执行序列处理：" + " -> ".join(cycle))

        locked = sorted(nid for nid in graph.nodes if nid not in dirty_set)
        return ordered_dirty, locked

    def paths_for_nodes(self, node_ids: Iterable[str]) -> list[str]:
        """Collect normalized work-relative file paths owned by the specified nodes."""
        graph = self.load()
        collected: list[str] = []
        for nid in node_ids:
            node = graph.nodes.get(nid)
            if node is None:
                continue
            for p in node.paths:
                clean = _strip_fragment(p)
                if clean and clean not in collected:
                    collected.append(clean)
            if node.src:
                clean_src = _strip_fragment(node.src)
                if clean_src and clean_src not in collected:
                    collected.append(clean_src)
        return collected
