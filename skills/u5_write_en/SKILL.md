# U5 English Paper Writing, Review, and Delivery

Write directly in English from verified equations, frozen numbers and figures for MCM/ICM or APMCM, then pass two-wave review and deliver through the active template.

> FOCUS_PATCH_SCOPE: when injected, edit only allowlisted `.tex` paths and recompile affected documents.
> Never modify locked upstream artifacts or alter frozen equations/data/numbers; upstream changes need a focus patch.
> After local rewrites, recheck summary/conclusion numbers and cross-references against frozen sources.

## 阶段边界

- Own: English `paper/**`, `paper/outline.json` (MCM required), citations, Wave 1/2 repair, XeLaTeX layout, and `产物/` packaging.
- Do not: invent theorems/citations, change frozen numbers, edit `figures/**` (U4-owned), or apply MCM-only rules to APMCM unless enabled.
- Authority: COMAP rules → `paper/outline.json` → `english_writing_craft.md`. Never hand-edit `paper-structure.tex` to bypass `assemble`.

## 输入与产出

- Inputs: `templates/<contest>/writing_guide.md`, `profile.json`, `roles.json`, `TASK_CONTRACT.json` (incl. `paper_document`), `DERIVATION_LEDGER.md`, `DATA_FREEZE.json`, `LITERATURE_LEDGER.json`, `AI_TOOL_USAGE.json` (if used), `figures/registry.json`, `U1..U4_DIGEST.json`, `result-values.tex`, `config/latex_packages.json` + `config/latex_packages.md` (organic macro guide).
- Outputs: `paper/` LaTeX + `main.pdf` (with `outline.json` for MCM, `structure.json`, `figure_narrative.md`), `SUBMISSION_MANIFEST.json`, `U5_DIGEST.json`, and flat `产物/`. Optional packages load only when selected in the wizard.

## 工作流程

1. **Write `paper/outline.json` first (MCM required before body `.tex`).** Use `TASK_CONTRACT.json` and `DERIVATION_LEDGER.md` to declare:
   - `title_candidates` (≥2) and `chosen_title` (6–14 words, object + method/insight, no acronym soup);
   - `tasks`: one per top-level task with `id`, `prompt_verb`, `recipe` (7 type recipes, `generic` with reason, or `mixed(a,b)`), `section_title` (`Task n: <Model> for <Object>`), `model_name`, `data_owner` (true on at most one task), content `subsections` matching the recipe, `result_keys` (referencing `\ResultValue`, not values), `figures`/`tables`/`equation_budget`;
   - `sensitivity` (`placement`: `separate_section` by default, else `per_task`/`integrated`), `evaluation.required_subsections` (Strengths/Limitations/Further Discussion);
   - `requested_documents` (only if the statement requires memo/letter/article/brief/flyer/guidance; align IDs with `TASK_CONTRACT.paper_document`; give `id`, `type`, `audience`, page bounds), `page_budget` (`references: 1` = project policy, `total_counted_max: 25`), and `summary_plan` (`opening_tension`, `task_claims`, `closing_boundary`, `keywords` 3–6).
