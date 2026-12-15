# MCM/ICM Writing and Formatting Guide

Self-contained writing, structural, and delivery conventions for the Mathematical Contest in Modeling (MCM/ICM).

## Contest Specifications
- **Language**: English only (`lang="en"`). Every section, table header, figure label, caption, equation annotation, and appendix code comment must be in English (`code_comment_lang="en"`) to prevent missing-glyph errors during XeLaTeX compilation.
- **Printable Text Width**: `159.3 mm` (A4/Letter with 1-inch margins). Full-width figures target `150 mm`; side-by-side pairs target `74 mm` each with printed text >= 8 pt.
- **Page Budget**: Total counted paper (Summary Sheet, Contents, Body, References, Appendices) must stay strictly within 25 pages.
- **AI Use Statement**: Embedded inside the paper (`ai_statement_mode="in_paper"`, `blocks/ai_report.tex` appended after the counted paper per official rules). Do not create a standalone `产物/AI使用说明/` folder.

## Section-by-Section Standards
1. **Summary Sheet (Page 1, Standalone)**:
   - Open with a concise hook stating the decision problem and overall modeling architecture.
   - Present task-by-task findings with bolded model names, exact frozen quantitative results, and key validation/sensitivity metrics.
   - Close with 4–6 targeted keywords and highlight actionable takeaways.
2. **Introduction & Problem Analysis**: Reframe the real-world prompt into coupled mathematical objectives, constraints, and data characteristics; include an overall workflow diagram.
3. **Assumptions & Justifications**: Limit to 4–7 load-bearing assumptions; pair every assumption with a 1–2 sentence justification explaining physical realism and mathematical impact.
4. **Notations**: List core symbols, definitions, and SI units in a clean three-line table (`booktabs`).
5. **Model Formulation & Solutions**:
   - Transcribe verified equations directly from `DERIVATION_LEDGER.md` without re-deriving.
   - Pull all quantitative metrics via `mcp_lookup_fact` or `\ResultValue{}` macros so numbers match across Summary, Body, Tables, and Figures.
   - Compare primary models against simple baselines on identical splits/constraints.
6. **Sensitivity Analysis, Strengths & Weaknesses, and Memo**:
   - Report OAT perturbation elasticities, global sensitivity or Monte Carlo convergence, and stress scenarios.
   - Frame limitations objectively as boundary conditions and concrete extensions rather than apologetic excuses.
   - If the problem requests a policy memo or letter, place it in its dedicated role section with executive tone.
7. **References & Report on Use of AI**: Cite only verified entries registered in `LITERATURE_LEDGER.json` (8–12 primarily English scholarly sources). Complete the in-paper AI Use Report honestly and concretely.
