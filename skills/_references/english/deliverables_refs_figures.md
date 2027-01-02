## U5-EN-08 Deliverable Documents (Memo / Letter / Brief / Article / Flyer / Guidance)

Enabled ONLY when listed in `outline.requested_documents` (aligned with `TASK_CONTRACT.paper_document`); otherwise disabled and omitted with zero residual Memo text. Placement is fixed: **after Model Evaluation and before References**, starting on its own page (`\clearpage`) with continuous page numbering. Target **strictly 1.0 page** (or the prompt's explicit page cap).

Anchors & visual framing (MANDATORY):
- Wrap each deliverable file between `\DocumentStart{id}` and `\DocumentEnd{id}` (produces named destinations `fma-doc-<id>-start` and `fma-doc-<id>-end` verified by `preflight.py`).
- Format Memoranda, Policy Briefs, and Letters using the built-in visual header frame `\begin{memoframe}{<Audience>}{Team \#\TeamNumber}{<Date>}{<Action-Oriented Subject>} ... \end{memoframe}` (or `letterframe`).

Executive register rules (non-negotiable):
- **ZERO mathematical formulas**: `$...$`, `equation`, `align`, `\[...\]`, Greek variable names, and algorithmic jargon are **hard FAIL** (`[MCM-O-05]`).
- **Stakeholder translation**: Round precision model numbers into memorable executive targets (while remaining consistent with Summary/body `\ResultValue` figures), use the recipient's domain vocabulary, and structure actions by **Priority → Owner → Timeline → Expected Impact/Cost → Monitoring KPI → Rollback Trigger**.
- **Strict anonymity**: Sign `Team #\TeamNumber` only — never personal names, universities, advisors, or emails.

## U5-EN-09 References, Appendix & Report on Use of AI

### References (Project Policy ≤ 1 Page; Strict English Format)
- **Style**: Apply ONE clean English citation format consistently — IEEE-like numeric (`A. A. Author and B. B. Author, "Title," \emph{Journal}, vol.~X, no.~Y, pp.~xx--yy, Year.`), APA, or Chicago. **Chinese GB/T tags `[J]`, `[M]`, `[C]` are hard FAIL (`WRITE-E12`).**
- **Citation closure**: Cite every external data source, literature model, and **open-licensed Section 1.1 background photo** with `\cite{...}`, and ensure every `\bibitem` is cited in the text. Count 8–12 is advisory (O-award median ~8–11).
- **Project policy `References ≤ 1 page`**: Caught early by `preflight.py`. Never shrink body fonts or margins; if over 1 page, trim redundant/weak sources or consolidate same-vendor AI tool entries (template sets `\referencesfont` cleanly inside `thebibliography`).
- **AI tool citations**: List AI tools used (model/version, developer, access date) in References; NEVER list NumPy, Pandas, SciPy, Matplotlib, or MATLAB as AI tools.

### Appendix (Optional, Default Disabled — Counts Toward 25 Pages!)
- In MCM/ICM, appendices **count inside the 25-page ceiling**. Keep Appendix disabled (`0p`) by default unless high-value supplemental tables, extended symbol dictionaries, or short 20–40 line core algorithm snippets genuinely add value within the 25-page budget.
- **Never demote core modeling or sensitivity figures to the Appendix** while body headroom exists. **Never list internal verification/audit/gate scripts** (`validate_results.py`, `audit_constraints.py`, `knife_edge*.py`, `compute_receipts.py`, `register_metrics.py`, `freeze_results.py`, `check_robustness.py`, `verify_freeze.py`).

### Report on Use of AI (`blocks/ai_report.tex`, Uncounted Pages After Page 25)
- Starts with `\aireport` (marks `CountedLastPage`, switches to `\pagestyle{empty}`, uncounted).
- Mandatory whenever AI tools were used: six-part structure covering (1) Yes/No declaration + scope, (2) tool table matching `AI_TOOL_USAGE.json`, (3) stage overview, (4) per-stage adopted/rejected/modified log, (5) 2–3 authentic de-identified interaction records, (6) human verification statement.

## U5-EN-10 Figures & Tables Prose

Every figure and table uses the 3-beat visual storytelling loop:
**Forward signpost (`\cref{fig:...}` / `\cref{tab:...}`) → Crisp float with takeaway-oriented caption → Quantitative prose readout (trend + exact numbers/units + mechanism/decision meaning)**.
- Never write bare pointer sentences (`Figure 3 shows the results.`) — hard FAIL `WRITE-E09`.
- Use `\paperfigure`, `\paperfigurepair` (for side-by-side compact plots), 5-arg `\threelinetable`, or 6-arg `\notedtable` (booktabs three-line style, zero vertical bars). Every figure in `outline.json` and `figures/registry.json` selected for the paper must be inserted and discussed; check `coverage_issues` so no raw `\includegraphics` or `\begin{table}` leaks Chinese text or missing files.
