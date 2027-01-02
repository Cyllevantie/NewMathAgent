# MCM/ICM Writing Quick-Start Guide

Short entry point only — **one canonical craft reference**: `skills/_references/english_writing_craft.md` (auto-inlines `english/*.md`). Structural single source of truth: **`work/paper/outline.json`**. Official COMAP rules win on conflict; never duplicate prose or numbers across sections.

## 1. Canonical order, page budgets & visual contract

`Summary` (physical page 1, strictly 1p) → `Contents` (project policy default, strictly 1p, `tocdepth=2`) → `Introduction` (1.5–2.2p, incl. Section 1.1 background visual & Section 1.3 framework roadmap) → `Assumptions and Justifications` (& merged `Notations` recommended: 1.0–1.8p; front matter total **≤ 5.0p**, target 2.8–4.2p) → **2–4 Thematic Model Chapters** (`\section` per chapter from `outline.model_chapters`, **55%–66% of body**, covering 100% of prompt tasks via `covers_tasks`) → **`Sensitivity, Robustness, and Policy Leverage Analysis`** (`1.0–1.8p`, **hard cap ≤ 2.2p**, or ≤ 3.0p only when explicitly designated as a major prompt task) → `Model Evaluation and Conclusions` (`Strengths` / `Weaknesses & Mitigation` / `Further Discussion`, **hard cap ≤ 2.2p**) → **Deliverable document(s)** (Memo/Letter/Brief/etc., **only if requested**, 1p each with `\DocumentStart{id}` / `\DocumentEnd{id}` and `\begin{memoframe}...\end{memoframe}`) → `References` (**project policy ≤ 1p**) → `Appendix` (optional, counted toward 25p) → `Report on Use of AI` (after counted pages; excluded from the 25).

- **Project policy vs official facts (never confuse them)**:
  - Official COMAP: 25 counted pages include Summary, Contents (when present), body, References, and Appendices; Report on Use of AI is uncounted; Summary ≤ 1p; English-only and anonymous (incl. filenames and PDF metadata); 12pt body.
  - Official template facts (2027 snapshot): COMAP's official template treats TOC as optional and uses `\thispagestyle{empty}` on page 1. Our project policy keeps a **1-page Contents** (`tocdepth=2`), uses `0.4pt` header rules with `Team #` and `Page X of Y` from page 2 onward, left-aligned dotless section headings (`1 Introduction`), full-width COMAP Summary header, and **project policy `References ≤ 1 page`** (caught early by `preflight.py`).

## 2. Write-before-prose contract (`paper/outline.json`)

Generate `work/paper/outline.json` first and run `python -m lib.paper_structure assemble --template mcm`:
- **`central_thesis`**: one sentence stating the overarching insight and named unifying framework.
- **`model_chapters`** (recommended over legacy `tasks`): **2–4 thematic chapters** (never split fine-grained prompt bullets into 6–8 tiny `Task 1..8` sections!). Each declares `id`, `section_title` (e.g., `Model I: Coupled Thermal-Drain Battery Framework`), `model_name`, `covers_tasks` (100% coverage of `TASK_CONTRACT.problems`), `data_owner` (at most one chapter), `subsections` (2–5 domain-specific headings), distinct `result_keys`, `figures`, `tables`, `equation_budget`.
- **`assumptions_notations_layout`**: `"merged_section"` (recommended — puts compact Notations table inside Section 2 and frees ~1.5 pages for modeling) or `"separate_sections"`.
- **`sensitivity`**: `placement` (`separate_section` default), `explicit_prompt_task` (bool), 2–4 keystone parameters (`perturbations`).
- **`evaluation`**, **`requested_documents`**, **`page_budget`** (`total_counted_max ≤ 25`, `references: 1` = project policy), **`summary_plan`** (`opening_tension`, `task_claims`, `closing_boundary`, `keywords` 3–6).

## 3. Deductive BLUF Storytelling (MCM ≠ translated CUMCM!)

- **Summary Sheet**: Open with a sharp real-world hook/tension → introduce the named unifying framework → deliver deductive, quantified insights (bold key takeaways & distinct `\ResultValue` metrics across all covered tasks — NEVER write a `"For Task 1... For Task 2..."` laundry list and NEVER clone one validation metric!) → ground-truth verification & prioritized policy/action recommendations + validity boundary.
- **Section 1.1 Background Visual**: Pair real-world context with an authentic open-licensed photo (staged by U1 & vetted by U4, cited in `references.tex`) or a 2.5D domain conceptual diagram when abstract/offline.
- **Modeling Chapters**: Open with motivation / why this model is needed (optionally 1 concise `keyfinding` box, ≤ 2–3 per paper) → **explain physical/economic intuition BEFORE equations** → clean mathematical formulation → translate key terms/constraints into plain meaning (no dictionary symbol dumps) → **ground-truth real-world cross-check** → direct decision implication.
- **Sensitivity**: Not just proving stability — **rank policy levers by impact/elasticity AND disclose fragile failure regimes** in 1 composite figure + 1 compact table (zero duplication of modeling tables).
- **Evaluation**: Evidence-linked `Strengths` (no count-ratio mandate); `Weaknesses/Limitations` written as a practitioner protocol (`Limitation → When it matters → Mitigation`); concrete `Further Discussion`.
- **Deliverable Documents**: Visual `memoframe`, **zero formulas**, rounded memorable targets in stakeholder language, explicit owner/timeline/KPI/rollback trigger, anonymous `Team #\TeamNumber` signature.
- **References**: Strict English style (IEEE/APA/Chicago); Chinese GB/T `[J]/[M]/[C]` tags are hard FAIL (`WRITE-E12`).

## 4. Gate flow

- **Write phase** (`python -m lib.gate run --step U5 --phase write`): `outline_check`, `paper_structure`, `check_skeleton`, `summary_contract_check` (incl. anti-clone `\ResultValue` & registry binding), `deliverable_document_check`, `prose_lint`, `en_coverage_ai_report` (incl. raw `\includegraphics`/`\notedtable`/`\threelinetable`).
- **Post-compile PDF preflight (`lib/publication/preflight.py`)**: checks 1p Summary, **1p TOC**, per-phase page budgets (Front ≤ 5.0p, Modeling ≥ 55%, Sensitivity ≤ 2.2p/3.0p, Evaluation ≤ 2.2p), project policy `References ≤ 1p`, ≤ 25 counted pages, CJK/placeholders/`??`, metadata anonymity, and `fma-doc` anchors.
