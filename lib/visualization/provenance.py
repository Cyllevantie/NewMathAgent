"""Resolve numeric sources and validate literals used by figure bindings."""
from __future__ import annotations

import importlib
import json
import re
import sys
from pathlib import Path

import numpy as np

from lib.result_contract.core import pointer
from .evidence import path_in, sha
from .field_color import normalize_unit as _norm_unit


def _json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def _unit(value):
    if value is None:
        return None
    text = _norm_unit(value)
    return "1" if text.casefold() in {"", "dimensionless", "无量纲"} else text


def _field_unit(root, bundle, field, seen=()):
    if bundle in seen:
        raise ValueError("派生来源含循环")
    if not bundle.startswith("derived/"):
        manifest = _json(path_in(root, "figures/DATA_MANIFEST.json"))
        fields = (((manifest.get("figures") or {}).get(bundle) or {}).get("data") or {}).get("fields") or {}
        if field not in fields:
            raise ValueError(f"{bundle}:{field} 未登记在 DATA_MANIFEST")
        return _unit(fields[field].get("unit"))
    name = bundle.split("/", 1)[1]
    entries = _json(path_in(root, "figures/derived_manifest.json")).get("entries") or {}
    entry = entries.get(name)
    if not isinstance(entry, dict) or field not in (entry.get("fields") or []):
        raise ValueError(f"派生字段 {bundle}:{field} 未登记")
    if not all(entry.get(key) for key in ("source_hash", "output_hash", "code_fingerprint")):
        raise ValueError(f"派生字段 {bundle}:{field} 缺来源快照")
    scripts = Path(__file__).resolve().parents[2] / "skills/research-figures/data-figures/scripts"
    if str(scripts) not in sys.path:
        sys.path.insert(0, str(scripts))
    checker = importlib.import_module("check_derived_data")
    errors = [message for message in checker.check(root)["issues"]
              if str(message).startswith(name + ":")]
    if errors:
        raise ValueError("; ".join(errors))
    source_bundle, source_field = str(entry.get("source") or "").split(":", 1)
    path_in(root, f"figures/data/{source_bundle}.npz")
    source_unit = _field_unit(root, source_bundle, source_field, (*seen, bundle))
    if source_unit is None:
        raise ValueError("派生来源缺独立登记的单位")
    op = entry.get("op")
    if op in {"difference", "ratio"}:
        other_bundle, other_field = str((entry.get("params") or {}).get("other") or "").split(":", 1)
        if source_unit != _field_unit(root, other_bundle, other_field, (*seen, bundle)):
            raise ValueError("派生差值/比值的两端单位不一致")
    if op in {"slice", "aggregate", "difference", "abs", "offset", "cumulative"} and field == "value":
        return source_unit
    if op in {"ratio", "normalize"} and field == "value":
        return "1"
    raise ValueError(f"派生算子 {op!r} 的输出单位需专用声明；直接绑定派生字段")


def read_reference(root, ref):
    """Read a bundle field or JSON/NPZ artifact and its independently stored unit."""
    if root is None or not isinstance(ref, dict):
        raise ValueError("来源需要显式工作区 root 和对象引用")
    root = Path(root).resolve()
    bundle, field = ref.get("bundle"), ref.get("field")
    if bundle:
        if not isinstance(bundle, str) or not isinstance(field, str) or not field:
            raise ValueError("bundle 来源需要 bundle/field")
        rel = f"figures/data/{bundle}.npz"
        unit = _field_unit(root, bundle, field)
        path = path_in(root, rel)
        with np.load(path, allow_pickle=False) as data:
            if field not in data.files:
                raise ValueError(f"来源 {bundle} 缺字段 {field!r}")
            return data[field].copy(), unit
    rel = ref.get("artifact")
    if not isinstance(rel, str) or not rel:
        raise ValueError("来源需要 artifact 或 bundle/field")
    path = path_in(root, rel)
    if path.suffix.lower() == ".npz":
        if not isinstance(field, str) or not field:
            raise ValueError("NPZ 来源需要 field")
        try:
            bundle = path.relative_to(root / "figures/data").with_suffix("").as_posix()
        except ValueError:
            with np.load(path, allow_pickle=False) as data:
                return data[field].copy(), None
        return read_reference(root, {"bundle": bundle, "field": field})
    if path.suffix.lower() != ".json":
        raise ValueError("数值来源只支持 JSON pointer 或 NPZ field")
    value = pointer(_json(path), ref.get("pointer", ""))
    if isinstance(value, dict) and "value" in value:
        return value["value"], _unit(value.get("unit"))
    return value, None


def _data_tool(name):
    scripts = Path(__file__).resolve().parents[2] / "skills/research-figures/data-figures/scripts"
    if str(scripts) not in sys.path:
        sys.path.insert(0, str(scripts))
    return importlib.import_module(name)


