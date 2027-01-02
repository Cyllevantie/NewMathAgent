## U5-EN-05 Thematic Modeling Chapters (Target 13.5–16.5 Pages; ≥ 55% of Body)

Core modeling is the star of an MCM O-award paper. Structure **2–4 thematic chapters** (`sections/4_model.tex`, `4_model_t2.tex`, ...) using **Deductive BLUF** progression rather than dry formula-first dumps:

1. **Chapter Opening — Motivation, Gap & Headline Takeaway**:
   - Begin each chapter by stating *why* this model is necessary (what gap the previous chapter or naive baseline left open) and previewing what it establishes.
   - For the 2–3 most pivotal chapters in the paper, you may place a crisp 2–3 line `\begin{keyfinding}[Headline Insight]...\end{keyfinding}` box summarizing the bottom-line quantitative discovery (strictly ≤ 3 boxes across the entire paper; never put derivations inside a box).
2. **Data Ownership (`data_owner: true`, at most ONE chapter)**:
   - Place data cleaning, anomaly handling, feature/parameter provenance, and chronological/cross-validation splits ONLY in the single `data_owner` chapter; later chapters refer back concisely.
3. **Physical / Economic Intuition BEFORE Equations**:
   - Before writing any numbered equation, spend 1–2 sentences explaining the governing mechanism in plain English (e.g., *"Because hydraulic head scales quadratically with flow velocity, small perturbations around seasonal mean levels linearize cleanly"*).
   - Introduce equations with a complete lead-in sentence ending in a colon, number every key equation (`\label{eq:...}`), and immediately **translate the role of each term or constraint into real-world meaning** (*"Constraints (5)–(6) guarantee flood safety and shipping depth"*) rather than dumping a dry dictionary list of symbols. Never begin a sentence with a bare math symbol.
   - Formula trailing punctuation is an English style advisory (`WRITE-01` advisory only) — pick sentence-integrated or no-punctuation style and apply it consistently.
4. **Model Selection, Calibration & Verification**:
   - Justify why this formulation fits the problem scale/mechanism compared with a simpler baseline and (where meaningful) a heavier alternative.
   - Report solver/algorithm, tolerances, convergence/residual checks, and baseline comparisons on identical data splits/constraints.
5. **Ground-Truth Cross-Check & Decision Translation (O-Award Signature)**:
   - Never stop at raw solver numbers! Follow the 4-beat cadence:
     **Takeaway claim → Quantified evidence (`value + unit + baseline + scope` + figure/table readout) → Real-world ground-truth cross-check (compare against historical records, physical bounds, or intuitive real-world equivalents like cruise ships / households / GDP share) → Concrete decision implication**.
   - Distinguish `percent` (%) vs `percentage points` (pp), `estimated/simulated` vs `observed`, and `feasible` vs `globally optimal`.
   - Advisory equation budget: ~5–9 numbered equations per core chapter (~16–24 total; align coupled constraints under one multi-line system).

## U5-EN-06 Sensitivity, Robustness & Policy Leverage (Target 1.0–1.8p; Hard Cap ≤ 2.2p)

Default placement is a standalone `\section` (`sections/5_sensitivity.tex`) after modeling chapters and before Evaluation. **Hard PDF page cap is ≤ 2.2 pages** (automatically relaxed to **≤ 3.0 pages** ONLY when `outline.sensitivity.explicit_prompt_task: true` because the prompt explicitly makes sensitivity a major standalone task).

**Anti-bloat & O-award framing rules:**
- **Slot budget**: Select only the **top 2–4 keystone parameters** (highest empirical uncertainty or direct policy control). Synthesize them into **1 composite sensitivity/tornado/heatmap figure** + **1 compact summary table**. Never re-paste modeling chapter tables here, and never pad with vacuous `CV = 0` reruns of deterministic solvers!
- **Dual mission — Policy Leverage + Failure Boundaries**:
  1. Perturbation range WITH empirical/historical justification (`±range` basis);
  2. Quantified output/decision shift (`\ResultValue` or exact `%`/pp change);
  3. **Policy leverage ranking** (e.g., Sobol/elasticity ordering showing stakeholders *which lever moves the needle most*, such as brightness > background refresh or pricing > capacity);
  4. **Honest failure boundary disclosure** (state transparently which parameter is fragile and where optimal decisions flip, telling practitioners what to monitor in real time).
- Separate `numerical/discretization error` from `estimation error` and `structural assumption sensitivity` (ablation). Every sensitivity figure must carry a quantitative prose readout.

## U5-EN-07 Evaluation & Conclusions (Target 1.2–1.8p; Hard Cap ≤ 2.2p)

Keep the required subsections matching `outline.evaluation.required_subsections` (`Strengths`, `Weaknesses`/`Limitations`, `Further Discussion`/`Conclusions` — both `"Weaknesses"` and `"Limitations"` are accepted).
- **Strengths (3–5 evidence-linked items)**: Tie every strength to a concrete metric gain, ground-truth validation agreement, residual magnitude, or structural advantage. **There is NO requirement that strengths outnumber limitations** — never pad.
- **Weaknesses / Limitations — Practitioner Protocol**: Write every limitation as an actionable operational triad instead of apologizing:
  **`Limitation (neglected mechanism) → When it matters (exact regime/magnitude) → Concrete mitigation (how a practitioner or extension handles it)`**.
  Never write `"due to time constraints"` or `"unfortunately"` (hard FAIL `WRITE-E05`).
- **Further Discussion, Transferability & Conclusions**: For transferability to new settings, draw a crisp split between **invariant mathematical structures that transfer directly** (e.g., governing conservation laws, optimization coupling, elasticity formulation) and **domain-specific parameters requiring recalibration** (e.g., local empirical coefficients, capacity limits, cost/behavioral priors, regional datasets). Specify 2–3 concrete extensions requiring specific new data or mathematical structure (never generic `"widely applicable to other fields"`), closing with a crisp 1-paragraph synthesis of the paper's core thesis.
