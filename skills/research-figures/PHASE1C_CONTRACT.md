# Phase 1c contract: claim / figure_map / evidence

All files are JSON, UTF-8. `CLAIMS.json` uses `schema_version: 2`;
`figure_map.json` and `panel_plan.json` use `1`.

## reports/CLAIMS.json

```json
{
  "schema_version": 2,
  "claims": [
    {
      "claim_id": "Q1.1",
      "statement": "预热段温度由中心 28.0 °C 升到表面 36.8 °C，径向梯度随时间增大。",
      "claim_type": "trend",
      "evidence_shape": "series",
      "section": "Q1",
      "importance": "primary",
      "evidence_refs": ["figdata_q1.npz:T_C", "figdata_q1.npz:table1"],
      "falsifier": "若 1800 s 时表面温度不高于中心，则 claim 不成立。"
    }
  ]
}
```

Rules:
- `claim_type` ∈ `trend | spatial_structure | distribution_shift | contrast | ranking | composition | relationship | response_surface | threshold_event | sensitivity | convergence | mechanism`.
- `evidence_shape` is required; it must be one of `config/figure_contract.json`'s `evidence_shapes` (`grid | series | groups | distribution | paired | matrix | ranking | composition | response_surface | geometry | event`).
- `statement` must be a proposition with a subject + relation + evidence; reject pure visual descriptions (“场呈现出…”, “曲线很好看”).
- One `claim_id` = one independent proposition; do not join multiple claims with “；”.
- `evidence_refs` point to bundle/field or results; no empty list.

Optional local protocols are explicitly serialized by `studio.save_claims`:

- `event` separates event facts from evidence status; schema, units, window,
  references and compatibility are defined in `docs/EVENT_CONTRACT.md`.
- `evidence_sets` explicitly authorizes compatible grouped concatenation;
  separate evidence statistics are not independently maximized.
- `robustness` preauthorizes supporting scalar outputs from stage ⑥;
  `docs/ROBUSTNESS_SOURCES.md` defines execution, validation and frozen-source
  certification. A freeze hash alone does not certify a result.

## reports/figure_map.json

```json
{
  "schema_version": 1,
  "figures": [
    {
      "figure_id": "F1",
      "section": "Q1",
      "figure_level": "main",
      "primary_claim": "Q1.1",
      "supporting_claim_ids": ["Q1.2"],
      "width_mm": 160,
      "height_mm": 100,
      "absorbed_bundles": ["q1_field"],
      "panels": [
        {
          "panel_id": "a",
          "role": "hero",
          "claim_id": "Q1.1",
          "atlas": "D02",
          "fields": ["r_cm", "t", "T_C"],
          "why": "温度场是主证据；剖面只作支撑。"
        }
      ]
    }
  ]
}
```

Rules:
- Each figure has exactly one `primary_claim`; each claim must either be a figure's `primary_claim` or appear in some figure's `supporting_claim_ids`; every claim must be carried by at least one panel.
- `figure_level` ∈ `main | support`.
- `role` ∈ `hero | comparison | distribution | diagnostic | mechanism | robustness | support`.
- A main figure has exactly one `hero`; support figures may have zero.
- No two panels in the whole paper have the same `(claim_id, atlas, fields)` evidence key.
- `absorbed_bundles` means the figure carries all panels of those bundles; do not absorb a bundle unless every claim in it is covered.
- `why` is required for every panel; it says why this encoding supports this claim.
- Literal roles come from the template's `field_roles`, not from the producer's
  `literal_kind` alone. Use `label` for display labels, `constant` for given
  geometry/thresholds, and `empirical` for computed values, intervals and bounds.
  Empirical fields reject untyped literals and raw numeric arrays.
- A typed numeric literal includes `unit` and `source` or `derived_from`:
  `{bundle, field}`, `{artifact, pointer}` to a JSON `{value, unit}` record,
  or `{artifact, field}` for NPZ. Given constants may cite `{file, quote}` under
  `request/`. Values, shape and independently stored units must match; changing
  the kind to `constant` cannot exempt an empirical field.
- Existing label, geometry and threshold literals remain parseable. This does
  not certify an unreferenced threshold's provenance. Derived literals use the
  existing `derived_manifest` and checker; use direct field binding when the
  transform's output unit cannot be established.
- optional `layout_priority`: lower numbers get the larger starter slot; without it,
  `build_panel_plan.py` uses role and atlas weight (hero or a medium/heavy mechanism
  anchor gets the large slot).

### Panel headings

Single-axes panels rendered by `director.render_panels` may use
`options.panel_title` for a one-line heading anchored to the planned
`rect_mm` top. Reserve margin above the rectangle and use equal slot tops
to align sibling headings. Figure-only and subfigure templates use their
own heading controls.

### Figure explanation

`figures[].explanation` is optional. When present it is an object with local
`schema_version: 1`; null, unknown versions and unknown fields are errors.
`check_figure_map` validates it and `build_specs` preserves it in the figure spec.

