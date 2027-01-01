## U5-EN-08 Deliverable Documents (memo / letter / article / brief / flyer / guidance)

Enabled ONLY when listed in `outline.requested_documents` (aligned with `TASK_CONTRACT.paper_document`); otherwise disabled and omitted from `paper-structure.tex` with zero residual Memo text. Placement is fixed: **after Model Evaluation and Further Discussion, before References**, each starting on its own page (`\clearpage`) with continuous page numbering.

Anchors (MANDATORY for PDF checks and preflight): wrap each document file between `\DocumentStart{id}` and `\DocumentEnd{id}` (defined in `macros.tex`, producing named destinations `fma-doc-<id>-start` and `fma-doc-<id>-end`). `publication/checks.py` and `lib/publication/preflight.py` verify these named destinations, page bounds (`min_pages`/`max_pages`) and non-overlap.

Per-type structure and rules:
| Type | Heading example | Structure | Constraints |
|---|---|---|---|
| `memo` | `Memorandum: <action subject>` | To / From `Team #…` / Date / Subject → recommendation with key finding → phased actions → risks/boundary | 4–6 paragraphs (or I–VI sections); zero formulas; actor/threshold/timeline/cost/KPI/rollback |
| `letter` | `Letter to the <Audience>` | Salutation → situation & core recommendation → supporting evidence → requested action → anonymous signature | Zero formulas; audience-appropriate tone; sign `Sincerely, Team #…` |
| `article` | `<Public headline>` | Lead → findings and how measured → public implications → limits | Public readership; zero formulas; scientifically accurate |
| `brief` | `Policy Brief: <Topic>` | Problem → key findings (numbers) → recommendations → implementation/cost | 1–2 pages typical; crisp bullets allowed with narrative |
| `flyer` | `<Flyer title>` | Headline → 2–3 key numbers → call to action → Team # footer | Visual; zero formulas; no personal contact/name |
| `guidance` | `Guidance for <Audience>` | Context → stepwise procedure → thresholds/cautions → boundary | Operational; zero formulas |

All documents:
- Contain **ZERO formulas** (`$…$`, `equation`, `align`, `\[…\]` are hard FAIL in lint) — express relations in plain words and numbers.
- Numbers match Summary and body (use `\ResultValue{}`); never introduce new unverified figures or undefined abbreviations.
- Anonymous throughout: `Team #\TeamNumber` only — never real names, school, advisor, email or ZCode developer labels.

## U5-EN-09 References, Appendix & Report on Use of AI

### References (project policy ≤1 page is separate from official rules)
- **Style**: choose ONE English style and apply consistently — IEEE-like numeric (`A. A. Author and B. B. Author, "Title," \emph{Journal}, vol. X, no. Y, pp. xx--yy, Year.`), APA-like author-year (`Author, A. A., & Author, B. B. (Year). Title. Journal, Vol(Issue), pages.`), or Chicago-like. **Never use GB/T tags `[J]`, `[M]`, `[C]`** — English reference lint flags them (advisory by default, FAIL if `references_gbt_fail: true` in project config) and suggests replacements.
- Count 8–12 is advisory only; every external data/figure/code/model claim carries a `\cite` closed in `references.tex`, and every `\bibitem` should be cited (checked by reference lint).
- **Project policy: References ≤ 1 page (`project policy: References ≤1 页`)** — a configurable project rule, NOT a COMAP official page rule (APMCM does not inherit this cap). Plan `page_budget.references: 1` before writing, keep `\ResultValue`-independent compact entries, and verify with post-compile `preflight` EARLY. If over 1 page, cut weak/redundant/unrelated sources or merge citations — never shrink font size, margins or line spacing.
- AI tools (when used) appear in References with tool name, version/model, real developer organization and date; never list NumPy, Pandas, SciPy, Matplotlib or MATLAB as AI tools.

### Appendix (optional, counts toward 25 pages in MCM)
- Reference every appendix from the body (`see Appendix A`); keep figure/table numbering and captions complete.
- Code appendices ARE allowed and encouraged inside the PDF (this does not mean uploading separate program files in the paper PDF): show **20–40 key lines** per listing with a caption and a short note on what it verifies — never dump whole repositories or raw data files.

### Report on Use of AI (MCM `blocks/ai_report.tex`, uncounted pages after `\markcountedlastpage`)
- Mandatory when AI tools were used (`ai_report_issues` hard checks: after counted pages, `\aireport` macro start, English-only, anonymous, tools listed in `AI_TOOL_USAGE.json` all present and cited in References, human verification stated, honest query/interaction examples). `content_issues` also checks that `ai_statement` is enabled in `structure.json` and not disabled even if AI was declared.
- Six-part skeleton: (1) Yes/No declaration + one-sentence scope; (2) tool table (developer, version/model, date range, link); (3) overview by paper stage; (4) per-stage record of what was adopted/rejected/modified; (5) 2–3 de-identified real interaction examples (never copied official sample prompts or invented); (6) human contribution and verification statement. Match honesty intensity (Light / Moderate / Extensive) to `AI_TOOL_USAGE.json`.

## U5-EN-10 Figures & Tables Prose

Three-part pattern for every float: lead-in with `\cref{fig:...}` → float with short caption → **readout sentence** giving observation/trend + key number/unit + implication.
- Never write a bare pointer sentence (`Figure 3 shows the results.`) without numbers or a mechanism claim.
- Every figure and table must be referenced from the body (`\cref` or `\ref`); no orphan floats, no re-listing every cell already in a table.
- Captions: short noun phrases or a single concise takeaway; axes and legend labeled with units; report sample size, uncertainty bars/CI and failed scenarios where relevant; three-line tables without vertical bars.
