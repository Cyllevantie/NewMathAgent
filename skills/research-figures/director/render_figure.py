# -*- coding: utf-8 -*-
"""Single-figure design lock, layout telemetry, and independent registration."""
from __future__ import annotations

import argparse
import concurrent.futures
import copy
import json
import math
import os
import re
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

RESEARCH = Path(__file__).resolve().parents[1]
PROJECT = RESEARCH.parents[1]
FIGURE_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")


def design_rel(figure_id: str) -> str:
    return f"figures/design/{figure_id}.json"


def layout_rel(figure_id: str) -> str:
    return f"reports/FIGURE_LAYOUT_{figure_id}.json"


def _read_json(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"{path.name}: 顶层必须是 JSON object")
    return data


def _fixed(root: Path, rel: str) -> Path:
    base = Path(root).resolve()
    target = (base / rel).resolve()
    if not target.is_relative_to(base):
        raise ValueError(f"路径越界：{rel}")
    return target


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        tmp.write_bytes(data)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def _validate_figure_id(figure_id: str) -> str:
    fid = str(figure_id or "")
    if not FIGURE_ID_RE.fullmatch(fid):
        raise ValueError("图 ID 只能包含字母、数字、下划线和连字符")
    return fid


def build_figure_design(root: Path, figure_id: str, *,
                        map_path: Path | None = None,
                        plan_path: Path | None = None) -> dict:
    """Snapshot one figure's figure_map + panel_plan entry into a lockable dict."""
    fid = _validate_figure_id(figure_id)
    root = Path(root).resolve()
    fmap = _read_json(map_path if map_path is not None else _fixed(root, "reports/figure_map.json"))
    pplan = _read_json(plan_path if plan_path is not None else _fixed(root, "reports/panel_plan.json"))
    raw = next((copy.deepcopy(row) for row in (fmap.get("figures") or [])
                if isinstance(row, dict) and row.get("figure_id") == fid), None)
    if raw is None:
        raise ValueError(f"figure_map 缺少 {fid}")
    plan = next((copy.deepcopy(row) for row in (pplan.get("figures") or [])
                 if isinstance(row, dict) and row.get("figure_id") == fid), None)
    if plan is None:
        raise ValueError(f"{fid} 缺少面板计划，先重跑 panel_plan")
    raw_by_id = {
        str(panel.get("panel_id")): panel
        for panel in (raw.get("panels") or [])
        if isinstance(panel, dict) and panel.get("panel_id") is not None
    }
    width_mm = float(plan.get("width_mm") or 0.0)
    height_mm = float(plan.get("height_mm") or 0.0)
    for panel in plan.get("panels") or []:
        if not isinstance(panel, dict):
            continue
        raw_panel = raw_by_id.get(str(panel.get("panel_id") or "")) or {}
        override = raw_panel.get("panel_rect_mm") or raw_panel.get("trial_rect_mm")
        if override is not None:
            if not isinstance(override, (list, tuple)) or len(override) != 4:
                raise ValueError(f"{fid}/{panel.get('panel_id')}: rect_mm 必须是 4 元数值列表")
            vals = [float(v) for v in override]
            if any(not math.isfinite(v) for v in vals):
                raise ValueError(f"{fid}/{panel.get('panel_id')}: rect_mm 含非有限数值")
            x, y, w, h = vals
            if not (0 <= x < x + w <= width_mm + 1e-9 and 0 <= y < y + h <= height_mm + 1e-9):
                raise ValueError(f"{fid} 的面板位置超出画布")
            panel["rect_mm"] = [x, y, w, h]
    return {"schema_version": 1, "figure_id": fid, "figure": raw, "plan": plan}