```json
{
  "schema_version": 1,
  "goal": "Explain the boundary and its location",
  "source_anchors": [{"file": "reports/ANALYSIS_MODELING_REPORT.md", "quote": "model source text"}],
  "scale_kind": "schematic",
  "views": [{"id": "section", "purpose": "Locate the boundary", "panel_ids": ["a"]}],
  "requirements": [{"id": "boundary", "statement": "The boundary is visible",
    "realized_by": [{"panel_id": "a", "object_ids": ["surface"]}]}]
}
```

`goal`, view purposes and requirement statements are nonempty strings. View and
requirement ids are unique. Panel references resolve within the figure; object
ids refer to Scene ids or stable component handles. `scale_kind` is
`proportional | schematic | detail | subsampled`. Anchors use literal `{file,
quote}` references under `request/`, or the confirmed model / implementation
contract in `reports/`. Every replacement drawing keeps the same requirements
or explicitly revises the plan and its model justification.

The director gate compares these references with actual `meta.render_facts`.
No meta v2, stale artifacts or missing objects cannot certify coverage. The
check proves rendered object coverage, not physical correctness or aesthetic
quality; stage ⑧ reviews those against the model and actual image.

### Composition plans

Compose drafts may carry a root `derivation_plan` with local schema 1:
`inputs` maps source paths to hashes; `steps` is a dependency-ordered list of
`{name, op, source, params, dependencies}`; `code_fingerprint` identifies the
operators and `plan_key` protects request consistency. The draft is not an
empirical source certificate. Compose plans without writing derived NPZ files;
`--execute-plan` validates dependencies before materializing selected steps.

### Rendering facts and polish

Meta v2 protects the figure identity, actual size, schema version and
`render_facts` from caller overrides. `render_facts` has local schema 1,
actual object ids/panels/bounds/visibility/font sizes, bound label records,
and hashes of exported assets. Independent Scene and physical3d exports use
the same facts writer; solid3d's existing scene records remain the source for
its geometric details. Fixed-canvas facts cannot certify cropped previews.

Geometry/mechanism object labels may use `label_kind` plus `source_anchor`
for necessary short mathematical annotations. Allowed kinds are
`coordinate | dimension | boundary | local_relation`; this does not exempt
roadmap vertices, ordinary data labels or unrelated drawio text. Existing
ASCII-equals rules remain the default outside that object-bound scope.

`reports/FIGURE_POLISH_QUEUE.json` uses local schema 1, producer
`8Figure-gate`, and a `figures` object mapping ids to requests. Each request
has unique `id`, `category: diagram`, `severity: soft|info` and nonempty
`evidence/fix/recheck`. `python -m lib.visualization.polish_queue --root .`
validates structure and references; it does not execute requests or schedule
stage ⑦. Invalid queue status does not change G13's gate policy.

## reports/panel_plan.json

`schema_version: 1`.  One entry per figure/panel from `figure_map.json`:

```json
{
  "figure_id": "F1",
  "figure_level": "main",
  "width_mm": 160,
  "height_mm": 100,
  "layout_signature": "7.0,7.0,60.0,86.0|...",
  "layout_exception": "",
  "panels": [
    {
      "panel_id": "a",
      "role": "hero",
      "claim_id": "Q1.1",
      "atlas": "D02",
      "fields": ["r_cm", "t", "T_C"],
      "encoding": "atlas:D02",
      "evidence_refs": ["figdata_q1.npz:T_C"],
      "annotations": [],
      "rect_mm": [7.0, 7.0, 60.0, 86.0],
      "why": "温度场是主证据。"
    }
  ]
}
```

Rules:
- panel_id/role/claim_id/atlas/fields must match `figure_map.json`;
- `rect_mm` must lie inside `width_mm × height_mm`;
- two `figure_level=main` figures may not share the same `layout_signature`
  unless `layout_exception` explains it;
- panel rectangles come from `director/build_panel_plan.py`; ⑦ may edit them.

## reports/VISUAL_REVIEW.md

One `## <figure_id>` section per figure.  Each section says the claim, panel
roles, encoding/color choice, and (when the family or layout repeats)
`why_repeated` / `layout_exception`.  `_待填_` / TODO placeholders are a hard
failure.  Claim-first workspaces also need a `## 家族覆盖` table with one row
per atlas family (line/distribution/category/matrix/field3d/circular/mechanism)
and a filled use/not-use reason; missing rows and placeholders are hard failures.

When the workspace has scene-bearing panels (`custom:scene` or a synth IR with
`kind="scene"`), the builder also writes a generated `## 设计检查` table:
one row per static audit issue (`figure_id | panel_id | atlas | severity |
code | detail`), with widths taken from `panel_plan.json` `rect_mm[2]`.  Do
not hand-edit that table; rerun `build_visual_review.py --force` after editing
a scene or a panel rectangle.  Missing rows are hard failures; extra rows are
advisories.  A soft issue is listed but does not fail the gate — hard issues
already block rendering.

## Checkers

- `director/check_claim_quality.py`
- `director/check_figure_map.py`
- `director/check_panel_roles.py`
- `director/check_evidence_registry.py`
- `director/check_panel_plan.py`
- `director/check_visual_review.py`
- `director/check_visual_repetition.py`（soft；只出 advisories）

All return `{"issues": [...], "advisories": [...], "counts": {...}}`; exit 1 if issues.
No fixed visual-family quotas. Repetition is reported as counts/advisories, not a hard fail.
