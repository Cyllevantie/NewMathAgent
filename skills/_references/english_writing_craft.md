# English Contest Paper Writing Craft (MCM/ICM and APMCM)

This reference governs U5 for English-contest papers (`mcm`, `apmcm`). It is loaded only for English contests. Official contest rules take precedence over this file; the contest `writing_guide.md` and `writing_craft.md` supply the template mechanics. Evidence below is distilled from cross-source empirical and official analyses of MCM/ICM Outstanding (O) papers, COMAP judges' commentary, GAIMME, and award-winner writing guides.

## 1. Direct-English rule (non-negotiable)

- Write every paper-facing sentence directly in English from equations, frozen numbers, figures, and structured digests. Do **not** draft the paper in Chinese and translate it, and do not ask an LLM to translate a Chinese draft. Chinese-then-English pipelines produce translationese, wrong articles, inflated adjectives, and event-order narration.
- Internal reports (`reports/*.md`, `reports/*.json`) may remain Chinese; treat them only as evidence. Read numbers, equations, constraints, and claims from them, then compose the English claim yourself.
- All visible text in `paper/**/*.tex`, figure PDFs, table cells, captions, axis labels, legends, headers, and appendix code comments must be English (`lang="en"`, `code_comment_lang="en"`). No CJK characters anywhere in paper-facing files.
- Never copy sentences, sentence frames, or distinctive phrases from past O papers or from this file. Learn information order and argument structure; rewrite every sentence around your own model and results.
- Remove every placeholder (`<...>`, `TODO`, `TBD`, template example prompt) before the write gate. The paper must be deliverable as-is.

## 2. What judges reward (O vs M evidence)

Comparisons below are descriptive statistics from large O/M corpora, not scoring formulas. The largest O–M gaps are **adjacency of claim and evidence**, not merely mentioning a topic:

- Assumption immediately followed by its reason: O 60.0% vs M 23.7% (+36.3 pp). Put the justification in the same sentence or the very next sentence.
- Summary contains decimal results: O 71.2% vs M 50.0%. Report numeric results with 2–4 significant digits and units.
- Summary names a mechanism: O 62.0% vs M 44.7%; Summary states why the method was chosen: O 66.3% vs M 55.3%; Summary includes an explicit condition/scope: O 19.0% vs M 5.3%.
- Figure reference followed by a readout (trend, number, comparison): O 57.6% vs M 47.4%. A bare “Figure 1 shows the result” is not a readout.
- Sensitivity perturbation followed by its effect on output/decision: O 89.8% (pair-level). Mentioning “sensitivity” without a perturbation size and a quantified change does not separate O from M.
- Limitation followed by its consequence; recommendation followed by its reason; method choice followed by its reason; data operation followed by its handling explanation; symbol followed by its meaning.
- O papers almost always include Background, assumptions, limitations, strengths and a conclusion-like statement (O and M are nearly equal on presence). The difference is that O papers attach the reason, number, scope, or consequence immediately.

Writing consequences:

- Every paragraph should end with an inference or takeaway sentence supported by the evidence above it; a “Therefore/These results indicate…” sentence belongs at the end, not only at the start.
- Use concrete nouns and numbers instead of evaluative adjectives. Delete “very robust”, “good accuracy”, “excellent performance”, “obviously”, “significantly better” unless the same sentence gives a number, baseline, or test.
- Do not confuse percent with percentage points: 84.2% to 91.5% is +7.3 percentage points (relative +8.7%). Report units and denominators.
- Distinguish estimated vs observed, feasible vs best found vs proven optimal, correlation/consistent-with vs causation, in-sample vs strictly out-of-sample.

## 3. Compliance boundaries

