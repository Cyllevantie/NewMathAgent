"""Stage-4 data-lock verification helpers shared by provenance and robustness_source."""

from __future__ import annotations

import importlib
import json
import re
import sys
from pathlib import Path

from .evidence import path_in
from .field_color import normalize_unit as _norm_unit


def _json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def _unit(value):
    if value is None:
        return None
    text = _norm_unit(value)
    return "1" if text.casefold() in {"", "dimensionless", "无量纲"} else text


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