def _validated_lock(root, bundle):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", str(bundle)):
        raise ValueError("来源未被④数据锁认证：bundle 标识不合法")
    path = path_in(root, f"figures/{bundle}.lock.json")
    if not path.is_file():
        raise ValueError(f"来源未被④数据锁认证：{bundle} 缺 v2 lock")
    lock = _json(path)
    if (not isinstance(lock, dict) or type(lock.get("schema_version")) is not int
            or lock.get("schema_version") != 2
            or lock.get("owner") != "4Coding-and-computation"):
        raise ValueError(f"来源未被④数据锁认证：{bundle} 需要④持有的 v2 lock")
    checker = _data_tool("figure_lock")
    issues = checker._verify_one(root, bundle, check_meta=False)
    failed = [item["message"] for item in issues if item.get("kind") in {"data", "contract"}]
    if failed:
        raise ValueError(f"来源锁失效：{bundle}: " + "; ".join(failed))
    manifest = _json(path_in(root, "figures/DATA_MANIFEST.json"))
    entry = (manifest.get("figures") or {}).get(bundle) or {}
    declared = (entry.get("data") or {}).get("fields") or {}
    semantic = entry.get("fields") or {}
    for name, meta in ((lock.get("data") or {}).get("fields") or {}).items():
        recorded = declared.get(name)
        if not isinstance(recorded, dict) or not isinstance(semantic.get(name), dict):
            raise ValueError(f"来源锁失效：{bundle}:{name} 缺字段元数据")
        if (_unit(recorded.get("unit")) != _unit(meta.get("unit"))
                or _unit(semantic[name].get("unit")) != _unit(meta.get("unit"))):
            raise ValueError(f"来源锁失效：{bundle}:{name} 单位元数据与锁不一致")
        for key in ("shape", "dtype"):
            if key in recorded and recorded[key] != meta.get(key):
                raise ValueError(f"来源锁失效：{bundle}:{name} {key} 元数据与锁不一致")
    return lock


def certify_empirical_reference(root, ref, _seen=()):
    """Read a value only after its input is anchored by valid stage-④ locks."""
    if root is None or not isinstance(ref, dict):
        raise ValueError("来源未被④数据锁认证：需要显式 root 和来源对象")
    root = Path(root).resolve()
    if ref.get("source_type") == "robustness":
        from .robustness_source import certify
        return certify(root, ref)
    if ref.get("source_type") is not None:
        raise ValueError("数值来源 source_type 未受支持")
    bundle = ref.get("bundle")
    if not bundle and ref.get("artifact"):
        path = path_in(root, ref["artifact"])
        if path.suffix.lower() == ".npz" and path.is_relative_to(root / "figures/data"):
            bundle = path.relative_to(root / "figures/data").with_suffix("").as_posix()
    if bundle:
        if bundle in _seen:
            raise ValueError("来源锁失效：派生来源含循环")
        field = ref.get("field")
        if not isinstance(field, str) or not field:
            raise ValueError("来源未被④数据锁认证：bundle 来源缺 field")
        if str(bundle).startswith("derived/"):
            entries = _json(path_in(root, "figures/derived_manifest.json")).get("entries") or {}
            entry = entries.get(str(bundle).split("/", 1)[1]) or {}
            expected = path_in(root, f"figures/data/{bundle}.npz")
            if path_in(root, entry.get("path") or "") != expected:
                raise ValueError("来源锁失效：派生 manifest.path 与读取路径不一致")
            dependencies = [entry.get("source")]
            params = entry.get("params") or {}
            if entry.get("op") in {"difference", "ratio"}:
                dependencies.append(params.get("other"))
            if entry.get("op") == "aggregate":
                dependencies.append(params.get("by"))
            for dependency in dependencies:
                source_bundle, source_field = str(dependency or "").split(":", 1)
                certify_empirical_reference(root, {"bundle": source_bundle, "field": source_field},
                                             (*_seen, bundle))
            return read_reference(root, {"bundle": bundle, "field": field})
        lock = _validated_lock(root, bundle)
        fields = (lock.get("data") or {}).get("fields") or {}
        if field not in fields:
            raise ValueError(f"来源未被④数据锁认证：{bundle}:{field} 未登记在 lock")
        expected = path_in(root, f"figures/data/{bundle}.npz")
        if path_in(root, (lock.get("data") or {}).get("path") or "") != expected:
            raise ValueError("来源锁失效：lock.data.path 与读取路径不一致")
        with np.load(expected, allow_pickle=False) as data:
            return data[field].copy(), _unit(fields[field].get("unit"))
    rel = ref.get("artifact")
    if not isinstance(rel, str) or not rel:
        raise ValueError("来源未被④数据锁认证：来源缺 artifact 或 bundle/field")
    path = path_in(root, rel)
    if path.suffix.lower() != ".json":
        raise ValueError("来源未被④数据锁认证：只支持锁定 JSON 或 bundle 字段")
    candidates, failures = [], []
    for lock_path in sorted((root / "figures").glob("*.lock.json")):
        lock = _json(lock_path)
        if not isinstance(lock, dict) or lock.get("schema_version") != 2:
            continue
        sources = lock.get("sources") or {}
        if not isinstance(sources, dict):
            continue
        for source, digest in sources.items():
            if path_in(root, str(source).replace("\\", "/")) == path:
                candidates.append((lock_path.name[:-len(".lock.json")], digest))
    for owner, digest in candidates:
        try:
            _validated_lock(root, owner)
            if sha(path) != digest:
                raise ValueError("来源文件 SHA 与④锁不一致")
            return read_reference(root, ref)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            failures.append(str(exc))
    if failures:
        raise ValueError("来源锁失效：" + "; ".join(failures))
    raise ValueError(f"来源未被④数据锁认证：{rel} 不在既有有效 lock.sources 中")


