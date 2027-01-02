## U5-EN-02 Summary Sheet (Page 1, Deductive BLUF Storytelling)

The Summary Sheet is the single highest-leverage page in an MCM/ICM submission (judges decide whether a paper enters O/F contention here within 90 seconds). Write it **LAST**, strictly inside **1 physical page** (~380–480 words), using **Deductive BLUF** structure:

1. **Paragraph 1 — Real-World Hook & Unifying Framework (2–3 sentences)**:
   - Open with the concrete, high-stakes tension or counter-intuitive challenge (97% of O-award papers open with real-world stakes — NEVER `"With the rapid development of..."` or `"This paper solves Task 1 to Task 4"`).
   - Immediately name our unifying framework and explain in plain English what it integrates.
2. **Body Paragraphs (2–4 thematic blocks) — Insights & Quantified Evidence First**:
   - Organize around our 2–4 thematic models (NOT a mechanical `"For Task 1... For Task 2... For Task 3..."` laundry list!). Every prompt task must remain clearly identifiable via its model/domain label and its **own distinct quantified metrics** (`\ResultValue{...}` + unit + baseline/scope).
   - Put the **headline finding or structural discovery first**, followed immediately by the method that established it and its real-world scale interpretation (e.g., *"limiting peak visitors to **13,993/day (~5 cruise ships)** cuts infrastructure strain by **28.4%** while preserving **94.1%** of local tourism revenue"*).
   - Use active voice (`We develop...`, `Our model reveals...`) and crisp visual scanning cues (bold key model names, headline figures, and bottom-line verdicts — ~12–22 short bold spans across the page, never bolding entire sentences).
3. **Final Paragraph — Verification, Policy Priorities & Operating Boundary**:
   - Report the highest-impact policy/parameter levers from sensitivity analysis, ground-truth validation agreement, and the explicit operating boundary where recommendations hold (`closing_boundary`).
4. **Keywords**: 3–6 domain + methodological keywords at the bottom matching `outline.summary_plan.keywords`.

Hard & advisory gates:
- **Hard (FAIL)**: fits strictly on physical page 1; every chapter/task identifiable; distinct `\ResultValue` keys matching frozen registry (zero metric cloning!); zero equations (`$...$`), figures, tables, `\cite`, `\ref`, or `\cref`; zero Chinese characters; `Keywords:` line present.
- **Advisory**: ~380–480 words target; concrete opening tension; explicit closing boundary & action priority.

## U5-EN-03 Introduction & Section 1.1 Background Visual (Target 1.5–2.2 Pages)

- **1.1 Problem Background**:
  - Open with vivid, concrete domain stakes and the exact decision gap in 2–3 tight paragraphs (no macro-history clichés, no verbatim prompt copy).
  - **Authentic Background Visual (72% of O-award papers)**: When U1 fetched and U4 approved a real-world open-licensed photograph (from Wikimedia Commons / NASA / Openverse, saved via `figures/registry.json`), insert it here with `\paperfigure` and **cite its license/source in `references.tex` (`\cite{...}`)** so the reader visually grasps the physical system immediately. For abstract problems or offline runs, insert U4's 2.5D domain conceptual diagram (never an algorithm flowchart in Section 1.1).
- **1.2 Restatement of the Problem**:
  - Synthesize the prompt's scattered requirements into concise analytical goals and stakeholder deliverables in your own words, showing clearly how all prompt tasks map onto our 2–4 thematic chapters.
- **1.3 Our Work**:
  - Present the named unifying framework in one crisp narrative paragraph explaining how outputs flow from Model I → Model II → Model III → Policy/Memo, paired with a full-width workflow/architecture figure (`fig_roadmap` / `fig_framework`). Avoid bullet-list repetition of the TOC.

## U5-EN-04 Assumptions, Justifications & Notation (Target 1.0–1.8 Pages Combined)

- **Front-matter budget discipline**: Front Matter (Introduction + Assumptions + Notations) MUST stay **≤ 5.0 pages** (target **2.8–4.2p**). Whenever global symbols are compact (≤ 18 core symbols), set `outline.assumptions_notations_layout = "merged_section"` and place `\subsection{Notations}` inside `sections/2_assumptions.tex` to save ~1.5 pages for core modeling!
- **Structured Assumptions (`\assumptionitem`)**: Use 4–7 load-bearing modeling assumptions formatted via:
  ```latex
  \begin{enumerate}[label=\textbf{Assumption \arabic*.},leftmargin=*]
    \assumptionitem{State the concrete physical/behavioral simplification.}{Cite empirical evidence, physical law, or literature justifying why it holds at this scale, and specify which model chapter relies on it.}
  \end{enumerate}
  ```
  Never write vacuous filler like *"We assume the official dataset is accurate and reliable."*
- **Global Notations Table**: Clean booktabs three-line table (`Symbol | Description | Unit`) listing ONLY globally reused symbols (local variables are introduced inline at first use). If a complex multi-physics model requires > 25 symbols, list the top 12–15 core symbols here and place the full dictionary in an Appendix table (remembering appendices count toward 25p).