def write_figure_designs(root: Path, *, figure_ids: Sequence[str] | None = None,
                         map_path: Path | None = None,
                         plan_path: Path | None = None) -> list[Path]:
    """Write figures/design/<fid>.json byte-preservingly when unchanged."""
    root = Path(root).resolve()
    mpath = map_path if map_path is not None else _fixed(root, "reports/figure_map.json")
    ppath = plan_path if plan_path is not None else _fixed(root, "reports/panel_plan.json")
    if figure_ids is None:
        fmap = _read_json(mpath)
        targets = [
            str(row["figure_id"])
            for row in (fmap.get("figures") or [])
            if isinstance(row, dict) and row.get("figure_id")
        ]
    else:
        targets = [_validate_figure_id(fid) for fid in figure_ids]
    written: list[Path] = []
    for fid in targets:
        design = build_figure_design(root, fid, map_path=mpath, plan_path=ppath)
        path = _fixed(root, design_rel(fid))
        data = (json.dumps(design, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
        if not path.is_file() or path.read_bytes() != data:
            _atomic_write_bytes(path, data)
        written.append(path)
    return written


def stale_figure_designs(root: Path, *, map_path: Path | None = None,
                         plan_path: Path | None = None) -> list[str]:
    """Return sorted figure_ids whose figures/design/<fid>.json mismatches current map/plan."""
    root = Path(root).resolve()
    design_dir = root / "figures" / "design"
    if not design_dir.is_dir():
        return []
    files = sorted(design_dir.glob("*.json"))
    if not files:
        return []
    mpath = map_path if map_path is not None else _fixed(root, "reports/figure_map.json")
    ppath = plan_path if plan_path is not None else _fixed(root, "reports/panel_plan.json")
    stale: list[str] = []
    for path in files:
        fid = path.stem
        try:
            stored = _read_json(path)
            current = build_figure_design(root, fid, map_path=mpath, plan_path=ppath)
        except (OSError, ValueError, KeyError, TypeError):
            stale.append(fid)
            continue
        if stored.get("figure") != current["figure"] or stored.get("plan") != current["plan"]:
            stale.append(fid)
    return sorted(stale)


def measure_layout_text(fig, *, limit: int = 80) -> list[dict]:
    """Measure visible Matplotlib Text extents as canvas-percentage boxes."""
    from matplotlib.text import Text

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    canvas = fig.bbox
    w = float(canvas.width) or 1.0
    h = float(canvas.height) or 1.0
    hidden_ticks: set[int] = set()
    for ax in fig.axes:
        for axis in (ax.xaxis, ax.yaxis):
            low, high = sorted(axis.get_view_interval())
            for tick in axis.get_major_ticks() + axis.get_minor_ticks():
                if not low <= tick.get_loc() <= high:
                    hidden_ticks.update((id(tick.label1), id(tick.label2)))
    rows: list[dict] = []
    for item in fig.findobj(Text):
        if id(item) in hidden_ticks or not item.get_visible() or not item.get_text().strip():
            continue
        box = item.get_window_extent(renderer)
        if not (box.width and box.height):
            continue
        x0, y0, x1, y1 = (float(v) for v in box.extents)
        rows.append({
            "text": item.get_text(),
            "pt": round(float(item.get_fontsize()), 2),
            "rect_pct": [
                round(100.0 * x0 / w, 1),
                round(100.0 * y0 / h, 1),
                round(100.0 * x1 / w, 1),
                round(100.0 * y1 / h, 1),
            ],
            "outside": bool(x0 < -1.0 or y0 < -1.0 or x1 > w + 1.0 or y1 > h + 1.0),
        })
        if len(rows) >= limit:
            break
    return rows


def plot(root: str | Path, figure_id: str, *, final: bool = False, caption: str = "",
         script: str = "figures/make_figures.py", sync_design: bool = True,
         project_root: str | Path | None = None, allow_duplicate: bool = False) -> dict:
    """Preview or independently register a single director figure."""
    fid = _validate_figure_id(figure_id)
    root_path = Path(root).resolve()
    templates = Path(project_root or PROJECT).resolve()
    for path in (RESEARCH, RESEARCH / "atlas", templates, RESEARCH / "data-figures" / "scripts"):
        s = str(path)
        if s not in sys.path:
            sys.path.insert(0, s)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from atlas_runtime import studio
    from director.bind_panel import bind_bundle_panel, load_bundle
    from director.render_panels import render_bound
    from resolve_context import paper_width_issue, saved_context

    if sync_design:
        write_figure_designs(root_path, figure_ids=[fid])

    design_file = design_rel(fid)
    design_path = _fixed(root_path, design_file)
    if not design_path.is_file():
        raise ValueError(f"{fid} 缺少设计锁 {design_file}，先运行 --write-designs")
    design = _read_json(design_path)
    current = build_figure_design(root_path, fid)
    if design.get("figure") != current["figure"] or design.get("plan") != current["plan"]:
        raise ValueError(f"{fid} 的图稿或布置已改变，先重跑 plan")
    raw, plan = design["figure"], design["plan"]

    spec_file = f"figures/spec/{fid}.json"
    spec = _read_json(_fixed(root_path, spec_file))
    if spec.get("figure_id") != fid:
        raise ValueError(f"{spec_file} 的 figure_id 与 {fid} 不一致")

    width = float(plan.get("width_mm") or 160.0)
    height = float(plan.get("height_mm") or 100.0)
    context_doc = saved_context(root_path)
    if context_doc:
        issue = paper_width_issue(context_doc, width, "panel_plan.width_mm")
        if issue:
            raise ValueError(issue)

    claims_path = _fixed(root_path, "reports/CLAIMS.json")
    primary_id = str(raw.get("primary_claim") or "")
    claim = str(spec.get("claim") or primary_id or fid)
    if claims_path.is_file() and primary_id:
        claims_doc = _read_json(claims_path)
        for item in claims_doc.get("claims") or []:
            if isinstance(item, dict) and item.get("claim_id") == primary_id:
                if str(item.get("statement") or "").strip():
                    claim = str(item["statement"]).strip()
                break

    plan_by_id = {p["panel_id"]: p for p in plan.get("panels") or [] if isinstance(p, dict)}
    raw_by_id = {p["panel_id"]: p for p in raw.get("panels") or [] if isinstance(p, dict)}

    ctx = studio.context(root_path)
    bundles: dict[str, dict] = {}
    panels: list[dict] = []
    source_data: dict = {}
    used_bundles: set[str] = set()
    warnings: list[str] = []

    for item in spec.get("panels") or []:
        if not isinstance(item, dict):
            continue
        pid = str(item.get("panel_id") or "")
        rec = plan_by_id.get(pid)
        raw_panel = raw_by_id.get(pid)
        if not rec or not raw_panel or rec.get("atlas") != item.get("atlas") or raw_panel.get("atlas") != item.get("atlas"):
            raise ValueError("spec 与图稿不一致，先重跑 plan")
        bound = {**item, "rect_mm": rec["rect_mm"]}
        bundle_name = str(item.get("bundle") or raw_panel.get("bundle") or "")
        if bundle_name:
            used_bundles.add(bundle_name)
            if bundle_name not in bundles:
                bundles[bundle_name] = load_bundle(root_path, bundle_name)
            bundle = bundles[bundle_name]
            if "data" not in bound:
                bound = bind_bundle_panel(
                    bound, studio._translate_bundle(bundle, ctx),
                    root=root_path, project_root=templates,
                )
            panel_fields = list(item.get("fields") or raw_panel.get("fields") or list(bundle))
            source_data.update(studio._panel_source_data({"id": pid, "fields": panel_fields}, bundle) or {})
        panels.append(bound)

    sources = [spec_file, design_file]
    for b in sorted(used_bundles):
        for rel in (f"figures/data/{b}.npz", f"figures/{b}.lock.json"):
            if (root_path / rel).is_file():
                sources.append(rel)
    if (root_path / "figures/DATA_MANIFEST.json").is_file():
        sources.append("figures/DATA_MANIFEST.json")
    sources = list(dict.fromkeys(sources))

    display = f"figures/{fid}.png" if final else f"tmp/figures/{fid}/preview.png"
    with studio.style(ctx, width_mm=width) as settings:
        fig = studio.canvas(ctx, width_mm=width, height_mm=height, constrained=False)
        try:
            render_bound(
                fig, panels, root=root_path, project_root=templates, ctx=ctx,
                width_mm=width, height_mm=height, outside_warnings=warnings,
            )
            layout_text = measure_layout_text(fig)
            if final:
                if not str(caption or "").strip():
                    raise ValueError("提交图需填写图注")
                studio.save_figure(
                    fig, root_path, fid, ctx,
                    {**settings, "width_mm": width, "height_mm": height},
                    sources=sources, script=script, claim=claim, caption=caption,
                    source_data=source_data,
                    meta={"intervals": [], "exclusions": [], "outside_warnings": warnings},
                    allow_duplicate=allow_duplicate,
                )
            else:
                out = _fixed(root_path, display)
                out.parent.mkdir(parents=True, exist_ok=True)
                fig.savefig(out, dpi=110)
        finally:
            plt.close(fig)

    result = {
        "schema_version": 1,
        "ok": True,
        "figure_id": fid,
        "image": display,
        "design": design_file,
        "warnings": warnings,
        "registered": bool(final),
        "width_mm": width,
        "height_mm": height,
        "outside_text_count": sum(1 for row in layout_text if row["outside"]),
        "layout_text": layout_text,
    }
    if final:
        _atomic_write_bytes(
            _fixed(root_path, layout_rel(fid)),
            (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
        )
    return result


def _plot_worker(task: dict) -> dict:
    """Render one figure card in a worker process/thread and isolate failures."""
    t0 = time.monotonic()
    fid = str(task.get("figure_id") or "")
    root = str(task.get("root") or "")
    try:
        res = plot(
            root,
            fid,
            final=bool(task.get("final", False)),
            caption=str(task.get("caption") or ""),
            script=str(task.get("script") or "figures/make_figures.py"),
            sync_design=False,
            project_root=task.get("project_root"),
            allow_duplicate=bool(task.get("allow_duplicate", False)),
        )
        packet_path = ""
        if task.get("review_packet"):
            templates = Path(task.get("project_root") or PROJECT).resolve()
            if str(templates) not in sys.path:
                sys.path.insert(0, str(templates))
            from lib.visualization.review_packet import build_review_packet
            rel_pkt = f"reports/FIGURE_REVIEW_PACKET_{fid}.json"
            build_review_packet(root, figure_ids=[fid], write_path=rel_pkt)
            packet_path = rel_pkt
        return {
            "figure_id": fid,
            "status": "done",
            "elapsed_s": round(time.monotonic() - t0, 3),
            "image": str(res.get("image") or ""),
            "design": str(res.get("design") or ""),
            "registered": bool(res.get("registered", False)),
            "warnings": list(res.get("warnings") or []),
            "outside_text_count": int(res.get("outside_text_count", 0)),
            "review_packet": packet_path,
            "error": "",
        }
    except Exception as exc:
        return {
            "figure_id": fid,
            "status": "blocked",
            "elapsed_s": round(time.monotonic() - t0, 3),
            "image": "",
            "design": design_rel(fid) if fid else "",
            "registered": False,
            "warnings": [],
            "outside_text_count": 0,
            "review_packet": "",
            "error": f"{type(exc).__name__}: {exc}",
        }


def render_batch(root: str | Path, *, figure_ids: Sequence[str] | None = None,
                 final: bool = False, captions: dict[str, str] | None = None,
                 script: str = "figures/make_figures.py",
                 workers: int | None = None, sync_design: bool = True,
                 project_root: str | Path | None = None,
                 allow_duplicate: bool = False,
                 review_packet: bool = False) -> dict:
    """Render multiple independent figures in parallel and write reports/FIGURE_BOARD.json."""
    root_path = Path(root).resolve()
    if figure_ids is None:
        fmap = _read_json(_fixed(root_path, "reports/figure_map.json"))
        targets = [
            _validate_figure_id(str(row["figure_id"]))
            for row in (fmap.get("figures") or [])
            if isinstance(row, dict) and row.get("figure_id")
        ]
    else:
        targets = [_validate_figure_id(fid) for fid in figure_ids]
    targets = list(dict.fromkeys(targets))

    cap_map = dict(captions or {})
    cards_by_id: dict[str, dict] = {}
    tasks: list[dict] = []

    for fid in targets:
        if sync_design:
            try:
                write_figure_designs(root_path, figure_ids=[fid])
            except Exception as exc:
                cards_by_id[fid] = {
                    "figure_id": fid,
                    "status": "blocked",
                    "elapsed_s": 0.0,
                    "image": "",
                    "design": design_rel(fid),
                    "registered": False,
                    "warnings": [],
                    "outside_text_count": 0,
                    "review_packet": "",
                    "error": f"{type(exc).__name__}: {exc}",
                }
                continue
        tasks.append({
            "root": str(root_path),
            "figure_id": fid,
            "final": bool(final),
            "caption": str(cap_map.get(fid) or ""),
            "script": script,
            "project_root": str(Path(project_root or PROJECT).resolve()),
            "allow_duplicate": bool(allow_duplicate),
            "review_packet": bool(review_packet),
        })

    if workers is None:
        workers = min(4, os.cpu_count() or 2)
    effective_workers = min(max(1, int(workers)), max(1, len(tasks)))

    if effective_workers > 1 and len(tasks) > 1:
        with concurrent.futures.ProcessPoolExecutor(max_workers=effective_workers) as pool:
            for card in pool.map(_plot_worker, tasks):
                cards_by_id[card["figure_id"]] = card
    else:
        for task in tasks:
            card = _plot_worker(task)
            cards_by_id[card["figure_id"]] = card

    cards = [cards_by_id[fid] for fid in targets]
    n_done = sum(1 for c in cards if c.get("status") == "done")
    n_blocked = len(cards) - n_done
    board = {
        "schema_version": 1,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "mode": "final" if final else "preview",
        "workers": effective_workers,
        "counts": {"done": n_done, "blocked": n_blocked, "total": len(cards)},
        "ok": n_blocked == 0,
        "cards": cards,
    }
    _atomic_write_bytes(
        _fixed(root_path, "reports/FIGURE_BOARD.json"),
        (json.dumps(board, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
    )
    return board


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--write-designs", action="store_true")
    parser.add_argument("--figure", help="单个 figure_id")
    parser.add_argument("--all", action="store_true", help="批量渲染 figure_map 中全部图")
    parser.add_argument("--figures", default="", help="逗号分隔的多个 figure_id")
    parser.add_argument("--workers", type=int, default=None, help="并发进程数（默认 min(4, cpu)）")
    parser.add_argument("--captions", type=Path, default=None, help="JSON 文件：{figure_id: caption}")
    parser.add_argument("--review-packet", action="store_true", help="批量模式下顺带生成审图证据包")
    parser.add_argument("--final", action="store_true")
    parser.add_argument("--caption", default="")
    parser.add_argument("--script", default="figures/make_figures.py")
    parser.add_argument("--no-sync-design", action="store_true")
    parser.add_argument("--allow-duplicate", action="store_true")
    args = parser.parse_args(argv)
    if args.write_designs:
        paths = write_figure_designs(args.root)
        print(json.dumps({"ok": True, "designs": [str(p) for p in paths]}, ensure_ascii=False))
        return 0
    if args.all or args.figures:
        ids = None if args.all else [s.strip() for s in args.figures.split(",") if s.strip()]
        cap_map = {}
        if args.captions is not None:
            cap_map = _read_json(args.captions)
        board = render_batch(
            args.root,
            figure_ids=ids,
            final=args.final,
            captions=cap_map,
            script=args.script,
            workers=args.workers,
            sync_design=not args.no_sync_design,
            allow_duplicate=args.allow_duplicate,
            review_packet=args.review_packet,
        )
        print(json.dumps(board, ensure_ascii=False, indent=2))
        return 0 if board.get("ok") else 1
    if not args.figure:
        parser.error("需要 --figure、--figures、--all 或 --write-designs")
    res = plot(
        args.root, args.figure, final=args.final, caption=args.caption,
        script=args.script, sync_design=not args.no_sync_design,
        allow_duplicate=args.allow_duplicate,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