def _same(actual, expected):
    a, b = np.asarray(actual), np.asarray(expected)
    if a.shape != b.shape:
        return False
    if a.dtype.kind in "biufc" and b.dtype.kind in "biufc":
        return bool(np.all(np.isfinite(a)) and np.all(np.isfinite(b))
                    and np.allclose(a, b, rtol=1e-9, atol=1e-12))
    return bool(np.array_equal(a, b))


def _constant_reference(root, source, value, unit):
    rel = source.get("artifact") or source.get("file") or ""
    path = path_in(root, rel)
    try:
        path.relative_to(Path(root).resolve() / "request")
    except ValueError:
        raise ValueError("题给/几何常量的来源须在 request/ 中；计算结果用 empirical") from None
    if "quote" in source:
        quote = source["quote"]
        if not isinstance(quote, str) or not quote.strip() or quote not in path.read_text(encoding="utf-8-sig"):
            raise ValueError("常量 quote 不在题面来源中")
        numbers = re.findall(r"(?<![A-Za-z0-9_.])[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", quote)
        values = np.asarray(value)
        if values.dtype.kind not in "iuf" or not all(any(float(x) == float(n) for n in numbers)
                                                     for x in values.flat):
            raise ValueError("常量数值不在题面 quote 中")
        if unit != "1" and str(unit) not in quote:
            raise ValueError("常量单位不在题面 quote 中")
        return value, unit
    return read_reference(root, source)


def check_literals(field_map, roles, *, root=None):
    """Return provenance findings; field roles come from trusted template metadata."""
    issues = []

    def visit(node, role, where):
        role = roles.get(where, role)
        if isinstance(node, dict) and ("literal" in node or node.get("kind") == "literal"):
            value = node.get("literal", node.get("value"))
            kind = node.get("literal_kind")
            if kind is None:
                if role not in {"label", "constant_or_empirical", "geometry"}:
                    issues.append(f"field_map.{where}: 实证 literal 缺 literal_kind/source；改为 bundle 字段或登记 empirical 来源")
                return
            if kind not in {"label", "constant", "empirical"}:
                issues.append(f"field_map.{where}: literal_kind 只支持 label/constant/empirical")
                return
            if kind == "label":
                if role != "label":
                    issues.append(f"field_map.{where}: {role} 字段不能自报成 label")
                return
            if role == "label" or (kind == "constant" and role not in {"constant_or_empirical", "sourced_constant_or_empirical", "geometry"}):
                issues.append(f"field_map.{where}: {role} 字段不能自报成 {kind}")
                return
            source = node.get("source") or node.get("derived_from")
            if not isinstance(source, dict) or "unit" not in node:
                issues.append(f"field_map.{where}: {kind} literal 需要 source/derived_from 对象和 unit")
                return
            try:
                unit = _unit(node["unit"])
                expected, expected_unit = (_constant_reference(root, source, value, unit)
                                           if kind == "constant" else certify_empirical_reference(root, source))
                if expected_unit is None or unit != expected_unit:
                    raise ValueError(f"单位不匹配或来源未登记单位：{unit!r} / {expected_unit!r}")
                if not _same(value, expected):
                    raise ValueError("literal 与来源的实际值/形状不一致")
            except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
                issues.append(f"field_map.{where}: {exc}")
            return
        if isinstance(node, dict):
            for key, value in node.items():
                visit(value, role, f"{where}.{key}")
        elif isinstance(node, (list, tuple)):
            for index, value in enumerate(node):
                visit(value, role, f"{where}[{index}]")
        elif (isinstance(node, (int, float, bool, np.number, np.ndarray))
              and role not in {"label", "constant_or_empirical", "geometry"}):
            issues.append(f"field_map.{where}: 实证数值必须绑定字段或登记 empirical literal 来源")

    for name, spec in (field_map or {}).items():
        visit(spec, roles.get(name, "empirical"), str(name))
    return issues


def require_literals(field_map, roles, *, root=None):
    issues = check_literals(field_map, roles, root=root)
    if issues:
        raise ValueError("; ".join(issues))
