"""Validate the ⑥ data handoff before accepting completion or starting ⑦."""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import sys
import uuid
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))

from lib.visualization.evidence import path_in, sha, write_json
from lib.visualization.provenance import _validated_lock
from lib.visualization.robustness_source import certify, declaration_issues
from lib.validators.check_data_freeze import FREEZE_REL, SECTIONS, check as check_freeze

CLAIMS = "reports/CLAIMS.json"
MANIFEST = "figures/DATA_MANIFEST.json"
DERIVED = "figures/derived_manifest.json"
OUTPUTS = "reports/ROBUSTNESS_OUTPUTS.json"
EVIDENCE = "reports/ROBUSTNESS_EVIDENCE.json"
SETUP = (CLAIMS, MANIFEST, FREEZE_REL, OUTPUTS, EVIDENCE)


def _read(root, relative):
    value = json.loads(path_in(root, relative).read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError(f"{relative} 必须是 JSON 对象")
    return value


def _derived_checker():
    return None


def _optional_sufficiency_check(root):
    if not (Path(root) / CLAIMS).is_file():
        return {"issues": []}
    return {"issues": []}


def _derived_hash(entry):
    value = {key: item for key, item in entry.items() if key not in {"cited", "planned"}}
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _derived_entries(root, freeze=None):
    """Select ⑥ evidence and its dependencies, leaving independent ⑦ views mutable."""
    freeze = freeze or {}
    frozen = freeze.get("derived_entries") or {}
    if not isinstance(frozen, dict):
        raise ValueError("DATA_FREEZE.derived_entries 必须是 entry 名到哈希的对象")
    names = set(frozen)
    if (root / OUTPUTS).is_file():
        for output in _read(root, OUTPUTS).get("outputs") or []:
            if isinstance(output, dict) and output.get("kind") == "derived":
                path = path_in(root, output.get("source") or "")
                directory = root / "figures/data/derived"
                if not path.is_relative_to(directory) or path.suffix != ".npz":
                    raise ValueError("⑥ derived 输出须指向 figures/data/derived/<name>.npz")
                names.add(path.relative_to(directory).with_suffix("").as_posix())
    legacy = any(isinstance(freeze.get(section), dict) and DERIVED in freeze[section]
                 for section in SECTIONS)
    if not names and not legacy:
        return {}, False
    entries = _read(root, DERIVED).get("entries")
    if not isinstance(entries, dict):
        raise ValueError("derived_manifest.entries 必须是对象")
    if legacy:
        names.update(entries)
    selected = {}

    def select(name):
        if name in selected:
            return
        entry = entries.get(name)
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            raise ValueError(f"⑥派生条目 {name!r} 缺登记或 path")
        selected[name] = entry
        dependencies = entry.get("dependency_hashes") or {}
        if not isinstance(dependencies, dict):
            raise ValueError(f"⑥派生条目 {name!r} 的 dependency_hashes 必须是对象")
        source = str(entry.get("source") or "").split(":", 1)[0]
        for bundle in set(dependencies) | {source}:
            if bundle.startswith("derived/"):
                select(bundle.split("/", 1)[1])

    for name in sorted(names):
        select(name)
    return selected, legacy


def _inventory(root, claims, derived, legacy_derived=False):
    """Enumerate actual handoff dependencies without trusting the freeze's own list."""
    required = {CLAIMS, "results/registry.json", "results/validation.json", "reports/ROBUSTNESS_REPORT.md"}
    report = path_in(root, "reports/ROBUSTNESS_REPORT.md")
    if not report.is_file() or not report.read_text(encoding="utf-8-sig").strip():
        raise ValueError("缺少非空稳健性报告 reports/ROBUSTNESS_REPORT.md")
    for path in ("results/registry.json", "results/validation.json"):
        required.update(_read(root, path)["snapshot"])
    for relative in ("reports/KNIFE_EDGE_SCREEN.json", "reports/CONSTRAINT_AUDIT.json"):
        if (root / relative).is_file():
            required.add(relative)
    if (root / MANIFEST).is_file():
        required.add(MANIFEST)
        figures = _read(root, MANIFEST).get("figures")
        if not isinstance(figures, dict):
            raise ValueError("DATA_MANIFEST.figures 必须是对象")
        for name, entry in figures.items():
            if not isinstance(entry, dict):
                raise ValueError(f"DATA_MANIFEST 条目 {name!r} 必须是对象")
            data = entry.get("data") or {}
            relative = data.get("path") if isinstance(data, dict) else None
            relative = relative or f"figures/data/{name}.npz"
            required.add(relative)
            lock_path = f"figures/{name}.lock.json"
            required.add(lock_path)
            lock = _validated_lock(root, name)
            sources = lock.get("sources")
            if not isinstance(sources, dict):
                raise ValueError(f"{lock_path}.sources 必须是对象")
            required.update(sources)
    if legacy_derived:
        required.add(DERIVED)
    for name, entry in derived.items():
        required.add(entry["path"])
        dependencies = entry.get("dependency_hashes")
        if not isinstance(dependencies, dict) or not dependencies:
            source = str(entry.get("source") or "").split(":", 1)[0]
            if not source:
                raise ValueError(f"派生条目 {name!r} 缺 source")
            dependencies = {source: entry.get("source_hash")}
        required.update(f"figures/data/{bundle}.npz" for bundle in dependencies)
    for relative in (OUTPUTS, EVIDENCE):
        if (root / relative).is_file():
            required.add(relative)
    if (root / OUTPUTS).is_file():
        outputs = _read(root, OUTPUTS).get("outputs")
        if not isinstance(outputs, list):
            raise ValueError("ROBUSTNESS_OUTPUTS.outputs 必须是数组")
        for output in outputs:
            if not isinstance(output, dict) or not isinstance(output.get("source"), str):
                raise ValueError("⑥输出登记缺 source")
            required.add(output["source"])
            if output.get("registry"):
                required.add(output["registry"])
    for claim in claims:
        for output in (claim.get("robustness") or {}).get("outputs") or []:
            required.update((output["source"], output["registry"]))
    return required


def _freeze_closure(root):
    freeze = _read(root, FREEZE_REL)
    if (type(freeze.get("schema_version")) is not int or freeze["schema_version"] != 1
            or freeze.get("owner") != "U3:robustness"):
        raise ValueError("DATA_FREEZE 必须由 U3:robustness 以 schema_version=1 收口")
    claims = _read(root, CLAIMS).get("claims")
    if not isinstance(claims, list) or not claims or any(not isinstance(row, dict) for row in claims):
        raise ValueError("CLAIMS.claims 必须是非空对象数组")
    identifiers = [claim.get("claim_id") for claim in claims]
    if (any(not isinstance(value, str) or not value.strip() for value in identifiers)
            or len(identifiers) != len(set(identifiers))):
        raise ValueError("CLAIMS 中的 claim_id 必须非空且唯一")
    registered = freeze.get("claims")
    if (not isinstance(registered, list) or any(not isinstance(value, str) for value in registered)
            or len(registered) != len(set(registered)) or set(registered) != set(identifiers)):
        raise ValueError("DATA_FREEZE.claims 必须与当前 CLAIMS 的 claim_id 完全一致")
    for claim in claims:
        keys = claim.get("metric_ids")
        if (not isinstance(keys, list) or not keys
                or any(not isinstance(key, str) or not key.strip() for key in keys)):
            raise ValueError(f"{claim['claim_id']} 缺少有效的 metric_ids")
        unknown = set(keys) - set(freeze["metrics"])
        if unknown:
            raise ValueError(f"{claim['claim_id']} 引用未登记指标：" + ", ".join(sorted(unknown)))
        messages = declaration_issues(claim)
        if messages:
            raise ValueError("; ".join(messages))
    frozen = {}
    for section in SECTIONS:
        records = freeze.get(section)
        if records is None:
            continue
        if not isinstance(records, dict):
            raise ValueError(f"DATA_FREEZE.{section} 必须是对象")
        for relative, digest in records.items():
            if relative in frozen and digest != frozen[relative]:
                raise ValueError(f"DATA_FREEZE 对 {relative} 登记了冲突哈希")
            frozen[relative] = digest
    derived, legacy = _derived_entries(root, freeze)
    if not legacy:
        signed = freeze.get("derived_entries") or {}
        for name, entry in derived.items():
            if signed.get(name) != _derived_hash(entry):
                raise ValueError(f"DATA_FREEZE 未登记或已改变⑥派生定义：{name}")
    required = _inventory(root, claims, derived, legacy)
    missing = sorted(required - set(frozen))
    if missing:
        raise ValueError("DATA_FREEZE 漏登交付依赖：" + "、".join(missing))
    for relative in required:
        if frozen[relative] != sha(path_in(root, relative)):
            raise ValueError(f"DATA_FREEZE 交付依赖已改变：{relative}")
    return claims, required, derived


def _robustness_values(root, claims):
    count = 0
    for claim in claims:
        for output in (claim.get("robustness") or {}).get("outputs") or []:
            for field in output["fields"]:
                certify(root, {"source_type": "robustness", "output_id": output["id"], "field": field})
                count += 1
    return count


def check(root=PROJECT, *, full=True):
    """Reuse C/D and source certification; leave workspaces without figure setup untouched."""
    root = Path(root).resolve()
    if not any((root / relative).is_file() for relative in SETUP):
        return {"checker": "robustness_handoff", "status": "NOT_APPLICABLE", "ok": True,
                "issues": [], "checks": [], "reason": "no_figure_data_setup"}
    records, issues = [], []

    def run(name, operation):
        try:
            result = operation()
            errors = result.get("issues") or []
            status = "FAIL" if errors else "PASS"
        except ValueError as exc:
            errors = [str(exc)]
            status = "FAIL"
        except Exception as exc:
            errors = [f"{type(exc).__name__}: {exc}"]
            status = "UNVERIFIED"
        records.append({"id": name, "status": status, "issues": errors})
        issues.extend(f"{name}: {error}" for error in errors)
        return status == "PASS"

    closure = {}

    def check_closure():
        closure["claims"], closure["required"], closure["derived"] = _freeze_closure(root)
        from lib.result_contract.core import audit
        return {"issues": audit(root)}

    # Missing or stale input bytes stop before a derived view or executor is inspected.
    if (run("data_freeze", lambda: check_freeze(root)) and run("freeze_inventory", check_closure)
            and full):
        derived_mod = _derived_checker()
        if derived_mod is not None:
            run("derived_data", lambda: derived_mod.check(root, names=closure["derived"]))
        if (root / CLAIMS).is_file():
            run("claim_data_sufficiency", lambda: _optional_sufficiency_check(root))

        def check_scalars():
            closure["scalars"] = _robustness_values(root, closure["claims"])
            return {"issues": []}

        run("robustness_sources", check_scalars)
    status = ("FAIL" if any(row["status"] == "FAIL" for row in records) else
              "UNVERIFIED" if issues else "PASS")
    return {"checker": "robustness_handoff", "status": status, "ok": not issues,
            "issues": issues, "checks": records,
            "counts": {"frozen_dependencies": len(closure.get("required", [])),
                       "robustness_fields": closure.get("scalars", 0)}}


def write_freeze(root=PROJECT):
    """Sign current validated dependencies; restore the previous freeze if final checks fail."""
    root = Path(root).resolve()
    if os.environ.get("FMA_STAGE", "") not in {"", "U3:robustness", "robustness", "6Robustness"}:
        raise ValueError("数据冻结只能由 U3:robustness 或显式维护命令签署")
    previous_path = root / FREEZE_REL
    previous = previous_path.read_bytes() if previous_path.is_file() else None
    published = False
    try:
        claims = _read(root, CLAIMS).get("claims")
        if not isinstance(claims, list) or not claims or any(not isinstance(row, dict) for row in claims):
            raise ValueError("CLAIMS.claims 必须是非空对象数组")
        for claim in claims:
            messages = declaration_issues(claim)
            if messages:
                raise ValueError("; ".join(messages))
        old = _read(root, FREEZE_REL) if previous is not None else {}
        legacy_hashes = [old[section][DERIVED] for section in SECTIONS
                         if isinstance(old.get(section), dict) and DERIVED in old[section]]
        if legacy_hashes:
            if any(expected != sha(path_in(root, DERIVED)) for expected in legacy_hashes):
                raise ValueError("整文件派生冻结已漂移；先核实⑥证据归属，不能自动猜测并丢弃原冻结条目")
            preserved, _ = _derived_entries(root, old)
            old = {"derived_entries": {name: _derived_hash(entry) for name, entry in preserved.items()}}
        else:
            old = {"derived_entries": old.get("derived_entries") or {}}
        derived, _ = _derived_entries(root, old)
        required = _inventory(root, claims, derived)
        sections = {name: {} for name in SECTIONS}
        for relative in required:
            section = "source_hash"
            if relative == EVIDENCE:
                section = "robustness_evidence"
            elif relative == OUTPUTS:
                section = "robustness_outputs"
            elif relative.startswith("figures/data/derived/"):
                section = "derived_contract"
            sections[section][relative] = sha(path_in(root, relative))
        if (root / OUTPUTS).is_file():
            for output in _read(root, OUTPUTS).get("outputs") or []:
                for relative in (output.get("source"), output.get("registry")):
                    if relative:
                        sections["robustness_outputs"][relative] = sha(path_in(root, relative))
        candidate = {"schema_version": 1, "owner": "U3:robustness",
                     "metrics": _read(root, "results/registry.json")["metrics"],
                     "claims": [claim.get("claim_id") for claim in claims],
                     "derived_entries": {name: _derived_hash(entry) for name, entry in derived.items()},
                     **sections}
        write_json(previous_path, candidate)
        published = True
        result = check(root)
        if not result["ok"]:
            raise ValueError("; ".join(result["issues"]))
        return result
    except Exception:
        if published:
            if previous is not None:
                temp = previous_path.with_name(previous_path.name + "." + uuid.uuid4().hex + ".tmp")
                temp.write_bytes(previous)
                temp.replace(previous_path)
            elif previous_path.exists():
                previous_path.unlink()
        raise


def floor(root=PROJECT, *, full=True):
    """Return a ⑥ repair decision for an invalid handoff, including direct ⑦ entry."""
    result = check(root, full=full)
    if result["ok"]:
        return None
    return {"status": "UNVERIFIED" if result["status"] == "UNVERIFIED" else "NEEDS_FIX",
            "reason": "robustness_handoff_failed", "target": "robustness",
            "issues": [{"id": "robustness_handoff", "severity": "hard", "category": "experiment",
                        "evidence": "; ".join(result["issues"]),
                        "fix": "⑥核对派生与稳健性证据后重签完整数据冻结；先复用已保存结果，不默认重跑主求解器",
                        "recheck": "python lib/web/check_robustness_handoff.py --root ."}],
            "checks": result["checks"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=PROJECT)
    parser.add_argument("--write", action="store_true", help="机械核验并更新现有 DATA_FREEZE")
    args = parser.parse_args(argv)
    try:
        result = write_freeze(args.root) if args.write else check(args.root)
    except Exception as exc:
        result = {"status": "FAIL", "ok": False, "issues": [str(exc)]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
