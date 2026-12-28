## U5-EN-02 Summary Sheet (Page 1, hard one-page limit)

Five proven organizations (all pass checks when task claims and numbers are present; never copy wording verbatim from past O papers):
1. **Model-named blocks**: start each task paragraph with the named model (best for 2–3 strong distinct models).
2. **First / Second / Finally sequence**: clear process flow when tasks are sequential.
3. **For Task 1 / For Problem 2 direct mapping**: fastest for judges checking prompt alignment on multi-question problems.
4. **Inline short labels**: e.g. `Background.` / `Model.` / `Results.` lead-ins when task evidence types differ widely.
5. **Named-framework opening**: give an original framework name only if immediately explained in plain words (never let branding obscure methods).

Per-task movement (one paragraph per task):
`task tension/difficulty → model/method with brief selection reason → 1–2 quantified results (value + unit + scope/baseline, use \ResultValue) → validation/sensitivity finding → takeaway/decision implication`.

Hard & advisory rules:
- **Hard (FAIL)**: must fit on physical page 1 alone (no spill onto page 2); every task in `outline.summary_plan.task_claims` must be identifiable by task number or model name and carry quantified results (missing task coverage or missing Keywords fails `summary_contract_check`); NO equations (`$...$`), figures, tables, `\cite`, `\ref` or `\cref` cross-references; no Chinese characters; bold ≤3 items per paragraph and never whole sentences.
- **Advisory (not FAIL)**: word count ~380–480 target (280–560 broad advisory band — never auto-FAIL outside 280–560); opening should be concrete tension rather than `With the rapid development…` or `This paper will solve…`; close with validity boundary/operating range and practical value rather than vague future work (`summary_plan.closing_boundary`); Keywords 3–6 matching `summary_plan.keywords` and body model names.

## U5-EN-03 Introduction & Our Work

- **Problem Background**: one concrete decision setting plus one concrete information/decision gap in 2–3 paragraphs; avoid generic macro-history openings and do not copy the problem statement verbatim. A background figure, if used, illustrates the study object/scene (never an algorithm flowchart).
- **Restatement / Clarification**: for each task write `object + action verb + criterion/required output` in fresh words (judges can map each sentence to a task deliverable).
- **Literature / Prior Work (optional)**: at most one short gap-driven paragraph (`prior approach → unmet assumption/feature → what our model adds`); never list paper names without synthesis.
- **Our Work**: one-paragraph roadmap stating inputs/outputs between tasks + a full-width workflow/dependency figure (`fig:framework` or roadmap figure) whose nodes correspond to tasks and models; never substitute a table-of-contents-like bullet list for the roadmap. Mention `Firstly` sparingly or not at all — it is a style preference, not a hard failure.

## U5-EN-04 Assumptions, Justifications & Notation

Four-piece assumption pattern (reason in the SAME or NEXT sentence — claim-evidence adjacency):
```
Assumption N: [specific modeling assumption]. [Justification: data evidence / mechanism / magnitude / literature];
[scope/when it holds], used in [Task/Section/equation].
```
- Budget: 4–7 load-bearing assumptions (advisory band 3–7 in lint, never FAIL on count alone).
- Must be referenced in model sections (`Assumption 2` / `\ref`); never write empty placeholders like `We assume data are accurate and reliable`.
- Notations: three-line table `Symbol | Description | Unit`, one symbol one meaning, unit column explicit, every symbol defined in the table or at first use / `where …` paragraph, consistent subscript conventions.
