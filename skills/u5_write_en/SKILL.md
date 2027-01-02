# U5 English Paper Writing, Review, and Delivery

Write directly in English from verified equations, frozen numbers and figures for MCM/ICM or APMCM using O-award deductive BLUF storytelling, then pass two-wave review and deliver through the active template.

> FOCUS_PATCH_SCOPE: when injected, edit only allowlisted `.tex` paths and recompile affected documents.
> Never modify locked upstream artifacts or alter frozen equations/data/numbers; upstream changes need a focus patch.
> After local rewrites, recheck summary/conclusion numbers and cross-references against frozen sources.

## 阶段边界

- Own: English `paper/**`, `paper/outline.json` (MCM required), citations, Wave 1/2 repair, XeLaTeX layout, and `产物/` packaging.
- Do not: invent theorems/citations, change frozen numbers, edit `figures/**` (U4-owned), or apply MCM-only rules to APMCM unless enabled.
- Authority: COMAP rules → `paper/outline.json` → `english_writing_craft.md`. Never hand-edit `paper-structure.tex` to bypass `assemble`.

## 输入与产出

- Inputs: `templates/<contest>/writing_guide.md`, `profile.json`, `roles.json`, `TASK_CONTRACT.json`, `DERIVATION_LEDGER.md`, `DATA_FREEZE.json`, `LITERATURE_LEDGER.json`, `AI_TOOL_USAGE.json`, `figures/registry.json`, `U1..U4_DIGEST.json`, `result-values.tex`, `config/latex_packages.md`.
- Outputs: `paper/` LaTeX + `main.pdf` (`outline.json` for MCM, `structure.json`, `figure_narrative.md`), `SUBMISSION_MANIFEST.json`, `U5_DIGEST.json`, and flat `产物/`.

## 工作流程

1. **Write `paper/outline.json` first (MCM required before body `.tex`).** Declare:
   - `title_candidates` (≥2), `chosen_title` (6–14 words, no acronym soup), `central_thesis` (named unifying framework), and `assumptions_notations_layout` (`"merged_section"` recommended to keep front matter ≤4.2p, or `"separate_sections"`);
   - `model_chapters` (**2–4 thematic chapters**, NOT 6–8 `Task 1..8` micro-sections): each with `id`, thematic `section_title` (`Model I: ...`), `model_name`, `covers_tasks` (100% coverage of `TASK_CONTRACT.problems`), `data_owner` (at most one), 2–5 domain `subsections`, distinct `result_keys` (never clone one metric across chapters), `figures`/`tables`/`equation_budget`;
   - `sensitivity` (`placement`: `separate_section`, `explicit_prompt_task`: bool, 2–4 keystone parameters), `evaluation.required_subsections` (`Strengths`, `Weaknesses`/`Limitations`, `Further Discussion`), `requested_documents` (only if required, aligned with `TASK_CONTRACT.paper_document`), `page_budget` (`summary: 1`, `contents: 1`, `references: 1` = project policy, `total_counted_max: 25`), and `summary_plan` (`opening_tension`, `task_claims`, `closing_boundary`, `keywords` 3–6).
