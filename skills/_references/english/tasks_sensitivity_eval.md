## U5-EN-05 Task Sections (one self-contained \section per task)

Follow the task's `outline.subsections` order and recipe logic; include these substance elements distributed across your recipe subsections (merge or skip steps that genuinely do not apply — do NOT create boilerplate headings just to tick a 7-step list):
- **Data ownership**: `Data Collection and Preprocessing` (or specific title) appears ONLY on the `data_owner: true` task and states source, time window, sample size, cleaning/imputation/outlier rules, train/validation/test split, units and uncertainty. Later tasks refer back ("using the cleaned panel of Task 1").
- **Model selection & adaptation**: why this model fits structure/data scale/mechanism, compared with a simpler baseline and (when relevant) a heavier alternative. When adapting a literature model state four things: why chosen, which assumption/term changed, what value added, how notation adapted.
- **Equations**: complete lead-in sentence ending in a colon, equation on its own line with number, immediate `where …` paragraph defining every new symbol; explain what the terms mean physically/economically (not just list symbols); cite equations by number (`\cref{eq:...}`). Never start a sentence with a math symbol.
- **Formula punctuation style**: consistent throughout paper. The project default treats trailing commas/periods in display equations as an ADVISORY style hint (`WRITE-01` advisory for English, FAIL only on Chinese contests), not a hard failure — choose sentence-integrated punctuation (Belanger style) or no-punctuation style and apply it uniformly.
- **Solution & verification**: solver/algorithm, problem scale, tolerance/stopping rule, complexity or convergence behavior, residual/conservation/feasibility checks (numbers, not software logs), baseline compared on identical splits/constraints.
- **Results & task takeaway**: each key result gives `value + unit + baseline + scope + interpretation/mechanism` and answers the prompt; distinguish percent from percentage points, estimated/predicted from observed/measured, feasible from best-found from proven-optimal. End the task with a concrete takeaway for the decision maker (`For [audience], adopt [action] when [threshold], provided [condition]`), not "See Table 3".
- Equation budgets (advisory): ~6–10 numbered equations for a core modeling task, ~3–6 standard quantitative task, ~1–3 reused-model step, total ~18–25 for multi-task papers; multi-line aligned systems share one number.

## U5-EN-06 Sensitivity, Robustness & Error Analysis

Default placement is an independent `\section` (`outline.sensitivity.placement = "separate_section"`, file `sections/5_sensitivity.tex`) after model sections and before Evaluation. If sensitivity is tightly coupled to one task, declare `"per_task"` or `"integrated"` explicitly in outline — never silently leave it at the bottom of the last task file.

Four-step structure for each perturbation:
1. Parameter/assumption and realistic range WITH justification (measurement error, historical dispersion, policy range);
2. Quantified output/decision change (numbers, `\ResultValue` or frozen results, with units or pp);
3. Mechanism / threshold / non-monotonicity explanation (why sensitivity concentrates where it does);
4. Decision consequence and validity boundary (when to add buffer, cap exposure, or switch policy).

Additional craft:
- Distinguish `numerical error` (solver tolerance/discretization), `estimation error` (parameter/sample noise) and `decision robustness` (does the policy recommendation change?); a small residual does NOT prove policy stability.
- Use structural sensitivity / ablation where relevant (remove or replace one module at a time); give confidence/prediction intervals or SD where fitting is involved.
- Report failure regions, insignificant effects and negative results honestly — never delete findings just to look robust.
- Include at least one informative sensitivity figure and give a readout with actual perturbation numbers, not "Figure X shows sensitivity".

## U5-EN-07 Evaluation & Further Discussion

Keep the three subsections declared in `outline.evaluation.required_subsections` (default `Strengths`, `Limitations`, `Further Discussion`) — deleting them fails `check_skeleton`.
- **Strengths**: 3–5 evidence-linked strengths (metric gain, residual magnitude, closed-form property, reproducibility/runtime, external validation). **There is NO requirement that strengths outnumber limitations** — never pad or split one strength into three to satisfy a ratio. Never write vague "simple, accurate, general" without metrics.
- **Limitations**: objective model boundaries, each following `neglected mechanism → consequence and magnitude/direction → regime where it matters → mitigation/extension`. Never write apologies like `due to time constraints` or `unfortunately`.
- **Further Discussion**: concrete mathematical extension, new data needed or validation design; never generic "widely applicable to other fields".
- **Separate Conclusion?** Only if explicitly required by the prompt or you add genuinely new cross-task synthesis; otherwise let Evaluation close naturally without an empty summary section.
