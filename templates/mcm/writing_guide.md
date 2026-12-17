# MCM/ICM Writing and Formatting Guide

Self-contained writing, structural, and delivery conventions for the Mathematical Contest in Modeling (MCM/ICM). Detailed prose craft lives in `skills/_references/writing_craft.md`; official contest rules take precedence on any conflict.

## Contest Specifications
- **Language**: English only (`lang="en"`). Every section, table header, figure label, caption, equation annotation, and appendix code comment must be in English (`code_comment_lang="en"`) to prevent missing-glyph errors during XeLaTeX compilation.
- **Printable Text Width**: `159.3 mm` (A4/Letter with 1-inch margins). Full-width figures target `150 mm`; side-by-side pairs target `74 mm` each with printed text >= 8 pt.
- **Page Budget**: Total counted paper (Summary Sheet, Contents, Body, References, Appendices) must stay strictly within 25 pages.
- **AI Use Statement**: Embedded inside the paper (`ai_statement_mode="in_paper"`, `blocks/ai_report.tex` appended after the counted paper per official rules). Do not create a standalone `产物/AI使用说明/` folder.

## Section-by-Section Standards
1. **Summary Sheet (Page 1, Standalone)**:
   - Open with a concise hook stating the decision problem and overall modeling architecture.
   - Present task-by-task findings: for each sub-problem one paragraph with the model/method, one or two key quantified results with scope/units, the key validation or sensitivity finding, and a clear judgment.
   - Close with a paragraph on validation/robustness, credibility limits (including what is not identifiable), and practical value; do not turn it into an outlook.
   - Use no equations, figures, tables, or citations; bold only model names, key numbers, or conclusion words (at most 3 per paragraph, never whole sentences); finish with 4-6 targeted keywords.
2. **Introduction & Problem Analysis**: Reframe the real-world prompt into coupled mathematical objectives, constraints, and data characteristics; include an overall workflow diagram. For each sub-problem state the difficulty, why a naive approach fails, and the structural choice.
3. **Assumptions & Justifications**: Limit to 4-7 load-bearing assumptions; pair every assumption with a 1-2 sentence justification explaining physical realism and mathematical impact; each assumption must be referenced where it is used.
4. **Notations**: List core symbols, definitions, and SI units in a clean three-line table (`booktabs`); one column for units.
5. **Model Formulation & Solutions**:
   - Transcribe verified equations directly from `DERIVATION_LEDGER.md` without re-deriving.
   - Lead into each equation with a defining sentence ending in a colon; never put punctuation at the end of a display equation; follow it immediately with a "where ..." paragraph defining every new symbol.
   - Pull all quantitative metrics via `mcp_lookup_fact` or `\ResultValue{}` macros so numbers match across Summary, Body, Tables, and Figures.
   - Compare primary models against simple baselines on identical splits/constraints; interpret results (main reading vs baseline, mechanism, answer to the question) rather than listing numbers.
6. **Sensitivity Analysis, Strengths & Weaknesses, and Memo**:
   - Report OAT perturbation elasticities (e.g. ±5%/±10%), global sensitivity or Monte Carlo convergence, and stress scenarios; include at least one figure; state which parameters are sensitive and where conclusions remain valid.
   - Strengths must cite a metric, residual magnitude, baseline gain, or reproducibility evidence; frame limitations objectively as boundary conditions and concrete extensions rather than apologetic excuses.
   - If the problem requests a policy memo or letter, place it in its dedicated role section with executive tone.
7. **References & Report on Use of AI**: Cite only verified entries registered in `LITERATURE_LEDGER.json` (8-12 scholarly sources); every entry needs authors, title, venue, and year. Include the AI tool entry in the required format (tool name, version/model, developer, date). Complete the in-paper AI Use Report honestly and concretely (tool, purpose, interaction record, human review).

## Language Style
- One idea per sentence; every judgment backed by a number or a reason; delete evaluative adjectives without evidence.
- Avoid template phrases (first/second/finally, obviously, in summary), defensive apologies (time-limited, not considered), and workflow/implementation vocabulary (workbook, ledger, solver pipeline, repair ticket).
- Every figure/table must be introduced and interpreted in prose with its claim, mechanism, or magnitude; captions are short noun phrases, not sentences or reading lists.
