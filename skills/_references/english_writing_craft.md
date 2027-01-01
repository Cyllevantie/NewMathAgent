# English Contest Paper Writing Craft (Canonical: MCM/ICM and APMCM)

This file is the single canonical English writing craft reference for U5. Sub-specifications below are automatically inlined when this file is loaded by the orchestrator, so one load covers all 15 modules (U5-EN-00 through U5-EN-14) plus the phrase bank and synthetic examples:

- Blueprint & title/section structure (U5-EN-00, U5-EN-01): `skills/_references/english/blueprint_structure.md`
- Summary, Introduction, Assumptions & Notation (U5-EN-02, U5-EN-03, U5-EN-04): `skills/_references/english/summary_intro_assumptions.md`
- Task sections, Sensitivity/Error Analysis, Evaluation (U5-EN-05, U5-EN-06, U5-EN-07): `skills/_references/english/tasks_sensitivity_eval.md`
- Deliverable documents, References/Appendix/AI Report, Figures & Tables (U5-EN-08, U5-EN-09, U5-EN-10): `skills/_references/english/deliverables_refs_figures.md`
- Sentence/De-AI craft, Layout, Rule levels & Checklist (U5-EN-11, U5-EN-12, U5-EN-13, U5-EN-14): `skills/_references/english/sentence_layout_gates.md`
- Rewritable phrase bank (synthetic only): `skills/_references/english_phrase_bank.md`
- Synthetic positive/negative examples: `skills/_references/english_examples.md`

<!-- @include: skills/_references/english/blueprint_structure.md -->
<!-- @include: skills/_references/english/summary_intro_assumptions.md -->
<!-- @include: skills/_references/english/tasks_sensitivity_eval.md -->
<!-- @include: skills/_references/english/deliverables_refs_figures.md -->
<!-- @include: skills/_references/english/sentence_layout_gates.md -->
<!-- @include: skills/_references/english_phrase_bank.md -->
<!-- @include: skills/_references/english_examples.md -->

## Direct-English rule (non-negotiable)

Write every paper-facing sentence directly in English from equations, frozen numbers, figures and structured digests. Never draft in Chinese and translate sentence-by-sentence; read the upstream reports, then compose fresh English prose around verified equations and numbers.

## Scope & authority order

1. **Official COMAP / contest-year rules** (annual profile snapshot): 25 counted pages for MCM including Summary, Contents (when present), body, References and Appendices, with the Report on Use of AI appended after counted pages and excluded from the 25; Summary Sheet fits one page; English language and anonymity everywhere (including file names and PDF metadata); code comments in English.
2. **Write-time contract `paper/outline.json`** (mandatory for MCM; authoritative for task count, section titles, recipe subsections, deliverable documents and summary claims): body `.tex` and reviewers must match it.
3. **Project policies** (configurable project choices, NEVER COMAP official rules): References ≤ 1 page for MCM (`project policy: References ≤1 页`); keeping a Contents page by default (official 2027 template comments TOC out as optional); Summary target ~380–480 words; 8–12 references advisory.
4. **Empirical craft tendencies** (O-paper corpus patterns): paragraph rhythm, claim-evidence adjacency, recipe order, verb calibration — advisory or Wave 2 rubric items, never automatic FAIL solely for word count, `Firstly`, equation punctuation or strengths/limitations ratio.

For APMCM, contest-specific page/AI rules in `templates/apmcm/writing_guide.md` and its annual profile take precedence (body ≤25 pages excluding appendix, standalone AI statement if configured). MCM-only outline gates are NOT_APPLICABLE on APMCM unless its profile explicitly enables them.
