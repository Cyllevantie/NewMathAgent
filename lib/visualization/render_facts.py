"""Collect rendered geometry objects and bind scientific labels to their sources."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

LABEL_KINDS = {"coordinate", "dimension", "boundary", "local_relation"}


def anchor_valid(root, anchor):
    """Check a literal quote in a model, implementation contract or problem source."""
    if root is None or not isinstance(anchor, dict):
        return False
    base = Path(root).resolve()
    name, quote = anchor.get("file"), anchor.get("quote")
    if not isinstance(name, str) or not isinstance(quote, str) or not quote.strip():
        return False
    path = (base / name).resolve()
    allowed = (path.is_relative_to(base / "request") or path in {
        base / "reports/ANALYSIS_MODELING_REPORT.md",
        base / "reports/IMPLEMENTATION_CONTRACT.json",
    })
    if not path.is_relative_to(base) or not allowed or not path.is_file():
        return False
    try:
        return quote in path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError):
        return False


def annotation_valid(root, annotation, *, text=None):
    """Allow a short mathematical label only on a bound geometry object."""
    if not isinstance(annotation, dict):
        return False
    label = str(annotation.get("text") or "")
    return bool(isinstance(annotation.get("figure_kind"), str)
                and annotation["figure_kind"] in {"geometry", "mechanism"}
                and isinstance(annotation.get("label_kind"), str)
                and annotation["label_kind"] in LABEL_KINDS
                and isinstance(annotation.get("object_id"), str)
                and annotation["object_id"].strip()
                and label.strip() and len(label) <= 100 and "\n" not in label
                and (text is None or str(text) == label)
                and anchor_valid(root, annotation.get("source_anchor")))


def _registry(fig):
    result = getattr(fig, "_fma_render_objects", None)
    if result is None:
        result = []
        fig._fma_render_objects = result
    return result


def record_object(ax, object_id, artists, *, kind="geometry", label=None):
    """Register actual artists from a component; declarations alone add no facts."""
    artists = [item for item in artists if item is not None
               and item.get_figure() is ax.get_figure()]
    if not artists or not str(object_id or "").strip():
        return
    host = ax.get_figure()
    panel_id = str(getattr(ax, "_fma_panel_id", "") or getattr(host, "_fma_panel_id", "") or "a")
    record = {"object_id": str(object_id), "panel_id": panel_id,
              "figure_kind": kind, "artists": artists}
    _registry(ax.get_figure()).append(record)
    if isinstance(label, dict):
        wanted = str(label.get("text") or label.get("label") or "")
        for artist in artists:
            if not hasattr(artist, "get_text") or artist.get_text() != wanted:
                continue
            artist._fma_annotation = {
                "object_id": str(object_id), "panel_id": panel_id,
                "figure_kind": kind, "text": wanted,
                "label_kind": label.get("label_kind"),
                "source_anchor": label.get("source_anchor"),
            }


def drawing_items(ax, items, *, kind="geometry"):
    """Collect newly drawn artists for each named scene item."""
    for item in items:
        before = {id(artist) for artist in ax.get_children()}
        yield item
        if isinstance(item, dict):
            artists = [artist for artist in ax.get_children() if id(artist) not in before]
            record_object(ax, item.get("_object_id") or item.get("id"), artists,
                          kind=kind, label=item)


def scene_items(objects, spec):
    """Carry object identity and label metadata through scene compilation."""
    for ident, obj in objects.items():
        sizes = {key: len(value) for key, value in spec.items() if isinstance(value, list)}
        yield ident, obj
        for key, size in sizes.items():
            for item in spec[key][size:]:
                if not isinstance(item, dict):
                    continue
                item.setdefault("_object_id", str(ident))
                for name in ("label_kind", "source_anchor"):
                    if name in obj:
                        item[name] = obj[name]


def text_annotation(artist, root):
    """Return a validated annotation attached by an actual drawing component."""
    annotation = getattr(artist, "_fma_annotation", None)
    if annotation_valid(root, annotation, text=artist.get_text()):
        return annotation
    return None


def _bbox(artist, renderer):
    try:
        box = artist.get_window_extent(renderer)
        values = list(box.extents)
        if all(math.isfinite(float(v)) for v in values) and box.width + box.height > 0:
            return box
        ax = getattr(artist, "axes", None)
        if ax is not None and hasattr(artist, "get_datalim"):
            box = artist.get_datalim(ax.transData).transformed(ax.transData)
            if all(math.isfinite(float(v)) for v in box.extents):
                return box
    except (AttributeError, TypeError, ValueError):
        pass
    return None


def _visible(artist):
    """Reject hidden artists and fully transparent shape colours."""
    import numpy as np
    from matplotlib.colors import to_rgba
    from matplotlib.lines import Line2D
    alpha = artist.get_alpha()
    if not artist.get_visible() or (alpha is not None and np.all(np.asarray(alpha) == 0)):
        return False
    if isinstance(artist, Line2D):
        line = (artist.get_linestyle() not in {None, "None", "", "none"}
                and artist.get_linewidth() > 0 and to_rgba(artist.get_color())[3] > 0)
        marker = artist.get_marker()
        marked = marker not in {None, "None", "", "none", " "} and artist.get_markersize() > 0
        if marked:
            colours = [artist.get_markerfacecolor(), artist.get_markeredgecolor()]
            marked = any(to_rgba(artist.get_color() if c == "auto" else c)[3] > 0 for c in colours)
        return bool(line or marked)
    colours = []
    colour = getattr(artist, "get_color", None)
    if colour is not None:
        try:
            colours.append(to_rgba(colour())[3])
        except (TypeError, ValueError):
            pass
    for name in ("get_facecolor", "get_edgecolor"):
        getter = getattr(artist, name, None)
        if getter is not None:
            values = np.asarray(getter())
            if values.size and values.shape[-1] == 4:
                colours.extend(values.reshape(-1, 4)[:, 3].tolist())
    return not colours or any(alpha > 0 for alpha in colours)


def _clip_box(artist, canvas):
    """Use the actual rectangular clipping box, not just the figure canvas."""
    from matplotlib.transforms import Bbox
    if not artist.get_clip_on():
        return canvas
    clip = artist.get_clip_box()
    if clip is None and getattr(artist, "axes", None) is not None:
        clip = artist.axes.bbox
    return Bbox.intersection(canvas, clip) if clip is not None else canvas


def collect(fig, root=None):
    """Measure actual geometry artists in PDF points after drawing the canvas."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    factor = 72.0 / fig.dpi
    canvas = fig.bbox
    records, labels = [], []
    hosts = [fig]
    for host in hosts:
        hosts.extend(getattr(host, "subfigs", []))
    records_in = [r for host in hosts for r in _registry(host)]
    active = {id(artist) for host in hosts if host.get_visible() for artist in host.findobj()}
    for record in records_in:
        boxes, sizes = [], []
        visible = False
        clipped_parts = False
        for artist in record["artists"]:
            if id(artist) not in active:
                continue
            ax = artist.axes
            if ax is not None and not ax.get_visible():
                continue
            drawn = _visible(artist)
            box = _bbox(artist, renderer) if drawn else None
            if box is None:
                continue
            bounds = [float(box.x0 * factor), float((canvas.height - box.y1) * factor),
                      float(box.x1 * factor), float((canvas.height - box.y0) * factor)]
            boxes.append(bounds)
            clip = _clip_box(artist, canvas)
            in_canvas = bool(clip is not None and box.x1 >= clip.x0 and box.x0 <= clip.x1
                             and box.y1 >= clip.y0 and box.y0 <= clip.y1)
            clipped_parts = clipped_parts or bool(clip is None or box.x0 < clip.x0 - 1
                                                 or box.y0 < clip.y0 - 1 or box.x1 > clip.x1 + 1
                                                 or box.y1 > clip.y1 + 1)
            visible = visible or in_canvas
            if hasattr(artist, "get_text") and artist.get_text().strip():
                sizes.append(float(artist.get_fontsize()))
                annotation = text_annotation(artist, root)
                if annotation:
                    labels.append({**annotation, "bbox_pt": bounds,
                                   "font_pt": float(artist.get_fontsize()),
                                   "visible": bool(in_canvas)})
        bbox = ([min(b[0] for b in boxes), min(b[1] for b in boxes),
                 max(b[2] for b in boxes), max(b[3] for b in boxes)] if boxes else None)
        clipped = clipped_parts or bool(bbox and (bbox[0] < -1 or bbox[1] < -1
                               or bbox[2] > canvas.width * factor + 1
                               or bbox[3] > canvas.height * factor + 1))
        records.append({k: record[k] for k in ("object_id", "panel_id", "figure_kind")}
                       | {"bbox_pt": bbox, "visible": bool(visible), "clipped": clipped,
                          "min_font_pt": min(sizes) if sizes else None})
    return {"schema_version": 1, "objects": records, "labels": labels}


