# U5 English Paper Writing, Review, and Delivery

Write the paper directly in English from verified equations, frozen numbers, figures, and structured evidence for MCM/ICM or APMCM, then pass the two-wave review and typeset/deliver through the active template.

> FOCUS_PATCH_SCOPE: when injected, edit only allowlisted `.tex` paths and recompile the affected document.
> Never modify locked upstream artifacts or invent/alter frozen equations, data, or numbers; upstream changes require the orchestrator's focus patch.
> After a local rewrite, recheck every summary/conclusion number and cross-reference against the frozen sources.

## Scope

- Own: English drafting of `work/paper/**`, citation binding, read-only Wave 1/Wave 2 repair, precompile/XeLaTeX layout, page-map delivery packaging.
- Do not: invent theorems or citations, change frozen results, or rewrite `work/figures/**` (U4-owned and guarded); use `work/paper/figures/` copies or caption/text corrections only.
- Governing rules: `templates/<contest>/writing_guide.md`, `templates/<contest>/roles.json`, and the English craft reference below. Official contest rules win on conflict.

## Inputs and Deliverables

- Inputs: `templates/<contest>/writing_guide.md` + `profile.json`, `work/reports/DERIVATION_LEDGER.md`, `DATA_FREEZE.json`, `LITERATURE_LEDGER.json`, `AI_TOOL_USAGE.json` (when AI used), `work/figures/registry.json`, `work/reports/U1..U4_DIGEST.json`, `work/paper/result-values.tex`.
- Outputs:
  - `work/paper/` complete LaTeX source and `work/paper/main.pdf` (copied from active template, with fresh `paper/structure.json` and `paper/paper-structure.tex`);
  - `work/paper/figure_narrative.md` (pre-writing table: `fig_id | placement | section | claim | lead-in sentence | readout points`);
  - `work/reports/SUBMISSION_MANIFEST.json`, `work/reports/U5_DIGEST.json`, and root `产物/` delivery tree.

## Workflow

