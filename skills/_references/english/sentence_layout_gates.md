## U5-EN-11 Sentence, Paragraph & De-AI Craft (Evidence Over Banned-Word Lists)

What distinguishes an O-award English paper is **claim-evidence adjacency and crisp deductive flow**, not crude word blacklists (`robust`, `comprehensive`, `only`, `Firstly` are allowed when grounded in numbers):
- **Verb calibration**: `suggest < indicate < show < demonstrate < prove`; never write `prove` for numerical simulations and never claim `cause` from correlation alone (`WRITE-E14` advisory).
- **Quantitative precision**: strictly separate `percent` (relative change, `%`) from `percentage points` (rate difference, `pp`, checked by `WRITE-E13`); separate `observed/measured` from `estimated/predicted`; always attach denominators and units; maintain 2–4 consistent significant digits across Summary, body, figures, tables, and Memo.
- **Voice & rhythm**: Use confident active voice (`We formulate...`, `Our framework reveals...`) for modeling choices and concrete subjects (`The coupled model`, `Sensitivity rankings`) for findings. Keep explanatory paragraphs crisp (~35–75 words, one clear claim per paragraph) and vary sentence length.
- **Hard language failures**:
  - `WRITE-E04`: Direct Chinglish/translationese (`based on this basis`, `can be able to`, `more better`, `reflects the rationality`).
  - `WRITE-E05`: Defensive apologies (`due to time constraints`, `unfortunately`, `limited time`).
  - `WRITE-E07`: Leaked internal pipeline/audit jargon (`workbook`, `ledger`, `repair ticket`, `gate check`, `freeze script`).
  - `WRITE-E09`: Bare figure/table pointer sentence with zero trend or numerical claim.
  - `WRITE-E10` (in `5_sensitivity.tex`): Sensitivity prose lacking concrete perturbation magnitudes (`±`, `%`, Sobol, elasticity).
  - `WRITE-E12`: Chinese GB/T `[J]/[M]/[C]` tags in English `references.tex`.
- **Advisory craft signals**: unquantified praise (`strong robustness` without numbers, `WRITE-E06`), repetitive paragraph-ending clichés (`These results demonstrate...` ≥ 5×, `WRITE-E15`), excessive inline bolding (> 6 `\textbf` in a single prose paragraph).

Use `english_phrase_bank.md` for structural frames to rewrite around your own variables — never copy prose verbatim from past O papers.

## U5-EN-12 Modern O-Award Layout & Typography

- **Body typography**: 12pt Times-class (`Times New Roman` / `TeX Gyre Termes`), `1in` margins, `1.25` line spread, `0.4pt` header rules (`Team # \TeamNumber` left, `Page \thepage\ of \PageTotal` right from page 2 onward; Summary p.1 and AI Report use `empty`). Never shrink body font size or margins to fit pages.
- **Section styling**: Left-aligned dotless deep-blue headings (`1 Introduction`, matching Contents identically), `nobottomtitles*` orphan-heading guard, `\hypersetup{pdftitle={},pdfauthor={},pdfsubject={},pdfcreator={}}` metadata stripping.
- **Summary Sheet & TOC**: Full-width double-rule COMAP Summary header (`blocks/title.tex` using `\ContestYear`); Contents strictly **1 page** with `\setcounter{tocdepth}{2}` (project policy default — official 2027 template treats TOC as optional, never claim it is an official mandate).
- **Built-in macros & restrained O-award visual accents** (always available in `base/macros.tex`):
  - 5-arg `\threelinetable{caption}{colspec}{header}{body}{label}` (pass bare `{label}` without `tab:` prefix) for standard three-line tables;
  - `\assumptionitem{statement}{justification}` for scannable Section 2 assumptions;
  - `\begin{keyfinding}[Headline]...\end{keyfinding}` (≤ 2–3 boxes in the whole paper, 2–3 lines max);
  - `\begin{memoframe}{To}{From}{Date}{Subject}...\end{memoframe}` for visual deliverable headers;
  - Optional packages (`\corebox`, `\notedtable`, `\scorebar`) ONLY when enabled in `config/latex_packages.md`.
- **Build & verification**: Compile twice via `mcp_compile_tex(precompile_fix=True)`; judge page counts, TOC fit, phase page budgets, and blank gaps strictly on the compiled PDF.

## U5-EN-13 Rule Levels, Gates & Repair Loop

| Prefix | Level | Where checked | Failure severity |
|---|---|---|---|
| `MCM-O-*` | Official compliance (≤25p, 1p Summary, English-only, anonymity, zero-formula Memo, AI Report uncounted) | `preflight.py`, `en_coverage_ai_report`, `publication` | **FAIL** |
| `MCM-S-*` | Structure & substance (`outline.json` thematic chapters & 100% `covers_tasks`, no generic headings, chapter substance + math/evidence anchor, distinct Summary `\ResultValue` keys, Evaluation subsections, `fma-doc` anchors) | `outline_check`, `paper_structure`, `check_skeleton`, `summary_contract_check`, `deliverable_document_check` | **FAIL** |
| `MCM-P-*` & `MCM-BUDGET-*` | Project typesetting & phase page budgets (1p TOC `[MCM-P-02]`, ≤1p Refs `[MCM-P-01]`, Front ≤5.0p, Modeling ≥55% [hard ≥45%], Sensitivity ≤2.2p [≤3.0p explicit task], Evaluation ≤2.2p) | `preflight.py`, `publication` | **FAIL** (reported immediately post-compile) |
| `MCM-C-*` | Empirical style craft (paragraph length, equation punctuation, verb/pp hints, sparse trailing page warning) | `prose_lint` advisories, `preflight.py` warnings, Wave 2 minor | **ADVISORY** |

Repair discipline: fix at source and keep `outline.json` → `assemble` → `.tex` → compiled PDF synchronized; never delete valid failure disclosures or bypass gates.

## U5-EN-14 Pre-Submission Checklist (60-Second PDF Audit)

- [ ] Counted pages ≤ 25; Summary strictly on page 1 (1p); **Contents strictly 1p (`tocdepth=2`)**; `References ≤ 1p` (project policy); AI Report uncounted after page 25.
- [ ] Phase budgets met: Front Matter ≤ 5.0p (2.8–4.2p ideal), Core Modeling ≥ 55% across **2–4 thematic chapters** covering 100% of prompt tasks, Sensitivity ≤ 2.2p (or ≤ 3.0p if explicit task), Evaluation ≤ 2.2p.
- [ ] Headers show `0.4pt` horizontal rule, `Team #`, and `Page X of Y` (page 1 empty; AI Report empty); section headings left-aligned dotless (`1 Introduction`).
- [ ] Section 1.1 includes an authentic open-licensed background visual (cited in `references.tex`) or conceptual diagram; zero orphaned or unreferenced figures/tables.
- [ ] Deductive BLUF tone throughout: real-world Summary hook + named unifying framework + distinct `\ResultValue` metrics (zero cloning); intuition before equations; ground-truth checks; sensitivity ranks policy levers + discloses failure regimes; weaknesses follow `Limitation → When → Mitigation`.
- [ ] Deliverable Memo/Letter (if requested): after Evaluation & before References, strictly 1p (or prompt cap), `memoframe` header, **zero formulas**, `fma-doc` anchors intact, anonymous `Team #` signature. If unrequested: zero Memo residue.
- [ ] Zero CJK text, zero `<...>` placeholders, zero `??`, zero GB/T `[J]/[M]` refs, blank PDF author metadata.
