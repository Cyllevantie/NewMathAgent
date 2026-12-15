# APMCM Writing and Formatting Guide

Self-contained writing, layout, and delivery conventions for the Asia and Pacific Mathematical Contest in Modeling (APMCM).

## Contest Specifications
- **Language**: English only (`lang="en"`). All prose, figure labels, table captions, and appendix code comments must be written strictly in English (`code_comment_lang="en"`).
- **Printable Text Width**: `146.3 mm` (narrower margins: `31.8 mm` left/right). Generate all plots and vector diagrams calibrated to `140–146 mm` width so printed axis ticks and annotations remain >= 8 pt.
- **Page Budget**: Keep the Summary Sheet, Table of Contents, Body, and References within 25 pages; place lengthy tables and complete source code in the appendix/support package.
- **AI Use Statement**: Export as a standalone deliverable inside `产物/AI使用说明/` when required (`ai_statement_mode="standalone_pdf"`).

## Section-by-Section Standards
1. **Summary Sheet**: Deliver a crisp single-page executive summary covering problem context, each sub-problem's methodology, verified numerical outcomes, sensitivity robustness, and 4–6 keywords.
2. **Introduction & Assumptions**: Clarify mathematical sub-tasks, data cleaning outcomes, and load-bearing modeling assumptions with concrete justifications.
3. **Notations**: Provide a concise symbol table with units and clear subscripts matching `shared_symbols.md`.
4. **Model Development & Solution**:
   - Copy verified equations verbatim from `DERIVATION_LEDGER.md`.
   - Anchor every reported number to frozen solver outputs (`mcp_lookup_fact` / `\ResultValue{}`).
   - Present quantitative error metrics, residual checks, and baseline comparisons alongside visual interpretations.
5. **Sensitivity & Evaluation**: Quantify stability under parameter perturbations and discuss objective model strengths, boundaries, and generalizations without defensive apologies.
6. **References & Appendix**: Use only verified bibliography entries from `LITERATURE_LEDGER.json` and include clean English-commented code excerpts in the appendix.
