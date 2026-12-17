# APMCM Writing and Formatting Guide

Self-contained writing, layout, and delivery conventions for the Asia and Pacific Mathematical Contest in Modeling (APMCM). Detailed prose craft lives in `skills/_references/writing_craft.md`; official contest rules take precedence.

## Contest Specifications
- **Language**: English only (`lang="en"`). All prose, figure labels, table captions, and appendix code comments must be written strictly in English (`code_comment_lang="en"`).
- **Printable Text Width**: `146.3 mm` (narrower margins: `31.8 mm` left/right). Generate all plots and vector diagrams calibrated to `140–146 mm` width so printed axis ticks and annotations remain >= 8 pt.
- **Page Budget**: Keep the Summary Sheet, Table of Contents, Body, and References within 25 pages; place lengthy tables and complete source code in the appendix/support package.
- **AI Use Statement**: Export as a standalone deliverable inside `产物/AI使用说明/` when required (`ai_statement_mode="standalone_pdf"`); state tool name and version, usage stage, key interaction record, human review, and responsibility boundary.

## Section-by-Section Standards
1. **Summary Sheet**: Deliver a crisp single-page executive summary: problem context and objective, then one paragraph per sub-problem with method, 1-2 key verified numbers with scope/units, and the main judgment; close with validation/robustness, credibility limits, and practical value. No equations, figures, tables, or citations; bold at most 3 items per paragraph; finish with 4-6 keywords.
2. **Introduction & Assumptions**: Clarify mathematical sub-tasks, data cleaning outcomes, and load-bearing modeling assumptions with concrete justifications; state for each sub-problem the difficulty, why a naive approach fails, and the structural choice.
3. **Notations**: Provide a concise symbol table with a separate unit column and clear subscripts matching `shared_symbols.md`.
4. **Model Development & Solution**:
   - Copy verified equations verbatim from `DERIVATION_LEDGER.md`.
   - Lead each equation with a defining sentence ending in a colon; no trailing punctuation on equations; follow immediately with a "where ..." explanation defining new symbols.
   - Anchor every reported number to frozen solver outputs (`mcp_lookup_fact` / `\ResultValue{}`).
   - Present quantitative error metrics, residual checks, and baseline comparisons alongside visual interpretations; interpret results rather than listing numbers.
5. **Sensitivity & Evaluation**: Quantify stability under parameter perturbations (e.g. ±5%/±10%, stress scenarios), include at least one figure, and state applicability boundaries. Strengths need a metric or baseline evidence; discuss objective model limitations and generalizations without defensive apologies.
6. **References & Appendix**: Use only verified bibliography entries from `LITERATURE_LEDGER.json` (authors, title, venue, year required, 8-12 entries) and include clean English-commented code excerpts in the appendix.

## Language Style
- One idea per sentence; every judgment backed by a number or a reason; delete evaluative adjectives without evidence.
- Avoid template phrases (first/second/finally, obviously, in summary), defensive apologies (time-limited, not considered), and workflow or implementation vocabulary.
- Every figure/table must be introduced and interpreted in prose with its claim, mechanism, or magnitude; captions are short noun phrases.
