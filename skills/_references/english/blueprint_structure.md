## U5-EN-00 Writing Blueprint & Thematic Contract (`paper/outline.json`)

Before writing any body `.tex` for MCM, synthesize the problem and freeze your architectural contract in `work/paper/outline.json`:

1. **Unifying thesis (`central_thesis`)**: What overarching insight and named framework connects every prompt task into a coherent story (e.g., *T–S–V Framework*, *Macro/Microschedule Architecture*, *Coupled Thermal-Drain Battery Model*)?
2. **Thematic model chapters (`model_chapters`)**: Group all prompt tasks (`TASK_CONTRACT.problems`) into **2–4 cohesive thematic chapters** (hard cap ≤ 5; O-award mode is 3 chapters). Never split 6–8 fine-grained prompt sub-bullets into 8 tiny 0.8-page `Task 1..8` sections that overflow the Table of Contents! Declare `covers_tasks: ["Q1", "Q2", ...]` on each chapter so the union covers **100%** of prompt tasks.
3. **Front-matter compression (`assumptions_notations_layout`)**: Choose `"merged_section"` (recommended — merges compact global Notations into Section 2 so Intro + Assumptions/Notations stays 2.8–4.2p and leaves 14–16p for modeling) or `"separate_sections"`.
4. **Single data owner (`data_owner: true`)**: At most ONE chapter owns dataset cleaning/EDA/preprocessing; later chapters refer back rather than repeating data descriptions.
5. **Distinct quantified result keys (`result_keys`)**: Every chapter declares its own domain metrics pointing to `result-values.tex` / `results/registry.json` — NEVER clone one validation counter (e.g. `unsupported_numeric_outputs = 0`) across chapters or Summary.
6. **Deliverable documents (`requested_documents`)**: Enabled ONLY when `TASK_CONTRACT.paper_document` or explicit prompt text mandates a `memo` / `letter` / `article` / `brief` / `flyer` / `guidance`. Passing mention of policy in background prose does NOT justify an unrequested Memo.
7. **25-page phase budget (`page_budget`)**:
   - Summary = **1.0p** (hard), Contents = **1.0p** (hard, `tocdepth=2`, project policy),
   - Front Matter (Intro + Assumptions/Notations) = target **2.8–4.2p** (hard cap **≤ 5.0p**),
   - Core Modeling (2–4 thematic chapters) = target **13.5–16.5p (55%–66% of body)**,
   - Standalone Sensitivity & Policy Leverage = target **1.0–1.8p** (hard cap **≤ 2.2p**; **≤ 3.0p** only when `sensitivity.explicit_prompt_task: true` because the prompt designates sensitivity as a major standalone task; slot budget = top 2–4 keystone parameters),
   - Evaluation & Conclusions = target **1.2–1.8p** (hard cap **≤ 2.2p**),
   - Deliverable Memo/Letter (if requested) = **1.0p** (or prompt cap),
   - References = **≤ 1.0p** (project policy), Appendix = optional (default 0p; counted inside 25p),
   - Report on Use of AI = uncounted (starts page 26+).
8. **Title (`title_candidates`, `chosen_title`)**: ≥ 2 candidates; `chosen_title` must come from `title_candidates`.

Schema summary (validated by `outline_check` & `assemble`):
- `schema_version: 1`, `template: "mcm"`, `language: "en"`, `contest_year` matching profile;
- `central_thesis`, `assumptions_notations_layout` (`"merged_section"` | `"separate_sections"` | `"notations_in_appendix"`);
- `model_chapters`: each has `id` (`M1`..`Mk`), `section_title` (thematic model title), `model_name` (3–6 words), `covers_tasks` (non-empty list of prompt task IDs), `data_owner` (bool), `subsections` (2–5 domain-specific headings, never generic boilerplate), `result_keys`, `figures`, `tables`, `equation_budget`. (Legacy `tasks` array remains backward-compatible for 1–4 coarse-grained problems, but thematic `model_chapters` is strongly preferred.)
- `sensitivity`: `placement` (`"separate_section"` default, or `"per_task"`/`"integrated"`), `explicit_prompt_task` (bool), `section_title`, `perturbations` (top 2–4 keystone levers), `result_keys`.
- `evaluation`: `section_title`, `required_subsections` covering `Strengths`, `Weaknesses`/`Limitations`, and `Further Discussion`/`Conclusions`.
- `summary_plan`: `opening_tension`, `task_claims` (covering every chapter/task ID with distinct keys), `closing_boundary`, `keywords` (3–6).
- After ANY edit to `outline.json`, re-run `python -m lib.paper_structure assemble` to synchronize `structure.json`, `paper-structure.tex`, and `outline_sha`.

## U5-EN-01 Paper Title, Thematic Headings & Visual Hierarchy

### Paper title rules
- Target 6–14 words (single colon max): `[Sharp Phenomenon / Tension]: [Named Framework] for [Decision Domain]` (e.g., *The Tail, The Cliff, and The Cold: A Coupled Electro-Thermal Battery Framework*).
- Hard rejects: `<Paper Title>`, `A Comprehensive Study of …`, `Research on …`, `A Study of …`, or acronym soup (`≥ 3` stacked ML acronyms like `GA-LSTM-NSGA-II`).

### Thematic modeling chapter & subsection naming
- **Recommended top-level pattern (67% of O-award papers)**: `Model I: <Named Framework> for <Core Mechanism>`, `Macroschedule Optimization for Seasonal Regulation`, `Coupled Thermal-Drain Dynamics`, etc. (Avoid monotonous `Task 1: ...`, `Task 2: ...`, ..., `Task 8: ...`.)
- Chapter 1 lives in `sections/4_model.tex`, Chapter 2 in `sections/4_model_t2.tex`, etc.
- **Subsection naming**: 2–5 domain-specific subsections per chapter following natural deductive flow (e.g., *Motivation and System Intuition → Mathematical Formulation → Calibration and Empirical Ground-Truth → Policy Findings*).
- **Hard-banned boilerplate headings** (`check_skeleton` FAIL): `Model Development`, `Model Formulation and Solution`, `Task 1: Model Building`, `Problem Decomposition and Data Provenance`, `Model Selection and Formulation`, `Solution, Verification, and Results`.
- **Depth discipline**: strictly ≤ 3 levels (`\section → \subsection → \subsubsection`). Never use `\paragraph{}` or 4-level numbering. With `tocdepth=2`, only `\section` and `\subsection` enter the Contents page, keeping TOC crisply within 1 page.
