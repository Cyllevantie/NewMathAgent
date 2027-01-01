# Sample workspaces

This folder holds sanitized snapshots of completed runs for reference and inspection.
They are **not** loaded by the app automatically: copy a folder under `workspaces/` before starting the Studio.

## `26_a_3_20261218_051554_54791e` — 26华中杯A测试3

A full automatic run of a 5-stage modeling pipeline (U1 审题 → U2 建模推导 → U3 求解验证 → U4 论文绘图 → U5 排版成稿) on a CUMCM-style problem (city green logistics delivery scheduling).

- Outcome: `U1–U5` all `passed`; final paper `产物/论文/正文.pdf` (18 pages), appendix, AI statement, source code and results archives.
- Kept: `work/` (code, results, reports, paper sources, figures), `产物/` (final deliverables), `.workspace/` compact metadata (ledger, verdicts, telemetry summary, chat history).
- Dropped for publication: `.workspace/_tmp/` (per-turn CLI homes, checkpoints, extracted attachments — ~260 MB and contained local paths), `.workspace/versions/` (307 redundant precompile/draft snapshots), `.workspace/compact_shadow/`, multi-MB raw telemetry logs (`run.log.jsonl`, `steps.jsonl`, `provider_timings.jsonl`), `.workspace/preview_cache/`, `.workspace/_sandbox/`, lock files.
- Sanitized: local absolute paths replaced with `<repo>`, `<home>`, `<desktop>`, `<python>`, `<miktex>`; placeholder tokens in run logs masked; `project.json.output_dir` cleared so the sample does not point at a machine-specific mirror folder.
- Hash consistency: `work/results/preprocessed.json` and `work/results/validation.json` were the only hash-pinned files touched by sanitization, so their digests were refreshed in `results/registry.json`, `results/validation.json`, `reports/DATA_FREEZE.json` (and the mirrored copy under `产物/其他/内部报告/`), and the two `支持材料/计算结果.zip` archives were rebuilt from the sanitized files. `lib.validators.check_data_freeze.check` and `lib.validators.check_robustness_handoff.check` pass on the sample.