2. **Assemble via outline.** Copy template `latex/` to `paper/` and run `python -m lib.paper_structure assemble --root . --template <template>`. Canonical order: `Summary (1p) → Contents (1p, tocdepth=2) → Introduction → Assumptions (& Notations) → 2–4 Thematic Chapters → Sensitivity (≤2.2p; ≤3.0p if explicit task) → Evaluation (≤2.2p) → Deliverable Doc(s) (1p each, only if requested) → References (≤1p) → Appendix (optional, counted) → AI Report (uncounted)`. Zero Memo residue if unrequested.
3. **Match headings & phase budgets.** Chapter 1 in `sections/4_model.tex`, later in `4_model_t2.tex` etc. Keep TOC = 1p, Front Matter ≤5.0p, Core Modeling ≥55%, Sensitivity ≤2.2p, Evaluation ≤2.2p. Depth ≤3 (`\section → \subsection → \subsubsection`; zero `\paragraph{}`). Ban generic headings (`Model Development`, `Problem Decomposition and Data Provenance`).
4. **Deductive BLUF direct-English writing.** Never translate Chinese drafts or write `"For Task 1... For Task 2..."` lists:
   - **Sec 1.1 Background**: real-world hook + vetted open-licensed background photo (if registered by U4, cite in `references.tex`) or conceptual diagram; Sec 1.3 introduces the named framework + full-width roadmap.
   - **Assumptions**: 4–7 items via `\assumptionitem{statement}{justification}`.
   - **Modeling chapters**: lead with motivation/headline takeaway (optional `keyfinding` box, ≤2–3 per paper) → **intuition BEFORE equations** → clean math + plain mechanism translation (no dictionary symbol dumps) → calibration/residuals → **ground-truth real-world cross-check** → quantified decision impact (`value + unit + baseline + scope`).
   - **Sensitivity**: rank policy levers by elasticity/Sobol impact AND disclose failure boundaries in 1 composite figure + 1 compact table (zero duplicated tables).
   - **Evaluation**: evidence-linked `Strengths` (no count-ratio rule); `Weaknesses/Limitations` as `Limitation → When it matters → Mitigation`; concrete `Further Discussion`.
5. **Deliverable documents (only if requested).** `sections/6_doc_<id>.tex` with `\clearpage`, `\DocumentStart{id}`…`\DocumentEnd{id}`, `\section*{...}`, `\begin{memoframe}{To}{From}{Date}{Subject}...\end{memoframe}`. Strictly **ZERO formulas**; rounded stakeholder targets; owner/timeline/KPI/rollback; anonymous `Team #\TeamNumber`.
6. **Refs, Appendix, AI Report, Summary.** Strict English style (IEEE/APA/Chicago; Chinese `[J]/[M]` is hard FAIL `WRITE-E12`); References ≤1p (project policy). Keep core figures in main body (`\paperfigurepair`); appendix counts toward 25p (never list internal audit/gate scripts: `validate_results.py`, `audit_constraints.py`, `knife_edge*.py`, `compute_receipts.py`, `register_metrics.py`, `freeze_results.py`, `check_robustness.py`, `verify_freeze.py`). AI Report (`blocks/ai_report.tex`, uncounted; APMCM via `make_ai_tools_pdf --language en`) uses six-part structure. Write **Summary last** (strictly 1p, ~380–480 words): hook → named framework → deductive quantified findings covering every chapter/task with distinct `\ResultValue` keys → policy priorities + closing boundary; zero equations/figures/citations; 3–6 Keywords.
7. **Write gates, review, compile & preflight.** Run `python -m lib.gate --root . run --unit U5 --phase write`, hand back for Wave 1/2, compile twice via `mcp_compile_tex(precompile_fix=True)`, run `python -m lib.publication.preflight --root .`, then pass `--phase verify` and `lib.delivery`.

## 判据与自检

- 0 FAIL across `outline_check`, `paper_structure`, `check_skeleton`, `summary_contract_check`, `deliverable_document_check`, `prose_lint`, `en_coverage_ai_report`, and `preflight` (1p Summary, 1p TOC, phase budgets, ≤1p Refs, ≤25p, `fma-doc` anchors).
- Every chapter matches `outline.json` (`outline_sha` synced); `covers_tasks` covers 100% of tasks; optional macros follow `config/latex_packages.md`.

## 交回与失败处理

- Wave 1 numeric contradictions require upstream `focus_patch`; never falsify numbers or bypass page/font/delivery gates.
- Fix lint/Wave 2 tickets at source; after editing `outline.json`, re-run `assemble` to sync `outline_sha`.

## 参考

- Canonical craft: `skills/_references/english_writing_craft.md`
- Shared discipline: `skills/_references/stage_discipline.md`

<!-- @include: skills/_references/english_writing_craft.md -->
<!-- @include: skills/_references/stage_discipline.md -->
