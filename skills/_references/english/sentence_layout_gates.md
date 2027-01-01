## U5-EN-11 Sentence, Paragraph & De-AI Craft (evidence over banned-word lists)

Empirical anti-AI discipline (based on O-paper comparisons — words like `delve`, `leverage`, `robust`, `comprehensive` are NOT blanket-banned because real O papers use scope words such as `only`, `merely`, `limited` freely):
What separates strong English mathematical prose is **what follows a claim**, not the absence of particular verbs:
- **Verb calibration**: `suggest < indicate < show < demonstrate < prove`; never write `prove` for numerical evidence and never write `cause` for correlation (`correlation vs causation` check is advisory).
- **Precision of quantities**: strictly distinguish `percent` (relative change, %) from `percentage points` (difference between rates, e.g. accuracy rising from 90% to 93% = +3 percentage points; lint flags rate changes written only as % without clarification); distinguish `observed/measured` from `estimated/predicted/fitted`; give denominators for percentages.
- **Subject choice**: use `we` for modeling choices and `the model` / `the results` for findings; passive voice and `Firstly` are acceptable — do not rewrite natural sentences just to avoid them. Keep 2–4 significant digits consistent across Summary, text, tables and captions.
- **Rhythm (advisory)**: explanatory paragraphs typically 35–60 words (review around 80 words / ≤7 lines); list items 15–35 words; sentences of varied length rather than stacked 3–6 word flat assertions; avoid starting every paragraph with "Furthermore".

De-AI rubric (all advisory / Wave 2 craft, never a crude banned-word FAIL):
1. Does every qualitative evaluation (`strong robustness`, `satisfactory performance`, `high precision`, `good generalization`) have a number, baseline or range in the same sentence? (Missing evidence → `WRITE-E06` advisory, NOT FAIL.)
2. Overuse of contrast-emphasis constructions (`rather than`, `not merely`, `beyond`) in every paragraph?
3. Consecutive runs of ultra-short flat assertion sentences?
4. Repetitive paragraph-ending summary phrases (`These results demonstrate …` ≥5 times) or inline `\textbf` bold density >6 per paragraph (`WRITE-E15` advisory)?
5. Direct-English integrity and Chinglish remain hard FAIL (`WRITE-E04`: `based on this basis`, `can be able to`, `more better`, `reflects the rationality`, etc.), and defensive apologies (`due to time constraints`, `unfortunately`) or internal workflow vocabulary (`workbook`, `ledger`, `repair ticket`) remain hard FAIL (`WRITE-E05`/`WRITE-E07`).

Use `english_phrase_bank.md` for syntactic frames to **rewrite and adapt** — never copy full sentences from past O papers.

## U5-EN-12 Layout & Template Use (annual profile aware)

- **Body font & geometry**: 12pt Times-class body; never shrink fonts, alter `geometry` margins or compress line spacing to fit pages (preflight and `layout_drift_diff` guard changes).
- **Page headers & TOC by annual profile** (project `structure.default.json` settings vs official 2027 template):
  - Official COMAP 2027 template facts: Summary Sheet uses `\thispagestyle{empty}` (no page header/footer on page 1) and TOC is commented out as **optional**.
  - Project policy defaults (explicitly recorded in `structure.default.json` `toc_mode: "project_policy"`, `summary_header_mode: "empty"`): keep Contents on page 2 (project policy, NOT official requirement), Summary page has empty running header (matching template `\thispagestyle{empty}` while still displaying the Summary header table with Problem/Team/Year), body pages carry `Team #` and continuous `Page X of Y` (where Y = `CountedLastPage` excluding the uncounted AI Report). Document wording follows this exact configuration — never claim TOC is "officially required".
- **Floats & tables**: `[htbp]` placement (avoid `[H]`); table captions above, figure captions below; three-line tables; compact half-width paired tables (`papertablehalf`) use `\small` only inside the half-width table block (body prose never shrinks). Optional packages only if selected in the wizard (no manual `cleveref` loading — `\cref` is already provided by the base template).
- **Optional LaTeX packages (organic rules)**: Follow the workspace guide injected in the prompt (also saved at `work/config/latex_packages.md`):
  - Use package-specific commands/environments ONLY for packages enabled in that list. Prefer project wrappers `\corebox` (`empheq`), `\notedtable` (6 args, `threeparttable`), and `\scorebar` (`gradbars`) when enabled.
  - English `\threelinetable` takes 5 arguments (`{caption}{colspec}{header}{body}{label}`, emitting `\label{tab:label}`); for `tblr`/`rowcolor`/`threeparttable` use a standard `table` float with `\caption`/`\label{tab:...}` and keep `tblr` free of vertical bars.
  - Use the vector command shown for the active package set, pair `\citet` with an author-bearing bibliography entry when `natbib` is active, keep units and data provenance with each results table, and leave line spacing, font size, and margins to the template.