def write_meta(fig, stem, *, root=None, metadata=None):
    """Write protected rendering facts for an independent geometry export."""
    stem = Path(stem)
    artifacts = [p for p in (stem.with_suffix(".pdf"), stem.with_suffix(".png"),
                             stem.with_suffix(".svg")) if p.is_file()]
    payload = dict(metadata or {})
    payload.update({"schema_version": 2, "figure_id": stem.name,
                    "width_mm": float(fig.get_figwidth() * 25.4),
                    "height_mm": float(fig.get_figheight() * 25.4),
                    "render_facts": collect(fig, root)})
    payload["render_facts"]["artifacts"] = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in artifacts}
    path = stem.with_suffix(".meta.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return payload


def pdf_annotation(root, pdf, text, bbox):
    """Match a PDF span to a protected label record at its rendered location."""
    if len(bbox) != 4:
        return None
    pdf = Path(pdf)
    try:
        meta = json.loads(pdf.with_suffix(".meta.json").read_text(encoding="utf-8"))
        if not isinstance(meta, dict):
            return None
        facts = meta.get("render_facts") or {}
        if not isinstance(facts, dict):
            return None
        digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
        if meta.get("schema_version") != 2 or facts.get("artifacts", {}).get(pdf.name) != digest:
            return None
        for label in facts.get("labels") or []:
            box = label.get("bbox_pt") or []
            if len(box) != 4 or not label.get("visible") or not annotation_valid(root, label):
                continue
            # PDF font ascenders extend beyond matplotlib's text ink box.
            vertical = max(2.0, float(label.get("font_pt") or 0) * 0.65)
            if (float(bbox[0]) >= box[0] - 2 and float(bbox[2]) <= box[2] + 2
                    and float(bbox[1]) >= box[1] - vertical
                    and float(bbox[3]) <= box[3] + vertical):
                if str(text).strip() in str(label["text"]):
                    return {**label, "text": text}
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return None
    return None