- **MCM/ICM**: 25 counted pages include Summary Sheet, required Table of Contents, body, references, appendices and any code. The Report on Use of AI is appended after the counted pages and is not counted; do not reset page numbering after the Contents page. Page 1 is the Summary Sheet; page 2 is the Contents page. Use 12 pt text, English only, and anonymous authorship (only Team # control number; no names, school, advisor, logo, email, or file metadata identity). If the problem asks for a memo/letter, include it as a distinct deliverable.
- **APMCM**: page 1 is the Summary Sheet (within one page), page 2 is the required Table of Contents, body (including references) within 25 pages, appendix/support package unlimited. Keep visible text English. Follow the template's submission naming; standalone AI statement goes in `产物/AI使用说明/` when required.
- **AI disclosure**: if any generative AI was used for translation, polishing, code help, literature clues, figure code, or model discussion, it must be disclosed truthfully with (a) in-text citation, (b) complete entry in References (tool, version/model, developer, date), and (c) the required report block/section; MCM places the report after the counted pages. Match the disclosed intensity (Light/Moderate/Extensive) to actual use records. Do not list NumPy, Pandas, SciPy, or MATLAB as AI tools. If no generative AI was used, omit the report and declare No in the submission form. Selective disclosure or invented interaction records are disqualifying risks.
- **Anonymous**: no personal names, school, team member names, advisor, logo, or email in the paper, figures, appendix, acknowledgements, memo signature, or PDF metadata. Use `Team #<ControlNumber>` only.
- **Citations**: cite only verified entries registered in `LITERATURE_LEDGER.json`; every citation must have a matching reference entry; keep one style consistently; cite external data, code, images, and claims. Do not copy O-paper prose; plagiarism is a disqualification risk.

## 4. Summary Sheet (highest-leverage page)

Treat the Summary Sheet as a standalone, self-contained executive document that a judge can understand without the body.

Length and density:

- Occupy about one full page; empirical O medians are roughly 380–480 words (2026 shorter and denser than earlier years). Do not cut results to hit an outdated 200–300 word target; never exceed one page.
- Include 3–6 Keywords on a separate line (model abbreviations, algorithm names, domain/decision terms) consistent with the model names in the body.
- No display equations, figures, tables, citations, or cross-references. No undefined abbreviations.

Required information order (adapt, do not copy):

1. Opening (about 40–60 words): one concrete problem tension/decision context, then the scoping of the mathematical problem and the unified framework. Do not open with “With the rapid development of society…” or “This paper will solve…”.
2. One paragraph per top-level task: task-specific model/method (named or abbreviated) → why this method fits (short justification, e.g. data scale, mechanism, comparison with rejected baseline) → one or two key quantified results with units, scope, and baseline comparison → key validation/sensitivity finding and judgment answering the question. Put the method before the numeric result in the sentence/paragraph (about 97% of O summaries do).
3. Closing paragraph: validation/robustness with concrete perturbation or test evidence, credibility boundary/limitation (including what is not identifiable), and practical value. Do not end with a vague future-work outlook.
4. Use “we/our” for modeling choices (e.g., “We formulate…”, “We calibrate…”) and use the model/results as subject for findings (“The model predicts…”, “Results show…”). Avoid opening the first sentence with “we”; avoid first-person singular “I”.
5. Bold at most three items per paragraph (model name, key number, conclusion word); never bold a whole sentence. Prefer plain prose with clear signposting over mechanical “Firstly/Secondly/Finally”; explicit task labels are also acceptable.
6. Check numbers: every result must match the body, tables, figures, memo, and frozen registry; percent vs percentage points; units and denominators; 2–4 significant digits.

Five acceptable organizations (choose one and keep it consistent):

- Model-name blocks: organize by named models/modules when models build on each other.
- Task-number mapping: one paragraph per task (“For Task 1…” / “Problem 1…”), easiest for judges to locate deliverables.
- Sequential signposts: explicit sequence words are allowed; do not ban “Firstly” mechanically, but prefer task/model labels in current papers.
- Embedded subheadings: only if they fit on the one page and improve scanning.
- Named framework: give a short framework acronym only when natural and use the same names in the body and figures.

Summary checklist:

- [ ] Fits on page 1 in one page; 3–6 keywords; no formulas/figures/tables/citations/cross-references; no undefined abbreviations.
- [ ] Opening states a concrete problem tension and the overall framework in 2–3 sentences (not a generic background or “This paper will solve…”).
- [ ] Every top-level task has its own method + 1–2 quantified results with units/scope/baseline + judgment; no task is missing.
- [ ] Method appears before numbers; at least several results use decimals or percentages with explicit baselines; percent vs percentage points correct.
- [ ] Model choice has a reason; mechanism/assumption/limitation has scope or consequence; validation/sensitivity gives perturbation or test size and effect, not just “robust”.
- [ ] Closing gives boundary/limitation and practical value, not an outlook; logical transitions link tasks/models.
- [ ] Uses “we/our” for choices and model/results as subject for findings; first sentence avoids “we” and no “I”.
- [ ] Bold ≤3 items per paragraph (never whole sentences); paragraphs balanced; readable on one page.
- [ ] Every number identical to body/tables/figures/memo/frozen registry; no copied O-paper wording.

## 5. Paper architecture and section moves

Official rules specify content obligations, not a single mandatory chapter-name template. Two–three heading levels are enough; never create a four-level numbered hierarchy. Keep the structure that makes each task's evidence chain easy to find:

1. **Summary + Contents** (MCM/APMCM; Contents required, page 2; two-level entries are enough).
2. **Introduction**
   - Background: one concrete decision setting and the gap/tension; avoid generic “rapid development” openings; a background figure should let the reader recognize the object (not an algorithm flowchart).
   - Restatement: for each top-level task, state action + criterion + required output in your own words (do not copy the prompt).
   - Our Work: one-paragraph roadmap plus a full-width workflow/dependency figure; state inputs/outputs between tasks.
   - Optional literature paragraph: “prior work → unmet assumption/feature → what we add” in 80–120 words; do not write a chronology.
3. **Assumptions and Notations**
   - State 4–7 (MCM guide) load-bearing assumptions; each item: assumption + same/next-sentence justification (data evidence, mechanism, or measured magnitude) + scope/where used + effect if violated. Avoid empty assumptions such as “data are accurate” or “no accidents happen”.
   - Use “Assumption N” labels and reference them where used in the model (“By Assumption 2…”), not only in the list.
   - Notations: a clean three-line table with Symbol / Description / Unit; one symbol one meaning; dimensionless unit written as “–” or “dimensionless”; define every symbol before or at first use.
4. **Per-task model sections (core of the paper)**
   - Name each top-level task section after its model/task (e.g., “Task 1: … Model” or “Model for Task 1: …”). Keep each task closed: Problem decomposition → data/parameter provenance → model selection reasons → equations and intuition → solution procedure/verification → results table/figure readout → task-level takeaway.
   - Data/parameter provenance: state source, time window, sample size, preprocessing, units, calibration/estimation method, and uncertainty. Data processing belongs where the data are first substantively used; later tasks refer back instead of re-describing.
   - Model selection: explain why this model fits (structure, data scale, mechanism, or comparison with rejected alternatives). When adapting a literature model, state four things: why this model, what assumption/term changed, what value was added, and how notation was adapted.
   - Equations: transcribe verified equations verbatim from `DERIVATION_LEDGER.md`; lead with a complete sentence ending in a colon; no punctuation after a display equation; follow immediately with a “where …” paragraph defining every new symbol; use words for logical relations and do not start a sentence with a math symbol; cite equations by number.
   - Solution: state solver/algorithm, discretization, stopping/convergence criteria, complexity/scale, and verification (residual, conservation, mesh/time-step refinement, constraint satisfaction, baseline comparison). Do not dump software logs.
   - Results: each result sentence gives value + unit + comparison/baseline + interpretation/mechanism + answer to the question. Do not only list numbers from a table/figure.
5. **Sensitivity, Robustness, and Error Analysis**
   - Four-step move: parameter and realistic perturbation range with reason (e.g., measurement error, policy range) → effect on output/decision with numbers (e.g., “±10% changes cost by at most 4.6%”) → mechanism/why sensitive (threshold, interaction, non-monotonicity) → decision consequence and validity boundary. Separate numerical/estimation error analysis from parameter sensitivity if both exist.
   - Include structural sensitivity/ablation where relevant (remove/replace one module at a time).
   - At least one informative figure; axis labels, units, and legend explained in prose.
6. **Model Evaluation and Further Discussion**
   - Strengths: 3–5 evidence-linked items (metric, residual, baseline gain, closed-form property, reproducibility); use more strengths than limitations in count (e.g., 3 vs 2 is fine; do not force a fixed ratio). Do not write “simple, accurate, general” without evidence.
   - Limitations: objective boundary conditions, not apologies. For each: mechanism neglected → quantified/qualitative consequence → regime where it fails → mitigation/extension. Never write “due to time constraints” or “unfortunately”.
   - Further discussion: concrete extension with required data/mathematical change, not “widely applicable”.
7. **Memo / Letter (if the prompt asks)**
   - A decision document for the named audience, not a summary retitled: TO / FROM `Team #…` / DATE / SUBJECT; 4–6 paragraphs; zero formulas or unexplained technical symbols; key findings consistent with Summary/body; actionable recommendation with responsible actor, trigger threshold, timeline, expected benefit/cost, rollback/failure boundary, and monitoring KPI; phased pilot if relevant. Sign `Sincerely, Team #…` (no real names/school).
8. **References, Appendices, AI Report**
   - 8–12 verified references (or template guide range); English primary sources preferred; consistent citation style; in-text citations everywhere external claims/data/code/images are used.
   - If an appendix exists, reference it from the main body (e.g., “see Appendix A”); appendix figures/tables are numbered and captioned; for MCM appendices count toward 25 pages.
   - AI report: follow `blocks/ai_report.tex`/template and `reports/AI_TOOL_USAGE.json`; use the six-part skeleton — (1) Yes/No declaration and one-sentence scope, (2) tool table with developer/version/date/link, (3) overview by paper stage, (4) per-stage detailed record (what was adopted/rejected), (5) two or three de-identified real interaction examples (query and key output, never invented or copied from official samples), (6) human-contribution and verification statement. Match the honest intensity (Light = grammar/word polish; Moderate = code/literature/translation/paragraph polish; Extensive = core model/code/long draft help) to actual records; report is appended after counted pages for MCM and is not counted in 25 pages.

### Task-type subsection recipes (choose by the prompt's verb; do not force five fixed subsections)

- Mechanism/dynamics (A): System Boundary → Governing Equations → Calibration and Checks. Define the system diagram, units/initial conditions, response turning points, and validate by conservation/limit/measured error.
- Estimation/inverse problem: Problem Analysis → Model Framework → Results and Validation. Separate known/unknown, state identifiable range under equations, show distribution width, and distinguish coverage/fit/independent validation in the final table.
- Prediction/classification (C): Prediction Target → Model and Baseline → Out-of-Sample Evaluation. Fix train/validation/test time split and prediction time point; report baseline and model on identical split; retain failed subgroups instead of only good results.
- Rule comparison: Rules and Comparison Design → Comparative Results → Case Study → Conclusion and Recommendation. Hold inputs fixed, locate where differences concentrate, test one exception, and list recommended option with reasons and comparable table.
- Factor explanation: Problem Analysis → Model Framework → Empirical Results → Summary of Key Findings. Compare multiple responses on the same scale, interpret the most explanatory difference, and distinguish association from causation.
- Design/optimization (B): Problem Statement → Evaluation Criteria → Proposed Method → Feasibility and Trade-offs → Results. State objective/constraints, plot trade-offs, compare baseline/candidate/scenario in the final table; assert performance guarantees only with proof.
- Evaluation/policy (E/F): Criteria and Stakeholders → Scenario Comparison → Recommendation. State indicator directions/value judgments, list beneficiaries/costs/adverse groups, and give the condition or threshold that changes the choice.

Data processing belongs where the data are first substantively used (filtering/imputation/outlier decisions/training-fit split) as a `Data Collection and Preprocessing` subsection; later tasks refer back instead of reopening the same chapter. A background figure should identify the study object, while the algorithm/workflow diagram belongs in Our Work.

### Page, paragraph, and equation budget planning

- MCM 25 counted pages: reserve Summary 1, Contents 1, References 1, Memo/Letter 0–1 if requested, appendices/code 0–3 as needed; the body is typically about 18–21 pages. Empirical O counted paper (through References) has median 23 pages (P25–P75 22–24), so aim for 21–24 counted pages and keep a 1–2 page safety buffer. Never shrink fonts below the contest minimum (12 pt for MCM) to fit.
- Internal working targets (not official rules): core modeling task ~6–10 numbered equations, standard quantitative task ~3–6, reused-model task ~1–3, independent sensitivity ~1–3; total ~18–25 numbered equations for a multi-task paper. Multi-line aligned equations share one number; count actual compiled numbers, not the largest label. Prefer deleting textbook derivations/repeated numbers over compressing layout.
- Paragraph/list rhythm: ordinary explanatory paragraphs are usually 35–60 words (hard review around 80 words or ≤7 lines); list items one action/finding per item, about 15–35 words (response cap ~50 words/≤4 lines); tables replace repeated scalar lists. A 35–60 word median matches O prose; avoid paragraphs that chain cleaning + modeling + results + policy in one block.

## 6. Figure and table prose

- Every figure and table must be cited by number in the main text and followed by a readout sentence: observation/trend/number → interpretation/mechanism → implication. “Figure 4 shows the results” alone is a defect.
- A figure may be the sentence subject if the sentence carries a concrete trend or value (“Figure 4 shows two queues of similar length before noon, after which the northern queue grows three times faster.”); keep captions as short noun phrases (typical O captions are about 7 words; complex figures may add one explanatory clause).
- State axes, units, scenario definitions, error bands, sample size/time window, and line/color encodings in the caption or nearby text. Ensure color-plus-line/marker encoding and grayscale readability.
- Table captions above tables; figures captions below figures; no vertical rules; three-line tables; explanation text focuses on key differences, not reading cells aloud.
- Do not add curves/panels merely to look busy; fewer high-information figures are acceptable when the argument does not need them (some O papers use very few numbered figures). Figures must be produced from real data and match frozen values.

## 7. Sentence-level craft

- One idea per sentence; typical O paragraphs are about 35–60 words, but never write a wall of text: split when a paragraph spans more than one claim, method, result, or decision.
- Evidence first, inference at the end of the paragraph (“These results indicate…” at the end is typical in O prose). Vary sentence length; include short, concrete assertions.
- Avoid empty claims and stock phrases: “good accuracy”, “very robust”, “excellent performance”, “obviously”, “easily”, “it is well known”, “in summary”, “with the rapid development of…”. State the number instead.
- Avoid defensive apologies: “unfortunately”, “due to time constraints”, “not considered because of limited time”. State the scope and consequence.
- Avoid internal process vocabulary: workbook, worksheet, ledger, template column, validation script, repair ticket, solver pipeline, gate, rubric, frozen result, round, patch. Write about the model, evidence, and conclusions only.
- Avoid vague pronouns (“this indicates…”); attach a noun (“this insensitivity to demand shocks indicates…”).
- Use tense consistently: present for model structure/equations/general facts/figure trends, past for experiments/tests and specific literature actions, future only for genuine forecasts (not “We will show…”).
- Voice and person: active voice is usually clearer; passive voice is acceptable for standard procedures. Use “we” for team actions, “the model/results” for findings; avoid “I/me/my”.
- Verb strength is calibrated: `may/might` < `suggest/imply` < `indicate/reveal` < `show/demonstrate/establish` < `prove` (only mathematical proof). Do not claim “proven optimal” for a heuristic; use “best found”.
- Prepositions and verb choice: compare **with** a baseline (not compare to); conduct/perform a sensitivity analysis (not do); investigate/explore/design/devise/tackle/propose in their precise senses; avoid changing the name of the same object (model/system/framework) back and forth.
- Do not mechanically ban “Firstly” or “only/limited/robust”: they are legitimate when they carry information or a scope limit. Fix empty claims instead. Avoid piling up rhetorical contrast constructions (`not merely`, `rather than`, `precisely`) — empirical O prose uses them rarely.
- Unit/number formatting: space between number and unit; hyphenate compound modifiers (`5-foot rod`); spell out sentence-initial small integers; percent vs percentage points; use consistent significant figures.
- Equations as prose: no symbol as sentence subject; use `where` clauses for every new symbol; avoid colon before a formula unless followed by “following/the following”; capitalise `where` only at sentence start; give standard mathematical logic in words where possible.

## 8. Common Chinese-English/translationese traps to eliminate

| Avoid | Use |
|---|---|
| did sensitivity analysis | performed/conducted a sensitivity analysis |
| based on this basis | on this basis / based on this |
| can be able to solve | can solve / are able to solve |
| more better / more easier | better / easier |
| partial people think | some people think |
| it is depended on | it depends on / is dependent on |
| reflects the rationality of our model | supports the validity of our model |
| ... can easily be concluded from Fig. 2 | ... follows from Figure 2 |
| isolately | in isolation / independently |
| The result is best / prove optimal (without proof) | the best result found in our search / suggest |
| are = ... / Formula 3 is correct | are equal to ... / Equation (3) holds |
| 26.3% increased when 21.1%→26.3% | increased by 5.2 percentage points |
| due to the fact that / a large number of / carry out an investigation of | since or because / many / investigate |

## 9. Track-specific emphasis (A–F)

- **A (continuous/physical/mechanism)**: physical mechanism ODE/PDE, named mechanisms, structure/ablation ladder, dimensional/conservation checks, stiff-solver justification (e.g., Radau/BDF), local/global sensitivity (Sobol or two-range perturbations); show parameter sensitivity physically, not just plots.
- **B (discrete/optimization)**: magnitude checks first; write decision variables, objective direction, constraints, and bounds explicitly; compare with baselines; explain Pareto/lexicographic/regret choices instead of arbitrary weights; report solver, optimality gap, integer-variable scale, runtime, and feasibility evidence.
- **C (data insight)**: forensic data audit (provenance, missingness, outliers, leakage prevention), internal consistency vs true out-of-sample validation, construct validity of metrics, reverse inference/likelihood where useful; Summary tells cleaning → metric construction → predicted benefit/accuracy.
- **D (operations/network/complex systems)**: build graph/network metrics and bridge them to real decisions; priority ranking; couple network/OR/statistical models; do not pad with figures when closed-form or theorem-driven reasoning is the contribution.
- **E (sustainability/environment)**: justify indicator weights (avoid unexplained AHP/entropy stacking), scenario simulation, quantify policy intervention effects and trade-offs (ecosystem service, carbon/resource budget, cost vs ecology).
- **F (policy)**: policy indicator system, scenario/game/causal extrapolation boundaries, actionable recommendations for a named decision maker; if a memo is requested, state audience and core recommendation at the end of Summary.

## 10. LaTeX typesetting details (MCM/APMCM XeLaTeX template)

The English template separates **base packages** (always loaded) from **optional packages** selected per workspace in the new-session wizard (all default OFF). Read `work/config/latex_packages.json` and the prompt's `latex_packages` metadata before writing: only use macros/commands from base packages plus the selected optional packages; do not add unselected packages to `main.tex` and do not edit `paper/base/latex_packages.tex`. Selection means *available*, not mandatory: after reading the problem and the whole paper, use an optional package only when it genuinely improves clarity or typography; never force a package or add content to justify it. Base packages always include geometry, Times New Roman body font, `amsmath`/`amssymb`/`amsthm`, `graphicx`, `xcolor`, `fancyhdr`, `booktabs`, `array`, `tabularx`, `longtable`, `enumitem`, `listings` (with line numbers), `caption`, `float`, `lastpage`, `titlesec`, `hyperref` (`hidelinks`, bookmarks), and `\cref`/`\Cref` via hyperref `autoref`. Do not load `newtxtext/newtxmath` or a second math font alongside `unicode-math`, and do not load `cleveref` manually (installed 0.21.4 conflicts with TeX Live 2024+ hooks).

**Optional packages (only when selected in `work/config/latex_packages.json`)**

| Need | When selected | Rules |
|---|---|---|
| Micro-typography | `microtype` | Enables spacing/protrusion refinements; no paper-side commands. |
| Leading | `setspace` | Uses `\setstretch{1.25}` (MCM; APMCM keeps its official override); when off, template falls back to `\linespread{1.25}`. |
| Math layout | `mathtools`, `unicode-math` (XITS Math), `bm`, `empheq`, `cancel` | `mathtools` adds `dcases`/`mathclap`; `unicode-math` switches to Times-style XITS Math; `\bm` works when `bm` is selected (aliased to `\symbf` with `unicode-math`); box only the one core model with `empheq` when selected; use `cancel`/`bcancel` only to show a genuine cancellation step. Without these, use base `amsmath` commands and default math. |
| Numbers and units | `siunitx`: `\qty{12.5}{\meter\per\second}`, `\num{12500}`, `S` table columns | Only use `\qty`/`\num`/`S` when `siunitx` is selected; write the unit once in the table header; decimal-align numeric columns with `S`; keep `%`/`\qty{...}{\percent}` consistent between Summary and body. |
| Tables | `makecell`, `threeparttable`, `multirow`, `gradbars`, `diagbox`, `tabularray`, `rotating` | Base `booktabs`/`tabularx`/`L/C/R/Y` are always available. No vertical rules (`\|` in column specs) or double rules; `	oprule/\midrule/ottomrule` only; use `tabularx` for long headers; use `gradbars` only when inline data bars clearly improve a results table, `diagbox` for confusion/cross tables, `tabularray` for highlighted matrices, `rotating` only when a table/figure is truly too wide; table caption above, notes below. |
| Figures and subpanels | project Python figure pipeline; base `graphicx`/`\paperfigure`/`\paperfigurepair` | Subpanels `(a)/(b)` are composed in Python during U4, not via a LaTeX package; body floats `\paperfigure[width]{file}{caption}{label}` (`[htbp]`), not `[H]`; `\paperfigurehere` only for appendix anchoring; captions below figures as one sharp noun phrase or one-sentence finding; embedded text ≥8 pt and grayscale-safe. |
| Callout boxes | `tcolorbox`: `\begin{keyfinding}`, `\begin{limitation}`, `\begin{reproducibility}` | Only available when `tcolorbox` is selected; use at most 2–3 boxes per paper, one sentence or 3 bullets each; no derivations or full paragraphs; colors are the template's restrained blue/teal/amber, no extra accent colors. |
| Algorithms and code | `algorithm2e` (`\begin{algorithm}`); base `listings` | Base `listings` always provides line-numbered code (`\begin{lstlisting}[language=Python,caption=...,label=...]`); use `algorithm2e` only when selected, with Input/Output, numbered steps, and a short caption; code appendix keeps only key 20–40 lines with a caption stating what it verifies; never use `minted` (requires shell escape; unstable in review). |
| Domain formulas | `mhchem` | Use `\ce{...}` only for chemistry/environmental problems where chemical formulas/reactions are central; otherwise do not load or use it. |
| Citations and links | `natbib` (`\cite`/`\citep`, numeric sort&compress), `xurl`; base `hyperref` | Base `\cite` works; use `\citep` only when `natbib` is selected; `xurl` prevents long URL overflow when selected; reference equations/figures/tables/algorithms with base `\cref{...}` rather than hand-typed “Eq. (1)”; do not add colored link boxes. |
| Typography and spacing | base `titlesec`, `enumitem`, `fancyhdr`, `caption` | Use the template's section hierarchy and bullet spacing; do not shrink fonts below the contest minimum; do not change margins, line spacing, or page-numbering scheme to squeeze pages; avoid `[H]` in body floats. |

**Compile and inspect**

- Compile twice with XeLaTeX so cross-references, `LastPage`, bookmarks, and `\cref` settle; fix every Overfull/Underfull box and Missing character before handoff.
- Use `\clearpage` only at required page boundaries (front matter, references, appendix, AI report); let body floats move with `[htbp]` instead of forcing `[H]`.
- If a package is genuinely missing for a needed diagram, add it once in the preamble only with a concrete page-level benefit, then recompile and check page limits; never mix two math-font setups or add `fontawesome`/`animate`/`PSTricks`/3D effects.
- Visual check: figure/table captions sit with their objects, table numerals line up, no text collides with the header/footer, boxes do not break awkwardly, and the Summary/Contents pages keep their required layout.

## 11. Final self-check before handoff

- [ ] Paper-facing files contain only English; no CJK in figures/tables/captions/code comments; no placeholders/TODO.
- [ ] Summary fits one page, 380–480 words, method before numbers, each task covered, quantified results with units/baselines, mechanism/reason, sensitivity/validation, boundary; 3–6 keywords; bold ≤3 items/paragraph.
- [ ] Introduction covers background/restatement/our work with one roadmap figure; each task has a closed model section; data provenance and model selection reasons present.
- [ ] Every assumption has same/next-sentence justification and is referenced where used; symbol table has units.
- [ ] Equations transcribed from ledger with lead-in and “where” explanation; no trailing punctuation; no unsupported proof/optimality claims; core equation group boxed once with `empheq` when helpful.
- [ ] Each figure/table referenced and interpreted with observation + number/trend + implication; captions short noun phrases; appendix referenced.
- [ ] Sensitivity gives perturbation range + reason + quantified output change + mechanism + decision boundary; errors separated from sensitivity.
- [ ] Strengths evidence-linked; limitations state mechanism/scope/consequence/mitigation; no apologies or “time-limited”.
- [ ] Memo/letter (if required) is decision-ready, zero formulas, anonymous, numbers consistent with Summary/body.
- [ ] References verified and closed with in-text citations; AI use disclosed in-text + References + report when used; no AI tools disguised or science libraries listed as AI.
- [ ] Page budget, page markers, TOC/Contents, Summary page 1, continuous page numbering, anonymity, 12 pt, and filename rules satisfied for the active contest.
- [ ] LaTeX hygiene: three-line tables with no vertical rules; `siunitx` units/decimal alignment; no Overfull/Underfull or Missing character; `[htbp]` body floats; vector figures/plots; ≤3 callout boxes; compile twice and visually check.
