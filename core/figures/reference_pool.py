"""Visual reference pool management, non-repeating rotation, and semantic composition grammars."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import time
from pathlib import Path
from typing import Any, Sequence

from lib.utils.atomic_write import atomic_write_json

_FIGURES_DIR = Path(__file__).resolve().parent
_REF_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")

# 17 semantic composition grammars used as non-mandatory inspiration for paper-driven layout invention.
CONTENT_SHAPE_GRAMMARS: tuple[dict[str, str], ...] = (
    {"id": "modular_overview", "name": "多模块综合总览", "when": "System spans 3-6 coupled modules linking formulation, solver, and evaluation."},
    {"id": "staged_pipeline", "name": "分阶段流水管线", "when": "Clear left-to-right or top-to-bottom transformation across sequential stages."},
    {"id": "ribbon_flow", "name": "渐进色带汇聚流", "when": "Data/features split, filter, and merge along progressive weighted ribbons."},
    {"id": "ring_cycle", "name": "闭环迭代循环", "when": "True closed-loop feedback, rolling horizon, or iterative optimization."},
    {"id": "hero_orbit", "name": "核心枢纽辐射", "when": "One central model/objective interacts with 4-6 surrounding constraints or factors."},
    {"id": "mosaic_panels", "name": "不等大叙事拼版", "when": "Heterogeneous sub-problems with uneven information density need asymmetric panels."},
    {"id": "time_spine", "name": "时间演进脊柱", "when": "Dynamic scheduling, multi-period evolution, or event-triggered rolling horizons."},
    {"id": "map_canvas", "name": "空间网络示意底图", "when": "Routing, spatial zones, depots, geography, or physical network topology is central."},
    {"id": "cutaway_zoom", "name": "宏观到微观剖面放大", "when": "Macro system links to a magnified mathematical/physical sub-mechanism."},
    {"id": "layered_architecture", "name": "分层耦合架构", "when": "Hierarchical physical/data/model/decision layers exchange vertical interfaces."},
    {"id": "side_by_side", "name": "双路机制对照", "when": "Baseline vs proposed mechanism or two policy regimes are contrasted directly."},
    {"id": "branching_tree", "name": "分支决策与灵敏度树", "when": "Hierarchical scenario branching, case decomposition, or decision rules."},
    {"id": "dual_track_coupling", "name": "双轨并行耦合", "when": "Two parallel tracks (e.g. physics + data, static + dynamic) synchronize periodically."},
    {"id": "matrix_quadrant", "name": "二维象限 / 耦合矩阵", "when": "Scenarios or methods organize naturally along two orthogonal axes."},
    {"id": "funnel_sieve", "name": "多级筛选漏斗", "when": "Progressive filtering, candidate pruning, or hierarchical screening."},
    {"id": "causal_graph", "name": "因果 / 贝叶斯依赖网", "when": "Directed dependency graph with structural equations or risk propagation."},
    {"id": "conceptual_teaser", "name": "核心直觉概念主图", "when": "Opening figure pairing intuitive domain geometry with key quantitative takeaways."},
)


def builtin_pool_dir(figures_dir: Path | None = None) -> Path:
    """Return directory containing bundled CC-BY-4.0 reference seed images and pool_index.json."""
    return (figures_dir or _FIGURES_DIR).resolve() / "reference_pool"


def user_pool_dir(config_dir: Path) -> Path:
    """Return persistent user-uploaded reference pool directory under config/."""
    return Path(config_dir).resolve() / "figure_reference_pool"


def _load_builtin_entries(figures_dir: Path | None = None) -> list[dict[str, Any]]:
    pool_dir = builtin_pool_dir(figures_dir)
    idx_path = pool_dir / "pool_index.json"
    if not idx_path.is_file():
        return []
    try:
        raw = json.loads(idx_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return []
    out: list[dict[str, Any]] = []
    for item in raw.get("references") or []:
        if not isinstance(item, dict):
            continue
        fname = str(item.get("filename") or "").strip()
        img_path = pool_dir / "images" / fname
        if fname and img_path.is_file():
            out.append({**item, "builtin": True, "abs_path": str(img_path.resolve())})
    return out


def _load_user_entries(config_dir: Path | None) -> list[dict[str, Any]]:
    if config_dir is None:
        return []
    udir = user_pool_dir(config_dir)
    idx_path = udir / "index.json"
    if not idx_path.is_file():
        return []
    try:
        raw = json.loads(idx_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return []
    out: list[dict[str, Any]] = []
    for item in raw.get("references") or []:
        if not isinstance(item, dict):
            continue
        fname = str(item.get("filename") or "").strip()
        img_path = udir / fname
        if fname and img_path.is_file():
            out.append({**item, "builtin": False, "abs_path": str(img_path.resolve())})
    return out


def list_reference_pool(
    config_dir: Path | None = None,
    *,
    figures_dir: Path | None = None,
    include_abs_path: bool = False,
) -> list[dict[str, Any]]:
    """Return all available reference images (user-uploaded first, then bundled CC-BY-4.0 seeds)."""
    combined = [*_load_user_entries(config_dir), *_load_builtin_entries(figures_dir)]
    if include_abs_path:
        return combined
    return [{k: v for k, v in item.items() if k != "abs_path"} for item in combined]


def get_reference_image_path(
    ref_id: str,
    *,
    config_dir: Path | None = None,
    figures_dir: Path | None = None,
) -> Path | None:
    """Resolve the absolute PNG/image path for one reference pool ID."""
    cleaned = str(ref_id or "").strip()
    if not _REF_ID_RE.fullmatch(cleaned):
        return None
    for item in list_reference_pool(config_dir, figures_dir=figures_dir, include_abs_path=True):
        if item.get("id") == cleaned:
            p = Path(str(item["abs_path"]))
            return p if p.is_file() else None
    return None


def add_user_reference(
    config_dir: Path,
    *,
    image_bytes: bytes,
    filename: str,
    name: str = "",
    grammar: str = "custom",
    style_tags: Sequence[str] | None = None,
    notes: str = "",
) -> dict[str, Any]:
    """Validate and store a user-uploaded reference PNG/JPEG/WEBP image into config/figure_reference_pool/."""
    from PIL import Image
    import io

    if not image_bytes or len(image_bytes) > 12 * 1024 * 1024:
        raise ValueError("参考图大小需在 1B 到 12MB 之间。")

    udir = user_pool_dir(config_dir)
    udir.mkdir(parents=True, exist_ok=True)

    with Image.open(io.BytesIO(image_bytes)) as im:
        if im.mode not in ("RGB", "RGBA"):
            im = im.convert("RGB")
        w, h = im.size
        if max(w, h) > 1400:
            ratio = 1400.0 / float(max(w, h))
            im = im.resize((max(1, int(w * ratio)), max(1, int(h * ratio))), Image.Resampling.LANCZOS)
            w, h = im.size
        stem = re.sub(r"[^A-Za-z0-9_-]+", "_", Path(filename or "ref").stem).strip("_")[:24] or "ref"
        ref_id = f"user_{stem}_{int(time.time() * 1000) % 1_000_000}"
        out_name = f"{ref_id}.png"
        out_path = udir / out_name
        im.save(out_path, format="PNG", optimize=True)

    entry = {
        "id": ref_id,
        "name": (name or Path(filename or ref_id).stem).strip()[:60] or ref_id,
        "filename": out_name,
        "grammar": str(grammar or "custom").strip()[:40],
        "style_tags": [str(t).strip()[:24] for t in (style_tags or ["user", "custom"]) if str(t).strip()][:8],
        "width": w,
        "height": h,
        "aspect": round(w / max(1, h), 2),
        "notes": str(notes or "User-supplied visual craft reference.").strip()[:240],
        "license": "user",
        "builtin": False,
    }
    idx_path = udir / "index.json"
    existing = _load_user_entries(config_dir)
    stored = [{k: v for k, v in item.items() if k != "abs_path"} for item in existing]
    stored.insert(0, entry)
    atomic_write_json(idx_path, {"schema_version": 1, "references": stored})
    return entry


def delete_user_reference(config_dir: Path, ref_id: str) -> bool:
    """Delete a user-uploaded reference image (bundled seeds are immutable)."""
    cleaned = str(ref_id or "").strip()
    if not _REF_ID_RE.fullmatch(cleaned):
        return False
    udir = user_pool_dir(config_dir)
    idx_path = udir / "index.json"
    if not idx_path.is_file():
        return False
    existing = _load_user_entries(config_dir)
    kept: list[dict[str, Any]] = []
    removed = False
    for item in existing:
        if item.get("id") == cleaned:
            removed = True
            Path(str(item["abs_path"])).unlink(missing_ok=True)
        else:
            kept.append({k: v for k, v in item.items() if k != "abs_path"})
    if removed:
        atomic_write_json(idx_path, {"schema_version": 1, "references": kept})
    return removed


def select_artist_references(
    count: int = 4,
    *,
    config_dir: Path | None = None,
    figures_dir: Path | None = None,
    exclude_ids: Sequence[str] | None = None,
    preferred_ids: Sequence[str] | None = None,
    seed_key: str = "",
) -> list[dict[str, Any]]:
    """Select `count` diverse visual references across distinct grammars without repeating IDs."""
    pool = list_reference_pool(config_dir, figures_dir=figures_dir, include_abs_path=True)
    if not pool:
        return []
    excl = {str(x).strip() for x in (exclude_ids or []) if str(x).strip()}
    avail = [item for item in pool if item["id"] not in excl] or list(pool)

    picked: list[dict[str, Any]] = []
    picked_ids: set[str] = set()
    used_grammars: set[str] = set()

    # 1) Honor explicitly preferred reference IDs first (e.g., user-selected or user-uploaded)
    by_id = {item["id"]: item for item in avail}
    for pid in preferred_ids or ():
        item = by_id.get(str(pid or "").strip())
        if item and item["id"] not in picked_ids:
            picked.append(item)
            picked_ids.add(item["id"])
            used_grammars.add(str(item.get("grammar") or ""))
            if len(picked) >= count:
                return picked

    # 2) Deterministically rotate starting offset from seed_key so different figures/papers don't always get the same 4
    digest = hashlib.sha256((seed_key or "default").encode("utf-8", errors="replace")).digest()
    offset = int.from_bytes(digest[:4], "big") % len(avail)
    rotated = avail[offset:] + avail[:offset]

    # Prefer user references if present, then distinct grammars
    user_first = [x for x in rotated if not x.get("builtin")] + [x for x in rotated if x.get("builtin")]
    for item in user_first:
        if len(picked) >= count:
            break
        if item["id"] in picked_ids:
            continue
        gram = str(item.get("grammar") or "")
        if gram and gram in used_grammars and len(user_first) >= count:
            continue
        picked.append(item)
        picked_ids.add(item["id"])
        used_grammars.add(gram)

    # Backfill if pool is smaller than count or grammars collided
    for item in user_first:
        if len(picked) >= count:
            break
        if item["id"] not in picked_ids:
            picked.append(item)
            picked_ids.add(item["id"])
    return picked


def stage_reference_into_dir(ref_entry: dict[str, Any] | None, target_dir: Path, filename: str = "reference.png") -> Path | None:
    """Copy a reference pool PNG into an artist sandbox folder."""
    if not ref_entry:
        return None
    src = Path(str(ref_entry.get("abs_path") or ""))
    if not src.is_file():
        return None
    target_dir.mkdir(parents=True, exist_ok=True)
    dst = target_dir / filename
    shutil.copy2(src, dst)
    return dst
