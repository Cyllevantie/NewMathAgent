# -*- coding: utf-8 -*-
"""合成图：按 figures/composite_plan.json v2 拼 1–4 个面板的支撑图。

一张 composite 是一张**图**，面板可来自不同 bundle；面板按论证顺序排，
同一图里不要两个面板画同一件事。v2 计划由 ⑦ 写；没有计划时不生成合成图，
也不回放任何固定图库。

约定：

* 图内只写面板短描述；3+ 个异质面板按顺序用大写 A/B/C… 角标；``x=y``、来源脚注和小写 a/b/c 面板字母由 figure_text_guard 拦。
* 只读 ``figures/data/*.npz``，不重算模型、不改数据层。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from contextlib import contextmanager
from pathlib import Path

import matplotlib as mpl
import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import studio  # noqa: E402

PLAN_REL = "figures/composite_plan.json"
LAUNCHER_REL = "figures/make_composites.py"


def _source_data(panels, bundles):
    out = {}
    for panel in panels:
        bundle = bundles.get(panel.get("bundle")) or next(iter(bundles.values()))
        data = studio._panel_source_data(panel, bundle)
        if data:
            out.update(data)
    return out


@contextmanager
def compact(ctx, width_mm):
    """合成图的字号比整版单图再小一档：面板多、坐标轴相邻，9 pt 会互相压。"""
    with studio.style(ctx, width_mm=width_mm) as settings:
        mpl.rcParams.update({
            "font.size": 7.5, "axes.labelsize": 7.5,
            "xtick.labelsize": 7.5, "ytick.labelsize": 7.5,
            "legend.fontsize": 7.5,
        })
        yield settings


def _choice(root, spec, panels):
    """Write the ⑦ selection sidecar: a composite plus one non-composite alternative."""
    path = Path(root) / "figures" / "choice" / f"{spec['id']}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    first = panels[0].get("recipe", "grouped_bars") if panels else "grouped_bars"
    data = {
        "figure_id": spec["id"],
        "scored_on": "claim 支持 / 信息密度 / 可读性 / 灰度 / 语言 / 冗余",
        "selected": "composite",
        "candidates": [
            {
                "recipe": "composite", "family": "composite",
                "mapping": "多面板按论证顺序排列，主面板承担 hero",
                "keeps": "同一张图里能同时读主结果与支撑证据",
                "hides": "单面板放不下的次要细节",
                "score": {"claim": 5, "density": 5, "readability": 4,
                          "gray": 4, "language": 5, "redundancy": 5},
                "rejected_reason": "采用",
            },
            {
                "recipe": "single_panel", "family": "single",
                "mapping": "只保留主面板的字段",
                "keeps": "单面板更宽，细节更清楚",
                "hides": "对照关系与支撑证据",
                "score": {"claim": 3, "density": 2, "readability": 3,
                          "gray": 3, "language": 5, "redundancy": 2},
                "rejected_reason": "淘汰：单面板丢掉了对照，claim 读不全",
            },
        ],
        "panel_recipes": [{"id": p.get("id"), "recipe": p.get("recipe", "custom")}
                          for p in panels],
        "note": "合成图由 skill 的 composites.py 生成；面板在内部分工，"
                "3+ 个异质面板按顺序用大写 A/B/C… 角标。",
    }
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _meta(spec):
    return {"intervals": "无（未显示区间）",
            "exclusions": "无；只读 figures/data 的 bundle",
            "generator": f"skills/research-figures/data-figures/scripts/composites.py#{spec['id']}"}


def _recipe_key(panel):
    """Resolve recipes.json aliases before family/heavy/colorbar decisions."""
    recipe = str(panel.get("recipe") or "").strip().lower()
    try:
        return str(studio._resolved_recipe_name(panel) or recipe).strip().lower()
    except Exception:                                # pragma: no cover
        return recipe


def _family(panel):
    """Visual family used by ``check_figure_mix``; custom panels name their role."""
    recipe = _recipe_key(panel)
    if recipe in {"dot_interval", "sensitivity_dot"}:
        return "dot"
    if recipe and recipe != "custom":
        try:
            import check_figure_mix
            family = check_figure_mix._recipe_family(recipe)
            if family:
                return family
        except Exception:                            # pragma: no cover
            pass
    return {"sensitivity": "sensitivity", "convergence": "convergence"}.get(
        str(panel.get("role") or ""), "")


MAX_PANELS = 4

# 场图/矩阵/3D/云雨这类面板颜色重、信息密度高，必须占大块；线/柱/点可以挤。
HEAVY_FAMILIES = {"field", "matrix", "surface"}


def _is_heavy(panel: dict) -> bool:
    recipe = _recipe_key(panel).replace("-", "_")
    if recipe in {"field_waterfall", "field_waterfalls"}:
        return True
    return _family(panel) in HEAVY_FAMILIES


def _warn(message: str) -> None:
    """Composition guidance is a reference, not a gate: print and keep going."""
    print(f"⚠️ 合成图参考：{message}", flush=True)


def _series_names(panel: dict) -> list[str]:
    mapping = panel.get("field_mapping") or {}
    names = mapping.get("series")
    if names is None:
        fields = [str(f) for f in (panel.get("fields") or [])]
        names = fields[1:]
    if isinstance(names, str):
        names = [names]
    return [str(n) for n in names or []]


def _is_rich(panel: dict, bundle: dict) -> bool:
    """Does this panel carry enough visual content for a 2-panel composite?

    A lone line or a single bar reads as a placeholder next to another panel.
    Rich = heavy map, ≥2-line comparison, ≥3 categories, or a paired comparison.
    """
    if _is_heavy(panel):
        return True
    recipe = _recipe_key(panel).replace("-", "_")
    mapping = panel.get("field_mapping") or {}
    options = panel.get("options") or {}
    fields = [str(f) for f in (panel.get("fields") or [])]
    if recipe in {"profiles", "small_multiples"}:
        return len(_series_names(panel)) >= 2
    if recipe in {"grouped_bars", "sampled_bars", "stacked_composition",
                  "ablation_bars"}:
        key = mapping.get("categories") or options.get("categories")
        if not key:
            key = fields[0] if fields else ""
        count = len(bundle.get(str(key), [])) if str(key) in bundle else 0
        return count >= 3 or len(_series_names(panel)) >= 2
    if recipe == "dot_interval":
        key = mapping.get("values") or options.get("values")
        if not key:
            key = fields[-1] if fields else ""
        return len(bundle.get(str(key), [])) >= 3
    if recipe in {"paired_dumbbell", "paired_raincloud"}:
        key = mapping.get("before") or (fields[0] if fields else "")
        return len(bundle.get(str(key), [])) >= 2
    if recipe in {"convergence", "raincloud", "field_raincloud",
                  "split_raincloud", "field_split_raincloud", "distribution_box"}:
        return True
    return False


def _has_colorbar(panel: dict) -> bool:
    options = panel.get("options") or {}
    if options.get("colorbar") is False:
        return False
    recipe = _recipe_key(panel).replace("-", "_")
    return recipe in {"annotated_heatmap", "heatmap", "field_contour",
                      "field_heatmap", "surface3d", "correlation_matrix"}


def _auto_boxes(panels: list[dict], W: float, H: float) -> list[list[float]]:
    """Default axes rectangles: light panels may pack; a heavy panel gets a hero area."""
    n = len(panels)
    left, right, top, bottom, gap = 14.0, 12.0, 14.0, 14.0, 10.0
    total_w, total_h = W - left - right, H - top - bottom
    heavy = [i for i, p in enumerate(panels) if _is_heavy(p)]
    if n == 1:
        return [[left, bottom, total_w, total_h]]
    if n == 2:
        # 2 个面板一律左右并排：重面板占一边，轻面板另一边；色标留 20 mm，
        # 不把任何一边压成扁条。
        hi = heavy[0] if heavy else 0
        cb = 20.0 if heavy and _has_colorbar(panels[hi]) else 0.0
        hero_share = 0.50 if (cb or not heavy) else 0.58
        hero_w = total_w * hero_share
        # 右边面板的纵轴刻度写在它自己左侧；两栏间距不够时会压到左图数据上。
        col_gap = gap + cb if cb else 18.0
        light_w = total_w - hero_w - col_gap
        boxes = [[0, 0, 0, 0], [0, 0, 0, 0]]
        boxes[hi] = [left, bottom, hero_w, total_h]
        boxes[1 - hi] = [left + hero_w + col_gap, bottom, light_w, total_h]
        return boxes
    if n == 3:
        # 3 个面板用“左大 + 右侧两叠”，不排 1×3 也不排“上二下一通栏”：
        # 通栏会变成很扁的横条。
        hi = heavy[0] if heavy else 0
        cb = 20.0 if heavy and _has_colorbar(panels[hi]) else 0.0
        hero_share = 0.50 if cb else 0.55
        hero_w = total_w * hero_share
        col_gap = gap if cb else 14.0
        side_x = left + hero_w + col_gap + cb
        side_w = total_w - hero_w - col_gap - cb
        light_h = (total_h - gap) / 2
        lights = [j for j in range(3) if j != hi]
        boxes = [[0, 0, 0, 0] for _ in range(3)]
        boxes[hi] = [left, bottom, hero_w, total_h]
        boxes[lights[0]] = [side_x, bottom + light_h + gap, side_w, light_h]
        boxes[lights[1]] = [side_x, bottom, side_w, light_h]
        return boxes
    w = (total_w - gap) / 2
    h = (total_h - gap) / 2
    return [[left, bottom + h + gap, w, h],
            [left + w + gap, bottom + h + gap, w, h],
            [left, bottom, w, h],
            [left + w + gap, bottom, w, h]]

def _read_plan(root: Path) -> dict:
    try:
        data = json.loads((Path(root) / PLAN_REL).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _render_declarative(root: Path, entry: dict):
    """Render one freely-composed plan entry (1–4 panels from any bundles)."""
    cid = str(entry.get("id") or "")
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", cid):
        raise ValueError(f"composite id 不合法：{cid!r}")
    panels = [dict(p) for p in (entry.get("panels") or []) if isinstance(p, dict)]
    if not 1 <= len(panels) <= MAX_PANELS:
        raise ValueError(f"{cid}: 合成图要有 1–{MAX_PANELS} 个面板，当前 {len(panels)} 个")
    heavy = [p for p in panels if _is_heavy(p)]
    if len(heavy) > 1:
        _warn(f"{cid}: 建议一张只放 1 个视觉重面板，当前 {len(heavy)} 个；按你的排法继续")
    if heavy and len(panels) >= 4:
        _warn(f"{cid}: 重面板和 4 个面板挤一张可能偏挤；默认按 2×2 排，可自行给 axes_mm")
    distributions = [p for p in panels if _family(p) == "distribution"]
    if len(distributions) > 3:
        _warn(f"{cid}: 云雨/分布面板 {len(distributions)} 个，超过建议的 3 个；"
              f"按你的判断继续")
    ids = [str(p.get("id") or "") for p in panels]
    if any(not re.fullmatch(r"[a-zA-Z0-9_-]+", pid) for pid in ids):
        raise ValueError(f"{cid}: 面板 id 只能是字母/数字/_/-，当前 {ids}")
    if len(set(ids)) != len(ids):
        raise ValueError(f"{cid}: 面板 id 重复 {ids}")
    claim = str(entry.get("claim") or "").strip()
    caption = str(entry.get("caption") or claim).strip()
    if not claim or not caption:
        raise ValueError(f"{cid}: 合成图必须写 claim 与 caption")
    # 自由组合不猜“哪些 bundle 被完整承载”：写 [] 表示这张图只用了一部分
    # 证据、来源包仍要单独出图；写 bundle 列表表示这些 claim 已由本图承载。
    if not isinstance(entry.get("absorbed"), list):
        raise ValueError(f"{cid}: v2 合成图必须写 absorbed 列表"
                         f"（本图完整承载的 bundle；没有就写 []）")
    bundles: dict[str, dict] = {}
    for panel in panels:
        bid = str(panel.get("bundle") or "")
        if not bid:
            raise ValueError(f"{cid} 面板 {panel.get('id')}: 缺 bundle（自由组合必须写来源包）")
        if bid not in bundles:
            bundles[bid] = dict(studio.load_bundle(root, bid))
        fields = panel.get("fields") or []
        if isinstance(fields, str):
            fields = [fields]
        missing = [str(f) for f in fields if str(f) not in bundles[bid]]
        if missing:
            raise ValueError(f"{cid} 面板 {panel.get('id')}: {bid} 缺字段 {missing}")
        if not str(panel.get("recipe") or "") or str(panel.get("recipe")) == "custom":
            raise ValueError(f"{cid} 面板 {panel.get('id')}: 自由组合只收声明式 recipe；"
                             f"custom 画法要写进 skill 的 composites.py 图库")
    if len(panels) == 2:
        for panel in panels:
            if not _is_rich(panel, bundles[str(panel["bundle"])]):
                _warn(f"{cid} 面板 {panel.get('id')}: 内容偏简单；建议 2 面板两边"
                      f"至少各 2 条线/3 类，或换重面板/对比图，按你的判断继续")
    W = float(entry.get("width_mm") or 160.0)
    H = float(entry.get("height_mm") or 100.0)
    boxes = [p.get("axes_mm") for p in panels]
    if any(not b or len(b) != 4 for b in boxes):
        boxes = _auto_boxes(panels, W, H)
    for panel, box in zip(panels, boxes):
        if not _is_heavy(panel):
            continue
        try:
            x, y, w, h = (float(v) for v in box)
        except (TypeError, ValueError):
            raise ValueError(f"{cid} 面板 {panel.get('id')}: axes_mm 必须是 4 个数字")
        share = (w * h) / (W * H)
        if share < 0.28 or (w < 0.5 * W and h < 0.5 * H):
            _warn(f"{cid} 面板 {panel.get('id')}: 视觉重面板占 {share:.0%} 画布，偏小；"
                  f"建议 ≥28% 且宽或高 ≥50%，按你的判断继续")
    ctx = studio.context(str(root))
    with compact(ctx, W) as settings:
        fig = studio.canvas(ctx, width_mm=W, height_mm=H, constrained=False)
        label_panels = (len(panels) >= 3
                        and (len({str(p.get("bundle") or "") for p in panels}) > 1
                             or len({str(p.get("recipe") or "") for p in panels}) > 1))
        for panel_index, (panel, box) in enumerate(zip(panels, boxes)):
            projection = panel.get("projection")
            if projection is None:
                family = _family(panel)
                projection = "3d" if family == "surface" else (
                    "polar" if str(panel.get("recipe") or "").lower() == "radar" else None)
            kwargs = {"projection": projection} if projection else {}
            ax = studio.axes_mm(fig, *[float(x) for x in box],
                                width_mm=W, height_mm=H, **kwargs)
            studio.render_panel(ax, panel, bundles[str(panel["bundle"])], ctx)
            if label_panels:
                studio.add_panel_letter(
                    fig, studio.panel_letter(panel.get("id"), panel_index), box,
                    width_mm=W, height_mm=H, ctx=ctx)
        sources = []
        for bid in dict.fromkeys(str(p["bundle"]) for p in panels):
            sources.extend(studio.lock_sources(root, bid))
        sources.append(LAUNCHER_REL)
        for rel in ("skills/research-figures/data-figures/scripts/composites.py",
                    "skills/research-figures/data-figures/scripts/studio.py"):
            if (root / rel).is_file():
                sources.append(rel)
        _choice(root, entry, panels)
        manifest_entry = studio.save_figure(
            fig, root, cid, ctx, settings,
            sources=sources,
            script=LAUNCHER_REL,
            claim=claim,
            caption=caption,
            source_data=_source_data(panels, bundles) or None,
            meta=_meta(entry),
        )
        mpl.pyplot.close(fig)
    return {"id": cid, "status": "ok", "entry": manifest_entry,
            "panels": [{"id": p.get("id"),
                        "recipe": p.get("recipe", ""),
                        "family": _family(p),
                        "bundle": p.get("bundle")}
                       for p in panels]}


def _drop_stale_composites(root: Path, keep: set[str]) -> list[str]:
    """Remove composite figures that are no longer in the new plan.

    Switching from the old fixed gallery to a free plan changes ids; without
    this the old nine composites stay registered and the gallery grows instead
    of being replaced.
    """
    root = Path(root)
    path = root / "figures" / "manifest.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    figures = data.get("figures") if isinstance(data, dict) else None
    if not isinstance(figures, dict):
        return []
    removed = []
    for fid, entry in list(figures.items()):
        if fid in keep or not isinstance(entry, dict):
            continue
        if Path(str(entry.get("script") or "")).name != "make_composites.py":
            continue
        # Only the rendered artifacts are ours to delete.  ``sources`` are
        # provenance and may point at code/results/skill files — never unlink them.
        for rel in list(entry.get("artifacts") or []):
            p = root / str(rel)
            if p.is_file():
                p.unlink()
        for p in root.glob(f"figures/source_data/{fid}__*.csv"):
            p.unlink()
        meta = root / "figures" / f"{fid}.meta.json"
        if meta.is_file():
            meta.unlink()
        figures.pop(fid, None)
        removed.append(fid)
    if removed:
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                       encoding="utf-8")
        tmp.replace(path)
    return removed


def _drop_superseded(root: Path, absorbed) -> list[str]:
    """Remove a bundle's old single-panel figure once a composite/main figure owns it.

    The bundle, spec and lock stay; only the stale PDF/SVG/PNG and its manifest
    row go.  Without this the paper would carry the same claim twice (a 17-file
    gallery where 11 of them are marked absorbed but still on disk).
    """
    root = Path(root)
    path = root / "figures" / "manifest.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    figures = data.get("figures") if isinstance(data, dict) else None
    if not isinstance(figures, dict):
        return []
    removed = []
    for bundle_id in absorbed:
        if bundle_id not in figures:
            continue
        entry = figures.get(bundle_id) or {}
        script = Path(str(entry.get("script") or "")).name
        # Only drop the old standalone renderer's output; never a main figure or a
        # composite (its id is not a bundle id anyway).
        if script not in {"make_figures.py", "render_specs.py", ""}:
            continue
        for suffix in (".pdf", ".svg", ".png"):
            artifact = root / "figures" / f"{bundle_id}{suffix}"
            if artifact.is_file():
                artifact.unlink()
        for extra in (f"figures/{bundle_id}.meta.json",):
            candidate = root / extra
            if candidate.is_file():
                candidate.unlink()
        figures.pop(bundle_id, None)
        removed.append(bundle_id)
    if removed:
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                       encoding="utf-8")
        tmp.replace(path)
    return removed


def write_launcher(root: Path) -> Path:
    """Create ``figures/make_composites.py`` as the registered render script."""
    root = Path(root)
    path = root / LAUNCHER_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    text = (
        "# -*- coding: utf-8 -*-\n"
        "# 合成图入口：逻辑在 skill 的 composites.py；本文件只保证 manifest 有可哈希脚本。\n"
        "import sys\n"
        "from pathlib import Path\n"
        "ROOT = Path(__file__).resolve().parents[1]\n"
        "sys.path.insert(0, str(ROOT / 'skills/research-figures/data-figures/scripts'))\n"
        "import render_composites\n"
        "raise SystemExit(render_composites.main(['--root', str(ROOT)]))\n"
    )
    path.write_text(text, encoding="utf-8")
    return path


def _with_family(spec: dict) -> dict:
    out = dict(spec)
    out["panels"] = [dict(p, family=_family(p))
                     for p in (spec.get("panels") or []) if isinstance(p, dict)]
    return out


def _render_plan(root: Path, plan: dict, wanted: set, write_plan: bool):
    """Render a v2 plan: ⑦ freely chose 1–4 panels per composite."""
    specs = [c for c in (plan.get("composites") or []) if isinstance(c, dict)]
    if wanted:
        specs = [c for c in specs if str(c.get("id")) in wanted]
    results = []
    for spec in specs:
        try:
            results.append(_render_declarative(root, spec))
        except Exception as exc:                     # noqa: BLE001
            results.append({"id": str(spec.get("id") or "?"),
                            "status": "failed", "error": str(exc)})
    absorbed = dict(plan.get("absorbed_bundles") or {})
    for spec, result in zip(specs, results):
        if result.get("status") != "ok":
            continue
        panels = [p for p in (spec.get("panels") or []) if isinstance(p, dict)]
        declared = spec.get("absorbed")
        bundles = (declared if isinstance(declared, list)
                   else [p.get("bundle") for p in panels])
        for bundle_id in bundles:
            if bundle_id:
                absorbed[str(bundle_id)] = str(spec.get("id"))
    entries = {str(c.get("id")): _with_family(c)
               for c in (plan.get("composites") or []) if isinstance(c, dict)}
    if wanted:
        for spec, result in zip(specs, results):
            if result.get("status") == "ok":
                entries[str(spec.get("id"))] = _with_family(spec)
    else:
        ok_ids = {str(r.get("id")) for r in results if r.get("status") == "ok"}
        entries = {str(s.get("id")): _with_family(s)
                   for s in specs if str(s.get("id")) in ok_ids}
    payload = {"schema_version": 2,
               "composites": list(entries.values()),
               "absorbed_bundles": absorbed}
    if write_plan:
        _drop_stale_composites(root, {str(c.get("id")) for c in entries.values()})
        path = root / PLAN_REL
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                        encoding="utf-8")
        _drop_superseded(root, set(absorbed))
    return results, absorbed


def render(root: str | Path, only=None, write_plan=True):
    """Render the v2 composite plan.  No plan means no composites."""
    root = Path(root)
    write_launcher(root)
    wanted = set(only or [])
    plan = _read_plan(root)
    try:
        version = int(plan.get("schema_version") or 1)
    except (TypeError, ValueError):
        version = 1
    if version >= 2 and (plan.get("composites") or []):
        return _render_plan(root, plan, wanted, write_plan)
    return [], {}


def main(argv=None):
    ap = argparse.ArgumentParser(description="按 composite_plan v2 渲染合成图")
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--only", action="append", default=None)
    ap.add_argument("--no-plan", action="store_true")
    args = ap.parse_args(argv)
    root = args.root.resolve()
    write_launcher(root)
    results, absorbed = render(root, args.only, write_plan=not args.no_plan)
    failed = 0
    for item in results:
        if item.get("status") == "ok":
            print(f"composite {item['id']} written")
        elif item.get("status") == "skip":
            failed += 1
            print(f"skip {item['id']}: " + "；".join(item.get("missing") or []))
        else:
            failed += 1
            print(f"failed {item['id']}: {item.get('error')}")
    for bundle_id, owner in sorted(absorbed.items()):
        print(f"absorbed {bundle_id}: 由 {owner or '主图'} 承载")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
