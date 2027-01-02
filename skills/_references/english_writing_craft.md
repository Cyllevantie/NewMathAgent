# English Contest Paper Writing Craft (Canonical: MCM/ICM and APMCM)

This file is the single canonical English writing craft reference for U5. Sub-specifications below are automatically inlined when this file is loaded by the orchestrator, covering all 15 modules (U5-EN-00 through U5-EN-14) plus the phrase bank and synthetic examples:

- Blueprint, thematic architecture & section structure (U5-EN-00, U5-EN-01): `skills/_references/english/blueprint_structure.md`
- Deductive BLUF Summary, Introduction (w/ Sec 1.1 visual), Assumptions & Notation (U5-EN-02, U5-EN-03, U5-EN-04): `skills/_references/english/summary_intro_assumptions.md`
- Thematic Modeling Chapters, Sensitivity & Policy Leverage, Practitioner Evaluation (U5-EN-05, U5-EN-06, U5-EN-07): `skills/_references/english/tasks_sensitivity_eval.md`
- Deliverable Documents, References/Appendix/AI Report, Figures & Tables (U5-EN-08, U5-EN-09, U5-EN-10): `skills/_references/english/deliverables_refs_figures.md`
- Sentence/De-AI Craft, Modern O-Award Layout, Rule Levels & Checklist (U5-EN-11, U5-EN-12, U5-EN-13, U5-EN-14): `skills/_references/english/sentence_layout_gates.md`
- Rewritable phrase bank (synthetic only): `skills/_references/english_phrase_bank.md`
- Synthetic positive/negative examples: `skills/_references/english_examples.md`

<!-- @include: skills/_references/english/blueprint_structure.md -->
<!-- @include: skills/_references/english/summary_intro_assumptions.md -->
<!-- @include: skills/_references/english/tasks_sensitivity_eval.md -->
<!-- @include: skills/_references/english/deliverables_refs_figures.md -->
<!-- @include: skills/_references/english/sentence_layout_gates.md -->
<!-- @include: skills/_references/english_phrase_bank.md -->
<!-- @include: skills/_references/english_examples.md -->

## Direct-English rule (non-negotiable — Deductive BLUF Storytelling)

MCM/ICM is **NOT** a translated Chinese CUMCM paper. Write directly in idiomatic English using **Deductive / BLUF (Bottom Line Up Front) / Thesis-Driven Storytelling**:
1. **Unifying Thesis & Named Framework**: Organize fine-grained prompt sub-bullets into **2–4 cohesive thematic modeling chapters** under a clear, memorable framework name — never a fragmented `Task 1..8` mechanical checklist.
2. **Conclusion & Intuition Before Equations**: Lead sections and paragraphs with the motivation, gap, or headline insight; explain physical/economic intuition in plain English BEFORE writing equations; translate key terms into stakeholder meaning rather than dictionary symbol dumps.
3. **Ground-Truth & Decision Translation**: Anchor calculated numbers against real-world benchmarks/analogs (e.g., ships, annual footfall, energy shares) and translate elasticities into prioritized policy levers.
4. **Never Draft in Chinese and Translate**: Read upstream digests, frozen metrics, and figures, then compose fresh English prose directly.

## Scope & Authority Order

1. **Official COMAP / contest-year rules** (annual profile snapshot): 25 counted pages for MCM including Summary, Contents (when present), body, References, and Appendices; Report on Use of AI appended after counted pages and uncounted; Summary Sheet fits strictly 1 page; English-only and anonymous everywhere (including file names and PDF metadata); 12pt body.
2. **Write-time contract `paper/outline.json`** (mandatory for MCM; authoritative for `central_thesis`, `model_chapters` / `covers_tasks`, `assumptions_notations_layout`, deliverable documents, and summary claims): body `.tex` and reviewers must match it.
3. **Project policies** (configurable project choices, NEVER claimed as COMAP official mandates): Contents strictly ≤ 1 page (`tocdepth=2`); References ≤ 1 page (`project policy: References ≤1 页`); phase page budgets (Front Matter ≤ 5.0p, Core Modeling ≥ 55%, Sensitivity ≤ 2.2p [≤ 3.0p if explicit task], Evaluation ≤ 2.2p); Summary target ~380–480 words.
4. **Empirical O-award craft tendencies**: active voice (`We`/`Our`), high-signal bolding (~15–22 spans on Summary), verb calibration, claim-evidence adjacency — advisory or Wave 2 craft criteria.

## High-Scoring Evidence Tables & Paper-Side Math Exposition Self-Check

### Five High-Scoring Evidence-Table Archetypes + Decision Lookup Table
1. **Grid / Step-Size Convergence Table**: mesh or step resolution, primary output metric, successive relative change, and runtime confirming discretization independence.
2. **Parameter Provenance Table**: symbol, exact value and unit, and explicit source (problem dataset, verified citation, calibrated fit, or empirical bound) — eliminating arbitrary constants.
3. **Head-to-Head Model & Baseline Comparison Table**: identical splits/constraints across baseline and proposed models with key metrics, feasibility/residuals, and quantified gains.
4. **Cross-Chapter Conservation & Parameter Inheritance Table**: frozen quantities and thresholds passed across modeling chapters together with conservation/balance residuals.
5. **Rejected Alternatives Comparison Table**: concise quantitative contrast of 1–2 genuine alternatives (accuracy, scalability, or structural fit) in place of straw-man prose.
- **Decision Lookup Table (`Condition → Action / Threshold`)**: for operational or policy tasks, synthesize findings into a crisp `Regime / Condition → Trigger Threshold → Recommended Action → Expected Impact` table for immediate executive utility.

### Paper-Side Math Exposition Self-Check (advisory, zero new gates)
- **Universal Quantifiers & Bound Rounding**: check boundary/degenerate counterexamples before writing "for all", "always", or "strictly holds"; round upper bounds *up* and lower bounds *down* so rounding never breaks an inequality.
- **Optimality Tiers & Unqualified Claims**: never write "proved" or "globally optimal" for simulations or heuristics; distinguish *feasible*, *best found*, *within optimality gap $\varepsilon$*, and *proven optimal*.
- **Explicit Definitions for Every Named Sub-Model & Preprocessing Constants**: even without formal theorems, write the explicit mathematical definition for every named sub-model or index, and state exact numeric constants/rules used for outlier trimming, clipping, or imputation.
- **Cold-Read Replicability**: verify that a reader without source code can reconstruct the core calculation solely from the paper's equations, units, parameter values, initial/boundary conditions, and stopping criteria.

For APMCM, contest-specific rules in `templates/apmcm/writing_guide.md` and its profile take precedence (body ≤ 25p excluding appendix, standalone AI statement if configured). MCM-only outline gates are NOT_APPLICABLE on APMCM.