2. **Assemble via outline.** Copy template `latex/` to `paper/` and run `python -m lib.paper_structure assemble --root . --template <template>`. Canonical order: `Summary → Contents (project policy) → Introduction → Assumptions → Notations → Task sections → Sensitivity (if separate) → Evaluation → Deliverable document(s) (if requested) → References → Appendix (if enabled) → AI Report (uncounted)`. Leave no Memo files when `requested_documents` is empty.
3. **Match outline headings exactly.** Task 1 goes in `sections/4_model.tex`, later tasks in `4_model_t2.tex` etc. Each task is one `\section` with exact `section_title` and `subsection` sequence from outline. Never reuse fixed cells (`Model Development`, `Problem Decomposition and Data Provenance`). Use up to 3 numbered levels (`section → subsection → \subsubsection{...}` so level-2/3 headings expand in Contents; no 4-level hierarchy).
4. **Direct-English composition.** Never translate Chinese drafts. Follow recipe logic with claim-evidence adjacency: model reason (vs simpler/heavier alternatives), equation lead-in + `where` definitions, solver/tolerance/residual checks, `value + unit + baseline + scope + mechanism`, task takeaway. Formula-end punctuation is a style advisory (keep one consistent style). Sensitivity follows range+basis → quantified change → mechanism → decision boundary, separating numerical/estimation error. Evaluation gives evidence-linked strengths (NO strength>limitation ratio) and limitations (mechanism→consequence→scope→mitigation).
5. **Deliverable documents (only if required).** Use generated `sections/6_doc_<id>.tex` with `\clearpage`, `\DocumentStart{id}`…`\DocumentEnd{id}`, a type-specific `\section*{...}` and To/From headers, 4–6 decision paragraphs (actor/threshold/timeline/cost/KPI/rollback), zero formulas, anonymous `Team #…` signature, numbers matching Summary/body.
6. **Refs, Appendix, AI Report, Summary.** One English style (IEEE/APA/Chicago, NO GB/T `[J]`); 8–12 refs advisory; References ≤1 page (project policy). Keep all core/analysis figures in main body first (pair compact plots with `\paperfigurepair`); check `figure_placement` after compile and demote 1–2 P3/P2 diagnostics to appendix ONLY if exceeding the 25-page ceiling. Appendix counts toward 25 pages (core modeling/solver snippets only; NEVER list internal gate/audit scripts such as `validate_results.py`, `audit_constraints.py`, `knife_edge*.py`, `compute_receipts.py`, `register_metrics.py`, `freeze_results.py`, `check_robustness.py`, `verify_freeze.py`). AI Report (MCM: `blocks/ai_report.tex`, uncounted; APMCM `standalone_pdf`: write `reports/AI_TOOL_USAGE.json` and run `python -m lib.validators.make_ai_tools_pdf --root . --language en`, never a 1-page stub) uses six-part structure. Write Summary last from `summary_plan`: 1 page hard limit, each task named with method + quantified results/unit/scope/baseline, validation + closing boundary/value, no formulas/figures/citations, escape `%` as `\%`, 3–6 Keywords (~380–480 words advisory).
7. **Write gates then review.** Run `python -m lib.gate --root . run --unit U5 --phase write` (`outline_check`, `paper_structure`, `check_skeleton`, `summary_contract_check`, `deliverable_document_check`, `prose_lint`, `en_coverage_ai_report`), then hand back for Wave 1 (numbers) and Wave 2 (outline rubric).
8. **Compile, preflight, verify, package.** Compile twice via `mcp_compile_tex(precompile_fix=True)` (spacing/floats only; check `layout_drift_diff`), run `python -m lib.publication.preflight --root .` (Summary 1p, References ≤1p, ≤25 counted, no CJK/placeholders/`??`, `fma-doc` anchors), then pass `--phase verify` and `lib.delivery`.

## 判据与自检

- `outline_check`, `check_skeleton`, `paper_structure`, `summary_contract_check`, `deliverable_document_check` and `prose_lint` have 0 FAIL (advisories justified; MCM-only gates are NOT_APPLICABLE on APMCM/CUMCM).
- Every task `\section` matches `outline.json`; deliverable docs sit after Evaluation with `fma-doc` anchors; Summary fits 1 page and covers every task; preflight clean.

## 交回与失败处理

- Wave 1 number contradictions: never falsify numbers; request upstream `focus_patch`.
- Fix lint/Wave 2 tickets at cited locations; never delete rules or invent rebuttals. Change `outline.json` first then re-run `assemble` so `outline_sha` stays synchronized. If compile/vision tools fail, report the blocker; never bypass page/font/delivery gates.

## 参考

- Canonical craft: `skills/_references/english_writing_craft.md`
- Shared discipline: `skills/_references/stage_discipline.md`

## 回合边界

- Hand back after draft and write-gate readiness; do layout only on layout tickets and hand back after typesetting for delivery packaging.
- **Optional LaTeX packages**: follow `config/latex_packages.md` (auto-injected) and `U5-EN-12` in `english_writing_craft.md`; use only enabled package commands/wrappers (`\corebox`, `\notedtable`, `\scorebar`, 5-arg `\threelinetable`) without altering template geometry/spacing.

<!-- @include: skills/_references/english_writing_craft.md -->
<!-- @include: skills/_references/stage_discipline.md -->
