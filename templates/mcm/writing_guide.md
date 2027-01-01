# MCM/ICM Writing Quick-Start Guide

Short entry point only — **one canonical craft reference**: `skills/_references/english_writing_craft.md` (auto-inlined with its `english/*.md` chapter modules). Structural single source of truth: **`work/paper/outline.json`**. Official COMAP rules win on conflict; never copy prose between sections or repeat conflicting numbers in multiple docs.

## 1. Canonical order & structure contract (do not reorder)

`Summary` (physical page 1, ≤1 page) → `Contents` (project policy default, page 2) → `Introduction` → `Assumptions and Justifications` → `Notations` → **Task sections (`\section` per task, from `outline.tasks`)** → **`Sensitivity, Robustness, and Error Analysis` (standalone `\section` by default, or merged into tasks only if `outline.sensitivity.placement` says so)** → `Model Evaluation and Further Discussion` (`Strengths` / `Limitations` / `Further Discussion` required) → **Deliverable document(s)** (memo/letter/article/brief/flyer/guidance, **only if requested**, after Evaluation and before References, each on its own page with `\DocumentStart{id}` / `\DocumentEnd{id}`) → `References` → `Appendix` (optional, counted toward 25 pages) → `Report on Use of AI` (appended after counted pages; never counted in the 25).

- **Project policy vs official facts (never confuse them)**:
  - Official COMAP: 25 counted pages include Summary, Contents (when present), body, References and Appendices; Report on Use of AI is outside counted pages; Summary ≤1 page; English-only and anonymous (incl. filenames and PDF metadata); 12pt body.
  - Official template facts (2027 snapshot): the official template comments out TOC as optional and uses `\thispagestyle{empty}` on the Summary Sheet. This project's default keeps Contents (a project policy, not an official mandate) and keeps Summary page running header empty while body pages show `Team #` and continuous `Page X of Y` (where `Y` = last counted page).
  - **Project policy: `References ≤ 1 page`** — a project typesetting policy, not a COMAP official rule; planned in `outline.page_budget.references = 1` and caught early by post-compile PDF preflight, not left to final publication.

## 2. Write-before-prose step (`paper/outline.json`)

Generate `work/paper/outline.json` first and run `python -m lib.paper_structure assemble --template mcm`:
- `tasks`: one entry per top-level task (`id`, `prompt_verb`, `recipe`, `section_title` = `Task n: <Model> for <Object>`, `model_name`, `data_owner` on at most one task, `subsections` per recipe, `result_keys` referencing `\ResultValue`, `figures`/`tables`/`equation_budget`).
- `title_candidates` (≥2) and `chosen_title` (6–14 words, object + method/insight; no `<Paper Title>` or acronym soup); `sensitivity`, `evaluation`, `requested_documents`, `page_budget` (`total_counted_max ≤ 25`), `summary_plan` (`opening_tension`, `task_claims` covering all task IDs, `closing_boundary`, `keywords` 3–6).
- Task 1 goes in `sections/4_model.tex`; Task 2+ in `sections/4_model_t2.tex`…; each task's `\section` and `\subsection` titles must match `outline.json` in order (heading depth ≤3). Generic cells (`Model Development`, `Problem Decomposition and Data Provenance`, etc.) are rejected by `check_skeleton`.

## 3. Writing essentials by module (details in canonical craft)

- **Title & Summary**: Title concrete (no "A Comprehensive Study of"); Summary last from `summary_plan` — each task named (method before numbers, unit + baseline/scope), validation + closing boundary/value, no formulas/figures/citations, ≤3 bold per paragraph, 3–6 Keywords; ~380–480 words advisory.
- **Task sections**: follow the task's recipe logic (evidence chain) rather than fixed boilerplate; put `Data Collection and Preprocessing` only in the `data_owner` task (later tasks refer back); equation lead-in + immediate `where` definitions (trailing punctuation in equations is an English style advisory — pick one consistent style); results `value + unit + baseline + scope + mechanism` and a clear task takeaway.
- **Sensitivity**: perturbation range with reason → quantified output change → mechanism/threshold → decision boundary; separate numerical/estimation error from decision robustness; report failure regimes honestly.
- **Evaluation**: strengths with evidence (NO `strengths > limitations` count ratio); limitations as mechanism → consequence/scope → mitigation (never `due to time constraints`); further discussion concrete.
- **Deliverable documents**: zero formulas, audience-specific title/header, actor/threshold/timeline/cost/KPI/rollback, anonymous `Team #…` signature, numbers matching body; omit entirely when not requested.
- **References / Appendix / AI**: one English style (IEEE/APA/Chicago, no `[J]` tags), 8–12 refs advisory and closed with `\cite`; Appendix optional with 20–40 key code lines allowed (captioned, counted); AI Report six-part skeleton per `AI_TOOL_USAGE.json` (never NumPy/MATLAB as AI tools).

## 4. Gate flow (every FAIL has level & location)

- **Write phase**: `python -m lib.gate run --step U5 --phase write` runs `outline_check`, `check_skeleton`, `paper_structure` check, `summary_contract_check`, `deliverable_document_check`, `prose_lint` (hard fails on Chinglish/defensive/internal words, unclosed Summary, generic model headings; advisories on style/word counts) and citation/result checks.
- **Layout & early PDF preflight**: after XeLaTeX compilation via `mcp_compile_tex(precompile_fix=True)`, run `lib/publication/preflight.py` (gate `mcm_pdf_preflight`) — catches Summary >1 page, References >1 project-policy page, >25 counted pages, CJK/placeholders/`??`, metadata leaks and missing `fma-doc` anchors BEFORE final publication.
- **Language style**: do not use crude word blacklists (`Firstly`, `only`, `robust` are allowed); judge sentence quality by whether claims carry numbers/baselines/reasons, verb strength (`suggest < indicate < show < prove`) and precision (`percent` vs `percentage points`, `estimated` vs `observed`, `correlation` vs `causation`).
