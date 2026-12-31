## U5-EN-00 Writing Blueprint & Task Contract (`paper/outline.json`)

Before writing any body `.tex` for MCM, answer and freeze these eight questions in `work/paper/outline.json`:

1. How many top-level tasks does the prompt contain (`TASK_CONTRACT.problems`)? What is each prompt's action verb?
2. Which recipe fits each task (`recipe` code)? How are genuinely hybrid tasks combined (`mixed(a,b)` with explicit merged `subsections`)?
3. What is each task's core model/framework name (`model_name`, expressible in 3–6 words)?
4. What are each task's key result keys (`result_keys`, pointing to `result-values.tex` registry keys — never duplicate numeric values in outline)?
5. Which single task first substantively uses the dataset (`data_owner: true`, at most one)? Other tasks must reference back rather than re-describe preprocessing. If no dataset exists, use a `Parameters and Evidence` subsection with parameter source/value/unit/method.
6. Does the prompt explicitly require a deliverable document (`memo` / `letter` / `article` / `brief` / `flyer` / `guidance`)? Only `TASK_CONTRACT.paper_document` or an explicit prompt instruction counts — a passing mention of policy in background prose does NOT justify an unrequested Memo. Declare audience and page bounds.
7. How do the 25 counted pages divide? Summary = 1, Contents = 0 or 1 (project policy default keeps 1), References = 1 (project policy), deliverable documents per requested bounds, remaining budget for body/sensitivity/evaluation/appendix (`total_counted_max <= 25`).
8. Which two title candidates are strong, and which `chosen_title` wins?

Schema contract (validated by `outline_check` and `assemble`):
- `schema_version: 1`, `template: "mcm"`, `language: "en"`, `contest_year` matching profile; `chosen_title` must come from `title_candidates` and pass title rules.
- Each task: `id` (`T1`…), `prompt_verb` (`design_optimize`, `predict_classify`, `mechanism_dynamics`, `estimate`/`estimate_infer`, `compare`/`rule_comparison`, `explain`/`factor_explanation`, `evaluate`/`recommend`), `recipe` (from the 8 recipes below), `section_title` (`Task n: …`), `model_name`, `data_owner` (bool), `subsections` (ordered list of specific titles matching recipe), `result_keys`, `figures`, `tables`, `equation_budget`. Only `recipe: "generic"` requires a `generic_reason`.
- `summary_plan`: `opening_tension` (concrete policy/decision tension, not background boilerplate), `task_claims` (mapping EVERY `task.id` to a non-empty list of its `result_keys`), `closing_boundary` (validity condition + practical value), `keywords` (3–6).
- After editing `outline.json` you MUST re-run `python -m lib.paper_structure assemble` so `structure.json` and `paper-structure.tex` reflect the new `outline_sha`; editing outline behind `structure.json`'s back fails the `paper_structure` gate.

## U5-EN-01 Paper Title, Section Naming & Recipes

### Paper title rules
- Length target 6–14 words (median ~9 in award papers; advisory range, avoid ultra-long subtitles or double colons).
- Pattern: `[Object / conflict]: A [model/approach] for [outcome]` or `Where [policy] Works: A [method] for [context]`.
- Banned patterns (hard FAIL when placeholder/generic): `<Paper Title>`, `A Comprehensive Study of …`, `Research on …`, pure acronym stacks like `A GA-LSTM-NSGA-III Optimization Model`, copying the problem prompt verbatim.
- Title must be consistent with Summary opening tension and the conclusion (must equal `outline.chosen_title` in `blocks/title.tex`).

### Task section heading formula
- `Task {n}: {Model/Framework} for {Outcome/Object}` or `Model for Task {n}: {Model/Framework}` (must begin with `Task n:` or `Model for Task n:` so judges and page-boundary markers locate tasks reliably).
- Each top-level task is its own `\section` in its own file (`sections/4_model.tex` for Task 1, `sections/4_model_t2.tex` for Task 2, etc.).
- **Forbidden generic section/subsection titles** (hard FAIL by structure check): `Model Development`, `Model Formulation and Solution`, `Task 1: Model Building`, `Problem Decomposition and Data Provenance` (as fixed boilerplate cell), `Model Selection and Formulation` (as fixed boilerplate cell), `Solution, Verification, and Results`.

### The 8 recipes (subsection sequence declared in outline and checked in order)
| Recipe code | Core subsection sequence | Optional extensions | Watch-outs |
|---|---|---|---|
| `mechanism_dynamics` | System Boundary → Governing Equations → Calibration and Checks | Regime/Threshold, Model Extension | Define state variables/units; give conservation/limit checks |
| `estimation_inverse` | Problem Analysis → Model Framework → Results and Validation | Identifiability, Coverage vs Fit | Never present fit alone as independent validation; give uncertainty interval |
| `prediction` | Prediction Target → Model and Baseline → Out-of-Sample Evaluation | Error Analysis, Failed Subgroups | No train/test leakage; no cherry-picked groups; include baseline |
| `rule_comparison` | Rules and Comparison Design → Comparative Results → Case Study → Conclusion and Recommendation | Sensitivity | Hold inputs fixed; locate where differences concentrate |
| `factor_explanation` | Problem Analysis → Model Framework → Empirical Results → Summary of Key Findings | Robustness | Distinguish association from causation; scale responses comparably |
| `design_optimization` | Problem Statement → Evaluation Criteria → Proposed Method → Feasibility and Trade-offs → Results | Constraint/Scenario analysis | State objective/constraints explicitly; give feasibility and trade-offs, not just "optimal" |
| `evaluation_policy` | Criteria and Stakeholders → Scenario Comparison → Recommendation | Implementation, Threshold | Make indicator direction/value judgments clear; state who benefits and who bears cost |
| `generic` (fallback only, requires `generic_reason`) | Task Definition → Method and Evidence → Results and Validation | As needed | Only when prompt verb cannot be classified into a specific recipe |

Combination & hierarchy rules:
- Genuinely mixed task: `recipe: "mixed(design_optimization,prediction)"` (ASCII recipe codes) with `subsections` explicitly listing the combined sequence covering both recipes' core steps.
- You MAY expand a recipe step into a concrete title (e.g. `Prediction Target` → `Prediction Target and Time-Split Protocol`) as long as the core meaning and recipe order remain intact (checker matches semantic word overlap, not rigid exact strings).
- Level discipline: `\section` for task → `\subsection` for subsections → numbered `\subsubsection{...}` (appears in Contents & PDF bookmarks as e.g. `4.2.1` when a subsection has genuinely distinct sub-parts) or run-in `\textbf{Label.}` inside a paragraph. Never four-level numbered hierarchy. If a task has only one subsection's worth of content, merge it into flowing text rather than an empty shell heading.