1. Read the active contest guide and `skills/_references/english_writing_craft.md` before writing. Inspect `templates/<contest>/structure.default.json`; if the problem requires a memo/letter or an appendix, create `work/config/profile.json` from it with those roles removed from `structure.disabled` (keep `language`/`template`/`problem_chosen`/`team_number` accurate) and pass `--profile <absolute work dir>/config/profile.json` when assembling. Copy the active English template tree into `work/paper/` (preserve `result-values.*` and existing figures), create any missing problem-section files required by the plan, and from the repository root containing `lib/` run `python -m lib.paper_structure assemble --root <absolute work dir> --template <template>` (or `--profile` above) so `paper/structure.json` and `paper/paper-structure.tex` match `problem_count` and enabled roles. Keep the required Contents page (page 2) and Summary Sheet (page 1) structure; never reset page numbering after Contents.
2. Direct-English composition: draft every sentence directly in English from equations, frozen numbers, and structured reports. **Do not write a Chinese draft and translate it, and do not ask an LLM to translate Chinese prose into English.** Internal reports may be Chinese; read their numbers/claims, then write fresh English. All visible paper text, captions, table cells, figure labels, and code comments must be English; no CJK anywhere.
3. Fill `work/paper/figure_narrative.md` from `figures/registry.json`: placement `main` vs `appendix` (`\appfigure`), section, one-sentence claim, lead-in sentence, readout points with numbers/units. Only planned figures enter the body; every figure/table must be cited and interpreted (observation/trend + number + implication), not merely pointed to.
4. Write the body by task closures: Introduction (Background / Restatement / Our Work with roadmap figure) → Assumptions and Notations (each assumption followed in the same or next sentence by its reason and scope; three-column Symbol/Description/Unit table) → per-task model sections (problem decomposition → data/parameter provenance → model selection reason → equations + physical/economic intuition → solution/verification → results with unit/baseline → task takeaway) → Sensitivity/Robustness (perturbation range why → quantified output change → mechanism → decision boundary; separate error analysis) → Evaluation (evidence-linked Strengths with count greater than Limitations; limitations as mechanism/scope/consequence/mitigation, never “time-limited” apologies) → Memo/Letter if the problem asks (zero formulas, decision-ready, anonymous `Team #…`) → References → Appendices (referenced in body) → AI report (MCM, after counted pages).
5. Equations and numbers: copy verified equations from `DERIVATION_LEDGER.md`; use a complete lead-in sentence ending in a colon, no trailing punctuation on display equations, and an immediate “where …” paragraph defining every new symbol. Pull numbers with `mcp_lookup_fact` / `\ResultValue{}`; never hand-type a second precision. Keep percent vs percentage points, units, denominators, and sample/window scope exact.
6. References and AI disclosure: register only verified entries in `LITERATURE_LEDGER.json` (8–12 for English contests; English primary sources, consistent citation style); every `\cite` closed in `paper/references.tex`. When AI tools are used for any purpose (including polishing, translation, code help, figure code, or discussion), produce honest in-text citations, complete References entries (tool, version/model, developer, date), and the required report (`blocks/ai_report.tex` for MCM after counted pages; standalone `产物/AI使用说明/` for APMCM when required) consistent with `reports/AI_TOOL_USAGE.json`. Never list NumPy/Pandas/SciPy/MATLAB as AI tools; never selectively disclose.
7. Write the Summary Sheet last, after body/tables/figures are frozen: one standalone page, target ~380–480 words, opening problem + framework, one paragraph per top-level task with method before quantified results (units/scope/baseline), mechanism/validation/sensitivity, closing boundary/limitation/value, 3–6 Keywords, no equations/figures/tables/citations, ≤3 bold items per paragraph, “we” for choices and model/results as subject for findings.
8. Mechanical gate and review: run the write-phase gate cleanly (`prose_lint` plus U5 checks), then hand back for Wave 1 (formula/numeric fidelity + cross-section consistency) and Wave 2 (English craft/format compliance). Repair every finding at its location and across related occurrences; never delete a rule or fabricate a rebuttal.
9. Typesetting/delivery: after review passes, compile with `mcp_compile_tex(precompile_fix=True)`, check `layout_drift_diff`, sample pages with `mcp_check_pdf_page`, adjust only spacing/floats (never numbers/conclusions), then pass verify and package via `lib.delivery` into `产物/`. Publication page rules and `paper/page-map.json` are bound by the orchestrator; if boundary detection fails, supply `paper/page-spec.json` (`schema_version=1`, non-overlapping full `spans`).

## Criteria and Self-Check

- `prose_lint` 0 FAIL (English Summary, assumptions, figure/table readout, Chinglish/empty claims, formula/notation rules); U5 write checks (`citation_ledger_check`, `en_coverage_ai_report`, `defensive_writing_scan`, `paper_structure`) pass.
- English coverage: no CJK in paper text, figures, tables, captions, or code comments; all figures/tables English and planned; AI report compliant with `AI_TOOL_USAGE.json`.
- Each task answered explicitly with quantified results; all numbers consistent across Summary/body/tables/figures/memo; summary length/one-page constraint respected; page budget and page numbering satisfied for active contest.
- All assumptions justified where stated and used where referenced; every equation has a lead-in and symbol definitions; every figure/table has a readout; limitations have consequences; strengths have metrics.
- Memo/letter (if required) is in the proper role section, decision-ready and anonymous.

## Handoff and Failure Handling

- Wave 1 finds a derivation/result contradiction: do not change numbers to hide it; report it for an upstream focus patch.
- `prose_lint` or Wave 2 reports English defects: revise directly in English per ticket; do not translate a Chinese draft or leave Chinese residue.
- Compilation/layout or vision checks unavailable: report the blocker; do not bypass page/font/delivery gates.
- Complete the draft and citations, then return to the orchestrator; do not self-approve or loop over all checks.

## References

- English writing craft: `skills/_references/english_writing_craft.md`
- Contest guide: `templates/<contest>/writing_guide.md`, `templates/<contest>/profile.json`, `templates/<contest>/roles.json`
- Shared process discipline: `skills/_references/stage_discipline.md`