- **Build**: XeLaTeX twice via `mcp_compile_tex(precompile_fix=True)`; clean Overfull/Underfull/Missing character warnings; verify PDF metadata carries no author/institution/email; judge page counts and headers on the compiled PDF, never estimate from `.tex` alone.

## U5-EN-13 Rule Levels, Gates & Repair Loop

Every English writing rule belongs to one of four levels (recorded in outline checkers, `prose_lint`, preflight and Wave 2):

| Prefix | Level | Where checked | Failure severity |
|---|---|---|---|
| `MCM-O-*` | Official / annual compliance (25 pages, Summary 1 page, English-only, anonymity, AI report exclusion & consistency, zero-formula memo rule) | PDF preflight, `en_coverage_ai_report`, `publication` | **FAIL** (hard) |
| `MCM-S-*` | Structure & argument contract (`outline.json` schema/recipes, canonical order, task `\section` & subsection match, Evaluation subsections, Title consistency, `fma-doc` anchors, deliverable order, Summary task coverage) | `outline_check`, `paper_structure` (`check`), `check_skeleton`, `summary_contract_check`, `deliverable_document_check` | **FAIL** (or clearly specified WARN for metric key reference style) |
| `MCM-P-*` | Project policy (`project policy: References ≤1 页`, project TOC retention, Summary word target) | Pre-compile `page_budget` + post-compile `preflight` + `publication` | **FAIL** when explicit policy limit violated, reported EARLY with project-policy label |
| `MCM-C-*` | Craft / empirical style (word count band, paragraph length, formula trailing punctuation, cliche opening, percent-vs-pp hints, de-AI signals, reference count 8–12) | `prose_lint` advisories + Wave 2 rubric (`minor`/`advisory`) | **ADVISORY** — never turns gate FAIL by itself |

Repair discipline:
- Every FAIL must carry a file/section/line locator and an actionable fix hint.
- Fix at source and sync dependent artifacts (`outline.json` → re-run `assemble` → `.tex` headings); never edit rules to pass, delete verified limitations/failure findings to look clean, or fabricate rebuttals.

## U5-EN-14 Pre-submission Checklist (60-second check + full check)

**60-second hard check (verified on compiled PDF):**
- [ ] Counted pages ≤25 (Summary + Contents if kept + body + References + Appendices all inside 25; Report on Use of AI excluded).
- [ ] Summary sits on physical page 1 and fits on that single page.
- [ ] Project policy References ≤1 page holds (verified by `preflight` / `mcm_pdf_preflight`, not discovered for the first time at final publication).
- [ ] Headers, `Team #`, and `Page X of Y` match the active annual profile (Summary page empty style as configured; AI report unnumbered/uncounted after `CountedLastPage`).
- [ ] No CJK text, no `<Paper Title>` or `<...>` placeholders, no `??` unresolved references; PDF author metadata blank.
- [ ] Every task in `outline.tasks` appears as a `\section` with its exact model-bearing `section_title` and recipe subsections; no generic boilerplate titles, no four-level hierarchy.
- [ ] If deliverable documents requested: present AFTER Evaluation and BEFORE References, each on its own page(s) with `\DocumentStart`/`\DocumentEnd` anchors, type-specific title + audience, zero formulas, anonymous `Team #` signature, numbers matching body. If NOT requested: zero Memo/Letter residue.
- [ ] Title equals `outline.chosen_title` and is specific; References in one consistent English style (no `[J]` tags) and closed with `\cite`; AI Report enabled and consistent with `AI_TOOL_USAGE.json`.

**Full consistency check:**
- [ ] `outline.json` matches `structure.json` (`outline_sha` up to date — re-run `assemble` after any outline edit).
- [ ] Every `result_keys` in `summary_plan.task_claims` appears in Summary (`\ResultValue`) and matches body/Memo values.
- [ ] Every figure/table is cited and read out with numbers; every assumption justified and referenced; every symbol defined; every limitation has mechanism → consequence → mitigation.
